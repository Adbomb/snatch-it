--!strict
-- Ярость Junkyard Dog, сила игрока и столкновение (D139, docs/BOSS_FIGHT_PLAN.md, 5.4; черновик — docs/boss_fight_draft/fx_yarost.js):
-- T 21,75–30,66 и сила вокруг бойцов до поимки (36,49). Сила пса, игрока, глаз и точка столкновения — из клипа (Fx "Power").
-- Языки огня, искры, пыль — частицы; земля, разряды, лучи — карточки и ленты; глыбы — кубики. Точки — в осях сцены.
-- Зависит от Shared/BossFightClip, World/BossFightDraw, World/BossFightHero (где части копии), World/BossFightStorm (цвет земли).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local World = script.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Clip = require(Shared:WaitForChild("BossFightClip"))
local Data = require(Shared:WaitForChild("Config"):WaitForChild("BossFight"))
local Draw = require(World:WaitForChild("BossFightDraw"))
local Hero = require(World:WaitForChild("BossFightHero"))
local Storm = require(World:WaitForChild("BossFightStorm"))

local BossFightPower = {}
BossFightPower.__index = BossFightPower

local hex = Draw.Hex
local S = Data.DogScale
local UP = Vector3.new(0, 1, 0)
local FLAT = Vector3.new(1, 0, 1)
local INK = Clip.Marks.ink
local FREE = Clip.Marks.ink[5] -- дальше — Shared/BossFightEnd
local DROP = { 39.61, 40.5 } -- камешки, что висели вокруг, разлетаются и падают
local RAGE, BOLT, WAKE, CLASH = 21.75, 22.856, 24.37, 27.77 -- начало, молния в пса, сила игрока, столкновение
local AM, AM1, AM2 = hex("FF9A1F"), hex("FFC65A"), hex("FFF0C4")
local BL, BL1, BL2 = hex("1F9DFF"), hex("6FD9FF"), hex("E2FBFF")
local WHITE = hex("FFFFFF")
local PIT = Vector3.new(0, 0, 34) -- провал под столкновением
local FLICKER = { 1, 0.55, 1, 0.8, 0.5, 0.75, 0.4, 0.3, 0.2, 0.12 }
-- откуда растут языки и разряды: сустав → сколько точек
local DOG_POINTS =
	{ Torso = 6, Head = 3, Tail = 1, FUpperL = 1, FUpperR = 1, BUpperL = 1, BUpperR = 1, FLowerL = 1, BLowerR = 1 }
local HERO_POINTS = { "UpperTorso", "Head", "RightLowerArm", "LeftUpperArm", "RightLowerLeg", "LeftLowerLeg" }

local function lerp(a: number, b: number, k: number): number
	return a + (b - a) * k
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
local function upTo(p: Vector3, dir: Vector3): CFrame
	if dir.Y > 0.99 then
		return CFrame.new(p)
	end
	return CFrame.lookAt(p, p + dir) * CFrame.Angles(-math.pi / 2, 0, 0)
end
local function flatOf(o: number): (number) -> number
	return function()
		return o
	end
end

-- Точка на поверхности бруска size.
local function surface(rng: Random, size: Vector3): Vector3
	local p = Vector3.new(rng:NextNumber() - 0.5, rng:NextNumber() - 0.5, rng:NextNumber() - 0.5)
	local axis = rng:NextInteger(1, 3)
	local far = if rng:NextNumber() > 0.5 then 0.5 else -0.5
	p = if axis == 1
		then Vector3.new(far, p.Y, p.Z)
		elseif axis == 2 then Vector3.new(p.X, 0.5, p.Z)
		else Vector3.new(p.X, p.Y, far)
	return p * size * 0.9
end

