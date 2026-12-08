"""Концепт Э3, зона 2 «Барахолка», пачка 4 (D96): «Легендарный автомат с призами» (PrizeMachine, Epic) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «автомат с капсулами: купол, рычаг, лоток с призом»): автомат с игрушками-капсулами с Барахолки
ожил — красный шкафчик стал туловищем с мордой, лоток выдачи — ртом с откидной заслонкой (Jaw), стеклянный купол с
цветными капсулами — головой, ручка-завод сбоку крутится. Признак Epic (D91, D95) — одна хромовая деталь: ручка
(рецепт хрома Свалки AEB9C9 / 667286 / F7FAFD).
Гэг «приз!»: ручка крутится, купол трясётся, заслонка откидывается — из лотка выпрыгивает капсула, вокруг —
конфетти (объект Fx, эффект игры, в модель не идёт).
Части: Body (шкафчик), Head (купол с капсулами), Jaw (заслонка), Lids, Crank + ноги 2 × 3 = 11.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "PrizeMachine"
NAME_RU = "Легендарный автомат с призами"
RARITY = "Epic"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь): автомат с игрушками-капсулами с Барахолки сам стал существом — шкафчик — туловище с "
    "мордой, купол с капсулами — голова. Не зверь и не человек: рук, шерсти и одежды нет.",
    "Силуэт: высокий красный шкафчик на двух коротких ногах, сверху — прозрачный купол (прутья-рёбра) с цветными "
    "капсулами и красной шапочкой; сбоку — хромовая ручка-завод.",
    "Морда и эмоция: азартный — большие глаза на шкафчике, веки — часть Lids; рот — лоток выдачи с откидной "
    "заслонкой (Jaw), зубов нет; щёки румяные. Монетная щель — нос.",
    "Ноги: двуногое по шаблону D78 — Thigh + Shin + Foot, колено вперёд: тёмно-красные тумбы с чёрными резиновыми "
    "башмаками.",
    "Бег: переваливается, капсулы в куполе подпрыгивают вместе с ним, ручка крутится. run_a — контакт, run_b — "
    "перенос.",
    "Гэг «приз!» (поза gag; движутся Head, Jaw, Lids, Crank): ручка крутится, купол трясётся, заслонка откинута — "
    "из лотка выпрыгивает капсула, вокруг конфетти (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между глазами на шкафчике. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: красный шкафчик с кольцами D39, белая окантовка, капсулы — розовые, голубые, салатовые, оранжевые, "
    "сиреневые; прутья купола — светло-голубые. Признак Epic — одна хромовая деталь: ручка-завод. Свечения нет.",
    "Модерация и оригинальность: надписей, цен, марок и логотипов нет; автомат с капсулами — общий образ. Свой: "
    "лоток-рот с заслонкой, купол-голова, ноги-тумбы.",
    "Части и родители: Body ← Root; Head ← Body; Jaw ← Body; Lids ← Body; Crank ← Body; ThighL/R ← Body, ShinL/R ← "
    "Thigh, FootL/R ← Shin. Всего 11 (в пределе 10–25).",
]
PALETTE = {
    "red": "D8352A",  # шкафчик (цвет прежней находки, кольца D39)
    "redD": "9C1F1A",  # тени, ноги
    "trim": "F4F1EA",  # белая окантовка
    "chrome": "AEB9C9",  # ручка — признак Epic
    "chromeD": "667286",
    "chromeL": "F7FAFD",
    "glass": "BFEFFF",  # прутья купола
    "cap1": "FF5FA8",  # капсулы
    "cap2": "4FD8F0",
    "cap3": "8BE04E",
    "cap4": "FF9A2E",
    "cap5": "B07CF0",
    "slot": "2B2633",  # монетная щель, башмаки
    "inside": "3A1C22",  # лоток
    "cheek": "F49AB5",  # щёки
    "white": "FFFFFF",  # белки
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",  # блики
    "fx": "FF5FA8",  # конфетти (эффект)
    "fx2": "4FD8F0",
    "fx3": "FFD12E",
}
RINGS = {"red"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.0
XW = 0.52  # половина ширины шкафчика
YF, YR = -0.44, 0.44
Z0, Z1 = 0.86, 2.08  # низ и верх шкафчика
BODY_C = Vector((0.0, 0.0, 1.4))
HEAD_P = Vector((0.0, 0.0, Z1))
HEAD_C = Vector((0.0, 0.0, Z1 + 0.6))
HR = 0.58  # радиус купола
EYE_DX, EYE_Z, EYE_R = 0.22, 1.76, 0.17
MOUTH_Z0, MOUTH_Z1 = 1.08, 1.4  # лоток выдачи
JAW_HINGE = Vector((0.0, YF - 0.04, MOUTH_Z0))
CRANK_P = Vector((XW + 0.02, 0.0, 1.52))
EYE_CAM = (0.0, YF - 0.12, EYE_Z + 0.02)
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Biped(hip=(0.26, 0.0, Z0 + 0.04), thigh=0.42, shin=0.38,
                 sole=[(-0.22, -0.16), (0.22, -0.16)], toe=(-0.22, -0.12), toe_yaw=8.0)
_STAND = LEGS.stand()

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, поворот°), jaw° — заслонка, lids — доля закрытия,
# crank° — ручка, look — взгляд, fx — конфетти, legs — Biped
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "jaw": 4.0, "lids": 0.15, "crank": 0.0,
             "look": (0.0, 0.1), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 6.0, "roll": 6.0, "head": (2.0, 6.0), "jaw": 10.0, "lids": 0.15,
              "crank": 50.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (-0.36, LEGS.ank + 0.03, 16.0), "L": (0.34, 0.26, -36.0)}},
    "run_b": {"lift": 0.1, "pitch": 3.0, "roll": -6.0, "head": (-2.0, -6.0), "jaw": 14.0, "lids": 0.15,
              "crank": 100.0, "look": (0.0, -0.2), "fx": False,
              "legs": {"R": (0.04, LEGS.ank, 0.0), "L": (-0.22, 0.42, 12.0)}},
    # гэг: ручка крутится, купол трясётся, заслонка откинута — приз! конфетти
    "gag": {"lift": 0.06, "pitch": -3.0, "roll": 0.0, "head": (-4.0, 10.0), "jaw": 60.0, "lids": 0.0,
            "crank": 200.0, "look": (0.0, -0.4), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Шкафчик ───────────────────────────────────────────────────────────────────────────────────────────────────


def _body(a, p):
    a.prism("redD", S.octagon(-XW + 0.04, XW - 0.04, YF + 0.04, YR - 0.04, 0.08), Z0 - 0.04, Z0 + 0.06)  # донце
    a.prism("red", S.octagon(-XW, XW, YF, YR, 0.1), Z0 + 0.04, Z1 - 0.08)
    a.prism("trim", S.octagon(-XW - 0.04, XW + 0.04, YF - 0.04, YR + 0.04, 0.12), Z1 - 0.1, Z1)  # белый пояс сверху
    a.prism("trim", S.octagon(-XW - 0.03, XW + 0.03, YF - 0.03, YR + 0.03, 0.11), Z0 + 0.02, Z0 + 0.1)
    # лоток выдачи: белая рамка, тёмная глубина за заслонкой
    a.box("trim", -0.27, 0.27, YF - 0.04, YF + 0.02, MOUTH_Z0 - 0.06, MOUTH_Z1 + 0.06, bevel=0)
    a.box("inside", -0.21, 0.21, YF - 0.07, YF + 0.0, MOUTH_Z0, MOUTH_Z1, bevel=0)
    # монетная щель — нос: светлая плашка и тёмная щель
    a.box("trim", -0.09, 0.09, YF - 0.05, YF + 0.0, 1.47, 1.6, bevel=0)
    a.box("slot", -0.025, 0.025, YF - 0.07, YF - 0.03, 1.49, 1.58, bevel=0)
    # глаза и щёки
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, YF - 0.02, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)
        a.box("cheek", x + s * 0.12 - 0.06, x + s * 0.12 + 0.06, YF - 0.03, YF + 0.0, EYE_Z - 0.26, EYE_Z - 0.21,
              bevel=0)


def _crank(a):
    """Ручка-завод в осях втулки: хромовая звезда-шайба, колено наружу и рукоятка-шарик."""
    C.disc(a, "chromeD", 0.0, 0.0, 0.18, 0.0, 0.06, n=8, axis="x", bevel=0)
    C.disc(a, "chrome", 0.0, 0.0, 0.11, 0.05, 0.1, n=8, axis="x", bevel=0)
    C.bar(a, "chrome", (0.08, 0.0, 0.0), (0.14, 0.0, 0.0), 0.08, 0.08, bevel=0)
    C.bar(a, "chrome", (0.14, 0.0, 0.0), (0.14, 0.0, -0.32), 0.08, 0.08, bevel=0)
    a.box("chromeL", 0.17, 0.185, -0.03, 0.03, -0.3, -0.02, bevel=0)  # блик
    C.ball(a, "chrome", (0.2, 0.0, -0.34), 0.14, n=3)
    a.box("chromeL", 0.26, 0.31, -0.03, 0.03, -0.31, -0.27, bevel=0)


def _jaw(a):
    """Заслонка лотка в осях шарнира (низ лотка): красная пластина с белой ручкой-бортиком."""
    a.box("redD", -0.23, 0.23, -0.04, 0.0, 0.0, MOUTH_Z1 - MOUTH_Z0 + 0.02, bevel=0)
    a.box("trim", -0.12, 0.12, -0.07, -0.03, MOUTH_Z1 - MOUTH_Z0 - 0.06, MOUTH_Z1 - MOUTH_Z0 - 0.01, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): красные полоски сверху глаз; k — доля закрытия."""
    for s in (1, -1):
        x = s * EYE_DX
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("red", x - EYE_R - 0.03, x + EYE_R + 0.03, YF - 0.1, YF - 0.03, top - h, top, bevel=0)
        a.box("dark", x - EYE_R - 0.02, x + EYE_R + 0.02, YF - 0.11, YF - 0.08, top - h - 0.02, top - h, bevel=0)


