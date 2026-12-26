--!strict
-- Спрятать лишнее на время боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, 9.3) — только у бросившего: частицы и острова зоны,
-- чужих игроков, чужие летящие Ловибумы, монстров рядом с боем и кусты вплотную к камере. Clear возвращает всё, что спрятал.
-- Чужих прячет через LocalTransparencyModifier и Enabled: их Transparency и Parent ведёт сервер.
-- Зависит от Controllers/ZoneAtmosphereController (HideScenes), Controllers/CreatureController (Away).

local Players = game:GetService("Players")

local Client = script.Parent.Parent
local CreatureController = require(Client:WaitForChild("Controllers"):WaitForChild("CreatureController"))
local ZoneAtmosphere = require(Client:WaitForChild("Controllers"):WaitForChild("ZoneAtmosphereController"))

local BossFightHide = {}

local RADIUS = 160 -- монстров ближе не видно
local PLANTS = { 18.23, 19.08 } -- план у самых кустов
local PLANT_NEAR, PLANT_LIST = 4, 60
local WALLS = 115 -- в комиксе стены и растения ближе не видны: они протыкают щит с рисунком
local EVERY = 0.5 -- с: прилетели новые — спрятать и их

local shown: { [Instance]: { [string]: any } }? = nil -- спрятанное: свойства как были
local links: { RBXScriptConnection } = {}
local plants: { BasePart } = {}
local plantsOff: { [BasePart]: number } = {}
local walls: { BasePart } = {}
local wallsOff: { [BasePart]: number } = {}
local nextAt = 0

local function keep(d: Instance, key: string, value: any)
	local list = shown
	if not list then
		return
	end
	local now = (d :: any)[key]
	if now == value then
		return
	end
	local saved = list[d]
	if not saved then
		saved = {}
		list[d] = saved
	end
	if saved[key] == nil or key == "Enabled" then
		saved[key] = now
	end
	(d :: any)[key] = value
end

local function hide(d: Instance)
	if d:IsA("BasePart") or d:IsA("Decal") then
		keep(d, "LocalTransparencyModifier", 1)
	elseif
		d:IsA("LayerCollector")
		or d:IsA("Highlight")
		or d:IsA("Light")
		or d:IsA("ParticleEmitter")
		or d:IsA("Trail")
		or d:IsA("Beam")
	then
		keep(d, "Enabled", false)
	elseif d:IsA("Humanoid") then
		keep(d, "DisplayDistanceType", Enum.HumanoidDisplayDistanceType.None)
	end
end

local function sweep(root: Instance?)
	if root then
		for _, d in root:GetDescendants() do
			hide(d)
		end
	end
end

local function watch(root: Instance?)
	if root then
		sweep(root)
		table.insert(links, root.DescendantAdded:Connect(hide))
	end
end

local function watchPlayer(player: Player)
	if player == Players.LocalPlayer then
		return
	end
	watch(player.Character)
	table.insert(links, player.CharacterAdded:Connect(watch))
end

local function boxDistance(part: BasePart, point: Vector3): number
	local p, half = part.CFrame:PointToObjectSpace(point), part.Size / 2
	return Vector3.new(
		math.max(0, math.abs(p.X) - half.X),
		math.max(0, math.abs(p.Y) - half.Y),
		math.max(0, math.abs(p.Z) - half.Z)
	).Magnitude
end

-- Начало боя в точке at (её ставит World/BossFight, это не место персонажа).
function BossFightHide.Begin(at: Vector3)
	BossFightHide.Clear()
	shown = {}
	nextAt = 0
	ZoneAtmosphere.HideScenes(true)
	CreatureController.Away = { at = at, radius = RADIUS }
	for _, player in Players:GetPlayers() do
		watchPlayer(player)
	end
	table.insert(links, Players.PlayerAdded:Connect(watchPlayer))
	watch(workspace:FindFirstChild("ThrowFlights"))
	-- обводки статуй и надписи музеев видны сквозь грозу
	local world = workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("Plots")
	for _, d in if plots then plots:GetDescendants() else {} do
		if
			d:IsA("Highlight")
			or d:IsA("BillboardGui")
			or (d:IsA("SurfaceGui") and d:FindFirstChildWhichIsA("TextLabel", true))
		then
			hide(d)
		end
	end
	-- кусты рядом: выбрать сейчас, прятать — на своей склейке
	local map = world and world:FindFirstChild("Map")
	local zones = map and map:FindFirstChild("Zones")
	for _, d in if zones then zones:GetDescendants() else {} do
		if d:IsA("BasePart") and d.Transparency < 1 and boxDistance(d, at) < WALLS and d.Position.Y > at.Y then
			table.insert(walls, d)
		end
	end
	for _, zone in if zones then zones:GetChildren() else {} do
		for _, name in { "PlantMeshes", "Plants" } do
			local group = zone:FindFirstChild(name)
			for _, d in if group then group:GetDescendants() else {} do
				if d:IsA("BasePart") and (d.Position - at).Magnitude < PLANT_LIST + d.Size.Magnitude / 2 then
					table.insert(plants, d)
				end
			end
		end
	end
end

local function restore(list: { [BasePart]: number })
	for part, was in list do
		part.LocalTransparencyModifier = was
	end
	table.clear(list)
end

-- Каждый кадр боя: eye — глаз камеры в мире, t — время боя, flat — стены закрыли бы рисунок комикса.
function BossFightHide.Step(eye: Vector3, t: number, now: number, flat: boolean)
	if not shown then
		return
	end
	if now >= nextAt then
		nextAt = now + EVERY
		for _, player in Players:GetPlayers() do
			if player ~= Players.LocalPlayer then
				sweep(player.Character)
			end
		end
		sweep(workspace:FindFirstChild("ThrowFlights"))
	end
	if flat and not next(wallsOff) then
		for _, part in walls do
			wallsOff[part] = part.LocalTransparencyModifier
			part.LocalTransparencyModifier = 1
		end
	elseif not flat and next(wallsOff) then
		restore(wallsOff)
	end
	if t >= PLANTS[1] and t < PLANTS[2] then
		for _, part in plants do
			if not plantsOff[part] and boxDistance(part, eye) < PLANT_NEAR then
				plantsOff[part] = part.LocalTransparencyModifier
				part.LocalTransparencyModifier = 1
			end
		end
	elseif next(plantsOff) then
		restore(plantsOff)
	end
end

function BossFightHide.Clear()
	for _, link in links do
		link:Disconnect()
	end
	table.clear(links)
	restore(plantsOff)
	restore(wallsOff)
	table.clear(plants)
	table.clear(walls)
	local list = shown
	shown = nil
	if not list then
		return
	end
	ZoneAtmosphere.HideScenes(false)
	CreatureController.Away = nil
	for d, saved in list do
		for key, value in saved do
			local thing = d :: any
			-- пока был спрятан, сервер мог включить сам: запомненное «выключено» его не перебивает
			thing[key] = if key == "Enabled" then value or thing.Enabled else value
		end
	end
end

return BossFightHide
