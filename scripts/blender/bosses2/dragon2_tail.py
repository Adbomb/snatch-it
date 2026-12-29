"""Дракон (босс 10, D142): хвост из восьми колец чешуи и огненная булава на конце. В игре нет.

Лист: сверху тёмно-лиловые плиты с золотым шипом, по бокам красные плиты, низ — золотые; каждое кольцо нависает над следующим, поэтому
сгиб между подвижными частями закрыт. Булава: красный гранёный ком, вокруг шипы, назад — большой огненный клинок.
Зависит от: dragon2_forms.py.
"""

import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dragon2_forms import M, SIDES, Limb, ball, grad, lerp, ring, scale, thorn  # noqa: E402

# столбец, строка, полуширина, полувысота
PATH = ((1700, 838, 64, 52), (1727, 870, 58, 47), (1753, 896, 52, 42), (1780, 919, 46, 38), (1807, 939, 41, 34), (1834, 957, 36, 30), (1861, 971, 32, 27), (1888, 982, 28, 24), (1916, 989, 25, 22))
GROUPS = ("Tail1", "Tail1", "Tail2", "Tail2", "Tail3", "Tail3", "Tail4", "Tail4")


def path():
    pts = [Vector((0, c, r)) for c, r, _, _ in PATH]
    out = []
    for i, (_, _, w, h) in enumerate(PATH):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        out.append((pts[i], d, Vector((0, d.z, -d.y)), w, h))
    return Limb(out)


TAIL = path()


def tail(a):
    for i, name in enumerate(GROUPS):
        a.group = name
        k = PATH[i + 1][2] / 50  # чем дальше, тем мельче плиты
        if i % 2 == 0:
            ball(a, "body", tuple(TAIL.rings[i][0]), PATH[i][3] * 0.9, squash=(PATH[i][2] / PATH[i][3], 1, 1), both=True)
        TAIL.core(a, "body", i, i + 1, both=True, fat=0.94)
        u0, u1 = i - 0.08, i + 1.16
        scale(a, "scale", TAIL, ((u0, 0), (u0, 0.92), (u1 - 0.04, 1.0), (u1 + 0.04, 0)), 1.0, 4.0 + 8.0 * k, both=True, ridge=3.0 * k)
        spike(a, i, k)
        M(a, "plate", [TAIL.up(u, v, h) for u, h in ((u0, 0.5), (u1 - 0.1, 3 + 6 * k), (u1, 6 * k - 2)) for v in (3.12, 3.5, 4)] + [TAIL.up(u, 3.3, -6) for u in (u0, u1 - 0.1)])
        grad(a, tuple(TAIL.at(u0, 4)), tuple(TAIL.at(u1, 4)))
        for _, s in SIDES:
            scale(a, "scale", TAIL, ((u0, 0.86), (u0, 2.2), (u1 + 0.02, 2.26), (u1 - 0.06, 0.94)), 0.5, 3.0 + 7.0 * k, s)
            scale(a, "plateD", TAIL, ((u0, 2.12), (u0, 3.2), (u1 - 0.02, 3.24), (u1 + 0.06, 2.18)), 0.5, 2.5 + 5.5 * k, s)


def spike(a, i, k):
    """Шип: гранёная пирамида, остриё назад и вверх."""
    z = 4 + 8 * k
    p, q = Vector(TAIL.up(i + 0.12, 0, z * 0.4)), Vector(TAIL.up(i + 0.95, 0, z + 1))
    m, n = Vector(TAIL.up(i + 0.66, 0, z * 0.8)), TAIL.normal(i + 0.6, 0)
    d, f = (q - p).normalized(), 0.62 + 0.38 * k
    tip = q + d * 17 * f + n * 15 * f
    M(a, "horn", [tuple(p), (20 * f, *m.yz), tuple(q + d * 3), tuple(tip), (17.5 * f, *(m - n * 8).yz), tuple(q - n * 9)])
    grad(a, tuple(p), tuple(tip))


def club(a):
    a.group = "Club"
    x = (1, 0, 0)
    ball(a, "body", (0, 1918, 989.5), 21, both=True)
    for (c0, r0, w0, h0), (c1, r1, w1, h1), key in (((1914, 989, 25, 22), (1940, 989, 32, 28), "scale"), ((1938, 989, 34, 30), (1962, 989, 27, 23), "scaleL"), ((1960, 989, 24, 20), (1978, 989, 14, 12), "scale")):
        M(a, key, [tuple(Vector(p)) for q in ((c0, r0, w0, h0), (c1, r1, w1, h1)) for p in ring((0, q[0], q[1]), (0, 1, 0), q[2], q[3], x)])
        grad(a, (0, c0, r0), (0, c1, r1))
    M(a, "flare", [*ring((0, 1950, 989), (0, 1, 0), 24, 13, x, False), *ring((0, 1978, 989), (0, 1, 0), 21, 17, x, False), (0, 2022, 989)])  # клинок
    grad(a, (0, 1958, 989), (0, 2022, 989))
    for p, tip, w in (((0, 1944, 966), (0, 1964, 930), 14.5), ((0, 1917, 970), (0, 1924, 950), 9), ((0, 1964, 973), (0, 1983, 957), 9), ((0, 1934, 1010), (0, 1937, 1043), 13), ((0, 1956, 1005), (0, 1977, 1033), 12.5)):
        thorn(a, "horn", p, tip, w, w, 1, x, 6, both=True)
    for _, s in SIDES:
        for p, tip, w in (((27, 1938, 983), (60, 1950, 972), 13), ((22, 1954, 1000), (48, 1976, 1016), 12)):
            thorn(a, "horn", p, tip, w, w, s, (0, 0, 1), 8)


PARTS = (tail, club)
