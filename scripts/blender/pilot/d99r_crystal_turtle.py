"""Концепт по референсу владельца (2026-12-09, v2 по замечаниям дизайнера), Epic: «Кристальная черепаха».

Что делает: строит в текущей сцене Blender кристальную черепаху (D99rCrystalTurtle) по референсу владельца в стиле
наших боссов (D39: ступени, кольца, блоки 2–3 близких оттенков) в позах idle, run_a, run_b, pov и gag. Из набора
босса (boss_kit.py) — только глаза, веки и брови, подогнанные под круглую голову; сборка позы — kit_beast.py.
По референсу (v3 по замечаниям дизайнера): круглый купол из шестиугольных плит — макушка, пояс из шести и пояс из
двенадцати, бирюзовые и фиолетовые через одну; на части плит кристаллы (голубые и фиолетовые) в золотых шестигранных
оправах, большой кристалл на макушке; широкий золотой обод с насечками; бежевый пластрон.
Круглая черепашья голова на шее из-под панциря: купол ступенями, бежевая нижняя челюсть, фиолетовые пятна. Лапы —
короткие толстые столбики по углам панциря, тело низко у земли, с фиолетовыми камнями и тремя золотыми когтями; короткий хвостик с кристаллом.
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
                     iceL="E8F6FF", brow="4A8684", lash="4A8684", beak="C8A878", beakD="A88A5E", spot="8A62B4",
                     stone="9A6AC8", stoneL="D2B6F0", claw="D8AA5C")
RINGS = BK.RINGS
BLOCKS = {"cell": 0.6, "contrast": 0.16, "keys": {"shellP", "shellT", "shellPL", "shellTL", "metal", "metalL", "light",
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
HEAD_S = 1.1
HEAD_OFF = (0.0, -0.5, -0.3)  # v5: подобрано по наложению (tune/crystal_turtle.json)  # голова вперёд из-под обода
JAW_HINGE = Vector((0.0, -2.2, 1.16))
TAIL_ROOT = Vector((0.0, 2.5, 1.0))
EYE_CAM = (0.0, -3.1, 1.85)
POV_PITCH = 10.0
POV_LENS = 16.0

_EYE_Z = 1.78
FACE = BK.FaceLayout(front=-2.61, eye=(0.24, _EYE_Z), eye_w=0.26,
                     eye_h=0.62, brow=(0.02, 0.3), nose=(1.4, 0.3), nose_y=-3.2, mouth=(1.3, 0.6), mouth_y=-3.2,
                     cheek=(0.4, 1.4, 0.2), cheek_y=-2.8)
FACE_STYLE = {"eye_h": 0.62, "cut": 0.2, "round": False, "nose": None, "cheek": None, "lid_key": "mainD",
              "brow_len": 1.0, "brow_thick": 0.18, "mouth": False}

LEGS = {
    "FL": (1.15, -1.35, 0.82, 0.45, 0.42, True),  # v5: толстые лапы-столбы видны из-под обода (длины = прямая лапа)
    "FR": (-1.15, -1.35, 0.82, 0.45, 0.42, True),
    "BL": (1.2, 1.6, 0.82, 0.45, 0.42, False),
    "BR": (-1.2, 1.6, 0.82, 0.45, 0.42, False),
}
YAW = 14.0
ANK = 0.3
SOLE = [(-0.62, -0.3), (0.4, -0.3)]
SOLES = {n: SOLE for n in LEGS}
TOE = (0.0, -0.6, -0.2)

_STAND = {"FL": (-0.04, ANK, 0.0), "FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "BR": (0.02, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.35, "pitch": 0.0, "head": (24.0, 0.0, 3.0), "look": (0.06, 0.0), "cover": 0.12,
             "brow": "calm", "mouth": "smile", "jaw": 0.0, "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": 0.16, "pitch": 3.0, "head": (0.0, 6.0, 0.0), "look": (0.0, -0.04), "cover": 0.16,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "tail": -10.0,
              "legs": {"FR": (-0.3, ANK, 10.0), "BL": (-0.26, ANK, 8.0), "FL": (0.26, ANK + 0.1, -22.0),
                       "BR": (0.3, ANK + 0.1, -24.0)}},
    "run_b": {"lift": 0.26, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.16,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.04, ANK, 0.0), "FL": (-0.16, 0.5, 20.0),
                       "BR": (0.16, 0.46, -20.0)}},
    "gag": {"lift": 0.32, "pitch": -12.0, "head": (0.0, -26.0, 0.0), "look": (0.0, 0.14), "cover": 0.0,
            "brow": "surprised", "mouth": "smile", "jaw": 32.0, "tail": 20.0,
            "legs": {"FL": (-0.3, 0.62, 18.0), "FR": (-0.26, 0.56, 14.0), "BL": (0.12, ANK, 0.0),
                     "BR": (0.08, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]

# ── Панцирь: круглый купол из шестиугольных плит, кристаллы в золотых оправах, обод ──────────────────────────

SHELL_C = Vector((0.0, 0.15, 1.0))  # центр купола (эллипсоид)
SHELL_R = (1.78, 2.04, 1.62)  # полуоси купола: x, y (длиннее), z — v5: купол выше
# купол — мозаика шестиугольников (дизайнер v3): плоская сетка из 19 шестиугольников (центр, 6, 12) натянута на
# эллипсоид, общие вершины соседних плит совпадают — плиты стыкуются без щелей, как грани круглого купола.
HEX_C = 1.0  # радиус шестиугольника в плоской сетке
HEX_RHO = 4.7  # радиус сетки, который ложится на экватор купола (90°)
GEM_AT = {(0, 0): "amethyst", (1, 0): "ice", (-1, 0): "amethyst", (0, -1): "ice", (1, -1): "amethyst",
          (2, 0): "ice", (-2, 0): "ice", (-2, 1): "amethyst", (2, -2): "amethyst"}  # спереди у головы — без кристаллов


def _dome(u, v):
    """Точка плоской сетки (u — вбок, v — вперёд) на куполе и наружная нормаль."""
    rho = math.hypot(u, v)
    t = math.radians(min(rho / HEX_RHO * 90.0, 88.0))  # плиты кончаются над ободом — без «юбки»
    su, cv = (u / rho, v / rho) if rho > 1e-6 else (0.0, 1.0)
    rx, ry, rz = SHELL_R
    p = Vector((rx * math.sin(t) * su, SHELL_C.y - ry * math.sin(t) * cv, SHELL_C.z + rz * math.cos(t)))
    d = p - SHELL_C
    return p, Vector((d.x / rx ** 2, d.y / ry ** 2, d.z / rz ** 2)).normalized()


def _cells():
    """Шестиугольники сетки до второго кольца: (q, r, центр (u, v), углы)."""
    for q in range(-2, 3):
        for r in range(-2, 3):
            if max(abs(q), abs(r), abs(q + r)) > 2:
                continue
            cu, cv = HEX_C * math.sqrt(3.0) * (q + r / 2.0), HEX_C * 1.5 * r
            corners = [(cu + HEX_C * math.cos(math.radians(30 + 60 * k)), cv + HEX_C * math.sin(math.radians(30 + 60 * k)))
                       for k in range(6)]
            yield q, r, (cu, cv), corners


def _plate(a, centre, corners, key, gem):
    """Плита: плоская грань по касательной в центре, углы — на куполе; светлая середина, оправа с кристаллом."""
    p, n = _dome(*centre)
    pts3 = [_dome(*c)[0] for c in corners]
    xa = (pts3[0] - p)
    xa = (xa - n * xa.dot(n)).normalized()
    m = Matrix((xa, n.cross(xa), n)).transposed().to_4x4()
    m.translation = p
    inv = m.inverted()
    pts = BK.scaled([(q.x, q.y) for q in (inv @ v for v in pts3)], 0.97)  # тонкий шов между плитами
    a.prism(key, pts, -0.3, 0.02, axis="z", matrix=m)
    a.prism(key + "L", BK.scaled(pts, 0.62), 0.02, 0.06, axis="z", bevel=0, matrix=m)  # светлая середина
    if gem:
        big = centre == (0.0, 0.0)
        g = 0.34 if big else 0.28
        a.prism("metal", C.ngon(0.0, 0.0, g, n=6, phase=0.0), 0.04, 0.16, axis="z", matrix=m)  # золотая оправа
        a.frame("rim", C.ngon(0.0, 0.0, g + 0.01, n=6, phase=0.0), 0.03, 0.15, 0.17, axis="z", bevel=0, matrix=m)
        KB.crystal(a, gem, gem + "L", 0.42 if big else 0.32, 0.9 if big else 0.6, m=m @ BK.at(z=0.14))


def body(a, p):
    rx, ry, rz = SHELL_R
    C.blob(a, "mainD", tuple(SHELL_C), rx - 0.14, ry - 0.14, rz - 0.14, n=4, cut=0.35, z0=SHELL_C.z)  # швы
    cells = sorted(_cells(), key=lambda c: (max(abs(c[0]), abs(c[1]), abs(c[0] + c[1])),
                                            math.atan2(c[2][0], c[2][1])))
    k = 0
    for q, r, centre, corners in cells:  # v5: по кольцу две фиолетовых, одна бирюзовая (как у референса)
        key = "shellT" if (q, r) != (0, 0) and k % 3 == 1 else "shellP"
        k = k + 1 if (q, r) != (0, 0) else 0
        _plate(a, centre, corners, key, GEM_AT.get((q, r)))
    # обод: широкий золотой пояс по нижнему краю купола, насечки и светлая кромка
    ring = [(rx * 1.14 * math.sin(math.radians(f)), SHELL_C.y - ry * 1.14 * math.cos(math.radians(f)))
            for f in range(0, 360, 24)]
    a.frame("metal", ring, 0.62, 0.62, 1.22, axis="z")  # широкий, хорошо виден (v4)
    a.frame("metalL", [(x * 1.004, SHELL_C.y + (y - SHELL_C.y) * 1.004) for x, y in ring], 0.08, 1.15, 1.2,
            axis="z", bevel=0)
    for x0, y0 in ring:  # насечки между сегментами обода
        a.box("rim", x0 * 1.004 - 0.03, x0 * 1.004 + 0.03, y0 - 0.03, y0 + 0.03, 0.64, 1.14, bevel=0)
    C.blob(a, "light", (0.0, SHELL_C.y, 0.78), rx - 0.3, ry - 0.3, 0.2, n=2, z1=0.86)  # пластрон
    C.blob(a, "main", (0.0, -1.62, 1.02), 0.48, 0.5, 0.34, n=3)  # шея из-под панциря


# ── Голова: круглый купол ступенями, бежевая нижняя челюсть, пятна ─────────────────────────────────────────────


def head(a, p):
    """Короткая черепашья голова (v4): крупный блок черепа, короткая морда, кремовая полоса-клюв поперёк рта."""
    KB.chunk(a, "main", (0.0, -2.1, 1.56), 0.42, 0.52, 0.46, step=0.14)  # череп (v5: уже — черепаха, не коробка)
    KB.chunk(a, "main", (0.0, -1.7, 1.36), 0.36, 0.4, 0.36, step=0.14)  # затылок к шее
    KB.chunk(a, "main", (0.0, -2.66, 1.36), 0.34, 0.22, 0.24, step=0.14)  # морда вперёд, уже черепа
    a.box("beak", -0.36, 0.36, -2.9, -2.3, 1.12, 1.3, bevel=0.02)  # кремовая полоса-клюв поперёк рта
    a.box("beakD", -0.1, 0.1, -2.92, -2.86, 1.1, 1.22, bevel=0)  # крючок клюва посередине
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.06, 0.12), -2.9, -2.87, 1.46, 1.52, bevel=0)  # ноздри
    for x, y, z, w in ((0.0, -2.2, 2.05, 0.13), (0.32, -1.95, 1.98, 0.09), (-0.32, -1.98, 1.98, 0.08)):  # пятна
        a.box("spot", x - w, x + w, y - w, y + w, z - 0.03, z + 0.03, bevel=0)


def jaw(a, p):
    a.box("beak", -0.34, 0.34, -2.86, -2.24, 0.98, 1.14, bevel=0.02)  # нижняя часть клюва — кремовая
    a.box("dark", -0.3, 0.3, -2.82, -2.3, 1.13, 1.16, bevel=0)  # пасть


def _tail(a):
    a.prism("main", [(-0.34, 0.0), (0.34, 0.0), (0.0, 1.1)], -0.26, 0.24, axis="z")  # v5: длиннее, как у референса
    a.box("spot", -0.08, 0.08, 0.12, 0.3, 0.18, 0.21, bevel=0)
    KB.crystal(a, "amethyst", "amethystL", 0.18, 0.36, m=BK.at(0.0, 0.56, 0.22, pitch=-30.0))


def extra(add, g, mb, mh, p):
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p))
    add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), _tail)


# ── Ноги-столбики: толстые, фиолетовые камни; ступня с тремя золотыми когтями ───────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.52, 0.5, tiers=1, sx=1.0, cut=0.3)


def lower(a, length, front):
    L.limb(a, "main", length, 0.5, 0.48, tiers=1, cap=0.7, tail=0.0, sx=1.0, cut=0.3)
    for s in (1, -1):  # фиолетовые камни по бокам и спереди
        m = BK.at(s * 0.5, 0.0, -length * 0.5, yaw=s * 90.0)  # крупные фиолетовые камни
        a.box("stone", -0.24, 0.24, -0.05, 0.03, -0.24, 0.24, bevel=0.01, matrix=m)
        a.box("stoneL", -0.12, -0.02, -0.06, -0.045, 0.02, 0.12, bevel=0, matrix=m)
    a.box("stone", -0.2, 0.2, -0.56, -0.46, -length * 0.45 - 0.16, -length * 0.45 + 0.16, bevel=0.01)
    a.box("stoneL", -0.12, 0.0, -0.57, -0.555, -length * 0.45, -length * 0.45 + 0.1, bevel=0)


def foot(a, front, name):
    C.disc(a, "main", 0.0, -0.05, 0.62, -0.3, 0.06, n=8)
    C.disc(a, "mainD", 0.0, -0.05, 0.59, -0.31, -0.26, n=8, bevel=0)
    for i in range(3):  # три золотых когтя (v4)
        yaw = (i - 1) * 30.0
        a.prism("claw", [(-0.3, -0.52), (-0.06, -0.54), (-0.14, -0.74), (-0.3, -0.78)], -0.13, 0.13, axis="x",
                bevel=0, matrix=Matrix.Rotation(math.radians(yaw), 4, "Z"))


FACE_AT = KB.face_at(sys.modules[__name__], (0.0, -2.9, 1.6))


def build(pose="idle"):
    """Строит кристальную черепаху в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept."""
    return KB.build(sys.modules[__name__], pose)


PROD_SPEC = KB.prod_spec({
    "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
    "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
})
