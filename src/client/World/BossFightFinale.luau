--!strict
-- Эффекты конца боя с Junkyard Dog (D140, docs/BOSS_STORM_PLAN.md): луч и вихрь силы, захлопнулся Ловибум, три рывка, столб
-- света в тучи, тучи во весь кадр, молния в крышу музея. Кадр (позы, путь пса, камера, огни) считает Shared/BossFightEnd,
-- сюда он приходит как frame.final; до комикса модуль молчит. Точки — в осях сцены.
-- Зависит от Shared/BossFightEnd, Config/BossFight, Config/BossFightFx, World/BossFightDraw, World/BossFightHits (луч, удар, кольца).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local World = Client:WaitForChild("World")
local Data = require(Shared:WaitForChild("Config"):WaitForChild("BossFight"))
local Draw = require(World:WaitForChild("BossFightDraw"))
local End = require(Shared:WaitForChild("BossFightEnd"))
local Fx = require(Shared:WaitForChild("Config"):WaitForChild("BossFightFx"))
local Hits = require(World:WaitForChild("BossFightHits"))

local BossFightFinale = {}
BossFightFinale.__index = BossFightFinale

local hex = Draw.Hex
local UP = Vector3.new(0, 1, 0)
local WHITE, GOLD = hex("FFFFFF"), hex("FFC55A")
local S = Data.DogScale
local M = End.Marks
local LIFT, SPIN, SNAP, CAUGHT, RISE, ROOF = M.lift, M.spin, M.snap, M.caught, M.rise, M.roof
local JERKS = End.Jerks
local COVER = End.Cover
local MUZZLE, JAW = End.Muzzle, End.Jaw
local yank = End.Yank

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
local function lerp(a: number, b: number, k: number): number
	return a + (b - a) * k
end

local PUFFS = 14 -- клубов в тучах
function BossFightFinale.New(context: any): any
	local draw = context.draw
	local self: any = setmetatable({
		draw = draw,
		low = context.low,
		few = if context.low then 0.35 else 1,
		api = context.api,
	}, BossFightFinale)
	-- тучи во весь кадр: ровная тёмная подложка и клубы, которые летят навстречу
	local gui = Instance.new("ScreenGui")
	gui.Name = "BossFightClouds"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = -3
	gui.Enabled = false
	local back = Instance.new("Frame")
	back.BorderSizePixel = 0
	back.Size = UDim2.fromScale(1, 1)
	back.BackgroundColor3 = WHITE
	back.Parent = gui
	local gradient = Instance.new("UIGradient")
	gradient.Rotation = 90
	gradient.Color = ColorSequence.new(hex("17394A"), hex("0C222E"))
	gradient.Parent = back
	self.puffs = {}
	for i = 1, PUFFS do
		local image = Instance.new("ImageLabel")
		image.BackgroundTransparency = 1
		image.AnchorPoint = Vector2.new(0.5, 0.5)
		image.Image = Fx.Textures.Smoke
		image.ImageColor3 = if i % 2 == 0 then hex("2F6B80") else hex("4C93A8")
		image.ZIndex = 2
		image.Parent = gui
		self.puffs[i] = image
	end
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	self.gui, self.back = gui, back
	self.pull = draw:Emitter("Star", {
		SpreadAngle = Vector2.new(35, 35),
		EmissionDirection = Enum.NormalId.Top,
		Speed = NumberRange.new(16, 28),
		Lifetime = NumberRange.new(0.4, 0.7),
		Size = NumberSequence.new(1.4, 0.5),
		Color = ColorSequence.new(hex("FFCE73")),
		LightEmission = 1,
		Transparency = NumberSequence.new(0, 0.6),
		Rate = 0,
		Enabled = true,
	})
	self.sparks = draw:Emitter("Streak", {
		Orientation = Enum.ParticleOrientation.VelocityParallel,
		Rotation = NumberRange.new(90),
		EmissionDirection = Enum.NormalId.Top,
		SpreadAngle = Vector2.new(80, 80),
		Speed = NumberRange.new(20, 48),
		Drag = 3,
		Acceleration = Vector3.new(0, -30, 0),
		Lifetime = NumberRange.new(0.4, 0.8),
		Size = NumberSequence.new(0.8, 0.35),
		Color = ColorSequence.new(hex("FFD98A")),
		LightEmission = 1,
		Transparency = NumberSequence.new(0, 1),
	})
	return self
