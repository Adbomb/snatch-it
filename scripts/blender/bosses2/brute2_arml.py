"""Барахольщик (босс 2, D142): левая рука с грузовым крюком и цепью.

Плечо — холщовый рукав с крупными складками, перетянут ремнём; предплечье — четыре кожаных ремня внахлёст и железный наруч: гнутая
плита, сверху вторая с рваной кромкой и тремя шипами; кулак в перчатке с латунной накладкой держит рукоять крюка. Сгибы — гранёные
шары вокруг точек RIG: рукав у локтя, перчатка у запястья. Конец крюка тупой, нижняя точка — строка 1199.
Точки — (отступ, столбец вида сбоку, строка листа), как у всех частей. Рукоять — через GRIP: rod(c); в кулаке она чуть сломана: вперёд идёт вдоль FWD,
назад — вдоль TAIL, чтобы цепь висела у своей точки вращения.
Краски — с приставкой a_: l_ уже занята ногами.
Зависит от: boss_parts2.py, brute2_forms.py, brute2_paint.py.
"""

import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import H, V, basis, lerp  # noqa: E402

import brute2_paint as paint  # noqa: E402
from brute2_forms import RIG, b_tint, octa, solid  # noqa: E402
from brute2_paint import KP  # noqa: E402

RUST = ("85502A", "452718", "8C6034")

ELBOW, WRIST = (Vector(RIG[n][1]) for n in ("ArmLowerL", "HandL"))
SAG = Vector((1, -0.26, 0))  # поперёк плоскости провисшей цепи
GRIP = Vector((231, 1578, 972))  # рукоять в кулаке, рядом с точкой Hook
FWD, TAIL = Vector((0.13, -1, 0.47)), Vector((0.3, -1, 0.47))  # рукоять вперёд и назад от кулака, на один столбец вида сбоку


def sides(way):
    """Стороны рукояти поперёк way: вверх и наружу."""
    out = Vector((1, way.x, 0)).normalized()
    up = -way.normalized().cross(out)
    return (up if up.z < 0 else -up), out


UP, OUT = sides(FWD)


def rod(c, up=0.0, out=0.0):
    """Точка у рукояти: столбец оси, отступ вверх и наружу поперёк неё."""
    way = FWD if c <= GRIP.y else TAIL
    u, o = sides(way)
    return GRIP + way * (GRIP.y - c) + u * up + o * out


# ── своя роспись поверх общей ─────────────────────────────────────────────────────────────────────────────────────────
def layer(mat, key):
    """Общая роспись ткани или железа, дальше — своё: кисть и готовый цвет."""
    cloth, o = key in paint.CLOTH, paint.manner(key)
    row = paint.CLOTH[key] if cloth else paint.METAL[key]
    if cloth:
        paint.hand_cloth(mat, *row[:3], row[4], row[5], o)
    else:
        paint.hand_metal(mat, *row, o)
    q = paint.Brush(mat)
    return q, q.bsdf.inputs["Base Color"].links[0].from_socket


def finish(q, col):
    for name in ("Base Color", "Emission Color"):
        q.put(q.bsdf.inputs[name], col)


def across(q, p, o, width, rough=0.5):
    """Отступ от линии p – o на виде сбоку в долях width, край чуть неровный."""
    p, o = V(0, *p), V(0, *o)
    run = (o - p).normalized()
    way = tuple(Vector((0, -run.z, run.y)) / (width * KP))
    return q.add(q.vec("DOT_PRODUCT", q.vec("SUBTRACT", q.at, tuple(p)), way), q.mid(q.noise(4.0, move=5, detail=2.0, src=q.at), rough))


def gash(q, col, p, o, w, face):
    """Царапина на наруче: тёмная борозда и светлая губа под ней; p, o — (столбец, строка)."""
    p, o = V(0, *p), V(0, *o)
    run = o - p
    d = q.vec("MULTIPLY", q.vec("SUBTRACT", q.at, tuple(p)), (0, 1, 1))
    k = q.math("MINIMUM", q.math("MAXIMUM", q.vec("DOT_PRODUCT", d, tuple(run / run.length_squared)), 0.0), 1.0)
    thin = q.add(0.2, q.times(q.times(k, q.math("SUBTRACT", 1.0, k)), 3.4))  # к концам сходит на нет
    for low, code, power in ((w * 0.8, "F4E2C0", 0.7), (0, "1E0F08", 0.92)):
        far = q.vec("LENGTH", q.vec("SUBTRACT", q.vec("ADD", d, (0, 0, low * KP)), q.vec("SCALE", tuple(run), scale=k)))
        some = q.times(q.smooth(q.math("DIVIDE", far, thin), w * KP, w * 0.6 * KP), q.smooth(thin, 0.25, 0.6) if low else 1.0)
        col = q.mix(q.times(q.times(some, face), power), col, code)
    return col


def blot(q, p, size, turn=0.6, move=9):
    """Рваное гранёное пятно у точки p: заливка и чёткий контур; size — радиус, turn — поворот, чтобы пятна не повторялись."""
    d = q.vec("SUBTRACT", q.at, tuple(V(*p)))
    k, n = math.cos(turn), math.sin(turn)
    far = [q.math("ABSOLUTE", q.vec("DOT_PRODUCT", d, tuple(Vector(way) / (size * KP)))) for way in ((0.4, k, n), (0.4, -0.6 * n, 0.6 * k))]
    d = q.add(*far, q.mid(q.noise(4.4, move=move + turn, detail=1.0, src=q.at), 1.5))
    return q.smooth(d, 0.8, 0.76), q.smooth(d, 0.98, 0.92)


