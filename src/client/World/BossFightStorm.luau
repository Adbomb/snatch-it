--!strict
-- Свет, небо и погода боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, разделы 4 и 5.1; черновик — docs/boss_fight_draft/
-- fx_mir.js): день гаснет волной издалека, воронка туч над трассой, дождь, туман, источники света, контуры бойцов, глаза в дымке,
-- окно в тучах после поимки и возвращение дня кольцом от героя. Свет зоны ведёт ZoneAtmosphereController.Storm — он один хозяин.
-- Сила света и вспышек — готовые дорожки клипа. Точки — в осях сцены. Destroy возвращает цвет деталей мира.
-- Зависит от Shared/BossFightClip, Config/BossFightFx, World/BossFightDraw, Controllers/ZoneAtmosphereController.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Clip = require(Shared:WaitForChild("BossFightClip"))
local Data = require(Shared:WaitForChild("Config"):WaitForChild("BossFight"))
local Draw = require(Client:WaitForChild("World"):WaitForChild("BossFightDraw"))
local Fx = require(Shared:WaitForChild("Config"):WaitForChild("BossFightFx"))
local ZoneAtmosphere = require(Client:WaitForChild("Controllers"):WaitForChild("ZoneAtmosphereController"))

local BossFightStorm = {}
BossFightStorm.__index = BossFightStorm

local hex = Draw.Hex
local SUN, CAUGHT = Clip.Marks.sun, Clip.Marks.caught
local RAGE = 21.75
local UP = Vector3.new(0, 1, 0)
local SCALE = Data.DogScale
-- солнце финала: впереди и на 4° левее, 23° над землёй
local SUN_AT = Vector3.new(-0.0698, 0.4245, -0.9976).Unit
local LAMPS = { -184.6, -151, -136.6, -103, -88.6, -55, -40.6, -7, 7.4, 41, 55.4, 89, 103.4, 137 }

local function lerp(a: number, b: number, k: number): number
	return a + (b - a) * k
