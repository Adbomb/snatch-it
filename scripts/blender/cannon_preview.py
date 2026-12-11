"""Превью цирковой пушки D101 (шаг 7, до кода в src): блочная пушка по картинке владельца ref_pushka.jpg
(D101_PLAN §9) — каменная плита с золотыми углами, ступенчатый деревянный лафет с золотыми накладками, 4 колеса со
спицами и железными ободами, цепи; восьмигранный тёмно-синий ствол с золотыми кольцами и камнями (бирюза, малина),
манометр, фитиль с искрой, заводной ключ сзади, шестерня на оси. Цирковой аттракцион, не оружие: без ядер и прицелов.

Оси — как в игре (x поперёк, y вверх, дуло смотрит в −z), в Blender (x, y, z) → (−x, z, y). Корпус — детали Part
(ящики плиты и лафета), мелкое — меши, сгруппированные по материалу и по подвижной части (ствол качается на оси
цапф): LafetPlastic, LafetGold, StvolPlastic, StvolGold, Iskra. Золото — гладкий Metal (как в музее Б), остальное —
Plastic с LegoSquares (D36). Масштаб от аватара R15 (5.18): просвет дула ≥ 4.5, высота ≈ два роста.

Рендеры (EEVEE): 4 вида для листа (как на картинке, сбоку, спереди в дуло, сзади — с площади), кадр рядом с
манекеном R15 (стоит и вылетает из дула), вид «как с площади» — 5 пушек у края обрыва (x 0, ±20, ±40 — дула на полосе броска ±40).
Печатает число частей и треугольников и проверку совпадающих граней (правило CLAUDE.md, как World/FaceCheck).

Вид export пишет набор для игры: assets/models/cannon/Cannon_Kit.fbx и cannon_kit.json (scripts/cannon_to_luau.py
делает из них World/CannonKit.luau).

Запуск: blender --background --factory-startup --python scripts/blender/cannon_preview.py -- <репо> <папка> [виды]
Зависит только от Blender (bpy) и текстур assets/textures/lego_squares_*.png.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

# --- размеры (стады) ---
A15 = 5.18  # рост аватара R15
ELEV = math.radians(27)  # наклон ствола в покое — «стреляет в небо» (заряд поднимает его — шаг 9)
T = Vector((0.0, 6.0, 0.4))  # ось цапф (центр качания ствола)
# ствол по оси w от цапф: ступени (w0, w1, апофема) — уже у казны, шире к дулу; канал — с BORE_W
SEGS = [(-5.2, -1.0, 1.9), (-1.0, 3.2, 2.25), (3.2, 7.0, 2.6)]
W_BREECH, BORE_W, W_LIP, W_MUZZLE, MUZZLE = -5.2, 5.0, 8.8, 9.5, 3.1  # казна, дно канала, губа, срез, кольцо дула
# кольца (w0, w1, наружная, внутренняя апофема): у казны, на стыках ступеней, посреди передней
RINGS = [(-5.45, -4.75, 2.2, 1.85), (-1.35, -0.65, 2.55, 1.85), (2.85, 3.55, 2.9, 2.2), (5.4, 5.9, 2.9, 2.55)]
GAUGE_W, FUSE_W, KEY_LEN = -3.0, -4.2, 1.5  # манометр и фитиль на задней ступени, стержень ключа
# щёки лафета: (z0, z1, верх) от зада к переду
STEPS = [(4.4, 6.0, 3.9), (3.0, 4.4, 4.6), (1.8, 3.0, 5.4), (-1.0, 1.8, 6.6), (-3.6, -1.0, 5.6), (-6.5, -3.6, 4.6)]
BASE_LO, BASE_HI = (6.5, 0.5, 8.5), (6.0, 0.9, 8.0)  # полуширина x, верх y, полудлина z — нижняя и верхняя ступень
WHEEL_R, WHEEL_X, WHEEL_Z, WHEEL_T = 1.9, 4.9, 4.4, 0.9
WHEEL_Y = 0.9 + WHEEL_R
BORE = 2.35  # апофема канала дула: просвет 4.7

C = {
    "gold": "ECB23A", "navy": "2A3966", "navy2": "223058", "wood": "9C6436", "wood2": "84522B", "woodD": "5E3A1E",
    "iron": "70737B", "ironD": "4E5159", "stone": "A9A9AD", "stone2": "93939A", "teal": "25B3A4", "mag": "E2348E",
    "turq": "3FE3D2", "white": "F4EFE2", "red": "D8382C", "green": "45C05C", "rope": "DCC08E", "dark": "151826",
    "spark": "FFB23A", "spoke": "D29A5E", "gap": "2A1A10", "dummy": "C9CDD6", "dummy2": "A9AEB9", "grass": "5FA334", "dirt": "8A5A34", "sand": "C9A66B",
}


def rgb(code):
    return tuple(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))


class Mesh:
    """Набор граней в осях игры: вершины, грани, цвет грани (оттенок по нормали — как запекание в цвета вершин)."""

    def __init__(self, name, mat, shade=True):
        self.name, self.mat, self.shade = name, mat, shade
        self.v, self.f, self.c = [], [], []
        self.aabb = []  # (рамка, x0, y0, z0, x1, y1, z1) — для проверки совпадающих граней в своей рамке
        self.pieces = 0
        self.boxes = []  # бруски в осях пушки (lo, hi, цвет) — для выгрузки деталей Part корпуса

    def face(self, pts, code, centre):
        pts = [Vector(p) for p in pts]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        mid = sum(pts, Vector()) / len(pts)
        if n.length < 1e-9:
            return
        if n.dot(mid - centre) < 0:  # нормаль наружу от центра детали
            pts.reverse()
            n = -n
        n.normalize()
        k = (0.88 + 0.12 * n.y if n.y >= 0 else 0.88 + 0.2 * n.y) if self.shade else 1.0
        base = len(self.v)
        self.v.extend(pts)
        self.f.append(tuple(range(base, base + len(pts))))
        self.c.append(tuple(min(1.0, t * k) for t in rgb(code)))

    def box(self, lo, hi, code, M=None, frame="мир"):
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        self.pieces += 1
        if frame != "мир":  # своя рамка у каждой повёрнутой детали: сравниваются только бруски в осях пушки
            frame = "%s#%d" % (frame, self.pieces)
        self.aabb.append((frame, x0, y0, z0, x1, y1, z1))
        if M is None:
            self.boxes.append(((x0, y0, z0), (x1, y1, z1), code))
        M = M or Matrix.Identity(4)
        P = {(i, j, k): M @ Vector((x1 if i else x0, y1 if j else y0, z1 if k else z0)) for i in (0, 1)
             for j in (0, 1) for k in (0, 1)}
        ctr = M @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
        for quad in (((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
                     ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
                     ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)), ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))):
            self.face([P[q] for q in quad], code, ctr)

    def prism(self, n, a0, a1, w0, w1, code, M, in0=0.0, in1=0.0, off=None, cap_code=None):
        """n-угольная труба (in > 0) или призма вдоль локальной оси w рамки M; a — апофема (до плоской грани),
        одна плоская грань — сверху (по +v)."""
        self.pieces += 1
        off = math.pi / 2 - math.pi / n if off is None else off
        k = 1 / math.cos(math.pi / n)

        def ring(a, w):
            return [M @ Vector((a * k * math.cos(off + 2 * math.pi * i / n), a * k * math.sin(off + 2 * math.pi * i / n), w))
                    for i in range(n)]

        o0, o1 = ring(a0, w0), ring(a1, w1)
        for i in range(n):
            j = (i + 1) % n
            mid_axis = M @ Vector((0, 0, (w0 + w1) / 2))
            self.face([o0[i], o0[j], o1[j], o1[i]], code, mid_axis)
        if in0 > 0:
            i0, i1 = ring(in0, w0), ring(in1, w1)
            for i in range(n):
                j = (i + 1) % n
                # внутренняя стенка: нормаль к оси — «центр» снаружи стенки
                p = [i0[i], i0[j], i1[j], i1[i]]
                mid = sum(p, Vector()) / 4
                axis_pt = M @ Vector((0, 0, (w0 + w1) / 2))
                self.face(p, code, mid + (mid - axis_pt))
            for (o, ii, w) in ((o0, i0, w0), (o1, i1, w1)):
                for i in range(n):
                    j = (i + 1) % n
                    # торец: нормаль вдоль оси наружу — от середины оси
                    self.face([o[i], o[j], ii[j], ii[i]], cap_code or code, M @ Vector((0, 0, (w0 + w1) / 2)))
        else:
            centre = M @ Vector((0, 0, (w0 + w1) / 2))
            self.face(o0, cap_code or code, centre)
            self.face(o1, cap_code or code, centre)

    def obj(self, coll):
        me = bpy.data.meshes.new(self.name)
        verts = [Vector((-p.x, p.z, p.y)) for p in self.v]
        me.from_pydata(verts, [], [tuple(reversed(f)) for f in self.f])  # зеркало осей меняет обход граней
        me.update()
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        for poly, c in zip(me.polygons, self.c):
            for li in poly.loop_indices:
                col.data[li].color_srgb = (c[0], c[1], c[2], 1.0)
        me.color_attributes.active_color = col
        ob = bpy.data.objects.new(self.name, me)
        ob.data.materials.append(MATS[self.mat])
        coll.objects.link(ob)
        return ob

    def tris(self):
        return sum(len(f) - 2 for f in self.f)


def rot(axis_u, axis_v, axis_w, origin):
    """Рамка: столбцы — оси u, v, w в осях игры, начало — origin."""
    m = Matrix.Identity(4)
    for i in range(3):
        m[i][0], m[i][1], m[i][2] = axis_u[i], axis_v[i], axis_w[i]
        m[i][3] = origin[i]
    return m


def spin(M, ang):
    return M @ Matrix.Rotation(ang, 4, "Z")


# --- материалы ---
MATS = {}


def make_materials(repo):
    tex = os.path.join(repo, "assets", "textures")

    def lego(name, rough=0.55):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        coord = nt.nodes.new("ShaderNodeTexCoord")
        mapn = nt.nodes.new("ShaderNodeMapping")
        mapn.inputs["Scale"].default_value = (1 / 8, 1 / 8, 1 / 8)  # плитка 8 × 8 стадов (Config/Textures)
        nt.links.new(coord.outputs["Object"], mapn.inputs["Vector"])
        img = nt.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(os.path.join(tex, "lego_squares_color.png"))
        img.projection = "BOX"
        img.projection_blend = 0.15
        nt.links.new(mapn.outputs["Vector"], img.inputs["Vector"])
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        nt.links.new(vc.outputs["Color"], mul.inputs[6])
        nt.links.new(img.outputs["Color"], mul.inputs[7])
        nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
        nimg = nt.nodes.new("ShaderNodeTexImage")
        nimg.image = bpy.data.images.load(os.path.join(tex, "lego_squares_normal.png"))
        nimg.image.colorspace_settings.name = "Non-Color"
        nimg.projection = "BOX"
        nimg.projection_blend = 0.15
        nt.links.new(mapn.outputs["Vector"], nimg.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.8
        nt.links.new(nimg.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        bsdf.inputs["Roughness"].default_value = rough
        return m

    def gold():
        m = bpy.data.materials.new("Gold")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.35
        return m

    def neon():
        m = bpy.data.materials.new("Neon")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 6.0
        return m

    MATS["Plastic"] = lego("Plastic")
    MATS["Gold"] = gold()
    MATS["Neon"] = neon()


# --- пушка ---
def wheel(pl, gd, cx, cz):
    """Колесо из блоков: железный обод (12 граней) с болтами, деревянный обод, 8 спиц, ступица, золотой колпак."""
    M = rot((0, 0, 1), (0, 1, 0), (1, 0, 0), Vector((cx, WHEEL_Y, cz)))
    side = 1 if cx > 0 else -1
    t = WHEEL_T / 2
    pl.prism(12, WHEEL_R, WHEEL_R, -t, t, C["iron"], M, in0=WHEEL_R - 0.42, in1=WHEEL_R - 0.42)
    pl.prism(12, WHEEL_R - 0.42, WHEEL_R - 0.42, -t + 0.08, t - 0.08, C["wood2"], M, in0=WHEEL_R - 0.8,
             in1=WHEEL_R - 0.8)
    for i in range(6):  # болты на наружной стороне железного обода
        a = math.pi / 6 + i * math.pi / 3
        r = WHEEL_R - 0.21
        Mi = spin(M, a)
        pl.box((r - 0.14, -0.14, side * t), (r + 0.14, 0.14, side * (t + 0.12)), C["ironD"], Mi, frame="болт")
    for i in range(8):
        Mi = spin(M, i * math.pi / 4)
        pl.box((0.35, -0.19, -0.18), (WHEEL_R - 0.75, 0.19, 0.18), C["spoke"], Mi, frame="спица%d" % i)
    # тёмный диск за спицами (с внутренней стороны): между спицами — тёмные просветы, как на картинке
    d0, d1 = sorted((-side * 0.3, -side * 0.24))
    pl.prism(12, WHEEL_R - 0.78, WHEEL_R - 0.78, d0, d1, C["gap"], M)
    gd.prism(8, 0.58, 0.58, -0.5, 0.5, C["gold"], M)  # ступица — золото
    w0, w1 = sorted((side * 0.5, side * 0.72))
    pl.prism(6, 0.3, 0.3, w0, w1, C["ironD"], M)  # болт ступицы


def chain(pl, a, b, n):
    """Цепь из n звеньев (бруски, каждое следующее повёрнуто на 90° вокруг оси цепи)."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    up = Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))
    u = d.cross(up).normalized()
    v = d.cross(u).normalized()
    step = (b - a).length / n
    for i in range(n):
        M = rot(u, v, d, a + d * (step * (i + 0.5)))
        if i % 2:
            M = spin(M, math.pi / 2)
        L = step * 0.62
        pl.box((-0.24, -0.07, -L), (0.24, 0.07, L), C["iron"], M, frame="цепь%d" % i)


