"""Золото с бликами для видов с песочным, жёлтым или оранжевым телом (решение дизайнера 2026-12-19, бегемот): обычный рецепт
(scripts/make_gold_maps.py) кладёт на карту только яркость, и у песочного вида золото не отличить от обычного окраса.

Что делает: берёт сетку <ID>.fbx (место и направление каждой точки карты), карту цвета и маску «свой цвет»
(assets/textures/gold/<ID>_keep.png) и пишет assets/textures/gold/<ID>_gold.png: основа — светлое золото; верх и перед
светлее, низ — бронза; на гранях — диагональные блики (широкий и тонкий); швы и тёмные пятна — тёмная бронза. Лицо и
свечение остаются своими (D100). Карта детерминирована, числа — ниже.
Вызывается из d107_boss_export.make_gold для видов SHINE. Запуск отдельно: python …/d107_gold_shine.py <ID>.
Зависит от Blender (d107_render.BLENDER), d107_studio_fixture.blender_dump, Pillow, numpy.
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TEX = os.path.join(ROOT, "assets", "textures", "monsters", "d107")
GOLD = os.path.join(ROOT, "assets", "textures", "gold")
SIZE, HEIGHT = 1024, 5  # карта, px; рост вида, студы

# Лестница: темнее в швах и светлее в бликах, чем RAMP у d100_gold_map (яркость 0…1 → sRGB)
RAMP = ((0.0, (70, 32, 4)), (0.2, (140, 76, 8)), (0.4, (228, 156, 20)), (0.58, (255, 208, 44)),
        (0.8, (255, 230, 98)), (1.0, (255, 252, 222)))
LIGHT = (0.3, 0.75, 0.6)  # откуда нарисован свет: сверху, спереди и чуть слева (оси Roblox, лицо +Z)
BASE, FORM, TONE = 0.24, 0.28, 0.28  # доли: основа, свет по форме, светлота исходного цвета
SEAM, EDGE = 2.4, 2  # усиление тёмных швов и светлых кромок (отличие от соседей, окно BLUR)
BLUR = 5  # радиус окна, px
MARGIN = 10
GLINT_DIR = (0.45, 0.62, 0.64)  # поперёк этой оси идёт блик: на любой грани выходит диагональ
GLINT_AT, GLINT_WIDE, GLINT_GAP, GLINT_THIN = 0.56, 0.13, 0.07, 0.045  # место на грани (доля), ширины (доли грани)
GLINT_MIN, GLINT_MAX = 1.05, 1.6  # студы: грань уже — без блика; шире — полоса не растёт
GLINT = 0.42  # насколько блик светлее
SOFT = 0.025  # край блика, доля грани: без него на карте лесенка


def lanes(uid):
    """Каждой точке карты: место (студы), нормаль и положение поперёк блика на своей плоской грани (студы; 0 — место блика)
    с шириной грани."""
    import numpy as np

    import d107_render as R

    with tempfile.TemporaryDirectory() as d:
        tmp = os.path.join(d, "mesh.json")
        subprocess.run([R.BLENDER, "--background", "--factory-startup", "--python",
                        os.path.join(HERE, "d107_studio_fixture.py"), "--", "baked", uid, tmp],
                       check=True, stdout=subprocess.DEVNULL, timeout=120)
        with open(tmp, encoding="utf-8") as f:
            m = json.load(f)
    v = np.array(m["v"], np.float32)
    v[:, :3] *= HEIGHT / (v[:, 1].max() - v[:, 1].min())
    uv = v[:, 6:8] * SIZE
    root = {}  # плоская грань — треугольники с общими вершинами и одной нормалью

    def find(k):
        while root.setdefault(k, k) != k:
            root[k] = root[root[k]]
            k = root[k]
        return k

    key = [tuple(q) for q in np.round(v[:, :6], 2).tolist()]
    for a, b, c in m["t"]:
        root[find(key[b])] = find(key[a])
        root[find(key[c])] = find(key[a])
    axis = np.float32(GLINT_DIR) / np.linalg.norm(GLINT_DIR)
    flat = axis - v[:, 3:6] * (v[:, 3:6] @ axis)[:, None]
    flat /= np.maximum(np.linalg.norm(flat, axis=1, keepdims=True), 1e-3)
    run = (v[:, :3] * flat).sum(1)
    span = {}
    for i, k in enumerate(key):
        g = find(k)
        lo, hi = span.get(g, (1e9, -1e9))
        span[g] = (min(lo, run[i]), max(hi, run[i]))
    box_of = np.array([span[find(k)] for k in key], np.float32)
    wide = box_of[:, 1] - box_of[:, 0]
    run -= box_of[:, 0] + wide * GLINT_AT
    across = np.zeros((SIZE, SIZE, 2), np.float32)
    nor = np.zeros((SIZE, SIZE, 3), np.float32)
    hit = np.zeros((SIZE, SIZE), bool)
    for a, b, c in m["t"]:
        p = uv[[a, b, c]]
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 2, SIZE)
        det = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(det) < 1e-9 or x1 <= x0 or y1 <= y0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1] + 0.5
        w0 = ((p[1, 1] - p[2, 1]) * (xx - p[2, 0]) + (p[2, 0] - p[1, 0]) * (yy - p[2, 1])) / det
        w1 = ((p[2, 1] - p[0, 1]) * (xx - p[2, 0]) + (p[0, 0] - p[2, 0]) * (yy - p[2, 1])) / det
        w2 = 1 - w0 - w1
        ok = (w0 >= -1e-3) & (w1 >= -1e-3) & (w2 >= -1e-3)
        if ok.any():
            r, k = yy[ok].astype(int), xx[ok].astype(int)
            nor[r, k] = v[a, 3:6]
            across[r, k, 0] = w0[ok] * run[a] + w1[ok] * run[b] + w2[ok] * run[c]
            across[r, k, 1] = wide[a]
            hit[r, k] = True
    return nor, across, hit


def box(a):
    """Среднее по квадрату со стороной 2·BLUR + 1."""
    import numpy as np

    for axis in (0, 1):
        a = np.cumsum(np.pad(a, [(BLUR + 1, BLUR) if k == axis else (0, 0) for k in (0, 1)], mode="edge"), axis, np.float64)
        n = 2 * BLUR + 1
        a = (np.take(a, range(n, a.shape[axis]), axis) - np.take(a, range(a.shape[axis] - n), axis)) / n
    return a


def make(uid):
    import numpy as np
    from PIL import Image

    nor, across, hit = lanes(uid)
    full = hit.copy()
    for _ in range(MARGIN):  # поля вокруг граней: сосед, у которого место уже известно
        for step, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            src = np.roll(full, step, axis) & ~full
            nor[src], across[src] = np.roll(nor, step, axis)[src], np.roll(across, step, axis)[src]
            full |= src
    rgb = np.asarray(Image.open(os.path.join(TEX, f"{uid}_color.png")).convert("RGB"), np.float32) / 255
    keep = np.asarray(Image.open(os.path.join(GOLD, f"{uid}_keep.png")).convert("L"), np.float32) / 255
    lum = rgb @ np.float32([0.2126, 0.7152, 0.0722])
    flat = lum[hit]
    order = np.sort(flat)
    lo, hi = np.percentile(flat, [2, 98])
    tone = 0.5 * np.clip((lum - lo) / (hi - lo), 0, 1) + 0.5 * np.searchsorted(order, lum) / order.size
    w = box(hit.astype(np.float32))
    near = box(np.where(hit, lum, 0)) / np.maximum(w, 1e-3)
    d = lum - near
    L = np.float32(LIGHT) / np.linalg.norm(LIGHT)
    lit = nor @ L
    t = BASE + FORM * lit + TONE * tone + np.where(d < 0, SEAM, EDGE) * d
    s = across[..., 0] / np.clip(across[..., 1], 1e-3, GLINT_MAX)
    thin = GLINT_WIDE + GLINT_GAP

    def band(a, b):
        return np.clip((s - a) / SOFT + 0.5, 0, 1) * np.clip((b - s) / SOFT + 0.5, 0, 1)

    streak = np.maximum(band(0, GLINT_WIDE), band(thin, thin + GLINT_THIN))
    t = t + GLINT * streak * ((across[..., 1] > GLINT_MIN) & (lit > 0.05) & (tone > 0.35))
    xs = [p for p, _ in RAMP]
    out = np.stack([np.interp(t, xs, [c[k] for _, c in RAMP]) for k in range(3)], -1)
    k = np.clip((keep - 0.15) / 0.35, 0, 1)[..., None]
    out = out * (1 - k) + rgb * 255 * k
    path = os.path.join(GOLD, f"{uid}_gold.png")
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(path)
    return path, float(lum.mean())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, HERE)
    print("GOLD_SHINE", *make(sys.argv[1]))
