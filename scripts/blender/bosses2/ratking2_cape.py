"""Крысиный король (босс 3 King Squeak, D142 п. 8): плащ и две цепи на спине. В игре нет.

По листу владельца: красный плащ с глубокими складками, к низу лиловый, рваный, с дырами; по бокам золотая кайма, внизу острые углы с ромбами,
поперёк спины две золотые цепи. Четыре части: верх (с цепями), середина низа и два боковых полотнища — каждое качается само.
Нижние полотнища заходят под верхнее, боковые — под среднее: при взмахе щелей нет.
Зависит от: ratking2_forms.py, ratking2_paint.py.
"""

import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratking2_forms import H, gem, setting, solid, sweep  # noqa: E402

ROWS = (602, 700, 790, 880, 950, 1015, 1080, 1130)
MIDDLE = (1732, 1751, 1777, 1811, 1840, 1867, 1897, 1919)  # столбец середины плаща по строкам
SIDE = (1722, 1742, 1749, 1762, 1778, 1794, 1808, 1820)  # столбец края
WIDE = (88, 110, 130, 156, 178, 200, 220, 235)  # полуширина
DEEP = (0, 5, 12, 20, 26, 31, 35, 35)  # глубина складок
#        место по ширине (−1 … 1), складка: + наружу, − внутрь
FOLD = ((-1, 0.0), (-0.86, 0.3), (-0.72, -0.6), (-0.56, 0.9), (-0.42, -0.85), (-0.28, 0.45), (-0.14, -0.55), (0.05, 1), (0.23, -0.95), (0.38, 0.5), (0.53, -0.8), (0.7, 0.8), (0.85, -0.35), (1, 0.0))
HEM = (1122, 1102, 1078, 1084, 1026, 1092, 1040, 1082, 1036, 1058, 1022, 1090, 1100, 1122)  # строка низа по складкам
JAG = (0, 0, 16, -20, 22, -10, 8, 26, -18, 12, -20, 0, 0)  # зубец посередине между складками
THICK = 5.5


def on(u, r, h=0.0):
    """Точка наружной стороны плаща: место по ширине u, строка r."""
    w, m, s, d = (float(np.interp(r, ROWS, q)) for q in (WIDE, MIDDLE, SIDE, DEEP))
    k = abs(u) ** 2.2
    f = float(np.interp(u, [q for q, _ in FOLD], [q for _, q in FOLD]))
    e = 6 * abs(u) ** 8 * math.sin((r - 700) / 48 + (1.1 if u > 0 else 0))  # край не по линейке, а волной
    return Vector((u * w + math.copysign(e, u), m * (1 - k) + s * k + d * f + h, r))


def split(a, i, key, start):
    """Грани, все вершины которых не раньше start, — отдельной деталью краски key: изнанка плаща."""
    bm, old, _, group = a.parts[i]
    bm.verts.index_update()
    cut = [f for f in bm.faces if all(v.index >= start for v in f.verts)]
    new = bmesh.new()
    for f in cut:
        new.faces.new([new.verts.new(v.co) for v in f.verts])
    bmesh.ops.delete(bm, geom=cut, context="FACES")
    new.normal_update()
    a.parts.append((new, key, None, group))


def cloth(a, grid, jag=None, holes=(), open_top=False):
    """Полотнище: grid[строка][складка] — наружная сторона; jag — зубцы низа по промежуткам, holes — дыры (строка, промежуток)."""
    nu, nv = len(grid), len(grid[0])
    top = [p for r in grid for p in r]
    faces, mids, walls = [], {}, []
    if jag:
        for j, q in enumerate(jag):
            if q and (nu - 2, j) not in holes:  # под дырой край ровный: зубцу не за что держаться
                p = (grid[-1][j] + grid[-1][j + 1]) / 2
                mids[j] = len(top)
                top.append(Vector((p.x, p.y, p.z + q)))
    for i in range(nu - 1):
        for j in range(nv - 1):
            c = [i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j]
            if (i, j) in holes:
                p = [top[k] for k in c]
                d = []
                for x, y in ((0.55, 0.12), (0.74, 0.5), (0.42, 0.9), (0.22, 0.42)):
                    d.append(len(top))
                    top.append(p[0].lerp(p[1], x).lerp(p[3].lerp(p[2], x), y))
                for k in range(4):
                    faces += [[c[k], c[(k + 1) % 4], d[k]], [c[(k + 1) % 4], d[(k + 1) % 4], d[k]]]
                    walls.append((d[(k + 1) % 4], d[k]))
            elif i == nu - 2 and j in mids:
                faces += [[c[0], mids[j], c[3]], [c[0], c[1], mids[j]], [c[1], c[2], mids[j]]]
            else:
                faces.append(c)
    k = len(top)
    low = []
    for j in range(nv - 1):
        low += [(nu - 1) * nv + j] + ([mids[j]] if j in mids else [])
    low.append(nu * nv - 1)
    edge = list(range(nv)) + [i * nv + nv - 1 for i in range(1, nu - 1)] + low[::-1] + [i * nv for i in range(nu - 2, 0, -1)]
    walls += [(edge[i], edge[(i + 1) % len(edge)]) for i in range(len(edge))]
    faces += [[k + q for q in reversed(f)] for f in faces] + [[p, q, k + q, k + p] for p, q in walls]
    i = solid(a, "cape", [tuple(p) for p in top] + [(p.x * 0.985, p.y - THICK, p.z) for p in top], faces)
    split(a, i, "capeD", k)


def hem(j):
    """Точки складки j от верха нижнего полотнища до края."""
    u = FOLD[j][0]
    return [on(u, 880 + (HEM[j] - 880) * k) for k in (0, 0.36, 0.72, 1)]


