"""Крысиный король (босс 3, D142): краски и роспись.

Расписано «от руки» узлами: спокойный тон, светлый верх и тёмный низ каждой детали, грани золота — разного тона, светлая стёртая кромка
сверху, тень в стыках, царапины на стали, отсвет глаз и камней. Шерсть — картинкой прядей (ratking2_fur.py).
Порядок: colors(a) — до сборки, after(obj, a) — по готовому мешу; нужен и кадрам, и запеканию.
Зависит от: ratking2_forms.py, ratking2_fur.py, art_style.py.
"""

import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ratking2_fur as FUR  # noqa: E402
from boss_parts2 import S  # noqa: E402
from ratking2_forms import KP, V  # noqa: E402

RING = {"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.036, "dark": 0.2, "bump": 0.5, "no_ring": True}
# металл: основной, тёмный, светлый, кромка
METAL = {"gold": ("B97E28", "55290A", "EBB650", "FFE9A4"), "goldD": ("9A6824", "43210A", "CC963E", "EEC670"), "goldH": ("C0852A", "5E300A", "F3BF57", "FFEDB0"),
         "steel": ("555254", "1B181B", "98938E", "EDE6DA"), "steelD": ("403C40", "151215", "6D6866", "C6C0B6"), "steelB": ("2F2C33", "100E12", "545158", "A29EA0"), "stud": ("A8874E", "46300F", "E2C684", "FFF0BE")}
# ткань, кожа, голая шкура: основной, тёмный, светлый, кромка
CLOTH = {"cap": ("8E2438", "3C0A18", "BE4256", "DE7480"), "wrap": ("54141F", "20050A", "742632", "9A4650"), "cord": ("5E182A", "280612", "802E44", "A65266"),
         "tassel": ("5C1830", "260614", "802C46", "A8566C"), "ribbon": ("C8B28C", "77603E", "E6D6B2", "F8EED2"), "leather": ("5E3524", "28130C", "87543A", "AE7A58"),
         "ear": ("CF7E68", "7C3A2E", "F0AC96", "FFD0BC"), "earD": ("9A4636", "4C1C16", "BC6450", "D88A74"), "nose": ("EC8C84", "A84646", "FFBEB2", "FFE4DA"),
         "tooth": ("DCCBA2", "8C7448", "F4EACC", "FFFBEA"), "whisk": ("DCD0BC", "9C8E78", "F6F0E2", "FFFFFF"), "mouth": ("3C1214", "180607", "5C2224", "6C2C2C"),
         "leatherL": ("6A3E29", "2E150C", "915B3C", "C28E68"), "belt": ("5C221F", "240A0A", "82352E", "B4685A"), "seal": ("741C34", "2E0612", "A03450", "CC6A80"),
         "cape": ("7E1C30", "280713", "A83040", "D86A66"), "capeD": ("6A1C38", "2C0A1C", "8E2C4C", "AC4C66"), "flag": ("8E2036", "340714", "B43648", "DA6C70"),
         "tail": ("C08874", "6C3A30", "E2B09C", "FAD6C6"),
         "lid": ("6E594C", "33251D", "8E7665", "B09684")}
# камни: четыре тона огранки и сила света
GEM = {"gem": (("064A28", "0E9446", "28D872", "B4FFD0"), 0.95), "gemS": (("07652F", "14B454", "3CF088", "D0FFE0"), 1.35), "orb": (("0A8038", "1CCA5C", "4CFA94", "D8FFE6"), 1.45),
       "glass": (("04381C", "086A34", "12924A", "1CB45E"), 1.0)}
PLAIN = {"dark": "120C0A", "socket": "1A100C", "eye": "22E060", "mail": "3A3A42"}
GLOW = [*GEM, "eye"]
EMIT = {**{k: 1.5 for k in GLOW}}  # кадр снят с экспозицией −0,58: 1,5 — цвет как в карте
EYE = (30.5, 1521.0, 536.0)  # раскалённая середина глаза (отступ, столбец, строка)
LAMPS = []  # отсвет: (точка листа, ближний и дальний радиусы, цвет, сила); посох добавляет свои
# поправки: facet — разница граней к свету, line — ширина кромки (стады), wear — сила кромки, scratch — царапины, vary — пятна, fall — светлый верх
HAND = {"gold": {"base": 0.4, "facet": 0.5, "wear": 0.95, "line": 0.03, "scratch": 0.15, "fall": 0.3}, "goldH": {"base": 0.38, "facet": 0.55, "wear": 1.0, "line": 0.03, "fall": 0.35},
        "goldD": {"facet": 0.3, "wear": 0.6, "line": 0.025, "fall": 0.2}, "steel": {"base": 0.24, "facet": 0.72, "wear": 0.95, "line": 0.017, "scratch": 0.8, "fall": 0.42, "vary": 0.22, "cut": 0.12},
        "steelD": {"base": 0.38, "facet": 0.5, "wear": 0.9, "line": 0.017, "scratch": 0.7, "fall": 0.4, "vary": 0.2, "cut": 0.1}, "stud": {"facet": 0.5, "wear": 0.9, "fall": 0.4}}
HAND["steelB"] = HAND["steelD"]  # голенища сзади: самая тёмная сталь


def colors(a):
    for table in (METAL, CLOTH, GEM, PLAIN, FUR.PAL):
        for key, row in table.items():
            code = row if isinstance(row, str) else row[0][2] if key in GEM else row[2] if key in FUR.PAL else row[0]
            a.paint(key, code, rings=None if key in GLOW or key in ("dark", "socket") else dict(RING))
    a.finish = {"skip": tuple(a.colors)}  # тени и кромки рисует after()


def facets(me, isl):
    """Случай грани 0–1: половинки одной грани (один и тот же поворот в той же детали) — одного тона, иначе на латах видны диагонали."""
    n = np.empty(len(me.polygons) * 3)
    me.polygons.foreach_get("normal", n)
    own = isl[np.array([f.vertices[0] for f in me.polygons])]
    _, kind = np.unique(np.column_stack((np.floor(n.reshape(-1, 3) * 3.5 + 0.31), own)), axis=0, return_inverse=True)
    return np.random.default_rng(5).random(kind.max() + 1)[kind.ravel()]


def rims(me):
    """Метки рёбер для стали: rim — удаление угла треугольника от каждого из трёх его рёбер (по грани меняется ровно, как настоящее расстояние),
    rim_lit — свет на этих рёбрах. Считаются только выпуклые рёбра самой детали, чужая деталь рядом кромки не даёт — ореола нет."""
    sun = Vector((-0.3, -0.42, 0.86)).normalized()
    far, lit, pairs = np.full((len(me.loops), 3), 9.0), np.zeros((len(me.loops), 3)), {}
    for f in me.polygons:  # соседи по рёбрам — по месту: у деталей с двумя красками вершины не общие
        if len(f.vertices) == 3:
            p = [me.vertices[i].co for i in f.vertices]
            at = [tuple(round(x * 2000) for x in q) for q in p]
            for k in range(3):
                pairs.setdefault(frozenset((at[k], at[(k + 1) % 3])), []).append((f.loop_start, k, f.normal, p[k], p[(k + 1) % 3], p[(k + 2) % 3]))
    for row in pairs.values():
        if len(row) != 2:
            continue
        (_, _, n0, a, b, _), (_, _, n1, _, _, c1) = row
        turn = math.degrees(n0.angle(n1, 0.0))
        if turn < 18 or (c1 - a).dot(n0) > -1e-5:  # пологое или вогнутое — без кромки
            continue
        n = (n0 + n1).normalized()
        power = min((turn - 18) / 32, 1.0) * (0.2 + 0.8 * min(max((n.dot(sun) + 0.25) / 0.9, 0.0), 1.0))
        for start, k, _, a, b, c in row:
            far[start:start + 3, k] = 0.0
            far[start + (k + 2) % 3, k] = (c - a).cross(b - a).length / max((b - a).length, 1e-6)
            lit[start:start + 3, k] = power
    for name, row in (("rim", far), ("rim_lit", lit)):
        if name in me.attributes:
            me.attributes.remove(me.attributes[name])
        me.attributes.new(name, "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", row.ravel())


def marks(obj):
    """Метка hand в вершинах: (высота внутри детали 0–1, случай детали 0–1, место вдоль самой длинной оси 0–1); core — близость к середине
    детали (вершина и площадка камня — 1, край — 0); cut — случай грани."""
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    e = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    mat = np.zeros(n, int)
    for f in me.polygons:
        mat[list(f.vertices)] = f.material_index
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
            break
    hand, core = np.full((n, 3), 0.5), np.zeros(n)
    for i in np.unique(isl):
        m = isl == i
        p = co[m]
        lo, hi = p.min(0), p.max(0)
        if hi[2] - lo[2] > 1e-4:
            hand[m, 0] = (p[:, 2] - lo[2]) / (hi[2] - lo[2])
        c = p.mean(0)
        hand[m, 1] = (math.sin(c @ np.array((12.9898, 78.233, 37.719))) * 43758.5453) % 1.0
        k = int(np.argmax(hi - lo))
        hand[m, 2] = (p[:, k] - lo[k]) / max(hi[k] - lo[k], 1e-6)
        d = np.linalg.norm(p - c, axis=1)
        core[m] = (d.max() - d) / max(d.max() - d.min(), 1e-6)
    for name, kind, place, row in (("core", "FLOAT", "POINT", core), ("cut", "FLOAT", "FACE", facets(me, isl))):
        if name in me.attributes:
            me.attributes.remove(me.attributes[name])
        me.attributes.new(name, kind, place).data.foreach_set("value", row)
    if "hand" in me.attributes:
        me.attributes.remove(me.attributes["hand"])
    me.attributes.new("hand", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", hand.ravel())


class Brush:
    """Короткая запись узлов одного материала; всё — от места, нормали, окклюзии и метки hand: годится и в кадр, и в запекание."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.bsdf = next(n for n in self.nt.nodes if n.type == "BSDF_PRINCIPLED")
        self.at = self.node("TexCoord").outputs["Object"]
        self.n = self.node("NewGeometry").outputs["True Normal"]
        self.high, self.luck, self.long = self.split(self.attr("hand"))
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

    def flip(self, x):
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

    def value(self, name):
        return self.node("Attribute", attribute_name=name).outputs["Fac"]

    def split(self, v):
        n = self.node("SeparateXYZ")
        self.put(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def join(self, x, y, z=0.0):
        n = self.node("CombineXYZ")
        for i, q in enumerate((x, y, z)):
            self.put(n.inputs[i], q)
        return n.outputs["Vector"]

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
        lit = self.vec("DOT_PRODUCT", b.outputs["Normal"], tuple(Vector((-0.3, -0.42, 0.86)).normalized()))
        return self.flip(self.vec("DOT_PRODUCT", b.outputs["Normal"], self.n)), self.add(0.08, self.times(self.smooth(lit, -0.2, 0.7), 0.92))

    def scratches(self):
        """Царапины: тонкие почти прямые линии по плоскости грани, короткие и редкие, свет и тень рядом. Две стороны — на разных
        участках: крестиков из царапин нет. Линия — ряд x = const с лёгким изгибом, а не контур шума: контур загибался крючком, как цифра."""
        u, v, _ = S._face_coords(self.nt)
        at = self.join(self.add(u, self.times(self.luck, 5.0)), v)
        light = dark = 0.0
        place = self.noise((2.6, 2.6, 1), move=15, detail=0.0, src=at)
        for turn, move, here in ((0.62, 3.0, self.smooth(place, 0.52, 0.56)), (-0.95, 8.0, self.smooth(place, 0.44, 0.4))):
            r = self.node("VectorRotate", rotation_type="Z_AXIS")
            self.put(r.inputs["Vector"], at)
            self.put(r.inputs["Angle"], self.add(turn, self.mid(self.luck, 0.7)))
            bend = self.noise((1.1, 0.5, 1), move=move, detail=0.0, src=r.outputs["Vector"])
            n = self.math("SUBTRACT", self.math("FRACT", self.add(self.times(self.split(r.outputs["Vector"])[0], 3.1), self.times(bend, 0.8))), 0.5)
            some = self.times(here, self.smooth(self.noise((4.6, 2.6, 1), move=move + 5, detail=0.0, src=r.outputs["Vector"]), 0.43, 0.48))
            light = self.math("MAXIMUM", light, self.times(some, self.smooth(n, -0.004, 0.003), self.smooth(n, 0.032, 0.02)))
            dark = self.math("MAXIMUM", dark, self.times(some, self.smooth(n, -0.036, -0.02), self.smooth(n, 0.0, -0.006)))
        return light, dark

    def glow(self, col, power=1.0):
        """Отсвет глаз и камней на соседних гранях: по расстоянию и повороту грани к источнику."""
        for p, near, far, code, k in LAMPS:
            d = self.vec("SUBTRACT", tuple(V(*p)), self.at)
            to = self.add(0.25, self.times(self.math("MAXIMUM", self.vec("DOT_PRODUCT", self.vec("NORMALIZE", d), self.n), 0.0), 0.75))
            f = self.smooth(self.vec("LENGTH", d), far * KP, near * KP)
            hot = self.vec("ADD", self.vec("SCALE", self.mix(1.0, col, code, "MULTIPLY"), scale=3.0), tuple(c * 0.06 for c in S.lin(code)))
            col = self.mix(self.times(f, to, k * power), col, hot)
        return col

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

    def shadow(self, col, wide, near, tone="3A2430", deep="0C0608"):
        """Тень низа граней, углов и черта в стыке."""
        up = self.facing(0, -0.3, 1)
        col = self.mix(1.0, col, self.mix(self.add(0.42, self.times(self.smooth(up, -0.8, 0.15), 0.58)), tone, "FFFFFF"), "MULTIPLY")
        col = self.mix(self.flip(self.math("POWER", wide, 1.6)), col, self.mix(1.0, col, tone, "MULTIPLY"))
        return self.mix(self.times(self.smooth(near, 0.72, 0.38), 0.85), col, deep)


def hand_metal(mat, key):
    q, o = Brush(mat), HAND[key]
    code, dark, light, edge = METAL[key]
    gold = not key.startswith("steel")
    wide, near = q.ao(0.24), q.ao(0.05 if gold else 0.085)
    lit = q.math("MAXIMUM", q.facing(-0.42, -0.62, 0.66), q.add(q.facing(0.42, 0.62, 0.66), -0.12))  # рисованный свет: спереди слева и такой же сзади — спина не проваливается
    tone = q.add(o.get("base", 0.46), q.times(lit, o["facet"]), q.mid(q.high, o["fall"]), q.mid(q.noise(2.0, detail=2.0, warp=0.5), o.get("vary", 0.6)), q.mid(q.luck, 0.12),
                 q.mid(q.noise((9, 9, 2.0), move=4, detail=1.0), 0.16 if gold else 0.05), q.mid(q.value("cut"), o.get("cut", 0.0)))
    if not gold:  # нижние грани стали тёмные, но не чёрные
        tone = q.math("MAXIMUM", tone, 0.2)
    col = q.ramp(tone, (0.04, dark), (0.34, mul(code, 0.76)), (0.52, code), (0.7, mix2(code, light, 0.5)), (0.95, light))
    dent = 0.0
    if o.get("scratch"):
        light_, dark_ = q.scratches()
        col = q.mix(q.times(dark_, 0.9 * o["scratch"]), col, mul(dark, 0.8))
        col = q.mix(q.times(light_, 0.75 * o["scratch"]), col, light)
        dent = q.times(dark_, 0.6)
    col = q.shadow(col, wide, near, "5A2E1C" if gold else "3C3448", "1A0A04" if gold else "0C0A10")
    if gold:
        (raw, sun), (broad, _) = q.edge(o.get("line", 0.03)), q.edge(0.07, 4)
        lit = q.times(q.smooth(near, 0.74, 0.95), sun, q.add(0.5, q.times(q.smooth(q.noise(5.0, move=21, detail=2.0), 0.4, 0.55), 0.5)))
        col = q.mix(q.times(q.smooth(broad, 0.008, 0.12), lit, 0.5 * o["wear"]), col, light)
        col = q.mix(q.times(q.smooth(raw, 0.02, 0.055), lit, o["wear"]), col, edge)
    else:  # тонкая чёткая светлая грань по своим рёбрам; местами стёрта
        worn = q.smooth(q.noise(5.0, move=21, detail=2.0), 0.36, 0.52)
        wide_ = q.add(0.6, q.times(worn, 0.4))
        line = 0.0
        for d, lit in zip(q.split(q.attr("rim")), q.split(q.attr("rim_lit"))):
            line = q.math("MAXIMUM", line, q.times(q.smooth(q.math("DIVIDE", d, wide_), o["line"], o["line"] * 0.55), lit))
        col = q.mix(q.times(line, q.add(0.55, q.times(worn, 0.45)), q.smooth(near, 0.35, 0.7), o["wear"]), col, edge)
    q.done(q.glow(col), q.times(dent, -0.5) if dent else None, rough=0.8, spec=0.015)


def hand_cloth(mat, key):
    q = Brush(mat)
    robe = key in ("cape", "capeD")
    if robe:  # полотнища плаща — одна ткань: узор и светлота без скачка на стыке частей
        q.own, q.luck, q.high = q.at, 0.5, q.smooth(q.split(q.at)[2], V(0, 0, 1120).z, V(0, 0, 640).z)
    code, dark, light, edge = CLOTH[key]
    wide, near = q.ao(0.3), q.ao(0.06)
    fold = 1.0
    if robe:  # на стыке верха и низа плаща — ни черты, ни кромки: ткань одна
        fold = q.smooth(q.math("ABSOLUTE", q.math("SUBTRACT", q.split(q.at)[2], V(0, 0, 878).z)), 0.05, 0.16)
        near = q.math("MAXIMUM", near, q.flip(fold))
    run = q.noise((8, 8, 1.4), move=3.7, detail=2.0, warp=0.3)
    inner = key == "capeD"  # изнанка видна спереди: свет на неё — с лица
    tone = q.add(0.5 if not robe or inner else 0.38, q.times(q.facing(-0.5, -0.8, 0.3) if inner else q.facing(-0.62, 0.42, 0.66) if robe else q.facing(-0.35, -0.5, 0.8), 0.5 if robe else 0.32), q.mid(q.high, 0.3), q.mid(q.noise(2.4, detail=2.0, warp=0.6), 0.6 if not robe else 0.2), q.mid(run, 0.25 if not robe else 0.5), q.mid(q.luck, 0.1))
    height = q.times(run, 0.3)
    if key == "wrap":  # оплётка: косая сетка полос, нахлёст тёмной линией
        x, y, z = q.split(q.at)
        turn = q.times(q.math("ARCTAN2", q.math("SUBTRACT", x, STAFF["x"]), q.math("SUBTRACT", y, STAFF["y"])), 0.75)
        lines = 1.0
        for k in (1, -1):
            saw = q.math("PINGPONG", q.add(q.times(z, 3.3), q.times(turn, k * 1.27)), 0.5)
            lines = q.math("MINIMUM", lines, saw)
        tone = q.add(tone, q.times(q.smooth(lines, 0.0, 0.3), 0.3), -0.2)
        height = q.smooth(lines, 0.0, 0.16)
    if key == "belt":  # строчка вдоль верхнего и нижнего краёв
        z = q.split(q.at)[2]
        for r in (813, 860):
            tone = q.add(tone, q.times(q.smooth(q.math("ABSOLUTE", q.math("SUBTRACT", z, V(0, 0, r).z)), 0.024, 0.01), -0.35))
    if key in ("cord", "tassel"):
        x, y, z = q.split(q.at)
        wave = q.math("PINGPONG", q.add(q.times(z, 9.0), q.times(q.add(x, y), 9.0)), 0.5) if key == "cord" else q.math("PINGPONG", q.times(q.math("ARCTAN2", q.mid(q.long, 1.0), q.add(x, y)), 1.0), 0.5)
        tone = q.add(tone, q.times(q.add(wave, -0.25), 1.1 if key == "cord" else 0.2))
    if key == "ribbon":  # двойная полоска посередине, букв нет
        line = q.math("ABSOLUTE", q.math("SUBTRACT", q.math("ABSOLUTE", q.math("SUBTRACT", q.high, 0.42)), 0.05))
        tone = q.add(tone, q.times(q.smooth(line, 0.022, 0.012), -0.45))
    if robe:  # драпировка под воротником: пологие дуги складок
        x, _, z = q.split(q.at)
        bow = q.math("FRACT", q.add(q.times(z, 1.75), q.times(x, x, -0.5), q.times(x, 0.16), q.mid(q.noise(1.1, detail=0.0), 0.5), 20.0))  # скат светлый, под ним резкая тень
        tone = q.add(tone, q.times(q.mid(q.times(q.smooth(bow, 0.0, 0.8), q.smooth(bow, 1.0, 0.94)), 0.75), q.smooth(z, V(0, 0, 840).z, V(0, 0, 700).z)))
    col = q.ramp(tone, (0.06, dark), (0.34, mul(code, 0.76)), (0.5, code), (0.66, mix2(code, light, 0.4)), (0.94, light))
    if robe:  # к рваному низу — лиловый, языками вверх
        rag = q.add(z, q.mid(q.noise((6.5, 6.5, 0.7), move=8, detail=2.0, warp=0.25), 1.9))
        row = ("2A0C30", "66347C", "864C98", "AE78BE") if key == "cape" else ("1C0824", "442054", "5C3070", "7C4C90")
        lilac = q.ramp(tone, (0.06, row[0]), (0.4, mul(row[1], 0.85)), (0.54, row[1]), (0.72, row[2]), (0.96, row[3]))
        col = q.mix(q.times(q.smooth(rag, V(0, 0, 930).z, V(0, 0, 1000).z), 0.94), col, lilac)
    if key == "lid":  # тонкий горящий ободок вокруг глаза; на шерсть свет не ложится
        col = q.mix(q.times(q.smooth(eye_far(q), 1.2, 1.02), 0.9), col, "35C45C")
    if key == "ear":  # к раструбу темнее, жилки
        vein = q.math("ABSOLUTE", q.math("SUBTRACT", q.noise((3, 3, 1.6), move=9, detail=1.0, warp=0.8), 0.5))
        col = q.mix(q.times(q.smooth(vein, 0.02, 0.0), 0.16), col, dark)
        col = q.mix(q.times(q.smooth(wide, 0.86, 0.45), 0.8), col, dark)
    col = q.shadow(col, wide, near, "5A2A2A" if key in ("ear", "nose") else "4A2430")
    raw, sun = q.edge(0.03)
    col = q.mix(q.times(q.smooth(raw, 0.015, 0.1), q.smooth(near, 0.7, 0.92), sun, fold, 0.75 if key != "wrap" else 0.3), col, edge)
    shine = {"nose": (0.35, 0.3), "tooth": (0.35, 0.3), "ear": (0.8, 0.08)}.get(key, (0.95, 0.03))
    q.done(q.glow(col), height if key in ("wrap", "cord", "tassel") else None, bump=0.5, rough=shine[0], spec=shine[1])


STAFF = {"x": 0.0, "y": 0.0}  # середина обмотанной части посоха (студы): ставит ratking2_staff.py


def eye_far(q):
    """Удаление от раскалённой середины глаза: 1 — край глаза."""
    x, y, z = q.split(q.at)
    p = V(*EYE)
    return q.vec("LENGTH", q.join(q.math("DIVIDE", q.math("SUBTRACT", q.math("ABSOLUTE", x), p.x), 19 * KP), q.math("DIVIDE", q.math("SUBTRACT", z, p.z), 10.5 * KP),
                                  q.math("DIVIDE", q.math("SUBTRACT", y, p.y), 19 * KP)))


def hand_gem(mat, key):
    """Камень светится изнутри: середина почти белая, к краям сочная зелень, каждая грань своего тона, рёбра видны и на свету."""
    q = Brush(mat)
    (a, b, c, d), _ = GEM[key]
    lit = q.facing(-0.5, -0.35, 0.8)
    deep = q.noise(4.5, move=5, detail=1.0, warp=0.4)
    core = q.value("core")
    if key == "orb":  # шар: раскалённый пояс посередине, тёмные верх и низ
        core = q.flip(q.math("ABSOLUTE", q.times(q.math("SUBTRACT", q.high, 0.46), 1.9)))
    tone = q.add(0.36, q.times(lit, 0.34 if key != "glass" else 0.15), q.mid(q.high, 0.2 if key != "orb" else 0.0), q.mid(deep, 0.35), q.mid(q.value("cut"), 0.2))
    if key != "glass":
        tone = q.add(tone, q.mid(q.smooth(core, 0.1, 1.0), 0.62), 0.06)
    col = q.ramp(tone, (0.08, a), (0.36, b), (0.6, c), (0.84, d), (1.05, "F6FFF8"))
    raw, sun = q.edge(0.022)
    col = q.mix(q.times(q.smooth(raw, 0.004, 0.05), q.add(0.25, q.times(sun, 0.75)), {"glass": 0.3, "orb": 0.12}.get(key, 0.45)), col, d)
    col = q.mix(q.times(q.smooth(q.ao(0.07), 0.8, 0.35), 0.75), col, a)
    q.burn(col)


def hand_eye(mat):
    """Глаз: бело-зелёная раскалённая середина ближе к носу, сочная зелень, тёмный край. Обе середины смотрят в одну точку."""
    q = Brush(mat)
    t = q.add(eye_far(q), q.mid(q.noise(9, detail=1.0, src=q.at), 0.12))
    q.burn(q.ramp(t, (0.0, "FAFFF8"), (0.3, "EAFFEA"), (0.44, "7CFFA4"), (0.6, "18E058"), (0.8, "078A30"), (0.96, "03401A")))


def hand_mail(mat):
    """Кольчуга: ряды светлых колец внахлёст по тёмному."""
    q = Brush(mat)
    u, v, _ = S._face_coords(q.nt)
    best = 0.0
    for du, dv in ((0.0, 0.0), (0.5, 0.5)):
        x = q.math("SUBTRACT", q.math("FRACT", q.add(q.times(u, 12.0), du + 50)), 0.5)
        y = q.math("SUBTRACT", q.math("FRACT", q.add(q.times(v, 12.0), dv + 50)), 0.5)
        r = q.math("SQRT", q.add(q.times(x, x), q.times(y, y)))
        ring = q.times(q.smooth(r, 0.2, 0.28), q.smooth(r, 0.46, 0.38))
        best = q.math("MAXIMUM", best, q.times(ring, q.add(0.55, q.times(y, 1.0))))
    col = q.mix(best, "131116", q.mix(q.noise(3.0), "4E4C54", "97939A"))
    wide, near = q.ao(0.3), q.ao(0.06)
    q.done(q.shadow(col, wide, near), best, bump=0.6, rough=0.6, spec=0.15)


def hand_fur(mat, key, img):
    q = Brush(mat)
    tex = q.node("TexImage")
    tex.image, tex.extension = img, "EXTEND"
    q.put(tex.inputs["Vector"], q.attr("fur_uv"))
    col = tex.outputs["Color"]
    wide, near = q.ao(0.34), q.ao(0.05)
    white = key == "white"
    col = q.shadow(col, wide, near, "9A8272" if white else "4A2C22", "4E3A2C" if white else "0C0604")
    raw, sun = q.edge(0.028)
    col = q.mix(q.times(q.smooth(raw, 0.02, 0.12), q.smooth(near, 0.7, 0.92), sun, 0.6 if key != "furB" else 0.22), col, "FFFAF0" if white else "D8B494")
    q.done(q.glow(col), None, rough=0.95, spec=0.02)


def mul(code, k):
    return "%02X%02X%02X" % tuple(min(255, round(int(code[i:i + 2], 16) * k)) for i in (0, 2, 4))


def mix2(a, b, k):
    return "%02X%02X%02X" % tuple(round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (0, 2, 4))


def after(obj, a):
    """Роспись по готовому мешу."""
    marks(obj)
    rims(obj.data)

    img = FUR.paint(obj, a)
    used = {p.material_index for p in obj.data.polygons}
    for i, (mat, key) in enumerate(zip(a.materials, a.colors)):
        if i not in used:
            continue
        if key in METAL:
            hand_metal(mat, key)
        elif key in CLOTH:
            hand_cloth(mat, key)
        elif key in GEM:
            hand_gem(mat, key)
        elif key in FUR.PAL:
            hand_fur(mat, key, img)
        elif key == "eye":
            hand_eye(mat)
        elif key == "mail":
            hand_mail(mat)
        else:
            q = Brush(mat)
            q.bsdf.inputs["Roughness"].default_value, q.bsdf.inputs["Specular IOR Level"].default_value = 1.0, 0.0
