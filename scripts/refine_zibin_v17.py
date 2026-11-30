"""Rebuild 43 子彬院 to v17: wider front End Pavilions (2 sets of dual windows/floor)
aligned flush with Central 1F-2F (Y=-11.00), matching 2-set Recessed Wings,
authentic front triangle+trapezoid roof + sunken 3F balcony, unburied attics & dormers,
projecting rectangular North portico, and lush climbing Boston ivy vines on the North back face.

Run:
  D:\\Games\\tools\\blender\\blender.exe -b --factory-startup --python-exit-code 1 --python scripts/refine_zibin_v17.py
"""
from __future__ import annotations

import json
import math
import random
import struct
import sys
import zlib
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from geom_refine_common import (  # noqa: E402
    make_beam,
    make_box,
    make_fluted_column,
    make_mesh_obj,
    make_ring_arc,
    remove_objects,
)
from merge_refined_buildings import bucket_43, merge_building  # noqa: E402

ZB_DIR = ROOT / "field-review" / "building-refinement" / "43-zibin"
SRC_BLEND = ZB_DIR / "refinement-v14" / "43-geometry-v14.blend"
OUT_DIR = ZB_DIR / "refinement-v17"
OUT_BLEND = OUT_DIR / "43-geometry-v17.blend"
MERGED_BLEND = OUT_DIR / "43-geometry-v17-merged.blend"
MERGED_GLB = OUT_DIR / "export" / "43-geometry-v17-merged.glb"
IVY_TEX_PATH = ZB_DIR / "textures" / "zibin-ivy-vines.png"

BID = "43"
BNAME = "子彬院"

# Vertical datums (meters, Z-up Blender space; South = -Y, North = +Y)
Z_WALL_BASE = 0.30
Z_EAVE = 8.71
Z_WING_RIDGE = 12.15
Z_PAV_RIDGE = 12.80
Z_TRAP_EAVE = 10.50
Z_TRAP_RIDGE = 14.35
Z_PED_EAVE = 11.12
Z_PED_PEAK = 14.80
Z_NORTH_GALLERY_RIDGE = 11.95
Z_RETURN_RIDGE = 12.15
Z_SPINE_RIDGE = 12.60
Z_NORTH_HALL_RIDGE = 12.85


def _write_rgba_png(path: Path, arr_float01: np.ndarray) -> None:
    """Write an (H, W, 4) float32 [0..1] array as a lossless 8-bit RGBA PNG."""
    img = np.clip(np.rint(arr_float01 * 255.0), 0, 255).astype(np.uint8)
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return (
            struct.pack(">I", len(payload))
            + tag
            + payload
            + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, level=6)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def ensure_ivy_texture(force: bool = False) -> Path:
    """Generate a rich 256x256 RGBA alpha-cutout Boston ivy foliage cluster PNG."""
    if IVY_TEX_PATH.exists() and not force:
        return IVY_TEX_PATH

    sz = 256
    u, v = np.meshgrid(
        np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32),
        np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32),
    )
    px = u * sz
    py = v * sz

    alpha = np.zeros((sz, sz), dtype=np.float32)
    r_ch = np.full((sz, sz), 0.18, dtype=np.float32)
    g_ch = np.full((sz, sz), 0.36, dtype=np.float32)
    b_ch = np.full((sz, sz), 0.12, dtype=np.float32)

    rng = random.Random(4317)
    # Branching tendril veins across the card
    for ti in range(4):
        x_base = 54.0 + ti * 48.0 + rng.uniform(-10.0, 10.0)
        wave = 10.0 * np.sin(v * (6.0 + ti) + ti)
        mask_s = (np.abs(px - (x_base + wave)) < 1.9) & (py > 14.0) & (py < 242.0)
        alpha = np.where(mask_s, 1.0, alpha)
        r_ch = np.where(mask_s, 0.19, r_ch)
        g_ch = np.where(mask_s, 0.23, g_ch)
        b_ch = np.where(mask_s, 0.11, b_ch)

    # Dense 3-lobed Boston ivy (Parthenocissus tricuspidata) foliage overlap
    leaf_tones = [
        (0.11, 0.27, 0.08),  # deep wall-pocket ivy
        (0.16, 0.36, 0.11),  # classic mid emerald
        (0.21, 0.42, 0.13),  # fresh sunlit ivy
        (0.28, 0.46, 0.15),  # bright young shoots
        (0.36, 0.44, 0.14),  # warm chartreuse hint
    ]
    for _ in range(74):
        cx = rng.uniform(22.0, 234.0)
        cy = rng.uniform(22.0, 234.0)
        base_ang = rng.uniform(-math.pi, math.pi)
        sz_l = rng.uniform(14.0, 25.0)
        tone = leaf_tones[rng.randrange(len(leaf_tones))]
        shade = rng.uniform(0.84, 1.12)
        # Compose each 3-lobed leaf from a central lobe + two flanking lateral lobes
        leaf_dist = np.full((sz, sz), 9.0, dtype=np.float32)
        for lobe_ang, l_scale, off_d in (
            (base_ang, 1.0, 0.0),
            (base_ang - 0.72, 0.78, 0.32 * sz_l),
            (base_ang + 0.72, 0.78, 0.32 * sz_l),
        ):
            ca, sa = math.cos(lobe_ang), math.sin(lobe_ang)
            lx_c = cx + ca * off_d * 0.4 - sa * (0.35 * sz_l if lobe_ang > base_ang else (-0.35 * sz_l if lobe_ang < base_ang else 0.0))
            ly_c = cy + sa * off_d * 0.4 + ca * (0.35 * sz_l if lobe_ang > base_ang else (-0.35 * sz_l if lobe_ang < base_ang else 0.0))
            du = (px - lx_c) * ca + (py - ly_c) * sa
            dv = -(px - lx_c) * sa + (py - ly_c) * ca
            rx = sz_l * l_scale
            ry = rx * 0.64
            d_l = np.sqrt((du / rx) ** 2 + (dv / ry) ** 2 + 1e-6)
            leaf_dist = np.minimum(leaf_dist, d_l)
        in_leaf = leaf_dist <= 1.0
        vein = (np.abs(leaf_dist - 0.15) < 0.06)
        alpha = np.where(in_leaf, np.maximum(alpha, np.clip((1.0 - leaf_dist) * 11.0, 0.0, 1.0)), alpha)
        lum_mod = shade * (1.06 - 0.22 * leaf_dist) * np.where(vein, 1.12, 1.0)
        r_ch = np.where(in_leaf, np.clip(tone[0] * lum_mod, 0.05, 0.90), r_ch)
        g_ch = np.where(in_leaf, np.clip(tone[1] * lum_mod, 0.12, 0.92), g_ch)
        b_ch = np.where(in_leaf, np.clip(tone[2] * lum_mod, 0.04, 0.80), b_ch)

    _write_rgba_png(IVY_TEX_PATH, np.stack([r_ch, g_ch, b_ch, alpha], axis=-1))
    return IVY_TEX_PATH


def make_ivy_materials() -> tuple[bpy.types.Material, bpy.types.Material]:
    """Create Blender 5.2 glTF-safe cutout alpha ivy foliage material + matte vine stem material."""
    tex_path = ensure_ivy_texture()

    mat_leaf = bpy.data.materials.get("PBR - Zibin climbing ivy foliage") or bpy.data.materials.new(name="PBR - Zibin climbing ivy foliage")
    mat_leaf.use_nodes = True
    nt = mat_leaf.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    img = bpy.data.images.load(str(tex_path), check_existing=True)
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.45
    nt.links.new(tex.outputs["Alpha"], gt.inputs[0])
    nt.links.new(gt.outputs[0], bsdf.inputs["Alpha"])

    mat_leaf.use_backface_culling = False
    if hasattr(mat_leaf, "blend_method"):
        mat_leaf.blend_method = "CLIP"

    mat_stem = bpy.data.materials.get("PBR - Zibin climbing vine stems") or bpy.data.materials.new(name="PBR - Zibin climbing vine stems")
    mat_stem.use_nodes = True
    nt_s = mat_stem.node_tree
    nt_s.nodes.clear()
    out_s = nt_s.nodes.new("ShaderNodeOutputMaterial")
    bsdf_s = nt_s.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_s.inputs["Base Color"].default_value = (0.17, 0.20, 0.11, 1.0)
    bsdf_s.inputs["Roughness"].default_value = 0.88
    nt_s.links.new(bsdf_s.outputs["BSDF"], out_s.inputs["Surface"])
    return mat_leaf, mat_stem


