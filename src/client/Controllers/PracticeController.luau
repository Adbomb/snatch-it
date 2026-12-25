-- Учебная Судная ночь (D119 п. 6): маленькая сцена перед карточкой на шаге 5 обучения — только на экране этого игрока.
-- Воришка идёт к его музею, игрок бежит к воротам, закрывает дверь щитом, бьёт вора — монстр спасён. Ничего не решает и
-- не шлёт серверу: монеты, предметы и защита не меняются, другие игроки ничего не видят.
-- Ход и что включено на каждой ступени — Shared/PracticeRules; здесь — картинка: apply приводит экран к Look ступени.
-- Stop — единственный выход: гасит небо, отпускает щит и удар, убирает модели и линию; звать можно сколько угодно раз.
-- Сцену обрывают: «Skip» (TutorialController), смерть, пушка, To Cannon (любой перенос), полёт и поимка, выход, начало
-- подготовки и Судной ночи.
-- Дверь — копия ReplicatedStorage.RaidProps.Door, воришка — ReplicatedStorage.ItemPreviews (кладёт GuideService).
-- Числа — GameConfig.Practice, места в осях участка — MuseumSet.Practice.
-- Зависит от Shared/PracticeRules, Shared/GameTime, Config/GameConfig, Config/MuseumSet, UI/MenuHud, World/RaidSky,
-- World/CaptureFx, Controllers/ThiefMarkerController, Controllers/PvpController, Controllers/MuseumCameraController,
-- Shared/KnockStars.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local KnockStars = require(Shared:WaitForChild("KnockStars"))
local MuseumSet = require(Shared:WaitForChild("Config"):WaitForChild("MuseumSet"))
local PracticeRules = require(Shared:WaitForChild("PracticeRules"))
local Client = script.Parent.Parent
local MenuHud = require(Client:WaitForChild("UI"):WaitForChild("MenuHud"))
local CaptureFx = require(Client:WaitForChild("World"):WaitForChild("CaptureFx"))
local RaidSky = require(Client:WaitForChild("World"):WaitForChild("RaidSky"))
local MuseumCameraController = require(script.Parent:WaitForChild("MuseumCameraController"))
local PvpController = require(script.Parent:WaitForChild("PvpController"))
local ThiefMarkerController = require(script.Parent:WaitForChild("ThiefMarkerController"))

local cfg = GameConfig.Practice
local SPOT = MuseumSet.Practice
local DOOR = GameConfig.Defense.Door
local BIND = "PracticeNight"
local TURN = "PracticeTurn"
local YAW = math.rad(cfg.Yaw)
local player = Players.LocalPlayer

local PracticeController = {}

type Thief = { model: Model, root: BasePart, joints: any, marker: BillboardGui?, z: number, y: number, back: number }
type Scene = {
	rules: PracticeRules.State,
	input: PracticeRules.Input,
	look: PracticeRules.Look,
	origin: CFrame, -- вход музея: середина фасада на полу, наружу −Z
	folder: Folder,
	gate: BasePart,
	door: Model?,
	thief: Thief?,
	connections: { RBXScriptConnection },
	changed: () -> (),
	clock: number,
	last: Vector3?, -- где игрок был в прошлом кадре
}

local scene: Scene? = nil

local function myPlot(): Model?
	local world = workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("OwnerUserId") == player.UserId then
			return plot :: Model
		end
	end
	return nil
end

local function away(): boolean
	return player:GetAttribute("InCannon") == true
		or player:GetAttribute("InFlight") == true
		or player:GetAttribute("Catching") ~= nil
end

local function doorSource(): Model?
	local props = ReplicatedStorage:FindFirstChild("RaidProps")
	return props and props:FindFirstChild("Door") :: Model?
end

local function thiefSource(): Model?
	local previews = ReplicatedStorage:FindFirstChild("ItemPreviews")
	return previews and previews:FindFirstChild(cfg.Thief) :: Model?
end

-- ── воришка ─────────────────────────────────────────────────────────────────────────────────────────────────────────

