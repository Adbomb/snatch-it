"""Серые болванки шести существ D99 на скелете (шаг 2 порядка CREATURE_QUALITY, владелец 2026-12-10).

Каждое существо — скелет (точки суставов по docs/ANATOMY.md) и крупные массы на нём, без цвета и деталей:
ступенчатые объёмы (слои восьмиугольников) и восьмигранные звенья — язык форм D39. Тёмно-серым — только глаза,
ноздри и когти, чтобы читалось строение. Рендер Workbench: сбоку (орто, суставы — в joints.json для подписей),
спереди (орто), 3/4 (перспектива).
Запуск: blender --background --factory-startup --python anatomy_blockout.py -- <папка> [имя|all]
Зависит только от Blender (bpy, bmesh, mathutils). Лист — scripts/blender/pilot/anatomy_sheet.py.
"""

import json
import math
import os
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

GREY, DARK = 0, 1


def V(x, y, z):
    return Vector((x, y, z))


class B:
    """Сборщик одной сетки: звенья, ступенчатые массы, пластины, профили, перепонки."""

    def __init__(self):
        self.bm = bmesh.new()

    def _face(self, vs, mat):
        f = self.bm.faces.new(vs)
        f.material_index = mat
        return f

    @staticmethod
    def frame(a):
        a = a.normalized()
        ref = V(1, 0, 0) if abs(a.x) < 0.9 else V(0, 1, 0)
        v = a.cross(ref).normalized()
        u = v.cross(a).normalized()
        return u, v

    def seg(self, p0, p1, r0, r1, mat=GREY, sx=1.0, n=8):
        """Восьмигранное звено с сужением от r0 к r1 (кость, шея, хвост, рог)."""
        p0, p1 = Vector(p0), Vector(p1)
        u, v = self.frame(p1 - p0)
        rings = []
        for c, r in ((p0, r0), (p1, r1)):
            ring = []
            for k in range(n):
                t = math.radians(22.5 + 360.0 * k / n)
                ring.append(self.bm.verts.new(c + u * (math.cos(t) * r * sx) + v * (math.sin(t) * r)))
            rings.append(ring)
        for k in range(n):
            self._face([rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]], mat)
        self._face(list(reversed(rings[0])), mat)
        self._face(rings[1], mat)

    def chain(self, pts, radii, mat=GREY, sx=1.0, knobs=True):
        for i in range(len(pts) - 1):
            self.seg(pts[i], pts[i + 1], radii[i], radii[i + 1], mat, sx)
            if knobs and 0 < i + 1 < len(pts) - 1:
                r = radii[i + 1] * 1.08
                self.chunk(pts[i + 1], r * sx, r, r, layers=3, mat=mat)

    def chunk(self, c, rx, ry, rz, layers=3, mat=GREY, f_min=0.45):
        """Ступенчатая масса: стопка восьмиугольных плит, радиус по эллипсоиду (D39 — ступени, не гладко)."""
        c = Vector(c)
        for i in range(layers):
            z0 = -rz + 2 * rz * i / layers
            z1 = -rz + 2 * rz * (i + 1) / layers
            zm = (z0 + z1) / 2
            f = max(f_min, math.sqrt(max(0.0, 1 - (zm / rz) ** 2)))
            self.oct_slab(c + V(0, 0, z0), c + V(0, 0, z1), rx * f, ry * f, mat)

    def oct_slab(self, b0, b1, rx, ry, mat=GREY, cut=0.29):
        """Восьмиугольная плита между высотами b0.z и b1.z (углы срезаны на долю cut)."""
        pts = [(1, -1 + cut * 2), (1, 1 - cut * 2), (1 - cut * 2, 1), (-1 + cut * 2, 1), (-1, 1 - cut * 2),
               (-1, -1 + cut * 2), (-1 + cut * 2, -1), (1 - cut * 2, -1)]
        lo = [self.bm.verts.new(V(b0.x + x * rx, b0.y + y * ry, b0.z)) for x, y in pts]
        hi = [self.bm.verts.new(V(b1.x + x * rx, b1.y + y * ry, b1.z)) for x, y in pts]
        n = len(pts)
        for k in range(n):
            self._face([lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]], mat)
        self._face(list(reversed(lo)), mat)
        self._face(hi, mat)

    def slab(self, c, a, b, ha, hb, hn, mat=GREY):
        """Плоская пластина: центр c, оси a (ширина), b (длина), толщина 2·hn по нормали."""
        a, b = Vector(a).normalized(), Vector(b).normalized()
        n = a.cross(b).normalized()
        c = Vector(c)
        vs = [self.bm.verts.new(c + a * (sa * ha) + b * (sb * hb) + n * (sn * hn))
              for sn in (-1, 1) for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        lo, hi = vs[:4], vs[4:]
        for k in range(4):
            self._face([lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]], mat)
        self._face(list(reversed(lo)), mat)
        self._face(hi, mat)

    def profile(self, yz, x0, x1, mat=GREY):
        """Профиль сбоку (точки y, z), вытянутый по x от x0 до x1 — клюв, челюсть."""
        lo = [self.bm.verts.new(V(x0, y, z)) for y, z in yz]
        hi = [self.bm.verts.new(V(x1, y, z)) for y, z in yz]
        n = len(yz)
        for k in range(n):
            self._face([lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]], mat)
        self._face(list(reversed(lo)), mat)
        self._face(hi, mat)

    def sheet(self, pts, t=0.035, mat=GREY):
        """Перепонка: веер треугольников от pts[0], толщина 2·t."""
        p = [Vector(q) for q in pts]
        for i in range(1, len(p) - 1):
            a, b, c = p[0], p[i], p[i + 1]
            n = (b - a).cross(c - a)
            if n.length < 1e-6:
                continue
            n = n.normalized() * t
            lo = [self.bm.verts.new(q - n) for q in (a, b, c)]
            hi = [self.bm.verts.new(q + n) for q in (a, b, c)]
            for k in range(3):
                self._face([lo[k], lo[(k + 1) % 3], hi[(k + 1) % 3], hi[k]], mat)
            self._face(list(reversed(lo)), mat)
            self._face(hi, mat)

    def hexplate(self, c, nrm, r, h, mat=GREY):
        """Шестиугольный щиток на поверхности (нормаль nrm), толщина h."""
        nrm = Vector(nrm).normalized()
        u, v = self.frame(nrm)
        c = Vector(c)
        lo = [self.bm.verts.new(c + (u * math.cos(t) + v * math.sin(t)) * r - nrm * h)
              for t in [math.radians(60 * k) for k in range(6)]]
        hi = [self.bm.verts.new(c + (u * math.cos(t) + v * math.sin(t)) * (r * 0.86) + nrm * h)
              for t in [math.radians(60 * k) for k in range(6)]]
        for k in range(6):
            self._face([lo[k], lo[(k + 1) % 6], hi[(k + 1) % 6], hi[k]], mat)
        self._face(list(reversed(lo)), mat)
        self._face(hi, mat)

    def crystal(self, base, tip, r, mat=GREY):
        self.seg(base, Vector(base).lerp(Vector(tip), 0.72), r, r * 0.9, mat, n=6)
        self.seg(Vector(base).lerp(Vector(tip), 0.72), tip, r * 0.9, 0.01, mat, n=6)

    # ── Общие части ──
    def paw(self, s, toe, dirs=3, r=(0.32, 0.36, 0.14), toe_len=0.2, back_toe=False, claw=True, toe_r=0.1):
        """Лапа-кисть: подушка и пальцы вперёд (+ задний палец у птицы), тёмные когти."""
        toe = Vector(toe)
        self.chunk(toe + V(0, -0.05, 0.02), r[0], r[1], r[2], layers=3)
        xs = [-0.13, 0.0, 0.13] if dirs == 3 else [-0.16, -0.055, 0.055, 0.16]
        for dx in xs:
            a = toe + V(dx * r[0] / 0.26, -r[1] * 0.55, -0.01)
            b = a + V(dx * 0.3, -toe_len, -0.02)
            self.seg(a, b, toe_r, toe_r * 0.8)
            if claw:
                self.seg(b, b + V(dx * 0.1, -0.1, -0.05), 0.05, 0.01, DARK)
        if back_toe:
            a = toe + V(0, r[1] * 0.4, -0.01)
            b = a + V(0, toe_len * 0.8, -0.02)
            self.seg(a, b, toe_r, toe_r * 0.8)
            self.seg(b, b + V(0, 0.1, -0.05), 0.05, 0.01, DARK)

    def leg(self, pts, radii, mass=None):
        """Лапа по суставам (плечо/бедро → локоть/колено → запястье/пятка → пальцы) + мышечная масса сверху."""
        self.chain(pts, radii)
        if mass:
            self.chunk(*mass)


