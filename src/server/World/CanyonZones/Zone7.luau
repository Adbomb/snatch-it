-- Каньон зоны 7 «Барахолка III» по видео владельца C02 «грибной луг» (D84 п.9): тема { Theme } для World/CanyonThemes
-- (Part-версия; числа — snatch-it-review/work/levels_video/zone7/SPEC.md, «Перенос в код», k = 80 / 56 = 1.43).
-- Свои растения зоны — Theme.plantModels: Sunflower (подсолнух), RoundTree (круглое дерево из шаров), TallFlower
-- (цветок на стебле), Tuft (кочка травы у подножия). Остальные — зон 1–4 (FlowerBush, GiantMushroom) из CanyonPlants.
-- Зависит от World/Models/CanyonPlants (Kit). CanyonThemes не подключает (круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local CanyonPlants = require(ServerScriptService.Server.World.Models.CanyonPlants)

local Kit = CanyonPlants.Kit
local B, hex, pick, box = Kit.B, Kit.hex, Kit.pick, Kit.box

local BLOCK = 1.43 -- блок видео в наших единицах (k)

-- Подсолнух: квадратная рамка-голова (4 бруска + тёмная середина), стебель 1.43 с двумя-тремя листьями-брусками.
-- Голова смотрит к трассе (−X), стебель — за ней; середина утоплена спереди и выступает сзади (граней не совпадает).
local function sunflower(r: any, p: any, _ctx: any): { any }
	local H = pick(r, p.height)
	local S, mid = p.head, p.center
	local c = p.colors
	local ring = (S - mid) / 2
	local yb, yt = H - S, H -- низ и верх головы
	local head, core, stem = hex(c.head), hex(c.core), hex(c.stem)
	local out = {
		box(-BLOCK / 2, BLOCK / 2, 0, yb, -BLOCK / 2, BLOCK / 2, stem, { name = "Stem", collide = false }),
		box(-0.7, 0.7, yt - ring, yt, -S / 2, S / 2, head, { name = "Head", collide = false }),
		box(-0.7, 0.7, yb, yb + ring, -S / 2, S / 2, head, { name = "Head", collide = false }),
		box(-0.7, 0.7, yb + ring, yt - ring, -S / 2, -S / 2 + ring, head, { name = "Head", collide = false }),
		box(-0.7, 0.7, yb + ring, yt - ring, S / 2 - ring, S / 2, head, { name = "Head", collide = false }),
		box(-0.5, 0.9, yb + ring, yt - ring, -mid / 2, mid / 2, core, { name = "Core", collide = false }),
	}
	-- листья-бруски на стебле: 2–3, по сторонам по очереди
	local leaves = r.int(2, 3)
	for k = 1, leaves do
		local side = if k % 2 == 1 then 1 else -1
		local y = yb * (0.2 + 0.22 * (k - 1))
		local z0 = side * BLOCK / 2
		local z1 = side * (BLOCK / 2 + BLOCK * 1.6)
		table.insert(out, box(-0.45, 0.45, y, y + BLOCK * 0.5, z0, z1, stem, { name = "Leaf", collide = false }))
	end
	return out
end

-- Круглое дерево: крона — шар в центре и два шара по бокам вдоль стены (ширина 14.4, высота 10.3), сверху светлый
-- шар; ствол 2.9. Шары не лежат на одной оси: середина выступает к трассе (объёмный ком, как кроны зоны 3).
local function roundTree(r: any, p: any, ctx: any): { any }
	local c = p.colors
	local W, H = pick(r, p.width), pick(r, p.height)
	local trunk = p.trunk
	local bottom = p.top - H -- низ кроны: верх дерева минус высота кроны
	local inner = p.inner - ctx.x -- кроны не выходят к оси дальше inner
	local crown, lit = hex(c.crown), hex(c.lit)
	local out = {
		box(-trunk / 2, trunk / 2, 0, bottom + H * 0.3, -trunk / 2, trunk / 2, hex(c.trunk), { name = "Trunk" }),
	}
	local function ball(z: number, fy: number, d: number, color: any, back: number)
		table.insert(
			out,
			B(Vector3.new(d, d, d), Vector3.new(inner + d / 2 + back * d, bottom + H * fy, z), color, {
				shape = "Ball",
				name = "Crown",
			})
		)
	end
	local side = (W - H * 0.8) / 2
	ball(0, 0.5, H, crown, 0)
	ball(-side, 0.42, H * 0.8, crown, 0.12)
	ball(side, 0.42, H * 0.8, crown, 0.12)
	ball(r.range(-1, 1), 0.78, H * 0.55, lit, 0.1)
	return out
end

-- Цветок на высоком стебле: тонкий стебель с листом-бруском, плоская квадратная головка со светлой серединой.
local function tallFlower(r: any, p: any, _ctx: any): { any }
	local H = pick(r, p.height)
	local variant = p.heads[r.int(1, #p.heads)]
	local hd = pick(r, p.head)
	local stem = hex(p.stem)
	local stemTop = H - hd
	local dx = r.range(0.1, 0.4) -- соседние головки не лежат в одной плоскости (D36)
	local out = {
		box(-0.2, 0.2, 0, stemTop + 0.2, -0.2, 0.2, stem, { name = "Stem", collide = false }),
		box(dx - 0.25, dx + 0.25, stemTop, H, -hd / 2, hd / 2, hex(variant[1]), { name = "Head", collide = false }),
		box(dx - 0.45, dx + 0.45, stemTop + hd * 0.3, stemTop + hd * 0.7, -hd * 0.2, hd * 0.2, hex(variant[2]), {
			name = "Center",
			collide = false,
		}),
		box(-0.15, 0.15, H * 0.25, H * 0.25 + 0.4, 0.2, 0.2 + hd * 0.9, stem, { name = "Leaf", collide = false }),
	}
	return out
end

-- Кочка травы у подножия стены: низкий тёмно-зелёный брусок (в видео сплошной полосы травы нет).
local function tuft(r: any, p: any, _ctx: any): { any }
	local w, h = pick(r, p.width), pick(r, p.height)
	return { box(-w / 2, w / 2, 0, h, -w / 2, w / 2, hex(p.color), { name = "Tuft", collide = false }) }
end

local SUNFLOWER = {
	height = { 11, 17.6 },
	head = 6.7,
	center = 3,
	colors = { head = "D1940E", core = "400606", stem = "136E0C" },
}
local TREE = {
	width = { 14.4, 14.4 },
	height = { 10.3, 10.3 },
	top = 21.6,
	trunk = 2.9,
	inner = 30.5, -- крона не ближе к оси (свободная полоса ±30)
	colors = { crown = "25A200", lit = "4AB504", trunk = "561109" },
}
local FLOWER_HEADS = {
	{ "C1A7AD", "AD8120" }, -- белая с жёлтой серединой
	{ "1A64AC", "AD8120" }, -- синяя
	{ "5E1BA1", "AD8120" }, -- фиолетовая
}

return {
	Theme = {
		zone = 7,
		name = "Flea Market III",
		video = "C02",
		k = 80 / 56,
		seed = 707,
		cell = 17.1,
		-- D87 п.5 (дизайнер, Studio p0149): пол светлее и сочнее (было 77B034 / 55A31B — в кадре −27 R)
		floor = { "94C840", "6ABC22" },
		free = 30,
		tiers = {
			{ face = 40, top = 40, layer = 3.3, detail = true, drips = "edge" },
			-- кладка полосами без дыр и накладок (lite): с дырами зона выходила 1406 деталей при бюджете 1300
			{ face = 61.4, top = 80, layer = 3.3, detail = true, lite = true, drips = "edge" },
			{ face = 82.9, top = 120, layer = 3.3, drips = "edge" },
		},
		wall = {
			bond = "bands",
			-- тона пластов по индексам: 1 380C05, 2 290703, 3 431106, 4 360C04, 5 431205, 6 521706
			tones = { "380C05", "290703", "431106", "360C04", "431205", "521706" },
			bands = {
				{ 0, 4.3, 1 }, -- допущение: повтор верхнего
				{ 4.3, 8.6, 2 }, -- допущение
				{ 8.6, 12.9, 3 },
				{ 12.9, 17.2, 4 },
				{ 17.2, 21.5, 2 },
				{ 21.5, 25.7, 5 },
				{ 25.7, 30, 6 },
				{ 30, 36.7, 1 },
			},
			depth = 0.7,
			plain = "3B0E04",
			-- границы пластов волнистые, ±0.7 (SPEC); длина ступени волны — 2–4 блока 1.43 (в SPEC не замерена, допущение)
			wave = { amp = 0.7, len = { 2.9, 5.7 } },
		},
		holes = {
			size = { 0.7, 1.1 },
			wRange = { 0.6, 1.3 },
			hRange = { 0.6, 1.6 },
			per100 = { 4.5, 5.0 },
			color = "200100",
		},
		patches = { w = { 0.7, 3.6 }, h = { 0.4, 2.6 }, per100 = 1.25, color = "268A12" },
		layer = {
			color = "18760A",
			lit = "248D15",
			drips = {
				edge = {
					len = { 1.8, 2.9, 3.65 },
					width = { 0.4, 1.9, 5.9 },
					gap = { 0.2, 1.7, 6.1 },
					quant = 0.71, -- не замерен, как у зоны 1
					cover = 0.57,
				},
			},
		},
		plants = {
			{
				model = "Sunflower",
				at = "foot",
				x = { 37, 38.6 },
				z = { 8, 30 },
				zRight = { 6, 32 }, -- справа сдвиг: между подсолнухами — круглое дерево 14.4 + головы
				side = "both",
				p = SUNFLOWER,
			},
			{
				model = "RoundTree",
				at = "foot",
				x = 37,
				z = { 19.5 },
				side = "both",
				p = TREE,
			},
			{
				model = "TallFlower",
				at = "foot",
				x = { 37.5, 39 },
				-- 8–10 на сторону: одиночные через 3–8.6 и группа из 4 на 7 н
				z = { 2.5, 13.5, 26, 34.5, 39, 41.4, 43.7, 46 },
				zRight = { 1.5, 12.5, 24.5, 36.5, 40, 42.4, 44.7, 47 },
				side = "both",
				p = { height = { 3.4, 7.4 }, head = { 1.0, 3.1 }, heads = FLOWER_HEADS, stem = "136E0C" },
			},
			{
				model = "Tuft",
				at = "foot",
				x = 38.8,
				z = { 4.5, 10.5, 16, 22.5, 28.5, 34, 40.5 },
				zRight = { 4, 9.5, 15.5, 22, 27.5, 33, 38.5 },
				side = "both",
				p = { width = { 2.1, 2.1 }, height = { 2.7, 2.7 }, color = "075C00" },
			},
			{
				model = "GiantMushroom",
				at = "foot",
				x = 35.5,
				z = { 40 },
				side = "left", -- в видео шаг 63–115 н: один на зону
				p = {
					stemH = 8.4,
					stems = { 4.2, 4.2 },
					gap = 0.3,
					capLen = 17.7,
					-- дизайнер (лист 2026-12-05): шляпка не закрывает кадр и полёт Ловибума — край на 30 от оси (за свободной
					-- полосой free = 30), было 24.3; высота шляпки — в той же доле ширины (15 × 9.6 / 15.3)
					inner = 30,
					outer = 39.6,
					capH = 9.4,
					colors = { cap = "D70219", rim = "C1A7AD", stem = "A38388" },
				},
			},
			{
				model = "FlowerBush",
				at = 1,
				x = 46,
				z = { 12 },
				zRight = { 36 },
				side = "both",
				p = {
					sizes = { { 18.7, 6.7 } },
					block = BLOCK,
					colors = { leaf = "084600", flower = "C77796" },
				},
			},
			{
				model = "GiantMushroom",
				at = 3,
				x = 90,
				z = { 24 },
				side = "right",
				p = {
					stemH = 8.1,
					stems = { 4.2, 4.2 },
					gap = 0.3,
					capLen = 17.4,
					inner = 83.4,
					outer = 100.4,
					capH = 12.6,
					colors = { cap = "D70B27", rim = "AB8789", stem = "A38388" },
				},
			},
		},
		plantModels = {
			Sunflower = sunflower,
			RoundTree = roundTree,
			TallFlower = tallFlower,
			Tuft = tuft,
		},
		tail = {
			crowns = { "25A200", "2AA202" },
			size = { 10, 15 },
			inset = { 5, 10 },
			at = { 1, 3 },
			haze = "726591",
		},
		camera = {
			x = -23.3,
			y = 12.3,
			yaw = -44,
			pitch = 10.4,
			fov = 70,
			z = 26.6, -- вход + 46.6 − место дерева T2 (z 20)
			zLong = 26.6,
			note = "p0149: дерево T2 в 46.6 н впереди, подсолнух S2 — в 75 н",
		},
	},
}
