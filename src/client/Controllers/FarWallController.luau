-- Лист в задней стене музея ×3 (World/FarWalls, D117): у игрока внутри музея лист этого музея спрятан — стену перед камерой
-- MuseumCameraController делает прозрачной, и лист закрыл бы вид. Меняется только у этого игрока (LocalTransparencyModifier).
-- Листа нет (не склеился, старый музей) — ничего не делает.
-- Зависит от Config/MuseumSet, Shared/MuseumSpace.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Layout = require(Shared:WaitForChild("Config"):WaitForChild("MuseumSet")).Layout
local MuseumSpace = require(Shared:WaitForChild("MuseumSpace"))

local EVERY = 0.2 -- с между проверками

local FarWallController = {}

local function update(plots: Instance)
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	for _, plot in plots:GetChildren() do
		local building, origin = plot:FindFirstChild("Building"), plot:GetAttribute("FloorOrigin")
		local sheet = building and building:FindFirstChild("FarWall")
		if sheet and sheet:IsA("BasePart") and typeof(origin) == "CFrame" then
			local inside = root and root:IsA("BasePart") and MuseumSpace.Inside({ floorOrigin = origin }, root.Position)
			sheet.LocalTransparencyModifier = if inside then 1 else 0
		end
	end
end

function FarWallController.Init()
	if not Layout.FarWall then
		return
	end
	task.spawn(function()
		local plots = workspace:WaitForChild("World"):WaitForChild("Plots")
		while true do
			update(plots)
			task.wait(EVERY)
		end
	end)
end

return FarWallController
