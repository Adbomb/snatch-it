"""Ледяной носорог (D107 п. 6, лист владельца 2026-12-21; пейзаж — зона 8 «Кристальная ночь») — порядок вепря z5_boar_kirin.py.

Конструкция листа (assets/concepts/refs_d107/z_rhino_ref.webp, не в git), снята крупно по частям:
- голова — тяжёлый клин: большой ледяной рог серпом (цвет от синего к белому) на каменной муфте, второй рог за ним,
  белые брови-плиты, глаз сбоку-спереди, щитки скул, пасть углом с клыками;
- уши — чаши с тёмной раковиной и выемкой; цепь вокруг шеи, на ней медальон с огранённым камнем;
- спина — пять каменных дуг внахлёст, как у броненосца: светлая рамка, утопленная середина, иней сверху;
- плечо и бедро — гранёные яйца со щитами: рамка ступенями и 3 × 3 кубика; бок — ярусы плит со светящимися лесенками;
- ноги толстые, браслет поперёк звена, лапа с тремя светлыми когтями; хвост с ледяным наконечником.
Точки — (отступ от середины вида спереди, столбец вида сбоку, строка листа), V() переводит в студы. Морда в −y,
левый бок +x, земля z = 0. Части: Body, Head, Jaw, Tail, UpperF/LowerF/FootF, ThighB/ShinB/FootB (L, R).

Запуск: blender --background --factory-startup --python z8_rhino_boss.py -- <папка кадров>
Окружение — как у d107_boss_kit: D107_MOOD = kind | stern, D107_CHECK = 1, D107_VIEWS = obraz,front…, D107_OBRAZ = угол,высота.
Зависит от: d107_boss_kit.py, z3_kirin_boss.py, z5_boar_kirin.py (звенья, яйца, кубики), art_style.py.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import d107_boss_kit as KIT  # noqa: E402
from d107_boss_kit import H, M, S, STERN, V, cull, loose_parts  # noqa: E402,F401
from z3_kirin_boss import SIDES, clip  # noqa: E402
from z5_boar_kirin import cube, egg, lerp, limb, table  # noqa: E402

KIT.setup(0.0165, 850, 557)  # пиксель листа → студы; столбец 850 — середина длины; строка 557 — земля

# ── цвета: сочнее листа, четыре семейства — синий корпус, голубая сталь головы, светлый камень брони, лёд рога ────
SOFT = {"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.026, "dark": 0.1}
BIG = {"navy": "274C8C", "navyL": "3A69AE", "navyD": "1D3A6C"}
PLAIN = {"steel": "5587C2", "steelL": "7FB0DE", "steelD": "3C679F", "slate": "284678", "slateD": "1E3560", "ink": "152340",
         "belly": "4D86B8", "bellyD": "33649A", "rime": "BFDCEC", "plate": "7D9DB8", "plateD": "5D7D9C", "rim": "BCD3DD", "frost": "E4F2F7",
         "nub": "98B5C9", "brow": "EDF3F6", "browD": "C3D3DE", "chain": "7B8896", "chainD": "566371", "claw": "DCE7EC",
         "clawD": "AFC2CC", "band": "4C647E", "stud": "A9BBC8", "earIn": "1B2B4C", "nostril": "121C34",
         "ice0": "2476DC", "ice1": "3FA2EE", "ice2": "74CCF6", "ice3": "ABE6FA", "ice4": "D8F6FE", "glow": "86ECFF",
         "eye": "F4FBFF", "line": "13203A", "irisD": "1577B8", "iris": "3CC4F4", "pupil": "0B1A30", "glint": "FFFFFF",
         "mouth": "3A1526", "tongue": "C9566E", "tooth": "F2EBD8"}
GLOW = ("iris", "ice0", "ice1", "ice2", "ice3", "ice4", "glow")
EMIT = {"iris": 0.45, "ice0": 0.12, "ice1": 0.14, "ice2": 0.18, "ice3": 0.2, "ice4": 0.22, "glow": 0.8}
FACE = ("eye", "iris", "irisD", "pupil", "glint", "tooth", "mouth", "tongue", "nostril", "line")
SHARP = ()
ROUGH = 0.5


def colors(a):
    for key, code in BIG.items():
        a.paint(key, code, rings=SOFT)
    for key, code in PLAIN.items():
        a.paint(key, code)
    a.finish = {"edge": 0.035, "shadow": (0.12, 0.15, 0.28), "skip": ("iris", "glow") + ("pupil", "glint", "mouth", "eye", "line", "nostril", "earIn")}


# ── корпус ────────────────────────────────────────────────────────────────────────────────────────────────────
CORE = ((768, ((22, 322), (44, 334), (54, 368), (48, 412), (24, 438))), (802, ((26, 308), (56, 326), (70, 366), (64, 430), (34, 466))),
        (856, ((24, 312), (52, 330), (64, 380), (60, 440), (32, 474))), (905, ((20, 338), (44, 352), (58, 390), (54, 440), (32, 474))),
        (950, ((20, 352), (40, 362), (50, 395), (46, 435), (26, 452))), (1004, ((14, 376), (30, 382), (36, 410), (30, 440), (14, 452))))


def strip(a, key, secs, s):
    """Лента из блоков: соседние блоки делят одно сечение, поэтому ни щелей, ни складок между ними нет."""
    for p, q in zip(secs, secs[1:]):
        H(a, key, list(p) + list(q), s)


def front_of(*groups):
    """Передняя поверхность выпуклых масс: столбец по отступу и строке (чтобы трещина лежала на груди)."""
    trees = []
    for pts in groups:
        bm = bmesh.new()
        for x, c, r in pts:
            for k in (1, -1):
                bm.verts.new((k * x, c, r))
        bmesh.ops.convex_hull(bm, input=bm.verts)
        trees.append(BVHTree.FromBMesh(bm))
        bm.free()
    return lambda x, r: min(h[0].y for h in (t.ray_cast(Vector((x, 0, r)), Vector((0, 1, 0))) for t in trees) if h[0])


def bok(c, r):
    """Полуширина корпуса в точке бока."""
    def half(sec):
        return table([(rr, x) for x, rr in sec], r)[1]
    for (c0, s0), (c1, s1) in zip(CORE, CORE[1:]):
        if c <= c1:
            return lerp(half(s0), half(s1), max(0.0, (c - c0) / (c1 - c0)))
    return half(CORE[-1][1])


def body(a):
    a.group = "Body"
    for (c0, s0), (c1, s1), key in zip(CORE, CORE[1:], ("slate", "navyD", "slateD", "navyD", "navy")):
        M(a, key, [(x, c0, r) for x, r in s0] + [(x, c1, r) for x, r in s1])
    # грудь: светлая плита, под ней киль; на ней — трещины света
    chest = [(14, 768, 440), (40, 778, 428), (56, 796, 424), (58, 812, 446), (46, 814, 462), (14, 790, 466), (36, 780, 454)]
    keel = [(12, 786, 462), (44, 802, 458), (46, 846, 462), (36, 850, 478), (10, 806, 480)]
    M(a, "belly", chest)
    M(a, "bellyD", keel)
    skin = front_of(chest, keel)
    for _, s in SIDES:
        zig = ((52, 438), (46.5, 447), (49, 451.5), (36, 456.5), (21, 463.5))
        for (x0, r0), (x1, r1) in zip(zig, zig[1:]):
            H(a, "glow", [(x, skin(x, r) + d, r + dr) for x, r in ((x0, r0), (x1, r1)) for dr in (-2.3, 2.3) for d in (-2, 5)], s)
    # брюхо: светлая полоса и тёмный киль
    M(a, "belly", [(58.5, 872, 441), (57, 914, 440), (54, 914, 457), (55, 872, 459), (20, 872, 459), (20, 914, 457)])
    M(a, "bellyD", [(53, 868, 458), (52, 914, 456), (40, 906, 474), (42, 874, 477), (12, 874, 478), (12, 906, 475)])
    M(a, "belly", [(50, 912, 436), (48, 936, 431), (46, 936, 445), (49, 912, 451), (14, 936, 450), (14, 912, 455)])
    # хребет за дугами и круп: плиты сужаются к хвосту
    M(a, "navy", [(28, 976, 362), (24, 1002, 376), (34, 980, 392), (30, 1008, 400), (32, 984, 430), (26, 1006, 436), (12, 1002, 450), (12, 980, 364)])
    M(a, "navyL", [(15, 990, 366), (13, 1009, 380), (15, 1000, 410), (12, 1013, 408), (11, 1012, 392), (12, 990, 364)])
    M(a, "navyL", [(13, 1000, 408), (10.5, 1011, 410), (9, 1008, 434), (11, 996, 436)])
    # под дугами — тело до самой изнанки, просвета нет
    for path, cf, cb, lean, shift in ARCHES:
        mid = (cf + cb) / 2
        front = 0 if cf == 791 else 9  # подложка заходит под предыдущую дугу: сзади между дугами камень, не щель
        M(a, "plate", [(max(x - 1.4, 0), c + shift * i, r + 1.6 + lean * (c - mid)) for i, (x, r) in enumerate(path) for c in (cf + 2.6 - front, cb - 2.8)] +
          [(path[-1][0] * 0.78, c + shift * 3, path[-1][1] + 12) for c in (cf + 3, cb - 3)])
    for q in ARCHES:
        arch(a, *q)
    for _, s in SIDES:
        flank(a, s)
    chain(a)


# лесенки бока, как у вепря: ряд (верх, низ), край верхнего яруса, край среднего; между ними светится трещина
STEPS = ((362, 379, 906, 925), (379, 391, 896, 924), (391, 403.5, 885, 915), (403.5, 417, 0, 914), (417, 429, 0, 906), (429, 441, 0, 895))


def flank(a, s):
    def slab(key, c0, c1, r0, r1, d, dr=0.0):
        if c1 - c0 >= 3:
            H(a, key, [(bok(c, r) + e, c, r + dr) for c in (c0, c1) for r in (r0, r1) for e in (-6, d)], s)
    for i, (r0, r1, c1, c2) in enumerate(STEPS):
        left = 862 + 0.6 * i
        if c1:
            slab(("steelD", "slate", "navyL")[i], left, c1, r0, r1, 4.8 - 0.12 * i, -0.4)
        mid = max(c1, left + 0.8)
        split = lerp(mid, c2, 0.5 + 0.12 * (-1) ** i)
        slab(("slate", "slateD")[i % 2], mid - 2, split, r0, r1, 3.1 - 0.1 * i, 0.4)
        slab(("slateD", "slate")[i % 2], split - 1, c2, r0, r1, 2.6 - 0.1 * i)
        slab(("navyD", "slate")[i % 2], c2 - 2, 942 - 0.7 * i, r0, r1, 1.1 - 0.06 * i, 0.8)
        for k, edge in enumerate((c1, c2)):
            if not edge:
                continue
            slab("glow", edge - 2.2, edge + 2.55, r0 + 0.3, r1 + 1.3, (5.5 if k == 0 else 3.4) - 0.05 * i)
            nxt = STEPS[i + 1][2 + k] if i + 1 < len(STEPS) else (880 if k else 0)
            nxt = nxt or (873 if k == 0 else 0)
            if nxt and nxt < edge:
                slab("glow", nxt - 2.3, edge + 2.35, r1 - 2.1, r1 + 2.2, (5.3 if k == 0 else 3.2) - 0.05 * i)


# дуги спины: сечение половины (отступ, строка) сверху вниз, столбцы переда и зада, наклон строки, сдвиг низа назад
ARCHES = ((((0, 299), (30, 300), (52, 321), (70, 347)), 791, 853, -0.13, 3.0), (((0, 312), (28, 313), (47, 333), (62, 357)), 850, 895, 0.3, -1.0),
          (((0, 330), (25, 331), (41, 346), (54, 362)), 893, 929, 0.2, 0.0), (((0, 344), (23, 345), (35, 354), (45, 367)), 926, 960, 0.08, 0.0),
          (((0, 355), (20, 356), (27, 362), (33, 371)), 957, 990, 0.38, 0.0))


def arch(a, path, cf, cb, lean, shift):
    """Каменная дуга-броня: плита, по краям светлая рамка, середина утоплена, сверху иней ступеньками и кубики."""
    pts = [Vector(p) for p in path]
    norm = [Vector((0, -1))]
    for i in range(1, 4):
        d = (pts[min(i + 1, 3)] - pts[i - 1]).normalized()
        norm.append(Vector((d.y, -d.x)))
    mid, big = (cf + cb) / 2, cf == 791

    def at(t, k, off):
        i = min(int(t), 2)
        p, n = lerp(pts[i], pts[i + 1], t - i), lerp(norm[i], norm[i + 1], t - i)
        c = lerp(cf, cb, k) + shift * t
        return (max(p.x + n.x * off, 0), c, p.y + n.y * off + lean * (c - mid))

    def cell(key, t0, t1, k0, k1, o0, o1, s):
        j = int(t0) * 0.45 / (cb - cf)
        k0, k1 = k0 + j, k1 - j
        H(a, key, [at(t, k, o) for t in (t0, t1) for k in (k0, k1) for o in (o0, o1)], s)
    e = 7.5 / (cb - cf)  # рамка одной ширины у всех дуг
    small = cb - cf < 34
    for _, s in SIDES:
        for i in range(3):
            cell(("plate", "plate", "plateD")[i], i, i + 1, 0.045, 0.955, -3, 2.6 - 0.1 * i, s)
            if big:
                cell("rim", i, i + 1, 0, e, -2.6, 5.4, s)
            cell("rim", i, i + 1, 1 - e, 1, -2.2, 5.2, s)
        cell("rim", 2.66, 3.06, -0.004, 1.004, -3.2, 5.8, s)
        k0, k1, w = e * 0.9, 1 - e * 0.9, (1 - 1.8 * e) / 3
        cell("frost", 0, 1.04, k0, k1, 0, 4.3, s)
        for n, t in enumerate((1.86, 1.38, 1.62) if big else (1.34, 1.72) if not small else (1.4,)):
            cell("frost", 1.0, t, k0 + n * w * (1 if big else 1.5), k1 if small else k0 + (n + 1) * w * (1 if big else 1.5), 0, 3.9 - 0.14 * n, s)
        if big:  # трещина в нижней кромке первой дуги
            H(a, "ink", [at(t, k, o) for t, k in ((2.2, 0.4), (2.62, 0.36), (2.62, 0.43), (3.08, 0.37), (3.08, 0.415)) for o in (0, 6.3)], s)
        for k in ((0.3, 0.7) if big else (0.55,)):
            t = 0.78
            H(a, "rim", [at(t + 0.17 * i, k + j * 5 / (cb - cf), o) for i in (-1, 1) for j in (-1, 1) for o in (3, 9.4)], s)


LOOP = ((0, 784, 303), (30, 785, 307), (53, 786, 324), (65, 786, 350), (67, 783, 380), (61, 778, 408), (46, 771, 432), (24, 764, 448), (0, 760, 455))


def chain(a):
    """Цепь: широкое звено — рамка из четырёх брусков, узкое — ребром, проходит сквозь соседние рамки."""
    pts = [Vector(p) for p in LOOP]
    lens = [0.0]
    for p, q in zip(pts, pts[1:]):
        lens.append(lens[-1] + (q - p).length)

    def on(d):
        for i in range(len(pts) - 1):
            if d <= lens[i + 1]:
                break
        return lerp(pts[i], pts[i + 1], (d - lens[i]) / (lens[i + 1] - lens[i]))

    def bar(key, c, axes, lo, hi, s):
        H(a, key, [tuple(c + axes[0] * u + axes[1] * v + axes[2] * w) for u in (lo[0], hi[0]) for v in (lo[1], hi[1]) for w in (lo[2], hi[2])], s)
    n_links = 5
    pitch = lens[-1] / (n_links + 0.25)
    for _, s in SIDES:
        for j in range(n_links):
            for kind, d in ((0, pitch * (j + 0.5)), (1, pitch * (j + 1.0))):
                c = on(d)
                t = (on(d + 4) - on(d - 4)).normalized()
                n = Vector((c.x, 0, c.z - 378))
                n = (n - t * n.dot(t)).normalized()
                w = n.cross(t)
                ax = (t, w, n)
                key = "chain" if j < 4 else "chainD"
                if kind == 0:
                    for q in (-1, 1):
                        bar(key, c, ax, (-14, min(q * 5, q * 9.8), -2.5), (14, max(q * 5, q * 9.4), 3.6), s)
                        bar(key, c, ax, (min(q * 9.4, q * 13.8), -5.4, -2.1), (max(q * 9.4, q * 13.8), 5.4, 3.2), s)
                else:
                    bar("chainD" if j < 4 else "slateD", c, ax, (-15, -2.9, -3.6), (15, 2.9, 6.2), s)
    # медальон: ушко, восьмигранная оправа с остриём вниз, огранённый камень
    M(a, "chainD", [(6.5, 754, 450), (6.5, 768, 450), (7, 757, 464), (7, 768, 464)])
    rc = 478

    def disc(key, rx, rr, c0, c1, k=1.0, tip=0.0):
        M(a, key, [(x * rx * q, c, rc + z * rr * q) for x, z in ((0.45, -1), (1, -0.42), (1, 0.42), (0.4, 1 + tip), (0.02, 1.0 + tip * 2.2)) for c, q in ((c0, k), (c1, 1.0))])
    disc("plateD", 20, 20, 758, 770, 0.94, 0.1)
    disc("chain", 18.4, 18.4, 754.6, 759, 0.88, 0.08)
    disc("ink", 13.8, 14.6, 753.8, 756)
    disc("ice2", 12.2, 13.2, 749.5, 755, 0.62)
    M(a, "ice4", [(6.4, 748.9, rc), (0.6, 748.9, rc - 8), (0.6, 748.9, rc + 8), (4, 750.5, rc), (0.6, 750.5, rc)])


# ── голова ────────────────────────────────────────────────────────────────────────────────────────────────────
def fc(x):
    """Столбец лицевой плоскости: клин круче, чем у вепря, — глаза смотрят вперёд и вбок."""
    return 683 + 0.88 * abs(x)


def face(a, key, pts, d0, d1, s):
    H(a, key, [(x, fc(x) - d, r) for x, r in pts for d in (d0, d1)], s)


# рога: сечения — передняя точка, задняя точка (столбец, строка), полуширина
HORN = (((648, 389), (678, 359), 14.8), ((636, 370), (666, 349), 14), ((625, 346), (654, 334), 13), ((619.5, 318), (647.5, 311), 11.3), ((623.5, 289), (645.5, 286), 8.8), ((635.5, 270.5), (647.4, 270), 5))
HORN2 = (((685, 361), (708, 341), 9), ((676.5, 341), (693.5, 334), 7.6), ((676, 326), (686, 324.5), 5))


def horn(a, rows, tip, keys):
    """Рог из ледяных гранёных колец: каждое следующее светлее; ребро спереди, грани по бокам."""
    def ring(q, k=1.0):
        (cf, rf), (cb, rb), w = q
        cm, rm = (cf + cb) / 2, (rf + rb) / 2
        p = [(w * 0.42, cf, rf), (w, lerp(cf, cb, 0.34), lerp(rf, rb, 0.34)), (w, lerp(cf, cb, 0.7), lerp(rf, rb, 0.7)), (w * 0.4, cb, rb)]
        return [(x * k, cm + (c - cm) * k, rm + (r - rm) * k) for x, c, r in p]
    for i, (p, q) in enumerate(zip(rows, rows[1:])):
        M(a, keys[i], ring(p) + ring(q))
    M(a, keys[-1], ring(rows[-1]) + [(0.8, *tip), (0.8, tip[0] + 1.6, tip[1] + 1)])


def facet(a, key, p, q, s, lift=0.8):
    """Ромб во всю боковую грань одного кольца рога: лежит на ней заподлицо, наклейкой не торчит."""
    def at(t, u):
        f0, r0 = lerp(Vector(p[0]), Vector(q[0]), t)
        f1, r1 = lerp(Vector(p[1]), Vector(q[1]), t)
        return (lerp(p[2], q[2], t) + lift, lerp(f0, f1, u), lerp(r0, r1, u))
    x, c, r = at(0.5, 0.52)
    H(a, key, [at(0.04, 0.52), at(0.96, 0.52), at(0.5, 0.335), at(0.5, 0.705), (x - 5, c, r)], s)


def head(a):
    a.group = "Head"
    M(a, "steelD", [(10, fc(10), 352), (44, fc(44), 342), (50, fc(50), 366), (49, fc(49), 394), (12, fc(12), 396), (28, 764, 320), (44, 768, 336), (50, 770, 372),
                    (44, 768, 410), (16, 766, 424), (30, 728, 420), (14, 712, 404), (33, 722, 326), (12, 718, 322)])
    # темя: светлая плита, на ней иней; по бокам пониже
    M(a, "steel", [(25, 704, 346), (25, 715, 321.4), (25, 736, 312.6), (25, 758.6, 315), (25, 758.6, 340), (25, 712, 352)])
    M(a, "rime", [(26, 713, 323.4), (26, 735.4, 311), (26, 750, 312.4), (26, 750, 318), (26, 736, 318), (26, 717, 326.4)])
    for _, s in SIDES:
        H(a, "rime", [(x, c, r) for x in (14, 25.9) for c, r in ((705.6, 338), (712.6, 323.2), (722, 322), (714, 338))], s)
        H(a, "steelD", [(x, c, r) for x in (22, 38) for c, r in ((714, 344), (719, 329), (738, 321), (759.4, 323), (759.4, 346), (718, 350))], s)
    # муфта большого рога и седло малого
    M(a, "slate", [(20.5, 650, 394), (20.5, 655, 405), (18.5, 676, 361), (19.5, 688, 366), (23, 676, 388), (21, 662, 406), (10, 690, 362)])
    M(a, "steelL", [(21.4, 648.6, 389), (21.4, 652.4, 396.4), (18.6, 673.6, 357.6), (19.6, 681, 361.6), (21.6, 664, 376), (22.2, 668, 382)])
    M(a, "slate", [(11, 686, 362), (12, 709, 340.4), (12.6, 715, 345), (12, 696, 366), (6, 712, 338)])
    horn(a, HORN, (650, 257), ("ice0", "ice1", "ice2", "ice3", "ice4", "ice4"))
    for _, s in SIDES:  # грани-ромбы внутри льда: светлее и темнее соседнего кольца
        for i, key in enumerate(("ice1", "ice2", "ice1", "ice4", "ice3")):
            facet(a, key, HORN[i], HORN[i + 1], s)
        facet(a, "ice2", HORN2[0], HORN2[1], s)
    horn(a, HORN2, (680.5, 311.5), ("ice1", "ice2", "ice4"))
    muzzle(a)
    for _, s in SIDES:
        # щиток скулы: крупная светлая плита со ступенькой, под ней тёмный желвак
        H(a, "steelD", [(44, 716, 400), (52, 733, 394), (56, 760, 400), (50, 758, 418), (44, 732, 430), (36, 714, 424), (28, 756, 424), (28, 724, 432)], s)
        H(a, "steel", [(50, 724, 392), (55, 741, 382), (60, 764, 388), (61, 767, 402), (56, 755, 414), (50.6, 733, 420), (34, 760, 390), (34, 740, 416)], s)
        H(a, "steel", [(53.4, 741, 388), (52.6, 742, 373), (56.6, 758, 369.4), (60.4, 764.4, 390), (36, 742, 373), (36, 760, 372)], s)
        H(a, "steelD", [(46, 744, 340), (52, 762, 334), (56, 768, 352), (55, 764, 364), (50, 748, 360), (34, 750, 336), (34, 766, 362)], s)  # висок под ухом
        ear(a, s)
        eye(a, s)
        brow(a, s)
    M(a, "slateD", [(16, 716, 410), (38, 734, 412), (48, 768, 398), (38, 776, 436), (14, 774, 446), (26, 732, 436), (12, 722, 434)])  # горло
    mouth(a)


def muzzle(a):
    """Морда: нос под муфтой, пластина между ноздрями, вздёрнутая губа дугой и угол пасти."""
    M(a, "steel", [(22, 655.6, 402), (26, 661, 424), (18, 660, 428), (30, 668, 412), (30, 668, 396), (12, 686, 396), (26, 682, 408), (12, 684, 414)])
    M(a, "steelL", [(12.6, 653, 408), (12.6, 657, 420), (11, 652.2, 410), (12, 662, 407), (12, 664, 420)])
    M(a, "ink", [(20, 655.8, 412), (20, 657.4, 416.4), (18, 662, 412), (18, 664, 416)])
    M(a, "steel", [(24, 668, 392), (24, 684, 366), (24, 700, 372), (24, 700, 396)])  # спинка носа
    for _, s in SIDES:
        face(a, "steel", [(22, 381), (30, 388.6), (44, 388), (46, 396), (34, 400), (20, 398)], -10, 3.4, s)  # скула под глазом
    low = 402 if STERN else 419
    for _, s in SIDES:
        # крыло ноздри
        H(a, "steelL", [(23, 656.4, 401), (32, 666, 391), (38.5, 680, 393.6), (38, 680, 405), (31, 666, 414), (24, 658.6, 411), (20, 676, 394), (20, 676, 410)], s)
        H(a, "nostril", [(x + d * 0.8, 657.4 + 1.52 * (x - 23) - d, r) for x, r in ((25.4, 404), (29.4, 398.4), (35, 397.6), (36, 402.6), (30.6, 409)) for d in (-3, 2.6)], s)
        def sec(x, c0, r0, c1, r1):
            """Сечение губы: наружная и внутренняя кромки, вглубь — 9."""
            return [(x + 1.6, c0, r0), (x, c1, r1), (x - 9, c0, r0), (x - 9, c1, r1)]
        if STERN:
            H(a, "steel", [(x + e, c, r) for x, c, r in ((33, 679, 393), (38, 700, 386), (45, 717, 390), (43, 714, 404), (38.6, 698, 398), (34.4, 681, 408)) for e in (0, -12)], s)
            strip(a, "steelL", [sec(35, 677.6, 404, 678.6, 411), sec(39.6, 697, 395.4, 696, 402.6), sec(43, 711, 399.4, 708, 406), sec(46, 721, 412, 714.4, 414.6),
                                sec(45.4, 721, 424, 714, 423), sec(43, 713, 436, 708, 430)], s)
        else:
            H(a, "steel", [(x + e, c, r) for x, c, r in ((33, 679, 393), (38, 700, 386), (45, 717, 390), (45.6, 720, 408), (42.6, 710, 418.6), (38.4, 697, 423), (34.2, 681, 426.6)) for e in (0, -12)], s)
            H(a, "mouth", [(x + e, c, r) for x, c, r in ((32, 681, 424), (40.4, 712, 414), (41, 716, 424), (34, 690, 434)) for e in (0, -10)], s)
            strip(a, "steelL", [sec(35.4, 677.6, 410, 678.6, 418), sec(40, 697, 404.4, 696.6, 412.4), sec(45, 714, 400.6, 712.6, 408), sec(47.4, 723, 409, 716.6, 412), sec(45.6, 721, 424, 714.6, 420)], s)


def ear(a, s):
    """Ухо-чаша: толстый обод ломаной с выемкой на верхнем крае, внутри тёмная раковина, снизу каменный ворот."""
    P = {"in0": (37, 733, 325), "in1": (45, 732, 299), "tip": (70, 746, 275), "tipb": (77, 754, 283), "notch": (73, 757, 297), "lobe": (79, 762, 302),
         "low": (75, 761, 320), "root": (52, 746, 336)}
    P = {k: Vector(v) for k, v in P.items()}
    n = (P["tip"] - P["root"]).cross(P["in0"] - P["root"]).normalized()
    n = n if n.y < 0 else -n
    mid = (P["in0"] + P["tip"] + P["low"] + P["root"]) / 4

    def bar(key, p, q, w, d0, d1, ext=1.5):
        p, q = P[p], P[q]
        t = (q - p).normalized()
        u = n.cross(t).normalized()
        u = u if u.dot(mid - (p + q) / 2) > 0 else -u
        p, q = p - t * ext, q + t * ext
        H(a, key, [tuple(e + u * f + n * d) for e in (p, q) for f, d in ((0, d0), (w, d0), (0, d1 - 1.5), (1.6, d1), (w, d1))], s)
    H(a, "navyD", [tuple(P[k] + n * d) for k in ("in0", "in1", "tip", "tipb", "low", "root") for d in (-9, -3)], s)
    H(a, "navyD", [tuple(P[k] + n * d) for k in ("notch", "lobe", "low", "root") for d in (-9, -3.2)], s)
    H(a, "earIn", [tuple(lerp(P[k], mid, 0.04) + n * d) for k in ("in0", "in1", "tip", "notch", "low", "root") for d in (-6, -1.4)], s)
    bar("steel", "in0", "in1", 7.5, -8, 6.5)
    bar("steel", "in1", "tip", 7, -8, 6)
    bar("steel", "tip", "tipb", 6, -8, 5.6, 0.5)
    bar("steelD", "tipb", "notch", 5.5, -8, 5.4)
    bar("steelD", "lobe", "low", 6.5, -8, 5.8)
    bar("steelD", "low", "root", 7, -8, 6.2)
    H(a, "slateD", [(x, c, r) for x, c, r in ((32, 738, 330), (52, 744, 326), (60, 758, 326), (60, 760, 338), (52, 744, 340), (32, 738, 340), (34, 760, 330), (34, 760, 340))], s)


def eye(a, s):
    """Глаз: светлый миндаль в тёмной глазнице, голубая радужка ближе к носу, верх срезан бровью или веком."""
    white = [(20.5, 372), (24, 379.6), (31, 383.6), (38, 381), (42.4, 373), (42, 362), (32, 360), (23, 364)]
    if not STERN:
        white = [(20, 370), (23.4, 379), (30.5, 383.4), (38, 381.4), (42.8, 373.6), (43, 364), (37, 358.6), (27, 358.8), (21.4, 363)]
    cx, cz = sum(p[0] for p in white) / len(white), sum(p[1] for p in white) / len(white)
    face(a, "line", [(cx + (x - cx) * 1.2, cz + (z - cz) * 1.24) for x, z in white], -3, 1.4, s)
    face(a, "eye", white, -2, 2.4, s)
    ccw = [(x, -z) for x, z in white]
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ccw, ccw[1:] + ccw[:1]))
    ccw = ccw if area > 0 else ccw[::-1]
    ix, iz = (29.4, 373.4) if STERN else (30.4, 371.4)

    def disc(key, r, rz, d, dx=0.0, dz=0.0, m=12):
        ring = [(ix + dx + r * math.cos(math.tau * (k + 0.5) / m), -(iz + dz) + rz * math.sin(math.tau * (k + 0.5) / m)) for k in range(m)]
        face(a, key, [(x, -z) for x, z in clip(ring, ccw)], 0, d, s)
    disc("irisD", 7.4, 8.8, 3.0)
    disc("iris", 6.0, 7.2, 3.5, 0, 0.5)
    disc("pupil", 3.1, 4.2, 4.0, -0.2, 0.1, 10)
    gx, gz = ix - s * 2.0, iz - 1.6
    face(a, "glint", [(gx - 1.3, gz - 1.5), (gx + 1.3, gz - 1.5), (gx + 1.3, gz + 1.5), (gx - 1.3, gz + 1.5)], 2, 4.6, s)
    # нижнее веко — складка дугой под глазом
    face(a, "steel", [(16, 378), (22, 388), (31, 392), (42, 389), (49, 379), (50, 388), (42, 396), (20, 396), (14, 388)], -8, 1.0, s)
    if not STERN:
        face(a, "steelD", [(17, 367.6), (26, 365), (38, 363.4), (47, 364), (48, 352), (17, 354)], -3, 5.6, s)


def brow(a, s):
    """Белая бровь — тяжёлый брус в два куска: сверху светлая грань, снизу тень."""
    # узлы: отступ, верх, низ, вылет
    nodes = ((15.4, 361, 370, 8), (22, 353.6, 377.4, 9), (34, 343.4, 369, 9), (46, 341.4, 362, 8), (52.4, 345, 358, 6)) if STERN else (
        (15.4, 351.4, 360, 8), (23, 346.4, 364, 9), (34, 342.4, 362.4, 9), (46, 341, 360, 8), (52.4, 345, 357, 6))

    def sec(x, top, low, d, key):
        c = fc(x)
        cut = top + 0.36 * (low - top)
        if key == "brow":
            x += 0.3 if x > 40 else -0.3 if x < 16 else 0
            return [(x, c + 6, top), (x, c - d + 5, top), (x, c - d - 0.8, cut), (x, c + 6, cut + 2)]
        return [(x, c + 6, cut), (x, c - d, cut - 1), (x, c - d, low - 2), (x, c - d + 2, low), (x, c + 6, low)]
    for key in ("browD", "brow"):
        strip(a, key, [sec(*n, key) for n in nodes], s)


def mouth(a):
    """Суровый — пасть углом: клыки снизу и сверху. Обычный — губы сомкнуты, наружу два нижних клыка."""
    up = 0.0 if STERN else -7.0
    if STERN:
        M(a, "mouth", [(20, 676, 406), (34, 708, 402), (22, 680, 436), (38, 712, 430), (10, 710, 434)])
        M(a, "tongue", [(12, 677.4, 429), (15, 700, 422), (11, 677, 435), (14, 700, 432), (4, 677.4, 427)])
        for _, s in SIDES:
            for c0, c1, rt, x in ((681, 690, 419, 30.6), (691, 700, 416, 33.4), (701, 708, 415.4, 35.6)):
                H(a, "tooth", [(x + d, c, r) for d in (-4, 2) for c, r in ((c0, 403), (c1, 401))] + [(x, (c0 + c1) / 2 + 1, rt), (x - 1, (c0 + c1) / 2, rt)], s)
    a.group = "Jaw"
    M(a, "steelL", [(31, 670.6, 435 + up), (30, 675, 444 + up), (36, 685, 437 + up), (39.6, 706, 428.6 + up), (41, 713, 432 + up), (36, 700, 441 + up), (30, 682, 448 + up), (12, 673, 441 + up),
                    (20, 706, 434 + up)])
    M(a, "steelD", [(27, 680, 445 + up), (21, 692, 452 + up), (36, 712, 440 + up), (43, 732, 428 + up), (24, 734, 442 + up), (28, 720, 420 + up), (40, 714, 430 + up), (10, 692, 453 + up)])
    M(a, "slate", [(16, 694, 450 + up), (14, 706, 456 + up), (24, 734, 438 + up), (10, 734, 446 + up), (18, 712, 440 + up)])
    for _, s in SIDES:
        if STERN:
            H(a, "tooth", [(x, c, r) for x in (21, 31) for c, r in ((675, 437), (688, 435))] + [(x, c, 428) for x in (20.6, 32.4) for c in (673, 687)] + [(27.4, 675, 415), (28.6, 678, 415.4)], s)
            for c0, c1, rt, x in ((690, 699, 418.4, 33), (700, 708, 417, 35.6)):
                H(a, "tooth", [(x + d, c, 434 - (c - 690) * 0.3) for d in (-4, 1.6) for c in (c0, c1)] + [(x - 1, (c0 + c1) / 2, rt)], s)
            for x in (3.8, 12.4):
                H(a, "tooth", [(x + i * 3.5, c, 440) for i in (-1, 1) for c in (677, 681)] + [(x + i * 3.1, c, 433) for i in (-1, 1) for c in (674, 679)] + [(x + i * 1.6, 675.4, 429) for i in (-1, 1)], s)
        else:
            H(a, "tooth", [(x, c, 432) for x in (24.4, 31.6) for c in (675, 684)] + [(x, c, 424) for x in (25, 36) for c in (672.4, 684)] + [(32, 675, 407), (33.6, 678, 407.4)], s)


# ── плечо и бедро со щитами ───────────────────────────────────────────────────────────────────────────────────
SHOULDER = ((364, 806, 816, 852, 862, 40, 66, 76), (386, 796, 810, 862, 872, 40, 74, 86), (418, 793, 808, 864, 875, 44, 80, 92),
            (444, 804, 818, 860, 870, 48, 80, 93), (468, 826, 834, 856, 862, 56, 80, 90))
HAUNCH = ((364, 936, 944, 970, 985, 26, 48, 58), (388, 930, 938, 990, 1004, 24, 54, 66), (420, 929, 940, 1000, 1012, 24, 58, 70),
          (452, 936, 948, 992, 1002, 28, 60, 72), (482, 956, 964, 982, 990, 32, 58, 68))


def shield(a, rows, plates, frame, nubs, s, k=1.0):
    """Щит: утопленная плита, вокруг светлая рамка из брусьев ступенями, на плите кубики 3 × 3."""
    def out(r):
        return table(rows, r)[7]
    g = 0.0
    for key, pts, d in plates:
        H(a, key, [(out(r) + e, c, r) for c, r in pts for e in (-7, d)], s)
    for i, (c0, r0, c1, r1, w) in enumerate(frame):
        t = Vector((c1 - c0, r1 - r0)).normalized()
        n = Vector((-t.y, t.x)) * w / 2
        top = 9.4 + 0.25 * (i % 4)
        base = [(c0 + n.x * j, r0 + n.y * j) for j in (-1, 1)] + [(c1 + n.x * j, r1 + n.y * j) for j in (-1, 1)]
        cm, rm = (c0 + c1) / 2, (r0 + r1) / 2
        H(a, "rim", [(out(r) - 2, c, r) for c, r in base] +
          [(out(r) + top, lerp(c, cm, 0.04) - n.x * 0.2 * j, lerp(r, rm, 0.04) - n.y * 0.2 * j) for (c, r), j in zip(base, (-1, 1, -1, 1))], s)
    for c, r in nubs:
        g = (out(r + 5) - out(r - 5)) / 10
        cube(a, "nub", out(r) + 5.6, c, r, 5.1 * k, 5, s, g)


XF, XH = 80, 49


def legs(a):
    for t, s in SIDES:
        a.group = "UpperF" + t
        egg(a, SHOULDER, s)
        shield(a, SHOULDER, (("plate", ((811, 366), (858, 360), (870, 380), (874, 424), (818, 436), (812, 400)), 6.4), ("plateD", ((798, 388), (814, 376), (820, 430), (803, 432)), 4.2)),
               ((803, 365.6, 859, 361, 9), (864, 369, 870, 392, 7), (870, 388, 875, 424, 7), (812, 439, 874, 429, 9.5), (802, 434, 819, 431, 8.6), (797, 388, 803, 434, 8.4),
                (796, 387.6, 810, 385.4, 7.4), (807, 371, 809, 388, 7)),
               ((823, 384), (838, 382), (853, 380), (825, 400), (840, 398), (855, 396), (828, 416), (843, 414), (858, 412)), s)
        H(a, "plateD", [(x + d, c, r) for x, c, r in ((68, 791, 376), (92, 791, 370), (97, 791, 428), (72, 791, 432)) for d in (0,)] + [(x, 812, r) for x, r in ((68, 376), (92, 370), (97, 428), (72, 432))], s)
        for x0, r0, x1, r1, w in ((67, 377, 72, 434, 8), (70, 433, 97, 429, 8.4), (72, 371, 90, 367, 8)):  # рамка передней грани
            d = Vector((x1 - x0, r1 - r0)).normalized()
            n = Vector((-d.y, d.x)) * w / 2
            H(a, "rim", [(x + n.x * j, c + (0.5 if w == 8.4 else 0), r + n.y * j) for x, r in ((x0, r0), (x1, r1)) for j in (-1, 1) for c in (787.8, 810)], s)
        a.group = "LowerF" + t
        up, el, wr = Vector((78, 858, 448)), Vector((79, 850, 466)), Vector((82, 815, 522))
        limb(a, "slate", up, el, 38, 40, 40, 42, s)
        limb(a, "steelD", el - Vector((0, -4, 7)), wr, 42, 44, 40, 40, s)
        H(a, "steel", [(x, c, r) for x, k in ((90, 0), (102.6, 1.2)) for c, r in ((842 + k, 456 + k * 2), (873 - k * 2, 469), (854, 494 - k * 2), (829 + k * 2, 475))], s)
        H(a, "slate", [(x, c, r) for x in (68, 92) for c, r in ((818, 462), (826, 464), (814, 474), (824, 478))], s)  # выступ под плечом
        band(a, Vector((81, 826.6, 503.4)), Vector((82, 808.6, 532)), 50, 48, s)
        a.group = "FootF" + t
        paw(a, 88, 0, 29, s)
        a.group = "ThighB" + t
        egg(a, HAUNCH, s)
        shield(a, HAUNCH, (("plate", ((960, 386), (988, 380), (1000, 392), (1006, 432), (998, 452), (972, 456), (960, 440), (956, 402)), 6.4),),
               ((956, 385.6, 989, 379, 8), (992, 387, 1000, 389, 7), (999, 389, 1007, 434, 8), (969, 455.6, 1001, 449, 8.6), (998, 434, 1000, 450, 7), (954, 398, 961.6, 441, 8), (959, 441, 971, 440, 7),
                (959, 386, 961, 401, 6.6), (968, 440, 971, 455, 6.4)),
               ((968, 404), (981, 401.6), (993, 399.4), (971, 419), (984, 416.6), (995.6, 414.4), (974, 434), (986.4, 431.6), (997, 429.4)), s, 0.9)
        a.group = "ShinB" + t
        hk, an = Vector((49, 1006, 482)), Vector((50, 1008, 530))
        H(a, "slate", [(XH + i * w, c, r) for i in (-1, 1) for w, c, r in ((18, 966, 460), (20, 1000, 458), (20, 992, 494), (18, 970, 484), (16, 1008, 474))], s)
        H(a, "steelD", [(XH + i * w, c, r) for i in (-1, 1) for w, c, r in ((14, 1002, 463), (20, 998, 470), (20, 1020, 474), (14, 1026, 480), (20, 1020, 500), (14, 1026, 496), (20, 992, 500))], s)
        limb(a, "steelD", hk + Vector((0, 0, 8)), an, 36, 38, 36, 38, s)
        band(a, Vector((49.5, 1008, 491)), Vector((49.5, 1008, 521)), 47, 50, s)
        a.group = "FootB" + t
        paw(a, 54, 209, 25, s)


def band(a, p, q, w, d, s):
    """Браслет поперёк звена: тёмная лента, светлые ободки, пирамиды спереди и снаружи."""
    ax = (q - p).normalized()
    limb(a, "band", p, q, w, d, w, d, s, 0.2)
    for e in (p, q - ax * 5.4):
        limb(a, "rim", e, e + ax * 5.4, w + 4, d + 4, w + 4, d + 4, s, 0.2)
    c = (p + q) / 2
    ex = (Vector((1, 0, 0)) - ax * ax.x).normalized()
    ed = ax.cross(ex)
    ed = ed if ed.y < 0 else -ed
    for n, u, h in ((ed, ex, d / 2), (ex, ed, w / 2)):
        b = c + n * (h - 1)
        H(a, "stud", [tuple(b + u * 7.4), tuple(b - u * 7.4), tuple(b + ax * 7.4), tuple(b - ax * 7.4), tuple(b + n * 8.5)], s)


def paw(a, x, dc, w, s):
    """Лапа с тремя пальцами: гранёная стопа, стальные костяшки, светлые когти-копыта с щелями между ними."""
    def h(key, pts):
        H(a, key, [(x + u, c + dc, r) for u, c, r in pts], s)
    h("steelD", [(k * u, c, r) for k in (-1, 1) for u, c, r in ((w - 8, 796, 521), (w - 8, 818, 521), (w - 3, 788, 538), (w - 2, 822, 534), (w - 2, 786, 557), (w - 2, 822, 557), (w - 8, 780, 557), (w - 8, 782, 534))])
    step = (2 * w) / 3
    for i in (-1, 0, 1):
        u0, f = i * step + (3.4 if i == 1 else 0), (4, 0, 17)[i + 1]  # средний впереди, наружный сзади и шире
        e = step / 2 - 1.3
        h("steel", [(u0 + k * e, c + f, r) for k in (-1, 1) for c, r in ((770, 535), (780, 527), (792, 528), (788, 541), (770, 540))])
        h("claw", [(u0 + k * (e - 0.5) * q, c + f, r) for k in (-1, 1) for c, r, q in ((757.6, 556.2, 1), (763, 538.6, 0.82), (782, 538, 0.86), (782, 556.2, 1), (756.8, 550, 0.98))])


def tail(a):
    a.group = "Tail"
    for i, (p, q, w) in enumerate((((994, 372), (1012, 396), 10), ((1008, 390), (1023, 416), 9), ((1019, 411), (1042, 430), 8))):
        limb(a, "navy" if i % 2 else "navyL", (0, *p), (0, *q), w * 2, 16 - i, w * 2 - 2, 15 - i, ch=0.2)
    M(a, "ice2", [(10, 1035, 432), (12, 1042, 421), (11, 1052, 444), (10, 1040, 440), (12, 1058, 426)])
    M(a, "ice3", [(10, 1040, 420), (12.4, 1058, 423), (11.4, 1052, 446), (0.8, 1079, 441), (4, 1060, 420.6)])
    M(a, "ice4", [(8, 1048, 419.4), (12.8, 1057, 425), (6, 1062, 421), (1, 1072, 433)])


# ── сборка, точки скелета, кадры ──────────────────────────────────────────────────────────────────────────────
G = HEAD_OFF = Matrix()
META = {"id": "Z8FrosthornRhino", "en": "Frosthorn Rhino", "ru": "Ледяной носорог"}
RIG = {"Body": (V(0, 895, 405), "Root", "body", "spine"), "Head": (V(0, 768, 376), "Body", "head", "neck"),
       "Jaw": (V(0, 722, 416), "Head", "head", None), "Tail": (V(0, 996, 376), "Body", "tail", "tail")}
BEND = {}
for _t, _s in SIDES:
    RIG["UpperF" + _t] = (V(_s * 64, 836, 400), "Body", "leg", "hip")
    RIG["LowerF" + _t] = (V(_s * 78, 852, 460), "UpperF" + _t, "leg", "knee")
    RIG["FootF" + _t] = (V(_s * 82, 813, 524), "LowerF" + _t, "leg", "ankle")
    RIG["ThighB" + _t] = (V(_s * 46, 966, 404), "Body", "leg", "hip")
    RIG["ShinB" + _t] = (V(_s * 49, 984, 470), "ThighB" + _t, "leg", "knee")
    RIG["FootB" + _t] = (V(_s * 50, 1008, 524), "ShinB" + _t, "leg", "ankle")
    BEND["LowerF" + _t], BEND["ShinB" + _t] = "back", "forward"
EYES = [V(_s * 30, fc(30), 372) for _, _s in SIDES]


def build():
    a = S.Art(META["id"], ring_z0=1.2)
    colors(a)
    for part in (body, head, legs, tail):
        part(a)
    return a


def views(prev, obj, out):
    from z4_stump_boss import cycles
    cycles(prev.scene)
    only, shot = os.environ.get("D107_VIEWS"), prev.shot
    if only:
        prev.shot = lambda path, *r: shot(path, *r) if os.path.basename(path)[:-4] in only.split(",") else path
    ob = tuple(float(v) for v in os.environ.get("D107_OBRAZ", "-33,0.42").split(","))  # ракурс 3/4 листа
    KIT.views(prev, out, V(0, 850, 412), 6.4, V(0, 700, 378), 5.0, obraz=ob)


if __name__ == "__main__":
    KIT.run(sys.modules[__name__], "rhino_boss")
