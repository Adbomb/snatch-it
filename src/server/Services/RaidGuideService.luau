-- Подсказки первой настоящей Судной ночи новичка и счёт его защиты (D119 п. 5; правила — Shared/NewcomerRules). Работает,
-- когда обучение кончилось или пропущено; пока оно идёт, подсказок нет. Раз в Newcomer.Tick секунд по каждому хозяину
-- музея с записью data.newcomer:
--   подготовка — «купи дверь» / «накопи» / «поставь у входа», потом «дверь закрыта»; секунды при монстре на постаменте
--     и видимой подсказке идут в счёт защиты; дверь закрыта — новичок всё понял, защита кончается сразу (D129);
--   Судная ночь — «бей воров» (только если грабить его этой ночью можно, D127) или «иди укради»; ночь защиты записывается
--     номером;
--   утро, после доставки, — одного унесли; уцелели — вместо строки деньги (RaidRewardService).
-- Воров на сервере нет (RaidService.Danger, D136) — ни подсказок, ни траты защиты: ночь с одним Робо-музеем новичка не
-- пугает, к роботу ведёт строка цели (GoalController).
-- Ученику — RaidHint { text, seconds?, door? } (door — пульс щита и кнопок окна «Защита») или nil. Кражу у защищённого
-- запрещают TheftService и DefenseService (взлом двери). Числа — GameConfig.Newcomer.
-- Зависит от DataService, DefenseService, ItemRegistry, PlotService, RaidService, TheftService, Remotes, Shared/NewcomerRules,
-- Shared/GuideRules, Shared/GameTime, Shared/Loc, Config/GameConfig, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local Loc = require(ReplicatedStorage.Shared.Loc)
local NewcomerRules = require(ReplicatedStorage.Shared.NewcomerRules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local PlotService = require(Server.Services.PlotService)
local RaidService = require(Server.Services.RaidService)
local TheftService = require(Server.Services.TheftService)
local Log = require(Server.Util.Log)

local RaidGuideService = {}

local cfg = GameConfig.Newcomer

local TEXTS = {
	Buy = "Buy a Steel Door!",
	Place = "Put the Steel Door at the entrance!",
	Closed = "Door closed! Wait for the night",
	Hit = "Hit thieves near your monster!",
	Snatch = "Your door is closed. Go snatch a monster!",
	Lost = "A thief took one monster. Go catch a new one!",
}
local DOOR = { Buy = true, Save = true, Place = true } -- подсказка о двери: стоит, пока дверь не закрыта

-- Память на время сессии: quiet — сколько секунд обучение молчит; guiding — подсказка о двери уже показана; sent —
-- что на экране; free — os.clock, до которого стоит разовая строка; night — ночь, в которую было что терять.
type Session = { player: any, quiet: number, guiding: boolean, sent: string?, free: number, night: number? }
local sessions: { [number]: Session } = {}

local function sessionOf(player: any): Session
	local s = sessions[player.UserId]
	if not s or s.player ~= player then
		s = { player = player, quiet = 0, guiding = false, sent = nil, free = 0, night = nil }
		sessions[player.UserId] = s
	end
	return s
end

local function displays(userId: number): boolean
	for _, uid in ItemRegistry.GetOwnedBy(userId) do
		local entry = ItemRegistry.Get(uid)
		if entry and entry.state == "Displayed" then
			return true
		end
	end
	return false
end

-- Есть ли сейчас у кого украсть: чужой музей, который грабить можно (RaidService). Закрытую дверь ломают.
local function victims(player: any, event: number?): boolean
	if
		event == nil
		or DataService.GetStat(player, "theftEvent") == event
		or ItemRegistry.GetCarriedBy(player) ~= nil
	then
		return false
	end
	for _, plot in PlotService.GetPlots() do
		local owner = plot.owner
		if owner and owner ~= player and DataService.GetData(owner) and not RaidService.Block(owner, event) then
			return true
		end
	end
	return false
end

-- Подсказка на экран (kind — ключ TEXTS или "Save"); nil — убрать.
local function send(s: Session, kind: string?, seconds: number?)
	if s.sent == kind then
		return
	end
	s.sent = if seconds then nil else kind
	s.free = os.clock() + (seconds or 0)
	local payload = nil
	if kind then
		local text: Loc.Text = TEXTS[kind]
		if kind == "Save" then
			text = Loc.Msg("Newcomer.Save", DefenseService.Door(s.player).price or 0)
		end
		payload = { text = text, seconds = seconds, door = kind == "Buy" or kind == "Place" }
	end
	Remotes.FireClient(Remotes.Names.RaidHint, s.player, payload)
end

-- Утро: после доставки — не унесли ли монстра, один раз за профиль. Чужая сдача ещё сохраняется — подождать её.
local function morning(s: Session, record: NewcomerRules.Record, now: number, state: GameTime.State)
	local night = s.night
	if not night or state.phase == "DoomNight" or GameTime.TheftPhase(now) ~= nil then
		return
	end
	local late = now - state.startsAt
	if late < GameConfig.Time.DeliveryGrace + cfg.MorningDelay or TheftService.IsRobbed(s.player.UserId) then
		return
	end
	s.night = nil
	if late <= cfg.MorningLast and NewcomerRules.Once(record, "Morning") then
		if DataService.GetStat(s.player, "lossEvent") == night then
			send(s, "Lost", cfg.LineHold)
		end
	end
end

local function serve(player: any, dt: number)
	local data = DataService.GetData(player)
	local record = data and data.newcomer
	if type(record) ~= "table" then
		return
	end
	local s = sessionOf(player)
	local now = GameTime.Now()
	local state = GameTime.At(now)
	local event = GameTime.DoomEventId(now)
	local monster = displays(player.UserId)
	local door = DefenseService.Door(player)
	local danger = RaidService.Danger(player)
	local learned = false -- защита новичка изменилась: сохранить
	if state.phase == "DoomNight" and event and monster and danger then
		learned = NewcomerRules.SpendNight(record, event, cfg.HintSeconds) -- единственная ночь его защиты — эта
		s.night = event
	elseif state.phase == "Preparation" and door.closed then
		learned = NewcomerRules.See(record, cfg.HintSeconds, cfg.HintSeconds)
	end
	if learned then
		DataService.RequestSave(player)
	end
	-- обучение идёт или ещё стоит его последняя строка: молчим
	s.quiet = if GuideRules.StepOf(data) == GuideRules.Done then s.quiet + dt else 0
	if s.quiet < GameConfig.Guide.NoteHold then
		send(s, nil)
		return
	end
	if s.guiding and (state.phase ~= "Preparation" or not danger) then
		s.guiding = false
		send(s, nil) -- подготовка кончилась: «Buy a Steel Door!» и пульс щита убрать сразу, не дожидаясь строк ночи
	end
	local kind = danger
		and NewcomerRules.Pick(record, {
			phase = state.phase,
			monster = monster,
			door = door.closed,
			room = door.room,
			guiding = s.guiding,
			stock = door.stock,
			coins = data.coins,
			price = door.price,
			victims = state.phase == "DoomNight" and door.closed and victims(player, event),
			safe = state.phase == "DoomNight" and RaidService.Block(player, event) ~= nil,
		}, cfg.HintSeconds)
	if kind and DOOR[kind] then
		s.guiding = true
		send(s, kind)
		local watching = player:GetAttribute("InCannon") ~= true
			and player:GetAttribute("InFlight") ~= true
			and player:GetAttribute("Catching") == nil
		if watching and NewcomerRules.See(record, dt, cfg.HintSeconds) then
			DataService.RequestSave(player)
		end
		return
	end
	if os.clock() < s.free then
		return -- разовая строка ещё на экране
	end
	if not kind then
		send(s, nil)
		morning(s, record, now, state)
	elseif state.phase ~= "DoomNight" or now - state.startsAt >= cfg.NightDelay then -- сперва — «Raid Night! …»
		NewcomerRules.Once(record, kind)
		DataService.RequestSave(player)
		send(s, kind, cfg.LineHold)
	end
end

function RaidGuideService.OnPlayerLeaving(player: any)
	local s = sessions[player.UserId]
	if s and s.player == player then
		sessions[player.UserId] = nil
	end
end

function RaidGuideService.Init()
	task.spawn(function()
		while true do
			local dt = task.wait(cfg.Tick)
			for _, plot in PlotService.GetPlots() do
				if plot.owner then
					local ok, err = pcall(serve, plot.owner, dt)
					if not ok then
						Log.Warn("RaidGuideService", "подсказки новичка: " .. tostring(err))
					end
				end
			end
		end
	end)
end

-- Для серверных тестов: один такт длиной dt секунд и память сессии.
RaidGuideService.Handlers = { Serve = serve, Session = sessionOf, Victims = victims }

return RaidGuideService
