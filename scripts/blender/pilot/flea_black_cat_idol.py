"""Концепт Э3, зона 2 «Барахолка», пачка 5 (D96): «Чёрная кошка-идол» (BlackCatIdol, Epic) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag) и отдаёт суставы ног и точку EyeCam (договор — scripts/blender/pilot/run.py).
Идея (каталог: «кошка с поднятой лапой, светящимися глазами, на монетах»; владелец 2026-12-08 — без гадания и
мистики): блестящая чёрная керамическая кошка-копилка с Барахолки ожила — круглое туловище-копилка, щель для монет на
макушке, белые «носочки», хвост крючком. Глаза жёлто-зелёные, без свечения; поднятой лапы-талисмана нет.
Признак Epic (D91, D95) — одна золотая деталь: ошейник с колокольчиком.
Гэг «дзынь!»: кошка подпрыгивает, уши торчком, рот раскрыт, хвост трубой — из щели на макушке выскакивают монетки
(объект Fx, эффект игры, в модель не идёт).
Части: Body, Head, Jaw, Lids, EarL, EarR, Tail + ноги 4 × 3 = 19.
Зависит от Blender (bpy, mathutils), scripts/blender/pilot/flea_kit.py и scripts/blender/concepts510/ck.py.
"""

import math

import flea_kit as KIT
from flea_kit import C, S, Matrix, Vector

ID = "BlackCatIdol"
NAME_RU = "Чёрная кошка-идол"
RARITY = "Epic"
ZONE = 2
NOTES = [
    "Идея (D94, ожившая вещь; владелец 2026-12-08 — без мистики): керамическая кошка-копилка с Барахолки ожила — "
    "блестящая чёрная фигурка с щелью для монет на макушке. Не зверь из природы: глянцевая керамика, швов и шерсти нет.",
    "Силуэт: круглое туловище-копилка, крупная круглая голова с треугольными ушами, хвост крючком вверх, четыре "
    "коротких лапы в белых «носочках»; на шее — золотой ошейник с колокольчиком.",
    "Морда и эмоция: хитрая и довольная — жёлто-зелёные глаза без свечения, веки — часть Lids; рот «w» (Jaw) с "
    "розовым языком, зубов нет; розовый нос, белые усы-полоски, щёки румяные.",
    "Ноги: четвероногое по шаблону D78 — передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot "
    "(сгиб назад): чёрные лапки, белые носочки.",
    "Бег: семенит, голова покачивается, хвост качается. run_a — контакт, run_b — перенос.",
    "Гэг «дзынь!» (поза gag; движутся Head, Jaw, Lids, EarL, EarR, Tail): подпрыгивает, уши торчком, рот раскрыт, "
    "хвост трубой — из щели на макушке выскакивают монетки (Fx, эффект игры).",
    "Вид глазами (pov = run_a): EyeCam между глазами. POV_PITCH 8°, POV_LENS 14 мм.",
    "Цвет: глянцевый чёрный с кольцами D39 и белыми бликами, носочки и усы белые, глаза жёлто-зелёные, нос и язык "
    "розовые. Признак Epic — одна золотая деталь: ошейник с колокольчиком. Свечения нет.",
    "Модерация и оригинальность: надписей, символов и знаков удачи нет, мистики нет (без светящихся глаз и поднятой "
    "лапы-талисмана). Свой образ: кошка-копилка с щелью на макушке.",
    "Части и родители: Body ← Root; Head ← Body; Jaw, Lids, EarL, EarR ← Head; Tail ← Body; UpperFL/FR, ThighBL/BR ← "
    "Body, Lower/Shin ← верхнее звено, Paw/Foot ← нижнее. Всего 19 (в пределе 10–25).",
]
PALETTE = {
    "black": "26232E",  # глянцевая керамика (кольца D39)
    "blackL": "4A4658",  # рёбра, блики помягче
    "shine": "C9C6D6",  # блики глазури
    "sock": "F4F1EA",  # носочки, усы
    "gold": "F2C230",  # ошейник — признак Epic
    "goldD": "C8921E",
    "goldL": "FFF1A6",
    "slot": "0E0C12",  # щель копилки
    "nose": "F07A9A",
    "inside": "3A1C22",
    "tongue": "F07A9A",
    "earIn": "B04A6A",
    "cheek": "F49AB5",
    "white": "C8E64A",  # радужка — жёлто-зелёная (вместо белка)
    "dark": "1B1426",  # зрачки
    "glint": "FFFFFF",
    "fx": "F2C230",  # монетки (эффект)
    "fx2": "FFF1A6",
    "fx3": "C8921E",
}
RINGS = {"black"}
part = KIT.parts(ID, PALETTE, RINGS, ring_z0=1.0)