def gem(m, code, M, w, a, size):
    """Камень-ромб на плоской грани: квадрат, повёрнутый на 45° вокруг нормали грани (рамка M — грань +v)."""
    G = M @ Matrix.Translation((0, a, w)) @ Matrix.Rotation(math.pi / 4, 4, "Y")
    m.box((-size, 0, -size), (size, size * 0.6, size), code, G, frame="камень")


def build_cannon():
    """Возвращает (части Part, меши) пушки в осях игры."""
    parts = Mesh("Korpus", "Plastic", shade=False)  # каждая коробка — отдельная деталь Part в игре
    lp, lg = Mesh("LafetPlastic", "Plastic"), Mesh("LafetGold", "Gold")
    sp, sg = Mesh("StvolPlastic", "Plastic"), Mesh("StvolGold", "Gold")
    spark = Mesh("Iskra", "Neon", shade=False)

    # плита: две ступени камня
    parts.box((-BASE_LO[0], 0, -BASE_LO[2]), (BASE_LO[0], BASE_LO[1], BASE_LO[2]), C["stone2"])
    parts.box((-BASE_HI[0], BASE_LO[1], -BASE_HI[2]), (BASE_HI[0], BASE_HI[1], BASE_HI[2]), C["stone"])
    # золотые уголки плиты (L из двух брусков встык) и опоры цепей
    for sx in (-1, 1):
        for sz in (-1, 1):
            x1, z1 = sx * (BASE_HI[0] + 0.12), sz * (BASE_HI[2] + 0.12)
            lg.box((x1, BASE_LO[1] - 0.1, z1), (x1 - sx * 1.7, BASE_HI[1] + 0.35, z1 - sz * 0.8), C["gold"])
            lg.box((x1, BASE_LO[1] - 0.1, z1 - sz * 0.8), (x1 - sx * 0.8, BASE_HI[1] + 0.35, z1 - sz * 1.7), C["gold"])
            lg.box((sx * 2.9, BASE_HI[1], sz * 7.1), (sx * 3.9, BASE_HI[1] + 0.45, sz * 7.9), C["gold"])
    # ложе — только под передом ствола; сзади низкая поперечина (казна ствола опускается между щёк)
    bed_y0, bed_y1 = 2.4, 3.4
    parts.box((-4.0, bed_y0, -6.4), (4.0, bed_y1, -0.6), C["wood"])
    # щёки — ступени от зада к оси и вниз к переду: (z0, z1, верх); выступают за ложе на 0.1
    for sx in (-1, 1):
        prev = None
        for (z0, z1, top) in STEPS:
            parts.box((sx * 2.9, 2.3, z0), (sx * 4.1, top, z1), C["wood2"])
            lg.box((sx * 2.8, top, z0 - 0.1), (sx * 4.2, top + 0.22, z1 + 0.1), C["gold"])  # накладка ступени
            if prev is not None:  # золотой подступёнок снаружи: контур лестницы, как на картинке
                lo_t, hi_t = min(prev, top), max(prev, top)
                lg.box((sx * 4.1, lo_t + 0.05, z1 - 0.12), (sx * 4.25, hi_t + 0.2, z1 + 0.12), C["gold"])
            prev = top
        # оси колёс: железный брус от щеки к ступице
        for sz in (-1, 1):
            lp.box((sx * 4.1, WHEEL_Y - 0.25, sz * WHEEL_Z - 0.25), (sx * 4.5, WHEEL_Y + 0.25, sz * WHEEL_Z + 0.25),
                   C["ironD"])
            wheel(lp, lg, sx * WHEEL_X, sz * WHEEL_Z)
        # цепи: от торцов лафета вниз к золотым опорам у края плиты
        chain(lp, (sx * 3.4, 2.55, -6.55), (sx * 3.4, BASE_HI[1] + 0.45, -7.5), 4)
        chain(lp, (sx * 3.4, 2.45, 6.05), (sx * 3.4, BASE_HI[1] + 0.45, 7.5), 4)
        # бирюзовая плашка с малиновым камнем на заднем торце щеки (видна с площади)
        lg.box((sx * 3.0, 2.85, 6.0), (sx * 4.0, 3.95, 6.12), C["gold"])
        lp.box((sx * 3.12, 2.97, 6.12), (sx * 3.88, 3.83, 6.22), C["teal"])
        G = rot((1, 0, 0), (0, 0, 1), (0, 1, 0), Vector((sx * 3.5, 3.4, 6.22)))
        lp.box((-0.26, 0, -0.26), (0.26, 0.18, 0.26), C["mag"], G @ Matrix.Rotation(math.pi / 4, 4, "Y"), frame="камень")
    # перед ложа под стволом: доска с бирюзовой плашкой и малиновым камнем
    parts.box((-2.9, bed_y1, -6.5), (2.9, 4.2, -3.6), C["wood"])
    lg.box((-1.0, bed_y1 + 0.05, -6.5), (1.0, 4.15, -6.62), C["gold"])
    lp.box((-0.75, bed_y1 + 0.2, -6.62), (0.75, 4.0, -6.72), C["teal"])
    G = rot((1, 0, 0), (0, 0, -1), (0, 1, 0), Vector((0, (bed_y1 + 4.15) / 2, -6.72)))
    lp.box((-0.3, 0, -0.3), (0.3, 0.2, 0.3), C["mag"], G @ Matrix.Rotation(math.pi / 4, 4, "Y"), frame="камень")

    # ствол: рамка u = x, v — вверх под наклоном, w — к дулу; три ступени от узкой казны к широкому дулу
    B = barrel_frame()
    for (w0, w1, a) in SEGS[:-1]:
        sp.prism(8, a, a, w0, w1, C["navy"], B)
    w0, w1, a = SEGS[-1]
    sp.prism(8, a, a, w0, BORE_W, C["navy"], B)
    sp.prism(8, a, a, BORE_W, w1, C["navy"], B, in0=BORE, in1=BORE)
    sp.prism(8, BORE, BORE, BORE_W, BORE_W + 0.05, C["dark"], B)  # дно канала — тёмное
    # золотые кольца: у казны, на стыках ступеней (закрывают уступ), посреди передней ступени
    for (r0, r1, outer, inner) in RINGS:
        sg.prism(8, outer, outer, r0, r1, C["gold"], B, in0=inner, in1=inner)
    sg.prism(8, MUZZLE, MUZZLE, SEGS[-1][1], W_LIP, C["gold"], B, in0=BORE, in1=BORE)  # дуло — большое кольцо
    sg.prism(8, MUZZLE - 0.25, MUZZLE - 0.25, W_LIP, W_MUZZLE, C["gold"], B, in0=BORE, in1=BORE)  # губа дула
    w_mid = (SEGS[-1][1] + W_LIP) / 2
    for i in range(4):  # малиновые камни на дуле
        gem(sp, C["mag"], spin(B, i * math.pi / 2), w_mid, MUZZLE, 0.34)
    a2 = SEGS[1][2]
    for i in (1, 3):  # бирюза в золотых рамках по бокам средней ступени
        F = spin(B, i * math.pi / 2)
        sg.box((-0.62, a2 - 0.05, 0.55), (0.62, a2 + 0.12, 1.79), C["gold"], F, frame="рамка")
        gem(sp, C["turq"], F, 1.17, a2 + 0.12, 0.36)
    a3 = SEGS[-1][2]
    for i in (0.5, 1.5, 2.5, 3.5):  # малина на косых гранях передней ступени
        gem(sp, C["mag"], spin(B, i * math.pi / 2), 4.4, a3, 0.26)
    # манометр прямо на стволе сверху, на короткой шейке; лицом назад (на площадь), циферблат вертикально
    a1 = SEGS[0][2]
    top = B @ Vector((0, a1 - 0.1, GAUGE_W))
    sp.box((top.x - 0.3, top.y, top.z - 0.3), (top.x + 0.3, top.y + 0.55, top.z + 0.3), C["ironD"], frame="шейка")
    Gm = rot((1, 0, 0), (0, 1, 0), (0, 0, 1), top + Vector((0, 0.55 + 1.1, 0)))
    sg.prism(8, 1.2, 1.2, -0.25, 0.25, C["gold"], Gm)
    sp.prism(8, 0.95, 0.95, 0.25, 0.33, C["white"], Gm)
    sp.box((-0.76, 0.05, 0.33), (-0.12, 0.5, 0.39), C["red"], Gm, frame="шкала")
    sp.box((0.12, 0.05, 0.33), (0.76, 0.5, 0.39), C["green"], Gm, frame="шкала")
    sp.box((-0.07, -0.12, 0.39), (0.07, 0.76, 0.45), C["dark"], Gm @ Matrix.Rotation(math.radians(-35), 4, "Z"),
           frame="стрелка")
    # фитиль: красная коробочка у казны слева, верёвка лесенкой вверх, искра
    G1 = B @ Matrix.Translation((-0.45, a1 - 0.1, FUSE_W))
    sp.box((-0.4, 0, -0.4), (0.4, 0.7, 0.4), C["red"], G1, frame="фитиль")
    rope = [(0.0, 0.7, 0.0), (-0.15, 1.05, -0.1), (-0.35, 1.4, -0.25), (-0.45, 1.75, -0.5)]
    for i, (x, y, z) in enumerate(rope):
        sp.box((x - 0.13, y, z - 0.13), (x + 0.13, y + 0.4, z + 0.13), C["rope"], G1, frame="верёвка")
    S = G1 @ Matrix.Translation((-0.45, 2.45, -0.5))
    for ang in (0, 45, 90, 135):
        spark.box((-0.6, -0.07, -0.07), (0.6, 0.07, 0.07), C["spark"], S @ Matrix.Rotation(math.radians(ang), 4, "Z"),
                  frame="искра")
    spark.box((-0.2, -0.2, -0.2), (0.2, 0.2, 0.2), "FFE27A", S, frame="искра")
    # заводной ключ: стержень 1.5 по оси из торца казны, две петли вбок в вертикальной плоскости (лицом к площади)
    sp.prism(8, 0.28, 0.28, W_BREECH - KEY_LEN, W_BREECH, C["ironD"], B)
    kc = B @ Vector((0, 0, W_BREECH - KEY_LEN))
    K = rot((1, 0, 0), (0, 1, 0), (0, 0, 1), kc)
    sg.box((-0.45, -0.32, -0.22), (0.45, 0.32, 0.22), C["gold"], K, frame="ключ")
    for sx in (-1, 1):
        sg.prism(8, 0.85, 0.85, -0.2, 0.2, C["gold"], K @ Matrix.Translation((sx * 1.2, 0, 0)), in0=0.38, in1=0.38)
    # ось цапф и шестерни на ней снаружи щёк: золотая шестерня, бирюзовое кольцо, железный болт
    Ax = B @ rot((0, 0, 1), (0, 1, 0), (1, 0, 0), Vector())
    sp.prism(8, 0.4, 0.4, -4.4, 4.4, C["ironD"], Ax)
    for sx in (-1, 1):
        w0, w1 = sorted((sx * 4.1, sx * 4.42))
        sg.prism(12, 1.25, 1.25, w0, w1, C["gold"], Ax)
        for i in range(12):  # зубья
            sg.box((1.2, -0.22, w0), (1.62, 0.22, w1), C["gold"], spin(Ax, i * math.pi / 6), frame="зуб")
        e = sx * 4.42
        a0, a1 = sorted((e, e + sx * 0.2))
        sp.prism(8, 0.85, 0.85, a0, a1, C["teal"], Ax, in0=0.45, in1=0.45)
        b0, b1 = sorted((e, e + sx * 0.55))
        sp.prism(6, 0.5, 0.5, b0, b1, C["iron"], Ax)
    return parts, [lp, lg, sp, sg, spark]


