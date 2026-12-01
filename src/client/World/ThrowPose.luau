-- Поза персонажа при броске вдаль (D75): стойка у края, замах с приседом, хлёсткий бросок и доводка — кодом, без
-- загруженных анимаций. Бросок с вращением (владелец 2026-12-01, по таймингам видео-образца, позы свои): 2 оборота
-- влево за ~1 с — взмах рукой, присед-замах, «молот» (руки в стороны), рука над головой, выпуск на 1.45 с после
-- нажатия; поворот всего персонажа — ThrowPose.Yaw (ставит ThrowController). Суставы (Transform у Motor6D или AnimationConstraint) ставятся каждый шаг физики поверх обычной анимации; поза — смесь
-- ключевых поз по времени с плавными кривыми (замедление в замахе, резкий хлёст, упругая доводка). R15 — полная поза,
-- R6 — упрощённая (рука и корпус). Только у своего персонажа: другим игрокам поза не передаётся.
-- Ни от чего не зависит.

local RunService = game:GetService("RunService")

local ThrowPose = {}

type Pose = { [string]: Vector3 } -- сустав → углы (градусы) вокруг X, Y, Z; "Lift" — (вперёд, вверх, 0) корпуса

-- Оси R15 (персонаж смотрит в −Z): X+ — рука и нога вперёд, корпус назад; Y+ — поворот влево.
local R15: { [string]: Pose } = {
	Rest = {},
	Aim = { -- стойка: Ловибум в правой руке на уровне плеча, корпус чуть развёрнут
		Waist = Vector3.new(0, -12, 0),
		RightShoulder = Vector3.new(95, 0, -12),
		RightElbow = Vector3.new(55, 0, 0),
		LeftShoulder = Vector3.new(18, 0, 6),
		Neck = Vector3.new(0, 8, 0),
		Lift = Vector3.new(0, 0, 0),
	},
	Cock = { -- замах: рука за головой, корпус скручен вправо и откинут, присед
		Waist = Vector3.new(14, -46, 0),
		Root = Vector3.new(6, -10, 0),
		RightShoulder = Vector3.new(205, 0, -18),
		RightElbow = Vector3.new(82, 0, 0),
		LeftShoulder = Vector3.new(70, 0, 18),
		LeftElbow = Vector3.new(20, 0, 0),
		RightHip = Vector3.new(-22, 0, 0),
		LeftHip = Vector3.new(26, 0, 0),
		RightKnee = Vector3.new(-30, 0, 0),
		LeftKnee = Vector3.new(-34, 0, 0),
		Neck = Vector3.new(-8, 26, 0),
		Lift = Vector3.new(0.5, -0.55, 0),
	},
	Whip = { -- бросок: рука хлещет вперёд-вниз, корпус разворачивается и уходит вперёд, шаг левой
		Waist = Vector3.new(-24, 38, 0),
		Root = Vector3.new(-14, 12, 0),
		RightShoulder = Vector3.new(58, 0, 14),
		RightElbow = Vector3.new(6, 0, 0),
		LeftShoulder = Vector3.new(-48, 0, 12),
		RightHip = Vector3.new(-38, 0, 0),
		LeftHip = Vector3.new(34, 0, 0),
		LeftKnee = Vector3.new(-42, 0, 0),
		RightKnee = Vector3.new(-12, 0, 0),
		Neck = Vector3.new(10, -18, 0),
		Lift = Vector3.new(-1.1, -0.35, 0),
	},
	-- вращение (свои позы по таймингам образца): взмах — правая рука горизонтально в сторону, корпус вперёд
	Sweep = {
		Waist = Vector3.new(10, 20, 0),
		RightShoulder = Vector3.new(0, 0, 88),
		RightElbow = Vector3.new(10, 0, 0),
		LeftShoulder = Vector3.new(25, 0, -25),
		RightHip = Vector3.new(14, 0, 0),
		LeftHip = Vector3.new(14, 0, 0),
		RightKnee = Vector3.new(-24, 0, 0),
		LeftKnee = Vector3.new(-24, 0, 0),
		Lift = Vector3.new(0.2, -0.3, 0),
	},
	Crouch = { -- присед-замах: ноги широко, корпус вперёд, рука с Ловибумом вниз-назад, левая перед собой
		Waist = Vector3.new(30, -10, 0),
		Root = Vector3.new(8, 0, 0),
		RightShoulder = Vector3.new(-38, 0, 40),
		RightElbow = Vector3.new(8, 0, 0),
		LeftShoulder = Vector3.new(62, 0, -8),
		LeftElbow = Vector3.new(30, 0, 0),
		RightHip = Vector3.new(38, 0, 14),
		LeftHip = Vector3.new(38, 0, -14),
		RightKnee = Vector3.new(-62, 0, 0),
		LeftKnee = Vector3.new(-62, 0, 0),
		Neck = Vector3.new(-14, 0, 0),
		Lift = Vector3.new(0.3, -0.95, 0),
	},
	Hammer = { -- «молот»: обе руки разведены почти горизонтально, широкая стойка
		Waist = Vector3.new(4, 14, 0),
		RightShoulder = Vector3.new(-10, 0, 78),
		RightElbow = Vector3.new(6, 0, 0),
		LeftShoulder = Vector3.new(0, 0, -78),
		RightHip = Vector3.new(10, 0, 14),
		LeftHip = Vector3.new(10, 0, -14),
		RightKnee = Vector3.new(-26, 0, 0),
		LeftKnee = Vector3.new(-26, 0, 0),
		Lift = Vector3.new(0, -0.45, 0),
	},
	Overhead = { -- подъём для броска: рука над головой, выпад левой
		Waist = Vector3.new(-14, 22, 0),
		Root = Vector3.new(-6, 8, 0),
		RightShoulder = Vector3.new(172, 0, 8),
		RightElbow = Vector3.new(24, 0, 0),
		LeftShoulder = Vector3.new(-28, 0, -22),
		RightHip = Vector3.new(-30, 0, 0),
		LeftHip = Vector3.new(34, 0, 0),
		LeftKnee = Vector3.new(-38, 0, 0),
		RightKnee = Vector3.new(-14, 0, 0),
		Neck = Vector3.new(6, -10, 0),
		Lift = Vector3.new(0.1, -0.45, 0),
	},
	Follow = { -- доводка: рука прошла вниз, корпус выпрямляется
		Waist = Vector3.new(-12, 20, 0),
		Root = Vector3.new(-6, 6, 0),
		RightShoulder = Vector3.new(20, 0, 10),
		LeftShoulder = Vector3.new(-20, 0, 8),
		RightHip = Vector3.new(-18, 0, 0),
		LeftHip = Vector3.new(16, 0, 0),
		LeftKnee = Vector3.new(-18, 0, 0),
		Lift = Vector3.new(-0.6, -0.1, 0),
	},
}