# ── Существа: скелет + массы. Возвращают суставы левой стороны (+x) для подписей ──────────────────────────────


def dragon(b, kind):
    J = {}
    # тело: грудь глубже, талия уже, круп отдельной массой
    b.chunk(V(0, -0.5, 1.6), 0.94, 0.86, 0.84)
    b.chunk(V(0, 0.42, 1.8), 0.52, 0.5, 0.44)
    b.chunk(V(0, 1.22, 1.72), 0.82, 0.72, 0.68)
    # S-шея из верха-переда груди
    neck = [V(0, -0.95, 2.1), V(0, -1.5, 2.6), V(0, -1.42, 3.05), V(0, -1.68, 3.38)]
    b.chain(neck, [0.46, 0.4, 0.36, 0.36])
    # брюшные пластины поперёк: горло → брюхо → хвост
    plates = [(-1.66, 3.0, 0.3), (-1.55, 2.62, 0.34), (-1.28, 2.2, 0.38), (-1.0, 0.98, 0.56), (-0.6, 0.86, 0.62),
              (-0.2, 0.86, 0.62), (0.2, 1.18, 0.46), (0.6, 1.18, 0.46), (1.0, 1.08, 0.52), (1.4, 1.08, 0.52)]
    for y, z, w in plates:
        b.slab(V(0, y, z - 0.08), V(1, 0, 0), V(0, 1, 0.35 if y < -1.2 else 0), w, 0.16, 0.08)
    # голова: череп, длинная морда, нижняя челюсть, надбровье, глаз сбоку, ноздри сверху
    b.chunk(V(0, -2.0, 3.66), 0.72, 0.7, 0.68)
    b.chunk(V(0, -2.86, 3.44), 0.48, 0.66, 0.34)
    b.chunk(V(0, -2.7, 3.0), 0.42, 0.56, 0.16, layers=2)
    for s in (1, -1):
        b.seg(V(s * 0.42, -1.95, 4.12), V(s * 0.5, -2.55, 3.98), 0.13, 0.11)  # надбровная дуга
        b.chunk(V(s * 0.66, -2.3, 3.76), 0.05, 0.17, 0.12, layers=2, mat=DARK)  # глаз сбоку
        b.chunk(V(s * 0.17, -3.42, 3.76), 0.07, 0.07, 0.04, layers=2, mat=DARK)  # ноздря сверху
        if kind == "fire":
            b.chain([V(s * 0.3, -1.72, 4.05), V(s * 0.46, -1.2, 4.45), V(s * 0.5, -0.72, 4.5)], [0.17, 0.11, 0.04])
            for k in range(3):  # гребень-оборка за челюстью
                b.seg(V(s * 0.5, -1.75 + k * 0.08, 3.55 - k * 0.2), V(s * 0.95, -1.45 + k * 0.1, 3.75 - k * 0.3),
                      0.07, 0.02)
        else:
            for k, (dx, dy, h) in enumerate(((0.28, -1.75, 0.75), (0.48, -1.45, 0.55), (0.16, -1.3, 0.6))):
                b.crystal(V(s * dx, dy, 3.95), V(s * (dx + 0.12), dy + 0.25, 3.95 + h), 0.12 - 0.02 * k)
    # передние лапы: плечо → локоть (назад) → запястье → пальцы
    for s in (1, -1):
        S, E, W, T = V(s * 0.62, -0.78, 1.72), V(s * 0.72, -0.42, 0.95), V(s * 0.72, -0.72, 0.32), V(s * 0.72, -0.92, 0.12)
        b.leg([S, E, W, T], [0.42, 0.36, 0.3, 0.28], (S.lerp(E, 0.45), 0.44, 0.44, 0.55))
        b.paw(s, T)
        H, K, A, T2 = V(s * 0.62, 1.3, 1.72), V(s * 0.74, 0.92, 0.98), V(s * 0.74, 1.5, 0.5), V(s * 0.74, 1.22, 0.12)
        b.leg([H, K, A, T2], [0.44, 0.36, 0.3, 0.28], (V(s * 0.66, 1.16, 1.36), 0.5, 0.56, 0.6))
        b.paw(s, T2)
        if s == 1:
            J.update({"плечо": S, "локоть": E, "запястье": W, "пальцы": T + V(0, -0.3, 0), "бедро": H, "колено": K,
                      "пятка": A})
    # крылья летучей мыши из лопаток: плечо → локоть → запястье → 4 пальца, перепонка, коготь на сгибе
    for s in (1, -1):
        R, El, Wr = V(s * 0.45, -0.35, 2.2), V(s * 1.2, 0.05, 2.95), V(s * 1.55, -0.45, 3.75)
        tips = [V(s * 2.75, 0.15, 4.25), V(s * 2.85, 0.9, 3.55), V(s * 2.45, 1.45, 2.75), V(s * 1.75, 1.5, 2.2)]
        b.chain([R, El, Wr], [0.17, 0.13, 0.11])
        b.seg(Wr, Wr + V(s * 0.05, -0.32, 0.22), 0.07, 0.01, DARK)  # коготь на сгибе
        for t in tips:
            b.seg(Wr, t, 0.08, 0.03)
        b.sheet([R, Wr, El])  # передний край: плечо — запястье
        for i in range(3):
            mid = tips[i].lerp(tips[i + 1], 0.5).lerp(Wr, 0.28)  # фестон между пальцами
            b.sheet([Wr, tips[i], mid, tips[i + 1]])
        b.sheet([Wr, tips[3], V(s * 0.6, 0.85, 1.95), El])  # от последнего пальца к боку
        if s == 1:
            J.update({"крыло: локоть": El, "крыло: запястье": Wr})
    # хвост из верха крупа, сужается
    tail = [V(0, 1.78, 1.98), V(0, 2.45, 1.5), V(0, 3.05, 1.3), V(0, 3.5, 1.55), V(0, 3.66, 2.05)]  # загнут вверх
    b.chain(tail, [0.42, 0.34, 0.26, 0.18, 0.09])
    for i in range(1, 4):  # пластины снизу хвоста
        p = tail[i]
        b.slab(p + V(0, 0, -[0.34, 0.26, 0.18][i - 1] * 0.95), V(1, 0, 0), tail[i + 1] - tail[i - 1],
               [0.26, 0.2, 0.14][i - 1], 0.13, 0.05)
    if kind == "shadow":
        b.crystal(tail[-1], tail[-1] + V(0, 0.4, 0.5), 0.13)
    J.update({"шея": neck[1], "хвост": tail[1]})
    return J


