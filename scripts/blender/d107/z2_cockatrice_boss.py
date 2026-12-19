"""D107 · Кактусовый кокатрикс (зона 2) методом боссов: гребень и серёжки из кактусов, крылья, хвост с кактусом и цветком.

Что делает: собирает модель по листу владельца (assets/concepts/refs_d107/z2_cockatrice_voxel.png, не в git) в пикселях
листа: вид спереди (середина 282.5) даёт отступы, вид сбоку — столбцы, строки общие; земля — строка 852. Шея, туловище и
хвост — одна цепочка сечений STATIONS (точка хребта, точка груди, полуширина, отступ вбок), пластины садятся на неё.
Цвета — по листу, но сочнее (CREATURE_QUALITY, п. 10). Лица: обычное — бровь лежит ровно на веке; D107_MOOD=stern —
бровь режет глаз, как на листе.
Зависит от: d107_boss_kit.py, art_style.py, Blender.
Запуск: blender --background --factory-startup --python scripts/blender/d107/z2_cockatrice_boss.py -- <папка кадров>
"""

import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import art_style as S  # noqa: E402
import d107_boss_kit as KIT  # noqa: E402
from d107_boss_kit import SIDES, STERN, H, M, V, box2, cull, decal, loose_parts, tube  # noqa: E402,F401

KIT.setup(0.0115, 775, 852)


def colors(a):
    # по листу, но сочнее (владелец 2026-12-19): оттенок листа, насыщенность выше
    for key, code, rings in (
            ("skin", "417A26", 1), ("skinL", "77AC2E", 0), ("skinD", "23522A", 0), ("plate", "5C9A2B", 1), ("plateL", "8FC23A", 0),
            ("plateD", "346B31", 0), ("rust", "B98A2C", 0), ("ochre", "C3A62F", 0),
            ("scale", "4C8F2B", 0), ("scaleD", "3A7427", 0), ("cact", "2F8A34", 0), ("cactL", "69B93A", 0), ("cactD", "1A5029", 0), ("spine", "F6E6B2", 0),
            ("face", "D6452E", 0), ("faceL", "EE6C48", 0), ("faceD", "8C241F", 0), ("brow", "74301D", 0), ("browL", "A5502E", 0),
            ("beak", "F6A91E", 0), ("beakL", "FFD75C", 0), ("beakD", "C87216", 0), ("cheek", "F2C478", 0), ("cheekD", "CB8E4A", 0),
            ("cream", "DFA945", 0), ("creamL", "EBB750", 0), ("creamD", "C49040", 0), ("belly", "B47B38", 0), ("bellyD", "8E5229", 0),
            ("seam", "5E2B18", 0), ("strip", "B8442C", 0), ("leg", "BA5C26", 0), ("legL", "E68F42", 0), ("legD", "8A401D", 0),
            ("mem", "C9592F", 0), ("memD", "97352D", 0), ("memL", "EE9F42", 0), ("dark", "2A1610", 0),
            ("pink", "F2468C", 0), ("pinkL", "FF8AB8", 0), ("pinkD", "B92762", 0), ("gold", "FFD43C", 0),
            ("socket", "561712", 0), ("eyeD", "EE7C12", 0), ("eye", "FFC61E", 0), ("eyeL", "FFF07C", 0)):
        a.paint(key, code, rings=bool(rings))


# ── хребет: шея → туловище → хвост ────────────────────────────────────────────────────────────────────────────
# (хребет: столбец, строка), (грудь/низ: столбец, строка), полуширина, отступ вбок
STATIONS = (
    ((672, 430), (628, 486), 37, 0), ((695, 470), (622, 500), 39, 0), ((698, 508), (619, 522), 41, 0), ((695, 544), (611, 546), 45, 0),
    ((704, 568), (598, 572), 51, 0), ((735, 586), (593, 608), 56, 0), ((764, 603), (597, 648), 58, 0), ((788, 621), (616, 680), 58, 0),
    ((808, 644), (656, 708), 55, 0), ((829, 671), (712, 721), 51, 0), ((848, 698), (790, 724), 44, 0),
    ((870, 728), (829, 756), 38, 1), ((889, 757), (856, 787), 34, 5), ((910, 780), (886, 812), 31, 15), ((934, 797), (915, 831), 28, 33),
    ((957, 806), (945, 841), 25, 57), ((977, 810), (972, 844), 22, 86))
PROFILE = ((0.42, 0.0), (0.86, 0.16), (1.0, 0.5), (0.9, 0.8), (0.70, 0.92), (0.34, 1.0))  # доля полуширины, доля высоты


def frame(i):
    """Сечение i: точка хребта, вектор к низу, вектор вбок (в пикселях листа)."""
    (dy, dz), (vy, vz), w, x = STATIONS[i]
    p, q = STATIONS[max(i - 1, 0)], STATIONS[min(i + 1, len(STATIONS) - 1)]
    tx, ty = q[3] - p[3], max(10.0, (q[0][0] + q[1][0] - p[0][0] - p[1][0]) / 2)
    k = math.hypot(tx, ty)
    return Vector((x, dy, dz)), Vector((0, vy - dy, vz - dz)), Vector((ty / k, -tx / k, 0)) * w


