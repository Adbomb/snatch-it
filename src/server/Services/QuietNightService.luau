-- Тихая ночь (D126 п. 12): решает, есть ли кого грабить, дважды — в начале подготовки и в начале Судной ночи (за
-- GameConfig.Time.QuietLead секунд, до объявления фазы: TimeService.Before), и только «громкая → тихая». Тихий круг —
-- атрибут RaidQuiet на ReplicatedStorage с его номером: фазу подменяет Shared/GameTime.At, у сервера и у клиентов.
-- Стала тихой — поставленная защита сразу возвращается в запас; стала в начале ночи — новичку с монстром на постаменте
-- эта ночь засчитана как ночь защиты (D119): иначе сервер новичков был бы тихим всегда. Сервер запустился внутри
-- подготовки или Судной ночи — круг сразу тихий. Круг, в который перевели время (TimeService.SkipTo), — громкий, если
-- тест не попросил иначе. Выключатель — GameConfig.Time.QuietNight.
-- Зависит от DataService, DefenseService, PlotService, RaidGuideService, RaidService, TimeService, Shared/GameTime,
-- Shared/QuietRules, Shared/RaidRules, GameConfig, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local QuietRules = require(ReplicatedStorage.Shared.QuietRules)
local RaidRules = require(ReplicatedStorage.Shared.RaidRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local PlotService = require(Server.Services.PlotService)
local RaidGuideService = require(Server.Services.RaidGuideService)
local RaidService = require(Server.Services.RaidService)
local TimeService = require(Server.Services.TimeService)
local Log = require(Server.Util.Log)

local cfg = GameConfig.Time
local ATTRIBUTE = "RaidQuiet"

local done: GameTime.State? = nil -- какая фаза решена последней
local loud: number? = nil -- круг, в который перевели время: тихим не становится

local QuietNightService = {}

-- Для серверных тестов: кого считать на сервере (настоящий игрок Studio — не в счёт). nil — все хозяева музеев.
QuietNightService.Owners = nil :: (() -> { any })?

local function owners(): { any }
	if QuietNightService.Owners then
		return QuietNightService.Owners()
	end
	local list = {}
	for _, plot in PlotService.GetPlots() do
		if plot.owner then
			table.insert(list, plot.owner)
		end
	end
	return list
end

-- Хозяева с загруженным профилем глазами правила. event — номер Судной ночи; nil — она ещё впереди (начало подготовки):
-- защиты новичка (D119) без номера нет, он считается доступным.
local function museums(event: number?): { QuietRules.Museum }
	local list = {}
	for _, owner in owners() do
		local data = DataService.GetData(owner)
		if data then
			table.insert(list, {
				victim = RaidService.Block(owner, event) == nil,
				thief = not RaidRules.IsStudent(data), -- ученику красть нельзя (TheftService)
			})
		end
	end
	return list
end

local function decide()
	local state = QuietRules.Due(GameTime.Now(), cfg.QuietLead, done)
	if not state then
		return
	end
	done = state
	local cycle = state.cycle
	local event = if state.phase == "DoomNight" then cycle else nil
	if cycle == loud or cycle == GameTime.Quiet() or not QuietRules.Quiet(museums(event)) then
		return
	end
	ReplicatedStorage:SetAttribute(ATTRIBUTE, cycle)
	Log.Debug(
		"QuietNightService",
		("круг %d — тихий: грабить некого (%s)"):format(cycle, state.phase)
	)
	DefenseService.CallOff() -- и в подготовку: время могли перевести в её середину, когда защита уже стоит
	if event then
		for _, owner in owners() do
			RaidGuideService.SpendNight(owner, event)
		end
	end
end

-- Сервер запустился внутри подготовки или Судной ночи: к ней никто не готовился.
local function start()
	local state = GameTime.Plan(GameTime.Now())
	if state.phase == "Preparation" or state.phase == "DoomNight" then
		ReplicatedStorage:SetAttribute(ATTRIBUTE, state.cycle)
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
end

-- Для серверных тестов: «сервер запустился сейчас».
QuietNightService.Handlers = { Start = start }

return QuietNightService
