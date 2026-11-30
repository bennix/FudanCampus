"""Merge unnecessary split mesh blocks for 27 光华楼, 29 相辉堂, and 43 子彬院.

Creates cleanly merged candidate `.blend` and `.glb` files alongside the unmerged
sources without touching original files or production `web/public/` assets.

Run:
  D:\\Games\\tools\\blender\\blender.exe -b --factory-startup --python-exit-code 1 --python scripts/merge_refined_buildings.py
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
REFINEMENT = ROOT / "field-review" / "building-refinement"

# Exact far-LOD exclusion tokens from scripts/build_lods.py
FAR_V5_OVERLAYS = (
    "pyramid pane grid",
    "stepped eave band",
    "pyramid hip frames",
    "pyramid top coping",
    "pyramid eave perimeter",
    "stepped rooftop equipment base",
    "rooftop antenna",
    "drawn end recess roof line",
    "sixth-floor setback band",
    "setback line curb",
    "roof garden candidate curb",
)
FAR_DROP_TERMS = (
    "roof rib",
    "transverse pane row",
    "radial",
    "concentric",
    "curtain wall mullions",
    "major mullions",
    "recesses",
    *FAR_V5_OVERLAYS,
)
FLATTEN_TERMS = ("glazing tone", "exterior window grid", "stone window piers")


def is_27_far_drop(name: str) -> bool:
    return any(t in name for t in FAR_DROP_TERMS) or (
        "crown round column" in name and not name.endswith("shaft")
    )


def is_27_flatten(name: str) -> bool:
    return any(t in name for t in FLATTEN_TERMS)


def bucket_27(obj: bpy.types.Object) -> tuple[str, str]:
    col = next(
        c.name
        for c in obj.users_collection
        if c.name.startswith(("01_", "02_", "03_", "04_", "05_"))
    )
    name = obj.name
    if is_27_far_drop(name):
        # Include trigger substring 'curtain wall mullions' so scripts/build_lods.py
        # still drops this bucket cleanly in far LOD.
        return "03_STEPPED_PODIUM_WINGS", "27_FarDrop_curtain wall mullions"
    if is_27_flatten(name):
        if "south" in name:
            d = "south"
        elif "north" in name:
            d = "north"
        elif "east" in name:
            d = "east"
        else:
            d = "west"
        return "03_STEPPED_PODIUM_WINGS", f"27_Facade_glazing tone_{d}"
    return "01_TWIN_TOWERS", "27_Solid"


def bucket_29(obj: bpy.types.Object) -> tuple[str, str]:
    _ = next(
        c.name
        for c in obj.users_collection
        if c.name in ("01_HISTORIC_SOUTH_HALL", "02_GLASS_LINK", "03_NORTH_EXTENSION")
    )
    return "01_HISTORIC_SOUTH_HALL", "29_XianghuiHall"


def bucket_43(obj: bpy.types.Object) -> tuple[str, str]:
    _ = next(
        c.name
        for c in obj.users_collection
        if c.name
        in (
            "01_HISTORIC_MAIN_BAR",
            "02_CENTRAL_PEDIMENT_BAY",
            "03_SEMICIRCULAR_PORCH",
            "04_NORTH_T_STEM_INFERRED",
            "06_V13C_OPENING_WINGS",
            "08_V13E_FRONT_ROOF_FLASHING",
        )
    )
    return "01_HISTORIC_MAIN_BAR", "43_ZibinHall"


def normalize_uv_layer(mesh: bpy.types.Mesh) -> None:
    """Keep the active_render UV layer and normalize its name to 'UVMap'."""
    if not mesh.uv_layers:
        return
    if len(mesh.uv_layers) > 1:
        render_uv = next((uv for uv in mesh.uv_layers if uv.active_render), mesh.uv_layers[0])
        keep_name = render_uv.name
        for uv in list(mesh.uv_layers):
            if uv.name != keep_name:
                mesh.uv_layers.remove(uv)
    uv0 = mesh.uv_layers[0]
    uv0.name = "UVMap"
    uv0.active = True
    uv0.active_render = True


NON_OCCLUDER_MAT_TOKENS = ("glaz", "glass", "ivy", "foliage", "transparent", "alpha")


def _is_non_occluder_mat(mat_name: str) -> bool:
    low = mat_name.lower()
    return any(tok in low for tok in NON_OCCLUDER_MAT_TOKENS)


def _aabb_info(obj: bpy.types.Object) -> tuple[list[float], list[float], float, str] | None:
    """Return world (bmin, bmax, vol, mat_name) if `obj` is a pure 8-vert/6-quad AABB box."""
    me = obj.data
    if len(me.vertices) != 8 or len(me.polygons) != 6 or len(me.materials) != 1 or not me.materials[0]:
        return None
    m3 = obj.matrix_world.to_3x3()
    for p in me.polygons:
        n = m3 @ p.normal
        if n.length < 1e-8:
            return None
        n.normalize()
        if max(abs(n.x), abs(n.y), abs(n.z)) < 0.999:
            return None
    pts = [obj.matrix_world @ v.co for v in me.vertices]
    bmin = [min(p[i] for p in pts) for i in range(3)]
    bmax = [max(p[i] for p in pts) for i in range(3)]
    vol = max(0.0, bmax[0] - bmin[0]) * max(0.0, bmax[1] - bmin[1]) * max(0.0, bmax[2] - bmin[2])
    return bmin, bmax, vol, me.materials[0].name


def _stretch_aabb_along_axis(
    obj: bpy.types.Object,
    old_min: float,
    old_max: float,
    new_min: float,
    new_max: float,
    axis: int,
) -> None:
    """Stretch an AABB box along `axis` in world space while proportionally scaling UVs."""
    me = obj.data
    if obj.matrix_world != Matrix.Identity(4):
        me.transform(obj.matrix_world)
        obj.matrix_world = Matrix.Identity(4)

    old_span = old_max - old_min
    mid = 0.5 * (old_min + old_max)
    uv_layer = me.uv_layers.active

    if uv_layer and old_span > 1e-6:
        o1, o2 = (axis + 1) % 3, (axis + 2) % 3
        for poly in me.polygons:
            if abs(poly.normal[axis]) >= 0.5:
                continue
            by_perp: dict[tuple[float, float], list[tuple[int, float]]] = defaultdict(list)
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                key = (round(co[o1], 3), round(co[o2], 3))
                by_perp[key].append((li, co[axis]))
            for entries in by_perp.values():
                if len(entries) != 2:
                    continue
                (li_a, ca), (li_b, cb) = entries
                if ca > cb:
                    li_a, li_b = li_b, li_a
                uv_a = Vector(uv_layer.data[li_a].uv)
                uv_b = Vector(uv_layer.data[li_b].uv)
                duv = uv_b - uv_a
                t_min = (new_min - old_min) / old_span
                t_max = (new_max - old_min) / old_span
                uv_layer.data[li_a].uv = (uv_a.x + duv.x * t_min, uv_a.y + duv.y * t_min)
                uv_layer.data[li_b].uv = (uv_a.x + duv.x * t_max, uv_a.y + duv.y * t_max)

    for v in me.vertices:
        v.co[axis] = new_min if v.co[axis] <= mid else new_max
    me.update()


def scan_and_combine_redundant_blocks(
    export_objs: list[bpy.types.Object],
    bucket_fn,
) -> tuple[list[bpy.types.Object], dict[str, int]]:
    """Prune degenerate/enclosed AABB blocks and combine touching/overlapping AABB chains."""
    stats = {
        "removed_degenerate_boxes": 0,
        "removed_enclosed_boxes": 0,
        "combined_adjacent_boxes": 0,
    }
    alive: dict[str, bpy.types.Object] = {o.name: o for o in export_objs}
    boxes: dict[str, tuple[list[float], list[float], float, str, str]] = {}

    for o in list(export_objs):
        me = o.data
        pts = [o.matrix_world @ v.co for v in me.vertices] if len(me.vertices) else []
        if pts:
            bmin0 = [min(p[i] for p in pts) for i in range(3)]
            bmax0 = [max(p[i] for p in pts) for i in range(3)]
            if len(me.vertices) == 8 and len(me.polygons) == 6:
                if min(bmax0[i] - bmin0[i] for i in range(3)) < 1e-4:
                    alive.pop(o.name, None)
                    bpy.data.objects.remove(o, do_unlink=True)
                    stats["removed_degenerate_boxes"] += 1
                    continue
        info = _aabb_info(o)
        if info is not None:
            bmin, bmax, vol, mat_name = info
            if min(bmax[i] - bmin[i] for i in range(3)) < 1e-4:
                alive.pop(o.name, None)
                bpy.data.objects.remove(o, do_unlink=True)
                stats["removed_degenerate_boxes"] += 1
                continue
            _, bname = bucket_fn(o)
            boxes[o.name] = (bmin, bmax, vol, mat_name, bname)

    # Pass B: remove AABB boxes strictly enclosed inside larger opaque AABB boxes
    eps = 0.002
    sorted_names = sorted(boxes, key=lambda n: boxes[n][2])
    occluders = [(n, boxes[n]) for n in reversed(sorted_names) if not _is_non_occluder_mat(boxes[n][3])]
    for name in sorted_names:
        if name not in boxes:
            continue
        a_min, a_max, a_vol, _, _ = boxes[name]
        for occ_name, (b_min, b_max, b_vol, _, _) in occluders:
            if occ_name == name or occ_name not in boxes or b_vol <= a_vol + 1e-7:
                continue
            if all(b_min[k] - eps <= a_min[k] and a_max[k] <= b_max[k] + eps for k in range(3)):
                obj = alive.pop(name, None)
                boxes.pop(name, None)
                if obj is not None:
                    bpy.data.objects.remove(obj, do_unlink=True)
                    stats["removed_enclosed_boxes"] += 1
                break

    # Pass C: combine touching/overlapping AABB chains with identical (bucket, mat) and cross-section
    by_group: dict[tuple[str, str], list[str]] = defaultdict(list)
    for name, (_, _, _, mat_name, bname) in boxes.items():
        by_group[(bname, mat_name)].append(name)

    for (bname, mat_name), names in by_group.items():
        changed = True
        while changed:
            changed = False
            names = [n for n in names if n in boxes]
            for i in range(len(names)):
                na = names[i]
                if na not in boxes:
                    continue
                a_min, a_max, _, _, _ = boxes[na]
                merged_pair = False
                for j in range(i + 1, len(names)):
                    nb = names[j]
                    if nb not in boxes:
                        continue
                    b_min, b_max, _, _, _ = boxes[nb]
                    for ax in range(3):
                        o1, o2 = (ax + 1) % 3, (ax + 2) % 3
                        if (
                            abs(a_min[o1] - b_min[o1]) < 0.0015
                            and abs(a_max[o1] - b_max[o1]) < 0.0015
                            and abs(a_min[o2] - b_min[o2]) < 0.0015
                            and abs(a_max[o2] - b_max[o2]) < 0.0015
                            and max(a_min[ax], b_min[ax]) <= min(a_max[ax], b_max[ax]) + 0.005
                        ):
                            new_min = min(a_min[ax], b_min[ax])
                            new_max = max(a_max[ax], b_max[ax])
                            _stretch_aabb_along_axis(alive[na], a_min[ax], a_max[ax], new_min, new_max, ax)
                            a_min[ax], a_max[ax] = new_min, new_max
                            a_min[o1], a_max[o1] = min(a_min[o1], b_min[o1]), max(a_max[o1], b_max[o1])
                            a_min[o2], a_max[o2] = min(a_min[o2], b_min[o2]), max(a_max[o2], b_max[o2])
                            new_vol = (a_max[0] - a_min[0]) * (a_max[1] - a_min[1]) * (a_max[2] - a_min[2])
                            boxes[na] = (a_min, a_max, new_vol, mat_name, bname)
                            obj_b = alive.pop(nb)
                            boxes.pop(nb)
                            bpy.data.objects.remove(obj_b, do_unlink=True)
                            stats["combined_adjacent_boxes"] += 1
                            changed = True
                            merged_pair = True
                            break
                    if merged_pair:
                        break
                if merged_pair:
                    break

    remaining = list(alive.values())
    return remaining, stats


def clean_merged_mesh(obj: bpy.types.Object) -> dict[str, int]:
    """Remove degenerate/duplicate/internal-seam faces and triangulate any >4-gon faces."""
    counts = {
        "removed_degenerate_faces": 0,
        "removed_duplicate_faces": 0,
        "removed_internal_seam_faces": 0,
    }
    me = obj.data
    mat_names = [m.name if m else "" for m in me.materials]

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()

    degen = [f for f in bm.faces if f.calc_area() < 1e-6]
    if degen:
        counts["removed_degenerate_faces"] = len(degen)
        bmesh.ops.delete(bm, geom=degen, context="FACES")

    bm.normal_update()
    seen: set[tuple[tuple[float, float, float], tuple[float, float, float], int, float]] = set()
    dups = []
    for f in bm.faces:
        c = f.calc_center_median()
        key = (
            (round(c.x, 3), round(c.y, 3), round(c.z, 3)),
            (round(f.normal.x, 2), round(f.normal.y, 2), round(f.normal.z, 2)),
            f.material_index,
            round(f.calc_area(), 2),
        )
        if key in seen:
            dups.append(f)
        else:
            seen.add(key)
    if dups:
        counts["removed_duplicate_faces"] = len(dups)
        bmesh.ops.delete(bm, geom=dups, context="FACES")

    bm.normal_update()
    grid: dict[tuple[int, int, int, int], list[tuple[bmesh.types.BMFace, Vector, Vector, float]]] = defaultdict(list)
    for f in bm.faces:
        mname = mat_names[f.material_index] if f.material_index < len(mat_names) else ""
        if _is_non_occluder_mat(mname):
            continue
        c = f.calc_center_median()
        key = (round(c.x * 200), round(c.y * 200), round(c.z * 200), f.material_index)
        grid[key].append((f, c.copy(), f.normal.normalized(), f.calc_area()))

    seams = []
    used: set[int] = set()
    for (gx, gy, gz, mi), items in grid.items():
        if not items:
            continue
        candidates = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    candidates.extend(grid.get((gx + dx, gy + dy, gz + dz, mi), ()))
        for f1, c1, n1, a1 in items:
            id1 = id(f1)
            if id1 in used:
                continue
            for f2, c2, n2, a2 in candidates:
                id2 = id(f2)
                if id2 == id1 or id2 in used:
                    continue
                if (c1 - c2).length < 0.003 and n1.dot(n2) < -0.99 and abs(a1 - a2) < 0.01:
                    used.add(id1)
                    used.add(id2)
                    seams.extend((f1, f2))
                    break
    if seams:
        counts["removed_internal_seam_faces"] = len(seams)
        bmesh.ops.delete(bm, geom=seams, context="FACES")

    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")

    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)

    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.update()
    normalize_uv_layer(me)
    return counts


def eval_tris_and_bounds(objs: list[bpy.types.Object]) -> tuple[int, list[float], list[float]]:
    deps = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    corners: list[Vector] = []
    for obj in objs:
        ev = obj.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        ev.to_mesh_clear()
        for c in obj.bound_box:
            corners.append(obj.matrix_world @ Vector(c))
    bmin = [min(v[i] for v in corners) for i in range(3)]
    bmax = [max(v[i] for v in corners) for i in range(3)]
    return total_tris, bmin, bmax


def read_glb_stats(glb_path: Path) -> tuple[int, int, int]:
    data = glb_path.read_bytes()
    n = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + n])
    prims = sum(len(m["primitives"]) for m in gltf.get("meshes", []))
    tris = sum(
        gltf["accessors"][p["indices"]]["count"] // 3
        for m in gltf.get("meshes", [])
        for p in m["primitives"]
        if "indices" in p
    )
    return len(gltf.get("meshes", [])), prims, tris


def test_27_far_lod(glb_path: Path) -> int:
    """Mirror scripts/build_lods.py far-tier logic on the merged 27 GLB."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for obj in list(meshes):
        obj.modifiers.clear()
        if is_27_far_drop(obj.name):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        if is_27_flatten(obj.name):
            n = obj.name
            target = (
                Vector((0, -1, 0))
                if "south" in n
                else Vector((0, 1, 0))
                if "north" in n
                else Vector((1, 0, 0))
                if "east" in n
                else Vector((-1, 0, 0))
            )
            mesh = obj.data
            selected = [p for p in mesh.polygons if p.normal.dot(target) > 0.90]
            if selected and len(selected) != len(mesh.polygons):
                new_mesh = bpy.data.meshes.new(obj.name + " - planar glazing LOD")
                new_mesh.from_pydata(
                    [v.co[:] for v in mesh.vertices],
                    [],
                    [list(p.vertices) for p in selected],
                )
                new_mesh.update()
                for mat in mesh.materials:
                    new_mesh.materials.append(mat)
                uv = new_mesh.uv_layers.new(name="UVMap")
                for new_idx, old_poly in enumerate(selected):
                    new_poly = new_mesh.polygons[new_idx]
                    new_poly.material_index = old_poly.material_index
                    for offset, loop_idx in enumerate(new_poly.loop_indices):
                        old_loop = old_poly.loop_indices[offset]
                        uv.data[loop_idx].uv = mesh.uv_layers.active.data[old_loop].uv
                obj.data = new_mesh
            continue
        if len(obj.data.polygons) > 24:
            mod = obj.modifiers.new("Runtime LOD", "DECIMATE")
            mod.decimate_type = "DISSOLVE"
            mod.angle_limit = math.radians(0.5)
            mod.delimit = {"NORMAL", "MATERIAL", "SEAM", "UV"}
            mod.use_dissolve_boundaries = False

    deps = bpy.context.evaluated_depsgraph_get()
    far_tris = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        ev = obj.evaluated_get(deps)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        far_tris += len(me.loop_triangles)
        ev.to_mesh_clear()
    return far_tris


