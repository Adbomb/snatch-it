"""Лист-схема 40 зон для владельца: небо, стены-уступы в шашку с подтёками верхнего слоя, пол-шашка (схема, не модель).

Вызывается из scripts/levels/palette40.py --sheet <файл.png>. Цвет неба — по словам из колонки «небо / туман».
Зависит от Pillow и шрифтов Windows (Arial).
"""

import re

from PIL import Image, ImageDraw, ImageFont

SKY_WORDS = [
    ("тёмно-красн", "5A1A20"), ("ночное", "202A5C"), ("тёмное", "1E2A48"), ("розово-голуб", "E8B8E0"),
    ("оранжево-розов", "F2A07A"), ("розоват", "F5C8D8"), ("оранж", "F2A060"), ("жёлт", "F2D59A"),
    ("золот", "F2CF8A"), ("тёпл", "F0C890"), ("фиолет", "6A4A9A"), ("сирен", "B8A8E8"),
    ("бирюз", "7FD8D0"), ("зеленоват", "B8D8A8"), ("дымн", "9A7A68"), ("белёс", "DCE8F2"),
    ("бледно", "CFE4F5"), ("глубокое", "3FA8F0"), ("ярко-голуб", "5EC8FF"), ("пастельн", "BFE2FF"),
    ("голуб", "7FC4FF"), ("чист", "9FD0FF"), ("ясн", "AFD8FF"), ("светл", "CFE8FF"),
]


def sky_of(text):
    t = text.split("/")[0].lower()  # небо — до «/», после — туман
    for word, hx in SKY_WORDS:
        if word in t:
            return hx
    return "9FC8F0"


def mix(a, b, k):
    """Смесь двух цветов hex: k — доля a."""
    ca = [int(a[i : i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i : i + 2], 16) for i in (0, 2, 4)]
    return "".join("%02X" % round(x * k + y * (1 - k)) for x, y in zip(ca, cb))


def sheet(zs, path):
    font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 15)
    small = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 13)
    W, H, cols = 300, 210, 8
    img = Image.new("RGB", (W * cols, H * 5), "#111")
    d = ImageDraw.Draw(img)
    for i, z in enumerate(zs):
        x0, y0 = (i % cols) * W, (i // cols) * H
        sky = sky_of(z["sky"])
        if "свечение" in z["plants"]:  # тёмная ступень: ночное небо и туман — в оттенок ступени, не общий синий
            sky = mix(z["walls"][0], "10142A", 0.45)
        d.rectangle([x0, y0, x0 + W - 1, y0 + H - 1], fill="#" + sky)
        fy = y0 + 120
        for k in range(6):
            for j in range(10):
                col = z["floors"][(j + k) % 2]
                d.rectangle(
                    [x0 + 40 - k * 8 + j * (22 + k * 2), fy + k * 15, x0 + 40 - k * 8 + (j + 1) * (22 + k * 2), fy + k * 15 + 15],
                    fill="#" + col,
                )
        for side in (0, 1):
            for s in range(4):
                yy = y0 + 30 + s * 25
                w = 30 + s * 12
                xa = x0 + (0 if side == 0 else W - w)
                for b in range(0, w, 6):
                    for q in range(0, 25, 6):
                        col = z["walls"][((b // 6) + (q // 6)) % 2]
                        d.rectangle([xa + b, yy + q, xa + min(b + 6, w), yy + min(q + 6, 25)], fill="#" + col)
                d.rectangle([xa, yy, xa + w, yy + 4], fill="#" + z["top"])
                for b in range(0, w, 5):
                    if (b * 7 + s * 3) % 3:
                        d.rectangle([xa + b, yy + 4, xa + b + 4, yy + 4 + ((b + s) % 3 + 1) * 3], fill="#" + z["top"])
        glow = re.search(r"свечение `([0-9A-F]{6})`", z["plants"])
        if glow:  # тёмная ступень: светящиеся растения на уступах и у подножия
            for side in (0, 1):
                for s in range(4):
                    yy = y0 + 30 + s * 25
                    w = 30 + s * 12
                    xa = x0 + (w - 6 if side == 0 else W - w - 1)
                    d.rectangle([xa, yy - 7, xa + 6, yy - 1], fill="#" + glow.group(1))
            for k in range(6):
                xg = x0 + 30 + k * 45
                d.rectangle([xg, fy - 8, xg + 7, fy - 1], fill="#" + glow.group(1))
        d.rectangle([x0, y0 + H - 38, x0 + W - 1, y0 + H - 1], fill="#111")
        d.text((x0 + 8, y0 + H - 36), "%d. %s %s" % (z["n"], z["biome"], z["stage"]), font=font, fill="white")
        d.text((x0 + 8, y0 + H - 18), z["theme"], font=small, fill="#ccc")
    img.save(path)
    print("лист", path, img.size)
