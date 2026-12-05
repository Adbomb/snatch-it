-- Каньон зоны 11 «Подземка III» по видео владельца (C13 «риф», D84 п.9): тема { Theme } для World/CanyonThemes.
-- Числа — snatch-it-review/work/levels_video/zone11/SPEC.md («Перенос в код», k = 1.5): пол, 3 яруса, кладка пластами-
-- полосами, дыры, мятные накладки, мятный верхний слой с подтёками, растения (ветвистый и пальчатый кораллы, плоский
-- камень, пальмы, россыпь ракушек), хвост. Свои растения зоны — Theme.plantModels на CanyonPlants.Kit.
-- Зависит от World/Models/CanyonPlants (только Kit; CanyonThemes не подключается — круговой require).

local ServerScriptService = game:GetService("ServerScriptService")

local Kit = require(ServerScriptService.Server.World.Models.CanyonPlants).Kit

local hex, pick, box = Kit.hex, Kit.pick, Kit.box

type Bricks = { any }

-- Запас от стены и от свободной полосы пола: растение не заходит ни туда, ни туда (D36, правило зон 1–4).
local GAP = 0.3
local HUGE = 1e9

-- Допустимые выносы растения от центра основания в локальных X: lo — к оси (до границы свободного пола), hi — к стене.
-- У растений на верху ярусов (x за гранью нижней стены) к стене предела нет.
local function limits(ctx: any): (number, number)
	local lo = math.max(ctx.x - ctx.free - GAP, 0.5)
	local hi = if ctx.x < ctx.wall then math.max(ctx.wall - ctx.x - GAP, 0.5) else HUGE
	return lo, hi
end

-- Сдвиг всех кирпичей к оси, если они вошли в стену (кораллы и камни, стоящие у самой грани).
local function fitToWall(bricks: Bricks, ctx: any)
	local _, hi = limits(ctx)
	local top = -HUGE
	for _, b in bricks do
		top = math.max(top, b.cframe.Position.X + b.size.X / 2)
	end
	if top > hi then
		for _, b in bricks do
			b.cframe = b.cframe + Vector3.new(hi - top, 0, 0)
		end
	end
end

-- ── Ветвистый коралл (блочный «канделябр») ─────────────────────────────────────────────────────────────────────────

-- Толстый ствол из блоков, два боковых колена со столбцами вверх, два внутренних столбика и сиреневые кончики.
-- p.height, p.width (вдоль стены), p.block (толщина колен, 1.5–3), p.colors: body, lit, shade, tip, tip2.
local function BranchCoral(r: any, p: any, ctx: any): Bricks
	local H, W, b = pick(r, p.height), pick(r, p.width), pick(r, p.block)
	local c = p.colors
	local body, lit, shade = hex(c.body), hex(c.lit), hex(c.shade)
	local tips = { hex(c.tip), hex(c.tip2) }
	local t = b -- ствол
	local a = b * 0.8 -- колено и столбцы
	local out: Bricks = {
		box(-t * 0.75, t * 0.75, 0.05, a, -t * 0.75, t * 0.75, shade, { name = "Foot" }),
		box(-t / 2, t / 2, a, H * 0.42, -t / 2, t / 2, body, { name = "Trunk" }),
		box(-t / 2 - 0.12, -t / 2, a + 0.3, H * 0.38, -t * 0.2, t * 0.2, lit, { name = "Lit" }),
		box(-t * 0.45, t * 0.45, H * 0.42, H * 0.94, -t * 0.45, t * 0.45, body, { name = "Top" }),
	}
	local nTip = 1
	local function tip(x: number, y: number, z: number, half: number)
		table.insert(
			out,
			box(
				x - half - 0.12,
				x + half + 0.12,
				y,
				y + a * 0.75,
				z - half - 0.12,
				z + half + 0.12,
				tips[nTip],
				{ name = "Tip" }
			)
		)
		nTip = 3 - nTip
	end
	tip(0, H * 0.94, 0, t * 0.45)
	local yA = H * 0.36
	for i, sgn in { -1, 1 } do
		local zArm = sgn * (W / 2 - a / 2)
		local top = H * (if i == 1 then 0.8 else 0.72)
		-- колено от ствола к краю и столбец вверх
		table.insert(
			out,
			-- шире ствола, верха и светлой полосы (±t/2, ±0.45 t, t/2 + 0.12): боковые грани не совпадают (D36)
			box(-t / 2 - 0.25, t / 2 + 0.25, yA, yA + a, 0, zArm + sgn * a / 2, body, { name = "Arm" })
		)
		table.insert(out, box(-a * 0.4, a * 0.4, yA + a, top, zArm - a / 2, zArm + a / 2, body, { name = "Column" }))
		table.insert(
			out,
			box(
				-a * 0.4 - 0.12,
				-a * 0.4,
				yA + a + 0.3,
				top * 0.88,
				zArm - a * 0.2,
				zArm + a * 0.2,
				lit,
				{ name = "Lit" }
			)
		)
		tip(0, top, zArm, a * 0.4)
		-- внутренний столбик на колене
		local zIn = sgn * W * 0.2
		local topIn = H * (if i == 1 then 0.6 else 0.66)
		table.insert(
			out,
			box(-a * 0.34, a * 0.34, yA + a, topIn, zIn - a * 0.34, zIn + a * 0.34, body, { name = "Column" })
		)
		tip(0, topIn, zIn, a * 0.34)
	end
	fitToWall(out, ctx)
	return out
