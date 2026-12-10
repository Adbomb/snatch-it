"""Серые болванки шести существ D99 по разворотам владельца (2026-12-10).

Что делает: строит каждое существо из прямоугольных блоков со скосом (как на листах-разворотах владельца
`assets/concepts/monsters/pilot/ref_d99/turn_*.jpg`): крупная голова, компактное тело грудь–талия–круп,
короткие толстые лапы с суставами, крылья по типу. Только серый цвет; тёмно-серым — глаза, ноздри, когти.
Рендерит 4 вида, как на развороте: спереди, сбоку, сзади, 3/4.
Единица — 1 блок (0,5 м на листе владельца). Морда смотрит в −y, z вверх, левый бок существа — +x.

Зависит от: Blender 5.x (bpy, bmesh), anatomy_blockout.py (сцена Workbench, камера, материалы).
Запуск: blender --background --factory-startup --python turnaround_blockout.py -- <out> [имя|all]
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anatomy_blockout as AB  # noqa: E402

GREY, DARK, MEMB = 0, 1, 2


def V(x, y, z):
    return Vector((x, y, z))


def sweep(p, R, s, deg, kx=1.15):
    """Отвести точку крыла назад поворотом вокруг вертикали через корень R (размах сохраняем kx)."""
    d = p - R
    d = Vector((d.x * kx, d.y, d.z))
    a = math.radians(deg) * s
    return R + Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z))


class T:
    """Набор блоков в один меш."""

    def __init__(self):
        self.bm = bmesh.new()

    def _merge(self, tmp, mat):
        m = {}
        for v in tmp.verts:
            m[v] = self.bm.verts.new(v.co)
        for f in tmp.faces:
            try:
                nf = self.bm.faces.new([m[v] for v in f.verts])
                nf.material_index = mat
            except ValueError:
                pass
        tmp.free()

    def _cube(self, size, bev):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if bev > 0:
            bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bev, offset_type="OFFSET", segments=1,
                            profile=0.5, affect="EDGES")
        return tmp

    def box(self, c, s, rx=0.0, ry=0.0, rz=0.0, mat=GREY, bev=None):
        """Блок со скосом: центр, размеры (x, y, z), повороты в градусах вокруг центра."""
        bev = min(s) * 0.14 if bev is None else bev
        tmp = self._cube(s, min(bev, 0.3))
        rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix()
        for v in tmp.verts:
            v.co = rot @ v.co + Vector(c)
        self._merge(tmp, mat)

    def bar(self, p0, p1, w, d=None, mat=GREY, ext=0.25, bev=None, uref=None):
        """Блок вдоль отрезка p0→p1 (кость): сечение w (поперёк, ближе к x или к uref) × d."""
        p0, p1 = Vector(p0), Vector(p1)
        d = w if d is None else d
        ax = (p1 - p0).normalized()
        ref = Vector(uref).normalized() if uref is not None else (V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0))
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        L = (p1 - p0).length + min(w, d) * ext * 2
        bev = min(w, d) * 0.14 if bev is None else bev
        tmp = self._cube((w, d, L), min(bev, 0.3))
        M = Matrix((u, v, ax)).transposed()
        c = (p0 + p1) / 2
        for vt in tmp.verts:
            vt.co = M @ vt.co + c
        self._merge(tmp, mat)

    def spike(self, base, tip, w, d=None, mat=GREY):
        """Четырёхгранный шип / рог / коготь."""
        base, tip = Vector(base), Vector(tip)
        d = w if d is None else d
        ax = (tip - base).normalized()
        ref = V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0)
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        tmp = bmesh.new()
        q = [tmp.verts.new(base + u * (w / 2) * a + v * (d / 2) * b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        t = tmp.verts.new(tip)
        tmp.faces.new(q[::-1])
        for i in range(4):
            tmp.faces.new([q[i], q[(i + 1) % 4], t])
        self._merge(tmp, mat)

    def gem(self, c, axis, h, w, mat=GREY):
        """Кристалл: вытянутый восьмигранник вдоль axis."""
        c, ax = Vector(c), Vector(axis).normalized()
        ref = V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0)
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        tmp = bmesh.new()
        top, bot = tmp.verts.new(c + ax * h * 0.62), tmp.verts.new(c - ax * h * 0.38)
        ring = [tmp.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * w / 2)
                for a in [i * math.pi / 2 for i in range(4)]]
        for i in range(4):
            tmp.faces.new([ring[i], ring[(i + 1) % 4], top])
            tmp.faces.new([ring[(i + 1) % 4], ring[i], bot])
        self._merge(tmp, mat)

    def plate(self, pts, t=0.14, mat=MEMB):
        """Плоская пластина по контуру (перепонка крыла)."""
        pts = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        n = n.normalized() * (t / 2)
        tmp = bmesh.new()
        top = [tmp.verts.new(p + n) for p in pts]
        bot = [tmp.verts.new(p - n) for p in pts]
        tmp.faces.new(top)
        tmp.faces.new(bot[::-1])
        k = len(pts)
        for i in range(k):
            j = (i + 1) % k
            tmp.faces.new([top[j], top[i], bot[i], bot[j]])
        self._merge(tmp, mat)

    def hexp(self, c, nrm, r, h, mat=GREY):
        """Шестиугольный щиток: призма вдоль нормали."""
        c, ax = Vector(c), Vector(nrm).normalized()
        ref = V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0)
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        tmp = bmesh.new()
        lo = [tmp.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * r) for a in [i * math.pi / 3 for i in range(6)]]
        hi = [tmp.verts.new(p.co + ax * h) for p in lo]
        tmp.faces.new(hi)
        tmp.faces.new(lo[::-1])
        for i in range(6):
            j = (i + 1) % 6
            tmp.faces.new([lo[i], lo[j], hi[j], hi[i]])
        self._merge(tmp, mat)

    # --- составные части ---
    def claws(self, foot_front, s, n=3, spread=0.6, length=0.7, w=0.4, back=None):
        f = Vector(foot_front)
        for i in range(n):
            o = (i - (n - 1) / 2) * spread
            b = f + V(s * o, 0, 0)
            self.spike(b, b + V(s * o * 0.15, -length, -0.15), w, w * 0.8, mat=DARK)
        if back is not None:
            self.spike(Vector(back), Vector(back) + V(0, length * 0.8, -0.1), w, w * 0.8, mat=DARK)

    def chain(self, pts, sizes, mat=GREY):
        for i in range(len(pts) - 1):
            self.bar(pts[i], pts[i + 1], sizes[i], sizes[i], mat=mat, ext=0.18)

    def bat_wing(self, s, R, E, W, tips, trail, sw=32):
        """Крыло летучей мыши: плечо→локоть→запястье, пальцы веером, перепонка с фестонами, коготь."""
        R0 = V(s * R[0], R[1], R[2])
        R, E, W = (sweep(V(s * p[0], p[1], p[2]), R0, s, sw) for p in (R, E, W))
        F = [sweep(V(s * p[0], p[1], p[2]), R0, s, sw) for p in tips]
        Tr = sweep(V(s * trail[0], trail[1], trail[2]), R0, s, sw)
        self.bar(R, E, 0.75)
        self.bar(E, W, 0.6)
        for f in F:
            self.bar(W, f, 0.38, ext=0.1)
        for a, b in zip(F, F[1:]):
            mid = (a + b) / 2
            sc = W.lerp(mid, 0.72)
            self.plate([W, a, sc, b])
        last = F[-1]
        sc = E.lerp((last + Tr) / 2, 0.75)
        self.plate([R, E, W, last, sc, Tr])
        self.spike(W, W + V(s * 0.25, -0.5, 1.0), 0.45, mat=DARK)  # коготь на сгибе

    def bird_wing(self, s, R, E, W, Tip, down, sw=28):
        """Птичье крыло слоями: кость-передний край, кроющие, второстепенные, маховые отдельными перьями."""
        R0 = V(s * R[0], R[1], R[2])
        R, E, W, Tip = (sweep(V(s * p[0], p[1], p[2]), R0, s, sw, kx=1.0) for p in (R, E, W, Tip))
        dn = sweep(V(s * down[0], down[1], down[2]), V(0, 0, 0), s, sw, kx=1.0).normalized()
        out = sweep(V(s * 0.85, 0.2, -0.5), V(0, 0, 0), s, sw, kx=1.0).normalized()
        self.bar(R, E, 0.9, 1.0)
        self.bar(E, W, 0.8, 0.9)
        self.bar(W, Tip, 0.6, 0.7)
        nrm = (W - R).cross(dn).normalized()
        if nrm.y < 0:
            nrm = -nrm
        # кроющие: сплошная панель вдоль всего переднего края (крыло читается массой)
        self.plate([R, E, W, Tip, Tip + out * 1.4, W + dn * 1.9, E + dn * 1.9, R + dn * 1.5], t=0.42, mat=GREY)
        # маховые (кисть): длинные широкие перья внахлёст, к кончику длиннее и наружу
        for i in range(6):
            t = (i + 0.5) / 6
            base = W.lerp(Tip, t)
            d = dn.lerp(out, 0.3 + 0.6 * t).normalized()
            L = 3.2 + 1.8 * t
            self.bar(base + nrm * (0.12 + 0.04 * i), base + d * L + nrm * (0.12 + 0.04 * i), 1.0, 0.24, ext=0.05,
                     bev=0.07, uref=Tip - W)
        # второстепенные (предплечье и плечо)
        for i in range(7):
            t = (i + 0.5) / 7
            base = R.lerp(E, 0.5 + t) if t < 0.5 else E.lerp(W, (t - 0.5) * 2)
            self.bar(base + nrm * 0.08, base + dn * (2.5 + 0.6 * t), 1.0, 0.24, ext=0.05, bev=0.07, uref=W - R)


# ---------------------------------------------------------------- существа


def dragon(b, kind):
    fire = kind == "fire"
    # тело: грудь глубже и шире → талия уже → круп отдельной массой
    b.box((0, -2.0, 4.3), (5.0, 3.6, 3.9), rx=6)  # грудь
    b.box((0, 0.6, 4.3), (4.0, 2.4, 3.1))  # талия
    b.box((0, 2.9, 4.4), (4.8, 3.2, 3.6))  # круп
    # брюшные пластины поперёк — от горла до хвоста
    for y in (-3.0, -1.7, -0.4, 0.9, 2.2, 3.5):
        b.box((0, y, 2.3 if y < 1.5 else 2.5), (2.9, 1.1, 0.45))
    b.box((0, -3.95, 4.1), (2.6, 0.5, 2.8))  # пластина груди
    # шея: из верха-переда груди, S-образно
    if fire:
        b.box((0, -3.4, 6.0), (2.5, 2.4, 2.4), rx=45)
        b.box((0, -4.3, 7.2), (2.3, 2.2, 2.2), rx=20)
        b.box((0, -4.9, 8.2), (2.2, 2.0, 2.0), rx=40)
        hz, hy = 0.3, -0.9
    else:
        b.box((0, -3.4, 6.2), (2.6, 2.4, 2.4), rx=25)
        b.box((0, -4.0, 7.6), (2.4, 2.2, 2.2), rx=10)
        hz, hy = 0.0, 0.0
    # голова: череп, надбровная дуга, длинная морда, нижняя челюсть, скулы; глаз сбоку
    H = lambda x, y, z: (x, y + hy, z + hz)  # noqa: E731
    b.box(H(0, -4.9, 9.4), (4.4, 3.2, 3.0))  # череп
    b.box(H(0, -6.3, 10.4), (4.6, 1.2, 0.8))  # надбровная дуга
    b.box(H(0, -7.7, 8.7), (3.0, 3.4, 1.7))  # верхняя челюсть — длинная морда
    b.box(H(0, -8.6, 9.6), (2.0, 1.2, 0.5))  # спинка носа
    b.box(H(0, -7.3, 7.25), (2.8, 3.0, 0.9), rx=-8)  # нижняя челюсть, рот приоткрыт
    b.box(H(0, -5.2, 7.9), (3.8, 2.2, 1.6))  # скулы / шарнир челюсти
    for s in (-1, 1):
        b.box(H(s * 2.05, -6.25, 9.6), (0.5, 0.7, 0.65), mat=DARK)  # глаз на углу, виден сбоку
        b.box(H(s * 0.55, -8.95, 9.86), (0.5, 0.5, 0.12), mat=DARK)  # ноздри сверху
        # рога назад-вверх
        if fire:
            b.spike(H(s * 1.3, -4.2, 10.7), H(s * 1.5, -2.2, 12.9), 0.9, 1.0)
            b.spike(H(s * 1.8, -4.0, 10.0), H(s * 2.6, -2.8, 11.6), 0.6)
        else:
            b.spike(H(s * 1.3, -4.4, 10.8), H(s * 1.7, -3.4, 13.6), 0.9, 1.0)
        # скуловые шипы-«бахрома»
        for k, z in enumerate((9.8, 8.8, 7.8)):
            p = H(s * 2.15, -4.3 + 0.15 * k, z)
            b.spike(p, (p[0] + s * 1.2, p[1] + 0.9, p[2] + 0.3), 0.5)
    if not fire:
        b.spike(H(0, -6.0, 10.7), H(0, -5.6, 12.0), 0.6)  # средний рог
    # шипы по спине и шее
    spine = [(-3.0, 7.9), (-2.2, 6.9), (-1.0, 6.5), (0.5, 6.1), (2.0, 6.5), (3.5, 6.5)]
    for y, z in spine:
        b.spike((0, y, z - 0.3), (0, y + 0.5, z + 0.9), 0.7, 0.8)
    # лапы
    for s in (-1, 1):
        x = s * 2.55
        S, E, W = V(x, -2.6, 4.6), V(x, -1.9, 2.3), V(x, -3.0, 0.9)  # плечо → локоть назад → запястье вперёд
        b.bar(S, E, 1.9, 2.2)
        b.bar(E, W, 1.6, 1.7)
        b.box((x, -3.4, 0.4), (2.0, 2.4, 0.8))
        b.claws((x, -4.55, 0.4), s)
        Hh, K, A, Tt = V(x, 3.2, 4.8), V(x, 1.9, 2.1), V(x, 3.5, 1.2), V(x, 3.0, 0.55)  # бедро → колено вперёд → пятка назад
        b.box((x, 2.6, 3.6), (2.1, 3.0, 3.2), rx=-14)  # бедро
        b.bar(K, A, 1.5, 1.5)
        b.bar(A, Tt, 1.3, 1.3)
        b.box((x, 2.6, 0.4), (2.0, 2.6, 0.8))
        b.claws((x, 1.25, 0.4), s)
    # хвост: из верха крупа, сегменты сужаются
    if fire:
        tail = [V(0, 4.3, 4.8), V(0, 6.0, 3.8), V(0, 8.0, 2.6), V(0, 10.2, 1.9), V(0, 12.2, 2.0), V(0, 13.7, 2.8),
                V(0, 14.6, 4.0)]
        b.chain(tail, [2.4, 2.0, 1.7, 1.4, 1.2, 1.0])
        b.gem((0, 15.0, 5.0), (0, 0.6, 1), 2.4, 1.5)  # кончик-пламя (форма; огонь — на шаге 3)
    else:
        tail = [V(0, 4.3, 4.8), V(0, 5.8, 4.0), V(0, 7.4, 3.2), V(0, 8.9, 2.7), V(0, 10.2, 2.8), V(0, 11.2, 3.5),
                V(0, 11.8, 4.6)]
        b.chain(tail, [2.4, 2.0, 1.7, 1.4, 1.2, 1.0])
        b.gem((0, 12.15, 6.1), (0, 0.35, 1), 2.8, 1.4)  # кристалл на кончике
    for i in range(len(tail) - 2):
        p = tail[i].lerp(tail[i + 1], 0.5)
        h = 0.9 - 0.1 * i
        b.spike(p + V(0, 0, 0.9 - 0.12 * i), p + V(0, 0.4, 1.6 + h - 0.12 * i), 0.55, 0.6)
    # крылья летучей мыши из лопаток
    for s in (-1, 1):
        b.bat_wing(s, (2.0, -1.2, 6.4), (4.6, 0.2, 9.0), (7.6, 0.6, 11.2),
                   [(12.8, 1.4, 8.6), (11.0, 2.0, 5.4), (7.8, 2.2, 4.2)], (2.6, 1.8, 5.8))


def griffin(b):
    # тело: грудь-киль орла → талия → львиный круп
    b.box((0, -1.6, 4.5), (4.0, 3.2, 3.6), rx=10)
    b.box((0, 0.6, 4.5), (3.3, 2.2, 2.9))
    b.box((0, 2.6, 4.5), (4.0, 3.0, 3.4))
    # шея вперёд-вверх, воротник перьев
    b.box((0, -2.8, 6.7), (2.8, 2.4, 2.6), rx=25)
    b.box((0, -3.3, 5.4), (3.4, 1.2, 2.8), rx=15)
    for x in (-1.0, 0.0, 1.0):
        b.spike((x, -3.7, 4.6), (x * 1.1, -4.0, 3.3), 0.9, 0.5)  # перья воротника вниз
    # орлиная голова: клюв крючком растёт из головы, круглый глаз сбоку, «уши»-перья назад
    b.box((0, -3.6, 8.7), (3.4, 3.2, 3.0))
    b.box((0, -4.7, 9.95), (3.6, 1.2, 0.55))  # надбровье
    b.box((0, -5.15, 8.85), (2.2, 0.8, 1.2))  # восковица — основание клюва
    b.box((0, -6.0, 8.55), (1.8, 1.8, 1.4))  # клюв
    b.box((0, -6.75, 7.75), (1.3, 0.9, 1.5), rx=-18)  # крюк
    b.spike((0, -6.85, 7.1), (0, -6.55, 6.6), 0.9, 0.6)
    b.box((0, -5.6, 7.55), (1.5, 1.5, 0.55))  # подклювье
    for s in (-1, 1):
        b.box((s * 1.75, -4.4, 9.05), (0.24, 0.85, 0.85), mat=DARK)  # круглый глаз сбоку
        b.spike((s * 1.2, -3.0, 9.9), (s * 1.7, -1.6, 12.0), 0.8, 0.5)  # перья-уши
    b.spike((0, -3.3, 10.1), (0, -2.0, 11.3), 0.7, 0.5)
    # лапы: передние орлиные, задние львиные
    for s in (-1, 1):
        x = s * 1.6
        b.box((x, -1.8, 2.7), (1.7, 1.9, 2.2), rx=8)  # оперённые «штаны» (колено внутри)
        Hl, Tt = V(x, -1.6, 1.7), V(x, -2.3, 0.55)  # пятка назад → цевка вперёд-вниз
        b.bar(Hl, Tt, 0.85, 0.85)
        for o in (-0.5, 0.0, 0.5):  # 3 пальца вперёд
            b.bar((x, -2.4, 0.35), (x + s * o, -3.5, 0.3), 0.42, 0.4, ext=0.1)
        b.claws((x, -3.6, 0.3), s, spread=0.5, length=0.5, w=0.32)
        b.bar((x, -2.2, 0.35), (x, -1.5, 0.3), 0.42, 0.4, ext=0.1)  # 1 палец назад
        b.spike((x, -1.4, 0.3), (x, -0.9, 0.15), 0.32, mat=DARK)
        x = s * 1.75
        K, A, Tt = V(x, 1.9, 2.1), V(x, 3.3, 1.2), V(x, 2.9, 0.5)
        b.box((x, 2.6, 3.5), (1.8, 2.6, 2.8), rx=-12)  # львиное бедро
        b.bar(K, A, 1.3, 1.3)
        b.bar(A, Tt, 1.2, 1.2)
        b.box((x, 2.55, 0.35), (1.6, 1.9, 0.7))
        b.claws((x, 1.55, 0.35), s, n=4, spread=0.38, length=0.35, w=0.3)
        b.bird_wing(s, (1.5, -0.8, 6.2), (3.4, 0.2, 9.0), (5.0, 0.5, 11.6), (8.2, 0.9, 14.0), (0.25, 0.35, -1.0))
    # львиный хвост с кистью
    tail = [V(0, 4.0, 5.0), V(0, 5.4, 4.3), V(0, 6.9, 4.1), V(0, 7.9, 4.9), V(0, 8.3, 6.3)]
    b.chain(tail, [0.75, 0.65, 0.6, 0.55])
    b.box((0, 8.35, 7.2), (1.2, 1.2, 1.5))
    b.spike((0, 8.35, 7.8), (0, 8.5, 8.9), 0.9)


def wolf(b):
    b.box((0, -1.8, 4.5), (3.4, 3.2, 3.4), rx=6)  # грудь
    b.box((0, 0.6, 4.7), (2.7, 2.4, 2.6))  # талия
    b.box((0, 2.8, 4.7), (3.2, 2.8, 3.0))  # круп
    b.box((0, -3.3, 5.7), (2.6, 2.3, 2.4), rx=50)  # шея вперёд-вверх
    # голова: вытянутая морда, тёмный нос, миндалевидные глаза, уши
    b.box((0, -4.6, 6.7), (3.7, 3.2, 3.0))
    b.box((0, -6.9, 6.05), (2.1, 2.7, 1.6))  # морда
    b.box((0, -6.7, 5.05), (1.9, 2.3, 0.7))  # нижняя челюсть
    b.box((0, -8.35, 6.4), (1.0, 0.45, 0.75), mat=DARK)  # нос
    b.box((0, -6.05, 7.6), (3.4, 0.8, 0.5))  # надбровье
    for s in (-1, 1):
        b.box((s * 1.87, -5.5, 7.0), (0.2, 1.05, 0.42), rx=-15, mat=DARK)  # миндалевидный глаз
        b.spike((s * 1.3, -4.0, 8.05), (s * 1.7, -3.8, 10.1), 1.5, 0.7)  # ухо
        for k, z in enumerate((7.4, 6.4, 5.5)):  # щёчная шерсть
            b.spike((s * 1.8, -4.2 + 0.3 * k, z - 0.7), (s * (3.0 - 0.2 * k), -3.2 + 0.3 * k, z - 1.3), 0.9, 0.7)
    # воротник и грива: шипы вокруг шеи и по спине
    for k in range(9):
        a = math.radians(-100 + k * 25)
        p = V(math.cos(a) * 1.8, -2.5, 5.3 + math.sin(a) * 1.5)
        b.spike(p, p + V(math.cos(a) * 1.4, 0.6, math.sin(a) * 1.2 - 0.5), 1.1, 0.8)
    for y, z, h in ((-3.2, 7.0, 1.3), (-2.0, 6.5, 1.5), (-0.8, 6.0, 1.2), (0.6, 5.9, 0.9)):
        b.spike((0, y, z), (0, y + 0.7, z + h), 1.0, 0.8)
    for s in (-1, 1):
        x = s * 1.45
        S, E, W = V(x, -2.2, 4.0), V(x, -1.5, 2.2), V(x, -2.2, 0.85)
        b.bar(S, E, 1.4, 1.6)
        b.bar(E, W, 1.15, 1.2)
        b.box((x, -2.45, 0.35), (1.35, 1.7, 0.7))
        b.claws((x, -3.3, 0.35), s, n=4, spread=0.3, length=0.35, w=0.28)
        K, A, Tt = V(x, 2.1, 2.4), V(x, 3.6, 1.4), V(x, 3.2, 0.5)
        b.box((x, 2.8, 3.7), (1.55, 2.4, 2.6), rx=-15)
        b.bar(K, A, 1.15, 1.2)
        b.bar(A, Tt, 1.05, 1.05)
        b.box((x, 3.0, 0.35), (1.35, 1.7, 0.7))
        b.claws((x, 2.15, 0.35), s, n=4, spread=0.3, length=0.35, w=0.28)
    # пушистый хвост назад, кончик вверх
    tail = [V(0, 4.0, 5.3), V(0, 5.8, 4.9), V(0, 7.6, 4.7), V(0, 9.0, 5.3)]
    b.chain(tail, [1.3, 1.6, 1.3])
    for i, (y, z) in enumerate(((6.0, 5.6), (7.5, 5.5), (8.6, 5.9))):
        b.spike((0, y, z), (0, y + 0.8, z + 1.0 - 0.1 * i), 0.8, 0.7)
    b.spike((0, 9.0, 5.3), (0, 10.4, 6.4), 0.9)


def dome(b, c, rx, ry, rz, n=8, rings=(0, 26, 52, 76)):
    """Граненый купол-панцирь: кольца плоских граней + крышка. Возвращает центры и нормали граней."""
    c = Vector(c)
    pts = []
    for ph in rings:
        a = math.radians(ph)
        pts.append([c + V(math.cos(t) * math.cos(a) * rx, math.sin(t) * math.cos(a) * ry, math.sin(a) * rz)
                    for t in [2 * math.pi * (k + 0.5) / n for k in range(n)]])
    tmp = bmesh.new()
    vv = [[tmp.verts.new(p) for p in ring] for ring in pts]
    facets = []
    for r in range(len(vv) - 1):
        for k in range(n):
            q = [vv[r][k], vv[r][(k + 1) % n], vv[r + 1][(k + 1) % n], vv[r + 1][k]]
            tmp.faces.new(q)
            cc = sum((v.co for v in q), Vector()) / 4
            nn = (q[1].co - q[0].co).cross(q[3].co - q[0].co).normalized()
            facets.append((r, cc, nn))
    tmp.faces.new(vv[-1])
    tmp.faces.new(vv[0][::-1])
    b._merge(tmp, GREY)
    return facets, c + V(0, 0, math.sin(math.radians(rings[-1])) * rz)


def turtle(b):
    # панцирь: толстый обод-навес, граненый купол, пластрон снизу
    b.box((0, 0.2, 2.55), (9.2, 10.6, 1.1))  # обод
    b.box((0, 0.2, 1.75), (7.0, 8.4, 0.7))  # пластрон
    facets, top = dome(b, (0, 0.2, 3.05), 4.25, 4.95, 3.5)
    # шестиугольные щитки ровным узором: на каждой грани + крышка
    b.hexp(top, (0, 0, 1), 1.35, 0.28)
    for r, cc, nn in facets:
        b.hexp(cc, nn, (1.25, 1.05, 0.8)[r], 0.26)
    # кристаллы: большой в центре, малые на среднем кольце через грань
    b.gem(top + V(0, 0, 1.2), (0, 0, 1), 3.0, 1.4)
    for r, cc, nn in facets:
        if r == 1 and round(math.degrees(math.atan2(cc.y - 0.2, cc.x))) % 90 != 0:
            b.gem(cc + nn * 0.5, nn + V(0, 0, 0.6), 1.6, 0.75)
    # шея из-под панциря, крупная голова с клювом, глаз сбоку (без «пятачка»)
    b.bar((0, -3.8, 2.1), (0, -5.0, 2.8), 2.0, 2.0)
    b.box((0, -6.3, 3.4), (3.2, 3.0, 2.8))
    b.box((0, -7.05, 4.85), (3.1, 1.4, 0.5))  # надбровье
    b.box((0, -8.05, 3.2), (2.2, 0.9, 1.4))  # клюв
    b.box((0, -8.4, 2.55), (1.4, 0.55, 0.6))  # крючок клюва
    for s in (-1, 1):
        b.box((s * 1.62, -6.9, 3.9), (0.2, 0.8, 0.75), mat=DARK)
    # лапы-тумбы с локтем, задние стопоходящие
    for s in (-1, 1):
        x = s * 3.5
        b.bar((s * 2.8, -2.6, 2.3), (x, -3.0, 1.35), 2.2, 2.2)  # плечо → локоть
        b.bar((x, -3.0, 1.35), (x, -3.2, 0.45), 2.3, 2.3)  # предплечье
        b.box((x, -3.45, 0.3), (2.6, 2.8, 0.6))
        b.claws((x, -4.85, 0.3), s, spread=0.7, length=0.45, w=0.45)
        b.bar((s * 2.8, 3.0, 2.3), (x, 3.3, 1.3), 2.3, 2.3)  # бедро → колено
        b.bar((x, 3.3, 1.3), (x, 3.4, 0.45), 2.3, 2.3)
        b.box((x, 3.2, 0.3), (2.6, 3.2, 0.6))  # стопа целиком на земле
        b.claws((x, 1.55, 0.3), s, spread=0.7, length=0.4, w=0.45)
    b.bar((0, 5.2, 2.0), (0, 6.6, 1.4), 1.1, 1.0)  # хвост
    b.spike((0, 6.8, 1.35), (0, 7.6, 1.0), 0.9)


def golem(b):
    for s in (-1, 1):
        x = s * 1.8
        b.box((x, 0.2, 3.2), (2.1, 2.3, 1.8))  # бедро
        b.box((x, -0.3, 2.3), (2.2, 2.3, 0.8))  # колено вперёд
        b.box((x, 0.0, 1.35), (2.0, 2.2, 1.8))  # голень
        b.box((x, -0.4, 0.4), (2.4, 3.0, 0.8))  # стопа целиком
    b.box((0, 0.2, 4.4), (4.8, 3.2, 1.6))  # таз
    b.box((0, 0.2, 5.5), (3.8, 3.0, 1.2))  # талия
    b.box((0, 0.0, 7.4), (6.6, 4.4, 3.2), rx=-5)  # грудь бочкой, глубокая
    # голова вперёд, низко между плеч; надбровный камень, глаза, челюсть
    b.box((0, -1.6, 9.3), (3.8, 3.2, 3.2))
    b.box((0, -3.3, 10.15), (4.0, 0.9, 0.8))
    b.box((0, -2.9, 8.05), (3.2, 1.4, 0.9))
    for s in (-1, 1):
        b.box((s * 0.85, -3.25, 9.45), (0.85, 0.2, 0.6), mat=DARK)
    for s in (-1, 1):
        x = s * 3.6
        b.box((x, 0.0, 8.6), (2.8, 3.4, 2.4))  # плечо-наплечник
        S, E, W = V(s * 4.1, 0.0, 7.8), V(s * 4.5, 0.4, 5.1), V(s * 4.5, -1.0, 3.2)
        b.bar(S, E, 2.0, 2.1)  # плечо → локоть назад
        b.bar(E, W, 2.4, 2.5)  # массивное предплечье
        b.box((s * 4.5, -1.2, 2.2), (2.6, 2.6, 2.0))  # кулак
        b.box((s * 4.5, -2.55, 2.4), (2.2, 0.3, 1.3))  # костяшки
        # дерево растёт из плеча: корни по камню, короткий толстый ствол, широкая крона
        root = V(s * 3.5, 0.3, 9.75)
        for a in (0, 120, 240):
            r = math.radians(a)
            b.bar(root, root + V(math.cos(r) * 1.1, math.sin(r) * 1.0, -0.35), 0.5, 0.45)
        top = V(s * 3.7, 0.4, 10.6)
        b.bar(root, top, 1.1, 1.1)
        b.bar(top - V(0, 0, 0.5), top + V(s * 1.1, -0.2, 0.2), 0.5, 0.5)
        b.box(top + V(0, 0, 0.55), (3.8, 3.6, 1.2))
        b.box(top + V(-s * 0.3, -0.1, 1.4), (2.6, 2.4, 0.8))


CREATURES = {
    "dragon_fire": lambda b: dragon(b, "fire"),
    "dragon_shadow": lambda b: dragon(b, "shadow"),
    "griffin": griffin,
    "turtle": turtle,
    "golem": golem,
    "wolf": wolf,
}


def build(name):
    b = T()
    CREATURES[name](b)
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    me = bpy.data.meshes.new(name)
    b.bm.to_mesh(me)
    b.bm.free()
    me.materials.append(AB.material("grey", (0.6, 0.6, 0.62)))
    me.materials.append(AB.material("dark", (0.12, 0.12, 0.14)))
    me.materials.append(AB.material("membrane", (0.42, 0.42, 0.45)))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    pm = bpy.data.meshes.new("ground")
    pm.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    pm.materials.append(AB.material("ground", (0.12, 0.125, 0.14)))
    g = bpy.data.objects.new("ground", pm)
    bpy.context.scene.collection.objects.link(g)
    return ob, len(me.polygons)


def render(name, out):
    sc = AB.setup()
    sc.render.resolution_x, sc.render.resolution_y = 800, 600
    ob, faces = build(name)
    lo, hi = AB.bounds(ob)
    c = (lo + hi) / 2
    ext = hi - lo
    os.makedirs(out, exist_ok=True)
    scale = max(ext.x, ext.y, ext.z * 4 / 3) * 1.08  # один масштаб на все виды, как на развороте
    r90 = math.radians(90)
    views = {
        "front": ((c.x, c.y - 60, c.z), (r90, 0, 0)),
        "side": ((c.x + 60, c.y, c.z), (r90, 0, r90)),
        "back": ((c.x, c.y + 60, c.z), (r90, 0, math.radians(180))),
    }
    for vname, (loc, rot) in views.items():
        cam = AB.camera(sc, loc, rot=rot, ortho=scale)
        sc.render.filepath = os.path.join(out, vname + ".png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam)
    d = Vector((0.62, -0.7, 0.42)).normalized()
    cam = AB.camera(sc, c + d * 80, target=c, ortho=scale * 1.06)
    sc.render.filepath = os.path.join(out, "q34.png")
    bpy.ops.render.render(write_still=True)
    info = {"faces": faces, "height": round(hi.z, 2), "length": round(ext.y, 2), "width": round(ext.x, 2)}
    with open(os.path.join(out, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print("TURN_OK", name, faces, info["height"], info["length"], info["width"])


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0]
    names = list(CREATURES) if len(argv) < 2 or argv[1] == "all" else argv[1].split(",")
    for n in names:
        render(n, os.path.join(out_dir, n))
