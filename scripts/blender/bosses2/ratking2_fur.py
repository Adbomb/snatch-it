"""Крысиный король (босс 3, D142): шерсть и белый воротник прядями («Урок шерсти пса», docs/CREATURE_QUALITY.md).

Каждая прядь — свой мазок: корень на поверхности, путь вдоль роста шерсти по граням, острый конец; тон берётся в корне и держится до
конца. Верхние пряди ложатся на корни нижних, под концом — короткая тень. Всё пишется в одну картинку: у каждой меховой грани своё
место в ней (атрибут углов fur_uv), материал читает оттуда цвет. Способ — из dog2_fur.py; здесь свои масти, рост шерсти и тона.
Окружение: FUR_PX — точек картинки на стад модели (130; для проб 70).
Зависит от: ratking2_forms.py, art_style.py, numpy.
"""

import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree
from mathutils.bvhtree import BVHTree

from boss_parts2 import S
from ratking2_forms import GROUND, KP, LOCKS, MID, back

PX = float(os.environ.get("FUR_PX", 130))
#        тёмный    средний   основа    светлый (верхние грани, концы)
PAL = {"fur": ("2B201B", "5A483D", "877263", "B8A392"), "furM": ("4A3A31", "7E6A5C", "A69080", "CDB8A5"), "furB": ("2B201B", "5A483D", "877263", "B8A392"),
       "furN": ("1B130F", "35281F", "57453A", "7C6758"), "furE": ("392B24", "675347", "8E786A", "B7A292"), "white": ("8C7C6B", "BCAE9B", "E3DACA", "FBF6EC")}
#        длина (от, до), ширина (от, до) в стадах, доля ярких прядей, сколько видно остальные
STRAND = {"fur": ((0.16, 0.38), (0.05, 0.115), 0.4, 0.4), "furM": ((0.24, 0.5), (0.04, 0.085), 0.36, 0.42), "furB": ((0.18, 0.38), (0.04, 0.085), 0.35, 0.4),
          "furN": ((0.2, 0.42), (0.05, 0.11), 0.2, 0.35), "furE": ((0.12, 0.26), (0.035, 0.075), 0.15, 0.25), "white": ((0.26, 0.6), (0.06, 0.14), 0.24, 0.3)}
KEYS = tuple(PAL)
STOPS = np.array((0.5, 0.15, -0.25, -1.3), np.float32)  # тёмный … светлый
_T = np.random.default_rng(11).random((32, 32, 32)).astype(np.float32) * 2 - 1
_PAL = {k: np.array([S.rgb(c) for c in row], np.float32) for k, row in PAL.items()}


def noise(p, f, seed=0.0):
    """Плавный шум −1…1."""
    p = np.atleast_2d(p) * f + np.array((seed * 3.17 + 50, seed * 1.71 + 50, seed * 5.3 + 50))
    i = np.floor(p).astype(int)
    t = p - i
    t = t * t * (3 - 2 * t)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                out = out + w * _T[(i[:, 0] + a) % 32, (i[:, 1] + b) % 32, (i[:, 2] + c) % 32]
    return out


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grow(key, part, p, n):
    """Направление роста шерсти (студы: вбок, назад, вверх), ещё не прижато к грани."""
    x, c, r = back(p)
    s = 1 if x > 0 else -1
    if part == "Jaw":
        return Vector((0.15 * s, 0.35, -1))
    if key == "furM":
        return Vector((0.12 * s, 1, 0.55 if n.z > 0.4 else -0.25 - 0.4 * min(1, max(0, (r - 570) / 25))))
    if key == "furB":
        return Vector((0.9 * s, 0.6, 0.65))
    if key == "furE":
        return Vector((0.5 * s, 0.7, 0.25 - (r - 505) / 60))
    if key == "furN":
        return Vector((0.1 * s, -0.1, -1))
    if key == "white":
        k = min(1, max(0, (c - 1640) / 90))
        return Vector((x / 150, 0.75 * k + 0.05, -0.35 - 0.65 * min(1, max(0, (r - 545) / 40)))) if c > 1600 else Vector((0.25 * s, -0.25, -1))
    if n.y < -0.45 and r < 530 and abs(x) < 45:  # лоб
        return Vector((0.35 * s * min(1, abs(x) / 15), 0.25, 1))
    if c > 1622:
        return Vector((x / 90, 0.5, -1))
    return Vector((0.35 * s, 1, -0.2 - 0.5 * min(1, max(0, (r - 530) / 50))))