end

-- ── Пальчатый коралл ───────────────────────────────────────────────────────────────────────────────────────────────

-- 3–4 вертикальных «пальца» из кубов: низ оранжевый, верх жёлтый. p.height, p.width, p.colors: body, lit, shade, tip, tip2.
local function FingerCoral(r: any, p: any, ctx: any): Bricks
	local H, W = pick(r, p.height), pick(r, p.width)
	local c = p.colors
	local body, lit, shade = hex(c.body), hex(c.lit), hex(c.shade)
	local tips = { hex(c.tip), hex(c.tip2) }
	local n = r.int(3, 4)
	local gap = 0.35
	local f = (W - gap * (n - 1)) / n
	local out: Bricks = {
		box(-f * 0.85, f * 0.85, 0.05, 0.6, -W / 2 - 0.15, W / 2 + 0.15, shade, { name = "Foot" }),
	}
	local pattern = if n == 3 then { 0.78, 1, 0.66 } else { 0.7, 1, 0.84, 0.62 }
	for i = 1, n do
		local zc = -W / 2 + f / 2 + (i - 1) * (f + gap)
		local h = H * pattern[i]
		local xo = (if i % 2 == 0 then 0.35 else -0.25) -- пальцы чуть вразбежку по X
		local half = f / 2 + 0.03 * i
		local split = h * 0.62
		table.insert(out, box(xo - half, xo + half, 0.6, split, zc - f / 2, zc + f / 2, body, { name = "Finger" }))
		table.insert(
			out,
			box(xo - half - 0.12, xo - half, 1.0, split * 0.9, zc - f * 0.2, zc + f * 0.2, lit, { name = "Lit" })
		)
		table.insert(
			out,
			box(
				xo - half - 0.1,
				xo + half + 0.1,
				split,
				h,
				zc - f / 2 - 0.1,
				zc + f / 2 + 0.1,
				tips[1],
				{ name = "Tip" }
			)
		)
		table.insert(
			out,
			box(xo - half * 0.5, xo + half * 0.5, h, h + f * 0.4, zc - f * 0.3, zc + f * 0.3, tips[2], { name = "Cap" })
		)
	end
	fitToWall(out, ctx)
	return out
end

-- ── Плоский ступенчатый камень ─────────────────────────────────────────────────────────────────────────────────────

