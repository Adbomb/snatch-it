"""Сфинкс (босс 4, D142): общие формы для всех частей и скелет.

Точки — в пикселях листа, как у всех новых боссов: (отступ от середины вида спереди 392, + — левый бок; столбец вида сбоку; строка листа);
морда в −y, земля — строка 1068. RIG — подвижные части: {часть: (родитель, точка вращения)}, 36 штук — предел владельца. Имена 27 частей
прежнего Сфинкса сохранены; новые — Pelvis, Neck, Pendant, WingL/R, WingTipL/R, BHockL/R (плюсна).
Зависит от: boss_parts2.py, sphinx2_paint.py (масштаб KP).
"""

import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import H, M, SIDES, V, lerp, recolour  # noqa: E402,F401

import sphinx2_paint  # noqa: E402,F401  (масштаб листа)


def _pair(name, parent, p):
    return {name + t: (parent + t if parent.endswith("_") else parent, (s * p[0], p[1], p[2])) for t, s in SIDES}


RIG = {"Torso": (None, (0, 1540, 800)), "Pelvis": ("Torso", (0, 1640, 850)), "Neck": ("Torso", (0, 1470, 730)), "Head": ("Neck", (0, 1450, 640)),
       "Jaw": ("Head", (0, 1422, 650)), "Pendant": ("Torso", (0, 1396, 796)),
       **_pair("Brow", "Head", (33, 1376, 590)), **_pair("Eyelid", "Head", (26.3, 1382.1, 599)), **_pair("Ear", "Head", (64, 1428, 604)), **_pair("Nemes", "Head", (84, 1448, 662)),
       **{"FUpper" + t: ("Torso", (s * 118, 1512, 770)) for t, s in SIDES}, **{"FLower" + t: ("FUpper" + t, (s * 116, 1520, 884)) for t, s in SIDES},
       **{"FPaw" + t: ("FLower" + t, (s * 113, 1470, 1010)) for t, s in SIDES}, **{"BUpper" + t: ("Pelvis", (s * 72, 1700, 868)) for t, s in SIDES},
       **{"BLower" + t: ("BUpper" + t, (s * 74, 1655, 962)) for t, s in SIDES}, **{"BHock" + t: ("BLower" + t, (s * 72, 1732, 974)) for t, s in SIDES}, **{"BPaw" + t: ("BHock" + t, (s * 74, 1706, 1044)) for t, s in SIDES},
       **{"Wing" + t: ("Torso", (s * 62, 1580, 692)) for t, s in SIDES}, **{"WingTip" + t: ("Wing" + t, (s * 175.2, 1612, 500)) for t, s in SIDES},
       "Tail1": ("Pelvis", (0, 1754, 858)), "Tail2": ("Tail1", (4, 1779, 912)), "Tail3": ("Tail2", (40, 1840, 992)), "Tassel": ("Tail3", (142, 1918, 1005))}


