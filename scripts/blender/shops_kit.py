"""Лавки «Продажа» (SELL) и «Аура» (AURA SHOP) мешами — по картинкам владельца (D106, 2026-12-13).

Каждая лавка — набор мешей в осях лавки: начало — середина основания на земле, x поперёк, y вверх, z вглубь,
лицо смотрит в −z. Строим в «осях зрителя»: u — вправо для того, кто стоит перед лавкой (x = −u). Неподвижная отделка —
в координатах лавки; то, что вращается (кристалл, кольца ауры), — вокруг своего начала (в манифесте — где стоит).
Надписей в мешах нет (D105: текст — SurfaceGui в игре, его переводит Roblox): в манифесте — места табличек (labels).
Столкновение — невидимые Part (collide). Оттенки граней — в цветах вершин (sRGB; в игре Color белый, у золота и
неона — свой цвет детали). Оси Blender как у museum_b_kit: (x, y, z) → (−x, z, y).

Детали встык или с выступом ≥ 0.1 — совпадающих граней нет (правило CLAUDE.md); проверка — coplanar() по
брускам вдоль осей.

Запуск: blender.exe --background --factory-startup --python scripts/blender/shops_kit.py -- <репо>
Пишет assets/models/shops/Shops_Kit.fbx и assets/models/shops/shops_kit.json. Зависит только от Blender (bpy).
"""

import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

C = {
    # «Продажа»
    "grass": "6DBE45", "grassD": "4E9A3A", "dirt": "7A5233", "dirtD": "5E3E26", "grout": "4A4540",
    "cob1": "9A9893", "cob2": "84827D", "cob3": "ABA8A0", "plaster": "EFE0BE", "timber": "5A3A24",
    "wood": "8A5A34", "woodL": "A8743F", "woodD": "6A4226", "plank": "B07C46", "teal": "2E9C98", "teal2": "3AB0A8",
    "teal3": "23817F", "tealD": "1D6461", "redR": "B0262B", "redD": "7E1A20", "parch": "F1E1BA", "burlap": "C9A46A",
    "burlapD": "A6834C", "iron": "7D7F86", "ironD": "3A3A40", "reg": "8E9197", "regD": "5C5F66", "screen": "2F6B3A",
    "book": "F4EAD0", "bookC": "7A3A22", "velvet": "A21E2C", "velvetD": "6E1420", "sign": "23402C", "jar1": "8FB7C9",
    "jar2": "C98F5B", "jar3": "7FB26A", "stone": "8C8984", "stoneD": "6F6C68",
    # продавец и волшебник
    "skin": "F2C9A0", "shirt": "F4F1EA", "apron": "7A4A2A", "cap": "2F8F3A", "capD": "236E2C", "pants": "3B4A6B",
    "eye": "1E1A1A", "robe": "4B2A8C", "robeD": "3A1F70", "hat": "3F2580",
    # «Аура»
    "slab": "5E6273", "slab2": "6B6F80", "slab3": "777B8C", "groutA": "34374A", "plat": "585C6C", "platL": "6C7083",
    "arch": "3F3A63", "archL": "514A7E", "archD": "2E2A4A", "pillar": "6B4A2E", "pillarD": "52381F", "pstone": "4B3A6E",
    "pstoneD": "3A2C58", "panel": "4A3426", "panelD": "3A281C", "counter": "5B2E8C", "counterD": "46207A",
    "top": "3D2A1E", "scroll": "F0E1BE", "bottle1": "8E5BE8", "bottle2": "3FB5B0", "bottle3": "E05BA8", "cork": "B98B5A",
    "bk1": "8C2F2F", "bk2": "2F5A8C", "bk3": "3F7A3A", "bk4": "C9A13A", "bk5": "6A3A8C", "navy": "1E2A4A", "navyL": "2B3966",
    "bowl": "3E2A5C",
    "white": "FFFFFF", "board1": "9C6A3E", "board2": "8C5D35", "goldV": "ECB23A",
}


def rgb(code):
    return tuple(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))


def jit(seed, amt=0.05):
    """Детерминированный разброс оттенка (±amt)."""
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return 1 + (x - math.floor(x) - 0.5) * 2 * amt


def rnd(seed):
    x = math.sin(seed * 91.345 + 11.7) * 24634.6345
    return x - math.floor(x)


def shade_of(n):
    """Оттенок грани по нормали (оси игры): верх 1, низ 0.62, фасад −z 0.86, бока ~0.8."""
    return 0.81 + 0.19 * n.y - 0.05 * n.z


CUBE_FACES = ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))


