-- Каньон зоны 5 «Барахолка I» по видео владельца (D84 п.9, C06 «сладости», docs: snatch-it-review/work/levels_video/
-- zone5/SPEC.md, «Перенос в код»): тема { Theme } для World/CanyonThemes — стены розовой глазури, леденцы, трости, кексы,
-- мармелад, сахарные деревья. Числа — наши стады (×k = 1.538 от видео); z — от входа в зону. Свои растения —
-- Theme.plantModels (имя → строитель, как в World/Models/CanyonPlants): локальные координаты — начало в центре основания,
-- +X к стене, +Z вдоль стены, Y вверх. Совпадающих граней нет (D36): соседние детали встык или разной толщины.
-- Зависит от World/Models/CanyonPlants (Kit). CanyonThemes не подключает (круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local Kit = require(ServerScriptService.Server.World.Models.CanyonPlants).Kit

local B, hex, pick, box = Kit.B, Kit.hex, Kit.pick, Kit.box

type Rng = { next: () -> number, range: (number, number) -> number, int: (number, number) -> number }
type Bricks = { any }

-- Поворот кирпичей с номера from вокруг вертикали основания.
local function yawAll(bricks: Bricks, yaw: number, from: number)
	local rot = CFrame.Angles(0, yaw, 0)
	for i = from, #bricks do
		bricks[i].cframe = rot * bricks[i].cframe
	end
end

-- ── Строители ───────────────────────────────────────────────────────────────────────────────────────────────────────

-- Трость-карамель: белый столбик с красными ступенчато-косыми полосами и крюком к стене. Столбик p.stick, полоса
-- p.stripe, крюк p.hook (вынос от оси столбика), цвета p.colors.a (красный) / .b (белый).
local CANE = {
	hookDrop = 1.9, -- конец крюка вниз, доля от p.hook × 0.4 (ниже — отдельная ступень)
	slant = 0.35, -- сдвиг красной полосы вдоль z от полосы к полосе (ступени «косой» полосы), доля ширины столбика
	stripeOver = 0.1, -- красная полоса выступает над белым столбиком (D36: грани разной глубины)
}

local function CandyCane(_r: Rng, p: any, _ctx: any): Bricks
	local H, hook, S, st = p.height, p.hook, p.stick, p.stripe
	local red, white = hex(p.colors.a), hex(p.colors.b)
	local over = CANE.stripeOver
	local out: Bricks = {
		box(-S / 2, S / 2, 0, H - S, -S / 2, S / 2, white, { name = "Cane" }),
	}
	-- красные полосы по столбику: шаг 2 × stripe, смещение по z — три ступени по кругу
	local i = 0
	local y = st * 0.5
	while y + st <= H - S do
		local z = ((i % 3) - 1) * S * CANE.slant
		table.insert(
			out,
			box(-S / 2 - over, S / 2 + over, y, y + st, z - S * 0.3, z + S * 0.3, red, { name = "Stripe" })
		)
		i += 1
		y += st * 2
	end
	-- крюк: перекладина к стене из полос красный/белый (шаг stripe × 2) и спуск конца
	local x = -S / 2
	local k = 0
	local barEnd = hook - S / 2
	while x < barEnd - 1e-3 do
		local x1 = math.min(x + st * 2, barEnd)
		table.insert(out, box(x, x1, H - S, H, -S / 2, S / 2, if k % 2 == 0 then red else white, { name = "Hook" }))
		x = x1
		k += 1
	end
	local drop = math.min(S * CANE.hookDrop, H - S)
	table.insert(out, box(barEnd - S, barEnd, H - S - drop, H - S, -S / 2 + 0.05, S / 2 - 0.05, red, { name = "Hook" }))
	return out
end

-- Леденец: плоский воксельный диск-спираль на белой палочке; p.disc — ширина диска, p.discH — высота, p.stick, p.height
-- (общая), p.yaw ("random" или градусы), p.colors { pink, teal, white }. Слева (ctx.side < 0) — основание-желе p.jelly.
local LOLLI = {
	thick = 1.9, -- толщина диска (вдоль X до поворота), н
	corner = 1.5, -- срез углов диска
	arm = 1.6, -- ширина полосы спирали, н
	armOver = 0.15, -- каждая следующая полоса толще на столько (разные плоскости граней)
}

local function Lollipop(r: Rng, p: any, ctx: any): Bricks
	local H = pick(r, p.height)
	local W, Hd = pick(r, p.disc), pick(r, p.discH)
	local S, T, c, a = p.stick, LOLLI.thick, LOLLI.corner, LOLLI.arm
	local ca = p.colors
	local base, arm = hex(ca.pink), hex(ca.teal)
	if r.next() < 0.5 then
		base, arm = arm, base
	end
	local white = hex(ca.white)
	local out: Bricks = {}
	local y0 = 0
	local jelly = 0 -- первые jelly кирпичей — основание, не поворачивается
	if ctx.side < 0 and p.jelly then
		local J = p.jelly
		table.insert(
			out,
			box(
				-J.width / 2 - J.shift,
				J.width / 2 - J.shift,
				0,
				J.height,
				-J.width / 2,
				J.width / 2,
				hex(J.color),
				{ name = "Jelly" }
			)
		)
		table.insert(
			out,
			box(
				-J.width * 0.32 - J.shift,
				J.width * 0.32 - J.shift,
				J.height,
				J.height + 0.7,
				-J.width * 0.32,
				J.width * 0.32,
				hex(J.color),
				{
					name = "Jelly",
				}
			)
		)
		y0 = J.height + 0.7 -- палочка встаёт на верх бугра
		jelly = #out
	end
	local ytop = y0 + H
	local d0 = ytop - Hd -- низ диска
	table.insert(out, box(-S / 2, S / 2, y0, d0, -S / 2, S / 2, white, { name = "Stick" }))
	-- диск: основа (крест со срезанными углами), спираль-полосы, ядро; у каждого слоя своя толщина (D36)
	local hw, hd = W / 2, Hd / 2
	local cy = d0 + hd
	local o = LOLLI.armOver
	table.insert(out, box(-T / 2, T / 2, d0 + c, ytop - c, -hw, hw, base, { name = "Disc" }))
	table.insert(out, box(-T / 2 - o, T / 2 + o, d0, ytop, -hw + c, hw - c, base, { name = "Disc" }))
	local t1, t2 = T / 2 + 2 * o, T / 2 + 3 * o
	-- полоса-спираль «С» (левая, верхняя, нижняя) с завитком вверх у правого края
	local m = c + 0.1
	table.insert(out, box(-t1, t1, d0 + m, ytop - m, -hw + m, -hw + m + a, arm, { name = "Swirl" }))
	table.insert(out, box(-t1, t1, ytop - m - a, ytop - m, -hw + m + a, hw - m - a, arm, { name = "Swirl" }))
	table.insert(out, box(-t1, t1, d0 + m, d0 + m + a, -hw + m + a, hw - m, arm, { name = "Swirl" }))
	table.insert(out, box(-t1, t1, d0 + m + a, cy + a * 0.5, hw - m - a, hw - m, arm, { name = "Swirl" }))
	-- ядро: белый брусок в центре (ниже верхней полосы)
	table.insert(out, box(-t2, t2, cy - a * 0.5, cy + a * 0.5, -a * 0.9, a * 0.9, white, { name = "Core" }))
	local yaw = if type(p.yaw) == "number" then math.rad(p.yaw) else 0
	if p.yaw == "random" then
		-- поворот ограничен: диск не заходит в стену (p.wallX — X ближайшей стены, иначе ctx.wall)
		local avail = (p.wallX or ctx.wall) - ctx.x - 0.3
		local maxYaw = math.asin(math.clamp((avail - T / 2) / (W / 2), 0, 1))
		yaw = r.range(-maxYaw, maxYaw) + (if r.next() < 0.5 then math.pi else 0)
	end
	yawAll(out, yaw, jelly + 1)
	return out
end

-- Кекс: рифлёная обёртка (две ступени, к низу уже), p.tiers ступеней крема (лаванда), вишня с зелёным хвостиком.
local CUPCAKE = {
	wrap = 0.4, -- доля высоты под обёртку
	wrapBottom = 0.78, -- нижняя ступень обёртки уже верхней
	cherry = 0.17, -- диаметр вишни, доля высоты
	creamShrink = 0.2, -- на сколько каждая ступень крема уже предыдущей, доля ширины
}

local function Cupcake(_r: Rng, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local c = p.colors
	local wrap, cream = hex(c.wrap), hex(c.cream)
	local hw = H * CUPCAKE.wrap
	local ch = H * CUPCAKE.cherry
	local out: Bricks = {
		box(
			-W * CUPCAKE.wrapBottom / 2,
			W * CUPCAKE.wrapBottom / 2,
			0,
			hw * 0.5,
			-W * CUPCAKE.wrapBottom / 2,
			W * CUPCAKE.wrapBottom / 2,
			wrap,
			{ name = "Wrap" }
		),
		box(-W * 0.45, W * 0.45, hw * 0.5, hw, -W * 0.45, W * 0.45, wrap, { name = "Wrap" }),
	}
	local top = H - ch * 1.2
	local th = (top - hw) / p.tiers
	for i = 1, p.tiers do
		local w = W * (1 - CUPCAKE.creamShrink * (i - 1) * 0.9) * 0.5
		table.insert(out, box(-w, w, hw + th * (i - 1), hw + th * i, -w, w, cream, { name = "Cream" }))
	end
	table.insert(
		out,
		B(
			Vector3.new(ch, ch, ch),
			Vector3.new(0, top + ch * 0.45, 0),
			hex(c.cherry),
			{ shape = "Ball", name = "Cherry" }
		)
	)
	table.insert(
		out,
		box(-ch * 0.08, ch * 0.08, top + ch * 0.85, H, -ch * 0.08, ch * 0.08, hex(c.stem), { name = "Stem" })
	)
	return out
end

-- Мармеладка-капля: низкий ступенчатый купол (две ступени), цвет — один из p.colors по жребию.
local function Gumdrop(r: Rng, p: any, _ctx: any): Bricks
	local H, W = pick(r, p.height), pick(r, p.width)
	local color = hex(p.colors[r.int(1, #p.colors)])
	return {
		box(-W / 2, W / 2, 0, H * 0.55, -W / 2, W / 2, color, { name = "Gumdrop", collide = false }),
		box(-W * 0.34, W * 0.34, H * 0.55, H, -W * 0.34, W * 0.34, color, { name = "Gumdrop", collide = false }),
	}
end

-- Мармеладный мишка без лица: ноги, туловище, руки, голова, уши. Вид спереди вдоль z; толщина — по меньшей стороне.
local function GummyBear(r: Rng, p: any, _ctx: any): Bricks
	local H, W = p.height, p.width
	local color = hex(p.colors[r.int(1, #p.colors)])
	local T = math.min(H, W) * 0.55
	local function part(x: number, y0: number, y1: number, z0: number, z1: number, depth: number, name: string)
		return box(-depth * x, depth * x, y0 * H, y1 * H, z0 * W, z1 * W, color, { name = name, collide = false })
	end
	-- у каждой части своя толщина (1.0, 0.92, 0.84 …) — грани не совпадают
	local u = T / 2
	return {
		box(-u * 0.9, u * 0.9, 0, 0.24 * H, -0.3 * W, -0.08 * W, color, { name = "Leg", collide = false }),
		box(-u * 0.9, u * 0.9, 0, 0.24 * H, 0.08 * W, 0.3 * W, color, { name = "Leg", collide = false }),
		box(-u, u, 0.22 * H, 0.66 * H, -0.28 * W, 0.28 * W, color, { name = "Body", collide = false }),
		box(-u * 0.8, u * 0.8, 0.4 * H, 0.58 * H, -0.5 * W, -0.28 * W, color, { name = "Arm", collide = false }),
		box(-u * 0.8, u * 0.8, 0.4 * H, 0.58 * H, 0.28 * W, 0.5 * W, color, { name = "Arm", collide = false }),
		box(-u * 1.05, u * 1.05, 0.66 * H, 0.94 * H, -0.22 * W, 0.22 * W, color, { name = "Head", collide = false }),
		box(-u * 0.7, u * 0.7, 0.94 * H, H, -0.2 * W, -0.08 * W, color, { name = "Ear", collide = false }),
		box(-u * 0.7, u * 0.7, 0.94 * H, H, 0.08 * W, 0.2 * W, color, { name = "Ear", collide = false }),
		part(0.45, 0.42, 0.6, -0.1, 0.1, T / 2, "Belly"),
	}
end

-- Сахарное дерево: ствол в розово-белую клетку (колец по p.trunkRow) и круглая крона из шаров — розовый верх, бирюзовый
-- низ. p.height — общая, p.crown — диаметр кроны, p.trunk — толщина ствола.
local TREE = {
	row = 1.54, -- высота кольца ствола (блок видео), н
	core = 0.82, -- диаметр шара-ядра кроны, доля p.crown
	lumps = 5, -- клубов вокруг (верхний ряд) — розовые
	lump = 0.5, -- диаметр клуба, доля p.crown
	under = 0.46, -- бирюзовые клубы снизу, диаметр, доля p.crown
	underDrop = 0.3, -- насколько ниже центра кроны бирюзовые, доля p.crown
}

local function CandyTree(r: Rng, p: any, _ctx: any): Bricks
	local H, D, tr = pick(r, p.height), p.crown, p.trunk
	local c = p.colors
	local pink, teal = hex(c.crown), hex(c.under)
	local t1, t2 = hex(c.trunk[1]), hex(c.trunk[2])
	local cy = H - D / 2 -- центр кроны
	local out: Bricks = {}
	local y, k = 0, 0
	local top = cy - D * 0.2
	while y < top - 1e-3 do
		local y1 = math.min(y + TREE.row, top)
		local w = tr / 2 + (if k % 2 == 0 then 0.1 else 0)
		table.insert(out, box(-w, w, y, y1, -w, w, if k % 2 == 0 then t1 else t2, { name = "Trunk" }))
		y = y1
		k += 1
	end
	local function ball(x: number, yy: number, z: number, d: number, color: Color3)
		table.insert(out, B(Vector3.new(d, d, d), Vector3.new(x, yy, z), color, { shape = "Ball", name = "Crown" }))
	end
	ball(0, cy + D * 0.06, 0, D * TREE.core, pink)
	local ring = D * 0.28
	for i = 1, TREE.lumps do
		local a = (i - 0.5) / TREE.lumps * math.pi * 2 + r.range(-0.2, 0.2)
		ball(math.cos(a) * ring, cy + D * 0.1 + r.range(-0.05, 0.05) * D, math.sin(a) * ring, D * TREE.lump, pink)
	end
	for i = 1, 3 do
		local a = (i - 0.5) / 3 * math.pi * 2 + r.range(-0.3, 0.3)
		ball(math.cos(a) * ring * 0.8, cy - D * TREE.underDrop, math.sin(a) * ring * 0.8, D * TREE.under, teal)
	end
	return out
end

-- ── Тема ────────────────────────────────────────────────────────────────────────────────────────────────────────────

local Theme = {
	zone = 5,
	name = "Flea Market I",
	video = "C06",
	k = 80 / 52, -- 1.538
	seed = 505,
	cell = 18.5, -- 12 в видео
	-- D87 п.5 (Studio, f0328): пол ±10 (было BBE1E6 / 9DE5F0 — в кадре E8FEFE, +55)
	floor = { "A0D8E0", "8ADCEB" }, -- белёсо-голубой у входа на оси / бирюзовый
	free = 30.8,
	tiers = {
		-- грань 40 у пола, к верху 42.9 (наклон 2.9 на 42 — не строится); слой Y 39.1–42.3
		{ face = 40, top = 42.3, layer = 3.2, detail = true, drips = "icing", bumps = true },
		-- уступ 1 шириной ≈ 14 (43 → 57); грань 57 → 60.8 к верху
		{ face = 57, top = 80.9, layer = 3.4, detail = true, drips = "icing", bumps = true },
		{ face = 66, top = 100, layer = 3.2, drips = "icing" }, -- допуск ±5
		{ face = 80, top = 138, layer = 3.2 }, -- ступенчатый склон к кромке, дальний
	},
	wall = {
		bond = "bands",
		tones = { "3A0206", "540812", "70101A" }, -- 2026-12-05 (владелец): тёмно-вишнёвые, как в видео; середина и верх
		-- грани f0328 340000 / 270000 при наших 110000 / 140000 (было 1B0000 / 2C0001 / 42040A — ±2 только у подножия)
		shares = { 0.42, 0.45, 0.13 },
		-- грань 1 снизу вверх: низ темнее, Y 6.2–17.7 светлее, выше темнее; светлые строки 7.7 и 12.3 и прослойки тона 2
		-- в SPEC без чисел — не строятся
		bands = {
			{ 0, 6.2, 2 },
			{ 6.2, 17.7, 3 },
			{ 17.7, 39.1, 1 },
		},
		depth = 1.54,
		plain = "540812",
	},
	-- цель по доле площади ≤ 0.8 % грани: нижняя половина диапазона (1.5–2.0 на 100 н²)
	holes = { size = { 1.54, 1.54 }, per100 = { 1.5, 2.0 }, color = "140000" },
	-- оторванные куски глазури ниже подтёков, только грань 1
	-- дизайнер (лист 2026-12-05): пятна глазури — только верхний слой грани под подтёками, ниже стена чистая
	patches = {
		w = { 5.4, 11.5 },
		h = { 2.3, 4.3 },
		per100 = 0.3,
		tiers = { 1 },
		band = 3.5,
		color = "A14394",
		tee = 0.3,
	},
	layer = {
		color = "A14394",
		lit = "C660B8",
		bumps = { size = 1.54, h = { 0.8, 1.5 }, every = 6, color = "89357E" },
		drips = {
			icing = {
				len = { 0.8, 3.2, 5.1 },
				width = { 1.54, 5.4, 10 },
				gap = { 1.5, 7, 12 },
				quant = 0.77,
				cover = 0.42,
				alternate = true,
			},
		},
	},
	plants = {
		-- трости парами симметрично, шаг 36
		{
			model = "CandyCane",
			at = "foot",
			x = 32.9,
			z = { 6, 42 },
			side = "both",
			p = { height = 10.5, hook = 4.6, stick = 1.5, stripe = 0.77, colors = { a = "A0032E", b = "F0E6EE" } },
		},
		{
			model = "Lollipop",
			at = "foot",
			x = 37.5,
			z = { 20 },
			zRight = { 14 },
			side = "both",
			p = {
				height = { 17, 18.8 },
				disc = { 9.2, 10.2 },
				discH = { 7.2, 9.2 },
				stick = 1.9,
				yaw = "random",
				jelly = { width = 6.9, height = 3.7, shift = 1.2, color = "2F7FD9" }, -- основание слева, сдвинуто к оси (стена на 40)
				colors = { pink = "E25AC8", teal = "3FC4C9", white = "F4E9F2" },
			},
		},
		{
			model = "Cupcake",
			at = "foot",
			x = 34.5, -- SPEC 32.4: кекс шириной 7.2 заходил бы в свободный пол (30.8)
			z = { 30 },
			side = "right",
			p = {
				height = 11.7,
				width = 7.2,
				tiers = 3,
				colors = { wrap = "C737A7", cream = "C794C7", cherry = "9B080C", stem = "2E8B1E" },
			},
		},
		{ -- малый кекс слева (z в SPEC не задан)
			model = "Cupcake",
			at = "foot",
			x = 34,
			z = { 24 },
			side = "left",
			p = {
				height = 4.2,
				width = 3.3,
				tiers = 2,
				colors = { wrap = "C737A7", cream = "C794C7", cherry = "9B080C", stem = "2E8B1E" },
			},
		},
		{
			model = "Gumdrop",
			at = "foot",
			x = { 33, 38 },
			z = { 10, 26, 38 },
			side = "both",
			p = { height = { 1.4, 2.3 }, width = { 1.7, 2.5 }, colors = { "B78400", "0E61B4" } },
		},
		{
			model = "GummyBear",
			at = "foot",
			x = 36,
			z = { 2 },
			side = "left",
			-- lift: низ в плите пола — мишка шириной 9.8 заходит за вход зоны, его низ не в одной плоскости с низом линии
			-- границы зон (D36)
			p = { lift = -0.05, height = 8.8, width = 9.8, colors = { "1E7BE0", "F2C200" } },
		},
		-- на уступе 1 слева: зелёный 10 × 4.9 и жёлтый 4 × 2.2 (z в SPEC не заданы)
		{
			model = "GummyBear",
			at = 1,
			x = 48,
			z = { 18 },
			side = "left",
			p = { height = 4.9, width = 10, colors = { "2FB04A" } },
		},
		{
			model = "GummyBear",
			at = 1,
			x = 45,
			z = { 34 },
			side = "left",
			p = { height = 2.2, width = 4, colors = { "F2C200" } },
		},
		{
			model = "CandyTree",
			at = 1,
			x = 47,
			z = { 30 },
			zRight = { 8 },
			side = "both",
			p = {
				height = 30,
				crown = 14.5,
				trunk = 3,
				colors = { crown = "CD4CB9", under = "3D8BA0", trunk = { "E8A6D8", "FFFFFF" } },
			},
		},
		-- уступ 2 (шириной 9: 57 → 66): деревья уже, x и крона — внутри уступа (SPEC: x ≈ 64, крона 14.5 упирается в стену 66)
		{
			model = "CandyTree",
			at = 2,
			x = 61.3,
			z = { 24 },
			zRight = { 36 },
			side = "both",
			p = {
				height = { 22, 30 },
				crown = 8.4,
				trunk = 2.4,
				colors = { crown = "CD4CB9", under = "3D8BA0", trunk = { "E8A6D8", "FFFFFF" } },
			},
		},
		{
			model = "Lollipop",
			at = 1,
			x = 47,
			z = { 40 },
			side = "right",
			p = {
				height = { 17, 18.8 },
				disc = { 9.2, 10.2 },
				discH = { 7.2, 9.2 },
				stick = 1.9,
				yaw = "random",
				wallX = 57, -- стена яруса 2
				colors = { pink = "E25AC8", teal = "3FC4C9", white = "F4E9F2" },
			},
		},
		{ -- на уступе 2 слева: диск вдоль стены (yaw 0), чтобы не уходить в стену яруса 3
			model = "Lollipop",
			at = 2,
			x = 61,
			z = { 8, 40 },
			side = "left",
			p = {
				height = { 17, 18.8 },
				disc = { 9.2, 10.2 },
				discH = { 7.2, 9.2 },
				stick = 1.9,
				yaw = 0,
				colors = { pink = "E25AC8", teal = "3FC4C9", white = "F4E9F2" },
			},
		},
	},
	plantModels = {
		CandyCane = CandyCane,
		Lollipop = Lollipop,
		Cupcake = Cupcake,
		Gumdrop = Gumdrop,
		GummyBear = GummyBear,
		CandyTree = CandyTree,
	},
	tail = {
		crowns = { "CD4CB9", "3D8BA0" },
		size = { 12, 18 },
		inset = { 4.5, 6 },
		at = { 1, 2, 3 },
		haze = "7A1342", -- дальняя стена в кадре; небо EBB2EC
	},
	camera = {
		x = 0.3,
		y = 16.5,
		yaw = 0,
		pitch = 0.2,
		fov = 61,
		z = 6 - 45, -- ближняя пара тростей на 45 впереди (следующая на 81)
		zLong = 48 + 6 - 45,
		note = "f0328: по оси, горизонт y 286/576, ближняя пара тростей на 45 впереди, следующая на 81; FOV 61 (70, если клетка короче, SPEC §8-1)",
	},
}

return {
	Theme = Theme,
}