def at(i, u, t, out=0.0):
    """Точка сечения: u — доля полуширины (знак — сторона), t — доля пути от хребта к низу, out — наружу от оси, px."""
    i0 = min(int(i), len(STATIONS) - 2)
    f = i - i0
    pts = []
    for j in (i0, i0 + 1):
        d, n, s = frame(j)
        p = d + n * t + s * u
        c = d + n * 0.5
        o = p - c
        if abs(u) < 0.5:
            o = n * (t - 0.5)
        pts.append(p + o.normalized() * out)
    return tuple(pts[0].lerp(pts[1], f))


def shingle(a, key, i0, i1, ring, h0, h1, sink=4.0, s=1):
    """Пластина на цепочке между сечениями i0…i1: ring — углы (u, t) поперёк; передний край ниже (h0), задний выше (h1)."""
    H(a, key, [at(i, s * u, t, h) for i, up in ((i0, h0), (i1, h1)) for u, t in ring for h in (-sink, up)])


def chain_group(i):
    return "Head" if i < 1 else "Neck" if i < 4 else "Body" if i < 10 else "Tail1" if i < 12 else "Tail2" if i < 14 else "Tail3"


def spike(a, p, d, r, n, key="spine"):
    """Колючка: трёхгранная игла длиной n из точки p (пиксели листа) по направлению d."""
    p, d = Vector(p), Vector(d).normalized()
    u = d.cross(Vector((0.31, 0.2, 0.93))).normalized()
    v = u.cross(d)
    KIT.hull(a, key, [V(*(p - d * 2 + (u * i + v * j) * r)) for i, j in ((1, -0.6), (-1, -0.6), (0, 1.1))] + [V(*(p + d * n))])


def chain(a):
    n = len(STATIONS) - 1
    for i in range(n):
        a.group = chain_group(i)
        # сердцевина
        ring = [(s * u, t) for u, t in PROFILE for s in (1, -1)]
        over = 0.0 if chain_group(i) == chain_group(min(i + 1, n)) else 0.12
        H(a, "skinD" if i > 9 else "skin", [at(j, u * 0.97, t) for j in (max(i - 0.04, 0), min(i + 1 + over, n)) for u, t in ring])
        # спина: средняя пластина, по бокам от неё — вторая, на боку шеи и хвоста — третья; каждая приподнята к заднему краю
        g = 0.06
        cen = ("plateL", "plate")[i % 2] if 3 < i < 9 else "plateL" if i % 3 else "plate"
        w = 0.40 + 0.012 * (i % 3)
        shingle(a, cen, i + g, i + 1 + g * 0.4, [(-w, 0.0), (w, 0.0)], 2.5 + 0.07 * (i % 3), 6.0 + 0.09 * (i % 4), 5)
        for s in (1, -1):
            e = 0.11 * (i % 3) + (0.05 if s > 0 else 0)
            key = ("plate", "skinL", "plate", "plateL")[(i + (s < 0)) % 4]
            if i > 0:
                shingle(a, key, i + g * 1.4, i + 1, [(0.47, 0.015), (0.88, 0.16)], 1.3 + e, 4.0 + e, 4, s)
            if i > 8:
                shingle(a, ("plateD", "plate", "skinL")[(i + (s > 0)) % 3], i + g, i + 1, [(0.92, 0.22), (1.0, 0.46), (0.95, 0.66)], 1.0 + e, 3.4 + e, 4, s)
        # низ хвоста и брюха — рыжие щитки
        if i > 6:
            shingle(a, ("belly", "creamD")[i % 2], i + g, i + 1 + g * 0.3, [(-0.70, 0.90), (-0.36, 1.0), (0.36, 1.0), (0.70, 0.90)], 2.4, 4.6, 5.5)
        # колючки хребта
        if i not in (4, 5, 6):
            p, q = Vector(at(i + 0.72, 0, 0, 4)), Vector(at(i + 0.72, 0, 0, 14))
            back = Vector(at(min(i + 1, n), 0, 0)) - Vector(at(i, 0, 0))
            r = 6.4 if i < 4 else 5.8 if i < 12 else 4.2
            spike(a, p, (q - p).normalized() + back.normalized() * 0.8, r, 19 if i < 12 else 12)


# ── грудь: чешуя клиньями ─────────────────────────────────────────────────────────────────────────────────────
VENT = [Vector((vy, vz)) for _, (vy, vz), _, _ in STATIONS[1:10]]


def vent(s, x, out):
    """Точка груди: s — путь вдоль линии груди от строки 522 (px), x — отступ; грудь скруглена к бокам."""
    s += 22
    for p, q in zip(VENT, VENT[1:]):
        k = (q - p).length
        if s <= k or q is VENT[-1]:
            break
        s -= k
    d = (q - p).normalized()
    nrm = Vector((-d.y, d.x))  # наружу: вперёд и вниз
    ax = abs(x)
    o = out - max(0.0, ax - 18) * 0.34 - max(0.0, ax - 36) * 0.35
    c = p + d * s + nrm * o
    return (x, c.x, c.y)


