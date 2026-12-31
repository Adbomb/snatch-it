-- Магазин за Robux (D143): окно покупки, чеки, пропуска, регион. Клиент шлёт только ключ товара (StoreAction); проверяет и
-- открывает окно Roblox сервер (StoreRules.CheckBuy). Выдача — только по чеку Roblox (MarketplaceService.ProcessReceipt):
--   профиль загружен → номера чека в профиле нет → выдать и записать номер в одном кадре (StoreRules.Grant) → дождаться
--   записи профиля (DataService.SaveAndWait) → PurchaseGranted. Не записалось — NotProcessedYet: Roblox пришлёт чек снова
--   (новая покупка или вход), номер уже в профиле — второй раз не выдаётся, только ждём записи.
-- Поздний чек (выходные кончились, перезаход, второй Starter Pack, запас полон) выдаётся всегда — деньги уже заплачены.
-- Чеки и пропуска работают и при Store.Live = false: включение магазина решает только, что видно и продаётся.
-- Пропуска — UserOwnsGamePassAsync при входе (с повторами) и после окна покупки: сигнал о покупке клиент может подделать,
-- поэтому владение всегда подтверждает Roblox. Создателя места не спрашиваем (D143 п. 16): Roblox считает его владельцем всех
-- пропусков и без покупки, а он играет как обычный игрок; на тестовом сервере — кнопка «Passes» (TogglePasses).
-- Регион — PolicyService (с повторами): платные случайные предметы (Omega, Big Crate, а при включённом магазине и Turbo с
-- Mega за монеты — ShopService.IsRestricted) продаются, только если Roblox ответил, что можно.
-- Владельцу — StoreChanged (пропуска, запись магазина, регион, счётчики боссов) и StoreBought (что получено).
-- Зависит от DataService, PerkService, ShopService, DefenseService (запас ловушек в окне защиты), Shared/StoreRules,
-- GuideRules, ThrowRules, Loc, Remotes, Config/GameConfig, Util/Notify, OwnerTest, RateLimiter, ReceiptGate, Log.

