
"""Generate the editable source and web model for building 38."""
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from asset_protection import assert_export_allowed
from course_geometry import batch_details
from export_modular import export_modular
from hospital_geometry import build_hospital

assert_export_allowed("38")
bpy.ops.wm.read_factory_settings(use_empty=True)
build_hospital()
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "assets/buildings/38.blend"))
batch_details("38", "校医院")
export_modular("38", local_scene=True, source="IMG_5797–5806; normalized map; concealed elevations inferred")
