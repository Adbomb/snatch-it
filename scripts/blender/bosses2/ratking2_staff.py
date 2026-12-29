"""Крысиный король (босс 3 King Squeak, D142 п. 8): посох. В игре нет.

По листу владельца, но без лезвий и их креплений (решение владельца): корона с зелёным шаром и камень под ней крупнее листа в 1,3 раза, вместо
шипа — круглое навершие, по бокам камня — два коротких золотых завитка. Кисти на шнурах, бордовая оплётка, золотой низ. Кресты с трубок убраны:
вместо них — выпуклые ромбы.
Зависит от: ratking2_forms.py, ratking2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import SIDES  # noqa: E402
from ratking2_forms import H, V, gem, loft, setting, solid, sweep, tint  # noqa: E402
import ratking2_paint as PAINT  # noqa: E402


def ax(r):
    """Ось посоха на строке r (чуть наклонена, как на листе)."""
    return Vector((-255 + (r - 208) * 0.027, 1397 + (r - 240) * 0.052, r))


PAINT.STAFF["x"], PAINT.STAFF["y"], _ = V(*ax(780))
PAINT.LAMPS += [(tuple(ax(272)), 34, 84, "5CFF9A", 0.75), (tuple(ax(429) + Vector((0, -52, 0))), 14, 62, "4CF08A", 0.5)]


def spot(r, t, rad):
    """Точка на строке r, угол t от лица (к левому боку), радиус rad."""
    return ax(r) + Vector((math.sin(t), -math.cos(t), 0)) * rad


def turned(a, key, rows, n, turn=0.5, dark=None):
    """Точёная деталь по оси посоха: rows — [(строка, радиус)], радиус 0 — остриё; dark — (строки от, до, краска)."""
    rings = [[spot(r, math.tau * (i + turn) / n, rad) for i in range(n)] for r, rad in rows if rad]
    i = loft(a, key, rings, root=None if rows[0][1] else ax(rows[0][0]), tip=None if rows[-1][1] else ax(rows[-1][0]))
    for r0, r1, k in dark or ():
        tint(a, i, k, lambda p, v: r0 < p.z < r1)


ARCH = ((314, 43, 13, 9), (295, 57, 12, 9), (268, 69, 10.5, 8), (242, 70, 9, 7.5), (222, 56, 8, 7), (212, 34, 7.5, 6.5), (213, 12, 7, 6))  # строка, радиус, полуширина, толщина


def ball(a, key, c, rad, rows, n):
    """Шар из треугольных граней: соседние кольца сдвинуты на полшага; rows — (высота, радиус) в долях от верха к низу."""
    pts = [c + Vector((0, 0, -rad))]
    pts += [c + Vector((math.sin(t) * k * rad, -math.cos(t) * k * rad, -z * rad)) for m, (z, k) in enumerate(rows) for t in (math.tau * (i + m % 2 / 2) / n for i in range(n))]
    pts.append(c + Vector((0, 0, rad)))
    end = len(pts) - 1
    faces = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)] + [[end, end - n + i, end - n + (i + 1) % n] for i in range(n)]
    for m in range(len(rows) - 1):
        for i in range(n):
            a0, a1 = 1 + m * n + i, 1 + m * n + (i + 1) % n
            b = [1 + (m + 1) * n + q % n for q in ((i, i + 1) if m % 2 == 0 else (i, i + 1))]
            faces += [[a0, a1, b[0]], [a1, b[1], b[0]]] if m % 2 == 0 else [[a0, a1, b[1]], [a0, b[1], b[0]]]
    solid(a, key, [tuple(p) for p in pts], faces)


def head(a):
    a.group = "Scepter"
    turned(a, "goldH", ((170, 0), (176, 11), (185, 16.5), (194, 15.5), (202, 10), (206, 22), (215, 22), (222, 12)), 7)
    for i in range(8):  # дуги короны: ребро наружу, к низу шире, у навершия прогнуты; на изломах — короткие шипики
        t = math.tau * i / 8
        side, out = Vector((math.cos(t), math.sin(t), 0)), Vector((math.sin(t), -math.cos(t), 0))
        sweep(a, "goldH", [spot(r + (i % 2) * 1.8 * (rad < 40), t, rad) for r, rad, *_ in ARCH], [w for _, _, w, _ in ARCH], [h for *_, h in ARCH], side, 3, caps=(False, False))
        c, d = spot(240, t, 76), (out + Vector((0, 0, -0.6))).normalized()
        e = d.cross(side)
        H(a, "goldH", [tuple(c + side * j + e * k - d * 3) for j, k in ((6, 0), (0, 6), (-6, 0), (0, -6))] + [tuple(c + d * 9)])
        if i % 2 or i == 0:
            gem(a, "gem", spot(298, t, 62), out + Vector((0, 0, 0.4)), [(0, 12), (7, 0), (0, -12), (-7, 0)], 5, deep=7)
    ball(a, "orb", ax(276), 40, ((0.8, 0.6), (0.3, 0.95), (-0.3, 0.95), (-0.8, 0.6)), 7)
    turned(a, "goldH", ((315, 24), (301, 39), (297, 39), (302, 30)), 8)  # чаша под шаром
    band = ((307, 34), (308.5, 56), (315, 57), (318, 51), (338, 51), (342, 58), (349, 59), (366, 31))
    turned(a, "goldH", band, 10, dark=((319, 337, "goldD"), (350, 365, "goldD")))
    for i in range(8):
        t = math.tau * i / 8
        gem(a, "gem", spot(328, t, 48.5), (math.sin(t), -math.cos(t), 0), [(0, 9), (8.5, 0), (0, -9), (-8.5, 0)], 7, deep=2)


def stone(a):
    """Камень в золотой оправе: зелёное стекло, четыре столба между кольцами, на каждой стороне — оправа с гранёным камнем."""
    a.group = "Scepter"
    turned(a, "goldH", ((362, 30), (366, 38), (374, 38), (380, 47), (390, 47)), 8)
    turned(a, "glass", ((384, 39), (478, 39)), 4)
    for k in range(4):
        t = math.pi / 4 + math.pi / 2 * k
        n = Vector((math.sin(t), -math.cos(t), 0))
        i = sweep(a, "goldH", [spot(r, t, 34) for r in (386, 476)], (9, 9), (8, 8), (math.cos(t), math.sin(t), 0), 5, caps=(False, False))
        tint(a, i, "goldD", lambda p, v: v.dot(n) < 0.3)
        gem(a, "goldH", spot(432, t, 41), n, [(0, 13), (6, 0), (0, -13), (-6, 0)], 4.5, deep=2.5)
        t = math.pi / 2 * k
        out, c = Vector((math.sin(t), -math.cos(t), 0)), spot(432, t, 27)
        ring = [(0, 42), (19.5, 24), (19.5, -24), (0, -42), (-19.5, -24), (-19.5, 24)]
        setting(a, "goldH", c, out, ring, 7, sink=2, inner=0.78)
        gem(a, "gem", c + out * 1.0, out, [(x * 0.76, y * 0.8) for x, y in ring], 6.5 if k % 2 else 16, table=0.42, deep=0.5)
    # волюты: широкий лист из нижнего кольца, сужается, конец закручен наружу вокруг золотого шарика
    curl = ((30, 484, 13), (45, 473, 13), (51, 458, 12), (52, 443, 10.5), (58, 431, 9), (69, 428, 7.6), (77, 436, 6.2), (74, 446, 4.8), (66, 445, 0))
    for _, s in SIDES:
        sweep(a, "goldH", [ax(432) + Vector((s * x, 0, r - 432)) for x, r, _ in curl], [w for *_, w in curl], [w * 0.62 for *_, w in curl], (0, 1, 0), 3, sharp=True, caps=(False, False))
        c = ax(437) + Vector((s * 66.5, 0, 0))
        H(a, "goldH", [tuple(c + Vector(q)) for q in ((8, 0, 0), (-8, 0, 0), (0, 8, 0), (0, -8, 0), (0, 0, 8), (0, 0, -8))])


def shaft(a):
    a.group = "Scepter"
    turned(a, "goldH", ((473, 47), (484, 47), (493, 28), (504, 19), (509, 25), (520, 25), (526, 15)), 8, dark=((485, 508, "goldD"),))
    turned(a, "gold", ((524, 15.5), (627, 15.5)), 8)
    turned(a, "goldH", ((571, 20.5), (581, 20.5)), 8)
    turned(a, "goldH", ((625, 21), (638, 21)), 8)
    for r, h in ((553, 14), (603.5, 17)):  # выпуклые ромбы на лице и спинке трубок
        for t in (0, math.pi):
            gem(a, "goldH", spot(r, t, 14.6), (math.sin(t), -math.cos(t), 0), [(0, h), (7, 0), (0, -h), (-7, 0)], 3.4, deep=2)
    turned(a, "wrap", ((637, 14), (930, 13.4)), 8)
    turned(a, "goldH", ((926, 18), (940, 18)), 6)
    turned(a, "steel", ((938, 11.5), (1142, 11.5)), 6)
    turned(a, "goldH", ((1138, 19), (1152, 19), (1206, 16), (1240, 4)), 6)


def tassel(a, t, s):
    """Кисть: шнур из-под колец, золотой узел, гранёная бахрома с неровным низом."""
    a.group = "Tassel" + t
    c = ax(508)
    line = ((17, 0, 506), (33, 2, 506), (35, 3, 518), (31, 2, 548)) if s > 0 else ((17, 0, 506), (32, 2, 506), (37, 3, 518), (35, 3, 566), (37, 3, 612))
    pts = [c + Vector((s * x, y, r - 508)) for x, y, r in line]
    sweep(a, "cord", pts, [5] * len(pts), [5] * len(pts), (0, 1, 0), 3, caps=(False, False))
    end = pts[-1]
    k = 0.92 if s > 0 else 1.0

    def row(r, rad, n=9, jag=0.0):
        return [end + Vector((math.sin(q) * rad * k, -math.cos(q) * rad * k, r * k + (jag if j % 2 else 0))) for j, q in ((j, math.tau * j / n) for j in range(n))]
    loft(a, "goldH", [row(-5, 5.5, 7), row(0, 10.5, 7), row(11, 10, 7)])
    pleat = [[end + Vector((math.sin(q) * rad * k, -math.cos(q) * rad * k, r * k)) for q, rad, r in ((math.tau * j / 12, (b, c)[j % 2], (d, e)[j % 2]) for j in range(12))]
             for b, c, d, e in ((8.5, 7, 10, 10), (17.5, 12.5, 52, 46))]
    loft(a, "tassel", pleat)


def tassels(a):
    for t, s in SIDES:
        tassel(a, t, s)


PARTS = (head, stone, shaft, tassels)
