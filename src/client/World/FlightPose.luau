-- Поза игрока в стволе и в полёте из пушки (D101 шаг 9): руки вытянуты вперёд над головой, Ловибум в ладонях, ноги
-- прямые — «как супергерой». Корень ставит сервер (лёжа головой к дулу, в полёте — головой по ходу, лицом вниз);
-- здесь только суставы (Transform у Motor6D или AnimationConstraint) каждый шаг физики поверх обычной анимации, с
-- плавным входом. Работает и у своего персонажа, и у чужих (поза не передаётся по сети — каждый клиент ставит сам).
-- R15 — полная поза, R6 — руки и голова.
-- Приземление (D101 шаг 10, D128) — та же поза, а не вторая: за последние Land.Turn с полёта, той же долей, что и
-- корень (FlightPath.Upright), руки опускаются — игрок стоит и держит Ловибум перед грудью двумя руками: к нему бежит
-- монстр, в нём раскрытие и втягивание. На ударе — лёгкий присед (R15): колени согнуты, таз ниже ровно на столько же,
-- стопы на полу. Время полёта поза узнаёт от того, кто ведёт корень (Time), и дальше идёт сама. Ноги до конца отката
-- держит поза, потом — обычная анимация.
-- Сцена босса (D138, Act): поверх стойки — закрылся правой рукой (Ловибум в левой), Ловибум над головой, присед любой
-- глубины; Hold отдаёт место Ловибума для каждой из них.
-- Зависит от Shared/FlightPath, Config/GameConfig (Throw.Cannon.Show.Land).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local FlightPath = require(Shared:WaitForChild("FlightPath"))
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))

local Land = GameConfig.Throw.Cannon.Show.Land

local FlightPose = {}

type Pose = { [string]: Vector3 } -- сустав → углы (градусы) вокруг X, Y, Z

-- R15: X+ — рука и нога вперёд; плечо 180 — рука над головой (вдоль корпуса к макушке).
local R15: Pose = {
	RightShoulder = Vector3.new(172, 0, 8),
	LeftShoulder = Vector3.new(172, 0, -8),
	RightElbow = Vector3.new(8, 0, 0),
	LeftElbow = Vector3.new(8, 0, 0),
	Neck = Vector3.new(-38, 0, 0), -- лицом вниз по ходу полёта: голова запрокинута, взгляд — вперёд
	Waist = Vector3.new(-6, 0, 0),
	RightHip = Vector3.new(-6, 0, 3),
	LeftHip = Vector3.new(-6, 0, -3),
	RightKnee = Vector3.new(-14, 0, 0),
	LeftKnee = Vector3.new(-6, 0, 0),
}

-- R6: ось плеча — Z сустава, правая и левая зеркальны.
local R6: Pose = {
	["Right Shoulder"] = Vector3.new(0, 0, 172),
	["Left Shoulder"] = Vector3.new(0, 0, -172),
	Neck = Vector3.new(30, 0, 0),
}

-- Стоя с Ловибумом перед грудью: руки вперёд и вниз, чуть согнуты, кисти по бокам шара — шар на уровне груди
-- и живота, лицо открыто (на руках выше плеч Ловибум размера показа закрывал голову).
local HOLD_R15: Pose = {
	RightShoulder = Vector3.new(48, 0, 12),
	LeftShoulder = Vector3.new(48, 0, -12),
	RightElbow = Vector3.new(24, 0, 0),
	LeftElbow = Vector3.new(24, 0, 0),
}
local HOLD_R6: Pose = {
	["Right Shoulder"] = Vector3.new(0, 0, 55),
	["Left Shoulder"] = Vector3.new(0, 0, -55),
}

