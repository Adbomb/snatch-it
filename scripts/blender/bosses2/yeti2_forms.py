"""Йети (босс 5, D142): общие формы — оболочки по кривым, клок меха, лезвие меха, каменная плита, рог — и скелет RIG.

Точки — в точках листа: (отступ от середины вида спереди 428, + — левый бок; столбец вида сбоку; строка), морда в −y, земля — строка 1055.
Каждая деталь — цельный замкнутый меш (_add); META помнит, чем она нарисована: ось клока, тон, сторона. По META краски (yeti2_paint.py)
кладут пряди вдоль клока, свет на края плит и прожилки во льду.
Мех — ярусы крупных гранёных клоков (clump): ребро по середине, утолщённый острый конец висит над нижним ярусом, под ним щель.
Зависит от: boss_parts2.py (KIT, V).
"""

import math
import os
import random
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import KIT, S, V, basis, lerp  # noqa: E402,F401

KP = 0.0172  # студов в точке листа: рост 607 точек — 10,4 стада
CY, GROUND = 1560, 1055
KIT.setup(KP, CY, GROUND)
KIT.CFG["YK"] = 1.0
KIT.BUDGET = 10000
SIZE = 2.4  # во сколько раз крупнее в игре: рост 25 стадов, старый Йети с глыбой — 24,7, по рога — 22,3

RIG = {"Torso": (None, (0, 1590, 780)), "Pelvis": ("Torso", (0, 1600, 800)), "Neck": ("Torso", (0, 1490, 600)), "Head": ("Neck", (0, 1430, 600)),
       "Jaw": ("Head", (0, 1386, 640)), "Beard": ("Jaw", (0, 1354, 694)), "BrowL": ("Head", (30, 1358, 588)), "BrowR": ("Head", (-30, 1358, 588)),
       "LidL": ("Head", (28, 1357, 592)), "LidR": ("Head", (-28, 1357, 592)), "EarL": ("Head", (63, 1408, 594)), "EarR": ("Head", (-63, 1408, 594)),
       "ArmUpperL": ("Torso", (140, 1545, 626)), "ArmLowerL": ("ArmUpperL", (186, 1572, 756)), "HandL": ("ArmLowerL", (206, 1478, 872)),
       "FingersL": ("HandL", (232, 1452, 938)), "ThumbL": ("HandL", (178, 1446, 880)),
       "ArmUpperR": ("Torso", (-140, 1545, 626)), "ArmLowerR": ("ArmUpperR", (-186, 1572, 756)), "HandR": ("ArmLowerR", (-206, 1478, 872)),
       "FingersR": ("HandR", (-232, 1452, 938)), "ThumbR": ("HandR", (-178, 1446, 880)),
       "LegUpperL": ("Pelvis", (72, 1630, 822)), "LegLowerL": ("LegUpperL", (104, 1610, 922)), "FootL": ("LegLowerL", (108, 1645, 1008)),
       "LegUpperR": ("Pelvis", (-72, 1630, 822)), "LegLowerR": ("LegUpperR", (-104, 1610, 922)), "FootR": ("LegLowerR", (-108, 1645, 1008)),
       "SkirtF": ("Pelvis", (0, 1500, 812)), "TailA": ("Pelvis", (0, 1690, 790)), "TailB": ("TailA", (0, 1716, 850))}
META = {}  # номер детали → {"kind": …, свои числа краски}
RND = random.Random(5)


def reset():
    META.clear()
    RND.seed(5)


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


def solid(a, key, verts, faces, **meta):
    """Цельная замкнутая деталь по точкам листа; meta — для красок."""
    bm = bmesh.new()
    vs = [bm.verts.new(V(*p)) for p in verts]
    for f in faces:
        f = list(dict.fromkeys(f))
        if len(f) > 2:
            bm.faces.new([vs[i] for i in f])
    a._add(bm, key, None, None)
    META[len(a.parts) - 1] = {"kind": key, "tone": RND.random(), **meta}
    return len(a.parts) - 1


def block(a, key, pts, s=1, both=False, **meta):
    """Гранёный выпуклый блок; both — на обе стороны одной деталью."""
    q = [V(k * x, c, r) for x, c, r in pts for k in ((1, -1) if both else (s,))]
    KIT.hull(a, key, q)
    META[len(a.parts) - 1] = {"kind": key, "tone": RND.random(), **meta}
    return len(a.parts) - 1


def flip(p, s):
    return Vector((p[0] * s, p[1], p[2]))


