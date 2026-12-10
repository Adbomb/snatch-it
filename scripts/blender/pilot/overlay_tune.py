"""Подбор параметров существа по совпадению силуэта с референсом (D99 v5): один процесс Blender, покоординатный
спуск по набору «ручек» — каждая ручка = несколько значений и строка Python, которая ставит значение в модуль.

Зависит от: модуля существа (build), art_style (Preview — камера и свет), numpy. Маски референса —
`ref_d99/<имя>_pack.npz` (`scripts/review/silhouette_iou.py pack`). Найденные значения переносятся в код руками
(с проверкой глазами: подбор ищет контур, а не анатомию — диапазоны ручек держать разумными).

  blender -b --factory-startup --python overlay_tune.py -- <repo> <module> <pack.npz> <tune.json> <out.json>
tune.json: {"camera": [yaw, z, lens], "passes": 2, "knobs": [{"name": "...", "values": [...],
            "code": "M.HEAD_OFF = (0.0, v, M.HEAD_OFF[2])"}, ...]}  — в code доступны M (модуль), RD/KB и т. п.
Цель: IoU целиком + среднее по частям + ½·худшая часть. Печатает лучшие значения и проценты.
"""
import importlib
import json
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
REPO, MODULE, PACK, TUNE, OUT = argv[:5]
HERE = os.path.join(REPO, "scripts", "blender", "pilot")
for p in (HERE, os.path.join(HERE, "..", "concepts510"), os.path.join(HERE, "..")):
    sys.path.insert(0, p)
import art_style as S  # noqa: E402

M = importlib.import_module(MODULE)
ENV = {"M": M, "math": math, "Vector": Vector}
for name in ("ref_dragon", "kit_beast", "boss_kit"):
    try:
        ENV[{"ref_dragon": "RD", "kit_beast": "KB", "boss_kit": "BK"}[name]] = importlib.import_module(name)
    except ImportError:
        pass
pack = np.load(PACK)
REF = pack["mask"]
PARTS = [(str(n), pack[f"part_{i}"]) for i, n in enumerate(pack["names"])]
H_, W_ = REF.shape
cfg = json.load(open(TUNE, encoding="utf-8"))
YAW, CZ, LENS = cfg["camera"]
TMP = os.path.join(os.path.dirname(OUT), "_tune.png")


def bbox(m):
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def _sample(our, k, tx, ty):
    yy, xx = np.mgrid[0:H_, 0:W_]
    sx = np.round((xx - tx) / k).astype(int)
    sy = np.round((yy - ty) / k).astype(int)
    ok = (sx >= 0) & (sx < our.shape[1]) & (sy >= 0) & (sy < our.shape[0])
    out = np.zeros((H_, W_), bool)
    out[ok] = our[sy[ok], sx[ok]]
    return out


def aligned(our):
    """Наша маска → холст референса: масштаб по площади, сдвиг по центру масс, уточнение по совпадению
    (как silhouette_iou.align)."""
    oy, ox = np.nonzero(our)
    ry, rx = np.nonzero(REF)
    k0 = math.sqrt(len(rx) / len(ox))
    step = max(H_, W_) * 0.015
    best = (-1.0, None)
    for dk in (0.96, 0.98, 1.0, 1.02, 1.04):
        k = k0 * dk
        cx, cy = rx.mean() - ox.mean() * k, ry.mean() - oy.mean() * k
        for dx in (-step, 0.0, step):
            for dy in (-step, 0.0, step):
                m = _sample(our, k, cx + dx, cy + dy)
                v = iou(m, REF)
                if v > best[0]:
                    best = (v, m)
    return best[1]


def iou(a, b, r=None):
    if r is not None:
        a, b = a & r, b & r
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def render_mask():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    res = M.build("idle")
    objs = res["objects"]
    col = bpy.data.collections["Concept"]
    co = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    rig = bpy.data.objects.new("Rig", None)
    col.objects.link(rig)
    rig.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = rig
        o.matrix_world = mw
    rig.location = (0, 0, 0)
    rig.rotation_euler = (0, 0, math.radians(YAW))
    prev = S.Preview(col)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    bpy.data.objects["Floor"].hide_render = True
    bpy.context.view_layer.update()
    prev.shot(TMP, (0.0, -16.0, CZ), (0.0, 0.0, (hi.z - lo.z) * 0.5), LENS, (W_, H_))
    img = bpy.data.images.load(TMP)
    px = np.array(img.pixels[:]).reshape(H_, W_, 4)[::-1, :, 3]
    bpy.data.images.remove(img)
    return px > 0.5, res["stats"]["tris"], hi.z - lo.z


def evaluate():
    our, tris, h = render_mask()
    w = aligned(our)
    parts = {n: iou(w, REF, r) for n, r in PARTS}
    whole = iou(w, REF)
    vals = list(parts.values()) or [whole]
    return whole + sum(vals) / len(vals) + 0.5 * min(vals), whole, parts, tris, h


def apply(knob, v):
    ENV["v"] = v
    exec(knob["code"], ENV)


t0 = time.time()
exec(cfg.get("init", ""), ENV)  # запомнить исходные значения (B = dict(M.LEGS) и т. п.)
knobs = cfg["knobs"]
cur = {k["name"]: k.get("start", k["values"][len(k["values"]) // 2]) for k in knobs}
for k in knobs:
    apply(k, cur[k["name"]])
best = evaluate()
print("START", round(best[1], 3), {n: round(v, 2) for n, v in best[2].items()})
for ps in range(cfg.get("passes", 2)):
    changed = False
    for k in knobs:
        for v in k["values"]:
            if v == cur[k["name"]]:
                continue
            apply(k, v)
            r = evaluate()
            if r[0] > best[0] + 1e-4:
                best, cur[k["name"]], changed = r, v, True
        apply(k, cur[k["name"]])
        print("PASS", ps, k["name"], "=", cur[k["name"]], "all", round(best[1], 3), "t", int(time.time() - t0))
        if time.time() - t0 > cfg.get("budget_s", 480):
            break
    if not changed or time.time() - t0 > cfg.get("budget_s", 480):
        break
out = {"values": cur, "all": round(best[1], 3), "parts": {n: round(v, 3) for n, v in best[2].items()},
       "tris": best[3], "height": round(best[4], 2), "seconds": int(time.time() - t0)}
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TUNE_OK", json.dumps(out, ensure_ascii=False))
