"""Крысиный король (босс 3 King Squeak, D142 п. 8): грудь, горжет, цепь с камнями, герб, наплечники с шипами. В игре нет.

По листу владельца: стальная кираса с ребром посередине, тёмный горжет в золотых кантах, цепь между двумя шестигранными камнями, ленты под ними,
щит с простой крысиной мордочкой вместо путаного знака листа, наплечники с высоким золотым воротом и тремя шипами. Наплечники шире листа на 8 %.
Букв на лентах и знаков на стали нет: полоски и царапины.
Зависит от: ratking2_forms.py, ratking2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import SIDES  # noqa: E402
from ratking2_forms import H, Shell, edging, gem, loft, setting, solid, stud, sweep, tint  # noqa: E402

BREAST = (((0, 1526, 644), (30, 1531, 642), (56, 1541, 640), (70, 1553, 636)), ((0, 1504, 672), (36, 1511, 672), (70, 1526, 672), (100, 1554, 672)),
          ((0, 1490, 706), (42, 1500, 705), (80, 1519, 705), (110, 1566, 700)), ((0, 1488, 742), (42, 1499, 740), (82, 1521, 738), (111, 1586, 742)),
          ((0, 1497, 796), (34, 1504, 777), (64, 1516, 759), (106, 1586, 777)))
GORGET = (((0, 1521, 643), (25, 1524, 638), (46, 1534, 628), (64, 1551, 612)), ((0, 1510, 672), (28, 1514, 666), (53, 1526, 654), (74, 1546, 640)))


def whole(rows):
    """Правая и левая половины ряда вместе."""
    return [[Vector((-x, c, r)) for x, c, r in reversed(row[1:])] + [Vector(p) for p in row] for row in rows]


def torso(a):
    """Тёмное тело в кольчуге под кирасой."""
    a.group = "Torso"
    rows = ((640, 70, 1560, 1700), (690, 92, 1530, 1712), (760, 96, 1524, 1715), (814, 86, 1527, 1700))
    loft(a, "mail", [[(rx * math.sin(q), (c0 + c1) / 2 - (c1 - c0) / 2 * math.cos(q), r) for q in (math.tau * i / 9 for i in range(9))] for r, rx, c0, c1 in rows])
    loft(a, "steel", [[(x, c, r) for x, c in ((-w, c0 + 9), (0, c0), (w, c0 + 9), (w, c0 + 24), (-w, c0 + 24))] for r, w, c0 in ((770, 48, 1507), (816, 42, 1512))])
    for _, s in SIDES:
        sweep(a, "gold", [(s * 57, 1518, 762), (s * 50, 1519, 790), (s * 45, 1522, 817)], (5.5, 5, 4.5), (6, 6, 6), (1, 0.3 * s, 0), 4, caps=(False, False))


def breast(a):
    a.group = "Torso"
    sh = Shell(whole(BREAST), (0, 1620, 720))
    sh.build(a, "steel", 7)
    low = [(4, v) for v in range(7)]
    edging(a, "goldH", [sh.up(*q, 0) for q in low], [sh.normal(*q) for q in low], [10, 10, 11, 14, 11, 10, 10], 3.4, inward=(0, 1500, 700))
    for v in (0, 6):
        rim = [(u, v) for u in (1.2, 2, 3, 4)]
        edging(a, "gold", [sh.up(*q, 0) for q in rim], [sh.normal(*q) for q in rim], 7, 3, inward=(0, 1540, 700))
    for v, s in ((1, -1), (5, 1)):  # шов передней пластины
        sweep(a, "gold", [sh.up(u, v + d, 2) for u, d in ((3.95, 0), (3.4, s * 0.06), (2.75, s * 0.12))], (4, 3.6, 0), (3.4, 3, 0), (1, 0, 0), 3, caps=(False, False), sharp=True)
    return sh


def gorget(a):
    a.group = "Torso"
    sh = Shell(whole(GORGET), (0, 1600, 640))
    sh.build(a, "goldD", 6)
    for u in (0, 1):
        edging(a, "goldH", [sh.up(u, v, 0) for v in range(7)], [sh.normal(u, v) for v in range(7)], 7, 3.6, inward=(0, 1520, 656 if u == 0 else 645))
    for v in (0.55, 1.3, 2.15, 3.85, 4.7, 5.45):
        gem(a, "gem", sh.up(0.5, v, 0), sh.normal(0.5, v), [(0, 5.4), (4.6, 0), (0, -5.4), (-4.6, 0)], 4, deep=1)
    gem(a, "goldH", sh.up(0.62, 3, 1), (0, -1, -0.35), [(0, 15), (9, 0), (0, -15), (-9, 0)], 6)


GEM = (86, 1538, 655)
HEX = [(0, 27), (23, 14), (23, -13), (0, -26), (-23, -13), (-23, 14)]


def chain(a, sh):
    """Два шестигранных камня и цепь: плоские звенья и звенья ребром по очереди."""
    a.group = "Torso"
    for t, s in SIDES:
        n = (0.5, -0.86, -0.1)
        setting(a, "goldH", GEM, n, HEX, 9, sink=9, inner=0.66, s=s)
        gem(a, "gem", Vector(GEM) + Vector(n) * 1.5, n, [(x * 0.65, y * 0.65) for x, y in HEX], 10, s=s)
    a.group = "Chain"

    def at(x):
        p, _ = sh.onto(x, 692 - 30 * (abs(x) / 66) ** 1.7, 0)
        n = Vector((0.45 * x / 66, -0.95, -0.3)).normalized()
        return p + n * (6 + 1.5 * max(0, 1 - abs(x) / 20)), n
    for i in range(-4, 5):
        x = i * 14.6
        (p, n), (q0, _), (q1, _) = at(x), at(x - 4), at(x + 4)
        d = (q1 - q0).normalized()
        n = (n - d * n.dot(d)).normalized()
        e = d.cross(n)
        if i % 2:  # ребром
            H(a, "gold", [tuple(p + d * j + n * k + e * m) for j, k, m in ((-13, 1, 0), (13, 1, 0), (0, 0, 4.4), (0, 0, -4.4), (-6, 6.5, 0), (6, 6.5, 0))])
            continue
        ring = ((16, 0), (9.5, 8.5), (-9.5, 8.5), (-16, 0), (-9.5, -8.5), (9.5, -8.5))
        rows = []
        for j, m in ring:
            c = p + d * j + e * m + n * 1.5
            o = (d * j * 0.6 + e * m).normalized()
            rows.append([c + o * 3.4 - n * 2, c + n * 4.6, c - o * 4 - n * 2])
        solid(a, "goldH", [tuple(v) for r in rows for v in r], [[k * 3 + j, k * 3 + (j + 1) % 3, (k + 1) % 6 * 3 + (j + 1) % 3, (k + 1) % 6 * 3 + j] for k in range(6) for j in range(3)])


def ribbons(a, sh):
    """Ленты под камнями: слева две, справа одна; полоски, без букв."""
    a.group = "Chain"
    for x, r0, r1, turn, lift in ((86, 676, 737, 1.5, 7), (97, 674, 723, 2, 7), (-87, 676, 728, -1.5, 7)):
        rows = []
        for r, w, k in ((r0, 8.5, 0), (r1 - 9, 9.4, 0)):
            q = (r - r0) / (r1 - r0)
            p, n = sh.onto(x + turn * q, r, lift - 2 * math.sin(q * math.pi))
            u = Vector((0, 0, 1)).cross(n).normalized()
            rows.append((p, n, u, w))
        pts, m = [], len(rows)
        for h in (0, -2.6):
            pts += [p + u * w * k + n * h for p, n, u, w in rows for k in (-1, 0, 1)]
            p, n, u, w = rows[-1]
            pts += [p + u * w * k + n * h + Vector((0, 0, 9)) for k in (-1.05, 1.05)]
        o = 3 * m + 2
        z = 3 * (m - 1)
        face = [[i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3] for i in range(m - 1) for j in (0, 1)] + [[z, z + 1, z + 3], [z + 1, z + 2, z + 4]]
        line = [0, 1, 2] + [i * 3 + 2 for i in range(1, m)] + [z + 4, z + 1, z + 3] + [i * 3 for i in range(m - 1, 0, -1)]
        solid(a, "ribbon", [tuple(p) for p in pts], face + [[o + i for i in reversed(f)] for f in face] + [[line[i], line[(i + 1) % len(line)], o + line[(i + 1) % len(line)], o + line[i]] for i in range(len(line))])


def crest(a, sh):
    """Герб: щит, на нём простая крысиная мордочка — круглые уши, узкий нос, зелёные глаза, усы; по бокам завитки."""
    a.group = "Torso"
    o = Vector((0, 1487, 740))
    shield = [(0, 32), (28, 29), (26, 0), (16, -20), (0, -34), (-16, -20), (-26, 0), (-28, 29)]
    setting(a, "goldH", o, (0, -1, 0), shield, 7, sink=9, inner=0.82, field="goldD")

    def p(x, y, z):  # место на щите: вбок, вверх, от поля
        return (x, o.y - 0.6 - z, o.z - y)
    ring = ((0, 9, 3), (9.5, 10, 1.6), (14.5, 0, 1.6), (5.2, -13, 3), (0, -17, 4), (-5.2, -13, 3), (-14.5, 0, 1.6), (-9.5, 10, 1.6))
    solid(a, "goldH", [p(*q) for q in ring] + [p(0, -12, 10), p(0, 4, 6)] + [p(x, y, -1) for x, y, _ in ring],
          [[0, 1, 9], [1, 2, 9], [2, 3, 8, 9], [3, 4, 8], [4, 5, 8], [5, 6, 9, 8], [6, 7, 9], [7, 0, 9]] + [[i, (i + 1) % 8, 10 + (i + 1) % 8, 10 + i] for i in range(8)] + [list(range(10, 18))])
    H(a, "nose", [p(*q) for q in ((-3.4, -11.5, 9), (3.4, -11.5, 9), (0, -17, 4), (-1.8, -13, 11.6), (1.8, -13, 11.6))])
    for s in (1, -1):
        i = len(a.parts)
        gem(a, "goldH", p(s * 13, 13.5, -0.5), (0, -1, 0), [(0, 10.5), (9, 5), (9, -5), (0, -10.5), (-9, -5), (-9, 5)], 4.6, table=0.62, deep=1)
        tint(a, i, "leather", lambda q, n: n.y < -0.97)
        H(a, "tooth", [p(s * x, y, z) for x in (0.4, 2.8) for y, z in ((-15, 1), (-22, 1), (-15, 4.2), (-22, 3.2))])
        H(a, "gem", [p(s * x, y, z) for x, y, z in ((3.6, -1.5, 6.4), (9, 4.5, 3.6), (7.6, -0.8, 4.4), (3.6, -1.5, 3), (9, 4.5, 1), (7.6, -0.8, 1), (6.4, 1, 6.2))])
        for y0, x1, y1 in ((-9, 19, -5), (-12, 15.5, -13.5)):
            sweep(a, "goldH", [p(s * 3.5, y0, 5), p(s * x1, y1, 2.6)], (1.7, 0), (1.7, 0), (0, 0, 1), 3, sharp=True, caps=(False, False))
        # один крупный завиток с каждой стороны щита: растёт от низа, сужается, закручен к щиту
        for line in (((14, 762, 5), (33, 763, 7.5), (47, 752, 8), (51, 735, 7.4), (43, 721, 6.4), (31, 724, 5), (34, 736, 0)),):
            row = [sh.onto(s * x, r, 0.8) for x, r, _ in line]
            n = sum((q for _, q in row), Vector()).normalized()
            m = len(row) - 1
            sweep(a, "goldH", [q for q, _ in row], [w for *_, w in line], [5] * m + [0], [n.cross((row[min(i + 1, m)][0] - row[max(i - 1, 0)][0]).normalized()) for i in range(m + 1)], 3, sharp=True, caps=(False, False))


# ── наплечники ────────────────────────────────────────────────────────────────────────────────────────────────────────
C = Vector((112, 1648, 655))


def big(p):
    """Точка листа → точка наплечника, увеличенного на 8 % от стороны шеи."""
    return C + (Vector(p) - C) * 1.08


COLLAR = ((100, 1556, 654), (106, 1566, 610), (113, 1592, 571), (118, 1648, 551), (113, 1702, 570), (106, 1727, 608), (100, 1736, 652))  # верх золотого ворота
DOME = ([(x + 4, c + (1648 - c) * 0.2, r + (656 - r) * 0.2) for x, c, r in COLLAR],
        ((116, 1556, 668), (131, 1563, 625), (143, 1592, 590), (150, 1648, 573), (143, 1702, 590), (131, 1724, 623), (116, 1733, 666)),
        ((128, 1558, 680), (157, 1563, 645), (178, 1594, 612), (190, 1648, 598), (178, 1702, 612), (157, 1725, 643), (128, 1734, 678)),
        ((139, 1562, 692), (171, 1576, 669), (202, 1604, 652), (220, 1648, 642), (202, 1694, 652), (171, 1720, 667), (139, 1732, 690)))
SPIKES = ((2.02, 3.0, (0.5, 0.0, -0.87), 53, 16), (2.05, 1.3, (0.52, -0.52, -0.62), 37, 13), (2.05, 4.7, (0.52, 0.55, -0.62), 37, 13))  # место, куда смотрит, длина, полуширина
LAMES = (((648, 0.98), (690, 1.03), 12), ((684, 0.95), (717, 1.0), 11))  # верх и низ: строка и размах; насколько опущен носок
ARC = ((150, 1582), (190, 1600), (214, 1650), (190, 1702), (150, 1716))


def near(sh, p):
    """Место точки вдоль оболочки наплечника: 0 у ворота, 3 у нижнего края."""
    return min(((sh.flat(i / 20, j / 4) - p).length, i / 20) for i in range(61) for j in range(25))[1]


def pad(a, t, s):
    a.group = "Pad" + t

    def on(p):
        return Vector((s * p[0], p[1], p[2]))
    sh = Shell([[on(big(p)) for p in row] for row in DOME], (s * 130, 1648, 690))
    # у ворота — золотая полоса ступенькой выше стали
    full = Shell([[sh.up(u, v, h) for v in range(7)] for u, h in ((0, 4.5), (0.68, 4.5), (0.74, 0), (1.25, 0), (2, 0), (3, 0))], sh.mid)
    tint(a, full.fill(a, "steel", on((128, 1648, 625))), "gold", lambda p, n: near(sh, p) < 0.735)
    # высокий ворот: гранёная полоса, к шее — плоская
    ring = []
    for q in COLLAR:
        p = big(q)
        e = (p - Vector((p.x, 1648, 660))).normalized()
        ring.append([on(p + e * i + Vector((j, 0, 0))) for i, j in ((-25, -5), (0, -5.5), (3, 1), (-6, 7))])
    loft(a, "goldH", ring)
    rim = [(0.3, 0), (1.6, 0), (3, 0), (3, 1), (3, 2), (3, 3), (3, 4), (3, 5), (3, 6), (1.6, 6), (0.3, 6)]
    edging(a, "goldH", [sh.up(*q, 0) for q in rim], [sh.normal(*q) for q in rim], 14, 5, inward=on(big((160, 1648, 600))), sink=6)
    for u, v, h in ((0.42, 1.4, 4.5), (0.42, 2.45, 4.5), (0.42, 3.55, 4.5), (0.42, 4.6, 4.5), (2.8, 1.55, 4), (2.8, 2.6, 4), (2.8, 3.4, 4), (2.8, 4.45, 4)):
        stud(a, "stud", sh.up(u, v, h), sh.normal(u, v), 4.4, 3.4, 4)
    for u, v, d, long, w in SPIKES:  # шип: четырёхгранный, на низком постаменте
        p, d = sh.up(u, v, 0), on(d).normalized()
        e = Vector((0, 1, 0)) - d * d.y
        e = e.normalized() if abs(d.y) < 0.4 else (Vector((0, 0, 1)) - d * d.z).normalized()
        f = d.cross(e)
        sq = [e + f, f - e, -e - f, e - f] if abs(d.y) < 0.4 else [e * 1.3, f * 1.3, -e * 1.3, -f * 1.3]
        base = [[p + q * w * k * 0.8 + d * h for q in sq] for k, h in ((1.22, -9), (1.22, 4), (1.0, 7))]
        loft(a, "goldH", base, tip=p + d * long)
    # накладной ромб спереди (на листе — крючок, похожий на вопросительный знак)
    q = big((146, 0, 657))
    p, n = sh.onto(s * q.x, q.z, 1)
    setting(a, "goldH", p, n, [(0, 17), (11, 0), (0, -17), (-11, 0)], 5, sink=5, inner=0.6, field="goldD")
    # пластины под куполом
    for (r0, k0), (r1, k1), nose in LAMES:
        rows = []
        for r, k in ((r0, k0), (r1, k1)):
            low = nose if r == r1 else 0
            rows.append([on(big((112 + (x - 112) * k, 1648 + (c - 1648) * k, r + (low if i in (0, 4) else -low * 0.3 if i == 2 else 0)))) for i, (x, c) in enumerate(ARC)])
        q = Shell(rows, (s * 130, 1648, 680))
        q.fill(a, "steelD", on((160, 1650, (r0 + r1) / 2 - 6)))
        edging(a, "goldH", [q.up(1, v, 0) for v in range(5)], [q.normal(1, v) for v in range(5)], 9, 3.2, inward=on(big((180, 1648, 600))))
        stud(a, "stud", q.up(0.55, 0.5, 0), q.normal(0.55, 0.5), 3.6, 3, 4)
    a.group = "ArmUpper" + t  # плечо в шерсти — до второго этапа заглушка
    loft(a, "fur", [[on((x + rx * math.sin(g), 1650 - ry * math.cos(g), r)) for g in (math.tau * i / 7 for i in range(7))] for x, r, rx, ry in ((158, 585, 16, 20), (164, 650, 29, 38), (176, 715, 31, 40), (186, 768, 30, 38))])


def chest(a):
    torso(a)
    sh = breast(a)
    gorget(a)
    chain(a, sh)
    ribbons(a, sh)
    crest(a, sh)
    for t, s in SIDES:
        pad(a, t, s)


PARTS = (chest,)