-- Плита из 2–3 ступеней, книзу шире; светлая крышка. p.width (вдоль), p.height, p.steps, p.colors: body, lit, shade.
local function FlatStone(r: any, p: any, ctx: any): Bricks
	local W, H = pick(r, p.width), pick(r, p.height)
	local c = p.colors
	local body, lit, shade = hex(c.body), hex(c.lit), hex(c.shade)
	local n = r.int(p.steps[1], p.steps[2])
	local D = W * 0.75
	local plinth, cap = 0.4, 0.35
	local out: Bricks = {
		box(-D / 2, D / 2, 0.05, plinth, -W / 2, W / 2, shade, { name = "Plinth" }),
	}
	local stepH = (H - plinth - cap) / n
	local y = plinth
	for i = 1, n do
		local shrink = i * 0.9 - 0.4
		local off = (if i % 2 == 0 then 0.25 else -0.2)
		table.insert(
			out,
			box(
				off - D / 2 + shrink,
				off + D / 2 - shrink,
				y,
				y + stepH,
				-W / 2 + shrink * 1.2,
				W / 2 - shrink * 1.2,
				body,
				{ name = "Step" }
			)
		)
		y += stepH
	end
	local shrink = n * 0.9 - 0.4 + 0.3
	local off = (if n % 2 == 0 then 0.25 else -0.2)
	table.insert(
		out,
		box(
			off - D / 2 + shrink,
			off + D / 2 - shrink,
			y,
			y + cap,
			-W / 2 + shrink * 1.2,
			W / 2 - shrink * 1.2,
			lit,
			{ name = "Top" }
		)
	)
	fitToWall(out, ctx)
	return out
end

-- ── Россыпь ракушек ────────────────────────────────────────────────────────────────────────────────────────────────

-- Плоская розовая плита с бирюзовыми, оранжевыми и белыми кубиками и бурым пятном под ней. p.width, p.colors:
-- plate, teal, orange, white, spot. Высота ≤ 1.
local function ShellMat(r: any, p: any, ctx: any): Bricks
	local W = pick(r, p.width)
	local c = p.colors
	local D = W * 0.7
	local plateTop = 0.6
	local out: Bricks = {
		box(
			-D / 2 - 0.5,
			D / 2 + 0.5,
			0,
			0.07, -- не 0.08: верх совпал бы с белой линией границы зоны 12 (D86, ракушки у конца зоны)
			-W / 2 - 0.5,
			W / 2 + 0.5,
			hex(c.spot),
			{ name = "Spot", collide = false }
		),
		box(-D / 2, D / 2, 0.04, plateTop, -W / 2, W / 2, hex(c.plate), { name = "Plate" }),
	}
	local colors = { c.teal, c.orange, c.white, c.teal, c.orange, c.white }
	local slots = {}
	for ix = 1, 2 do
		for iz = 1, 3 do
			table.insert(slots, { ix, iz })
		end
	end
	-- вразброс: порядок слотов по генератору (детерминированно по зерну растения)
	for i = #slots, 2, -1 do
		local j = r.int(1, i)
		slots[i], slots[j] = slots[j], slots[i]
	end
	local cellX, cellZ = (D - 1.2) / 2, (W - 1.2) / 3
	for i = 1, 5 do
		local s = slots[i]
		local size = 0.7 + 0.1 * ((i * 3) % 4) -- 0.7–1.0
		local cx = -D / 2 + 0.6 + (s[1] - 0.5) * cellX
		local cz = -W / 2 + 0.6 + (s[2] - 0.5) * cellZ
		table.insert(
			out,
			box(
				cx - size / 2,
				cx + size / 2,
				plateTop,
				plateTop + 0.4,
				cz - size / 2,
				cz + size / 2,
				hex(colors[i]),
				{ name = "Shell" }
			)
		)
	end
	fitToWall(out, ctx)
	return out
end

