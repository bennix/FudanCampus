"""Shared procedural PBR textures, botanical clusters, and hardscape helpers for campus surroundings.

Coordinates: Blender world (X = East, Y = North = -ThreeZ, Z = Up = ThreeY).
Every mesh has zero >4-vert N-gons, explicit normals, clean non-overlapping layers,
and `campusVegetation = True` ONLY on soft foliage (canopies, shrubs, hedges, flowers)
so `build-walk-collision.mjs` preserves walkable ground and collidable tree trunks,
and `web/app/page.tsx` can toggle foliage visibility cleanly.
"""
from __future__ import annotations

import math
import random
import struct
import zlib
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
TEX_DIR = ROOT / "field-review/building-refinement/surroundings/textures"


def _write_png(path: Path, arr_float01: np.ndarray, has_alpha: bool) -> None:
    """Write an (H, W, 3|4) float32 [0..1] array as a lossless 8-bit RGB or RGBA PNG."""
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

    color_type = 6 if has_alpha else 2
    ihdr = struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, level=6))
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _smooth_noise(size: int, cells: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    grid = rng.random((cells, cells), dtype=np.float32)
    coords = np.arange(size, dtype=np.float32) * cells / size
    lo = np.floor(coords).astype(np.int32)
    f = coords - lo
    f = f * f * (3.0 - 2.0 * f)
    hi = (lo + 1) % cells
    a = grid[lo[:, None], lo[None, :]]
    b = grid[lo[:, None], hi[None, :]]
    c = grid[hi[:, None], lo[None, :]]
    d = grid[hi[:, None], hi[None, :]]
    return (a * (1 - f[None, :]) + b * f[None, :]) * (1 - f[:, None]) + (
        c * (1 - f[None, :]) + d * f[None, :]
    ) * f[:, None]


def _fbm(size: int, seed: int, bands: list[tuple[int, float]]) -> np.ndarray:
    total = sum(_smooth_noise(size, c, seed + i * 97) * w for i, (c, w) in enumerate(bands))
    return total / sum(w for _, w in bands)


def ensure_textures(force: bool = False) -> dict[str, Path]:
    """Generate deterministic 256x256 RGB hardscape/bark & 256x256 RGBA cutout foliage PNGs."""
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    names = [
        "asphalt",
        "granite_curb",
        "granite_plaza",
        "concrete_drive",
        "campus_lawn",
        "soil_mulch",
        "bark_camphor",
        "bark_plane",
        "leaf_broadleaf",
        "leaf_conifer",
        "leaf_palm",
        "flower_cluster",
    ]
    paths = {k: TEX_DIR / f"{k}.png" for k in names}
    if not force and all(p.exists() for p in paths.values()):
        return paths

    sz = 256
    u, v = np.meshgrid(
        np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32),
        np.linspace(0.0, 1.0, sz, endpoint=False, dtype=np.float32),
    )
    broad = _fbm(sz, 101, [(4, 0.45), (16, 0.35), (64, 0.20)])
    fine = _fbm(sz, 202, [(32, 0.40), (96, 0.35), (128, 0.25)])

    # 1. Weathered dark slate-charcoal asphalt (authentic road contrast without crushing blacks)
    rng = np.random.default_rng(11)
    speckle = rng.normal(0.0, 0.024, (sz, sz)).astype(np.float32)
    base = 0.34 + (broad - 0.5) * 0.048 + (fine - 0.5) * 0.032 + speckle
    asphalt = np.stack([base * 0.96, base * 0.99, base * 1.04], axis=-1)
    _write_png(paths["asphalt"], asphalt, False)

    # 2. Granite curb blocks (segmented longitudinal joints)
    ju = np.minimum((u * 4.0) % 1.0, 1.0 - (u * 4.0) % 1.0)
    jv = np.minimum((v * 2.0) % 1.0, 1.0 - (v * 2.0) % 1.0)
    joint = (ju < 0.025) | (jv < 0.025)
    gvar = 0.72 + (broad - 0.5) * 0.06 + (fine - 0.5) * 0.05 - joint * 0.16
    curb = np.stack([gvar * 1.01, gvar * 0.99, gvar * 0.95], axis=-1)
    _write_png(paths["granite_curb"], curb, False)

    # 3. Light architectural granite plaza pavers
    pju = np.minimum((u * 6.0) % 1.0, 1.0 - (u * 6.0) % 1.0)
    pjv = np.minimum((v * 6.0) % 1.0, 1.0 - (v * 6.0) % 1.0)
    pjoint = (pju < 0.018) | (pjv < 0.018)
    pvar = 0.74 + (broad - 0.5) * 0.045 + (fine - 0.5) * 0.04 - pjoint * 0.11
    plaza = np.stack([pvar * 1.01, pvar * 1.00, pvar * 0.96], axis=-1)
    _write_png(paths["granite_plaza"], plaza, False)

    # 4. Warm pale concrete drive/walkway
    cju = np.minimum((u * 2.0) % 1.0, 1.0 - (u * 2.0) % 1.0)
    cjv = np.minimum((v * 2.0) % 1.0, 1.0 - (v * 2.0) % 1.0)
    cjoint = (cju < 0.014) | (cjv < 0.014)
    cvar = 0.67 + (broad - 0.5) * 0.055 + (fine - 0.5) * 0.035 - cjoint * 0.08
    conc = np.stack([cvar * 1.00, cvar * 0.99, cvar * 0.95], axis=-1)
    _write_png(paths["concrete_drive"], conc, False)

    # 5. Sunlit-emerald Shanghai campus lawn turf with subtle mower striping & clover variation
    blades = _fbm(sz, 303, [(64, 0.5), (128, 0.5)])
    mow = 0.022 * np.sin(u * 6.0 * math.pi * 2.0)
    r_l = 0.34 + (broad - 0.5) * 0.11 + (blades - 0.5) * 0.07 + mow
    g_l = 0.53 + (broad - 0.5) * 0.10 + (blades - 0.5) * 0.08 + mow
    b_l = 0.17 + (broad - 0.5) * 0.05 + (blades - 0.5) * 0.04
    _write_png(paths["campus_lawn"], np.stack([r_l, g_l, b_l], axis=-1), False)

    # 6. Humus soil / mulch
    svar = 0.22 + (broad - 0.5) * 0.07 + (fine - 0.5) * 0.06
    _write_png(paths["soil_mulch"], np.stack([svar * 1.15, svar * 0.94, svar * 0.76], axis=-1), False)

    # 7. Fissured camphor bark
    ridge = _fbm(sz, 404, [(8, 0.3), (32, 0.4), (96, 0.3)])
    streak = _fbm(sz, 405, [(4, 0.4), (16, 0.6)])
    fiss = 0.25 + (streak - 0.5) * 0.09 + (ridge - 0.5) * 0.11
    _write_png(paths["bark_camphor"], np.stack([fiss * 1.06, fiss * 0.95, fiss * 0.84], axis=-1), False)

    # 8. Mottled London plane bark + lime-washed bottom collar (Z <= 1.2m via v < 0.26)
    patches = _fbm(sz, 505, [(6, 0.6), (16, 0.4)])
    plane_val = np.where(patches > 0.53, 0.66, 0.44) + (fine - 0.5) * 0.08
    plane_rgb = np.stack([plane_val * 1.02, plane_val * 0.99, plane_val * 0.87], axis=-1)
    # In Blender ImageUV v=0 is bottom of image; coat lower trunk
    wash = np.clip((0.26 - v) * 28.0 + (fine - 0.5) * 1.2, 0.0, 1.0)
    lime = np.stack([0.89 + (fine - 0.5) * 0.04] * 3, axis=-1)
    plane_rgb = plane_rgb * (1.0 - wash[..., None]) + lime * wash[..., None]
    _write_png(paths["bark_plane"], plane_rgb, False)

    # 9. Alpha-cutout Broadleaf Twig Cluster (neutral luminous foliage with vein contrast & clean bleed)
    rng_b = random.Random(707)
    alpha = np.zeros((sz, sz), dtype=np.float32)
    lum = np.full((sz, sz), 0.78, dtype=np.float32)
    warm = np.zeros((sz, sz), dtype=np.float32)
    py_grid = v * sz
    px_grid = u * sz

    # Draw central woody/green twig + 26 organic overlapping leaves
    stem_mask = (np.abs(px_grid - 128.0 - 7.0 * np.sin(v * 5.0)) < 2.2) & (py_grid > 18) & (py_grid < 240)
    alpha = np.where(stem_mask, 1.0, alpha)
    lum = np.where(stem_mask, 0.52, lum)

    for li in range(30):
        cx = rng_b.uniform(40, 216)
        cy = rng_b.uniform(34, 224)
        # pull subtly toward disc center so cluster edges look rounded
        dx_c, dy_c = cx - 128.0, cy - 128.0
        dist_c = math.hypot(dx_c, dy_c)
        if dist_c > 88.0:
            scale = 88.0 / dist_c
            cx, cy = 128.0 + dx_c * scale, 128.0 + dy_c * scale
        ang = rng_b.uniform(-math.pi, math.pi)
        rx = rng_b.uniform(17.0, 28.0)
        ry = rx * rng_b.uniform(0.46, 0.64)
        ca, sa = math.cos(ang), math.sin(ang)
        du = (px_grid - cx) * ca + (py_grid - cy) * sa
        dv = -(px_grid - cx) * sa + (py_grid - cy) * ca
        r_ell = np.sqrt((du / rx) ** 2 + (dv / ry) ** 2 + 1e-6)
        in_leaf = r_ell <= 1.0
        midrib = np.abs(dv) < 1.25
        shade = rng_b.uniform(0.68, 1.02)
        leaf_lum = shade * (1.06 - 0.22 * r_ell) * np.where(midrib, 0.84, 1.0)
        # Feather 1-px edge inside alpha without darkening bleed
        alpha = np.where(in_leaf, np.maximum(alpha, np.clip((1.0 - r_ell) * 10.0, 0.0, 1.0)), alpha)
        lum = np.where(in_leaf, leaf_lum, lum)
        warm = np.where(in_leaf, rng_b.uniform(-0.04, 0.06), warm)

    broad_rgba = np.stack(
        [
            np.clip(lum * (0.94 + warm), 0.35, 1.0),
            np.clip(lum * 1.00, 0.42, 1.0),
            np.clip(lum * (0.86 - warm), 0.30, 1.0),
            alpha,
        ],
        axis=-1,
    )
    _write_png(paths["leaf_broadleaf"], broad_rgba, True)

    # 10. Alpha-cutout Conifer Needle Spray (right-side-up tapered cypress/metasequoia spire!)
    # Note: row 0 = image TOP (UV v=1.0 = spire tip); row 255 = image BOTTOM (UV v=0.0 = wide base skirt)
    rng_c = random.Random(808)
    alpha_c = np.zeros((sz, sz), dtype=np.float32)
    lum_c = np.full((sz, sz), 0.72, dtype=np.float32)
    py_px = v * sz
    norm_v = np.clip((242.0 - py_px) / 226.0, 0.0, 1.0)  # 0 at bottom (wide), 1 at top (pointed tip)
    half_cone = 106.0 * (1.0 - 0.88 * (norm_v ** 0.85))
    ripple = 0.72 + 0.28 * np.sin(norm_v * 34.0) * np.cos((px_grid - 128.0) * 0.22)
    in_cone = (py_px > 12.0) & (py_px < 246.0) & (np.abs(px_grid - 128.0) < half_cone * ripple)
    alpha_c = np.where(in_cone, 1.0, alpha_c)
    lum_c = np.where(in_cone, 0.56 + 0.30 * norm_v + 0.10 * ripple, lum_c)
    for ni in range(95):
        t = (ni + 0.5) / 95.0  # 0 at wide bottom -> 1 at sharp apex
        cy = 236.0 - t * 214.0
        span = max(8.0, 96.0 * (1.0 - 0.88 * (t ** 0.85)))
        cx = 128.0 + rng_c.uniform(-span * 0.85, span * 0.85)
        ang = rng_c.uniform(-0.8, 0.8) + (0.45 if cx < 128 else -0.45)
        ca, sa = math.cos(ang), math.sin(ang)
        rx = rng_c.uniform(14.0, 24.0) * (1.0 - 0.45 * t)
        ry = rx * rng_c.uniform(0.32, 0.48)
        du = (px_grid - cx) * ca + (py_px - cy) * sa
        dv = -(px_grid - cx) * sa + (py_px - cy) * ca
        rr = np.sqrt((du / rx) ** 2 + (dv / ry) ** 2 + 1e-6)
        m = rr <= 1.0
        alpha_c = np.where(m, np.maximum(alpha_c, np.clip((1.0 - rr) * 9.0, 0.0, 1.0)), alpha_c)
        sh = (0.64 + 0.34 * t) * rng_c.uniform(0.84, 1.05) * (1.05 - 0.20 * rr)
        lum_c = np.where(m, sh, lum_c)
    con_rgba = np.stack([np.clip(lum_c * 0.86, 0.25, 1.0), np.clip(lum_c * 1.00, 0.30, 1.0), np.clip(lum_c * 0.78, 0.22, 1.0), alpha_c], axis=-1)
    _write_png(paths["leaf_conifer"], con_rgba, True)

    # 11. Alpha-cutout Palm / Cycas Radiating Fan Frond
    alpha_p = np.zeros((sz, sz), dtype=np.float32)
    lum_p = np.full((sz, sz), 0.76, dtype=np.float32)
    # Radiating blades from bottom center (128, 22) upward
    dx_p = px_grid - 128.0
    dy_p = (v * sz) - 24.0
    rad = np.sqrt(dx_p**2 + dy_p**2)
    ang_p = np.arctan2(dy_p, dx_p)  # 0=right, pi/2=up, pi=left
    ray_count = 22.0
    blade_phase = np.abs(np.sin((ang_p - math.pi * 0.5) * ray_count * 0.5))
    max_len = 195.0 - 45.0 * np.abs(ang_p - math.pi * 0.5) / 1.4
    in_fan = (dy_p > 0.0) & (np.abs(ang_p - math.pi * 0.5) < 1.32) & (rad < max_len) & (rad > 12.0)
    blade_mask = in_fan & ((blade_phase > 0.28 + 0.30 * (rad / 200.0)) | (rad < 42.0))
    alpha_p = np.where(blade_mask, 1.0, 0.0)
    lum_p = np.where(blade_mask, 0.70 + 0.28 * (rad / 200.0) + 0.08 * blade_phase, lum_p)
    palm_rgba = np.stack([lum_p * 0.84, lum_p * 1.00, lum_p * 0.72, alpha_p], axis=-1)
    _write_png(paths["leaf_palm"], palm_rgba, True)

    # 12. Alpha-cutout Flowering Bedding Cluster (lush green base + tasteful seasonal blossoms)
    rng_f = random.Random(909)
    alpha_f = np.zeros((sz, sz), dtype=np.float32)
    r_f = np.full((sz, sz), 0.35, dtype=np.float32)
    g_f = np.full((sz, sz), 0.56, dtype=np.float32)
    b_f = np.full((sz, sz), 0.24, dtype=np.float32)
    # Leafy basal mound
    for _ in range(36):
        cx = rng_f.uniform(22, 234)
        cy = rng_f.uniform(18, 175)
        ang = rng_f.uniform(-math.pi, math.pi)
        rx = rng_f.uniform(15.0, 26.0)
        ry = rx * rng_f.uniform(0.48, 0.72)
        ca, sa = math.cos(ang), math.sin(ang)
        du = (px_grid - cx) * ca + (py_grid - cy) * sa
        dv = -(px_grid - cx) * sa + (py_grid - cy) * ca
        rr = np.sqrt((du / rx) ** 2 + (dv / ry) ** 2 + 1e-6)
        m = rr <= 1.0
        alpha_f = np.where(m, np.maximum(alpha_f, np.clip((1.0 - rr) * 10.0, 0.0, 1.0)), alpha_f)
        sh = rng_f.uniform(0.30, 0.56) * (1.0 - 0.15 * rr)
        r_f = np.where(m, sh * 0.72, r_f)
        g_f = np.where(m, sh * 1.08, g_f)
        b_f = np.where(m, sh * 0.48, b_f)
    # Dotted seasonal blossoms (soft rose, creamy white, coral-peach)
    palette = [
        (0.95, 0.62, 0.68),  # soft rose pink
        (0.96, 0.92, 0.84),  # cream white
        (0.93, 0.52, 0.56),  # azalea coral
        (0.84, 0.68, 0.92),  # gentle lavender
    ]
    for _ in range(24):
        cx = rng_f.uniform(28, 228)
        cy = rng_f.uniform(70, 225)
        rad_b = rng_f.uniform(6.5, 11.5)
        col = palette[rng_f.randrange(len(palette))]
        d = np.sqrt((px_grid - cx) ** 2 + (py_grid - cy) ** 2) / rad_b
        m = d <= 1.0
        alpha_f = np.where(m, np.maximum(alpha_f, np.clip((1.0 - d) * 12.0, 0.0, 1.0)), alpha_f)
        core = d < 0.30
        r_f = np.where(m, np.where(core, 0.96, col[0] * (1.0 - 0.18 * d)), r_f)
        g_f = np.where(m, np.where(core, 0.85, col[1] * (1.0 - 0.18 * d)), g_f)
        b_f = np.where(m, np.where(core, 0.38, col[2] * (1.0 - 0.18 * d)), b_f)

    flower_rgba = np.stack([r_f, g_f, b_f, alpha_f], axis=-1)
    _write_png(paths["flower_cluster"], flower_rgba, True)

    return paths