end
local function sm(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end
local function ramp(t: number, a: number, b: number): number
	return sm((t - a) / (b - a))
end
local function hash(a: number, b: number): number
	local x = math.sin(a * 127.1 + b * 311.7) * 43758.5453
	return x - math.floor(x)
end
local function wrap(x: number, c: number, l: number): number
	return c + (x - c + l / 2) % l - l / 2
end
local function mix(a: any, b: any, k: number): any
	return if typeof(a) == "Color3" then a:Lerp(b, k) else a + (b - a) * k
end
local function times(c: Color3, k: number): Color3
	return Color3.new(math.min(1, c.R * k), math.min(1, c.G * k), math.min(1, c.B * k))
end

type Tile = { part: BasePart, day: Color3, night: Color3, win: Color3, at: Vector3, step: number }

-- ── ночной и финальный цвет детали — формула черновика (fx_mir.js, paint), в линейном цвете ────────────────────────
local function linear(x: number): number
	return if x <= 0.04045 then x / 12.92 else ((x + 0.055) / 1.055) ^ 2.4
end
local function screen(x: number): number
	x = math.clamp(x, 0, 1)
	return if x <= 0.0031308 then x * 12.92 else 1.055 * x ^ (1 / 2.4) - 0.055
end
local function shades(c: Color3): (Color3, Color3)
	local r, g, b = linear(c.R), linear(c.G), linear(c.B)
	local green = math.clamp((g - math.max(r * 0.92, b)) / math.max(g, 0.002) * 4, 0, 1)
	local light = (r * 0.3 + g * 0.6 + b * 0.1) ^ 0.6
	local function night(x: number, k: number, add: number, addGreen: number, own: number): number
		return screen(lerp(x * k + light * add, light * addGreen + x * own, green))
	end
	return Color3.new(
		night(r, 0.24, 0.022, 0.036, 0.02),
		night(g, 0.45, 0.075, 0.165, 0.03),
		night(b, 0.8, 0.13, 0.25, 0)
	),
		Color3.new(screen(r * lerp(1, 0.34, green)), screen(g * lerp(1, 0.7, green)), screen(b * lerp(1, 1.5, green)))
end

-- Ночной и финальный цвет — и для кубиков боя (BossFightHits).
BossFightStorm.Shades = shades

local function collect(feet: Vector3): { Tile }
	local out: { Tile } = {}
	local world = workspace:FindFirstChild("World")
	local map = world and world:FindFirstChild("Map")
	for _, d in if map then map:GetDescendants() else {} do
		if d:IsA("BasePart") and d.Transparency < 1 and d.Material ~= Enum.Material.Neon then
			local p, half = d.CFrame:PointToObjectSpace(feet), d.Size / 2
			local near =
				Vector3.new(math.max(0, math.abs(p.X) - half.X), 0, math.max(0, math.abs(p.Z) - half.Z)).Magnitude
			if near < Fx.Tint.Radius then
				local night, win = shades(d.Color)
				local at = d.Position - feet
				table.insert(out, {
					part = d,
					day = d.Color,
					night = night,
					win = win,
					at = Vector3.new(at.X, 0, at.Z),
					step = 0,
				})
			end
		end
	end
	return out
end

-- ── сборка ─────────────────────────────────────────────────────────────────────────────────────────────────────────
local function light(self: any, name: string): any
	local spec = (Fx.Lights :: any)[name]
	local at = Instance.new("Attachment")
	at.Name = "Light" .. name
	at.Parent = self.draw.carrier
	local made: any = Instance.new(if spec.Spot then "SpotLight" else "PointLight")
	made.Range = spec.Range
	made.Shadows = false
	made.Brightness = 0
	if spec.Color then
		made.Color = spec.Color
	end
	if spec.Spot then
		made.Angle = spec.Spot
		made.Face = Enum.NormalId.Front
	end
	made.Parent = at
	return { at = at, light = made, spec = spec }
end

local function rainBox(self: any, name: string, spec: any, face: Enum.NormalId): BasePart
	local part = Instance.new("Part")
	part.Name = name
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Size = Vector3.new(spec.Box, if name == "Splash" then 0.05 else spec.Box * 0.6, spec.Box)
	part:SetAttribute("Face", face.Name)
	part.Parent = self.folder
	return part
end

function BossFightStorm.New(context: any): any
	local draw = context.draw
	local low = context.low
	local self: any = setmetatable({
		api = context.api,
		state = context.state,
		folder = context.folder,
		draw = draw,
		feet = context.feet,
		low = low,
		tiles = collect(context.feet),
		won = false,
		lights = {},
	}, BossFightStorm)
	for _, name in
		if low then { "Lovibum", "Dog", "Key" } else { "Lovibum", "Dog", "Player", "Hit", "RimDog", "Key", "Fill" }
	do
		self.lights[name] = light(self, name)
	end
	-- воронка: одна плоскость, слои — картинки на ней
	local V = Fx.Vortex
	local sky = Instance.new("Part")
	sky.Name = "Vortex"
	sky.Size = Vector3.new(V.Size, 0.05, V.Size)
	sky.Transparency = 1
	sky.Anchored = true
	sky.CanCollide = false
	sky.CanQuery = false
	sky.CanTouch = false
	sky.CastShadow = false
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Bottom
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.CanvasSize = Vector2.new(V.Canvas, V.Canvas)
	gui.LightInfluence = 0
	gui.Brightness = V.Brightness
	gui.MaxDistance = 5000
	gui.Enabled = false
	gui.Parent = sky
	local function layer(tex: string, z: number, color: Color3?): ImageLabel
		local image = Instance.new("ImageLabel")
		image.BackgroundTransparency = 1
		image.AnchorPoint = Vector2.new(0.5, 0.5)
		image.Position = UDim2.fromScale(0.5, 0.5)
		image.Image = Fx.Textures[tex] or ""
		image.ImageTransparency = 1
		image.ZIndex = z
		if color then
			image.ImageColor3 = color
		end
		image.Parent = gui
		return image
	end
	self.sky, self.gui = sky, gui
	self.layers = { layer("Vortex", 2), layer("Vortex", 5), layer("Vortex", 6) }
	if low then
		self.layers[2].Visible = false
	end
	self.halo, self.core = layer("Glow", 8), layer("Glow", 4)
	self.window = layer("Glow", 3, V.Window)
	self.ring = layer("Shock", 7, V.Ring)
	self.inner = {}
	for i = 1, if low then 2 else 6 do
		self.inner[i] = layer("Glow", 4, V.Inner[i % 2 + 1])
	end
	sky.Parent = context.folder
	-- дождь: коробки впереди камеры, капли летят по скорости
	local R = Fx.Rain
	local pick = if low then 2 else 1
	local speed = R.Speed.Magnitude
	local function rain(name: string, tex: string, spec: any)
		local count = spec.Count[pick]
		if count <= 0 then
			return
		end
		local part = rainBox(self, name, spec, Enum.NormalId.Top)
		local life = spec.Box / speed
		local emitter = draw:Emitter(tex, {
			Orientation = Enum.ParticleOrientation.VelocityParallel,
			Rotation = NumberRange.new(90), -- вдоль скорости движок кладёт ширину картинки, а капли нарисованы по высоте
			EmissionDirection = Enum.NormalId.Top,
			Speed = NumberRange.new(speed * 0.8, speed * 1.2),
			Lifetime = NumberRange.new(life * 0.8, life),
			Rate = 0,
			Size = NumberSequence.new(spec.Size),
			Squash = NumberSequence.new(spec.Squash),
			Color = ColorSequence.new(spec.Color),
			LightEmission = 1,
			SpreadAngle = Vector2.zero,
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1),
				NumberSequenceKeypoint.new(0.15, 1 - spec.O),
				NumberSequenceKeypoint.new(0.8, 1 - spec.O),
				NumberSequenceKeypoint.new(1, 1),
			}),
			Shape = Enum.ParticleEmitterShape.Box,
			ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
			Enabled = true,
		}, part)
		table.insert(self.rains, { part = part, emitter = emitter, spec = spec, rate = count / life })
	end
	self.rains = {}
	rain("FarRain", "Rain", R.Far)
	rain("NearRain", "Streak", R.Near)
	do
		local spec = R.Splash
		local count = spec.Count[pick]
		local part = rainBox(self, "Splash", spec, Enum.NormalId.Top)
		self.splash = {
			part = part,
			spec = spec,
			rate = count / 0.45,
			emitter = draw:Emitter("Shock", {
				Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
				EmissionDirection = Enum.NormalId.Top,
				Speed = NumberRange.new(0.02),
				Lifetime = NumberRange.new(0.45),
				Rate = 0,
				Size = NumberSequence.new(0.3, 1.6),
				Color = ColorSequence.new(spec.Color),
				LightEmission = 1,
				Transparency = NumberSequence.new(1 - spec.O, 1),
				Shape = Enum.ParticleEmitterShape.Box,
				ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
				Enabled = true,
			}, part),
		}
		if R.Drops.Count[pick] > 0 then
			self.drops = draw:Emitter("Glow", {
				EmissionDirection = Enum.NormalId.Top,
				Speed = NumberRange.new(4, 9),
				SpreadAngle = Vector2.new(35, 35),
				Acceleration = Vector3.new(0, -40, 0),
				Lifetime = NumberRange.new(0.25, 0.4),
				Rate = 0,
				Size = NumberSequence.new(0.28, 0.12),
				Color = ColorSequence.new(R.Drops.Color),
				LightEmission = 1,
				Transparency = NumberSequence.new(0.2, 1),
				Shape = Enum.ParticleEmitterShape.Box,
				ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
				Enabled = true,
			}, part)
			self.dropRate = R.Drops.Count[pick] / 0.32
		end
	end
	-- искры солнца
	self.air = rainBox(self, "Air", { Box = 30 }, Enum.NormalId.Top)
	self.motes = draw:Emitter("Star", {
		Speed = NumberRange.new(3, 6),
		EmissionDirection = Enum.NormalId.Bottom,
		Lifetime = NumberRange.new(1.2, 2),
		Rate = 0,
		Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0),
			NumberSequenceKeypoint.new(0.5, 0.6),
			NumberSequenceKeypoint.new(1, 0),
		}),
		Color = ColorSequence.new(hex("FFF0B8")),
		LightEmission = 1,
		Transparency = NumberSequence.new(0.1),
		Shape = Enum.ParticleEmitterShape.Box,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
		Enabled = true,
	}, self.air)
	-- контуры бойцов
	local function outline(target: Instance): Highlight
		local h = Instance.new("Highlight")
		h.FillTransparency = 1
		h.OutlineTransparency = 1
		h.DepthMode = Enum.HighlightDepthMode.Occluded
		h.Adornee = target
		h.Enabled = false
		h.Parent = context.folder
		return h
	end
	self.dogLine = outline(context.state.dog)
	self.heroLine = if low then nil else outline(context.state.hero.model)
	-- глаза силуэта
	self.eyes = {}
	for _, side in { 1, -1 } do
		local part = Instance.new("Part")
		part.Name = "FightEye"
		part.Material = Enum.Material.Neon
		part.Color = hex("FFC24A")
		part.Size = Vector3.new(1, 0.5, 0.12) * SCALE
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = false
		part.Transparency = 1
		part.Parent = context.folder
		table.insert(self.eyes, { part = part, side = side })
	end
	self.sunRays = Lighting:FindFirstChildOfClass("SunRaysEffect")
	if self.sunRays then
		self.raysWas = { self.sunRays.Intensity, self.sunRays.Spread }
	end
	return self
