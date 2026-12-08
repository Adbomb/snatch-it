"""Концепт Э3, зона 2 «Барахолка», пачка 2 (D96): «Фотоаппарат-гармошка» (BellowsCamera, Common) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (D96, новая находка вместо «Астро-кота»): старинный фотоаппарат-гармошка с Барахолки ожил — коричневый
короб-корпус сзади, спереди — кремовая доска с глазами и объективом-носом на красных мехах-гармошке, сверху —
вспышка-тарелка и видоискатель, сзади свисает ремешок-хвост, ноги — деревянный штатив с жёлтыми зажимами.
Гэг «скажи сыр!»: морда на мехах выстреливает вперёд, объектив проворачивается, вспышка вскидывается — белая
«вспышка»-звезда перед объективом (объект Fx, эффект игры, в модель не идёт; без свечения).
Части: Body, Head, Lens, Lids, Flash, Tail + ноги 2 × (Thigh + Shin + Foot) = 12.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "BellowsCamera"
NAME_RU = "Фотоаппарат-гармошка"
RARITY = "Common"
ZONE = 2
NOTES = [
    "Идея (D96, ожившая вещь): старинный фотоаппарат-гармошка с Барахолки сам стал существом — короб и есть "
    "тело, морда — передняя доска на мехах. Не человек с камерой и не зверь: рук, шерсти и одежды нет.",
    "Силуэт: коричневый короб на двух деревянных ногах-штативах, вперёд торчит гармошка красных мехов с кремовой "
    "доской и круглым объективом-носом; сверху — вспышка-тарелка на стойке и видоискатель, сзади — ремешок-хвост.",
    "Морда и эмоция: любопытный папарацци-добряк — два глаза на доске над объективом, веки — часть Lids, объектив — "
    "нос (часть Lens, кольцо крутится), под ним маленькая улыбка.",
    "Ноги: двуногое по шаблону D78 — Thigh (деревянная нога штатива) + Shin (выдвижная часть с жёлтым зажимом) + "
    "Foot (резиновый башмак); колено вперёд; ноги ≈ 0.35 роста.",
    "Бег: семенит, мехи пружинят, вспышка качается, ремешок болтается. run_a — контакт: правая нога вперёд на "
    "пятку, левая толкается сзади; run_b — перенос: опорная под телом, маховая коленом вверх.",
    "Гэг «скажи сыр!» (поза gag; движутся Head, Lens, Lids, Flash, Tail): морда на мехах выстреливает вперёд, "
    "объектив проворачивается, вспышка вскидывается — белая звезда-вспышка перед объективом (Fx, эффект игры, "
    "без свечения).",
    "Вид глазами (pov = run_a): EyeCam между глазами над объективом. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: коричневый короб с кольцами D39, медовые деревянные рейки и ноги, красные мехи, кремовая доска и "
    "вспышка, тёмный объектив с голубым стеклом, жёлтые зажимы и пряжка (пластик). Свечения и металла нет (Common).",
    "Модерация и оригинальность: людей, черепов, оружия, надписей, цифр и логотипов нет; объектив — нос, не "
    "оружие; вспышка — белый эффект без неона. Не похож на известных персонажей-камер.",
    "Части и родители: Body ← Root; Head ← Body (доска на мехах); Lens, Lids ← Head; Flash, Tail ← Body; "
    "ThighL/R ← Body, ShinL/R ← Thigh, FootL/R ← Shin. Всего 12 (в пределе 10–25).",
]
PALETTE = {
    "body": "7A5236",  # короб (кольца D39)
    "bodyD": "5C3C26",  # углы и низ короба
    "wood": "D9A566",  # рейки, ноги штатива
    "woodD": "B5844A",  # выдвижные части
    "bel": "B8322E",  # мехи
    "belD": "7E1F1E",  # складки мехов
    "board": "EDE2C8",  # передняя доска, вспышка
    "barrel": "2E3038",  # оправа объектива
    "glass": "4FB8FF",  # стекло (цвет)
    "clamp": "FFD12E",  # зажимы и пряжка (жёлтый пластик)
    "rubber": "2A2A30",  # башмаки
    "strap": "4A2E1E",  # ремешок
    "bulb": "FFF6C8",  # лампа вспышки (цвет, не неон)
    "mouth": "4A2238",  # рот
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FFFFFF",  # вспышка (эффект)
}
RINGS = {"body"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
ZB, ZT = 1.2, 2.42  # низ и верх короба
YF, YR = 0.0, 0.74  # перед и зад короба
BODY_C = Vector((0.0, 0.37, 1.8))
HEAD_P = Vector((0.0, 0.0, 1.8))  # доска на мехах: шарнир у переда короба
BOARD = -0.72  # лицевая плоскость доски
LENS_P = Vector((0.0, BOARD - 0.02, 1.66))  # ось объектива (вдоль −y)
EYE_DX, EYE_Z, EYE_R = 0.22, 2.08, 0.13
FLASH_P = Vector((0.3, 0.3, ZT))  # стойка вспышки на крыше
TAIL_P = Vector((0.0, YR, 2.2))  # ушко ремешка сзади
EYE_CAM = (0.0, BOARD - 0.14, EYE_Z + 0.02)  # в осях головы
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.32, 0.26, ZB + 0.04), thigh=0.56, shin=0.56,
                 sole=[(-0.34, -0.14), (0.16, -0.14)], toe=(-0.36, -0.1), toe_yaw=10.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (выдвижение вперёд, кивок° вниз), lens — поворот кольца°, lids — доля закрытия,
# flash — (вскид назад°, крен°), tail — (отмах назад°, вбок°), look — взгляд, fx — вспышка, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "lens": 0.0, "lids": 0.08,
             "flash": (0.0, 4.0), "tail": (0.0, 6.0), "look": (0.15, 0.1), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 8.0, "roll": 0.0, "head": (-0.06, -4.0), "lens": 30.0, "lids": 0.1,
              "flash": (-18.0, 0.0), "tail": (30.0, 0.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.46, LEGS.ank + 0.03, 16.0), "L": (0.46, 0.32, -40.0)}},
    "run_b": {"lift": 0.1, "pitch": 5.0, "roll": 0.0, "head": (0.04, -2.0), "lens": 60.0, "lids": 0.1,
              "flash": (8.0, 0.0), "tail": (14.0, -10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.28, 0.56, 12.0)}},
    # гэг: морда выстрелила вперёд на мехах, объектив провернулся, вспышка вскинута, глаза распахнуты, белая звезда
    "gag": {"lift": 0.04, "pitch": -4.0, "roll": 0.0, "head": (0.32, -6.0), "lens": 90.0, "lids": 0.0,
            "flash": (-34.0, -8.0), "tail": (40.0, 0.0), "look": (0.0, 0.0), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Короб ─────────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    a.prism("bodyD", S.octagon(-0.56, 0.56, YF + 0.04, YR - 0.04, 0.1), ZB, ZB + 0.12)
    a.prism("body", S.octagon(-0.62, 0.62, YF, YR, 0.12), ZB + 0.1, ZT - 0.1)
    a.prism("bodyD", S.octagon(-0.56, 0.56, YF + 0.04, YR - 0.04, 0.1), ZT - 0.12, ZT)
    # медовые рейки по переднему краю (рамка гнезда мехов)
    a.frame("wood", S.octagon(-0.6, 0.6, ZB + 0.12, ZT - 0.12, 0.08), 0.12, YF - 0.06, YF + 0.02, axis="y", bevel=0)
    # видоискатель и кнопка спуска на крыше
    a.box("bodyD", -0.36, -0.06, 0.12, 0.52, ZT - 0.02, ZT + 0.16, bevel=0)
    a.box("glass", -0.3, -0.12, 0.1, 0.14, ZT + 0.04, ZT + 0.12, bevel=0)
    C.disc(a, "clamp", 0.0, 0.58, 0.06, ZT - 0.02, ZT + 0.06, n=6, bevel=0)
    # ушко ремешка сзади
    a.box("clamp", -0.08, 0.08, YR - 0.02, YR + 0.06, TAIL_P.z - 0.05, TAIL_P.z + 0.05, bevel=0)


# ── Доска на мехах (голова), объектив, веки ───────────────────────────────────────────────────────────────────


def _head(a, p):
    # мехи: складки-рамки сужаются к доске, задние сидят в гнезде короба
    # круг 1: передняя складка выходила перед доской и красила морду — складки кончаются за доской
    n = 5
    for i in range(n):
        y1 = 0.12 - i * 0.135
        hw = 0.5 - i * 0.02
        key = "bel" if i % 2 == 0 else "belD"
        a.prism(key, S.octagon(-hw, hw, HEAD_P.z - hw * 0.96, HEAD_P.z + hw * 0.96, 0.06), y1 - 0.15, y1, axis="y",
                bevel=0)
    # хвост мехов в гнезде короба: при выдвижении морды (гэг, до 0.32) щели между мехами и коробом нет
    a.prism("belD", S.octagon(-0.46, 0.46, HEAD_P.z - 0.44, HEAD_P.z + 0.44, 0.06), 0.1, 0.5, axis="y", bevel=0)
    # кремовая доска с рамкой
    a.prism("board", S.octagon(-0.48, 0.48, 1.3, 2.34, 0.08), BOARD, BOARD + 0.14, axis="y")
    a.frame("wood", S.octagon(-0.5, 0.5, 1.28, 2.36, 0.08), 0.06, BOARD + 0.02, BOARD + 0.12, axis="y", bevel=0)
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, BOARD - 0.01, EYE_Z), EYE_R, look=p["look"], pupil=0.58, depth=0.05)
        a.box("cheek", x + s * 0.08 - 0.07, x + s * 0.08 + 0.07, BOARD - 0.02, BOARD + 0.01, 1.82, 1.88, bevel=0)
    # оправа объектива — гнездо носа
    C.disc(a, "barrel", 0.0, LENS_P.z, 0.25, BOARD - 0.08, BOARD + 0.02, n=10, axis="y", bevel=0)
    # маленькая улыбка под объективом
    a.box("mouth", -0.09, 0.09, BOARD - 0.02, BOARD + 0.02, 1.36, 1.39, bevel=0)
    for s in (1, -1):
        C.bar(a, "mouth", (s * 0.08, BOARD - 0.018, 1.375), (s * 0.13, BOARD - 0.018, 1.415), 0.04, 0.03, bevel=0)


def _lens(a):
    """Объектив-нос в осях оси (−y — вперёд): кольцо фокуса с рифлением, стекло, блик."""
    C.disc(a, "barrel", 0.0, 0.0, 0.22, -0.3, 0.02, n=10, axis="y", bevel=0)
    for i in range(5):
        ang = math.radians(72 * i)
        cx, cz = math.cos(ang) * 0.22, math.sin(ang) * 0.22
        a.box("board", cx - 0.03, cx + 0.03, -0.24, -0.12, cz - 0.03, cz + 0.03, bevel=0,
              matrix=C.tilt((cx, -0.18, cz), "Y", -math.degrees(ang)))
    C.disc(a, "glass", 0.0, 0.0, 0.15, -0.34, -0.28, n=10, axis="y", bevel=0)
    a.box("glint", -0.08, -0.03, -0.36, -0.33, 0.04, 0.09, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): полоски цвета доски сверху глаз; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("board", x - EYE_R - 0.03, x + EYE_R + 0.03, BOARD - 0.08, BOARD - 0.03, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, BOARD - 0.09, BOARD - 0.07, top - h - 0.02, top - h,
              bevel=0)


# ── Вспышка и ремешок ─────────────────────────────────────────────────────────────────────────────────────────


def _flash(a):
    """Вспышка-тарелка на стойке в осях основания (вверх по +z, тарелка смотрит вперёд)."""
    a.prism("bodyD", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.025), -0.02, 0.06, bevel=0)
    a.prism("wood", S.octagon(-0.035, 0.035, -0.035, 0.035, 0.012), 0.04, 0.34, bevel=0)
    C.disc(a, "board", 0.0, 0.48, 0.24, -0.02, 0.06, n=10, axis="y", bevel=0)
    C.disc(a, "bodyD", 0.0, 0.48, 0.25, 0.04, 0.08, n=10, axis="y", bevel=0)
    C.ball(a, "bulb", (0.0, -0.06, 0.48), 0.09, n=3)


def _tail(a):
    """Ремешок-хвост в осях ушка (вниз-назад): петля и пряжка."""
    C.bar(a, "strap", (0.0, 0.02, 0.0), (0.0, 0.2, -0.3), 0.14, 0.04, bevel=0)
    C.bar(a, "strap", (0.0, 0.2, -0.3), (0.0, 0.22, -0.62), 0.14, 0.04, bevel=0)
    a.box("clamp", -0.1, 0.1, 0.18, 0.26, -0.5, -0.4, bevel=0)


# ── Ноги-штатив ───────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    a.prism("bodyD", S.octagon(-0.14, 0.14, -0.14, 0.14, 0.05), -0.12, 0.06, bevel=0)
    a.prism("wood", S.octagon(-0.09, 0.09, -0.07, 0.07, 0.025), -length + 0.02, -0.1, bevel=0)


def _shin(a, length, s):
    a.prism("clamp", S.octagon(-0.11, 0.11, -0.09, 0.09, 0.03), -0.08, 0.06, bevel=0)  # зажим-колено
    a.prism("woodD", S.octagon(-0.065, 0.065, -0.05, 0.05, 0.018), -length + 0.06, -0.06, bevel=0)


def _foot(a, s):
    """Резиновый башмак штатива; низ — на z = −0.14."""
    C.ball(a, "rubber", (0.0, 0.0, 0.0), 0.08, n=3)
    a.prism("rubber", S.octagon(-0.13, 0.13, -0.38, 0.16, 0.06), -0.14, -0.04, bevel=0)
    a.prism("bodyD", S.octagon(-0.09, 0.09, -0.3, 0.1, 0.04), -0.05, 0.0, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a, c):
    """Белая звезда-вспышка перед объективом (не часть модели, без свечения)."""
    x, y, z = c
    a.box("fx", x - 0.12, x + 0.12, y - 0.03, y + 0.03, z - 0.12, z + 0.12, bevel=0,
          matrix=C.tilt((x, y, z), "Y", 45))
    for i in range(8):
        ang = math.radians(45 * i)
        r0, r1 = 0.22, 0.48 if i % 2 == 0 else 0.36
        C.bar(a, "fx", (x + math.cos(ang) * r0, y, z + math.sin(ang) * r0),
              (x + math.cos(ang) * r1, y, z + math.sin(ang) * r1), 0.07, 0.04, bevel=0)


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
    slide, nod = p["head"]
    mh = mb @ Matrix.Translation((0.0, -slide, 0.0)) @ C.tilt(HEAD_P, "X", nod)
    add("Head", g @ mh, _head, p)
    add("Lens", g @ mh @ Matrix.Translation(LENS_P) @ Matrix.Rotation(math.radians(p["lens"]), 4, "Y"), _lens)
    add("Lids", g @ mh, _lids, p["lids"])
    back, roll = p["flash"]
    add("Flash", g @ mb @ Matrix.Translation(FLASH_P) @ KIT.rx(-back) @ Matrix.Rotation(math.radians(roll), 4, "Y"),
        _flash)
    swing, side = p["tail"]
    add("Tail", g @ mb @ Matrix.Translation(TAIL_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(swing),
        _tail)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        # круг 1: звезда перед объективом закрывала морду — вспыхивает тарелка вспышки наверху
        mf = mb @ Matrix.Translation(FLASH_P) @ KIT.rx(-p["flash"][0]) @ Matrix.Rotation(math.radians(p["flash"][1]),
                                                                                         4, "Y")
        add("Fx", g, _fx, tuple(mf @ Vector((0.0, -0.36, 0.5))))
    return KIT.finish(arts, col, EYE_CAM, mh, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Объектив (роль dial) в клипах стоит — блик не бегает; крутится только в жесте вокруг своей y.
PROD_SPEC = {
    "eye_part": "Head",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),  # доска на мехах
        "Lens": ("Head", "dial", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # в клипах стоит
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Flash": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),  # ремешок
    },
}