def scale(a, key, x0, x1, s0, s1, tip, h0, h1, s=1, seam=1.5):
    """Чешуя-«галочка»: верх под соседней, низ выступает клином; под ней — тёмный шов чуть шире и длиннее."""
    def wedge(k, g, up):
        m = (x0 + x1) / 2
        top = [vent(s0, x, h) for x in (x0 + 1 - g, x1 - 1 + g) for h in (-4, up[0])]
        end = [vent(s1 - tip + g * 1.5, x, h) for x in (x0 - min(g, 1.6), x1 + min(g, 1.6)) for h in (-3, up[1])]
        H(a, k, top + end + [vent(s1 + g * 2.1, m, h) for h in (up[1], -4)], s)

    wedge("seam", seam, (h0 - 0.6, h1 - 2.6))
    wedge(key, 0, (h0, h1))


def breast(a):
    a.group = "Body"
    # горло: рыжие поперечные щитки между серёжками
    for n, (s0, s1) in enumerate(((-24, -4), (-7, 15), (12, 36))):
        H(a, ("bellyD", "belly", "creamD")[n], [vent(t, x, h) for t, o in ((s0, 2.0), (s1, 4.5 + 0.2 * n)) for x, h in ((-19.3 - n, -5), (-15 - n, o), (15 + n, o), (19.3 + n, -5))])
    # от горла вниз: ряды середины и двух боков, вразбежку, темнее книзу
    rows = ((20, 66), (43, 98), (75, 130), (107, 161), (138, 190), (167, 218), (195, 272))
    tone = ("cream", "creamL", "creamL", "cream", "cream", "creamD", "belly")
    for n, (s0, s1) in enumerate(rows):
        w = (17, 19.4, 21.3, 20.75, 19.9, 18.5, 16.4)[n]
        e = 0.13 * (n % 3)
        scale(a, tone[n], -w, w, s0, s1, 15, 0.4, 8.2 + e, 1, 1.7 + 0.62 * n)
        if n < 6:
            for _, s in SIDES:
                w2 = (31, 38.4, 42, 43.3, 41, 37)[n]
                scale(a, ("cream", "creamL", "cream", "cream", "creamD", "belly")[n], w + 1.4 - 0.3 * (n % 2), w2, max(s0 - 11, 10), s1 - 13, 13, 0.2, 6.8 + e + (0.06 if s > 0 else 0), s, 1.6 + 0.62 * n)
    # красно-коричневая рама по краю груди: пять звеньев с тёмными швами
    for _, s in SIDES:
        for n, (s0, s1) in enumerate(((44, 87), (87, 125), (125, 162), (162, 199), (199, 240))):
            w = (36, 42.5, 45.6, 46.4, 43)[n]
            H(a, "seam", [vent(t, x, h) for t in (s0 - 2, s1 + 2) for x, h in ((w - 7, -6), (w - 4.4, 3.4 + 0.1 * n), (w + 4.4, 4.9 + 0.1 * n), (w + 8, -8))], s)
            H(a, "strip", [vent(t, x, h) for t in (s0 + 1.3, s1 - 1.3) for x, h in ((w - 5.5, -6), (w - 3, 5.0 + 0.1 * n), (w + 5, 6.5 + 0.1 * n), (w + 9, -8))], s)


def scales(a, rows, d, s, on=None):
    """Ровная чешуя внахлёст рядами: плоский верх, округлый низ; rows — (цвет, столбец, строка, размер)."""
    for n, (key, y, z, k) in enumerate(rows):
        pts = [(y + u * k, z + v * k) for u, v in ((-10, -9), (10, -9), (10.8, 2), (6.5, 9), (0, 11.5), (-6.5, 9), (-10.8, 2))]
        decal(a, key, "side", pts, d + (0.28 * n) % 1.9 + (0.06 if s > 0 else 0), s, 0.9, 4.5 + 0.27 * n, on=on)


def neck_plates(a):
    """Крупные пластины шеи и плеча — контуры вида сбоку."""
    for _, s in SIDES:
        e = 0.06 if s > 0 else 0
        a.group = "Neck"
        for n, (key, pts, d) in enumerate((
                ("plateD", ((634, 500), (656, 502), (651, 528), (635, 526)), 2.6), ("plate", ((650, 468), (666, 460), (677, 482), (682, 507), (662, 511), (655, 490)), 6.4),
                ("plateL", ((635, 529), (649, 531), (641, 563), (622, 566)), 3.2), ("plate", ((655, 509), (679, 513), (672, 548), (677, 577), (651, 582), (642, 560), (648, 525)), 5.4))):
            decal(a, key, "side", pts, d + 0.17 * n + e, s, 0.95, 7)
        a.group = "Body"
        for n, (key, pts, d) in enumerate((
                ("plateL", ((620, 568), (641, 566), (650, 584), (644, 601), (621, 601)), 3.6), ("skinL", ((622, 604), (638, 604), (645, 626), (629, 637)), 3.0),
                ("plate", ((630, 639), (646, 632), (662, 655), (649, 667)), 3.4), ("plateD", ((651, 669), (664, 659), (684, 680), (672, 690)), 3.0),
                )):
            decal(a, key, "side", pts, d + 0.13 * n + e, s, 0.94, 7)
        scales(a, (("scaleD", 686, 661, 0.95), ("scale", 674, 641, 1.0), ("scaleD", 697, 640, 1.0), ("scale", 663, 620, 1.05), ("scaleD", 686, 619, 1.05), ("scale", 708, 621, 1.0),
                   ("scaleD", 651, 600, 1.12), ("scale", 675, 598, 1.1)), 3.0, s)
        a.group = "Neck"
        for y, z, d in ((668, 494, 11), (662, 538, 11), (655, 556, 12)):
            spike(a, (s * (44 + (z - 494) * 0.12), y, z), (s, 0.15, 0.35), 4.2, d)