def merge_building(cfg: dict) -> dict:
    bid = cfg["building_id"]
    src_blend = cfg["src_blend"]
    out_blend = cfg["out_blend"]
    out_glb = cfg["out_glb"]
    skip_cols = set(cfg["skip_collections"])
    bucket_fn = cfg["bucket_fn"]

    bpy.ops.wm.open_mainfile(filepath=str(src_blend))
    scene = bpy.context.scene

    # Ensure view layer collections aren't excluding active objects
    export_objs = [
        o
        for o in scene.objects
        if o.type == "MESH"
        and str(o.get("building_id", "")) == bid
        and not ({c.name for c in o.users_collection} & skip_cols)
    ]
    pre_count = len(export_objs)
    pre_tris, pre_bmin, pre_bmax = eval_tris_and_bounds(export_objs)
    building_name = str(export_objs[0].get("building_name", ""))

    # Make single user and normalize UV layers before applying modifiers & joining
    for o in export_objs:
        if o.data.users > 1:
            o.data = o.data.copy()
        normalize_uv_layer(o.data)

    # Apply all modifiers individually while keeping exact geometry/UVs/materials
    for o in export_objs:
        if o.modifiers:
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.convert(target="MESH")

    export_objs, block_stats = scan_and_combine_redundant_blocks(export_objs, bucket_fn)

    # Group into merge buckets
    buckets: dict[str, tuple[str, list[bpy.types.Object]]] = {}
    for o in export_objs:
        target_col_name, bucket_name = bucket_fn(o)
        if bucket_name not in buckets:
            buckets[bucket_name] = (target_col_name, [])
        buckets[bucket_name][1].append(o)

    # Override target collection for 27 flatten buckets so they live cleanly in 03/01
    if bid == "27":
        for bname in list(buckets):
            if bname.startswith("27_Facade_"):
                buckets[bname] = ("03_STEPPED_PODIUM_WINGS", buckets[bname][1])

    merged_objs: list[bpy.types.Object] = []
    bucket_summary: list[dict] = []
    face_stats = {
        "removed_degenerate_faces": 0,
        "removed_duplicate_faces": 0,
        "removed_internal_seam_faces": 0,
    }

    for bucket_name in sorted(buckets):
        target_col_name, members = buckets[bucket_name]
        target_col = bpy.data.collections[target_col_name]

        # Create clean identity-transform target object at origin so world
        # coordinates of all members bake cleanly into local mesh coordinates.
        base_mesh = bpy.data.meshes.new(bucket_name)
        base_mesh.uv_layers.new(name="UVMap")
        base_obj = bpy.data.objects.new(bucket_name, base_mesh)
        base_obj["building_id"] = bid
        base_obj["building_name"] = building_name
        target_col.objects.link(base_obj)

        bpy.ops.object.select_all(action="DESELECT")
        for m in members:
            m.select_set(True)
        base_obj.select_set(True)
        bpy.context.view_layer.objects.active = base_obj
        bpy.ops.object.join()

        # Re-assert metadata after join
        base_obj.name = bucket_name
        base_obj.data.name = bucket_name
        base_obj["building_id"] = bid
        base_obj["building_name"] = building_name
        normalize_uv_layer(base_obj.data)
        f_counts = clean_merged_mesh(base_obj)
        for k, v in f_counts.items():
            face_stats[k] += v

        merged_objs.append(base_obj)
        tris = sum(max(0, len(p.vertices) - 2) for p in base_obj.data.polygons)
        bucket_summary.append(
            {
                "name": bucket_name,
                "collection": target_col_name,
                "source_objects": len(members),
                "materials": len(base_obj.material_slots),
                "triangles": tris,
                **f_counts,
            }
        )

    cleaned_tris = sum(sum(max(0, len(p.vertices) - 2) for p in o.data.polygons) for o in merged_objs)

    # Clean orphaned mesh datablocks
    for m in list(bpy.data.meshes):
        if m.users == 0:
            bpy.data.meshes.remove(m)

    scene["merged_pipeline"] = "scripts/merge_refined_buildings.py (2026-11-25)"
    scene["pre_merge_object_count"] = pre_count
    scene["post_merge_object_count"] = len(merged_objs)

    out_blend.parent.mkdir(parents=True, exist_ok=True)
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(out_blend))

    bpy.ops.object.select_all(action="DESELECT")
    for o in merged_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = merged_objs[0]
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_extras=True,
        export_cameras=False,
        export_lights=False,
        export_texcoords=True,
        export_normals=True,
        export_tangents=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
    )

    # Verify clean reimport parity
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out_glb))
    reimported = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    post_tris, post_bmin, post_bmax = eval_tris_and_bounds(reimported)
    uv_ok = all(len(o.data.uv_layers) == 1 for o in reimported)
    bid_ok = all(str(o.get("building_id", "")) == bid for o in reimported)
    max_bound_diff = max(
        max(abs(a - b) for a, b in zip(pre_bmin, post_bmin)),
        max(abs(a - b) for a, b in zip(pre_bmax, post_bmax)),
    )

    assert post_tris == cleaned_tris, f"[{bid}] Triangle mismatch: {post_tris} != {cleaned_tris}"
    assert max_bound_diff <= 0.001, f"[{bid}] Bounds drift: {max_bound_diff}"
    assert uv_ok, f"[{bid}] Missing or extra UV layers on reimport"
    assert bid_ok, f"[{bid}] Missing building_id on reimported mesh"

    glb_meshes, glb_prims, glb_tris = read_glb_stats(out_glb)
    far_lod_tris = test_27_far_lod(out_glb) if bid == "27" else None
    if far_lod_tris is not None:
        assert 25000 <= far_lod_tris <= 55934, f"[27] Far LOD triangles out of range [25000, 55934]: {far_lod_tris}"

    return {
        "building_id": bid,
        "building_name": building_name,
        "source_blend": str(src_blend.relative_to(ROOT)).replace("\\", "/"),
        "merged_blend": str(out_blend.relative_to(ROOT)).replace("\\", "/"),
        "merged_glb": str(out_glb.relative_to(ROOT)).replace("\\", "/"),
        "merged_glb_bytes": out_glb.stat().st_size,
        "merged_glb_sha256": hashlib.sha256(out_glb.read_bytes()).hexdigest(),
        "pre_merge_objects": pre_count,
        "post_combine_objects": len(export_objs),
        "post_merge_objects": len(merged_objs),
        "reimported_meshes": len(reimported),
        "glb_meshes": glb_meshes,
        "glb_primitives": glb_prims,
        "pre_merge_triangles": pre_tris,
        "post_merge_triangles": post_tris,
        "glb_triangles": glb_tris,
        **block_stats,
        **face_stats,
        "max_bounds_diff_m": round(max_bound_diff, 6),
        "bounds_min": [round(v, 5) for v in post_bmin],
        "bounds_max": [round(v, 5) for v in post_bmax],
        "far_lod_simulated_tris": far_lod_tris,
        "buckets": bucket_summary,
    }


