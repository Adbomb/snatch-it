"""Сфинкс (босс 4, D142): краски и роспись. Здесь же масштаб модели — он нужен и формам, и краскам.

Камень — тёплый песчаник: светлый верх и тёмный низ каждой грани, швы между блоками, сколы у рёбер. Золото — чистое, с бликом сверху, стёртой
светлой кромкой, сколами и тёплой тенью в стыках. Синий — лазурит: сочный, светлая кромка, тонкие светлые трещины на больших перьях.
Светится: глаза и камни — голубым, концы маховых перьев — янтарём; грани и трещины видны и на свечении.
Порядок: colors(a) — до сборки, after(obj, a) — по готовому мешу (метки в вершинах и узлы); годится и кадрам, и запеканию.
Узлы Brush — по образцу brute2_paint.py; копия, а не import: чужой файл правит другой чат, и он ставит свой масштаб.
Зависит от: boss_parts2.py, d107_boss_kit.py, art_style.py.
"""

import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import KIT, S  # noqa: E402

KP = 0.0172  # студов в точке листа: 565 точек до макушки — 9,7 стада; в игре вдвое больше (SIZE в sphinx2_flex.py)
CY, GROUND = 1560, 1068
KIT.setup(KP, CY, GROUND)
KIT.CFG["YK"] = 1.0
KIT.BUDGET = 10000

# ключ: (основной, тёмный, светлый, кромка)
STONE = {"stone": ("D2A76F", "6E482A", "F0D29C", "FFECC4"), "stoneF": ("CC9C62", "6A4022", "F4D49A", "FFEEC4"), "stoneL": ("D4A668", "744626", "F8DCA6", "FFF2CC"), "stoneD": ("7E5030", "341B0E", "A8743F", "CE9C62"),
         "neck": ("7C5030", "2E180C", "A87644", "C89860"), "noseS": ("6A4024", "32180A", "986438", "C89458"), "hollow": ("5C3822", "341C0E", "7C5030", "94643C"), "mouth": ("7E2C24", "33100C", "A8463A", "C86A58"), "tongue": ("C25446", "6A241C", "E48270", "F6A898"), "fang": ("F0E2C0", "A88458", "FFF8E4", "FFFFFF"), "seam": ("94683C", "6A4426", "B08250", "C89A62"),
         "stoneH": ("E4C48A", "8E6238", "FCEBC0", "FFF6DA"), "stoneV": ("FFD07E", "9A6636", "FFECB4", "FFF6D4"), "stoneR": ("FFE4A8", "A87644", "FFF6D0", "FFFAE4")}  # позвонки и их светлая грань: светлее и теплее боков
GOLD = {"gold": ("C98526", "6A340A", "F6C75E", "FFEBA8"), "goldV": ("EDB448", "8A5214", "FFE696", "FFF8D0"), "goldR": ("FFD676", "A26A20", "FFF2B4", "FFFBE0"), "goldL": ("DB9C34", "7A4210", "FFDC82", "FFF4C4"), "goldD": ("965415", "451E06", "CE8A32", "F4C070"),
        "claw": ("E8A638", "8A4C12", "FFE48E", "FFF6CC"), "feather": ("B8701E", "562607", "E8A844", "FFDC90"), "featherB": ("D79E40", "844E14", "F6D27E", "FFEEB8"), "bone": ("B4762A", "62360E", "E0A648", "FAD48A"), "boneL": ("E2B054", "A06A24", "FADA8C", "FFF2C4"), "groove": ("5E3414", "2C1406", "8A5624", "B88040")}
BLUE = {"blue": ("1D499A", "0A1842", "4A80D4", "98C4FF"), "blueD": ("193F86", "081638", "3C70C2", "7CB0F2"), "blueF": ("1E489A", "0A1A44", "4A80D4", "90C0FF"),
        "blueP": ("22458C", "0C1A40", "4678C4", "8CBCF4"), "blueS": ("3A6FC4", "173A78", "74A8F0", "B4D8FF")}
