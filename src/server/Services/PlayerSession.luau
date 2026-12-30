-- Вход и выход игрока: участок, профиль, гантель, музей, хранилище — в одном порядке для игры и серверных тестов
-- (Main вызывает Join/Leave на PlayerAdded/PlayerRemoving, Server/Tests — для тестовых игроков с профилем в памяти).
-- Зависит от CarryService, DataService, GymService, MuseumService, PlotService, InventoryService, TheftService, DefenseService,
-- VaultService, ShopService и TutorialService (D55), SettingsService (D80), RoofBossService (D101), GuideService (D104),
-- PvpService и RaidService (гость Судной ночи, D126), StoreService (D143), Util/Notify, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local Loc = require(ReplicatedStorage.Shared.Loc)
local ArrivalService = require(Server.Services.ArrivalService)
local CarryService = require(Server.Services.CarryService)
local DataService = require(Server.Services.DataService)
local GymService = require(Server.Services.GymService)
local MuseumService = require(Server.Services.MuseumService)
local PlotService = require(Server.Services.PlotService)
local PvpService = require(Server.Services.PvpService)
local RaidGuideService = require(Server.Services.RaidGuideService)
local RaidService = require(Server.Services.RaidService)
local RoofBossService = require(Server.Services.RoofBossService)
local InventoryService = require(Server.Services.InventoryService)
local TheftService = require(Server.Services.TheftService)
local DefenseService = require(Server.Services.DefenseService)
local VaultService = require(Server.Services.VaultService)
local ShopService = require(Server.Services.ShopService)
local StoreService = require(Server.Services.StoreService)
local SettingsService = require(Server.Services.SettingsService)
local TutorialService = require(Server.Services.TutorialService)
local GuideService = require(Server.Services.GuideService)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)

export type JoinOptions = {
	mock: boolean?, -- профиль в памяти (ProfileStore.Mock): серверные тесты и тестовый сервер владельца (Util/OwnerTest)
	veteran: boolean?, -- обучение D55 уже пройдено (как у старого профиля), если в профиле не начато; только с mock
}

local PlayerSession = {}

-- Игрок вошёл: участок, профиль (ждёт), здание и гантель его уровня, экспонаты, хранилище.
-- true — игрок в игре; false — участка нет или профиль не загрузился (игрока кикнули).
function PlayerSession.Join(player: Player, options: JoinOptions?): boolean
	local plot = PlotService.Assign(player)
	if not plot then
		player:Kick("No free museum on this server — try another one")
		return false
	end
	VaultService.OnPlotAssigned(player) -- свой барьер хранилища пропускает (D48-C)
	if not DataService.LoadAsync(player, options and options.mock) then
		return false
	end
	local data = DataService.GetData(player)
	if not data then
		-- сессию перехватили сразу после загрузки: без профиля играть нельзя (участок освободит выход)
		player:Kick("Your save is open on another server — please rejoin")
		return false
	end
	if options and options.mock and options.veteran and data.tutorial and data.tutorial.step == "Intro" then
		data.tutorial = { step = "Done", migrated = true } -- только тестовые профили (ProfileStore.Mock)
	end
	PlotService.ShowLevel(plot, data.museumLevel)
	-- первый вход — на спавне, следующие — в своём музее (D120); veteran — уже игравший по определению
	ArrivalService.OnPlayerLoaded(player, DataService.Visits(player) <= 1 and not (options and options.veteran))
	GymService.OnPlayerLoaded(player, plot)
	PvpService.OnPlayerLoaded(player) -- гость Судной ночи (D126 п. 8): до музея — грабить нельзя с первого мига
	MuseumService.LoadMuseum(player)
	RoofBossService.Show(player) -- босс на крыше музея (D101 шаг 6)
	InventoryService.Sync(player)
	TheftService.WatchTransfers(player) -- украденное, которое при входе ждало жертву, — перепроверять (D53)
	DefenseService.OnPlayerLoaded(player) -- поставленное к ещё не прошедшей ночи — снова в запасе
	DefenseService.Sync(player)
	ShopService.Sync(player) -- запас Ловибумов и доступность магазина (D55)
	StoreService.OnPlayerLoaded(player) -- магазин за Robux (D143): пропуска и регион спрашивает в фоне
	SettingsService.Sync(player) -- «Меньше вспышек» и «Меньше тряски» — атрибутами игрока (D80)
	TutorialService.OnPlayerLoaded(player) -- обязательное обучение новичка (D55)
	GuideService.OnPlayerLoaded(player, options and options.veteran) -- мини-обучение нового цикла (D104)
	if GuideRules.StepOf(data) == GuideRules.Done then -- новичку не до номера участка: на экране — шаг обучения (D119)
		Notify.Send(player, Loc.Msg("Session.YourPlot", plot.index))
		if PvpService.IsProtected(player) then -- гость Судной ночи (D127)
			-- последним, после «Old defenses sold» (DefenseService): на телефоне видно только последнее уведомление
			task.defer(Notify.Send, player, "You're protected tonight until you attack")
		end
	end
	return true
end

-- Игрок вышел: своя ноша и брошенные им монстры — в инвентарь, экспонаты выгружаются, участок свободен, профиль
-- сохраняется.
-- Каждый шаг — отдельно (D52): ошибка в одном не оставляет профиль занятым (вход на другой сервер ждал бы перехвата
-- сессии) и участок — за ушедшим; сессия профиля закрывается всегда, последней.
function PlayerSession.Leave(player: Player)
	local steps = {
		{ "кража", TheftService.OnPlayerLeaving }, -- вор провалил, у ушедшего владельца — отменена (D46)
		{ "защита", DefenseService.OnPlayerLeaving }, -- установленная защита убирается (не сохраняется, D37)
		{ "Store", StoreService.OnPlayerLeaving }, -- D143: остаток праздника
		{ "обучение", TutorialService.OnPlayerLeaving }, -- учебные поимка, существо и пёс убираются (D55)
		{ "мини-обучение", GuideService.OnPlayerLeaving }, -- D104
		{ "RaidGuide", RaidGuideService.OnPlayerLeaving }, -- D119
		{ "Raid", RaidService.OnPlayerLeaving }, -- D126 п. 8: гость, время выхода
		{ "Carried", InventoryService.OnPlayerLeaving }, -- D125: вышел с монстром — монстр в инвентаре
		{ "руки", CarryService.OnPlayerRemoving },
		{ "музей", MuseumService.UnloadMuseum },
		{ "крыша", RoofBossService.Hide },
		{ "участок", PlotService.Release },
	}
	for _, step in steps do
		local ok, err = pcall(step[2], player)
		if not ok then
			Log.Warn(
				"PlayerSession",
				("выход %s, шаг «%s»: %s"):format(tostring(player.Name), step[1], tostring(err))
			)
		end
	end
	local ok, err = pcall(DataService.Release, player)
	if not ok then
		Log.Warn(
			"PlayerSession",
			("выход %s, сохранение: %s"):format(tostring(player.Name), tostring(err))
		)
	end
end

return PlayerSession
