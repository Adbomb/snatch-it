"""Значки 20 товаров магазина за Robux (D143) для сайта Roblox: assets/store/site/<ключ>.png, 512 × 512.

Рисунки дизайнера (assets/store) на заливке цвета карточки с лучами. Roblox показывает значок кругом, поэтому рисунок
целиком лежит в круге радиуса SAFE; текста на картинках нет. Ключ — как в src/shared/Config/Store.luau, цвета — из
src/shared/Config/UITokensStore.luau.
Запуск из корня репозитория: python scripts/store/site_icons.py [лист.png] — с именем файла ещё и общий лист: каждый
значок обрезан кругом, как на сайте.
"""

import math
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE = 512
SAFE = 232  # px от середины: дальше рисунок не заходит (круг Roblox — 256)
SRC = "assets/store"
OUT = "assets/store/site"
INK = (18, 10, 34)

# ключ → цвет карточки, рисунки (первый — главный)
ICONS = {
    "Strength2": ("Blue", ["d2"]),
    "Strength4": ("Gold", ["d4"]),
    "Strength8": ("Purple", ["d8"]),
    "Strength16": ("Orange", ["d16"]),
    "Money2": ("Green", ["cash"]),
    "FastHatch": ("Violet", ["hatch"]),
    "VIP": ("Red", ["crown"]),
    "Omega": ("Rose", ["omega"]),
    "Crate": ("Teal", ["crate"]),
    "Bubble": ("Blue", ["bubble"]),
    "Disco": ("Purple", ["disco"]),
    "Handful": ("Navy", ["coins"]),
    "Bag": ("Navy", ["bag"]),
    "Chest": ("Navy", ["chest"]),
    "Boost": ("Teal", ["bolt"]),
    "Starter": ("Blue", ["gift"]),
    "Party": ("Green", ["party"]),
    "Weekend1": ("Purple", ["chestgem"]),
    "Weekend2": ("Purple", ["bubble", "disco"]),
    "Weekend3": ("Purple", ["party", "bag"]),
}


def colors():
    text = open("src/shared/Config/UITokensStore.luau", encoding="utf-8").read()
    body = text[text.index("Colors = {") :]
    found = re.findall(r'(\w+) = \{ hex\("(\w{6})"\), hex\("(\w{6})"\) \}', body)
    return {n: [tuple(int(c[i : i + 2], 16) for i in (0, 2, 4)) for c in (a, b)] for n, a, b in found}


def back(pair):
    """Заливка сверху вниз с наклоном, как у карточек, и лучи из середины."""
    top, bottom = pair
    ramp = Image.linear_gradient("L").rotate(15, Image.BICUBIC, expand=False).resize((SIZE, SIZE), box=(24, 24, 232, 232))
    base = Image.composite(Image.new("RGB", (SIZE, SIZE), bottom), Image.new("RGB", (SIZE, SIZE), top), ramp)
    base = base.convert("RGBA")
    rays = Image.open(f"{SRC}/rays.png").convert("RGBA").resize((SIZE * 3 // 2,) * 2, Image.LANCZOS)
    cut = SIZE // 4
    base.alpha_composite(rays.crop((cut, cut, cut + SIZE, cut + SIZE)))
    return base


def trimmed(name):
    img = Image.open(f"{SRC}/{name}.png").convert("RGBA")
    return img.crop(img.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox())


def reach(alpha):
    """Самая дальняя видимая точка от середины холста, px."""
    ring = Image.new("L", alpha.size, 0)
    lo, hi = 0, SIZE
    while hi - lo > 1:
        mid = (lo + hi) // 2
        ring.paste(255, (0, 0, *alpha.size))
        c = SIZE // 2
        ImageDraw.Draw(ring).ellipse((c - mid, c - mid, c + mid, c + mid), fill=0)
        if ImageChops.darker(alpha, ring).point(lambda a: 255 if a > 24 else 0).getbbox():
            lo = mid
        else:
            hi = mid
    return hi


def art(names, scale):
    """Рисунки на прозрачном холсте; два — рядом, первый слева и впереди."""
    layer = Image.new("RGBA", (SIZE, SIZE))
    places = [(0.5, 0.5)] if len(names) == 1 else [(0.34, 0.54), (0.68, 0.46)]
    for name, (cx, cy) in reversed(list(zip(names, places))):
        img = trimmed(name)
        k = scale * SIZE / max(img.size)
        img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
        layer.alpha_composite(img, (max(0, round(cx * SIZE - img.width / 2)), max(0, round(cy * SIZE - img.height / 2))))
    return layer


def draw(pair, names):
    scale = 0.86 if len(names) == 1 else 0.56
    while True:
        layer = art(names, scale)
        if reach(layer.getchannel("A")) <= SAFE:
            break
        scale -= 0.01
    out = back(pair)
    shade = Image.new("RGBA", (SIZE, SIZE), INK + (0,))
    shade.putalpha(ImageChops.offset(layer.getchannel("A"), 0, 10).filter(ImageFilter.GaussianBlur(7)).point(lambda a: a * 0.45))
    out.alpha_composite(shade)
    out.alpha_composite(layer)
    return out.convert("RGB"), scale


os.makedirs(OUT, exist_ok=True)
fills = colors()
done = []
for key, (fill, names) in ICONS.items():
    img, scale = draw(fills[fill], names)
    img.save(f"{OUT}/{key}.png", optimize=True)
    done.append((key, img))
    print(f"{key}: {'+'.join(names)}, {math.floor(scale * 100)} %, {os.path.getsize(f'{OUT}/{key}.png') // 1024} КБ")
if len(sys.argv) > 1:
    cell = 230
    sheet = Image.new("RGB", (5 * cell, 4 * (cell + 22)), (40, 40, 50))
    mask = Image.new("L", (SIZE, SIZE), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, SIZE - 1, SIZE - 1), fill=255)
    for i, (key, img) in enumerate(done):
        x, y = i % 5 * cell + 8, i // 5 * (cell + 22) + 6
        sheet.paste(img.resize((214, 214), Image.LANCZOS), (x, y), mask.resize((214, 214)))
        ImageDraw.Draw(sheet).text((x + 80, y + 218), key, fill="white")
    sheet.save(sys.argv[1])