def barrel_frame():
    c, s = math.cos(ELEV), math.sin(ELEV)
    return rot((1, 0, 0), (0, c, s), (0, s, -c), T)


def apo(w):
    """Апофема тела ствола в точке w (ступени; дальше — кольцо дула)."""
    for (w0, w1, a) in SEGS:
        if w0 <= w <= w1:
            return a
    return MUZZLE


def barrel_clearance(parts):
    """Точки поверхности тела ствола внутри деталей корпуса (лафет, плита): должно быть 0."""
    B = barrel_frame()
    hits = 0
    k = 1 / math.cos(math.pi / 8)
    w = W_BREECH
    while w <= W_MUZZLE + 1e-6:
        a = max([apo(w)] + [r[2] for r in RINGS if r[0] <= w <= r[1]]) * k  # с кольцами
        for i in range(32):
            ang = 2 * math.pi * i / 32
            p = B @ Vector((a * math.cos(ang), a * math.sin(ang), w))
            for (_, x0, y0, z0, x1, y1, z1) in parts.aabb:
                if x0 < p.x < x1 and y0 < p.y < y1 and z0 < p.z < z1:
                    hits += 1
                    print("  ствол в детали: w %.1f точка (%.2f, %.2f, %.2f) деталь y %.1f…%.1f z %.1f…%.1f" % (
                        w, p.x, p.y, p.z, y0, y1, z0, z1))
        w += 0.2
    print("СТВОЛ В КОРПУСЕ: точек %d" % hits)
    return hits


