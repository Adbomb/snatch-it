--!strict
-- Запасы рисунка боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, 3.1): каждый кадр эффекты заново кладут карточки, ленты и
-- кубики, лишнее прячется. Детали создаются один раз, в New; в бою ничего не создаётся.
--   Card — картинка: Beam из одного отрезка (лицом к камере или лёжа); Ribbon — цепочка таких же; Bolt — молния из лент;
--   Cube — деталь из пупырышков;
--   Emitter — частицы на своей точке, идут по часам мира (Speed).
-- Точки — в осях сцены (от ступней игрока при старте), все Attachment — на одной невидимой детали. Картинка на Beam: верх — у
-- Attachment0; без FaceCamera ширина идёт по оси Y точки (docs/memory/BUGS.md).
-- Зависит от Config/BossFightFx, Config/BossFightBody (перекраски пса), Config/ZoneAtmosphere (ночное небо).

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local Body = require(Config:WaitForChild("BossFightBody"))
local Fx = require(Config:WaitForChild("BossFightFx"))
local ZoneAtmosphere = require(Config:WaitForChild("ZoneAtmosphere"))

local BossFightDraw = {}
BossFightDraw.__index = BossFightDraw

local HIDDEN = CFrame.new(0, -300, 0)
local STEPS = 40 -- ступеней прозрачности: готовые NumberSequence

export type CardSpec = {
	p: Vector3, -- центр
	w: number, -- ширина, стадов
	h: number?, -- высота (нет — как ширина)
	c: Color3?,
	o: number?, -- непрозрачность
	add: boolean?, -- сложение света
	roll: number?, -- поворот в своей плоскости, рад
	n: Vector3?, -- нормаль: лежит на земле или стоит поперёк; нет — лицом к камере
	order: number?, -- ZOffset: больше — ближе к камере
}

type Link = {
	beam: Beam,
	a: Attachment,
	b: Attachment,
	on: boolean,
	face: boolean,
	w0: number,
	w1: number,
	o0: number,
	o1: number,
	c: Color3?,
	add: boolean?,
	z: number,
}
type Cube = { part: BasePart, size: Vector3, color: Color3?, key: any, used: boolean }

export type Draw = typeof(setmetatable(
	{} :: {
		carrier: Part,
		origin: CFrame,
		eye: Vector3, -- камера в осях сцены
		fov: number,
		low: boolean,
		cam: CFrame,
		links: { [string]: { Link } },
		used: { [string]: number },
		cubes: { Cube },
		free: { Cube },
		slots: { [any]: Cube },
		parts: { BasePart },
		frames: { CFrame },
		emitters: { ParticleEmitter },
		speed: number,
		gain: number,
		missed: number, -- чего не хватило запаса (для замера)
	},
	BossFightDraw
))

local colors: { [Color3]: ColorSequence } = {}
local function colorOf(c: Color3): ColorSequence
	local seq = colors[c]
	if not seq then
		seq = ColorSequence.new(c)
		colors[c] = seq
	end
	return seq
end

local fades: { [number]: NumberSequence } = {}
local function fadeOf(a: number, b: number): NumberSequence
	local key = a * 1000 + b
	local seq = fades[key]
	if not seq then
		seq = NumberSequence.new(1 - a / STEPS, 1 - b / STEPS)
		fades[key] = seq
	end
	return seq
end

-- Цвет по записи "RRGGBB" — каждый создаётся один раз.
local hexes: { [string]: Color3 } = {}
function BossFightDraw.Hex(hex: string): Color3
	local c = hexes[hex]
	if not c then
		c = Color3.fromHex(hex)
		hexes[hex] = c
	end
	return c
end

local WHITE = Color3.new(1, 1, 1)
local UP = Vector3.new(0, 1, 0)

function BossFightDraw.Has(name: string): boolean
	local id = Fx.Textures[name]
	return type(id) == "string" and id ~= ""
end