def wolf(b):
    J = {}
    b.chunk(V(0, -0.45, 1.5), 0.68, 0.74, 0.66)
    b.chunk(V(0, 0.36, 1.58), 0.48, 0.55, 0.46)
    b.chunk(V(0, 1.06, 1.58), 0.6, 0.6, 0.56)
    neck = [V(0, -0.86, 1.95), V(0, -1.22, 2.5), V(0, -1.42, 2.86)]
    b.chain(neck, [0.42, 0.38, 0.36])
    b.chunk(V(0, -0.92, 2.05), 0.8, 0.55, 0.62)  # грива-воротник на шее и груди
    # голова: череп, вытянутая морда, тёмный нос, миндалевидные глаза, уши на затылке
    b.chunk(V(0, -1.74, 3.18), 0.66, 0.6, 0.62)
    b.chunk(V(0, -2.4, 2.94), 0.32, 0.5, 0.25, layers=3)
    b.chunk(V(0, -2.86, 3.04), 0.13, 0.08, 0.09, layers=2, mat=DARK)
    b.chunk(V(0, -2.3, 2.66), 0.26, 0.38, 0.1, layers=2)
    for s in (1, -1):
        b.chunk(V(s * 0.46, -2.08, 3.28), 0.05, 0.16, 0.06, layers=2, mat=DARK)  # миндалевидный глаз
        b.seg(V(s * 0.32, -1.5, 3.62), V(s * 0.44, -1.4, 4.22), 0.21, 0.03, sx=0.7)  # ухо
        b.chunk(V(s * 0.46, -1.62, 2.9), 0.2, 0.3, 0.26, layers=3)  # щека-грива
    for s in (1, -1):
        S, E, W, T = V(s * 0.5, -0.7, 1.5), V(s * 0.58, -0.42, 0.85), V(s * 0.58, -0.64, 0.3), V(s * 0.58, -0.84, 0.12)
        b.leg([S, E, W, T], [0.36, 0.32, 0.27, 0.25], (S.lerp(E, 0.4), 0.38, 0.38, 0.5))
        b.paw(s, T, dirs=4, r=(0.28, 0.3, 0.12), toe_len=0.12, toe_r=0.08)
        H, K, A, T2 = V(s * 0.5, 1.15, 1.58), V(s * 0.6, 0.8, 0.95), V(s * 0.6, 1.36, 0.5), V(s * 0.6, 1.08, 0.12)
        b.leg([H, K, A, T2], [0.38, 0.33, 0.27, 0.25], (V(s * 0.54, 1.0, 1.28), 0.42, 0.5, 0.55))
        b.paw(s, T2, dirs=4, r=(0.28, 0.3, 0.12), toe_len=0.12, toe_r=0.08)
        if s == 1:
            J.update({"плечо": S, "локоть": E, "запястье": W, "пальцы": T + V(0, -0.2, 0), "бедро": H, "колено": K,
                      "пятка": A})
    tail = [V(0, 1.56, 1.92), V(0, 1.98, 2.25), V(0, 2.18, 2.78), V(0, 2.1, 3.2)]
    b.chain(tail, [0.2, 0.36, 0.34, 0.12], knobs=False)  # пушистый, поднят дугой
    J.update({"шея": neck[1], "хвост": tail[1]})
    return J


