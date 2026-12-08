"""Концепт Э3, зона 2 «Барахолка», пачка 5 (D96): «Кристальный динозавр» (CrystalDino, Legendary) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «динозавр из ярких кристаллов на подставке»; без скелета и костей — правило модерации проекта):
хрустальная фигурка динозавра с Барахолки ожила — гранёный голубой ящер на двух мощных ногах, крохотные лапки,
длинный хвост, вдоль спины — серебристые кристаллы. Признак Legendary (D91, D95) — золото и хром: золотая оправа-
ошейник и хромовые кристаллы-гребень.
Гэг «р-р-рык!» (смешно, не страшно): голова запрокинута, пасть нараспашку (зубов нет), лапки вскинуты, хвост
взлетает — вокруг разлетаются осколки-искорки (объект Fx, эффект игры, в модель не идёт).
Части: Body, Head, Jaw, Lids, ArmL, ArmR, Tail + ноги 2 × 3 = 13.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "CrystalDino"
NAME_RU = "Кристальный динозавр"
RARITY = "Legendary"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): хрустальная фигурка динозавра с Барахолки ожила. Не скелет и без костей — гранёный "
    "кристалл; смешной, не страшный.",
    "Силуэт: голубой гранёный ящер на двух мощных ногах, крупная голова, крохотные лапки, длинный хвост; вдоль спины — "
    "серебристые кристаллы-гребень, на шее — золотая оправа.",
    "Морда и эмоция: гордый малыш — большие глаза, веки — часть Lids; широкая пасть (Jaw) с языком, зубов нет; "
    "щёки румяные.",
    "Ноги: двуногое по шаблону D78 — Thigh + Shin + Foot, колено вперёд: толстые гранёные ноги, ступни — широкие "
    "кристаллы с тремя пальцами.",
    "Бег: топает, хвост качается для равновесия, лапки болтаются. run_a — контакт, run_b — перенос.",
    "Гэг «р-р-рык!» (поза gag; движутся Head, Jaw, Lids, ArmL, ArmR, Tail): голова запрокинута, пасть нараспашку, "
    "лапки вскинуты, хвост взлетает — осколки-искорки (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между глазами. POV_PITCH 10°, POV_LENS 14 мм.",
    "Цвет: голубой кристалл с кольцами D39 и светлыми гранями-бликами, пузо светлее. Признак Legendary — золото "
    "(оправа-ошейник) и хром (кристаллы-гребень). Свечения нет.",
    "Модерация и оригинальность: без скелета, костей и черепа (правило проекта); надписей нет; динозавр — общий образ. "
    "Свой: хрустальная фигурка с гребнем-кристаллами.",
    "Части и родители: Body ← Root; Head ← Body; Jaw, Lids ← Head; ArmL, ArmR, Tail ← Body; ThighL/R ← Body, ShinL/R ← "
    "Thigh, FootL/R ← Shin. Всего 13 (в пределе 10–25).",
]
PALETTE = {
    "crystal": "4FD8F0",  # кристалл (цвет прежней находки, кольца D39)
    "crystalL": "B4F2FF",  # грани-блики, пузо
    "crystalD": "2BA2C4",
    "chrome": "AEB9C9",  # гребень — хром Legendary
    "chromeD": "667286",
    "chromeL": "F7FAFD",
    "gold": "F2C230",  # оправа — золото Legendary
    "goldD": "C8921E",
    "goldL": "FFF1A6",
    "inside": "3A1C22",
    "tongue": "F07A9A",
    "cheek": "F49AB5",
    "white": "FFFFFF",
    "dark": "1B1426",
    "glint": "FFFFFF",
    "fx": "B4F2FF",  # осколки (эффект)
    "fx2": "4FD8F0",
    "fx3": "FFD12E",
}
RINGS = {"crystal"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.05
BODY_C = Vector((0.0, 0.12, 1.42))
BR = (0.42, 0.6, 0.44)
HEAD_P = Vector((0.0, -0.36, 1.72))  # шея
HC = Vector((0.0, -0.64, 2.12))  # центр головы
HR = (0.36, 0.48, 0.32)
EYE_DX, EYE_Z, EYE_R = 0.18, HC.z + 0.3, 0.13
JAW_HINGE = Vector((0.0, -0.5, HC.z - 0.12))
ARM_P = {1: Vector((0.3, -0.3, 1.5)), -1: Vector((-0.3, -0.3, 1.5))}
TAIL_P = Vector((0.0, BODY_C.y + BR[1] - 0.12, 1.36))
EYE_CAM = (0.0, -1.06, EYE_Z + 0.02)  # в осях головы
POV_PITCH = 10.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.24, 0.16, 1.08), thigh=0.5, shin=0.46,
                 sole=[(-0.22, -0.14), (0.22, -0.14)], toe=(-0.22, -0.1), toe_yaw=10.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, поворот°), jaw°, lids — доля закрытия, arms° — лапки вверх,
# tail — (подъём°, вбок°), look — взгляд, fx — осколки, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "jaw": 8.0, "lids": 0.15, "arms": 0.0,
             "tail": (0.0, 0.0), "look": (0.0, 0.1), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 8.0, "roll": 5.0, "head": (4.0, 4.0), "jaw": 12.0, "lids": 0.15, "arms": 14.0,
              "tail": (6.0, 12.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.4, LEGS.ank + 0.03, 16.0), "L": (0.38, 0.28, -36.0)}},
    "run_b": {"lift": 0.1, "pitch": 5.0, "roll": -5.0, "head": (-2.0, -4.0), "jaw": 14.0, "lids": 0.15,
              "arms": -10.0, "tail": (12.0, -12.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.24, 0.46, 12.0)}},
    # гэг: голова запрокинута, пасть нараспашку, лапки вскинуты, хвост взлетает — осколки
    "gag": {"lift": 0.06, "pitch": -5.0, "roll": 0.0, "head": (-16.0, 0.0), "jaw": 36.0, "lids": 0.4, "arms": 50.0,
            "tail": (30.0, 0.0), "look": (0.0, 0.3), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Туловище ──────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    c = BODY_C
    C.blob(a, "crystal", tuple(c), BR[0], BR[1], BR[2], n=4)
    C.blob(a, "crystalL", (0.0, c.y - 0.22, c.z - 0.14), 0.3, 0.36, 0.3, n=4)  # светлое пузо
    # шея к голове
    C.blob(a, "crystal", (0.0, -0.36, 1.78), 0.26, 0.26, 0.3, n=4)
    # золотая оправа-ошейник
    nc = Vector((0.0, -0.36, 1.8))
    for key, r, h in (("goldD", 0.3, 0.05), ("gold", 0.28, 0.08)):
        a.prism(key, C.ngon(0.0, 0.0, r, 10), -h, h, bevel=0,
                matrix=Matrix.Translation(nc) @ C.tilt((0.0, 0.0, 0.0), "X", -28))
    a.box("goldL", -0.12, 0.12, nc.y - 0.3, nc.y - 0.27, nc.z - 0.05, nc.z - 0.01, bevel=0)
    # хромовые кристаллы-гребень вдоль спины (от шеи к хвосту)
    # круг 2: гребень был мелким — крупнее и чаще, кристаллы шестигранные
    for i, (y, z, h) in enumerate(((-0.3, 1.96, 0.34), (-0.06, 1.9, 0.46), (0.18, 1.84, 0.5), (0.42, 1.74, 0.42),
                                   (0.64, 1.6, 0.3))):
        a.prism("chrome", [(-0.15, 0.0), (0.15, 0.0), (0.1, h * 0.7), (0.0, h), (-0.1, h * 0.7)], -0.08, 0.08,
                axis="x",
                matrix=Matrix.Translation((0.0, y, z)) @ C.tilt((0.0, 0.0, 0.0), "X", -10))
        a.prism("chromeL", [(-0.03, 0.04), (0.02, 0.04), (-0.005, h - 0.08)], 0.075, 0.095, axis="x", bevel=0,
                matrix=Matrix.Translation((0.0, y, z)) @ C.tilt((0.0, 0.0, 0.0), "X", -10))
    # грани-блики на боках
    for s in (1, -1):  # грани-блики ромбами на боках
        for y, z in ((c.y - 0.12, c.z + 0.12), (c.y + 0.2, c.z + 0.02)):
            a.box("crystalL", s * 0.4 - 0.02, s * 0.4 + 0.02, y - 0.08, y + 0.08, z - 0.08, z + 0.08, bevel=0,
                  matrix=C.tilt((s * 0.4, y, z), "X", 45))


# ── Голова ────────────────────────────────────────────────────────────────────────────────────────────────────


EYE_Y = HC.y - 0.2  # круг 2: глаза тонули в гранёной голове — вынесены на бугорки сверху
EYE_B = 0.17  # радиус бугорка


def _yf(x, z):
    return EYE_Y - EYE_B - 0.01


def _head(a, p):
    c = HC
    C.blob(a, "crystal", tuple(c), HR[0], HR[1], HR[2], n=4)
    C.blob(a, "crystalL", (0.0, c.y - 0.18, c.z + 0.2), 0.2, 0.24, 0.08, n=4)  # грань-блик на лбу
    for s in (1, -1):
        x = s * EYE_DX
        C.blob(a, "crystal", (x, EYE_Y, EYE_Z - 0.02), EYE_B, EYE_B, EYE_B, n=4)
        C.round_eye(a, (x, _yf(x, EYE_Z) - 0.02, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        yc = c.y - HR[1] - 0.01
        a.box("cheek", x + s * 0.06 - 0.05, x + s * 0.06 + 0.05, yc - 0.0, yc + 0.03, c.z + 0.02, c.z + 0.06,
              bevel=0)
    # пасть: тёмная щель вдоль морды над нижней челюстью
    a.box("inside", -0.2, 0.2, c.y - HR[1] + 0.06, JAW_HINGE.y + 0.02, JAW_HINGE.z - 0.04, JAW_HINGE.z + 0.05,
          bevel=0)


def _jaw(a):
    """Нижняя челюсть в осях шарнира: гранёная пластина, язык; зубов нет."""
    a.box("inside", -0.19, 0.19, -0.5, 0.0, -0.06, 0.02, bevel=0)
    a.box("crystalD", -0.24, 0.24, -0.58, 0.02, -0.16, -0.05)
    a.box("tongue", -0.12, 0.12, -0.42, -0.08, -0.06, -0.035, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): голубые полоски сверху глаз; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        yf = _yf(x, EYE_Z) - 0.03
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("crystal", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.08, yf - 0.02, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.09, yf - 0.07, top - h - 0.02, top - h, bevel=0)


def _arm(a, s):
    """Крохотная лапка в осях плеча: два звена вперёд-вниз и три пальчика."""
    C.ball(a, "crystal", (0.0, 0.0, 0.0), 0.08, n=2)
    C.bar(a, "crystal", (0.0, 0.0, 0.0), (s * 0.04, -0.16, -0.1), 0.1, 0.1, bevel=0)
    C.bar(a, "crystalD", (s * 0.04, -0.16, -0.1), (s * 0.04, -0.26, -0.04), 0.08, 0.08, bevel=0)
    for dx in (-0.03, 0.03):
        a.box("crystalL", s * 0.04 + dx - 0.015, s * 0.04 + dx + 0.015, -0.33, -0.26, -0.05, -0.02, bevel=0)


def _tail(a):
    """Хвост в осях основания: гранёные сегменты назад и вниз, сужаются."""
    pts = [(0.0, -0.08, 0.0), (0.0, 0.3, -0.12), (0.0, 0.64, -0.26), (0.06, 0.96, -0.36), (0.12, 1.24, -0.4)]
    ws = (0.36, 0.28, 0.2, 0.13)
    for i in range(len(pts) - 1):
        C.bar(a, "crystal", pts[i], pts[i + 1], ws[i], ws[i] * 0.9)
    for i, (y, z) in enumerate(((0.3, -0.02), (0.64, -0.17))):
        a.prism("chrome", [(-0.08, 0.0), (0.08, 0.0), (0.0, 0.18 - 0.04 * i)], -0.04, 0.04, axis="x",
                matrix=Matrix.Translation((0.0, y, z)) @ C.tilt((0.0, 0.0, 0.0), "X", -20))


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    C.blob(a, "crystal", (0.0, -0.02, -length * 0.4), 0.2, 0.24, length * 0.55, n=4)


def _shin(a, length, s):
    a.prism("crystalD", S.octagon(-0.12, 0.12, -0.12, 0.12, 0.035), -length - 0.02, 0.04, bevel=0)


def _foot(a, s):
    """Широкая кристальная ступня с тремя пальцами; низ — на z = −0.14."""
    C.ball(a, "crystalD", (0.0, 0.0, 0.0), 0.13, n=3)  # лодыжка: сустав не раскрывается
    a.prism("crystal", S.octagon(-0.16, 0.16, -0.18, 0.12, 0.05), -0.14, 0.0)
    for dx in (-0.11, 0.0, 0.11):
        a.prism("crystalL", [(dx - 0.05, -0.18), (dx + 0.05, -0.18), (dx, -0.3)], -0.14, -0.06, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Осколки-искорки вокруг головы (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(12):
        ang = math.radians(i * 30 + 8)
        r = 0.8 + 0.14 * (i % 3)
        x, z = math.cos(ang) * r, HC.z + 0.3 + math.sin(ang) * r * 0.7
        w = 0.07 if i % 2 else 0.05
        a.box(keys[i % 3], x - w, x + w, -1.3, -1.24, z - w, z + w, bevel=0, matrix=C.tilt((x, -1.27, z), "Y", 45))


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
    for s, name in ((1, "ArmL"), (-1, "ArmR")):
        add(name, g @ mb @ Matrix.Translation(ARM_P[s]) @ KIT.rx(-p["arms"]), _arm, s)
    up, side = p["tail"]
    add("Tail", g @ mb @ Matrix.Translation(TAIL_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(up),
        _tail)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Лапки — качаются (sway) вокруг оси x.
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "ArmL": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "ArmR": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),
    },
}
