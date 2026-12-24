-- Строка цели после обучения (D123 п. 3е): что делать дальше — одна подсказка сверху по центру (вид — UI/GoalLine),
-- какую — решает Shared/GoalRules. Видна, когда обучение пройдено, а его панель свободна (TutorialController.Free: ни
-- подсказки Судной ночи, ни экрана поимки, показа добычи или загрузки); в пушке и полёте её нет, открытое окно прячет её
-- слой само (StudMotion.Window).
-- Данные — то, что уже есть у клиента: атрибуты игрока Coins, Strength, DumbbellLevel, MuseumLevel, GuideStep и
-- InventoryChanged (сколько постаментов занято). Обновляется по их событиям; заперты ли экспонаты и улучшения
-- (GameTime.ExhibitLock — то же правило, что в окне «Инвентарь» и на сервере) — раз в UITokens.Goal.LockCheck с.
-- Зависит от Remotes, Shared/GoalRules, GuideRules, GameTime, MuseumRules, RoofSlots, Config/GameConfig, Config/UITokens,
-- UI/GoalLine, Controllers/TutorialController (Init — после него).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local UITokens = require(Config:WaitForChild("UITokens"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local GoalRules = require(Shared:WaitForChild("GoalRules"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local MuseumRules = require(Shared:WaitForChild("MuseumRules"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local RoofSlots = require(Shared:WaitForChild("RoofSlots"))
local GoalLine = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("GoalLine"))
local TutorialController = require(script.Parent:WaitForChild("TutorialController"))

local player = Players.LocalPlayer
local Dumbbell = GameConfig.Progression.Dumbbell

local GoalController = {}

local placed: number? = nil -- своих экспонатов на постаментах по InventoryChanged; nil — список ещё не приходил
local locked = false -- экспонаты и улучшения заперты

-- Занято постаментов музея (крыша не считается). Список при входе мог достаться одному InventoryController (присланное до
-- подключения получает первый слушатель) — тогда, до следующего списка, считаем по постаментам своего участка.
local function filled(): number
	if placed then
		return placed
	end
	local world = workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("Plots")
	local count = 0
	for _, plot in if plots then plots:GetChildren() else {} do
		local showcases = plot:GetAttribute("OwnerUserId") == player.UserId and plot:FindFirstChild("Showcases")
		for _, showcase in if showcases then showcases:GetChildren() else {} do
			count += if showcase:GetAttribute("Occupied") == true then 1 else 0
		end
	end
	return count
end

local function state(): GoalRules.State
	local level = MuseumRules.Level(GameConfig, player:GetAttribute("MuseumLevel"))
	local price = MuseumRules.Price(GameConfig, level)
	local spots = MuseumRules.Slots(GameConfig, level)
	local dumbbell = player:GetAttribute("DumbbellLevel") or 1
	return {
		filled = filled(),
		spots = spots,
		coins = player:GetAttribute("Coins") or 0,
		museumPrice = price,
		museumSpots = if price then MuseumRules.Slots(GameConfig, level + 1) - spots else nil,
		dumbbellPrice = if dumbbell < Dumbbell.MaxLevel then Dumbbell.Prices[dumbbell] else nil,
		strength = player:GetAttribute("Strength") or 0,
		locked = locked,
	}
end

local function refresh()
	local visible = player:GetAttribute("GuideStep") == GuideRules.Done
		and TutorialController.Free()
		and player:GetAttribute("InCannon") == nil
		and player:GetAttribute("InFlight") == nil
	if not visible then
		GoalLine.Hide()
		return
	end
	local goal = GoalRules.Pick(state())
	local zone = goal.zone and GameConfig.Zones[goal.zone]
	GoalLine.Show(goal.text, goal.share, if zone then Color3.fromHex(zone.color) else nil)
end

local function isLocked(): boolean
	return GameTime.ExhibitLock(GameTime.Now()) ~= nil
end

function GoalController.Init()
	GoalLine.Init()
	locked = isLocked()
	Remotes.Get(Remotes.Names.InventoryChanged).OnClientEvent:Connect(function(list: { { slot: number? } })
		local count = 0
		for _, item in list do
			count += if item.slot and not RoofSlots.Is(item.slot) then 1 else 0
		end
		placed = count
		refresh()
	end)
	for _, name in { "GuideStep", "InCannon", "InFlight", "Coins", "Strength", "DumbbellLevel", "MuseumLevel" } do
		player:GetAttributeChangedSignal(name):Connect(refresh)
	end
	TutorialController.Changed:Connect(refresh)
	refresh()
	task.spawn(function()
		while true do
			task.wait(UITokens.Goal.LockCheck)
			local now = isLocked()
			if now ~= locked then
				locked = now
				refresh()
			end
		end
	end)
end

return GoalController
