"""Дракон (босс 10, D142): краски и роспись — чешуя, золото, огонь, перепонка.

Расписано узлами: светлый верх и тёмный низ каждой детали, переход от корня к концу (чешуя, шип, рог), стёртая светлая кромка сверху,
малиновый отсвет неба на гранях назад, тень в стыках, отсвет огня из трещины и пасти на соседних гранях, царапины и сколы на золоте.
Порядок: colors(a) — до сборки, note(a) — сразу после неё (запоминает низ–верх, корень–конец и случай каждой детали), after(obj, a) — по
готовому мешу. Класс Brush — короткая запись узлов, взят из brute2_paint.py (копия: файлы боссов друг от друга не зависят).
Зависит от: dragon2_forms.py, dragon2_wing.py (жилы), dragon2.py (трещина), art_style.py.
"""

import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_parts2 import S, V  # noqa: E402

from dragon2_forms import GRAD, KP  # noqa: E402

# чешуя и кость: ключ: (низ, тень, основной, светлый, верх)
RED = {"scale": ("480A0A", "76100F", "AE1114", "D02A20", "E85A40"), "scaleL": ("46060C", "8E0F14", "C21C1C", "DE3E2E", "F47A5C"), "scaleD": ("420B09", "5C0F0C", "7E0D10", "A61A16", "CC402C"),
       "body": ("460C09", "5E110D", "7A1210", "9C1A14", "BC3A26"), "bone": ("440A0A", "66100E", "9C1214", "C62C20", "E8664C"),
       "tongue": ("4A1002", "8A2604", "B83C08", "D85A10", "F08A2C")}
# золото: ключ: (низ, тень, основной, светлый, верх, кромка)
GOLD = {"horn": ("6A3408", "A8661A", "DCA23E", "F2C666", "FFE59E", "FFF6D2"), "tooth": ("8A5A20", "C89A4C", "ECCF8A", "F8E6B4", "FFF6DC", "FFFBEC"), "rim": ("5E3410", "9A6020", "CC943C", "E8BE68", "FADE98", "FFF2C8"),
        "plate": ("3E1C06", "7E4814", "B27628", "D29C48", "EEC880", "FFE8AE"), "plateD": ("2C1405", "58300E", "885420", "AC7430", "D09C50", "F2CC84"), "bolt": ("4E2A0C", "8A5A24", "C8A05A", "E6CA8C", "FBEAC0", "FFF6D8"),
        "flare": ("A83404", "D8600C", "F2951E", "FAC04C", "FFEAA0", "FFF8D8")}
PLAIN = {"dark": "2A0507", "hole": "2A0504", "eye": "FFD84A", "fire": "FF8A1C", "ember": "FF9A24", "seam": "FF8A24", "web": "D8281C"}
GLOW = ["eye", "fire", "ember", "seam", "web", "flare"]
EMIT = {"eye": 1.6, "fire": 1.5, "ember": 1.5, "seam": 1.4, "web": 1.0, "flare": 1.0}
NOTE = {}


