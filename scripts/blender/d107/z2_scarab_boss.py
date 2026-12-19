"""z2 · Солнечный скарабей методом боссов: общие инструменты d107_boss_kit.py, лист владельца — образ.

Кто это: священный жук пустыни, который катит солнце по небу. Медное тело, гранёные лазурные надкрылья с солнцем у шва,
щит с зубцами, рог носорога на лбу и рог-полумесяц, в котором лежит светящееся солнце.
Образ — assets/concepts/refs_d107/z2_scarab_voxel.png (не в git). Координаты — пиксели листа: (отступ от середины на виде
спереди, столбец вида сбоку, строка листа). Слово владельца 2026-12-16 главнее листа: жук сидит ниже, лапы короче и
толще, солнце объёмное и лежит в полумесяце без зазора.

Запуск (из корня): blender --background --factory-startup --python scripts/blender/d107/z2_scarab_boss.py -- <папка>
Окружение — d107_boss_kit.py (D107_MOOD=stern — суровое лицо, как на листе; обычное — спокойное).
"""

import math
import os
import sys

from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import d107_boss_kit as KIT  # noqa: E402
from d107_boss_kit import B, H, M, S, STERN, V, box2, cull, decal, loose_parts, tube  # noqa: E402,F401

KIT.setup(0.0118, 760, 836)  # земля на 17 строк выше листа: жук сидит ниже
SIDES = (("L", 1), ("R", -1))


def colors(a):
    for key, code, rings in (
            ("cop", "A34C26", 1), ("copL", "C66A36", 1), ("copT", "EBA062", 0), ("copD", "75331C", 1), ("copS", "4E2016", 0),
            ("dark", "2E1614", 0), ("belly", "4A211A", 0), ("bellyL", "6A3022", 0),
            ("lap", "2F5CC4", 1), ("lapL", "4A8CE6", 1), ("lapD", "2A3F9E", 1), ("lapN", "2A2E7C", 1), ("edge", "1B2156", 0), ("gold", "F2A22C", 0), ("goldL", "FFC044", 0),
            ("socket", "2A100C", 0), ("eyeD", "F27410", 0), ("eye", "FFB71C", 0), ("eyeL", "FFE874", 0),
            ("sunD", "FF9A1E", 0), ("sun", "FFBE38", 0), ("sunL", "FFE27A", 0)):
        a.paint(key, code, rings=bool(rings))


def facet(a, key, quad, mid, s=1, gap=1.5, out=1.3, deep=7, top=1.6):
    """Плита на грани: четыре угла в пикселях листа, отступ gap от рёбер, между плитами видна основа."""
    q = [Vector(p) for p in quad]
    n = (q[2] - q[0]).cross(q[3] - q[1]).normalized()
    c = sum(q, Vector()) / 4
    n = -n if n.dot(c - Vector(mid)) < 0 else n

    def ins(g, d):
        r = []
        for i in range(4):
            e, f = q[i - 1] - q[i], q[(i + 1) % 4] - q[i]
            r.append(q[i] + e.normalized() * min(g, e.length * 0.4) + f.normalized() * min(g, f.length * 0.4) + n * d)
        return r

    H(a, key, [tuple(p) for p in ins(gap + top, out) + ins(gap, out - top) + ins(gap, -deep)], s)


# ── надкрылья ─────────────────────────────────────────────────────────────────────────────────────────────────
DOME = (  # сечения вдоль спины: половина контура сверху вниз (отступ, столбец, строка)
    [(9, 754, 545), (62, 754, 546), (101, 754, 576), (122, 754, 616), (121, 754, 684)],
    [(9, 866, 544), (60, 866, 545), (100, 868, 575), (122, 870, 614), (121, 872, 688)],
    [(9, 918, 569), (44, 920, 571), (78, 924, 594), (100, 926, 626), (101, 926, 688)],
    [(9, 956, 630), (26, 956, 632), (46, 956, 646), (57, 956, 660), (60, 956, 684)],
)
FACETS = (("lapL", "lapL", "lap", "lapD"), ("lap", "lapL", "lapD", "lapN"), ("lapD", "lap", "lapN", "lapD"))


