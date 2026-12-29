"""Крысиный король (босс 3 King Squeak, D142 п. 8): пояс, сумки, набедренники, передник. В игре нет.

По листу владельца: широкий бордовый пояс, шестигранная золотая пряжка с зелёным камнем, медальоны, две сумки, ленты, стальной мысок под пряжкой,
по бокам — три стальные пластины внахлёст с золотым кантом, спереди — красный передник углом вниз. Знаки на медальонах — ромбы и камни, букв нет.
Верхняя пластина — часть таза, две нижние идут за бедром; передник с ремешками — отдельная часть, качается.
Зависит от: ratking2_forms.py, ratking2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import SIDES  # noqa: E402
from ratking2_forms import H, Shell, edging, gem, loft, setting, solid, stud  # noqa: E402

AX = 1604  # середина тела на виде сбоку
RX, RY = 105, 97


def around(x, r, h=0.0):
    """Точка на поясе спереди: отступ x, строка r, высота h; и нормаль."""
    k = max(-0.99, min(0.99, x / RX))
    n = Vector((k / RX, -math.sqrt(1 - k * k) / RY, 0)).normalized()
    return Vector((x, AX - RY * math.sqrt(1 - k * k), r)) + n * h, n


def ring(r, rx, ry, n=12, mid=AX):
    return [(rx * math.sin(q), mid - ry * math.cos(q), r) for q in (math.tau * (i + 0.5) / n for i in range(n))]


def body(a):
    a.group = "Pelvis"
    loft(a, "mail", [ring(796, 80, 80, 9, 1612), ring(840, 96, 88, 9, 1608), ring(925, 100, 86, 9, 1612), ring(975, 66, 60, 9, 1618)])
    loft(a, "belt", [ring(803, RX - 6, RY - 6), ring(806, RX + 2, RY + 2), ring(867, RX + 3, RY + 3), ring(870, RX - 6, RY - 6)], caps=(False, False))
    # мысок под пряжкой
    rows = [[(x, c, r) for x, c, r in ((-36, 1513, 868), (0, 1503, 868), (36, 1513, 868))], [(x, c, r) for x, c, r in ((-33, 1510, 893), (0, 1499, 928), (33, 1510, 893))]]
    sh = Shell(rows, (0, 1560, 880))
    sh.build(a, "steel", 7)
    edging(a, "goldH", [(-36, 1512.5, 866), (-33, 1509.5, 893), (0, 1498.5, 928), (33, 1509.5, 893), (36, 1512.5, 866)], [sh.normal(u, v) for u, v in ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2))], 9, 3.6,
           inward=(0, 1505, 850))
    o, up = Vector((0, 1503, 850)), Vector((0, -1, 0.06))
    hexa = [(0, 38), (34, 19), (34, -19), (0, -38), (-34, -19), (-34, 19)]
    setting(a, "goldH", o, up, hexa, 11, sink=10, inner=0.7, field="goldD")
    gem(a, "goldH", o + up * 1, up, [(0, 26), (21, 0), (0, -26), (-21, 0)], 5, table=0.86, deep=2)
    gem(a, "gemS", o + up * 5, up, [(0, 21), (16.5, 0), (0, -21), (-16.5, 0)], 11, deep=1)


def medal(a, p, n, r, key="goldH", core="gem", up=(0, 0, -1)):
    """Медальон: восьмигранный диск с площадкой, на нём ромб — камень или золото."""
    eight = [(r * math.sin(q), r * math.cos(q)) for q in (math.tau * (i + 0.5) / 8 for i in range(8))]
    p, n = Vector(p), Vector(n).normalized()
    gem(a, key, p + n * 0.5, n, eight, 4.5, table=0.76, deep=3, up=up)
    gem(a, core, p + n * 4, n, [(0, r * 0.62), (r * 0.46, 0), (0, -r * 0.62), (-r * 0.46, 0)], 4, deep=1, up=up)


def strap(a, key, p, n, w, r1, th=4.0, fork=0.0, lean=0.0):
    """Ремешок или лента вниз от точки p до строки r1; fork — вырез снизу."""
    p, n = Vector(p), Vector(n).normalized()
    u = Vector((0, 0, 1)).cross(n).normalized()
    q = Vector((p.x + lean, p.y, r1))
    if not fork:
        H(a, key, [tuple(c + u * w * i + n * j) for c in (p, q) for i in (-1, 1) for j in (0, th)])
        return
    front = [p - u * w, p + u * w, q + u * w, q - Vector((0, 0, fork)), q - u * w]
    pts = [c + n * th for c in front] + front
    solid(a, key, [tuple(c) for c in pts], [[0, 1, 2, 3], [0, 3, 4], [6, 5, 8, 7], [5, 9, 8]] + [[i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i] for i in range(5)])


def hang(a):
    """Что висит на поясе: медальоны, сумки, лента, ремешок."""
    a.group = "Pelvis"
    for x, r, key, core in ((-66, 17, "goldH", "goldD"), (66, 20, "seal", "goldH")):
        p, n = around(x, 842, 2)
        medal(a, p, n, r, key, core)
    p, n = around(-88, 864, 3)
    strap(a, "leather", p, n, 8, 922)
    p, n = around(72, 864, 4)
    strap(a, "ribbon", p, n, 12, 950, 3, 13, 2)
    for s in (1, -1):  # сумка: короб, клапан с острым краем, пряжка
        c, n = Vector((s * 109, 1549, 862)), Vector((s * 0.76, -0.65, 0)).normalized()
        u = Vector((0, 0, 1)).cross(n).normalized()

        def q(i, j, h):
            return tuple(c + u * i + Vector((0, 0, j)) + n * h)
        H(a, "leather", [q(i * w, j, h) for i in (-1, 1) for w, j, h in ((22, -34, -12), (22, -34, 8), (27, -4, 13), (27, 26, 14), (22, 36, 9), (22, 36, -12), (27, 0, -12))])
        H(a, "leatherL", [q(i * w, j, h) for i in (-1, 1) for w, j, h in ((24, -38, -8), (25, -37, 11), (29, -8, 17), (29, -8, 6), (24, -38, 2))] + [q(0, 12, 18), q(0, 12, 8), q(0, -8, 18.5)])
        gem(a, "goldH", q(0, 6, 17), n, [(6, 8), (6, -8), (-6, -8), (-6, 8)], 3.5, table=0.6)


# пластины набедренника: (строка, ширина, глубина) верха и низа
LAMES = (((862, 106, 96), (906, 128, 106)), ((896, 120, 101), (948, 144, 113)), ((938, 135, 107), (992, 158, 120)))
ANG = (37, 66, 104, 143)  # от лица к спине, градусы
DROP = (7, 2, -3, 4)


def tassets(a):
    for t, s in SIDES:
        for i, ((r0, x0, y0), (r1, x1, y1)) in enumerate(LAMES):
            a.group = "Pelvis" if i == 0 else "LegUpper" + t
            rows = [[Vector((s * rx * math.sin(math.radians(q)), AX + 4 - ry * math.cos(math.radians(q)), r + (g if low else 0))) for q, g in zip(ANG, DROP)] for r, rx, ry, low in ((r0, x0, y0, 0), (r1, x1, y1, 1))]
            sh = Shell(rows, (s * 60, AX, (r0 + r1) / 2))
            sh.fill(a, "steel", (s * 72, AX + 4, (r0 + r1) / 2 - 8))
            rim = [(0.45, 0), (1, 0), (1, 1), (1, 2), (1, 3), (0.45, 3)]
            edging(a, "goldH", [sh.up(*q, 0) for q in rim], [sh.normal(*q) for q in rim], 9, 4.4, inward=(s * 110, AX, r0 - 10), slim=True)
            stud(a, "stud", sh.up(0.5, 0.42, 0), sh.normal(0.5, 0.42), 4, 3.4, 4)
        a.group = "Pelvis"  # сзади под плащом — два кожаных языка
        H(a, "leather", [(s * (57 + i), 1692 - i * 0.32 + (r - 862) * 0.18 + j, r) for i, r in ((-36, 862), (36, 862), (-36, 936), (36, 930), (4, 962)) for j in (-9, 0)])


def tabard(a):
    """Передник: красная ткань складками, углом вниз, золотой кант, ромбы; по бокам — ремешки с медальонами."""
    a.group = "Skirt"
    x = (-52, -28, 3, 24, 52)
    rows = [[(i * 0.86, 1511 + f * 0.5, 884) for i, f in zip(x, (6, -5, 8, -5, 6))], [(i, 1507 + f, 1016) for i, f in zip(x, (5, -6, 10, -6, 5))],
            [(i * k, 1507 + f, r) for i, f, k, r in zip(x, (4, -5, 5, -5, 4), (1, 1, 0, 1, 1), (1027, 1050, 1074, 1050, 1027))]]
    sh = Shell(rows, (0, 1600, 960))
    sh.build(a, "flag", 5)
    rim = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (2, 3), (2, 4), (1, 4), (0, 4)]
    edging(a, "goldH", [sh.up(*q, 0) for q in rim], [Vector((0, -1, 0))] * 9, 9, 4.2, inward=(0, 1506, 960), sink=6, slim=True)
    gem(a, "goldH", (0, 1509, 1034), (0, -1, 0), [(0, 17), (10, 0), (0, -17), (-10, 0)], 8)
    for s in (1, -1):
        gem(a, "goldH", (s * 27, 1501.5, 1012), (0, -1, 0), [(0, 13), (6, 0), (0, -13), (-6, 0)], 5)
    for px, key, w in ((-48, "ribbon", 9), (42, "leatherL", 8)):
        strap(a, key, (px, 1508, 868), (0, -1, 0), w, 950, 5)
        medal(a, (px, 1501, 958), (0, -1, 0), 14.5, "goldH", "gem")
    medal(a, (-48, 1501, 892), (0, -1, 0), 14.5, "goldH", "goldD")
    gem(a, "goldH", (42, 1502, 892), (0, -1, 0), [(9, 11), (9, -11), (-9, -11), (-9, 11)], 4.5, table=0.62, deep=5)


PARTS = (body, tassets, hang, tabard)
