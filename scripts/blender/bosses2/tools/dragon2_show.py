"""Дракон рядом с новым псом и героем в одном масштабе; издалека днём и в грозу (по образцу brute2_show.py).

Запуск: tools/blend.sh tools/dragon2_show.py <папка модуля> <папка кадров> "pair;far_day;far_storm"
"""
import math
import os
import sys
import types

i = sys.argv.index("--")
src, out, names = sys.argv[i + 1 : i + 4]
R = "C:/Users/uzhgb/snatch-it/scripts/blender/bosses2"
sys.path[:0] = [src, R]
os.makedirs(out, exist_ok=True)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

DOG = "C:/Users/uzhgb/snatch-it-tools/bosses2/Boss1Dog2Fur.blend"
WIDE, HIGH, MID = 86.0, 50.0, 20.5  # окно кадра «рядом с псом» в стадах и высота прицела
bpy.ops.wm.open_mainfile(filepath=DOG)
sc = bpy.context.scene
for o in list(sc.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)
text = open(R + "/boss_motion_show.py", encoding="utf-8").read().rsplit("main()", 1)[0]
show = types.ModuleType("show")
show.__file__ = R + "/boss_motion_show.py"
exec(compile(text, "show", "exec"), show.__dict__)
boss = show.Boss(sc, "Boss1Dog2Fur")
import dragon2_poses as Q  # noqa: E402

SIZE = 4.0
K = 1 / SIZE
for n, o in boss.parts.items():
    o.hide_render = n.startswith("Eyelid")
frame = {n: [*boss.pivot[n], 0, 0, 0, 1] for n in boss.parts}


def dog(x, y, turn):
    boss.put(frame, 1.0)
    m = Matrix.Translation((x * K, y * K, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(K, 4)
    for o in boss.parts.values():
        o.matrix_world = m @ o.matrix_world


boss.put(frame, 1.0)
bpy.context.view_layer.update()
zs = [(o.matrix_world @ v.co).z for o in boss.parts.values() for v in o.data.vertices]
print("DRAGON_DOG низ, верх", round(min(zs), 2), round(max(zs), 2))
col = bpy.data.collections.new("b")
sc.collection.children.link(col)
b = Q.Dragon(col)
b.put(Q.lay(*Q.POSES["stand"]()))
top = {p: max(b.obj.data.vertices[i].co.z for i in b.of[p]) * SIZE for p in ("Head", "Finger1L")}
print("DRAGON_SIZE в стойке: рога %.1f, крылья %.1f; по листу: рога %.1f, крылья %.1f" % (top["Head"], top["Finger1L"], *(max(b.rest[i].z for i in b.of[p]) * SIZE for p in ("Head", "Finger1L"))))
hero = []


def cube(size, mid, m):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.scale, o.location = Vector(size) * K, Vector(mid) * K
    o.data.materials.append(m)
    hero.append(o)


Y, B, G = show.flat("skin", (0.93, 0.72, 0.05)), show.flat("shirt", (0.03, 0.25, 0.72)), show.flat("pants", (0.16, 0.42, 0.10))
cube((2, 1, 2), (0, 0, 3), B)
cube((1.15, 1.15, 1.15), (0, 0, 4.6), Y)
for s in (-1, 1):
    cube((0.95, 1, 2), (s * 1.5, 0, 3), Y)
    cube((0.95, 1, 2), (s * 0.5, 0, 1), G)
bpy.context.view_layer.update()
home = {o.name: o.matrix_world.copy() for o in hero}


def man(x, y, turn):
    m = Matrix.Translation((x * K, y * K, 0)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for o in hero:
        o.matrix_world = m @ home[o.name]


Q.cycles(sc)
sc.view_settings.view_transform = "Standard"
cam = bpy.data.cameras.new("c")
co = bpy.data.objects.new("c", cam)
sc.collection.objects.link(co)
cam.clip_end = 900


def aim(eye, look):
    co.location = Vector(eye) * K
    co.rotation_euler = (Vector(eye) - Vector(look)).to_track_quat("Z", "Y").to_euler()


def shot(name, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)


made = []


def scene(kind):
    for o in made:
        bpy.data.objects.remove(o)
    made.clear()
    old = set(bpy.data.objects)
    if kind == "studio":
        Q.F.studio(Q.S.Preview(sc.collection))
    else:
        show.world(sc, kind == "storm")
        sc.view_settings.exposure = 0
        for o in set(bpy.data.objects) - old:
            if o.type == "MESH":
                o.scale, o.location = Vector(o.scale) * K, Vector(o.location) * K
    made.extend(set(bpy.data.objects) - old)
    sc.camera = co
    sc.cycles.samples = int(os.environ.get("SAMPLES", 32))


for name in names.split(";"):
    if name == "pair":
        scene("studio")
        b.obj.matrix_world = Matrix.Translation((10 * K, 0, 0)) @ Matrix.Rotation(math.radians(-24), 4, "Z")
        dog(-33, -4, 24)
        man(-22.5, -6, 0)
        cam.type, cam.ortho_scale = "ORTHO", WIDE * K
        aim((0, -160, MID + 160 * math.tan(0.07)), (0, 0, MID))
        shot("pair", 2400, round(2400 * HIGH / WIDE))
    else:  # far_day, far_storm
        scene(name.split("_")[1])
        b.obj.matrix_world = Matrix.Rotation(math.radians(-30), 4, "Z")
        dog(2000, 0, 0)
        man(-12, -24, 150)
        cam.type, cam.sensor_fit, cam.angle = "PERSP", "VERTICAL", math.radians(40)
        aim((0, -float(os.environ.get("FAR", 150)), 12), (0, 0, 19))
        shot(name, 1280, 720)