def dome(a):
    a.group = "Body"
    mid = (0, 840, 660)
    for p, q in zip(DOME, DOME[1:]):
        M(a, "edge", p + q)
    for n, (p, q) in enumerate(zip(DOME, DOME[1:])):
        for i in range(4):
            for _, s in SIDES:
                facet(a, FACETS[n][i], (p[i], p[i + 1], q[i + 1], q[i]), mid, s)
    # задний торец купола
    for _, s in SIDES:
        H(a, "lapD", [(x, y, z) for x, z in ((10, 633), (25, 634.5), (44, 648), (54, 662), (56, 684), (10, 684)) for y in (950, 957.6)], s)
    # шов: тёмная щель и медные полосы по краям
    line = [(752, 543), (866, 542), (918, 567), (958, 630), (962, 676)]
    for (y0, z0), (y1, z1) in zip(line, line[1:]):
        M(a, "dark", [(2.2, y, z + d) for y, z in ((y0, z0), (y1, z1)) for d in (-0.4, 9)])
        for _, s in SIDES:
            H(a, "copL", [(x, y, z + d) for x in (2.2, 10.5) for y, z in ((y0, z0), (y1, z1)) for d in (-2.2, 9)], s)
    # передняя дуга рамки
    arch = [(0, 538), (64, 539), (106, 571), (129, 613), (128, 690)]
    for n, ((x0, z0), (x1, z1)) in enumerate(zip(arch, arch[1:])):
        for _, s in SIDES:
            cx = (x0 + x1) / 2
            H(a, ("copT", "copL", "copL", "cop")[n], [(x * k, y, 640 + (z - 640) * k) for x, z in ((x0, z0), (x1, z1)) for k in (1.0, 0.9) for y in (743 - 0.7 * n, 760 + 0.9 * n)], s)
            del cx
    # обод по низу: снаружи обходит купол
    rim = [(127, 743), (128, 872), (107, 929), (66, 963), (0, 967)]
    low = (688, 692, 692, 689, 688)
    for n, (((x0, y0), z0), ((x1, y1), z1)) in enumerate(zip(zip(rim, low), list(zip(rim, low))[1:])):
        for _, s in SIDES:
            H(a, "cop" if n % 2 == 0 else "copL", [(x * kx, 840 + (y - 840) * ky, z + d) for (x, y), z in (((x0, y0), z0), ((x1, y1), z1))
                                                   for d, kx, ky in ((-14 - 0.7 * n, 0.985, 0.99), (-10, 1, 1), (1 + 0.7 * n, 0.99, 0.995), (1 + 0.7 * n, 0.8, 0.85), (-14 - 0.7 * n, 0.8, 0.85))], s)
    # ступенчатые уголки рамки
    for _, s in SIDES:
        for n, (y1, z0) in enumerate(((763, 655), (771, 661.5), (779, 668.5))):
            H(a, "cop", [(x, y, z) for x in (112 - n, 125.4 - 0.7 * n) for y in (748 + n, y1) for z in (z0, 680 + n)], s)
    emblem(a)


def emblem(a):
    """Золотое солнце-гравировка у переднего края: полудиск, дуга и лучи по развёртке купола (u — путь от середины вбок),
    лучи загибаются на скат — солнце видно сбоку и в 3/4, как на листе."""
    cy = 761
    prof = [Vector(p) for p in ((0, 545.5), (62, 546), (101, 576), (122, 616))]  # сечение купола: спина и два ската
    folds = [0.0]
    for p, q in zip(prof, prof[1:]):
        folds.append(folds[-1] + (q - p).length)

    def on(n, u, y, d):  # точка развёртки на грани n → купол, поднятая на d
        t = (prof[n + 1] - prof[n]).normalized()
        c = prof[n] + t * (u - folds[n]) + Vector((t.y, -t.x)) * d
        return (c.x, y, c.y)

    def cut(pts, at, keep):  # часть многоугольника по одну сторону сгиба
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            a0, a1 = (p[0] - at) * keep, (q[0] - at) * keep
            if a0 >= 0:
                out.append(p)
            if a0 * a1 < 0:
                out.append((at, p[1] + (q[1] - p[1]) * a0 / (a0 - a1)))
        return out

    def plate(key, pts, d):
        for n in range(3):
            q = [(u, max(y, cy + 0.9 * n + d * 0.3)) for u, y in cut(cut(pts, folds[n], 1), folds[n + 1], -1)]
            if len(q) > 2 and max(p[0] for p in q) - min(p[0] for p in q) > 0.5:
                for _, s in SIDES:
                    H(a, key, [on(n, u, y, h) for u, y in q for h in (d, -6)], s)

    def pol(r, deg):
        return (1.34 * r * math.sin(math.radians(deg)), cy + r * math.cos(math.radians(deg)))  # вбок шире: диск виден сбоку

    quarter = [18 * i for i in range(6)]
    plate("goldL", [(0, cy)] + [pol(50, t) for t in quarter], 5.8)
    for n, (t0, t1) in enumerate(zip(quarter, quarter[1:])):
        plate("gold", [pol(57, t0), pol(57, t1), pol(64.5, t1), pol(64.5, t0)], 5.0 + 0.7 * (n % 2))
    for t, r1 in ((13, 102), (34, 105), (56, 98), (79, 94)):
        p, q = Vector(pol(71, t)), Vector(pol(r1, t))
        v = (q - p).normalized()
        v = Vector((v.y, -v.x))
        plate("gold", [tuple(e + v * w) for e, w in ((p, -5), (q, -3.2), (q, 3.2), (p, 5))], 3.8)


