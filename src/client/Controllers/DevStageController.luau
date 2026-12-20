-- Сцена записей монстров D78 (только Studio с GameConfig.DevMode; записи 7–9 очереди docs/memory/RECORDING_QUEUE.md).
-- Сервер (DevTools «MonsterStage») пишет игроку атрибуты DevStage = «<предмет> <режим> <секунд> <метка> <редкость>» и DevStageAt
-- (CFrame места на земле, взгляд места — куда смотрит существо). Здесь — копия модели из ReplicatedStorage.ItemPreviews
-- в workspace.__DevStage (без столкновений, без uid — CreatureController её не трогает), клипы — CreatureAnim (покой,
-- бег), камера — своя (Scriptable, после игровой), интерфейс (свой и системный Roblox) и свой персонаж на время сцены
-- скрыты. Режимы:
--   front / 34 / side / back — развороты в покое; face — «Морда» крупно (по части глаз EyeCam); turn — оборот за
--   DevStage.Turn с; run — бег по прямой DevStage.Track стадов со скоростью опоры клипа, камера сбоку; eyes — бег, камера
--   в глазах (Attachment EyeCam). Секунд > 0 — сцена сама уберётся. Ничего не шлёт серверу.
-- Глазами — вид World/CapturePov (образец владельца: без тела в кадре, кольца по краям, шаги и крен, музыка тише).
-- Зависит от Config/GameConfig, Config/CreatureRigs, Config/Throw, Shared/CreatureAnim, Shared/MonsterSize, World/CapturePov,
-- Controllers/MusicController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local CreatureAnim = require(Shared:WaitForChild("CreatureAnim"))
local CapturePov = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("CapturePov"))
local MusicController = require(script.Parent:WaitForChild("MusicController"))
local Throw = require(Config:WaitForChild("Throw"))
local CreatureRigs = require(Config:WaitForChild("CreatureRigs")) :: any
local GameConfig = require(Config:WaitForChild("GameConfig"))
local MonsterSize = require(Shared:WaitForChild("MonsterSize"))

local S = GameConfig.DevStage
local EYES = Throw.Show.Scene.Eyes
local BIND = "DevStage"
-- угол камеры от морды (по часовой сверху): 3/4 и «Морда» — с той стороны, где за существом открытое поле, а не деревья
-- системный интерфейс Roblox, который на время сцены прячется (если был включён)
local CORE = {
	Enum.CoreGuiType.PlayerList,
	Enum.CoreGuiType.Chat,
	Enum.CoreGuiType.Backpack,
	Enum.CoreGuiType.EmotesMenu,
	Enum.CoreGuiType.Health,
}
local ANGLE = { front = 0, ["34"] = -35, side = 90, back = 180, face = -20, turn = -35 }

local DevStageController = {}

type Stage = {
	model: Model,
	root: BasePart,
	rig: any,
	motors: { [string]: Motor6D },
	out: { [string]: CFrame },
	gait: CreatureAnim.Gait,
	at: CFrame,
	mode: string,
	started: number,
	seconds: number,
	hiddenGuis: { ScreenGui },
	hiddenCore: { Enum.CoreGuiType },
	camera: CFrame?,
	pov: CapturePov.Pov?, -- глазами (вид World/CapturePov) и тихие шаги бега
	speed: number, -- бег, стад/с: скорость опоры клипа; глазами — в темпе шагов образца (CapturePov.RunRate)
	rate: number?, -- глазами: свой темп клипа бега (без пределов по скорости — стопы под телом не видны)
	lap: number, -- круг дорожки бега (новый круг — камера без сглаживания: существо вернулось к началу)
}

local current: Stage? = nil

local function stop()
	local stage = current
	current = nil
	RunService:UnbindFromRenderStep(BIND)
	if not stage then
		return
	end
	if stage.pov then
		stage.pov:End()
		if stage.mode == "eyes" then
			MusicController.Duck(1, 0, 0.3, 0.3) -- музыка обратно
		end
	end
	stage.model:Destroy()
	for _, gui in stage.hiddenGuis do
		gui.Enabled = true
	end
	for _, kind in stage.hiddenCore do
		pcall(StarterGui.SetCoreGuiEnabled, StarterGui, kind, true)
	end
	local character = Players.LocalPlayer.Character
	if character then
		for _, d in character:GetDescendants() do
			if d:IsA("BasePart") or d:IsA("Decal") then
				d.LocalTransparencyModifier = 0
			end
		end
	end
	local camera = workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Custom
	camera.FieldOfView = 70
