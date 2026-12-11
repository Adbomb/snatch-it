"""Золотая карта цвета Легендарного (D100, прототип для кадров размеров; владелец 2026-12-11).

Из карты цвета монстра делает золотую: яркость пикселя (со светотенью, швами и полосами из рецепта v4) ложится на
золотую лестницу «тёмная бронза → золото → светлое золото → блик». Золото нарисованное, без металла (рецепт v4).
Места свечения (маска *_emis.png) сохраняют свой цвет — кристаллы и огонь остаются цветными и светятся.

Запуск: python scripts/d100_gold_map.py <карта цвета.png> [маска свечения.png] <выход.png>
Зависит от Pillow и numpy.
"""

import sys

import numpy as np
from PIL import Image

# лестница золота: (яркость 0…1, цвет sRGB)
RAMP = [
	(0.00, (58, 34, 8)),
	(0.30, (138, 88, 18)),
	(0.55, (214, 156, 36)),
	(0.78, (250, 208, 88)),
	(1.00, (255, 246, 206)),
]


def gold(lum: np.ndarray) -> np.ndarray:
	xs = [p for p, _ in RAMP]
	out = np.zeros(lum.shape + (3,), np.float32)
	for c in range(3):
		out[..., c] = np.interp(lum, xs, [col[c] for _, col in RAMP])
	return out


def main() -> None:
	args = sys.argv[1:]
	if len(args) not in (2, 3):
		print(__doc__)
		sys.exit(1)
	src = Image.open(args[0]).convert("RGBA")
	rgb = np.asarray(src, np.float32)[..., :3] / 255.0
	alpha = np.asarray(src)[..., 3]
	lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
	# растянуть по своим перцентилям, чтобы тёмные и светлые монстры одинаково давали всю лестницу
	lo, hi = np.percentile(lum[alpha > 0], [2, 98])
	lum = np.clip((lum - lo) / max(1e-3, hi - lo), 0, 1) ** 0.9
	out = gold(lum)
	if len(args) == 3:
		emis = np.asarray(Image.open(args[1]).convert("L").resize(src.size), np.float32) / 255.0
		keep = np.clip((emis - 0.15) / 0.35, 0, 1)[..., None]
		out = out * (1 - keep) + rgb * 255.0 * keep
	img = Image.fromarray(np.dstack([np.clip(out, 0, 255).astype(np.uint8), alpha]), "RGBA")
	img.save(args[-1])
	print("GOLD_MAP", args[-1], img.size)


if __name__ == "__main__":
	main()
