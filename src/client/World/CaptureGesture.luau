--!strict
-- Жест в такте перед раскрытием (D79, владелец 2026-12-02): монстр не замирает — поворачивает голову к камере и делает
-- свой фирменный жест из концепта: Верблюжонок — крышка фляги откидывается, из горлышка брызги; Скорпион — хвост
-- наклоняет лейку, три струйки дугой на свой цветок; Автомат — лоток-челюсть выплёвывает батончик; монстры Свалки —
-- жест частями скелета (Kind "Moves": челюсть, уши, крышка, носок, ключ, диск…, D82 п. 8). Жест — у всех, у кого он
-- придуман (Shared/CaptureScene.GestureOf, от редкости не зависит), без жеста — короткий подскок. Длина такта — Beat
-- ступени, жест её не удлиняет: выброс летит и после такта, жест частями доигрывает на карточке (своё время Time, не
-- дольше такта и карточки обычной ступени) — шаги в списке fx режиссёра живут при смене сцены; детали — в папке
-- показа, её убирает конец показа.
-- Добавка к позе поверх CaptureFx.Joints:Pose (Motor6D.Transform): голова — поворот вокруг вертикали мира, жест —
-- вокруг оси «вправо» модели (оси переводятся в оси сустава). Брызги и батончик — Plastic (гэг-эффекты в модель не
-- идут, MONSTER_PIPELINE §4). Числа: Config/Throw Show.Scene.Gesture (доли такта), Config/CaptureVfx.Gag (вид).
-- Зависит от Config/GameConfig, Config/CreatureRigs, Config/CaptureVfx (Steam), Shared/CaptureScene (правило жеста, вид — Config/CaptureVfx.Gag).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local CreatureRigs = require(Config:WaitForChild("CreatureRigs")) :: any
local CaptureScene = require(Shared:WaitForChild("CaptureScene")) :: any
local Steam = (require(Config:WaitForChild("CaptureVfx")) :: any).Steam

local G = (GameConfig.Throw :: any).Show.Scene.Gesture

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

-- Клубы пара (жест частями, Puffs): белые шары поднимаются, расходятся, растут и тают.
local function puffs(folder: Instance, at: Vector3, scale: number, p: any, color: Color3)
	local rng = Random.new()
	local list = {}
	for i = 1, p.Count do
		local b = Instance.new("Part")
		b.Name = "Steam"
		local d = p.Size * scale * rng:NextNumber(0.8, 1.15)
		ghost(b, color, Vector3.new(d, d, d), Enum.PartType.Ball)
		b.Transparency = Steam.Alpha
		b.CFrame = CFrame.new(at)
		b.Parent = folder
		local yaw = (i / p.Count + rng:NextNumber(-0.1, 0.1)) * math.pi * 2
		local vel = Vector3.new(math.cos(yaw) * p.Spread, p.Rise * rng:NextNumber(0.8, 1.2), math.sin(yaw) * p.Spread)
		table.insert(list, { part = b, pos = at, vel = vel * scale, size = d, delay = (i - 1) * Steam.Stagger })
	end
	local t = 0
	return function(dt: number): boolean
		t += dt
		for _, b in list do
			local u = math.clamp((t - b.delay) / p.Life, 0, 1)
			if t >= b.delay then
				b.pos += b.vel * dt
				b.vel *= math.max(0, 1 - Steam.Drag * dt) -- пар тормозит
			end
			local d = b.size * (1 + (p.Grow - 1) * u)
			b.part.Size = Vector3.new(d, d, d)
			b.part.CFrame = CFrame.new(b.pos)
			b.part.Transparency = if t < b.delay then 1 else Steam.Alpha + (1 - Steam.Alpha) * smooth((u - 0.4) / 0.6)
		end
		if t >= p.Life + p.Count * Steam.Stagger then
			for _, b in list do
				b.part:Destroy()
			end
			return false
		end
		return true
	end
end

