"""Лист-витрина набора босса D99 (boss_kit.py) из кадров boss_kit_render.py: обычный Python + Pillow, без Blender.

  python scripts/blender/pilot/boss_kit_sheet.py
Читает assets/concepts/monsters/pilot/raw/boss_kit/ (кадры и kit.json), пишет в assets/concepts/monsters/pilot/
(папка не в git) три листа: boss_kit_1_face.png (морда: детали и морды в сборе), boss_kit_2_paws_gear.png (лапы и
украшения), boss_kit_3_patterns_palettes.png (узоры и палитры зон). Под каждым кадром — подпись, тема палитры и
треугольники детали (с подложкой).
Зависит от Pillow и scripts/blender/pilot/sheet.py (шрифты, цвета листа).
"""

import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as SH  # noqa: E402

RAW = os.path.join(SH.RAW, "boss_kit")
W, M, GAP, COLS = 2520, 36, 16, 6
TILE = (W - 2 * M - (COLS - 1) * GAP) // COLS
CAP = 64
BG, CARD = SH.BG, SH.PANEL
INK, DIM = SH.INK, SH.DIM
ROLE = {"main": "основной", "pattern": "узор", "light": "светлый", "dark": "тёмный", "metal": "металл", "gem": "самоцвет"}


def num(n):
    return f"{n:,}".replace(",", " ")


def header(dr, title, sub):
    dr.text((M, 18), title, font=SH.font(46, True), fill=INK)
    dr.text((M + 2, 80), sub, font=SH.font(24), fill=DIM)
    return 128


def section(dr, y, text):
    dr.text((M, y), text, font=SH.font(32, True), fill=INK)
    return y + 50