def dummy(name, M):
    """Манекен R15 из блоков, рост 5.18 (низ — в начале рамки M, лицо — к +w... стоит по +v)."""
    d = Mesh(name, "Plastic")
    for sx in (-1, 1):
        d.box((sx * 0.05, 0, -0.5), (sx * 1.0, 2.0, 0.5), C["dummy2"], M, frame=name + "нога")
    d.box((-1.0, 2.0, -0.5), (1.0, 4.0, 0.5), C["dummy"], M, frame=name + "тело")
    d.box((-0.6, 4.0, -0.6), (0.6, A15, 0.6), C["dummy"], M, frame=name + "голова")
    return d


def dummy_arms(d, M, up):
    for sx in (-1, 1):
        if up:  # руки вперёд (над головой по оси полёта)
            d.box((sx * 1.0, 3.2, -0.5), (sx * 2.0, A15 + 0.9, 0.5), C["dummy2"], M, frame="рука")
        else:
            d.box((sx * 1.0, 2.0, -0.5), (sx * 2.0, 4.0, 0.5), C["dummy2"], M, frame="рука")


# --- проверка совпадающих граней (как World/FaceCheck): только бруски одной рамки ---
def coplanar(meshes):
    groups = {}
    for m in meshes:
        for (fr, *b) in m.aabb:
            groups.setdefault((m.name if m.name != "Korpus" else "лафет", fr), []).append((m.name, b))
    # корпус и меши лафета — в одной рамке «мир»
    merged = {}
    for (mn, fr), lst in groups.items():
        key = fr if fr == "мир" else (mn, fr)
        merged.setdefault(key, []).extend(lst)
    total = 0
    for key, boxes in merged.items():
        faces = {}
        for i, (nm, b) in enumerate(boxes):
            for ax in range(3):
                for d, cc in ((-1, b[ax]), (1, b[ax + 3])):
                    faces.setdefault((ax, d, round(cc, 3)), []).append(i)
        for (ax, d, cc), ids in faces.items():
            for a in range(len(ids)):
                for b_ in range(a + 1, len(ids)):
                    A, Bb = boxes[ids[a]][1], boxes[ids[b_]][1]
                    u, v = [k for k in range(3) if k != ax]
                    if min(A[u + 3], Bb[u + 3]) - max(A[u], Bb[u]) > 0.02 and min(A[v + 3], Bb[v + 3]) - max(
                            A[v], Bb[v]) > 0.02:
                        if key != "мир" and str(key[1]).startswith(("цепь", "спица", "зуб", "болт", "верёвка")):
                            continue  # повторяющиеся детали в своих рамках — разные места
                        total += 1
                        print("  совпадают грани:", key, boxes[ids[a]][0], boxes[ids[b_]][0], ax, d, cc)
    print("FACES видимых и скрытых совпадающих пар:", total)
    return total