-- ── Пальма ─────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Ствол в поперечную полоску (тёмные кольца с шагом p.ring, светлая полоска к оси), крона — шапка и 4 + 4 свисающих
-- блочных листа, плоское пятно у основания. Крона не заходит в свободный пол и в стену: вынос по X ограничен.
-- p.height, p.crown = { ширина, высота }, p.trunk, p.ring, p.pad, p.colors: leaf, lit, shade, trunk, ring, trunkLit, pad.
local function Palm(r: any, p: any, ctx: any): Bricks
	local H, T = pick(r, p.height), pick(r, p.trunk)
	local cw, ch = pick(r, p.crown[1]), p.crown[2]
	local step = pick(r, p.ring)
	local pad = pick(r, p.pad)
	local c = p.colors
	local leaf, litC, shade = hex(c.leaf), hex(c.lit), hex(c.shade)
	local lo, hi = limits(ctx)
	local function cx(v: number): number -- вынос по X в допустимых пределах
		return if v < 0 then math.max(v, -lo) else math.min(v, hi)
	end
	local out: Bricks = {}
	local function add(
		x0: number,
		x1: number,
		y0: number,
		y1: number,
		z0: number,
		z1: number,
		color: Color3,
		name: string
	)
		x0, x1 = cx(x0), cx(x1)
		if x1 - x0 > 0.3 and z1 - z0 > 0.3 and y1 - y0 > 0.1 then
			table.insert(out, box(x0, x1, y0, y1, z0, z1, color, { name = name }))
		end
	end
	-- пятно у основания (плоское, в пределах стены и свободного пола), ствол от 0.05 над ним
	add(-pad / 2, pad / 2, 0, 0.1, -pad / 2, pad / 2, hex(c.pad), "Pad")
	local trunkTop = H - ch * 0.5 + 0.3
	add(-T / 2, T / 2, 0.05, trunkTop, -T / 2, T / 2, hex(c.trunk), "Trunk")
	local y = 0.6
	while y + step * 0.4 < trunkTop - 0.4 do
		add(-T / 2 - 0.1, T / 2 + 0.1, y, y + step * 0.4, -T / 2 - 0.1, T / 2 + 0.1, hex(c.ring), "Ring")
		y += step
	end
	table.insert(
		out,
		box(-T / 2 - 0.22, -T / 2 + 0.1, 0.3, trunkTop - 0.5, -T * 0.16, T * 0.16, hex(c.trunkLit), { name = "Lit" })
	)
	-- крона: шапка, 4 листа по осям и 4 угловых блока
	local cap = cw * 0.14
	add(-cap, cap, H - ch * 0.5, H, -cap, cap, litC, "Cap")
	local slabTop, slabH = H - 0.1 * ch, 0.3 * ch
	local slabW = cw * 0.09
	local dropW = slabW + 0.12
	local dropTop, dropBot = slabTop - slabH, H - ch
	for _, s in { -1, 1 } do
		-- вдоль стены (±Z)
		add(-slabW, slabW, slabTop - slabH, slabTop, s * (cap - 0.3), s * cw / 2, leaf, "Leaf")
		add(-dropW, dropW, dropBot, dropTop, s * (cw / 2 - 0.22 * cw), s * cw / 2, shade, "Drop")
		-- поперёк (±X), вынос ограничен
		local xEnd = cx(s * cw / 2)
		add(s * (cap - 0.3), xEnd, slabTop - slabH, slabTop, -slabW, slabW, leaf, "Leaf")
		add(xEnd - s * 0.22 * cw, xEnd, dropBot, dropTop, -dropW, dropW, shade, "Drop")
	end
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			local x0, x1 = sx * cw * 0.1, sx * cw * 0.27
			local z0, z1 = sz * cw * 0.1, sz * cw * 0.27
			add(
				math.min(x0, x1),
				math.max(x0, x1),
				H - 0.55 * ch,
				H - 0.2 * ch,
				math.min(z0, z1),
				math.max(z0, z1),
				leaf,
				"Corner"
			)
			add(
				math.min(x0, x1),
				math.max(x0, x1),
				H - ch * 0.85,
				H - 0.55 * ch,
				math.min(z0, z1),
				math.max(z0, z1),
				shade,
				"CornerDrop"
			)
		end
	end
	return out
