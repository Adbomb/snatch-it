"""Трещины по скорлупе Ловибума — 3 стадии в ряд (cracks_3x1.png), набор «Поимка» (D75, владелец 2026-11-29).

Ломаные угловатые линии из одной точки удара у края ячейки, с ответвлениями; ядро толстое (3–4 × прежнего), вокруг —
мягкий ореол. Стадии из одной сетки — трещины растут: 1 — 2–3 трещины на ~50 % ячейки, 2 — больше и длиннее, 3 — сеть
на ~90 %. Белые (цвет — в игре). Только абстрактные линии.

Запуск: python scripts/capture_cracks.py assets/textures/vfx/capture
"""

import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

CELL = 512
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
IMPACT = (0.22 * CELL, 0.72 * CELL)  # точка удара у края


def crack(rng, start, angle, length, width, depth, born):
	"""Ломаная от start в направлении angle; ответвления — глубже на 1. Каждый отрезок помечен путём от удара."""
	segs = []
	x, y = start
	walked = 0.0
	a = angle
	turn = rng.choice((-1, 1))
	while walked < length:
		step = rng.uniform(30, 62)
		turn = -turn  # зигзаг: излом то в одну, то в другую сторону — угловато, как треснувшая скорлупа
		a += turn * rng.uniform(0.3, 0.75)
		nx, ny = x + math.cos(a) * step, y + math.sin(a) * step
		segs.append(((x, y), (nx, ny), width, born + walked))
		if depth < 1 and rng.random() < 0.3:
			side = rng.choice((-1, 1))
			segs += crack(rng, (nx, ny), a + side * rng.uniform(0.6, 1.1), length * rng.uniform(0.25, 0.45),
				width * 0.62, depth + 1, born + walked)
		x, y = nx, ny
		walked += step
	return segs


def network(seed=11):
	rng = random.Random(seed)
	mains = []
	# 8 главных трещин веером от точки удара внутрь ячейки (к правому верхнему краю)
	for i in range(8):
		ang = -1.35 + i * (1.25 / 7) + rng.uniform(-0.08, 0.08)
		mains.append(crack(rng, IMPACT, ang, rng.uniform(0.75, 1.0) * CELL * 0.95, 9.0, 0, 0.0))
	return mains


# стадия: сколько главных трещин видно и как далеко (путь от удара, доля ячейки)
STAGES = [(3, 0.42), (5, 0.66), (8, 1.2)]


def draw_stage(mains, count, reach):
	core = Image.new("L", (CELL, CELL), 0)
	halo = Image.new("L", (CELL, CELL), 0)
	dc, dh = ImageDraw.Draw(core), ImageDraw.Draw(halo)
	for segs in mains[:count]:
		for (a, b, w, born) in segs:
			if born <= reach * CELL:
				dh.line([a, b], fill=150, width=int(w * 3.2))
				dc.line([a, b], fill=255, width=max(2, int(w)))
				h = w / 2  # стыки без щелей (квадратом — угловато)
				dc.rectangle([b[0] - h, b[1] - h, b[0] + h, b[1] + h], fill=255)
	# точка удара — светлое пятно
	r = 14
	dc.ellipse([IMPACT[0] - r, IMPACT[1] - r, IMPACT[0] + r, IMPACT[1] + r], fill=255)
	halo = halo.filter(ImageFilter.GaussianBlur(9))
	# альфа = max(ядро, ореол × 0.7)
	px_c, px_h = core.load(), halo.load()
	out = Image.new("L", (CELL, CELL))
	po = out.load()
	c = CELL / 2
	for yy in range(CELL):
		for xx in range(CELL):
			# к краю круга (0.43 → 0.49 ячейки) гаснет: шар круглый, у края картинки обрезки нет
			d = math.hypot(xx + 0.5 - c, yy + 0.5 - c) / CELL
			edge = min(1.0, max(0.0, (0.49 - d) / 0.06))
			po[xx, yy] = int(max(px_c[xx, yy], px_h[xx, yy] * 0.7) * edge)
	rgba = Image.new("RGBA", (CELL, CELL), (255, 255, 255, 0))
	rgba.putalpha(out)
	return rgba


def main():
	mains = network()
	sheet = Image.new("RGBA", (CELL * 3, CELL), (255, 255, 255, 0))
	for i, (count, reach) in enumerate(STAGES):
		sheet.paste(draw_stage(mains, count, reach), (CELL * i, 0))
	os.makedirs(OUT, exist_ok=True)
	path = os.path.join(OUT, "cracks_3x1.png")
	sheet.save(path)
	print("ok", path, sheet.size)


if __name__ == "__main__":
	main()