-- Загрузить картинки заранее: незагруженная картинка на Beam — сплошной цветной прямоугольник.
function BossFightDraw.Preload()
	local list: { any } = {}
	for _, id in Fx.Textures do
		if id ~= "" then
			table.insert(list, id)
		end
	end
	for _, comic in Body.Comic do
		for _, id in comic do
			if id ~= "" then
				table.insert(list, id)
			end
		end
	end
	for _, id in ZoneAtmosphere.NightSky do
		table.insert(list, id)
	end
	ContentProvider:PreloadAsync(list)
end

function BossFightDraw.New(folder: Instance, feet: Vector3, low: boolean): Draw
	local carrier = Instance.new("Part")
	carrier.Name = "BossFightDraw"
	carrier.Size = Vector3.one * 0.05
	carrier.Transparency = 1
	carrier.Anchored = true
	carrier.CanCollide = false
	carrier.CanQuery = false
	carrier.CanTouch = false
	carrier.CastShadow = false
	carrier.CFrame = CFrame.new(feet)
	local links: { [string]: { Link } } = {}
	local pool: { [string]: number } = if low then Fx.Pool.CardsLow else Fx.Pool.Cards
	for name, count in pool do
		local list: { Link } = {}
		-- «Solid» — лента без картинки: сердцевины молний и лучей
		if name == "Solid" or BossFightDraw.Has(name) then
			for _ = 1, count do
				local a, b = Instance.new("Attachment"), Instance.new("Attachment")
				a.Parent, b.Parent = carrier, carrier
				local beam = Instance.new("Beam")
				beam.Texture = Fx.Textures[name] or ""
				beam.TextureMode = Enum.TextureMode.Stretch
				beam.TextureLength = 1
				beam.TextureSpeed = 0
				beam.Segments = 1
				beam.CurveSize0, beam.CurveSize1 = 0, 0
				beam.LightInfluence = 0
				beam.LightEmission = 1
				beam.Brightness = Fx.Pool.Gain
				beam.FaceCamera = true
				beam.Attachment0, beam.Attachment1 = a, b
				beam.Enabled = false
				beam.Parent = carrier
				table.insert(list, {
					beam = beam,
					a = a,
					b = b,
					on = false,
					face = true,
					w0 = -1,
					w1 = -1,
					o0 = -1,
					o1 = -1,
					c = nil,
					add = true,
					z = 0,
				})
			end
		end
		links[name] = list
	end
	local cubes: { Cube } = {}
	for _ = 1, if low then Fx.Pool.CubesLow else Fx.Pool.Cubes do
		local part = Instance.new("Part")
		part.Name = "Chunk"
		part.Material = Enum.Material.Plastic
		part.MaterialVariant = "LegoSquares"
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.CastShadow = false
		part.CFrame = HIDDEN
		part.Parent = folder
		table.insert(cubes, { part = part, size = part.Size, color = nil, key = nil, used = false })
	end
	carrier.Parent = folder
	return setmetatable({
		carrier = carrier,
		origin = CFrame.new(feet),
		eye = Vector3.zero,
		fov = 60,
		low = low,
		cam = CFrame.identity,
		links = links,
		used = {},
		cubes = cubes,
		free = table.clone(cubes),
		slots = {},
		parts = {},
		frames = {},
		emitters = {},
		speed = 1,
		gain = 1,
		missed = 0,
	}, BossFightDraw)
end

-- Начало кадра: cam — камера в осях сцены, speed — скорость часов мира (частицы).
function BossFightDraw.Start(self: Draw, cam: CFrame, speed: number, fov: number?)
	self.cam, self.eye = cam, cam.Position
	self.fov = fov or 60
	table.clear(self.used)
	for _, cube in self.cubes do
		cube.used = false
	end
	speed = math.clamp(speed, 0, 1)
	if speed ~= self.speed then
		self.speed = speed
		for _, emitter in self.emitters do
			emitter.TimeScale = speed
		end
	end
end

