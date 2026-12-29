"""Барахольщик (босс 2, D142): основа рюкзака — ранец, ящики, чемоданы, верёвки; вся — часть Sack.

Снизу вверх: кожаный ранец с карманом и ремнями, под ним и сбоку — дощатый короб; тёмное днище; длинный рыжий чемодан; на нём спереди —
серый с биркой и зелёный, сзади — красный, серый и зелёный; наверху — ящик углом к зрителю. Хлам (шестерни, фонари, труба, бочка,
сковорода) — brute2_junk.py: места под него оставлены. Перед столбцом 1545 ничего нет — там голова.
Короба (Box) стоят наискось, у каждого свои оси: по ним и форма, и роспись (крышка, доски, царапины). Направление волокон у раскосов и
витки верёвок — в атрибутах вершин p_a … p_d: их пишет notes перед росписью.
Зависит от: brute2_forms.py, brute2_paint.py, boss_parts2.py.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brute2_paint as paint  # noqa: E402
from boss_parts2 import H, V, lerp  # noqa: E402
from brute2_forms import frame4, lathe, ribbon, sheet, solid  # noqa: E402
from brute2_paint import KP  # noqa: E402


class Box:
    """Короб в своих осях: u — к левому боку, v — назад, w — вверх. mid — середина, size — полный размер (точки листа);
    yaw — поворот вокруг вертикали, pitch — зад выше переда, roll — левый бок выше правого (градусы)."""

    def __init__(self, mid, size, yaw=0.0, pitch=0.0, roll=0.0):
        self.mid, self.half = Vector(mid), [s / 2 for s in size]
        self.axes = [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
        for i, j, deg in ((0, 1, yaw), (1, 2, pitch), (0, 2, roll)):
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            for e in self.axes:
                e[i], e[j] = e[i] * c - e[j] * s, e[i] * s + e[j] * c

    def way(self, u, v, w):
        """Направление из осей короба — в стадах (вбок, назад, вверх)."""
        return self.axes[0] * u + self.axes[1] * v + self.axes[2] * w

    def at(self, u, v, w):
        q = self.way(u, v, w)
        return self.mid + Vector((q.x, q.y, -q.z))

    def on(self, side, s, z, h=0.0):
        """Точка на стенке: side — «-u», «+u», «-v» (перед), «+v» (зад), «+w» (верх, z — назад); s — вдоль стенки, z — вверх, h — наружу."""
        k = 1 if side[0] == "+" else -1
        hu, hv, hw = self.half
        return {"u": lambda: self.at(k * (hu + h), s, z), "v": lambda: self.at(s, k * (hv + h), z), "w": lambda: self.at(s, z, k * (hw + h))}[side[1]]()

    def out(self, side):
        k = 1 if side[0] == "+" else -1
        return self.way(*(k * (n == side[1]) for n in "uvw"))

    def local(self, q):
        """Узлы росписи: место точки в осях короба (точки листа)."""
        d = q.vec("SUBTRACT", q.at, tuple(V(*self.mid)))
        return [q.vec("DOT_PRODUCT", d, tuple(e / KP)) for e in self.axes]

    def far(self, p):
        """Сколько точек листа от точки p до короба; внутри — 0."""
        d = Vector(p) - self.mid
        d.z = -d.z
        return Vector([max(0.0, abs(d.dot(e)) - h) for e, h in zip(self.axes, self.half)]).length


# чемоданы: размер — по крышке, корпус на LIP у́же
LIP = 1.4
BROWN = Box((1, 1648, 532), (318, 184, 46), pitch=11, roll=-0.6)
GREEN = Box((78, 1632, 476), (148, 140, 76), pitch=12.5, roll=-3.9)
GREY = Box((-77, 1623, 466.4), (148, 132, 79), yaw=-3, pitch=3, roll=16)
RED = Box((77, 1791, 512), (162, 98, 92), yaw=2, pitch=5, roll=-9)
GREEN2 = Box((-99, 1785, 468), (153, 98, 80), yaw=4, pitch=4, roll=13.9)
GREY2 = Box((-90, 1766, 537), (142, 134, 49), pitch=6, roll=10.8)
CRATE = Box((-54, 1636, 366), (97, 104, 106), yaw=57, pitch=-6, roll=6)
SIDE = Box((4, 1755, 644), (252, 140, 134), pitch=12)
PLATE = Box((-51, 1857, 681.5), (62, 14, 50), pitch=8, roll=-8)
BAG = Box((-5, 1776, 697), (190, 152, 272))  # ранец без кармана
TAG = Box(GREY.on("-v", 19, 2, 2.0), (41, 9, 88), yaw=-3, pitch=3, roll=18)

# ── краски ────────────────────────────────────────────────────────────────────────────────────────────────────────────
WOODY = {"edge": "F2CC92", "wear": 0.9}
# рамы и утопленные доски: O — боковой короб, T — верхний ящик
FRAME = {"T": ("B28250", "5A391B", "DCAE70"), "S": ("80502C", "301A0D", "B67B48")}
PLANK = {"T": ("9A6C3E", "462B15", "C89658"), "S": ("6A4326", "26140A", "9C683C")}
RUST = ("7E4822", "3E2414", "6A4A30")
# чемоданы: короб, высота щели под крышкой, (основной, тёмный, светлый), светлая кромка
CASE = {"p_green": (GREEN, 17, ("585439", "1F1C10", "918C68"), "CBC29A"), "p_grey": (GREY, 17, ("6E684D", "28251A", "A9A282"), "DAD2B2"),
        "p_red": (RED, 20, ("6E3020", "2B110B", "8C4730"), "C2825E"), "p_green2": (GREEN2, 15, ("4D4A2E", "1C1A0E", "8A835C"), "C4B888"),
        "p_grey2": (GREY2, 10, ("625E4C", "26231A", "A29C84"), "D6CFB4"), "p_brown": (BROWN, 9, ("7A4926", "2C180C", "B47C48"), "EDB274")}
# дерево: (короб, волокно в осях короба или None — из атрибута, доски (ширина, ось поперёк), стыки брусьев по высоте)
WOOD = {"p_railT": (CRATE, "side", None, ()), "p_postT": (CRATE, (0, 0, 1), None, (36, -37)), "p_plankT": (CRATE, "side", 15.4, ()), "p_slantT": (CRATE, None, None, ()),
        "p_railS": (SIDE, "side", None, ()), "p_postS": (SIDE, (0, 0, 1), None, (48, -47)), "p_plankS": (SIDE, (0, 0, 1), 17.6, ()), "p_slantS": (SIDE, None, None, ())}
RUSTY = {"p_grey": 0.75, "p_grey2": 0.4}  # чемоданы с ржавчиной у углов: сила
IRON = {"p_steel": 0.08, "p_plate": 0.13}  # железные накладки: ширина стёртой кромки (стады)
FITS = (*IRON, "p_tan", "p_brass", "p_grip")  # железо и кожа накладок: рисунок — по меткам mark

paint.add(
    cloth={**{key: (*row[2], None, 0.22, 0.0) for key, row in CASE.items()}, **{key: (*(PLANK if "plank" in key else FRAME)[key[-1]], None, 0.2, 0.0) for key in WOOD},
           "p_rope": ("906B3A", "3E2A15", "BA955A", None, 0.08, 0.0), "p_bag": ("5C3C28", "21120A", "8E6444", None, 0.15, 0.0),
           "p_pocket": ("664430", "28160D", "987050", None, 0.15, 0.0),
           "p_belt": ("70432A", "2B150C", "A26C42", None, 0.2, 0.0), "p_grip": ("6A3A24", "28110A", "A06240", None, 0.2, 0.0),
           "p_tan": ("8A5E34", "38220F", "C4955A", None, 0.25, 0.0),
           "p_dark": ("3A2418", "150B06", "5A3C28", None, 0.2, 0.0), "p_tag": ("CDB586", "7A5E36", "EEDDB4", None, 0.2, 0.0)},
    metal={"p_steel": ("665C50", "241C16", "9A8E7E", 0.3, RUST), "p_plate": ("6E6455", "261D16", "9C907E", 0.3, RUST),
           "p_brass": ("8A5F2C", "33200E", "D3A254", 0.15, RUST), "p_coin": ("96682E", "3A2410", "DCAC5C", 0.1, RUST),
           "p_nail": ("8A6A42", "38240F", "CBA46A", 0.2, RUST)},
    hand={**{key: {"edge": row[3], "wear": 0.95, "fall": 0.5, "lift": 0.35, "vary": 0.3, "sink": 0.7, "grain": 0.08, "under": 0.3, "bald": 0.0,
                  "wrinkle": 0.3} for key, row in CASE.items()},
          **{key: dict(WOODY) for key in WOOD},
          "p_rope": {"edge": "C8A66C", "bald": 0.0, "wear": 0.2, "fall": 0.25, "vary": 0.25, "luck": 0.08, "sink": 0.35, "under": 0.32},
          "p_bag": {"edge": "BE8E62", "bald": 0.0, "wear": 0.7, "fall": 0.3, "vary": 0.2, "wrinkle": 0.35, "sink": 0.6},
          "p_pocket": {"edge": "CC9A6C", "bald": 0.0, "wear": 0.9, "fall": 0.55, "vary": 0.2, "wrinkle": 0.35, "sink": 0.4},
          "p_belt": {"edge": "D29A68", "bald": 0.0, "wear": 0.8, "wrinkle": 0.4, "fall": 0.2},
          "p_dark": {"bald": 0.0}, "p_grip": {"edge": "E0A070", "bald": 0.0, "wear": 0.9, "lift": 0.45, "fall": 0.45},
          "p_tan": {"edge": "F2CC90", "bald": 0.0, "wear": 0.9, "lift": 0.35, "vary": 0.7, "fall": 0.35},
          "p_tag": {"edge": "FFF2D2", "bald": 0.0, "wear": 0.6, "vary": 0.5, "fall": 0.25},
          **{key: {"wear": 0.0, "shine": 0.1, "lift": 0.2, "chip": 0.0, "scratch": 0.4, "vary": 0.5, "glow": 0.0} for key in IRON},
          "p_brass": {"edge": "FAD890", "wear": 1.0, "shine": 0.6, "chip": 0.0, "glow": 0.0},
          "p_coin": {"edge": "F6D28C", "wear": 0.6, "shine": 0.4, "chip": 0.0, "glow": 0.0},
          "p_nail": {"edge": "EFD09C", "wear": 0.7, "shine": 0.3, "chip": 0.0, "rust": 0.0, "glow": 0.0}},
    own={})

LAMPS = ((222, 1722, 509), (-233, 1607, 503))  # фонари соседа: от них рыжий отсвет на бортах
NOTES = {}  # краска → [(точка меша, значения p_a … p_d)]
ROPES = []  # звенья верёвок: по два конца (точки листа)


def notes(mat, key):
    """Значения из NOTES — в вершины граней этой краски: по записанной точке рядом; у деталей без записи — нули."""
    obj = next(o for o in bpy.data.objects if o.type == "MESH" and mat.name in o.data.materials)
    me, rows = obj.data, NOTES[key]
    tree = KDTree(len(rows))
    for i, (p, _) in enumerate(rows):
        tree.insert(p, i)
    tree.balance()
    slot, near = me.materials.find(mat.name), {}
    for i in {i for f in me.polygons if f.material_index == slot for i in f.vertices}:
        _, k, far = tree.find(me.vertices[i].co)
        near[i] = rows[k][1] if far < 2.5 * KP else [(0, 0, 0)] * len(rows[k][1])
    for n, name in enumerate(("p_a", "p_b", "p_c", "p_d")[:len(rows[0][1])]):
        data = (me.attributes.get(name) or me.attributes.new(name, "FLOAT_VECTOR", "POINT")).data
        for i, row in near.items():
            data[i].vector = row[n]


def mark(key, p, *row):
    """Запомнить для росписи: точка листа p и её значения p_a, p_b …"""
    NOTES.setdefault(key, []).append((V(*p), row))


def again(mat):
    """Продолжить готовую роспись: кисть и её цвет."""
    q = paint.Brush(mat)
    return q, q.bsdf.inputs["Base Color"].links[0].from_socket


def stripe(q, x, mid, half, soft=0.6):
    """Полоса шириной 2·half с мягкими краями; mid — число или узел."""
    return q.smooth(q.math("ABSOLUTE", q.math("SUBTRACT", x, mid)), half + soft, half)


def pack3(q, *xyz):
    n = q.node("CombineXYZ")
    for sock, x in zip(n.inputs, xyz):
        q.put(sock, x)
    return n.outputs["Vector"]


def slab(q, x, y, hx, hy):
    """Расстояние до края прямоугольника (внутри — меньше нуля); hx, hy — полуразмеры."""
    return q.math("MAXIMUM", q.math("SUBTRACT", q.math("ABSOLUTE", x), hx), q.math("SUBTRACT", q.math("ABSOLUTE", y), hy))


def round_(q, x, y):
    return q.math("SQRT", q.add(q.times(x, x), q.times(y, y)))


def stud(q, col, d, r, code, k=1.0):
    """Заклёпка росписью: d — расстояние до её середины; тень вокруг, светлая шляпка с тёмным краем."""
    col = q.mix(q.times(q.times(q.smooth(d, r + 2.0, r), k), 0.75), col, "160C06")
    col = q.mix(q.times(q.smooth(d, r + 0.3, r - 0.3), k), col, paint.mul(code, 0.62))
    return q.mix(q.times(q.smooth(d, r - 0.3, r - 1.1), k), col, code)


def lamplight(q, col):
    """Мягкий янтарный отсвет фонарей на бортах."""
    for p in LAMPS:
        d = q.vec("SUBTRACT", tuple(V(*p)), q.at)
        to = q.smooth(q.vec("DOT_PRODUCT", q.vec("NORMALIZE", d), q.n), 0.1, 0.8)
        k = q.times(q.smooth(q.vec("LENGTH", d), 120 * KP, 50 * KP), to)
        hot = q.vec("ADD", q.vec("SCALE", q.mix(1.0, col, "FFE6A0", "MULTIPLY"), scale=2.3), (0.19, 0.078, 0.006))
        col = q.mix(q.times(k, 0.88), col, hot)
    q.put(q.bsdf.inputs["Base Color"], col)
    q.put(q.bsdf.inputs["Emission Color"], col)


def rope_shade(q, col, box):
    """Мягкая тень вдоль верёвок, лежащих на коробе box; сдвинута вниз и к левому боку: свет сверху, с правого бока."""
    near = 1.0
    for p, o in ROPES:
        if min(box.far(p.lerp(o, i / 4)) for i in range(5)) > 9:
            continue
        a, b = (V(x + 2.5, c, r + 3.5) for x, c, r in (p, o))
        d, run = q.vec("SUBTRACT", q.at, tuple(a)), b - a
        t = q.math("MINIMUM", q.math("MAXIMUM", q.vec("DOT_PRODUCT", d, tuple(run / run.length_squared)), 0.0), 1.0)
        near = q.math("MINIMUM", near, q.vec("DISTANCE", d, q.vec("SCALE", tuple(run), scale=t)))
    return q.mix(q.times(q.smooth(near, 16 * KP, 5 * KP), 0.7), col, q.mix(1.0, col, "442C20", "MULTIPLY"))


def base(mat, key):
    """Общая роспись ткани, кожи или железа."""
    o = {"edge": "C0A080", **paint.HAND.get(key, {})}
    if key in paint.METAL:
        paint.hand_metal(mat, *paint.METAL[key], o)
    else:
        code, dark, light, _, brush, dirt = paint.CLOTH[key]
        paint.hand_cloth(mat, code, dark, light, brush, dirt, o)
    return again(mat)


def p_plain(mat, key):
    lamplight(*base(mat, key))


def wear(q, col, light, dark):
    """Потёртая кожа: широкие мягкие мазки, вытертые сколы полосой у рёбер, редкие царапины."""
    run = q.strokes(1.1, 0.24)
    col = q.mix(q.times(q.smooth(run, 0.52, 0.72), 0.14), col, light)
    col = q.mix(q.times(q.smooth(run, 0.48, 0.3), 0.2), col, dark)
    broad, sun = q.edge(0.1, 4)
    strip = q.times(q.smooth(q.add(broad, q.mid(q.noise(7, move=8, detail=1.0), 0.06)), 0.012, 0.03), q.smooth(q.ao(0.07), 0.78, 0.95))
    chip, under = q.flakes(15, 5.0, 0.55)
    col = q.mix(q.times(q.times(under, strip), 0.5), col, dark)
    col = q.mix(q.times(q.times(chip, strip), q.times(q.add(0.4, q.times(sun, 0.6)), 0.6)), col, light)
    lit, deep = q.scratches()
    rare = q.smooth(q.noise(1.7, move=23, detail=0.0), 0.54, 0.62)
    col = q.mix(q.times(q.times(deep, rare), 0.45), col, dark)
    return q.mix(q.times(q.times(lit, rare), 0.14), col, light)


def hide(q, col, light, dark, on):
    """Обшарпанная кожа ранца: гранёные потёртости и тёмные сколы с чётким краем, гуще у рёбер; редкие царапины. on — сила на этой грани."""
    rim = q.smooth(q.edge(0.16, 6)[0], 0.01, 0.09)
    for cells, size, limit, move, tone, k in ((6.5, 2.0, 0.63, 5, light, 0.36), (8, 3.0, 0.68, 19, dark, 0.45), (15, 7.0, 0.74, 31, "A67E56", 0.45)):
        spot, line = q.flakes(cells, size, q.add(limit, q.times(rim, -0.09)), move)
        col = q.mix(q.times(q.times(line, 0.55), on), col, dark)
        col = q.mix(q.times(q.times(spot, k), on), col, tone)
    lit, deep = q.scratches()
    return q.mix(q.times(lit, 0.2), q.mix(q.times(deep, 0.5), col, dark), light)


def rusty(q, col, k, limit):
    """Ржавчина на железе: гранёные пятна с ясным тёмным краем."""
    spot, line = q.flakes(8, 2.8, limit, 37)
    col = q.mix(q.times(line, k), col, "38190C")
    return q.mix(q.times(spot, k), col, q.mix(q.smooth(q.noise(5.0, move=9), 0.4, 0.6), "5A2F1A", "80482A"))


def forge(q, col, d, lit, on, code):
    """Нарисованная железка: d — расстояние до края (внутри меньше нуля), lit — где кромка светлая, on — где рисовать."""
    col = q.mix(q.times(q.times(q.smooth(d, 4.5, 0.0), on), 0.8), col, "140A06")
    body = rusty(q, q.mix(q.smooth(q.noise(3.0, move=7, src=q.at), 0.35, 0.65), paint.mul(code, 0.8), paint.mul(code, 1.15)), 0.6, 0.64)
    body = q.mix(q.times(stripe(q, d, -1.9, 0.2, 0.6), 0.35), body, "1C110B")
    body = q.mix(q.smooth(q.add(d, q.mid(q.noise(4.6, move=41, src=q.at), 1.6)), -1.3, -0.8), body, q.mix(lit, "4A443C", "948A7A"))
    return q.mix(q.times(q.smooth(d, 0.4, -0.4), on), col, body)


def p_case(mat, key):
    """Чемодан: крышка светлее корпуса, тёмная щель и свет на губе крышки, потёртости и царапины; у рыжего — накладные стойки, у большого
    зелёного — вытертые рёбра и грязь у низа, у серых — ржавчина ближе к углам."""
    box, seam, (_, dark, light), edge = CASE[key]
    q, col = base(mat, key)
    u, v, w = box.local(q)
    hu, hv, hw = box.half
    col = wear(q, col, light, dark)
    lid = q.smooth(w, seam - 0.5, seam + 0.5)
    col = q.mix(q.times(lid, 0.12), col, light)
    col = q.mix(q.times(q.times(q.smooth(w, seam - 13, seam - 1), q.math("SUBTRACT", 1.0, lid)), 0.6), col, dark)
    side = q.smooth(q.math("ABSOLUTE", q.vec("DOT_PRODUCT", q.n, tuple(box.axes[2]))), 0.6, 0.4)
    if key == "p_green":  # широко вытертые углы и ребро крышки, грязь у низа
        du, dv, dw = (q.math("SUBTRACT", h, x) for h, x in zip(box.half, (q.math("ABSOLUTE", u), q.math("ABSOLUTE", v), w)))
        near = q.math("MAXIMUM", q.math("MINIMUM", du, dv), q.math("MINIMUM", q.math("MAXIMUM", du, dv), dw))  # до ребра: средний из трёх отступов
        rib = q.add(q.math("ABSOLUTE", q.add(w, -seam - 1.5)), 1.0)
        rub = q.add(q.math("MINIMUM", near, rib), q.mid(q.noise(5.5, move=17), 17.0))
        col = q.mix(q.times(q.smooth(rub, 4.0, 3.0), 0.3), col, dark)
        col = q.mix(q.times(q.smooth(rub, 3.0, 2.2), 0.45), col, "A89E78")
        low = q.add(w, hw, q.mid(q.noise(3.0, move=29), 34.0))
        col = q.mix(q.times(q.times(q.smooth(low, 20, 5), side), 0.75), col, "2A1C10")
    if key in RUSTY:
        far = q.vec("LENGTH", q.vec("SUBTRACT", q.vec("ABSOLUTE", pack3(q, u, v, w)), tuple(box.half)))
        col = rusty(q, col, RUSTY[key], q.add(0.72, q.times(q.smooth(far, 50, 14), -0.21)))
    worn = q.add(0.45, q.times(q.smooth(q.noise(4.0, move=6), 0.4, 0.55), 0.55))
    lines = [(w, seam + 0.2, 0.7, dark, 1.0), (w, seam + 2.0, 0.35, edge, 0.6)]
    if key == "p_brown":  # тёмные щели вдоль стоек между уголками
        front = q.smooth(q.math("ABSOLUTE", q.vec("DOT_PRODUCT", q.n, tuple(box.axes[1]))), 0.6, 0.8)
        across = q.mix(front, q.math("SUBTRACT", hv, q.math("ABSOLUTE", v)), q.math("SUBTRACT", hu, q.math("ABSOLUTE", u)))
        lines += [(across, 15, 0.45, dark, 0.85), (across, 13.6, 0.3, edge, 0.2)]
    for x, d, half, tone, k in lines:
        k = q.times(q.times(stripe(q, x, d, half, 0.45), side), k)
        col = q.mix(q.times(k, worn) if tone == edge else k, col, tone)
    lamplight(q, rope_shade(q, col, box))


def p_fit(mat, key):
    """Накладки на чемоданах. p_a = (место поперёк, место по высоте, вид), p_b = (полуширина, полувысота, щель крышки).
    Вид: 1 — замок со щелью и скважинами, 2 — уголок с заклёпкой (p_a.x — до края 0–1, p_a.y — размер, p_b — место от угла),
    3 — кожаный язычок с кнопкой, 4 — пластина с заклёпками по краям и ржавыми полосами, 5 — накладка со скважиной, книзу шире, 0 — без рисунка."""
    q, col = base(mat, key)
    notes(mat, key)
    dark, light = (paint.METAL.get(key) or paint.CLOTH[key])[1:3]
    if key in IRON:
        col = paint.iron_trim(q, rusty(q, col, 0.7, 0.55 if key == "p_plate" else 0.6), IRON[key])
    x, y, kind = q.split(q.attr("p_a"))
    w, h, seam = q.split(q.attr("p_b"))
    lock, corner, tab, sheet_, keyhole = (q.math("COMPARE", kind, n, 0.4) for n in (1, 2, 3, 4, 5))
    # замок: две половины, в каждой — квадратная скважина
    ink = stripe(q, y, seam, 0.5, 0.4)
    for up, down in ((h, seam), (seam, q.times(h, -1.0))):
        mid = q.times(q.add(up, down), 0.5)
        ink = q.math("MAXIMUM", ink, q.smooth(slab(q, x, q.math("SUBTRACT", y, mid), q.times(w, 0.34), 2.0), 0.35, -0.35))
    col = q.mix(q.times(q.times(ink, lock), 0.92), col, "170E09")
    d = slab(q, q.math("DIVIDE", x, q.add(2.9, q.times(y, -0.2))), q.times(q.add(y, 2.5), 0.17), 1, 1)
    col = q.mix(q.times(q.times(q.smooth(d, 0.3, 0.12), keyhole), 0.8), col, "5A3A18")
    col = q.mix(q.times(q.smooth(d, 0.06, -0.06), keyhole), col, "120905")
    # уголок: тёмный контур, светлый кант (у железа — общая кромка), заклёпка на каждом лепестке
    rim = q.times(x, y)
    if key not in IRON:
        col = q.mix(q.times(q.times(q.smooth(rim, 1.0, 0.5), corner), 0.85), col, dark)
        col = q.mix(q.times(q.times(stripe(q, rim, 1.7, 0.3, 0.4), corner), 0.6), col, light)
    far = 99.0
    for spot in ((0.4, 0.4, 0), (0.4, 0, 0.4), (0, 0.4, 0.4)):
        far = q.math("MINIMUM", far, q.vec("DISTANCE", q.attr("p_b"), q.vec("SCALE", spot, scale=y)))
    # язычок: кнопка у нижнего конца и прошитый край
    low = round_(q, x, q.add(y, h, -5.0))
    col = q.mix(q.times(q.times(stripe(q, slab(q, x, y, w, h), -1.9, 0.25, 0.35), tab), 0.55), col, dark)
    # пластина: ряды заклёпок у боковых краёв, под ними ржавые полосы
    rows = q.math("MINIMUM", q.math("ABSOLUTE", y), q.math("ABSOLUTE", q.add(q.math("ABSOLUTE", y), -17)))
    band = q.times(stripe(q, q.math("ABSOLUTE", x), 23, 5.0, 0.5), q.smooth(q.noise(5, move=12), 0.44, 0.47))
    col = q.mix(q.times(q.times(band, sheet_), 0.75), col, "7E4826")
    side = round_(q, q.add(q.math("ABSOLUTE", x), -23), rows)
    for d, on, r, code in ((far, corner, 1.7, light), (low, tab, 1.9, "D0A868"), (side, sheet_, 2.8, "9A7650")):
        col = stud(q, col, d, r, code, on)
    lamplight(q, col)


def p_wood(mat, key):
    """Дерево: доски со щелями, прожилки вдоль волокна, стёртые светлые рёбра."""
    box, way, plank, cuts = WOOD[key]
    code, dark, light = paint.CLOTH[key][:3]
    o = paint.HAND[key]
    q = paint.Brush(mat)
    u, v, w = box.local(q)
    top = q.smooth(q.vec("DOT_PRODUCT", q.n, tuple(box.axes[2])), 0.6, 0.8)
    if way is None:
        notes(mat, key)
        way = q.attr("p_a")
    elif way == "side":  # вдоль стенки: поперёк нормали и вертикали короба
        way = q.vec("NORMALIZE", q.vec("CROSS_PRODUCT", q.n, q.vec("ADD", tuple(box.axes[2]), tuple(box.axes[0] * 0.01))))
    else:
        way = tuple(box.way(*way))
    at, luck, gap, lip = q.own, q.mid(q.luck, 0.3), None, None
    if plank:
        across = q.mix(top, w, u) if key[-1] == "T" else v
        t = q.add(q.times(across, 1 / plank), 20.5)
        rnd = q.node("TexWhiteNoise", noise_dimensions="1D")
        q.put(rnd.inputs["W"], q.math("FLOOR", t))
        luck = q.mid(rnd.outputs["Value"], 0.4)
        at = q.vec("ADD", q.at, q.vec("SCALE", (5.0, 9.0, 7.0), scale=rnd.outputs["Value"]))
        f = q.times(q.math("FRACT", t), plank)
        gap = q.add(q.smooth(f, 1.5, 0.7), q.smooth(f, plank - 0.5, plank - 0.1))
        lip = stripe(q, f, plank - 1.6, 0.5)
    run = q.vec("DOT_PRODUCT", at, way)

    def grain(across, along):
        return q.vec("SUBTRACT", q.vec("SCALE", at, scale=across), q.vec("SCALE", way, scale=q.times(run, across - along)))
    veins, broad = q.noise(1.0, src=grain(30, 1.6), detail=2.0, warp=0.5), q.noise(1.0, move=5, src=grain(8, 0.9), detail=2.0, warp=1.1)
    up = q.facing(0, -0.25, 1)
    tone = q.add(0.5, luck, q.mid(veins, 0.26), q.mid(broad, 0.5), q.mid(q.high, 0.26), q.times(up, 0.12), q.mid(q.noise(1.6, move=9, src=q.at), 0.55))
    col = q.ramp(tone, (0.08, dark), (0.34, paint.mul(code, 0.72)), (0.5, code), (0.64, code), (0.95, light))
    line = q.smooth(q.math("ABSOLUTE", q.math("SUBTRACT", q.noise(1.0, move=13, src=grain(11, 0.7), detail=1.0, warp=1.6), 0.5)), 0.022, 0.004)
    col = q.mix(q.times(line, 0.45), col, dark)  # трещины и годовые слои
    if plank:
        col = q.mix(q.times(lip, 0.5), col, light)
        col = q.mix(gap, col, "180C05")
    for d in cuts:
        col = q.mix(q.times(stripe(q, w, d, 0.5), 0.85), col, "231207")
    wide, near = q.ao(0.45), q.ao(0.08)
    k = q.add(0.32, q.times(q.smooth(up, -0.8, 0.1), 0.68))
    col = q.mix(1.0, col, q.mix(k, "4E2A1E", "FFFFFF"), "MULTIPLY")
    col = q.mix(q.math("SUBTRACT", 1.0, q.math("POWER", wide, 1.5)), col, q.mix(1.0, col, "55301C", "MULTIPLY"))
    col = q.mix(q.times(q.smooth(near, 0.7, 0.35), 0.85), col, "140904")
    (raw, sun), (broad, _) = q.edge(0.045), q.edge(0.11, 4)
    worn = q.times(q.times(q.smooth(near, 0.7, 0.92), sun), q.add(0.45, q.times(q.smooth(q.noise(4.5, move=21), 0.4, 0.56), 0.55)))
    col = q.mix(q.times(q.times(q.smooth(broad, 0.01, 0.13), worn), 0.5), col, light)
    col = q.mix(q.times(q.times(q.smooth(raw, 0.02, 0.07), worn), o["wear"]), col, o["edge"])
    if key == "p_railS":
        d = round_(q, q.add(q.math("ABSOLUTE", v), -61), q.add(q.math("ABSOLUTE", w), -57))
        col = stud(q, col, d, 2.9, "8E8576", q.smooth(q.vec("DOT_PRODUCT", q.n, tuple(-box.axes[0])), 0.7, 0.9))
    q.done(col, q.add(q.times(veins, 0.4), q.times(line, -0.6)), rough=0.92, spec=0.04)
    lamplight(q, rope_shade(q, col, box) if key[-1] == "S" else col)


def p_rope(mat, key):
    """Витая верёвка: три пряди наискось, между ними узкие тёмные желобки. p_a — середина сечения, p_b и p_c — его оси, p_d.x — длина."""
    notes(mat, key)
    q, col = base(mat, key)
    r = q.vec("SUBTRACT", q.at, q.attr("p_a"))
    turn = q.math("ARCTAN2", q.vec("DOT_PRODUCT", r, q.attr("p_c")), q.vec("DOT_PRODUCT", r, q.attr("p_b")))
    f = q.math("FRACT", q.add(q.times(q.split(q.attr("p_d"))[0], 1 / (9 * KP)), q.times(turn, -3 / math.tau), 40.0))
    crest = q.math("SINE", q.times(f, math.pi))
    col = q.mix(q.times(q.smooth(f, 0.3, 1.05), 0.45), col, "513618")  # прядь круглая: один бок плавно уходит в тень
    col = q.mix(q.times(stripe(q, f, 0.32, 0.05, 0.2), 0.13), col, "F0D49A")
    col = q.mix(q.times(q.smooth(crest, 0.18, 0.05), 0.75), col, "2C1A0A")
    lamplight(q, col)


# на спинке ранца: бурое пятно и ржавый лист (отступ, строка, полуширина, полувысота), полоса с проушиной (отступ и строка дыры)
STAIN, SHEET, STRIP = (0, 674, 21, 11), (52, 585, 36, 21), (57, 694)


def p_bag(mat, key):
    """Кожа ранца: потёртости и сколы, лист железа и полоса с проушиной под замком; на боках — швы и клёпки; к днищу темнее."""
    q, col = base(mat, key)
    _, dark, light = paint.CLOTH[key][:3]
    x, c, z = q.split(q.at)
    x, c, z = q.times(x, 1 / KP), q.add(q.times(c, 1 / KP), 1560), q.math("SUBTRACT", 1200, q.times(z, 1 / KP))
    back = q.smooth(q.facing(0, 1, 0), 0.6, 0.8)
    col = hide(q, col, light, dark, q.add(0.3, q.times(q.smooth(q.facing(0, 1, 0), -0.1, 0.5), 0.7)))
    if key == "p_pocket":  # прут застёжки под клапаном
        col = q.mix(q.times(q.times(stripe(q, z, 754, 1.6), back), 0.9), col, "57504A")
        col = q.mix(q.times(q.times(stripe(q, z, 756.6, 0.7), back), 0.9), col, "1A0E08")
        return lamplight(q, rope_shade(q, col, BAG))
    wave = q.mid(q.noise(5.0, move=3, src=q.at), 5.0)
    px, row, hx, hz = STAIN
    d = slab(q, q.add(x, -px, wave), q.add(z, -row, wave), hx, hz)
    col = q.mix(q.times(q.times(q.smooth(d, 0.4, -0.4), back), 0.6), col, "6A2C1E")
    px, row, hx, hz = SHEET
    hole = round_(q, q.add(x, -74), q.add(z, -603))
    d = q.add(q.math("MINIMUM", slab(q, q.add(x, -px), q.add(z, -row), hx, hz), q.add(hole, -15)), q.mid(q.noise(4.0, move=3, src=q.at), 9.0))
    col = forge(q, col, d, q.smooth(z, 585, 570), back, "5E5648")
    col = q.mix(q.times(q.smooth(hole, 5.4, 4.6), back), col, "0E0805")
    # полоса: проушина с дырой и острым концом слева, стержень уходит под пластину с замком
    px, row = STRIP
    dx, dz = q.add(x, -px), q.add(z, -row)
    hole = round_(q, dx, dz)
    t = q.math("MINIMUM", q.math("MAXIMUM", q.times(dx, 1 / 18), 0.0), 1.0)
    claw = q.add(round_(q, q.add(dx, q.times(t, -18)), q.add(dz, 1, q.times(t, 7))), q.times(t, 7.5), -12)
    rod = q.math("MAXIMUM", q.add(q.math("ABSOLUTE", q.add(dz, 0.5)), q.times(dx, 0.045), -5.2), q.math("MAXIMUM", dx, q.add(q.times(dx, -1.0), -82)))
    d = q.math("MINIMUM", q.add(hole, -13), q.math("MINIMUM", claw, rod))
    col = forge(q, col, d, q.smooth(dz, 3, -5), back, "585045")
    col = q.mix(q.times(q.smooth(hole, 5.9, 5.1), back), col, "0E0805")
    for px, row in ((80, 568), (56, 567)):
        col = stud(q, col, round_(q, q.add(x, -px), q.add(z, -row)), 2.4, "9C8C70", back)
    # бока: шов со стежками вдоль спинки и вдоль задней стенки, клёпки, залом над днищем
    side = q.smooth(q.math("ABSOLUTE", q.facing(1, 0, 0)), 0.7, 0.85)
    for mid in (1724, 1834):
        col = q.mix(q.times(q.times(stripe(q, c, mid, 0.7), side), 0.9), col, "180B06")
        col = q.mix(q.times(q.times(stripe(q, c, mid + 1.8, 0.4), side), 0.45), col, light)
        t = q.times(q.math("FRACT", q.times(z, 1 / 8)), 8)
        col = q.mix(q.times(q.times(q.times(stripe(q, t, 4, 0.7, 0.4), stripe(q, c, mid, 2.4, 0.5)), side), 0.6), col, "A07A4C")
    rows = q.math("ABSOLUTE", q.math("SUBTRACT", q.times(q.math("FRACT", q.times(q.add(z, -723), 1 / 34)), 34), 17))
    col = stud(q, col, round_(q, q.add(c, -1712), rows), 2.6, "8A8070", q.times(side, q.smooth(z, 812, 808)))
    fold = q.add(z, q.times(q.add(c, -1775), 0.16), q.mid(q.noise(2.2, move=14, src=q.at), 16.0), -792)
    col = q.mix(q.times(q.times(q.times(q.smooth(fold, -14, 0), q.smooth(fold, 1.2, 0.2)), side), 0.5), col, dark)
    col = q.mix(q.times(q.times(stripe(q, fold, 2.6, 0.8, 2.0), side), 0.22), col, light)
    col = q.mix(q.times(q.smooth(z, 775, 832), 0.8), col, q.mix(1.0, col, "7A5040", "MULTIPLY"))
    lamplight(q, rope_shade(q, col, BAG))


STRAPS = (47, -60)  # ремни ранца: отступ


def p_belt(mat, key):
    """Ремни: потемневшие края, на ранце — дырочки ниже пряжки и её язычок."""
    q, col = base(mat, key)
    x, _, z = q.split(q.at)
    x, z = q.times(x, 1 / KP), q.math("SUBTRACT", 1200, q.times(z, 1 / KP))
    x = q.mix(q.math("GREATER_THAN", x, sum(STRAPS) / 2), q.add(x, -STRAPS[1]), q.add(x, -STRAPS[0]))
    on = q.times(q.smooth(q.facing(0, 1, 0), 0.5, 0.7), q.math("LESS_THAN", q.math("ABSOLUTE", x), 9))
    col = q.mix(q.times(q.times(stripe(q, q.math("ABSOLUTE", x), 5.6, 0.35, 0.4), on), 0.6), col, "2A140B")
    rows = q.math("ABSOLUTE", q.math("SUBTRACT", q.times(q.math("FRACT", q.times(q.add(z, -773), 1 / 9)), 9), 4.5))
    hole = q.times(q.times(q.smooth(round_(q, x, rows), 1.7, 1.1), on), q.times(q.smooth(z, 772.5, 773), q.smooth(z, 800.5, 800)))
    col = q.mix(q.times(hole, 0.95), col, "120804")
    pin = q.times(q.smooth(slab(q, x, q.add(z, -755), 1.1, 11), 0.4, -0.2), on)
    col = q.mix(q.times(q.times(q.smooth(slab(q, x, q.add(z, -756), 2.0, 11), 0.8, -0.2), on), 0.7), col, "1C0D06")
    lamplight(q, q.mix(pin, col, "D3A254"))


def p_tag(mat, key):
    """Бирка: двойная рамка по краю, три полоски под монетой, пятна и надрывы."""
    q, col = base(mat, key)
    u, _, w = TAG.local(q)
    hu, _, hw = TAG.half
    face = q.smooth(q.vec("DOT_PRODUCT", q.n, tuple(-TAG.axes[1])), 0.7, 0.9)
    d = slab(q, u, w, hu, hw)
    col = q.mix(q.times(q.times(q.smooth(q.add(d, q.mid(q.noise(5, move=8), 11.0)), -9, 1), face), 0.6), col, "8A6334")  # потемневший край
    col = q.mix(q.times(q.times(q.smooth(q.noise(3.4, move=27, detail=2.0), 0.56, 0.62), face), 0.3), col, "9C7844")
    ink = q.math("MAXIMUM", stripe(q, d, -3.4, 0.55, 0.35), q.times(stripe(q, d, -5.4, 0.2, 0.3), 0.6))
    for row, half in ((-11, 12.0), (-19.5, 12.0), (-28, 7.5)):
        ink = q.math("MAXIMUM", ink, q.smooth(slab(q, q.add(u, 12.0 - half), q.add(w, -row), half, 2.0), 0.4, -0.3))
    ink = q.times(ink, q.add(0.82, q.times(q.smooth(q.noise(9, move=4), 0.36, 0.5), 0.18)))
    col = q.mix(q.times(q.times(ink, face), 0.92), col, "3E2210")
    lamplight(q, col)


def p_coin(mat, key):
    """Монета: светлый ободок с тёмным желобком и насечкой, выпуклая середина."""
    q, col = base(mat, key)
    u, _, w = TAG.local(q)
    w = q.add(w, -18)
    d, turn = round_(q, u, w), q.times(q.math("ARCTAN2", w, u), 1 / math.tau)
    notch = q.times(stripe(q, d, 12.2, 1.2, 0.3), q.smooth(q.math("SINE", q.times(turn, 24 * math.tau)), 0.2, 0.7))
    lit = q.smooth(q.add(q.times(u, -0.6), w), -8, 9)
    col = q.mix(q.times(q.smooth(d, 9.6, 8.6), 0.55), col, q.mix(lit, "6E4A1E", "D8A654"))
    for r, half, tone, k in ((10.0, 0.6, "2E1B0A", 0.95), (11.2, 0.35, "FFE2A0", 0.7), (8.4, 0.3, "F2CE86", 0.5)):
        col = q.mix(q.times(stripe(q, d, r, half, 0.4), k), col, tone)
    lamplight(q, q.mix(q.times(notch, 0.35), col, "4A2E12"))


paint.add(own={**{key: p_plain for key in ("p_dark", "p_nail")}, **{key: p_fit for key in FITS}, **{key: p_case for key in CASE}, **{key: p_wood for key in WOOD},
               "p_belt": p_belt, "p_rope": p_rope, "p_bag": p_bag, "p_pocket": p_bag, "p_tag": p_tag, "p_coin": p_coin})


# ── формы ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def quads(a, key, rows, out):
    """Открытые грани (стенки досок): каждая — четыре точки листа, лицом по направлению out (одно на всех или своё)."""
    bm = bmesh.new()
    for i, row in enumerate(rows):
        f = bm.faces.new([bm.verts.new(V(*p)) for p in row])
        f.normal_update()
        if f.normal.dot(out[i] if isinstance(out, list) else out) < 0:
            f.normal_flip()
    a.parts.append((bm, key, None, a.group))


def nail(a, box, side, s, z, r=4.2, key="p_nail", h=0.0):
    """Шляпка гвоздя: пятигранная пирамидка."""
    ring = [(math.cos(k), math.sin(k)) for k in (math.tau * (i + 0.2) / 5 for i in range(5))]
    H(a, key, [tuple(box.on(side, s + x * r, z + y * r, h - 0.6)) for x, y in ring] + [tuple(box.on(side, s, z, h + r * 0.6))])


def frame(a, box, side, tail, post, rail, low, deep, slant, w=16.0):
    """Стенка ящика: рама из брусьев, внутри утопленные доски и раскос; tail — чей ящик (T — верхний, S — боковой), slant — куда раскос
    поднимается вдоль стенки (1 или −1), w — ширина его среза у перекладины."""
    hs, hh = box.half[1 if side[1] == "u" else 0], box.half[2]
    x, top, bot, out = hs - post, hh - rail, low - hh, box.out(side)

    def row(h, *pts):
        return [tuple(box.on(side, s, z, h)) for s, z in pts]
    quads(a, "p_rail" + tail, [row(0, (-hs, hh), (hs, hh), (hs, top), (-hs, top)), row(0, (-hs, bot), (hs, bot), (hs, -hh), (-hs, -hh))], out)
    quads(a, "p_post" + tail, [row(-0.15, (k * hs, top), (k * x, top), (k * x, bot), (k * hs, bot)) for k in (1, -1)], out)  # чуть глубже перекладин
    along, up = box.way(*((0, 1, 0) if side[1] == "u" else (1, 0, 0))), box.axes[2]
    wall = [(((-x, z), (x, z)), up * k) for z, k in ((top, -1), (bot, 1))]
    quads(a, "p_rail" + tail, [row(0, *e) + row(-deep, *reversed(e)) for e, _ in wall], [n for _, n in wall])
    wall = [(((k * x, top), (k * x, bot)), along * -k) for k in (1, -1)]
    quads(a, "p_post" + tail, [row(-0.15, *e) + row(-deep, *reversed(e)) for e, _ in wall], [n for _, n in wall])
    quads(a, "p_plank" + tail, [row(-deep, (-x, top), (x, top), (x, bot), (-x, bot))], out)
    # раскос из угла в угол проёма: лицо и два бока
    (s0, s1), (z0, z1) = (-x * slant, x * slant), (bot + 0.2, top - 0.2)
    p, o = ((s0, z0), (s1 - w * slant, z1)), ((s0 + w * slant, z0), (s1, z1))
    way = (along * (s1 - w * slant - s0) + up * (z1 - z0)).normalized()
    turn = along * (z1 - z0) - up * (s1 - w * slant - s0)
    quads(a, "p_slant" + tail, [row(-1.2, *p, *reversed(o)), row(-1.2, *p) + row(-deep, *reversed(p)), row(-1.2, *o) + row(-deep, *reversed(o))],
          [out, turn * -slant, turn * slant])
    for q in row(-1.2, *p, *o) + row(-deep, *p, *o):
        mark("p_slant" + tail, q, way)


def case(a, key, box, cut=3.0):
    """Чемодан: корпус и крышка с напуском, верхние рёбра крышки скошены."""
    seam, (hu, hv, hw) = CASE[key][1], box.half
    ring = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    H(a, key, [tuple(box.at(i * (hu - LIP), j * (hv - LIP), w)) for w in (-hw, seam + 3) for i, j in ring])
    H(a, key, [tuple(box.at(i * (hu - d), j * (hv - d), w)) for w, d in ((seam, 0), (hw - cut, 0), (hw, cut)) for i, j in ring])


def cap(a, key, box, corner, s=14.0):
    """Накладка на угол: три лепестка от вершины, края чуть над стенками; заклёпки и кант — росписью."""
    i, j, k = corner
    hu, hv, hw = (h - (LIP if k < 0 else 0) * (n < 2) for n, h in enumerate(box.half))
    t, e, f = (0.5, 0.3, -0.8 * s) if k > 0 else (1.4, 0.8, -0.8 * s)  # сверху рёбра крышки скошены

    def p(u, v, w):
        q = tuple(box.at(i * (hu + u), j * (hv + v), k * (hw + w)))
        mark(key, q, (float(min(u, v, w) > 0), s, 2), tuple(max(0.0, -n) for n in (u, v, w)))
        return q
    top, eu, ev, ew = p(t, t, t), p(-s, e, e), p(e, -s, e), p(0.8, 0.8, -s)
    rows, out = [], []
    for u, v, mid, way in ((eu, ev, p(f, f, 0.8), (0, 0, k)), (eu, ew, p(f, 0.4, f), (0, j, 0)), (ev, ew, p(0.4, f, f), (i, 0, 0))):
        rows += [(top, u, mid), (top, mid, v)]
        out += [box.way(*way)] * 2
    quads(a, key, rows, out)


def clasp(a, key, box, side, s, z, w, h, t=3.0, kind=0, seam=0.0):
    """Замок, язычок, ушко, пластина: брусок со скосами на стенке; kind — рисунок p_fit, seam — щель крышки относительно середины."""
    pts = []
    for y, d in ((-2.2, 0), (t, 1.1)):
        for i, j in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            u, v = i * (w / 2 - d), j * (h / 2 - d)
            pts.append(tuple(box.on(side, s + u, z + v, y)))
            mark(key, pts[-1], (u, v, kind), (w / 2, h / 2, seam))
    H(a, key, pts)


def grip(a, box, side, s, z, span, drop, out=9.5, w=8.5):
    """Ручка чемодана: два широких ушка на стенке и свисающая перекладина."""
    x = span / 2
    path = ((-x, 0, -1.5, out - 3, 1.25), (-x * 0.86, -drop, out - 6.5, out, 1), (x * 0.86, -drop, out - 6.5, out, 1), (x, 0, -1.5, out - 3, 1.25))
    edge = ((-1, 0.1), (-0.8, -0.9), (0.8, -0.9), (1, 0.1))  # куда смотрит внешнее ребро сечения
    verts = [tuple(box.on(side, s + p + n * w / 2 * k * e, z + q + m * w / 2 * k * e, h)) for (p, q, h0, h1, k), (n, m) in zip(path, edge) for e,
             h in ((1, h0), (1, h1), (-1, h1), (-1, h0))]
    faces = [[4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j] for i in range(3) for j in range(4)]
    solid(a, "p_grip", verts, faces + [[0, 1, 2, 3], [15, 14, 13, 12]])


def rope(a, pts, out, r=5.0):
    """Верёвка по точкам листа: сечение в пять граней, плоской стороной наружу — так круглее; out — наружу (одно или на каждую точку)."""
    c = [V(*p) for p in pts]
    n, s, verts = len(c), 0.0, []
    ROPES.extend((Vector(p), Vector(o)) for p, o in zip(pts, pts[1:]))
    outs = out if isinstance(out, list) else [out] * n
    for i, p in enumerate(c):
        d0, d1 = ((c[min(j + 1, n - 1)] - c[max(j, 0)]) if 0 <= j < n - 1 else None for j in (i - 1, i))
        d = ((d0 or d1).normalized() + (d1 or d0).normalized()).normalized()
        u = Vector((outs[i][0], outs[i][1], -outs[i][2]))
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        s += d0.length if d0 else 0.0
        big = r * KP / max(0.8, d.dot((d1 or d0).normalized()))
        for k in range(5):
            t = math.tau * (k + 0.5) / 5
            q = p + (u * math.cos(t) + v * math.sin(t)) * big
            verts.append(tuple(sheet(q)))
            NOTES.setdefault("p_rope", []).append((q, (p, u, v, Vector((s, 0, 0)))))
    faces = [[5 * i + j, 5 * i + (j + 1) % 5, 5 * i + 5 + (j + 1) % 5, 5 * i + 5 + j] for i in range(n - 1) for j in range(5)]
    solid(a, "p_rope", verts, faces + [list(range(5)), [5 * n - 1 - j for j in range(5)]])


# ── части ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
HIGH = 3.6  # середина верёвки над стенкой
BACK, FRONT, UP = (0, 1, 0), (0, -1, 0), (0, 0, -1)


def satchel(a):
    """Кожаный ранец: корпус, карман с клапаном, два ремня с пряжками, пластина с замком; лямки к плечам."""
    a.group = "Sack"
    side = [(1700, 568), (1812, 561), (1832, 580), (1850, 700), (1851, 798), (1826, 826), (1745, 836), (1698, 812)]
    rows = [(k * x, [(lerp(1775, c, f), lerp(700, r, f)) for c, r in side]) for k, x, f in ((-1, 100, 0.92), (-1, 89, 1), (1, 80, 1), (1, 91, 0.92))]
    n = len(side)
    faces = [[i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j] for i in range(3) for j in range(n)]
    solid(a, "p_bag", [(x, c, r) for x, row in rows for c, r in row], faces + [list(range(n)), [4 * n - 1 - j for j in range(n)]])
    H(a, "p_pocket", [(x - 5, c, r) for c, w, r0, r1 in ((1846, 97, 728, 806), (1868, 92, 736, 797)) for x in (-w, w) for r in (r0, r1)])
    H(a, "p_pocket", [(x - 5, c, r) for c, w, r0, r1 in ((1844, 99, 718, 748), (1866, 99, 723, 748), (1873, 94, 727, 744)) for x in (-w, w) for r in (r0, r1)])
    for x in STRAPS:
        path = [(x, 1849, 709), (x, 1873.6, 725), (x, 1869, 799), (x, 1850, 806), (x, 1825, 828)]
        ribbon(a, "p_belt", path, [(0, 1, -0.4), (0, 1, -0.3), (0, 1, 0.5), (0, 0.7, 0.7), (0, 0.7, 0.7)], 15, 3.2)
        frame4(a, "p_brass", (x, 1874, 757), (0, 1, 0.12), 21, 22, 3.8, 5.5, 0, 4.0)
    clasp(a, "p_plate", PLATE, "+v", 0, 0, 62, 50, 3.0, 4)
    clasp(a, "p_brass", PLATE, "+v", 0, -2, 17, 24, 6.4, 5)
    for k in (1, -1):
        ribbon(a, "p_belt", [(104 * k, 1566, 579), (106 * k, 1640, 574), (100 * k, 1712, 596)], [(0.35 * k, -0.1, -1)] * 3, 22, 4.0)


def boxes(a):
    """Дощатый короб сбоку, тёмное днище под чемоданами и ящик наверху."""
    a.group = "Sack"
    for side, slant in (("+u", 1), ("-u", 1)):
        frame(a, SIDE, side, "S", 17, 19, 20, 5.0, slant, 20)
        for s, z in ((-61, 57), (61, 57), (-61, -57), (61, -57)) if side == "+u" else ():  # на правом борту гвозди — росписью
            nail(a, SIDE, side, s, z, 3.8, "p_steel")
    hu, hv, hw = SIDE.half
    quads(a, "p_postS", [[tuple(SIDE.at(i * hu, k * hv, j * hw)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k in (-1, 1)], [SIDE.axes[1] * -1, SIDE.axes[1]])
    quads(a, "p_railS", [[tuple(SIDE.at(i * hu, j * hv, k * hw)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k in (-1, 1)], [SIDE.axes[2] * -1, SIDE.axes[2]])
    H(a, "p_dark", [(x, c, r + d) for x in (-114, 116) for c, r in ((1626, 562), (1812, 540)) for d in (0, 42)])
    H(a, "p_dark", [(x, c, r) for x in (-134, 122) for c in (1684, 1766) for r in (464, 548)])
    for side, slant in (("-u", -1), ("-v", -1), ("+u", 1), ("+v", 1)):
        frame(a, CRATE, side, "T", 14, 16, 15, 5.0, slant)
        x = CRATE.half[1 if side[1] == "u" else 0] - 7
        for s, z in ((-x, 45), (x, 45), (-x, -45.5), (x, -45.5))[:4 if side[0] == "-" else 2]:
            nail(a, CRATE, side, s, z)
    hu, hv, hw = CRATE.half
    quads(a, "p_plankT", [[tuple(CRATE.at(i * hu, j * hv, k * hw)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k in (-1, 1)], [CRATE.axes[2] * -1, CRATE.axes[2]])


def cases(a):
    """Шесть чемоданов: уголки, замки, ручки; на сером спереди — бирка с монетой."""
    a.group = "Sack"
    for key, (box, *_) in CASE.items():
        case(a, key, box)
    for corner in ((1, -1, 1), (-1, -1, 1), (1, -1, -1), (-1, -1, -1), (1, 1, 1), (1, 1, -1)):
        cap(a, "p_tan", GREEN, corner)
    for corner in ((-1, -1, 1), (1, -1, 1), (-1, -1, -1), (1, -1, -1)):
        cap(a, "p_tan", GREY, corner, 13)
    for corner in ((1, 1, 1), (-1, 1, 1), (1, 1, -1), (-1, 1, -1), (1, -1, 1)):
        cap(a, "p_steel", RED, corner, 15)
        cap(a, "p_tan", GREEN2, (-corner[0], *corner[1:]))
    for corner in ((1, 1, 1), (-1, 1, 1), (1, 1, -1), (-1, 1, -1)):
        cap(a, "p_steel", GREY2, corner, 11)
    for corner in ((1, -1, 1), (-1, -1, 1), (1, -1, -1), (-1, -1, -1)):
        cap(a, "p_steel", BROWN, corner)
    # язычки (рисунок 3) и замки (рисунок 1): место на стенке, ширина, высота
    for key, side, rows in (("p_green", "-v", ((-58, 11, 10, 32, "p_grip", 3), (66, 0, 9, 13, "p_tan", 3))), ("p_green", "+u", ((-46, 10, 11, 28, "p_grip", 3),)),
                            ("p_grey", "-v", ((-42, 10, 12, 25, "p_grip", 3), (57, 27, 13, 14, "p_tan", 3))),
                            ("p_red", "+v", ((44, 18, 14, 32, "p_steel", 1), (-38, 18, 14, 32, "p_steel", 1))), ("p_red", "+u", ((8, 18, 12, 32, "p_steel", 1),)),
                            ("p_green2", "+v", ((46, 14, 14, 30, "p_tan", 3), (-48, 14, 14, 30, "p_tan", 3))),
                            ("p_grey2", "+v", ((44, 9, 10, 15, "p_grip", 3), (-50, 9, 14, 22, "p_steel", 1)))):
        box, seam = CASE[key][:2]
        for s, z, w, h, code, kind in rows:
            clasp(a, code, box, side, s, z, w, h, 3.0, kind, seam - z)
    for x in (-104, 127):  # петли, которыми длинный чемодан пристёгнут к ранцу
        H(a, "p_belt", [(x + i, c, r) for i in (-7, 7) for c, r in ((1558, 552), (1553, 556), (1560, 586), (1590, 592))])
    for box, side, s, z, span, drop, ear in ((GREEN, "-v", -4, 2, 62, 17, "p_brass"), (GREEN, "+u", 7, 3, 60, 16, "p_steel"), (RED, "+v", 5, 1, 54, 18, "p_steel"),
                                             (GREEN2, "+v", -2, 1, 58, 18, "p_tan")):
        grip(a, box, side, s, z, span, drop)
        for k in (-1, 1):  # оковки ушек
            clasp(a, ear, box, side, s + k * span / 2, z + 3, 13, 10, 7.6)
    hu, hv, hw = TAG.half
    H(a, "p_tag", [tuple(TAG.at(i * (hu - d), v, j * (hw - d))) for v, d in ((hv, 0), (1.5 - hv, 0), (-hv, 1.5)) for i in (-1, 1) for j in (-1, 1)])
    out = TAG.out("-v")
    lathe(a, "p_coin", TAG.on("-v", 0, 18, 0), (out.x, out.y, -out.z), [(14, -1), (13.2, 2.4), (0, 2.6)], n=12)


def ropes(a):
    """Верёвки: две пары петель спереди, петли по бокам, крест-накрест сзади."""
    a.group = "Sack"
    lean = [UP, (0, -0.7, -0.7), (0, -0.9, -0.3), FRONT, FRONT]
    # n — соседние чуть врозь; у зелёного чемодана петли правее большой шестерни: её круг свободен
    for n, (box, u, x0, x1, root) in enumerate(((GREY, -19, -89, -80, ()), (GREY, -7, -78, -70, ()), (GREEN, 46, 107, 95, ((48, -26),)))):
        hu, hv, hw = box.half
        path = [*(box.at(*p, hw - 4) for p in root), box.at(u + 1, (30 if root else 46) - hv, hw + HIGH), box.at(u, 5 - hv, hw + HIGH), box.at(u, -hv - HIGH, hw - 6),
                BROWN.on("-v", x0, 20, HIGH + 0.25 * n), BROWN.on("-v", x1, -27, -2.5)]
        rope(a, path, [UP] * len(root) + lean)
    # крайняя передняя идёт дальше: заворачивает по крышке зелёного на левый бок и висит петлёй
    hu, hv, hw = GREEN.half
    rope(a, [BROWN.on("-v", 106, -27, -2.5), BROWN.on("-v", 118.5, 20, HIGH + 0.75), GREEN.at(57.5, -hv - HIGH, hw - 6), GREEN.at(57.5, 5 - hv, hw + HIGH),
             GREEN.at(59, 36 - hv, hw + HIGH), GREEN.at(hu - 5, 66 - hv, hw + HIGH), GREEN.at(hu + HIGH, 72 - hv, hw - 7),
             (167, 1654, 492), (174, 1667, 528), (165, 1680, 558), (125, 1691, 584), (118, 1693, 606)],
         [FRONT, FRONT, (0, -0.9, -0.3), (0, -0.7, -0.7), UP, (0.6, 0, -0.8), (1, 0, -0.2), (1, 0, 0), (1, 0, 0), (1, 0, 0.4), (0.8, 0, 0.6), (1, 0, 0)])
    hu, hv, hw = GREY.half
    rope(a, [GREY.at(-hu + 66, 6, hw + HIGH), GREY.at(-hu + 5, 10, hw + HIGH), GREY.at(-hu - HIGH, 13, hw - 7), (-163, 1648, 498),
             (-172, 1660, 530), (-164, 1672, 556), (-126, 1682, 576)],
         [UP, (-0.6, 0, -0.8), (-1, 0, -0.2), (-1, 0, 0), (-1, 0, 0), (-1, 0, 0.4), (-0.6, 0, 1)])
    # крест-накрест: с левого борта короба назад вокруг ранца и на правый борт, там — за переднюю стойку
    wide, side, tall = SIDE.half
    rope(a, [(112, 1620, 590), (134, 1682, 602), SIDE.on("+u", side - 14, -38, HIGH), (121, 1845, 684), (60, 1853, 668), (-82, 1838, 612), SIDE.on("-u", side - 4, 34, HIGH),
             SIDE.on("-u", -44, 6, 1.5), SIDE.on("-u", -60, 2, -10)],
         [(1, 0, -0.4), (1, -0.3, 0), (1, 0.3, 0), (0.7, 1, 0), BACK, (-0.3, 1, 0), (-1, 0.4, 0), (-1, 0, 0), (-1, 0, 0)])
    rope(a, [SIDE.at(wide - 14, 22, tall + 2), SIDE.at(wide + 2, 30, tall + 1), SIDE.on("+u", side - 3, 31, HIGH), (84, 1841, 611), (0, 1851, 634), (-80, 1851, 650),
             SIDE.on("-u", side - 3, -28, HIGH - 1.4), SIDE.on("-u", -44, -36, 1.5), SIDE.on("-u", -60, -38, -10)],
         [UP, (1, 0, 0.7), (1, 0.4, 0), BACK, BACK, (-0.3, 1, 0), (-1, 0.4, 0), (-1, 0, 0), (-1, 0, 0)])
    # через красный и зелёный чемоданы вниз по ранцу: одна — к ключу, другая — к пластине с замком
    hu, hv, hw = RED.half
    rope(a, [RED.at(12, hv - 58, hw + HIGH), RED.at(9, hv - 5, hw + HIGH), RED.at(8, hv + HIGH, hw - 7), RED.at(-14, hv + HIGH, -hw + 1), (32, 1847, 622), (8, 1857, 712)],
         [UP, (0, 0.7, -0.7), BACK, BACK, BACK, BACK])
    hu, hv, hw = GREEN2.half
    rope(a, [GREEN2.at(-10, 8 - hv, hw - 5), GREEN2.at(-12, hv - 5, hw + HIGH), GREEN2.at(-9, hv + HIGH, hw - 7), GREY2.on("+v", 10, -24, HIGH),
             (-66, 1845, 604), (-64, 1866, 659)],
         [UP, (0, 0.7, -0.7), BACK, BACK, BACK, BACK])


PARTS = (satchel, boxes, cases, ropes)
