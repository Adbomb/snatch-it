"""Барахольщик (босс 2, D142): низ — живот и таз, пояс с сумками, рваная юбка, ноги в железных наколенниках, тяжёлые сапоги.

Pelvis — купол живота вокруг точки сгиба (заходит в грудь), пояс с пряжкой, четыре сумки, медали, сзади кольцо и шар, бока юбки;
SkirtF, SkirtB — передняя и задняя полы, верх спрятан под поясом; LegUpper — штаны с шаром в тазу и шаром в колене, наколенник;
LegLower — голень: ремни, обмотка, щиток, бляхи; Foot — сапог, верх — шар внутри голени.
Ткань — одна деталь: лицо по точкам листа, рваный край, изнанка; швы рисует краска (sewn): стежки по разные стороны нитки, крестов нет;
заплаты на боках, строчка ремней, два нижних ремня голени и ромб медали — тоже краска.
Точки ног — в осях ноги (наружу, вперёд, строка), frame переводит в точки листа с разворотом носка.
Зависит от: boss_parts2.py, brute2_forms.py, brute2_paint.py.
"""

import copy
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import H, SIDES, V, basis, lerp  # noqa: E402

from brute2_forms import b_tint, lathe, solid  # noqa: E402
import brute2_paint as paint  # noqa: E402
from brute2_paint import KP  # noqa: E402

RUST = ("6E3E22", "361D10", "5C3C24")
CLOTH = {"l_belly": ("6B4C2E", "2E1D12", "9A7448", None, 0.1, 0.05), "l_canvas": ("996A40", "4A2A18", "CB9A62", None, 0.1, 0.0),
         "l_side": ("6C482C", "2E1B0E", "906A42", None, 0.1, 0.0), "l_red": ("7E3A35", "381618", "A6544A", None, 0.1, 0.0),
         "l_brown": ("64402C", "2E1A11", "94644A", None, 0.1, 0.0), "l_patch": ("523628", "2A1912", "745040", None, 0.12, 0.0),
         "l_in": ("2C1D13", "150D08", "42301F", None, 0.1, 0.0),
         "l_pants": ("52452B", "1F190E", "76643E", None, 0.1, 0.0), "l_belt": ("5E301F", "2A130B", "8E5636", None, 0.1, 0.0),
         "l_beltL": ("56301D", "26120A", "804E2D", None, 0.1, 0.0), "l_pouch": ("482B1B", "180C07", "6E472B", None, 0.1, 0.0),
         "l_flap": ("4E2D1B", "1F110A", "74482A", None, 0.1, 0.0), "l_wrap": ("5C3A26", "24130B", "8C5C3E", None, 0.12, 0.0),
         "l_strap": ("683826", "2C150D", "945C3C", None, 0.1, 0.0), "l_boot": ("5A3623", "24120B", "865438", None, 0.12, 0.0),
         "l_sole": ("5E3E2A", "24150D", "8C6040", None, 0.12, 0.0)}
METAL = {"l_knee": ("5A3A24", "1D100A", "C49C70", 0.45, RUST), "l_shin": ("4E3420", "1D110A", "7E5A34", 0.35, RUST), "l_toe": ("6E4C2E", "2A180C", "A88252", 0.3, RUST),
         "l_claw": ("5E4230", "1E120B", "8E6C4C", 0.3, RUST), "l_rivet": ("7C4E30", "24120A", "B48050", 0.15, RUST), "l_buckle": ("5A5047", "1E1814", "948878", 0.3, RUST),
         "l_iron": ("5C534A", "1C1612", "B4AA9C", 0.35, RUST), "l_ball": ("6C4830", "26150C", "CB9C70", 0.35, RUST),
         "l_gold": ("BC8C38", "5E4012", "FFE08C", 0.0, ("7A5428", "4A331C", "94692F"))}
HAND = {"l_belly": {"bald": 0.06, "edge": "8C6840", "fall": 0.3, "wear": 0.3, "vary": 0.25, "crease": 0.16, "pleat": (1.6, 1.6, 0.7), "grain": 0.1},
        "l_canvas": {"bald": 0.06, "edge": "F0CB90", "fall": 0.4, "wear": 0.7, "vary": 0.2, "crease": 0.2, "pleat": (3.2, 3.2, 0.5), "grain": 0.1},
        "l_side": {"bald": 0.0, "edge": "B08A58", "fall": 0.2, "wear": 0.4, "vary": 0.25, "grain": 0.14},
        "l_red": {"bald": 0.06, "edge": "CC7E6E", "fall": 0.4, "wear": 0.5, "vary": 0.2, "crease": 0.2, "pleat": (3.4, 3.4, 0.4), "grain": 0.08},
        "l_brown": {"bald": 0.06, "edge": "D09C70", "fall": 0.45, "wear": 0.6, "vary": 0.2, "crease": 0.18, "pleat": (3.4, 3.4, 0.4), "grain": 0.1},
        "l_patch": {"bald": 0.06, "edge": "9C785E", "fall": 0.3, "wear": 0.5, "vary": 0.25, "grain": 0.16},
        "l_pants": {"bald": 0.06, "edge": "6A5C38", "fall": 0.15, "wear": 0.2, "vary": 0.25, "crease": 0.16, "pleat": (1.2, 1.2, 3.2), "grain": 0.08, "sink": 0.1},
        "l_belt": {"bald": 0.06, "edge": "C48C5C", "wear": 0.6, "vary": 0.2, "wrinkle": 0.4, "under": 0.3},
        "l_beltL": {"bald": 0.06, "edge": "C48E5C", "wear": 0.6, "vary": 0.2, "wrinkle": 0.4, "under": 0.3},
        "l_pouch": {"bald": 0.04, "edge": "A8703F", "wear": 0.0, "vary": 0.4, "wrinkle": 0.3, "fall": 0.6, "under": 0.3},
        "l_flap": {"bald": 0.04, "edge": "B07848", "wear": 0.0, "vary": 0.4, "wrinkle": 0.0, "fall": 0.4, "under": 0.3},
        "l_wrap": {"bald": 0.06, "edge": "BC8258", "wear": 0.5, "vary": 0.25, "fall": 0.2},
        "l_strap": {"bald": 0.06, "edge": "CC9264", "wear": 0.8, "vary": 0.2, "wrinkle": 0.3, "under": 0.3},
        "l_boot": {"bald": 0.06, "edge": "B07C52", "wear": 0.5, "vary": 0.25, "wrinkle": 0.5, "fall": 0.4},
        "l_sole": {"bald": 0.06, "edge": "D0A070", "wear": 0.8, "vary": 0.25, "fall": 0.3},
        "l_knee": {"edge": "EAD4AE", "wear": 0.0, "shine": 0.2, "fall": 0.3, "vary": 0.7, "chip": 0.15, "grime": 0.8, "brush": 0.1},
        "l_shin": {"edge": "F0DEB4", "wear": 0.0, "shine": 0.0, "fall": -0.35, "vary": 0.5, "chip": 0.0, "grime": 0.6, "brush": 0.1},
        "l_toe": {"edge": "F6E4BC", "wear": 0.0, "shine": 0.0, "fall": 0.4, "vary": 0.5, "chip": 0.0, "grime": 0.8, "brush": 0.1},
        "l_claw": {"edge": "D8C098", "wear": 0.8, "shine": 0.1, "fall": 1.1, "chip": 0.0, "scratch": 0.0},
        "l_rivet": {"edge": "D8A86C", "wear": 0.3, "shine": 0.5, "chip": 0.0, "fall": 0.7},
        "l_buckle": {"edge": "F4ECDE", "wear": 0.9, "shine": 0.15, "fall": 0.6, "chip": 0.2, "line": 0.04},
        "l_iron": {"edge": "F4ECDE", "wear": 0.9, "shine": 0.5, "chip": 0.0, "line": 0.04},
        "l_ball": {"edge": "F6DCB4", "wear": 0.15, "shine": 0.3, "fall": 0.9, "chip": 0.0, "brush": 0.1},
        "l_gold": {"edge": "F6D478", "wear": 0.5, "shine": 0.35, "fall": 0.8, "vary": 0.3, "chip": 0.0, "brush": 0.08}}


# ── роспись поверх общей ──────────────────────────────────────────────────────────────────────────────────────────────
def frame(o, deg, s):
    """Оси ноги: (наружу, вперёд, строка) → точка листа; deg — разворот носка наружу."""
    k, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return lambda u, f, r: Vector((s * (o[0] + u * k + f * q), o[1] - f * k + u * q, r))


KNEE, SHIN, FOOT = ((97, 1606), 12), ((102, 1618), 12), ((102, 1618), 17)  # оси ноги: место, разворот носка
BUTTONS = ((1, 46, -34, 1138, (1, -0.35)), (-1, 47, -10, 1138, (1, 0.1)))  # бляхи у щиколотки: сторона, наружу, вперёд, строка, куда смотрит
# мягкие блики: точка, сжатие осей, радиусы «полный» и «нет», сила; круги на бляхах — середины
GLINT = {"l_ball": ((Vector((69, 1737, 901)), (1, 1, 1), 3, 23, 0.7),),
         "l_gold": ((Vector((72, 1455, 916)), (1, 1, 1), 5, 12, 0.95), (Vector((77, 1470, 935)), (1, 1, 1), 2, 9, 0.7))}
