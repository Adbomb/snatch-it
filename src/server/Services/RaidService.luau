-- Можно ли грабить музей (D126 п. 1): факты о хозяине из профиля — в чистое правило Shared/RaidRules.
-- Гость (D126 п. 8): Enter решает при входе, до записи stats.nightSeen — номера ночи, которую игрок застал: её пишут всем
-- на сервере в начале подготовки и входящим после. Сам напал (Expose) — до конца ночи грабят, как всех.
-- Danger — есть ли у игрока вор: в Робо-музее (D136) хозяин никого не грабит, и новичка тогда не пугают.
-- Changed — ответ мог измениться посреди ночи: взломали дверь, вор начал или кончил кражу, у
-- игрока снята защита (знак — RaidSignService).
-- Зависит от DataService, PlotService, TimeService, Shared/GameTime, Shared/NeighborRules, Shared/RaidRules,
-- Shared/NewcomerRules, GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local NewcomerRules = require(ReplicatedStorage.Shared.NewcomerRules)
local RaidRules = require(ReplicatedStorage.Shared.RaidRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local PlotService = require(Server.Services.PlotService)
local TimeService = require(Server.Services.TimeService)

local cfg = GameConfig.Raid

-- игрок → номер ночи, на которую он пришёл гостем, и не напал ли он сам
local guests: { [any]: { night: number, safe: boolean } } = {}

local RaidService = {}

-- Сколько монстров на постаментах и крыше: по профилю, поэтому тот, что сейчас в руках у вора, ещё в счёте.
local function displayed(data: any): number
	local count = 0
	for _, record in if data then data.items else {} do
		if type(record) == "table" and record.place == "slot" then
			count += 1
		end
	end
	return count
end

-- Игрок вошёл (профиль загружен). true — гость ближайшей ночи: бить его тоже нельзя (PvpService).
function RaidService.Enter(player: any): boolean
	local data = DataService.GetData(player)
	local now = GameTime.Now()
	local state = GameTime.At(now)
	if not data or (state.phase ~= "Preparation" and state.phase ~= "DoomNight") then
		return false
	end
	local soon = state.phase == "DoomNight" or state.endsAt - now < cfg.GuestLead
	local guest = RaidRules.IsGuest(data.stats, if soon then state.cycle else nil, os.time(), cfg.GuestReturn)
	guests[player] = if guest then { night = state.cycle, safe = true } else nil
	DataService.SetStat(player, "nightSeen", state.cycle)
	return guest
end

-- Пришёл ли игрок гостем на ночь event (в том числе тот, кто потом напал сам).
function RaidService.IsGuest(player: any, event: number?): boolean
	local guest = guests[player]
	return guest ~= nil and guest.night == event
end

-- Гость сам напал (попал ударом, начал кражу или взлом): больше не под защитой.
function RaidService.Expose(player: any)
	if guests[player] then
		guests[player].safe = false
	end
end

-- Игрок вышел (PlayerSession.Leave, до закрытия профиля).
function RaidService.OnPlayerLeaving(player: any)
	guests[player] = nil
	DataService.SetStat(player, "leftAt", os.time())
end

-- Почему хозяина owner нельзя грабить в Судную ночь event (GameTime.DoomEventId); nil — можно.
function RaidService.Block(owner: any, event: number?): RaidRules.Reason?
	local data = DataService.GetData(owner)
	return RaidRules.Block({
		student = RaidRules.IsStudent(data),
		newcomer = NewcomerRules.Protected(data, event, GameConfig.Newcomer.HintSeconds),
		guest = RaidService.IsGuest(owner, event) and guests[owner].safe,
		robbed = event ~= nil and DataService.GetStat(owner, "lossEvent") == event,
		displayed = displayed(data),
		items = DataService.CountItems(owner),
	})
end

-- То же для вора: строка отказа или nil.
function RaidService.Refusal(owner: any, event: number?): string?
	local reason = RaidService.Block(owner, event)
	return if reason then RaidRules.Texts[reason] else nil
end

-- Есть ли на сервере, кроме player, настоящий игрок, который может красть (не робот и не ученик).
function RaidService.Danger(player: any): boolean
	for _, plot in PlotService.GetPlots() do
		local owner = plot.owner
		if owner and owner ~= player and not NeighborRules.Is(owner) then
			local data = DataService.GetData(owner)
			if data and not RaidRules.IsStudent(data) then
				return true
			end
		end
	end
	return false
end

function RaidService.Init()
	TimeService.OnPhaseChanged(function(state)
		if state.phase ~= "Preparation" and state.phase ~= "DoomNight" then
			return
		end
		for _, plot in PlotService.GetPlots() do
			if plot.owner then
				DataService.SetStat(plot.owner, "nightSeen", state.cycle)
			end
		end
	end)
end

local hooks: { () -> () } = {}

function RaidService.OnChanged(callback: () -> ())
	table.insert(hooks, callback)
end

function RaidService.Changed()
	for _, hook in hooks do
		hook()
	end
end

return RaidService
