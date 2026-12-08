"""Концепт Э3, зона 2 «Барахолка», пачка 4 (D94, D96): «Золотой геймпад» (GoldenGamepad, Rare) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «огромный игровой контроллер… кнопки, стики; без логотипов»): золотой геймпад с Барахолки ожил —
стоит «на ручках»: из двух рукоятей растут ноги, лицевая панель — морда. Стики — глаза (зрачки на шляпках),
крестовина и четыре круглые кнопки — щёки, рот — щель внизу посередине, курки сверху — уши, провод — хвост.
Кнопки без букв и знаков, цвета свои (розовый, голубой, салатовый, оранжевый), формы без марки. «Золото» Rare —
жёлтый пластик (D95 п. 5), металла нет.
Гэг «комбо!»: кнопки подпрыгивают, курки-уши взлетают, глаза закатываются, рот нараспашку — разлетаются цветные
искорки (объект Fx, эффект игры, в модель не идёт).
Части: Body (корпус и рукояти), Jaw, Lids, Buttons, BumperL/R, Tail + ноги 2 × 3 = 13.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "GoldenGamepad"
NAME_RU = "Золотой геймпад"
RARITY = "Rare"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): золотой геймпад с Барахолки сам стал существом — стоит на рукоятях, из них растут "
    "ноги; лицевая панель — морда. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: широкий жёлтый геймпад стоймя, две рукояти вниз — бёдра, сверху курки-уши, сзади провод-хвост.",
    "Морда и эмоция: азартная — стики-глаза (зрачки на шляпках), веки — часть Lids; крестовина и четыре круглые "
    "кнопки (Buttons) — щёки; рот — щель внизу посередине (Jaw), зубов нет. Кнопки без букв и знаков, свои цвета.",
    "Ноги: двуногое по шаблону D78 — Thigh + Shin + Foot, колено вперёд: тёмно-серые ноги-провода с жёлтым "
    "наколенником, ступни — серые кроссовки с жёлтым носком.",
    "Бег: широко семенит, курки-уши хлопают, провод-хвост волочится. run_a — контакт, run_b — перенос.",
    "Гэг «комбо!» (поза gag; движутся Jaw, Lids, Buttons, BumperL/R, Tail): кнопки подпрыгивают, курки взлетают, глаза "
    "вверх, рот нараспашку — цветные искорки (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam на панели между стиками. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: «золото» Rare — жёлтый пластик с кольцами D39 (цвет прежней находки), панель-окантовка темнее, стики — "
    "тёмная резина, кнопки — розовая, голубая, салатовая и оранжевая. Свечения нет.",
    "Модерация и оригинальность: логотипов, букв и знаков на кнопках, марок и узнаваемых раскладок нет — общий образ "
    "контроллера; свой: стоит на рукоятях-бёдрах, стики-глаза.",
    "Части и родители: Body ← Root; Jaw ← Body; Lids ← Body; Buttons ← Body; BumperL/R ← Body; Tail ← Body; "
    "ThighL/R ← Body, ShinL/R ← Thigh, FootL/R ← Shin. Всего 13 (в пределе 10–25).",
]
PALETTE = {
    "gold": "F2C230",  # корпус — «золото» Rare (жёлтый пластик), цвет прежней находки
    "goldD": "C8921E",  # окантовка панели, крестовина, курки
    "goldL": "FFE07A",  # блики корпуса
    "stick": "2B2633",  # резина стиков
    "stickD": "1B1426",  # гнёзда стиков
    "btnP": "FF5FA8",  # кнопки — свои цвета
    "btnC": "4FD8F0",
    "btnG": "8BE04A",
    "btnO": "FF9A2E",
    "leg": "4A4458",  # ноги-провода
    "legD": "2B2633",
    "shoe": "9AA2B0",  # кроссовки
    "inside": "3A1C22",  # рот
    "tongue": "F07A9A",  # язык
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FF5FA8",  # искорки (эффект)
    "fx2": "4FD8F0",
    "fx3": "8BE04A",
}
RINGS = {"gold"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
YF, YB = -0.34, 0.3  # лицевая панель и спинка (круг 1: толще — сбоку была пластинка)
ZB, ZT = 1.56, 2.38  # низ и верх средней части
BODY_C = Vector((0.0, 0.0, 1.9))
EYE_DX, EYE_Z, EYE_R = 0.36, 2.02, 0.15
JAW_HINGE = Vector((0.0, YF + 0.06, ZB + 0.14))
BTN_P = Vector((0.7, YF, 1.6))
BUMP_P = {1: Vector((0.42, 0.0, ZT - 0.02)), -1: Vector((-0.42, 0.0, ZT - 0.02))}
TAIL_P = Vector((0.0, YB - 0.04, ZT - 0.1))
EYE_CAM = (0.0, YF - 0.14, EYE_Z + 0.02)  # в осях корпуса
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.64, 0.0, 1.1), thigh=0.54, shin=0.5,
                 sole=[(-0.28, -0.14), (0.16, -0.14)], toe=(-0.3, -0.1), toe_yaw=10.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, jaw°, lids — доля закрытия, bumpers° — курки вверх, buttons — (подскок, наклон°),
# tail — (подъём°, вбок°), look — взгляд, fx — искорки, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "jaw": 6.0, "lids": 0.15, "bumpers": 0.0, "buttons": (0.0, 0.0),
             "tail": (0.0, 0.0), "look": (0.0, 0.0), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 6.0, "roll": 5.0, "jaw": 10.0, "lids": 0.15, "bumpers": 14.0,
              "buttons": (0.02, 4.0), "tail": (12.0, 10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.42, LEGS.ank + 0.03, 16.0), "L": (0.4, 0.3, -36.0)}},
    "run_b": {"lift": 0.1, "pitch": 3.0, "roll": -5.0, "jaw": 14.0, "lids": 0.15, "bumpers": 24.0,
              "buttons": (0.04, -4.0), "tail": (20.0, -10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.26, 0.48, 12.0)}},
    # гэг: кнопки подпрыгнули, курки взлетели, глаза вверх, рот нараспашку — искорки
    "gag": {"lift": 0.06, "pitch": -4.0, "roll": 0.0, "jaw": 34.0, "lids": 0.0, "bumpers": 40.0,
            "buttons": (0.14, 10.0), "tail": (46.0, 22.0), "look": (0.3, 0.6), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Корпус ────────────────────────────────────────────────────────────────────────────────────────────────────


def _grip(s):
    # круг 1: рукояти скруглены и разведены наружу, как у настоящего контроллера
    return [(s * x, z) for x, z in ((0.3, ZB + 0.22), (0.98, ZB + 0.26), (1.08, 1.36), (1.02, 1.08), (0.86, 0.92),
                                    (0.62, 0.92), (0.46, 1.04), (0.32, 1.3))]


def _body(a):
    a.prism("gold", S.octagon(-0.98, 0.98, ZB, ZT, 0.26), YF, YB, axis="y")
    for s in (1, -1):
        a.prism("gold", _grip(s), YF + 0.02, YB - 0.02, axis="y")
    # окантовка лицевой панели
    a.prism("goldD", S.octagon(-0.9, 0.9, ZB + 0.06, ZT - 0.06, 0.22), YF - 0.02, YF + 0.02, axis="y")
    a.prism("gold", S.octagon(-0.86, 0.86, ZB + 0.1, ZT - 0.1, 0.2), YF - 0.04, YF, axis="y")
    a.box("goldL", -0.7, 0.7, YF - 0.05, YF - 0.03, ZT - 0.16, ZT - 0.12, bevel=0)  # блик по верху
    # гнёзда стиков
    for s in (1, -1):
        C.disc(a, "stickD", s * EYE_DX, EYE_Z, EYE_R + 0.09, YF - 0.06, YF - 0.02, n=12, axis="y", bevel=0)
        C.disc(a, "stick", s * EYE_DX, EYE_Z, EYE_R + 0.05, YF - 0.1, YF - 0.05, n=12, axis="y", bevel=0)
    # крестовина на левой рукояти
    cx, cz = -0.7, 1.6
    a.box("goldD", cx - 0.2, cx + 0.2, YF - 0.09, YF - 0.02, cz - 0.065, cz + 0.065, bevel=0)
    a.box("goldD", cx - 0.065, cx + 0.065, YF - 0.09, YF - 0.02, cz - 0.2, cz + 0.2, bevel=0)
    a.box("gold", cx - 0.03, cx + 0.03, YF - 0.1, YF - 0.08, cz - 0.03, cz + 0.03, bevel=0)
    # две маленькие кнопки-«меню» над ртом
    for s in (1, -1):
        a.box("goldD", s * 0.12 - 0.05, s * 0.12 + 0.05, YF - 0.06, YF - 0.02, 1.86, 1.9, bevel=0)
    # рот: тёмная щель внизу посередине
    a.box("inside", -0.27, 0.27, YF - 0.03, YF + 0.18, ZB + 0.02, ZB + 0.2, bevel=0)  # круг 2: рот шире
    for s in (1, -1):
        x = s * EYE_DX
        a.box("cheek", x - 0.08, x + 0.08, YF - 0.06, YF - 0.03, EYE_Z - EYE_R - 0.15, EYE_Z - EYE_R - 0.1, bevel=0)
        C.round_eye(a, (x, YF - 0.11, EYE_Z), EYE_R, look=(0.0, 0.0), pupil=0.56, depth=0.05)


def _jaw(a):
    """Нижняя губа в осях шарнира: жёлтая пластина и розовый язык."""
    a.box("inside", -0.24, 0.24, -0.04, 0.12, -0.08, 0.03, bevel=0)  # глубина рта до шарнира
    a.box("goldD", -0.29, 0.29, -0.14, 0.1, -0.2, -0.08, bevel=0)
    a.box("tongue", -0.17, 0.17, -0.1, 0.06, -0.09, -0.06, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): тёмные шляпки стиков сверху глаз; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("stick", x - EYE_R - 0.03, x + EYE_R + 0.03, YF - 0.2, YF - 0.14, top - h, top, bevel=0)


def _buttons(a):
    """Четыре круглые кнопки ромбом в осях центра (без букв и знаков)."""
    for (dx, dz), key in (((0.0, 0.17), "btnC"), ((0.17, 0.0), "btnP"), ((0.0, -0.17), "btnG"), ((-0.17, 0.0), "btnO")):
        C.disc(a, key, dx, dz, 0.095, -0.11, 0.02, n=10, axis="y")
        C.disc(a, "white", dx - 0.03, dz + 0.03, 0.025, -0.12, -0.1, n=6, axis="y", bevel=0)  # блик


def _bumper(a, s):
    """Курок-ухо в осях шарнира: выпуклая планка наружу по x, тёмная полоса."""
    pts = [(s * x, z) for x, z in ((0.0, -0.04), (0.5, -0.04), (0.56, 0.06), (0.46, 0.16), (0.04, 0.14))]
    a.prism("goldD", pts, -0.2, 0.2, axis="y")
    a.box("stickD", min(s * 0.1, s * 0.44), max(s * 0.1, s * 0.44), -0.21, -0.19, 0.06, 0.1, bevel=0)


def _tail(a):
    """Провод в осях выхода: дуга назад и вниз, штекер на конце."""
    pts = [(0.0, -0.06, 0.0), (0.0, 0.28, 0.1), (0.1, 0.6, -0.1), (0.14, 0.82, -0.42), (0.12, 0.9, -0.72)]
    for i in range(len(pts) - 1):
        C.bar(a, "leg", pts[i], pts[i + 1], 0.09, 0.09, bevel=0)
    end = Vector(pts[-1])
    a.prism("legD", C.ngon(end.x, end.y, 0.08, 8), end.z - 0.16, end.z + 0.02, bevel=0)
    a.box("shoe", end.x - 0.05, end.x + 0.05, end.y - 0.02, end.y + 0.02, end.z - 0.26, end.z - 0.16, bevel=0)


# ── Ноги-провода ──────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    C.ball(a, "legD", (0.0, 0.0, -0.04), 0.14, n=2)
    a.prism("leg", S.octagon(-0.095, 0.095, -0.095, 0.095, 0.025), -length + 0.04, -0.1, bevel=0)


def _shin(a, length, s):
    a.prism("gold", S.octagon(-0.12, 0.12, -0.12, 0.12, 0.035), -0.1, 0.1, bevel=0)  # наколенник
    a.prism("leg", S.octagon(-0.085, 0.085, -0.085, 0.085, 0.025), -length + 0.04, -0.06, bevel=0)


def _foot(a, s):
    """Кроссовок: серый, носок жёлтый; низ — на z = −0.14."""
    C.ball(a, "legD", (0.0, 0.0, 0.0), 0.08, n=2)
    a.prism("shoe", S.octagon(-0.13, 0.13, -0.32, 0.18, 0.06), -0.14, -0.02)
    a.prism("gold", S.octagon(-0.12, 0.12, -0.34, -0.16, 0.05), -0.14, -0.05, bevel=0)
    a.box("legD", -0.14, 0.14, -0.33, 0.19, -0.145, -0.12, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Цветные искорки вокруг корпуса (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(12):
        ang = math.radians(i * 30 + 8)
        r = 1.2 + 0.14 * (i % 3)
        x, z = math.cos(ang) * r, 2.0 + math.sin(ang) * r * 0.6
        w = 0.07 if i % 2 else 0.05
        a.box(keys[i % 3], x - w, x + w, -0.5, -0.44, z - w, z + w, bevel=0, matrix=C.tilt((x, -0.47, z), "Y", 45))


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
    add("Jaw", g @ mb @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mb, _lids, p["lids"])
    hop, tilt = p["buttons"]
    add("Buttons", g @ mb @ Matrix.Translation(BTN_P + Vector((0.0, -0.02 * (hop > 0), hop)))
        @ Matrix.Rotation(math.radians(tilt), 4, "Y"), _buttons)
    for nm, s in (("BumperL", 1), ("BumperR", -1)):
        add(nm, g @ mb @ Matrix.Translation(BUMP_P[s]) @ Matrix.Rotation(math.radians(-s * p["bumpers"]), 4, "Y"),
            _bumper, s)
    up, side = p["tail"]
    add("Tail", g @ mb @ Matrix.Translation(TAIL_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(up),
        _tail)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mb, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Головы нет — глаза на корпусе (eye_part Body); курки-уши поднимаются вбок (ось — вперёд).
PROD_SPEC = {
    "eye_part": "Body",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Jaw": ("Body", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Body", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Buttons": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "BumperL": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "BumperR": ("Body", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),
    },
    "hinge": {"BumperL": (0.0, 0.0, 1.0), "BumperR": (0.0, 0.0, 1.0)},
}
