"""Лист кадров клипов монстра D78 из clip_frames.py: обычный Python + Pillow, без Blender.

  C:\\Users\\uzhgb\\snatch-it-tools\\venv\\Scripts\\python.exe scripts/blender/pilot_prod/clip_sheet.py
      [--set junk] <ID> [<ID> ...]

Читает assets/concepts/monsters/<набор>/clips/<ID>_<клип>_<кадр>.png и пишет туда же <ID>_clips.jpg: ряды idle,
run (сбоку), walk (сбоку), struggle (3/4), подпись — клип и номер кадра (30 к/с). Нет кадров клипа — ряд пропущен.
Зависит от Pillow и шрифтов Windows (Segoe UI).
"""

import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

for _stream in (sys.stdout, sys.stderr):  # русские строки в консоли Windows (cp1252) не должны ронять запуск
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FONT = "C:/Windows/Fonts/segoeui.ttf"
BG, INK, DIM = (24, 26, 36), (240, 242, 248), (160, 166, 184)
CLIPS = (("idle", "Покой"), ("run", "Бег — сбоку"), ("walk", "Шаг — сбоку"), ("struggle", "Сопротивление — 3/4"))
TILE, M, LABEL = 300, 16, 30


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def sheet(folder, item_id):
    rows = []
    for clip, title in CLIPS:
        pat = re.compile(rf"^{re.escape(item_id)}_{clip}_(\d+)\.png$")
        frames = sorted((int(m.group(1)), f) for f in os.listdir(folder) if (m := pat.match(f)))
        if frames:
            rows.append((title, frames))
    if not rows:
        print("нет кадров", item_id)
        return None
    cols = max(len(f) for _, f in rows)
    width = M * 2 + cols * (TILE + M) - M + 200
    height = M + 50 + len(rows) * (TILE + LABEL + M)
    img = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(img)
    d.text((M, M), f"{item_id} — клипы (clips_rig.py), концепт на скелете rig.json", font=font(28), fill=INK)
    y = M + 50
    for title, frames in rows:
        d.text((M, y + TILE // 2), title, font=font(22), fill=INK, anchor="lm")
        for k, (num, name) in enumerate(frames):
            x = M + 200 + k * (TILE + M)
            img.paste(Image.open(os.path.join(folder, name)).convert("RGB").resize((TILE, TILE)), (x, y))
            d.text((x + TILE // 2, y + TILE + 4), f"кадр {num} ({num / 30:.2f} с)", font=font(18), fill=DIM,
                   anchor="mt")
        y += TILE + LABEL + M
    out = os.path.join(folder, f"{item_id}_clips.jpg")
    img.save(out, "JPEG", quality=88)
    print("лист:", os.path.relpath(out, REPO), img.size, flush=True)
    return out


def main(args):
    rig_set = "junk"
    if "--set" in args:
        rig_set = args[args.index("--set") + 1]
        args = [a for a in args if a not in ("--set", rig_set)]
    folder = os.path.join(REPO, "assets", "concepts", "monsters", rig_set, "clips")
    for item_id in args:
        sheet(folder, item_id)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
