"""Общий набор для мешей каньона зон 1–4 (LEVELS_VIDEO_SPEC §8-2): прямоугольная сетка ячеек → меши по цвету.

Модель — трёхмерная сетка с произвольными границами ячеек по каждой оси (`Grid`): у ячейки номер материала
(0 — воздух, > 0 — материал, < 0 — воздух «выемки»: грани вокруг неё получают материал −m, так дыра в стене
становится настоящим углублением с тёмным дном и стенками). Из сетки строятся грани между твёрдым и воздухом,
сливаются жадно в прямоугольники одного материала, T-стыки убираются (точки соседних граней вставляются в рёбра,
трещин между деталями нет), многоугольники бьются на треугольники. Внутренних граней нет вовсе, поэтому
совпадающих граней у разных деталей тоже нет (правило CLAUDE.md, FaceCheck). UV — в стадах по проекции грани
(LegoSquares на MeshPart всё равно ложится своей проекцией, BUGS.md; UV оставлены для порядка).

Координаты — игры, локальные: X поперёк (стена каньона справа, грань на +X), Y вверх от верха пола зоны,
Z вдоль (вход в зону z = 0, взгляд в −Z). В Blender точка переводится как в floorkit: (x, y, z) → (−x, z, y);
FBX — floorkit.export_fbx (те же оси, что у этажей); цвета вершин (атрибут «Col», если есть) пишутся в sRGB, как
у этажей (BUGS.md: Roblox умножает их на Color MeshPart). Зависит от bpy, bmesh, numpy (Blender 5.2).
"""

import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Vector

KEY = 1000.0  # точность сварки вершин: 0.001 стада


def P(x, y, z):
    return Vector((-x, z, y))


def rgb(code):
    return tuple(int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))


def merge_edges(vals, tol=0.03):
    v = np.sort(np.asarray(vals, float))
    out = [v[0]]
    for a in v[1:]:
        if a - out[-1] > tol:
            out.append(a)
    return np.array(out)


class Grid:
    """Сетка ячеек: edges — границы по x, y, z; mat — материал ячейки (int16)."""

    def __init__(self, xs, ys, zs, tol=0.03):
        self.e = [merge_edges(xs, tol), merge_edges(ys, tol), merge_edges(zs, tol)]
        self.c = [(e[:-1] + e[1:]) / 2 for e in self.e]
        self.shape = tuple(len(e) - 1 for e in self.e)
        self.mat = np.zeros(self.shape, np.int16)

    def near(self, axis, v):
        e = self.e[axis]
        return int(np.argmin(np.abs(e - v)))

    def sl(self, axis, a0, a1):
        a0, a1 = sorted((a0, a1))
        i0, i1 = self.near(axis, a0), self.near(axis, a1)
        return slice(i0, max(i1, i0))

    def box(self, x0, x1, y0, y1, z0, z1):
        return self.sl(0, x0, x1), self.sl(1, y0, y1), self.sl(2, z0, z1)

    def centers(self):
        return np.meshgrid(self.c[0], self.c[1], self.c[2], indexing="ij")

    def paint(self, b, m, mode="paint"):
        """paint — только твёрдые ячейки; add — только воздух; set — все; carve — твёрдые в выемку (−m)."""
        sub = self.mat[b]
        if mode == "paint":
            sub[sub > 0] = m
        elif mode == "add":
            sub[sub <= 0] = m
        elif mode == "set":
            sub[...] = m
        elif mode == "carve":
            sub[sub > 0] = -m
        self.mat[b] = sub


def _greedy(arr):
    nu, nv = arr.shape
    done = np.zeros(arr.shape, bool)
    out = []
    for u, v in np.argwhere(arr > 0):
        if done[u, v]:
            continue
        m = arr[u, v]
        v1 = v + 1
        while v1 < nv and arr[u, v1] == m and not done[u, v1]:
            v1 += 1
        u1 = u + 1
        while u1 < nu and np.all(arr[u1, v:v1] == m) and not done[u1, v:v1].any():
            u1 += 1
        done[u:u1, v:v1] = True
        out.append((u, u1, v, v1, int(m)))
    return out


AXES = {0: (1, 2), 1: (0, 2), 2: (0, 1)}


def faces(grid, skip=()):
    """Прямоугольники граней: [(mat, axis, dir, [4 угла (x, y, z)])]. skip — {(axis, dir)} граней на краю сетки,
    которые не строятся (например, низ стены под полом: (1, -1))."""
    m = grid.mat
    solid = m > 0
    quads = []
    for a in range(3):
        n = m.shape[a]
        for d in (-1, 1):
            nb = np.zeros_like(m)
            src = [slice(None)] * 3
            dst = [slice(None)] * 3
            if d == 1:
                dst[a], src[a] = slice(0, n - 1), slice(1, n)
            else:
                dst[a], src[a] = slice(1, n), slice(0, n - 1)
            nb[tuple(dst)] = m[tuple(src)]
            face = solid & (nb <= 0)
            if (a, d) in skip:
                edge = [slice(None)] * 3
                edge[a] = n - 1 if d == 1 else 0
                face[tuple(edge)] = False
            fm = np.where(nb < 0, -nb, m) * face
            mm = np.moveaxis(fm, a, 0)
            ua, va = AXES[a]
            eu, ev, ea = grid.e[ua], grid.e[va], grid.e[a]
            for i in np.nonzero(mm.reshape(n, -1).any(1))[0]:
                plane = ea[i + 1] if d == 1 else ea[i]
                for u0, u1, v0, v1, mat in _greedy(mm[i]):
                    corners = []
                    for uu, vv in ((eu[u0], ev[v0]), (eu[u1], ev[v0]), (eu[u1], ev[v1]), (eu[u0], ev[v1])):
                        p = [0.0, 0.0, 0.0]
                        p[a], p[ua], p[va] = plane, uu, vv
                        corners.append(tuple(p))
                    # обход против часовой, глядя снаружи: базис (u, v) даёт нормаль +a у осей x и z, −a у y
                    flip = (d == 1) != (a != 1)
                    if flip:
                        corners.reverse()
                    quads.append((mat, a, d, corners))
    return quads