def griffin(b):
    J = {}
    b.chunk(V(0, -0.45, 1.66), 0.82, 0.78, 0.82)  # грудь-киль орла
    b.chunk(V(0, 0.42, 1.8), 0.5, 0.5, 0.44)
    b.chunk(V(0, 1.15, 1.74), 0.66, 0.65, 0.6)  # львиный круп
    neck = [V(0, -0.82, 2.28), V(0, -1.18, 2.78), V(0, -1.3, 3.14)]
    b.chain(neck, [0.44, 0.38, 0.36])
    b.chunk(V(0, -0.9, 2.42), 0.62, 0.5, 0.56)  # перья-воротник
    # голова орла: круглый глаз сбоку, надбровье, клюв крючком растёт из головы
    b.chunk(V(0, -1.55, 3.45), 0.54, 0.56, 0.56)
    b.profile([(-1.86, 3.72), (-2.3, 3.66), (-2.55, 3.45), (-2.6, 3.15), (-2.46, 2.98), (-2.4, 3.16),
               (-2.16, 3.28), (-1.9, 3.26)], -0.27, 0.27)
    b.profile([(-1.92, 3.26), (-2.3, 3.2), (-2.22, 3.06), (-1.96, 3.04)], -0.2, 0.2)
    b.chunk(V(0, -1.9, 3.5), 0.31, 0.08, 0.24, layers=2)  # восковица — переход головы в клюв
    for s in (1, -1):
        b.chunk(V(s * 0.5, -1.7, 3.56), 0.05, 0.13, 0.13, layers=2, mat=DARK)  # круглый глаз сбоку
        b.seg(V(s * 0.38, -1.5, 3.82), V(s * 0.44, -1.92, 3.74), 0.09, 0.08)  # надбровье
        b.seg(V(s * 0.3, -1.3, 3.9), V(s * 0.44, -0.8, 4.25), 0.14, 0.04, sx=0.6)  # перья-рожки назад
    for s in (1, -1):
        # передние — орлиные: оперённые «штаны», пятка назад, чешуйчатая цевка, 3 пальца вперёд + 1 назад
        Hf, Kf, A, T = V(s * 0.5, -0.55, 1.45), V(s * 0.55, -0.78, 1.02), V(s * 0.55, -0.45, 0.58), V(s * 0.55, -0.6, 0.12)
        b.chain([Hf, Kf, A], [0.36, 0.34, 0.2])
        b.chunk(Kf.lerp(A, 0.35) + V(0, 0.04, 0), 0.38, 0.4, 0.42)  # оперённые «штаны»
        b.seg(A, T, 0.18, 0.16)  # чешуйчатая цевка
        b.paw(s, T, dirs=3, r=(0.2, 0.2, 0.09), toe_len=0.3, back_toe=True, toe_r=0.08)
        # задние — львиные: бедро → колено (вперёд) → пятка (назад) → пальцы
        H, K, A2, T2 = V(s * 0.5, 1.2, 1.7), V(s * 0.6, 0.85, 1.0), V(s * 0.6, 1.4, 0.5), V(s * 0.6, 1.12, 0.12)
        b.leg([H, K, A2, T2], [0.4, 0.34, 0.28, 0.26], (V(s * 0.54, 1.04, 1.36), 0.46, 0.52, 0.58))
        b.paw(s, T2, dirs=4, r=(0.3, 0.32, 0.13), toe_len=0.12, toe_r=0.08)
        if s == 1:
            J.update({"«колено» орла": Kf, "пятка орла": A, "пальцы 3+1": T + V(0, -0.3, 0), "бедро льва": H,
                      "колено льва": K, "пятка льва": A2})
    # птичьи крылья слоями из лопаток: кроющие → второстепенные → маховые
    for s in (1, -1):
        R, El, Wr, Tip = V(s * 0.42, -0.2, 2.4), V(s * 1.0, 0.35, 2.98), V(s * 1.5, 0.02, 3.62), V(s * 2.15, 0.5, 4.2)
        b.chain([R, El, Wr, Tip], [0.2, 0.16, 0.13, 0.08])
        t0 = V(0, 0.72, -0.7).normalized()
        bones = [(R, El, 4, 0.7), (El, Wr, 6, 1.0), (Wr, Tip, 6, 1.45)]
        for gi, (p0, p1, n, ln) in enumerate(bones):
            bd = (p1 - p0).normalized()
            for i in range(n):
                k = i / max(1, n - 1)
                base = p0.lerp(p1, (i + 0.5) / n)
                mix = 0.0 if gi < 2 else 0.15 + 0.45 * k
                d = (t0 * (1 - mix) + bd * mix).normalized()
                L = ln * (1.0 if gi < 2 else 0.85 + 0.25 * k)
                # маховое / второстепенное перо — отдельной пластиной
                b.slab(base + d * (L / 2) - V(0, 0, 0.02 * (i % 2)), bd, d, 0.17, L / 2, 0.035)
                # кроющие слоями поверх: большие и малые
                b.slab(base + d * (L * 0.24) + V(0, 0, 0.05), bd, d, 0.19, L * 0.24, 0.045)
            b.slab(p0.lerp(p1, 0.5) + t0 * 0.12 + V(0, 0, 0.05), bd, t0, (p1 - p0).length / 2 + 0.05, 0.14, 0.05)
        if s == 1:
            J.update({"крыло: локоть": El, "крыло: запястье": Wr})
    tail = [V(0, 1.7, 1.95), V(0, 2.12, 1.42), V(0, 2.62, 1.12), V(0, 2.98, 1.42)]
    b.chain(tail, [0.14, 0.12, 0.1, 0.09])
    b.chunk(tail[-1] + V(0, 0.04, 0.18), 0.2, 0.2, 0.3, layers=3)  # кисточка
    J.update({"шея": neck[1]})
    return J