# ── Купол-голова ──────────────────────────────────────────────────────────────────────────────────────────────

_CAPS = ("cap1", "cap2", "cap3", "cap4", "cap5")


def _head(a):
    c = HEAD_C
    # белое основание купола и красная шапочка
    a.prism("trim", C.ngon(0.0, 0.0, 0.46, 12), Z1 - 0.02, c.z - HR + 0.14)
    a.prism("red", C.ngon(0.0, 0.0, 0.26, 12), c.z + HR - 0.1, c.z + HR + 0.08)
    a.prism("redD", C.ngon(0.0, 0.0, 0.1, 8), c.z + HR + 0.06, c.z + HR + 0.18)
    # капсулы: внутренний тёмный шар-заполнитель и слой цветных шариков по оболочке
    C.blob(a, "cap5", tuple(c), HR - 0.18, HR - 0.18, HR - 0.22, n=4)
    i = 0
    for phi in (-30, 0, 30):
        n = 7 if phi == 0 else 6
        for k in range(n):
            th = math.radians(k * 360 / n + (phi + 30) * 0.5)
            r = (HR - 0.17) * math.cos(math.radians(phi))
            pt = (c.x + math.cos(th) * r, c.y + math.sin(th) * r, c.z + (HR - 0.17) * math.sin(math.radians(phi)))
            C.ball(a, _CAPS[i % 5], pt, 0.16, n=3)
            i += 1
    C.ball(a, "cap2", (c.x, c.y, c.z + HR - 0.2), 0.16, n=3)
    # стеклянные прутья-рёбра купола (меридианы) и обруч
    r = HR

    def sph(theta, ph):
        return (c.x + math.sin(theta) * math.cos(ph) * r, c.y - math.cos(theta) * math.cos(ph) * r, c.z + math.sin(ph) * r)

    for deg in range(0, 360, 45):
        prev = None
        for k in range(7):
            pt = sph(math.radians(deg + 22.5), math.radians(-62 + 140 * k / 6))
            if prev:
                C.bar(a, "glass", prev, pt, 0.04, 0.04, bevel=0)
            prev = pt