local function makeThief(s: Scene): Thief?
	local source = thiefSource()
	if not source then
		return nil
	end
	local model = source:Clone()
	local root = model.PrimaryPart
	if not root then
		return nil
	end
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Anchored = d == root
		elseif d:IsA("LayerCollector") or d:IsA("ProximityPrompt") then
			d:Destroy()
		end
	end
	for name in root:GetAttributes() do
		root:SetAttribute(name, nil) -- без ItemUid: CreatureController эту копию не оживляет
	end
	model:ScaleTo(model:GetScale() * SPOT.Height / root.Size.Y)
	-- обводка видна сквозь дверь; свет — ещё и там, где обводку графика не рисует
	local glow = Instance.new("Highlight")
	glow.FillColor, glow.FillTransparency = cfg.Glow.Color, cfg.Glow.Fill
	glow.OutlineColor, glow.OutlineTransparency = cfg.Glow.Edge, 0
	glow.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
	glow.Parent = model
	local light = Instance.new("PointLight")
	light.Color, light.Brightness, light.Range = cfg.Glow.Edge, cfg.Glow.Light, cfg.Glow.Range
	light.Shadows = false
	light.Parent = root
	model.Name = "Thief"
	model.Parent = s.folder
	return {
		model = model,
		root = root,
		joints = CaptureFx.Joints(model, cfg.Thief),
		marker = ThiefMarkerController.Show(model, SPOT.Label),
		z = SPOT.From,
		y = 0,
		back = 0,
	}
end

-- Высота земли на дорожке перед воротами (оси участка): крыльцо и ступени — лучом.
local function ground(s: Scene, z: number): number
	local params = RaycastParams.new()
	local skip: { Instance } = { s.folder }
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(skip, other.Character)
		end
	end
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = skip
	local from = s.origin * Vector3.new(SPOT.Lane, SPOT.Height + 1, z)
	local hit = workspace:Raycast(from, Vector3.new(0, -SPOT.Drop, 0), params)
	return if hit then s.origin:PointToObjectSpace(hit.Position).Y else 0
end

local function stepThief(s: Scene, t: Thief, dt: number)
	local rules = s.rules
	local before = t.z
	local lean = CFrame.identity
	if rules.stage == "Close" then
		t.z = SPOT.From + (SPOT.Near - SPOT.From) * math.min(rules.time / cfg.DoorWait, 1) -- подкрадывается
	elseif rules.stage == "Rush" then
		local left = math.max(cfg.RushTime - rules.time, dt)
		t.z += (SPOT.Stop - t.z) * math.min(dt / left, 1)
	elseif rules.stage == "Won" and rules.fled then
		t.z -= SPOT.Flee * dt
	elseif rules.stage == "Won" then
		lean = CFrame.Angles(0, 0, math.rad(90) * math.min(rules.time / cfg.Fall, 1)) -- упал на бок
	elseif rules.stage == "Hit" then
		-- упирается в дверь: короткие толчки, после удара — назад
		t.back *= math.exp(-dt * cfg.Push.Return)
		t.z = SPOT.Stop - (math.abs(math.sin(s.clock * cfg.Push.Rate)) * cfg.Push.Depth + t.back) * SPOT.Height
	end
	local moved = math.abs(t.z - before) / math.max(dt, 1 / 240)
	t.y += (ground(s, t.z) - t.y) * math.min(1, dt * 12)
	if rules.stage == "Hit" then
		t.joints:Pose(s.clock, 0.8)
	elseif rules.stage == "Won" and not rules.fled then
		t.joints:Pose(s.clock, 0)
	else
		t.joints:Run(s.clock, dt, moved)
	end
	local fled = rules.stage == "Won" and rules.fled
	local half = if lean == CFrame.identity then t.root.Size.Y / 2 else t.root.Size.X / 2
	t.root.CFrame = s.origin
		* CFrame.new(SPOT.Lane, t.y + half, t.z)
		* CFrame.Angles(0, if fled then 0 else math.pi, 0) -- лицом к музею; убегает — от него
		* lean
end

-- ── дверь ───────────────────────────────────────────────────────────────────────────────────────────────────────────

local function makeDoor(s: Scene): Model?
	local source = doorSource()
	if not source then
		return nil
	end
	local model = source:Clone()
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local clear = if part.Name == "Panel" then cfg.DoorClear else cfg.DoorEdge
			part.Transparency = math.max(part.Transparency, clear)
			part.CanQuery = false
		end
	end
	model.Parent = s.folder
	return model
