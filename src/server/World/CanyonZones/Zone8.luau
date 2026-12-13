-- Каньон зоны 8 «Барахолка IV — ночной рынок» по видео владельца C14 (D84 п.9): тема { Theme } для World/CanyonThemes.
-- Числа — snatch-it-review/work/levels_video/zone8/SPEC.md («Перенос в код»), k = 1.48; цвета — цели кадра f0487,
-- с них начинается калибровка в Studio. Свои растения зоны (кристаллы, плиты-камни) — Theme.plantModels: Part-силуэты
-- из ступенчатых брусков (острый верх — три уступа), без окон, надписей и людей.
-- Зависит от: World/Models/CanyonPlants (только Kit — общие детали; CanyonThemes не подключается, иначе круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local Kit = require(ServerScriptService.Server.World.Models.CanyonPlants).Kit

local hex = Kit.hex

-- Кристаллы — рельеф без шашки (дизайнер, лист 2026-12-05: «светлые лавандовые, без шашки»): квадраты 4 × 4, как у
-- пола каньонов (LegoSquaresCanyon); у LegoSquares на крупной светлой грани видна тёмно-светлая шашка.
local CRYSTAL_VARIANT = "LegoSquaresCanyon"

local function box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, c: Color3, extra: any?)
	if extra and extra.name == "Crystal" then
		extra.variant = CRYSTAL_VARIANT
	end
	return Kit.box(x0, x1, y0, y1, z0, z1, c, extra)
end

type Bricks = { any }

local DEPTH = 0.7 -- толщина кристалла вдоль X в долях ширины (вдоль z)
local TIPS = { { 0.78, 0 }, { 0.92, 0.18 }, { 1, 0.36 } } -- уступы острого верха: { верхняя граница в долях высоты, сужение с каждой стороны в долях ширины }

-- Призма с острым ступенчатым верхом: (центр x, z), ширина w вдоль z, высота h, цвет, цвет верхнего уступа (иначе тот же).
local function prism(x: number, z: number, w: number, h: number, color: Color3, tip: Color3?, name: string?): Bricks
	local out: Bricks = {}
	local y0 = 0
	for i, t in TIPS do
		local ww, dd = w * (1 - 2 * t[2]), w * DEPTH * (1 - 2 * t[2])
		local c = if i == #TIPS and tip then tip else color
		table.insert(
			out,
			box(x - dd / 2, x + dd / 2, y0, h * t[1], z - ww / 2, z + ww / 2, c, { name = name or "Crystal" })
		)
		y0 = h * t[1]
	end
	return out
end

local function append(out: Bricks, list: Bricks)
	for _, b in list do
		table.insert(out, b)
	end
end

local Models = {}

