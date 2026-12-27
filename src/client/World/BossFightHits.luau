--!strict
-- Удары боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, 5.2, 5.3, 5.5; черновик — docs/boss_fight_draft/fx_udary.js): плиты, комья и
-- трещины, молнии и следы от них, шаги, когти, рёв, лучи Ловибума. Конец боя — Shared/BossFightEnd (D140).
-- Почти всё считается заново каждый кадр по времени боя; частицы — одним залпом, когда время прошло отметку.
-- Часы эффектов — часы мира (в замедлении тянутся), у молний — секунды показа. Точки — в осях сцены.
-- Зависит от Shared/BossFightClip, World/BossFightDraw, World/BossFightStorm (цвет ночной земли).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Clip = require(Shared:WaitForChild("BossFightClip"))
local Data = require(Shared:WaitForChild("Config"):WaitForChild("BossFight"))
local Draw = require(Client:WaitForChild("World"):WaitForChild("BossFightDraw"))
local Storm = require(Client:WaitForChild("World"):WaitForChild("BossFightStorm"))

local BossFightHits = {}
BossFightHits.__index = BossFightHits

local hex = Draw.Hex
local S = Data.DogScale
local UP = Vector3.new(0, 1, 0)
local RAGE = 21.75
local FREE = Clip.Marks.ink[5] -- комикс кончился: дальше бойцов ведёт Shared/BossFightEnd
local CELL = 4 -- сетка плит, стадов
local WAVE = 52 -- скорость волны
local PLATE = Vector3.new(3.6, 1.9, 3.6)
local ICE, GOLD, BLUE = hex("BFEAFF"), hex("FFC55A"), hex("2F9DFF")
local WHITE, BLACK = hex("FFFFFF"), hex("02040A")
local MUZZLE = Vector3.new(0, 1.5, 0) -- кристалл Ловибума от его низа

-- точка {вправо, вперёд, вверх}
local function pt(x: number, forward: number, y: number?): Vector3
	return Vector3.new(x, y or 0, -forward)
end
local function clamp(x: number): number
	return math.clamp(x, 0, 1)
