-- Вид цирковой пушки у клиента (D101 шаг 9; только показ — точку приземления считает сервер), у своей и у чужих пушек;
-- облачко дыма, когда пушка появляется у игрока на полосе и исчезает (D102, Puff).
-- Заряд (атрибуты модели ChargeAt, ChargePeriod, ChargePhase от ThrowService): ствол поднимается и дрожит — сильнее к
-- верху шкалы, стрелка манометра идёт вместе со шкалой (низ — красное, верх — зелёное), фитиль искрит. Выстрел:
-- откат ствола и возврат, цветные кольца у дула (восьмигранные, из кубиков — как ствол), дым кубиками, искры.
-- Ствол и стрелка двигаются только у клиента (PivotTo модели «Barrel», стрелка «Needle» — от вложения «Dial»
-- циферблата; World/Models/Cannon на сервере). Числа — Config/Throw (Cannon.Show), звук выстрела у чужих пушек —
-- Sounds.Capture.Launch (пусто — выстрел беззвучный; свой играет ThrowController в миксе показа). Только Studio: атрибут игрока DevShotSound
-- («rbxassetid://…») — звук выстрела на пробу (звуковой отчёт кандидатов, правка владельца 2026-12-12), громкость своего.
-- Зависит от Shared/ThrowRules, Config/GameConfig, Util/SoundBus.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))
local SoundBus = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("SoundBus"))

local S = GameConfig.Throw.Cannon.Show

local CannonShot = {}

type State = {
	barrel: Model,
	rest: CFrame, -- ствол в покое (как построен сервером)
	needle: BasePart?,
	dial: Attachment?,
	needleAt: Vector3,
	spark: ParticleEmitter?,
	iskra: BasePart?,
	raise: number, -- текущий подъём, градусы (плавно туда и обратно)
	shake: Vector2,
	position: number, -- положение шкалы 0…1
	recoil: number, -- откат, стадов (выстрел)
	charging: boolean,
}

local states: { [Model]: State } = setmetatable({}, { __mode = "k" }) :: any

local function smooth(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * (3 - 2 * x)
end

local function stateOf(model: Model): State?
	local s = states[model]
	if s and s.barrel.Parent == model then
		return s
	end
	local barrel = model:FindFirstChild("Barrel")
	if not barrel or not barrel:IsA("Model") then
		return nil
	end
	local face = barrel:FindFirstChild("DialFace")
	local dial = face and face:FindFirstChild("Dial")
	local needle = barrel:FindFirstChild("Needle")
	local iskra = barrel:FindFirstChild("Iskra")
	local spark: ParticleEmitter? = nil
	if iskra and iskra:IsA("BasePart") then
		-- искры фитиля: мелкие жёлтые кубики, разлетаются и гаснут (включены только на заряде)
		local spot = Instance.new("Attachment")
		spot.Name = "FuseSparks"
		spot.Parent = iskra
		local e = Instance.new("ParticleEmitter")
		e.Name = "Fuse"
		e.Enabled = false
		e.Rate = 30
		e.Lifetime = NumberRange.new(0.25, 0.5)
		e.Speed = NumberRange.new(4, 9)
		e.SpreadAngle = Vector2.new(70, 70)
		e.Acceleration = Vector3.new(0, -18, 0)
		e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.22), NumberSequenceKeypoint.new(1, 0) })
		e.Color = ColorSequence.new(Color3.fromHex("FFE27A"), Color3.fromHex("FF8A1F"))
		e.LightEmission = 1
		e.Squash = NumberSequence.new(0)
		e.Shape = Enum.ParticleEmitterShape.Box
		e.Parent = spot
		spark = e
	end
	local at = barrel:GetAttribute("NeedleAt")
	s = {
		barrel = barrel,
		rest = barrel.WorldPivot,
		needle = if needle and needle:IsA("BasePart") then needle else nil,
		dial = if dial and dial:IsA("Attachment") then dial else nil,
		needleAt = if typeof(at) == "Vector3" then at else Vector3.new(0, 0.32, 0.61),
		spark = spark,
		iskra = if iskra and iskra:IsA("BasePart") then iskra else nil,
		raise = 0,
		shake = Vector2.zero,
		position = 0,
		recoil = 0,
		charging = false,
	}
	states[model] = s
	return s
