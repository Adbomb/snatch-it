"""Дракон (босс 10, D142): сборка частей, скелет, кадры рядом с листом. В игре нет.

Части: dragon2.py — голова, шея, спина, грудь, плечи; dragon2_wing.py — крылья; dragon2_arms.py — предплечья и кисти; dragon2_legs.py — таз
и ноги; dragon2_tail.py — хвост с булавой; позы — dragon2_poses.py. Формы и RIG — dragon2_forms.py, краски — dragon2_paint.py.
Запуск: tools/blend.sh dragon2_flex.py <папка кадров>
Окружение — как у d107_boss_kit (D107_CHECK, D107_TRIS); DRAGON_ONLY = main,wing,arms,legs,tail — какие части собрать; SAMPLES, PIX — качество и размер;
DRAGON_GREY=1 — всё серым; D107_VIEWS — кадры: <вид>[:<окно листа x0,y0,x1,y1>] через «;», вид — front, q34, side, back или имя из SHOTS.
Зависит от: части выше, d107_boss_kit.py, art_style.py.
"""

import importlib
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import KIT, S, V  # noqa: E402

from z4_stump_boss import cycles  # noqa: E402  (до dragon2_forms: чужой модуль ставит свой масштаб)

from dragon2_forms import GRAD, KP, RIG, SIZE  # noqa: E402,F401
from dragon2_paint import EMIT, GLOW, after, colors, note  # noqa: E402,F401

ONLY = os.environ.get("DRAGON_ONLY", "main,wing,arms,legs,tail").split(",")
MODULES = [importlib.import_module("dragon2" + ("" if n == "main" else "_" + n)) for n in ONLY]
MODEL = []


def build():
    a = S.Art("Boss10_Dragon2", ring_z0=1.2)
    GRAD.clear()
    colors(a)
    for mod in MODULES:
        for part in mod.PARTS:
            part(a)
    lost = {p[3] for p in a.parts} - set(RIG)
    assert not lost, f"нет в скелете: {lost}"
    note(a)
    MODEL[:] = [a]
    return a


# вид листа: угол камеры, столбец листа, где ось тела (отступ 0, столбец сбоку 1500)
SHEET = {"front": (0, 413), "q34": (-35, 966), "side": (-90, 1500), "back": (180, 2233.5)}
FULL = {"front": (40, 420, 780, 1070), "q34": (760, 420, 1370, 1070), "side": (1265, 410, 2030, 1080), "back": (1905, 420, 2560, 1110)}
# кадры не с листа: угол, подъём, точка (отступ, столбец, строка), ширина и высота окна в точках листа, расстояние (стады)
SHOTS = {"low": (-24, -0.44, (40, 1480, 676), 640, 560, 12.0), "low0": (0, -0.44, (0, 1480, 676), 720, 600, 12.0), "throat": (-30, 0.0, (20, 1430, 720), 230, 200, 30.0), "wing": (-22, 0.02, (238, 1690, 632), 310, 440, 30.0), "zoom": (-20, 0.0, (0, 1330, 612), 190, 180, 30.0), "right": (40, 0.05, (0, 1420, 640), 420, 420, 30.0),
         "top": (-30, 0.6, (0, 1430, 620), 460, 420, 30.0), "back34": (145, 0.15, (0, 1500, 650), 480, 480, 30.0), "far": (-28, -0.12, (0, 1500, 700), 1500, 1000, 60.0)}


def window(text):
    """«вид» или «вид:x0,y0,x1,y1» → имя файла, угол, подъём, точка прицела (студы, до поворота), ширина, высота, расстояние."""
    kind, _, box = text.partition(":")
    if kind in SHOTS:
        ang, up, mid, wide, tall, far = SHOTS[kind]
        return kind, ang, up, V(*mid), wide, tall, far
    ang, axis = SHEET[kind]
    x0, y0, x1, y1 = map(float, box.split(",")) if box else FULL[kind]
    right = Matrix.Rotation(math.radians(-ang), 3, "Z") @ Vector((1, 0, 0))
    mid = V(0, 1500, (y0 + y1) / 2) + right * ((x0 + x1) / 2 - axis) * KP
    return kind + ("_" + box.replace(",", "_") if box else ""), ang, 0.0, mid, x1 - x0, y1 - y0, 60.0


def studio(prev):
    """Свет и камера: студия рассчитана на героя вдвое ниже — свет и задник отодвинуты во столько же раз, сила — в квадрат."""
    prev.scene.view_settings.exposure = -0.58
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    prev.cam_data.clip_end = 400
    big = 2.4
    for light, loc in prev.lights:
        light.location = loc * big
        light.rotation_euler = (light.location - Vector((0, 0, 1.5 * big))).to_track_quat("Z", "Y").to_euler()
        light.data.energy, light.data.size = light.data.energy * big * big * (0.45 if light.name.startswith("Rim") else 0.92), light.data.size * big
    next(o for o in prev.scene.objects if o.name.startswith("Floor")).scale = (big,) * 3


def views(prev, obj, out):
    """Кадры с тех же сторон и в тех же окнах, что на листе; камера далеко — перспектива слабая, как у листа."""
    after(obj, MODEL[0])
    studio(prev)
    if os.environ.get("DRAGON_GREY"):  # серая заготовка: силуэт и объёмы без красок
        import bpy
        prev.scene.view_layers[0].material_override = bpy.data.materials.new("Grey")
    pix = int(os.environ.get("PIX", 1300))  # большая сторона кадра
    t = KIT.turntable(prev)
    for text in os.environ.get("D107_VIEWS", "front;q34;side;back").split(";"):
        name, ang, up, mid, wide, tall, far = window(text)
        t.rotation_euler = (0, 0, -math.radians(ang))
        c = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid
        big = max(wide, tall)
        prev.shot(os.path.join(out, f"{name}.png"), c + Vector((0, -far, far * up)), c, 36 * far / (big * KP), (round(pix * wide / big), round(pix * tall / big)))
    t.rotation_euler = (0, 0, 0)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "dragon2")
