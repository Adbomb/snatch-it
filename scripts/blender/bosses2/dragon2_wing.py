"""Дракон (босс 10, D142): крыло — цельная перепонка на трёх красных костях: рука крыла от лопатки, два пальца из золотого кольца на сгибе.

Точки листа (отступ, столбец, строка) — середина между ближним и дальним крылом вида сбоку; BIG — во сколько раз крыло больше, чем на листе (владелец
2026-12-30: «крылья увеличить»). Перепонка — одно полотно: передний угол у локтя, поле между пальцами и поле от второго пальца до руки и дальше
по боку туловища: к телу она прикреплена, просвета нет. Её вершины держатся за несколько костей сразу (scripts/bosses2/dragon_skin.py), поэтому крыло
не расходится: grip() — за какие; доля идёт по месту на полотне (t — вдоль костей, k — поперёк).
Жилы и переход от красного к жёлтому рисует краска (VEINS — их место, нужно dragon2_paint.py).
Зависит от: dragon2_forms.py.
"""

import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dragon2_forms import BODY, SKIN, H, V, WING_BIG, WING_ROOT, ball, grad, loft, ring, solid  # noqa: E402


def g(p):
    """Точка листа → большое крыло: растёт от плеча крыла."""
    return WING_ROOT + (Vector(p) - WING_ROOT) * WING_BIG


ELBOW, WRIST = g(SKIN.ELBOW), g(SKIN.WRIST)
F1 = [g(p) for p in ((199, 1617, 476), (315, 1775, 545), (341, 1838, 652), (341, 1862, 748), (344, 1868, 762), (337, 1868, 795), (322, 1864, 822))]
F2 = [g(p) for p in ((196, 1615, 487), (237, 1735, 580), (239, 1775, 658), (236, 1797, 716), (236, 1800, 728), (232, 1800, 748), (222, 1791, 769))]
SIDE = [Vector(BODY.up(u, v, 3.0)) for u, v in ((6.35, 1.25), (7.0, 1.45), (7.7, 1.6), (8.4, 1.7), (9.1, 1.75))]  # край перепонки на боку туловища
INNER = [WRIST, WRIST.lerp(ELBOW, 0.5), ELBOW, ELBOW.lerp(WING_ROOT, 0.55), *SIDE]  # внутренний край: сгиб → локоть → плечо крыла → бок
LINES = {"F1": [F1[0], *F1[1:4]], "F2": [F2[0], *F2[1:4]], "INNER": INNER, "ARM": [ELBOW, WING_ROOT], "FORE": [ELBOW, WRIST]}
# жилы: отрезки по виду спереди (отступ, строка), толщина; по ним рисует краска
VEINS = [((208, 495), (253, 561), 0.4), ((253, 561), (266, 580), 0.6), ((266, 580), (280, 627), 0.7), ((280, 627), (298, 652), 0.5), ((298, 652), (320, 668), 0.0), ((280, 627), (262, 634), 0.4), ((262, 634), (251, 652), 0.2), ((251, 652), (249, 680), -0.1),
         ((280, 627), (283, 646), 0.2), ((283, 646), (279, 667), -0.1), ((298, 652), (306, 694), 0.2), ((306, 694), (322, 734), -0.1), ((180, 508), (203, 578), 0.3), ((203, 578), (205, 608), 0.5),
         ((205, 608), (209, 633), 0.5), ((209, 633), (196, 648), 0.0), ((209, 633), (220, 660), 0.3), ((220, 660), (218, 694), -0.1), ((203, 578), (170, 632), 0.3), ((170, 632), (138, 668), 0.2), ((170, 632), (172, 674), 0.0), ((138, 668), (104, 690), -0.1)]
ARMS = [tuple((p.x, p.z) for p in LINES[k]) for k in ("ARM", "FORE")]  # кости руки крыла по виду спереди
VEINS = [(tuple(g((p[0], 0, p[1])).xz), tuple(g((e[0], 0, e[1])).xz), w * WING_BIG + 0.2) for p, e, w in VEINS]
# полотно: поле → (внутренняя линия, внешняя линия, ряды (t, места k), рваный край (k, t)); t — доля длины линий, k — от внутренней к внешней
FIELDS = {
    "A": ("F2", "F1", [(0.03, (0.0, 1.0)), (0.2, (0.0, 0.5, 1.0)), (0.38, (0.0, 0.33, 0.67, 1.0)), (0.56, (0.0, 0.25, 0.5, 0.75, 1.0)), (0.72, (0.0, 0.2, 0.4, 0.6, 0.8, 1.0))],
          [(0.0, 1.0), (0.1, 0.96), (0.22, 0.86), (0.3, 0.93), (0.42, 0.8), (0.5, 0.76), (0.57, 0.88), (0.7, 0.8), (0.8, 0.9), (0.9, 0.93), (1.0, 1.0)]),
    "B": ("INNER", "F2", [(0.03, (0.0, 1.0)), (0.16, (0.0, 0.5, 1.0)), (0.3, (0.0, 0.33, 0.67, 1.0)), (0.46, (0.0, 0.25, 0.5, 0.75, 1.0)), (0.62, (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)), (0.78, (0.0, 0.2, 0.4, 0.6, 0.8, 1.0))],
          [(0.0, 1.0), (0.08, 1.0), (0.17, 0.9), (0.27, 0.97), (0.4, 0.86), (0.5, 0.93), (0.62, 0.84), (0.72, 0.93), (0.84, 0.88), (0.92, 0.96), (1.0, 1.0)]),
    "C": ("ARM", "FORE", [(0.1, (0.0, 1.0)), (0.36, (0.0, 0.5, 1.0)), (0.62, (0.0, 0.33, 0.67, 1.0))], [(0.0, 0.93), (0.25, 0.7), (0.5, 0.62), (0.75, 0.72), (1.0, 0.94)]),
}


