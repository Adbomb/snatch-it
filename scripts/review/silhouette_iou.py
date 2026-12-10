"""Сверка силуэта с референсом (D99 v5, владелец 2026-12-09): маска референса, совпадение контуров (IoU) целиком
и по частям, пипетка цветов по зонам, лист наложения.

Зависит от: numpy, Pillow (без OpenCV и SciPy). Маски рендера даёт `scripts/blender/pilot/overlay_fit.py`
(альфа-канал кадра с прозрачным фоном). Части референса — многоугольники в `ref_d99/<имя>.json`
(в координатах картинки референса): IoU части = совпадение силуэтов внутри её области.

    python silhouette_iou.py mask <ref.png>                         — маска референса → <ref>_mask.png
    python silhouette_iou.py fit <ref.png> <masks_dir>             — лучший кадр из перебора камер → JSON
    python silhouette_iou.py sheet <ref.png> <render.png> <alpha.png> <out.jpg> — лист наложения и проценты
"""
import json
import math
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = "C:/Windows/Fonts/arial.ttf"


# ── Маска референса: фон — плавный градиент, вычитаем его поверхностью 2-й степени; тень на полу убираем ─────────


def _surface(a, bgmask):
    """Плавный фон: многочлен 2-й степени по x, y для каждого канала, подогнанный по точкам фона."""
    H, W, _ = a.shape
    yy, xx = np.mgrid[0:H, 0:W]
    x, y = xx / W, yy / H
    basis = np.stack([np.ones_like(x), x, y, x * x, y * y, x * y, x * x * y, x * y * y, y ** 3, x ** 3], -1)
    pts = basis[bgmask]
    out = np.zeros_like(a, dtype=float)
    for c in range(3):
        k, *_ = np.linalg.lstsq(pts, a[..., c][bgmask], rcond=None)
        out[..., c] = basis @ k
    return out


def _flood(mask, seeds):
    """Заливка от точек seeds по True-пикселям mask (4-связность)."""
    H, W = mask.shape
    seen = np.zeros_like(mask)
    q = deque()
    for y, x in seeds:
        if mask[y, x] and not seen[y, x]:
            seen[y, x] = True
            q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return seen


def _largest(mask):
    """Самая большая связная область маски."""
    lab = np.zeros(mask.shape, int)
    best, best_n, cur = None, 0, 0
    ys, xs = np.where(mask)
    for y, x in zip(ys, xs):
        if lab[y, x]:
            continue
        cur += 1
        comp = _flood(mask & (lab == 0), [(y, x)])
        lab[comp] = cur
        n = int(comp.sum())
        if n > best_n:
            best, best_n = comp, n
    return best if best is not None else mask


def _border_seeds(H, W):
    return [(0, x) for x in range(W)] + [(H - 1, x) for x in range(W)] + [(y, 0) for y in range(H)] + \
        [(y, W - 1) for y in range(H)]


def ref_mask(path, thr=46, shadow=(0.35, 0.97), chroma=16, tint_thr=14, open_r=1):
    """Маска существа на референсе. thr — порог отличия от фона, shadow — диапазон затемнения тени,
    chroma — насколько оттенок тени может отличаться от фона, tint_thr — порог отличия оттенка (тёмные цветные
    части: фиолетовый дракон, листва), open_r — радиус чистки шума. Параметры — из `ref_d99/<имя>.json` «mask»."""
    jp = os.path.splitext(path)[0] + ".json"
    if os.path.exists(jp):
        mp = json.load(open(jp, encoding="utf-8")).get("mask", {})
        thr, tint_thr, open_r = mp.get("thr", thr), mp.get("tint_thr", tint_thr), mp.get("open_r", open_r)
        chroma = mp.get("chroma", chroma)
        shadow = tuple(mp.get("shadow", shadow))
    a = np.asarray(Image.open(path).convert("RGB")).astype(float)
    H, W, _ = a.shape
    rowbg = np.median(np.concatenate([a[:, :12], a[:, -12:]], 1), 1)
    fg = np.abs(a - rowbg[:, None, :]).sum(2) > thr
    for _ in range(2):
        bg = _surface(a, ~fg)
        d = np.abs(a - bg).sum(2)
        ratio = a.sum(2) / np.maximum(bg.sum(2), 1)
        tint = np.abs(a / np.maximum(a.sum(2, keepdims=True), 1) - bg / np.maximum(bg.sum(2, keepdims=True), 1))
        is_shadow = (ratio > shadow[0]) & (ratio < shadow[1]) & (tint.sum(2) * 255 < chroma)
        fg = ((d > thr) | (tint.sum(2) * 255 > tint_thr)) & ~is_shadow
    outside = _flood(~fg, _border_seeds(H, W))  # дыры внутри силуэта — тоже существо
    m = ~outside
    m = _largest(_open(m, open_r) if open_r else m)
    return m


