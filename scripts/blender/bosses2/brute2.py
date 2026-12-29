"""Барахольщик (босс 2 Bargain Brute, D142 п. 7 и 9): голова, капюшон, шарф, наплечники, грудь до пояса. В игре нет.

Лист владельца 2026-12-27 — assets/concepts/refs_bosses/boss2_brute_ref.jpg, не в git. Сборка всей модели — brute2_flex.py.
Решения владельца: лица-черепа нет — под капюшоном железная маска из склёпанных пластин, без дыры носа, зубов и дёсен; на месте
рта решётка из вертикальных прорезей с тёплым светом; круглые горящие очки, медная челюсть с двумя выступами, бордовый
капюшон и шарф остаются; выражение хитрое и ворчливое. Он мощный — сразу видно босса (2026-12-28): сила в массе — плечи, шея, челюсть,
брови; голова не больше, чем на листе.
Конструкция:
- маска: полоса от лба до носа с заклёпками, лобные пластины, тяжёлые брови козырьком над очками, щёки, губа, печная дверца рта;
- хитрость: левая бровь глубже лежит на стекле — прищур, правая чуть выше; ворчливость: брови сходятся вниз, угол губы опущен;
- подвижное: челюсть на верхних болтах (за ней топка), две брови, заслонки внутри очков — веки;
- очки — тела вращения: чашка, обод, стекло; переход жёлтый → оранжевый рисует материал (after), треугольников не тратит;
- челюсть: железный щит подбородка в глубине, два свободных клыка-стойки в башмаках, литая губа, плечи к ушам с заклёпками;
- капюшон и шарф — цельные оболочки по кривым листа (Shell), кайма из ломаных пластин, шнур, стежки, заплатка на левом боку; у шарфа глубокие
  складки и рваный край по всей длине.
Точки — (отступ от середины вида спереди 370, столбец вида сбоку, строка). Лицо в −y, левый бок +x, земля z = 0.

Кадры — brute2_flex.py с BRUTE_ONLY=main.
Зависит от: boss_parts2.py, brute2_forms.py, brute2_paint.py.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import H, M, SIDES, V, basis, lerp, recolour, rivet  # noqa: E402

from brute2_forms import BODY, Shell, b_cone, b_tint, belt, edging, flat, frame4, lathe, level, m_face, on_body, plaque, sheet, slab, solid, spline, under  # noqa: E402
from brute2_paint import AIM, EYE, KP  # noqa: E402


# ── капюшон ───────────────────────────────────────────────────────────────────────────────────────────────────────────
EDGE = ((0, 1351, 575), (27, 1360, 586), (46, 1377, 600), (56, 1395, 618), (61, 1409, 638), (70, 1421, 660), (74, 1430, 678), (56, 1431, 698))  # внутренний край каймы
F = ((0, 1367, 561), (25, 1373, 571), (42, 1386, 583), (55, 1400, 599), (64, 1413, 618), (72, 1427, 640), (80, 1441, 666), (63, 1447, 703))
HOOD = (F,
        ((0, 1396, 544), (26, 1400, 550), (47, 1411, 565), (62.5, 1421, 586), (74, 1432, 610), (81, 1444, 636), (80.5, 1455, 661), (60, 1459, 702)),
        ((0, 1438, 528.5), (26, 1439, 534), (46.5, 1444, 551), (64, 1451, 575), (76, 1459, 602), (83, 1466, 631), (81, 1471, 658), (58, 1472, 703)),
        ((0, 1480, 531), (25, 1480, 536.5), (46, 1483, 553.5), (62, 1487, 577), (72.5, 1489, 604), (78.5, 1490, 632), (76, 1488, 660), (55, 1484, 702)),
        ((0, 1508, 545.5), (23, 1507, 549.5), (40, 1502, 562), (55, 1502, 585), (67, 1503, 610), (73, 1502, 637), (70, 1499, 665), (52, 1495, 702)),
        ((0, 1494, 559.5), (18, 1495, 562.5), (34, 1499, 573), (51, 1508, 591), (64, 1514, 613), (70, 1513, 639), (67, 1508, 666), (51, 1501, 702)),
        ((0, 1531, 566), (23, 1530, 570), (42, 1528, 583), (56, 1526, 602), (65, 1523, 623), (69, 1519, 645), (66, 1514, 670), (51, 1508, 702)))


def both(half):
    """Кривая целиком: правая половина зеркалом, 0 — макушка в середине."""
    return tuple((-x, c, r) for x, c, r in reversed(half[1:])) + tuple(half)
TOP = 7  # номер макушки в целой кривой
hood = Shell([both(r) for r in HOOD], lambda u, v: Vector((0, lerp(1400, 1480, u / 6), 640)), TOP)
rim = Shell([both(EDGE), both(F)], lambda u, v: Vector((0, 1440, 640)), TOP)
FOLD = ((0, 0, 9), (0.6, 1.5, 0), (1.2, 2.5, 3.8), (1.8, -8.5, 3.4), (2.4, 4.0, 2.4), (2.95, -8.0, 1.4), (3.5, 2.0, 1.4), (4, 0, 9), (6, 0, 9))


def folds(u, v):
    """Крупные мягкие складки по бокам: от верха плавно набирают глубину; у макушки и у каймы ткань натянута."""
    q = abs(v - TOP)
    for (u0, h0, q0), (u1, h1, q1) in zip(FOLD, FOLD[1:]):
        if u0 <= u <= u1:
            f0, f1 = (h * min(1.0, max(0.0, (q - w) / 3.0)) for h, w in ((h0, q0), (h1, q1)))
            return lerp(f0, f1, (u - u0) / (u1 - u0))
    return 0.0
SEAT = []  # дерево граней капюшона: накладки садятся на настоящие грани, а не на гладкую кривую


def seat(u, v):
    """Точка на грани капюшона и направление наружу."""
    p, n = hood.at(u, v), hood.normal(u, v)
    o, d = V(*(p + n * 30)), V(*p) - V(*(p + n * 30))
    hit = SEAT[0].ray_cast(o, d.normalized())
    return (sheet(hit[0]) if hit[0] is not None else p), n


def c_brim(v, w):
    """Доля поперёк каймы, на которой до шнура ровно w точек листа."""
    p = rim.at(1.0, v)
    d, t = rim.at(0.0, v) - p, (rim.at(1.0, min(v + 0.1, 2 * TOP)) - rim.at(1.0, max(v - 0.1, 0))).normalized()
    return 1 - w / (d - t * d.dot(t)).length


def cowl(a):
    a.group = "Head"
    us = [u for u, _, _ in FOLD[:-1]] + [5, 6]
    q = (0, 0.5, 1.2, 2, 2.9, 3.8, 4.7, 5.5, 6.3, 7)
    vs = [TOP - k for k in reversed(q[1:])] + [TOP + k for k in q]
    nv, nu = len(vs), len(us)
    pts = [hood.up(u, v, folds(u, v)) for u in us for v in vs]
    k = len(pts)
    deep = ((0.0, -4.5), (0.7, -7.0), (1.7, -8.0))  # изнанка: только видимая спереди полость, дальше тёмное дно
    pts += [hood.up(u, v, h) for u, h in deep for v in vs] + [Vector((0, 1474, 640))]
    faces = []
    for i in range(nu - 1):
        for j in range(nv - 1):  # диагонали везде сверху вниз и назад: складки идут ровными полосами, без осколков
            p, q_, r, o = i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j
            faces += [[p, q_, r], [p, r, o]] if vs[j] >= TOP else [[p, q_, o], [q_, r, o]]
    faces += [[j + 1, j, k + j, k + j + 1] for j in range(nv - 1)]
    faces += [[k + i * nv + j + 1, k + i * nv + j, k + (i + 1) * nv + j, k + (i + 1) * nv + j + 1] for i in range(2) for j in range(nv - 1)]
    faces += [[k + 2 * nv + j + 1, k + 2 * nv + j, len(pts) - 1] for j in range(nv - 1)]
    n = solid(a, "hood", [tuple(p) for p in pts], faces)
    bm = a.parts[n][0]
    bm.verts.index_update()
    recolour(a, n, "hoodD", None, [f for f in bm.faces if sum(p.index >= k for p in f.verts) > 1])
    SEAT[:] = [BVHTree.FromBMesh(a.parts[n][0])]
    # кайма: толстые пластины одной ширины, углы обломаны; (от, до по шнуру; ширина в начале, на изломе, в конце; место излома; подъём)
    plates = {1: ((0, 1.4, 13.5, 12.4, 8.6, 0.8, 3.0), (1.44, 2.72, 12.6, 13.4, 11.0, 0.35, 4.6), (2.76, 3.86, 9.0, 12.8, 12.6, 0.25, 2.8), (3.9, 4.96, 12.8, 13.4, 9.4, 0.72, 4.4),
                  (5.0, 5.96, 11.6, 13.0, 12.2, 0.5, 2.8), (6.0, 7.0, 9.6, 13.2, 12.4, 0.3, 4.2)),
              -1: ((0, 1.1, 13.5, 12.6, 12.0, 0.6, 3.0), (1.14, 2.37, 9.0, 12.8, 13.4, 0.28, 4.4), (2.41, 3.56, 12.4, 13.2, 9.2, 0.75, 2.8), (3.6, 4.74, 12.0, 13.2, 12.6, 0.5, 4.6),
                   (4.78, 5.78, 9.4, 12.6, 12.8, 0.3, 2.8), (5.82, 7.0, 13.2, 12.4, 10.6, 0.7, 4.2))}
    for s, row in plates.items():
        for q0, q1, w0, wm, w1, m, h in row:
            pts = []
            for q, w, u in ((q0, w0, 0.84), (lerp(q0, q1, m), wm, 0.9), (q1, w1, 0.84)):
                v = TOP + s * q
                low = c_brim(v, w)
                h = h if q < TOP else -2.5  # нижний конец уходит под шарф
                pts += [rim.up(u, v, h * 0.5), rim.up(u, v, -4), rim.up(low + 0.09, v, h), rim.up(low, v, h - 1.8), rim.up(low + 0.05, v, h - 9.5 + 0.3 * q)]
            H(a, "trim", [tuple(p) for p in pts])
    # шнур по краю капюшона: одним прутком, ребром наружу
    line = [TOP + k * w for k, row in ((-1, (7, 6.3, 5.5, 4.7, 3.8, 2.9, 2, 1)), (1, (0, 1, 2, 2.9, 3.8, 4.7, 5.5, 6.3, 7))) for w in row]
    ring = []
    for i, v in enumerate(line):
        p, o = rim.at(1.0, v), (rim.normal(0.98, v) + hood.normal(0.05, v)).normalized()
        d = (rim.at(1.0, line[min(i + 1, len(line) - 1)]) - rim.at(1.0, line[max(i - 1, 0)])).normalized()
        w = d.cross(o).normalized()
        p = p - o * (4.5 if v in (0, 2 * TOP) else 0)  # концы уходят под шарф
        ring += [p + w * 2.6 - o * 0.8, p + w * 1.0 + o * 3.4, p - w * 1.0 + o * 3.4, p - w * 2.6 - o * 0.8]
    m = len(line)
    solid(a, "cord", [tuple(p) for p in ring], [[i * 4 + j, i * 4 + j + 1, i * 4 + 5 + j, i * 4 + 4 + j] for i in range(m - 1) for j in range(3)] +
          [[3, 2, 1, 0], [m * 4 - 4 + j for j in range(4)]])


def tag(a, key, shell, u, v, w, h, turn=0.0, t=2.0, top=0.8):
    """Накладка на ткань: прямоугольник w × h, повёрнутый на turn (градусы), толщиной t. top = 0 — стежок: ребро вместо верха."""
    p, n = seat(u, v)
    _, y, x = basis(n)
    c, s_ = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    ex, ey = x * c + y * s_, y * c - x * s_
    low = [tuple(p + ex * i * w / 2 + ey * j * h / 2 - n * 1.6) for i in (-1, 1) for j in (-1, 1)]
    up = [(i * 0.84, j) for i in (-1, 1) for j in (-1, 1)] if top else [(-0.7, 0), (0.7, 0)]
    H(a, key, low + [tuple(p + ex * i * w / 2 * (top or 1) + ey * j * h / 2 * (top or 1) + n * t) for i, j in up])


def c_staple(a, u, v, w, turn):
    """Скоба: две короткие перекладины рядом, длина w; сидят на грани капюшона."""
    p, n = seat(u, v)
    _, y, x = basis(n)
    x = Matrix.Rotation(math.radians(turn), 3, n) @ x
    y = n.cross(x)
    for d, k in ((-2.7, 1.0), (2.7, 0.82)):
        q = p + y * d
        H(a, "thread", [tuple(q + x * i * w * k * e + y * j * f - n * h) for i in (-0.5, 0.5) for j in (-1, 1) for e, f, h in ((1, 2.0, 1.6), (0.86, 1.5, -1.6))])


def stitches(a):
    a.group = "Head"
    for i in range(5):  # шов по макушке: короткие стежки поперёк
        tag(a, "stitch", hood, 0.3 + i * 0.27, TOP, 9.0 - (i % 2) * 2.6, 1.9, 8 * (-1) ** i, 1.2, 0)
    for i in range(3):  # сама нитка шва
        p, q = (seat(0.14 + (i + k) * 0.46, TOP)[0] for k in (0, 1))
        H(a, "stitch", [tuple(e + Vector((x, 0, z))) for e in (p, q) for x, z in ((-1.2, 1.5), (1.2, 1.5), (0, -0.7))])
    for s in (1, -1):
        for u, v, w, t in ((0.5, 1.98, 9.5, 12), (1.05, 1.74, 8.8, 16)) + (((1.58, 1.45, 7.6, 20),) if s < 0 else ()):
            c_staple(a, u, TOP + v * s, w, t * s)
    # заплатка на левом боку: скошенный квадрат, сидит на гранях капюшона; стежки мелкие, поперёк края
    c = [(x, y) for x, y in ((-25, -6), (1, -22), (24, 1), (-2, 24))]  # углы на листе сбоку от середины (1439, 594)

    def at(p, h=0.0):
        o, d = V(130, 1439 + p[0], 594 + p[1]), Vector((-1, 0, 0.12)).normalized()
        hit = SEAT[0].ray_cast(o, d)
        return sheet(hit[0]) + PATCH * h
    grid = [[tuple(lerp(lerp(c[0][m], c[1][m], i / 2), lerp(c[3][m], c[2][m], i / 2), j / 2) for m in (0, 1)) for j in range(3)] for i in range(3)]
    lift = [1.0] * 9
    for _ in range(3):
        for i in range(17):
            for j in range(17):
                x, y = i / 8, j / 8
                m, n = min(int(x), 1), min(int(y), 1)
                w = {(m, n): (1 - x + m) * (1 - y + n), (m + 1, n): (x - m) * (1 - y + n), (m, n + 1): (1 - x + m) * (y - n), (m + 1, n + 1): (x - m) * (y - n)}
                p = [sum(grid[e][f][z] * k for (e, f), k in w.items()) for z in (0, 1)]
                q = sum(((at(grid[e][f]) + PATCH * lift[e * 3 + f]) * k for (e, f), k in w.items()), Vector())
                miss = (at(p) - q).dot(PATCH) + 0.6
                if miss > 0:
                    for (e, f), k in w.items():
                        lift[e * 3 + f] += miss * k * 1.05
    top = [at(p, lift[i * 3 + j]) for i, r in enumerate(grid) for j, p in enumerate(r)]
    low = [at((p[0] * 1.05, p[1] * 1.05), -2.5) for r in grid for p in r]
    edge = (0, 1, 2, 5, 8, 7, 6, 3)
    solid(a, "patch", [tuple(p) for p in top + low], [[i, i + 1, i + 4, i + 3] for i in (0, 1, 3, 4)] + [[9 + i, 9 + i + 3, 9 + i + 4, 9 + i + 1] for i in (0, 1, 3, 4)] +
          [[edge[(i + 1) % 8], edge[i], 9 + edge[i], 9 + edge[(i + 1) % 8]] for i in range(8)])
    cloth = BVHTree.FromBMesh(a.parts[-1][0])

    def on(p, h):
        """Точка на заплатке, приподнятая на h."""
        hit = cloth.ray_cast(V(130, 1439 + p[0], 594 + p[1]), Vector((-1, 0, 0.12)).normalized())[0]
        return (sheet(hit) if hit else at(p, 1.0)) + PATCH * h
    for i in range(4):
        for j, k in enumerate((0.17, 0.39, 0.61, 0.83)):
            m = [lerp(c[i][w], c[(i + 1) % 4][w], k) for w in (0, 1)]
            d = Vector((c[(i + 1) % 4][0] - c[i][0], c[(i + 1) % 4][1] - c[i][1])).normalized()
            out = Vector((-d.y, d.x)) if Vector((-d.y, d.x)).dot(Vector(m)) > 0 else Vector((d.y, -d.x))
            size = 4.2 + (i + j * 2) % 3 * 0.5
            top = [at((m[0] + out.x * x + d.x * y, m[1] + out.y * x + d.y * y), 1.5) if x > 0 else on((m[0] + out.x * x + d.x * y, m[1] + out.y * x + d.y * y), 1.1) for x in (-2.8, -0.6, size) for y in (-1.1, 1.1)]
            H(a, "thread", [tuple(p) for p in top] + [tuple(top[q] - PATCH * 3.2) for q in (0, 1, 4, 5)])


PATCH = Vector((0.93, -0.12, -0.34)).normalized()  # куда смотрит заплатка


# ── маска ─────────────────────────────────────────────────────────────────────────────────────────────────────────────


def mask(a):
    a.group = "Head"
    # основа: почти чёрная глубина за пластинами — глазницы, провалы по бокам челюсти и горло под решёткой
    M(a, "ironD", [(30, 1390, 584), (48, 1406, 596), (54, 1416, 624), (48, 1414, 660), (25, 1394, 664), (18, 1391, 690), (44, 1440, 590), (56, 1440, 640), (40, 1440, 692)])
    M(a, "ironD", [(22, 1392, 680), (32, 1398, 690), (32, 1398, 709), (22, 1393, 710), (36, 1440, 684), (34, 1466, 700), (32, 1462, 717)])
    M(a, "ironD", [(34, 1378, 603), (34, 1378, 622), (46, 1400, 600), (46, 1400, 624)])
    for t, s in SIDES:
        a.group = "Head"
        # лоб: две пластины внахлёст на сторону
        slab(a, "m_iron", [(7, 1376, 603), (7, 1391, 580), (25, 1392.6, 582), (27, 1380, 604)], 8, s)
        slab(a, "m_iron", [(24, 1381, 605), (24, 1394, 582), (45, 1404, 594), (53, 1407, 612)], 8, s)
        cheek(a, s)
        goggle(a, s)
        a.group = "Brow" + t
        brow(a, s)
        a.group = "Lid" + t
        shutter(a, s)
    a.group = "Head"
    nose(a)
    lip(a)
    grille(a)
    furnace(a)


def nose(a):
    """Середина маски: лобная плита клином сходит между очками, брови уходят под её края — одна масса; ниже, в глубине,
    перемычка очков и тупой щиток, дыр нет."""
    rings = [[(w, c + 16, r), (w, c + 3.5, r), (w * 0.52, c, r)] for r, w, c in ((579, 9.5, 1388), (593, 10.5, 1368), (601.8, 11.6, 1350.4), (604.2, 12, 1347.6), (623.6, 9, 1347.6))]
    for i, key in enumerate(("m_iron", "m_iron", "m_browL", "m_brow")):  # низ — одного железа с бровями, фаска идёт по всем трём
        M(a, key, rings[i] + rings[i + 1])
    under(a)
    rivet(a, (0, 1377, 586.8), (0, -0.7, -1), 4.2, 1, "m_rivet")
    rivet(a, (0, 1347.6, 613.6), (0, -1, 0), 4.8, 1, "m_rivet", 0.5)
    M(a, "m_copper", [(12, 1369, 620), (12, 1369, 631.5), (5, 1364, 620), (5, 1364, 631.5), (12, 1386, 620), (12, 1386, 631.5)])
    rings = [[(w, c + 20, r), (w, c + 7, r), (w * 0.6, c, r)] for r, w, c in ((630, 9, 1369), (640, 13, 1366), (649, 18.5, 1363.6), (659.5, 21, 1367.6))]
    for i in range(3):
        M(a, "m_iron", rings[i] + rings[i + 1])


BROW = {1: ((5.6, 629, 609), (15, 625, 603), (29.5, 621, 600), (42, 619.4, 602.6), (49.6, 621, 610)),  # левая опущена и давит на стекло
        -1: ((5.6, 624.6, 607), (15.5, 620.2, 600), (29.5, 617.8, 596.6), (41, 617, 599.4), (49.6, 618.6, 607))}  # отступ, низ, верх: правая чуть выше, но тоже хмурая


def brow(a, s):
    """Бровь — тяжёлый литой козырёк: отвесное лицо далеко впереди обода, фаска по верху, скат к куполу лба; снизу тень."""
    rings = []
    for (x, low, top), c, back in zip(BROW[s], (1351.2, 1348.8, 1348.2, 1351, 1357), (1384, 1384, 1378, 1371, 1370)):
        q = lerp(low, top, 0.66)
        rings.append([(x, c, low), (x, c + 1.0, q), (x, c + 3.4, q - 2.4), (x, c + 9.5, top), (x, back, top + (back - c - 9.5) * 0.22), (x, back, low)])
    for p, q in zip(rings, rings[1:]):
        H(a, "m_brow", p + q, s)
        k = len(a.parts) - 1
        under(a)
        m_face(a, k, "m_browL", [(s * x, c, r) for x, c, r in p[1:3] + q[1:3]])
    (x, low, top), (x1, low1, top1) = BROW[s][2:4]
    rivet(a, (lerp(x, x1, 0.62), 1350.4, lerp(low, top, 0.33)), (0.2, -1, -0.08), 4.2, s, "m_rivet", 0.5)


def goggle(a, s):
    """Очки: глубокая чашка из двух ступеней, широкий бронзовый обод со скосами, выпуклое стекло; между ними — тёмный волосок."""
    (x, c, r), ro, ri = EYE
    ax = Vector((AIM * s, -1, 0)).normalized()
    side = Vector((1, AIM * s, 0)).normalized()
    p = Vector((x * s, c, r))

    def disc(rad, d, n=12):
        return [tuple(p + ax * d + (side * math.cos(t) + Vector((0, 0, 1)) * math.sin(t)) * rad) for t in (math.tau * (i + 0.5) / n for i in range(n))]
    H(a, "m_brassD", disc(ro - 1.6, -7) + disc(ro - 1.9, -20))
    H(a, "m_brassD", disc(ro - 4.2, -19) + disc(ro - 5.2, -40))
    i = lathe(a, "m_brass", p, ax, [(ro - 1.6, -10.5), (ro, -9), (ro, 1.2), (ro - 2.6, 5.0), (ri + 2.2, 5.6), (ri + 1.2, 4.4), (ri + 1.2, -4)], n=18)
    axis, o = V(*(p + ax)) - V(*p), V(*p)
    thin, dark = [], []  # внутренний скос обода и колодец вокруг стекла
    for f in a.parts[i][0].faces:
        q = f.calc_center_median() - o
        k = q.dot(axis) / KP ** 2
        if (q / KP - axis / KP * k).length < ri + 2.1:
            (thin if k > 4.4 else dark).append(f)
    recolour(a, i, "m_brassL", None, thin)
    recolour(a, i, "socket", None, dark)
    lathe(a, "lensL" if s < 0 else "lensR", p, ax, [(ri, 3.0), (ri * 0.62, 4.8), (0, 5.4), (0, -2)], n=18)
    # ремешок очков уходит под капюшон
    H(a, "leather", [(34, 1391, 623), (34, 1391, 637), (38, 1386, 623), (38, 1386, 637), (68, 1424, 626), (68, 1424, 642), (60, 1426, 626), (60, 1426, 642)], s)
    H(a, "m_brass", [(38 + 0.62 * t + 0.79 * n, 1386 + 0.79 * t - 0.62 * n, q) for t in (9, 14) for n, w in ((-4, 9.6), (2.2, 9.6), (3.4, 8.2)) for q in (630 - w + t * 0.06, 630 + w + t * 0.06)], s)  # петля


LID = (9.8, 20.9, 51)  # заслонка очков: ось позади середины стекла, радиус, размах (градусы); на столько же с запасом она уходит вверх
LID_OPEN = 106  # поворот открытой заслонки назад-вверх


def shutter(a, s):
    """Железная заслонка внутри очков: купол из трёх полос внахлёст ходит вокруг поперечной оси, как веко. Построена открытой —
    спрятана за ободом и бровью; закрыть — повернуть часть Lid на LID_OPEN вниз."""
    (x, c, r), _, _ = EYE
    ax, z = Vector((AIM * s, -1, 0)).normalized(), Vector((0, 0, -1))
    side = Vector((1, AIM * s, 0)).normalized()
    back, rad, span = LID
    o = Vector((x * s, c, r)) - ax * back
    lift = Matrix.Rotation(math.radians(LID_OPEN), 3, side)
    if (lift @ ax).dot(z) < 0:
        lift = lift.transposed()

    def at(up, turn, h):
        """Точка купола: up — вверх от середины, turn — вбок (градусы, по кругу стекла), h — над куполом."""
        u, w = math.radians(up), math.radians(turn)
        return tuple(o + lift @ ((ax * math.cos(u) + z * math.sin(u)) * math.cos(w) + side * math.sin(w)) * (rad + h))
    bands = ((51, 15), (17, -19), (-17, -51))
    for i, (hi, lo) in enumerate(bands):
        rows = []
        for up, h in ((hi, -1.2 if i else 0), (lo, 0.9), (lo, -1.6)):
            wide = math.degrees(math.acos(min(1, math.cos(math.radians(span)) / math.cos(math.radians(min(abs(up), span - 6))))))
            rows.append([at(up, wide * k, h) for k in (-1, -0.45, 0.45, 1)])
        q = [p for row in rows for p in row]
        k = solid(a, "m_lid", q, [[m * 4 + j, m * 4 + j + 1, (m + 1) % 3 * 4 + j + 1, (m + 1) % 3 * 4 + j] for m in range(3) for j in range(3)] + [[0, 4, 8], [3, 11, 7]])
        m_face(a, k, "m_lidL", rows[1] + rows[2])


def cheek(a, s):
    """Щека под очками: узкая плита от щитка назад, под ней — вторая, тёмная, до самой челюсти."""
    d = 6.0 if s < 0 else -1.5
    slab(a, "m_iron", [(15, 1371, 649), (17, 1371, 662 + d), (34, 1385, 663.6 + d), (45, 1397, 657 + d * 0.5), (52, 1407, 649.6), (52.6, 1408, 640), (34, 1384, 645)], 9, s)
    under(a)
    rivet(a, (40.6, 1391.6, 654 + d * 0.4), (0.7, -0.75, 0), 4.0, s, "m_rivet")
    # щека ниже — тёмное клёпаное железо в глубине, от косяка дверцы до виска: за челюстью нет чёрного провала
    q = ((25.6, 1381, 657), (40, 1398.6, 655), (52, 1410.6, 645), (53.6, 1413, 692), (45, 1404, 708), (26.4, 1384, 710))
    plaque(a, "m_cheek", [(x, c, r + (d if i == 0 else 0)) for i, (x, c, r) in enumerate(q)], 8, 2.4, s, "m_cheekL", (4, 5))
    H(a, "m_cheek", [(x + n * 0.78, c - n * 0.62, r) for x, c, r in ((37.4, 1395.6, 660), (43.2, 1402.8, 660), (37.4, 1395.6, 704), (43.2, 1402.8, 704)) for n in (-2, 3.2)], s)  # полоса по шву
    for r in (670, 684, 698):
        rivet(a, (42.4, 1397.0, r), (0.78, -0.62, 0), 3.0, s, "m_rivet")
    # висок: железная плита за щекой, на ней держится плечо челюсти
    H(a, "m_iron", [(x - t, c, r) for x, c, r in ((50, 1403, 641), (54.6, 1420, 630), (57, 1437, 634), (56.4, 1437, 688), (52.6, 1418, 690), (49.4, 1404, 668)) for t in (0, 7)], s)


SMIRK = ((-27.6, 1381, 664.2), (-16, 1367, 663.4), (1, 1360.6, 659.4), (16, 1365.6, 655.8), (28, 1377, 650.6))  # губа: правый угол опущен, левый поддёрнут


def lip(a):
    """Верхняя губа — толстая косая полоса, она же притолока печной дверцы: ворчливая ухмылка."""
    rings = [[(x, c + 12, r - 4.6), (x, c + 2.4, r - 4.6), (x, c, r - 2.4), (x, c, r + 2.2), (x, c + 2.4, r + 4.6), (x, c + 12, r + 4.6)] for x, c, r in SMIRK]
    for p, q in zip(rings, rings[1:]):
        H(a, "m_iron", p + q)
        under(a)
    for x, c, r in ((-13, 1365.2, 662.6), (13, 1364.2, 656.6)):
        rivet(a, (x, c, r), (0.02 * x, -1, 0), 3.6, 1, "m_rivet")


def mouth(x):
    """Дверца в точке x: столбец по дуге и строка губы над ней."""
    q = min(max(x, -28), 27.99)
    i = next(i for i in range(4) if q < SMIRK[i + 1][0])
    p, o = SMIRK[i], SMIRK[i + 1]
    return 1367.5 + 8 * (x / 24) ** 2, lerp(p[2], o[2], (q - p[0]) / (o[0] - p[0]))


def sill(x):
    """Низ прорезей: спрятан за медной губой, виден только при открытой челюсти."""
    return 694.5 - 0.05 * x


M_DOOR = 699.5  # низ дверцы: за медной губой; ниже — открытая топка
M_SLOT = (4, 9.0, 1.5)  # прорезей, шаг, половина ширины: железа между ними больше, чем света


def grille(a):
    """Рот — дверца печи: гнутая железная плита с узкими прорезями, жар только в глубине; перекладина и косяки."""
    n, step, w = M_SLOT
    xs = [-22.0] + [(i - (n - 1) / 2) * step + k for i in range(n) for k in (-w, w)] + [22.0]
    m = len(xs)
    rows = []
    for x in xs:
        c, r = mouth(x)
        rows.append((x, c, (r, r + 7.4, sill(x), M_DOOR)))
    verts = [(x, c, r) for x, c, q in rows for r in q]
    verts += [(x, 1384, r) for x, _, q in (rows[0], rows[-1]) for r in (q[0], q[3])]
    b = m * 4  # задние углы: b, b + 1 — справа, b + 2, b + 3 — слева
    faces = [[i * 4 + j, i * 4 + 4 + j, i * 4 + 5 + j, i * 4 + 1 + j] for i in range(m - 1) for j in range(3) if j != 1 or i % 2 == 0]
    faces += [[b, b + 1, b + 3, b + 2], [i * 4 for i in range(m)] + [b + 2, b], [i * 4 + 3 for i in range(m)] + [b + 3, b + 1],
              [0, 1, 2, 3, b + 1, b], [m * 4 - 4 + j for j in range(4)] + [b + 3, b + 2]]
    deep = len(verts)
    for i in range(1, m - 1, 2):  # прорезь — карман: стенки и дно светятся
        q = (i * 4 + 1, i * 4 + 5, i * 4 + 6, i * 4 + 2)
        k = len(verts)
        verts += [(x, c + 3.2, r) for x, c, r in (verts[j] for j in q)]
        faces += [[q[j], q[(j + 1) % 4], k + (j + 1) % 4, k + j] for j in range(4)] + [[k, k + 1, k + 2, k + 3]]
    k = solid(a, "m_door", verts, faces)
    bm = a.parts[k][0]
    bm.verts.index_update()
    recolour(a, k, "m_fire", None, [f for f in bm.faces if any(v.index >= deep for v in f.verts)])
    H(a, "m_ironD", [(x, mouth(x)[0] + d, 672 - 0.2 * x + r) for x in (-21, -11, 0, 11, 21) for d, r in ((-1.6, -1.0), (-1.6, 1.0), (0.6, -1.8), (0.6, 1.8))])
    for _, s in SIDES:  # косяки
        x = mouth(s * 22)[1]
        H(a, "m_iron", [(k, mouth(k)[0] + d, r) for k, d in ((19, -0.6), (20.4, -1.8), (26, -1.0), (27.4, 13), (19, 12)) for r in (x, 712)], s)


def furnace(a):
    """Топка под дверцей: видна, только когда челюсть открыта. Гнутая раскалённая стенка ярче прорезей, по бокам — железо."""
    ring = [(-29, 1380.4), (-19, 1388.6), (0, 1391), (19, 1388.6), (29, 1380.4)]
    n = len(ring)
    pts = [(x, c + t, r) for t, r in ((0, 693), (0, 725), (5, 725), (5, 693)) for x, c in ring]
    k = solid(a, "m_ironD", pts, [[i * n + j, i * n + j + 1, (i + 1) % 4 * n + j + 1, (i + 1) % 4 * n + j] for i in range(4) for j in range(n - 1)] +
              [[i * n for i in range(4)], [i * n + n - 1 for i in range(4)]])
    m_face(a, k, "m_blaze", pts[:2 * n])


# ── челюсть ───────────────────────────────────────────────────────────────────────────────────────────────────────────
M_POST = ((711.8, 14.6, 36.8, 1358.4, 22), (696, 15.4, 36.5, 1355, 26), (683, 18.2, 33.6, 1353.4, 21), (669, 22.2, 30.2, 1355.6, 13), (658.6, 25, 27.6, 1359.4, 5))  # строка, края, перед, глубина


def jaw(a):
    """Челюсть — главная масса лица: два гранёных клыка-стойки в башмаках, литая губа, железный щит подбородка, плечи к ушам.
    Ходит на верхних болтах плеч (RIG["Jaw"]): открывается до 32°, за ней — топка."""
    a.group = "Jaw"
    # щит подбородка в глубине между стойками и башмаками: два наклона, снизу губа вперёд
    M(a, "m_chin", [(16, 1360.6, 692), (16, 1364.4, 712), (16, 1382, 692), (16, 1382, 712)])
    M(a, "m_chin", [(15.4, 1364.4, 712), (15, 1361, 727), (15, 1363, 731.6), (15.4, 1382, 712), (15, 1384, 731.6)])
    under(a)
    # литая нижняя губа: толстый брус, углы опущены; за ней прячется низ прорезей
    edge = [(0, 1353.8, 690), (11, 1354.4, 690.6), (19.8, 1356.6, 693), (0, 1351.8, 692.2), (11, 1352.4, 692.8), (19.8, 1354.8, 695.2)]
    M(a, "m_copper", edge + [(0, 1352.4, 702.4), (12, 1353.2, 702.8), (20, 1356, 704.8), (0, 1366, 689.2), (19.8, 1366.6, 692.2), (0, 1366, 704), (20, 1368, 706)])
    m_face(a, len(a.parts) - 1, "m_copperL", edge + [(-x, c, r) for x, c, r in edge])
    under(a, "m_copperD")
    for _, s in SIDES:
        # клык-стойка с ребром, стоит свободно
        post = [[(x0, c + 2.4, r), (lerp(x0, x1, 0.38), c - 2.6, r), (x1, c + 4.6, r), (x1 - 0.8, c + d, r), (x0 + 0.6, c + d - 2, r)] for r, x0, x1, c, d in M_POST]
        for p, q in zip(post, post[1:]):
            H(a, "m_copper", p + q, s)
            k = len(a.parts) - 1
            recolour(a, k, "m_copperL", lambda n: n.x * s < -0.75)
            recolour(a, k, "m_copperD", lambda n: n.x * s > 0.35 and n.y < -0.2)  # наружная грань темнее: видно ребро
        # башмак: толстый угловой блок поверх подножия клыка
        H(a, "m_copperD", [(11.6, 1358.4, 711.8), (22.6, 1353.6, 711), (37, 1361, 710.2), (11.4, 1356.8, 713.4), (22.6, 1351.6, 712.6), (38, 1360.2, 711.8),
                           (12.4, 1360.4, 732.6), (22.6, 1356.6, 733.4), (34, 1365, 732.4), (12.4, 1378, 711.6), (37, 1381, 710.2), (13, 1380, 732.6), (33, 1384, 732)], s)
        # боковина уходит за клык, плечо к уху лежит поверх неё; между клыком и плечом — глубокий вырез
        plaque(a, "m_copper", [(32, 1368.6, 684), (44, 1393, 700.6), (49.6, 1408, 712), (47, 1402, 722), (36.6, 1389, 733), (28, 1373, 733)], 7, 2.2, s, "m_copperL", (0, 1))
        plaque(a, "m_copper", [(47.6, 1393.4, 701), (54.4, 1406.4, 664), (56.8, 1413.6, 652.6), (58.6, 1424, 659.6), (59.4, 1430, 687.6), (54, 1411, 714.6), (50, 1399, 716)], 8.6, 1.8, s, "m_copperL", (0, 1, 2))
        rivet(a, (52.2, 1403.6, 704), (0.86, -0.5, 0), 5.2, s, "m_rivet")
        rivet(a, (57.6, 1416, 667.6), (0.9, -0.42, 0), 5.4, s, "m_rivet")
    # дно и нутро
    k = len(a.parts)
    coals = [(18, 1377, 715), (38, 1396, 713), (46, 1412, 706)]
    M(a, "m_ironD", coals + [(40, 1424, 712), (24, 1380, 730), (36, 1392, 727), (46, 1409, 713), (40, 1428, 709)])
    recolour(a, k, "m_fire", lambda n: n.z > 0.8)  # на дне челюсти — жар, как на поду печи

# ── шарф ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
# Места вдоль кольца: 0 — спереди, 5 — левое плечо, ±10 — загривок, −5 — правое. Таблицы — в местах −8, −6 … 10.
# Главный вал: ось (отступ, столбец, строка), куда смотрит гребень, полуширина, высота; верхний валик: радиус, глубина борозды
# под ним. Две косые складки по главному валу — FOLDS: место поперёк (−1 низ … 1 верх) и глубина, сначала нижняя.
WRAP = ((-88, 1521, 590, -0.35, -0.35, -0.87, 18, 12, 5, 0.7), (-101, 1492, 648, -0.64, -0.6, -0.48, 18, 13, 4.5, 0.8),
        (-78, 1455, 703, -0.42, -0.85, -0.3, 16, 11, 3, 0.6), (-43, 1439, 747, -0.2, -0.93, -0.28, 15, 12.5, 1.5, 0.4),
        (-2, 1431, 760, 0, -0.96, -0.28, 13.5, 12.5, 3.4, 0.6), (40, 1438, 746, 0.2, -0.93, -0.3, 12, 11, 5, 0.9),
        (77, 1455, 702, 0.42, -0.85, -0.3, 14, 11, 6.2, 0.9), (100, 1492, 646, 0.64, -0.6, -0.48, 17, 12, 5, 0.6),
        (88, 1521, 589, 0.35, -0.35, -0.87, 17, 11, 5, 0.3), (0, 1541, 560, 0, -0.12, -1, 17, 11, 5, 0.9))
FOLDS = ((-0.3, 0.3, 0.3, 0.2), (-0.12, 0.62, 0.4, 0.3), (-0.22, 0.66, 0.46, 0.55), (-0.4, 0.3, 0.5, 0.66), (-0.3, 0, 0.34, 0.62),
         (-0.3, 0.5, 0.36, 0.3), (-0.12, 0.68, 0.45, 0), (-0.3, 0.66, 0.36, 0.5), (-0.4, 0.3, 0.2, 0.5), (-0.3, 0, 0.3, 0.2))
FROM = (-9.2, -8, -7, -6, -5, -4, -3, -2, -1.2, -0.4, 0.4, 1.2, 2, 3, 4, 5, 6, 7, 8, 9.2)  # места сечений


def loop(row, k):
    """Строка таблицы row в месте k: гладко, по замкнутому кольцу."""
    u = (k + 8) / 2
    i = math.floor(u)
    f = u - i
    p0, p1, p2, p3 = (row[(i + d) % len(row)] for d in (-1, 0, 1, 2))
    return [(2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3) / 2 for a, b, c, d in zip(p0, p1, p2, p3)]


def c_lean(k):
    """Главный вал в месте k: ось, направление поперёк (к горлу), наружу и числа из таблицы."""
    q = loop(WRAP, k)
    t = Vector(loop(WRAP, k + 0.2)[:3]) - Vector(loop(WRAP, k - 0.2)[:3])
    o = Vector(q[3:6]).normalized()
    e = t.cross(o).normalized()
    return Vector(q[:3]), e if e.dot(Vector((0, 1470, 660)) - Vector(q[:3])) > 0 else -e, o, q[6:]


def c_sect(k):
    """Сечение в месте k от борозды над подолом до горла: 11 точек; складки — точки 3 и 5, борозда под валиком — 7."""
    p, e, o, (w, d, r, g) = c_lean(k)
    r, g = max(r, 0.6), min(max(g, 0), 1)
    q1, h1, q2, h2 = loop(FOLDS, k)
    bump = 1.0 * math.sin(k * 2.3 + 0.7)
    row = ((-1.02 * w, -3), (-0.84 * w, 0.6 * d), (lerp(-0.84, q1, 0.6) * w, d + bump), (q1 * w, d * (1 - max(h1, 0))), (lerp(q1, q2, 0.45) * w, d * 1.06 - bump),
           (q2 * w, d * (1 - max(h2, 0))), (lerp(q2, 0.93, 0.42) * w, d * 1.02), (0.93 * w, lerp(0.62 * d, 0.1 * d, g)), (w + r * 1.1, 0.3 * d + r * 0.9), (w + r * 2.1, 0.1 * d), (w + r * 2.1 + 3, -20))
    return [p + e * u + o * v for u, v in row]


def c_hem(k, z=0.0):
    """Край подола в месте k; z — вылет лохмотьев (меньше нуля — зарубка)."""
    q = loop(HEM, k)
    o = Vector(q[3:6]).normalized()
    p = c_lift(q[:3], o, 0, q[6] + 0.8 * math.sin(k * 3.1))
    if z:  # лохмотья — продолжение подола вниз по груди
        d = Vector((p.x, 0, p.z - 640)).normalized() + Vector((0, 0, 0.3))
        p = c_lift(p + (d - o * d.dot(o)).normalized() * z, o, 3.0)
    return p


def c_over(pts, faces, outs, low=3.4):
    """Подол нигде не тонет в груди: где грань ниже low над жилетом, её точки приподнимаются; outs — куда, по номерам точек."""
    spots = [(i / 4, j / 4, (4 - i - j) / 4) for i in range(5) for j in range(5 - i)]
    for _ in range(4):
        add = {}
        for f in faces:
            for w in spots:
                p = sum((pts[i] * k for i, k in zip(f, w)), Vector())
                o = sum((outs[i] * k for i, k in zip(f, w)), Vector()).normalized()
                miss = (c_lift(p, o, low) - p).dot(o)
                for i, k in zip(f, w):
                    if miss > 0.05 and k:
                        add[i] = max(add.get(i, 0), miss)
        for i, d in add.items():
            pts[i] = pts[i] + outs[i] * d


def c_strip(top, low):
    """Треугольники между двумя линиями; точка линии — (номер вершины, место вдоль кольца)."""
    i, j, out = 0, 0, []
    while i < len(top) - 1 or j < len(low) - 1:
        if j == len(low) - 1 or (i < len(top) - 1 and top[i + 1][1] <= low[j + 1][1]):
            out.append([top[i][0], top[i + 1][0], low[j][0]])
            i += 1
        else:
            out.append([top[i][0], low[j + 1][0], low[j][0]])
            j += 1
    return [f for f in out if len(set(f)) == 3]


def c_torn(a, k0, tips, k1):
    """Лоскут на нижнем краю главного вала: корень утоплен в вал, острия свисают наружу и вниз."""
    def at(k, z, deep=0.0):
        p, e, o, (w, d, *_) = c_lean(k)
        return p - e * (0.8 * w - deep) + o * (0.62 * d - 0.8 - 1.6 * deep) + (Vector((0, 0, 0.3)) - e - o * 0.2).normalized() * z
    ks = (k0, (k0 + k1) / 2, k1)
    pts = [at(k, 0) for k in ks] + [at(k, 0, 3.0) for k in ks] + [at(k, z) for k, z in tips]
    root, low = ([(i + d, k) for i, k in enumerate(ks)] for d in (0, 3))
    edge = [root[0], *((6 + i, k) for i, (k, _) in enumerate(tips)), root[2]]
    solid(a, "c_fray", [tuple(p) for p in pts], c_strip(root, edge) + [f[::-1] for f in c_strip(low, edge)] + [[0, 1, 4, 3], [1, 2, 5, 4]])
# лохмотья: (начало, острия (место, вылет), конец); вылет меньше нуля — зарубка
TATTERS = ((-6.75, ((-6.6, 5), (-6.42, 8), (-6.36, 5)), -6.2), (-6.16, ((-6.04, 8), (-5.95, 5)), -5.88), (-5.85, ((-5.7, 5), (-5.4, 12), (-5.3, 8.5), (-5.18, 10)), -4.9),
           (-4.87, ((-4.72, 9), (-4.58, 5)), -4.43), (-4.4, ((-4.28, -3.5),), -4.15),
           (-4.0, ((-3.82, 6), (-3.62, 12), (-3.5, 9), (-3.35, 11)), -3.1), (-3.05, ((-2.92, 6), (-2.74, 12), (-2.64, 7), (-2.52, 10)), -2.42), (-2.4, ((-2.3, -3),), -2.15),
           (-1.98, ((-1.84, 5), (-1.68, 13), (-1.56, 9.5), (-1.2, 18), (-1.05, 23), (-0.92, 16), (-0.74, 18.5), (-0.52, 11), (-0.36, 13), (-0.2, 6)), 0.0), (0.03, ((0.14, 6), (0.3, 10)), 0.43), (0.45, ((0.55, -3),), 0.7),
           (0.95, ((1.05, 5), (1.3, 13), (1.4, 9), (1.56, 11.5), (1.7, 5)), 1.85), (1.88, ((2.0, 6), (2.2, 13), (2.32, 7)), 2.43), (2.45, ((2.55, 5), (2.68, 9)), 2.9), (3.15, ((3.24, -4),), 3.35),
           (3.38, ((3.52, 6), (3.74, 12), (3.86, 7), (4.14, 13), (4.28, 6)), 4.47),
           (4.5, ((4.66, 6), (4.86, 18), (4.95, 9), (5.12, 11), (5.22, 5)), 5.5), (5.53, ((5.7, 11), (5.82, 6)), 5.92), (5.95, ((6.06, 6), (6.12, 4), (6.25, 7)), 6.45))
# обтрёпанный край самого вала на плечах: (начало, острия, конец) — лежит поверх подола
C_TORN = ((-6.4, ((-6.25, 7), (-6.05, 11), (-5.9, 7)), -5.2), (-4.2, ((-4.05, 6), (-3.9, 10), (-3.75, 6)), -3.3), (3.1, ((3.25, 6), (3.42, 10), (3.55, 6)), 4.0),
          (4.2, ((4.35, 7), (4.5, 11), (4.6, 7), (4.8, 9)), 5.2), (7.8, ((7.95, 7), (8.15, 11), (8.3, 6)), 8.8), (-7.5, ((-7.3, 7), (-7.12, 12), (-7.0, 8), (-6.85, 10)), -6.5), (-5.0, ((-4.86, 6), (-4.72, 9)), -4.45), (5.35, ((5.5, 6), (5.74, 14), (5.86, 7), (6.1, 9)), 6.4),
          (6.8, ((6.95, 6), (7.14, 10), (7.24, 6)), 7.6))
C_BODY = []  # деревья граней жилета и ремней: шарф ложится на настоящую грудь, какой бы её ни вылепили


def c_lift(p, o, low, high=None):
    """Поднимает точку над грудью вдоль o: выше low, если задано high — ровно на него. Мимо груди — точка остаётся."""
    o = Vector(o).normalized()
    p = Vector(p)
    a, b = V(*(p + o * 60)), V(*p)
    hits = [h[3] / KP for h in (t.ray_cast(a, (b - a).normalized(), 120 * KP) for t in C_BODY) if h[0] is not None]
    if not hits or min(hits) > 85:
        return p
    h = min(hits) - 60  # грудь ниже точки на h
    return p + o * (high - h) if high is not None else p + o * max(0.0, low - h)
# подол: точка над телом, откуда искать грудь, наружу, просвет над жилетом
HEM = ((-147, 1624, 602, -0.1, 0, -1, 4), (-122, 1518, 651, -0.45, -0.75, -0.5, 4.5), (-98, 1482, 716, -0.3, -0.95, -0.2, 5), (-54, 1462, 773, -0.1, -1, -0.1, 6.5),
       (-3, 1458, 787, 0, -1, -0.1, 5), (50, 1462, 768, 0.1, -1, -0.1, 6.8), (95, 1482, 714, 0.3, -0.95, -0.2, 5), (121, 1518, 651, 0.45, -0.75, -0.5, 4.5),
       (147, 1624, 602, 0.1, 0, -1, 4), (0, 1606, 575, 0, 0, -1, 4))


def c_dark(k, j):
    """Глубокая ли складка в месте k: j = 3 и 5 — косые на валу, 7 — борозда под верхним валиком."""
    r, g = c_lean(k)[3][2:]
    _, h1, _, h2 = loop(FOLDS, k)
    return (j == 3 and h1 > 0.28) or (j == 5 and h2 > 0.28) or (j == 7 and g > 0.35 and r > 2)


def scarf(a):
    """Шарф — бычья шея: тяжёлый главный вал, тонкий верхний валик, косая складка, рваный подол поверх жилета."""
    C_BODY[:] = [BVHTree.FromBMesh(p[0]) for p in a.parts if p[3] == "Torso" and p[1] in ("b_vest", "b_strap", "b_leather", "b_belly")]
    a.group = "Neck"
    n = len(FROM)
    pts, faces = [], []

    def put(p):
        pts.append(p)
        return len(pts) - 1
    rows = [c_sect(k) for k in FROM]
    m = len(rows[0])
    mid, low = [], []
    for k, r in zip(FROM, rows):
        o = Vector(loop(HEM, k)[3:6])
        r[0] = c_lift(r[0], o, 3.0)
        mid.append(c_lift(c_hem(k).lerp(r[0], 0.5) + o.normalized() * (2.0 + 1.5 * math.sin(k * 2.7)), o, 5.0))
        low.append(c_lift(mid[-1] - o.normalized() * 3.6, o, 0, -4))  # изнанка начинается в глубине, под подолом
    grid = [[put(p) for p in r] for r in rows]

    def ring(line):
        return line + [(line[0][0], line[0][1] + 20)]
    top, low = (ring([(put(p), k) for p, k in zip(line, FROM)]) for line in (mid, low))
    skirt = []
    base = {k: put(c_hem(k)) for k in {*FROM, *(q for t0, tips, t1 in TATTERS for q in (t0, t1, *(tips[i][0] for i in range(1, len(tips) - 1, 3) if len(tips) > 4)))}}
    base.update({q: put(c_hem(q, z)) for _, tips, _ in TATTERS for q, z in tips if z < 0})
    line = sorted((k, i) for k, i in base.items())
    edge = [(i, k) for k, i in line]
    skirt += c_strip(top, ring(edge))
    spot = {i: k for i, k in top[:-1] + edge}
    for t0, tips, t1 in TATTERS:
        if tips[0][1] < 0:
            continue
        under_ = [q for q in edge if t0 <= q[1] <= t1]
        flap = [under_[0], *((put(c_hem(q, z)), q) for q, z in tips), under_[-1]]
        skirt += c_strip(under_, flap)
        spot.update(flap)
        i = edge.index(under_[0])
        edge[i:i + len(under_)] = flap
    c_over(pts, skirt, {i: Vector(loop(HEM, k)[3:6]).normalized() for i, k in spot.items()})
    faces += [(f, 3) for f in skirt] + [(f[::-1], 1) for f in c_strip(low, ring(edge))]
    for i, k in enumerate(FROM):
        o = (i + 1) % n
        faces.append(([top[i][0], top[i + 1][0], grid[o][0], grid[i][0]], 0))
        for j in range(m - 1):
            q = [grid[i][j], grid[o][j], grid[o][j + 1], grid[i][j + 1]]
            if j in (3, 5, 7) and c_dark(k, j) and not c_dark(FROM[i - 1], j):  # складка начинается и кончается остриём
                faces += [(q[:3], 1), ([q[0], q[2], q[3]], 0)]
            elif j in (3, 5, 7) and c_dark(k, j) and not c_dark(FROM[o], j):
                faces += [([q[0], q[1], q[3]], 1), (q[1:], 0)]
            else:
                faces.append((q, 2 if j == 9 else int(j == 0 or c_dark(k, j))))
    bm = bmesh.new()
    vs = [bm.verts.new(V(*p)) for p in pts]
    ink = bm.faces.layers.int.new("ink")
    for f, c in faces:
        bm.faces.new([vs[i] for i in f])[ink] = c
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    a._add(bm, "scarf", None, None)
    i = len(a.parts) - 1
    for c, key in ((1, "scarfD"), (2, "c_deep"), (3, "c_fray")):
        recolour(a, i, key, None, [f for f in bm.faces if f[ink] == c])
    for row in C_TORN:
        c_torn(a, *row)
    a.group = "ScarfTail"
    # свисающие рваные концы — слева на листе: выходят из-под подола и лежат на груди
    strip(a, "c_rag", c_hang([(-79, -47, 740, 1, 1), (-80, -46, 768, 2.6, 4.5), (-76, -48, 788, 3.6, 6), (-77, -49, 808, 3, 5.5)]), 4.2, c_hang([(-68, -68, 832, 0, 4), (-52, -52, 820, 0, 4)], True))
    strip(a, "c_fray", c_hang([(-90, -70, 690, 1, 1.0), (-95, -74, 712, 1.6, 4), (-99, -77, 744, 2.6, 10.5), (-95, -79, 772, 2.4, 6)]), 3.6, c_hang([(-93, -93, 800, 0, 4), (-83, -83, 785, 0, 4)], True))
    x, r = -62, 794
    c = c_lift((x, 1460, r), (0, -1, 0), 0, 11).y
    H(a, "leather", [(x + k * w, c + d, r + j * w) for w, d in ((2.6, 3), (2.0, -1.6)) for k in (-1, 1) for j in (-1, 1)])


def c_hang(rows, tip=False):
    """Концы шарфа на груди: (левый край, правый, строка, выпуклость, просвет) → сечения strip или острия (tip)."""
    out = []
    for x0, x1, r, h, up in rows:
        c = min(c_lift((lerp(x0, x1, k), 1460, r), (0, -1, 0), 0, up).y for k in (0, 0.5, 1))
        out.append((x0, c, r) if tip else (x0, x1, c, r, h))
    return out


def strip(a, key, rows, t, tails):
    """Свисающая полоса ткани: rows — (левый край, правый, столбец, строка, выпуклость посередине), конец — два языка."""
    v = []
    for x0, x1, c, r, h in rows:
        m = lerp(x0, x1, 0.42)
        v += [(x0, c, r), (m, c - h, r + 0.5), (x1, c + 0.6, r - 1), (x1, c + 0.6 + t, r - 1), (x0, c + t, r)]
    n = len(rows)
    b = (n - 1) * 5
    k = len(v)
    faces = [[i * 5 + j, i * 5 + (j + 1) % 5, i * 5 + 5 + (j + 1) % 5, i * 5 + 5 + j] for i in range(n - 1) for j in range(5)] + [[4, 3, 2, 1, 0]]
    m = (Vector(v[b + 1]) + Vector((0, t + rows[-1][4], 0)))
    v += [tuple(m), *tails]
    for tip, loop_ in ((k + 1, (b, b + 1, k, b + 4)), (k + 2, (b + 1, b + 2, b + 3, k))):
        faces += [[loop_[i], loop_[(i + 1) % 4], tip] for i in range(4)]
    faces[(n - 2) * 5 + 3] = [b - 5 + 3, b - 5 + 4, b + 4, k, b + 3]
    solid(a, key, v, faces)

# ── плечи и грудь ─────────────────────────────────────────────────────────────────────────────────────────────────────


def b_seam(a, s):
    """Шов жилета от плеча до пояса: косые стежки-бруски по краю бордового переда."""
    for i, r in enumerate((712, 742, 772, 801)):
        pts = []
        for v, d in ((1.68, -1.6), (1.8, 0), (1.94, 1.6)):
            u = level(r + d * (i % 2 * 2 - 1))
            p, n = BODY.at(u, v), BODY.normal(u, v)
            pts += [tuple(p + n * h + Vector((0, 0, e))) for h, w in ((1.4, 1.1), (-2.4, 1.5)) for e in (-w, w)]
        H(a, "b_stitch", pts, s)


def b_patch(a, s, cols, marks):
    """Заплатка на жилете, край неровный: cols — (место v поперёк бока, верхняя строка, нижняя); marks — стежки через край:
    (место v, строка, поворот в градусах)."""
    def at(r, v, h):
        p, n = BODY.at(level(r), v), BODY.normal(level(r), v)
        p = p + n * h
        return Vector((p.x * s, p.y, p.z)), Vector((n.x * s, n.y, n.z))
    n = len(cols)
    pts = [tuple(at(r, v, h)[0]) for h in (2.3, -2.5) for v, *rows in cols for r in rows]
    quads = [[i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2] for i in range(n - 1)]
    rim = [i * 2 for i in range(n)] + [i * 2 + 1 for i in reversed(range(n))]
    solid(a, "b_patch", pts, quads + [[i + 2 * n for i in reversed(f)] for f in quads] + [[p, q, q + 2 * n, p + 2 * n] for p, q in zip(rim, rim[1:] + rim[:1])])
    for v, r, turn in marks:
        p, o = at(r, v, 0)
        _, y, x = basis(o)
        x = Matrix.Rotation(math.radians(turn), 3, o) @ x
        y = o.cross(x)
        H(a, "thread", [tuple(p + x * k * w + y * j + o * h) for k in (-1, 1) for w, j, h in ((3.9, -1.3, -0.5), (3.9, 1.3, -0.5), (3.2, -0.9, 3.8), (3.2, 0.9, 3.8))])


def torso(a):
    """Широкий жилет до пояса: перёд бордовый, бока и спина — тёмная кожа, между ними шов; срез — под перекрестьем ремней."""
    a.group = "Torso"
    n, half = len(BODY.rings), range(1, len(BODY.profile) - 1)
    ring = [(k, v) for k, row in ((1, half), (-1, reversed(half))) for v in row]
    m = len(ring)
    pts = [tuple(q) for u in range(n) for k, v in ring for q in ((BODY.at(u, v).x * k, BODY.at(u, v).y, BODY.at(u, v).z),)]
    k = solid(a, "b_vest", pts, [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(n - 1) for j in range(m)] +
              [list(range(m)), [n * m - 1 - j for j in range(m)]])
    a.parts[k][0].verts.index_update()
    rows = [(f, {v.index // m for v in f.verts}, {ring[v.index % m][1] for v in f.verts}) for f in a.parts[k][0].faces]
    b_tint(a, k, "b_belly", [f for f, u, _ in rows if min(u) >= n - 2])
    b_tint(a, k, "b_leather", [f for f, u, v in rows if 2 <= min(u) < n - 2 and min(v) >= 2])
    M(a, "iron", [(38, 1456, 645), (38, 1458, 728), (42, 1520, 650), (42, 1520, 730)])  # шея
    for _, s in SIDES:
        b_seam(a, s)
    b_patch(a, 1, ((1.06, 768, 805), (1.32, 763, 812), (1.7, 767, 815), (1.97, 761, 807)), ((1.12, 767, 85), (1.27, 764, 95), (1.86, 763, 95), (1.98, 776, 5), (1.98, 795, -8), (1.84, 812, 88), (1.2, 809, 80)))
    b_patch(a, 1, ((1.5, 701, 733), (1.98, 694, 739), (2.4, 703, 731)), ((1.8, 697, 95), (2.2, 698, 85), (2.41, 716, 0), (2.2, 735, 95), (1.82, 737, 85)))
    b_patch(a, -1, ((1.74, 777, 811), (2, 772, 815), (2.5, 779, 808)), ((1.73, 786, 0), (1.73, 802, 8), (1.88, 774, 95), (2.25, 775, 85), (2.5, 793, 0)))


def b_buckle(a, x, row, s):
    """Пряжка плечевого ремня: тонкая рамка, язычок посередине через всю рамку."""
    q = on_body(x, row)
    p, n = BODY.at(*q), BODY.normal(*q)
    p, n = Vector((p.x * s, p.y, p.z)), Vector((n.x * s, n.y, n.z))
    frame4(a, "b_buckle", p + n, n, 28, 35, 4.0, 6.0, 0, 5.0)
    _, y, x_ = basis(n)
    H(a, "b_lameR", [tuple(p + y * d + x_ * e + n * h) for d, w in ((-17, 2.1), (16, 1.7)) for e, h in ((-w, 5.4), (w, 5.4), (0, 8.8))])


def straps(a):
    """Ремни крест-накрест с ромбом посередине, плечевые ремни с пряжками, круглый медальон на левом боку."""
    a.group = "Torso"
    # перекрестье: из-под шарфа через ромб вниз к бокам, концы за руками; изломы — на рёбрах туловища
    belt(a, "b_strap", [(62, 754), (9, 803), (-60, 821), (-107, 834), (836, 3, -1), (832, 4, -1)], 20, 6.2)
    belt(a, "b_strap", [(-42, 762), (9, 803), (60, 821), (107, 834), (836, 3, 1), (832, 4, 1)], 20, 5.3)
    c = BODY.at(*on_body(9, 802))
    n = Vector((0, -1, -0.02))
    frame4(a, "b_buckle", c + n * 3, n, 36, 36, 4.8, 7.4, 45, 9.0)
    H(a, "b_leather", [tuple(c + n * h + Vector((x, 0, z))) for x, z, h in ((-22, 0, 8), (0, -22, 8), (22, 0, 8), (0, 22, 8), (0, 0, -4))])
    # плечевые: с загривка вниз под перекрестье
    for s, row, top, x in ((1, 735, 106, 102), (-1, 744, 92, 97)):  # правый у шеи уходит под шарф
        belt(a, "b_strap", [(top - 12, 579), (top, 603), (x, 748), (x - 5, 816), (x - 6, 833)], 20.4, 3.6, s)
        b_buckle(a, x + 0.4, row, s)
    # медальон на шнуре
    q = on_body(60, 787)
    p, n = BODY.at(*q), Vector((0.12, -1, 0)).normalized()
    lathe(a, "b_gold", p + n * 3, n, [(12.2, -8), (13, 3), (10.6, 5.4), (8.6, 3.0)], n=10)
    lathe(a, "b_goldD", p + n * 3, n, [(9.4, 2.2), (0, 4.6)], n=10)
    for d in (-1, 1):
        o = BODY.at(*on_body(60 + 8 * d, 750))
        H(a, "b_goldD", [(x + e, c - 4 + f, r) for x, c, r in (tuple(p + Vector((2.2 * d, -1, -11))), tuple(o)) for e, f in ((-1.6, 0), (1.6, 0), (0, -2.6))])


def grow(x, c, r, s=1):
    """Плечи больше листа на 8–10 %: он должен быть мощным. Левое на листе у́же — его тянем сильнее."""
    return 125 + (x - 122) * (1.25 if s > 0 else 1.16), 1584 + (c - 1584) * 1.08, 712 + (r - 716) * 1.14


def side(rows, s):
    return [tuple((x * s, c, r) for x, c, r in (grow(*p, s) for p in row)) for row in rows]
PAD = {1: (((124, 1497, 700), (130, 1502, 664), (137, 1520, 633), (139, 1550, 611), (138, 1592, 603), (138, 1638, 620), (132, 1664, 680)),
           ((146, 1495, 709), (156, 1495, 674), (168, 1510, 641), (174, 1546, 620), (176, 1592, 611), (171, 1643, 632), (154, 1672, 690)),
           ((167, 1508, 719), (184, 1514, 694), (198, 1530, 666), (206, 1558, 647), (208, 1599, 638), (200, 1645, 650), (172, 1674, 696))),
       -1: (((122, 1497, 700), (128, 1502, 664), (137, 1520, 633), (143, 1550, 611), (146, 1592, 602), (142, 1638, 620), (132, 1664, 680)),
            ((152, 1492, 712), (159, 1492, 676), (168, 1506, 641), (175, 1545, 616), (177, 1592, 605), (172, 1643, 626), (156, 1674, 690)),
            ((182, 1497, 714), (194, 1497, 680), (206, 1512, 649), (213, 1548, 628), (215, 1593, 619), (208, 1645, 640), (184, 1678, 694)),
            ((201, 1506, 721), (228, 1512, 699), (244, 1528, 678), (250, 1556, 661), (249, 1596, 652), (240, 1645, 663), (206, 1680, 698)))}
LAMES = {1: (((180, 1514, 692), ((188, 1534, 712), (206, 1545, 695), (218, 1567, 681), (223, 1602, 672), (221, 1640, 676), (200, 1670, 700))),
             ((170, 1524, 712), ((188, 1541, 737), (207, 1553, 723), (222, 1576, 711), (228, 1607, 703), (226, 1646, 705), (205, 1674, 727))),
             ((176, 1536, 736), ((195, 1551, 768), (213, 1564, 758), (227, 1589, 748), (231, 1620, 740), (229, 1654, 741), (208, 1679, 756)))),
         -1: (((162, 1508, 708), ((172, 1510, 727), (201, 1511, 753), (233, 1524, 735), (249, 1546, 719), (255, 1590, 706), (250, 1640, 709), (220, 1677, 732))),
              ((200, 1516, 736), ((207, 1524, 750), (227, 1528, 769), (246, 1550, 760), (253, 1592, 750), (248, 1640, 754))))}


# забоины канта: отрезок пути → (место, глубина); первые шесть отрезков — дуга у шеи, дальше — дуга над рукой и низ
NICKS = {1: {1: ((0.62, 0), (0.8, 8)), 11: ((0.62, 0), (0.82, 7)), 14: ((0.5, 0), (0.72, 6))},
         -1: {1: ((0.6, 0), (0.79, 8)), 12: ((0.36, 0), (0.54, 8)), 15: ((0.35, 0), (0.55, 6))}}
SPIKES = {1: (((1.2, 3.3), (0.6, -0.12, -0.8), 48, 16), ((0.62, 4.4), (0.35, 0.05, -0.93), 37, 15.5), ((1.2, 1.63), (0.58, -0.5, -0.66), 36, 15.5)),
          -1: (((2.0, 2.58), (0.62, -0.1, -0.76), 51, 17), ((1.38, 4.0), (0.12, 0.05, -1), 38, 16), ((1.9, 1.12), (0.7, -0.42, -0.52), 40, 16))}


def lame(a, top, low, s, thick=8.5, rim=0.89):
    """Пластина внахлёст, клином: top — верхний край под соседней, low — нижний с узким кантом и тёмной толщей снизу."""
    m = len(low)
    sh = Shell([tuple(top), tuple(low)], lambda u, v: Vector((150 * s, 1604, 730)))
    o = [sh.normal(0.5, v) for v in range(m)]
    rows = [[sh.at(u, v) + o[v] * h for v in range(m)] for u, h in ((0, 0), (rim, 0.4), (1, 2.6), (0.97, -thick))]
    n = len(rows)
    faces = [[i * m + j, i * m + j + 1, (i + 1) % n * m + j + 1, (i + 1) % n * m + j] for i in range(n) for j in range(m - 1)]
    faces += [[i * m for i in range(n)], [i * m + m - 1 for i in reversed(range(n))]]
    k = solid(a, "b_lame", [tuple(q) for r in rows for q in r], faces)
    bm = a.parts[k][0]
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    rows = [(f, {q.index // m for q in f.verts}) for f in a.parts[k][0].faces]
    for key, pair in (("b_lameR", {1, 2}), ("b_steelD", {2, 3}), ("b_in", {0, 3})):
        b_tint(a, k, key, [f for f, u in rows if u == pair])
    return sh


def b_dome(a, pad):
    """Купол плиты: снаружи грани по сетке, снизу — одна тёмная дуга от канта до канта."""
    nu, m = pad.nu, pad.nv + 1
    e = nu * m
    faces = [[i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j] for i in range(nu) for j in range(m - 1)]
    faces += [[j, e + j, e + j + 1, j + 1] for j in range(m - 1)] + [[i * m + j for i in range(nu + 1)] for j in (0, m - 1)]
    i = solid(a, "b_steel", [tuple(pad.at(u, v)) for u in range(nu + 1) for v in range(m)], faces)
    bm = a.parts[i][0]
    bm.verts.index_update()
    rows = [(f, {q.index // m for q in f.verts}, {q.index % m for q in f.verts}) for f in bm.faces]
    low = [f for f, u, v in rows if u == {0, nu} or len(v) == 1]
    b_tint(a, i, "b_in", low)
    b_tint(a, i, "b_steelB", [f for f, _, v in rows if f not in low and max(v) < 2])  # низ спереди — в рыжей ржавчине


def pauldron(a, s):
    """Плечо: s = 1 — левое (три пластины по руке), −1 — правое, больше: купол, три шипа, кант зубцом, две пластины."""
    a.group = "PadL" if s > 0 else "PadR"
    pad = Shell(side(PAD[s], s), lambda u, v: Vector((150 * s, 1586, 712)))
    nu, nv = pad.nu, pad.nv
    b_dome(a, pad)
    # кант: дуга у шеи — высокая, низ спереди, дуга над рукой
    path = [(pad.at(0, v), pad.normal(0.05, v), 13.5, h) for v, h in zip(range(nv + 1), (7.5, 10, 12, 13, 13, 12, 8))]
    path += [(pad.at(nu, v), pad.normal(nu - 0.05, v), 12.0, 6.5) for v in range(nv, -1, -1)]
    if s > 0:
        path.append((pad.at(1, 0) + Vector((0, 0, 1.5)), pad.normal(1, 0.05), 12.0, 6.5))
    else:  # зубец
        path += [(Vector(side([[p]], s)[0][0]), pad.normal(1.4, 0.05), 12.0, 6.5) for p in ((174, 1496, 711), (161, 1494, 722))]
    edging(a, "b_rim", *zip(*path), nicks=NICKS[s])
    # пластины черепицей
    under, u0 = pad, nu - 0.35
    for i, (first, low) in enumerate(LAMES[s]):
        m = len(low)
        lo, hi = (0.95, under.nv - 0.5) if i == 0 else (0, under.nv - 0.1)
        vs = [lerp(lo, hi, j / (m - 1)) for j in range(m)]
        top = [tuple(under.at(u0, v) - under.normal(u0, v) * 9) for v in vs]
        top[0] = side([[first]], s)[0][0]
        plate = lame(a, top, side([low], s)[0], s)
        for v in (0.45, 4.4)[:1 + (i > 0)] if s > 0 else (1.5,):
            rivet(a, flat(plate, 0.5, v), plate.normal(0.5, v), 6.0, 1, "b_copper", sides=5)
        under, u0 = plate, 0.5
    # большая заклёпка с выбранной серединой и заклёпки канта
    o = pad.at(0.95, 0.6)
    lathe(a, "b_stud", o, (0.2 * s, -1, -0.12), [(12, -6), (11.6, 6.4), (8.2, 8.4), (0, 6.2)], n=7)
    for u, v, d in ((0.15, 2.45, 8.5), (nu - 0.14, 1.45, 4)):
        n = pad.normal(u, v)
        rivet(a, pad.at(u, v) + n * d, n, 4.8, 1, "b_rivet", h=0.45, sides=5)
    # шипы: (место на плите), (наружу, назад, вниз), длина, радиус
    for uv, (x, c, r), length, w in SPIKES[s]:
        p = flat(pad, *uv)
        b_cone(a, p, pad.normal(*uv), p + Vector((x * s, c, r)).normalized() * length, w)


def chest(a):
    """Верх тела от шеи до пояса: жилет, ремни, наплечники. Живот и ноги — brute2_legs, руки — brute2_arms, рюкзак — brute2_pack."""
    torso(a)
    straps(a)
    for _, s in SIDES:
        pauldron(a, s)


PARTS = (chest, cowl, stitches, mask, jaw, scarf)  # порядок важен: шарф ложится на готовую грудь