class Shell:
    """Оболочка по сетке кривых: rows[i] — кривая поперёк; at(v, u): v — вдоль роста шерсти, u — поперёк. mid(v) — точка внутри, от неё наружу."""

    def __init__(self, rows, mid):
        self.rows, self.mid = rows, mid
        self.nv, self.nu = len(rows) - 1, len(rows[0]) - 1

    def at(self, v, u, s=1):
        k = -1 if u < 0 else 1  # парная оболочка: за серединой — зеркало
        p = spline([spline(r, abs(u)) for r in self.rows], v)
        return Vector((p.x * k * s, p.y, p.z))

    def normal(self, v, u, s=1):
        e = 0.05
        v = min(max(v, e), self.nv - e)
        d1 = self.at(v + e, u, s) - self.at(v - e, u, s)
        if abs(u) < e:  # середина спины: поперечный ход — чистый отступ
            d2 = Vector((1, 0, 0))
        else:
            d2 = self.at(v, u + e, s) - self.at(v, u - e, s)
        n = d1.cross(d2).normalized()
        m = self.mid(v)
        return n if n.dot(self.at(v, u, s) - Vector((m[0] * s, m[1], m[2]))) > 0 else -n


class Rings:
    """Оболочка по кольцам — плечо, рука: rows — (строка, середина x, середина столбца, полуширина x, полуширина столбца); v — номер кольца
    (дробный), u — угол вокруг (0 — наружу, 90 — вперёд). n — «квадратность» кольца."""

    def __init__(self, rows, n=2.25):
        self.rows, self.n = rows, n

    def at(self, v, u, s=1, k=1.0):
        q = [spline([(r[i], r[j], 0) for r in self.rows], v) for i, j in ((0, 1), (2, 3), (4, 4))]
        row, x, c, rx, rc = q[0].x, q[0].y, q[1].x, q[1].y, q[2].x
        g, h = math.cos(math.radians(u)), math.sin(math.radians(u))
        e = 2 / self.n
        return Vector((s * (x + abs(g) ** e * rx * k * (1 if g > 0 else -1)), c - abs(h) ** e * rc * k * (1 if h > 0 else -1), row))

    def normal(self, v, u, s=1):
        v = min(max(v, 0.06), len(self.rows) - 1.06)
        n = (self.at(v, u + 4) - self.at(v, u - 4)).cross(self.at(v + 0.05, u) - self.at(v - 0.05, u)).normalized()
        mid = spline([(r[1], r[2], r[0]) for r in self.rows], v)
        n = n if n.dot(self.at(v, u) - mid) > 0 else -n
        return Vector((n.x * s, n.y, n.z))

    def find(self, row):
        """Номер кольца на строке row."""
        r = [q[0] for q in self.rows]
        i = max(k for k in range(len(r) - 1) if r[k] <= row or k == 0)
        return i + (row - r[i]) / (r[i + 1] - r[i])


# ── клок ──────────────────────────────────────────────────────────────────────────────────────────────────────────────


def clump(a, key, F, w=1.0, m=0.45, th=5.0, lip=3.0, rise=5.0, deep=4.0, skew=0.0, slant=0.0, sink=3.0, ridge=0.0, w0=0.85, leaf=0.0, **meta):
    """Клок меха. F(t, s, h) — точка листа: t — вдоль (0 корень … 1 остриё), s — поперёк (−1 … 1), h — над телом.
    От самого широкого места m до острия — две чистые плоскости с ребром посередине, корень прячется под верхним ярусом.
    th — высота ребра, lip — края, rise — кончика, deep — толщина свеса, skew — увод острия, slant — перекос плеч, ridge — увод ребра,
    leaf — ширина на полпути к острию (больше 0,48 — край выпуклый, 0 — прямой)."""
    pts = [F(0, -w0 * w, -sink), F(0, 0, th * 0.35 - max(0, sink - 1.5)), F(0, w0 * w, -sink), F(m - slant, -w, lip), F(m, ridge, th), F(m + slant, w, lip), F(1, skew, rise)]
    low = [F(m - slant, -w * 0.86, lip - deep), F(m + slant, w * 0.86, lip - deep), F(0.9, skew, rise - deep * 0.75)]  # изнанка: слева, справа, остриё
    along = [0, 0, 0, m, m, m, 1, m, m, 1]
    if leaf:
        k = 0.48  # точка края лежит в плоскости (ребро, край, остриё) — излома нет
        mid = [pts[6] + (pts[4] - pts[6]) * k + (pts[j] - pts[4]) * leaf for j in (3, 5)]
        pts += low + mid + [mid[0] + (low[0] - pts[3]) * 0.9, mid[1] + (low[1] - pts[5]) * 0.9]
        along += [1 - (1 - m) * k] * 4
        top = [[0, 1, 4, 3], [1, 2, 5, 4], [3, 4, 6, 10], [4, 5, 11, 6]]
        edge = [[3, 10, 12, 7], [10, 6, 9, 12], [11, 5, 8, 13], [6, 11, 13, 9], [7, 12, 13, 8], [12, 9, 13]]
    else:
        pts += low
        top = [[0, 1, 4, 3], [1, 2, 5, 4], [3, 4, 6], [4, 5, 6]]
        edge = [[3, 6, 9, 7], [6, 5, 8, 9], [7, 9, 8]]
    edge += [[0, 3, 7], [2, 8, 5], [0, 7, 8, 2], [0, 2, 1]]
    prof = [(0.0, w0), (m, 1.0)] + ([(1 - (1 - m) * 0.48, leaf)] if leaf else []) + [(1.0, 0.0)]
    side = (pts[5] - pts[3]).normalized()
    wide = (pts[5] - pts[3]).length / 2
    return solid(a, key, [tuple(p) for p in pts], top + edge, root=tuple(pts[1]), tip=tuple(pts[6]), side=tuple(side), prof=[(q, k * wide) for q, k in prof], top=len(top), clump=True, along=along,
                 points=[tuple(p) for p in pts], **meta)


