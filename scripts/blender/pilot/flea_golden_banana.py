"""Концепт Э3, зона 2 «Барахолка», пачка 1 (D94): «Золотой банан» (GoldenBanana, Common) — ожившая находка, двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног и рук для разметки скелета и точку
EyeCam.
Идея (docs/MONSTER_PLAN.md §4, Барахолка: «банан на 2 ногах, кожура — руки и чуб»): находка ожила сама — это не зверь
в костюме банана, а сам золотой банан, наполовину очищенный. Низ — пузатая золотая кожура ярусами D39 с заметным
изгибом (живот вперёд, низ и макушка откинуты назад), верх — кремовая мякоть, на ней лицо: глаза с белками, веки с
прищуром, улыбка. Очищенные лепестки кожуры: два боковых — руки (плечо + предплечье, снаружи бледная изнанка, золото
с исподу), короткий передний — «слюнявчик», задний не очищен — тянется по затылку и загибается вперёд чубом с
плодоножкой, зачёсанным набок. Красная бархатная подушка находки стала тапочками с золотой кисточкой.
Гэг «застегнулся»: лепестки-руки захлопываются вверх вдоль мякоти, слюнявчик поднимается до носа, чуб падает на
лоб — стоит «обычный целый банан», из щели бегают глаза. Свечения и искр нет (Common, D79/D80).

Части — отдельные объекты (шаблон D78, имена MONSTER_PIPELINE §4): Body, Jaw, Lids, Quiff (чуб с плодоножкой), Bib
(передний лепесток), ArmUpperL/R, ArmLowerL/R + ноги 2 × (Thigh + Shin + Foot) = 15 (ориентир двуногого ≈ 14–18).
Колено — двухзвенная IK от бедра к лодыжке в плоскости y–z, сгиб вперёд. 1 единица = 1 стад × K.
Точки вращения для SPECS (pilot_prod/build.py): BODY_C, JAW_C, QUIFF_C, BIB_C, SHOULDER.
Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender (bpy, mathutils) и scripts/blender/concepts510/ck.py (детали D39 поверх art_style.py).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import bpy  # noqa: E402
import ck as C  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S  # art_style: Art, octagon

# Фаски в концепте — только на крупных деталях (размер ≥ BEVEL_MIN), как у существ Свалки: в модели фасок нет
# (pilot_prod/build.py выключает их), счёт треугольников на листе близок к модели.
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "GoldenBanana"
NAME_RU = "Золотой банан"
RARITY = "Common"
ZONE = 2
NOTES = [
    "Идея: «ожившая вещь» (D94) — сам золотой банан с барахолки встал на ноги, наполовину очищенный. Низ — пузатая "
    "золотая кожура ярусами D39, верх — кремовая мякоть с лицом. Не зверь в костюме: тело, руки и чуб — это сам банан "
    "и его кожура. Читается с одного взгляда: полуочищенный банан в бархатных тапочках.",
    "Силуэт: короткий и пузатый (высота тела ≈ 1.3 ширины), изгиб полумесяцем (v4, D95) — живот вперёд, низ и макушка "
    "откинуты назад; по бокам свисают лепестки кожуры — руки с локтем; спереди короткий широкий лепесток-слюнявчик; сзади "
    "кожура не снята — по затылку поднимается и загибается вперёд толстым чубом с плодоножкой, зачёсанным набок; ноги "
    "расставлены широко, ступни — красные подушечки. Сзади (v4, D95) — не «гладкая капсула»: два лепестка кожуры "
    "свисают по диагоналям спины с отогнутыми кончиками, на спине коричневые пятнышки спелости, два ребра кожуры и "
    "чуб набок. Хвостика нет (v3: выступ с тёмным кончиком внизу спины читался плохо).",
    "Морда и эмоция: самодовольный франт — круглые глаза с белками (вокруг — узкая тень, без «оправ»: не очки), веки "
    "(часть Lids) прикрыты на треть — прищур; рот — улыбка-трапеция с язычком (нижняя часть — Jaw), румянец. Лицо "
    "целиком на одном ярусе мякоти, чуть откинуто вверх — хорошо видно камере игрока сверху.",
    "От находки: золото кожуры (F7C531 / D99A16), блик вдоль живота, коричневая плодоножка с тёмным срезом; красная "
    "бархатная подушка с золотой кисточкой стала тапочками. Подставки и таблички нет. Золото — просто цвет находки: "
    "без металлического блеска, свечения и искр (Common).",
    "Ноги: двуногое по шаблону D78 — Thigh (золотая «штанина») + Shin (тонкая коричневая голень, колено-кругляш) + "
    "Foot (бархатная тапочка-подушка с кисточкой на носке); колено сгибается вперёд; видимые ноги ≈ 0.26 роста.",
    "Бег: семенящий бег с фазой полёта (2 шага/с). run_a — контакт: правая нога вперёд на пятку, левая толкается "
    "носком сзади, тело наклонено вперёд, лепестки-руки машут в противоход ногам, слюнявчик прижат к животу, чуб сдут "
    "назад, рот открыт; run_b — перенос: опорная нога под телом, маховая поджата вперёд-вверх, чуб клюёт вперёд.",
    "Гэг (такт тишины, поза gag; движутся ArmUpper/ArmLower, Bib, Quiff): «застегнулся» — банан приседает, оба "
    "лепестка-руки захлопываются вверх вдоль мякоти золотом наружу, слюнявчик встаёт воротником до носа, чуб падает "
    "на лоб: стоит «обычный целый банан», в щели бегают глаза. Рост в жесте меньше, чем в покое; эффектов и свечения "
    "нет.",
    "Вид глазами (pov = run_a): EyeCam на высоте глаз, впереди живота и слюнявчика — в кадре дорога, у краёв мелькают "
    "кончики лепестков-рук. POV_PITCH 9°, POV_LENS 14 мм (камера игры).",
    "Модерация и оригинальность: людей, черепов, оружия, надписей и логотипов нет. Банан не читается непристойно: "
    "пузатый и короткий, верх мякоти плоский и закрыт чубом набок, выступов снизу и сзади нет, по бокам руки, ноги "
    "широко. Не похож на известных бананов: лицо на мякоти, а не на кожуре; руки — лепестки, а не палочки и не "
    "человеческие руки; не человечек-банан, не банан в пижаме, не кот в банане; очков и комбинезона нет (v3: тёмные "
    "гнёзда глаз убраны — читались оправой).",
    "Части и родители (15): Body ← Root; Jaw, Lids, Quiff, Bib ← Body; ArmUpperL/R ← Body; ArmLowerL/R ← ArmUpperL/R; "
    "ThighL/R ← Body; ShinL/R ← ThighL/R; FootL/R ← ShinL/R. Полоска кожуры на затылке, рёбра на спине и блики — "
    "часть Body.",
]
PALETTE = {
    "gold": "F7C531",  # кожура (кольца D39)
    "gold2": "D99A16",  # нижний ярус, рёбра кожуры на спине, «штанины»
    "shine": "FFF6C8",  # блик золота вдоль живота
    "peelIn": "FFE38A",  # изнанка кожуры (лепестки снаружи, кромка «чашки»)
    "flesh": "FFEFBE",  # мякоть — лицо
    "socket": "F3DCA0",  # узкая тень вокруг глаза (v3: широкие тёмные гнёзда читались оправой очков)
    "fleshD": "E9C877",  # веки
    "stem": "8A5A12",  # плодоножка, голени
    "tip": "4A3010",  # срез плодоножки, колени
    "velvet": "C62828",  # тапочки — бархатная подушка находки
    "velvetD": "9E1B1B",  # подошва тапочки
    "tassel": "F2C230",  # кисточка на носке
    "white": "FFFDF4",  # белки глаз
    "dark": "2A1A12",  # зрачки
    "glint": "FFFFFF",  # блик глаза
    "mouth": "6B2A3A",  # рот
    "tongue": "FF8FA3",  # язычок
    "cheek": "FFB08A",  # румянец
    "spot": "7A4A14",  # коричневые пятнышки спелости на спине (D95)
}
RINGS = {"gold"}  # кольца D39 — на кожуре

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
RY = 0.9  # глубина яруса = RY × ширина
CUT = 0.36  # срез углов восьмигранника (доля полуширины)
# Ярусы кожуры и мякоти: (z0, z1, полуширина, сдвиг центра по y) — изгиб банана ступенями: живот вперёд (−y)
# v4 (D95): изгиб сильнее — полумесяц: низ и макушка откинуты назад, живот вперёд
PEEL = ((1.05, 1.27, 0.60, 0.62), (1.27, 1.53, 0.82, 0.24), (1.53, 1.81, 0.90, -0.14), (1.81, 2.09, 0.92, -0.42),
        (2.09, 2.35, 0.86, -0.52))
# v2: мякоть ближе к переднему краю «чашки» (поднятый слюнявчик прилегает к лицу), макушка шире и тупее
FLESH = ((2.29, 3.09, 0.68, -0.36), (3.09, 3.25, 0.62, 0.0), (3.25, 3.37, 0.52, 0.26))
PEEL_Z = PEEL[-1][1]  # кромка «чашки» кожуры
TOP_Z = FLESH[-1][1]
FACE_R, FACE_YC = FLESH[0][2], FLESH[0][3]
FACE_Y = FACE_YC - FACE_R * RY  # лицевая плоскость мякоти
BACK_SHELL = 0.42  # полоска кожуры на затылке: часть яруса позади yc + BACK_SHELL × полуширина
BODY_C = Vector((0.0, 0.0, 1.5))  # точка наклона тела
EYE_X, EYE_Z, EYE_R, EYE_D = 0.25, 2.84, 0.17, 0.045
PUPIL = 0.55
LID_MAX = 0.45
MOUTH_Z = 2.55  # верх нижней челюсти
JAW_C = Vector((0.0, FACE_Y + 0.9, MOUTH_Z))  # ось челюсти глубоко в голове: перед идёт почти вниз
QUIFF_C = Vector((0.0, FLESH[-1][3] + FLESH[-1][2] * RY - 0.05, TOP_Z))  # шарнир чуба на затылке
BIB_C = Vector((0.0, PEEL[-1][3] - PEEL[-1][2] * RY - 0.11, PEEL_Z - 0.03))  # шарнир слюнявчика на кромке
BIB_LEN = 0.46
SHOULDER = (PEEL[-1][2] + 0.03, PEEL[-1][3], PEEL_Z - 0.03)  # шарнир лепестка-руки на кромке (x — ×сторона)
ARM1, ARM2 = 0.6, 0.58
# v4 (D95): задние лепестки кожуры свисают по диагоналям спины (часть Body): длины, угол от «вверх», загиб кончика
BACK1, BACK2, BACK_A1, BACK_A2 = 0.5, 0.42, 150.0, -30.0
# пятнышки на спине: (ярус кожуры, x, z, размер)
SPOTS = ((1, 0.08, 1.38, 0.09), (1, -0.48, 1.44, 0.07), (2, 0.46, 1.6, 0.08), (2, -0.12, 1.72, 0.1),
         (3, 0.06, 1.96, 0.08), (3, -0.5, 1.9, 0.07), (4, 0.44, 2.2, 0.07), (4, -0.1, 2.24, 0.06))
PETAL_T, PETAL_IN = 0.1, 0.06  # толщина золота и изнанки лепестка
POV_PITCH = 9.0
POV_LENS = 14.0
EYE_Y = -1.5  # EyeCam впереди живота и слюнявчика
FACE_AT = (0.0, FACE_Y, 2.78)  # центр кадра «морда»

# Ноги: бедро в нижнем ярусе кожуры, колено вперёд
HIP_X, HIP_Y, HIP_Z = 0.42, 0.3, 1.2
THIGH, SHIN = 0.58, 0.58
ANK = 0.14  # лодыжка над землёй, когда нога стоит
SOLE_PTS = [(-0.46, -ANK), (0.16, -ANK)]  # (y, z) низа тапочки от лодыжки
TOE = (-0.44, -0.06)
TOE_YAW = 12.0  # носки врозь

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift — подъём тела, pitch — наклон (+ вперёд), yaw — поворот°, jaw — раскрытие рта°, lid — веко, look — взгляд,
# arms — {сторона: (плечо° от «вверх» наружу, локоть° дальше, мах вперёд°)}, bib — слюнявчик° от «вверх» вперёд,
# quiff — чуб° (+ падает на лоб), legs — {сторона: (сдвиг лодыжки по y от бедра, высота лодыжки, носок вверх°)}
_STAND = {"L": (0.0, ANK, 0.0), "R": (0.0, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "yaw": 0.0, "jaw": 0.0, "lid": 0.3, "look": (0.0, -0.15),
             "arms": {"L": (122.0, 36.0, 0.0), "R": (128.0, 34.0, 0.0)}, "bib": 168.0, "quiff": 0.0, "legs": _STAND},
    # контакт: правая нога вперёд на пятку, левая толкается сзади носком; руки в противоход
    "run_a": {"lift": -0.04, "pitch": 9.0, "yaw": 0.0, "jaw": 5.0, "lid": 0.1, "look": (0.0, -0.1),
              "arms": {"L": (108.0, 30.0, 42.0), "R": (112.0, 24.0, -38.0)}, "bib": 172.0, "quiff": -12.0,
              "legs": {"R": (-0.45, ANK + 0.02, 18.0), "L": (0.42, 0.26, -38.0)}},
    # перенос: правая под телом, левая поджата вперёд-вверх; тело выше, чуб клюёт вперёд
    "run_b": {"lift": 0.1, "pitch": 5.0, "yaw": 0.0, "jaw": 3.0, "lid": 0.1, "look": (0.0, -0.1),
              "arms": {"L": (100.0, 34.0, 12.0), "R": (104.0, 30.0, -10.0)}, "bib": 158.0, "quiff": 8.0,
              "legs": {"R": (0.08, ANK, 0.0), "L": (-0.28, 0.5, 15.0)}},
    # гэг «застегнулся»: присел, руки-лепестки вверх вдоль мякоти, слюнявчик до носа, чуб на лоб, глаза вбок
    "gag": {"lift": -0.1, "pitch": 0.0, "yaw": 0.0, "jaw": 0.0, "lid": 0.0, "look": (0.8, 0.0),
            "arms": {"L": (-4.0, -14.0, 0.0), "R": (-4.0, -14.0, 0.0)}, "bib": -20.0, "quiff": 18.0, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Деталь-объект: краски берутся из PALETTE по мере надобности ───────────────────────────────────────────────


class _Part(S.Art):
    """Одна будущая часть Motor6D — свой меш; цвет ключа красится при первой детали этого цвета."""

    def _add(self, bm, key, planes, matrix):
        if key not in self.colors:
            self.paint(key, PALETTE[key], rings=key in RINGS)
        super()._add(bm, key, planes, matrix)


def _part(name, transform):
    a = _Part(f"{ID}_{name}", ring_z0=1.95)
    a.ring = C.RING_V2
    a.transform = transform
    return a


def _collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def _rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def _ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def _rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def _oct(r, yc, grow=0.0):
    w = r + grow
    return S.octagon(-w, w, yc - w * RY, yc + w * RY, w * RY * CUT)


def _clip_back(pts, y0):
    """Выпуклый многоугольник (x, y), обрезанный прямой y = y0 (остаётся часть позади, y ≥ y0)."""
    out = []
    for i, pt in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        if pt[1] >= y0:
            out.append(pt)
        if (pt[1] >= y0) != (q[1] >= y0):
            t = (y0 - pt[1]) / (q[1] - pt[1])
            out.append((pt[0] + t * (q[0] - pt[0]), y0))
    return out


def _clip_above(pts, z0):
    return _clip_back(pts, z0)  # та же обрезка по второй координате: (x, z) выше z0


# ── Лепесток кожуры ───────────────────────────────────────────────────────────────────────────────────────────


def _petal(a, length, w0, w1, m, out=-1, z0=0.0):
    """Кусок лепестка вдоль местной +z от z0 до length: ширина по x от w0 к w1, золото — со стороны out по y,
    бледная изнанка — с другой, чуть уже золота (золотая кромка видна по краям)."""
    gold = [(-w0 / 2, z0), (w0 / 2, z0), (w1 / 2, length), (-w1 / 2, length)]
    e = 0.035
    pale = [(-w0 / 2 + e, z0 + 0.01), (w0 / 2 - e, z0 + 0.01), (max(w1 / 2 - e, 0.02), length - e),
            (-max(w1 / 2 - e, 0.02), length - e)]
    y0, y1 = sorted((0.0, out * PETAL_T))
    a.prism("gold", gold, y0, y1, axis="y", bevel=0, matrix=m)
    y0, y1 = sorted((0.0, -out * PETAL_IN))
    a.prism("peelIn", pale, y0, y1, axis="y", bevel=0, matrix=m)


# ── Тело ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    for k, (z0, z1, r, yc) in enumerate(PEEL):  # кожура ярусами D39; нижний ярус темнее
        a.prism("gold2" if k == 0 else "gold", _oct(r, yc), z0 - (0.008 if k else 0), z1 + 0.008)
    z0, z1, r, yc = PEEL[-1]
    a.prism("peelIn", _oct(r, yc, -0.07), z1, z1 + 0.035, bevel=0)  # кромка «чашки» — изнанка кожуры
    for z0, z1, r, yc in FLESH:  # мякоть и полоска неснятой кожуры на затылке
        a.prism("flesh", _oct(r, yc), z0, z1 + 0.008)
        shell = _clip_back(_oct(r, yc, 0.07), yc + BACK_SHELL * r)
        a.prism("gold", shell, max(z0, PEEL_Z - 0.02), z1 + 0.03, bevel=0)
    # блик золота: светлые полоски на левом переднем скосе живота (как блик вдоль находки)
    for k, hw in ((2, 0.04), (3, 0.045), (4, 0.04)):
        z0, z1, r, yc = PEEL[k]
        c = r * RY * CUT
        m = Matrix.Translation((-(r - c * 0.5), yc - (r * RY - c * 0.5), 0.0)) @ _rz(-45.0)
        a.box("shine", -hw, hw, -0.03, 0.01, z0 + 0.03, z1 - 0.03, bevel=0, matrix=m)
    # v3: хвостика-кончика нет — выступ с тёмным пятном внизу по центру спины читался плохо (модерация). Спина —
    # два продольных ребра кожуры (как грани настоящего банана), ступенями по ярусам, выступ 0.04
    backs = [(z0, z1, yc + r * RY) for z0, z1, r, yc in PEEL[1:]]
    backs += [(max(z0, PEEL_Z - 0.02), z1 + 0.03, yc + (r + 0.07) * RY) for z0, z1, r, yc in FLESH]
    for z0, z1, yb in backs:
        for s in (1, -1):
            a.box("gold2", s * 0.28 - 0.05, s * 0.28 + 0.05, yb - 0.02, yb + 0.04, z0, z1, bevel=0)
    # v4 (D95): коричневые пятнышки спелости на спине — со спины не «гладкая капсула»
    for k, x, z, d in SPOTS:
        _, _, r, yc = PEEL[k]
        yb = yc + r * RY
        a.box("spot", x - d / 2, x + d / 2, yb - 0.01, yb + 0.025, z - d / 2, z + d / 2, bevel=0)
    # v4 (D95): два задних лепестка кожуры свисают с кромки «чашки» по диагоналям спины, кончики отогнуты наружу
    z0, z1, r, yc = PEEL[-1]
    c = r * RY * CUT
    for s in (1, -1):
        h = Vector((s * (r - c / 2 + 0.02), yc + r * RY - c / 2 + 0.02, PEEL_Z - 0.03))
        m1 = Matrix.Translation(h) @ _rz(s * 45.0) @ _ry(s * BACK_A1)
        m2 = m1 @ Matrix.Translation((0.0, 0.0, BACK1)) @ _ry(s * BACK_A2)
        _petal(a, BACK1 + 0.02, 0.56, 0.48, m1 @ _rz(s * 90.0), out=-1)
        _petal(a, BACK2, 0.48, 0.16, m2 @ _rz(s * 90.0), out=-1, z0=-0.03)
    # глаза в гнёздах, румянец, верх рта
    for s in (1, -1):
        x = s * EYE_X
        C.disc(a, "socket", x, EYE_Z, EYE_R + 0.022, FACE_Y - 0.012, FACE_Y + 0.3, axis="y", bevel=0)
        C.round_eye(a, (x, FACE_Y - 0.012, EYE_Z), EYE_R, look=p["look"], pupil=PUPIL, depth=EYE_D)
        a.box("cheek", s * 0.3, s * 0.42, FACE_Y - 0.015, FACE_Y + 0.02, MOUTH_Z - 0.02, MOUTH_Z + 0.06, bevel=0)
    a.box("mouth", -0.2, 0.2, FACE_Y - 0.012, FACE_Y + 0.02, MOUTH_Z - 0.01, MOUTH_Z + 0.04, bevel=0)


def _jaw(a):
    """Нижняя часть рта (часть Jaw): трапеция улыбки с язычком; опускается — рот раскрывается."""
    pts = [(-0.2, MOUTH_Z), (0.2, MOUTH_Z), (0.12, MOUTH_Z - 0.11), (-0.12, MOUTH_Z - 0.11)]
    a.prism("mouth", pts, FACE_Y - 0.016, FACE_Y + 0.02, axis="y", bevel=0)
    a.box("tongue", -0.07, 0.07, FACE_Y - 0.024, FACE_Y - 0.01, MOUTH_Z - 0.1, MOUTH_Z - 0.05, bevel=0)


def _lids(a, lid):
    """Веки (часть Lids): верхний сегмент восьмигранника по контуру глаза; lid — доля закрытого глаза."""
    y = FACE_Y - 0.012
    rl = EYE_R + 0.022
    top = rl * math.cos(math.pi / 8)
    z_low = EYE_Z + min(EYE_R - 2 * EYE_R * lid, top - 0.045)
    for s in (1, -1):
        pts = _clip_above(C.ngon(s * EYE_X, EYE_Z, rl), z_low)
        a.prism("fleshD", pts, y - EYE_D - 0.05, y + 0.02, axis="y", bevel=0)


# Чуб (часть Quiff): профиль от шарнира на затылке — вверх, вперёд и плодоножка; (y, z) от QUIFF_C
QUIFF_PTS = ((0.06, -0.1), (-0.12, 0.36), (-0.62, 0.5), (-1.1, 0.3))
QUIFF_W = (0.8, 0.5)  # ширина кусков чуба
QUIFF_YAW = 35.0  # v3: чуб зачёсан набок (к левому боку, +x): спереди — завиток, а не коробка на макушке
QUIFF_T = 0.2  # толщина (v2: тонкий лепесток сбоку читался проволочным крючком)


def _quiff(a):
    """Неснятый лепесток кожуры загибается с затылка вперёд толстым чубом; на конце — плодоножка с тёмным срезом.
    Снизу (внутри завитка) — бледная изнанка."""
    pts = [QUIFF_C + Vector((0.0, y, z)) for y, z in QUIFF_PTS]
    for i in range(2):
        d = pts[i + 1] - pts[i]
        dn = d.normalized()
        inner = Vector((0.0, -dn.z, dn.y))  # нормаль внутрь завитка (вперёд-вниз)
        C.bar(a, "gold", pts[i] - dn * 0.04, pts[i + 1] + dn * 0.1, QUIFF_W[i], QUIFF_T, bevel=0)
        C.bar(a, "peelIn", pts[i] + dn * 0.06 + inner * (QUIFF_T / 2), pts[i + 1] + inner * (QUIFF_T / 2),
              QUIFF_W[i] - 0.1, 0.06, bevel=0)
    d = pts[3] - pts[2]
    m = Matrix.Translation(pts[2]) @ _rx(math.degrees(math.atan2(-d.y, d.z)))
    a.prism("stem", C.ngon(0.0, 0.0, 0.13, 8), -0.06, d.length, bevel=0, matrix=m)
    a.prism("tip", C.ngon(0.0, 0.0, 0.1, 8), d.length - 0.01, d.length + 0.04, bevel=0, matrix=m)


def _bib(a):
    """Передний лепесток-слюнявчик (часть Bib): короткий, во всю ширину передней грани «чашки», почти
    прямоугольный (v2: острый кончик в жесте читался клювом, v3: трапеция — утиным носом); поднятый — стоит
    воротником перед ртом, золото спереди."""
    _petal(a, BIB_LEN, 1.16, 1.0, Matrix.Identity(4), out=-1)


def _arm_upper(a):
    _petal(a, ARM1 + 0.02, 0.62, 0.5, Matrix.Identity(4), out=-1)


def _arm_lower(a):
    _petal(a, ARM2, 0.5, 0.14, Matrix.Identity(4), out=-1, z0=-0.03)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, l1, l2, pole_y):
    """Двухзвенная IK в плоскости y–z: колено к pole_y (−1 — вперёд). Недостижимую лодыжку подтягивает."""
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    pole = Vector((0.0, pole_y, 0.0))
    pole = (pole - dn * pole.dot(dn)).normalized()
    return hip + dn * a + pole * h, ankle


def _seg(p0, p1):
    """Оси сегмента: начало в p0, сегмент по −z местных осей к p1 (ноги — в плоскости y–z)."""
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def _thigh(a, length):
    """Золотая «штанина»: толстый короткий стержень от бедра к колену."""
    a.prism("gold2", S.octagon(-0.16, 0.16, -0.16, 0.16, 0.055), -length + 0.04, 0.06, bevel=0)


def _shin(a, length):
    """Голень: колено-кругляш и тонкий коричневый стержень (как плодоножка)."""
    C.ball(a, "tip", (0.0, 0.0, 0.0), 0.125, n=3)
    a.prism("stem", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.028), -length + 0.02, -0.02, bevel=0)


def _foot(a):
    """Тапочка — бархатная подушка находки: два яруса, тёмная подошва, золотая кисточка на носке; низ — z = −ANK."""
    a.prism("velvetD", S.octagon(-0.2, 0.2, -0.46, 0.16, 0.08), -ANK, -ANK + 0.04, bevel=0)
    a.prism("velvet", S.octagon(-0.22, 0.22, -0.48, 0.18, 0.09), -ANK + 0.03, -0.01, bevel=0)
    a.prism("velvet", S.octagon(-0.17, 0.17, -0.36, 0.14, 0.07), -0.02, 0.08, bevel=0)
    C.ball(a, "tassel", (0.0, -0.5, -0.05), 0.075, n=2)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def build(pose="idle"):
    """Строит существо в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept текущей сцены."""
    if _PROD:
        return _build(pose)
    orig = S._bevel
    S._bevel = _lean_bevel(orig)
    try:
        return _build(pose)
    finally:
        S._bevel = orig


def _build(pose):
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    if p["lid"] > LID_MAX + 1e-6:
        raise ValueError(f"{ID}: веко {p['lid']} в позе {pose!r} больше {LID_MAX:.2f}")
    col = _collection()
    mb = (Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "Z", p["yaw"])
          @ C.tilt(BODY_C, "X", p["pitch"]))
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((s * HIP_X, HIP_Y + dy, az)), THIGH, SHIN, -1.0)
        chains[side] = (s, hip, knee, ankle, phi)

    def foot_m(s, phi):
        return _rz(s * TOE_YAW) @ _rx(-phi)

    ground = min((ankle + foot_m(s, phi) @ Vector((0.0, y, z))).z
                 for s, _, _, ankle, phi in chains.values() for y, z in SOLE_PTS)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body, p)
    add("Jaw", g @ mb @ C.tilt(JAW_C, "X", p["jaw"]), _jaw)
    add("Lids", g @ mb, _lids, p["lid"])
    add("Quiff", g @ mb @ C.tilt(QUIFF_C, "Z", QUIFF_YAW) @ C.tilt(QUIFF_C, "X", p["quiff"]), _quiff)
    add("Bib", g @ mb @ Matrix.Translation(BIB_C) @ _rx(p["bib"]), _bib)

    joints = []
    for side, s in (("L", 1), ("R", -1)):
        a1, a2, swing = p["arms"][side]
        sh = Vector((s * SHOULDER[0], SHOULDER[1], SHOULDER[2]))
        m1 = g @ mb @ Matrix.Translation(sh) @ _rx(-swing) @ _ry(s * a1)
        m2 = m1 @ Matrix.Translation((0.0, 0.0, ARM1)) @ _ry(s * a2)
        add("ArmUpper" + side, m1 @ _rz(s * 90.0), _arm_upper)
        add("ArmLower" + side, m2 @ _rz(s * 90.0), _arm_lower)
        joints += [(f"shoulder_{side}", tuple(m1.translation)), (f"elbow_{side}", tuple(m2.translation)),
                   (f"wrist_{side}", tuple(m2 @ Vector((0.0, 0.0, ARM2))))]

    for side, (s, hip, knee, ankle, phi) in chains.items():
        fm = foot_m(s, phi)
        add("Thigh" + side, g @ _seg(hip, knee), _thigh, THIGH)
        add("Shin" + side, g @ _seg(knee, ankle), _shin, SHIN)
        add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                   (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mb @ Vector((0.0, EYE_Y, EYE_Z - 0.03)))  # EyeCam на высоте глаз, впереди живота
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
PROD_SPEC = {
    "eye_part": "Body",  # лицо на мякоти — часть тела
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Jaw": ("Body", "jaw", ("local", lambda m: tuple(m.JAW_C)), None),
        "Lids": ("Body", "lid", ("in", 0.12, ("bbox", 0.5, 0.5, 0.5)), None),
        "Quiff": ("Body", "tail", ("local", lambda m: tuple(m.QUIFF_C)), None),  # чуб-лепесток на затылке
        "Bib": ("Body", "lid", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # лепесток-слюнявчик на кромке «чашки»
    },
}
