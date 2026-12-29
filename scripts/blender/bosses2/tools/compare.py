"""Кадры модели рядом с листом: cmp_<кадр>.jpg = окно листа | кадр, одной высоты.

compare.py <лист.jpg> <папка кадров> '{"front": [40, 280, 730, 1230], …}' — окна видов на листе, в точках листа.
Кадр «front.png» берёт окно вида целиком, «front_100_300_400_600.png» — своё окно x0, y0, x1, y1.
"""

import glob
import json
import os
import sys

from PIL import Image

sheet, folder, full = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
ref = Image.open(sheet).convert("RGB")
for path in sorted(glob.glob(folder + "/*.png")):
    name = os.path.basename(path)[:-4]
    kind, *box = name.split("_")
    if kind not in full:
        continue
    try:
        box = [float(x) for x in box] or full[kind]
    except ValueError:
        continue
    shot = Image.open(path).convert("RGB")
    crop = ref.crop([round(x) for x in box])
    crop = crop.resize((round(crop.width * shot.height / crop.height), shot.height), Image.LANCZOS)
    pair = Image.new("RGB", (crop.width + shot.width + 8, shot.height), "white")
    pair.paste(crop, (0, 0))
    pair.paste(shot, (crop.width + 8, 0))
    if pair.width > 2560:
        pair = pair.resize((2560, round(pair.height * 2560 / pair.width)), Image.LANCZOS)
    pair.save(f"{folder}/cmp_{name}.jpg", quality=92)
    print("лист | модель:", f"{folder}/cmp_{name}.jpg", pair.size)
