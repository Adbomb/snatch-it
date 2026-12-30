"""Дракон (босс 10, D142): масштаб модели, общие формы и скелет. В игре нет.

Точки — как у всех новых боссов: (отступ от середины вида спереди 413, + — левый бок; столбец вида сбоку; строка листа), морда в −y,
земля — строка 1060. Масштаб KP: рост 630 точек листа — 10,4 стада; SIZE — во сколько раз крупнее он будет в игре (старый дракон: рост 36,9,
размах крыльев 46,8 стада; новый при SIZE 4 — 41,6; крылья с 2026-12-30 в полтора раза больше листа).
RIG — подвижные части {часть: (родитель, точка вращения)}, 36 штук (предел владельца — 36).
Формы: solid — любая замкнутая деталь, tile — плита с фаской по поверхности, scale — чешуя внахлёст по туловищу, loft — рог ступенями,
thorn — шип, strip — кант. grad — запомнить, где у детали корень и конец: по нему краски ведут от тёмного к светлому.
Зависит от: boss_parts2.py (Trunk, basis), d107_boss_kit.py, art_style.py.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bosses2"))
import dragon_skin as SKIN  # noqa: E402

import boss_parts2 as P  # noqa: E402
from boss_parts2 import H, KIT, M, SIDES, V, basis, lerp  # noqa: E402,F401

KP, SIZE = 0.0165, 4.0
KIT.setup(KP, 1500, 1060)
KIT.CFG["YK"] = 1.0
KIT.BUDGET = 12000  # владелец 2026-12-29
WING_ROOT, WING_BIG = Vector(SKIN.ROOT), SKIN.BIG  # плечо крыла и во сколько раз крыло больше листа (владелец 2026-12-30)

RIG = {"Pelvis": (None, (0, 1640, 850)), "Torso": ("Pelvis", (0, 1590, 790)), "Neck": ("Torso", (0, 1520, 650)), "Head": ("Neck", (0, 1400, 605)),
       "Jaw": ("Head", (0, 1378, 622)), "BrowL": ("Head", (34, 1345, 566)), "BrowR": ("Head", (-34, 1345, 566)), "LidL": ("Head", (31, 1372, 602)),
       "LidR": ("Head", (-31, 1372, 602)), "PadL": ("Torso", (120, 1540, 640)), "PadR": ("Torso", (-120, 1540, 640)),
       "ArmUpperL": ("Torso", (140, 1545, 690)), "ArmLowerL": ("ArmUpperL", (190, 1545, 800)), "HandL": ("ArmLowerL", (214, 1496, 892)),
       "ArmUpperR": ("Torso", (-140, 1545, 690)), "ArmLowerR": ("ArmUpperR", (-190, 1545, 800)), "HandR": ("ArmLowerR", (-214, 1496, 892)),
       "LegUpperL": ("Pelvis", (70, 1668, 836)), "LegLowerL": ("LegUpperL", (100, 1624, 940)), "FootL": ("LegLowerL", (100, 1701, 1018)),
       "LegUpperR": ("Pelvis", (-70, 1668, 836)), "LegLowerR": ("LegUpperR", (-100, 1624, 940)), "FootR": ("LegLowerR", (-100, 1701, 1018)),
       **{n + t: (up + (t if up != "Torso" else ""), (k * p[0], *p[1:])) for t, k in (("L", 1), ("R", -1)) for n, up, p in (
           ("WingArm", "Torso", SKIN.ROOT), ("WingFore", "WingArm", SKIN.grown(SKIN.ELBOW)), ("Finger1", "WingFore", SKIN.grown(SKIN.WRIST)), ("Finger2", "WingFore", SKIN.grown(SKIN.WRIST)))},
       "Tail1": ("Pelvis", (0, 1700, 838)), "Tail2": ("Tail1", (0, 1753, 896)), "Tail3": ("Tail2", (0, 1807, 939)), "Tail4": ("Tail3", (0, 1861, 971)),
       "Club": ("Tail4", (0, 1918, 989.5))}

# туловище от затылка до таза: (верх, низ, полуширина); по нему ложатся чешуя, шипы и горло
BODY = P.Trunk([((1388, 556), (1372, 664), 36), ((1430, 541), (1402, 676), 50), ((1475, 544), (1424, 692), 58), ((1517, 558), (1434, 712), 66),
                ((1556, 580), (1441, 738), 78), ((1594, 606), (1446, 770), 90), ((1635, 648), (1456, 805), 97), ((1668, 695), (1482, 842), 92),
                ((1700, 748), (1518, 878), 80), ((1733, 800), (1562, 908), 68), ((1766, 846), (1612, 926), 56)])

GRAD = {}  # номер детали → (корень, конец) в студах


def grad(a, p0, p1, n=1):
    """Последние n деталей: краска ведёт от корня p0 (0) к концу p1 (1)."""
    for i in range(len(a.parts) - n, len(a.parts)):
        GRAD[i] = (V(*p0), V(*p1))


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


def solid(a, key, verts, faces, s=1):
    """Цельная (в том числе вогнутая) замкнутая деталь по точкам листа."""
    bm = bmesh.new()
    vs = [bm.verts.new(V(s * p[0], p[1], p[2])) for p in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    a._add(bm, key, None, None)
    return len(a.parts) - 1


def whole(a, key, verts, faces):
    """Цельная деталь через середину: точки левой половины (отступ ≥ 0), точки на середине — общие."""
    n, back = len(verts), {}
    pts = list(verts)
    for i, p in enumerate(verts):
        back[i] = i
        if p[0]:
            back[i] = len(pts)
            pts.append((-p[0], p[1], p[2]))
    k = solid(a, key, pts, faces + [[back[i] for i in reversed(f)] for f in faces])
    a.parts[k][0].verts.index_update()
    return k, back, n


def tint(a, i, key, cut):
    """Грани cut детали i — отдельной деталью краски key точно на месте."""
    bm, _, _, group = a.parts[i]
    new = bmesh.new()
    for f in cut:
        new.faces.new([new.verts.new(v.co) for v in f.verts])
    bmesh.ops.delete(bm, geom=cut, context="FACES")
    new.normal_update()
    a.parts.append((new, key, None, group))
    if i in GRAD:
        GRAD[len(a.parts) - 1] = GRAD[i]


def inset(q, d):
    """Плоский многоугольник, сдвинутый внутрь на d; вогнутые углы можно."""
    n = len(q)
    turn = sum(q[i][0] * q[(i + 1) % n][1] - q[(i + 1) % n][0] * q[i][1] for i in range(n))
    e = [(Vector(q[(i + 1) % n]) - Vector(q[i])).normalized() for i in range(n)]
    nor = [Vector((-k.y, k.x)) * (1 if turn > 0 else -1) for k in e]
    return [tuple(Vector(q[i]) + (nor[i - 1] + nor[i]) * (d / max(0.35, 1 + nor[i - 1].dot(nor[i])))) for i in range(n)]


def tile(a, key, at, pts, h, cut=2.5, deep=10.0, s=1, lift=None, flat=0.85):
    """Плита с фаской: pts — контур в точках поверхности (p, q), at(p, q, h) — точка над поверхностью; lift(p, q) — добавка к высоте."""
    more = lift or (lambda p, q: 0.0)
    n, top = len(pts), [Vector(at(p, q, h + more(p, q))) for p, q in inset(pts, cut)]
    c = sum(top, Vector()) / n  # лицо плиты — плоскость: иначе выпуклая поверхность складывает его веером
    nor = sum(((top[i] - c).cross(top[(i + 1) % n] - c) for i in range(n)), Vector()).normalized()
    top = [p - nor * (p - c).dot(nor) * flat for p in top]
    verts = [tuple(p) for p in top] + [at(p, q, h + more(p, q) - cut) for p, q in pts] + [at(p, q, -deep) for p, q in pts]
    faces = [list(range(n)), [2 * n + i for i in reversed(range(n))]]
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, n + j, n + i], [n + i, n + j, 2 * n + j, 2 * n + i]]
    return solid(a, key, verts, faces, s)


def slab(a, key, at, pts, h, deep=8.0, s=1, gap=0.06):
    """Гранёная плитка без фаски, лежит плотно: pts — углы в точках поверхности, h — высота углов (одна или по углам), gap — щель к соседям."""
    n = len(pts)
    hs = h if isinstance(h, (list, tuple)) else [h] * n
    c = sum((Vector(p) for p in pts), Vector((0, 0))) / n
    pts = [tuple(Vector(p).lerp(c, gap)) for p in pts]
    H(a, key, [at(*p, z) for p, z in zip(pts, hs)] + [at(*p, -deep) for p in pts], s)


def scale(a, key, trunk, quad, h0, h1, s=1, both=False, deep=-3.0, ridge=0.0):
    """Чешуя внахлёст: quad — (u, v) корня a, b и свободного края b, a; h0 — высота у корня, h1 — у края: край нависает над следующей."""
    if not crisp(a, lambda d: scale_once(a, key, trunk, quad, h0, h1 + d, s, both, deep, ridge + d)):
        print("DRAGON_BENT", key, a.group, quad)
    (a0, b0, b1, a1) = quad
    mid = [tuple(trunk.at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) for p, q in ((a0, b0), (a1, b1))]
    grad(a, *[(0 if both else s * m[0], m[1], m[2]) for m in mid])


def crisp(a, make):
    """Собрать деталь make(d); если грани легли почти в одну плоскость и оболочка вышла невыпуклой — ещё раз, чуть выше."""
    for d in (0.0, 0.25, 0.5, 0.8, -0.3, 1.1, -0.6):
        n = len(a.parts)
        make(d)
        if all(f.normal.dot(v.co - f.calc_center_median()) < 0.8e-4 for bm, *_ in a.parts[n:] for f in bm.faces for v in bm.verts):
            return True
        if d != -0.6:
            for bm, *_ in a.parts[n:]:
                bm.free()
            del a.parts[n:]
    return False


def scale_once(a, key, trunk, quad, h0, h1, s, both, deep, ridge):
    (a0, b0, b1, a1), pts = quad, []
    for (u, v), (u1, v1), h in ((a0, b0, h0), (a1, b1, h1)):
        lo, hi = min(v, v1), max(v, v1)
        ks = [0.0] + [(j - v) / (v1 - v) for j in range(math.ceil(lo + 0.3), math.floor(hi - 0.3) + 1)] + [1.0]
        for k in ks:
            w, z = lerp(u, u1, k), lerp(v, v1, k)
            e = ridge * max(0.0, 1 - z) + (0.4 if 0 < k < 1 else 0.0)  # на изломе — чуть выше: грани не ложатся в одну плоскость
            pts += [trunk.up(w, z, deep)]
            pts += [trunk.up(w, z, h + e)] if h == h0 else [trunk.up(w - (u1 - u) * 0.16, z, h + e), trunk.up(w, z, h + e - 5.0)]  # фаска по краю
    M(a, key, pts) if both else H(a, key, pts, s)


class Limb:
    """Гранёная конечность или хвост: rings — (центр, ось, куда смотрит v = 0, полуширина вбок, полувысота к лицу). u — номер сечения, v — восьмушка
    круга от лица к наружному боку: 0 лицо, 2 наружу, 4 тыл, 6 к середине. Годится для scale и tile вместо туловища."""

    def __init__(self, rings):
        self.rings = []
        for c, axis, face, w, d in rings:
            axis = Vector(axis).normalized()
            face = Vector(face)
            face = (face - axis * face.dot(axis)).normalized()
            side = axis.cross(face)
            self.rings.append((Vector(c), face, side if side.x > 0 else -side, w, d))

    def corner(self, i, v):
        c, face, side, w, d = self.rings[i]
        t = math.tau * v / 8
        return c + face * d * math.cos(t) + side * w * math.sin(t)

    def at(self, u, v):
        i, j = min(max(int(math.floor(u)), 0), len(self.rings) - 2), math.floor(v)
        p, q = (self.corner(k, j).lerp(self.corner(k, j + 1), v - j) for k in (i, i + 1))
        return p.lerp(q, u - i)

    def normal(self, u, v):
        n = (self.at(u + 0.1, v) - self.at(u - 0.1, v)).cross(self.at(u, v + 0.3) - self.at(u, v - 0.3)).normalized()
        i = min(max(int(math.floor(u)), 0), len(self.rings) - 2)
        return n if n.dot(self.at(u, v) - self.rings[i][0].lerp(self.rings[i + 1][0], u - i)) > 0 else -n

    def up(self, u, v, h):
        return tuple(self.at(u, v) + self.normal(u, v) * h)

    def core(self, a, key, i, k, s=1, both=False, fat=1.0):
        """Тело между сечениями i и k."""
        pts = [tuple(self.rings[n][0].lerp(self.corner(n, v), fat)) for n in range(i, k + 1) for v in range(8)]
        M(a, key, pts) if both else H(a, key, pts, s)
        p, q = self.rings[i][0], self.rings[k][0]
        grad(a, (0 if both else s * p.x, p.y, p.z), (0 if both else s * q.x, q.y, q.z))


def ball(a, key, c, r, s=1, squash=(1, 1, 1), both=False):
    """Гранёный шар в суставе: в любом сгибе щели нет."""
    c, k = Vector(c), (1 + math.sqrt(5)) / 2
    pts = []
    for i in (-1, 1):
        for j in (-k, k):
            for e in ((0, i, j), (i, j, 0), (j, 0, i)):
                e = Vector(e).normalized() * r
                pts.append(tuple(c + Vector((e.x * squash[0], e.y * squash[1], e.z * squash[2]))))
    M(a, key, pts) if both else H(a, key, pts, s)


def ring(p, d, w, h, side, six=True):
    """Сечение: шесть (ребро по ширине) или четыре точки ромбом; w, h — полуразмеры."""
    d = Vector(d).normalized()
    u = Vector(side)
    u = (u - d * u.dot(d)).normalized()
    v = d.cross(u)
    cut = ((1, 0), (0.5, 0.87), (-0.5, 0.87), (-1, 0), (-0.5, -0.87), (0.5, -0.87)) if six else ((1, 0), (0, 1), (-1, 0), (0, -1))
    return [tuple(Vector(p) + u * x * w + v * y * h) for x, y in cut]


def loft(a, keys, pts, ws, hs, s=1, side=(1, 0, 0), step=1.0, six=True, tip=True):
    """Рог, палец, коготь: звенья по точкам. step > 1 — следующее звено у начала шире прежнего конца: ступени; tip — последняя точка — остриё."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    keys = [keys] * (n - 1) if isinstance(keys, str) else keys
    run = [0.0]
    for i in range(n - 1):
        run.append(run[-1] + (pts[i + 1] - pts[i]).length)
    for i in range(n - 1):
        end = tip and i == n - 2
        d0 = pts[i + 1] - pts[max(i - 1, 0)]
        k = step if 0 < i and not end else 1.0
        q = ring(pts[i], d0, ws[i] * k, hs[i] * k, side, six)
        q += [tuple(pts[-1])] if end else ring(pts[i + 1], pts[min(i + 2, n - 1)] - pts[i], ws[i + 1], hs[i + 1], side, six)
        H(a, keys[i], q, s)
        d = (pts[i + 1] - pts[i]) / (run[i + 1] - run[i])
        p0, p1 = pts[i] - d * run[i], pts[i] + d * (run[-1] - run[i])
        grad(a, (s * p0.x, p0.y, p0.z), (s * p1.x, p1.y, p1.z))


