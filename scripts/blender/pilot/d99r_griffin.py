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
PALETTE = BK.palette("junk_magnet", main="C49A52", pattern="4C86B4", light="EADCB0", dark="2E2A28", metal="DDB862",
                     metalL="EAC97A", rim="8E6A30", gem="5CD0CC", iris="6A3A1C", beak="D9AE58", beakD="B08638",
                     claw="3A3430", feather="4C86B4", featherL="78AFD4", featherD="3A6C94", cream="DCCB98",
                     creamD="C6B27E", brow="9B723C", lash="2E2A28", mainL="D6B66C", mainS="B08A48", mainD="9B723C")
RINGS = BK.RINGS
BLOCKS = {"cell": 0.6, "contrast": 0.16, "keys": {"cream", "creamD", "feather", "featherL", "featherD", "metal",
                                                  "beak", "mainL"}}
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
NECK = Vector((0.0, -1.0, 2.3))
HEAD_P = Vector((0.0, -1.0, 2.0))
HEAD_S = 1.0  # v5: голова меньше — у референса треть высоты, не половина
HEAD_OFF = (0.0, 0.1, -0.1)
JAW_HINGE = Vector((0.0, -1.95, 2.32))
TAIL_ROOT = Vector((0.0, 1.58, 1.72))
WING_ROOT = (0.55, -0.5, 2.05)
EYE_CAM = (0.0, -2.0, 2.85)
POV_PITCH = 10.0
POV_LENS = 16.0

FACE = BK.FaceLayout(front=-1.92, eye=(0.38, 3.0), eye_w=0.36, eye_h=0.68, brow=(0.02, 0.3), nose=(2.5, 0.3),
                     nose_y=-2.5, mouth=(2.3, 0.6), mouth_y=-2.48, cheek=(0.5, 2.5, 0.2), cheek_y=-1.9)
FACE_STYLE = {"eye_h": 0.68, "cut": 0.16, "round": True, "nose": None, "cheek": None, "lid_key": "creamD",
              "brow_len": 1.1, "brow_thick": 0.2, "mouth": False}

LEGS = {
    "FL": (0.56, -0.9, 1.38, 0.64, 0.62, True),
    "FR": (-0.56, -0.9, 1.38, 0.64, 0.62, True),
    "BL": (0.62, 1.2, 1.25, 0.64, 0.64, False),
    "BR": (-0.62, 1.2, 1.25, 0.64, 0.64, False),
}
YAW = 8.0
BIRD_K, PAW_K = 1.2, 0.8
ANK_F, ANK_B = 0.3 * BIRD_K, 0.29 * PAW_K
SOLES = {n: ([(-0.88 * BIRD_K, -0.3 * BIRD_K), (0.5 * BIRD_K, -0.3 * BIRD_K)] if n[0] == "F" else
             [(-0.84 * PAW_K, -0.29 * PAW_K), (0.3 * PAW_K, -0.29 * PAW_K)]) for n in LEGS}
TOE = (0.0, -0.7, -0.22)