def _open(m, r):
    """Морфологическое открытие квадратом (2r+1): убирает тонкие отростки шума."""
    def shift_all(x, op):
        out = x.copy()
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                s = np.roll(np.roll(x, dy, 0), dx, 1)
                out = op(out, s)
        return out
    return shift_all(shift_all(m, np.logical_and), np.logical_or)


# ── Совмещение: кадр рендера подгоняем к референсу масштабом и сдвигом по рамке силуэта ─────────────────────────


def bbox(m):
    ys, xs = np.where(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def _sample(our, k, tx, ty, shape):
    """Маска our на холсте shape: x' = k·x + t (ближайший пиксель)."""
    H, W = shape
    yy, xx = np.mgrid[0:H, 0:W]
    sx = np.round((xx - tx) / k).astype(int)
    sy = np.round((yy - ty) / k).astype(int)
    ok = (sx >= 0) & (sx < our.shape[1]) & (sy >= 0) & (sy < our.shape[0])
    out = np.zeros(shape, bool)
    out[ok] = our[sy[ok], sx[ok]]
    return out


def align(our, ref_shape, ref_m):
    """Совмещение кадра с референсом: масштаб — по площади силуэта, сдвиг — по центру масс, затем уточнение
    (±4 % масштаба, ±1.5 % кадра сдвига) по наибольшему совпадению. Рамка силуэта не годится: её задают кончики
    рогов, хвоста и крыльев."""
    oy, ox = np.nonzero(our)
    ry, rx = np.nonzero(ref_m)
    k0 = math.sqrt(len(rx) / len(ox))
    t0 = (rx.mean() - ox.mean() * k0, ry.mean() - oy.mean() * k0)
    step = max(ref_m.shape) * 0.015
    best = (-1.0, k0, t0)
    for dk in (0.96, 0.98, 1.0, 1.02, 1.04):
        k = k0 * dk
        cx = rx.mean() - ox.mean() * k
        cy = ry.mean() - oy.mean() * k
        for dx in (-step, 0.0, step):
            for dy in (-step, 0.0, step):
                v = iou(_sample(our, k, cx + dx, cy + dy, ref_m.shape), ref_m)
                if v > best[0]:
                    best = (v, k, (cx + dx, cy + dy))
    return best[1], best[2]


def warp(img, k, t, size, resample=Image.BILINEAR):
    """Image → новый холст size: x' = k·x + t."""
    inv = (1 / k, 0, -t[0] / k, 0, 1 / k, -t[1] / k)
    return img.transform(size, Image.AFFINE, inv, resample=resample)


def iou(a, b, region=None):
    if region is not None:
        a, b = a & region, b & region
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 0.0


def poly_mask(shape, pts):
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=255)
    return np.asarray(im) > 0


def parts_of(ref_path):
    p = os.path.splitext(ref_path)[0] + ".json"
    if not os.path.exists(p):
        return {}, {}
    j = json.load(open(p, encoding="utf-8"))
    return j.get("parts", {}), j.get("colors", {})


