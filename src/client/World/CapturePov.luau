-- Бег глазами монстра (D79, план §3.2) — по образцу владельца (видео 2026-11-29, 54–58 с; числа —
-- Throw.Show.Scene.Eyes, края экрана — UITokens.Throw.PovVignette). Экран чистый: тела монстра в кадре нет, интерфейс
-- прячет вызывающий. Камера — на высоте глаз самого монстра (Attachment EyeCam его скелета, замер в покое при Begin;
-- без EyeCam — EyeShare высоты корня), смотрит туда, куда он бежит, и чуть вниз. На каждом шаге (метки «касается
-- земли» клипа бега, без клипа — Steps в секунду) — тихий «тук» и короткий провал камеры, поверх — медленный крен;
-- края экрана темнеют кольцами (ступенями), вход — через чёрное (SetFade). Ничего не шлёт серверу и не трогает
-- игровую камеру — CFrame отдаёт вызывающему (сцена поимки, сцена записей DevStageController).
-- Зависит от Config/Throw, Config/GameConfig, Config/UITokens, Shared/BossClips, Util/SoundBus.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local BossClips = require(Shared:WaitForChild("BossClips"))
local GameConfig = require(Config:WaitForChild("GameConfig"))
local Throw = require(Config:WaitForChild("Throw"))
local UITokens = require(Config:WaitForChild("UITokens"))
local SoundBus = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("SoundBus"))

local E = Throw.Show.Scene.Eyes
local SOUNDS = GameConfig.Sounds.Capture :: any
local VOLUME = (GameConfig.Sounds.CaptureVolume :: any).Step or 0.35
local STROKE = 4000 -- толщина кольца, px: от его внутреннего края до любого угла экрана
local DIP_IN, DIP_OUT = 0.06, 0.25 -- провал камеры на шаге: вниз и обратно, с

local CapturePov = {}

export type Pov = {
	SetFade: (self: Pov, alpha: number) -> (),
	Camera: (self: Pov, rootCf: CFrame, gait: any?, now: number, target: Vector3?) -> CFrame,
	EyeHeight: number,
	OnStep: (() -> ())?, -- зовётся на каждом шаге (пульс краёв экрана ступени — World/CaptureGrade)
	End: (self: Pov) -> (),
}

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

-- Края экрана ступенями: кольцо на ступень — окружность радиуса ступени с толстой обводкой наружу (до любого угла),
-- тёмная доля каждой — чтобы произведение долей дало яркость образца на этом радиусе.
local function buildOverlay(): (ScreenGui, Frame)
	local gui = Instance.new("ScreenGui")
	gui.Name = "CapturePov"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 50
	local rings = {}
	local before = 1
	for _, step in UITokens.Throw.PovVignette do
		local radius, bright = step[1], step[2]
		local frame = Instance.new("Frame")
		frame.AnchorPoint = Vector2.new(0.5, 0.5)
		frame.Position = UDim2.fromScale(0.5, 0.5)
		frame.BackgroundTransparency = 1
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = frame
		local stroke = Instance.new("UIStroke")
		stroke.Thickness = STROKE
		stroke.Color = Color3.new(0, 0, 0)
		stroke.Transparency = math.clamp(bright / before, 0, 1) -- тёмная доля ступени = 1 − bright / before
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.BorderStrokePosition = Enum.BorderStrokePosition.Outer
		stroke.Parent = frame
		frame.Parent = gui
		table.insert(rings, { frame = frame, radius = radius })
		before = bright
	end
	local function layout()
		local w = gui.AbsoluteSize.X
		for _, ring in rings do
			-- обводка рисуется наружу от края (BorderStrokePosition.Outer): край круга — на радиусе ступени
			local d = 2 * ring.radius * w / 2
			ring.frame.Size = UDim2.fromOffset(d, d)
		end
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout)
	local black = Instance.new("Frame")
	black.Name = "Fade"
	black.Size = UDim2.fromScale(1, 1)
	black.BackgroundColor3 = Color3.new(0, 0, 0)
	black.BackgroundTransparency = 1
	black.BorderSizePixel = 0
	black.ZIndex = 10
	black.Parent = gui
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	layout()
	return gui, black
end

-- Моменты касания земли ногами в клипе бега rig (секунды цикла, без повторов: у рыси две ноги ставятся разом — один
-- «тук»; кулаки не в счёт).
function CapturePov.Contacts(rig: any): { number }
	local clip = BossClips.Get(rig, "run")
	local times: { number } = {}
	for name, at in clip.events do
		-- шаги — ноги; кулаки Автомата (опора при беге «как горилла») не стучат шагом
		if
			string.find(name, "касается земли", 1, true) and not string.find(name, "кулак", 1, true)
		then
			local seen = false
			for _, t in times do
				seen = seen or math.abs(t - at) < 1e-3
			end
			if not seen then
				table.insert(times, at)
			end
		end
	end
	table.sort(times)
	return times
end

-- Темп клипа бега rig, при котором шаги идут Eyes.Steps раз в секунду (как в образце): касаний за цикл / длина цикла.
function CapturePov.RunRate(rig: any): number
	if not (rig and rig.Clips) then
		return 1
	end
	local contacts = #CapturePov.Contacts(rig)
	local perSecond = contacts / BossClips.Get(rig, "run").duration
	return if perSecond > 0 then E.Steps / perSecond else 1
end