end
local function sm(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end
local function ramp(t: number, a: number, b: number): number
	return sm((t - a) / (b - a))
end

type Hit = {
	t: number,
	p: Vector3,
	r: number, -- докуда идёт волна
	h: number, -- высота плит
	tr: number, -- размер трещины
	n: number, -- комьев
	dir: Vector3?, -- куда бьёт
	gold: boolean?,
	w: number,
	i: number,
	chunks: { any },
}
local function hit(
	t: number,
	p: Vector3,
	r: number,
	h: number,
	tr: number,
	n: number,
	dir: Vector3?,
	gold: boolean?
): Hit
	return { t = t, p = p, r = r, h = h, tr = tr, n = n, dir = dir, gold = gold, w = 0, i = 0, chunks = {} }
end
local HITS: { Hit } = {
	hit(6.23, pt(0, 2), 25, 4.2, 25, 44),
	hit(10.54, pt(-12, -9.6), 12, 1.9, 11, 22, Vector3.new(-1, 0, 0.12)),
	hit(12.35, pt(-5.4, -6.6), 27, 3.4, 25, 36),
	hit(18.38, pt(0, -54), 11, 1.7, 11, 14),
	hit(19.43, pt(-1.5, -67), 21, 3, 21, 44, Vector3.new(0.25, 0, 1)),
	hit(26.79, pt(-0.8, -64), 11, 2, 0, 16),
	hit(40.03, pt(0, -23.6), 14, 1.7, 10, 16, nil, true), -- герой опустился на колено (D140)
}
local BOLTS = {
	{ t = 3.23, a = pt(-10, 150, 115), b = pt(9, 126, 0), n = 9 },
	{ t = 8.43, a = pt(26, 60, 100), b = pt(33, 34, 36), n = 6 },
	{ t = 11.61, a = pt(-52, 20, 90), b = pt(-34, 9, 20), n = 7 },
	{ t = 15.59, a = pt(30, 40, 95), b = pt(15, 16, 0), n = 8 },
	{ t = 20.3, a = pt(-34, -120, 95), b = pt(-20, -92, 0), n = 8 },
	{ t = 27.8, a = pt(-22, -66, 95), b = pt(-14, -52, 0), n = 8 },
}
-- касания лап {T, вправо, вперёд}
-- stylua: ignore
local STEPS = {
	{ 3.15, 7.6, 107.7 }, { 3.23, -0.5, 104.8 }, { 3.45, 6.5, 85.7 }, { 3.53, -0.8, 82.1 }, { 3.82, 6, 79.7 },
	{ 3.9, -2.2, 75.9 }, { 4.13, 4.9, 55 }, { 4.22, -2.4, 51.4 }, { 4.35, 5, 53.7 }, { 4.4, -2.9, 51.9 },
	{ 4.68, 4.6, 38.1 }, { 6.18, 3.6, 0.5 }, { 6.18, -3.6, 0.5 }, { 6.28, 4, 11.6 }, { 6.28, -4, 11.6 },
	{ 6.78, -4.5, 2 }, { 6.9, -2, -1 }, { 6.93, 0.3, 12 }, { 7.08, -7.2, 3.8 }, { 7.13, 5.7, 6.2 },
	{ 7.85, -4.4, -4.7 }, { 7.85, -10.1, 1.6 }, { 7.85, 4, 3.3 }, { 7.85, -1.4, 9.2 }, { 10.45, -12, 0.5 },
	{ 10.52, -12, -9.6 }, { 10.7, 0.3, -2.6 }, { 10.88, -2.9, 5 }, { 11.12, -8.2, -6.5 }, { 11.62, 2, 3.2 },
	{ 11.73, -4.9, 6.6 }, { 12.32, -2.5, -8.2 }, { 12.32, -9.1, -5.8 }, { 13.15, 1.2, 8.6 }, { 13.23, -7.4, -2.1 },
	{ 13.4, 1.8, -1.8 }, { 13.42, -5.3, 9.3 }, { 14.03, 2.3, -0.4 }, { 14.23, -4.2, 0.7 }, { 14.38, 3.9, 12 },
	{ 14.52, -4, 12.8 }, { 14.63, 3.5, 2.5 }, { 14.63, -3.6, 2.5 }, { 14.65, 4, 13.2 }, { 15.17, 4.1, -0.5 },
	{ 15.23, -3, -1.6 }, { 15.58, 4.6, 3.9 }, { 15.67, -3.4, 2.4 }, { 15.88, 4.2, -12.6 }, { 15.97, -3, -14.6 },
	{ 16.23, 4.6, -12.3 }, { 16.3, -3.4, -14.8 }, { 18.35, 3.8, -54 }, { 18.35, -3.8, -54 }, { 19.28, 0.2, -60 },
	{ 19.38, -1.1, -51.9 }, { 20.6, 3.5, -60.4 }, { 20.65, -6.6, -68.1 }, { 20.67, -7.4, -60.1 },
	{ 21.07, 3.3, -58.1 }, { 21.12, -5, -58 }, { 21.15, 2.7, -68.9 }, { 21.22, -5, -68.7 },
	{ 7.23, -15.4, -9.4, 1.5 }, { 11.23, -16.4, -18.3, 1.5 }, { 14.65, 1.4, -39, 1.5 },
}
local SKIDS = { { 7.2, 9.31 }, { 14.63, 15.33 }, { 16.46, 18.29 } }
local STONES = { { t = 6.23, f = 2 }, { t = 8.37, f = -4 }, { t = 12.35, f = -6 }, { t = 19.43, f = -66 } }
local CLAWS = {
	{ a = 5.83, b = 6.23, paws = { "FL", "FR" }, w = 1.5, big = false },
	{ a = 10.26, b = 10.54, paws = { "FL" }, w = 1.9, big = true },
	{ a = 12.14, b = 12.35, paws = { "FL", "FR" }, w = 1.9, big = false },
}
local GROOVES = {
	{ t = 10.51, p = pt(-9.5, -7.1), v = Vector3.new(-1, 0, 0.02), len = 14.5, w = 1.5 },
	{ t = 10.51, p = pt(-9.5, -9.4), v = Vector3.new(-1, 0, 0.1), len = 17, w = 1.5 },
	{ t = 10.51, p = pt(-9.5, -11.7), v = Vector3.new(-1, 0, 0.18), len = 14.5, w = 1.5 },
	{ t = 19.37, p = pt(-4.1, -49), v = Vector3.new(-0.02, 0, 1), len = 17, w = 3.4 },
	{ t = 19.37, p = pt(1.1, -49), v = Vector3.new(0.02, 0, 1), len = 17, w = 3.4 },
}
local PAWS = { FL = "FLowerL", FR = "FLowerR", BL = "BLowerL", BR = "BLowerR" }
local AIM = {
	Jaw = Vector3.new(0, -0.2, 2.2) * S,
	Belly = Vector3.new(0, -1.3, 0.8) * S,
	Paw = Vector3.new(0, -1.6, 0) * S,
	Torso = Vector3.zero,
}
local AIM_JOINT = { Jaw = "Jaw", Belly = "Torso", Paw = "BLowerR", Torso = "Torso" }

local function key(x: number, z: number): number
	return math.round(x / CELL) * 1000 + math.round(z / CELL)
end

-- ── цвета земли: свои у каждой зоны, ночью темнее ────────────────────────────────────────────────────────────────────
local function groundColors(feet: Vector3): { Color3 }
	local world = workspace:FindFirstChild("World")
	local map = world and world:FindFirstChild("Map")
	local best: { { any } } = {}
	for _, d in if map then map:GetDescendants() else {} do
		if d:IsA("BasePart") and d.Parent and d.Parent.Name == "Floor" and d.Name == "Cell" then
			local at = d.Position - feet
			table.insert(best, { Vector3.new(at.X, 0, at.Z).Magnitude, d.Color })
		end
	end
	table.sort(best, function(a, b)
		return a[1] < b[1]
	end)
	local first = if best[1] then best[1][2] else hex("7FB52E")
	local second = first
	for i = 2, math.min(#best, 12) do
		if best[i][2] ~= first then
			second = best[i][2]
			break
		end
	end
	return { first, second, hex("8A6A3C"), hex("6D5230"), hex("9B7A48") }
end

-- ── сборка ──────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Клетки, где потом стоят лапы, игрок и низкая камера: там ничего не лежит. Значение — до какого времени занято.
local function occupied(): { [number]: number }
	local busy: { [number]: number } = {}
	local function mark(x: number, z: number, t: number)
		local k = key(x, z)
		busy[k] = math.max(busy[k] or 0, t)
	end
	for _, step in STEPS do
		mark(step[2], -step[3], step[1])
	end
	for t = 3, 43.6, 0.12 do
		local pose = Clip.Pose(t)
		if pose.hips.Y < 5 then
			mark(pose.hips.X, pose.hips.Z, t)
		end
		local eye = pose.eye
		if eye.Y < 4 and t < 35 then
			for a = -3, 3 do
				for b = -3, 3 do
					mark(eye.X + a * CELL, eye.Z + b * CELL, t)
				end
			end
			if pose.fov < 45 then
				-- длинный объектив: чист весь коридор до бойцов
				local n = (pose.look - eye) * Vector3.new(1, 0, 1)
				n = if n.Magnitude > 0.01 then n.Unit else Vector3.new(0, 0, -1)
				for d = 0, 48, 3 do
					for a = -10, 10, 3 do
						mark(eye.X + n.X * d - n.Z * a, eye.Z + n.Z * d + n.X * a, t)
					end
				end
			end
		end
	end
	return busy
end

local function build(self: any)
	local busy = occupied()
	local cells: { [number]: any } = {}
	local list = {}
	for i, u in HITS do
		u.w, u.i = Clip.Clock(u.t), i
		local rng = Random.new(math.round(u.t * 100))
		local n = math.ceil(u.r / CELL) + 1
		for a = -n, n do
			for b = -n, n do
				local x = (math.round(u.p.X / CELL) + a) * CELL
				local z = (math.round(u.p.Z / CELL) + b) * CELL
				local dx, dz = x - u.p.X, z - u.p.Z
				local r = math.sqrt(dx * dx + dz * dz)
				local j, e = rng:NextNumber(), rng:NextNumber()
				if r <= u.r and r >= (if u.gold then 3.6 else 1.5) then
					-- у направленных ударов земля встаёт валом впереди
					local along = if u.dir then clamp(0.35 + 0.75 * (dx * u.dir.X + dz * u.dir.Z) / r) else 1
					if along >= 0.1 then
						local k, q = key(x, z), r / u.r
						local free = (busy[k] or 0) <= u.t and not (x < -9 and x > -29 and math.abs(z - 9.6) < 5)
						local lie = 0
						if free and q > 0.3 and q < 0.85 and j < (if u.gold then 0.85 else 0.5) then
							lie = (0.35 + e * 0.9) * (if u.dir then 0.5 + along * 0.9 else 1)
						end
						local cell = cells[k]
						if not cell then
							cell = {
								x = x,
								z = z,
								key = "p" .. k,
								hits = {},
								tone = (math.round((x + 50) / 12) + math.round((z + 500) / 12)) % 2 + 1,
								turn = j - 0.5,
							}
							cells[k] = cell
							table.insert(list, cell)
						end
						table.insert(cell.hits, {
							at = u.w + r / WAVE,
							hit = i,
							dx = dx / r,
							dz = dz / r,
							h = u.h * along * (1 - q * 0.55) * (0.75 + 0.5 * e),
							lie = lie,
						})
					end
				end
			end
		end
		-- комья
		rng = Random.new(math.round(u.t * 100) + 7)
		u.chunks = {}
		for q = 1, math.min(u.n, if self.low then 8 else 24) do
			local a = rng:NextNumber() * 6.283
			if u.dir then
				a = math.atan2(u.dir.Z, u.dir.X) + (rng:NextNumber() - 0.5) * 2.6
			end
			local vy = (13 + rng:NextNumber() * 30) * (0.35 + u.h / 5)
			local z = (0.45 + rng:NextNumber() ^ 2 * 1.9) * (0.6 + u.h / 7)
			local chunk = {
				key = "c" .. i .. "_" .. q,
				dx = math.cos(a),
				dz = math.sin(a),
				speed = (7 + rng:NextNumber() * 21) * (0.5 + u.r / 42),
				vy = vy,
				z = z,
				from = if u.gold then 4.5 else 2.5,
				land = 2 * vy / 78,
				c1 = rng:NextNumber(),
				c2 = rng:NextNumber(),
				c3 = rng:NextNumber(),
				stay = false,
			}
			local far = chunk.from + chunk.speed * chunk.land + 1.6
			chunk.stay = z > 0.95 and (busy[key(u.p.X + chunk.dx * far, u.p.Z + chunk.dz * far)] or 0) <= u.t
			table.insert(u.chunks, chunk)
		end
	end
	self.cells = list
end

function BossFightHits.New(context: any): any
	local draw = context.draw
	local self: any = setmetatable({
		draw = draw,
		low = context.low,
		feet = context.feet,
		folder = context.folder,
		joints = context.joints, -- поза клипа → суставы пса
		past = {}, -- недавние места лап и Ловибума: кадр 1/240 с → {FL, FR, BL, BR, ball}
		pastCount = 0,
		tones = {},
	}, BossFightHits)
	build(self)
	local ground = groundColors(context.feet)
	self.ground = {}
	for i, day in ground do
		local night = Storm.Shades(day)
		-- у комьев и плит ночью свет чуть ярче пола: иначе они сливаются с землёй
		self.ground[i] = { day = day, night = night:Lerp(hex("3F7E93"), if i <= 2 then 0.3 else 0.12) }
	end
	local few = if self.low then 0.35 else 1
	self.few = few
	-- залп по кругу от места удара
	local ring = Instance.new("Part")
	ring.Name = "HitRing"
	ring.Transparency = 1
	ring.Anchored = true
	ring.CanCollide = false
	ring.CanQuery = false
	ring.CanTouch = false
	ring.CastShadow = false
	ring.Size = Vector3.new(6, 0.4, 6)
	ring.Parent = context.folder
	self.ring = ring
	local grid = {
		FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4,
		FlipbookMode = Enum.ParticleFlipbookMode.OneShot,
		Rotation = NumberRange.new(0, 360),
	}
	local function dust(props: { [string]: any }, parent: Instance?): ParticleEmitter
		for k, v in grid do
			props[k] = v
		end
		props.Color = props.Color or ColorSequence.new(hex("6F8FA8"))
		props.LightInfluence = 0
		return draw:Emitter("Dust", props, parent)
	end
	self.dust = dust({
		Shape = Enum.ParticleEmitterShape.Cylinder,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward,
		EmissionDirection = Enum.NormalId.Top,
		Lifetime = NumberRange.new(0.75, 1.3),
		Drag = 2.6,
		Size = NumberSequence.new(4, 11),
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.6),
			NumberSequenceKeypoint.new(0.3, 0.55),
			NumberSequenceKeypoint.new(1, 1),
		}),
		Speed = NumberRange.new(20, 30),
	}, ring)
	self.puff = dust({
		Lifetime = NumberRange.new(0.5, 0.9),
		Drag = 2,
		Speed = NumberRange.new(2, 5),
		SpreadAngle = Vector2.new(75, 75),
		EmissionDirection = Enum.NormalId.Top,
		Size = NumberSequence.new(2.2, 6),
		Transparency = NumberSequence.new(0.55, 1),
	})
	self.skid = dust({
		Lifetime = NumberRange.new(0.4, 0.6),
		Speed = NumberRange.new(3, 6),
		SpreadAngle = Vector2.new(50, 50),
		EmissionDirection = Enum.NormalId.Top,
		Size = NumberSequence.new(1.2, 5),
		Transparency = NumberSequence.new(0.62, 1),
		Rate = 0,
		Enabled = true,
	})
	self.drops = draw:Emitter("Glow", {
		EmissionDirection = Enum.NormalId.Top,
		SpreadAngle = Vector2.new(55, 55),
		Speed = NumberRange.new(12, 26),
		Acceleration = Vector3.new(0, -60, 0),
		Lifetime = NumberRange.new(0.4, 0.8),
		Size = NumberSequence.new(0.42, 0.15),
		Color = ColorSequence.new(ICE),
		LightEmission = 1,
		Transparency = NumberSequence.new(0.1, 0.8),
	})
	-- струи короны и искры — штрихи вдоль скорости
	local function strokes(props: { [string]: any }): ParticleEmitter
		props.Orientation = Enum.ParticleOrientation.VelocityParallel
		props.Rotation = NumberRange.new(90)
		props.LightEmission = 1
		props.EmissionDirection = props.EmissionDirection or Enum.NormalId.Top
		return draw:Emitter("Streak", props)
	end
	self.crown = strokes({
		SpreadAngle = Vector2.new(48, 48),
		Speed = NumberRange.new(24, 44),
		Acceleration = Vector3.new(0, -70, 0),
		Lifetime = NumberRange.new(0.42, 0.7),
		Size = NumberSequence.new(3, 6),
		Squash = NumberSequence.new(0.8),
		Color = ColorSequence.new(hex("9FD6F5")),
		Transparency = NumberSequence.new(0.35, 1),
	})
	self.sparks = strokes({
		SpreadAngle = Vector2.new(80, 80),
		Speed = NumberRange.new(26, 62),
		Drag = 3,
		Acceleration = Vector3.new(0, -30, 0),
		Lifetime = NumberRange.new(0.4, 0.7),
		Size = NumberSequence.new(1.6, 0.7),
		Color = ColorSequence.new(hex("D9F4FF")),
		Transparency = NumberSequence.new(0, 1),
	})
	self.wind = strokes({
		SpreadAngle = Vector2.new(17, 17),
		Speed = NumberRange.new(45, 75),
		Lifetime = NumberRange.new(0.35, 0.55),
		Size = NumberSequence.new(1.8),
		Color = ColorSequence.new(ICE),
		-- у самой пасти штрихи сливаются в белое пятно: проявляются в полёте
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.3, 0.62),
			NumberSequenceKeypoint.new(1, 0.95),
		}),
		Rate = 0,
		Enabled = true,
	})
	self.windDust = dust({
		SpreadAngle = Vector2.new(20, 20),
		EmissionDirection = Enum.NormalId.Top,
		Speed = NumberRange.new(24, 36),
		Lifetime = NumberRange.new(0.6, 0.9),
		Size = NumberSequence.new(4, 9),
		Transparency = NumberSequence.new(0.65, 1),
		Rate = 0,
		Enabled = true,
	})
	self.fur = draw:Emitter("Glow", {
		Speed = NumberRange.new(1, 5),
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -40, 0),
		Lifetime = NumberRange.new(0.5, 0.7),
		Size = NumberSequence.new(0.55, 0.2),
		Color = ColorSequence.new(ICE),
		LightEmission = 1,
		Transparency = NumberSequence.new(0.05, 1),
		Rate = 0,
		Enabled = true,
	})
	-- залпы по времени
	self.events = {}
	local function at(t: number, call: (any) -> ())
		table.insert(self.events, { t = t, call = call })
	end
	for _, u in HITS do
		at(u.t, function()
			local spot = CFrame.new(u.p + UP * 0.3)
			local gold = u.gold == true
			ring.Size = Vector3.new(u.r * 0.5, 0.5, u.r * 0.5)
			ring.CFrame = CFrame.new(self.feet + u.p + UP * (0.6 + u.r * 0.05))
			self.dust.Color = ColorSequence.new(if gold then hex("A8977C") else hex("6F8FA8"))
			self.dust.Speed = NumberRange.new(u.r * 1.1, u.r * 1.9)
			self.dust.Size = NumberSequence.new(u.r * 0.2, u.r * 0.42)
			self.dust:Emit(math.floor((6 + 0.7 * u.r) * few))
			local tone = ColorSequence.new(if gold then hex("FFE9BD") else ICE)
			self.drops.Color = tone
			draw:Burst(self.drops, spot, 2.4 * u.r * few)
			self.crown.Color = ColorSequence.new(if gold then hex("FFD9A0") else hex("9FD6F5"))
			self.crown.Speed = NumberRange.new(9 + u.h * 5, 14 + u.h * 9)
			self.crown.Size = NumberSequence.new(1.5 + u.h * 0.5, 2.4 + u.h)
			local tilt = if u.dir then CFrame.Angles(u.dir.Z * 0.7, 0, -u.dir.X * 0.7) else CFrame.identity
			draw:Burst(self.crown, spot * tilt, 1.7 * u.r * few)
			self.sparks.Size = NumberSequence.new(1.6, 0.7)
			self.sparks.Color = ColorSequence.new(if gold then hex("FFD98A") else hex("D9F4FF"))
			draw:Burst(self.sparks, spot * tilt, 1.2 * u.r * few)
		end)
	end
	for _, b in BOLTS do
		at(b.t, function()
			self.sparks.Size = NumberSequence.new(1.6, 0.7)
			self.sparks.Color = ColorSequence.new(hex("D6ECFF"))
			draw:Burst(self.sparks, CFrame.new(b.b + UP * 0.4), 16 * few)
		end)
	end
	for _, step in STEPS do
		local k = step[4] or 1
		at(step[1], function()
			local spot = CFrame.new(step[2], 0.4, -step[3])
			self.drops.Color = ColorSequence.new(ICE)
			draw:Burst(self.drops, spot, (if k > 1 then 14 else 7) * few)
			draw:Burst(self.puff, spot, 3 * few)
		end)
	end
	-- size — вблизи камеры искры мельче, иначе засвечивают героя
	local function sparks(t: number, tone: string, n: number, spot: () -> Vector3, size: number?)
		at(t, function()
			local z = size or 1.6
			self.sparks.Size = NumberSequence.new(z, z * 0.45)
			self.sparks.Color = ColorSequence.new(hex(tone))
			draw:Burst(self.sparks, CFrame.new(spot()), n * few)
		end)
	end
	sparks(13.52, "D8F6FF", 34, function()
		return self.snap
	end)
	self.muzzle, self.hero, self.snap = Vector3.zero, Vector3.zero, Vector3.zero
	return self