def score(ref_path, our_alpha, ref_m=None):
    """Совмещает нашу маску (альфа) с маской референса; IoU целиком и по частям."""
    ref_m = ref_mask(ref_path) if ref_m is None else ref_m
    our = np.asarray(our_alpha) > 127
    k, t = align(our, ref_m.shape, ref_m)
    w = np.asarray(warp(Image.fromarray(our.astype(np.uint8) * 255), k, t, (ref_m.shape[1], ref_m.shape[0]))) > 127
    parts, _ = parts_of(ref_path)
    res = {"all": iou(w, ref_m)}
    for name, pts in parts.items():
        res[name] = iou(w, ref_m, poly_mask(ref_m.shape, pts))
    return res, (k, t), w, ref_m


# ── Пипетка: средний цвет зоны референса (по маске существа) ──────────────────────────────────────────────────


def zone_stats(img_arr, m):
    """Медианный цвет зоны (средняя половина по яркости) и разброс яркости (σ) — мерило пятнистости."""
    px = img_arr[m]
    if len(px) < 20:
        return None
    lum = px @ np.array([0.299, 0.587, 0.114])
    lo, hi = np.percentile(lum, 25), np.percentile(lum, 75)
    mid = px[(lum >= lo) & (lum <= hi)]
    return "%02X%02X%02X" % tuple(int(v) for v in np.median(mid, 0)), float(lum.std())


def compare_colors(ref_path, ref_m, ren_rgb, our_m):
    """По зонам цвета референса: цвет и σ референса против нашего кадра (совмещённого) в той же зоне."""
    _, colors = parts_of(ref_path)
    ra = np.asarray(Image.open(ref_path).convert("RGB")).astype(float)
    oa = np.asarray(ren_rgb.convert("RGB")).astype(float)
    out = {}
    for name, pts in colors.items():
        z = poly_mask(ref_m.shape, pts)
        r, o = zone_stats(ra, z & ref_m), zone_stats(oa, z & our_m)
        if r:
            out[name] = {"ref": r[0], "ref_sigma": round(r[1], 1), "our": o[0] if o else None,
                         "our_sigma": round(o[1], 1) if o else None}
    return out


def pick_colors(ref_path, ref_m):
    _, colors = parts_of(ref_path)
    a = np.asarray(Image.open(ref_path).convert("RGB")).astype(float)
    out = {}
    for name, pts in colors.items():
        m = poly_mask(ref_m.shape, pts) & ref_m
        if m.sum():
            px = a[m]
            lum = px.sum(1)
            lo, hi = np.percentile(lum, 25), np.percentile(lum, 75)
            mid = px[(lum >= lo) & (lum <= hi)]
            out[name] = "%02X%02X%02X" % tuple(int(v) for v in np.median(mid, 0))
    return out


# ── Лист наложения ────────────────────────────────────────────────────────────────────────────────────────────


