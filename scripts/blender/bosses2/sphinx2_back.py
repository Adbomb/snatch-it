"""Сфинкс (босс 4, D142): бочка с рёбрами, таз, хребет из позвонков и хвост с янтарным кристаллом. В игре нет.

Хребет (владелец 2026-12-30: «позвоночник, а не сколопендра») — узкий, почти одной ширины: пять каменных блоков с двускатным верхом и два золотых,
встык, с низкой ступенькой; по бокам вровень со спиной по три наклонных ребра. Хвост — каменные звенья со
светлым верхом, золотой обруч, четыре лепестка и горящий кристалл; уходит к левому боку, как на виде спереди.
Точки — (отступ от середины вида спереди, столбец вида сбоку, строка). Зависит от: sphinx2_forms.py, sphinx2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sphinx2_forms import H, M, SIDES, curve, loft, recolour, skin  # noqa: E402


# рёбра: столбец — наружный контур блока от хребта вниз, (отступ, строка); на строке пояса блоки сдвинуты вперёд — рёбра наклонные
BACK = ((1552, 24, 732.5, 50, 736, 84, 748, 91, 788, 90, 826.6), (1593, 24, 763.4, 46, 766.4, 80, 772.6, 89, 796, 87, 827.4), (1629, 24, 787, 40, 789.4, 67, 791.6, 75, 808.6, 75.5, 828.2), (1664, 20, 802, 28, 804, 48, 809.6, 58, 818, 62, 830))
LEAN = (0, 1.5, 5, 13, 21)  # насколько каждый угол контура впереди верхнего
RIBS = ((1552, 1590.2), (1591.8, 1624.2), (1625.8, 1662))


def side(c, sink=0.0):
    """Контур спины от хребта к боку на столбце c (верхнего угла); sink — на сколько точек утоплен в тело."""
    out = []
    for i, back in enumerate(LEAN):
        col = max(1552, c - (back if c > 1552 else 0))
        k = curve(BACK, col)
        out.append((k[2 * i] - sink * (0.35 if i < 2 else 0.9), col, k[2 * i + 1] + sink * (1 if i < 3 else 0.2)))
    return out


def barrel(a):
    a.group = "Torso"
    for _, s in SIDES:
        for c0, c1 in RIBS:  # ребро — толстый блок: верх лежит вровень со спиной, бок переходит в бочку
            H(a, "stone", side(c0) + side(c1) + side(c0, 9)[1:4] + side(c1, 9)[1:4], s)
        for (_, c), _ in zip(RIBS, RIBS[1:]):  # подложка шва почти вровень с рёбрами: шов — тёплая линия, а не чёрная щель
            loft(a, "seam", [side(c - 1.2, 0.5), side(c + 2.8, 0.5)], s, inside=(0, 1600, 850), caps=False, close=False)
    M(a, "seam", [(76, 1560, 790), (74, 1594, 797), (56, 1626, 811), (44, 1648, 824), (82.8, 1556, 829), (82.6, 1606, 829.6),
                  (66.8, 1652, 831.6), (72.8, 1556, 884), (68, 1591, 885), (55, 1644, 886), (60, 1560, 889), (48, 1636, 888)])
    M(a, "stone", [(84, 1552, 828), (84, 1606, 828.8), (74, 1552, 884), (69, 1590, 885), (30, 1552, 886), (30, 1590, 886), (60, 1610, 830)])
    M(a, "stone", [(83, 1606.8, 829), (68, 1654, 831), (69.4, 1590.8, 885), (56, 1646, 886), (30, 1590.8, 886), (30, 1646, 886)])
    M(a, "stone", [(66, 1552, 886.6), (62, 1590, 886.8), (52, 1642, 887), (32, 1556, 911), (30, 1596, 912), (24, 1634, 908), (4, 1560, 921), (4, 1630, 919)])


def pelvis(a):
    a.group = "Pelvis"
    M(a, "stone", [(32, 1640, 794), (26, 1690, 812), (20, 1730, 834), (16, 1748, 852), (60, 1640, 812), (56, 1668, 819), (54, 1700, 827), (44, 1738, 842), (64, 1640, 838), (54, 1640, 892), (40, 1650, 908), (4, 1650, 918), (4, 1700, 934), (44, 1712, 918), (34, 1752, 862),
                   (34, 1754, 900), (28, 1740, 918), (46, 1748, 880)])


# хребет: стыки позвонков по гребню — (столбец, строка, полуширина); пять каменных и два золотых
SPINE = ((1552, 717, 29), (1592, 748.6, 29), (1625, 770.4, 28.6), (1656, 786.8, 28), (1695, 801.6, 27), (1738, 825.4, 26), (1764.5, 847, 22), (1789, 882, 21))
OWNER = ("Torso",) * 3 + ("Pelvis",) * 3 + ("Tail1",)
STEP, DROP, FLAT, ARM = 2.6, 9.0, 3.0, 5.0  # ступенька к следующему, скат крыши, полуширина светлой грани, насколько края стыка уходят назад


def spine(a):
    """Позвонок — толстый каменный блок с двускатным верхом. Стоят встык: задний торец на ступеньку выше следующего. Где сходятся две подвижные
    части, у заднего блока вперёд уходит язык: на сгибе под ним камень, а не дыра."""
    p = [Vector(q[:2]) for q in SPINE]
    way = [(q - o).normalized() for o, q in zip(p, p[1:])]
    up = [Vector((d.y, -d.x)) for d in [way[0]] + [(u + v).normalized() for u, v in zip(way, way[1:])] + [way[-1]]]
    for k, g in enumerate(OWNER):
        a.group = g
        gold = k >= 5
        key, lit = ("goldV", "goldR") if gold else ("stoneV", "stoneR")
        w0, w1 = SPINE[k][2] if k != 5 else 22.6, SPINE[k + 1][2] if k != 4 else 26

        def ring(o, d, n, u, h, w, deep=8.0):  # восемь точек поперёк: низ боковины, ребро, скат, светлая грань и обратно
            half = [(FLAT, h), (w - 2, h - DROP * 0.93), (w, h - DROP - 1.6), (w + 0.6, h - DROP - deep)]
            return [(s * x, *(o + d * (u + ARM * x / w) + n * y)) for s, row in ((-1, half[::-1]), (1, half)) for x, y in row]
        long = (p[k + 1] - p[k]).length
        rows = [ring(p[k], way[k], up[k], -1 if k else -2, 0, w0), ring(p[k + 1], way[k], up[k + 1], -2.4, STEP, w1), ring(p[k + 1], way[k], up[k + 1], 0, STEP - 1.6, w1 - 1.2)]
        paint = [key, key]
        if k and g != OWNER[k - 1]:
            tongue = 26 if k == 3 else 12
            rows = [ring(p[k], way[k - 1], up[k], -tongue, -3.4, w0 - 2.4), ring(p[k], way[k - 1], up[k], -1, -2.8, w0 - 2)] + rows
            paint = [key, key] + paint
        faces = [((8 * r + i, 8 * r + i + 1, 8 * r + i + 9, 8 * r + i + 8), lit if i == 3 or r == len(rows) - 2 and 0 < i < 6 else paint[r]) for r in range(len(rows) - 1) for i in range(7)]
        n = 8 * len(rows)
        wall = ring(p[k + 1], way[k], up[k + 1], -0.6, STEP - 8, w1 - 1.6)
        faces += [((n - 8 + i, n - 7 + i, n + i + 1, n + i), "seam") for i in range(1, 6)]
        skin(a, [q for r in rows for q in r] + wall, faces, inside=(0, (p[k].x + p[k + 1].x) / 2, (p[k].y + p[k + 1].y) / 2 + 40))
        assert long > 20


# хвост: суставы — (точка, полуширина); звенья — (часть, от сустава, до сустава)
JOINT = (((0, 1752, 864), 22), ((4, 1779, 912), 19.4), ((15, 1803.6, 957), 17.2), ((40, 1840, 992.4), 15.4), ((90, 1881, 1007.6), 14), ((143, 1918, 1005), 12.8))
LINKS = (("Tail1", 0), ("Tail2", 1), ("Tail2", 2), ("Tail3", 3), ("Tail3", 4))
HEX = ((0, 1), (0.92, 0.42), (0.86, -0.5), (0, -1), (-0.86, -0.5), (-0.92, 0.42))


def rim(p, d, w):
    """Шестиугольник вокруг p поперёк направления d, ребром вверх."""
    e = d.cross(Vector((0, 0, 1)))
    e = (e if e.length > 0.05 else Vector((1, 0, 0))).normalized()
    n = e.cross(d)
    n = -n if n.z > 0 else n  # вверх: строки растут вниз
    return [tuple(p + e * (u * w) + n * (v * w)) for u, v in HEX]


def tube(a, key, rings, light=None):
    faces = [((k * 6 + i, k * 6 + (i + 1) % 6, k * 6 + 6 + (i + 1) % 6, k * 6 + 6 + i), light if light and i in (0, 5) else key) for k in range(len(rings) - 1) for i in range(6)]
    n = len(rings) * 6 - 6
    skin(a, [q for r in rings for q in r], faces + [(tuple(range(6)), key), (tuple(range(n, n + 6)), key)])


def tail(a):
    p = [Vector(q) for q, _ in JOINT]
    way = [(q - o).normalized() for o, q in zip(p, p[1:])]
    turn = [way[0]] + [(u + v).normalized() for u, v in zip(way, way[1:])] + [way[-1]]  # плоскость стыка — посередине угла: звенья сходятся без щели
    for g, k in LINKS:
        a.group = g
        w0, w1 = JOINT[k][1], JOINT[k + 1][1]
        nose = [rim(p[k] - way[k] * w0 * 0.7, way[k], w0 * 0.55)] if k else []  # скруглённое начало внутри прежнего звена: на сгибе нет дыры
        tube(a, "stoneF", nose + [rim(p[k] + way[k] * 0.5, turn[k], w0 * 0.95), rim(p[k + 1], turn[k + 1], w1 * 1.06)], "stoneL")
    a.group = "Tassel"
    root, tip = p[-1], Vector((233, 2014, 955))
    d = (tip - root).normalized()
    tube(a, "goldL", [rim(root - d * 6, d, 9), rim(root - d * 1, d, 15.6), rim(root + d * 12, d, 17)])
    side = d.cross(Vector((0, 0, 1))).normalized()
    up = side.cross(d)
    up = -up if up.z > 0 else up
    put = lambda t, u, v: tuple(root + d * t + side * u + up * v)  # noqa: E731
    # кристалл: ромб в сечении, самое широкое место за лепестками, тупое гранёное остриё
    H(a, "ember", [put(20, 12, 0), put(20, -12, 0), put(20, 0, 13), put(20, 0, -13), put(84, 17, 0), put(84, -17, 0), put(80, 3, 23), put(80, -3, 23), put(92, 0, -20), tuple(tip)])
    recolour(a, len(a.parts) - 1, "amber", lambda v: v.z < 0.15)  # нижние грани темнее: кристалл объёмный
    # лепестки: гранёные клинья вокруг кристалла, средние короче, концы расходятся
    for deg, long, wide, out in ((90, 62, 21, 29), (-8, 76, 22, 24), (188, 76, 22, 24), (270, 72, 20, 25)):
        k = math.radians(deg)
        m, t = side * math.cos(k) + up * math.sin(k), up * math.cos(k) - side * math.sin(k)
        spot = lambda f, r, w: tuple(root + d * f + m * r + t * w)  # noqa: E731,B023
        H(a, "feather", [spot(9, 7, -11), spot(9, 7, 11), spot(9, 15, 0), spot(30, 13, -wide), spot(30, 13, wide), spot(28, 28, 0), spot(50, 28, 0), spot(30, 8, 0), spot(long, out, 0)])
        recolour(a, len(a.parts) - 1, "goldL", lambda v: v.z > 0.35)


PARTS = [barrel, pelvis, spine, tail]
