"""Силуэт зверя на виде листа set9 — маска «зверь / фон» для сверки наших объёмов с референсом (частная проверка).

Что делает: в кропе вида листа `set9.png` отделяет зверя от тёмно-синего фона: пиксель — зверь, если он светлый
(яркость > 62: тёмные ноги мамонта) или не синеватый (синий не выше среднего красного и зелёного + 8) и темнее фона не на много.
Сетка листа, пунктир разметки и подписи со стрелками убираются: подписи — прямоугольниками ERASE (пиксели листа),
сетка и пунктир — открытием 5×5. Чёрные контуры внутри зверя закрываются заливкой дыр (всё, что не достижимо из края
кадра по фону, — зверь). Результат — маска «L» в пикселях листа (255 — зверь).
Запуск для проверки: python scripts/blender/d107/set9_masks.py → assets/concepts/monsters/set9/masks.png
От чего зависит: Pillow, numpy, set9_skeletons.py (кропы видов).
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import set9_skeletons as S  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
REF = os.path.join(ROOT, "assets", "concepts", "refs_d107", "set9.png")
# подписи, стрелки, образцы цвета и ледяные/травяные постаменты — не зверь (пиксели листа, x0, y0, x1, y1)
ERASE = {
    "sky_lion": {"front": [(25, 100, 360, 116), (25, 180, 135, 290)], "side": [(605, 170, 710, 210), (600, 205, 640, 225)],
                 "back": [(1000, 180, 1045, 290)]},
    "glacier_behemoth": {"front": [(95, 320, 300, 346)], "side": [(612, 360, 700, 392)],
                         "back": [(960, 320, 975, 530), (960, 500, 975, 530)]},
    "thorny_basilisk": {"front": [(75, 575, 270, 592)], "side": [(600, 600, 775, 625)],
                        "back": [(985, 575, 1010, 725), (965, 655, 1010, 690)]},
}


def ref_mask(slug, view):
    cr = next(c for c in S.CREATURES if c["slug"] == slug)
    x0, y0, x1, y1 = cr["views"][view]["box"]
    a = np.asarray(Image.open(REF).convert("RGB").crop((x0, y0, x1, y1))).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = a.mean(axis=2)
    blue = b - (r + g) / 2
    m = (lum > 62) | ((blue < 8) & (lum > 30))
    img = Image.fromarray((m * 255).astype(np.uint8), "L")
    d = ImageDraw.Draw(img)
    for ex0, ey0, ex1, ey1 in ERASE.get(slug, {}).get(view, []):
        d.rectangle([ex0 - x0, ey0 - y0, ex1 - x0, ey1 - y0], fill=0)
    gy = cr["views"][view]["ground"] - y0  # всё ниже земли — подписи видов
    d.rectangle([0, gy + 1, img.width, img.height], fill=0)
    img = img.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5))  # открытие: сетка и пунктир прочь
    img = img.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))  # закрытие: щели контуров
    # заливка дыр: фон — то, что достижимо из рамки кадра
    pad = Image.new("L", (img.width + 2, img.height + 2), 0)
    pad.paste(img, (1, 1))
    ImageDraw.floodfill(pad, (0, 0), 128)
    hole = pad.point(lambda v: 255 if v == 0 else 0).crop((1, 1, img.width + 1, img.height + 1))
    return ImageChops.lighter(img, hole)


if __name__ == "__main__":
    rows = []
    for cr in S.CREATURES:
        tiles = []
        for v in ("front", "side", "back"):
            x0, y0, x1, y1 = cr["views"][v]["box"]
            base = Image.open(REF).convert("RGB").crop((x0, y0, x1, y1))
            m = ref_mask(cr["slug"], v)
            tint = Image.new("RGB", base.size, (255, 40, 40))
            tiles.append(Image.composite(Image.blend(base, tint, 0.45), base, m).resize((base.width * 2, base.height * 2)))
        w = sum(t.width for t in tiles) + 10 * len(tiles)
        row = Image.new("RGB", (w, max(t.height for t in tiles)), (0, 0, 0))
        x = 0
        for t in tiles:
            row.paste(t, (x, 0))
            x += t.width + 10
        rows.append(row)
    out = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows) + 20), (0, 0, 0))
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height + 10
    path = os.path.join(ROOT, "assets", "concepts", "monsters", "set9", "masks.png")
    out.save(path)
    print("MASKS", path, out.size)
