"""Концепт Э3, зона 2 «Барахолка», пачка 3 (D94, D96): «Королевская утка» (RoyalDuck, Rare) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (docs/MONSTER_PLAN.md §4: «утка целиком на 2 лапах, корона и мантия»): резиновая уточка для ванны с Барахолки
ожила и возомнила себя королевой — лимонное пухлое тело-лодочка с хвостиком вверх, круглая голова с оранжевым
клювом, на голове — корона (жёлтый пластик с красным бархатом и камешками), на спине — красная мантия с белым
горностаевым воротником. Ходит на оранжевых лапах-ластах.
Гэг «ваше величество!»: голова гордо задрана, клюв распахнут «кря!», корона подпрыгивает, крылья в стороны, мантия
развевается — вокруг сыплются жёлтые и красные блёстки (объект Fx, эффект игры, в модель не идёт).
Части: Body, Head, Jaw, Lids, Crown, Cape, WingL, WingR + ноги 2 × 3 = 14.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "RoyalDuck"
NAME_RU = "Королевская утка"
RARITY = "Rare"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): резиновая уточка для ванны с Барахолки ожила и стала «королевой» — уточка и есть "
    "тело, корона и мантия — её наряд из той же игрушки. Не человек: рук и одежды людей нет.",
    "Силуэт: пухлая лимонная уточка-лодочка с хвостиком вверх, круглая голова, оранжевый клюв, на голове — "
    "корона, на спине — красная мантия с белым воротником; оранжевые лапы-ласты.",
    "Морда и эмоция: важная, но смешная — полуприкрытые веки (Lids), нос кверху, клюв из двух половин (Jaw — "
    "нижняя), щёчки.",
    "Ноги: двуногое по шаблону D78 — Thigh + Shin + Foot (ласта); колено вперёд; ноги ≈ 0.35 роста.",
    "Бег: переваливается, мантия хлопает, корона подпрыгивает, крылышки взмахивают. run_a — контакт, run_b — "
    "перенос.",
    "Гэг «ваше величество!» (поза gag; движутся Head, Jaw, Crown, Cape, WingL, WingR): голова задрана, «кря!», "
    "корона подпрыгнула, крылья в стороны, мантия развевается — блёстки (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam над клювом между глазами. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: лимонная резина с кольцами D39 (цвет прежней находки), корона — «золото» Rare (жёлтый пластик, темнее "
    "тела) с красным бархатом и голубыми камешками, мантия — красный бархат, воротник белый с чёрными "
    "хвостиками горностая (пластик). Свечения и металла нет.",
    "Модерация и оригинальность: людей, гербов, надписей и логотипов нет. Не похожа на известных уток-героев: "
    "игрушка для ванны без одежды людей, без шляпы-цилиндра и очков.",
    "Части и родители: Body ← Root; Head ← Body; Jaw, Lids, Crown ← Head; Cape, WingL, WingR ← Body; ThighL/R ← "
    "Body, ShinL/R ← Thigh, FootL/R ← Shin. Всего 14 (в пределе 10–25).",
]
PALETTE = {
    "duck": "FFD12E",  # резина (кольца D39) — цвет прежней находки
    "duckD": "E8B21C",  # низ лодочки, крылья
    "beak": "FF8A1F",  # клюв
    "beakD": "E06A10",  # нижняя половина клюва
    "mouth": "5A2018",  # глубина клюва
    "crown": "F2A81C",  # корона — «золото» Rare (жёлтый пластик, темнее тела)
    "crownD": "C8821A",  # ободок короны
    "velvet": "C8283C",  # бархат мантии и короны
    "velvetD": "8E1A2C",  # изнанка мантии
    "ermine": "FAF7F0",  # горностай
    "gem": "4FB8FF",  # камешки
    "gem2": "E53935",  # камешки
    "leg": "FF8A1F",  # лапы
    "legD": "E06A10",  # перепонки
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки, кончики горностая
    "glint": "FFFFFF",  # блики
    "fx": "F2C230",  # блёстки (эффект)
    "fx2": "E53935",  # блёстки (эффект)
}
RINGS = {"duck"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
BODY_C = Vector((0.0, 0.12, 1.5))
HEAD_P = Vector((0.0, -0.42, 1.92))  # шея; круг 1: голова ниже и впереди — уточка, а не цыплёнок
HEAD_C = Vector((0.0, -0.54, 2.26))
HR = 0.46  # радиус головы
JAW_HINGE = Vector((0.0, HEAD_C.y - HR + 0.06, HEAD_C.z - 0.1))
EYE_DX, EYE_Z, EYE_R = 0.2, HEAD_C.z + 0.12, 0.12
CROWN_P = Vector((0.0, HEAD_C.y + 0.04, HEAD_C.z + HR - 0.08))
CAPE_P = Vector((0.0, -0.1, 1.96))  # застёжка мантии на загривке
WING_P = {1: Vector((0.64, -0.02, 1.62)), -1: Vector((-0.64, -0.02, 1.62))}
EYE_CAM = (0.0, HEAD_C.y - HR - 0.08, EYE_Z + 0.04)  # в осях головы
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.28, 0.12, 1.08), thigh=0.5, shin=0.48,
                 sole=[(-0.36, -0.14), (0.12, -0.14)], toe=(-0.4, -0.1), toe_yaw=14.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, поворот°), jaw°, lids — доля закрытия, crown — (подскок,
# наклон°), cape — (отмах назад°, вбок°), wings° — в стороны, look — взгляд, fx — блёстки, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (-6.0, 0.0), "jaw": 4.0, "lids": 0.42,
             "crown": (0.0, 6.0), "cape": (0.0, 0.0), "wings": 0.0, "look": (0.0, 0.1), "fx": False,
             "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 7.0, "roll": 6.0, "head": (2.0, 0.0), "jaw": 6.0, "lids": 0.3,
              "crown": (0.02, -6.0), "cape": (26.0, 0.0), "wings": 18.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.44, LEGS.ank + 0.03, 16.0), "L": (0.42, 0.3, -38.0)}},
    "run_b": {"lift": 0.1, "pitch": 4.0, "roll": -6.0, "head": (0.0, 0.0), "jaw": 10.0, "lids": 0.3,
              "crown": (0.06, 4.0), "cape": (14.0, -10.0), "wings": 30.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.26, 0.5, 12.0)}},
    # гэг: голова задрана, «кря!», корона подпрыгнула, крылья в стороны, мантия развевается — блёстки
    "gag": {"lift": 0.04, "pitch": -4.0, "roll": 0.0, "head": (-10.0, 0.0), "jaw": 32.0, "lids": 0.5,
            "crown": (0.2, -8.0), "cape": (10.0, 8.0), "wings": 70.0, "look": (0.0, 0.0), "fx": True,
            "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Тело-лодочка ──────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    c = BODY_C
    C.blob(a, "duck", tuple(c), 0.68, 0.94, 0.5, n=6)
    C.blob(a, "duckD", (c.x, c.y + 0.02, c.z - 0.1), 0.62, 0.88, 0.42, n=3, z1=c.z - 0.28)  # низ лодочки
    # хвостик вверх (круг 1: оси x — точки (z, y); хвост висел отдельно в воздухе)
    a.prism("duck", [(1.56, 0.86), (1.86, 1.12), (2.08, 1.12), (1.84, 0.84)], -0.2, 0.2, axis="x")


# ── Голова, клюв, веки, корона ────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    c = HEAD_C
    C.blob(a, "duck", tuple(c), HR, HR * 0.95, HR, n=6)
    # верхняя половина клюва — широкая уточья лопатка
    y0 = c.y - HR + 0.08
    a.prism("beak", S.octagon(-0.24, 0.24, y0 - 0.34, y0 + 0.06, 0.1), JAW_HINGE.z, JAW_HINGE.z + 0.13)
    a.box("mouth", -0.2, 0.2, y0 - 0.26, y0 + 0.02, JAW_HINGE.z - 0.03, JAW_HINGE.z + 0.005, bevel=0)
    for s in (1, -1):
        a.box("beakD", s * 0.08 - 0.025, s * 0.08 + 0.025, y0 - 0.3, y0 - 0.22, JAW_HINGE.z + 0.12,
              JAW_HINGE.z + 0.145, bevel=0)  # ноздри
        x = s * EYE_DX
        C.round_eye(a, (x, c.y - HR * 0.82, EYE_Z), EYE_R, look=p["look"], pupil=0.6, depth=0.05)
        a.box("cheek", x + s * 0.12 - 0.07, x + s * 0.12 + 0.07, c.y - HR * 0.72 - 0.05, c.y - HR * 0.72,
              EYE_Z - 0.16, EYE_Z - 0.1, bevel=0)


def _jaw(a):
    """Нижняя половина клюва (шарнир у корня)."""
    y0 = HEAD_C.y - HR + 0.08 - JAW_HINGE.y
    a.prism("beakD", S.octagon(-0.21, 0.21, y0 - 0.3, y0 + 0.06, 0.09), -0.1, 0.0)


def _lids(a, k):
    """Веки (часть Lids): лимонные полоски сверху глаз — «важный» прищур; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        yf = HEAD_C.y - HR * 0.82
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("duck", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.1, yf - 0.04, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.11, yf - 0.08, top - h - 0.02, top - h, bevel=0)


