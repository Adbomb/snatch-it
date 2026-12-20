"""Отделка музея Б «Двор» (D101 §8.2, v3 — места 13 × 13) мешами: по картинке владельца (камень, золотые кромки,
арки, балкон с перилами, знамёна, витражи, люстры, табличка, тематические пьедесталы).

Корпус (стены, перекрытия, колонны низа) — детали Part в игре; здесь — только отделка поверх них. Все объекты — в
одном FBX (одна загрузка Open Cloud, тип Model): неподвижная отделка в координатах музея (начало — середина фасада
на земле, x поперёк, y вверх, z вглубь, фасад смотрит в −z), повторяемые детали (люстра, пьедесталы, верх темы) —
вокруг своего начала. Габариты и центры объектов — в манифесте JSON (в игре MeshPart ставится центром габарита).

Детали встык или с выступом ≥ 0.1 — совпадающих граней нет (правило CLAUDE.md). Оттенки граней и камней — в цветах
вершин (sRGB; Roblox умножает их на Color MeshPart — в игре Color белый). Оси Blender как у floorkit: (x, y, z) →
(−x, z, y), меш встаёт в осях игры без поворота.

Запуск: blender.exe --background --factory-startup --python scripts/blender/museum_b_kit.py -- <репо>
Пишет assets/models/museum/MuseumB_Kit.fbx и assets/models/museum/museum_b_kit.json. Зависит только от Blender (bpy).
"""

import json
import math
import os
import sys

import bpy
from mathutils import Vector

# --- размеры корпуса v3 (как в болванке, D101_PLAN §8) ---
W, WI, D = 34.5, 33.1, 61.0
F, F2, TOP = 1.4, 18.8, 34.8
CX = 18.5  # колоннада двора
BZ = 44.0  # колоннада заднего корпуса низа
LZ = 40.5  # лоджия заднего корпуса верха
UX = 19.1  # лоджия боковых галерей верха
ZS = (8.4, 21.9, 35.4)
BAL = 14.5  # край балкона над двором

C = {
    "wall": "CFAE7E", "stone": "E6D2A8", "light": "EBDAB6", "plinth": "93704C", "merlon": "D8BC8C", "edge": "5D3A26",
    "gold": "FFFFFF", "wood": "7A4A2A", "woodD": "5A3420", "red": "B3262B", "redD": "861B22", "lead": "2B2A33",
    "iron": "3A3A40", "rope": "A3202A",
    "g1": "7E4BD6", "g2": "3F7FE0", "g3": "F0A43A", "g4": "3FB56B", "g5": "E0533F", "g6": "F5D451",
    "cry1": "8E5BE8", "cry2": "47C9E6", "cryD": "4A3A8C", "bas": "3B2E2E", "lava": "FF7A1A", "lava2": "FFC23A",
    "sand": "CDBB93", "terra": "A2714B", "terraD": "7E4632", "ochre": "E3B04E", "cream": "EBDAB6", "darkt": "6C4A30",
    "leaf": "4E9A3A", "leaf2": "6DBE45", "leafD": "3A7A2E", "pot": "B4643E", "velvet": "9E1E2A", "velvetD": "6E1420",
    "lamp": "FFD98A",
}


def rgb(code):
    return tuple(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))


def jit(seed, amt=0.05):
    """Детерминированный разброс оттенка камня (±amt)."""
    x = math.sin(seed * 12.9898 + 78.233) * 43758.5453
    return 1 + (x - math.floor(x) - 0.5) * 2 * amt


class Mesh:
    def __init__(self, name):
        self.name = name
        self.v, self.f, self.c = [], [], []
        self.n = 0
        self.boxes = []  # для проверки совпадающих граней

    def quad(self, pts, col):
        base = len(self.v)
        self.v.extend(pts)
        self.f.append((base, base + 1, base + 2, base + 3))
        self.c.append(col)

    def box(self, x0, y0, z0, x1, y1, z1, code, var=0.0, shade=True):
        x0, x1 = min(x0, x1), max(x0, x1)
        y0, y1 = min(y0, y1), max(y0, y1)
        z0, z1 = min(z0, z1), max(z0, z1)
        self.boxes.append((x0, y0, z0, x1, y1, z1))
        self.n += 1
        k = jit(self.n + len(self.name) * 31, var) if var else 1.0
        base = [min(1.0, t * k) for t in rgb(code)]

        def col(s):
            return tuple(min(1.0, t * (s if shade else 1.0)) for t in base)

        # грани наружу (порядок вершин — против часовой при взгляде снаружи, в осях игры)
        self.quad([(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], col(1.0))  # верх
        self.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], col(0.62))  # низ
        self.quad([(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], col(0.92))  # −z (фасад)
        self.quad([(x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, y0, z1)], col(0.8))  # +z
        self.quad([(x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0)], col(0.86))  # −x
        self.quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], col(0.86))  # +x

    def flat(self, x0, z0, x1, z1, y, code):
        """Плитка пола: одна грань вверх на высоте y (мозаика двора)."""
        self.quad([(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], rgb(code))

    def plate(self, axis, c, a0, a1, b0, b1, normal, code):
        """Тонкая пластина-квадрат (стекло витража): плоскость axis = c, видна с обеих сторон."""
        col = rgb(code)
        for sgn in (normal, -normal):
            if axis == "x":
                pts = [(c, b0, a0), (c, b1, a0), (c, b1, a1), (c, b0, a1)]
            else:
                pts = [(a0, b0, c), (a1, b0, c), (a1, b1, c), (a0, b1, c)]
            if sgn < 0:
                pts = pts[::-1]
            off = 0.0 if sgn == normal else -0.06 * normal
            pts = [(p[0] + (off if axis == "x" else 0), p[1], p[2] + (off if axis == "z" else 0)) for p in pts]
            self.quad(pts, col)

    def build(self, coll):
        me = bpy.data.meshes.new(self.name)
        verts = [Vector((-x, z, y)) for (x, y, z) in self.v]
        me.from_pydata(verts, [], self.f)
        me.update()
        col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        for poly, c in zip(me.polygons, self.c):
            for li in poly.loop_indices:
                col.data[li].color_srgb = (c[0], c[1], c[2], 1.0)
        me.color_attributes.active_color = col
        obj = bpy.data.objects.new(self.name, me)
        coll.objects.link(obj)
        xs = [p[0] for p in self.v]
        ys = [p[1] for p in self.v]
        zs = [p[2] for p in self.v]
        lo, hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))
        return obj, {
            "center": [round((lo[i] + hi[i]) / 2, 4) for i in range(3)],
            "size": [round(hi[i] - lo[i], 4) for i in range(3)],
            "tris": len(self.f) * 2,
        }