# ── Ноги-тумбы ────────────────────────────────────────────────────────────────────────────────────────────────


def _thigh(a, length, s):
    C.ball(a, "redD", (0.0, 0.0, -0.06), 0.15, n=2)
    a.prism("redD", S.octagon(-0.11, 0.11, -0.11, 0.11, 0.03), -length + 0.04, -0.1, bevel=0)


def _shin(a, length, s):
    a.prism("slot", S.octagon(-0.125, 0.125, -0.125, 0.125, 0.035), -0.06, 0.06, bevel=0)  # тёмное кольцо-колено
    a.prism("redD", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.03), -length + 0.04, -0.04, bevel=0)


def _foot(a, s):
    """Резиновый башмак; низ — на z = −0.14."""
    a.prism("slot", S.octagon(-0.15, 0.15, -0.24, 0.12, 0.05), -0.14, -0.02)
    a.prism("redD", S.octagon(-0.12, 0.12, -0.21, 0.09, 0.04), -0.03, 0.02, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Капсула-приз, вылетевшая из лотка, и конфетти (не часть модели)."""
    C.ball(a, "cap1", (0.0, YF - 0.6, 1.62), 0.17, n=3)
    keys = ("fx", "fx2", "fx3")
    for i in range(12):
        ang = math.radians(i * 30 + 8)
        r = 0.7 + 0.16 * (i % 3)
        x, z = math.cos(ang) * r, 1.9 + math.sin(ang) * r * 0.8
        w = 0.06 if i % 2 else 0.045
        a.box(keys[i % 3], x - w, x + w, YF - 0.5, YF - 0.45, z - w * 0.5, z + w * 0.5, bevel=0,
              matrix=C.tilt((x, YF - 0.47, z), "Y", i * 37))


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

    add("Body", g @ mb, _body, p)
    nod, yaw = p["head"]
    mh = mb @ C.tilt(HEAD_P, "Z", yaw) @ C.tilt(HEAD_P, "X", nod)
    add("Head", g @ mh, _head)
    add("Jaw", g @ mb @ C.tilt(JAW_HINGE, "X", p["jaw"]) @ Matrix.Translation(JAW_HINGE), _jaw)
    add("Lids", g @ mb, _lids, p["lids"])
    add("Crank", g @ mb @ Matrix.Translation(CRANK_P) @ KIT.rx(p["crank"]), _crank)
    joints = LEGS.add(add, g, chains, _thigh, _shin, _foot)
    if p["fx"]:
        add("Fx", g, _fx)
    return KIT.finish(arts, col, EYE_CAM, mb, g, joints)


# Таблица производственной модели (pilot_prod/build.py, формат SPECS): родитель, роль, точка вращения, предел D78.
# Глаза — на шкафчике (eye_part Body); ручка — колесо (ось — clips_rig SPIN «PrizeMachine.Crank»).
PROD_SPEC = {
    "eye_part": "Body",
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Body", "jaw", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Lids": ("Body", "lid", ("in", 0.06, ("bbox", 0.5, 0.5, 0.5)), None),
        "Crank": ("Body", "wheel", ("local", lambda m: (0.0, 0.0, 0.0)), None),
    },
}
