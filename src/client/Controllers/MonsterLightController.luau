-- Свет у монстра в руках, пока игрок в тёмной зоне (D110 п. 4): у ближайших к камере ловцов, не больше
-- GameConfig.MonsterLight.Max сразу. Зона — та, где стоит сам ловец; вышел в светлую или отдал монстра — свет убирается.
-- Монстр в руках — деталь с ItemId, приваренная сервером к корню персонажа (CarryService); список обновляется раз в
-- Every секунд, место света — каждый кадр. Только у этого клиента.
-- Зависит от Config/GameConfig, World/MonsterLight, Controllers/ZoneController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))
local MonsterLight = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("MonsterLight"))
local ZoneController = require(script.Parent:WaitForChild("ZoneController"))

local L = GameConfig.MonsterLight

local MonsterLightController = {}

local lit: { [BasePart]: { light: MonsterLight.Light, zone: number? } } = {}

-- Монстр в руках персонажа (nil — руки пусты) и место его корня.
local function carriedBy(player: Player): (BasePart?, Vector3?)
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") or player:GetAttribute("CarryingItemId") == nil then
		return nil, nil
	end
	for _, joint in root:GetJoints() do
		if joint:IsA("Weld") then
			local other = if joint.Part0 == root then joint.Part1 else joint.Part0
			if other and other:GetAttribute("ItemId") ~= nil then
				return other, root.Position
			end
		end
	end
	return nil, nil
end

local function refresh(eye: Vector3)
	local near: { { part: BasePart, dist: number, zone: number? } } = {}
	for _, player in Players:GetPlayers() do
		local part, at = carriedBy(player)
		local zone = at and ZoneController.At(at)
		if part and at and MonsterLight.Dark(zone) then
			local dist = (at - eye).Magnitude
			if dist <= L.Distance then
				table.insert(near, { part = part, dist = dist, zone = zone })
			end
		end
	end
	table.sort(near, function(a, b)
		return a.dist < b.dist
	end)
	local want: { [BasePart]: number? } = {}
	for i = 1, math.min(#near, L.Max) do
		want[near[i].part] = near[i].zone
	end
	for part, item in lit do
		if want[part] ~= item.zone then -- сила света — у каждой зоны своя
			item.light:Destroy()
			lit[part] = nil
		end
	end
	for part, zone in want do
		if not lit[part] then
			local light = MonsterLight.New(workspace, L.Carry, MonsterLight.CarryPower(zone))
			lit[part] = { light = light, zone = zone }
		end
	end
end

function MonsterLightController.Init()
	local since = math.huge
	RunService.PreRender:Connect(function(dt)
		local camera = workspace.CurrentCamera
		if not camera then
			return
		end
		local eye = camera.CFrame.Position
		since += dt
		if since >= L.Every then
			since = 0
			refresh(eye)
		end
		for part, item in lit do
			item.light:Place(part.Position, part.Size, eye)
		end
	end)
end

return MonsterLightController
