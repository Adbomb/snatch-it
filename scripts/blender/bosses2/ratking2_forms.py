"""Крысиный король (босс 3, D142 п. 8): масштаб, скелет и общие формы для всех частей.

Точки — как у остальных новых боссов: (отступ от середины вида спереди 392, + — левый бок; столбец вида сбоку; строка листа), морда в −y,
земля — строка 1240. Рост с короной 855 точек — 9,8 стада в модели, 15,7 в игре (SIZE; старый король — 15,4).
RIG — подвижные части {часть: (родитель, точка вращения)}, 36 штук; имена частей прежнего короля сохранены там, где часть та же.
Формы: замкнутая деталь по точкам, оболочка по кривым, рукав по сечениям, тело вращения, кант, клок меха, самоцвет.
Зависит от: boss_parts2.py.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boss_parts2 as P  # noqa: E402
from boss_parts2 import H, KIT, V, basis, lerp, recolour  # noqa: E402

KP = 0.0115  # студов в точке листа (в игре — × SIZE)
SIZE = 1.6
MID, GROUND = 1630, 1240  # столбец оси тела и строка земли
KIT.setup(KP, MID, GROUND)
KIT.CFG["YK"] = 1.0
KIT.BUDGET = 12000

RIG = {"Torso": (None, (0, 1625, 800)), "Pelvis": ("Torso", (0, 1625, 815)), "Neck": ("Torso", (0, 1610, 625)), "Head": ("Neck", (0, 1600, 572)),
       "Jaw": ("Head", (0, 1556, 594)), "BrowL": ("Head", (30, 1506, 520)), "BrowR": ("Head", (-30, 1506, 520)),
       "Eyelids": ("Head", (0, 1586, 554)), "EarL": ("Head", (62, 1580, 512)), "EarR": ("Head", (-62, 1580, 512)),
       "Chain": ("Torso", (0, 1525, 668)),
       "PadL": ("Torso", (118, 1645, 640)), "PadR": ("Torso", (-118, 1645, 640)),
       "ArmUpperL": ("Torso", (150, 1650, 665)), "ArmLowerL": ("ArmUpperL", (190, 1655, 770)), "HandL": ("ArmLowerL", (214, 1625, 885)), "FingersL": ("HandL", (212, 1600, 920)),
       "ArmUpperR": ("Torso", (-150, 1650, 665)), "ArmLowerR": ("ArmUpperR", (-192, 1610, 775)), "HandR": ("ArmLowerR", (-233, 1477, 770)),
       "Scepter": ("HandR", (-240, 1424, 768)), "Tassels": ("Scepter", (-248, 1412, 512)),
       "LegUpperL": ("Pelvis", (78, 1625, 925)), "LegLowerL": ("LegUpperL", (102, 1602, 1050)), "FootL": ("LegLowerL", (99, 1640, 1184)),
       "LegUpperR": ("Pelvis", (-78, 1625, 925)), "LegLowerR": ("LegUpperR", (-102, 1602, 1050)), "FootR": ("LegLowerR", (-99, 1640, 1184)),
       "Skirt": ("Pelvis", (0, 1512, 880)), "Cape": ("Torso", (0, 1735, 640)), "Cape2": ("Cape", (0, 1815, 880)), "CapeL": ("Cape", (112, 1790, 880)), "CapeR": ("Cape", (-112, 1790, 880)),
       "Tail1": ("Pelvis", (0, 1700, 945)), "Tail2": ("Tail1", (4, 1775, 1118)), "Tail3": ("Tail2", (118, 1944, 1203))}


def solid(a, key, verts, faces):
    """Замкнутая деталь (можно вогнутую) по точкам листа; возвращает её номер."""
    bm = bmesh.new()
    vs = [bm.verts.new(V(*p)) for p in verts]
    for f in faces:
        f = list(dict.fromkeys(f))
        if len(f) > 2:
            bm.faces.new([vs[i] for i in f])
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    a._add(bm, key, None, None)
    return len(a.parts) - 1


def tint(a, i, key, test):
    """Грани детали i — отдельной деталью краски key точно на месте; test — от середины грани (точка листа) и нормали листа."""
    bm, old, _, group = a.parts[i]
    bm.normal_update()
    cut = [f for f in bm.faces if test(back(f.calc_center_median()), Vector((f.normal.x, f.normal.y, -f.normal.z)))]
    if len(cut) == len(bm.faces):
        a.parts[i] = (bm, key, None, group)
    if len(cut) in (0, len(bm.faces)):
        return
    new = bmesh.new()
    for f in cut:
        new.faces.new([new.verts.new(v.co) for v in f.verts])
    bmesh.ops.delete(bm, geom=cut, context="FACES")
    new.normal_update()
    a.parts.append((new, key, None, group))


def back(p):
    """Точка модели (студы) → точка листа."""
    return Vector((p.x / KP, p.y / KP + MID, GROUND - p.z / KP))


def spline(pts, t):
    """Гладкая кривая через точки (Catmull–Rom); t — от 0 до len − 1."""
    n = len(pts)
    i = min(max(int(math.floor(t)), 0), n - 2)
    f = t - i
    p0, p1, p2, p3 = (Vector(pts[min(max(j, 0), n - 1)]) for j in (i - 1, i, i + 1, i + 2))
    if i == 0:
        p0 = p1 * 2 - p2
    if i == n - 2:
        p3 = p2 * 2 - p1
    return (p1 * 2 + (p2 - p0) * f + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * f * f + (p1 * 3 - p0 - p2 * 3 + p3) * f * f * f) * 0.5


def mirror(half):
    """Половина сечения (от верхней середины до нижней) → всё сечение по кругу. Точки с отступом 0 не двоятся."""
    left = [Vector(p) for p in half]
    return left + [Vector((-p.x, p.y, p.z)) for p in reversed(left) if abs(p.x) > 1e-6]


def loft(a, key, rings, caps=(True, True), tip=None, root=None):
    """Рукав по замкнутым сечениям; tip, root — остриё вместо последнего или первого среза."""
    m = len(rings[0])
    pts = [p for r in rings for p in r]
    faces = [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(len(rings) - 1) for j in range(m)]
    for end, q, on in ((0, root, caps[0]), (len(rings) - 1, tip, caps[1])):
        row = [end * m + j for j in range(m)]
        if q is not None:
            pts.append(Vector(q))
            faces += [[row[j], row[(j + 1) % m], len(pts) - 1] for j in range(m)]
        elif on:
            faces.append(row)
    return solid(a, key, [tuple(p) for p in pts], faces)


def tube(a, key, pts, rads, side, n=7, turn=0.5, caps=(True, True), tip=None):
    """Рукав вдоль ломаной pts: rads — [(полуширина вдоль side, поперёк)] на каждой точке; срезы — поперёк линии."""
    pts = [Vector(p) for p in pts]
    rings, m = [], len(pts) - 1
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, m)] - pts[max(i - 1, 0)]).normalized()
        u = Vector(side)
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        ru, rv = rads[i] if isinstance(rads[i], tuple) else (rads[i], rads[i])
        rings.append([p + u * ru * math.sin(t) + v * rv * math.cos(t) for t in (math.tau * (j + turn) / n for j in range(n))])
    return loft(a, key, rings, caps, tip=tip)


def lathe(a, key, c, axis, prof, n=10, turn=0.5, squash=1.0):
    """Тело вращения: prof — [(радиус, вдоль оси)], концы на оси или закрыты плоско; ось — наружу. squash — сжатие поперёк."""
    axis, u, v = basis(axis)
    c = Vector(c)
    rings = [[c + axis * d + (u * math.cos(t) * squash + v * math.sin(t)) * r for t in (math.tau * (i + turn) / n for i in range(n))] for r, d in prof if r > 1e-6]
    ends = [c + axis * prof[k][1] if prof[k][0] <= 1e-6 else None for k in (0, -1)]
    return loft(a, key, rings, root=ends[0], tip=ends[1])


def sweep(a, key, pts, ws, hs, side, sides=4, caps=(True, True), sharp=False):
    """Брус по точкам: сечение ws × hs (полуразмеры), side — ось ширины (одна на всех или по точкам). sides = 3 — тонкий прут;
    sharp — кончик острый."""
    pts = [Vector(p) for p in pts]
    n, rings = len(pts), []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = Vector(side[i] if isinstance(side, list) else side)
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        cut = {3: ((1, -0.6), (-1, -0.6), (0, 1.1)), 4: ((1, 1), (-1, 1), (-1, -1), (1, -1)), 5: ((1, -1), (1, 0.45), (0, 1), (-1, 0.45), (-1, -1)),
               6: ((1, 0.5), (0.0, 1), (-1, 0.5), (-1, -0.5), (0.0, -1), (1, -0.5))}[sides]
        rings.append([p + u * x * ws[i] + v * y * hs[i] for x, y in cut])
    if sharp:
        return loft(a, key, rings[:-1], caps, tip=pts[-1])
    return loft(a, key, rings, caps)


class Shell:
    """Оболочка по сетке точек: rows[u][v]; at — гладко, flat — на гранях; normal — наружу от точки mid."""

    def __init__(self, rows, mid):
        self.rows, self.mid = [[Vector(p) for p in r] for r in rows], Vector(mid)
        self.nu, self.nv = len(rows) - 1, len(rows[0]) - 1

    def at(self, u, v):
        return spline([spline(r, v) for r in self.rows], u)

    def flat(self, u, v):
        i, j = min(max(int(u), 0), self.nu - 1), min(max(int(v), 0), self.nv - 1)
        q = [self.rows[i + m][j].lerp(self.rows[i + m][j + 1], v - j) for m in (0, 1)]
        return q[0].lerp(q[1], u - i)

    def normal(self, u, v):
        e = 0.08
        d1 = self.flat(min(u + e, self.nu), v) - self.flat(max(u - e, 0), v)
        d2 = self.flat(u, min(v + e, self.nv)) - self.flat(u, max(v - e, 0))
        n = d1.cross(d2).normalized()
        return n if n.dot(self.flat(u, v) - self.mid) > 0 else -n

    def up(self, u, v, h):
        return self.flat(u, v) + self.normal(u, v) * h

    def onto(self, x, r, h=0.0, front=True):
        """Точка оболочки, которая спереди видна в месте (отступ x, строка r), и нормаль в ней; h — подъём."""
        best = None
        for i in range(self.nu * 6 + 1):
            for j in range(self.nv * 6 + 1):
                p = self.flat(i / 6, j / 6)
                if front and p.y > self.mid.y:
                    continue
                d = (p.x - x) ** 2 + (p.z - r) ** 2
                if best is None or d < best[0]:
                    best = (d, i / 6, j / 6)
        n = self.normal(best[1], best[2])
        return Vector((x, self.flat(best[1], best[2]).y, r)) + n * h, n

    def fill(self, a, key, apex):
        """Сплошная деталь: снаружи оболочка, изнутри — веер к точке apex (втрое дешевле плиты; низ виден только в тени)."""
        nu, nv = self.nu + 1, self.nv + 1
        faces = [[i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j] for i in range(nu - 1) for j in range(nv - 1)]
        rim = list(range(nv)) + [i * nv + nv - 1 for i in range(1, nu)] + [(nu - 1) * nv + j for j in range(nv - 2, -1, -1)] + [i * nv for i in range(nu - 2, 0, -1)]
        faces += [[rim[i], rim[(i + 1) % len(rim)], nu * nv] for i in range(len(rim))]
        return solid(a, key, [tuple(p) for r in self.rows for p in r] + [tuple(apex)], faces)

    def build(self, a, key, thick):
        """Плита толщиной thick внутрь."""
        nu, nv = self.nu + 1, self.nv + 1
        k = nu * nv
        pts = [p for r in self.rows for p in r]
        pts += [self.rows[i][j] - self.normal(i, j) * thick for i in range(nu) for j in range(nv)]
        faces = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = [i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j]
                faces += [q, [k + m for m in reversed(q)]]
        for i in range(nu - 1):
            for j in (0, nv - 1):
                faces.append([i * nv + j, (i + 1) * nv + j, k + (i + 1) * nv + j, k + i * nv + j])
        for j in range(nv - 1):
            for i in (0, nu - 1):
                faces.append([i * nv + j, i * nv + j + 1, k + i * nv + j + 1, k + i * nv + j])
        return solid(a, key, [tuple(p) for p in pts], faces)


def edging(a, key, pts, outs, w, h, sink=4.0, closed=False, inward=None, ridge=0.5, slim=False):
    """Кант: лента шириной w вдоль линии pts (наружный край), outs — наружу из плиты; сечение — скос, гребень, скос. inward — точка, к
    которой лежит лента (по умолчанию — середина линии); slim — без верхней площадки: стенка и один скос."""
    pts, outs = [Vector(p) for p in pts], [Vector(o).normalized() for o in outs]
    n = len(pts)
    mid = Vector(inward) if inward is not None else sum(pts, Vector()) / n
    side = []
    for i in range(n):
        p0, p1 = (pts[i - 1], pts[(i + 1) % n]) if closed else (pts[max(i - 1, 0)], pts[min(i + 1, n - 1)])
        e0 = outs[i].cross((pts[i] - p0).normalized()) if (pts[i] - p0).length > 1e-6 else None
        e1 = outs[i].cross((p1 - pts[i]).normalized()) if (p1 - pts[i]).length > 1e-6 else None
        e0, e1 = e0 or e1, e1 or e0
        e = (e0.normalized() + e1.normalized()) / max(0.45, 1 + e0.normalized().dot(e1.normalized()))
        side.append(e)
    if sum(e.dot(mid - p) for e, p in zip(side, pts)) < 0:
        side = [-e for e in side]
    ws = w if isinstance(w, (list, tuple)) else [w] * n
    rings = [[p - o * sink - e * 0.6, p + o * h * 0.7 - e * 0.6, p + e * q * ridge + o * h, p + e * q - o * 1.6] for p, o, e, q in zip(pts, outs, side, ws)]
    if slim:
        rings = [[p - o * sink - e * 0.6, p + e * 1.2 + o * h, p + e * q - o * 1.6] for p, o, e, q in zip(pts, outs, side, ws)]
    if closed:
        m = len(rings[0])
        faces = [[i * m + j, i * m + j + 1, (i + 1) % n * m + j + 1, (i + 1) % n * m + j] for i in range(n) for j in range(m - 1)]
        faces += [[i * m + m - 1, i * m, (i + 1) % n * m, (i + 1) % n * m + m - 1] for i in range(n)]
        return solid(a, key, [tuple(p) for r in rings for p in r], faces)
    return loft(a, key, rings)


def lock(a, key, root, tip, out, w, th, s=1, belly=0.36, sag=0.0, sink=3.0):
    """Клок меха: гранёный клин с ребром по спинке. root, tip — точки листа, out — наружу, w — ширина, th — толщина; belly — где клок шире
    всего; sag — прогиб кончика внутрь, sink — насколько корень утоплен."""
    p, t = Vector(root), Vector(tip)
    n = Vector(out).normalized()
    d = (t - p).normalized()
    n = (n - d * n.dot(d)).normalized()
    u = d.cross(n)
    m = p.lerp(t, belly) + n * sag
    pts = [p - u * w * 0.34 - n * sink, p + u * w * 0.34 - n * sink, p + n * th * 0.45, m - u * w * 0.5 - n * sink * 0.5, m + u * w * 0.5 - n * sink * 0.5, m + n * th, t]
    faces = [[0, 1, 2], [0, 2, 5, 3], [2, 1, 4, 5], [3, 5, 6], [5, 4, 6], [1, 0, 3, 4], [4, 3, 6]]
    LOCKS.append((tuple(V(*(Vector((s, 1, 1)) * p))), tuple(V(*(Vector((s, 1, 1)) * t)))))
    return solid(a, key, [(s * q.x, q.y, q.z) for q in pts], faces)


LOCKS = []  # (корень, кончик) в студах: краска ведёт пряди вдоль клока


def gem(a, key, c, n, outline, h, up=(0, 0, -1), deep=3.0, table=0.0, s=1):
    """Гранёный камень: outline — [(вбок, вверх)] вокруг середины c; h — высота огранки; table — доля плоской площадки сверху."""
    c = Vector(c)
    n, y, x = basis(n, up)
    ring = [c + x * i + y * j for i, j in outline]
    m = len(ring)
    faces = [list(range(m))]
    if deep > 3:  # с боковыми стенками; мелкий камень сидит в поверхности без них
        pts, k = [p - n * deep for p in ring] + ring, m
        faces += [[j, (j + 1) % m, m + (j + 1) % m, m + j] for j in range(m)]
    else:
        pts, k = [p - n * min(deep, 1.5) for p in ring], 0
    if table:
        pts += [c + (p - c) * table + n * h for p in ring]
        faces += [[k + j, k + (j + 1) % m, k + m + (j + 1) % m, k + m + j] for j in range(m)] + [[k + m + j for j in range(m)]]
    else:
        pts.append(c + n * h + y * max(j for _, j in outline) * 0.3)  # вершина выше середины: рёбра не сходятся крестом
        faces += [[k + j, k + (j + 1) % m, k + m] for j in range(m)]
    return solid(a, key, [(s * p.x, p.y, p.z) for p in pts], faces)


def setting(a, key, o, out, ring, t, sink=4.0, inner=0.62, s=1, up=(0, 0, -1), field=None):
    """Оправа: рамка со скосом по контуру ring [(вбок, вверх)] вокруг точки o, t — высота; field — краска дна (под камень или герб)."""
    out, y, x = basis(out, up)
    m = len(ring)

    def at(i, j, k, d):
        p = Vector(o) + x * i * k + y * j * k + out * d
        return (s * p.x, p.y, p.z)
    pts = [at(i, j, k, d) for k, d in ((1.0, -sink), (1.0, t * 0.4), ((1 + inner) / 2, t), (inner, t * 0.1)) for i, j in ring]
    n = solid(a, key, pts, [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(3) for j in range(m)] + [list(range(m)), [3 * m + j for j in range(m)]])
    if field:
        q = Vector((s * out.x, out.y, out.z))
        o = Vector((s * o[0], o[1], o[2]))
        tint(a, n, field, lambda p, v: v.dot(q) > 0.97 and (p - o).dot(q) < t * 0.2)
    return n


def stud(a, key, p, n, r, h, sides=6, s=1):
    """Заклёпка: низкая гранёная пирамидка."""
    p = Vector(p)
    n, u, v = basis(n)
    ring = [u * math.cos(t) + v * math.sin(t) for t in (math.tau * (i + 0.5) / sides for i in range(sides))]
    H(a, key, [tuple(p + e * r - n * 1.5) for e in ring] + [tuple(p + n * h)], s)


__all__ = ["GROUND", "H", "KIT", "KP", "LOCKS", "MID", "P", "RIG", "SIZE", "Shell", "V", "back", "basis", "edging", "gem", "lathe", "lerp", "lock", "loft", "mirror", "recolour", "setting", "solid",
           "spline", "stud", "sweep", "tint", "tube"]