def _crown(a):
    """Корона в осях основания: обод, пять зубцов с шариками, бархатная шапочка, камешки."""
    C.disc(a, "crownD", 0.0, 0.0, 0.3, 0.0, 0.08, n=10, bevel=0)
    C.disc(a, "crown", 0.0, 0.0, 0.28, 0.06, 0.18, n=10, bevel=0)
    C.disc(a, "velvet", 0.0, 0.0, 0.22, 0.12, 0.3, n=8, bevel=0)
    for i in range(5):
        ang = math.radians(-90 + i * 72)
        x, y = math.cos(ang) * 0.25, math.sin(ang) * 0.25
        a.prism("crown", S.octagon(x - 0.06, x + 0.06, y - 0.05, y + 0.05, 0.015), 0.16, 0.32, bevel=0)
        C.ball(a, "crown", (x, y, 0.35), 0.05, n=2)
    C.gem(a, "gem2", (0.0, -0.29, 0.12), 0.08)
    for s in (1, -1):
        C.gem(a, "gem", (s * 0.21, -0.2, 0.12), 0.06)


# ── Мантия и крылья ───────────────────────────────────────────────────────────────────────────────────────────


def _cape(a):
    """Мантия в осях застёжки: бархатная накидка по спине и бокам (круг 1: дощечка на спине читалась книжкой) —
    ярусы чуть больше тела, только задняя половина, низ — кромка; спереди на загривке — горностаевый воротник."""
    c = BODY_C - CAPE_P
    rx, ry, rz = 0.76, 1.0, 0.58
    z0, z1 = c.z - 0.2, c.z + rz
    n = 4
    for k in range(n):
        a0 = z0 + (z1 - z0) * k / n
        a1 = z0 + (z1 - z0) * (k + 1) / n
        zm = (a0 + a1) / 2 - c.z
        f = max(math.sqrt(max(1 - (zm / rz) ** 2, 0.0)), 0.35)
        wx, wy = rx * f, ry * f
        a.prism("velvet", S.octagon(-wx, wx, max(-0.12, c.y - wy), c.y + wy * 0.86, min(wx, wy) * 0.36),
                a0 - (0.006 if k else 0), a1 + 0.006)
    a.box("velvetD", -0.72, 0.72, c.y - 0.1, c.y + 0.76, z0 - 0.04, z0 + 0.01, bevel=0)  # кромка
    # воротник-горностай поперёк загривка
    a.prism("ermine", S.octagon(-0.56, 0.56, -0.18, 0.14, 0.08), -0.04, 0.14)
    for x in (-0.36, 0.0, 0.36):
        a.box("dark", x - 0.025, x + 0.025, -0.2, -0.17, 0.02, 0.1, bevel=0)
    for x in (-0.5, -0.2, 0.2, 0.5):  # хвостики горностая по накидке
        a.box("ermine", x - 0.05, x + 0.05, c.y + 0.2, c.y + 0.3, z1 - 0.02, z1 + 0.03, bevel=0)
        a.box("dark", x - 0.02, x + 0.02, c.y + 0.24, c.y + 0.27, z1 + 0.02, z1 + 0.05, bevel=0)