def tone_at(key, part, p):
    """Светлота в точке: меньше −0,25 — светлое, больше 0,15 — тёмное."""
    p = np.atleast_2d(p)
    x, c, r = p[:, 0] / KP, p[:, 1] / KP + MID, GROUND - p[:, 2] / KP
    ax = np.abs(x)
    big = noise(p, 1.6, 3)
    if part == "Jaw":
        return -0.02 + 0.25 * big + 0.3 * step(c, 1500, 1535) - 0.3 * step(r, 622, 642)
    if key == "furM":
        v = -0.35 + 0.22 * big - 0.45 * step(ax, 15, 7) * step(r, 562, 548) + 0.55 * step(r, 586, 599) + 0.35 * step(c, 1500, 1530)
        v = v + 0.5 * np.exp(-((ax - 19) / 4.5) ** 2) * step(r, 568, 552)  # борозда между спинкой носа и подушкой
        for k in range(3):  # ямки, откуда растут усы
            v = v + 0.25 * np.exp(-(((c - 1476 - k) / 5) ** 2 + ((r - 569.5 - k * 6.8) / 2.6) ** 2)) * (ax > 22)
        return v
    if key == "furB":
        low = np.interp(ax, (3, 13, 27, 42, 55, 72), (533.5, 537.5, 532, 523, 513, 499))  # нижний край: в тени, выше — цвет лба
        return -0.6 + 0.25 * big + 0.75 * np.exp(-((ax - 4.5) / 2.2) ** 2) + 0.3 * step(ax, 40, 58) + 0.6 * step(r, low - 7, low)
    if key == "furN":
        return 0.25 + 0.35 * big
    if key == "furE":
        return -0.1 + 0.3 * big + 0.35 * step(ax, 76, 62)
    if key == "white":
        return -0.5 + 0.35 * big + 0.55 * step(r, 612, 645) + 0.35 * step(ax, 84, 66) * step(c, 1640, 1600)
    v = 0.02 + 0.4 * big
    v = v - 0.75 * step(r, 530, 512) * step(c, 1575, 1530) * step(ax, 58, 40)  # лоб светлее
    eye = np.sqrt(((ax - 34) / 26) ** 2 + ((r - 535) / 15) ** 2)
    v = v + 0.75 * step(eye, 1.25, 0.85) * step(c, 1552, 1540)
    for k, w in ((0, 1.4), (7, 1.3), (14, 1.2)):  # складки над переносицей
        v = v + 0.7 * np.exp(-((ax - k - (528 - r) * 0.1) / w) ** 2) * step(r, 504, 514) * step(c, 1535, 1515)
    return v + 0.35 * step(r, 572, 592)


def tone(key, v, sharp=True):
    q = np.interp(-np.atleast_1d(v) * 0.8, -STOPS, np.arange(4.0))
    if sharp:
        q = np.floor(q) + step(q - np.floor(q), 0.3, 0.7)
    return np.stack([np.interp(q, np.arange(4.0), _PAL[key][:, i]) for i in range(3)], -1).astype(np.float32)


def masses(obj, a):
    """Меховые грани по массам: связный кусок одной части — одна масса, клок — сам по себе. Возвращает [(грани, клок или None)]."""
    me, keys = obj.data, list(a.colors)
    tree = kdtree.KDTree(len(LOCKS) or 1)
    for i, (_, t) in enumerate(LOCKS):
        tree.insert(t, i)
    tree.balance()
    faces = [f for f in me.polygons if keys[f.material_index] in KEYS]
    up = {}

    def root(i):
        while up.setdefault(i, i) != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    spot = {}
    for f in faces:  # совпавшие вершины разных красок одной части — одна масса
        ids = [spot.setdefault((a.face_groups[f.index], *(round(q, 3) for q in me.vertices[v].co)), v) for v in f.vertices]
        for v in ids[1:]:
            up[root(v)] = root(ids[0])
    out = {}
    for f in faces:
        part = a.face_groups[f.index]
        r = root(spot[(part, *(round(q, 3) for q in me.vertices[f.vertices[0]].co))])
        out.setdefault(r, []).append((f, part, keys[f.material_index]))
    res = []
    for rows in out.values():
        own = None
        for f, _, _ in rows:
            for v in f.vertices:
                _, i, d = tree.find(me.vertices[v].co)
                if d is not None and d < 1e-4:
                    own = i
        res.append((rows, own if len(rows) < 16 else None))
    return res, faces


