"""Rebuild 27 光华楼 to v9: widened outer 5F wings overlapping outermost inner 8F column + 1F dual pillars/passway/walls on inner high wings.

Rebuilds cleanly from refinement-v6/27-pbr-v6.blend:
  1a. Outer low 5F side buildings (West & East) widened inward to overlap the outermost
      column of the inner high 8F side buildings (|X| = 43.36 .. 62.81, width 19.45 m):
      - Same 5 white vertical columns -> 4 bays of 7x6 windows (2F-4F), horizontal white
        splitting row, and 4 bays of 7x2 windows (5F), plus widened 4 aligned 1F arches
        between 5 aligned ground piers.
      - Non-overlapping L-shaped stone core & roof parapet leaving West open square courtyard
        (|X| = 49.50..62.81) and East 2F roof garden hall intact.
  1b. Inner high 8F side buildings 1F (across exposed 3 bays |X| = 24.33 .. 43.36 on S & N):
      - Replaced all old inner 1F arc windows with 2 flanking solid stone walls
        (|X| = 24.33..31.35 & 36.35..43.36) framing a 5.0 m central through-passway
        (|X| = 31.35..36.35) + projecting 1F colonnade canopy supported by 2 sets of
        dual fluted pillars (|X| = 30.78 & 36.92) in front of the passway edges.
  1c. Main towers, central connector (5 sets of dual columns, 8x2 + 9 white bars + cheek windows)
      and West 2 floating curved passways preserved cleanly from v8.

Run:
  D:\\Games\\tools\\blender\\blender.exe -b --factory-startup --python-exit-code 1 --python scripts/refine_guanghua_v9.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy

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
from merge_refined_buildings import bucket_27, merge_building  # noqa: E402

GH_DIR = ROOT / "field-review" / "building-refinement" / "27-guanghua"
SRC_BLEND = GH_DIR / "refinement-v6" / "27-pbr-v6.blend"
OUT_DIR = GH_DIR / "refinement-v9"
OUT_BLEND = OUT_DIR / "27-pbr-v9.blend"
MERGED_BLEND = OUT_DIR / "27-pbr-v9-merged.blend"
MERGED_GLB = OUT_DIR / "export" / "27-pbr-v9-merged.glb"

BID = "27"
BNAME = "光华楼"

Z_PODIUM_CUT = 20.50
Z_TOWER_STRETCH = 1.26
# Connector stretches so top (36.82 -> 44.10m) sits ~2 regular tower floors below the louvered refuge floor (~49.0m)
Z_CONN_STRETCH = (44.10 - Z_PODIUM_CUT) / (36.82 - Z_PODIUM_CUT)


def make_flat_material(
    base_mat: bpy.types.Material,
    name: str,
    rgba: tuple[float, float, float, float],
    roughness: float,
    metallic: float = 0.0,
) -> bpy.types.Material:
    """Create an image-free Principled BSDF copy of `base_mat` with explicit color/roughness/metallic."""
    mat = bpy.data.materials.get(name) or base_mat.copy()
    mat.name = name
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for lk in list(mat.node_tree.links):
        if lk.to_node == bsdf and lk.to_socket.name in ("Base Color", "Roughness", "Metallic"):
            mat.node_tree.links.remove(lk)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


def make_transparent_glass_material(
    name: str,
    rgba: tuple[float, float, float, float] = (0.76, 0.88, 0.94, 1.0),
    alpha: float = 0.24,
    roughness: float = 0.08,
    metallic: float = 0.05,
) -> bpy.types.Material:
    """Create a double-sided alpha-blended clear glass balustrade material for Cycles & glTF."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Alpha"].default_value = alpha
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.use_backface_culling = False
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def stretch_tower_z(z: float) -> float:
    return z if z <= Z_PODIUM_CUT else Z_PODIUM_CUT + (z - Z_PODIUM_CUT) * Z_TOWER_STRETCH


def stretch_conn_z(z: float) -> float:
    return z if z <= Z_PODIUM_CUT else Z_PODIUM_CUT + (z - Z_PODIUM_CUT) * Z_CONN_STRETCH