end

function BossFightStorm.Destroy(self: any)
	for _, tile in self.tiles :: { Tile } do
		if tile.step ~= 0 then
			tile.part.Color = tile.day
		end
	end
	if self.sunRays then
		self.sunRays.Intensity, self.sunRays.Spread = self.raysWas[1], self.raysWas[2]
	end
end

-- ── каждый кадр ────────────────────────────────────────────────────────────────────────────────────────────────────
-- Волна: насколько деталь ночная (0…1) и к какому дню она возвращается.
local function stepTiles(self: any, t: number, hero: Vector3)
	local T = Fx.Tint
	local late = t > 20
	if late and t < SUN - 0.05 and self.settled then
		return
	end
	local radius = if late
		then (if t < SUN then -40 else -8 + 90 * (t - SUN) + 60 * (t - SUN) ^ 2)
		else lerp(212, 640, sm(t / 3.3))
	if not late and t > 3.6 and self.settled then
		return
	end
	local from = if late then Vector3.new(hero.X, 0, hero.Z) else T.From
	local edge = if late then T.BackEdge else T.Edge
	for _, tile in self.tiles :: { Tile } do
		local d = (tile.at - from).Magnitude
		local k = sm((d - radius + edge) / (2 * edge))
		if not late then
			k = 1 - k
		end
		-- 0 — день, Steps — ночь; в финале 0 — победа (−1: ещё не красили)
		local step = math.round(k * T.Steps)
		if late then
			step -= 1000
		end
		if step ~= tile.step then
			tile.step = step
			tile.part.Color = (if late then tile.win else tile.day):Lerp(tile.night, k)
		end
	end
	self.settled = if late then t < SUN else t > 3.5