# --- помощники в плоскости стены: u — вдоль стены, y — вверх, t — толщина (наружу по normal) ---
def wall_box(m, axis, c, normal, u0, u1, y0, y1, t0, t1, code, var=0.0):
    """Коробка у стены axis = c: u — вдоль, t — от грани стены наружу (по normal)."""
    if axis == "x":
        m.box(c + normal * t0, y0, u0, c + normal * t1, y1, u1, code, var)
    else:
        m.box(u0, y0, c + normal * t0, u1, y1, c + normal * t1, code, var)


def arch(stone, gold, axis, c, half, u0, u1, ytop, ybot, step=0.7):
    """Арка в проёме u0..u1 под перекладиной ytop: заполнение пазух камнем (полосы step) и золотая кромка.
    Плоскость axis = c, толщина ±half (на 0.1 толще колонн и перемычек)."""
    r = (u1 - u0) / 2
    mid = (u0 + u1) / 2
    spring = max(ytop - r, ybot + 2.0)
    rr = ytop - spring if ytop - spring < r else r
    n = max(2, round((u1 - u0) / step))
    w = (u1 - u0) / n
    for i in range(n):
        a, b = u0 + i * w, u0 + (i + 1) * w
        um = (a + b) / 2
        dx = (um - mid) / r
        h = spring + rr * math.sqrt(max(0.0, 1 - dx * dx))
        h = min(h, ytop - 0.3)
        if axis == "x":
            stone.box(c - half, h, a, c + half, ytop, b, C["wall"], 0.03)
            gold.box(c - half - 0.1, h - 0.3, a, c + half + 0.1, h, b, C["gold"])
            stone.box(c - half - 0.05, h - 0.45, a, c + half + 0.05, h - 0.3, b, C["edge"])
        else:
            stone.box(a, h, c - half, b, ytop, c + half, C["wall"], 0.03)
            gold.box(a, h - 0.3, c - half - 0.1, b, h, c + half + 0.1, C["gold"])
            stone.box(a, h - 0.45, c - half - 0.05, b, h - 0.3, c + half + 0.05, C["edge"])


def lancet(stone, glass, lead, gold, axis, c, normal, u, y0, w, h):
    """Стрельчатое окно-витраж на грани стены axis = c (normal — наружу от стены)."""
    hw = w / 2
    # тёмная подложка (свинец) и камень обрамления
    wall_box(lead, axis, c, normal, u - hw - 0.1, u + hw + 0.1, y0 - 0.1, y0 + h + 0.1, 0.0, 0.1, C["lead"])
    wall_box(stone, axis, c, normal, u - hw - 0.45, u - hw - 0.05, y0 - 0.5, y0 + h - w * 0.55, 0.0, 0.35, C["light"], 0.03)
    wall_box(stone, axis, c, normal, u + hw + 0.05, u + hw + 0.45, y0 - 0.5, y0 + h - w * 0.55, 0.0, 0.35, C["light"], 0.03)
    wall_box(stone, axis, c, normal, u - hw - 0.6, u + hw + 0.6, y0 - 0.9, y0 - 0.5, 0.0, 0.5, C["light"], 0.03)
    # стрельчатый верх ступенями
    steps = 4
    top0 = y0 + h - w * 0.55
    for k in range(steps):
        ya = top0 + k * (w * 0.55 + 0.4) / steps
        yb = top0 + (k + 1) * (w * 0.55 + 0.4) / steps
        inset = hw * k / steps
        wall_box(stone, axis, c, normal, u - hw - 0.45 + inset, u - hw - 0.05 + inset + (hw / steps), ya, yb, 0.0, 0.35, C["light"])
        wall_box(stone, axis, c, normal, u + hw + 0.05 - inset - (hw / steps), u + hw + 0.45 - inset, ya, yb, 0.0, 0.35, C["light"])
    wall_box(gold, axis, c, normal, u - 0.3, u + 0.3, y0 + h + 0.05, y0 + h + 0.6, 0.0, 0.45, C["gold"])  # замковый камень
    # стёкла: сетка ячеек, по краю — синие, в середине — узор, наверху — роза
    cols = max(3, round(w / 0.8))
    cw = w / cols
    rows = max(4, round(h / 0.8))
    rh = h / rows
    pal = ["g1", "g3", "g4", "g6", "g5"]
    for r_ in range(rows):
        for k in range(cols):
            a, b = u - hw + k * cw + 0.06, u - hw + (k + 1) * cw - 0.06
            ya, yb = y0 + r_ * rh + 0.06, y0 + (r_ + 1) * rh - 0.06
            um = (a + b) / 2
            if yb > top0:  # обрезка по стрельчатому верху
                frac = (yb - top0) / (y0 + h - top0)
                if abs(um - u) > hw * (1 - frac) + 0.05:
                    continue
            edge = k == 0 or k == cols - 1 or r_ == 0
            code = "g2" if edge else pal[(r_ * 2 + k) % len(pal)]
            if not edge and r_ == rows - 3 and k == cols // 2:
                code = "g5"
            glass.plate(axis, c + normal * 0.2, a, b, ya, yb, normal, C[code])


def banner(cloth, gold, axis, c, normal, u, ytop, w=2.4, h=6.0):
    """Знамя: красное полотно с золотой каймой и ромбом, нижний край клином; древко-перекладина золотое."""
    hw = w / 2
    wall_box(gold, axis, c, normal, u - hw - 0.35, u + hw + 0.35, ytop, ytop + 0.3, 0.1, 0.45, C["gold"])
    wall_box(cloth, axis, c, normal, u - hw, u + hw, ytop - h + 1.0, ytop, 0.1, 0.25, C["red"])
    for k in range(4):  # клин снизу
        inset = hw * k / 4
        wall_box(cloth, axis, c, normal, u - hw + inset, u + hw - inset, ytop - h + 1.0 - (k + 1) * 0.25,
                 ytop - h + 1.0 - k * 0.25, 0.1, 0.25, C["red"])
    wall_box(gold, axis, c, normal, u - hw, u - hw + 0.2, ytop - h + 1.0, ytop, 0.25, 0.35, C["gold"])
    wall_box(gold, axis, c, normal, u + hw - 0.2, u + hw, ytop - h + 1.0, ytop, 0.25, 0.35, C["gold"])
    ym = ytop - h * 0.45
    hs = min(0.75, hw * 0.6)  # ромб-самоцвет (ступенями, без креста)
    for k, s in enumerate((0.2, 0.45, 0.7, 0.45, 0.2)):
        s = s * hs / 0.7
        wall_box(gold, axis, c, normal, u - s, u + s, ym - 0.75 + k * 0.3, ym - 0.45 + k * 0.3, 0.25, 0.35, C["gold"])


