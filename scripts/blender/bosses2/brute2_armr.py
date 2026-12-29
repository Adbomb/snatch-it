"""Барахольщик (босс 2, D142): правая механическая рука — рукав, железный короб, локоть-барабан, кожух с шестернями, кисть-клешня.

ArmUpperR: гранёный шар холщового рукава вокруг плеча, под наплечником — короб с обручем, под ним барабан локтя: диски и вал с бронзовыми
кольцами (ось — поперёк руки, через точку локтя: кожух ходит вокруг него, дыры нет). ArmLowerR: кожух — щека, лицевая плита и задняя
полоса одной деталью, внутри тёмный механизм с проушинами и штоками, два обруча, шип, малая шестерня. GearArm: большая шестерня, ось —
ARM.e через точку RIG. HandR: кожаный шар запястья, ладонь, плита с двумя шипами, большой палец отведён, корень у него бронзовый.
Fingers: четыре пальца веером, у каждого свой изгиб, когти сходятся к острию, корни спрятаны в ладони; в кулак — поворот вокруг HAND.f на
FIST_TURN градусов.
Краски: forged — общее железо, поверх общая кромка paint.iron_trim и своё: ржавые пятна и стальные блики кисти, когти, кольца вала, швы,
канавки, заклёпки; canvas — заломы рукава.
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


# ладонь: сечения сверху вниз — (место по кисти, точки (наружу, вдоль ладони))
PALM = ((-11, ((37, 48), (37, -48), (-32, -45), (-41, 2), (-29, 46))), (36, ((38, 55), (38, -54), (-27, -54), (-35, 8), (-22, 54))),
        (61, ((38, 55), (38, -55), (-12, -55), (-16, 6), (-8, 54))))


def flank(x, z):
    """Точка на боку кисти у мизинца (он виден сзади): x — наружу, z — вниз по кисти."""
    y = -47 - 0.15 * min(z + 11, 47)
    return HAND(x, y, z + lean(y) * (1 if z > 0 else 0.45))


UP = Frame(rig("ArmUpperR"), rig("ArmLowerR"), 0)
ARM = Frame(rig("ArmLowerR"), rig("HandR"), 30)
HAND = Frame(rig("HandR"), rig("Fingers"), 34)
ELBOW = Frame(rig("ArmLowerR"), rig("ArmLowerR") + UP.d, 0)
KNUCKLE = Frame(rig("Fingers"), rig("Fingers") + HAND.d, 34)
FIST_TURN = 104
BOX = Frame((-180, 1600, 766), Vector((-180, 1600, 766)) + UP.d, 0)
GEAR2 = ARM(68, -9, 104)  # середина малой шестерни
EYES = (ARM(7, 47, 62), 0.3), (ARM(-1, 46, 76), 0.75)  # проушины механизма в окне кожуха: место, наклон

# рисунок без граней: канавки кольцом (точка на оси, ось, внутренний и внешний радиус), заклёпки (точка, нормаль, радиус)
GROOVES = {"r_gear": ((rig("GearArm"), ARM.e, 17, 21.5), (GEAR2, ARM.e, 13, 17)), "r_band": tuple((p, ARM.f, 0, 4) for p, _ in EYES),
           "r_hub": ((rig("GearArm"), ARM.e, 0, 4.5), (GEAR2, ARM.e, 0, 3.8)),
           "r_drum": ((ELBOW.o, ELBOW.e, 0, 8), (ELBOW.o, ELBOW.e, 12.5, 17), (ELBOW.o, ELBOW.e, 21.5, 24))}
BOLTS = {"r_box": ((BOX(-28, 63, -20), BOX.f, 5.5), (BOX(10, 63, -4), BOX.f, 5.5)),
         "r_case": ((ARM(47, 51, 15), ARM.f, 4.2), (ARM(62, -14, -10), ARM.e, 4.2), (ARM(62, -40, 84), ARM.e, 4.2)),
         "r_band": ((ARM(-5, 54, 37), ARM.f, 6), (ARM(-7, 56, 100), ARM.f, 6), (ARM(4, -55, 64), -ARM.f, 5.5), (ARM(46, -55, 111), -ARM.f, 5.5)),
         "r_plate": tuple((HAND(50.5, y, z + lean(y)), HAND.e, 3.6) for y, z in ((42, 5), (41, 48), (-43, 10))),
         "r_hand": tuple((flank(*p), -HAND.f, 4.2) for p in ((24, 4), (22, 50), (-14, 2)))}
# швы плит: (начало, конец, полуширина), тёмные со светлой губой
SEAMS = {"r_hand": ((flank(8, -16), flank(7, 26), 1.9), (flank(7, 24), flank(-9, 64), 1.9), (HAND(-30, 42, -4), HAND(-25, 44, 40), 3.6),
                   (HAND(12, 48.5, -4), HAND(10, 54, 34), 1.9), (HAND(10, 54, 33), HAND(-5, 54.6, 60), 1.9))}
# скос пластины к свету: точка на нём, куда смотрит, направление поперёк — по скосу одна узкая стальная полоса
FACETS = {"r_case": (ARM(58, 47, 40), ARM.e + ARM.f, ARM.e - ARM.f), "r_plate": (HAND(48, 52, 30), HAND.e + HAND.f, HAND.e - HAND.f)}
WORN = (flank(28, 14), flank(17, 44)), (flank(-6, 10), flank(-14, 34))  # потёртые места на боку кисти
SHAFT = (8, 26), (-19, -6), (-35, -31), (32.5, 35), (-45, -42)  # тёмные промежутки вала локтя вдоль оси
TRIM = {"r_case": 0.12, "r_band": 0.11, "r_plate": 0.11, "r_box": 0.12, "r_hand": 0.09, "r_brass": 0.08, "r_claw": 0.08}  # железные пластины: ширина кромки


def layer(mat, key):
    """Общая роспись ткани или железа, дальше — своё: кисть и готовый цвет."""
    o = MANNER[key]
    if key in paint.CLOTH:
        code, dark, light, _, brush, dirt = paint.CLOTH[key]
        paint.hand_cloth(mat, code, dark, light, brush, dirt, o)
    else:
        paint.hand_metal(mat, *METAL[key], o)
    q = paint.Brush(mat)
    return q, q.bsdf.inputs["Base Color"].links[0].from_socket, o


def finish(q, col):
    for sock in ("Base Color", "Emission Color"):
        q.put(q.bsdf.inputs[sock], col)


def flip(v):
    """Направление листа → направление модели."""
    return Vector((v[0], v[1], -v[2]))


def ahead(q, p, way):
    """Отступ от точки p вдоль направления way, в точках листа."""
    return q.vec("DOT_PRODUCT", q.vec("SUBTRACT", q.at, tuple(V(*p))), tuple(flip(way) / KP))


def between(q, x, a, b, soft=0.5):
    return q.times(q.smooth(x, a - soft, a + soft), q.smooth(x, b + soft, b - soft))


def along(q, p, o):
    """Место относительно отрезка p – o: доля пути 0–1 и вектор от ближайшей его точки."""
    p, o = V(*p), V(*o)
    run, d = o - p, q.vec("SUBTRACT", q.at, tuple(p))
    k = q.math("MINIMUM", q.math("MAXIMUM", q.vec("DOT_PRODUCT", d, tuple(run / run.length_squared)), 0.0), 1.0)
    return k, q.vec("SUBTRACT", d, q.vec("SCALE", tuple(run), scale=k))


def stroke(q, p, o, w, rough=0.0):
    """Мазок от p к o, полуширина w: к концам сходит на нет. Возвращает (внутри мазка, рядом под ним)."""
    k, d = along(q, p, o)
    thin = q.add(0.25, q.times(q.times(k, q.math("SUBTRACT", 1.0, k)), 3.0))
    out = []
    for low in (0.0, 0.9):
        far = q.math("DIVIDE", q.vec("LENGTH", q.vec("ADD", d, (0, 0, low * w * KP))), q.times(thin, w * KP))
        out.append(q.smooth(q.add(far, q.mid(q.noise(7.0, move=5, detail=2.0), rough)), 1.1, 0.9))
    return out


def turned_paint(q, col):
    """Вал локтя: каждое кольцо круглится — к верху и низу темнее, поперёк один узкий блик; между кольцами чёрная резина со стальной ниткой."""
    d = q.vec("SUBTRACT", q.at, tuple(V(*ELBOW.o)))
    axis = flip(ELBOW.e)
    side = q.vec("NORMALIZE", q.vec("SUBTRACT", d, q.vec("SCALE", tuple(axis), scale=q.vec("DOT_PRODUCT", d, tuple(axis)))))
    lamps = ((Vector(n) - axis * axis.dot(Vector(n))).normalized() * k for n, k in (((-0.1, -0.93, 0.36), 1.0), ((0.18, 0.78, 0.38), 0.9)))  # спереди и сзади
    lit = q.math("MAXIMUM", *(q.vec("DOT_PRODUCT", side, tuple(n)) for n in lamps))
    lit = q.add(lit, q.mid(q.noise(3.0, move=6, detail=1.0), 0.02))
    ring = q.ramp(lit, (0.45, "160A05"), (0.7, "3C1F0F"), (0.86, "6C411F"), (0.96, "8E5E2E"), (1.0, "966632"))
    ring = q.mix(q.times(q.smooth(lit, 0.991, 0.996), 0.85), ring, "EBC68C")
    disc = q.ramp(q.vec("DOT_PRODUCT", side, tuple(Vector((-0.3, -0.35, 0.88)).normalized())), (0.0, "2A150A"), (0.55, "5E3A1B"), (0.85, "A0703A"), (1.0, "8A5A2B"))
    x = ahead(q, ELBOW.o, ELBOW.e)
    round_ = q.smooth(q.math("ABSOLUTE", q.facing(*axis)), 0.6, 0.4)
    col = q.mix(round_, q.mix(0.75, col, disc), ring)
    for a, b in SHAFT:
        rubber = q.mix(q.smooth(lit, 0.75, 1.0), "07080C", "192331" if b - a > 8 else "120A06")
        if b - a > 8:
            rubber = q.mix(q.times(between(q, x, (a + b) / 2 - 1.2, (a + b) / 2 + 1.2, 0.3), q.smooth(lit, 0.85, 0.97)), rubber, "8FA0B4")
        col = q.mix(q.times(between(q, x, a, b, 0.3), round_), col, rubber)
    return col


def battered(q, col, key):
    """Битое железо кисти: сверху холодный стальной блик, ниже ржавчина пятном с ясным краем, в стыках и между пальцами почти чёрно."""
    low = q.add(q.high, q.mid(q.noise(3.2, move=13, detail=3.0, warp=0.4), 1.1), q.mid(q.luck, 0.2))
    col = q.mix(q.times(between(q, low, 0.18, 0.37, 0.012), 0.85), col, q.mix(q.smooth(q.noise(5.0, move=4), 0.4, 0.56), "4A2013", "7C3E27"))
    col = q.mix(q.times(between(q, low, 0.37, 0.385, 0.004), 0.7), col, "1E0D07")
    shine = q.times(q.smooth(q.facing(-0.45, -0.68, 0.58), 0.55, 0.7), between(q, q.add(q.high, q.mid(q.noise((2.0, 2.0, 5.0), move=8, detail=1.0), 0.35)), 0.68, 0.82, 0.012))
    col = q.mix(q.times(shine, 0.75), col, "97948C")
    if key == "r_claw":  # грань к ладони — светлая сталь, по гребню узкий блик, ниже гребня темно
        for o, t, side, v, h in claws():
            run = t - o
            k = q.times(ahead(q, o, run.normalized()), 1 / run.length)
            s = q.add(ahead(q, o, v), q.times(q.add(1.0, q.times(k, -1.0)), h * 0.3))
            here = q.times(q.smooth(q.math("ABSOLUTE", ahead(q, o, side)), 15.0, 14.0), between(q, k, -0.4, 1.1, 0.01))
            face = q.times(here, q.smooth(q.math("ABSOLUTE", q.facing(*flip(side))), 0.7, 0.85))
            worn = q.smooth(q.add(k, q.mid(q.noise(3.4, move=19, detail=2.0), 0.9)), 0.74, 0.72)
            col = q.mix(q.times(q.times(face, q.smooth(s, -0.3, 0.3)), q.add(0.2, q.times(worn, 0.48))), col, "9E968C")
            col = q.mix(q.times(q.times(face, q.smooth(s, 0.3, -0.3)), 0.6), col, "2A130B")
            col = q.mix(q.times(q.times(face, between(q, s, -0.6, 0.6, 0.25)), 0.75), col, "DDD6C9")
    return q.mix(q.times(q.smooth(q.ao(0.24), 0.62, 0.3), 0.92), col, "0B0605")


def forged(mat, key):
    """Железо по общим правилам, поверх — своё: пятна и блики кисти, кольца вала, швы, канавки, заклёпки; кромка пластин — общая iron_trim."""
    q, col, o = layer(mat, key)
    col = q.mix(q.times(q.smooth(q.facing(0.75, 0.15, -0.6), 0.15, 0.95), o.get("cool", 0.35)), col, "1B1E24")
    if key == "r_drum":
        col = turned_paint(q, col)
    if key == "r_brass":  # сверху корень большого пальца стальной, с боков — жёлтая бронза
        steel = q.mix(q.smooth(q.add(q.high, q.mid(q.noise(3.0, move=12, detail=2.0), 0.9)), 0.56, 0.59), "6A4430", "84807A")
        col = q.mix(q.times(q.smooth(q.facing(-0.35, -0.45, 0.82), 0.72, 0.8), 0.75), col, steel)
    if key in ("r_hand", "r_claw"):
        col = battered(q, col, key)
    if key in FACETS:
        p, n, side = FACETS[key]
        face = q.smooth(q.facing(*flip(n)), 0.93, 0.97)
        x = q.add(ahead(q, p, side.normalized()), q.mid(q.noise(4.0, move=23, detail=2.0), 1.6))
        col = q.mix(q.times(face, 0.3), col, "B49A78")
        worn = q.smooth(q.noise(2.6, move=29, detail=1.0), 0.4, 0.44)
        col = q.mix(q.times(q.times(face, between(q, x, -1.1, 0.9, 0.25)), q.times(worn, 0.75)), col, "CFC8BC")
    for p, e in WORN if key == "r_hand" else ():
        col = q.mix(q.times(stroke(q, p, e, 7.0, 2.4)[0], 0.25), col, "7C5C40")
    for p, e, w in SEAMS.get(key, ()):
        dark, lip = stroke(q, p, e, w)
        col = q.mix(q.times(dark, 0.95), q.mix(q.times(lip, 0.6), col, "A89C8C"), "0D0705")
    if key in TRIM:
        clear = q.smooth(q.ao(TRIM[key] * 1.3), 0.7, 0.85)  # у стыка с соседней деталью кромки нет
        col = q.mix(clear, col, paint.iron_trim(q, col, TRIM[key], rust=("744028", "34180D")))
    elif key != "r_drum":
        raw, sun = q.edge(o.get("rim", 0.03))
        worn = q.add(0.35, q.times(q.smooth(q.noise(4.0, move=31, detail=1.0), 0.36, 0.5), 0.65))
        line = q.times(q.times(q.smooth(raw, 0.045, 0.09), q.smooth(q.ao(0.06), 0.78, 0.94)), q.times(worn, q.add(0.25, q.times(sun, 0.75))))
        col = q.mix(q.times(line, 0.9), col, o["edge"])

    def polar(p, axis):
        """Место на плоскости поперёк оси: вектор, радиус и высота над ней (точки листа), грань смотрит вдоль оси."""
        n = flip(axis)
        d = q.vec("SUBTRACT", q.at, tuple(V(*p)))
        h = q.vec("DOT_PRODUCT", d, tuple(n))
        d = q.vec("SUBTRACT", d, q.vec("SCALE", tuple(n), scale=h))
        return d, q.times(q.vec("LENGTH", d), 1 / KP), q.times(h, 1 / KP), q.vec("DOT_PRODUCT", q.n, tuple(n))

    for p, axis, r0, r1 in GROOVES.get(key, ()):
        _, r, h, face = polar(p, axis)
        face = q.times(q.smooth(q.math("ABSOLUTE", face), 0.8, 0.95), between(q, h, -62, 62))  # не дальше своей детали
        col = q.mix(q.times(q.times(between(q, r, r1, r1 + 1.6), face), (0.25 if key == "r_drum" else 0.6) if r0 else 0.15), col, o["edge"])
        col = q.mix(q.times(q.times(between(q, r, r0 or -9, r1), face), 0.95), col, "120A07")
    for p, n, size in BOLTS.get(key, ()):
        d, r, h, face = polar(p, n)
        face = q.times(q.smooth(face, 0.8, 0.95), between(q, h, -5, 5))
        light = q.vec("DOT_PRODUCT", d, tuple(Vector((-0.45, -0.4, 0.8)) / (size * KP)))  # −1 — низ шляпки, 1 — верх
        col = q.mix(q.times(q.times(between(q, r, -9, size + 1.8), face), 0.9), col, "160B07")
        head = q.mix(q.smooth(light, -0.6, 0.3), "2E170D", q.mix(q.smooth(light, 0.35, 0.8), "7E4628", "D8A47A"))
        col = q.mix(q.times(between(q, r, -9, size), face), col, head)
    finish(q, col)


# заломы рукава под наплечником: начало, конец, ширина тени
FOLDS = tuple((UP(*p), UP(*o), w) for p, o, w in (((38, -44, -14), (-10, -60, 22), 12), ((50, -36, 4), (10, -58, 32), 9), ((-2, -60, -22), (-48, -38, 8), 12),
                                                  ((40, 38, -16), (-8, 62, 14), 13), ((46, 34, 6), (6, 60, 30), 9), ((-2, 64, -14), (-48, 36, 12), 12),
                                                  ((-50, 24, -8), (-50, -24, 16), 10)))


def canvas(mat, key):
    """Холст рукава: косые заломы — под гребнем мягкая тень, сам гребень светлый."""
    q, col, _ = layer(mat, key)
    for p, e, w in FOLDS:
        k, d = along(q, p, e)
        low = q.smooth(q.vec("DOT_PRODUCT", d, (0, 0, -1 / KP)), -1.2, 1.2)  # ниже линии — 1
        shade = q.times(q.smooth(q.vec("LENGTH", d), w * KP, 0.0), q.times(q.smooth(k, 0.0, 0.3), q.smooth(k, 1.0, 0.55)))
        col = q.mix(q.times(q.times(shade, low), 0.85), col, "2A1D0E")
        col = q.mix(q.times(q.times(shade, q.math("SUBTRACT", 1.0, low)), 0.35), col, "D9B57C")
    finish(q, col)


IRON = ("6E3C24", "341A10", "664028")
paint.add(cloth={"r_sleeve": ("86673F", "302113", "C6A068", None, 0.18, 0.08), "r_cuff": ("35241B", "120B08", "5A3F2E", None, 0.2, 0.1)},
          metal={"r_box": ("4E301C", "1C0E07", "9A7850", 0.5, IRON), "r_case": ("745030", "1E1008", "C4A276", 0.45, IRON),
                 "r_band": ("65432B", "180C06", "C4A278", 0.5, IRON), "r_plate": ("7C5A3C", "1E1009", "CCB08A", 0.4, IRON),
                 "r_hand": ("693F25", "160A05", "B4A284", 0.4, IRON), "r_claw": ("5C3A26", "180C07", "B4A284", 0.3, IRON),
                 "r_brass": ("A87A34", "4A3010", "E0B464", 0.2, ("6E4A20", "33200E", "7A5424")), "r_core": ("4A2A19", "140B07", "744A2E", 0.6, ("6E381A", "2E170C", "5C3420")),
                 "r_rod": ("965028", "381A0D", "D28E52", 0.2, ("6E3518", "381A0C", "8A4722")), "r_gear": ("864C25", "261108", "CC965A", 0.45, ("6E361A", "32170B", "653619")),
                 "r_drum": ("7E4826", "221008", "D09450", 0.25, ("6A341A", "34190C", "6E3C1E")), "r_steel": ("54504C", "1C1A19", "A09A92", 0.3, ("5A3A26", "2C1D14", "46382C")),
                 "r_hub": ("8E877C", "2C2826", "DCD6CC", 0.2, ("66422A", "33231A", "54463A"))},
          hand={"r_sleeve": {"edge": "D8B884", "fall": 0.35, "wear": 0.45, "vary": 0.6, "lift": 0.5, "crease": 0.1, "pleat": (1.4, 1.4, 2.6), "grain": 0.1},
                "r_box": {**MANNER["b_box"], "shine": 0.1, "scratch": 0.12},
                "r_cuff": {"edge": "7E5A40", "wear": 0.45, "fall": 0.3, "wrinkle": 0.6, "crease": 0.3, "pleat": (0.4, 0.4, 7.0)},
                "r_case": {"edge": "D8CDB8", "wear": 0.2, "shine": 0.1, "fall": 0.6, "lift": 0.2, "side": 0.72, "chip": 0.4, "peel": 0.7,
                           "grime": 0.8, "thick": 0.58, "scratch": 0.1},
                "r_band": {"edge": "D2C6B2", "wear": 0.2, "shine": 0.1, "fall": 0.5, "chip": 0.4, "peel": 0.8, "grime": 0.7, "thick": 0.57, "scratch": 0.12},
                "r_plate": {"edge": "D8CDB8", "wear": 0.2, "shine": 0.1, "fall": 0.6, "chip": 0.4, "peel": 0.7, "grime": 0.7, "under": 0.25, "thick": 0.58, "scratch": 0.15},
                "r_hand": {"edge": "CFC6B6", "wear": 0.2, "shine": 0.1, "vary": 0.6, "brush": 0.08, "fall": 0.6, "lift": 0.12, "chip": 0.3, "grime": 0.6, "under": 0.22,
                           "side": 0.6, "scratch": 0.0, "cool": 0.28},
                "r_claw": {"edge": "CFC6B6", "wear": 0.2, "shine": 0.1, "vary": 0.6, "brush": 0.08, "fall": 0.5, "chip": 0.0, "grime": 0.3, "under": 0.3,
                           "scratch": 0.0, "cool": 0.2},
                "r_brass": {"edge": "FFE2A0", "wear": 0.4, "shine": 0.3, "fall": 0.4, "chip": 0.0, "grime": 0.3, "under": 0.75, "side": 1.0, "scratch": 0.0, "cool": 0.1},
                "r_core": {"edge": "7A5236", "wear": 0.4, "shine": 0.0, "chip": 0.0, "spec": 0.0},
                "r_rod": {"edge": "FFC88A", "wear": 0.9, "shine": 0.4, "chip": 0.0, "fall": 0.3, "scratch": 0.0},
                "r_gear": {"edge": "EBCB9A", "wear": 0.5, "shine": 0.3, "chip": 0.5, "grime": 0.5, "side": 0.6, "scratch": 0.2, "cool": 0.2},
                "r_drum": {"edge": "F0C27C", "wear": 0.4, "shine": 0.3, "chip": 0.0, "scratch": 0.0, "cool": 0.15},
                "r_steel": {"edge": "B8B2AA", "wear": 0.7, "shine": 0.3, "chip": 0.0},
                "r_hub": {"edge": "F4F0EA", "wear": 0.7, "shine": 0.6, "chip": 0.0, "fall": 0.8, "scratch": 0.2}},
          own={"r_sleeve": canvas, **{key: forged for key in (*TRIM, "r_gear", "r_drum", "r_hub")}})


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
    ring = ((-46, -26), (0, -56), (44, -34), (48, 30), (4, 62), (-46, 38))
    tower(a, "r_sleeve", [[UP(x * k, -y * k, z) for x, y in ring] for z, k in ((-42, 0.6), (8, 1.1), (40, 0.74))])
    # короб: верх уходит под пластину наплечника, сзади уже — к рюкзаку не выходит; низ — не ниже согнутого обруча предплечья
    H(a, "r_box", [BOX(x, -y, z) for z in (-50, 6) for x, y in ((-48, -42), (-38, -63), (20, -64), (50, -28), (46, 48), (18, 62), (-36, 54))])
    H(a, "r_band", [BOX(x, -y, z) for z, k in ((4, 1), (20, 0.9)) for x, y in ((-38 * k, -36 * k), (32 * k, -30 * k), (38 * k, 36 * k), (-38 * k, 36 * k))])
    # барабан локтя: вал с латунными кольцами и два диска, ось — поперёк плеча; шейка вала — чёрная кожа, спереди тяга, сзади скоба
    H(a, "r_cuff", [ELBOW(x, y, z) for x in (-32, 28) for y, z in ((-18, -36), (18, -36), (-20, -8), (20, -8))])
    turned(a, "r_drum", ELBOW.o, ELBOW.e, [(25, -36), (25, 28)], 9)
    turned(a, "r_drum", ELBOW.o, ELBOW.e, [(31, 25), (31, 41)], 9)
    turned(a, "r_drum", ELBOW.o, ELBOW.e, [(29, -53), (29, -34)], 9)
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
def sides(way):
    """Стороны звена поперёк его хода way: вдоль ладони (f) и к ладони."""
    d, u = way.normalized(), Vector((0, 1, 0))
    u = (u - d * u.dot(d)).normalized()
    return u, d.cross(u)


def section(fr, o, to, w, h):
    """Сечение звена поперёк хода o → to: w — полуширина вдоль f, h — полутолщина."""
    o = Vector(o)
    u, v = sides(Vector(to) - o)
    return [fr(*(o + u * i * w + v * j * h)) for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]


def bone(a, key, fr, start, end):
    """Звено пальца: начало и конец — (точка, полуширина, полутолщина)."""
    (o, w0, h0), (t, w1, h1) = start, end
    H(a, key, section(fr, o, t, w0, h0) + section(fr, t, Vector(t) * 2 - Vector(o), w1, h1))


# большой палец: бронзовый корень, звено, коготь (два куска) — отведён от ладони, как клешня
THUMB = (((0, 37, 13), 19, 18), ((-17, 71, 30), 19.5, 18.5)), (((-16, 67, 23), 15, 14.5), ((-28, 80, 53), 16.5, 15)), \
    (((-27, 78, 46), 12.5, 11), ((-33, 81, 64), 16, 14), ((-45, 77, 101), 5.5, 3))
# остальные от указательного к мизинцу: корень (наружу, вдоль ладони), полуширина, длина, веер, наклоны трёх звеньев к ладони (градусы)
FINGERS = ((20, 39, 12.4, 1.0, 13, (-5, 11, 62)), (19, 12, 12.4, 1.13, 4, (3, 24, 68)), (18, -15.5, 12.2, 1.05, -7, (16, 52, 90)), (17, -41, 11.4, 0.9, -17, (10, 46, 94)))


def finger(x, y, w, k, fan, turn):
    """Звенья пальца от корня к когтю; коготь сходится к острию."""
    p, chain, fan = Vector((x, y, -13 - 0.2 * y)), [], math.radians(fan)
    for t, size, w0, h0, w1, h1 in zip(map(math.radians, turn), (47, 32, 42), (0.98, 0.84, 1.0), (16, 13.5, 13.5), (1.0, 0.94, 0.28), (17, 15, 3)):
        way = Vector((-math.sin(t) * math.cos(fan), math.sin(fan), math.cos(t) * math.cos(fan)))
        chain.append(((p, w * w0, h0), (p + way * size * k, w * w1, h1)))
        p = p + way * (size * k - 5)
    return chain


def claws():
    """Когти для росписи: начало и остриё, сторона вдоль ладони, сторона к ладони (точки листа), полутолщина у корня."""
    for fr, (o, _, h), (t, _, _) in [(KNUCKLE, *finger(*f)[-1]) for f in FINGERS] + [(HAND, *THUMB[-1][1:])]:
        o, t = Vector(o), Vector(t)
        c = Vector(fr(*o))
        yield c, Vector(fr(*t)), *(Vector(fr(*(o + k))) - c for k in sides(t - o)), h


def hand(a):
    a.group = "HandR"
    turned(a, "r_cuff", HAND.o, HAND.d, [(33, -26), (40, -7), (31, 16)], 7)
    tower(a, "r_hand", [[HAND(x, y, z + lean(y) * (1 if z > 0 else 0.45)) for x, y in ring] for z, ring in PALM])
    # плита на тыле кисти: фаска по кругу
    H(a, "r_plate", [HAND(x, y * k, 30 + (z - 30) * k + lean(y)) for x, k in ((35, 1), (45, 1), (50.5, 0.9)) for y, z in ((55, -6), (58, 59), (-54, 64), (-56, 0))])
    stud(a, "b_spike", HAND(50, 6, 40 + lean(6)), HAND(66, 8, 38 + lean(6)), 11, 5)
    stud(a, "b_spike", HAND(49.5, -37, 42 + lean(-37)), HAND(72, -43, 37 + lean(-37)), 11, 5)
    for key, row in zip(("r_brass", "r_hand"), THUMB):
        bone(a, key, HAND, *row)
    tower(a, "r_claw", [section(HAND, o, Vector(o) + Vector((-9, -2, 40)), w, h) for o, w, h in THUMB[-1]])


def fingers(a):
    """Пальцы разведены веером, к мизинцу загнуты круче; в кулак — поворот всей части на FIST_TURN."""
    a.group = "Fingers"
    for row in FINGERS:
        for key, ends in zip(("r_hand", "r_hand", "r_claw"), finger(*row)):
            bone(a, key, KNUCKLE, *ends)


PARTS = (upper, lower, big_gear, hand, fingers)
