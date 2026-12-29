"""Дракон (босс 10, D142): крыло — кольцо на сгибе с золотым когтем, два красных пальца, кости до лопатки, перепонки между ними.

Точки — середина между ближним и дальним крылом вида сбоку: (отступ, столбец, строка). Перепонка — тонкая гранёная пластина, край рваный;
жилы и переход от красного к жёлтому рисует краска (VEINS — их место, нужно dragon2_paint.py).
Зависит от: dragon2_forms.py.
"""

import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dragon2_forms import H, V, grad, lerp, loft, ring, solid  # noqa: E402,F401

WRIST = Vector((186, 1608, 472))
F1 = ((199, 1617, 476), (315, 1775, 545), (341, 1838, 652), (341, 1862, 748), (344, 1868, 762), (337, 1868, 795), (322, 1864, 822))
F2 = ((196, 1615, 487), (237, 1735, 580), (239, 1775, 658), (236, 1797, 716), (236, 1800, 728), (232, 1800, 748), (222, 1791, 769))


def along(f, r):
    """Точка пальца на строке r."""
    for p, q in zip(f[:3], f[1:4]):
        if r <= q[2] or q is f[3]:
            return Vector(p).lerp(Vector(q), max(0.0, (r - p[2]) / (q[2] - p[2])))


# жилы: отрезки по виду спереди (отступ, строка), толщина; по ним рисует краска
VEINS = [((208, 495), (253, 561), 0.4), ((253, 561), (266, 580), 0.6), ((266, 580), (280, 627), 0.7), ((280, 627), (298, 652), 0.5), ((298, 652), (320, 668), 0.0), ((280, 627), (262, 634), 0.4), ((262, 634), (251, 652), 0.2), ((251, 652), (249, 680), -0.1),
         ((280, 627), (283, 646), 0.2), ((283, 646), (279, 667), -0.1), ((298, 652), (306, 694), 0.2), ((306, 694), (322, 734), -0.1), ((180, 508), (203, 578), 0.3), ((203, 578), (205, 608), 0.5),
         ((205, 608), (209, 633), 0.5), ((209, 633), (196, 648), 0.0), ((209, 633), (220, 660), 0.3), ((220, 660), (218, 694), -0.1)]
ARM = ((168, 1618, 494), (160, 1648, 600), (118, 1634, 655), (98, 1628, 720))  # край второй перепонки: по предплечью и дальше к боку
WEBS = [(F2, F1, [(494, (0.0, 1.0)), (530, (0.0, 0.5, 1.0)), (575, (0.0, 0.33, 0.68, 1.0)), (622, (0.0, 0.2, 0.41, 0.7, 1.0)), (664, (0.0, 0.22, 0.42, 0.7, 1.0))],
         [(238, 716), (247, 709), (263, 697), (274, 693), (279, 667), (285, 698), (304, 712), (318, 731), (330, 750), (339, 752)]),  # нижний край: разрывы
        (ARM, F2, [(500, (0.0, 1.0)), (548, (0.0, 0.5, 1.0)), (600, (0.0, 0.5, 1.0)), (645, (0.0, 0.35, 0.7, 1.0))], [(110, 684), (134, 676), (156, 694), (174, 684), (186, 692), (196, 668), (204, 694), (221, 700), (236, 712)])]


FOLD = (ARM, F2, [(502, (0.0, 1.02)), (548, (0.0, 0.5, 1.05)), (600, (0.0, 0.5, 1.06)), (640, (0.0, 0.5, 1.06))], [(112, 672), (156, 678), (196, 660), (243, 700)])  # складка за второй перепонкой: в покое её не видно, крыло раскрылось —
# закрывает просвет у предплечья


def finger(a, f, w, s, group):
    a.group = group
    n = [w, w * 1.0, w * 0.95, w * 0.86]
    for i in range(3):
        p, q = Vector(f[i]), Vector(f[i + 1])
        d = (q - p).normalized()
        H(a, "bone", ring(p, d, n[i] * 1.02, n[i] * 1.02, (0.7, -0.6, 0)) + ring(q, d, n[i + 1] * 0.9, n[i + 1] * 0.9, (0.7, -0.6, 0)), s)
        grad(a, (s * p.x, p.y, p.z), (s * q.x, q.y, q.z))
        H(a, "bone", ring(q - d * 11, d, n[i + 1] * 1.1, n[i + 1] * 1.1, (0.7, -0.6, 0)) + ring(q + d * 3, d, n[i + 1] * 1.17, n[i + 1] * 1.17, (0.7, -0.6, 0)), s)
        grad(a, (s * p.x, p.y, p.z), (s * q.x, q.y, q.z))
    loft(a, "horn", [Vector(f[3]) - Vector((0, 0, 4)), f[4], f[5], f[6]], [w * 0.7, w * 0.78, w * 0.55, 0], [w * 0.7, w * 0.78, w * 0.55, 0], s, (0.7, -0.6, 0))