# ── голова ────────────────────────────────────────────────────────────────────────────────────────────────────
E0, E1 = Vector((17, 584)), Vector((41.5, 606))  # плоскость глаза: от клюва к виску (отступ, столбец)


def eye_pt(x, z, d):
    """Точка на плоскости глаза: отступ и строка вида спереди, d — наружу."""
    t = (E1 - E0).normalized()
    c = E0 + t * ((x - E0.x) / t.x) + Vector((t.y, -t.x)) * d
    return (c.x, c.y, z)


def head(a):
    a.group = "Head"
    M(a, "face", [(17, 584, 442), (40, 610, 438), (41, 650, 432), (17, 584, 482), (40, 610, 496), (38, 645, 499), (20, 594, 497), (30, 640, 420), (24, 596, 424)])
    M(a, "face", [(14, 577, 444), (16, 575, 456), (20, 592, 434), (22, 592, 482)])
    M(a, "skinD", [(38, 640, 428), (39, 640, 490), (39, 668, 440), (37, 678, 478), (24, 640, 418), (24, 672, 428)])
    # клюв: основание, крюк, светлая спинка, губа углом рта, нижняя челюсть
    M(a, "beak", [(8, 571, 443), (6, 543, 457), (9, 545, 478), (15, 558, 475.5), (20, 586, 455), (25, 588, 470), (12, 590, 446), (16, 575, 474)])
    M(a, "beak", [(6, 544, 456.5), (4, 535, 470), (3, 532, 484), (0.7, 537, 496), (6, 546, 480), (8, 553, 474)])
    tube(a, "beakL", [(0, 572, 443.5), (0, 543, 457), (0, 533.5, 471), (0, 531.5, 484), (0, 536, 494)], [8, 8, 6, 4.5, 1.5], [5, 5, 4.4, 4, 2], up=(0, 1, 0))
    M(a, "dark", [(9, 549, 479), (12, 560, 481.5), (28, 594, 480.5), (14, 560, 473), (28, 594, 472)])
    M(a, "beakD", [(4, 549, 483), (9, 558, 490), (13, 579, 491), (22, 592, 483), (9, 553, 480.5), (24, 594, 479.5), (14, 574, 478.5)])
    for _, s in SIDES:
        H(a, "beak", [(14, 566, 462), (22, 584, 460), (30, 598, 468), (32, 600, 474), (28, 594, 478), (16, 570, 476), (13, 560, 475), (20, 600, 464), (20, 602, 478)], s)
        decal(a, "dark", "side", ((559, 457.5), (568, 452), (569.5, 455.5), (561, 461)), 0.8, s, on=("beak",))

        def plate(key, pts, d0, d1):
            H(a, key, [eye_pt(x, z, d) for x, z in pts for d in (d0, d1)], s)

        plate("faceD", [(16.5, 446), (17.5, 459), (24, 466), (35, 466), (41, 458), (41, 440), (22, 438)], -6, 1.6)
        plate("socket", [(17.8, 444), (19, 456), (24, 462.5), (33, 462.5), (38.6, 456), (38.6, 440), (22, 438)], -6, 2.4)
        if STERN:  # бровь листа: брус от виска вниз к клюву, режет глаз
            eye = [(19.5, 452), (23, 458.5), (30, 460), (36.5, 454.5), (36.5, 441), (30, 438), (21, 446)]
            brow = [(14, 575, 446), (40, 600, 428.5), (44, 634, 426)]
        else:  # спокойный взгляд: бровь лежит ровно на веке, глаз открыт на две трети
            eye = [(19.5, 446), (20.5, 455), (25, 460.5), (31.5, 460.5), (36.5, 455), (36.5, 445), (28, 443)]
            brow = [(17, 579, 441), (40, 600, 440), (43, 628, 437)]
        tube(a, "brow", brow, [15, 16, 13], [14, 17, 17] if STERN else [10, 12, 12], s)
        tube(a, "browL", [(x, y + (3, 1, 2)[n], z - (8.6 if STERN else 6.2)) for n, (x, y, z) in enumerate(brow)], [11, 12, 10], [6, 6, 6], s)
        ec = Vector((sum(p[0] for p in eye), sum(p[1] for p in eye))) / len(eye)
        for key, k, d, dz in (("eyeD", 1.0, 3.2, 0), ("eye", 0.82, 4.0, 0.2), ("eyeL", 0.45, 4.7, 0.8)):
            plate(key, [tuple(ec + Vector((0, dz)) + (Vector(p) - ec) * k) for p in eye], 1.0, d)
        # красный гребешок-ступень и рыжий уступ за бровью
        H(a, "faceL", [(13, 606, 405), (25, 608, 405.5), (13, 649, 405), (25, 649, 405.5), (13, 590, 425), (29, 592, 427), (29, 649, 424), (13, 649, 424)], s)
        H(a, "strip", [(24, 620, 412.5), (34, 620, 413), (24, 646, 412.5), (34, 646, 413), (24, 620, 426), (36, 620, 426), (36, 646, 426), (24, 646, 426)], s)
        decal(a, "faceL", "side", ((600, 468), (613, 462), (613, 494), (606, 495)), 1.6, s, on=("face",))
        # скула листа: песочный восьмиугольник ступенью
        cheek = ((612, 467), (625, 458), (641, 457.5), (648, 465), (646, 486), (625, 487), (612, 482))
        c = (630, 472)
        H(a, "cheek", [(38, y, z) for y, z in cheek] + [(49, c[0] + (y - c[0]) * 0.92, c[1] + (z - c[1]) * 0.9) for y, z in cheek], s)
        H(a, "cheekD", [(x, y, z) for y, z in ((616, 485), (641, 486), (633, 498), (613, 498)) for x in (36, 46.3)], s)
        for n, (key, pts) in enumerate((("plateL", ((630, 424), (650, 424), (673, 438), (665, 454), (660, 448), (636, 446))),
                                        ("plate", ((639, 444), (662, 447), (660, 466), (649, 467), (639, 458))))):
            H(a, key, [(x, y, z) for y, z in pts for x in ((33, 34.5)[n], (41.5, 44.2)[n])], s)