def on(shell, v0, v1, u, wu, s=1, du=0.0):
    """Клок лежит на оболочке: от v0 до v1, середина u, полуширина wu (в единицах u); du — увод вдоль."""
    def F(t, k, h):
        v, q = lerp(v0, v1, t), u + du * t + wu * k
        return shell.at(v, q, s) + shell.normal(v, q, s) * h
    return F


def blade(root, tip, out, w, bow=0.0, s=1, arch=0.0, wrap=0.0):
    """Клок без опоры: от корня к острию (точки листа), out — куда смотрит ребро, w — полуширина в точках, bow — прогиб наружу,
    arch — прогиб вбок (кончик клонится), wrap — края загнуты к телу."""
    r, t = flip(root, s), flip(tip, s)
    d = (t - r).normalized()
    n = flip(out, s)
    n = (n - d * n.dot(d)).normalized()
    e = d.cross(n) * s

    def F(k, q, h):
        return r.lerp(t, k) + e * (q * w + arch * 4 * k * (1 - k)) + n * (h + bow * 4 * k * (1 - k) - wrap * q * q)
    return F


# ── камень и лёд ──────────────────────────────────────────────────────────────────────────────────────────────────────


def plate(a, key, pts, h, slope=3.0, deep=6.0, s=1, bump=0.0, bevel=0.0, **meta):
    """Каменная плита: pts — [(точка, нормаль)] контура на теле; лицо плоское (гранёный камень), поднято на h, бока скошены на slope;
    bump — лицо горкой: середина выше; bevel — вторая, пологая фаска по краю."""
    p = [flip(q, s) for q, _ in pts]
    n = sum((flip(o, s) for _, o in pts), Vector()).normalized()
    c = sum(p, Vector()) / len(p)
    k = len(p)
    # плоскость по методу Ньюэлла: край ложится ровно
    nw = Vector()
    for i in range(k):
        q, r = p[i] - c, p[(i + 1) % k] - c
        nw += q.cross(r)
    nw = nw.normalized()
    n = nw if nw.dot(n) > 0 else -nw

    def ring(inset, z, flat):
        out = []
        for i in range(k):
            e0, e1 = (p[i] - p[i - 1]).normalized(), (p[(i + 1) % k] - p[i]).normalized()
            i0, i1 = n.cross(e0), n.cross(e1)
            if i0.dot(c - p[i]) < 0 and i1.dot(c - p[i]) < 0:
                i0, i1 = -i0, -i1
            elif (i0 + i1).dot(c - p[i]) < 0:
                i0, i1 = -i0, -i1
            q = p[i] + (i0 + i1) * (inset / max(0.45, 1 + i0.dot(i1)))
            if flat:
                q -= n * (q - c).dot(n)
            out.append(q + n * z)
        return out
    rows = [ring(0, -deep, False)] + ([ring(slope, h - bevel * 0.45, True), ring(slope + bevel, h, True)] if bevel else [ring(slope, h, True)])
    verts = [q for r in rows for q in r]
    faces = [[j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i] for j in range(len(rows) - 1) for i in range(k)] + [list(range(k))]
    top = (len(rows) - 1) * k
    if bump:
        verts.append(sum(rows[-1], Vector()) / k + n * bump)
        faces += [[top + i, top + (i + 1) % k, len(verts) - 1] for i in range(k)]
    else:
        faces.append([top + i for i in range(k)])
    return solid(a, key, [tuple(q) for q in verts], faces, mid=tuple(c + n * h), sides=(len(rows) - 1) * k, **meta)