def skin(a, verts, faces, s=1, inside=None, flat=0.004):
    """Деталь по точкам и граням разной краски: faces — [(номера точек, краска)]. inside — точка внутри: у незамкнутой оболочки
    нормали смотрят от неё. Плоские соседние грани одной краски сливаются."""
    bm = bmesh.new()
    vs = [bm.verts.new(V(s * p[0], p[1], p[2])) for p in verts]
    keys, tag = [], bm.faces.layers.int.new("key")
    for ids, key in faces:
        ids = [i for k, i in enumerate(ids) if i not in ids[:k]]
        if len(ids) < 3:
            continue
        if key not in keys:
            keys.append(key)
        bm.faces.new([vs[i] for i in ids])[tag] = keys.index(key)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if inside is not None:
        c = V(s * inside[0], inside[1], inside[2])
        if sum(f.normal.dot(f.calc_center_median() - c) * f.calc_area() for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    bm.normal_update()
    for k, key in enumerate(keys):
        new, seen = bmesh.new(), {}
        for f in bm.faces:
            if f[tag] == k:
                q = [seen[v] if v in seen else seen.setdefault(v, new.verts.new(v.co)) for v in f.verts]
                new.faces.new(q)
        new.normal_update()
        bmesh.ops.dissolve_limit(new, angle_limit=flat, verts=new.verts, edges=new.edges)
        new.normal_update()
        a.parts.append((new, key, None, a.group))
    bm.free()


def stack(a, at, rings, cap, s=1, base=None):
    """Ступени по контурам: rings — [(точки (u, v), высота, краска до следующего)], последний контур закрывает cap = (краска, высота середины
    или None, середина). at(u, v, h) — точка листа. base — краска дна."""
    n, verts, faces = len(rings[0][0]), [], []
    for pts, h, _ in rings:
        verts += [at(u, v, h) for u, v in pts]
    for k in range(len(rings) - 1):
        faces += [((k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i), rings[k][2]) for i in range(n)]
    last = (len(rings) - 1) * n
    if cap[1] is None:
        faces.append((tuple(range(last, last + n)), cap[0]))
    else:
        verts.append(at(*cap[2], cap[1]))
        faces += [((last + i, last + (i + 1) % n, len(verts) - 1), cap[0]) for i in range(n)]
    faces.append((tuple(range(n)), base or rings[0][2]))
    skin(a, verts, faces, s)


def scaled(pts, k, c=None):
    """Контур, сжатый к своей середине."""
    c = c or (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    return [(c[0] + (u - c[0]) * k, c[1] + (v - c[1]) * k) for u, v in pts]


def inset(pts, d):
    """Контур, сдвинутый внутрь на d точек."""
    n, res = len(pts), []
    p = [Vector((u, v)) for u, v in pts]
    c = sum(p, Vector((0, 0))) / n
    for i in range(n):
        e0, e1 = (p[i] - p[i - 1]).normalized(), (p[(i + 1) % n] - p[i]).normalized()
        n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        if n0.dot(c - p[i]) < 0:
            n0, n1 = -n0, -n1
        q = p[i] + (n0 + n1) * (d / max(0.35, 1 + n0.dot(n1)))
        res.append((q.x, q.y))
    return res


def normals(g, mid):
    """Нормали сетки точек g[i][j] (наружу от mid)."""
    nr, nc, res = len(g), len(g[0]), []
    for i in range(nr):
        row = []
        for j in range(nc):
            d1 = g[min(i + 1, nr - 1)][j] - g[max(i - 1, 0)][j]
            d2 = g[i][min(j + 1, nc - 1)] - g[i][max(j - 1, 0)]
            n = d1.cross(d2)
            n = n.normalized() if n.length > 1e-6 else Vector((0, -1, 0))
            row.append(n if n.dot(g[i][j] - Vector(mid)) > 0 else -n)
        res.append(row)
    return res


def relief(a, grid, key, cells, t, mid, s=1, wall=None, tint=None, into=None, lies=0):
    """Плита по сетке точек с утопленными ячейками: cells — {(i, j): (краска, глубина)}; t — толщина внутрь; wall — краска торцов;
    tint — {(i, j): краска} для неутопленных; into — своё направление толщины вместо нормали; lies — сколько первых столбцов лежат на теле вплотную: изнанки у них нет."""
    g = [[Vector(p) for p in row] for row in grid]
    nr, nc, nn = len(g), len(g[0]), normals([[Vector(p) for p in row] for row in grid], mid)
    verts = [tuple(p) for row in g for p in row]
    verts += [tuple(g[i][j] + (Vector(into) if into else nn[i][j] * -t)) for i in range(nr) for j in range(nc)]
    k, faces, wall, tint = nr * nc, [], wall or key, tint or {}
    at = lambda i, j: i * nc + j  # noqa: E731
    for i in range(nr - 1):
        for j in range(nc - 1):
            q = (at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j))
            if j >= lies:
                faces.append((tuple(k + m for m in q), wall))
            if (i, j) not in cells:
                faces.append((q, tint.get((i, j), key)))
                continue
            inner, depth = cells[i, j]
            b = len(verts)
            c = sum((Vector(verts[m]) for m in q), Vector()) / 4
            verts += [tuple(Vector(verts[m]).lerp(c, 0.05) - nn[m // nc][m % nc] * depth) for m in q]
            faces += [((q[m], q[(m + 1) % 4], b + (m + 1) % 4, b + m), key) for m in range(4)] + [((b, b + 1, b + 2, b + 3), inner)]
    ring = [at(0, j) for j in range(nc)] + [at(i, nc - 1) for i in range(1, nr)] + [at(nr - 1, j) for j in range(nc - 2, -1, -1)] + [at(i, 0) for i in range(nr - 2, 0, -1)]
    faces += [((p, q, k + q, k + p), wall) for p, q in zip(ring, ring[1:] + ring[:1])]
    skin(a, verts, faces, s, inside=(0, 1500, 800) if lies else None)
    return nn


def loft(a, key, rings, s=1, inside=None, caps=True, close=True):
    """Гранёная оболочка по сечениям (списки точек одинаковой длины)."""
    n, m = len(rings), len(rings[0])
    faces = [((i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j), key) for i in range(n - 1) for j in range(m if close else m - 1)]
    if caps:
        faces += [(tuple(range(m)), key), (tuple((n - 1) * m + j for j in range(m)), key)]
    skin(a, [p for r in rings for p in r], faces, s, inside)


def slabs(a, key, at, pts, h, cut=2.0, s=1, back=None):
    """Плоский блок по контуру pts с фаской с обеих сторон: h — половина толщины, at(u, v, h) — точка листа."""
    low = inset(pts, cut)
    stack(a, at, [(low, -h, key), (pts, -h + cut, key), (pts, h - cut, key), (low, h, key)], (key, None, None), s, back)


def curve(rows, x):
    """Ломаная по опорным точкам [(x, …)]: значения в x."""
    for p, q in zip(rows, rows[1:]):
        if x <= q[0]:
            k = (x - p[0]) / (q[0] - p[0])
            return [lerp(u, v, k) for u, v in zip(p[1:], q[1:])]
    return list(rows[-1][1:])
