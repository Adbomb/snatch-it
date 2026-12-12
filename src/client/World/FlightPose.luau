-- Поза игрока в стволе и в полёте из пушки (D101 шаг 9): руки вытянуты вперёд над головой, Ловибум в ладонях, ноги
-- прямые — «как супергерой». Корень ставит сервер (лёжа головой к дулу, в полёте — головой по ходу, лицом вниз);
-- здесь только суставы (Transform у Motor6D или AnimationConstraint) каждый шаг физики поверх обычной анимации, с
-- плавным входом. Работает и у своего персонажа, и у чужих (поза не передаётся по сети — каждый клиент ставит сам).
-- R15 — полная поза, R6 — руки и голова. Вторая поза — «Hold» (D101 шаг 10): после приземления игрок стоит и держит
-- Ловибум перед грудью двумя руками — к нему бежит монстр, в нём раскрытие и втягивание. Ни от чего не зависит.

local RunService = game:GetService("RunService")

local FlightPose = {}

type Pose = { [string]: Vector3 } -- сустав → углы (градусы) вокруг X, Y, Z

-- R15 (как в World/ThrowPose): X+ — рука и нога вперёд; плечо 180 — рука над головой (вдоль корпуса к макушке).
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

-- Стоя с Ловибумом перед грудью (Hold): руки вперёд и вниз, чуть согнуты, кисти по бокам шара — шар на уровне груди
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

local FADE = 0.18 -- секунды входа позы

export type Handle = {
	Hold: (self: Handle) -> CFrame?,
	Stop: (self: Handle) -> (),
}

-- Начать позу: kind «Fly» (по умолчанию — ствол и полёт) или «Hold» (стоя с Ловибумом). nil — у персонажа нет
-- суставов.
function FlightPose.Start(character: Model, kind: string?): Handle?
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not humanoid or not root or not root:IsA("BasePart") then
		return nil
	end
	local r15 = humanoid.RigType == Enum.HumanoidRigType.R15
	local hold = kind == "Hold"
	local pose = if hold then (if r15 then HOLD_R15 else HOLD_R6) elseif r15 then R15 else R6
	local motors: { [string]: any } = {}
	for _, d in character:GetDescendants() do
		if (d:IsA("Motor6D") or d:IsA("AnimationConstraint")) and pose[d.Name] then
			motors[d.Name] = d
		end
	end
	local right = character:FindFirstChild(if r15 then "RightHand" else "Right Arm")
	local left = character:FindFirstChild(if r15 then "LeftHand" else "Left Arm")
	local started = os.clock()
	local connection = RunService.Stepped:Connect(function()
		local weight = math.clamp((os.clock() - started) / FADE, 0, 1)
		for name, motor in motors do
			local v = pose[name]
			local target = CFrame.Angles(math.rad(v.X), math.rad(v.Y), math.rad(v.Z))
			motor.Transform = motor.Transform:Lerp(target, weight)
		end
	end)

	local handle = {} :: any
	-- Где Ловибум: в полёте — между ладонями, чуть дальше их по рукам (к макушке), «вверх» — от спины; стоя (Hold) —
	-- между ладонями чуть впереди них, «вверх» — к небу.
	function handle:Hold(): CFrame?
		if not (right and left and right:IsA("BasePart") and left:IsA("BasePart")) then
			return nil
		end
		if hold then
			local cf = (root :: BasePart).CFrame
			local at = (right.Position + left.Position) / 2 + cf.LookVector * (if r15 then 0.45 else 0.9)
			return CFrame.lookAt(at, at + cf.LookVector)
		end
		local up = (root :: BasePart).CFrame.UpVector -- вдоль корпуса к голове (по ходу полёта)
		local mid = (right.Position + left.Position) / 2
		local reach = if r15 then 0.7 else 1.4
		return CFrame.lookAt(mid + up * reach, mid + up * (reach + 1), -(root :: BasePart).CFrame.LookVector)
	end
	function handle:Stop()
		connection:Disconnect()
	end
	return handle :: Handle
end

return FlightPose
