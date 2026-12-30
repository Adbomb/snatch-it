"""Йети (босс 5, D142): меховые массы — мантия спины, плечи-шары, верх рук. В игре нет.

Мех листа — не отдельные чешуи, а сплошная круглая масса со ступенями: поверхность гладко выходит из-под верхней ступени, поднимается гребнем
к кончику и обрывается толстым скосом. Поэтому ступень (tier) — одна деталь: верх сплошной, нижний край — неровный ряд клоков разной ширины,
длины и высоты, часть с раздвоенным концом; под кончиком — скос в 5–9 точек до нижней ступени, щелей между ступенями нет.
Отдельные клоки (scale) торчат из гладкого места или на стыке масс; их опора — та же оболочка или полоса Strip.
Кончики плеч заданы местом на листе (вид, отступ или столбец, строка), углы на шаре считает aim().
Для красок у каждого угла грани — место в причёске ("comb": поперёк, вдоль роста, в точках): пряди идут через сгибы и ступени.
Зависит от: yeti2_forms.py.
"""

import math
import os
import sys

from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yeti2_forms import RND, Rings, Shell, block, loft, side_trunk, solid  # noqa: E402

SIDES = (("L", 1), ("R", -1))
SKIN = []  # верх готовых ступеней: на нём лежат отдельные клоки


class Ball:
    """Плечо — шар: v — градусы от макушки у шеи (мех растёт от неё наружу и вниз), u — вокруг: 0 — наружу, 90 — вперёд. Низ полнее верха."""

    def __init__(self, mid, rad, inner=None, tilt=52, even=115, full=3.0, drop=1.14):
        self.mid, self.rad, self.inner, self.tilt, self.even, self.full, self.drop = mid, rad, inner or rad[0], tilt, even, full, drop

    def at(self, v, u, s=1):
        k = math.radians(self.tilt * max(0.0, 1 - v / self.even) ** 1.15)
        c, e, g, h = math.cos(math.radians(v)), math.sin(math.radians(v)), math.cos(math.radians(u)), math.sin(math.radians(u))
        d = (-math.sin(k) * c + math.cos(k) * g * e, -h * e, math.cos(k) * c + math.sin(k) * g * e)
        n, z = (3.2 if d[0] < 0 else 2.0, abs(d[2])) if d[2] >= 0 else (self.full, abs(d[2]) / self.drop)
        r = (math.hypot(d[0], d[1]) ** n + z ** n) ** (-1 / n)
        return Vector((s * (self.mid[0] + d[0] * r * (self.inner if d[0] < 0 else self.rad[0])), self.mid[1] + d[1] * r * self.rad[1], self.mid[2] - d[2] * r * self.rad[2]))

    def normal(self, v, u, s=1):
        v = max(v, 2.0)
        n = (self.at(v, u + 2, s) - self.at(v, u - 2, s)).cross(self.at(v + 1.5, u, s) - self.at(v - 1.5, u, s)).normalized()
        return n if n.dot(self.at(v, u, s) - Vector((s * self.mid[0], self.mid[1], self.mid[2]))) > 0 else -n


class Sleeve:
    """Верх руки: те же градусы вокруг, v — строка листа."""

    def __init__(self, rows):
        self.r = Rings(rows)

    def at(self, v, u, s=1):
        return self.r.at(self.r.find(v), u, s)

    def normal(self, v, u, s=1):
        return self.r.normal(self.r.find(v), u, s)


class Strip:
    """Опора отдельного клока: полоса от корня к острию; v и u — в точках, out — куда смотрит верх, bow — прогиб наружу, arch — вбок, turn — скрутка."""

    def __init__(self, root, tip, out, bow=0.0, arch=0.0, turn=0.0):
        self.a, self.b = Vector(root), Vector(tip)
        self.n = (self.b - self.a).length
        self.d = (self.b - self.a) / self.n
        o = Vector(out)
        self.o = (o - self.d * o.dot(self.d)).normalized()
        self.e = self.d.cross(self.o)
        self.bow, self.arch, self.turn = bow, arch, turn

    def at(self, v, u, s=1):
        t = v / self.n
        k = 4 * t * (1 - t)
        a = self.turn * t
        p = self.a + self.d * v + self.o * (self.bow * k) + self.e * (self.arch * k) + (self.e * math.cos(a) + self.o * math.sin(a)) * u
        return Vector((p.x * s, p.y, p.z))

    def normal(self, v, u, s=1):
        a = self.turn * v / self.n
        n = self.o * math.cos(a) - self.e * math.sin(a) - self.d * (self.bow * 4 * (1 - 2 * v / self.n) / self.n)
        return Vector((n.x * s, n.y, n.z)).normalized()


