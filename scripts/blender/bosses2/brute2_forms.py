"""Барахольщик (босс 2, D142): общие формы для всех частей и скелет.

Формы: кривая, оболочка по кривым, тело вращения, пластины с фаской, ремни по туловищу, пряжка, кант, шип, рукав. RIG — подвижные части:
{часть: (родитель, точка вращения)}, 35 штук (предел владельца — 36). Имена двенадцати частей прежнего босса сохранены (Torso, Sack,
Head, Jaw, ArmUpper…, LegLower…): старые клипы ложатся на них. Точки — как у всех новых боссов: (отступ от середины вида спереди, + — левый
бок; столбец вида сбоку; строка листа), морда в −y, земля — строка 1200.
Зависит от: boss_parts2.py, brute2_paint.py (масштаб KP).
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boss_parts2 as P  # noqa: E402
from boss_parts2 import H, KIT, M, V, basis, lerp, recolour  # noqa: E402

from brute2_paint import KP  # noqa: E402

RIG = {"Torso": (None, (0, 1590, 846)), "Pelvis": ("Torso", (0, 1590, 846)), "Neck": ("Torso", (0, 1540, 650)), "Head": ("Neck", (0, 1490, 640)),
       "Jaw": ("Head", (0, 1416, 667)), "BrowL": ("Head", (29.5, 1366, 610)), "BrowR": ("Head", (-29.5, 1366, 610)),
       "LidL": ("Head", (27.58, 1370.61, 630)), "LidR": ("Head", (-27.58, 1370.61, 630)), "ScarfTail": ("Neck", (-76, 1462, 742)),
       "PadL": ("Torso", (150, 1598, 676)), "PadR": ("Torso", (-150, 1598, 676)),
       "ArmUpperL": ("Torso", (165, 1600, 690)), "ArmLowerL": ("ArmUpperL", (197, 1600, 802)), "HandL": ("ArmLowerL", (238, 1590, 926)),
       "Hook": ("HandL", (236, 1578, 972)), "Chain": ("Hook", (178, 1728, 910)), "Loop": ("Hook", (229, 1505, 1008)),
       "ArmUpperR": ("Torso", (-168, 1600, 690)), "ArmLowerR": ("ArmUpperR", (-212, 1600, 804)), "HandR": ("ArmLowerR", (-236, 1590, 940)),
       "Fingers": ("HandR", (-246, 1575, 1006)), "GearArm": ("ArmLowerR", (-283, 1590, 802)),
       "LegUpperL": ("Pelvis", (92, 1602, 930)), "LegLowerL": ("LegUpperL", (97, 1606, 1046)), "FootL": ("LegLowerL", (102, 1618, 1142)),
       "LegUpperR": ("Pelvis", (-92, 1602, 930)), "LegLowerR": ("LegUpperR", (-97, 1606, 1046)), "FootR": ("LegLowerR", (-102, 1618, 1142)),
       "SkirtF": ("Pelvis", (4, 1486, 890)), "SkirtB": ("Pelvis", (0, 1694, 900)),
       "Sack": ("Torso", (0, 1690, 700)), "LampL": ("Sack", (215, 1722, 412)), "LampR": ("Sack", (-214, 1615, 408)),
       "GearSack": ("Sack", (62, 1572, 410)), "Pans": ("Sack", (140, 1812, 652))}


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


def solid(a, key, verts, faces):
    """Цельная (в том числе вогнутая) замкнутая деталь по точкам листа."""
    bm = bmesh.new()
    vs = [bm.verts.new(V(*p)) for p in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    a._add(bm, key, None, None)
    return len(a.parts) - 1


def sheet(p):
    """Точка модели (студы) → точка листа: обратное к V."""
    return Vector((p.x / KP, p.y / KP + KIT.CFG["CY"], KIT.CFG["GROUND"] - p.z / KP))


class Shell:
    """Оболочка по сетке кривых: rows[u] — кривая поперёк (точки листа), вдоль u — тоже гладко. at(u, v), normal — наружу.
    cusp — номер точки, где первая кривая ломается углом (острый край капюшона над лбом); к третьей кривой излом сходит на нет."""

    def __init__(self, rows, mid, cusp=None):
        self.rows, self.mid, self.cusp = rows, mid, cusp
        self.nu, self.nv = len(rows) - 1, len(rows[0]) - 1

    def across(self, i, v):
        row = self.rows[i]
        if self.cusp is None:
            return spline(row, v)
        p = spline(row[self.cusp:], abs(v - self.cusp))
        if v < self.cusp:
            p.x = -p.x
        return p.lerp(spline(row, v), min(1.0, i / 2)) if self.nu > 1 else p

    def at(self, u, v):
        return spline([self.across(i, v) for i in range(self.nu + 1)], u)

    def normal(self, u, v):
        e = 0.06
        d1 = self.at(min(u + e, self.nu), v) - self.at(max(u - e, 0), v)
        d2 = self.at(u, min(v + e, self.nv)) - self.at(u, max(v - e, 0))
        n = d1.cross(d2).normalized()
        return n if n.dot(self.at(u, v) - self.mid(u, v)) > 0 else -n

    def up(self, u, v, h):
        return self.at(u, v) + self.normal(u, v) * h

    def build(self, a, key, us, vs, thick, inner=None, wave=None):
        """us, vs — деления; thick — толщина внутрь; inner — краска изнанки; wave(u, v) — складки, добавка наружу."""
        w = wave or (lambda u, v: 0.0)
        nu, nv = len(us), len(vs)
        top = [self.up(u, v, w(u, v)) for u in us for v in vs]
        low = [self.up(u, v, w(u, v) - thick) for u in us for v in vs]
        k = nu * nv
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
        n = solid(a, key, [tuple(p) for p in top + low], faces)
        if inner:
            bm = a.parts[n][0]
            bm.verts.ensure_lookup_table()
            bm.verts.index_update()
            cut = [f for f in bm.faces if all(q.index >= k for q in f.verts)]
            recolour(a, n, inner, None, cut)
        return n


def lathe(a, key, c, axis, prof, n=14, turn=0.5):
    """Тело вращения: prof — замкнутый профиль [(радиус, вдоль оси)], ось — наружу из лица."""
    axis, u, v = basis(axis)
    c = Vector(c)
    verts, ids = [], []
    for r, d in prof:
        if r < 1e-6:
            ids.append([len(verts)] * n)
            verts.append(tuple(c + axis * d))
            continue
        ids.append([len(verts) + i for i in range(n)])
        verts += [tuple(c + axis * d + (u * math.cos(t) + v * math.sin(t)) * r) for t in (math.tau * (i + turn) / n for i in range(n))]
    faces = []
    m = len(prof)
    for q in range(m if prof[0][0] > 1e-6 and prof[-1][0] > 1e-6 else m - 1):
        p, o = ids[q], ids[(q + 1) % m]
        for i in range(n):
            j = (i + 1) % n
            f = list(dict.fromkeys((p[i], p[j], o[j], o[i])))
            if len(f) > 2:
                faces.append(f)
    return solid(a, key, verts, faces)


def slab(a, key, pts, t, s=1, both=False):
    """Пластина: pts — лицевые точки (x, столбец, строка), t — толщина назад."""
    q = [p for x, c, r in pts for p in ((x, c, r), (x * 0.985, c + t, r))]
    M(a, key, q) if both else H(a, key, q, s)
    return len(a.parts) - 1


def plaque(a, key, pts, t, cut=2.0, s=1, light=None, top=(), face=None):
    """Толстая плита с фаской по контуру: pts — лицевой край, t — толщина вглубь; фаска кромок с номерами top — краской light;
    face — разбивка лица на выпуклые куски (номера точек), если контур вогнутый или с изломом."""
    p = [Vector((s * x, c, r)) for x, c, r in pts]
    n = len(p)
    nor = Vector((0, 0, 0))
    for i in range(n):
        nor = nor + p[i].cross(p[(i + 1) % n])
    nor = nor.normalized()
    mid = Vector((sum(q.x for q in p) / n, sum(q.y for q in p) / n, sum(q.z for q in p) / n))
    out = nor if nor.dot(mid - Vector((0, 1450, 680))) > 0 else -nor
    d = [(p[(i + 1) % n] - p[i]).normalized() for i in range(n)]
    ins = [nor.cross(e).normalized() for e in d]
    ring = []
    for i in range(n):
        u, v = ins[i - 1], ins[i]
        ring.append(p[i] + (u + v) * (cut / (1 + u.dot(v))))
    verts = [tuple(q) for q in ring] + [tuple(q - out * cut) for q in p] + [tuple(q - out * t) for q in p]
    face = face or [list(range(n))]
    faces = [list(f) for f in face] + [[2 * n + i for i in reversed(f)] for f in face]
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, n + j, n + i], [n + i, n + j, 2 * n + j, 2 * n + i]]
    k = solid(a, key, verts, faces)
    if light:
        bm = a.parts[k][0]
        bm.verts.ensure_lookup_table()
        bm.verts.index_update()
        edge = [{m * n + q for m in range(2) for q in (i, (i + 1) % n)} for i in top]
        recolour(a, k, light, None, [f for f in bm.faces if any(all(v.index in e for v in f.verts) for e in edge)])
    return k


def under(a, key="m_ironD", z=-0.55):
    """Низ последней детали темнее: нависает."""
    recolour(a, len(a.parts) - 1, key, lambda n: n.z < z)


def m_face(a, k, key, pts):
    """Краска тех граней детали k, у которых все углы — из точек листа pts: фаска, скос."""
    spot = [V(*p) for p in pts]
    cut = [f for f in a.parts[k][0].faces if all(any((v.co - p).length < 1e-4 for p in spot) for v in f.verts)]
    if cut:
        recolour(a, k, key, None, cut)


BODY = P.Trunk([((1582, 567), (1640, 561), 60), ((1560, 578), (1672, 580), 104), ((1536, 603), (1700, 622), 140), ((1475, 748), (1709, 748), 139),
                ((1470, 816), (1698, 816), 122), ((1475, 843), (1688, 843), 115)],
               ((0.0, 0.0), (0.01, 0.5), (0.1, 0.92), (0.26, 1.0), (0.74, 1.0), (0.95, 0.7), (1.0, 0.0)))  # верх — покатый загривок


def level(r):
    """Номер сечения туловища на строке r."""
    rows = [q[0][1] for q in BODY.rings]
    i = max(k for k in range(len(rows) - 1) if rows[k] <= r)
    return i + (r - rows[i]) / (rows[i + 1] - rows[i])


def on_body(x, r):
    """Точка груди спереди на отступе x и строке r → (u, v) туловища."""
    u = level(r)
    i = min(int(u), len(BODY.rings) - 2)
    f = min(1.0, abs(x) / lerp(BODY.rings[i][2], BODY.rings[i + 1][2], u - i))
    k = next(k for k in range(3) if BODY.profile[k + 1][1] >= f)
    a0, a1 = BODY.profile[k][1], BODY.profile[k + 1][1]
    return u, k + (f - a0) / (a1 - a0)


def ribbon(a, key, pts, outs, w, t, sink=3.0):
    """Ремень одной деталью: точки по телу, outs — наружу, w — ширина, t — толщина над телом."""
    pts, outs = [Vector(p) for p in pts], [Vector(o).normalized() for o in outs]
    n, verts = len(pts), []
    for i, (p, o) in enumerate(zip(pts, outs)):
        e = o.cross((pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()).normalized()
        verts += [tuple(p + e * k * w / 2 + o * h) for k, h in ((1, -sink), (0.94, t), (-0.94, t), (-1, -sink))]
    faces = [[4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j] for i in range(n - 1) for j in range(4)]
    return solid(a, key, verts, faces + [[0, 1, 2, 3], [4 * n - 4 + j for j in (3, 2, 1, 0)]])


def belt(a, key, path, w, t, s=1):
    """Ремень по туловищу: точка — (отступ, строка) спереди или (строка, v, сторона) — на боку и спине."""
    pts, outs = [], []
    for q in path:
        uv, k = (on_body(*q), -1 if q[0] < 0 else 1) if len(q) == 2 else ((level(q[0]), q[1]), q[2])
        for to, p in ((pts, BODY.at(*uv)), (outs, BODY.normal(*uv))):
            to.append(Vector((p.x * k * s, p.y, p.z)))
    return ribbon(a, key, pts, outs, w, t)


def frame4(a, key, c, n, w, h, b, t, turn=0.0, sink=2.0):
    """Рамка пряжки w × h с полосой b: четыре угла, turn — поворот в градусах."""
    n, y, x = basis(n)
    k, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ex, ey = x * k + y * q, y * k - x * q
    c = Vector(c)
    verts = [tuple(c + ex * i * (w / 2 - d) + ey * j * (h / 2 - d) + n * z) for d, z in ((0, -sink), (0.8, t), (b, t), (b + 0.6, -sink)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return solid(a, key, verts, [[4 * m + i, 4 * m + (i + 1) % 4, 4 * ((m + 1) % 4) + (i + 1) % 4, 4 * ((m + 1) % 4) + i] for m in range(4) for i in range(4)])


def b_tint(a, i, key, cut):
    """Грани cut детали i — отдельной деталью краски key точно на месте: без щелей, скрытое под ними отсекается."""
    bm, _, _, group = a.parts[i]
    new = bmesh.new()
    for f in cut:
        new.faces.new([new.verts.new(v.co) for v in f.verts])
    bmesh.ops.delete(bm, geom=cut, context="FACES")
    new.normal_update()
    a.parts.append((new, key, None, group))


def mitre(p, o):
    """Стороны поперёк замкнутого пути, на изломах — по биссектрисе; смотрят внутрь плиты."""
    n, res = len(p), []
    for i in range(n):
        e0, e1 = (o[i].cross((p[k % n] - p[k - 1]).normalized()).normalized() for k in (i, i + 1))
        res.append((e0 + e1) / max(0.35, 1 + e0.dot(e1)))
    c = sum(p, Vector()) / n
    k = sum(res[i].dot(c - p[i]) for i in range(n))
    return [e if k > 0 else -e for e in res]


def edging(a, key, p, o, w, h, lip=2.8, deep=12.0, nicks=None):
    """Кант: замкнутая лента с фаской по краю плиты; h — высота над плитой в каждой точке. Наружная стенка и низ — тёмная
    толща железа. nicks — забоины: {номер отрезка: ((место 0–1, глубина), …)}."""
    n, rows = len(p), []
    for i in range(n):
        j = (i + 1) % n
        rows.append((p[i], o[i], w[i], h[i], 0.0))
        rows += [(p[i].lerp(p[j], f), o[i].lerp(o[j], f).normalized(), lerp(w[i], w[j], f), lerp(h[i], h[j], f), d) for f, d in (nicks or {}).get(i, ())]
    p, o = [q[0] for q in rows], [q[1] for q in rows]
    n, verts = len(rows), []
    for i, (e, (_, _, w, h, d)) in enumerate(zip(mitre(p, o), rows)):
        z = 0.8 * ((i * 5) % 3 - 1)  # край чуть неровный, помятый
        verts += [tuple(p[i] + e * x + o[i] * y) for x, y in ((d * 0.8 - lip - 4.5, -deep), (d - lip - 0.4 + z, h - 1.4 - d * 0.3), (w, h * 0.78 + z), (w + 0.8, -3))]
    faces = [[4 * i + j, 4 * i + (j + 1) % 4, 4 * ((i + 1) % n) + (j + 1) % 4, 4 * ((i + 1) % n) + j] for i in range(n) for j in range(4)]
    k = solid(a, key, verts, faces)
    bm = a.parts[k][0]
    bm.verts.index_update()
    b_tint(a, k, "b_steelD", [f for f in bm.faces if {q.index % 4 for q in f.verts} in ({0, 1}, {0, 3})])
    return k


def flat(pad, u, v):
    """Точка на грани плиты (сетка гранёная — грани чуть ниже гладкой кривой)."""
    i, j = min(int(u), pad.nu - 1), min(int(v), pad.nv - 1)
    q = [Vector(pad.rows[i + m][j]).lerp(Vector(pad.rows[i + m][j + 1]), v - j) for m in (0, 1)]
    return q[0].lerp(q[1], u - i)


def b_cone(a, p, n, tip, r):
    """Шип: короткий толстый конус в шесть граней, основание лежит на плите (n — её нормаль), вокруг — тёмный воротник; одна грань —
    к свету."""
    n, u, v = basis(n)
    ring = [(u * math.cos(k) + v * math.sin(k)) for k in (math.tau * (i + 0.5) / 6 for i in range(6))]
    pts = [tuple(p + e * r * q + n * h) for q, h in ((1.16, -4), (1, 3.0)) for e in ring] + [tuple(tip)]
    k = solid(a, "b_spike", pts, [[j, (j + 1) % 6, 6 + (j + 1) % 6, 6 + j] for j in range(6)] + [[6 + j, 6 + (j + 1) % 6, 12] for j in range(6)] + [list(range(6))])
    bm = a.parts[k][0]
    bm.verts.index_update()
    bm.normal_update()
    cone = [f for f in bm.faces if any(q.index == 12 for q in f.verts)]
    lit = max(cone, key=lambda f: f.normal.dot(Vector((-0.45, -0.5, 0.74))))
    collar = [f for f in bm.faces if f not in cone]
    b_tint(a, k, "b_lameR", collar)
    b_tint(a, k, "b_spikeL", [lit])


def octa(x0, x1, c0, c1, r, k=0.3):
    dx, dc = (x1 - x0) * k, (c1 - c0) * k
    return [(x0, c0 + dc, r), (x0 + dx, c0, r), (x1 - dx, c0, r), (x1, c0 + dc, r), (x1, c1 - dc, r), (x1 - dx, c1, r), (x0 + dx, c1, r), (x0, c1 - dc, r)]


def b_loft(a, key, rings):
    """Рукав одной деталью: сечения сверху вниз, срез закрыт, верх открыт — он под плитой."""
    n, m = len(rings), len(rings[0])
    faces = [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(n - 1) for j in range(m)]
    return solid(a, key, [q for r in rings for q in r], faces + [[n * m - 1 - j for j in range(m)]])
