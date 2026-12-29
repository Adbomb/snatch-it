"""Крысиный король (босс 3 King Squeak, D142 п. 8): хвост. В игре нет.

По листу владельца: голый розовый хвост члениками, лежит на земле дугой к левому боку короля; четыре золотых кольца, последнее с шипами.
Узор колец заменён ромбами и камнями. Три части, стыки спрятаны под кольцами.
Зависит от: ratking2_forms.py, ratking2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratking2_forms import gem, spline, tube  # noqa: E402

#       середина хвоста и радиус
PATH = ((0, 1688, 920, 35), (0, 1713, 985, 33.5), (0, 1744, 1052, 31), (4, 1775, 1118, 28.5), (22, 1826, 1168, 26), (62, 1893, 1196, 23), (118, 1944, 1210, 20.5), (170, 1940, 1218, 18), (208, 1896, 1222, 15.5),
        (244, 1838, 1226, 12.5), (284, 1778, 1232, 7.5), (312, 1742, 1236, 3))
CUTS = (0.0, 1.0, 2.0, 3.0, 3.75, 4.5, 5.25, 6.0, 6.75, 7.5, 8.5, 9.9)  # членики
JOINTS = (3.0, 6.0)  # где кончаются первая и вторая части


def at(t):
    p = spline([q[:3] for q in PATH], t)
    i = min(int(t), len(PATH) - 2)
    return p, PATH[i][3] + (PATH[i + 1][3] - PATH[i][3]) * (t - i)


def piece(a, name, t0, t1, tip=False):
    a.group = name
    pts, rad = [], []
    if t0:
        p, r = at(t0 - 0.2)
        pts.append(p)
        rad.append(r * 0.72)
    row = [t for t in CUTS if t0 <= t <= t1]
    for u, v in zip(row, row[1:]):  # членик: от узкого начала к широкому краю
        for t, k in ((u + 0.03, 0.93), (v - 0.03, 1.03)):
            p, r = at(t)
            pts.append(p)
            rad.append(r * k)
    p, r = at(t1 + 0.12) if not tip else (None, 0)
    if p:
        pts.append(p)
        rad.append(r * 0.7)
    tube(a, "tail", pts, rad, (0, 0, 1), 7, tip=Vector(PATH[-1][:3]) if tip else None)


def ring(a, t, wide, spikes=0):
    """Золотое кольцо поперёк хвоста: три грани; ромбы вокруг через один — золото и камень, или шипы."""
    (p, r), (q, _), (m, _) = at(t), at(t + 0.05), at(t - 0.05)
    d = (q - m).normalized()
    tube(a, "goldH", [p - d * wide, p - d * wide * 0.72, p + d * wide * 0.72, p + d * wide], [r, r + 5, r + 5, r], (0, 0, 1), 7, caps=(False, False))
    u = Vector((0, 0, 1))
    u = (u - d * u.dot(d)).normalized()
    v = d.cross(u)
    n = spikes or 7
    for j in range(n):
        g = math.tau * (j + (0 if spikes else 1)) / n
        o = u * math.sin(g) + v * math.cos(g)
        c = p + o * ((r + 5) * math.cos(math.pi / 7) if not spikes else r + 1)
        if spikes:
            gem(a, "goldH", c, o, [(0, 7.5), (6.5, 0), (0, -7.5), (-6.5, 0)], 19, deep=3, up=tuple(d))
        elif c.z < 1226 and o.dot(Vector((0.1, 0.5, -0.4))) > -0.35:
            w = min(wide * 0.44, r * 0.3)
            gem(a, "goldD" if j % 2 else "gem", c, o, [(0, w * 1.15), (w, 0), (0, -w * 1.15), (-w, 0)], 3.5, deep=2, up=tuple(d))


def tail(a):
    piece(a, "Tail1", 0.0, JOINTS[0])
    ring(a, 1.2, 15)
    ring(a, 2.72, 16)
    piece(a, "Tail2", JOINTS[0], JOINTS[1])
    piece(a, "Tail3", JOINTS[1], CUTS[-1], tip=True)
    a.group = "Tail2"
    ring(a, 5.72, 13)
    a.group = "Tail3"
    ring(a, 8.0, 10)
    ring(a, 9.05, 8, 6)


PARTS = (tail,)
