"""Картинка для отчёта дизайнеру (правило владельца 2026-11-29): PNG/JPG, длинная сторона ≤ 2560 px (больше —
уменьшается с сохранением пропорций). Запуск: python scripts/review/review_image.py <вход> <выход.png|.jpg>
"""

import sys

from PIL import Image

LIMIT = 2560
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src)
if max(im.size) > LIMIT:
    k = LIMIT / max(im.size)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
if out.lower().endswith((".jpg", ".jpeg")):
    im.convert("RGB").save(out, quality=90)
else:
    im.save(out, optimize=True)
print("REVIEW_IMAGE", out, im.size)