-- R6: суставы повёрнуты иначе (ось плеча — Z сустава); правая и левая рука зеркальны.
local R6: { [string]: Pose } = {
	Rest = {},
	Aim = { ["Right Shoulder"] = Vector3.new(0, 0, 95), ["Left Shoulder"] = Vector3.new(0, 0, -15) },
	Cock = {
		["Right Shoulder"] = Vector3.new(0, 0, 200),
		["Left Shoulder"] = Vector3.new(0, 0, -70),
		RootJoint = Vector3.new(-12, 0, 0),
		Lift = Vector3.new(0.4, -0.4, 0),
	},
	Whip = {
		["Right Shoulder"] = Vector3.new(0, 0, 55),
		["Left Shoulder"] = Vector3.new(0, 0, 45),
		RootJoint = Vector3.new(16, 0, 0),
		Lift = Vector3.new(-0.9, -0.2, 0),
	},
	Follow = {
		["Right Shoulder"] = Vector3.new(0, 0, 20),
		RootJoint = Vector3.new(6, 0, 0),
		Lift = Vector3.new(-0.4, 0, 0),
	},
	Sweep = { ["Right Shoulder"] = Vector3.new(90, 0, 0), ["Left Shoulder"] = Vector3.new(0, 0, -30) },
	Crouch = {
		["Right Shoulder"] = Vector3.new(0, 0, -40),
		["Left Shoulder"] = Vector3.new(0, 0, -60),
		RootJoint = Vector3.new(-20, 0, 0),
		Lift = Vector3.new(0.3, -0.8, 0),
	},
	Hammer = { ["Right Shoulder"] = Vector3.new(90, 0, 0), ["Left Shoulder"] = Vector3.new(-90, 0, 0) },
	Overhead = {
		["Right Shoulder"] = Vector3.new(0, 0, 175),
		["Left Shoulder"] = Vector3.new(0, 0, 30),
		RootJoint = Vector3.new(10, 0, 0),
		Lift = Vector3.new(0.1, -0.3, 0),
	},
}