def panel(a, name, cols, tuck, holes=()):
    """Нижнее полотнище: складки cols, tuck — заход под соседа (место, глубина) у первой и последней складки."""
    a.group = name
    lines, places = [[p.copy() for p in hem(j)] for j in cols], [FOLD[j][0] for j in cols]
    jag = [JAG[j] for j in cols[:-1]]
    for end, u in tuck:
        base = [on(u, p.z, -11) for p in lines[end]]
        base[-1].z -= 10
        lines.insert(0 if end == 0 else len(lines), base)
        places.insert(0 if end == 0 else len(places), u)
        jag.insert(0 if end == 0 else len(jag), 0)
    head = [on(u, 852 if name == "Cape2" else 848, -10 if name == "Cape2" else -13) for u in places]  # верх спрятан под верхним полотнищем
    grid = [head] + [[line[i] for line in lines] for i in range(4)]
    cloth(a, grid, jag, holes)


def border(a, s):
    """Кайма: вдоль края и по низу до первой рваной складки; угол острый."""
    a.group = "Cape"
    side = (1, 0, 0)

    def at(u, r):
        return on(s * u, r, -THICK / 2)
    sweep(a, "goldH", [at(1, r) for r in (640, 700, 790, 881)], [4, 4.2, 4.5, 4.8], [5.5] * 4, side, 4, caps=(False, False))
    p = at(0.955, 846)
    gem(a, "goldH", p + Vector((0, 1, 0)), (s * 0.25, 1, -0.1), [(0, 25), (12, 0), (0, -25), (-12, 0)], 8)
    a.group = "Cape" + ("L" if s > 0 else "R")
    order = (13, 12, 11) if s > 0 else (0, 1, 2)
    down = [p + Vector((0, -THICK / 2, 0)) for p in hem(order[0])]
    under = [hem(j)[-1] + Vector((0, -THICK / 2, 0)) for j in order[1:]]
    line = [down[0] - Vector((0, 0, 1))] + down[1:3] + [down[3] + Vector((s * 3, 0, 6))] + under
    sweep(a, "goldH", line, [4.8, 5, 5.4, 7, 6, 5.4], [5.5] * 6, [side] * 3 + [(s * 0.75, 0, 0.75)] + [(0, 0, 1)] * 2, 4)
    q = on(s * 0.87, 1066, 1)
    setting(a, "goldH", q, (s * 0.42, 1, -0.28), [(0, 29), (17, 0), (0, -29), (-17, 0)], 5, sink=9, inner=0.58, field="cape")
    gem(a, "goldH", q, (s * 0.42, 1, -0.28), [(0, 11), (6.5, 0), (0, -11), (-6.5, 0)], 4, deep=2)


def links(a, line, step):
    """Цепь по линии: плоские звенья и звенья ребром по очереди."""
    pts, dist = [line(i / 200) for i in range(201)], [0.0]
    for p, q in zip(pts, pts[1:]):
        dist.append(dist[-1] + (q - p).length)
    n = max(3, round(dist[-1] / step) // 2 * 2 + 1)
    for i in range(n):
        k = float(np.interp(dist[-1] * (i + 0.5) / n, dist, range(201)))
        p, d = line(k / 200), (line(min(1, k / 200 + 0.01)) - line(max(0, k / 200 - 0.01))).normalized()
        o = Vector((p.x / 420, 1, -0.12))
        o = (o - d * o.dot(d)).normalized()
        e = d.cross(o)
        w = dist[-1] / n
        if i % 2:  # ребром: гранёный брусок
            H(a, "gold", [tuple(p + d * x + o * y + e * z) for x, y, z in ((-w * 0.62, 0, 4), (w * 0.62, 0, 4), (-w * 0.62, 0, -4), (w * 0.62, 0, -4), (-w * 0.46, 9, 0), (w * 0.46, 9, 0))])
            continue
        rows = []
        for x, z in ((0.86, 0), (0.52, 0.48), (-0.52, 0.48), (-0.86, 0), (-0.52, -0.48), (0.52, -0.48)):
            c = p + (d * x + e * z) * w * 0.92 + o * 1.5
            v = (d * x * 0.6 + e * z).normalized()
            rows.append([c + v * 5.4 - o * 2.5, c + o * 7, c - v * 5.4 - o * 2.5])
        solid(a, "goldH", [tuple(v) for r in rows for v in r], [[m * 3 + j, m * 3 + (j + 1) % 3, (m + 1) % 6 * 3 + (j + 1) % 3, (m + 1) % 6 * 3 + j] for m in range(6) for j in range(3)])


def chains(a):
    a.group = "Cape"

    def back(x, r):  # по гребням складок
        w, m, s, d = (float(np.interp(r, ROWS, q)) for q in (WIDE, MIDDLE, SIDE, DEEP))
        k = min(1, abs(x) / w) ** 2.2
        return Vector((x, m * (1 - k) + s * k + d * 0.8 + 4, r))
    links(a, lambda t: back(-106 + 212 * t, 712 - 50 * abs(2 * t - 1) ** 1.9), 29)
    links(a, lambda t: back(-math.sin(math.pi * (0.5 - t)) * 103, 662 + 130 * math.cos(math.pi * (0.5 - t)) ** 0.8), 29)


def cape(a):
    a.group = "Cape"
    cloth(a, [[on(u, r) for u, _ in FOLD] for r in (602, 700, 790, 880)])
    panel(a, "Cape2", range(4, 11), (), {(3, 1), (3, 4)})
    panel(a, "CapeR", range(0, 5), ((-1, -0.32),), {(3, 2)})
    panel(a, "CapeL", range(10, 14), ((0, 0.42),), {(3, 1)})
    for s in (1, -1):
        border(a, s)
    chains(a)


PARTS = (cape,)