end

function BossFightFinale.Destroy(self: any)
	self.gui:Destroy()
end

local function covering(self: any, t: number, cover: number)
	local gui = self.gui
	gui.Enabled = true -- с начала концовки и почти прозрачно: спрятанную картинку движок не грузит, тучи вышли бы пустыми
	-- клубы редеют последними: из-за них музей выходит как из тумана
	self.back.BackgroundTransparency = 1 - clamp((cover - 0.35) / 0.6)
	for i, image in self.puffs do
		local life = 0.62
		local x = (t - COVER[1]) / life + i / PUFFS
		local n = math.floor(x)
		local u = x - n
		local rng = Random.new(i * 97 + n * 13)
		local a, r = rng:NextNumber() * 6.283, 0.1 + 0.42 * rng:NextNumber()
		local grow = 0.6 + 1.9 * u * u
		image.Position = UDim2.fromScale(0.5 + math.cos(a) * r * grow * 1.1, 0.5 + math.sin(a) * r * grow * 1.3)
		image.Size = UDim2.fromScale(1.05 * grow, 1.5 * grow)
		image.Rotation = rng:NextNumber() * 360 + u * 20
		image.ImageTransparency = math.min(0.99, 1 - 0.75 * clamp(cover * 1.4) * math.sin(math.pi * u))
	end
end

-- Луч и воронка силы, что тянет пса: k — сила, pull — насколько сжалась.
local function funnel(self: any, frame: any, t: number)
	local draw, w = self.draw, self.w
	local mz = self.muzzle
	local pose = frame.pose
	local jaw = frame.dog.Jaw * (JAW * pose.size)
	local grip = 1 + 0.35 * math.max(yank(t, LIFT), yank(t, SPIN))
	Hits.Ray(self, mz, jaw, 0.85 * grip * lerp(0.55, 1, pose.size), t < LIFT, true)
	if t < SPIN then
		local head = frame.dog.Head
		local at = head * CFrame.new(0, 0.1 * S, 2.3 * S) * CFrame.Angles(math.pi / 2, 0, 0)
		Hits.Loop(self, at, 1.35 * S, 1.45 * S, 0.3 * S)
	end
	local k, pull = ramp(t, SPIN - 0.25, SPIN + 0.15), ramp(t, SPIN + 0.1, SNAP)
	self.pull.Rate = 60 * self.few * ramp(t, LIFT, LIFT + 0.2)
	self.pull.Parent.CFrame = CFrame.lookAt(frame.dog.Torso.Position, mz) * CFrame.Angles(-math.pi / 2, 0, 0)
	if k <= 0 then
		return
	end
	local axis = frame.dog.Torso.Position - mz
	local len = axis.Magnitude
	axis = if len > 0.05 then axis.Unit else Vector3.new(0, 0, 1)
	local x = UP:Cross(axis)
	x = if x.Magnitude > 0.01 then x.Unit else Vector3.new(1, 0, 0)
	local y = axis:Cross(x)
	local n = if self.low then 5 else 8
	for q = 0, if self.low then 3 else 8 do
		local amber = q % 3 ~= 0
		local points = {}
		for i = 0, n do
			local u = i / n
			local a = q * 1.396 + u * 7.5 + w * 11
			local r = (0.3 + 7 * u ^ 0.75) * (0.75 + 0.35 * math.sin(q * 2.1)) * (1 - 0.75 * pull)
			points[i + 1] = mz + axis * u * (len + 5 * (1 - pull)) + x * math.cos(a) * r + y * math.sin(a) * r
		end
		local function glow(o: number): (number) -> number
			return function(u)
				return o * k * (0.55 + 0.45 * math.sin(u * 14 + w * 30 + q)) * math.min(1, (1 - u) * 3)
			end
		end
		draw:Ribbon("Streak", points, function(u)
			return (0.8 + 2.2 * u) * 0.7 * (1 - 0.5 * pull)
		end, if amber then hex("FF8A1E") else hex("1F8CF0"), glow(0.45))
		if q < 6 then
			draw:Ribbon("Solid", points, function(u)
				return 0.14 + 0.22 * u
			end, if amber then hex("FFDF9A") else hex("C8F6FF"), glow(0.7), true, 0.1)
		end
	end
	for q = 0, 2 do
		draw:Card("Aura", {
			p = mz + axis * (0.6 + q * 2.2),
			w = (5 + q * 3.5) * (1 - 0.4 * pull) * k,
			c = if q % 2 == 1 then GOLD else hex("9FECFF"),
			o = 0.4,
			add = true,
			n = axis,
			roll = -w * 14 - q,
			order = 0.4,
		})
	end