def horn(a, key, line, wide, n=6, s=1, turn=0.0, tall=None, side=(0, 1, 0), **meta):
    """Рог, коготь, клык: сечения в n граней по кривой line (точки листа), wide — полуширины вдоль side, tall — поперёк; последняя точка — остриё.
    Рама переносится вдоль кривой без скручивания."""
    p = [Vector(q) for q in line]
    verts, m, u = [], len(p) - 1, Vector(side)
    tall = tall or wide
    for i in range(m):
        d = (p[min(i + 1, m)] - p[max(i - 1, 0)]).normalized()
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        verts += [p[i] + u * math.cos(t) * wide[i] + w * math.sin(t) * tall[i] for t in (math.tau * (j + turn) / n for j in range(n))]
    verts = [flip(v, s) for v in verts + [p[m]]]
    faces = [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(m - 1) for j in range(n)]
    faces += [[(m - 1) * n + j, (m - 1) * n + (j + 1) % n, m * n] for j in range(n)] + [list(range(n))]
    return solid(a, key, [tuple(q) for q in verts], faces, line=[tuple(flip(q, s)) for q in p], **meta)


def loft(a, key, rings, caps=True, **meta):
    """Тело по сечениям: rings — списки точек одной длины."""
    m = len(rings[0])
    faces = [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(len(rings) - 1) for j in range(m)]
    if caps:
        faces += [list(range(m)), [(len(rings) - 1) * m + j for j in range(m)]]
    return solid(a, key, [tuple(q) for r in rings for q in r], faces, **meta)


def pipe(a, key, line, wide, tall, n=6, s=1, side=(0, 1, 0), turn=0.0, **meta):
    """Валик по кривой: сечения в n граней, полуширины wide (вдоль side) и tall (поперёк); концы закрыты."""
    p, rings = [flip(q, s) for q in line], []
    for i, q in enumerate(p):
        d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        u = flip(side[i] if isinstance(side, list) else side, s)
        u = (u - d * u.dot(d)).normalized()
        w = d.cross(u)
        rings.append([q + u * math.cos(t) * wide[i] + w * math.sin(t) * tall[i] for t in (math.tau * (j + turn) / n for j in range(n))])
    return loft(a, key, rings, line=[tuple(q) for q in p], **meta)


FN, BN = 3.6, 2.6  # «квадратность» сечения туловища: перёд почти плоский — широкая грудь, спина круглее


def slice_(row, front, back, w, k=20, mid=None):
    """Горизонтальное сечение тела на строке row: от столбца front до back, полуширина w; mid — столбец самого широкого места."""
    mid = mid or front + (back - front) * 0.45
    out = []
    for i in range(k):
        t = math.tau * (i + 0.5) / k
        c, q = math.cos(t), math.sin(t)
        n = BN if c > 0 else FN
        x = abs(q) ** (2 / n) * w * (1 if q > 0 else -1)
        y = abs(c) ** (2 / n) * (1 if c > 0 else -1)
        out.append((x, mid + y * ((back - mid) if y > 0 else (mid - front)), row))
    return out


# туловище без меха: (строка, перёд, спина, полуширина); между сечениями — прямо
TRUNK = ((520, 1500, 1590, 40), (545, 1474, 1636, 78), (575, 1460, 1662, 100), (605, 1453, 1676, 107), (650, 1452, 1684, 112), (700, 1457, 1684, 112), (738, 1469, 1680, 102),
         (764, 1488, 1676, 85), (792, 1496, 1674, 77), (822, 1503, 1672, 76))


def trunk_at(row):
    rows = [q[0] for q in TRUNK]
    i = max(k for k in range(len(rows) - 1) if rows[k] <= row or k == 0)
    f = min(max((row - rows[i]) / (rows[i + 1] - rows[i]), 0), 1)
    return [lerp(TRUNK[i][m], TRUNK[i + 1][m], f) for m in (1, 2, 3)]


def on_trunk(x, row, n=FN):
    """Точка камня груди спереди: отступ x, строка row → (точка, нормаль наружу)."""
    def at(x, row):
        f, b, w = trunk_at(row)
        mid = f + (b - f) * 0.45
        q = min(abs(x) / w, 0.995)
        return Vector((x, mid - (mid - f) * (1 - q ** n) ** (1 / n), row))
    p = at(x, row)
    e = 3.0
    s = 1 if x >= 0 else -1
    d1 = at(x + e, row) - at(x - e, row)
    d2 = at(x, row + e) - at(x, row - e)
    o = d1.cross(d2).normalized()
    if o.y > 0 and abs(x) < 60 or o.x * s < 0 and abs(x) >= 60:
        o = -o
    return p, o


def side_trunk(col, row):
    """Точка камня на боку: столбец и строка вида сбоку → (точка, нормаль) левого бока."""
    def at(col, row):
        f, b, w = trunk_at(row)
        mid = f + (b - f) * 0.45
        q, n = min(abs(col - mid) / ((b - mid) if col > mid else (mid - f)), 0.995), BN if col > mid else FN
        return Vector((w * (1 - q ** n) ** (1 / n), col, row))
    e = 3.0
    d = (at(col + e, row) - at(col - e, row)).cross(at(col, row + e) - at(col, row - e)).normalized()
    return at(col, row), d if d.x > 0 else -d