# ── кактусы и цветы ───────────────────────────────────────────────────────────────────────────────────────────
PAD = ((0.0, 0.66), (0.30, 1.0), (0.60, 1.08), (0.86, 0.86), (1.0, 0.46))
OVAL = ((0.0, 0.40), (0.20, 0.84), (0.52, 1.08), (0.82, 0.92), (1.0, 0.50))
DROP = ((0.0, 0.42), (0.30, 0.62), (0.62, 1.04), (0.87, 0.98), (1.0, 0.60))


def pad(a, base, top, r1, r2, spines=(), prof=PAD, side=None, key="cact", flat=False):
    """Лепёшка опунции: base → top, r1 — полуширина в своей плоскости, r2 — полутолщина; по широкой грани — светлое ребро."""
    o, ax = Vector(base), Vector(top) - Vector(base)
    n = Vector(side or (1, 0, 0))
    e = ax.normalized()
    n = (n - e * n.dot(e)).normalized()
    u = e.cross(n)

    def p(t, an, k=1.0):
        rr = next((r0 + (r - r0) * (t - t0) / (t1 - t0) for (t0, r0), (t1, r) in zip(prof, prof[1:]) if t <= t1), prof[-1][1])
        return o + ax * t + (u * math.cos(an) * r1 + n * math.sin(an) * r2) * rr * k

    KIT.hull(a, key, [V(*p(t, math.radians(45 * j + 22.5))) for t, _ in prof for j in range(8)])
    for s in (90, -90):  # среднее ребро светлее, вокруг него тёмная бороздка
        for key, w, g, t0, t1 in ((("cactL", 38, 0.07, 0.10, 0.93),) if flat else (("cactD", 27, 0.05, 0.05, 0.965), ("cactL", 18, 0.12, 0.07, 0.945))):
            rib = [(t0, 1 + g), (0.32, 1 + g), (0.60, 1 + g), (0.85, 1.01 + g), (t1, 0.96 + g)]
            KIT.hull(a, key, [V(*p(t, math.radians(s + i * w), k)) for t, k in rib for i in (-1, 1)] + [V(*p(t, math.radians(s), 0.6)) for t in (0.12, 0.9)])
    for t, an in spines:
        q = p(t, math.radians(an))
        d = (u * math.cos(math.radians(an)) * 0.8 + n * math.sin(math.radians(an))).normalized() + e * 0.35
        spike(a, q, d, 3.3, 10)
    return p, e


def bloom(a, c, axis, r, n=8):
    """Цветок листа: восемь лепестков чашей, пять внутренних и жёлтая звезда."""
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix()
    c = Vector(c)

    def petal(key, an, r0, r1, z1, w):
        d, u = Vector((math.cos(an), math.sin(an), 0)), Vector((-math.sin(an), math.cos(an), 0))
        z = Vector((0, 0, 1))
        pts = [d * r0 + u * i * w * 0.45 for i in (-1, 1)] + [d * (r0 + (r1 - r0) * 0.62) + u * i * w + z * z1 * 0.45 for i in (-1, 1)]
        pts += [d * r1 + u * i * w * 0.30 + z * z1 for i in (-1, 1)] + [d * (r0 + (r1 - r0) * 0.6 + w * 0.3) + z * (z1 * 0.45 - w * 0.45)]
        KIT.hull(a, key, [V(*(c + q @ x)) for x in pts])

    for i in range(n):
        petal(("pinkL", "pink")[i % 2], 2 * math.pi * i / n + 0.2, r * 0.1, r * (1.0 if i % 2 else 0.92), r * (0.40 if i % 2 else 0.72), r * 0.36)
    for i in range(4 if n > 5 else 0):
        petal("pinkL", math.pi * i / 2 + 0.6, r * 0.12, r * 0.56, r * 0.74, r * 0.26)
    for i in range(3):
        an = 2 * math.pi * i / 3 + 0.5
        d = Vector((math.cos(an), math.sin(an), 0))
        u = Vector((-d.y, d.x, 0))
        pts = [d * r * 0.16 + u * r * 0.20 * j for j in (-1, 1)] + [d * r * -0.14, d * r * 0.30 + Vector((0, 0, r * 1.06))]
        KIT.hull(a, "gold", [V(*(c + q @ x)) for x in pts])