-- Закрылся правой рукой от удара, Ловибум — в левой, отведён вбок и вниз.
local SHIELD_R15: Pose = {
	RightShoulder = Vector3.new(100, 0, -30),
	LeftShoulder = Vector3.new(40, 0, -15),
	RightElbow = Vector3.new(85, 0, 0),
	LeftElbow = Vector3.new(35, 0, 0),
}
local SHIELD_R6: Pose = {
	["Right Shoulder"] = Vector3.new(0, 0, 110),
	["Left Shoulder"] = Vector3.new(0, 0, -45),
}
-- Ловибум над головой: руки вверх, лицо открыто.
local RAISE_R15: Pose = {
	RightShoulder = Vector3.new(165, 0, 12),
	LeftShoulder = Vector3.new(165, 0, -12),
	RightElbow = Vector3.new(10, 0, 0),
	LeftElbow = Vector3.new(10, 0, 0),
}
local RAISE_R6: Pose = {
	["Right Shoulder"] = Vector3.new(0, 0, 168),
	["Left Shoulder"] = Vector3.new(0, 0, -168),
}
local CROUCH_IN = 10 -- градусов приседа, за которые ноги целиком переходят к позе
-- Ловибум от рук: в левой ладони — вперёд и вверх от неё; над головой — вверх от ладоней (стады обычного R15).
local PALM = Vector3.new(0, 0.55, 0.35)
local OVERHEAD = 0.75

-- Ноги приседа (R15): сустав → знак угла бедра (Thigh) и угла голени к нему. Бедро вперёд, колено назад, стопа
-- возвращается в горизонт.
local LEGS: { [string]: "Hip" | "Knee" | "Ankle" } = {
	RightHip = "Hip",
	LeftHip = "Hip",
	RightKnee = "Knee",
	LeftKnee = "Knee",
	RightAnkle = "Ankle",
	LeftAnkle = "Ankle",
}
local PELVIS = "Root" -- сустав таза R15: на приседе опускается

local FADE = 0.18 -- секунды входа позы

export type Handle = {
	Hold: (self: Handle) -> CFrame?,
	Time: (self: Handle, plan: FlightPath.Plan, t: number) -> (),
	Act: (self: Handle, shield: number, raise: number, crouch: number) -> (),
	Stop: (self: Handle) -> (),
}

local function angles(v: Vector3): CFrame
	return CFrame.Angles(math.rad(v.X), math.rad(v.Y), math.rad(v.Z))
end

-- Длина кости ноги между точками крепления a и b детали (R15) или nil.
local function bone(character: Model, part: string, a: string, b: string): number?
	local p = character:FindFirstChild(part)
	local from, to = p and p:FindFirstChild(a), p and p:FindFirstChild(b)
	if from and to and from:IsA("Attachment") and to:IsA("Attachment") then
		return (from.Position - to.Position).Magnitude
	end
	return nil
end

