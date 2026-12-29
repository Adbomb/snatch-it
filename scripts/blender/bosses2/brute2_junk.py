"""Барахольщик (босс 2, D142): хлам на рюкзаке — всё, что торчит, висит и крутится.

Подвижное: GearSack — золотая шестерня спереди (ось GEAR_AXIS через точку RIG); LampL, LampR — фонари на кольцах, качаются на крючках;
Pans — сковорода на звене цепи, висит на штыре; Ladle — медный ковш на крючке под пружиной. Остальное едет с рюкзаком (Sack): вторая шестерня, труба
с коленом, бочка, змеевик, медный и чугунный котелки, жестяной свёрток, обрезки труб, маслёнка с кольцом, банка, ключи, гаечный ключ,
кронштейны фонарей.
Формы: spin — тело вращения с краской на каждый пояс, wire — прут по точкам, hoop — кольцо, gear — шестерня одной деталью, bend — колено.
Мелкий рельеф нарисован: fire — огонь за стеклом (свечение) и сетка, lit — бронза с отсветом огня, disc — шестерни, winding — змеевик,
polish — круглый металл (блики, канавки, ржавчина), barrel — бочка, oiler — маслёнка, cast — чугунный котелок, skillet — сковорода изнутри,
forged — гаечный ключ, iron — дыра в ручке сковороды, beam — балки фонарей: кромка железных пластин и болты.
Зависит от: boss_parts2.py, brute2_forms.py (RIG, solid, b_tint), brute2_paint.py.
"""

import math
import os
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import H, V, basis  # noqa: E402

import brute2_paint as paint  # noqa: E402
from brute2_forms import RIG, b_tint, solid  # noqa: E402
from brute2_paint import KP  # noqa: E402

GEAR_AXIS = Vector((0.2, -0.98, 0)).normalized()  # ось большой шестерни: вперёд и чуть к левому боку
GEAR2 = (Vector((66, 1698, 346)), Vector((0.12, -1, 0)).normalized())  # вторая шестерня: середина, ось
# фонарь: куда свисает (к низу чуть наружу), место огня вниз от крючка
HANG = {"L": Vector((0.07, 0, 1)).normalized(), "R": Vector((-0.2, -0.08, 1)).normalized()}
GUARD = {"L": (0.77, 0.64, 0), "R": (0.9, -0.43, 0)}  # куда разведены дужки: на всех видах листа обе — по бокам стекла
FLAME = 97
KEY = Vector((-0.35, -0.62, 0.7))  # откуда главный свет (оси модели)
COIL = (Vector((116, 1826, 548)), Vector((118, 1845, 652)))  # змеевик: верх, низ
TURN, SKEW = 6, 3.0  # витков, их наклон
DRUM = (Vector((51, 1742, 375)), Vector((37, 1742, 497)))  # бочка: верх, низ
# раструбы: середина, наружу, радиус, краска обода; чёрная дыра и светлый обод нарисованы на торце
HOLES = {
    "stack": (Vector((178, 1739, 331)), Vector((0.88, 0.29, -0.38)).normalized(), 16.5, "A89E90"),
    "pot": (Vector((86, 1653, 376)), Vector((0.24, 0.2, -1)).normalized(), 34, "A09688"),
    "kettle": (Vector((101, 1794, 420)), Vector((0.05, 0.1, -1)).normalized(), 26, "E8A05C"),
    "stub1": (Vector((-3, 1756, 402)), Vector((0.03, 1, 0.02)).normalized(), 18, "F0A05A"),
    "stub2": (Vector((-101, 1748, 404)), Vector((-0.5, 0.84, -0.14)).normalized(), 18, "F0A05A"),
    "roll": (Vector((42, 1822, 588)), Vector((1, 0, 0.05)).normalized(), 26.5, "A89E90"),
}
PAN, PAN_TOP = (Vector((146, 1776, 765)), Vector((0.86, 0.5, -0.12)).normalized()), (145, 1788, 694)  # сковорода: середина, куда смотрит; конец ручки
LADLE, LADLE_TOP = (Vector((146, 1868, 738)), Vector((0.55, 0.8, -0.22)).normalized()), (148, 1861, 680)  # ковш
FLASK, CAN = Vector((-129, 1800, 658)), Vector((-112, 1800, 748))  # маслёнка и жестяная банка под ней: верх
DOWN = Vector((0, 0, 1))
WRENCH = (Vector((-108, 1604, 448)), Vector((-150, 1596, 379)))  # гаечный ключ: низ ручки, рожок
# балки фонарей от крючка к чемоданам (отступ — без знака): левая с коленом уходит в красный, правая — в серый спереди
BEAMS = {"L": ((205, 1722, 414), (162, 1735, 440), (142, 1762, 486)), "R": ((204, 1615, 409), (124, 1622, 457))}
BOLTS = [(s * p.x, p.y + k, p.z) for side, s, places in (("L", 1, (0.14, 0.92)), ("R", -1, (0.1, 0.62)))
         for p in (Vector(BEAMS[side][0]).lerp(Vector(BEAMS[side][1]), f) for f in places) for k in (-5.5, 5.5)]


# ── формы ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def spin(a, c, axis, rows, n=8, turn=0.5, slant=0.0):
    """Тело вращения: rows — (радиус, вдоль оси, краска пояса до следующего ряда; у последнего — краска торца). Радиус 0 — остриё;
    slant — наклон поясов. Торцы плоские, форма замкнута."""
    axis, u, v = basis(axis)
    c = Vector(c)
    bm = bmesh.new()
    ink = bm.faces.layers.int.new("ink")
    keys, rings = [], []

    def face(vs, key):
        if key not in keys:
            keys.append(key)
        bm.faces.new(vs)[ink] = keys.index(key)
    for r, d, _ in rows:
        k = 1 if r == 0 else n
        rings.append([bm.verts.new(V(*(c + axis * (d + slant * math.cos(t)) + (u * math.cos(t) + v * math.sin(t)) * r)))
                      for t in (math.tau * (i + turn) / n for i in range(k))])
    for (p, q), (_, _, key) in zip(zip(rings, rings[1:]), rows):
        for i in range(n):
            j = (i + 1) % n
            face(list(dict.fromkeys((p[i % len(p)], p[j % len(p)], q[j % len(q)], q[i % len(q)]))), key)
    for ring, key in ((rings[0], rows[0][2]), (rings[-1], rows[-1][2])):
        if len(ring) > 1:
            face(ring, key)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    a._add(bm, keys[0], None, None)
    i = len(a.parts) - 1
    for k, key in list(enumerate(keys))[1:]:
        b_tint(a, i, key, [f for f in bm.faces if f[ink] == k])
    return i