def bud(a, c, axis, r):
    """Бутон: четыре лепестка, сомкнутых наверху."""
    q = Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix()
    c = Vector(c)
    for i in range(4):
        an = math.pi / 2 * i + 0.4
        d, u = Vector((math.cos(an), math.sin(an), 0)), Vector((-math.sin(an), math.cos(an), 0))
        z = Vector((0, 0, 1))
        pts = [d * r * 0.25 + u * j * r * 0.35 for j in (-1, 1)] + [d * r * 0.88 + u * j * r * 0.62 + z * r * 0.95 for j in (-1, 1)]
        pts += [d * r * 0.3 + u * j * r * 0.42 + z * r * 1.75 for j in (-1, 1)] + [z * r * 0.8 - d * r * 0.1]
        KIT.hull(a, ("pink", "pinkL")[i % 2], [V(*(c + q @ x)) for x in pts])


def garden(a):
    a.group = "Head"
    both = lambda rows: [(t, s * an) for t, an in rows for s in (1, -1)]  # noqa: E731
    pad(a, (0, 582, 442), (0, 561, 388), 23, 11.5, both(((0.55, 78),)) + [(0.40, 0)])
    pad(a, (0, 609, 432), (0, 599, 352), 24, 13, both(((0.48, 118), (0.80, 62))) + [(0.72, 0)])
    pad(a, (0, 648, 436), (0, 656, 331), 32.5, 16.5, both(((0.36, 60), (0.58, 122), (0.82, 66))) + [(0.86, 0), (0.80, 180)])
    pad(a, (0, 672, 446), (0, 719, 377), 28, 13.5, both(((0.40, 62), (0.66, 116))) + [(0.62, 0), (0.5, 180), (0.85, 180)])
    bud(a, (0, 558, 391), (0, -0.45, -1), 8.5)
    bud(a, (0, 597, 355), (0, -0.25, -1), 9)
    bloom(a, (0, 661, 333), (0, 0.12, -1), 32)
    bloom(a, (0, 716, 383), (0, 0.85, -0.75), 27, 7)
    for _, s in SIDES:  # серёжки
        pad(a, (s * 15, 589, 480), (s * 19, 587, 556), 23.5, 12.5, [(0.50, 60 * s), (0.72, 120 * s), (0.45, 180), (0.74, 180), (0.56, 10)], DROP, (s, -0.25, 0))
    a.group = "Tail3"
    pad(a, (84, 982, 826), (70, 978, 768), 18, 7, [(0.55, 0), (0.6, 180)], OVAL, (1, 0.15, 0), flat=True)
    pad(a, (88, 982, 832), (112, 1025, 757), 29, 9.5, [(0.42, 70), (0.74, 108), (0.5, 180), (0.6, 0)], OVAL, (0.9, -0.4, 0), flat=True)
    pad(a, (88, 980, 832), (140, 1046, 822), 22, 9.5, [(0.45, 62), (0.7, 112), (0.6, 0), (0.55, 180)], OVAL, (0.7, -0.62, -0.5), flat=True)
    pad(a, (84, 984, 828), (48, 1042, 803), 20, 9, [(0.5, -70), (0.72, -112), (0.55, 0)], OVAL, (0.8, 0.5, -0.45), flat=True)
    bloom(a, (111.5, 1024, 760), (0.28, 0.45, -1), 27, 6)
    bloom(a, (49, 1042, 804), (-0.5, 0.75, -0.65), 18, 5)
    bud(a, (139, 1045, 820.5), (0.7, 0.8, -0.15), 8.5)


# ── крылья ────────────────────────────────────────────────────────────────────────────────────────────────────
WRIST = (117, 766, 484)
F1 = (WRIST, (192, 860, 488), (226, 921, 530), (240, 953, 576))
F2 = (WRIST, (166, 856, 532), (178, 903, 598))
F3 = (WRIST, (129, 821, 550), (121, 843, 612))
ROOT, ELBOW = (50, 706, 594), (94, 768, 562)


def mix(p, q, t):
    return tuple(Vector(p).lerp(Vector(q), t))


def web(a, key, pts, h, s):
    """Тонкая перепонка по точкам; h — полутолщина вдоль нормали."""
    v = [Vector(p) for p in pts]
    n = (v[1] - v[0]).cross(v[2] - v[0]).normalized()
    H(a, key, [tuple(p + n * k) for p in v for k in (h, -h)], s)