function BossFightPower.New(context: any): any
	local draw = context.draw
	local low = context.low
	local self: any = setmetatable({
		draw = draw,
		low = low,
		few = if low then 0.35 else 1,
		feet = context.feet,
		hero = context.state.hero,
		stand = Clip.Pose(22).torso.Position.Y,
		hipsUp = Clip.Pose(24.4).hips.Position.Y,
		tones = {},
		flames = {},
		dogAt = {},
		heroAt = {},
	}, BossFightPower)
	for i, day in { "8A6A3C", "6D5230", "9B7A48", "7FB52E" } do
		self.tones[i] = (Storm.Shades(hex(day)))
	end

	-- точки на псе: самая большая деталь сустава
	local best: { [string]: any } = {}
	for _, piece in context.state.pieces do
		local now = best[piece.joint]
		if not now or piece.size.Magnitude > now.size.Magnitude then
			best[piece.joint] = piece
		end
	end
	local rng = Random.new(5)
	for joint, n in DOG_POINTS do
		local piece = best[joint]
		if piece then
			for _ = 1, n do
				table.insert(self.dogAt, { joint = joint, p = piece.offset * surface(rng, piece.size) })
			end
		end
	end
	for _, name in HERO_POINTS do
		local bone = context.state.hero.model and context.state.hero.model:FindFirstChild(name)
		local size = if bone and bone:IsA("BasePart") then bone.Size else Vector3.one
		for _ = 1, 2 do
			table.insert(self.heroAt, { name = name, p = surface(rng, size) })
		end
	end

	local function holder(): Attachment
		local at = Instance.new("Attachment")
		at.Parent = draw.carrier
		return at
	end
	-- язык огня: рождается на теле и уходит вверх (в полёте — назад) позади тела
	local function flame(own: any): any
		local at = holder()
		local emitter = draw:Emitter("Flame", {
			Color = ColorSequence.new(own.c),
			LightEmission = if own.solid then 0 else 1,
			FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4,
			FlipbookMode = Enum.ParticleFlipbookMode.OneShot,
			Orientation = Enum.ParticleOrientation.VelocityParallel,
			Rotation = NumberRange.new(90),
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.new(16, 16),
			Lifetime = NumberRange.new(own.life * 0.8, own.life * 1.2),
			Speed = NumberRange.new(own.rise / own.life * 0.8, own.rise / own.life * 1.2),
			Squash = NumberSequence.new(0.25),
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1 - own.o),
				NumberSequenceKeypoint.new(0.75, 1 - own.o),
				NumberSequenceKeypoint.new(1, 1),
			}),
			ZOffset = own.z,
			Rate = 0,
			Enabled = true,
		}, at)
		own.at, own.emitter, own.last = at, emitter, 0
		table.insert(self.flames, own)
		return own
	end
	for i, spot in self.dogAt do
		flame({
			who = "dog",
			spot = spot,
			c = if i % 2 == 0 then hex("FF8A1C") else hex("FF6A0C"),
			solid = i % 2 == 0, -- половина языков плотные: иначе янтарь белеет
			o = if i % 2 == 0 then 0.7 else 0.62,
			size = 9.4,
			rise = 7.5,
			life = 0.9,
			rate = if low then 1.3 else 3.4,
			z = -4,
		})
		if not low and i % 2 == 0 then
			flame({
				who = "dog",
				spot = spot,
				c = hex("FFA02A"),
				o = 0.6,
				size = 5.7,
				rise = 5,
				life = 0.7,
				rate = 2.8,
				z = -3,
			})
		end
	end
	for i, spot in self.heroAt do
		if i % 2 == 1 then
			flame({
				who = "hero",
				spot = spot,
				c = BL,
				o = 0.62,
				size = 3.1,
				rise = 3,
				life = 0.7,
				rate = if low then 1.5 else 4.2,
				z = -1.4,
			})
		elseif not low then
			flame({ who = "hero", spot = spot, c = BL1, o = 0.6, size = 2, rise = 2.2, life = 0.6, rate = 2, z = -1.1 })
		end
	end

	-- площадки, с которых поднимаются искры и пыль
	local function plate(name: string, size: Vector3): BasePart
		local part = Instance.new("Part")
		part.Name = name
		part.Transparency = 1
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = false
		part.Size = size
		part.Parent = context.folder
		return part
	end
	local fade = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.3, 0.1),
		NumberSequenceKeypoint.new(0.7, 0.1),
		NumberSequenceKeypoint.new(1, 1),
	})
	local function embers(parent: Instance, c1: Color3, c2: Color3, size: number, high: number): ParticleEmitter
		return draw:Emitter("Glow", {
			Color = ColorSequence.new(c1, c2),
			LightEmission = 1,
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.new(12, 12),
			Speed = NumberRange.new(high * 0.35, high * 0.8),
			Lifetime = NumberRange.new(1.2, 2),
			Size = NumberSequence.new({
				NumberSequenceKeypoint.new(0, size * 2.4, size),
				NumberSequenceKeypoint.new(1, size * 1.4, size * 0.6),
			}),
			Transparency = fade,
			Rate = 0,
			Enabled = true,
		}, parent)
	end
	local function strokes(
		parent: Instance,
		c: Color3,
		size: number,
		speed: number,
		life: number,
		o: number
	): ParticleEmitter
		return draw:Emitter("Streak", {
			Color = ColorSequence.new(c),
			LightEmission = 1,
			Orientation = Enum.ParticleOrientation.VelocityParallel,
			Rotation = NumberRange.new(90),
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.zero,
			Speed = NumberRange.new(speed * 0.8, speed * 1.2),
			Lifetime = NumberRange.new(life * 0.8, life * 1.2),
			Size = NumberSequence.new(size),
			Squash = NumberSequence.new(0.5),
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1),
				NumberSequenceKeypoint.new(0.5, 1 - o),
				NumberSequenceKeypoint.new(1, 1),
			}),
			Rate = 0,
			Enabled = true,
		}, parent)
	end
	self.dogPlate = plate("PowerDog", Vector3.new(26, 1, 26))
	self.heroPlate = plate("PowerHero", Vector3.new(7, 0.5, 7))
	self.windPlate = plate("PowerWind", Vector3.new(26, 1, 9))
	self.dogEmbers = embers(self.dogPlate, AM1, AM, 0.6, 14)
	self.dogRise = strokes(self.dogPlate, AM1, 10, 22, 0.75, 0.6)
	self.heroEmbers = embers(self.heroPlate, BL2, BL1, 0.34, 6)
	self.heroRise = strokes(self.heroPlate, BL1, 4.2, 10, 0.6, 0.7)
	self.wind = strokes(self.windPlate, hex("FFE3B8"), 6, 80, 0.55, 0.22)
	local function dust(parent: Instance?, props: { [string]: any }): ParticleEmitter
		props.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4
		props.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
		props.Rotation = NumberRange.new(0, 360)
		return draw:Emitter("Dust", props, parent)
	end
	-- кольцо ветра: клубы по кругу разлетаются до 74 стадов
	local ring = plate("PowerRing", Vector3.new(8, 0.6, 8))
	self.ring = ring
	self.ringDust = dust(ring, {
		Shape = Enum.ParticleEmitterShape.Cylinder,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward,
		EmissionDirection = Enum.NormalId.Top,
		Color = ColorSequence.new(hex("B99B73")),
		Speed = NumberRange.new(72, 86),
		Drag = 1.66,
		Lifetime = NumberRange.new(1.5, 2),
		Size = NumberSequence.new(5, 12),
		Transparency = NumberSequence.new(0.6, 1),
	})
	-- пыль столбом вокруг провала: ближе к псу тёплая, к игроку холодная
	self.columns = {}
	for i, tone in { "C79A62", "7FA9C4" } do
		local own = plate("PowerDust" .. i, Vector3.new(36, 1, 16))
		own.CFrame = CFrame.new(context.feet + PIT + Vector3.new(0, 0.5, if i == 1 then 13 else -13))
		self.columns[i] = dust(own, {
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.new(10, 10),
			Color = ColorSequence.new(hex(tone)),
			Speed = NumberRange.new(4, 7),
			Lifetime = NumberRange.new(1.6, 2.4),
			Size = NumberSequence.new(6, 15),
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1),
				NumberSequenceKeypoint.new(0.4, 0.55),
				NumberSequenceKeypoint.new(1, 1),
			}),
			Rate = 0,
			Enabled = true,
		})
	end
	-- пар из ноздрей
	self.steam = {}
	for i, side in { 1, -1 } do
		self.steam[i] = {
			side = side,
			emitter = dust(nil, {
				EmissionDirection = Enum.NormalId.Top,
				SpreadAngle = Vector2.new(14, 14),
				Color = ColorSequence.new(hex("C4D6E6")),
				Speed = NumberRange.new(5, 7),
				Drag = 2,
				Lifetime = NumberRange.new(0.6, 0.8),
				Size = NumberSequence.new(0.9, 4),
				Transparency = NumberSequence.new(0.6, 1),
				Rate = 0,
				Enabled = true,
			}),
		}
	end
	-- искры навстречу в тишине
	self.meet = {}
	for i, tone in { AM1, BL1 } do
		self.meet[i] = draw:Emitter("Glow", {
			Color = ColorSequence.new(tone),
			LightEmission = 1,
			EmissionDirection = Enum.NormalId.Top,
			SpreadAngle = Vector2.new(30, 30),
			Speed = NumberRange.new(2, 5),
			Lifetime = NumberRange.new(1, 1.8),
			Size = NumberSequence.new(0.9),
			Transparency = fade,
			Rate = 0,
			Enabled = true,
		})
	end

	-- глыбы: место каждой постоянно
	self.rocks = {}
	rng = Random.new(77)
	local big, small = 18, 38
	if low then
		big, small = 8, 12
	end
	for q = 1, big + small do
		local large = q <= big
		table.insert(self.rocks, {
			key = "g" .. q,
			large = large,
			a = rng:NextNumber() * 6.283,
			spin = 0.25 + rng:NextNumber() * 0.5,
			r = if large then 15 + rng:NextNumber() * 12 else 10 + rng:NextNumber() * 17,
			wait = rng:NextNumber() * 0.25,
			h = if large then 1 + rng:NextNumber() * 15 else 3 + rng:NextNumber() * 27,
			z = if large then 2.6 + rng:NextNumber() * 2.8 else 0.5 + rng:NextNumber() * 1.3,
			t1 = 0.1 + rng:NextNumber() * (if large then 0.35 else 1.4),
			t2 = rng:NextNumber() * 6,
			tone = if large then (if rng:NextNumber() > 0.5 then 4 else 1) else 1 + q % 4,
		})
	end
	return self