def balustrade(wood, gold, axis, c, u0, u1, y0, height=1.3, step=0.7):
    """Перила балкона вдоль оси u на линии axis = c (центр): поручень, нижний брус, балясины, столбики по концам."""
    if axis == "x":
        def B(a, b, ya, yb, t, code):
            wood_or = gold if code == C["gold"] else wood
            wood_or.box(c - t, ya, a, c + t, yb, b, code)
    else:
        def B(a, b, ya, yb, t, code):
            wood_or = gold if code == C["gold"] else wood
            wood_or.box(a, ya, c - t, b, yb, c + t, code)
    # брусья заходят в концевые столбики (концы внутри — без общих граней)
    B(u0 + 0.1, u1 - 0.1, y0, y0 + 0.25, 0.25, C["woodD"])
    B(u0 + 0.1, u1 - 0.1, y0 + height - 0.25, y0 + height, 0.3, C["wood"])
    B(u0 + 0.1, u1 - 0.1, y0 + height, y0 + height + 0.1, 0.2, C["gold"])
    n = max(2, int((u1 - u0) / step))
    for i in range(1, n):
        u = u0 + (u1 - u0) * i / n
        B(u - 0.12, u + 0.12, y0 + 0.25, y0 + height - 0.25, 0.12, C["wood"])
    for u in (u0, u1):
        a, b = (u, u + 0.5) if u == u0 else (u - 0.5, u)
        B(a, b, y0, y0 + height + 0.35, 0.35, C["woodD"])


def column_trim(stone, gold, x, z, y0, y1, r=0.5):
    """База и капитель колонны r (полу-ширина), золотое кольцо под капителью."""
    stone.box(x - r - 0.2, y0, z - r - 0.2, x + r + 0.2, y0 + 0.6, z + r + 0.2, C["light"])
    stone.box(x - r - 0.25, y1 - 0.6, z - r - 0.25, x + r + 0.25, y1, z + r + 0.25, C["light"])
    gold.box(x - r - 0.15, y1 - 0.85, z - r - 0.15, x + r + 0.15, y1 - 0.6, z + r + 0.15, C["gold"])


# крыша D112 (числа — Config/MuseumLayoutB.Roof): верх плит, плита места, края площадок крыльев и босса, места
RTOP, PAD, RX0, RX1, RZ0, RZ1, BZ0, BZ1 = 36.0, 0.6, 16.3, 39.0, -3.0, 64.0, 36.5, 71.5
PLACE_X, PLACE_Z = 27.65, (13.75, 47.25)


def rim(m, out, y0, y1, code, var=0.0):
    """Пояс снаружи по всему краю площадок (плиты — детали корпуса): вылет out, углы без общих граней."""
    for sx in (-1, 1):
        m.box(sx * RX1, y0, RZ0 - out, sx * (RX1 + out), y1, RZ1 + out, code, var)  # над проходом
        m.box(sx * RX0, y0, RZ0 - out, sx * (RX0 - out), y1, BZ0 - out, code, var)  # над двором
        m.box(sx * RX0, y0, RZ0 - out, sx * RX1, y1, RZ0, code, var)  # фасад
        m.box(sx * (RX0 + out), y0, RZ1, sx * RX1, y1, RZ1 + out, code, var)  # сзади
        m.box(sx * RX0, y0, RZ1, sx * (RX0 + out), y1, BZ1 + out, code, var)  # бока площадки босса
    m.box(-RX0, y0, BZ0 - out, RX0, y1, BZ0, code, var)
    m.box(-RX0, y0, BZ1, RX0, y1, BZ1 + out, code, var)


def bracket(rs, rg, axis, c, normal, u, reach, steps, half):
    """Кронштейн от стены axis = c под плиту (низ плиты — TOP): steps ступеней, верхняя — вылет reach."""
    for k in range(steps):
        r = reach * (1 - k / (steps + 0.35))
        y1, e = TOP - 1.8 * k, 0.06 * k  # нижние ступени чуть уже — без общих граней
        wall_box(rs, axis, c, normal, u - half + e, u + half - e, y1 - 1.3, y1, -0.3, r, C["wall"], 0.04)
        wall_box(rs, axis, c, normal, u - half + e + 0.15, u + half - e - 0.15, y1 - 1.8, y1 - 1.3, -0.3, r - 0.35, C["light"])
        wall_box(rg, axis, c, normal, u - half + e + 0.4, u + half - e - 0.4, y1 - 1.05, y1 - 0.45, r, r + 0.12, C["gold"])


def roof_pad(rs, rg, x, z, hx, hz, code):
    """Плита места: цоколь, камень, золотая рамка, цветное поле и золотой ромб; верх поля — PAD над плитой крыши."""
    y = RTOP
    rs.box(x - hx, y, z - hz, x + hx, y + 0.3, z + hz, C["plinth"], 0.02)
    a, b = hx - 0.4, hz - 0.4
    rs.box(x - a, y + 0.3, z - b, x + a, y + 0.5, z + b, C["light"], 0.02)
    f, w = 1.5, 0.45  # рамка: отступ от края камня и ширина
    for s in (-1, 1):
        rg.box(x + s * (a - f), y + 0.5, z - b + f, x + s * (a - f - w), y + 0.64, z + b - f, C["gold"])
        rg.box(x - a + f + w, y + 0.5, z + s * (b - f), x + a - f - w, y + 0.64, z + s * (b - f - w), C["gold"])
    g = f + w
    rs.box(x - a + g, y + 0.5, z - b + g, x + a - g, y + PAD, z + b - g, code, 0.02)
    n, r = 13, min(hx, hz) * 0.42  # ромб ступенями
    for k in range(n):
        t = (k + 0.5) / n * 2 - 1
        rg.box(x - r * (1 - abs(t)), y + PAD, z - r + 2 * r * k / n, x + r * (1 - abs(t)), y + PAD + 0.06,
               z - r + 2 * r * (k + 1) / n, C["gold"])