local HttpService = game:GetService("HttpService")
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local PolicyService = game:GetService("PolicyService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local StoreRules = require(ReplicatedStorage.Shared.StoreRules)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local PerkService = require(Server.Services.PerkService)
local ShopService = require(Server.Services.ShopService)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local OwnerTest = require(Server.Util.OwnerTest)
local RateLimiter = require(Server.Util.RateLimiter)
local ReceiptGate = require(Server.Util.ReceiptGate)

local Store = StoreRules.Config
local PROFILE_WAIT = 0.5 -- секунд между взглядами, загрузился ли профиль
local GRANTED = Enum.ProductPurchaseDecision.PurchaseGranted
local LATER = Enum.ProductPurchaseDecision.NotProcessedYet

local limiter = RateLimiter.new(GameConfig.RateLimits.Shop)
local prompted: { [any]: number } = {} -- игрок → когда открыли окно покупки
local random: { [any]: boolean } = {} -- можно ли продавать платные случайные предметы; пусто — Roblox ещё не ответил

local confirming: { [any]: { [string]: boolean } } = {} -- после покупки ждём от Roblox «пропуск есть»: одно ожидание на пропуск

local unchecked: { [any]: number } = {} -- сколько пропусков Roblox ещё не подтвердил; 0 — всё известно

local StoreService = {}

-- Игрок (или тестовый игрок) ещё на сервере.
local function here(player: any): boolean
	return player.Parent == Players
end

-- Повторять ask, пока не ответит или игрок не ушёл; паузы растут (Store.Retry), первые steady — одинаковые.
local function untilAnswered(player: any, what: string, steady: number, ask: () -> any): any
	local pause, tries = Store.Retry.First, 0
	while here(player) do
		local ok, answer = pcall(ask)
		if ok and answer ~= nil then
			return answer
		end
		tries += 1
		Log.Debug("StoreService", ("%s, %s: ответа нет — %s"):format(player.Name, what, tostring(answer)))
		task.wait(pause)
		if tries >= steady then
			pause = math.min(pause * Store.Retry.Grow, Store.Retry.Most)
		end
	end
	return nil
end

-- ── Что видит игрок ──────────────────────────────────────────────────────────────────────────────────────────

-- Состояние магазина — владельцу.
function StoreService.Sync(player: any)
	local record = DataService.Store(player)
	if not record then
		return
	end
	Remotes.FireClient(Remotes.Names.StoreChanged, player, {
		passes = table.clone(PerkService.Passes(player)),
		checked = unchecked[player] == 0,
		starter = record.starter,
		boost = record.boost,
		traps = table.clone(record.traps),
		seen = record.seen,
		random = random[player] == true,
		meters = table.clone(DataService.Throw(player).bossMeter), -- для шансов (Odds): счётчик босса по биомам
	})
end

-- ── Выдача ───────────────────────────────────────────────────────────────────────────────────────────────────

-- Что получено — в мире и на экране: монеты, запасы, праздник, строка покупателю.
local function delivered(player: any, key: string, got: { StoreRules.Got })
	for _, one in got do
		if one.what == "Party" then
			PerkService.StartParty(player, one.n)
			local text = Loc.Msg("Store.PartyAll", player.DisplayName or player.Name, math.floor(one.n / 60))
			for _, other in Players:GetPlayers() do
				Notify.Send(other, text, "Go")
			end
		end
	end
	player:SetAttribute("Coins", DataService.GetData(player).coins)
	ShopService.Sync(player)
	DefenseService.Sync(player)
	StoreService.Sync(player)
	Remotes.FireClient(Remotes.Names.StoreBought, player, { key = key, got = got })
	Log.Debug("StoreService", ("%s получил %s"):format(player.Name, key))
end

-- Чек с номером purchaseId на товар key: выдать один раз и дождаться записи. Ждёт (yield).
local function receipt(player: any, key: string, purchaseId: string): Enum.ProductPurchaseDecision
	while not DataService.GetData(player) do -- купил на входе: профиль ещё грузится
		if not here(player) then
			return LATER
		end
		task.wait(PROFILE_WAIT)
	end
	local function has(data: any): boolean
		return StoreRules.HasReceipt(data, purchaseId)
	end
	if DataService.IsSaved(player, has) then
		return GRANTED -- выдан и записан раньше, а Roblox ответа не дождался
	end
	local data = DataService.GetData(player)
	DataService.Throw(player) -- запас Ловибумов в порядке
	-- отсюда до delivered — один кадр: выдано и номер чека записаны вместе
	local got = StoreRules.Grant(data, key, purchaseId, ThrowRules.ReachZone(data.strength))
	if got then
		delivered(player, key, got)
	end
	if DataService.SaveAndWait(player, Store.SaveTimeout, has) then
		return GRANTED
	end
	Log.Warn(
		"StoreService",
		("%s: чек %s не записан — Roblox пришлёт снова"):format(player.Name, key)
	)
	return LATER
end

local function processReceipt(info: any): Enum.ProductPurchaseDecision
	local player = Players:GetPlayerByUserId(info.PlayerId)
	local key = StoreRules.KeyOf(info.ProductId)
	if not key then
		Log.Warn("StoreService", "чек на незнакомый товар " .. tostring(info.ProductId))
		return LATER
	end
	if not player then
		return LATER
	end
	return receipt(player, key, info.PurchaseId)
end

-- Ответ Roblox: есть ли пропуск id у игрока. Тесты подставляют свой (Handlers.SetOwns).
local function askRoblox(userId: number, id: number): boolean
	return MarketplaceService:UserOwnsGamePassAsync(userId, id)
end
local owns = askRoblox

-- Пропуск key: спросить Roblox, есть ли он у игрока. bought — только что куплен: ответ «нет» — ещё не дошло, спрашиваем
-- снова, сначала часто (Store.Retry.Bought раз подряд с первой паузой).
local function checkPass(player: any, key: string, bought: boolean?)
	local id = Store.Products[key].id
	if id == 0 or OwnerTest.IsOwner(player) then
		return
	end
	local owned = untilAnswered(player, "pass " .. key, if bought then Store.Retry.Bought else 1, function()
		local own = owns(player.UserId, id)
		if bought and not own then
			error("куплен, а Roblox отвечает «нет»")
		end
		return own
	end)
	if owned and here(player) then
		StoreService.GivePass(player, key, bought)
	end
end

-- Пропуск у игрока есть. bought — куплен только что: показать.
function StoreService.GivePass(player: any, key: string, bought: boolean?)
	PerkService.SetPass(player, key, true)
	StoreService.Sync(player)
	if bought then
		Remotes.FireClient(Remotes.Names.StoreBought, player, { key = key, got = {} })
	end
end

-- Все пропуска разом: ни одного нет — включить, есть хоть один — выключить (тестовый сервер владельца, «Passes»). Пропуска живут
-- только в памяти сервера. Возвращает, включены ли теперь.
function StoreService.TogglePasses(player: any): boolean
	local on = next(PerkService.Passes(player)) == nil
	for _, key in Store.Passes do
		PerkService.SetPass(player, key, on)
	end
	StoreService.Sync(player)
	return on
end

-- ── Покупка ──────────────────────────────────────────────────────────────────────────────────────────────────

local function buyer(player: any, data: any): StoreRules.Buyer
	return {
		passes = PerkService.Passes(player),
		store = StoreRules.Normalize(data),
		lovibums = DataService.Lovibums(player) :: any,
		learning = GuideRules.StepOf(data) ~= GuideRules.Done,
		checked = unchecked[player] == 0,
		random = random[player] == true,
		now = workspace:GetServerTimeNow(),
	}
end

-- Можно ли открыть окно покупки: причина отказа или nil.
function StoreService.Refusal(player: any, key: any): Loc.Text?
	local data = DataService.GetData(player)
	if not data then
		return "Purchase failed"
	end
	return StoreRules.CheckBuy(key, buyer(player, data))
end

local function tryAction(player: any, action: any, key: any)
	if not StoreRules.On() or not limiter:Allow(player) or not DataService.GetData(player) then
		return
	end
	if action == "Open" then
		StoreService.Sync(player)
		return
	end
	if action == "Seen" then -- набор выходных просмотрен: ярлык NEW! больше не нужен
		local weekend = StoreRules.Weekend(workspace:GetServerTimeNow())
		if weekend.active then
			(DataService.Store(player) :: any).seen = weekend.week
		end
		return
	end
	if action ~= "Buy" or type(key) ~= "string" then
		return
	end
	local refusal = StoreService.Refusal(player, key)
	if refusal then
		Notify.Send(player, refusal, "Stop")
		StoreService.Sync(player)
		return
	end
	local product = Store.Products[key]
	if product.id == 0 then -- сюда доходит только Studio: товара на сайте ещё нет
		Notify.Send(player, "No product id yet: use the DevStore command", "Info")
		return
	end
	if os.clock() - (prompted[player] or -math.huge) < Store.PromptGap then
		return
	end
	prompted[player] = os.clock()
	local ok, err = pcall(function()
		if product.kind == "Pass" then
			MarketplaceService:PromptGamePassPurchase(player, product.id)
		else
			MarketplaceService:PromptProductPurchase(player, product.id)
		end
	end)
	if not ok then
		Log.Warn("StoreService", ("окно покупки %s: %s"):format(key, tostring(err)))
		Notify.Send(player, "Purchase failed", "Stop")
	end
end

-- ── Вход и выход ─────────────────────────────────────────────────────────────────────────────────────────────

-- Спросить обо всех пропусках игрока, каждый — в фоне.
local function checkPasses(player: any)
	unchecked[player] = #Store.Passes
	StoreService.Sync(player)
	for _, key in Store.Passes do
		task.spawn(function()
			checkPass(player, key)
			if unchecked[player] then
				unchecked[player] -= 1
				if unchecked[player] == 0 then
					StoreService.Sync(player)
				end
			end
		end)
	end
end

-- Профиль готов: спросить пропуска и регион — в фоне, вход не ждёт.
function StoreService.OnPlayerLoaded(player: any)
	PerkService.OnPlayerLoaded(player)
	if typeof(player) ~= "Instance" then
		unchecked[player] = 0
		random[player] = true -- тестовый игрок: Roblox его не знает, регион и пропуска ставит тест
		StoreService.Sync(player)
		return
	end
	checkPasses(player)
	task.spawn(function()
		local info = untilAnswered(player, "policy", 1, function()
			return PolicyService:GetPolicyInfoForPlayerAsync(player)
		end)
		if info and here(player) then
			random[player] = info.ArePaidRandomItemsRestricted == false
			StoreService.Sync(player)
		end
	end)
end

function StoreService.OnPlayerLeaving(player: any)
	PerkService.OnPlayerLeaving(player)
	prompted[player] = nil
	random[player] = nil
	confirming[player] = nil
	unchecked[player] = nil
end

function StoreService.Init()
	PerkService.Init()
	ReceiptGate.Open(processReceipt) -- сам приёмник стоит с первой строки Main
	MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(player, id, purchased)
		if not purchased then
			return
		end
		for _, key in Store.Passes do
			if Store.Products[key].id == id and id ~= 0 and not PerkService.Passes(player)[key] then
				-- сигнал клиент может подделать и слать сколько угодно: второе ожидание того же пропуска не начинаем
				local waiting = confirming[player] or {}
				if here(player) and not waiting[key] then
					confirming[player] = waiting
					waiting[key] = true
					checkPass(player, key, true)
					waiting[key] = nil :: any
				end
			end
		end
	end)
	Remotes.Get(Remotes.Names.StoreAction).OnServerEvent:Connect(tryAction)
	ShopService.IsRestricted = function(player)
		return StoreRules.On() and random[player] ~= true
	end