# резкие блики кистью: ломаная (вдоль, строка, полуширина); вдоль — по дуге от середины, у задника — отступ наружу
KNEE_GLEAM = (((-12, 1035, 0), (-5, 1027, 0.9), (5, 1020, 1.2), (12, 1016, 0)), ((-20, 1012, 0), (-9, 1019, 0.8), (3, 1022, 1.1), (15, 1030, 0)))
SHIN_GLEAM = ((-25, 1128, 0), (-12, 1124, 0.9), (4, 1121, 1.4), (18, 1118.5, 1.9), (28, 1119.5, 1.0), (44, 1122, 0))
TOE_GLEAM = ((-62, 1164, 0), (-44, 1160, 0.9), (-22, 1156.5, 1.6), (-6, 1153, 2.3), (8, 1155, 1.7), (24, 1159.5, 1.2), (38, 1157.5, 1.7), (54, 1161, 0))
HEEL_GLEAM = ((-21, 1159, 0), (-9, 1156.5, 1.5), (3, 1155.5, 1.1), (14, 1155, 0))
# пятна ржавчины: вдоль, строка, полуоси
SHIN_RUST = ((-23, 1092, 11, 7), (41, 1098, 10, 9), (88, 1112, 13, 8))
TOE_RUST = ((10, 1145, 26, 6), (-46, 1150, 13, 5), (62, 1148, 16, 6), (-30, 1175, 14, 5), (42, 1173, 16, 5))
HEEL_RUST = ((17, 1173, 16, 6),)
TRIM = {"l_knee": 0.2, "l_shin": 0.12, "l_toe": 0.12}  # стальная кромка: у наколенника борт острее, поэтому шире
STUDS = {}  # места заклёпок по краскам пластин: собирает stud, тень вокруг рисует forged
ROUND = {"l_shin": [(frame(*SHIN, 1)(e * (u + x * 4), f + y * 4, r), 10.6) for e, u, f, r, (x, y) in BUTTONS], "l_gold": [((85, 1470, 947), 13.2), ((69, 1455, 921), 12.6)]}
# швы: (ось, сторона) грани → ломаные (вдоль, строка); справа по ходу — нижний слой: на нём тень. Верхний и нижний швы сзади встречают дугу в разных местах, чтобы не вышел крест
SEAMS = {("y", -1): (((32, 899), (21, 922), (18, 951), (14, 970)), ((-7, 979), (13, 970), (30, 979), (50, 990)), ((-6, 1014), (-8, 954), (-45, 961)), ((-39, 1018), (-6, 1014)),
                     ((19, 1031), (44, 997)), ((-150, 958), (-116, 946), (-70, 933)), ((-85, 954), (-93, 990))),
         ("y", 1): (((-112, 928), (-46, 935), (-6, 943), (22, 955), (66, 960), (112, 934)), ((11, 886), (10, 950)),
                    ((-6, 943), (-5, 984)), ((-72, 939), (-73, 990)), ((80, 974), (113, 964))),
         ("x", 1): (((1640, 924), (1652, 956), (1700, 962)),), ("x", -1): (((1490, 949), (1518, 963), (1580, 951), (1642, 942), (1684, 937)),)}
# заплаты на боках: углы (столбец, строка) от верхнего ближнего вниз и по кругу, множитель цвета
PATCHES = {("x", 1): (((1560, 938), (1566, 968), (1606, 963), (1600, 932)), (0.4, 0.36, 0.5, 1)),
           ("x", -1): (((1590, 902), (1592, 938), (1622, 934), (1618, 899)), (0.62, 1.1, 0.8, 1))}
CLARET = (0.62, 0.3, 0.72, 1)  # бордовый клин на холсте сзади слева


def over(mat):
    """Кисть поверх готовой росписи: сама кисть, её цвет, место: отступ и строка листа."""
    q = paint.Brush(mat)
    x, _, z = q.split(q.at)
    return q, q.bsdf.inputs["Base Color"].links[0].from_socket, q.times(x, 1 / KP), q.add(q.times(z, -1 / KP), 1200)


def column(q):
    """Столбец листа (вид сбоку)."""
    return q.add(q.times(q.split(q.at)[1], 1 / KP), 1560)


def mirrored(q, x, r):
    """Место в точках листа, правый бок сложен с левым."""
    n = q.node("CombineXYZ")
    for name, v in (("X", q.math("ABSOLUTE", x)), ("Y", column(q)), ("Z", r)):
        q.put(n.inputs[name], v)
    return n.outputs["Vector"]


def lay(q, col):
    for name in ("Base Color", "Emission Color"):
        q.put(q.bsdf.inputs[name], col)


def cloth(mat, key):
    code, dark, light, _, brush, dirt = CLOTH[key]
    paint.hand_cloth(mat, code, dark, light, brush, dirt, HAND[key])


def along(q, u, r, p0, p1):
    """Место вдоль отрезка и поперёк него (вправо по ходу — плюс), длина."""
    n = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    ex, er = (p1[0] - p0[0]) / n, (p1[1] - p0[1]) / n
    du, dr = q.add(u, -p0[0]), q.add(r, -p0[1])
    return q.add(q.times(du, ex), q.times(dr, er)), q.add(q.times(du, -er), q.times(dr, ex)), n


def most(q, a, b):
    return b if a is None else q.math("MAXIMUM", a, b)


def boxed(q, draw, *flat):
    """Рисунок draw(кисть, *flat) → два числа в своей группе узлов: в общей схеме на тысячи узлов каждый новый узел ставится всё дольше."""
    tree = bpy.data.node_groups.new("brute_seam", "ShaderNodeTree")
    for i in range(len(flat)):
        tree.interface.new_socket(f"in{i}", in_out="INPUT", socket_type="NodeSocketFloat")
    tree.interface.new_socket("at", in_out="INPUT", socket_type="NodeSocketVector")
    for name in ("a", "b"):
        tree.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketFloat")
    inner = copy.copy(q)
    inner.nt = tree
    start, end = tree.nodes.new("NodeGroupInput"), tree.nodes.new("NodeGroupOutput")
    inner.at = inner.own = start.outputs["at"]
    for sock, x in zip(end.inputs, draw(inner, *start.outputs[: len(flat)])):
        tree.links.new(x, sock)
    box = q.node("Group", node_tree=tree)
    for sock, x in zip(box.inputs, (*flat, q.at)):
        q.put(sock, x)
    return box.outputs["a"], box.outputs["b"]


def seam(q, u, r, path, step=6.6, long=8.0, fine=False):
    """Шов: нитка и тень под верхним слоем. Стежки косые, через один по разные стороны шва: ни один его не пересекает — крестов нет;
    у концов шва стежков нет, чтобы не легли на соседний шов. fine — стежки вдвое тоньше, длина и наклон вразнобой."""
    thread = shade = None
    wave = q.mid(q.noise(5.0, move=16, detail=1.0, src=q.at), 3.0)
    for p0, p1 in zip(path, path[1:]):
        t, e, n = along(q, u, r, p0, p1)
        e = q.add(e, wave)
        span = q.times(q.smooth(t, -0.6, 0.2), q.smooth(t, n + 0.6, n - 0.2))
        i = q.math("FLOOR", q.times(t, 1 / step))
        luck, turn = (q.math("FRACT", q.times(q.math("SINE", q.add(q.times(i, w), p0[0] * 0.37 + p0[1] * 0.11)), 437.58)) for w in (12.99, 78.23))
        h = q.times(e, q.add(1.0, q.times(q.math("FLOORED_MODULO", i, 2.0), -2.0)))
        f = q.add(q.times(q.add(q.math("FRACT", q.times(t, 1 / step)), -0.5), step), q.times(h, q.mid(turn, 1.4 if fine else 0.9)))
        tip = q.smooth(q.add(h, q.times(luck, (-0.7 if fine else -0.45) * long)), long * 0.6 + 0.6, long * 0.6 - 0.6)
        stitch = q.times(q.smooth(q.math("ABSOLUTE", f), *((0.65, 0.3) if fine else (1.15, 0.6))), q.times(q.smooth(h, -0.4, 0.4), tip))
        if p0 == path[0] != path[-1]:
            stitch = q.times(stitch, q.smooth(t, 4.6, 5.4))
        if p1 == path[-1] != path[0]:
            stitch = q.times(stitch, q.smooth(t, n - 4.6, n - 5.4))
        thread = most(q, thread, q.times(span, q.math("MAXIMUM", stitch, q.smooth(q.math("ABSOLUTE", e), 0.95, 0.5))))
        shade = most(q, shade, q.times(span, q.times(q.smooth(e, -0.5, 0.3), q.smooth(e, 6.0, 0.5))))
    return thread, shade


def border(q, u, r, quad):
    """Расстояние до края выпуклого контура: внутри — минус."""
    out = None
    for p0, p1 in zip(quad, quad[1:] + quad[:1]):
        out = most(q, out, along(q, u, r, p0, p1)[1])
    return out


def folds(q, col, scale, shift, dark, light, k, move=12, src=None, crest=(0.03, 0.14)):
    """Складки: рельеф из шума, освещённый со стороны shift: светлый скат и тёмный скат рядом. crest — от какой крутизны светлеет скат."""
    a, b = (q.noise(scale, move=move, detail=0.0, warp=0.3, src=p) for p in (src or q.at, q.vec("ADD", src or q.at, shift)))
    d = q.math("SUBTRACT", a, b)
    col = q.mix(q.times(q.smooth(d, -0.015, -0.12), k), col, dark)
    return q.mix(q.times(q.smooth(d, *crest), q.times(k, 0.7)), col, light)


def line(q, x, r, p0, p1, wide):
    """Полоса шириной wide вдоль отрезка."""
    t, e, n = along(q, x, r, p0, p1)
    return q.times(q.times(q.smooth(t, -0.3, 0.3), q.smooth(t, n + 0.3, n - 0.3)), q.smooth(q.math("ABSOLUTE", e), wide / 2 + 0.5, wide / 2 - 0.5))