def build_roof(rs, rg):
    """Крыша (D112 п. 5–6): отделка площадок — пояса по краю, зубчики под плитой, кронштейны от стен, 4 места
    Легендарных и место босса, щиты на фасаде. Меши RoofStone и RoofGold."""
    rim(rs, 0.4, TOP + 0.1, TOP + 0.5, C["light"], 0.02)
    rim(rg, 0.28, TOP + 0.5, TOP + 0.8, C["gold"])
    rim(rs, 0.36, TOP + 0.8, RTOP + 0.12, C["merlon"], 0.02)
    # зубчики карниза под краем плит
    def teeth(axis, c, sign, u0, u1):
        n = max(1, round(abs(u1 - u0) / 2.3))
        for i in range(n):
            u = min(u0, u1) + abs(u1 - u0) * (i + 0.5) / n
            a, b = c - sign * 0.25, c - sign * 1.2
            if axis == "x":
                rs.box(a, TOP - 0.85, u - 0.55, b, TOP, u + 0.55, C["light"], 0.03)
            else:
                rs.box(u - 0.55, TOP - 0.85, a, u + 0.55, TOP, b, C["light"], 0.03)
    for sx in (-1, 1):
        teeth("x", sx * RX1, sx, RZ0, RZ1)
        teeth("x", sx * RX0, -sx, RZ0 + 1.4, BZ0 - 1.4)
        teeth("z", RZ0, -1, sx * (RX0 + 1.4), sx * (RX1 - 1.4))
        teeth("z", RZ1, 1, sx * (RX0 + 1.4), sx * (RX1 - 1.4))
        teeth("x", sx * RX0, sx, RZ1 + 1.4, BZ1)
    teeth("z", BZ0, -1, -RX0 + 1.4, RX0 - 1.4)
    teeth("z", BZ1, 1, -RX0 + 1.4, RX0 - 1.4)
    # кронштейны: над проходом, на фасаде, сзади крыльев и большие — под площадкой босса
    for sx in (-1, 1):
        for z in (2.6, 11.9, 18.5, 25.2, 32.1, 38.8, 48.2, 58.2):
            bracket(rs, rg, "x", sx * W, sx, z, 3.9, 2, 1.0)
        for x in (20.4, 31.6):
            bracket(rs, rg, "z", 0.0, -1, sx * x, 2.5, 2, 1.0)
        bracket(rs, rg, "z", D, 1, sx * 27.0, 2.5, 2, 1.0)
        for x in (4.6, 13.6):
            bracket(rs, rg, "z", D, 1, sx * x, 9.8, 4, 1.3)
    # места
    for sx in (-1, 1):
        for z in PLACE_Z:
            roof_pad(rs, rg, sx * PLACE_X, z, 11.1, 16.5, C["pot"])
    roof_pad(rs, rg, 0.0, (BZ0 + BZ1) / 2, 15.9, (BZ1 - BZ0) / 2 - 0.4, C["redD"])
    # щиты на фасаде крыльев и над двором
    for x, z in ((-PLACE_X, RZ0), (PLACE_X, RZ0), (0.0, BZ0)):
        for k, hw in enumerate((0.5, 1.1, 1.6, 1.9, 1.9, 1.9)):
            y0 = 33.0 + k * 0.6
            rg.box(x - hw, y0, z - 0.75, x + hw, y0 + 0.6, z - 0.3, C["gold"])
            if 1 <= k <= 4:
                rs.box(x - hw + 0.45, y0 + 0.02, z - 0.95, x + hw - 0.45, y0 + 0.58, z - 0.75, C["g1"])