end

local function stepLook(self: any, t: number, world: any, flat: boolean)
	if flat then -- комикс: ровный белый свет, без тумана и свечения
		ZoneAtmosphere.Storm(1, 0, 1, Fx.Flat)
		self.api.grade.Mood(0)
		self.api.grade.Edges(Color3.fromRGB(2, 12, 22), 0)
		self.flash = 0
		return
	end
	local storm, flash = world.storm or 0, world.flash or 0
	local late = t > Fx.Sun.Turn
	-- множители солнца и неба: вспышки и приглушение в ярости уже в дорожках
	local sun = (world.sun or 1) / lerp(Fx.Sun.Day[if late then 2 else 1], Fx.Sun.Night, storm)
	local hemi = (world.hemi or 1) / lerp(Fx.Hemi.Day[if late then 2 else 1], Fx.Hemi.Night, storm)
	if self.dim then -- «меньше вспышек» или вспышка сверх бюджета: в четверть силы
		local k = (1 + 0.35 * flash) / (1 + 1.39 * flash)
		sun *= k
		hemi *= k
		flash *= 0.25
	end
	self.flash = flash
	local night, win = Fx.Fight, Fx.FightWin
	local free = t > SUN - 1 -- на спаде вместо дневного вида зоны — победный, он держится до конца
	local look: any = { Bloom = world.bloom or 1 }
	if free then
		look.Bloom *= lerp(Fx.WinBloom, 1, storm)
	end
	look.BloomLook = Fx.Bloom
	look.Sky = if storm > Fx.SkyNight then "Night" elseif free then "Day" else nil
	for _, group in { "Lighting", "Atmosphere", "Clouds", "ColorCorrection" } do
		local out = {}
		for key, value in (night :: any)[group] do
			out[key] = if free then mix((win :: any)[group][key], value, storm) else value
		end
		look[group] = out
	end
	look.Lighting.Brightness *= sun
	look.Lighting.Ambient = times(look.Lighting.Ambient, hemi)
	look.Lighting.OutdoorAmbient = times(look.Lighting.OutdoorAmbient, hemi)
	look.Atmosphere.Color = times(look.Atmosphere.Color, 1 + 0.55 * flash * storm)
	look.Clouds.Color = times(look.Clouds.Color, 1 + flash * storm)
	if t >= Fx.Thin.From and t < Fx.Thin.To then
		look.Atmosphere.Density *= Fx.Thin.K
	end
	ZoneAtmosphere.Storm(if free then 1 else storm, 0, 1, look)
	if free and not self.won and t >= SUN then
		self.won = true
		self.api.grade.Begin("Boss", nil, "BossFightWin")
	end
	self.api.grade.Mood(if self.won then ramp(t, SUN, SUN + 0.9) else math.max(0.4, storm))
	self.api.grade.Edges(Color3.fromRGB(2, 12, 22), 0.12 + 0.42 * storm)
	if self.sunRays then
		local k = if free then ramp(t, SUN, SUN + 0.9) else 0
		self.sunRays.Intensity = if free then 0.07 * k else self.raysWas[1] * (1 - storm)
		self.sunRays.Spread = if free then 0.8 else self.raysWas[2]
	end