# --- сцена и рендер ---
def scene_setup(res, world_rgb, strength, transparent):
    sc = bpy.context.scene
    engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    try:
        sc.eevee.taa_render_samples = 48
    except AttributeError:
        pass
    sc.view_settings.view_transform = "Standard"
    w = sc.world or bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*world_rgb, 1)
    bg.inputs["Strength"].default_value = strength


def light(name, kind, loc, rot_deg, energy, size=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    if size and kind == "AREA":
        ld.size = size
    if kind == "SUN":
        ld.angle = math.radians(4)
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot_deg]
    bpy.context.scene.collection.objects.link(ob)
    return ob


def g2b(p):
    return Vector((-p[0], p[2], p[1]))


def camera(pos, look, fov=40, ortho=None):
    cd = bpy.data.cameras.new("Cam")
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.angle_y = math.radians(fov)
        cd.sensor_fit = "VERTICAL"
    cd.clip_end = 2000
    ob = bpy.data.objects.new("Cam", cd)
    bpy.context.scene.collection.objects.link(ob)
    p, t = g2b(pos), g2b(look)
    ob.location = p
    ob.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = ob
    return ob


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDER", path)


def place_cannon(coll, built, offset=(0, 0, 0)):
    parts, meshes = built
    obs = [parts.obj(coll)] + [m.obj(coll) for m in meshes]
    for ob in obs:
        ob.location = g2b(offset)
    return obs


