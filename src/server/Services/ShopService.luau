-- Магазин Ловибумов (D55, D61): покупка за монеты — уровень (D86: зона трассы 1…Catch.Levels) и вид; одна покупка — всегда набор из
-- Catch.PerBuy (3) штук за цену из Prices, списанную один раз (количество от клиента не принимается). Аргументы от
-- клиента проверяет Shared/CatchRules.CheckBuy (целые без NaN, уровень, вид, запас ≤ MaxStock, хватает монет); монеты
-- и запас меняются в одном кадре (DataService.BuyLovibums). Отказ: обучение не пройдено (кнопки «Магазин» у ученика нет,
-- D55), идёт поимка (CatchService). Цены — Config/Catch.Prices (D76); в Studio + DevMode ещё и предварительные
-- (PreliminaryPrices, сейчас пусто), в опубликованной игре они не продаются. Повторная покупка раньше
-- Catch.BuyGap после принятой не принимается (двойное нажатие — одна покупка), поток запросов режет RateLimits.Shop;
-- каждая принятая покупка списывает ровно свой итог. Владельцу — LovibumsChanged: запас, монеты, действующие цены,
-- открыт ли магазин.
-- Тексты со вставками — Loc.Msg (D105). Зависит от Loc, DataService, Shared/CatchRules, Shared/TutorialRules, Remotes, Config/GameConfig, Util/RateLimiter,
-- Util/Notify, Util/Log.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local CatchRules = require(ReplicatedStorage.Shared.CatchRules)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local TutorialRules = require(ReplicatedStorage.Shared.TutorialRules)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local RateLimiter = require(Server.Util.RateLimiter)

local Catch = GameConfig.Catch
local limiter = RateLimiter.new(GameConfig.RateLimits.Shop)
local lastBuy: { [any]: number } = {} -- игрок → время последней принятой покупки

local ShopService = {}

-- Идёт ли у игрока поимка (задаёт CatchService): во время поимки магазин закрыт.
ShopService.IsCatching = nil :: ((player: any) -> boolean)?
-- Игрок открыл магазин (задаёт GuideService, D104: шаг 5 мини-обучения).
ShopService.OnOpened = nil :: ((player: any) -> ())?

-- Предварительные цены (боссы без утверждённой цены) — только в Studio с DevMode (проверка магазина).
local function testMode(): boolean
	return RunService:IsStudio() and GameConfig.DevMode
end

function ShopService.Prices(): { [number]: { [string]: number } }
	return CatchRules.Prices(testMode())
end

local function copy(lovibums: { [string]: { [string]: number } }): { [string]: { [string]: number } }
	local out = {}
	for key, byKind in lovibums do
		out[key] = table.clone(byKind)
	end
	return out
end

-- Магазин открыт: обучение D55 пройдено, а пока оно выключено (D75, Throw.OldLoop) — всегда (D103).
local function shopOpen(data: any): boolean
	return not GameConfig.Throw.OldLoop or TutorialRules.ShopAllowed(data)
end

-- Запас, монеты, цены и доступность магазина — владельцу (и атрибут Lovibums — всего штук, для HUD).
function ShopService.Sync(player: any)
	local data = DataService.GetData(player)
	local lovibums = DataService.Lovibums(player)
	if not data or not lovibums then
		return
	end
	local total = 0
	for _, byKind in lovibums do
		for _, n in byKind do
			total += n
		end
	end
	player:SetAttribute("Lovibums", total)
	-- D75: старый цикл выключен — обучения D55 нет, клиенту шаг не передаётся
	local learning = GameConfig.Throw.OldLoop and TutorialRules.IsActive(data)
	player:SetAttribute("Tutorial", if learning then data.tutorial.step else nil)
	Remotes.FireClient(Remotes.Names.LovibumsChanged, player, {
		lovibums = copy(lovibums),
		coins = data.coins,
		prices = ShopService.Prices(),
		open = shopOpen(data),
	})
end

-- Лишние аргументы (прежний клиент слал ещё и количество) не читаются: покупка — всегда набор PerBuy.
local function tryAction(player: any, action: any, level: any, kind: any)
	if not limiter:Allow(player) then
		return
	end
	local data = DataService.GetData(player)
	if not data then
		return
	end
	if action == "Open" then
		ShopService.Sync(player)
		local opened = ShopService.OnOpened
		if opened then
			opened(player) -- D104: шаг 5 мини-обучения
		end
		return
	end
	if action ~= "Buy" then
		return
	end
	if not shopOpen(data) then
		Notify.Send(player, "The Shop opens after the tutorial", "Stop")
		return
	end
	local catching = ShopService.IsCatching
	if catching and catching(player) then
		Notify.Send(player, "The Shop is closed while you're catching", "Stop")
		return
	end
	if os.clock() - (lastBuy[player] or -math.huge) < Catch.BuyGap then
		ShopService.Sync(player) -- повтор той же покупки (двойное нажатие): не принимается
		return
	end
	local price, reason = CatchRules.CheckBuy(ShopService.Prices(), level, kind, data.coins, data.lovibums)
	if not price then
		Notify.Send(player, reason or "Purchase failed", "Stop")
		ShopService.Sync(player)
		return
	end
	if not DataService.BuyLovibums(player, level, kind, price) then
		Notify.Send(player, "Purchase failed", "Stop")
		ShopService.Sync(player)
		return
	end
	lastBuy[player] = os.clock()
	player:SetAttribute("Coins", data.coins)
	DataService.RequestSave(player)
	Log.Debug(
		"ShopService",
		("%s купил %s ×%d (уровень %d) за %d"):format(player.Name, kind, Catch.PerBuy, level, price)
	)
	ShopService.Sync(player)
	Notify.Send(player, Loc.Msg("Shop.Bought", Loc.Name(Catch.Names[kind]), Catch.PerBuy, level), "Go")
end

function ShopService.Init()
	Remotes.Get(Remotes.Names.ShopAction).OnServerEvent:Connect(tryAction)
	Players.PlayerRemoving:Connect(function(player)
		lastBuy[player] = nil
	end)
end

-- Для серверных тестов.
ShopService.Handlers = {
	Action = tryAction,
}

return ShopService
