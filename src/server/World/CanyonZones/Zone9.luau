-- Каньон зоны 9 «Подземка I» по видео владельца (D84 п.9): каньон C08 «осень» (snatch-it-review/work/levels_video/zone9/
-- SPEC.md, «Перенос в код», k = 1.43). Тема { Theme } для World/CanyonThemes — только данные плюс два строителя растений
-- (Theme.plantModels): BallStack — осеннее дерево из 1–3 шаров-крон и Pumpkin — тыква без лица. CloudTree и Mushroom —
-- из World/Models/CanyonPlants. Part-версия (шары — Ball, рёбра тыквы — шары); меши — позже (canyon_plants.py).
-- Зависит от: World/Models/CanyonPlants (Kit — общие детали). CanyonThemes не подключает (круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local Kit = require(ServerScriptService.Server.World.Models.CanyonPlants).Kit
local B, hex, pick, box = Kit.B, Kit.hex, Kit.pick, Kit.box

type Rng = { next: () -> number, range: (number, number) -> number, int: (number, number) -> number }
type Ctx = { x: number, side: number, wall: number, free: number, rows: number? }

local TRUNK = "590A01" -- стволы деревьев (SPEC §9.5)

-- Сдвиг кроны к стене (локально +X), чтобы её внутренний край не заходил в свободный пол (ctx.free).
local function toWall(ctx: Ctx, inner: number): number
	return math.max(0, ctx.free + 0.2 - (ctx.x - inner))
end

-- Осеннее дерево: стопка из 1–3 шаров-крон, книзу шире, тёмный ствол. p.widths — ширины шаров в долях нижнего
-- (нижний p.d), p.clear — низ кроны над основанием, p.height — высота дерева до верха кроны, p.colors — цвета шаров
-- снизу вверх, p.wide — только у одного шара: ширина вдоль стены (ряд шаров, приплюснутая крона), p.trunk — ствол.
local function ballStack(r: Rng, p: any, ctx: Ctx): { any }
	local D1 = pick(r, p.d)
	local widths: { number } = p.widths
	local n = #widths
	local clear = pick(r, p.clear)
	local top = clear + (pick(r, p.height) - clear)
	local t = p.trunk or 2.4
	local colors = {}
	for i, c in p.colors do
		colors[i] = hex(c)
	end
	local W = if p.wide then pick(r, p.wide) else D1
	local dx = toWall(ctx, D1 / 2)
	local out = {
		box(-t / 2, t / 2, 0, clear + D1 * 0.45, -t / 2, t / 2, hex(TRUNK), { name = "Trunk" }),
	}
	local function ball(d: number, y: number, z: number, color: Color3)
		table.insert(out, B(Vector3.new(d, d, d), Vector3.new(dx, y, z), color, { shape = "Ball", name = "Crown" }))
	end
	if n == 1 then
		-- приплюснутая крона: ряд шаров вдоль стены, середина чуть выше краёв
		local count = math.max(1, math.ceil((W - D1) / (D1 * 0.55)) + 1)
		for i = 1, count do
			local f = if count == 1 then 0 else (i - 1) / (count - 1) * 2 - 1
			ball(D1, clear + D1 / 2 - math.abs(f) * 0.06 * D1, f * (W - D1) / 2, colors[1])
		end
		return out
	end
	local c1 = clear + D1 * widths[1] / 2
	local cn = top - D1 * widths[n] / 2
	for i = 1, n do
		local d = D1 * widths[i]
		local y = c1 + (cn - c1) * (i - 1) / (n - 1)
		ball(d, y, 0, colors[i])
	end
	return out
end

-- Тыква: приплюснутый шар из центрального шара и кольца шаров-рёбер (6–8), зелёный хвостик и листик; без лица.
local function pumpkin(r: Rng, p: any, ctx: Ctx): { any }
	local H, W = pick(r, p.height), pick(r, p.width)
	local ribs = r.int(p.ribs[1], p.ribs[2])
	local body, green = hex(p.colors.body), hex(p.colors.stem)
	local dx = toWall(ctx, W / 2)
	local ring = (W - H) / 2
	local out = {
		B(
			Vector3.new(H * 0.92, H * 0.92, H * 0.92),
			Vector3.new(dx, H / 2, 0),
			body,
			{ shape = "Ball", name = "Body" }
		),
	}
	local a0 = r.range(0, 2 * math.pi)
	for i = 1, ribs do
		local a = a0 + 2 * math.pi * i / ribs
		table.insert(
			out,
			B(
				Vector3.new(H, H, H),
				Vector3.new(dx + math.cos(a) * ring, H / 2, math.sin(a) * ring),
				body,
				{ shape = "Ball", name = "Rib" }
			)
		)
	end
	table.insert(out, box(dx - 0.3, dx + 0.3, H - 0.3, H + 0.75, -0.3, 0.3, green, { name = "Stem", collide = false }))
	table.insert(out, box(dx + 0.3, dx + 1.3, H + 0.25, H + 0.5, -0.1, 0.65, green, { name = "Leaf", collide = false }))
	return out
end

-- Шары дерева: {нижний = 1, …} — ширины в долях нижнего (SPEC §9.5: верхний ≈ 0.63 нижнего)
local W2 = { 1, 0.63 }
local W3 = { 1, 0.8, 0.6 }

local Theme = {
	zone = 9,
	name = "Подземка I",
	video = "C08",
	k = 80 / 56,
	seed = 909,
	cell = 17.1,
	floor = { "D47100", "BA3E00" }, -- запасная пара для калибровки — D15D00 / 993D00
	free = 33.7, -- до ковра листьев
	tiers = {
		{ face = 40, top = 41.0, layer = 2.9, detail = true, drips = "edge", bumps = false },
		{ face = 60.0, top = 81.3, layer = 2.9, detail = true, drips = "edge" },
		{ face = 80.0, top = 121.9, layer = 2.9, drips = "edge" }, -- верх стены; над ним плато слоя с кронами
	},
	wall = {
		bond = "strata", -- пласты: шаг не выделяется в видео, как у зоны 3 (не замер)
		tones = { "4E0C06", "260100" }, -- светлый / тёмный; 2026-12-05: темнее (грань у камеры 240000, было +42 по R)
		shares = { 0.5, 0.5 },
		row = 4.3, -- 3 в
		len = { { 3, 6 } }, -- пласты 3–6 н
		quant = 0.1,
		depth = 0.8,
		plain = "420A06", -- середина грани 2 (темнее под свет Studio)
	},
	holes = {
		size = { 0.9, 1.3 },
		wRange = { 0.7, 1.3 },
		hRange = { 0.9, 1.6 },
		per100 = { 1.7, 2.0 }, -- больше не ставить (дизайнер: не больше, чем в видео)
		color = "370100",
	},
	patches = {
		w = { 2.0, 4.1 },
		h = { 2.0, 3.1 },
		per100 = 0.35,
		color = "A91907",
	},
	layer = {
		color = "9E1001",
		lit = "B61E05",
		drips = {
			edge = {
				len = { 1.43, 2.9, 7.1 },
				width = { 1.0, 2.4, 5.6 },
				gap = { 0.3, 1.4, 4.3 },
				quant = 1.43,
				cover = 0.52,
			},
		},
	},
	-- ковёр опавших листьев у подножия (полоса 6.3, край ступеньками — как трава зоны 1)
	-- ковёр листьев: передний край ступеньками по 1.43 (SPEC §9: «передний край неровный, ступеньками»)
	grass = { width = 6.3, height = 0.2, color = "790200", tuft = { 32, 34 }, tuftH = 0.3, jag = 1.43 },
	plants = {
		-- у подножия: шаг деревьев 15–18, между кронами 3–8; слева 2-3-2 шара, справа облако и два дерева
		{
			model = "BallStack",
			at = "foot",
			x = 38.5,
			z = { 5, 41 },
			zRight = { 43 },
			side = "both",
			p = {
				widths = W2,
				d = { 11, 12.5 },
				clear = { 7.7, 9 },
				height = { 21.5, 23 },
				colors = { "DC3507", "C86906" },
			},
		},
		{
			model = "BallStack",
			at = "foot",
			x = 38.5,
			z = { 23 },
			zRight = { 28 },
			side = "both",
			p = {
				widths = W3,
				d = { 11, 11 },
				clear = { 10, 10 },
				height = { 23, 23 },
				colors = { "C86906", "C86906", "BD6205" },
			},
		},
		{
			model = "CloudTree",
			at = "foot",
			x = 37,
			z = { 9 },
			side = "right",
			p = {
				inner = 33.9,
				trunk = 2.4,
				clear = 7,
				height = { 18, 18 },
				length = { 22, 22 },
				-- 8A0000 — цвет в тени кадра; материал ярче (калибровка)
				colors = { crown = "A60000", lit = "C01010", trunk = TRUNK },
			},
		},
		{
			model = "Pumpkin",
			at = "foot",
			x = 37,
			z = { 14 },
			zRight = { 19, 36 },
			side = "both",
			p = {
				height = { 3.3, 3.9 },
				width = { 5.6, 6.2 },
				ribs = { 6, 8 },
				colors = { body = "CE2B02", stem = "3C530A" },
			},
		},
		{
			model = "Mushroom",
			at = "foot",
			x = 38.5,
			z = { 32 },
			side = "left",
			p = {
				height = 4.9,
				width = 3.6,
				under = 2.6,
				stem = 1.0,
				colors = { cap = "913113", under = "D8C3A0", stem = "D8C3A0" },
			},
		},
		-- уступ 1: приплюснутая оранжевая крона (17 выс. × 24–32 шир., низ на 13 над уступом) и малое жёлтое дерево
		{
			model = "BallStack",
			at = 1,
			x = 47,
			z = { 20 },
			zRight = { 34 },
			side = "both",
			p = {
				widths = { 1 },
				d = { 17, 17 },
				wide = { 24, 32 },
				clear = { 13, 13 },
				height = { 30, 30 },
				colors = { "DC3507" },
			},
		},
		{
			model = "BallStack",
			at = 1,
			x = 47,
			z = { 38 },
			zRight = { 8 },
			side = "both",
			p = {
				widths = { 1, 0.63 },
				d = { 7, 7 },
				clear = { 5, 5 },
				height = { 16, 20 },
				colors = { "C86906", "C86906" },
			},
		},
		-- уступ 2: высокая жёлтая стопка из 3 шаров (36 выс. × 20–26 шир.), вразбежку с уступом 1
		{
			model = "BallStack",
			at = 2,
			x = 67,
			z = { 36 },
			zRight = { 12 },
			side = "both",
			p = {
				widths = W3,
				d = { 20, 26 },
				clear = { 3, 3 },
				height = { 36, 36 },
				colors = { "BD6205", "BD6205", "BD6205" },
			},
		},
		-- верх (ярус 3): ряд крон по краю — красные, жёлтые, оранжевые
		{
			model = "BallStack",
			at = 3,
			x = 86,
			z = { 10, 34 },
			zRight = { 22 },
			side = "both",
			p = {
				widths = W3,
				d = { 18, 22 },
				clear = { 3, 3 },
				height = { 33, 36 },
				colors = { "DC3507", "DC3507", "C42D11" },
			},
		},
		{
			model = "BallStack",
			at = 3,
			x = 86,
			z = { 24 },
			zRight = { 40 },
			side = "both",
			p = {
				widths = W3,
				d = { 18, 22 },
				clear = { 3, 3 },
				height = { 33, 36 },
				colors = { "C86906", "C86906", "BD6205" },
			},
		},
	},
	plantModels = {
		BallStack = ballStack,
		Pumpkin = pumpkin,
	},
	tail = {
		crowns = { "DC3507", "C86906", "8A0000" },
		size = { 20, 26 },
		inset = { 5, 8 },
		at = { 1, 2, 3 },
		haze = "8A5149", -- дымка конца каньона, кадр p0363
	},
	camera = {
		x = -26.3, -- 13.7 от левой стены
		y = 12.5,
		yaw = -45.7, -- вправо, к +X
		pitch = 10.6,
		fov = 70,
		z = 13.7, -- граница ряда клеток на 3.4 впереди камеры
		zLong = 13.7,
		note = "p0363: 13.7 от левой стены, взгляд 45.7° вправо, вверх 10.6°",
	},
}

return {
	Theme = Theme,
}