-- Кривые
local function smooth(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * (3 - 2 * x)
end
local function easeIn(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * x
end
local function easeOutBack(t: number): number
	local x = math.clamp(t, 0, 1) - 1
	return 1 + x * x * (2.6 * x + 1.6)
end

-- Замах по доле времени u (0…1) при Show.Windup = 1.75 с (в скобках — секунды от нажатия, как в образце): стойка
-- (0…0.43) → взмах (…0.60) → присед-замах (…0.85, держит до 0.95) → «молот» (…1.25) → рука над головой (…1.42) →
-- хлёст и выпуск (1.45) → доводка (…1.75). Release — доля, на которой Ловибум покидает руку.
local W = 1.75
ThrowPose.Release = 1.45 / W
local KEYS = {
	{ from = "Aim", to = "Aim", a = 0, b = 0.43 / W, curve = smooth },
	{ from = "Aim", to = "Sweep", a = 0.43 / W, b = 0.6 / W, curve = smooth },
	{ from = "Sweep", to = "Crouch", a = 0.6 / W, b = 0.85 / W, curve = smooth },
	{ from = "Crouch", to = "Crouch", a = 0.85 / W, b = 0.95 / W, curve = smooth },
	{ from = "Crouch", to = "Hammer", a = 0.95 / W, b = 1.25 / W, curve = smooth },
	{ from = "Hammer", to = "Overhead", a = 1.25 / W, b = 1.42 / W, curve = easeIn },
	{ from = "Overhead", to = "Whip", a = 1.42 / W, b = 1.52 / W, curve = easeIn },
	{ from = "Whip", to = "Follow", a = 1.52 / W, b = 1, curve = easeOutBack },
}

-- Поворот всего персонажа влево (градусы, по доле u): 2 оборота, рывок на старте, почти стоит в приседе-замахе,
-- второй оборот ровный, ровно 720° к выпуску (снова лицом вдоль полосы). Ключи — секунды от нажатия (образец).
local YAW = {
	{ 0.43, 0 },
	{ 0.5, 60 },
	{ 0.63, 180 },
	{ 0.77, 315 },
	{ 0.93, 360 },
	{ 1.17, 540 },
	{ 1.3, 630 },
	{ 1.45, 720 },
}
function ThrowPose.Yaw(u: number): number
	local t = u * W
	if t <= YAW[1][1] then
		return 0
	end
	for i = 2, #YAW do
		local a, b = YAW[i - 1], YAW[i]
		if t <= b[1] then
			return a[2] + (b[2] - a[2]) * smooth((t - a[1]) / (b[1] - a[1]))
		end
	end
	return 720
end

export type Handle = {
	Aim: (self: Handle, weight: number) -> (),
	Windup: (self: Handle, u: number) -> (),
	Hand: (self: Handle) -> CFrame?,
	Stop: (self: Handle) -> (),
}

-- Начать управлять позой персонажа. nil — у персонажа нет суставов.
function ThrowPose.Start(character: Model): Handle?
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root then
		return nil
	end
	local r15 = humanoid.RigType == Enum.HumanoidRigType.R15
	local set = if r15 then R15 else R6
	-- суставы: прежние Motor6D или новые AnimationConstraint — у обоих есть Transform
	local motors: { [string]: any } = {}
	for _, d in character:GetDescendants() do
		if d:IsA("Motor6D") or d:IsA("AnimationConstraint") then
			motors[d.Name] = d
		end
	end
	local lift = motors[if r15 then "Root" else "RootJoint"]
	local hand = character:FindFirstChild(if r15 then "RightHand" else "Right Arm")

	local current: Pose = {}
	local weight = 0 -- сколько позы поверх обычной анимации (плавный вход и выход)
	local function blend(a: Pose, b: Pose, t: number)
		for name in motors do
			local va, vb = a[name] or Vector3.zero, b[name] or Vector3.zero
			current[name] = va:Lerp(vb, t)
		end
		current.Lift = (a.Lift or Vector3.zero):Lerp(b.Lift or Vector3.zero, t)
	end
	blend(set.Rest, set.Rest, 0)

	local connection = RunService.Stepped:Connect(function()
		if weight <= 0 then
			return
		end
		for name, motor in motors do
			local v = current[name]
			if v and v.Magnitude > 1e-3 then
				local target = CFrame.Angles(math.rad(v.X), math.rad(v.Y), math.rad(v.Z))
				motor.Transform = motor.Transform:Lerp(target, weight)
			end
		end
		local l = current.Lift
		if lift and l and l.Magnitude > 1e-3 then
			-- сдвиг корпуса: вперёд (−Z персонажа) и вверх; у R6 корневой сустав повёрнут — оси другие
			local shift = if r15 then CFrame.new(0, l.Y, l.X) else CFrame.new(0, l.X, l.Y)
			lift.Transform = lift.Transform * CFrame.new():Lerp(shift, weight)
		end
	end)

	local handle = {} :: any
	-- Стойка у края: weight 0…1 — плавный вход.
	function handle:Aim(w: number)
		weight = math.clamp(w, 0, 1)
		blend(set.Aim, set.Aim, 0)
	end
	function handle:Windup(u: number)
		weight = 1
		for _, key in KEYS do
			if u <= key.b or key == KEYS[#KEYS] then
				blend(set[key.from], set[key.to], key.curve((u - key.a) / (key.b - key.a)))
				break
			end
		end
	end
	-- Ладонь (мир): где держится Ловибум.
	function handle:Hand(): CFrame?
		if hand and hand:IsA("BasePart") then
			return hand.CFrame * CFrame.new(0, if r15 then -0.35 else -1.1, -0.2)
		end
		return nil
	end
	function handle:Stop()
		connection:Disconnect()
		weight = 0
	end
	return handle :: Handle
end

return ThrowPose
