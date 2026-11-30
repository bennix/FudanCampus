
"""Generate the editable source and web model for building 16."""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from asset_protection import assert_export_allowed
from course_geometry import batch_details, box, material, mesh
from export_modular import export_modular
from yifu_geometry import build_yifu

assert_export_allowed("16")
bpy.ops.wm.read_factory_settings(use_empty=True)
build_yifu(0, 0, box, material, mesh, bpy.context.scene.collection, bpy)
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "assets/buildings/16.blend"))
batch_details("16", "逸夫楼")
export_modular("16", local_scene=True, source="IMG_5807–5817; normalized map; rear elevations inferred")
