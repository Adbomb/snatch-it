"""Йети (босс 5, D142): быстрое удаление невидимых граней. Тот же отбор, что d107_boss_kit.cull (те же точки, направления и правило), но лучи
идут только из точек, которые не лежат внутри замкнутой детали той же подвижной части: оттуда луч не выйдет никогда. Внутри ли точка —
один луч: первая встреченная грань детали смотрит по лучу.

Зависит от: d107_boss_kit.py (drop_inner), a.shapes из yeti2_flex.build(). Общие файлы не меняет — yeti2_flex.py подставляет cull в своём запуске."""

import math

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def sphere(n):
    res = [Vector((math.cos(k * math.pi / 8), math.sin(k * math.pi / 8), e)).normalized() for k in range(16) for e in (0.0, 0.12, 0.35)]
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        res.append(Vector((r * math.cos(i * 2.399963), r * math.sin(i * 2.399963), z)))
    return res


def make(kit, step=0.08, kmax=24, faint=0.0066, share=0.21):
    """faint, share — грань, от которой ни с одной стороны не видно больше faint (площадь) и больше share своей площади, тоже убирается."""
    def cull(obj, a):
        kit.drop_inner(obj, a)
        me = obj.data
        vs = [v.co.copy() for v in me.vertices]
        co = np.array([v[:] for v in vs])
        names = sorted(set(a.face_groups))
        tree = {g: BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons if a.face_groups[p.index] == g]) for g in names}
        pts, own = [], []
        for p in me.polygons:
            q = co[list(p.vertices)]
            k = min(kmax, max(6, math.ceil(max(np.linalg.norm(q - np.roll(q, 1, axis=0), axis=1)) / step)))
            w = np.array([(u / k, v / k, (k - u - v) / k) for u in range(k + 1) for v in range(k + 1 - u)])
            pts.append((w @ q) * 0.98 + q.mean(axis=0) * 0.02 + np.array(p.normal[:]) * 0.0015)
            own.append(np.full(len(w), p.index))
        pts, own = np.concatenate(pts), np.concatenate(own)
        grp = np.array([names.index(g) for g in a.face_groups])[own]
        hidden = np.zeros(len(pts), bool)
        way = Vector((0.31, -0.52, 0.795)).normalized()
        for verts, faces, _, g in a.shapes:
            if g not in names:
                continue
            q = np.array([v[:] for v in verts])
            idx = np.nonzero(~hidden & (grp == names.index(g)) & (pts > q.min(0)).all(1) & (pts < q.max(0)).all(1))[0]
            if not len(idx):
                continue
            flat, rows = [], []
            for f, _ in faces:
                rows.append(tuple(range(len(flat), len(flat) + len(f))))
                flat += f
            own_tree = BVHTree.FromPolygons(flat, rows)
            for i in idx:
                hit = own_tree.ray_cast(Vector(pts[i]), way, 40)
                hidden[i] = hit[0] is not None and hit[1].dot(way) > 1e-6
        start = np.searchsorted(own, np.arange(len(me.polygons) + 1))
        few, many, dead, slim = sphere(60), sphere(700), [], 0
        look = sphere(260)[48:]
        for p in me.polygons:
            i0, i1 = start[p.index], start[p.index + 1]
            free = [Vector(q) for q in pts[i0:i1][~hidden[i0:i1]]]
            g, nrm = tree[a.face_groups[p.index]], p.normal
            if not any(g.ray_cast(o, d, 40)[0] is None for dirs in (few, many) for d in dirs if nrm.dot(d) > 0.01 for o in free):
                dead.append(p.index)
                continue
            few_pts = free[:: max(1, len(free) // 14)]
            part = len(free) / (i1 - i0) / len(few_pts)
            limit = min(faint / max(p.area, 1e-9), share)
            if all(nrm.dot(d) <= 0.05 or sum(g.ray_cast(o, d, 40)[0] is None for o in few_pts) * part * nrm.dot(d) <= limit for d in look):
                dead.append(p.index)
                slim += 1
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context="FACES")
        bm.to_mesh(me)
        bm.free()
        dead = set(dead)
        a.face_groups = [g for i, g in enumerate(a.face_groups) if i not in dead]
        me.calc_loop_triangles()
        a.stats["tris"] = len(me.loop_triangles)
        print(f"YETI_CULL граней {len(dead)} (почти невидимых {slim}), лучи из {int((~hidden).sum())} точек из {len(pts)}, осталось {a.stats['tris']} тр.")
    return cull
