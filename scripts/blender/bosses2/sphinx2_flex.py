"""Сфинкс (босс 4, D142): сборка частей, скелет, кадры рядом с листом. В игре нет.

Части: sphinx2.py — голова, платок, кобра, борода, шея; sphinx2_chest.py — воротник, подвеска, щитки, грудь и плечи; sphinx2_wing.py — крыло;
sphinx2_back.py — рёбра, хребет, хвост; sphinx2_fore.py — предплечья и передние лапы; sphinx2_hind.py — задние ноги. Общие формы и RIG —
sphinx2_forms.py, краски — sphinx2_paint.py, позы — sphinx2_poses.py.

Запуск: tools/blend.sh sphinx2_flex.py <папка кадров>
Окружение — как у d107_boss_kit (D107_CHECK, D107_TRIS); SPHINX_ONLY = main,chest,wing,back,fore,hind — какие части собрать; D107_VIEWS — кадры:
<вид>[:<окно листа x0,y0,x1,y1>] через «;», вид — front, q34, side, back или имя из SHOTS; SAMPLES, PIX — качество и размер.
Зависит от: части выше, d107_boss_kit.py, art_style.py.
"""

import importlib
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import KIT, S, V  # noqa: E402

from z4_stump_boss import cycles  # noqa: E402  (до setup: чужой модуль ставит свой масштаб)

from sphinx2_forms import RIG  # noqa: E402,F401
from sphinx2_paint import CY, EMIT, GLOW, GROUND, KP, after, colors  # noqa: E402,F401

KIT.setup(KP, CY, GROUND)
KIT.BUDGET = 12000
NAME, SIZE = "Boss4Sphinx2", 2.0  # в игре: макушка 19,4 стада, длина с хвостом 23,6 (старый Сфинкс — 16,8 и 23,5)
ONLY = os.environ.get("SPHINX_ONLY", "main,chest,wing,back,fore,hind").split(",")
MODULES = [importlib.import_module("sphinx2" + ("" if n == "main" else "_" + n)) for n in ONLY]
MODEL = []


def build():
    a = S.Art("Boss4_Sphinx2", ring_z0=1.2)
    colors(a)
    for mod in MODULES:
        for part in mod.PARTS:
            part(a)
    lost = {p[3] for p in a.parts} - set(RIG)
    assert not lost, f"нет в скелете: {lost}"
    MODEL[:] = [a]
    return a


# вид листа: угол камеры, столбец листа, где ось тела (отступ 0, столбец сбоку 1560)
SHEET = {"front": (0, 392), "q34": (-34, 981), "side": (-87, 1560), "back": (180, 2228)}
FULL = {"front": (40, 440, 740, 1090), "q34": (730, 440, 1330, 1090), "side": (1310, 440, 2030, 1090), "back": (1910, 440, 2500, 1090)}
# кадры не с листа: угол, подъём, точка (отступ, столбец, строка), ширина и высота окна в точках листа, расстояние (стады)
SHOTS = {"hero": (-24, -0.32, (50, 1470, 690), 560, 500, 14.0), "face": (0, 0.03, (0, 1400, 625), 230, 230, 30.0), "face_q34": (-33, 0.05, (0, 1410, 625), 230, 230, 30.0),
         "face_right": (38, 0.05, (0, 1410, 625), 230, 230, 30.0), "face_zoom": (-14, 0.02, (0, 1380, 612), 130, 120, 30.0), "back34": (145, 0.16, (0, 1500, 640), 420, 420, 30.0),
         "top34": (-30, 0.6, (0, 1470, 640), 420, 420, 30.0), "spine34": (150, 0.75, (0, 1660, 800), 330, 330, 30.0), "spine_top": (180, 1.6, (0, 1660, 800), 330, 330, 30.0), "heroR": (24, -0.32, (-50, 1470, 690), 560, 500, 14.0), "eyes": (-24, -0.32, (0, 1390, 610), 170, 150, 14.0), "eyesR": (30, -0.32, (0, 1390, 610), 170, 150, 14.0), "eyes0": (-8, -0.4, (0, 1390, 610), 170, 150, 14.0), "low": (-12, -0.3, (0, 1420, 650), 330, 330, 18.0)}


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
    return kind + ("_" + box.replace(",", "_") if box else ""), ang, 0.0, mid, x1 - x0, y1 - y0, 500.0


def studio(prev):
    """Студия рассчитана на предмет вдвое меньше: свет дальше и сильнее, на крыльях и лапах он ровный."""
    for light, _ in prev.lights:
        light.location, light.data.energy, light.data.size = Vector(light.location) * 1.7, light.data.energy * 2.25, light.data.size * 1.7
    prev.cam_data.clip_end = 900


def views(prev, obj, out):
    """Кадры с тех же сторон и в тех же окнах, что на листе; камера далеко — перспектива слабая, как у листа."""
    after(obj, MODEL[0])
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    side = int(os.environ.get("PIX", 1300))  # большая сторона кадра
    studio(prev)
    t = KIT.turntable(prev)
    for text in os.environ.get("D107_VIEWS", "front;q34;side;back").split(";"):
        name, ang, up, mid, wide, tall, far = window(text)
        t.rotation_euler = (0, 0, -math.radians(ang))
        c = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid
        big = max(wide, tall)
        prev.shot(os.path.join(out, f"{name}.png"), c + Vector((0, -far, far * up)), c, 36 * far / (big * KP), (round(side * wide / big), round(side * tall / big)))
    t.rotation_euler = (0, 0, 0)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "sphinx2")