def wings(a):
    for t, s in SIDES:
        a.group = "Wing" + t
        # перепонка: у кисти тёмная, к краю — светлая; край с вырезами
        BODY = (48, 742, 604)
        for n, (f, g, pull) in enumerate(((F1, F2, 0.17), (F2, F3, 0.17))):
            j, k = f[-2] if n == 0 else f[1], g[1]
            tipf, tipg = f[-1], g[-1]
            m = mix(tipf, tipg, 0.5)
            notch = mix(m, WRIST, pull + 0.15)
            e1, e2 = mix(mix(tipf, tipg, 0.30), WRIST, pull - 0.04), mix(mix(tipf, tipg, 0.68), WRIST, pull - 0.04)
            e = 0.12 * n
            if n == 0:
                web(a, "memD", (WRIST, F1[1], F2[1]), 1.3 + e, s)
                web(a, "mem", (F1[1], F1[2], notch, F2[1]), 1.5 + e, s)
            else:
                web(a, "memD", (WRIST, F2[1], F3[1]), 1.35 + e, s)
            web(a, "mem" if n else "memL", (j, tipf, e1, notch), 1.75 + e, s)
            web(a, "memL", (k, notch, e2, tipg), 1.65 + e, s)
            if n:
                web(a, "mem", (j, notch, k), 1.5 + e, s)
        low = (60, 768, 626)
        n3 = mix(mix(F3[-1], low, 0.42), WRIST, 0.16)
        web(a, "memD", (WRIST, F3[1], ELBOW), 1.4, s)
        web(a, "mem", (F3[1], mix(F3[-1], n3, 0.0), mix(F3[-1], low, 0.22), n3), 1.62, s)
        web(a, "memL", (F3[1], n3, mix(F3[-1], low, 0.66), ELBOW), 1.78, s)
        web(a, "memD", (ELBOW, mix(F3[-1], low, 0.66), low, BODY), 1.52, s)
        web(a, "mem", ((104, 752, 512), (90, 750, 552), (58, 714, 582), ELBOW), 2.0, s)
        # кости
        tube(a, ["skin", "plate"], [(38, 690, 600), ROOT, ELBOW], [30, 31, 25], [32, 33, 25], s)
        tube(a, "plate", [ELBOW, WRIST], [25, 25], [27, 28], s, up=(0, 1, 0))
        tube(a, "plateL", [mix(ROOT, ELBOW, 0.12)[:2] + (579,), mix(ROOT, ELBOW, 0.95)[:2] + (552,)], [17, 14], [8, 8], s)
        H(a, "plateL", [(x, y, z) for x, y, z in ((104, 750, 480), (122, 752, 476), (108, 782, 468), (126, 784, 470), (106, 752, 500), (122, 778, 500), (104, 776, 498), (116, 750, 498))], s)
        tube(a, ["plateL", "plateL", "plate"], [(116, 772, 478), *F1[1:]], [14, 13, 11, 8], [17, 16, 13, 9], s)
        tube(a, ["plate", "skinL"], [(114, 772, 488), *F2[1:]], [11, 11, 8], [13, 13, 9], s)
        tube(a, ["plateD", "plate"], [(112, 768, 492), *F3[1:]], [11, 11, 8], [13, 13, 9], s)
        # когти и шипы
        for p, q, r in ((F1[-1], (238, 966, 604), 8), (F2[-1], (175, 911, 623), 7.5), (F3[-1], (115, 846, 634), 7.5)):
            tube(a, "spine", [mix(p, q, -0.12), mix(p, q, 0.5), q], [r, r * 0.8, 1.6], [r * 1.15, r * 0.9, 1.6], s)
        tube(a, "spine", [(112, 762, 477), (117, 758, 459), (125, 771, 440)], [13, 11, 2], [14, 12, 2], s, up=(0, 1, 0))
        spike(a, (s * 187, 855, 482), (s * 0.2, 0.1, -1), 4.5, 15)
        spike(a, (s * 224, 919, 524), (s * 0.4, 0.6, -0.8), 4.2, 14)


# ── ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────
def poly(a, key, pts, x0, x1, s, k=0.93):
    """Пластина бедра: контур вида сбоку, от x0 к x1, наружная грань чуть меньше."""
    cy, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    H(a, key, [(x0, y, z) for y, z in pts] + [(x1, cy + (y - cy) * k, cz + (z - cz) * k) for y, z in pts], s)


