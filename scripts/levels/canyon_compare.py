"""Лист сравнения каньона зоны: кадр видео владельца рядом с рендером Blender (LEVELS_VIDEO_SPEC §8-2, §x.8).

Берёт рендеры scripts/blender/canyon_sheet.py (z<N>_ref.png с прозрачным небом, z<N>_overview.png, z<N>_plants.png),
кладёт под небо градиент зоны (§x.6, сверху вниз до линии горизонта кадра), собирает лист:
  ряд 1 — кадр видео | наш кадр с той же камеры;
  ряд 2 — наложение 50 % (совпадение линий) | вид 3/4;
  ряд 3 — растения зоны.
Запуск: python scripts/levels/canyon_compare.py <зона> <папка рендеров> <папка кадров видео>
Зависит от Pillow, numpy.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

FRAMES = {1: "f0124_t04.133.jpg", 2: "f0296_t09.867.jpg", 3: "f0450_t15.000.jpg", 4: "f0185_t06.167.jpg"}
# небо сверху вниз (§x.6) и строка горизонта в кадре 576
SKY = {
    1: (["0068C7", "0578D0", "0F88DA", "1F99E2", "31AEE8", "49BEEB", "63CAEB", "69C3E1"], 266),
    2: (["C89D61", "D1A866", "DAB468", "E1BC67", "E9C066", "F2C268", "F6C066", "F9BC64"], 292),
    3: (["003F94", "0050A3", "0F68B0", "2880B6", "4B8EBD", "667AA3"], 360),
    4: (["9573BF", "7F5CA6", "404DC3", "404DC3", "3A2CB0", "572B90"], 330),
}
W, H = 1024, 576


def hexrgb(h):
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], float)


def sky(zone, size):
    stops, horizon = SKY[zone]
    w, h = size
    hz = horizon * h / H
    img = np.zeros((h, w, 3))
    cols = [hexrgb(s) for s in stops]
    for y in range(h):
        t = min(y / max(hz, 1), 1.0) * (len(cols) - 1)
        i = min(int(t), len(cols) - 2)
        f = t - i
        img[y, :] = cols[i] * (1 - f) + cols[i + 1] * f
    return Image.fromarray(img.astype(np.uint8))


def over_sky(zone, path):
    im = Image.open(path).convert("RGBA")
    bg = sky(zone, im.size).convert("RGBA")
    bg.alpha_composite(im)
    return bg.convert("RGB")


def fit(im, w):
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 8 * len(text) + 12, 20), fill=(0, 0, 0))
    d.text((6, 4), text, fill=(255, 255, 255))
    return im


def main():
    zone, rdir, fdir = int(sys.argv[1]), sys.argv[2], sys.argv[3]
    video = Image.open(os.path.join(fdir, FRAMES[zone])).convert("RGB").resize((W, H))
    ours = over_sky(zone, os.path.join(rdir, f"z{zone}_ref.png")).resize((W, H))
    blend = Image.blend(video, ours, 0.5)
    rows = [[label(video.copy(), f"video {FRAMES[zone][:5]}"), label(ours.copy(), "ours, same camera")],
            [label(blend, "50/50 overlay")]]
    ov = os.path.join(rdir, f"z{zone}_overview.png")
    if os.path.exists(ov):
        rows[1].append(label(fit(over_sky(zone, ov), W).crop((0, 0, W, H)), "overview 3/4"))
    pl = os.path.join(rdir, f"z{zone}_plants.png")
    extra = label(fit(over_sky(zone, pl), 2 * W), "plants") if os.path.exists(pl) else None
    height = 2 * H + (extra.height if extra else 0)
    sheet = Image.new("RGB", (2 * W, height), (20, 20, 20))
    for r, row in enumerate(rows):
        for c, im in enumerate(row):
            sheet.paste(im, (c * W, r * H))
    if extra:
        sheet.paste(extra, (0, 2 * H))
    out = os.path.join(rdir, f"z{zone}_sheet.png")
    sheet.save(out)
    print("SHEET", out, sheet.size)


if __name__ == "__main__":
    main()
