"""Rebuild 29 相辉堂 to v30: high-fidelity front stairs/platform, Art-Deco strip windows,
recessed vertical pilaster grooves + downpipes, East/West sunken Dutch-gablet roofs (歇山),
East portal 3D sign + fluted corner stacks, West 5x1F+2x2F facade, full-height skylit
glass link, and authentic North Extension (two-tone ceramic/aluminum stage fly tower,
alternating tall/short concrete fin colonnades, NE reception wing, HVAC + green roofs).

Run:
  D:\\Games\\tools\\blender\\blender.exe -b --factory-startup --python-exit-code 1 --python scripts/refine_xianghui_v30.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from geom_refine_common import (  # noqa: E402
    apply_world_box_uv,
    make_beam,
    make_box,
    make_mesh_obj,
    remove_objects,
)
from merge_refined_buildings import bucket_29, merge_building  # noqa: E402

XH_DIR = ROOT / "field-review" / "building-refinement" / "29-xianghui"
SRC_BLEND = XH_DIR / "29-campus-fit-v28.blend"
OUT_BLEND = XH_DIR / "29-campus-fit-v31.blend"
MERGED_BLEND = XH_DIR / "29-campus-fit-v31-merged.blend"
MERGED_GLB = XH_DIR / "export" / "29-campus-fit-v31-merged.glb"
REPORT_JSON = XH_DIR / "stage-report-v31.json"

BID = "29"
BNAME = "相辉堂"

# Vertical datums (meters, Z-up Blender world space; 0.50x isotropic campus fit)
Z_PLINTH_SE = 0.48
Z_PLINTH_W = 0.54
Z_WIN1F_BOT = 0.48
Z_WIN1F_TOP = 1.62
Z_WIN2F_BOT = 2.22
Z_WIN2F_TOP = 3.68
Z_WALL_TOP = 4.315
Z_ROOF_EAVE = 4.33
Z_ROOF_RIDGE = 7.12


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
) -> bpy.types.Object | None:
    """Create a sorted-bounds axis-aligned box, skipping degenerate slices."""
    lx0, lx1 = min(x0, x1), max(x0, x1)
    ly0, ly1 = min(y0, y1), max(y0, y1)
    lz0, lz1 = min(z0, z1), max(z0, z1)
    if lx1 - lx0 < 1e-4 or ly1 - ly0 < 1e-4 or lz1 - lz0 < 1e-4:
        return None
    return make_box(name, lx0, lx1, ly0, ly1, lz0, lz1, mat, col, BID, BNAME, tile_uv)


def add_quad_prism(
    name: str,
    pts_front: list[tuple[float, float, float]],
    pts_back: list[tuple[float, float, float]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    tile_uv: tuple[float, float] = (1.5, 1.5),
) -> bpy.types.Object:
    """Extrude an ordered N-gon loop between front and back vertex lists."""
    n = len(pts_front)
    verts = list(pts_front) + list(pts_back)
    faces: list[tuple[int, ...]] = [
        tuple(range(n)),
        tuple(reversed(range(n, 2 * n))),
    ]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return make_mesh_obj(name, verts, faces, mat, col, BID, BNAME, tile_uv)


def add_gable_rake_pair(
    name: str,
    axis: str,
    coord: float,
    half_span: float,
    half_depth: float,
    z_eave: float,
    z_peak: float,
    thick: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    tile_uv: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Single watertight mitered chevron raking bargeboard/coping along X or Y."""
    slope_len = math.hypot(half_span, z_peak - z_eave)
    dz_top = thick * slope_len / max(half_span, 1e-4)
    profile = [
        (-half_span, z_eave),
        (0.0, z_peak),
        (half_span, z_eave),
        (half_span, z_eave + dz_top),
        (0.0, z_peak + dz_top),
        (-half_span, z_eave + dz_top),
    ]
    verts: list[tuple[float, float, float]] = []
    for sgn in (-1.0, 1.0):
        c = coord + sgn * half_depth
        for u, z in profile:
            verts.append((c, u, z) if axis == "X" else (u, c, z))
    faces: list[tuple[int, ...]] = [
        (0, 1, 4, 5),
        (1, 2, 3, 4),
        (6, 11, 10, 7),
        (7, 10, 9, 8),
    ]
    for i in range(6):
        j = (i + 1) % 6
        faces.append((i, j, 6 + j, 6 + i))
    return make_mesh_obj(name, verts, faces, mat, col, BID, BNAME, tile_uv)


