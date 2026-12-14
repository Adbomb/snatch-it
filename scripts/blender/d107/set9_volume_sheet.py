"""Лист сверки серых объёмов set9 с референсом: наш силуэт поверх вида листа и наоборот (владелец 2026-12-14).

Что делает: для видов спереди, сбоку, сзади берёт кроп листа set9 (×3) и рендер `vol/<вид>.png` того же кадра
(set9_volume_blend.py). Верхний ряд — референс с голубым контуром нашего объёма (где контур вне зверя — у нас лишнее,
где зверь вне контура — не хватает); средний — наш серый объём с красным контуром референса; нижний — 3/4 референса
и наш 3/4. Совпадение силуэтов (IoU) печатается в консоль — частная проверка, не цель (память владельца).
Лист: assets/concepts/monsters/set9/<slug>/volumes.png.
Запуск: python scripts/blender/d107/set9_volume_sheet.py [slug …]
От чего зависит: Pillow, numpy, set9_skeletons, set9_masks.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import set9_masks as M  # noqa: E402
import set9_skeletons as S  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
REF = os.path.join(ROOT, "assets", "concepts", "refs_d107", "set9.png")
OUT = os.path.join(ROOT, "assets", "concepts", "monsters", "set9")
UP = 3
FONT = "C:/Windows/Fonts/arial.ttf"
NAMES = {"front": "спереди", "side": "сбоку", "back": "сзади"}


def edge(mask, k=5):
    """Контур маски толщиной ~k пикселей."""
    return ImageChops.subtract(mask.filter(ImageFilter.MaxFilter(k)), mask.filter(ImageFilter.MinFilter(3)))


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 16 * len(text) + 20, 40], fill=(0, 0, 0))
    d.text((10, 6), text, fill=(255, 255, 255), font=ImageFont.truetype(FONT, 26))
    return im


def sheet(cr, sub="vol"):
    """sub — папка рендеров вида: vol (серые объёмы, set9_volume_blend) или sculpt (лепка в Blender, set9_sculpt)."""
    slug = cr["slug"]
    ref = Image.open(REF).convert("RGB")
    top, mid, ious = [], [], []
    for v in ("front", "side", "back"):
        x0, y0, x1, y1 = cr["views"][v]["box"]
        size = ((x1 - x0) * UP, (y1 - y0) * UP)
        rc = ref.crop((x0, y0, x1, y1)).resize(size, Image.LANCZOS)
        rm = M.ref_mask(slug, v).resize(size, Image.NEAREST)
        our = Image.open(os.path.join(OUT, slug, sub, v + ".png")).convert("RGBA")
        om = our.split()[3].point(lambda a: 255 if a > 128 else 0)
        a, bm = np.asarray(rm) > 0, np.asarray(om) > 0
        ious.append((v, (a & bm).sum() / max((a | bm).sum(), 1)))
        dim = Image.blend(rc, Image.new("RGB", size, (0, 0, 0)), 0.25)
        dim.paste((60, 230, 255), (0, 0), edge(om))
        top.append(label(dim, NAMES[v] + ": лист + наш контур"))
        bg = Image.new("RGB", size, (24, 28, 36))
        bg.paste(our, (0, 0), our)
        bg.paste((255, 70, 70), (0, 0), edge(rm))
        mid.append(label(bg, NAMES[v] + ": наш объём + контур листа"))
    x0, y0, x1, y1 = cr["views"]["q34"]["box"]
    q = ref.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.LANCZOS)
    oq = Image.open(os.path.join(OUT, slug, sub, "q34.png")).convert("RGB")
    oq = oq.resize((round(oq.width * q.height / oq.height), q.height), Image.LANCZOS)
    bot = [label(q, "3/4: лист"), label(oq, "3/4: наш " + ("серый объём" if sub == "vol" else "лепка в Blender"))]
    rows = [top, mid, bot]
    W = max(sum(p.width for p in r) + 20 * (len(r) - 1) for r in rows) + 40
    H = 70 + sum(max(p.height for p in r) for r in rows) + 20 * len(rows)
    out = Image.new("RGB", (W, H), (18, 22, 30))
    d = ImageDraw.Draw(out)
    what = " — серые объёмы на скелете" if sub == "vol" else " — лепка в Blender на скелете"
    d.text((20, 18), cr["title"] + what, fill=(255, 255, 255),
           font=ImageFont.truetype(FONT, 32))
    y = 70
    for r in rows:
        x = 20
        for p in r:
            out.paste(p, (x, y))
            x += p.width + 20
        y += max(p.height for p in r) + 20
    path = os.path.join(OUT, slug, "volumes.png" if sub == "vol" else sub + ".png")
    out.save(path)
    print("VOL_SHEET", path, out.size, " ".join(f"{v} {i:.2f}" for v, i in ious))


if __name__ == "__main__":
    args = sys.argv[1:]
    sub = "vol"
    if "--sub" in args:
        i = args.index("--sub")
        sub = args[i + 1]
        del args[i:i + 2]
    want = set(args)
    for cr in S.CREATURES:
        if not want or cr["slug"] in want:
            sheet(cr, sub)
