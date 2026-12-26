"""Лист движения новой сцены босса (D138) без Studio: рисует коробками кадры из scripts/lune/boss_scene_dump.luau.

Пёс — коробки частей скелета, игрок — столбик 5.4 стада с шаром перед собой, на земле — сетка 8 стадов, кусты — зелёные
линии на 24.5 от оси. Вид — из камеры сцены (cam), сбоку (side) или сверху (top). Нужен, чтобы увидеть силуэт, шаг между
кадрами и композицию до проб в игре; окончательно — кадры из Studio.

Запуск: python scripts/review/boss_scene_sheet.py <кадры.json> <лист.jpg> [cam|side|top] [столбцов] [ширина кадра]
"""

import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FACES = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
LIGHT = np.array([0.35, 0.85, 0.4]) / np.linalg.norm([0.35, 0.85, 0.4])


def corners(cf, size):
    p = np.array(cf[:3])
    r = np.array(cf[3:]).reshape(3, 3)
    h = np.array(size) / 2
    return np.array([p + r @ (h * np.array([x, y, z])) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])


def view(eye, look, fov, roll, w, h):
    eye, look = np.array(eye, float), np.array(look, float)
    f = look - eye
    f /= np.linalg.norm(f)
    up = np.array([0, 1, 0]) if abs(f[1]) < 0.999 else np.array([0, 0, -1])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    a = math.radians(roll)
    r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
    k = h / 2 / math.tan(math.radians(fov) / 2)

    def project(p):
        d = np.asarray(p, float) - eye
        z = d @ f
        return w / 2 + (d @ r) / max(z, 0.05) * k, h / 2 - (d @ u) / max(z, 0.05) * k, z

    return project


def box(center, size):
    return corners([*center, 1, 0, 0, 0, 1, 0, 0, 0, 1], size)


def frame(data, mode, w, h):
    drawn = data.get("drawn") and mode == "cam"  # рисованный удар: чёрный фон, фигуры — чёрные со светлым контуром
    img = Image.new("RGB", (w, h), (0, 0, 0) if drawn else (150, 160, 200))
    draw = ImageDraw.Draw(img)
    root = data["root"]
    if mode == "side":
        eye, look, fov, roll = [70, 9, root[2] * 0.5 + 0], [0, 9, root[2] * 0.5], 38, 0
        eye = [root[0] + 62, 9, root[2] + 6]
        look = [root[0], 9, root[2] + 6]
    elif mode == "top":
        eye, look, fov, roll = [0, 90, -18.01], [0, 0, -18], 40, 0
    else:
        eye, look, fov, roll = data["eye"], data["look"], data["fov"], data["roll"]
    p = view(eye, look, fov, roll, w, h)

    def line(a, b, color, width=1):
        a, b = np.array(a, float), np.array(b, float)
        last = None
        for i in range(25):
            x, y, z = p(a + (b - a) * i / 24)
            if z > 0.3 and last:
                draw.line([last, (x, y)], fill=color, width=width)
            last = (x, y) if z > 0.3 else None

    def strip(b):
        """Лента Beam лицом к камере: четырёхугольник на экране."""
        a, z = p(b["a"]), p(b["b"])
        if a[2] < 0.3 or z[2] < 0.3:
            return
        d = np.array([z[0] - a[0], z[1] - a[1]])
        n = np.array([-d[1], d[0]]) / max(1e-6, np.linalg.norm(d))
        scale = h / 2 / math.tan(math.radians(fov) / 2)
        r0, r1 = (b["w"][i] / 2 * scale / q[2] for i, q in enumerate((a, z)))
        pts = [(a[0] + n[0] * r0, a[1] + n[1] * r0), (z[0] + n[0] * r1, z[1] + n[1] * r1)]
        pts += [(z[0] - n[0] * r1, z[1] - n[1] * r1), (a[0] - n[0] * r0, a[1] - n[1] * r0)]
        draw.polygon(pts, fill="#" + b["color"])

    if mode == "cam":
        for b in reversed(data.get("beams") or []):
            strip(b)
    for i in range(-4, 5) if not drawn else ():
        line([i * 8, 0, 24], [i * 8, 0, -96], (120, 128, 160))
    for j in range(-3, 13) if not drawn else ():
        line([-40, 0, -j * 8], [40, 0, -j * 8], (120, 128, 160))
    for x in (-24.5, 24.5) if not drawn else ():
        line([x, 0, 24], [x, 0, -96], (40, 140, 60), 2)
    items = []
    for part in data["parts"]:
        items.append((corners(part["cf"], part["size"]), part["color"]))
    k = data.get("k", 1)
    for at, size, color in (
        ([0, 2.0, 0], [1.6, 4.0, 1.0], "3060C0"),
        ([0, 4.7, 0], [1.2, 1.2, 1.2], "F0C040"),
        ([0, 4.5, -2.4], [2.6, 2.6, 2.6], "40C0FF"),
    ):
        items.append((box([v * k for v in at], [v * k for v in size]), color))
    polys = []
    for pts, color in items:
        base = np.array([int(color[i : i + 2], 16) for i in (0, 2, 4)])
        mid = pts.mean(axis=0)
        for face in FACES:
            q = pts[list(face)]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            if np.linalg.norm(n) == 0:
                continue
            n = n / np.linalg.norm(n)
            if n @ (q.mean(axis=0) - mid) < 0:
                n = -n
            if n @ (np.array(eye) - q.mean(axis=0)) <= 0:
                continue
            s = [p(c) for c in q]
            if min(c[2] for c in s) < 0.3:
                continue
            shade = 0.55 + 0.45 * max(0, n @ LIGHT)
            polys.append((-(sum(c[2] for c in s) / 4), [(c[0], c[1]) for c in s], tuple(int(v) for v in base * shade)))
    for _, pts, color in sorted(polys, key=lambda x: x[0]):
        draw.polygon(pts, fill=(0, 0, 0) if drawn else color, outline=(220, 232, 255) if drawn else (20, 20, 30))
    font = ImageFont.truetype("arial.ttf", max(12, h // 14))
    draw.text((5, 3), f"{data['t']:.2f}", fill=(255, 255, 255), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
    return img


def main():
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    mode = sys.argv[3] if len(sys.argv) > 3 else "cam"
    cols = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    w = int(sys.argv[5]) if len(sys.argv) > 5 else 480
    h = w * 9 // 16
    rows = (len(data) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h))
    for i, d in enumerate(data):
        sheet.paste(frame(d, mode, w, h), (i % cols * w, i // cols * h))
    sheet.save(sys.argv[2], quality=88)


if __name__ == "__main__":
    main()