def create_materials() -> dict[str, bpy.types.Material]:
    """Create textured PBR materials for hardscape, trunks, and alpha-cutout foliage."""
    tex_paths = ensure_textures()
    mats: dict[str, bpy.types.Material] = {}

    def make_tex_mat(
        name: str,
        tex_key: str,
        roughness: float,
        metallic: float = 0.0,
        alpha_cutout: bool = False,
        use_vertex_color: bool = False,
        flat_color: tuple[float, float, float, float] | None = None,
    ) -> bpy.types.Material:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()

        out = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        if tex_key:
            img = bpy.data.images.load(str(tex_paths[tex_key]), check_existing=True)
            img.colorspace_settings.name = "sRGB"
            img.pack()
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = img
            if use_vertex_color:
                vcol = nodes.new("ShaderNodeVertexColor")
                vcol.layer_name = "Col"
                mix = nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs[0].default_value = 1.0
                links.new(tex.outputs["Color"], mix.inputs[6])
                links.new(vcol.outputs["Color"], mix.inputs[7])
                links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            else:
                links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            if alpha_cutout:
                gt = nodes.new("ShaderNodeMath")
                gt.operation = "GREATER_THAN"
                gt.inputs[1].default_value = 0.45
                links.new(tex.outputs["Alpha"], gt.inputs[0])
                links.new(gt.outputs[0], bsdf.inputs["Alpha"])
                mat.use_backface_culling = False
        elif flat_color is not None:
            bsdf.inputs["Base Color"].default_value = flat_color
        return mat

    mats["asphalt"] = make_tex_mat("Surroundings_Asphalt", "asphalt", 0.86)
    mats["curb"] = make_tex_mat("Surroundings_GraniteCurb", "granite_curb", 0.78)
    mats["plaza"] = make_tex_mat("Surroundings_GranitePlaza", "granite_plaza", 0.76)
    mats["concrete"] = make_tex_mat("Surroundings_ConcreteDrive", "concrete_drive", 0.82)
    mats["lawn"] = make_tex_mat("Surroundings_CampusLawn", "campus_lawn", 0.94)
    mats["soil"] = make_tex_mat("Surroundings_SoilMulch", "soil_mulch", 0.96)
    mats["hedge_core"] = make_tex_mat("Surroundings_HedgeCore", "", 0.92, flat_color=(0.075, 0.20, 0.045, 1.0))
    mats["road_line"] = make_tex_mat("Surroundings_RoadMark", "", 0.80, flat_color=(0.82, 0.83, 0.81, 1.0))
    mats["stele"] = make_tex_mat("Surroundings_HeritageStone", "granite_plaza", 0.72)
    mats["cedar"] = make_tex_mat("Surroundings_CedarGate", "", 0.72, flat_color=(0.45, 0.23, 0.10, 1.0))
    mats["lamp_metal"] = make_tex_mat("Surroundings_LampMetal", "", 0.35, metallic=0.75, flat_color=(0.24, 0.26, 0.28, 1.0))
    mats["lamp_glow"] = make_tex_mat("Surroundings_LampLens", "", 0.18, flat_color=(0.94, 0.92, 0.85, 1.0))
    mats["bark_camphor"] = make_tex_mat("Surroundings_BarkCamphor", "bark_camphor", 0.92)
    mats["bark_plane"] = make_tex_mat("Surroundings_BarkPlane", "bark_plane", 0.90)
    mats["foliage_broadleaf"] = make_tex_mat(
        "Surroundings_FoliageBroadleaf", "leaf_broadleaf", 0.88, alpha_cutout=True, use_vertex_color=True
    )
    mats["foliage_conifer"] = make_tex_mat(
        "Surroundings_FoliageConifer", "leaf_conifer", 0.88, alpha_cutout=True, use_vertex_color=True
    )
    mats["foliage_palm"] = make_tex_mat(
        "Surroundings_FoliagePalm", "leaf_palm", 0.86, alpha_cutout=True, use_vertex_color=True
    )
    mats["foliage_flower"] = make_tex_mat(
        "Surroundings_FoliageFlower", "flower_cluster", 0.85, alpha_cutout=True, use_vertex_color=True
    )
    return mats


