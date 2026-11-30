"""Non-destructive local cleanup of shared-00 roads and shared-05 trees for 27/29/43 surroundings.

Generates:
  - web/public/models/shared/00-surroundings-refined.glb (from 00-guanghua-merged-photo.glb)
  - web/public/models/shared/05-surroundings-refined.glb (from 05-guanghua-closeout-photo.glb)
Leaves original files and all protected Hanbing (42) assets untouched.
Run: blender -b --factory-startup --python-exit-code 1 --python scripts/clean_surroundings_shared.py
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
SHARED_DIR = ROOT / "web/public/models/shared"
REPORT_PATH = ROOT / "field-review/building-refinement/surroundings/cleanup-00-05-report.json"


def _clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _bisect_and_prune_band(
    obj: bpy.types.Object,
    axis: int,
    cuts: list[float],
    drop_pred,
) -> tuple[int, int]:
    """Bisect mesh cleanly along world-axis planes and delete faces matching drop_pred(cx, cy, cz)."""
    mw = obj.matrix_world
    mw_inv = mw.inverted()
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.transform(bm, matrix=mw, verts=list(bm.verts))

    before_faces = len(bm.faces)
    for coord in cuts:
        plane_co = Vector((0.0, 0.0, 0.0))
        plane_co[axis] = coord
        plane_no = Vector((0.0, 0.0, 0.0))
        plane_no[axis] = 1.0
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(
            bm,
            geom=geom,
            dist=1e-4,
            plane_co=plane_co,
            plane_no=plane_no,
            clear_inner=False,
            clear_outer=False,
        )

    to_del = []
    for f in bm.faces:
        c = f.calc_center_median()
        if drop_pred(c.x, c.y, c.z):
            to_del.append(f)
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="FACES")

    orphan_verts = [v for v in bm.verts if not v.link_faces]
    if orphan_verts:
        bmesh.ops.delete(bm, geom=orphan_verts, context="VERTS")

    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)

    after_faces = len(bm.faces)
    bmesh.ops.transform(bm, matrix=mw_inv, verts=list(bm.verts))
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return before_faces, after_faces


def clean_shared_00() -> dict:
    src = SHARED_DIR / "00-guanghua-merged-photo.glb"
    dst = SHARED_DIR / "00-surroundings-refined.glb"
    _clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src))

    log = {}
    # 1. Remove diagonal Pedestrian connection.018 colliding into 29 相辉堂 SW corner/stairs
    obj_018 = bpy.data.objects.get("Pedestrian connection.018")
    if obj_018:
        log["Pedestrian connection.018"] = {"action": "deleted_object", "faces": len(obj_018.data.polygons)}
        bpy.data.objects.remove(obj_018, do_unlink=True)

    # 2. Bisect Pedestrian connection.019 at Y=93.0; keep Y<=93.0 (removes road through Xianghui Lawn)
    obj_019 = bpy.data.objects.get("Pedestrian connection.019")
    if obj_019:
        bf, af = _bisect_and_prune_band(obj_019, 1, [93.0], lambda x, y, z: y > 93.0)
        log["Pedestrian connection.019"] = {"before_faces": bf, "after_faces": af}

    # 3. Bisect Pedestrian connection.024 at X=-218.0; keep X>=-218.0 (removes road across Zibin Lawn)
    obj_024 = bpy.data.objects.get("Pedestrian connection.024")
    if obj_024:
        bf, af = _bisect_and_prune_band(obj_024, 0, [-218.0], lambda x, y, z: x < -218.0)
        log["Pedestrian connection.024"] = {"before_faces": bf, "after_faces": af}

    # 4. Bisect HB42_CONTEXT_Pedestrian connection.005 at Y=166.4; keep Y>=166.4 (42 Hanbing untouched)
    obj_005 = bpy.data.objects.get("HB42_CONTEXT_Pedestrian connection.005")
    if obj_005:
        bf, af = _bisect_and_prune_band(obj_005, 1, [166.4], lambda x, y, z: y < 166.4)
        log["HB42_CONTEXT_Pedestrian connection.005"] = {"before_faces": bf, "after_faces": af}

    # 5. Bisect HB42_CONTEXT_Campus east west road.001 at X=-336.0; remove [-336.0..-282.4] middle band
    obj_ew1 = bpy.data.objects.get("HB42_CONTEXT_Campus east west road.001")
    if obj_ew1:
        bf, af = _bisect_and_prune_band(obj_ew1, 0, [-336.0, -282.4], lambda x, y, z: -336.0 < x < -282.4)
        log["HB42_CONTEXT_Campus east west road.001"] = {"before_faces": bf, "after_faces": af}

    # 6. Bisect Campus north south road.020 (West of 27) and 022 (East of 27) at Y=205.5 and Y=258.0
    for rname in ("Campus north south road.020", "Campus north south road.022"):
        robj = bpy.data.objects.get(rname)
        if robj:
            bf, af = _bisect_and_prune_band(robj, 1, [205.5, 258.0], lambda x, y, z: 205.5 < y < 258.0)
            log[rname] = {"before_faces": bf, "after_faces": af}

    bpy.ops.export_scene.gltf(
        filepath=str(dst),
        export_format="GLB",
        export_apply=True,
        export_extras=True,
        export_cameras=False,
        export_lights=False,
    )
    return {"output": str(dst.relative_to(ROOT)).replace("\\", "/"), "bytes": dst.stat().st_size, "edits": log}


# Local tree cleanup boxes in Blender world coords (x0, x1, y0, y1)
TREE_DROP_BOXES = [
    ("29_building_and_yard", -328.0, -288.0, 162.0, 222.0),
    ("29_xianghui_lawn", -325.0, -284.0, 96.0, 162.0),
    ("43_zibin_and_lawn", -284.0, -222.0, 96.0, 166.0),
    ("27_north_road_strip", 62.0, 204.0, 239.0, 256.0),
    ("27_east_road_strip", 195.0, 204.0, 205.5, 245.0),
]


def _in_tree_drop_zone(x: float, y: float, pad: float = 0.0) -> bool:
    for _, x0, x1, y0, y1 in TREE_DROP_BOXES:
        if (x0 - pad) <= x <= (x1 + pad) and (y0 - pad) <= y <= (y1 + pad):
            return True
    return False


def _connected_components_bm(bm: bmesh.types.BMesh):
    bm.verts.ensure_lookup_table()
    visited = set()
    comps = []
    for v in bm.verts:
        if v.index in visited:
            continue
        q = deque([v])
        visited.add(v.index)
        comp_verts = []
        while q:
            cur = q.popleft()
            comp_verts.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov.index not in visited:
                    visited.add(ov.index)
                    q.append(ov)
        comps.append(comp_verts)
    return comps


def clean_shared_05() -> dict:
    src = SHARED_DIR / "05-guanghua-closeout-photo.glb"
    dst = SHARED_DIR / "05-surroundings-refined.glb"
    _clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(src))

    # First identify dropped trunk centers from Tree bark details.001 so nearby sub-canopies drop cleanly too
    removed_trunk_centers: list[tuple[float, float]] = []
    bark_obj = bpy.data.objects.get("Tree bark details.001")
    if bark_obj and bark_obj.type == "MESH":
        mw = bark_obj.matrix_world
        mw_inv = mw.inverted()
        bm = bmesh.new()
        bm.from_mesh(bark_obj.data)
        bmesh.ops.transform(bm, matrix=mw, verts=list(bm.verts))
        comps = _connected_components_bm(bm)
        drop_verts = []
        for cverts in comps:
            xs = [v.co.x for v in cverts]
            ys = [v.co.y for v in cverts]
            cx = 0.5 * (min(xs) + max(xs))
            cy = 0.5 * (min(ys) + max(ys))
            if _in_tree_drop_zone(cx, cy, pad=0.0):
                removed_trunk_centers.append((cx, cy))
                drop_verts.extend(cverts)
        if drop_verts:
            bmesh.ops.delete(bm, geom=drop_verts, context="VERTS")
        bmesh.ops.transform(bm, matrix=mw_inv, verts=list(bm.verts))
        bm.to_mesh(bark_obj.data)
        bm.free()
        bark_obj.data.update()

    # Keep track of surviving trunk centers so bordering canopies near kept trunks are NOT dropped
    kept_trunk_centers: list[tuple[float, float]] = []
    if bark_obj and bark_obj.type == "MESH":
        mw = bark_obj.matrix_world
        bm = bmesh.new()
        bm.from_mesh(bark_obj.data)
        bmesh.ops.transform(bm, matrix=mw, verts=list(bm.verts))
        for cverts in _connected_components_bm(bm):
            xs = [v.co.x for v in cverts]
            ys = [v.co.y for v in cverts]
            kept_trunk_centers.append((0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))))
        bm.free()

    canopy_stats = {}
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or "Canopy" not in obj.name:
            continue
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.transform(bm, matrix=mw, verts=list(bm.verts))
        comps = _connected_components_bm(bm)
        drop_verts = []
        dropped_comps = 0
        for cverts in comps:
            xs = [v.co.x for v in cverts]
            ys = [v.co.y for v in cverts]
            cx = 0.5 * (min(xs) + max(xs))
            cy = 0.5 * (min(ys) + max(ys))
            near_removed = any((cx - tx) ** 2 + (cy - ty) ** 2 <= 4.2**2 for tx, ty in removed_trunk_centers)
            near_kept = any((cx - tx) ** 2 + (cy - ty) ** 2 <= 3.6**2 for tx, ty in kept_trunk_centers)
            if near_removed or (_in_tree_drop_zone(cx, cy, pad=0.0) and not near_kept):
                drop_verts.extend(cverts)
                dropped_comps += 1
        before_f = len(bm.faces)
        if drop_verts:
            bmesh.ops.delete(bm, geom=drop_verts, context="VERTS")
        after_f = len(bm.faces)
        bmesh.ops.transform(bm, matrix=mw_inv, verts=list(bm.verts))
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
        canopy_stats[obj.name] = {"dropped_components": dropped_comps, "before_faces": before_f, "after_faces": after_f}

    bpy.ops.export_scene.gltf(
        filepath=str(dst),
        export_format="GLB",
        export_apply=True,
        export_extras=True,
        export_cameras=False,
        export_lights=False,
    )
    return {
        "output": str(dst.relative_to(ROOT)).replace("\\", "/"),
        "bytes": dst.stat().st_size,
        "removed_trunk_count": len(removed_trunk_centers),
        "removed_trunks": [[round(x, 2), round(y, 2)] for x, y in sorted(removed_trunk_centers)],
        "canopies": canopy_stats,
    }


def main() -> None:
    res_00 = clean_shared_00()
    res_05 = clean_shared_05()
    report = {"shared_00": res_00, "shared_05": res_05}
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("CLEAN_SURROUNDINGS_COMPLETE")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
