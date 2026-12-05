-- Растения и детали каньонов зон 1–4 — Part-силуэты до загрузки мешей (docs/LEVELS_VIDEO_SPEC.md §1.5, §2.5, §3.5, §4.5):
-- размеры, цвета и пропорции — из таблиц растений (данные — World/CanyonThemes, p). Каждый строитель возвращает кирпичи
-- в своих координатах: начало — центр основания на земле, +X — к стене каньона, +Z — вдоль стены, Y — вверх.
-- Широкие кроны и шляпки не заходят в свободный коридор: ctx.free (|x| от оси), ctx.x — X основания, ctx.wall — X стены.
-- ctx.rows — шаг рядов кладки стены за растением (от его основания): плоские грани крон не ложатся на швы рядов.
-- Мелочь (цветы, ромашки) — без столкновений. Совпадающих граней нет (D36): соседние бруски разной толщины или встык.
-- Числа внешнего вида, которых нет в таблицах (доли ярусов, сдвиги), — здесь, рядом со строителем.
-- Кроны зоны 3 — кластеры шаров (Ball, D83 п.10), как меши canyon_plants.py: круглые пышные «облака», не конусы.
-- Зависит от World/ModelBuilder.

local ServerScriptService = game:GetService("ServerScriptService")

local ModelBuilder = require(ServerScriptService.Server.World.ModelBuilder)

local B = ModelBuilder.Brick
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- ось цилиндра вертикально

type Rng = { next: () -> number, range: (number, number) -> number, int: (number, number) -> number }
type Ctx = { x: number, side: number, wall: number, free: number, rows: number? } -- rows — высота ряда кладки за растением
type Bricks = { ModelBuilder.Brick }

local function hex(h: string): Color3
	return Color3.fromHex(h)
end

