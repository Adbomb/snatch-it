-- Каньон зоны 6 «Барахолка II» по видео владельца (D84 п.9): тема { Theme } для World/CanyonThemes. Видео C04 «пляж»,
-- k = 1.43; числа — из snatch-it-review/work/levels_video/zone6/SPEC.md («Перенос в код»), цвета — цели кадра r0205.
-- Свои растения зоны (пальма, пляжный зонт, мяч, полотенце, замок, игрушки) — Theme.plantModels: строители на
-- World/Models/CanyonPlants.Kit; начало модели — центр основания, +X — к стене, +Z — вдоль стены, Y — вверх.
-- Зависит от: World/Models/CanyonPlants (Kit). Модуль CanyonThemes не подключает (круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local Kit = require(ServerScriptService.Server.World.Models.CanyonPlants).Kit
local B, UPRIGHT, hex, pick, box = Kit.B, Kit.UPRIGHT, Kit.hex, Kit.pick, Kit.box

type Rng = { next: () -> number, range: (number, number) -> number, int: (number, number) -> number }
type Ctx = { x: number, side: number, wall: number, free: number, rows: number? }
type Bricks = { any }

local INNER_MIN = 25 -- ближе к оси крона не заходит: полоса трассы |x| ≤ 24 (check_canyon) — только пол
local WALL_GAP = 0.3 -- зазор кроны до грани стены

-- Дальность вдоль направления угла a до стены и до границы полосы трассы. Деталь шириной 2·(ratio·длина + pad)
-- боком выступает: её крайний угол по X — длина·(cos ± ratio·|sin|) ± pad·|sin|, проверяются обе стороны.
local function reach(a: number, ctx: Ctx, p: any, want: number, ratio: number, pad: number): number
	local c, sn = math.cos(a), math.abs(math.sin(a))
	local limW = (p.wallX or ctx.wall) - WALL_GAP - ctx.x - pad * sn
	local limI = ctx.x - INNER_MIN - pad * sn
	local kW, kI = c + ratio * sn, -c + ratio * sn
	local out = want
	if kW > 1e-3 then
		out = math.min(out, limW / kW)
	end
	if kI > 1e-3 then
		out = math.min(out, limI / kI)
	end
	return math.max(0.5, out)
end

-- ── Пальма: ствол в поперечных кольцах, крона из свисающих ступенчатых перьев ─────────────────────────────────────────
local PALM = {
	leafW = 2.2, -- ширина пера
	leafT = 0.9, -- толщина пера
	core = 3.0, -- ядро кроны (куб)
	-- три ступени пера: доля длины, спад верха ступени от вершины кроны
	steps = { { 0.34, 0 }, { 0.36, 2.4 }, { 0.30, 5.0 } },
	ringH = 0.85, -- высота светлого кольца (шаг колец — p.rings.pitch)
	ringOut = 0.15, -- кольцо выступает из ствола
}

local function palm(r: Rng, p: any, ctx: Ctx): Bricks
	local c = p.colors
	local H = pick(r, p.height)
	local W = pick(r, p.crown)
	local n = r.int(p.rings.n[1], p.rings.n[2])
	local trunkH = math.min(n * p.rings.pitch, H - 6)
	local tw = p.trunk
	local out: Bricks = {
		box(-tw / 2, tw / 2, 0, trunkH + 0.4, -tw / 2, tw / 2, hex(c.trunk), { name = "Trunk" }),
	}
	for k = 0, n - 1 do
		local y0 = 0.3 + k * p.rings.pitch
		if y0 + PALM.ringH > trunkH then
			break
		end
		local o = tw / 2 + PALM.ringOut
		table.insert(out, box(-o, o, y0, y0 + PALM.ringH, -o, o, hex(c.ring), { name = "Ring" }))
	end
	-- ядро кроны
	local cr = PALM.core / 2
	-- верх ядра ниже всех перьев (их верх — H − 0.04 · i, i ≤ 6): грани не совпадают
	table.insert(out, box(-cr, cr, H - 2.6, H - 0.3, -cr, cr, hex(c.crown), { name = "Crown" }))
	local leaves = r.int(5, 6)
	local a0 = r.range(0, 2 * math.pi)
	for i = 1, leaves do
		local a = a0 + 2 * math.pi * (i - 1) / leaves + r.range(-0.15, 0.15)
		local len = reach(a, ctx, p, W / 2, 0, PALM.leafW / 2) - cr
		local d = cr
		local lift = i * 0.04 -- соседние перья не лежат в одной плоскости
		for s, step in PALM.steps do
			local l = len * step[1]
			local y1 = H - step[2] - lift
			local cf = CFrame.Angles(0, a, 0) * CFrame.new(d + l / 2, y1 - PALM.leafT / 2, 0)
			table.insert(
				out,
				B(
					Vector3.new(l, PALM.leafT, PALM.leafW * (if s == 3 then 0.7 else 1)),
					cf,
					hex(if (i + s) % 2 == 0 then c.crown else c.lit),
					{ name = "Frond" }
				)
			)
			d += l
		end
	end
	return out
end

-- ── Пляжный зонт: шест в бело-синюю полоску, ступенчатый купол из 8 долей красная / бело-голубая ─────────────────────
local UMB = {
	wedges = 8,
	hub = 2.6, -- ступица в центре купола
	r0 = 1.9, -- внутренний радиус долей (у ступицы)
	stairs = { { 0.62, 1 }, { 0.32, 0.8 }, { 0, 0.5 } }, -- ступени купола: внутренний радиус (доля R), верх (доля подъёма)
	rimT = 0.9, -- толщина кромки
}

local function umbrella(r: Rng, p: any, ctx: Ctx): Bricks
	local c = p.colors
	local H = pick(r, p.height)
	local R = pick(r, p.canopy) / 2
	local rimH = p.rimH
	local top = H - 0.6
	local out: Bricks = {}
	-- шест
	local pw = p.pole
	local y = 0
	local k = 0
	while y < H - 0.01 do
		local y1 = math.min(H, y + pw * 2) -- полоса 2 × ширины шеста: меньше деталей (бюджет зоны)
		table.insert(
			out,
			box(-pw / 2, pw / 2, y, y1, -pw / 2, pw / 2, hex(if k % 2 == 0 then c.pole else c.pole2), { name = "Pole" })
		)
		y = y1
		k += 1
	end
	-- ступица
	local hb = UMB.hub / 2
	table.insert(out, box(-hb, hb, rimH, top, -hb, hb, hex(c.white), { name = "Hub" }))
	local rise = top - rimH
	local half = math.pi / UMB.wedges
	for w = 0, UMB.wedges - 1 do
		-- доли повёрнуты на 0.06 рад (ни одна не вдоль осей) и подняты на 0.03 по кругу из 4: низы и верха соседних
		-- долей не лежат в одной плоскости (D36)
		local a = 2 * math.pi * w / UMB.wedges + 0.06
		local col = hex(if w % 2 == 0 then c.red else c.white)
		local rEnd = reach(a, ctx, p, R, 0.4, 0) -- дальность доли: обрезка о стену и полосу трассы
		local e = if w % 2 == 0 then 0.06 else 0 -- красные доли чуть выше: верхние грани соседей не лежат в одной плоскости
		for s, st in UMB.stairs do
			local r0 = if st[1] == 0 then UMB.r0 else math.max(UMB.r0, R * st[1])
			local r1 = math.min(rEnd, if s == 1 then R else R * UMB.stairs[s - 1][1])
			if r1 - r0 > 0.1 then
				local mid = (r0 + r1) / 2
				local wd = 2 * mid * math.tan(half) * 0.96
				local h = if s == 1 then UMB.rimT else rise * st[2]
				local y0 = rimH + 0.03 * (w % 4 + 1)
				table.insert(
					out,
					B(
						Vector3.new(r1 - r0, h + e, wd),
						CFrame.Angles(0, a, 0) * CFrame.new(mid, y0 + (h + e) / 2, 0),
						col,
						{ name = "Canopy" }
					)
				)
			end
		end
	end
	return out
end

-- ── Мяч, полотенце, замок, игрушки ──────────────────────────────────────────────────────────────────────────────────
local function ball(_r: Rng, p: any, _ctx: Ctx): Bricks
	local d = p.d
	return {
		B(Vector3.new(d, d, d), Vector3.new(0, d / 2, 0), hex(p.colors.red), { shape = "Ball", name = "Ball" }),
		B(
			Vector3.new(d * 0.5, d * 0.5, d * 0.5),
			Vector3.new(d * 0.22, d * 0.62, d * 0.12),
			hex(p.colors.white),
			{ shape = "Ball", name = "Ball" }
		),
	}
end

local function towel(_r: Rng, p: any, _ctx: Ctx): Bricks
	local L, Wd, T = p.length, p.width, p.thick -- длина вдоль стены (Z), ширина (X)
	local out: Bricks = {
		box(-Wd / 2, Wd / 2, 0, T, -L / 2, L / 2, hex(p.colors.base), { name = "Towel" }),
	}
	for k = 0, p.stripes - 1 do
		local z = -L / 2 + L * (k + 0.5) / p.stripes
		table.insert(
			out,
			box(-Wd / 2 + 0.1, Wd / 2 - 0.1, T, T + 0.1, z - L * 0.04, z + L * 0.04, hex(p.colors.stripe), {
				name = "Stripe",
			})
		)
	end
	return out
end

local function sandCastle(_r: Rng, p: any, ctx: Ctx): Bricks
	local c = p.colors
	local W, H, D = p.width, p.height, p.depth
	local shift = math.min(0, (p.wallX or ctx.wall) - WALL_GAP - ctx.x - D / 2) -- вплотную к стене, не в ней
	local a, b = hex(c.sand), hex(c.sand2)
	local x0, x1 = shift - D / 2, shift + D / 2
	local out: Bricks = {
		box(x0, x1, 0, H * 0.34, -W / 2, W / 2, a, { name = "Castle" }),
		box(x0 + D * 0.12, x1 - D * 0.12, H * 0.34, H * 0.66, -W * 0.36, W * 0.36, b, { name = "Castle" }),
		box(x0 + D * 0.27, x1 - D * 0.27, H * 0.66, H, -W * 0.2, W * 0.2, a, { name = "Castle" }),
	}
	-- угловые башенки на нижней ступени
	local tw = W * 0.14
	for _, sz in { -1, 1 } do
		table.insert(
			out,
			box(x0 + 0.2, x0 + 0.2 + tw, H * 0.34, H * 0.34 + H * 0.2, sz * (W / 2 - 0.2 - tw), sz * (W / 2 - 0.2), b, {
				name = "Castle",
			})
		)
	end
	-- флажок
	local m = (x0 + x1) / 2
	table.insert(out, box(m - 0.15, m + 0.15, H, H + 1.8, -0.15, 0.15, hex(c.pole), { name = "Flag" }))
	table.insert(out, box(m - 0.1, m + 0.1, H + 1.0, H + 1.8, 0.15, 1.35, hex(c.flag), { name = "Flag" }))
	return out
end

local function beachToys(r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local out: Bricks = {}
	if r.next() < 0.5 then
		-- ведёрко (красное с жёлтым верхом) и синяя лопатка
		local d, h = 2.4, 2.4
		table.insert(
			out,
			B(Vector3.new(h * 0.55, d, d), CFrame.new(0, h * 0.275, 0) * UPRIGHT, hex(c.bucket), {
				shape = "Cylinder",
				name = "Bucket",
			})
		)
		table.insert(
			out,
			B(
				Vector3.new(h * 0.45, d * 1.08, d * 1.08),
				CFrame.new(0, h * 0.55 + h * 0.225, 0) * UPRIGHT,
				hex(c.bucket2),
				{
					shape = "Cylinder",
					name = "Bucket",
				}
			)
		)
		table.insert(out, box(-3.6, -1.6, 0, 0.3, -0.15, 0.15, hex(c.spade), { name = "Spade" }))
		table.insert(out, box(-4.5, -3.6, 0, 0.3, -0.45, 0.45, hex(c.spade), { name = "Spade" }))
	else
		-- две формочки (кубики-«куличи»)
		for k = 0, 1 do
			local s = 2.1 + 0.8 * k
			table.insert(
				out,
				box(-s / 2, s / 2, 0, s * 0.62, -s / 2 + k * 3, s / 2 + k * 3, hex(c.mold), { name = "Mold" })
			)
			table.insert(
				out,
				box(-s * 0.32, s * 0.32, s * 0.62, s * 0.9, -s * 0.32 + k * 3, s * 0.32 + k * 3, hex(c.mold), {
					name = "Mold",
				})
			)
		end
	end
	return out
end

-- ── Тема ────────────────────────────────────────────────────────────────────────────────────────────────────────────
local PALM_COLORS = { crown = "02A30A", lit = "0EB212", trunk = "4E2300", ring = "754D14" }
local UMB_COLORS = { red = "A20000", white = "88A4BB", pole = "2C517D", pole2 = "7593AD" }
local PALM_RINGS = { pitch = 1.7, n = { 7, 8 } }

local Theme = {
	zone = 6,
	name = "Flea Market II",
	video = "C04",
	k = 1.43,
	seed = 606,
	cell = 17.1,
	-- D87 п.5: пол не засвечен в чисто белый (было E1E3DA / DADCD2 — в кадре FFFFFF; r0205 D0D2C9; днём свет ×1.2)
	floor = { "A6ADB5", "A1A8B0" }, -- ≈ 3 %: почти незаметная клетка; вопрос владельцу — один тон или клетка (SPEC §9)
	free = 34,
	tiers = {
		{ face = 40, top = 40.0, layer = 2.1, detail = true, drips = "edge" },
		{ face = 64.3, top = 81.5, layer = 2.1, detail = true, drips = "edge" },
		-- кладка полосами без дыр и накладок (lite): с дырами зона выходила 1614 деталей при бюджете 1300 (SPEC: detail)
		{ face = 85.8, top = 122.6, layer = 2.1, detail = true, lite = true, drips = "edge" },
	},
	wall = {
		bond = "bands",
		-- тона полос (индексы в bands), от пола; выше 36.5 — верхний слой
		-- D87 п.5 (дизайнер, Studio r0205): ближняя стена светлее — тона ×1.75 (было 3C2800 … 5D4200, в кадре −49 R)
		tones = { "694600", "B18205", "825900", "BD8A07", "DBA813", "A37400" },
		bands = {
			{ 0, 5.0, 1 }, -- тень у подножия (строить, только если свет её не даёт)
			{ 5.0, 13.6, 2 },
			{ 13.6, 22.2, 3 },
			{ 22.2, 26.5, 4 },
			{ 26.5, 30.7, 5 },
			{ 30.7, 36.5, 6 },
		},
		depth = 0.7,
		plain = "C9910A",
	},
	holes = {
		size = { 0.9, 1.35 },
		hRange = { 0.7, 2.1 },
		wRange = { 0.7, 1.4 },
		per100 = { 2.2, 2.7 },
		color = "311400",
	},
	patches = { w = { 3.2, 3.9 }, h = { 1.6, 2.3 }, per100 = 0.4, color = "8A9260", tee = 0.2 },
	layer = {
		color = "828D5D",
		lit = "A0A975",
		bumps = { size = 0.72, h = { 0.7, 1.4 }, every = 3, color = "A0A975" },
		drips = {
			edge = {
				len = { 0.7, 2.7, 4.4 },
				width = { 0.7, 2.6, 7.2 },
				gap = { 0.7, 1.9, 5.4 },
				quant = 0.715,
				cover = 0.6,
				steps = 0.3,
			},
		},
	},
	plants = {
		{
			model = "BeachUmbrella",
			at = "foot",
			x = 37.3,
			z = { 8 },
			zRight = { 30 },
			side = "both",
			p = {
				height = { 17.3, 18.2 },
				canopy = { 20.3, 22.0 },
				rimH = 12.0,
				pole = 1.9,
				colors = UMB_COLORS,
			},
		},
		{
			model = "BeachUmbrella",
			at = "foot",
			x = 38,
			z = { 38 },
			zRight = { 12 },
			side = "both",
			p = { height = 10.3, canopy = 10.9, rimH = 7.1, pole = 1.9, colors = UMB_COLORS },
		},
		{
			model = "Palm",
			at = "foot",
			x = 37.5,
			z = { 24 },
			zRight = { 44 },
			side = "both",
			p = {
				height = { 21.2, 21.6 },
				crown = { 16.6, 17.9 },
				trunk = 2.7,
				rings = PALM_RINGS,
				colors = PALM_COLORS,
			},
		},
		{
			model = "Palm",
			at = 1,
			x = 44.3,
			z = { 4, 35 },
			side = "both",
			p = {
				height = { 16.3, 21.3 },
				crown = { 13, 17.2 },
				trunk = 2.7,
				rings = PALM_RINGS,
				wallX = 64.3,
				colors = PALM_COLORS,
			},
		},
		{
			model = "BeachUmbrella",
			at = 1,
			x = 43.6,
			z = { 17, 46 },
			side = "both",
			p = {
				height = { 10.7, 10.9 },
				canopy = { 13.6, 13.9 },
				rimH = 6.8,
				pole = 1.9,
				wallX = 64.3,
				colors = UMB_COLORS,
			},
		},
		{
			model = "Palm",
			at = 2,
			x = 68.6,
			z = { 20 },
			side = "both",
			p = {
				height = 19.7,
				crown = 17.9,
				trunk = 2.7,
				rings = PALM_RINGS,
				wallX = 85.8,
				colors = PALM_COLORS,
			},
		},
		{
			model = "Palm",
			at = 3,
			x = 90,
			z = { 10, 40 },
			side = "both",
			p = {
				height = { 15.3, 21 },
				crown = { 17, 21 },
				trunk = 2.7,
				rings = PALM_RINGS,
				wallX = 200,
				colors = PALM_COLORS,
			},
		},
		{
			model = "BeachBall",
			at = "foot",
			x = 37.9,
			z = { 27 },
			zRight = { 27 },
			side = "right",
			p = { d = 2.9, colors = { red = "BE0B13", white = "ABA9BB" } },
		},
		{
			model = "BeachBall",
			at = "foot",
			x = 37.9,
			z = { 5 },
			side = "left",
			p = { d = 2.9, colors = { red = "BE0B13", white = "ABA9BB" } },
		},
		{
			model = "Towel",
			at = "foot",
			x = 35,
			z = { 19 },
			side = "right",
			p = { length = 5.9, width = 2.5, thick = 0.3, stripes = 3, colors = { base = "68A9C9", stripe = "E8EEF2" } },
		},
		{
			model = "SandCastle",
			at = "foot",
			x = 39,
			z = { 44 }, -- замок шириной 12.3 заходит за конец зоны (как в видео)
			side = "left",
			p = {
				lift = -0.05, -- низ в плите пола: не в одной плоскости с низом линии границы зон (D36)
				height = 10.4,
				width = 12.3,
				depth = 7,
				colors = { sand = "9F8B20", sand2 = "8E7C1A", pole = "6B5A10", flag = "C0121A" },
			},
		},
		{
			model = "BeachToys",
			at = "foot",
			x = 38.5,
			z = { 33, 36 },
			side = "both",
			p = {
				colors = {
					mold = "85BF10",
					bucket = "C0121A",
					bucket2 = "E8B820",
					spade = "2A6FD0",
				},
			},
		},
	},
	plantModels = {
		Palm = palm,
		BeachUmbrella = umbrella,
		BeachBall = ball,
		Towel = towel,
		SandCastle = sandCastle,
		BeachToys = beachToys,
	},
	tail = {
		crowns = { "02A30A", "0EB212" },
		size = { 15, 18 },
		inset = { 4, 6 },
		at = { 1, 2, 3 },
		haze = "9DC0D8",
	},
	camera = {
		x = -24.8,
		y = 13.0,
		yaw = -43,
		pitch = 10,
		fov = 67,
		z = 30 - 15.7,
		zLong = 48 + 30 - 15.7,
		note = "r0205: зонт 11 в, мяч 31, пальма уступа A 31.9",
	},
}

return {
	Theme = Theme,
}