def wire(a, key, pts, w, up, sides=4, t=None):
    """Прут по точкам: w — ширина в каждой точке (или одна на всех), t — толщина вдоль up; три грани — ребром от up наружу."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    w = w if isinstance(w, (list, tuple)) else [w] * n
    cut = ((0.5, 0.5), (-0.5, 0.5), (-0.5, -0.5), (0.5, -0.5)) if sides == 4 else ((0.5, 0), (-0.5, 0.5), (-0.5, -0.5))
    verts = []
    for i, p in enumerate(pts):
        d0, d1 = (pts[max(i, 1)] - pts[max(i, 1) - 1]).normalized(), (pts[min(i, n - 2) + 1] - pts[min(i, n - 2)]).normalized()
        d = (d0 + d1).normalized()
        e = Vector(up)
        e = (e - d * e.dot(d)).normalized()
        s = d.cross(e) / max(0.5, d.dot(d1))
        verts += [tuple(p + s * x * w[i] + e * y * (t or w[i])) for x, y in cut]
    m = sides
    faces = [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(n - 1) for j in range(m)]
    return solid(a, key, verts, faces + [list(range(m)), [n * m - 1 - j for j in range(m)]])


def hoop(a, key, c, nor, r, w, n=8, long=1.0, up=(0, 0, 1), turn=0.5, t=None):
    """Кольцо с тремя гранями: ребро наружу, плоская сторона внутрь; long — вытянуто вдоль up."""
    nor, u, v = basis(nor, up)
    c, t = Vector(c), t or w * 1.15
    verts = []
    for i in range(n):
        k = math.tau * (i + turn) / n
        verts += [tuple(c + (u * math.cos(k) * long + v * math.sin(k)) * (r + x * w) + nor * y * t) for x, y in ((0.5, 0), (-0.5, 0.5), (-0.5, -0.5))]
    faces = [[i * 3 + j, i * 3 + (j + 1) % 3, (i + 1) % n * 3 + (j + 1) % 3, (i + 1) % n * 3 + j] for i in range(n) for j in range(3)]
    return solid(a, key, verts, faces)


def lace(p, q):
    """Лента граней между двумя кольцами точек: (угол, номер точки) по порядку; шаг делает то кольцо, чья следующая точка ближе."""
    p, q = (r + [(r[0][0] + math.tau, r[0][1])] for r in (p, q))
    faces, i, j = [], 0, 0
    while i < len(p) - 1 or j < len(q) - 1:
        if j == len(q) - 1 or (i < len(p) - 1 and p[i + 1][0] <= q[j + 1][0]):
            faces.append([p[i][1], p[i + 1][1], q[j][1]])
            i += 1
        else:
            faces.append([p[i][1], q[j + 1][1], q[j][1]])
            j += 1
    return faces


def gear(a, key, c, axis, tip, root, hole, teeth, inner, t, spokes, hub, turn=0.0):
    """Шестерня: обод с зубьями одной деталью — лицо в одной плоскости, к спине каждый зуб сходит клином; отверстие — inner граней.
    Спицы плоские, к ободу шире, ребром назад; hub — радиус, куда они входят."""
    axis, u, v = basis(axis)
    c = Vector(c)
    step = math.tau / teeth

    def at(k, r, d):
        return tuple(c + (u * math.cos(k) + v * math.sin(k)) * r + axis * d)
    big = [i * step + turn + e * 0.29 * step for i in range(teeth) for e in (-1, 1)]
    tips = [i * step + turn + e * 0.2 * step for i in range(teeth) for e in (-1, 1)]
    mid = [i * step + turn for i in range(teeth)]
    small = [(i + 0.5) * math.tau / inner + turn for i in range(inner)]
    near = hole / math.cos(math.pi / inner)
    rows = ((big, root, t / 2), (tips, tip, t / 2), (mid, root, -t / 2), (small, near, t / 2), (small, near, -t / 2))
    verts, ids = [], []
    for ks, r, d in rows:
        ids.append(list(range(len(verts), len(verts) + len(ks))))
        verts += [at(k, r, d) for k in ks]
    face, top, back, hole_f, hole_b = ids
    faces = lace(list(zip(big, face)), list(zip(small, hole_f))) + lace(list(zip(mid, back)), list(zip(small, hole_b)))
    faces += [[hole_f[i], hole_f[i - 1], hole_b[i - 1], hole_b[i]] for i in range(inner)]
    for i in range(teeth):
        l, r, b, nxt = face[2 * i], face[2 * i + 1], back[i], (i + 1) % teeth
        faces += [[l, r, top[2 * i + 1], top[2 * i]], [top[2 * i], top[2 * i + 1], b], [l, top[2 * i], b], [top[2 * i + 1], r, b], [r, face[2 * nxt], back[nxt], b]]
    solid(a, key, verts, faces)
    for i in range(spokes):
        k = math.tau * i / spokes + turn
        e = u * math.cos(k) + v * math.sin(k)
        s = axis.cross(e)
        pts = []
        for r, w in ((hub, 4.6), (hole + 3, 7.6)):
            p = c + e * r
            pts += [tuple(p + s * w + axis * t * 0.2), tuple(p - s * w + axis * t * 0.2), tuple(p - axis * t * 0.4)]
        H(a, key, pts)


def bend(a, key, path, rs, n):
    """Колено трубы: сечения по биссектрисам изломов, на конце — раструб."""
    pts, m = [], len(path)
    for i, p in enumerate(path):
        _, u, v = basis(path[min(i + 1, m - 1)] - path[max(i - 1, 0)], (0, 1, 0))
        pts += [tuple(p + (u * math.cos(t) + v * math.sin(t)) * rs[i]) for t in (math.tau * (k + 0.5) / n for k in range(n))]
    faces = [[i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j] for i in range(m - 1) for j in range(n)]
    k = solid(a, key, pts, faces + [list(range(n)), [m * n - 1 - j for j in range(n)]])
    bm = a.parts[k][0]
    bm.verts.index_update()
    b_tint(a, k, "j_mouth", [f for f in bm.faces if all(q.index >= m * n - n for q in f.verts)])


# ── краски ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def spot(p, down):
    """Точка листа и направление (отступ, столбец, строка) — в стадах, в осях модели."""
    return V(*p), Vector((down.x, down.y, -down.z)).normalized()


def old(mat, key):
    """Общий металл; возвращает кисть и готовый цвет — поверх ложится свой рисунок."""
    paint.hand_metal(mat, *paint.METAL[key], paint.HAND[key])
    q = paint.Brush(mat)
    return q, q.bsdf.inputs["Base Color"].links[0].from_socket


def fix(q, col):
    q.put(q.bsdf.inputs["Base Color"], col)
    q.put(q.bsdf.inputs["Emission Color"], col)


def groove(q, col, x, places, wide, dark, light):
    """Канавки поперёк x: тёмная черта и светлый валик за ней; места и ширина — в точках листа."""
    for m in places:
        col = q.mix(q.times(q.smooth(q.math("ABSOLUTE", q.add(x, -m - 1.6 * wide)), wide, wide * 0.3), 0.4), col, light)
        col = q.mix(q.times(q.smooth(q.math("ABSOLUTE", q.add(x, -m)), wide, wide * 0.4), 0.85), col, dark)
    return col


def sheen(q, col, light, out, n, power=0.5, tight=False):
    """Блики круглого металла: три полосы вдоль тела, между ними тень. Считается по месту вокруг оси n, а не по граням — тело круглое.
    tight — старая сталь: полосы втрое уже и резче, края тела темнее."""
    n = spot((0, 0, 0), n)[1]
    u = (KEY - n * KEY.dot(n)).normalized()
    k = q.math("COSINE", q.times(q.math("ARCTAN2", q.vec("DOT_PRODUCT", out, tuple(n.cross(u))), q.vec("DOT_PRODUCT", out, tuple(u))), 3.0))
    col = q.mix(q.times(q.smooth(k, 0.5 if tight else 0.3, -1.0), 0.64 if tight else 0.55), col, q.mix(1.0, col, "6A4630", "MULTIPLY"))
    return q.mix(q.times(q.smooth(k, 0.86, 0.95) if tight else q.smooth(k, 0.0, 1.0), power), col, light)


def along(q, p, n):
    """Место вдоль оси (точки листа), расстояние до неё и вектор от неё: p — точка оси, n — направление, всё в точках листа."""
    p, n = spot(p, n)
    rel = q.vec("SCALE", q.vec("SUBTRACT", q.at, tuple(p)), scale=1 / KP)
    d = q.vec("DOT_PRODUCT", rel, tuple(n))
    out = q.vec("SUBTRACT", rel, q.vec("SCALE", tuple(n), scale=d))
    return d, q.vec("LENGTH", out), out


def hoops(q, col, d, places, half, light, dark, tone=None):
    """Обручи поперёк тела: d — место вдоль оси сверху вниз, half — полуширина; сверху светлая линия, снизу тёмная, между ними — tone."""
    for m in places:
        x = q.add(d, -m)
        if tone:
            col = q.mix(q.smooth(q.math("ABSOLUTE", x), half, half - 0.8), col, tone)
        col = q.mix(q.times(q.smooth(q.math("ABSOLUTE", q.add(x, half - 0.8)), 1.3, 0.7), 0.85), col, light)
        col = q.mix(q.times(q.smooth(q.math("ABSOLUTE", q.add(x, -half - 0.6)), 2.0, 1.2), 0.9), col, dark)
    return col


def nails(q, col, light, dark, places, size=1.0):
    """Заклёпки и болты: светлая точка с тёмной каймой."""
    for p in places:
        r = q.times(q.vec("LENGTH", q.vec("SUBTRACT", q.at, tuple(V(*p)))), 1 / (KP * size))
        col = q.mix(q.times(q.smooth(r, 3.8, 2.6), 0.75), col, dark)
        col = q.mix(q.times(q.smooth(r, 2.5, 1.7), 0.8), col, light)
    return col


def polish(*bodies, wide=1.4, rivets=(), tight=False):
    """Круглый металл: пятна ржавчины, блики вдоль тела, канавки. Тело: точка оси, направление, начало, конец, радиус, места канавок;
    wide — ширина канавки, tight — старая сталь: узкие блики."""
    def draw(mat, key):
        q, col = old(mat, key)
        _, dark, light, much, rusts = paint.METAL[key]
        col = q.mix(q.times(q.smooth(q.noise(3.4, move=31, detail=1.5, warp=0.5), 0.55, 0.63), much), col, rusts[0])
        for p, n, low, high, size, places in bodies:
            d, r, out = along(q, p, n)
            here = q.times(q.math("LESS_THAN", r, size), q.times(q.math("GREATER_THAN", d, low), q.math("LESS_THAN", d, high)))
            side = q.smooth(q.math("ABSOLUTE", q.vec("DOT_PRODUCT", q.n, tuple(spot(p, n)[1]))), 0.95, 0.8)  # на дне бликов нет
            round_ = q.mix(side, col, sheen(q, col, light, out, n, 0.7 if tight else 0.5, tight))
            col = q.mix(here, col, groove(q, round_, d, places, wide, dark, light))
        fix(q, nails(q, col, light, dark, rivets))
    return draw


def barrel(mat, key):
    """Бочка: серо-бурая сталь, узкие блики, три обруча; у обручей — ржавчина с чётким рваным краем."""
    q, col = old(mat, key)
    _, dark, light, _, rusts = paint.METAL[key]
    d, _, out = along(q, DRUM[0], DRUM[1] - DRUM[0])
    col = sheen(q, col, light, out, DRUM[1] - DRUM[0], 0.7, True)
    near = 0.0
    for m in RIBS:
        near = q.math("MAXIMUM", near, q.smooth(q.math("ABSOLUTE", q.add(d, -m)), 15, 3))
    rust = q.add(q.noise(4.2, move=31, detail=2.0, warp=0.3, src=q.at), q.times(near, 0.2))
    col = q.mix(q.times(q.smooth(rust, 0.65, 0.665), 0.9), col, q.mix(q.smooth(q.noise(5, move=7, src=q.at), 0.42, 0.55), rusts[1], rusts[0]))
    fix(q, hoops(q, col, d, RIBS, 4.0, light, dark))


def oiler(mat, key):
    """Маслёнка (ею же покрашена поварёшка): медное тело, стальные крышка и два обруча."""
    q, col = old(mat, key)
    _, dark, light, _, _ = paint.METAL[key]
    d, r, out = along(q, FLASK, DOWN)
    here = q.times(q.math("LESS_THAN", r, 40), q.times(q.math("GREATER_THAN", d, -3), q.math("LESS_THAN", d, 100)))
    body = sheen(q, col, light, out, DOWN, 0.4)
    steel = sheen(q, "6E6458", "B0A492", out, DOWN, 0.6, True)
    body = q.mix(q.smooth(d, 14, 13), body, steel)
    fix(q, q.mix(here, col, hoops(q, body, d, (33, 90), 4.6, "CDC1AF", dark, steel)))


def cast(mat, key):
    """Чугунный котелок: чёрное тело с узким бликом, у края воротника — светлая стёртая полоса."""
    q, col = old(mat, key)
    c, n, size, rim = HOLES["pot"]
    _, r, out = along(q, c, n)
    col = sheen(q, col, paint.METAL[key][2], out, n, 0.6, True)
    fix(q, q.mix(q.smooth(q.add(r, q.mid(q.noise(5, detail=1.0, src=q.at), 4)), size - 5, size - 4), col, rim))


def mouth(mat, key):
    """Раструбы: светлый обод и чёрная круглая дыра — по расстоянию до ближайшей середины."""
    q = paint.Brush(mat)
    col = "0D0705"
    for p, n, size, rim in HOLES.values():
        d, r, _ = along(q, p, n)
        near = q.math("LESS_THAN", q.add(q.math("ABSOLUTE", d), r), size + 12)
        shade = q.ramp(q.add(q.times(r, 1 / size), q.mid(q.noise(4, detail=1.0, src=q.at), 0.05)), (0.0, "0A0504"), (0.62, "0A0504"), (0.7, "2A140A"),
                       (0.76, paint.mul(rim, 0.55)), (0.84, paint.mul(rim, 0.9)), (1.0, rim), way="LINEAR")
        col = q.mix(near, col, q.mix(1.0, shade, q.mix(q.smooth(q.facing(0, 0, 1), -0.6, 0.3), "8A7060", "FFFFFF"), "MULTIPLY"))
    q.done(col, spec=0.02)


def disc(c, axis, places, wide, hole, teeth, turn=0.0, dark="0D0705", nut=0.0):
    """Шестерня: канавки по кругу; hole — радиус нарисованной дыры (или гайки цвета dark с блеском nut). По торцу зубья дорисованы
    ровными брусками: клин виден только вблизи; teeth и turn — как у gear."""
    _, u, v = basis(axis)

    def draw(mat, key):
        q, col = old(mat, key)
        _, r, out = along(q, c, axis)
        flat = q.smooth(q.math("ABSOLUTE", q.vec("DOT_PRODUCT", q.n, tuple(spot(c, axis)[1]))), 0.55, 0.65)
        cut = groove(q, col, r, places, wide, "2E1F08", "D0A85C")
        if nut:
            cut = groove(q, cut, r, (hole + 1,), 1.3, "1C0F06", "D0A85C")
        cut = q.mix(q.smooth(r, hole + 0.6, hole - 0.4), cut, q.mix(q.times(q.smooth(r, hole * 0.7, hole * 0.4), nut), dark, "D8CDBC"))
        x, y = (q.vec("DOT_PRODUCT", out, (e.x, e.y, -e.z)) for e in (u, v))
        k = q.math("FRACT", q.add(q.times(q.math("ARCTAN2", y, x), teeth / math.tau), 8.5 - turn * teeth / math.tau))
        gap = q.smooth(q.math("ABSOLUTE", q.add(k, -0.5)), 0.22, 0.28)
        rim = q.mix(gap, q.mix(0.8, col, paint.METAL[key][2]), q.mix(0.75, col, paint.METAL[key][1]))
        rim = q.mix(q.smooth(q.facing(0, 0, 1), 0.1, -0.7), rim, q.mix(1.0, rim, "7A5A44", "MULTIPLY"))
        side = q.mix(q.math("GREATER_THAN", r, places[0]), col, rim)
        fix(q, q.mix(flat, side, cut))
    return draw


def skillet(mat, key):
    """Сковорода изнутри: светлый край, тёмная стенка (нижняя светлее — на неё падает свет), дно в пятнах, по краю дна — пригар."""
    q, col = old(mat, key)
    d, r, _ = along(q, *PAN)
    r = q.add(q.times(r, 1 / 31.5), q.mid(q.noise(5, move=9, detail=2.0, src=q.at), 0.35))
    spots = q.ramp(q.noise(2.6, move=17, detail=2.0, src=q.at), (0.3, "3E342C"), (0.5, "584B3F"), (0.7, "74665A"))
    burnt = q.mix(q.smooth(q.noise(1.7, move=5, detail=1.0, src=q.at), 0.42, 0.58), "2E241C", "70482C")
    floor = q.mix(q.smooth(r, 0.68, 0.84), spots, q.mix(q.smooth(r, 0.84, 0.95), burnt, "1E1713"))
    wall = q.mix(q.smooth(q.facing(0, 0, 1), -0.35, 0.6), "100B09", "3A3028")
    tone = q.mix(q.smooth(d, -4.7, -4.0), floor, wall)
    fix(q, q.mix(q.smooth(d, 4.6, 5.0), q.mix(0.85, col, tone), "7A6F62"))


def forged(mat, key):
    """Гаечный ключ: вдоль ручки — утопленная дорожка, к низу темнее."""
    q, col = old(mat, key)
    d, r, _ = along(q, WRENCH[0], WRENCH[1] - WRENCH[0])
    col = q.mix(q.smooth(d, 50, 5), col, q.mix(1.0, col, "8C7E74", "MULTIPLY"))
    long = q.times(q.smooth(d, 2, 4), q.smooth(d, 62, 60))
    col = q.mix(q.times(long, q.times(q.smooth(r, 5.2, 5.8), q.smooth(r, 7.2, 6.6))), col, "E6E0D6")
    fix(q, q.mix(q.times(long, q.smooth(r, 5.9, 5.3)), col, q.mix(1.0, col, "6E625A", "MULTIPLY")))


def iron(mat, key):
    """Железо колец и ручек: в конце ручки сковороды — дыра под кольцо."""
    q, col = old(mat, key)
    fix(q, nails(q, col, "0D0705", "241C17", [Vector(PAN_TOP) + PAN[1] * 6], 1.5))


def beam(mat, key):
    """Кованое железо кронштейнов: у балок — общая стёртая кромка железных пластин, болты; крючки тонкие, их рёбра только подсвечены."""
    q, col = old(mat, key)
    hook = 1.0
    for side, s in (("L", 1), ("R", -1)):
        p = BEAMS[side][0]
        hook = q.math("MINIMUM", hook, q.math("GREATER_THAN", q.vec("DISTANCE", q.at, tuple(V(s * (p[0] + 13), p[1], p[2] - 9))), 21 * KP))
    fix(q, nails(q, q.mix(hook, col, paint.iron_trim(q, col, 0.08)), "B8AC9C", "1A0E08", BOLTS, 1.15))


def fire(side):
    """Огонь за стеклом: бело-жёлтый посередине каждой стороны, к краям рыжий; поверх — тёмная сетка крест-накрест на четыре стороны."""
    def draw(mat, key):
        q = paint.Brush(mat)
        d, _, out = along(q, RIG["Lamp" + side][1], HANG[side])
        x, y, _ = q.split(out)
        turn = q.math("ADD", q.times(q.math("ARCTAN2", y, x), 2 / math.pi), 8.5)  # доля четверти круга: 0,5 — середина стороны
        s = q.mid(q.math("FRACT", turn), 2.0)
        h = q.times(q.add(d, -FLAME - 7), 1 / 15)
        low = q.times(q.add(d, -FLAME), 1 / 35)
        t = q.add(q.math("SQRT", q.add(q.times(q.times(s, s), 0.34), q.times(low, low))), q.mid(q.noise(9, detail=1.0, src=q.at), 0.12))
        col = q.ramp(t, (0.0, "FFFBE6"), (0.26, "FFF0B4"), (0.56, "FFD068"), (0.86, "F6A43A"), (1.0, "E08028"), way="B_SPLINE")
        wave, slope = (q.math(op, q.times(s, math.pi / 2)) for op in ("SINE", "COSINE"))
        even = q.math("SQRT", q.add(1.0, q.times(q.times(slope, slope), 1.9)))  # черта одной толщины и на гребне, и на склоне
        for k in (1, -1):
            line = q.math("DIVIDE", q.math("ABSOLUTE", q.math("SUBTRACT", h, q.times(wave, k))), even)
            col = q.mix(q.smooth(line, 0.09, 0.05), col, "5A2C0A")
        q.burn(col)
    return draw


def lit(mat, key):
    """Бронза фонаря: старый металл, канавки на колпаке и основании, тёплый отсвет огня на гранях, что смотрят на стекло."""
    q, col = old(mat, key)
    for side in "LR":
        d, r, out = along(q, RIG["Lamp" + side][1], HANG[side])
        low = q.math("GREATER_THAN", d, FLAME)
        body = q.math("LESS_THAN", r, q.add(23.5, q.times(low, 9.5)))
        col = q.mix(body, col, groove(q, sheen(q, col, paint.METAL[key][2], out, HANG[side]), d, (45, 54, 134, 143), 1.2, "24100A", "F2BE80"))
        p, down = spot(RIG["Lamp" + side][1], HANG[side])
        to = q.vec("SUBTRACT", tuple(p + down * FLAME * KP), q.at)
        near = q.smooth(q.vec("LENGTH", to), 64 * KP, 24 * KP)
        face = q.smooth(q.vec("DOT_PRODUCT", q.vec("NORMALIZE", to), q.n), -0.15, 0.75)
        col = q.mix(q.times(q.times(near, face), 0.9), col, q.vec("ADD", q.vec("SCALE", col, scale=1.5), tuple(c * 0.5 for c in paint.S.lin("E07A22"))))
    fix(q, col)


def winding(mat, key):
    """Змеевик: на гребне витка — блик, между витками — чёрная щель; витки идут с наклоном, как у пружины."""
    q, col = old(mat, key)
    d, r, out = along(q, COIL[0], COIL[1] - COIL[0])
    _, u, _ = basis(COIL[1] - COIL[0])
    lean = q.math("DIVIDE", q.vec("DOT_PRODUCT", out, (u.x, u.y, -u.z)), r)
    step = ((COIL[1] - COIL[0]).length - 9) / TURN
    col = sheen(q, col, "D06A34", out, COIL[1] - COIL[0], 0.5)
    k = q.math("FRACT", q.times(q.add(d, q.times(lean, -SKEW), -1), 1 / step))
    gap = q.math("MINIMUM", k, q.math("SUBTRACT", 1.0, k))
    col = q.mix(q.times(q.smooth(q.math("ABSOLUTE", q.add(k, -0.38)), 0.13, 0.03), 0.6), col, "F6A05C")
    col = q.mix(q.smooth(k, 0.46, 0.9), col, q.mix(1.0, col, "4A1C10", "MULTIPLY"))
    fix(q, q.mix(q.smooth(gap, 0.17, 0.09), col, "160602"))


RIBS = (4, 42, 82)  # обручи бочки
# круглые тела с бликами: стакан трубы, колено, свёрток, банка; котелок, обрезки медных труб, ковш
CUP = (Vector((124, 1720, 500)), Vector((141, 1726, 391)))
RIVETS = [HOLES["roll"][0] + HOLES["roll"][1] * d + Vector((0, y, z)) * 25.2 for d in (-15, -59, -103) for y, z in ((0.8, -0.6), (0.95, 0.3))]
TIN = ((CUP[0], CUP[1] - CUP[0], -5, 124, 40, (30, 108)), (Vector((143, 1727, 382)), Vector((11, 5, -51)), 2, 80, 40, ()),
       (*HOLES["roll"][:2], -125, 5, 40, (-7, -111)), (CAN, DOWN, 0, 60, 34, (9, 48)))
COPPER = ((*HOLES["kettle"][:2], -70, -1, 34, (-15,)), (*HOLES["stub1"][:2], -110, 0, 24, (-8,)), (*HOLES["stub2"][:2], -80, 0, 24, (-8, -18, -28)),
          (*LADLE, -36, 8.5, 35, (3,)))
# поправки росписи: золото шестерён; круглые тела — без разнобоя граней, блики по месту вокруг оси
GOLD = {"edge": "DDB868", "wear": 0.9, "shine": 0.3, "fall": 0.45, "luck": 0.12, "vary": 1.2, "brush": 0.08, "chip": 0.0, "grime": 0.6, "under": 0.36,
        "side": 0.72, "line": 0.04, "scratch": 0.25}
ROUND = {"wear": 0.95, "shine": 0.4, "fall": 0.4, "vary": 1.4, "brush": 0.08, "chip": 0.0, "grime": 0.7, "scratch": 0.15, "lift": 0.05, "luck": 0.0, "under": 0.6}
BAR = {"wear": 1.0, "shine": 0.4, "brush": 0.08, "scratch": 0.25, "chip": 0.0, "grime": 0.5}
GOLDS = ("70501F", "30200B", "A67C32", 0.14, ("66461A", "3E2A10", "70501F"))
paint.add(
    metal={"j_gear": GOLDS, "j_gear2": GOLDS,
           "j_bronze": ("6E4524", "281408", "CC9450", 0.25, ("6E3A1C", "3A1C0E", "6E4022")),
           "j_tin": ("846A4C", "281B11", "B6A084", 0.6, ("8A4420", "46220F", "84502C")),
           "j_drum": ("785E42", "22170E", "B29C7C", 0.3, ("80451F", "4C2814", "6C4E38")),
           "j_pot": ("4C3826", "170F09", "806A50", 0.3, ("5A3420", "2A1810", "4A342A")),
           "j_pan": ("48413A", "17120E", "7C7268", 0.25, ("5A3A24", "2A1A10", "463628")),
           "j_iron": ("524A42", "1A1411", "8E8478", 0.35, ("6E4628", "34221A", "56463A")),
           "j_arm": ("644632", "22140D", "927458", 0.45, ("7A4422", "3C2012", "60432C")),
           "j_steel": ("8E8880", "34302B", "C8C1B6", 0.12, ("7E6048", "4A3A2C", "7E7264")),
           "j_brass": ("8E5022", "34170A", "DC9A50", 0.3, ("74401E", "3A1E0E", "82502A")),
           "j_copper": ("984A22", "381406", "E8924C", 0.12, ("6E3216", "3A180A", "7E4020")),
           "j_coil": ("8A3412", "300D05", "CC662C", 0.0, ("5E2A12", "2C1207", "7E3C1A")),
           "j_key": ("906526", "3C270D", "CDA24C", 0.08, ("8A5C24", "4E3414", "A07430"))},
    hand={"j_gear": GOLD, "j_gear2": GOLD,
          "j_bronze": {**ROUND, "edge": "FFCF94", "fall": 0.25, "vary": 1.0, "grime": 0.5, "glow": 0.0},
          "j_tin": {**ROUND, "edge": "C6BEB0", "foot": 0.6, "grime": 0.8, "joint": 0.35},
          "j_drum": {**ROUND, "edge": "B8AA96", "grime": 0.6, "joint": 0.3},
          "j_brass": {**ROUND, "edge": "FFD48E"},
          "j_copper": {**ROUND, "edge": "FFC47E", "fall": 0.6},
          "j_coil": {**ROUND, "edge": "FFC48A", "wear": 0.8, "fall": 0.1, "vary": 0.8, "brush": 0.0, "scratch": 0.0, "grime": 0.0, "under": 0.4},
          "j_iron": {**BAR, "edge": "B4AA9C"}, "j_pot": {**ROUND, "edge": "A09688"}, "j_arm": {**BAR, "edge": "B4A48E", "wear": 0.6, "fall": 0.6, "scratch": 0.4},
          "j_key": {**BAR, "edge": "FFE6A0", "scratch": 0.12, "fall": 0.75, "vary": 1.5},
          "j_pan": {**BAR, "edge": "A89C8E", "wear": 0.7, "shine": 0.2, "fall": 0.2, "vary": 1.4, "grime": 0.7},
          "j_steel": {**BAR, "edge": "FFFAF0", "shine": 0.5, "fall": 0.5, "vary": 1.2, "side": 0.65, "line": 0.045, "grime": 0.0}},
    plain={"j_fireL": "FFC860", "j_fireR": "FFC860", "j_mouth": "2A140A"}, glow={"j_fireL": 1.5, "j_fireR": 1.5},
    own={"j_fireL": fire("L"), "j_fireR": fire("R"), "j_bronze": lit, "j_coil": winding, "j_mouth": mouth,
         "j_gear": disc(RIG["GearSack"][1], GEAR_AXIS, (45, 17, 11.5), 0.9, 5, 18, dark="6A6058", nut=0.8), "j_gear2": disc(*GEAR2, (38,), 0.9, 6.0, 14, 0.26),
         "j_pan": skillet, "j_steel": forged, "j_arm": beam, "j_iron": iron, "j_pot": cast, "j_tin": polish(*TIN, rivets=RIVETS, tight=True), "j_copper": polish(*COPPER),
         "j_brass": oiler, "j_drum": barrel})


# ── подвижные части ───────────────────────────────────────────────────────────────────────────────────────────────────
def big_gear(a):
    """Золотая шестерня: 18 зубьев, 8 спиц, ступица с гайкой; подпорка от ступицы в чемодан и прорезь под ней остаются в рюкзаке."""
    c = Vector(RIG["GearSack"][1])
    a.group = "GearSack"
    gear(a, "j_gear", c - GEAR_AXIS * 3.5, GEAR_AXIS, 57.5, 50.5, 40, 18, 12, 10.5, 8, 17)
    spin(a, c, GEAR_AXIS, [(22.5, -11, "j_gear"), (22, 2.5, "j_gear"), (0, 10, "j_gear")], 8)
    a.group = "Sack"
    wire(a, "j_iron", [c - GEAR_AXIS * 7, (58, 1602, 454)], 11, (0, 1, 0), 3)
    # тёмная прорезь в крышке зелёного чемодана: туда уходит низ шестерни
    slot = ((17, 1561, -1.1), (17, 1577, -1.1), (107, 1579, -1.1), (107, 1595, -1.1), (62, 1577, 9))
    H(a, "ironD", [(x, y, 439 + (x - 80.5) * 0.068 - (y - 1623.8) * 0.2213 + z) for x, y, z in slot])


def lamp(a, side):
    """Фонарь: кольцо на крючке, колпак с полкой, горловина, стекло с огнём, подставка с ободом, две дужки. Крупнее листа на 8 %."""
    a.group = "Lamp" + side
    p, down = Vector(RIG["Lamp" + side][1]), HANG[side]
    e = Vector(GUARD[side])
    e = (e - down * e.dot(down)).normalized()
    hoop(a, "j_iron", p + down * 11, down.cross(Vector((0.8, -0.6, 0))).cross(down), 9.5, 4.8, 5, 1.4, up=tuple(down))
    b, f = "j_bronze", "j_fire" + side
    spin(a, p, down, [(0, 20, b), (16.5, 30, b), (11, 34, b), (19.5, 45, b), (13.5, 66, b)], 7)
    spin(a, p, down, [(14, 64, f), (23, 85, f), (18.5, 123, f)], 7)
    spin(a, p, down, [(21, 121, b), (25, 132, b), (30, 138, b), (29, 148, b)], 7)
    for s in (1, -1):
        wire(a, b, [p + down * d + e * u * s for u, d in ((15, 46), (35, 55), (37, 115), (22, 133))], [7, 8, 8, 7], e * s, 3)


def pans(a):
    """Связка на левом боку: на штыре — длинное звено цепи, на нём сковорода; медный ковш — на крючке под пружиной (`coil`)."""
    a.group = "Pans"
    x, c, r = 140, 1790, 652
    hoop(a, "j_iron", (x + 2, c, r + 20), (1, 0.15, 0), 11, 5, 4, 2.4)
    o, n = PAN
    spin(a, o, n, [(34, -10, "j_iron"), (43.5, 7, "j_pan"), (31.5, -5, "j_pan")], 9)
    grasp(a, "j_iron", o, n, PAN_TOP, 36, (8, 6), (0, 6))
    a.group = "Ladle"
    o, n = LADLE
    spin(a, o, n, [(26, -36, "j_copper"), (39, 11, "j_copper"), (34, 12, "j_copper"), (26, -19, "j_copper")], 9)
    grasp(a, "j_copper", o, n, LADLE_TOP, 32, (8, 6), (3, 9))
    a.group = "Sack"
    wire(a, "j_iron", [(x - 30, c, r + 5), (x + 9, c, r + 1)], 8, (0, 0, -1))


def grasp(a, key, o, n, top, start, w, d):
    """Плоская ручка от края чаши (start — радиус) до точки top: w — полуширина у чаши и на конце, d — толщина вдоль n."""
    run, n = Vector(top) - o, Vector(n).normalized()
    lift = n * run.dot(n)
    e = (run - lift).normalized()
    s, size = n.cross(e), (run - lift).length + 6
    H(a, key, [tuple(o + e * h + lift * k + s * i * b + n * m) for h, b, k in ((start, w[0], 0), (size, w[1], 1)) for i in (-1, 1) for m in d])


# ── верх рюкзака ──────────────────────────────────────────────────────────────────────────────────────────────────────
def top_gear(a):
    """Вторая шестерня за ящиком: 14 зубьев, четыре спицы, дыра в ступице."""
    a.group = "Sack"
    c, n = GEAR2
    gear(a, "j_gear2", c, n, 51.5, 44.5, 34, 14, 9, 11, 4, 11, 0.26)
    spin(a, c, n, [(14, -9, "j_gear2"), (14, 7, "j_gear2")], 6)


def stack(a):
    """Труба: ржавый стакан с воротником, светлое колено, чёрный раструб наружу."""
    a.group = "Sack"
    low, top = CUP
    ax = (top - low).normalized()
    spin(a, low, ax, [(20.5, 0, "j_tin"), (18.5, 106, "j_tin"), (24, 110, "j_tin"), (22.5, 123, "j_tin")], 7)
    path = [top + ax * 11, Vector((149, 1729, 357)), Vector((160, 1733, 339)), HOLES["stack"][0]]
    bend(a, "j_tin", path, (13, 13.5, 14.5, HOLES["stack"][2]), 7)


def drum(a):
    """Железная бочка за красным чемоданом: края шире середины, посередине выступает обруч; ещё два обруча нарисованы."""
    a.group = "Sack"
    spin(a, DRUM[0], DRUM[1] - DRUM[0], [(42, 0, "j_drum"), (38.5, 38, "j_drum"), (42.5, 42, "j_drum"), (38.5, 96, "j_drum")], 7)


def coil(a):
    """Медная пружина на левом боку сзади: шесть витков с глубокими щелями, снизу железный стержень с крючком для ковша."""
    a.group = "Sack"
    size = (COIL[1] - COIL[0]).length - 9
    rows = [(29 if i % 2 else 20.5, size * i / (2 * TURN), "j_coil") for i in range(1, 2 * TURN)]
    spin(a, COIL[0], COIL[1] - COIL[0], [*rows, (15, size, "j_iron"), (0, size + 9, "j_iron")], 6, slant=SKEW)
    wire(a, "j_iron", [(119, 1845, 640), (120, 1848, 668), (149, 1860, 675), (149, 1861, 690)], 8, (0, 0, 1), 3)


def kettle(a):
    """Медный котелок с торчащей ручкой поварёшки: стоит на рыжем чемодане за трубой."""
    a.group = "Sack"
    top, ax, size, _ = HOLES["kettle"]
    spin(a, top, ax, [(25, -60, "j_copper"), (31.5, -25, "j_copper"), (24, -16, "j_copper"), (size, 0, "j_mouth")], 7)
    b, t = top - ax * 12, Vector((112, 1824, 380))
    wire(a, "j_brass", [b, t], 8.5, (1, 0, 0), 3)
    spin(a, t, t - b, [(9, -5, "j_brass"), (7.5, 8, "j_brass")], 5)


def pot(a):
    """Чугунный котелок с широким отогнутым воротником: стоит на зелёном чемодане между ящиком и трубой."""
    a.group = "Sack"
    top, ax, size, _ = HOLES["pot"]
    spin(a, top, ax, [(24, -62, "j_pot"), (26, -8, "j_pot"), (size - 1.5, -6, "j_pot"), (size, 0, "j_mouth")], 7)


def scrap(a):
    """Сзади: два обрезка медных труб на зелёном чемодане и жестяной свёрток под верёвками."""
    a.group = "Sack"
    for name, size in (("stub1", 58), ("stub2", 70)):
        c, n, r, _ = HOLES[name]
        spin(a, c, n, [(r - 1.5, -size, "j_copper"), (r, 0, "j_mouth")], 7)
    c, n, r, _ = HOLES["roll"]
    spin(a, c, n, [(r - 1, -118, "j_tin"), (r, 0, "j_mouth")], 7)


def cans(a):
    """Правый бок сзади: бронзовая маслёнка, за горлышко — в железном кольце; под ней жестяная банка, вдвинутая в бок ранца."""
    a.group = "Sack"
    spin(a, FLASK, DOWN, [(8.5, 0, "j_brass"), (9.5, 13, "j_brass"), (26.5, 28, "j_brass"), (26, 96, "j_brass")], 6)
    spin(a, CAN, DOWN, [(21, 0, "j_tin"), (23, 58, "j_tin")], 6)
    hoop(a, "j_iron", FLASK + Vector((0, 0, -16)), (-0.62, 0.78, 0), 17, 9, 6, 1.35, t=10)


def key(a, ring, down, side, size, k, n, bits, bow=None):
    """Ключ: кольцо, стержень ребром к зрителю, бородка; k — мера толщины, side — куда смотрит бородка, bits — зубцы: (от конца, длина),
    bow — куда вниз смотрит кольцо, если оно наклонено."""
    ring, down, side = Vector(ring), Vector(down).normalized(), Vector(side).normalized()
    bow, nor = Vector(bow or down).normalized(), down.cross(side)
    nor *= 1 if nor.x + nor.y > 0 else -1
    hoop(a, "j_key", ring, bow.cross(side), 2.6 * k, k * 1.1, n, up=tuple(bow), turn=0)
    ring = ring + (bow - down) * 2.6 * k
    wire(a, "j_key", [ring + down * 2.3 * k, ring + down * size], k * 1.45, nor, 3)
    for d, w in bits:
        p = ring + down * (size - d * k)
        H(a, "j_key", [tuple(p + side * x * k + down * y * k + nor * z * k) for x, z in ((0, -0.7), (w, -0.3), (0, 0.4)) for y in (-0.7, 0.7)])


def keys(a):
    """Большой золотой ключ на спине, на верёвке, и два поменьше под рюкзаком у левого края."""
    a.group = "Sack"
    key(a, (8, 1872.5, 724), (0, -0.03, 1), (-1, 0, 0), 74, 6.2, 7, ((1.5, 3.0), (3.7, 2.2)), (0, 0.25, 1))
    # малые: плоскостью между боком и спиной — кольцо и бородка читаются с обеих сторон
    key(a, (112, 1818, 832), (0, 0.03, 1), (0.7, -0.71, 0), 76, 5.4, 6, ((1.6, 3.2), (4.0, 2.4)))
    key(a, (90, 1849, 810), (0, 0.06, 1), (0.7, -0.71, 0), 60, 5.4, 6, ((1.6, 3.2), (4.0, 2.4)))
    wire(a, "j_iron", [(82, 1814, 803), (112, 1818, 819)], 6, (0, 0, -1), 3)
    wire(a, "j_iron", [(72, 1840, 778), (91, 1849, 798)], 6, (0, 0, -1), 3)


def wrench(a):
    """Гаечный ключ у левого края вида спереди: плоская ручка и открытый рожок с двумя губками."""
    a.group = "Sack"
    low, top = WRENCH
    e = (top - low).normalized()
    nor = Vector((-0.25, -1, 0))
    nor = (nor - e * nor.dot(e)).normalized()
    s = e.cross(nor)
    H(a, "j_steel", [tuple(low.lerp(top, k) + s * w * x + nor * d) for k, w in ((0, 9), (1, 7.5)) for x in (-1, 1) for d in (-4, 4)])
    # рожок довёрнут набок, как у настоящего ключа
    q = math.radians(16)
    f, g = e * math.cos(q) + s * math.sin(q), s * math.cos(q) - e * math.sin(q)
    line = ((-18, -8), (-3, -20.5), (24, -17.5), (26.5, -8.5), (5, -8.5), (5, 8.5), (26.5, 8.5), (24, 17.5), (-3, 20.5), (-18, 8))
    pts = [tuple(top + f * (u + 8) + g * v + nor * d) for d in (6, -6) for u, v in line]
    m = len(line)
    cells = ((0, 1, 4, 5, 8, 9), (1, 2, 3, 4), (5, 6, 7, 8))
    solid(a, "j_steel", pts, [[o + i for i in f_] for o in (0, m) for f_ in cells] + [[i, (i + 1) % m, m + (i + 1) % m, m + i] for i in range(m)])


def brackets(a):
    """Кронштейны фонарей: длинная балка из чемодана наружу, на конце — круглый крючок; низ крючка — точка качания фонаря."""
    a.group = "Sack"
    for side, s in (("L", 1), ("R", -1)):
        x, c, r = RIG["Lamp" + side][1]
        wire(a, "j_arm", [(s * p[0], p[1], p[2]) for p in BEAMS[side]], 14, (0, 1, 0), 4, 11)
        path = [(-17, -2), (-3, 2), (10, -3), (13, -16), (1, -25)]
        wire(a, "j_arm", [((abs(x) + dx) * s, c, r + dr) for dx, dr in path], [10, 11, 11, 10, 5.5], (0, 1, 0), 3, 10)


PARTS = (big_gear, lambda a: lamp(a, "L"), lambda a: lamp(a, "R"), pans, top_gear, stack, drum, coil, kettle, pot, scrap, cans, keys, wrench, brackets)