end

-- Поставить ствол и стрелку по состоянию.
local function apply(s: State)
	local tilt = CFrame.Angles(math.rad(s.raise + s.shake.X), math.rad(s.shake.Y), 0)
	s.barrel:PivotTo(s.rest * tilt * CFrame.new(0, 0, s.recoil)) -- откат — назад вдоль ствола (+z рамки ствола)
	if s.needle and s.dial then
		local angle = S.Needle - 2 * S.Needle * s.position -- низ шкалы — влево (красное), верх — вправо (зелёное)
		s.needle.CFrame = s.dial.WorldCFrame * CFrame.Angles(0, 0, math.rad(angle)) * CFrame.new(s.needleAt)
	end
end

-- Шаг пушки (каждый кадр, у всех пушек): заряд — по атрибутам модели, иначе ствол плавно возвращается в покой.
function CannonShot.Step(model: Model, dt: number, now: number, clock: number)
	local s = stateOf(model)
	if not s then
		return
	end
	local at, period, phase =
		model:GetAttribute("ChargeAt"), model:GetAttribute("ChargePeriod"), model:GetAttribute("ChargePhase")
	local charging = type(at) == "number" and type(period) == "number"
	if charging then
		local elapsed = now - (at :: number)
		s.position = ThrowRules.ScalePosition(elapsed, period :: number, phase :: number?)
		s.raise = S.Raise * smooth(elapsed / S.RaiseTime)
		local amp = S.Shake[1] + (S.Shake[2] - S.Shake[1]) * s.position
		local w = clock * S.ShakeRate * math.pi * 2
		s.shake = Vector2.new(math.sin(w) * amp, math.sin(w * 1.37 + 1.1) * amp * 0.6)
		if s.iskra then -- фитиль мерцает
			s.iskra.Transparency = if math.sin(clock * 40) > 0.3 then 0 else 0.35
		end
	elseif s.charging or s.raise > 1e-3 or s.position > 1e-3 or s.recoil ~= 0 then
		local k = math.min(1, dt * 6)
		s.raise += (0 - s.raise) * k
		s.position += (0 - s.position) * k
		s.shake = Vector2.zero
		if s.iskra then
			s.iskra.Transparency = 0
		end
		if s.raise < 1e-3 and s.position < 1e-3 and s.recoil == 0 then
			s.raise, s.position = 0, 0
		end
	else
		return
	end
	if s.charging ~= charging then
		s.charging = charging
		if s.spark then
			s.spark.Enabled = charging
		end
	end
	apply(s)
end

-- Восьмигранное кольцо из 8 брусков (как грани ствола); ставит placeRing.
local function ring(folder: Instance, color: Color3): { BasePart }
	local parts = {}
	for i = 1, 8 do
		local p = Instance.new("Part")
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.Neon
		p.Color = color
		p.Size = Vector3.new(1, 0.5, 0.5)
		p.Parent = folder
		parts[i] = p
	end
	return parts
end

local function placeRing(parts: { BasePart }, frame: CFrame, radius: number, alpha: number)
	local side = 2 * radius * math.tan(math.pi / 8) -- длина грани восьмиугольника
	local thick = math.max(0.25, radius * 0.09)
	for i, p in parts do
		local a = (i - 1) * math.pi / 4
		p.Size = Vector3.new(side + thick * 0.5, thick, thick)
		p.CFrame = frame * CFrame.Angles(0, 0, a) * CFrame.new(0, radius, 0)
		p.Transparency = alpha
	end
end