local function pick(r: Rng, v: any): number
	if type(v) == "number" then
		return v
	end
	return r.range(v[1], v[#v])
end

-- Брусок по границам в своих координатах.
local function box(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, color: Color3, extra: any?)
	return B(
		Vector3.new(math.abs(x1 - x0), math.abs(y1 - y0), math.abs(z1 - z0)),
		Vector3.new((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
		color,
		extra
	)
end

local CanyonPlants = {}

-- ── Зона 1 ──────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Дерево-«шайбы»: ствол (с кольцами: тёмная бороздка и валики) и три плоских диска кроны, книзу шире.
-- Высота y, сдвинутая со шва рядов кладки (крона, вошедшая в стену, не совпадает гранью с рядом).
local function offSeam(y: number, rows: number?): number
	if not rows then
		return y
	end
	local m = y % rows
	if m < 0.08 or rows - m < 0.08 then
		return y + 0.15
	end
	return y
end

function CanyonPlants.DiscTree(r: Rng, p: any, ctx: Ctx): Bricks
	local c = p.colors
	local trunkH, crownH = pick(r, p.trunkH), pick(r, p.crownH)
	local W, tw = pick(r, p.crown), p.trunkW
	local out: Bricks = {}
	if p.rings then
		table.insert(
			out,
			B(Vector3.new(tw - 0.2, trunkH + 0.6, tw - 0.2), Vector3.new(0, (trunkH + 0.6) / 2, 0), hex(c.groove), {
				name = "Trunk",
			})
		)
		local y = 0.15
		while y + p.rings.ridge <= trunkH - 0.1 do
			table.insert(
				out,
				B(Vector3.new(tw, p.rings.ridge, tw), Vector3.new(0, y + p.rings.ridge / 2, 0), hex(c.ridge), {
					name = "Ring",
				})
			)
			y += p.rings.pitch
		end
	else
		table.insert(
			out,
			B(
				Vector3.new(tw, trunkH + 0.6, tw),
				Vector3.new(0, (trunkH + 0.6) / 2, 0),
				hex(c.trunk),
				{ name = "Trunk" }
			)
		)
	end
	local h = crownH / 3
	local widths = { W, (W + p.topW) / 2, p.topW }
	for k = 1, 3 do
		local y0 = offSeam(trunkH + (k - 1) * h, ctx.rows)
		local y1 = offSeam(trunkH + k * h, ctx.rows)
		table.insert(
			out,
			B(
				Vector3.new(y1 - y0, widths[k], widths[k]),
				CFrame.new(0, (y0 + y1) / 2, 0) * UPRIGHT,
				hex(if k % 2 == 1 then c.crown else c.crown2),
				{ shape = "Cylinder", name = "Crown" }
			)
		)
	end
	return out
end

-- Куст с розовыми цветами: купол из трёх ярусов блоков, цветы-кубики выступают из граней.
function CanyonPlants.FlowerBush(r: Rng, p: any, _ctx: Ctx): Bricks
	local size = p.sizes[r.int(1, #p.sizes)]
	local W, H, bl = size[1], size[2], p.block
	local leaf, flower = hex(p.colors.leaf), hex(p.colors.flower)
	local heights = { H * 0.4, H * 0.35, H * 0.25 }
	local widths = { W, W * 0.72, W * 0.45 }
	local depths = { W * 0.7, W * 0.5, W * 0.32 }
	local out: Bricks = {}
	local y = 0
	local tops = {}
	for k = 1, 3 do
		table.insert(
			out,
			B(
				Vector3.new(widths[k], heights[k], depths[k]),
				Vector3.new(0, y + heights[k] / 2, 0),
				leaf,
				{ name = "Bush" }
			)
		)
		tops[k] = y
		y += heights[k]
	end
	local function cube(x: number, cy: number, z: number)
		table.insert(
			out,
			B(Vector3.new(bl, bl, bl), Vector3.new(x, cy, z), flower, { name = "Flower", collide = false })
		)
	end
	-- грань к оси (−X) у ярусов 1 и 2, бок яруса 1, макушка
	cube(
		-widths[1] / 2 + bl / 2 - 0.3,
		tops[1] + heights[1] / 2 + 0.17,
		r.range(-depths[1] / 2 + bl, depths[1] / 2 - bl)
	)
	cube(
		-widths[2] / 2 + bl / 2 - 0.3,
		tops[2] + heights[2] / 2 + 0.13,
		r.range(-depths[2] / 2 + bl, depths[2] / 2 - bl)
	)
	cube(r.range(-widths[1] / 4, widths[1] / 4), tops[1] + heights[1] / 2 - 0.21, depths[1] / 2 - bl / 2 + 0.3)
	cube(r.range(-0.4, 0.4), y + bl / 2 - 0.37, r.range(-0.3, 0.3))
	return out
end

-- Ромашки: три стебля, белые головки-кубики, под головкой — жёлтая серединка со сдвигом вбок (§1.5).
function CanyonPlants.Daisies(r: Rng, p: any, _ctx: Ctx): Bricks
	local H, W, hd = pick(r, p.height), pick(r, p.width), p.head
	local cw, ch = p.center[1], p.center[2]
	local c = p.colors
	local out: Bricks = {}
	for k = 1, 3 do
		local z = -W / 2 + hd / 2 + (k - 1) * (W - hd) / 2
		local x = r.range(-0.6, 0.6)
		local top = H - (if k == 2 then 0 else r.range(0.6, 1.3))
		local stemTop = top - hd
		table.insert(
			out,
			B(Vector3.new(0.35, stemTop + 0.2, 0.35), Vector3.new(x, (stemTop + 0.2) / 2, z), hex(c.stem), {
				name = "Stem",
				collide = false,
			})
		)
		table.insert(
			out,
			B(Vector3.new(hd, hd, hd), Vector3.new(x, top - hd / 2, z), hex(c.head), { name = "Head", collide = false })
		)
		table.insert(
			out,
			B(Vector3.new(cw, ch, cw), Vector3.new(x + 0.4, stemTop - ch / 2, z + 0.3), hex(c.center), {
				name = "Center",
				collide = false,
			})
		)
	end
	return out
end

-- Полосатый столбик с фонарём: тёмная круглая подставка, шест в красно-белую полоску, тёмно-синий фонарь с узким
-- окошком на каждой грани (не светится), жёлтая шишка сверху.
function CanyonPlants.LanternPost(r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local H = pick(r, p.height)
	local baseD, baseH = p.base[1], p.base[2]
	local lw, lh = p.lantern[1], p.lantern[2]
	local kw, kh = p.knob[1], p.knob[2]
	local ly0 = H - kh - lh
	local out: Bricks = {
		B(Vector3.new(baseH, baseD, baseD), CFrame.new(0, baseH / 2, 0) * UPRIGHT, hex(c.base), {
			shape = "Cylinder",
			name = "Base",
		}),
		box(
			-(p.pole - 0.24) / 2,
			(p.pole - 0.24) / 2,
			baseH - 0.1,
			ly0 + 0.2,
			-(p.pole - 0.24) / 2,
			(p.pole - 0.24) / 2,
			hex(c.white),
			{ name = "Pole" }
		),
		box(-lw / 2, lw / 2, ly0, ly0 + lh, -lw / 2, lw / 2, hex(c.lantern), { name = "Lantern" }),
		box(-kw / 2, kw / 2, H - kh, H, -kw / 2, kw / 2, hex(c.knob), { name = "Knob" }),
	}
	local y = baseH + p.stripe
	while y + p.stripe <= ly0 - 0.05 do
		table.insert(
			out,
			box(-p.pole / 2, p.pole / 2, y, y + p.stripe, -p.pole / 2, p.pole / 2, hex(c.red), { name = "Stripe" })
		)
		y += 2 * p.stripe
	end
	local ww, wh = p.window[1], p.window[2]
	local wy = ly0 + lh / 2
	for _, dir in { 1, -1 } do
		table.insert(
			out,
			box(dir * lw / 2, dir * (lw / 2 + 0.1), wy - wh / 2, wy + wh / 2, -ww / 2, ww / 2, hex(c.window), {
				name = "Window",
				collide = false,
			})
		)
		table.insert(
			out,
			box(-ww / 2, ww / 2, wy - wh / 2, wy + wh / 2, dir * lw / 2, dir * (lw / 2 + 0.1), hex(c.window), {
				name = "Window",
				collide = false,
			})
		)
	end
	return out
end

-- ── Зона 2 ──────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Сагуаро: ствол, две руки вдоль стены (левая ниже), цветок на макушке, белые точки-колючки.
function CanyonPlants.Saguaro(_r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local H, W, T = p.height, p.width, p.trunk
	local a = T * 0.62
	local out: Bricks = {
		box(-T / 2, T / 2, 0, H, -T / 2, T / 2, hex(c.trunk), { name = "Trunk" }),
		box(-0.7, 0.7, H - 0.1, H + 0.7, -0.7, 0.7, hex(c.flower), { name = "Flower" }),
	}
	local function arm(dir: number, y: number, upTo: number)
		local ze = dir * (W / 2 - a / 2)
		table.insert(out, box(-0.4 * a, 0.4 * a, y, y + 0.9 * a, 0, ze, hex(c.arm), { name = "Arm" }))
		table.insert(out, box(-a / 2, a / 2, y + 0.2, upTo, ze - a / 2, ze + a / 2, hex(c.arm), { name = "Arm" }))
	end
	arm(-1, H - p.arms[2], H - p.arms[1] - 1.2)
	arm(1, H - (p.arms[1] + p.arms[2]) / 2, H - p.arms[1])
	local spine = 0.35
	local o = T / 2 - 0.025
	local arms = table.clone(out)
	for _, at in { { -o, H * 0.35, 0.4 }, { -o, H * 0.7, -0.4 }, { 0.4, H * 0.5, o }, { -0.4, H * 0.8, -o } } do
		-- колючка не в руке (иначе её грань совпала бы с гранью руки)
		local free = true
		for _, part in arms do
			local d = part.cframe.Position - Vector3.new(at[1], at[2], at[3])
			local reach = part.size / 2 + Vector3.new(spine, spine, spine) / 2
			if math.abs(d.X) < reach.X and math.abs(d.Y) < reach.Y and math.abs(d.Z) < reach.Z then
				free = false
			end
		end
		if free then
			table.insert(
				out,
				B(Vector3.new(spine, spine, spine), Vector3.new(at[1], at[2], at[3]), hex(c.spine), {
					name = "Spine",
					collide = false,
					shadow = false,
				})
			)
		end
	end
	return out
end

-- Бочковой кактус: три-четыре столбика, кольцо розового цветка и жёлтая макушка.
function CanyonPlants.Barrel(_r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local H, cw = p.height, p.width / 3
	local body = hex(c.body)
	local out: Bricks = {
		box(-cw / 2, cw / 2, 0, H, -cw / 2, cw / 2, body, { name = "Body" }),
		box(-cw / 2, cw / 2, 0, H * 0.8, -1.5 * cw, -cw / 2, body, { name = "Body" }),
		box(-cw / 2, cw / 2, 0, H * 0.72, cw / 2, 1.5 * cw, body, { name = "Body" }),
		box(0.3 * cw, 1.15 * cw, 0, H * 0.6, -0.42 * cw, 0.42 * cw, body, { name = "Body" }),
		box(
			-cw / 2 - 0.2,
			cw / 2 + 0.2,
			H - 0.2,
			H + 0.3,
			-cw / 2 - 0.2,
			cw / 2 + 0.2,
			hex(c.flower),
			{ name = "Flower" }
		),
		box(-cw / 4, cw / 4, H + 0.3, H + p.flower - 0.2, -cw / 4, cw / 4, hex(c.top), { name = "Top" }),
	}
	return out
end

-- Мелкий кактус-столбик с короткой веткой.
function CanyonPlants.Column(r: Rng, p: any, _ctx: Ctx): Bricks
	local H, w = pick(r, p.height), pick(r, p.width)
	local body = hex(p.colors.body)
	return {
		box(-w / 2, w / 2, 0, H, -w / 2, w / 2, body, { name = "Body" }),
		box(-0.3 * w, 0.3 * w, H * 0.35, H * 0.62, w / 2 - 0.1, w / 2 + 0.5 * w, body, { name = "Body" }),
	}
end

-- Меза: ярусы кирпичей (два ряда, тёмная сердцевина видна в швах), каждый выше отступает к стене; песочная плита
-- сверху. Начало — середина ФРОНТА (грани к оси), мезa уходит в +X на depth.
function CanyonPlants.Mesa(r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local D, Lz = p.depth, p.length
	local seam = hex(c.seam)
	local out: Bricks = {}
	local y, front, z0, z1 = 0, 0, -Lz / 2, Lz / 2
	for k, h in p.tiers do
		if k > 1 then
			local back = math.round(r.range(p.setback[1], p.setback[2]) * 10) / 10
			front += back
			z0 += back * 0.5
			z1 -= back * 0.5
		end
		table.insert(
			out,
			box(front + 0.15, D - 0.15, y - 0.05, y + h - 0.05, z0 + 0.15, z1 - 0.15, seam, { name = "Seam" })
		)
		local rh = (h - 0.2) / 2
		local cuts = { { 0, 0.34, 0.68, 1 }, { 0, 0.22, 0.6, 1 } } -- швы рядов вразбежку
		for row = 1, 2 do
			local ry = y + (row - 1) * (rh + 0.2)
			local list = cuts[row]
			local len = z1 - z0
			for seg = 1, 3 do
				local a = z0 + list[seg] * len + (if seg > 1 then 0.1 else 0)
				local b = z0 + list[seg + 1] * len - (if seg < 3 then 0.1 else 0)
				local color = hex(if (row + seg + k) % 2 == 0 then c.a else c.b)
				table.insert(out, box(front, D, ry, ry + rh, a, b, color, { name = "Brick" }))
			end
		end
		y += h
	end
	table.insert(out, box(front - 0.1, D, y, y + p.slab, z0 - 0.1, z1 + 0.1, hex(c.top), { name = "Top" }))
	return out
end

-- Слоистые камни: горка из тонких плит, кверху уже.
function CanyonPlants.RockPile(r: Rng, p: any, _ctx: Ctx): Bricks
	local H, W = pick(r, p.height), pick(r, p.width)
	local pal = p.palettes[r.int(1, #p.palettes)]
	local out: Bricks = {}
	local y, w, d = 0, W, W * 0.75
	local k = 0
	while y < H - 0.3 and k < 6 do
		local t = pick(r, p.plate)
		table.insert(
			out,
			B(
				Vector3.new(d, t, w),
				Vector3.new(r.range(-0.3, 0.3), y + t / 2, r.range(-0.4, 0.4)),
				hex(pal[k % 2 + 1]),
				{
					name = "Rock",
				}
			)
		)
		y += t
		w *= r.range(0.72, 0.85)
		d *= r.range(0.72, 0.85)
		k += 1
	end
	return out
end

-- ── Зона 3 ──────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Дерево-«облако» (D83 п.10): короткий тёмный ствол у стены, круглая пышная крона — кластер шаров, наплывающих друг
-- на друга (как меш canyon_plants.py: шар посередине и клубы по контуру, низ круглый). Крона выступает в трассу до
-- p.inner от оси и уходит в стену. Шар облака: (доля по z от центра к краю, доля высоты центра, диаметр в долях высоты
-- кроны, освещённый — верхние клубы, отступ от переднего края к стене в долях диаметра). D84 п.7: клубы не касаются
-- одной плоскости — середина выступает к трассе, края и верх отступают (объёмный ком, не плоский диск). Шар крупнее
-- глубины кроны уходит задней частью в стену (как ком в видео: центр за стволом, f0450 x 618) — видна та же часть,
-- что у меша, срезанного стеной.
local CLOUD_BALLS = {
	{ 0, 0.5, 0.95, false, 0 },
	{ -0.55, 0.38, 0.7, false, 0.15 },
	{ 0.55, 0.38, 0.7, false, 0.15 },
	{ -0.3, 0.66, 0.62, true, 0.1 },
	{ 0.32, 0.66, 0.62, true, 0.1 },
}
local CLOUD_END = { y = 0.4, d = 0.54, back = 0.25 } -- крайние клубы вдоль стены: доля высоты центра, диаметр, отступ

function CanyonPlants.CloudTree(r: Rng, p: any, ctx: Ctx): Bricks
	local c = p.colors
	local clear = if ctx.side > 0 and p.clearRight then p.clearRight else p.clear
	local Hc, Lz = pick(r, p.height), pick(r, p.length)
	if p.top then
		-- верх кроны в пределах p.top от пола: при большом просвете крона ниже (§3.5)
		Hc = math.clamp(Hc, p.top[1] - clear, p.top[#p.top] - clear)
	end
	-- внутренний край кроны (к оси): шары его не переходят; у правой (кадр сравнения f0450 x 618) — свой, по замеру
	local inner = (if ctx.side > 0 and p.innerRight then p.innerRight else p.inner) - ctx.x
	local crown, lit = hex(c.crown), hex(c.lit)
	local out: Bricks = {
		box(-p.trunk / 2, p.trunk / 2, 0, clear + 1, -p.trunk / 2, p.trunk / 2, hex(c.trunk), { name = "Trunk" }),
	}
	local function ball(z: number, fy: number, d: number, color: Color3, back: number)
		local sink = r.range(0, 0.6) -- клубы чуть утоплены от края — контур комковатый
		table.insert(
			out,
			B(Vector3.new(d, d, d), Vector3.new(inner + d / 2 + sink + back * d, clear + Hc * fy, z), color, {
				shape = "Ball",
				name = "Crown",
			})
		)
	end
	for _, b in CLOUD_BALLS do
		ball(b[1] * (Lz / 2 - Hc * b[3] / 2), b[2], Hc * b[3], if b[4] then lit else crown, b[5])
	end
	for _, s in { -1, 1 } do
		ball(s * (Lz / 2 - Hc * CLOUD_END.d / 2), CLOUD_END.y, Hc * CLOUD_END.d, crown, CLOUD_END.back)
	end
	return out
end

-- Дерево-«пагода» (D83 п.10, D84 п.7): 3 круглых кома из шаров друг на друге (шар-ядро и клубы по кругу, шире
-- ядра), ширины 1 : 0.71 : 0.4 с перехватами (как меш canyon_plants.py, замер f0450); стопка шаров, не конус.
local PAGODA = {
	widths = { 1, 0.71, 0.4 }, -- ширина яруса в долях нижнего (p.ball)
	core = 0.72, -- диаметр шара-ядра в долях ширины яруса (= высота яруса)
	lumps = 3, -- клубов по кругу яруса
	lump = 0.46, -- диаметр клуба в долях ширины яруса (клубы доходят до края яруса)
	lap = 0.05, -- наплыв яруса на нижний, доля ширины нижнего
	stem = 0.2, -- просвет ствола под нижним ярусом, доля p.ball
}

function CanyonPlants.Pagoda(r: Rng, p: any, _ctx: Ctx): Bricks
	local D = pick(r, p.ball)
	local crown = hex(p.colors.crown)
	local out: Bricks = {
		box(-D * 0.08, D * 0.08, 0, D * (PAGODA.stem + 0.15), -D * 0.08, D * 0.08, hex(p.colors.trunk), {
			name = "Trunk",
		}),
	}
	local y = D * PAGODA.stem -- низ яруса
	for k, f in PAGODA.widths do
		local W = D * f
		local h = W * PAGODA.core
		if k > 1 then
			y -= D * PAGODA.widths[k - 1] * PAGODA.lap
		end
		local cy = y + h / 2
		table.insert(out, B(Vector3.new(h, h, h), Vector3.new(0, cy, 0), crown, { shape = "Ball", name = "Crown" }))
		local d = W * PAGODA.lump
		local a0 = r.range(0, 2 * math.pi)
		for i = 1, PAGODA.lumps do
			local a = a0 + 2 * math.pi * i / PAGODA.lumps
			local rr = W / 2 - d / 2
			table.insert(
				out,
				B(
					Vector3.new(d, d, d),
					Vector3.new(math.cos(a) * rr, cy + r.range(-0.05, 0.05) * h, math.sin(a) * rr),
					crown,
					{ shape = "Ball", name = "Crown" }
				)
			)
		end
		y += h
	end
	return out
end

-- Куст-холмик из блоков (розовый и зелёный).
function CanyonPlants.BlockBush(r: Rng, p: any, _ctx: Ctx): Bricks
	local W, H = pick(r, p.width), p.height
	return {
		box(-W * 0.4, W * 0.4, 0, H * 0.6, -W / 2, W / 2, hex(p.colors.a), { name = "Bush" }),
		box(-W * 0.27, W * 0.3, H * 0.6, H, -W * 0.33, W * 0.31, hex(p.colors.b), { name = "Bush" }),
	}
end

-- ── Зона 4 ──────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Гриб: ножка, светлый низ шляпки, шляпка (кольцами — M1, или двумя ярусами), пятна, листья у основания.
function CanyonPlants.Mushroom(r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local H, W, U, S = p.height, p.width, p.under, p.stem
	local cap = hex(c.cap)
	local out: Bricks = {
		box(-S / 2, S / 2, 0, U + 0.3, -S / 2, S / 2, hex(c.stem), { name = "Stem" }),
		box(-W * 0.42, W * 0.42, U, U + 0.4, -W * 0.38, W * 0.38, hex(c.under), { name = "Under" }),
	}
	local y0 = U + 0.4
	local capH = H - y0
	local tier1 = y0
	if p.rings then
		local h = capH / p.rings
		local dark = cap:Lerp(Color3.new(0, 0, 0), 0.25)
		for k = 1, p.rings do
			local w = W * (1 - 0.65 * (k - 1) / p.rings)
			table.insert(
				out,
				box(
					-w / 2,
					w / 2,
					y0 + (k - 1) * h,
					y0 + k * h,
					-w * 0.45,
					w * 0.45,
					if k % 2 == 1 then cap else dark,
					{
						name = "Cap",
					}
				)
			)
		end
		tier1 = y0 + h
	else
		local h1 = capH * 0.6
		table.insert(out, box(-W / 2, W / 2, y0, y0 + h1, -W * 0.45, W * 0.45, cap, { name = "Cap" }))
		table.insert(out, box(-W * 0.32, W * 0.32, y0 + h1, H, -W * 0.29, W * 0.29, cap, { name = "Cap" }))
		tier1 = y0 + h1
	end
	local spot = 0.8
	local n = p.spots or 0
	for k = 1, n do
		-- пятна сбоку (нечётные) и сверху (чётные) — каждое в своём участке по Z: не перекрываются
		local group = math.ceil(n / 2)
		local slot = (W * 0.6) / group
		local zs = -W * 0.3 + slot * (math.ceil(k / 2) - 0.5) + r.range(-0.1, 0.1) * math.max(0, slot - spot - 0.1)
		local at = if k % 2 == 1
			then Vector3.new(-W / 2 + spot / 2 - 0.15, (y0 + tier1) / 2 + 0.07, zs)
			else Vector3.new(r.range(-W * 0.2, W * 0.2), tier1 + spot / 2 - 0.25, zs)
		table.insert(
			out,
			B(
				Vector3.new(spot, spot, spot),
				at,
				hex(c.spot or c.under),
				{ name = "Spot", collide = false, shadow = false }
			)
		)
	end
	if p.leaves then
		local leaf = hex(c.leaf)
		table.insert(out, box(-1.4, 1.4, 0, 0.25, -0.45, 0.45, leaf, { name = "Leaf", collide = false }))
		table.insert(out, box(-0.5, 0.5, 0, 0.3, -1.3, 1.3, leaf, { name = "Leaf", collide = false }))
	end
	return out
end

-- Гигантские грибы G1 + G2: две толстые светлые ножки рядом вдоль стены, общая красная шляпка ступенями со светлой
-- каймой и светлыми квадратами на грани к оси.
function CanyonPlants.GiantMushroom(_r: Rng, p: any, ctx: Ctx): Bricks
	local c = p.colors
	local stem, rim, cap = hex(c.stem), hex(c.rim), hex(c.cap)
	local s1, s2 = p.stems[1], p.stems[2] - 0.2
	local za, zb = -(s1 / 2 + p.gap / 2), s2 / 2 + p.gap / 2
	local xin, xout = p.inner - ctx.x, p.outer - ctx.x
	local half = p.capLen / 2
	local y0 = p.stemH
	local h1, h2 = p.capH * 0.45, p.capH * 0.33
	local out: Bricks = {
		box(-s1 / 2, s1 / 2, 0, y0 + 0.3, za - s1 / 2, za + s1 / 2, stem, { name = "Stem" }),
		box(-s2 / 2, s2 / 2, 0, y0 + 0.3, zb - s2 / 2, zb + s2 / 2, stem, { name = "Stem" }),
		box(xin, xout, y0, y0 + 0.6, -half, half, rim, { name = "Rim" }),
		box(xin + 0.25, xout - 0.25, y0 + 0.6, y0 + 0.6 + h1, -half + 0.25, half - 0.25, cap, { name = "Cap" }),
		box(xin + 2, xout - 1, y0 + 0.6 + h1, y0 + 0.6 + h1 + h2, -half + 2.5, half - 2.5, cap, { name = "Cap" }),
		box(xin + 4.5, xout - 2.5, y0 + 0.6 + h1 + h2, y0 + 0.6 + p.capH, -half + 6, half - 6, cap, { name = "Cap" }),
	}
	local sq = 2
	local yq = y0 + 0.6 + h1 / 2
	for _, z in { -9, -3, 3, 9 } do
		table.insert(
			out,
			box(
				xin + 0.1,
				xin + 0.4,
				yq - sq / 2,
				yq + sq / 2,
				z - sq / 2,
				z + sq / 2,
				rim,
				{ name = "Square", collide = false }
			)
		)
	end
	local yq2 = y0 + 0.6 + h1 + h2 / 2
	for _, z in { -5, 5 } do
		table.insert(
			out,
			box(xin + 1.85, xin + 2, yq2 - 0.8, yq2 + 0.8, z - 0.8, z + 0.8, rim, { name = "Square", collide = false })
		)
	end
	return out
end

-- Огромный гриб правой стороны: светлая рельефная ножка, ярусы тёмно-красных шляпок со светлыми поясами (без
-- рамок-«окон», §7-9), маленькая шляпка на макушке.
function CanyonPlants.HugeMushroom(_r: Rng, p: any, ctx: Ctx): Bricks
	local c = p.colors
	local H, S = p.height, p.stem
	local stem, belt, cap = hex(c.stem), hex(c.belt), hex(c.cap)
	local xin, xout = p.inner - ctx.x, p.outer - ctx.x
	local out: Bricks = {
		box(-S / 2, S / 2, 0, H - 2, -S / 2, S / 2, stem, { name = "Stem" }),
	}
	local n = #p.caps
	for k, len in p.caps do
		local y = H * (0.25 + 0.67 * (k - 1) / (n - 1))
		local inset = (k - 1) * 0.8
		table.insert(out, box(xin + inset, xout - inset, y, y + 3.2, -len / 2, len / 2, cap, { name = "Cap" }))
		table.insert(
			out,
			box(
				xin + inset + 0.4,
				xout - inset - 0.4,
				y - 0.9,
				y,
				-len / 2 + 0.4,
				len / 2 - 0.4,
				belt,
				{ name = "Belt" }
			)
		)
		if k < n then
			local ry = y + 3.2 + (H * 0.67 / (n - 1) - 4.1) / 2
			table.insert(
				out,
				box(-S / 2 - 0.3, S / 2 + 0.3, ry - 0.3, ry + 0.3, -S / 2 - 0.3, S / 2 + 0.3, stem, { name = "Rib" })
			)
		end
	end
	table.insert(out, box(-S * 0.7, S * 0.7, H - 2, H, -S * 0.7, S * 0.7, cap, { name = "Cap" }))
	return out
end

-- Синие цветы-кубики на коротких стеблях.
function CanyonPlants.FlowerCubes(r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local H, W = p.height, p.width
	local out: Bricks = {}
	for k = 1, 3 do
		local z = -W / 2 + 0.65 + (k - 1) * (W - 1.3) / 2
		local x = r.range(-0.5, 0.5)
		local top = H - (if k == 2 then 0 else r.range(0.3, 0.9))
		table.insert(
			out,
			box(x - 0.15, x + 0.15, 0, top - 1.1, z - 0.15, z + 0.15, hex(c.stem), { name = "Stem", collide = false })
		)
		table.insert(
			out,
			box(
				x - 0.65,
				x + 0.65,
				top - 1.3,
				top,
				z - 0.65,
				z + 0.65,
				hex(c.flower),
				{ name = "Flower", collide = false }
			)
		)
	end
	return out
end

-- Ступенчатый куст-конус с красно-оранжевыми цветами.
function CanyonPlants.StepBush(r: Rng, p: any, _ctx: Ctx): Bricks
	local c = p.colors
	local H, W = p.height, p.width
	local leaf, flower = hex(c.leaf), hex(c.flower)
	local out: Bricks = {}
	local fractions = { 1, 0.74, 0.5, 0.27 }
	local h = H / #fractions
	for k, f in fractions do
		local w = W * f
		table.insert(out, box(-w / 2, w / 2, (k - 1) * h, k * h, -w * 0.45, w * 0.45, leaf, { name = "Bush" }))
	end
	for k = 1, p.flowers do
		local tier = (k - 1) % 3 + 1
		local w = W * fractions[tier]
		local y = (tier - 1) * h + h / 2 + 0.11
		table.insert(
			out,
			B(Vector3.new(1.2, 1.2, 1.2), Vector3.new(-w / 2 + 0.3, y, r.range(-w * 0.3, w * 0.3)), flower, {
				name = "Flower",
				collide = false,
			})
		)
	end
	return out
end

-- Круглый куст: три блока холмиком.
function CanyonPlants.RoundBush(_r: Rng, p: any, _ctx: Ctx): Bricks
	local H, W = p.height, p.width
	local leaf = hex(p.colors.leaf)
	return {
		box(-W * 0.38, W * 0.38, 0, H * 0.45, -W / 2, W / 2, leaf, { name = "Bush" }),
		box(-W * 0.31, W * 0.33, H * 0.45, H * 0.8, -W * 0.39, W * 0.37, leaf, { name = "Bush" }),
		box(-W * 0.2, W * 0.18, H * 0.8, H, -W * 0.24, W * 0.22, leaf, { name = "Bush" }),
	}
end

-- Общие детали для строителей растений зон 5–12 (World/CanyonZones/Zone<N>, D84 п.9): не растение, а набор функций.
CanyonPlants.Kit = {
	B = B,
	UPRIGHT = UPRIGHT,
	hex = hex,
	pick = pick,
	box = box,
	offSeam = offSeam,
}

return CanyonPlants