def sheet(ref_path, render_path, alpha_path, out_path, title=""):
    res, (k, t), w, ref_m = score(ref_path, Image.open(alpha_path).convert("L"))
    ref = Image.open(ref_path).convert("RGB")
    size = ref.size
    ren = warp(Image.open(render_path).convert("RGB"), k, t, size)
    al = warp(Image.open(alpha_path).convert("L"), k, t, size)
    # 1) референс | 2) наш на фоне референса | 3) наш полупрозрачно поверх | 4) контуры: зелёный — совпало,
    # красный — лишнее у нас, синий — не хватает у нас
    on_bg = Image.composite(ren, ref, al)
    half = Image.blend(ref, on_bg, 0.5)
    c = np.zeros((size[1], size[0], 3), np.uint8) + 30
    c[w & ref_m] = (90, 200, 110)
    c[w & ~ref_m] = (230, 70, 70)
    c[~w & ref_m] = (70, 120, 240)
    cont = Image.fromarray(c)
    parts, _ = parts_of(ref_path)
    dr = ImageDraw.Draw(cont)
    f = ImageFont.truetype(FONT, 16)
    for name, pts in parts.items():
        dr.polygon([tuple(p) for p in pts], outline=(255, 230, 80))
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        dr.text((cx - 20, cy - 8), f"{name} {res[name] * 100:.0f}%", fill=(255, 255, 255), font=f)
    W, H = size
    _, czones = parts_of(ref_path)
    g = Image.new("RGB", (W * 2, H * 2 + 40 + 26 * ((len(czones) + 1) // 2 + 1) + 12), (36, 38, 46))
    for i, im in enumerate((ref, on_bg, half, cont)):
        g.paste(im, ((i % 2) * W, 40 + (i // 2) * H))
    d = ImageDraw.Draw(g)
    worst = min((v, n) for n, v in res.items() if n != "all") if len(res) > 1 else (res["all"], "all")
    d.text((10, 8), f"{title}  совпадение целиком {res['all'] * 100:.0f}%  ·  худшая часть: {worst[1]} "
           f"{worst[0] * 100:.0f}%   (зелёный — совпало, красный — лишнее, синий — не хватает)",
           fill=(255, 230, 80), font=ImageFont.truetype(FONT, 20))
    cols = compare_colors(ref_path, ref_m, on_bg, w)
    y = 40 + H * 2 + 4
    fs = ImageFont.truetype(FONT, 17)
    d.text((10, y), "цвет зоны (пипетка): референс σ-пятнистость | наш σ", fill=(255, 230, 80), font=fs)
    for i, (n, c) in enumerate(cols.items()):
        x0, yy = 10 + (i % 2) * W, y + 26 * (i // 2 + 1)
        d.text((x0, yy), f"{n}:", fill=(255, 255, 255), font=fs)
        d.rectangle((x0 + 130, yy + 2, x0 + 160, yy + 18), fill="#" + c["ref"])
        d.text((x0 + 166, yy), f"{c['ref']} σ{c['ref_sigma']:.0f}", fill=(255, 255, 255), font=fs)
        if c["our"]:
            d.rectangle((x0 + 300, yy + 2, x0 + 330, yy + 18), fill="#" + c["our"])
            d.text((x0 + 336, yy), f"{c['our']} σ{c['our_sigma']:.0f}", fill=(255, 255, 255), font=fs)
    g.save(out_path, quality=88)
    res["_colors"] = cols
    return res


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "mask":
        m = ref_mask(sys.argv[2])
        Image.fromarray(m.astype(np.uint8) * 255).save(os.path.splitext(sys.argv[2])[0] + "_mask.png")
        print("mask px", int(m.sum()))
    elif cmd == "fit":  # перебор кадров: masks_dir/<yaw>_<z>.png (альфа) → лучший по IoU целиком
        ref_m = ref_mask(sys.argv[2])
        best = []
        for fn in sorted(os.listdir(sys.argv[3])):
            if fn.endswith(".png") and fn.startswith("m_"):
                r, *_ = score(sys.argv[2], Image.open(os.path.join(sys.argv[3], fn)).convert("L"), ref_m)
                best.append((r["all"], fn))
        best.sort(reverse=True)
        print(json.dumps(best[:5]))
    elif cmd == "pack":  # маска и части в половину размера — для подбора параметров в Blender (overlay_tune.py)
        ref = sys.argv[2]
        m = ref_mask(ref)
        parts, _ = parts_of(ref)
        arr = {"mask": m[::2, ::2]}
        for i, (name, pts) in enumerate(parts.items()):
            arr[f"part_{i}"] = poly_mask(m.shape, pts)[::2, ::2]
        np.savez_compressed(os.path.splitext(ref)[0] + "_pack.npz", names=np.array(list(parts)), **arr)
        print("packed", len(parts))
    elif cmd == "sheet":
        r = sheet(*sys.argv[2:6], title=sys.argv[6] if len(sys.argv) > 6 else "")
        print(json.dumps({k: round(v, 3) for k, v in r.items()}, ensure_ascii=False))