end

function BossFightPower.Destroy(_self: any) end

-- ── помощники кадра ─────────────────────────────────────────────────────────────────────────────────────────────────
local function ground(self: any, tex: string, p: Vector3, r: number, c: Color3, o: number, y: number, roll: number?)
	self.draw:Card(tex, {
		p = Vector3.new(p.X, y, p.Z),
		w = r * 2,
		c = c,
		o = math.min(1, o),
		add = true,
		n = UP,
		roll = roll or 0,
		order = 0.3 + y,
	})
end

-- Глубже в кадр на k стадов (k < 0 — ближе к камере).
local function back(self: any, p: Vector3, k: number): Vector3
	return p + (p - self.eye).Unit * k
end

-- Разряд: мягкая лента и белая сердцевина.
local function spark(
	self: any,
	a: Vector3,
	b: Vector3,
	rng: Random,
	amp: number,
	steps: number,
	w: number,
	c: Color3,
	o: number
)
	local points = Draw.Jag(a, b, rng, amp, steps)
	self.draw:Ribbon("Streak", points, function(u)
		return w * 5 * (1 - 0.6 * u)
	end, c, flatOf(0.6 * o), true, 0.4)
	self.draw:Ribbon("Solid", points, function(u)
		return w * 1.6 * (1 - 0.6 * u)
	end, c:Lerp(WHITE, 0.65), flatOf(o), true, 0.5)
end

