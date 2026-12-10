"""Лист серой болванки: референс | 3/4 сверху, сбоку (суставы подписаны) | спереди снизу.

Запуск: python anatomy_sheet.py <папка болванок> <папка референсов> <папка листов>
Берёт кадры anatomy_blockout.py (side.png, front.png, q34.png, info.json). Зависит от Pillow.
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

NAMES = {"dragon_fire": "Огненный дракон", "dragon_shadow": "Теневой дракон", "griffin": "Грифон",
         "turtle": "Кристальная черепаха", "golem": "Лесной голем", "wolf": "Ледяной волк"}
W, H = 900, 800


def font(size, bold=False):
    for f in ("segoeuib.ttf" if bold else "segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(os.path.join("C:/Windows/Fonts", f), size)
        except OSError:
            pass
    return ImageFont.load_default()


def fit(img, w, h, bg=(20, 21, 26)):
    img = img.convert("RGB")
    k = min(w / img.width, h / img.height)
    img = img.resize((int(img.width * k), int(img.height * k)))
    cell = Image.new("RGB", (w, h), bg)
    cell.paste(img, ((w - img.width) // 2, (h - img.height) // 2))
    return cell


def label_side(img, joints):
    d = ImageDraw.Draw(img)
    f = font(22, True)
    used = []
    for name, (x, y) in sorted(joints.items(), key=lambda kv: kv[1][1]):
        tx = x + 26 if x < W * 0.62 else x - 26 - d.textlength(name, font=f)
        ty = y - 14
        while any(abs(ty - u[1]) < 26 and abs(tx - u[0]) < 170 for u in used):
            ty += 26
        used.append((tx, ty))
        d.line([(x, y), (tx if tx > x else tx + d.textlength(name, font=f), ty + 14)], fill=(255, 196, 64), width=2)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 196, 64), outline=(0, 0, 0), width=2)
        d.rectangle([tx - 4, ty - 1, tx + d.textlength(name, font=f) + 4, ty + 28], fill=(0, 0, 0))
        d.text((tx, ty), name, font=f, fill=(255, 220, 120))
    return img


def sheet(blk, ref_dir, out, name):
    src = os.path.join(blk, name)
    info = json.load(open(os.path.join(src, "info.json"), encoding="utf-8"))
    ref = fit(Image.open(os.path.join(ref_dir, name + ".png")), W, H)
    side = label_side(Image.open(os.path.join(src, "side.png")).convert("RGB"), info["joints_side"])
    front = Image.open(os.path.join(src, "front.png")).convert("RGB")
    q34 = Image.open(os.path.join(src, "q34.png")).convert("RGB")
    top = 70
    sh = Image.new("RGB", (2 * W, 2 * H + top + 2 * 44), (14, 14, 18))
    d = ImageDraw.Draw(sh)
    d.text((24, 14), f"{NAMES[name]} — серая болванка на скелете (шаг 2)", font=font(36, True), fill="white")
    cells = [(ref, "референс (только «кто это»)"), (q34, "болванка 3/4"),
             (side, "сбоку — суставы подписаны"), (front, "спереди")]
    for i, (img, cap) in enumerate(cells):
        x, y = (i % 2) * W, top + (i // 2) * (H + 44)
        d.text((x + 20, y + 6), cap, font=font(26, True), fill=(220, 220, 230))
        sh.paste(img, (x, y + 44))
    sh.save(os.path.join(out, f"{name}_blockout.jpg"), quality=90)
    return info


if __name__ == "__main__":
    blk, ref_dir, out = sys.argv[1:4]
    os.makedirs(out, exist_ok=True)
    for n in NAMES:
        if os.path.exists(os.path.join(blk, n, "info.json")):
            print(n, sheet(blk, ref_dir, out, n)["faces"])
