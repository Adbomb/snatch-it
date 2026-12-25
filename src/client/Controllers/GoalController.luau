-- Строка цели после обучения (D123 п. 3е): что делать дальше — одна подсказка сверху по центру (вид — UI/GoalLine),
-- какую — решает Shared/GoalRules. Видна, когда обучение пройдено, а его панель свободна (TutorialController.Free: ни
-- подсказки Судной ночи, ни экрана поимки, показа добычи или загрузки); в пушке и полёте её нет, открытое окно прячет её
-- слой само (StudMotion.Window). Пока цель — музей, его кнопка на телефоне стоит в столбике (MenuHud.Goal, D125 п. 2и).
-- Данные — то, что уже есть у клиента: атрибуты игрока Coins, Strength, DumbbellLevel, MuseumLevel, GuideStep, TheftNight
-- (ночь его последней кражи), ноша (Carrying…), InventoryChanged (сколько постаментов занято и сколько монстров ждут в инвентаре) и DefenseController.Room
-- (есть ли место для устройства). Обновляется по их событиям; фаза и заперты ли экспонаты и улучшения
-- (GameTime.ExhibitLock — то же правило, что в окне «Инвентарь» и на сервере), а в Судную ночь и есть ли у кого красть
-- (знаки над чужими музеями — атрибут RaidSign участка, D129), есть ли воры — раз в UITokens.Goal.LockCheck с.
-- Пока цель — украсть из Робо-музея (D136), к его воротам ведёт линия; внутри него она не нужна.
-- Зависит от Remotes, Shared/GoalRules, GuideRules, GameTime, MonsterSize, MuseumRules, MuseumSpace, RoofSlots,
-- Config/GameConfig, Config/UITokens, UI/GoalLine, UI/GuideLine, UI/GuidePanel, UI/MenuHud, Util/Plots,
-- Controllers/DefenseController, TutorialController (Init — после них).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local UITokens = require(Config:WaitForChild("UITokens"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local GoalRules = require(Shared:WaitForChild("GoalRules"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local MonsterSize = require(Shared:WaitForChild("MonsterSize"))
local MuseumRules = require(Shared:WaitForChild("MuseumRules"))
local MuseumSpace = require(Shared:WaitForChild("MuseumSpace"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local RoofSlots = require(Shared:WaitForChild("RoofSlots"))
local ClientUI = script.Parent.Parent:WaitForChild("UI")
local GoalLine = require(ClientUI:WaitForChild("GoalLine"))
local GuideLine = require(ClientUI:WaitForChild("GuideLine"))
local GuidePanel = require(ClientUI:WaitForChild("GuidePanel"))
local MenuHud = require(ClientUI:WaitForChild("MenuHud"))
local Plots = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("Plots"))
local DefenseController = require(script.Parent:WaitForChild("DefenseController"))
local TutorialController = require(script.Parent:WaitForChild("TutorialController"))

local player = Players.LocalPlayer
local Dumbbell = GameConfig.Progression.Dumbbell

local GoalController = {}

type Row = { itemId: string, rarity: string?, slot: number?, pending: boolean? } -- строка InventoryChanged

local placed: number? = nil -- своих экспонатов на постаментах по InventoryChanged; nil — список ещё не приходил
local stored = 0 -- монстров для постамента в инвентаре по тому же списку
local phase, locked = "Day", false -- фаза и заперты ли экспонаты и улучшения
local victims = false -- Судная ночь, и есть чужой музей, где можно украсть
local thieves = true -- на сервере есть другой настоящий игрок
local gate: BasePart? = nil -- куда вести к Робо-музею; nil — его нет, или игрок уже внутри
local line: GuideLine.Line
local SNATCH = { Open = true, Door = true } -- знаки, при которых музей можно ограбить (RaidRules.Sign)

-- Занято постаментов музея (крыша не считается). Список при входе мог достаться одному InventoryController (присланное до
-- подключения получает первый слушатель) — тогда, до следующего списка, считаем по постаментам своего участка.
local function filled(): number
	if placed then
		return placed
	end
	local count = 0
	for _, plot in Plots.All() do
		local showcases = plot:GetAttribute("OwnerUserId") == player.UserId and plot:FindFirstChild("Showcases")
		for _, showcase in if showcases then showcases:GetChildren() else {} do
			count += if showcase:GetAttribute("Occupied") == true then 1 else 0
		end
	end
	return count
end

local function canSnatch(): boolean
	for _, plot in Plots.All() do
		if plot:GetAttribute("OwnerUserId") ~= player.UserId and SNATCH[plot:GetAttribute("RaidSign")] then
			return true
		end
	end
	return false
end

-- Середина ворот Робо-музея (деталь участка у входа); nil — его нет, или игрок уже внутри или на крыше.
local function robotGate(): BasePart?
	local plot = Plots.Robot()
	local floor = plot and plot.PrimaryPart
	local origin = plot and plot:GetAttribute("FloorOrigin")
	local root = player.Character and player.Character.PrimaryPart
	if not floor or not root or typeof(origin) ~= "CFrame" then
		return nil
	end
	local inside = MuseumSpace.WithinLocal(MuseumSpace.Local({ floorOrigin = origin }, root.Position))
	return if inside then nil else floor
end

-- Что в руках: номер особи (CarryingUid) есть только у своей ноши.
local function hands(): GoalRules.Hands?
	local itemId = player:GetAttribute("CarryingItemId") :: any
	if itemId == nil then
		return nil
	elseif player:GetAttribute("CarryingUid") == nil then
		return "Stolen"
	end
	return if MonsterSize.Pedestal(itemId, player:GetAttribute("CarryingRarity")) then "Own" else "Legendary"
end

local function state(): GoalRules.State
	local level = MuseumRules.Level(GameConfig, player:GetAttribute("MuseumLevel"))
	local price = MuseumRules.Price(GameConfig, level)
	local spots = MuseumRules.Slots(GameConfig, level)
	local dumbbell = player:GetAttribute("DumbbellLevel") or 1
	return {
		filled = filled(),
		spots = spots,
		stored = stored,
		coins = player:GetAttribute("Coins") or 0,
		museumPrice = price,
		museumSpots = if price then MuseumRules.Slots(GameConfig, level + 1) - spots else nil,
		dumbbellPrice = if dumbbell < Dumbbell.MaxLevel then Dumbbell.Prices[dumbbell] else nil,
		strength = player:GetAttribute("Strength") or 0,
		locked = locked,
		phase = phase,
		room = DefenseController.Room(),
		hands = hands(),
		night = GameTime.DoomEventId(GameTime.Now()),
		theftNight = player:GetAttribute("TheftNight"),
		victims = victims,
		thieves = thieves,
	}
end

local function refresh()
	local goal = if player:GetAttribute("GuideStep") == GuideRules.Done then GoalRules.Pick(state()) else nil
	MenuHud.Goal(if goal and goal.kind == "Museum" then "Museum" else nil)
	local visible = TutorialController.Free()
		and player:GetAttribute("InCannon") == nil
		and player:GetAttribute("InFlight") == nil
	line:Set(if goal and visible and goal.kind == "Robo" then gate else nil)
	if not goal or not visible then
		GoalLine.Hide()
		return
	end
	local zone = goal.zone and GameConfig.Zones[goal.zone]
	GoalLine.Show(goal.text, goal.share, if zone then Color3.fromHex(zone.color) else nil)
end

-- Фаза, запрет, есть ли у кого красть и кому красть у игрока, где ворота Робо-музея — сейчас; true — что-то сменилось.
local function clock(): boolean
	local now = GameTime.Now()
	local wasPhase, wasLocked, wasVictims, wasThieves, wasGate = phase, locked, victims, thieves, gate
	phase, locked = GameTime.At(now).phase, GameTime.ExhibitLock(now) ~= nil
	victims, thieves = phase == "DoomNight" and canSnatch(), Plots.Thieves()
	gate = if victims and not thieves then robotGate() else nil
	return phase ~= wasPhase or locked ~= wasLocked or victims ~= wasVictims or thieves ~= wasThieves or gate ~= wasGate
end

function GoalController.Init()
	GoalLine.Init()
	line = GuideLine.new("Robo", GuidePanel.Layer())
	clock()
	Remotes.Get(Remotes.Names.InventoryChanged).OnClientEvent:Connect(function(list: { Row })
		local count, spare = 0, 0
		for _, item in list do
			if item.slot then
				count += if RoofSlots.Is(item.slot) then 0 else 1
			elseif not item.pending and MonsterSize.Pedestal(item.itemId, item.rarity) then
				spare += 1
			end
		end
		placed, stored = count, spare
		refresh()
	end)
	for _, name in
		{
			"GuideStep",
			"InCannon",
			"InFlight",
			"Coins",
			"Strength",
			"DumbbellLevel",
			"MuseumLevel",
			"CarryingItemId",
			"CarryingUid", -- снимается после CarryingItemId
			"TheftNight",
		}
	do
		player:GetAttributeChangedSignal(name):Connect(refresh)
	end
	DefenseController.Changed:Connect(refresh)
	TutorialController.Changed:Connect(refresh)
	refresh()
	task.spawn(function()
		while true do
			task.wait(UITokens.Goal.LockCheck)
			if clock() then
				refresh()
			end
		end
	end)
end

return GoalController