def thorn(a, key, base, tip, w, h=None, s=1, up=(0, 0, 1), sink=5.0, both=False):
    """Прямой гранёный шип: четыре грани от ромба в основании."""
    base, tip = Vector(base), Vector(tip)
    d = (tip - base).normalized()
    side = d.cross(Vector(up))
    q = ring(base - d * sink, d, w, h or w, side, False) + [tuple(tip)]
    M(a, key, q) if both else H(a, key, q, s)
    grad(a, (s * base.x, base.y, base.z), (s * tip.x, tip.y, tip.z))


def strip(a, key, path, outs, w, t, sink=3.0, s=1, k=0.78):
    """Кант: брусок с фаской вдоль пути; outs — наружу, w — ширина, t — толщина."""
    path, outs = [Vector(p) for p in path], [Vector(o).normalized() for o in outs]
    n, verts = len(path), []
    for i, (p, o) in enumerate(zip(path, outs)):
        e = o.cross((path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()).normalized()
        z = w[i] if isinstance(w, (list, tuple)) else w
        verts += [tuple(p + e * x * z / 2 + o * y) for x, y in ((1, -sink), (k, t), (-k, t), (-1, -sink))]
    faces = [[4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j] for i in range(n - 1) for j in range(4)]
    return solid(a, key, verts, faces + [[0, 1, 2, 3], [4 * n - 4 + j for j in (3, 2, 1, 0)]], s)


def bolt(a, key, p, n, r=5.0, s=1, h=0.6, sides=6):
    P.rivet(a, p, n, r, s, key, h, sides)