def sewn(mat, key):
    """Юбка: общая ткань, складки от пояса, швы и заплаты, вытертый край с тёмными надрывами. Бок (l_side) темнее переда, свои складки."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    c = column(q)
    nx, ny, _ = q.split(q.n)
    side = q.smooth(q.math("ABSOLUTE", nx), 0.35, 0.65) if key == "l_side" else 0.0
    if key == "l_side":
        col = q.mix(side, q.mix(1.0, col, (1.42, 1.42, 1.42, 1), "MULTIPLY"), flank_folds(q, col, c, r))
    col = folds(q, col, (3.6, 3.6, 0.3), (-0.08, -0.08, 0.03), CLOTH[key][1], CLOTH[key][2], q.times(q.add(1.0, q.times(side, -1)), 0.5))
    flank = q.math("GREATER_THAN", q.math("ABSOLUTE", nx), q.math("ABSOLUTE", ny))
    thread = shade = None
    for (axis, way), paths in SEAMS.items():
        u, n = (x, ny) if axis == "y" else (c, nx)
        face = q.times(q.math("GREATER_THAN", q.times(n, way), 0.03), flank if axis == "x" else q.math("SUBTRACT", 1.0, flank))
        paths = list(paths)
        if (axis, way) in PATCHES:
            quad, tint = PATCHES[axis, way]
            col = q.mix(q.times(face, q.smooth(border(q, u, r, quad), 0.5, -0.5)), col, tint, "MULTIPLY")
            paths.append(quad + quad[:1])
        if (axis, way) == ("x", 1) and key == "l_side":
            col = q.mix(q.times(face, q.smooth(border(q, u, r, ((1640, 880), (1640, 924), (1652, 956), (1700, 962), (1700, 880))), 0.5, -0.5)), col, CLARET, "MULTIPLY")
        for path in paths:
            a, b = boxed(q, lambda *flat: seam(*flat, path, fine=axis == "x"), u, r)  # noqa: B023 — вызов сразу
            thread, shade = most(q, thread, q.times(a, face)), most(q, shade, q.times(b, face))
    col = q.mix(q.times(shade, 0.5), col, q.mix(1.0, col, "5A3A34", "MULTIPLY"))
    raw, _ = q.edge(0.03)
    worn = q.add(0.25, q.times(q.smooth(q.noise(3.0, move=5, detail=1.0), 0.42, 0.55), 0.75))
    col = q.mix(q.times(q.times(q.smooth(raw, 0.4, 0.75), worn), 0.35 if key == "l_side" else 0.7), col, HAND[key]["edge"])
    if key == "l_side":
        col = q.mix(q.times(slits(q, c, r), 0.92), col, "1C0F08")
    else:
        broad, _ = q.edge(0.085)
        tear = q.smooth(q.add(broad, q.mid(q.noise((12, 12, 1.6), move=44, detail=0.0, src=q.at), 1.9)), 0.74, 0.82)
        col = q.mix(q.times(tear, 0.9), col, "1A0E08")
    lay(q, q.mix(q.times(thread, 0.94), col, q.mix(flank, "1A0C08", "2C160C")))


# складки бока: ломаная (строка, столбец), ширина тени внизу
FLANK_FOLDS = ((((884, 1600), (925, 1612), (992, 1618)), 15), (((915, 1548), (950, 1536), (992, 1530)), 13), (((915, 1652), (992, 1664)), 14))


def flank_folds(q, col, c, r):
    """Бок юбки: три складки — край тени чёткий, рядом светлый гребень; снизу на треть высоты грязь."""
    for path, wide in FLANK_FOLDS:
        v = q.add(c, q.times(track(q, r, path), -1), q.mid(q.noise(3.0, move=61, detail=1.0, src=q.at), 5))
        w = track(q, r, ((path[0][0], 2.0), (path[-1][0], wide)))
        top = q.smooth(r, path[0][0], path[0][0] + 16)
        dark = q.times(q.smooth(v, -0.4, 0.4), q.math("SUBTRACT", 1.0, q.math("MINIMUM", q.math("DIVIDE", v, w), 1.0)))
        col = q.mix(q.times(q.times(q.smooth(v, -7, -1), q.smooth(v, 0.4, -0.4)), q.times(top, 0.45)), col, CLOTH["l_side"][2])
        col = q.mix(q.times(dark, q.times(top, 0.8)), col, "26140A")
    mud = q.add(r, q.mid(q.noise((3.4, 3.4, 1.6), move=63, detail=2.0, src=q.at), 46))
    return q.mix(q.times(q.smooth(mud, 946, 976), 0.68), col, "2A190E")


def slits(q, c, r):
    """Короткие надрывы от рваного края вверх, вразнобой."""
    near, _ = q.edge(0.11)
    t = q.times(q.add(c, q.times(r, 0.12)), 1 / 7.5)
    i = q.math("FLOOR", t)
    luck, turn = (q.math("FRACT", q.times(q.math("SINE", q.times(i, w)), 437.58)) for w in (12.99, 78.23))
    f = q.times(q.math("ABSOLUTE", q.add(q.math("FRACT", t), -0.5, q.mid(turn, 0.4))), 7.5)
    deep = q.add(near, q.times(luck, -0.55))
    return q.times(q.times(q.smooth(f, 1.0, 0.5), q.times(q.math("GREATER_THAN", turn, 0.3), q.math("GREATER_THAN", r, 930))), q.smooth(deep, 0.12, 0.18))


def belly(mat, key):
    """Живот: холст в складках, бордовые лямки (застёжка — на рубахе)."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    col = folds(q, col, (2.2, 2.2, 2.6), (-0.08, 0, 0.08), CLOTH[key][1], CLOTH[key][2], 0.45)
    front = q.smooth(q.split(q.n)[1], -0.2, -0.5)
    for x0, wide, code in ((-55, 17, "5E2826"), (55, 17, "5E2826"), (3, 8, "502320")):
        d = q.math("ABSOLUTE", q.add(x, -x0))
        col = q.mix(q.times(front, q.smooth(d, wide / 2 + 2.4, wide / 2 + 0.6)), col, "24110C")
        col = q.mix(q.times(front, q.smooth(d, wide / 2 + 0.3, wide / 2 - 0.3)), col, code)
    lay(q, col)


def pants(mat, key):
    """Штаны: крупные косые заломы, над коленом гуще."""
    cloth(mat, key)
    q, col, _, _ = over(mat)
    lean = q.node("VectorRotate", rotation_type="X_AXIS")
    q.put(lean.inputs["Vector"], q.at)
    q.put(lean.inputs["Angle"], -0.35)
    col = folds(q, col, (0.7, 0.7, 2.9), (-0.02, 0.02, 0.09), CLOTH[key][1], CLOTH[key][2], 0.8, src=lean.outputs["Vector"], crest=(0.11, 0.17))
    lay(q, col)


def wraps(mat, key):
    """Голень: мятая обмотка, поверх — два ремня накось."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    c, x = q.add(q.times(q.split(q.at)[1], 1 / KP), -52), q.add(q.math("ABSOLUTE", x), -100)
    col = folds(q, col, (0.8, 0.8, 4.2), (-0.02, 0.0, 0.08), CLOTH[key][1], CLOTH[key][2], 1.0)
    for r0, wide, kx, ky in ((1111, 15, 0.03, 0.05), (1132, 12, 0.02, -0.09)):
        e = q.add(r, -r0, q.times(x, kx), q.times(c, ky))
        d = q.math("ABSOLUTE", e)
        col = q.mix(q.times(q.times(q.smooth(e, wide / 2 + 6, wide / 2), q.smooth(e, -wide / 2 - 3, -wide / 2)), 0.85), col, "190C07")
        band = q.mix(q.smooth(q.add(e, q.mid(q.noise(3.0, move=9, detail=2.0), 9)), wide / 2, -wide / 2), "542B1C", "824C30")
        band = q.mix(q.times(q.smooth(e, 1 - wide / 2, 0.2 - wide / 2), 0.8), band, HAND["l_strap"]["edge"])
        col = q.mix(q.smooth(d, wide / 2 + 0.3, wide / 2 - 0.3), col, band)
    lay(q, col)


def belts(mat, key):
    """Пояс и ремень под коленом: прошитые кромки; сзади пояс темнее — там тень рюкзака."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    y = column(q)
    v = q.add(r, -BELT[0], q.times(q.add(y, -1474), (BELT[0] - BELT[1]) / 224))
    d = q.add(q.math("ABSOLUTE", v), -14.5) if key == "l_belt" else q.add(q.math("ABSOLUTE", q.add(r, -1071)), -15)
    col = q.mix(q.times(q.times(q.smooth(d, -4.4, -3.8), q.smooth(d, -2.6, -3.2)), 0.75), col, "1C0C07")
    col = q.mix(q.times(q.times(q.smooth(d, -3.0, -2.4), q.smooth(d, 0.4, 0.0)), 0.25), col, HAND[key]["edge"])
    if key == "l_belt":
        col = q.mix(q.times(q.smooth(y, 1600, 1690), 0.6), col, q.mix(1.0, col, "8A6A5E", "MULTIPLY"))
        place = mirrored(q, x, r)
        for o, yaw in BAGS:  # латунная пуговица на язычке сумки
            p = satchel(1, o, yaw)(0, 21, 893)
            d, shine = (q.vec("DISTANCE", place, tuple(p + Vector(e))) for e in ((0, 0, 0), (0.6, -1, -1.6)))
            col = q.mix(q.smooth(d, 5.8, 5.0), col, "1E0F07")
            col = q.mix(q.smooth(d, 4.6, 4.0), col, q.mix(q.smooth(shine, 4.6, 0.8), "8A6426", "F0CC74"))
    lay(q, col)