# все царапины — в одну сторону: встречные похожи на прищуренные глаза
GASHES = (((1603, 881), (1578, 892), 1.5), ((1560, 868), (1550, 875), 1.2), ((1624, 902), (1610, 909), 1.1))
RIBS = ((1558, 801), (1541, 913)), ((1592, 787), (1571, 919)), ((1630, 797), (1602, 926))  # рёбра наруча на виде сбоку: верх, низ
# грани наруча: крайние, грань с бликом, сам блик, ровная соседняя
GUARD = {"a_steel": ("4A2616", "795737", "AE9069", "654A2E"), "a_top": ("36322F", "625D59", "918C85", "4E4A47")}
# ржавые пятна: (место поперёк, строка), радиус, поворот
BLOTS = {"a_steel": (((0.5, 898), 15, 0.4), ((0.15, 846), 8, 2.9), ((1.95, 912), 12, 2.1), ((3.6, 916), 17, 0.9), ((3.9, 874), 13, 2.6), ((2.6, 862), 9, 1.8)),
         "a_top": (((0.1, 826), 12, 0.5), ((3.8, 850), 12, 1.2), ((1.75, 838), 8, 2.4))}


def p_guard(mat, key):
    """Железо наруча: узкий резкий блик строго по одной грани, соседняя ровная, крайние тёмные; пятна ржавчины с ясным краем у углов и
    заклёпок, глубокие царапины."""
    q, col = layer(mat, key)
    face = q.smooth(q.facing(1, 0, 0), 0.1, 0.4)
    dark, base, light, plain = GUARD[key]
    s1, s2, s3 = (across(q, *rib, 1.0, 1.6) for rib in RIBS)  # отступы от рёбер в точках листа
    past = [q.smooth(s, -0.5, 0.5) for s in (s1, s2, s3)]
    lit = q.times(q.times(past[0], q.math("SUBTRACT", 1.0, past[1])), face)
    even = q.times(q.times(past[1], q.math("SUBTRACT", 1.0, past[2])), face)
    shade = q.mid(q.noise(1.6, move=12, detail=2.0, src=q.at), 0.5)
    col = q.mix(q.times(q.add(0.72, shade), q.math("SUBTRACT", face, q.add(lit, even))), col, dark)
    col = q.mix(q.times(q.add(0.8, shade), even), col, plain)
    col = q.mix(q.times(q.add(0.8, shade), lit), col, base)
    patch, line = (q.times(k, float(key == "a_steel")) for k in q.flakes(5.0, 1.7, 0.56, move=26))  # на наруче блик местами облез
    streak = q.times(q.times(q.smooth(s1, 7.0, 7.8), q.smooth(s1, 16.8, 16.0)), q.times(q.math("SUBTRACT", 1.0, patch), face))
    rib = q.times(q.times(q.smooth(q.math("ABSOLUTE", q.add(s2, 0.8)), 1.1, 0.5), face), q.smooth(q.noise(4.0, move=7, detail=1.0, src=q.at), 0.42, 0.5))
    col = q.mix(q.times(q.math("MAXIMUM", q.times(streak, q.add(0.25, q.times(q.smooth(q.noise((3, 3, 1.2), move=83, detail=2.0, src=q.at), 0.42, 0.6), 0.5))), rib), 0.9), col, light)
    col = q.mix(q.times(q.times(line, lit), 0.6), col, dark)
    for (v, r), size, way in BLOTS[key]:
        fill, rim = blot(q, guard(v, r), size, way)
        col = q.mix(q.times(q.times(rim, face), 0.85), col, "24110A")
        col = q.mix(q.times(fill, face), col, q.mix(q.smooth(q.noise(7.0, move=4, src=q.at), 0.42, 0.56), "4A2110", "62301A"))
    for row in GASHES if key == "a_steel" else ():
        col = gash(q, col, *row, face)
    # на блике и на серой стали общих рыжих сколов нет: там свои пятна
    finish(q, paint.iron_trim(q, col, chips=q.times(q.math("SUBTRACT", 1.0, lit), 0.8) if key == "a_steel" else 0))


def p_rim(mat, key):
    """Торцы наруча и кант накладки на кулаке: та же кромка, что у всех пластин."""
    q, col = layer(mat, key)
    finish(q, paint.iron_trim(q, col, wide=0.09, chips=0.4))


# заломы рукава над локтем: начало, конец, ширина тени
FOLDS = (((234, 1546, 780), (150, 1540, 826), 13), ((206, 1541, 779), (138, 1545, 799), 8), ((246, 1552, 798), (186, 1540, 836), 10), ((246, 1590, 798), (238, 1650, 815), 9),
         ((230, 1660, 786), (152, 1662, 826), 13), ((200, 1662, 782), (138, 1650, 803), 8), ((212, 1548, 700), (150, 1546, 744), 12))