_STAND = {"FL": (-0.06, ANK_F, 0.0), "FR": (-0.02, ANK_F, 0.0), "BL": (0.08, ANK_B, 0.0), "BR": (0.04, ANK_B, 0.0)}
POSES = {
    "idle": {"lift": 0.26, "pitch": 0.0, "head": (10.0, 0.0, 4.0), "look": (0.06, 0.0), "cover": 0.1,
             "brow": "angry", "mouth": "smile", "jaw": 0.0, "wing": (15.0, 5.0), "wing_k": 0.9, "tail": -40.0, "legs": _STAND},
    "run_a": {"lift": 0.21, "pitch": 4.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.04), "cover": 0.12,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (30.0, -10.0), "tail": -14.0,
              "legs": {"FR": (-0.5, ANK_F, 14.0), "BL": (-0.4, ANK_B, 8.0), "FL": (0.4, ANK_F + 0.1, -30.0),
                       "BR": (0.5, ANK_B + 0.1, -32.0)}},
    "run_b": {"lift": 0.36, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.12,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (30.0, 14.0), "tail": 10.0,
              "legs": {"FR": (0.0, ANK_F, 0.0), "BL": (0.05, ANK_B, 0.0), "FL": (-0.24, 0.7, 26.0),
                       "BR": (0.24, 0.66, -26.0)}},
    "gag": {"lift": 0.26, "pitch": -8.0, "head": (0.0, -26.0, 0.0), "look": (0.0, 0.14), "cover": 0.0,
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
    # v4: крупные чистые массы
    KB.chunk(a, "main", (0.0, 0.52, 1.55), 0.66, 1.26, 0.48, step=0.16)  # львиное тело (v5: ниже груди, длиннее)
    for sx in (1, -1):
        KB.chunk(a, "main", (sx * 0.54, 1.14, 1.5), 0.38, 0.5, 0.46, step=0.16)  # бедро (v5: ниже, не «ящик»)
        KB.chunk(a, "main", (sx * 0.56, -0.6, 1.64), 0.4, 0.48, 0.6, step=0.16)  # плечо
    KB.chunk(a, "cream", (0.0, -1.02, 2.0), 0.74, 0.6, 0.72, step=0.14)  # большая пушистая грудь
    # кремовые перья слоями: 5 рядов «чешуек» с зубчатым нижним краем от шеи до пояса, каждый ряд выступает
    for i in range(5):
        z, w, y = 2.78 - i * 0.3, 0.8 - i * 0.02, -1.72 + i * 0.05
        key = "cream" if i % 2 == 0 else "creamD"
        a.box(key, -w, w, y, y + 0.6, z - 0.24, z, bevel=0.03)
        n = 5
        for k in range(n):  # зубцы пера вниз
            x = -w + (k + 0.5) * 2 * w / n
            a.box(key, x - w / n + 0.02, x + w / n - 0.02, y - 0.02, y + 0.5, z - 0.38, z - 0.22, bevel=0.02)
    # синий пояс перьев вокруг талии, зубцами вниз (v4)
    a.box("feather", -0.86, 0.86, -1.5, 0.1, 0.94, 1.2, bevel=0.03)  # полоса под грудью и по бокам живота
    # нагрудник: золотая пластина с кантом и бирюзовым ромбом
    plate = [(-0.62, 0.0), (0.62, 0.0), (0.7, 0.36), (0.0, 0.62), (-0.7, 0.36)]
    m = BK.at(0.0, -1.66, 1.1)
    a.prism("metal", plate, 0.0, 0.18, axis="y", matrix=m)
    a.frame("rim", plate, 0.06, -0.02, 0.12, axis="y", bevel=0, matrix=m)
    a.prism("metalL", BK.scaled(plate, 0.7, 0.0, 0.3), -0.03, 0.0, axis="y", bevel=0, matrix=m)
    BK.gem(a, 0.19, "diamond", m=BK.at(0.0, -1.7, 1.4))
    for x in (-0.56, -0.28, 0.0, 0.28, 0.56):  # голубой мех зубцами под нагрудником
        a.box("feather", x - 0.15, x + 0.15, -1.62, -0.9, 0.8, 1.16, bevel=0.02)
        a.box("featherL", x - 0.1, x + 0.1, -1.6, -1.0, 0.68, 0.82, bevel=0.02)
    for sx in (1, -1):  # наплечники с ромбами и голубой мех под ними
        mp = BK.at(sx * 0.98, -0.6, 1.66, yaw=sx * 90.0)
        a.prism("metal", BK.regular_oct(0.0, 0.0, 0.5), -0.06, 0.1, axis="y", matrix=mp)
        a.frame("rim", BK.regular_oct(0.0, 0.0, 0.5), 0.06, -0.08, 0.06, axis="y", bevel=0, matrix=mp)
        BK.gem(a, 0.16, "diamond", m=mp @ BK.at(y=-0.08))
        for k in range(4):
            y = -1.0 + k * 0.24
            a.box("feather", sx * 0.92 - 0.07, sx * 0.92 + 0.07, y, y + 0.22, 1.0, 1.24, bevel=0.02)
        BK.rows(a, "mainS", w=0.6, h=0.4, nx=2, ny=2, r=0.06, m=BK.at(sx * 0.93, 1.05, 1.5, yaw=sx * 90.0))


# ── Голова орла: кремовые перья, крючковатый клюв, шлем-обруч с ромбом, перья-рога, голубой затылок ─────────────


def head(a, p):
    a.box("cream", -0.58, 0.58, -1.92, -0.95, 2.3, 3.32)  # череп
    BK.oct_y(a, "cream", -0.64, 0.64, 2.4, 3.0, 0.16, -1.8, -1.05)  # скулы
    for s in (1, -1):  # перья щёк ступенями назад-вниз
        for i in range(3):
            z = 2.6 - i * 0.22
            a.box("cream" if i % 2 else "creamD", s * 0.58, s * (0.7 - i * 0.03), -1.6 + i * 0.12, -0.95, z - 0.2, z,
                  bevel=0.02)
    for s in (1, -1):  # голубая полоса перьев за глазом, как на референсе
        a.box("feather", s * 0.56, s * 0.61, -1.7, -1.05, 2.78, 2.94, bevel=0.01)
        a.box("featherL", s * 0.56, s * 0.6, -1.5, -1.05, 2.94, 3.04, bevel=0.01)
    # голубой затылок: перья назад
    for i, (z, ln) in enumerate(((3.05, 0.55), (2.8, 0.62), (2.55, 0.5))):
        a.box("feather" if i % 2 == 0 else "featherL", -0.5, 0.5, -1.0, -1.0 + ln, z - 0.2, z, bevel=0.03)
    # клюв: верхняя часть — клин вперёд с крючком вниз, полоса у основания
    # v5: клюв крупный, как у референса — почти во всю ширину головы, выраженный крючок вниз
    beak = [(2.8, -1.9), (2.82, -2.2), (2.72, -2.5), (2.5, -2.72), (2.24, -2.76), (2.06, -2.66), (2.16, -2.56),
            (2.3, -2.38), (2.34, -1.9)]  # верх ниже глаз — глаза видны спереди
    a.prism("beak", beak, -0.3, 0.3, axis="x")
    a.prism("beak", [(2.82, -1.9), (2.82, -2.12), (2.54, -2.2), (2.34, -1.9)], -0.38, 0.38, axis="x")  # основание
    a.prism("beakD", [(2.16, -2.56), (2.06, -2.66), (2.12, -2.74), (2.24, -2.7)], -0.31, 0.31, axis="x", bevel=0)
    a.box("beakD", -0.42, 0.42, -1.98, -1.88, 2.36, 2.84, bevel=0)  # восковица
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.3, 0.33), -2.26, -2.14, 2.6, 2.68, bevel=0)  # тёмная ноздря сбоку
    # шлем-обруч: золотой край над глазами, ромб на лбу, два пера-рога
    a.box("metal", -0.64, 0.64, -1.98, -1.0, 3.28, 3.46)
    a.box("rim", -0.62, 0.62, -2.0, -1.97, 3.3, 3.34, bevel=0)
    a.prism("metal", [(-0.28, 3.26), (0.28, 3.26), (0.0, 3.8)], -2.0, -1.86, axis="y")
    a.frame("rim", [(-0.28, 3.26), (0.28, 3.26), (0.0, 3.8)], 0.04, -2.02, -1.98, axis="y", bevel=0)
    BK.gem(a, 0.14, "diamond", m=BK.at(0.0, -2.01, 3.46))
    for s in (1, -1):
        for i, (q0, q1, w) in enumerate((((0.4, -1.5, 3.3), (0.5, -1.05, 3.72), 0.26),  # v5: перья назад
                                          ((0.5, -1.05, 3.72), (0.56, -0.6, 3.92), 0.16))):
            BK.bar(a, "metal", Vector((s * q0[0], q0[1], q0[2])), Vector((s * q1[0], q1[1], q1[2])), w)
        BK.bar(a, "feather", Vector((s * 0.5, -1.3, 3.24)), Vector((s * 0.62, -1.05, 3.7)), 0.16)