def pack(rects, side):
    """Полки: места прямоугольников (ширина, высота) в квадрате side."""
    spot, x, y, h = {}, 0, 0, 0
    for i in sorted(rects, key=lambda i: -rects[i][1]):
        w, q = rects[i]
        if x + w > side:
            x, y, h = 0, y + h, 0
        if y + q > side:
            return None
        spot[i], x, h = (x, y), x + w, max(h, q)
    return spot


def paint(obj, a):
    """Рисует картинку шерсти, ставит fur_uv; возвращает изображение или None."""
    me = obj.data
    group, faces = masses(obj, a)
    if not faces:
        return None
    axes, rects, pad = {}, {}, 3
    for f in faces:
        n = f.normal.copy()
        pts = [me.vertices[i].co for i in f.vertices]
        e = max((pts[i] - pts[i - 1] for i in range(len(pts))), key=lambda q: q.length).normalized()
        b = n.cross(e)
        u, v = [p.dot(e) for p in pts], [p.dot(b) for p in pts]
        axes[f.index] = (n, e, b, min(u), min(v), pts[0].dot(n))
        rects[f.index] = (int((max(u) - min(u)) * PX) + 2 * pad + 2, int((max(v) - min(v)) * PX) + 2 * pad + 2)
    side = next(s for s in (512, 1024, 1536, 2048, 3072, 4096, 6144) if pack(rects, s))
    spot = pack(rects, side)
    attr = me.attributes.new("fur_uv", "FLOAT_VECTOR", "CORNER")
    for f in faces:
        n, e, b, u0, v0, _ = axes[f.index]
        for li in f.loop_indices:
            p = me.vertices[me.loops[li].vertex_index].co
            attr.data[li].vector = ((spot[f.index][0] + pad + (p.dot(e) - u0) * PX) / side, (spot[f.index][1] + pad + (p.dot(b) - v0) * PX) / side, 0)
    colour = np.zeros((side * side, 4), np.float32)
    colour[:, 3] = 1
    total = sum(mass(me, rows, own, axes, spot, rects, pad, side, colour, np.random.default_rng(100 + m)) for m, (rows, own) in enumerate(group))
    img = bpy.data.images.new("king_fur", side, side, alpha=False)
    img.pixels.foreach_set(np.clip(colour, 0, 1).ravel())
    print("D107_FUR прядей", total, "граней", len(faces), "картинка", side)
    return img


def texels(rows, axes, spot, rects, pad, side, me):
    """Точки картинки под гранями массы: место, нормаль, номер в картинке, номер строки."""
    pos, nrm, idx, own = [], [], [], []
    for j, (f, _, _) in enumerate(rows):
        n, e, b, u0, v0, d = axes[f.index]
        w, h = rects[f.index]
        X, Y = np.meshgrid(np.arange(w), np.arange(h))
        u, v = (X.ravel() + 0.5 - pad) / PX + u0, (Y.ravel() + 0.5 - pad) / PX + v0
        q = [(p.dot(e), p.dot(b)) for p in (me.vertices[i].co for i in f.vertices)]
        keep = np.ones(len(u), bool)
        for i in range(len(q)):
            (ax, ay), (bx, by) = q[i - 1], q[i]
            ln = math.hypot(bx - ax, by - ay) or 1
            keep &= ((bx - ax) * (v - ay) - (by - ay) * (u - ax)) / ln > -(pad - 0.4) / PX
        u, v = u[keep], v[keep]
        pos.append(u[:, None] * np.array(e) + v[:, None] * np.array(b) + d * np.array(n))
        nrm.append(np.tile(np.array(n), (len(u), 1)))
        idx.append((spot[f.index][1] + Y.ravel()[keep]) * side + spot[f.index][0] + X.ravel()[keep])
        own.append(np.full(len(u), j))
    return np.concatenate(pos).astype(np.float32), np.concatenate(nrm).astype(np.float32), np.concatenate(idx), np.concatenate(own)


def flow(rows, j, p, n, way):
    d = Vector(way) if way is not None else grow(rows[j][2], rows[j][1], p, n)
    d = d - n * d.dot(n)
    if d.length < 0.05:
        d = Vector((0, 0.4, -1)) - n * Vector((0, 0.4, -1)).dot(n)
    return d.normalized()