def turtle(b):
    J = {}
    z0, rx, ry, rz = 1.05, 1.55, 1.85, 1.22
    for i in range(3):  # купол тремя крупными ступенями
        za, zb = rz * i / 3, rz * (i + 1) / 3
        f = math.sqrt(max(0.0, 1 - ((za + zb) / 2 / rz) ** 2)) * 1.02
        b.oct_slab(V(0, 0.2, z0 + za), V(0, 0.2, z0 + zb), rx * f, ry * f)
    b.oct_slab(V(0, 0.2, 0.92), V(0, 0.2, 1.12), rx + 0.14, ry + 0.14)  # обод
    b.oct_slab(V(0, 0.2, 0.62), V(0, 0.2, 0.8), rx * 0.82, ry * 0.86)  # пластрон
    b.chunk(V(0, 0.2, 0.86), rx * 0.9, ry * 0.9, 0.2, layers=2)
    # щитки ровным узором: центральный ряд + боковые ряды
    cells = [(0, -0.85), (0, 0.15), (0, 1.15)] + [(sx * 0.88, y) for sx in (1, -1) for y in (-0.6, 0.4, 1.2)] + \
            [(sx * 1.3, y) for sx in (1, -1) for y in (-1.15, 1.75)]
    for x, y in cells:
        yy = y - 0.2 + 0.2
        q = 1 - (x / rx) ** 2 - ((yy - 0.2) / ry) ** 2
        if q <= 0.05:
            continue
        z = z0 + rz * math.sqrt(q)
        n = V(x / rx ** 2, (yy - 0.2) / ry ** 2, (z - z0) / rz ** 2)
        b.hexplate(V(x, yy, z) + n.normalized() * 0.1, n, 0.42, 0.11)
    b.crystal(V(0, 0.15, z0 + rz - 0.05), V(0, 0.15, z0 + rz + 1.0), 0.24)
    for x, y in ((0.88, -0.6), (-0.88, 0.4), (0.88, 1.2), (-0.88, -0.6)):
        q = 1 - (x / rx) ** 2 - ((y - 0.2) / ry) ** 2
        z = z0 + rz * math.sqrt(q)
        b.crystal(V(x, y, z - 0.05), V(x * 1.35, y * 1.1, z + 0.55), 0.13)
    # шея из-под переднего края панциря, голова: клюв, глаз сбоку, без «пятачка»
    neck = [V(0, -1.4, 0.95), V(0, -1.85, 1.15), V(0, -2.08, 1.36)]
    b.chain(neck, [0.34, 0.31, 0.3])
    b.chunk(V(0, -2.32, 1.46), 0.5, 0.52, 0.45)
    b.profile([(-2.66, 1.66), (-2.96, 1.56), (-3.02, 1.34), (-2.92, 1.2), (-2.66, 1.22)], -0.3, 0.3)
    b.profile([(-2.66, 1.22), (-2.9, 1.16), (-2.84, 1.04), (-2.6, 1.02)], -0.26, 0.26)
    for s in (1, -1):
        b.chunk(V(s * 0.47, -2.44, 1.62), 0.05, 0.13, 0.12, layers=2, mat=DARK)
    for s in (1, -1):
        # передние: из-под обода, локоть назад-наружу, колонна, плоские когти
        S, E, W, T = V(s * 1.0, -1.05, 0.95), V(s * 1.36, -0.82, 0.55), V(s * 1.32, -1.12, 0.22), V(s * 1.32, -1.22, 0.1)
        b.chain([S, E, W, T], [0.34, 0.32, 0.3, 0.28])
        b.chunk(T + V(0, -0.02, 0.02), 0.36, 0.38, 0.12, layers=3)
        for dx in (-0.16, 0.0, 0.16):
            b.seg(T + V(dx, -0.34, 0.0), T + V(dx, -0.46, -0.04), 0.06, 0.03, DARK)
        # задние: стопоходящие — колено вперёд-наружу, пятка на земле, «слоновья» стопа
        H, K, Hl = V(s * 1.0, 1.42, 0.9), V(s * 1.34, 1.1, 0.55), V(s * 1.32, 1.46, 0.14)
        b.chain([H, K, Hl], [0.36, 0.33, 0.3])
        b.chunk(V(s * 1.32, 1.26, 0.1), 0.36, 0.4, 0.1, layers=2)
        for dx in (-0.14, 0.0, 0.14):
            b.seg(V(s * 1.32 + dx, 0.92, 0.1), V(s * 1.32 + dx, 0.82, 0.06), 0.055, 0.03, DARK)
        if s == 1:
            J.update({"плечо": S, "локоть": E, "запястье": W, "бедро": H, "колено": K, "пятка (на земле)": Hl})
    b.chain([V(0, 2.05, 0.85), V(0, 2.5, 0.66)], [0.2, 0.06])
    J.update({"шея": neck[1]})
    return J


