"""Йети (босс 5, D142): издалека, как его видит игрок, — днём и в грозу, маленькой картинкой. Ног ещё нет, поэтому в кадре только верх.

Запуск: tools/blend.sh yeti2_far.py <сцена.blend> <папка> [day;storm]. Окружение: FAR — расстояние в студах игры (110), TURN — поворот босса, градусы.
Зависит от: yeti2_forms.py (размер в игре), boss_motion_show.py (небо, земля и свет показа, берётся как есть)."""

import math
import os
import sys
import types

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from yeti2_forms import SIZE  # noqa: E402
from z4_stump_boss import cycles  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
scene, out, kinds = args[0], args[1], (args[2] if len(args) > 2 else "day;storm").split(";")
with open(os.path.join(HERE, "boss_motion_show.py"), encoding="utf-8") as f:
    text = f.read().rsplit("main()", 1)[0]
show = types.ModuleType("show")
show.__file__ = os.path.join(HERE, "boss_motion_show.py")
exec(compile(text, "show", "exec"), show.__dict__)  # сценарий запускает показ сам — берём из него только небо и свет
K = 1 / SIZE
for kind in kinds:
    bpy.ops.wm.open_mainfile(filepath=scene)
    sc = bpy.context.scene
    body = max((o for o in sc.objects if o.type == "MESH"), key=lambda o: len(o.data.attributes.get("yeti_uv").data) if o.data.attributes.get("yeti_uv") else 0)
    for o in list(sc.objects):
        if o != body and o.type != "EMPTY":
            bpy.data.objects.remove(o)
    old = set(bpy.data.objects)
    show.world(sc, kind == "storm")
    for o in set(bpy.data.objects) - old:
        if o.type == "MESH":
            o.scale, o.location = Vector(o.scale) * K, Vector(o.location) * K
    body.parent = None
    body.matrix_world = Matrix.Rotation(math.radians(float(os.environ.get("TURN", -28))), 4, "Z")
    cycles(sc)
    sc.cycles.samples = int(os.environ.get("SAMPLES", 48))
    sc.view_settings.view_transform, sc.view_settings.exposure = "Standard", 0
    cam = bpy.data.cameras.new("far")
    co = bpy.data.objects.new("far", cam)
    sc.collection.objects.link(co)
    sc.camera, cam.clip_end = co, 900
    far = float(os.environ.get("FAR", 110)) * K
    co.location, look = Vector((0, -far, 6 * K)), Vector((0, 0, 19 * K))
    co.rotation_euler = (co.location - look).to_track_quat("Z", "Y").to_euler()
    cam.sensor_fit, cam.angle = "VERTICAL", 2 * math.atan(9.5 / 110)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 480, 320, 100
    sc.render.filepath = os.path.join(out, "far_" + kind + ".png")
    bpy.ops.render.render(write_still=True)
