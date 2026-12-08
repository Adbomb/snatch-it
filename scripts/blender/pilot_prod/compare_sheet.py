"""Лист «концепт → модель» пилота П0 (D78) из кадров compare.py: обычный Python + Pillow, без Blender.

  C:\\Users\\uzhgb\\snatch-it-tools\\venv\\Scripts\\python.exe scripts/blender/pilot_prod/compare_sheet.py
      [--set junk] [<ID> ...]

Без ID — все существа набора, у которых есть assets/concepts/monsters/<набор>/compare/<ID>_compare.json
(набор — --set, по умолчанию pilot; у ID Свалки Junk* — junk).
Пишет туда же <ID>_concept_vs_model.jpg (≤ 2560 px по длинной стороне, как картинки отчётов дизайнеру): сверху ряд
«Концепт», под ним «Модель (N треугольников)» — те же виды (3/4 спереди, сбоку, сзади), тот же свет и камера;
внизу — бюджет, частей, карты и предупреждения compare.py. Нет кадра — серая заглушка с подписью.
Зависит от Pillow и шрифтов Windows (Segoe UI).
"""

import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

for _stream in (sys.stdout, sys.stderr):  # русские строки в консоли Windows (cp1252) не должны ронять запуск
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SETS = {"pilot": "пилот П0 (D78)", "junk": "Свалка (Э3, D80, D83)", "flea": "Барахолка (Э3, D94, D95)"}  # набор → подпись листа
DIR = os.path.join(REPO, "assets", "concepts", "monsters", "pilot", "compare")  # main меняет по --set
SET = "pilot"
FONT = "C:/Windows/Fonts/segoeui.ttf"
FONTB = "C:/Windows/Fonts/segoeuib.ttf"
BG, PANEL, INK, DIM, WARN_INK = (24, 26, 36), (36, 39, 52), (240, 242, 248), (160, 166, 184), (255, 196, 92)
HOLE = (62, 66, 82)
MAX_SIDE = 2560
TILE = (760, 950)  # кадр 800 × 1000 чуть меньше: три в ряд с полями укладываются в 2560
M, GAP = 24, 12
VIEW_RU = {"34": "3/4 спереди", "side": "Сбоку", "back": "Сзади"}
RARITY_RU = {"Common": "Обычное", "Rare": "Редкое", "Epic": "Эпическое", "Legendary": "Легендарное",
             "Secret": "Секретное"}

_fonts = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        try:
            _fonts[key] = ImageFont.truetype(FONTB if bold else FONT, size)
        except OSError:
            _fonts[key] = ImageFont.load_default()
    return _fonts[key]


def plural(n, one, few, many):
    """1 треугольник, 2 треугольника, 5 треугольников."""
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def num(n):
    return f"{int(n):,}".replace(",", " ")  # 3 412 — с пробелом, как в отчётах


def tile(path, caption):
    """Кадр в рамке TILE (вписан с сохранением пропорций); нет файла — заглушка."""
    im = Image.new("RGB", TILE, HOLE)
    if path and os.path.exists(path):
        src = Image.open(path).convert("RGB")
        src.thumbnail(TILE, Image.LANCZOS)
        im.paste(src, ((TILE[0] - src.width) // 2, (TILE[1] - src.height) // 2))
    else:
        d = ImageDraw.Draw(im)
        d.text((TILE[0] // 2, TILE[1] // 2), f"нет кадра: {caption}", font=font(28), fill=DIM, anchor="mm")
    return im


def wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=fnt) <= width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def sheet(item_id):
    with open(os.path.join(DIR, f"{item_id}_compare.json"), encoding="utf-8") as f:
        data = json.load(f)
    views = data.get("views") or ["34", "side", "back"]
    n = data.get("tris_model", 0)
    rows = (("Концепт", "concept", f"блок-аут, {num(data.get('tris_concept', 0))} "
             f"{plural(data.get('tris_concept', 0), 'треугольник', 'треугольника', 'треугольников')}"),
            (f"Модель ({num(n)} {plural(n, 'треугольник', 'треугольника', 'треугольников')})", "model",
             f"{data.get('parts', '?')} частей Motor6D, карты цвет + нормали {data.get('tex') or '?'}²"))
    width = M * 2 + len(views) * TILE[0] + (len(views) - 1) * GAP
    title_h, head_h, row_h, foot_line = 92, 44, 58, 34
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    notes = [f"Тот же свет и та же камера: {data.get('light', '')}.",
             f"Бюджет D78: ≤ {num(data.get('tris_budget', 3500))} треугольников, 10–25 частей. "
             f"Масштаб FBX к концепту ×{data.get('scale_ratio', 1)}."]
    notes += [f"Внимание: {w}" for w in data.get("warnings", [])]
    note_lines = [(ln, note.startswith("Внимание:")) for note in notes
                  for ln in wrap(probe, note, font(24), width - 2 * M)]
    height = (M + title_h + head_h + len(rows) * (row_h + TILE[1] + GAP) + len(note_lines) * foot_line + M)
    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)
    rarity = RARITY_RU.get(data.get("rarity"), data.get("rarity", ""))
    d.text((M, M), f"{data.get('name_ru', item_id)} ({item_id}) — концепт → модель", font=font(46, True), fill=INK)
    d.text((M, M + 58), f"{rarity}; {SETS.get(SET, SET)}; кадры Blender, не Studio", font=font(24), fill=DIM)
    y = M + title_h
    for k, v in enumerate(views):
        x = M + k * (TILE[0] + GAP)
        d.text((x + TILE[0] // 2, y + head_h // 2), VIEW_RU.get(v, v), font=font(28, True), fill=DIM, anchor="mm")
    y += head_h
    for title, key, sub in rows:
        d.rectangle((M, y, width - M, y + row_h - 6), fill=PANEL)
        d.text((M + 16, y + (row_h - 6) // 2), title, font=font(32, True), fill=INK, anchor="lm")
        tw = d.textlength(title, font=font(32, True))
        d.text((M + 16 + tw + 24, y + (row_h - 6) // 2), sub, font=font(24), fill=DIM, anchor="lm")
        y += row_h
        for k, v in enumerate(views):
            name = (data.get("files", {}).get(key) or {}).get(v)
            img.paste(tile(os.path.join(DIR, name) if name else None, f"{key} {v}"), (M + k * (TILE[0] + GAP), y))
        y += TILE[1] + GAP
    for ln, is_warn in note_lines:
        d.text((M, y), ln, font=font(24), fill=WARN_INK if is_warn else DIM)
        y += foot_line
    if max(img.size) > MAX_SIDE:
        k = MAX_SIDE / max(img.size)
        img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    out = os.path.join(DIR, f"{item_id}_concept_vs_model.jpg")
    img.save(out, "JPEG", quality=90, optimize=True)
    print("лист:", os.path.relpath(out, REPO), img.size, flush=True)
    return out


def main(args):
    global DIR, SET
    ids = [a for a in args if not a.startswith("--")]
    if "--set" in args and args.index("--set") + 1 < len(args):
        SET = args[args.index("--set") + 1]
        ids.remove(SET)
    elif ids and all(i.startswith("Junk") for i in ids):
        SET = "junk"
    DIR = os.path.join(REPO, "assets", "concepts", "monsters", SET, "compare")
    if not ids:
        ids = sorted(f[: -len("_compare.json")] for f in os.listdir(DIR) if f.endswith("_compare.json")) \
            if os.path.isdir(DIR) else []
    if not ids:
        print("нет данных compare.py в", os.path.relpath(DIR, REPO))
        return 1
    for item_id in ids:
        sheet(item_id)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