-- Выстрел из пушки model: muzzle — срез дула (мир, от сервера), folder — куда класть детали эффекта, soundParent —
-- где играть звук (nil — без звука). Возвращает шаг эффекта (dt → false, когда кончился).
function CannonShot.Fire(
	model: Model,
	muzzle: Vector3,
	folder: Instance,
	soundParent: Instance?
): ((number) -> boolean)?
	local s = stateOf(model)
	if not s then
		return nil
	end
	local dir = s.barrel.WorldPivot.LookVector -- вдоль ствола к дулу (с учётом подъёма)
	local frame = CFrame.lookAt(muzzle, muzzle + dir)
	local rings = {}
	for i = 1, S.Rings do
		local color = Color3.fromHex(S.RingColors[(i - 1) % #S.RingColors + 1])
		rings[i] = ring(folder, color)
	end
	-- дым: светлые кубики из дула вперёд и в стороны, растут, поднимаются и тают
	local rng = Random.new()
	local smoke = {}
	for i = 1, S.Smoke do
		local p = Instance.new("Part")
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.Plastic
		p.MaterialVariant = "LegoSquares"
		local grey = 0.82 + rng:NextNumber() * 0.15
		p.Color = Color3.new(grey, grey, grey)
		p.Parent = folder
		local spread = (frame.RightVector * rng:NextNumber(-1, 1) + frame.UpVector * rng:NextNumber(-0.6, 1)) * 0.6
		smoke[i] = {
			part = p,
			vel = (dir * rng:NextNumber(6, 16) + spread * 10),
			spin = Vector3.new(rng:NextNumber(-3, 3), rng:NextNumber(-3, 3), rng:NextNumber(-3, 3)),
			size = rng:NextNumber(0.9, 1.8),
			delay = rng:NextNumber(0, 0.12),
		}
	end
	local sparks = {}
	for i = 1, S.Sparks do
		local p = Instance.new("Part")
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.Neon
		p.Color = Color3.fromHex(if i % 3 == 0 then "FF8A1F" else "FFE27A")
		p.Size = Vector3.new(0.28, 0.28, 0.28)
		p.Parent = folder
		local cone = (dir + frame.RightVector * rng:NextNumber(-0.7, 0.7) + frame.UpVector * rng:NextNumber(-0.5, 0.9))
		sparks[i] = { part = p, vel = cone.Unit * rng:NextNumber(18, 34), at = muzzle }
	end
	if soundParent then
		local id = GameConfig.Sounds.Capture.Launch
		local volume = (GameConfig.Sounds.CaptureVolume :: any).Launch * S.OtherVolume
		local trial = if RunService:IsStudio() then Players.LocalPlayer:GetAttribute("DevShotSound") else nil
		if type(trial) == "string" and trial ~= "" then
			id, volume = trial, (GameConfig.Sounds.CaptureVolume :: any).Launch
		end
		if type(id) == "string" and id ~= "" then
			-- «id1+id2» (только проба DevShotSound) — второй слой через 0.05 с, громкость × 0.7
			for i, one in string.split(id, "+") do
				task.delay((i - 1) * 0.05, function()
					local snd = Instance.new("Sound")
					snd.SoundId = one
					snd.Volume = volume * (if i > 1 then 0.7 else 1)
					snd.RollOffMaxDistance = 220
					snd.SoundGroup = SoundBus.Group()
					snd.Parent = soundParent
					snd:Play()
					snd.Ended:Once(function()
						snd:Destroy()
					end)
				end)
			end
		end
	end
	local t = 0
	local total = math.max(S.SmokeTime, S.RingTime, S.RecoilTime)
	return function(dt: number): boolean
		t += dt
		-- откат: резко назад, плавно вперёд
		local r = t / S.RecoilTime
		s.recoil = if r < 0.15
			then S.Recoil * smooth(r / 0.15)
			elseif r < 1 then S.Recoil * (1 - smooth((r - 0.15) / 0.85))
			else 0
		apply(s)
		for i, parts in rings do
			local k = math.clamp((t - (i - 1) * 0.06) / S.RingTime, 0, 1)
			local radius = S.RingSize[1] + (S.RingSize[2] - S.RingSize[1]) * (1 - (1 - k) ^ 2)
			placeRing(parts, frame * CFrame.new(0, 0, -(i - 1) * 1.6 - k * 4), radius, if k <= 0 then 1 else k ^ 1.5)
		end
		for _, c in smoke do
			local u = math.clamp((t - c.delay) / S.SmokeTime, 0, 1)
			local e = 1 - (1 - u) ^ 3
			local p = c.part
			p.Size = Vector3.one * c.size * (0.6 + 1.6 * e)
			p.CFrame = CFrame.new(muzzle + c.vel * e * 1.2 + Vector3.new(0, 3 * e, 0))
				* CFrame.Angles(c.spin.X * e, c.spin.Y * e, c.spin.Z * e)
			p.Transparency = if u <= 0 then 1 else 0.15 + 0.85 * u ^ 1.4
		end
		for _, c in sparks do
			c.vel += Vector3.new(0, -40 * dt, 0)
			c.at += c.vel * dt
			c.part.CFrame = CFrame.new(c.at)
			c.part.Transparency = math.clamp(t / 0.7, 0, 1)
		end
		if t >= total then
			s.recoil = 0
			apply(s)
			for _, parts in rings do
				for _, p in parts do
					p:Destroy()
				end
			end
			for _, c in smoke do
				c.part:Destroy()
			end
			for _, c in sparks do
				c.part:Destroy()
			end
			return false
		end
		return true
	end
end

-- Облачко дыма кубиками (D102): пушка model появилась или исчезает — светлые кубики по плите и лафету, растут, поднимаются
-- и тают за PuffTime с. folder — куда класть детали. Возвращает шаг эффекта (dt → false, когда кончился).
function CannonShot.Puff(model: Model, folder: Instance): (number) -> boolean
	local cf, size = model:GetBoundingBox()
	local rng = Random.new()
	local cubes = {}
	for i = 1, S.Puff do
		local p = Instance.new("Part")
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Material = Enum.Material.Plastic
		p.MaterialVariant = "LegoSquares"
		local grey = 0.84 + rng:NextNumber() * 0.14
		p.Color = Color3.new(grey, grey, grey)
		p.Transparency = 1
		p.Parent = folder
		local at = cf
			* Vector3.new(
				rng:NextNumber(-0.5, 0.5) * size.X,
				rng:NextNumber(-0.5, 0.1) * size.Y,
				rng:NextNumber(-0.5, 0.5) * size.Z
			)
		local out = Vector3.new(at.X - cf.Position.X, 0, at.Z - cf.Position.Z)
		cubes[i] = {
			part = p,
			at = at,
			vel = (if out.Magnitude > 1e-3 then out.Unit else Vector3.xAxis) * rng:NextNumber(2, 5)
				+ Vector3.new(0, rng:NextNumber(2, 5), 0),
			spin = Vector3.new(rng:NextNumber(-3, 3), rng:NextNumber(-3, 3), rng:NextNumber(-3, 3)),
			size = rng:NextNumber(1.6, 3.2),
			delay = rng:NextNumber(0, 0.12),
		}
	end
	local t = 0
	return function(dt: number): boolean
		t += dt
		for _, c in cubes do
			local u = math.clamp((t - c.delay) / S.PuffTime, 0, 1)
			local e = 1 - (1 - u) ^ 3
			c.part.Size = Vector3.one * c.size * (0.5 + 1.1 * e)
			c.part.CFrame = CFrame.new(c.at + c.vel * e) * CFrame.Angles(c.spin.X * e, c.spin.Y * e, c.spin.Z * e)
			c.part.Transparency = if u <= 0 then 1 else 0.1 + 0.9 * u ^ 1.6
		end
		if t >= S.PuffTime + 0.15 then
			for _, c in cubes do
				c.part:Destroy()
			end
			return false
		end
		return true
	end
end

return CannonShot
