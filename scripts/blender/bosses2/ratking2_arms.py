"""Крысиный король (босс 3 King Squeak, D142 п. 8): руки. В игре нет.

По листу владельца: плечо в шерсти с кожаным ремнём, локоть — шар шерсти со стальной пирамидой сзади, предплечье в тёмной стали с золотыми
обручами, на нём щиток с золотым кантом и зелёным камнем. Правая кисть сжимает посох, левая — полураскрытая лапа с золотыми когтями и перстнем.
Локоть и запястье — шар внутри рукава: при сгибе дыр нет. Завитки со щитков убраны: на их месте ромб.
Зависит от: ratking2_forms.py, ratking2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratking2_forms import H, RIG, Shell, edging, gem, lock, setting, stud, sweep, tint, tube  # noqa: E402
from ratking2_staff import ax  # noqa: E402

HEX = [(0, 27), (23, 13), (23, -13), (0, -27), (-23, -13), (-23, 13)]
# щиток предплечья: вдоль руки от локтя, поперёк (+ — тыльная сторона локтя), высота над осью руки
GUARD = (((-12, -38, 20), (-36, -10, 42), (-37, 24, 52), (-8, 56, 38)), ((28, -46, 14), (18, -12, 52), (14, 24, 66), (28, 60, 44)),
         ((70, -46, 12), (66, -14, 46), (66, 20, 60), (70, 52, 40)), ((106, -42, 16), (120, -16, 38), (122, 14, 45), (98, 40, 34)))


def frame(t):
    """Ось предплечья: локоть, запястье, вдоль, поперёк (к локтевой стороне), наружу."""
    e, w = Vector(RIG["ArmLower" + t][1]), Vector(RIG["Hand" + t][1])
    d = (w - e).normalized()
    o = Vector((0.94, -0.34, 0)) if t == "L" else Vector((-0.92, 0.1, -0.36))
    o = (o - d * o.dot(d)).normalized()
    b = Vector((0, 1, 0)) if t == "L" else Vector((0, 0, -1))
    b = (b - d * b.dot(d) - o * b.dot(o)).normalized()
    return e, w, d, b, o


def upper(a, t, s):
    a.group = "ArmUpper" + t
    p, e = Vector(RIG["ArmUpper" + t][1]), Vector(RIG["ArmLower" + t][1])

    def at(k):  # плечо чуть выгнуто наружу и назад
        return p.lerp(e, k) + Vector((s * 6, 5, 0)) * math.sin(max(0, min(1, k)) * math.pi)
    tube(a, "fur", [p + Vector((s * 6, 0, -72)), at(-0.05), at(0.32), at(0.62), at(0.86), at(1.02)], [(17, 21), (30, 38), (36, 43), (35, 41), (28, 32), (17, 19)], (1, 0, 0), 7)
    q = at(0.7)  # ремень с пряжкой
    d = (at(0.82) - at(0.58)).normalized()
    tube(a, "leather", [q - d * 9, q - d * 8, q + d * 8, q + d * 9], [(27, 31), (36.5, 42), (35, 40), (26, 30)], (1, 0, 0), 7)
    c = q + Vector((s * 13, -37, 0))
    setting(a, "goldH", c, (s * 0.38, -1, 0), [(9, 10), (9, -10), (-9, -10), (-9, 10)], 4, sink=5, inner=0.5, field="leather")
    for k, x, y, long in ((0.36, 26, -34, 40), (0.42, 38, 4, 42), (0.38, 20, 40, 40)):
        r = at(k) + Vector((s * x, y, 0))
        n = Vector((s * x, y * 0.8, 0)).normalized()
        lock(a, "fur", r, r + Vector((s * 3, 3, long)) + n * 5, n, 27, 7)


def lower(a, t, s):
    """Предплечье: шар локтя, стальной рукав, два обруча, щиток с камнем, пирамида на локте."""
    a.group = "ArmLower" + t
    e, w, d, b, o = frame(t)
    long = (w - e).length

    def at(m, x=0.0, h=0.0):
        return e + d * m + b * x + o * h
    tube(a, "fur", [at(-27), at(-14), at(8), at(30)], [13, 28, 34, 31], b, 7, caps=(True, False))
    tube(a, "steelD", [at(27), at(long * 0.6), at(long - 6)], [33, 31, 25], b, 7, caps=(False, True))
    for m, r in ((24, 37), (long - 26, 31.5)):
        tube(a, "goldH", [at(m), at(m + 1.5), at(m + 13), at(m + 15)], [r - 6, r, r - 0.5, r - 6], b, 7, caps=(False, False))
    sh = Shell([[at(*q) for q in row] for row in GUARD], at(40))
    sh.fill(a, "steel", at(42, 4, 8))
    rim = [(0, v) for v in range(4)] + [(1, 3), (2, 3)] + [(3, v) for v in (3, 2, 1, 0)] + [(2, 0), (1, 0)]
    edging(a, "goldH", [sh.up(*q, 0) for q in rim], [sh.normal(*q) for q in rim], 14, 5.5, closed=True, inward=at(42, 4, 50), sink=5, slim=True)
    c, n = at(16, 8, 59), (o * 1.0 + b * 0.05 - d * 0.2).normalized()
    setting(a, "goldH", c, n, [(x * 1.14, y * 1.14) for x, y in HEX], 8, sink=13, inner=0.7, up=tuple(-d))
    gem(a, "gemS", c + n * 1.5, n, [(x * 0.8, y * 0.82) for x, y in HEX], 12, up=tuple(-d))
    p = sh.up(2.35, 1.35, 0)
    gem(a, "goldH", p, sh.normal(2.35, 1.35), [(0, 15), (8, 0), (0, -15), (-8, 0)], 5, up=tuple(-d))
    n = (-d * 0.35 + (Vector(RIG["ArmUpper" + t][1]) - e).normalized() * -0.35 + Vector((s * 0.1, 0.9, 0.1))).normalized()
    gem(a, "steel", e + n * 23, n, [(x * 1.32, y * 1.25) for x, y in HEX], 23)


def finger(a, pts, wide, high, side, claw, r):
    """Палец: стальной, с ребром по спинке; коготь — золотой конус claw = (начало, [изгиб], остриё)."""
    sweep(a, "steelD", pts, wide, high, side, 6, caps=(False, True))
    m = len(claw) - 1
    sweep(a, "gold", claw, [r * (1 - 0.2 * i) for i in range(m)] + [0], [r * (1 - 0.2 * i) for i in range(m)] + [0], side, 5, caps=(False, False), sharp=True)


def fist(a):
    """Правая кисть: ладонь снаружи посоха, четыре пальца спереди навстречу большому; пальцы — сталь, когти золотые."""
    a.group = "HandR"
    H(a, "steel", [(-248, 1482, 748), (-219, 1482, 750), (-248, 1482, 792), (-219, 1482, 790), (-270, 1440, 726), (-273, 1412, 724), (-270, 1440, 805), (-273, 1412, 803), (-257, 1405, 727),
                    (-257, 1405, 801), (-226, 1448, 730), (-226, 1448, 800)])
    for i, r in enumerate((729, 750, 771, 791.5)):
        c = ax(r)
        k = (1.0, 1.05, 1.02, 0.94)[i]
        line = [c + Vector((x * k, y * k, z)) for x, y, z in ((-27, -6, 0), (-19, -25, -1), (5, -28, 1))]
        finger(a, line, [9.6, 10, 9.2], [8, 9, 8], (0, 0, 1), [c + Vector(q) for q in ((0, -29, 1), (19, -25, 2), (36, -8, 6))], 10.4)
        q = c + Vector((-25 * k, -19 * k, 0))
        n = Vector((-0.75, -0.65, -0.1)).normalized()
        gem(a, "goldH", q, n, [(0, 7), (6, 0), (0, -7), (-6, 0)], 11)
    finger(a, [(-224, 1466, 752), (-206, 1446, 732), (-206, 1418, 716)], [10, 11, 9], [9, 10, 8], (0, 0.3, 1), [(-206, 1426, 719), (-212, 1402, 712), (-240, 1386, 713)], 9.6)


def claw(a):
    """Левая кисть: полураскрытая лапа, пальцы вниз и чуть к телу, на первом — перстень."""
    a.group = "HandL"
    H(a, "steelD", [(203, 1612, 878), (225, 1614, 878), (203, 1645, 878), (225, 1643, 878), (232, 1553, 906), (234, 1640, 906), (230, 1550, 922), (232, 1642, 922), (208, 1554, 922), (208, 1640, 922),
                    (206, 1572, 890), (228, 1574, 888)])
    finger(a, [(210, 1584, 890), (208, 1556, 900), (198, 1537, 920)], [10, 11, 9], [9, 10, 8], (0.6, 0.6, 0.4), [(201, 1541, 914), (190, 1532, 936), (173, 1531, 962)], 10)
    for i, c in enumerate((1561, 1584, 1607, 1630)):
        k = (0.96, 1.06, 1.03, 0.9)[i]
        a.group = "FingersL"
        line = [(221, c, 914), (233, c - 2, 914 + 25 * k), (226, c - 5, 914 + 50 * k)]
        finger(a, line, [10.2, 11, 9.4], [9, 10, 8], (0, 1, 0), [(228, c - 4, 914 + 46 * k), (214, c - 7, 914 + 68 * k), (190, c - 12, 914 + 90 * k)], 10)

        if i == 0:
            gem(a, "goldH", (237, c - 1.5, 938), (1, -0.25, -0.1), [(8, 8), (8, -8), (-8, -8), (-8, 8)], 5, table=0.7, deep=8)
            gem(a, "gem", (242, c - 2.5, 938), (1, -0.25, -0.1), [(0, 7), (6, 0), (0, -7), (-6, 0)], 5, deep=1)
        a.group = "HandL"
        gem(a, "goldH", (230, c, 909), (0.92, -0.1, -0.35), [(0, 9), (8, 0), (0, -9), (-8, 0)], 13)


def arms(a):
    for t, s in (("L", 1), ("R", -1)):
        upper(a, t, s)
        lower(a, t, s)
    fist(a)
    claw(a)


PARTS = (arms,)
