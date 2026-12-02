--!strict
-- Жест в такте перед раскрытием (D79, владелец 2026-12-02): монстр не замирает — поворачивает голову к камере и делает
-- свой фирменный жест из концепта: Верблюжонок — крышка фляги откидывается, из горлышка брызги; Скорпион — хвост
-- наклоняет лейку, три струйки дугой на свой цветок; Автомат — лоток-челюсть выплёвывает батончик. Без своего жеста —
-- короткий подскок. Длина такта — Beat ступени, жест её не удлиняет: выброс летит и после такта (шаги — в списке fx
-- режиссёра, живут при смене сцены; детали — в папке показа, её убирает конец показа).
-- Добавка к позе поверх CaptureFx.Joints:Pose (Motor6D.Transform): голова — поворот вокруг вертикали мира, жест —
-- вокруг оси «вправо» модели (оси переводятся в оси сустава). Брызги и батончик — Plastic (гэг-эффекты в модель не
-- идут, MONSTER_PIPELINE §4). Числа: Config/Throw Show.Scene.Gesture (доли такта), Config/CaptureVfx.Gag (вид).
-- Зависит от Config/GameConfig, Config/CaptureVfx, Config/CreatureRigs.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local VfxConfig = require(Config:WaitForChild("CaptureVfx")) :: any
local CreatureRigs = require(Config:WaitForChild("CreatureRigs")) :: any

local G = (GameConfig.Throw :: any).Show.Scene.Gesture
local GAGS = VfxConfig.Gag

local CaptureGesture = {}

export type Gesture = {
	Step: (self: Gesture, dt: number) -> (number, number),
	Apply: (self: Gesture, camera: Vector3, weight: number?) -> (),
	kind: string,
}