end

local function stepLights(self: any, t: number, world: any, cam: CFrame, chest: Vector3)
	local storm = world.storm or 0
	local lights = self.lights
	local function set(name: string, track: any, spot: boolean?)
		local own = lights[name]
		if not own then
			return
		end
		local power = if track then track.power else 0
		local brightness = math.min(power * own.spec.K, own.spec.Max or 40)
		own.light.Enabled = brightness > 0.01
		if brightness <= 0.01 then
			return
		end
		own.light.Brightness = brightness
		local at = Vector3.new(track.x, track.y, track.z)
		own.at.CFrame = if spot then CFrame.lookAt(at, Vector3.new(track.toX, track.toY, track.toZ)) else CFrame.new(at)
		if track.r then
			own.light.Color = Color3.new(math.min(1, track.r), math.min(1, track.g), math.min(1, track.b))
		end
	end
	set("Lovibum", Clip.Fx("LightLovibum", t))
	set("Hit", Clip.Fx("LightHit", t))
	set("Player", Clip.Fx("LightPlayer", t))
	set("Dog", Clip.Fx("LightDog", t))
	set("Key", Clip.Fx("LightKey", t), true)
	set("RimDog", Clip.Fx(if t < CAUGHT then "LightRimDog" else "LightRimPlayer", t), true)
	local fill = lights.Fill
	if fill then
		-- заполнение от камеры на грудь игрока; камера низко — слабее, иначе белеет пол
		local k = storm * 1.1 * lerp(0.35, 1, math.clamp(cam.Y / 5, 0, 1))
		local gold = if t > SUN then ramp(t, SUN, SUN + 0.9) else 0
		local brightness = math.max(k * fill.spec.K, gold * fill.spec.WinK)
		fill.light.Enabled = brightness > 0.01
		fill.light.Brightness = brightness
		fill.light.Color = if gold > 0 then fill.spec.Win else fill.spec.Color
		local side = Vector3.new(cam.RightVector.X, 0, cam.RightVector.Z)
		fill.at.CFrame = CFrame.lookAt(cam.Position - side * 3 + UP * 5, chest)
	end
end

local function stepVortex(self: any, t: number, frame: any)
	local v = Clip.Fx("Vortex", t)
	local gui = self.gui
	if not v or frame.flat then
		gui.Enabled = false
		return
	end
	gui.Enabled = true
	local V = Fx.Vortex
	local flash = self.flash
	local cam = frame.cam
	self.sky.CFrame = CFrame.new(self.feet)
		* CFrame.new(cam.Position + Vector3.new(v.x, v.y, v.z))
		* CFrame.new(0, 0, 0, v.qx, v.qy, v.qz, v.qw)
	local function size(image: ImageLabel, radius: number)
		local s = 2 * radius / V.Size
		image.Size = UDim2.fromScale(s, s)
	end
	for i, image in self.layers do
		size(image, v["size" .. i] * v.scale)
		image.Rotation = math.deg(v["turn" .. i])
		image.ImageTransparency = 1 - math.clamp(v["show" .. i], 0, 1)
		image.ImageColor3 = times(V.Colors[i], 1 + V.Flash[i] * flash)
	end
	local open = if t > CAUGHT then 1 - math.exp(-(t - CAUGHT) * 2.4) else 0
	local tone = V.Core[1]:Lerp(V.Core[2], open)
	size(self.core, v.core * v.scale)
	self.core.ImageColor3 = tone
	self.core.ImageTransparency = 1 - math.clamp(v.coreShow, 0, 1)
	size(self.halo, v.core * v.scale * 1.6)
	self.halo.ImageColor3 = tone
	self.halo.ImageTransparency = 1 - math.clamp(v.coreShow, 0, 1) * 0.2
	size(self.window, v.core * v.scale * 0.84)
	self.window.ImageTransparency = 1 - math.clamp(v.windowShow, 0, 1)
	size(self.ring, v.ring * v.scale)
	self.ring.ImageTransparency = 1 - math.clamp(v.ringShow, 0, 1)
	-- молнии светят изнутри туч
	local w = frame.clock
	local storm = frame.world.storm or 0
	for i, image in self.inner do
		local x = w * 0.8 + i * 0.37
		local k = math.floor(x)
		local u = x - k
		local a, r = hash(i, k) * 6.283, 430 * (0.3 + 0.55 * hash(i + 9, k)) * v.scale
		local on = if hash(i + 3, k) > 0.45 then 1 else 0
		image.Position = UDim2.fromScale(0.5 + math.cos(a) * r / V.Size, 0.5 + math.sin(a) * r / V.Size)
		size(image, 430 * (0.22 + 0.3 * hash(i + 5, k)) * v.scale)
		image.ImageTransparency = 1 - math.clamp(storm * (on * 0.5 * math.sin(u * math.pi) ^ 2 + flash * 0.55), 0, 0.9)
	end