def golem(b):
    J = {}
    b.chunk(V(0, 0.1, 1.36), 0.98, 0.76, 0.45)  # таз
    b.chunk(V(0, 0.05, 1.86), 0.8, 0.7, 0.4)  # талия
    b.chunk(V(0, -0.05, 2.55), 1.3, 1.05, 0.8)  # грудь бочкой, глубокая
    neck = [V(0, -0.2, 3.2), V(0, -0.42, 3.42)]
    b.chain(neck, [0.5, 0.48])
    b.chunk(V(0, -0.52, 3.8), 0.7, 0.64, 0.62)  # голова крупная, чуть вперёд
    b.seg(V(-0.56, -1.1, 4.0), V(0.56, -1.1, 4.0), 0.15, 0.15)  # надбровный камень
    b.chunk(V(0, -0.9, 3.36), 0.56, 0.32, 0.2, layers=2)  # челюсть
    for s in (1, -1):
        b.chunk(V(s * 0.28, -1.13, 3.8), 0.14, 0.04, 0.08, layers=2, mat=DARK)
        b.chunk(V(s * 1.15, 0.0, 3.05), 0.62, 0.62, 0.5, layers=4)  # плечо-трапеция
        # руки гориллы: длинные, локоть назад, толстое предплечье, кулак на костяшках
        S, E, W = V(s * 1.42, 0.0, 2.95), V(s * 1.78, 0.36, 1.9), V(s * 1.86, -0.12, 0.98)
        b.chain([S, E, W], [0.42, 0.4, 0.38])
        b.chunk(S.lerp(E, 0.4), 0.44, 0.44, 0.5, layers=4)
        b.chunk(E.lerp(W, 0.45), 0.46, 0.46, 0.5, layers=4)
        b.chunk(V(s * 1.9, -0.22, 0.52), 0.42, 0.46, 0.4, layers=4)  # кулак
        # ноги короткие, широко; колено вперёд; стопа целиком на земле
        H, K, A = V(s * 0.56, 0.1, 1.25), V(s * 0.66, -0.26, 0.72), V(s * 0.66, 0.1, 0.26)
        b.chain([H, K, A], [0.46, 0.42, 0.38])
        b.chunk(H.lerp(K, 0.5), 0.48, 0.5, 0.36, layers=3)
        b.chunk(V(s * 0.66, -0.15, 0.13), 0.42, 0.56, 0.13, layers=2)
        # дерево растёт из плеча: корни по камню, видимый ствол, крона ступенями
        root = V(s * 1.18, 0.08, 3.48)
        for ang in (0, 120, 240):
            a = math.radians(ang)
            b.seg(root, root + V(math.cos(a) * 0.46, math.sin(a) * 0.4, -0.18), 0.14, 0.05)  # корни по камню
        top = V(s * 1.3, 0.12, 3.95)
        b.seg(root, top, 0.26, 0.2)  # видимый толстый ствол
        b.seg(top, top + V(s * 0.36, 0.0, 0.22), 0.12, 0.07)  # ветка
        b.chunk(top + V(0, 0, 0.42), 0.72, 0.66, 0.4)
        b.chunk(top + V(s * 0.42, 0.05, 0.42), 0.38, 0.36, 0.26)
        if s == 1:
            J.update({"плечо": S, "локоть": E, "запястье": W, "бедро": H, "колено": K, "стопа": A,
                      "ствол из плеча": root.lerp(top, 0.5)})
    J.update({"шея": neck[0]})
    return J