end

-- Захлопнулся: удар на месте Ловибума, молния в него.
local function snap(self: any, t: number)
	local d = t - SNAP
	if d < 0 or d > 1.4 then
		return
	end
	local draw, mz = self.draw, self.muzzle
	self.snapAt = self.snapAt or mz
	if d < 0.9 then
		Hits.Burst(self, self.snapAt, d, 0.7, 36, hex("5FD4FF"))
		local e = 1 - math.exp(-d * 5)
		Hits.Disc(self, self.snapAt, 2 + 9 * e, GOLD, math.exp(-d * 4.5))
	end
	draw:Bolt({ a = Vector3.new(-26, 120, -34), b = self.snapAt, t = d, n = 6, seed = 39, w = 1.6 })
end

-- Три рывка: кольца по земле, искры, молния за спиной.
local BEHIND = {
	{ a = Vector3.new(-48, 105, -78), b = Vector3.new(-30, 8, -66) },
	{ a = Vector3.new(44, 112, -84), b = Vector3.new(27, 8, -60) },
	{ a = Vector3.new(-22, 118, -92), b = Vector3.new(-13, 6, -70) },
}
local function jerks(self: any, t: number, frame: any)
	local draw, mz = self.draw, self.muzzle
	local hips = frame.pose.hips.Position
	for i, jerk in JERKS do
		local d = t - jerk.t
		if d >= 0 and d < 1.2 then
			local k = jerk.k
			local f, e = math.exp(-d * 4.5), 1 - math.exp(-d * 6)
			local p = Vector3.new(hips.X, 0.35, hips.Z)
			Hits.Disc(self, p, 2 + 13 * k * e, GOLD, f)
			Hits.Disc(self, p + UP * 0.05, 1 + 8 * k * e, WHITE, 0.7 * f)
			draw:Card("Glow", { p = mz, w = 6 * k * f + 3, c = hex("FFAE3C"), o = 0.55 * f, add = true, order = 0.5 })
			draw:Card("Spark", {
				p = mz:Lerp(self.eye, 0.12),
				w = 4.5 * k * (0.6 + e * 0.5),
				c = hex("FFE9B8"),
				o = 0.5 * math.exp(-d * 6),
				add = true,
				roll = i * 2,
				order = 0.7,
			})
			local b = BEHIND[i]
			draw:Bolt({ a = b.a, b = b.b, t = d, n = 6, seed = i * 7, w = 1 + 0.5 * k })
		end
	end
end