def build_static(meshes):
    st, sa, gd, wd, cl, ld, gl, go, mo, rs, rg = (meshes[k] for k in STATIC)

    # цоколь (серый камень) по бокам и сзади
    for sx in (-1, 1):
        wall_box(st, "x", sx * W, sx, -0.0, D, 0, 2.4, 0.0, 0.35, C["plinth"], 0.04)
    wall_box(st, "z", D, 1, -W - 0.35, W + 0.35, 0, 2.4, 0.0, 0.35, C["plinth"], 0.04)
    for sx in (-1, 1):  # фасад: углы и столбы у двора
        st.box(sx * WI, 0, -0.35, sx * (W + 0.35), 2.4, 0.0, C["plinth"], 0.04)

    # карнизы: между этажами и под крышей (с золотой полосой)
    for y0, y1 in ((16.4, 17.4), (33.0, 34.0)):
        for sx in (-1, 1):
            wall_box(st, "x", sx * W, sx, 0.0 - 0.5, D + 0.5, y0, y1, 0.0, 0.5, C["stone"], 0.03)
            wall_box(st, "x", sx * W, sx, -0.55, D + 0.55, y1, y1 + 0.12, 0.0, 0.55, C["edge"])
            wall_box(gd, "x", sx * W, sx, -0.6, D + 0.6, y1 + 0.12, y1 + 0.42, 0.0, 0.6, C["gold"])
        wall_box(st, "z", D, 1, -W, W, y0, y1, 0.0, 0.5, C["stone"], 0.03)
        wall_box(st, "z", D, 1, -W, W, y1, y1 + 0.12, 0.0, 0.55, C["edge"])
        wall_box(gd, "z", D, 1, -W, W, y1 + 0.12, y1 + 0.42, 0.0, 0.6, C["gold"])
        for sx in (-1, 1):  # фасад крыльев
            st.box(sx * (CX - 0.7), y0, -0.5, sx * W, y1, 0.0, C["stone"], 0.03)
            st.box(sx * (CX - 0.7), y1, -0.55, sx * W, y1 + 0.12, 0.0, C["edge"])
            gd.box(sx * (CX - 0.7), y1 + 0.12, -0.6, sx * W, y1 + 0.42, 0.0, C["gold"])

    # угловые камни (рустовка) на четырёх углах
    for (xc, zc, nx, nz) in ((-W, 0, -1, -1), (W, 0, 1, -1), (-W, D, -1, 1), (W, D, 1, 1)):
        for k in range(12):
            y0 = 2.4 + k * 2.55
            if y0 + 2.2 > 33.0:
                break
            la, lb = (2.6, 1.4) if k % 2 == 0 else (1.4, 2.6)
            if zc == 0:
                lb = 1.3  # на фасаде угол узкий (1.4) — дальше проём арки
            # по грани x (вдоль z) и по грани z (вдоль x)
            st.box(xc, y0, zc, xc + nx * 0.25, y0 + 2.2, zc - nz * la, C["light"], 0.04)
            st.box(xc - nx * lb, y0, zc, xc, y0 + 2.2, zc + nz * 0.25, C["light"], 0.04)
            st.box(xc, y0, zc, xc + nx * 0.25, y0 + 2.2, zc + nz * 0.25, C["light"], 0.04)

    build_roof(rs, rg)

    # ворота: арка, ступенчатый фронтон, капители, открытые створки
    arch(sa, gd, "z", 0.7, 0.8, -6.0, 6.0, 17.4, F)
    for sx in (-1, 1):
        st.box(sx * 5.8, 17.4, -0.2, sx * 8.2, 18.2, 1.6, C["light"])
        gd.box(sx * 5.9, 17.1, -0.3, sx * 8.1, 17.4, 1.7, C["gold"])
        st.box(sx * 5.8, F, -0.2, sx * 8.2, F + 0.8, 1.6, C["light"])
    for k, (hw, y0) in enumerate(((10.0, 23.0), (7.5, 24.0), (5.0, 25.0), (2.5, 26.0))):
        st.box(-hw, y0, 0.0, hw, y0 + 1.0, 1.4, C["wall"], 0.03)
        gd.box(-hw - 0.1, y0 + 0.85, -0.1, hw + 0.1, y0 + 1.1, 1.5, C["gold"])
    for sx in (-1, 1):  # створки ворот открыты внутрь, вдоль боков проёма
        x0, x1 = sx * 5.45, sx * 5.95
        wd.box(x0, F, 1.6, x1, 14.6, 7.4, C["wood"])
        for yb in (3.0, 7.5, 12.0):
            ld.box(x0 - sx * 0.1, yb, 1.7, x0, yb + 0.4, 7.3, C["iron"])
        wd.box(x0, 14.6, 1.6, x1, 15.4, 4.5, C["woodD"])

    # арки фасада крыльев: низ и верх
    for sx in (-1, 1):
        a, b = sorted((sx * (CX + 0.7), sx * WI))
        arch(sa, gd, "z", 0.7, 0.8, a, b, 15.9, F)
        arch(sa, gd, "z", 0.7, 0.8, a, b, 31.9, 20.2)
    # колоннады двора (низ) и лоджии (верх)
    for sx in (-1, 1):
        for z0, z1 in ((1.4, 14.65), (15.65, 28.15), (29.15, 41.65)):
            arch(sa, gd, "x", sx * CX, 0.6, z0, z1, 17.4, F)
        for z in (15.15, 28.65, 42.15):
            column_trim(st, gd, sx * CX, z, F, 17.4)
        for z0, z1 in ((1.4, 14.65), (15.65, 28.15), (29.15, 40.0)):
            arch(sa, gd, "x", sx * UX, 0.6, z0, z1, 33.4, F2 + 1.4)
        for z in (15.15, 28.65, 40.5):
            st.box(sx * UX - 0.5, F2, z - 0.5, sx * UX + 0.5, 33.4, z + 0.5, C["light"], 0.03)
            column_trim(st, gd, sx * UX, z, F2, 33.4)
    xs = (-WI, -27.0, -13.5, 0.0, 13.5, 27.0, WI)
    for i in range(len(xs) - 1):
        a = xs[i] + (0.5 if i > 0 else 0.0)
        b = xs[i + 1] - (0.5 if i + 1 < len(xs) - 1 else 0.0)
        arch(sa, gd, "z", BZ, 0.6, a, b, 17.4, F)
    for x in xs[1:-1]:
        column_trim(st, gd, x, BZ, F, 17.4)
    ux = (-UX, -6.2, 6.2, UX)
    for i in range(3):
        arch(sa, gd, "z", LZ, 0.6, ux[i] + 0.5, ux[i + 1] - 0.5, 33.4, F2 + 1.4)
    for x in (-6.2, 6.2):
        st.box(x - 0.5, F2, LZ - 0.5, x + 0.5, 33.4, LZ + 0.5, C["light"], 0.03)
        column_trim(st, gd, x, LZ, F2, 33.4)

    # перила балкона (вместо сплошных парапетов болванки) и балкона фасада
    for sx in (-1, 1):
        balustrade(wd, gd, "x", sx * (BAL + 0.4), 1.4, 40.75, F2)
        a, b = sorted((sx * (CX + 0.7), sx * WI))
        balustrade(wd, gd, "z", 0.25, a, b, F2)
    balustrade(wd, gd, "z", 40.4, -BAL - 0.05, BAL + 0.05, F2)

    # витражи
    for sx in (-1, 1):
        for z in ZS:
            lancet(st, gl, ld, gd, "x", sx * WI, -sx, z, 22.0, 3.2, 9.0)  # внутри, верх
            lancet(st, gl, ld, gd, "x", sx * WI, -sx, z, 11.2, 2.6, 5.2)  # внутри, низ
        for z in ZS + (52.6,):
            lancet(st, go, ld, gd, "x", sx * W, sx, z, 21.5, 3.2, 9.0)  # снаружи, верх
            lancet(st, go, ld, gd, "x", sx * W, sx, z, 5.4, 2.6, 6.0)  # снаружи, низ
    for x in (-27.0, -13.5, 0.0, 13.5, 27.0):
        lancet(st, gl, ld, gd, "z", D - 1.4, -1, x, 22.0, 3.2, 9.0)
    for x in (-20.25, -6.75, 6.75, 20.25):
        lancet(st, gl, ld, gd, "z", D - 1.4, -1, x, 11.2, 2.6, 5.2)

    # знамёна
    for sx in (-1, 1):
        banner(cl, gd, "z", 0.0, -1, sx * 7.0, 15.6, 1.7, 6.0)  # у ворот, на столбах
        for z in (15.15, 28.65, 44.0):
            banner(cl, gd, "x", sx * W, sx, z, 31.0, 2.4, 7.0)
        for z in (15.15, 28.65):
            banner(cl, gd, "x", sx * WI, -sx, z, 31.5, 2.2, 6.5)
    for x in (-20.25, -6.75, 6.75, 20.25):
        banner(cl, gd, "z", D - 1.4, -1, x, 32.0, 2.2, 6.5)

    # ковёр от крыльца к главному пьедесталу
    cl.box(-2.0, F, -3.0, 2.0, F + 0.1, 13.0, C["red"])
    gd.box(-2.3, F, -3.0, -2.0, F + 0.12, 13.0, C["gold"])
    gd.box(2.0, F, -3.0, 2.3, F + 0.12, 13.0, C["gold"])
    cl.box(-2.0, 0.7, -6.0, 2.0, 0.8, -3.0, C["red"])

    # табличка: золотая рама и герб с камнем (сама доска — деталь с SurfaceGui в игре)
    for (a, b, ya, yb) in ((-9.4, 9.4, 19.2, 19.6), (-9.4, 9.4, 24.6, 25.0), (-9.4, -9.0, 19.6, 24.6), (9.0, 9.4, 19.6, 24.6)):
        gd.box(a, ya, -0.9, b, yb, -0.6, C["gold"])
    for k, hw in enumerate((0.6, 1.2, 1.6, 1.2, 0.6)):
        gd.box(-hw - 0.3, 25.0 + k * 0.6, -0.9, hw + 0.3, 25.6 + k * 0.6, -0.3, C["gold"])
        gl.box(-hw, 25.0 + k * 0.6 + 0.1, -1.05, hw, 25.5 + k * 0.6, -0.9, C["g1"])

    # мозаика двора: «роза» из 8 лепестков вокруг главного пьедестала (владелец 2026-12-11: чёткий рисунок, 3 чистых
    # цвета — терракота, крем, золото; без коричневых пикселей). Лепестки — между осями (22.5° + 45° k): так все 8
    # выходят из-под квадратной ступени на одну длину; на осях — короткие золотые лепестки, фон — крем, по краю —
    # золотое кольцо и терракотовая кайма. Плитки 1 × 1 со швом 0.06 (видно пол).
    cz = 23.0
    R_EDGE, R_GOLD, R_PETAL, R_SMALL = 17.4, 16.6, 16.0, 14.6
    for i in range(-18, 18):
        for j in range(-18, 18):
            x0, z0 = i + 0.0, cz + j
            xm, zm = x0 + 0.5, z0 + 0.5
            if abs(xm) < 10.3 and abs(zm - cz) < 10.3:
                continue  # ступень пьедестала
            if abs(xm) < 2.5 and zm < 13.3:
                continue  # ковёр
            r = math.hypot(xm, zm - cz)
            if r > R_EDGE:
                continue
            ang = math.degrees(math.atan2(zm - cz, xm)) % 360.0
            d_big = abs(((ang - 22.5) % 45.0) - 22.5)  # до оси ближайшего большого лепестка
            d_small = abs(((ang + 22.5) % 45.0) - 22.5)  # до оси ближайшего малого (на осях и диагоналях)
            big = 21.0 * min(1.0, max(0.0, (R_PETAL - r) / 4.5)) ** 0.75
            small = 11.0 * min(1.0, max(0.0, (R_SMALL - r) / 4.0)) ** 0.75
            if r > R_GOLD:
                code = "pot"
            elif r > R_PETAL:
                code = "ochre"
            elif d_big < big:
                code = "pot"
            elif d_small < small:
                code = "ochre"
            else:
                code = "cream"
            mo.flat(x0 + 0.03, z0 + 0.03, x0 + 0.97, z0 + 0.97, F + 0.04, C[code])

    # постаменты статуй (владелец 2026-12-11: статуи вдвое крупнее, с постаментом выше аватара R15): по бокам подхода
    # к воротам, на площади перед крыльцом (зазор 0.2 до крыльца), монстры смотрят на ось ворот — длиной вдоль x.
    for sx in (-1, 1):
        a, b = sorted((sx * 14.0, sx * 24.0))
        st.box(a - 0.25, 0.0, -12.85, b + 0.25, 0.35, -6.2, C["plinth"])
        st.box(a, 0.35, -12.6, b, 1.85, -6.45, C["light"], 0.03)
        gd.box(a - 0.1, 1.55, -12.7, b + 0.1, 1.8, -6.35, C["gold"])
        st.box(a - 0.2, 1.85, -12.8, b + 0.2, 2.25, -6.25, C["stone"])

    for sx in (-1, 1):
        ld.box(sx * 8.3, F + 0.8, 13.6, sx * 9.3, F + 1.4, 14.6, C["iron"])
        ld.box(sx * 8.5, F + 1.4, 13.8, sx * 9.1, F + 2.6, 14.4, C["iron"])
    # столбики с канатом вокруг ступени главного пьедестала (проход спереди)
    posts = [(-9.6, 13.4), (-9.6, 23.0), (-9.6, 32.6), (0.0, 32.6), (9.6, 32.6), (9.6, 23.0), (9.6, 13.4), (-4.5, 13.4), (4.5, 13.4)]
    for (x, z) in posts:
        gd.box(x - 0.2, F + 0.8, z - 0.2, x + 0.2, F + 2.6, z + 0.2, C["gold"])
        gd.box(x - 0.3, F + 2.6, z - 0.3, x + 0.3, F + 2.9, z + 0.3, C["gold"])
    ropes = [((-9.6, 13.4), (-9.6, 23.0)), ((-9.6, 23.0), (-9.6, 32.6)), ((-9.6, 32.6), (0, 32.6)), ((0, 32.6), (9.6, 32.6)),
             ((9.6, 32.6), (9.6, 23.0)), ((9.6, 23.0), (9.6, 13.4)), ((-9.6, 13.4), (-4.5, 13.4)), ((4.5, 13.4), (9.6, 13.4))]
    for (a, b) in ropes:
        x0, x1 = sorted((a[0], b[0]))
        z0, z1 = sorted((a[1], b[1]))
        cl.box(x0 - 0.08 + (0.2 if x0 != x1 else 0), F + 2.2, z0 - 0.08 + (0.2 if z0 != z1 else 0),
               x1 + 0.08 - (0.2 if x0 != x1 else 0), F + 2.36, z1 + 0.08 - (0.2 if z0 != z1 else 0), C["rope"])


