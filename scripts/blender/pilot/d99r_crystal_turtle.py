"""Концепт по референсу владельца (2026-12-09, v2 по замечаниям дизайнера), Epic: «Кристальная черепаха».

Что делает: строит в текущей сцене Blender кристальную черепаху (D99rCrystalTurtle) по референсу владельца в стиле
наших боссов (D39: ступени, кольца, блоки 2–3 близких оттенков) в позах idle, run_a, run_b, pov и gag. Из набора
босса (boss_kit.py) — только глаза, веки и брови, подогнанные под круглую голову; сборка позы — kit_beast.py.
По референсу: высокий ровный шестигранный купол ступенями — макушка-шестиугольник и два пояса по шесть крупных
чистых щитков, фиолетовые и бирюзовые через один, в золотых рамках; на щитках кристаллы (голубые и фиолетовые) в
золотых шестигранных гнёздах, большой кристалл на макушке; широкий золотой обод с насечками; бежевый пластрон.
Круглая черепашья голова на шее из-под панциря: купол ступенями, бежевая нижняя челюсть, фиолетовые пятна. Лапы —
толстые столбики по углам панциря с фиолетовыми камнями и четырьмя золотыми когтями; короткий хвостик с кристаллом.
Гэг «щёлк»: пасть открыта, голова вверх, передние ноги приподняты.
Части (19): Body, Head, Jaw, Tail, EyelidL/R, BrowL/R + ноги 4 × 3. Правила — docs/CREATURE_QUALITY.md.
Зависит от Blender, kit_beast.py, boss_kit.py, d39_limbs.py, d99_kit.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import d39_limbs as L  # noqa: E402
import d99_kit as D  # noqa: E402
import kit_beast as KB  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = KB.C

ID = "D99rCrystalTurtle"
NAME_RU = "Кристальная черепаха"
RARITY = "Epic"
ZONE = 0
NOTES = [
    "По референсу владельца (2026-12-09), в стиле наших боссов (D39): анатомия, цвета и детали — с референса.",
    "Силуэт: сбоку — высокий ровный купол с кристаллами на широком золотом ободе, круглая голова из-под панциря, "
    "ноги-столбики; спереди — голова под ободом, золотые когти; сзади — купол, обод и хвостик.",
    "Цвета: бирюзовое тело (кольца D39 и блоки оттенков), фиолетовые и бирюзовые щитки в золотых рамках, золото "
    "гнёзд и обода, голубые и фиолетовые кристаллы, бежевые челюсть и пластрон.",
    "Набор: глаза с фиолетовой радужкой, веки, брови — подогнаны под круглую голову.",
    "Гэг (поза gag): щёлк — пасть открыта, голова вверх, передние ноги приподняты.",
    "Сходство: проверить — не Torterra (там дерево), не Carbink; черепаха-сокровищница своя.",
]
PALETTE = BK.palette("junk_magnet", main="62A6A4", mainL="74B8B4", mainD="4A8684", mainS="5A9A98", pattern="8A62B4",
                     light="C8A878", lightD="AE8E62", dark="1E3434", metal="D8AA5C", metalL="ECC680", rim="9A7434",
                     gem="A8D8EC", iris="7E4CB0", shellP="7E54AA", shellPL="8C62B8", shellPD="3E2A58",
                     shellT="4F9694", shellTL="5CA4A0", amethyst="B48ADC", amethystL="E6D2FF", ice="A8D8EC",
                     iceL="E8F6FF", brow="4A8684", lash="1E3434", beak="C8A878", beakD="A88A5E", spot="8A62B4",
                     stone="9A6AC8", stoneL="D2B6F0", claw="D8AA5C")
RINGS = BK.RINGS
BLOCKS = {"cell": 0.3, "contrast": 0.1, "keys": {"shellP", "shellT", "shellPL", "shellTL", "metal", "metalL", "light",
                                                  "beak", "claw", "mainL", "mainS"}}
QUALITY = [
    ("силуэт как на референсе", True, "высокий купол из шестиугольников, обод, круглая голова, ноги-столбики"),
    ("морда из набора", True, "глаза, веки, брови — по форме головы"),
    ("цвета референса, 6", True, "бирюза, фиолетовый, золото, бежевый, голубой и аметистовый кристаллы"),
    ("узор и украшения (Epic)", True, "щитки в золотых рамках, кристаллы в гнёздах, обод с насечками, камни"),
    ("гэг меняет силуэт", True, "пасть открыта, голова вверх, передние ноги подняты"),
]

K = 1.0
DROP = 0.0
BODY_C = Vector((0.0, 0.15, 1.3))
NECK = Vector((0.0, -1.55, 1.25))
HEAD_P = NECK
HEAD_S = 1.0
JAW_HINGE = Vector((0.0, -2.0, 1.2))
TAIL_ROOT = Vector((0.0, 2.4, 1.0))
EYE_CAM = (0.0, -3.4, 1.85)
POV_PITCH = 10.0
POV_LENS = 16.0

HEAD_C, HEAD_R, HEAD_N = (0.0, -2.12, 1.58), (0.56, 0.56, 0.5), 4
_EYE_Z = 1.84
FACE = BK.FaceLayout(front=D.blob_front(HEAD_C, HEAD_R, HEAD_N, _EYE_Z) - 0.01, eye=(0.3, _EYE_Z), eye_w=0.3,
                     eye_h=0.62, brow=(0.02, 0.3), nose=(1.4, 0.3), nose_y=-3.2, mouth=(1.3, 0.6), mouth_y=-3.2,
                     cheek=(0.4, 1.4, 0.2), cheek_y=-2.8)
FACE_STYLE = {"eye_h": 0.62, "cut": 0.2, "round": False, "nose": None, "cheek": None, "lid_key": "mainD",
              "brow_len": 1.0, "brow_thick": 0.18, "mouth": False}

LEGS = {
    "FL": (1.42, -1.05, 0.95, 0.62, 0.58, True),
    "FR": (-1.42, -1.05, 0.95, 0.62, 0.58, True),
    "BL": (1.42, 1.35, 0.95, 0.62, 0.58, False),
    "BR": (-1.42, 1.35, 0.95, 0.62, 0.58, False),
}
YAW = 14.0
ANK = 0.3
SOLE = [(-0.62, -0.3), (0.4, -0.3)]
SOLES = {n: SOLE for n in LEGS}
TOE = (0.0, -0.6, -0.2)

_STAND = {"FL": (-0.04, ANK, 0.0), "FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "BR": (0.02, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.48, "pitch": 0.0, "head": (24.0, 0.0, 3.0), "look": (0.06, 0.0), "cover": 0.12,
             "brow": "calm", "mouth": "smile", "jaw": 0.0, "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": 0.44, "pitch": 3.0, "head": (0.0, 6.0, 0.0), "look": (0.0, -0.04), "cover": 0.16,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "tail": -10.0,
              "legs": {"FR": (-0.3, ANK, 10.0), "BL": (-0.26, ANK, 8.0), "FL": (0.26, ANK + 0.1, -22.0),
                       "BR": (0.3, ANK + 0.1, -24.0)}},
    "run_b": {"lift": 0.54, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.16,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "FL": (-0.16, 0.5, 20.0),
                       "BR": (0.16, 0.46, -20.0)}},
    "gag": {"lift": 0.6, "pitch": -12.0, "head": (0.0, -26.0, 0.0), "look": (0.0, 0.14), "cover": 0.0,
            "brow": "surprised", "mouth": "smile", "jaw": 32.0, "tail": 20.0,
            "legs": {"FL": (-0.3, 0.62, 18.0), "FR": (-0.26, 0.56, 14.0), "BL": (0.12, ANK, 0.0),
                     "BR": (0.08, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]

# ── Панцирь: высокий ровный купол из крупных шестиугольников в золотых рамках, кристаллы в гнёздах, обод ────────

SHELL_C = Vector((0.0, 0.15, 0.0))
SY = 1.3  # вытянуть купол по длине
# купол — шестигранная ступенчатая «пирамида»: макушка-шестиугольник и два пояса по 6 щитков-трапеций,
# все грани плоские и стыкуются без щелей; (радиус шестиугольника, высота) снизу вверх
HEX = [(1.86, 1.2), (1.56, 2.12), (0.78, 2.62)]
GEMS = {0: ("ice", "amethyst"), 1: (None, "ice", None, "amethyst", None, "ice")}


def _hex_pt(r, z, k):
    """Вершина k шестиугольника радиуса r на высоте z (ребро смотрит вперёд), купол вытянут по y."""
    ang = math.radians(60.0 * k + 30.0)
    return Vector((r * math.sin(ang), SHELL_C.y - SY * r * math.cos(ang), z))


def _plate_frame(corners):
    """Оси плоского щитка: начало — центр, z — наружная нормаль, x — вдоль нижнего ребра."""
    c = sum(corners, Vector()) / len(corners)
    xa = (corners[1] - corners[0]).normalized()
    n = xa.cross(corners[-1] - corners[0]).normalized()
    if n.dot(c - Vector((0.0, SHELL_C.y, 1.0))) < 0:
        n = -n
    ya = n.cross(xa)
    m = Matrix((xa, ya, n)).transposed().to_4x4()
    m.translation = c
    return m


def _plate(a, corners, key, gem, big=False):
    m = _plate_frame(corners)
    inv = m.inverted()
    pts = [(q.x, q.y) for q in (inv @ v for v in corners)]
    a.prism(key, pts, -0.22, 0.0, axis="z", matrix=m)  # щиток
    a.prism(key + "L", BK.scaled(pts, 0.74), 0.0, 0.05, axis="z", bevel=0, matrix=m)  # светлая середина
    a.frame("metal", BK.scaled(pts, 1.0), 0.07, -0.02, 0.06, axis="z", bevel=0, matrix=m)  # золотая рамка
    if gem:
        r = 0.3 if big else 0.24
        a.prism("metal", C.ngon(0.0, 0.0, r, n=6), 0.04, 0.16, axis="z", matrix=m)  # гнездо
        a.frame("rim", C.ngon(0.0, 0.0, r + 0.01, n=6), 0.03, 0.15, 0.17, axis="z", bevel=0, matrix=m)
        KB.crystal(a, gem, gem + "L", 0.46 if big else 0.36, 1.0 if big else 0.72, m=m @ BK.at(z=0.14))


def body(a, p):
    rings = [[_hex_pt(r, z, k) for k in range(6)] for r, z in HEX]
    for band in range(2):  # два пояса щитков-трапеций, цвета через один (ровный порядок, как на референсе)
        lo, hi = rings[band], rings[band + 1]
        for k in range(6):
            corners = [lo[k], lo[(k + 1) % 6], hi[(k + 1) % 6], hi[k]]
            key = "shellP" if (k + band) % 2 == 0 else "shellT"
            gem = GEMS[band][k % len(GEMS[band])]
            _plate(a, corners, key, gem)
    _plate(a, rings[2], "shellT", "amethyst", big=True)  # макушка
    # внутренность купола: сплошной ступенчатый объём под щитками
    C.blob(a, "shellPD", (0.0, SHELL_C.y, 1.2), 1.36, 1.36 * SY, 1.2, n=4, z0=1.2)
    # обод: широкий золотой пояс по краю, насечки-сегменты и светлая кромка
    r0, z0 = HEX[0]
    ring = [(q.x * 1.12, SHELL_C.y + (q.y - SHELL_C.y) * 1.12) for q in (_hex_pt(r0, z0, k / 2) for k in range(12))]
    a.frame("metal", ring, 0.56, 0.8, 1.3, axis="z")
    a.frame("metalL", [(x * 1.004, SHELL_C.y + (y - SHELL_C.y) * 1.004) for x, y in ring], 0.08, 1.22, 1.26,
            axis="z", bevel=0)
    for x0, y0 in ring:  # насечки между сегментами
        a.box("rim", x0 * 1.004 - 0.03, x0 * 1.004 + 0.03, y0 - 0.03, y0 + 0.03, 0.82, 1.21, bevel=0)
    C.blob(a, "light", (0.0, SHELL_C.y, 1.0), 1.35, 1.35 * SY, 0.28, n=2, z1=1.05)  # пластрон
    for y in (-0.6, 0.15, 0.9):  # швы пластрона
        a.box("lightD", -1.0, 1.0, y - 0.03, y + 0.03, 0.71, 0.74, bevel=0)
    C.blob(a, "main", (0.0, -1.5, 1.26), 0.5, 0.56, 0.38, n=3)  # шея из-под панциря


# ── Голова: круглый купол ступенями, бежевая нижняя челюсть, пятна ─────────────────────────────────────────────


def head(a, p):
    C.blob(a, "main", HEAD_C, *HEAD_R, n=HEAD_N, cut=0.42)  # череп
    C.blob(a, "main", (0.0, -1.8, 1.42), 0.5, 0.46, 0.44, n=3)  # затылок к шее
    C.blob(a, "main", (0.0, -2.72, 1.42), 0.46, 0.56, 0.3, n=3, cut=0.35)  # продолговатая морда вперёд
    C.blob(a, "mainL", (0.0, -2.92, 1.28), 0.42, 0.4, 0.14, n=2)  # верхняя губа светлее
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.08, 0.15), -3.29, -3.22, 1.5, 1.57, bevel=0)  # ноздри на кончике морды
    for x, y, z, w in ((0.0, -2.2, 2.09, 0.13), (0.3, -1.95, 2.0, 0.09), (-0.34, -2.02, 1.98, 0.08),
                       (0.16, -2.75, 1.73, 0.07)):  # пятна
        a.box("spot", x - w, x + w, y - w, y + w, z - 0.03, z + 0.03, bevel=0)


def jaw(a, p):
    C.blob(a, "beak", (0.0, -2.62, 1.1), 0.46, 0.64, 0.18, n=2)  # нижняя челюсть — длинная
    a.box("dark", -0.34, 0.34, -3.1, -2.1, 1.2, 1.23, bevel=0)  # пасть


def _tail(a):
    a.prism("main", [(-0.24, 0.0), (0.24, 0.0), (0.0, 0.62)], -0.16, 0.16, axis="z")
    a.box("spot", -0.08, 0.08, 0.1, 0.26, 0.16, 0.19, bevel=0)
    KB.crystal(a, "amethyst", "amethystL", 0.16, 0.32, m=BK.at(0.0, 0.34, 0.14, pitch=-30.0))


def extra(add, g, mb, mh, p):
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p))
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), _tail)


# ── Ноги-столбики: толстые, фиолетовые камни; ступня с четырьмя золотыми когтями ───────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.5, 0.48, tiers=2, sx=1.0, cut=0.3)


def lower(a, length, front):
    L.limb(a, "main", length, 0.48, 0.48, tiers=2, cap=0.7, tail=0.0, sx=1.0, cut=0.3)
    for s in (1, -1):  # фиолетовые камни по бокам и спереди
        m = BK.at(s * 0.48, 0.0, -length * 0.55, yaw=s * 90.0)
        a.box("stone", -0.13, 0.13, -0.05, 0.03, -0.13, 0.13, bevel=0.01, matrix=m)
        a.box("stoneL", -0.09, -0.01, -0.06, -0.045, 0.01, 0.09, bevel=0, matrix=m)
    a.box("stone", -0.1, 0.1, -0.52, -0.44, -length * 0.4 - 0.1, -length * 0.4 + 0.1, bevel=0.01)


def foot(a, front, name):
    C.disc(a, "main", 0.0, -0.05, 0.5, -0.3, 0.06, n=8)
    C.disc(a, "mainD", 0.0, -0.05, 0.47, -0.31, -0.26, n=8, bevel=0)
    for i in range(4):  # четыре золотых когтя веером
        yaw = (i - 1.5) * 26.0
        a.prism("claw", [(-0.3, -0.42), (-0.1, -0.44), (-0.16, -0.62), (-0.3, -0.66)], -0.09, 0.09, axis="x",
                bevel=0, matrix=Matrix.Rotation(math.radians(yaw), 4, "Z"))


FACE_AT = KB.face_at(sys.modules[__name__], (0.0, -3.2, 1.7))


def build(pose="idle"):
    """Строит кристальную черепаху в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return KB.build(sys.modules[__name__], pose)


PROD_SPEC = KB.prod_spec({
    "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
    "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
})
