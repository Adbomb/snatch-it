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
FRAME = ((-27, 20), (25, 34), (27, -20), (-25, -34))  # оправа камня: косой квадрат, как на листе
# щиток предплечья: вдоль руки от локтя, поперёк (+ — тыльная сторона локтя), высота над осью руки
GUARD = (((2, -53, 18), (-16, -26, 40), (-35, 5, 50), (-10, 34, 40)), ((34, -52, 12), (24, -14, 52), (18, 22, 64), (28, 54, 42)),
         ((68, -45, 10), (68, -14, 43), (68, 10, 54), (70, 28, 42)), ((108, -58, 18), (133, -24, 43), (127, 8, 46), (118, 32, 34)))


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
    tube(a, "fur", [p + Vector((s * 6, 0, -72)), at(-0.05), at(0.32), at(0.62), at(0.86), at(1.02)], [(17, 21), (30, 38), (35, 42), (40, 45), (39, 44), (25, 27)], (1, 0, 0), 7)
    q = at(0.7)  # ремень с пряжкой
    d = (at(0.82) - at(0.58)).normalized()
    tube(a, "leather", [q - d * 9, q - d * 8, q + d * 8, q + d * 9], [(32, 37), (43, 48.5), (42, 47), (32, 37)], (1, 0, 0), 7)
    c = q + Vector((s * 15, -43, 0))
    setting(a, "goldH", c, (s * 0.38, -1, 0), [(9, 10), (9, -10), (-9, -10), (-9, 10)], 4, sink=5, inner=0.5, field="leather")
    for k, x, y, long in ((0.46, 24, -33, 34), (0.5, 38, 4, 36), (0.48, 18, 38, 34)):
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
    tube(a, "fur", [at(-32), at(-16), at(8), at(30)], [15, 35, 41, 33], b, 7, caps=(True, False))
    tube(a, "steelD", [at(27), at(long * 0.6), at(long - 6)], [33, 31, 25], b, 7, caps=(False, True))
    for m, r in ((24, 37), (long - 26, 31.5)):
        tube(a, "goldH", [at(m), at(m + 1.5), at(m + 13), at(m + 15)], [r - 6, r, r - 0.5, r - 6], b, 7, caps=(False, False))
    sh = Shell([[at(*q) for q in row] for row in GUARD], at(40))
    sh.fill(a, "steel", at(42, 4, 8))
    rim = [(0, v) for v in range(4)] + [(1, 3), (2, 3)] + [(3, v) for v in (3, 2, 1, 0)] + [(2, 0), (1, 0)]
    edging(a, "goldH", [sh.up(*q, 0) for q in rim], [sh.normal(*q) for q in rim], 14, 5.5, closed=True, inward=at(42, 4, 50), sink=5, slim=True)
    k = 1 if t == "L" else -1
    c, n = at(20, 2, 55), (o * 1.0 - b * 0.12 - d * 0.15).normalized()
    setting(a, "goldH", c, n, [(x * k, y) for x, y in FRAME], 8, sink=12, inner=0.7, up=tuple(-d))
    gem(a, "gemS", c + n * 1.5, n, [(x * k * 0.76, y * 0.76) for x, y in FRAME], 15, up=tuple(-d))
    p = sh.up(2.5, 1.4, 0)
    gem(a, "goldH", p, sh.normal(2.5, 1.4), [(0, 16), (9, 0), (0, -16), (-9, 0)], 5, up=tuple(-d))
    n = (-d * 0.35 + (Vector(RIG["ArmUpper" + t][1]) - e).normalized() * -0.35 + Vector((s * 0.1, 0.9, 0.1))).normalized()
    gem(a, "steel", e + n * 30, n, [(x * 1.32, y * 1.25) for x, y in HEX], 23)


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
    H(a, "steelD", [(198, 1608, 876), (228, 1610, 876), (198, 1648, 876), (228, 1646, 876), (240, 1551, 904), (242, 1643, 904), (237, 1548, 924), (239, 1645, 924), (202, 1550, 924), (202, 1643, 924),
                    (200, 1568, 890), (234, 1570, 886)])
    finger(a, [(212, 1590, 884), (190, 1560, 886), (176, 1543, 906)], [12, 12, 10], [11, 11, 9], (0.6, 0.6, 0.4), [(178, 1546, 902), (169, 1537, 924), (172, 1531, 948)], 10.6)
    for i, c in enumerate((1561, 1584, 1607, 1630)):
        k = (0.96, 1.06, 1.03, 0.9)[i]
        a.group = "FingersL"
        m = (0, 5, 9, 11)[i]  # пальцы веером: спереди видно не один коготь
        line = [(219, c, 911), (238 + m * 0.6, c - 2, 914 + 25 * k), (229 + m, c - 5, 914 + 49 * k)]
        finger(a, line, [11, 11.6, 10.4], [11, 12.5, 10.5], (0, 1, 0), [(231 + m, c - 4, 914 + 45 * k), (217 + m, c - 7, 914 + 67 * k), (190 + m * 1.6, c - 12, 914 + 86 * k)], 11.4)

        if i == 0:
            gem(a, "goldH", (243, c - 1.5, 938), (1, -0.25, -0.1), [(8, 8), (8, -8), (-8, -8), (-8, 8)], 5, table=0.7, deep=8)
            gem(a, "gem", (248, c - 2.5, 938), (1, -0.25, -0.1), [(0, 7), (6, 0), (0, -7), (-6, 0)], 5, deep=1)
        a.group = "HandL"
        gem(a, "goldH", (237, c, 908), (0.92, -0.1, -0.35), [(0, 11), (10, 0), (0, -11), (-10, 0)], 14)


def arms(a):
    for t, s in (("L", 1), ("R", -1)):
        upper(a, t, s)
        lower(a, t, s)
    fist(a)
    claw(a)


PARTS = (arms,)
