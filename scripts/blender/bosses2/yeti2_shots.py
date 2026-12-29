"""Йети (босс 5, D142): кадры из готовой расписанной сцены — без пересборки, поэтому группы кадров можно снимать параллельно.

Запуск: YETI_SAVE=<сцена.blend> tools/blend.sh yeti2_flex.py <папка>, затем D107_VIEWS=… tools/blend.sh yeti2_shots.py <сцена.blend> <папка>.
Зависит от: yeti2_flex.py (окна и кадры), art_style.py (Preview.shot)."""

import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yeti2_flex as X  # noqa: E402

scene, out = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=scene)
prev = X.S.Preview.__new__(X.S.Preview)
prev.scene = bpy.context.scene
prev.cam = prev.scene.camera
prev.cam_data = prev.cam.data
prev.lights = [(o, o.location.copy()) for o in prev.scene.objects if o.type == "LIGHT"]
X.shoot(prev, out)