end

function BossFightHits.Destroy(_self: any) end

-- ── помощники кадра ─────────────────────────────────────────────────────────────────────────────────────────────────
local function tone(self: any, i: number): Color3
	local own = self.ground[i]
	local k = math.round(self.storm * 10)
	local id = i * 100 + k
	local c = self.tones[id]
	if not c then
		c = own.day:Lerp(own.night, k / 10)
		self.tones[id] = c
	end
	return c
end

-- Кубик не должен закрывать лица и лезть в объектив: 1 — виден, 0 — убран.
local function open(self: any, p: Vector3, size: number): number
	local eye = self.eye
	local to = p - eye
	local d = to.Magnitude
	local k = sm((d - 6 - size) / 6)
	if k <= 0 or self.t < 5.9 then
		return k
	end
	for _, face in self.faces do
		local line = face.p - eye
		local far = line.Magnitude
		local dir = line / far
		local along = to:Dot(dir)
		if along > 0 and along < far - 2 then
			local off = (to - dir * along).Magnitude * far / along
			k *= sm((off - face.r) / (face.r * 0.6))
		end
	end
	return k
end

local function disc(self: any, p: Vector3, r: number, c: Color3, o: number, add: boolean?)
	self.draw:Card("Shock", { p = p, w = r * 2.3, c = c, o = math.min(1, o), add = add == true, n = UP, order = 0.4 })
