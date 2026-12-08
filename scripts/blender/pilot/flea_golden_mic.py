"""Концепт Э3, зона 2 «Барахолка», пачка 4 (D94, D96): «Золотой микрофон» (GoldenMic, Rare) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «микрофон звезды на стойке: камни, рубиновый пояс, золотая цепь»): сценический микрофон с
Барахолки ожил — рукоять стала туловищем, шар-сетка — головой с мордой, стойка — двумя ногами-штангами с
резиновыми пятками, провод — хвостом со штекером. «Золото» Rare — жёлтый пластик (D95 п. 5), металла нет.
Гэг «звезда сцены!»: голова запрокинута, рот нараспашку — поёт, провод-хвост взлетает петлёй — вокруг разлетаются
цветные «ноты»-искорки (объект Fx, эффект игры, в модель не идёт).
Части: Body (рукоять, пояс, цепь), Head (шар-сетка), Jaw, Lids, Tail (провод) + ноги 2 × 3 = 11.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "GoldenMic"
NAME_RU = "Золотой микрофон"
RARITY = "Rare"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): золотой сценический микрофон с Барахолки сам стал существом — рукоять — туловище, "
    "шар-сетка — голова. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: высокий жёлтый микрофон-шар на рукояти с рубиновым поясом и цепью, на двух тонких ногах-штангах; сзади "
    "свисает фиолетовый провод со штекером.",
    "Морда и эмоция: артист — большие глаза на сетке, веки — часть Lids; рот — нижняя губа (Jaw) с розовым языком, "
    "зубов нет; щёки румяные. Сетка — жёлтые полосы-меридианы сбоку и сзади, морда свободна.",
    "Ноги: двуногое по шаблону D78 — Thigh + Shin + Foot, колено вперёд: серые штанги стойки с чёрным зажимом на "
    "колене, ступни — круглые резиновые пятки.",
    "Бег: семенит на цыпочках, голова покачивается, провод-хвост волочится. run_a — контакт, run_b — перенос.",
    "Гэг «звезда сцены!» (поза gag; движутся Head, Jaw, Lids, Tail): голова запрокинута, рот нараспашку, провод "
    "взлетает — цветные искорки-ноты (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam на сетке между глазами. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: «золото» Rare — жёлтый пластик с кольцами D39 (цвет прежней находки), сетка светлее, пояс — рубины, "
    "камешки голубые и розовые, стойка серая, провод фиолетовый. Свечения нет (подиума нет).",
    "Модерация и оригинальность: надписей, логотипов и марок нет; форма — общий образ ретро-микрофона. Свой: шар-"
    "голова с мордой, ноги-штанги, провод-хвост.",
    "Части и родители: Body ← Root; Head ← Body; Jaw ← Head; Lids ← Head; Tail ← Body; ThighL/R ← Body, ShinL/R ← "
    "Thigh, FootL/R ← Shin. Всего 11 (в пределе 10–25).",
]
PALETTE = {
    "gold": "F2C230",  # рукоять — «золото» Rare (жёлтый пластик), цвет прежней находки
    "goldD": "C8921E",  # полосы сетки, тени
    "goldL": "FFE07A",  # прутья сетки
    "grille": "C99A2A",  # сетка-шар между прутьями (круг 1: светлый шар на конусе читался мороженым)
    "ruby": "D81B3C",  # рубиновый пояс
    "rubyD": "A0102A",  # грани рубинов
    "gemC": "4FD8F0",  # голубые камешки
    "gemP": "F06AC8",  # розовые камешки
    "steel": "9AA2B0",  # штанги стойки
    "steelD": "4A5160",  # зажимы
    "rubber": "2B2633",  # пятки
    "cable": "5A3FA0",  # провод
    "cableD": "3A2770",  # штекер
    "inside": "3A1C22",  # рот
    "tongue": "F07A9A",  # язык
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FF5FA8",  # искорки-ноты (эффект)
    "fx2": "4FD8F0",
    "fx3": "FFD12E",
}
RINGS = {"gold"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
BODY_C = Vector((0.0, 0.0, 1.42))
Z0, Z1 = 0.92, 1.96  # низ и верх рукояти
HEAD_P = Vector((0.0, 0.0, Z1))  # шея: низ шара
HEAD_C = Vector((0.0, 0.0, 2.48))
HR = 0.57  # радиус шара (круг 2: крупнее)
EYE_DX, EYE_Z, EYE_R = 0.21, HEAD_C.z + 0.12, 0.16
JAW_HINGE = Vector((0.0, -0.28, HEAD_C.z - 0.13))
TAIL_P = Vector((0.0, 0.22, Z0 + 0.08))
EYE_CAM = (0.0, HEAD_C.y - HR - 0.1, EYE_Z + 0.04)  # в осях головы
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.2, 0.0, Z0 + 0.04), thigh=0.48, shin=0.46,
                 sole=[(-0.2, -0.14), (0.2, -0.14)], toe=(-0.2, -0.1), toe_yaw=8.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, поворот°), jaw°, lids — доля закрытия, tail — (подъём°, вбок°),
# look — взгляд, fx — ноты, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (-4.0, 0.0), "jaw": 6.0, "lids": 0.15,
             "tail": (0.0, 0.0), "look": (0.0, 0.1), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 7.0, "roll": 6.0, "head": (4.0, 0.0), "jaw": 10.0, "lids": 0.15,
              "tail": (12.0, 10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.4, LEGS.ank + 0.03, 16.0), "L": (0.38, 0.28, -36.0)}},
    "run_b": {"lift": 0.1, "pitch": 4.0, "roll": -6.0, "head": (0.0, 0.0), "jaw": 14.0, "lids": 0.15,
              "tail": (20.0, -10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.24, 0.46, 12.0)}},
    # гэг: голова запрокинута, рот нараспашку — поёт; провод взлетает — искорки-ноты
    "gag": {"lift": 0.06, "pitch": -4.0, "roll": 0.0, "head": (-8.0, 0.0), "jaw": 40.0, "lids": 0.45,
            "tail": (50.0, 24.0), "look": (0.0, 0.3), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Рукоять ───────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    # рукоять — прямой цилиндр (круг 1: конус читался вафельным рожком), сверху — широкий воротник
    a.prism("gold", C.ngon(0.0, 0.0, 0.26, 12), Z0, Z1 - 0.12)
    a.prism("goldD", C.ngon(0.0, 0.0, 0.21, 12), Z0 - 0.06, Z0 + 0.02)  # донце
    a.prism("goldD", C.ngon(0.0, 0.0, 0.36, 12), Z1 - 0.14, Z1)  # воротник под шаром
    a.prism("gold", C.ngon(0.0, 0.0, 0.29, 12), Z0 + 0.86, Z0 + 0.92)  # ободок
    # рубиновый пояс: кольцо и камни по кругу
    zb = Z0 + 0.42
    a.prism("rubyD", C.ngon(0.0, 0.0, 0.29, 12), zb - 0.06, zb + 0.06)
    for i in range(8):
        ang = math.radians(i * 45 + 22.5)
        C.gem(a, "ruby", (math.cos(ang) * 0.29, math.sin(ang) * 0.29, zb), 0.075, turn=i * 45 + 22.5)
    # камешки на верхнем ярусе спереди
    for x, z, key in ((-0.14, Z0 + 0.86, "gemC"), (0.14, Z0 + 0.86, "gemP"), (0.0, Z0 + 0.98, "gemC")):
        C.gem(a, key, (x, -0.27, z), 0.05)
    # золотая цепь: звенья по диагонали через грудь
    for i in range(7):
        t = i / 6.0
        ang = math.radians(-150 + 120 * t)
        x, y = math.cos(ang) * 0.29, math.sin(ang) * 0.29
        z = Z0 + 0.92 - 0.42 * t
        w = 0.05 if i % 2 else 0.035
        a.box("goldD", x - w, x + w, y - 0.03, y + 0.03, z - 0.05, z + 0.05, bevel=0,
              matrix=C.tilt((x, y, z), "Z", math.degrees(ang) + 90))


# ── Шар-голова, губа, веки ────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    c = HEAD_C
    C.blob(a, "grille", tuple(c), HR, HR, HR, n=6)
    a.prism("goldD", C.ngon(0.0, 0.0, 0.3, 12), Z1 - 0.02, c.z - HR + 0.12)  # горловина
    # сетка: светлые прутья-меридианы и широты; морда спереди (±35°) свободна
    r = HR + 0.015

    def sph(theta, phi):  # theta 0 — перед (−y)
        return (c.x + math.sin(theta) * math.cos(phi) * r, c.y - math.cos(theta) * math.cos(phi) * r,
                c.z + math.sin(phi) * r)

    for deg in range(40, 340, 28):
        prev = None
        for k in range(9):
            pt = sph(math.radians(deg), math.radians(-72 + 144 * k / 8))
            if prev:
                C.bar(a, "goldL", prev, pt, 0.035, 0.035, bevel=0)
            prev = pt
    for phi in (-45, -15, 15, 45):
        prev = None
        for k in range(15):
            pt = sph(math.radians(38 + 284 * k / 14), math.radians(phi))
            if prev:
                C.bar(a, "goldL", prev, pt, 0.035, 0.035, bevel=0)
            prev = pt
    # гладкая «маска» морды спереди: светлая, на ней глаза и рот
    C.blob(a, "goldL", (c.x, c.y - HR * 0.72, c.z - 0.02), 0.36, 0.14, 0.4, n=4)
    # рот: тёмная щель над губой
    a.box("inside", -0.21, 0.21, c.y - HR + 0.0, c.y - HR + 0.24, c.z - 0.24, c.z - 0.05, bevel=0)
    for s in (1, -1):
        x = s * EYE_DX
        yf = c.y - math.sqrt(max(HR * HR - x * x - (EYE_Z - c.z) ** 2, 0.0)) - 0.02
        C.round_eye(a, (x, yf, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        a.box("cheek", x + s * 0.1 - 0.06, x + s * 0.1 + 0.06, yf + 0.02, yf + 0.06, c.z - 0.1, c.z - 0.05, bevel=0)


def _jaw(a):
    """Нижняя губа в осях шарнира: жёлтая пластина и розовый язык."""
    a.box("inside", -0.19, 0.19, -0.24, 0.06, -0.08, 0.03, bevel=0)  # глубина рта до шарнира
    a.box("goldD", -0.23, 0.23, -0.34, -0.02, -0.15, -0.06, bevel=0)
    a.box("tongue", -0.14, 0.14, -0.28, -0.05, -0.07, -0.04, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): жёлтые полоски сверху глаз; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        yf = HEAD_C.y - math.sqrt(max(HR * HR - x * x - (EYE_Z - HEAD_C.z) ** 2, 0.0)) - 0.02
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("gold", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.08, yf - 0.02, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.09, yf - 0.06, top - h - 0.02, top - h, bevel=0)


# ── Провод-хвост ──────────────────────────────────────────────────────────────────────────────────────────────


def _tail(a):
    """Провод в осях выхода: дуга назад-вниз и штекер на конце."""
    pts = [(0.0, -0.06, 0.0), (0.0, 0.24, -0.22), (0.06, 0.56, -0.3), (0.12, 0.84, -0.16), (0.12, 1.0, 0.06)]
    for i in range(len(pts) - 1):
        C.bar(a, "cable", pts[i], pts[i + 1], 0.09, 0.09, bevel=0)
    C.ball(a, "cable", (0.0, -0.02, -0.02), 0.08, n=2)
    end = Vector(pts[-1])
    a.prism("cableD", C.ngon(end.x, end.y, 0.08, 8), end.z - 0.02, end.z + 0.16, bevel=0)
    a.prism("steel", C.ngon(end.x, end.y, 0.035, 8), end.z + 0.16, end.z + 0.3, bevel=0)


# ── Ноги-штанги ───────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    C.ball(a, "steelD", (0.0, 0.0, -0.06), 0.12, n=2)
    a.prism("steel", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.02), -length + 0.04, -0.1, bevel=0)


def _shin(a, length, s):
    a.prism("steelD", S.octagon(-0.085, 0.085, -0.085, 0.085, 0.025), -0.08, 0.08, bevel=0)  # зажим-колено
    a.box("steelD", -0.02, 0.02, -0.16, -0.06, -0.03, 0.03, bevel=0)  # винт зажима
    a.prism("steel", S.octagon(-0.065, 0.065, -0.065, 0.065, 0.018), -length + 0.04, -0.06, bevel=0)


def _foot(a, s):
    """Пятка — круглая резиновая подошва; низ — на z = −0.14."""
    C.ball(a, "steelD", (0.0, 0.0, 0.0), 0.07, n=2)
    a.prism("rubber", C.ngon(0.0, -0.02, 0.2, 12), -0.14, -0.06)
    a.prism("steelD", C.ngon(0.0, -0.02, 0.12, 12), -0.07, -0.04, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Цветные искорки-ноты вокруг шара (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    for i in range(11):
        ang = math.radians(i * 33 + 5)
        r = 0.86 + 0.14 * (i % 3)
        x, z = math.cos(ang) * r, HEAD_C.z + 0.3 + math.sin(ang) * r * 0.7
        w = 0.07 if i % 2 else 0.05
        a.box(keys[i % 3], x - w, x + w, -0.66, -0.6, z - w, z + w, bevel=0, matrix=C.tilt((x, -0.63, z), "Y", 45))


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
    up, side = p["tail"]
    add("Tail", g @ mb @ Matrix.Translation(TAIL_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(up),
        _tail)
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
        "Jaw": ("Head", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Head", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Tail": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),
    },
}