local function arcs(
	self: any,
	spots: { Vector3 },
	middle: Vector3,
	n: number,
	d0: number,
	d1: number,
	w: number,
	c: Color3,
	o: number,
	out: number
)
	if #spots < 2 or o < 0.02 then
		return
	end
	for q = 1, n do
		local rng = Random.new(math.floor(self.w * 9 + q * 0.37) * 29 + q * 101 + 2)
		local a = spots[rng:NextInteger(1, #spots)]
		local b: Vector3? = nil
		for _ = 1, 24 do
			local e = spots[rng:NextInteger(1, #spots)]
			local d = (e - a).Magnitude
			if d > d0 and d < d1 then
				b = e
				break
			end
		end
		if b and rng:NextNumber() >= 0.25 then
			spark(self, a + (a - middle).Unit * out, b + (b - middle).Unit * out, rng, 0.3, 2, w, c, o)
		end
	end
end

-- Камешки отрываются от земли вокруг p.
local function stones(
	self: any,
	id: string,
	p: Vector3,
	n: number,
	r0: number,
	r1: number,
	h: number,
	z: number,
	rate: number,
	k: number
)
	if k < 0.02 then
		return
	end
	for q = 0, n - 1 do
		local s = self.w * rate * (0.7 + 0.6 * ((q * 0.33) % 1)) + q * 0.618
		local u = s % 1
		local rng = Random.new(math.floor(s) * 13 + q * 17 + 4)
		local a, r = rng:NextNumber() * 6.283, lerp(r0, r1, math.sqrt(rng:NextNumber()))
		local size = z * (0.35 + rng:NextNumber()) * k * clamp(u * 8) * clamp((1 - u) * 4)
		if size > 0.08 then
			local high = 0.2 + u * h * (0.4 + 0.9 * rng:NextNumber())
			self.draw:Cube(
				id .. q,
				CFrame.new(p.X + math.cos(a) * r, high, p.Z + math.sin(a) * r)
					* CFrame.Angles(s * 2 * rng:NextNumber(), s * 3 * rng:NextNumber(), q),
				Vector3.one * size,
				self.tones[q % 4 + 1]
			)
		end
	end
end

-- ── тело: огонь, искры ──────────────────────────────────────────────────────────────────────────────────────────────
local function fires(self: any, frame: any)
	local A, B, hush = clamp(self.A), clamp(self.B), self.hush
	local size = math.clamp(frame.pose.size, 0.12, 1)
	for _, own in self.flames do
		local dog = own.who == "dog"
		local k = if dog then A else B
		local rate = 0
		if k > 0.02 and not self.ink then
			local spot = own.spot
			local p = if dog
				then (frame.dog[spot.joint] * (spot.p * size)) :: Vector3
				else Hero.Where(self.hero, spot.name) * spot.p
			own.at.CFrame = upTo(p, if dog then self.leanDog else self.leanHero)
			rate = own.rate * k * (1 - (if dog then 0.64 else 0.75) * hush)
			local z = own.size * (if dog then size else 1)
			if math.abs(z - own.last) > own.size * 0.04 then
				own.last = z
				own.emitter.Size = NumberSequence.new({
					NumberSequenceKeypoint.new(0, z * 0.75, z * 0.2),
					NumberSequenceKeypoint.new(0.35, z, z * 0.3),
					NumberSequenceKeypoint.new(1, z * 0.7, z * 0.2),
				})
			end
			-- пёс вспыхивает сразу от молнии: без первого снопа огонь разгорался бы полсекунды
			if dog and not own.lit and k > 0.3 then
				own.lit = true
				own.emitter:Emit(if self.low then 1 else 2)
			end
		end
		own.emitter.Rate = rate
	end
end

local function dogPower(self: any, frame: any)
	local draw, t, w = self.draw, self.t, self.w
	local x = t - BOLT
	local dog, A, hush = self.dog, clamp(self.A), self.hush
	-- тишина перед молнией: пар из ноздрей, камешки отрываются от земли
	local steam = if t > 22.07 and t < 22.5 then 14 * self.few else 0
	for _, own in self.steam do
		own.emitter.Rate = steam
		if steam > 0 then
			own.emitter.Parent.CFrame = frame.dog.Head
				* CFrame.new(Vector3.new(own.side * 0.45, 0.45, 3.5) * S)
				* CFrame.Angles(math.rad(120), 0, math.rad(-20) * own.side)
		end
	end
	if t < BOLT + 0.1 then
		local ahead = frame.dog.Torso.LookVector * FLAT
		stones(self, "n", dog - ahead * 13, if self.low then 10 else 30, 2, 10, 7, 0.6, 0.42, ramp(t, 21.85, 22.25))
	end
	-- молния из туч в спину
	if x >= 0 and x < 0.95 then
		local hit = frame.dog.Torso * (Vector3.new(0, 2.75, 2.6) * S)
		local top = Vector3.new(dog.X + 4, 118, dog.Z + 14)
		local pow = FLICKER[math.floor(x / 0.095) + 1] or 0
		local grown = math.min(x, 0.051)
		local shape = math.floor(x / 0.19)
		draw:Bolt({
			a = top,
			b = hit,
			t = grown,
			w = (0.55 + 0.45 * pow) * (1 + 0.9 * math.exp(-x / 0.12)),
			n = 9,
			seed = shape * 7 + 41,
			halo = hex("58B8FF"),
			o = pow,
		})
		if x < 0.6 and not self.low then
			draw:Bolt({
				a = top + Vector3.new(4, 0, 0),
				b = dog + Vector3.new(13, 0, 3),
				t = grown,
				w = 0.5,
				n = 3,
				seed = shape * 5 + 19,
				halo = hex("58B8FF"),
				o = pow * 0.8,
			})
		end
		local k = math.exp(-x / 0.22)
		draw:Card("Glow", { p = back(self, hit, -2), w = 15 + 6 * k, c = AM1, o = 0.6 * k, add = true, order = 1 })
		draw:Card("Spark", {
			p = back(self, hit, -3),
			w = 26 * (0.5 + 0.5 * k),
			h = 20 * (0.5 + 0.5 * k),
			c = hex("FFF4D6"),
			o = 0.95 * k,
			add = true,
			order = 1.2,
		})
	end
	local on = A > 0.01
	local stay = 1 - self.air
	self.dogPlate.CFrame = CFrame.new(self.feet + dog)
	self.dogEmbers.Rate = if on then 20 * A * self.few else 0
	self.dogRise.Rate = if on and hush < 0.5 and self.air < 0.5 then 20 * A * self.few else 0
	if on then
		local size = math.clamp(frame.pose.size, 0.12, 1)
		if stay > 0 and x > 0 then
			-- земля под псом
			local f = stay * A
			local r = 27 * (1 - math.exp(-x * 5))
			ground(self, "Cracks", dog, r, AM, f * (0.8 + 0.2 * math.sin(w * 5)), 0.3)
			ground(self, "Cracks", dog, r, AM2, f * (0.35 + 0.4 * (if x < 0.7 then math.exp(-x / 0.3) else 0)), 0.34)
			ground(self, "Glow", dog, 24, AM, f * 0.3, 0.26)
			stones(self, "d", dog, if self.low then 10 else 30, 5, 17, 15, 1.25, 0.62, f)
		end
		local body = dog + UP * 8
		draw:Card("Glow", {
			p = back(self, body + UP * 2, 10),
			w = 46 * size,
			h = 40 * size,
			c = hex("FF8410"),
			o = 0.3 * A * (1 - 0.5 * hush),
			add = true,
			order = -6,
		})
		local spots = {}
		for i, own in self.dogAt do
			spots[i] = frame.dog[own.joint] * (own.p * size)
		end
		local n = if hush > 0.5 then 2 else 5
		arcs(self, spots, body, if self.low then n // 3 else n, 3 * size, 9 * size, 0.13, AM, 0.9 * A, 0.55)
	end
	-- кольцо ветра
	if x > 0.05 and x < 2.2 then
		local d = x - 0.05
		local r = 74 * (1 - math.exp(-d * 1.15))
		local f = 1 - ramp(d, 0.7, 2)
		ground(self, "Shock", dog, r * 1.12, AM1, 0.85 * f, 0.42)
		ground(self, "Shock", dog, r * 0.86, AM, 0.35 * f, 0.38)
	end
	if frame.was < BOLT and t >= BOLT and t - frame.was < 0.5 then
		self.ring.CFrame = CFrame.new(self.feet + dog + UP * 1.4)
		self.ringDust:Emit(math.floor(40 * self.few))
	end
	-- дальние молнии за псом
	for i, far in { { 0.95, 34, 120 }, { 1.42, -30, 135 } } do
		local u = (x - far[1]) / 0.42
		if u > 0 and u < 1 and not (self.low and i == 2) then
			draw:Bolt({
				a = Vector3.new(far[2] * 0.8, 120, far[3]),
				b = Vector3.new(far[2], 0, far[3]),
				t = 0.051,
				w = 1.1,
				n = 5,
				seed = math.floor(u * 3) + i * 90,
				c = hex("DFF2FF"),
				halo = BL,
				o = 0.85 * (1 - u) * (if u < 0.3 or u > 0.45 then 1 else 0.3),
			})
		end
	end
	-- ветер бьёт в игрока
	local wind = ramp(t, 23.5, 23.75) * (1 - ramp(t, 24.65, 25.05))
	self.wind.Rate = 42 * wind * self.few
	if wind > 0 then
		local to = ((self.pl - dog) * FLAT).Unit
		self.windPlate.CFrame = upTo(self.feet + dog + to * 14 + UP * 5, to)
	end
end

-- ── сила игрока ─────────────────────────────────────────────────────────────────────────────────────────────────────
local function heroPower(self: any)
	local draw, t, w = self.draw, self.t, self.w
	local B, pl, mz = clamp(self.B), self.pl, self.mz
	local on, stay = B > 0.01, 1 - self.air
	self.heroPlate.CFrame = CFrame.new(self.feet + pl + UP * 0.4)
	self.heroEmbers.Rate = if on then 11 * B * self.few else 0
	self.heroRise.Rate = if on then 14 * B * stay * self.few else 0
	if not on then
		return
	end
	local y = t - WAKE
	local core = pl + UP * 2.6
	if stay > 0 then
		local r = 8.5 * (1 - math.exp(-y * 3.4))
		local f = stay * B
		ground(self, "Cracks", pl, r, BL, f * (0.85 + 0.15 * math.sin(w * 6)), 0.31)
		ground(self, "Cracks", pl, r, BL2, f * 0.45, 0.35)
		ground(self, "Glow", pl, 8, BL, f * 0.35, 0.27)
		stones(self, "h", pl, if self.low then 6 else 16, 2.2, 7, 6, 0.5, 0.7, f)
		-- лента закручивается от земли к Ловибуму
		local n = if self.low then 5 else 10
		for q = 0, if self.low then 1 else 2 do
			local points = {}
			for k = 0, n do
				local u = k / n
				local a = q / 3 * 6.283 + u * 5.2 - w * 5.5
				local r2 = lerp(3.6, 0.7, u ^ 0.8) * lerp(1.5, 1, B)
				points[k + 1] = Vector3.new(pl.X, 0.3, pl.Z):Lerp(mz, u)
					+ Vector3.new(math.cos(a) * r2, math.sin(u * 3.14) * 0.4, math.sin(a) * r2)
			end
			local function glow(o: number): (number) -> number
				return function(u)
					return o
						* f
						* math.min(1, u * 5)
						* (0.12 + 0.88 * (0.5 + 0.5 * math.sin(u * 7 - w * 9 + q * 2)) ^ 2)
				end
			end
			draw:Ribbon("Streak", points, function(u)
				return 0.8 + 1.1 * u
			end, BL, glow(0.6), true, 0.2)
			draw:Ribbon("Solid", points, function(u)
				return 0.14 + 0.18 * u
			end, BL2, glow(1), true, 0.3)
		end
		if y < 0.9 then
			ground(self, "Shock", pl, 1 + 22 * (1 - math.exp(-y * 3)), BL1, 0.8 * math.exp(-y * 2.6), 0.44)
		end
	end
	local spots = {}
	for i, own in self.heroAt do
		spots[i] = Hero.Where(self.hero, own.name) * own.p
	end
	arcs(self, spots, core, if self.low or self.hush > 0.5 then 1 else 3, 0.9, 3, 0.045, BL, 0.95 * B, 0.3)
	-- Ловибум светится; у самой камеры звезда не слепит
	local close = clamp(((mz - self.eye).Magnitude - 2.5) / 5)
	if t >= 24.7 and t < 26.19 then
		-- крупный план героя: сияние за Ловибумом, спереди — только блик на кристалле
		local up = ramp(t, 24.67, 25.52)
		local sw = 1 - 0.75 * ramp(t, 25.41, 25.49)
		local q = sw * close * (1 + 0.08 * math.sin(w * 21))
		draw:Card(
			"Aura",
			{ p = back(self, mz, 2.2), w = lerp(5, 9, up) * close, c = BL, o = 0.75 * B * sw, add = true, order = -1 }
		)
		draw:Card("Spark", {
			p = back(self, mz, 1.8),
			w = lerp(5, 13, up) * q,
			h = lerp(5, 10, up) * q,
			c = hex("7FE2FF"),
			o = 0.8 * B,
			add = true,
			roll = w * 0.5,
			order = -0.9,
		})
		local u = (y * 1.3) % 1
		draw:Card("Shock", {
			p = back(self, mz, 1.9),
			w = 2 + 7 * u,
			c = BL1,
			o = 0.6 * B * sw * close * (1 - u),
			add = true,
			order = -0.8,
		})
		draw:Card("Glint", {
			p = back(self, mz, -0.7),
			w = lerp(2.4, 4.6, up) * q,
			h = lerp(1.6, 3, up) * q,
			c = WHITE,
			o = 0.9 * B,
			add = true,
			roll = 0.5 - w * 0.4,
			order = 0.6,
		})
	else
		draw:Card("Aura", { p = back(self, mz, 0.6), w = 6 * B * close, c = BL, o = 0.8, add = true, order = -0.5 })
		draw:Card("Spark", {
			p = back(self, mz, -0.6),
			w = 4.5 * close * (0.6 + 0.5 * self.B),
			c = BL2,
			o = 0.75 * B * (1 - 0.5 * self.hush),
			add = true,
			roll = w * 0.5,
			order = 0.5,
		})
	end
end

-- ── глаза и кометы ──────────────────────────────────────────────────────────────────────────────────────────────────
local function gazes(self: any, frame: any)
	local E = self.E
	if E < 0.02 or not frame.seen then
		return
	end
	local head = frame.dog.Head
	local size = frame.pose.size
	local face = head:VectorToWorldSpace(Vector3.new(0, 0, 1))
	for _, side in { 1, -1 } do
		local p = head * (Vector3.new(side * 0.735, 1.05, 2.7) * S * size)
		local d = (self.eye - p).Unit
		local k = ramp(d:Dot(face), 0.05, 0.4) * E
		if k >= 0.02 then
			p += d * 1.2
			self.draw:Card("Aura", { p = p, w = 5.2 * size, c = AM, o = 0.75 * k, add = true, order = 0.6 })
			self.draw:Card(
				"Glint",
				{ p = p, w = 6.5 * size, h = 3.2 * size, c = AM1, o = 0.8 * k, add = true, order = 0.8 }
			)
		end
	end
end

local function comets(self: any, frame: any)
	local fly = self.fly
	if fly <= 0.01 then
		return
	end
	local draw, w = self.draw, self.w
	local function tail(
		from: Vector3,
		spots: { Vector3 },
		wide: number,
		dir: Vector3,
		len: number,
		thin: number,
		c: Color3,
		core: Color3,
		seed: number
	)
		local d = -dir
		local a = back(self, from - d * 0.12 * len * 1.25, wide * 0.4)
		for _, z in { 1, 0.5 } do
			draw:Ribbon(
				"Streak",
				{ a, a + d * len * 0.6, a + d * len * 1.25 },
				function(u)
					return wide * z * (1.15 - 0.75 * u) * 0.6
				end,
				c,
				function(u)
					return fly * 0.42 * (1 - u)
				end,
				true,
				-5
			)
		end
		local rng = Random.new(seed)
		for q, p in spots do
			local l, ph = len * (0.5 + 0.7 * rng:NextNumber()), rng:NextNumber() * 6
			local points = {}
			for k = 0, 3 do
				local u = k / 3
				points[k + 1] = p
					+ d * u * l
					+ Vector3.new(math.sin(u * 5 - w * 22 + ph), math.cos(u * 4 - w * 19 + ph), 0) * u * thin * 0.35
			end
			draw:Ribbon(
				"Streak",
				points,
				function(u)
					return thin * (1 - u) * 0.8
				end,
				c,
				function(u)
					return fly * 0.5 * (1 - u)
				end,
				true,
				0.1
			)
			if q % 2 == 0 then
				draw:Ribbon(
					"Solid",
					points,
					function(u)
						return thin * 0.16 * (1 - u)
					end,
					core,
					function(u)
						return fly * 0.8 * (1 - u)
					end,
					true,
					0.2
				)
			end
		end
	end
	local dogs, mine = {}, {}
	local step = if self.low then 4 else 2
	for i = 1, #self.dogAt, step do
		local own = self.dogAt[i]
		table.insert(dogs, frame.dog[own.joint] * own.p)
	end
	for i = 1, #self.heroAt, if self.low then 4 else 3 do
		local own = self.heroAt[i]
		table.insert(mine, Hero.Where(self.hero, own.name) * own.p)
	end
	tail(self.dog + UP * 9, dogs, 30, self.goDog, 26, 3.4, hex("FF8410"), AM2, 3)
	tail(self.pl + UP * 3, mine, 9, self.goHero, 17, 1.5, BL, BL2, 4)
end

-- ── столкновение ────────────────────────────────────────────────────────────────────────────────────────────────────
local function duel(self: any)
	local draw, t, w = self.draw, self.t, self.w
	if t < CLASH or t >= INK[1] then
		return
	end
	local C, mouth, mz, near = self.C, self.mouth, self.mz, self.near
	local y = t - CLASH
	local hush = ramp(t, 29.36, 29.67)
	local f = 1 - hush
	local axis = (mouth - mz).Unit
	local deep = lerp(3.5, -1.5, ramp(near, 0.45, 0.8)) -- нос вплотную — блеск уходит за морду
	local function flow(a: Vector3, b: Vector3, amp: number, wide: number, c: Color3, core: Color3, speed: number)
		local n, m = if self.low then 2 else 3, if self.low then 4 else 5
		for q = 0, n - 1 do
			local points = {}
			for k = 0, m do
				local u = k / m
				local h = math.sin(math.pi * u ^ 0.8) * amp
				local e = u * 6 - w * speed + q / n * 6.283
				points[k + 1] = a:Lerp(b, u)
					+ Vector3.new(math.cos(e) * h, math.sin(e) * h, math.sin(e * 0.7) * h * 0.3)
			end
			draw:Ribbon("Streak", points, function(u)
				return wide * 0.8 * (1 + 0.3 * math.sin(u * 9 - w * 26 + q))
			end, c, flatOf(0.42 * f), true, 0.3)
			draw:Ribbon("Solid", points, flatOf(wide * 0.14), core, flatOf(0.75 * f), true, 0.4)
		end
	end
	if f > 0.02 then
		flow(mouth, C, 1.7 * near, 3.6 * near, hex("FF6A00"), AM, 17)
		flow(mz, C, near, 2.6 * near, hex("0A6CFF"), hex("4CC4FF"), -21)
		-- центр: белое ядро, половины своего цвета, звезда
		local pulse = 1 + 0.1 * math.sin(w * 31)
		local k = math.exp(-y / 0.18)
		local function heart(p: Vector3, size: number, c: Color3, o: number)
			draw:Card("Glow", { p = back(self, p, deep), w = size, c = c, o = o * f, add = true, order = 0.8 })
		end
		heart(C + axis * 1.8 * near, 9 * near + 12 * k, hex("FF7208"), 0.6)
		heart(C - axis * 1.8 * near, 9 * near + 12 * k, hex("0A78FF"), 0.6)
		heart(C, 2.4 * pulse * near + 5 * k, WHITE, 0.8)
		draw:Card("Spark", {
			p = back(self, C, deep),
			w = 17 * pulse * near + 18 * k,
			h = 12 * pulse * near + 12 * k,
			c = hex("FFFBE8"),
			o = 0.85 * f,
			add = true,
			roll = 0.2 * math.sin(w * 3),
			order = 1,
		})
		-- разряды: в сторону пса — янтарь, в сторону игрока — голубые
		for q = 0, if self.low then 3 else 7 do
			local rng = Random.new(math.floor(w * 8 + q * 0.31) * 37 + q * 91 + 5)
			local side = if q % 2 == 1 then 1 else -1
			local d = (rng:NextUnitVector() + axis * side * 0.7).Unit
			local e = C + d * (5 + 8 * rng:NextNumber())
			spark(self, C, e, rng, 0.3, 2, 0.2, if side > 0 then AM else BL, f)
		end
		-- кольца ветра поперёк потока
		for q = 0, 2 do
			local u = y * 0.95 + q / 3
			if q == 0 or u >= 1 then
				u %= 1
				draw:Card("Shock", {
					p = C,
					w = 4 + u * 14,
					n = axis,
					c = if q % 2 == 1 then BL1 else AM1,
					o = (1 - u) * 0.45 * f,
					add = true,
					order = 0.4,
				})
			end
		end
	end
	-- тишина: звёздочка между носом и Ловибумом, тонкие разряды, искры навстречу
	local rate = if hush > 0.05 then 16 * hush * self.few else 0
	for i, emitter in self.meet do
		emitter.Rate = rate
		if rate > 0 then
			local s = if i == 1 then 1 else -1
			local rng = Random.new(math.floor(self.now * 60) + i)
			local m = mz:Lerp(mouth, 0.4) + axis * s * (2 + 9 * rng:NextNumber())
			local p = m + Vector3.new((rng:NextNumber() - 0.7) * 11, (rng:NextNumber() - 0.45) * 13, 0)
			emitter.Parent.CFrame = upTo(p, -axis * s)
		end
	end
	if hush > 0 then
		local m = mz:Lerp(mouth, 0.4)
		draw:Card("Glint", {
			p = back(self, m, -2.5),
			w = 5.5 * (0.8 + 0.2 * math.sin(w * 23)),
			c = hex("FFF6E0"),
			o = 0.8 * hush,
			add = true,
			roll = w * 0.25,
			order = 1,
		})
		for q = 0, if self.low then 0 else 2 do
			local rng = Random.new(math.floor(w * 7 + q * 0.4) * 19 + q * 71)
			local s = if q % 2 == 1 then 1 else -1
			local e = m
				+ Vector3.new(-1 - rng:NextNumber(), 2.6 * (rng:NextNumber() - 0.5), 0)
				+ axis * s * (1.5 + 2 * rng:NextNumber())
			spark(self, back(self, m, -1), e, rng, 0.25, 2, 0.05, if s > 0 then AM else BL, hush)
		end
	end
	if y < 1.4 then
		local e, g = 1 - math.exp(-y * 3), 1 - ramp(y, 0.5, 1.4)
		draw:Card("Shock", { p = C, w = 6 + 20 * e, n = axis, c = WHITE, o = 0.7 * g, add = true, order = 0.6 })
		ground(self, "Shock", C, 4 + 46 * e, AM2, 0.7 * g, 0.46)
	end
	-- земля под ними: провал и трещины двух цветов
	local k = 1 - math.exp(-y * 4)
	draw:Card("Glow", { p = PIT + UP * 0.25, w = 40 * k, n = UP, c = hex("02060A"), o = 0.9 })
	local calm = 0.8 * (1 - 0.4 * hush)
	ground(self, "Cracks", PIT + Vector3.new(0, 0, 5), 30 * k, AM, calm, 0.3)
	ground(self, "Cracks", PIT - Vector3.new(0, 0, 5), 26 * k, BL, calm, 0.33, 2)
end

-- Глыбы парят вокруг столкновения; в комиксе — чёрными силуэтами и реже, на поимке разлетаются.
local function rocks(self: any)
	local t = self.t
	if t < CLASH or t > DROP[2] then
		return
	end
	local y = if t >= 30.6 then 2.8 else t - CLASH
	local late = math.max(0, t - DROP[1])
	local blow = 1 + 1.6 * (1 - math.exp(-late * 3))
	local gone = 1 - ramp(t, DROP[1] + 0.35, DROP[2])
	local far = (self.look - self.eye).Magnitude
	local sway = (t - CLASH) * 0.2
	for i, own in self.rocks do
		if not self.ink or i % 3 == 0 then
			local a = own.a + sway * own.spin
			local r = own.r * blow
			local k = 1 - math.exp(-math.max(0, y - own.wait) * (if own.large then 1.5 else 2.4))
			local h = own.h * k + math.sin((y + sway) * 1.3 + i) * 0.5 - 1 - 30 * late * late
			local p = PIT + Vector3.new(math.cos(a) * r, h, math.sin(a) * r)
			-- только позади бойцов
			local size = own.z
				* clamp(k * 3)
				* gone
				* sm(((p - self.eye).Magnitude - far + lerp(5, -3, ramp(t, FREE, FREE + 0.5))) / 4)
			if size > 0.1 then
				self.draw:Cube(
					own.key,
					CFrame.new(p) * CFrame.Angles((y + sway) * own.t1, own.t2 + (y + sway) * 0.2, own.t2),
					Vector3.one * size,
					if self.ink then self.inkRock else self.tones[own.tone]
				)
			end
		end
	end
end

function BossFightPower.Step(self: any, frame: any)
	local t = frame.t
	local final = frame.final
	local power = if final then final.power elseif t >= RAGE then Clip.Fx("Power", t) else nil
	if not power then
		if self.live then
			self.live = false
			self:Quiet()
		end
		if t >= CLASH and t <= DROP[2] then
			self.t, self.eye, self.look, self.ink = t, frame.cam.Position, frame.pose.look, false
			rocks(self)
		end
		return
	end
	self.live = true
	self.t, self.w, self.now = t, frame.clock, frame.now
	self.eye, self.look = frame.cam.Position, frame.pose.look
	self.A, self.B, self.E, self.near = power.dog, power.player, power.eyes, math.max(0.2, power.near)
	self.C, self.mouth = Vector3.new(power.cx, power.cy, power.cz), Vector3.new(power.mx, power.my, power.mz)
	self.mz = (frame.ball * CFrame.new(0, 1.5 * frame.pose.ballScale, 0)).Position
	self.dog = frame.dog.Torso.Position - UP * self.stand
	self.pl = frame.pose.hips.Position - UP * self.hipsUp
	self.ink = frame.ink > 0
	self.inkRock = if frame.ink == 2 then hex("0A0F2A") else hex("3A4066")
	self.air = ramp(t, 26.9, 27.2)
	self.hush = ramp(t, 29.4, 29.62)
	self.fly = ramp(t, 26.9, 27.18) * (1 - ramp(t, 27.8, 28.15))
	-- куда летят: языки огня ложатся назад
	local at = math.min(t, CLASH - 0.12)
	local a, b = Clip.Pose(at - 0.03), Clip.Pose(at + 0.03)
	local function go(p: Vector3, q: Vector3): Vector3
		local v = q - p
		return if v.Magnitude > 0.01 then v.Unit else UP
	end
	self.goDog = go(a.torso.Position, b.torso.Position)
	self.goHero = go(a.hips.Position, b.hips.Position)
	self.leanDog = UP:Lerp(-self.goDog, 0.88 * self.fly).Unit
	self.leanHero = UP:Lerp(-self.goHero, 0.88 * self.fly).Unit
	if self.ink then
		if not self.quiet then
			self:Quiet()
		end
		rocks(self)
		return
	end
	self.quiet = false
	duel(self)
	fires(self, frame)
	dogPower(self, frame)
	heroPower(self)
	gazes(self, frame)
	comets(self, frame)
	rocks(self)
	local dust = if t >= CLASH and t < 30.62 then 6.5 * self.few else 0
	for _, emitter in self.columns do
		emitter.Rate = dust
	end
end

-- Сила погасла или начался комикс: частиц не осталось.
function BossFightPower.Quiet(self: any)
	self.quiet = true
	for _, own in self.flames do
		own.emitter.Rate = 0
		own.emitter:Clear()
	end
	local rest = { self.dogEmbers, self.dogRise, self.heroEmbers, self.heroRise, self.wind, self.ringDust }
	for _, list in { rest, self.columns, self.meet, { self.steam[1].emitter, self.steam[2].emitter } } do
		for _, emitter in list do
			emitter.Rate = 0
			emitter:Clear()
		end
	end
end

return BossFightPower