def p_folds(mat, key):
    """Холст рукава: мягкие косые заломы — под гребнем тень, сам гребень светлый."""
    q, col = layer(mat, key)
    for p, o, w in FOLDS:
        p, o = V(*p), V(*o)
        run = o - p
        d = q.vec("SUBTRACT", q.at, tuple(p))
        k = q.math("MINIMUM", q.math("MAXIMUM", q.vec("DOT_PRODUCT", d, tuple(run / run.length_squared)), 0.0), 1.0)
        d = q.vec("SUBTRACT", d, q.vec("SCALE", tuple(run), scale=k))
        far = q.add(q.vec("LENGTH", d), q.mid(q.noise(3.0, move=8, detail=1.0, src=q.at), 5 * KP))
        low = q.smooth(q.vec("DOT_PRODUCT", d, (0, 0, -1 / KP)), -1.5, 1.5)  # ниже линии — 1
        ends = q.times(q.smooth(k, 0.0, 0.25), q.smooth(k, 1.0, 0.6))
        shade = q.times(q.smooth(far, w * KP, 0.0), ends)
        col = q.mix(q.times(q.times(shade, low), 0.88), col, "2C1D0D")
        col = q.mix(q.times(q.times(shade, q.math("SUBTRACT", 1.0, low)), 0.4), col, "D9B57C")
    finish(q, col)


# пробитые отверстия: место, радиус, сжатие осей
HOLES = ((rod(1368, 25, 2), 8.5, (1, 0.7, 1)), (rod(1366, -11, 20.5), 5.5, (1, 1, 1)), (rod(1744, 1, 0), 9.0, (1.9, 0.6, 0.8)))
CHIPS = ((rod(1428, 17, 14), 10, 0.5), (rod(1384, -23, 20.5), 11, 2.2), (rod(1684, 15, 14), 11, 1.4))  # сколы до металла: место, радиус, поворот


def p_red(mat, key):
    """Красная балка: густой красно-рыжий бок, тёмно-бурый верх, копоть у хомута и обмотки, рваная охристая кромка, крупные сколы до
    металла, отверстия со светлой нижней губой."""
    q, col = layer(mat, key)
    axis = Vector((FWD.x, FWD.y, -FWD.z)) * KP
    c = q.add(GRIP.y, q.times(q.vec("DOT_PRODUCT", q.vec("SUBTRACT", q.at, tuple(V(*GRIP))), tuple(axis / axis.length_squared)), -1.0),
              q.mid(q.noise(4.0, move=5, detail=2.0, src=q.at), 26.0))  # столбец вдоль рукояти, неровно
    top = q.smooth(q.facing(UP.x, UP.y, -UP.z), 0.7, 0.9)
    col = q.mix(q.times(top, 0.82), col, q.mix(q.smooth(q.noise(3.0, move=14, detail=2.0, src=q.at), 0.4, 0.62), "3A1D12", "5C3320"))
    raw, sun = q.edge(0.085, 8)
    near = q.add(raw, q.mid(q.noise(5.5, move=33, detail=2.0, src=q.at), 0.16))
    worn = q.times(q.smooth(q.ao(0.05), 0.5, 0.75), q.add(0.25, q.times(q.smooth(q.noise(3.2, move=37, detail=1.0, src=q.at), 0.4, 0.47), 0.75)))
    col = q.mix(q.times(q.smooth(near, 0.1, 0.12), worn), col, q.mix(q.smooth(sun, 0.1, 0.6), "74471F", "BE8644"))
    soot = q.math("MAXIMUM", q.times(q.smooth(c, 1424, 1392), q.smooth(c, 1370, 1392)), q.times(q.smooth(c, 1468, 1494), q.smooth(c, 1690, 1664)))
    col = q.mix(q.times(soot, 0.72), col, "160A06")
    for p, size, way in CHIPS:
        fill, rim = blot(q, p, size, way)
        col = q.mix(q.times(rim, 0.9), col, "1C0A05")
        col = q.mix(fill, col, q.mix(q.smooth(q.facing(-0.3, -0.4, 0.86), 0.1, 0.8), "40362E", "746859"))
    for p, w, squash in HOLES:
        d = q.vec("MULTIPLY", q.vec("SUBTRACT", q.at, tuple(V(*p))), squash)
        rough = q.mid(q.noise(8.0, move=5, detail=2.0, src=q.at), 0.9)
        for low, code in ((0.8, "B0632F"), (0, "170705")):
            far = q.add(q.times(q.vec("LENGTH", q.vec("ADD", d, (0, 0, low * KP))), 1 / (w * KP)), rough)
            col = q.mix(q.times(q.smooth(far, 0.8, 0.66), 0.9), col, code)
    finish(q, col)


def p_wound(mat, key):
    """Обмотка рукояти: витки ленты внахлёст нарисованы вдоль оси, чуть наискось."""
    q, col = layer(mat, key)
    way = FWD.normalized() + UP * 0.3
    t = q.times(q.vec("DOT_PRODUCT", q.vec("SUBTRACT", q.at, tuple(V(*GRIP))), tuple(way / (14.0 * KP))), 1.0)
    f = q.math("FRACT", q.add(t, q.mid(q.noise(5.0, move=6, detail=1.0, src=q.at), 0.35), 20.0))
    col = q.mix(q.times(q.smooth(f, 0.35, 0.95), 0.3), col, "E0BC80")
    col = q.mix(q.times(q.smooth(f, 0.3, 0.04), 0.62), col, q.mix(1.0, col, "5A3A22", "MULTIPLY"))
    finish(q, q.mix(q.times(q.smooth(q.math("ABSOLUTE", q.add(f, -0.03)), 0.07, 0.02), 0.85), col, "24130A"))