def make_uv_mesh_obj(
    name: str,
    verts: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    uvs_per_face: list[list[tuple[float, float]]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Create mesh object with explicit per-face [0..1] UVs preserved intact for alpha-cutout cards."""
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    uv_layer.active = True
    uv_layer.active_render = True
    for poly, f_uvs in zip(mesh.polygons, uvs_per_face):
        for li, uv in zip(poly.loop_indices, f_uvs):
            uv_layer.data[li].uv = uv
    obj = bpy.data.objects.new(name, mesh)
    obj["building_id"] = BID
    obj["building_name"] = BNAME
    obj["evidence"] = "v17_north_vines"
    col.objects.link(obj)
    return obj


def sbox(
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    tile_uv: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Create a sorted-bounds axis-aligned box."""
    return make_box(
        name,
        min(x0, x1),
        max(x0, x1),
        min(y0, y1),
        max(y0, y1),
        min(z0, z1),
        max(z0, z1),
        mat,
        col,
        BID,
        BNAME,
        tile_uv,
    )


def translate_objects_z(objs: list[bpy.types.Object], dz: float) -> None:
    """Translate mesh vertices in world Z cleanly without disturbing object origins."""
    for o in objs:
        for v in o.data.vertices:
            v.co.z += dz
        o.data.update()


def add_half_disc(
    name: str,
    cx: float,
    cy: float,
    radius: float,
    z0: float,
    z1: float,
    ang0_deg: float,
    ang1_deg: float,
    segments: int,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    tile_uv: tuple[float, float] = (1.5, 1.5),
) -> bpy.types.Object:
    """Create a solid semicircular slab/step (center + perimeter fan)."""
    verts: list[tuple[float, float, float]] = [(cx, cy, z0), (cx, cy, z1)]
    for k in range(segments + 1):
        a = math.radians(ang0_deg + (ang1_deg - ang0_deg) * k / segments)
        x = cx + radius * math.cos(a)
        y = cy + radius * math.sin(a)
        verts.append((x, y, z0))
        verts.append((x, y, z1))
    faces: list[tuple[int, ...]] = []
    for k in range(segments):
        b0 = 2 + k * 2
        b1 = 2 + (k + 1) * 2
        faces.append((0, b1, b0))
        faces.append((1, b0 + 1, b1 + 1))
        faces.append((b0, b1, b1 + 1, b0 + 1))
    last_b = 2 + segments * 2
    faces.append((last_b, 2, 3, last_b + 1))
    faces.append((0, last_b, last_b + 1, 1))
    return make_mesh_obj(name, verts, faces, mat, col, BID, BNAME, tile_uv)


def add_classical_window_bay(
    prefix: str,
    face_pos: float,
    center_coord: float,
    z0: float,
    z1: float,
    width: float,
    axis: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    with_transom: bool = True,
    with_outer_frame: bool = False,
) -> None:
    """Classical 2-light window (joinery frame + mullion + transom + glazing + projecting sill)."""
    hw = width * 0.5
    sill_pad = 0.05
    tz = z0 + 0.64 * (z1 - z0)
    if axis in ("N", "S"):
        sgn = 1.0 if axis == "N" else -1.0
        yw = face_pos
        sbox(f"{prefix} glaze", center_coord - hw, center_coord + hw, yw - 0.02 if sgn > 0 else yw - 0.05, yw + 0.05 if sgn > 0 else yw + 0.02, z0, z1, mats["glaze"], col, (1.2, 1.2))
        sbox(f"{prefix} sill", center_coord - hw - sill_pad, center_coord + hw + sill_pad, yw - 0.02 if sgn > 0 else yw - 0.11, yw + 0.11 if sgn > 0 else yw + 0.02, z0 - 0.08, z0, mats["trim"], col, (1.0, 1.0))
        sbox(f"{prefix} mullion", center_coord - 0.03, center_coord + 0.03, yw, yw + 0.07 * sgn, z0, z1, mats["joinery"], col, (0.5, 0.5))
        if with_transom:
            sbox(f"{prefix} transom", center_coord - hw, center_coord + hw, yw, yw + 0.07 * sgn, tz - 0.03, tz + 0.03, mats["joinery"], col, (0.5, 0.5))
        if with_outer_frame:
            sbox(f"{prefix} jambL", center_coord - hw - 0.05, center_coord - hw, yw, yw + 0.06 * sgn, z0, z1, mats["joinery"], col, (0.5, 0.5))
            sbox(f"{prefix} jambR", center_coord + hw, center_coord + hw + 0.05, yw, yw + 0.06 * sgn, z0, z1, mats["joinery"], col, (0.5, 0.5))
            sbox(f"{prefix} lintel", center_coord - hw - 0.06, center_coord + hw + 0.06, yw, yw + 0.08 * sgn, z1, z1 + 0.07, mats["trim"], col, (0.8, 0.8))
    else:
        sgn = 1.0 if axis == "E" else -1.0
        xw = face_pos
        sbox(f"{prefix} glaze", xw - 0.02 if sgn > 0 else xw - 0.05, xw + 0.05 if sgn > 0 else xw + 0.02, center_coord - hw, center_coord + hw, z0, z1, mats["glaze"], col, (1.2, 1.2))
        sbox(f"{prefix} sill", xw - 0.02 if sgn > 0 else xw - 0.11, xw + 0.11 if sgn > 0 else xw + 0.02, center_coord - hw - sill_pad, center_coord + hw + sill_pad, z0 - 0.08, z0, mats["trim"], col, (1.0, 1.0))
        sbox(f"{prefix} mullion", xw, xw + 0.07 * sgn, center_coord - 0.03, center_coord + 0.03, z0, z1, mats["joinery"], col, (0.5, 0.5))
        if with_transom:
            sbox(f"{prefix} transom", xw, xw + 0.07 * sgn, center_coord - hw, center_coord + hw, tz - 0.03, tz + 0.03, mats["joinery"], col, (0.5, 0.5))
        if with_outer_frame:
            sbox(f"{prefix} jambL", xw, xw + 0.06 * sgn, center_coord - hw - 0.05, center_coord - hw, z0, z1, mats["joinery"], col, (0.5, 0.5))
            sbox(f"{prefix} jambR", xw, xw + 0.06 * sgn, center_coord + hw, center_coord + hw + 0.05, z0, z1, mats["joinery"], col, (0.5, 0.5))
            sbox(f"{prefix} lintel", xw, xw + 0.08 * sgn, center_coord - hw - 0.06, center_coord + hw + 0.06, z1, z1 + 0.07, mats["trim"], col, (0.8, 0.8))


def add_spandrel_panel(
    prefix: str,
    face_pos: float,
    center_coord: float,
    z0: float,
    z1: float,
    width: float,
    axis: str,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Recessed plaster apron panel + central ornament between 1F and 2F windows."""
    hw = width * 0.5
    zc = 0.5 * (z0 + z1)
    if axis in ("N", "S"):
        sgn = 1.0 if axis == "N" else -1.0
        sbox(f"{prefix} frame", center_coord - hw, center_coord + hw, face_pos, face_pos + 0.06 * sgn, z0, z1, mats["trim"], col, (1.0, 1.0))
        sbox(f"{prefix} rosette", center_coord - 0.14, center_coord + 0.14, face_pos + 0.04 * sgn, face_pos + 0.09 * sgn, zc - 0.12, zc + 0.12, mats["apron"], col, (0.5, 0.5))
    else:
        sgn = 1.0 if axis == "E" else -1.0
        sbox(f"{prefix} frame", face_pos, face_pos + 0.06 * sgn, center_coord - hw, center_coord + hw, z0, z1, mats["trim"], col, (1.0, 1.0))
        sbox(f"{prefix} rosette", face_pos + 0.04 * sgn, face_pos + 0.09 * sgn, center_coord - 0.14, center_coord + 0.14, zc - 0.12, zc + 0.12, mats["apron"], col, (0.5, 0.5))


def add_prism_baluster(
    name: str,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    r_belly: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Lightweight 4-sided turned classical stone baluster (42 tris each)."""
    h = z1 - z0
    rings = [
        (z0, r_belly * 0.85),
        (z0 + 0.14 * h, r_belly * 0.62),
        (z0 + 0.44 * h, r_belly),
        (z0 + 0.72 * h, r_belly * 0.54),
        (z1 - 0.10 * h, r_belly * 0.72),
        (z1, r_belly * 0.85),
    ]
    verts: list[tuple[float, float, float]] = []
    for rz, r in rings:
        verts.extend([(cx - r, cy - r, rz), (cx + r, cy - r, rz), (cx + r, cy + r, rz), (cx - r, cy + r, rz)])
    faces: list[tuple[int, ...]] = [(0, 3, 2, 1)]
    for rk in range(len(rings) - 1):
        b0, b1 = rk * 4, (rk + 1) * 4
        for j in range(4):
            jn = (j + 1) % 4
            faces.append((b0 + j, b0 + jn, b1 + jn, b1 + j))
    top_b = (len(rings) - 1) * 4
    faces.append((top_b, top_b + 1, top_b + 2, top_b + 3))
    make_mesh_obj(name, verts, faces, mat, col, BID, BNAME, (0.6, 0.6))


def add_gable_rake_pair(
    name: str,
    to_world_fn,
    hw: float,
    y0: float,
    y1: float,
    z_eave: float,
    z_apex: float,
    band_z: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object:
    """Single watertight mitered gable chevron mesh (zero apex overlap or eave notches)."""
    prof = [
        (-hw, z_eave),
        (0.0, z_apex),
        (hw, z_eave),
        (hw, z_eave + band_z),
        (0.0, z_apex + band_z),
        (-hw, z_eave + band_z),
    ]
    verts = [to_world_fn(lx, y0, lz) for lx, lz in prof] + [to_world_fn(lx, y1, lz) for lx, lz in prof]
    faces = [
        (0, 1, 4, 5), (1, 2, 3, 4),
        (11, 10, 7, 6), (10, 9, 8, 7),
        (5, 4, 10, 11), (4, 3, 9, 10),
        (0, 6, 7, 1), (1, 7, 8, 2),
        (0, 5, 11, 6), (2, 8, 9, 3),
    ]
    return make_mesh_obj(name, verts, faces, mat, col, BID, BNAME, (1.0, 1.0))


def add_gable_dormer_unburied(
    prefix: str,
    cx: float,
    cy: float,
    facing: str,
    z_surf: float,
    slope_tan: float,
    width: float,
    win_h: float,
    peak_over_win: float,
    depth_in: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Zero-burial crisp triangular-gable dormer seated cleanly on roof surface z_surf."""
    hw = width * 0.5
    sill_z = z_surf + 0.10
    wall_h_top = sill_z + win_h + 0.12
    peak_z = wall_h_top + peak_over_win
    base_z = z_surf - 0.22

    def to_world(lx: float, ly: float, wz: float) -> tuple[float, float, float]:
        if facing == "S":
            return (cx + lx, cy - ly, wz)
        if facing == "N":
            return (cx - lx, cy + ly, wz)
        if facing == "W":
            return (cx - ly, cy - lx, wz)
        return (cx + ly, cy + lx, wz)

    def wpts(pts: list[tuple[float, float, float]]) -> list[tuple[float, float, float]]:
        return [to_world(x, y, z) for x, y, z in pts]

    needed_in = max(depth_in, (peak_z + 0.25 - z_surf) / max(slope_tan, 0.35))
    z_back_bot = z_surf + needed_in * slope_tan - 0.35

    verts = wpts([
        (-hw, 0.0, base_z), (hw, 0.0, base_z), (hw, 0.0, wall_h_top), (0.0, 0.0, peak_z), (-hw, 0.0, wall_h_top),
        (-hw, -needed_in, z_back_bot), (hw, -needed_in, z_back_bot), (hw, -needed_in, wall_h_top), (0.0, -needed_in, peak_z), (-hw, -needed_in, wall_h_top),
    ])
    faces = [
        (0, 1, 2, 4), (4, 2, 3),
        (9, 7, 6, 5), (8, 7, 9),
        (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0), (0, 5, 6, 1),
    ]
    make_mesh_obj(f"{prefix} body", verts, faces, mats["plaster"], col, BID, BNAME, (1.8, 1.8))

    pil_w = 0.14
    for sx in (-1, 1):
        px0 = sx * (hw - pil_w * 0.5)
        pv = wpts([
            (px0 - pil_w * 0.5, -0.02, sill_z - 0.06), (px0 + pil_w * 0.5, -0.02, sill_z - 0.06),
            (px0 + pil_w * 0.5, 0.06, sill_z - 0.06), (px0 - pil_w * 0.5, 0.06, sill_z - 0.06),
            (px0 - pil_w * 0.5, -0.02, wall_h_top), (px0 + pil_w * 0.5, -0.02, wall_h_top),
            (px0 + pil_w * 0.5, 0.06, wall_h_top), (px0 - pil_w * 0.5, 0.06, wall_h_top),
        ])
        pf = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        make_mesh_obj(f"{prefix} pil {sx}", pv, pf, mats["trim"], col, BID, BNAME, (1.0, 1.0))

    gw = width * 0.64
    gh = win_h
    gv = wpts([
        (-gw * 0.5, 0.01, sill_z), (gw * 0.5, 0.01, sill_z), (gw * 0.5, 0.05, sill_z), (-gw * 0.5, 0.05, sill_z),
        (-gw * 0.5, 0.01, sill_z + gh), (gw * 0.5, 0.01, sill_z + gh), (gw * 0.5, 0.05, sill_z + gh), (-gw * 0.5, 0.05, sill_z + gh),
    ])
    gf = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    make_mesh_obj(f"{prefix} glass", gv, gf, mats["glaze"], col, BID, BNAME, (1.0, 1.0))

    mv = wpts([
        (-0.028, 0.02, sill_z), (0.028, 0.02, sill_z), (0.028, 0.065, sill_z), (-0.028, 0.065, sill_z),
        (-0.028, 0.02, sill_z + gh), (0.028, 0.02, sill_z + gh), (0.028, 0.065, sill_z + gh), (-0.028, 0.065, sill_z + gh),
    ])
    make_mesh_obj(f"{prefix} mullion", mv, gf, mats["joinery"], col, BID, BNAME, (0.5, 0.5))

    sv = wpts([
        (-(gw * 0.5 + 0.06), -0.02, sill_z - 0.07), (gw * 0.5 + 0.06, -0.02, sill_z - 0.07),
        (gw * 0.5 + 0.06, 0.11, sill_z - 0.07), (-(gw * 0.5 + 0.06), 0.11, sill_z - 0.07),
        (-(gw * 0.5 + 0.06), -0.02, sill_z), (gw * 0.5 + 0.06, -0.02, sill_z),
        (gw * 0.5 + 0.06, 0.11, sill_z), (-(gw * 0.5 + 0.06), 0.11, sill_z),
    ])
    make_mesh_obj(f"{prefix} sill", sv, gf, mats["trim"], col, BID, BNAME, (0.8, 0.8))

    t_over = 0.09
    t_fwd = 0.16
    t_r = 0.10
    hv = wpts([
        (-hw - 0.06, 0.0, wall_h_top - 0.04), (hw + 0.06, 0.0, wall_h_top - 0.04),
        (hw + 0.06, 0.11, wall_h_top - 0.04), (-hw - 0.06, 0.11, wall_h_top - 0.04),
        (-hw - 0.06, 0.0, wall_h_top + 0.07), (hw + 0.06, 0.0, wall_h_top + 0.07),
        (hw + 0.06, 0.11, wall_h_top + 0.07), (-hw - 0.06, 0.11, wall_h_top + 0.07),
    ])
    make_mesh_obj(f"{prefix} lintel", hv, gf, mats["trim"], col, BID, BNAME, (0.8, 0.8))

    rv = wpts([
        (-(hw + t_over), t_fwd - 0.04, wall_h_top - 0.02), (0.0, t_fwd - 0.04, peak_z + 0.04), ((hw + t_over), t_fwd - 0.04, wall_h_top - 0.02),
        (-(hw + t_over), -needed_in, wall_h_top - 0.02), (0.0, -needed_in, peak_z + 0.04), ((hw + t_over), -needed_in, wall_h_top - 0.02),
        (-(hw + t_over), t_fwd - 0.04, wall_h_top - 0.02 + t_r), (0.0, t_fwd - 0.04, peak_z + 0.04 + t_r), ((hw + t_over), t_fwd - 0.04, wall_h_top - 0.02 + t_r),
        (-(hw + t_over), -needed_in, wall_h_top - 0.02 + t_r), (0.0, -needed_in, peak_z + 0.04 + t_r), ((hw + t_over), -needed_in, wall_h_top - 0.02 + t_r),
    ])
    rf = [
        (6, 7, 10, 9), (7, 8, 11, 10),
        (0, 1, 7, 6), (1, 2, 8, 7),
        (3, 9, 10, 4), (4, 10, 11, 5),
        (0, 6, 9, 3), (2, 5, 11, 8), (0, 3, 4, 1), (1, 4, 5, 2),
    ]
    make_mesh_obj(f"{prefix} roof", rv, rf, mats["roof"], col, BID, BNAME, (1.4, 1.4))

    add_gable_rake_pair(
        f"{prefix} barge", to_world, hw + t_over + 0.03,
        t_fwd + 0.03, t_fwd - 0.14, wall_h_top - 0.04, peak_z + 0.01, 0.12,
        mats["trim"], col,
    )
    for sx in (-1, 1):
        make_beam(f"{prefix} red cheek {sx}", to_world(sx * (hw + t_over - 0.01), t_fwd - 0.02, wall_h_top - 0.05), to_world(sx * (hw + t_over - 0.01), -needed_in * 0.6, wall_h_top - 0.05), 0.03, 0.04, mats["red"], col, BID, BNAME, (0.6, 0.6))


def add_angled_hip_roof(
    prefix: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    rx0: float,
    ry0: float,
    rx1: float,
    ry1: float,
    z_eave: float,
    z_ridge: float,
    mat_roof: bpy.types.Material,
    mat_cap: bpy.types.Material,
    col: bpy.types.Collection,
    thick: float = 0.16,
) -> None:
    """Create a watertight hipped slate roof + zinc caps."""
    top = [
        (x0, y0, z_eave), (x1, y0, z_eave), (x1, y1, z_eave), (x0, y1, z_eave),
        (rx0, ry0, z_ridge), (rx1, ry1, z_ridge),
    ]
    bot = [(x, y, z - thick) for x, y, z in top[:4]]
    verts = top + bot
    if abs(rx1 - rx0) >= abs(ry1 - ry0):
        faces = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
        caps = [
            ((rx0, ry0, z_ridge + 0.04), (rx1, ry1, z_ridge + 0.04)),
            ((x0, y0, z_eave + 0.03), (rx0, ry0, z_ridge + 0.04)),
            ((x0, y1, z_eave + 0.03), (rx0, ry0, z_ridge + 0.04)),
            ((x1, y0, z_eave + 0.03), (rx1, ry1, z_ridge + 0.04)),
            ((x1, y1, z_eave + 0.03), (rx1, ry1, z_ridge + 0.04)),
        ]
    else:
        faces = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
        caps = [
            ((rx0, ry0, z_ridge + 0.04), (rx1, ry1, z_ridge + 0.04)),
            ((x0, y0, z_eave + 0.03), (rx0, ry0, z_ridge + 0.04)),
            ((x1, y0, z_eave + 0.03), (rx0, ry0, z_ridge + 0.04)),
            ((x0, y1, z_eave + 0.03), (rx1, ry1, z_ridge + 0.04)),
            ((x1, y1, z_eave + 0.03), (rx1, ry1, z_ridge + 0.04)),
        ]
    faces.extend([(0, 6, 7, 1), (1, 7, 8, 2), (2, 8, 9, 3), (3, 9, 6, 0), (6, 9, 8, 7)])
    make_mesh_obj(prefix, verts, faces, mat_roof, col, BID, BNAME, (1.5, 1.5))
    for i, (p0, p1) in enumerate(caps):
        make_beam(f"{prefix} cap {i}", p0, p1, 0.06, 0.05, mat_cap, col, BID, BNAME, (1.0, 1.0))


def build_front_compound_and_balcony(
    mats: dict[str, bpy.types.Material],
    col_main: bpy.types.Collection,
    col_ped: bpy.types.Collection,
    col_porch: bpy.types.Collection,
) -> None:
    """Rebuild v17 wider front End Pavilions aligned at Y=-11.00 + 2-set Recessed Wings + Triangle/Trapezoid roof."""
    for side in (-1, 1):
        # A1. L-shaped End Pavilions: wide on South (|X|=13.30..21.20, Y=-11.00..-4.15), stepped to |X|=15.20..21.20 on North (Y=-4.15..+2.10)
        px0, px1 = (-21.20, -13.30) if side < 0 else (13.30, 21.20)
        nx0, nx1 = (-21.20, -15.20) if side < 0 else (15.20, 21.20)
        p_center = 0.5 * (px0 + px1)
        sbox(f"End pavilion {side} walls S", px0, px1, -11.00, -4.15, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_main, (2.0, 2.0))
        sbox(f"End pavilion {side} walls N", nx0, nx1, -4.15, 2.10, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_main, (2.0, 2.0))
        sbox(f"End pavilion {side} plinth S", px0 - (0.07 if side < 0 else 0.0), px1 + (0.07 if side > 0 else 0.0), -11.08, -4.15, 0.0, Z_WALL_BASE, mats["trim"], col_main, (2.0, 2.0))
        sbox(f"End pavilion {side} plinth N", nx0 - (0.07 if side < 0 else 0.0), nx1 + (0.07 if side > 0 else 0.0), -4.15, 2.16, 0.0, Z_WALL_BASE, mats["trim"], col_main, (2.0, 2.0))
        sbox(f"End pavilion {side} S cornice", px0 - 0.14, px1 + 0.14, -11.24, -10.96, Z_EAVE - 0.24, Z_EAVE - 0.02, mats["trim"], col_main, (1.5, 1.5))
        sbox(f"End pavilion {side} outer cornice", (px0 - 0.24 if side < 0 else px1 - 0.04), (px0 + 0.04 if side < 0 else px1 + 0.24), -11.24, 2.26, Z_EAVE - 0.24, Z_EAVE - 0.02, mats["trim"], col_main, (1.5, 1.5))
        sbox(f"End pavilion {side} return cornice", (px1 - 0.04 if side < 0 else px0 - 0.20), (px1 + 0.20 if side < 0 else px0 + 0.04), -11.24, -9.96, Z_EAVE - 0.24, Z_EAVE - 0.02, mats["trim"], col_main, (1.5, 1.5))
        sbox(f"End pavilion {side} N cornice", nx0 - 0.14, nx1 + 0.14, 2.06, 2.26, Z_EAVE - 0.24, Z_EAVE - 0.02, mats["trim"], col_main, (1.5, 1.5))

        # 3 Front classical pilasters (corners + central divider between the 2 sets of dual windows)
        for pi, px in enumerate((side * 13.52, side * 17.25, side * 20.96)):
            sbox(f"End pavilion {side} S pil {pi}", px - 0.13, px + 0.13, -11.14, -10.98, Z_WALL_BASE, Z_EAVE - 0.24, mats["trim"], col_main, (1.0, 1.0))
            sbox(f"End pavilion {side} S pil cap {pi}", px - 0.19, px + 0.19, -11.20, -10.98, Z_EAVE - 0.42, Z_EAVE - 0.22, mats["trim"], col_main, (0.8, 0.8))

        # 2 sets of dual windows per floor on South face of End Pavilion (4 windows per floor!)
        for bi, bx in enumerate((side * 14.64, side * 16.12, side * 18.36, side * 19.84)):
            for fl, z0, z1 in ((1, 0.70, 3.40), (2, 4.92, 7.28)):
                add_classical_window_bay(f"Pavilion S {side} b{bi} f{fl}", -11.00, bx, z0, z1, 1.00, "S", mats, col_main, with_outer_frame=True)
            add_spandrel_panel(f"Pavilion S {side} b{bi} apron", -11.00, bx, 4.02, 4.72, 1.06, "S", mats, col_main)

        # Outer W/E side facade (|X| = 21.20, Y = -11.00 .. +2.10): 3 pairs = 6 windows/floor + 4 classical pilasters
        outer_x = px0 if side < 0 else px1
        outer_ax = "W" if side < 0 else "E"
        px_p0, px_p1 = sorted((outer_x - 0.02 * side, outer_x + 0.14 * side))
        px_c0, px_c1 = sorted((outer_x - 0.02 * side, outer_x + 0.20 * side))
        for pi, py in enumerate((-10.76, -6.55, -2.35, 1.86)):
            sbox(f"Pavilion outer {side} pil {pi}", px_p0, px_p1, py - 0.13, py + 0.13, Z_WALL_BASE, Z_EAVE - 0.24, mats["trim"], col_main, (1.0, 1.0))
            sbox(f"Pavilion outer {side} pil cap {pi}", px_c0, px_c1, py - 0.19, py + 0.19, Z_EAVE - 0.42, Z_EAVE - 0.22, mats["trim"], col_main, (0.8, 0.8))
        for bi, by in enumerate((-9.42, -7.89, -5.22, -3.68, -1.01, 0.52)):
            for fl, z0, z1 in ((1, 0.70, 3.40), (2, 4.92, 7.28)):
                add_classical_window_bay(f"Pavilion outer {side} b{bi} f{fl}", outer_x, by, z0, z1, 1.02, outer_ax, mats, col_main, with_outer_frame=True)
            add_spandrel_panel(f"Pavilion outer {side} b{bi} apron", outer_x, by, 4.02, 4.72, 1.08, outer_ax, mats, col_main)

        # 3 classical pilasters + caps on 6.00m wide blind North pavilion wall (|X| = 15.20..21.20) facing E/W opening
        for pi, px in enumerate((side * 15.36, side * 18.20, side * 21.04)):
            sbox(f"End pavilion {side} N pilaster {pi}", px - 0.15, px + 0.15, 2.08, 2.21, Z_WALL_BASE, Z_EAVE - 0.18, mats["trim"], col_main, (1.0, 1.0))
            sbox(f"End pavilion {side} N pilaster cap {pi}", px - 0.21, px + 0.21, 2.08, 2.26, Z_EAVE - 0.36, Z_EAVE - 0.16, mats["trim"], col_main, (0.8, 0.8))

        # Pavilion red fascia & white soffit matched cleanly to L-footprint
        ex0, ex1 = (-21.52, -13.00) if side < 0 else (13.00, 21.52)
        nf0, nf1 = (-21.52, -15.00) if side < 0 else (15.00, 21.52)
        inner_x = ex1 if side < 0 else ex0
        outer_x_f = ex0 if side < 0 else ex1
        sbox(f"Pav red fascia S {side}", ex0 - 0.03, ex1 + 0.03, -11.38, -11.18, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
        sbox(f"Pav red fascia N {side}", nf0 - 0.03, nf1 + 0.03, 2.28, 2.48, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
        if side < 0:
            sbox(f"Pav red fascia outer {side}", outer_x_f - 0.03, outer_x_f + 0.14, -11.18, 2.28, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
            sbox(f"Pav red fascia return {side}", inner_x - 0.14, inner_x + 0.03, -11.18, -10.30, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
            sbox(f"Pav red fascia N step {side}", -15.20, -15.00, 1.88, 2.28, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
        else:
            sbox(f"Pav red fascia outer {side}", outer_x_f - 0.14, outer_x_f + 0.03, -11.18, 2.28, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
            sbox(f"Pav red fascia return {side}", inner_x - 0.03, inner_x + 0.14, -11.18, -10.30, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
            sbox(f"Pav red fascia N step {side}", 15.00, 15.20, 1.88, 2.28, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_main)
        sbox(f"Pav soffit S {side}", px0, px1, -11.20, -10.98, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_main)
        sbox(f"Pav soffit N {side}", nx0, nx1, 2.08, 2.30, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_main)
        sbox(f"Pav soffit outer {side}", outer_x_f, px0 if side < 0 else px1, -11.00, 2.10, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_main)

        # A2. Recessed Connecting Wing (|X| = 9.20..13.30 S & 9.20..15.20 N, Y = -10.00..+1.45) + Inner-Side Transition Mass (|X| = 5.60..9.20)
        wx0, wx1 = (-13.30, -9.20) if side < 0 else (9.20, 13.30)
        sbox(f"Recessed wing {side} walls", wx0, wx1, -10.00, 1.45, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_main, (2.0, 2.0))
        sbox(f"Recessed wing {side} plinth", wx0, wx1, -10.07, 1.51, 0.0, Z_WALL_BASE, mats["trim"], col_main, (2.0, 2.0))
        wex0, wex1 = (-15.20, -13.30) if side < 0 else (13.30, 15.20)
        sbox(f"Recessed wing {side} ext N walls", wex0, wex1, -4.15, 1.45, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_main, (2.0, 2.0))
        sbox(f"Recessed wing {side} ext N plinth", wex0, wex1, -4.15, 1.51, 0.0, Z_WALL_BASE, mats["trim"], col_main, (2.0, 2.0))

        ix0, ix1 = (-9.20, -5.60) if side < 0 else (5.60, 9.20)
        sbox(f"Flank lower {side} walls", ix0, ix1, -10.00, 2.40, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_main, (2.0, 2.0))
        sbox(f"Flank lower {side} plinth", ix0, ix1, -10.07, 2.46, 0.0, Z_WALL_BASE, mats["trim"], col_main, (2.0, 2.0))
        sbox(f"Flank 3F attic {side} walls", ix0, ix1, -9.85, 2.10, Z_EAVE, 10.42, mats["plaster"], col_main, (1.8, 1.8))

        # Recessed Wing front cornice & 3 vertical pilasters separating the 2 dual-window pairs!
        rx_a, rx_b = (-13.30, -5.60) if side < 0 else (5.60, 13.30)
        sbox(f"Recessed wing {side} S cornice", rx_a, rx_b, -10.22, -9.96, Z_EAVE - 0.24, Z_EAVE - 0.02, mats["trim"], col_main, (1.5, 1.5))
        for pi, px in enumerate((side * 5.76, side * 9.45, side * 13.16)):
            sbox(f"Recessed wing {side} S pil {pi}", px - 0.12, px + 0.12, -10.13, -9.98, Z_WALL_BASE, Z_EAVE - 0.24, mats["trim"], col_main, (1.0, 1.0))
            sbox(f"Recessed wing {side} S pil cap {pi}", px - 0.18, px + 0.18, -10.18, -9.98, Z_EAVE - 0.42, Z_EAVE - 0.22, mats["trim"], col_main, (0.8, 0.8))

        # 2 sets of dual windows per floor on Recessed Wing (Inner Pair |X|=6.86, 8.34; Outer Pair |X|=10.56, 12.04)
        for bi, bx in enumerate((side * 6.86, side * 8.34, side * 10.56, side * 12.04)):
            for fl, z0, z1 in ((1, 0.70, 3.40), (2, 4.92, 7.28)):
                add_classical_window_bay(f"Wing S {side} b{bi} f{fl}", -10.00, bx, z0, z1, 1.00, "S", mats, col_main, with_outer_frame=True)
            add_spandrel_panel(f"Wing S {side} b{bi} apron", -10.00, bx, 4.02, 4.72, 1.06, "S", mats, col_main)

        # Flanking wing courtyard-facing 1F & 2F windows (3 bays at |X|=10.45, 12.40, 14.35, North Y=+1.45)
        for bi, bx in enumerate((side * 10.45, side * 12.40, side * 14.35)):
            for fl, z0, z1 in ((1, 0.72, 3.35), (2, 4.92, 7.28)):
                add_classical_window_bay(f"Front wing rear {side} b{bi} f{fl}", 1.45, bx, z0, z1, 1.08, "N", mats, col_main)
            add_spandrel_panel(f"Front wing rear {side} b{bi} apron", 1.45, bx, 4.02, 4.70, 1.14, "N", mats, col_main)

        # Wing front & rear red fascia + white soffit
        wfx0, wfx1 = (-13.00, -5.85) if side < 0 else (5.85, 13.00)
        wrx0, wrx1 = (-15.05, -9.20) if side < 0 else (9.20, 15.05)
        sbox(f"Wing red fascia S {side}", wfx0, wfx1, -10.48, -10.28, Z_EAVE - 0.22, Z_EAVE + 0.03, mats["red"], col_main)
        sbox(f"Wing soffit S {side}", wfx0, wfx1, -10.30, -9.98, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_main)
        sbox(f"Wing red fascia N {side}", wrx0, wrx1, 1.68, 1.88, Z_EAVE - 0.22, Z_EAVE + 0.03, mats["red"], col_main)
        sbox(f"Wing soffit N {side}", wrx0, wrx1, 1.42, 1.70, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_main)

        # Inner-side 3F attic outer pilaster & 2 unburied windows (aligned 1:1 above Wing Inner Pair |X|=6.86, 8.34!)
        outer_ax_p = side * 9.06
        sbox(f"Flank attic {side} outer pil", outer_ax_p - 0.16, outer_ax_p + 0.16, -9.95, -9.83, 8.98, Z_TRAP_EAVE - 0.10, mats["trim"], col_main, (1.0, 1.0))
        sbox(f"Flank attic {side} outer pil cap", outer_ax_p - 0.20, outer_ax_p + 0.20, -9.98, -9.83, Z_TRAP_EAVE - 0.30, Z_TRAP_EAVE - 0.10, mats["trim"], col_main, (0.8, 0.8))
        for ai, ax in enumerate((side * 8.34, side * 6.86)):
            add_classical_window_bay(f"Flank attic {side} win {ai}", -9.85, ax, 9.28, 10.20, 0.88, "S", mats, col_main, with_transom=False)

        # Courtyard-facing windows on 3F & lower flanks at North Y=+2.40
        for ai, ax in enumerate((side * 8.34, side * 6.86)):
            add_classical_window_bay(f"Trapezoid rear flank {side} {ai} f1", 2.40, ax, 0.72, 3.35, 1.02, "N", mats, col_main)
            add_classical_window_bay(f"Trapezoid rear flank {side} {ai} f2", 2.40, ax, 4.92, 7.28, 1.02, "N", mats, col_main)
            add_classical_window_bay(f"Trapezoid rear flank {side} {ai} f3", 2.40, ax, 9.05, 10.20, 0.96, "N", mats, col_main, with_transom=False)

    # B. Central Bay Lower Wall (1F-2F) + Sunken 3F Balcony + 4 Continuous Piers + Pediment (02_CENTRAL_PEDIMENT_BAY)
    sbox("Central 1-2F lower walls", -5.60, 5.60, -11.00, 2.40, Z_WALL_BASE, 8.50, mats["plaster"], col_ped, (2.0, 2.0))
    sbox("Central lower plinth", -5.68, 5.68, -11.07, 2.46, 0.0, Z_WALL_BASE, mats["trim"], col_ped, (2.0, 2.0))

    sbox("Central 3F cornice band", -5.78, 5.78, -11.24, -10.94, 8.46, 8.68, mats["trim"], col_ped, (1.2, 1.2))
    sbox("Central 3F sunken balcony deck", -5.60, 5.60, -11.00, -9.82, 8.46, 8.64, mats["trim"], col_ped, (1.5, 1.5))

    pier_xs = (-5.36, -1.76, 1.76, 5.36)
    for pi, px in enumerate(pier_xs):
        sbox(f"Central 2F pilaster shaft {pi}", px - 0.14, px + 0.14, -11.15, -10.98, 4.20, 8.46, mats["trim"], col_ped, (1.0, 1.0))
        sbox(f"Central 2F pilaster cap {pi}", px - 0.20, px + 0.20, -11.21, -10.98, 8.26, 8.46, mats["trim"], col_ped, (0.8, 0.8))

    sbox("Central 3F sunken wall", -5.60, 5.60, -9.85, -3.75, 8.64, Z_PED_EAVE, mats["plaster"], col_ped, (1.8, 1.8))
    sbox("Central 3F rear attic wall", -5.60, 5.60, -3.75, 2.40, 8.64, 10.42, mats["plaster"], col_ped, (1.8, 1.8))
    sbox("Central 3F loggia ceiling soffit", -5.60, 5.60, -11.00, -9.85, 10.92, Z_PED_EAVE, mats["plaster"], col_ped, (1.5, 1.5))

    for pi, px in enumerate(pier_xs):
        y_back = -9.83 if pi in (0, 3) else -10.66
        sbox(f"Central 3F pier {pi}", px - 0.26, px + 0.26, -11.04, y_back, 8.64, Z_PED_EAVE - 0.04, mats["plaster"], col_ped, (1.2, 1.2))
        sbox(f"Central 3F pier cap {pi}", px - 0.30, px + 0.30, -11.10, -10.62, Z_PED_EAVE - 0.26, Z_PED_EAVE - 0.02, mats["trim"], col_ped, (0.8, 0.8))
        sbox(f"Central 3F pier tablet {pi}", px - 0.18, px + 0.18, -11.08, -11.00, 10.22, 10.68, mats["apron"], col_ped, (0.6, 0.6))

    for bi, (bx0, bx1) in enumerate(((-5.10, -2.02), (-1.50, 1.50), (2.02, 5.10))):
        sbox(f"Central 3F rail bot {bi}", bx0, bx1, -10.96, -10.74, 8.64, 8.76, mats["trim"], col_ped, (1.0, 1.0))
        sbox(f"Central 3F rail top {bi}", bx0, bx1, -10.99, -10.71, 9.28, 9.42, mats["trim"], col_ped, (1.0, 1.0))
        n_bal = 8
        for ki in range(n_bal):
            bx = bx0 + (bx1 - bx0) * (ki + 0.5) / n_bal
            add_prism_baluster(f"Central 3F baluster {bi}-{ki}", bx, -10.85, 8.76, 9.28, 0.055, mats["trim"], col_ped)

    for wi, wx in enumerate((-4.40, -2.64, -0.88, 0.88, 2.64, 4.40)):
        add_classical_window_bay(f"Central 3F sunken win {wi}", -9.85, wx, 8.78, 10.70, 0.94, "S", mats, col_ped, with_transom=True)
    for px in (-3.52, -1.76, 1.76, 3.52):
        sbox(f"Central 3F inner pil {px:.2f}", px - 0.13, px + 0.13, -9.95, -9.83, 8.64, 10.92, mats["trim"], col_ped, (1.0, 1.0))

    sbox("Pediment horizontal cornice", -5.88, 5.88, -11.18, -10.78, Z_PED_EAVE - 0.10, Z_PED_EAVE + 0.10, mats["trim"], col_ped, (1.2, 1.2))
    tv = [
        (-5.65, -10.88, Z_PED_EAVE + 0.06), (5.65, -10.88, Z_PED_EAVE + 0.06), (0.0, -10.88, Z_PED_PEAK + 0.06),
        (-5.65, -10.60, Z_PED_EAVE + 0.06), (5.65, -10.60, Z_PED_EAVE + 0.06), (0.0, -10.60, Z_PED_PEAK + 0.06),
    ]
    make_mesh_obj(
        "Pediment tympanum wall",
        tv,
        [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)],
        mats["plaster"],
        col_ped,
        BID,
        BNAME,
        (1.8, 1.8),
    )
    add_gable_rake_pair(
        "Pediment outer raking cornice",
        lambda lx, ly, lz: (lx, ly, lz),
        5.94, -11.14, -10.90, Z_PED_EAVE - 0.04, Z_PED_PEAK - 0.02, 0.24,
        mats["trim"], col_ped,
    )
    add_gable_rake_pair(
        "Pediment inner raking cornice",
        lambda lx, ly, lz: (lx, ly, lz),
        3.52, -11.02, -10.88, 11.96, 14.32, 0.13,
        mats["trim"], col_ped,
    )

    for px, z_top in ((-1.76, 13.52), (1.76, 13.52), (-3.50, 12.22), (3.50, 12.22)):
        sbox(f"Pediment divider {px:.2f}", px - 0.16, px + 0.16, -10.96, -10.84, Z_PED_EAVE + 0.08, z_top, mats["trim"], col_ped, (0.8, 0.8))
    for wi, wx in enumerate((-0.86, 0.86)):
        add_classical_window_bay(f"Pediment 4F win {wi}", -10.88, wx, 11.68, 13.06, 0.94, "S", mats, col_ped, with_transom=False)
        add_spandrel_panel(f"Pediment 4F apron {wi}", -10.88, wx, 11.24, 11.58, 0.96, "S", mats, col_ped)
    for sx in (-1, 1):
        sbox(f"Pediment wing tablet {sx}", sx * 2.75 - 0.42, sx * 2.75 + 0.42, -10.94, -10.84, 11.45, 12.15, mats["apron"], col_ped, (0.6, 0.6))
        sbox(f"Pediment outer tablet {sx}", sx * 1.76 - 0.14, sx * 1.76 + 0.14, -10.99, -10.91, 12.88, 13.34, mats["apron"], col_ped, (0.5, 0.5))

    n_med = 12
    med_v = []
    for rc in (0.24, 0.36):
        for y_off in (-10.98, -10.86):
            for k in range(n_med):
                a = 2.0 * math.pi * k / n_med
                med_v.append((rc * math.cos(a), y_off, 13.75 + rc * math.sin(a)))
    med_f = []
    for k in range(n_med):
        kn = (k + 1) % n_med
        a0, a1, b0, b1 = k, kn, n_med + k, n_med + kn
        c0, c1, d0, d1 = 2 * n_med + k, 2 * n_med + kn, 3 * n_med + k, 3 * n_med + kn
        med_f.extend([(a0, a1, c1, c0), (b1, b0, d0, d1), (a0, c0, d0, b0), (c0, c1, d1, d0)])
    make_mesh_obj("Pediment wreath medallion", med_v, med_f, mats["trim"], col_ped, BID, BNAME, (0.5, 0.5))

    # C. Widened Backing Central Hipped Trapezoid Slate Roof covering |X| <= 9.42 cleanly!
    y_step = -9.25
    z_step = Z_TRAP_EAVE + (y_step - (-10.30)) * (Z_TRAP_RIDGE - Z_TRAP_EAVE) / (-3.75 - (-10.30))
    th = 0.18
    tr_x = 9.42
    tr_top = [
        (-tr_x, -10.30, Z_TRAP_EAVE),
        (-5.65, -10.30, Z_TRAP_EAVE),
        (-5.65, y_step, z_step),
        (5.65, y_step, z_step),
        (5.65, -10.30, Z_TRAP_EAVE),
        (tr_x, -10.30, Z_TRAP_EAVE),
        (tr_x, 2.80, Z_TRAP_EAVE),
        (-tr_x, 2.80, Z_TRAP_EAVE),
        (-3.55, -3.75, Z_TRAP_RIDGE),
        (3.55, -3.75, Z_TRAP_RIDGE),
    ]
    n_tr = len(tr_top)
    tr_bot = [(x, y, z - th) for x, y, z in tr_top[:8]] + [(-3.55, -3.75, Z_TRAP_RIDGE - th), (3.55, -3.75, Z_TRAP_RIDGE - th)]
    tr_v = tr_top + tr_bot
    tr_f = [
        (0, 1, 2, 8), (2, 3, 9, 8), (4, 5, 9, 3),
        (5, 6, 9), (6, 7, 8, 9), (7, 0, 8),
    ]
    for i in range(8):
        j = (i + 1) % 8
        tr_f.append((i, n_tr + i, n_tr + j, j))
    make_mesh_obj("Central backing trapezoid slate roof", tr_v, tr_f, mats["roof"], col_main, BID, BNAME, (1.5, 1.5))
    for i, (p0, p1) in enumerate([
        ((-3.55, -3.75, Z_TRAP_RIDGE + 0.04), (3.55, -3.75, Z_TRAP_RIDGE + 0.04)),
        ((-tr_x, -10.30, Z_TRAP_EAVE + 0.03), (-3.55, -3.75, Z_TRAP_RIDGE + 0.04)),
        ((-tr_x, 2.80, Z_TRAP_EAVE + 0.03), (-3.55, -3.75, Z_TRAP_RIDGE + 0.04)),
        ((tr_x, -10.30, Z_TRAP_EAVE + 0.03), (3.55, -3.75, Z_TRAP_RIDGE + 0.04)),
        ((tr_x, 2.80, Z_TRAP_EAVE + 0.03), (3.55, -3.75, Z_TRAP_RIDGE + 0.04)),
    ]):
        make_beam(f"Central backing trapezoid slate roof cap {i}", p0, p1, 0.06, 0.05, mats["trim"], col_main, BID, BNAME, (1.0, 1.0))

    for side in (-1, 1):
        tx0, tx1 = (-9.48, -5.65) if side < 0 else (5.65, 9.48)
        ex = side * 9.40
        sbox(f"Trap red fascia S {side}", tx0, tx1, -10.37, -10.20, Z_TRAP_EAVE - 0.22, Z_TRAP_EAVE + 0.02, mats["red"], col_main)
        sbox(f"Trap soffit S {side}", tx0, tx1, -10.22, -9.83, Z_TRAP_EAVE - 0.20, Z_TRAP_EAVE - 0.02, mats["plaster"], col_main)
        sbox(f"Trap red fascia side {side}", ex - 0.09, ex + 0.09, -10.20, 2.68, Z_TRAP_EAVE - 0.22, Z_TRAP_EAVE + 0.02, mats["red"], col_main)
        sbox(f"Trap soffit side {side}", side * 9.20, side * 9.39, -9.85, 2.70, Z_TRAP_EAVE - 0.20, Z_TRAP_EAVE - 0.02, mats["plaster"], col_main)
    sbox("Trap red fascia N", -9.48, 9.48, 2.68, 2.86, Z_TRAP_EAVE - 0.22, Z_TRAP_EAVE + 0.02, mats["red"], col_main)
    sbox("Trap soffit N", -9.20, 9.20, 2.38, 2.70, Z_TRAP_EAVE - 0.20, Z_TRAP_EAVE - 0.02, mats["plaster"], col_main)

    pgv = [
        (-5.82, -10.94, Z_PED_EAVE), (5.82, -10.94, Z_PED_EAVE), (0.0, -10.94, Z_PED_PEAK - 0.04),
        (-5.82, -6.20, Z_PED_EAVE),  (5.82, -6.20, Z_PED_EAVE),  (0.0, -3.75, Z_TRAP_RIDGE),
        (-5.82, -10.94, Z_PED_EAVE - 0.16), (5.82, -10.94, Z_PED_EAVE - 0.16), (0.0, -10.94, Z_PED_PEAK - 0.20),
        (-5.82, -6.20, Z_PED_EAVE - 0.16),  (5.82, -6.20, Z_PED_EAVE - 0.16),  (0.0, -3.75, Z_TRAP_RIDGE - 0.16),
    ]
    pgf = [
        (0, 2, 5, 3), (1, 4, 5, 2), (3, 5, 4), (0, 3, 4, 1),
        (0, 6, 9, 3), (1, 4, 10, 7), (0, 2, 8, 6), (2, 1, 7, 8),
    ]
    make_mesh_obj("Pediment triangular gable slate roof", pgv, pgf, mats["roof"], col_ped, BID, BNAME, (1.5, 1.5))
    make_beam("Pediment gable ridge cap", (0.0, -10.96, Z_PED_PEAK + 0.01), (0.0, -3.75, Z_TRAP_RIDGE + 0.04), 0.065, 0.055, mats["trim"], col_ped, BID, BNAME, (1.0, 1.0))

    # Chimney on West slope of Trapezoid
    sbox("Front roof chimney shaft", -6.65, -5.85, -5.45, -4.55, 11.40, 14.90, mats["plaster"], col_main, (1.2, 1.2))
    sbox("Front roof chimney plinth cap", -6.78, -5.72, -5.58, -4.42, 14.90, 15.08, mats["trim"], col_main, (0.8, 0.8))
    sbox("Front roof chimney stack top", -6.45, -6.05, -5.25, -4.75, 15.08, 15.32, mats["plaster"], col_main, (0.5, 0.5))
    sbox("Front roof lightning rod", -5.94, -5.88, -4.85, -4.79, 13.80, 16.05, mats["rain"], col_main, (0.3, 0.3))

    # D. Asymmetric L-footprint End Pavilion Hipped Cross-Roofs & Lower Connecting Wing Roofs
    for side in (-1, 1):
        rc = side * 17.25
        pav_top = [
            (side * 13.00, -11.35, Z_EAVE),
            (side * 21.52, -11.35, Z_EAVE),
            (side * 21.52, 2.45, Z_EAVE),
            (side * 15.00, 2.45, Z_EAVE),
            (side * 13.00, -10.30, Z_EAVE),
            (rc, -7.25, Z_PAV_RIDGE),
            (rc, -1.65, Z_PAV_RIDGE),
        ]
        pav_bot = [(x, y, z - 0.16) for x, y, z in pav_top[:5]]
        pav_v = pav_top + pav_bot
        pav_f = [
            (0, 1, 5), (1, 2, 6, 5), (2, 3, 6), (3, 4, 6), (4, 0, 5), (4, 5, 6),
        ]
        for i in range(5):
            j = (i + 1) % 5
            pav_f.append((i, 7 + i, 7 + j, j))
        # Triangulate bottom soffit pentagon cleanly (no ngons!)
        pav_f.extend([(7, 11, 10), (7, 10, 9), (7, 9, 8)])
        make_mesh_obj(f"End pavilion {side} hip roof", pav_v, pav_f, mats["roof"], col_main, BID, BNAME, (1.5, 1.5))
        for ci, (p0, p1) in enumerate([
            (pav_top[5], pav_top[6]),
            (pav_top[0], pav_top[5]),
            (pav_top[1], pav_top[5]),
            (pav_top[2], pav_top[6]),
            (pav_top[3], pav_top[6]),
        ]):
            make_beam(f"End pavilion {side} hip roof cap {ci}", (p0[0], p0[1], p0[2] + 0.04), (p1[0], p1[1], p1[2] + 0.04), 0.06, 0.05, mats["trim"], col_main, BID, BNAME, (1.0, 1.0))

        wx0, wx1 = (-17.25, -5.68) if side < 0 else (5.68, 17.25)
        wy0, wy1, wy_r = -10.45, 1.85, -4.15
        wv = [
            (wx0, wy0, Z_EAVE), (wx1, wy0, Z_EAVE), (wx1, wy1, Z_EAVE), (wx0, wy1, Z_EAVE),
            (wx0, wy_r, Z_WING_RIDGE), (wx1, wy_r, Z_WING_RIDGE),
            (wx0, wy0, Z_EAVE - 0.16), (wx1, wy0, Z_EAVE - 0.16), (wx1, wy1, Z_EAVE - 0.16), (wx0, wy1, Z_EAVE - 0.16),
        ]
        wf = [
            (0, 1, 5, 4), (3, 2, 5, 4), (0, 6, 7, 1), (2, 8, 9, 3),
            (0, 3, 4), (1, 5, 2), (6, 9, 8, 7),
        ]
        make_mesh_obj(f"Front wing {side} pitched roof", wv, wf, mats["roof"], col_main, BID, BNAME, (1.5, 1.5))
        make_beam(f"Front wing {side} ridge cap", (rc, wy_r, Z_WING_RIDGE + 0.04), (side * 6.40, wy_r, Z_WING_RIDGE + 0.04), 0.06, 0.05, mats["trim"], col_main, BID, BNAME, (1.0, 1.0))

    # E. Unburied Front Bell-Scroll End Pavilion Attics + Outer Side & Back-of-Front Dormers
    for side in (-1, 1):
        cx = side * 17.25
        y_f, y_b = -10.52, -7.90
        z_surf = Z_EAVE + (-11.35 - y_f) * (Z_PAV_RIDGE - Z_EAVE) / (-11.35 - (-7.25))  # 9.54
        z_bot = z_surf - 0.18
        z_sil = z_surf + 0.07
        z_win1 = z_sil + 0.92
        z_eave_d = 10.66
        sbox(f"Pav bell attic {side} body", cx - 1.38, cx + 1.38, y_f, y_b, z_bot, z_eave_d, mats["plaster"], col_main, (1.5, 1.5))
        sbox(f"Pav bell attic {side} pil L", cx - 1.44, cx - 1.24, y_f - 0.08, y_f + 0.02, z_bot + 0.14, z_eave_d, mats["trim"], col_main, (0.8, 0.8))
        sbox(f"Pav bell attic {side} pil R", cx + 1.24, cx + 1.44, y_f - 0.08, y_f + 0.02, z_bot + 0.14, z_eave_d, mats["trim"], col_main, (0.8, 0.8))
        sbox(f"Pav bell attic {side} sill", cx - 1.30, cx + 1.30, y_f - 0.12, y_f + 0.02, z_sil - 0.07, z_sil, mats["trim"], col_main, (0.8, 0.8))
        sbox(f"Pav bell attic {side} glaze", cx - 1.18, cx + 1.18, y_f - 0.04, y_f + 0.01, z_sil, z_win1, mats["glaze"], col_main, (1.2, 1.2))
        sbox(f"Pav bell attic {side} transom", cx - 1.18, cx + 1.18, y_f - 0.06, y_f + 0.01, z_sil + 0.56, z_sil + 0.61, mats["joinery"], col_main, (0.5, 0.5))
        for mx in (cx - 0.39, cx + 0.39):
            sbox(f"Pav bell attic {side} mull {mx:.2f}", mx - 0.028, mx + 0.028, y_f - 0.06, y_f + 0.01, z_sil, z_win1, mats["joinery"], col_main, (0.5, 0.5))

        n_arc = 14
        xs_arc = [cx - 1.50 + (3.00 * i / n_arc) for i in range(n_arc + 1)]
        z_curve = []
        for x in xs_arc:
            u = abs(x - cx) / 1.50
            zc = z_eave_d + (0.88 * (math.cos(u * math.pi * 0.5) ** 0.72) if u < 0.85 else 0.14 * (1.0 - (u - 0.85) / 0.15))
            z_curve.append(zc)
        m = n_arc + 1
        v_tymp = [(x, y_f - 0.04, z_eave_d - 0.02) for x in xs_arc] + [(x, y_f - 0.04, zc) for x, zc in zip(xs_arc, z_curve)]
        v_tymp += [(x, y_f + 0.12, z_eave_d - 0.02) for x in xs_arc] + [(x, y_f + 0.12, zc) for x, zc in zip(xs_arc, z_curve)]
        f_tymp = []
        for i in range(n_arc):
            f_tymp.extend([(i, i + 1, m + i + 1, m + i), (2 * m + i + 1, 2 * m + i, 3 * m + i, 3 * m + i + 1), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i)])
        make_mesh_obj(f"Pav bell attic {side} tymp", v_tymp, f_tymp, mats["plaster"], col_main, BID, BNAME, (1.0, 1.0))

        v_hood = [(x, y_f - 0.13, zc - 0.04) for x, zc in zip(xs_arc, z_curve)] + [(x, y_f - 0.13, zc + 0.09) for x, zc in zip(xs_arc, z_curve)]
        v_hood += [(x, y_f + 0.10, zc - 0.04) for x, zc in zip(xs_arc, z_curve)] + [(x, y_f + 0.10, zc + 0.09) for x, zc in zip(xs_arc, z_curve)]
        f_hood = [(0, m, 3 * m, 2 * m), (m - 1, 2 * m - 1, 4 * m - 1, 3 * m - 1)]
        for i in range(n_arc):
            f_hood.extend([(i, i + 1, m + i + 1, m + i), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i), (2 * m + i + 1, 2 * m + i, 3 * m + i, 3 * m + i + 1), (2 * m + i, 2 * m + i + 1, i + 1, i)])
        make_mesh_obj(f"Pav bell attic {side} hood", v_hood, f_hood, mats["trim"], col_main, BID, BNAME, (1.0, 1.0))

        v_dr = [
            (cx - 1.44, y_f + 0.08, z_eave_d), (cx, y_f + 0.08, z_eave_d + 0.88), (cx + 1.44, y_f + 0.08, z_eave_d),
            (cx - 1.44, y_b, z_eave_d + 0.20), (cx, y_b, z_eave_d + 1.08), (cx + 1.44, y_b, z_eave_d + 0.20),
        ]
        f_dr = [(0, 1, 4, 3), (1, 2, 5, 4), (0, 3, 5, 2), (0, 2, 1), (3, 4, 5)]
        make_mesh_obj(f"Pav bell attic {side} slate roof", v_dr, f_dr, mats["roof"], col_main, BID, BNAME, (1.4, 1.4))

        # Outer Side Gable Dormer peeking near NE/NW corner eave
        slope_we = (Z_PAV_RIDGE - Z_EAVE) / (21.52 - 17.25)
        z_surf_we = Z_EAVE + 0.72 * slope_we
        add_gable_dormer_unburied(
            f"Pav outer side dormer {side}",
            side * 20.80, -4.45, "E" if side > 0 else "W",
            z_surf_we, slope_we, width=1.42, win_h=0.88, peak_over_win=0.82, depth_in=1.95, mats=mats, col=col_main,
        )

        # Back-of-Front Dormers: 3 distinct unburied attics per side on exposed wing North roof!
        slope_ns = (Z_WING_RIDGE - Z_EAVE) / (1.85 - (-4.15))
        z_surf_ns = Z_EAVE + (1.85 - 0.82) * slope_ns
        for di, dx in enumerate((side * 10.35, side * 12.40, side * 14.45)):
            add_gable_dormer_unburied(
                f"Front bar rear dormer {side}-{di}",
                dx, 0.82, "N",
                z_surf_ns, slope_ns, width=1.44, win_h=0.96, peak_over_win=0.90, depth_in=3.85, mats=mats, col=col_main,
            )

    # F. Semicircular Porch Fluted Ionic Columns + Entablature Dentils + 3 Semicircular Steps
    replaced = 0
    for o in list(col_porch.objects):
        if o.type == "MESH" and "tapered shaft" in o.name.lower():
            pts = [o.matrix_world @ v.co for v in o.data.vertices]
            cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
            cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
            z0 = min(p.z for p in pts)
            z1 = max(p.z for p in pts)
            rb = 0.5 * (max(p.x for p in pts) - min(p.x for p in pts))
            new_name = o.name.replace("tapered shaft", "fluted Ionic shaft")
            bpy.data.objects.remove(o, do_unlink=True)
            make_fluted_column(new_name, cx, cy, z0, z1, rb, rb * 0.86, mats["porch"], col_porch, BID, BNAME, flutes=12, flute_depth=0.015, tile_uv=(1.0, 1.0))
            replaced += 1
    assert replaced == 4, f"Expected 4 tapered porch shafts, replaced {replaced}"

    make_ring_arc("Porch entablature upper cornice ring", 0.0, -11.00, 3.92, 3.60, 3.88, 0.10, 180.0, 360.0, 24, mats["porch"], col_porch, BID, BNAME, (1.0, 1.0))
    for k in range(28):
        ang = math.radians(184.0 + 172.0 * k / 27.0)
        dx, dy = 3.79 * math.cos(ang), -11.00 + 3.79 * math.sin(ang)
        sbox(f"Porch frieze dentil {k:02d}", dx - 0.06, dx + 0.06, dy - 0.06, dy + 0.06, 3.76, 3.88, mats["porch"], col_porch, (0.5, 0.5))

    add_half_disc("Porch semicircular step 1", 0.0, -11.00, 4.48, 0.00, 0.10, 180.0, 360.0, 20, mats["porch"], col_porch)
    add_half_disc("Porch semicircular step 2", 0.0, -11.00, 4.20, 0.10, 0.20, 180.0, 360.0, 20, mats["porch"], col_porch)
    add_half_disc("Porch semicircular step 3 deck", 0.0, -11.00, 3.92, 0.20, 0.30, 180.0, 360.0, 20, mats["porch"], col_porch)


def build_rear_compound_and_portico(
    mats: dict[str, bpy.types.Material],
    col_spine: bpy.types.Collection,
    col_wings: bpy.types.Collection,
) -> None:
    """Build Central N-S Spine, Cruciform North Hall + Pediment, Projecting Rectangular Portico, Galleries + Loggias, and NW/NE Return Wings."""
    sbox("North spine plinth", -5.68, 5.68, 2.38, 10.22, 0.0, Z_WALL_BASE, mats["trim"], col_spine, (2.0, 2.0))
    sbox("North spine walls", -5.60, 5.60, 2.40, 10.20, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_spine, (2.0, 2.0))

    sv = [
        (-6.00, 1.00, Z_EAVE), (6.00, 1.00, Z_EAVE), (6.00, 13.50, Z_EAVE), (-6.00, 13.50, Z_EAVE),
        (0.0, 1.00, Z_SPINE_RIDGE), (0.0, 13.50, Z_SPINE_RIDGE),
        (-6.00, 1.00, Z_EAVE - 0.16), (6.00, 1.00, Z_EAVE - 0.16), (6.00, 13.50, Z_EAVE - 0.16), (-6.00, 13.50, Z_EAVE - 0.16),
    ]
    sf = [(0, 4, 5, 3), (1, 2, 5, 4), (0, 6, 7, 1), (1, 7, 8, 2), (3, 9, 6, 0), (0, 1, 4), (2, 3, 5), (6, 9, 8, 7)]
    make_mesh_obj("North spine pitched slate roof", sv, sf, mats["roof"], col_spine, BID, BNAME, (1.5, 1.5))
    make_beam("North spine ridge cap", (0.0, 1.00, Z_SPINE_RIDGE + 0.04), (0.0, 13.50, Z_SPINE_RIDGE + 0.04), 0.06, 0.05, mats["trim"], col_spine, BID, BNAME, (1.0, 1.0))

    for side in (-1, 1):
        sbox(f"North spine red fascia {side}", side * 5.92 - 0.09, side * 5.92 + 0.09, 2.75, 10.12, Z_EAVE - 0.22, Z_EAVE + 0.03, mats["red"], col_spine)
        sbox(f"North spine soffit {side}", side * 5.60, side * 5.92, 2.75, 10.12, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_spine)
        for wi, wy in enumerate((3.90, 5.60, 7.30, 9.00)):
            for fl, z0, z1 in ((1, 0.75, 3.35), (2, 4.92, 7.28)):
                add_classical_window_bay(f"North spine {side} b{wi} f{fl}", side * 5.60, wy, z0, z1, 1.06, "E" if side > 0 else "W", mats, col_spine)
            add_spandrel_panel(f"North spine {side} b{wi} apron", side * 5.60, wy, 4.02, 4.70, 1.12, "E" if side > 0 else "W", mats, col_spine)

    sbox("North hall plinth", -6.28, 6.28, 10.15, 16.87, 0.0, Z_WALL_BASE, mats["trim"], col_spine, (2.0, 2.0))
    sbox("North hall walls", -6.20, 6.20, 10.20, 16.80, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_spine, (2.0, 2.0))

    ngv = [
        (-6.48, 10.20, Z_EAVE), (6.48, 10.20, Z_EAVE), (0.0, 10.20, Z_NORTH_HALL_RIDGE),
        (-6.48, 16.92, Z_EAVE), (6.48, 16.92, Z_EAVE), (0.0, 16.92, Z_NORTH_HALL_RIDGE),
        (-6.48, 10.20, Z_EAVE - 0.16), (6.48, 10.20, Z_EAVE - 0.16), (6.48, 16.92, Z_EAVE - 0.16), (-6.48, 16.92, Z_EAVE - 0.16),
    ]
    ngf = [(0, 3, 5, 2), (1, 2, 5, 4), (0, 6, 9, 3), (1, 4, 8, 7), (0, 2, 1), (6, 7, 8, 9)]
    make_mesh_obj("North hall NS cruciform roof", ngv, ngf, mats["roof"], col_spine, BID, BNAME, (1.5, 1.5))
    make_beam("North hall NS ridge cap", (0.0, 10.20, Z_NORTH_HALL_RIDGE + 0.04), (0.0, 17.04, Z_NORTH_HALL_RIDGE + 0.04), 0.06, 0.05, mats["trim"], col_spine, BID, BNAME, (1.0, 1.0))

    ewv = [
        (-6.36, 10.05, Z_EAVE), (6.36, 10.05, Z_EAVE), (6.36, 16.95, Z_EAVE), (-6.36, 16.95, Z_EAVE),
        (-6.36, 13.50, Z_NORTH_HALL_RIDGE), (6.36, 13.50, Z_NORTH_HALL_RIDGE),
        (-6.36, 10.05, Z_EAVE - 0.16), (6.36, 10.05, Z_EAVE - 0.16), (6.36, 16.95, Z_EAVE - 0.16), (-6.36, 16.95, Z_EAVE - 0.16),
    ]
    ewf = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 6, 7, 1), (2, 8, 9, 3), (6, 9, 8, 7)]
    make_mesh_obj("North hall EW cruciform roof", ewv, ewf, mats["roof"], col_spine, BID, BNAME, (1.5, 1.5))
    make_beam("North hall EW ridge cap", (-6.42, 13.50, Z_NORTH_HALL_RIDGE + 0.04), (6.42, 13.50, Z_NORTH_HALL_RIDGE + 0.04), 0.06, 0.05, mats["trim"], col_spine, BID, BNAME, (1.0, 1.0))

    for side in (-1, 1):
        gx = side * 6.38
        gx_in = side * 6.08
        gv = [
            (gx, 10.10, Z_EAVE), (gx, 16.90, Z_EAVE), (gx, 13.50, Z_NORTH_HALL_RIDGE - 0.04),
            (gx_in, 10.10, Z_EAVE), (gx_in, 16.90, Z_EAVE), (gx_in, 13.50, Z_NORTH_HALL_RIDGE - 0.04),
        ]
        make_mesh_obj(f"North hall side gable wall {side}", gv, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], mats["plaster"], col_spine, BID, BNAME, (1.8, 1.8))
        add_gable_rake_pair(
            f"North hall side rake {side}",
            lambda lx, ly, lz, s=side: (s * ly, 13.50 + lx, lz),
            3.44, 6.34, 6.52, Z_EAVE - 0.04, Z_NORTH_HALL_RIDGE - 0.04, 0.22,
            mats["trim"], col_spine,
        )
        sbox(f"North hall pil return {side}", side * 6.00, side * 6.26, 15.78, 16.82, Z_WALL_BASE, Z_EAVE - 0.18, mats["plaster"], col_spine, (1.5, 1.5))

    sbox("North pediment horiz cornice", -6.58, 6.58, 16.72, 17.20, Z_EAVE - 0.20, Z_EAVE + 0.07, mats["trim"], col_spine, (1.2, 1.2))
    sbox("North hall eave corner W", -6.54, -6.20, 16.75, 17.14, Z_EAVE - 0.36, Z_EAVE - 0.18, mats["trim"], col_spine)
    sbox("North hall eave corner E", 6.20, 6.54, 16.75, 17.14, Z_EAVE - 0.36, Z_EAVE - 0.18, mats["trim"], col_spine)
    npv = [
        (-6.24, 16.98, Z_EAVE + 0.02), (6.24, 16.98, Z_EAVE + 0.02), (0.0, 16.98, Z_NORTH_HALL_RIDGE + 0.08),
        (-6.24, 16.66, Z_EAVE + 0.02), (6.24, 16.66, Z_EAVE + 0.02), (0.0, 16.66, Z_NORTH_HALL_RIDGE + 0.08),
    ]
    make_mesh_obj("North pediment tympanum", npv, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], mats["plaster"], col_spine, BID, BNAME, (1.8, 1.8))
    add_gable_rake_pair(
        "North pediment outer raking",
        lambda lx, ly, lz: (lx, ly, lz),
        6.58, 16.94, 17.20, Z_EAVE + 0.07, Z_NORTH_HALL_RIDGE + 0.02, 0.22,
        mats["trim"], col_spine,
    )
    add_gable_rake_pair(
        "North pediment inner raking",
        lambda lx, ly, lz: (lx, ly, lz),
        4.42, 16.95, 17.08, 9.50, 12.18, 0.13,
        mats["trim"], col_spine,
    )
    sbox("North pediment crest plaque", -0.68, 0.68, 16.92, 17.08, 10.25, 11.15, mats["apron"], col_spine, (0.6, 0.6))
    sbox("North hall 2F lintel band", -6.24, 6.24, 16.78, 16.92, 7.72, 7.88, mats["trim"], col_spine, (1.0, 1.0))

    for px in (-5.70, -3.55, -1.25, 1.25, 3.55, 5.70):
        sbox(f"North hall pil {px:.2f}", px - 0.16, px + 0.16, 16.78, 16.94, Z_WALL_BASE, Z_EAVE - 0.18, mats["trim"], col_spine, (1.0, 1.0))
    for wi, wx in enumerate((-4.60, -2.35, 0.0, 2.35, 4.60)):
        add_classical_window_bay(f"North hall f2 bay {wi}", 16.80, wx, 5.20, 7.65, 1.15, "N", mats, col_spine)
    for sx in (-1, 1):
        add_classical_window_bay(f"North hall outer 1F {sx}", 16.80, sx * 4.60, 0.72, 3.35, 1.15, "N", mats, col_spine)
        add_spandrel_panel(f"North hall outer apron {sx}", 16.80, sx * 4.60, 4.02, 4.70, 1.20, "N", mats, col_spine)

    # Projecting Rectangular Hall-Like North Entrance Portico
    sbox("North portico step 1", -4.15, 4.15, 16.80, 19.85, 0.00, 0.12, mats["trim"], col_spine, (1.5, 1.5))
    sbox("North portico step 2", -3.92, 3.92, 16.80, 19.55, 0.12, 0.24, mats["trim"], col_spine, (1.5, 1.5))
    sbox("North portico deck",   -3.70, 3.70, 16.80, 19.25, 0.24, 0.36, mats["trim"], col_spine, (1.5, 1.5))

    sbox("North portal frame", -1.65, 1.65, 16.78, 16.96, 0.36, 3.48, mats["joinery"], col_spine, (1.0, 1.0))
    sbox("North portal glaze", -1.45, 1.45, 16.82, 16.99, 0.38, 3.32, mats["glaze"], col_spine, (1.2, 1.2))
    sbox("North portal mullion", -0.04, 0.04, 16.82, 17.02, 0.38, 3.32, mats["joinery"], col_spine, (0.5, 0.5))
    for sx in (-1, 1):
        add_classical_window_bay(f"North portico sidelight {sx}", 16.80, sx * 2.35, 0.85, 3.32, 0.88, "N", mats, col_spine)

    for ci, cx in enumerate((-3.15, -1.15, 1.15, 3.15)):
        sbox(f"North col plinth {ci}", cx - 0.30, cx + 0.30, 18.58, 19.18, 0.36, 0.62, mats["trim"], col_spine, (0.8, 0.8))
        make_fluted_column(f"North col fluted shaft {ci}", cx, 18.88, 0.62, 3.38, 0.24, 0.21, mats["trim"], col_spine, BID, BNAME, flutes=12, flute_depth=0.015, tile_uv=(1.0, 1.0))
        sbox(f"North col cap {ci}", cx - 0.31, cx + 0.31, 18.57, 19.19, 3.38, 3.60, mats["trim"], col_spine, (0.8, 0.8))
    for sx in (-1, 1):
        sbox(f"North engaged pil plinth {sx}", sx * 3.15 - 0.28, sx * 3.15 + 0.28, 16.80, 17.16, 0.36, 0.62, mats["trim"], col_spine, (0.8, 0.8))
        sbox(f"North engaged pil shaft {sx}", sx * 3.15 - 0.22, sx * 3.15 + 0.22, 16.80, 17.12, 0.62, 3.38, mats["trim"], col_spine, (0.8, 0.8))
        sbox(f"North engaged pil cap {sx}", sx * 3.15 - 0.29, sx * 3.15 + 0.29, 16.80, 17.18, 3.38, 3.60, mats["trim"], col_spine, (0.8, 0.8))

    sbox("North portico architrave", -3.62, 3.62, 16.80, 19.22, 3.60, 3.74, mats["trim"], col_spine, (1.2, 1.2))
    sbox("North portico frieze",     -3.64, 3.64, 16.80, 19.24, 3.74, 4.04, mats["plaster"], col_spine, (1.2, 1.2))
    sbox("North portico frieze cap", -3.69, 3.69, 16.80, 19.29, 4.00, 4.08, mats["trim"], col_spine, (1.2, 1.2))
    sbox("North portico cornice deck", -3.75, 3.75, 16.80, 19.35, 4.08, 4.30, mats["trim"], col_spine, (1.5, 1.5))
    for k in range(15):
        fx = -3.36 + 6.72 * k / 14.0
        sbox(f"North frieze block N {k:02d}", fx - 0.10, fx + 0.10, 19.22, 19.30, 3.78, 3.98, mats["trim"], col_spine, (0.4, 0.4))
    for side in (-1, 1):
        for k in range(5):
            fy = 17.15 + 1.85 * k / 4.0
            sbox(f"North frieze block S {side}-{k}", side * 3.63 - 0.05, side * 3.63 + 0.05, fy - 0.10, fy + 0.10, 3.78, 3.98, mats["trim"], col_spine, (0.4, 0.4))

    for pi, (px, py) in enumerate((
        (-3.46, 19.08), (-1.15, 19.08), (1.15, 19.08), (3.46, 19.08),
        (-3.46, 16.96), (3.46, 16.96),
    )):
        sbox(f"North bal pier {pi}", px - 0.15, px + 0.15, py - 0.15, py + 0.15, 4.30, 5.04, mats["trim"], col_spine, (0.6, 0.6))
        sbox(f"North bal pier cap {pi}", px - 0.18, px + 0.18, py - 0.18, py + 0.18, 5.04, 5.18, mats["trim"], col_spine, (0.6, 0.6))

    for bi, (bx0, bx1) in enumerate(((-3.30, -1.30), (-1.00, 1.00), (1.30, 3.30))):
        sbox(f"North bal N rail bot {bi}", bx0, bx1, 18.96, 19.20, 4.30, 4.42, mats["trim"], col_spine)
        sbox(f"North bal N rail top {bi}", bx0, bx1, 18.94, 19.22, 5.04, 5.18, mats["trim"], col_spine)
        for ki in range(5):
            add_prism_baluster(f"North bal N {bi}-{ki}", bx0 + (bx1 - bx0) * (ki + 0.5) / 5.0, 19.08, 4.42, 5.04, 0.055, mats["trim"], col_spine)

    for side in (-1, 1):
        sx = side * 3.46
        sbox(f"North bal side rail bot {side}", sx - 0.12, sx + 0.12, 17.10, 18.93, 4.30, 4.42, mats["trim"], col_spine)
        sbox(f"North bal side rail top {side}", sx - 0.14, sx + 0.14, 17.10, 18.93, 5.04, 5.18, mats["trim"], col_spine)
        for ki in range(5):
            add_prism_baluster(f"North bal side {side}-{ki}", sx, 17.24 + 1.54 * (ki + 0.5) / 5.0, 4.42, 5.04, 0.055, mats["trim"], col_spine)

    # D. Flanking North Gallery Wings & Loggias
    for side in (-1, 1):
        gx0, gx1 = (-14.00, -6.20) if side < 0 else (6.20, 14.00)
        sbox(f"North gallery {side} plinth", gx0, gx1, 10.35, 15.86, 0.0, Z_WALL_BASE, mats["trim"], col_spine, (2.0, 2.0))
        sbox(f"North gallery {side} walls", gx0, gx1, 10.40, 15.80, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_spine, (2.0, 2.0))

        rx0, rx1 = (-16.50, -5.80) if side < 0 else (5.80, 16.50)
        ey0, ey1, ey_r = 10.05, 16.15, 13.10
        gv = [
            (rx0, ey0, Z_EAVE), (rx1, ey0, Z_EAVE), (rx1, ey1, Z_EAVE), (rx0, ey1, Z_EAVE),
            (rx0, ey_r, Z_NORTH_GALLERY_RIDGE), (rx1, ey_r, Z_NORTH_GALLERY_RIDGE),
            (rx0, ey0, Z_EAVE - 0.16), (rx1, ey0, Z_EAVE - 0.16), (rx1, ey1, Z_EAVE - 0.16), (rx0, ey1, Z_EAVE - 0.16),
        ]
        gf = [(0, 1, 5, 4), (3, 2, 5, 4), (0, 6, 7, 1), (2, 8, 9, 3), (0, 3, 4), (1, 5, 2), (6, 9, 8, 7)]
        make_mesh_obj(f"North gallery {side} roof", gv, gf, mats["roof"], col_spine, BID, BNAME, (1.5, 1.5))
        make_beam(f"North gallery {side} ridge cap", (rx0, ey_r, Z_NORTH_GALLERY_RIDGE + 0.04), (rx1, ey_r, Z_NORTH_GALLERY_RIDGE + 0.04), 0.06, 0.05, mats["trim"], col_spine, BID, BNAME, (1.0, 1.0))

        fx0, fx1 = (-14.00, -6.20) if side < 0 else (6.20, 14.00)
        sbox(f"North gallery {side} red N", fx0, fx1, 15.96, 16.16, Z_EAVE - 0.22, Z_EAVE + 0.03, mats["red"], col_spine)
        sbox(f"North gallery {side} soffit N", fx0, fx1, 15.78, 16.00, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_spine)
        sbox(f"North gallery {side} red S", fx0, fx1, 10.04, 10.24, Z_EAVE - 0.22, Z_EAVE + 0.03, mats["red"], col_spine)
        sbox(f"North gallery {side} soffit S", fx0, fx1, 10.22, 10.42, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_spine)

        for bi, bx in enumerate((side * 12.60, side * 10.10, side * 7.60)):
            for face_y, ax in ((15.80, "N"), (10.40, "S")):
                for fl, z0, z1 in ((1, 0.72, 3.35), (2, 4.92, 7.28)):
                    add_classical_window_bay(f"North gallery {side} {ax} b{bi} f{fl}", face_y, bx, z0, z1, 1.12, ax, mats, col_spine)
                add_spandrel_panel(f"North gallery {side} {ax} b{bi} apron", face_y, bx, 4.02, 4.70, 1.18, ax, mats, col_spine)

        lx0, lx1 = (-12.90, -7.10) if side < 0 else (7.10, 12.90)
        sbox(f"Gallery attic loggia {side} parapet", lx0, lx1, 10.12, 10.75, 8.71, 9.24, mats["plaster"], col_spine, (1.2, 1.2))
        sbox(f"Gallery attic loggia {side} sill cap", lx0 - 0.06, lx1 + 0.06, 10.06, 10.78, 9.24, 9.35, mats["trim"], col_spine, (1.0, 1.0))
        sbox(f"Gallery attic loggia {side} back wall", lx0, lx1, 10.55, 12.50, 8.75, 10.65, mats["plaster"], col_spine, (1.5, 1.5))
        sbox(f"Gallery attic loggia {side} upper frame", lx0 - 0.14, lx1 + 0.14, 10.02, 10.28, 10.58, 10.78, mats["trim"], col_spine, (1.0, 1.0))

        hr_v = [
            (lx0 - 0.12, 10.18, 10.74), (lx1 + 0.12, 10.18, 10.74), (lx1 + 0.12, 12.85, 11.68), (lx0 - 0.12, 12.85, 11.68),
            (lx0 - 0.12, 10.18, 10.58), (lx1 + 0.12, 10.18, 10.58), (lx1 + 0.12, 12.85, 11.52), (lx0 - 0.12, 12.85, 11.52),
        ]
        hr_f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        make_mesh_obj(f"Gallery attic loggia {side} hood roof", hr_v, hr_f, mats["roof"], col_spine, BID, BNAME, (1.4, 1.4))

        p_xs = [lx0 + (lx1 - lx0) * i / 3.0 for i in range(4)]
        for pi, px in enumerate(p_xs):
            sbox(f"Gallery attic loggia {side} pier {pi}", px - 0.20, px + 0.20, 10.12, 10.62, 9.35, 10.62, mats["trim"], col_spine, (0.8, 0.8))
        for bi in range(3):
            cx_b = 0.5 * (p_xs[bi] + p_xs[bi + 1])
            sbox(f"Gallery attic loggia {side} glaze {bi}", cx_b - 0.72, cx_b + 0.72, 10.46, 10.58, 9.35, 10.50, mats["glaze"], col_spine, (1.2, 1.2))
            sbox(f"Gallery attic loggia {side} mull {bi}", cx_b - 0.03, cx_b + 0.03, 10.42, 10.54, 9.35, 10.50, mats["joinery"], col_spine, (0.5, 0.5))
            sbox(f"Gallery attic loggia {side} trans {bi}", cx_b - 0.72, cx_b + 0.72, 10.42, 10.54, 10.05, 10.11, mats["joinery"], col_spine, (0.5, 0.5))

    # E. NW & NE Return Wings
    for side in (-1, 1):
        wx0, wx1 = (-21.20, -14.00) if side < 0 else (14.00, 21.20)
        wy0, wy1 = 5.40, 16.40
        wxc = 0.5 * (wx0 + wx1)
        sbox(f"Return wing {side} plinth", wx0 - (0.06 if side < 0 else 0.0), wx1 + (0.06 if side > 0 else 0.0), wy0 - 0.06, wy1 + 0.06, 0.0, Z_WALL_BASE, mats["trim"], col_wings, (2.0, 2.0))
        sbox(f"Return wing {side} walls", wx0, wx1, wy0, wy1, Z_WALL_BASE, Z_EAVE, mats["plaster"], col_wings, (2.0, 2.0))

        ex0, ex1 = wx0 - 0.30, wx1 + 0.30
        ey0, ey1 = 5.05, 16.75
        add_angled_hip_roof(
            f"Return wing {side} hip roof",
            ex0, ex1, ey0, ey1,
            wxc, 8.40, wxc, 13.40,
            Z_EAVE, Z_RETURN_RIDGE,
            mats["roof"], mats["trim"], col_wings, thick=0.16,
        )
        outer_ex = ex0 if side < 0 else ex1
        inner_ex = ex1 if side < 0 else ex0
        sbox(f"Return wing {side} red S", ex0 - 0.03, ex1 + 0.03, ey0 - 0.02, ey0 + 0.16, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_wings)
        sbox(f"Return wing {side} red N", ex0 - 0.03, ex1 + 0.03, ey1 - 0.16, ey1 + 0.02, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_wings)
        if side < 0:
            sbox(f"Return wing {side} red outer", outer_ex - 0.03, outer_ex + 0.14, ey0 + 0.16, ey1 - 0.16, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_wings)
            sbox(f"Return wing {side} red inner court", inner_ex - 0.14, inner_ex + 0.03, ey0 + 0.16, 10.22, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_wings)
        else:
            sbox(f"Return wing {side} red outer", outer_ex - 0.14, outer_ex + 0.03, ey0 + 0.16, ey1 - 0.16, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_wings)
            sbox(f"Return wing {side} red inner court", inner_ex - 0.03, inner_ex + 0.14, ey0 + 0.16, 10.22, Z_EAVE - 0.22, Z_EAVE + 0.02, mats["red"], col_wings)
        sbox(f"Return wing {side} soffit S", wx0, wx1, ey0 + 0.14, wy0 + 0.02, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_wings)
        sbox(f"Return wing {side} soffit N", wx0, wx1, wy1 - 0.02, ey1 - 0.14, Z_EAVE - 0.20, Z_EAVE - 0.02, mats["plaster"], col_wings)

        for pi, px in enumerate((wx0 + 0.16, wxc, wx1 - 0.16)):
            sbox(f"Return wing {side} blind pil {pi}", px - 0.15, px + 0.15, wy0 - 0.12, wy0 + 0.02, Z_WALL_BASE, Z_EAVE - 0.18, mats["trim"], col_wings, (1.0, 1.0))
            sbox(f"Return wing {side} blind pil cap {pi}", px - 0.21, px + 0.21, wy0 - 0.17, wy0 + 0.02, Z_EAVE - 0.36, Z_EAVE - 0.16, mats["trim"], col_wings, (0.8, 0.8))

        outer_x = wx0 if side < 0 else wx1
        outer_axis = "W" if side < 0 else "E"
        rx_p0, rx_p1 = sorted((outer_x - 0.02 * side, outer_x + 0.14 * side))
        rx_c0, rx_c1 = sorted((outer_x - 0.02 * side, outer_x + 0.20 * side))
        for pi, py in enumerate((5.64, 10.90, 16.16)):
            sbox(f"Return outer {side} pil {pi}", rx_p0, rx_p1, py - 0.13, py + 0.13, Z_WALL_BASE, Z_EAVE - 0.24, mats["trim"], col_wings, (1.0, 1.0))
            sbox(f"Return outer {side} pil cap {pi}", rx_c0, rx_c1, py - 0.19, py + 0.19, Z_EAVE - 0.42, Z_EAVE - 0.22, mats["trim"], col_wings, (0.8, 0.8))
        for bi, by in enumerate((7.45, 9.05, 12.75, 14.35)):
            for fl, z0, z1 in ((1, 0.70, 3.35), (2, 4.92, 7.28)):
                add_classical_window_bay(f"Return outer {side} b{bi} f{fl}", outer_x, by, z0, z1, 1.04, outer_axis, mats, col_wings, with_outer_frame=True)
            add_spandrel_panel(f"Return outer {side} b{bi} apron", outer_x, by, 4.02, 4.70, 1.10, outer_axis, mats, col_wings)

        for bi, bx in enumerate((side * 19.10, side * 16.30)):
            for fl, z0, z1 in ((1, 0.70, 3.35), (2, 4.92, 7.28)):
                add_classical_window_bay(f"Return north {side} b{bi} f{fl}", 16.40, bx, z0, z1, 1.12, "N", mats, col_wings)
            add_spandrel_panel(f"Return north {side} b{bi} apron", 16.40, bx, 4.02, 4.70, 1.18, "N", mats, col_wings)

        inner_x = wx1 if side < 0 else wx0
        inner_axis = "E" if side < 0 else "W"
        for bi, by in enumerate((6.90, 8.90)):
            for fl, z0, z1 in ((1, 0.75, 3.35), (2, 4.92, 7.28)):
                add_classical_window_bay(f"Return court {side} b{bi} f{fl}", inner_x, by, z0, z1, 1.05, inner_axis, mats, col_wings)
            add_spandrel_panel(f"Return court {side} b{bi} apron", inner_x, by, 4.02, 4.70, 1.12, inner_axis, mats, col_wings)


def add_rear_facade_vines(
    mats: dict[str, bpy.types.Material],
    col_spine: bpy.types.Collection,
    col_wings: bpy.types.Collection,
) -> None:
    """Requirement 2b: Lush creeping Boston ivy (爬山虎) across Zibin's North back face (zibin-back-right-oblique.jpg)."""
    mat_leaf = mats["ivy_leaf"]
    mat_stem = mats["ivy_stem"]
    rng = random.Random(43170)

    def build_vine_collection(
        tag: str,
        target_col: bpy.types.Collection,
        cards: list[tuple[float, float, float, float, float, float, float]],  # (cx, y, cz, w, h, tilt_x_deg, twist_z_deg)
        runners: list[tuple[tuple[float, float, float], tuple[float, float, float], float]],
    ) -> None:
        # 1. Cutout leaf cards preserving clean [0..1] UVs
        verts: list[tuple[float, float, float]] = []
        faces: list[tuple[int, ...]] = []
        uvs: list[list[tuple[float, float]]] = []
        for cx, cy, cz, w, h, tilt_x_deg, twist_z_deg in cards:
            cz = min(cz, Z_EAVE - 0.16 - 0.5 * h)
            rot = Euler((math.radians(tilt_x_deg), 0.0, math.radians(twist_z_deg)), "XYZ").to_matrix()
            c_vec = Vector((cx, cy, cz))
            hw, hh = w * 0.5, h * 0.5
            pts = [
                c_vec + rot @ Vector((-hw, 0.0, -hh)),
                c_vec + rot @ Vector((hw, 0.0, -hh)),
                c_vec + rot @ Vector((hw, 0.0, hh)),
                c_vec + rot @ Vector((-hw, 0.0, hh)),
            ]
            b = len(verts)
            verts.extend([(p.x, p.y, p.z) for p in pts])
            faces.append((b, b + 1, b + 2, b + 3))
            uvs.append([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        make_uv_mesh_obj(f"North vines foliage {tag}", verts, faces, uvs, mat_leaf, target_col)

        # 2. Slender woody runner stems merged cleanly into one light mesh
        sv: list[tuple[float, float, float]] = []
        sf: list[tuple[int, ...]] = []
        for p0, p1, rad in runners:
            p0 = (p0[0], p0[1], min(p0[2], 8.45))
            p1 = (p1[0], p1[1], min(p1[2], 8.45))
            v0, v1 = Vector(p0), Vector(p1)
            d = v1 - v0
            if d.length < 1e-3:
                continue
            t = d.normalized()
            up_r = Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.8 else Vector((0.0, 0.0, 1.0))
            u = t.cross(up_r).normalized()
            v = t.cross(u).normalized()
            b = len(sv)
            for base in (v0, v1):
                for k in range(4):
                    a = 2.0 * math.pi * k / 4
                    p = base + rad * (math.cos(a) * u + math.sin(a) * v)
                    sv.append((p.x, p.y, p.z))
            for k in range(4):
                jn = (k + 1) % 4
                sf.append((b + k, b + jn, b + 4 + jn, b + 4 + k))
            sf.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7)])
        if sf:
            make_mesh_obj(f"North vines stems {tag}", sv, sf, mat_stem, target_col, BID, BNAME, (0.5, 0.5))

    # --- A. North Gallery Wings & North Hall Shoulders -> col_spine (bucket 43_05) ---
    spine_cards: list[tuple[float, float, float, float, float, float, float]] = []
    spine_runners: list[tuple[tuple[float, float, float], tuple[float, float, float], float]] = []

    def add_gallery_vine_patch(x0: float, x1: float, y_wall: float, z0: float, z1: float, count: int, overhang: bool) -> None:
        for _ in range(count):
            cx = rng.uniform(x0, x1)
            cz = rng.uniform(z0, z1)
            y_off = rng.uniform(0.055, 0.13) if not overhang else rng.uniform(0.11, 0.28)
            w = rng.uniform(0.85, 1.45)
            h = rng.uniform(0.85, 1.50)
            tilt = rng.uniform(16.0, 42.0) if overhang else rng.uniform(-8.0, 12.0)
            twist = rng.uniform(-14.0, 14.0)
            spine_cards.append((cx, y_wall + y_off, cz, w, h, tilt, twist))

    for side in (-1, 1):
        # Dense creeping piers (framing the 3 gallery windows at |X|=7.60, 10.10, 12.60)
        for px in (side * 6.55, side * 8.85, side * 11.35, side * 13.65):
            add_gallery_vine_patch(px - 0.35, px + 0.35, 15.80, 0.45, 8.45, 14, False)
            add_gallery_vine_patch(px - 0.30, px + 0.30, 15.80, 1.20, 8.65, 8, True)
            # Climbing stem runners snaking up each pier
            cur_z = 0.35
            cur_x = px
            while cur_z < 8.15:
                nxt_z = min(8.55, cur_z + rng.uniform(1.4, 2.2))
                nxt_x = px + rng.uniform(-0.22, 0.22)
                spine_runners.append(((cur_x, 15.85, cur_z), (nxt_x, 15.86, nxt_z), 0.024))
                cur_x, cur_z = nxt_x, nxt_z

        # Cascading eave festoon & spandrel belts across full Gallery Wing width
        gx0, gx1 = sorted((side * 6.35, side * 13.95))
        add_gallery_vine_patch(gx0, gx1, 15.80, 7.55, 8.75, 22, False)
        add_gallery_vine_patch(gx0, gx1, 15.80, 7.65, 8.65, 16, True)
        add_gallery_vine_patch(gx0, gx1, 15.80, 3.60, 4.85, 18, False)
        add_gallery_vine_patch(gx0, gx1, 15.80, 0.35, 0.90, 10, False)

        # East/West exposed return wall cheek corners near Y=15.80 and subtle trailing shoots on North Hall shoulders (Y=16.80)
        sx0, sx1 = sorted((side * 5.25, side * 6.18))
        add_gallery_vine_patch(sx0, sx1, 16.80, 0.50, 8.35, 12, False)
        add_gallery_vine_patch(sx0, sx1, 16.80, 4.20, 8.55, 6, True)
        spine_runners.append(((side * 5.95, 16.84, 0.40), (side * 5.55, 16.84, 7.80), 0.022))

    # Window aprons & upper window-corner tendrils (matching zibin-back-right-oblique.jpg)
    for side in (-1, 1):
        for bx in (side * 7.60, side * 10.10, side * 12.60):
            spine_cards.append((bx, 15.86, 4.35, 1.30, 0.85, 10.0, rng.uniform(-6, 6)))
            spine_cards.append((bx - side * 0.45, 15.94, 7.20, 0.78, 0.75, 28.0, rng.uniform(-12, 12)))

    build_vine_collection("gallery_spine", col_spine, spine_cards, spine_runners)

    # --- B. NW & NE Return Wing North Walls (Y=+16.40) -> col_wings (bucket 43_04) ---
    wing_cards: list[tuple[float, float, float, float, float, float, float]] = []
    wing_runners: list[tuple[tuple[float, float, float], tuple[float, float, float], float]] = []

    for side in (-1, 1):
        # Asymmetric ivy spreading organically from Gallery corner (|X|=14.00) over inner bay (|X|=16.30) toward center
        cx_c = side * 14.35
        for _ in range(18):
            cx = rng.uniform(min(side * 14.05, side * 15.55), max(side * 14.05, side * 15.55))
            cz = rng.uniform(0.45, 8.45)
            over = rng.random() < 0.35
            wing_cards.append((cx, 16.40 + rng.uniform(0.06, 0.22 if over else 0.12), cz, rng.uniform(0.80, 1.30), rng.uniform(0.80, 1.35), rng.uniform(18, 40) if over else rng.uniform(-6, 10), rng.uniform(-14, 14)))
        # Inner bay pier (|X| = 15.3..17.6) & apron creeping shoots (matches foreground right of zibin-back-right-oblique.jpg)
        for _ in range(16):
            cx = rng.uniform(min(side * 15.20, side * 18.20), max(side * 15.20, side * 18.20))
            cz = rng.uniform(0.40, 7.90)
            over = rng.random() < 0.25
            wing_cards.append((cx, 16.40 + rng.uniform(0.055, 0.16 if over else 0.10), cz, rng.uniform(0.65, 1.05), rng.uniform(0.65, 1.10), rng.uniform(12, 32) if over else rng.uniform(-5, 8), rng.uniform(-16, 16)))
        # Tapered creeping shoots along lower sill/base reaching toward |X| = 19.5
        for kx in (14.4, 15.3, 17.5, 18.4):
            wing_cards.append((side * kx, 16.46, rng.uniform(0.55, 2.20), 0.72, 0.78, 8.0, rng.uniform(-15, 15)))
            wing_runners.append(((side * 14.20, 16.44, 0.45), (side * kx, 16.45, rng.uniform(3.2, 7.6)), 0.020))

        # Wrap climbing ivy foliage + 2 stem runners along E/W outer walls of North return wings (|X| = 21.20)
        twist_side = 90.0 if side > 0 else -90.0
        for y_a, y_b in ((5.55, 8.20), (14.40, 16.25)):
            for _ in range(7):
                wx = max(-21.48, min(21.48, side * (21.20 + rng.uniform(0.06, 0.14))))
                wy = rng.uniform(y_a, y_b)
                wz = rng.uniform(0.65, 7.55)
                wing_cards.append((wx, wy, wz, rng.uniform(0.68, 1.12), rng.uniform(0.70, 1.18), rng.uniform(-5.0, 5.0), twist_side))
            y_stem0 = rng.uniform(y_a + 0.15, y_b - 0.15)
            y_stem1 = max(y_a, min(y_b, y_stem0 + rng.uniform(-0.8, 0.8)))
            wing_runners.append(((side * 21.22, y_stem0, 0.45), (side * 21.23, y_stem1, rng.uniform(4.2, 7.6)), 0.022))

    build_vine_collection("return_wings", col_wings, wing_cards, wing_runners)


def add_rainwater_hardware(mats: dict[str, bpy.types.Material], col_main: bpy.types.Collection, col_wings: bpy.types.Collection) -> None:
    """Light-grey box downspouts and star collector hoppers at authentic opening & facade corners."""
    mounts = [
        ("Pavilion SW corner", -21.08, -11.02, col_main),
        ("Pavilion SE corner", 21.08, -11.02, col_main),
        ("Pavilion inner W", -13.25, -10.05, col_main),
        ("Pavilion inner E", 13.25, -10.05, col_main),
        ("Pavilion rear W opening", -21.10, 2.05, col_main),
        ("Pavilion rear E opening", 21.10, 2.05, col_main),
        ("Pavilion rear step W", -15.14, 1.47, col_main),
        ("Pavilion rear step E", 15.14, 1.47, col_main),
        ("Return W S-corner", -21.10, 5.36, col_wings),
        ("Return E S-corner", 21.10, 5.36, col_wings),
        ("Return W NW corner", -21.10, 16.40, col_wings),
        ("Return E NE corner", 21.10, 16.40, col_wings),
    ]
    for label, x, y, target_col in mounts:
        sbox(f"Downspout {label}", x - 0.048, x + 0.048, y - 0.048, y + 0.048, 0.25, Z_EAVE - 0.18, mats["rain"], target_col, (0.5, 0.5))
        sbox(f"Collector hopper {label}", x - 0.12, x + 0.12, y - 0.12, y + 0.12, Z_EAVE - 0.42, Z_EAVE - 0.16, mats["rain"], target_col, (0.4, 0.4))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SRC_BLEND))
    scene = bpy.context.scene

    col_main = bpy.data.collections["01_HISTORIC_MAIN_BAR"]
    col_ped = bpy.data.collections["02_CENTRAL_PEDIMENT_BAY"]
    col_porch = bpy.data.collections["03_SEMICIRCULAR_PORCH"]
    col_spine = bpy.data.collections["04_NORTH_T_STEM_INFERRED"]
    col_wings = bpy.data.collections["06_V13C_OPENING_WINGS"]

    mats = {
        "plaster": bpy.data.materials["PBR - Zibin pale gray lime plaster"],
        "trim": bpy.data.materials["PBR - Pale limestone trim and balusters"],
        "roof": bpy.data.materials["PBR - Dark charcoal-brown ceramic tile"],
        "glaze": bpy.data.materials["PBR - Opaque warm brown-gray glazing"],
        "joinery": bpy.data.materials["PBR - Dark stained timber joinery"],
        "red": bpy.data.materials["PBR - Brownish red roof edge"],
        "porch": bpy.data.materials["PBR - Weathered dark stone porch"],
        "rain": bpy.data.materials["PBR - Painted rainwater metal"],
        "apron": bpy.data.materials["PBR - Recessed ornamental plaster"],
    }
    mats["ivy_leaf"], mats["ivy_stem"] = make_ivy_materials()

    # 1. Remove ALL outdated v14 front walls, wings, pavilions, side windows, cornices, pipes 0/3, roofs, and rear boxes
    remove_main_exact = {
        "Main bar - two-storey walls",
        "Main bar - continuous plinth",
        "End pavilion -1 projecting two-bay walls",
        "End pavilion -1 plinth",
        "End pavilion 1 projecting two-bay walls",
        "End pavilion 1 plinth",
        "End pavilion -1 triangular hipped cross-roof",
        "End pavilion 1 triangular hipped cross-roof",
        "Main bar - left outer Gambrel span",
        "Main bar - right outer Gambrel span",
        "Main bar - left inner attic rear roof connection",
        "Main bar - right inner attic rear roof connection",
        "South roof - visible chimney",
        "South roof - chimney cap",
        "South rainwater pipe 0",
        "South rainwater pipe 3",
    }
    to_remove = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        col_names = {c.name for c in o.users_collection}
        if col_names & {"04_NORTH_T_STEM_INFERRED", "06_V13C_OPENING_WINGS", "08_V13E_FRONT_ROOF_FLASHING"}:
            to_remove.append(o)
            continue
        n = o.name
        if n in remove_main_exact or n.startswith((
            "v12 eave fascia",
            "South dormer ",
            "Main front cornice ",
            "South wing ",
            "South pilaster ",
            "Side -1 inferred",
            "Side 1 inferred",
            "South pipe collar 0-",
            "South pipe collar 3-",
        )):
            to_remove.append(o)
            continue
        if "02_CENTRAL_PEDIMENT_BAY" in col_names and n.startswith((
            "Central lower wall",
            "Central upper wall",
            "Central bay",
            "Central continuous cornice 7.38",
            "Central continuous cornice 10.3",
            "Central upper pilaster",
            "Central recessed upper pilaster",
            "Central pilaster cap",
            "Central south level 3",
            "Upper balcony",
            "Pediment",
        )):
            if not ("4.25" in n):
                to_remove.append(o)
            continue
        if "03_SEMICIRCULAR_PORCH" in col_names and n.startswith("Porch approach step"):
            to_remove.append(o)
            continue

    n_removed = remove_objects(to_remove)

    # 2. Align preserved Central 2F windows (including aprons/sills/lintels) +0.42 m so 2F lintels (~7.48) match wing 2F (7.41)
    central_2f_wins = [
        o for o in col_ped.objects
        if o.type == "MESH" and o.name.startswith("Central south level 2")
    ]
    translate_objects_z(central_2f_wins, 0.42)

    # 3. Build v17 architecture & North Boston ivy vines cleanly
    build_front_compound_and_balcony(mats, col_main, col_ped, col_porch)
    build_rear_compound_and_portico(mats, col_spine, col_wings)
    add_rear_facade_vines(mats, col_spine, col_wings)
    add_rainwater_hardware(mats, col_main, col_wings)

    # Verify single clean UV layer and triangulate any N-gons (>4 verts) for warning-free tangent export
    for o in bpy.data.objects:
        if o.type == "MESH" and str(o.get("building_id", "")) == BID:
            if not o.data.uv_layers:
                raise RuntimeError(f"Missing UV layer on {o.name}")
            if any(len(p.vertices) > 4 for p in o.data.polygons):
                bm = bmesh.new()
                bm.from_mesh(o.data)
                ngons = [f for f in bm.faces if len(f.verts) > 4]
                if ngons:
                    bmesh.ops.triangulate(bm, faces=ngons)
                    bm.to_mesh(o.data)
                bm.free()
                o.data.update()

    bpy.ops.file.pack_all()
    scene["zibin_v17_refinement"] = (
        "Wider End Pavilions (7.90m, 2 sets dual windows/floor) aligned flush at Y=-11.00 with Central 1-2F, "
        "matching 2-set Recessed Wings, front triangle+trapezoid roof, sunken 3F balcony, and North Boston ivy vines"
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    # 4. Merge into 5 production-ready multi-material meshes & export GLB
    res = merge_building(
        {
            "building_id": BID,
            "src_blend": OUT_BLEND,
            "out_blend": MERGED_BLEND,
            "out_glb": MERGED_GLB,
            "skip_collections": {"00_OLD_BASELINE_HIDDEN", "05_CONTEXT", "08_V13E_FRONT_ROOF_FLASHING"},
            "bucket_fn": bucket_43,
        }
    )
    res["removed_v14_objects"] = n_removed
    res["translated_central_2f_objs"] = len(central_2f_wins)
    (OUT_DIR / "stage-report-v17.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"ZIBIN_V17_PASS removed={n_removed} objs={res['pre_merge_objects']}->{res['post_merge_objects']} "
        f"combined={res.get('combined_adjacent_boxes', 0)} pruned_boxes={res.get('removed_degenerate_boxes', 0) + res.get('removed_enclosed_boxes', 0)} "
        f"cleaned_faces={res.get('removed_degenerate_faces', 0) + res.get('removed_duplicate_faces', 0) + res.get('removed_internal_seam_faces', 0)} "
        f"tris={res['post_merge_triangles']} draw_calls={res.get('glb_primitives', 0)} bytes={res['merged_glb_bytes']} "
        f"bounds={res['bounds_min']}..{res['bounds_max']} bounds_diff={res['max_bounds_diff_m']}"
    )


if __name__ == "__main__":
    main()