end

-- ── Только Studio ────────────────────────────────────────────────────────────────────────────────────────────

-- Что у игрока сейчас: по этой строке видно, что именно изменила покупка.
function StoreService.Holdings(player: any): string
	local function list(map: any): string
		local rows = {}
		for name, n in map do
			table.insert(rows, name .. "=" .. tostring(n))
		end
		table.sort(rows)
		return table.concat(rows, ",")
	end
	local record = DataService.Store(player) :: any
	return ("coins %d | booms %s | traps %s | strength x%d, money x%d, hatch x%.1f | boost %d s, party %d s | VIP %s | receipts %d"):format(
		DataService.GetData(player).coins,
		list(DataService.Lovibums(player)),
		list(record.traps),
		PerkService.Strength(player),
		PerkService.Money(player),
		PerkService.Hatch(player),
		record.boost,
		PerkService.PartyLeft(),
		tostring(player:GetAttribute("VIP")),
		#record.receipts
	)
end

-- Команда DevStore <товар>: поддельный чек или пропуск — дальше тем же кодом, что и настоящие. Возвращает строку итога.
function StoreService.Dev(player: any, key: string): string
	assert(RunService:IsStudio(), "DevStore — только в Studio")
	local product = Store.Products[key]
	if product.kind == "Pass" then
		StoreService.GivePass(player, key, true)
		return ("pass %s | %s"):format(key, StoreService.Holdings(player))
	end
	local decision = receipt(player, key, "dev-" .. HttpService:GenerateGUID(false))
	return ("receipt %s: %s | %s"):format(key, decision.Name, StoreService.Holdings(player))
end

-- Для серверных тестов.
StoreService.Handlers = {
	Action = tryAction,
	Receipt = receipt,
	Process = processReceipt,
	SetRandom = function(player: any, allowed: boolean?)
		random[player] = allowed
	end,
	CheckPasses = checkPasses,
	SetOwns = function(answer: ((userId: number, id: number) -> boolean)?)
		owns = answer or askRoblox
	end,
}

return StoreService
