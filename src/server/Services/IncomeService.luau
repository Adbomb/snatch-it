-- Доход экспонатов (D37, D40, D100): доход особи в секунду — по зоне, где поймана, и редкости (D122, ThrowRules.RarityIncome). Раз в секунду сервер начисляет каждому игроку сумму дохода его экспонатов на витринах (Displayed): в
-- руках, в хранилище и у босса предмет дохода не приносит. Атрибуты игрока для интерфейса: Coins и Income (общий
-- доход в секунду, пересчитывается при каждом изменении витрин); тот же доход — в стандартном списке игроков Roblox
-- (leaderstats «Income/sec», HUD v3: отдельной строки дохода на экране нет). Надпись «+X/сек» над экспонатом ставит
-- MuseumService (IncomeService.Label). Закрытый в Ловибуме (D130, entry.hatchAt впереди) стоит с полной надписью, а доход
-- приносит с вылупления; Эпический или Легендарный вылупился — хозяину сообщение (тот же такт).
-- Множитель денег (D143, PerkService: пропуск, усиление, праздник — до ×4) — на то, что начисляет такт, и на оба числа
-- общего дохода; деньги Судной ночи и продажа — без него.
-- Зависит от ItemRegistry, DataService, PerkService, Shared/ThrowRules, Shared/HatchRules, Shared/Loc, Config/GameConfig, Config/Items,
-- Config/Throw, Shared/NumberFormat, Config/MuseumSet (дальность надписи), Util/Notify.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local HatchRules = require(ReplicatedStorage.Shared.HatchRules)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local Throw = require(ReplicatedStorage.Shared.Config.Throw)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local PerkService = require(Server.Services.PerkService)
local Notify = require(Server.Util.Notify)

local TICK = 1 -- секунд между начислениями
local SAVE_EVERY = 60 -- раз в столько секунд начисленное просится в DataStore (на выходе сохраняется всегда)
local LABEL_NAME = "IncomeLabel"
local LEADERSTAT = "Income/sec" -- столбец в стандартном списке игроков Roblox
local LABEL_GAP = 2.6 -- над названием предмета, стадов
local LABEL_COLOR = Color3.fromHex("5BEA72")

local IncomeService = {}

-- Доход особи в секунду (D122): доход зоны, где она поймана, × её редкость (ThrowRules.RarityIncome). rarity пусто —
-- редкость вида; zone пусто — родная зона вида. Целое число монет, у доходного предмета — не меньше 1; у вида без
-- дохода — 0.
function IncomeService.Of(itemId: string, rarity: string?, zone: number?): number
	return ThrowRules.ItemIncome(itemId, rarity, zone)
end

-- Доход босса biome на крыше у владельца записи throw (DataService.Throw), монет в секунду (D122): Легендарный лучшей
-- зоны, где этот босс пойман, × Throw.Boss.IncomeMult; зоны нет — первая зона биома.
function IncomeService.BossOf(throw: any, biome: number): number
	return IncomeService.BossAt(throw.bossZone["Z" .. biome] or (biome - 1) * GameConfig.StagesPerBiome + 1)
end

-- Доход босса, пойманного в зоне zone, монет в секунду — целый, как на табличке крыши.
function IncomeService.BossAt(zone: number): number
	return math.max(1, math.floor(ThrowRules.BossIncome(zone) + 0.5))
end

-- Доход босса на крыше музея игрока; 0 — босса нет.
function IncomeService.RoofOf(player: any): number
	local throw = DataService.Throw(player)
	local biome = throw and throw.roof
	if not biome then
		return 0
	end
	return IncomeService.BossOf(throw, biome)
end

-- Общий доход владельца в секунду: сумма по экспонатам на витринах (доход особи, D100); закрытые в Ловибуме — 0 (D130).
-- now — время сервера (тесты).
function IncomeService.TotalFor(userId: number, now: number?): number
	local total, at = 0, now or workspace:GetServerTimeNow()
	for _, uid in ItemRegistry.GetOwnedBy(userId) do
		local entry = ItemRegistry.Get(uid)
		if entry and entry.state == "Displayed" and not HatchRules.Closed(entry.hatchAt, at) then
			total += IncomeService.Of(entry.itemId, entry.rarity, entry.zone)
		end
	end
	return total
end

-- Надпись «+X/сек» над экспонатом (видна всем). У Легендарного на тумбе у входа (атрибут AtPlinth, D118) она видна дальше.
function IncomeService.Label(part: BasePart, itemId: string)
	local uid = part:GetAttribute("ItemUid")
	local entry = if type(uid) == "string" then ItemRegistry.Get(uid) else nil
	local income = IncomeService.Of(itemId, if entry then entry.rarity else nil, if entry then entry.zone else nil)
	local billboard = part:FindFirstChild(LABEL_NAME) :: BillboardGui?
	if income <= 0 then
		if billboard then
			billboard:Destroy()
		end
		return
	end
	if not billboard then
		local gui = Instance.new("BillboardGui")
		gui.Name = LABEL_NAME
		gui.Size = UDim2.fromOffset(170, 34)
		local text = Instance.new("TextLabel")
		text.Name = "Text"
		text.Size = UDim2.fromScale(1, 1)
		text.BackgroundTransparency = 1
		text.TextScaled = true
		text.Font = Enum.Font.GothamBlack
		text.TextColor3 = LABEL_COLOR
		text.TextStrokeTransparency = 0.2
		text.Parent = gui
		gui.Parent = part
		billboard = gui
	end
	local gui = billboard :: BillboardGui
	gui.MaxDistance = if part:GetAttribute("AtPlinth") then MuseumSet.See.IncomePlinth else MuseumSet.See.Income
	gui.StudsOffset = Vector3.new(0, part.Size.Y / 2 + LABEL_GAP, 0) -- рост особи на постаменте и в руках разный (D111)
	local label = gui:FindFirstChild("Text") :: TextLabel
	Loc.Set(label, Loc.Msg("Income.PerSec", NumberFormat.Short(income))) -- D105: клиент соберёт на своём языке
