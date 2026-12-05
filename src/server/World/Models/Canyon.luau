-- Каньон зоны 1–12 по видео владельца (docs/LEVELS_VIDEO_SPEC.md §0.5, §1–§4, §6; зоны 5–12 — CanyonZones/Zone<N>):
-- пол клеткой зоны в два тона (шов клеток — по cellSeam темы), стены ярусами по профилю темы (World/CanyonThemes) —
-- кладка рядами двух-трёх тонов с дырами-углублениями (вынутые блоки: в ряду просвет, за ним тёмная сердцевина; у
-- яруса lite — без дыр и накладок), полосы bands с волнистыми границами (wall.wave), накладки, бруски мха у подножия
-- (bars) и светлые кромки пластов, верхний слой с подтёками и кочками, торцы ярусов на границах зон (облицовка, слой и
-- подтёки по открытому краю, §6.3), плато последнего яруса до края острова (§6.7), трава у подножия (ступенчатый край
-- — grass.jag), растения (World/Models/CanyonPlants и theme.plantModels).
-- Две версии: меши стен (World/CanyonMeshes, когда их id заданы) с невидимыми брусками столкновений — или Part-версия
-- (сейчас): бруски ModelBuilder в бюджете CanyonThemes.Build.PartBudget. Дальние ярусы (без detail) — один брусок
-- среднего тона.
-- Хвост длинной зоны (D83 п.10, Tail / BuildTail): за концом каньон не обрывается — TailCopies копий зоны без
-- столкновений и теней, дальше до TailFar — силуэт: бруски ярусов среднего тона, слой, плита пола, шары-кроны,
-- перемычка в конце (в дымке зоны) и за ней купол-холм (tail.dome). Всё без столкновений, запросов, касаний и теней.
-- Generate — чистая функция (её же проверяет scripts/lune/check_canyon.luau): свой генератор случайных чисел, поэтому в
-- Roblox и Lune одинаковые стены. Совпадающих граней нет (D36): накладки и подтёки выступают перед гранью, детали
-- стоят встык. Координаты темы: X — от оси (обе стороны), высоты — от верха пола зоны, z — от входа в зону вглубь.
-- Зависит от World/CanyonThemes, World/CanyonMeshes, World/MapLayout, World/ModelBuilder, World/Models/CanyonPlants.

local ServerScriptService = game:GetService("ServerScriptService")

local World = ServerScriptService.Server.World
local CanyonMeshes = require(World.CanyonMeshes)
local CanyonThemes = require(World.CanyonThemes)
local MapLayout = require(World.MapLayout)
local ModelBuilder = require(World.ModelBuilder)
local CanyonPlants = require(World.Models.CanyonPlants)

local B = ModelBuilder.Brick
local K = CanyonThemes.Build
local DEEP = "LegoSquaresDeep" -- стены и уступы — как обрывы (§0.4)
local SLAB = 0.4 -- толщина клетки пола (как у WorldBuilder)
local EPS = 1e-6

local Canyon = {}

export type Segment = { x0: number, x1: number, top: number }

export type Options = {
	start: number, -- мировая z входа в зону
	floorY: number, -- верх пола зоны
	low: number?, -- низ стен (мировая y), иначе floorY − 2.2
	outer: number, -- X края острова: до него плато последнего яруса
	originX: number?, -- сдвиг по X (длинная зона вне карты)
	length: number?, -- длина куска (MapLayout.ZoneSegment; зона карты D88 — MapLayout.ZoneSegments кусков)
	variant: number?, -- D88: номер куска в зоне (0…2) — свои случайные числа; у нечётного растения с другой стороны
	meshPiece: number?, -- D88 п.2: кусок карты (0…2) — его меши CanyonMeshes.Pieces собраны ровно для этих опций
	prev: { Segment }?, -- профиль соседа у входа (сторона безопасной зоны)
	next: { Segment }?, -- профиль соседа у выхода
	plants: boolean?, -- false — без растений
	ghost: boolean?, -- хвост: без брусков столкновений, всё без столкновений, запросов, касаний и теней
}

-- Хвост: copies копий зоны у конца, far — длина хвоста от opts.start (конец дальнего силуэта).
export type Tail = { copies: number, far: number }

export type Hole = { side: number, tier: number, face: number, l0: number, l1: number, y0: number, y1: number }

export type Placement = { model: string, cframe: CFrame, p: { [string]: any }, bricks: { ModelBuilder.Brick } }

export type Result = {
	theme: CanyonThemes.Theme,
	groups: { [string]: { ModelBuilder.Brick } },
	collide: { ModelBuilder.Brick },
	plants: { Placement },
	holes: { Hole },
	faces: { { side: number, tier: number, face: number, area: number, per100: { number } } },
	count: number,
}

-- ── Случайные числа: свои, одинаковые в Roblox и Lune ───────────────────────────────────────────────────────────────

export type Rng = {
	next: () -> number,
	range: (number, number) -> number,
	int: (number, number) -> number,
}

function Canyon.Rng(seed: number): Rng
	local state = seed % 2147483646 + 1
	local r = {} :: any
	function r.next(): number
		state = (state * 48271) % 2147483647
		return state / 2147483647
	end
	function r.range(a: number, b: number): number
		return a + (b - a) * r.next()
	end
	function r.int(a: number, b: number): number
		return math.min(b, a + math.floor(r.next() * (b - a + 1)))
	end
	return r :: Rng
end