def colors(a):
    for key, row in (*RED.items(), *GOLD.items()):
        a.paint(key, row[2], rings={"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.036, "dark": 0.2, "bump": 0.5, "no_ring": True})
    for key, code in PLAIN.items():
        a.paint(key, code)
    a.finish = {"skip": tuple(a.colors)}


def spot(co):
    return tuple(round(c * 2000) for c in co)


def note(a):
    """Каждой вершине: высота внутри детали 0–1, путь от корня к концу 0–1, случай детали."""
    NOTE.clear()
    for i, (bm, key, _, _) in enumerate(a.parts):
        z = [v.co.z for v in bm.verts]
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        q = math.sin(c.dot(Vector((12.9898, 78.233, 37.719)))) * 43758.5453
        p0, p1 = GRAD.get(i, (None, None))
        for v in bm.verts:
            high = (v.co.z - min(z)) / max(1e-5, max(z) - min(z))
            t = high if p0 is None else min(1.0, max(0.0, (v.co - p0).dot(p1 - p0) / max(1e-9, (p1 - p0).length_squared)))
            NOTE.setdefault((key, spot(v.co)), {})[i] = (high, t, q - math.floor(q))


def marks(obj, keys):
    """Метки берутся у той детали, чья грань: у соседних деталей бывают общие точки, а чужая метка растягивает узор в полоски."""
    me = obj.data
    out, lost = np.full((len(me.vertices), 3), 0.5), 0
    for f in me.polygons:
        key = keys[f.material_index]
        found = [near_note(key, spot(me.vertices[i].co)) for i in f.vertices]
        same = set.intersection(*(set(q) for q in found))
        for i, q in zip(f.vertices, found):
            if q:
                out[i] = q[min(same)] if same else next(iter(q.values()))
            else:
                lost += 1
    if lost:
        print("DRAGON_NOTE без меток:", lost)
    if "hand" in me.attributes:
        me.attributes.remove(me.attributes["hand"])
    me.attributes.new("hand", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", out.ravel())


def near_note(key, p):
    """Метки деталей в точке p; место округлено — смотрим и соседние клетки."""
    return NOTE.get((key, p)) or next((NOTE[key, q] for q in ((p[0] + x, p[1] + y, p[2] + z) for x in (0, -1, 1) for y in (0, -1, 1) for z in (0, -1, 1)) if (key, q) in NOTE), {})


class Brush:
    """Короткая запись узлов одного материала; всё — от места, нормали, окклюзии и меток: годится и в кадр, и в запекание."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.bsdf = next(n for n in self.nt.nodes if n.type == "BSDF_PRINCIPLED")
        self.at = self.node("TexCoord").outputs["Object"]
        self.n = self.node("NewGeometry").outputs["True Normal"]
        self.high, self.tip, self.luck = self.split(self.attr("hand"))
        self.own = self.vec("ADD", self.at, self.vec("SCALE", (13.7, 7.3, 9.1), scale=self.luck))  # у каждой детали свой узор
        self.half = self.vec("MULTIPLY", self.vec("ABSOLUTE", self.at), (1, 0, 0))
        self.half = self.vec("ADD", self.half, self.vec("MULTIPLY", self.at, (0, 1, 1)))  # правая сторона — на левую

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

    def inv(self, x):
        return self.math("SUBTRACT", 1.0, x)

    def mid(self, x, k):
        """(x − 0,5) · k"""
        return self.times(self.math("SUBTRACT", x, 0.5), k)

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

    def lift(self, ao, least):
        """Место у сустава, в покое закрытое соседней деталью: в движении оно открывается, поэтому тень там не темнее least (метка loose — bake)."""
        return self.math("MAXIMUM", ao, self.times(self.node("Attribute", attribute_name="loose").outputs["Fac"], least))

    def raised(self, v, least):
        """У сустава (метка loose) число v не меньше least; least бывает и ниже нуля."""
        loose = self.node("Attribute", attribute_name="loose").outputs["Fac"]
        return self.add(v, self.times(loose, self.math("MAXIMUM", self.add(least, self.times(v, -1.0)), 0.0)))

    def facing(self, *d):
        return self.vec("DOT_PRODUCT", self.n, tuple(Vector(d).normalized()))

    def edge(self, width, samples=6):
        """Близость ребра (0 вдали, около 0,3 на прямом угле) и свет на нём: ребро вверх и вперёд — 1, вниз — 0."""
        b = self.node("Bevel", samples=samples)
        b.inputs["Radius"].default_value = width
        n = self.node("VectorMath", operation="DOT_PRODUCT")
        self.put(n.inputs[0], b.outputs["Normal"])
        self.put(n.inputs[1], self.n)
        lit = self.vec("DOT_PRODUCT", b.outputs["Normal"], tuple(Vector((-0.1, -0.5, 0.86)).normalized()))
        return self.math("SUBTRACT", 1.0, n.outputs["Value"]), self.add(0.05, self.times(self.smooth(lit, -0.25, 0.6), 0.95))

    def cells(self, size, move=0.0, src=None):
        """Гранёные клетки: случайное число клетки 0–1 — осколки света на ткани, сколы на золоте."""
        v = self.node("TexVoronoi")
        v.inputs["Scale"].default_value = size
        self.put(v.inputs["Vector"], self.vec("ADD", src or self.own, (move, move, move)))
        return self.split(v.outputs["Color"])[0]

    def scratches(self, across=14.0, along=1.5, more=0.0):
        """Царапины: редкие прямые чёрточки по плоскости грани, у детали одно направление — линия не загибается, буквы и крестики не выходят."""
        u, v, _ = S._face_coords(self.nt)
        c = self.node("CombineXYZ")
        self.put(c.inputs["X"], self.add(u, self.times(self.luck, 5.0)))
        self.put(c.inputs["Y"], v)
        place = self.noise((2.6, 2.6, 1), move=15, detail=0.0, src=c.outputs["Vector"])
        here = self.smooth(place, 0.46 - more, 0.52 - more)
        r = self.node("VectorRotate", rotation_type="Z_AXIS")
        self.put(r.inputs["Vector"], c.outputs["Vector"])
        self.put(r.inputs["Angle"], self.add(-0.95, self.times(self.math("GREATER_THAN", self.luck, 0.5), 1.57), self.mid(self.luck, 0.7)))
        out = []
        for shift in (0.16, 0.0):  # светлый край рядом с тёмной бороздой
            n = self.node("TexVoronoi")
            n.inputs["Scale"].default_value = 1.0
            self.put(n.inputs["Vector"], self.vec("ADD", self.vec("MULTIPLY", r.outputs["Vector"], (across, along, 0.0)), (shift, 0.0, 0.0)))
            some = self.math("GREATER_THAN", self.split(n.outputs["Color"])[1], 0.7 - more)
            out.append(self.times(here, some, self.smooth(n.outputs["Distance"], 0.26, 0.17)))
        return out[0], out[1]

    def near(self, segs, src=None):
        """Расстояние (в точках листа) до ближайшего из отрезков (начало, конец, толщина 1 = 1 точка) в студах модели, минус толщина."""
        src, best = src or self.half, None
        for p, q, w in segs:
            p, q = Vector(p), Vector(q)
            d = q - p
            k = self.math("MULTIPLY", self.vec("DOT_PRODUCT", self.vec("SUBTRACT", src, tuple(p)), tuple(d)), 1 / max(1e-9, d.length_squared))
            k = self.math("MINIMUM", self.math("MAXIMUM", k, 0.0), 1.0)
            far = self.vec("DISTANCE", src, self.vec("ADD", tuple(p), self.vec("SCALE", tuple(d), scale=k)))
            far = self.math("SUBTRACT", self.times(far, 1 / KP), w)
            best = far if best is None else self.math("MINIMUM", best, far)
        return best

    def burn(self, col):
        """Горит само: своего цвета под чужим светом нет."""
        self.put(self.bsdf.inputs["Base Color"], "000000")
        self.put(self.bsdf.inputs["Emission Color"], col)
        self.bsdf.inputs["Roughness"].default_value, self.bsdf.inputs["Specular IOR Level"].default_value = 1.0, 0.0

    def done(self, col, height=None, bump=0.25, rough=0.9, spec=0.05):
        self.put(self.bsdf.inputs["Base Color"], col)
        self.put(self.bsdf.inputs["Emission Color"], col)
        self.bsdf.inputs["Roughness"].default_value = rough
        self.put(self.bsdf.inputs["Specular IOR Level"], spec)
        if height is not None:
            b = self.node("Bump")
            b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = bump, 0.02
            self.put(b.inputs["Height"], height)
            self.put(self.bsdf.inputs["Normal"], b.outputs["Normal"])


def hot(q, col, chest, power=1.0):
    """Отсвет огня: золото и чешуя у трещины, у глаз и в пасти теплее. chest — отрезки трещины в студах."""
    lamps = [(q.near(chest), 15.0, "FF7A1C", 0.85 * power)]
    for p, reach, code, k in (((32, 1338, 588), 24, "FF3C08", 1.0), ((36, 1350, 634), 32, "FF5210", 0.62), ((14, 1306, 652), 38, "FF6A14", 0.85)):
        lamps.append((q.times(q.vec("DISTANCE", q.half, tuple(V(*p))), 1 / KP), reach, code, k))
    for far, reach, code, k in lamps:
        f = q.smooth(far, reach, 0.5)
        warm = q.vec("ADD", q.vec("SCALE", q.mix(1.0, col, code, "MULTIPLY"), scale=1.9), tuple(c * 0.10 for c in S.lin(code)))
        col = q.mix(q.times(q.math("POWER", f, 1.6), k), col, warm)
    return col


# трещины на куполах наплечников, по виду спереди
SPLIT = [((158, 634), (166, 650), 0.5), ((166, 650), (163, 663), 0.3), ((166, 650), (180, 663), 0.4), ((180, 663), (184, 677), 0.2), ((125, 636), (133, 650), 0.4), ((133, 650), (129, 668), 0.3)]


def hand_red(mat, row, chest, o):
    """Чешуя: спокойные большие грани, у корня темно, к свободному краю светлее; кромка коралловая; сверху назад — тёплый бордовый отсвет."""
    q = Brush(mat)
    low, shade, main, light, top = row
    up = q.facing(0, -0.35, 1)
    wide, near = q.lift(q.ao(0.42), 0.68), q.lift(q.ao(0.08), 0.62)
    tone = q.add(0.36, q.mid(q.noise(1.6, detail=2.0, warp=0.5), 0.45), q.mid(q.high, 0.22), q.mid(q.tip, o.get("run", 0.34)), q.times(q.math("MAXIMUM", q.facing(-0.12, -0.5, 0.85), -0.45), 0.36), q.mid(q.luck, 0.14),
                 q.mid(q.noise((7, 7, 2.2), move=4, detail=2.0, warp=0.3), 0.16))
    col = q.ramp(tone, (0.04, low), (0.28, shade), (0.5, main), (0.68, light), (0.98, top))
    sky = q.times(q.smooth(q.facing(0.25, 0.75, 0.62), 0.45, 0.95), 0.42)
    col = q.mix(sky, col, q.mix(0.4, col, "9A3038"))
    lit, cut = q.scratches(more=-0.05)
    col = q.mix(q.times(cut, 0.4), col, low)
    col = q.mix(q.times(lit, 0.32), col, light)
    under = q.lift(q.add(0.6, q.times(q.smooth(up, -0.8, 0.1), 0.4)), 0.95)  # низ не чёрный: ладонь в рыке повёрнута к игроку, подмышка на замахе — тоже
    col = q.mix(1.0, col, q.mix(under, "7A3A30", "FFFFFF"), "MULTIPLY")
    col = q.mix(q.inv(q.math("POWER", wide, 1.6)), col, q.mix(1.0, col, "5C1016", "MULTIPLY"))
    col = q.mix(q.times(q.smooth(q.lift(q.ao(1.0), 0.45), 0.6, 0.1), 0.8), col, q.mix(1.0, col, "4A0E16", "MULTIPLY"))
    col = q.mix(1.0, col, "66160D", "LIGHTEN")  # тень — тёмно-бордовая, 66160D листа, не чёрная (владелец 2026-12-30)
    col = q.mix(q.times(q.smooth(near, 0.72, 0.34), 0.9), col, "180204")
    free = q.smooth(near, 0.76, 0.95)
    (raw, sun), (broad, _) = q.edge(0.034), q.edge(0.09, 4)
    worn = q.add(0.5, q.times(q.smooth(q.noise(4.2, move=21, detail=2.0), 0.38, 0.56), 0.5))
    line = q.times(free, q.lift(sun, 0.6), worn)  # у суставов кромки граней видны и снизу: иначе там гладкое тёмное пятно
    col = q.mix(q.times(q.smooth(broad, 0.008, 0.12), line, 0.5), col, light)
    col = q.mix(q.times(q.smooth(raw, 0.02, 0.055), line, o.get("edge", 0.9)), col, o.get("rim", "FFA686"))
    if o.get("split"):
        segs = [(V(p[0], 1500, p[1]), V(e[0], 1500, e[1]), w) for p, e, w in SPLIT]
        far = q.add(q.near(segs, q.vec("MULTIPLY", q.half, (1, 0, 1))), q.mid(q.noise(5.0, detail=2.0), 2.4))
        front = q.smooth(q.facing(0, -1, 0), 0.05, 0.3)
        col = q.mix(q.times(front, q.smooth(far, 5, 0.5), 0.5), col, "F0401C")
        col = q.mix(q.times(front, q.smooth(far, 0.7, 0.0)), col, "FFB45C")
    q.done(hot(q, col, chest, o.get("hot", 1.0)), q.times(cut, -0.5), rough=0.8, spec=0.06)


def hand_gold(mat, row, chest, o):
    """Золото рисованное, без металла: у корня рыже-коричневое, к острию кремовое; снизу рыжий отсвет; сколы, вмятины, царапины."""
    q = Brush(mat)
    low, shade, main, light, top, rim = row
    up = q.raised(q.facing(-0.1, -0.45, 1), o.get("least", -0.3))  # плита под челюстью смотрит вниз: без этого она чёрная
    wide, near = q.lift(q.ao(0.36), 0.68), q.lift(q.ao(0.07), 0.62)
    tone = q.add(0.4, q.mid(q.noise(1.3, detail=1.0), o.get("spot", 0.3)), q.mid(q.high, o.get("fall", 0.2)), q.mid(q.tip, o.get("run", 0.55)), q.times(up, 0.34), q.times(q.facing(-0.8, -0.5, 0.2), 0.12), q.mid(q.luck, 0.14))
    col = q.ramp(tone, (0.04, low), (0.28, shade), (0.5, main), (0.7, light), (1.0, top))
    dirt = q.noise(2.4, move=27, detail=1.0)
    col = q.mix(q.times(q.smooth(dirt, 0.54, 0.72), o.get("dirt", 0.35)), col, shade)
    lit, cut = q.scratches(more=o.get("scratch", 0.05))
    dent = 0.0
    (raw, sun), (broad, _) = q.edge(o.get("line", 0.036)), q.edge(0.09, 4)
    free = q.smooth(near, 0.76, 0.95)
    if o.get("chip"):  # сколы и вмятины у кромок
        chip = q.math("GREATER_THAN", q.cells(8.0), 0.68)
        dent = q.times(chip, q.smooth(broad, 0.012, 0.03), free, o["chip"])
        col = q.mix(q.times(dent, 0.7), col, shade)
    col = q.mix(q.times(cut, o.get("cut", 0.42)), col, low)
    col = q.mix(q.times(lit, o.get("cut", 0.42), 0.7), col, top)
    under = q.lift(q.add(0.6, q.times(q.smooth(up, -0.8, 0.1), 0.4)), 0.95)
    col = q.mix(1.0, col, q.mix(under, "9A4A18", "FFFFFF"), "MULTIPLY")
    col = q.mix(q.inv(q.math("POWER", wide, 1.5)), col, q.mix(1.0, col, "8A4416", "MULTIPLY"))
    col = q.mix(q.times(q.smooth(near, 0.72, 0.36), 0.88), col, "1E0B03")
    worn = q.add(0.55, q.times(q.smooth(q.noise(4.5, move=21, detail=2.0), 0.4, 0.55), 0.45))
    line = q.times(free, sun, worn)
    col = q.mix(q.times(q.smooth(broad, 0.008, 0.12), line, 0.55), col, light)
    col = q.mix(q.times(q.smooth(raw, 0.02, 0.055), line, o.get("edge", 0.95)), col, rim)
    q.done(hot(q, col, chest, o.get("hot", 1.0)), q.times(q.add(dent, q.times(cut, 0.8)), -0.5), rough=0.6, spec=0.14)
    return q, col


def hand_fire(mat):
    """Полость пасти: в середине и у углов рта жёлтое, к стенкам рыжее и красное."""
    q = Brush(mat)
    d = q.vec("LENGTH", q.vec("MULTIPLY", q.vec("SUBTRACT", q.half, tuple(V(0, 1312, 646))), (1 / (25 * KP), 0.0, 1 / (30 * KP))))
    far = q.times(q.vec("DISTANCE", q.half, tuple(V(34, 1350, 624))), 1 / (26 * KP))
    lick = q.smooth(q.noise((7, 7, 2.0), src=q.at, detail=1.0, warp=1.2), 0.4, 0.6)
    t = q.add(q.times(q.math("MINIMUM", d, q.add(far, 0.12)), 0.8), q.mid(q.noise((3.4, 3.4, 2.0), src=q.at, detail=2.0, warp=0.8), 0.3), q.mid(lick, 0.1))
    q.burn(q.ramp(t, (0.0, "FFF89A"), (0.2, "FFDC3C"), (0.4, "FF981C"), (0.62, "EE520C"), (0.85, "B42406"), (1.0, "6E0E04"), way="LINEAR"))


def hand_ember(mat, chest, core):
    """Трещина: раскалённая середина, лучи рыжее к концам, дальше — тёмная щель."""
    q = Brush(mat)
    d = q.times(q.vec("DISTANCE", q.half, tuple(core)), 1 / KP)
    side = q.smooth(q.near(chest), 0.0, 7.0)
    t = q.add(q.times(d, 1 / 108), q.times(side, 0.6), q.mid(q.noise(6, src=q.at, detail=2.0), 0.16))
    q.burn(q.ramp(t, (0.0, "FFFFE0"), (0.12, "FFF6A0"), (0.3, "FFCE3C"), (0.55, "FF921C"), (0.8, "E4500C"), (1.0, "5A1004"), way="LINEAR"))


def hand_seam(mat):
    q = Brush(mat)
    q.burn(q.ramp(q.add(q.noise(3.0, src=q.at, detail=2.0, warp=0.4), q.times(q.smooth(q.ao(0.1), 0.8, 0.3), 0.25)), (0.3, "FFC440"), (0.5, "FF8A1C"), (0.75, "D8440C"), way="LINEAR"))


def hand_eye(mat):
    q = Brush(mat)
    d = q.times(q.vec("DISTANCE", q.half, tuple(V(31, 1337, 589.5))), 1 / KP)
    q.burn(q.ramp(q.times(d, 1 / 13), (0.0, "FFFDC8"), (0.3, "FFF070"), (0.6, "FFC828"), (0.85, "FF8A12"), (1.0, "F04E0A"), way="LINEAR"))


def hand_web(mat, veins, arms):
    """Перепонка: вверху и у пальцев красная, к рваному краю рыжая и жёлтая; светится насквозь, жилы горят. Место жил — по виду спереди.
    У костей руки крыла (arms) нет ни тёмной тени, ни линии кромки: полотно там скользит по кости, и её запечённый контур вылез бы при сгибе."""
    q = Brush(mat)
    row = q.times(q.math("SUBTRACT", V(0, 0, 0).z, q.split(q.at)[2]), 1 / KP)  # строка листа
    flat = q.vec("MULTIPLY", q.half, (1, 0, 1))
    shard = q.cells(1.05, src=q.vec("MULTIPLY", flat, (1.0, 0, 0.6)))
    far = q.add(q.near(veins, flat), q.mid(q.noise(2.6, src=flat, detail=2.0), 5.0))  # жила то толще, то тоньше
    arm = q.smooth(q.near(arms, flat), 95, 55)
    shade = q.math("MAXIMUM", q.ao(0.5), q.math("MAXIMUM", q.times(arm, 0.85), 0.7))  # темнее нельзя: у зубцов края выходят тёмные клинья
    t = q.add(q.times(q.add(row, -466.0), 1 / 297), q.mid(shard, 0.2), q.mid(q.noise((2.6, 2.6, 0.9), src=q.at, detail=2.0, warp=0.4), 0.4), q.times(q.smooth(far, 26, 2), 0.1), q.mid(q.math("ABSOLUTE", q.facing(0.3, -0.8, 0.5)), 0.55), q.times(q.inv(shade), -0.35), -0.06)
    col = q.ramp(t, (0.0, "7E070C"), (0.25, "B01312"), (0.48, "D62E12"), (0.66, "EC6414"), (0.82, "F6981F"), (1.0, "FFC838"), way="LINEAR")
    col = q.mix(q.times(q.smooth(q.edge(0.05)[0], 0.02, 0.1), q.inv(arm), 0.2), col, "FFB050")
    halo, core = q.times(q.smooth(far, 8, 0.3), 0.45), q.smooth(far, 0.75, -0.2)
    col = q.mix(halo, col, "FF7A18")
    col = q.mix(core, col, q.mix(q.smooth(row, 495, 640), "FF9236", "FFEE80"))
    col = q.mix(q.times(q.smooth(shade, 0.55, 0.2), 0.7), col, "3A0508")
    q.done(col, rough=0.75, spec=0.08)
    glow = q.mix(q.math("MINIMUM", q.add(0.16, core, q.times(halo, 0.3), q.times(q.smooth(row, 495, 756), 0.3)), 1.0), "000000", col)
    q.put(q.bsdf.inputs["Emission Color"], glow)


# поправки: run — перепад от корня к концу, fall — верх–низ, chip — сколы, scratch — больше царапин, line и edge — кромка, dirt — потемнение, hot — отсвет огня
HAND = {"scaleL": {"rim": "FFC4A0", "split": True}, "scaleD": {"rim": "F07A60", "edge": 0.75}, "body": {"rim": "B04030", "edge": 0.5, "hot": 0.3}, "bone": {"rim": "F29A86", "run": 0.1},
        "horn": {"run": 0.75, "chip": 0.35, "cut": 0.35, "scratch": -0.06, "dirt": 0.15, "spot": 0.2}, "tooth": {"run": 0.7, "scratch": -0.1, "hot": 0.7, "cut": 0.0}, "rim": {"chip": 0.4, "cut": 0.55, "scratch": 0.02, "run": 0.0, "line": 0.04}, "plate": {"chip": 0.8, "cut": 0.6, "scratch": 0.05, "run": 0.2, "line": 0.045},
        "plateD": {"least": 0.3, "chip": 0.6, "cut": 0.55, "scratch": 0.03, "run": 0.2}, "bolt": {"scratch": -0.1, "run": 0.0, "fall": 0.5}, "flare": {"run": 1.0, "cut": 0.0, "dirt": 0.0, "hot": 0.0, "spot": 0.2}}


def after(obj, a):
    from dragon2 import CRACK, chest
    from dragon2_wing import ARMS, VEINS
    marks(obj, list(a.colors))
    crack = [(V(*chest(*p, 6)), V(*chest(*e, 6)), w) for p, e, w in CRACK]
    veins = [(V(p[0], 1500, p[1]), V(e[0], 1500, e[1]), w) for p, e, w in VEINS]
    arms = [(V(p[0], 1500, p[1]), V(e[0], 1500, e[1]), 0.0) for p, e in ARMS]
    for mat, key in zip(a.materials, a.colors):
        o = HAND.get(key, {})
        if key in RED:
            hand_red(mat, RED[key], crack, o)
        elif key in GOLD:
            q, col = hand_gold(mat, GOLD[key], crack, o)
            if key in GLOW:  # огненный кристалл: у корня горит изнутри, к острию — просто золото
                q.put(q.bsdf.inputs["Emission Color"], q.mix(q.times(q.smooth(q.tip, 0.62, 0.08), 0.75), "000000", q.mix(1.0, col, "FF8A2C", "MULTIPLY")))
        elif key == "fire":
            hand_fire(mat)
        elif key == "ember":
            hand_ember(mat, crack, V(*chest(0, 804, 4)))
        elif key == "seam":
            hand_seam(mat)
        elif key == "eye":
            hand_eye(mat)
        elif key == "web":
            hand_web(mat, veins, arms)
        else:
            q = Brush(mat)
            q.done(hot(q, q.mix(1.0, PLAIN[key], "FFFFFF", "MULTIPLY"), crack, 0.4), rough=1.0, spec=0.0)