def boots(mat, key):
    """Голенище: два прошитых шва дугой за железным носком."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    y = column(q)
    f = q.add(q.times(q.add(q.math("ABSOLUTE", x), -102), 0.292), q.times(q.add(y, -1618), -0.956), q.times(q.add(r, -1183), 0.3))
    for f0 in (9, -7):
        d = q.add(f, -f0)
        col = q.mix(q.times(q.times(q.smooth(d, -3.4, -0.4), q.smooth(d, 0.3, -0.3)), 0.8), col, "1C0D07")
        col = q.mix(q.times(q.times(q.smooth(d, -0.2, 0.4), q.smooth(d, 2.0, 1.2)), 0.6), col, HAND[key]["edge"])
    lay(q, col)


BAGS = (((121, 1556), 28), ((117, 1651), -24))  # сумки: середина (отступ, столбец), разворот; у передней место под поднятый наколенник


def satchel(s, o, yaw):
    """Оси сумки: (вдоль пояса, наружу, строка) → точка листа; низ отставлен наружу."""
    k, q = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def at(t, n, r):
        n += (r - 850) * 0.15
        return Vector((s * (o[0] + t * q + n * k), o[1] + t * k - n * q, r))
    return at


def bag_axes(q, x, y, r, o, yaw):
    """Те же оси в росписи: место вдоль пояса и наружу; x — без стороны."""
    k, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    dx, dy = q.add(x, -o[0]), q.add(y, -o[1])
    return q.add(q.times(dx, s), q.times(dy, k)), q.add(q.times(dx, k), q.times(dy, -s), q.times(q.add(r, -850), -0.15))


def rubbed(q, col, code, k):
    """Потёртость по сгибам кожи: широкая, рваная, местами сходит на нет."""
    raw, sun = q.edge(0.13, 8)
    near = q.add(raw, q.mid(q.noise(5.5, move=51, detail=3.0), 0.2))
    some = q.add(0.25, q.times(q.smooth(q.noise(1.9, move=53, detail=1.0), 0.4, 0.55), 0.75))
    return q.mix(q.times(q.times(q.smooth(near, 0.07, 0.16), some), q.times(q.add(0.4, q.times(sun, 0.6)), k)), col, code)


def bag(mat, key):
    """Сумка: щель под клапаном и низ почти чёрные; на узком боку клапан виден с торца — светлая дуга, под ней тёмная щель и стенка."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    y = column(q)
    nx, ny, _ = q.split(q.n)
    nx, x = q.times(nx, q.math("SIGN", x)), q.math("ABSOLUTE", x)
    col = rubbed(q, col, HAND[key]["edge"], 0.75)
    col = q.mix(q.times(q.smooth(q.add(r, q.mid(q.noise(3.0, move=55, detail=1.0), 12)), 912, 938), 0.8), col, "170B06")
    for o, yaw in BAGS:
        k, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        e = -1 if yaw > 0 else 1
        t, n = bag_axes(q, x, y, r, o, yaw)
        here = q.smooth(q.math("ABSOLUTE", t), 42, 40)
        gap = q.add(r, -902, q.times(q.math("ABSOLUTE", t), 14 / 33))  # ниже края клапана
        col = q.mix(q.times(q.times(here, q.smooth(n, 8, 11)), q.times(q.smooth(gap, 9, 1), 0.85)), col, "120804")
        end = q.times(q.smooth(q.times(q.add(q.times(nx, s), q.times(ny, k)), e), 0.6, 0.8), q.smooth(q.times(t, e), 25, 28))
        dn, dr = q.add(q.math("ABSOLUTE", q.add(n, 1)), -5), q.math("MAXIMUM", q.add(864, q.times(r, -1)), 0.0)
        d = q.math("SQRT", q.add(q.math("POWER", q.math("MAXIMUM", dn, 0.0), 2.0), q.times(dr, dr)))  # до скруглённого верха стенки
        col = q.mix(q.times(end, q.smooth(d, 6.2, 7.2)), col, q.mix(q.smooth(r, 915, 850), "3E2416", "7A4C2C"))
        col = q.mix(q.times(end, q.times(q.smooth(d, 3.4, 4.4), q.smooth(d, 7.0, 6.2))), col, "140804")
        col = q.mix(q.times(end, q.times(q.smooth(q.math("ABSOLUTE", q.add(n, -1.5)), 1.5, 0.7), q.times(q.smooth(r, 866, 872), 0.45))), col, HAND[key]["edge"])
    lay(q, col)


FLAP_FOLDS = (((-33, 873, 0), (-20, 867.5, 0.8), (-2, 864.5, 0.5), (14, 865, 0)), ((9, 888, 0), (18, 884, 0.7), (27, 880, 0.8), (33, 879, 0)))