def main() -> None:
    configs = [
        {
            "building_id": "27",
            "src_blend": REFINEMENT / "27-guanghua" / "refinement-v5" / "27-pbr-v5.blend",
            "out_blend": REFINEMENT / "27-guanghua" / "refinement-v5" / "27-pbr-v5-merged.blend",
            "out_glb": REFINEMENT / "27-guanghua" / "refinement-v5" / "export" / "27-pbr-v5-merged.glb",
            "skip_collections": {"90_RECOVERED_BASELINE_HIDDEN", "98_REVIEW_CONTEXT_NOT_FOR_EXPORT"},
            "bucket_fn": bucket_27,
        },
        {
            "building_id": "29",
            "src_blend": REFINEMENT / "29-xianghui" / "29-campus-fit-v27.blend",
            "out_blend": REFINEMENT / "29-xianghui" / "29-campus-fit-v27-merged.blend",
            "out_glb": REFINEMENT / "29-xianghui" / "export" / "29-campus-fit-v27-merged.glb",
            "skip_collections": {"00_CONTEXT"},
            "bucket_fn": bucket_29,
        },
        {
            "building_id": "43",
            "src_blend": REFINEMENT / "43-zibin" / "refinement-v13" / "43-geometry-v13e.blend",
            "out_blend": REFINEMENT / "43-zibin" / "refinement-v13" / "43-geometry-v13e-merged.blend",
            "out_glb": REFINEMENT / "43-zibin" / "refinement-v13" / "export" / "43-geometry-v13e-merged.glb",
            "skip_collections": {"00_OLD_BASELINE_HIDDEN", "05_CONTEXT"},
            "bucket_fn": bucket_43,
        },
    ]

    results = []
    for cfg in configs:
        res = merge_building(cfg)
        results.append(res)
        print(
            f"[MERGE PASS] {res['building_id']} {res['building_name']}: "
            f"{res['pre_merge_objects']} -> {res['post_merge_objects']} objects, "
            f"{res['post_merge_triangles']} tris, bounds_diff={res['max_bounds_diff_m']}m"
            + (f", far_lod={res['far_lod_simulated_tris']}" if res["far_lod_simulated_tris"] else "")
        )

    report_path = REFINEMENT / "merge-report-2026-11-23.json"
    report_path.write_text(
        json.dumps({"status": "PASS", "buildings": results}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()