# ── щит (переднеспинка) ───────────────────────────────────────────────────────────────────────────────────────
FRONT = [(0, 616, 603), (38, 618, 606), (64, 625, 624), (82, 634, 650), (80, 641, 686)]
REAR = [(0, 726, 547), (57, 726, 549), (99, 726, 579), (117, 726, 613), (113, 724, 658)]


def shield(a):
    a.group = "Body"
    mid = (0, 690, 650)
    M(a, "dark", [(x * 0.985, y + 1.5, z + 1.5) for x, y, z in FRONT] + [(x * 0.985, y, z + 1.5) for x, y, z in REAR] + [(70, 650, 690), (100, 722, 676)])
    M(a, "copL", [FRONT[1], REAR[1], (38, 630, 626), (57, 724, 580), (36, 620.5, 603.8), (55, 724, 546.6)])
    for i, key in ((1, "cop"), (2, "copL"), (3, "copD")):
        for _, s in SIDES:
            facet(a, key, (FRONT[i], FRONT[i + 1], REAR[i + 1], REAR[i]), mid, s, gap=1.0, out=2.0, deep=12, top=2.4)
    # светлый передний край и задний валик
    for n, (p, q) in enumerate(zip(FRONT, FRONT[1:])):
        for _, s in SIDES:
            H(a, ("copT", "copT", "copL", "cop")[n], [(x * k, y + d, 650 + (z - 650) * k) for x, y, z in (p, q) for k in (1.035, 0.86) for d in (-4 - 0.5 * n, 6)], s)
    for n, (p, q) in enumerate(zip(REAR, REAR[1:])):
        for _, s in SIDES:
            H(a, ("copT", "copL", "copL", "cop")[n], [(x * k, y + d, 650 + (z - 650) * k) for x, y, z in (p, q) for k in (1.05 + 0.004 * n, 0.86) for d in (-6 - 0.6 * n, 8 + 0.5 * n)], s)
    # трещинки на скосах
    for _, s in SIDES:
        decal(a, "copS", "side", box2(668, 674, 621, 631), 0.6, s, on=("copL", "cop"))
        decal(a, "copS", "side", box2(674, 678, 618, 625), 0.8, s, on=("copL", "cop"))
        # поля: наклонная полка и три зубца вниз-наружу, задний самый длинный
        H(a, "cop", [(76, 636, 678), (96, 641, 684), (108, 728, 640), (130, 728, 641), (76, 636, 690), (94, 642, 691), (108, 728, 656), (127, 728, 651)], s)
        for n, (y0, y1, x0, x1, z0, z1) in enumerate(((703, 731, 112, 161, 634, 641), (676, 700, 100, 141, 651, 660), (650, 671, 90, 121, 668, 676))):
            H(a, "copL", [(x0, y0, z0), (x0, y1, z0 - 5), (x1 - 6, y0 + 3, z1 - 1), (x1 - 2, y1 - 2, z1 - 6),
                          (x0, y0, z0 + 11), (x0, y1, z0 + 7), (x1 - 8, y0 + 4, z1 + 6), (x1 - 5, y1 - 3, z1 + 3), (x1 + 2, (y0 + y1) / 2, z1 - 3)], s)


# ── рог-полумесяц и солнце ────────────────────────────────────────────────────────────────────────────────────
MOON = ((0, 39, 498, 531), (36, 61, 486.5, 520), (54, 76, 472.5, 509.5), (67, 87, 448.5, 496), (76.5, 97, 426, 479), (78.5, 89.5, 404, 432))