# ── Размеры (1 единица = 1 стад) ──────────────────────────────────────────────────────────────────────────────
K = 1.12  # круг 2: рост 2.33 был ниже договора 2.5
BODY_C = Vector((0.0, 0.12, 1.12))
BR = (0.5, 0.62, 0.46)  # полуоси туловища
HEAD_P = Vector((0.0, -0.36, 1.46))  # шея
HC = Vector((0.0, -0.5, 1.86))  # центр головы
HR = 0.46
EYE_DX, EYE_Z, EYE_R = 0.18, HC.z + 0.06, 0.15
JAW_HINGE = Vector((0.0, HC.y - HR + 0.1, HC.z - 0.2))
EAR_P = {1: Vector((0.26, HC.y + 0.04, HC.z + 0.32)), -1: Vector((-0.26, HC.y + 0.04, HC.z + 0.32))}
TAIL_P = Vector((0.0, BODY_C.y + BR[1] - 0.08, 1.12))
EYE_CAM = (0.0, HC.y - HR - 0.1, EYE_Z + 0.02)  # в осях головы
POV_PITCH = 8.0
POV_LENS = 14.0

LEGS = KIT.Quad({"FL": (0.3, -0.24, 0.4, 0.38, True), "FR": (-0.3, -0.24, 0.4, 0.38, True),
                 "BL": (0.3, 0.46, 0.4, 0.38, False), "BR": (-0.3, 0.46, 0.4, 0.38, False)},
                hip_z=0.82, sole=[(0.12, -0.14), (-0.12, -0.14)], toe=(-0.12, -0.1), splay=10.0, foot_yaw=6.0)
_STAND = LEGS.stand(-0.3, 0.52)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ вперёд), roll, head — (кивок° вниз, поворот°), jaw°, lids — доля закрытия, ears° — уши наружу,
# tail — (подъём°, вбок°), look — взгляд, fx — монетки, legs — Quad
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "roll": 0.0, "head": (0.0, 0.0), "jaw": 4.0, "lids": 0.3, "ears": 0.0,
             "tail": (0.0, 0.0), "look": (0.15, 0.0), "fx": False, "legs": _STAND},
    "run_a": {"lift": -0.03, "pitch": 5.0, "roll": 3.0, "head": (4.0, 4.0), "jaw": 8.0, "lids": 0.3, "ears": -8.0,
              "tail": (-10.0, 10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"FR": ("ik", -0.56, 14.0), "BL": ("ik", 0.24, 6.0), "FL": ("ik", -0.04, -26.0),
                       "BR": ("ik", 0.8, -28.0)}},
    "run_b": {"lift": 0.08, "pitch": 2.0, "roll": -3.0, "head": (-2.0, -4.0), "jaw": 10.0, "lids": 0.3,
              "ears": -12.0, "tail": (-4.0, -10.0), "look": (0.0, -0.2), "fx": False,
              "legs": {"FR": ("ik", -0.3, 0.0), "BL": ("ik", 0.52, 0.0), "FL": ("fk", 48.0, -68.0, -24.0),
                       "BR": ("fk", -40.0, 62.0, 14.0)}},
    # гэг: подпрыгнула, уши торчком, рот раскрыт, хвост трубой — монетки из щели
    "gag": {"lift": 0.06, "pitch": -4.0, "roll": 0.0, "head": (-8.0, 0.0), "jaw": 30.0, "lids": 0.0, "ears": 14.0,
            "tail": (24.0, 0.0), "look": (0.0, 0.3), "fx": True, "legs": _STAND},
}
POSES["pov"] = POSES["run_a"]