local function smooth(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * (3 - 2 * x)
end

local function ghost(part: BasePart, color: Color3, size: Vector3, shape: Enum.PartType?)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.Plastic
	part.Color = color
	part.Size = size
	if shape then
		part.Shape = shape
	end
end

local function flat(v: Vector3): Vector3
	local f = Vector3.new(v.X, 0, v.Z)
	return if f.Magnitude > 1e-3 then f.Unit else Vector3.new(0, 0, -1)
end

-- Пол под точкой: на плите — её верх, за краем — земля (выброс летит дальше плиты).
export type Floor = { y: number, ground: number, center: Vector3, radius: number }
local function floorAt(floor: Floor, at: Vector3): number
	local d = Vector3.new(at.X - floor.center.X, 0, at.Z - floor.center.Z)
	return if d.Magnitude <= floor.radius then floor.y else floor.ground
end

-- Угол вокруг вертикали от направления a к направлению b (радианы, со знаком; поворот CFrame.fromAxisAngle(Y, угол)
-- переводит a в b).
local function yawBetween(a: Vector3, b: Vector3): number
	local x, y = flat(a), flat(b)
	return math.atan2(x:Cross(y).Y, x:Dot(y))
end

-- Головы скелета: части с ролью head… (у трёхголовых — все), не вложенные в другую голову.
local function heads(rig: any): { string }
	local out: { string } = {}
	if not rig or not rig.Parts then
		return out
	end
	local function isHead(name: string?): boolean
		local spec = name and rig.Parts[name]
		return spec ~= nil and type(spec.role) == "string" and string.sub(spec.role, 1, 4) == "head"
	end
	for _, name in rig.Order or {} do
		if isHead(name) and not isHead(rig.Parts[name].parent) then
			table.insert(out, name)
		end
	end
	return out
end

-- Добавить к суставу поворот вокруг оси мира axis на angle радиан (и сдвиг вдоль мира на shift стад).
local function overlay(motor: Motor6D?, axis: Vector3, angle: number, shift: Vector3?)
	if not motor or not motor.Part0 then
		return
	end
	local frame = (motor.Part0 :: BasePart).CFrame * motor.C0 * motor.Transform
	local local_ = frame:VectorToObjectSpace(axis)
	local move = if shift then CFrame.new(frame:VectorToObjectSpace(shift)) else CFrame.identity
	motor.Transform = motor.Transform * move * CFrame.fromAxisAngle(local_, angle)
end

-- ── выброс ──────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Брызги из горлышка фляги: капли вверх и в стороны, падают на плиту и тают.
local function splash(folder: Instance, at: Vector3, toCamera: Vector3, scale: number, floor: Floor, g: any)
	local rng = Random.new()
	local drops = {}
	for i = 1, g.Drops do
		local p = Instance.new("Part")
		p.Name = "Splash"
		local d = g.Size * scale * rng:NextNumber(0.7, 1.1)
		ghost(p, if i % 3 == 0 then g.Shine else g.Water, Vector3.new(d, d, d), Enum.PartType.Ball)
		p.CFrame = CFrame.new(at)
		p.Parent = folder
		local yaw = rng:NextNumber(0, math.pi * 2)
		local side = Vector3.new(math.cos(yaw), 0, math.sin(yaw)) * g.Spread * rng:NextNumber(0.3, 1)
		local vel = (side + toCamera * g.Spread * 0.3 + Vector3.new(0, g.Up * rng:NextNumber(0.75, 1.2), 0)) * scale
		table.insert(drops, { part = p, pos = at, vel = vel, half = d / 2, landed = false })
	end
	local t = 0
	return function(dt: number): boolean
		t += dt
		for _, b in drops do
			if not b.landed then
				b.vel += Vector3.new(0, -g.Gravity * scale * dt, 0)
				b.pos += b.vel * dt
				local y = floorAt(floor, b.pos)
				if b.pos.Y < y + b.half then
					b.pos = Vector3.new(b.pos.X, y + b.half, b.pos.Z)
					b.landed = true
				end
			end
			b.part.CFrame = CFrame.new(b.pos)
			b.part.Transparency = smooth((t - (g.Life - 0.3)) / 0.3)
		end
		if t >= g.Life then
			for _, b in drops do
				b.part:Destroy()
			end
			return false
		end
		return true
	end
end

-- Струйки из лейки на цветок: Streams дуг (разнос Offset), по Drops капель с шагом Spacing, каждая летит Flight с.
-- ends() — носик и цветок сейчас: корпус ещё доворачивается к камере, струя идёт за лейкой и цветком.
local function streams(folder: Instance, ends: () -> (Vector3, Vector3), scale: number, g: any)
	local spout = ends()
	local drops = {}
	for i = 1, g.Streams do
		local o = (i - (g.Streams + 1) / 2) * g.Offset * scale
		for j = 1, g.Drops do
			local p = Instance.new("Part")
			p.Name = "Water"
			local d = g.Size * scale * (if i == (g.Streams + 1) / 2 then 1 else 0.85)
			ghost(p, g.Water, Vector3.new(d, d, d), Enum.PartType.Ball)
			p.Transparency = 1
			p.CFrame = CFrame.new(spout)
			p.Parent = folder
			table.insert(drops, { part = p, o = o, start = (j - 1) * g.Spacing + (i % 2) * 0.03 })
		end
	end
	local bulge = g.Bulge * scale
	local life = (g.Drops - 1) * g.Spacing + 0.03 + g.Flight
	local t = 0
	return function(dt: number): boolean
		t += dt
		local from, flower = ends()
		local dir = flat(flower - from)
		local side = Vector3.new(-dir.Z, 0, dir.X) -- вбок от линии струи
		for _, b in drops do
			local u = (t - b.start) / g.Flight
			if u < 0 or u > 1 then
				b.part.Transparency = 1
			else
				b.part.Transparency = 0
				local p0, p1 = from + side * b.o * 0.5, flower + side * b.o
				b.part.CFrame = CFrame.new(p0:Lerp(p1, u) + Vector3.new(0, 4 * bulge * u * (1 - u), 0))
			end
		end
		if t >= life then
			for _, b in drops do
				b.part:Destroy()
			end
			return false
		end
		return true
	end
end

-- Батончик из лотка: летит вперёд-вверх (к камере), крутится, отскакивает от плиты и тает.
local function candy(folder: Instance, at: Vector3, out: Vector3, scale: number, floor: Floor, g: any)
	local bar = g.Bar * scale * (g.Grow or 1)
	local parts: { { part: BasePart, offset: CFrame } } = {}
	local function piece(name: string, color: Color3, size: Vector3, x: number)
		local p = Instance.new("Part")
		p.Name = name
		ghost(p, color, size, nil)
		p.CFrame = CFrame.new(at)
		p.Parent = folder
		table.insert(parts, { part = p, offset = CFrame.new(x, 0, 0) })
	end
	-- обёртка, поверх — белая середина и жёлтые концы (чуть толще: граней в одной плоскости нет)
	piece("CandyWrap", g.Wrap, bar, 0)
	piece("CandyBand", g.Middle, Vector3.new(g.Band * scale, bar.Y * 1.06, bar.Z * 1.06), 0)
	local ends = g.Ends * scale * (g.Grow or 1)
	for _, sx in { -1, 1 } do
		piece(
			"CandyEnd",
			g.Tips,
			Vector3.new(ends, bar.Y * 1.06, bar.Z * 1.06),
			sx * (bar.X / 2 - ends / 2 + 0.01 * scale)
		)
	end
	local rng = Random.new()
	local spin = Vector3.new(rng:NextNumber(-1, 1), rng:NextNumber(-1, 1), rng:NextNumber(-1, 1))
	spin = (if spin.Magnitude > 1e-3 then spin.Unit else Vector3.xAxis) * g.Spin
	local pos, vel = at, (out * g.Ahead + Vector3.new(0, g.Up, 0)) * scale
	local rot = CFrame.lookAt(Vector3.zero, out)
	local half, bounces, t = bar.Y / 2, 0, 0
	return function(dt: number): boolean
		t += dt
		if bounces < 3 then
			vel += Vector3.new(0, -g.Gravity * scale * dt, 0)
			pos += vel * dt
			rot = CFrame.fromAxisAngle(spin.Unit, spin.Magnitude * dt) * rot
			local y = floorAt(floor, pos)
			if pos.Y < y + half then
				pos = Vector3.new(pos.X, y + half, pos.Z)
				vel = Vector3.new(vel.X * 0.6, -vel.Y * g.Bounce, vel.Z * 0.6)
				spin *= 0.5
				bounces += 1
				if bounces >= 3 then -- лёг: плашмя, вдоль своего направления
					rot = CFrame.fromMatrix(Vector3.zero, flat(rot.RightVector), Vector3.yAxis)
				end
			end
		end
		local alpha = smooth((t - (g.Life - 0.35)) / 0.35)
		for _, p in parts do
			p.part.CFrame = CFrame.new(pos) * rot * p.offset
			p.part.Transparency = alpha
		end
		if t >= g.Life then
			for _, p in parts do
				p.part:Destroy()
			end
			return false
		end
		return true
	end
end

-- ── жест ────────────────────────────────────────────────────────────────────────────────────────────────────────────

-- model — монстр показа (масштаб показа), itemId — его предмет (nil — босс или без скелета: только подскок), folder —
-- папка деталей показа, fx — список шагов режиссёра, beat — длина такта (с), floor — плита под монстром (верх, центр,
-- радиус) и земля вокруг.
function CaptureGesture.New(
	model: Model,
	itemId: string?,
	folder: Instance,
	fx: { (number) -> boolean },
	beat: number,
	floor: Floor
): Gesture
	local rig = if itemId then CreatureRigs[itemId] else nil
	local gag = if itemId and rig then GAGS[itemId] else nil
	local motors: { [string]: Motor6D } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") then
			motors[d.Name] = d
		end
	end
	local headNames = heads(rig)
	local clock, fired = 0, false
	local len = math.max(beat, 1e-3)
	local self = { kind = if gag then gag.Kind else "Hop" }

	local function facing(): (CFrame, Vector3)
		local box = model:GetBoundingBox()
		return box, flat(box.LookVector)
	end

	-- деталь скелета по имени (у сустава то же имя, что у его детали)
	local function part(name: string): BasePart?
		local motor = motors[name]
		if motor and motor.Part1 then
			return motor.Part1
		end
		local found = model:FindFirstChild(name, true)
		return if found and found:IsA("BasePart") then found else nil
	end

	local function fire(camera: Vector3)
		if not gag then
			return
		end
		local box, look = facing()
		local scale = model:GetScale()
		local toCamera = flat(camera - box.Position)
		if gag.Kind == "Cap" then
			local from = part(gag.From)
			if from then
				local top = from.Position + Vector3.new(0, from.Size.Y / 2, 0)
				table.insert(fx, splash(folder, top, toCamera, scale, floor, gag))
			end
		elseif gag.Kind == "Water" then
			local can, claw = part(gag.Can), part(gag.Flower)
			if can and claw then
				local function ends(): (Vector3, Vector3)
					local flower = claw.Position + Vector3.new(0, claw.Size.Y * 0.35, 0)
					-- носик — угол лейки в сторону цветка, сверху
					local d = can.CFrame:VectorToObjectSpace(flower - can.Position)
					local h = can.Size / 2
					local spout = can.CFrame:PointToWorldSpace(
						Vector3.new(math.sign(d.X) * h.X * 0.8, h.Y * 0.6, math.sign(d.Z) * h.Z * 0.8)
					)
					return spout, flower
				end
				table.insert(fx, streams(folder, ends, scale, gag))
			end
		elseif gag.Kind == "Candy" then
			local jaw = part(gag.Motor)
			if jaw then
				local mouth = jaw.Position + look * jaw.Size.Z * 0.5
				local count = gag.Count or 1
				for i = 1, count do
					-- разлёт в стороны от корпуса (иначе летит прямо в камеру и теряется на фоне тела)
					local side = box.RightVector * (i - (count + 1) / 2) * (gag.Side or 0) * 2 / math.max(1, count - 1)
					local out = look * 0.6 + toCamera * 0.2 + side
					out = if out.Magnitude > 1e-3 then out.Unit else look
					table.insert(fx, candy(folder, mouth, out, scale, floor, gag))
				end
			end
		end
	end

	-- Шаг жеста: (подъём модели над плитой, стад; доля доворота корпуса к камере 0…1).
	function self.Step(_self: Gesture, dt: number): (number, number)
		clock += dt
		local u = clock / len
		local turn = smooth(u / G.Turn)
		local lift = 0
		if not gag then
			local _, size = model:GetBoundingBox()
			lift = G.Hop * size.Y * math.sin(math.pi * math.clamp(u, 0, 1))
		end
		local body = if #headNames > 0 then G.Body * turn else turn
		return lift, body
	end

	-- Поверх позы (после Joints:Pose): голова к камере, жест; на своей доле такта — выброс. weight — доля поворота
	-- головы (втягивание возвращает её плавно, без рывка).
	function self.Apply(_self: Gesture, camera: Vector3, weight: number?)
		local u = clock / len
		local box, look = facing()
		local turn = smooth(u / G.Turn) * (weight or 1)
		if turn > 0 then
			for _, name in headNames do
				local motor = motors[name]
				local headPart = motor and motor.Part1
				if motor and headPart then
					local yaw = yawBetween(look, camera - headPart.Position)
					local limit = math.rad(G.MaxYaw)
					overlay(motor, Vector3.yAxis, math.clamp(yaw, -limit, limit) * turn)
				end
			end
		end
		if gag then
			local open = if clock <= len then smooth(u / G.Open) else 1 - smooth((clock - len) / G.Close)
			if open > 0 then
				local motor = motors[gag.Motor]
				local pop = if gag.Pop then Vector3.new(0, gag.Pop * model:GetScale() * open, 0) else nil
				overlay(motor, box.RightVector, math.rad(gag.Angle) * open, pop)
			end
		end
		if not fired and u >= G.Fire then
			fired = true
			fire(camera)
		end
	end

	return (self :: any) :: Gesture
end

return CaptureGesture