def sun(a):
    a.group = "Sun"
    # стебель: широкое основание лежит на скате щита, выше — изгиб вперёд
    M(a, "copD", [(25, 630, 612), (25, 690, 580), (25, 628, 598), (24, 684, 562), (20, 607, 566), (20, 646, 552)])
    M(a, "cop", [(20, 607, 567), (20, 646, 553), (19, 597, 538), (19, 627, 524), (19, 598, 520), (19, 626, 520)])
    M(a, "copT", [(16, 680, 566.5), (16, 645, 552), (16, 644, 548.5), (16, 681, 562.5), (15, 627, 526), (15, 629, 522)])
    for n, (x0, x1, z0, z1) in enumerate(MOON):
        e = 0.9 * n
        pts = [(x, y, z) for x in (x0, x1) for y in (596 + e, 624 - e) for z in (z0 + 3, z1)]
        cap = [(x, y, z) for x in (x0 + (0.8 if x0 else 0), x1 - 0.8) for y in (597.2 + e, 622.8 - e) for z in (z0, z0 + 5)]
        if not x0:
            M(a, "cop", pts)
            M(a, "copT", cap)
        else:
            for _, s in SIDES:
                H(a, "copL" if n % 2 else "cop", pts, s)
                H(a, "copT", cap, s)
    # солнце: куб листа с выступами на всех шести гранях — со всех сторон круглое, лежит на дне полумесяца
    c, r = Vector((0, 610, 444)), 38
    for key, k, w in (("sunD", r, r), ("sun", r + 9, 27), ("sunL", r + 17, 16.5)):
        if k == w:
            B(a, key, -r, r, c.y - r, c.y + r, c.z - r, c.z + r, bevel=0.07)
            continue
        for i in range(3):
            h = [w - 0.8 * i] * 3
            h[i] = k
            B(a, key, -h[0], h[0], c.y - h[1], c.y + h[1], c.z - h[2], c.z + h[2], bevel=0.04)


# ── голова ────────────────────────────────────────────────────────────────────────────────────────────────────
E0, E1 = Vector((31, 579)), Vector((64, 614))  # плоскость глаза: от переносицы к виску (отступ, столбец)


def eye_pt(x, z, d):
    t = (E1 - E0).normalized()
    c = E0 + t * ((x - E0.x) / t.x) + Vector((t.y, -t.x)) * d
    return (c.x, c.y, z)


def head(a):
    a.group = "Head"
    M(a, "copD", [(30, 596, 634), (58, 612, 644), (30, 580, 656), (64, 618, 656), (64, 618, 694), (32, 581, 700), (50, 604, 715), (26, 586, 716),
                  (62, 660, 648), (62, 660, 692), (44, 650, 712)])
    # лоб: две ступени и светлый нос-пластина
    M(a, "cop", [(33, 590, 633), (35, 612, 625), (30, 576, 655), (33, 600, 658), (40, 640, 622), (44, 640, 650)])
    M(a, "copL", [(27, 574, 655), (27, 570, 680), (24, 590, 650), (30, 590, 684)])
    M(a, "copL", [(21, 568, 684), (34, 573, 694), (28, 566, 715), (20, 565, 704), (34, 592, 694), (28, 592, 717), (20, 592, 682)])
    M(a, "copS", [(26, 572, 713), (36, 590, 712), (24, 576, 725), (30, 600, 725), (44, 620, 712)])
    # рог носорога: дуга вперёд и вверх, зубцы на внутреннем крае
    horn = [(0, 598, 664), (0, 568, 658), (0, 538, 637), (0, 515, 606), (0, 505, 578), (0, 504, 561)]
    tube(a, ["copD", "cop", "copL", "cop", "copL"], horn, [34, 30, 27, 24, 20, 17], [42, 37, 33, 27, 20, 18], up=(0, 1, 0))
    M(a, "copT", [(8, y, z) for y in (496.5, 512) for z in (556.5, 562)])
    for y, z, k in ((549, 620, 1), (571, 635, 1.15)):
        M(a, "copT", [(8 * k, y - 9 * k, z - 2 * k), (8 * k, y + 8 * k, z + 4 * k), (6 * k, y + 1, z - 9 * k), (6 * k, y + 6 * k, z - 7 * k), (8 * k, y - 4, z + 14), (8 * k, y + 8, z + 16)])
    for _, s in SIDES:
        # жвала-крючки и щупики
        H(a, "copL", [(8, 567, 718), (26, 568, 716), (8, 582, 718), (26, 582, 716), (10, 568, 730), (23, 569, 734), (10, 580, 730), (23, 580, 734)], s)
        H(a, "copT", [(9, 568.5, 729), (22, 569.5, 733), (9, 579, 729), (22, 579, 733), (7, 566, 744), (12, 567, 746), (8, 572, 745)], s)
        tube(a, ["cop", "copL", "copT"], [(44, 606, 706), (60, 592, 718), (64, 577, 730), (52, 558, 745)], [15, 14, 12, 8], s=s)

        def plate(key, pts, d0, d1):
            H(a, key, [eye_pt(x, z, d) for x, z in pts for d in (d0, d1)], s)

        plate("socket", [(31, 668), (40, 661), (60, 660), (65, 672), (60, 694), (44, 699), (33, 690)], -6, 1.6)
        plate("cop", [(35, 698), (58, 692), (64, 698), (54, 711), (38, 712)], -8, 4.0)  # скула под глазом
        if STERN:
            eye = [(35, 683), (41, 692), (50, 693), (58, 686), (61, 673), (53, 666), (40, 668)]
            lid = [(28, 676), (30, 689), (36, 689), (66, 667), (70, 654), (60, 648), (30, 662)]
            light = [(30, 665), (60, 650), (68, 655), (62, 661), (32, 675)]
        else:
            eye = [(35, 679), (39, 689), (47, 694), (56, 691), (61, 682), (61, 672), (53, 666), (37, 668)]
            lid = [(28, 660), (29, 671), (36, 674), (64, 672), (69, 664), (66, 652), (36, 651)]
            light = [(30, 660), (37, 652.5), (65, 653.5), (67, 660), (36, 664)]
        plate("eyeD", eye, 0, 2.8)
        ec = Vector((sum(p[0] for p in eye), sum(p[1] for p in eye))) / len(eye)
        plate("eye", [tuple(ec + (Vector(p) - ec) * 0.78) for p in eye], 1, 3.7)
        plate("eyeL", [tuple(ec + Vector((0, 1)) + (Vector(p) - ec) * 0.42) for p in eye], 1, 4.6)
        plate("cop", lid, -6, 8.5)
        plate("copT", light, 2, 9.6)