def add_clean_parapet(
    prefix: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    thick: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Build 4 non-overlapping miter-free parapet bars around a flat roof slab."""
    make_box(f"{prefix} parapet S", x0, x1, y0, y0 + thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
    make_box(f"{prefix} parapet N", x0, x1, y1 - thick, y1, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
    make_box(f"{prefix} parapet W", x0, x0 + thick, y0 + thick, y1 - thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
    make_box(f"{prefix} parapet E", x1 - thick, x1, y0 + thick, y1 - thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))


def add_l_wing_parapet(
    prefix: str,
    side: int,
    wing_sn: str,
    x_outer: float,
    x_step: float,
    x_inner: float,
    y_outer: float,
    y_court: float,
    y_in_wall: float,
    z0: float,
    z1: float,
    thick: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    x_court_stop: float | None = None,
    include_step: bool = True,
) -> None:
    """Non-overlapping perimeter parapet around an L-shaped outer 5F wing avoiding inner 8F wall."""
    # Order X ranges cleanly regardless of side (-1 West, +1 East)
    xa, xb = min(x_outer, x_inner), max(x_outer, x_inner)
    x_stop = x_step if x_court_stop is None else x_court_stop
    xca, xcb = min(x_outer, x_stop), max(x_outer, x_stop)
    xo0, xo1 = (x_outer, x_outer + thick) if side < 0 else (x_outer - thick, x_outer)
    xi0, xi1 = (x_inner - thick, x_inner) if side < 0 else (x_inner, x_inner + thick)
    # 1. Long outer street edge (South or North) across full width
    if wing_sn == "S":
        make_box(f"{prefix} parapet street", xa, xb, y_outer, y_outer + thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        make_box(f"{prefix} parapet end", xo0, xo1, y_outer + thick, y_court, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        make_box(f"{prefix} parapet court", xca + (thick if side < 0 else 0.0), xcb - (0.0 if side < 0 else thick), y_court - thick, y_court, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        if include_step:
            make_box(f"{prefix} parapet step", (x_step - thick if side < 0 else x_step), (x_step if side < 0 else x_step + thick), y_in_wall, y_court - thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        make_box(f"{prefix} parapet inner", xi0, xi1, y_outer + thick, y_in_wall, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
    else:
        make_box(f"{prefix} parapet street", xa, xb, y_outer - thick, y_outer, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        make_box(f"{prefix} parapet end", xo0, xo1, y_court, y_outer - thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        make_box(f"{prefix} parapet court", xca + (thick if side < 0 else 0.0), xcb - (0.0 if side < 0 else thick), y_court, y_court + thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        if include_step:
            make_box(f"{prefix} parapet step", (x_step - thick if side < 0 else x_step), (x_step if side < 0 else x_step + thick), y_court + thick, y_in_wall, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))
        make_box(f"{prefix} parapet inner", xi0, xi1, y_in_wall, y_outer - thick, z0, z1, mat, col, BID, BNAME, (1.5, 1.5))


def add_curtain_bay_grid(
    prefix: str,
    face_dir: str,
    plane_coord: float,
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    n_cols: int,
    n_rows: int,
    floor_step: int,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    glass_depth: float = 0.05,
    mull_half: float = 0.030,
    border_frame: bool = False,
) -> None:
    """Build one clean curtain-wall bay on a cardinal face using continuous backing glass + crisp mullion grid."""
    sign = -1.0 if face_dir in ("south", "west") else 1.0
    is_sn = face_dir in ("south", "north")

    def oriented_box(name: str, ua: float, ub: float, za: float, zb: float, out_d0: float, out_d1: float, mat: bpy.types.Material) -> None:
        c0 = plane_coord + sign * min(out_d0, out_d1)
        c1 = plane_coord + sign * max(out_d0, out_d1)
        n0, n1 = min(c0, c1), max(c0, c1)
        if is_sn:
            make_box(name, ua, ub, n0, n1, za, zb, mat, col, BID, BNAME, (1.5, 1.5))
        else:
            make_box(name, n0, n1, ua, ub, za, zb, mat, col, BID, BNAME, (1.5, 1.5))

    n_strips = min(3, max(1, n_cols // 2))
    du_strip = (u1 - u0) / n_strips
    for si in range(n_strips):
        ua = u0 + si * du_strip
        ub = u1 if si == n_strips - 1 else u0 + (si + 1) * du_strip
        gmat = mats[f"glass{(si + (0 if sign < 0 else 1)) % 3}"]
        oriented_box(f"{prefix} {face_dir} glazing tone s{si}", ua, ub, z0, z1, 0.0, glass_depth, gmat)

    du = (u1 - u0) / n_cols
    start_c = 0 if border_frame else 1
    end_c = n_cols + 1 if border_frame else n_cols
    m_d0, m_d1 = glass_depth - 0.01, glass_depth + 0.045
    for ci in range(start_c, end_c):
        uc = u0 + ci * du
        hw = mull_half * (1.25 if border_frame and ci in (0, n_cols) else 1.0)
        oriented_box(f"{prefix} {face_dir} v{ci} curtain wall mullions", uc - hw, uc + hw, z0, z1, m_d0, m_d1, mats["mull_dark"])

    dz = (z1 - z0) / n_rows
    start_r = 0 if border_frame else 1
    end_r = n_rows + 1 if border_frame else n_rows
    for ri in range(start_r, end_r):
        zc = z0 + ri * dz
        is_floor = (floor_step > 0 and ri > 0 and ri < n_rows and ri % floor_step == 0)
        hh = max(0.045, mull_half * 1.35) if is_floor else (mull_half * 1.15 if border_frame and ri in (0, n_rows) else mull_half * 0.95)
        oriented_box(f"{prefix} {face_dir} h{ri} curtain wall mullions", u0, u1, zc - hh, zc + hh, m_d0, m_d1 + (0.012 if is_floor else 0.0), mats["mull_dark"])


def add_sn_arch_window(
    prefix: str,
    face_dir: str,
    plane_coord: float,
    cx: float,
    z_bot: float,
    z_spring: float,
    r_in: float,
    r_out: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """Build a classical 1F arched window (glass + mullions + stone jambs + semicircular archivolt) on a South/North face."""
    sign = -1.0 if face_dir == "south" else 1.0
    # 1F stone wall core behind arched window is recessed 0.11 m inside plane_coord
    yg0, yg1 = sorted((plane_coord - sign * 0.11, plane_coord + sign * 0.01))
    ym0, ym1 = sorted((plane_coord - sign * 0.02, plane_coord + sign * 0.04))
    ya0, ya1 = sorted((plane_coord - sign * 0.12, plane_coord + sign * 0.12))

    # Lower rectangular glass & mullions
    make_box(f"{prefix} rect glass", cx - r_in, cx + r_in, yg0, yg1, z_bot, z_spring, mats["glass0"], col, BID, BNAME, (1.2, 1.2))
    for mx in (cx - r_in * 0.35, cx + r_in * 0.35):
        make_box(f"{prefix} vmun curtain wall mullions", mx - 0.024, mx + 0.024, ym0, ym1, z_bot, z_spring, mats["mull_dark"], col, BID, BNAME, (0.5, 0.5))
    make_box(f"{prefix} hmun curtain wall mullions", cx - r_in, cx + r_in, ym0, ym1, z_spring - 0.03, z_spring + 0.03, mats["mull_dark"], col, BID, BNAME, (0.5, 0.5))

    # Semicircular archivolt + fanlight glass + stone jambs
    n_ar = 10
    va: list[tuple[float, float, float]] = []
    vf: list[tuple[float, float, float]] = [(cx, yg0, z_spring), (cx, yg1, z_spring)]
    for k in range(n_ar + 1):
        ang = math.radians(180.0 * k / n_ar)
        ca, sa = math.cos(ang), math.sin(ang)
        va.extend([
            (cx + r_in * ca, ya0, z_spring + r_in * sa),
            (cx + r_in * ca, ya1, z_spring + r_in * sa),
            (cx + r_out * ca, ya1, z_spring + r_out * sa),
            (cx + r_out * ca, ya0, z_spring + r_out * sa),
        ])
        vf.extend([(cx + r_in * ca, yg0, z_spring + r_in * sa), (cx + r_in * ca, yg1, z_spring + r_in * sa)])
    fa, ff = [], []
    for k in range(n_ar):
        b0, b1 = k * 4, (k + 1) * 4
        fa.extend([
            (b0 + 0, b1 + 0, b1 + 1, b0 + 1),
            (b0 + 1, b1 + 1, b1 + 2, b0 + 2),
            (b0 + 2, b1 + 2, b1 + 3, b0 + 3),
            (b0 + 3, b1 + 3, b1 + 0, b0 + 0),
        ])
        p0 = 2 + k * 2
        ff.extend([(0, p0, p0 + 2), (1, p0 + 3, p0 + 1), (p0, p0 + 1, p0 + 3, p0 + 2)])
    make_mesh_obj(f"{prefix} archivolt", va, fa, mats["pale"], col, BID, BNAME, (0.8, 0.8))
    make_mesh_obj(f"{prefix} fanlight glass", vf, ff, mats["glass0"], col, BID, BNAME, (0.8, 0.8))
    make_box(f"{prefix} jamb L", cx - r_out, cx - r_in, ya0, ya1, z_bot, z_spring, mats["pale"], col, BID, BNAME, (0.8, 0.8))
    make_box(f"{prefix} jamb R", cx + r_in, cx + r_out, ya0, ya1, z_bot, z_spring, mats["pale"], col, BID, BNAME, (0.8, 0.8))


def add_panelled_wing_elevation(
    prefix: str,
    face_dir: str,
    plane_coord: float,
    x_min: float,
    x_max: float,
    z_floor_band: float,
    layers: list[tuple[str, float, float, int, int, int]],
    split_bars: list[tuple[float, float, bpy.types.Material]],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    col_w: float,
    col_depth: float,
    is_outer: bool,
    overlapped_bay: int | None = None,
    overlap_z_clear: float = 13.55,
    skip_outer_end_col: int | None = None,
    cornice_x_range: tuple[float, float] | None = None,
) -> list[float]:
    """Build 5 white vertical columns -> 4 bays + grid layers + horizontal white splitting bars on South/North podium wings."""
    sign = -1.0 if face_dir == "south" else 1.0
    col_centers = [x_min + col_w * 0.5 + i * ((x_max - x_min - col_w) / 4.0) for i in range(5)]

    # Projecting stone cornice sill above 1F (trimmed on inner 8F wing to exposed span so zero poke inside 5F wing)
    cx0, cx1 = cornice_x_range if cornice_x_range else (x_min - 0.14, x_max + 0.14)
    y_band0 = plane_coord - 0.05 * sign
    y_band1 = plane_coord + sign * (col_depth + 0.06)
    make_box(f"{prefix} {face_dir} lower cornice", cx0, cx1, min(y_band0, y_band1), max(y_band0, y_band1), z_floor_band - 0.35, z_floor_band, mats["pale"], col, BID, BNAME, (1.5, 1.5))

    # Horizontal white splitting bars & top cornice
    for bi, (zb0, zb1, bmat) in enumerate(split_bars):
        yb0 = plane_coord - 0.05 * sign
        yb1 = plane_coord + sign * (col_depth + 0.06)
        # Keep lower horizontal split bar below roof-overlap zone cleanly trimmed if hidden behind 5F wing
        bx0, bx1 = (cx0, cx1) if (overlapped_bay is not None and zb1 < overlap_z_clear) else (x_min - 0.14, x_max + 0.14)
        make_box(f"{prefix} {face_dir} hbar {bi}", bx0, bx1, min(yb0, yb1), max(yb0, yb1), zb0, zb1, bmat, col, BID, BNAME, (1.5, 1.5))

    # 5 white vertical columns spanning up to top bar
    z_cols_top = split_bars[-1][0]
    y_c0 = plane_coord - 0.05 * sign
    y_c1 = plane_coord + sign * col_depth
    for ci, cx in enumerate(col_centers):
        z_col_start = overlap_z_clear if (skip_outer_end_col is not None and ci == skip_outer_end_col) else z_floor_band
        make_box(f"{prefix} {face_dir} white col {ci}", cx - col_w * 0.5, cx + col_w * 0.5, min(y_c0, y_c1), max(y_c0, y_c1), z_col_start, z_cols_top, mats["white_bar"], col, BID, BNAME, (1.5, 1.5))

    # Each layer's 4 window bays between the 5 columns
    glass_plane = plane_coord + sign * 0.02
    for lbl, zl0, zl1, n_cols, n_rows, floor_step in layers:
        for bay in range(4):
            ua = col_centers[bay] + col_w * 0.5
            ub = col_centers[bay + 1] - col_w * 0.5
            cur_z0 = zl0
            cur_rows = n_rows
            cur_fstep = floor_step
            if overlapped_bay is not None and bay == overlapped_bay and zl1 > overlap_z_clear and zl0 < overlap_z_clear:
                # Only build exposed glazing above the overlapping 5F roof (keeps zero hidden interior mesh)
                cur_z0 = overlap_z_clear
                cur_rows = 1
                cur_fstep = 0
            elif overlapped_bay is not None and bay == overlapped_bay and zl1 <= overlap_z_clear:
                continue
            add_curtain_bay_grid(
                f"{prefix} {lbl} bay{bay}",
                face_dir,
                glass_plane,
                ua,
                ub,
                cur_z0,
                zl1,
                n_cols,
                cur_rows,
                cur_fstep,
                mats,
                col,
                glass_depth=0.045,
                mull_half=0.030 if is_outer else 0.038,
            )
    return col_centers


def add_dual_column_set_row(
    prefix: str,
    axis: str,
    fixed_coord: float,
    centers: list[float],
    pair_half: float,
    z0: float,
    z1: float,
    r_bot: float,
    r_top: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    flutes: int = 8,
    plinth_h: float = 0.40,
    cap_h: float = 0.50,
    drop_plinth_cap: bool = True,
) -> None:
    """Place N sets of twin fluted round columns firmly seated at top & bottom across all LOD tiers."""
    for pi, c_pos in enumerate(centers):
        for sub, off in enumerate((-pair_half, pair_half)):
            u = c_pos + off
            cx, cy = (u, fixed_coord) if axis == "x" else (fixed_coord, u)
            name_base = f"{prefix} fluted pillar pair {pi}-{sub}".strip()
            p_rad = r_bot + 0.11
            p2_rad = r_bot + 0.05
            z_p_mid = z0 + 0.65 * plinth_h
            make_box(f"{name_base} plinth base", cx - p_rad, cx + p_rad, cy - p_rad, cy + p_rad, z0 - 0.02, z_p_mid, mats["pale"], col, BID, BNAME, (0.5, 0.5))
            make_box(f"{name_base} plinth torus", cx - p2_rad, cx + p2_rad, cy - p2_rad, cy + p2_rad, z_p_mid, z0 + plinth_h, mats["pale"], col, BID, BNAME, (0.5, 0.5))
            make_fluted_column(f"{name_base} shaft", cx, cy, z0 + plinth_h - 0.02, z1 - cap_h + 0.02, r_bot, r_top, mats["pale"], col, BID, BNAME, flutes=flutes, flute_depth=0.015, tile_uv=(1.0, 1.0))
            c1_rad = r_top + 0.06
            c2_rad = r_bot + 0.12
            z_c_mid = z1 - 0.45 * cap_h
            make_box(f"{name_base} capital neck", cx - c1_rad, cx + c1_rad, cy - c1_rad, cy + c1_rad, z1 - cap_h, z_c_mid, mats["pale"], col, BID, BNAME, (0.5, 0.5))
            make_box(f"{name_base} capital abacus", cx - c2_rad, cx + c2_rad, cy - c2_rad, cy + c2_rad, z_c_mid, z1 + 0.02, mats["pale"], col, BID, BNAME, (0.5, 0.5))


def add_pyramid_skylight(
    prefix: str,
    cx: float,
    cy: float,
    z_curb: float,
    size_x: float,
    size_y: float,
    curb_h: float,
    pyr_h: float,
    spire_h: float,
    mats: dict[str, bpy.types.Material],
    col_roof: bpy.types.Collection,
) -> None:
    """Build taller 2-tier roof attic: cubic base + recessed shadow + overhanging cornice + truncated glazed pyramid + cap + spire."""
    hx, hy = size_x * 0.5, size_y * 0.5
    z_eave = z_curb + curb_h
    z_bot_pyr = z_eave + 0.06
    z_apex = z_bot_pyr + pyr_h
    top_hx, top_hy = hx * 0.28, hy * 0.28

    # Lower cubic pedestal base, dark reveal band & overhanging cornice slab
    make_box(f"{prefix} curb base", cx - hx - 0.16, cx + hx + 0.16, cy - hy - 0.16, cy + hy + 0.16, z_curb, z_eave - 0.56, mats["pale"], col_roof, BID, BNAME, (1.5, 1.5))
    make_box(f"{prefix} curb reveal", cx - hx - 0.04, cx + hx + 0.04, cy - hy - 0.04, cy + hy + 0.04, z_eave - 0.56, z_eave - 0.22, mats["bronze"], col_roof, BID, BNAME, (1.2, 1.2))
    make_box(f"{prefix} curb cornice", cx - hx - 0.58, cx + hx + 0.58, cy - hy - 0.58, cy + hy + 0.58, z_eave - 0.22, z_bot_pyr, mats["pale"], col_roof, BID, BNAME, (1.5, 1.5))

    # Upper truncated glazed pyramid / frustum
    vp = [
        (cx - hx, cy - hy, z_bot_pyr), (cx + hx, cy - hy, z_bot_pyr),
        (cx + hx, cy + hy, z_bot_pyr), (cx - hx, cy + hy, z_bot_pyr),
        (cx - top_hx, cy - top_hy, z_apex), (cx + top_hx, cy - top_hy, z_apex),
        (cx + top_hx, cy + top_hy, z_apex), (cx - top_hx, cy + top_hy, z_apex),
    ]
    fp = [
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        (0, 3, 2, 1), (4, 5, 6, 7),
    ]
    make_mesh_obj(f"{prefix} - glazed hip roof", vp, fp, mats["glass0"], col_roof, BID, BNAME, (1.5, 1.5))

    bot_c = vp[:4]
    top_c = vp[4:]
    for i in range(4):
        inext = (i + 1) % 4
        make_beam(f"{prefix} - pyramid pane grid hip {i}", bot_c[i], top_c[i], 0.06, 0.06, mats["silver"], col_roof, BID, BNAME, (0.5, 0.5))
        mid_b = (0.5 * (bot_c[i][0] + bot_c[inext][0]), 0.5 * (bot_c[i][1] + bot_c[inext][1]), z_bot_pyr)
        mid_t = (0.5 * (top_c[i][0] + top_c[inext][0]), 0.5 * (top_c[i][1] + top_c[inext][1]), z_apex)
        make_beam(f"{prefix} - pyramid pane grid mid {i}", mid_b, mid_t, 0.045, 0.045, mats["silver"], col_roof, BID, BNAME, (0.5, 0.5))
        for r_idx, frac in enumerate((0.25, 0.52, 0.78)):
            p0 = tuple(bot_c[i][k] * (1.0 - frac) + top_c[i][k] * frac for k in range(3))
            p1 = tuple(bot_c[inext][k] * (1.0 - frac) + top_c[inext][k] * frac for k in range(3))
            make_beam(f"{prefix} - pyramid pane grid ring {i}-{r_idx}", p0, p1, 0.042, 0.042, mats["silver"], col_roof, BID, BNAME, (0.5, 0.5))

    # Flat dark roof cap collar & spire finial
    make_box(f"{prefix} top roof cap", cx - top_hx - 0.14, cx + top_hx + 0.14, cy - top_hy - 0.14, cy + top_hy + 0.14, z_apex, z_apex + 0.26, mats["roof"], col_roof, BID, BNAME, (0.8, 0.8))
    if spire_h > 0:
        make_box(f"{prefix} spire finial", cx - 0.055, cx + 0.055, cy - 0.055, cy + 0.055, z_apex + 0.26, z_apex + 0.26 + spire_h, mats["silver"], col_roof, BID, BNAME, (0.4, 0.4))


def build_tower_shaft_and_crown(
    t_name: str,
    t_cx: float,
    mats: dict[str, bpy.types.Material],
    col_twr: bpy.types.Collection,
    col_roof: bpy.types.Collection,
) -> None:
    """Build 1c for one tower: 25 floors (12+1 louver+12) of 8 sets x 2 windows framed by 9 slender white bars on S/N/W/E, 2 separated cheek windows on W/E, 5-pair fluted colonnades (crown S/N/W/E & lower S/N), corner shoulders, spire."""
    is_west = t_cx < 0.0
    x_w, x_e = t_cx - 8.785, t_cx + 8.785
    y_s, y_n = -14.71, 14.71
    n_floors = 25
    louver_floor = 12
    z_bot, z_top = 20.55, 79.80
    fh = (z_top - z_bot) / n_floors
    sn_u0, sn_u1 = t_cx - 6.30, t_cx + 6.30
    we_u0, we_u1 = -6.80, 6.80

    def build_shaft_window_zone(face_dir: str, plane: float, u0: float, u1: float, f_start: int) -> None:
        sign = -1.0 if face_dir in ("south", "west") else 1.0
        is_sn = face_dir in ("south", "north")
        n_sets = 8 if is_sn else 5
        z_f0 = z_bot + f_start * fh
        z_f1 = z_top

        def obox(name: str, ua: float, ub: float, za: float, zb: float, d0: float, d1: float, mat: bpy.types.Material) -> None:
            c0 = plane + sign * min(d0, d1)
            c1 = plane + sign * max(d0, d1)
            if is_sn:
                make_box(name, ua, ub, min(c0, c1), max(c0, c1), za, zb, mat, col_twr, BID, BNAME, (1.5, 1.5))
            else:
                make_box(name, min(c0, c1), max(c0, c1), ua, ub, za, zb, mat, col_twr, BID, BNAME, (1.5, 1.5))

        obox(f"{t_name} {face_dir} grid bot frame", u0 - 0.12, u1 + 0.12, z_f0 - 0.08, z_f0 + 0.22, -0.02, 0.14, mats["white_bar"])
        obox(f"{t_name} {face_dir} grid top frame", u0 - 0.12, u1 + 0.12, z_f1 - 0.22, z_f1 + 0.08, -0.02, 0.14, mats["white_bar"])

        du_set = (u1 - u0) / float(n_sets)
        n_strips = (n_sets + 1) // 2
        for si in range(n_strips):
            s_idx0 = si * 2
            s_idx1 = min(n_sets, (si + 1) * 2)
            gmat = mats[f"glass{si % 3}"]
            obox(f"{t_name} {face_dir} shaft glazing tone {si}", u0 + s_idx0 * du_set, u0 + s_idx1 * du_set, z_f0 + 0.08, z_f1 - 0.08, 0.0, 0.045, gmat)

        for k in range(n_sets):
            uc = u0 + (k + 0.5) * du_set
            obox(f"{t_name} {face_dir} center mull {k} curtain wall mullions", uc - 0.032, uc + 0.032, z_f0 + 0.08, z_f1 - 0.08, 0.04, 0.075, mats["mull_dark"])

        for f in range(f_start, n_floors):
            zf = z_bot + f * fh
            if f == louver_floor:
                obox(f"{t_name} {face_dir} refuge louver backing stone window piers", u0, u1, zf, zf + fh, 0.04, 0.085, mats["louver"])
                for li in range(n_sets * 2):
                    ul = u0 + (li + 0.5) * (du_set * 0.5)
                    obox(f"{t_name} {face_dir} refuge louver rib {li} curtain wall mullions", ul - 0.024, ul + 0.024, zf + 0.10, zf + fh - 0.10, 0.075, 0.105, mats["mull_dark"])
            else:
                obox(f"{t_name} {face_dir} f{f} spandrel stone window piers", u0, u1, zf, zf + 0.48, 0.04, 0.075, mats["spandrel"])
                obox(f"{t_name} {face_dir} f{f} transom curtain wall mullions", u0, u1, zf + 0.48, zf + 0.54, 0.04, 0.070, mats["mull_dark"])
                obox(f"{t_name} {face_dir} f{f} upper transom curtain wall mullions", u0, u1, zf + fh - 0.48, zf + fh - 0.42, 0.04, 0.070, mats["mull_dark"])

        for bi in range(n_sets + 1):
            ub = u0 + bi * du_set
            hw = 0.125 if bi in (0, n_sets) else 0.092
            obox(f"{t_name} {face_dir} white bar {bi}", ub - hw, ub + hw, z_f0, z_f1, -0.02, 0.14, mats["white_bar"])

    build_shaft_window_zone("south", y_s, sn_u0, sn_u1, 0)
    build_shaft_window_zone("north", y_n, sn_u0, sn_u1, 0)

    cheek_ys = (-10.60, -9.15, 9.15, 10.60)
    for face_dir, plane in (("west", x_w), ("east", x_e)):
        is_inner_abut_conn = (is_west and face_dir == "east") or ((not is_west) and face_dir == "west")
        f_start = 10 if is_inner_abut_conn else 0
        build_shaft_window_zone(face_dir, plane, we_u0, we_u1, f_start)

        sign = -1.0 if face_dir == "west" else 1.0
        g0, g1 = sorted((plane, plane + sign * 0.045))
        f0, f1 = sorted((plane, plane + sign * 0.075))
        for ci, cy in enumerate(cheek_ys):
            for f in range(f_start, n_floors):
                zf = z_bot + f * fh
                wz0, wz1 = zf + 0.72, zf + fh - 0.18
                make_box(f"{t_name} {face_dir} cheek win f{f} c{ci} glazing tone", g0, g1, cy - 0.28, cy + 0.28, wz0, wz1, mats["glass0"], col_twr, BID, BNAME, (0.8, 0.8))
                make_box(f"{t_name} {face_dir} cheek sill f{f} c{ci} curtain wall mullions", f0, f1, cy - 0.32, cy + 0.32, wz0 - 0.07, wz0 + 0.03, mats["bronze"], col_twr, BID, BNAME, (0.5, 0.5))

    for face_dir, y_wall, y_col in (("south", -14.71, -15.18), ("north", 14.71, 15.18)):
        sign = -1.0 if face_dir == "south" else 1.0
        yg0, yg1 = sorted((y_wall, y_wall + sign * 0.045))
        ym0, ym1 = sorted((y_wall, y_wall + sign * 0.09))
        # Continuous stone sill beam atop 10.85m porch roof (plus North lower masonry backing below 10.85m)
        ys_0, ys_1 = sorted((y_wall - 0.05 * sign, y_wall + 0.94 * sign))
        make_box(f"{t_name} lower {face_dir} sill", t_cx - 7.10, t_cx + 7.10, ys_0, ys_1, 10.85, 11.15, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        make_box(f"{t_name} lower {face_dir} glazing tone", sn_u0, sn_u1, yg0, yg1, 11.15, 19.90, mats["glass1"], col_twr, BID, BNAME, (1.5, 1.5))
        for si in range(9):
            ux = sn_u0 + si * ((sn_u1 - sn_u0) / 8.0)
            make_box(f"{t_name} lower {face_dir} bar {si} curtain wall mullions", ux - 0.06, ux + 0.06, ym0, ym1, 11.15, 19.90, mats["mull_dark"], col_twr, BID, BNAME, (0.8, 0.8))
        for ri in range(1, 4):
            zr = 11.15 + ri * ((19.90 - 11.15) / 4.0)
            make_box(f"{t_name} lower {face_dir} bar h{ri} curtain wall mullions", sn_u0, sn_u1, ym0, ym1, zr - 0.11, zr + 0.11, mats["pale"], col_twr, BID, BNAME, (0.8, 0.8))
        pair_xs = [t_cx + off for off in (-5.68, -2.84, 0.0, 2.84, 5.68)]
        add_dual_column_set_row(f"{t_name} lower {face_dir}", "x", y_col, pair_xs, 0.34, 11.15, 19.90, 0.24, 0.21, mats, col_twr, flutes=8, plinth_h=0.42, cap_h=0.48, drop_plinth_cap=False)
        ya0, ya1 = sorted((y_wall - 0.05 * sign, y_col + 0.44 * sign))
        ye0, ye1 = sorted((y_wall - 0.05 * sign, y_col + 0.58 * sign))
        make_box(f"{t_name} lower {face_dir} architrave", t_cx - 7.05, t_cx + 7.05, ya0, ya1, 19.90, 20.22, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        make_box(f"{t_name} lower {face_dir} entablature", t_cx - 7.22, t_cx + 7.22, ye0, ye1, 20.22, 20.58, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))

    z_cb, z_ct = 79.80, 90.20
    for sx in (-1, 1):
        for sy in (-1, 1):
            xb_out, xb_in = t_cx + sx * 8.785, t_cx + sx * 6.25
            yb_out, yb_in = sy * 14.71, sy * 6.75
            xt_out, xt_in = t_cx + sx * 7.80, t_cx + sx * 6.25
            yt_out, yt_in = sy * 13.68, sy * 6.75
            xa0, xb0 = min(xb_out, xb_in), max(xb_out, xb_in)
            ya0, yb0 = min(yb_out, yb_in), max(yb_out, yb_in)
            xa1, xb1 = min(xt_out, xt_in), max(xt_out, xt_in)
            ya1, yb1 = min(yt_out, yt_in), max(yt_out, yt_in)
            vs = [
                (xa0, ya0, z_cb), (xb0, ya0, z_cb), (xb0, yb0, z_cb), (xa0, yb0, z_cb),
                (xa1, ya1, z_ct), (xb1, ya1, z_ct), (xb1, yb1, z_ct), (xa1, yb1, z_ct),
            ]
            fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            make_mesh_obj(f"{t_name} crown corner shoulder {sx}_{sy}", vs, fs, mats["stone"], col_twr, BID, BNAME, (3.0, 3.0))

    for face_dir, sy in (("south", -1.0), ("north", 1.0)):
        y_gl = sy * 13.70
        y_col = sy * 14.28
        add_curtain_bay_grid(f"{t_name} crown {face_dir}", face_dir, y_gl, sn_u0, sn_u1, 80.18, 89.85, 8, 3, 1, mats, col_twr, glass_depth=0.05, mull_half=0.028)
        pair_xs = [t_cx + off for off in (-5.70, -2.85, 0.0, 2.85, 5.70)]
        add_dual_column_set_row(f"{t_name} crown {face_dir}", "x", y_col, pair_xs, 0.34, 80.18, 89.85, 0.26, 0.23, mats, col_twr, flutes=8, plinth_h=0.48, cap_h=0.56, drop_plinth_cap=False)
        ys0, ys1 = sorted((sy * 13.55, sy * 14.80))
        yh0, yh1 = sorted((sy * 13.55, sy * 14.74))
        yhc0, yhc1 = sorted((sy * 13.55, sy * 14.90))
        make_box(f"{t_name} crown {face_dir} sill", t_cx - 6.72, t_cx + 6.72, ys0, ys1, 79.65, 80.18, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        make_box(f"{t_name} crown {face_dir} hood architrave", t_cx - 6.70, t_cx + 6.70, yh0, yh1, 89.85, 90.22, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        make_box(f"{t_name} crown {face_dir} hood cornice", t_cx - 6.84, t_cx + 6.84, yhc0, yhc1, 90.22, 90.62, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        for sx in (-1, 1):
            xc0, xc1 = sorted((t_cx + sx * 6.18, t_cx + sx * 6.52))
            make_box(f"{t_name} crown {face_dir} cheek pier {sx}", xc0, xc1, *sorted((sy * 13.20, sy * 14.52)), 80.18, 89.85, mats["stone"], col_twr, BID, BNAME, (2.0, 2.0))

    for face_dir, sx in (("west", -1.0), ("east", 1.0)):
        x_gl = t_cx + sx * 7.72
        x_col = t_cx + sx * 8.32
        add_curtain_bay_grid(f"{t_name} crown {face_dir}", face_dir, x_gl, we_u0, we_u1, 80.18, 89.85, 8, 3, 1, mats, col_twr, glass_depth=0.05, mull_half=0.028)
        pair_ys = [-6.16, -3.08, 0.0, 3.08, 6.16]
        add_dual_column_set_row(f"{t_name} crown {face_dir}", "y", x_col, pair_ys, 0.36, 80.18, 89.85, 0.26, 0.23, mats, col_twr, flutes=8, plinth_h=0.48, cap_h=0.56, drop_plinth_cap=False)
        xs0, xs1 = sorted((t_cx + sx * 7.55, t_cx + sx * 8.85))
        xh0, xh1 = sorted((t_cx + sx * 7.55, t_cx + sx * 8.80))
        xhc0, xhc1 = sorted((t_cx + sx * 7.55, t_cx + sx * 8.96))
        make_box(f"{t_name} crown {face_dir} sill", xs0, xs1, -7.15, 7.15, 79.65, 80.18, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        make_box(f"{t_name} crown {face_dir} hood architrave", xh0, xh1, -7.14, 7.14, 89.85, 90.22, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        make_box(f"{t_name} crown {face_dir} hood cornice", xhc0, xhc1, -7.28, 7.28, 90.22, 90.62, mats["pale"], col_twr, BID, BNAME, (1.5, 1.5))
        for sy in (-1, 1):
            yc0, yc1 = sorted((sy * 6.68, sy * 7.02))
            make_box(f"{t_name} crown {face_dir} cheek pier {sy}", *sorted((t_cx + sx * 7.20, t_cx + sx * 8.55)), yc0, yc1, 80.18, 89.85, mats["stone"], col_twr, BID, BNAME, (2.0, 2.0))

    make_box(f"{t_name} central spire base", t_cx - 0.55, t_cx + 0.55, -0.55, 0.55, 93.10, 93.75, mats["pale"], col_roof, BID, BNAME, (0.8, 0.8))
    make_box(f"{t_name} central spire mast rooftop antenna", t_cx - 0.08, t_cx + 0.08, -0.08, 0.08, 93.75, 99.60, mats["silver"], col_roof, BID, BNAME, (0.5, 0.5))


def build_central_connector(mats: dict[str, bpy.types.Material], col_conn: bpy.types.Collection) -> None:
    """Build Central Connector curtain wall (Z=10.85..36.85) and 15F 5-pair dual fluted colonnades (Z=37.15..43.70) on South & North."""
    pier_xs = [-5.70, -2.85, 0.0, 2.85, 5.70]
    for face_dir, y_face, sign in (("south", -12.20, -1.0), ("north", 8.40, 1.0)):
        for pi in (1, 2, 3):
            px = pier_xs[pi]
            y0, y1 = sorted((y_face - 0.04 * sign, y_face + 0.24 * sign))
            make_box(f"Connector {face_dir} pier {pi}", px - 0.22, px + 0.22, y0, y1, 10.85, 36.85, mats["pale"], col_conn, BID, BNAME, (1.5, 1.5))
        for bay in range(4):
            ua = pier_xs[bay] + (0.22 if bay > 0 else 0.0)
            ub = pier_xs[bay + 1] - (0.22 if bay < 3 else 0.0)
            add_curtain_bay_grid(
                f"Connector {face_dir} main bay{bay}",
                face_dir,
                y_face + sign * 0.02,
                ua,
                ub,
                10.85,
                36.70,
                3,
                10,
                1,
                mats,
                col_conn,
                glass_depth=0.045,
                mull_half=0.028,
            )
        yb0, yb1 = sorted((y_face - 0.05 * sign, y_face + 0.72 * sign))
        make_box(f"Connector {face_dir} 15F sill", -6.82, 6.82, yb0, yb1, 36.70, 37.15, mats["pale"], col_conn, BID, BNAME, (1.5, 1.5))
        make_box(f"Connector {face_dir} roof cornice", -6.92, 6.92, yb0, yb1, 43.70, 44.25, mats["pale"], col_conn, BID, BNAME, (1.5, 1.5))

        add_curtain_bay_grid(f"Connector {face_dir} 15F", face_dir, y_face + sign * 0.02, -5.80, 5.80, 37.15, 43.70, 10, 2, 1, mats, col_conn, glass_depth=0.045, mull_half=0.026)
        pair_xs = [-5.30, -2.65, 0.0, 2.65, 5.30]
        add_dual_column_set_row(f"Connector {face_dir} 15F", "x", y_face + sign * 0.40, pair_xs, 0.30, 37.15, 43.70, 0.20, 0.18, mats, col_conn, flutes=8, plinth_h=0.35, cap_h=0.45, drop_plinth_cap=False)


def build_podium_side_details(side: int, mats: dict[str, bpy.types.Material], col_pod: bpy.types.Collection, col_ent: bpy.types.Collection, col_roof: bpy.types.Collection) -> None:
    """Build v9 1a (widened outer 5F wings overlapping outermost inner 8F column) and 1b (1F 2-set dual pillars + passway + 2 walls on inner high wings)."""
    lbl = "East" if side > 0 else "West"
    if side < 0:
        in_x0, in_x1 = -49.50, -24.33
        in_ys, in_yn = -10.96, 7.77
        # Outer 5F wing widened inward to -43.36 so it completely overlaps bay 0 (-48.88..-43.36) while abutting col 1 (-43.36..-42.74) cleanly!
        out_x0, out_x1 = -62.81, -43.36
        x_step = -49.50
        x_outer_edge, x_inner_edge = -62.81, -43.36
        x_tuck = -43.36  # outer edge of inner exposed span [-43.36 .. -24.33]
        out_ys_wing = (-19.72, -8.68)
        out_yn_wing = (4.44, 15.48)
    else:
        in_x0, in_x1 = 24.33, 49.50
        in_ys, in_yn = -10.68, 8.03
        # Outer 5F wing widened inward to +43.36 so it completely overlaps bay 3 (+43.36..+48.88) while abutting col 3 (+42.74..+43.36) cleanly!
        out_x0, out_x1 = 43.36, 62.81
        x_step = 49.50
        x_outer_edge, x_inner_edge = 62.81, 43.36
        x_tuck = 43.36
        out_ys_wing = (-19.51, -8.47)
        out_yn_wing = (4.47, 15.51)

    # --- 1. Inner High Side Building (8F): Windows (1b) & Clean Parapet ---
    add_clean_parapet(f"{lbl} inner", in_x0, in_x1, in_ys, in_yn, 20.58, 21.22, 0.24, mats["pale"], col_roof)

    mid_layers = [
        ("lower 7F", 5.45, 14.95, 7, 14, 2),
        ("upper L1", 15.45, 17.45, 7, 2, 0),
        ("upper L2", 17.95, 19.95, 7, 2, 0),
    ]
    mid_bars = [
        (14.95, 15.45, mats["white_bar"]),
        (17.45, 17.95, mats["white_bar"]),
        (19.95, 20.55, mats["pale"]),
    ]
    exposed_mid_x = (-43.36, -24.20) if side < 0 else (24.20, 43.36)
    overlapped_bay_idx = 0 if side < 0 else 3
    skip_outer_col_idx = 0 if side < 0 else 4
    mid_col_centers: list[float] = []
    for face_dir, y_plane in (("south", in_ys), ("north", in_yn)):
        mid_col_centers = add_panelled_wing_elevation(
            f"{lbl} middle", face_dir, y_plane, in_x0, in_x1, 5.45,
            mid_layers, mid_bars, mats, col_pod, col_w=0.62, col_depth=0.26, is_outer=False,
            overlapped_bay=overlapped_bay_idx, overlap_z_clear=14.55,
            skip_outer_end_col=skip_outer_col_idx, cornice_x_range=exposed_mid_x,
        )

    # --- 1b. Inner High Side Building 1F: 2 flanking walls + 5.0m tall passway (0..4.95m) + 2 sets of dual pillars + colonnade canopy ---
    px_in, px_out = (side * 31.35, side * 36.35)
    pass_x0, pass_x1 = min(px_in, px_out), max(px_in, px_out)
    tw_x0, tw_x1 = sorted((side * 24.33, px_in))
    ow_x0, ow_x1 = sorted((px_out, side * 49.50))

    # Solid 1F tower-side wall & outer-side wall (ZERO arc windows!)
    make_box(f"{lbl} inner 1F tower wall", tw_x0, tw_x1, in_ys, in_yn, 0.0, 5.10, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} inner 1F outer wall", ow_x0, ow_x1, in_ys, in_yn, 0.0, 5.10, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} inner 1F passway soffit", pass_x0, pass_x1, in_ys, in_yn, 4.95, 5.10, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))

    # Ground base plinths, passway jambs, 2 sets of dual pillars & projecting 1F colonnade canopy (S & N)
    col_x_inner = side * 30.78
    col_x_outer = side * 36.92
    for face_dir, y_wall, sign in (("south", in_ys, -1.0), ("north", in_yn, 1.0)):
        y_p0, y_p1 = sorted((y_wall - 0.02 * sign, y_wall + sign * 0.12))
        y_can0, y_can1 = sorted((y_wall - 0.02 * sign, y_wall + sign * 2.35))
        can_x0, can_x1 = sorted((side * 24.33, x_inner_edge))

        # Plinth base on both flanking solid walls
        op0, op1 = sorted((px_out, x_inner_edge))
        make_box(f"{lbl} inner 1F {face_dir} tower plinth", tw_x0, tw_x1, y_p0, y_p1, 0.0, 0.48, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))
        make_box(f"{lbl} inner 1F {face_dir} outer plinth", op0, op1, y_p0, y_p1, 0.0, 0.48, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))

        # Clean passway doorway jamb trim (symmetrically clean flanking stone walls)
        make_box(f"{lbl} inner 1F {face_dir} jamb inner", *sorted((px_in - 0.14 * side, px_in + 0.06 * side)), *sorted((y_wall - 0.02 * sign, y_wall + sign * 0.14)), 0.0, 4.95, mats["pale"], col_pod, BID, BNAME, (1.0, 1.0))
        make_box(f"{lbl} inner 1F {face_dir} jamb outer", min(px_out - 0.12, px_out + 0.12), max(px_out - 0.12, px_out + 0.12), *sorted((y_wall - 0.02 * sign, y_wall + sign * 0.14)), 0.0, 4.95, mats["pale"], col_pod, BID, BNAME, (1.0, 1.0))

        # Paved colonnade & passway stone deck
        y_wk0, y_wk1 = sorted((y_wall, y_wall + sign * 2.35))
        make_box(f"{lbl} inner 1F {face_dir} portico deck", can_x0, can_x1, y_wk0, y_wk1, 0.0, 0.12, mats["pale"], col_pod, BID, BNAME, (2.0, 2.0))

        # Projecting 1F colonnade canopy beam & top cornice
        make_box(f"{lbl} inner 1F {face_dir} canopy", can_x0, can_x1, y_can0, y_can1, 4.95, 5.45, mats["pale"], col_pod, BID, BNAME, (1.8, 1.8))
        y_lip0, y_lip1 = sorted((y_wall + sign * 2.35, y_wall + sign * 2.48))
        make_box(f"{lbl} inner 1F {face_dir} canopy lip", can_x0, can_x1, min(y_can0, y_lip0), max(y_can1, y_lip1), 5.25, 5.48, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))

        # 2 sets of dual fluted round pillars framing the central passway!
        add_dual_column_set_row(
            f"{lbl} inner 1F {face_dir}", "x", y_wall + sign * 1.92,
            sorted([col_x_inner, col_x_outer]), pair_half=0.42,
            z0=0.12, z1=4.95, r_bot=0.26, r_top=0.23,
            mats=mats, col=col_pod, flutes=8, plinth_h=0.45, cap_h=0.48, drop_plinth_cap=False,
        )

    # Full-depth through passway floor
    make_box(f"{lbl} inner 1F passway through floor", pass_x0, pass_x1, in_ys, in_yn, 0.0, 0.12, mats["pale"], col_pod, BID, BNAME, (2.0, 2.0))

    # --- 2. Widened Outer Low 5F Side Buildings (|X| = 43.36 .. 62.81) ---
    # L-shaped structural stone cores overlapping |X| = 43.36..49.50 up to in_ys / in_yn, and |X| = 49.50..62.81 flanking courtyard/garden!
    xa_court, xb_court = sorted((x_outer_edge, x_step))
    xa_over, xb_over = sorted((x_step, x_inner_edge))
    if side < 0:
        xa_c1, xb_c1 = xa_court + 0.11, xb_court
        xa_o1, xb_o1 = xa_over, xb_over - 0.11
    else:
        xa_c1, xb_c1 = xa_court, xb_court - 0.11
        xa_o1, xb_o1 = xa_over + 0.11, xb_over

    # Outer courtyard-flanking half (|X| = 49.50 .. 62.81)
    make_box(f"{lbl} outer S court 1F core", xa_c1, xb_c1, out_ys_wing[0] + 0.11, out_ys_wing[1], 0.0, 5.10, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} outer N court 1F core", xa_c1, xb_c1, out_yn_wing[0], out_yn_wing[1] - 0.11, 0.0, 5.10, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} outer S court 2-5F core", xa_court, xb_court, out_ys_wing[0], out_ys_wing[1], 5.10, 14.42, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} outer N court 2-5F core", xa_court, xb_court, out_yn_wing[0], out_yn_wing[1], 5.10, 14.42, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))

    # Inner overlap half (|X| = 43.36 .. 49.50): cleanly abuts in_ys / in_yn without entering inner 8F stone body!
    make_box(f"{lbl} outer S over 1F core", xa_o1, xb_o1, out_ys_wing[0] + 0.11, in_ys, 0.0, 5.10, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} outer N over 1F core", xa_o1, xb_o1, in_yn, out_yn_wing[1] - 0.11, 0.0, 5.10, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} outer S over 2-5F core", xa_over, xb_over, out_ys_wing[0], in_ys, 5.10, 14.42, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
    make_box(f"{lbl} outer N over 2-5F core", xa_over, xb_over, in_yn, out_yn_wing[1], 5.10, 14.42, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))

    # Disjoint L-shaped roof slabs & perimeter parapets on outer 5F wings
    make_box(f"{lbl} outer S roof court", xa_court, xb_court, out_ys_wing[0], out_ys_wing[1], 14.30, 14.50, mats["roof"], col_roof, BID, BNAME, (2.5, 2.5))
    make_box(f"{lbl} outer S roof over", xa_over, xb_over, out_ys_wing[0], in_ys, 14.30, 14.50, mats["roof"], col_roof, BID, BNAME, (2.5, 2.5))
    make_box(f"{lbl} outer N roof court", xa_court, xb_court, out_yn_wing[0], out_yn_wing[1], 14.30, 14.50, mats["roof"], col_roof, BID, BNAME, (2.5, 2.5))
    make_box(f"{lbl} outer N roof over", xa_over, xb_over, in_yn, out_yn_wing[1], 14.30, 14.50, mats["roof"], col_roof, BID, BNAME, (2.5, 2.5))
    add_l_wing_parapet(
        f"{lbl} outer S 5F", side, "S", x_outer_edge, x_step, x_inner_edge,
        out_ys_wing[0], out_ys_wing[1], in_ys, 14.36, 15.05, 0.22, mats["pale"], col_roof,
        x_court_stop=-55.50 if side < 0 else None, include_step=False if side < 0 else True,
    )
    add_l_wing_parapet(
        f"{lbl} outer N 5F", side, "N", x_outer_edge, x_step, x_inner_edge,
        out_yn_wing[1], out_yn_wing[0], in_yn, 14.36, 15.05, 0.22, mats["pale"], col_roof,
        x_court_stop=-55.50 if side < 0 else None, include_step=False if side < 0 else True,
    )

    # Outer 5F wing 2-4F (7x6) & 5F (7x2) + 5 white vertical columns + aligned 5 ground piers + 4 tall 1F arches!
    outer_layers = [
        ("2F-4F", 5.45, 11.45, 7, 6, 2),
        ("5F", 12.05, 13.85, 7, 2, 0),
    ]
    outer_bars = [
        (11.45, 12.05, mats["white_bar"]),
        (13.85, 14.42, mats["pale"]),
    ]
    out_s_cols = add_panelled_wing_elevation(f"{lbl} outer S", "south", out_ys_wing[0], out_x0, out_x1, 5.45, outer_layers, outer_bars, mats, col_pod, col_w=0.48, col_depth=0.22, is_outer=True)
    out_n_cols = add_panelled_wing_elevation(f"{lbl} outer N", "north", out_yn_wing[1], out_x0, out_x1, 5.45, outer_layers, outer_bars, mats, col_pod, col_w=0.48, col_depth=0.22, is_outer=True)

    for wlbl, face_dir, wy, cols_x, sign in (
        ("S", "south", out_ys_wing[0], out_s_cols, -1.0),
        ("N", "north", out_yn_wing[1], out_n_cols, 1.0),
    ):
        yp0, yp1 = sorted((wy - 0.06 * sign, wy + 0.16 * sign))
        make_box(f"{lbl} outer {wlbl} 1F base plinth", out_x0 - 0.10, out_x1 + 0.10, yp0, yp1, 0.0, 0.48, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))
        for pi, px in enumerate(cols_x):
            make_box(f"{lbl} outer {wlbl} 1F pier {pi}", px - 0.24, px + 0.24, *sorted((wy - 0.06 * sign, wy + 0.14 * sign)), 0.48, 5.05, mats["pale"], col_pod, BID, BNAME, (1.0, 1.0))
            make_box(f"{lbl} outer {wlbl} 1F pier cap {pi}", px - 0.30, px + 0.30, *sorted((wy - 0.06 * sign, wy + 0.20 * sign)), 4.70, 5.05, mats["pale"], col_pod, BID, BNAME, (0.8, 0.8))
        for bay in range(4):
            cx_b = 0.5 * (cols_x[bay] + cols_x[bay + 1])
            add_sn_arch_window(f"{lbl} outer {wlbl} 1F arch {bay}", face_dir, wy, cx_b, 0.48, 2.85, 1.32, 1.64, mats, col_pod)

    # Outer end faces (X = ±62.81) & Inner overlap cheek (X = ±43.36) cornices + centered window columns & tall centered end 1F arches
    end_dir = "west" if side < 0 else "east"
    x_end = out_x0 if side < 0 else out_x1
    x_in_cheek = x_inner_edge
    in_dir = "east" if side < 0 else "west"

    for wlbl, (wy0, wy1), y_in_stop in (("S", out_ys_wing, in_ys), ("N", out_yn_wing, in_yn)):
        xe0, xe1 = sorted((x_end - 0.04 * side, x_end + 0.16 * side))
        xi0, xi1 = sorted((x_in_cheek + 0.04 * side, x_in_cheek - 0.15 * side))
        cy0, cy1 = (wy0 - 0.08, y_in_stop - 0.28) if wlbl == "S" else (y_in_stop + 0.28, wy1 + 0.08)
        if side < 0:
            end_cornices = (
                (5.05, 5.446, mats["pale"], 0.18),
                (11.45, 11.75, mats["pale"], 0.18),
                (11.75, 12.15, mats["pale"], 0.28),
                (13.85, 14.12, mats["pale"], 0.14),
                (14.12, 14.44, mats["pale"], 0.28),
            )
            for cz0, cz1, cmat, c_out in end_cornices:
                xec0, xec1 = sorted((x_end - 0.04 * side, x_end + c_out * side))
                make_box(f"{lbl} outer {wlbl} end cornice {cz0:.2f}", xec0, xec1, wy0 - 0.12, wy1 + 0.12, cz0, cz1, cmat, col_pod, BID, BNAME, (1.5, 1.5))
            for cz0, cz1, cmat in ((5.05, 5.45, mats["pale"]), (11.45, 12.05, mats["white_bar"]), (13.85, 14.42, mats["pale"])):
                make_box(f"{lbl} outer {wlbl} inner cheek cornice {cz0:.1f}", xi0, xi1, cy0, cy1, cz0, cz1, cmat, col_pod, BID, BNAME, (1.5, 1.5))
        else:
            for cz0, cz1, cmat in ((5.05, 5.45, mats["pale"]), (11.45, 12.05, mats["white_bar"]), (13.85, 14.42, mats["pale"])):
                make_box(f"{lbl} outer {wlbl} end cornice {cz0:.1f}", xe0, xe1, wy0 - 0.10, wy1 + 0.10, cz0, cz1, cmat, col_pod, BID, BNAME, (1.5, 1.5))
                make_box(f"{lbl} outer {wlbl} inner cheek cornice {cz0:.1f}", xi0, xi1, cy0, cy1, cz0, cz1, cmat, col_pod, BID, BNAME, (1.5, 1.5))

        # Narrow 1.2m junction glass strip on inner cheek tucked next to inner 8F wall
        slit_c0, slit_c1 = (y_in_stop - 1.75, y_in_stop - 0.55) if wlbl == "S" else (y_in_stop + 0.55, y_in_stop + 1.75)
        add_curtain_bay_grid(f"{lbl} outer {wlbl} cheek slit 2-4F", in_dir, x_in_cheek - side * 0.02, slit_c0, slit_c1, 5.45, 11.45, 1, 6, 2, mats, col_pod, glass_depth=0.04, mull_half=0.026, border_frame=True)
        add_curtain_bay_grid(f"{lbl} outer {wlbl} cheek slit 5F", in_dir, x_in_cheek - side * 0.02, slit_c0, slit_c1, 12.05, 13.85, 1, 2, 0, mats, col_pod, glass_depth=0.04, mull_half=0.026, border_frame=True)

        # Dead-centered window columns & 1F arched window on outer end face!
        wcy = 0.5 * (wy0 + wy1)
        wy_win0, wy_win1 = wcy - 1.70, wcy + 1.70
        z5_end0 = 12.15 if side < 0 else 12.05
        add_curtain_bay_grid(f"{lbl} outer {wlbl} end ribbon 2-4F", end_dir, x_end + side * 0.02, wy_win0, wy_win1, 5.45, 11.45, 2, 6, 2, mats, col_pod, glass_depth=0.05, mull_half=0.026, border_frame=True)
        add_curtain_bay_grid(f"{lbl} outer {wlbl} end ribbon 5F", end_dir, x_end + side * 0.02, wy_win0, wy_win1, z5_end0, 13.85, 2, 2, 0, mats, col_pod, glass_depth=0.05, mull_half=0.026, border_frame=True)

        # Tall centered 1F arched end window directly beneath centered vertical glass column
        x1f = side * 62.70
        gx0, gx1 = sorted((x1f - side * 0.02, x1f + side * 0.08))
        ax0, ax1 = sorted((x1f - side * 0.08, x1f + side * 0.18))
        r_in, r_out, n_ar = 1.32, 1.62, 10
        z_spring_end = 2.85
        make_box(f"{lbl} {wlbl} end arch glass", gx0, gx1, wcy - r_in, wcy + r_in, 0.48, z_spring_end + 0.02, mats["glass0"], col_pod, BID, BNAME, (1.0, 1.0))
        va, vf_pts = [], [(gx0, wcy, z_spring_end), (gx1, wcy, z_spring_end)]
        for k in range(n_ar + 1):
            ang = math.radians(180.0 * k / n_ar)
            ca, sa = math.cos(ang), math.sin(ang)
            va.extend([(ax0, wcy + r_in * ca, z_spring_end + r_in * sa), (ax1, wcy + r_in * ca, z_spring_end + r_in * sa), (ax1, wcy + r_out * ca, z_spring_end + r_out * sa), (ax0, wcy + r_out * ca, z_spring_end + r_out * sa)])
            vf_pts.extend([(gx0, wcy + r_in * ca, z_spring_end + r_in * sa), (gx1, wcy + r_in * ca, z_spring_end + r_in * sa)])
        fa, ff = [], []
        for k in range(n_ar):
            b0, b1 = k * 4, (k + 1) * 4
            fa.extend([(b0 + 0, b1 + 0, b1 + 1, b0 + 1), (b0 + 1, b1 + 1, b1 + 2, b0 + 2), (b0 + 2, b1 + 2, b1 + 3, b0 + 3), (b0 + 3, b1 + 3, b1 + 0, b0 + 0)])
            p0 = 2 + k * 2
            ff.extend([(0, p0, p0 + 2), (1, p0 + 3, p0 + 1), (p0, p0 + 1, p0 + 3, p0 + 2)])
        make_mesh_obj(f"{lbl} {wlbl} end archivolt curtain wall mullions", va, fa, mats["pale"], col_pod, BID, BNAME, (0.8, 0.8))
        make_mesh_obj(f"{lbl} {wlbl} end fanlight", vf_pts, ff, mats["glass0"], col_pod, BID, BNAME, (0.8, 0.8))
        make_box(f"{lbl} {wlbl} end jamb L curtain wall mullions", ax0, ax1, wcy - r_out + 0.04, wcy - r_in, 0.48, z_spring_end, mats["pale"], col_pod, BID, BNAME, (0.8, 0.8))
        make_box(f"{lbl} {wlbl} end jamb R curtain wall mullions", ax0, ax1, wcy + r_in, wcy + r_out - 0.04, 0.48, z_spring_end, mats["pale"], col_pod, BID, BNAME, (0.8, 0.8))

    # --- 3. Upper 2 Layers on Recessed Back Wall (|X| = 49.50, Z = 15.45 .. 19.95, strictly above 5F wings!) ---
    y_split0, y_split1 = (-4.0, -0.20) if side < 0 else (-4.0, 0.0)
    y_back_bot, y_back_top = (-10.6, 7.4) if side < 0 else (-10.3, 7.7)
    back_dir = "west" if side < 0 else "east"
    x_back_face = in_x0 if side < 0 else in_x1
    for bi, (zb0, zb1, bmat) in enumerate(((14.95, 15.45, mats["white_bar"]), (17.45, 17.95, mats["white_bar"]), (19.95, 20.55, mats["pale"]))):
        xb0, xb1 = sorted((x_back_face - 0.05 * side, x_back_face + 0.28 * side))
        make_box(f"{lbl} upper back hbar {bi}", xb0, xb1, y_back_bot, y_back_top, zb0, zb1, bmat, col_pod, BID, BNAME, (1.5, 1.5))
    for pi, py in enumerate((y_back_bot + 0.25, y_split0, y_split1, y_back_top - 0.25)):
        xp0, xp1 = sorted((x_back_face - 0.04 * side, x_back_face + 0.24 * side))
        make_box(f"{lbl} upper back white pier {pi}", xp0, xp1, py - 0.25, py + 0.25, 15.45, 19.95, mats["white_bar"], col_pod, BID, BNAME, (1.2, 1.2))
    back_bays = [(y_back_bot + 0.50, y_split0 - 0.25, 6), (y_split0 + 0.25, y_split1 - 0.25, 3), (y_split1 + 0.25, y_back_top - 0.50, 6)]
    for li, (zl0, zl1) in enumerate(((15.45, 17.45), (17.95, 19.95))):
        for bi, (by0, by1, nc) in enumerate(back_bays):
            add_curtain_bay_grid(f"{lbl} upper back L{li} b{bi}", back_dir, x_back_face + side * 0.02, by0, by1, zl0, zl1, nc, 2, 0, mats, col_pod, glass_depth=0.045, mull_half=0.032)
    # Both West & East inner 8F back base flashing at podium-roof junction
    xf_0, xf_1 = sorted((x_back_face - 0.02 * side, x_back_face + 0.22 * side))
    make_box(f"{lbl} upper back base flashing", xf_0, xf_1, y_back_bot, y_back_top, 14.48, 14.95, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))

    # --- 3b. E/W 8F Rooftop HVAC Louvered Enclosures & 2x4 Chillers (Z = 20.58..21.75) ---
    hx0, hx1 = sorted((side * 27.20, side * 39.20))
    hy0, hy1 = -4.80, 1.60
    hz0, hz1 = 20.58, 21.65
    t_scr = 0.18
    make_box(f"{lbl} 8F HVAC screen S", hx0, hx1, hy0, hy0 + t_scr, hz0, hz1, mats["louver"], col_roof, BID, BNAME, (1.2, 1.2))
    make_box(f"{lbl} 8F HVAC screen N", hx0, hx1, hy1 - t_scr, hy1, hz0, hz1, mats["louver"], col_roof, BID, BNAME, (1.2, 1.2))
    make_box(f"{lbl} 8F HVAC screen W", hx0, hx0 + t_scr, hy0 + t_scr, hy1 - t_scr, hz0, hz1, mats["louver"], col_roof, BID, BNAME, (1.2, 1.2))
    make_box(f"{lbl} 8F HVAC screen E", hx1 - t_scr, hx1, hy0 + t_scr, hy1 - t_scr, hz0, hz1, mats["louver"], col_roof, BID, BNAME, (1.2, 1.2))
    make_box(f"{lbl} 8F HVAC screen cap S", hx0 - 0.04, hx1 + 0.04, hy0 - 0.04, hy0 + t_scr + 0.04, hz1, hz1 + 0.10, mats["pale"], col_roof, BID, BNAME, (1.0, 1.0))
    make_box(f"{lbl} 8F HVAC screen cap N", hx0 - 0.04, hx1 + 0.04, hy1 - t_scr - 0.04, hy1 + 0.04, hz1, hz1 + 0.10, mats["pale"], col_roof, BID, BNAME, (1.0, 1.0))
    make_box(f"{lbl} 8F HVAC screen cap W", hx0 - 0.04, hx0 + t_scr + 0.04, hy0 + t_scr, hy1 - t_scr, hz1, hz1 + 0.10, mats["pale"], col_roof, BID, BNAME, (1.0, 1.0))
    make_box(f"{lbl} 8F HVAC screen cap E", hx1 - t_scr - 0.04, hx1 + 0.04, hy0 + t_scr, hy1 - t_scr, hz1, hz1 + 0.10, mats["pale"], col_roof, BID, BNAME, (1.0, 1.0))
    for ri, cy_u in enumerate((-3.15, -0.05)):
        for ci in range(4):
            cx_u = hx0 + 1.65 + ci * 2.90
            make_box(f"{lbl} 8F HVAC chiller {ri}_{ci}", cx_u - 1.05, cx_u + 1.05, cy_u - 0.95, cy_u + 0.95, hz0, 21.42, mats["hvac_metal"], col_roof, BID, BNAME, (1.0, 1.0))
            make_box(f"{lbl} 8F HVAC chiller fan {ri}_{ci}", cx_u - 0.55, cx_u + 0.55, cy_u - 0.55, cy_u + 0.55, 21.42, 21.56, mats["louver"], col_roof, BID, BNAME, (0.6, 0.6))

    # --- 4. West Ground-Level Square Courtyard (Integrated into Outer 5F U-Wing) + 2 Floating Passways + 2 Circular 2F-5F Corners ---
    if side < 0:
        cy_s, cy_n = out_ys_wing[1], out_yn_wing[0]  # -8.68 .. +4.44
        cy_mid = 0.5 * (cy_s + cy_n)                  # -2.12
        x_court_back = -53.50

        # Continuous U-shaped 5F outer spine behind courtyard (X = -53.50..-49.50, Z = 0.0..14.50) & flush roof/parapet
        make_box("West 5F courtyard spine core", x_court_back, -49.50, cy_s, cy_n, 0.0, 14.42, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
        make_box("West 5F courtyard spine roof", x_court_back, -49.50, cy_s, cy_n, 14.30, 14.50, mats["roof"], col_roof, BID, BNAME, (2.5, 2.5))
        make_box("West 5F courtyard spine parapet", x_court_back, -53.24, cy_s + 2.00, cy_n - 2.00, 14.36, 15.05, mats["pale"], col_roof, BID, BNAME, (1.5, 1.5))

        make_box("West square courtyard slab", -64.00, -53.45, cy_s, cy_n, 0.0, 0.36, mats["pale"], col_ent, BID, BNAME, (2.0, 2.0))
        for si in range(3):
            make_box(f"West courtyard step {si}", -64.90 + si * 0.32, -64.00, cy_s, cy_n, 0.0, 0.09 * (si + 1), mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))

        for pi, (py0, py1) in enumerate(((cy_s + 0.40, cy_s + 2.80), (cy_n - 2.80, cy_n - 0.40))):
            make_box(f"West courtyard planter curb {pi}", -59.20, -55.85, py0, py1, 0.36, 0.72, mats["pale"], col_ent, BID, BNAME, (1.2, 1.2))
            make_box(f"West courtyard planter lawn {pi}", -58.95, -56.10, py0 + 0.25, py1 - 0.25, 0.62, 0.75, mats["lawn"], col_ent, BID, BNAME, (2.0, 2.0))

        # Courtyard North & South side walls (continuous middle horizontal layers & recessed 5-floor courtyard windows)
        side_cornices = (
            (2.55, 3.15, 0.18),
            (5.05, 5.447, 0.24),
            (8.05, 8.55, 0.12),
            (8.55, 8.90, 0.24),
            (11.45, 11.75, 0.22),
            (11.75, 12.15, 0.32),
            (13.85, 14.12, 0.14),
            (14.12, 14.44, 0.32),
        )
        for cdir, cy_wall, wsig in (("north", cy_s, 1.0), ("south", cy_n, -1.0)):
            for cz0, cz1, y_out in side_cornices:
                yw0, yw1 = sorted((cy_wall - 0.04 * wsig, cy_wall + y_out * wsig))
                make_box(f"West courtyard {cdir} wing cornice {cz0:.2f}", -62.77, -55.78, yw0, yw1, cz0, cz1, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))
            add_curtain_bay_grid(f"West courtyard {cdir} wing 1F", cdir, cy_wall + wsig * 0.01, -59.20, -55.95, 0.48, 2.50, 3, 1, 0, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)
            add_curtain_bay_grid(f"West courtyard {cdir} wing 2F", cdir, cy_wall + wsig * 0.01, -59.20, -55.95, 3.55, 5.05, 3, 1, 0, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)
            add_curtain_bay_grid(f"West courtyard {cdir} wing 3F", cdir, cy_wall + wsig * 0.01, -59.20, -55.95, 6.30, 8.05, 3, 2, 0, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)
            add_curtain_bay_grid(f"West courtyard {cdir} wing 4F", cdir, cy_wall + wsig * 0.01, -59.20, -55.95, 8.90, 10.95, 3, 2, 0, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)
            add_curtain_bay_grid(f"West courtyard {cdir} wing 5F", cdir, cy_wall + wsig * 0.01, -59.20, -55.95, 12.15, 13.80, 3, 2, 0, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)

        # Courtyard back wall (X = -53.50): 1F dark vestibule + flanking piers + 4 window rows (2F, 3F, 4F, 5F) + continuous belts
        make_box("West courtyard back pier S", -53.63, -53.45, -4.75, -4.13, 0.36, 14.42, mats["stone"], col_pod, BID, BNAME, (1.5, 1.5))
        make_box("West courtyard back pier N", -53.63, -53.45, -0.11, 0.51, 0.36, 14.42, mats["stone"], col_pod, BID, BNAME, (1.5, 1.5))
        make_box("West courtyard 1F dark vestibule frame", -53.72, -53.45, -4.60, 0.36, 0.36, 2.55, mats["bronze"], col_ent, BID, BNAME, (1.2, 1.2))
        make_box("West courtyard 1F entrance glass", -53.76, -53.50, -4.15, -0.09, 0.38, 2.45, mats["glass0"], col_ent, BID, BNAME, (1.0, 1.0))
        add_curtain_bay_grid("West courtyard back S-bay F1", "west", -53.52, -6.50, -4.75, 0.48, 2.45, 2, 1, 0, mats, col_pod, glass_depth=0.045, mull_half=0.026, border_frame=True)
        add_curtain_bay_grid("West courtyard back N-bay F1", "west", -53.52, 0.51, 2.26, 0.48, 2.45, 2, 1, 0, mats, col_pod, glass_depth=0.045, mull_half=0.026, border_frame=True)

        back_bands = (
            (2.55, 3.15, -53.72),
            (3.15, 3.55, -53.65),
            (5.05, 5.45, -53.78),
            (5.45, 6.30, -53.66),
            (8.05, 8.55, -53.66),
            (8.55, 8.90, -53.78),
            (10.95, 11.45, -53.66),
            (11.45, 11.75, -53.76),
            (11.75, 12.15, -53.86),
            (13.80, 14.08, -53.68),
            (14.08, 14.44, -53.86),
        )
        for cz0, cz1, x_out in back_bands:
            make_box(f"West courtyard back band {cz0:.2f}", x_out, -53.45, -6.55, 2.31, cz0, cz1, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))

        back_win_rows = (
            ("F2", 3.55, 5.05, 1),
            ("F3", 6.30, 8.05, 2),
            ("F4", 8.90, 10.95, 2),
            ("F5", 12.15, 13.80, 2),
        )
        for flbl, fz0, fz1, nrows in back_win_rows:
            add_curtain_bay_grid(f"West courtyard back C-bay {flbl}", "west", -53.52, -4.13, -0.11, fz0, fz1, 6, nrows, 0, mats, col_pod, glass_depth=0.045, mull_half=0.026, border_frame=True)
            add_curtain_bay_grid(f"West courtyard back S-bay {flbl}", "west", -53.52, -6.50, -4.75, fz0, fz1, 3, nrows, 0, mats, col_pod, glass_depth=0.045, mull_half=0.026, border_frame=True)
            add_curtain_bay_grid(f"West courtyard back N-bay {flbl}", "west", -53.52, 0.51, 2.26, fz0, fz1, 3, nrows, 0, mats, col_pod, glass_depth=0.045, mull_half=0.026, border_frame=True)

        # Two circular inner corner structures (2F-5F curved glazing + continuous shared horizontal bands & parapet, zero 5F stone fill)
        corner_specs = (
            (0, cy_s, 89.0, 181.0, 90.0, 180.0, 86.0, 184.0),
            (1, cy_n, 179.0, 271.0, 180.0, 270.0, 176.0, 274.0),
        )
        corner_bands = (
            ("band 1F2F", 2.55, 3.15, 2.26),
            ("sill 2F", 3.15, 3.55, 2.18),
            ("cornice 2F3F", 5.05, 5.45, 2.34),
            ("sill 3F", 5.45, 6.30, 2.18),
            ("spandrel 3F4F", 8.05, 8.55, 2.20),
            ("ledge 3F4F", 8.55, 8.90, 2.34),
            ("lintel 4F5F", 10.95, 11.45, 2.20),
            ("midbelt A", 11.45, 11.75, 2.32),
            ("midbelt B", 11.75, 12.15, 2.42),
            ("frieze 5F", 13.80, 14.08, 2.22),
            ("top cornice", 14.08, 14.44, 2.42),
        )
        for bi, by, a0_b, a1_b, a0_w, a1_w, a0_p, a1_p in corner_specs:
            make_ring_arc(f"West inner corner 1F plinth {bi}", x_court_back, by, 0.36, 0.35, 2.28, 0.24, a0_b, a1_b, 9, mats["pale"], col_pod, BID, BNAME, (1.2, 1.2))
            make_ring_arc(f"West inner corner 1F base {bi}", x_court_back, by, 0.60, 0.35, 2.18, 1.95, a0_b, a1_b, 9, mats["stone"], col_pod, BID, BNAME, (1.5, 1.5))

            for blbl, bz0, bz1, r_band in corner_bands:
                make_ring_arc(f"West inner corner {blbl} {bi}", x_court_back, by, bz0 + 0.002, 0.35, r_band, (bz1 - bz0) - 0.004, a0_b, a1_b, 9, mats["pale"], col_pod, BID, BNAME, (1.2, 1.2))

            make_ring_arc(f"West inner corner parapet {bi}", x_court_back, by, 14.362, 2.00, 2.26, 0.686, a0_p, a1_p, 9, mats["pale"], col_roof, BID, BNAME, (1.2, 1.2))
            make_ring_arc(f"West inner corner roof {bi}", x_court_back, by, 14.302, 0.05, 2.04, 0.196, a0_p, a1_p, 9, mats["roof"], col_roof, BID, BNAME, (1.2, 1.2))

            for flbl, wz0, wz1, gkey, has_mid in (
                ("F2", 3.55, 5.05, "glass1", False),
                ("F3", 6.30, 8.05, "glass2", True),
                ("F4", 8.90, 10.95, "glass1", True),
                ("F5", 12.15, 13.80, "glass2", True),
            ):
                make_ring_arc(f"West inner corner {flbl} back {bi}", x_court_back, by, wz0, 0.05, 1.98, wz1 - wz0, a0_b, a1_b, 9, mats["bronze"], col_pod, BID, BNAME, (1.2, 1.2))
                make_ring_arc(f"West inner corner {flbl} glass {bi}", x_court_back, by, wz0, 1.96, 2.08, wz1 - wz0, a0_w, a1_w, 9, mats[gkey], col_pod, BID, BNAME, (1.5, 1.5))
                ring_zs = (wz0, 0.5 * (wz0 + wz1) - 0.025, wz1 - 0.05) if has_mid else (wz0, wz1 - 0.05)
                for rmi, mz in enumerate(ring_zs):
                    make_ring_arc(f"West inner corner {flbl} h{rmi} {bi} curtain wall mullions", x_court_back, by, mz, 2.03, 2.12, 0.05, a0_w, a1_w, 9, mats["mull_dark"], col_pod, BID, BNAME, (0.8, 0.8))
                for pki in range(4):
                    ang_m = math.radians(a0_w + (a1_w - a0_w) * (pki / 3.0))
                    mx = x_court_back + 2.07 * math.cos(ang_m)
                    my = by + 2.07 * math.sin(ang_m)
                    make_box(f"West inner corner {flbl} v{pki} {bi} curtain wall mullions", mx - 0.038, mx + 0.038, my - 0.038, my + 0.038, wz0, wz1, mats["mull_dark"], col_pod, BID, BNAME, (0.6, 0.6))

        for ci, cy in enumerate((cy_s + 0.08, cy_n - 0.08)):
            cx = -62.95
            make_box(f"West Corinthian plinth {ci}", cx - 0.52, cx + 0.52, cy - 0.52, cy + 0.52, 0.0, 0.48, mats["pale"], col_ent, BID, BNAME, (1.0, 1.0))
            make_fluted_column(f"West Corinthian shaft {ci}", cx, cy, 0.46, 4.78, 0.38, 0.31, mats["pale"], col_ent, BID, BNAME, flutes=10, flute_depth=0.020, tile_uv=(1.0, 1.0))
            make_fluted_column(f"West Corinthian bell {ci}", cx, cy, 4.76, 5.22, 0.33, 0.48, mats["pale"], col_ent, BID, BNAME, flutes=10, flute_depth=0.016, tile_uv=(1.0, 1.0))
            make_box(f"West Corinthian abacus {ci}", cx - 0.50, cx + 0.50, cy - 0.50, cy + 0.50, 5.22, 5.445, mats["pale"], col_ent, BID, BNAME, (0.8, 0.8))

        y_p0, y_p1 = -4.80, 0.56
        for pi, py in enumerate((y_p0, y_p1)):
            make_box(f"West passway pier {pi}", -63.02, -62.32, py - 0.35, py + 0.35, 0.36, 5.444, mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))

        def add_floating_passway(lvl_name: str, z0: float, z1: float, sagitta: float, has_sign: bool) -> None:
            x_back = -59.50
            x_front = -62.70
            dy_half = 0.5 * (y_p1 - y_p0)
            r_bow = (dy_half * dy_half + sagitta * sagitta) / (2.0 * sagitta)
            cx_bow = x_front + (r_bow - sagitta)
            ang_start = math.degrees(math.atan2(dy_half, -(r_bow - sagitta)))
            ang_end = 360.0 - ang_start
            n_seg = 14

            make_box(f"West {lvl_name} deck south", x_front, x_back, cy_s, y_p0, z0, z1, mats["pale"], col_ent, BID, BNAME, (2.0, 2.0))
            make_box(f"West {lvl_name} deck north", x_front, x_back, y_p1, cy_n, z0, z1, mats["pale"], col_ent, BID, BNAME, (2.0, 2.0))

            pts_arc = [(cx_bow + r_bow * math.cos(math.radians(ang_start + (ang_end - ang_start) * (k / n_seg))), cy_mid + r_bow * math.sin(math.radians(ang_start + (ang_end - ang_start) * (k / n_seg)))) for k in range(n_seg + 1)]
            verts_bow = []
            for ax, ay in pts_arc:
                verts_bow.extend([(x_back, ay, z0), (ax, ay, z0), (ax, ay, z1), (x_back, ay, z1)])
            faces_bow = []
            for k in range(n_seg):
                b0, b1 = k * 4, (k + 1) * 4
                faces_bow.extend([(b0 + 0, b1 + 0, b1 + 1, b0 + 1), (b0 + 1, b1 + 1, b1 + 2, b0 + 2), (b0 + 2, b1 + 2, b1 + 3, b0 + 3), (b0 + 3, b1 + 3, b1 + 0, b0 + 0)])
            faces_bow.extend([(0, 1, 2, 3), (n_seg * 4 + 0, n_seg * 4 + 3, n_seg * 4 + 2, n_seg * 4 + 1)])
            make_mesh_obj(f"West {lvl_name} deck bow", verts_bow, faces_bow, mats["pale"], col_ent, BID, BNAME, (2.0, 2.0))

            # Clear alpha-blended glass fence (0.75m glass above 0.05m shoe) + handrail & vertical stanchions
            zh0, zh1 = z1 + 0.05, z1 + 0.80
            make_box(f"West {lvl_name} inner shoe", x_back - 0.14, x_back - 0.04, cy_s, cy_n, z1, zh0, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
            make_box(f"West {lvl_name} inner glass", x_back - 0.11, x_back - 0.07, cy_s, cy_n, zh0, zh1, mats["clear_glass"], col_ent, BID, BNAME, (1.0, 1.0))
            make_box(f"West {lvl_name} inner rail", x_back - 0.14, x_back - 0.04, cy_s, cy_n, zh1, zh1 + 0.06, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
            for k in range(5):
                sy_p = cy_s + 0.15 + k * ((cy_n - cy_s - 0.30) / 4.0)
                make_box(f"West {lvl_name} inner post {k}", x_back - 0.11, x_back - 0.07, sy_p - 0.02, sy_p + 0.02, z1, zh1, mats["silver"], col_ent, BID, BNAME, (0.5, 0.5))

            for ya, yb, rtag in ((cy_s, y_p0, "S"), (y_p1, cy_n, "N")):
                make_box(f"West {lvl_name} outer shoe {rtag}", x_front, x_front + 0.10, ya, yb, z1, zh0, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
                make_box(f"West {lvl_name} outer glass {rtag}", x_front + 0.03, x_front + 0.07, ya, yb, zh0, zh1, mats["clear_glass"], col_ent, BID, BNAME, (1.0, 1.0))
                make_box(f"West {lvl_name} outer rail {rtag}", x_front - 0.01, x_front + 0.11, ya, yb, zh1, zh1 + 0.06, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
                for k in range(4):
                    sy_p = ya + 0.15 + k * ((yb - ya - 0.30) / 3.0)
                    make_box(f"West {lvl_name} outer post {rtag} {k}", x_front + 0.03, x_front + 0.07, sy_p - 0.02, sy_p + 0.02, z1, zh1, mats["silver"], col_ent, BID, BNAME, (0.5, 0.5))

            make_ring_arc(f"West {lvl_name} bow shoe", cx_bow, cy_mid, z1, r_bow - 0.15, r_bow - 0.05, 0.05, ang_start, ang_end, n_seg, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
            make_ring_arc(f"West {lvl_name} bow glass", cx_bow, cy_mid, zh0, r_bow - 0.12, r_bow - 0.08, 0.75, ang_start, ang_end, n_seg, mats["clear_glass"], col_ent, BID, BNAME, (1.0, 1.0))
            make_ring_arc(f"West {lvl_name} bow rail", cx_bow, cy_mid, zh1, r_bow - 0.16, r_bow - 0.04, 0.06, ang_start, ang_end, n_seg, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
            for k in range(0, n_seg + 1, 2):
                px_b, py_b = pts_arc[k]
                ux, uy = (px_b - cx_bow) / r_bow, (py_b - cy_mid) / r_bow
                pcx, pcy = px_b - 0.10 * ux, py_b - 0.10 * uy
                make_box(f"West {lvl_name} bow post {k}", pcx - 0.02, pcx + 0.02, pcy - 0.02, pcy + 0.02, z1, zh1, mats["silver"], col_ent, BID, BNAME, (0.5, 0.5))

            if has_sign:
                sx_sign = cx_bow - r_bow - 0.04
                make_box("West gold sign plaque", sx_sign - 0.05, sx_sign + 0.05, cy_mid - 1.25, cy_mid + 1.25, z0 + 0.12, z1 - 0.12, mats["gold"], col_ent, BID, BNAME, (0.4, 0.4))

        add_floating_passway("2F floating passway", 2.55, 3.15, 1.35, has_sign=True)
        add_floating_passway("3F floating passway", 5.45, 6.00, 1.75, has_sign=False)
    else:
        # Cleanly rebuild East central 2F Roof-Garden Hall [49.50..62.70] x [-8.47..4.47] with 3-bay East curtain wall + bowed gallery + landscaped 3F terrace
        gy_s, gy_n = out_ys_wing[1], out_yn_wing[0]  # -8.47 .. +4.47
        gy_mid = 0.5 * (gy_s + gy_n)                  # -2.00
        make_box("East roof garden hall stone body", 49.50, 62.66, gy_s, gy_n, 0.0, 8.70, mats["stone"], col_pod, BID, BNAME, (3.0, 3.0))
        make_box("East roof garden hall roof slab", 49.50, 62.81, gy_s, gy_n, 8.70, 8.90, mats["roof"], col_roof, BID, BNAME, (2.5, 2.5))
        make_box("East roof garden east cornice 5.0", 62.66, 62.84, gy_s, gy_n, 4.95, 5.45, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))
        make_box("East roof garden east cornice 8.7", 62.66, 62.84, gy_s, gy_n, 8.50, 8.90, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))
        make_box("East roof garden outer balustrade shoe", 62.55, 62.65, gy_s, gy_n, 8.90, 8.95, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
        make_box("East roof garden outer balustrade glass", 62.58, 62.62, gy_s, gy_n, 8.95, 9.95, mats["clear_glass"], col_ent, BID, BNAME, (1.0, 1.0))
        make_box("East roof garden outer rail", 62.53, 62.67, gy_s, gy_n, 9.95, 10.02, mats["silver"], col_ent, BID, BNAME, (0.8, 0.8))
        for k in range(6):
            sy_p = gy_s + 0.25 + k * ((gy_n - gy_s - 0.50) / 5.0)
            make_box(f"East roof garden post {k}", 62.58, 62.62, sy_p - 0.02, sy_p + 0.02, 8.90, 9.95, mats["silver"], col_ent, BID, BNAME, (0.5, 0.5))

        # 1F-2F East outer 3-bay curtain wall + 4 stone piers behind preserved East entrance steps/canopy (max X remains 65.40)
        make_box("East entrance steps", 62.70, 64.60, -5.5, 1.5, 0.0, 0.36, mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))
        make_box("East entrance canopy", 62.70, 65.40, -5.2, 1.2, 5.05, 5.55, mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))
        for pi, py in enumerate((-8.35, -4.10, 0.10, 4.35)):
            make_box(f"East 1-2F outer pier {pi}", 62.64, 62.84, py - 0.14, py + 0.14, 0.0, 8.50, mats["pale"], col_pod, BID, BNAME, (1.2, 1.2))
        for bi, (by0, by1) in enumerate(((-8.20, -4.25), (-3.95, -0.05), (0.25, 4.20))):
            add_curtain_bay_grid(f"East outer 1F b{bi}", "east", 62.68, by0, by1, 0.36, 4.95, 3, 2, 0, mats, col_ent, glass_depth=0.045, mull_half=0.028, border_frame=True)
            add_curtain_bay_grid(f"East outer 2F b{bi}", "east", 62.68, by0, by1, 5.45, 8.50, 3, 2, 0, mats, col_pod, glass_depth=0.045, mull_half=0.028, border_frame=True)
        make_box("East entrance bronze portal", 62.70, 62.92, -3.55, -0.45, 0.36, 4.35, mats["bronze"], col_ent, BID, BNAME, (1.0, 1.0))
        make_box("East entrance door glass", 62.76, 62.96, -3.35, -0.65, 0.38, 4.15, mats["glass0"], col_ent, BID, BNAME, (1.0, 1.0))

        # Exposed East 3F-5F garden back face (X = 49.50): bowed glazed gallery pavilion (X = 49.50..51.80, Y = -5.32..+1.32) + flanking 3F-5F bays
        gcx, gcy = 48.25, gy_mid
        make_ring_arc("East gallery plinth", gcx, gcy, 8.90, 1.20, 3.62, 0.35, -69.4, 69.4, 14, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))
        make_ring_arc("East gallery bronze drum", gcx, gcy, 9.25, 1.20, 3.39, 4.60, -69.0, 69.0, 14, mats["bronze"], col_pod, BID, BNAME, (1.5, 1.5))
        make_ring_arc("East gallery 3-4F glass", gcx, gcy, 9.25, 3.38, 3.50, 2.20, -68.5, 68.5, 14, mats["glass1"], col_pod, BID, BNAME, (1.5, 1.5))
        make_ring_arc("East gallery mid belt", gcx, gcy, 11.45, 1.20, 3.60, 0.60, -69.4, 69.4, 14, mats["white_bar"], col_pod, BID, BNAME, (1.5, 1.5))
        make_ring_arc("East gallery 5F glass", gcx, gcy, 12.05, 3.38, 3.50, 1.80, -68.5, 68.5, 14, mats["glass2"], col_pod, BID, BNAME, (1.5, 1.5))
        make_ring_arc("East gallery cornice", gcx, gcy, 13.85, 1.20, 3.66, 0.57, -69.4, 69.4, 14, mats["pale"], col_pod, BID, BNAME, (1.5, 1.5))
        make_ring_arc("East gallery roof cap", gcx, gcy, 14.34, 1.20, 3.58, 0.10, -69.4, 69.4, 14, mats["roof"], col_roof, BID, BNAME, (1.5, 1.5))
        for mz in (9.25, 10.35, 11.40, 12.05, 12.95, 13.80):
            make_ring_arc(f"East gallery ring {mz:.2f} curtain wall mullions", gcx, gcy, mz, 3.47, 3.54, 0.055, -68.5, 68.5, 14, mats["mull_dark"], col_pod, BID, BNAME, (0.8, 0.8))
        for ki in range(9):
            ang_m = math.radians(-68.5 + 137.0 * (ki / 8.0))
            mx = gcx + 3.50 * math.cos(ang_m)
            my = gcy + 3.50 * math.sin(ang_m)
            make_box(f"East gallery v{ki} curtain wall mullions", mx - 0.036, mx + 0.036, my - 0.036, my + 0.036, 9.25, 13.85, mats["mull_dark"], col_pod, BID, BNAME, (0.6, 0.6))

        for fl_tag, bz0, bz1, bmat in (("plinth", 8.90, 9.25, mats["pale"]), ("midbelt", 11.45, 12.05, mats["white_bar"]), ("cornice", 13.85, 14.42, mats["pale"])):
            make_box(f"East garden back {fl_tag} S", 49.48, 49.70, gy_s, -5.32, bz0, bz1, bmat, col_pod, BID, BNAME, (1.2, 1.2))
            make_box(f"East garden back {fl_tag} N", 49.48, 49.70, 1.32, gy_n, bz0, bz1, bmat, col_pod, BID, BNAME, (1.2, 1.2))
        for side_lbl, fy0, fy1 in (("S", -8.25, -5.55), ("N", 1.55, 4.25)):
            add_curtain_bay_grid(f"East garden back {side_lbl} 3-4F", "east", 49.51, fy0, fy1, 9.25, 11.45, 3, 2, 1, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)
            add_curtain_bay_grid(f"East garden back {side_lbl} 5F", "east", 49.51, fy0, fy1, 12.05, 13.85, 3, 2, 0, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)

        # Landscaped East 3F rooftop terrace: axial stone walkway, planter curbs, turf beds, shrub hedges, 6 low-poly trees (Z=8.90..11.10)
        make_box("East terrace axial walkway", 51.90, 62.55, -3.40, -0.60, 8.902, 8.96, mats["pale"], col_roof, BID, BNAME, (2.0, 2.0))
        for btag, py0, py1, sy_tree in (("S", -8.10, -3.65, -6.20), ("N", -0.35, 4.10, 2.20)):
            make_box(f"East terrace planter curb {btag}", 52.35, 61.85, py0, py1, 8.904, 9.22, mats["pale"], col_roof, BID, BNAME, (1.5, 1.5))
            make_box(f"East terrace planter lawn {btag}", 52.60, 61.60, py0 + 0.25, py1 - 0.25, 9.18, 9.25, mats["lawn"], col_roof, BID, BNAME, (2.5, 2.5))
            h_y0 = (py1 - 0.90) if btag == "S" else (py0 + 0.30)
            make_box(f"East terrace shrub hedge {btag}", 53.00, 61.10, h_y0, h_y0 + 0.60, 9.252, 9.64, mats["shrub"], col_roof, BID, BNAME, (1.5, 1.5))
            for ti, tx in enumerate((54.20, 57.10, 60.00)):
                ty = (sy_tree + 0.75) if (ti == 1 and btag == "S") else ((sy_tree - 0.75) if (ti == 1 and btag == "N") else sy_tree)
                make_box(f"East terrace tree {btag}{ti} trunk", tx - 0.08, tx + 0.08, ty - 0.08, ty + 0.08, 9.25, 10.18, mats["bronze"], col_roof, BID, BNAME, (0.5, 0.5))
                make_box(f"East terrace tree {btag}{ti} crown low", tx - 0.62, tx + 0.62, ty - 0.62, ty + 0.62, 10.05, 10.65, mats["shrub"], col_roof, BID, BNAME, (1.0, 1.0))
                make_box(f"East terrace tree {btag}{ti} crown top", tx - 0.42, tx + 0.42, ty - 0.42, ty + 0.42, 10.65, 11.10, mats["lawn"], col_roof, BID, BNAME, (1.0, 1.0))

        for cdir, cy_wall, wsig in (("north", gy_s, 1.0), ("south", gy_n, -1.0)):
            yw0, yw1 = sorted((cy_wall - 0.04 * wsig, cy_wall + 0.14 * wsig))
            for cz0, cz1, cmat in ((11.45, 12.05, mats["white_bar"]), (13.85, 14.42, mats["pale"])):
                make_box(f"East garden {cdir} wing cornice {cz0:.1f}", 49.50, 62.55, yw0, yw1, cz0, cz1, cmat, col_pod, BID, BNAME, (1.5, 1.5))
            add_curtain_bay_grid(f"East garden {cdir} wing 3-4F", cdir, cy_wall + wsig * 0.02, 50.8, 61.2, 9.05, 11.45, 6, 2, 1, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)
            add_curtain_bay_grid(f"East garden {cdir} wing 5F", cdir, cy_wall + wsig * 0.02, 50.8, 61.2, 12.05, 13.85, 6, 2, 0, mats, col_pod, glass_depth=0.04, mull_half=0.028, border_frame=True)


def build_front_entrance_colonnade(mats: dict[str, bpy.types.Material], col_ent: bpy.types.Collection) -> None:
    """Build raised 1F South entrance colonnade (Z=2.40..10.20): 7 single pillars per side + 2x2 dual pillars framing open doors + porch canopy."""
    y_col = -17.80

    def add_ent_pillar(tag: str, cx: float, cy: float, half_pad: float, r_bot: float, r_top: float, flutes: int) -> None:
        make_box(f"{tag} plinth", cx - half_pad, cx + half_pad, cy - half_pad, cy + half_pad, 2.40, 2.75, mats["pale"], col_ent, BID, BNAME, (0.6, 0.6))
        make_fluted_column(f"{tag} fluted shaft", cx, cy, 2.73, 9.72, r_bot, r_top, mats["pale"], col_ent, BID, BNAME, flutes=flutes, flute_depth=0.015, tile_uv=(1.0, 1.0))
        cap_pad = half_pad - 0.02
        make_box(f"{tag} capital", cx - cap_pad, cx + cap_pad, cy - cap_pad, cy + cap_pad, 9.70, 10.20, mats["pale"], col_ent, BID, BNAME, (0.6, 0.6))

    # 7 single pillars on West & 7 single pillars on East
    single_xs = [
        -26.00, -23.40, -20.80, -18.20, -15.60, -13.00, -10.40,
        10.40, 13.00, 15.60, 18.20, 20.80, 23.40, 26.00,
    ]
    for si, sx in enumerate(single_xs):
        add_ent_pillar(f"Entrance side single {si:02d}", sx, y_col, 0.43, 0.31, 0.28, 12)

    # 2 side return pillars at each outer porch cheek (X = ±26.00)
    for rx in (-26.00, 26.00):
        for ri, ry in enumerate((-16.45, -15.15)):
            add_ent_pillar(f"Entrance porch return {rx:+.0f}_{ri}", rx, ry, 0.36, 0.28, 0.25, 10)

    # 2x2 dual pillars at center leaving open doorway (X = -2.68..+2.68)
    pair_half = 0.46
    for pi, pc in enumerate((-6.88, -3.48, 3.48, 6.88)):
        for sub, off in enumerate((-pair_half, pair_half)):
            add_ent_pillar(f"Entrance center dual {pi}-{sub}", pc + off, y_col, 0.34, 0.26, 0.23, 10)

    # Raised main porch soffit, entablature roof & stepped projecting central fascia/cornice
    make_box("Entrance porch recessed soffit", -27.40, 27.40, -18.95, -14.75, 10.06, 10.22, mats["stone"], col_ent, BID, BNAME, (2.5, 2.5))
    make_box("Entrance porch roof entablature", -28.00, 28.00, -19.20, -14.60, 10.20, 10.85, mats["pale"], col_ent, BID, BNAME, (2.5, 2.5))
    make_box("Entrance center porch fascia", -8.20, 8.20, -19.55, -14.65, 10.17, 10.98, mats["pale"], col_ent, BID, BNAME, (1.8, 1.8))
    make_box("Entrance center porch cornice lip", -8.35, 8.35, -19.65, -19.15, 10.68, 11.04, mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))


def build_north_entrance_porticos(mats: dict[str, bpy.types.Material], col_ent: bpy.types.Collection, col_conn: bpy.types.Collection, col_roof: bpy.types.Collection) -> None:
    """Build North (+Y) 1F ground facade: flat plaza, recessed Y=8.40 connector lobby + skylight canopy & 4-col portal, and twin tower shallow 5-col porticos (Y<=15.66)."""
    # 1. Flat North plaza slab across central recess and shallow front (Y = 8.40..15.65, Z = 0..0.24)
    make_box("North central plaza slab", -24.33, 24.33, 8.40, 15.65, 0.0, 0.24, mats["pale"], col_ent, BID, BNAME, (3.0, 3.0))

    # 2. Recessed Connector North 1F-2F lobby curtain wall + bronze entrance at Y = 8.40
    make_box("Connector north lower stone band", -6.76, 6.76, 8.38, 8.58, 10.35, 10.85, mats["pale"], col_conn, BID, BNAME, (1.5, 1.5))
    for px in (-5.70, 5.70):
        make_box(f"Connector north 1F cheek pier {px:+.1f}", px - 0.24, px + 0.24, 8.36, 8.66, 0.24, 10.35, mats["pale"], col_conn, BID, BNAME, (1.5, 1.5))
    for px in (-2.85, 2.85):
        make_box(f"Connector north 1F inner pier {px:+.1f}", px - 0.16, px + 0.16, 8.38, 8.62, 0.24, 10.35, mats["bronze"], col_conn, BID, BNAME, (1.2, 1.2))
    add_curtain_bay_grid("Connector north 1-2F lobby", "north", 8.42, -5.50, 5.50, 0.24, 10.35, 8, 3, 1, mats, col_conn, glass_depth=0.045, mull_half=0.028)
    make_box("North lobby bronze portal frame", -2.72, 2.72, 8.42, 8.72, 0.24, 4.65, mats["bronze"], col_ent, BID, BNAME, (1.2, 1.2))
    make_box("North lobby door glass", -2.35, 2.35, 8.70, 8.80, 0.26, 4.20, mats["glass0"], col_ent, BID, BNAME, (1.0, 1.0))
    make_box("North lobby entrance hood", -3.10, 3.10, 8.42, 9.65, 4.25, 4.70, mats["pale"], col_ent, BID, BNAME, (1.2, 1.2))

    # 3. Central glazed skylight canopy + 4-column North portico portal (Y = 8.40..15.45, Z = 0.24..7.95)
    make_box("North portal beam front", -6.76, 6.76, 14.55, 15.45, 7.40, 7.95, mats["pale"], col_ent, BID, BNAME, (2.0, 2.0))
    make_box("North portal cheek beam W", -6.74, -6.36, 8.40, 14.55, 7.40, 7.92, mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))
    make_box("North portal cheek beam E", 6.36, 6.74, 8.40, 14.55, 7.40, 7.92, mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))
    make_box("North portal skylight glass", -6.36, 6.36, 8.42, 14.55, 7.50, 7.64, mats["clear_glass"], col_roof, BID, BNAME, (2.0, 2.0))
    for rx in (-3.20, 0.0, 3.20):
        make_box(f"North portal skylight purlin {rx:+.1f}", rx - 0.05, rx + 0.05, 8.42, 14.55, 7.40, 7.70, mats["mull_dark"], col_roof, BID, BNAME, (0.8, 0.8))
    for yi in range(5):
        ry = 9.45 + yi * 1.15
        make_box(f"North portal skylight rib {yi}", -6.36, 6.36, ry - 0.045, ry + 0.045, 7.40, 7.72, mats["mull_dark"], col_roof, BID, BNAME, (0.8, 0.8))
    for ci, cx in enumerate((-4.80, -1.75, 1.75, 4.80)):
        make_box(f"North center col {ci} plinth", cx - 0.40, cx + 0.40, 14.58, 15.38, 0.24, 0.62, mats["pale"], col_ent, BID, BNAME, (0.6, 0.6))
        make_fluted_column(f"North center col {ci} shaft", cx, 14.98, 0.60, 6.96, 0.30, 0.26, mats["pale"], col_ent, BID, BNAME, flutes=12, flute_depth=0.015, tile_uv=(1.0, 1.0))
        make_box(f"North center col {ci} cap", cx - 0.38, cx + 0.38, 14.60, 15.36, 6.94, 7.42, mats["pale"], col_ent, BID, BNAME, (0.6, 0.6))

    # 4. Twin tower shallow 5-column North 1F porticos (Y = 14.71..15.66, strictly <= 15.66)
    for lbl, t_cx in (("West", -15.545), ("East", 15.545)):
        make_box(f"{lbl} tower north 1F entablature", t_cx - 6.80, t_cx + 6.80, 14.71, 15.66, 6.75, 7.30, mats["pale"], col_ent, BID, BNAME, (1.8, 1.8))
        make_box(f"{lbl} tower north 1F soffit", t_cx - 6.65, t_cx + 6.65, 14.71, 15.55, 6.62, 6.76, mats["stone"], col_ent, BID, BNAME, (1.5, 1.5))
        make_box(f"{lbl} tower north 1F sill", t_cx - 6.60, t_cx + 6.60, 14.71, 14.88, 6.20, 6.75, mats["pale"], col_ent, BID, BNAME, (1.5, 1.5))
        add_curtain_bay_grid(f"{lbl} tower north 1F glass", "north", 14.71, t_cx - 6.20, t_cx + 6.20, 0.24, 6.20, 4, 2, 1, mats, col_ent, glass_depth=0.045, mull_half=0.028, border_frame=True)
        for ci, dx in enumerate((-5.60, -2.80, 0.0, 2.80, 5.60)):
            cx = t_cx + dx
            make_box(f"{lbl} tower north col {ci} plinth", cx - 0.36, cx + 0.36, 14.86, 15.58, 0.24, 0.56, mats["pale"], col_ent, BID, BNAME, (0.6, 0.6))
            make_fluted_column(f"{lbl} tower north col {ci} shaft", cx, 15.22, 0.54, 6.34, 0.25, 0.22, mats["pale"], col_ent, BID, BNAME, flutes=10, flute_depth=0.014, tile_uv=(1.0, 1.0))
            make_box(f"{lbl} tower north col {ci} cap", cx - 0.34, cx + 0.34, 14.88, 15.56, 6.32, 6.76, mats["pale"], col_ent, BID, BNAME, (0.6, 0.6))


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SRC_BLEND))
    scene = bpy.context.scene

    col_twr = bpy.data.collections["01_TWIN_TOWERS"]
    col_conn = bpy.data.collections["02_CENTRAL_CONNECTOR"]
    col_pod = bpy.data.collections["03_STEPPED_PODIUM_WINGS"]
    col_ent = bpy.data.collections["04_ENTRANCE_STAIRS_AND_COLONNADE"]
    col_roof = bpy.data.collections["05_ROOFS_AND_SKYLIGHTS"]

    mats = {
        "stone": bpy.data.materials["PBR - Rose grey Guanghua stone"],
        "pale": bpy.data.materials["PBR - Pale Guanghua stone edges"],
        "silver": bpy.data.materials["PBR - Silver curtain wall mullions"],
        "bronze": bpy.data.materials["PBR - Recessed bronze and dark frames"],
        "glass0": bpy.data.materials["PBR - Blue glazing tone 0"],
        "glass1": bpy.data.materials["PBR - Blue glazing tone 1"],
        "glass2": bpy.data.materials["PBR - Blue glazing tone 2"],
        "glass3": bpy.data.materials["PBR - Blue glazing tone 3"],
        "roof": bpy.data.materials["PBR - Grey standing seam roof metal"],
        "lawn": bpy.data.materials["PBR - Roof garden lawn"],
        "dark_crown": bpy.data.materials["PBR - Dark recessed crown interior"],
    }
    mats["white_bar"] = make_flat_material(mats["pale"], "PBR - White architectural facade bar", (0.86, 0.84, 0.79, 1.0), 0.58)
    mats["spandrel"] = make_flat_material(mats["pale"], "PBR - Tower horizontal spandrel", (0.48, 0.47, 0.45, 1.0), 0.65)
    mats["mull_dark"] = make_flat_material(mats["bronze"], "PBR - Dark steel window mullion", (0.14, 0.16, 0.19, 1.0), 0.35, metallic=0.35)
    mats["louver"] = make_flat_material(mats["roof"], "PBR - Mechanical floor louvers", (0.42, 0.41, 0.38, 1.0), 0.65)
    mats["gold"] = make_flat_material(mats["silver"], "PBR - Gold signage metal", (0.76, 0.60, 0.22, 1.0), 0.28, metallic=0.85)
    mats["clear_glass"] = make_transparent_glass_material("PBR - Clear passway balustrade glass", (0.76, 0.88, 0.94, 1.0), alpha=0.24, roughness=0.08, metallic=0.05)
    mats["shrub"] = make_flat_material(mats["lawn"], "PBR - Roof garden shrubs", (0.14, 0.30, 0.13, 1.0), 0.88)
    mats["hvac_metal"] = make_flat_material(mats["roof"], "PBR - Rooftop HVAC housing", (0.56, 0.57, 0.58, 1.0), 0.42, metallic=0.45)

    skip_cols = {"90_RECOVERED_BASELINE_HIDDEN", "98_REVIEW_CONTEXT_NOT_FOR_EXPORT"}
    tower_drop = (
        "upper", "lower", "crown glazing", "crown round column", "crown projecting cornice",
        "horizontal stone bands", "narrow stone pier recesses", "south stone pier slit recesses",
        "upper south major mullions", "lower south fluted stone fins",
        "north stone belt 7.95",
        "stone belt 17.00", "stone belt 66.80", "stone belt 68.00", "rooftop antenna",
    )
    conn_drop = ("tall stone fins", "main glazing", "upper atrium", "south cornice 32.82", "south cornice 36.82")
    inner_drop = (
        "south main", "north main", "south clerestory", "north clerestory",
        "east return", "west return", "inner attic", "sixth-floor setback band", "cornice 17.63", "roof parapets",
        "arcade", "exterior ground pier", "ground pier", "lower stone body", "passage",
        "cornice 0.35", "cornice 3.00",
    )

    to_remove = []
    for o in bpy.data.objects:
        if o.type != "MESH" or str(o.get("building_id", "")) != BID:
            continue
        if {c.name for c in o.users_collection} & skip_cols:
            continue
        low = o.name.lower()
        if "tower" in low and any(t in low for t in tower_drop):
            to_remove.append(o)
        elif "connector" in low and any(t in low for t in conn_drop):
            to_remove.append(o)
        elif "podium inner" in low and any(t in low for t in inner_drop):
            to_remove.append(o)
        elif "podium outer" in low:
            to_remove.append(o)
        elif low.startswith(("porch column ", "entrance porch -", "porch side ")):
            to_remove.append(o)

    n_removed = remove_objects(to_remove)

    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.users > 1:
            o.data = o.data.copy()

    stretched = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or str(o.get("building_id", "")) != BID:
            continue
        cols = {c.name for c in o.users_collection}
        if cols & skip_cols:
            continue
        low = o.name.lower()
        mw = o.matrix_world
        inv = mw.inverted()

        if "connector" in low:
            for v in o.data.vertices:
                wp = mw @ v.co
                wp.z = stretch_conn_z(wp.z)
                v.co = inv @ wp
            o.data.update()
            stretched += 1
        elif ("tower" in low) and (cols & {"01_TWIN_TOWERS", "05_ROOFS_AND_SKYLIGHTS"}):
            t_cx = -15.545 if "west tower" in low else 15.545
            is_roof_cap = "05_ROOFS_AND_SKYLIGHTS" in cols
            is_dark_core = "crown recessed dark core" in low
            for v in o.data.vertices:
                wp = mw @ v.co
                wp.z = stretch_tower_z(wp.z)
                if is_roof_cap:
                    wp.x = t_cx + (wp.x - t_cx) * 0.845
                    wp.y = wp.y * 0.915
                elif is_dark_core:
                    wp.x = t_cx + (wp.x - t_cx) * 0.90
                    wp.y = wp.y * 0.95
                v.co = inv @ wp
            o.data.update()
            stretched += 1
        elif "entrance lobby glazing" in low:
            for v in o.data.vertices:
                wp = mw @ v.co
                wp.z = 2.38 + (wp.z - 2.38) * (10.18 - 2.38) / (7.52 - 2.38)
                v.co = inv @ wp
            o.data.update()
            stretched += 1
        elif ("podium inner" in low) and ("upper stone body" in low):
            for v in o.data.vertices:
                wp = mw @ v.co
                if wp.z < 5.0:
                    wp.z = 5.10
                    v.co = inv @ wp
            o.data.update()
            stretched += 1

    for t_name, t_cx in (("West tower", -15.545), ("East tower", 15.545)):
        build_tower_shaft_and_crown(t_name, t_cx, mats, col_twr, col_roof)

    build_central_connector(mats, col_conn)
    build_front_entrance_colonnade(mats, col_ent)
    build_north_entrance_porticos(mats, col_ent, col_conn, col_roof)

    for side in (-1, 1):
        lbl = "East" if side > 0 else "West"
        build_podium_side_details(side, mats, col_pod, col_ent, col_roof)
        wy_s = -14.20 if side < 0 else -13.99
        wy_n = 9.96 if side < 0 else 9.99
        # 4 outer attics centered along Y on their wings and near outer X edges (|X| = 58.25) atop raised 14.50m roof
        add_pyramid_skylight(f"{lbl} outer S pyramid", side * 58.25, wy_s, 14.50, 6.6, 6.4, 1.75, 3.85, 2.4, mats, col_roof)
        add_pyramid_skylight(f"{lbl} outer N pyramid", side * 58.25, wy_n, 14.50, 6.6, 6.4, 1.75, 3.85, 2.4, mats, col_roof)
        # 2 inner 8F attics taller and centered neatly above inner 8F bay 2 (|X| = 45.2)
        add_pyramid_skylight(f"{lbl} bridge pyramid", side * 45.2, -2.1 if side < 0 else -1.3, 20.68, 5.8, 5.8, 1.65, 3.55, 2.5, mats, col_roof)

    for o in bpy.data.objects:
        if (
            o.type == "MESH"
            and str(o.get("building_id", "")) == BID
            and not ({c.name for c in o.users_collection} & skip_cols)
            and not o.data.uv_layers
        ):
            raise RuntimeError(f"Missing UV on {o.name}")

    bpy.ops.file.pack_all()
    scene["guanghua_v9_refinement"] = (
        "Widened outer low 5F wings (|X|=43.36..62.81) overlapping outermost column of inner 8F wings, "
        "plus inner high 8F 1F 2-set dual pillars + 5m central passway + 2 flanking solid walls"
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    res = merge_building(
        {
            "building_id": BID,
            "src_blend": OUT_BLEND,
            "out_blend": MERGED_BLEND,
            "out_glb": MERGED_GLB,
            "skip_collections": skip_cols,
            "bucket_fn": bucket_27,
        }
    )
    res["removed_v6_objects"] = n_removed
    res["stretched_objects"] = stretched
    (OUT_DIR / "stage-report-v9.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"GUANGHUA_V9_PASS removed={n_removed} stretched={stretched} objs={res['pre_merge_objects']}->{res['post_merge_objects']} "
        f"combined={res.get('combined_adjacent_boxes', 0)} pruned_boxes={res.get('removed_degenerate_boxes', 0) + res.get('removed_enclosed_boxes', 0)} "
        f"cleaned_faces={res.get('removed_degenerate_faces', 0) + res.get('removed_duplicate_faces', 0) + res.get('removed_internal_seam_faces', 0)} "
        f"tris={res['post_merge_triangles']} draw_calls={res.get('glb_primitives', 0)} far_lod={res['far_lod_simulated_tris']} "
        f"bounds={res['bounds_min']}..{res['bounds_max']} bounds_diff={res['max_bounds_diff_m']}"
    )


if __name__ == "__main__":
    main()