CREATURES = {
    "dragon_fire": lambda b: dragon(b, "fire"),
    "dragon_shadow": lambda b: dragon(b, "shadow"),
    "griffin": griffin,
    "turtle": turtle,
    "golem": golem,
    "wolf": wolf,
}


# ── Сцена и рендер ──────────────────────────────────────────────────────────────────────────────────────────────


def material(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    return m


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_WORKBENCH"
    except TypeError as e:
        print("ENGINE", e)
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.show_shadows = True
    sh.show_object_outline = True
    sh.object_outline_color = (0.08, 0.08, 0.1)
    sc.display.shadow_shift = 0.1
    sc.display.light_direction = (0.45, -0.35, 0.82)
    sc.world = bpy.data.worlds.new("W")
    sc.world.color = (0.05, 0.055, 0.07)
    sc.render.resolution_x, sc.render.resolution_y = 900, 800
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    return sc


def build(name):
    b = B()
    joints = CREATURES[name](b)
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    me = bpy.data.meshes.new(name)
    b.bm.to_mesh(me)
    b.bm.free()
    me.materials.append(material("grey", (0.6, 0.6, 0.62)))
    me.materials.append(material("dark", (0.12, 0.12, 0.14)))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    pm = bpy.data.meshes.new("ground")
    pm.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    pm.materials.append(material("ground", (0.12, 0.125, 0.14)))
    g = bpy.data.objects.new("ground", pm)
    bpy.context.scene.collection.objects.link(g)
    return ob, joints, len(me.polygons)


def bounds(ob):
    co = [ob.matrix_world @ v.co for v in ob.data.vertices]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    return lo, hi


def camera(sc, loc, rot=None, target=None, ortho=None, lens=70.0):
    cd = bpy.data.cameras.new("cam")
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    cam.location = loc
    if target is not None:
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    else:
        cam.rotation_euler = rot
    sc.camera = cam
    return cam


def render(name, out):
    sc = setup()
    ob, joints, faces = build(name)
    lo, hi = bounds(ob)
    c = (lo + hi) / 2
    ext = hi - lo
    os.makedirs(out, exist_ok=True)
    info = {"faces": faces, "height": round(hi.z, 2), "length": round(ext.y, 2), "width": round(ext.x, 2)}
    views = {
        "side": dict(loc=(c.x + 40, c.y, c.z), rot=(math.radians(90), 0, math.radians(90)),
                     ortho=max(ext.y, ext.z * 1.125) * 1.12),
        "front": dict(loc=(c.x, c.y - 40, c.z), rot=(math.radians(90), 0, 0), ortho=max(ext.x, ext.z * 1.125) * 1.12),
    }
    for vname, kw in views.items():
        cam = camera(sc, kw["loc"], rot=kw["rot"], ortho=kw["ortho"])
        sc.render.filepath = os.path.join(out, vname + ".png")
        bpy.ops.render.render(write_still=True)
        if vname == "side":
            px = {}
            for k, p in joints.items():
                q = world_to_camera_view(sc, cam, p)
                px[k] = [round(q.x * 900), round((1 - q.y) * 800)]
            info["joints_side"] = px
        bpy.data.objects.remove(cam)
    d = Vector((0.66, -0.72, 0.34)).normalized()
    rad = ext.length / 2
    cam = camera(sc, c + d * (rad / math.sin(math.radians(14.4)) * 0.9), target=c + V(0, 0, -0.1), lens=70.0)
    sc.render.filepath = os.path.join(out, "q34.png")
    bpy.ops.render.render(write_still=True)
    with open(os.path.join(out, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print("BLOCKOUT_OK", name, info["faces"], info["height"])


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0]
    names = list(CREATURES) if len(argv) < 2 or argv[1] == "all" else argv[1].split(",")
    for n in names:
        render(n, os.path.join(out_dir, n))
