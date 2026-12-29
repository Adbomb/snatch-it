"""Крысиный король (босс 3 King Squeak, D142 п. 8): сборка частей, кадры рядом с листом. В игре нет.

Лист владельца 2026-12-27 — assets/concepts/refs_bosses/boss3_ratking_ref.jpg, не в git.
Части: ratking2.py — голова, корона, воротник; ratking2_chest.py — грудь, наплечники, цепь, герб; ratking2_staff.py — посох;
ratking2_arms.py — руки; ratking2_belt.py — пояс и набедренник; ratking2_legs.py — ноги; ratking2_cape.py — плащ; ratking2_tail.py — хвост.
Общие формы и RIG — ratking2_forms.py, краски — ratking2_paint.py, шерсть прядями — ratking2_fur.py.

Запуск: tools/blend.sh scripts/blender/bosses2/ratking2_flex.py <папка кадров>
Окружение — как у d107_boss_kit (D107_CHECK, D107_TRIS); KING_ONLY = head,chest,staff,arms,… — собрать только эти части; D107_VIEWS — кадры:
<вид>[:<окно листа x0,y0,x1,y1>] через «;», вид — front, q34, side, back или имя из SHOTS; SAMPLES, PIX — качество; KING_GREY=1 — без росписи.
Зависит от: части выше, d107_boss_kit.py, art_style.py.
"""

import importlib
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import S  # noqa: E402

from z4_stump_boss import cycles  # noqa: E402  (до setup: чужой модуль ставит свой масштаб)

from ratking2_forms import KIT, KP, MID, RIG, SIZE, V  # noqa: E402,F401
from ratking2_paint import EMIT, GLOW, after, colors  # noqa: E402,F401

NAME = "Boss3RatKing2"
FILES = {"head": "ratking2", "chest": "ratking2_chest", "staff": "ratking2_staff", "arms": "ratking2_arms", "belt": "ratking2_belt", "legs": "ratking2_legs", "cape": "ratking2_cape",
         "tail": "ratking2_tail"}
ONLY = os.environ.get("KING_ONLY", ",".join(FILES)).split(",")
FLOAT = () if set(ONLY) == set(FILES) else tuple(RIG)  # собран не весь — части могут стоять отдельно
MODEL = []


def build():
    a = S.Art("Boss3_RatKing2", ring_z0=1.2)
    colors(a)
    for name in ONLY:
        for part in importlib.import_module(FILES[name]).PARTS:
            part(a)
    lost = {p[3] for p in a.parts} - set(RIG)
    assert not lost, f"нет в скелете: {lost}"
    MODEL[:] = [a]
    return a


# вид листа: угол камеры, столбец листа, где ось тела (отступ 0, столбец сбоку MID)
SHEET = {"front": (0, 392), "q34": (-34, 1052), "side": (-88, 1630), "back": (180, 2214)}
FULL = {"front": (20, 170, 700, 1250), "q34": (650, 180, 1400, 1260), "side": (1290, 200, 1980, 1270), "back": (1930, 190, 2560, 1280)}
# кадры не с листа: угол, подъём, точка (отступ, столбец, строка), ширина и высота окна в точках листа, расстояние (стады)
SHOTS = {"hero": (-24, -0.34, (-62, 1560, 505), 800, 800, 16.0), "top34": (-30, 0.55, (0, 1600, 600), 560, 560, 30.0), "back34": (145, 0.12, (0, 1640, 600), 620, 560, 30.0),
         "right34": (38, 0.04, (0, 1590, 600), 620, 560, 30.0), "face": (0, 0.0, (0, 1520, 540), 250, 260, 30.0), "face_q34": (-34, 0.02, (0, 1530, 530), 280, 300, 30.0),
         "face_right": (34, 0.02, (0, 1530, 530), 280, 300, 30.0), "face_low": (-20, -0.3, (0, 1530, 540), 280, 300, 16.0), "eyes": (-16, 0.0, (0, 1510, 535), 130, 100, 30.0),
         "staff": (0, 0.0, (-252, 1408, 330), 260, 380, 30.0), "staff_q34": (-34, 0.02, (-252, 1408, 330), 260, 380, 30.0), "staff_low": (20, -0.3, (-252, 1408, 330), 260, 380, 16.0)}


def window(text):
    """«вид» или «вид:x0,y0,x1,y1» → имя файла, угол, подъём, точка прицела (студы, до поворота), ширина, высота, расстояние."""
    kind, _, box = text.partition(":")
    if kind in SHOTS:
        ang, up, mid, wide, tall, far = SHOTS[kind]
        return kind, ang, up, V(*mid), wide, tall, far
    ang, axis = SHEET[kind]
    x0, y0, x1, y1 = map(float, box.split(",")) if box else FULL[kind]
    right = Matrix.Rotation(math.radians(-ang), 3, "Z") @ Vector((1, 0, 0))
    mid = V(0, MID, (y0 + y1) / 2) + right * ((x0 + x1) / 2 - axis) * KP
    return kind + ("_" + box.replace(",", "_") if box else ""), ang, 0.0, mid, x1 - x0, y1 - y0, 40.0


def views(prev, obj, out):
    """Кадры с тех же сторон и в тех же окнах, что на листе; камера далеко — перспектива слабая, как у листа."""
    if not os.environ.get("KING_GREY"):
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
    KIT.run(sys.modules[__name__], "ratking2")