-- Друза: 2–3 призмы разной высоты вплотную по z (p.prisms), белые или бело-розовые.
function Models.CrystalCluster(_r: any, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local n = p.prisms or 3
	local fr = { 1, 0.7, 0.55 }
	local out: Bricks = {}
	local w = W / n
	for i = 1, n do
		local c = if p.colors.alt and i == 2 then hex(p.colors.alt) else hex(p.colors.body)
		append(out, prism(0, -W / 2 + w * (i - 0.5), w * 0.92, H * fr[i], c))
	end
	return out
end

-- Кристалл-куб: тёмный куб с белой «шапкой»; p.group — группа белых кубов разной высоты.
function Models.CubeCrystal(_r: any, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local out: Bricks = {}
	if p.group then
		local fr = { 1, 0.62, 0.78 }
		local w = W / #fr
		for i, f in fr do
			local s = w * 0.9
			table.insert(
				out,
				box(
					-s * 0.45,
					s * 0.45,
					0,
					H * f,
					-W / 2 + w * (i - 0.5) - s / 2,
					-W / 2 + w * (i - 0.5) + s / 2,
					hex(p.colors.body),
					{ name = "Crystal" }
				)
			)
		end
		return out
	end
	local cap = H * 0.18
	table.insert(out, box(-W * 0.45, W * 0.45, 0, H - cap, -W / 2, W / 2, hex(p.colors.body), { name = "Crystal" }))
	table.insert(
		out,
		box(-W * 0.38, W * 0.38, H - cap, H, -W * 0.42, W * 0.42, hex(p.colors.cap), { name = "Crystal" })
	)
	return out
end

-- Высокий светлый столб-кристалл (без окон): тело и суженный верх.
function Models.CrystalPillar(_r: any, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local c = hex(p.colors.body)
	return {
		box(-p.depth / 2, p.depth / 2, 0, H * 0.92, -W / 2, W / 2, c, { name = "Crystal" }),
		box(-p.depth * 0.38, p.depth * 0.38, H * 0.92, H, -W * 0.4, W * 0.4, c, { name = "Crystal" }),
	}
end

-- Розовый ступенчатый кристалл: три яруса кубов, каждый уже и сдвинут по z.
function Models.StepCrystal(_r: any, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local c = hex(p.colors.body)
	local out: Bricks = {}
	local fr, shift = { 1, 0.68, 0.38 }, { 0, 0.12, 0.2 }
	local h = H / #fr
	for k, f in fr do
		local w = W * f
		local zc = W * shift[k]
		table.insert(out, box(-w * 0.38, w * 0.38, (k - 1) * h, k * h, zc - w / 2, zc + w / 2, c, { name = "Crystal" }))
	end
	return out
end

-- Стопка плоских плит-камней ступенями: нижняя широкая, выше уже; светлый верхний край.
function Models.SlabRock(_r: any, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local n = p.plates or 3
	local out: Bricks = {}
	local t = H / n
	for k = 1, n do
		local w = W * (1 - 0.22 * (k - 1))
		local c = if k == n then hex(p.colors.edge) else hex(p.colors.rock)
		table.insert(
			out,
			box(
				-w * 0.375,
				w * 0.375,
				(k - 1) * t,
				k * t,
				-w / 2 + 0.2 * (k - 1),
				w / 2 + 0.2 * (k - 1),
				c,
				{ name = "Rock" }
			)
		)
	end
	return out
end

-- Одиночная высокая призма; p.colors.top — тёмный верх.
function Models.TallPrism(_r: any, p: any, _ctx: any): Bricks
	local tip = if p.colors.top then hex(p.colors.top) else nil
	return prism(0, 0, p.width, p.height, hex(p.colors.body), tip)
end

-- Кристалл со стержнем: призма и тонкий стержень на вершине (O8).
function Models.CrystalRod(_r: any, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local body = H * 0.72
	local out = prism(0, 0, W, body, hex(p.colors.body))
	local rod = W * 0.14
	table.insert(out, box(-rod, rod, body, H, -rod, rod, hex(p.colors.rod), { name = "Crystal" }))
	return out
end

local function plant(model: string, at: any, x: number, z: number, side: string, p: any)
	return { model = model, at = at, x = x, z = { z }, side = side, p = p }
end

local WHITE = "D8D0F0"
local DRUSE = "8C7FCD"
-- D87 п.5 (дизайнер): кристаллы-столбы светло-лавандовые (было 754CF9 — в кадре 2E278E против 7451FA)
local CRYSTAL = "C0B0FF"

local Theme = {
	zone = 8,
	name = "Flea Market IV",
	video = "C14",
	k = 1.48,
	seed = 808,
	cell = 17.8,
	-- D87 п.5 (Studio, f0487): пол темнее и лиловее — было 5634D9 / 472AD7, в кадре 5C3AFF против 4A2CD0
	floor = { "452AA8", "3922A4" },
	free = 26,
	tiers = {
		{ face = 40, top = 40.4, layer = 2.7, detail = true, drips = "frost" },
		{ face = 56.3, top = 75.5, layer = 2.7, detail = true, drips = "frost" }, -- отступ 16.3 — допущение (§1.1)
		{ face = 72.6, top = 108.8, layer = 2.7, drips = "frost" },
	},
	wall = {
		bond = "full",
		tones = { "000041", "000054", "00006C" },
		row = 4.4,
		cycle = { "00004D", "000056", "000056", "00004E", "00005A", "00006A", "000055" },
		bottom = "00004D",
		depth = 0.9,
		plain = "000054",
	},
	holes = {
		size = { 1.0, 1.2 },
		wRange = { 0.74, 1.33 },
		hRange = { 0.9, 2.1 },
		per100 = { 1.8, 2.1 },
		color = "000030",
	},
	patches = { w = { 2.2, 3.8 }, h = { 1.0, 2.5 }, per100 = 0.65, color = "2618CD" },
	layer = {
		color = "201496",
		lit = "5C41E3",
		drips = {
			frost = {
				len = { 1.0, 3.4, 4.1 },
				width = { 2.1, 2.4, 6.4 },
				gap = { 1.3, 2.8, 8.4 },
				quant = 0.74,
				cover = 0.48,
				steps = 0.5,
			},
		},
	},
	grass = nil,
	plants = {
		-- у подножия левой стены (§4.1), окно видео A 14…46 в
		plant("CrystalCluster", "foot", 36.2, 7.1, "left", {
			height = 3.1,
			width = 8.4,
			prisms = 3,
			colors = { body = WHITE },
		}),
		plant("CubeCrystal", "foot", 37.8, 20.9, "left", {
			height = 5.5,
			width = 4.3,
			colors = { body = "6C10DA", cap = WHITE },
		}),
		plant(
			"CubeCrystal",
			"foot",
			37.5,
			27,
			"left",
			{ height = 6.1, width = 7.5, group = true, colors = { body = WHITE } }
		),
		-- столб P: x с 33 на 37 (глубина 5 — иначе вплотную к StepCrystal), z = 40 (сдвиг с 42 — ширина 14 в зону)
		plant(
			"CrystalPillar",
			"foot",
			37,
			40,
			"left",
			{ height = 40.4, width = 14.1, depth = 5, colors = { body = CRYSTAL } }
		),
		-- O7 «перед столбом»: ближе к оси, z 43.5 → 41.5 (ширина 13 не выходит из зоны)
		-- z 41.5 → 41, 44 → 43: ширина 13 и 9.2 заходила на линию границы зон
		plant("StepCrystal", "foot", 32, 41, "left", { height = 8.7, width = 13, colors = { body = "8A46F2" } }),
		-- у подножия правой стены (§4.2, «сдвиг» в зону)
		plant("TallPrism", "foot", 31, 30, "right", { height = 19.2, width = 7.8, colors = { body = CRYSTAL } }),
		plant("SlabRock", "foot", 33, 26, "right", {
			height = 2.8,
			width = 12,
			plates = 2,
			colors = { rock = "49408B", edge = DRUSE },
		}),
		plant("TallPrism", "foot", 35, 43, "right", { height = 9.3, width = 9.2, colors = { body = "8A46F2" } }),
		-- на уступе A (§4.3): z первой друзы 1 → 4.5 (ширина 8.3 не заходит в зону 7)
		plant("CrystalCluster", 1, 42, 4.5, "left", {
			height = 6.8,
			width = 8.3,
			prisms = 3,
			colors = { body = WHITE, alt = "8A46F2" },
		}),
		plant("CrystalCluster", 1, 42, 8.9 + 4.6, "left", {
			height = 9.5,
			width = 9.2,
			prisms = 3,
			colors = { body = DRUSE },
		}),
		plant("TallPrism", 1, 42, 13.3 + 9, "left", { height = 3.3, width = 2.8, colors = { body = DRUSE } }),
	},
	plantModels = Models,
	tail = {
		crowns = { "3870E0", "754CF9", "8A46F2" },
		size = { 13, 21 },
		inset = { 3, 6 },
		at = { 1, 2 },
		haze = "262DB4",
	},
	camera = {
		x = 26.9,
		y = 12.9,
		yaw = 41.6,
		pitch = 9.6,
		fov = 65,
		z = -20.7,
		zLong = 27.3,
		note = "f0487: 66.9 от левой стены, взгляд 41.6° к ней, вверх 9.6°",
	},
}

return {
	Theme = Theme,
}
