-- Подсказки Судной ночи на экране (D119 п. 5): строку новичку присылает RaidGuideService (RaidHint) — её показывает панель
-- обучения (TutorialController.Hint: пока идёт обучение, строка ждёт), а при подсказке о двери пульсируют щит и кнопки
-- окна «Защита» (DefenseController.Guide; само окно не открывается). Любому вору с добычей — линия к своему сундуку, а
-- когда Судная ночь кончилась — отсчёт до конца доставки (D141, UI/HurryLine): по часам сервера (GameTime.DeliveryLeft),
-- своего таймера нет. Сдал, потерял или бросил добычу — линия и отсчёт пропадают сразу.
-- Зависит от Remotes, Shared/GameTime, Shared/Loc, UI/GuideLine, UI/GuidePanel, UI/HurryLine, Controllers/TutorialController,
-- Controllers/DefenseController.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameTime = require(Shared:WaitForChild("GameTime"))
local Loc = require(Shared:WaitForChild("Loc"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local ClientUI = script.Parent.Parent:WaitForChild("UI")
local GuideLine = require(ClientUI:WaitForChild("GuideLine"))
local GuidePanel = require(ClientUI:WaitForChild("GuidePanel"))
local HurryLine = require(ClientUI:WaitForChild("HurryLine"))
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
	HurryLine.Init()
	local loot = GuideLine.new("Loot", GuidePanel.Layer())
	local watch: RBXScriptConnection? = nil -- пока добыча в руках: сколько осталось до конца доставки
	local function hurry()
		local left = if watch then GameTime.DeliveryLeft(GameTime.Now()) else nil
		if left then
			TutorialController.Yield(true) -- сначала освободить место, потом занять
			HurryLine.Show(left)
		else
			HurryLine.Hide()
			TutorialController.Yield(false)
		end
	end
	local function refresh()
		local thief = player:GetAttribute("ThiefOf") ~= nil and player:GetAttribute("CarryingItemId") ~= nil
		loot:Set(if thief then myChest() else nil)
		if thief and not watch then
			watch = RunService.Heartbeat:Connect(hurry)
		elseif not thief and watch then
			watch:Disconnect()
			watch = nil
			hurry()
		end
	end
	player:GetAttributeChangedSignal("ThiefOf"):Connect(refresh)
	player:GetAttributeChangedSignal("CarryingItemId"):Connect(refresh)
end

return RaidHintController