end

local function stepRain(self: any, t: number, frame: any)
	local cam = frame.cam
	local origin = CFrame.new(self.feet)
	local wet = ramp(t, 1, 3) * (1 - ramp(t, SUN, SUN + 0.5))
	if frame.ink > 0 then
		wet = 0
	end
	if frame.flat ~= self.flatWas then -- капли, что уже в воздухе, рисунок не режут
		self.flatWas = frame.flat
		for _, rain in if frame.flat then self.rains else {} do
			rain.emitter:Clear()
		end
	end
	local along = Fx.Rain.Speed.Unit
	local side = along:Cross(Vector3.new(0, 0, 1)).Unit
	local turn = CFrame.fromMatrix(Vector3.zero, side, along)
	for _, rain in self.rains do
		rain.emitter.Rate = rain.rate * wet
		-- коробка сдвинута против ветра: капли проходят перед камерой за свою жизнь
		local at = cam.Position + cam.LookVector * rain.spec.Ahead - along * rain.spec.Box * 0.45
		rain.part.CFrame = origin * (turn + at)
	end
	local flat = Vector3.new(cam.LookVector.X, 0, cam.LookVector.Z)
	flat = if flat.Magnitude > 0.01 then flat.Unit else Vector3.new(0, 0, -1)
	local at = cam.Position + flat * self.splash.spec.Ahead
	self.splash.part.CFrame = origin * CFrame.new(math.clamp(at.X, -12, 12), 0.12, at.Z)
	local near = if cam.Y < 9 then wet else 0
	self.splash.emitter.Rate = self.splash.rate * near
	if self.drops then
		self.drops.Rate = self.dropRate * near
	end
	local gold = if t > SUN then ramp(t, SUN + 0.05, SUN + 0.5) * (1 - ramp(t, SUN + 2.2, SUN + 4.4)) else 0
	self.motes.Rate = (if self.low then 8 else 26) * gold
	if gold > 0 then
		self.air.CFrame = origin * CFrame.new(cam.Position + cam.LookVector * 15 + UP * 6)
	end
end

