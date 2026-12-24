"""Доля выгоревшего белого в кадрах (свет музея, D117):
    python scripts/review/white_share.py <кадр…> [--without <кадр без монстра>] [--box x0,y0,x1,y1]
Белый — яркость (0.299 R + 0.587 G + 0.114 B) не меньше 245 из 255; рядом — доля по самому тёмному каналу.
--without — тот же кадр, но монстр спрятан, камера на месте: где кадры отличаются, там монстр, доля — только на нём.
Пределы (владелец 2026-12-24): графика 1 — 3 % кадра, графика 21 — 1 %, на монстре — 2 %."""

import sys

import numpy as np
from PIL import Image

LIMIT = 245
DIFFERENT = 12  # каналы отличаются сильнее — это монстр, а не шум


def load(path: str, box) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    return np.asarray(im.crop(box) if box else im).astype(np.float32)


def main(args: list[str]) -> None:
    without, box, files = None, None, []
    it = iter(args)
    for a in it:
        if a == "--without":
            without = next(it)
        elif a == "--box":
            box = tuple(int(v) for v in next(it).split(","))
        else:
            files.append(a)
    empty = load(without, box) if without else None
    for f in files:
        a = load(f, box)
        light = a @ np.array([0.299, 0.587, 0.114], np.float32)
        low = a.min(axis=2)
        note = ""
        if empty is not None:
            mask = np.abs(a - empty).max(axis=2) > DIFFERENT
            if not mask.any():
                print(f"{f}: кадры одинаковые, монстра не видно")
                continue
            note = f" (монстр — {mask.mean() * 100:.1f} % кадра)"
            light, low = light[mask], low[mask]
        white, clear = (light >= LIMIT).mean() * 100, (low >= LIMIT).mean() * 100
        print(f"{f}{note}: яркость {white:.2f} %, по тёмному каналу {clear:.2f} %")


if __name__ == "__main__":
    main(sys.argv[1:])