def roots(rows, me, rng, way):
    """Корни прядей: случайно по площади, не ближе доли длины вдоль роста и доли ширины поперёк."""
    tri = []
    for j, (f, _, _) in enumerate(rows):
        p = [me.vertices[i].co for i in f.vertices]
        for i in range(1, len(p) - 1):
            tri.append((j, p[0], p[i], p[i + 1], (p[i] - p[0]).cross(p[i + 1] - p[0]).length / 2))
    area = np.array([t[4] for t in tri])
    if area.sum() < 1e-6:
        return []
    (l0, l1), (w0, w1), _, _ = STRAND[rows[0][2]]
    la, lb = 0.33 * (l0 + l1) / 2, 0.66 * (w0 + w1) / 2
    count = int(area.sum() / (la * lb) * 5) + 6
    got, P, k = [], np.empty((count, 3)), 0
    for i in rng.choice(len(tri), count, p=area / area.sum()):
        j, p0, p1, p2, _ = tri[i]
        r1, r2 = math.sqrt(rng.random()), rng.random()
        p = p0 * (1 - r1) + p1 * (r1 * (1 - r2)) + p2 * (r1 * r2)
        n = rows[j][0].normal
        d = flow(rows, j, p, n, way)
        if k:
            q, b = P[:k] - np.array(p), n.cross(d)
            if (((q @ np.array(d)) / la) ** 2 + ((q @ np.array(b)) / lb) ** 2 + ((q @ np.array(n)) / lb) ** 2).min() < 1:
                continue
        P[k] = p
        got.append((j, p, d))
        k += 1
    return got


def trace(tree, rows, j, p, n, d, length, turn, curl, way, segs=6):
    """Путь пряди по поверхности: шаг вдоль роста, прижать к ближайшей грани; за острое ребро не идёт."""
    P, N = [p.copy()], [n.copy()]
    for i in range(segs):
        g = Matrix.Rotation(turn + curl * i / segs, 3, n) @ flow(rows, j, p, n, way)
        q, m, _, _ = tree.find_nearest(p + g * length / segs)
        if q is None or m.dot(n) < 0.25 or (q - p).length < length / segs * 0.25:
            break
        p, n = q, m
        P.append(p.copy())
        N.append(n.copy())
    return P, N


def value(rows, j, own, p):
    """Тон с учётом клока: тёмный корень, светлый кончик."""
    _, part, key = rows[j]
    v = tone_at(key, part, p)
    if own is None:
        return v
    r, t = (np.array(q) for q in LOCKS[own])
    k = np.clip((np.atleast_2d(p) - r) @ (t - r) / ((t - r) @ (t - r)), 0, 1)
    return 0.5 * v + (0.42 - 1.15 * k if key != "white" else 0.35 - 0.95 * k)


