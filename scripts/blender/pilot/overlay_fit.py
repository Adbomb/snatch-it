"""Сверка с референсом (D99 v5): кадры-маски для подбора камеры и итоговый кадр, подогнанный под референс.

Зависит от: модуля существа (build), art_style.Preview. Проценты совпадения и лист наложения считает
`scripts/review/silhouette_iou.py`; весь цикл — `scripts/review/overlay_round.py`.

  blender -b --factory-startup --python overlay_fit.py -- <repo> <module> <out> grid "<yaws>" "<zs>" "<lenses>"
      → out/m_<yaw>_<z>_<lens>.png: силуэт (альфа) в половину размера референса, Workbench, без пола.
  blender ... -- <repo> <module> <out> final <yaw> <z> <lens> <shift_x> <shift_y> <W> <H>
      → out/ren.png (студия с полом, для пары) и out/ren_a.png (прозрачный фон — для наложения на референс).
Камера: модель стоит в начале координат и повёрнута на yaw, глаз — (0, −16, z), взгляд — в середину роста.
"""
import importlib
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
REPO, MODULE, OUT, MODE = argv[0], argv[1], argv[2], argv[3]
HERE = os.path.join(REPO, "scripts", "blender", "pilot")
for p in (HERE, os.path.join(HERE, "..", "concepts510"), os.path.join(HERE, "..")):
    sys.path.insert(0, p)
os.makedirs(OUT, exist_ok=True)
import art_style as S  # noqa: E402

MOD = importlib.import_module(MODULE)
DIST = 16.0


def bounds(objs):
    co = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return (Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)]))


bpy.ops.wm.read_factory_settings(use_empty=True)
res = MOD.build("idle")
objs = res["objects"]
col = bpy.data.collections["Concept"]
lo, hi = bounds(objs)
rig = bpy.data.objects.new("Rig", None)
col.objects.link(rig)
rig.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
bpy.context.view_layer.update()
for o in objs:
    mw = o.matrix_world.copy()
    o.parent = rig
    o.matrix_world = mw
rig.location = (0, 0, 0)
H = hi.z - lo.z
print("SIZE idle", round(H, 2), "tris", res["stats"]["tris"])
prev = S.Preview(col)
F = 1.3
for i, (light, loc) in enumerate(prev.lights):
    light.data.energy *= F * F
    prev.lights[i] = (light, loc * F)
prev.aim_lights(Vector((0, 0, 0)))
scene = bpy.context.scene
scene.render.image_settings.color_mode = "RGBA"
target = Vector((0.0, 0.0, H * 0.5))


def aim(yaw, z, lens, sx=0.0, sy=0.0):
    rig.rotation_euler = (0, 0, math.radians(yaw))
    eye = Vector((0.0, -DIST, z))
    prev.cam.location = eye
    prev.cam.rotation_euler = (eye - target).to_track_quat("Z", "Y").to_euler()
    prev.cam_data.lens = lens
    prev.cam_data.shift_x, prev.cam_data.shift_y = sx, sy
    bpy.context.view_layer.update()


if MODE == "grid":
    yaws = [float(v) for v in argv[4].split(",")]
    zs = [float(v) for v in argv[5].split(",")]
    lenses = [float(v) for v in argv[6].split(",")]
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = 402, 327
    bpy.data.objects["Floor"].hide_render = True
    for yaw in yaws:
        for z in zs:
            for lens in lenses:
                aim(yaw, z, lens)
                scene.render.filepath = os.path.join(OUT, f"m_{yaw:g}_{z:g}_{lens:g}.png")
                bpy.ops.render.render(write_still=True)
    print("GRID_OK", len(yaws) * len(zs) * len(lenses))
else:
    yaw, z, lens, sx, sy = (float(v) for v in argv[4:9])
    W, Hh = int(argv[9]), int(argv[10])
    scene.render.resolution_x, scene.render.resolution_y = W, Hh
    aim(yaw, z, lens, sx, sy)
    scene.render.filepath = os.path.join(OUT, "ren.png")
    bpy.ops.render.render(write_still=True)
    scene.render.film_transparent = True
    bpy.data.objects["Floor"].hide_render = True
    scene.render.filepath = os.path.join(OUT, "ren_a.png")
    bpy.ops.render.render(write_still=True)
    print("FINAL_OK")