def legs(a):
    for t, s in SIDES:
        a.group = "Thigh" + t
        poly(a, "skinD", ((713, 690), (726, 655), (754, 643), (788, 658), (794, 688), (780, 722), (764, 744), (716, 742), (708, 722)), 36, 68, s, 0.97)
        poly(a, "plateL", ((703, 694), (718, 660), (753, 642.5), (787, 658), (793.5, 686), (781, 714), (763, 731), (735, 725), (705, 744), (693, 727)), 64, 84.5, s, 0.95)
        poly(a, "plateD", ((700, 694), (716, 657), (753, 639), (790, 656), (797, 686), (784, 717), (764, 735), (735, 728), (704, 748), (690, 728)), 62, 81, s, 0.95)
        # передний ряд «листьев» бедра (вид спереди: два уступа)
        H(a, "plateL", [(54, 706, 656), (78, 708, 652), (52, 686, 695), (80, 687, 698), (82, 728, 652), (80, 716, 700), (54, 730, 652)], s)
        H(a, "plate", [(52, 698, 690), (83, 700, 694), (51, 690, 728), (82, 691, 731), (84, 716, 694), (83, 710, 732), (50, 716, 730)], s)
        H(a, "plateD", [(52, 689, 728), (80, 691, 730), (54, 697, 750), (77, 699, 752), (78, 720, 744), (54, 722, 746)], s)
        # наружный щит и чешуя
        hexa = ((708, 712), (722, 670), (754, 651), (785, 668), (783, 700), (742, 732))
        cy, cz = 749, 689
        poly(a, "skinD", [(cy + (y - cy) * 1.07, cz + (z - cz) * 1.07) for y, z in hexa], 80, 88.5, s, 0.98)
        poly(a, "plate", hexa, 80, 92.5, s, 0.88)
        spike(a, (s * 84, 716, 664), (s, -0.1, 0.1), 4, 11)
        # голень в перьях: рваный край
        H(a, "skinD", [(42, 722, 738), (80, 720, 738), (42, 776, 732), (80, 776, 732), (46, 738, 764), (78, 737, 764), (46, 777, 757), (78, 778, 757)], s)
        for n, (y, z) in enumerate(((742, 774), (755, 772), (768, 770))):
            H(a, ("skin", "plateD", "skin")[n], [(x, yy, zz) for x in (44.5 + n * 0.3, 79.2 - n * 0.3) for yy, zz in ((y - 8, 752), (y + 8, 750), (y, z))], s)
        a.group = "Shin" + t
        tube(a, "leg", [(62, 764, 754), (62, 752, 794), (64, 738, 836)], [30, 23, 29], [34, 26, 34], s, up=(0, 1, 0))
        for n in range(5):  # щитки плюсны спереди
            z = 773 + n * 12
            y = 766 - (z - 754) * 0.30
            H(a, "legL" if n % 2 == 0 else "leg", [(x, yy, zz) for x, yy, zz in ((50, y - 12, z), (74, y - 12, z), (52, y - 21 - 0.2 * n, z + 0.8), (72, y - 21 - 0.2 * n, z + 0.8), (49.5, y - 14, z + 10),
                                                                                (74.5, y - 14, z + 10), (52, y - 23 - 0.2 * n, z + 9), (72, y - 23 - 0.2 * n, z + 9))], s)
        M2 = [(46, 728, 824), (82, 728, 824), (48, 764, 824), (80, 764, 824), (42, 716, 849), (88, 718, 849), (46, 770, 849), (82, 770, 849), (48, 722, 832), (82, 722, 832)]
        H(a, "leg", M2, s)
        for n, (mid, end, tip) in enumerate((((101, 712, 833), (112, 702, 838), (126, 686, 850)), ((73, 694, 834.4), (77, 678, 838), (81, 655, 850)),
                                             ((46, 704, 835.8), (42, 690, 838), (37, 668, 850)), ((63, 776, 838), (63, 782, 840), (62, 799, 850)))):
            o = (64, 738, 833.0 + 1.4 * n) if n < 3 else (64, 752, 838)
            tube(a, ["leg", "legL"], [o, mid, end], [24 + 0.5 * n, 21, 19], [23 + 0.7 * n, 23, 21], s)
            p, q, r = Vector(mid), Vector(end), Vector(tip)
            tube(a, "spine", [tuple(q - (q - p).normalized() * 4 + Vector((0, 0, 1))), tuple(q.lerp(r, 0.55) - Vector((0, 0, 3))), tip], [12, 10, 2], [14, 11.5, 2.5], s)
            m = p.lerp(q, 0.1)
            d = (q - p).normalized() * 3
            tube(a, "legD", [tuple(m - d), tuple(m + d)], [23.5, 22.5], [25, 24], s)


# ── для запекания (d107_boss_export.py) ───────────────────────────────────────────────────────────────────────
G = HEAD_OFF = Matrix()
META = {"id": "Z2CactusCockatrice", "en": "Cactus Cockatrice", "ru": "Кактусовый кокатрикс"}
RIG = {"Body": (V(0, 730, 660), "Root", "body", "spine"), "Neck": (V(0, 655, 575), "Body", "head", "neck"), "Head": (V(0, 655, 480), "Neck", "head", "neck"),
       "Tail1": (V(0, 822, 708), "Body", "tail", "tail"), "Tail2": (V(5, 872, 772), "Tail1", "tail", "tail"), "Tail3": (V(33, 924, 814), "Tail2", "tail", "tail")}
BEND = {}
for _t, _s in SIDES:
    RIG["Wing" + _t] = (V(_s * 44, 700, 598), "Body", "wing", None)
    RIG["Thigh" + _t] = (V(_s * 56, 752, 690), "Body", "leg", "hip")
    RIG["Shin" + _t] = (V(_s * 62, 758, 764), "Thigh" + _t, "leg", "knee")
EYES = [V(_s * 30, 598, 451) for _, _s in SIDES]
GLOW = ("eyeD", "eye", "eyeL", "pink", "pinkL", "gold")
EMIT = {"eyeD": 0.25, "eye": 0.4, "eyeL": 0.55, "pink": 0.08, "pinkL": 0.1, "gold": 0.2}
FACE = ("eyeD", "eye", "eyeL", "socket")
SHARP = ("pink", "pinkL", "pinkD", "cact", "cactL", "cactD")


def build():
    a = S.Art("Z2CactusCockatrice", ring_z0=1.5)
    colors(a)
    for part in (chain, breast, neck_plates, head, garden, wings, legs):
        part(a)
    return a


def views(prev, obj, out):
    KIT.views(prev, out, V(0, 775, 585), 7.4, V(0, 590, 450), 4.6)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "cockatrice_boss")