def _wing(a, s):
    """Крылышко в осях плеча: стоячая пластина по боку тела (круг 2: горизонтальные лопатки торчали руками),
    перья-ступени к хвосту; в гэге поднимается вбок."""
    x0, x1 = sorted((0.0, s * 0.1))
    a.prism("duckD", [(0.1, -0.16), (0.14, 0.2), (-0.12, 0.5), (-0.26, 0.3), (-0.22, -0.1)], x0, x1, axis="x")
    x0, x1 = sorted((s * 0.06, s * 0.13))
    a.prism("duck", [(0.02, -0.08), (0.06, 0.16), (-0.1, 0.36), (-0.18, 0.2), (-0.14, -0.04)], x0, x1, axis="x",
            bevel=0)


# ── Лапы ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    C.blob(a, "duckD", (0.0, 0.0, -0.1), 0.13, 0.13, 0.16, n=3)
    a.prism("leg", S.octagon(-0.065, 0.065, -0.065, 0.065, 0.02), -length + 0.04, -0.16, bevel=0)


def _shin(a, length, s):
    a.prism("legD", S.octagon(-0.08, 0.08, -0.08, 0.08, 0.025), -0.06, 0.06, bevel=0)
    a.prism("leg", S.octagon(-0.06, 0.06, -0.06, 0.06, 0.018), -length + 0.04, -0.05, bevel=0)