def build_chandelier(gold, glass):
    """Люстра: точка подвеса — начало (0, 0, 0), висит вниз на 4.2."""
    for k in range(5):
        gold.box(-0.12, -0.45 * (k + 1), -0.12, 0.12, -0.45 * k - 0.05, 0.12, C["gold"])
    gold.box(-0.3, -2.6, -0.3, 0.3, -2.25, 0.3, C["gold"])
    for ring_r, y in ((1.8, -3.0), (1.1, -2.5)):
        for i in range(8):
            a0 = 2 * math.pi * i / 8
            x, z = ring_r * math.cos(a0), ring_r * math.sin(a0)
            e = 0.03 * (i % 2)  # соседние звенья кольца разной высоты — без общих граней
            gold.box(x - 0.45, y - 0.15 - e, z - 0.45, x + 0.45, y + 0.15 + e, z + 0.45, C["gold"])
            if ring_r > 1.5:
                gold.box(x - 0.12, y + 0.15, z - 0.12, x + 0.12, y + 0.7, z + 0.12, C["light"])  # свеча
                glass.box(x - 0.08, y + 0.7, z - 0.08, x + 0.08, y + 0.95, z + 0.08, C["g6"])
                glass.box(x - 0.1, y - 0.75, z - 0.1, x + 0.1, y - 0.2, z + 0.1, C["cry2"])
    gold.box(-1.3, -2.75, -0.1, 1.3, -2.6, 0.1, C["gold"])  # крестовина
    gold.box(-0.12, -2.78, -1.3, 0.12, -2.57, 1.3, C["gold"])
    glass.box(-0.35, -4.2, -0.35, 0.35, -3.2, 0.35, C["cry2"])


LECT = 0.75  # отступ пюпитра от лица постамента
PED = {"Common": (5.0, 1.2), "Rare": (6.5, 1.8), "Epic": (11.0, 2.4), "Legendary": (11.0, 3.0)}


def build_pedestal(stone, gold, rarity):
    """Пьедестал места: низ на y = 0, центр по x и z = 0, лицо к −z. Золото растёт с редкостью."""
    w, h = PED[rarity]
    hw = w / 2
    stone.box(-hw - 0.3, 0, -hw - 0.3, hw + 0.3, 0.35, hw + 0.3, C["plinth"], 0.03)
    stone.box(-hw, 0.35, -hw, hw, h - 0.3, hw, C["light"], 0.02)
    stone.box(-hw - 0.2, h - 0.3, -hw - 0.2, hw + 0.2, h, hw + 0.2, C["stone"], 0.02)
    # пюпитр под табличку (сама табличка с именем — деталь в игре, наклон 35° на верхе пюпитра)
    zc = -(hw + LECT)
    stone.box(-0.6, 0, zc - 0.35, 0.6, 0.2, zc + 0.35, C["plinth"])
    stone.box(-0.22, 0.2, zc - 0.18, 0.22, 1.25, zc + 0.18, C["light"])
    stone.box(-0.7, 1.25, zc - 0.28, 0.7, 1.4, zc + 0.28, C["stone"])
    if rarity == "Common":
        stone.box(-hw - 0.1, h - 0.5, -hw - 0.1, hw + 0.1, h - 0.3, hw + 0.1, C["plinth"])
        return
    gold.box(-hw - 0.1, h - 0.5, -hw - 0.1, hw + 0.1, h - 0.3, hw + 0.1, C["gold"])
    if rarity in ("Epic", "Legendary"):
        for sx in (-1, 1):
            for sz in (-1, 1):
                gold.box(sx * hw - 0.35, 0.35, sz * hw - 0.35, sx * hw + 0.35, h - 0.5, sz * hw + 0.35, C["gold"])
    if rarity == "Legendary":
        gold.box(-hw - 0.4, 0.35, -hw - 0.4, hw + 0.4, 0.55, hw + 0.4, C["gold"])


