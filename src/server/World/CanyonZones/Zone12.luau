-- Каньон зоны 12 «Подземка IV — кристальная глубина» по видео владельца (D84 п.9, каньон C15 «бирюзовая пещера»,
-- k = 80 / 57 ≈ 1.4035): тема { Theme } для World/CanyonThemes. Числа — из snatch-it-review/work/levels_video/zone12/SPEC.md
-- (раздел «Перенос в код»), уже умноженные на k. Свои растения зоны — Theme.plantModels (Part-силуэты: ракушка, росток,
-- шаровое дерево, светящийся купол, гриб на ножке, кроны) на World/Models/CanyonPlants.Kit.
-- Свечение куполов и кроны — Bloom (ZoneAtmosphere), сами детали Plastic (D36; Neon — вопрос владельцу, SPEC §Риски).
-- Зависит от: World/Models/CanyonPlants (только Kit; CanyonThemes не подключается — круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local Kit = require(ServerScriptService.Server.World.Models.CanyonPlants).Kit

local B, UPRIGHT, hex, pick, box = Kit.B, Kit.UPRIGHT, Kit.hex, Kit.pick, Kit.box

local WALL_GAP = 0.3 -- растение у подножия не ближе к грани стены (D36: грани не совпадают, растение не в стене)
local FREE_GAP = 0.1 -- и не ближе к свободной полосе

-- Сдвиг растения вдоль X, чтобы его полуширина half целиком лежала между свободной полосой и стеной.
local function fit(ctx: any, half: number): number
	local hi = ctx.wall - WALL_GAP - half - ctx.x
	local lo = ctx.free + FREE_GAP + half - ctx.x
	return math.min(math.max(0, lo), hi)
end

local function ball(cx: number, cy: number, cz: number, d: number, color: Color3, name: string)
	return B(Vector3.new(d, d, d), Vector3.new(cx, cy, cz), color, { shape = "Ball", name = name })
end

-- Плоский диск (цилиндр осью вверх) по высотам y0…y1.
local function disc(cx: number, y0: number, y1: number, cz: number, d: number, color: Color3, name: string)
	return B(Vector3.new(y1 - y0, d, d), CFrame.new(cx, (y0 + y1) / 2, cz) * UPRIGHT, color, {
		shape = "Cylinder",
		name = name,
	})
end

local Zone12Plants = {}

-- Низкая полосатая ракушка-гриб: купол из колец книзу шире, между кольцами светлые полоски (§12.5, StripedShell).
function Zone12Plants.StripedShell(r: any, p: any, ctx: any)
	local W, H, n = pick(r, p.width), p.height, p.rings
	local dx = fit(ctx, W / 2)
	local stripeH = H * 0.07
	local ringH = (H - stripeH * (n - 1)) / n
	local shell, shade, stripe = hex(p.shell), hex(p.shade), hex(p.stripe)
	local out = {}
	local y = 0
	for i = 1, n do
		local w = W * (1 - 0.5 * (i - 1) / n)
		table.insert(out, disc(dx, y, y + ringH, 0, w, if i % 2 == 1 then shell else shade, "Shell"))
		y += ringH
		if i < n then
			table.insert(out, disc(dx, y, y + stripeH, 0, w * 0.9, stripe, "Stripe"))
			y += stripeH
		end
	end
	return out
end

-- Росток: тонкий стебель и плоский диск-шляпка (§12.5, LampSprout).
function Zone12Plants.LampSprout(_r: any, p: any, ctx: any)
	local dx = fit(ctx, p.cap / 2)
	local capH = p.height * 0.18
	return {
		box(dx - p.stem / 2, dx + p.stem / 2, 0, p.height - capH + 0.1, -p.stem / 2, p.stem / 2, hex(p.stemColor), {
			name = "Stem",
		}),
		disc(dx, p.height - capH, p.height, 0, p.cap, hex(p.capColor), "Cap"),
	}
end

-- Шаровое дерево: 3–4 шара стопкой, книзу шире (§12.5, BallTree).
function Zone12Plants.BallTree(r: any, p: any, ctx: any)
	local W, H, n = pick(r, p.width), p.height, p.balls
	local dx = fit(ctx, W / 2)
	local lit, shade = hex(p.lit), hex(p.shade)
	local dBottom, dTop = W, W * 0.55
	local out = {}
	for i = 1, n do
		local t = (i - 1) / (n - 1)
		local d = dBottom + (dTop - dBottom) * t
		local c0, c1 = dBottom / 2, H - dTop / 2
		table.insert(out, ball(dx, c0 + (c1 - c0) * t, 0, d, if i == 1 then shade else lit, "Ball"))
	end
	return out
end

-- Светящийся купол-гриб: короткая ножка, бледный низ, шляпка тремя дисками книзу шире, кольца на шляпке (§12.5, GlowDome).
function Zone12Plants.GlowDome(r: any, p: any, ctx: any)
	local W, H = pick(r, p.width), p.height
	local dx = fit(ctx, W / 2)
	local cap, under = hex(p.cap), hex(p.under)
	local stemH = H * 0.22
	local underH = H * 0.06
	local capH = H - stemH - underH
	local out = {
		box(dx - W * 0.1, dx + W * 0.1, 0, stemH + 0.1, -W * 0.1, W * 0.1, under, { name = "Stem" }),
		disc(dx, stemH, stemH + underH, 0, W * 0.92, under, "Under"),
	}
	local y = stemH + underH
	local widths, heights = { 1, 0.78, 0.5 }, { 0.4, 0.34, 0.26 }
	for k = 1, 3 do
		local h = capH * heights[k]
		table.insert(out, disc(dx, y, y + h, 0, W * widths[k], cap, "Cap"))
		if p.rings and k < 3 then
			table.insert(out, disc(dx, y + h - 0.01, y + h + 0.5, 0, W * widths[k + 1] + 1.2, hex(p.ring), "Ring"))
		end
		y += h
	end
	return out
end

-- Гриб с плоской шляпкой на высокой светлой ножке (§12.5, TallMushroom; вне окна зоны — хвост и лист сравнения).
function Zone12Plants.TallMushroom(r: any, p: any, ctx: any)
	local W, H = pick(r, p.width), p.height
	local dx = fit(ctx, W / 2)
	local capH = H * 0.12
	return {
		box(dx - p.stem / 2, dx + p.stem / 2, 0, H - capH + 0.1, -p.stem / 2, p.stem / 2, hex(p.stemColor), {
			name = "Stem",
		}),
		disc(dx, H - capH, H, 0, W, hex(p.cap), "Cap"),
	}
end

-- Круглая крона на ярусе: шар, чуть утопленный в плато, и два шара-клуба (§12.5, «круглая крона»).
function Zone12Plants.RoundCrown(_r: any, p: any, _ctx: any)
	local W = p.width
	local crown, lit = hex(p.colors.crown), hex(p.colors.lit)
	return {
		ball(0, W * 0.5, 0, W, crown, "Crown"),
		ball(W * 0.05, W * 0.4, W * 0.38, W * 0.55, lit, "Crown"),
		ball(-W * 0.05, W * 0.35, -W * 0.4, W * 0.5, lit, "Crown"),
	}
end

-- Яркая крона со свечением на верхнем ярусе: ряд шаров разной величины вдоль кромки (§12.5, GlowCrown).
function Zone12Plants.GlowCrown(r: any, p: any, _ctx: any)
	local L, H, n = p.length, p.height, p.balls
	local crown, lit = hex(p.colors.crown), hex(p.colors.lit)
	local out = {}
	for i = 1, n do
		local z = -L / 2 + L * (i - 0.5) / n
		local edge = math.abs(z) / (L / 2)
		local d = H * (1 - 0.35 * edge) * r.range(0.8, 1)
		table.insert(out, ball(r.range(-0.5, 0.5) * p.depth, d * 0.5, z, d, if i % 2 == 0 then lit else crown, "Crown"))
	end
	return out
end

return {
	Theme = {
		zone = 12,
		name = "Подземка IV",
		video = "C15",
		k = 80 / 57,
		seed = 1212,
		cell = 16.8,
		cellSeam = 0, -- ось каньона в видео лежит на шве клеток (6.3 | 16.8 | 16.8 ‖ …, SPEC §12.1)
		floor = { "00789A", "006582" }, -- 2026-12-05: ×1.4 под свет (в кадре 002C44 против 00596F); -- цели у камеры; контраст очень низкий (ΔL ≈ 8), не усиливать
		free = 24.5,
		tiers = {
			-- 23.5 ст видео: кладка 30.7 + слой 2.4; отступ яруса 22.5 (допущение «ярусы равны»)
			{ face = 40, top = 33.0, layer = 2.4, detail = true, drips = "teal", bumps = true },
			{ face = 62.5, top = 65.8, layer = 2.4, detail = true, drips = "teal", bumps = true },
			{ face = 85.0, top = 100.2, layer = 2.4, drips = "teal", bumps = true },
		},
		wall = {
			bond = "bands",
			-- 1 тёмный, 2 светлый, 3 средний, 4 нижний пласт (оценка по яркости, ×0.6 тёмного)
			tones = { "000A50", "00208A", "00146A", "000630" }, -- 2026-12-05: синее (середина грани −40 по B)
			bands = {
				{ 0, 4.2, 4 },
				{ 4.2, 6.3, 3 },
				{ 6.3, 7.3, 1 },
				{ 7.3, 9.1, 3 },
				{ 9.1, 10.1, 1 },
				{ 10.1, 11.2, 3 },
				{ 11.2, 13.1, 1 },
				{ 13.1, 16.8, 3 },
				{ 16.8, 18.9, 1 },
				{ 19.1, 25.0, 2 },
				{ 25.0, 30.7, 1 },
			},
			depth = 0.8,
			plain = "00146A",
		},
		-- дыр очень мало: ≈ 1–3 на грань зоны (0.15 на 100 н²), больше не ставить
		holes = {
			size = { 1.7, 1.0 },
			wRange = { 1.2, 2.2 },
			hRange = { 0.6, 1.4 },
			per100 = { 0.08, 0.23 },
			color = "00122A",
		},
		patches = { w = { 0.8, 4.6 }, h = { 0.8, 2.0 }, per100 = 0.8, color = "089AA8", tee = 0.3 },
		layer = {
			color = "0196A0",
			lit = "06B3BB",
			bumps = { size = 1.4, h = { 1.4, 2.1 }, every = 8, color = "06B3BB" },
			drips = {
				teal = {
					len = { 0.7, 1.6, 4.3 },
					width = { 0.7, 1.4, 3.5 },
					gap = { 0.4, 1.2, 2.5 },
					quant = 1.4,
					cover = 0.57,
					steps = 0.3,
				},
			},
		},
		plants = {
			-- у подножия, правая сторона (z — от входа зоны; сдвиги в пределах окна 0…48 помечены)
			{
				model = "StripedShell",
				at = "foot",
				x = 34.1,
				z = { 3 }, -- SPEC 2: полуширина 2.75 выходила за вход зоны
				side = "right",
				p = { height = 2.4, width = 5.5, rings = 3, shell = "682EAF", shade = "552CA3", stripe = "9C6FD8" },
			},
			{
				model = "LampSprout",
				at = "foot",
				x = 39,
				z = { 11.4 },
				side = "right",
				p = { height = 2.5, cap = 2.8, stem = 0.7, capColor = "00344B", stemColor = "004211" },
			},
			{
				model = "BallTree",
				at = "foot",
				x = 38.5,
				z = { 21.1 },
				side = "right",
				p = { height = 8.6, width = 6.7, balls = 3, lit = "04BBBD", shade = "0591A3" },
			},
			{
				model = "BlockBush",
				at = "foot",
				x = 38,
				z = { 26 },
				side = "right",
				p = { width = 2.7, height = 2.0, colors = { a = "02ADB6", b = "04BBBD" } },
			},
			{
				model = "GlowDome",
				at = "foot",
				x = 37,
				z = { 33 }, -- сдвиг: по видео 97.6, главный предмет C15
				side = "right",
				p = { height = 11.8, width = 13, cap = "03CABF", under = "83C29A" },
			},
			{
				model = "BallTree",
				at = "foot",
				x = 39.5,
				z = { 44.2 }, -- сдвиг с 45: полуширина 3.65 не выходит за конец зоны
				side = "right",
				p = { height = 11.9, width = 7.3, balls = 4, lit = "02ADB6", shade = "029AA6" },
			},
			-- у левой стены
			{
				model = "GlowDome",
				at = "foot",
				x = 32,
				z = { 24 }, -- сдвиг: по видео ≈ 88
				side = "left",
				p = { height = 16.8, width = 14.9, cap = "006863", under = "83C29A", rings = true, ring = "0A8F85" },
			},
			{
				model = "BlockBush",
				at = "foot",
				x = 34,
				z = { 31 },
				side = "left",
				p = { width = 2.0, height = 2.8, colors = { a = "004211", b = "004211" } },
			},
			-- на ярусах (правая стена)
			{
				model = "RoundCrown",
				at = 1,
				x = 45.5, -- SPEC 44: крона шириной 10 нависала бы над обрывом
				z = { 8 }, -- сдвиг: по видео −13; клубы не выходят за вход зоны
				side = "right",
				p = { width = 10, colors = { crown = "00383F", lit = "005D58" } },
			},
			{
				model = "RoundCrown",
				at = 2,
				x = 66,
				z = { 43.5 }, -- SPEC 46: клубы выходили за конец зоны
				side = "right",
				p = { width = 6.5, colors = { crown = "02ADB6", lit = "04BBBD" } },
			},
			{
				model = "GlowCrown",
				at = 3,
				x = 89,
				z = { 16.2 }, -- сдвиг: по видео 94 (вопрос владельцу); S = 0.75 (±25 %), чтобы не задеть крону z 37.5
				side = "right",
				p = { length = 27, height = 15, depth = 6, balls = 7, colors = { crown = "25DDD1", lit = "08DFDE" } },
			},
			{
				model = "RoundCrown",
				at = 3,
				x = 89,
				z = { 37.5 }, -- SPEC 36: сдвиг от GlowCrown
				side = "right",
				p = { width = 9.4, colors = { crown = "02ADB6", lit = "04BBBD" } },
			},
		},
		plantModels = Zone12Plants,
		tail = {
			crowns = { "02ADB6", "04BBBD", "25DDD1" },
			size = { 6, 13 },
			inset = { 3, 5 },
			at = { 1, 2 },
			haze = "007495",
		},
		camera = {
			x = -17.3,
			y = 12.0,
			yaw = -39,
			pitch = 7.6,
			fov = 60,
			z = 2 - 39.6, -- T2 на 39.6 впереди вдоль оси
			zLong = 48 + 2 - 39.6,
			note = "r0503: 57.3 от правой стены, взгляд 39° к ней, вверх 7.6°, крен −0.7°",
		},
	},
}
