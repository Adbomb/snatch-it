-- Робо-музей (D136): игрок, который на сервере один, Судной ночи не видел — грабить некого. Когда среди настоящих игроков
-- есть кому красть, а красть не у кого, свободный участок занимает робот: тестовый игрок (Tests/TestPlayer) с профилем в
-- памяти и меткой IsNeighbor. Грабят его в Судную ночь по обычным правилам; сам он ничего не делает и монет не получает:
-- манекен невидим и стоит в небе. Правила — Shared/NeighborRules, числа — GameConfig.Neighbor.
--   Приход и уход — раз в CheckSeconds; живому игроку, которому не хватило участка, робот уступает сразу, в любую фазу
--     (PlotService.OnFull): кто нёс его монстра, получает деньги (D126 п. 9), как при выходе любого хозяина.
--   Музей — под самого слабого из тех, кто может красть: уровень его музея (2–5), четыре монстра из зоны, куда достаёт его
--     сила. Каждую обычную ночь украденное возмещается; сменилась зона — монстры новые. Дверь и ловушка — в подготовку
--     (вошёл посреди неё — сразу), если он уже крал удачно.
--   Ensure(player) — кнопка «Raid» на тестовом сервере владельца (Services/OwnerTestService): робот нужен сейчас, условия
--     прихода не проверяются. Возвращает, что помешало (Refusal); nil — готово. Ждёт (профиль, модели);
--   Current() — робот или nil; Remove() — вышел, участок свободен; Hold(true) — сам не приходит (серверные тесты).
-- Кто настоящий — QuietNightService.Players; ему же отсюда — может ли робот прийти (RaidNobody, D137).
-- Зависит от DataService, DefenseService, ItemRegistry, MoveGuard, MuseumService, PlayerSession, PlotService, PvpService,
-- QuietNightService, TheftService, TimeService, Shared/DefenseRules, GameTime, NeighborRules, RaidRules, ThrowRules,
-- Config/GameConfig, Tests/TestPlayer, Util/OwnerTestProfile, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local RaidRules = require(ReplicatedStorage.Shared.RaidRules)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local MoveGuard = require(Server.Services.MoveGuard)
local MuseumService = require(Server.Services.MuseumService)
local PlayerSession = require(Server.Services.PlayerSession)
local PlotService = require(Server.Services.PlotService)
local PvpService = require(Server.Services.PvpService)
local QuietNightService = require(Server.Services.QuietNightService)
local TheftService = require(Server.Services.TheftService)
local TimeService = require(Server.Services.TimeService)
local TestPlayer = require(Server.Tests.TestPlayer)
local Log = require(Server.Util.Log)
local OwnerTestProfile = require(Server.Util.OwnerTestProfile)

local cfg = GameConfig.Neighbor

export type Refusal = "NoPlot" | "NotEntered" | "NotStocked" -- нет участка, не вошёл, монстры не встали

local host: any = nil
local zone: number? = nil -- зона, из которой монстры робота
local working = false -- робот входит или меняет монстров: другое действие ждёт
local held = false
local idle = 0 -- сколько секунд подряд он не нужен
local random = Random.new()

local NeighborService = {}

-- Для кого робот: самый слабый из настоящих игроков, кто может красть. nil — такого нет.
local function target(): any
	local list = {}
	for _, player in QuietNightService.Players() do
		local data = DataService.GetData(player)
		table.insert(list, { player = player, strength = data.strength, thief = not RaidRules.IsStudent(data) })
	end
	return NeighborRules.Weakest(list)
end

-- Что стоит у робота: вид → true.
local function species(robot: any): { [string]: boolean }
	local list = {}
	for _, uid in ItemRegistry.GetOwnedBy(robot.UserId) do
		local entry = ItemRegistry.Get(uid)
		if entry then
			list[entry.itemId] = true
		end
	end
	return list
end

-- Убрать монстров с постаментов: у игрока сменилась зона. Тех, кого сейчас крадут, не трогает.
local function clear(robot: any)
	local plot = PlotService.GetPlotOf(robot)
	for _, uid in ItemRegistry.GetOwnedBy(robot.UserId) do
		local entry = ItemRegistry.Get(uid)
		if plot and entry and entry.state == "Displayed" and entry.slot then
			DataService.RemoveItem(robot, uid)
			ItemRegistry.Unload(uid)
			MuseumService.EmptyPlace(plot, entry.slot, entry.part)
		end
	end
end

-- Музей робота — под игрока player: уровень, на свободных местах — монстры его зоны. false — не вышло. Ждёт (модели).
local function stock(robot: any, player: any): boolean
	local own = DataService.GetData(player)
	if not own then
		return false
	end
	local at = ThrowRules.ReachZone(own.strength)
	if zone ~= at then
		clear(robot)
		zone = at
	end
	local slots = {}
	for slot in cfg.Monsters do
		table.insert(slots, slot)
	end
	local level = NeighborRules.Level(cfg, own.museumLevel)
	local placed = OwnerTestProfile.Place(robot, level, slots, function(slot)
		return NeighborRules.Pick(ThrowRules.Pool(at), species(robot), random:NextNumber()), cfg.Monsters[slot], at
	end)
	return placed ~= nil
end

