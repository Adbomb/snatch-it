-- Подсказки Судной ночи на экране (D119 п. 5): строку новичку присылает RaidGuideService (RaidHint) — её показывает панель
-- обучения (TutorialController.Hint: пока идёт обучение, строка ждёт), а при подсказке о двери пульсируют щит и кнопки
-- окна «Защита» (DefenseController.Guide; само окно не открывается). Любому вору с добычей — линия к своему сундуку.
-- Зависит от Remotes, Shared/Loc, UI/GuideLine, UI/GuidePanel, Controllers/TutorialController, Controllers/DefenseController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Loc = require(Shared:WaitForChild("Loc"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local ClientUI = script.Parent.Parent:WaitForChild("UI")
local GuideLine = require(ClientUI:WaitForChild("GuideLine"))
local GuidePanel = require(ClientUI:WaitForChild("GuidePanel"))
local DefenseController = require(script.Parent:WaitForChild("DefenseController"))
local TutorialController = require(script.Parent:WaitForChild("TutorialController"))

local player = Players.LocalPlayer

local RaidHintController = {}

local function myChest(): BasePart?
	local world = workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("OwnerUserId") == player.UserId then
			return plot:FindFirstChild("Chest", true) :: BasePart?
		end
	end
	return nil
end

function RaidHintController.Init()
	Remotes.Get(Remotes.Names.RaidHint).OnClientEvent:Connect(function(payload)
		local text = type(payload) == "table" and payload.text
		local ok = type(text) == "string" or Loc.IsMsg(text)
		TutorialController.Hint(if ok then text else nil, if ok then tonumber(payload.seconds) else nil)
		DefenseController.Guide(ok and payload.door == true)
	end)
	local loot = GuideLine.new("Loot", GuidePanel.Layer())
	local function refresh()
		local thief = player:GetAttribute("ThiefOf") ~= nil and player:GetAttribute("CarryingItemId") ~= nil
		loot:Set(if thief then myChest() else nil)
	end
	player:GetAttributeChangedSignal("ThiefOf"):Connect(refresh)
	player:GetAttributeChangedSignal("CarryingItemId"):Connect(refresh)
end

return RaidHintController