paint.add(
    cloth={"a_sleeve": ("86673F", "302113", "C6A068", None, 0.18, 0.08), "a_belt": ("58331F", "26120B", "86543A", None, 0.2, 0.1),
           "a_wrap": ("7A4F2E", "2E190D", "B07E4A", None, 0.25, 0.05), "a_wrapD": ("613D27", "26140B", "8E6140", None, 0.25, 0.05),
           "a_glove": ("704529", "2A150C", "A06E48", None, 0.2, 0.08), "a_finger": ("90592F", "3A1E0E", "D09A64", None, 0.2, 0.05),
           "a_bind": ("866534", "3A270F", "B8934F", None, 0.25, 0.05)},
    metal={"a_steel": ("6E4527", "26140A", "9C7046", 0.5, RUST), "a_top": ("66625D", "221F1D", "9A958D", 0.1, ("5E3E28", "30221A", "4C4642")),
           "a_rim": ("6A6056", "221C17", "C4B8A6", 0.35, ("66422A", "33231A", "4A3828")), "a_spike": ("776B5F", "3C332B", "D6CABA", 0.12, ("5E3E28", "30221A", "4C4036")),
           "a_stud": ("8A6A48", "36251A", "E0C49C", 0.2, ("66422A", "33231A", "54402E")),
           "a_brass": ("744F25", "301D08", "BC8E48", 0.35, ("6E4A24", "38220F", "7A5426")), "a_brassS": ("A07C48", "42290F", "F0D090", 0.1, ("6E4A24", "38220F", "7A5426")),
           "a_red": ("743016", "290D06", "8E3D1D", 0.45, ("5E2614", "2A0E09", "54200F")), "a_redD": ("2A0F08", "0E0503", "4C1B0D", 0.2, ("24100A", "120603", "32140B")),
           "a_hook": ("7A5526", "2C1B0A", "BE9148", 0.35, ("5A3A1A", "32200D", "684820")), "a_chain": ("453C33", "16110D", "84766A", 0.35, ("5A3C26", "302218", "48382A"))},
    hand={"a_sleeve": {"edge": "D8B884", "fall": 0.35, "wear": 0.45, "vary": 0.6, "lift": 0.5, "crease": 0.07, "pleat": (1.4, 1.4, 2.6), "grain": 0.1},
          "a_belt": {"edge": "C48C5C", "wear": 0.7, "fall": 0.25, "vary": 0.5, "wrinkle": 0.5, "under": 0.3},
          "a_wrap": {"edge": "D8AA70", "wear": 0.8, "fall": 0.2, "vary": 0.5, "wrinkle": 0.3, "under": 0.25},
          "a_wrapD": {"edge": "BE8C5C", "wear": 0.8, "fall": 0.2, "vary": 0.5, "wrinkle": 0.3, "under": 0.25},
          "a_glove": {"edge": "C08256", "wear": 0.7, "fall": 0.35, "vary": 0.6, "wrinkle": 0.35, "under": 0.3},
          "a_finger": {"edge": "E8BC88", "wear": 0.9, "fall": 0.4, "lift": 0.35, "vary": 0.4, "wrinkle": 0.1, "under": 0.5},
          "a_bind": {"edge": "F0CE90", "wear": 0.8, "fall": 0.4, "vary": 0.5, "under": 0.3},
          "a_steel": {"edge": "C49A68", "wear": 0.0, "scratch": 0.0, "shine": 0.0, "fall": 0.25, "lift": 0.1, "luck": 0.0, "vary": 0.35, "brush": 0.12, "chip": 0.0,
                      "joint": 0.3, "grime": 0.7},
          "a_top": {"edge": "D2CEC6", "wear": 0.0, "scratch": 0.0, "shine": 0.1, "fall": 0.3, "lift": 0.1, "luck": 0.0, "vary": 0.35, "brush": 0.12, "chip": 0.0,
                    "joint": 0.3, "grime": 0.4},
          "a_rim": {"edge": "FBF4E6", "line": 0.07, "wear": 1.0, "shine": 0.4, "lift": 0.3, "under": 0.28, "side": 0.8, "chip": 0.4},
          "a_spike": {"edge": "F8F4EA", "wear": 1.0, "shine": 0.7, "lift": 0.45, "fall": 0.3, "chip": 0.0, "under": 0.5, "luck": 0.0},
          "a_stud": {"edge": "F6E6CC", "wear": 0.8, "shine": 0.6, "chip": 0.0, "fall": 0.5, "lift": 0.35},
          "a_brass": {"edge": "F4E2BC", "wear": 1.0, "shine": 0.35, "fall": 0.8, "vary": 1.4, "chip": 0.6, "peel": 0.35, "grime": 0.6, "line": 0.055},
          "a_brassS": {"edge": "FFEDBC", "wear": 1.0, "shine": 0.7, "fall": 0.5, "lift": 0.35, "chip": 0.0},
          "a_red": {"edge": "B4622E", "wear": 0.0, "scratch": 0.0, "shine": 0.12, "lift": 0.1, "vary": 0.7, "chip": 0.0, "side": 0.9, "grime": 0.5, "peel": 0.6, "thick": 0.57},
          "a_redD": {"edge": "5A2412", "wear": 0.0, "shine": 0.0, "chip": 0.0},
          "a_hook": {"edge": "FADFA0", "wear": 1.0, "scratch": 0.25, "peel": 0.5, "shine": 0.4, "fall": 0.35, "lift": 0.2, "side": 0.62, "under": 0.32,
                     "vary": 1.2, "chip": 0.5, "grime": 0.3, "line": 0.06},
          "a_chain": {"edge": "D0C2AC", "wear": 1.0, "shine": 0.35, "lift": 0.35, "under": 0.3, "chip": 0.0}},
    own={"a_steel": p_guard, "a_top": p_guard, "a_rim": p_rim, "a_bind": p_wound, "a_sleeve": p_folds, "a_red": p_red})