def studio_lights():
    light("Key", "SUN", (0, 0, 0), (50, 0, 140), 3.2)
    light("Fill", "SUN", (0, 0, 0), (60, 0, -60), 1.0)
    light("Rim", "SUN", (0, 0, 0), (110, 0, 20), 1.2)


# подвижная часть: ствол качается на оси цапф T (шаг 8 поднимает его зарядом)
BARREL = ("StvolPlastic", "StvolGold", "Iskra")


def export_kit(repo, parts, meshes):
    """Набор для игры: FBX с 5 мешами (одна загрузка Open Cloud, тип Model) и cannon_kit.json — детали Part корпуса
    (lo, hi, цвет), меши (центр, размер, материал, ствол ли), ось цапф и наклон. Оси — как в игре; обход граней —
    наружу в осях игры (как набор музея Б: тот же перевод осей и те же настройки FBX). У золота и искры цвет вершин
    белый со светотенью — цвет даёт MeshPart.Color (золото ECB23A, как GOLD музея Б)."""
    out = os.path.join(repo, "assets", "models", "cannon")
    os.makedirs(out, exist_ok=True)
    coll = bpy.data.collections.new("Kit")
    bpy.context.scene.collection.children.link(coll)
    objs, info = [], {}
    for m in meshes:
        me = bpy.data.meshes.new(m.name)
        me.from_pydata([Vector((-p.x, p.z, p.y)) for p in m.v], [], m.f)
        me.update()
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        white = m.mat in ("Gold", "Neon")
        base = rgb(C["gold"]) if m.mat == "Gold" else None
        for poly, c in zip(me.polygons, m.c):
            if white:  # светотень без цвета: c / цвет детали (у искры — 1)
                c = tuple(min(1.0, c[i] / base[i]) for i in range(3)) if base else (1.0, 1.0, 1.0)
            for li in poly.loop_indices:
                col.data[li].color_srgb = (c[0], c[1], c[2], 1.0)
        me.color_attributes.active_color = col
        ob = bpy.data.objects.new(m.name, me)
        coll.objects.link(ob)
        objs.append(ob)
        xs, ys, zs = [p.x for p in m.v], [p.y for p in m.v], [p.z for p in m.v]
        lo, hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))
        info[m.name] = {
            "center": [round((lo[i] + hi[i]) / 2, 4) for i in range(3)],
            "size": [round(hi[i] - lo[i], 4) for i in range(3)],
            "tris": m.tris(),
            "material": m.mat,
            "barrel": m.name in BARREL,
        }
    manifest = {
        "parts": [{"lo": [round(v, 4) for v in lo], "hi": [round(v, 4) for v in hi], "color": code}
                  for (lo, hi, code) in parts.boxes],
        "meshes": info,
        "pivot": [round(T.x, 4), round(T.y, 4), round(T.z, 4)],
        "elev": round(math.degrees(ELEV), 3),
        "bore": BORE,
        "muzzle": W_MUZZLE,
        "gold": C["gold"],
        "spark": C["spark"],
    }
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    fbx = os.path.join(out, "Cannon_Kit.fbx")
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="STRIP", colors_type="SRGB")
    with open(os.path.join(out, "cannon_kit.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    bpy.data.collections.remove(coll)
    print("CANNON_KIT %s: Part %d, мешей %d" % (fbx, len(manifest["parts"]), len(info)))


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    repo, out = argv[0], argv[1]
    want = set(argv[2].split(",")) if len(argv) > 2 else {"sheet", "r15", "plaza"}
    os.makedirs(out, exist_ok=True)
    clear()
    make_materials(repo)
    built = build_cannon()
    parts, meshes = built
    n_parts = parts.pieces
    n_mesh = len(meshes)
    tris = parts.pieces * 12 + sum(m.tris() for m in meshes)
    print("ЧАСТИ: Part %d + MeshPart %d = %d; треугольников %d (Part по 12)" % (n_parts, n_mesh, n_parts + n_mesh, tris))
    for m in meshes:
        print("  меш %-13s деталей %3d треугольников %5d" % (m.name, m.pieces, m.tris()))
    coplanar([parts] + meshes)
    barrel_clearance(parts)
    # габарит
    allv = parts.v + [p for m in meshes for p in m.v]
    lo = Vector((min(p.x for p in allv), min(p.y for p in allv), min(p.z for p in allv)))
    hi = Vector((max(p.x for p in allv), max(p.y for p in allv), max(p.z for p in allv)))
    print("ГАБАРИТ x %.2f…%.2f  y %.2f…%.2f  z %.2f…%.2f (рост аватара %.2f, два роста %.2f)" % (
        lo.x, hi.x, lo.y, hi.y, lo.z, hi.z, A15, 2 * A15))
    print("ПРОСВЕТ ДУЛА (между гранями): %.2f" % (2 * BORE))
    if "export" in want:
        export_kit(repo, parts, meshes)
    coll = bpy.context.scene.collection
    target = Vector((0, 6.0, -0.5))

    if "sheet" in want:
        place_cannon(coll, built)
        scene_setup((1280, 720), (0.55, 0.58, 0.66), 1.4, True)
        studio_lights()
        views = {
            "v1_kak_na_kartinke": (62, 18, 33),
            "v2_sboku": (90, 8, 33),
            "v3_speredi": (180, 10, 33),
            "v4_szadi_s_ploshchadi": (0, 14, 33),
        }
        for name, (az, el, dist) in views.items():
            a, e = math.radians(az), math.radians(el)
            # азимут от +z (сзади, со стороны площади) к +x (правый бок пушки)
            pos = target + Vector((math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e))) * dist
            camera(pos, target, fov=34)
            render(os.path.join(out, name + ".png"))
        clear()

    if "r15" in want:
        make_materials(repo)
        place_cannon(coll, built)
        D0 = rot((1, 0, 0), (0, 1, 0), (0, 0, 1), Vector((-3.0, 0, -12.0)))  # стоит перед пушкой на земле
        d1 = dummy("Dummy", D0)
        dummy_arms(d1, D0, False)
        d1.obj(coll)
        c, s = math.cos(ELEV), math.sin(ELEV)
        axis = Vector((0, s, -c))
        # летящий: тело вдоль оси ствола, руки вперёд, ноги у среза дула
        M = rot((1, 0, 0), axis, Vector((0, c, s)), T + axis * (W_MUZZLE - 0.1))
        d2 = dummy("Flyer", M)
        dummy_arms(d2, M, True)
        ob2 = d2.obj(coll)
        scene_setup((1600, 900), (0.55, 0.58, 0.66), 1.4, True)
        studio_lights()
        camera(Vector((22, 9.0, -17)), Vector((0, 5.5, -3.0)), fov=46)
        render(os.path.join(out, "r15_ryadom.png"))
        # в дуле: тот же манекен до пояса в канале, камера на оси ствола спереди — просвет вокруг плеч и рук
        bpy.data.objects.remove(ob2, do_unlink=True)
        M = rot((1, 0, 0), axis, Vector((0, c, s)), T + axis * (BORE_W + 0.4))
        d3 = dummy("FlyerIn", M)
        dummy_arms(d3, M, True)
        d3.obj(coll)
        camera(T + axis * 28, T + axis * W_MUZZLE, fov=26)
        render(os.path.join(out, "r15_v_dule.png"))
        clear()

    if "plaza" in want:
        make_materials(repo)
        for x in (0, 20, -20, 40, -40):
            place_cannon(coll, built, (x, 0.1, 8.6))
        g = Mesh("Ground", "Plastic", shade=False)
        g.box((-240, -16, 0), (240, 0.1, 150), C["grass"])
        g.box((-240, -16, -0.3), (240, -2, 0), C["dirt"])
        g.box((-240, -17, -400), (240, -16, 0), C["sand"])
        for sx in (-1, 1):  # стены каньона
            g.box((sx * 40, -16, -400), (sx * 70, 0, -1), C["dirt"])
        g.obj(coll)
        scene_setup((1920, 1080), (0.55, 0.72, 0.95), 1.0, False)
        light("Sun", "SUN", (0, 0, 0), (45, 0, 160), 4.0)
        camera(Vector((0, 11.5, 64)), Vector((0, 4, 4)), fov=70)
        render(os.path.join(out, "plaza_5_pushek.png"))


main()
