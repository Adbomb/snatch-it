-- Тихая ночь (D126 п. 12, D129): решает, есть ли кого грабить, один раз за круг — перед подготовкой (за
-- GameConfig.Time.QuietLead секунд, до объявления фазы: TimeService.Before), и только «громкая → тихая». Объявили
-- подготовку — Судная ночь будет вся, кто бы ни вышел. Тихий круг — атрибут RaidQuiet на ReplicatedStorage с его номером:
-- фазу подменяет Shared/GameTime.At, у сервера и у клиентов. Сервер запустился внутри подготовки или Судной ночи — круг
-- сразу тихий. Круг, в который перевели время (TimeService.SkipTo), — громкий, если тест не попросил иначе; попал в
-- середину подготовки — решается там, и поставленная защита возвращается в запас. Выключатель — GameConfig.Time.QuietNight.
-- Есть ли кого грабить прямо сейчас (D137) — атрибут RaidNobody там же, раз в GameConfig.Time.NobodyCheck секунд: пока он
-- стоит, таймер, обучение и карточка Судную ночь не обещают. На решение о ночи он не влияет. Не стоит и тогда, когда
-- может прийти робот (MayCome, задаёт NeighborService).
-- Робо-музей (D136): робот — жертва, но не вор: ночь, где грабить больше некого, с ним громкая.
-- Зависит от DataService, DefenseService, PlotService, RaidService, TimeService, Shared/GameTime, Shared/NeighborRules,
-- Shared/QuietRules, Shared/RaidRules, GameConfig, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local QuietRules = require(ReplicatedStorage.Shared.QuietRules)
local RaidRules = require(ReplicatedStorage.Shared.RaidRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local PlotService = require(Server.Services.PlotService)
local RaidService = require(Server.Services.RaidService)
local TimeService = require(Server.Services.TimeService)
local Log = require(Server.Util.Log)

local cfg = GameConfig.Time
local ATTRIBUTE = "RaidQuiet"
local NOBODY = "RaidNobody"

local done: GameTime.State? = nil -- подготовка, перед которой решали в последний раз
local loud: number? = nil -- круг, в который перевели время: тихим не становится

local QuietNightService = {}

-- Для серверных тестов: кого считать настоящими игроками (настоящий игрок Studio — не в счёт). nil — все хозяева музеев,
-- кроме робота.
QuietNightService.Owners = nil :: (() -> { any })?

-- Придёт ли к ближайшей ночи робот (задаёт NeighborService).
QuietNightService.MayCome = nil :: (() -> boolean)?

-- Настоящие игроки с музеем и загруженным профилем.
function QuietNightService.Players(): { any }
	local owners = {}
	if QuietNightService.Owners then
		owners = QuietNightService.Owners()
	else
		for _, plot in PlotService.GetPlots() do
			if plot.owner and not NeighborRules.Is(plot.owner) then
				table.insert(owners, plot.owner)
			end
		end
	end
	local list = {}
	for _, owner in owners do
		if DataService.GetData(owner) then
			table.insert(list, owner)
		end
	end
	return list
end

-- Хозяин глазами правила. Судная ночь ещё впереди, номера у неё нет: защита новичка (D119) без номера не действует, он
-- считается доступным.
function QuietNightService.Look(owner: any): QuietRules.Museum
	return {
		victim = RaidService.Block(owner, nil) == nil,
		-- ученику красть нельзя (TheftService); робот не крадёт
		thief = not NeighborRules.Is(owner) and not RaidRules.IsStudent(DataService.GetData(owner)),
	}
end

-- Музеи настоящих игроков и робота.
local function museums(): { QuietRules.Museum }
	local list = {}
	for _, owner in QuietNightService.Players() do
		table.insert(list, QuietNightService.Look(owner))
	end
	for _, plot in PlotService.GetPlots() do
		if NeighborRules.Is(plot.owner) and DataService.GetData(plot.owner :: any) then
			table.insert(list, QuietNightService.Look(plot.owner))
		end
	end
	return list
end

-- Почему ночь тихая или громкая: сколько музеев, сколько из них можно грабить, сколько хозяев могут красть.
function QuietNightService.Reason(): (number, number, number)
	local list = museums()
	local victims, thieves = 0, 0
	for _, museum in list do
		victims += if museum.victim then 1 else 0
		thieves += if museum.thief then 1 else 0
	end
	return #list, victims, thieves
end

local function decide()
	local state = QuietRules.Due(GameTime.Now(), cfg.QuietLead, done)
	if not state then
		return
	end
	done = state
	local cycle = state.cycle
	if cycle == loud or cycle == GameTime.Quiet() or not QuietRules.Quiet(museums()) then
		return
	end
	ReplicatedStorage:SetAttribute(ATTRIBUTE, cycle)
	Log.Debug(
		"QuietNightService",
		("круг %d — тихий: грабить некого (музеев %d, можно грабить %d, могут красть %d)"):format(
			cycle,
			QuietNightService.Reason()
		)
	)
	DefenseService.CallOff() -- время могли перевести в середину подготовки, когда защита уже стоит
end

-- Есть ли сейчас кого грабить; атрибут пишется только при смене.
local function look()
	local mayCome = QuietNightService.MayCome
	local nobody = if QuietRules.Quiet(museums()) and not (mayCome and mayCome()) then true else nil
	if ReplicatedStorage:GetAttribute(NOBODY) ~= nobody then
		ReplicatedStorage:SetAttribute(NOBODY, nobody)
	end
end

-- Сервер запустился внутри подготовки или Судной ночи: к ней никто не готовился.
local function start()
	local state = GameTime.Plan(GameTime.Now())
	if state.phase == "Preparation" or state.phase == "DoomNight" then
		ReplicatedStorage:SetAttribute(ATTRIBUTE, state.cycle)
		Log.Debug(
			"QuietNightService",
			("круг %d — тихий: сервер запустился в его конце"):format(state.cycle)
		)
	end
end

-- До TimeService.Init: первая же фаза объявляется уже с учётом тихого круга.
function QuietNightService.Init()
	if not cfg.QuietNight then
		return
	end
	TimeService.Before = decide
	TimeService.Skipped = function(cycle, quiet)
		done = nil
		loud = if quiet then nil else cycle
		if not quiet then
			ReplicatedStorage:SetAttribute(ATTRIBUTE, nil) -- и прошлый круг: сразу после него — окно доставки
		end
	end
	start()
	task.spawn(function()
		while true do
			look()
			task.wait(cfg.NobodyCheck)
		end
	end)
end

-- Для серверных тестов: «сервер запустился сейчас» и «посмотри, есть ли кого грабить».
QuietNightService.Handlers = { Start = start, Look = look }

return QuietNightService
