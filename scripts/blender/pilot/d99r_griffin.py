"""Концепт по референсу владельца (2026-12-09), Epic: «Грифон» (D99rGriffin).

Что делает: строит в текущей сцене Blender грифона по референсу владельца в стиле наших боссов (D39) в позах idle,
run_a, run_b, pov и gag. Морда (глаза, веки, брови), птичьи и кошачьи лапы, самоцветы — из набора босса
(boss_kit.py); сборка позы — kit_beast.py.
По референсу: золотое львиное тело, голова орла (кремовые перья, золотой крючковатый клюв), золотой шлем-обруч с
бирюзовым ромбом и два золотых пера-рога, крылья вверх-назад — перья рядами, голубые у основания и золотые на
концах; золотой нагрудник и наплечники с бирюзовыми ромбами, голубой мех под ними; передние лапы — птичьи с тёмными
когтями, задние — львиные; львиный хвост с голубой кисточкой.
Гэг «клич»: клюв открыт, голова вверх, крылья распахнуты вверх.
Части (21): Body, Head, Jaw, Tail, WingL/R, EyelidL/R, BrowL/R + ноги 4 × 3. Правила — docs/CREATURE_QUALITY.md.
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

ID = "D99rGriffin"
NAME_RU = "Грифон"
RARITY = "Epic"
ZONE = 0
NOTES = [
    "По референсу владельца (2026-12-09), в стиле наших боссов (D39): анатомия, цвета и детали — с референса.",
    "Силуэт: сбоку — орлиная голова с клювом, грудь в нагруднике, крылья вверх-назад, львиный круп и хвост с "
    "кисточкой; спереди — клюв, перья-рога, ромб на лбу и на груди; сзади — крылья и кисточка.",
    "Цвета: золотое тело (кольца D39), голубые перья и мех, кремовая голова и грудь, золото доспеха, бирюзовые "
    "ромбы, тёмные когти.",
    "Набор: глаза, веки, брови; птичьи лапы спереди и кошачьи сзади; самоцветы-ромбы в оправе.",
    "Гэг (поза gag): клич — клюв открыт, голова вверх, крылья распахнуты.",
    "Сходство: проверить — не Hippogriff Гарри Поттера (тот серый, без доспеха); золото с голубым — своё.",
]
PALETTE = BK.palette("junk_magnet", main="DDA437", pattern="3D8ED6", light="F3E4C0", dark="3A2A1E", metal="F7CB42",
                     gem="3FD8CF", iris="6A3A1C", beak="F2B630", beakD="C98A1E", claw="3A2A1E", feather="3D8ED6",
                     featherL="6FB4EA", cream="F3E4C0", creamD="DCC79A", brow="8A5A1C", lash="3A2A1E",
                     mainL="EDC05A", mainS="C9902E", mainD="A8741F")
RINGS = BK.RINGS
QUALITY = [
    ("силуэт как на референсе", True, "орлиная голова, крылья вверх-назад, львиный круп, хвост с кисточкой"),
    ("морда и лапы из набора", True, "глаза, веки, брови; птичьи лапы спереди, кошачьи сзади"),
    ("цвета референса, 6", True, "золото, голубой, кремовый, тёмный, бирюза, светлое золото"),
    ("узор и украшения (Epic)", True, "шлем-обруч с ромбом, нагрудник и наплечники с ромбами, перья рядами"),
    ("гэг меняет силуэт", True, "клюв открыт, голова вверх, крылья распахнуты"),
]

K = 0.95
DROP = 0.0
BODY_C = Vector((0.0, 0.2, 1.55))
NECK = Vector((0.0, -1.0, 2.15))
HEAD_P = Vector((0.0, -1.25, 2.4))
HEAD_S = 1.22
JAW_HINGE = Vector((0.0, -1.95, 2.42))
TAIL_ROOT = Vector((0.0, 1.35, 1.75))
WING_ROOT = (0.55, -0.5, 2.05)
EYE_CAM = (0.0, -2.0, 2.85)
POV_PITCH = 10.0
POV_LENS = 16.0

FACE = BK.FaceLayout(front=-1.92, eye=(0.34, 2.86), eye_w=0.36, eye_h=0.66, brow=(0.02, 0.3), nose=(2.5, 0.3),
                     nose_y=-2.5, mouth=(2.3, 0.6), mouth_y=-2.48, cheek=(0.5, 2.5, 0.2), cheek_y=-1.9)
FACE_STYLE = {"eye_h": 0.66, "cut": 0.16, "round": True, "nose": None, "cheek": None, "lid_key": "creamD",
              "brow_len": 1.35, "brow_thick": 0.26, "mouth": False}

LEGS = {
    "FL": (0.56, -0.62, 1.2, 0.5, 0.5, True),
    "FR": (-0.56, -0.62, 1.2, 0.5, 0.5, True),
    "BL": (0.62, 0.95, 1.25, 0.5, 0.52, False),
    "BR": (-0.62, 0.95, 1.25, 0.5, 0.52, False),
}
YAW = 8.0
BIRD_K, PAW_K = 1.05, 0.74
ANK_F, ANK_B = 0.3 * BIRD_K, 0.29 * PAW_K
SOLES = {n: ([(-0.88 * BIRD_K, -0.3 * BIRD_K), (0.5 * BIRD_K, -0.3 * BIRD_K)] if n[0] == "F" else
             [(-0.84 * PAW_K, -0.29 * PAW_K), (0.3 * PAW_K, -0.29 * PAW_K)]) for n in LEGS}
TOE = (0.0, -0.7, -0.22)

_STAND = {"FL": (-0.06, ANK_F, 0.0), "FR": (-0.02, ANK_F, 0.0), "BL": (0.08, ANK_B, 0.0), "BR": (0.04, ANK_B, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (-8.0, 0.0, 4.0), "look": (0.06, 0.0), "cover": 0.1,
             "brow": "angry", "mouth": "smile", "jaw": 0.0, "wing": (22.0, 0.0), "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": -0.05, "pitch": 4.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.04), "cover": 0.12,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (30.0, -10.0), "tail": -14.0,
              "legs": {"FR": (-0.5, ANK_F, 14.0), "BL": (-0.4, ANK_B, 8.0), "FL": (0.4, ANK_F + 0.1, -30.0),
                       "BR": (0.5, ANK_B + 0.1, -32.0)}},
    "run_b": {"lift": 0.1, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.12,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (30.0, 14.0), "tail": 10.0,
              "legs": {"FR": (0.0, ANK_F, 0.0), "BL": (0.05, ANK_B, 0.0), "FL": (-0.24, 0.7, 26.0),
                       "BR": (0.24, 0.66, -26.0)}},
    "gag": {"lift": 0.0, "pitch": -8.0, "head": (0.0, -26.0, 0.0), "look": (0.0, 0.14), "cover": 0.0,
            "brow": "surprised", "mouth": "smile", "jaw": 28.0, "wing": (62.0, 20.0), "tail": 22.0,
            "legs": {"FL": (-0.14, ANK_F, 0.0), "FR": (-0.1, ANK_F, 0.0), "BL": (0.16, ANK_B, 0.0),
                     "BR": (0.1, ANK_B, 0.0)}},
}
POSES["pov"] = POSES["run_a"]

# ── Тело: львиный корпус, кремовая грудь перьями, нагрудник и наплечники с ромбами, голубой мех ──────────────────

BODY = [(-1.1, 1.1), (-1.25, 1.65), (-1.05, 2.1), (-0.4, 2.15), (0.5, 2.0), (1.25, 1.95), (1.48, 1.55), (1.36, 1.08),
        (0.85, 0.95), (-0.5, 0.95)]
SHOULDER = [(-1.1, 1.05), (-1.18, 1.75), (-0.85, 2.02), (-0.2, 1.95), (-0.15, 1.15), (-0.5, 0.95)]
HAUNCH = [(0.5, 1.05), (0.5, 1.8), (0.9, 2.0), (1.4, 1.78), (1.42, 1.15), (1.0, 0.95)]
SH_W, HA_W = 0.86, 0.92


def body(a, p):
    BK.layered(a, "main", BODY, [(0.62, 1.0, 1.0), (0.76, 0.93, 0.88), (0.82, 0.84, 0.74)], (0.2, 1.55))
    BK.layered(a, "main", SHOULDER, [(0.76, 1.0, 1.0), (SH_W, 0.92, 0.9)], (-0.65, 1.5))
    BK.layered(a, "main", HAUNCH, [(0.8, 1.0, 1.0), (HA_W, 0.92, 0.9)], (0.95, 1.5))
    BK.oct_z(a, "mainL", -0.5, 0.5, -0.9, 1.0, 0.2, 0.86, 0.98)  # брюхо
    # кремовая грудь перьями: ступенчатые «чешуйки» сверху вниз (как на референсе — шейный пух)
    for i, (z, w, y) in enumerate(((2.05, 0.62, -1.18), (1.82, 0.7, -1.3), (1.58, 0.62, -1.34))):
        a.box("cream" if i % 2 == 0 else "creamD", -w, w, y - 0.1, y + 0.5, z - 0.28, z, bevel=0.04)
        for x in (-w * 0.5, 0.0, w * 0.5):  # зубцы пуха вниз
            a.box("cream", x - 0.12, x + 0.12, y - 0.11, y + 0.1, z - 0.4, z - 0.27, bevel=0.02)
    # нагрудник: золотая пластина с кантом и бирюзовым ромбом
    m = BK.at(0.0, -1.42, 1.25)
    a.prism("metal", [(-0.5, 0.0), (0.5, 0.0), (0.56, 0.3), (0.0, 0.5), (-0.56, 0.3)], 0.0, 0.14, axis="y",
            matrix=m @ BK.at(z=-0.18))
    a.frame("rim", [(-0.5, 0.0), (0.5, 0.0), (0.56, 0.3), (0.0, 0.5), (-0.56, 0.3)], 0.05, -0.02, 0.1, axis="y",
            bevel=0, matrix=m @ BK.at(z=-0.18))
    BK.gem(a, 0.13, "diamond", m=BK.at(0.0, -1.43, 1.2))
    for x in (-0.54, -0.27, 0.0, 0.27, 0.54):  # голубой мех зубцами под нагрудником (как на референсе)
        a.box("feather", x - 0.13, x + 0.13, -1.38, -0.9, 0.92, 1.12, bevel=0.02)
        a.box("featherL", x - 0.08, x + 0.08, -1.36, -1.0, 0.84, 0.94, bevel=0.02)
    for s in (1, -1):  # наплечники с ромбами и голубой мех под ними; ряды узора на бёдрах
        mp = BK.at(s * (SH_W + 0.02), -0.62, 1.62, yaw=s * 90.0)
        a.prism("metal", BK.regular_oct(0.0, 0.0, 0.42), -0.06, 0.08, axis="y", matrix=mp)
        a.frame("rim", BK.regular_oct(0.0, 0.0, 0.42), 0.05, -0.08, 0.04, axis="y", bevel=0, matrix=mp)
        BK.gem(a, 0.12, "diamond", m=mp @ BK.at(y=-0.06))
        for k in range(4):  # голубой мех зубцами под наплечником
            y = -0.98 + k * 0.24
            a.box("feather", s * SH_W - 0.06, s * SH_W + 0.06, y, y + 0.22, 1.05, 1.3, bevel=0.02)
            a.box("feather", s * SH_W - 0.05, s * SH_W + 0.05, y + 0.04, y + 0.18, 0.92, 1.06, bevel=0.02)
        BK.rows(a, "mainS", w=0.6, h=0.4, nx=2, ny=2, r=0.06, m=BK.at(s * HA_W, 0.95, 1.55, yaw=s * 90.0))
    BK.edge(a, ("metal", "pattern"), length=1.0, h=0.12, m=BK.at(0.0, -0.25, 2.16, pitch=-90.0, yaw=90.0))


# ── Голова орла: кремовые перья, крючковатый клюв, шлем-обруч с ромбом, перья-рога, голубой затылок ─────────────


def head(a, p):
    a.box("cream", -0.58, 0.58, -1.92, -0.95, 2.3, 3.2)  # череп
    BK.oct_y(a, "cream", -0.64, 0.64, 2.4, 3.0, 0.16, -1.8, -1.05)  # скулы
    for s in (1, -1):  # перья щёк ступенями назад-вниз
        for i in range(3):
            z = 2.6 - i * 0.22
            a.box("cream" if i % 2 else "creamD", s * 0.58, s * (0.7 - i * 0.03), -1.6 + i * 0.12, -0.95, z - 0.2, z,
                  bevel=0.02)
    # голубой затылок: перья назад
    for i, (z, ln) in enumerate(((3.05, 0.55), (2.8, 0.62), (2.55, 0.5))):
        a.box("feather" if i % 2 == 0 else "featherL", -0.5, 0.5, -1.0, -1.0 + ln, z - 0.2, z, bevel=0.03)
    # клюв: верхняя часть — клин вперёд с крючком вниз, полоса у основания
    beak = [(2.8, -1.9), (2.8, -2.12), (2.66, -2.38), (2.42, -2.5), (2.2, -2.46), (2.3, -2.34), (2.44, -1.9)]
    a.prism("beak", beak, -0.24, 0.24, axis="x")
    a.prism("beak", [(2.8, -1.9), (2.8, -2.08), (2.6, -2.14), (2.44, -1.9)], -0.3, 0.3, axis="x")  # основание
    a.prism("beakD", [(2.3, -2.34), (2.2, -2.46), (2.27, -2.48), (2.36, -2.38)], -0.25, 0.25, axis="x", bevel=0)
    a.box("beakD", -0.32, 0.32, -1.98, -1.88, 2.42, 2.84, bevel=0)  # восковица
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.06, 0.13), -2.2, -2.12, 2.74, 2.8, bevel=0)  # ноздри
    # шлем-обруч: золотой край над глазами, ромб на лбу, два пера-рога
    a.box("metal", -0.62, 0.62, -1.98, -1.85, 3.12, 3.3)
    a.box("rim", -0.6, 0.6, -2.0, -1.97, 3.14, 3.18, bevel=0)
    a.prism("metal", [(-0.24, 3.1), (0.24, 3.1), (0.0, 3.6)], -1.98, -1.86, axis="y")
    BK.gem(a, 0.12, "diamond", m=BK.at(0.0, -1.99, 3.33))
    for s in (1, -1):
        for i, (q0, q1, w) in enumerate((((0.4, -1.55, 3.15), (0.5, -1.4, 3.75), 0.26),
                                          ((0.5, -1.4, 3.75), (0.56, -1.2, 4.05), 0.16))):
            BK.bar(a, "metal", Vector((s * q0[0], q0[1], q0[2])), Vector((s * q1[0], q1[1], q1[2])), w)
        BK.bar(a, "feather", Vector((s * 0.5, -1.3, 3.1)), Vector((s * 0.62, -1.05, 3.55)), 0.16)


def jaw(a, p):
    """Нижняя часть клюва (открывается в гэге) и тёмная пасть."""
    a.prism("beakD", [(2.44, -1.9), (2.4, -2.26), (2.3, -2.32), (2.24, -2.2), (2.26, -1.9)], -0.2, 0.2, axis="x")
    a.box("dark", -0.22, 0.22, -2.3, -1.95, 2.42, 2.45, bevel=0)


# ── Крылья: золотая кость по переднему краю, перья рядами — голубые у основания, золотые на концах ──────────────

ARM = [(0.0, 0.0), (0.1, 0.9), (0.55, 1.75), (1.1, 2.15)]  # (y назад, z вверх)
PRIMARY = [(0.15, 0.6, 0.85), (0.3, 1.0, 1.05), (0.45, 1.35, 1.3), (0.62, 1.65, 1.5), (0.85, 1.92, 1.6),
           (1.1, 2.12, 1.55)]  # (y, z основания на кости, длина пера)


def wing(a, p, s):
    for (y0, z0), (y1, z1) in zip(ARM, ARM[1:]):
        BK.bar(a, "metal", Vector((0.0, y0, z0)), Vector((0.0, y1, z1)), 0.26, 0.2)
    for i, (y, z, ln) in enumerate(PRIMARY):
        d = Vector((0.0, 1.0, -0.08 + i * 0.05)).normalized()
        b0 = Vector((0.0, y, z))
        mid = b0 + d * ln * 0.5
        BK.bar(a, "feather", b0, mid, 0.08, 0.26)
        BK.bar(a, "metal", mid - d * 0.02, b0 + d * ln, 0.07, 0.26)
        BK.bar(a, "featherL", b0 - Vector((0.0, 0.0, 0.1)), b0 + d * ln * 0.3 - Vector((0.0, 0.0, 0.1)), 0.1, 0.2)
    a.box("mainS", -0.12, 0.12, -0.1, 0.25, -0.15, 0.25)  # плечо крыла


def wing_matrix(g, mb, p, s):
    out, up = p["wing"]
    x, y, z = WING_ROOT
    return (g @ mb @ Matrix.Translation((s * x, y, z)) @ Matrix.Rotation(math.radians(-s * out), 4, "Z")
            @ Matrix.Rotation(math.radians(s * (6.0 + up * 0.3)), 4, "Y") @ Matrix.Rotation(math.radians(-up), 4, "X")
            @ Matrix.Scale(1.25, 4))


# ── Хвост: львиный, тонкий дугой вверх, голубая кисточка ступенями ──────────────────────────────────────────────

TAIL = [Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.55, -0.3)), Vector((0.0, 1.0, -0.1)), Vector((0.0, 1.22, 0.45))]


def tail(a, p):
    for i, (p0, p1) in enumerate(zip(TAIL, TAIL[1:])):
        BK.bar(a, "main", p0, p1, 0.2 - i * 0.02)
    end = TAIL[-1]
    C.blob(a, "feather", (end.x, end.y, end.z + 0.25), 0.26, 0.24, 0.36, n=4)
    C.blob(a, "featherL", (end.x, end.y - 0.04, end.z + 0.5), 0.16, 0.15, 0.2, n=3)


def extra(add, g, mb, mh, p):
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p))
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), lambda a: tail(a, p))
    for side, s in (("L", 1), ("R", -1)):
        add("Wing" + side, wing_matrix(g, mb, p, s), lambda a, s=s: wing(a, p, s))


# ── Ноги: передние — орлиные (золотая чешуя, тёмные когти), задние — львиные ────────────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.46, 0.38, tiers=3, front=0.08 if front else 0.0, back=0.0 if front else 0.14,
           sx=0.88)


def lower(a, length, front):
    if front:  # птичья голень: уже, с поперечными щитками
        L.limb(a, "beak", length, 0.28, 0.26, tiers=2, cap=0.7, tail=0.0, sx=0.95)
        for k in range(4):  # голубая «манжета» перьев на локте
            ang = math.radians(45.0 + 90.0 * k)
            a.box("feather", -0.12, 0.12, -0.12, 0.12, -0.04, 0.2, bevel=0.02,
                  matrix=Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((0.0, -0.26, 0.0)))
        for z in (-0.18, -0.36):
            a.box("beakD", -0.27, 0.27, -0.3, -0.24, z - 0.05, z, bevel=0)
    else:
        L.limb(a, "main", length, 0.36, 0.34, tiers=2, cap=0.7, tail=0.0, sx=0.92)


def foot(a, front, name):
    if front:
        BK.bird_foot(a, key="beak", stripe="beakD", claw="claw", m=BK.at(k=BIRD_K))
    else:
        BK.paw_cat(a, toes=4, claws=True, key="main", toe="mainL", groove="mainD", pad="mainD", claw="claw",
                   m=BK.at(k=PAW_K))


FACE_AT = KB.face_at(sys.modules[__name__], (0.0, -2.4, 2.75))


def build(pose="idle"):
    """Строит грифона в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return KB.build(sys.modules[__name__], pose)


PROD_SPEC = KB.prod_spec({
    "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
    "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
    "WingL": ("Body", "wing", ("bbox", 0.5, 0.5, 0.0), None),
    "WingR": ("Body", "wing", ("bbox", 0.5, 0.5, 0.0), None),
})
