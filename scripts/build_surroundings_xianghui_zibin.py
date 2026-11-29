"""Reconstruct surrounding roads, lawns, trees, shrubs, flowers & props for 29 相辉堂 & 43 子彬院.

Builds purely in Blender world coordinates (X=East, Y=North=-ThreeZ, Z=Up=ThreeY):
  - 29 相辉堂 footprint: X[-322.91..-295.42], Y[168.49..214.42]
  - 43 子彬院 footprint: X[-276.79..-233.61], Y[129.32..164.65]
  - Protected 42 寒冰馆 + HB42_CONTEXT_GradedApron: X[-282.4..-234.4], Y[166.4..189.2] (strictly clear!)
Run: D:/Games/tools/blender/blender.exe -b --factory-startup --python-exit-code 1 --python scripts/build_surroundings_xianghui_zibin.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from surroundings_common import SurroundingsBuilder

OUT_BLEND = ROOT / "field-review/building-refinement/surroundings/surroundings-xianghui-zibin.blend"
OUT_GLB = ROOT / "web/public/models/landscape/surroundings-xianghui-zibin.glb"
REPORT_PATH = ROOT / "field-review/building-refinement/surroundings/xianghui-zibin-report.json"


def build_29_xianghui(b: SurroundingsBuilder) -> None:
    """Reconstruct 29 相辉堂 roads, south/east/west/north planting & Grand Xianghui Lawn."""
    # --- 1. Strictly Non-Overlapping Dark Asphalt Roads ---
    # South E-W road (stops cleanly at X=-284.6 so zero overlap with 43 West Ave)
    b.add_road_strip(-332.0, -284.6, 161.2, 166.8, z_top=0.04)
    # Flush entrance asphalt apron reaching 29's South zigzag stairs (X[-313.5..-304.1], Y_min=168.49)
    b.add_road_strip(-313.6, -304.0, 166.8, 168.6, z_top=0.04)
    # Subtle white directional arrow & lane dash (seen in 29_user_se_oblique_front.jpg)
    b.add_box("RoadsAndCurbs", "road_line", -306.8, -304.2, 163.8, 164.02, 0.035, 0.043, (1.0, 1.0))
    b.add_box("RoadsAndCurbs", "road_line", -297.5, -295.0, 163.8, 164.02, 0.035, 0.043, (1.0, 1.0))
    # Drain grate inset along South curb near SE corner (seen in 29_user_east_side_entrance.jpg)
    b.add_box("SiteProps", "lamp_metal", -298.6, -297.4, 166.65, 167.05, 0.02, 0.165, (1.0, 1.0))

    # West transition ramp: meets cut HB42_CONTEXT_Campus east west road.001 at X=-336.0 (Y[167.88..173.51], Z=0.316)
    b.add_quad_prism(
        "RoadsAndCurbs",
        "asphalt",
        [(-336.0, 167.88), (-332.0, 161.2), (-332.0, 166.8), (-336.0, 173.51)],
        -0.12,
        0.316,
        (4.0, 4.0),
        z_top_list=[0.316, 0.04, 0.04, 0.316],
    )

    # Disjoint SE throat patches bridging South EW road -> East Portal -> HB42 West road & East NS road
    b.add_road_strip(-292.0, -284.6, 166.8, 173.8, z_top=0.04)
    b.add_quad_prism(
        "RoadsAndCurbs",
        "asphalt",
        [(-284.6, 166.4), (-282.4, 166.4), (-283.6, 173.8), (-284.6, 173.8)],
        -0.12,
        0.04,
        (4.0, 4.0),
    )
    b.add_road_strip(-295.42, -283.6, 173.8, 180.5, z_top=0.04)
    # Ramp up at X=-283.6 -> -282.4 to meet HB42_CONTEXT_GradedApron road strip (Y[174.0..177.8], Z=0.316)
    b.add_road_ramp(-283.6, -282.4, 173.8, 178.0, "x", 0.04, 0.316)

    # --- 2. East N-S Dark Asphalt Road (X[-292.0..-287.2], leaves X=-286.59 backyard tree outside east curb!) ---
    b.add_road_strip(-292.0, -287.2, 180.5, 222.0, z_top=0.04)
    # Clean mitered curb along East road edge (no isolated stub south of Y=180.5)
    b.add_box("RoadsAndCurbs", "curb", -287.2, -287.0, 180.5, 222.0, -0.10, 0.15, (1.6, 0.4))
    b.add_box("RoadsAndCurbs", "curb", -287.2, -283.42, 180.32, 180.5, -0.10, 0.15, (1.6, 0.4))
    b.add_box("RoadsAndCurbs", "curb", -283.6, -283.42, 178.0, 180.32, -0.10, 0.15, (1.6, 0.4))

    # --- 3. South Front Planting Strips & Rounded SE Corner Island ---
    # South-East strip: X[-304.0..-292.0], Y[166.85..170.93] + SE corner wing wrapping north to Y=173.8
    b.add_curbed_lawn(-304.0, -292.0, 166.85, 170.93, curb_sides="SWE", z_lawn=0.07, z_curb=0.16)
    b.add_curbed_lawn(-295.42, -292.0, 170.93, 173.8, curb_sides="EN", z_lawn=0.07, z_curb=0.16)
    # 3 compact evergreen Osmanthus/Podocarpus trees along South-East strip
    b.add_broadleaf_tree(-302.3, 168.8, z0=0.07, height=3.6, crown_r=1.55, species="camphor", seed=2901)
    b.add_broadleaf_tree(-299.6, 168.8, z0=0.07, height=3.9, crown_r=1.65, species="camphor", seed=2902)
    b.add_broadleaf_tree(-296.4, 168.9, z0=0.07, height=3.4, crown_r=1.45, species="camphor", seed=2903)
    # Heritage Stele (文物保护碑) between middle & east front trees
    b.add_stele(-298.0, 168.2, z0=0.07)
    # SE corner island botanical focal group (streetlamp kept clear of maple canopy!)
    b.add_dome_shrub(-293.8, 168.2, z0=0.07, radius=0.84, height=1.15, seed=2904)
    b.add_dome_shrub(-294.7, 169.3, z0=0.07, radius=0.68, height=0.95, seed=2905)
    b.add_broadleaf_tree(-294.3, 171.8, z0=0.07, height=3.1, crown_r=1.30, species="maple", seed=2906)
    b.add_taihu_rock(-294.6, 173.1, z0=0.07)
    b.add_streetlamp(-292.6, 169.3, z0=0.07, height=3.0)
    b.add_flowerbed(-303.6, -299.0, 167.2, 167.9, z0=0.07, height=0.35, curbed=False)

    # South-West strip: X[-322.9..-313.6], Y[166.85..170.93]
    b.add_curbed_lawn(-322.9, -313.6, 166.85, 170.93, curb_sides="SWE", z_lawn=0.07, z_curb=0.16)
    b.add_dome_shrub(-315.4, 168.8, z0=0.07, radius=0.82, height=1.15, seed=2907)
    b.add_dome_shrub(-318.2, 168.8, z0=0.07, radius=0.78, height=1.08, seed=2908)
    b.add_broadleaf_tree(-321.0, 168.9, z0=0.07, height=3.5, crown_r=1.45, species="camphor", seed=2909)
    b.add_flowerbed(-317.4, -314.0, 167.2, 167.9, z0=0.07, height=0.35, curbed=False)
    b.add_streetlamp(-322.2, 167.5, z0=0.07, height=3.0)

    # --- 4. East Side Planting Pads (29_user_east_side_entrance.jpg & 29_archdaily_coexistence.jpg) ---
    b.add_curbed_lawn(-295.4, -292.2, 180.5, 184.2, curb_sides="SEN", z_lawn=0.07, z_curb=0.16)
    b.add_dome_shrub(-293.8, 182.3, z0=0.07, radius=0.95, height=1.18, seed=2910)
    # Concrete pedestrian access gap into East fin colonnade
    b.add_plaza(-296.3, -292.0, 184.2, 186.8, z_top=0.05, mat_key="concrete")
    # Long East fin lawn strip (X[-296.3..-292.2], Y[186.8..214.5]) with 4 golden-green multi-stem trees
    b.add_curbed_lawn(-296.3, -292.2, 186.8, 214.5, curb_sides="SEN", z_lawn=0.07, z_curb=0.16)
    for ti, ty in enumerate((190.0, 197.0, 204.0, 210.8)):
        b.add_broadleaf_tree(-293.6, ty, z0=0.07, height=5.0 + 0.3 * (ti % 2), crown_r=2.1, species="gold_accent", seed=2911 + ti, multi_stem=3)
    # Large overhanging Camphor east of road (clear of 42 X=-278.1 & apron Y=189.2)
    b.add_broadleaf_tree(-284.8, 183.5, z0=0.04, height=8.2, crown_r=3.6, species="camphor", seed=2916)

    # --- 5. West Side Lawn, Walk & North Rear Service Drive (Stage ends Y=209.2, NE Wing ends Y=214.42) ---
    # Extend West lawn cleanly south to Y=166.85 so zero bare olive triangle at SW corner!
    b.add_curbed_lawn(-326.0, -322.9, 166.85, 209.8, curb_sides="SWN", z_lawn=0.07, z_curb=0.15)
    b.add_dome_shrub(-324.4, 174.5, z0=0.07, radius=0.72, height=0.98, seed=2917)
    b.add_dome_shrub(-324.4, 202.0, z0=0.07, radius=0.75, height=1.02, seed=2918)
    # West concrete path connecting South EW road (Y=166.8) smoothly into cut Pedestrian connection.017 (Y=193.5, Z=0.340)
    b.add_plaza(-329.0, -326.0, 166.8, 191.0, z_top=0.05, mat_key="concrete")
    b.add_road_ramp(-329.0, -325.6, 191.0, 193.6, "y", 0.05, 0.340, mat_key="concrete")
    b.add_broadleaf_tree(-331.5, 173.0, z0=0.04, height=7.4, crown_r=2.9, species="plane", seed=2919)
    b.add_broadleaf_tree(-331.5, 183.5, z0=0.04, height=7.0, crown_r=2.8, species="camphor", seed=2920)
    b.add_streetlamp(-328.8, 181.0, z0=0.05, height=3.1)

    # North rear drive & Stage rear lawn cleanly filling up to Stage wall Y=209.2..209.9 and wrapping NE VIP wing!
    b.add_plaza(-326.5, -313.0, 209.8, 222.5, z_top=0.05, mat_key="concrete")
    b.add_curbed_lawn(-313.0, -304.65, 209.3, 214.5, curb_sides="SW", z_lawn=0.07, z_curb=0.15)
    b.add_curbed_lawn(-313.0, -292.2, 214.5, 221.8, curb_sides="WNE", z_lawn=0.07, z_curb=0.16)
    b.add_broadleaf_tree(-309.5, 217.5, z0=0.07, height=5.2, crown_r=2.1, species="camphor", seed=2921)
    b.add_broadleaf_tree(-299.0, 218.2, z0=0.07, height=4.8, crown_r=1.9, species="gold_accent", seed=2922, multi_stem=2)
    b.add_curbed_lawn(-325.2, -318.8, 215.2, 220.4, curb_sides="SWNE", z_lawn=0.07, z_curb=0.15)
    b.add_broadleaf_tree(-322.0, 217.8, z0=0.07, height=4.5, crown_r=1.8, species="camphor", seed=2923)

    # --- 6. Xianghui Grand Lawn (相辉堂大草坪 X[-319.5..-284.6], Y[96.5..160.2]) ---
    b.add_plaza(-321.8, -319.5, 93.0, 161.2, z_top=0.05, mat_key="plaza")
    b.add_plaza(-319.5, -284.6, 160.2, 161.2, z_top=0.05, mat_key="plaza")
    b.add_plaza(-319.5, -284.6, 93.0, 96.5, z_top=0.05, mat_key="plaza")
    b.add_road_ramp(-306.0, -301.8, 91.2, 93.0, "y", 0.341, 0.05, mat_key="plaza")
    b.add_curbed_lawn(-319.5, -284.6, 96.5, 160.2, curb_sides="SWNE", z_lawn=0.07, z_curb=0.16)
    # 2 full conical Metasequoias at NW & NE corners
    b.add_conifer_tree(-318.0, 158.5, z0=0.07, height=9.8, crown_r=2.2, seed=2930)
    b.add_conifer_tree(-286.2, 158.5, z0=0.07, height=9.5, crown_r=2.1, seed=2931)
    b.add_flowerbed(-316.0, -311.0, 158.5, 159.7, z0=0.07, height=0.36, curbed=False)
    b.add_flowerbed(-293.0, -288.0, 158.5, 159.7, z0=0.07, height=0.36, curbed=False)
    for wi, wy in enumerate((110.0, 122.0, 134.0, 146.0)):
        b.add_broadleaf_tree(-318.2, wy, z0=0.07, height=6.8, crown_r=2.5, species="camphor", seed=2940 + wi)
    for si, sx in enumerate((-316.0, -307.5, -299.0, -290.5)):
        b.add_broadleaf_tree(sx, 98.2, z0=0.07, height=6.5, crown_r=2.4, species="camphor", seed=2950 + si)


def build_43_zibin(b: SurroundingsBuilder) -> None:
    """Reconstruct 43 子彬院 roads, grand open South lawn, plane-tree avenue, courtyards & North rear."""
    # --- 1. Strictly Non-Overlapping Road Ring around 43 子彬院 ---
    # West N-S Dark Asphalt Avenue (X[-284.6..-278.6], Y[83.0..166.4])
    b.add_road_strip(-284.6, -278.6, 83.0, 166.4, z_top=0.04)
    b.add_road_ramp(-284.6, -278.6, 80.5, 83.0, "y", 0.345, 0.04)

    # North E-W Dark Asphalt Road strictly south of HB42_CONTEXT_GradedApron Y=166.4 and stopping cleanly at X=-226.5!
    # Split cleanly around X[-276.2..-272.4] ramp so no overlap on Y[164.7..166.4]
    b.add_road_strip(-278.6, -276.2, 164.7, 166.4, z_top=0.04)
    b.add_road_ramp(-276.2, -272.4, 164.7, 166.4, "y", 0.04, 0.346)
    b.add_road_strip(-272.4, -226.5, 164.7, 166.4, z_top=0.04)
    b.add_road_strip(-278.6, -261.6, 163.5, 164.7, z_top=0.04)
    b.add_road_strip(-248.8, -226.5, 163.5, 164.7, z_top=0.04)
    # North Portico step apron + flanking cheeks (X[-261.6..-248.8], Y[161.4..164.7])
    b.add_plaza(-261.6, -248.8, 161.4, 164.7, z_top=0.05, mat_key="plaza")
    # North road extension east of HB42 Apron (X>-234.2, stopping at -226.5)
    b.add_road_strip(-234.2, -226.5, 166.4, 168.5, z_top=0.04)

    # East N-S Dark Asphalt Perimeter Lane (X[-226.5..-221.5], Y[93.0..168.5])
    b.add_road_strip(-226.5, -221.5, 93.0, 168.5, z_top=0.04)
    b.add_road_ramp(-221.5, -218.0, 125.6, 128.8, "x", 0.04, 0.345)
    b.add_road_ramp(-226.5, -221.5, 90.0, 93.0, "y", 0.345, 0.04)

    # Pedestrian flagstone edge along Zibin South road boundary (Y[93.2..96.0]) & ramp to .023
    b.add_plaza(-278.6, -226.5, 93.2, 96.0, z_top=0.05, mat_key="plaza")
    b.add_road_ramp(-277.8, -274.2, 91.2, 93.2, "y", 0.345, 0.05, mat_key="plaza")

    # --- 2. 43 Grand Open Front Lawn (strictly non-overlapping Y bands aligned to v17 Y=133.80/134.80) ---
    b.add_plaza(-276.5, -260.4, 129.8, 134.85, z_top=0.05, mat_key="plaza")
    b.add_plaza(-250.0, -233.9, 129.8, 134.85, z_top=0.05, mat_key="plaza")
    b.add_plaza(-260.4, -250.0, 127.6, 134.0, z_top=0.05, mat_key="plaza")
    # Main meadow Y[96.0..127.6], left & right flanks strictly Y[127.6..129.8]
    b.add_curbed_lawn(-278.4, -226.7, 96.0, 127.6, curb_sides="SWE", z_lawn=0.07, z_curb=0.16)
    b.add_box("RoadsAndCurbs", "curb", -260.5, -249.9, 127.42, 127.6, -0.10, 0.16, (1.6, 0.4))
    b.add_curbed_lawn(-278.4, -260.5, 127.6, 129.8, curb_sides="WN", z_lawn=0.07, z_curb=0.15)
    b.add_curbed_lawn(-249.9, -226.7, 127.6, 129.8, curb_sides="EN", z_lawn=0.07, z_curb=0.15)
    # Perimeter West & East walks between roads and Zibin facade/courtyard
    b.add_plaza(-278.6, -276.5, 129.8, 161.5, z_top=0.05, mat_key="plaza")
    b.add_plaza(-233.9, -226.5, 129.8, 161.5, z_top=0.05, mat_key="plaza")

    # --- 3. South Front Foundation Planting & Symmetrical Dome Shrubs (zibin-front-panorama.jpg) ---
    b.add_clipped_hedge(-276.0, -261.8, 132.4, 133.1, z0=0.05, height=0.58)
    b.add_clipped_hedge(-248.6, -234.4, 132.4, 133.1, z0=0.05, height=0.58)
    for si, sx in enumerate((-274.2, -269.2, -263.6, -246.8, -241.0, -236.0)):
        rad = 1.02 if si in (1, 4) else 0.86
        b.add_dome_shrub(sx, 131.6, z0=0.05, radius=rad, height=1.22 if si in (1, 4) else 1.05, seed=4301 + si)
    b.add_broadleaf_tree(-261.6, 132.0, z0=0.05, height=2.9, crown_r=1.35, species="camphor", seed=4310)
    b.add_broadleaf_tree(-260.3, 131.6, z0=0.05, height=1.8, crown_r=0.90, species="maple", seed=4311)
    b.add_flowerbed(-261.8, -259.6, 127.8, 128.6, z0=0.05, height=0.36, curbed=False)
    b.add_flowerbed(-250.8, -248.6, 127.8, 128.6, z0=0.05, height=0.36, curbed=False)
    b.add_flowerbed(-277.8, -274.8, 96.6, 97.6, z0=0.07, height=0.38, curbed=False)
    b.add_flowerbed(-230.2, -227.2, 96.6, 97.6, z0=0.07, height=0.38, curbed=False)

    # --- 4. West London Plane Avenue (法国梧桐 along 29/43 boundary road) ---
    for pi, py in enumerate((99.0, 107.2, 115.4, 123.6, 131.8, 140.0, 148.2, 156.4)):
        b.add_broadleaf_tree(-277.3, py, z0=0.06, height=8.4 + 0.3 * (pi % 2), crown_r=3.1, species="plane", seed=4320 + pi)
        if pi % 2 == 1:
            b.add_streetlamp(-278.3, py + 4.0, z0=0.05, height=3.1)
    for pi, py in enumerate((104.0, 117.0, 130.0, 143.0, 155.5)):
        b.add_broadleaf_tree(-285.6, py, z0=0.07, height=8.2, crown_r=3.0, species="plane", seed=4330 + pi)

    # --- 5. East Perimeter Tree Belt & Courtyard Openings (North-South Cedar Gates & Hedges!) ---
    for ei, ey in enumerate((100.0, 111.0, 122.0, 133.5, 145.5, 157.5)):
        b.add_broadleaf_tree(-228.5, ey, z0=0.06, height=8.0 + 0.4 * (ei % 2), crown_r=3.1, species="camphor", seed=4340 + ei)

    # East Courtyard Opening (Y[147.01..150.08] at X=-233.9) & Inner Courtyard Plaza/Soil
    b.add_plaza(-241.3, -233.9, 147.0, 150.1, z_top=0.05, mat_key="plaza")
    b.add_curbed_lawn(-233.9, -227.4, 146.5, 149.8, curb_sides="SWNE", z_lawn=0.07, z_curb=0.15)
    b.add_clipped_hedge(-234.05, -233.58, 147.02, 147.92, z0=0.07, height=1.10)
    b.add_garden_gate(-233.95, -233.75, 148.02, 149.12, z0=0.05, height=1.24)
    b.add_clipped_hedge(-234.05, -233.58, 149.22, 150.06, z0=0.07, height=1.10)
    b.add_dome_shrub(-230.2, 148.1, z0=0.07, radius=0.98, height=1.22, seed=4350)
    b.add_broadleaf_tree(-237.6, 148.6, z0=0.05, height=4.4, crown_r=1.8, species="camphor", seed=4351)

    # West Courtyard Opening mirror (Y[147.01..150.08] at X=-276.5)
    b.add_plaza(-276.5, -269.1, 147.0, 150.1, z_top=0.05, mat_key="plaza")
    b.add_clipped_hedge(-276.55, -276.08, 147.02, 147.92, z0=0.05, height=1.10)
    b.add_garden_gate(-276.45, -276.25, 148.02, 149.12, z0=0.05, height=1.24)
    b.add_clipped_hedge(-276.55, -276.08, 149.22, 150.06, z0=0.05, height=1.10)
    b.add_dome_shrub(-274.2, 146.0, z0=0.05, radius=0.88, height=1.12, seed=4352)
    b.add_broadleaf_tree(-272.4, 148.6, z0=0.05, height=4.4, crown_r=1.8, species="camphor", seed=4353)

    # --- 6. North Rear Planting Flanking North Portico ---
    b.add_curbed_lawn(-276.4, -261.7, 161.4, 163.4, curb_sides="WNE", z_lawn=0.07, z_curb=0.15)
    b.add_curbed_lawn(-248.7, -234.0, 161.4, 163.4, curb_sides="WNE", z_lawn=0.07, z_curb=0.15)
    b.add_clipped_hedge(-274.5, -263.8, 161.8, 162.4, z0=0.07, height=1.10)
    b.add_clipped_hedge(-246.6, -236.0, 161.8, 162.4, z0=0.07, height=1.10)
    b.add_dome_shrub(-262.6, 162.5, z0=0.07, radius=0.85, height=1.15, seed=4360)
    b.add_dome_shrub(-247.8, 162.5, z0=0.07, radius=0.85, height=1.15, seed=4361)
    b.add_broadleaf_tree(-274.5, 162.4, z0=0.07, height=6.4, crown_r=2.5, species="camphor", seed=4362)
    b.add_broadleaf_tree(-235.8, 162.4, z0=0.07, height=6.6, crown_r=2.6, species="camphor", seed=4363)
    b.add_flowerbed(-267.0, -263.8, 162.6, 163.2, z0=0.07, height=0.35, curbed=False)
    b.add_flowerbed(-246.6, -243.4, 162.6, 163.2, z0=0.07, height=0.35, curbed=False)


def main() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    builder = SurroundingsBuilder("Surroundings_Xianghui_Zibin")
    build_29_xianghui(builder)
    build_43_zibin(builder)
    report = builder.finalize_and_export(OUT_BLEND, OUT_GLB)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("BUILD_XIANGHUI_ZIBIN_COMPLETE", report["bytes"], report["tris"])
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