def _foot(a, s):
    """Ласта: широкий веер вперёд и три пальца-перепонки; низ — на z = −0.14."""
    C.ball(a, "legD", (0.0, 0.0, 0.0), 0.08, n=3)
    a.prism("leg", [(-0.08, 0.08), (0.08, 0.08), (0.24, -0.36), (-0.24, -0.36)], -0.14, -0.07)
    for x in (-0.16, 0.0, 0.16):
        a.box("legD", x - 0.03, x + 0.03, -0.38, -0.1, -0.075, -0.05, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Жёлтые и красные блёстки вокруг головы (не часть модели)."""
    for i in range(10):
        ang = math.radians(i * 36 + 10)
        r = 0.9 + 0.12 * (i % 3)
        x, z = math.cos(ang) * r, 2.6 + math.sin(ang) * r * 0.8
        w = 0.06 if i % 2 else 0.045
        a.box("fx" if i % 2 else "fx2", x - w, x + w, -0.7, -0.64, z - w, z + w, bevel=0,
              matrix=C.tilt((x, -0.67, z), "Y", 45))


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def build(pose="idle"):
    """Строит существо в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept текущей сцены."""
    return KIT.run(_build, pose)


def _build(pose):
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    col = KIT.collection()
    mb = (Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "Y", p["roll"])
          @ C.tilt(BODY_C, "X", p["pitch"]))
    chains = LEGS.chains(mb, p["legs"])
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -LEGS.ground(chains)))
    arts = []

    def add(name, transform, fn, *args):
        a = part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    nod, yaw = p["head"]
    mh = mb @ C.tilt(HEAD_P, "Z", yaw) @ C.tilt(HEAD_P, "X", nod)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mh, _lids, p["lids"])
    hop, tilt = p["crown"]
    add("Crown", g @ mh @ Matrix.Translation(CROWN_P + Vector((0.0, 0.0, hop))) @ Matrix.Rotation(
        math.radians(tilt), 4, "Y"), _crown)
    back, side = p["cape"]
    add("Cape", g @ mb @ Matrix.Translation(CAPE_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(back),
        _cape)
    for nm, s in (("WingL", 1), ("WingR", -1)):
        add(nm, g @ mb @ Matrix.Translation(WING_P[s]) @ Matrix.Rotation(math.radians(-s * p["wings"]), 4, "Y"),
            _wing, s)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # нижняя половина клюва
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Crown": ("Head", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Cape": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),  # мантия хлопает, как хвост
        "WingL": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "WingR": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
}
