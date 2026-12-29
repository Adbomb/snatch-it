"""Сфинкс (босс 4, D142): широкий воротник с подвеской, щитки с голубым камнем, грудь и плечи из каменных блоков. В игре нет.

Вместо знаков, похожих на письмена (лист: воротник, подвеска, щитки), — простые фигуры: ромбы, полоски, лучи солнца.
- воротник — накидка по кривым листа: внутренний обод у шеи, пояс синих полей с золотыми перемычками, широкий наружный обод; лежит на груди и плечах;
- щиток — выпуклая восьмигранная плита на плече: наружный обод, тёмное поле с лучами, оправа и гранёный камень;
- грудь — «бочонок» из граней, верх передних лап — отдельные мощные блоки. Низ на этом этапе срезан.
Точки — (отступ от середины вида спереди, столбец вида сбоку, строка).
Зависит от: boss_parts2.py, sphinx2_forms.py, sphinx2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sphinx2_forms import H, M, SIDES, inset, lerp, normals, relief, scaled, skin, stack  # noqa: E402,F401

# перемычки воротника от середины груди (0) через плечо к спине: точки внутреннего края полей и наружного
INNER = ((0, 1403, 791), (24, 1402.6, 790), (45, 1403, 785.6), (68, 1407, 776), (89, 1416, 755), (105, 1434, 730), (116, 1456, 705), (123, 1485, 684), (123, 1524, 680), (114, 1560, 694), (88, 1584, 704), (0, 1596, 702))
OUTER = ((0, 1400, 819), (25, 1400, 818), (56, 1402, 813.6), (85, 1408, 799), (111, 1420, 771), (131, 1441, 742.6), (146, 1463, 714), (154.5, 1489, 696.4), (155.6, 1528, 693), (144, 1568, 709), (106, 1594, 722), (0, 1609, 722))
MID = (0, 1512, 830)  # середина груди: наружу — от неё


def collar(a):
    a.group = "Torso"
    cols = []  # столбцы: середина, потом по два на перемычку; у задних перемычек нет
    for k, (p, q) in enumerate(zip(INNER, OUTER)):
        p, q = Vector(p), Vector(q)
        if k in (0, len(INNER) - 1):
            cols.append((p, q))
            continue
        for d in ((-1, 1) if k <= 8 else (0,)):
            j = k + d
            w = 2.8 / max((Vector(INNER[j]) - p).length, 1) if d else 0
            cols.append((p.lerp(Vector(INNER[j]), w), q.lerp(Vector(OUTER[j]), w * 0.86)))
    rows = [[], [], [], []]
    for p, q in cols:
        d = (q - p).normalized()
        rows[0].append(p - d * 8.5)
        rows[1].append(p)
        rows[2].append(q)
        rows[3].append(q + d * 9.5)
    nn = normals(rows, MID)
    for j in range(len(cols)):  # ободья выпуклые: наружный край ниже, край у полей выше
        rows[1][j] = rows[1][j] + nn[1][j] * 2.2
        rows[2][j] = rows[2][j] + nn[2][j] * 2.6
    fields = range(2, 17, 2)  # поле — между перемычками; первое, у подвески, золотое, дальше синие
    tint = {**{(1, j): "goldL" for j in range(len(cols))}, (1, 17): "blue", (1, 18): "blue"}
    cells = {(1, j): ("goldD" if j == 2 else "blue", 3.6) for j in fields}
    for _, s in SIDES:
        relief(a, rows, "goldL", cells, 11, MID, s, wall="goldD", tint=tint, lies=10)
        for m, j in enumerate(fields):
            figure(a, [Vector(rows[i][k]) for i, k in ((1, j), (1, j + 1), (2, j + 1), (2, j))], m % 2, s, "goldL" if j == 2 else "spark")
        for u in (0.12, 0.42, 0.72):  # сзади поле гладкое: золотые планки
            j = 17 if u < 0.4 else 18
            q0, q1 = [Vector(rows[i][j]).lerp(Vector(rows[i][min(j + 1, len(cols) - 1)]), u) for i in (1, 2)]
            w = (Vector(rows[2][len(cols) - 1]) - Vector(rows[2][17])).normalized() * 1.5
            H(a, "goldL", [tuple(c + w * k + nn[1][17] * h) for c in (q0, q1) for k, h in ((-1, -1), (1, -1), (0, 1.5))], s)
        up = [rows[0][j] for j in range(5, 17, 2)]  # скат от внутреннего обода к шее — ожерелье из тёмных плиток
        skin(a, [tuple(p) for p in up] + [(p.x * 0.6, lerp(p.y, 1480, 0.35), p.z - 14) for p in up],
             [((i, i + 1, len(up) + i + 1, len(up) + i), ("goldD", "gold")[i % 2]) for i in range(len(up) - 1)], s, inside=(40, 1500, 900))


def figure(a, q, kind, s, key="spark"):
    """Простая светящаяся фигура на синем поле q (четыре угла по кругу): ромб или шестигранная бусина."""
    c = sum(q, Vector()) / 4
    u = ((q[1] + q[2]) - (q[0] + q[3])) / 4  # вдоль воротника
    v = ((q[2] + q[3]) - (q[0] + q[1])) / 4  # от шеи наружу
    n = u.cross(v).normalized()
    n = n if n.dot(c - Vector(MID)) > 0 else -n
    c = c - n * 2.0

    def at(x, y, h):
        return tuple(c + u * x + v * y + n * h)
    pts = [(0, -0.62), (0.5, 0), (0, 0.62), (-0.5, 0)] if kind == 0 else [(0.42 * math.cos(k), 0.46 * math.sin(k)) for k in (math.pi * i / 3 for i in range(6))]
    stack(a, at, [(pts, -2, key), (pts, 1.2, key)], (key, 3.4, (0, 0)), s)


def gorget(a):
    """Перед воротника между концами платка: обод с насечкой, синий пояс с золотыми лучами, плитка с ромбом."""
    a.group = "Torso"
    xt, xb = (0, 9, 10.4, 19, 21.6, 31, 33.6, 46, 50), (0, 9.6, 11, 24, 27, 38.6, 41.6, 53, 57)
    lines = ((723, 14, 0, 1407), (729, 13, 0, 1405), (745, 10, 0.1, 1402.4), (752, 10, 0.2, 1401), (779, 9, 1, 1398.6), (788, 8, 1, 1398))
    grid = []
    for r, sag, k, c in lines:
        row = []
        for x0, x1 in zip(xt, xb):
            x = lerp(x0, x1, k)
            row.append((x, c + 13 * (x / 50) ** 2, r - sag * (x / 50) ** 2))
        grid.append(row)
    cells = {(1, j): ("goldD", 1.8) for j in (0, 2, 4, 6)}
    cells.update({(3, j): ("blue", 3.0) for j in (2, 4, 6)})
    cells[3, 0] = ("gold", 2.4)
    for _, s in SIDES:
        relief(a, grid, "gold", cells, 9, (0, 1500, 760), s, wall="goldD", tint={(i, j): "goldL" for i in (0, 2) for j in range(8)} | {(4, j): "goldL" for j in range(8)} | {(3, j): "goldL" for j in range(8)}, lies=8)
    stack(a, lambda u, v, h: (u, 1399.6 - h + (v - 766) * -0.08, v), [([(0, 756.6), (5.6, 766), (0, 775.4), (-5.6, 766)], -1, "goldD"), ([(0, 756.6), (5.6, 766), (0, 775.4), (-5.6, 766)], 3.6, "goldD")], ("goldL", 5, (0, 766)))


def pendant(a):
    """Подвеска — щит остриём вниз: рамка, на поле полукруг солнца, голубой ромб и три полоски."""
    a.group = "Pendant"
    shape = [(-16, 791), (16, 791), (23, 799), (23, 866), (0, 883), (-23, 866), (-23, 799)]

    def at(u, v, h):
        return u, 1390 + (v - 791) * 0.2 - h, v
    stack(a, at, [(inset(shape, 1.5), -11, "goldD"), (shape, -9, "gold"), (shape, 0.4, "goldL"), (inset(shape, 2.6), 2.4, "goldL"), (inset(shape, 7.4), 2.0, "goldD"), (inset(shape, 8.4), -1.6, "gold")], ("gold", None, None))
    gem = [(0, 822), (8, 834.5), (0, 847), (-8, 834.5)]
    stack(a, at, [(scaled(gem, 1.32), -2, "goldL"), (scaled(gem, 1.32), 0.4, "goldL"), (scaled(gem, 1.02), 1.4, "gem")], ("gem", 4.2, (0, 834.5)))
    disc = [(5.4 * math.cos(k), 811 + 5.4 * math.sin(k)) for k in (math.pi * (1 + i / 4) for i in range(5))]
    stack(a, at, [(disc, -2, "goldL"), (disc, 0.8, "goldL")], ("goldL", 1.6, (0, 809)))
    for r, w in ((853.6, 9.4), (859.4, 6.4), (865.2, 3.4)):
        M(a, "goldL", [at(w, r - 1.5, -2), at(w, r + 1.5, -2), at(w - 0.8, r, 0.8)])


PLATE = [(1453, 752), (1462.6, 798), (1520, 821.4), (1569, 787), (1572, 745), (1551, 715), (1512, 703), (1471, 717)]
JEWEL = [(1482.6, 746), (1488.6, 768.4), (1515, 777), (1537.4, 760), (1534.6, 735), (1523, 725), (1509.6, 721), (1491, 729)]


def shield(a, s):
    a.group = "FUpper" + ("L" if s > 0 else "R")
    mid = (1512, 750)

    def at(c, r, h):
        k = (c - 1524) / 68
        return 159.5 - 23 * k * k + (r - 765) * 0.06 + h * (0.98 if k < 0 else 0.96), c + h * k * 0.62, r + h * 0.04
    stack(a, at, [(scaled(PLATE, 0.96, mid), -10, "goldD"), (PLATE, -5, "gold"), (PLATE, 3, "goldL"), (scaled(PLATE, 0.93, mid), 5, "goldL"), (scaled(PLATE, 0.83, mid), 4.4, "goldD"), (scaled(PLATE, 0.81, mid), 0.6, "gold"),
                  (scaled(JEWEL, 1.36, mid), 0.6, "goldD"), (scaled(JEWEL, 1.33, mid), 5.4, "goldL"), (scaled(JEWEL, 1.12, mid), 6.6, "goldD"), (JEWEL, 3.6, "gem"), (scaled(JEWEL, 0.6, mid), 8, "gem")], ("gem", 9.2, mid), s)
    for deg in (-12, 12, 36, 60, 84, 108, 132, 156, 180):  # лучи вокруг камня: расходятся по тёмному полю
        k = math.radians(deg)
        e, f = Vector((math.cos(k), math.sin(k))), Vector((-math.sin(k), math.cos(k)))
        r0 = ray(scaled(JEWEL, 1.36, mid), mid, e) + 2.6
        r1 = ray(scaled(PLATE, 0.81, mid), mid, e) - 2.2
        if r1 - r0 < 4:
            continue
        pts = [(Vector(mid) + e * r + f * w, h) for r, w, h in ((r0, -1.8, -1.6), (r0, 1.8, -1.6), (r1, -3.6, -1.6), (r1, 3.6, -1.6), (r0 + 0.6, 0, 2.2), (r1 - 0.8, 0, 2.6))]
        H(a, "goldL", [at(p.x, p.y, h) for p, h in pts], s)


def ray(pts, c, d):
    """Расстояние от c до контура pts в сторону d."""
    c, best = Vector(c), 0
    for i in range(len(pts)):
        p, q = Vector(pts[i]) - c, Vector(pts[(i + 1) % len(pts)]) - c
        e = q - p
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-9:
            continue
        t, u = (p.x * e.y - p.y * e.x) / den, (p.x * d.y - p.y * d.x) / den
        if t > 0 and -1e-6 <= u <= 1 + 1e-6:
            best = max(best, t)
    return best


def chest(a):
    """Грудь — крупные блоки: верхний клин с двумя скулами, под ним киль — клин остриём вниз, как на листе; спина и рёбра — sphinx2_back.py."""
    a.group = "Torso"
    M(a, "stone", [(46, 1409, 788), (50, 1411.6, 832), (48, 1421, 856), (84, 1440, 786), (82, 1440, 828), (70, 1452, 861), (100, 1480, 800), (100, 1540, 800), (62, 1440, 700), (100, 1500, 700),
                   (90, 1560, 700), (88, 1590, 800), (80, 1590, 850), (84, 1490, 850), (12, 1409, 836), (12, 1417, 859)])
    M(a, "stone", [(12, 1418.6, 860.2), (46, 1422.6, 857.2), (66, 1455, 862), (30, 1446, 884), (4, 1449, 897), (4, 1478, 919), (50, 1490, 889), (74, 1500, 858), (74, 1590, 858), (44, 1590, 903), (5, 1530, 924), (5, 1590, 919),
                   (60, 1470, 846), (62, 1586, 842)])
    # загривок: ворот под платком сзади — без него видна пустота вокруг шеи
    M(a, "blueD", [(86, 1512, 712), (84, 1560, 712), (54, 1578, 712), (60, 1516, 676), (56, 1552, 676), (40, 1562, 676), (52, 1470, 712), (52, 1480, 690)])
    M(a, "gold", [(61, 1516, 673), (57, 1553, 673), (41, 1564, 673), (62, 1514, 681), (58, 1555, 681), (42, 1566, 681), (40, 1490, 676)])


def arm(a, s):
    """Плечо — мощный гранёный блок: широкая передняя грань, скошенный низ; сзади под ним второй блок."""
    a.group = "FUpper" + ("L" if s > 0 else "R")
    H(a, "stone", [(80, 1463, 816), (130, 1455, 810), (130, 1451.6, 860), (90, 1455, 863), (75, 1467, 838), (147, 1474, 812), (153, 1500, 834), (148, 1476, 858), (152, 1506, 860), (96, 1474, 889),
                   (124, 1470, 889), (140, 1488, 884), (138, 1506, 886), (98, 1506, 889), (82, 1480, 878), (95, 1476, 745), (125, 1468, 745), (143, 1485, 742), (148, 1515, 740), (144, 1545, 745),
                   (120, 1560, 742), (90, 1550, 745), (152, 1555, 818), (133, 1571, 822), (96, 1569, 822), (74, 1520, 828), (150, 1548, 842), (132, 1566, 843), (98, 1564, 843)], s)
    H(a, "stone", [(149, 1507, 846), (149, 1550, 844.6), (130, 1568, 846), (100, 1566, 846), (82, 1510, 846), (151, 1512, 866), (149, 1551, 866), (131, 1563, 868), (102, 1561, 868), (84, 1512, 868),
                   (136, 1508, 893), (136, 1540, 893), (124, 1550, 893), (106, 1550, 893), (92, 1512, 893)], s)


def upper(a):
    chest(a)
    for _, s in SIDES:
        arm(a, s)
        shield(a, s)


PARTS = [upper, collar, gorget, pendant]