def _k(p):
    return tuple(int(round(c * KEY)) for c in p)


def polygons(quads):
    """Убирает T-стыки: в каждое ребро прямоугольника вставляются вершины других граней, лежащие на нём."""
    lines = {}
    for _, _, _, cs in quads:
        for p in cs:
            k = _k(p)
            for ax in range(3):
                key = (ax,) + tuple(k[j] for j in range(3) if j != ax)
                lines.setdefault(key, set()).add(k[ax])
    sorted_lines = {key: sorted(s) for key, s in lines.items()}
    out = []
    for mat, a, d, cs in quads:
        poly = []
        for i in range(4):
            p, q = _k(cs[i]), _k(cs[(i + 1) % 4])
            poly.append(p)
            ax = next(j for j in range(3) if p[j] != q[j])
            key = (ax,) + tuple(p[j] for j in range(3) if j != ax)
            vals = sorted_lines.get(key, [])
            lo, hi = sorted((p[ax], q[ax]))
            mids = [v for v in vals if lo < v < hi]
            if p[ax] > q[ax]:
                mids.reverse()
            for v in mids:
                r = list(p)
                r[ax] = v
                poly.append(tuple(r))
        out.append((mat, a, [tuple(c / KEY for c in pt) for pt in poly]))
    return out


def build_objects(polys, names, coll=None):
    """Меши по материалам: names = {mat: имя объекта}. Возвращает {mat: объект}. Треугольники, UV «UVMap» в стадах."""
    objs = {}
    for mat in sorted({p[0] for p in polys}):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        verts = {}
        failed = 0
        for pm, a, pts in polys:
            if pm != mat:
                continue
            vs = []
            for pt in pts:
                k = _k(pt)
                if k not in verts:
                    verts[k] = bm.verts.new(P(*pt))
                vs.append(verts[k])
            try:
                f = bm.faces.new(vs)
            except ValueError:
                failed += 1
                continue
            ua, va = AXES[a]
            for loop, pt in zip(f.loops, pts):
                loop[uvl].uv = (pt[ua], pt[va])
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="EAR_CLIP")
        # вырожденные треугольники (точки на одной прямой) убрать
        bad = [f for f in bm.faces if f.calc_area() < 1e-7]
        if bad:
            bmesh.ops.delete(bm, geom=bad, context="FACES_ONLY")
        if failed:
            print(f"WARN {names[mat]}: {failed} граней не построено")
        me = bpy.data.meshes.new(names[mat])
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(names[mat], me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        objs[mat] = ob
    return objs


def game_bounds(ob):
    vs = [v.co for v in ob.data.vertices]
    g = np.array([(-v.x, v.z, v.y) for v in vs])
    lo, hi = g.min(0), g.max(0)
    return (lo + hi) / 2, hi - lo


def tris(ob):
    ob.data.calc_loop_triangles()
    return len(ob.data.loop_triangles)


def export_fbx(objs, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="STRIP",
                             use_mesh_modifiers=False, bake_space_transform=False, colors_type="SRGB")


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ---- воксельная лепка (растения) -------------------------------------------------------------------------------


class Vox:
    """Модель из кубиков шага v на прямоугольной сетке: формы считаются по центрам ячеек решётки шага v, бруски
    (box) добавляют свои границы, поэтому мелкие детали (окошко фонаря, кольца ствола) не обязаны лежать на решётке.
    Порядок операций важен: позже — поверх."""

    def __init__(self, v, lo, hi):
        self.v, self.lo, self.hi = v, np.array(lo, float), np.array(hi, float)
        self.ops = []
        self.extra = [[], [], []]

    def _lattice(self, axis):
        a0, a1 = self.lo[axis], self.hi[axis]
        n = int(math.ceil((a1 - a0) / self.v - 1e-6))
        return [a0 + i * self.v for i in range(n + 1)]

    def shape(self, fn, m, mode="set"):
        """fn(x, y, z) → bool по центрам ячеек решётки (массивы numpy)."""
        self.ops.append(("shape", fn, m, mode))

    def box(self, x0, x1, y0, y1, z0, z1, m, mode="set"):
        for ax, (a, b) in enumerate(((x0, x1), (y0, y1), (z0, z1))):
            self.extra[ax] += [a, b]
        self.ops.append(("box", (x0, x1, y0, y1, z0, z1), m, mode))

    def grid(self):
        g = Grid(*[self._lattice(ax) + self.extra[ax] for ax in range(3)], tol=0.02)
        # центр ячейки решётки, в которой лежит центр ячейки сетки: формы не дробятся от лишних границ
        lc = []
        for ax in range(3):
            c = g.c[ax]
            lc.append(self.lo[ax] + (np.floor((c - self.lo[ax]) / self.v) + 0.5) * self.v)
        X, Y, Z = np.meshgrid(lc[0], lc[1], lc[2], indexing="ij")
        for kind, arg, m, mode in self.ops:
            if kind == "shape":
                mask = arg(X, Y, Z)
                cur = g.mat
                if mode == "set":
                    cur[mask] = m
                elif mode == "paint":
                    cur[mask & (cur > 0)] = m
                elif mode == "add":
                    cur[mask & (cur <= 0)] = m
                elif mode == "cut":
                    cur[mask] = 0
            else:
                b = g.box(*arg)
                if mode == "cut":
                    g.mat[b] = 0
                else:
                    g.paint(b, m, mode)
        return g