class Mesh:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.c = [], [], []
        self.n = 0
        self.boxes = []  # бруски вдоль осей — для проверки совпадающих граней

    def solid(self, pts, faces, code, var=0.0, shade=True):
        """Выпуклое тело: грани разворачиваются наружу от центра тела; оттенок — по нормали."""
        self.n += 1
        k = jit(self.n + len(self.name) * 31, var) if var else 1.0
        base = [min(1.0, t * k) for t in rgb(code)]
        cen = Vector((0, 0, 0))
        for p in pts:
            cen += Vector(p)
        cen /= len(pts)
        for face in faces:
            ps = [Vector(pts[i]) for i in face]
            nrm = (ps[1] - ps[0]).cross(ps[2] - ps[0])
            if nrm.length < 1e-9:
                nrm = (ps[2] - ps[0]).cross(ps[3] - ps[0]) if len(ps) > 3 else Vector((0, 1, 0))
            fc = sum(ps, Vector((0, 0, 0))) / len(ps)
            if nrm.dot(fc - cen) < 0:
                ps = ps[::-1]
                nrm = -nrm
            nrm.normalize()
            s = shade_of(nrm) if shade else 1.0
            col = tuple(min(1.0, t * s) for t in base)
            start = len(self.v)
            self.v.extend([tuple(p) for p in ps])
            self.f.append(tuple(range(start, start + len(ps))))
            self.c.append(col)

    # --- бруски в осях зрителя: u вправо, x = −u ---
    def box(self, u0, y0, z0, u1, y1, z1, code, var=0.0, shade=True, check=True):
        x0, x1 = sorted((-u0, -u1))
        y0, y1 = sorted((y0, y1))
        z0, z1 = sorted((z0, z1))
        if check:
            self.boxes.append((x0, y0, z0, x1, y1, z1))
        pts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
               (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        self.solid(pts, CUBE_FACES, code, var, shade)

    def obox(self, cu, cy, cz, sx, sy, sz, rot, code, var=0.0):
        """Брусок с поворотом: центр в осях зрителя, размер и поворот (градусы X, Y, Z) — в осях игры."""
        m = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
        c = Vector((-cu, cy, cz))
        pts = []
        for lx, ly, lz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                           (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            pts.append(tuple(c + m @ Vector((lx * sx / 2, ly * sy / 2, lz * sz / 2))))
        self.solid(pts, CUBE_FACES, code, var)

    def prism(self, cu, cz, y0, y1, r0, code, n=8, r1=None, var=0.0, rot=None, pivot=None, phase=0.0):
        """Многогранная призма вдоль y (монета, бочонок, чаша); r1 — радиус верха; rot — поворот вокруг pivot."""
        r1 = r0 if r1 is None else r1
        pts = []
        for y, r in ((y0, r0), (y1, r1)):
            for i in range(n):
                a = 2 * math.pi * (i + 0.5 + phase) / n
                pts.append((-cu + r * math.cos(a), y, cz + r * math.sin(a)))
        if rot:
            m = Euler([math.radians(a) for a in rot], "XYZ").to_matrix()
            pv = Vector((-pivot[0], pivot[1], pivot[2])) if pivot else Vector((-cu, (y0 + y1) / 2, cz))
            pts = [tuple(pv + m @ (Vector(p) - pv)) for p in pts]
        faces = [tuple(range(n)), tuple(range(n, 2 * n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
        self.solid(pts, faces, code, var)

    def crystal(self, cu, cy, cz, r, h, tip, code, tilt=(0, 0, 0), n=6):
        """Кристалл: шестигранник высотой h и остриё tip; низ в (cu, cy, cz), наклон tilt (градусы)."""
        m = Euler([math.radians(a) for a in tilt], "XYZ").to_matrix()
        base = Vector((-cu, cy, cz))
        pts = []
        for y in (0.0, h):
            for i in range(n):
                a = 2 * math.pi * i / n
                pts.append(tuple(base + m @ Vector((r * math.cos(a), y, r * math.sin(a)))))
        pts.append(tuple(base + m @ Vector((0, h + tip, 0))))
        faces = [tuple(range(n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, n + j, n + i))
            faces.append((n + i, n + j, 2 * n))
        self.solid(pts, faces, code)

    def octa(self, cu, cy, cz, rx, ry, rz, code):
        c = Vector((-cu, cy, cz))
        pts = [tuple(c + Vector(d)) for d in ((rx, 0, 0), (-rx, 0, 0), (0, ry, 0), (0, -ry, 0), (0, 0, rz), (0, 0, -rz))]
        faces = [(0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)]
        self.solid(pts, faces, code)

    def ring(self, radius, thick, code, n=40, width=None):
        """Кольцо в плоскости XZ вокруг начала (для вращающихся деталей)."""
        width = width or thick
        seg = 2 * math.pi * radius / n * 1.08
        for i in range(n):
            a = 2 * math.pi * i / n
            cx, cz = radius * math.cos(a), radius * math.sin(a)
            self.obox(-cx, 0, cz, seg, thick, width, (0, -math.degrees(a) + 90, 0), code)

    def flat_ring(self, cu, y, cz, radius, width, height, code, n=36):
        """Светящийся круг на полу: кольцо из брусков (не проверяется на грани: под углом)."""
        seg = 2 * math.pi * radius / n * 1.1
        for i in range(n):
            a = 2 * math.pi * i / n
            self.obox(cu + radius * math.cos(a), y + height / 2, cz + radius * math.sin(a), seg, height, width,
                      (0, math.degrees(a) + 90, 0), code)

    def build(self, coll, origin=(0, 0, 0)):
        """origin — начало меша в осях игры (у вращающихся деталей — их центр)."""
        me = bpy.data.meshes.new(self.name)
        ox, oy, oz = origin
        verts = [Vector((-(x - ox), z - oz, y - oy)) for (x, y, z) in self.v]
        me.from_pydata(verts, [], self.f)
        me.update()
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        for poly, c in zip(me.polygons, self.c):
            for li in poly.loop_indices:
                col.data[li].color_srgb = (c[0], c[1], c[2], 1.0)
        me.color_attributes.active_color = col
        obj = bpy.data.objects.new(self.name, me)
        coll.objects.link(obj)
        xs = [p[0] - ox for p in self.v]
        ys = [p[1] - oy for p in self.v]
        zs = [p[2] - oz for p in self.v]
        lo, hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))
        tris = sum(len(f) - 2 for f in self.f)
        return obj, {
            "center": [round((lo[i] + hi[i]) / 2, 4) for i in range(3)],
            "size": [round(hi[i] - lo[i], 4) for i in range(3)],
            "tris": tris,
        }


def coplanar(boxes, tag):
    """Видимые пары совпадающих граней (как World/FaceCheck). boxes — [(имя, (x0, y0, z0, x1, y1, z1))]."""
    faces = {}
    for i, (_, b) in enumerate(boxes):
        for ax in range(3):
            for d, c in ((-1, b[ax]), (1, b[ax + 3])):
                faces.setdefault((ax, d, round(c, 3)), []).append(i)

    def inside(p, skip):
        for i, (_, b) in enumerate(boxes):
            if i in skip:
                continue
            if all(b[k] - 1e-4 < p[k] < b[k + 3] + 1e-4 for k in range(3)):
                return True
        return False

    bad = []
    for (ax, d, c), ids in faces.items():
        if len(ids) < 2:
            continue
        u, v = [k for k in range(3) if k != ax]
        for a in range(len(ids)):
            for b_ in range(a + 1, len(ids)):
                A, B = boxes[ids[a]][1], boxes[ids[b_]][1]
                u0, u1 = max(A[u], B[u]), min(A[u + 3], B[u + 3])
                v0, v1 = max(A[v], B[v]), min(A[v + 3], B[v + 3])
                if u1 - u0 < 0.02 or v1 - v0 < 0.02:
                    continue
                for fu in (0.2, 0.5, 0.8):
                    for fv in (0.2, 0.5, 0.8):
                        p = [0.0, 0.0, 0.0]
                        p[ax] = c + d * 0.03
                        p[u] = u0 + (u1 - u0) * fu
                        p[v] = v0 + (v1 - v0) * fv
                        if not inside(p, (ids[a], ids[b_])):
                            bad.append((boxes[ids[a]][0], boxes[ids[b_]][0], ax, d, round(c, 2),
                                        (round(-p[0], 2) if ax != 0 else None, round(p[1], 2), round(p[2], 2))))
                            break
                    else:
                        continue
                    break
    print("FACES", tag, "видимых пар:", len(bad))
    for x in bad[:30]:
        print("   ", x)
    return len(bad)


# ---------------------------------------------------------------- общие детали ---------------------------------
def figure(m, hm, u, z, y0, s, body, legs, arms, head_extra, pose, arm=0.48):
    """Кубическая фигурка (продавец, волшебник): ноги, торс, руки — в меше m, голова с лицом и шапкой — в меше hm.
    s — масштаб, arm — полуширина рукава (доля s); кисть чуть шире рукава, чтобы её было видно. Возвращает центр головы в осях игры (ось поворота головы)."""
    w, d = 2 * s, 1 * s
    for side in (-1, 1):  # ноги
        m.box(u + side * 0.5 * s - 0.48 * s, y0, z - d / 2 + 0.02, u + side * 0.5 * s + 0.48 * s, y0 + 2 * s, z + d / 2 - 0.02,
              legs, check=False)
    ty0, ty1 = y0 + 2 * s, y0 + 4 * s
    m.box(u - w / 2, ty0, z - d / 2, u + w / 2, ty1, z + d / 2, body, check=False)  # торс
    hs = 1.2 * s
    hy0 = ty1
    hm.box(u - hs / 2, hy0, z - hs / 2, u + hs / 2, hy0 + hs, z + hs / 2, C["skin"], check=False)  # голова
    fz = z - hs / 2 - 0.1  # лицо на фасаде головы (выступ 0.1)
    e = 0.17 * s
    for side in (-1, 1):
        hm.box(u + side * 0.24 * s - e / 2, hy0 + 0.62 * s, fz, u + side * 0.24 * s + e / 2, hy0 + 0.88 * s, fz + 0.12,
               C["eye"], shade=False, check=False)
    for i, (du, dy) in enumerate(((-0.3, 0.38), (-0.15, 0.3), (0.0, 0.28), (0.15, 0.3), (0.3, 0.38))):
        hm.box(u + du * s - 0.08 * s, hy0 + dy * s - 0.04 * s, fz, u + du * s + 0.08 * s, hy0 + dy * s + 0.05 * s,
               fz + 0.12, C["eye"], shade=False, check=False)
    head_extra(hm, u, hy0, hy0 + hs, z, hs, s)
    # руки: pose — {сторона: (поворот X, поворот Z)} в градусах; рука висит от плеча
    for side in (-1, 1):
        rx, rz = pose.get(side, (0, 0))
        su = u + side * (w / 2 + (arm + 0.02) * s)
        sy = ty1 - 0.25 * s
        m_ = Euler((math.radians(rx), 0, math.radians(-rz * side)), "XYZ").to_matrix()
        off = m_ @ Vector((0, -1.0 * s, 0))
        cen = Vector((-su, sy, z)) + off
        pts = []
        for lx, ly, lz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                           (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            pts.append(tuple(cen + m_ @ Vector((lx * arm * s, ly * 1.0 * s, lz * arm * s))))
        m.solid(pts, CUBE_FACES, arms)
        hw = min(0.42, arm + 0.05)  # кисть: у узкого рукава — чуть шире его
        hand = cen + m_ @ Vector((0, -1.0 * s - 0.25 * s, 0))
        pts = []
        for lx, ly, lz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                           (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            pts.append(tuple(hand + m_ @ Vector((lx * hw * s, ly * 0.3 * s, lz * hw * s))))
        m.solid(pts, CUBE_FACES, C["skin"])
    return [-u, hy0 + hs / 2, z]


KS = 1.6  # масштаб продавца и волшебника: из-за прилавка видны торс и голова, как на картинках


def coin(m, u, y, z, r=0.42, h=0.12):
    m.prism(u, z, y, y + h, r, C["white"], n=10)


def coin_stack(m, u, z, y, count, r=0.42):
    for i in range(count):
        coin(m, u + (rnd(i + u * 7) - 0.5) * 0.06, y + i * 0.13, z + (rnd(i * 3 + z) - 0.5) * 0.06, r)


def bag(m, gold, u, z, y, s, code="burlap"):
    """Мешок с монетами: пузатый низ, перетяжка, хохолок; на боку — монета «$» (золото)."""
    m.prism(u, z, y, y + 0.7 * s, 0.75 * s, C[code], n=10, r1=0.95 * s)
    m.prism(u, z, y + 0.7 * s, y + 1.5 * s, 0.95 * s, C[code], n=10, r1=0.55 * s)
    m.prism(u, z, y + 1.5 * s, y + 1.7 * s, 0.3 * s, C["burlapD"], n=8)
    m.prism(u, z, y + 1.7 * s, y + 2.1 * s, 0.32 * s, C[code], n=8, r1=0.5 * s)
    gold.prism(u, z - 0.86 * s, y + 0.55 * s, y + 1.05 * s, 0.28 * s, C["white"], n=8,
               rot=(90, 0, 0), pivot=(u, y + 0.8 * s, z - 0.86 * s))


def grass_tufts(m, spots):
    for i, (u, z) in enumerate(spots):
        for j in range(3):
            h = 0.5 + rnd(i * 5 + j) * 0.5
            du = (j - 1) * 0.22
            m.obox(u + du, 0.5 + h / 2, z, 0.16, h, 0.16, (0, 0, (j - 1) * 18), C["grass" if j % 2 else "grassD"])


# ---------------------------------------------------------------- «Продажа» -----------------------------------
DOLLAR = ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."]


def glyph(m, rows, cu, cy, z0, z1, px):
    """Знак по пиксельной карте (только символы, не слова: «$», фигурка)."""
    h = len(rows)
    w = len(rows[0])
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == "#":
                u0 = cu + (c - w / 2) * px
                y0 = cy + (h / 2 - r - 1) * px
                m.box(u0, y0, z0, u0 + px, y0 + px, z1, C["white"], check=False)


def build_sell(meshes, info):
    body, roof, gold, glow = meshes["SellBody"], meshes["SellRoof"], meshes["SellGold"], meshes["SellGlow"]
    B = body.box
    # основание: земля с травой, по краю — земляной срез; мощение под домом и перед ним
    B(-17, 0, -16, 17, 0.32, 16, C["dirt"])
    B(-17.2, 0.32, -16.2, 17.2, 0.5, 16.2, C["grass"])
    B(-12.6, 0.5, -15.2, 12.6, 0.55, 11.7, C["grout"])
    k = 0
    for iz in range(13):
        for iu in range(12):
            u0, z0 = -12.4 + iu * 2.08, -15.0 + iz * 2.06
            if z0 > 11.4:
                continue
            k += 1
            top = 0.66 + rnd(k) * 0.08
            col = ("cob1", "cob2", "cob3")[int(rnd(k * 3) * 3)]
            off = (rnd(k * 7) - 0.5) * 0.25 if iz % 2 else 0
            B(u0 + 0.08 + off, 0.5, z0 + 0.08, u0 + 1.92 + off, top, min(z0 + 1.9, 11.5), C[col], var=0.04)
    # задняя стена и боковые: штукатурка с балками фахверка
    B(-10.6, 0.55, 10.6, 10.6, 12.6, 11.6, C["plaster"])
    for side in (-1, 1):
        a, b = (10.6, 11.6) if side > 0 else (-11.6, -10.6)
        B(a, 0.55, -5.0, b, 12.6, 11.6, C["plaster"])
        o0, o1 = (11.6, 11.85) if side > 0 else (-11.85, -11.6)  # балки наружу
        for zc in (-4.2, 3.3, 10.8):
            B(o0, 0.55, zc - 0.4, o1, 12.6, zc + 0.4, C["timber"])
        h0, h1 = (o0, o1 + 0.1) if side > 0 else (o0 - 0.1, o1)  # поперечины выступают над стойками
        for yc in (6.2, 12.1):
            B(h0, yc - 0.35, -5.0, h1, yc + 0.35, 11.6, C["timber"])
        for z_a, z_b in ((-3.8, 2.9), (3.7, 10.4)):  # раскосы
            ang = math.degrees(math.atan2(5.3, z_b - z_a))
            cu = (o0 + o1) / 2 * (1 if side > 0 else 1)
            body.obox(cu + 0.04 * side, 9.15, (z_a + z_b) / 2, 0.25, 0.6, math.hypot(5.3, z_b - z_a), (ang, 0, 0), C["timber"])
    # внутренние стены обшиты тёплыми досками (D106 п.2): задняя — z 10.5…10.6, боковые — |u| 10.5…10.6
    for i in range(21):
        u0 = -10.5 + i * 1.0
        B(u0, 0.55, 10.5, min(u0 + 1.0, 10.5), 12.45, 10.6, C["board1" if i % 2 else "board2"], var=0.05)
    for side in (-1, 1):
        a, b = (10.5, 10.6) if side > 0 else (-10.6, -10.5)
        for i in range(16):
            z0 = -5.0 + i * 0.97
            B(a, 0.55, z0, b, 12.45, min(z0 + 0.97, 10.5), C["board1" if i % 2 else "board2"], var=0.05)
    # внутренняя сторона задней стены: балки
    for uc in (-8.5, 0, 8.5):
        B(uc - 0.4, 0.55, 10.4, uc + 0.4, 12.6, 10.6, C["timber"])
    B(-10.6, 5.9, 10.4, 10.6, 6.3, 10.6, C["timber"], check=False)
    # каменный цоколь правой стены (снаружи)
    for i in range(9):
        z0 = -5.0 + i * 1.85
        for j, (y0, y1) in enumerate(((0.55, 1.75), (1.75, 2.95))):
            sh = 0.9 if (i + j) % 2 else 0
            B(11.85, y0 + 0.04, z0 + 0.04 + (sh if i < 8 else 0) * 0, 12.3, y1 - 0.04, min(z0 + 1.81, 11.6),
              C["stone" if (i + j) % 2 else "stoneD"], var=0.05, check=False)
    # передние столбы и балка-перемычка
    for side in (-1, 1):
        a, b = (10.4, 11.8) if side > 0 else (-11.8, -10.4)
        B(a, 0.55, -6.4, b, 13.0, -5.0, C["wood"])
    B(-12.2, 12.6, -6.7, 12.2, 13.9, -4.8, C["woodD"])
    # фронтоны (ступенями) над боковыми стенами
    for side in (-1, 1):
        a, b = (10.6, 11.6) if side > 0 else (-11.6, -10.6)
        y = 12.6
        while y < 19.6:
            half = max(0.3, (20.0 - (y + 0.7)) / 7.6 * 11.5)
            z0, z1 = max(-5.0, 3.0 - half), min(11.6, 3.0 + half)
            if z1 - z0 > 0.4:
                B(a, y, z0, b, y + 0.7, z1, C["plaster"], check=False)
                # изнутри — те же доски, что на стенах (D106: белые треугольники под крышей)
                i0, i1 = (10.5, 10.6) if side > 0 else (-10.6, -10.5)
                B(i0, 12.45 if y < 12.7 else y, z0, i1, y + 0.7, min(z1, 10.5), C["board1" if round(y / 0.7) % 2 else "board2"],
                  var=0.05)
            y += 0.7
    # крыша: два ската, конёк вдоль x на y 20, z 3; карниз спереди z −8.5 на y 12.4
    rise, run = 7.6, 11.5
    L = math.hypot(rise, run)
    ang = math.degrees(math.atan2(rise, run))
    for front in (True, False):
        sgn = -1 if front else 1
        cz = 3.0 + sgn * run / 2
        cy = 12.4 + rise / 2
        a = -ang if front else ang  # поворот вокруг x: локальная z (вдоль ската) — вверх к коньку
        roof.obox(0, cy - 0.2, cz, 26.4, 0.6, L + 0.2, (a, 0, 0), C["tealD"])
        rows = 8
        for r in range(rows):
            t = (r + 0.5) / rows  # 0 — карниз, 1 — конёк
            ty = 12.4 + rise * t
            tz = 3.0 + sgn * run * (1 - t)
            nrm = Vector((0, math.cos(math.radians(ang)), sgn * math.sin(math.radians(ang))))
            lift = 0.32 + 0.03 * r
            for i in range(16):
                uu = -12.6 + i * 1.65 + (0.82 if r % 2 else 0)
                if uu > 12.8:
                    continue
                tone = ("teal", "teal2", "teal3")[int(rnd(r * 31 + i + (0 if front else 500)) * 3)]
                if r == 0:
                    tone = "teal3"
                roof.obox(uu, ty + nrm.y * lift, tz + nrm.z * lift, 1.55, 0.26, L / rows + 0.35, (a, 0, 0), C[tone], var=0.04)
    roof.obox(0, 20.35, 3.0, 27.2, 0.8, 1.2, (0, 0, 0), C["woodD"])  # конёк
    for side in (-1, 1):  # скрещённые доски над концами конька
        for s2 in (-1, 1):
            body.obox(side * 13.2, 20.6, 3.0 + s2 * 0.9, 0.5, 4.2, 0.5, (s2 * 40, 0, 0), C["wood"])
    for i in range(11):  # концы стропил под карнизом
        uu = -12.0 + i * 2.4
        body.box(uu - 0.3, 11.9, -8.9, uu + 0.3, 12.5, -7.6, C["woodD"], check=False)
    # лента «MONSTER DROP-OFF» перед скатом
    B(-8.6, 14.5, -6.1, 8.6, 17.5, -5.5, C["redR"])
    for (u0, y0, u1, y1) in ((-8.6, 17.5, 8.6, 17.9), (-8.6, 14.1, 8.6, 14.5)):
        gold.box(u0, y0, -6.25, u1, y1, -5.4, C["white"])
    for side in (-1, 1):
        gold.box(side * 8.6, 14.1, -6.25, side * 8.9, 17.9, -5.4, C["white"])
        body.obox(side * 9.9, 15.4, -5.4, 2.2, 2.2, 0.5, (0, side * 25, side * 12), C["redD"])
        body.obox(side * 10.9, 14.6, -5.0, 1.4, 1.0, 0.45, (0, side * 35, -side * 18), C["redD"])
    info["labels"]["SellRibbon"] = {"center": [0, 16.0, -6.3], "size": [16.4, 2.6], "text": "MONSTER DROP-OFF"}
    # золотые «$» по бокам от надписи SELL над коньком
    for side in (-1, 1):
        glyph(gold, DOLLAR, side * 10.6, 23.6, 1.6, 2.6, 0.68)
    info["labels"]["SellTitle"] = {"center": [0, 23.6, 1.5], "size": [15.0, 6.0], "text": "SELL"}
    # полки на задней стене: банки, монеты, тарелка
    for y in (6.3, 9.3):
        B(-9.6, y, 9.0, 9.6, y + 0.35, 10.5, C["plank"])
        for uu in (-8.4, 8.4):
            B(uu - 0.2, y - 0.9, 9.8, uu + 0.2, y, 10.5, C["woodD"], check=False)
    for i, uu in enumerate((-7.2, -6.0, -4.6, 5.0, 6.3)):
        body.prism(uu, 9.7, 6.65, 6.65 + 1.0 + rnd(i) * 0.5, 0.45, C[("jar1", "jar2", "jar3")[i % 3]], n=8)
        body.prism(uu, 9.7, 6.65 + 1.0 + rnd(i) * 0.5, 6.65 + 1.25 + rnd(i) * 0.5, 0.3, C["cork"], n=8)
    for i, uu in enumerate((-2.5, -1.4, 1.2, 2.3)):
        coin_stack(gold, uu, 9.7, 6.65, 3 + i % 3)
    gold.prism(-5.5, 9.85, 9.65, 11.45, 0.9, C["white"], n=12, rot=(90, 0, 0), pivot=(-5.5, 10.55, 9.85))
    for i in range(5):
        body.box(3.6 + i * 0.55, 9.65, 9.3, 4.05 + i * 0.55, 10.9 + rnd(i) * 0.4, 10.3,
                 C[("bk1", "bk2", "bk3", "bk4", "bk5")[i]], check=False)
    # прилавок: доски спереди, столешница
    B(-9.0, 0.55, -4.8, 7.5, 4.4, -2.2, C["wood"])
    for i in range(16):
        u0 = -8.95 + i * 1.03
        B(u0, 0.62, -5.0, u0 + 0.95, 4.35, -4.8, C["plank" if i % 2 else "woodL"], var=0.05, check=False)
    B(-9.4, 4.4, -5.25, 7.9, 4.9, -1.8, C["woodD"])
    # весы (золото)
    gold.box(-8.4, 4.9, -4.1, -6.6, 5.2, -2.9, C["white"])
    gold.box(-7.68, 5.2, -3.68, -7.32, 8.1, -3.32, C["white"])
    gold.box(-9.4, 8.0, -3.62, -5.6, 8.3, -3.38, C["white"])
    gold.octa(-7.5, 8.6, -3.5, 0.3, 0.4, 0.3, C["white"])
    for uu in (-9.1, -5.9):
        gold.box(uu - 0.04, 6.7, -3.54, uu + 0.04, 8.0, -3.46, C["white"], check=False)
        gold.prism(uu, -3.5, 6.45, 6.65, 0.95, C["white"], n=12, r1=1.05)
    coin_stack(gold, -9.1, -3.5, 6.65, 2, 0.35)
    # касса
    B(-4.9, 4.9, -4.2, -2.5, 6.0, -2.4, C["reg"])
    body.obox(-3.7, 6.25, -3.75, 2.3, 0.4, 1.3, (-20, 0, 0), C["regD"])
    B(-4.5, 6.0, -2.9, -2.9, 7.2, -2.4, C["reg"], check=False)
    B(-4.3, 6.45, -3.02, -3.1, 7.0, -2.85, C["screen"], shade=False, check=False)
    for i in range(3):
        for j in range(2):
            body.obox(-4.3 + i * 0.55, 6.5 + j * 0.03, -4.05 + j * 0.45, 0.35, 0.18, 0.3, (-20, 0, 0), C["parch"])
    # открытая книга
    B(-1.4, 4.9, -4.4, 1.4, 5.05, -2.8, C["bookC"])
    for side in (-1, 1):
        body.obox(side * 0.66, 5.17, -3.6, 1.3, 0.16, 1.45, (0, 0, -side * 6), C["book"])
    # стопки монет на прилавке и мешок
    for i, uu in enumerate((5.0, 5.8, 6.6, 5.4, 6.5)):
        coin_stack(gold, uu, -3.2 - (i % 2) * 0.9, 4.9, 3 + (i * 2) % 6)
    for i in range(6):
        coin(gold, 4.6 + rnd(i) * 2.6, 4.9, -4.6 + rnd(i * 5) * 0.6)
    # продавец за прилавком (зелёная кепка, фартук), руки лежат на прилавке (D106 п.1: поднятая рука читалась сломанной)
    def cap(m, u, y0, y1, z, hs, s):
        m.box(u - hs / 2 - 0.06, y1 - 0.05, z - hs / 2 - 0.06, u + hs / 2 + 0.06, y1 + 0.45 * s, z + hs / 2 + 0.06, C["cap"])
        m.box(u - hs / 2 + 0.05, y1 - 0.05, z - hs / 2 - 0.75 * s, u + hs / 2 - 0.05, y1 + 0.1 * s, z - hs / 2 - 0.06,
              C["capD"], check=False)
    keeper, keeper_head = meshes["SellKeeper"], meshes["SellKeeperHead"]
    pivot = figure(keeper, keeper_head, 1.2, -0.2, 0.55, KS, C["shirt"], C["pants"], C["shirt"], cap,
                   {1: (75, 0), -1: (75, 0)}, arm=0.3)  # рукав уже (D106: широкие читались мешками)
    info["idle"] += [{"name": "SellKeeper", "kind": "body"}, {"name": "SellKeeperHead", "kind": "head", "pivot": pivot}]
    ty0, ty1, fz = 0.55 + 2 * KS, 0.55 + 4 * KS, -0.2 - KS / 2
    keeper.box(1.2 - 0.85 * KS, ty0 - 0.6 * KS, fz - 0.15, 1.2 + 0.85 * KS, ty1 - 0.55 * KS, fz, C["apron"], check=False)
    for side in (-1, 1):
        keeper.box(1.2 + side * 0.62 * KS - 0.14 * KS, ty1 - 0.6 * KS, fz - 0.15, 1.2 + side * 0.62 * KS + 0.14 * KS, ty1, fz,
                 C["apron"], check=False)
    # фонарь на левом столбе
    body.box(-13.4, 10.4, -6.0, -11.8, 10.75, -5.5, C["ironD"])
    body.box(-12.75, 9.6, -5.85, -12.65, 10.4, -5.65, C["ironD"], check=False)
    body.box(-13.4, 9.3, -6.45, -11.9, 9.6, -5.05, C["ironD"])
    for du in (-0.65, 0.65):
        for dz in (-0.65, 0.65):
            body.box(-12.65 + du - 0.08, 7.6, -5.75 + dz - 0.08, -12.65 + du + 0.08, 9.3, -5.75 + dz + 0.08, C["ironD"], check=False)
    body.box(-13.35, 7.35, -6.4, -11.95, 7.6, -5.1, C["ironD"])
    glow.box(-13.15, 7.6, -6.25, -12.15, 9.3, -5.25, C["white"], check=False)
    info["lights"].append({"name": "SellLantern", "at": [12.65, 8.4, -5.75], "color": "FFC46B", "range": 14, "brightness": 1.6})
    # табличка «SELL MONSTERS HERE» на столбике слева
    B(-14.5, 0.5, -9.7, -13.9, 10.2, -9.1, C["woodD"])
    B(-16.9, 3.9, -10.05, -11.5, 10.1, -9.7, C["parch"])
    for (u0, y0, u1, y1) in ((-17.1, 10.0, -11.3, 10.4), (-17.1, 3.6, -11.3, 4.0)):
        B(u0, y0, -10.2, u1, y1, -9.6, C["wood"])
    for uu in (-17.1, -11.7):
        B(uu, 4.0, -10.2, uu + 0.4, 10.0, -9.6, C["wood"])
    info["labels"]["SellBoard"] = {"center": [-14.2, 8.15, -10.1], "size": [4.9, 3.3], "text": "SELL MONSTERS HERE →"}
    info["labels"]["SellBoardSmall"] = {"center": [-14.2, 5.25, -10.1], "size": [4.9, 2.1], "text": "MONSTER = COINS"}
    # ящики слева спереди
    for (u0, y0, z0, s) in ((-10.4, 0.55, -9.6, 3.2), (-10.0, 3.75, -9.2, 2.6), (-14.6, 0.55, -8.4, 2.8)):
        B(u0, y0, z0, u0 + s, y0 + s, z0 + s, C["wood"], var=0.05)
        for (a0, b0, a1, b1) in ((0, 0, 0.3, s), (s - 0.3, 0, s, s), (0, 0, s, 0.3), (0, s - 0.3, s, s)):
            B(u0 + a0, y0 + b0, z0 - 0.12, u0 + a1, y0 + b1, z0, C["woodD"], check=False)
        body.obox(u0 + s / 2, y0 + s / 2, z0 - 0.06, 0.3, s * 1.25, 0.12, (0, 0, 45), C["woodD"])
    # мешки с монетами
    bag(body, gold, -15.4, -12.6, 0.5, 1.5)
    bag(body, gold, 8.9, -3.4, 0.55, 1.2)
    bag(body, gold, 14.0, 2.8, 0.5, 1.6)
    # подставка с бархатной подушкой и табличкой «+ COINS»
    for du in (3.3, 7.4):
        for dz in (-11.4, -8.7):
            B(du, 0.55, dz, du + 0.4, 2.7, dz + 0.4, C["woodD"])
    B(3.0, 2.7, -11.7, 8.0, 3.1, -8.3, C["wood"])
    body.box(3.3, 3.1, -11.4, 7.7, 3.75, -8.6, C["velvet"])
    for du in (3.25, 7.75):
        for dz in (-11.45, -8.55):
            gold.octa(du, 3.5, dz, 0.18, 0.28, 0.18, C["white"])
    B(3.5, 3.75, -8.55, 7.5, 5.5, -8.25, C["sign"])
    for (u0, y0, u1, y1) in ((3.35, 5.45, 7.65, 5.7), (3.35, 3.65, 7.65, 3.85)):
        gold.box(u0, y0, -8.65, u1, y1, -8.2, C["white"], check=False)
    info["labels"]["SellCushion"] = {"center": [5.5, 4.65, -8.7], "size": [3.8, 1.5], "text": "+ COINS"}
    # сундук с золотом справа
    B(11.8, 0.55, -5.5, 16.4, 3.0, -1.5, C["woodD"])
    for uu in (12.4, 15.5):
        gold.box(uu, 0.6, -5.65, uu + 0.5, 3.1, -1.35, C["white"], check=False)
    gold.box(13.7, 1.8, -5.75, 14.5, 2.7, -5.5, C["white"], check=False)
    body.obox(14.1, 4.95, -0.8, 4.6, 0.8, 4.0, (100, 0, 0), C["woodD"])
    for uu in (12.65, 15.75):
        gold.obox(uu, 4.95, -0.85, 0.5, 0.9, 4.1, (100, 0, 0), C["white"])
    for i in range(14):
        coin(gold, 12.3 + rnd(i) * 3.6, 2.95 + rnd(i * 3) * 0.6, -5.0 + rnd(i * 7) * 3.0, 0.4, 0.14)
    gold.prism(14.1, -3.5, 2.9, 3.55, 1.9, C["white"], n=10, r1=1.2)
    for i in range(10):
        coin(gold, 10.5 + rnd(i * 11) * 6.0, 0.62, -8.0 + rnd(i * 13) * 5.5, 0.4, 0.1)
    # железный сундучок спереди справа
    B(8.6, 0.55, -13.6, 11.8, 2.4, -11.2, C["iron"])
    B(8.5, 2.4, -13.7, 11.9, 3.0, -11.1, C["iron"])
    for uu in (9.2, 11.0):
        B(uu, 0.55, -13.75, uu + 0.3, 3.05, -11.05, C["ironD"], check=False)
    B(10.0, 1.6, -13.8, 10.4, 2.3, -13.6, C["ironD"], check=False)
    # жёлоб для монет и табличка с монетами на правой стене (снаружи)
    B(11.85, 4.2, -1.5, 13.4, 4.5, 2.5, C["iron"])
    B(11.85, 4.5, -1.5, 13.4, 6.6, -1.2, C["iron"], check=False)
    B(11.85, 4.5, 2.2, 13.4, 6.6, 2.5, C["iron"], check=False)
    body.obox(12.7, 6.9, 0.5, 1.7, 0.3, 4.4, (0, 0, 25), C["iron"])
    B(11.85, 4.5, -1.2, 12.4, 6.6, 2.2, C["ironD"], shade=False, check=False)
    for i in range(4):
        coin(gold, 12.6 + rnd(i) * 0.5, 4.5, -0.8 + i * 0.75, 0.36, 0.12)
    B(11.85, 8.0, 4.0, 12.15, 10.6, 8.6, C["wood"])
    for i in range(3):
        gold.prism(12.25, 4.9 + i * 1.4, 8.8, 9.8, 0.5, C["white"], n=10, rot=(0, 0, 90), pivot=(12.25, 9.3, 4.9 + i * 1.4))
    grass_tufts(body, [(-16.4, -15.4), (-13.0, 14.6), (15.8, 14.9), (16.3, -6.0), (-16.5, 4.0), (12.0, -15.5), (-4.0, 15.6)])
    info["collide"] += [
        [-11.6, 0, -6.4, 11.6, 12.6, 11.6, "house"],
        [-9.0, 0, -5.0, 7.5, 4.9, -1.8, "counter"],
        [11.8, 0, -5.5, 16.4, 3.0, -1.5, "chest"],
        [-14.6, 0, -9.6, -7.2, 3.75, -5.6, "crates"],
        [3.0, 0, -11.7, 8.0, 3.75, -8.3, "stand"],
        [8.5, 0, -13.7, 11.9, 3.0, -11.1, "ironchest"],
        [-17.1, 0, -10.2, -11.3, 10.4, -9.1, "board"],
        [-17.2, 0, -16.2, 17.2, 0.6, 16.2, "base"],
    ]


# ---------------------------------------------------------------- «Аура» --------------------------------------
PERSON = [".#.", "###", ".#.", "#.#"]


def build_aura(meshes, info):
    body, gold, rune = meshes["AuraBody"], meshes["AuraGold"], meshes["AuraRune"]
    cv, cc = meshes["AuraCrystalV"], meshes["AuraCrystalC"]
    fv, fo, glow = meshes["AuraFireV"], meshes["AuraFireO"], meshes["AuraGlow"]
    B = body.box
    # каменная площадка из плит, ступень вверх под лавкой
    B(-16.5, 0, -15, 16.5, 0.55, 14, C["groutA"])
    k = 0
    for iz in range(11):
        for iu in range(12):
            u0, z0 = -16.4 + iu * 2.74, -14.9 + iz * 2.62
            k += 1
            top = 0.66 + rnd(k + 300) * 0.07
            B(u0 + 0.08, 0.45, z0 + 0.08, u0 + 2.66, top, min(z0 + 2.54, 13.9),
              C[("slab", "slab2", "slab3")[int(rnd(k * 5 + 1) * 3)]], var=0.04)
    B(-13.2, 0.55, -7.5, 13.2, 1.3, 13.4, C["plat"])
    B(-13.2, 0.55, -8.7, 13.2, 0.95, -7.5, C["platL"])
    for i in range(10):
        for j in range(8):
            u0, z0 = -13.1 + i * 2.62, -7.4 + j * 2.6
            top = 1.38 + rnd(i * 17 + j) * 0.06
            B(u0 + 0.06, 1.2, z0 + 0.06, u0 + 2.56, top, min(z0 + 2.54, 13.3),
              C[("slab2", "slab3", "slab")[(i + j) % 3]], var=0.04)
    # светящиеся руны на полу
    for (cu, cz, r) in ((-7.0, -11.6, 2.6), (7.6, -12.0, 2.2), (0.0, -11.2, 4.6)):
        rune.flat_ring(cu, 0.74, cz, r, 0.22, 0.08, C["white"], n=int(r * 14))
    for i in range(10):
        a = 2 * math.pi * i / 10
        rune.obox(math.cos(a) * 3.6, 0.78, -11.2 + math.sin(a) * 3.6, 0.5, 0.08, 0.18, (0, math.degrees(a), 0), C["white"])
    # столбы: дерево, каменные блоки с камнями-самоцветами, золотые капители
    for su in (-10.5, 10.5):
        for zc in (-5.0, 10.5):
            B(su - 1.3, 1.3, zc - 1.3, su + 1.3, 12.4, zc + 1.3, C["pillar"])
            for gu in (-1.3, 1.3):
                body.box(su + gu - 0.12, 4.2, zc - 1.42, su + gu + 0.12, 8.6, zc - 1.3, C["pillarD"], check=False)
            B(su - 1.5, 1.3, zc - 1.5, su + 1.5, 4.2, zc + 1.5, C["pstone"], var=0.04)
            B(su - 1.5, 8.6, zc - 1.5, su + 1.5, 10.6, zc + 1.5, C["pstoneD"], var=0.04)
            gold.box(su - 1.65, 10.6, zc - 1.65, su + 1.65, 11.3, zc + 1.65, C["white"])
            gold.box(su - 1.45, 4.2, zc - 1.45, su + 1.45, 4.45, zc + 1.45, C["white"], check=False)
            if zc < 0:
                cc.octa(su, 2.75, zc - 1.65, 0.55, 0.75, 0.25, C["white"])
                cv.octa(su, 9.6, zc - 1.65, 0.5, 0.65, 0.22, C["white"])
    # перекрытие и ступенчатая арка крыши тёмного камня; золотая кайма по фасаду; руны на ступенях
    B(-13.6, 12.4, -7.4, 13.6, 13.6, 13.0, C["archD"])
    steps = [(13.6, 15.0, 12.6), (15.0, 16.3, 11.3), (16.3, 17.4, 9.7), (17.4, 18.3, 7.5), (18.3, 18.9, 4.6)]
    prev = 13.6
    for n_, (y0, y1, half) in enumerate(steps):
        B(-half, y0, -7.6, half, y1, 13.2, C["arch"], var=0.03)
        # черепица на открытом верху ступени (полоса от половины следующей до своей)
        nxt = steps[n_ + 1][2] if n_ + 1 < len(steps) else 0
        for side in (-1, 1):
            a0, a1 = (nxt, half) if side > 0 else (-half, -nxt)
            for j in range(8):
                z0 = -7.5 + j * 2.6
                B(a0 + 0.05, y1, z0 + 0.1, a1 - 0.05, y1 + 0.22, min(z0 + 2.45, 13.1),
                  C["archL" if (j + n_) % 2 else "arch"], var=0.04, check=False)
            gu0, gu1 = (half - 0.45, half) if side > 0 else (-half, -half + 0.45)
            gold.box(gu0, y0, -7.85, gu1, y1 + 0.22, -7.45, C["white"], check=False)
            ga0, ga1 = (nxt, half) if side > 0 else (-half, -nxt)
            gold.box(ga0, y1 - 0.3, -7.86, ga1, y1 + 0.22, -7.46, C["white"], check=False)
            # руны на вертикальных гранях ступени (сбоку)
            for j in range(4):
                z = -5.5 + j * 4.6
                for p in range(3):
                    if rnd(n_ * 13 + j * 3 + p + (side + 1) * 50) < 0.6:
                        yy = y0 + 0.25 + p * 0.33
                        uu = half if side > 0 else -half
                        rune.box(uu - 0.0 if side > 0 else uu - 0.12, yy, z + p * 0.3, uu + 0.12 if side > 0 else uu, yy + 0.2,
                                 z + p * 0.3 + 0.55, C["white"], check=False)
        prev = half
    for side in (-1, 1):  # золотые угловые блоки с «меандром»
        gold.box(side * 12.9 - 0.9, 12.2, -8.1, side * 12.9 + 0.9, 14.2, -6.9, C["white"])
        body.box(side * 12.9 - 0.45, 12.7, -8.2, side * 12.9 + 0.45, 13.7, -8.1, C["archD"], check=False)
    # руны на фасаде перемычки
    for i in range(9):
        uu = -11.5 + i * 2.9
        rune.box(uu, 12.75, -7.55, uu + 0.9, 13.0, -7.4, C["white"], check=False)
        rune.box(uu + 0.3, 13.05, -7.55, uu + 0.55, 13.35, -7.4, C["white"], check=False)
    # задняя стена с панелями и полками (книги, склянки)
    B(-9.2, 1.3, 11.6, 9.2, 12.4, 12.6, C["panel"])
    for i in range(9):
        uu = -8.8 + i * 2.0
        B(uu, 1.3, 11.4, uu + 0.25, 12.4, 11.6, C["panelD"], check=False)
    for (u0, u1) in ((-8.6, -2.2), (2.2, 8.6)):
        for y in (5.4, 8.4):
            B(u0, y, 10.0, u1, y + 0.3, 11.4, C["panelD"])
            if u0 < 0:
                for i in range(9):
                    h = 1.2 + rnd(i + y) * 0.7
                    B(u0 + 0.2 + i * 0.68, y + 0.3, 10.3, u0 + 0.78 + i * 0.68, y + 0.3 + h, 11.1,
                      C[("bk1", "bk2", "bk3", "bk4", "bk5")[i % 5]], check=False)
            else:
                for i in range(5):
                    uu = u0 + 0.8 + i * 1.25
                    body.prism(uu, 10.7, y + 0.3, y + 1.2, 0.38, C[("bottle1", "bottle2", "bottle3")[i % 3]], n=8, r1=0.25)
                    body.prism(uu, 10.7, y + 1.2, y + 1.45, 0.15, C["cork"], n=6)
    # прилавок: фиолетовый, золотая кайма, самоцветы и шевроны
    B(-7.5, 1.3, -5.2, 7.5, 4.6, -2.4, C["counter"])
    for (u0, u1) in ((-7.1, -2.7), (-2.3, 2.3), (2.7, 7.1)):
        B(u0, 1.8, -5.32, u1, 4.1, -5.2, C["counterD"], check=False)
    for (u0, y0, u1, y1) in ((-7.6, 4.1, 7.6, 4.45), (-7.6, 1.3, 7.6, 1.65)):
        gold.box(u0, y0, -5.42, u1, y1, -5.15, C["white"], check=False)
    for uu in (-7.6, -2.65, 2.3, 7.25):
        gold.box(uu, 1.3, -5.42, uu + 0.35, 4.45, -5.15, C["white"], check=False)
    cc.octa(0, 2.95, -5.42, 0.8, 0.95, 0.2, C["white"])
    for uu in (-4.9, 4.9):
        for k2, dy in enumerate((-0.45, 0, 0.45)):
            du = (0.45 - abs(dy)) * (1 if uu > 0 else -1)
            rune.box(uu + du - 0.2, 2.95 + dy - 0.12, -5.45, uu + du + 0.2, 2.95 + dy + 0.12, -5.32, C["white"], check=False)
    B(-7.9, 4.6, -5.6, 7.9, 5.1, -2.0, C["top"])
    # на прилавке: свиток, зелья, ценники (пустые)
    body.box(-0.6, 5.1, -4.1, 1.8, 5.4, -3.3, C["scroll"])
    for uu in (-0.8, 2.0):
        body.prism(uu, -3.7, 5.1, 5.6, 0.32, C["scroll"], n=8, rot=(0, 0, 90), pivot=(uu, 5.35, -3.7))
    for i, (uu, zz, code) in enumerate(((-5.8, -3.4, "bottle1"), (-4.9, -4.2, "bottle2"), (5.0, -3.6, "bottle3"),
                                         (5.9, -4.3, "bottle1"))):
        body.prism(uu, zz, 5.1, 5.9, 0.38, C[code], n=8)
        body.prism(uu, zz, 5.9, 6.4, 0.16, C[code], n=6)
        body.prism(uu, zz, 6.4, 6.6, 0.2, C["cork"], n=6)
    tag_n = Euler((math.radians(-20), 0, 0), "XYZ").to_matrix() @ Vector((0, 0, -1))  # лицо ценника
    for (uu, zz) in ((-6.6, -5.0), (-3.6, -5.0)):
        body.obox(uu, 5.55, zz, 1.2, 0.8, 0.12, (-20, 0, 0), C["navyL"])
        gold.obox(uu, 5.55, zz + 0.05, 1.4, 1.0, 0.08, (-20, 0, 0), C["white"])
        # искра ауры на ценнике (D106 п.6): ромб, наполовину утоплен в лицо ценника
        rune.octa(uu, 5.55 + tag_n.y * 0.06, zz + tag_n.z * 0.06, 0.2, 0.3, 0.06, C["white"])
    # волшебник: фиолетовая мантия, шляпа звездочёта, в руке сфера
    def hat(m, u, y0, y1, z, hs, s):
        m.box(u - 1.35 * s, y1 - 0.1, z - 1.35 * s, u + 1.35 * s, y1 + 0.2 * s, z + 1.35 * s, C["hat"])
        m.box(u - 0.78 * s, y1 + 0.2 * s, z - 0.78 * s, u + 0.78 * s, y1 + 0.45 * s, z + 0.78 * s, C["goldV"], check=False)
        prev_ = (u, z)
        for i, (w_, h_, du, dz) in enumerate(((1.4, 0.8, 0, 0), (1.05, 0.75, 0.05, 0.08), (0.75, 0.7, 0.15, 0.2),
                                              (0.45, 0.55, 0.32, 0.38))):
            yb = y1 + 0.45 * s + sum(x[1] for x in ((1.4, 0.8), (1.05, 0.75), (0.75, 0.7), (0.45, 0.55))[:i]) * s
            m.box(u + du * s - w_ * s / 2, yb, z + dz * s - w_ * s / 2, u + du * s + w_ * s / 2, yb + h_ * s,
                  z + dz * s + w_ * s / 2, C["hat"], check=False)
        for (du, dy) in ((-0.35, 1.0), (0.3, 1.7), (-0.05, 2.35)):
            m.box(u + du * s - 0.14, y1 + dy * s, z - 0.75 * s, u + du * s + 0.14, y1 + dy * s + 0.28,
                  z - 0.62 * s, C["goldV"], check=False)
    wizard, wizard_head = meshes["AuraWizard"], meshes["AuraWizardHead"]
    pivot = figure(wizard, wizard_head, 0.6, -0.3, 1.3, KS, C["robe"], C["robeD"], C["robe"], hat,
                   {1: (75, 10), -1: (40, 0)})
    info["idle"] += [{"name": "AuraWizard", "kind": "body"}, {"name": "AuraWizardHead", "kind": "head", "pivot": pivot}]
    ty0, ty1, fz = 1.3 + 2 * KS, 1.3 + 4 * KS, -0.3 - KS / 2
    wizard.box(0.6 - KS, ty0 + 0.2, fz - 0.15, 0.6 + KS, ty0 + 0.5, fz, C["goldV"], check=False)
    wizard.box(0.6 - 0.15, ty0 + 0.5, fz - 0.15, 0.6 + 0.15, ty1, fz, C["goldV"], check=False)
    glow.octa(0.6 + 1.5 * KS, ty0 + 0.2, fz - 2.3 * KS, 0.8, 0.8, 0.8, C["white"])
    # вывеска «AURA SHOP» и золотая фигурка над ней
    B(2.2, 13.8, -8.7, 11.4, 18.8, -7.9, C["navy"])
    B(2.7, 14.3, -8.9, 10.9, 18.3, -8.7, C["navyL"], check=False)
    for (u0, y0, u1, y1) in ((2.0, 18.6, 11.6, 19.0), (2.0, 13.6, 11.6, 14.0)):
        gold.box(u0, y0, -9.0, u1, y1, -7.8, C["white"])
    for uu in (2.0, 11.2):
        gold.box(uu, 14.0, -9.0, uu + 0.4, 18.6, -7.8, C["white"])
    glyph(gold, PERSON, 6.8, 20.0, -8.6, -8.0, 0.45)
    info["labels"]["AuraTitle"] = {"center": [6.8, 16.3, -9.0], "size": [8.0, 3.8], "text": "AURA SHOP"}
    # постамент кристалла на коньке
    gold.box(-2.4, 18.9, 0.6, 0.2, 19.7, 3.2, C["white"])
    rune.flat_ring(-1.1, 19.7, 1.9, 1.5, 0.22, 0.2, C["white"], n=18)
    info["spin"].append({"name": "AuraGem", "at": [1.1, 23.4, 1.9], "tilt": [0, 0, 0], "spin": 0.7, "bob": 0.5})
    info["spin"].append({"name": "AuraRingA", "at": [1.1, 23.4, 1.9], "tilt": [70, 0, 0], "spin": 0.9, "bob": 0.5})
    info["spin"].append({"name": "AuraRingB", "at": [1.1, 23.4, 1.9], "tilt": [0, 0, -60], "spin": -0.7, "bob": 0.5})
    info["spin"].append({"name": "AuraOrbitA", "at": [0, 9.0, -0.5], "tilt": [3, 0, 2], "spin": 0.25, "bob": 0.3})
    info["spin"].append({"name": "AuraOrbitB", "at": [0, 20.8, 2.0], "tilt": [-3, 0, -3], "spin": -0.2, "bob": 0.3})
    # кристаллы
    clusters = [(-12.6, 13.6, -6.6, 1.0), (12.0, 13.6, 11.8, 0.8), (-15.0, 0.6, -12.6, 1.4), (15.2, 0.6, -8.2, 1.1),
                (-15.2, 0.6, 9.2, 1.1), (13.0, 1.3, 11.6, 0.9), (-6.4, 0.6, -14.2, 0.7)]
    for i, (u, y, z, s) in enumerate(clusters):
        for j, (du, dz, h, r, tx, tz) in enumerate(((0, 0, 2.6, 0.6, 0, 0), (0.75, 0.3, 1.7, 0.42, 0, -24),
                                                     (-0.7, -0.2, 1.4, 0.4, 18, 22), (0.1, -0.75, 1.1, 0.35, -26, 6))):
            (cv if (i + j) % 2 == 0 else cc).crystal(u + du * s, y, z + dz * s, r * s, h * s, 0.8 * s * r / 0.6,
                                                     C["white"], tilt=(tx, 0, tz))
    # постаменты со сферами (ценники пустые)
    for (u, z, m_) in ((-14.2, -4.0, cv), (13.4, -4.4, cc), (-3.2, -12.4, cv)):
        y0 = 0.68
        B(u - 0.8, y0, z - 0.8, u + 0.8, y0 + 2.5, z + 0.8, C["pstone"], var=0.04)
        gold.box(u - 1.0, y0 + 2.5, z - 1.0, u + 1.0, y0 + 2.8, z + 1.0, C["white"])
        m_.octa(u, y0 + 3.75, z, 0.75, 0.85, 0.75, C["white"])
        gold.prism(u, z, y0 + 2.8, y0 + 3.0, 0.55, C["white"], n=10)
    # вывеска «BUY AURAS →» на столбике у левого переднего угла, повёрнута к полосе на 30° (D106 п.5)
    yaw = -30
    ax = (-math.cos(math.radians(30)), math.sin(math.radians(30)))  # ось вывески вдоль (u, z)
    nrm = (-math.sin(math.radians(30)), -math.cos(math.radians(30)))  # лицо вывески (u, z)
    bu, by, bz = -14.0, 6.6, -9.4
    body.obox(bu - nrm[0] * 0.45, 3.9, bz - nrm[1] * 0.45, 0.5, 6.5, 0.5, (0, yaw, 0), C["pillarD"])
    body.obox(bu, by, bz, 4.6, 3.8, 0.4, (0, yaw, 0), C["panel"])
    gold.obox(bu, by + 2.05, bz, 5.0, 0.3, 0.55, (0, yaw, 0), C["white"])
    gold.obox(bu, by - 2.05, bz, 5.0, 0.3, 0.55, (0, yaw, 0), C["white"])
    for k in (-1, 1):
        gold.obox(bu + ax[0] * 2.35 * k, by, bz + ax[1] * 2.35 * k, 0.3, 3.8, 0.55, (0, yaw, 0), C["white"])
    info["labels"]["AuraBuy"] = {"center": [bu + nrm[0] * 0.26, by, bz + nrm[1] * 0.26], "size": [4.2, 3.4],
                                 "text": "BUY AURAS →", "yaw": yaw}
    # чаши с огнём
    for (u, z) in ((14.6, -12.6), (-15.0, 6.6)):
        B(u - 0.7, 0.68, z - 0.7, u + 0.7, 1.7, z + 0.7, C["bowl"])
        body.prism(u, z, 1.7, 2.55, 0.9, C["bowl"], n=8, r1=1.35)
        gold.prism(u, z, 2.55, 2.75, 1.4, C["white"], n=8)
        for i, (r, h) in enumerate(((1.05, 0.9), (0.85, 0.8), (0.62, 0.8), (0.4, 0.7), (0.2, 0.5))):
            y0 = 2.7 + sum(x[1] for x in ((1.05, 0.9), (0.85, 0.8), (0.62, 0.8), (0.4, 0.7))[:i])
            fv.obox(u + (rnd(i + u) - 0.5) * 0.3, y0 + h / 2, z, r * 1.6, h, r * 1.6, (0, i * 23, 0), C["white"])
        for i, (r, h) in enumerate(((0.55, 0.7), (0.38, 0.6), (0.2, 0.5))):
            y0 = 2.8 + i * 0.65
            fo.obox(u, y0 + h / 2, z - 0.05, r * 1.6, h, r * 1.6, (0, 45 + i * 20, 0), C["white"])
        info["lights"].append({"name": "AuraFire", "at": [-u, 3.6, z], "color": "B57BFF", "range": 12, "brightness": 1.4})
    info["lights"].append({"name": "AuraGemLight", "at": [1.1, 23.0, 1.9], "color": "7FE3FF", "range": 16, "brightness": 1.2})
    info["collide"] += [
        [-16.5, 0, -15, 16.5, 0.7, 14, "base"],
        [-13.2, 0, -8.7, 13.2, 1.4, 13.4, "platform"],
        [-12.0, 0, -6.5, -9.0, 12.4, -3.5, "pillarL"],
        [9.0, 0, -6.5, 12.0, 12.4, -3.5, "pillarR"],
        [-12.0, 0, 9.0, 12.0, 12.6, 12.6, "back"],
        [-7.9, 0, -5.6, 7.9, 5.1, -2.0, "counter"],
        [-13.6, 12.4, -7.6, 13.6, 18.9, 13.2, "roof"],
        [-16.2, 0, -10.6, -11.8, 8.8, -8.2, "buysign"],
    ]


def build_spinners(items):
    gem = Mesh("AuraGem")
    gem.octa(0, 0, 0, 1.7, 2.6, 1.7, C["white"])
    gem.octa(0, 0, 0, 1.2, 0.6, 2.2, C["white"])
    items["AuraGem"] = gem
    for name, r, t in (("AuraRingA", 3.4, 0.22), ("AuraRingB", 4.1, 0.18)):
        m = Mesh(name)
        m.ring(r, t, C["white"], n=36)
        items[name] = m
    for name, r, n in (("AuraOrbitA", 19.0, 72), ("AuraOrbitB", 14.5, 54)):
        m = Mesh(name)
        for i in range(n):
            if (i // 6) % 3 == 2:
                continue  # разрывы: вихрь, а не сплошное кольцо
            a = 2 * math.pi * i / n
            seg = 2 * math.pi * r / n * 1.05
            m.obox(-r * math.cos(a), 0, r * math.sin(a), seg, 0.16, 0.34, (0, -math.degrees(a) + 90, 0), C["white"])
        items[name] = m


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    repo = argv[0] if argv else os.getcwd()
    out_dir = os.path.join(repo, "assets", "models", "shops")
    os.makedirs(out_dir, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.context.scene.collection

    names = ["SellBody", "SellRoof", "SellGold", "SellGlow", "AuraBody", "AuraGold", "AuraRune", "AuraCrystalV",
             "AuraCrystalC", "AuraFireV", "AuraFireO", "AuraGlow", "SellKeeper", "SellKeeperHead", "AuraWizard",
             "AuraWizardHead"]
    items = {k: Mesh(k) for k in names}
    sell = {"labels": {}, "lights": [], "collide": [], "spin": [], "idle": []}
    aura = {"labels": {}, "lights": [], "collide": [], "spin": [], "idle": []}
    build_sell(items, sell)
    build_aura(items, aura)
    build_spinners(items)

    total_bad = 0
    for shop, keys in (("Sell", ("SellBody", "SellRoof", "SellGold", "SellGlow", "SellKeeper", "SellKeeperHead")),
                       ("Aura", ("AuraBody", "AuraGold", "AuraRune", "AuraCrystalV", "AuraCrystalC", "AuraWizard",
                                 "AuraWizardHead"))):
        boxes = [("Земля", (-60, -1, -60, 60, 0, 60))]
        for k in keys:
            boxes += [(k, b) for b in items[k].boxes]
        total_bad += coplanar(boxes, shop)

    for shop in (sell, aura):  # таблички и столкновения писались в осях зрителя (u) — в оси игры (x = −u)
        for lab in shop["labels"].values():
            lab["center"][0] = -lab["center"][0]
            lab["center"] = [round(v, 4) for v in lab["center"]]
        shop["collide"] = [[-c[3], c[1], c[2], -c[0], c[4], c[5], c[6]] for c in shop["collide"]]
    manifest = {"meshes": {}, "Sell": sell, "Aura": aura}
    objs = []
    for name, m in items.items():
        obj, inf = m.build(coll)
        objs.append(obj)
        manifest["meshes"][name] = inf
    fbx = os.path.join(out_dir, "Shops_Kit.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="STRIP", colors_type="SRGB")
    with open(os.path.join(out_dir, "shops_kit.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    total = sum(v["tris"] for v in manifest["meshes"].values())
    print("SHOPS_KIT", len(manifest["meshes"]), "мешей,", total, "треугольников; больше всех:",
          max(manifest["meshes"].items(), key=lambda kv: kv[1]["tris"])[0],
          max(v["tris"] for v in manifest["meshes"].values()), "; видимых пар граней:", total_bad)


if __name__ == "__main__":
    main()