def build_top(m, theme, rarity, hw=None, s=None, gold=None):
    """Верх темы (слой 0.2 на крышке пьедестала, y от 0): кристаллы, лавовые камни или (пустой главный) бархат."""
    if hw is None:
        hw = PED[rarity][0] / 2 + 0.2
        s = {"Common": 0.55, "Rare": 0.7, "Epic": 0.85, "Legendary": 1.0}[rarity]
    if theme == "Velvet":
        m.box(-hw, 0, -hw, hw, 0.2, hw, C["velvetD"])
        m.box(-hw + 0.7, 0.2, -hw + 0.7, hw - 0.7, 0.6, hw - 0.7, C["velvet"], 0.02)
        m.box(-hw + 1.5, 0.6, -hw + 1.5, hw - 1.5, 0.75, hw - 1.5, C["velvet"], 0.02)
        for sx in (-1, 1):  # золотой шнур по краю подушки и кисти по углам
            a, b = sorted((sx * (hw - 0.7), sx * (hw - 0.45)))
            gold.box(a, 0.2, -hw + 0.45, b, 0.45, hw - 0.45, C["gold"])
            a, b = sorted((sx * (hw - 0.7), sx * (hw - 0.45)))
            gold.box(-hw + 0.7, 0.2, a, hw - 0.7, 0.45, b, C["gold"])
            for sz in (-1, 1):
                gold.box(sx * (hw - 0.3) - 0.3, 0.2, sz * (hw - 0.3) - 0.3, sx * (hw - 0.3) + 0.3, 1.0, sz * (hw - 0.3) + 0.3, C["gold"])
        return
    if theme == "Crystal":
        m.box(-hw, 0, -hw, hw, 0.2, hw, C["cryD"], 0.05)
        for sx in (-1, 1):
            for sz in (-1, 1):
                x, z = sx * (hw - 0.6 * s), sz * (hw - 0.6 * s)
                for j, (dx, dz, hh, code) in enumerate(((0, 0, 2.2, "cry1"), (0.45, -0.2, 1.4, "cry2"), (-0.3, 0.4, 1.1, "cry1"))):
                    hh *= s
                    q = 0.22 * s
                    m.box(x + dx * s - q, 0.2, z + dz * s - q, x + dx * s + q, 0.2 + hh, z + dz * s + q, C[code])
                    m.box(x + dx * s - q * 0.5, 0.2 + hh, z + dz * s - q * 0.5, x + dx * s + q * 0.5, 0.2 + hh + 0.35 * s,
                          z + dz * s + q * 0.5, C[code])
    else:
        m.box(-hw, 0, -hw, hw, 0.2, hw, C["bas"], 0.06)
        for i in range(-2, 3):  # трещины лавы
            m.box(i * hw / 3 - 0.08, 0.2, -hw + 0.4, i * hw / 3 + 0.08, 0.24, hw - 0.4, C["lava"])
        for sx in (-1, 1):
            for sz in (-1, 1):
                x, z = sx * (hw - 0.7 * s), sz * (hw - 0.7 * s)
                m.box(x - 0.6 * s, 0.2, z - 0.5 * s, x + 0.5 * s, 0.2 + 0.9 * s, z + 0.6 * s, C["bas"], 0.06)
                m.box(x - 0.3 * s, 0.2 + 0.9 * s, z - 0.25 * s, x + 0.25 * s, 0.2 + 1.5 * s, z + 0.3 * s, C["lava2"])


def build_central(stone, gold):
    """Главный пьедестал двора 14 × 14 × 3 (низ y = 0, центр 0): камень, золотые пилястры, табличка спереди."""
    hw, h = 7.0, 3.0
    stone.box(-hw - 0.4, 0, -hw - 0.4, hw + 0.4, 0.45, hw + 0.4, C["plinth"], 0.03)
    stone.box(-hw, 0.45, -hw, hw, h - 0.4, hw, C["light"], 0.02)
    stone.box(-hw - 0.3, h - 0.4, -hw - 0.3, hw + 0.3, h, hw + 0.3, C["stone"], 0.02)
    gold.box(-hw - 0.15, h - 0.65, -hw - 0.15, hw + 0.15, h - 0.4, hw + 0.15, C["gold"])
    gold.box(-hw - 0.55, 0.45, -hw - 0.55, hw + 0.55, 0.7, hw + 0.55, C["gold"])
    for sx in (-1, 1):
        for sz in (-1, 1):
            gold.box(sx * hw - 0.5, 0.7, sz * hw - 0.5, sx * hw + 0.5, h - 0.65, sz * hw + 0.5, C["gold"])
    gold.box(-2.0, 0.9, -hw - 0.2, 2.0, 2.0, -hw, C["gold"])  # табличка


def coplanar(boxes, tag, shell=()):
    """Видимые пары совпадающих граней (как World/FaceCheck): грани в одной плоскости, смотрят в одну сторону,
    перекрываются по площади, а точка перед общим куском не закрыта третьим бруском. boxes — [(имя, x0..z1)]."""
    allb = list(boxes) + [("Корпус", b) for b in shell]
    faces = {}
    for i, (nm, b) in enumerate(allb):
        for ax in range(3):
            for d, c in ((-1, b[ax]), (1, b[ax + 3])):
                faces.setdefault((ax, d, round(c, 3)), []).append(i)
    cell = 4.0
    grid = {}
    for i, (nm, b) in enumerate(allb):
        for gx in range(int(math.floor(b[0] / cell)), int(math.floor(b[3] / cell)) + 1):
            for gy in range(int(math.floor(b[1] / cell)), int(math.floor(b[4] / cell)) + 1):
                for gz in range(int(math.floor(b[2] / cell)), int(math.floor(b[5] / cell)) + 1):
                    grid.setdefault((gx, gy, gz), []).append(i)

    def inside(p, skip):
        for i in grid.get(tuple(int(math.floor(p[k] / cell)) for k in range(3)), ()):
            if i in skip:
                continue
            b = allb[i][1]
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
                A, B = allb[ids[a]][1], allb[ids[b_]][1]
                if allb[ids[a]][0] == "Корпус" and allb[ids[b_]][0] == "Корпус":
                    continue
                u0, u1 = max(A[u], B[u]), min(A[u + 3], B[u + 3])
                v0, v1 = max(A[v], B[v]), min(A[v + 3], B[v + 3])
                if u1 - u0 < 0.02 or v1 - v0 < 0.02:
                    continue
                vis = False
                for fu in (0.2, 0.5, 0.8):
                    for fv in (0.2, 0.5, 0.8):
                        p = [0.0, 0.0, 0.0]
                        p[ax] = c + d * 0.03
                        p[u] = u0 + (u1 - u0) * fu
                        p[v] = v0 + (v1 - v0) * fv
                        if not inside(p, (ids[a], ids[b_])):
                            vis = True
                bad.append((vis, allb[ids[a]][0], allb[ids[b_]][0], ax, d, round(c, 2), (round(u0, 2), round(v0, 2))))
    vis = [x for x in bad if x[0]]
    print("FACES", tag, "видимых пар:", len(vis), "скрытых:", len(bad) - len(vis))
    groups = {}
    for x in vis:
        k = (x[1], x[2], x[3], x[4], x[5])
        groups.setdefault(k, []).append(x[6])
    for k, v in list(groups.items())[:40]:
        print("  ", k, len(v), v[:2])
    return len(vis)