def webbing(a, s, f, g, rows, rag, sag=9.0, back=0.0):
    """Перепонка между линиями f и g: тонкая гранёная пластина, ряды точек по строкам, снизу рваный край; чуть прогнута назад."""
    def at(x, r):
        p, q = along(f, r), along(g, r)
        k = (x - p.x) / (q.x - p.x)
        return Vector((x, lerp(p.y, q.y, k) + sag * 4 * k * (1 - k) + back, r))
    pts, ids = [], []
    for i, (r, ks) in enumerate(rows):
        ids.append([])
        for j, k in enumerate(ks):
            p = at(lerp(along(f, r).x, along(g, r).x, k), r)
            if 0 < k < 1:
                p.y += 3.5 * (-1) ** (i + j)  # грани чуть в разные стороны: ткань ломаная, не лист
            ids[-1].append(len(pts))
            pts.append(p)
    ids.append(list(range(len(pts), len(pts) + len(rag))))
    pts += [at(x, r) for x, r in rag]
    faces = []
    for p, q in zip(ids, ids[1:]):
        u, v = ([(pts[i].x - pts[row[0]].x) / (pts[row[-1]].x - pts[row[0]].x) for i in row] for row in (p, q))
        i = j = 0
        while i < len(p) - 1 or j < len(q) - 1:
            up = i < len(p) - 1 and (j == len(q) - 1 or u[i + 1] < v[j + 1])
            faces.append([p[i], p[i + 1], q[j]] if up else [p[i], q[j + 1], q[j]])
            i, j = (i + 1, j) if up else (i, j + 1)
    sheet(a, pts, faces, s)


def sheet(a, pts, faces, s):
    """Пластина толщиной 3 точки по треугольникам faces."""
    n = len(pts)
    out = Vector((0.45, 0.85, -0.25)).normalized() * 1.5
    verts = [tuple(p - out) for p in pts] + [tuple(p + out) for p in pts]
    edge = {(f[i], f[(i + 1) % 3]) for f in faces for i in range(3)}
    rim = [e for e in edge if (e[1], e[0]) not in edge]
    solid(a, "web", verts, [list(f) for f in faces] + [[n + i for i in reversed(f)] for f in faces] + [[q, p, n + p, n + q] for p, q in sorted(rim)], s)


def wrist(a, s):
    """Кольцо на сгибе — шестигранная втулка с проёмом, из него растёт коготь; снизу — предплечье крыла."""
    a.group = "WingTip" + ("L" if s > 0 else "R")
    ax = Vector((-0.28, -0.62, -0.72)).normalized()  # куда смотрит проём: вперёд, вверх, к середине
    side = Vector((1, 0, 0.1))
    a0, a1, a2 = WRIST - ax * 24, WRIST - ax * 2, WRIST + ax * 14
    rings = [ring(a0, ax, 28, 25, side), ring(a1, ax, 36, 32, side), ring(a2, ax, 31, 27, side), ring(a2 + ax * 1, ax, 22, 19, side), ring(a2 - ax * 10, ax, 20, 17, side)]
    verts = [p for r in rings for p in r]
    faces = [[6 * i + j, 6 * i + (j + 1) % 6, 6 * i + 6 + (j + 1) % 6, 6 * i + 6 + j] for i in range(4) for j in range(6)] + [list(range(6)), [24 + j for j in range(5, -1, -1)]]
    solid(a, "rim", verts, faces, s)
    loft(a, "horn", [WRIST - ax * 4, (173, 1589, 447), (157, 1562, 436), (129, 1528, 447)], [20, 18, 11.5, 0], [18, 16, 10, 0], s, (0.6, 0.3, 0.7))


def forearm(a, s):
    """Кости крыла от сгиба к локтю и к лопатке: ступени на стыках, перед локтем — малая перепонка к шее."""
    t, side = "L" if s > 0 else "R", (0.8, -0.5, 0)
    p, m, q, e = Vector((180, 1612, 484)), Vector((168, 1632, 556)), Vector((160, 1648, 604)), Vector((92, 1592, 640))
    for group, x, y, w0, w1 in (("WingFore", p, m, 18, 19.5), ("WingFore", m, q + Vector((0, 0, 6)), 21, 20), ("WingArm", q + Vector((0, 0, 6)), e, 18, 23)):
        a.group = group + t
        H(a, "bone", ring(x, y - x, w0, w0 * 0.92, side) + ring(y, y - x, w1, w1 * 0.92, side), s)
        grad(a, (s * x.x, x.y, x.z), (s * y.x, y.y, y.z))
    a.group = "WingArm" + t  # корень кости: сидит глубоко в спине, при любом взмахе не вылезает торцом
    H(a, "bone", ring(e, e - q, 24, 22, side) + ring((44, 1634, 676), (-1, 0.6, 0.5), 24, 22, side), s)
    d = (e - q - Vector((0, 0, 6))).normalized()
    a.group = "WingFore" + t  # локоть: к кости лопатки повёрнут ровной гранью, стык чистый
    H(a, "bone", ring(q + Vector((0, 0, -20)), (0, 0, 1), 24, 22, side) + ring(q + Vector((-1, 1, 2)), (0, 0, 1), 29, 27, side) + ring(q + Vector((-3, 2, 18)), (0, 0, 1), 25, 23, side) + ring(q + Vector((-5, 4, 31)), (0, 0, 1), 12, 11, side)
      + ring(q + Vector((0, 0, 6)) + d * 31, d, 23, 21.5, side), s)
    pts = [Vector(k) for k in ((172, 1608, 494), (152, 1610, 524), (156, 1628, 548), (140, 1614, 560), (148, 1640, 592), (120, 1606, 588), (118, 1612, 622), (94, 1592, 606), (92, 1590, 628))]
    sheet(a, pts, [[0, 2, 1], [1, 2, 3], [2, 4, 3], [3, 4, 5], [4, 6, 5], [5, 6, 7], [6, 8, 7]], s)


def side(a, s):
    t = "L" if s > 0 else "R"
    wrist(a, s)
    finger(a, F1, 17.5, s, "Finger" + t)
    finger(a, F2, 12.8, s, "Finger" + t)
    for args in WEBS:
        a.group = "Finger" + t
        webbing(a, s, *args)
    a.group = "WingFore" + t
    webbing(a, s, *FOLD, back=7.0)
    forearm(a, s)


def wings(a):
    for s in (1, -1):
        side(a, s)


PARTS = (wings,)
