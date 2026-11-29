"""Reconstruct West, North, and East surroundings for 27 光华楼.

Strictly preserves existing South shared-guanghua-landscape (Y <= 205.5) & guanghua-cherry 100% intact.
Aligns cleanly to 27-refined.glb (origin 131.2, 224.8, 0):
  - West Courtyard Steps: X[66.30..67.20], Y[216.12..229.24]
  - West Courtyard Planters: X[72.65..78.75], Y[216.77..218.67] & [226.69..228.59], Z_top=0.75
  - Podium Wings: X[68.23..194.17], Y[204.91..240.64]
  - East Entrance Colonnade: X_max=195.80, Y[219.30..226.30]
Run: D:/Games/tools/blender/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_surroundings_guanghua_wne.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from surroundings_common import SurroundingsBuilder

OUT_BLEND = ROOT / "field-review/building-refinement/surroundings/surroundings-guanghua-wne.blend"
OUT_GLB = ROOT / "web/public/models/landscape/surroundings-guanghua-wne.glb"
REPORT_PATH = ROOT / "field-review/building-refinement/surroundings/guanghua-wne-report.json"


def build_27_west(b: SurroundingsBuilder) -> None:
    """West realigned road, entrance plaza, ramp, planters, courtyard palm & cycas (27_user_west_elevation.jpg)."""
    # 1. Realigned West N-S Dark Asphalt Road (X[51.5..57.5], Y[205.55..254.5], Z=0.04)
    b.add_road_strip(51.5, 57.5, 208.0, 255.0, z_top=0.04)
    # South ramp to cut Campus north south road.020 at Y=205.5 (X[51.44..57.06], Z=0.328)
    b.add_road_ramp(51.44, 57.5, 205.5, 208.0, "y", 0.328, 0.04)
    # North diagonal ramp to cut Campus north south road.020 at Y=258.0 (X[46.83..52.45], Z=0.328)
    b.add_quad_prism(
        "RoadsAndCurbs",
        "asphalt",
        [(51.5, 255.0), (57.5, 255.0), (52.45, 258.0), (46.83, 258.0)],
        -0.12,
        0.328,
        (4.0, 4.0),
        z_top_list=[0.04, 0.04, 0.328, 0.328],
    )
    # West road granite curb (along X=57.5)
    b.add_box("RoadsAndCurbs", "curb", 57.5, 57.68, 206.0, 247.5, -0.10, 0.14, (1.6, 0.4))

    # 2. West Granite Entrance Plaza (strictly X <= 68.22 & Y >= 205.55, clear of POET_GARDEN X>=68.53 & steps X>=66.30)
    b.add_plaza(57.68, 66.28, 205.55, 240.64, z_top=0.05, mat_key="plaza")
    # Skirts flanking West Courtyard Steps (Y<216.05 and Y>229.30) up to X=68.22
    b.add_plaza(66.28, 68.22, 205.55, 216.05, z_top=0.05, mat_key="plaza")
    b.add_plaza(66.28, 68.22, 229.30, 240.64, z_top=0.05, mat_key="plaza")

    # 3. Accessible NW Wheelchair Ramp + Stainless Handrails (27_user_west_elevation.jpg left foreground)
    b.add_wheelchair_ramp(64.9, 66.25, 229.35, 234.8, z_lo=0.05, z_hi=0.35)

    # 4. West Entrance Flanking Curbed Planters (hedges, Cycas rosettes, low entrance flowerbeds)
    for py0, py1, seed_off in ((210.8, 215.8, 0), (229.6, 234.6, 10)):
        px0, px1 = 62.2, 64.7
        b.add_curbed_lawn(px0, px1, py0, py1, curb_sides="SWNE", z_lawn=0.14, z_curb=0.22, soil_instead=False)
        b.add_clipped_hedge(px0 + 0.25, px0 + 0.85, py0 + 0.35, py1 - 0.35, z0=0.14, height=1.02)
        b.add_cycas(63.75, py0 + 1.45, z0=0.14, radius=1.05, seed=2701 + seed_off)
        b.add_cycas(63.75, py1 - 1.45, z0=0.14, radius=1.05, seed=2702 + seed_off)
        b.add_flowerbed(px0 + 0.22, px1 - 0.22, py0 + 0.22, py0 + 0.80, z0=0.14, height=0.36, curbed=False)

    # 5. Inside v8 Open Square Courtyard Planters (Z_top=0.75 at X[72.65..78.75], Y[216.77..218.67] & [226.69..228.59])
    # Tall signature Courtyard Windmill Palm (27_user_west_elevation.jpg) in North planter visible under/through courtyard arch!
    b.add_palm_tree(75.5, 227.65, z0=0.72, height=3.8, frond_r=2.15, seed=2710)
    b.add_cycas(73.6, 227.65, z0=0.72, radius=1.00, seed=2711)
    b.add_cycas(77.6, 227.65, z0=0.72, radius=1.00, seed=2712)
    b.add_cycas(73.8, 217.72, z0=0.72, radius=1.00, seed=2713)
    b.add_cycas(76.2, 217.72, z0=0.72, radius=1.05, seed=2714)
    b.add_cycas(77.9, 217.72, z0=0.72, radius=0.92, seed=2715)
    b.add_flowerbed(72.9, 78.5, 216.95, 217.35, z0=0.72, height=0.32, curbed=False)
    b.add_flowerbed(72.9, 78.5, 228.00, 228.40, z0=0.72, height=0.32, curbed=False)

    # 6. West Roadside Curbside Planters, Camphor Trees & Post Lamps (keep courtyard front approach wide open!)
    b.add_curbed_lawn(58.0, 61.2, 235.8, 240.4, curb_sides="SWNE", z_lawn=0.07, z_curb=0.16)
    b.add_broadleaf_tree(59.6, 237.8, z0=0.07, height=7.6, crown_r=3.1, species="camphor", seed=2720)
    b.add_curbed_lawn(58.0, 61.2, 206.4, 210.6, curb_sides="SWNE", z_lawn=0.07, z_curb=0.16)
    b.add_broadleaf_tree(59.6, 208.5, z0=0.07, height=6.4, crown_r=2.6, species="camphor", seed=2721)
    b.add_broadleaf_tree(59.5, 232.2, z0=0.05, height=5.8, crown_r=2.2, species="camphor", seed=2722)
    b.add_streetlamp(58.3, 213.5, z0=0.05, height=3.2)
    b.add_streetlamp(58.3, 228.5, z0=0.05, height=3.2)


def build_27_north(b: SurroundingsBuilder) -> None:
    """North rear service road, granite promenade, foundation cedars/camphors & north buffer lawn."""
    # 1. North Granite Pedestrian Apron (X[66.0..198.0], Y[240.64..247.5]) + recessed central connector court!
    b.add_plaza(66.0, 198.0, 240.64, 247.5, z_top=0.05, mat_key="plaza")
    b.add_plaza(124.3, 138.1, 233.75, 240.64, z_top=0.05, mat_key="plaza")
    b.add_plaza(57.68, 66.0, 240.64, 247.5, z_top=0.05, mat_key="plaza")

    # 2. North E-W Dark Asphalt Service Road (X[57.5..198.0], Y[247.5..254.0], Z=0.04)
    b.add_road_strip(57.5, 198.0, 247.5, 254.0, z_top=0.04)
    # Parking Connector Spur to 停车场.001 (X[164.0..184.0], Y[254.0..263.2], ramping 0.04 -> 0.150)
    b.add_road_strip(164.0, 184.0, 254.0, 260.2, z_top=0.04)
    b.add_road_ramp(164.0, 184.0, 260.2, 263.2, "y", 0.04, 0.150)

    # 3. North Podium Foundation Planting Beds (split cleanly at X=86..91 W-wing door, 126..136 central, 171..176 E-wing)
    # Reference: guanghua-left-rear-user.jpg (rich conifers + camphors along North wall!)
    beds = [
        (68.5, 85.5, 241.0, 245.2),
        (91.5, 125.5, 241.0, 245.2),
        (136.5, 170.5, 241.0, 245.2),
        (176.5, 194.0, 241.0, 245.2),
    ]
    for bi, (bx0, bx1, by0, by1) in enumerate(beds):
        b.add_curbed_lawn(bx0, bx1, by0, by1, curb_sides="SWNE", z_lawn=0.07, z_curb=0.16)
        b.add_flowerbed(bx0 + 0.5, bx1 - 0.5, by1 - 0.85, by1 - 0.28, z0=0.07, height=0.35, curbed=False)
        b.add_clipped_hedge(bx0 + 0.4, bx1 - 0.4, by0 + 0.3, by0 + 0.9, z0=0.07, height=0.72)

    # Foundation trees (conifers & broadleaf mix seen behind 27 in guanghua-left-rear-user.jpg)
    # West half (clear of windows above Z~7m while framing base nicely)
    b.add_conifer_tree(72.5, 243.1, z0=0.07, height=7.2, crown_r=1.8, seed=2730)
    b.add_broadleaf_tree(78.5, 243.1, z0=0.07, height=5.8, crown_r=2.3, species="camphor", seed=2731)
    b.add_conifer_tree(83.5, 243.1, z0=0.07, height=6.4, crown_r=1.6, seed=2732)
    b.add_broadleaf_tree(96.0, 243.1, z0=0.07, height=5.2, crown_r=2.1, species="gold_accent", seed=2733)
    b.add_conifer_tree(104.0, 243.1, z0=0.07, height=7.4, crown_r=1.8, seed=2734)
    b.add_broadleaf_tree(112.5, 243.1, z0=0.07, height=6.0, crown_r=2.4, species="camphor", seed=2735)
    b.add_dome_shrub(122.0, 243.1, z0=0.07, radius=0.95, height=1.25, seed=2736)
    # East half
    b.add_dome_shrub(140.0, 243.1, z0=0.07, radius=0.95, height=1.25, seed=2737)
    b.add_broadleaf_tree(149.5, 243.1, z0=0.07, height=6.0, crown_r=2.4, species="camphor", seed=2738)
    b.add_conifer_tree(158.0, 243.1, z0=0.07, height=7.4, crown_r=1.8, seed=2739)
    b.add_broadleaf_tree(166.0, 243.1, z0=0.07, height=5.2, crown_r=2.1, species="gold_accent", seed=2740)
    b.add_conifer_tree(180.5, 243.1, z0=0.07, height=6.8, crown_r=1.7, seed=2741)
    b.add_broadleaf_tree(187.5, 243.1, z0=0.07, height=5.8, crown_r=2.3, species="camphor", seed=2742)

    # 4. North Buffer Lawn (Y[254.2..262.8], strictly >= X=68.5 to avoid 图示附属建筑 06 at X[58.8..67.6], Y[256.8..274.4])
    b.add_curbed_lawn(68.5, 163.5, 254.2, 262.8, curb_sides="SWNE", z_lawn=0.07, z_curb=0.16)
    b.add_curbed_lawn(184.5, 197.5, 254.2, 262.8, curb_sides="SWNE", z_lawn=0.07, z_curb=0.16)
    # North sidewalk between North Road & buffer lawn
    b.add_plaza(57.5, 68.5, 254.0, 256.5, z_top=0.05, mat_key="plaza")
    # Shade trees spaced clear of surviving shared-05 trunks (at (151.2, 260.2) & (187.2, 260.0))
    for ni, nx in enumerate((76.0, 90.0, 104.0, 118.0, 132.0, 142.5)):
        b.add_broadleaf_tree(nx, 257.8, z0=0.07, height=7.2 + 0.4 * (ni % 2), crown_r=2.8, species="camphor", seed=2750 + ni)
        if ni % 2 == 0:
            b.add_streetlamp(nx + 7.0, 254.4, z0=0.07, height=3.2)
    b.add_broadleaf_tree(193.5, 258.2, z0=0.07, height=6.8, crown_r=2.6, species="camphor", seed=2758)
    b.add_flowerbed(158.0, 162.8, 254.6, 255.4, z0=0.07, height=0.35, curbed=False)
    b.add_flowerbed(185.0, 189.5, 254.6, 255.4, z0=0.07, height=0.35, curbed=False)


def build_27_east(b: SurroundingsBuilder) -> None:
    """East apron, realigned East road clear of 27 podium, hedges & East perimeter trees."""
    # 1. East Granite Apron (X[194.18..198.0], Y[205.55..240.64], Z=0.05)
    b.add_plaza(194.18, 198.0, 205.55, 240.64, z_top=0.05, mat_key="plaza")

    # 2. Realigned East N-S Dark Asphalt Road (X[198.0..203.2], Y[209.0..254.5], Z=0.04)
    # Safely clear of 27 East Hall (X_max=195.80) AND 十一号楼 (X_min=205.6) & 东侧食堂 (X_min=207.2)
    b.add_road_strip(198.0, 203.2, 209.0, 254.5, z_top=0.04)
    # South diagonal ramp (Y=205.5..209.0) meeting cut Campus north south road.022 at Y=205.5 (X[194.18..196.2], plus 190.28..194.18 outside building edge Y>=205.55!)
    b.add_quad_prism(
        "RoadsAndCurbs",
        "asphalt",
        [(194.18, 205.55), (196.2, 205.55), (203.2, 209.0), (198.0, 209.0)],
        -0.12,
        0.328,
        (4.0, 4.0),
        z_top_list=[0.328, 0.328, 0.04, 0.04],
    )
    # North diagonal ramp (Y=254.5..258.0) meeting cut Campus north south road.022 at Y=258.0 (X[190.14..195.74], Z=0.328)
    b.add_quad_prism(
        "RoadsAndCurbs",
        "asphalt",
        [(198.0, 254.5), (203.2, 254.5), (195.74, 258.0), (190.14, 258.0)],
        -0.12,
        0.328,
        (4.0, 4.0),
        z_top_list=[0.04, 0.04, 0.328, 0.328],
    )
    # East road west curb along apron & East lawn curb along X=203.2
    b.add_box("RoadsAndCurbs", "curb", 197.82, 198.0, 209.0, 247.5, -0.10, 0.14, (1.6, 0.4))

    # 3. East Entrance Flanking Hedges, Dome Shrubs & Flowerbeds (north & south of East Entrance Hall Y[219.3..226.3])
    for ey0, ey1, seed_off in ((210.0, 218.2, 0), (227.4, 235.6, 10)):
        b.add_curbed_lawn(196.1, 197.6, ey0, ey1, curb_sides="SWNE", z_lawn=0.12, z_curb=0.18)
        b.add_clipped_hedge(196.45, 197.15, ey0 + 0.35, ey1 - 0.35, z0=0.12, height=0.72)
        b.add_dome_shrub(196.85, ey0 + 1.2, z0=0.12, radius=0.68, height=0.95, seed=2760 + seed_off)
        b.add_flowerbed(196.3, 197.4, ey1 - 1.5, ey1 - 0.35, z0=0.12, height=0.32, curbed=False)

    # 4. East Perimeter Lawn Buffer Strip (X[203.2..205.5], Y[206.0..254.5]) & Camphor Shade Trees
    b.add_curbed_lawn(203.2, 205.6, 206.0, 254.5, curb_sides="WNE", z_lawn=0.07, z_curb=0.15)
    for ei, ey in enumerate((212.0, 223.0, 234.0, 245.5)):
        b.add_broadleaf_tree(204.4, ey, z0=0.07, height=6.8 + 0.4 * (ei % 2), crown_r=2.6, species="camphor", seed=2770 + ei)
    b.add_streetlamp(197.9, 219.0, z0=0.05, height=3.2)
    b.add_streetlamp(197.9, 226.6, z0=0.05, height=3.2)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder = SurroundingsBuilder("Surroundings_Guanghua_WNE")
    build_27_west(builder)
    build_27_north(builder)
    build_27_east(builder)
    report = builder.finalize_and_export(OUT_BLEND, OUT_GLB)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("BUILD_GUANGHUA_WNE_COMPLETE", report["bytes"], report["tris"])
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
