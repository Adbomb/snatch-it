"""Барахольщик (босс 2, D142): правая механическая рука — рукав, медный короб, локоть-барабан, железный кожух с шестернями, кисть.

ArmUpperR: гранёный шар рукава вокруг плеча, медный короб с обручем, под ним барабан локтя: диски и вал с латунными кольцами (ось —
поперёк руки, через точку локтя: кожух ходит вокруг него, дыры нет). ArmLowerR: кожух — щека, лицевая плита и задняя полоса одной
деталью, внутри тёмный механизм с проушинами и штоками, два обруча, шип, малая шестерня. GearArm: большая шестерня, ось — ARM.e через
точку RIG. HandR: кожаный шар запястья, ладонь, плита с двумя шипами, большой палец. Fingers: четыре пальца, к мизинцу согнуты сильнее,
корни спрятаны в ладони; в кулак — поворот вокруг HAND.f на FIST_TURN градусов.
Краски: forged — общее железо и поверх чёткая стёртая кромка, холодный отсвет снизу, рисованные канавки, заклёпки и кольца вала.
Сделано крупнее листа: рука на 8–10 %, кисть на 12–15 %.
Зависит от: boss_parts2.py, brute2_forms.py, brute2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import H, V, basis, recolour  # noqa: E402
from brute2_forms import RIG, solid  # noqa: E402
import brute2_paint as paint  # noqa: E402
from brute2_paint import HAND as MANNER, KP, METAL  # noqa: E402


class Frame:
    """Оси звена: d — вниз по звену, e — наружу (куда смотрят щека кожуха и тыл кисти), f — вперёд (к большому пальцу).
    Вызов (a, b, z) — точка листа: a вдоль e, b вдоль f, z вдоль d."""

    def __init__(self, o, end, yaw):
        self.o, self.d = Vector(o), (Vector(end) - Vector(o)).normalized()
        k = math.radians(yaw)
        e = Vector((-math.cos(k), -math.sin(k), 0))
        self.e = (e - self.d * e.dot(self.d)).normalized()
        f = Vector((math.sin(k), -math.cos(k), 0))
        self.f = (f - self.d * f.dot(self.d) - self.e * f.dot(self.e)).normalized()

    def __call__(self, a, b, z):
        return tuple(self.o + self.e * a + self.f * b + self.d * z)


def rig(name):
    return Vector(RIG[name][1])


def lean(b):
    """Кисть скошена: сторона мизинца ниже стороны большого пальца."""
    return 0.2 * (54 - b)


UP = Frame(rig("ArmUpperR"), rig("ArmLowerR"), 0)
ARM = Frame(rig("ArmLowerR"), rig("HandR"), 30)
HAND = Frame(rig("HandR"), rig("Fingers"), 34)
ELBOW = Frame(rig("ArmLowerR"), rig("ArmLowerR") + UP.d, 0)
KNUCKLE = Frame(rig("Fingers"), rig("Fingers") + HAND.d, 34)
FIST_TURN = 116
BOX = Frame((-180, 1600, 766), Vector((-180, 1600, 766)) + UP.d, 0)
GEAR2 = ARM(68, -9, 104)  # середина малой шестерни
EYES = (ARM(7, 47, 62), 0.3), (ARM(-1, 46, 76), 0.75)  # проушины механизма в окне кожуха: место, наклон

# рисунок без граней: канавки кольцом (точка на оси, ось, внутренний и внешний радиус) и заклёпки (точка, нормаль, радиус)
GROOVES = {"r_gear": ((rig("GearArm"), ARM.e, 17, 21.5), (GEAR2, ARM.e, 13, 17)), "r_band": tuple((p, ARM.f, 0, 4) for p, _ in EYES),
           "r_hub": ((rig("GearArm"), ARM.e, 0, 4.5), (GEAR2, ARM.e, 0, 3.8)),
           "r_drum": ((ELBOW.o, ELBOW.e, 0, 8), (ELBOW.o, ELBOW.e, 15, 19))}
BOLTS = {"r_box": ((BOX(-28, 63, -20), BOX.f, 5.5), (BOX(10, 63, -4), BOX.f, 5.5)),
         "r_case": ((ARM(47, 51, 15), ARM.f, 4.2), (ARM(62, -14, -10), ARM.e, 4.2), (ARM(62, -40, 84), ARM.e, 4.2)),
         "r_band": ((ARM(-5, 54, 37), ARM.f, 6), (ARM(-7, 56, 100), ARM.f, 6), (ARM(4, -55, 64), -ARM.f, 5.5), (ARM(46, -55, 111), -ARM.f, 5.5)),
         "r_plate": tuple((HAND(50.5, y, z + lean(y)), HAND.e, 3.6) for y, z in ((42, 5), (41, 48), (-43, 10)))}
SHAFT = (19, 25), (6, 13), (-11, -3), (-31, -25)  # тёмные промежутки вала локтя вдоль оси


PLATES = ("r_case", "r_band", "r_plate", "r_hand")  # железные пластины: кромка — общая paint.iron_trim


def forged(mat, key):
    """Железо по общим правилам, поверх — чёткая стёртая кромка со всех сторон, холодный отсвет неба снизу и сбоку, канавки, заклёпки."""
    o = MANNER[key]
    paint.hand_metal(mat, *METAL[key], o)
    q = paint.Brush(mat)
    col = q.bsdf.inputs["Base Color"].links[0].from_socket
    col = q.mix(q.times(q.smooth(q.facing(0.75, 0.15, -0.6), 0.15, 0.95), o.get("cool", 0.55)), col, "1F1F2A")

    def polar(p, axis):
        """Место на плоскости поперёк оси: вектор, радиус, высота над плоскостью, грань смотрит вдоль оси."""
        n = Vector((axis.x, axis.y, -axis.z))
        d = q.vec("SUBTRACT", q.at, tuple(V(*p)))
        h = q.vec("DOT_PRODUCT", d, tuple(n))
        d = q.vec("SUBTRACT", d, q.vec("SCALE", tuple(n), scale=h))
        return d, q.vec("LENGTH", d), h, q.vec("DOT_PRODUCT", q.n, tuple(n))

    def between(x, a, b, soft=0.5):
        return q.times(q.smooth(x, (a - soft) * KP, (a + soft) * KP), q.smooth(x, (b + soft) * KP, (b - soft) * KP))

    raw, sun = q.edge(o.get("rim", 0.03))
    worn = q.add(0.35, q.times(q.smooth(q.noise(4.0, move=31, detail=1.0), 0.36, 0.5), 0.65))
    line = q.times(q.times(q.smooth(raw, 0.045, 0.09), q.smooth(q.ao(0.06), 0.78, 0.94)), q.times(worn, q.add(0.25, q.times(sun, 0.75))))
    col = paint.iron_trim(q, col) if key in PLATES else q.mix(q.times(line, o.get("crisp", 0.9)), col, o["edge"])
    for a, b in SHAFT if key == "r_drum" else ():
        col = q.mix(q.times(between(polar(ELBOW.o, ELBOW.e)[2], a, b), 0.94), col, q.mix(q.smooth(q.facing(-0.2, -0.6, 0.75), 0.2, 0.95), "0B0C10", "2E3744"))
    for p, axis, r0, r1 in GROOVES.get(key, ()):
        _, r, h, face = polar(p, axis)
        face = q.times(q.smooth(q.math("ABSOLUTE", face), 0.8, 0.95), between(h, -52, 52))  # не дальше своей детали
        col = q.mix(q.times(q.times(between(r, r1, r1 + 1.6), face), 0.6 if r0 else 0.15), col, o["edge"])
        col = q.mix(q.times(q.times(between(r, r0 or -9, r1), face), 0.95), col, "120A07")
    for p, n, size in BOLTS.get(key, ()):
        d, r, h, face = polar(p, n)
        face = q.times(q.smooth(face, 0.8, 0.95), between(h, -5, 5))
        light = q.vec("DOT_PRODUCT", d, tuple(Vector((-0.45, -0.4, 0.8)) / (size * KP)))  # −1 — низ шляпки, 1 — верх
        col = q.mix(q.times(q.times(between(r, -9, size + 1.8), face), 0.9), col, "160B07")
        head = q.mix(q.smooth(light, -0.6, 0.3), "2E170D", q.mix(q.smooth(light, 0.35, 0.8), "7E4628", "D8A47A"))
        col = q.mix(q.times(between(r, -9, size), face), col, head)
    for sock in ("Base Color", "Emission Color"):
        q.put(q.bsdf.inputs[sock], col)


IRON = ("7E4122", "3D2013", "6C4028")
paint.add(cloth={"r_cuff": ("35241B", "120B08", "5A3F2E", None, 0.2, 0.1)},
          metal={"r_box": METAL["b_box"], "r_case": ("7A512E", "22130A", "CCA87C", 0.6, IRON),
                 "r_band": ("664028", "1B0F09", "BC9A7C", 0.7, IRON), "r_plate": ("784F2E", "22130A", "CEAC88", 0.6, IRON),
                 "r_hand": ("68412C", "190D08", "B49079", 0.7, ("7E3C1E", "3A1A0D", "6A3620")), "r_core": ("4A2A19", "140B07", "744A2E", 0.6, ("6E381A", "2E170C", "5C3420")),
                 "r_rod": ("965028", "381A0D", "D28E52", 0.2, ("6E3518", "381A0C", "8A4722")), "r_gear": ("864C25", "261108", "CC965A", 0.45, ("6E361A", "32170B", "653619")),
                 "r_drum": ("925026", "2A1308", "E8A862", 0.25, ("6A341A", "34190C", "6E3C1E")), "r_steel": ("54504C", "1C1A19", "A09A92", 0.3, ("5A3A26", "2C1D14", "46382C")),
                 "r_hub": ("8E877C", "2C2826", "DCD6CC", 0.2, ("66422A", "33231A", "54463A"))},
          hand={"r_box": MANNER["b_box"],
                "r_cuff": {"edge": "7E5A40", "wear": 0.45, "fall": 0.3, "wrinkle": 0.6, "crease": 0.3, "pleat": (0.4, 0.4, 7.0)},
                "r_case": {"edge": "F2EAE0", "rim": 0.042, "wear": 0.45, "shine": 0.35, "fall": 0.7, "lift": 0.25, "side": 0.72, "chip": 0.7, "peel": 0.6, "grime": 0.8,
                           "thick": 0.6, "scratch": 0.2},
                "r_band": {"edge": "ECE6DE", "rim": 0.042, "wear": 0.45, "shine": 0.35, "fall": 0.6, "chip": 0.7, "peel": 0.8, "grime": 0.7, "thick": 0.58,
                           "scratch": 0.3},
                "r_plate": {"edge": "F2ECE2", "rim": 0.044, "wear": 0.5, "shine": 0.4, "fall": 0.7, "chip": 0.8, "peel": 0.6, "grime": 0.7, "under": 0.25,
                            "thick": 0.6, "scratch": 0.35},
                "r_hand": {"edge": "E8DACA", "rim": 0.038, "wear": 0.4, "shine": 0.2, "vary": 0.6, "brush": 0.08, "fall": 0.8, "lift": 0.12,
                           "chip": 0.7, "grime": 0.6, "under": 0.22,
                           "side": 0.6, "scratch": 0.0},
                "r_core": {"edge": "7A5236", "wear": 0.4, "shine": 0.0, "chip": 0.0, "spec": 0.0},
                "r_rod": {"edge": "FFC88A", "wear": 0.9, "shine": 0.4, "chip": 0.0, "fall": 0.3, "scratch": 0.0},
                "r_gear": {"edge": "EBCB9A", "wear": 0.5, "shine": 0.3, "chip": 0.5, "grime": 0.5, "side": 0.6, "scratch": 0.2, "cool": 0.2},
                "r_drum": {"edge": "F4D29A", "wear": 0.6, "shine": 0.6, "chip": 0.0, "scratch": 0.0, "cool": 0.2},
                "r_steel": {"edge": "B8B2AA", "wear": 0.7, "shine": 0.3, "chip": 0.0},
                "r_hub": {"edge": "F4F0EA", "wear": 0.7, "shine": 0.6, "chip": 0.0, "fall": 0.8, "scratch": 0.2}},
          own={key: forged for key in ("r_box", "r_case", "r_band", "r_plate", "r_hand", "r_gear", "r_drum", "r_hub")})


def tower(a, key, rings):
    """Замкнутая деталь по сечениям сверху вниз, оба конца закрыты."""
    n, m = len(rings), len(rings[0])
    faces = [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(n - 1) for j in range(m)]
    return solid(a, key, [q for r in rings for q in r], faces + [list(range(m)), [n * m - 1 - j for j in range(m)]])


def hoop(a, key, fr, path, top, h, t, closed):
    """Обруч по точкам (a, b) вокруг звена: top(a, b) — верх, h — высота, t — толщина внутрь (уходит в тело)."""
    p = [Vector((*q, 0)) for q in path]
    n, mid, verts = len(p), sum((Vector((*q, 0)) for q in path), Vector()) / len(path), []
    for i in range(n):
        side = []
        for j in (i - 1, i):
            if closed or 0 <= j < n - 1:
                u = (p[(j + 1) % n] - p[j % n]).normalized()
                w = Vector((-u.y, u.x, 0))
                side.append(w if w.dot(mid - p[i]) > 0 else -w)
        u, w = side[0], side[-1]
        q = p[i] + (u + w) * (t / (1 + u.dot(w)))
        z = top(p[i].x, p[i].y)
        verts += [fr(x.x, x.y, y) for x, y in ((p[i], z), (p[i], z + h), (q, z + h), (q, z))]
    faces = [[4 * i + j, 4 * i + (j + 1) % 4, 4 * ((i + 1) % n) + (j + 1) % 4, 4 * ((i + 1) % n) + j] for i in range(n if closed else n - 1) for j in range(4)]
    return solid(a, key, verts, faces + ([] if closed else [[0, 1, 2, 3], [4 * n - 1 - j for j in range(4)]]))


def turned(a, key, c, axis, prof, n, turn=0.5):
    """Гранёное тело вращения по профилю (радиус, вдоль оси), торцы плоские."""
    axis, u, v = basis(axis)
    return tower(a, key, [[tuple(Vector(c) + axis * x + (u * math.cos(k) + v * math.sin(k)) * r) for k in (math.tau * (i + turn) / n for i in range(n))] for r, x in prof])


def stud(a, key, p, tip, r, n, top=0.0):
    """Заклёпка или шип: гранёный конус от точки p к tip, top — доля радиуса у вершины (0 — остриё)."""
    p, tip = Vector(p), Vector(tip)
    k, u, v = basis(tip - p)
    ring = [(u * math.cos(q) + v * math.sin(q)) * r for q in (math.tau * i / n for i in range(n))]
    H(a, key, [tuple(p - k * 2 + q) for q in ring] + ([tuple(tip + q * top) for q in ring] if top else [tuple(tip)]))
    if not top:  # у шипа грани к свету светлее
        recolour(a, len(a.parts) - 1, "b_spikeL", lambda m: m.dot(Vector((-0.45, -0.5, 0.74))) > 0.3)


def gear(a, c, fr, root, tip, t0, t1, n):
    """Шестерня вокруг оси fr.e одной деталью: n зубьев, стальная втулка. t0, t1 — вдоль оси от точки c."""
    c, (_, x, y) = Vector(c), basis(fr.e)
    ring = [(x * math.cos(q) + y * math.sin(q)) * r for i in range(n) for r, k in ((root, -0.3), (tip, -0.2), (tip, 0.2), (root, 0.3)) for q in (math.tau * (i + k) / n,)]
    tower(a, "r_gear", [[tuple(c + p + fr.e * t) for p in ring] for t in (t0, t1)])
    turned(a, "r_hub", c, fr.e, [(root * 0.56, t1 - 2), (root * 0.42, t1 + 4.5)], 6)


# ── плечо ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def upper(a):
    a.group = "ArmUpperR"
    ring = ((-46, -26), (0, -56), (44, -34), (48, 28), (6, 57), (-46, 32))
    tower(a, "b_sleeveD", [[UP(x * k, -y * k, z) for x, y in ring] for z, k in ((-42, 0.6), (-8, 1.06), (54, 1.0))])
    # короб: широкий скос к щеке кожуха, низ — не ниже согнутого обруча предплечья
    H(a, "r_box", [BOX(x, -y, z) for z in (-38, 6) for x, y in ((-50, -44), (-38, -63), (20, -64), (52, -28), (52, 62), (-50, 63))])
    H(a, "r_band", [BOX(x, -y, z) for z, k in ((4, 1), (20, 0.9)) for x, y in ((-38 * k, -36 * k), (32 * k, -30 * k), (38 * k, 36 * k), (-38 * k, 36 * k))])
    # барабан локтя: вал с латунными кольцами и два диска, ось — поперёк плеча; шейка вала — чёрная кожа, спереди тяга, сзади скоба
    H(a, "r_cuff", [ELBOW(x, y, z) for x in (-32, 28) for y, z in ((-18, -36), (18, -36), (-20, -8), (20, -8))])
    turned(a, "r_drum", ELBOW.o, ELBOW.e, [(25, -36), (25, 28)], 9)
    turned(a, "r_drum", ELBOW.o, ELBOW.e, [(31, 25), (31, 41)], 9)
    turned(a, "r_drum", ELBOW.o, ELBOW.e, [(29, -48), (29, -31)], 9)
    H(a, "r_rod", [ELBOW(x, y, z) for x in (-5, 7) for y, z in ((24, -30), (31, -30), (32, 4), (22, 13))])
    H(a, "r_band", [ELBOW(x, y, z) for x in (-15, 20) for y, z in ((-14, -34), (-30, -30), (-39, -4), (-35, 16), (-20, 25))])


# ── предплечье ────────────────────────────────────────────────────────────────────────────────────────────────────────
SHELL = ((10, 51, 18), (54, 51, 5), (62, 43, 2), (62, 10, -17), (62, -26, -22), (62, -50, 4), (28, -50, 36), (36, -50, 100),
         (62, -50, 100), (62, 43, 100), (54, 51, 100), (20, 51, 100), (20, 51, 58), (10, 51, 48))  # край кожуха по кругу


def shell(a):
    """Кожух одной деталью: лицевая плита, скос, щека, задняя полоса; толщина — внутрь."""
    n, t = len(SHELL), 9
    inner = [(x - t * (x > 50), y - t * (y > 44) + t * (y < -44), z) for x, y, z in SHELL]
    faces = [[0, 1, 10, 11, 12, 13], [1, 2, 9, 10], [2, 3, 4, 5, 8, 9], [5, 6, 7, 8]]
    faces += [[n + i for i in f] for f in faces] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    solid(a, "r_case", [ARM(*p) for p in (*SHELL, *inner)], faces)


def lower(a):
    a.group = "ArmLowerR"
    shell(a)
    H(a, "r_core", [ARM(x, y, z) for x, y in ((54, 43), (-20, 43), (-37, 8), (-24, -46), (54, -46)) for z in (24 - 0.15 * y, 118)])
    # обручи: верхний — от лицевой плиты до задней полосы, нижний — кругом
    hoop(a, "r_band", ARM, ((14, 54), (-24, 54), (-46, 9), (-30, -55), (34, -55)), lambda x, y: 32 - 0.24 * y, 36, 16, False)
    hoop(a, "r_band", ARM, ((58, 56), (-24, 54), (-44, 9), (-29, -55), (67, -55), (67, 46)), lambda x, y: 91 - 0.1 * y, 30, 16, True)
    H(a, "r_plate", [ARM(x, y, z) for x0, x1, y, z0, z1 in ((22, 64, 47, 80, 118), (22, 64, 59, 80, 118), (25, 61, 62, 83, 115)) for x in (x0, x1) for z in (z0, z1)])
    stud(a, "r_hub", ARM(43, 61.5, 99), ARM(43, 67.5, 99), 9.5, 6, 0.55)
    # механизм в окне: штоки и проушины-капли
    for x, y, w in ((-15, 45, 5), (-33, 2, 6)):
        H(a, "r_rod", [ARM(x + i * w, y + j * w, z) for z in (50, 98) for i in (-1, 1) for j in (-1, 1)])
    for p, k in EYES:
        drop = [ARM.e * (x * math.cos(k) - z * math.sin(k)) + ARM.d * (x * math.sin(k) + z * math.cos(k)) for x, z in ((0, 9.5), (7, 0), (4.5, -6), (-4.5, -6), (-7, 0))]
        tower(a, "r_band", [[tuple(Vector(p) + q + ARM.f * t) for q in drop] for t in (-6, 2)])
    # шипы: на лицевой плите и длинный на щеке
    stud(a, "b_spike", ARM(33, 51, 28), ARM(33, 68, 27), 11, 6)
    stud(a, "b_spike", ARM(62, 13, 58), ARM(106, 17, 53), 12, 6)
    gear(a, GEAR2, ARM, 25, 34, -5, 9, 7)


def big_gear(a):
    a.group = "GearArm"
    gear(a, rig("GearArm"), ARM, 29.5, 38.5, -1, 13, 9)
    turned(a, "r_steel", rig("GearArm"), ARM.e, [(10, -8), (10, 0)], 3)


# ── кисть ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def section(fr, o, to, w, h):
    """Сечение звена поперёк хода o → to: w — полуширина вдоль f, h — полутолщина."""
    o, to = Vector(o), Vector(to)
    d = (to - o).normalized()
    u = Vector((0, 1, 0))
    u = (u - d * u.dot(d)).normalized()
    v = d.cross(u)
    return [fr(*(o + u * i * w + v * j * h)) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]


def bones(a, key, fr, chain):
    """Звенья пальца: каждое — (начало, полуширина, полутолщина), (конец, …)."""
    for (o, w0, h0), (t, w1, h1) in chain:
        o, t = Vector(o), Vector(t)
        H(a, key, section(fr, o, t, w0, h0) + section(fr, t, t * 2 - o, w1, h1))


def hand(a):
    a.group = "HandR"
    turned(a, "r_cuff", HAND.o, HAND.d, [(33, -26), (40, -7), (31, 16)], 7)
    rows = ((-11, ((37, 48), (37, -48), (-32, -45), (-41, 2), (-29, 46))), (36, ((38, 55), (38, -54), (-27, -54), (-35, 8), (-22, 54))),
            (61, ((38, 55), (38, -55), (-12, -55), (-16, 6), (-8, 54))))
    tower(a, "r_hand", [[HAND(x, y, z + lean(y) * (1 if z > 0 else 0.45)) for x, y in ring] for z, ring in rows])
    # плита на тыле кисти: фаска по кругу
    H(a, "r_plate", [HAND(x, y * k, 30 + (z - 30) * k + lean(y)) for x, k in ((35, 1), (45, 1), (50.5, 0.9)) for y, z in ((55, -6), (58, 59), (-54, 64), (-56, 0))])
    stud(a, "b_spike", HAND(50, 6, 40 + lean(6)), HAND(66, 8, 38 + lean(6)), 11, 5)
    stud(a, "b_spike", HAND(49.5, -37, 42 + lean(-37)), HAND(72, -43, 37 + lean(-37)), 11, 5)
    bones(a, "r_hand", HAND, ((((0, 37, 13), 19, 18), ((-10, 67, 32), 19.5, 18.5)), (((-9, 62, 25), 15, 14.5), ((-17, 73, 55), 16.5, 15))))
    claw = ((-16, 71, 48), 12.5, 11), ((-21, 73, 66), 16, 14), ((-32, 67, 101), 7, 3.5)
    tower(a, "r_hand", [section(HAND, o, Vector(o) + Vector((-9, -2, 40)), w, h) for o, w, h in claw])


def fingers(a):
    """Палец — три звена под нарастающим наклоном к ладони: место вдоль ладони, полуширина, длина, наклоны звеньев в градусах."""
    a.group = "Fingers"
    for y, w, k, *turn in ((38.5, 12.4, 1.0, -8, 18, 48), (11.5, 12.6, 1.06, -3, 26, 56), (-15.5, 12.4, 1.0, 3, 34, 62), (-40.5, 11.6, 0.88, 8, 42, 68)):
        p, chain = Vector((8, y, -13 - 0.2 * y)), []
        for t, size, w0, h0, w1, h1 in zip(turn, (47, 32, 40), (0.98, 0.84, 1.05), (16, 13.5, 16), (1.0, 0.94, 0.62), (17, 15, 5)):
            way = Vector((-math.sin(math.radians(t)), 0.05, math.cos(math.radians(t))))
            chain.append(((p, w * w0, h0), (p + way * size * k, w * w1, h1)))
            p = p + way * (size * k - 5)
        bones(a, "r_hand", KNUCKLE, chain)


PARTS = (upper, lower, big_gear, hand, fingers)