def mass(me, rows, own, axes, spot, rects, pad, side, colour, rng):
    pos, nrm, idx, at = texels(rows, axes, spot, rects, pad, side, me)
    if not len(pos):
        return 0
    way = (Vector(LOCKS[own][1]) - Vector(LOCKS[own][0])).normalized() if own is not None else None
    col = np.empty((len(pos), 3), np.float32)
    fz = np.array([f.normal.z for f, _, _ in rows], np.float32)
    for j in range(len(rows)):  # спокойная основа: тот же тон, но без прядей
        k = at == j
        if k.any():
            col[k] = tone(rows[j][2], value(rows, j, own, pos[k]) - 0.3 * fz[j], False) * 0.92
    cell, lo = 0.12, pos.min(0) - 0.01
    ij = ((pos - lo) / cell).astype(int)
    dim = ij.max(0) + 1
    code = ij[:, 0] + dim[0] * (ij[:, 1] + dim[1] * ij[:, 2])
    order = np.argsort(code, kind="stable")
    start = np.searchsorted(code[order], np.arange(dim.prod() + 1))
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f, _, _ in rows])
    work = []
    for j, p, d in roots(rows, me, rng, way):
        f, part, key = rows[j]
        (l0, l1), (w0, w1), bright, quiet = STRAND[key]
        q = rng.random()
        ln, wd = l0 + (l1 - l0) * q ** 1.3, w0 + (w1 - w0) * (0.6 * q + 0.4 * rng.random())
        here = np.array(p)[None]
        turn = 0.28 * float(noise(here, 1.1, 21)[0]) + rng.normal(0, 0.09)
        curl = 0.4 * float(noise(here, 1.4, 25)[0]) + rng.normal(0, 0.16)
        val = float(value(rows, j, own, np.array(p + d * ln * 0.2))[0]) - 0.3 * f.normal.z + rng.normal(0, 0.16)
        calm = float(np.clip(0.7 + noise(here, 1.0, 31)[0], 0.3, 1.0)) * (1 if rng.random() < bright else quiet)
        rank = -p.dot(way or grow(key, part, p, f.normal).normalized()) + rng.normal(0, 0.12) * ln
        light = 1 + rng.normal(0, 0.035)
        work.append((rank, j, p, d, ln, wd, turn, curl, val, calm, light))
        if rng.random() < 0.6:  # рядом прядь короче, того же тона
            e = f.normal.cross(d) * wd * rng.choice((-1, 1)) * (0.3 + 0.3 * rng.random())
            work.append((rank + 0.01, j, p + e, d, ln * (0.55 + 0.35 * rng.random()), wd * (0.5 + 0.25 * rng.random()), turn + rng.normal(0, 0.14), curl + rng.normal(0, 0.2),
                         val + rng.normal(0, 0.05), calm, light))
    work.sort(key=lambda w: w[0])
    aa, wide = 1.1 / PX, 0.032
    for _, j, p, d, ln, wd, turn, curl, val, calm, light in work:
        P, N = trace(tree, rows, j, p, rows[j][0].normal, d, ln, turn, curl, way)
        if len(P) < 3:
            continue
        A, NN, half = np.array(P, np.float32), np.array(N, np.float32), wd / 2
        a0 = np.maximum(((A.min(0) - half - wide - lo) / cell).astype(int), 0)
        a1 = np.minimum(((A.max(0) + half + wide - lo) / cell).astype(int), dim - 1)
        near = [order[start[b + a0[0]]:start[b + a1[0] + 1]] for z in range(a0[2], a1[2] + 1) for y in range(a0[1], a1[1] + 1) for b in (dim[0] * (y + dim[1] * z),)]
        k = np.concatenate(near) if near else np.empty(0, int)
        if not len(k):
            continue
        X, ns = pos[k], len(A) - 1
        best, bt, bs, off_ = np.full(len(k), 9.0, np.float32), np.zeros(len(k), np.float32), np.zeros(len(k), np.int32), np.zeros(len(k), np.float32)
        for i in range(ns):
            v = A[i + 1] - A[i]
            L2 = float(v @ v) or 1e-9
            t = np.clip((X - A[i]) @ v / L2, 0, 1)
            off = X - A[i] - t[:, None] * v
            dist = np.sqrt((off * off).sum(1))
            m = dist < best
            best[m], bt[m], bs[m], off_[m] = dist[m], ((i + t) / ns)[m], i, (off @ np.cross(NN[i], v / math.sqrt(L2)))[m]
        ok = ((nrm[k] * NN[bs]).sum(1) > 0.1) & (best < half + wide)
        if not ok.any():
            continue
        k, best, bt, off_ = k[ok], best[ok], bt[ok], off_[ok]
        w = half * np.minimum(1, 0.5 + 1.8 * bt) * np.clip((1 - bt) / 0.62, 0, 1) ** 0.85
        cov = np.clip((w - best) / aa + 0.5, 0, 1) * step(bt, 0.0, 0.2)  # корень растворён, виден острый конец
        col[k] *= (1 - 0.42 * calm * np.clip(1 - (best - w) / wide, 0, 1) * step(bt, 0.15, 0.5))[:, None]  # тень под прядью
        q = np.clip(best / np.maximum(w, 1e-4), 0, 1)
        dark = 1 - 0.28 * calm
        shade = (dark + (1 + 0.18 * calm - dark) * np.clip(bt / 0.72, 0, 1) ** 0.9) * light * (1 + calm * (0.1 * (0.5 - q * q) + 0.06 * np.sign(off_) * np.minimum(1, q * 2)))
        c = tone(rows[j][2], val)[0] * shade[:, None]
        col[k] += (c - col[k]) * cov[:, None]
    colour[idx, :3] = col * (1 + 0.12 * fz)[at][:, None]
    return len(work)
