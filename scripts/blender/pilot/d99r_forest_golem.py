"""Концепт по референсу владельца (2026-12-09), Epic: «Лесной голем» (D99rForestGolem).

Что делает: строит в текущей сцене Blender лесного голема по референсу владельца в стиле наших боссов (D39) в позах
idle, run_a, run_b, pov и gag. Голем на ДВУХ ногах — исключение из D99 (големы на четырёх лапах) по решению
владельца 2026-12-09 («как на референсе, 2 ноги»). Морда (глаза, веки, брови) — из набора босса (boss_kit.py);
сборка позы — kit_beast.py (две ноги + руки частями модуля).
По референсу: каменное тело в трещинах, мох шапками с потёками на голове, плечах и кулаках, деревянные (кора)
пояс, плечи-руки и бёдра; голова-глыба в плечах со светящимися зелёными глазами и каменными бровями; на плечах и
спине — деревца с кубическими кронами; огромные каменные предплечья с кулаками; каменные сапоги с пальцами-блоками;
розовые цветы на голове, груди и кулаке.
Гэг «рост»: кулаки вверх над головой, голова вверх, глаза круглые.
Части (17): Body, Head, EyelidL/R, BrowL/R, UpperArmL/R, ForearmL/R + ноги 2 × 3.
Правила — docs/CREATURE_QUALITY.md. Зависит от Blender, kit_beast.py, boss_kit.py, d39_limbs.py.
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

ID = "D99rForestGolem"
NAME_RU = "Лесной голем"
RARITY = "Epic"
ZONE = 0
NOTES = [
    "По референсу владельца (2026-12-09), в стиле наших боссов (D39). На двух ногах — исключение D99 "
    "(решение владельца 2026-12-09).",
    "Силуэт: спереди — широкие плечи с деревцами, голова-глыба в плечах, огромные кулаки ниже пояса, короткие "
    "ноги в каменных сапогах; сбоку — кулак вперёд, деревца на спине; сзади — кроны и мох.",
    "Цвета: светлый камень (кольца D39), мох двух тонов, кора, свечение глаз, розовые цветы.",
    "Набор: светящиеся глаза, веки, каменные брови; цветы; мох с потёками.",
    "Гэг (поза gag): рост — кулаки вверх над головой, голова вверх, глаза круглые.",
    "Сходство: проверить — не Groot (тот деревянный), не голем Minecraft (тот без деревьев и железный).",
]
PALETTE = BK.palette("junk_magnet", main="A9A493", pattern="6FAE3E", light="8CC655", dark="3E3C34", metal="F07AAE",
                     gem="F8D84A", mainS="908B7B", mainL="BCB8A7", mainD="747062", moss="6FAE3E", mossL="8CC655",
                     mossD="4F8A2E", wood="7A4F2E", woodD="573620", leaf="5FA838", leafL="86C450", flower="F07AAE",
                     flowerC="F8D84A", crack="6E6A5C", neonEye="4CF07A", neonIris="D2FFDC", neonIrisD="9BF7B2",
                     pupil="FFFFFF", brow="747062", lash="3E3C34")
RINGS = BK.RINGS
QUALITY = [
    ("силуэт как на референсе", True, "плечи с деревцами, голова в плечах, огромные кулаки, две ноги"),
    ("морда из набора", True, "светящиеся глаза, веки, каменные брови"),
    ("цвета референса, 6", True, "камень, мох, кора, листва, свечение, розовые цветы"),
    ("узор и украшения (Epic)", True, "трещины, мох с потёками, деревца, цветы"),
    ("гэг меняет силуэт", True, "кулаки над головой, голова вверх"),
]

K = 1.0
DROP = 0.0
BODY_C = Vector((0.0, 0.0, 2.2))
NECK = Vector((0.0, -0.2, 2.9))
HEAD_P = NECK
EYE_CAM = (0.0, -1.3, 3.3)
POV_PITCH = 10.0
POV_LENS = 16.0
SHOULDER = (1.72, 0.0, 2.7)  # |x|, y, z плеча руки
UPPER_LEN = 0.7

FACE = BK.FaceLayout(front=-1.04, eye=(0.28, 3.26), eye_w=0.42, eye_h=0.6, brow=(0.02, 0.3), nose=(3.0, 0.3),
                     nose_y=-1.05, mouth=(2.95, 0.6), mouth_y=-1.03, cheek=(0.5, 3.0, 0.2), cheek_y=-1.0)
FACE_STYLE = {"eye_h": 0.6, "cut": 0.0, "round": False, "nose": None, "cheek": None, "lid_key": "mainS",
              "brow_len": 1.6, "brow_thick": 0.34, "mouth": False, "white_key": "neonEye", "iris_key": "neonIris"}

LEGS = {
    "L": (0.55, 0.05, 1.3, 0.46, 0.44, False),
    "R": (-0.55, 0.05, 1.3, 0.46, 0.44, False),
}
YAW = 6.0
ANK = 0.34
SOLES = {n: [(-0.62, -0.34), (0.4, -0.34)] for n in LEGS}
TOE = (0.0, -0.6, -0.2)

# arms — (наружу °, вперёд °, сгиб локтя °) левой и правой руки
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (-6.0, 4.0, 3.0), "look": (0.05, 0.0), "cover": 0.2,
             "brow": "angry", "mouth": "smile", "arms": ((12.0, 6.0, 10.0), (12.0, -4.0, 6.0)),
             "legs": {"L": (-0.04, ANK, 0.0), "R": (0.04, ANK, 0.0)}},
    "run_a": {"lift": -0.04, "pitch": 6.0, "head": (0.0, 6.0, 0.0), "look": (0.0, -0.04), "cover": 0.2,
              "brow": "angry", "mouth": "smile", "arms": ((12.0, -26.0, 20.0), (12.0, 30.0, 30.0)),
              "legs": {"L": (-0.42, ANK + 0.12, -20.0), "R": (0.36, ANK, 10.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.2,
              "brow": "angry", "mouth": "smile", "arms": ((12.0, 0.0, 12.0), (12.0, 0.0, 12.0)),
              "legs": {"L": (0.0, ANK, 0.0), "R": (0.1, 0.62, 24.0)}},
    "gag": {"lift": 0.0, "pitch": -4.0, "head": (0.0, -16.0, 0.0), "look": (0.0, 0.12), "cover": 0.0,
            "brow": "surprised", "mouth": "smile", "arms": ((28.0, 150.0, 40.0), (28.0, 150.0, 40.0)),
            "legs": {"L": (0.0, ANK, 0.0), "R": (0.0, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]


def _moss(a, x0, x1, y0, y1, z, drips=(), key="moss"):
    """Шапка мха поверх грани z: плита и потёки ступенями вниз по передней грани (x, длина)."""
    a.box(key, x0 - 0.04, x1 + 0.04, y0 - 0.04, y1 + 0.04, z - 0.06, z + 0.1, bevel=0.03)
    a.box("mossL", x0 + 0.1, x1 - 0.2, y0 + 0.1, y1 - 0.15, z + 0.09, z + 0.14, bevel=0)
    for x, ln in drips:
        a.box(key, x - 0.1, x + 0.1, y0 - 0.06, y0 + 0.08, z - 0.06 - ln, z, bevel=0.02)


def _flower(a, x, y, z, k=1.0, m=None):
    """Розовый цветок лицом к −y: четыре лепестка-кубика и жёлтая серединка."""
    with BK.placed(a, m):
        for dx, dz in ((0.0, 0.1), (0.0, -0.1), (0.1, 0.0), (-0.1, 0.0)):
            a.box("flower", x + (dx - 0.07) * k, x + (dx + 0.07) * k, y - 0.04, y + 0.04, z + (dz - 0.07) * k,
                  z + (dz + 0.07) * k, bevel=0.01)
        a.box("flowerC", x - 0.05 * k, x + 0.05 * k, y - 0.06, y + 0.02, z - 0.05 * k, z + 0.05 * k, bevel=0)


def _tree(a, base, top, crown):
    """Деревце: ствол ступенями от base к top и кубическая крона двумя ярусами шириной crown."""
    base, top = Vector(base), Vector(top)
    BK.bar(a, "wood", base, top, 0.22)
    BK.bar(a, "woodD", base.lerp(top, 0.6), base.lerp(top, 0.6) + Vector((0.25 if top.x > 0 else -0.25, 0, 0.2)),
           0.1)
    w = crown
    a.box("leaf", top.x - w, top.x + w, top.y - w * 0.8, top.y + w * 0.8, top.z - 0.05, top.z + w * 0.75)
    a.box("leafL", top.x - w * 0.7, top.x + w * 0.7, top.y - w * 0.55, top.y + w * 0.55, top.z + w * 0.72,
          top.z + w * 1.15)
    for dx in (-w * 0.6, 0.0, w * 0.6):  # кубики по краю — ступенчатая крона
        a.box("leafL", top.x + dx - w * 0.2, top.x + dx + w * 0.2, top.y - w * 0.85, top.y - w * 0.6, top.z + 0.05,
              top.z + w * 0.55, bevel=0.02)


# ── Тело: каменная грудь, деревянный пояс, каменная набедренная плита, плечи с мхом, деревца ───────────────────


def body(a, p):
    a.box("main", -0.84, 0.84, -0.48, 0.48, 1.12, 1.48)  # таз-плита
    a.box("mainS", -0.9, 0.9, -0.54, -0.42, 1.18, 1.42, bevel=0.03)  # набедренная плита спереди
    a.box("wood", -0.74, 0.74, -0.44, 0.44, 1.44, 2.08)  # пояс из коры
    for x in (-0.5, -0.18, 0.18, 0.5):  # полосы коры
        a.box("woodD", x - 0.06, x + 0.06, -0.46, -0.42, 1.48, 2.04, bevel=0)
    a.box("main", -1.05, 1.05, -0.62, 0.58, 2.0, 2.98)  # грудь
    a.box("mainL", -0.9, 0.9, -0.66, -0.56, 2.08, 2.86, bevel=0.03)  # передняя плита груди
    for (x0, z0), (x1, z1) in (((-0.6, 2.7), (-0.35, 2.45)), ((-0.35, 2.45), (-0.4, 2.2)),  # трещины
                               ((0.5, 2.3), (0.72, 2.55)), ((0.2, 2.82), (0.32, 2.6))):
        BK.bar(a, "crack", Vector((x0, -0.67, z0)), Vector((x1, -0.67, z1)), 0.05, 0.03)
    _moss(a, -0.95, 0.95, -0.66, 0.58, 2.98, drips=((-0.6, 0.22), (0.3, 0.3), (0.75, 0.16)))
    _moss(a, -0.8, -0.2, -0.56, -0.4, 2.05, key="mossD")  # мох на поясе
    _flower(a, 0.42, -0.68, 2.25)
    _flower(a, -0.6, -0.56, 1.32, k=0.8)
    for s in (1, -1):  # плечи-глыбы с мхом
        x0, x1 = sorted((s * 0.95, s * 1.62))
        a.box("main", x0, x1, -0.6, 0.6, 2.42, 3.2)
        a.box("mainS", x0 + 0.06, x1 - 0.06, -0.64, -0.5, 2.5, 3.1, bevel=0.03)
        _moss(a, x0, x1, -0.6, 0.6, 3.2, drips=((x0 + 0.2, 0.3), (x1 - 0.25, 0.42)))
    _tree(a, (0.55, 0.35, 3.1), (0.8, 0.4, 3.95), 0.52)  # большие деревца на спине
    _tree(a, (-0.55, 0.35, 3.1), (-0.85, 0.4, 3.9), 0.5)
    _tree(a, (1.45, 0.1, 3.25), (1.75, 0.12, 3.6), 0.32)  # малые на плечах
    _tree(a, (-1.45, 0.1, 3.25), (-1.75, 0.12, 3.55), 0.3)


# ── Голова: глыба в плечах, мох шапкой, рот-щель, цветок на макушке ──────────────────────────────────────────────


def head(a, p):
    a.box("main", -0.6, 0.6, -1.0, -0.1, 2.72, 3.72)
    a.box("mainS", -0.62, 0.62, -1.02, -0.9, 2.74, 2.9, bevel=0.02)  # челюсть ступенью
    a.box("dark", -0.36, 0.36, -1.04, -0.98, 2.94, 3.0, bevel=0)  # рот-щель
    for x in (-0.24, 0.0, 0.24):  # каменные «зубцы» над ртом
        a.box("mainL", x - 0.08, x + 0.08, -1.05, -0.99, 3.0, 3.06, bevel=0)
    BK.bar(a, "crack", Vector((0.5, -1.01, 3.66)), Vector((0.38, -1.01, 3.48)), 0.05, 0.03)
    _moss(a, -0.6, 0.6, -1.0, -0.1, 3.72, drips=((-0.42, 0.18), (0.45, 0.26)))
    a.box("leaf", -0.02, 0.02, -0.5, -0.46, 3.85, 4.05, bevel=0)  # стебель
    _flower(a, 0.0, -0.48, 4.1, k=0.9)
    a.box("leafL", 0.04, 0.2, -0.52, -0.44, 3.9, 3.96, bevel=0)  # листик


# ── Руки: деревянное плечо, каменное предплечье-глыба с кулаком, мох и цветок ───────────────────────────────────


def upper_arm(a):
    L.limb(a, "wood", UPPER_LEN, 0.3, 0.26, tiers=2, cap=0.5, tail=0.3)
    a.box("woodD", -0.04, 0.04, -0.31, -0.27, -UPPER_LEN + 0.1, 0.05, bevel=0)


def forearm(a, s):
    a.box("main", -0.44, 0.44, -0.46, 0.46, -1.0, 0.1)  # предплечье-глыба
    a.box("mainS", -0.52, 0.52, -0.54, 0.54, -0.2, 0.0, bevel=0.03)  # каменный обруч
    _moss(a, -0.48, 0.48, -0.5, 0.5, 0.1, drips=((-0.25, 0.24), (0.2, 0.16)))
    a.box("main", -0.5, 0.5, -0.56, 0.44, -1.55, -0.95)  # кулак
    for x in (-0.36, -0.12, 0.12, 0.36):  # пальцы-блоки спереди
        a.box("mainL", x - 0.11, x + 0.11, -0.62, -0.44, -1.5, -1.1, bevel=0.03)
    a.box("mainL", s * 0.5, s * 0.6, -0.5, -0.1, -1.4, -1.0)  # большой палец
    _flower(a, 0.0, 0.0, 0.0, m=BK.at(s * 0.53, 0.0, -0.55, yaw=s * 90.0))  # цветок сбоку
    a.box("mossD", s * 0.48, s * 0.53, -0.3, 0.3, -0.8, -0.3, bevel=0)  # мох сбоку


def arm_matrices(g, mb, p, s, arm):
    out, fwd, bend = arm
    x, y, z = SHOULDER
    up = (g @ mb @ Matrix.Translation((s * x, y, z)) @ Matrix.Rotation(math.radians(s * out), 4, "Y")
          @ Matrix.Rotation(math.radians(-fwd), 4, "X"))
    lo = up @ Matrix.Translation((0.0, 0.0, -UPPER_LEN)) @ Matrix.Rotation(math.radians(-bend), 4, "X")
    return up, lo


def extra(add, g, mb, mh, p):
    for (side, s), arm in zip((("L", 1), ("R", -1)), p["arms"]):
        up, lo = arm_matrices(g, mb, p, s, arm)
        add("UpperArm" + side, up, upper_arm)
        add("Forearm" + side, lo, lambda a, s=s: forearm(a, s))


# ── Ноги: деревянные бёдра, каменные сапоги с мхом, пальцы-блоки ────────────────────────────────────────────────


def upper(a, length, front):
    L.limb(a, "wood", length, 0.36, 0.32, tiers=2, sx=1.0, cut=0.3)


def lower(a, length, front):
    L.limb(a, "main", length, 0.46, 0.44, tiers=2, cap=0.7, tail=0.0, sx=1.0, cut=0.2)
    _moss(a, -0.44, 0.44, -0.44, 0.44, -length * 0.35, drips=((-0.2, 0.16), (0.22, 0.24)))


def foot(a, front, name):
    a.box("main", -0.5, 0.5, -0.45, 0.42, -0.34, 0.06)
    a.box("mossD", -0.52, 0.52, -0.2, 0.44, -0.34, -0.22, bevel=0.02)
    for x in (-0.3, 0.0, 0.3):  # пальцы-блоки
        a.box("mainL", x - 0.13, x + 0.13, -0.62, -0.4, -0.34, -0.1, bevel=0.03)


FACE_AT = KB.face_at(sys.modules[__name__], (0.0, -1.05, 3.2))


def build(pose="idle"):
    """Строит лесного голема в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return KB.build(sys.modules[__name__], pose)


PROD_SPEC = KB.prod_spec({
    "UpperArmL": ("Body", "arm", ("bbox", 0.5, 0.5, 1.0), None),
    "UpperArmR": ("Body", "arm", ("bbox", 0.5, 0.5, 1.0), None),
    "ForearmL": ("UpperArmL", "arm", ("bbox", 0.5, 0.5, 1.0), None),
    "ForearmR": ("UpperArmR", "arm", ("bbox", 0.5, 0.5, 1.0), None),
})