local function put(
	self: Draw,
	tex: string,
	from: CFrame,
	to: CFrame,
	face: boolean,
	w0: number,
	w1: number,
	o0: number,
	o1: number,
	c: Color3,
	add: boolean,
	z: number
)
	local list = self.links[tex]
	if not list or #list == 0 then
		return
	end
	local a, b = math.round(math.clamp(o0, 0, 1) * STEPS), math.round(math.clamp(o1, 0, 1) * STEPS)
	if a <= 0 and b <= 0 then
		return
	end
	local n = (self.used[tex] or 0) + 1
	local link = list[n]
	if not link then
		self.missed += 1
		return
	end
	self.used[tex] = n
	local beam = link.beam
	link.a.CFrame, link.b.CFrame = from, to
	if link.w0 ~= w0 then
		link.w0 = w0
		beam.Width0 = w0
	end
	if link.w1 ~= w1 then
		link.w1 = w1
		beam.Width1 = w1
	end
	if link.o0 ~= a or link.o1 ~= b then
		link.o0, link.o1 = a, b
		beam.Transparency = fadeOf(a, b)
	end
	if link.c ~= c then
		link.c = c
		beam.Color = colorOf(c)
	end
	if link.add ~= add then
		link.add = add
		beam.LightEmission = if add then 1 else 0
	end
	if link.face ~= face then
		link.face = face
		beam.FaceCamera = face
	end
	if link.z ~= z then
		link.z = z
		beam.ZOffset = z
	end
	if not link.on then
		link.on = true
		beam.Enabled = true
	end
end

-- Картинка tex (имя Fx.Textures).
function BossFightDraw.Card(self: Draw, tex: string, card: CardSpec)
	local o = card.o or 1
	if o <= 0.01 or card.w <= 0.01 then
		return
	end
	local h = card.h or card.w
	local roll = card.roll or 0
	local n = card.n
	local right, up
	if n then
		-- лежит: вправо и вверх картинки — в плоскости с нормалью n
		local side = if math.abs(n.Y) > 0.99 then Vector3.new(1, 0, 0) else UP:Cross(n).Unit
		local top = n:Cross(side).Unit
		right = side * math.cos(roll) + top * math.sin(roll)
		up = top * math.cos(roll) - side * math.sin(roll)
	else
		right = self.cam.RightVector
		up = self.cam.UpVector * math.cos(roll) - right * math.sin(roll)
	end
	local half = up * h / 2
	-- ось X точки — вдоль луча (сверху вниз), Y — по ширине
	local turn = CFrame.fromMatrix(Vector3.zero, -up, right)
	put(
		self,
		tex,
		turn + card.p + half,
		turn + card.p - half,
		n == nil,
		card.w,
		card.w,
		o,
		o,
		card.c or WHITE,
		card.add == true,
		card.order or 0
	)
end

-- Лента по точкам: ширина w(u) и непрозрачность o(u) — от доли пути 0…1. Мягкая лента «Streak» светлеет к концам картинки —
-- звенья заходят друг на друга, а ширина больше: в картинке яркая только середина.
local OVERLAP, SOFT = 0.24, 1.8
function BossFightDraw.Ribbon(
	self: Draw,
	tex: string,
	points: { Vector3 },
	w: (number) -> number,
	c: Color3,
	o: (number) -> number,
	add: boolean?,
	order: number?
)
	local n = #points - 1
	for i = 1, n do
		local a, b = points[i], points[i + 1]
		if (b - a).Magnitude > 0.01 then
			local u0, u1 = (i - 1) / n, i / n
			local w0, w1 = w(u0), w(u1)
			if tex == "Streak" then
				local more = (b - a) * OVERLAP
				a -= more
				b += more
				w0 *= SOFT
				w1 *= SOFT
			end
			put(self, tex, CFrame.new(a), CFrame.new(b), true, w0, w1, o(u0), o(u1), c, add ~= false, order or 0)
		end
	end
end

-- Ломаная от a до b: середина каждого отрезка уходит вбок, на каждом шаге вдвое слабее; steps — сколько раз делить.
function BossFightDraw.Jag(a: Vector3, b: Vector3, rng: Random, amp: number, steps: number): { Vector3 }
	local points = { a, b }
	local z = (b - a).Magnitude * amp
	for _ = 1, steps do
		local out = { points[1] }
		for i = 2, #points do
			local mid = points[i - 1]:Lerp(points[i], 0.42 + rng:NextNumber() * 0.16)
				+ Vector3.new(
					(rng:NextNumber() - 0.5) * z,
					(rng:NextNumber() - 0.5) * z * 0.5,
					(rng:NextNumber() - 0.5) * z
				)
			table.insert(out, mid)
			table.insert(out, points[i])
		end
		points = out
		z *= 0.55
	end
	return points