# ---------------------------------------------------------------------------
# Geometry Accumulator (Direct fast BMesh builder merged cleanly by group)
# ---------------------------------------------------------------------------

class SurroundingsBuilder:
    """Accumulates clean non-overlapping hardscape, trunks, and alpha-cutout foliage into grouped meshes."""

    def __init__(self, col_name: str = "Surroundings"):
        self.mats = create_materials()
        self.col = bpy.data.collections.new(col_name)
        bpy.context.scene.collection.children.link(self.col)
        # bucket_name -> dict(mat_name -> list of (verts_world, faces_local, uvs_per_face, vcol_per_vert))
        self.buckets: dict[str, dict[str, list]] = {}

    def _add_raw(
        self,
        bucket: str,
        mat_key: str,
        verts: list[tuple[float, float, float]],
        faces: list[tuple[int, ...]],
        uvs_per_face: list[list[tuple[float, float]]] | None = None,
        vert_cols: list[tuple[float, float, float, float]] | None = None,
    ) -> None:
        self.buckets.setdefault(bucket, {}).setdefault(mat_key, []).append(
            (verts, faces, uvs_per_face, vert_cols)
        )

    def add_box(
        self,
        bucket: str,
        mat_key: str,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float,
        z1: float,
        tile_uv: tuple[float, float] = (2.0, 2.0),
    ) -> None:
        if x1 <= x0 + 1e-4 or y1 <= y0 + 1e-4 or z1 <= z0 + 1e-4:
            return
        verts = [
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        ]
        uvs = []
        su, sv = tile_uv
        for f in faces:
            xs = [verts[i][0] for i in f]
            ys = [verts[i][1] for i in f]
            zs = [verts[i][2] for i in f]
            # Pick projection axes
            if max(zs) - min(zs) < 1e-4:
                uvs.append([(verts[i][0] / su, verts[i][1] / sv) for i in f])
            elif max(xs) - min(xs) < 1e-4:
                uvs.append([(verts[i][1] / su, verts[i][2] / sv) for i in f])
            else:
                uvs.append([(verts[i][0] / su, verts[i][2] / sv) for i in f])
        self._add_raw(bucket, mat_key, verts, faces, uvs, None)

    def add_quad_prism(
        self,
        bucket: str,
        mat_key: str,
        xy4: list[tuple[float, float]],
        z0: float,
        z1: float,
        tile_uv: tuple[float, float] = (2.0, 2.0),
        z_top_list: list[float] | None = None,
    ) -> None:
        """Create a 4-corner prism (e.g. flared plaza or sloped road ramp). xy4 must be CCW."""
        # Ensure CCW orientation in XY
        area2 = sum(
            xy4[i][0] * xy4[(i + 1) % 4][1] - xy4[(i + 1) % 4][0] * xy4[i][1]
            for i in range(4)
        )
        pts = list(xy4) if area2 > 0 else list(reversed(xy4))
        zt = z_top_list if z_top_list is not None else [z1, z1, z1, z1]
        if area2 <= 0 and z_top_list is not None:
            zt = list(reversed(z_top_list))
        verts = [(pts[i][0], pts[i][1], z0) for i in range(4)] + [
            (pts[i][0], pts[i][1], zt[i]) for i in range(4)
        ]
        faces = [
            (0, 3, 2, 1), (4, 5, 6, 7),
            (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        ]
        su, sv = tile_uv
        uvs = []
        for fi, f in enumerate(faces):
            if fi < 2:
                uvs.append([(verts[i][0] / su, verts[i][1] / sv) for i in f])
            else:
                # side faces along edge length x height
                p0, p1 = verts[f[0]], verts[f[1]]
                elen = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
                uvs.append([
                    (0.0, verts[f[0]][2] / sv),
                    (elen / su, verts[f[1]][2] / sv),
                    (elen / su, verts[f[2]][2] / sv),
                    (0.0, verts[f[3]][2] / sv),
                ])
        self._add_raw(bucket, mat_key, verts, faces, uvs, None)

    def add_road_strip(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z_top: float = 0.04,
        mat_key: str = "asphalt",
    ) -> None:
        self.add_box("RoadsAndCurbs", mat_key, x0, x1, y0, y1, -0.12, z_top, (4.0, 4.0))

    def add_road_ramp(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        axis: str,
        z_a: float,
        z_b: float,
        mat_key: str = "asphalt",
    ) -> None:
        """Smooth sloped prism bridging Z=z_a at start to Z=z_b at end along 'x' or 'y'."""
        xy4 = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if axis == "x":
            zt = [z_a, z_b, z_b, z_a]
        else:
            zt = [z_a, z_a, z_b, z_b]
        self.add_quad_prism("RoadsAndCurbs", mat_key, xy4, -0.12, max(z_a, z_b), (4.0, 4.0), z_top_list=zt)

    def add_plaza(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z_top: float = 0.05,
        mat_key: str = "plaza",
        tile: float = 3.0,
    ) -> None:
        self.add_box("LawnsAndPlazas", mat_key, x0, x1, y0, y1, -0.12, z_top, (tile, tile))

    def add_curbed_lawn(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        curb_sides: str = "SWNE",
        z_lawn: float = 0.07,
        z_curb: float = 0.16,
        cw: float = 0.18,
        soil_instead: bool = False,
    ) -> None:
        """Clean non-overlapping raised lawn + flush perimeter granite curbs."""
        ix0 = x0 + (cw if "W" in curb_sides else 0.0)
        ix1 = x1 - (cw if "E" in curb_sides else 0.0)
        iy0 = y0 + (cw if "S" in curb_sides else 0.0)
        iy1 = y1 - (cw if "N" in curb_sides else 0.0)
        self.add_box(
            "LawnsAndPlazas",
            "soil" if soil_instead else "lawn",
            ix0, ix1, iy0, iy1, -0.10, z_lawn, (5.5, 5.5),
        )
        # Non-overlapping granite curbs around the perimeter
        if "S" in curb_sides:
            self.add_box("RoadsAndCurbs", "curb", x0, x1, y0, y0 + cw, -0.10, z_curb, (1.6, 0.4))
        if "N" in curb_sides:
            self.add_box("RoadsAndCurbs", "curb", x0, x1, y1 - cw, y1, -0.10, z_curb, (1.6, 0.4))
        if "W" in curb_sides:
            self.add_box("RoadsAndCurbs", "curb", x0, x0 + cw, iy0, iy1, -0.10, z_curb, (1.6, 0.4))
        if "E" in curb_sides:
            self.add_box("RoadsAndCurbs", "curb", x1 - cw, x1, iy0, iy1, -0.10, z_curb, (1.6, 0.4))

    def _add_tapered_limb(
        self,
        p0: Vector,
        p1: Vector,
        r0: float,
        r1: float,
        sides: int,
        mat_key: str,
        v_lo: float = 0.0,
        v_hi: float = 1.0,
    ) -> None:
        d = p1 - p0
        if d.length < 1e-4:
            return
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        verts = []
        for idx, (pt, rad) in enumerate(((p0, r0), (p1, r1))):
            for s in range(sides):
                ang = 2.0 * math.pi * s / sides
                local = Vector((rad * math.cos(ang), rad * math.sin(ang), 0.0))
                w = pt + (rot @ local)
                verts.append((w.x, w.y, w.z))
        faces = []
        uvs = []
        for s in range(sides):
            sn = (s + 1) % sides
            faces.append((s, sn, sides + sn, sides + s))
            u0 = s / sides
            u1 = (s + 1) / sides
            uvs.append([(u0, v_lo), (u1, v_lo), (u1, v_hi), (u0, v_hi)])
        if r1 > 0.02:
            top_f = tuple(range(sides, 2 * sides))
            faces.append(top_f)
            uvs.append([(0.5, v_hi)] * sides)
        self._add_raw("TreeTrunks", mat_key, verts, faces, uvs, None)

    def _add_card(
        self,
        bucket: str,
        mat_key: str,
        center: Vector,
        right: Vector,
        up: Vector,
        half_w: float,
        half_h: float,
        tint_rgb: tuple[float, float, float],
    ) -> None:
        p0 = center - right * half_w - up * half_h
        p1 = center + right * half_w - up * half_h
        p2 = center + right * half_w + up * half_h
        p3 = center - right * half_w + up * half_h
        verts = [(p0.x, p0.y, p0.z), (p1.x, p1.y, p1.z), (p2.x, p2.y, p2.z), (p3.x, p3.y, p3.z)]
        faces = [(0, 1, 2, 3)]
        uvs = [[(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]]
        # Note: convert desired sRGB-ish visual tone cleanly -> linear VertexColor in Blender
        # Blender ShaderNodeVertexColor expects linear RGB floats
        col_lin = tuple(pow(max(0.0, min(1.0, c)), 2.2) for c in tint_rgb) + (1.0,)
        self._add_raw(bucket, mat_key, verts, faces, uvs, [col_lin, col_lin, col_lin, col_lin])

    def add_broadleaf_tree(
        self,
        x: float,
        y: float,
        z0: float = 0.04,
        height: float = 7.5,
        crown_r: float = 3.0,
        species: str = "camphor",
        seed: int = 1,
        multi_stem: int = 1,
    ) -> None:
        """Build tapered trunk/boughs (collidable) + rich alpha-cutout broadleaf crown (campusVegetation=True)."""
        rng = random.Random(seed)
        if species == "plane":
            bucket = "Canopy_Plane"
            bark_key = "bark_plane"
            palette = ((0.36, 0.58, 0.20), (0.48, 0.68, 0.25), (0.58, 0.76, 0.30))
        elif species == "gold_accent":
            bucket = "Canopy_SeasonalAccent"
            bark_key = "bark_camphor"
            palette = ((0.52, 0.64, 0.16), (0.66, 0.75, 0.21), (0.76, 0.82, 0.26))
        elif species == "maple":
            bucket = "Canopy_SeasonalAccent"
            bark_key = "bark_camphor"
            palette = ((0.64, 0.18, 0.14), (0.80, 0.25, 0.17), (0.90, 0.34, 0.20))
        else:
            bucket = "Canopy_Evergreen"
            bark_key = "bark_camphor"
            palette = ((0.25, 0.46, 0.17), (0.34, 0.57, 0.22), (0.42, 0.66, 0.27))

        trunk_h = height * (0.44 if species != "plane" else 0.50)
        crown_cz = z0 + trunk_h + (height - trunk_h) * 0.42
        crown_hz = (height - trunk_h) * 0.58

        base_r = max(0.11, min(0.26, height * 0.028))
        stems = max(1, multi_stem)
        for si in range(stems):
            off_ang = 2.0 * math.pi * si / stems + rng.uniform(-0.2, 0.2)
            spread = 0.0 if stems == 1 else 0.32 * crown_r
            lean_x = spread * math.cos(off_ang)
            lean_y = spread * math.sin(off_ang)
            p_base = Vector((x + lean_x * 0.15, y + lean_y * 0.15, z0 - 0.05))
            p_mid = Vector((x + lean_x * 0.65, y + lean_y * 0.65, z0 + trunk_h * 0.65))
            p_fork = Vector((x + lean_x * 1.0, y + lean_y * 1.0, z0 + trunk_h))
            sr0 = base_r * (1.0 if stems == 1 else 0.55)
            # Lower trunk mapped v=[0..0.34] so lime wash covers bottom on plane trees
            self._add_tapered_limb(p_base, p_mid, sr0, sr0 * 0.72, 6, bark_key, 0.02, 0.25)
            self._add_tapered_limb(p_mid, p_fork, sr0 * 0.72, sr0 * 0.48, 6, bark_key, 0.26, 0.90)
            # Main upward boughs
            n_bough = 3 if stems == 1 else 2
            for bi in range(n_bough):
                ba = off_ang + 2.0 * math.pi * bi / n_bough + rng.uniform(-0.3, 0.3)
                br = crown_r * rng.uniform(0.38, 0.56)
                bp1 = Vector((
                    p_fork.x + br * math.cos(ba),
                    p_fork.y + br * math.sin(ba),
                    p_fork.z + crown_hz * rng.uniform(0.45, 0.85),
                ))
                self._add_tapered_limb(p_fork, bp1, sr0 * 0.34, sr0 * 0.12, 5, bark_key, 0.35, 0.95)

        # Distribute intersecting leaf-cluster cards smoothly over ellipsoidal crown shells
        n_cards = 26 if height < 4.5 else (32 if height < 7.0 else 36)
        golden = math.pi * (3.0 - math.sqrt(5.0))
        card_sz = crown_r * rng.uniform(0.46, 0.54)
        for ci in range(n_cards):
            t = (ci + 0.5) / n_cards
            elev = 1.0 - 2.0 * t
            r_ring = math.sqrt(max(0.0, 1.0 - elev * elev))
            theta = ci * golden + rng.uniform(-0.25, 0.25)
            shell = 0.55 + 0.40 * (t ** 0.35) * rng.uniform(0.85, 1.08)
            pt = Vector((
                x + math.cos(theta) * r_ring * crown_r * shell,
                y + math.sin(theta) * r_ring * crown_r * shell,
                crown_cz + elev * crown_hz * shell,
            ))
            # Crossed tilted cards (avoid horizontal flat stacking)
            az = theta + rng.uniform(-0.8, 0.8)
            tilt = rng.uniform(0.35, 1.15)
            rot = Euler((tilt, rng.uniform(-0.5, 0.5), az), "XYZ").to_matrix()
            right = (rot @ Vector((1.0, 0.0, 0.0))).normalized()
            up = (rot @ Vector((0.0, 0.0, 1.0))).normalized()
            shade_fac = 0.62 + 0.38 * ((elev + 1.0) * 0.5) * rng.uniform(0.85, 1.05)
            p_base_c = palette[2] if elev > 0.25 else (palette[1] if elev > -0.25 else palette[0])
            tint = tuple(min(1.0, c * shade_fac) for c in p_base_c)
            hw = card_sz * rng.uniform(0.82, 1.15)
            self._add_card(bucket, "foliage_broadleaf", pt, right, up, hw, hw, tint)
            if ci % 3 == 0:
                # Orthogonal cross-card on 1/3 of clusters for rich omni-directional volume
                self._add_card(bucket, "foliage_broadleaf", pt, right.cross(up).normalized(), up, hw * 0.92, hw * 0.92, tint)

    def add_conifer_tree(
        self,
        x: float,
        y: float,
        z0: float = 0.04,
        height: float = 8.8,
        crown_r: float = 2.0,
        seed: int = 1,
    ) -> None:
        """Full plush conical Metasequoia / Cedar spire with crossed vertical planes + dense tiered skirts."""
        rng = random.Random(seed)
        r0 = max(0.10, min(0.22, height * 0.025))
        self._add_tapered_limb(
            Vector((x, y, z0 - 0.05)),
            Vector((x, y, z0 + height * 0.88)),
            r0,
            0.03,
            6,
            "bark_camphor",
            0.0,
            1.0,
        )
        # 3 crossed vertical tapered frond silhouettes spanning the full crown height
        cone_h = height * 0.92
        cz = z0 + height * 0.08 + cone_h * 0.5
        up_z = Vector((0.0, 0.0, 1.0))
        for pi in range(3):
            ang = pi * (math.pi / 3.0) + rng.uniform(-0.08, 0.08)
            right = Vector((math.cos(ang), math.sin(ang), 0.0))
            sh = 0.72 + 0.14 * (pi % 2)
            self._add_card(
                "Canopy_ConiferPalm", "foliage_conifer", Vector((x, y, cz)), right, up_z,
                crown_r * 1.15, cone_h * 0.52, (0.24 * sh, 0.50 * sh, 0.20 * sh)
            )
        # 4 dense outward-pitched needle collars from bottom to mid-upper crown
        for ti in range(4):
            ft = ti / 3.0
            tz = z0 + height * (0.20 + 0.48 * ft)
            tr = crown_r * (1.02 - 0.58 * ft)
            n_f = 4 if ft < 0.75 else 3
            for fi in range(n_f):
                ang = 2.0 * math.pi * fi / n_f + ti * 0.6 + rng.uniform(-0.12, 0.12)
                radial = Vector((math.cos(ang), math.sin(ang), 0.0))
                pt = Vector((x, y, tz)) + radial * (tr * 0.34)
                up = (radial * 0.52 + Vector((0.0, 0.0, 0.85))).normalized()
                right = radial.cross(Vector((0.0, 0.0, 1.0))).normalized()
                sh = 0.70 + 0.26 * ft
                self._add_card(
                    "Canopy_ConiferPalm", "foliage_conifer", pt, right, up,
                    tr * 0.92, tr * 0.78, (0.24 * sh, 0.50 * sh, 0.20 * sh)
                )

    def add_palm_tree(
        self,
        x: float,
        y: float,
        z0: float = 0.72,
        height: float = 6.5,
        frond_r: float = 2.35,
        seed: int = 1,
    ) -> None:
        """Signature courtyard windmill palm (棕榈) for Guanghua West open square courtyard."""
        rng = random.Random(seed)
        r0 = 0.14
        top = Vector((x, y, z0 + height))
        self._add_tapered_limb(Vector((x, y, z0 - 0.08)), top, r0, r0 * 0.72, 6, "bark_camphor", 0.0, 1.0)
        for ring in range(2):
            n_f = 8
            pitch = 0.42 if ring == 0 else -0.18
            for fi in range(n_f):
                ang = 2.0 * math.pi * fi / n_f + ring * 0.4 + rng.uniform(-0.08, 0.08)
                radial = Vector((math.cos(ang), math.sin(ang), pitch)).normalized()
                pt = top + radial * (frond_r * 0.52)
                right = Vector((-math.sin(ang), math.cos(ang), 0.0)).normalized()
                up = radial
                sh = 0.88 + 0.12 * ring
                self._add_card(
                    "Canopy_ConiferPalm", "foliage_palm", pt, right, up,
                    frond_r * 0.62, frond_r * 0.66, (0.28 * sh, 0.56 * sh, 0.22 * sh)
                )

    def add_cycas(self, x: float, y: float, z0: float = 0.06, radius: float = 0.95, seed: int = 1) -> None:
        """Tropical Cycas (苏铁) rosette for Guanghua West planters/entrance."""
        rng = random.Random(seed)
        center = Vector((x, y, z0 + 0.30))
        self._add_tapered_limb(Vector((x, y, z0 - 0.04)), center, 0.11, 0.09, 5, "bark_camphor")
        for fi in range(10):
            ang = 2.0 * math.pi * fi / 10.0 + rng.uniform(-0.10, 0.10)
            radial = Vector((math.cos(ang), math.sin(ang), 0.46)).normalized()
            pt = center + radial * (radius * 0.48)
            right = Vector((-math.sin(ang), math.cos(ang), 0.0)).normalized()
            self._add_card(
                "Canopy_ConiferPalm", "foliage_palm", pt, right, radial,
                radius * 0.48, radius * 0.58, (0.27, 0.54, 0.20)
            )

    def add_dome_shrub(
        self,
        x: float,
        y: float,
        z0: float = 0.06,
        radius: float = 0.78,
        height: float = 1.15,
        seed: int = 1,
        tint: tuple[float, float, float] = (0.27, 0.52, 0.20),
    ) -> None:
        """Manicured plump evergreen dome shrub with shadowed core + alpha-cutout leaf cloak."""
        rng = random.Random(seed)
        # Compact 6-sided double-frustum foliage core inside ShrubsAndHedges (toggles with vegetation)
        rc = radius * 0.68
        hc = height * 0.80
        z_mid = z0 + hc * 0.48
        z_top = z0 + hc
        verts = [(x, y, z0 - 0.02)]
        for s in range(6):
            a = 2.0 * math.pi * s / 6.0
            verts.append((x + rc * 0.82 * math.cos(a), y + rc * 0.82 * math.sin(a), z0 + 0.08))
        for s in range(6):
            a = 2.0 * math.pi * s / 6.0
            verts.append((x + rc * math.cos(a), y + rc * math.sin(a), z_mid))
        verts.append((x, y, z_top))
        faces = []
        for s in range(6):
            sn = (s + 1) % 6
            faces.append((0, 1 + sn, 1 + s))
            faces.append((1 + s, 1 + sn, 7 + sn, 7 + s))
            faces.append((7 + s, 7 + sn, 13))
        uvs = [[(0.5, 0.5)] * len(f) for f in faces]
        self._add_raw("ShrubsAndHedges", "hedge_core", verts, faces, uvs, [(1, 1, 1, 1)] * len(verts))

        cz = z0 + height * 0.46
        rz = height * 0.50
        n_cards = 14
        golden = math.pi * (3.0 - math.sqrt(5.0))
        for ci in range(n_cards):
            t = (ci + 0.5) / n_cards
            elev = 0.92 - 1.5 * t
            rr = math.sqrt(max(0.0, 1.0 - elev * elev))
            theta = ci * golden + rng.uniform(-0.2, 0.2)
            pt = Vector((
                x + math.cos(theta) * rr * radius * 0.60,
                y + math.sin(theta) * rr * radius * 0.60,
                cz + elev * rz * 0.58,
            ))
            rot = Euler((rng.uniform(0.3, 1.2), rng.uniform(-0.4, 0.4), theta), "XYZ").to_matrix()
            right = (rot @ Vector((1.0, 0.0, 0.0))).normalized()
            up = (rot @ Vector((0.0, 0.0, 1.0))).normalized()
            sh = 0.72 + 0.28 * ((elev + 0.6) / 1.5)
            col = tuple(min(1.0, c * sh) for c in tint)
            hw = radius * 0.78 * rng.uniform(0.90, 1.12)
            self._add_card("ShrubsAndHedges", "foliage_broadleaf", pt, right, up, hw, hw * 0.92, col)

    def add_clipped_hedge(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float = 0.06,
        height: float = 0.58,
        tint: tuple[float, float, float] = (0.25, 0.49, 0.19),
    ) -> None:
        """Lush manicured border hedge: inset evergreen core cloaked in outward-facing leaf cards."""
        cx = 0.5 * (x0 + x1)
        cy = 0.5 * (y0 + y1)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        length = max(dx, dy)
        thick = min(dx, dy)
        horiz = dx >= dy
        n = max(2, int(round(length / max(0.45, thick * 0.72))))
        step = length / n
        w_card = step * 0.72
        h_card = height * 0.62
        cz = z0 + height * 0.50
        # Soil trench base + shadowed solid hedge core (in ShrubsAndHedges so it toggles with trees!)
        self.add_box("LawnsAndPlazas", "soil", x0, x1, y0, y1, z0 - 0.05, z0 + 0.03, (1.0, 1.0))
        pad = min(0.14, thick * 0.24)
        self.add_box("ShrubsAndHedges", "hedge_core", x0 + pad, x1 - pad, y0 + pad, y1 - pad, z0 + 0.02, z0 + height - 0.10, (1.0, 1.0))
        off = thick * 0.30
        for i in range(n):
            u_off = -length * 0.5 + (i + 0.5) * step
            sh = 0.82 + 0.18 * ((i % 3) / 2.0)
            col = tuple(min(1.0, c * sh) for c in tint)
            if horiz:
                pt_s = Vector((cx + u_off, cy - off, cz))
                pt_n = Vector((cx + u_off, cy + off, cz))
                pt_t = Vector((cx + u_off, cy, z0 + height * 0.86))
                self._add_card("ShrubsAndHedges", "foliage_broadleaf", pt_s, Vector((1, 0, 0)), Vector((0, 0.25, 0.97)), w_card, h_card, col)
                self._add_card("ShrubsAndHedges", "foliage_broadleaf", pt_n, Vector((1, 0, 0)), Vector((0, -0.25, 0.97)), w_card, h_card, col)
                self._add_card("ShrubsAndHedges", "foliage_broadleaf", pt_t, Vector((1, 0, 0)), Vector((0, 1, 0.25)).normalized(), w_card, thick * 0.72, col)
            else:
                pt_w = Vector((cx - off, cy + u_off, cz))
                pt_e = Vector((cx + off, cy + u_off, cz))
                pt_t = Vector((cx, cy + u_off, z0 + height * 0.86))
                self._add_card("ShrubsAndHedges", "foliage_broadleaf", pt_w, Vector((0, 1, 0)), Vector((0.25, 0, 0.97)), w_card, h_card, col)
                self._add_card("ShrubsAndHedges", "foliage_broadleaf", pt_e, Vector((0, 1, 0)), Vector((-0.25, 0, 0.97)), w_card, h_card, col)
                self._add_card("ShrubsAndHedges", "foliage_broadleaf", pt_t, Vector((0, 1, 0)), Vector((1, 0, 0.25)).normalized(), w_card, thick * 0.72, col)

    def add_flowerbed(
        self,
        x0: float,
        x1: float,
        y0: float,
        y1: float,
        z0: float = 0.06,
        height: float = 0.40,
        curbed: bool = True,
    ) -> None:
        """Tasteful low seasonal flowering border bed with optional low granite border."""
        if curbed:
            self.add_curbed_lawn(x0, x1, y0, y1, "SWNE", z_lawn=z0 + 0.02, z_curb=z0 + 0.08, cw=0.12, soil_instead=True)
            x0, x1 = x0 + 0.14, x1 - 0.14
            y0, y1 = y0 + 0.14, y1 - 0.14
        else:
            self.add_box("LawnsAndPlazas", "soil", x0, x1, y0, y1, z0 - 0.04, z0 + 0.02, (1.0, 1.0))
        dx, dy = x1 - x0, y1 - y0
        if dx <= 0.1 or dy <= 0.1:
            return
        nx = max(1, int(round(dx / 0.55)))
        ny = max(1, int(round(dy / 0.55)))
        for ix in range(nx):
            for iy in range(ny):
                px = x0 + (ix + 0.5) * (dx / nx)
                py = y0 + (iy + 0.5) * (dy / ny)
                pt = Vector((px, py, z0 + height * 0.48))
                sh = 0.90 + 0.10 * ((ix + iy) % 2)
                self._add_card("Flowerbeds", "foliage_flower", pt, Vector((1, 0, 0)), Vector((0, 0.18, 0.98)), 0.36, height * 0.54, (sh, sh, sh))
                self._add_card("Flowerbeds", "foliage_flower", pt, Vector((0, 1, 0)), Vector((-0.18, 0, 0.98)), 0.36, height * 0.54, (sh, sh, sh))

    def add_streetlamp(self, x: float, y: float, z0: float = 0.06, height: float = 3.2) -> None:
        """Slim campus pedestrian post lamp."""
        self.add_box("SiteProps", "lamp_metal", x - 0.05, x + 0.05, y - 0.05, y + 0.05, z0 - 0.04, z0 + height - 0.25, (1.0, 1.0))
        self.add_box("SiteProps", "lamp_glow", x - 0.24, x + 0.24, y - 0.24, y + 0.24, z0 + height - 0.25, z0 + height - 0.14, (1.0, 1.0))
        self.add_box("SiteProps", "lamp_metal", x - 0.30, x + 0.30, y - 0.30, y + 0.30, z0 + height - 0.14, z0 + height - 0.06, (1.0, 1.0))

    def add_stele(self, x: float, y: float, z0: float = 0.06) -> None:
        """Xianghui Hall stone heritage stele (文物保护碑)."""
        self.add_box("SiteProps", "stele", x - 0.58, x + 0.58, y - 0.28, y + 0.28, z0 - 0.04, z0 + 0.22, (1.0, 1.0))
        self.add_box("SiteProps", "stele", x - 0.45, x + 0.45, y - 0.14, y + 0.14, z0 + 0.22, z0 + 1.08, (1.0, 1.0))

    def add_taihu_rock(self, x: float, y: float, z0: float = 0.06) -> None:
        """Organic sculpted ornamental Taihu garden rock cluster beside Xianghui East portal."""
        # Tapered irregular 6-sided vertical limestone spire + asymmetrical side outcrops
        verts = [
            (x - 0.42, y - 0.22, z0 - 0.04), (x + 0.36, y - 0.26, z0 - 0.04), (x + 0.48, y + 0.08, z0 - 0.04),
            (x + 0.24, y + 0.30, z0 - 0.04), (x - 0.28, y + 0.26, z0 - 0.04), (x - 0.48, y - 0.02, z0 - 0.04),
            (x - 0.28, y - 0.16, z0 + 0.56), (x + 0.18, y - 0.20, z0 + 0.62), (x + 0.34, y + 0.12, z0 + 0.72),
            (x + 0.10, y + 0.22, z0 + 0.88), (x - 0.20, y + 0.18, z0 + 0.94), (x - 0.36, y - 0.04, z0 + 0.76),
        ]
        faces = [
            (0, 5, 4, 3), (0, 3, 2, 1),
            (6, 7, 8, 9), (6, 9, 10, 11),
        ]
        for s in range(6):
            sn = (s + 1) % 6
            faces.append((s, sn, 6 + sn, 6 + s))
        uvs = [[(0.2 + 0.1 * (i % 3), 0.2 + 0.1 * ((i + 1) % 3)) for i in range(len(f))] for f in faces]
        self._add_raw("SiteProps", "stele", verts, faces, uvs, None)

    def add_garden_gate(self, x0: float, x1: float, y0: float, y1: float, z0: float = 0.06, height: float = 1.25) -> None:
        """Low warm cedar courtyard timber gate (automatically aligns span along longer XY axis)."""
        if abs(x1 - x0) >= abs(y1 - y0):
            xm = 0.5 * (x0 + x1)
            self.add_box("SiteProps", "cedar", x0, x0 + 0.12, y0, y1, z0 - 0.04, z0 + height + 0.06, (1.0, 1.0))
            self.add_box("SiteProps", "cedar", x1 - 0.12, x1, y0, y1, z0 - 0.04, z0 + height + 0.06, (1.0, 1.0))
            self.add_box("SiteProps", "cedar", x0 + 0.12, xm - 0.03, y0 + 0.02, y1 - 0.02, z0 + 0.04, z0 + height, (1.0, 1.0))
            self.add_box("SiteProps", "cedar", xm + 0.03, x1 - 0.12, y0 + 0.02, y1 - 0.02, z0 + 0.04, z0 + height, (1.0, 1.0))
        else:
            ym = 0.5 * (y0 + y1)
            self.add_box("SiteProps", "cedar", x0, x1, y0, y0 + 0.12, z0 - 0.04, z0 + height + 0.06, (1.0, 1.0))
            self.add_box("SiteProps", "cedar", x0, x1, y1 - 0.12, y1, z0 - 0.04, z0 + height + 0.06, (1.0, 1.0))
            self.add_box("SiteProps", "cedar", x0 + 0.02, x1 - 0.02, y0 + 0.12, ym - 0.03, z0 + 0.04, z0 + height, (1.0, 1.0))
            self.add_box("SiteProps", "cedar", x0 + 0.02, x1 - 0.02, ym + 0.03, y1 - 0.12, z0 + 0.04, z0 + height, (1.0, 1.0))

    def add_wheelchair_ramp(self, x0: float, x1: float, y0: float, y1: float, z_lo: float, z_hi: float) -> None:
        """Accessible sloped granite ramp along Y with sleek stainless handrails."""
        self.add_road_ramp(x0, x1, y0, y1, "y", z_hi, z_lo, mat_key="plaza")
        # Low curb & handrail posts on outer X=x0
        for t in (0.08, 0.50, 0.92):
            py = y0 + t * (y1 - y0)
            pz = z_hi + t * (z_lo - z_hi)
            self.add_box("SiteProps", "lamp_metal", x0 + 0.04, x0 + 0.10, py - 0.03, py + 0.03, pz, pz + 0.85, (1.0, 1.0))
        self.add_tapered_limb_prop(Vector((x0 + 0.07, y0, z_hi + 0.85)), Vector((x0 + 0.07, y1, z_lo + 0.85)), 0.03)

    def add_tapered_limb_prop(self, p0: Vector, p1: Vector, r: float) -> None:
        d = p1 - p0
        rot = d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        verts = []
        for pt in (p0, p1):
            for s in range(6):
                ang = 2.0 * math.pi * s / 6
                w = pt + (rot @ Vector((r * math.cos(ang), r * math.sin(ang), 0.0)))
                verts.append((w.x, w.y, w.z))
        faces = [(s, (s + 1) % 6, 6 + ((s + 1) % 6), 6 + s) for s in range(6)]
        uvs = [[(0, 0), (1, 0), (1, 1), (0, 1)] for _ in faces]
        self._add_raw("SiteProps", "lamp_metal", verts, faces, uvs, None)

    def finalize_and_export(self, blend_path: Path, glb_path: Path) -> dict:
        """Build consolidated meshes, tag campusVegetation, pack, save .blend, and export .glb."""
        vegetation_buckets = {
            "Canopy_Evergreen",
            "Canopy_Plane",
            "Canopy_SeasonalAccent",
            "Canopy_ConiferPalm",
            "ShrubsAndHedges",
            "Flowerbeds",
        }
        stats = {}
        total_tris = 0
        for bname, mat_dict in self.buckets.items():
            mesh = bpy.data.meshes.new(f"{bname}_mesh")
            all_verts = []
            all_faces = []
            face_mats = []
            face_uvs = []
            vert_cols = []
            used_mats = list(mat_dict.keys())
            mat_idx_map = {k: i for i, k in enumerate(used_mats)}
            has_vcol = any(item[3] is not None for items in mat_dict.values() for item in items)

            for mk, items in mat_dict.items():
                mi = mat_idx_map[mk]
                for verts, faces, uvs, vcols in items:
                    v_off = len(all_verts)
                    all_verts.extend(verts)
                    if has_vcol:
                        if vcols is not None:
                            vert_cols.extend(vcols)
                        else:
                            vert_cols.extend([(1.0, 1.0, 1.0, 1.0)] * len(verts))
                    for fi, f in enumerate(faces):
                        all_faces.append(tuple(idx + v_off for idx in f))
                        face_mats.append(mi)
                        face_uvs.append(uvs[fi] if uvs else [(0.0, 0.0)] * len(f))

            mesh.from_pydata(all_verts, [], all_faces)
            mesh.update()
            for mk in used_mats:
                mesh.materials.append(self.mats[mk])

            uv_layer = mesh.uv_layers.new(name="UVMap")
            for pi, poly in enumerate(mesh.polygons):
                poly.material_index = face_mats[pi]
                uvs_f = face_uvs[pi]
                for li_off, li in enumerate(poly.loop_indices):
                    uv_layer.data[li].uv = uvs_f[li_off]

            if has_vcol:
                col_attr = mesh.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="CORNER")
                for poly in mesh.polygons:
                    for li in poly.loop_indices:
                        vi = mesh.loops[li].vertex_index
                        col_attr.data[li].color = vert_cols[vi]

            bm = bmesh.new()
            bm.from_mesh(mesh)
            ngons = [f for f in bm.faces if len(f.verts) > 4]
            if ngons:
                bmesh.ops.triangulate(bm, faces=ngons)
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()

            tris = sum(max(1, len(p.vertices) - 2) for p in mesh.polygons)
            total_tris += tris
            obj = bpy.data.objects.new(bname, mesh)
            if bname in vegetation_buckets:
                obj["campusVegetation"] = True
            self.col.objects.link(obj)
            stats[bname] = {"polys": len(mesh.polygons), "tris": tris, "vegetation": bname in vegetation_buckets}

        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

        glb_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(
            filepath=str(glb_path),
            export_format="GLB",
            export_apply=True,
            export_extras=True,
            export_cameras=False,
            export_lights=False,
        )
        return {"blend": str(blend_path), "glb": str(glb_path), "bytes": glb_path.stat().st_size, "tris": total_tris, "parts": stats}