-- Начать вид глазами монстра model (в покое: суставы без Transform — точка глаз замеряется сейчас). rig — его скелет
-- (Config/CreatureRigs), nil — без клипа: шаги по Eyes.Steps. stepsOnly — только тихие шаги (бег сбоку): тело видно,
-- экран без колец и чёрного.
function CapturePov.Begin(model: Model, rig: any?, stepsOnly: boolean?): Pov
	local root = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart") :: BasePart
	local eye = model:FindFirstChild("EyeCam", true)
	-- точка глаз в осях корня (высота — своя у каждого монстра)
	local eyeLocal = if eye and eye:IsA("Attachment")
		then root.CFrame:PointToObjectSpace(eye.WorldPosition)
		else Vector3.new(0, -root.Size.Y / 2 + E.EyeShare * root.Size.Y, -root.Size.Z / 2)
	local height = eyeLocal.Y + root.Size.Y / 2 -- высота глаз над низом монстра
	local hidden: { BasePart } = {}
	if not E.ShowBody and not stepsOnly then
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") and d.LocalTransparencyModifier < 1 then
				d.LocalTransparencyModifier = 1
				table.insert(hidden, d)
			end
		end
	end
	local gui, black
	if not stepsOnly then
		gui, black = buildOverlay()
	end
	-- шаги: метки «касается земли» клипа бега (по часам походки), иначе — Steps в секунду
	local events: { number }, duration = {}, 0
	if rig and rig.Clips then
		local clip = BossClips.Get(rig, "run")
		duration = clip.duration
		events = CapturePov.Contacts(rig)
	end
	local taps = {}
	if SOUNDS.Step and SOUNDS.Step ~= "" then
		for i, region in SOUNDS.StepRegions or { { 0, 0.1 } } do
			local s = Instance.new("Sound")
			s.Name = "PovStep" .. i
			s.SoundId = SOUNDS.Step
			s.Volume = VOLUME
			s.PlaybackSpeed = SOUNDS.StepSpeed or 1
			s.PlaybackRegionsEnabled = true
			s.PlaybackRegion = NumberRange.new(region[1], region[2])
			s.SoundGroup = SoundBus.Group()
			s.Parent = SoundService
			table.insert(taps, s)
		end
	end
	local state = {
		lastPhase = nil :: number?,
		lastStep = -math.huge,
		lastClock = 0,
		count = 0,
	}
	local pov = {}
	pov.OnStep = nil :: (() -> ())?
	local function step(now: number)
		state.lastStep = now
		state.count += 1
		local s = taps[(state.count - 1) % math.max(#taps, 1) + 1]
		if s then
			s.TimePosition = s.PlaybackRegion.Min
			s:Play()
		end
		local hook = pov.OnStep
		if hook then
			hook()
		end
	end

	pov.EyeHeight = height
	function pov.SetFade(_self: Pov, alpha: number)
		if black then
			black.BackgroundTransparency = 1 - math.clamp(alpha, 0, 1)
		end
	end
	-- target — точка, которая всё время в середине кадра (Ловибум в сцене поимки); без неё — взгляд по бегу на Pitch
	function pov.Camera(_self: Pov, rootCf: CFrame, gait: any?, now: number, target: Vector3?): CFrame
		-- шаги
		if #events > 0 and gait and gait.weight.run > 0.5 then
			local phase = gait.clock.run % duration
			local last = state.lastPhase
			if last then
				for _, at in events do
					local crossed = if phase >= last then (at > last and at <= phase) else (at > last or at <= phase)
					if crossed then
						step(now)
					end
				end
			end
			state.lastPhase = phase
		elseif #events == 0 and E.Steps > 0 then
			local k = math.floor(now * E.Steps)
			if k ~= state.lastClock then
				state.lastClock = k
				step(now)
			end
		end
		-- провал на шаге и крен
		local since = now - state.lastStep
		local dip = if since < DIP_IN then smooth(since / DIP_IN) else 1 - smooth((since - DIP_IN) / DIP_OUT)
		local pos = rootCf:PointToWorldSpace(eyeLocal) - Vector3.new(0, E.Bob * height * dip, 0)
		local look: Vector3
		if target and (target - pos).Magnitude > 1e-3 then
			look = (target - pos).Unit
		else
			local flat = Vector3.new(rootCf.LookVector.X, 0, rootCf.LookVector.Z)
			flat = if flat.Magnitude > 1e-3 then flat.Unit else Vector3.zAxis
			local pitch = math.rad(E.Pitch)
			look = flat * math.cos(pitch) + Vector3.new(0, math.sin(pitch), 0)
		end
		local roll = math.rad(E.Roll) * math.sin(2 * math.pi * now / E.RollPeriod)
		return CFrame.lookAt(pos, pos + look) * CFrame.Angles(0, 0, roll)
	end
	function pov.End(_self: Pov)
		for _, part in hidden do
			part.LocalTransparencyModifier = 0
		end
		for _, s in taps do
			s:Destroy()
		end
		if gui then
			gui:Destroy()
		end
	end
	return pov :: any
end

-- Высота глаз монстра над его низом (сцена поимки: камера и подбор кадра).
function CapturePov.Height(model: Model): number
	local root = model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart") :: BasePart
	local eye = model:FindFirstChild("EyeCam", true)
	if eye and eye:IsA("Attachment") then
		return root.CFrame:PointToObjectSpace(eye.WorldPosition).Y + root.Size.Y / 2
	end
	return E.EyeShare * root.Size.Y
end

return CapturePov