class Drape:
    """Опора по готовому меху: место — от оболочки sh, высота — от верха ступеней SKIN. side = (v0, u0): клок растёт поперёк мантии — вниз по боку."""

    def __init__(self, sh, side=None, scale=(1, 1)):
        self.sh, self.side, self.k = sh, side, scale
        pts, faces = [], []
        for p, f in SKIN:
            faces += [[i + len(pts) for i in q] for q in f]
            pts += [Vector(q) for q in p]
        self.tree = BVHTree.FromPolygons(pts, faces)

    def place(self, v, u):
        return (self.side[0] + u / self.k[0], self.side[1] + v / self.k[1]) if self.side else (v, u)

    def normal(self, v, u, s=1):
        return self.sh.normal(*self.place(v, u), s)

    def at(self, v, u, s=1):
        p, n = self.sh.at(*self.place(v, u), s), self.normal(v, u, s)
        hit = self.tree.ray_cast(p + n * 24, -n, 30)[0]
        return hit or p


def pace(sh, v, u, s=1, e=0.02, k=1.0):
    """Сколько точек листа в единице v и в единице u на этом месте."""
    return (sh.at(v + e * k, u, s) - sh.at(v - e * k, u, s)).length / (2 * e * k), (sh.at(v, u + e * k, s) - sh.at(v, u - e * k, s)).length / (2 * e * k)


def aim(sh, view, p, row, vs, us):
    """Место на оболочке по точке листа: view — s (сбоку: столбец), f (спереди: отступ), b (сзади: отступ)."""
    i, sign, j = {"s": (1, 1, 0), "f": (0, -1, 1), "b": (0, 1, 1)}[view]
    best = None
    for v in vs:
        for u in us:
            q = sh.at(v, u)
            if sh.normal(v, u)[j] * sign < 0.05:
                continue
            d = (q[i] - p) ** 2 + (q.z - row) ** 2
            if best is None or d < best[0]:
                best = (d, v, u)
    return best[1], best[2]


class Tooth:
    """Клок края: u, v — кончик; w — вес ширины; h — высота кончика; fork — раздвоенный (сдвиг второго конца, −1 или 1); lean — наклон (точки)."""

    def __init__(self, u, v, w=1.0, h=9.0, fork=0, lean=0.0):
        self.u, self.v, self.w, self.h, self.fork, self.lean = u, v, w, h, fork, lean


def relief(sh, s, line, ups, bev, sunk):
    """Скос под краем: для точек края (v, u, h) — точки подошвы, отодвинутые наружу на bev и утопленные на sunk."""
    base = [sh.at(v, u, s) for v, u, _ in line]
    out = []
    for i, (v, u, h) in enumerate(line):
        n = sh.normal(v, u, s)
        down = sh.at(v + 0.01 * ups, u, s) - sh.at(v - 0.01 * ups, u, s)
        down = (down - n * down.dot(n)).normalized()
        e = base[min(i + 1, len(base) - 1)] - base[max(i - 1, 0)]
        o = n.cross(e)
        o = (o - n * o.dot(n)).normalized() if o.length > 1e-6 else down
        if o.dot(down) < 0:
            o = -o
        o = (o + down * 0.35).normalized()
        out.append(base[i] + o * bev[i] - n * sunk)
    return out


