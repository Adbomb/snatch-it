"""Барахольщик (босс 2, D142): модель целиком — сборка частей, скелет, кадры рядом с листом. В игре нет.

Части: brute2.py — голова, шарф, грудь, наплечники; brute2_pack.py — рюкзак: ранец, ящики, чемоданы, верёвки; brute2_junk.py — хлам на
нём: шестерни, фонари, труба, бочка, сковорода; brute2_arml.py — левая рука с крюком и цепью; brute2_armr.py — механическая рука;
brute2_legs.py — таз, пояс, юбка, ноги. Общие формы и RIG — brute2_forms.py, краски — brute2_paint.py, позы — brute2_poses.py.

Запуск: blender --background --factory-startup --python brute2_flex.py -- <папка кадров>
Окружение — как у d107_boss_kit (D107_CHECK, D107_TRIS); BRUTE_ONLY = main,pack,junk,arml,armr,legs — собрать только эти части; D107_VIEWS —
кадры: <вид>[:<окно листа x0,y0,x1,y1>] через «;», вид — front, q34, side, back или имя из SHOTS.
Зависит от: части выше, d107_boss_kit.py, art_style.py.
"""

import importlib
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import KIT, S, SIDES, V  # noqa: E402,F401

from z4_stump_boss import cycles  # noqa: E402  (до setup: чужой модуль ставит свой масштаб)

from brute2_forms import RIG  # noqa: E402,F401
from brute2_paint import EMIT, GLOW, KP, after, colors  # noqa: E402,F401

NAME, SIZE, POSES = "Boss2Brute2", 1.872, "brute2_poses"  # SIZE: в игре макушка в стойке 13,9 стада, с рюкзаком 19,4 (владелец 2026-12-29)
ONLY = os.environ.get("BRUTE_ONLY", "main,pack,junk,arml,armr,legs").split(",")
MODULES = [importlib.import_module("brute2" + ("" if n == "main" else "_" + n)) for n in ONLY]
MODEL = []


def build():
    a = S.Art("Boss2_Brute2", ring_z0=1.2)
    colors(a)
    for mod in MODULES:
        for part in mod.PARTS:
            part(a)
    lost = {p[3] for p in a.parts} - set(RIG)
    assert not lost, f"нет в скелете: {lost}"
    MODEL[:] = [a]
    return a


# вид листа: угол камеры, столбец листа, где ось тела (отступ 0, столбец сбоку 1560)
SHEET = {"front": (0, 370), "q34": (-34, 1000), "side": (-86, 1560), "back": (180, 2212)}
FULL = {"front": (40, 280, 730, 1230), "q34": (700, 280, 1310, 1240), "side": (1260, 270, 1920, 1230), "back": (1880, 270, 2540, 1220)}
# кадры не с листа: угол, подъём, точка (отступ, столбец, строка), ширина и высота окна в точках листа, расстояние (стады)
SHOTS = {"hero": (-24, -0.2, (0, 1570, 760), 900, 980, 22.0), "top34": (-30, 0.55, (0, 1580, 720), 800, 900, 30.0), "back34": (145, 0.12, (0, 1600, 750), 800, 980, 30.0),
         "right34": (40, 0.05, (0, 1560, 755), 800, 980, 30.0), "face": (0, 0.03, (0, 1400, 670), 300, 320, 30.0), "face_q34": (-33, 0.05, (0, 1424, 670), 300, 320, 30.0),
         "face_side": (-84, 0.0, (0, 1450, 670), 310, 320, 30.0), "face_zoom": (-14, 0.02, (0, 1400, 652), 170, 160, 30.0), "face_right": (40, 0.05, (0, 1424, 670), 300, 320, 30.0)}


def window(text):
    """«вид» или «вид:x0,y0,x1,y1» → имя файла, угол, подъём, точка прицела (студы, до поворота), ширина, высота, расстояние."""
    kind, _, box = text.partition(":")
    if kind in SHOTS:
        ang, up, mid, wide, tall, far = SHOTS[kind]
        return kind, ang, up, V(*mid), wide, tall, far
    ang, axis = SHEET[kind]
    x0, y0, x1, y1 = map(float, box.split(",")) if box else FULL[kind]
    right = Matrix.Rotation(math.radians(-ang), 3, "Z") @ Vector((1, 0, 0))
    mid = V(0, 1560, (y0 + y1) / 2) + right * ((x0 + x1) / 2 - axis) * KP
    return kind + ("_" + box.replace(",", "_") if box else ""), ang, 0.03, mid, x1 - x0, y1 - y0, 30.0


def views(prev, obj, out):
    """Кадры с тех же сторон и в тех же окнах, что на листе; камера далеко — перспектива слабая, как у листа."""
    after(obj, MODEL[0])
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    side = int(os.environ.get("PIX", 1300))  # большая сторона кадра
    t = KIT.turntable(prev)
    for text in os.environ.get("D107_VIEWS", "front;q34;side;back").split(";"):
        name, ang, up, mid, wide, tall, far = window(text)
        t.rotation_euler = (0, 0, -math.radians(ang))
        c = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid
        big = max(wide, tall)
        prev.shot(os.path.join(out, f"{name}.png"), c + Vector((0, -far, far * up)), c, 36 * far / (big * KP), (round(side * wide / big), round(side * tall / big)))
    t.rotation_euler = (0, 0, 0)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "brute2")