DEEP = {"void": "1C0D06", "nostril": "42220F", "warm": "6A3E20", "socket": "0B1A34"}
GEM = {"eye": ("FFFFFF", "86E2FF", "2C9FE8", "0A3A80"), "gem": ("E4FFFF", "62DCFF", "1C86D8", "0C3E88"), "spark": ("CFF6FF", "7ADAF6", "3AA2DA", "1E6CB0")}
AMBER = {"amber": ("FFE894", "FFBE3E", "E2831A", "A34E0E"), "ember": ("FFE27C", "FFC03A", "F8961C", "D0620E")}
GLOW = [*GEM, *AMBER]
EMIT = {**{k: 1.5 for k in GLOW}, "spark": 1.15}  # кадр снят с экспозицией −0,58: 1,5 — цвет как в карте
SMOOTH = {"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.036, "dark": 0.2, "bump": 0.5, "no_ring": True}

# поправки: seam — швы камня (клеток на стад, ширина линии, сила), crack — светлые трещины лазурита (клеток, сила), wear — стёртая кромка,
# line — её ширина, shine — блик верха, fall — перепад верх → низ внутри детали, lift — свет на гранях вверх, vary — пятна, luck — разнобой
# соседних деталей, deep — темнота в самых узких щелях, mott — мелкая рябь, side, under — темнее грани вбок и вниз, sink — радиус глубокой тени, grime — тень у стыков, chip — сколы
HAND = {"stone": {"seam": (0.44, 0.015, 0.5), "wear": 0.8, "fall": 0.3, "lift": 0.26, "vary": 0.22, "mott": 0.12, "chip": 0.5, "luck": 0.1, "under": 0.66, "grime": 0.3},
        "stoneF": {"wear": 0.8, "fall": 0.4, "lift": 0.3, "vary": 0.25, "mott": 0.1, "chip": 0.3, "luck": 0.08, "under": 0.4, "side": 0.62, "grime": 0.5, "line": 0.03},
        "stoneH": {"wear": 0.8, "fall": 0.25, "lift": 0.2, "vary": 0.2, "mott": 0.08, "luck": 0.04, "side": 0.8, "grime": 0.35, "line": 0.03},
        "stoneL": {"wear": 0.85, "fall": 0.45, "lift": 0.32, "vary": 0.25, "mott": 0.1, "chip": 0.3, "luck": 0.05, "under": 0.42, "side": 0.62, "grime": 0.5, "line": 0.03},
        "stoneV": {"wear": 0.85, "fall": 0.25, "lift": 0.28, "vary": 0.15, "mott": 0.1, "chip": 0.3, "luck": 0.04, "side": 0.7, "grime": 0.4, "line": 0.03},
        "stoneR": {"wear": 0.6, "fall": 0.1, "lift": 0.2, "vary": 0.1, "mott": 0.06, "luck": 0.02, "side": 0.8, "grime": 0.3, "line": 0.03},
        "stoneD": {"wear": 0.3, "vary": 0.6}, "seam": {"wear": 0, "vary": 0.2, "grime": 0.0, "deep": 0.3}, "neck": {"seam": (1.1, 0.02, 0.7), "wear": 0.4, "vary": 0.6, "sink": 1.3}, "noseS": {"wear": 0.5, "shine": 0.35, "fall": 0.5, "luck": 0},
        "gold": {"wear": 0.9, "vary": 0.45, "mott": 0.2, "shine": 0.55, "fall": 0.42, "lift": 0.26, "chip": 0.35, "grime": 0.8, "luck": 0.12, "side": 0.72},
        "goldV": {"wear": 1.0, "vary": 0.3, "mott": 0.12, "shine": 0.4, "fall": 0.3, "lift": 0.24, "chip": 0.3, "grime": 0.6, "luck": 0.04, "side": 0.75},
        "goldR": {"wear": 0.6, "vary": 0.1, "shine": 0.3, "fall": 0.1, "lift": 0.2, "grime": 0.4, "luck": 0.02, "side": 0.8},
        "goldL": {"wear": 1.0, "vary": 0.4, "mott": 0.18, "shine": 0.55, "fall": 0.45, "lift": 0.24, "chip": 0.3, "grime": 0.8, "luck": 0.06, "side": 0.72},
        "claw": {"wear": 0.8, "vary": 0.2, "shine": 0.6, "fall": 0.5, "luck": 0.04, "grime": 0.3},
        "goldD": {"wear": 0.8, "shine": 0.3, "fall": 0.4, "chip": 0.3, "grime": 0.8, "luck": 0.15},
        "feather": {"wear": 1.0, "vary": 0.4, "mott": 0.2, "shine": 0.4, "fall": 0.85, "tip": True, "grime": 0.45, "luck": 0.22, "line": 0.034},
        "featherB": {"wear": 1.0, "vary": 0.4, "mott": 0.2, "shine": 0.3, "fall": 0.7, "tip": True, "grime": 0.5, "luck": 0.16, "line": 0.034},
        "bone": {"wear": 1.0, "vary": 0.2, "mott": 0.1, "shine": 0.6, "fall": 0.4, "lift": 0.34, "chip": 0.6, "grime": 0.6, "luck": 0.14, "side": 0.75, "under": 0.45, "line": 0.04},
        "boneL": {"wear": 1.0, "vary": 0.12, "mott": 0.06, "shine": 0.4, "fall": 0.3, "lift": 0.3, "chip": 0.5, "grime": 0.2, "luck": 0.1, "side": 0.85, "line": 0.04},
        "groove": {"wear": 0.4, "vary": 0.3},
        "blue": {"wear": 0.8, "shine": 0.12, "fall": 0.35, "lift": 0.1, "vary": 0.6, "luck": 0.14, "grime": 0.6, "line": 0.028},
        "blueD": {"wear": 0.85, "shine": 0.2, "fall": 0.4, "vary": 0.7, "luck": 0.1, "grime": 0.7, "line": 0.028},
        "blueF": {"wear": 1.0, "shine": 0.3, "fall": 0.85, "tip": True, "vary": 0.3, "mott": 0.15, "luck": 0.22, "grime": 0.5, "line": 0.034},
        "blueS": {"wear": 1.0, "shine": 0.2, "fall": 0.3, "vary": 0.3, "mott": 0.15, "grime": 0.4, "crack": (0.7, 0.5), "line": 0.036},
        "blueP": {"wear": 1.0, "shine": 0.25, "fall": 0.5, "tip": True, "vary": 0.4, "luck": 0.15, "grime": 0.7, "crack": (0.7, 0.55), "line": 0.036}}


def colors(a):
    for table in (STONE, GOLD, BLUE):
        for key, row in table.items():
            a.paint(key, row[0], rings=SMOOTH)
    for key, code in DEEP.items():
        a.paint(key, code)
    for table in (GEM, AMBER):
        for key, row in table.items():
            a.paint(key, row[1])
    a.finish = {"skip": tuple(a.colors)}  # тени и кромки рисует after(): общую подкраску не класть


def mul(code, k):
    return "%02X%02X%02X" % tuple(min(255, round(int(code[i:i + 2], 16) * k)) for i in (0, 2, 4))


def islands(co, mat, e):
    """Номер связной детали у каждой вершины; куски одной краски с общими углами — одна деталь."""
    n = len(co)
    _, same = np.unique(np.column_stack((np.round(co / KP * 4), mat)), axis=0, return_inverse=True)
    order = np.argsort(same.ravel(), kind="stable")
    q = same.ravel()[order]
    link = np.concatenate((e, np.column_stack((order[:-1], order[1:]))[q[:-1] == q[1:]]))
    isl = np.arange(n)
    while True:
        old = isl.copy()
        np.minimum.at(isl, link[:, 0], old[link[:, 1]])
        np.minimum.at(isl, link[:, 1], old[link[:, 0]])
        isl = isl[isl]
        if (old == isl).all():
            return isl


def marks(obj, keys):
    """Метки в вершинах, по позе покоя: hand = (высота внутри детали 0–1, вдоль длинной оси 0–1 сверху вниз, случай детали),
    spot = (поперёк −1 … 1, вдоль −1 … 1 в плоскости детали, 0) — для камней, глаз и перьев."""
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    e = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    mat = np.zeros(n, int)
    for f in me.polygons:
        mat[list(f.vertices)] = f.material_index
    isl = islands(co, mat, e.reshape(-1, 2))
    hand, spot = np.zeros((n, 3)), np.zeros((n, 3))
    hand[:, :2] = 0.5
    for i in np.unique(isl):
        m = isl == i
        p = co[m]
        lo, hi = p.min(0), p.max(0)
        if hi[2] - lo[2] > 1e-4:
            hand[m, 0] = (p[:, 2] - lo[2]) / (hi[2] - lo[2])
        c = p.mean(0)
        q = math.sin(c @ np.array((12.9898, 78.233, 37.719))) * 43758.5453
        hand[m, 2] = q - math.floor(q)
        if len(p) < 3:
            continue
        _, ax = np.linalg.eigh(np.cov((p - c).T))
        far, wide = ax[:, 2] * (-1 if ax[2, 2] > 0 else 1), ax[:, 1]
        t, u = (p - c) @ far, (p - c) @ wide
        hand[m, 1] = (t - t.min()) / max(np.ptp(t), 1e-6)
        spot[m, 0], spot[m, 1] = ((x - (x.max() + x.min()) / 2) / max(np.ptp(x) / 2, 1e-6) for x in (u, t))
    for name, x in (("hand", hand), ("spot", spot)):
        if name in me.attributes:
            me.attributes.remove(me.attributes[name])
        me.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", x.ravel())


class Brush:
    """Короткая запись узлов одного материала; всё — от места, нормали, окклюзии и меток marks."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.bsdf = next(n for n in self.nt.nodes if n.type == "BSDF_PRINCIPLED")
        self.at = self.node("TexCoord").outputs["Object"]
        self.n = self.node("NewGeometry").outputs["True Normal"]
        self.high, self.along, self.luck = self.split(self.attr("hand"))
        self.own = self.vec("ADD", self.at, self.vec("SCALE", (13.7, 7.3, 9.1), scale=self.luck))  # у каждой детали свой узор

    def node(self, kind, **values):
        n = self.nt.nodes.new("ShaderNode" + kind)
        for name, q in values.items():
            setattr(n, name, q)
        return n

    def put(self, sock, q):
        if isinstance(q, str):
            q = (*S.lin(q), 1)
        if isinstance(q, (int, float, tuple, Vector)):
            sock.default_value = q
        else:
            self.nt.links.new(q, sock)

    def math(self, op, *args):
        n = self.node("Math", operation=op)
        for i, q in enumerate(args):
            self.put(n.inputs[i], q)
        return n.outputs[0]

    def add(self, *args):
        out = args[0]
        for q in args[1:]:
            out = self.math("ADD", out, q)
        return out

    def times(self, *args):
        out = args[0]
        for q in args[1:]:
            out = self.math("MULTIPLY", out, q)
        return out

    def less(self, a, b):
        return self.math("SUBTRACT", a, b)

    def mid(self, x, k):
        """(x − 0,5) · k"""
        return self.times(self.less(x, 0.5), k)

    def vec(self, op, a, b=None, scale=None):
        n = self.node("VectorMath", operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def attr(self, name):
        return self.node("Attribute", attribute_name=name).outputs["Vector"]

    def split(self, v):
        n = self.node("SeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def smooth(self, x, lo, hi):
        n = self.node("MapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs["Value"], x)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        return n.outputs["Result"]

    def mix(self, fac, a, b, kind="MIX"):
        n = self.node("MixRGB", blend_type=kind)
        for slot, q in (("Fac", fac), ("Color1", a), ("Color2", b)):
            self.put(n.inputs[slot], q)
        return n.outputs["Color"]

    def noise(self, scale, move=0.37, detail=2.0, src=None, warp=0.0):
        mp = self.node("Mapping")
        self.put(mp.inputs["Vector"], src or self.own)
        mp.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale,) * 3
        mp.inputs["Location"].default_value = (move, move * 1.3, move * 0.7)
        n = self.node("TexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Distortion"].default_value = 1.0, detail, warp
        self.put(n.inputs["Vector"], mp.outputs["Vector"])
        return n.outputs["Fac"]

    def ramp(self, x, *stops, way="EASE"):
        n = self.node("ValToRGB")
        self.put(n.inputs["Fac"], x)
        n.color_ramp.interpolation = way
        el = n.color_ramp.elements
        for i, k in ((0, 0), (1, -1)):
            el[i].position, el[i].color = stops[k][0], (*S.lin(stops[k][1]), 1)
        for q, code in stops[1:-1]:
            el.new(q).color = (*S.lin(code), 1)
        return n.outputs["Color"]

    def ao(self, reach, samples=8):
        n = self.node("AmbientOcclusion", only_local=True, samples=samples)
        n.inputs["Distance"].default_value = reach
        return n.outputs["AO"]

    def facing(self, *d):
        return self.vec("DOT_PRODUCT", self.n, tuple(Vector(d).normalized()))

    def edge(self, width, samples=6):
        """Близость ребра (0 вдали, около 0,3 на прямом угле) и свет на нём: ребро вверх и влево — 1, вбок и вниз — 0."""
        b = self.node("Bevel", samples=samples)
        b.inputs["Radius"].default_value = width
        n = self.node("VectorMath", operation="DOT_PRODUCT")
        self.put(n.inputs[0], b.outputs["Normal"])
        self.put(n.inputs[1], self.n)
        lit = self.vec("DOT_PRODUCT", b.outputs["Normal"], tuple(Vector((-0.3, -0.42, 0.86)).normalized()))
        return self.less(1.0, n.outputs["Value"]), self.add(0.22, self.times(self.smooth(lit, -0.1, 0.72), 0.78))

    def lines(self, cells, width, src=None, wobble=0.05, lift=0.0):
        """Швы и трещины: рёбра объёмных клеток, 1 на линии. lift — та же линия выше (светлый край под швом)."""
        at = self.vec("ADD", src or self.at, (0.31, 0.17, -lift))
        shake = self.vec("SCALE", self.node_noise(at, 3.2), scale=wobble)
        v = self.node("TexVoronoi", feature="DISTANCE_TO_EDGE")
        v.inputs["Scale"].default_value = cells
        self.put(v.inputs["Vector"], self.vec("ADD", at, shake))
        return self.smooth(v.outputs["Distance"], width * cells, width * cells * 0.35)

    def node_noise(self, at, scale):
        n = self.node("TexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 1.0
        self.put(n.inputs["Vector"], at)
        return n.outputs["Color"]

    def flakes(self, cells, size, limit, move=5):
        """Сколы: гранёные пятна из клеток. Возвращает пятно и тёмную черту под ним."""
        out = []
        for shift in (0.0, 0.012):
            v = self.node("TexVoronoi")
            v.inputs["Scale"].default_value = cells
            self.put(v.inputs["Vector"], self.vec("ADD", self.own, (-shift * 0.5, 0.0, shift)))
            out.append(self.math("GREATER_THAN", self.noise(size, move=move, detail=0.0, src=v.outputs["Position"]), limit))
        return out[0], self.math("MAXIMUM", self.less(out[1], out[0]), 0.0)

    def burn(self, col):
        """Горит само: своего цвета под чужим светом нет."""
        self.put(self.bsdf.inputs["Base Color"], "000000")
        self.put(self.bsdf.inputs["Emission Color"], col)
        self.bsdf.inputs["Roughness"].default_value, self.bsdf.inputs["Specular IOR Level"].default_value = 1.0, 0.0

    def done(self, col, height=None, bump=0.3, rough=0.9, spec=0.05):
        self.put(self.bsdf.inputs["Base Color"], col)
        self.put(self.bsdf.inputs["Emission Color"], col)
        self.bsdf.inputs["Roughness"].default_value = rough
        self.put(self.bsdf.inputs["Specular IOR Level"], spec)
        if height is not None:
            b = self.node("Bump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.02
            self.put(b.inputs["Height"], height)
            self.put(self.bsdf.inputs["Normal"], b.outputs["Normal"])


def paint(mat, row, o, kind):
    """Одна рука на камень, золото и лазурит: тон → блик → сколы → швы → тень боков, низа и стыков → стёртая кромка."""
    code, dark, light, edge = row
    q = Brush(mat)
    up = q.facing(0, -0.3, 1)
    near, wide = q.ao(0.08), q.ao(o.get("joint", 0.36))
    warm = {"stone": "7A4426", "gold": "7A3A12", "blue": "2A2A5A"}[kind]
    high = q.along if o.get("tip") else q.high  # перо: корень в тени верхнего ряда, конец светлый
    tone = q.add(0.5, q.mid(q.noise(1.5, detail=2.0, warp=0.5), o.get("vary", 0.7)), q.mid(high, o.get("fall", 0.35)), q.times(up, o.get("lift", 0.2)),
                 q.mid(q.luck, o.get("luck", 0.1)), q.mid(q.noise((5.0, 5.0, 1.6), move=4.1, detail=2.0, warp=0.4), o.get("mott", 0.3)))
    col = q.ramp(tone, (0.05, dark), (0.32, mul(code, 0.8)), (0.48, code), (0.64, code), (0.98, light))
    gloss = q.times(q.smooth(q.facing(-0.35, -0.62, 0.7), 0.6, 0.98), q.add(0.35, q.times(q.high, 0.65)))
    col = q.mix(q.times(gloss, o.get("shine", 0.2)), col, light)
    (raw, sun), (broad, _) = q.edge(o.get("line", 0.036)), q.edge(0.09, 4)
    free = q.smooth(near, 0.75, 0.95)
    dent = 0.0
    if o.get("chip"):
        chip, below = q.flakes(8, 2.8, 0.53)
        strip = q.times(q.smooth(q.add(broad, q.mid(q.noise(8, move=8, detail=1.0), 0.05)), 0.012, 0.024), free)
        dent = q.times(chip, strip)
        col = q.mix(q.times(below, strip, 0.5), col, dark)
        col = q.mix(q.times(dent, 0.8 * o["chip"]), col, light)
    if o.get("seam"):  # швы между каменными блоками: тёмная линия, под ней светлая кромка нижнего блока
        cells, width, power = o["seam"]
        line, under_ = q.lines(cells, width), q.lines(cells, width, lift=-width * 1.5)
        col = q.mix(q.times(q.math("MAXIMUM", q.less(under_, line), 0.0), 0.5 * power), col, light)
        col = q.mix(q.times(line, power), col, mul(dark, 0.72))
        dent = q.add(dent, line)
    if o.get("crack"):  # лазурит: тонкие светлые трещины, местами
        cells, power = o["crack"]
        line = q.lines(cells, 0.011, src=q.own, wobble=0.12)
        some = q.smooth(q.noise(1.1, move=12, detail=0.0), 0.44, 0.56)
        col = q.mix(q.times(line, some, power), col, q.mix(0.5, light, edge))
    k = o.get("under", 0.42)
    k = q.add(k, q.times(q.smooth(up, -0.75, 0.15), 1 - k))
    if o.get("side"):
        k = q.times(k, q.add(o["side"], q.times(q.smooth(q.facing(0, -1, 0.45), -0.05, 0.6), 1 - o["side"])))
    col = q.mix(1.0, col, q.mix(k, warm, "FFFFFF"), "MULTIPLY")
    col = q.mix(q.times(q.less(1.0, q.math("POWER", wide, 1.6)), 0.5 + 0.5 * o.get("grime", 0.5)), col, q.mix(1.0, col, warm, "MULTIPLY"))
    if o.get("sink"):
        col = q.mix(q.smooth(q.ao(o["sink"]), 0.62, 0.12), col, q.mix(1.0, col, "4A2418", "MULTIPLY"))
    col = q.mix(q.times(q.smooth(near, 0.7, 0.36), o.get("deep", 0.85)), col, {"stone": "3C1E0E", "gold": "2C1204", "blue": "060A1E"}[kind])
    worn = q.add(0.45, q.times(q.smooth(q.noise(4.5, move=21, detail=2.0), 0.4, 0.55), 0.55))
    lit = q.times(free, sun, worn)
    col = q.mix(q.times(q.smooth(broad, 0.008, 0.12), lit, 0.5 * o.get("wear", 0.6)), col, light)
    col = q.mix(q.times(q.smooth(raw, 0.02, 0.055), lit, o.get("wear", 0.6)), col, edge)
    q.done(col, q.times(dent, -0.5), rough={"stone": 0.92, "gold": 0.55, "blue": 0.7}[kind], spec={"stone": 0.04, "gold": 0.18, "blue": 0.08}[kind])


def shine_gem(mat, key):
    """Глаз, камень, ромб: белая середина → голубой → синий край. У камня из середины расходятся лучи, у всех видны грани."""
    core, mid, deep, rim = GEM[key]
    q = Brush(mat)
    x, y, _ = q.split(q.attr("spot"))
    r = q.math("SQRT", q.add(q.times(x, x), q.times(y, y)))
    if key == "eye":  # взгляд: горячая точка чуть выше середины, край глаза синий
        t = q.add(q.math("POWER", r, 1.5), q.mid(q.noise(5, detail=1.0, src=q.at), 0.1))
        q.burn(q.ramp(t, (0.0, core), (0.2, "DDF9FF"), (0.44, mid), (0.7, deep), (0.9, rim), way="LINEAR"))
        return
    if key == "gem":
        ray = q.math("COSINE", q.add(q.times(q.math("ARCTAN2", y, x), 9.0), q.mid(q.noise(2.0, src=q.at), 3.0)))
        t = q.add(q.times(r, 0.86), q.times(ray, q.smooth(r, 0.08, 0.5), -0.17), q.mid(q.noise(4, detail=2.0, src=q.at), 0.2))
    else:
        t = q.times(r, 0.8)
    up = q.times(q.facing(-0.25, -0.35, 1), 0.22)
    col = q.ramp(q.less(t, up), (0.0, core), (0.3, mid), (0.68, deep), (1.0, rim), way="EASE")
    raw, _ = q.edge(0.03)
    q.burn(q.mix(q.times(q.smooth(raw, 0.02, 0.06), 0.55), col, "C8F6FF"))


def shine_amber(mat, key):
    """Горящий конец пера: янтарь, у корня темнее, трещины и светлые рёбра видны и на свечении; ember — раскалённая полоса."""
    core, light, code, dark = AMBER[key]
    q = Brush(mat)
    x, _, _ = q.split(q.attr("spot"))
    raw, _ = q.edge(0.045)
    face = q.times(q.facing(-0.5, -0.5, 0.55), 0.2)
    if key == "ember":
        t = q.add(q.times(q.math("ABSOLUTE", x), 0.55), q.times(q.along, 0.12), q.mid(q.noise(3, src=q.at), 0.2))
        q.burn(q.ramp(q.less(t, face), (0.0, core), (0.35, light), (0.75, code), (1.0, dark)))
        return
    t = q.add(0.42, q.mid(q.along, 0.95), q.mid(q.noise(1.6, detail=2.0, warp=0.5), 0.45), face)
    col = q.ramp(t, (0.05, dark), (0.38, code), (0.72, light), (1.0, core))
    # раскалённый стержень вдоль пера, чуть неровный: ломаная линия читалась бы буквой
    zig = q.mid(q.math("PINGPONG", q.add(q.times(q.along, 2.6), q.luck), 0.5), 2.0)
    far = q.math("ABSOLUTE", q.add(q.times(x, 1.0), q.times(zig, 0.1), 0.08))
    here = q.times(q.smooth(q.along, 0.3, 0.45), q.smooth(q.along, 0.97, 0.85))
    line, halo = q.times(q.smooth(far, 0.1, 0.05), here), q.times(q.smooth(far, 0.42, 0.1), here)
    col = q.mix(q.times(halo, 0.3), col, light)
    col = q.mix(q.times(line, 0.6), col, core)
    q.burn(q.mix(q.times(q.smooth(raw, 0.02, 0.07), 0.85), col, core))


def after(obj, a):
    """Роспись по готовому мешу: метки в вершинах и узлы всех красок."""
    marks(obj, list(a.colors))
    for mat, key in zip(a.materials, a.colors):
        for table, kind in ((STONE, "stone"), (GOLD, "gold"), (BLUE, "blue")):
            if key in table:
                paint(mat, table[key], HAND.get(key, {}), kind)
        if key in GEM:
            shine_gem(mat, key)
        elif key in AMBER:
            shine_amber(mat, key)
        elif key in DEEP:
            b = Brush(mat).bsdf
            b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = 1.0, 0.0
