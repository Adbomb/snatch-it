-- Магазин Ловибумов (D55, D61, D121): продаются Турбо и Мега, Бум бесплатный. Одна покупка — набор из Catch.PerBuy (3)
-- штук; цена — по зоне, куда достаёт сила игрока (ThrowRules.ReachZone, Config/Catch.ZonePrice). Клиент шлёт вид и цену,
-- которую видит: у сервера больше (сила выросла) — отказ «Price changed», монеты целы. Аргументы проверяет
-- Shared/CatchRules.CheckBuy; монеты и запас меняются в одном кадре (DataService.BuyLovibums). Отказ: обучение D55 не
-- пройдено, идёт поимка (CatchService; старый цикл). Повторная покупка раньше Catch.BuyGap после принятой не принимается
-- (двойное нажатие — одна покупка), поток запросов режет RateLimits.Shop. Владельцу — LovibumsChanged: запас, монеты,
-- открыт ли магазин; цену клиент считает сам по атрибуту Strength теми же правилами.
-- Тексты со вставками — Loc.Msg (D105). Зависит от Loc, DataService, Shared/CatchRules, Shared/StoreRules, Shared/ThrowRules,
-- Shared/TutorialRules, Remotes, Config/GameConfig, Util/RateLimiter, Util/Notify, Util/Log.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local CatchRules = require(ReplicatedStorage.Shared.CatchRules)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local StoreRules = require(ReplicatedStorage.Shared.StoreRules)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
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

-- Нельзя ли игроку продавать платные случайные предметы (D143: монеты продаются за Robux, поэтому и Turbo с Mega):
-- задаёт StoreService.
ShopService.IsRestricted = nil :: ((player: any) -> boolean)?

-- Магазин открыт: обучение D55 пройдено, а пока оно выключено (D75, Throw.OldLoop) — всегда (D103).
local function shopOpen(data: any): boolean
	return not GameConfig.Throw.OldLoop or TutorialRules.ShopAllowed(data)
end

-- Запас, монеты и доступность магазина — владельцу (и атрибут Lovibums — всего штук, для HUD).
function ShopService.Sync(player: any)
	local data = DataService.GetData(player)
	local lovibums = DataService.Lovibums(player)
	if not data or not lovibums then
		return
	end
	local total = 0
	for _, n in lovibums do
		total += n
	end
	player:SetAttribute("Lovibums", total)
	-- D75: старый цикл выключен — обучения D55 нет, клиенту шаг не передаётся
	local learning = GameConfig.Throw.OldLoop and TutorialRules.IsActive(data)
	player:SetAttribute("Tutorial", if learning then data.tutorial.step else nil)
	Remotes.FireClient(Remotes.Names.LovibumsChanged, player, {
		lovibums = table.clone(lovibums),
		coins = data.coins,
		open = shopOpen(data),
	})
end

-- kind — вид, seen — цена, которую видит игрок. Количество не принимается: покупка — всегда набор PerBuy.
local function tryAction(player: any, action: any, kind: any, seen: any)
	if not limiter:Allow(player) then
		return
	end
	local data = DataService.GetData(player)
	if not data then
		return
	end
	if action == "Open" then
		ShopService.Sync(player)
		return
	end
	if action ~= "Buy" then
		return
	end
	if not shopOpen(data) then
		Notify.Send(player, "The Shop opens after the tutorial", "Stop")
		return
	end
	local restricted = ShopService.IsRestricted
	if restricted and restricted(player) then
		Notify.Send(player, StoreRules.Restricted, "Stop")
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
	local zone = ThrowRules.ReachZone(data.strength)
	local price, reason = CatchRules.CheckBuy(zone, kind, seen, data.coins, DataService.Lovibums(player))
	if not price then
		Notify.Send(player, reason or "Purchase failed", "Stop")
		ShopService.Sync(player)
		return
	end
	if not DataService.BuyLovibums(player, kind, price) then
		Notify.Send(player, "Purchase failed", "Stop")
		ShopService.Sync(player)
		return
	end
	lastBuy[player] = os.clock()
	player:SetAttribute("Coins", data.coins)
	DataService.RequestSave(player)
	Log.Debug(
		"ShopService",
		("%s купил %s ×%d (цена зоны %d) за %d"):format(player.Name, kind, Catch.PerBuy, zone, price)
	)
	ShopService.Sync(player)
	Notify.Send(player, Loc.Msg("Shop.Bought", Loc.Name(Catch.Names[kind]), Catch.PerBuy), "Go")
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