end

return {
	Theme = {
		zone = 11,
		name = "Подземка III",
		video = "C13",
		k = 1.5,
		seed = 1111,
		-- 12.2 в × 1.5. Граница клеток поперёк в видео — на X +3.5 + 18.3 · n, не на ±cell/2 (SPEC §8-3)
		cell = 18.3,
		cellSeam = 3.5,
		-- светлая белее, тёмная бирюзовее (L почти равны); у камеры ADD5D6 / 80BEBF — калибровка по свету зоны
		floor = { "8DB8B9", "78B4B6" }, -- 2026-12-05: ×0.8, пол пересвечен (CCFFFF против 9ED4D4)
		free = 27,
		tiers = {
			{ face = 40, top = 40.4, layer = 3.0, detail = true, drips = "edge" }, -- грань 1 + плита A, кочек нет
			{ face = 72, top = 93, layer = 3.0, detail = true, drips = "edge" }, -- грань 2 (66–80), кромка B (86–100)
			{ face = 120, top = 170, layer = 3.0, drips = "edge" }, -- грань 3 — фон за ±92 (108–137 / 155–190)
		},
		wall = {
			bond = "bands",
			tones = { "676D2B", "4E541D", "3A3F11" }, -- светлый, средний, тёмный
			bands = {
				{ 0, 4.5, 3 },
				{ 4.5, 14.3, 2 },
				{ 14.3, 22.5, 3 },
				{ 22.5, 26.3, 2 },
				{ 26.3, 30.8, 1 },
				{ 30.8, 37.4, 2 },
			},
			depth = 1.5, -- блок ≈ 1 в
			plain = "4E541D",
		},
		holes = { size = { 1.5, 1.3 }, per100 = { 1.33, 2.18 }, color = "181D00" }, -- доля площади 2.0–2.7 %
		patches = { w = { 2.3, 4.5 }, h = { 1.5, 2.3 }, per100 = 0.44, color = "5E815F" }, -- мятные пятна ≈ 1 на 100 в²
		layer = {
			color = "5E815F",
			lit = "7A9B7C", -- тень 4A654A; сводка 5D7B5C / 6C8E6B
			drips = {
				edge = {
					len = { 0.75, 2.6, 3.75 },
					width = { 0.75, 2.4, 8.8 },
					gap = { 0.1, 2.1, 8 },
					quant = 0.75,
					cover = 0.62,
				},
			},
		},
		plantModels = {
			BranchCoral = BranchCoral,
			FingerCoral = FingerCoral,
			FlatStone = FlatStone,
			ShellMat = ShellMat,
			Palm = Palm,
		},
		plants = {
			-- у подножия, левая сторона — кораллы и камни, правая — пальмы и ракушки (так в видео)
			{
				model = "BranchCoral",
				at = "foot",
				x = { 34.4, 39.3 },
				z = { 14 },
				side = "left",
				p = {
					height = { 18.6, 19.4 },
					width = { 13.5, 20 },
					block = { 1.5, 3 },
					colors = { body = "7D2B7A", lit = "965899", shade = "711E6A", tip = "886298", tip2 = "936AA1" },
				},
			},
			{
				model = "FingerCoral",
				at = "foot",
				x = { 34.4, 39.3 },
				z = { 30 },
				side = "left",
				p = {
					height = { 13.5, 14.4 },
					width = { 12.8, 13.5 },
					colors = { body = "754800", lit = "955E03", shade = "5F3500", tip = "9B923B", tip2 = "A8A452" },
				},
			},
			{
				model = "FlatStone",
				at = "foot",
				x = { 30.5, 36 },
				z = { 4, 42 },
				side = "left",
				p = {
					width = { 8.4, 11 },
					height = { 2.3, 3 },
					steps = { 2, 3 },
					colors = { body = "5A24A6", lit = "9156D4", shade = "330788" },
				},
			},
			{
				model = "Palm", -- малая
				at = "foot",
				x = { 32.7, 35.3 },
				z = { 10 },
				side = "right",
				p = {
					height = { 11, 11.4 },
					crown = { { 11.4, 12.3 }, 3.3 },
					trunk = { 2.1, 3.0 },
					ring = { 1.35, 1.8 },
					pad = { 4, 9 },
					colors = {
						leaf = "03A509",
						lit = "18AA1E",
						shade = "007D07",
						trunk = "4B3F06",
						ring = "211100",
						trunkLit = "5E5520",
						pad = "688120",
					},
				},
			},
			{
				model = "Palm", -- большая, через 21–22
				at = "foot",
				x = { 32.7, 35.3 },
				z = { 31.5 },
				side = "right",
				p = {
					height = { 18.3, 18.9 },
					crown = { { 15, 15.6 }, 4.5 },
					trunk = { 2.1, 3.0 },
					ring = { 1.35, 1.8 },
					pad = { 4, 9 },
					colors = {
						leaf = "03A509",
						lit = "18AA1E",
						shade = "007D07",
						trunk = "4B3F06",
						ring = "211100",
						trunkLit = "5E5520",
						pad = "688120",
					},
				},
			},
			{
				model = "ShellMat",
				at = "foot",
				x = { 31, 36 },
				z = { 6, 44 },
				side = "right",
				p = {
					width = { 5, 8.4 },
					colors = { plate = "B0879C", teal = "62ABA6", orange = "955E03", white = "ECF5F7", spot = "9C9062" },
				},
			},
			-- на уступах
			{
				model = "BranchCoral",
				at = 1,
				x = { 44, 60 },
				z = { 8, 32 },
				side = "both",
				p = {
					height = { 15, 20 },
					width = { 14, 20 },
					block = { 1.5, 3 },
					colors = { body = "963D96", lit = "A474B4", shade = "7D2477", tip = "996EA9", tip2 = "AA7BBB" },
				},
			},
			{
				model = "Palm",
				at = 1,
				x = { 50, 60 },
				z = { 20 },
				zRight = { 38 },
				side = "both",
				p = {
					height = { 17, 22 },
					crown = { { 15, 15.6 }, 4.5 },
					trunk = { 2.1, 3.0 },
					ring = { 1.35, 1.8 },
					pad = { 4, 9 },
					colors = {
						leaf = "03A509",
						lit = "18AA1E",
						shade = "007D07",
						trunk = "4B3F06",
						ring = "211100",
						trunkLit = "5E5520",
						pad = "688120",
					},
				},
			},
			{
				model = "Palm",
				at = 2,
				x = { 78, 90 },
				z = { 34 },
				zRight = { 14 },
				side = "both",
				p = {
					height = { 17, 22 },
					crown = { { 15, 15.6 }, 4.5 },
					trunk = { 2.1, 3.0 },
					ring = { 1.35, 1.8 },
					pad = { 4, 9 },
					colors = {
						leaf = "03A509",
						lit = "18AA1E",
						shade = "007D07",
						trunk = "4B3F06",
						ring = "211100",
						trunkLit = "5E5520",
						pad = "688120",
					},
				},
			},
		},
		tail = {
			crowns = { "963D96", "03A509" }, -- кораллы и кроны пальм
			size = { 15, 25 },
			inset = { 6, 12 },
			at = { 1, 2, 3 },
			haze = "8CAE82", -- дальние кромки B на 240–390 н; к синему не уходят
		},
		camera = {
			x = 0,
			y = 16.2, -- 10.8 в; 15–16.5 по кадрам
			yaw = 0,
			pitch = 0, -- горизонт y 289–293 из 576 → +0.2°
			fov = 70,
			z = 14.5, -- малая пальма следующей копии зоны (z 58) — на 43.5 впереди, большая (79.5) — на 65
			zLong = 14.5,
			note = "f0472: по оси, вдоль трассы; сверка линий ev_overview_annotated_f0472.png (подножие r 0.40, кромки A −0.60, B −1.066, C −1.28)",
		},
	},
}
