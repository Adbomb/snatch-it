"""Крысиный король (босс 3 King Squeak, D142 п. 8): ноги. В игре нет.

По листу владельца: бедро в шерсти, шестигранный наколенник пирамидой, стальной понож с золотым кантом, сзади — стальные голенища с кожаными
ремнями, стальной башмак с тремя золотыми когтями; носки врозь. Колено — шар шерсти под наколенником: при сгибе дыр нет.
Завитки с поножа убраны: на их месте ромб.
Зависит от: ratking2_forms.py, ratking2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import SIDES  # noqa: E402
from ratking2_forms import H, Shell, edging, gem, lathe, lock, loft, solid, sweep, tint, tube  # noqa: E402

# понож: отступ от середины голени, столбец, строка — от внутренней стороны к наружной
GREAVE = (((-46, 1594, 1070), (-28, 1568, 1074), (3, 1550, 1080), (33, 1576, 1070), (53, 1628, 1060)), ((-35, 1602, 1122), (-19, 1580, 1123), (5, 1565, 1124), (28, 1592, 1121), (44, 1650, 1118)),
          ((-34, 1606, 1190), (-14, 1584, 1187), (14, 1562, 1160), (40, 1590, 1170), (57, 1658, 1184)))
KNEE = ((0, 1558, -46), (43, 1588, -21), (43, 1590, 20), (0, 1556, 48), (-42, 1586, 20), (-42, 1584, -21))  # наколенник: отступ, столбец, от середины вниз
TOES = ((-25, 1552, (128, 1501)), (1, 1545, (164, 1494)), (26, 1556, (192, 1512)))  # место у подъёма, столбец, кончик когтя


def leg(a, t, s):
    def on(p):
        return Vector((s * p[0], p[1], p[2]))
    a.group = "LegUpper" + t
    tube(a, "fur", [on(p) for p in ((72, 1628, 905), (78, 1628, 940), (92, 1624, 987), (102, 1616, 1024), (102, 1604, 1052))], [(36, 46), (41, 50), (46, 54), (45, 51), (30, 34)], (1, 0, 0), 8)
    for x, c, dx, dc, w in ((78, 1569, -0.35, -1, 34), (120, 1573, 0.5, -0.9, 36), (146, 1615, 1, -0.1, 38)):
        lock(a, "fur", on((x - dx * 3, c - dc * 6, 980)), on((x + dx * 6, c + dc * 4, 1026)), (s * dx, dc, 0), w, 8)

    a.group = "LegLower" + t
    calf = ((102, 1602, 1022, 20), (102, 1606, 1038, 37), (102, 1620, 1072, 36), (103, 1628, 1073, 37), (103, 1642, 1116, 37), (103, 1642, 1117, 32), (103, 1642, 1136, 31), (103, 1642, 1137, 35),
            (101, 1642, 1178, 32), (99, 1640, 1198, 25))
    rings = [[on((x + r * math.sin(g), c - r * 1.1 * math.cos(g), q)) for g in (math.tau * k / 7 for k in range(7))] for x, c, q, r in calf]
    i = loft(a, "steelD", rings)
    tint(a, i, "fur", lambda p, n: p.z < 1072.3)
    tint(a, i, "leather", lambda p, n: 1117.2 < p.z < 1136.3 or p.z > 1180)
    sh = Shell([[on((100 + x, c, r)) for x, c, r in row] for row in GREAVE], on((100, 1650, 1120)))
    sh.fill(a, "steel", on((100, 1614, 1092)))
    rim = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (2, 3), (2, 4), (1, 4), (0, 4)]
    edging(a, "goldH", [sh.up(*q, 0) for q in rim], [sh.normal(*q) for q in rim], [9, 9, 12, 12, 14, 12, 12, 9, 9], 5, inward=on((100, 1570, 1110)), sink=5, slim=True)
    gem(a, "goldH", on((105, 1562, 1127)), (0.1, -1, -0.03), [(0, 20), (8, 0), (0, -20), (-8, 0)], 6)
    # наколенник: золотая рамка, боковые углы отогнуты назад, внутри стальная пирамида
    o = Vector((107, 1560, 1044))
    tilt = [(x * 0.99 + r * 0.14, c, r * 0.99 - x * 0.14) for x, c, r in KNEE]  # наколенник чуть завален наружу низом
    pts = [on((o.x + x * k, o.y + (c - o.y) * (0.4 + 0.6 * k) + d, o.z + r * k)) for k, d in ((1.0, 12), (0.99, -4), (0.8, -10), (0.74, -5)) for x, c, r in tilt] + [on((o.x + 1, 1530, o.z - 6))]
    i = solid(a, "goldH", pts, [[m * 6 + j, m * 6 + (j + 1) % 6, m * 6 + 6 + (j + 1) % 6, m * 6 + 6 + j] for m in range(3) for j in range(6)] + [[18 + j, 18 + (j + 1) % 6, 24] for j in range(6)] + [list(range(6))])
    tint(a, i, "steel", lambda p, n: math.hypot(abs(p.x) - o.x, p.z - o.z) < 24 and n.y < 0.2 and p.y < 1570)
    i = lathe(a, "steel", on((136, 1610, 1046)), (s, 0, 0), ((17, 0), (17, 9), (11, 13)), 7)
    tint(a, i, "goldH", lambda p, q: abs(q.x) < 0.9)

    a.group = "Foot" + t
    H(a, "steelD", [on(p) for p in ((80, 1690, 1236.5), (120, 1690, 1236.5), (76, 1640, 1236.5), (126, 1640, 1236.5), (86, 1688, 1196), (114, 1688, 1196), (82, 1662, 1176), (116, 1662, 1176), (76, 1636, 1190),
                                    (124, 1636, 1190))])
    d = Vector((0.31, -0.95, 0)).normalized()  # носок наружу
    u = Vector((-d.y, d.x, 0))
    rows = ((1662, 25, 1176, 1238), (1604, 34, 1181, 1239), (1603, 31, 1189, 1239), (1545, 38, 1209, 1240))
    rings = []
    for col, w, top, low in rows:
        p = Vector((99, 1640, 0)) + d * ((1640 - col) / 0.95)
        rings.append([on((p.x + u.x * i, p.y + u.y * i, r)) for i, r in ((-w, low), (-w, lerp2(top, low, 0.45)), (-w * 0.52, top), (w * 0.52, top), (w, lerp2(top, low, 0.45)), (w, low))])
    loft(a, "steelD", rings)
    for x, col, (tx, tc) in TOES:
        root = Vector((99, 1640, 0)) + d * ((1640 - col) / 0.95) + u * x
        tip = Vector((tx, tc, 0))
        w = tip - root
        line = [Vector((*(root - w * 0.2).xy, 1222)), Vector((*(root + w * 0.18).xy, 1216)), Vector((*(root + w * 0.5).xy, 1219))]
        sweep(a, "steelD", [on(p) for p in line], [12, 13, 11], [13, 14, 11], (1, 0, 0), 5, caps=(False, True))
        sweep(a, "gold", [on(p) for p in (Vector((*(root + w * 0.3).xy, 1217)), Vector((*(root + w * 0.8).xy, 1213)), Vector((*tip.xy, 1239)))], [9, 9, 0], [9, 10, 0], (1, 0, 0), 5, caps=(False, False), sharp=True)


def lerp2(a, b, t):
    return a + (b - a) * t


def legs(a):
    for t, s in SIDES:
        leg(a, t, s)


PARTS = (legs,)