end

local function crack(self: any, p: Vector3, size: number, y: number, roll: number, c: Color3, o: number, add: boolean)
	self.draw:Card("Cracks", {
		p = Vector3.new(p.X, y, p.Z),
		w = size * 2.5,
		c = c,
		o = o,
		add = add,
		n = UP,
		roll = roll,
		order = if add then 0.2 else 0.1,
	})
end

-- ── плиты, комья, удары ─────────────────────────────────────────────────────────────────────────────────────────────
local function plates(self: any)
	local w = self.w
	local near = 9 * math.max(1, 62 / self.fov)
	local eye = self.eye
	local rise, rest = {}, {}
	for _, cell in self.cells do
		if w >= cell.hits[1].at then
			local y, tx, tz, last = 0, 0, 0, 0
			for _, q in cell.hits do
				local d = w - q.at
				if d < 0 then
					break
				end
				local up = if d < 0.1 then sm(d / 0.1) else 0.5 + 0.5 * math.cos(math.pi * clamp((d - 0.1) / 0.5))
				local first = d < 0.1
				local h = q.h * up + (if first then 0 else q.lie * (1 - up))
				if first then
					h = math.max(h, y)
				end
				local lean = q.h * up * 0.17 + (1 - up) * q.lie * 0.36
				y, tx, tz = h, q.dz * lean, -q.dx * lean
				last = q.at
			end
			y *= sm((math.sqrt((cell.x - eye.X) ^ 2 + (cell.z - eye.Z) ^ 2) - near) / 6)
			if y >= 0.07 then
				local dist = (Vector3.new(cell.x, 0, cell.z) - eye).Magnitude
				table.insert(if w - last < 0.7 then rise else rest, { cell, y, tx, tz, dist })
			end
		end
	end
	-- в ярости и на столкновении место в запасе нужно камешкам и глыбам
	local room = if self.t > 27.7 then 44 elseif self.t > RAGE and self.t < 27.7 then 60 else 84
	if self.low then
		room = room * 2 // 5
	end
	for _, list in { rise, rest } do
		if #list > room then
			table.sort(list, function(a, b)
				return a[5] < b[5]
			end)
		end
		for i = 1, math.min(#list, room) do
			local cell, y, tx, tz = list[i][1], list[i][2], list[i][3], list[i][4]
			local cf = CFrame.new(cell.x, y - 0.8, cell.z) * CFrame.Angles(tx, cell.turn * 0.3, tz)
			self.draw:Cube(cell.key, cf, PLATE, tone(self, cell.tone))
		end
		room -= math.min(#list, room)
	end
end

local function hits(self: any)
	local draw, w, t = self.draw, self.w, self.t
	for i = #HITS, 1, -1 do
		local u = HITS[i]
		local d = w - u.w
		if d < 0 then
			continue
		end
		d += 0.035 -- на остановке удара комья и кольцо уже видны
		-- яма и трещины остаются, свет в них гаснет
		local y = 0.12 + i * 0.015
		draw:Card("Glow", {
			p = Vector3.new(u.p.X, y, u.p.Z),
			w = u.r * (if u.gold then 1.1 else 1.5),
			c = hex("03050A"),
			o = 0.62,
			n = UP,
		})
		if u.tr > 0 then
			local size = u.tr * (0.3 + 0.7 * clamp(d / 0.14))
			crack(self, u.p, size, y + 0.02, u.t * 10, BLACK, 0.95, false)
			local hot = if u.gold
				then 0.9 * math.exp(-math.max(0, d - 0.07) * 11) + 0.5 * self.swing
				else math.exp(-math.max(0, d - 0.15) * 2.1)
			if hot > 0.02 then
				crack(self, u.p, size, y + 0.05, u.t * 10, if u.gold then hex("FFC25A") else hex("8FDCFF"), hot, true)
				crack(self, u.p, size, y + 0.06, u.t * 10, WHITE, hot * hot * 0.8, false)
				draw:Card("Glow", {
					p = Vector3.new(u.p.X, y + 0.1, u.p.Z),
					w = u.tr * 0.9,
					c = if u.gold then hex("FF9D2E") else BLUE,
					o = 0.75 * hot,
					add = true,
					n = UP,
				})
			end
		end
		-- комья летят дугой, крупные остаются лежать
		for _, q in u.chunks do
			local e = math.min(d, q.land)
			local r = q.from + q.speed * e + (if d > q.land then 1.6 * (1 - math.exp(-(d - q.land) * 5)) else 0)
			local high = q.vy * e - 39 * e * e
			if d > q.land then
				high = math.max(0, math.sin((d - q.land) * 11) * 0.9 * clamp(1 - (d - q.land) * 2.8))
			end
			local p = Vector3.new(u.p.X + q.dx * r, high + q.z * 0.3, u.p.Z + q.dz * r)
			local k = (if q.stay then 1 else 1 - ramp(d - q.land, 0.1, 0.5)) * open(self, p, q.z)
			if k > 0.05 then
				local c = if q.c1 > 0.42 then 3 + math.floor(q.c2 * 3) else 1 + math.floor(q.c2 * 2)
				draw:Cube(
					q.key,
					CFrame.new(p) * CFrame.Angles(e * (4 + q.c1 * 8), q.c2 * 6, e * q.c3 * 8),
					Vector3.one * q.z * k,
					tone(self, c)
				)
			end
		end
		if d < 1.6 then
			-- вспышка под лапами и кольцо ветра
			draw:Card("Glow", {
				p = u.p + UP * 2,
				w = u.r * 1.9,
				c = if u.gold then hex("FFB95A") else hex("3FA9FF"),
				o = (if u.gold then 0.36 else 0.3 + u.r * 0.02) * math.exp(-d * 9),
				add = true,
				order = 1,
			})
			draw:Card("Spark", {
				p = u.p + UP * 1.6,
				w = u.r * 1.4,
				c = hex("E8F8FF"),
				o = math.exp(-d * 13),
				add = true,
				order = 1.2,
			})
			local e = 1 - math.exp(-d * 4.2)
			disc(self, u.p + UP * 0.5, 2 + u.r * 1.7 * e, if u.gold then GOLD else ICE, 0.95 * math.exp(-d * 4.5))
			disc(self, u.p + UP * 0.8, 1 + u.r * 1.15 * e, WHITE, 0.5 * math.exp(-d * 6))
		end
	end
	-- камни со стен каньона
	for i, k in STONES do
		local d0 = w - Clip.Clock(k.t)
		if d0 > 0 and d0 < 1.6 then
			local rng = Random.new(k.t * 90)
			for q = 1, if self.low then 3 else 8 do
				local side = if q % 2 == 0 then 1 else -1
				local d = d0 - 0.12 - rng:NextNumber() * 0.5
				local z = 1 + rng:NextNumber() * 2.2
				local x = side * (39 - rng:NextNumber() * 4 - clamp(d) * 5)
				local along = -(k.f + (rng:NextNumber() - 0.5) * 64)
				local a = rng:NextNumber() * 6
				local y = 37 - 32 * d * d
				if d > 0 and y > -1 then
					draw:Cube(
						"s" .. i .. "_" .. q,
						CFrame.new(x, y, along) * CFrame.Angles(a + d * 5, a, d * 4),
						Vector3.one * z,
						tone(self, 3 + q % 3)
					)
				end
			end
		end
	end
	-- шаги: кольцо по мокрой земле
	for _, step in STEPS do
		if t >= step[1] and t < step[1] + 1.6 then
			local d = Clip.Since(t, step[1])
			if d < 0.7 then
				disc(
					self,
					Vector3.new(step[2], 0.3, -step[3]),
					1.5 + 6 * (step[4] or 1) * (1 - math.exp(-d * 8)),
					ICE,
					0.5 * math.exp(-d * 7)
				)
			end
		end
	end
end

-- ── молнии ──────────────────────────────────────────────────────────────────────────────────────────────────────────
local function bolts(self: any)
	local draw, t = self.draw, self.t
	for i, b in BOLTS do
		local d = t - b.t
		if d < 0 then
			continue
		end
		local ground = b.b.Y < 1
		if ground and t < 30.4 then
			local y = 0.13 + i * 0.012
			draw:Card("Glow", { p = Vector3.new(b.b.X, y, b.b.Z), w = 11, c = hex("02030A"), o = 0.85, n = UP })
			crack(self, b.b, 9, y + 0.02, i, BLACK, 0.9, false)
			local hot = math.exp(-d * 1.6)
			if hot > 0.03 then
				crack(self, b.b, 9, y + 0.05, i, hex("8FD8FF"), hot, true)
			end
		end
		if d < 1.2 then
			draw:Bolt({ a = b.a, b = b.b, t = d, n = b.n, seed = i + 2 })
			local f = math.exp(-d * 7)
			local z = math.max(5, (b.b - self.eye).Magnitude * math.tan(math.rad(self.fov / 2)) * 0.22)
			local p = b.b + UP * 0.8
			draw:Card("Glow", { p = p, w = z * 1.7, c = hex("5FB2FF"), o = 0.8 * f, add = true })
			draw:Card("Spark", { p = p, w = z * 1.5, c = WHITE, o = f, add = true, roll = 0.3 * i, order = 0.5 })
			if ground then
				disc(self, b.b + UP * 0.4, 2 + 16 * (1 - math.exp(-d * 6)), hex("9FD8FF"), 0.8 * math.exp(-d * 5), true)
			end
		end
	end
end

-- ── следы за лапами и Ловибумом ─────────────────────────────────────────────────────────────────────────────────────
-- Путь точки name (лапа или ball) за последние span секунд боя — из клипа: n + 1 точка от старой к новой.
local function path(self: any, name: string, till: number, span: number, n: number): { Vector3 }
	local out = {}
	for k = 0, n do
		local at = math.max(0, till - span * (1 - k / n))
		local id = math.round(at * 240)
		local spots = self.past[id]
		if not spots then
			local pose = Clip.Pose(at)
			local dog = self.joints(pose)
			spots = { ball = (pose.ball * CFrame.new(0, 1.2, 0)).Position }
			for paw, joint in PAWS do
				spots[paw] = (dog[joint] * CFrame.new(0, -1.6 * S + 1.2, 0)).Position
			end
			self.past[id] = spots
			self.pastCount += 1
			if self.pastCount > 200 then
				self.past, self.pastCount = { [id] = spots }, 1
			end
		end
		out[k + 1] = spots[name]
	end
	return out
end

local function trails(self: any)
	local draw, t = self.draw, self.t
	local n = if self.low then 4 else 6
	-- первый прыжок: за лапами тянутся струи
	local k = ramp(t, 4.91, 5.06) * (1 - ramp(t, 6.17, 6.23))
	if k > 0 then
		for name in PAWS do
			local own = if string.sub(name, 1, 1) == "B" then 1 else 0.6
			local points = path(self, name, t, 0.55, n)
			if not (self.low and own < 1) then
				draw:Ribbon(
					"Streak",
					points,
					function(u)
						return 3.6 * own * u
					end,
					hex("1C7DE0"),
					function(u)
						return 0.55 * k * own * math.sqrt(u)
					end
				)
				draw:Ribbon(
					"Streak",
					points,
					function(u)
						return 1.7 * own * u
					end,
					hex("7FD4FF"),
					function(u)
						return 0.8 * k * own * math.sqrt(u)
					end,
					true,
					0.1
				)
				draw:Ribbon(
					"Solid",
					points,
					function(u)
						return 0.45 * own * u
					end,
					WHITE,
					function(u)
						return k * own * u
					end,
					true,
					0.2
				)
			end
		end
	end
	-- дуги когтей
	for _, g in CLAWS do
		if t >= g.a then
			local d = if t < g.b then 0 else Clip.Since(t, g.b)
			local f = math.exp(-d * (if g.big then 6 else 10))
			if f > 0.04 then
				for _, name in g.paws do
					local points = path(self, name, math.min(t, g.b), if g.big then 0.26 else 0.18, n)
					if points then
						local span = points[#points] - points[1]
						local side = span:Cross(self.eye - points[1 + n // 2])
						side = if side.Magnitude > 0.01 then side.Unit else UP
						for j = if g.big then -1 else 0, if g.big then 1 else 0 do
							local own = {}
							for i, p in points do
								own[i] = p + side * j * 1.9
							end
							local function high(u: number): number
								return u * f * (1 - u * 0.75 * clamp(d * 9))
							end
							local function wide(z: number): (number) -> number
								return function(u)
									return g.w * z * math.sin(math.max(0.05, u) * 3)
								end
							end
							draw:Ribbon("Streak", own, wide(2.2), hex("1C7DE0"), function(u)
								return 0.4 * high(u)
							end)
							draw:Ribbon("Streak", own, wide(0.9), hex("6FD0FF"), function(u)
								return 0.75 * high(u)
							end, true, 0.1)
							draw:Ribbon("Solid", own, wide(0.26), WHITE, high, true, 0.2)
						end
					end
				end
			end
		end
	end
	-- след Ловибума в замахе; в ярости — шире, а на встречном прыжке его заменяет хвост кометы
	local rage = t >= RAGE
	if t > 0.97 and t < FREE and not (t > 26.9 and t < 28.15) then
		local points = path(self, "ball", t, if rage then 0.23 else 0.2, n)
		if points then
			local len = 0
			for i = 2, #points do
				len += (points[i] - points[i - 1]).Magnitude
			end
			local a = clamp((len - 5) / 5)
			if rage then
				a = clamp((len - 2.5) / 4)
				if a > 0 then
					draw:Ribbon(
						"Streak",
						points,
						function(u)
							return 2.6 * u
						end,
						hex("1F9DFF"),
						function(u)
							return 0.6 * u * a
						end,
						true,
						0.1
					)
					draw:Ribbon(
						"Solid",
						points,
						function(u)
							return 0.35 * u
						end,
						hex("E2FBFF"),
						function(u)
							return 0.8 * u * u * a
						end,
						true,
						0.2
					)
				end
			elseif a > 0 then
				draw:Ribbon(
					"Streak",
					points,
					function(u)
						return 2.4 * u
					end,
					hex("0F6FD0"),
					function(u)
						return 0.45 * u * a
					end
				)
				draw:Ribbon(
					"Streak",
					points,
					function(u)
						return u
					end,
					hex("39C8FF"),
					function(u)
						return 0.7 * u * a
					end,
					true,
					0.1
				)
				draw:Ribbon(
					"Solid",
					points,
					function(u)
						return 0.26 * u
					end,
					WHITE,
					function(u)
						return 0.95 * u * a
					end,
					true,
					0.2
				)
			end
		end
	end
	-- борозды от когтей: тёмная канава, на дне свет
	for i, g in GROOVES do
		local d = if t >= g.t then Clip.Since(t, g.t) else -1
		if d >= 0 then
			local len = g.len * clamp(d / 0.18)
			if len > 0.3 then
				local v = g.v.Unit
				local a, b = g.p - v * len * 0.05, g.p + v * len * 1.05
				local mid = (a + b) / 2
				local roll = math.atan2(-v.X, -v.Z)
				local y = 0.2 + i * 0.01
				draw:Card("Glow", {
					p = Vector3.new(mid.X, y, mid.Z),
					w = g.w * 2,
					h = len * 1.35,
					c = BLACK,
					n = UP,
					roll = roll,
					order = 0.1,
				})
				draw:Card("Streak", {
					p = Vector3.new(mid.X, y + 0.06, mid.Z),
					w = g.w * 4,
					h = len * 1.15,
					c = hex("8FDCFF"),
					o = math.exp(-d * 1.8),
					add = true,
					n = UP,
					roll = roll,
					order = 0.2,
				})
			end
		end
	end
end

-- ── рёв ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
local function roar(self: any, frame: any)
	local t = self.t
	local a = ramp(t, 7.78, 7.92) * (1 - ramp(t, 9.31, 9.69))
	self.wind.Rate = if a > 0.1 then 150 * a * self.few else 0
	self.windDust.Rate = if a > 0.1 then 10 * a * self.few else 0
	if t < 7.75 or t > 10.2 then
		return
	end
	local draw, w = self.draw, self.w
	local m = frame.dog.Jaw * Vector3.new(0, -0.1 * S, 2.6 * S)
	local d = frame.pose.hips.Position + UP * 1.6 - m
	local len = d.Magnitude
	d = d.Unit
	local turn = CFrame.lookAt(m, m + d) * CFrame.Angles(-math.pi / 2, 0, 0) -- верх точки — по ветру
	self.wind.Parent.CFrame = turn
	self.windDust.Parent.CFrame = turn
	local since = w - Clip.Clock(7.78)
	local last = Clip.Clock(9.4) - Clip.Clock(7.78)
	for q = 0, 13 do
		local e = since - q * 0.2
		if e >= 0 and e <= 0.75 and q * 0.2 <= last then
			local u = e / 0.75
			local p = m + d * (0.6 + u * (len + 6))
			local r = 1.6 + u * 8.5
			local k = math.sin(math.min(1, u * 5) * 1.57) * (1 - u)
			draw:Card("Shock", { p = p, w = r * 2.3, c = hex("CFEAFF"), o = 0.55 * k, add = true, n = d })
			if not self.low then
				draw:Card("Shock", { p = p - d * 0.8, w = r * 2, c = hex("3F8FE0"), o = 0.45 * k, add = true, n = d })
			end
		end
	end
	if a <= 0 then
		return
	end
	-- дорожка: плиты встают волнами и бегут к игроку, перед ним расступаются
	local torso = frame.dog.Torso.Position
	local from = Vector3.new(torso.X, 0, torso.Z)
	local along = Vector3.new(d.X, 0, d.Z).Unit
	local side = Vector3.new(-along.Z, 0, along.X)
	local hero = Vector3.new(frame.pose.hips.X, 0, frame.pose.hips.Z)
	local reach = (hero - from).Magnitude
	local yaw = math.atan2(along.X, along.Z)
	for i = 0, 8 do
		for j = -2, 2 do
			local x = 5 + i * 2.9
			local close = x > reach - 4
			local y = 1.7
				* math.max(0, math.sin(since * 9 - x * 0.42)) ^ 2
				* a
				* (1 - math.abs(j) * 0.2)
				* clamp((since * 45 - x) / 6)
			if
				y >= 0.1
				and x <= reach + 5
				and not (close and math.abs(j) + 1.4 < 1.5)
				and not (self.low and j % 2 ~= 0)
			then
				local p = from + along * x + side * j * 2.9 * (if close then 1.3 else 1)
				local lean = math.cos(since * 9 - x * 0.42) * 0.28 * a
				draw:Cube(
					"r" .. i .. "_" .. j,
					CFrame.new(p.X, y - 0.8, p.Z) * CFrame.Angles(lean * along.Z, yaw, -lean * along.X),
					Vector3.new(2.55, 1.75, 2.55),
					tone(self, (i + j + 8) % 2 + 1)
				)
			end
		end
	end
end

-- ── лучи Ловибума ───────────────────────────────────────────────────────────────────────────────────────────────────
-- Точка касания: свечение, звезда, мелкие разряды, кольцо.
local function touch(self: any, p: Vector3, k: number)
	local draw, w = self.draw, self.w
	local at = p + (self.eye - p).Unit * 1.2
	local rng = Random.new(math.floor(w * 16) + 5)
	draw:Card("Glow", { p = at, w = (5 + math.sin(w * 47)) * k, c = hex("2AA4FF"), o = 0.4, add = true, order = 0.5 })
	draw:Card("Spark", {
		p = at,
		w = (5 + rng:NextNumber() * 2.2) * k,
		c = hex("DFF8FF"),
		o = 0.75,
		add = true,
		roll = rng:NextNumber() * 0.6,
		order = 0.7,
	})
	for q = 0, if self.low then 1 else 4 do
		local a = q / 5 * 6.283 + rng:NextNumber()
		local r = (2 + rng:NextNumber() * 2.4) * k
		local out = self.cam.RightVector * math.cos(a) * r + self.cam.UpVector * math.sin(a) * r
		draw:Line("Streak", at, at + out, 1.2 * k, BLUE, 0.7, true, 0.6)
		draw:Ribbon(
			"Solid",
			Draw.Jag(at, at + out, rng, 0.5, 2),
			function(u)
				return 0.2 * k * (1 - u * 0.6)
			end,
			hex("F2FDFF"),
			function()
				return 1
			end,
			true,
			0.8
		)
	end
	local u = (w * 2.6) % 1
	draw:Card("Shock", {
		p = at,
		w = (1.5 + u * 7) * k,
		c = hex("7FDCFF"),
		o = 0.6 * (1 - u),
		add = true,
		order = 0.5,
	})
end

local function ray(self: any, a: Vector3, b: Vector3, k: number, tight: boolean, landed: boolean)
	local draw, w = self.draw, self.w
	local d = b - a
	local len = d.Magnitude
	if len < 0.5 then
		return
	end
	d = d.Unit
	local x = UP:Cross(d).Unit
	local y = d:Cross(x)
	local amp = if tight then 0.12 else 0.4
	local n = if self.low then 4 else 8
	local points = {}
	for i = 0, n do
		local u = i / n
		local e = math.sin(u * math.pi) * amp
		points[i + 1] = a
			+ d * u * len
			+ x * math.sin(u * (if tight then 26 else 7) - w * (if tight then 70 else 20)) * e
			+ y * math.cos(u * (if tight then 21 else 6) - w * (if tight then 61 else 17)) * e
	end
	local function z(width: number): (number) -> number
		return function(u)
			return width * k * (1 + 0.18 * math.sin(u * 16 - w * 38))
		end
	end
	local function flat(o: number): (number) -> number
		return function()
			return o
		end
	end
	draw:Ribbon("Streak", points, z(3.2), hex("0B63C8"), flat(0.36))
	draw:Ribbon("Streak", points, z(1.2), hex("35C4FF"), flat(0.6), true, 0.1)
	draw:Ribbon("Solid", points, z(0.5), WHITE, flat(1), true, 0.2)
	if not self.low then
		for s = 0, 1 do
			local coil = {}
			local m = 12
			for i = 0, m do
				local u = i / m
				local turn = u * len * (if tight then 1.5 else 0.95) - w * 17 + s * math.pi
				local r = (0.62 + 0.25 * math.sin(u * 9 + w * 8)) * k * math.min(1, u * 8, (1 - u) * 6 + 0.3)
				coil[i + 1] = a + d * u * len + x * math.cos(turn) * r + y * math.sin(turn) * r
			end
			draw:Ribbon(
				"Solid",
				coil,
				flat(0.2 * k),
				if s == 0 then hex("4FB6FF") else hex("8EF0FF"),
				flat(0.95),
				true,
				0.3
			)
		end
	end
	local rng = Random.new(9)
	for q = 1, if self.low then 2 else 6 do
		local u = 1 - (rng:NextNumber() + w * (1.1 + rng:NextNumber() * 0.7)) % 1
		draw:Card("Spark", {
			p = a + d * u * len,
			w = (1.1 + rng:NextNumber()) * k,
			c = hex("D8FBFF"),
			o = 0.9,
			add = true,
			roll = w * 6 + q,
			order = 0.5,
		})
	end
	draw:Card("Glow", { p = a, w = 4.2 * k, c = hex("2FB4FF"), o = 0.6, add = true, order = 0.3 })
	if landed then
		touch(self, b, k)
	end
end

-- Петля света вокруг лапы или морды: at — середина (ось Y — ось петли).
local function loop(self: any, at: CFrame, rx: number, rz: number, h: number)
	local points = {}
	local n = if self.low then 8 else 18
	for i = 0, n do
		local a = i / n * 6.283 * 1.5 + self.w * 9
		points[i + 1] = at * Vector3.new(math.cos(a) * rx, (i / n * 2 - 1) * h, math.sin(a) * rz)
	end
	self.draw:Ribbon(
		"Streak",
		points,
		function()
			return 1.1
		end,
		hex("1F8CF0"),
		function()
			return 0.55
		end
	)
	self.draw:Ribbon(
		"Solid",
		points,
		function()
			return 0.36
		end,
		hex("EAFCFF"),
		function()
			return 1
		end,
		true,
		0.1
	)
end

local function burst(self: any, p: Vector3, d: number, k: number, seed: number, c: Color3)
	local draw = self.draw
	local e, f = 1 - math.exp(-d * 7), math.exp(-d * 6)
	draw:Card("Shock", { p = p, w = (3 + 30 * e) * k, c = c, o = f, add = true, order = 0.5 })
	draw:Card("Shock", { p = p, w = (2 + 19 * e) * k, c = WHITE, o = f * 0.8, add = true, order = 0.5 })
	local calm = if k < 1 then 0.5 else 1 -- у самой камеры — слабее: лицо и Ловибум открыты
	draw:Card("Glow", { p = p, w = 13 * k * (1 - d * 0.6), c = c, o = 0.3 * f * calm, add = true, order = 0.5 })
	draw:Card("Spark", {
		p = p,
		w = 17 * k * (0.7 + e * 0.6),
		c = hex("BFEEFF"),
		o = 0.6 * math.exp(-d * 10) * calm,
		add = true,
		roll = seed,
		order = 0.8,
	})
	if d < 0.3 then
		local rng = Random.new(math.floor(d / 0.07) + seed * 3)
		for q = 0, if self.low then 2 else 6 do
			local a = q / 7 * 6.283 + rng:NextNumber() * 0.7
			local r = (6 + rng:NextNumber() * 6) * k
			local out = self.cam.RightVector * math.cos(a) * r + self.cam.UpVector * math.sin(a) * r
			local points = Draw.Jag(p, p + out, rng, 0.35, 2)
			draw:Ribbon(
				"Streak",
				points,
				function(u)
					return 1.1 * k * calm * (1 - u * 0.8)
				end,
				c,
				function()
					return 0.8 * (1 - d / 0.3)
				end,
				true,
				0.6
			)
			draw:Ribbon(
				"Solid",
				points,
				function(u)
					return 0.3 * k * calm * (1 - u * 0.7)
				end,
				WHITE,
				function()
					return 1.2 * (1 - d / 0.3)
				end,
				true,
				0.7
			)
		end
	end
end

local function rays(self: any, frame: any)
	local t, w = self.t, self.w
	for i, b in Data.Beams do
		if i <= 3 and t >= b.a and t < b.b then
			local aim = frame.dog[(AIM_JOINT :: any)[b.to]] * (AIM :: any)[b.to]
			local g = clamp((w - Clip.Clock(b.a)) / 0.09)
			local paw = b.to == "Paw"
			ray(self, self.muzzle, self.muzzle:Lerp(aim, g), if paw then 1 else 0.8, paw, g >= 1)
			if g >= 1 and paw then
				loop(self, frame.dog.BLowerR * CFrame.new(0, -1.55 * S, 0), 0.95 * S, 0.95 * S, 0.42 * S)
			elseif g >= 1 and b.to == "Jaw" then
				local at = frame.dog.Head * CFrame.new(0, 0.1 * S, 2.3 * S) * CFrame.Angles(math.pi / 2, 0, 0)
				loop(self, at, 1.35 * S, 1.45 * S, 0.3 * S)
				self.snap = self.muzzle:Lerp(aim, 0.5)
			end
		end
	end
	-- пёс рвёт луч
	if t >= 13.52 and t < 15.2 then
		local d = Clip.Since(t, 13.52)
		if d < 0.8 then
			burst(self, self.snap, d, 1, 14, hex("48C8FF"))
		end
	end
end

-- Луч, петля, удар и кольцо — ещё и концу боя (Shared/BossFightEnd).
BossFightHits.Ray, BossFightHits.Loop, BossFightHits.Burst, BossFightHits.Disc = ray, loop, burst, disc

function BossFightHits.Step(self: any, frame: any)
	if frame.final and frame.final.away then
		return -- камера у музея: плиты, комья и трещины остались на трассе
	end
	local t = frame.t
	self.t, self.w = t, frame.clock
	self.eye, self.cam, self.fov = frame.cam.Position, frame.cam, frame.fov
	self.storm = frame.world.storm or 0
	self.muzzle = (frame.ball * CFrame.new(MUZZLE * frame.pose.ballScale)).Position
	self.hero = frame.pose.hips.Position
	self.faces = {
		{ p = frame.pose.hips.Position + UP * 2, r = 3.2 },
		if frame.seen
			then { p = frame.dog.Head * (Vector3.new(0, 0.6, 1.4) * S), r = 5.5 }
			else { p = frame.pose.hips.Position + UP * 2, r = 3.2 },
	}
	self.swing = if frame.final then frame.final.swing else 0
	-- время переставили (стоп-кадр Studio) — залпы пропущенного не догонять
	local jumped = t - frame.was > 0.5
	for _, event in if jumped then {} else self.events do
		if event.t > frame.was and event.t <= t and frame.ink == 0 then
			event.call(self)
		end
	end
	local fur = ramp(t, 4.9, 5) * (1 - ramp(t, 6.1, 6.23))
	self.fur.Rate = if fur > 0 and not self.low then 70 * fur else 0
	if fur > 0 then
		self.fur.Parent.CFrame = frame.dog.Torso * CFrame.new(0, 0, -2 * S)
	end
	local skid = 0
	for _, s in SKIDS do
		if t >= s[1] and t < s[2] then
			skid = 1
		end
	end
	self.skid.Rate = if skid > 0 then 30 * self.few else 0
	if skid > 0 then
		self.skid.Parent.CFrame = CFrame.new(self.hero.X, 0.6, self.hero.Z)
	end
	if frame.ink > 0 then
		return -- комикс
	end
	plates(self)
	hits(self)
	bolts(self)
	trails(self)
	roar(self, frame)
	rays(self, frame)
end

return BossFightHits
