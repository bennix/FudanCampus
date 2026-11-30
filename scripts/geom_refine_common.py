"""Shared deterministic bmesh geometry and world-scale UV helpers for refinement scripts."""
from __future__ import annotations

import math
from typing import Iterable

import bmesh
import bpy


def apply_world_box_uv(mesh: bpy.types.Mesh, scale_u: float = 1.0, scale_v: float = 1.0) -> None:
    """Assign world-proportion box-projected UVs to `UVMap` (removing duplicate UV layers)."""
    while len(mesh.uv_layers) > 1:
        mesh.uv_layers.remove(mesh.uv_layers[-1])
    uv = mesh.uv_layers[0] if mesh.uv_layers else mesh.uv_layers.new(name="UVMap")
    uv.name = "UVMap"
    uv.active = True
    uv.active_render = True
    for poly in mesh.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        ua, va = (1, 2) if ax == 0 else ((0, 2) if ax == 1 else (0, 1))
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = (co[ua] / scale_u, co[va] / scale_v)


def make_mesh_obj(
    name: str,
    verts: list[tuple[float, float, float]],
    faces: list[tuple[int, ...]],
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    building_id: str,
    building_name: str,
    tile_uv: tuple[float, float] = (1.0, 1.0),
    recalc_normals: bool = True,
) -> bpy.types.Object:
    """Create a watertight mesh object directly from world-space vertices and quad/tri faces."""
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if recalc_normals:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
    mesh.materials.append(mat)
    apply_world_box_uv(mesh, tile_uv[0], tile_uv[1])
    obj = bpy.data.objects.new(name, mesh)
    obj["building_id"] = building_id
    obj["building_name"] = building_name
    obj["evidence"] = "v15_v29_v7_refinement"
    col.objects.link(obj)
    return obj


def make_box(
    name: str,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z0: float,
    z1: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    building_id: str,
    building_name: str,
    tile_uv: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Create an axis-aligned box directly from [x0,x1] x [y0,y1] x [z0,z1]."""
    verts = [
        (x0, y0, z0),
        (x1, y0, z0),
        (x1, y1, z0),
        (x0, y1, z0),
        (x0, y0, z1),
        (x1, y0, z1),
        (x1, y1, z1),
        (x0, y1, z1),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    return make_mesh_obj(name, verts, faces, mat, col, building_id, building_name, tile_uv)


def make_beam(
    name: str,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    half_w: float,
    half_h: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    building_id: str,
    building_name: str,
    tile_uv: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object | None:
    """Create a 3D oriented rectangular beam along segment p0 -> p1 (e.g. hip/ridge caps)."""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-4:
        return None
    tx, ty, tz = dx / length, dy / length, dz / length
    # Horizontal side vector orthogonal to beam tangent (fallback Y if nearly vertical)
    sx, sy = -ty, tx
    s_len = math.hypot(sx, sy)
    if s_len < 1e-4:
        sx, sy, sz = 1.0, 0.0, 0.0
    else:
        sx, sy, sz = sx / s_len, sy / s_len, 0.0
    # Up normal = cross(tangent, side)
    ux = ty * sz - tz * sy
    uy = tz * sx - tx * sz
    uz = tx * sy - ty * sx

    def ring(p: tuple[float, float, float]) -> list[tuple[float, float, float]]:
        return [
            (p[0] + (-sx * half_w - ux * half_h), p[1] + (-sy * half_w - uy * half_h), p[2] + (-sz * half_w - uz * half_h)),
            (p[0] + (sx * half_w - ux * half_h), p[1] + (sy * half_w - uy * half_h), p[2] + (sz * half_w - uz * half_h)),
            (p[0] + (sx * half_w + ux * half_h), p[1] + (sy * half_w + uy * half_h), p[2] + (sz * half_w + uz * half_h)),
            (p[0] + (-sx * half_w + ux * half_h), p[1] + (-sy * half_w + uy * half_h), p[2] + (-sz * half_w + uz * half_h)),
        ]

    verts = ring(p0) + ring(p1)
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    return make_mesh_obj(name, verts, faces, mat, col, building_id, building_name, tile_uv)


def make_fluted_column(
    name: str,
    cx: float,
    cy: float,
    z0: float,
    z1: float,
    radius_bottom: float,
    radius_top: float,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    building_id: str,
    building_name: str,
    flutes: int = 12,
    flute_depth: float = 0.016,
    tile_uv: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Create a tapered classical column with crisp flutes (lightweight 2*flutes segments)."""
    n_seg = flutes * 2
    verts: list[tuple[float, float, float]] = []
    for ring_z, rad in ((z0, radius_bottom), (z1, radius_top)):
        for i in range(n_seg):
            ang = 2.0 * math.pi * i / n_seg
            r = rad - (flute_depth if i % 2 == 1 else 0.0)
            verts.append((cx + r * math.cos(ang), cy + r * math.sin(ang), ring_z))
    faces: list[tuple[int, ...]] = []
    for i in range(n_seg):
        j = (i + 1) % n_seg
        faces.append((i, j, n_seg + j, n_seg + i))
    faces.append(tuple(reversed(range(n_seg))))
    faces.append(tuple(range(n_seg, 2 * n_seg)))
    return make_mesh_obj(name, verts, faces, mat, col, building_id, building_name, tile_uv)


def make_ring_arc(
    name: str,
    cx: float,
    cy: float,
    z0: float,
    r_inner: float,
    r_outer: float,
    height: float,
    ang0_deg: float,
    ang1_deg: float,
    segments: int,
    mat: bpy.types.Material,
    col: bpy.types.Collection,
    building_id: str,
    building_name: str,
    tile_uv: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Object:
    """Extruded concentric circular arc strip (for curved balconies, canopies, bay windows)."""
    verts: list[tuple[float, float, float]] = []
    z1 = z0 + height
    for k in range(segments + 1):
        t = k / segments
        a = math.radians(ang0_deg + (ang1_deg - ang0_deg) * t)
        ca, sa = math.cos(a), math.sin(a)
        verts.extend(
            [
                (cx + r_inner * ca, cy + r_inner * sa, z0),
                (cx + r_outer * ca, cy + r_outer * sa, z0),
                (cx + r_outer * ca, cy + r_outer * sa, z1),
                (cx + r_inner * ca, cy + r_inner * sa, z1),
            ]
        )
    faces: list[tuple[int, ...]] = []
    for k in range(segments):
        b0 = k * 4
        b1 = (k + 1) * 4
        faces.append((b0 + 0, b1 + 0, b1 + 1, b0 + 1))  # bottom
        faces.append((b0 + 1, b1 + 1, b1 + 2, b0 + 2))  # outer
        faces.append((b0 + 2, b1 + 2, b1 + 3, b0 + 3))  # top
        faces.append((b0 + 3, b1 + 3, b1 + 0, b0 + 0))  # inner
    faces.append((0, 1, 2, 3))
    e = segments * 4
    faces.append((e + 0, e + 3, e + 2, e + 1))
    return make_mesh_obj(name, verts, faces, mat, col, building_id, building_name, tile_uv)


def remove_objects(objs: Iterable[bpy.types.Object]) -> int:
    """Safely unlink and delete Blender objects."""
    n = 0
    for o in list(objs):
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
            n += 1
    return n