def add_trapezoid_coping(
    name: str,
    y_center: float,
    half_depth: float,
    x_crest: float,
    x_eave: float,
    z_crest: float,
    z_eave: float,
    thick: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    tile_uv: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Single watertight mitered concrete coping along the flat-crested trapezoid wall."""
    dx = x_eave - x_crest
    dz = z_crest - z_eave
    dz_slope = thick * math.hypot(dx, dz) / max(dx, 1e-4)
    dz_mid = 0.5 * (thick + dz_slope)
    prof = [
        (-x_eave, z_eave),
        (-x_crest, z_crest),
        (x_crest, z_crest),
        (x_eave, z_eave),
        (x_eave, z_eave + dz_slope),
        (x_crest, z_crest + dz_mid),
        (-x_crest, z_crest + dz_mid),
        (-x_eave, z_eave + dz_slope),
    ]
    verts: list[tuple[float, float, float]] = []
    for sgn in (-1.0, 1.0):
        yc = y_center + sgn * half_depth
        for x, z in prof:
            verts.append((x, yc, z))
    faces: list[tuple[int, ...]] = [
        (0, 1, 6, 7),
        (1, 2, 5, 6),
        (2, 3, 4, 5),
        (8, 15, 14, 9),
        (9, 14, 13, 10),
        (10, 13, 12, 11),
    ]
    for i in range(8):
        j = (i + 1) % 8
        faces.append((i, j, 8 + j, 8 + i))
    return make_mesh_obj(name, verts, faces, mat, col, BID, BNAME, tile_uv)


def add_cylinder_seg(
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    radius: float,
    segs: int,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> bpy.types.Object | None:
    """Clean triangular-capped cylinder tube between p0 and p1 (zero N-gons)."""
    v0, v1 = Vector(p0), Vector(p1)
    d = v1 - v0
    if d.length < 1e-4:
        return None
    t = d.normalized()
    up = Vector((1.0, 0.0, 0.0)) if abs(t.x) < 0.8 else Vector((0.0, 1.0, 0.0))
    u = t.cross(up).normalized()
    v = t.cross(u).normalized()
    verts: list[tuple[float, float, float]] = [tuple(v0), tuple(v1)]
    for base in (v0, v1):
        for k in range(segs):
            a = 2.0 * math.pi * k / segs
            p = base + radius * (math.cos(a) * u + math.sin(a) * v)
            verts.append((p.x, p.y, p.z))
    faces: list[tuple[int, ...]] = []
    for k in range(segs):
        j = (k + 1) % segs
        a0, a1 = 2 + k, 2 + j
        b0, b1 = 2 + segs + k, 2 + segs + j
        faces.append((a0, a1, b1, b0))
        faces.append((0, a1, a0))
        faces.append((1, b0, b1))
    return make_mesh_obj(name, verts, faces, mat, col, BID, BNAME, (0.5, 0.5))


def add_tube_downpipe(
    name: str,
    cx: float,
    cy: float,
    face: str,  # "S", "E", "W"
    z_top_cornice: float,
    z_wall_bot: float,
    z_ground: float,
    wall_plane: float,
    plinth_offset: float,
    inside_groove: bool,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Authentic black downpipe with eave gooseneck, hopper, clips, and plinth jog."""
    def pt(out_dist: float, z: float) -> tuple[float, float, float]:
        if face == "S":
            return (cx, wall_plane - out_dist, z)
        if face == "E":
            return (wall_plane + out_dist, cy, z)
        return (wall_plane - out_dist, cy, z)

    d_pipe = -0.045 if inside_groove else 0.042
    p_eave = pt(0.14, z_top_cornice + 0.16)
    p_hop = pt(0.05 if inside_groove else 0.06, z_top_cornice - 0.04)
    p_in = pt(d_pipe, z_top_cornice - 0.18)
    p_jog_top = pt(d_pipe, z_wall_bot + 0.08)
    p_jog_bot = pt(plinth_offset + 0.032, z_wall_bot - 0.06)
    p_base = pt(plinth_offset + 0.032, z_ground)

    hx, hy, hz = p_hop
    sbox(f"{name} hopper", hx - 0.06, hx + 0.06, hy - 0.06, hy + 0.06, hz - 0.06, hz + 0.06, mat, col, (0.4, 0.4))
    add_cylinder_seg(f"{name} swan", p_eave, p_hop, 0.025, 8, mat, col)
    add_cylinder_seg(f"{name} upper neck", p_hop, p_in, 0.025, 8, mat, col)
    add_cylinder_seg(f"{name} shaft", p_in, p_jog_top, 0.027, 8, mat, col)
    add_cylinder_seg(f"{name} jog", p_jog_top, p_jog_bot, 0.027, 8, mat, col)
    add_cylinder_seg(f"{name} base", p_jog_bot, p_base, 0.029, 8, mat, col)
    for cz in (z_wall_bot + 0.55, 0.5 * (z_wall_bot + z_top_cornice), z_top_cornice - 0.45):
        px, py, _ = pt(d_pipe, cz)
        if face == "S":
            sbox(f"{name} clip {cz:.1f}", px - 0.045, px + 0.045, py - 0.035, py + 0.035, cz - 0.018, cz + 0.018, mat, col)
        else:
            sbox(f"{name} clip {cz:.1f}", px - 0.035, px + 0.035, py - 0.045, py + 0.045, cz - 0.018, cz + 0.018, mat, col)


def add_recessed_facade(
    prefix: str,
    face: str,  # "S", "E", "W"
    plane: float,
    u_min: float,
    u_max: float,
    z_min: float,
    z_max: float,
    openings: list[tuple[float, float, float, float]],
    grooves: list[tuple[float, float, float, float, float]],
    mat_outer: bpy.types.Material,
    mat_groove: bpy.types.Material,
    col: bpy.types.Collection,
    reveal_depth: float = 0.16,
) -> None:
    """Partition facade into non-overlapping grid cells for manifold recessed reveals & vertical grooves."""
    us = {round(u_min, 4), round(u_max, 4)}
    zs = {round(z_min, 4), round(z_max, 4)}
    for u0, u1, z0, z1 in openings:
        us.add(round(max(u_min, min(u_max, u0)), 4))
        us.add(round(max(u_min, min(u_max, u1)), 4))
        zs.add(round(max(z_min, min(z_max, z0)), 4))
        zs.add(round(max(z_min, min(z_max, z1)), 4))
    for u0, u1, z0, z1, _ in grooves:
        us.add(round(max(u_min, min(u_max, u0)), 4))
        us.add(round(max(u_min, min(u_max, u1)), 4))
        zs.add(round(max(z_min, min(z_max, z0)), 4))
        zs.add(round(max(z_min, min(z_max, z1)), 4))

    u_list = sorted(us)
    z_list = sorted(zs)
    nu = len(u_list) - 1
    nz = len(z_list) - 1

    depth = [[0.0 for _ in range(nz)] for _ in range(nu)]
    is_groove = [[False for _ in range(nz)] for _ in range(nu)]
    for i in range(nu):
        cu = 0.5 * (u_list[i] + u_list[i + 1])
        for j in range(nz):
            cz = 0.5 * (z_list[j] + z_list[j + 1])
            if any(u0 < cu < u1 and z0 < cz < z1 for u0, u1, z0, z1 in openings):
                depth[i][j] = -reveal_depth
                continue
            for u0, u1, z0, z1, gd in grooves:
                if u0 < cu < u1 and z0 < cz < z1:
                    depth[i][j] = -gd
                    is_groove[i][j] = True
                    break

    def coord_pt(u: float, off: float, z: float) -> tuple[float, float, float]:
        if face == "S":
            return (u, plane - off, z)
        if face == "E":
            return (plane + off, u, z)
        return (plane - off, u, z)

    def make_panel_mesh(tag: str, mat: bpy.types.Material, match_groove: bool) -> None:
        verts: list[tuple[float, float, float]] = []
        faces: list[tuple[int, ...]] = []

        def add_quad(p0, p1, p2, p3, outward_ref: Vector) -> None:
            pts = [p0, p1, p2, p3]
            v0, v1, v2 = Vector(p0), Vector(p1), Vector(p2)
            n = (v1 - v0).cross(v2 - v0)
            if n.dot(outward_ref) < 0:
                pts = [p0, p3, p2, p1]
            b = len(verts)
            verts.extend(pts)
            faces.append((b, b + 1, b + 2, b + 3))

        out_dir = Vector((0.0, -1.0, 0.0)) if face == "S" else (Vector((1.0, 0.0, 0.0)) if face == "E" else Vector((-1.0, 0.0, 0.0)))
        u_dir = Vector((1.0, 0.0, 0.0)) if face == "S" else Vector((0.0, 1.0, 0.0))

        for i in range(nu):
            u0, u1 = u_list[i], u_list[i + 1]
            if u1 - u0 < 1e-4:
                continue
            for j in range(nz):
                z0, z1 = z_list[j], z_list[j + 1]
                if z1 - z0 < 1e-4:
                    continue
                d = depth[i][j]
                if d <= -reveal_depth + 1e-4:
                    continue
                if is_groove[i][j] != match_groove:
                    continue
                add_quad(
                    coord_pt(u0, d, z0),
                    coord_pt(u1, d, z0),
                    coord_pt(u1, d, z1),
                    coord_pt(u0, d, z1),
                    out_dir,
                )
                dl = depth[i - 1][j] if i > 0 else d
                if dl < d - 1e-4:
                    add_quad(coord_pt(u0, dl, z0), coord_pt(u0, d, z0), coord_pt(u0, d, z1), coord_pt(u0, dl, z1), -u_dir)
                dr = depth[i + 1][j] if i < nu - 1 else d
                if dr < d - 1e-4:
                    add_quad(coord_pt(u1, d, z0), coord_pt(u1, dr, z0), coord_pt(u1, dr, z1), coord_pt(u1, d, z1), u_dir)
                db = depth[i][j - 1] if j > 0 else d
                if db < d - 1e-4:
                    add_quad(coord_pt(u0, db, z0), coord_pt(u1, db, z0), coord_pt(u1, d, z0), coord_pt(u0, d, z0), Vector((0, 0, -1)))
                dt = depth[i][j + 1] if j < nz - 1 else d
                if dt < d - 1e-4:
                    add_quad(coord_pt(u0, d, z1), coord_pt(u1, d, z1), coord_pt(u1, dt, z1), coord_pt(u0, dt, z1), Vector((0, 0, 1)))

        if faces:
            make_mesh_obj(f"{prefix} {tag}", verts, faces, mat, col, BID, BNAME, (2.2, 2.2), recalc_normals=False)

    make_panel_mesh("outer wall", mat_outer, False)
    make_panel_mesh("groove wall", mat_groove, True)


def build_grid_window(
    name: str,
    face: str,  # "S", "E", "W"
    plane: float,
    recess: float,
    cu: float,
    w: float,
    z0: float,
    z1: float,
    col_fracs: list[float],
    row_fracs: list[float],
    bold_cols: set[int],
    bold_rows: set[int],
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
    with_sill: bool = True,
    sill_out: float = 0.04,
    louver_rows: int = 0,
    top_louver_only: bool = False,
) -> None:
    """Strip-level recessed red timber window inside wall reveal."""
    hw = w * 0.5
    u0, u1 = cu - hw, cu + hw
    h = z1 - z0
    m = mats["red_join"]

    def wbox(tag: str, a0: float, a1: float, d_front: float, d_back: float, zb: float, zt: float, mat: bpy.types.Material) -> None:
        if face == "S":
            sbox(f"{name} {tag}", a0, a1, plane + d_front, plane + d_back, zb, zt, mat, col, (0.6, 0.6))
        elif face == "E":
            sbox(f"{name} {tag}", plane - d_back, plane - d_front, a0, a1, zb, zt, mat, col, (0.6, 0.6))
        else:
            sbox(f"{name} {tag}", plane + d_front, plane + d_back, a0, a1, zb, zt, mat, col, (0.6, 0.6))

    wbox("glass", u0 + 0.02, u1 - 0.02, recess + 0.025, recess + 0.055, z0 + 0.02, z1 - 0.02, mats["glaze"])

    ft = 0.042
    wbox("jamb L", u0, u0 + ft, recess - 0.015, recess + 0.035, z0, z1, m)
    wbox("jamb R", u1 - ft, u1, recess - 0.015, recess + 0.035, z0, z1, m)
    wbox("rail B", u0 + ft, u1 - ft, recess - 0.015, recess + 0.035, z0, z0 + ft, m)
    wbox("rail T", u0 + ft, u1 - ft, recess - 0.015, recess + 0.035, z1 - ft, z1, m)

    if louver_rows > 0 and not top_louver_only:
        step = (h - 2 * ft) / louver_rows
        for k in range(louver_rows):
            lz = z0 + ft + (k + 0.5) * step
            wbox(f"louver {k}", u0 + ft, u1 - ft, recess - 0.010, recess + 0.025, lz - 0.014, lz + 0.014, m)
        for idx, cf in enumerate(col_fracs):
            ux = u0 + cf * w
            hwm = 0.024 if idx in bold_cols else 0.015
            wbox(f"vbar {idx}", ux - hwm, ux + hwm, recess - 0.014, recess + 0.028, z0 + ft, z1 - ft, m)
    else:
        for idx, cf in enumerate(col_fracs):
            ux = u0 + cf * w
            hwm = 0.024 if idx in bold_cols else 0.013
            d0 = recess - (0.015 if idx in bold_cols else 0.005)
            wbox(f"vbar {idx}", ux - hwm, ux + hwm, d0, recess + 0.026, z0 + ft, z1 - ft, m)
        for idx, rf in enumerate(row_fracs):
            rz = z0 + rf * h
            hhm = 0.024 if idx in bold_rows else 0.012
            d0 = recess - (0.015 if idx in bold_rows else 0.004)
            wbox(f"hbar {idx}", u0 + ft, u1 - ft, d0, recess + 0.026, rz - hhm, rz + hhm, m)

    if with_sill:
        wbox("sill", u0 - 0.02, u1 + 0.02, -sill_out, recess + 0.05, z0 - 0.045, z0 + 0.005, mats["conc"])


def add_hui_screen(
    name: str,
    face: str,
    coord: float,
    u_center: float,
    z_center: float,
    width: float,
    height: float,
    mats: dict[str, bpy.types.Material],
    col: bpy.types.Collection,
) -> None:
    """True geometric pierced '回' fretwork vent screen seated proudly on plaster surface."""
    hw, hh = width * 0.5, height * 0.5
    t = 0.030

    def fbox(tag: str, u0: float, u1: float, d_out: float, d_in: float, z0: float, z1: float, mat: bpy.types.Material) -> None:
        if face == "S":
            sbox(f"{name} {tag}", u0, u1, coord - d_out, coord + d_in, z0, z1, mat, col, (0.5, 0.5))
        elif face == "E":
            sbox(f"{name} {tag}", coord - d_in, coord + d_out, u0, u1, z0, z1, mat, col, (0.5, 0.5))
        else:
            sbox(f"{name} {tag}", coord - d_out, coord + d_in, u0, u1, z0, z1, mat, col, (0.5, 0.5))

    # Recessed dark backing plate slightly proud on surface so never Z-fights
    fbox("dark", u_center - hw, u_center + hw, 0.012, -0.002, z_center - hh, z_center + hh, mats["dark"])
    # Non-overlapping outer border frame
    fbox("fB", u_center - hw - t, u_center + hw + t, 0.032, 0.008, z_center - hh - t, z_center - hh + t * 0.5, mats["conc"])
    fbox("fT", u_center - hw - t, u_center + hw + t, 0.032, 0.008, z_center + hh - t * 0.5, z_center + hh + t, mats["conc"])
    fbox("fL", u_center - hw - t, u_center - hw + t * 0.5, 0.032, 0.008, z_center - hh + t * 0.5, z_center + hh - t * 0.5, mats["conc"])
    fbox("fR", u_center + hw - t * 0.5, u_center + hw + t, 0.032, 0.008, z_center - hh + t * 0.5, z_center + hh - t * 0.5, mats["conc"])
    # Concentric middle loop
    mw, mh = hw * 0.58, hh * 0.56
    bt = 0.022
    fbox("mB", u_center - mw, u_center + mw, 0.028, 0.010, z_center - mh, z_center - mh + bt, mats["plaster"])
    fbox("mT", u_center - mw, u_center + mw, 0.028, 0.010, z_center + mh - bt, z_center + mh, mats["plaster"])
    fbox("mL", u_center - mw, u_center - mw + bt, 0.028, 0.010, z_center - mh + bt, z_center + mh - bt, mats["plaster"])
    fbox("mR", u_center + mw - bt, u_center + mw, 0.028, 0.010, z_center - mh + bt, z_center + mh - bt, mats["plaster"])
    # Inner crossbar & H-bars
    iw = mw * 0.50
    fbox("iC", u_center - iw + bt * 0.85, u_center + iw - bt * 0.85, 0.028, 0.010, z_center - bt * 0.45, z_center + bt * 0.45, mats["plaster"])
    fbox("iL", u_center - iw, u_center - iw + bt * 0.85, 0.028, 0.010, z_center - mh * 0.62, z_center + mh * 0.62, mats["plaster"])
    fbox("iR", u_center + iw - bt * 0.85, u_center + iw, 0.028, 0.010, z_center - mh * 0.62, z_center + mh * 0.62, mats["plaster"])


def place_normalized_sign(
    src_obj: bpy.types.Object,
    name: str,
    target_width: float,
    target_pos: tuple[float, float, float],
    rot_z_deg: float,
    col: bpy.types.Collection,
    mat: bpy.types.Material,
) -> bpy.types.Object:
    """Clone baked '相辉堂' calligraphy mesh into clean world coordinates, normalized & rotated."""
    mw = src_obj.matrix_world
    wpts = [mw @ v.co for v in src_obj.data.vertices]
    for p in wpts:
        p.z *= 0.50
    cx = 0.5 * (min(p.x for p in wpts) + max(p.x for p in wpts))
    cy = 0.5 * (min(p.y for p in wpts) + max(p.y for p in wpts))
    cz = 0.5 * (min(p.z for p in wpts) + max(p.z for p in wpts))
    cur_w = max(max(p.x for p in wpts) - min(p.x for p in wpts), 1e-4)
    sc = target_width / cur_w

    bm = bmesh.new()
    bm.from_mesh(src_obj.data)
    rot_m = Euler((0.0, 0.0, math.radians(rot_z_deg)), "XYZ").to_matrix()
    tvec = Vector(target_pos)
    for v in bm.verts:
        p = mw @ v.co
        p.z *= 0.50
        local = Vector(((p.x - cx) * sc, (p.y - cy) * sc, (p.z - cz) * sc))
        v.co = rot_m @ local + tvec
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))

    mesh = bpy.data.meshes.new(f"{name}_mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    apply_world_box_uv(mesh, 0.6, 0.6)
    obj = bpy.data.objects.new(name, mesh)
    obj["building_id"] = BID
    obj["building_name"] = BNAME
    obj["evidence"] = "v30_calligraphy_sign"
    col.objects.link(obj)
    return obj


def make_procedural_pbr(name: str, rgba: tuple[float, float, float, float], roughness: float, metallic: float = 0.0) -> bpy.types.Material:
    """Lightweight procedural PBR material (no external texture bloat)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def cool_plaster_material(mat: bpy.types.Material, tint: tuple[float, float, float, float]) -> None:
    """Shift existing warm cream lime-plaster slightly toward authentic cool light-grey pebbledash."""
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf:
        return
    inp = bsdf.inputs["Base Color"]
    if not inp.links:
        return
    src_socket = inp.links[0].from_socket
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    mix.inputs["B"].default_value = tint
    nt.links.new(src_socket, mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], inp)


def triangulate_ngons_all_29() -> int:
    """Triangulate >4-vert N-gons so glTF exporter never emits tangent calculation warnings."""
    count = 0
    for o in bpy.data.objects:
        if o.type != "MESH" or str(o.get("building_id", "")) != BID:
            continue
        if any(c.name == "00_CONTEXT" for c in o.users_collection):
            continue
        if any(len(p.vertices) > 4 for p in o.data.polygons):
            bm = bmesh.new()
            bm.from_mesh(o.data)
            ngons = [f for f in bm.faces if len(f.verts) > 4]
            bmesh.ops.triangulate(bm, faces=ngons)
            bm.to_mesh(o.data)
            bm.free()
            o.data.update()
            apply_world_box_uv(o.data, 1.5, 1.5)
            count += len(ngons)
    return count


def build_historic_south_hall(col: bpy.types.Collection, mats: dict[str, bpy.types.Material], src_sign: bpy.types.Object) -> None:
    """Build 01_HISTORIC_SOUTH_HALL with genuine reveals, Art-Deco windows, zigzagging stairs & sunken 歇山 roof."""
    # Interior backing core (strictly inset behind 0.18m reveals!)
    sbox("South hall - structural masonry core", -12.30, 12.30, -5.54, 5.56, 0.0, 4.30, mats["plaster_recess"], col, (3.0, 3.0))
    # North exterior wall (strictly inset inside E/W walls so zero corner overlap!)
    sbox("South hall - north wall", -12.34, 12.34, 5.56, 5.75, 0.0, 4.30, mats["plaster"], col, (2.5, 2.5))

    # --- A. SOUTH FACADE (Y = -5.75, Z = 0.48 .. 3.74) ---
    south_grooves = [
        (-11.35, -10.95, Z_PLINTH_SE, 3.74, 0.09),
        (10.95, 11.35, Z_PLINTH_SE, 3.74, 0.09),
        (-8.55, -8.15, Z_PLINTH_SE, 3.74, 0.09),
        (8.15, 8.55, Z_PLINTH_SE, 3.74, 0.09),
        (-4.85, -4.45, Z_PLINTH_SE, 3.74, 0.09),
        (4.45, 4.85, Z_PLINTH_SE, 3.74, 0.09),
        (-2.45, -2.05, Z_PLINTH_SE, 3.74, 0.09),
        (2.05, 2.45, Z_PLINTH_SE, 3.74, 0.09),
    ]
    win_xs = [-9.59, -7.34, -5.66, -3.45, 3.45, 5.66, 7.34, 9.59]
    win_ws = [1.38, 1.34, 1.34, 1.36, 1.36, 1.34, 1.34, 1.38]

    south_openings: list[tuple[float, float, float, float]] = []
    for cx, w in zip(win_xs, win_ws):
        south_openings.append((cx - w * 0.5, cx + w * 0.5, Z_WIN2F_BOT, Z_WIN2F_TOP))
        south_openings.append((cx - w * 0.5, cx + w * 0.5, Z_WIN1F_BOT, Z_WIN1F_TOP))
    south_openings.append((-1.88, -1.42, Z_WIN2F_BOT, Z_WIN2F_TOP))
    south_openings.append((1.42, 1.88, Z_WIN2F_BOT, Z_WIN2F_TOP))
    south_openings.append((-1.18, 1.18, Z_WIN2F_BOT, Z_WIN2F_TOP))
    south_openings.append((-0.82, 0.82, 0.00, 1.80))
    for vx in (10.58, 11.78, -11.78):
        south_openings.append((vx - 0.17, vx + 0.17, 0.56, 0.88))

    add_recessed_facade("South", "S", -5.75, -12.50, 12.50, 0.00, 3.74, south_openings, south_grooves, mats["plaster"], mats["conc"], col, 0.18)

    for dx in (-11.15, -8.35, -4.65, -2.25, 2.25, 4.65, 8.35, 11.15):
        add_tube_downpipe(f"South downpipe {dx:+.2f}", dx, -5.75, "S", 4.02, Z_PLINTH_SE, 0.0, -5.75, 0.055, True, mats["dark"], col)

    cols_2f = [0.19, 0.30, 0.70, 0.81]
    rows_2f = [0.12, 0.24, 0.36, 0.48, 0.57, 0.66, 0.77, 0.88]
    for i, (cx, w) in enumerate(zip(win_xs, win_ws)):
        build_grid_window(f"South 2F win {i}", "S", -5.75, 0.10, cx, w, Z_WIN2F_BOT, Z_WIN2F_TOP, cols_2f, rows_2f, {0, 3}, {3, 5}, mats, col, with_sill=True, sill_out=0.025)
        build_grid_window(f"South 1F win {i}", "S", -5.75, 0.10, cx, w, Z_WIN1F_BOT, Z_WIN1F_TOP, [0.25, 0.50, 0.75], [0.18, 0.36, 0.54, 0.72, 0.86], {0, 1, 2}, {3}, mats, col, with_sill=True, sill_out=0.035)

    for sx in (-1.65, 1.65):
        build_grid_window(f"South 2F sidelight {sx:+.1f}", "S", -5.75, 0.10, sx, 0.46, Z_WIN2F_BOT, Z_WIN2F_TOP, [], rows_2f, set(), {3, 5}, mats, col, with_sill=False)
    sbox("Center 2F glass", -1.16, 1.16, -5.62, -5.59, Z_WIN2F_BOT + 0.02, Z_WIN2F_TOP - 0.02, mats["glaze"], col, (0.8, 0.8))
    sbox("Center 2F frame L", -1.18, -1.13, -5.67, -5.61, Z_WIN2F_BOT, Z_WIN2F_TOP - 0.05, mats["red_join"], col)
    sbox("Center 2F frame R", 1.13, 1.18, -5.67, -5.61, Z_WIN2F_BOT, Z_WIN2F_TOP - 0.05, mats["red_join"], col)
    sbox("Center 2F frame T", -1.18, 1.18, -5.67, -5.61, Z_WIN2F_TOP - 0.05, Z_WIN2F_TOP, mats["red_join"], col)
    for vx in (-0.70, 0.70):
        sbox(f"Center 2F stile {vx:+.2f}", vx - 0.03, vx + 0.03, -5.67, -5.61, Z_WIN2F_BOT, Z_WIN2F_TOP - 0.05, mats["red_join"], col)
    for vx in (-0.94, 0.94):
        sbox(f"Center 2F sub {vx:+.2f}", vx - 0.015, vx + 0.015, -5.65, -5.61, Z_WIN2F_BOT, Z_WIN2F_TOP - 0.05, mats["red_join"], col)
    sbox("Center 2F transom bar mid", -1.13, 1.13, -5.67, -5.61, 3.04, 3.10, mats["red_join"], col)
    sbox("Center 2F transom bar up", -1.13, 1.13, -5.67, -5.61, 3.35, 3.41, mats["red_join"], col)
    for sgn in (-1.0, 1.0):
        lx0, lx1 = (-0.67, -0.015) if sgn < 0 else (0.015, 0.67)
        sbox(f"Center 2F door leaf {sgn:+.0f}", lx0, lx1, -5.655, -5.62, Z_WIN2F_BOT, 2.82, mats["red_join"], col, (0.5, 0.5))
        cx_l = 0.5 * (lx0 + lx1)
        sbox(f"Center 2F door stile O {sgn:+.0f}", lx0, lx0 + 0.07, -5.67, -5.64, Z_WIN2F_BOT, 3.00, mats["red_join"], col)
        sbox(f"Center 2F door stile I {sgn:+.0f}", lx1 - 0.07, lx1, -5.67, -5.64, Z_WIN2F_BOT, 3.00, mats["red_join"], col)
        sbox(f"Center 2F door rail T {sgn:+.0f}", lx0, lx1, -5.67, -5.64, 3.00, 3.04, mats["red_join"], col)
        sbox(f"Center 2F door rail M {sgn:+.0f}", lx0 + 0.07, lx1 - 0.07, -5.67, -5.64, 2.80, 2.84, mats["red_join"], col)
        for bx in (-0.16, 0.0, 0.16):
            sbox(f"Center 2F door bead {sgn:+.0f} {bx:.2f}", cx_l + bx - 0.01, cx_l + bx + 0.01, -5.668, -5.652, Z_WIN2F_BOT + 0.05, 2.79, mats["red_join"], col)
        hx = -0.07 if sgn < 0 else 0.07
        sbox(f"Center 2F door handle {sgn:+.0f}", hx - 0.012, hx + 0.012, -5.69, -5.665, 2.62, 2.74, mats["gold"], col)
        sbox(f"Center 2F tr col {sgn:+.0f}", cx_l - 0.015, cx_l + 0.015, -5.65, -5.61, 3.10, Z_WIN2F_TOP - 0.05, mats["red_join"], col)
    sbox("Center 2F door mid split", -0.015, 0.015, -5.67, -5.61, Z_WIN2F_BOT, Z_WIN2F_TOP - 0.05, mats["red_join"], col)
    for rz in (2.37, 2.52, 2.67, 2.82, 2.97, 3.22, 3.53):
        if rz > 3.04:
            sbox(f"Center 2F tr row {rz:.2f}", -1.13, 1.13, -5.65, -5.61, rz - 0.012, rz + 0.012, mats["red_join"], col)
        else:
            sbox(f"Center 2F sl L row {rz:.2f}", -1.13, -0.73, -5.65, -5.61, rz - 0.012, rz + 0.012, mats["red_join"], col)
            sbox(f"Center 2F sl R row {rz:.2f}", 0.73, 1.13, -5.65, -5.61, rz - 0.012, rz + 0.012, mats["red_join"], col)

    # Central 1F vestibule interior double doors (Z=0.04..1.80)
    sbox("Center 1F door glass", -0.78, 0.78, -5.60, -5.56, 0.04, 1.78, mats["glaze"], col)
    for sx in (-0.79, -0.40, 0.0, 0.40, 0.79):
        sbox(f"Center 1F door bar {sx:+.2f}", sx - 0.025, sx + 0.025, -5.63, -5.59, 0.04, 1.80, mats["red_join"], col)
    for sz in (0.06, 0.56, 1.32, 1.78):
        sbox(f"Center 1F door rail {sz:.2f}", -0.80, 0.80, -5.635, -5.585, sz - 0.02, sz + 0.02, mats["red_join"], col)

    # --- B. EAST SIDE FACADE (X = +12.50, Z = 0.00 .. 3.74; trimmed cleanly back from Y=-5.75 corners) ---
    east_twin_ys = (-4.82, -3.98, 3.98, 4.82)
    east_openings: list[tuple[float, float, float, float]] = [
        (-2.14, -1.16, 2.66, 3.60),
        (-0.49, 0.49, 2.66, 3.60),
        (1.16, 2.14, 2.66, 3.60),
    ]
    east_grooves: list[tuple[float, float, float, float, float]] = []
    for ty in east_twin_ys:
        east_grooves.append((ty - 0.19, ty + 0.19, Z_PLINTH_SE, 3.62, 0.09))
        for tz0, tz1 in ((0.76, 1.38), (1.84, 2.46), (2.94, 3.60)):
            east_openings.append((ty - 0.18, ty + 0.18, tz0, tz1))
    add_recessed_facade("East", "E", 12.50, -5.749, 5.749, 0.00, 3.74, east_openings, east_grooves, mats["plaster"], mats["plaster"], col, 0.16)

    for uy in (-1.65, 0.0, 1.65):
        build_grid_window(f"East upper win {uy:+.2f}", "E", 12.50, 0.10, uy, 0.98, 2.66, 3.60, [0.25, 0.50, 0.75], [0.20, 0.40, 0.60, 0.80], {1}, {2}, mats, col, with_sill=False)

    for ty in east_twin_ys:
        for ti, (tz0, tz1) in enumerate(((0.76, 1.38), (1.84, 2.46), (2.94, 3.60))):
            build_grid_window(f"East corner win {ty:+.2f} t{ti}", "E", 12.50, 0.11, ty, 0.36, tz0, tz1, [0.50], [0.33, 0.67], set(), set(), mats, col, with_sill=False)
        for sz0, sz1 in ((Z_PLINTH_SE, 0.76), (1.38, 1.84), (2.46, 2.94)):
            sbox(f"East flute sill {ty:+.2f} {sz1:.2f}", 12.40, 12.49, ty - 0.19, ty + 0.19, sz1 - 0.03, sz1, mats["conc"], col)
            for ry in (-0.11, -0.04, 0.04, 0.11):
                sbox(f"East flute rib {ty:+.2f} {sz0:.2f} {ry:+.2f}", 12.40, 12.435, ty + ry - 0.015, ty + ry + 0.015, sz0 + 0.01, sz1 - 0.03, mats["conc"], col)
    for py in (-4.40, 4.40):
        add_tube_downpipe(f"East downpipe {py:+.2f}", 12.50, py, "E", 4.02, Z_PLINTH_SE, 0.0, 12.50, 0.055, False, mats["dark"], col)
    sbox("East horizontal splitline S", 12.498, 12.52, -3.75, -2.35, 2.49, 2.51, mats["seam"], col)
    sbox("East horizontal splitline N", 12.498, 12.52, 2.35, 3.75, 2.49, 2.51, mats["seam"], col)

    # Projecting East Flat Portal (X = 12.50 .. 13.06, Y = -2.35 .. +2.35, Z = 0.14 .. 2.42) — zero coplanar overlap on S/N cheeks!
    sbox("East portal step 1", 12.50, 13.38, -2.38, 2.38, 0.00, 0.07, mats["conc"], col, (1.5, 1.5))
    sbox("East portal step 2", 12.50, 13.22, -2.36, 2.36, 0.07, 0.14, mats["conc"], col, (1.5, 1.5))
    # Front face Y in [-2.25, +2.25] + strict non-overlapping E/W cheeks at Y = ±2.35..±2.25
    add_recessed_facade("EastPortal", "E", 13.06, -2.25, 2.25, 0.14, 2.40, [(-0.78, 0.78, 0.14, 1.72), (-1.24, -1.04, 0.14, 1.72), (1.04, 1.24, 0.14, 1.72)], [], mats["plaster"], mats["conc"], col, 0.18)
    sbox("East portal side S", 12.51, 13.06, -2.35, -2.25, 0.14, 2.40, mats["plaster"], col, (1.0, 1.0))
    sbox("East portal side N", 12.51, 13.06, 2.25, 2.35, 0.14, 2.40, mats["plaster"], col, (1.0, 1.0))
    sbox("East portal back slab", 12.51, 12.88, -2.25, 2.25, 0.14, 2.40, mats["plaster"], col, (2.0, 2.0))
    sbox("East portal cornice 1", 12.51, 13.12, -2.39, 2.39, 2.40, 2.48, mats["conc"], col, (1.5, 1.5))
    sbox("East portal cornice 2", 12.51, 13.18, -2.43, 2.43, 2.48, 2.55, mats["conc"], col, (1.5, 1.5))

    sbox("East portal transom glass", 12.88, 12.91, -0.76, 0.76, 1.28, 1.70, mats["glaze"], col)
    for sgn in (-1.0, 1.0):
        dy0, dy1 = (-0.75, -0.015) if sgn < 0 else (0.015, 0.75)
        sbox(f"East door leaf {sgn:+.0f}", 12.90, 12.94, dy0, dy1, 0.14, 1.24, mats["red_join"], col, (0.6, 0.6))
        cy_l = 0.5 * (dy0 + dy1)
        for ry in (dy0 + 0.04, cy_l - 0.02, dy1 - 0.04):
            sbox(f"East door trim {sgn:+.0f} {ry:.2f}", 12.93, 12.955, ry - 0.025, ry + 0.025, 0.15, 1.24, mats["red_join"], col)
        for k in range(3):
            my = dy0 + (k + 1) * (dy1 - dy0) / 4.0
            sbox(f"East tr vbar {sgn:+.0f} {k}", 12.91, 12.94, my - 0.012, my + 0.012, 1.30, 1.70, mats["red_join"], col)
        hy = -0.08 if sgn < 0 else 0.08
        sbox(f"East door handle {sgn:+.0f}", 12.95, 12.975, hy - 0.012, hy + 0.012, 0.66, 0.82, mats["gold"], col)
        sy = sgn * 1.14
        build_grid_window(f"East slit {sgn:+.0f}", "E", 13.06, 0.14, sy, 0.20, 0.14, 1.70, [], [0.55], set(), set(), mats, col, with_sill=False)
        sbox(f"East slit lamp {sgn:+.0f}", 12.95, 13.02, sy - 0.045, sy + 0.045, 1.56, 1.63, mats["dark"], col)
        sbox(f"East bollard {sgn:+.0f}", 13.01, 13.07, sgn * 0.90 - 0.025, sgn * 0.90 + 0.025, 0.14, 0.42, mats["conc"], col)
    sbox("East door transom bar", 12.91, 12.96, -0.78, 0.78, 1.24, 1.30, mats["red_join"], col)
    sbox("East tr mid hbar", 12.91, 12.94, -0.76, 0.76, 1.49, 1.515, mats["red_join"], col)
    sbox("East door center post", 12.91, 12.96, -0.015, 0.015, 0.14, 1.72, mats["red_join"], col)
    # Cloned 3D '相辉堂' calligraphy cleanly separated above doorway + crisp signature below '堂'
    place_normalized_sign(src_sign, "East portal - 相辉堂 sign", 1.54, (13.08, 0.0, 2.09), 90.0, col, mats["gold"])
    sbox("East portal sub-signature", 13.065, 13.095, 0.46, 0.84, 1.78, 1.84, mats["gold"], col, (0.4, 0.4))

    # --- C. WEST SIDE WALL (X = -12.50, Z = 0.00 .. 3.74) ---
    west_1f_ys = [-4.25, -2.12, 0.00, 2.12, 4.25]
    west_2f_ys = [-4.25, 4.25]
    west_openings: list[tuple[float, float, float, float]] = []
    for wy in west_1f_ys:
        west_openings.append((wy - 0.52, wy + 0.52, 0.56, 1.84))
    for wy in west_2f_ys:
        west_openings.append((wy - 0.52, wy + 0.52, 2.66, 3.60))
    add_recessed_facade("West", "W", -12.50, -5.749, 5.749, 0.00, 3.74, west_openings, [], mats["plaster"], mats["conc"], col, 0.16)

    for i, wy in enumerate(west_1f_ys):
        is_louver = (i == 3)
        build_grid_window(f"West 1F win {i}", "W", -12.50, 0.10, wy, 1.04, 0.56, 1.84, [0.33, 0.67], [0.22, 0.44, 0.66, 0.84], {0, 1}, {2}, mats, col, with_sill=True, sill_out=0.055, louver_rows=14 if is_louver else 0)
    for i, wy in enumerate(west_2f_ys):
        build_grid_window(f"West 2F win {i}", "W", -12.50, 0.10, wy, 1.04, 2.66, 3.60, [0.33, 0.67], [0.33, 0.62], {0, 1}, {1}, mats, col, with_sill=True, sill_out=0.045)

    sbox("West horizontal splitline", -12.52, -12.498, -5.74, 5.74, 2.52, 2.545, mats["seam"], col)
    for py in (-3.18, 3.18):
        add_tube_downpipe(f"West downpipe {py:+.2f}", -12.50, py, "W", 4.02, Z_PLINTH_W, 0.0, -12.50, 0.065, False, mats["dark"], col)
    sbox("West trench floor", -12.96, -12.565, -5.80, 5.80, 0.0, 0.045, mats["conc"], col, (1.5, 1.5))
    for k in range(25):
        sy = -5.60 + k * 0.46
        sbox(f"West trench joint {k}", -12.965, -12.57, sy - 0.008, sy + 0.008, 0.042, 0.05, mats["seam"], col)
    sbox("West AC inner condenser", -13.92, -13.06, 1.48, 2.92, 0.0, 0.86, mats["panel"], col, (1.0, 1.0))
    for k in range(13):
        py = 1.28 + k * 0.155
        sbox(f"West AC slat W {k}", -14.10, -14.04, py - 0.028, py + 0.028, 0.0, 1.04, mats["dark"], col)
    for k in range(1, 6):
        px = -14.04 + k * 0.165
        sbox(f"West AC slat S {k}", px - 0.025, px + 0.025, 1.25, 1.31, 0.0, 1.04, mats["dark"], col)
        sbox(f"West AC slat N {k}", px - 0.025, px + 0.025, 3.09, 3.15, 0.0, 1.04, mats["dark"], col)
    sbox("West AC rail T W", -14.11, -14.03, 1.24, 3.16, 0.86, 0.92, mats["dark"], col)
    sbox("West AC rail B W", -14.11, -14.03, 1.24, 3.16, 0.16, 0.22, mats["dark"], col)
    sbox("West AC rail T S", -14.03, -12.95, 1.24, 1.32, 0.86, 0.92, mats["dark"], col)
    sbox("West AC rail T N", -14.03, -12.95, 3.08, 3.16, 0.86, 0.92, mats["dark"], col)
    sbox("West AC pipe bridge", -13.15, -12.565, 1.98, 2.26, 0.34, 0.44, mats["dark"], col)

    # --- D. PERIMETER PLINTH, ARCHITRAVE, CORNICE & CRIMSON EAVES (strictly abutted corners, ZERO overlap!) ---
    sbox("South plinth L", -12.50, -0.82, -5.805, -5.75, 0.0, Z_PLINTH_SE, mats["conc"], col, (1.5, 1.5))
    sbox("South plinth R", 0.82, 12.50, -5.805, -5.75, 0.0, Z_PLINTH_SE, mats["conc"], col, (1.5, 1.5))
    sbox("East plinth", 12.50, 12.555, -5.805, 5.805, 0.0, Z_PLINTH_SE, mats["conc"], col, (1.5, 1.5))
    sbox("West plinth", -12.565, -12.50, -5.805, 5.805, 0.0, Z_PLINTH_W, mats["conc"], col, (1.5, 1.5))
    for wy in (-4.4, -2.2, 0.0, 2.2, 4.4):
        sbox(f"West plinth joint {wy:+.1f}", -12.575, -12.56, wy - 0.01, wy + 0.01, 0.0, Z_PLINTH_W, mats["seam"], col)

    # Architrave band (Z = 3.74 .. 4.02, proud 0.04m with mitered clean abutment!)
    sbox("Architrave S", -12.54, 12.54, -5.79, -5.56, 3.74, 4.02, mats["plaster"], col, (2.5, 2.5))
    sbox("Architrave N", -12.54, 12.54, 5.56, 5.79, 3.74, 4.02, mats["plaster"], col, (2.5, 2.5))
    sbox("Architrave W", -12.54, -12.34, -5.56, 5.56, 3.74, 4.02, mats["plaster"], col, (2.5, 2.5))
    sbox("Architrave E", 12.34, 12.54, -5.56, 5.56, 3.74, 4.02, mats["plaster"], col, (2.5, 2.5))

    # Stepped cornice (non-overlapping E/W spanning between S/N inner faces!)
    for step_i, (z0, z1, out) in enumerate(((4.02, 4.14, 0.11), (4.14, 4.26, 0.19))):
        yc = 5.75 + out
        xc = 12.50 + out
        sbox(f"Cornice S {step_i}", -xc, xc, -yc, -5.60, z0, z1, mats["plaster"], col, (2.0, 2.0))
        sbox(f"Cornice N {step_i}", -xc, xc, 5.60, yc, z0, z1, mats["plaster"], col, (2.0, 2.0))
        sbox(f"Cornice W {step_i}", -xc, -12.34, -5.60, 5.60, z0, z1, mats["plaster"], col, (2.0, 2.0))
        sbox(f"Cornice E {step_i}", 12.34, xc, -5.60, 5.60, z0, z1, mats["plaster"], col, (2.0, 2.0))

    # Deep crimson roof eave fascia (Z=4.26..4.34) & non-overlapping gutters underneath (Z=4.19..4.26)
    sbox("Red fascia S", -12.76, 12.76, -6.01, -5.92, 4.26, 4.35, mats["red_eave"], col, (1.0, 1.0))
    sbox("Red fascia N", -12.76, 12.76, 5.92, 6.01, 4.26, 4.35, mats["red_eave"], col, (1.0, 1.0))
    sbox("Red fascia W", -12.76, -12.66, -5.92, 5.92, 4.26, 4.35, mats["red_eave"], col, (1.0, 1.0))
    sbox("Red fascia E", 12.66, 12.76, -5.92, 5.92, 4.26, 4.35, mats["red_eave"], col, (1.0, 1.0))
    sbox("Roof gutter S", -12.75, 12.75, -6.03, -5.95, 4.19, 4.26, mats["dark"], col)
    sbox("Roof gutter N", -12.75, 12.75, 5.95, 6.03, 4.19, 4.26, mats["dark"], col)
    sbox("Roof gutter W", -12.77, -12.69, -5.95, 5.95, 4.19, 4.26, mats["dark"], col)
    sbox("Roof gutter E", 12.69, 12.77, -5.95, 5.95, 4.19, 4.26, mats["dark"], col)

    # --- E. SYMMETRIC ROOF (BOTH WEST & EAST = TALL SUNKEN DUTCH-GABLET 歇山顶) ---
    xe, ye, ze = 12.74, 5.99, Z_ROOF_EAVE
    yg = 4.65
    s_slope = (Z_ROOF_RIDGE - Z_ROOF_EAVE) / ye
    zg = Z_ROOF_EAVE + (ye - yg) * s_slope  # ~4.9544m -> triangle height ~2.166m
    zg_in = zg - 0.06
    z_ridge_in = Z_ROOF_RIDGE - 0.06
    xv = 11.95     # East/West overhanging verge edge (outward)
    xw = 11.45     # East/West sunken vertical white plaster triangle plane
    xr = 11.82     # East/West ridge overhanging verge tip |X|
    # Closed 16-vertex 2-manifold symmetric Dutch-gablet roof (0.06m overhang soffit separation):
    roof_verts = [
        (-xe, -ye, ze),                   # 0: SW eave
        (xe, -ye, ze),                    # 1: SE eave
        (xe, ye, ze),                     # 2: NE eave
        (-xe, ye, ze),                    # 3: NW eave
        (-xr, 0.0, Z_ROOF_RIDGE),         # 4: W ridge verge tip
        (xr, 0.0, Z_ROOF_RIDGE),          # 5: E ridge verge tip
        (xv, -yg, zg),                    # 6: E-S overhanging verge corner
        (xv, yg, zg),                     # 7: E-N overhanging verge corner
        (xw, -yg, zg_in),                 # 8: E-S inner hip base behind plaster triangle
        (xw, yg, zg_in),                  # 9: E-N inner hip base behind plaster triangle
        (xw, 0.0, z_ridge_in),            # 10: E inner ridge behind plaster triangle
        (-xv, -yg, zg),                   # 11: W-S overhanging verge corner
        (-xv, yg, zg),                    # 12: W-N overhanging verge corner
        (-xw, -yg, zg_in),                # 13: W-S inner hip base behind plaster triangle
        (-xw, yg, zg_in),                 # 14: W-N inner hip base behind plaster triangle
        (-xw, 0.0, z_ridge_in),           # 15: W inner ridge behind plaster triangle
    ]
    roof_faces = [
        (0, 1, 6, 11), (11, 6, 5, 4),     # South main tiled slope
        (2, 3, 12, 7), (7, 12, 4, 5),     # North main tiled slope
        (1, 2, 9, 8),                     # East lower hip skirt up to inner wall base
        (1, 8, 6), (2, 7, 9),             # SE & NE eave-to-gablet corner transitions
        (5, 6, 8), (5, 8, 10),            # East-South overhang soffit
        (7, 5, 10), (7, 10, 9),           # East-North overhang soffit
        (8, 9, 10),                       # Inner East vertical closure behind plaster gablet
        (13, 14, 3, 0),                   # West lower hip skirt up to inner wall base
        (11, 13, 0), (14, 12, 3),         # SW & NW eave-to-gablet corner transitions
        (13, 11, 4), (15, 13, 4),         # West-South overhang soffit
        (15, 4, 12), (14, 15, 12),        # West-North overhang soffit
        (15, 14, 13),                     # Inner West vertical closure behind plaster gablet
        (3, 2, 1, 0),                     # Watertight bottom roof soffit
    ]
    make_mesh_obj("South hall - Symmetric tiled roof", roof_verts, roof_faces, mats["roof"], col, BID, BNAME, (1.3, 1.3))

    make_beam("Main roof ridge beam", (-xr - 0.04, 0.0, Z_ROOF_RIDGE + 0.035), (xr + 0.04, 0.0, Z_ROOF_RIDGE + 0.035), 0.11, 0.055, mats["roof"], col, BID, BNAME)
    for x_sgn in (-1, 1):
        tag = f"{x_sgn:+d}"
        make_beam(f"Hip ridge S {tag}", (x_sgn * xe, -ye, ze + 0.025), (x_sgn * xw, -yg, zg_in + 0.025), 0.08, 0.045, mats["roof"], col, BID, BNAME)
        make_beam(f"Hip ridge N {tag}", (x_sgn * xe, ye, ze + 0.025), (x_sgn * xw, yg, zg_in + 0.025), 0.08, 0.045, mats["roof"], col, BID, BNAME)

        gv_out = x_sgn * (xw + 0.04)
        gv_in = x_sgn * (xw - 0.15)
        gv_pts = [
            (gv_out, -yg, zg - 0.04), (gv_out, yg, zg - 0.04), (gv_out, 0.0, Z_ROOF_RIDGE - 0.04),
            (gv_in, -yg, zg - 0.04), (gv_in, yg, zg - 0.04), (gv_in, 0.0, Z_ROOF_RIDGE - 0.04),
        ]
        gv_fcs = [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)]
        if x_sgn < 0:
            gv_fcs = [tuple(reversed(f)) for f in gv_fcs]
        make_mesh_obj(f"Gablet plaster triangle {tag}", gv_pts, gv_fcs, mats["plaster"], col, BID, BNAME, (1.5, 1.5))

        for y_sgn in (-1.0, 1.0):
            ap_pts = [
                (x_sgn * xw, y_sgn * yg, zg - 0.16), (x_sgn * xr, 0.0, Z_ROOF_RIDGE - 0.16),
                (x_sgn * xv, y_sgn * (yg + 0.04), zg - 0.16), (x_sgn * (xv - 0.04), 0.0, Z_ROOF_RIDGE - 0.16),
                (x_sgn * xw, y_sgn * yg, zg - 0.07), (x_sgn * xr, 0.0, Z_ROOF_RIDGE - 0.07),
                (x_sgn * xv, y_sgn * (yg + 0.04), zg - 0.07), (x_sgn * (xv - 0.04), 0.0, Z_ROOF_RIDGE - 0.07),
            ]
            ap_fcs = [(4, 5, 7, 6), (0, 2, 3, 1), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
            if x_sgn < 0:
                ap_fcs = [tuple(reversed(f)) for f in ap_fcs]
            make_mesh_obj(f"Gablet verge apron {tag} {y_sgn:+.0f}", ap_pts, ap_fcs, mats["conc"], col, BID, BNAME, (1.0, 1.0))

        add_gable_rake_pair(f"Gablet crimson rake {tag}", "X", x_sgn * xv, yg + 0.04, 0.048, zg - 0.15, Z_ROOF_RIDGE - 0.13, 0.14, mats["red_eave"], col)
        add_gable_rake_pair(f"Gablet scroll trim {tag}", "X", x_sgn * (xv + 0.025), yg + 0.02, 0.028, zg - 0.02, Z_ROOF_RIDGE - 0.01, 0.055, mats["conc"], col)
        sbox(f"Gablet finial {tag}", *sorted((x_sgn * (xv - 0.05), x_sgn * (xv + 0.05))), -0.05, 0.05, Z_ROOF_RIDGE + 0.05, Z_ROOF_RIDGE + 0.20, mats["roof"], col)

        # Pentagonal (triangular-topped) 2-bay crimson louver centered inside sunken gablet
        hw_l = 1.15
        z_lbot = zg + 0.08
        z_lsh = z_lbot + 0.62
        z_lpk = z_lsh + hw_l * s_slope
        xb_l = x_sgn * (xw + 0.03)
        xf_l = x_sgn * (xw + 0.065)
        lp_verts = [
            (xf_l, -1.13, z_lbot), (xf_l, 1.13, z_lbot), (xf_l, 1.13, z_lsh), (xf_l, 0.0, z_lpk), (xf_l, -1.13, z_lsh),
            (xb_l, -1.13, z_lbot), (xb_l, 1.13, z_lbot), (xb_l, 1.13, z_lsh), (xb_l, 0.0, z_lpk), (xb_l, -1.13, z_lsh),
        ]
        lp_faces = [
            (0, 1, 2, 4), (4, 2, 3),
            (9, 7, 6, 5), (8, 7, 9),
            (0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0),
        ]
        if x_sgn < 0:
            lp_faces = [tuple(reversed(f)) for f in lp_faces]
        make_mesh_obj(f"Gablet louver {tag} back", lp_verts, lp_faces, mats["dark"], col, BID, BNAME, (1.0, 1.0))
        lx0, lx1 = sorted((gv_out, x_sgn * (xw + 0.115)))
        sbox(f"Gablet louver {tag} sill", lx0, lx1, -hw_l - 0.03, hw_l + 0.03, z_lbot - 0.05, z_lbot + 0.02, mats["red_join"], col)
        sbox(f"Gablet louver {tag} jamb L", lx0, lx1, -hw_l - 0.03, -hw_l + 0.04, z_lbot + 0.02, z_lsh, mats["red_join"], col)
        sbox(f"Gablet louver {tag} jamb R", lx0, lx1, hw_l - 0.04, hw_l + 0.03, z_lbot + 0.02, z_lsh, mats["red_join"], col)
        x_rk = x_sgn * (xw + 0.078)
        make_beam(f"Gablet louver {tag} rake L", (x_rk, -hw_l - 0.02, z_lsh), (x_rk, 0.0, z_lpk), 0.075, 0.065, mats["red_join"], col, BID, BNAME)
        make_beam(f"Gablet louver {tag} rake R", (x_rk, hw_l + 0.02, z_lsh), (x_rk, 0.0, z_lpk), 0.075, 0.065, mats["red_join"], col, BID, BNAME)
        sbox(f"Gablet louver {tag} midpost", lx0, lx1, -0.045, 0.045, z_lbot + 0.02, z_lpk - 0.04, mats["red_join"], col)
        n_slats = 10
        z_sl0, z_sl1 = z_lbot + 0.08, z_lpk - 0.10
        sl0, sl1 = sorted((x_sgn * (xw + 0.055), x_sgn * (xw + 0.108)))
        for si in range(n_slats):
            z_sl = z_sl0 + (z_sl1 - z_sl0) * si / (n_slats - 1)
            y_lim = min(1.10, (z_lpk - z_sl - 0.04) / s_slope)
            if y_lim > 0.085:
                sbox(f"Gablet louver {tag} slat L{si}", sl0, sl1, -y_lim, -0.045, z_sl - 0.016, z_sl + 0.016, mats["red_join"], col)
                sbox(f"Gablet louver {tag} slat R{si}", sl0, sl1, 0.045, y_lim, z_sl - 0.016, z_sl + 0.016, mats["red_join"], col)

    # --- F. SOUTH ZIGZAGGING EXTERIOR STAIRS, SPINE GABLE WALL & 2ND FLOOR PLATFORM ---
    # Calibrated against crop_xh_south_ortho.png, crop_xh_centerdoor_1to1.png & crop_xh_elev_south_profile.png:
    # 2F balcony coping sits right at Z=2.24m (flush with 2F center door threshold, exposing entire crimson doors!)
    Z_PLAT = 1.78
    Z_PLAT_PARAPET = 2.24
    Z_MID = 0.92
    Z_BASTION_TOP = 1.44
    Z_SPINE_CREST = 2.58
    Z_SPINE_OUTER_Z = Z_BASTION_TOP

    sbox("Stair vestibule ground slab", -0.96, 0.96, -7.56, -5.58, 0.0, 0.04, mats["conc"], col, (1.5, 1.5))
    sbox("2F platform floor slab", -2.32, 2.32, -6.70, -5.75, 1.64, Z_PLAT, mats["plaster"], col, (1.5, 1.5))
    sbox("2F platform outer pier L", -2.32, -2.04, -6.70, -6.40, 0.0, 1.64, mats["plaster"], col, (1.5, 1.5))
    sbox("2F platform outer pier R", 2.04, 2.32, -6.70, -6.40, 0.0, 1.64, mats["plaster"], col, (1.5, 1.5))
    sbox("Vestibule passage pier L", -1.06, -0.82, -7.36, -5.75, 0.0, 1.64, mats["plaster"], col, (1.5, 1.5))
    sbox("Vestibule passage pier R", 0.82, 1.06, -7.36, -5.75, 0.0, 1.64, mats["plaster"], col, (1.5, 1.5))

    # Non-overlapping 2F Balcony Parapet & coping + black lanterns
    for sgn in (-1.0, 1.0):
        px0, px1 = (-2.32, -2.16) if sgn < 0 else (2.16, 2.32)
        fx0, fx1 = (-2.16, -0.96) if sgn < 0 else (0.96, 2.16)
        sbox(f"2F parapet side {sgn:+.0f}", px0, px1, -6.70, -5.75, Z_PLAT, Z_PLAT_PARAPET, mats["plaster"], col, (1.5, 1.5))
        sbox(f"2F coping side {sgn:+.0f}", px0 - 0.025, px1 + 0.025, -6.725, -5.75, Z_PLAT_PARAPET, Z_PLAT_PARAPET + 0.055, mats["conc"], col)
        sbox(f"2F parapet front {sgn:+.0f}", fx0, fx1, -6.70, -6.54, Z_PLAT, Z_PLAT_PARAPET, mats["plaster"], col, (1.5, 1.5))
        sbox(f"2F coping front {sgn:+.0f}", fx0 - 0.02, fx1, -6.725, -6.515, Z_PLAT_PARAPET, Z_PLAT_PARAPET + 0.055, mats["conc"], col)
        sbox(f"2F lantern {sgn:+.0f}", sgn * 2.32 - 0.05, sgn * 2.32 + 0.05, -6.72, -6.62, 1.98, 2.12, mats["dark"], col)
    sbox("2F upper bridge landing", -1.00, 1.00, -7.32, -6.70, 1.64, Z_PLAT, mats["plaster"], col, (1.5, 1.5))

    # Spine wall ('相辉堂' Trapezoidal Wall, Y = -7.48 .. -7.32) — zero coplanar overlap
    yv0, yv1 = -7.48, -7.32
    sbox("Spine center lintel header", -0.82, 0.82, yv0, yv1, 1.80, Z_SPINE_CREST, mats["plaster"], col, (1.8, 1.8))
    for sgn in (-1.0, 1.0):
        xi, xo = (sgn * 0.82, sgn * 2.62)
        make_mesh_obj(
            f"Spine wing {sgn:+.0f}",
            [
                (xi, yv0, 0.0), (xo, yv0, 0.0), (xo, yv0, Z_SPINE_OUTER_Z), (xi, yv0, Z_SPINE_CREST),
                (xi, yv1, 0.0), (xo, yv1, 0.0), (xo, yv1, Z_SPINE_OUTER_Z), (xi, yv1, Z_SPINE_CREST),
            ],
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)],
            mats["plaster"], col, BID, BNAME, (1.8, 1.8),
        )
        make_beam(f"Spine wall handrail {sgn:+.0f}", (sgn * 2.55, yv0 - 0.035, 1.46), (sgn * 0.96, yv0 - 0.035, 0.54), 0.03, 0.03, mats["conc"], col, BID, BNAME)
    sbox("Spine portal trim L", -0.88, -0.81, yv0 - 0.02, yv0 + 0.06, 0.0, 1.80, mats["conc"], col)
    sbox("Spine portal trim R", 0.81, 0.88, yv0 - 0.02, yv0 + 0.06, 0.0, 1.80, mats["conc"], col)
    sbox("Spine portal trim T", -0.88, 0.88, yv0 - 0.02, yv0 + 0.06, 1.80, 1.87, mats["conc"], col)
    add_trapezoid_coping("Spine wall coping", 0.5 * (yv0 + yv1), 0.11, 0.84, 2.62, Z_SPINE_CREST, Z_SPINE_OUTER_Z, 0.060, mats["conc"], col)
    place_normalized_sign(src_sign, "Entrance - 相辉堂 sign", 1.12, (0.0, yv0 - 0.015, 2.22), 0.0, col, mats["gold"])

    # Outer Mid-Landing Bastions (|X| = 2.62 .. 3.58, Y = -8.28 .. -6.58) — STRICTLY INSET floor & NON-OVERLAPPING perimeter walls/plinths!
    for sgn in (-1.0, 1.0):
        # Strictly non-overlapping inner/outer X bounds
        if sgn > 0:
            x_in_b, x_wall_in, x_out_b = 2.62, 3.42, 3.58
        else:
            x_out_b, x_wall_in, x_in_b = -3.58, -3.42, -2.62
        # Floor deck strictly inside perimeter walls (Y=-8.12..-6.74, X inside x_wall_in)
        sbox(f"Mid-landing floor {sgn:+.0f}", x_in_b, x_wall_in, -8.12, -6.74, 0.0, Z_MID, mats["conc"], col, (1.5, 1.5))
        # Continuous outer side wall spans entire Y (-8.28 .. -6.58)
        sbox(f"Mid-landing wall side {sgn:+.0f}", x_wall_in, x_out_b, -8.28, -6.58, 0.20, Z_BASTION_TOP, mats["plaster"], col, (1.8, 1.8))
        # Front S wall & Back N wall span cleanly up to x_wall_in (NEVER enter side wall corner!)
        sbox(f"Mid-landing wall S {sgn:+.0f}", x_in_b, x_wall_in, -8.28, -8.12, 0.20, Z_BASTION_TOP, mats["plaster"], col, (1.8, 1.8))
        sbox(f"Mid-landing wall N {sgn:+.0f}", x_in_b, x_wall_in, -6.74, -6.58, 0.20, Z_BASTION_TOP, mats["plaster"], col, (1.8, 1.8))
        # Non-overlapping plinth bands at bottom (Z=0.0..0.20) on exterior faces only!
        sbox(f"Bastion plinth side {sgn:+.0f}", x_wall_in, x_out_b + (0.02 if sgn > 0 else -0.02), -8.30, -6.56, 0.0, 0.20, mats["conc"], col)
        sbox(f"Bastion plinth S {sgn:+.0f}", x_in_b, x_wall_in, -8.30, -8.12, 0.0, 0.20, mats["conc"], col)
        sbox(f"Bastion plinth N {sgn:+.0f}", x_in_b, x_wall_in, -6.74, -6.56, 0.0, 0.20, mats["conc"], col)
        # Non-overlapping concrete coping caps at Z=Z_BASTION_TOP..+0.055
        sbox(f"Mid-landing coping side {sgn:+.0f}", x_wall_in - (0.02 if sgn > 0 else -0.02), x_out_b + (0.025 if sgn > 0 else -0.025), -8.305, -6.555, Z_BASTION_TOP, Z_BASTION_TOP + 0.055, mats["conc"], col)
        sbox(f"Mid-landing coping S {sgn:+.0f}", x_in_b, x_wall_in - (0.02 if sgn > 0 else -0.02), -8.305, -8.095, Z_BASTION_TOP, Z_BASTION_TOP + 0.055, mats["conc"], col)
        sbox(f"Mid-landing coping N {sgn:+.0f}", x_in_b, x_wall_in - (0.02 if sgn > 0 else -0.02), -6.765, -6.555, Z_BASTION_TOP, Z_BASTION_TOP + 0.055, mats["conc"], col)
        # Proud geometric '回' fretwork screens on S & outer E/W faces
        add_hui_screen(f"Bastion hui S {sgn:+.0f}", "S", -8.28, sgn * 3.00, 0.82, 0.40, 0.40, mats, col)
        add_hui_screen(f"Bastion hui side {sgn:+.0f}", "E" if sgn > 0 else "W", x_out_b, -7.43, 0.82, 0.68, 0.34, mats, col)

    # Lower Stair Flights (inner->outer: |X| = 0.94 -> 2.62, Z = 0.00 -> Z_MID) & Sloped Balustrades
    n_low = 10
    for sgn in (-1.0, 1.0):
        dx = 1.68 / n_low
        dz = Z_MID / n_low
        for k in range(n_low):
            sx0 = sgn * (0.94 + k * dx)
            sx1 = sgn * (0.94 + (k + 1) * dx)
            sz_top = (k + 1) * dz
            sbox(f"Lower tread {sgn:+.0f} {k:02d}", sx0, sx1, -8.12, -7.48, max(0.0, sz_top - 0.22), sz_top, mats["conc"], col)
        # Front sloped balustrade ends strictly at |X|=2.62 so never enters Mid-landing wall S!
        xi, xo = (sgn * 1.06, sgn * 2.62)
        yi, yo = -8.28, -8.12
        make_mesh_obj(
            f"Lower balustrade {sgn:+.0f}",
            [
                (xi, yi, 0.20), (xo, yi, 0.20), (xo, yi, Z_BASTION_TOP), (xi, yi, 0.56),
                (xi, yo, 0.20), (xo, yo, 0.20), (xo, yo, Z_BASTION_TOP), (xi, yo, 0.56),
            ],
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)],
            mats["plaster"], col, BID, BNAME, (1.5, 1.5),
        )
        make_beam(f"Lower balustrade coping {sgn:+.0f}", (xi, 0.5 * (yi + yo), 0.58), (xo, 0.5 * (yi + yo), Z_BASTION_TOP + 0.025), 0.105, 0.030, mats["conc"], col, BID, BNAME)
        nx0, nx1 = (sgn * 0.90, sgn * 1.06)
        sbox(f"Lower newel post {sgn:+.0f}", nx0, nx1, -8.28, -8.12, 0.0, 0.58, mats["plaster"], col)
        sbox(f"Lower newel cap {sgn:+.0f}", min(nx0, nx1) - 0.025, max(nx0, nx1) + 0.025, -8.31, -8.09, 0.58, 0.635, mats["conc"], col)
        sbox(f"Lower balustrade plinth {sgn:+.0f}", xi, xo, -8.30, -8.12, 0.0, 0.20, mats["conc"], col)

    # Upper Stair Flights (outer->inner: |X| = 2.62 -> 0.96, Z = Z_MID -> Z_PLAT)
    n_up = 9
    for sgn in (-1.0, 1.0):
        dx = 1.66 / n_up
        dz = (Z_PLAT - Z_MID) / n_up
        for k in range(n_up):
            sx0 = sgn * (2.62 - k * dx)
            sx1 = sgn * (2.62 - (k + 1) * dx)
            sz_top = Z_MID + (k + 1) * dz
            sbox(f"Upper tread {sgn:+.0f} {k:02d}", sx0, sx1, -7.32, -6.70, max(0.0, sz_top - 0.24), sz_top, mats["conc"], col)
        xi, xo = (sgn * 0.96, sgn * 2.62)
        make_mesh_obj(
            f"Upper balustrade N {sgn:+.0f}",
            [
                (xi, -6.70, 1.64), (xo, -6.70, Z_MID), (xo, -6.70, Z_BASTION_TOP), (xi, -6.70, Z_PLAT_PARAPET),
                (xi, -6.58, 1.64), (xo, -6.58, Z_MID), (xo, -6.58, Z_BASTION_TOP), (xi, -6.58, Z_PLAT_PARAPET),
            ],
            [(0, 1, 2, 3), (7, 6, 5, 4), (0, 3, 7, 4), (1, 5, 6, 2), (0, 4, 5, 1), (3, 2, 6, 7)],
            mats["plaster"], col, BID, BNAME, (1.5, 1.5),
        )
        make_beam(f"Upper balustrade coping {sgn:+.0f}", (xo, -6.64, Z_BASTION_TOP + 0.025), (xi, -6.64, Z_PLAT_PARAPET + 0.025), 0.095, 0.028, mats["conc"], col, BID, BNAME)


def build_glass_link(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build 02_GLASS_LINK as a full-height (Z=0..4.30) skylit atrium connecting South Hall & Auditorium."""
    x0, x1 = -12.15, 12.15
    y0, y1 = 5.75, 8.10
    zh = 4.30
    sbox("Glass link - interior floor", x0, x1, y0, y1, 0.0, 0.06, mats["conc"], col, (2.0, 2.0))
    sbox("Glass link - glazed atrium core", x0, x1, y0, y1, 0.06, zh - 0.12, mats["glaze"], col, (2.0, 2.0))
    sbox("Glass link - roof skylight glass", x0, x1, y0, y1, zh - 0.12, zh - 0.04, mats["glaze"], col, (2.0, 2.0))
    for sgn in (-1.0, 1.0):
        xe = sgn * x1
        for gy in (5.80, 6.55, 7.30, 8.05):
            sbox(f"Glass link V-mullion {sgn:+.0f} {gy:.2f}", xe - 0.04, xe + 0.04, gy - 0.03, gy + 0.03, 0.0, zh, mats["panel"], col)
        for gz in (1.42, 2.18, 3.25, zh - 0.08):
            sbox(f"Glass link H-transom {sgn:+.0f} {gz:.2f}", xe - 0.045, xe + 0.045, y0, y1, gz - 0.03, gz + 0.03, mats["panel"], col)
        sbox(f"Glass link door frame {sgn:+.0f}", xe - 0.05, xe + 0.05, 6.53, 7.32, 0.0, 1.42, mats["dark"], col)
    for k in range(19):
        rx = -11.25 + k * 1.25
        sbox(f"Glass link roof rib {k:02d}", rx - 0.03, rx + 0.03, y0 - 0.02, y1 + 0.02, zh - 0.06, zh + 0.04, mats["panel"], col)
    sbox("Glass link roof purlin", x0 - 0.05, x1 + 0.05, 0.5 * (y0 + y1) - 0.04, 0.5 * (y0 + y1) + 0.04, zh - 0.05, zh + 0.03, mats["panel"], col)


def add_panel_grid_lines(
    prefix: str,
    face: str,
    coord: float,
    u0: float,
    u1: float,
    z0: float,
    z1: float,
    nu: int,
    nz: int,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
) -> None:
    """Thin proud architectural panel seams creating crisp anodized/ceramic curtain wall joints."""
    off = 0.012
    for i in range(1, nu):
        u = u0 + (u1 - u0) * i / nu
        if face in ("N", "S"):
            sbox(f"{prefix} v{i:02d}", u - 0.014, u + 0.014, coord - off, coord + off, z0, z1, mat, col)
        else:
            sbox(f"{prefix} v{i:02d}", coord - off, coord + off, u - 0.014, u + 0.014, z0, z1, mat, col)
    for j in range(1, nz):
        z = z0 + (z1 - z0) * j / nz
        if face in ("N", "S"):
            sbox(f"{prefix} h{j:02d}", u0, u1, coord - off, coord + off, z - 0.014, z + 0.014, mat, col)
        else:
            sbox(f"{prefix} h{j:02d}", coord - off, coord + off, u0, u1, z - 0.014, z + 0.014, mat, col)


def build_north_extension(col: bpy.types.Collection, mats: dict[str, bpy.types.Material]) -> None:
    """Build 03_NORTH_EXTENSION matching ArchDaily photos, bird-view aerial & CAD elevations (ZERO coplanar overlaps!)."""
    X_IN = 10.35
    X_OUT = 12.50
    Y_AUD0, Y_AUD1 = 8.10, 22.60
    Y_STG1 = 32.40
    Y_NE1 = 37.60
    Z_FIN = 2.95
    Z_AUD = 4.75
    Z_STG = 7.30

    # --- 1. Auditorium Mass & Recessed Flat Roof + 8 HVAC Units + L-Shaped Green Roof Terrace ---
    # Strictly stack core [0 .. Z_AUD-0.25] below parapet ring [Z_AUD-0.25 .. Z_AUD+0.05] & roof deck inset strictly inside parapet!
    Z_A_PAR0 = Z_AUD - 0.25
    Z_A_TOP = Z_AUD + 0.05
    sbox("North auditorium - core walls", -X_IN, X_IN, Y_AUD0, Y_AUD1, 0.0, Z_A_PAR0, mats["panel"], col, (3.0, 3.0))
    sbox("North auditorium roof deck", -X_IN + 0.24, X_IN - 0.24, Y_AUD0 + 0.24, Y_AUD1 - 0.24, Z_A_PAR0 - 0.08, Z_A_PAR0 + 0.06, mats["flat_roof"], col, (4.0, 4.0))
    # Non-overlapping parapet ring around [Z_A_PAR0 .. Z_A_TOP]
    sbox("North auditorium parapet W", -X_IN, -X_IN + 0.24, Y_AUD0, Y_AUD1, Z_A_PAR0, Z_A_TOP, mats["panel"], col)
    sbox("North auditorium parapet E", X_IN - 0.24, X_IN, Y_AUD0, Y_AUD1, Z_A_PAR0, Z_A_TOP, mats["panel"], col)
    sbox("North auditorium parapet S", -X_IN + 0.24, X_IN - 0.24, Y_AUD0, Y_AUD0 + 0.24, Z_A_PAR0, Z_A_TOP, mats["panel"], col)
    for sgn in (-1.0, 1.0):
        add_panel_grid_lines(f"Aud grid {sgn:+.0f}", "E" if sgn > 0 else "W", sgn * X_IN, Y_AUD0, Y_AUD1, 0.5, Z_A_TOP - 0.05, 11, 4, mats["seam"], col)

    # Continuous seamless L-shaped Green Planted Roof Terrace on West & North of Auditorium roof
    Z_AROOF = Z_A_PAR0 + 0.06
    # Outer L-curb perimeter (no seam across the L-junction!)
    sbox("Auditorium green curb W", -9.95, -9.75, 8.85, 22.15, Z_AROOF, Z_AROOF + 0.08, mats["conc"], col)
    sbox("Auditorium green curb S", -9.75, -6.55, 8.85, 9.05, Z_AROOF, Z_AROOF + 0.08, mats["conc"], col)
    sbox("Auditorium green curb E-lo", -6.75, -6.55, 9.05, 19.05, Z_AROOF, Z_AROOF + 0.08, mats["conc"], col)
    sbox("Auditorium green curb N", -9.75, -1.20, 21.95, 22.15, Z_AROOF, Z_AROOF + 0.08, mats["conc"], col)
    sbox("Auditorium green curb E-hi", -1.40, -1.20, 19.05, 21.95, Z_AROOF, Z_AROOF + 0.08, mats["conc"], col)
    sbox("Auditorium green curb N-in", -6.55, -1.40, 19.05, 19.25, Z_AROOF, Z_AROOF + 0.08, mats["conc"], col)
    sbox("Auditorium green terrace lawn W", -9.75, -6.75, 9.05, 21.95, Z_AROOF + 0.02, Z_AROOF + 0.12, mats["lawn"], col, (3.0, 3.0))
    sbox("Auditorium green terrace lawn N", -6.75, -1.40, 19.25, 21.95, Z_AROOF + 0.02, Z_AROOF + 0.12, mats["lawn"], col, (2.0, 2.0))

    # East Auditorium HVAC Bay: plinth + 2x4 = 8 chillers + fan grilles + galvanized manifold duct
    sbox("HVAC bay plinth", -0.60, 7.60, 10.60, 19.80, Z_AROOF, Z_AROOF + 0.08, mats["conc"], col, (2.0, 2.0))
    sbox("HVAC main duct spine", 1.80, 2.55, 11.20, 19.20, Z_AROOF + 0.08, Z_AROOF + 0.52, mats["panel_alu"], col, (2.0, 2.0))
    for col_x, dx_u in ((0.40, 1.25), (3.80, 1.25)):
        for k in range(4):
            uy = 11.95 + k * 2.15
            sbox(f"HVAC unit {col_x:.0f}_{k}", col_x - dx_u * 0.5, col_x + dx_u * 0.5, uy - 0.72, uy + 0.72, Z_AROOF + 0.08, Z_AROOF + 0.62, mats["panel_alu"], col, (1.0, 1.0))
            sbox(f"HVAC grille {col_x:.0f}_{k}", col_x - dx_u * 0.36, col_x + dx_u * 0.36, uy - 0.48, uy + 0.48, Z_AROOF + 0.62, Z_AROOF + 0.67, mats["dark"], col)
            b0, b1 = (col_x + 0.60, 1.85) if col_x < 2.0 else (2.50, col_x - 0.60)
            sbox(f"HVAC branch {col_x:.0f}_{k}", b0, b1, uy - 0.18, uy + 0.18, Z_AROOF + 0.14, Z_AROOF + 0.38, mats["panel_alu"], col)

    # --- 2. Stage Fly Tower (Strictly stacked non-overlapping two-tone + inset concrete flat roof!) ---
    Z_S_PAR0 = Z_STG - 0.25
    Z_S_TOP = Z_STG + 0.04
    sbox("Stage lower ceramic core", -X_IN, X_IN, Y_AUD1, Y_STG1, 0.0, Z_AUD - 0.02, mats["panel"], col, (3.0, 3.0))
    sbox("Stage mid reveal shadow", -X_IN + 0.02, X_IN - 0.02, Y_AUD1 + 0.02, Y_STG1 - 0.02, Z_AUD - 0.02, Z_AUD + 0.02, mats["seam"], col)
    sbox("Stage upper alu core", -X_IN, X_IN, Y_AUD1, Y_STG1, Z_AUD + 0.02, Z_S_PAR0, mats["panel_alu"], col, (3.0, 3.0))
    # Inset flat roof deck strictly inside parapets so outer surfaces never Z-fight!
    sbox("Stage flat roof deck", -X_IN + 0.25, X_IN - 0.25, Y_AUD1 + 0.25, Y_STG1 - 0.25, Z_S_PAR0 - 0.08, Z_S_PAR0 + 0.06, mats["flat_roof"], col, (4.0, 4.0))
    sbox("Stage parapet W", -X_IN, -X_IN + 0.25, Y_AUD1, Y_STG1, Z_S_PAR0, Z_S_TOP, mats["panel_alu"], col)
    sbox("Stage parapet E", X_IN - 0.25, X_IN, Y_AUD1, Y_STG1, Z_S_PAR0, Z_S_TOP, mats["panel_alu"], col)
    sbox("Stage parapet S", -X_IN + 0.25, X_IN - 0.25, Y_AUD1, Y_AUD1 + 0.25, Z_S_PAR0, Z_S_TOP, mats["panel_alu"], col)
    sbox("Stage parapet N", -X_IN + 0.25, X_IN - 0.25, Y_STG1 - 0.25, Y_STG1, Z_S_PAR0, Z_S_TOP, mats["panel_alu"], col)
    sbox("Stage roof E dark drain", X_IN - 0.58, X_IN - 0.25, Y_AUD1 + 0.25, Y_STG1 - 0.25, Z_S_PAR0 + 0.06, Z_S_PAR0 + 0.10, mats["dark"], col)

    for ftag, fdir, coord, u_a, u_b, nu in (
        ("StageN", "N", Y_STG1, -X_IN, X_IN, 16),
        ("StageS", "S", Y_AUD1, -X_IN, X_IN, 16),
        ("StageW", "W", -X_IN, Y_AUD1, Y_STG1, 8),
        ("StageE", "E", X_IN, Y_AUD1, Y_STG1, 8),
    ):
        add_panel_grid_lines(f"{ftag} lo", fdir, coord, u_a, u_b, 0.2, Z_AUD - 0.04, nu, 4, mats["seam"], col)
        add_panel_grid_lines(f"{ftag} hi", fdir, coord, u_a, u_b, Z_AUD + 0.04, Z_S_TOP - 0.03, nu, 3, mats["seam"], col)

    # --- 3. Perimeter Alternating Concrete Fin Colonnades, Courtyard Decks & Open Staircases (E & W) ---
    for sgn in (-1.0, 1.0):
        if sgn > 0:
            x_in_face, x_c0, x_c1, x_f0, x_f1 = X_IN, X_IN, X_OUT - 0.16, X_OUT - 0.16, X_OUT
            x_portal_in, x_portal_out = X_IN + 0.18, X_OUT
        else:
            x_in_face, x_c0, x_c1, x_f0, x_f1 = -X_IN, -X_OUT + 0.16, -X_IN, -X_OUT, -X_OUT + 0.16
            x_portal_out, x_portal_in = -X_OUT, -X_IN - 0.18

        sbox(f"Courtyard deck {sgn:+.0f}", x_c0, x_c1, Y_AUD0, Y_AUD1, 0.00, 0.04, mats["panel_alu"], col, (2.0, 2.0))

        # South-end solid concrete portal wall (Y = 8.10 .. 9.65, Z = 0..2.95) — NON-OVERLAPPING pier & header!
        if sgn > 0:
            sbox(f"Fin portal outer pier {sgn:+.0f}", x_c1 - 0.55, X_OUT, Y_AUD0, 9.65, 0.0, 2.12, mats["conc"], col, (1.5, 1.5))
            sbox(f"Fin portal inner pier {sgn:+.0f}", X_IN, X_IN + 0.22, Y_AUD0, 9.65, 0.0, 2.12, mats["conc"], col, (1.5, 1.5))
            sbox(f"Fin portal header {sgn:+.0f}", X_IN, X_OUT, Y_AUD0, 9.65, 2.12, Z_FIN, mats["conc"], col, (1.5, 1.5))
        else:
            sbox(f"Fin portal outer pier {sgn:+.0f}", -X_OUT, x_c0 + 0.55, Y_AUD0, 9.65, 0.0, 2.12, mats["conc"], col, (1.5, 1.5))
            sbox(f"Fin portal inner pier {sgn:+.0f}", -X_IN - 0.22, -X_IN, Y_AUD0, 9.65, 0.0, 2.12, mats["conc"], col, (1.5, 1.5))
            sbox(f"Fin portal header {sgn:+.0f}", -X_OUT, -X_IN, Y_AUD0, 9.65, 2.12, Z_FIN, mats["conc"], col, (1.5, 1.5))

        # Solid dado wall along perimeter (Y = 9.65 .. Y_STG1, Z = 0..0.64)
        sbox(f"Concrete dado {sgn:+.0f}", x_f0, x_f1, 9.65, Y_STG1, 0.0, 0.64, mats["conc"], col, (2.0, 2.0))

        # Alternating Tall (Z=2.95) & Intermediate (Z=1.92) Concrete Fins (non-overlapping with SideStage box!)
        y_f = 9.90
        idx = 0
        while y_f <= Y_STG1 - 0.15:
            tall = (idx % 2 == 0)
            z_top = Z_FIN if tall else 1.92
            fx_a, fx_b = (X_OUT - 0.28, X_OUT) if sgn > 0 else (-X_OUT, -X_OUT + 0.28)
            sbox(f"Concrete fin {sgn:+.0f} {idx:02d}", fx_a, fx_b, y_f - 0.08, y_f + 0.08, 0.64, z_top, mats["conc"], col, (1.0, 1.0))
            if tall and y_f < 16.5:
                sbox(f"Courtyard cross beam {sgn:+.0f} {idx:02d}", x_c0, x_c1, y_f - 0.075, y_f + 0.075, Z_FIN - 0.22, Z_FIN, mats["conc"], col, (1.5, 1.5))
            y_f += 0.52
            idx += 1

        # Open exterior courtyard concrete staircase + handrails
        x_st0, x_st1 = (x_c1 - 1.15, x_c1 - 0.22) if sgn > 0 else (x_c0 + 0.22, x_c0 + 1.15)
        for k in range(11):
            sy0 = 11.40 + k * 0.42
            sz1 = 0.18 + k * 0.16
            sbox(f"Courtyard stair {sgn:+.0f} {k:02d}", x_st0, x_st1, sy0, sy0 + 0.42, max(0.04, sz1 - 0.16), sz1, mats["conc"], col)
        sbox(f"Courtyard stair landing {sgn:+.0f}", x_st0, x_st1, 16.02, 17.65, 1.62, 1.78, mats["conc"], col)
        rx_rail = x_st0 + 0.04 if sgn > 0 else x_st1 - 0.04
        make_beam(f"Courtyard stair rail {sgn:+.0f}", (rx_rail, 11.40, 0.92), (rx_rail, 16.02, 2.52), 0.02, 0.02, mats["dark"], col, BID, BNAME)
        sbox(f"Courtyard stair rail top {sgn:+.0f}", rx_rail - 0.02, rx_rail + 0.02, 16.02, 17.65, 2.50, 2.54, mats["dark"], col)
        for p_k in range(5):
            py_post = 11.6 + p_k * 1.1
            pz_base = min(1.78, 0.22 + p_k * 0.40)
            sbox(f"Courtyard stair post {sgn:+.0f} {p_k}", rx_rail - 0.015, rx_rail + 0.015, py_post - 0.015, py_post + 0.015, pz_base, pz_base + 0.72, mats["dark"], col)

        # Flanking E & W Side Stage Wings (X strictly inset from ±X_OUT-0.28 outer fin zone so fins stand clean!)
        sx_a, sx_b = (X_IN, X_OUT - 0.28) if sgn > 0 else (-X_OUT + 0.28, -X_IN)
        sbox(f"Side stage box {sgn:+.0f}", sx_a, sx_b, Y_AUD1, Y_STG1, 0.0, Z_FIN - 0.25, mats["conc"], col, (2.0, 2.0))
        sp_in_a, sp_in_b = (sx_b - 0.20, sx_b) if sgn > 0 else (sx_a, sx_a + 0.20)
        sbox(f"Side stage parapet O {sgn:+.0f}", sp_in_a, sp_in_b, Y_AUD1, Y_STG1, Z_FIN - 0.25, Z_FIN, mats["conc"], col)
        sx_g0, sx_g1 = (sx_a, sx_b - 0.20) if sgn > 0 else (sx_a + 0.20, sx_b)
        sbox(f"Side stage parapet S {sgn:+.0f}", sx_g0, sx_g1, Y_AUD1, Y_AUD1 + 0.20, Z_FIN - 0.25, Z_FIN, mats["conc"], col)
        sbox(f"Side stage parapet N {sgn:+.0f}", sx_g0, sx_g1, Y_STG1 - 0.20, Y_STG1, Z_FIN - 0.25, Z_FIN, mats["conc"], col)
        sbox(f"Side stage green roof {sgn:+.0f}", sx_g0 + 0.05, sx_g1 - 0.05, Y_AUD1 + 0.20, Y_STG1 - 0.20, Z_FIN - 0.25, Z_FIN - 0.14, mats["lawn"], col, (2.5, 2.5))

    # --- 4. West Side-Stage North Unloading Platform, Stairs, Equipment Door & Rain Hood (Y = 32.40) ---
    sbox("West unload platform", -12.22, -10.45, Y_STG1, Y_STG1 + 0.72, 0.0, 0.56, mats["conc"], col, (1.5, 1.5))
    for k in range(3):
        sz = (k + 1) * 0.14
        sbox(f"West unload step {k}", -12.68 + k * 0.16, -12.22, Y_STG1, Y_STG1 + 0.72, 0.0, sz, mats["conc"], col)
    sbox("West equipment door", -12.00, -10.80, Y_STG1 - 0.02, Y_STG1 + 0.04, 0.56, 2.20, mats["dark"], col)
    sbox("West equipment hood", -12.16, -10.64, Y_STG1, Y_STG1 + 0.58, 2.26, 2.34, mats["panel_alu"], col)

    # --- 5. Authentic North-East Reception / VIP Wing (X = +4.20 .. +12.50, Y = 32.40 .. 37.60, Z = 0..2.95) ---
    X_NE0, X_NE1 = 4.20, X_OUT
    X_NE_WALL_E = X_NE1 - 0.28
    # Core volume inset cleanly inside E fins & N parapet
    sbox("NE reception core", X_NE0 + 0.90, X_NE_WALL_E, Y_STG1, Y_NE1 - 0.20, 0.0, Z_FIN - 0.22, mats["conc"], col, (2.5, 2.5))
    sbox("NE reception green roof", X_NE0 + 1.10, X_NE_WALL_E - 0.20, Y_STG1 + 0.15, Y_NE1 - 0.20, Z_FIN - 0.22, Z_FIN - 0.12, mats["lawn"], col, (2.5, 2.5))
    sbox("NE reception roof hatch pad", 7.80, 9.80, 34.00, 35.90, Z_FIN - 0.12, Z_FIN - 0.01, mats["conc"], col, (1.5, 1.5))
    # Non-overlapping parapets & concrete top beam
    sbox("NE reception parapet E", X_NE_WALL_E - 0.20, X_NE_WALL_E, Y_STG1, Y_NE1 - 0.20, Z_FIN - 0.22, Z_FIN, mats["conc"], col)
    sbox("NE reception parapet N", X_NE0 + 0.90, X_NE_WALL_E, Y_NE1 - 0.20, Y_NE1, 0.0, Z_FIN, mats["conc"], col, (2.5, 2.5))
    sbox("NE reception parapet W-in", X_NE0 + 0.90, X_NE0 + 1.10, Y_STG1, Y_NE1 - 0.20, Z_FIN - 0.22, Z_FIN, mats["conc"], col)
    # East relief alternating fins + West-facing tall VIP colonnade fins w/ alternating inner reliefs (29_N_extension-backside.jpg)
    sbox("NE dado E", X_NE1 - 0.28, X_NE1, Y_STG1, Y_NE1, 0.0, 0.64, mats["conc"], col)
    y_ne = Y_STG1 + 0.25
    k_ne = 0
    while y_ne <= Y_NE1 - 0.12:
        z_t = Z_FIN if (k_ne % 2 == 0) else 1.92
        sbox(f"NE fin E {k_ne:02d}", X_NE1 - 0.28, X_NE1, y_ne - 0.08, y_ne + 0.08, 0.64, z_t, mats["conc"], col)
        sbox(f"NE fin W {k_ne:02d}", X_NE0, X_NE0 + 0.22, y_ne - 0.08, y_ne + 0.08, 0.0, Z_FIN, mats["conc"], col)
        y_ne += 0.52
        k_ne += 1
    # Stage North base concrete plinth strip matching 29_N_extension-backside.jpg
    sbox("Stage north concrete base", -X_IN, X_IN, Y_STG1 - 0.01, Y_STG1 + 0.025, 0.0, 0.22, mats["conc"], col, (2.0, 2.0))
    sbox("NE VIP entry dark door", X_NE0 + 0.88, X_NE0 + 0.94, 34.40, 35.85, 0.0, 2.15, mats["dark"], col)
    sbox("NE VIP entry awning", X_NE0 - 0.05, X_NE0 + 0.90, 34.25, 36.00, 2.15, 2.25, mats["conc"], col)
    sbox("NE north staff door", 9.85, 11.05, Y_NE1 - 0.02, Y_NE1 + 0.02, 0.0, 2.22, mats["dark"], col)


def main() -> None:
    bpy.ops.wm.open_mainfile(filepath=str(SRC_BLEND))
    scene = bpy.context.scene

    col_south = bpy.data.collections["01_HISTORIC_SOUTH_HALL"]
    col_link = bpy.data.collections["02_GLASS_LINK"]
    col_north = bpy.data.collections["03_NORTH_EXTENSION"]

    mats = {
        "plaster": bpy.data.materials["PBR - Historic hall warm white lime plaster"],
        "conc": bpy.data.materials["PBR - Architectural concrete fins, plinth and stairs"],
        "roof": bpy.data.materials["PBR - Historic hall grey ceramic roof tile"],
        "glaze": bpy.data.materials["PBR - Opaque web-safe blue-grey glazing approximation"],
        "red_join": bpy.data.materials["PBR - Muted red painted timber joinery"],
        "panel": bpy.data.materials["PBR - North extension pale grey ceramic panels"],
        "dark": bpy.data.materials["PBR - Painted dark rainwater goods"],
        "gold": bpy.data.materials["PBR - Door hardware and sign lettering"],
        "lawn": bpy.data.materials["PBR - North terrace green lawn"],
    }

    cool_plaster_material(mats["plaster"], (0.91, 0.93, 0.95, 1.0))

    mat_red_eave = bpy.data.materials.get("PBR - Crimson roof eave trim") or mats["red_join"].copy()
    mat_red_eave.name = "PBR - Crimson roof eave trim"
    mats["red_eave"] = mat_red_eave
    mats["panel_alu"] = make_procedural_pbr("PBR - Anodized aluminum upper panels", (0.81, 0.83, 0.85, 1.0), 0.28, 0.38)
    mats["flat_roof"] = make_procedural_pbr("PBR - Modern flat concrete roof deck", (0.56, 0.58, 0.59, 1.0), 0.86, 0.0)
    mats["seam"] = make_procedural_pbr("PBR - Architectural panel splitline", (0.28, 0.30, 0.31, 1.0), 0.65, 0.15)
    mats["plaster_recess"] = make_procedural_pbr("PBR - Recessed wall shadow plaster", (0.64, 0.66, 0.67, 1.0), 0.88, 0.0)

    src_sign = bpy.data.objects.get("Entrance - 相辉堂 sign")
    if not src_sign:
        raise RuntimeError("Missing 'Entrance - 相辉堂 sign' in source blend")

    to_remove = [
        o for o in bpy.data.objects
        if o.type == "MESH"
        and str(o.get("building_id", "")) == BID
        and not any(c.name == "00_CONTEXT" for c in o.users_collection)
        and o.name != "Entrance - 相辉堂 sign"
    ]
    n_removed = remove_objects(to_remove)

    build_historic_south_hall(col_south, mats, src_sign)
    build_glass_link(col_link, mats)
    build_north_extension(col_north, mats)

    remove_objects([src_sign])
    empties = [o for o in bpy.data.objects if o.type == "EMPTY" and "Campus fit" in o.name]
    remove_objects(empties)

    ngons_fixed = triangulate_ngons_all_29()
    for o in bpy.data.objects:
        if o.type == "MESH" and str(o.get("building_id", "")) == BID and not o.data.uv_layers:
            raise RuntimeError(f"Missing UV on {o.name}")

    bpy.ops.file.pack_all()
    scene["xianghui_v31_refinement"] = (
        "Authentic zigzag stairs + 2F platform + flat-crested 相辉堂 gable, 8 recessed pilaster grooves + downpipes, "
        "Art-Deco strip windows, symmetric West & East sunken Dutch-gablet (歇山) + crimson louvered vents, East portal 3D sign + fluted stacks, "
        "West 5x1F+2x2F facade, full-height skylit glass link, two-tone ceramic/alu Stage Tower + alternating concrete fins + NE wing"
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))

    res = merge_building(
        {
            "building_id": BID,
            "src_blend": OUT_BLEND,
            "out_blend": MERGED_BLEND,
            "out_glb": MERGED_GLB,
            "skip_collections": {"00_CONTEXT"},
            "bucket_fn": bucket_29,
        }
    )
    res["removed_v28_objects"] = n_removed
    res["ngons_triangulated"] = ngons_fixed
    REPORT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"XIANGHUI_V31_PASS removed={n_removed} ngons={ngons_fixed} objs={res['pre_merge_objects']}->{res['post_merge_objects']} "
        f"combined={res.get('combined_adjacent_boxes', 0)} pruned_boxes={res.get('removed_degenerate_boxes', 0) + res.get('removed_enclosed_boxes', 0)} "
        f"cleaned_faces={res.get('removed_degenerate_faces', 0) + res.get('removed_duplicate_faces', 0) + res.get('removed_internal_seam_faces', 0)} "
        f"tris={res['post_merge_triangles']} draw_calls={res.get('glb_primitives', 0)} bytes={res['merged_glb_bytes']} "
        f"bounds={res['bounds_min']}..{res['bounds_max']} bounds_diff={res['max_bounds_diff_m']}"
    )


if __name__ == "__main__":
    main()