end

-- Корень существа в момент t: место, у бега — сдвиг вдоль взгляда места, у оборота — поворот.
local function rootAt(stage: Stage, t: number): CFrame
	local half = stage.root.Size.Y / 2
	local base = stage.at * CFrame.new(0, half, 0)
	if stage.mode == "turn" then
		return base * CFrame.Angles(0, -2 * math.pi * t / S.Turn, 0)
	elseif stage.mode == "run" or stage.mode == "eyes" then
		-- бег — от обрыва в открытое поле (место смотрит к обрыву: для разворотов за существом поле)
		base *= CFrame.Angles(0, math.pi, 0)
		local speed = stage.speed
		local lap = math.floor(t * speed / S.Track)
		if lap ~= stage.lap then
			stage.lap = lap
			stage.camera = nil
		end
		local d = (t * speed) % S.Track - S.Track / 2
		return base * CFrame.new(0, 0, -d) -- лицо существа — −Z корня, место смотрит туда же
	end
	return base
end

-- Камера для режима: развороты — по углу вокруг существа на расстоянии «по кадру», «Морда» — по голове, бег — сбоку,
-- глаза — Attachment EyeCam.
local function cameraFor(stage: Stage, rootCf: CFrame): CFrame
	local tanHalf = math.tan(math.rad(S.Fov) / 2)
	local size = stage.root.Size
	local target = rootCf.Position
	local span = math.max(size.Y, size.X * 0.75)
	if stage.mode == "face" then
		local eye = stage.model:FindFirstChild("EyeCam", true)
		local head = eye and eye.Parent
		if eye and eye:IsA("Attachment") and head and head:IsA("BasePart") then
			target = eye.WorldPosition
			span = math.max(head.Size.X, head.Size.Y) / S.FaceFill
		end
	else
		span /= S.Fill
	end
	if stage.mode == "run" then
		-- сбоку и вровень с существом: камера едет рядом (сглаживание — чуть отстаёт, видно движение)
		local side = rootCf.RightVector * (span / 2 / tanHalf + size.X / 2)
		return CFrame.lookAt(rootCf.Position + side + Vector3.new(0, size.Y * 0.1, 0), rootCf.Position)
	end
	-- морда смотрит по взгляду места: 0° — камера прямо перед мордой, дальше — по кругу
	local dir = CFrame.fromAxisAngle(Vector3.yAxis, math.rad(ANGLE[stage.mode] or 0))
		:VectorToWorldSpace(stage.at.LookVector)
	local dist = span / 2 / tanHalf + math.max(size.X, size.Z) / 2
	local from = target + dir * dist + Vector3.new(0, span * 0.12, 0)
	return CFrame.lookAt(from, target)
end

local function step(dt: number)
	local stage = current
	if not stage then
		return
	end
	local t = os.clock() - stage.started
	if stage.seconds > 0 and t > stage.seconds then
		stop()
		return
	end
	local moving = stage.mode == "run" or stage.mode == "eyes"
	local speed = if moving then stage.speed else 0
	-- шаг до 0.25 с: при редких кадрах (Studio без фокуса) темп шагов не отстаёт от времени
	CreatureAnim.StepGait(
		stage.gait,
		stage.rig,
		if moving then "Flee" else "Calm",
		moving,
		speed,
		math.min(dt, 0.25),
		stage.rate
	)
	CreatureAnim.Transforms(stage.rig, 0, t, "Calm", moving, 0, stage.out, nil, stage.gait)
	for name, cf in stage.out do
		local motor = stage.motors[name]
		if motor then
			motor.Transform = cf
		end
	end
	local rootCf = rootAt(stage, t)
	stage.root.CFrame = rootCf
	local camera = workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable
	local pov = stage.pov
	if pov and stage.mode == "eyes" then
		-- глазами: вход из чёрного (Fade.Hold, затем Fade.In), камера и шаги — CapturePov, без сглаживания
		local f = EYES.Fade
		pov:SetFade(if t < f.Hold then 1 else 1 - math.clamp((t - f.Hold) / f.In, 0, 1))
		camera.FieldOfView = EYES.FovFrom
		camera.CFrame = pov:Camera(rootCf, stage.gait, t)
		return
	elseif pov then
		pov:Camera(rootCf, stage.gait, t) -- бег сбоку: только тихие шаги
	end
	local want = cameraFor(stage, rootCf)
	camera.FieldOfView = S.Fov
	-- сглаживание камеры (кроме первого кадра и разворотов в покое — там она стоит)
	local k = if stage.camera then 1 - math.exp(-math.max(dt, 1 / 240) / S.Smooth) else 1
	stage.camera = if stage.camera then stage.camera:Lerp(want, k) else want
	camera.CFrame = stage.camera :: CFrame