-- Огибающая движения жеста частями: 0 до At, нарастание In, держится, спад Out к концу Len, 0 после.
local function envelope(m: any, clock: number): number
	local u = clock - m.At
	if u <= 0 or u >= m.Len then
		return 0
	end
	local rise = if (m.In or 0) > 0 then smooth(u / m.In) else 1
	local fall = if (m.Out or 0) > 0 then 1 - smooth((u - (m.Len - m.Out)) / m.Out) else 1
	return rise * fall
end

-- Поворот (рад) и доля сдвига движения m сейчас (Spin — угол копится в spun по шагам Step).
local function moveAt(m: any, clock: number, spun: number): (number, number)
	local a = math.rad(m.Angle or 0)
	if m.Shape == "Spin" then
		return spun, envelope(m, clock)
	elseif m.Shape == "Wave" then
		local e = envelope(m, clock)
		return a * e * math.sin(2 * math.pi * m.Rate * (clock - m.At)), e
	elseif m.Shape == "Hops" then
		local u = clock - m.At
		if u <= 0 or u >= m.Len then
			return 0, 0
		end
		local phase = u / m.Len * m.Count
		local k = math.floor(phase)
		local bump = math.sin(math.pi * (phase - k))
		local sign = if m.Alternate and k % 2 == 1 then -1 else 1
		return a * bump * sign, bump
	end
	local e = envelope(m, clock) -- Hold
	return a * e, e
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
	local kind, gag = CaptureScene.GestureOf(itemId) -- D82 п. 8: жест — если придуман, иначе подскок
	local motors: { [string]: Motor6D } = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Motor6D") then
			motors[d.Name] = d
		end
	end
	local headNames = heads(rig)
	local clock, fired = 0, false
	local len = math.max(beat, 1e-3)
	local self = { kind = kind }
	local moves = if gag and gag.Kind == "Moves" then gag.Moves else nil
	local spun: { number } = {} -- накопленный угол раскрутки (Spin) по номеру движения
	local puffed: { [number]: boolean } = {}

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
		if moves then
			for i, m in moves do
				if m.Shape == "Spin" then
					spun[i] = (spun[i] or 0) + math.rad(m.Angle) * envelope(m, clock) * dt
				end
			end
		end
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
		if moves then
			-- жест частями: своё время (Time), поворот в осях сустава после позы клипа (у оси Spin — вокруг себя);
			-- weight (втягивание) гасит качание, а раскрученный угол остаётся (иначе деталь крутанётся назад)
			local scale = model:GetScale()
			local w = weight or 1
			for i, m in moves do
				local motor = motors[m.Motor]
				if motor then
					local angle, share = moveAt(m, clock, spun[i] or 0)
					if m.Shape ~= "Spin" then
						angle *= w
					end
					local move = if m.Shift then CFrame.new(m.Shift * scale * share * w) else CFrame.identity
					local rot = if m.Axis and angle ~= 0
						then CFrame.fromAxisAngle(m.Axis.Unit, angle)
						else CFrame.identity
					motor.Transform = motor.Transform * move * rot
				end
			end
			for i, p in gag.Puffs or {} do
				if not puffed[i] and clock >= p.At then
					puffed[i] = true
					local from = part(p.From)
					if from then
						local at = if p.Front
							then from.Position + look * from.Size.Z * 0.5
							else from.Position + Vector3.new(0, from.Size.Y * 0.3, 0)
						table.insert(fx, puffs(folder, at, model:GetScale(), p, gag.Steam or Color3.new(1, 1, 1)))
					end
				end
			end
		elseif gag then
			local open = if clock <= len then smooth(u / G.Open) else 1 - smooth((clock - len) / G.Close)
			if open > 0 then
				local motor = motors[gag.Motor]
				local pop = if gag.Pop then Vector3.new(0, gag.Pop * model:GetScale() * open, 0) else nil
				overlay(motor, box.RightVector, math.rad(gag.Angle) * open, pop)
			end
		end
		if not fired and not moves and u >= G.Fire then
			fired = true
			fire(camera)
		end
	end

	return (self :: any) :: Gesture
end

return CaptureGesture
