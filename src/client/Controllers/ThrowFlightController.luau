-- Пушки и чужие полёты (D75, D101 шаг 9, D102) — у каждого клиента. Каждый кадр: вид всех цирковых пушек (заряд по
-- атрибутам модели — World/CannonShot); пушка появилась у игрока на полосе или исчезает — облачко дыма (D102).
-- Событие ThrowFlight приходит от сервера всем: у пушки бросавшего — выстрел
-- (откат, кольца, дым, искры; звук — только у чужой, свой играет ThrowController). Чужой полёт: игрок летит сам —
-- корень ставится у себя каждый кадр по тому же плану, что ведёт сервер (Shared/FlightPath: дуга, откат, отскок;
-- время — от вылета по часам сервера), поэтому плавно, без рывков сети; поза руками вперёд с Ловибумом в ладонях
-- (World/FlightPose), белый след и ник над игроком; на ударе Ловибум выпадает вперёд и недолго лежит. Свой полёт
-- показывает Controllers/ThrowController.
-- Зависит от LovibumModel, FlightPose, CannonShot, Shared/FlightPath, Config/GameConfig, Config/LovibumRigs, Config/UITokens, Remotes.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local UITokens = require(Config:WaitForChild("UITokens"))
local LovibumRigs = require(Config:WaitForChild("LovibumRigs"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local FlightPath = require(Shared:WaitForChild("FlightPath"))

local Client = script.Parent.Parent
local World = Client:WaitForChild("World")
local LovibumModel = require(World:WaitForChild("LovibumModel"))
local FlightPose = require(World:WaitForChild("FlightPose"))
local CannonShot = require(World:WaitForChild("CannonShot"))

local Show = GameConfig.Throw.Show
local CannonShow = GameConfig.Throw.Cannon.Show
local player = Players.LocalPlayer

local ThrowFlightController = {}

local MAX = 12 -- полётов одновременно (как шкал на сервере)
local REST = 1.4 -- секунд Ловибум лежит после приземления
local NICK = Vector2.new(140, 30) -- плашка ника, пикселей
local TAG = "Cannon" -- World/Models/Cannon.Tag

type Flight = {
	root: BasePart,
	pose: FlightPose.Handle?,
	model: Model,
	carrier: BasePart,
	kind: string,
	plan: FlightPath.Plan,
	at: number,
	t: number, -- время показа (догоняет часы сервера: FlightPath.CatchUp)
	stand: number,
	drop: { floor: Vector3, rest: Vector3 }?,
}

local flights: { Flight } = {}
local shots: { (number) -> boolean } = {} -- выстрелы пушек
local folder: Folder? = nil
local clock = 0

local function holder(): Folder
	if not folder or not folder.Parent then
		local f = Instance.new("Folder")
		f.Name = "ThrowFlights"
		f.Parent = workspace
		folder = f
	end
	return folder :: Folder
end

-- Выстрел у пушки бросавшего (у всех; звук — только у чужой).
local function fire(payload: any)
	local c = payload.cannon
	local model = c.cannon -- D102: сама модель пушки (сервер ставит её игроку)
	if typeof(model) ~= "Instance" or not model:IsA("Model") or typeof(c.from) ~= "Vector3" then
		return
	end
	local spot: Instance? = nil
	if payload.user ~= player.UserId then
		local a = Instance.new("Attachment")
		a.WorldPosition = c.from
		a.Parent = workspace.Terrain
		task.delay(6, function()
			a:Destroy()
		end)
		spot = a
	end
	local step = CannonShot.Fire(model, c.from, holder(), spot)
	if step then
		table.insert(shots, step)
	end
end

-- След и ник — на невидимой детали, которая идёт за летящим.
local function carrierFor(name: string, parent: Instance): BasePart
	local carrier = Instance.new("Part")
	carrier.Name = "Carrier"
	carrier.Transparency = 1
	carrier.Size = Vector3.new(0.5, 0.5, 0.5)
	carrier.Anchored = true
	carrier.CanCollide = false
	carrier.CanQuery = false
	carrier.CanTouch = false
	carrier.CastShadow = false
	carrier.Parent = parent
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Position, a1.Position = Vector3.new(0, 0.9, 0), Vector3.new(0, -0.9, 0)
	a0.Parent, a1.Parent = carrier, carrier
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = a0, a1
	trail.Lifetime = 0.4
	trail.LightEmission = 1
	trail.Color = ColorSequence.new(Color3.new(1, 1, 1))
	trail.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.2), NumberSequenceKeypoint.new(1, 1) })
	trail.Parent = carrier
	local board = Instance.new("BillboardGui")
	board.Name = "Nick"
	board.Size = UDim2.fromOffset(NICK.X, NICK.Y)
	board.StudsOffset = Vector3.new(0, 3.4, 0)
	board.MaxDistance = 400
	board.Parent = carrier
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.FontFace = UITokens.Fonts.Translated -- ник: в нём бывает кириллица (D105)
	label.TextScaled = true
	label.TextColor3 = Color3.new(1, 1, 1)
	label.AutoLocalize = false -- ник не переводится (D105)
	label.Text = name
	label.Parent = board
	local stroke = Instance.new("UIStroke")
	stroke.Thickness = 2
	stroke.Parent = label
	return carrier