# ── формы ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def hoop(x0, x1, c0, c1, r, lean=-0.3, puff=(0,) * 8, drop=(0,) * 8, k=0.3):
    """Сечение рукава, восемь углов от внутреннего переднего по кругу вперёд-наружу; lean — наклон наружу, puff — складка
    (наружу), drop — сдвиг вниз."""
    m, out = Vector(((x0 + x1) / 2, (c0 + c1) / 2, r)), []
    for (x, c, _), h, z in zip(octa(x0, x1, c0, c1, r, k), puff, drop):
        d = Vector((x, c, r)) - m
        out.append(m + d + d.normalized() * h + Vector((0, 0, d.x * lean + z)))
    return out


def loft(a, keys, rings, sunk=(), since=0, lid=True):
    """Деталь по сечениям, концы закрыты; keys — краска или краски промежутков (первая — основная); sunk — стороны, утопленные в соседнюю
    деталь: граней там нет (с промежутка since); lid=False — без первого торца: он всегда внутри рукава, и при сгибах тоже."""
    m, n = len(rings[0]), len(rings)
    faces = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(n - 1) for j in range(m) if i < since or j not in sunk]
    faces += [[n * m - 1 - j for j in range(m)]] + ([list(range(m))] if lid else [])
    k = solid(a, keys if isinstance(keys, str) else keys[0], [tuple(p) for r in rings for p in r], faces)
    if not isinstance(keys, str):
        bm = a.parts[k][0]
        bm.verts.index_update()
        rows = [(f, {v.index // m for v in f.verts}) for f in bm.faces]
        for key in dict.fromkeys(keys[1:]):
            if key != keys[0]:
                b_tint(a, k, key, [f for f, u in rows if len(u) == 2 and keys[min(u)] == key])
    return k


def cone(a, key, p, n, h, r, sides=6, sink=3.0, turn=0.5):
    """Заклёпка или шип: гранёный конус высотой h на поверхности."""
    p = Vector(p)
    n, u, v = basis(n)
    H(a, key, [tuple(p + (u * math.cos(t) + v * math.sin(t)) * r - n * sink) for t in (math.tau * (i + turn) / sides for i in range(sides))] + [tuple(p + n * h)])


def link(a, p, along, n, h=20.0, w=12.0, b=8.0):
    """Толстое звено: снаружи вытянутый шестиугольник, просвет — прямоугольник; n — поперёк плоскости звена, b — толщина прута."""
    p, t = Vector(p), Vector(along).normalized()
    n = Vector(n)
    n = (n - t * n.dot(t)).normalized()
    s = n.cross(t)
    rim = [p + t * h * y + s * w * x for x, y in ((1, 0.52), (1, -0.52), (0, -1), (-1, -0.52), (-1, 0.52), (0, 1))]
    hole = [p + t * (h - b) * 0.88 * y + s * (w - b) * x for x, y in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
    faces = [[2 * i, 2 * i + 1, 2 * j + 1, 2 * j] for i, j in ((i, (i + 1) % 6) for i in range(6))]
    for o in (0, 1):
        faces += strip([2 * (i % 6) + o for i in range(7)], [12 + i % 4 for i in range(5)], range(7), (0, 1, 3, 4, 6))
    solid(a, "a_chain", [tuple(q) for v in rim for q in (v + n * b * 0.55, v - n * b * 0.55)] + [tuple(q) for q in hole], faces)


def quads(p, q):
    """Четырёхугольники между двумя рядами из одинакового числа точек."""
    return [[p[i], p[i + 1], q[i + 1], q[i]] for i in range(len(p) - 1)]


def strip(p, q, tp, tq):
    """Треугольники между двумя ломаными с разным числом точек: p, q — номера вершин, tp, tq — места поперёк."""
    faces, i, j = [], 0, 0
    while i < len(p) - 1 or j < len(q) - 1:
        if j == len(q) - 1 or (i < len(p) - 1 and tp[i + 1] <= tq[j + 1]):
            faces.append([p[i], p[i + 1], q[j]])
            i += 1
        else:
            faces.append([p[i], q[j + 1], q[j]])
            j += 1
    return faces


# ── плечо ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def upper(a):
    """Рукав: гранёный шар у плеча, перехвачен ремнём, мешком висит над локтем."""
    a.group = "ArmUpperL"
    loft(a, ["a_sleeve"] * 2 + ["a_belt"] + ["a_sleeve"] * 3,
         [hoop(150, 184, 1582, 1618, 660, 0), hoop(118, 214, 1548, 1652, 692, 0), hoop(123, 219, 1543, 1657, 758, -0.4),
          hoop(121, 226, 1541, 1659, 777, -0.4), hoop(127, 245, 1538, 1663, 793, -0.5, puff=(0, 2, 5, 0, 0, 3, 0, 0), drop=(0, 4, -4, 0, 0, -4, 4, 0)),
          hoop(136, 247, 1544, 1660, 812, -0.62, puff=(2, -5, -2, 0, 0, -3, -4, 2), drop=(4, 8, -6, 0, 0, -6, 6, 0)), hoop(145, 254, 1540, 1662, 831, -0.45)], lid=False)


# ── предплечье ────────────────────────────────────────────────────────────────────────────────────────────────────────
# наруч: пять рёбер поперёк (спереди изнутри → назад): верх и низ
TOP = ((214, 1541, 813), (243, 1558, 801), (260, 1592, 787), (258, 1630, 797), (231, 1664, 823))
LOW = ((240, 1523, 908), (269, 1541, 913), (288, 1571, 919), (287, 1602, 926), (260, 1625, 934))
TORN = ((0, 837), (0.8, 833), (1.45, 835), (1.7, 848), (1.92, 840), (2.6, 850), (2.75, 844), (4, 866))  # (место, строка) рваной кромки


def guard(v, r, up=0.0):
    """Точка наруча: место поперёк 0–4, строка; up — над плитой."""
    i = min(int(v), 3)
    t, o = (Vector(q[i]).lerp(Vector(q[i + 1]), v - i) for q in (TOP, LOW))
    p = t.lerp(o, (r - t.z) / (o.z - t.z))
    return p + face(v, r) * up


def face(v, r):
    """Наружу от наруча; на ребре — между двумя гранями."""
    out = Vector()
    for i in {min(int(v - 0.01), 3), min(int(v + 0.01), 3)}:
        n = (Vector(TOP[i + 1]) - Vector(TOP[i])).cross(Vector(LOW[i]) - Vector(TOP[i])).normalized()
        out += n if n.x > 0 else -n
    return out.normalized()


def turn(x0, c0, c1, r, lean):
    """Край ремня: под наручем углы утоплены в его толщу — там грани не нужны."""
    q = hoop(x0, 262, c0, c1, r, lean)
    for i, v in ((2, 0.12), (3, 1.3), (4, 3.1), (5, 3.88)):
        q[i] = guard(v, r + (guard(v, r).x - (x0 + 262) / 2) * lean, -5)
    return q


# ремни обмотки, каждый верхним краем уходит под соседний: (отступ, столбцы, строка) верха и низа, наклон
STRAPS = (((154, 1546, 1658, 836), (160, 1542, 1659, 853), -0.32), ((162, 1545, 1653, 851), (170, 1539, 1652, 870), -0.45),
          ((172, 1543, 1646, 868), (180, 1537, 1645, 886), -0.28), ((182, 1541, 1638, 884), (190, 1535, 1636, 904), -0.42))


def fore(a):
    """Шар рукава в локте, четыре ремня обмотки внахлёст, наруч."""
    a.group = "ArmLowerL"
    x, c, r = ELBOW
    end = [Vector(p) for p in hoop(205, 262, 1543, 1628, 914, -0.34)]
    for i, v in ((2, 0.4), (3, 1.3), (4, 3.0), (5, 3.6)):
        end[i] = guard(v, LOW[int(v)][2] - 1, -5)
    loft(a, ["a_sleeve"] * 2 + ["a_wrapD"] * 2 + ["a_wrap"] * 2 + ["a_wrapD"] * 2 + ["a_wrap"] * 2,
         [hoop(x - 32, x + 25, c - 34, c + 34, r - 41, 0), hoop(x - 49, x + 38, c - 47, c + 49, r + 2, 0, k=0.34)]
         + [turn(*edge, lean) for top, low, lean in STRAPS for edge in (top, low)] + [end], (2, 3, 4), 2, lid=False)
    # наруч одной деталью: верх, рваная ступень, низ, изнанка
    v5, v9 = range(5), [v for v, _ in TORN]
    rows = [[guard(v, TOP[v][2], 4) for v in v5], [guard(v, q, 5) for v, q in TORN], [guard(v, q, 0.4) for v, q in TORN], [Vector(p) for p in LOW],
            [guard(v, LOW[v][2] - 2, -9) for v in v5], [guard(v, TOP[v][2] + 1, -5) for v in v5]]
    at, k = [], 0
    for row in rows:
        at.append(list(range(k, k + len(row))))
        k += len(row)
    faces = strip(at[0], at[1], v5, v9) + quads(at[1], at[2]) + strip(at[2], at[3], v9, v5) + quads(at[3], at[4]) + quads(at[4], at[5]) + quads(at[5], at[0])
    k = solid(a, "a_steel", [tuple(p) for row in rows for p in row], faces + [[q[0] for q in at], [q[-1] for q in at]])
    bm = a.parts[k][0]
    bm.verts.index_update()
    owner = [i for i, row in enumerate(at) for _ in row]
    kind = [(f, {owner[v.index] for v in f.verts}) for f in bm.faces]
    b_tint(a, k, "a_top", [f for f, u in kind if u == {0, 1}])
    b_tint(a, k, "a_rim", [f for f, u in kind if u in ({1, 2}, {3, 4}, {0, 5}) or len(u) > 2])
    for v, q, tilt in ((0.95, 817, -0.25), (2.4, 820, -0.25), (3.5, 832, -0.1)):
        cone(a, "a_spike", guard(v, q, 4), face(v, q) + Vector((0, 0, tilt)), 23, 14, 4, turn=0)
    for v, q, h in ((0.3, 822, 4), (0.45, 896, 0), (3.6, 918, 0)):
        cone(a, "a_stud", guard(v, q, h), face(v, q), 4.2, 7.0, 5)


# ── кулак ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def digit(a, path, t=9.0, sink=12.0, cut=0.78, front=None):
    """Палец в перчатке: крупные блоки по ломаной (точка, наружу, ширина), наружная грань у́же — между пальцами борозда;
    front — палец виден спереди: там своя грань и фаска (доля полуширины)."""
    rim = ((1, -sink), (cut, t), (-cut, t), (-1, -sink)) if front is None else ((1, -sink), (cut, t), (-front, t), (-1, t * 0.2), (-1, -sink))
    rings = [[Vector(p) + Vector((0, k * w / 2, 0)) + Vector(o).normalized() * h for k, h in rim] for p, o, w in path]
    loft(a, "a_finger", rings, (3,) if front is None else ())


def hand(a):
    """Кулак: шар запястья, ладонь, четыре пальца снизу вокруг рукояти, большой палец поверх, латунная накладка снаружи."""
    a.group = "HandL"
    x, c, r = WRIST
    loft(a, "a_glove", [hoop(x - 17, x + 17, c - 22, c + 20, r - 47, 0),
                        hoop(x - 33, x + 32, c - 52, c + 40, r + 2, 0), hoop(x - 27, x + 30, c - 56, c + 28, r + 24, 0)], lid=False)
    H(a, "a_glove", [(214, 1540, 940), (262, 1540, 938), (262, 1616, 944), (206, 1618, 944), (202, 1526, 962), (268, 1523, 956), (268, 1619, 960), (200, 1619, 960),
                     (206, 1530, 998), (268, 1525, 996), (264, 1610, 986), (198, 1610, 986)])
    for i, low in enumerate((1013, 1007, 1000, 991)):
        c, x0, x1 = 1529 + 20.5 * i, 213 - 6 * i, 268 - 2 * i
        path = [((x1, c, low - 36), (1, 0, 0), 23), ((x1 - 5, c, low), (0.75, 0, 0.7), 23), ((x0 + 8, c, low - 1), (-0.65, 0, 0.8), 23), ((x0 + 3, c, low - 40), (-1, 0, -0.2), 23)]
        digit(a, path, *((11, 12, 0.8, 0.45) if i == 0 else ()))
    # большой палец: два гранёных блока впереди рукояти, второй уходит вниз
    for mid, depth, corners in (((219, 945), 1512, ((221, 923), (239, 940), (218, 968), (196, 952))), ((205, 981), 1515, ((199, 957), (219, 963), (214, 1008), (190, 1000)))):
        H(a, "a_finger", [(x + (mid[0] - x) * k, c - (x - 205) * 0.25, r + (mid[1] - r) * k) for k, c in ((0, depth + 28), (0, depth + 7), (0.27, depth)) for x, r in corners])
    p = [Vector(q) for q in ((268, 1519, 935), (268, 1601, 942), (284, 1599, 995), (284, 1512, 987))]
    n = (p[1] - p[0]).cross(p[3] - p[0]).normalized()
    n = n if n.x > 0 else -n
    m = sum(p, Vector()) / 4
    k = loft(a, "a_brass", [[q - n * 9 for q in p], [q for q in p], [q + (m - q).normalized() * 6 + n * 4 for q in p]])
    bm = a.parts[k][0]
    bm.verts.index_update()
    b_tint(a, k, "a_rim", [f for f in bm.faces if {v.index // 4 for v in f.verts} == {1, 2}])
    for i, j, h, w in ((0.12, 0.2, 4, 6.5), (0.88, 0.22, 4, 6), (0.15, 0.76, 8, 7.5), (0.49, 0.76, 10, 8.5), (0.84, 0.76, 8, 7.5)):
        q = p[0].lerp(p[1], i).lerp(p[3].lerp(p[2], i), j)
        cone(a, "a_brassS", q + n * 4, n, h, w, 5 if h < 5 else 4, turn=0)


# ── крюк ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
# наружный и внутренний край на виде сбоку и сдвиг вбок, от хомута до тупого конца. Крюк стоит почти вдоль тела: чем дальше конец уходит
# к ноге, тем у́же просвет в три четверти, поэтому к ноге загнут только самый конец.
BEND = (((1344, 1062), (1360, 1098), 0), ((1303, 1083), (1323, 1112), 4), ((1277, 1113), (1304, 1129), 6), ((1271, 1152), (1300, 1151), 6),
        ((1291, 1186), (1316, 1171), 4), ((1340, 1199), (1343, 1177), 1), ((1398, 1187), (1389, 1166), -5))


def crook(a):
    """Латунный крюк: шестигранное сечение — наружная грань, два скоса, широкие бока; конец толстый и тупой."""
    x0, rings = rod(1352).x, []
    mid = [Vector((x0 + x, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)) for p, q, x in BEND]
    for i, ((c0, r0), (c1, r1), _) in enumerate(BEND):
        way = (mid[min(i + 1, len(mid) - 1)] - mid[max(i - 1, 0)]).normalized()
        out = OUT if i == 0 else (Vector((1, 0, 0)) - way * way.x).normalized()
        rings.append([Vector((mid[i].x, lerp(c1, c0, k), lerp(r1, r0, k))) + out * w for k, w in ((1, 6.5), (1, -6.5), (0.68, -13), (0, -7), (0, 7), (0.68, 13))])
    m = sum(rings[-1], Vector()) / 6
    rings.append([m + (p - m) * 0.6 + Vector((-2, 13, -8)) for p in rings[-1]])
    loft(a, "a_hook", rings)


def handle(a):
    """Рукоять: балка с канавкой, хомут, обмотка в кулаке, задний конец с прорезью."""
    beam = ((18, -14), (18, 14), (10, 14), (7, 8), (-7, 8), (-10, 14), (-18, 14), (-18, -14), (-10, -14), (-7, -8), (7, -8), (10, -14))
    k = loft(a, "a_red", [[rod(c, u * w, o * w) for u, o in beam] for c, w in ((1500, 0.94), (1380, 1))])
    bm = a.parts[k][0]
    bm.verts.index_update()
    b_tint(a, k, "a_redD", [f for f in bm.faces if {v.index % 12 for v in f.verts} <= {3, 4} or {v.index % 12 for v in f.verts} <= {9, 10}])
    H(a, "a_red", [tuple(rod(c, u, o)) for c in (1390, 1347) for u in (-25, 25) for o in (-20.5, 20.5)])
    for u, o in ((9, 20.5), (4, -20.5)):
        cone(a, "a_stud", rod(1368, u, o), OUT * o, 3.2, 8.0, 6)
    # обмотка гранёным конусом, витки — роспись; балка и задний конец у неё чуть у́же, чтобы углы не торчали сквозь витки
    wind = ((1666, 24.6), (GRIP.y, 25), (1493, 25))
    loft(a, "a_bind", [[rod(c + 6 * math.cos(t), w * math.cos(t), w * 0.94 * math.sin(t)) for t in (math.tau * (i + 0.5) / 6 for i in range(6))] for c, w in wind])
    # задний конец: насквозь — прямоугольная щель под цепь
    flat = ((1655, -16.5), (1655, 16.5), (1741, 19), (1747, -19), (1704, -7), (1704, 9), (1732, 9), (1732, -7))
    pts = [rod(c, u, o) for o in (14, -14) for c, u in flat]
    ring = [(i, (i + 1) % 4) for i in range(4)]
    side = [[i, j, 4 + j, 4 + i] for i, j in ring]
    wall = [[i + k, j + k, 8 + j + k, 8 + i + k] for k in (0, 4) for i, j in ring]
    solid(a, "a_red", [tuple(p) for p in pts], side + [[8 + i for i in reversed(f)] for f in side] + wall)


def hook(a):
    a.group = "Hook"
    handle(a)
    crook(a)
    # скоба цепи
    H(a, "a_chain", [tuple(rod(c, u, o)) for c in (1466, 1477) for u in (-22, 22) for o in (-18, 18)])


def droop(a):
    """Цепь спереди: от скобы провисшая дуга мелких звеньев уходит под пальцы. Своя часть: висит вниз, как бы ни держали крюк —
    поворот вокруг рукояти (`brute2_poses.pose`)."""
    a.group = "Loop"
    way = [Vector(p) for p in (rod(1472, -16, -16), (221, 1484, 1060), (217, 1500, 1084), (223, 1518, 1083), (234, 1531, 1058), (242, 1536, 1030), (245, 1536, 1008))]
    far = [0.0]
    for p, q in zip(way, way[1:]):
        far.append(far[-1] + (q - p).length)

    def sag(s):
        i = next(i for i in range(len(way) - 1) if s <= far[i + 1] or i == len(way) - 2)
        return way[i].lerp(way[i + 1], (s - far[i]) / (far[i + 1] - far[i]))

    for i in range(7):
        s = lerp(8, far[-1] - 8, i / 6)
        run = sag(s + 8) - sag(s - 8)
        link(a, sag(s), run, SAG if i % 2 == 0 else SAG.cross(run), 16, 9, 5.5)


def chain(a):
    """Цепь с заднего конца рукояти: верхнее звено — в щели, нижнее — круглое, плашмя к виду сбоку."""
    a.group = "Chain"
    x, c = rod(1723).xy
    for i in range(4):
        n = (0.15, 1, 0) if i % 2 == 0 else (1, 0.15, 0)
        link(a, (x, c, 924 + 26.5 * i), (0, 0, 1), n, *((20, 12, 8) if i < 3 else (19, 14.5, 7.5)))


PARTS = (upper, fore, hand, hook, droop, chain)