# ── тело и лапы ───────────────────────────────────────────────────────────────────────────────────────────────
def body(a):
    a.group = "Body"
    M(a, "dark", [(96, 735, 676), (96, 728, 700), (70, 640, 680), (60, 648, 704), (70, 690, 722), (80, 760, 728), (100, 760, 690)])
    M(a, "belly", [(112, 746, 684), (112, 874, 688), (92, 924, 688), (50, 956, 686), (92, 750, 722), (92, 870, 724), (70, 916, 716), (40, 944, 706),
                   (70, 752, 732), (70, 866, 733), (48, 912, 726)])
    for n, y in enumerate((776, 818, 860)):
        k = 1.02 + 0.004 * n
        M(a, "bellyL", [(104 * k, y, 694), (92 * k, y, 722.5), (70 * k, y, 734), (104 * k, y + 26, 694), (92 * k, y + 26, 722.5), (70 * k, y + 26, 734.5)])
    M(a, "bellyL", [(88, 902, 693), (70, 906, 718), (48, 908, 729), (66, 938, 693), (52, 936, 712), (36, 934, 720)])


LEGS = {  # корень, колено, лодыжка, носок (отступ, столбец, строка)
    "F": ((72, 700, 712), (128, 662, 714), (134, 612, 790), (130, 588, 836)),
    "M": ((84, 772, 712), (150, 782, 706), (184, 800, 788), (212, 820, 836)),
    "B": ((78, 838, 712), (132, 900, 712), (140, 946, 786), (152, 986, 836)),
}


