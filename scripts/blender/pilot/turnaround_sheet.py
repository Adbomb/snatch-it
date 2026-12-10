"""Лист сравнения: разворот владельца (сверху) против нашей модели (снизу), 4 вида, и таблица деталей.

Что делает: вырезает виды существа из разворотов владельца (ref_d99/turn_*.jpg), ставит под ними наши рендеры
front/side/back/q34 из turnaround_blockout.py (цветные — на тёмно-синей подложке, как на листе), под ними —
таблица деталей из turnaround_details.py (деталь, где и сколько на листе, было на шаге 2, стало).
Зависит от: Pillow, turnaround_details.py.
Запуск: python turnaround_sheet.py <папка рендеров> <папка ref_d99> <папка вывода>
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import turnaround_details as TD  # noqa: E402

# Окна видов на разворотах владельца (x0, y0, x1, y1), порядок: спереди, сбоку, сзади, 3/4
COLS_ALL = [(235, 430), (465, 665), (695, 885), (965, 1115)]
ROWS_ALL = {"turtle": (85, 185), "golem": (195, 295), "dragon_fire": (300, 405), "wolf": (410, 510),
            "griffin": (515, 620)}
SHADOW = [(100, 140, 440, 390), (490, 145, 880, 390), (920, 140, 1260, 390), (940, 440, 1250, 720)]
NAMES = {"dragon_fire": "Огненный дракон", "dragon_shadow": "Теневой дракон", "griffin": "Грифон",
         "turtle": "Кристальная черепаха", "golem": "Лесной голем", "wolf": "Ледяной волк"}
VIEWS = ["front", "side", "back", "q34"]
CAPS = ["спереди", "сбоку", "сзади", "3/4"]
CW, CH = 560, 420
BG = (16, 18, 24)
NAVY = (28, 36, 50, 255)  # подложка цветных рендеров (как фон разворота)
ROW_H = 30
STATUS = {"есть": (110, 210, 120), "нет": (235, 95, 85), "не та": (240, 180, 70)}


def font(sz):
    for p in ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def fit(im, w, h):
    im = im.convert("RGB")
    k = min(w / im.width, h / im.height)
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    cell = Image.new("RGB", (w, h), BG)
    cell.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return cell


def trim(im, margin=0.06):
    """Обрезать рендер по содержимому (отличие от цвета фона в углу); прозрачный фон — на тёмно-синюю подложку."""
    if im.mode == "RGBA":
        bg = Image.new("RGBA", im.size, NAVY)
        bg.alpha_composite(im)
        im = bg
    im = im.convert("RGB")
    bg = im.getpixel((2, 2))
    px = im.load()
    xs, ys = [], []
    for y in range(0, im.height, 2):
        for x in range(0, im.width, 2):
            p = px[x, y]
            if abs(p[0] - bg[0]) + abs(p[1] - bg[1]) + abs(p[2] - bg[2]) > 24:
                xs.append(x)
                ys.append(y)
    if not xs:
        return im
    m = int(max(max(xs) - min(xs), max(ys) - min(ys)) * margin)
    return im.crop((max(0, min(xs) - m), max(0, min(ys) - m), min(im.width, max(xs) + m), min(im.height, max(ys) + m)))


def ref_views(name, ref_dir):
    if name == "dragon_shadow":
        src = Image.open(os.path.join(ref_dir, "turn_shadow_dragon.jpg"))
        return [src.crop(b) for b in SHADOW]
    src = Image.open(os.path.join(ref_dir, "turn_all.jpg"))
    y0, y1 = ROWS_ALL[name]
    return [src.crop((x0, y0, x1, y1)) for x0, x1 in COLS_ALL]


def sheet(name, blk_dir, ref_dir, out_dir):
    top, lab = 64, 34
    rows = TD.ROWS.get(name, [])
    W, H = CW * 4, top + 2 * (lab + CH) + 60 + ROW_H * (len(rows) + 1)
    sh = Image.new("RGB", (W, H), (10, 11, 15))
    d = ImageDraw.Draw(sh)
    d.text((16, 14), f"{NAMES[name]} — детали, цвет и D39 по развороту владельца", font=font(32), fill=(235, 235, 240))
    refs = ref_views(name, ref_dir)
    for row, label in ((0, "разворот владельца"), (1, "наша модель (детали, цвет, D39)")):
        y = top + row * (lab + CH)
        for i in range(4):
            d.text((i * CW + 12, y + 6), f"{label} — {CAPS[i]}" if i == 0 else CAPS[i], font=font(20),
                   fill=(250, 210, 90) if row else (190, 200, 215))
            im = refs[i] if row == 0 else trim(Image.open(os.path.join(blk_dir, name, VIEWS[i] + ".png")))
            sh.paste(fit(im, CW - 8, CH - 8), (i * CW + 4, y + lab + 4))
    # таблица деталей
    y = top + 2 * (lab + CH) + 24
    cols = [(16, "деталь"), (820, "на листе: где и сколько"), (1640, "было (шаг 2)"), (1940, "стало")]
    for x, h in cols:
        d.text((x, y), h, font=font(21), fill=(190, 200, 215))
    d.line((12, y + ROW_H - 2, W - 12, y + ROW_H - 2), fill=(60, 66, 80), width=1)
    f = font(19)
    for i, (det, where, was, now) in enumerate(rows):
        yy = y + ROW_H * (i + 1) + 2
        d.text((16, yy), det, font=f, fill=(235, 235, 240))
        d.text((820, yy), where, font=f, fill=(200, 205, 215))
        d.text((1640, yy), was, font=f, fill=STATUS.get(was, (220, 220, 220)))
        d.text((1940, yy), now, font=f, fill=STATUS.get(now, (220, 220, 220)))
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, f"{name}_turnaround.jpg")
    sh.save(p, quality=90)
    return p


if __name__ == "__main__":
    blk, ref, out = sys.argv[1:4]
    for n in NAMES:
        if os.path.exists(os.path.join(blk, n, "front.png")):
            print(sheet(n, blk, ref, out))
