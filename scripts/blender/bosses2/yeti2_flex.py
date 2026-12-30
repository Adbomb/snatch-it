"""Йети (босс 5, D142): модель целиком — сборка частей, скелет, кадры рядом с листом. В игре нет.

Части: yeti2.py — голова; yeti2_body.py — туловище, мантия, плечи и верх рук; yeti2_arms.py — наручи и кисти; yeti2_legs.py — ноги, пояс, хвост;
yeti2_block.py — серая болванка нижней половины (была для замеров). Позы — yeti2_poses.py.
Общие формы и RIG — yeti2_forms.py, краски — yeti2_paint.py.

Запуск: tools/blend.sh yeti2_flex.py <папка кадров>
Окружение — как у d107_boss_kit (D107_CHECK, D107_TRIS); YETI_ONLY = main,body — собрать только эти части (по умолчанию main,body,arms,legs);
D107_VIEWS — кадры: <вид>[:<окно листа x0,y0,x1,y1>] через «;», вид — front, q34, side, back или имя из SHOTS; YETI_GREY=1 — серая глина.
Зависит от: части выше, d107_boss_kit.py, art_style.py.
"""

import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import KIT, S, SIDES, V  # noqa: E402,F401

from z4_stump_boss import cycles  # noqa: E402  (до setup: чужой модуль ставит свой масштаб)

import yeti2_forms as F  # noqa: E402
import yeti2_paint as P  # noqa: E402,F401
from yeti2_forms import CY, GROUND, KP, RIG, SIZE  # noqa: E402,F401
from yeti2_cull import make  # noqa: E402
from yeti2_paint import EMIT, GLOW, after, colors  # noqa: E402,F401

F.KIT.setup(KP, CY, GROUND)
KIT.BUDGET = 12000
KIT.cull = make(KIT)  # тот же отбор, в разы быстрее; только в этом запуске
NAME = "Boss5Yeti2"
ONLY = os.environ.get("YETI_ONLY", "main,body,arms,legs").split(",")
MODULES = [importlib.import_module("yeti2" + ("" if n == "main" else "_" + n)) for n in ONLY]
MODEL = []


def build():
    F.reset()
    a = S.Art("Boss5_Yeti2", ring_z0=1.2)
    colors(a)
    for mod in MODULES:
        for part in mod.PARTS:
            part(a)
    lost = {p[3] for p in a.parts} - set(RIG)
    assert not lost, f"нет в скелете: {lost}"
    a.shapes = [([v.co.copy() for v in bm.verts], [([v.co.copy() for v in f.verts], f.normal.copy()) for f in bm.faces], key, g) for bm, key, _, g in a.parts]
    MODEL[:] = [a]
    return a


# вид листа: угол камеры, столбец листа, где ось тела
SHEET = {"front": (0, 428), "q34": (-34, 1006), "side": (-89, 1560), "back": (180, 2234)}
FULL = {"front": (130, 430, 730, 1080), "q34": (740, 430, 1290, 1080), "side": (1290, 430, 1790, 1080), "back": (1940, 430, 2530, 1080)}
# кадры не с листа: угол, подъём, точка (отступ, столбец, строка), ширина и высота окна в точках листа, расстояние (стады)
SHOTS = {"hero": (-26, -0.32, (0, 1480, 640), 560, 420, 20.0), "right34": (38, 0.03, (0, 1480, 620), 520, 420, 30.0), "back34": (140, 0.12, (0, 1560, 640), 520, 420, 30.0), "top34": (-30, 0.6, (0, 1540, 620), 520, 420, 30.0),
         "face": (0, 0.02, (0, 1390, 620), 230, 290, 60.0), "face_q34": (-34, 0.03, (0, 1390, 620), 230, 290, 60.0), "belly": (-50, 0.0, (40, 1480, 760), 220, 150, 60.0), "fur": (-62, 0.12, (170, 1540, 640), 190, 190, 30.0),
         "fur_back": (152, 0.12, (70, 1620, 640), 230, 230, 30.0), "mouth": (-24, -0.2, (0, 1360, 650), 110, 110, 24.0), "side_right": (89, 0.03, (0, 1540, 620), 400, 400, 60.0), "flank": (122, 0.02, (0, 1600, 765), 250, 170, 40.0)}


def window(text):
    """«вид» или «вид:x0,y0,x1,y1» → имя файла, угол, подъём, точка прицела (студы, до поворота), ширина, высота, расстояние."""
    kind, _, box = text.partition(":")
    if kind in SHOTS:
        ang, up, mid, wide, tall, far = SHOTS[kind]
        return kind, ang, up, V(*mid), wide, tall, far
    ang, axis = SHEET[kind]
    x0, y0, x1, y1 = map(float, box.split(",")) if box else FULL[kind]
    right = Matrix.Rotation(math.radians(-ang), 3, "Z") @ Vector((1, 0, 0))
    mid = V(0, CY, (y0 + y1) / 2) + right * ((x0 + x1) / 2 - axis) * KP
    return kind + ("_" + box.replace(",", "_") if box else ""), ang, 0.03, mid, x1 - x0, y1 - y0, 90.0  # лист нарисован почти без перспективы


def views(prev, obj, out):
    """Расписать модель, снять кадры D107_VIEWS; YETI_SAVE=<файл.blend> — вместо кадров сохранить сцену: кадры потом снимает yeti2_shots.py."""
    after(obj, MODEL[0])
    names = list(RIG)  # чья грань — для поз (yeti2_poses.py)
    obj.data.attributes.new("yeti_part", "INT", "FACE").data.foreach_set("value", [names.index(g) for g in MODEL[0].face_groups])
    obj["yeti_parts"] = json.dumps(names)
    save = os.environ.get("YETI_SAVE")
    if save:
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=save, compress=False)
        return
    shoot(prev, out)


def light(prev):
    """Свет и настройки съёмки: общие для кадров рядом с листом и для поз."""
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    prev.scene.view_settings.exposure = float(os.environ.get("EXPO", -1.2))
    for mat in bpy.data.materials:  # фон — серый, как на листе: на чёрном тёмные ладони не видны, а мех кажется светлее
        if mat.name.startswith("Floor") and mat.use_nodes:
            next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.05, 0.06, 0.075, 1)
    if "Sky" not in bpy.data.objects:  # студия рассчитана на предмет в три студа: верх босса выше ламп — добавлен свет неба
        sky = bpy.data.objects.new("Sky", bpy.data.lights.new("Sky", "SUN"))
        sky.data.energy, sky.data.angle, sky.rotation_euler = float(os.environ.get("SKY", 1.3)), 1.0, (0.35, 0.2, 0)
        prev.scene.collection.objects.link(sky)


def shoot(prev, out, t=None):
    """Кадры с тех же сторон и в тех же окнах, что на листе; камера далеко — перспектива слабая, как у листа."""
    light(prev)
    side = int(os.environ.get("PIX", 1300))  # большая сторона кадра
    t = t or KIT.turntable(prev)
    for text in os.environ.get("D107_VIEWS", "front;q34;side;back").split(";"):
        name, ang, up, mid, wide, tall, far = window(text)
        t.rotation_euler = (0, 0, -math.radians(ang))
        c = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid
        big = max(wide, tall)
        prev.shot(os.path.join(out, f"{name}.png"), c + Vector((0, -far, far * up)), c, 36 * far / (big * KP), (round(side * wide / big), round(side * tall / big)))
    t.rotation_euler = (0, 0, 0)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "yeti2")