def legs(a):
    for n, (root, knee, ankle, toe) in LEGS.items():
        for t, s in SIDES:
            a.group = f"Femur{n}{t}"
            r, k, c, f = (Vector(p) for p in (root, knee, ankle, toe))
            u = (k - r).normalized()
            H(a, "belly", [tuple(r + Vector((dx, dy, dz))) for dx in (-16, 14) for dy in (-18, 18) for dz in (-16, 17.5)], s)
            side = Vector((-u.y, u.x, 0)).normalized()
            up = Vector((0, 0, -1))

            def bar(key, p, q, w0, w1, h0, h1, d0=0.0, ax=None, ay=None):
                ax, ay = ax or side, ay or up
                H(a, key, [tuple(e + ax * i * w + ay * (d0 + j * h)) for e, w, h in ((p, w0, h0), (q, w1, h1)) for i in (1, -1) for j in (1, -1)], s)

            bar("copD", r + u * 8, k + u * 5, 15, 15.5, 15, 13)
            bar("copL", r + u * 14, k + u * 3, 12.5, 13.5, 2, 2, 14.6)
            # голень: гранёный брус, светлая передняя пластина
            a.group = f"Tibia{n}{t}"
            d = (c - k).normalized()
            o = Vector((1, 0, 0)) - d * d.x
            o = (o + Vector((0, -0.55 if n == "F" else 0, 0))).normalized()
            o = (o - d * o.dot(d)).normalized()
            w = d.cross(o).normalized()
            bar("dark", k + d * 2, k + d * 15, 12, 12, 11, 11, 0, w, o)
            bar("cop", k + d * 12, c + d * 4, 17, 15.5, 14, 13, 0, w, o)
            bar("copL", k + d * 16, c, 13, 11.5, 2, 2, 14, w, o)
            g = (f - c).normalized()
            if n == "F":  # копательная лапа: короткий коготь вниз и пила по наружному краю
                H(a, "copL", [tuple(c + w * i * 11 + o * j * 10) for i in (1, -1) for j in (1, -1)] +
                  [(f.x + i * 11, f.y + j * 9, 836) for i in (1, -1) for j in (1, -1)] + [(f.x + i * 11, f.y - 11, 826) for i in (1, -1)], s)
                for m in range(3):
                    p = k.lerp(c, 0.36 + 0.27 * m)
                    e = w if w.y > 0 else -w
                    e = (e + o * 0.5).normalized()
                    H(a, "copT", [tuple(p + e * 12 + d * i * 8 + o * j * 6) for i in (1, -1) for j in (1, -1)] +
                      [tuple(p + e * 27 + d * (4 + i * 3.6) + o * j * 3.4) for i in (1, -1) for j in (1, -1)], s)
            else:
                flat = Vector((g.x, g.y, 0)).normalized()
                across = Vector((-flat.y, flat.x, 0))
                m = c + Vector((g.x, g.y, 0)) * 6 + Vector((0, 0, 24))
                H(a, "copD", [tuple(c + w * i * 11.5 + o * j * 10.5) for i in (1, -1) for j in (1, -1)] +
                  [tuple(Vector((m.x, m.y, z)) + across * i * 11 + flat * j * 9) for i in (1, -1) for j, z in ((1, 820), (-1, 827))], s)
                heel, tip = Vector((m.x, m.y, 0)) - flat * 8, Vector((m.x, m.y, 0)) + flat * 33
                H(a, "copL", [(p.x + across.x * i * h, p.y + across.y * i * h, z) for p, h, z0 in ((heel, 12.5, 817), (tip, 14, 820)) for i in (1, -1) for z in (z0, 836)], s)


# ── для запекания (d107_boss_export.py) ───────────────────────────────────────────────────────────────────────
G = HEAD_OFF = Matrix()
META = {"id": "Z2SolarScarab", "en": "Solar Scarab Beast", "ru": "Солнечный скарабей"}
RIG = {"Body": (V(0, 800, 700), "Root", "body", "spine"), "Head": (V(0, 640, 675), "Body", "head", "neck"),
       "Sun": (V(0, 660, 590), "Body", "sway", None)}
BEND = {}
for _t, _s in SIDES:
    for _n, _p in LEGS.items():
        RIG[f"Femur{_n}{_t}"] = (V(_s * _p[0][0], *_p[0][1:]), "Body", "leg", "hip")
        RIG[f"Tibia{_n}{_t}"] = (V(_s * _p[1][0], *_p[1][1:]), f"Femur{_n}{_t}", "leg", "knee")
EYES = [V(_s * 48, 597, 680) for _, _s in SIDES]
GLOW = ("eyeD", "eye", "eyeL", "sunD", "sun", "sunL")
EMIT = {"eyeD": 0.25, "eye": 0.4, "eyeL": 0.55, "sunD": 0.35, "sun": 0.45, "sunL": 0.6}
FACE = ("eyeD", "eye", "eyeL", "socket")
SHARP = ("sunD", "sun", "sunL")


def build():
    a = S.Art("Z2SolarScarab", ring_z0=1.5)
    colors(a)
    for part in (body, dome, shield, sun, head, legs):
        part(a)
    return a


def views(prev, obj, out):
    KIT.views(prev, out, V(0, 750, 620), 6.0, V(0, 600, 680), 4.6)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "scarab_boss")