-- Треугольное распределение { мин, мода, макс } (или { мин, макс } — мода посередине).
local function tri(r: Rng, range: { number }): number
	local lo, hi = range[1], range[#range]
	if hi - lo < EPS then
		return lo
	end
	local mode = if #range >= 3 then range[2] else (lo + hi) / 2
	local u, c = r.next(), (mode - lo) / (hi - lo)
	if u < c then
		return lo + math.sqrt(u * (hi - lo) * (mode - lo))
	end
	return hi - math.sqrt((1 - u) * (hi - lo) * (hi - mode))
end

-- Отражение CFrame через плоскость x = ox (у брусков и клиньев форма симметрична по своей X — отражение точное).
local function mirrorX(cf: CFrame, ox: number): CFrame
	local x, y, z, r00, r01, r02, r10, r11, r12, r20, r21, r22 = cf:GetComponents()
	return CFrame.new(2 * ox - x, y, z, r00, -r01, -r02, -r10, r11, r12, -r20, r21, r22)
end

local function snap(v: number, step: number): number
	return math.max(step, math.round(v / step) * step)
end

local function hex(h: string): Color3
	return Color3.fromHex(h)
end

-- Средний тон по долям (дальние ярусы и облицовка торцов).
local function mean(tones: { string }, shares: { number }?): Color3
	local r, g, b, total = 0, 0, 0, 0
	for i, h in tones do
		local w = if shares then shares[i] else 1
		local c = hex(h)
		r += c.R * w
		g += c.G * w
		b += c.B * w
		total += w
	end
	return Color3.new(r / total, g / total, b / total)
end

local function box(
	x0: number,
	x1: number,
	y0: number,
	y1: number,
	z0: number,
	z1: number,
	color: Color3,
	extra: { [string]: any }?
): ModelBuilder.Brick
	local ax, bx = math.min(x0, x1), math.max(x0, x1)
	local ay, by = math.min(y0, y1), math.max(y0, y1)
	local az, bz = math.min(z0, z1), math.max(z0, z1)
	return B(
		Vector3.new(bx - ax, by - ay, bz - az),
		Vector3.new((ax + bx) / 2, (ay + by) / 2, (az + bz) / 2),
		color,
		extra
	)
end

-- ── Профиль ─────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Верх ярусов зоны по X (над полом зоны): соседям — чтобы закрыть открытые торцы. Ярус начинается на Overhang перед
-- гранью: там его слой, подтёки и накладки (торец соседа не должен в них заходить).
function Canyon.Profile(index: number, outer: number): { Segment }
	local theme = assert(CanyonThemes.Of(index), "Canyon: нет темы зоны " .. index)
	local out: { Segment } = {}
	for i, t in theme.tiers do
		local nxt = theme.tiers[i + 1]
		table.insert(out, { x0 = t.face - K.Overhang, x1 = if nxt then nxt.face else outer, top = t.top })
	end
	return out
end

-- Верх соседа в точке x: наибольший из участков, что её накрывают.
local function topAt(profile: { Segment }, x: number): number
	local top = 0
	for _, s in profile do
		if x >= s.x0 - EPS and x <= s.x1 + EPS then
			top = math.max(top, s.top)
		end
	end
	return top
end

-- Участки [a, b] от x0 до x1, где сосед ниже top: { a, b, верх соседа }.
local function exposed(x0: number, x1: number, top: number, neighbor: { Segment }?): { { number } }
	local out = {}
	if not neighbor then
		return out
	end
	local cuts = { x0, x1 }
	for _, s in neighbor do
		for _, x in { s.x0, s.x1 } do
			if x > x0 + EPS and x < x1 - EPS then
				table.insert(cuts, x)
			end
		end
	end
	table.sort(cuts)
	for i = 1, #cuts - 1 do
		local a, b = cuts[i], cuts[i + 1]
		if b - a > 0.05 then
			local n = topAt(neighbor, (a + b) / 2)
			if top - n > 0.05 then
				local last = out[#out]
				if last and math.abs(last[2] - a) < EPS and math.abs(last[3] - n) < EPS then
					last[2] = b
				else
					table.insert(out, { a, b, n })
				end
			end
		end
	end
	return out
end

-- ── Подтёки ─────────────────────────────────────────────────────────────────────────────────────────────────────────

export type Drip = { a: number, b: number, len: number }

-- Подтёки вдоль кромки от a до b по статистике стиля; ширины и длины кратны шагу, промежутки подгоняются под долю
-- покрытия cover (по всей длине кромки span). maxLen — предел длины (торцы ниже соседа).
function Canyon.Drips(
	seed: number,
	style: CanyonThemes.DripStyle,
	a: number,
	b: number,
	span: number,
	maxLen: number?
): { Drip }
	local q = style.quant
	local best, bestErr = {}, math.huge
	local scale = 1
	for attempt = 1, 16 do
		local r = Canyon.Rng(seed * 31 + attempt)
		local out: { Drip } = {}
		local z = a + snap(r.range(0, style.gap[2] * scale), q) - q
		local i = 0
		local covered = 0
		while true do
			local w = math.clamp(snap(tri(r, style.width), q), style.width[1] - EPS, style.width[#style.width] + q)
			if z + w > b + EPS then
				break
			end
			local lenRange = style.len
			if style.alternate then
				lenRange = if i % 2 == 0
					then { style.len[1], style.len[2] }
					else { style.len[2], style.len[#style.len] }
			end
			local len = snap(tri(r, lenRange), q)
			if maxLen then
				len = math.min(len, maxLen)
			end
			if len >= q - EPS then
				local steps = style.steps or 0
				if w >= 2 * q - EPS and r.next() < steps then
					-- ступенька: два столбика разной длины
					local m = math.clamp(z + snap(r.range(q, w - q), q), z + q, math.max(z + q, z + w - q))
					local len2 = math.max(q, len + (if r.next() < 0.5 then -q else q))
					if maxLen then
						len2 = math.min(len2, maxLen)
					end
					table.insert(out, { a = z, b = m, len = len })
					table.insert(out, { a = m, b = z + w, len = len2 })
				else
					table.insert(out, { a = z, b = z + w, len = len })
				end
				covered += w
			end
			z += w + math.max(style.gap[1], snap(tri(r, style.gap) * scale, q))
			i += 1
		end
		local cover = covered / span
		local err = math.abs(cover - style.cover)
		if err < bestErr then
			best, bestErr = out, err
		end
		if err < 0.025 or cover <= 0 then
			break
		end
		scale *= math.clamp(cover / style.cover, 0.6, 1.6)
	end
	return best
end

-- ── Кладка ──────────────────────────────────────────────────────────────────────────────────────────────────────────

type Row = { y0: number, y1: number, segs: { { number } } } -- сегменты { от, до, тон }

local function pickTone(r: Rng, shares: { number }): number
	local u, acc = r.next(), 0
	for i, share in shares do
		acc += share
		if u <= acc then
			return i
		end
	end
	return #shares
end

-- Границы рядов: первый — от from (скрытая часть за слоем ниже) до base + h, дальше через h, последний до top.
local function rowBounds(from: number, base: number, top: number, h: number): { number }
	local ys = { from }
	local y = base + h
	while y < top - 0.25 do
		table.insert(ys, y)
		y += h
	end
	table.insert(ys, top)
	return ys
end

local function makeRows(
	r: Rng,
	wall: any,
	tierIndex: number,
	from: number,
	base: number,
	top: number,
	L: number
): { Row }
	local rows: { Row } = {}
	if wall.bond == "bands" then
		for _, band in wall.bands do
			local y0, y1 = base + band[1], base + band[2]
			if #rows == 0 then
				y0 = math.min(y0, from)
			end
			y0 = math.max(y0, from)
			y1 = math.min(y1, top)
			if y1 - y0 > 0.05 then
				table.insert(rows, { y0 = y0, y1 = y1, segs = { { 0, L, band[3] } } })
			end
		end
		local last = rows[#rows]
		if last and last.y1 < top - EPS then
			last.y1 = top
		end
		return rows
	end
	local ys = rowBounds(from, base, top, wall.row)
	for k = 1, #ys - 1 do
		local row: Row = { y0 = ys[k], y1 = ys[k + 1], segs = {} }
		if wall.bond == "full" then
			local tone = if tierIndex == 1 and k == 1 and wall.bottom then 0 else ((k - 1) % #wall.cycle) + 1
			row.segs = { { 0, L, tone } }
		else
			local l, first = 0, true
			while l < L - EPS do
				local group = wall.len[r.int(1, #wall.len)]
				local len = snap(r.range(group[1], group[#group]), wall.quant)
				if first then
					len = snap(len * r.next(), wall.quant)
					first = false
				end
				local l1 = math.min(L, l + len)
				if L - l1 < wall.quant * 0.5 then
					l1 = L
				end
				local tone = pickTone(r, wall.shares)
				local last = row.segs[#row.segs]
				if last and last[3] == tone then
					last[2] = l1
				else
					table.insert(row.segs, { l, l1, tone })
				end
				l = l1
			end
		end
		table.insert(rows, row)
	end
	return rows
end

local function overlaps(a: { number }, b: { number }, pad: number): boolean
	return a[1] < b[2] + pad and b[1] < a[2] + pad and a[3] < b[4] + pad and b[3] < a[4] + pad
end

-- Прямоугольник [a, b] × [y0, y1] (длина × высота) без прямоугольников rects ({ l0, l1, y0, y1 }; по длине — с зазором
-- 0.1, по высоте — встык): куски { l0, l1, y0, y1 }; соседние полосы с одинаковыми просветами по высоте слиты.
local function carve(a: number, b: number, y0: number, y1: number, rects: { { number } }): { { number } }
	local hits = {}
	for _, rc in rects do
		if rc[1] - 0.1 < b and rc[2] + 0.1 > a and rc[3] < y1 - EPS and rc[4] > y0 + EPS then
			table.insert(hits, rc)
		end
	end
	if #hits == 0 then
		return { { a, b, y0, y1 } }
	end
	local cuts = { a, b }
	for _, rc in hits do
		for _, z in { rc[1] - 0.1, rc[2] + 0.1 } do
			if z > a + EPS and z < b - EPS then
				table.insert(cuts, z)
			end
		end
	end
	table.sort(cuts)
	local out: { { number } } = {}
	local open: { [string]: { number } } = {}
	for k = 1, #cuts - 1 do
		local c0, c1 = cuts[k], cuts[k + 1]
		local nextOpen: { [string]: { number } } = {}
		if c1 - c0 > EPS then
			local mid = (c0 + c1) / 2
			local spans = { { y0, y1 } }
			for _, rc in hits do
				if mid > rc[1] - 0.1 and mid < rc[2] + 0.1 then
					local rest = {}
					for _, sp in spans do
						if rc[4] <= sp[1] or rc[3] >= sp[2] then
							table.insert(rest, sp)
						else
							if rc[3] - sp[1] > 0.05 then
								table.insert(rest, { sp[1], rc[3] })
							end
							if sp[2] - rc[4] > 0.05 then
								table.insert(rest, { rc[4], sp[2] })
							end
						end
					end
					spans = rest
				end
			end
			for _, sp in spans do
				local key = sp[1] .. ":" .. sp[2]
				local piece = open[key]
				if piece then
					piece[2] = c1
				else
					piece = { c0, c1, sp[1], sp[2] }
					table.insert(out, piece)
				end
				nextOpen[key] = piece
			end
		end
		open = nextOpen
	end
	local kept = {}
	for _, piece in out do
		if piece[2] - piece[1] > 0.1 then
			table.insert(kept, piece)
		end
	end
	return kept
end

-- ── Сборка зоны ─────────────────────────────────────────────────────────────────────────────────────────────────────

function Canyon.Generate(index: number, opts: Options): Result
	local theme = assert(CanyonThemes.Of(index), "Canyon: нет темы зоны " .. index)
	local L = opts.length or MapLayout.ZoneSegment
	local ox, fy, start = opts.originX or 0, opts.floorY, opts.start
	-- D88: у каждого куска зоны свои случайные числа стен; растения нечётного куска — с другой стороны (side — сторона по
	-- теме, геометрия — у настоящей стороны). Зеркала вдоль трассы нет: растение у конца куска встало бы рядом со
	-- своей копией в начале следующего.
	local variant = opts.variant or 0
	local seed0 = theme.seed + variant * 104729
	local function themeSide(s: number): number
		return if variant % 2 == 1 then -s else s
	end
	local low = (opts.low or (fy - 2.2)) - fy
	local outer = opts.outer
	local wall, holeCfg, patchCfg, layerCfg = theme.wall, theme.holes, theme.patches, theme.layer
	local deep = wall.variant or DEEP -- D85: у зоны 2 стены с мелкими пупырышками (исключение из D36)
	local tiers = theme.tiers
	local OH, M = K.Overhang, K.Margin

	local tones: { [number]: Color3 } = {}
	for i, h in wall.tones do
		tones[i] = hex(h)
	end
	local cycle: { [number]: Color3 } = {}
	for i, h in wall.cycle or {} do
		cycle[i] = hex(h)
	end
	if wall.bottom then
		cycle[0] = hex(wall.bottom)
	end
	local plain = if wall.plain then hex(wall.plain) else mean(wall.tones, wall.shares)
	local holeColor, layerColor = hex(holeCfg.color), hex(layerCfg.color)
	local patchColor = hex(patchCfg.color)

	local result: Result = {
		theme = theme,
		groups = { Floor = {}, Walls = {}, Layer = {}, Overlays = {}, Grass = {} },
		collide = {},
		plants = {},
		holes = {},
		faces = {},
		count = 0,
	}
	local G = result.groups

	-- локальные (от оси и от входа) → мировые
	local function put(
		list: { ModelBuilder.Brick },
		s: number,
		u0: number,
		u1: number,
		y0: number,
		y1: number,
		l0: number,
		l1: number,
		color: Color3,
		extra: { [string]: any }?
	)
		table.insert(list, box(ox + s * u0, ox + s * u1, fy + y0, fy + y1, start - l0, start - l1, color, extra))
	end

	-- Пол: клетка зоны, центральный столбец на оси, крайние неполные; ряды от входа; у входа на оси — тон 1.
	-- У темы с cellSeam — швы на cellSeam + n · cell, тон 1 у входа — у клетки, в которой ось.
	-- Рельеф — квадраты без шашки 4 × 4 (K.FloorVariant, D82 п.4): мелкой клетки внутри клетки зоны нет.
	do
		local c, half = theme.cell, MapLayout.TrackHalf
		local edges = { -half }
		local center: number
		local seam = theme.cellSeam
		if seam then
			local x = seam - math.floor((seam + half) / c) * c
			while x < half - 1e-3 do
				if x > -half + 1e-3 then
					table.insert(edges, x)
				end
				x += c
			end
			table.insert(edges, half)
			center = 1
			for ci = 1, #edges - 1 do
				if edges[ci] <= 0 and edges[ci + 1] > 0 then
					center = ci
				end
			end
		else
			local pos = {}
			local x = c / 2
			while x < half - 1e-3 do
				table.insert(pos, x)
				x += c
			end
			for i = #pos, 1, -1 do
				table.insert(edges, -pos[i])
			end
			for _, p in pos do
				table.insert(edges, p)
			end
			table.insert(edges, half)
			center = #pos + 1
		end
		local floor1, floor2 = hex(theme.floor[1]), hex(theme.floor[2])
		local row, l = 0, 0
		while l < L - 1e-3 do
			local l1 = math.min(L, l + c)
			for ci = 1, #edges - 1 do
				local col = math.abs(ci - center)
				local color = if (row + col) % 2 == 0 then floor1 else floor2
				table.insert(
					G.Floor,
					box(
						ox + edges[ci],
						ox + edges[ci + 1],
						fy - SLAB,
						fy,
						start - l,
						start - l1,
						color,
						{ name = "Cell", variant = K.FloorVariant }
					)
				)
			end
			l = l1
			row += 1
		end
	end

	local dripMaxOf = function(t: CanyonThemes.Tier): number
		local style = t.drips and layerCfg.drips[t.drips]
		return if style then style.len[#style.len] else 0
	end

	for _, s in { -1, 1 } do
		local r = Canyon.Rng(seed0 * 10 + (if s > 0 then 2 else 1))
		for i, t in tiers do
			local nxt, prevT = tiers[i + 1], tiers[i - 1]
			local x1 = if nxt then nxt.face else outer
			local d = if t.detail then wall.depth else 0
			local dNext = if nxt and nxt.detail then wall.depth else 0
			local yTop = t.top - t.layer
			local base = if prevT then prevT.top else 0
			local from = if prevT then prevT.top - prevT.layer else low
			-- кладка rows/strata: блоки не главного тона выступают перед гранью на ToneOut (подтёки — перед ними)
			local layered = t.detail and wall.bond ~= "bands" and wall.bond ~= "full"
			local style = t.drips and layerCfg.drips[t.drips]
			local dripList: { Drip } = {}
			if style and t.layer > 0 then
				local seed = seed0 * 1000 + i * 10 + (if s > 0 then 1 else 0)
				dripList = Canyon.Drips(seed, style, M, L - M, L, yTop - base - 0.2)
			end

			-- сердцевина: у яруса с кладкой — цвета дыр (видна в углублениях), у дальнего и у кладки без дыр (lite) —
			-- средний тон
			put(
				G.Walls,
				s,
				t.face + d,
				x1 + dNext,
				low,
				yTop,
				0,
				L,
				if t.detail and not t.lite then holeColor else plain,
				{ variant = deep, name = "Core" }
			)
			table.insert(
				result.collide,
				box(
					ox + s * t.face,
					ox + s * x1,
					fy + low,
					fy + t.top,
					start,
					start - L,
					plain,
					{ name = "Collide", transparency = 1, shadow = false }
				)
			)

			-- светлые кромки пластов (зона 2): накладки во всю длину, под ними — подтёки стиля edgeDrips (§2.4) до
			-- кромки ниже; за подтёком кромки яруса (он перед ними) их не ставим
			local reserved: { { number } } = {}
			if wall.edgeBands then
				local hb = wall.edgeBand or 0.8
				local bandStyle = wall.edgeDrips and layerCfg.drips[wall.edgeDrips]
				local floorOf = base + 0.2 -- подтёк кромки не ниже: низ яруса или верх кромки под ней
				for bi, e in wall.edgeBands do
					if e - hb / 2 >= base + 0.2 and e + hb / 2 <= yTop - 0.2 then
						local yb = e - hb / 2
						put(G.Overlays, s, t.face - K.PatchOut, t.face, yb, e + hb / 2, 0, L, layerColor, {
							name = "Band",
						})
						table.insert(reserved, { 0, L, yb, e + hb / 2 })
						if bandStyle and yb - floorOf >= bandStyle.len[1] / 2 then
							local seed = seed0 * 3001 + i * 37 + bi * 7 + (if s > 0 then 1 else 0)
							for _, drip in Canyon.Drips(seed, bandStyle, M, L - M, L, yb - floorOf) do
								local rect = { drip.a, drip.b, yb - drip.len, yb }
								local free = true
								for _, front in dripList do
									if overlaps(rect, { front.a, front.b, yTop - front.len, yTop }, 0.1) then
										free = false
									end
								end
								if free then
									put(
										G.Overlays,
										s,
										t.face - K.PatchOut,
										t.face,
										rect[3],
										rect[4],
										rect[1],
										rect[2],
										layerColor,
										{
											name = "BandDrip",
										}
									)
									table.insert(reserved, rect)
								end
							end
						end
						floorOf = e + hb / 2 + 0.2
					end
				end
			end

			if t.detail then
				local area = L * (yTop - base)
				-- накладки (кучки блоков цвета слоя, песочные блоки, мох «Т»): ниже подтёков
				local n = if patchCfg.perSide then patchCfg.perSide else math.round((patchCfg.per100 or 0) / 100 * area)
				if (patchCfg.tiers and not table.find(patchCfg.tiers, i)) or t.lite then
					n = 0
				end
				local yMax = yTop - dripMaxOf(t) - 0.6
				-- band: накладки только в полосе этой высоты под подтёками (зона 5: ниже стена чистая)
				local yMin = if patchCfg.band then math.max(base, yMax - patchCfg.band) else base
				local placed, tries = 0, 0
				while placed < n and tries < n * 40 + 40 do
					tries += 1
					local w = snap(r.range(patchCfg.w[1], patchCfg.w[2]), 0.1)
					local h = snap(r.range(patchCfg.h[1], patchCfg.h[2]), 0.1)
					local tee = patchCfg.tee and r.next() < patchCfg.tee
					local stub = if tee then 0.7 else 0
					local y0 = snap(r.range(yMin + 0.4 + stub, yMax - h - stub), 0.1)
					local l0 = snap(r.range(M + 0.5, L - M - 0.5 - w), 0.1)
					local rect = { l0, l0 + w, y0 - stub, y0 + h + stub }
					local free = y0 - stub >= yMin + 0.3 and y0 + h + stub <= yMax
					for _, other in reserved do
						if overlaps(rect, other, 0.5) then
							free = false
						end
					end
					if free then
						put(
							G.Overlays,
							s,
							t.face - K.PatchOut,
							t.face,
							y0,
							y0 + h,
							l0,
							l0 + w,
							patchColor,
							{ name = "Patch" }
						)
						if tee then
							-- выступ 1.3 × 0.7 сверху или снизу полосы
							local sl0 = l0 + snap(r.range(0, w - 1.3), 0.1)
							local below = r.next() < 0.5
							local sy0 = if below then y0 - 0.7 else y0 + h
							put(
								G.Overlays,
								s,
								t.face - K.PatchOut,
								t.face,
								sy0,
								sy0 + 0.7,
								sl0,
								sl0 + 1.3,
								patchColor,
								{
									name = "Patch",
								}
							)
						end
						table.insert(reserved, rect)
						placed += 1
					end
				end

				-- бруски мха у подножия (зона 10): на грани яруса 1 ниже подтёков; в reserved — дыры и кладка их обходят
				local bars = theme.bars
				if bars and i == 1 and not t.lite then
					local rb = Canyon.Rng(seed0 * 523 + (if s > 0 then 2 else 1))
					local barColor = hex(bars.color)
					local done, tried = 0, 0
					while done < bars.perSide and tried < 80 do
						tried += 1
						local h = snap(rb.range(bars.h[1], bars.h[#bars.h]), 0.1)
						local y0 = snap(rb.range(bars.base[1], bars.base[#bars.base]), 0.1)
						local l0 = snap(rb.range(M + 0.5, L - M - 0.5 - bars.w), 0.1)
						local rect = { l0, l0 + bars.w, y0, y0 + h }
						local free = y0 >= base + 0.3 and y0 + h <= yMax
						for _, other in reserved do
							if overlaps(rect, other, 0.5) then
								free = false
							end
						end
						if free then
							put(G.Overlays, s, t.face - K.PatchOut, t.face, y0, y0 + h, l0, l0 + bars.w, barColor, {
								name = "Bar",
							})
							table.insert(reserved, rect)
							done += 1
						end
					end
				end

				-- ряды кладки и дыры-углубления (у lite — без дыр)
				local rows = makeRows(r, wall, i, from, base, yTop, L)
				local target = if t.lite
					then 0
					else math.round((holeCfg.per100[1] + holeCfg.per100[2]) / 2 / 100 * area)
				local holes: { { number } } = {} -- { l0, l1, y0, y1, ряд }
				tries = 0
				while #holes < target and tries < target * 60 + 60 do
					tries += 1
					local w, h = holeCfg.size[1], holeCfg.size[2]
					if holeCfg.alt and r.next() < holeCfg.alt[3] then
						w, h = holeCfg.alt[1], holeCfg.alt[2]
					end
					if holeCfg.wRange then
						w = snap(r.range(holeCfg.wRange[1], holeCfg.wRange[2]), 0.1)
					end
					if holeCfg.hRange then
						h = snap(r.range(holeCfg.hRange[1], holeCfg.hRange[2]), 0.1)
					end
					local k = r.int(1, #rows)
					local row = rows[k]
					local lo = math.max(row.y0, base)
					local room = row.y1 - lo
					if room >= h - 1e-3 then
						local y0 = lo + snap(r.next() * (room - h), 0.1) - 0.1
						y0 = math.clamp(y0, lo, row.y1 - h)
						if y0 - row.y0 < 0.12 and row.y0 >= base - EPS then
							y0 = row.y0
						end
						local y1 = y0 + h
						if row.y1 - y1 < 0.12 then
							y1 = row.y1
						end
						local l0 = snap(r.range(M + 0.3, L - M - 0.3 - w), 0.01)
						local rect = { l0, l0 + w, y0, y1 }
						local free = true
						for _, other in holes do
							-- в одном ряду дыры не делят длину: иначе кладка над и под ними перекрылась бы
							local sameRow = other[5] == k and other[1] < rect[2] + 0.3 and rect[1] < other[2] + 0.3
							if sameRow or overlaps(rect, other, 0.4) then
								free = false
							end
						end
						for _, other in reserved do
							if overlaps(rect, other, 0.3) then
								free = false
							end
						end
						-- за подтёком дыру не видно
						for _, drip in dripList do
							if overlaps(rect, { drip.a, drip.b, yTop - drip.len, yTop }, 0.3) then
								free = false
							end
						end
						if free then
							table.insert(holes, { l0, l0 + w, y0, y1, k })
						end
					end
				end
				if not t.lite then
					table.insert(result.faces, {
						side = s,
						tier = i,
						face = t.face,
						area = area,
						per100 = holeCfg.per100,
					})
				end
				for _, hole in holes do
					table.insert(result.holes, {
						side = s,
						tier = i,
						face = t.face,
						l0 = hole[1],
						l1 = hole[2],
						y0 = hole[3],
						y1 = hole[4],
					})
				end

				-- Ряды: у кладки rows/strata — полоса главного тона во весь ряд (с просветами дыр), блоки других тонов
				-- выступают перед ней на ToneOut (вырезаны у дыр и накладок); у bands/full ряд — один тон.
				local function toneOf(segTone: number): Color3
					if wall.bond == "full" then
						return cycle[segTone]
					end
					return tones[segTone]
				end
				-- [a, b] без промежутков gaps ({ l0, l1 }, по возрастанию)
				local function pieces(a: number, b: number, gaps: { { number } }): { { number } }
					local out = {}
					for _, gap in gaps do
						if gap[2] > a and gap[1] < b then
							if gap[1] - a > 0.1 then
								table.insert(out, { a, gap[1] })
							end
							a = math.max(a, gap[2])
						end
					end
					if b - a > 0.1 then
						table.insert(out, { a, b })
					end
					return out
				end
				for k, row in rows do
					local cuts = {}
					for _, hole in holes do
						if hole[5] == k then
							table.insert(cuts, { hole[1], hole[2], hole[3], hole[4] })
						end
					end
					table.sort(cuts, function(p, q)
						return p[1] < q[1]
					end)
					local function skin(a: number, b: number, color: Color3)
						put(
							G.Walls,
							s,
							t.face,
							t.face + d,
							row.y0,
							row.y1,
							a,
							b,
							color,
							{ variant = deep, name = "Skin" }
						)
					end
					-- главный тон ряда — тот, что занимает в нём больше длины
					local main = if layered then 1 else 0
					if layered then
						local byTone: { [number]: number } = {}
						for _, seg in row.segs do
							byTone[seg[3]] = (byTone[seg[3]] or 0) + seg[2] - seg[1]
						end
						for tone, len in byTone do
							if len > (byTone[main] or 0) then
								main = tone
							end
						end
						for _, pc in pieces(0, L, cuts) do
							skin(pc[1], pc[2], tones[main])
						end
						-- накладки, кромки и их подтёки лежат на полосе главного тона: выступающие блоки вырезаны только
						-- там, где они есть (по длине — с зазором 0.1, по высоте — встык), выше и ниже блок остаётся
						for _, seg in row.segs do
							if seg[3] ~= main then
								for _, pc in pieces(seg[1], seg[2], cuts) do
									-- ниже base ряд закрыт слоем нижнего яруса: там не выступает
									for _, bx in carve(pc[1], pc[2], math.max(row.y0, base), row.y1, reserved) do
										put(
											G.Walls,
											s,
											t.face - K.ToneOut,
											t.face,
											bx[3],
											bx[4],
											bx[1],
											bx[2],
											tones[seg[3]],
											{
												variant = deep,
												name = "Tone",
											}
										)
									end
								end
							end
						end
					else
						for _, seg in row.segs do
							for _, pc in pieces(seg[1], seg[2], cuts) do
								skin(pc[1], pc[2], toneOf(seg[3]))
							end
						end
					end
					-- над и под дырой — кладка того же тона (у выступающего тона — и перед гранью)
					for _, hole in cuts do
						local mid, tone = (hole[1] + hole[2]) / 2, if layered then main else 1
						for _, seg in row.segs do
							if mid >= seg[1] and mid <= seg[2] then
								tone = seg[3]
							end
						end
						local u0 = if layered and tone ~= main then t.face - K.ToneOut else t.face
						local color = toneOf(tone)
						-- под дырой: ниже base — вровень с гранью (там слой нижнего яруса), выше — как блок ряда
						local split = math.clamp(base, row.y0, hole[3])
						if split - row.y0 > 0.01 then
							put(G.Walls, s, t.face, t.face + d, row.y0, split, hole[1], hole[2], color, {
								variant = deep,
								name = "Fill",
							})
						end
						if hole[3] - split > 0.01 then
							put(G.Walls, s, u0, t.face + d, split, hole[3], hole[1], hole[2], color, {
								variant = deep,
								name = "Fill",
							})
						end
						if row.y1 - hole[4] > 0.01 then
							put(G.Walls, s, u0, t.face + d, hole[4], row.y1, hole[1], hole[2], color, {
								variant = deep,
								name = "Fill",
							})
						end
					end
				end

				-- волнистые границы полос (bands, зона 7): по длине ступенями wave.len граница сдвинута на ±amp (шаг
				-- amp / 2) — брусок тона соседней полосы перед гранью на ToneOut; дыры, накладки и подтёки он обходит
				-- (по длине с зазором 0.1, по высоте встык)
				local wave = wall.wave
				if wave and wall.bond == "bands" then
					local rw = Canyon.Rng(seed0 * 613 + i * 17 + (if s > 0 then 2 else 1))
					local block: { { number } } = table.clone(reserved)
					for _, hole in holes do
						table.insert(block, { hole[1], hole[2], hole[3], hole[4] })
					end
					for _, drip in dripList do
						table.insert(block, { drip.a, drip.b, yTop - drip.len, yTop })
					end
					local step = wave.amp / 2
					for k = 1, #rows - 1 do
						local lower, upper = rows[k], rows[k + 1]
						local yb = lower.y1
						local toneLo, toneUp = lower.segs[1][3], upper.segs[1][3]
						if toneLo ~= toneUp and yb > base + wave.amp + 0.2 and yb < yTop - wave.amp - 0.2 then
							local l = 0
							while l < L - EPS do
								local l1 = math.min(L, l + rw.range(wave.len[1], wave.len[#wave.len]))
								if L - l1 < wave.len[1] * 0.5 then
									l1 = L
								end
								local o = math.round(rw.range(-wave.amp, wave.amp) / step) * step
								if math.abs(o) > EPS then
									local tone = if o > 0 then toneLo else toneUp
									local y0, y1 = math.min(yb, yb + o), math.max(yb, yb + o)
									for _, bx in carve(l, l1, y0, y1, block) do
										put(
											G.Walls,
											s,
											t.face - K.ToneOut,
											t.face,
											bx[3],
											bx[4],
											bx[1],
											bx[2],
											tones[tone],
											{ variant = deep, name = "Wave" }
										)
									end
								end
								l = l1
							end
						end
					end
				end
			end

			-- верхний слой: выступает над гранью на OH, до следующей грани (у последнего — до края острова)
			if t.layer > 0 then
				put(G.Layer, s, t.face - OH, x1, yTop, t.top, 0, L, layerColor, { name = "Layer" })
			end

			-- подтёки с кромки (у выступающей кладки — перед её блоками)
			local back = if layered then t.face - K.ToneOut else t.face
			for _, drip in dripList do
				put(G.Layer, s, t.face - OH, back, yTop - drip.len, yTop, drip.a, drip.b, layerColor, { name = "Drip" })
			end

			-- кочки на слое у кромки
			local bumps = layerCfg.bumps
			if t.bumps and bumps and t.layer > 0 then
				local n = math.floor((L - 2 * M) / bumps.every)
				local slot = (L - 2 * M) / n
				local reach = math.min(5, x1 - t.face - bumps.size - 0.3)
				for k = 0, n - 1 do
					if reach > 0.3 then
						local l0 = M + k * slot + snap(r.range(0, slot - bumps.size - 0.2), 0.01)
						local u0 = t.face + snap(r.range(0.3, reach), 0.01)
						local h = snap(r.range(bumps.h[1], bumps.h[2]), 0.01)
						put(G.Layer, s, u0, u0 + bumps.size, t.top, t.top + h, l0, l0 + bumps.size, hex(bumps.color), {
							name = "Bump",
						})
					end
				end
			end

			-- торцы на границах зон: где сосед ниже — облицовка (у кладки), слой и подтёки по открытому краю
			for _, side in { { opts.prev, -1 }, { opts.next, 1 } } do
				local neighbor, dir = side[1], side[2]
				local edgeL = if dir < 0 then 0 else L
				local function span(depth0: number, depth1: number): (number, number)
					return edgeL + dir * depth0, edgeL + dir * depth1
				end
				local parts = exposed(t.face, x1, t.top, neighbor)
				for _, part in parts do
					local a, b, nTop = part[1], part[2], part[3]
					if t.detail and yTop - nTop > 0.05 then
						local l0, l1 = span(0, K.EndPlate)
						put(
							G.Walls,
							s,
							a,
							b,
							math.max(nTop, low),
							yTop,
							l0,
							l1,
							plain,
							{ variant = deep, name = "Plate" }
						)
					end
					if t.layer > 0 then
						local l0, l1 = span(0, K.EndLip)
						local ua = if math.abs(a - t.face) < EPS then t.face - OH else a
						put(G.Layer, s, ua, b, math.max(yTop, nTop), t.top, l0, l1, layerColor, { name = "Lip" })
					end
					if
						style
						and t.layer > 0
						and yTop - nTop > style.quant + 0.2
						and math.min(b, t.face + K.EndReach) - a > 2 * M + style.width[1]
					then
						local inner = if t.detail then K.EndPlate else 0
						local l0, l1 = span(inner, K.EndLip)
						local seed = seed0 * 7919 + i * 101 + math.floor(a * 10) + (if dir > 0 then 5 else 0)
						local bEnd = math.min(b, t.face + K.EndReach)
						for _, drip in Canyon.Drips(seed, style, a + M, bEnd - M, bEnd - a, yTop - nTop - 0.2) do
							put(
								G.Layer,
								s,
								drip.a,
								drip.b,
								yTop - drip.len,
								yTop,
								l0,
								l1,
								layerColor,
								{ name = "EndDrip" }
							)
						end
					end
				end
			end
		end

		-- трава у подножия (зона 1): плоская полоса и кочки у корней деревьев и кустов
		local grass = theme.grass
		if grass then
			local face = tiers[1].face
			local color = hex(grass.color)
			-- у выступающей кладки — до её блоков (торцы полосы и блоков не совпадают)
			local edge = if tiers[1].detail
					and wall.bond ~= "bands"
					and wall.bond ~= "full"
				then face - K.ToneOut
				else face
			if grass.jag then
				-- ступенчатый внутренний край (зона 9): куски длиной jag × 1…3, край ± jag
				local rj = Canyon.Rng(seed0 * 389 + (if s > 0 then 2 else 1))
				local l = 0
				while l < L - EPS do
					local l1 = math.min(L, l + grass.jag * rj.int(1, 3))
					if L - l1 < grass.jag * 0.5 then
						l1 = L
					end
					local inner = face - grass.width + grass.jag * rj.int(-1, 1)
					put(G.Grass, s, inner, edge, 0, grass.height, l, l1, color, { name = "Grass", collide = false })
					l = l1
				end
			else
				put(G.Grass, s, face - grass.width, edge, 0, grass.height, 0, L, color, {
					name = "Grass",
					collide = false,
				})
			end
			local spans: { { number } } = {}
			for _, plant in theme.plants do
				if plant.at == "foot" and plant.p.tuft or plant.model == "FlowerBush" then
					local ts = themeSide(s)
					if plant.side == "both" or (plant.side == "left") == (ts < 0) then
						local list = if ts > 0 and plant.zRight then plant.zRight else plant.z
						for _, z in list do
							table.insert(spans, { math.max(M, z - 3), math.min(L - M, z + 3) })
						end
					end
				end
			end
			table.sort(spans, function(p, q)
				return p[1] < q[1]
			end)
			local merged: { { number } } = {}
			for _, sp in spans do
				local last = merged[#merged]
				if last and sp[1] <= last[2] + 0.2 then
					last[2] = math.max(last[2], sp[2])
				else
					table.insert(merged, { sp[1], sp[2] })
				end
			end
			for _, sp in merged do
				local inner = snap(r.range(grass.tuft[1], grass.tuft[2]), 0.1)
				put(G.Grass, s, inner, face - grass.width - (grass.jag or 0), 0, grass.tuftH, sp[1], sp[2], color, {
					name = "Tuft",
					collide = false,
				})
			end
		end
	end

	-- растения
	if opts.plants ~= false then
		local ctxBase = { wall = tiers[1].face, free = theme.free }
		local rows = if wall.bond == "bands" then nil else wall.row
		for pi, plant in theme.plants do
			for _, s in { -1, 1 } do
				local ts = themeSide(s)
				local onSide = plant.side == "both" or (plant.side == "left") == (ts < 0)
				if onSide then
					local list = if ts > 0 and plant.zRight then plant.zRight else plant.z
					for zi, z in list do
						-- форма растения — от его места и стороны по теме, не от куска (D88: проверенные формы)
						local r = Canyon.Rng(theme.seed * 977 + pi * 31 + zi * 7 + (if ts > 0 then 3 else 0))
						local x = if type(plant.x) == "number" then plant.x else r.range(plant.x[1], plant.x[2])
						local y = if plant.at == "foot" then 0 else tiers[plant.at :: number].top
						y += plant.p.lift or 0
						local build = CanyonPlants[plant.model]
							or (theme.plantModels and theme.plantModels[plant.model])
						assert(build, "Canyon: нет растения " .. plant.model)
						local ctx = { x = x, side = ts, wall = ctxBase.wall, free = ctxBase.free, rows = rows }
						local bricks = build(r, plant.p, ctx)
						-- локально: +X — к стене, +Z — вдоль; у левой стороны — поворот на 180°
						local at = CFrame.new(ox + ts * x, fy + y, start - z)
							* (if ts < 0 then CFrame.Angles(0, math.pi, 0) else CFrame.new())
						for _, brick in bricks do
							brick.cframe = at * brick.cframe
							-- D88: у нечётного куска — точное зеркало через ось трассы (та же форма, другая сторона)
							if ts ~= s then
								brick.cframe = mirrorX(brick.cframe, ox)
							end
							brick.name = brick.name or plant.model
						end
						if ts ~= s then
							at = mirrorX(at, ox)
						end
						table.insert(result.plants, { model = plant.model, cframe = at, p = plant.p, bricks = bricks })
					end
				end
			end
		end
	end

	local count = 0
	for _, list in G do
		count += #list
	end
	for _, placement in result.plants do
		count += #placement.bricks
	end
	result.count = count
	return result
end

-- ── В мир ───────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Строит зону в parent: модели Floor (её границы читает ZoneController у клиента), Canyon, CanyonLayer,
-- CanyonOverlays, Grass, Plants. Когда меши стен загружены — меши и невидимые бруски столкновений.
function Canyon.Build(index: number, parent: Instance, opts: Options): Result
	local res = Canyon.Generate(index, opts)
	local function model(name: string, bricks: { ModelBuilder.Brick }): Model?
		if #bricks == 0 then
			return nil
		end
		local m = ModelBuilder.Build(name, bricks)
		m.Parent = parent
		return m
	end
	model("Floor", res.groups.Floor)
	-- D88 п.2 (зоны 5–12): кусок карты целиком — меши по цветам (бруски стен, слоя, накладок, травы и растений), шары и
	-- цилиндры деталями, бруски столкновений стен и невидимые коробки растений
	local piece = opts.meshPiece
	if piece and CanyonMeshes.PieceReady(index, piece) then
		CanyonMeshes.Preload()
		local L = opts.length or MapLayout.ZoneSegment
		local origin = CFrame.new(opts.originX or 0, opts.floorY, opts.start - L / 2)
		local set = CanyonMeshes.Pieces[index][piece]
		local folder = Instance.new("Folder")
		folder.Name = "CanyonMeshes"
		folder.Parent = parent
		CanyonMeshes.Place(set, origin, {}, nil, folder)
		local roles = 0
		for _ in set do
			roles += 1
		end
		-- шары и цилиндры — деталями, как в Part-версии (у Part-шара LegoSquares ложится «шашкой», на меше — иначе)
		local round: { ModelBuilder.Brick } = {}
		local function keepRound(list: { ModelBuilder.Brick })
			for _, brick in list do
				if brick.shape and brick.shape ~= "Block" then
					table.insert(round, brick)
				end
			end
		end
		for _, name in { "Walls", "Layer", "Overlays", "Grass" } do
			keepRound(res.groups[name])
		end
		for _, placement in res.plants do
			keepRound(placement.bricks)
		end
		model("CanyonRound", round)
		local boxes: { ModelBuilder.Brick } = {}
		if not opts.ghost then
			model("CanyonCollide", res.collide)
			for _, b in (CanyonMeshes.PieceCollide[index] or {})[piece] or {} do
				table.insert(
					boxes,
					B(b.size, origin * CFrame.new(b.center), hex(res.theme.wall.tones[1]), {
						name = "PlantCollide",
						transparency = 1,
						shadow = false,
					})
				)
			end
			model("PlantCollide", boxes)
		end
		res.count = #res.groups.Floor + (if opts.ghost then 0 else #res.collide + #boxes) + roles + #round
		if opts.ghost then
			for _, d in parent:GetDescendants() do
				if d:IsA("BasePart") then
					d.Anchored = true
					d.CanCollide = false
					d.CanQuery = false
					d.CanTouch = false
					d.CastShadow = false
				end
			end
		end
		return res
	end
	if CanyonMeshes.WallsReady(index) then
		CanyonMeshes.Preload() -- первый вызов грузит все меши разом, дальше — из кэша
		if not opts.ghost then
			model("CanyonCollide", res.collide)
		end
		local folder = Instance.new("Folder")
		folder.Name = "CanyonMeshes"
		folder.Parent = parent
		local theme = res.theme
		local colors: { [string]: Color3 } = {
			Holes = hex(theme.holes.color),
			Patches = hex(theme.patches.color),
			Layer = hex(theme.layer.color),
		}
		for i, h in theme.wall.cycle or theme.wall.tones do
			colors["Tone" .. i] = hex(h)
		end
		local L = opts.length or MapLayout.ZoneSegment
		local right = CFrame.new(opts.originX or 0, opts.floorY, opts.start - L / 2)
		local variant = theme.wall.variant or DEEP
		local walls = CanyonMeshes.WallSet(index, opts.meshPiece) -- D88 п.2: своя раскладка куска
		CanyonMeshes.Place(walls, right, colors, variant, folder)
		CanyonMeshes.Place(walls, right * CFrame.Angles(0, math.pi, 0), colors, variant, folder)
		local roles = 0
		for _ in walls do
			roles += 1
		end
		-- трава и растения строятся и при мешах стен: растения досчитываются ниже
		res.count = #res.groups.Floor + (if opts.ghost then 0 else #res.collide) + 2 * roles + #res.groups.Grass
	else
		model("Canyon", res.groups.Walls)
		model("CanyonLayer", res.groups.Layer)
		model("CanyonOverlays", res.groups.Overlays)
	end
	model("Grass", res.groups.Grass)
	-- растения: меши по расстановке зоны (как на листе сравнения), блоками — только PlantBricks; меши не готовы —
	-- Part-версия целиком
	local meshPlants = opts.plants ~= false and CanyonMeshes.PlantsReady(index)
	local keep = CanyonMeshes.PlantBricks[index] or {}
	local fallback: { ModelBuilder.Brick } = {}
	for _, placement in res.plants do
		if not meshPlants or keep[placement.model] then
			for _, brick in placement.bricks do
				table.insert(fallback, brick)
			end
		end
	end
	local plantParts = #fallback
	if meshPlants then
		CanyonMeshes.Preload()
		local folder = Instance.new("Folder")
		folder.Name = "PlantMeshes"
		folder.Parent = parent
		local ox, fy, start = opts.originX or 0, opts.floorY, opts.start
		local variant = opts.variant or 0
		for _, place in CanyonMeshes.PlantPlaces[index] do
			local set = CanyonMeshes.Plants[place.model]
			-- D88: у нечётного куска — с другой стороны (как у растений из деталей)
			local px, pz, turn = place.at.X, place.at.Z, place.turn
			if variant % 2 == 1 then
				px, turn = -px, turn + 180
			end
			local at = CFrame.new(ox + px, fy + place.at.Y, start + pz) * CFrame.Angles(0, math.rad(turn), 0)
			CanyonMeshes.Place(set, at, {}, nil, folder, not opts.ghost, place.scale)
			for _ in set do
				plantParts += 1
			end
		end
	end
	if CanyonMeshes.WallsReady(index) or meshPlants then
		-- без мешей стен Generate уже посчитал блоки растений: заменить их число настоящим
		local brickPlants = 0
		if not CanyonMeshes.WallsReady(index) then
			for _, placement in res.plants do
				brickPlants += #placement.bricks
			end
		end
		res.count += plantParts - brickPlants
	end
	model("Plants", fallback)
	if opts.ghost then
		for _, d in parent:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = true
				d.CanCollide = false
				d.CanQuery = false
				d.CanTouch = false
				d.CastShadow = false
			end
		end
	end
	return res
end

-- Камера кадра сравнения зоны (§x.8): mode "map" — у настоящей зоны (start — её вход), "long" — в длинной зоне.
function Canyon.Camera(index: number, mode: string, start: number, floorY: number, originX: number?): (CFrame, number)
	local theme = assert(CanyonThemes.Of(index), "Canyon: нет темы зоны " .. index)
	local cam = theme.camera
	local z = if mode == "long" then cam.zLong else cam.z
	local at = Vector3.new((originX or 0) + cam.x, floorY + cam.y, start - z)
	local cframe = CFrame.new(at) * CFrame.Angles(0, math.rad(cam.yaw), 0) * CFrame.Angles(math.rad(cam.pitch), 0, 0)
	return cframe, cam.fov
end

-- Опции копии c (0…copies − 1) длинной зоны: копии одинаковые, торец закрыт только у первой (за последней — хвост).
function Canyon.LongOptions(
	index: number,
	c: number,
	_copies: number, -- число копий: торец последней больше не закрывается (за ней хвост), оставлено для вызовов
	floorY: number,
	low: number,
	outer: number,
	originX: number
): Options
	local own = Canyon.Profile(index, outer)
	local flat = { { x0 = 0, x1 = outer, top = 0 } }
	return {
		start = -MapLayout.ZoneSegment * c,
		floorY = floorY,
		low = low,
		outer = outer,
		originX = originX,
		prev = if c == 0 then flat else own,
		next = own,
	}
end

-- Опции и размеры хвоста длинной зоны из copies копий (CanyonThemes.Long): начало — конец последней копии.
function Canyon.TailOptions(
	copies: number,
	floorY: number,
	low: number,
	outer: number,
	originX: number
): (Options, Tail)
	local LT = CanyonThemes.Long
	local opts: Options = {
		start = -MapLayout.ZoneSegment * copies,
		floorY = floorY,
		low = low,
		outer = outer,
		originX = originX,
	}
	return opts, { copies = LT.TailCopies, far = LT.TailFar - MapLayout.ZoneSegment * copies }
end

export type TailResult = {
	near: { Options }, -- опции копий у конца (ghost, торцов нет)
	bricks: { ModelBuilder.Brick }, -- дальний силуэт
}

-- Хвост (D83 п.10) — чистая функция: копии у конца и бруски дальнего силуэта от конца копий до tail.far (не ближе
-- одной зоны за копиями). Силуэт: на сторону и ярус — брусок среднего тона стены (глубже грани на TailRecess) и
-- брусок верхнего слоя, плита пола средним тоном клетки (ниже пола на TailSink), ряд шаров-крон темы (theme.tail);
-- по длине — отрезки CanyonThemes.Long.TailHaze с цветом всё ближе к дали темы (воздушная перспектива); в конце —
-- ступенчатая перемычка на всю высоту ярусов. Без совпадающих граней с копиями (D36).
function Canyon.Tail(index: number, opts: Options, tail: Tail): TailResult
	local theme = assert(CanyonThemes.Of(index), "Canyon: нет темы зоны " .. index)
	local LT = CanyonThemes.Long
	local L = opts.length or MapLayout.ZoneSegment
	local ox, fy, start = opts.originX or 0, opts.floorY, opts.start
	local low = (opts.low or (fy - 2.2)) - fy
	local outer = opts.outer
	local tiers, wall = theme.tiers, theme.wall
	local R = LT.TailRecess
	local deep = wall.variant or DEEP
	local own = Canyon.Profile(index, outer)

	-- D88 п.2: у зон с мешами по кускам копия — средний кусок карты (те же опции: торцов нет, variant 1), её меши готовы
	local mid = if theme.pieces then 1 else nil
	local near: { Options } = {}
	for c = 0, tail.copies - 1 do
		table.insert(near, {
			start = start - L * c,
			floorY = fy,
			low = opts.low,
			outer = outer,
			originX = opts.originX,
			length = opts.length,
			variant = mid,
			meshPiece = mid,
			prev = own,
			next = own,
			plants = opts.plants,
			ghost = true,
		})
	end

	local n0 = L * tail.copies
	local far = math.max(tail.far, n0 + L)
	local bricks: { ModelBuilder.Brick } = {}
	local function put(
		s: number,
		u0: number,
		u1: number,
		y0: number,
		y1: number,
		l0: number,
		l1: number,
		color: Color3,
		extra: { [string]: any }
	)
		extra.collide = false
		extra.shadow = false
		table.insert(bricks, box(ox + s * u0, ox + s * u1, fy + y0, fy + y1, start - l0, start - l1, color, extra))
	end

	local plain = if wall.plain then hex(wall.plain) else mean(wall.tones, wall.shares)
	local layerColor = hex(theme.layer.color)
	local floorColor = mean(theme.floor)
	-- воздушная перспектива: отрезок j длины силуэта — цвет на долю TailHaze[j] ближе к дали темы
	local haze = if theme.tail then hex(theme.tail.haze) else nil
	local function aerial(c: Color3, f: number): Color3
		return if haze then c:Lerp(haze, f) else c
	end
	local segs = LT.TailHaze
	local step = (far - n0) / #segs

	for j, f in segs do
		local l0, l1 = n0 + step * (j - 1), n0 + step * j
		-- ярусы: брусок стены и брусок слоя, до грани следующего яруса (у последнего — до края острова: плато)
		for _, s in { -1, 1 } do
			for i, t in tiers do
				local nxt = tiers[i + 1]
				local x0, x1 = t.face + R, if nxt then nxt.face + R else outer
				local yTop = t.top - t.layer
				put(s, x0, x1, low, yTop, l0, l1, aerial(plain, f), { variant = deep, name = "FarWall" })
				if t.layer > 0 then
					put(s, x0, x1, yTop, t.top, l0, l1, aerial(layerColor, f), { name = "FarLayer" })
				end
			end
		end
		-- пол — плита средним тоном клетки до граней первого яруса силуэта
		local half = tiers[1].face + R
		put(1, -half, half, -LT.TailSink - SLAB, -LT.TailSink, l0, l1, aerial(floorColor, f), {
			variant = K.FloorVariant,
			name = "FarFloor",
		})
	end

	-- в конце — ступенчатая перемычка на всю высоту ярусов (под горизонтом и между ярусами нет пустоты и неба-«моря»):
	-- на ярус i — от оси до грани следующего яруса, от низа до верха яруса; цвет почти дали
	local fEnd = LT.TailHazeEnd
	local yFrom = low
	for i, t in tiers do
		local nxt = tiers[i + 1]
		local x1 = if nxt then nxt.face + R else outer
		put(1, -x1, x1, yFrom, t.top - t.layer, far, far + LT.TailBend, aerial(plain, fEnd), {
			variant = deep,
			name = "Bend",
		})
		if t.layer > 0 then
			put(1, -x1, x1, t.top - t.layer, t.top, far, far + LT.TailBend, aerial(layerColor, fEnd), {
				name = "BendLayer",
			})
		end
		yFrom = t.top
	end

	-- шары-кроны: по TailCrowns на сторону, равными долями от n0 до far со сдвигом, ярусы theme.tail.at по кругу
	local cfg = theme.tail
	if cfg and opts.plants ~= false then
		for _, s in { -1, 1 } do
			local r = Canyon.Rng(theme.seed * 4241 + (if s > 0 then 2 else 1))
			local n = LT.TailCrowns
			local slot = (far - n0) / n
			for k = 0, n - 1 do
				local ti = cfg.at[(k % #cfg.at) + 1]
				local t = assert(tiers[ti], "Canyon: в хвосте зоны " .. index .. " нет яруса " .. ti)
				local d = snap(r.range(cfg.size[1], cfg.size[#cfg.size]), 0.1)
				local l = n0 + (k + r.range(0.25, 0.75)) * slot
				local x = t.face + R + r.range(cfg.inset[1], cfg.inset[#cfg.inset])
				local color = aerial(
					hex(cfg.crowns[r.int(1, #cfg.crowns)]),
					segs[math.clamp(math.ceil((l - n0) / step), 1, #segs)]
				)
				table.insert(
					bricks,
					B(Vector3.new(d, d, d), Vector3.new(ox + s * x, fy + t.top + d * LT.TailSit, start - l), color, {
						shape = "Ball",
						name = "FarCrown",
						collide = false,
						shadow = false,
					})
				)
			end
		end
	end

	-- купол-холм в конце (зона 10): шар на оси сразу за перемычкой (зазор 0.1), цвет — замер кадра (почти дымка)
	local dome = cfg and cfg.dome
	if dome then
		local at = Vector3.new(ox, fy + dome.y, start - (far + LT.TailBend + dome.d / 2 + 0.1))
		table.insert(
			bricks,
			B(Vector3.new(dome.d, dome.d, dome.d), at, hex(dome.color), {
				shape = "Ball",
				name = "FarDome",
				collide = false,
				shadow = false,
			})
		)
	end

	return { near = near, bricks = bricks }
end

-- Хвост в мир: модель CanyonTail в parent — копии у конца (Near1…, Build с ghost снимает столкновения, запросы, касания
-- и тени) и силуэт Far (ModelBuilder: collide и shadow false — то же). Возвращает число деталей.
function Canyon.BuildTail(index: number, parent: Instance, opts: Options, tail: Tail): number
	local plan = Canyon.Tail(index, opts, tail)
	local root = Instance.new("Model")
	root.Name = "CanyonTail"
	local count = 0
	for c, nearOpts in plan.near do
		local folder = Instance.new("Folder")
		folder.Name = ("Near%d"):format(c)
		folder.Parent = root
		count += Canyon.Build(index, folder, nearOpts).count
	end
	local farModel = ModelBuilder.Build("Far", plan.bricks, { collide = false, shadow = false })
	farModel.Parent = root
	count += #plan.bricks
	root.Parent = parent
	return count
end

-- Длинная зона для листа сравнения (§8 п.4): вид зоны index повторён copies раз подряд, вход — z = 0, X сдвинут на
-- originX (вне острова), за последней копией — хвост в дымку (D83 п.10). Возвращает число деталей.
function Canyon.BuildLong(
	index: number,
	copies: number,
	parent: Instance,
	floorY: number,
	low: number,
	outer: number,
	originX: number
): number
	local total = 0
	for c = 0, copies - 1 do
		local folder = Instance.new("Folder")
		folder.Name = ("Copy%d"):format(c + 1)
		folder.Parent = parent
		local res = Canyon.Build(index, folder, Canyon.LongOptions(index, c, copies, floorY, low, outer, originX))
		total += res.count
	end
	local tailOpts, tail = Canyon.TailOptions(copies, floorY, low, outer, originX)
	total += Canyon.BuildTail(index, parent, tailOpts, tail)
	return total
end

return Canyon