STATIC = ("Stone", "StoneArches", "Gold", "Wood", "Cloth", "Lead", "Glass", "GlassOut", "Mosaic", "RoofStone", "RoofGold")


def build_planter(m):
    """Кадка с кустом (низ y = 0, центр 0): терракота, кремовый обод, куст из зелёных блоков."""
    m.box(-1.2, 0, -1.2, 1.2, 1.3, 1.2, C["pot"], 0.03)
    m.box(-1.4, 1.3, -1.4, 1.4, 1.6, 1.4, C["cream"])
    m.box(-1.35, 0, -1.35, 1.35, 0.25, 1.35, C["darkt"])
    m.box(-1.15, 1.6, -1.15, 1.15, 3.0, 1.15, C["leaf"], 0.06)
    m.box(-0.85, 3.0, -0.85, 0.75, 3.9, 0.8, C["leaf2"], 0.06)
    for (x, z, y1, code) in ((-1.3, 0.25, 2.6, "leafD"), (1.32, -0.3, 2.4, "leaf2"), (0.2, -1.28, 2.7, "leafD"), (-0.25, 1.3, 2.5, "leaf2")):
        m.box(x - 0.45, 1.75, z - 0.45, x + 0.45, y1, z + 0.45, C[code], 0.05)


def build_bench(m):
    """Скамейка вдоль x (длина 4.2), сиденье на 1.05, спинка у +z; низ y = 0, центр 0."""
    for x in (-1.7, 1.7):
        m.box(x - 0.18, 0, -0.55, x + 0.18, 0.85, 0.55, C["iron"])
        m.box(x - 0.15, 1.1, 0.45, x + 0.15, 2.25, 0.7, C["iron"])
    m.box(-2.1, 0.85, -0.6, 2.1, 1.1, 0.6, C["wood"], 0.03)
    m.box(-2.1, 1.45, 0.5, 2.1, 1.75, 0.65, C["wood"], 0.03)
    m.box(-2.1, 1.9, 0.5, 2.1, 2.2, 0.65, C["woodD"])


def build_lantern(m):
    """Фонарь (низ y = 0): чугунный столб, жёлтый фонарь (свет — PointLight в игре на 3.9), золотая шапка."""
    m.box(-0.45, 0, -0.45, 0.45, 0.35, 0.45, C["iron"])
    m.box(-0.15, 0.35, -0.15, 0.15, 3.35, 0.15, C["iron"])
    m.box(-0.35, 3.25, -0.35, 0.35, 3.4, 0.35, C["iron"])
    m.box(-0.32, 3.4, -0.32, 0.32, 4.3, 0.32, C["lamp"])
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(sx * 0.36 - 0.06, 3.4, sz * 0.36 - 0.06, sx * 0.36 + 0.06, 4.3, sz * 0.36 + 0.06, C["iron"])
    m.box(-0.45, 4.3, -0.45, 0.45, 4.45, 0.45, C["iron"])
    m.box(-0.28, 4.45, -0.28, 0.28, 4.7, 0.28, C["iron"])


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    repo = argv[0] if argv else os.getcwd()
    out_dir = os.path.join(repo, "assets", "models", "museum")
    os.makedirs(out_dir, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    coll = bpy.context.scene.collection

    static = {k: Mesh(k) for k in STATIC}
    build_static(static)
    items = dict(static)
    cg, cgl = Mesh("ChandGold"), Mesh("ChandGlass")
    build_chandelier(cg, cgl)
    items.update({"ChandGold": cg, "ChandGlass": cgl})
    for r in PED:
        s, g = Mesh("Ped" + r), Mesh("Ped" + r + "Gold")
        build_pedestal(s, g, r)
        items[s.name] = s
        if g.v:
            items[g.name] = g
        for theme in ("Crystal", "Fire"):
            t = Mesh("Top" + theme + r)
            build_top(t, theme, r)
            items[t.name] = t
    cs, cgd = Mesh("CentralStone"), Mesh("CentralGold")
    build_central(cs, cgd)
    items.update({"CentralStone": cs, "CentralGold": cgd})
    for theme in ("Crystal", "Fire", "Velvet"):  # верх главного пьедестала: по монстру, пустой — бархат
        t = Mesh("TopCentral" + theme)
        tg = Mesh("TopCentral" + theme + "Gold")
        build_top(t, theme, "Legendary", hw=7.3, s=1.25, gold=tg)
        items[t.name] = t
        if tg.v:
            items[tg.name] = tg
    for name, fn in (("Planter", build_planter), ("Bench", build_bench), ("Lantern", build_lantern)):
        m = Mesh(name)
        fn(m)
        items[name] = m

    shell = []
    sp = os.path.join(out_dir, "museum_b_shell.json")
    if os.path.exists(sp):
        with open(sp, encoding="utf-8") as f:
            shell = [tuple(b) for b in json.load(f)] + [(-300, -1, -300, 300, 0, 300)]  # и земля
    coplanar([(k, b) for k in STATIC for b in static[k].boxes], "отделка+корпус", shell)
    for name, m in items.items():
        if name not in STATIC and m.boxes:
            # окружение: пол под деталью и парный меш (камень под золотом, бархат под шнуром)
            ctx = [("Пол", (-20, -1, -20, 20, 0, 20))]
            for other in (name[:-4] if name.endswith("Gold") else None,):
                if other in items:
                    ctx += [(other, b) for b in items[other].boxes]
            coplanar([(name, b) for b in m.boxes] + ctx, name)

    manifest, objs = {}, []
    for name, m in items.items():
        obj, info = m.build(coll)
        objs.append(obj)
        manifest[name] = info
    fbx = os.path.join(out_dir, "MuseumB_Kit.fbx")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=fbx, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="STRIP", colors_type="SRGB")
    with open(os.path.join(out_dir, "museum_b_kit.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    total = sum(v["tris"] for v in manifest.values())
    print("MUSEUM_KIT", len(manifest), "объектов,", total, "треугольников; больше всех:",
          max(manifest.items(), key=lambda kv: kv[1]["tris"])[0], max(v["tris"] for v in manifest.values()))


main()