end

local function start(itemId: string, mode: string, seconds: number, rarity: string?)
	stop()
	local player = Players.LocalPlayer
	local at = player:GetAttribute("DevStageAt")
	local rig = CreatureRigs[itemId]
	local previews = ReplicatedStorage:WaitForChild("ItemPreviews", 10)
	local source = previews and previews:WaitForChild(MonsterSize.Preview(itemId, rarity), 10)
	if typeof(at) ~= "CFrame" or not rig or not (source and source:IsA("Model")) then
		warn(("[DevStage] нет места, скелета или модели %s"):format(itemId))
		return
	end
	local model = source:Clone()
	local root = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart")
	if not root then
		return
	end
	local motors = {}
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Anchored = d == root
		elseif d:IsA("LayerCollector") or d:IsA("ProximityPrompt") then
			d:Destroy()
		elseif d:IsA("Motor6D") then
			motors[d.Name] = d
		end
	end
	for name in root:GetAttributes() do
		root:SetAttribute(name, nil) -- без ItemUid: CreatureController эту копию не оживляет
	end
	local folder = workspace:FindFirstChild("__DevStage") or Instance.new("Folder")
	folder.Name = "__DevStage"
	folder.Parent = workspace
	model.Parent = folder
	local hidden = {}
	for _, gui in player:WaitForChild("PlayerGui"):GetChildren() do
		if gui:IsA("ScreenGui") and gui.Enabled then
			gui.Enabled = false
			table.insert(hidden, gui)
		end
	end
	local hiddenCore = {}
	for _, kind in CORE do
		local ok, on = pcall(StarterGui.GetCoreGuiEnabled, StarterGui, kind)
		if ok and on then
			pcall(StarterGui.SetCoreGuiEnabled, StarterGui, kind, false)
			table.insert(hiddenCore, kind)
		end
	end
	local character = player.Character
	if character then
		for _, d in character:GetDescendants() do
			if d:IsA("BasePart") or d:IsA("Decal") then
				d.LocalTransparencyModifier = 1
			end
		end
	end
	current = {
		model = model,
		root = root,
		rig = rig,
		motors = motors,
		out = {},
		gait = CreatureAnim.NewGait(0),
		at = at,
		mode = mode,
		started = os.clock(),
		seconds = seconds,
		hiddenGuis = hidden,
		hiddenCore = hiddenCore,
		camera = nil,
		pov = nil,
		speed = 0,
		rate = nil,
		lap = 0,
	}
	local stage = current :: Stage
	local base = (rig.ClipSpeed and rig.ClipSpeed.run) or 4
	-- темп клипа: глазами — шаги как в образце (2.55 в секунду), сбоку — опора клипа (темп 1); стопы не скользят
	stage.rate = if mode == "eyes" then CapturePov.RunRate(rig) else nil
	stage.speed = base * (stage.rate or 1)
	if mode == "eyes" or mode == "run" then
		-- модель в покое (Transform суставов ещё не трогали): CapturePov замеряет точку глаз сейчас
		stage.pov = CapturePov.Begin(model, rig, mode == "run")
		if mode == "eyes" then
			stage.pov:SetFade(1)
			MusicController.Duck(EYES.Duck, if seconds > 0 then seconds else 3600, 0.2, 0.4)
		end
	end
	RunService:BindToRenderStep(BIND, Enum.RenderPriority.Last.Value + 1, step)
end

function DevStageController.Init()
	if not (RunService:IsStudio() and GameConfig.DevMode) then
		return
	end
	local player = Players.LocalPlayer
	player:GetAttributeChangedSignal("DevStage"):Connect(function()
		local line = player:GetAttribute("DevStage")
		if type(line) ~= "string" then
			stop()
			return
		end
		local words = string.split(line, " ")
		task.spawn(
			start,
			words[1],
			words[2] or "front",
			tonumber(words[3]) or 0,
			if words[5] ~= "" then words[5] else nil
		)
	end)
end

return DevStageController