-- Столб света от поднятого Ловибума в тучи; камера уходит вверх вдоль него.
local BACK = Vector3.new(0, 0, -1) -- за спину герою, от камеры
local NEAR = 15 -- стадов от камеры до столба, ближе которых он сужается
local function pillar(self: any, t: number, frame: any)
	local d = t - CAUGHT
	if d < 0 then
		return
	end
	local draw, w = self.draw, self.w
	local p0 = self.muzzle
	local up = sm(d / 0.16)
	local z = 0.55 + 0.5 * math.exp(-d * 4) + 0.7 * ramp(t, RISE, RISE + 1)
	local p = p0 + BACK * 1.2
	-- камера уходит вверх у самого столба: вблизи сердцевина тоньше и прозрачнее, иначе она — белая стена на полкадра
	local near = clamp(((p - self.eye) * Vector3.new(1, 0, 1)).Magnitude / NEAR)
	local top = p + UP * 190 * up
	draw:Line("Streak", p - UP * 26, top + UP * 40, 20 * z, hex("1F6FD8"), 0.26)
	draw:Line("Streak", p - UP * 26, top + UP * 40, 9 * z, hex("FFA63A"), 0.4, true, 0.1)
	draw:Line("Solid", p, top, 1.1 * z * near * near, hex("FFF3D6"), 0.9 * lerp(0.4, 1, near), true, 0.2)
	if d < 0.9 then
		Hits.Burst(self, p0, d, 0.55, 46, GOLD)
	end
	local hips = frame.pose.hips.Position
	local foot = Vector3.new(hips.X, 0.3, hips.Z)
	local e = 1 - math.exp(-d * 3.4)
	Hits.Disc(self, foot, 2 + 26 * e, GOLD, 0.9 * math.exp(-d * 2.6), true)
	Hits.Disc(self, foot + UP * 0.1, 1 + 17 * e, WHITE, 0.6 * math.exp(-d * 3.4), true)
	draw:Card("Glow", { p = foot, w = 15, c = hex("FFB44A"), o = 0.38, add = true, n = UP })
	if self.low then
		return
	end
	for q = 0, 5 do
		local u = (w * 0.9 + q / 6) % 1
		Hits.Disc(self, p + UP * (3 + u * 60), 2.6 + u * 3, hex("FFE2A0"), 0.6 * (1 - u), true)
	end
	for s = 0, 1 do
		local points = {}
		for i = 0, 16 do
			local u = i / 16
			local a = u * 20 - w * 9 + s * math.pi
			points[i + 1] = p + Vector3.new(math.cos(a) * 2.4 * z, u * 80 * up, math.sin(a) * 2.4 * z)
		end
		draw:Ribbon(
			"Solid",
			points,
			function()
				return 0.26
			end,
			if s == 0 then hex("9FECFF") else hex("FFE2A0"),
			function(u)
				return 0.8 * (1 - u)
			end,
			true,
			0.3
		)
	end
end

-- Молния в крышу музея: в того, кто на ней стоит.
local function strike(self: any, t: number, roof: Vector3?)
	local d = t - ROOF
	if d < 0 or d > 1.3 or not roof then
		return
	end
	local draw = self.draw
	draw:Bolt({ a = roof + Vector3.new(34, 210, 60), b = roof, t = d, n = 8, seed = 51, w = 3, life = 1 })
	local f, e = math.exp(-d * 5), 1 - math.exp(-d * 5)
	draw:Card("Glow", { p = roof, w = 90 * f + 20, c = hex("5FB2FF"), o = 0.7 * f, add = true, order = 2 })
	draw:Card("Spark", { p = roof, w = 70 * (0.6 + e), c = WHITE, o = f, add = true, roll = 0.4, order = 3 })
	draw:Card("Shock", { p = roof, w = 20 + 130 * e, c = hex("BFEAFF"), o = 0.8 * f, add = true, n = UP, order = 1 })
end

local function crossed(frame: any, at: number): boolean
	return frame.was < at and frame.t >= at and frame.t - frame.was < 0.5
end

function BossFightFinale.Step(self: any, frame: any)
	local own = frame.final
	if not own then
		return
	end
	local t = frame.t
	self.t, self.w = t, frame.clock
	self.eye, self.cam, self.fov = frame.cam.Position, frame.cam, frame.fov
	self.muzzle = (frame.ball * CFrame.new(MUZZLE * frame.pose.ballScale)).Position
	covering(self, t, own.cover)
	if t >= SNAP or own.away then
		self.pull.Rate = 0
	end
	if own.away then
		strike(self, t, own.roof)
		return
	end
	if frame.seen then
		funnel(self, frame, t)
	end
	snap(self, t)
	jerks(self, t, frame)
	pillar(self, t, frame)
	local function burst(tone: string, n: number)
		self.sparks.Color = ColorSequence.new(hex(tone))
		self.draw:Burst(self.sparks, CFrame.new(self.muzzle), n * self.few)
	end
	if crossed(frame, SNAP) then
		self.pull:Clear()
		burst("D8F6FF", 30)
	end
	for _, jerk in JERKS do
		if crossed(frame, jerk.t) then
			burst("FFDF9A", 22 * jerk.k)
		end
	end
	if crossed(frame, CAUGHT) then
		burst("FFD98A", 46)
	end
end

return BossFightFinale