end

-- Дверь падает на Rush и поднимается на Won.
local function stepDoor(s: Scene, model: Model)
	local rules = s.rules
	local up = 0
	if rules.stage == "Rush" then
		up = 1 - math.min(rules.time / cfg.DoorFall, 1)
		up *= up
	elseif rules.stage == "Won" then
		up = math.clamp((rules.time - (cfg.WonHold - cfg.DoorFall)) / cfg.DoorFall, 0, 1)
	end
	model:PivotTo(s.origin * CFrame.new(0, up * DOOR.Size.Y, DOOR.At.Z))
end

-- ── камера ──────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Один раз повернуть камеру к ворам: плавно за Turn секунд, расстояние до игрока прежнее; дальше камера снова его.
local function turnCamera(s: Scene)
	local started = os.clock()
	local first = workspace.CurrentCamera.CFrame.LookVector
	local want = s.origin:VectorToWorldSpace(Vector3.new(math.sin(YAW), -cfg.LookDown, -math.cos(YAW))).Unit
	RunService:UnbindFromRenderStep(TURN)
	RunService:BindToRenderStep(TURN, Enum.RenderPriority.Camera.Value + 1, function()
		local camera = workspace.CurrentCamera
		local u = math.clamp((os.clock() - started) / cfg.Turn, 0, 1)
		if u >= 1 or scene ~= s or camera.CameraType ~= Enum.CameraType.Custom then
			RunService:UnbindFromRenderStep(TURN)
		end
		if scene ~= s or camera.CameraType ~= Enum.CameraType.Custom then
			return
		end
		local from = CFrame.lookAt(Vector3.zero, first)
		local look = from:Lerp(CFrame.lookAt(Vector3.zero, want), u * u * (3 - 2 * u)).LookVector
		local focus = camera.Focus.Position
		local distance = (camera.CFrame.Position - focus).Magnitude
		camera.CFrame = CFrame.lookAt(focus - look * distance, focus)
	end)
end

-- ── сцена ───────────────────────────────────────────────────────────────────────────────────────────────────────────

-- Снять метку THIEF: вор повержен или сцена кончилась.
local function unmark(s: Scene)
	local thief = s.thief
	if thief and thief.marker then
		thief.marker:Destroy()
		thief.marker = nil
	end
end

-- Привести экран к виду ступени: включить нужное, выключить лишнее.
local function apply(s: Scene)
	local look = PracticeRules.Look(s.rules.stage)
	local before = s.look
	s.look = look
	if look.sky ~= before.sky then
		RaidSky.Hold("Practice", if look.sky then 1 else 0)
	end
	if look.guard ~= before.guard then
		MenuHud.Override("Defense", if look.guard then PracticeController.Press else nil)
	end
	if look.shield ~= before.shield then
		MenuHud.Pulse("Defense", look.shield)
	end
	if look.hit ~= before.hit then
		PvpController.SetPractice(if look.hit then PracticeController.Hit else nil)
	end
	if look.thief and not s.thief then
		s.thief = makeThief(s)
		MuseumCameraController.Watch(if s.thief then s.thief.root else nil) -- фонари у входа его не закрывают
	end
	if look.door and not s.door then
		s.door = makeDoor(s)
	end
end

function PracticeController.Stop()
	local s = scene
	if not s then
		return
	end
	scene = nil
	RunService:UnbindFromRenderStep(BIND)
	RunService:UnbindFromRenderStep(TURN)
	for _, connection in s.connections do
		connection:Disconnect()
	end
	s.rules.stage = nil
	apply(s) -- Look(nil): небо, щит и удар — как до сцены
	unmark(s)
	MuseumCameraController.Watch(nil)
	s.folder:Destroy()
	s.changed()
end

-- Закрыть дверь: нажат щит меню (дверь уже закрыта — ничего).
function PracticeController.Press()
	if scene then
		scene.input.pressed = true
	end
end