local function cards(self: any, t: number, frame: any)
	local draw = self.draw
	local cam: CFrame = frame.cam
	local eye, look = cam.Position, cam.LookVector
	local storm = frame.world.storm or 0
	local w = frame.clock
	local flash = self.flash
	local ink = frame.ink > 0
	local head = frame.dog.Head
	if ink then
		return
	end
	-- мягкая тень под псом в прыжке
	local dog = frame.dog.Torso.Position
	if t > 4.68 and t < 30.66 and frame.seen and dog.Y - 3.9 * SCALE > 0.6 then
		local k = lerp(7, 12, math.clamp(1 - (dog.Y - 3.9 * SCALE) / 18, 0, 1))
		draw:Card("Glow", {
			p = Vector3.new(dog.X, 0.12, dog.Z),
			w = 1.5 * k,
			h = 2 * k,
			c = hex("000000"),
			o = 0.75,
			n = UP,
		})
	end
	-- до молнии: вдали открываются два янтарных глаза
	if t > 2 and t < Clip.Marks.dogShown[1] then
		local a = head * (Vector3.new(0, 1.05, 2.62) * SCALE)
		local open = ramp(t, 2.15, 2.4) * (1 - math.max(0, 1 - math.abs(t - 2.68) / 0.09))
		draw:Card("Glow", {
			p = a + Vector3.new(0, -2, -1),
			w = 34,
			h = 30,
			c = hex("020A12"),
			o = 0.9 * ramp(t, 2, 2.5),
			order = -2,
		})
		for _, q in { -1, 1 } do
			local p = a + Vector3.new(q * 3.2, 0, 1)
			draw:Card("Glow", { p = p, w = 16, h = 13 * open, c = hex("FF8A1E"), o = 0.6 * open, add = true })
			for _ = 1, 3 do
				draw:Card("Glow", {
					p = p,
					w = 6.8,
					h = 3.6 * open,
					c = hex("FFC84A"),
					o = open,
					add = true,
					roll = -q * 0.32,
				})
			end
		end
	end
	-- дымка слоями: перед псом тоньше
	local toDog = (dog - eye):Dot(look)
	for i = 0, 25, if self.low then 3 else 1 do
		local p = Vector3.new(math.sin(i * 2.4) * 16 + math.sin(w * 0.25 + i) * 5, 5 + 3 * hash(i, 8), -185 + i * 13)
		local d = (p - eye):Dot(look)
		if d >= 16 and d < 170 then
			local thin = if t > RAGE and frame.fov < 45 and d < toDog + 6 then 0.25 else 1
			if t < RAGE then
				thin = lerp(0.2, 1, sm((d - toDog - 4) / 8))
			end
			draw:Card("Smoke", {
				p = p,
				w = 58,
				h = 15 + 8 * hash(i, 9),
				c = hex("2F8296"),
				o = 0.2 * thin * storm * sm((d - 16) / 20) * (1 + 0.7 * flash),
				add = true,
			})
		end
	end
	-- фонари трассы
	if not self.low then
		for i, z in LAMPS do
			for _, x in { -31.4, 31.4 } do
				local p = Vector3.new(x, 6.4, z)
				local on = storm * ramp(t, 1.5 + i * 0.07, 1.7 + i * 0.07)
				local d = (p - eye).Magnitude
				if on > 0.02 and d < 150 and (p - eye):Dot(look) > 0 then
					local k = math.exp(-d * 0.006) * on * (0.92 + 0.08 * math.sin(w * 9 + i * 4 + x))
					draw:Card("Glow", { p = p, w = 6, c = hex("7FE3F0"), o = 0.55 * k, add = true })
				end
			end
		end
	end
	-- листья по ветру
	local wind = ramp(t, 0.5, 1.4) * (1 - ramp(t, SUN, SUN + 1))
	if wind > 0.05 then
		local c = eye + look * 18
		for i = 0, if self.low then 3 else 8 do
			local p = Vector3.new(
				wrap(hash(i, 21) * 40 + 26 * w * (0.8 + hash(i, 22) * 0.5), c.X, 40),
				1.5 + 9 * hash(i, 23) + math.sin(w * 3 + i * 2) * 1.2,
				wrap(hash(i, 24) * 40 + 6 * w, c.Z, 40)
			)
			if (p - eye).Magnitude > 6 then
				draw:Cube(
					"leaf" .. i,
					CFrame.new(p) * CFrame.Angles(w * 5 + i, w * 3, w * 4 + i),
					Vector3.new(0.42, 0.06, 0.26),
					hex("8FBF3A"):Lerp(hex("2C6B4A"), storm)
				)
			end
		end
	end
	-- окно в тучах: столб света на герое, потом кольцо дня по земле, солнце и лучи
	local hips = frame.pose.hips.Position
	local foot = Vector3.new(hips.X, 0, hips.Z)
	local since = t - CAUGHT
	if since > 0 then
		local win = math.clamp(since / 0.5, 0, 1) * (1 - ramp(t, SUN + 0.2, SUN + 1.6))
		if win > 0.01 then
			local close = t < 37.2
			local top = if close
				then Vector3.new(-0.2, 1, 0.12).Unit
				else (self.sky.CFrame.Position - self.feet - foot).Unit
			for q = 1, if self.low then 2 else 5 do
				local p = foot + Vector3.new((q - 3) * 2.4, 0, 0)
				draw:Line(
					"Streak",
					p + top * 159,
					p - top * 11,
					({ 26, 15, 9, 11, 7 })[q],
					hex("FFE7B0"),
					win
						* (if close then 0.35 else 1)
						* ({ 0.07, 0.1, 0.09, 0.08, 0.08 })[q]
						* (0.85 + 0.15 * math.sin(w * 1.3 + (q - 1) * 2))
				)
			end
			draw:Card("Glow", {
				p = foot + UP * 0.1,
				w = 26,
				c = hex("FFB44A"),
				o = 0.3 * win,
				add = true,
				n = UP,
			})
		end
	end
	local free = t - SUN
	if free > 0 then
		local gold = ramp(free, 0, 0.9)
		local r = -8 + 90 * free + 60 * free * free + 4
		local fade = math.exp(-free * 1.5)
		if r > 0 and r < 300 then
			draw:Card("Shock", {
				p = foot + UP * 0.15,
				w = 2.15 * r,
				c = hex("FFE08A"),
				o = math.min(1, 1.4 * fade),
				add = true,
				n = UP,
			})
		end
		local sun = eye + SUN_AT * 450
		draw:Card("Glow", { p = sun, w = 330, c = hex("FFA93A"), o = 0.12 * gold, add = true })
		draw:Card("Glow", { p = sun, w = 86, c = hex("FFF6D8"), o = 0.8 * gold, add = true })
		local from = eye + SUN_AT * 150
		for q = 0, 10, if self.low then 2 else 1 do
			local a = q / 11 * 6.283 + 0.12 * w * (if q % 2 == 1 then 0.5 else -0.3) + hash(q, 41)
			local dir = cam.RightVector * math.cos(a) + cam.UpVector * math.sin(a)
			local l = 130 + 90 * hash(q, 42)
			draw:Line(
				"Glow",
				from + dir * l * 1.1,
				from - dir * l * 0.2,
				13 + 15 * hash(q, 43),
				hex("FFAE40"),
				gold * 0.15 * (0.7 + 0.3 * math.sin(w * 0.9 + q * 1.9))
			)
		end
	end
