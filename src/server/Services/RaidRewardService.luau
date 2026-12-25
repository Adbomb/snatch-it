-- Деньги хозяину за Судную ночь (D126 п. 9), каждые — раз за ночь; номер оплаченной ночи — stats.savedEvent и
-- stats.morningEvent:
--   вора с добычей сбили — доля SavedShare цены устройств, стоявших этой ночью (DefenseService.NightPrice); не из чего
--     платить или уже заплачено — только строка;
--   утро, окно сдачи закрылось — доход экспонатов (без босса) за MorningSeconds: всем, кто застал конец Судной ночи и до
--     этого мига не вышел, кроме гостей (RaidService). В тихую ночь фазы «Судная ночь» нет — нет и этих денег. Строка о
--     них — на MorningNoteDelay секунд позже, если хозяин ещё в игре (D127).
-- Вору, чей хозяин вышел, платит TheftService. Роботу (D136) не платят. Числа — GameConfig.Raid.
-- Зависит от DataService, DefenseService, IncomeService, PlotService, RaidService, TheftService, TimeService, Util/Notify,
-- Shared/GameTime, Shared/Loc, Shared/NeighborRules, Shared/NumberFormat, Config/GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local Loc = require(ReplicatedStorage.Shared.Loc)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local IncomeService = require(Server.Services.IncomeService)
local PlotService = require(Server.Services.PlotService)
local RaidService = require(Server.Services.RaidService)
local TheftService = require(Server.Services.TheftService)
local TimeService = require(Server.Services.TimeService)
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
	if NeighborRules.Is(owner) then
		return
	end
	local amount = math.floor(DefenseService.NightPrice(owner) * cfg.SavedShare + 0.5)
	local paid = payOnce(owner, "savedEvent", event, amount)
	Notify.Send(
		owner,
		if paid then Loc.Msg("Raid.Saved", NumberFormat.Short(amount)) else "You saved your monster!",
		"Go"
	)
end

-- Судная ночь event кончилась: дождаться конца окна сдачи и чужой сдачи из этого музея — платим за то, что осталось.
local function morning(owner: any, event: number)
	while GameTime.DoomEventId(GameTime.Now()) == event or TheftService.IsRobbed(owner.UserId) do
		task.wait(GameConfig.Theft.CheckSeconds)
	end
	if not DataService.GetData(owner) then
		return -- вышел до утра
	end
	local amount = IncomeService.TotalFor(owner.UserId) * cfg.MorningSeconds
	if not payOnce(owner, "morningEvent", event, amount) then
		return
	end
	-- на телефоне видно только последнее уведомление: сначала прочтут, что украли и что вернулось
	task.wait(cfg.MorningNoteDelay)
	if DataService.GetData(owner) then -- не вышел за это время
		Notify.Send(owner, Loc.Msg("Raid.Morning", NumberFormat.Short(amount)), "Go")
	end
end

function RaidRewardService.Init()
	TheftService.OnSaved(saved)
	TimeService.OnPhaseChanged(function(state, previous)
		if not previous or previous.phase ~= "DoomNight" or state.phase == "DoomNight" then
			return
		end
		for _, plot in PlotService.GetPlots() do
			local owner = plot.owner
			local real = owner and not NeighborRules.Is(owner)
			if real and DataService.GetData(owner) and not RaidService.IsGuest(owner, previous.cycle) then
				task.spawn(morning, owner, previous.cycle)
			end
		end
	end)
end

return RaidRewardService