def jaw(a, p):
    """Нижняя часть клюва (открывается в гэге) и тёмная пасть."""
    a.prism("beakD", [(2.34, -1.9), (2.3, -2.28), (2.2, -2.38), (2.1, -2.24), (2.1, -1.9)], -0.24, 0.24, axis="x")
    a.box("dark", -0.24, 0.24, -2.28, -1.95, 2.32, 2.35, bevel=0)


# ── Крылья: золотая кость по переднему краю, перья рядами — голубые у основания, золотые на концах ──────────────

ARM = [(0.0, 0.0), (0.35, 0.75), (1.05, 1.5), (1.9, 2.05)]  # (y назад, z вверх) — v5: передний край вверх-назад к высокому кончику


def _arm_at(t):
    """Точка на кости крыла, t от 0 (плечо) до 1 (запястье)."""
    seg = [(Vector((0.0, *q0)), Vector((0.0, *q1))) for q0, q1 in zip(ARM, ARM[1:])]
    lens = [(q1 - q0).length for q0, q1 in seg]
    d = t * sum(lens)
    for (q0, q1), ln in zip(seg, lens):
        if d <= ln:
            return q0.lerp(q1, d / ln)
        d -= ln
    return seg[-1][1]


def _feather(a, key, b0, d, ln, w, h):
    """Перо: брусок назад и ступенчатый кончик (уже и короче)."""
    BK.bar(a, key, b0, b0 + d * ln, w, h)
    BK.bar(a, key, b0 + d * (ln - 0.02), b0 + d * (ln + 0.14), w * 0.8, h * 0.55)


