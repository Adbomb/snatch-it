-- Сосед на тестовом сервере владельца (D127, кнопка «Raid»): один игрок Судную ночь не увидит — грабить некого. Это
-- тестовый игрок (Tests/TestPlayer) с профилем в памяти: свой участок, музей не ниже 2-го уровня, три монстра
-- (украденные возмещаются каждую обычную ночь), в каждую подготовку — Стальная дверь и ловушка. Сам он ничего не делает: манекен стоит в небе, далеко от карты. Кто просит и на
-- каком сервере, проверяет Services/OwnerTestService; в Studio ту же ветку открывает DevTools «OwnerTest <userId> Raid».
--   Ensure(player) — сосед на сервере есть (второй раз — тот же), музей — уровня игрока, на местах SLOTS снова монстры.
--     Возвращает причину отказа; nil — всё готово. Ждёт (профиль, модели);
--   Current() — сосед или nil; Remove() — сосед вышел, участок свободен.
-- До первого Ensure здесь ничего не выполняется: ни подписки на фазы, ни тестового игрока на обычном сервере нет.
-- Зависит от DataService, DefenseService, MoveGuard, PlayerSession, PlotService, PvpService, TimeService,
-- Shared/DefenseRules, Tests/TestPlayer, Util/OwnerTestProfile, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local MoveGuard = require(Server.Services.MoveGuard)
local PlayerSession = require(Server.Services.PlayerSession)
local PlotService = require(Server.Services.PlotService)
local PvpService = require(Server.Services.PvpService)
local TimeService = require(Server.Services.TimeService)
local Log = require(Server.Util.Log)
local OwnerTestProfile = require(Server.Util.OwnerTestProfile)

local NAME = "Сосед"
local LEVEL = 2 -- уровень музея — не ниже: на 1-м разрешено одно устройство
local SLOTS = { 1, 2, 3 } -- места монстров
local GUARD = { -- защита на каждую ночь; место ловушки — в осях участка
	{ kind = "Door", spot = "Entrance" :: any },
	{ kind = "Trap", spot = Vector3.new(44, 0, 48) :: any },
}

local host: any = nil
local listening = false

local OwnerTestNeighbor = {}

-- Подготовка началась: дверь и ловушка — теми же обработчиками, что окно «Защита». Что уже стоит, не трогается.
local function guard()
	local data = host and DataService.GetData(host)
	local defense = host and DataService.Defense(host)
	if not data or not defense then
		return -- соседа нет или он ещё входит
	end
	host:ClearSent() -- в журнале — только отказы установки; и сам журнал не копится
	local installed = DefenseService.Handlers.Museum(host.UserId).installed
	for _, device in GUARD do
		if installed[device.kind] then
			continue
		end
		-- запас остаётся с ночи, которая стала тихой: тогда второе не нужно
		if DefenseRules.Stock(defense.owned, device.kind, data.museumLevel) < 1 then
			DefenseRules.Add(defense.owned, device.kind, data.museumLevel, 1)
		end
		DefenseService.Handlers.Action(host, "Install", device.kind, device.spot)
		if not installed[device.kind] then
			Log.Warn(
				"OwnerTestNeighbor",
				("%s не встала: %s"):format(device.kind, table.concat(host:Notices(), "; "))
			)
		end
	end
end

-- Обычная ночь: украденных монстров возместить (уровень музея прежний) — иначе вторая кража подряд оставит соседу одного
-- монстра, грабить станет некого, и следующая ночь выйдет тихой.
local function refill()
	local data = host and DataService.GetData(host)
	if data then
		OwnerTestProfile.Place(host, data.museumLevel, SLOTS)
	end
end

-- Сосед входит на свободный участок. false — вход не удался (сосед убран).
local function enter(): boolean
	-- только здесь: на обычном сервере тестового игрока нет
	local new = require(Server.Tests.TestPlayer).new(NAME)
	local sky = new.Character.PrimaryPart.Position
	host = new -- до входа: оборвётся ошибкой — следующее нажатие освободит участок
	if not PlayerSession.Join(new :: any, { mock = true, veteran = true }) then
		OwnerTestNeighbor.Remove()
		return false
	end
	PvpService.Unprotect(new) -- вошёл ночью — гость (D126): у него не украсть, а нужно
	new:MoveTo(sky) -- вход перенёс его в музей (D120): там он мешал бы вору
	MoveGuard.Mark(new)
	return true
end

function OwnerTestNeighbor.Current(): any
	return host
end

function OwnerTestNeighbor.Remove()
	local left = host
	if left then
		host = nil
		left.Parent = nil
		PlayerSession.Leave(left)
		left.Character:Destroy()
	end
end

local function hasFreePlot(): boolean
	for _, plot in PlotService.GetPlots() do
		if not plot.owner then
			return true
		end
	end
	return false
end

function OwnerTestNeighbor.Ensure(player: Player): string?
	local own = DataService.GetData(player)
	local level = math.max(LEVEL, if own then own.museumLevel else LEVEL)
	if host and not (DataService.GetData(host) and PlotService.GetPlotOf(host)) then
		OwnerTestNeighbor.Remove() -- прошлый вход оборвался
	end
	if not host then
		if not hasFreePlot() then
			return "Нет свободного участка для соседа"
		elseif not enter() then
			return "Сосед не вошёл, попробуйте ещё раз"
		end
	end
	if not listening then
		listening = true -- подписка одна: сняться с TimeService нельзя
		TimeService.OnPhaseChanged(function(state)
			if state.phase == "Preparation" then
				guard()
			elseif state.phase == "Night" then
				task.spawn(refill) -- ждёт по кадру на модель
			end
		end)
	end
	-- показ («Fill museums») с его участка убирает Place
	if not OwnerTestProfile.Place(host, level, SLOTS) then
		return "Музей соседа не готов, попробуйте ещё раз"
	end
	return nil
end

return OwnerTestNeighbor