def tiles(img, dr, y, items, cols=COLS, big=False):
    tile = TILE if not big else (W - 2 * M - (cols - 1) * GAP) // cols
    for i, it in enumerate(items):
        x = M + (i % cols) * (tile + GAP)
        yy = y + (i // cols) * (tile + CAP + GAP)
        dr.rounded_rectangle((x, yy, x + tile, yy + tile + CAP), 14, fill=CARD)
        path = os.path.join(RAW, it.get("file", ""))
        if os.path.exists(path):
            im = Image.open(path).convert("RGB").resize((tile - 12, tile - 12), Image.LANCZOS)
            img.paste(im, (x + 6, yy + 6))
        else:
            dr.text((x + 20, yy + tile / 2), "нет кадра: " + it.get("error", ""), font=SH.font(20), fill=DIM)
        dr.text((x + 12, yy + tile + 2), it["label"], font=SH.font(23 if not big else 26, True), fill=INK)
        meta = f"{it.get('theme_ru', it['theme'])} · {num(it['tris'])} тр." if "tris" in it else it["theme"]
        dr.text((x + 12, yy + tile + 32), meta, font=SH.font(19), fill=DIM)
    rows = (len(items) + cols - 1) // cols
    return y + rows * (tile + CAP + GAP) + 20


def height_of(n, cols=COLS, big=False):
    tile = TILE if not big else (W - 2 * M - (cols - 1) * GAP) // cols
    return ((n + cols - 1) // cols) * (tile + CAP + GAP) + 20 + 50


def save(img, name):
    out = os.path.join(SH.OUT, name)
    img.save(out)
    print("лист:", out, img.size)


def note(dr, y, lines):
    for line in lines:
        dr.text((M, y), line, font=SH.font(22), fill=DIM)
        y += 32
    return y + 8


def main():
    data = json.load(open(os.path.join(RAW, "kit.json"), encoding="utf-8"))
    items = data["items"]
    by = {}
    for it in items:
        by.setdefault(it["cat"], []).append(it)

    # 1. морда
    h = 128 + height_of(len(by["face"])) + height_of(len(by["faces"]), 3, True) + 120
    img = Image.new("RGB", (W, h), BG)
    dr = ImageDraw.Draw(img)
    y = header(dr, "Набор босса D99 — 1. Морда",
               "Детали Царя-магнита и Сфинкса с параметрами (размер, цвет, поворот): boss_kit.py. Новый монстр — своё "
               "тело и силуэт + детали набора.")
    y = section(dr, y, "Детали: глаза, веки, брови, носы, рты, щёки")
    y = tiles(img, dr, y, by["face"])
    y = section(dr, y, "Морды в сборе — одна голова-болванка, разные детали и палитры зон (FaceLayout)")
    y = tiles(img, dr, y, by["faces"], 3, True)
    note(dr, y, ["Веки и брови — отдельные части (двигаются в позах и гэге), как у Сфинкса. Блик всегда сверху слева."])
    save(img, "boss_kit_1_face.png")

    # 2. лапы и украшения
    h = 128 + height_of(len(by["paws"])) + height_of(len(by["gear"])) + 120
    img = Image.new("RGB", (W, h), BG)
    dr = ImageDraw.Draw(img)
    y = header(dr, "Набор босса D99 — 2. Лапы и украшения",
               "Лапы — со звеном голени (d39_limbs): звенья заходят друг в друга, суставов-дисков нет.")
    y = section(dr, y, "Лапы: кошачья, собачья, копыто, птичья, ящера, нога-колонна")
    y = tiles(img, dr, y, by["paws"])
    y = section(dr, y, "Украшения: короны, обруч, нагрудники, манжета, пояс, кольцо на хвост, самоцветы, веер")
    y = tiles(img, dr, y, by["gear"])
    note(dr, y, ["Веер лучей — грива Царя-магнита v4 (спереди: короткие лучи с камнем и длинные с золотом через один)."])
    save(img, "boss_kit_2_paws_gear.png")

    # 3. узоры и палитры
    pals = data["palettes"]
    zones = {}
    for t, p in pals.items():
        zones.setdefault(p["zone"], []).append((t, p))
    sw, sh_ = 120, 86
    block_h = 52 + sh_ + 40
    h = 128 + height_of(len(by["patterns"])) + 50 + len(zones) * (50 + block_h * 2) + 140
    img = Image.new("RGB", (W, h), BG)
    dr = ImageDraw.Draw(img)
    y = header(dr, "Набор босса D99 — 3. Узоры и палитры зон",
               "Узоры — накладки на плоский внешний слой тела (как молнии Царя). Палитры — по 4 на зону, 6 основных "
               "цветов + радужка; оттенки считаются сами.")
    y = section(dr, y, "Узоры: молния, полосы, ряды, пятна, кромка D39")
    y = tiles(img, dr, y, by["patterns"])
    y = section(dr, y, "Палитры зон")
    for z in sorted(zones):
        dr.text((M, y), f"Зона {z} — {zones[z][0][1]['zone_ru']}", font=SH.font(28, True), fill=INK)
        y += 46
        bw = (W - 2 * M - GAP) // 2
        for i, (t, p) in enumerate(zones[z]):
            x = M + (i % 2) * (bw + GAP)
            yy = y + (i // 2) * block_h
            dr.rounded_rectangle((x, yy, x + bw, yy + block_h - 12), 12, fill=CARD)
            dr.text((x + 16, yy + 8), f"{p['name']}  ({t})", font=SH.font(24, True), fill=INK)
            cols = list(p["base"].items()) + [("iris", p["iris"])]
            for j, (role, hexv) in enumerate(cols):
                sx0 = x + 16 + j * (sw + 14)
                dr.rounded_rectangle((sx0, yy + 44, sx0 + sw, yy + 44 + sh_ - 26), 8, fill=SH.hexrgb(hexv),
                                     outline=SH.LINE)
                dr.text((sx0, yy + 44 + sh_ - 22), ROLE.get(role, "радужка"), font=SH.font(17, True), fill=INK)
                dr.text((sx0, yy + 44 + sh_ - 2), "#" + hexv, font=SH.font(15), fill=DIM)
        y += ((len(zones[z]) + 1) // 2) * block_h + 8
    note(dr, y, ["Ключи: основной — тело; узор — молнии, полосы, пятна; светлый — морда, брюхо; тёмный — грива, "
                 "копыта; металл — короны, пояса; самоцвет — камни. Кольца D39 — на основном, узоре, светлом и металле."])
    save(img, "boss_kit_3_patterns_palettes.png")


main()
