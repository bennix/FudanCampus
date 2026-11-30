"""Shared procedural PBR texture synthesis and Blender material helpers.

Runs identically inside Blender's bundled Python (numpy + zlib) and system Python.
All textures are 100% deterministic procedural surfaces; no external photo pixels.
"""
from __future__ import annotations

import struct
import zlib
from pathlib import Path

import numpy as np


def write_png_rgb(path: Path, arr_float01: np.ndarray) -> None:
    """Write an (H, W, 3) float32 [0..1] array as a lossless 8-bit RGB PNG."""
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

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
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


def _normal_from_height(height: np.ndarray, strength: float) -> np.ndarray:
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * strength
    dy = (np.roll(height, 1, axis=0) - np.roll(height, -1, axis=0)) * strength
    vec = np.stack((-dx, dy, np.ones_like(height)), axis=-1)
    vec /= np.linalg.norm(vec, axis=-1, keepdims=True)
    return np.clip(vec * 0.5 + 0.5, 0.0, 1.0)


def generate_pbr_set(
    out_dir: Path,
    key: str,
    color_rgb: tuple[int, int, int],
    roughness: float,
    metallic: float,
    kind: str = "mineral",
    size: int = 512,
    normal_strength: float = 2.2,
    seed: int = 42,
) -> dict[str, Path]:
    """Synthesize {key}-{basecolor,normal,orm}.png with genuine AO in crevices."""
    u, v = np.meshgrid(
        np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32),
        np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32),
    )
    broad = _fbm(size, seed, [(4, 0.42), (16, 0.35), (64, 0.23)])
    fine = _fbm(size, seed + 1009, [(32, 0.35), (128, 0.40), (min(256, size // 2), 0.25)])
    c0 = np.asarray(color_rgb, dtype=np.float32) / 255.0

    ao = np.ones((size, size), dtype=np.float32)
    tint = np.zeros((size, size, 3), dtype=np.float32)

    if kind == "ashlar":
        # Crisp 6x6 staggered precast granite ashlar grid + subtle rainwater streak variation
        cols, rows = 6.0, 6.0
        r_f = v * rows
        row = np.floor(r_f).astype(np.int32)
        lv = r_f - row
        c_f = u * cols + (row % 2) * 0.5
        col = np.floor(c_f).astype(np.int32)
        lu = c_f - col
        ju = np.minimum(lu, 1.0 - lu)
        jv = np.minimum(lv, 1.0 - lv)
        joint = (ju < 0.018) | (jv < 0.022)
        rng = np.random.default_rng(seed + 2003)
        block_var = rng.uniform(-0.026, 0.026, (6, 6)).astype(np.float32)
        b_delta = block_var[row % 6, col % 6]
        streak = _fbm(size, seed + 404, [(8, 0.5), (32, 0.5)])
        weather = (streak - 0.5) * 0.035 * (0.4 + 0.6 * np.sin(v * np.pi))
        var = b_delta + (broad - 0.5) * 0.032 + (fine - 0.5) * 0.022 + weather - joint * 0.14
        height = 0.55 + (broad - 0.5) * 0.04 + (fine - 0.5) * 0.03 - joint * 0.22
        rough = roughness + (fine - 0.5) * 0.07 + joint * 0.10
        ao = np.where(joint, 0.62, 0.96 + (broad - 0.5) * 0.06)
    elif kind == "panels":
        # Vertical anodized cladding panels with recessed joints
        u_grid = np.minimum((u * 8.0) % 1.0, 1.0 - (u * 8.0) % 1.0)
        v_grid = np.minimum((v * 4.0) % 1.0, 1.0 - (v * 4.0) % 1.0)
        joint = (u_grid < 0.018) | (v_grid < 0.014)
        var = (broad - 0.5) * 0.020 + (fine - 0.5) * 0.010 - joint * 0.09
        height = 0.5 + (fine - 0.5) * 0.012 - joint * 0.16
        rough = roughness + (fine - 0.5) * 0.05 + joint * 0.12
        ao = np.where(joint, 0.65, 0.98)
    elif kind == "tile":
        # Ceramic roof tile courses (horizontal laps + vertical ribs)
        r_f = v * 12.0
        row = np.floor(r_f).astype(np.int32)
        lv = r_f - row
        lu = (u * 16.0 + (row % 2) * 0.5) % 1.0
        lap = lv < 0.09
        rib = np.minimum(lu, 1.0 - lu) < 0.07
        crevice = lap | rib
        var = (broad - 0.5) * 0.028 + (fine - 0.5) * 0.018 - lap * 0.075 - rib * 0.04
        height = 0.5 + (1.0 - lv) * 0.14 - rib * 0.12 + (fine - 0.5) * 0.02
        rough = roughness + (fine - 0.5) * 0.06 + crevice * 0.08
        ao = np.where(lap, 0.60, np.where(rib, 0.78, 0.97))
    elif kind == "glass":
        # Reflective architectural glazing with subtle depth gradient and interior sheen
        pane_u = np.minimum((u * 4.0) % 1.0, 1.0 - (u * 4.0) % 1.0)
        pane_v = np.minimum((v * 4.0) % 1.0, 1.0 - (v * 4.0) % 1.0)
        edge = (pane_u < 0.022) | (pane_v < 0.022)
        sky_grad = (1.0 - v) * 0.035 - 0.015
        var = sky_grad + (broad - 0.5) * 0.024 - edge * 0.055
        height = 0.5 - edge * 0.04
        rough = roughness + (broad - 0.5) * 0.035 + edge * 0.12
        ao = np.where(edge, 0.78, 1.0)
    elif kind == "metal":
        # Brushed/painted metal with faint vertical grain
        streak = _smooth_noise(size, 64, seed + 555)
        var = (broad - 0.5) * 0.018 + (streak - 0.5) * 0.015
        height = 0.5 + (fine - 0.5) * 0.012
        rough = roughness + (fine - 0.5) * 0.05
        ao = 0.96 + (broad - 0.5) * 0.04
    elif kind == "lawn":
        # Crisp multi-tone campus turf for roof garden
        var = (broad - 0.5) * 0.06 + (fine - 0.5) * 0.045
        tint[:, :, 1] = (fine - 0.5) * 0.035
        height = 0.5 + (broad - 0.5) * 0.08 + (fine - 0.5) * 0.10
        rough = roughness + (fine - 0.5) * 0.06
        ao = 0.88 + (fine - 0.5) * 0.10
    else:
        # Mineral plaster / weathered stone / painted timber
        var = (broad - 0.5) * 0.045 + (fine - 0.5) * 0.028
        height = 0.5 + (broad - 0.5) * 0.06 + (fine - 0.5) * 0.04
        rough = roughness + (fine - 0.5) * 0.07
        ao = 0.92 + (broad - 0.5) * 0.08

    base = np.clip(c0[None, None, :] + var[:, :, None] + tint, 0.0, 1.0)
    normal = _normal_from_height(height, normal_strength)
    orm = np.stack(
        (
            np.clip(ao, 0.3, 1.0),
            np.clip(rough, 0.05, 0.98),
            np.full((size, size), metallic, dtype=np.float32),
        ),
        axis=-1,
    )

    out_paths = {}
    for ch, arr in (("basecolor", base), ("normal", normal), ("orm", orm)):
        p = out_dir / f"{key}-{ch}.png"
        write_png_rgb(p, arr)
        out_paths[ch] = p
    return out_paths


def apply_pbr_to_material(
    mat,
    tex_paths: dict[str, Path],
    normal_strength: float = 0.45,
) -> None:
    """Update or build a glTF-ready Principled BSDF + glTF Material Output material."""
    import bpy

    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links

    def load_img(path: Path, colorspace: str):
        img = bpy.data.images.load(str(path), check_existing=False)
        img.colorspace_settings.name = colorspace
        img.pack()
        return img

    bc_img = load_img(tex_paths["basecolor"], "sRGB")
    nm_img = load_img(tex_paths["normal"], "Non-Color")
    orm_img = load_img(tex_paths["orm"], "Non-Color")

    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    out_node = next((n for n in nodes if n.type == "OUTPUT_MATERIAL"), None)
    if bsdf and out_node and any(n.type == "TEX_IMAGE" for n in nodes):
        # Update existing image nodes in-place by socket targets
        for lk in list(links):
            if lk.to_node == bsdf and lk.to_socket.name == "Base Color" and lk.from_node.type == "TEX_IMAGE":
                lk.from_node.image = bc_img
            elif lk.to_node.type == "SEPARATE_COLOR" and lk.from_node.type == "TEX_IMAGE":
                lk.from_node.image = orm_img
            elif lk.to_node.type == "NORMAL_MAP" and lk.from_node.type == "TEX_IMAGE":
                lk.from_node.image = nm_img
                lk.to_node.inputs["Strength"].default_value = normal_strength
        return

    # Rebuild full standard PBR node graph (handles untextured materials cleanly)
    nodes.clear()
    out_node = nodes.new("ShaderNodeOutputMaterial")
    out_node.location = (420, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    links.new(bsdf.outputs["BSDF"], out_node.inputs["Surface"])

    n_bc = nodes.new("ShaderNodeTexImage")
    n_bc.location = (-360, 260)
    n_bc.image = bc_img
    links.new(n_bc.outputs["Color"], bsdf.inputs["Base Color"])

    n_orm = nodes.new("ShaderNodeTexImage")
    n_orm.location = (-360, -20)
    n_orm.image = orm_img
    n_sep = nodes.new("ShaderNodeSeparateColor")
    n_sep.location = (-120, -20)
    links.new(n_orm.outputs["Color"], n_sep.inputs["Color"])
    links.new(n_sep.outputs["Green"], bsdf.inputs["Roughness"])
    links.new(n_sep.outputs["Blue"], bsdf.inputs["Metallic"])

    gltf_ng = bpy.data.node_groups.get("glTF Material Output")
    if gltf_ng is not None:
        n_gltf = nodes.new("ShaderNodeGroup")
        n_gltf.node_tree = gltf_ng
        n_gltf.location = (140, 260)
        links.new(n_sep.outputs["Red"], n_gltf.inputs["Occlusion"])

    n_nm_tex = nodes.new("ShaderNodeTexImage")
    n_nm_tex.location = (-360, -300)
    n_nm_tex.image = nm_img
    n_nm = nodes.new("ShaderNodeNormalMap")
    n_nm.location = (-120, -300)
    n_nm.inputs["Strength"].default_value = normal_strength
    links.new(n_nm_tex.outputs["Color"], n_nm.inputs["Color"])
    links.new(n_nm.outputs["Normal"], bsdf.inputs["Normal"])
