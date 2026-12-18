"""z3 · Пагодный цератопс методом боссов (как z3_kirin_boss.py): свой скрипт на art_style, лист владельца — образ.

Кто это: трёхрогий ящер-громила зоны 3 «сакура»; воротник — изогнутая черепичная крыша пагоды с золотым коньком и
загнутыми углами, с углов свисают светящиеся фонари. Образ — assets/concepts/refs_d107/z3_ceratops_voxel.png (не в git).
Что делает: собирает модель из гранёных блоков по замеру листа. Все координаты в скрипте — пиксели листа: (x, y, z) =
(отступ от середины на виде спереди, столбец вида сбоку, строка листа); V() переводит их в студы: 1 пиксель = K,
земля — строка 942, морда — в −y. Крыша: колонки черепицы идут от конька или от золотого ребра к свесу по вогнутой
кривой, каждая черепица лежит краем на нижней.
Группы — подвижные части (RIG); фонари качаются отдельно.

Запуск (из корня): blender --background --factory-startup --python scripts/blender/d107/z3_ceratops_boss.py -- <папка>
D107_MOOD=stern — суровое лицо; D107_POSE=ref — шаг, как на листе; D107_CHECK=1 — только проверки; D107_SIL=1 —
силуэты; D107_TRIS=1 — разбивка треугольников; D107_NOCULL=1 — без удаления невидимых граней.
Зависит от: art_style.py, z3_kirin_boss.py (hull, loose_parts, cull), Blender (bmesh, mathutils).
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import art_style as S  # noqa: E402
from z3_kirin_boss import SIDES, cull, hull, loose_parts  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.join(os.getcwd(), "ceratops_boss")
STERN = os.environ.get("D107_MOOD", "kind") == "stern"
POSE = os.environ.get("D107_POSE", "stand")
BUDGET = 6500
K = 0.012  # студов на пиксель листа
CY, GROUND = 770, 942


def V(x, y, z):
    return Vector((x * K, (y - CY) * K, (GROUND - z) * K))


def shade(code, gain=1.5):
    """Тон листа → цвет материала: свет кадров (тот же, что у боссов) усиливает цвет примерно в 1,5 раза."""
    return "".join(f"{round(255 * float(S.to_srgb(c / gain))):02X}" for c in S.lin(code))


def colors(a):
    # камень, панцирь и клюв теплее листа на ~0,04 насыщенности: свет зоны 3 холодный (замер в Studio 2026-12-18)
    for key, code, rings in (
            ("stone", "846A58", 1), ("stoneL", "957C67", 0), ("skin", "8C6F5B", 0), ("skinL", "A88B74", 0), ("skinD", "685142", 0), ("stoneD", "665847", 1), ("dark", "4B423B", 0),
            ("belly", "CDBB92", 1), ("bellyD", "AB9871", 0), ("horn", "CDBD90", 0),
            ("plate", "695B4D", 0), ("plateL", "7D6E5E", 0), ("jaw", "CDBB92", 0), ("jawL", "CBB98F", 0),
            ("beak", "7A6D5B", 0), ("beakL", "887A66", 0), ("beakD", "685B4B", 0),
            ("tile", "95363D", 0), ("tileL", "A34143", 0), ("tileD", "5E1D27", 0), ("flap", "78201F", 0),
            ("flapD", "4A161D", 0), ("flapL", "8A2A2B", 0), ("flapB", "87282B", 0), ("gold", "C88F3A", 0), ("goldL", "E3B155", 0), ("goldD", "955F26", 0),
            ("cloth", "785535", 1), ("clothG", "62574A", 0),
            ("lampD", "DE9A3C", 0), ("lamp", "FBCB62", 0), ("lampL", "FFF1A5", 0), ("socket", "2A1D18", 0),
            ("eye", "F8B83C", 0), ("eyeL", "FFE79A", 0)):
        a.paint(key, shade(code), rings=bool(rings))


# ── инструменты (координаты — пиксели листа) ──────────────────────────────────────────────────────────────────
def H(a, key, pts, s=1, bevel=0.0):
    """Гранёный блок по точкам; s = −1 — правая сторона."""
    hull(a, key, [V(s * x, y, z) for x, y, z in pts], bevel)


def M(a, key, pts, bevel=0.0):
    """Блок на середине: точки заданы для левой стороны, правые — зеркало."""
    hull(a, key, [V(k * x, y, z) for x, y, z in pts for k in (1, -1)], bevel)


def B(a, key, x0, x1, y0, y1, z0, z1, s=1, bevel=0.0):
    p, q = V(s * x0, y0, z1), V(s * x1, y1, z0)
    a.box(key, p.x, q.x, p.y, q.y, p.z, q.z, bevel=bevel)


def ring(p, d, w, h, up=(0, 0, 1), six=False):
    """Углы сечения w × h поперёк направления d: четыре или шесть (ребро сверху и снизу)."""
    d = Vector(d).normalized()
    u = d.cross(Vector(up)).normalized()
    v = u.cross(d)
    return [p + u * i * w / 2 + v * j * h / 2 for i, j in
            (((1, 0.5), (0, 1.12), (-1, 0.5), (-1, -0.5), (0, -1.12), (1, -0.5)) if six else ((1, 1), (-1, 1), (-1, -1), (1, -1)))]


def tube(a, keys, pts, ws, hs=None, s=1, up=(0, 0, 1), step=1.0, six=False):
    """Изогнутый брус по точкам: общие сечения на изломах, без щелей. step < 1 — следующее звено чуть тоньше."""
    hs = hs or ws
    p = [V(s * x, y, z) for x, y, z in pts]
    n = len(p)
    if isinstance(keys, str):
        keys = [keys] * (n - 1)
    rings = [(p[i], p[min(i + 1, n - 1)] - p[max(i - 1, 0)], ws[i] * K, hs[i] * K) for i in range(n)]
    for i in range(n - 1):
        q0, d0, w0, h0 = rings[i]
        k = step if i else 1.0
        hull(a, keys[i], ring(q0, d0, w0 * k, h0 * k, up, six) + ring(*rings[i + 1], up, six))


def band(a, key, pts, w, x0, x1, s=1):
    """Лента шириной w по ломаной (y, z) на боку: одно целое, углы на ус."""
    n = len(pts)
    P = [Vector((y, -z)) for y, z in pts]
    off = []
    for i in range(n):
        d0 = (P[i] - P[i - 1]).normalized() if i else (P[1] - P[0]).normalized()
        d1 = (P[i + 1] - P[i]).normalized() if i < n - 1 else d0
        n0, n1 = Vector((-d0.y, d0.x)), Vector((-d1.y, d1.x))
        m = (n0 + n1).normalized()
        off.append(m / max(0.5, m.dot(n0)) * w / 2)
    bm = bmesh.new()
    rows = []
    for i in range(n):
        rows.append([bm.verts.new(V(s * x, q.x, -q.y)) for q, x in
                     ((P[i] + off[i], x1), (P[i] - off[i], x1), (P[i] - off[i], x0), (P[i] + off[i], x0))])
    for i in range(n - 1):
        for j in range(4):
            k = (j + 1) % 4
            bm.faces.new((rows[i][j], rows[i][k], rows[i + 1][k], rows[i + 1][j]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1][::-1])
    a._add(bm, key, None, None)


def sec(y, *pts):
    """Сечение корпуса: пары (полуширина, строка) сверху вниз."""
    return [(x, y, z) for x, z in pts]


def lap(a, p, q):
    """Плита панциря от сечения p к сечению q (шире) и тёмная прослойка под её задним краем."""
    M(a, "plate", p + q)
    M(a, "dark", [(x * 0.9, y - 6, z + 3) for x, y, z in q] + [(x * 0.9, y + 5, z + 4) for x, y, z in q])


# ── корпус ────────────────────────────────────────────────────────────────────────────────────────────────────
def body(a):
    a.group = "Body"
    n1, n2 = sec(640, (36, 645), (62, 695), (62, 775), (50, 790)), sec(700, (42, 620), (75, 680), (75, 775), (60, 792))
    r1, r2 = sec(822, (42, 624), (75, 682), (75, 775), (60, 790)), sec(905, (33, 672), (64, 705), (64, 780), (48, 795))
    M(a, "stoneD", n2 + r1)
    M(a, "stone", n1 + n2)
    M(a, "stone", r1 + r2)
    M(a, "stone", sec(596, (40, 690), (46, 735), (36, 757)) + sec(660, (52, 655), (64, 700), (64, 790)))  # шея
    # светлое брюхо: грудь клином, середина, пах
    c0, c1 = sec(607, (44, 768), (44, 786), (26, 798)), sec(645, (63, 772), (63, 806), (38, 836))
    c2, c3 = sec(735, (78, 766), (78, 812), (44, 839)), sec(800, (78, 766), (78, 810), (44, 836))
    M(a, "belly", c0 + c1)
    M(a, "belly", c1 + c2)
    M(a, "belly", [(x * 1.012, y, z - 0.5) for x, y, z in c2 + c3])
    M(a, "bellyD", c3 + sec(850, (66, 766), (66, 795), (36, 812)))
    # золотая кайма под челюстью
    tube(a, "gold", [(-69, 650, 694), (-64, 622, 764), (-20, 600, 789), (20, 600, 789), (64, 622, 764), (69, 650, 694)],
         [14, 14, 15, 15, 14, 14], [10] * 6, up=(0, -1, 0.4))
    # спинные плиты: каждая краем лежит на следующей, под краем тень
    for p, q in ((sec(812, (41, 619), (77, 674), (78, 718)), sec(874, (42, 625), (76, 680), (77, 726))),
                 (sec(866, (37, 639), (68, 690), (69, 738)), sec(918, (37, 661), (66, 711), (67, 754)))):
        lap(a, p, q)
    # попона: верх по спине, бока, серый ступенчатый узор, золотая кайма
    M(a, "cloth", sec(694, (45, 611), (80, 668), (80, 690)) + sec(812, (45, 610), (81, 666), (81, 690)))
    for _, s in SIDES:
        H(a, "cloth", [(x, y, z) for x in (70, 79)
                       for y, z in ((700, 680), (812, 680), (802, 692), (797, 768), (738, 768), (731, 702))], s)
        for i, (y0, y1, z0, z1) in enumerate(((784, 808, 652, 692), (766, 800, 672, 693), (748, 797, 690, 714), (738, 796, 712, 767))):
            B(a, "clothG", 77 - 0.3 * i, 82 + 0.25 * i, y0, y1, z0, z1, s)
        band(a, "gold", [(820, 662), (803, 692), (797, 752), (786, 758), (783, 771), (744, 771), (741, 758), (729, 752),
                         (728, 705), (700, 688), (690, 645)], 9, 75, 86, s)
        tube(a, "gold", [(0, 816, 608), (45, 816, 608), (82, 821, 664)], [9, 9, 9], [9, 9, 9], s, up=(0, 1, 0))


# ── хвост ─────────────────────────────────────────────────────────────────────────────────────────────────────
def tail(a):
    a.group = "Tail"
    top = ((908, (33, 678), (55, 724), (55, 765), 956, (34, 699), (56, 742), (56, 781)),
           (948, (29, 714), (46, 752), (46, 784), 985, (30, 737), (46, 769), (46, 803)),
           (978, (25, 750), (37, 776), (37, 800), 1015, (26, 772), (37, 794), (37, 820)),
           (1008, (21, 783), (28, 801), (28, 818), 1046, (21, 797), (27, 812), (27, 831)),
           (1040, (16, 804), (19, 815), (19, 826), 1096, (9, 811), (10, 818), (10, 826)))
    for n, (y0, p0, p1, p2, y1, q0, q1, q2) in enumerate(top):
        (lap if n < 4 else lambda a, p, q: M(a, "plate", p + q))(a, sec(y0, p0, p1, p2), sec(y1, q0, q1, q2))
    for y0, z0, b0, w0, y1, z1, b1, w1 in ((895, 755, 806, 48, 957, 778, 806, 41), (937, 780, 812, 39, 989, 800, 832, 32),
                                           (976.5, 798, 830, 31, 1035, 815, 842, 23), (1026, 816, 840, 21, 1074, 822, 838, 11)):
        M(a, "belly", sec(y0, (w0, z0), (w0, b0 - 10), (w0 * 0.6, b0)) + sec(y1, (w1, z1), (w1, b1 - 8), (w1 * 0.6, b1)))


# ── ноги-колонны ──────────────────────────────────────────────────────────────────────────────────────────────
def foot(a, s, y, yb, heel):
    """Стопа: скошенный подъём, три светлых когтя-пальца с костяшками. y — носок, yb — пятка, heel — верх пятки."""
    H(a, "stone", [(x, y + 22, 903) for x in (49, 101)] + [(x, yb, heel) for x in (49, 101)] +
      [(x, y + 5, 922) for x in (45, 105)] + [(x, yy, 941.4) for x in (44, 106) for yy in (y + 6, yb)], s)
    for x in (53, 75, 97):
        H(a, "stoneL", [(x + i, y + 24, 901) for i in (-7, 7)] + [(x + i, y + 4, 920) for i in (-9, 9)] +
          [(x + i, y + 26, 930) for i in (-9, 9)], s)
        H(a, "horn", [(x + i, y + 14, 918) for i in (-8, 8)] + [(x + i, y + 3, 921) for i in (-7, 7)] +
          [(x + i, y - 2, 926) for i in (-7, 7)] + [(x + i, yy, 942) for i in (-9, 9) for yy in (y - 3, y + 14)], s)


def legs(a):
    for t, s in SIDES:
        far = POSE == "ref" and t == "R"  # дальние ноги на листе вынесены вперёд

        def swing(hip, deg):
            if not far:
                return Matrix()
            return Matrix.Translation(hip) @ Matrix.Rotation(math.radians(deg), 4, "X") @ Matrix.Translation(-hip)

        upper = swing(V(s * 75, 690, 740), -10)
        a.group, a.transform = "UpperF" + t, upper
        H(a, "stone", [(x, y, z) for x in (44, 102) for y, z in ((652, 735), (718, 730), (728, 832), (664, 832))], s)
        # наплечник: плита со скошенным передом, верхняя ступень, золотой низ с завитками
        H(a, "stoneD", [(108, 650, 731), (108, 716, 721), (111, 727, 784), (111, 652, 795), (98, 637, 734), (101, 642, 797),
                        (64, 637, 734), (64, 642, 797), (60, 716, 721), (60, 727, 784)], s)
        H(a, "stoneD", [(x, y, z) for x in (60, 101) for y, z in ((643, 722), (706, 709), (710, 728), (645, 740))], s)
        H(a, "gold", [(x, y, z) for x in (61, 116) for y, z in ((652, 788), (730, 777), (731, 788), (653, 800))] +
          [(x, 637, z) for x in (63, 104) for z in (791, 802)], s)
        H(a, "gold", [(x, y, z) for x in (62, 69) for y, z in ((633, 736), (644, 736), (648, 798), (637, 798))], s)
        H(a, "plateL", [(107, 662, 739), (107, 708, 732), (113, 662, 739.5), (113, 708, 733), (107, 663, 781), (107, 715, 775),
                        (113, 663, 780), (113, 715, 774)], s)
        for y, z, r in ((670, 777, 6.5), (717, 766, 8)):  # завиток: золотой квадрат с тёмным глазком
            B(a, "gold", 106, 115, y - r, y + r, z - r, z + r, s)
            B(a, "dark", 106, 115.6, y - r + 3, y + r - 4.5, z - r + 3, z + r - 3, s)
        B(a, "gold", 98, 109, 703, 731, 823, 855, s, S.BEVEL)  # пряжка
        B(a, "goldD", 98, 110, 709, 725, 829, 849, s)
        B(a, "goldL", 98, 110.6, 713, 721, 834, 844, s)
        knee = V(s * 75, 700, 838)
        a.group, a.transform = "LowerF" + t, Matrix.Translation(upper @ knee - knee)
        H(a, "dark", [(x, y, z) for x in (51, 97) for y, z in ((668, 824), (714, 824), (708, 850), (664, 850))], s)
        H(a, "stone", [(x, y, 843) for x in (49, 101) for y in (676, 727)] + [(x, y, 900) for x in (49, 101) for y in (655, 706)] +
          [(x, 668, 846) for x in (57, 93)] + [(x, 647, 897) for x in (57, 93)], s)
        # светлый щиток-узор спереди голени
        for x0, x1, z0, z1, d in ((62, 88, 852, 870, 2.0), (68, 82, 869, 880, 1.6)):
            H(a, "stoneL", [(x, 668 - (z - 846) * 0.412 + q, z) for x in (x0, x1) for z in (z0, z1) for q in (1, -d)], s)
        H(a, "dark", [(x, y, z) for x in (52, 98) for y, z in ((650, 893), (703, 893), (703, 908), (648, 908))], s)
        foot(a, s, 623, 705, 901)
        # задняя: большой щит бедра со скосами, тёмный клин, голень назад, стопа с высокой пяткой
        upper = swing(V(s * 75, 862, 735), -13)
        a.group, a.transform = "ThighB" + t, upper
        out = [(845, 682), (900, 692), (917, 722), (913, 795), (872, 826), (806, 812), (815, 706)]
        H(a, "stone", [(x, y, z) for x in (50, 92) for y, z in out] +
          [(105, 863 + (y - 863) * 0.86, 755 + (z - 755) * 0.91) for y, z in out], s)
        fr = [(869 + u - v * 0.16, 739 + v + u * 0.12) for u, v in
              ((-17, -36), (17, -36), (17, -27), (26, -27), (26, 27), (17, 27), (17, 36), (-17, 36), (-17, 27), (-26, 27),
               (-26, -27), (-17, -27))]
        x0, x1 = sorted((s * 103 * K, s * 108.5 * K))
        a.frame("gold", [(v.z, v.y) for v in (V(0, y, z) for y, z in fr)], 7 * K, x0, x1, axis="x", bevel=0.0)
        H(a, "dark", [(x, y, z) for x in (56, 99) for y, z in ((810, 806), (866, 820), (840, 843), (822, 838))], s)
        knee = V(s * 75, 862, 822)
        a.group, a.transform = "ShinB" + t, Matrix.Translation(upper @ knee - knee)
        H(a, "stone", [(x, y, z) for x in (51, 101)
                       for y, z in ((834, 846), (862, 818), (897, 808), (920, 866), (892, 898), (863, 894))], s)
        H(a, "dark", [(x, y, z) for x in (53, 99) for y, z in ((858, 890), (896, 890), (896, 908), (856, 908))], s)
        foot(a, s, 838, 900, 902)
        H(a, "stone", [(x, y, z) for x in (48, 103) for y, z in ((893, 878), (922, 878), (924, 941.7), (884, 941.7))], s)
        a.transform = None


# ── голова ────────────────────────────────────────────────────────────────────────────────────────────────────
E0, E1 = Vector((35, 527)), Vector((57, 570))  # плоскость глаза: от переносицы к виску (x, y)


def eye_pt(y, z, d):
    """Точка на плоскости глаза: столбец и строка листа сбоку, d — наружу."""
    t = (E1 - E0).normalized()
    c = E0 + t * ((y - E0.y) / t.y) + Vector((t.y, -t.x)) * d
    return (c.x, c.y, z)


def head(a):
    """Голова без контуров D39: форму держат грани. Порядок — от черепа к морде, всё по листу."""
    a.group = "Head"
    M(a, "skin", [(33, 527, 662), (33, 527, 722), (55, 571, 645), (55, 571, 722), (58, 606, 645), (58, 606, 712), (25, 538, 644),
                  (25, 572, 606), (44, 604, 604)])
    M(a, "skin", [(30, 586, 606), (32, 609, 598), (52, 592, 612), (54, 611, 601), (60, 600, 630), (61, 624, 628), (61, 603, 658),
                  (56, 590, 650), (40, 618, 660)])  # затылок
    # морда: спинка носа, бок, скулы носа
    M(a, "skinL", [(17, 466, 699), (19, 490, 686), (21, 520, 671), (27, 526, 676), (29, 498, 697), (24, 474, 703)])
    M(a, "skin", [(15, 457, 703), (15, 458, 715), (24, 472, 701.5), (29.5, 499, 694), (28, 527, 674), (38, 534, 695), (31, 478, 728),
                  (37, 498, 740), (40, 528, 741), (43, 546, 720), (35, 500, 702)])
    for _, s in SIDES:
        ck = [(545, 701), (571, 690), (592, 697), (597, 714), (574, 724), (549, 717)]  # скула: плоский щит в скошенной раме
        H(a, "skin", [(47 + (y - 545) * 0.4, y, z) for y, z in ck] +
          [(x, 571 + (y - 571) * 1.28, 707 + (z - 707) * 1.28) for y, z in ck for x in (38 + (y - 545) * 0.35,)], s)

        def plate(key, pts, d0, d1):
            H(a, key, [eye_pt(y, z, d) for y, z in pts for d in (d0, d1)], s)

        if STERN:  # как на листе: бровь навесом, глаз — узкая щель
            plate("socket", [(530, 672), (548, 658), (566, 660), (569, 678), (560, 690), (541, 691)], -4, 1.0)
            plate("eye", [(537, 681.5), (552, 672), (554, 681), (541, 685)], 0, 2.4)
            plate("eyeL", [(542, 680), (549, 676), (550, 679), (543, 682)], 0, 3.2)
        else:  # спокойный взгляд, как у кирина: глаз крупный, верх ровно прикрыт веком, бровь лежит над веком
            plate("socket", [(529, 675), (533, 655), (566, 655), (569, 678), (560, 690), (538, 691)], -4, 1.0)
            for key, r, d in (("eye", 10.5, 2.4), ("eyeL", 6.0, 3.2)):
                plate(key, [(549 + r * math.cos(math.radians(22.5 + 45 * n)), 677 + r * math.sin(math.radians(22.5 + 45 * n)))
                            for n in range(8)], 0, d)
            plate("skinL", [(531, 654), (567, 654), (569, 672.3), (560, 673.3), (538, 671.8), (530, 670.3)], -4, 4.4)
            plate("socket", [(531, 669.8), (568, 671.8), (568, 674.7), (531, 672.7)], -3, 5.2)  # край века
        # светлый край глазницы: снизу и к виску
        plate("skinL", [(536, 690), (560, 689), (562, 698), (538, 697)], -4, 4)
        plate("skinL", [(560, 689), (568, 677), (577, 683), (562, 698)], -4, 4)
        plate("skinD", [(567.5, 660), (577, 664), (577, 683), (568.5, 677)], -4, 3)
        # бровь: тяжёлый брус от переносицы к виску, верх светлый; угол — над самым глазом
        if STERN:
            top, low = ((657, 661, 642, 634, 638), (662, 666, 649)), (660, 664, 646, 682, 690, 663, 660, 652)
        else:  # бровь выше, ровнее и тоньше
            top, low = ((649, 649, 640, 633, 636), (654, 654, 647)), (652, 652, 645, 666, 667, 661, 653, 648)
        H(a, "skinL", [(x, y, z) for (x, y), z in zip(((15, 507), (37, 518), (64, 563), (46, 560), (22, 540)), top[0])] +
          [(x, y, z) for (x, y), z in zip(((15, 509), (36, 520), (62, 565)), top[1])], s)
        H(a, "skinD", [(x, y, z) for (x, y), z in zip(((15, 509), (37.5, 520), (63.5, 566), (15, 512), (36.5, 522), (62, 572),
                                                         (22, 545), (44, 576)), low)], s)
        # ноздря — тёмная косая щель на грани носа
        nose = [(459, 704), (473, 699), (497, 692), (505, 711), (499, 729), (480, 728), (460, 715)]
        H(a, "skin", [(19.5 + (y - 459) * 0.42 - d, y + d * 0.4, z) for y, z in nose for d in (0, 10)], s)
        H(a, "socket", [(20.4 + (y - 459) * 0.42 - d, y, z) for y, z in ((475, 712), (487, 702), (491, 706), (480, 718)) for d in (0, 5)], s)
        H(a, "jawL", [(30, 511, 728), (42, 513, 727), (44.5, 532, 727), (43.5, 528, 742.5), (40.5, 504, 742.5), (30, 506, 743), (30, 530, 743)], s)
        H(a, "horn", [(62, 577, 712), (62, 585, 701), (62, 596, 700), (62, 603, 713), (62, 594, 726), (62, 579, 720), (74, 582, 707),
                      (74, 596, 704), (76, 600, 713), (74, 590, 721), (84, 588, 712)], s)  # скуловой рожок
        # большой рог: тёмное гранёное кольцо, три звена дугой вперёд-вверх
        tube(a, "plate", [(40, 573, 629), (49, 551, 611)], [48, 50], [45, 49], s, six=True)
        tube(a, "horn", [(43, 562, 621), (57, 508, 585), (64, 469, 557), (63, 449, 521)], [34, 30, 22, 7], [36, 30, 22, 7], s,
             step=0.95, six=True)
    M(a, "horn", [(15, 463, 701), (15, 491, 682), (12, 455, 668), (10, 471, 667)])  # носовой рог
    M(a, "horn", [(11, 455, 669), (9.5, 469, 669), (6.5, 449, 642), (6.5, 457, 640)])
    # клюв: верх с крючком, светлая лобная грань; низ чашей
    M(a, "beak", [(14, 457, 713), (13, 450, 736), (34, 479, 729), (38, 501, 742), (30, 489, 752), (14, 455, 748)])
    M(a, "beakL", [(11, 455, 715), (9, 448.5, 737), (11, 460, 715), (9, 456, 739)])
    M(a, "beak", [(14, 450.5, 738), (25, 480, 753), (4, 462, 773), (4, 468, 771), (20, 474, 755)])
    M(a, "socket", [(20, 500, 741), (30, 535, 738), (22, 506, 756), (30, 535, 758)])
    M(a, "beakD", [(14, 479, 765), (16, 487, 775), (24, 505, 757), (29, 511, 751), (33, 520, 773), (22, 507, 779)])
    # светлая челюсть ступенью: бок — одна плоскость, низ скошен; над ней тёмная щель рта
    def jx(y):
        return 37 + (y - 511) * 0.21

    for pts in ([(511, 749), (533, 742), (548, 725), (553, 755), (520, 769)],
                [(547, 725), (570, 729), (601, 722), (607, 735), (590, 750), (552, 755)]):
        M(a, "jaw", [(jx(y), y, z) for y, z in pts] + [(jx(y) - 9, y, z + 5) for y, z in pts])
    mouth = [(503, 744), (533, 744), (548, 725), (571, 729), (597, 723)]
    for (y0, z0), (y1, z1) in zip(mouth, mouth[1:]):
        M(a, "socket", [(jx(y) + d, y, z + e) for y, z in ((y0, z0), (y1, z1)) for d in (-5, 1.2) for e in (-3, 2.2)])
    M(a, "plate", [(40, 556, 758), (44, 592, 752), (52, 608, 734), (50, 626, 742), (42, 604, 778), (36, 586, 764)])


# ── крыша пагоды ──────────────────────────────────────────────────────────────────────────────────────────────
# колонки черепицы: (x, y, z) начала у конька или золотого ребра и конца на свесе
TOP = [(0, 688, 481), (17, 688, 484), (34, 688, 484), (52, 691, 492), (66, 696, 512), (84, 702, 530), (104, 709, 543), (123, 715, 551)]
EAVE = [(0, 575, 604), (20, 577, 604), (40, 583, 604), (61, 596, 605), (83, 616, 603), (102, 645, 594), (120, 680, 583), (138, 709, 571)]
EAVE_B = [(0, 752, 602), (20, 752, 602), (40, 751, 601), (61, 750, 600), (83, 748, 597), (102, 745, 590), (120, 741, 581), (138, 735, 571)]
ROWS = (5, 5, 5, 4, 4, 3, 2, 1)
LIFT = 7.0  # насколько нижний край черепицы выше следующей
COLS = range(-7, 8)


def roof_pt(c, t, back=False):
    """Точка крыши: вогнутая кривая от верха колонки к свесу (c может быть дробным и отрицательным)."""
    s, c = (1 if c >= 0 else -1), abs(c)
    i = min(int(c), len(TOP) - 2)

    def mix(arr):
        return Vector(arr[i]).lerp(Vector(arr[i + 1]), c - i)

    p0, p1 = mix(TOP), mix(EAVE_B if back else EAVE)
    if back:
        p0 = p0 + Vector((0, 14, 0))
    ln = (p1 - p0).length / 165
    ctrl = (p0 + p1) / 2 + Vector((0, (-12 if back else 30) * ln, 16 * ln))
    q = p0 * (1 - t) ** 2 + ctrl * 2 * t * (1 - t) + p1 * t * t
    return V(s * q.x, q.y, q.z)


def shell(a, n=4):
    """Сплошная тёмная кровля под черепицей: замкнутая оболочка, свес и низ — её же."""
    bm = bmesh.new()
    g = {(b, c, r): bm.verts.new(roof_pt(c, r / n, b)) for b in (False, True) for c in COLS for r in range(n + 1)}
    for c0, c1 in zip(COLS, COLS[1:]):
        for b in (False, True):
            for r in range(n):
                bm.faces.new([g[b, c0, r], g[b, c1, r], g[b, c1, r + 1], g[b, c0, r + 1]])
        for r in (0, n):
            bm.faces.new([g[False, c0, r], g[False, c1, r], g[True, c1, r], g[True, c0, r]])
    for c in (COLS[0], COLS[-1]):
        for r in range(n):
            bm.faces.new([g[False, c, r], g[False, c, r + 1], g[True, c, r + 1], g[True, c, r]])
    a._add(bm, "tileD", None, None)


def tiles(a):
    for back in (False, True):
        for c in COLS:
            rows = ROWS[abs(c)]
            for r in range(rows):
                pts = []
                for t, lift, k in ((max(0.0, r / rows - 0.02), 1.5, 0.36), ((r + 1) / rows, LIFT, 0.4)):
                    p = roof_pt(c, t, back)
                    if abs(c) < 7:
                        across = roof_pt(c + 0.5, t, back) - roof_pt(c - 0.5, t, back)
                    else:
                        across = (p - roof_pt(c - math.copysign(1, c), t, back)) * math.copysign(1, c)
                    along = (roof_pt(c, min(t + 0.02, 1.0), back) - roof_pt(c, max(t - 0.02, 0.0), back)).normalized()
                    if r == rows - 1 and lift == LIFT:
                        p = p + along * 5 * K  # край свеса выступает
                    nrm = across.cross(along).normalized()
                    nrm = nrm if nrm.z > 0 else -nrm
                    u = across * k
                    pts += [p - u - nrm * 0.02, p + u - nrm * 0.02, p - u * 0.8 + nrm * lift * K, p + u * 0.8 + nrm * lift * K]
                hull(a, "tileL" if (c + r) % 3 == 0 else "tile", pts)
                if r == rows - 1:  # торец свеса: тёмный брусок чуть шире черепицы
                    e = p + along * 1.5 * K
                    hull(a, "flap", [e + u * 1.12 * i + nrm * h * K + along * d * K for i in (-1, 1) for h in (-6, 4.5) for d in (-5, 2.5)])


def flap(a, s):
    """Красное полотнище воротника: плита с кладкой, по наружному краю золотые кубики."""
    q = [Vector(p) for p in ((58, 620, 612), (118, 712, 588), (112, 654, 691), (62, 596, 681))]
    nrm = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
    nrm = nrm if nrm.x > 0 else -nrm
    q[2] -= nrm * (q[2] - q[0]).dot(nrm)

    def at(u, v):
        return q[0].lerp(q[1], u).lerp(q[3].lerp(q[2], u), v)

    H(a, "flapD", [p - nrm * d for p in q for d in (0, 8)], s, S.BEVEL)
    for row, cuts in enumerate(((0.02, 0.36, 0.68, 0.98), (0.02, 0.2, 0.52, 0.84, 0.98), (0.02, 0.36, 0.68, 0.98))):
        v0, v1 = 0.03 + row * 0.325, 0.03 + (row + 1) * 0.325 - 0.03
        for i, (u0, u1) in enumerate(zip(cuts, cuts[1:])):
            c = at((u0 + u1) / 2, (v0 + v1) / 2)
            quad = [at(u, v) for u, v in ((u0 + 0.012, v0), (u1 - 0.012, v0), (u1 - 0.012, v1), (u0 + 0.012, v1))]
            H(a, "flapL" if (row + i) % 3 == 1 else "flap", [g - nrm for g in quad] + [c + (g - c) * 0.9 + nrm * 3 for g in quad], s)
    # задняя стенка полотнища (вид сзади: от свеса почти до плеча, между телом и фонарём), складки — уступами
    back = [(54, 716, 592), (117, 713, 588), (111, 655, 690), (70, 659, 690)]
    for i, (u0, u1) in enumerate(((0.0, 0.42), (0.42, 0.7), (0.7, 1.0))):
        row = [Vector(back[0]).lerp(Vector(back[1]), u) for u in (u0, u1)] + \
              [Vector(back[3]).lerp(Vector(back[2]), u) for u in (u0, u1)]
        H(a, ("flapB", "tile", "flapB")[i], [g + Vector((0, d + (0, 2.5, 0)[i], 0)) for g in row for d in (-9, 2)], s)
    ex, ey = (q[1] - q[0]).normalized(), (q[2] - q[1]).normalized()
    ex = (ex - ey * ex.dot(ey)).normalized()
    for v in (0.1, 0.38, 0.67, 0.95):
        p = at(1.0, v)
        H(a, "gold", [p + ex * i + ey * j + nrm * d for i in (-5, 10) for j in (-6.5, 6.5) for d in (-10, 4)], s)


def roof(a):
    a.group = "Head"
    shell(a)
    tiles(a)
    # конёк: два бруса, ступенчатые навершия с завитками
    B(a, "gold", -55, 55, 685, 705, 476, 487)
    B(a, "goldL", -40, 40, 688, 702, 466, 477)
    for _, s in SIDES:
        B(a, "gold", 33, 56, 683, 707, 458, 479, s, S.BEVEL)
        B(a, "gold", 47, 67, 685, 705, 438, 463, s, S.BEVEL)
        for x0, x1, z0, z1, y0, y1 in ((39, 49, 464, 473, 682, 708), (51, 62, 443, 454, 684, 706)):
            B(a, "goldD", x0, x1, y0 - 0.5, y1 + 0.5, z0, z1, s)
            B(a, "goldL", x0 + 3, x1 - 2.5, y0 - 1.2, y1 + 1.2, z0 + 3, z1 - 2.5, s)
        # золотое ребро: дуга от конька к углу, угол загнут вверх
        tube(a, "gold", [(54, 697, 476), (66, 702, 510), (87, 709, 533), (117, 718, 549), (147, 727, 554)], [17, 17, 16, 16, 17],
             [13, 13, 12, 12, 13], s, up=(0, -1, 0.2))
        H(a, "gold", [(x, y, z) for y in (717, 739) for x, z in ((132, 558), (150, 547), (169, 550), (160, 570), (140, 575))], s)
        B(a, "gold", 150, 169.5, 718, 738, 535, 552, s, S.BEVEL)
        B(a, "goldD", 153, 163, 716.5, 739.5, 540, 549, s)
        B(a, "goldL", 156, 160, 716, 740, 543, 546.5, s)
        # доска под свесом
        tube(a, "goldD", [(52, 600, 619), (83, 622, 614), (102, 651, 605), (120, 686, 594), (141, 722, 581)], [9] * 5, [9] * 5, s)
        flap(a, s)


def lamps(a):
    for t, s in SIDES:
        a.group = "Lamp" + t
        x, y = 146, 727
        tube(a, "dark", [(x, y, 566), (x, y, 620)], [5, 5], s=s, up=(0, 1, 0))
        B(a, "dark", x - 12, x + 12, y - 12, y + 12, 616, 627, s)

        def oct8(r, z):
            return [(x + r * math.cos(math.radians(22.5 + 45 * k)), y + r * math.sin(math.radians(22.5 + 45 * k)), z) for k in range(8)]

        H(a, "lampD", oct8(12, 626) + oct8(18.5, 634) + oct8(18.5, 661) + oct8(12, 669), s)
        for k in range(8):  # светящиеся стёкла
            an = math.radians(45 * k)
            n, u = Vector((math.cos(an), math.sin(an), 0)), Vector((-math.sin(an), math.cos(an), 0))
            c = Vector((x, y, 0)) + n * 17.1
            for key, w, z0, z1, d in (("lamp", 5, 636, 659, 1.0), ("lampL", 2.8, 640, 655, 1.7)):
                H(a, key, [c + u * i + n * j + Vector((0, 0, z)) for i in (-w, w) for z in (z0, z1) for j in (-1, d)], s)
        B(a, "dark", x - 11, x + 11, y - 11, y + 11, 668, 677, s)
        for z0, z1, r0, r1 in ((675, 684, 2.5, 3), (683, 703, 3.5, 6)):  # кисть
            H(a, "gold", [(x + i * r, y + j * r, z) for r, z in ((r0, z0), (r1, z1)) for i in (1, -1) for j in (1, -1)], s)


# ── для запекания (d107_boss_export.py) ───────────────────────────────────────────────────────────────────────
G = HEAD_OFF = Matrix()
META = {"id": "Z3PagodaCeratops", "en": "Pagoda Ceratops", "ru": "Пагодный цератопс"}
RIG = {"Body": (V(0, 770, 720), "Root", "body", "spine"), "Head": (V(0, 622, 690), "Body", "head", "neck"),
       "Tail": (V(0, 912, 725), "Body", "tail", "tail")}
BEND = {}
for _t, _s in SIDES:
    RIG["UpperF" + _t] = (V(_s * 75, 690, 740), "Body", "leg", "hip")
    RIG["LowerF" + _t] = (V(_s * 75, 695, 838), "UpperF" + _t, "leg", "knee")
    RIG["ThighB" + _t] = (V(_s * 75, 862, 735), "Body", "leg", "hip")
    RIG["ShinB" + _t] = (V(_s * 75, 862, 822), "ThighB" + _t, "leg", "knee")
    RIG["Lamp" + _t] = (V(_s * 146, 727, 570), "Head", "sway", None)
    BEND["LowerF" + _t], BEND["ShinB" + _t] = "back", "forward"
EYES = [V(_s * 48, 546, 678) for _, _s in SIDES]
GLOW = ("lamp", "lampL", "lampD", "eye", "eyeL")
FACE = ("eye", "eyeL", "socket")
SHARP = ("tile", "tileL")


def build():
    a = S.Art("Z3PagodaCeratops", ring_z0=1.5)
    colors(a)
    body(a)
    head(a)
    roof(a)
    lamps(a)
    legs(a)
    tail(a)
    return a


def turntable(prev):
    """Пустышка, к которой привязаны камера, свет и фон: поворот на −угол — то же, что поворот модели на угол."""
    e = bpy.data.objects.new("Turn", None)
    bpy.context.scene.collection.objects.link(e)
    for o in [prev.cam, bpy.data.objects["Floor"]] + [light for light, _ in prev.lights]:
        o.parent = e
    return e


def views(prev, obj, out):
    obj = turntable(prev)  # дальше «угол модели» = минус угол камеры
    size, d = 7.8, 17.16
    c = V(0, 770, 690)
    for name, ang, elev in (("obraz", -47, 0.75), ("q34", -38, 0.32), ("side", -90, 0.05), ("front", 0, 0.05), ("back", 180, 0.1),
                            ("back34", 145, 0.4)):
        obj.rotation_euler = (0, 0, -math.radians(ang))
        prev.shot(os.path.join(out, f"{name}.png"), (0, -d, c.z + elev * size), (0, 0, c.z), 60, (1000, 1000))
    obj.rotation_euler = (0, 0, math.radians(90))
    prev.shot(os.path.join(out, "top.png"), (0, -0.01, c.z + d), (0, 0, c.z), 60, (1000, 1000))
    obj.rotation_euler = (0, 0, math.radians(40))
    prev.shot(os.path.join(out, "game.png"), (0, -26, c.z + 11), (0, 0, c.z), 35, (960, 540))
    for name, ang in (("face_front", 0), ("face_q34", -40), ("face_side", -90)):
        hc = Matrix.Rotation(math.radians(ang), 4, "Z") @ V(0, 540, 660)
        obj.rotation_euler = (0, 0, -math.radians(ang))
        prev.shot(os.path.join(out, f"{name}.png"), hc + Vector((0, -6.2, 0.5)), hc, 60, (1000, 900))
    obj.rotation_euler = (0, 0, 0)


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Ceratops")
    bpy.context.scene.collection.children.link(col)
    a = build()
    for i, (bm, key, solid, grp) in enumerate(a.parts):
        for f in bm.faces if solid is not None else ():
            c = f.calc_center_median()
            if max(f.normal.dot(v.co - c) for v in bm.verts) > 1e-4:
                print("D107_FLIPPED", i, key, grp, tuple(round(v, 2) for v in c))
                break
    loose = loose_parts(a)
    print("D107_GAPS_OK" if not loose else f"D107_GAPS_BAD {len(loose)}")
    for row in loose[:20]:
        print("D107_LOOSE", *row)
    obj = a.build(col)
    if not os.environ.get("D107_NOCULL"):
        cull(obj, a)
    st = a.stats
    cop = st["coplanar"] if isinstance(st["coplanar"], int) else len(st["coplanar"])
    print(f"D107_BOSS tris {st['tris']} parts {st['parts']} flipped {st['flipped']} coplanar {cop} "
          f"budget {'OK' if st['tris'] <= BUDGET else 'OVER'}")
    if cop and not isinstance(st["coplanar"], int):
        import re
        for line in st["coplanar"][:30]:
            m = re.search(r"детали (\d+)/(\d+)", line)
            p, q = a.parts[int(m.group(1))], a.parts[int(m.group(2))]
            print("D107_COPLANAR", p[1], p[3], "/", q[1], q[3], line[:90])
    if os.environ.get("D107_TRIS"):
        from collections import Counter
        keys, by_key, by_grp = list(a.colors), Counter(), Counter()
        for t in obj.data.loop_triangles:
            by_key[keys[obj.data.polygons[t.polygon_index].material_index]] += 1
            by_grp[a.face_groups[t.polygon_index]] += 1
        print("D107_TRIS_KEYS", by_key.most_common())
        print("D107_TRIS_GROUPS", by_grp.most_common())
    lo, hi = S.bounds(obj)
    print(f"D107_BOSS size {tuple(round(v, 2) for v in (hi - lo))}")
    if os.environ.get("D107_CHECK"):
        return
    for i, key in enumerate(a.colors):  # фонари и глаза светятся (в игре — карта свечения)
        if key in GLOW:
            nt = a.materials[i].node_tree
            next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 0.6
    prev = S.Preview(col)
    if os.environ.get("D107_SIL"):
        black = bpy.data.materials.new("Sil")
        black.use_nodes = True
        nt = black.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0, 0, 0, 1)
        nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = black
        bpy.data.objects["Floor"].hide_render = True
        bg = next(nd for nd in bpy.context.scene.world.node_tree.nodes if nd.type == "BACKGROUND")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (1, 1, 1, 1), 1.0
        c, size = (lo + hi) / 2, max(hi - lo)
        for name, ang in (("sil_front", 0), ("sil_side", -90), ("sil_back", 180)):
            obj.rotation_euler = (0, 0, math.radians(ang))
            prev.shot(os.path.join(OUT, f"{name}.png"), (0, -2.2 * size, c.z), (0, 0, c.z), 60, (700, 700))
        return
    views(prev, obj, OUT)
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump({"tris": st["tris"], "parts": st["parts"], "stern": STERN, "pose": POSE}, f)


if __name__ == "__main__":
    main()
