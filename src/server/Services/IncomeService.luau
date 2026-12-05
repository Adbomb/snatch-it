-- Доход экспонатов (D37, D40): у каждого произведения свой доход в секунду (Config/Items.income, без множителей
-- редкости). Раз в секунду сервер начисляет каждому игроку сумму дохода его экспонатов на витринах (Displayed): в
-- руках, в хранилище и у босса предмет дохода не приносит. Атрибуты игрока для интерфейса: Coins и Income (общий
-- доход в секунду, пересчитывается при каждом изменении витрин); тот же доход — в стандартном списке игроков Roblox
-- (leaderstats «Доход/сек», HUD v3: отдельной строки дохода на экране нет). Надпись «+X/сек» над экспонатом ставит
-- MuseumService (IncomeService.Label). Зависит от ItemRegistry, DataService, Config/Items, Shared/NumberFormat.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Items = require(ReplicatedStorage.Shared.Config.Items)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local ItemRegistry = require(Server.Services.ItemRegistry)

local TICK = 1 -- секунд между начислениями
local SAVE_EVERY = 60 -- раз в столько секунд начисленное просится в DataStore (на выходе сохраняется всегда)
local LABEL_NAME = "IncomeLabel"
local LEADERSTAT = "Доход/сек" -- столбец в стандартном списке игроков Roblox
local LABEL_GAP = 2.6 -- над названием предмета, стадов
local LABEL_COLOR = Color3.fromHex("5BEA72")

local IncomeService = {}

-- Доход предмета в секунду (D74): доход существа ÷ средний множитель его редкости × множитель редкости этажа
-- (Shared/FloorRules.Income; матожидание по броску — доход существа из каталога). floorRarity пусто — Деревянный.
-- stage — ступень биома, где поймано (D87 п.1: доход ступени; пусто — I). Целое число монет, у доходного предмета —
-- не меньше 1.
function IncomeService.Of(itemId: string, floorRarity: string?, stage: number?): number
	local def = Items[itemId]
	local base = if def then def.income or 0 else 0
	if base <= 0 then
		return 0
	end
	-- D75: доход наград зоны умножается на калибровку темпа (Config/Throw.IncomeK по зоне существа)
	return math.max(1, math.floor(ThrowRules.Income(base, def.rarity, floorRarity, def.boss, stage) + 0.5))
end

-- Доход босса на крыше башни игрока (D75): как у Легендарного существа на Золотом этаже своего биома, от лучшей
-- ступени, где этот босс пойман (D76 §4); 0 — босса нет.
function IncomeService.RoofOf(player: any): number
	local throw = DataService.Throw(player)
	local biome = throw and throw.roof
	if not biome then
		return 0
	end
	local stage = throw.bossStage["Z" .. biome]
	return math.max(1, math.floor(ThrowRules.BossIncome(biome, stage) + 0.5))
end

-- Общий доход владельца в секунду: сумма по экспонатам на витринах и построенным этажам (Floor — этап B, режим
-- башни DEV; этаж приносит фиксированный доход своего предмета, без множителей).
function IncomeService.TotalFor(userId: number): number
	local total = 0
	for _, uid in ItemRegistry.GetOwnedBy(userId) do
		local entry = ItemRegistry.Get(uid)
		if entry and (entry.state == "Displayed" or entry.state == "Floor") then
			total += IncomeService.Of(entry.itemId, entry.floorRarity, entry.stage)
		end
	end
	return total
end

-- Надпись «+X/сек» над экспонатом (видна всем).
function IncomeService.Label(part: BasePart, itemId: string)
	local uid = part:GetAttribute("ItemUid")
	local entry = if type(uid) == "string" then ItemRegistry.Get(uid) else nil
	local income =
		IncomeService.Of(itemId, if entry then entry.floorRarity else nil, if entry then entry.stage else nil)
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
		gui.MaxDistance = 30 -- D50: дальние надписи не видны сквозь арки и проёмы соседних залов
		gui.StudsOffset = Vector3.new(0, part.Size.Y / 2 + LABEL_GAP, 0)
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
	local label = (billboard :: BillboardGui):FindFirstChild("Text") :: TextLabel
	label.Text = ("+%s/сек"):format(NumberFormat.Short(income))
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

-- Обновить общий доход игрока.
local function refreshIncome(player: any)
	publishIncome(player, IncomeService.TotalFor(player.UserId) + IncomeService.RoofOf(player))
end

-- Один такт начисления для списка игроков. Возвращает начисленное по игрокам (для тестов).
local ticks = 0
local function tick(players: { any }): { [any]: number }
	ticks += 1
	local paid = {}
	for _, player in players do
		local total = IncomeService.TotalFor(player.UserId) + IncomeService.RoofOf(player)
		publishIncome(player, total)
		if total > 0 then
			local coins = DataService.AddCoins(player, total)
			if coins then
				player:SetAttribute("Coins", coins)
				paid[player] = total
				local onPaid = IncomeService.OnPaid
				if onPaid then
					onPaid(player, total) -- D55: первое начисление завершает обучение
				end
				if ticks % SAVE_EVERY == 0 then
					DataService.RequestSave(player)
				end
			end
		end
	end
	return paid
end

-- После начисления игроку (задаёт TutorialService, D55).
IncomeService.OnPaid = nil :: ((player: any, amount: number) -> ())?

function IncomeService.Init()
	ItemRegistry.OnChanged(function(_uid, fromState, toState, entry)
		local counted = fromState == "Displayed" or toState == "Displayed" or fromState == "Floor" or toState == "Floor"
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