def along(name, t):
    """Точка линии на доле t её длины."""
    pts = LINES[name]
    run = [(q - p).length for p, q in zip(pts, pts[1:])]
    left = max(0.0, min(1.0, t)) * sum(run)
    for (p, q), n in zip(zip(pts, pts[1:]), run):
        if left <= n or q is pts[-1]:
            return p.lerp(q, left / n)
        left -= n


OUT = Vector((0.52, 0.78, -0.35)).normalized()  # от лицевой стороны полотна к задней


def field(name):
    """Поле полотна: точки, их (t, k) и треугольники."""
    a, b, rows, rag = FIELDS[name]
    sag = {"A": 8.0, "B": 10.0, "C": 0.0}[name]
    pts, where, ids = [], [], []

    def put(t, k, bump=0.0):
        p = along(a, t).lerp(along(b, t), k) + OUT * (sag * 4 * k * (1 - k) + bump)
        where.append((t, k))
        pts.append(p)
        return len(pts) - 1

    for i, (t, ks) in enumerate(rows):  # грани чуть в разные стороны: ткань ломаная, не лист
        ids.append([put(t, k, 5.0 * (-1) ** (i + j) if 0 < k < 1 else 0.0) for j, k in enumerate(ks)])
    ids.append([put(t, k) for k, t in rag])
    faces = []
    for p, q in zip(ids, ids[1:]):
        u, v = ([where[i][1] for i in row] for row in (p, q))
        i = j = 0
        while i < len(p) - 1 or j < len(q) - 1:
            up = i < len(p) - 1 and (j == len(q) - 1 or u[i + 1] < v[j + 1])
            faces.append([p[i], p[i + 1], q[j]] if up else [p[i], q[j + 1], q[j]])
            i, j = (i + 1, j) if up else (i, j + 1)
    return pts, where, faces


def plate(name):
    """Поле полотна толщиной 4 точки: вершины (сначала лицо, потом тыл), их (t, k), грани, рёбра края."""
    pts, where, faces = field(name)
    thin = OUT * 2.0
    edge = {(f[i], f[(i + 1) % 3]) for f in faces for i in range(3)}
    return [tuple(p - thin) for p in pts] + [tuple(p + thin) for p in pts], where * 2, faces, sorted(e for e in edge if (e[1], e[0]) not in edge)


def cloth(a, s):
    a.group = "WingFore" + ("L" if s > 0 else "R")
    for name in FIELDS:
        verts, where, faces, rim = plate(name)
        n = len(where) // 2
        solid(a, "web", verts, [list(f) for f in faces] + [[n + i for i in reversed(f)] for f in faces] + [[q, p, n + p, n + q] for p, q in rim], s)


def grip():
    """Функция: вершина полотна (место в покое, стады, оси Roblox) → за какие части она держится, {часть: доля}."""
    side = [SKIN.body_hold(SKIN.place(p)) for p in SIDE]
    stops = [{"WingFore": 1.0}, {"WingFore": 1.0}, {"WingFore": 0.5, "WingArm": 0.5}, {"WingArm": 1.0}, *side]
    run = [0.0]
    for p, q in zip(INNER, INNER[1:]):
        run.append(run[-1] + (q - p).length)

    def inner(t):
        d = max(0.0, min(1.0, t)) * run[-1]
        i = next(i for i in range(len(run) - 1) if d <= run[i + 1] + 1e-6)
        f = (d - run[i]) / (run[i + 1] - run[i])
        return mix(stops[i], stops[i + 1], f)

    def mix(a, b, f):
        return {k: a.get(k, 0.0) * (1 - f) + b.get(k, 0.0) * f for k in {**a, **b}}

    hold = {"A": lambda t, k: mix({"Finger2": 1.0}, {"Finger1": 1.0}, k), "B": lambda t, k: mix(inner(t), {"Finger2": 1.0}, k), "C": lambda t, k: mix({"WingArm": 1.0}, {"WingFore": 1.0}, k)}
    spots, rows = [], []
    for name in FIELDS:
        verts, where, _, _ = plate(name)
        for p, (t, k) in zip(verts, where):
            for s, end in ((1, "L"), (-1, "R")):
                spots.append(SKIN.place((s * p[0], p[1], p[2])))
                rows.append({b + (end if b.startswith(("Wing", "Finger")) else ""): w for b, w in hold[name](t, k).items()})
    spots = np.array(spots)

    def find(x):
        far = np.linalg.norm(spots - x, axis=1)
        i = int(np.argmin(far))
        assert far[i] < 0.02, (x, far[i])
        return rows[i]

    return find