# ── Туловище-копилка ──────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    c = BODY_C
    C.blob(a, "black", tuple(c), BR[0], BR[1], BR[2], n=6)
    # блики глазури — светлые полоски сбоку сверху
    for s in (1, -1):
        x = s * 0.36
        a.box("shine", x - 0.025, x + 0.025, c.y - 0.2, c.y + 0.24, c.z + 0.24, c.z + 0.28, bevel=0,
              matrix=C.tilt((x, c.y, c.z + 0.26), "Y", s * -38))
    # золотой ошейник с колокольчиком — признак Epic
    # круг 2: ошейник прятался в туловище — шире и выше, на шее
    nc = Vector((0.0, -0.4, 1.5))
    a.prism("goldD", C.ngon(0.0, 0.0, 0.36, 12), -0.05, 0.05, bevel=0,
            matrix=Matrix.Translation(nc) @ C.tilt((0.0, 0.0, 0.0), "X", -35))
    a.prism("gold", C.ngon(0.0, 0.0, 0.34, 12), -0.08, 0.08, bevel=0,
            matrix=Matrix.Translation(nc) @ C.tilt((0.0, 0.0, 0.0), "X", -35))
    C.ball(a, "gold", (0.0, nc.y - 0.3, nc.z - 0.14), 0.1, n=3)
    a.box("goldL", -0.03, 0.03, nc.y - 0.41, nc.y - 0.38, nc.z - 0.12, nc.z - 0.06, bevel=0)
    a.box("goldD", -0.07, 0.07, nc.y - 0.41, nc.y - 0.37, nc.z - 0.2, nc.z - 0.18, bevel=0)


# ── Голова ────────────────────────────────────────────────────────────────────────────────────────────────────


def _yf(x, z):
    return HC.y - math.sqrt(max(HR * HR - x * x - (z - HC.z) ** 2, 0.0))


def _head(a, p):
    c = HC
    C.blob(a, "black", tuple(c), HR, HR * 0.92, HR * 0.94, n=6)
    # мордочка (круг 2: была плитой поперёк морды — меньше и ниже)
    C.blob(a, "black", (0.0, c.y - HR * 0.72, c.z - 0.2), 0.2, 0.13, 0.12, n=4)
    # блик глазури на лбу слева — видно, что керамика
    a.box("shine", -0.3, -0.12, c.y - 0.3, c.y - 0.26, c.z + 0.3, c.z + 0.34, bevel=0,
          matrix=C.tilt((-0.21, c.y - 0.28, c.z + 0.32), "Y", 30))
    # щель копилки на макушке
    a.box("blackL", -0.22, 0.22, c.y - 0.09, c.y + 0.09, c.z + HR * 0.86, c.z + HR * 0.96 + 0.03, bevel=0)
    a.box("slot", -0.17, 0.17, c.y - 0.035, c.y + 0.035, c.z + HR * 0.9, c.z + HR * 0.96 + 0.05, bevel=0)
    # глаза, нос, усы, щёки
    for s in (1, -1):
        x = s * EYE_DX
        C.round_eye(a, (x, _yf(x, EYE_Z) - 0.02, EYE_Z), EYE_R, look=p["look"], pupil=0.5, depth=0.05)
        yw = _yf(s * 0.27, c.z - 0.16)
        for dz in (0.0, -0.06):
            a.box("sock", s * 0.3 - 0.1, s * 0.3 + 0.1, yw - 0.04, yw - 0.02, c.z - 0.14 + dz - 0.012,
                  c.z - 0.14 + dz + 0.012, bevel=0, matrix=C.tilt((s * 0.3, yw, c.z - 0.14 + dz), "Y", s * 8))
        a.box("cheek", x + s * 0.06 - 0.05, x + s * 0.06 + 0.05, _yf(x, c.z - 0.06) - 0.03, _yf(x, c.z - 0.06),
              c.z - 0.09, c.z - 0.05, bevel=0)
    yn = c.y - HR * 0.72 - 0.13
    a.prism("nose", [(-0.06, c.z - 0.08), (0.06, c.z - 0.08), (0.0, c.z - 0.13)], yn - 0.03, yn + 0.04, axis="y",
            bevel=0)
    # рот: тёмная щель над губой
    a.box("inside", -0.12, 0.12, yn + 0.0, yn + 0.14, JAW_HINGE.z - 0.04, JAW_HINGE.z + 0.03, bevel=0)


def _jaw(a):
    """Нижняя губа в осях шарнира: чёрная губа и розовый язык."""
    a.box("inside", -0.11, 0.11, -0.12, 0.04, -0.06, 0.02, bevel=0)
    a.box("black", -0.14, 0.14, -0.2, 0.0, -0.12, -0.05, bevel=0)
    a.box("tongue", -0.07, 0.07, -0.16, -0.04, -0.06, -0.035, bevel=0)


