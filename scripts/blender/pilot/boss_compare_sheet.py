"""Лист «монстр рядом с боссом» (D99, правило 4): кадры boss_compare.py, развороты концепта и чек-лист с галочками.

Запуск: python scripts/blender/pilot/boss_compare_sheet.py <ID>
Читает assets/concepts/monsters/pilot/raw/<ID>/compare/ (кадры и compare.json) и raw/<ID>/meta.json (QUALITY,
размеры, гэг); пишет assets/concepts/monsters/pilot/<ID>_vs_boss.png.
Зависит от Pillow и scripts/blender/pilot/sheet.py (шрифты, шапка, галочки).
"""

import json
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet as SH  # noqa: E402


def num(n):
    """Число с пробелом между тысячами: 5 424."""
    return f"{n:,}".replace(",", " ")


def main(cid):
    raw = os.path.join(SH.RAW, cid)
    cmp_dir = os.path.join(raw, "compare")
    info = json.load(open(os.path.join(cmp_dir, "compare.json"), encoding="utf-8"))
    meta = json.load(open(os.path.join(raw, "meta.json"), encoding="utf-8"))
    mon, boss = info["monster"], info["boss"]
    W, M, G = SH.W, SH.M, SH.GAP
    full = W - 2 * M
    half = (full - G) // 2
    third = (full - 2 * G) // 3
    quarter = (full - 3 * G) // 4
    rows = [  # (высота, [(файл, подпись), ...])
        (1290, [(os.path.join(cmp_dir, "pair_34.png"), "3/4: слева Сфинкс (уменьшен до роста монстра), справа "
                 + mon["name"] + " — один свет, одна камера")]),
        (700, [(os.path.join(cmp_dir, "pair_front.png"), "Спереди"), (os.path.join(cmp_dir, "pair_side.png"), "Сбоку")]),
        (720, [(os.path.join(cmp_dir, "face_boss.png"), "Морда Сфинкса"),
               (os.path.join(cmp_dir, "face_monster.png"), "Морда: " + mon["name"]),
               (os.path.join(cmp_dir, "pair_game.png"), "Настоящий масштаб (стады), как в игре")]),
        (640, [(os.path.join(raw, v + ".png"), c) for v, c in (("idle_back", "Сзади"), ("idle_34back", "3/4 сзади"),
                                                               ("gag_34", "Гэг «магнитная буря»"),
                                                               ("run_a", "Бег: шаг"))]),
    ]
    quality = meta.get("QUALITY") or []
    h_panel = 70 + 52 * max(len(quality), 7) + 20
    H = 110 + 16 + sum(h + G for h, _ in rows) + h_panel + 60
    img = Image.new("RGB", (W, H), SH.BG)
    dr = ImageDraw.Draw(img)
    SH.header(dr, f"{mon['name']} рядом со Сфинксом — уровень босса?",
              f"{cid} · D99, правило 4 · один свет и одна камера; на верхних кадрах Сфинкс уменьшен до роста монстра "
              f"({mon['height']:.2f} ст.)", rarity=meta.get("RARITY"))
    y = 126
    for h, tiles in rows:
        n = len(tiles)
        w = {1: full, 2: half, 3: third, 4: quarter}[n]
        for i, (path, cap) in enumerate(tiles):
            x = M + i * (w + G)
            dr.rectangle((x, y, x + w - 1, y + h - 1), fill=SH.PANEL)
            SH.image_box(img, dr, x, y, w, h - 44, path, "нет кадра")
            dr.text((x + 14, y + h - 38), cap, font=SH.font(24, True), fill=SH.INK)
        y += h + G
    # чек-лист с галочками | числа и бюджет
    wl = 1300
    dr.rectangle((M, y, M + wl - 1, y + h_panel - 1), fill=SH.PANEL)
    dr.text((M + 20, y + 14), "Чек-лист качества D99 (docs/CREATURE_QUALITY.md)", font=SH.font(28, True), fill=SH.INK)
    yy = y + 70
    for label, ok, note in quality:
        SH.tick(dr, M + 20, yy + 4, bool(ok))
        dr.text((M + 60, yy), str(label), font=SH.font(24, True), fill=SH.INK)
        dr.text((M + 560, yy + 3), str(note), font=SH.font(21), fill=SH.DIM)
        yy += 52
    x2 = M + wl + G
    w2 = W - M - x2
    dr.rectangle((x2, y, x2 + w2 - 1, y + h_panel - 1), fill=SH.PANEL)
    dr.text((x2 + 20, y + 14), "Числа", font=SH.font(28, True), fill=SH.INK)
    gag = (meta.get("size_gag") or {}).get("height")
    lines = [
        f"{mon['name']}: рост {mon['height']:.2f} ст." + (f" (гэг {gag:.2f}; Legendary ≤ 7)" if gag else "")
        + f", частей {mon['parts']}, треугольников {num(mon['tris'])}",
        f"Сфинкс: рост {boss['height']:.2f} ст., частей {boss['parts']}, треугольников {num(boss['tris'])}",
        "Бюджет по редкостям (предложение до замера FPS): Common ~4 000, Rare ~5 000, Epic ~6 500, "
        "Legendary ~8 000 треугольников.",
        "Замер FPS башни на эмуляции телефона — в очереди записей (нужна активная Studio); решение — владельца.",
        "Концепт: в Blender, кольца D39 процедурные; у Сфинкса — запечённые карты игровой модели.",
    ]
    yy = y + 70
    for line in lines:
        yy = SH.text_block(dr, (x2 + 20, yy), "• " + line, SH.font(22), w2 - 40, fill=SH.INK, gap=5) + 10
    out = os.path.join(SH.OUT, f"{cid}_vs_boss.png")
    img.save(out)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