end

export type BoltSpec = {
	a: Vector3,
	b: Vector3,
	t: number, -- секунды показа от удара
	w: number?, -- толщина: 1 — тонкая линия на экране при любой дали
	n: number, -- ветвей
	life: number?,
	seed: number,
	c: Color3?,
	halo: Color3?,
	o: number?,
	amp: number?,
}

-- Молния a → b: прорастает за 0,05 с, форма меняется на 0,10 и 0,23 с, с 0,38 с только гаснет.
function BossFightDraw.Bolt(self: Draw, spec: BoltSpec)
	local t, life = spec.t, spec.life or 0.75
	if t < 0 or t > life then
		return
	end
	local shape = if t < 0.1 then 0 elseif t < 0.23 then 1 elseif t < 0.38 then 2 else 3
	local from = ({ 0, 0.1, 0.23, 0.38 })[shape + 1]
	local k = (
		if shape < 3
			then 1 - 0.45 * math.clamp((t - from) / 0.1, 0, 1)
			else 0.42 * (1 - (t - from) / (life - from)) ^ 1.5
	) * (spec.o or 1)
	local a, b = spec.a, spec.b
	local len, amp = (b - a).Magnitude, spec.amp or 0.2
	local halo, core = spec.halo or BossFightDraw.Hex("4A8DFF"), spec.c or BossFightDraw.Hex("F4F9FF")
	-- крупный изгиб общий для всех форм, мелкий — свой
	local bend = Random.new(spec.seed * 31 + 11)
	local rng = Random.new(spec.seed * 17 + math.min(shape, 2) * 5 + 3)
	local function knee(u: number): Vector3
		return a:Lerp(b, u)
			+ Vector3.new((bend:NextNumber() - 0.5) * len * amp * 1.5, 0, (bend:NextNumber() - 0.5) * len * amp)
	end
	local knees = { a, knee(0.36), knee(0.7), b }
	local trunk = { a }
	for i = 1, 3 do
		local part = BossFightDraw.Jag(knees[i], knees[i + 1], rng, amp * 1.1, if self.low then 1 else 2)
		for j = 2, #part do
			table.insert(trunk, part[j])
		end
	end
	local whole = #trunk
	for _ = math.ceil(whole * math.clamp(t / 0.05 + 0.15, 0, 1)) + 1, whole do
		if #trunk > 2 then
			table.remove(trunk)
		end
	end
	local half = math.tan(math.rad(self.fov / 2)) / 270 * (spec.w or 1)
	local function line(points: { Vector3 }, z: number, al: number, wide: boolean)
		local px = (points[1]:Lerp(points[#points], 0.5) - self.eye).Magnitude * half
		local taper = if z < 1 then 0.85 else 0.25
		if wide then
			self:Ribbon(
				"Streak",
				points,
				function(u)
					return 34 * z * px * (1 - taper * u)
				end,
				halo,
				function()
					return 0.24 * al * k
				end
			)
		end
		self:Ribbon(
			"Streak",
			points,
			function(u)
				return 11 * z * px * (1 - taper * u)
			end,
			halo,
			function()
				return 0.7 * al * k
			end,
			true,
			0.1
		)
		self:Ribbon(
			"Solid",
			points,
			function(u)
				return math.max(1.6, 5 * z * (1 - taper * u)) * px * (if shape < 3 then 1 else 0.6)
			end,
			core,
			function(u)
				return al * k * (if z < 1 then 1.15 - u else 1)
			end,
			true,
			0.2
		)
	end
	line(trunk, 1, 1, not self.low)
	local dir = (b - a).Unit
	local count = if self.low then math.min(3, spec.n) else math.min(7, spec.n)
	for q = 0, count - 1 do
		local u = 0.1 + 0.75 * (q + rng:NextNumber()) / count
		local at = trunk[math.floor(u * whole) + 1]
		local sign = if (q + spec.seed) % 2 == 1 then 1 else -1
		local turn = (0.45 + rng:NextNumber() * 0.6) * sign
		local out = Vector3.new(
			dir.X * math.cos(turn) - dir.Y * math.sin(turn),
			dir.X * math.sin(turn) + dir.Y * math.cos(turn),
			dir.Z + (rng:NextNumber() - 0.5) * 0.7
		).Unit
		local l = len * (0.13 + rng:NextNumber() * 0.2) * (1.15 - u)
		if at then
			line(BossFightDraw.Jag(at, at + out * l, rng, 0.24, 2), 0.55, 0.9, false)
		end
	end
end

-- Прямая лента от a до b одной ширины.
function BossFightDraw.Line(
	self: Draw,
	tex: string,
	a: Vector3,
	b: Vector3,
	w: number,
	c: Color3,
	o: number,
	add: boolean?,
	order: number?
)
	if o > 0.01 and (b - a).Magnitude > 0.01 then
		put(self, tex, CFrame.new(a), CFrame.new(b), true, w, w, o, o, c, add ~= false, order or 0)
	end
end

-- Кубик key (место в запасе держится, пока его кладут каждый кадр): cf — в осях сцены.
local SHADOW = 4 -- кубики мельче тени не бросают: каждая тень — ещё вызов отрисовки
function BossFightDraw.Cube(self: Draw, key: any, cf: CFrame, size: Vector3, color: Color3)
	local cube = self.slots[key]
	if not cube then
		cube = table.remove(self.free)
		if not cube then
			self.missed += 1
			return
		end
		cube.key = key
		self.slots[key] = cube
	end
	cube.used = true
	local part = cube.part
	if (cube.size - size).Magnitude > 0.03 then
		cube.size = size
		part.Size = size
		part.CastShadow = size.Magnitude > SHADOW
	end
	if cube.color ~= color then
		cube.color = color
		part.Color = color
	end
	table.insert(self.parts, part)
	table.insert(self.frames, self.origin * cf)
end

-- Конец кадра: лишнее спрятать, кубики переставить.
function BossFightDraw.Finish(self: Draw)
	for name, list in self.links do
		for i = (self.used[name] or 0) + 1, #list do
			local link = list[i]
			if not link.on then
				break -- дальше уже спрятаны
			end
			link.on = false
			link.beam.Enabled = false
		end
	end
	for key, cube in self.slots do
		if not cube.used then
			self.slots[key] = nil
			table.insert(self.free, cube)
			table.insert(self.parts, cube.part)
			table.insert(self.frames, HIDDEN)
		end
	end
	if #self.parts > 0 then
		workspace:BulkMoveTo(self.parts, self.frames, Enum.BulkMoveMode.FireCFrameChanged)
		table.clear(self.parts)
		table.clear(self.frames)
	end
end

-- Частицы: свойства ParticleEmitter таблицей (Texture — имя Fx.Textures). Точку ставят через Attachment родителя.
function BossFightDraw.Emitter(self: Draw, tex: string, props: { [string]: any }, parent: Instance?): ParticleEmitter
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = Fx.Textures[tex] or ""
	emitter.Enabled = false
	emitter.LightInfluence = 0
	emitter.TimeScale = self.speed
	for key, value in props do
		(emitter :: any)[key] = value
	end
	local holder = parent
	if not holder then
		local at = Instance.new("Attachment")
		at.Parent = self.carrier
		holder = at
	end
	emitter.Parent = holder
	table.insert(self.emitters, emitter)
	return emitter
end

-- Выбросить count частиц из точки cf (оси сцены).
function BossFightDraw.Burst(_self: Draw, emitter: ParticleEmitter, cf: CFrame, count: number)
	if count >= 1 then
		(emitter.Parent :: Attachment).CFrame = cf
		emitter:Emit(math.floor(count))
	end
end

function BossFightDraw.Count(self: Draw): (number, number)
	local links, cubes = 0, 0
	for _, n in self.used do
		links += n
	end
	for _ in self.slots do
		cubes += 1
	end
	return links, cubes
end

return BossFightDraw
