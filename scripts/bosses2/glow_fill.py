"""Карта свечения с ровной слабой подсветкой всего тела (как make_fill у монстров тёмных зон, D107): в грозу мех и сталь видны
своим цветом, а не синим светом сцены; днём прибавка незаметна. Свет сцены не меняется (D142 п. 6).
Из <босс>_<карта>_glow.png делает рядом <босс>_<карта>_fill.png; её и грузить в EmissiveMaskContent.
Запуск: python scripts/bosses2/glow_fill.py <босс> <сила 0…255>"""

import glob
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
boss, level = sys.argv[1], int(sys.argv[2])
for path in sorted(glob.glob(os.path.join(ROOT, "assets", "textures", "art", boss, "*_glow.png"))):
    glow = np.asarray(Image.open(path).convert("L"))
    out = path.replace("_glow.png", "_fill.png")
    Image.fromarray(np.maximum(glow, level).astype(np.uint8)).convert("RGB").save(out, optimize=True)
    print("FILL", os.path.basename(out), glow.shape, "свечения %.1f %%" % (100 * float((glow > level).mean())))