def wing(a, p, s):
    for (y0, z0), (y1, z1) in zip(ARM, ARM[1:]):  # кость — толстый золотой брус по переднему краю
        BK.bar(a, "metal", Vector((0.0, y0, z0)), Vector((0.0, y1, z1)), 0.3, 0.24)
    n = 13  # v5: перья внахлёст — сплошное крыло без щелей
    for i in range(n):  # три слоя перьев рядами: длинные золотые, голубые кроющие, светлые у кости
        t = 0.12 + 0.88 * i / (n - 1)
        b0 = _arm_at(t) - Vector((0.0, 0.0, 0.08))
        d = Vector((0.0, 0.62, -0.78 + 0.3 * t)).normalized()  # v5: перья свисают от края вниз-назад веером
        ln = 0.75 + 0.85 * t
        _feather(a, "mainL" if i % 2 else "metal", b0, d, ln, 0.08, 0.3)
        _feather(a, "feather" if i % 2 else "featherD", b0 + Vector((0.0, 0.02, 0.0)), d, ln * 0.58, 0.14, 0.3)
        _feather(a, "featherL", b0 + Vector((0.0, 0.04, 0.0)), d, ln * 0.28, 0.2, 0.28)
    a.box("mainS", -0.14, 0.14, -0.1, 0.25, -0.15, 0.25)  # плечо крыла


def wing_matrix(g, mb, p, s):
    out, up = p["wing"]
    x, y, z = WING_ROOT
    return (g @ mb @ Matrix.Translation((s * x, y, z)) @ Matrix.Rotation(math.radians(-s * out), 4, "Z")
            @ Matrix.Rotation(math.radians(s * (6.0 + up * 0.3)), 4, "Y") @ Matrix.Rotation(math.radians(-up), 4, "X")
            @ Matrix.Scale(1.25 * p.get("wing_k", 1.0), 4))


# ── Хвост: львиный, тонкий дугой вверх, голубая кисточка ступенями ──────────────────────────────────────────────

TAIL = [Vector((0.00, 0.00, 0.00)), Vector((0.07, 0.79, -0.54)), Vector((0.13, 1.52, -0.41)), Vector((0.20, 1.91, 0.41))]  # v5: дугой вниз, кисточка на середине высоты (подбор по наложению)

TUFT = Vector((0.0, 0.05, 0.6))  # кисточка относительно конца хвоста
TUFT_S = 0.9


def tail(a, p):
    for i, (p0, p1) in enumerate(zip(TAIL, TAIL[1:])):
        BK.bar(a, "main", p0, p1, 0.3 - i * 0.03)  # v5: хвост толще
    e = TAIL[-1] + TUFT
    k = TUFT_S
    C.blob(a, "feather", (e.x, e.y, e.z), 0.38 * k, 0.34 * k, 0.5 * k, n=4)  # v5: кисточка крупнее
    C.blob(a, "featherD", (e.x, e.y + 0.07 * k, e.z - 0.25 * k), 0.28 * k, 0.26 * k, 0.26 * k, n=3)
    C.blob(a, "featherL", (e.x, e.y - 0.11 * k, e.z + 0.42 * k), 0.22 * k, 0.2 * k, 0.26 * k, n=3)


def extra(add, g, mb, mh, p):
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p))
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), lambda a: tail(a, p))
    for side, s in (("L", 1), ("R", -1)):
        add("Wing" + side, wing_matrix(g, mb, p, s), lambda a, s=s: wing(a, p, s))


# ── Ноги: передние — орлиные (золотая чешуя, тёмные когти), задние — львиные ────────────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.46, 0.38, tiers=1, front=0.08 if front else 0.0, back=0.0 if front else 0.14,
           sx=0.88)


def lower(a, length, front):
    if front:  # птичья голень: уже, с поперечными щитками
        L.limb(a, "main", length, 0.34, 0.32, tiers=1, cap=0.7, tail=0.0, sx=0.95)
        for k in range(4):  # голубая «манжета» перьев на локте
            ang = math.radians(45.0 + 90.0 * k)
            a.box("feather", -0.12, 0.12, -0.12, 0.12, -0.04, 0.2, bevel=0.02,
                  matrix=Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((0.0, -0.26, 0.0)))
        for z in (-0.18, -0.36):
            a.box("mainD", -0.33, 0.33, -0.36, -0.3, z - 0.05, z, bevel=0)
    else:
        L.limb(a, "main", length, 0.36, 0.34, tiers=1, cap=0.7, tail=0.0, sx=0.92)


def foot(a, front, name):
    if front:
        BK.bird_foot(a, key="main", stripe="mainD", claw="claw", m=BK.at(k=BIRD_K))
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