end

local function stepLines(self: any, t: number, frame: any)
	local storm = frame.world.storm or 0
	local ink = frame.flat
	local power = Clip.Fx("Power", t)
	local own = self.dogLine
	-- пёс: до T 4,82 — чёрный силуэт
	local shape = if t < 4.823 then 1 else math.clamp(1 - (t - 4.823) / 0.173, 0, 1)
	own.Enabled = frame.seen and not ink
	if own.Enabled then
		local amber = if power then math.clamp(power.dog, 0, 1) else 0
		own.OutlineColor = hex("49C3E6"):Lerp(hex("FFC65A"), amber)
		own.OutlineTransparency = 1 - storm * lerp(0.55, 0.95, amber)
		-- силуэт — чёрный; дальше — чуть рыжей заливки: холодная тень красила пса в болотный
		own.FillColor = if shape > 0.02 then hex("05080C") else hex("FF8A2A")
		own.FillTransparency = if shape > 0.02 then 1 - shape * 0.97 else 1 - 0.1 * storm
	end
	local mine = self.heroLine
	if mine then
		mine.Enabled = storm > 0.05 and not ink
		if mine.Enabled then
			local blue = if power then math.clamp(power.player, 0, 1) else 0
			mine.OutlineColor = hex("6FD8F5"):Lerp(hex("6FD9FF"), blue)
			mine.OutlineTransparency = 1 - storm * lerp(0.6, 0.95, blue)
		end
	end
	local glow = if frame.seen then shape * ramp(t, 3.033, 3.27) else 0
	for _, eye in self.eyes do
		eye.part.Transparency = 1 - glow
		if glow > 0 then
			eye.part.CFrame = CFrame.new(self.feet)
				* frame.dog.Head
				* CFrame.new(Vector3.new(0.735 * eye.side, 1.05, 2.62) * SCALE)
				* CFrame.Angles(0, 0, 0.32 * eye.side)
		end
	end
end

-- Вспышки клипа: каждую спросить у бюджета экрана (CaptureGrade.Allow); отказ — в четверть силы.
local function stepFlashes(self: any, frame: any)
	for _, flash in Data.Flashes do
		if flash[1] > frame.was and flash[1] <= frame.t then
			self.dim = not self.api.grade.Allow(flash[2] >= 0.7)
		end
	end
	if self.dim == nil then
		self.dim = self.api.grade.LessFlashes()
	end
end

function BossFightStorm.Step(self: any, frame: any)
	local t = frame.t
	stepFlashes(self, frame)
	stepLook(self, t, frame.world, frame.flat)
	stepTiles(self, t, frame.pose.hips.Position)
	stepVortex(self, t, frame)
	if frame.flat then
		for _, own in self.lights do
			own.light.Enabled = false
		end
	else
		stepLights(self, t, frame.world, frame.cam, frame.pose.hips.Position + UP * 1.6)
	end
	stepRain(self, t, frame)
	cards(self, t, frame)
	stepLines(self, t, frame)
end

return BossFightStorm