end

-- Общий доход игрока наружу: атрибут Income (окна интерфейса) и столбец LEADERSTAT в стандартном списке игроков
-- Roblox (папка leaderstats; ТЗ владельца 2026-11-17: отдельной строки дохода в HUD нет). Только показ: расчёт и
-- начисление не меняются. У тестовых игроков (не Instance) — только атрибут.
local function publishIncome(player: any, total: number)
	if player:GetAttribute("Income") ~= total then
		player:SetAttribute("Income", total)
	end
	if typeof(player) ~= "Instance" or not player:IsA("Player") then
		return
	end
	local stats = player:FindFirstChild("leaderstats")
	if not stats then
		stats = Instance.new("Folder")
		stats.Name = "leaderstats"
		stats.Parent = player
	end
	local value = stats:FindFirstChild(LEADERSTAT)
	if not value then
		value = Instance.new("IntValue")
		value.Name = LEADERSTAT
		value.Parent = stats
	end
	local whole = math.floor(total + 0.5)
	if value:IsA("IntValue") and value.Value ~= whole then
		value.Value = whole
	end
end

-- Сколько игрок получает в секунду сейчас: экспонаты и крыша с множителем денег.
local function earned(player: any, now: number?): number
	return (IncomeService.TotalFor(player.UserId, now) + IncomeService.RoofOf(player)) * PerkService.Money(player)
end

-- Обновить общий доход игрока.
local function refreshIncome(player: any)
	publishIncome(player, earned(player))
end

-- Время прошлого такта игрока: кто вылупился с тех пор (D130). Первый такт — молча: вылупились без него.
local hatchSeen: { [any]: number } = setmetatable({}, { __mode = "k" }) :: any

-- Редкий гость вылупился — сообщение хозяину (Throw.Hatch.Tell): его монстры на местах, в инвентаре и своя ноша.
-- Без хозяина, у вора и на полу — молча.
local function tellHatched(player: any, now: number)
	local last = hatchSeen[player]
	hatchSeen[player] = now
	if not last then
		return
	end
	local list = ItemRegistry.GetOwnedBy(player.UserId)
	local carried = ItemRegistry.GetCarriedBy(player)
	if carried then
		table.insert(list, carried)
	end
	for _, uid in list do
		local entry = ItemRegistry.Get(uid)
		local at = entry and HatchRules.Valid(entry.hatchAt)
		local own = entry and (entry.state == "Displayed" or entry.state == "Stored" or entry.state == "Carried")
		if entry and at and own and at > last and at <= now and Throw.Hatch.Tell[ItemRegistry.RarityOf(entry)] then
			local income = NumberFormat.Short(IncomeService.Of(entry.itemId, entry.rarity, entry.zone))
			Notify.Send(player, Loc.Msg("Hatch.Done", Loc.Name(Items[entry.itemId].displayName), income), "Go")
		end
	end
end

-- Один такт начисления для списка игроков. Возвращает начисленное по игрокам (для тестов). at — время сервера (тесты).
local paidListeners: { (player: any, amount: number) -> () } = {}
local ticks = 0
local function tick(players: { any }, at: number?): { [any]: number }
	ticks += 1
	local paid = {}
	local now = at or workspace:GetServerTimeNow()
	for _, player in players do
		tellHatched(player, now)
		local total = earned(player, now)
		publishIncome(player, total)
		if total > 0 then
			local coins = DataService.AddCoins(player, total)
			if coins then
				player:SetAttribute("Coins", coins)
				paid[player] = total
				for _, listener in paidListeners do
					listener(player, total) -- D55 и D104: первое начисление двигает обучение
				end
				if ticks % SAVE_EVERY == 0 then
					DataService.RequestSave(player)
				end
			end
		end
	end
	PerkService.Tick(players, TICK)
	return paid
end

-- Разовая выплата (деньги Судной ночи, D126 п. 9) — как продажа: монеты, атрибут Coins, сохранение. false — профиля нет.
function IncomeService.Give(player: any, amount: number): boolean
	local coins = DataService.AddCoins(player, amount)
	if not coins then
		return false
	end
	player:SetAttribute("Coins", coins)
	DataService.RequestSave(player)
	return true
end

-- Подписка на начисление игроку (TutorialService D55, GuideService D104).
function IncomeService.OnPaid(listener: (player: any, amount: number) -> ())
	table.insert(paidListeners, listener)
end

function IncomeService.Init()
	ItemRegistry.OnChanged(function(_uid, fromState, toState, entry)
		local counted = fromState == "Displayed" or toState == "Displayed"
		if counted and entry.owner then
			local player = Players:GetPlayerByUserId(entry.owner)
			if player then
				refreshIncome(player)
			end
		end
	end)
	task.spawn(function()
		while true do
			task.wait(TICK)
			tick(Players:GetPlayers())
		end
	end)
end

-- Для серверных тестов: такт с явным списком игроков (тестовых нет в Players:GetPlayers()).
IncomeService.Handlers = {
	Tick = tick,
	Refresh = refreshIncome,
}

return IncomeService
