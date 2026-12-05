-- Каньон зоны 10 «Подземка II» по видео владельца (D84 п.9, C16 «болото», k = 1.51): тема { Theme } для World/CanyonThemes.
-- Числа — snatch-it-review/work/levels_video/zone10/SPEC.md («Перенос в код»), цвета — цели кадра (начало калибровки).
-- Свои растения (Shell, RoundTree, MossCube) — Theme.plantModels, детали — World/Models/CanyonPlants.Kit.
-- Зависит от: World/Models/CanyonPlants (только Kit), World/ModelBuilder. CanyonThemes не подключает (круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local CanyonPlants = require(ServerScriptService.Server.World.Models.CanyonPlants)

local Kit = CanyonPlants.Kit
local B, hex, box = Kit.B, Kit.hex, Kit.box

type Bricks = { any }

-- Раковина-шляпка на земле: белая кайма-плита и три фиолетовых яруса (книзу шире), на боках яруса — белые квадраты.
-- Плоский купол 8.8 × 4.1 (SPEC §4); начало — центр основания, +X — к стене.
local function shell(_r: any, p: any, _ctx: any): Bricks
	local W, H = p.width, p.height
	local purple, white = hex(p.colors.purple), hex(p.colors.white)
	local rimH = H * 0.16
	local out: Bricks = { box(-W / 2, W / 2, 0, rimH, -W / 2, W / 2, white, { name = "ShellRim" }) }
	local widths = { 0.9, 0.7, 0.42 } -- доли W ярусов (ширина ярусов меньше каймы — кайма выступает)
	local y = rimH
	local tierH = (H - rimH) / 3
	for i, f in widths do
		local w = W * f
		table.insert(out, box(-w / 2, w / 2, y, y + tierH, -w / 2, w / 2, purple, { name = "ShellTier" }))
		-- белые квадраты на боках яруса (выступ 0.15 над гранью, D36), по одному на ±Z, у яруса 1 и 3
		if i ~= 2 then
			for _, s in { -1, 1 } do
				local zc = s * w / 2
				table.insert(
					out,
					box(
						-w * 0.18,
						w * 0.18,
						y + tierH * 0.25,
						y + tierH * 0.75,
						zc,
						zc + s * 0.15,
						white,
						{ name = "ShellSquare" }
					)
				)
			end
		end
		y += tierH
	end
	return out
end

-- Камень-кубик с мхом: серо-зелёный блок и тёмная шапка мха чуть шире сверху.
local function mossCube(_r: any, p: any, _ctx: any): Bricks
	local W, H = p.width, p.height
	local capH = 0.7
	return {
		box(-W / 2, W / 2, 0, H - capH, -W / 2, W / 2, hex(p.colors.rock), { name = "Rock" }),
		box(
			-W / 2 - 0.15,
			W / 2 + 0.15,
			H - capH,
			H,
			-W / 2 - 0.15,
			W / 2 + 0.15,
			hex(p.colors.moss),
			{ name = "Moss" }
		),
	}
end

-- Круглое дерево: ствол и крона-купол с плоским низом (шар-ядро и четыре клуба по низу), D84 — круглые отдельные кроны.
-- p.height — всего, p.crown = { ширина, высота }, p.trunk — ширина ствола, p.bare — видимая часть ствола до кроны.
local function roundTree(_r: any, p: any, _ctx: any): Bricks
	local cw, ch = p.crown[1], p.crown[2]
	local crown, shade = hex(p.colors.crown), hex(p.colors.shade)
	local bare = p.bare
	local out: Bricks = {
		box(-p.trunk / 2, p.trunk / 2, 0, bare + 1, -p.trunk / 2, p.trunk / 2, hex(p.colors.trunk), { name = "Trunk" }),
		B(Vector3.new(ch, ch, ch), Vector3.new(0, bare + ch / 2, 0), crown, { shape = "Ball", name = "Crown" }),
	}
	-- клубы по низу — крона шире ядра (cw), донья на одном уровне (плоский низ)
	local d = ch * 0.68
	local off = (cw - d) / 2
	for _, o in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
		table.insert(
			out,
			B(
				Vector3.new(d, d, d),
				Vector3.new(o[1] * off * 0.93, bare + d / 2 + 0.2, o[2] * off * 0.93),
				shade,
				{ shape = "Ball", name = "CrownLump" }
			)
		)
	end
	return out
end

local Theme = {
	zone = 10,
	name = "Подземка II",
	video = "C16",
	k = 1.51,
	seed = 1010,
	cell = 18.1, -- столбцы 12.9 | 18.1 | 18.1 | 18.1 | 12.9; ряды от входа 18.1, 18.1, 11.8
	floor = { "2C8A27", "237524" }, -- 2026-12-05: ×1.45 под свет (в кадре было −20…−40); -- середина кадра (Z 51–87 н); шашка слабая — разница по G 6–15, не усиливать
	free = 29,
	tiers = {
		{ face = 40, top = 40.8, layer = 4.2, detail = true, drips = "moss" }, -- стенка 1 (0 → 36.5 кладка + плита 4.2)
		{ face = 55.8, top = 75.5, layer = 4.2, detail = true, drips = "moss" }, -- отступ 15.8 (видео 10.5 ± 2.5)
		{ face = 71.7, top = 107.8, layer = 4.2, drips = "moss" }, -- отступ и высота «как у 2» (допущение)
	},
	wall = {
		bond = "rows",
		tones = { "00110D", "000501" },
		shares = { 0.5, 0.5 },
		row = 1.51,
		len = { { 1.51, 4.5 } },
		quant = 1.51,
		depth = 0.75,
		plain = "000B07",
	},
	holes = {
		size = { 1.5, 1.5 },
		wRange = { 1.1, 2.1 },
		hRange = { 0.8, 2.1 },
		per100 = { 0.42, 0.70 }, -- в 3–5 раз реже зон 1 и 4
		color = "000403",
	},
	patches = { w = { 2.3, 7.5 }, h = { 1.5, 4.5 }, per100 = 0.6, tiers = { 1, 2 }, color = "062D10" },
	-- вертикальные бруски мха на грани у подножия, 2 на сторону зоны (SPEC «Перенос в код»; стебли или мох — вопрос §8)
	bars = { w = 1.5, h = { 3.8, 4.5 }, base = { 0.6, 4.5 }, perSide = 2, color = "032605", lit = "173A1A" },
	layer = {
		color = "062D10",
		lit = "134523",
		drips = {
			moss = {
				len = { 0.75, 2.7, 5.6 },
				width = { 1.4, 2.9, 10.6 },
				gap = { 0.8, 1.7, 2.9 },
				quant = 1.51,
				cover = 0.74,
				steps = 0.4,
			},
		},
	},
	grass = nil,
	plants = {
		-- у подножия: слева куст-купол каждые 20–29 н, справа раковина
		{
			model = "RoundBush",
			at = "foot",
			x = 35,
			z = { 10, 34 },
			side = "left",
			p = { height = 7.0, width = 11, colors = { leaf = "001400" } },
		},
		{
			model = "Shell",
			at = "foot",
			x = 33.4,
			z = { 22 },
			side = "right",
			p = { width = 8.8, height = 4.1, colors = { purple = "2D1F71", white = "454C63" } },
		},
		{
			model = "MossCube",
			at = "foot",
			x = 32.9,
			z = { 28 },
			side = "left",
			p = { width = 2.9, height = 2.4, colors = { rock = "1B402C", moss = "092D17" } },
		},
		{
			model = "FlowerCubes",
			at = "foot",
			x = 37,
			z = { 15, 41 },
			side = "both",
			p = { height = 1.8, width = 4, colors = { flower = "F0E8F0", stem = "09401F" } },
		},
		-- на уступах: дерево на плите A слева (на правой в кадре дерева нет), круглые кроны верхних уступов
		{
			model = "RoundTree",
			at = 1,
			x = 43.6,
			z = { 30 },
			side = "left",
			p = {
				crown = { 16, 13.1 },
				trunk = 3.8,
				bare = 6.2,
				colors = { crown = "08302D", shade = "002213", trunk = "08362B" },
			},
		},
		{
			model = "RoundTree",
			at = 2,
			x = 63,
			z = { 14 },
			zRight = { 36 },
			side = "both",
			p = {
				crown = { 12, 10 },
				trunk = 2.4,
				bare = 3,
				colors = { crown = "08302D", shade = "002213", trunk = "08362B" },
			},
		},
		{
			model = "RoundTree",
			at = 3,
			x = 80,
			z = { 30 },
			zRight = { 8 },
			side = "both",
			p = {
				crown = { 16, 13 },
				trunk = 3,
				bare = 3,
				colors = { crown = "08302D", shade = "002213", trunk = "08362B" },
			},
		},
	},
	plantModels = { Shell = shell, MossCube = mossCube, RoundTree = roundTree },
	tail = {
		crowns = { "08302D", "002213", "0A3826" },
		size = { 10, 16 },
		inset = { 3, 5 },
		at = { 2, 3 },
		haze = "2B6B60",
		-- купол-холм конца трассы (SPEC §5.1): 12° шириной, верх 15.9° над горизонтом у камеры zLong (27.7, глаз 16) —
		-- на 694 + r от неё: r = sin 6° · (694 + r) ≈ 81, центр 16 + 775 · tg 9.9° ≈ 151
		dome = { d = 162, y = 151, color = "277269" },
	},
	camera = {
		x = 0,
		y = 16.0,
		yaw = 0,
		pitch = 0.4,
		fov = 65,
		z = 22 - 42.3, -- раковина на 42.3 н впереди
		zLong = 48 + 22 - 42.3,
		note = "f0520: на оси, h 10.6 в, горизонт y 291.5, FOV 65.2",
	},
}

return {
	Theme = Theme,
}