def tier(a, sh, teeth, over=None, top=0.0, s=1, ends=None, ups=1.0, key="fur", mids=(), root=-1.5, sunk=2.5, cut=1.3, slab=4.0, dip=0.5, rise=0.66, crest=0.7, level=0.95, **meta):
    """Ступень меха: ends — (u начала, u конца) полосы или None — кольцо вокруг (360). over — край верхней ступени: корень прячется под него.
    ups — цена единицы v для шага производных (1 — оболочка по кривым, 30 — градусы и строки). Возвращает свой край: [(u, v)]."""
    teeth = sorted(teeth, key=lambda t: t.u)
    n = len(teeth)
    ring = ends is None
    span = lambda j: (teeth[(j + 1) % n].u + (360 if j + 1 >= n else 0)) - teeth[j].u
    # выемки: номер j — слева от клока j
    notch = []
    for j in range(n + (0 if ring else 1)):
        if ring or 0 < j < n:
            p, q = teeth[j - 1], teeth[j]
            gap = span(j - 1) if j else span(n - 1)
            u = p.u + gap * p.w / (p.w + q.w) - (360 if j == 0 and ring else 0)
            lo = []
            for t, share in ((p, p.w), (q, q.w)):
                kv, ku = pace(sh, t.v, t.u, s, k=ups)
                lo.append(t.v - cut * gap * share / (p.w + q.w) * ku / kv)
            v = min(min(lo), min(p.v, q.v) - 0.35 * (max(lo) - min(lo)))
            h = dip * min(p.h, q.h)
        else:
            t = teeth[0 if j == 0 else -1]
            kv, ku = pace(sh, t.v, t.u, s, k=ups)
            u = ends[0 if j == 0 else 1]
            v, h = t.v - cut * 0.9 * abs(u - t.u) * ku / kv, 0.3 * t.h
        notch.append((v, u, h))
    if ring:
        v, u, h = notch[0]
        notch.append((v, u + 360, h))
    hem = [(u, v) for v, u, _ in notch] + [(t.u, t.v) for t in teeth]

    def start(u):
        if over is None:
            return top
        kv, ku = pace(sh, over[0][1], u, s, k=ups)
        near = [v for q, v in over for k in ((0, 360, -360) if ring else (0,)) if abs(q + k - u) * ku < 18]
        return min(near or [min(over, key=lambda q: abs(q[0] - u))[1]]) - 7 / kv
    pts, comb, faces, tops = [], [], [], 0
    ref = pace(sh, teeth[n // 2].v, teeth[n // 2].u, s, k=ups)

    def put(p, x, y, k):
        pts.append(tuple(p))
        comb.append((x, y, k))
        return len(pts) - 1

    def on(v, u, h, k, dx=0.0):
        return put(sh.at(v, u, s) + sh.normal(v, u, s) * h, u * ref[1] + dx, v * ref[0], k)
    prev = BVHTree.FromPolygons([Vector(p) for p in SKIN[-1][0]], SKIN[-1][1]) if over is not None else None

    def under(v, u, h):
        """Высота под верхней ступенью — ниже её верха: ребро нижнего клока не протыкает верхний."""
        p, m = sh.at(v, u, s), sh.normal(v, u, s)
        hit = prev.ray_cast(p + m * 30, -m, 30)[0] if prev else None
        return min(h, max((hit - p).dot(m) - 2.5, 0.5)) if hit else h
    N, S, cols, inner = [], [], [], []  # столбцы сверху вниз: 0 — выемка, 1 — клок 0, 2 — выемка …

    def column(v0, v1, u, h, k, low):
        ids = [on(v0, u, root, 0)] + [on(v0 + (v1 - v0) * f, u, under(v0 + (v1 - v0) * f, u, z * low), k * f) for f, z in mids]
        cols.append(ids + [on(v1, u, under(v1, u, h), k)])
        inner.append(put(sh.at(v0, u, s) + sh.normal(v0, u, s) * (root - slab), 0, 0, 0))
        return cols[-1][-1]
    for j, (v, u, h) in enumerate(notch):
        if ring and j == n:
            N.append(N[0])
        else:
            v0 = start(u)
            N.append(column(min(v0, v - 6 / ref[0]), v, u, h, 0.7, level))
        if j < n:
            t = teeth[j]
            v0, kv = start(t.u), pace(sh, t.v, t.u, s, k=ups)[0]
            neck = min(0.5 * (v + notch[j + 1][0]), t.v - 10 / kv)  # выше выемок — гладкая полоса, ребро есть только у самого зубца
            S.append(column(v0, max(t.v - max(rise * (t.v - v0), 12 / kv), neck), t.u + t.lean * 0.3 / ref[1], min(t.h * crest, 0.5 * (h + notch[j + 1][2]) + 3), 0.45, 1.0))
    corner = {}  # (грань, вершина) → своё место в причёске: у острия половины клока сходятся, шов кольца не рвёт пряди
    full = 360 * ref[1]
    outline = []
    for j, t in enumerate(teeth):
        (v0, u0, h0), (v1, u1, h1) = notch[j], notch[j + 1]
        kv, ku = pace(sh, t.v, t.u, s, k=ups)
        tip = (t.v, t.u + t.lean / ku, t.h * (0.66 + 0.033 * t.h))
        row = [(v0, u0, h0, N[j])]
        lerp_ = lambda p, q, k, side: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k + side * 0.1 * abs(tip[0] - p[0]) * kv / ku, p[2] + (q[2] - p[2]) * (k + 0.22))
        half = 0.5 * (u1 - u0) * ref[1]
        if t.fork:
            w = 0.5 * (u1 - u0)
            f = t.fork
            big = (t.v, t.u - f * 0.2 * w + t.lean / ku, t.h)
            low = (t.v - 0.34 * w * ku / kv, t.u + f * 0.5 * w + t.lean / ku, t.h * 0.86)
            mid = (t.v - 0.72 * w * ku / kv, t.u + f * 0.2 * w + t.lean / ku, t.h * 0.66)
            left, right = (big, low) if f > 0 else (low, big)
            line = [(lerp_((v0, u0, h0), left, 0.5, -1), -0.1), (left, -0.32 * half), (mid, 0), (right, 0.32 * half), (lerp_((v1, u1, h1), right, 0.5, 1), 0.1)]
        else:
            line = [(lerp_((v0, u0, h0), tip, 0.5, -1), 0), (tip, 0), (lerp_((v1, u1, h1), tip, 0.5, 1), 0)]
        for i, ((v, u, h), dx) in enumerate(line):
            row.append((v, u, h, on(v, u, h, 0.85 if i in (0, len(line) - 1) else 1.0, dx)))
        row.append((v1, u1, h1, N[j + 1]))
        outline.append(row)

    def face(vs, **shift):
        for i, dx in shift.items():
            corner[(len(faces), vs[int(i[1:])])] = dx
        faces.append(vs)
    last_ = len(cols) if ring else len(cols) - 1
    for j in range(last_):  # гладкий верх: между соседними столбцами
        k = (j + 1) % len(cols)
        wrap = full if k == 0 else 0
        p, q = cols[j], cols[k]
        for i in range(len(p) - 1):
            face([p[i], p[i + 1], q[i + 1]], _2=wrap)
            face([p[i], q[i + 1], q[i]], _1=wrap, _2=wrap)
    for j, row in enumerate(outline):  # клок: веер от гребня; у острия пряди сходятся
        half = 0.3 * 0.5 * (notch[j + 1][1] - notch[j][1]) * ref[1]
        last = ring and j + 1 == n
        for i in range(len(row) - 1):
            tri = [S[j], row[i][3], row[i + 1][3]]
            if teeth[j].fork:
                face(tri, _2=full if last and i == len(row) - 2 else 0)
            else:
                face(tri, _1=half if i == 2 else 0, _2=(-half if i == 1 else 0) + (full if last and i == len(row) - 2 else 0))
    tops = len(faces)
    low = {}
    for j, row in enumerate(outline):  # скосы
        t = teeth[j]
        m = len(row)
        point = 0.55 * t.h * (1 - t.h / 9.5)  # высокий кончик нависает — на силуэте он острый
        bev = [0.2 * t.h] + [0.36 * t.h if i % 2 == 0 or not t.fork else point for i in range(m - 2)] + [0.2 * t.h]
        bev[m // 2] = point if not t.fork else 0.2 * t.h
        foot = relief(sh, s, [r[:3] for r in row], ups, bev, sunk)
        ids = []
        for i, p in enumerate(foot):
            v = row[i][3]
            if v in low:
                ids.append(low[v])
                continue
            x, y, _ = comb[v]
            ids.append(put(p, x, y + bev[i] + row[i][2], 1.3))
            low[v] = ids[-1]
        last = ring and j + 1 == n
        for i in range(m - 1):
            q = [row[i][3], ids[i], ids[i + 1], row[i + 1][3]]
            wrap = full if last and i == m - 2 else 0
            face([q[0], q[1], q[2]], _2=wrap)
            face([q[0], q[2], q[3]], _1=wrap, _2=wrap)
        for i in range(m - 1):  # изнанка
            face([inner[2 * j + 1], ids[i + 1], ids[i]])
        face([inner[2 * j], inner[2 * j + 1], ids[0]])
        face([inner[2 * j + 1], inner[(2 * j + 2) % len(cols)], ids[-1]])
    for j in range(last_):
        k = (j + 1) % len(cols)
        face([cols[j][0], inner[j], inner[k]])
        face([cols[j][0], inner[k], cols[k][0]])
    if not ring:
        for j in (0, -1):
            edge = [*cols[j], low[cols[j][-1]]]
            for p, q in zip(edge, edge[1:]):
                face([inner[j], p, q])
    SKIN.append((pts, faces[:tops]))
    con = [[(*pts[i], comb[i][0] + corner.get((f, i), 0), *comb[i][1:]) for i in vs] for f, vs in enumerate(faces)]
    solid(a, key, pts, faces, comb=con, top=tops, **meta)
    return hem


def scale(a, sh, u, v, w, ln, h, s=1, ups=1.0, base=0.0, fork=0, lean=0.0, sunk=2.5, key="fur", root=0.7, sink=4.0, lip=0.4, **meta):
    """Отдельный клок: кончик в (v, u), длина ln и полуширина w в точках, h — высота над base; корень клином уходит под мех на sink — виден только конец;
    lip — высота боков в долях h: 0 — бока вровень с мехом, поднят один кончик («губа»)."""
    kv, ku = pace(sh, v, u, s, k=ups)
    P = lambda dv, du, z: (v - dv / kv, u + du / ku, base + z)
    line = [P(ln, -root * w, -sink), P(ln * 0.4, -w, h * lip + 3 * lip - 0.6)]
    if fork:
        two = [P(0, lean - fork * 0.22 * w, h), P(0.52 * ln * min(1, 2 * w / ln), lean + fork * 0.12 * w, h * 0.7), P(0.26 * ln, lean + fork * 0.62 * w, h * 0.85)]
        line += two if fork > 0 else two[::-1]
    else:
        line += [P(0, lean, h + 1)]
    line += [P(ln * 0.36, w, h * lip + 3 * lip - 0.6), P(ln, root * w, -sink)]
    pts = [sh.at(p, q, s) + sh.normal(p, q, s) * z for p, q, z in line]
    ridge = P(ln * 0.45, lean * 0.3, h * (0.2 + 1.25 * lip) + 0.8)
    pts.append(sh.at(ridge[0], ridge[1], s) + sh.normal(ridge[0], ridge[1], s) * ridge[2])
    m = len(line)
    bev = [0] + [0.36 * h if i in (0, m - 3) else 0.55 * h * (1 - h / 8.0) for i in range(m - 2)] + [0]
    pts += relief(sh, s, line, ups, bev, sunk - base)
    xy = [((q - u) * ku, (p - v) * kv) for p, q, _ in line + [ridge]]
    xy += [(x, y + b + 3) for (x, y), b in zip(xy, bev)]
    ks = [0.55, 0.85] + [1.0] * (m - 4) + [0.85, 0.55, 0.75] + [1.3] * m
    faces = [[m, 0, m - 1]] + [[m, i + 1, i] for i in range(m - 1)]
    tops = len(faces)
    for i in range(m - 1):
        faces += [[i, i + 1, m + 2 + i], [i, m + 2 + i, m + 1 + i]]
    faces += [[m - 1, 0, m + 1], [m - 1, m + 1, 2 * m]] + [[m + 1 + i, m + 2 + i, 2 * m] for i in range(m - 2)]
    x0, y0 = RND.uniform(-300, 300), RND.uniform(-300, 300)
    con = []
    for f, vs in enumerate(faces):
        row = []
        for i in vs:
            x, y = xy[i]
            if not fork and i == 2 and f < tops:  # острие: пряди половин сходятся к нему
                x += (-0.3 if 1 in vs else 0.3) * w
            row.append((*pts[i], x + x0, y + y0, ks[i]))
        con.append(row)
    return solid(a, key, [tuple(p) for p in pts], faces, comb=con, top=tops, **meta)


# ── мантия: спина, горб, шея, бока ────────────────────────────────────────────────────────────────────────────────────
#        кривые поперёк: от хребта к боку и вперёд, под плечо; v — вдоль роста шерсти, от затылка к пояснице
MANTLE = Shell([((0, 1424, 534), (28, 1426, 538), (56, 1431, 549), (76, 1437, 563), (87, 1443, 580), (91, 1447, 597), (90, 1450, 612)),
                ((0, 1470, 520), (36, 1470, 525), (72, 1470, 539), (97, 1470, 555), (109, 1472, 575), (112, 1475, 598), (110, 1478, 618)),
                ((0, 1530, 512), (40, 1530, 517), (78, 1529, 532), (106, 1526, 552), (119, 1522, 577), (120, 1517, 608), (117, 1512, 638)),
                ((0, 1590, 520), (42, 1590, 524), (80, 1588, 539), (108, 1583, 561), (121, 1574, 590), (121, 1560, 628), (117, 1546, 662)),
                ((0, 1640, 547), (44, 1640, 551), (81, 1636, 566), (108, 1626, 588), (120, 1608, 620), (119, 1586, 660), (117, 1562, 694)),
                ((0, 1674, 592), (45, 1674, 595), (82, 1667, 609), (107, 1650, 632), (118, 1626, 662), (117, 1598, 694), (115, 1568, 716)),
                ((0, 1689, 645), (44, 1688, 647), (80, 1679, 659), (103, 1660, 678), (113, 1632, 701), (113, 1602, 720), (111, 1574, 734)),
                ((0, 1690, 702), (41, 1689, 703), (75, 1680, 708), (96, 1660, 718), (106, 1632, 730), (106, 1604, 742), (103, 1578, 750)),
                ((0, 1684, 758), (33, 1683, 756), (62, 1674, 752), (84, 1655, 749), (92, 1628, 751), (92, 1602, 756), (90, 1582, 760)),
                ((0, 1692, 812), (26, 1691, 809), (50, 1680, 803), (70, 1655, 798), (78, 1626, 797), (78, 1602, 799), (76, 1584, 802))], lambda v: (0, 1470 + v * 17, 610 + v * 14))
#        ступени: (u ≥ 0, v кончика, вес ширины, высота, раздвоение); u = 0 — хребет, остальное — на обе стороны
BACK = (((0, 1.6, 1.0, 7, 0), (0.75, 1.3, 0.8, 5, 0), (1.95, 1.75, 1.3, 7, 1), (3.35, 1.8, 1.3, 8, 0), (4.7, 1.55, 1.4, 8, 0)),
        ((0, 2.75, 1.0, 10, 0), (0.6, 2.38, 0.6, 6, 0), (1.5, 2.87, 1.4, 8, 0), (2.75, 2.97, 1.3, 8, 0), (3.4, 2.65, 0.6, 6, 0), (4.7, 2.9, 1.7, 8, 1)),
        ((0, 3.5, 0.6, 9, 0), (0.62, 3.88, 0.95, 13, 0), (1.1, 3.6, 0.5, 6, 0), (1.95, 4.05, 1.3, 9, 1), (2.6, 3.72, 0.5, 6, 0), (3.2, 3.97, 1.0, 9, 0), (3.65, 3.65, 0.5, 6, 0), (4.8, 3.9, 1.6, 9, 0)),
        ((0, 4.62, 1.1, 13, 0), (0.5, 4.3, 0.5, 7, 0), (1.0, 4.12, 0.45, 6, 0), (1.65, 4.72, 1.1, 10, 0), (2.45, 5.02, 1.2, 10, 0), (2.95, 4.65, 0.5, 6, 0), (3.8, 5.0, 1.2, 10, 0), (5.0, 4.85, 1.0, 8, -1)),
        ((0, 5.45, 1.0, 12, 0), (0.5, 5.18, 0.5, 7, 0), (1.3, 5.62, 1.1, 10, -1), (1.8, 5.35, 0.5, 6, 0), (2.6, 6.02, 1.3, 10, 0), (3.1, 5.65, 0.5, 7, 0), (3.9, 5.92, 1.1, 10, 0), (5.1, 5.75, 1.0, 8, 0)),
        ((0, 6.48, 1.1, 12, 0), (0.55, 6.12, 0.5, 7, 0), (1.05, 6.32, 0.6, 8, 0), (1.75, 6.78, 1.2, 10, 0), (2.35, 6.45, 0.5, 6, 0), (3.0, 7.03, 1.2, 10, 1), (3.6, 6.62, 0.5, 7, 0), (4.35, 6.97, 1.1, 10, 0), (5.25, 6.6, 0.9, 8, 0)),
        ((0, 7.53, 1.1, 11, 0), (0.5, 7.2, 0.5, 7, 0), (1.25, 7.73, 1.1, 10, 0), (1.75, 7.42, 0.5, 6, 0), (2.5, 7.93, 1.2, 10, 0), (3.0, 7.6, 0.5, 7, 0), (3.75, 7.97, 1.1, 10, 0), (5.0, 7.85, 1.0, 8, -1)),
        ((0, 8.88, 1.2, 11, 0), (0.5, 8.52, 0.55, 8, 0), (1.05, 8.62, 0.8, 8, 0)))
#        оборка гривы между головой и плечом, растёт вниз по боку: v, u кончика, полуширина и длина в точках, высота, раздвоение
COLLAR = ((0.86, 5.95, 16, 50, 8, 0), (1.22, 6.4, 18, 68, 10, 0), (1.72, 5.9, 15, 54, 7, 0))
#        клоки с шеи на плечо: корень глубоко в мехе спины, кончик ложится на шар — шва не видно
SEAM = (((70, 1510, 546), (134, 1501, 580), (0.3, -0.3, -1), 12, 0), ((72, 1532, 544), (146, 1529, 576), (0.3, -0.1, -1), 13, 0), ((72, 1554, 546), (135, 1557, 576), (0.3, 0.1, -1), 12, 0), ((74, 1575, 551), (146, 1588, 581), (0.3, 0.3, -1), 12, 0))


def mantle(a):
    a.group = "Torso"
    SKIN.clear()
    # подшёрсток: закрывает светящееся ядро камня за плечом и низ спины
    back = [(c, r, side_trunk(c, r)[0]) for r in (555, 575, 605, 650, 700, 745) for c in (1514, 1550, 1590, 1625, 1650) if r > 560 + (c - 1550) * 0.4 or c < 1560]
    block(a, "stone", [(p.x + 1, c, r) for c, r, p in back] + [(20, 1662, r) for r in (610, 650, 745)] + [(60, 1660, 700), (30, 1664, 790), (30, 1600, 790)], both=True, part="pit")
    over = None
    for i, row in enumerate(BACK):
        teeth, last = [], max(q[0] for q in row)
        for u, v, w, h, fork in row:
            for s in (1, -1) if u else (1,):
                d = RND.uniform(-0.16, 0.16) if u == 0 else RND.uniform(-0.06, 0.06)
                teeth.append(Tooth(s * u + d, v + (0 if u == 0 else RND.uniform(-0.12, 0.12)), w, h, fork * s, s * u * 1.8 + RND.uniform(-3, 3) if u else 0))
        end = (6 if i < 6 else 5.6) if last > 4 else last + 0.42
        hem = tier(a, MANTLE, teeth, over, -0.3, ends=(-end, end), mids=((0.55, 6.5),) if i == 0 else (), rise=0.4 if i == 0 else 0.7, sunk=6 if last > 4 else 16, cut=1.75 if i < 2 else 1.3)
        over = hem if last > 4 else over
    for v, u, w, ln, h, fork in COLLAR:
        for _, s in SIDES:
            q = Drape(MANTLE, (v, u - ln / 24), (46, 24))
            scale(a, q, 0, ln, w, ln, h, s, 1.0, 0.0, fork, RND.uniform(-3, 3), sunk=5)
    for root, tip, out, w, fork in SEAM:
        for _, s in SIDES:
            q = Strip(root, tip, out, bow=8, arch=RND.uniform(-3, 3))
            scale(a, q, 0, q.n, w, q.n, 4, s, 1.0, 0.0, fork, sunk=7)


# ── плечи и верх рук ──────────────────────────────────────────────────────────────────────────────────────────────────
DOME = Ball((159, 1543, 626), (49, 69, 59), inner=50, full=3.4, drop=1.13)
#        кончики по листу: вид (s — сбоку, f — спереди, b — сзади), столбец или отступ, строка, вес ширины, высота, раздвоение, наклон
#        верх — гладкий купол, на силуэте кончики торчат наружу и назад. Край нижней ступени поднимается к телу: под ним видна тень и рука-шар
#        спереди и сзади зубцы наклонены наружу пилой (наклон: спереди минус, сзади плюс), сбоку висят прямо
TOP_HEM = (("s", 1497, 600, 1.1, 7, 0, 3), ("s", 1533, 600, 1.4, 13, 1, 0), ("s", 1577, 591, 1.4, 10, -1, -2), ("f", 180, 607, 1.0, 9, 0, -12), ("f", 143, 606, 1.1, 6, 0, -9),
           ("b", 182, 601, 1.0, 9, 0, 12), ("b", 146, 602, 1.1, 7, 0, 9))
UPPER_HEM = (("s", 1503, 648, 1.2, 10, 0, 4), ("s", 1519, 634, 0.5, 7, 0, 0), ("s", 1540, 643, 1.7, 15, 0, 0), ("s", 1558, 628, 0.5, 7, 0, 0), ("s", 1577, 634, 1.2, 12, -1, 0), ("s", 1602, 628, 0.8, 9, 0, 3),
             ("f", 188, 646, 1.0, 11, 0, -13), ("f", 160, 647, 1.1, 10, 0, -13), ("f", 137, 648, 0.9, 9, 0, -11),
             ("b", 194, 642, 0.9, 11, 0, 12), ("b", 167, 634, 1.1, 10, 0, 13), ("b", 142, 624, 1.0, 9, 0, 10))
LOWER_HEM = (("s", 1487, 666, 0.7, 9, 0, 0), ("s", 1510, 681, 1.2, 12, 0, 3), ("s", 1525, 671, 0.5, 8, 0, 0), ("s", 1542, 682, 1.5, 16, 0, 0), ("s", 1556, 667, 0.5, 8, 0, -3), ("s", 1577, 668, 1.3, 13, -1, 0), ("s", 1601, 659, 0.8, 10, 0, 4),
             ("f", 187, 679, 1.0, 11, 0, -12), ("f", 148, 676, 1.4, 12, 0, -13), ("f", 123, 658, 0.9, 9, 0, -10),
             ("b", 196, 680, 0.9, 12, 0, 11), ("b", 174, 666, 0.9, 10, 0, 12), ("b", 149, 660, 1.0, 10, 1, 10), ("b", 126, 646, 0.9, 9, 0, 8))
#        узкие клоки на макушке — уголки силуэта, как на листе; полуширина, длина, высота, раздвоение
LOOSE = (("s", 1552, 565, 9, 30, 8, 0),)
#        рука: под плечом внутри, у подмышки, — перехват из тёмной кожи (PIT), снаружи из-под плеча (WAIST) выходит второй меховой шар
SLEEVE = Sleeve(((652, 180, 1551, 16, 26), (664, 180, 1552, 20, 32), (676, 179, 1552, 23, 36), (690, 175, 1553, 33, 44), (706, 172, 1554, 43, 51), (722, 171, 1556, 46, 53), (738, 170, 1560, 44, 51), (752, 169, 1563, 38, 45), (766, 169, 1565, 27, 37), (786, 172, 1566, 15, 27)))
WAIST = 684
#        тёмная кожа подмышки: строка, середина (отступ, столбец), полуширины
PIT = ((634, 143, 1549, 33, 40), (660, 140, 1550, 29, 38), (684, 142, 1551, 28, 36), (708, 150, 1553, 24, 32))
#        кончики руки: угол вокруг, строка, вес, высота, раздвоение
ARM = (((74, 722, 1.2, 9, 0), (30, 733, 1.3, 11, 0), (-10, 718, 0.9, 11, 0), (-52, 734, 1.4, 11, 1), (-108, 726, 1.2, 9, 0), (122, 734, 1.4, 10, 0), (-168, 728, 1.4, 9, 0)),
       ((62, 756, 1.4, 8, 0), (4, 760, 1.4, 8, 0), (-56, 757, 1.3, 8, 0), (122, 763, 1.4, 7, 1), (-124, 760, 1.5, 7, 0)))


#        трещина на камнях подмышки: строка, угол вокруг (180 — внутрь, 90 — назад), полуширина света; видна, когда рука поднята
PIT_CRACK = ((640, 150, 1.0), (652, 168, 2.2), (664, 148, 2.6), (678, 172, 2.6), (690, 152, 2.2), (704, 170, 1.0))


def pit(row, ang):
    """Точка семигранного перехвата PIT."""
    i = max(k for k in range(len(PIT) - 1) if PIT[k][0] <= row or k == 0)
    f = (row - PIT[i][0]) / (PIT[i + 1][0] - PIT[i][0])
    x, c, w, d = (PIT[i][k] + (PIT[i + 1][k] - PIT[i][k]) * f for k in (1, 2, 3, 4))
    j, g = divmod(ang % 360 / 360 * 7, 1)
    a, b = (Vector((x + w * math.cos(k * math.tau / 7), c + d * math.sin(k * math.tau / 7), row)) for k in (j, j + 1))
    return a.lerp(b, g)


def crack_lines():
    """Трещины перехвата: [(точка, полуширина)], обе руки."""
    out = []
    for s in (1, -1):
        pts = []
        for (r0, a0, w0), (r1, a1, w1) in zip(PIT_CRACK, PIT_CRACK[1:]):
            pts += [(pit(r0 + (r1 - r0) * k / 4, a0 + (a1 - a0) * k / 4), w0 + (w1 - w0) * k / 4) for k in range(4)]
        out.append([(Vector((p.x * s, p.y, p.z)), w * 0.45) for p, w in pts])
    return out


def arms(a):
    vs, us = range(20, 150, 3), range(-180, 180, 4)
    spot = {q: aim(DOME, *q[:3], vs, us) for q in TOP_HEM + UPPER_HEM + LOWER_HEM + LOOSE}
    for t, s in SIDES:
        a.group = "ArmUpper" + t
        loft(a, "furD", [[Vector((s * 160, 1543, 625)).lerp(DOME.at(v, u, s), 0.76) for u in range(0, 360, 36)] for v in (12, 40, 70, 100, 125)], dim=0.2, cap=0.3)
        loft(a, "stone", [[Vector((s * (x + w * math.cos(k * math.tau / 7)), c + d * math.sin(k * math.tau / 7), r)) for k in range(7)] for r, x, c, w, d in PIT], part="pit")
        loft(a, "furD", [[SLEEVE.r.at(SLEEVE.r.find(v), u, s, 0.86) for u in range(0, 360, 60)] for v in (690, 725, 766)])
        loft(a, "stone", [[SLEEVE.r.at(SLEEVE.r.find(v), u, s) for u in range(0, 360, 45)] for v in (652, 674, 696)], part="pit")  # перехват под плечом
        near = lambda k: RND.uniform(-k, k)
        over = None
        SKIN.clear()
        for i, table in enumerate((TOP_HEM, UPPER_HEM, LOWER_HEM)):
            teeth = [Tooth(spot[q][1] + near(1.5), spot[q][0] + near(1), q[3], q[4], q[5], q[6] + near(1.5)) for q in table]
            over = tier(a, DOME, teeth, over, 12, s, ups=30, mids=((0.5, (5.0, 4.5, 3.5)[i]),), rise=0.42 if i == 0 else 0.66, crest=0.7 if i else 0.58, sunk=7 if i else 5, dim=0.02 * i, bold=0.3 if i == 0 else 0)
        top = Drape(DOME)
        for q in LOOSE:
            v, u = spot[q]
            scale(a, top, u + near(2), v, q[3], q[4], q[5], s, 30, 0.0, q[6], near(3), sunk=3, lip=0.12 if q[5] > 7 else 0.05, root=0.6, sink=6.5)
        over = None
        for i, table in enumerate(ARM):
            teeth = [Tooth(u + near(3), r + near(2), w, h, f, near(5) / w) for u, r, w, h, f in table]
            over = tier(a, SLEEVE, teeth, over, WAIST - 3, s, ups=20, mids=((0.45, 5.0),) if i == 0 else (), sunk=5 if i == 0 else 7, dim=0.04 + 0.03 * i)