def _lids(a, k):
    """Веки (часть Lids): чёрные полоски сверху глаз; k — доля закрытия (хитрый прищур — 0.3)."""
    for s in (1, -1):
        x = s * EYE_DX
        yf = _yf(x, EYE_Z) - 0.02
        top = EYE_Z + EYE_R + 0.03
        h = max(2 * EYE_R * k, 0.035)
        a.box("black", x - EYE_R - 0.03, x + EYE_R + 0.03, yf - 0.07, yf - 0.02, top - h, top, bevel=0)
        a.box("blackL", x - EYE_R - 0.02, x + EYE_R + 0.02, yf - 0.08, yf - 0.06, top - h - 0.02, top - h, bevel=0)


def _ear(a, s):
    """Ухо в осях основания: чёрный треугольник с розовым нутром."""
    a.prism("black", [(-0.15, -0.12), (0.15, -0.12), (0.14, 0.0), (s * 0.04, 0.3), (-0.14, 0.0)], -0.07, 0.07, axis="y")  # основание в голове
    a.prism("earIn", [(-0.08, 0.03), (0.08, 0.03), (s * 0.03, 0.22)], -0.1, -0.06, axis="y", bevel=0)


def _tail(a):
    """Хвост-крючок в осях основания: вверх и загиб вперёд."""
    pts = [(0.0, -0.06, 0.0), (0.0, 0.16, 0.14), (0.0, 0.26, 0.42), (0.0, 0.22, 0.68), (0.0, 0.08, 0.8)]
    for i in range(len(pts) - 1):
        C.bar(a, "black", pts[i], pts[i + 1], 0.13, 0.13, bevel=0)
    C.ball(a, "black", pts[-1], 0.08, n=2)
    a.box("shine", 0.05, 0.075, 0.16, 0.28, 0.3, 0.5, bevel=0)


# ── Лапки ─────────────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, front):
    C.ball(a, "black", (0.0, 0.0, -0.04), 0.15, n=3)
    a.prism("black", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.03), -length + 0.04, -0.06, bevel=0)
    C.disc(a, "black", -length, 0.0, 0.1, -0.1, 0.1, n=8, axis="x", bevel=0)


def _lower(a, length, front):
    a.prism("black", S.octagon(-0.085, 0.085, -0.085, 0.085, 0.025), -length + 0.06, 0.02, bevel=0)


def _sock(a, front):
    """Лапка в белом носочке; низ — на z = −0.14."""
    C.blob(a, "sock", (0.0, -0.04, -0.06), 0.12, 0.15, 0.09, n=4, z0=-0.14)
    a.prism("sock", S.octagon(-0.09, 0.09, -0.09, 0.09, 0.025), -0.08, 0.04, bevel=0)


# ── Эффект гэга ───────────────────────────────────────────────────────────────────────────────────────────────


def _fx(a):
    """Монетки, выскочившие из щели на макушке (не часть модели)."""
    keys = ("fx", "fx2", "fx3")
    top = HC.z + HR + 0.2
    for i in range(9):
        ang = math.radians(i * 40 + 20)
        r = 0.3 + 0.18 * (i % 3)
        x, y, z = math.cos(ang) * r, HC.y + math.sin(ang) * r * 0.5, top + 0.15 * (i % 4)
        C.disc(a, keys[i % 3], 0.0, 0.0, 0.09, -0.02, 0.02, n=10, axis="x", bevel=0,
               matrix=Matrix.Translation((x, y, z)) @ C.tilt((0.0, 0.0, 0.0), "Z", i * 37))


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
    for s, name in ((1, "EarL"), (-1, "EarR")):
        add(name, g @ mh @ Matrix.Translation(EAR_P[s]) @ Matrix.Rotation(math.radians(-s * p["ears"]), 4, "Y"),
            _ear, s)
    up, side = p["tail"]
    add("Tail", g @ mb @ Matrix.Translation(TAIL_P) @ Matrix.Rotation(math.radians(side), 4, "Z") @ KIT.rx(up),
        _tail)
    joints = LEGS.add(add, g, chains, _upper, _lower, _sock)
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
        "EarL": ("Head", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "EarR": ("Head", "ear", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: (0.0, 0.0, 0.0)), "tail"),
    },
    "hinge": {"EarL": (0.0, 0.0, 1.0), "EarR": (0.0, 0.0, 1.0)},
}