-- Удар игрока (кнопка Hit или клик, PvpController): засчитан, если воришка рядом.
function PracticeController.Hit()
	local s = scene
	local thief = s and s.thief
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not s or not thief or not root then
		return
	end
	local near = (root.Position - thief.root.Position).Magnitude <= SPOT.Hit
	if near then
		s.input.hits += 1
		thief.back = cfg.Push.Knock
	end
	local knocked = near and s.input.hits >= cfg.Hits
	PvpController.ShowPractice(if near then thief.model else nil, knocked)
	if knocked then
		unmark(s)
		KnockStars.Add(thief.root, math.huge, SPOT.Height * cfg.StarsAt)
	end
end

local function step(dt: number)
	local s = scene
	if not s then
		return
	end
	s.clock += dt
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		if s.last and (root.Position - s.last).Magnitude > cfg.Jump and s.clock > cfg.Settle then
			PracticeController.Stop() -- перенесли: To Cannon, возрождение
			return
		end
		s.last = root.Position
	end
	if root and s.rules.stage == "Run" then
		-- у ворот — внутри музея: дверь закроется перед игроком, а не за ним
		local at = s.origin:PointToObjectSpace(root.Position)
		local flat = Vector2.new(at.X, at.Z - SPOT.Gate).Magnitude
		s.input.near = flat <= SPOT.Reach and at.Z > DOOR.At.Z + 1
	end
	if PracticeRules.Step(cfg, s.rules, dt, s.input) then
		local stage = s.rules.stage
		if not stage then
			PracticeController.Stop()
			return
		end
		apply(s)
		if stage == "Close" then
			turnCamera(s)
		end
		s.changed()
	end
	if s.thief then
		stepThief(s, s.thief, dt)
	end
	if s.door then
		stepDoor(s, s.door)
	end
end

-- Начать сцену. changed — сменилась строка или сцена кончилась (Current() == nil). false — сцены не будет: скоро
-- подготовка, идёт Судная ночь, игрок в пушке, моделей ещё нет.
function PracticeController.Start(changed: () -> ()): boolean
	PracticeController.Stop()
	local plot = myPlot()
	local origin = plot and plot:GetAttribute("FloorOrigin")
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if
		not PracticeRules.CanStart(cfg, GameTime.Now())
		or typeof(origin) ~= "CFrame"
		or not humanoid
		or humanoid.Health <= 0
		or away()
		or not doorSource()
		or not thiefSource()
	then
		return false
	end
	local folder = Instance.new("Folder")
	folder.Name = "__PracticeNight"
	folder.Parent = workspace
	local gate = Instance.new("Part")
	gate.Name = "Gate"
	gate.Anchored = true
	gate.CanCollide = false
	gate.CanQuery = false
	gate.CanTouch = false
	gate.Transparency = 1
	gate.Size = Vector3.one
	gate.CFrame = origin * CFrame.new(0, 0.5, SPOT.Gate)
	gate.Parent = folder
	local s: Scene = {
		rules = PracticeRules.New(),
		input = { near = false, pressed = false, hits = 0 },
		look = PracticeRules.Look(nil),
		origin = origin,
		folder = folder,
		gate = gate,
		door = nil,
		thief = nil,
		connections = {},
		changed = changed,
		clock = 0,
		last = nil,
	}
	scene = s
	local stop = PracticeController.Stop
	local list = s.connections
	table.insert(list, humanoid.Died:Connect(stop))
	table.insert(list, player.CharacterRemoving:Connect(stop))
	table.insert(
		list,
		ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(function()
			local phase = ReplicatedStorage:GetAttribute("Phase")
			if phase == "Preparation" or phase == "DoomNight" then
				stop()
			end
		end)
	)
	for _, name in { "InCannon", "InFlight", "Catching" } do
		table.insert(
			list,
			player:GetAttributeChangedSignal(name):Connect(function()
				if away() then
					stop()
				end
			end)
		)
	end
	apply(s)
	RunService:BindToRenderStep(BIND, Enum.RenderPriority.Last.Value, step)
	return true
end

-- Строка и цель линии нынешней ступени; nil — сцены нет.
function PracticeController.Current(): { text: string, target: BasePart? }?
	local s = scene
	if not s or not s.look.text then
		return nil
	end
	return { text = s.look.text, target = if s.look.line then s.gate else nil }
end

return PracticeController