-- Защита на эту ночь — теми же обработчиками, что окно «Защита». Что уже стоит, не трогается.
local function guard(robot: any, player: any)
	local data, own = DataService.GetData(robot), DataService.GetData(player)
	local defense = DataService.Defense(robot)
	if not data or not own or not defense then
		return
	end
	local installed = DefenseService.Handlers.Museum(robot.UserId).installed
	for _, kind in NeighborRules.Guard(cfg, data.museumLevel, own.stats.thefts) do
		if installed[kind] then
			continue
		end
		-- запас остаётся с ночи, которая стала тихой: тогда второе не нужно
		if DefenseRules.Stock(defense.owned, kind, data.museumLevel) < 1 then
			DefenseRules.Add(defense.owned, kind, data.museumLevel, 1)
		end
		robot:ClearSent() -- в журнале — только отказ этой установки
		DefenseService.Handlers.Action(robot, "Install", kind, cfg.Spots[kind])
		if not installed[kind] then
			Log.Warn("NeighborService", ("%s не встала: %s"):format(kind, table.concat(robot:Notices(), "; ")))
		end
	end
end

-- Музей под player; в подготовку — сразу и защита: пока модели собирались, она могла начаться. false — не вышло.
local function serve(robot: any, player: any): boolean
	if not stock(robot, player) or host ~= robot then
		return false
	end
	if TimeService.Current().phase == "Preparation" then
		guard(robot, player)
	end
	return true
end

function NeighborService.Current(): any
	return host
end

-- Робот выходит сразу: участок свободен, кто нёс его монстра — получает деньги (TheftService.OnPlayerLeaving).
function NeighborService.Remove()
	local left = host
	if not left then
		return
	end
	host, zone, idle = nil, nil, 0
	left.Parent = nil
	PlayerSession.Leave(left)
	left.Character:Destroy()
end

-- Робот входит на свободный участок, музей — под player. false — не вышло или его уже попросили выйти.
local function enter(player: any): boolean
	local new = TestPlayer.new(NeighborRules.Name) :: any
	new.IsNeighbor = true
	local body = new.Character.PrimaryPart
	body.Transparency = 1
	local sky = body.Position
	host = new -- до входа: оборвётся ошибкой — Remove освободит участок
	local joined = PlayerSession.Join(new, { mock = true, veteran = true })
	if host ~= new then
		DataService.Release(new) -- вышел, пока грузился профиль
		return false
	elseif not joined then
		NeighborService.Remove()
		return false
	end
	PvpService.Unprotect(new) -- вошёл в подготовку — гость (D126): у него не украсть, а нужно
	new:MoveTo(sky) -- вход перенёс его в музей (D120): там он мешал бы вору
	MoveGuard.Mark(new)
	return serve(new, player)
end

-- Действие, которое ждёт (вход, новые монстры): по одному; ошибка внутри не оставляет working.
local function work(action: (...any) -> ...any, ...: any): boolean
	working = true
	local ok, result = pcall(action, ...)
	working = false
	if not ok then
		Log.Warn("NeighborService", "робот: " .. tostring(result))
	end
	return ok and result ~= false
end

-- Очередная проверка: dt — секунд с прошлой.
local function check(dt: number)
	if host then
		host:ClearSent() -- события ему никто не читает
	end
	if held or working then
		return
	end
	if host and not (DataService.GetData(host) and PlotService.GetPlotOf(host)) then
		NeighborService.Remove() -- вход оборвался
	end
	local museums = {}
	for _, player in QuietNightService.Players() do
		table.insert(museums, QuietNightService.Look(player))
	end
	local now = GameTime.Now()
	local action
	action, idle = NeighborRules.Step(cfg, host ~= nil, idle, dt, {
		phase = GameTime.At(now).phase,
		needed = NeighborRules.Needed(museums),
		free = PlotService.FreeCount(),
		busy = GameTime.TheftPhase(now) ~= nil or (host ~= nil and TheftService.IsRobbed(host.UserId)),
	})
	if action == "Leave" then
		NeighborService.Remove()
	elseif action == "Enter" then
		local player = target()
		if player and not work(enter, player) then
			NeighborService.Remove()
		end
	end
end

-- Началась подготовка — защита; обычная ночь — украденное возмещается, зона и уровень — нынешние.
local function onPhase(state: GameTime.State)
	local player = host and target()
	if not player or working then
		return
	elseif state.phase == "Preparation" then
		guard(host, player)
	elseif state.phase == "Night" then
		work(serve, host, player)
	end
end

function NeighborService.Hold(on: boolean)
	held = on
	if on then
		NeighborService.Remove()
	end
end

function NeighborService.Ensure(player: any): Refusal?
	while working do
		task.wait()
	end
	local who = target() or player
	if host and not (DataService.GetData(host) and PlotService.GetPlotOf(host)) then
		NeighborService.Remove() -- прошлый вход оборвался
	end
	if host then
		-- показ («Fill museums») с его участка убирает Place
		return if work(serve, host, who) then nil else "NotStocked"
	elseif PlotService.FreeCount() == 0 then
		return "NoPlot"
	elseif not work(enter, who) then
		NeighborService.Remove()
		return "NotEntered"
	end
	return nil
end

function NeighborService.Init()
	PlotService.OnFull = function()
		local present = host ~= nil
		NeighborService.Remove()
		return present
	end
	QuietNightService.MayCome = function()
		return not held
			and NeighborRules.MayCome(cfg, #QuietNightService.Players(), host ~= nil, PlotService.FreeCount())
	end
	TimeService.OnPhaseChanged(onPhase)
	task.spawn(function()
		while true do
			local dt = task.wait(cfg.CheckSeconds)
			local ok, err = pcall(check, dt)
			if not ok then
				Log.Warn("NeighborService", "проверка: " .. tostring(err))
			end
		end
	end)
end

-- Для серверных тестов: одна проверка длиной dt секунд; зона монстров.
NeighborService.Handlers = {
	Check = check,
	Zone = function(): number?
		return zone
	end,
}

return NeighborService