def finger(a, f, w, s, group):
    """Палец: три звена, на стыках ступени, на конце золотой коготь; корень сидит в кольце сгиба."""
    a.group = group
    side = (0.7, -0.6, 0)
    n = [w, w, w * 0.94, w * 0.84]
    for i in range(3):
        p, q = f[i], f[i + 1]
        d = (q - p).normalized()
        H(a, "bone", ring(p, d, n[i] * 1.02, n[i] * 1.02, side) + ring(q, d, n[i + 1] * 0.9, n[i + 1] * 0.9, side), s)
        grad(a, (s * p.x, p.y, p.z), (s * q.x, q.y, q.z))
        H(a, "bone", ring(q - d * 15, d, n[i + 1] * 1.12, n[i + 1] * 1.12, side) + ring(q + d * 4, d, n[i + 1] * 1.2, n[i + 1] * 1.2, side), s)
        grad(a, (s * p.x, p.y, p.z), (s * q.x, q.y, q.z))
    loft(a, "horn", [f[3] - Vector((0, 0, 5)), f[4], f[5], f[6]], [w * 0.74, w * 0.84, w * 0.6, 0], [w * 0.74, w * 0.84, w * 0.6, 0], s, side)


def cuff(a, s):
    """Кольцо на сгибе — шестигранная золотая втулка, из неё растут коготь и оба пальца."""
    ax, side, k = Vector((-0.28, -0.62, -0.72)).normalized(), Vector((1, 0, 0.1)), 1.34  # куда смотрит проём: вперёд, вверх, к середине
    a0, a1, a2 = WRIST - ax * 26 * k, WRIST - ax * 2, WRIST + ax * 15 * k
    rings = [ring(a0, ax, 29 * k, 26 * k, side), ring(a1, ax, 37 * k, 33 * k, side), ring(a2, ax, 32 * k, 28 * k, side), ring(a2 + ax * 1.3, ax, 23 * k, 20 * k, side), ring(a2 - ax * 3, ax, 21 * k, 18 * k, side)]  # дно почти вровень с краем: коготь растёт из золота, а не из пустой втулки
    solid(a, "rim", [p for r in rings for p in r], [[6 * i + j, 6 * i + (j + 1) % 6, 6 * i + 6 + (j + 1) % 6, 6 * i + 6 + j] for i in range(4) for j in range(6)] + [list(range(6)), [24 + j for j in range(5, -1, -1)]], s)
    loft(a, "horn", [WRIST - ax * 5, g((173, 1589, 447)), g((157, 1562, 436)), g((129, 1528, 447))], [27, 25, 16, 0], [24, 22, 14, 0], s, (0.6, 0.3, 0.7))


def bone(a, p, q, w0, w1, s, side=(0.8, -0.5, 0)):
    d = q - p
    H(a, "bone", ring(p, d, w0, w0 * 0.92, side) + ring(q, d, w1, w1 * 0.92, side), s)
    grad(a, (s * p.x, p.y, p.z), (s * q.x, q.y, q.z))


def arm(a, s):
    """Рука крыла: от спины до локтя и от локтя до сгиба; в локте и в плече — гранёный шар толще костей: они входят в него в любом взмахе, углы не торчат."""
    t = "L" if s > 0 else "R"
    a.group = "WingArm" + t
    ball(a, "bone", tuple(WING_ROOT), 43, s)
    d = (ELBOW - WING_ROOT).normalized()
    bone(a, WING_ROOT, WING_ROOT.lerp(ELBOW, 0.55), 33, 29, s)
    bone(a, WING_ROOT.lerp(ELBOW, 0.52), ELBOW, 32, 28, s)
    a.group = "WingFore" + t
    ball(a, "bone", tuple(ELBOW), 44, s)
    d = (WRIST - ELBOW).normalized()
    bone(a, ELBOW + d * 4, ELBOW.lerp(WRIST, 0.5), 27, 26, s)
    bone(a, ELBOW.lerp(WRIST, 0.47), WRIST - d * 20, 29, 25, s)
    cuff(a, s)


def wings(a):
    for s in (1, -1):
        t = "L" if s > 0 else "R"
        arm(a, s)
        finger(a, F1, 23.0, s, "Finger1" + t)
        finger(a, F2, 17.5, s, "Finger2" + t)
        cloth(a, s)


PARTS = (wings,)