def cover(mat, key):
    """Клапан сумки: сгибы кожи поперёк, пятно грязи, вытертые рёбра."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    y, x = column(q), q.math("ABSOLUTE", x)
    blot = q.smooth(q.noise(2.1, move=57, detail=2.0, warp=0.4), 0.53, 0.57)
    col = q.mix(q.times(blot, 0.55), col, "2C190E")
    for o, yaw in BAGS:
        t, n = bag_axes(q, x, y, r, o, yaw)
        face = q.times(q.smooth(q.math("ABSOLUTE", t), 38, 36), q.smooth(n, 10, 13))
        drop = q.add(r, q.mid(q.luck, 6), q.mid(q.noise(3.0, move=59, detail=1.0, src=q.at), 6))
        for path in FLAP_FOLDS:
            spot, e = gleam(q, t, drop, path)
            ends = q.times(q.smooth(t, path[0][0] + 2, path[0][0] + 7), q.smooth(t, path[-1][0] - 2, path[-1][0] - 7))
            under = q.times(q.smooth(q.math("ABSOLUTE", q.add(e, -2.2)), 1.7, 0.7), ends)
            col = q.mix(q.times(q.times(under, face), 0.2), col, HAND[key]["edge"])
            col = q.mix(q.times(q.times(spot, face), 0.7), col, "1E0F08")
    lay(q, rubbed(q, col, HAND[key]["edge"], 0.9))


# ── роспись железа ────────────────────────────────────────────────────────────────────────────────────────────────────
def track(q, x, rows):
    """Ломаная: значение в месте x между узлами (место, значение)."""
    out = rows[0][1]
    for (x0, v0), (x1, v1) in zip(rows, rows[1:]):
        n = q.node("MapRange")
        q.put(n.inputs["Value"], x)
        for name, v in (("From Min", x0), ("From Max", x1), ("To Min", 0.0), ("To Max", v1 - v0)):
            n.inputs[name].default_value = v
        out = q.add(out, n.outputs["Result"])
    return out


def gleam(q, u, r, rows, more=0.0):
    """Мазок с резким краем вдоль ломаной (место, строка, полуширина); more — шире на столько. Возвращает мазок и место поперёк: ниже — плюс."""
    e = q.add(r, q.times(track(q, u, [(p, v) for p, v, _ in rows]), -1))
    d = q.add(q.math("ABSOLUTE", e), q.times(track(q, u, [(p, w + more if w else -0.6) for p, _, w in rows]), -1))
    return q.smooth(d, 0.45, -0.45), e


def broken(q, k):
    """Сила блика вразнобой: от почти ничего до k — на левой и правой ноге по-своему."""
    return q.times(q.smooth(q.noise(2.4, move=57, detail=2.0, src=q.at), 0.38, 0.62), k)


def leg_axes(q, x, o, deg):
    """Оси ноги в росписи, обе ноги разом: наружу и вперёд."""
    k, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    dx, dc = q.add(q.math("ABSOLUTE", x), -o[0]), q.add(column(q), -o[1])
    return q.add(q.times(dx, k), q.times(dc, s)), q.add(q.times(dx, s), q.times(dc, -k))


def around(q, u, f):
    """Место по дуге вокруг ноги от середины передка, около точки листа на единицу."""
    return q.times(q.math("ARCTAN2", u, f), 66.0)


def rim(q, arc, r, top, low):
    """Расстояние до края гнутого щитка; top, low — точки верхнего и нижнего края (наружу, вперёд, строка), боковые края между их концами."""
    top, low = ([(66.0 * math.atan2(u, f), row) for u, f, row in line] for line in (top, low))
    out = q.math("MINIMUM", q.add(r, q.times(track(q, arc, top), -1)), q.add(track(q, arc, low), q.times(r, -1)))
    for i, way in ((0, 1), (-1, -1)):
        line = track(q, r, sorted(((top[i][1], top[i][0]), (low[i][1], low[i][0]))))
        out = q.math("MINIMUM", out, q.times(q.add(arc, q.times(line, -1)), way))
    return out


def rusty(q, col, u, r, spots, here):
    """Пятна ржавчины, край рваный и чёткий."""
    rag = q.mid(q.noise(3.6, move=65, detail=3.0, src=q.at, warp=0.6), 3.4)
    for u0, r0, a, b in spots:
        d = q.add(q.math("SQRT", q.add(q.math("POWER", q.times(q.add(u, -u0), 1 / a), 2.0), q.math("POWER", q.times(q.add(r, -r0), 1 / b), 2.0))), rag)
        col = q.mix(q.times(q.times(q.smooth(d, 1.04, 0.96), here), 0.8), col, q.mix(q.smooth(q.noise(5.0, move=67), 0.35, 0.65), "4A2412", "78401F"))
    return col


def knee(q, col, x, r):
    """Наколенник: рыжие пятна, светлая верхняя грань и два косых блика на ней."""
    u, f = leg_axes(q, x, *KNEE)
    arc = around(q, u, f)
    col = q.mix(q.times(q.smooth(q.noise(2.9, move=33, detail=2.0, warp=0.5), 0.55, 0.6), 0.5), col, q.mix(1.0, col, "B06A48", "MULTIPLY"))
    face = q.times(q.times(q.smooth(arc, -16, -13), q.smooth(arc, 18, 15)), q.smooth(q.add(r, q.mid(q.noise(3.4, move=73, detail=2.0, src=q.at), 6)), 1041, 1038))
    col = q.mix(q.times(face, 0.4), col, "A07A52")
    for path, side in zip(KNEE_GLEAM, (q.smooth(x, 5, -5), q.smooth(x, -5, 5))):  # царапины на коленях разные
        col = q.mix(q.times(q.times(gleam(q, arc, r, path)[0], side), 0.6), col, "C8AA7C")
    return col, rim(q, arc, r, KNEE_PLATE[0], KNEE_PLATE[-1])


def guard(q, col, x, r):
    """Щиток голени: тёмная бронза, к отгибу внизу теплее, три пятна ржавчины, один резкий блик по отгибу."""
    u, f = leg_axes(q, x, *SHIN)
    arc = around(q, u, f)
    run = q.noise((5.5, 5.5, 0.7), move=7, detail=1.0, warp=0.2, src=q.at)  # следы молота сверху вниз
    col = q.mix(q.times(q.smooth(run, 0.5, 0.6), 0.12), col, "2A160B")
    col = q.mix(q.times(q.smooth(run, 0.45, 0.37), 0.12), col, "94582C")
    col = q.mix(q.times(q.smooth(r, 1104, 1122), 0.4), col, "7E5A32")
    col = q.mix(q.times(q.smooth(r, 1104, 1078), 0.5), col, "26180E")
    edge = rim(q, arc, r, SHIN_PLATE[:7], SHIN_PLATE[14:7:-1])
    col = rusty(q, col, arc, r, SHIN_RUST, q.smooth(edge, 0, 1))
    spot, e = gleam(q, arc, r, SHIN_GLEAM)
    rise = q.times(q.smooth(q.add(e, q.times(q.noise((9, 9, 0.5), move=75, detail=1.0, src=q.at), 16)), 0, 4), q.smooth(e, 0.4, -0.4))  # штрихи вверх от блика
    col = q.mix(q.times(q.times(rise, q.smooth(q.math("ABSOLUTE", q.add(arc, -8)), 36, 14)), 0.4), col, "A47C48")
    return q.mix(q.times(spot, broken(q, 0.55)), col, "D8BE8E"), edge


def cap(q, col, x, r):
    """Носок и задник: блик ломаной по перелому, над ним светлая плоскость, под ним тёмная, выше — рыжие пятна. Край — только к коже."""
    u, f = leg_axes(q, x, *FOOT)
    arc = around(q, u, q.add(f, -20))
    for way, path, spots, here in ((arc, TOE_GLEAM, TOE_RUST, q.smooth(f, 4, 8)), (u, HEEL_GLEAM, HEEL_RUST, q.smooth(f, -20, -24))):
        spot, e = gleam(q, way, r, path)
        halo, _ = gleam(q, way, r, path, 1.2)
        flat = q.times(here, q.add(0.35, q.times(q.smooth(q.math("ABSOLUTE", way), 78, 44), 0.65)))
        col = q.mix(q.times(q.times(q.times(q.smooth(e, -17, -1), q.smooth(e, 0.4, -0.4)), flat), 0.75), col, "9C784A")
        col = q.mix(q.times(q.times(q.times(q.smooth(e, 24, 2), q.smooth(e, -0.4, 0.4)), flat), 0.75), col, "3E2516")
        col = rusty(q, col, way, r, spots, here)
        col = q.mix(q.times(halo, q.times(here, 0.7)), col, "B08A58")
        col = q.mix(q.times(q.times(spot, here), broken(q, 0.6)), col, "E0C694")
    toe = q.add(f, q.times(track(q, r, ((1136, 36), (1161, 31), (1183, 22))), -1))
    heel = q.times(q.add(r, q.times(track(q, f, ((-77, 1144), (-65, 1152), (-36, 1183))), -1)), 0.75)
    return col, q.math("MAXIMUM", q.add(q.mix(q.math("GREATER_THAN", f, 0), heel, toe), 0), q.times(q.smooth(r, 1173, 1177), 40))


def forged(mat, key):
    """Гнутое железо и бронза: свет, ржавчина и блики, круг на бляхах, последней — общая стальная кромка пластин."""
    code, dark, light = METAL[key][:3]
    paint.hand_metal(mat, *METAL[key], HAND[key])
    q, col, x, r = over(mat)
    edge = HAND[key]["edge"]
    place = mirrored(q, x, r)
    b = q.node("Bevel", samples=8)
    b.inputs["Radius"].default_value = 0.3
    lit = q.vec("DOT_PRODUCT", b.outputs["Normal"], tuple(Vector((-0.42, -0.72, 0.55)).normalized()))
    edged = None
    if key in TRIM:
        col, edged = {"l_knee": knee, "l_shin": guard, "l_toe": cap}[key](q, col, x, r)
    else:
        blot = q.smooth(q.noise(2.6, move=19, detail=1.0, warp=0.4), 0.46, 0.51)
        col = q.mix(q.times(q.times(q.smooth(lit, 0.7, 1.0), q.add(0.3, q.times(blot, 0.7))), 0.4), col, light)
    for p, squash, near, far, k in GLINT.get(key, ()):
        ragged = q.mid(q.noise(3.4, move=7, detail=1.0, warp=0.8), far * (1.2 if far > 20 else 0.3))
        d = q.add(q.vec("LENGTH", q.vec("MULTIPLY", q.vec("SUBTRACT", place, tuple(p)), squash)), ragged)
        col = q.mix(q.times(q.smooth(d, far, near), k), col, light)
        col = q.mix(q.times(q.smooth(d, near, near - 9), k * 0.55), col, edge)
        col = q.mix(q.times(q.smooth(d, far * 0.95, far * 1.7), 0.65), col, q.mix(1.0, col, "5C3A2A", "MULTIPLY"))
    field, heart = (dark, code) if key == "l_gold" else (code, light)
    for p, r0 in ROUND.get(key, ()):  # круглая бляха: выпуклая середина в тёмной канавке
        d = q.vec("DISTANCE", place, tuple(p))
        col = q.mix(q.times(q.smooth(d, r0, r0 - 1), 0.75), col, q.mix(q.smooth(q.add(lit, q.times(q.add(r, -p[2]), -0.05)), -0.2, 1.0), field, heart))
        col = q.mix(q.times(q.smooth(d, r0 + 1.6, r0 + 0.8), q.smooth(d, r0 - 0.8, r0)), col, "4A2A0C" if key == "l_gold" else "1A0F09")
    if key == "l_gold":  # ромб на медали: светлый, в тёмной обводке
        d = q.add(q.times(q.math("ABSOLUTE", q.add(q.math("ABSOLUTE", x), -85)), 1 / 8), q.times(q.math("ABSOLUTE", q.add(r, -947)), 1 / 10))
        col = q.mix(q.smooth(d, 1.2, 1.08), col, dark)
        col = q.mix(q.smooth(d, 0.96, 0.84), col, q.mix(q.smooth(r, 953, 940), "BE8A34", "F4D070"))
    for p in sorted(STUDS.get(key, ())):
        col = q.mix(q.times(q.smooth(q.vec("DISTANCE", place, p), 10.4, 7.0), 0.8), col, dark)
    if key == "l_gold":
        raw, sun = q.edge(0.06)
        free = q.smooth(q.ao(0.07), 0.6, 0.9)
        worn = q.add(0.55, q.times(q.smooth(q.noise(4.5, move=23, detail=2.0), 0.4, 0.55), 0.45))
        col = q.mix(q.times(q.times(q.smooth(raw, 0.15, 0.21), q.times(free, worn)), q.add(0.3, q.times(sun, 0.65))), col, edge)
    if edged is not None:  # сталь — только по краю пластины, пологие изломы внутри чистые
        col = q.mix(q.smooth(edged, 12, 8), col, paint.iron_trim(q, col, TRIM[key]))
    lay(q, col)


def rivets(mat, key):
    """Заклёпка: круглая тёмная кромка, ровная шляпка, блик сверху — рисунок прячет грани."""
    code, dark, light = METAL[key][:3]
    paint.hand_metal(mat, *METAL[key], HAND[key])
    q, _, x, r = over(mat)
    place = mirrored(q, x, r)
    rim = shine = None
    for p in sorted(set().union(*STUDS.values())):
        a, b = (q.vec("DISTANCE", place, o) for o in (p, (p[0], p[1], p[2] - 2.2)))
        rim, shine = (o if m is None else q.math("MINIMUM", m, o) for m, o in ((rim, a), (shine, b)))
    col = q.mix(q.smooth(shine, 5.6, 2.2), code, light)
    col = q.mix(q.times(q.smooth(shine, 2.6, 1.0), 0.6), col, HAND[key]["edge"])
    lay(q, q.mix(q.smooth(rim, 5.2, 6.4), col, dark))


TREAD = ((86, 9), (58, 11), (28, 11), (-34, 10), (-60, 9))  # полосы протектора: середина вперёд от щиколотки, полуширина


def treads(mat, key):
    """Подошва: прорези протектора по нижнему краю, выемка перед каблуком; снизу кант и пять поперечных полос."""
    cloth(mat, key)
    q, col, x, r = over(mat)
    below = q.smooth(q.split(q.n)[2], -0.8, -0.95)
    c = q.times(q.split(q.at)[1], 1 / KP)
    t = q.times(q.add(q.math("ABSOLUTE", x), c), 1 / 21)
    i = q.math("FLOOR", t)
    f, luck = q.math("FRACT", t), q.math("FRACT", q.times(q.math("SINE", q.times(i, 12.99)), 437.58))
    top = q.add(1190.5, q.times(luck, 3.4))
    col = q.mix(q.times(q.times(q.smooth(f, 0.0, 0.03), q.smooth(f, 0.25, 0.22)), q.times(q.smooth(q.math("SUBTRACT", r, top), -0.5, 0.5), 0.92)), col, "140B07")
    col = q.mix(q.times(q.times(q.smooth(r, 1183.2, 1184.2), q.smooth(r, 1187.5, 1184.6)), 0.7), col, "1C0F08")  # бортик рантом
    d = q.math("ABSOLUTE", q.add(c, q.times(r, 0.5), -678))
    col = q.mix(q.times(q.times(q.smooth(d, 14.6, 13.4), q.smooth(r, 1189.4, 1190.6)), 0.95), col, "0E0705")
    u, f = leg_axes(q, x, *FOOT)
    rim = border(q, u, f, tuple((a * 0.975, b * 0.975) for a, b in SOLE))
    bar = q.add(f, q.times(q.times(u, u), 0.006))
    mud = q.smooth(q.noise(3.2, move=71, detail=2.0, src=q.at), 0.42, 0.58)
    rubber, base = q.mix(mud, "946646", "70492F"), q.mix(mud, "22130B", "2E1B11")
    out = base
    for f0, wide in TREAD:
        e = q.math("MAXIMUM", q.add(q.math("ABSOLUTE", q.add(bar, -f0)), -wide), q.add(rim, 14))
        lip = q.times(q.smooth(e, -3.2, -2.2), q.smooth(q.add(bar, -f0), wide - 5, wide - 3.5))
        out = q.mix(q.smooth(e, 0.5, -0.5), out, q.mix(lip, rubber, "C89466"))
    out = q.mix(q.smooth(rim, -10.4, -9.4), out, rubber)
    out = q.mix(q.times(q.smooth(q.math("ABSOLUTE", q.add(rim, 2.2)), 1.5, 0.7), 0.6), out, "C89466")
    lay(q, q.mix(below, col, out))


OWN = {**dict.fromkeys(("l_canvas", "l_side", "l_red", "l_brown", "l_patch"), sewn),
       "l_belly": belly, "l_pants": pants, "l_wrap": wraps, "l_pouch": bag, "l_flap": cover, "l_belt": belts, "l_strap": belts,
       "l_boot": boots, "l_sole": treads,
       **dict.fromkeys(("l_knee", "l_shin", "l_toe", "l_ball", "l_gold"), forged), "l_rivet": rivets}
paint.add(cloth=CLOTH, metal=METAL, hand=HAND, own=OWN)


# ── формы ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def rings(a, key, rows, tint=()):
    """Рукав из сечений с равным числом точек, концы закрыты. tint — ((ярусы, краска), …)."""
    n, m = len(rows), len(rows[0])
    faces = [[i * m + j, i * m + (j + 1) % m, i * m + m + (j + 1) % m, i * m + m + j] for i in range(n - 1) for j in range(m)]
    k = solid(a, key, [tuple(q) for r in rows for q in r], faces + [list(range(m)), [n * m - 1 - j for j in range(m)]])
    for which, color in tint:
        bm = a.parts[k][0]
        bm.verts.index_update()
        b_tint(a, k, color, [f for f in bm.faces if min(q.index for q in f.verts) // m in which and len({q.index // m for q in f.verts}) == 2])
    return k


def octo(at, u, f, r, du=0.0, df=0.0, tilt=0.0):
    """Восьмиугольное сечение ноги u × f на строке r; tilt — наклон вбок."""
    return [at(du + x * u, df + y * f, r + x * tilt) for x, y in ((0.42, 1), (1, 0.42), (1, -0.42), (0.42, -1), (-0.42, -1), (-1, -0.42), (-1, 0.42), (-0.42, 1))]


def plate(a, key, grid, inner):
    """Гнутая пластина: grid — ряды лицевых точек, inner(номер, точка) — точка изнанки; борт по краю, сзади закрыта."""
    n, m = len(grid), len(grid[0])
    top = [p for row in grid for p in row]
    edge = [j for j in range(m)] + [i * m + m - 1 for i in range(1, n)] + [(n - 1) * m + j for j in range(m - 2, -1, -1)] + [i * m for i in range(n - 2, 0, -1)]
    faces = []
    for i in range(n - 1):
        for j in range(m - 1):  # изломы граней — зеркально от середины, лучами от неё
            p, q, r, o = i * m + j, i * m + j + 1, i * m + m + j + 1, i * m + m + j
            faces += [[p, q, r], [p, r, o]] if (j < (m - 1) / 2) == (i == 0) else [[p, q, o], [q, r, o]]
    return shell(a, key, top, faces, edge, inner)


def shell(a, key, top, faces, edge, inner, parts=(), back=None, rim=None, split=None):
    """Лицо из граней faces, край edge (номера по кругу), изнанка — по краю. inner(номер, точка) → точка изнанки либо None:
    край острый, без борта; одна точка у соседних номеров — борт сходится клином. split — номера, по которым изнанка делится
    надвое. parts — ((краска, грани лица), …) поверх общей; back, rim — краски изнанки и борта."""
    verts = [Vector(p) for p in top]
    low = []
    for i in edge:
        q = inner(i, verts[i])
        if q is None:
            low.append(i)
        elif low and low[-1] >= len(top) and (verts[-1] - Vector(q)).length < 1e-6:
            low.append(low[-1])
        else:
            low.append(len(verts))
            verts.append(Vector(q))
    bm = bmesh.new()
    ink = bm.faces.layers.int.new("ink")
    vs = [bm.verts.new(V(*p)) for p in verts]
    rows = [(f, 0) for f in faces] + [(f, i + 1) for i, (_, fs) in enumerate(parts) for f in fs]
    for i, j, p, q in zip(edge, edge[1:] + edge[:1], low, low[1:] + low[:1]):
        f = list(dict.fromkeys((i, j, q, p)))
        if len(f) > 2:
            rows.append((f, 98))
    halves = [low] if split is None else [low[split[0]:split[1] + 1], low[split[1]:] + low[:split[0] + 1]]
    for f, c in rows + [(list(dict.fromkeys(half))[::-1], 99) for half in halves]:
        bm.faces.new([vs[i] for i in f])[ink] = c
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    a._add(bm, key, None, None)
    k = len(a.parts) - 1
    for i, (color, _) in enumerate(parts):
        b_tint(a, k, color, [f for f in bm.faces if f[ink] == i + 1])
    for color, c in ((rim, 98), (back, 99)):
        if color:
            b_tint(a, k, color, [f for f in bm.faces if f[ink] == c])
    return k


def norm(p, q, r, c):
    """Нормаль грани p q r, наружу от точки c."""
    n = (Vector(q) - Vector(p)).cross(Vector(r) - Vector(p)).normalized()
    return n if n.dot(Vector(p) - Vector(c)) > 0 else -n


def turned(a, key, c, axis, prof, n):
    """Точёная деталь: prof — [(радиус, вдоль оси)], торцы — плоские крышки; радиус 0 — макушка."""
    axis, u, v = basis(axis)
    c = Vector(c)
    v_ = [c + axis * d + (u * math.cos(t) + v * math.sin(t)) * r for r, d in prof if r for t in (math.tau * (i + 0.5) / n for i in range(n))]
    m = len(v_) // n
    f = [[i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j] for i in range(m - 1) for j in range(n)] + [list(range(n))]
    if prof[-1][0]:
        f.append([m * n - 1 - j for j in range(n)])
    else:
        v_.append(c + axis * prof[-1][1])
        f += [[(m - 1) * n + j, (m - 1) * n + (j + 1) % n, m * n] for j in range(n)]
    return solid(a, key, [tuple(p) for p in v_], f)


def stud(a, key, p, q, r, w, c, size=7.6):
    """Заклёпка на грани p q r пластины key: w — доли углов, c — внутренняя точка; низкий купол из шести граней."""
    o = sum((Vector(e) * k for e, k in zip((p, q, r), w)), Vector())
    STUDS.setdefault(key, set()).add((round(abs(o.x), 1), round(o.y, 1), round(o.z, 1)))
    turned(a, "l_rivet", o, norm(p, q, r, c), [(size, -0.6), (0, 1.8)], 6)


# ── таз и пояс ────────────────────────────────────────────────────────────────────────────────────────────────────────
def hip(w, front, back, r):
    """Сечение таза: восемь точек, перёд и зад плоские; r — строка или (строка спереди, строка сзади)."""
    half = [(0.52, 0.0), (1.0, 0.24), (1.0, 0.74), (0.66, 1.0)]
    r0, r1 = r if isinstance(r, tuple) else (r, r)
    return [Vector((s * x * w, lerp(front, back, t), lerp(r0, r1, t))) for s, row in ((1, half), (-1, half[::-1])) for x, t in row]


BELT = (879, 866)  # середина пояса: строка спереди и сзади
TAIL_END = ((33, -16.5), (57, -16.5), (80, -15.5), (95, 1), (83, 17.5), (57, 16.5), (33, 16.5))  # конец ремня: отступ, вниз от середины пояса


def on_belt(x, dr, h):
    """Точка на поясе спереди: отступ, вниз от середины пояса, наружу."""
    ring = hip(114, 1474, 1698, BELT)
    p, q = ring[0], ring[1]
    k = max(0.0, (abs(x) - p.x) / (q.x - p.x))
    n = Vector((0, -1, 0)) if k <= 0 else Vector((q.y - p.y, p.x - q.x, 0)).normalized()
    c = Vector((abs(x), lerp(p.y, q.y, k), lerp(p.z, q.z, k) + dr)) + n * h
    return Vector((c.x if x > 0 else -c.x, c.y, c.z))


def pelvis(a):
    """Купол живота вокруг точки сгиба, ниже — таз в штанах."""
    a.group = "Pelvis"
    rings(a, "l_belly", [hip(58, 1532, 1636, 780), hip(100, 1489, 1664, 843), hip(100, 1489, 1670, (892, 880)), hip(62, 1530, 1664, 955)], (((2,), "l_pants"),))


def belt(a):
    a.group = "Pelvis"
    ring = hip(114, 1474, 1698, BELT)
    n, rows = len(ring), [[], [], [], []]
    for i, p in enumerate(ring):
        d = ((ring[(i + 1) % n] - p).normalized() + (p - ring[i - 1]).normalized())
        o = Vector((d.y, -d.x, 0)).normalized()
        o = o if o.dot(p - Vector((0, 1586, p.z))) > 0 else -o
        for row, (z, h) in zip(rows, ((-16, -20), (-14.5, 6), (14.5, 6), (16, -20))):
            row.append(p + Vector((0, 0, z)) + o * h)
    solid(a, "l_belt", [tuple(q) for r in rows for q in r],
          [[i * n + j, i * n + (j + 1) % n, (i + 1) % 4 * n + (j + 1) % n, (i + 1) % 4 * n + j] for i in range(4) for j in range(n)])
    # пряжка: рамка со срезанными углами, язычок
    c = on_belt(3, 0.5, 6)
    w, h, b = 31, 23.5, 9.5
    out = [(w - 9, h), (w, h - 9), (w, 9 - h), (w - 9, -h), (9 - w, -h), (-w, 9 - h), (-w, h - 9), (9 - w, h)]
    ins = [(w - b, h - b), (w - b, b - h), (b - w, b - h), (b - w, h - b)]
    v = [(c.x + x, c.y + 3, c.z + z) for x, z in out] + [(c.x + x * 0.94, c.y - 6, c.z + z * 0.93) for x, z in out]
    v += [(c.x + x, c.y - 6, c.z + z) for x, z in ins] + [(c.x + x, c.y + 3, c.z + z) for x, z in ins]
    f = [[i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i] for i in range(8)] + [[16 + i, 16 + (i + 1) % 4, 20 + (i + 1) % 4, 20 + i] for i in range(4)]
    for i in range(4):  # лицо рамки: по скосу и по стороне на каждый угол
        f += [[8 + 2 * i, 8 + 2 * i + 1, 16 + i], [8 + 2 * i + 1, 8 + (2 * i + 2) % 8, 16 + (i + 1) % 4, 16 + i]]
        f += [[2 * i, 2 * i + 1, 20 + i], [2 * i + 1, (2 * i + 2) % 8, 20 + (i + 1) % 4, 20 + i]]
    solid(a, "l_buckle", v, f)
    prong = ((-w - 1, -7, -4), (-w - 1, -7, 4), (-w - 1, -11, 0), (-w + 12, -11, 0), (2, -5, -2), (2, -5, 2), (4, -7, 0), (-w + 2, -2, 0))
    H(a, "l_buckle", [(c.x + x, c.y + y, c.z + z) for x, y, z in prong])
    # конец ремня справа от пряжки: поверх пояса, скошен углом; дырка ромбом
    shell(a, "l_beltL", [on_belt(x, z, 10.5) for x, z in TAIL_END], [[0, 1, 5, 6], [1, 2, 4, 5], [2, 3, 4]], list(range(7)), lambda i, p: on_belt(*TAIL_END[i], 4))
    H(a, "b_in", [on_belt(50 + x, z, h) for x, z, h in ((-4, 0, 10), (4, 0, 10), (0, -5, 10), (0, 5, 10), (0, 0, 11.4))])
    # шлёвки и хвост ремня под пряжкой слева
    for x in (-84, -60):
        H(a, "l_beltL", [on_belt(x + i * w, z, h) for i in (-1, 1) for w, z, h in ((6.5, -14.5, 3), (5.5, -18, 10), (5.5, 18, 10), (6.5, 14.5, 3))])
    H(a, "l_beltL", [(x, 1472 + y, r) for x, r in ((-58, 890), (-26, 890), (-31, 904), (-57, 921)) for y in (0, -5)])


def pouch(a, s, o, yaw):
    """Сумка на бедре: тело, клапан внахлёст, ремешок; yaw — разворот вдоль пояса, лицо — наружу."""
    a.group = "Pelvis"
    at = satchel(s, o, yaw)
    H(a, "l_pouch", [at(i * t, n, r) for i in (-1, 1) for t, n, r in ((33, -16, 854), (33, 10, 854), (36, 15, 863), (37, 14, 926), (33, 7, 937), (33, -16, 934))])
    H(a, "l_flap", [at(i * t, n, r) for i in (-1, 1) for t, n, r in ((30, -14, 854.5), (31, 11, 849), (33, 20, 861), (33, 18.5, 888), (30, 2, 884))] + [at(0, 19, 902)])
    H(a, "l_belt", [at(t, n, r) for t, n, r in ((-5.5, 22, 879), (5.5, 22, 879), (-5.5, 18.5, 917), (5.5, 18.5, 917), (0, 4, 899))])


def loop(a, key, c, r, w, axis=(0, 1, 0), n=6):
    """Кольцо треугольного сечения."""
    lathe(a, key, c, axis, [(r + w, -w * 0.6), (r, w), (r - w, -w * 0.6)], n)


def trinkets(a):
    """Медали на цепочках спереди; сзади — железное кольцо и шар на ремешках."""
    a.group = "Pelvis"
    c = Vector((-69, 1466, 921))
    turned(a, "l_gold", c, (0, -1, 0), [(17, -8), (12, 11)], 9)
    H(a, "l_gold", [(c.x + x, c.y + y, 906 + r) for x, y, r in ((-4, 0, 0), (4, 0, 0), (0, -4, 0), (0, 4, 0), (-2.6, 0, -9), (2.6, 0, -9), (0, -2.6, -9), (0, 2.6, -9))])
    loop(a, "l_gold", (-70, 1465, 891), 6.5, 2.4, (0.5, -1, 0), 6)
    c = Vector((85, 1474, 947))
    turned(a, "l_gold", c, (0, -1, 0), [(17.5, -9), (18.5, 4), (13.5, 1.5)], 9)
    H(a, "l_gold", [(c.x + x, c.y + y, 930 + r) for x, y, r in ((-4, 0, 2), (4, 0, 2), (0, -4, 2), (0, 4, 2), (-3, 8, -23), (3, 8, -23), (0, 5, -23), (0, 11, -23))])
    loop(a, "l_gold", (82, 1487, 901), 8, 2.8, (0.3, -1, 0), 6)
    # сзади
    for x, r in ((63, 878), (-76, 884)):
        H(a, "l_beltL", [(x + i * w, y, z) for i in (-1, 1) for w, y, z in ((8, 1700, 846), (7, 1709, 848), (7, 1711, r), (7, 1702, r + 2))])
    loop(a, "l_iron", (63, 1713, 897), 20, 4.4, (0, 1, 0), 9)
    c = Vector((-76, 1714, 914))
    turned(a, "l_ball", c, (0.3, 1, -0.55), [(27, -5), (24, 13), (11, 26)], 9)
    H(a, "l_iron", [(c.x + x * w, c.y - 3 + y * w, r) for w, r in ((12, 891), (8, 881)) for x, y in ((-1, 0), (1, 0), (0, -1), (0, 1))])


# ── юбка ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
TOP_LINE = ((52, 1479), (90, 1503), (115, 1527), (117, 1580), (116, 1640), (102, 1669), (82, 1674))
HEM_LINE = ((77, 1476), (113, 1486), (143, 1518), (152, 1580), (150, 1642), (133, 1679), (106, 1684))
# рваный край бока: место вдоль пояса (0 — спереди, 6 — сзади), низ (1 — строка 980)
RAGS = {1: ((0, 1.13), (0.35, 1.18), (0.62, 1.08), (0.85, 1.11), (1.15, 0.92), (1.7, 1.02), (2.2, 1.12), (2.6, 0.95), (3.1, 1.06),
             (3.6, 1.13), (4.1, 0.95), (4.6, 1.1), (5.1, 1.0), (5.7, 1.14), (6, 1.02)),
        -1: ((0, 1.12), (0.4, 1.07), (0.75, 0.94), (1.2, 0.98), (1.5, 0.9), (2.0, 1.1), (2.35, 1.12), (2.7, 0.94), (3.3, 1.05),
             (3.6, 1.15), (4.15, 0.97), (4.6, 1.12), (5.0, 0.98), (5.6, 1.13), (6, 1.02))}


def side_skirt(a, s):
    """Бок юбки от переднего разреза до задней полы; справа — бордовый клин."""
    a.group = "Pelvis"

    def at(t, k, h=0.0):
        i = min(int(t), 5)
        (x0, c0), (x1, c1) = (Vector(row[i]).lerp(Vector(row[i + 1]), t - i) for row in (TOP_LINE, HEM_LINE))
        d = Vector(HEM_LINE[i + 1]) - Vector(HEM_LINE[i])
        n = Vector((d.y, -d.x)).normalized()
        return Vector((s * (lerp(x0, x1, k) + n.x * h), lerp(c0, c1, k) + n.y * h, lerp(884, 980, k)))
    ts = (0, 1, 2, 3, 4.5, 6)
    mid = {1: (0.5, 0.55, 0.5, 0.55, 0.5, 0.5), -1: (0.52, 0.66, 0.82, 0.7, 0.6, 0.55)}[s]
    bulge = {1: (0, 4, 0, 8, 8, 0), -1: (0, 5, 5, 10, 8, 0)}[s]
    n, rag = len(ts), RAGS[s]
    top = [at(t, 0) for t in ts] + [at(t, k, h) for t, k, h in zip(ts, mid, bulge)] + [at(t, k, (0, 2.5, -1.5)[i % 3]) for i, (t, k) in enumerate(rag)]
    upper = [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)]
    lower, j = [], 0
    for i in range(n - 1):  # лохмотья: веером от средних точек
        while j + 1 < len(rag) and rag[j + 1][0] <= (ts[i] + ts[i + 1]) / 2 + 1e-6:
            lower.append([n + i, 2 * n + j + 1, 2 * n + j])
            j += 1
        lower.append([n + i, n + i + 1, 2 * n + j])
    while j + 1 < len(rag):
        lower.append([2 * n - 1, 2 * n + j + 1, 2 * n + j])
        j += 1
    edge = list(range(n)) + [2 * n - 1] + [2 * n + j for j in reversed(range(len(rag)))] + [n]
    shell(a, "l_side", top, lower + (upper if s > 0 else []), edge, lambda i, p: None, (("l_red", upper),) if s < 0 else (), "l_in")


def ladder(rows, r):
    """Ломаная ((строка, столбец), …) на строке r."""
    for (r0, c0), (r1, c1) in zip(rows, rows[1:]):
        if r <= r1:
            return lerp(c0, c1, (r - r0) / (r1 - r0))
    return rows[-1][1]


# передняя пола: (отступ, строка, складка наружу); грани по краскам
FLAP = ((-46, 880, 0), (-15, 879, 0), (18, 879, 0), (52, 880, 0),
        (-48, 922, 1), (-24, 921, 6), (-5, 918, -1), (16, 923, 6), (35, 920, 0), (52, 922, 2),
        (-45, 961, 1), (-9, 953, 5), (-8, 980, 4), (13, 970, 6), (30, 979, 1), (49, 990, 2),
        (-6, 1014, 5), (-39, 1018, 1), (-32, 1042, 0), (-21, 1025, 3), (-16, 1052, 3), (-7, 1078, 1),
        (3, 1060, 3), (12, 1053, 1), (19, 1031, 1), (27, 1044, 0), (41, 1038, 1), (45, 1016, 2))
FLAP_RED = ((0, 1, 5, 4), (1, 6, 5), (1, 2, 7, 6), (2, 8, 7), (2, 3, 9, 8), (4, 5, 11, 10), (5, 6, 11), (6, 7, 13, 12, 11), (7, 8, 14, 13), (8, 9, 15, 14))
FLAP_PATCH = ((10, 11, 12, 16, 17),)
FLAP_TAN = ((17, 19, 18), (15, 27, 24), (27, 26, 25, 24))
FLAP_BROWN = ((17, 16, 19), (16, 20, 19), (12, 13, 22, 16), (16, 22, 21, 20), (13, 14, 24, 23, 22), (14, 15, 24))
FLAP_EDGE = (0, 1, 2, 3, 9, 15, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 10, 4)
FLAP_THICK = (0, 1, 2, 3, 4, 9, 10, 15, 17, 27)  # у этих точек края видна толщина, у лохмотьев край острый


def skirt_front(a):
    a.group = "SkirtF"
    base = ((879, 1480), (900, 1474), (960, 1470), (1030, 1474), (1080, 1479))
    top = [(x, ladder(base, r) - h + (x / 50) ** 2 * 4, r) for x, r, h in FLAP]
    parts = [(key, [list(f) for f in fs]) for key, fs in (("l_patch", FLAP_PATCH), ("l_canvas", FLAP_TAN), ("l_brown", FLAP_BROWN))]
    shell(a, "l_red", top, [list(f) for f in FLAP_RED], list(FLAP_EDGE), lambda i, p: p + Vector((0, 5, -0.6)) if i in FLAP_THICK else None, parts, "l_in", "l_canvas")


# задняя пола: + — левый бок (на виде сзади слева)
TAIL = ((88, 868, -9), (32, 865, 0), (-32, 865, 0), (-88, 868, -9),
        (112, 934, 0), (66, 960, 5), (22, 955, 1), (-6, 943, 6), (-46, 935, 2), (-112, 928, 0), (30, 908, 4), (-40, 903, 4),
        (113, 992, 0), (94, 1016, 1), (81, 988, 3), (70, 1027, 1),
        (60, 1018, 2), (49, 1035, 1), (36, 1025, 3), (10, 1055, 1), (-5, 982, 4), (-20, 1039, 1), (-36, 1023, 3), (-67, 1018, 1),
        (-73, 991, 3), (-91, 1017, 1), (-107, 1001, 0), (-116, 985, 0), (114, 964, 0), (80, 974, 4))
TAIL_TAN = ((0, 1, 10, 5, 4), (1, 2, 11, 7, 10), (10, 7, 6, 5), (2, 3, 9, 8, 11), (11, 8, 7), (28, 29, 14, 13, 12))
TAIL_BROWN = ((5, 16, 15, 14, 29), (5, 6, 18, 17, 16), (6, 7, 20, 19, 18))
TAIL_RED = ((4, 5, 29, 28), (7, 8, 22, 21, 20), (8, 24, 23, 22), (8, 9, 27, 26, 25, 24))
TAIL_EDGE = (0, 1, 2, 3, 9, 27, 26, 25, 24, 23, 22, 21, 20, 19, 18, 17, 16, 15, 14, 13, 12, 28, 4)


def skirt_back(a):
    a.group = "SkirtB"
    base = ((865, 1692), (885, 1702), (940, 1709), (1000, 1714), (1060, 1716))
    top = [(x, ladder(base, r) + h - (x / 100) ** 2 * 9, r) for x, r, h in TAIL]
    parts = [(key, [list(f) for f in fs]) for key, fs in (("l_red", TAIL_RED), ("l_brown", TAIL_BROWN))]
    shell(a, "l_canvas", top, [list(f) for f in TAIL_TAN], list(TAIL_EDGE), lambda i, p: None, parts, "l_in")


# ── ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
KNEE_PLATE = (((-37, 47, 1022), (-15, 64, 1011), (18, 65, 1003), (41, 46, 1002)), ((-43, 45, 1040), (-17, 73, 1041), (19, 74, 1040), (49, 41, 1038)),
              ((-32, 51, 1070), (-14, 62, 1077), (16, 63, 1077), (39, 48, 1068)))


def thigh(a, s):
    """Бедро: шар в тазу, складки штанов, шар в колене; наколенник сидит на бедре — при сгибе голень уходит из-под него."""
    a.group = "LegUpper" + ("L" if s > 0 else "R")
    up, low = frame((92, 1602), 8, s), frame((97, 1606), 12, s)
    rings(a, "l_pants", [octo(up, 26, 32, 892, -5), octo(up, 41, 54, 930, -7), octo(low, 47, 54, 1021, 0, -1, -4), octo(low, 52, 58, 1046, 0, 0, 2), octo(low, 38, 43, 1084)])
    grid = [[low(*p) for p in row] for row in KNEE_PLATE]
    axis = low(0, 0, 1040)

    def inner(i, p):
        if i in (1, 2, 9, 10):  # середина верхнего и нижнего борта сходится в одну точку
            p = (grid[i // 4][1] + grid[i // 4][2]) / 2
        return p + (Vector((axis.x, axis.y, p.z)) - p).normalized() * 10
    plate(a, "l_knee", grid, inner)
    for (i, j), (k, m), (x, y), w in (((0, 0), (0, 1), (1, 1), (0.42, 0.28, 0.3)), ((0, 3), (0, 2), (1, 2), (0.42, 0.28, 0.3)),
                                      ((2, 0), (2, 1), (1, 1), (0.4, 0.26, 0.34)), ((2, 3), (2, 2), (1, 2), (0.4, 0.26, 0.34))):
        stud(a, "l_knee", grid[i][j], grid[k][m], grid[x][y], w, axis)


# щиток: край по кругу от внутреннего верхнего угла (углы срезаны), потом середина; верх вогнут под наколенник, низ — дугой над сапогом
SHIN_PLATE = ((-43, 42, 1075), (-37, 50, 1067), (-19, 63, 1078), (21, 66, 1083), (48, 45, 1077), (57, 5, 1064), (57, -10, 1069),
              (53, -6, 1101), (51, -12, 1134), (52, 5, 1140), (48, 49, 1131), (21, 70, 1128), (-20, 67, 1136), (-37, 51, 1147), (-44, 42, 1139), (-38, 43, 1103),
              (-18, 57, 1110), (21, 59, 1112), (49, 42, 1108))
SHIN_FACES = [[0, 1, 15], [1, 16, 15], [1, 2, 16], [2, 3, 17], [2, 17, 16], [3, 4, 18], [3, 18, 17], [4, 5, 18], [5, 7, 18], [5, 6, 7],
              [15, 16, 13], [15, 13, 14], [16, 12, 13], [16, 17, 12], [17, 11, 12], [17, 18, 10], [17, 10, 11], [18, 9, 10], [18, 7, 9], [7, 8, 9]]
SHIN_STUDS = (((1, 2, 16), (0.45, 0.25, 0.3)), ((4, 5, 18), (0.12, 0.58, 0.3)), ((16, 12, 13), (0.24, 0.24, 0.52)), ((18, 9, 10), (0.36, 0.5, 0.14)))


def shin(a, s):
    """Голень: широкий ремень под коленом, обмотка, второй ремень; изогнутый щиток повёрнут наружу, круглые бляхи у щиколотки."""
    a.group = "LegLower" + ("L" if s > 0 else "R")

    def at(u, f, r):
        k = (r - 1046) / 96
        return frame((97 + 5 * k, 1606 + 12 * k), 12, s)(u, f, r)
    rows = ((1056, 52, 55, -2), (1086, 53, 56, 2), (1088, 47, 49.5, 2), (1111, 50, 52, -2), (1156, 43, 47, 0))
    rings(a, "l_wrap", [octo(at, u, f, r, 0, 0, tilt) for r, u, f, tilt in rows], (((0, 1), "l_strap"),))
    guard = [at(*p) for p in SHIN_PLATE]
    axis = at(0, 0, 1100)
    pair = {1: 0, 6: 5, 9: 8, 14: 13}  # срезанный угол: изнанка — одна точка

    def inner(i, p):
        p = guard[pair.get(i, i)]
        return p + (Vector((axis.x, axis.y, p.z)) - p).normalized() * 8
    shell(a, "l_shin", guard, SHIN_FACES, list(range(16)), inner, split=(7, 15))
    for tri, w in SHIN_STUDS:
        stud(a, "l_shin", *(guard[i] for i in tri), w, axis)
    for e, u, f, r, (x, y) in BUTTONS:
        o = at(e * u, f, r)
        turned(a, "l_shin", o, at(e * (u + x), f + y, r) - o, [(9, -17), (16, 3)], 8 if e > 0 else 6)


SOLE = ((-25, 104), (22, 106), (54, 82), (61, 38), (49, -60), (29, -80), (-28, -80), (-47, -60), (-58, 38), (-53, 80))


def sole(a, at):
    """Подошва: толстый бортик, книзу чуть уже; протектор рисует treads."""
    rows = [[at(u, f, 1181) for u, f in SOLE], [at(u * 0.975, f * 0.975, 1200) for u, f in SOLE]]
    rings(a, "l_sole", rows)


def boot(a, s):
    a.group = "Foot" + ("L" if s > 0 else "R")
    at = frame((102, 1618), 17, s)
    sole(a, at)
    upper = (((-30, 60), (32, 60), (55, 32), (46, -52), (27, -75), (-27, -75), (-45, -52), (-52, 32), 1183),
             ((-22, 44), (23, 44), (43, 24), (43, -40), (24, -63), (-24, -63), (-42, -40), (-41, 24), 1141),
             ((-15, 34), (15, 34), (34, 14), (34, -14), (15, -34), (-15, -34), (-34, -14), (-34, 14), 1116))
    rings(a, "l_boot", [[at(u, f, row[-1]) for u, f in row[:-1]] for row in upper])
    # железный носок
    toe = [at(*p) for p in ((-56, 22, 1183), (-49, 79, 1183), (-24, 101, 1183),
                            (21, 103, 1183), (52, 81, 1183), (59, 22, 1183), (-54, 31, 1161), (-46, 73, 1162), (-21, 94, 1162),
                            (19, 96, 1161), (46, 74, 1161), (56, 31, 1160),
                            (-34, 36, 1139), (-18, 69, 1141), (17, 70, 1140), (35, 36, 1136))]
    mid = at(0, 40, 1168)
    faces = [[0, 1, 7], [0, 7, 6], [4, 5, 10], [5, 11, 10]] + [[i, i + 1, i + 7, i + 6] for i in (1, 2, 3)]
    faces += [[6, 7, 13, 12], [7, 8, 13], [8, 9, 14, 13], [9, 10, 14], [10, 11, 15, 14], [12, 13, 14, 15]]
    shell(a, "l_toe", toe, faces, [0, 1, 2, 3, 4, 5, 11, 15, 12, 6], lambda i, p: None if i in (1, 2, 3, 4) else p.lerp(mid, 0.18))
    stud(a, "l_toe", toe[0], toe[1], toe[7], (0.36, 0.34, 0.3), mid, 7.0)
    stud(a, "l_toe", toe[5], toe[4], toe[10], (0.36, 0.34, 0.3), mid, 7.0)
    # железный задник
    heel = [at(*p) for p in ((-51, -36, 1183), (-46, -63, 1183), (-28, -79, 1183), (29, -79, 1183), (48, -63, 1183), (53, -36, 1183),
                             (-40, -65, 1152), (-22, -77, 1144), (23, -77, 1144), (42, -65, 1152))]
    mid = at(0, -40, 1168)
    shell(a, "l_toe", heel, [[0, 1, 6], [1, 2, 7, 6], [2, 3, 8, 7], [3, 4, 9, 8], [4, 5, 9]], [0, 1, 2, 3, 4, 5, 9, 8, 7, 6], lambda i, p: p.lerp(mid, 0.16) if i > 5 else None)
    stud(a, "l_toe", heel[3], heel[8], heel[9], (0.2, 0.32, 0.48), mid, 7.0)
    if s < 0:  # три железные накладки через носок правого сапога
        claw = ((3.2, -7.5, 1162), (6.4, 2.5, 1174), (7.4, 7, 1199.4), (7.4, -6, 1199.4), (6, -9, 1172))  # полуширина, наружу, строка
        for u, f, x, y in ((50, 80, 0.7, 0.7), (17, 103, 0.05, 1), (-17, 102, -0.05, 1)):
            H(a, "l_claw", [at(u + x * d + y * w * i, f + y * d - x * w * i, r) for w, d, r in claw for i in (-1, 1)])


def legs(a):
    pelvis(a)
    belt(a)
    for s in (1, -1):
        for o, yaw in BAGS:
            pouch(a, s, o, yaw)
        side_skirt(a, s)
    trinkets(a)
    skirt_front(a)
    skirt_back(a)
    for _, s in SIDES:
        thigh(a, s)
        shin(a, s)
        boot(a, s)


PARTS = (legs,)