-- Начать позу (ствол, полёт и стойка с Ловибумом после него). nil — у персонажа нет суставов.
function FlightPose.Start(character: Model): Handle?
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root or not root:IsA("BasePart") then
		return nil
	end
	local r15 = humanoid.RigType == Enum.HumanoidRigType.R15
	local fly = if r15 then R15 else R6
	local hold = if r15 then HOLD_R15 else HOLD_R6
	local shieldPose = if r15 then SHIELD_R15 else SHIELD_R6
	local raisePose = if r15 then RAISE_R15 else RAISE_R6
	local shield, raise, crouch = 0, 0, 0 -- Act: доли поз и градусы приседа
	local motors: { [string]: any } = {}
	for _, d in character:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then
			if fly[d.Name] or hold[d.Name] or (r15 and (LEGS[d.Name] or d.Name == PELVIS)) then
				motors[d.Name] = d
			end
		end
	end
	local right = character:FindFirstChild(if r15 then "RightHand" else "Right Arm")
	local left = character:FindFirstChild(if r15 then "LeftHand" else "Left Arm")
	-- бедро и голень: длины нужны, чтобы на приседе стопы остались на месте
	local thigh = bone(character, "LeftUpperLeg", "LeftHipRigAttachment", "LeftKneeRigAttachment")
	local shin = bone(character, "LeftLowerLeg", "LeftKneeRigAttachment", "LeftAnkleRigAttachment")

	local started = os.clock()
	local plan: FlightPath.Plan? = nil
	local planT, planAt = 0, 0
	local function time(): number
		return planT + os.clock() - planAt
	end
	-- суставы, которые обычная анимация не ведёт, сами к покою не возвращаются: помним, от чего считали
	local base: { [string]: CFrame } = {}
	local wrote: { [string]: CFrame } = {}
	local connection = RunService.Stepped:Connect(function()
		local weight = math.clamp((os.clock() - started) / FADE, 0, 1)
		local k, legs, a, b, drop = 0, 0, 0, 0, 0
		local p = plan
		if p then
			local t = time()
			k = FlightPath.Upright(p, t)
			legs = 1 - math.clamp((t - p.total) / Land.Release, 0, 1)
			if thigh and shin and thigh > 0 and shin > 0 then
				local bend = math.sin(math.pi * math.clamp((t - p.flight) / Land.Crouch, 0, 1))
				a = math.rad(math.max(Land.Thigh * bend, crouch)) -- бедро вперёд
				legs = math.max(legs, math.clamp(crouch / CROUCH_IN, 0, 1))
				b = math.asin(math.clamp(thigh / shin * math.sin(a), -1, 1)) -- голень назад: стопа — под тазом
				drop = thigh * (1 - math.cos(a)) + shin * (1 - math.cos(b))
			end
		end
		for name, motor in motors do
			local now = motor.Transform
			local from = if now == wrote[name] then base[name] else now
			base[name] = from
			local to = from
			if name == PELVIS then
				to = CFrame.new(0, -drop, 0) * from
			else
				local flying = if fly[name] then from:Lerp(angles(fly[name]), weight) else from
				local standing = from
				local leg = r15 and LEGS[name]
				if hold[name] then
					standing = from:Lerp(angles(hold[name]), weight)
						:Lerp(angles(shieldPose[name]), shield)
						:Lerp(angles(raisePose[name]), raise)
				elseif leg then
					local turn = if leg == "Hip" then a elseif leg == "Knee" then -(a + b) else b
					standing = from:Lerp(CFrame.Angles(turn, 0, 0), legs)
				end
				to = flying:Lerp(standing, k)
			end
			motor.Transform = to
			wrote[name] = motor.Transform
		end
	end)

	local handle = {} :: any
	-- Где Ловибум: в полёте — между ладонями, чуть дальше их по рукам (к макушке), «вверх» — от спины; стоя — между
	-- ладонями чуть впереди них, «вверх» — к небу, повёрнут, как в сцене поимки. Переход — той же
	-- долей, что у рук.
	function handle:Hold(): CFrame?
		if not (right and left and right:IsA("BasePart") and left:IsA("BasePart")) then
			return nil
		end
		local cf = (root :: BasePart).CFrame
		local mid = (right.Position + left.Position) / 2
		local up = cf.UpVector -- вдоль корпуса к голове (по ходу полёта)
		local reach = if r15 then 0.7 else 1.4
		local flying = CFrame.lookAt(mid + up * reach, mid + up * (reach + 1), -cf.LookVector)
		local k = if plan then FlightPath.Upright(plan, time()) else 0
		if k <= 0 then
			return flying
		end
		local at = mid + cf.LookVector * (if r15 then 0.45 else 0.9)
		if shield > 0 then
			at = at:Lerp(left.Position + up * PALM.Y + cf.LookVector * PALM.Z, math.min(1, shield))
		end
		if raise > 0 then
			at = at:Lerp(mid + up * OVERHEAD, math.min(1, raise))
		end
		return flying:Lerp(CFrame.lookAt(at, at + cf.LookVector, up), k) * CFrame.Angles(0, math.pi * k, 0)
	end
	-- Поза сцены босса (каждый кадр): доли «закрылся» и «над головой» (0…1, перелёт за 1 можно) и присед, градусы бедра.
	function handle:Act(shieldTo: number, raiseTo: number, crouchTo: number)
		shield, raise, crouch = shieldTo, raiseTo, crouchTo
	end
	-- Время показа полёта (каждый кадр, пока корень ведёт план); дальше поза считает его сама.
	function handle:Time(current: FlightPath.Plan, t: number)
		plan, planT, planAt = current, t, os.clock()
	end
	function handle:Stop()
		connection:Disconnect()
	end
	return handle :: Handle
end

return FlightPose
