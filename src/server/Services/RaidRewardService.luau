-- Деньги хозяину за Судную ночь (D126 п. 9). Вора с добычей сбили — доля SavedShare цены устройств, стоявших этой ночью
-- (DefenseService.NightPrice), раз за ночь; не из чего платить или уже заплачено — только строка. Номер оплаченной ночи —
-- stats.savedEvent. Вору, чей хозяин вышел, платит TheftService. Числа — GameConfig.Raid.
-- Зависит от DataService, DefenseService, IncomeService, TheftService, Util/Notify, Shared/Loc, Shared/NumberFormat,
-- Config/GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Loc = require(ReplicatedStorage.Shared.Loc)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local IncomeService = require(Server.Services.IncomeService)
local TheftService = require(Server.Services.TheftService)
local Notify = require(Server.Util.Notify)

local cfg = GameConfig.Raid

local RaidRewardService = {}

-- Заплатить amount один раз за ночь event (stat — где записан её номер). false — нечего, уже заплачено или игрок вышел.
local function payOnce(owner: any, stat: string, event: number, amount: number): boolean
	if amount <= 0 or DataService.GetStat(owner, stat) == event then
		return false
	end
	DataService.SetStat(owner, stat, event)
	return IncomeService.Give(owner, amount)
end

local function saved(owner: any, event: number)
	local amount = math.floor(DefenseService.NightPrice(owner) * cfg.SavedShare + 0.5)
	local paid = payOnce(owner, "savedEvent", event, amount)
	Notify.Send(
		owner,
		if paid then Loc.Msg("Raid.Saved", NumberFormat.Short(amount)) else "You saved your monster!",
		"Go"
	)
end

function RaidRewardService.Init()
	TheftService.OnSaved(saved)
end

return RaidRewardService
