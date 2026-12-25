-- Игровое время на сервере (D37): раз в GameConfig.Time.TickSeconds считает фазу (Shared/GameTime); при смене —
-- атрибуты ReplicatedStorage для клиентов (Phase, Day, Cycle, PhaseStartsAt, PhaseEndsAt) и вызов подписчиков
-- OnPhaseChanged (ночь, обновление слотов боссов, Судная ночь). День стал длиннее (тихий круг, D126 п. 12) — только
-- атрибуты, подписчиков не зовёт. В Studio — ускорение и переход к фазе (DevTools).
-- Зависит от Shared/GameTime, GameConfig, Util/OwnerTest, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local Log = require(ServerScriptService.Server.Util.Log)
local OwnerTest = require(ServerScriptService.Server.Util.OwnerTest)

type Listener = (state: GameTime.State, previous: GameTime.State?) -> ()

local listeners: { Listener } = {}
local current: GameTime.State? = nil

local TimeService = {}

-- Задаёт QuietNightService. Before — в каждой проверке времени до объявления фазы: не стал ли круг тихим. Skipped —
-- время перевели в круг cycle (SkipTo, ResetClock); quiet — ему разрешено стать тихим.
TimeService.Before = nil :: (() -> ())?
TimeService.Skipped = nil :: ((cycle: number, quiet: boolean) -> ())?

-- Подписка на смену фазы: listener(новая, прежняя). Вызывается в отдельном потоке.
function TimeService.OnPhaseChanged(listener: Listener)
	table.insert(listeners, listener)
end

function TimeService.Current(): GameTime.State
	return current or GameTime.Current()
end

local function publish(state: GameTime.State)
	ReplicatedStorage:SetAttribute("Phase", state.phase)
	ReplicatedStorage:SetAttribute("Day", state.day)
	ReplicatedStorage:SetAttribute("Cycle", state.cycle)
	ReplicatedStorage:SetAttribute("PhaseStartsAt", state.startsAt)
	ReplicatedStorage:SetAttribute("PhaseEndsAt", state.endsAt)
end

-- Проверка смены фазы; при смене — атрибуты и подписчики.
local function update()
	local before = TimeService.Before
	if before then
		local ok, err = pcall(before) -- ошибка там не должна остановить время
		if not ok then
			Log.Warn("TimeService", "тихая ночь: " .. tostring(err))
		end
	end
	local state = GameTime.Current()
	local previous = current
	if previous and previous.phase == state.phase and previous.startsAt == state.startsAt then
		if previous.endsAt ~= state.endsAt then
			current = state
			publish(state)
		end
		return
	end
	current = state
	publish(state)
	Log.Debug(
		"TimeService",
		("%s, день %d (круг %d), %.0f с"):format(
			GameTime.Names[state.phase],
			state.day,
			state.cycle,
			state.endsAt - state.startsAt
		)
	)
	for _, listener in listeners do
		task.spawn(listener, state, previous)
	end
end

function TimeService.Init()
	update()
	task.spawn(function()
		while true do
			task.wait(GameConfig.Time.TickSeconds)
			update()
		end
	end)
end

local function skipped(t: number, quiet: boolean?)
	local hook = TimeService.Skipped
	if hook then
		hook(GameTime.Plan(t).cycle, quiet == true)
	end
end

-- Studio: ускорение времени (scale раз). Текущий момент игры сохраняется, дальше время идёт быстрее.
function TimeService.SetScale(scale: number)
	if not RunService:IsStudio() or type(scale) ~= "number" or scale <= 0 then
		return
	end
	local now = GameTime.Now()
	ReplicatedStorage:SetAttribute("TimeAnchorReal", workspace:GetServerTimeNow())
	ReplicatedStorage:SetAttribute("TimeAnchorGame", now)
	ReplicatedStorage:SetAttribute("TimeScale", scale)
	update()
end

-- Studio и тестовый сервер владельца (Util/OwnerTest, команды /day и /night): перейти к ближайшему впереди началу фазы
-- phase минус secondsBefore. Ищет по расписанию, и круг, в который попали, тихим не становится; quiet = true — становится
-- по общему правилу (тесты тихой ночи). Возвращает новую фазу.
function TimeService.SkipTo(phase: GameTime.Phase, secondsBefore: number?, quiet: boolean?): GameTime.State?
	if not (RunService:IsStudio() or OwnerTest.IsTestServer()) then
		return nil
	end
	local t = GameTime.Now()
	local target: number? = nil
	for _ = 1, 4 * GameConfig.Time.DoomEvery do
		local state = GameTime.Plan(t)
		t = state.endsAt + 1e-3
		local nextState = GameTime.Plan(t)
		if nextState.phase == phase then
			target = nextState.startsAt
			break
		end
	end
	if not target then
		return nil
	end
	local landing = target - (secondsBefore or 0)
	local scale = ReplicatedStorage:GetAttribute("TimeScale")
	ReplicatedStorage:SetAttribute("TimeAnchorReal", workspace:GetServerTimeNow())
	ReplicatedStorage:SetAttribute("TimeAnchorGame", landing)
	ReplicatedStorage:SetAttribute("TimeScale", if type(scale) == "number" then scale else 1)
	skipped(landing, quiet)
	update()
	return TimeService.Current()
end

-- Studio: вернуть общее время без ускорения.
function TimeService.ResetClock()
	if not RunService:IsStudio() then
		return
	end
	ReplicatedStorage:SetAttribute("TimeScale", nil)
	ReplicatedStorage:SetAttribute("TimeAnchorReal", nil)
	ReplicatedStorage:SetAttribute("TimeAnchorGame", nil)
	skipped(GameTime.Now())
	update()
end

-- Для серверных тестов: проверить смену фазы сейчас, не дожидаясь такта.
TimeService.Update = update

return TimeService