end

local function begin(payload: any)
	local c = payload.cannon
	if #flights >= MAX or not LovibumRigs.Types[payload.kind] or type(c) ~= "table" then
		return
	end
	if
		typeof(c.from) ~= "Vector3"
		or typeof(c.impact) ~= "Vector3"
		or typeof(c.rest) ~= "Vector3"
		or type(c.stand) ~= "number"
	then
		return
	end
	local thrower = Players:GetPlayerByUserId(payload.user)
	local character = thrower and thrower.Character
	if not character and RunService:IsStudio() and typeof(payload.dev) == "Instance" and payload.dev:IsA("Model") then
		character = payload.dev -- только Studio: копия персонажа (DevTools «CannonGhost»)
	end
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not character or not root or not root:IsA("BasePart") then
		return
	end
	local landing = if type(payload.landing) == "table" then payload.landing else {}
	local plan = FlightPath.Plan(c.from, c.impact, c.rest, c.stand, landing.arc, landing.bounce)
	local model = LovibumModel.Build(payload.kind)
	model.Parent = holder()
	table.insert(flights, {
		root = root,
		pose = FlightPose.Start(character),
		model = model,
		carrier = carrierFor(tostring(payload.name or ""), model),
		kind = payload.kind,
		plan = plan,
		stand = c.stand,
		t = 0,
		at = if type(payload.at) == "number" then payload.at else workspace:GetServerTimeNow(),
	})
end

local function finish(f: Flight)
	if f.pose then
		f.pose:Stop()
		f.pose = nil
	end
	f.model:Destroy()
end

local function step(dt: number)
	clock += dt
	local now = workspace:GetServerTimeNow()
	for _, model in CollectionService:GetTagged(TAG) do
		if model:IsA("Model") then
			CannonShot.Step(model, dt, now, clock)
		end
	end
	for i = #shots, 1, -1 do
		if not shots[i](dt) then
			table.remove(shots, i)
		end
	end
	for i = #flights, 1, -1 do
		local f = flights[i]
		f.t = FlightPath.CatchUp(f.t, now - f.at, dt)
		local t = f.t
		local plan = f.plan
		local rig = LovibumRigs.Types[f.kind]
		local half = rig.Size.Y / 2
		if t >= plan.total + REST or not f.root.Parent then
			finish(f)
			table.remove(flights, i)
			continue
		end
		if t < plan.total then
			f.root.CFrame = FlightPath.PoseAt(plan, t) -- сервер ведёт так же; у себя — каждый кадр
		end
		f.carrier.CFrame = CFrame.new(f.root.Position)
		if t < plan.flight then
			local hold = f.pose and f.pose:Hold()
			local cf = hold or CFrame.new(f.root.Position)
			LovibumModel.Place(f.model, cf * CFrame.new(0, -half, 0), 0, 1)
		else
			if f.pose then -- приземлился: поза снята, дальше — обычная анимация
				f.pose:Stop()
				f.pose = nil
			end
			-- Ловибум выпал из рук на ударе: впереди по ходу, катится к месту покоя и лежит
			if not f.drop then
				local way = Vector3.new(plan.rest.X - plan.from.X, 0, plan.rest.Z - plan.from.Z)
				local dir = if way.Magnitude > 1e-3 then way.Unit else Vector3.new(0, 0, -1)
				local up = Vector3.new(0, f.stand, 0) -- план ведёт корень; Ловибум — на полу
				f.drop = {
					floor = plan.to - up + dir * CannonShow.Ahead,
					rest = plan.rest - up + dir * CannonShow.Ahead,
				}
			end
			local d = f.drop :: any
			local k = 1 - (1 - math.clamp((t - plan.flight) / Show.Slide, 0, 1)) ^ 2
			local ground = d.floor:Lerp(d.rest, k)
			LovibumModel.Place(f.model, CFrame.new(ground), 0, Show.LovibumScale)
		end
	end
end

function ThrowFlightController.Init()
	Remotes.Get(Remotes.Names.ThrowFlight).OnClientEvent:Connect(function(payload)
		if type(payload) ~= "table" or type(payload.cannon) ~= "table" then
			return
		end
		fire(payload)
		if payload.user ~= player.UserId then
			begin(payload)
		end
	end)
	RunService:BindToRenderStep("ThrowFlights", Enum.RenderPriority.Camera.Value - 1, step)
	-- D102: пушка появилась у игрока на полосе (свежая — BornAt недавно) и исчезает (Vanish) — облачко дыма
	local function puff(model: Instance)
		if model:IsA("Model") and model.Parent then
			table.insert(shots, CannonShot.Puff(model, holder()))
		end
	end
	local function track(model: Instance)
		local born = model:GetAttribute("BornAt")
		if type(born) == "number" and workspace:GetServerTimeNow() - born < 1.5 then
			puff(model)
		end
		model:GetAttributeChangedSignal("Vanish"):Connect(function()
			puff(model)
		end)
	end
	CollectionService:GetInstanceAddedSignal(TAG):Connect(track)
	for _, model in CollectionService:GetTagged(TAG) do
		track(model)
	end
end

return ThrowFlightController
