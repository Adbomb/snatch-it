"""Концепт по референсу владельца (2026-12-09), Epic: «Кристальная черепаха» (D99rCrystalTurtle).

Что делает: строит в текущей сцене Blender кристальную черепаху по референсу владельца в стиле наших боссов (D39) в
позах idle, run_a, run_b, pov и gag. Морда (глаза, веки, брови) — из набора босса (boss_kit.py); сборка позы —
kit_beast.py.
По референсу: бирюзовые голова, шея и ноги-столбы с фиолетовыми квадратными пятнами, золотые квадратные ногти,
бежевая челюсть-клюв; панцирь куполом ступенями — фиолетовые и бирюзовые щитки в золотых оправах, на щитках
кристаллы (голубые и фиолетовые) в золотых шестигранных гнёздах, большой кристалл на макушке, золотой обод по краю
панциря и бежевый пластрон; короткий хвостик.
Гэг «щёлк»: пасть открыта, голова вверх, передние ноги приподняты.
Части (19): Body, Head, Jaw, Tail, EyelidL/R, BrowL/R + ноги 4 × 3. Правила — docs/CREATURE_QUALITY.md.
Зависит от Blender, kit_beast.py, boss_kit.py, d39_limbs.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import d39_limbs as L  # noqa: E402
import kit_beast as KB  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = KB.C

ID = "D99rCrystalTurtle"
NAME_RU = "Кристальная черепаха"
RARITY = "Epic"
ZONE = 0
NOTES = [
    "По референсу владельца (2026-12-09), в стиле наших боссов (D39): анатомия, цвета и детали — с референса.",
    "Силуэт: сбоку — высокий купол панциря с кристаллами, голова-коробка на короткой шее, ноги-столбы; "
    "спереди — голова под краем панциря, золотые ногти; сзади — купол, обод и хвостик.",
    "Цвета: бирюзовое тело (кольца D39), фиолетовые и бирюзовые щитки, золото оправ и обода, голубые и фиолетовые "
    "кристаллы, бежевые клюв и пластрон.",
    "Набор: глаза с фиолетовой радужкой, веки, брови; кристаллы в оправах; квадратные пятна.",
    "Гэг (поза gag): щёлк — пасть открыта, голова вверх, передние ноги приподняты.",
    "Сходство: проверить — не Torterra (там дерево), не Carbink; черепаха-сокровищница своя.",
]
PALETTE = BK.palette("junk_magnet", main="4FB8A8", pattern="8A4FC8", light="E2C9A0", dark="1F3B3A", metal="E8B43A",
                     gem="9FDBF5", iris="8A4FC8", shellP="8A4FC8", shellPL="A874E0", shellPD="4A2A6E", shellT="4FB8A8",
                     shellTL="74D0C2", amethyst="B07CF0", amethystL="E4CCFF", ice="9ED8F5", iceL="E2F5FF",
                     brow="1F3B3A", lash="1F3B3A", beak="E2C9A0", beakD="BFA27A", spot="8A4FC8")
RINGS = BK.RINGS
QUALITY = [
    ("силуэт как на референсе", True, "купол с кристаллами, голова-коробка, ноги-столбы"),
    ("морда из набора", True, "глаза, веки, брови; клюв своей формы"),
    ("цвета референса, 6", True, "бирюза, фиолетовый, золото, бежевый, голубой и аметистовый кристаллы"),
    ("узор и украшения (Epic)", True, "щитки в золотых оправах, кристаллы в гнёздах, обод, пятна"),
    ("гэг меняет силуэт", True, "пасть открыта, голова вверх, передние ноги подняты"),
]

K = 1.2
DROP = 0.0
BODY_C = Vector((0.0, 0.15, 1.3))
NECK = Vector((0.0, -1.45, 1.3))
HEAD_P = Vector((0.0, -1.8, 1.4))
HEAD_S = 1.05
JAW_HINGE = Vector((0.0, -1.75, 1.18))
TAIL_ROOT = Vector((0.0, 1.85, 1.05))
EYE_CAM = (0.0, -2.6, 1.6)
POV_PITCH = 10.0
POV_LENS = 16.0

FACE = BK.FaceLayout(front=-2.46, eye=(0.28, 1.62), eye_w=0.36, eye_h=0.64, brow=(0.02, 0.3), nose=(1.4, 0.3),
                     nose_y=-2.5, mouth=(1.25, 0.6), mouth_y=-2.48, cheek=(0.5, 1.35, 0.2), cheek_y=-2.4)
FACE_STYLE = {"eye_h": 0.64, "cut": 0.2, "round": False, "nose": None, "cheek": None, "lid_key": "mainS",
              "brow_len": 1.3, "brow_thick": 0.24, "mouth": False}

LEGS = {
    "FL": (1.0, -0.85, 0.95, 0.38, 0.36, True),
    "FR": (-1.0, -0.85, 0.95, 0.38, 0.36, True),
    "BL": (1.0, 1.05, 0.95, 0.38, 0.36, False),
    "BR": (-1.0, 1.05, 0.95, 0.38, 0.36, False),
}
YAW = 12.0
ANK = 0.3
SOLE = [(-0.46, -0.3), (0.38, -0.3)]
SOLES = {n: SOLE for n in LEGS}
TOE = (0.0, -0.46, -0.2)

_STAND = {"FL": (-0.04, ANK, 0.0), "FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "BR": (0.02, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (-10.0, 0.0, 4.0), "look": (0.06, 0.0), "cover": 0.24,
             "brow": "calm", "mouth": "smile", "jaw": 0.0, "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 3.0, "head": (0.0, 6.0, 0.0), "look": (0.0, -0.04), "cover": 0.24,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "tail": -10.0,
              "legs": {"FR": (-0.3, ANK, 10.0), "BL": (-0.26, ANK, 8.0), "FL": (0.26, ANK + 0.1, -22.0),
                       "BR": (0.3, ANK + 0.1, -24.0)}},
    "run_b": {"lift": 0.06, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.24,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "FL": (-0.16, 0.5, 20.0),
                       "BR": (0.16, 0.46, -20.0)}},
    "gag": {"lift": 0.12, "pitch": -12.0, "head": (0.0, -24.0, 0.0), "look": (0.0, 0.14), "cover": 0.0,
            "brow": "surprised", "mouth": "smile", "jaw": 30.0, "tail": 20.0,
            "legs": {"FL": (-0.3, 0.62, 18.0), "FR": (-0.26, 0.56, 14.0), "BL": (0.12, ANK, 0.0),
                     "BR": (0.08, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]

# ── Панцирь: купол ступенями, щитки в золотых оправах, кристаллы в гнёздах, обод и пластрон ─────────────────────

SHELL_C, SHELL_R = Vector((0.0, 0.15, 1.05)), (1.5, 1.85, 1.45)
# щитки: (угол от макушки θ°, азимут φ° (0 — вперёд), цвет, кристалл, размер)
PLATES = [(0.0, 0.0, "shellT", "amethyst", 0.62)] + \
    [(40.0, f, "shellP" if i % 2 == 0 else "shellT", "ice" if i % 2 == 0 else "amethyst", 0.6)
     for i, f in enumerate(range(0, 360, 60))] + \
    [(70.0, f, "shellT" if i % 2 == 0 else "shellP", None, 0.56) for i, f in enumerate(range(30, 390, 60))]


def _surface(theta, phi):
    """Точка и нормаль эллипсоида панциря; φ = 0 — вперёд (−y)."""
    t, f = math.radians(theta), math.radians(phi)
    rx, ry, rz = SHELL_R
    u = Vector((math.sin(t) * math.sin(f), -math.sin(t) * math.cos(f), math.cos(t)))
    p = SHELL_C + Vector((rx * u.x, ry * u.y, rz * u.z))
    n = Vector((u.x / rx, u.y / ry, u.z / rz)).normalized()
    return p, n


def _on(p, n):
    """Оси детали на поверхности: z — по нормали."""
    return Matrix.Translation(p) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4()


def body(a, p):
    rx, ry, rz = SHELL_R
    KB.dome(a, "shellPD", tuple(SHELL_C), rx * 0.92, ry * 0.92, rz * 0.92, n=5, z0=1.05)  # тёмные швы
    # обод: золотая рамка по краю панциря и светлая кромка
    ring = C.ngon(0.0, 0.15, 1.0, n=16, sy=ry / rx)
    ring = [(x * (rx + 0.08), 0.15 + (y - 0.15) * (rx + 0.08)) for x, y in ring]
    a.frame("metal", ring, 0.42, 0.82, 1.28, axis="z")
    a.frame("rim", [(x * 1.005, 0.15 + (y - 0.15) * 1.005) for x, y in ring], 0.05, 0.98, 1.02, axis="z", bevel=0)
    BK.oct_z(a, "beak", -1.2, 1.2, -1.4, 1.75, 0.4, 0.62, 0.9)  # пластрон
    for y in (-0.7, 0.0, 0.7, 1.3):  # швы пластрона
        a.box("beakD", -1.0, 1.0, y - 0.03, y + 0.03, 0.6, 0.63, bevel=0)
    a.box("main", -0.5, 0.5, -1.7, -1.0, 0.85, 1.55)  # шея из-под панциря
    for theta, phi, key, gem, r in PLATES:
        pt, n = _surface(theta, phi)
        m = _on(pt, n)
        hexa = C.ngon(0.0, 0.0, r, n=6)
        a.prism(key, hexa, -0.4, 0.06, axis="z", matrix=m)
        a.prism(key + "L", C.ngon(0.0, 0.0, r * 0.72, n=6), 0.05, 0.09, axis="z", bevel=0, matrix=m)
        a.frame("metal", C.ngon(0.0, 0.0, r * 0.62, n=6), 0.07, 0.08, 0.13, axis="z", bevel=0, matrix=m)
        if gem:
            a.prism("metal", C.ngon(0.0, 0.0, r * 0.4, n=6), 0.08, 0.18, axis="z", matrix=m)  # гнездо
            big = theta == 0.0
            KB.crystal(a, gem, gem + "L", 0.42 if big else 0.32, 0.9 if big else 0.6, m=m @ BK.at(z=0.16))


# ── Голова: коробка, бежевый клюв, фиолетовые пятна ─────────────────────────────────────────────────────────────


def head(a, p):
    a.box("main", -0.52, 0.52, -2.46, -1.6, 1.25, 2.0)  # голова
    a.box("main", -0.46, 0.46, -2.4, -1.65, 1.95, 2.08)  # темя ступенью
    a.box("beak", -0.5, 0.5, -2.5, -1.85, 1.18, 1.38)  # верхний клюв
    a.box("beakD", -0.48, 0.48, -2.52, -1.9, 1.16, 1.2, bevel=0)
    for x, y, w in ((0.0, -2.1, 0.18), (0.26, -1.85, 0.1), (-0.3, -2.3, 0.08)):  # пятна на темени
        a.box("spot", x - w, x + w, y - w, y + w, 2.08, 2.12, bevel=0)
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.1, 0.16), -2.47, -2.44, 1.46, 1.5, bevel=0)  # ноздри
        a.box("spot", s * 0.52, s * 0.555, -1.95, -1.75, 1.45, 1.65, bevel=0)  # пятна на щеках


def jaw(a, p):
    a.box("beak", -0.46, 0.46, -2.44, -1.75, 0.98, 1.2)
    a.box("beakD", -0.4, 0.4, -2.36, -1.82, 1.19, 1.22, bevel=0)  # пасть
    for x in (-0.3, -0.1, 0.1, 0.3):  # зубчатый край клюва
        a.box("beak", x - 0.06, x + 0.06, -2.46, -2.4, 1.2, 1.27, bevel=0)


def _tail(a):
    a.prism("main", [(-0.22, 0.0), (0.22, 0.0), (0.0, 0.6)], -0.15, 0.15, axis="z")
    a.box("spot", -0.08, 0.08, 0.1, 0.26, 0.15, 0.18, bevel=0)


def extra(add, g, mb, mh, p):
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p))
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), _tail)


# ── Ноги-столбы: квадратные, с пятнами; ступня — плита с четырьмя золотыми ногтями ──────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.46, 0.44, tiers=2, sx=1.0, cut=0.2)


def lower(a, length, front):
    L.limb(a, "main", length, 0.44, 0.44, tiers=2, cap=0.7, tail=0.0, sx=1.0, cut=0.2)
    for s in (1, -1):  # квадратные пятна по бокам
        a.box("spot", s * 0.44, s * 0.47, -0.12, 0.12, -length * 0.6 - 0.12, -length * 0.6 + 0.12, bevel=0)


def foot(a, front, name):
    a.box("main", -0.46, 0.46, -0.36, 0.38, -0.3, 0.06)
    a.box("mainS", -0.42, 0.42, -0.32, 0.34, -0.31, -0.27, bevel=0)
    for x in (-0.33, -0.11, 0.11, 0.33):  # четыре золотых ногтя-кубика
        a.box("metal", x - 0.09, x + 0.09, -0.46, -0.3, -0.3, -0.12)


FACE_AT = KB.face_at(sys.modules[__name__], (0.0, -2.5, 1.55))


def build(pose="idle"):
    """Строит кристальную черепаху в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return KB.build(sys.modules[__name__], pose)


PROD_SPEC = KB.prod_spec({
    "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
    "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
})
