-- Профиль и музей владельца на его тестовом сервере (кнопки «Fill museums» и «Tutorial», Services/OwnerTestService): всё,
-- что пишет в профиль, и музей робота (Services/NeighborService). Кто и на каком сервере просит, проверяет
-- OwnerTestService; здесь — свой предохранитель, отдельно от вида сервера: профиль меняется, только если он в памяти.
--   InMemory(profile, state) — чистая проверка: сессия ProfileStore.Mock (тестовый сервер, серверные тесты) или у места нет
--     доступа к DataStore (state «NoAccess» / «NoInternet» — Studio этого места: ProfileStore держит профиль в памяти).
--     Доступ к API в Studio включат — профиль там станет настоящим, и проверка откажет;
--   Is(player) — то же для загруженного профиля игрока;
--   Place(player, level, slots, pick?) — музей уровня level и настоящий монстр на каждом свободном месте из slots. Тот же путь,
--     что вход игрока (MuseumService.LoadMuseum): запись профиля → реестр → место, поэтому замок экспонатов не мешает,
--     как не мешает входу в Судную ночь. Кого поставить: pick(место) — вид, редкость, зона поимки; без него — DevRoof.Pick
--     (как у показа MuseumFill), зона — родная зона вида. Занятые места не
--     трогаются, повтор ничего не добавляет. Возвращает, сколько поставлено; nil — отказ;
--   Fill(player) — Place для всего музея 10-го уровня: 20 постаментов и 4 места крыши (Легендарные);
--   Restart(player) — чистый профиль новичка (Config/ProfileTemplate) в той же сессии: музей выгружается, данные — из
--     шаблона, всё снова показывается игроку; мини-обучение D104 — с шага 1. PlayerSession.Leave и Join здесь не
--     годятся: конец сессии профиля выкидывает игрока, который ещё в игре (DataService, «Your save is open…»), поэтому
--     шаги — те же, что у них, но без участка и сессии. Новый шаг в PlayerSession — добавить и сюда.
-- Зависит от DataService, ItemRegistry, MuseumService, MuseumUpgradeService, PlotService, RoofBossService, CarryService,
-- GymService, InventoryService, IncomeService, TheftService, DefenseService, ShopService, SettingsService, TutorialService,
-- GuideService, RaidGuideService, PvpService и RaidService (гость ночи), Util/DevRoof, Util/ItemFactory, Shared/Remotes,
-- Shared/RoofSlots, Shared/MuseumRules, Shared/ThrowRules, Shared/TutorialRules, Config/ProfileTemplate, Vendor/ProfileStore.

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Server = ServerScriptService.Server
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local ProfileTemplate = require(ReplicatedStorage.Shared.Config.ProfileTemplate)
local MuseumRules = require(ReplicatedStorage.Shared.MuseumRules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local TutorialRules = require(ReplicatedStorage.Shared.TutorialRules)
local CarryService = require(Server.Services.CarryService)
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local GuideService = require(Server.Services.GuideService)
local GymService = require(Server.Services.GymService)
local IncomeService = require(Server.Services.IncomeService)
local InventoryService = require(Server.Services.InventoryService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local MuseumService = require(Server.Services.MuseumService)
local MuseumUpgradeService = require(Server.Services.MuseumUpgradeService)
local PlotService = require(Server.Services.PlotService)
local PvpService = require(Server.Services.PvpService)
local RaidGuideService = require(Server.Services.RaidGuideService)
local RaidService = require(Server.Services.RaidService)
local RoofBossService = require(Server.Services.RoofBossService)
local SettingsService = require(Server.Services.SettingsService)
local ShopService = require(Server.Services.ShopService)
local TheftService = require(Server.Services.TheftService)
local TutorialService = require(Server.Services.TutorialService)
local DevRoof = require(Server.Util.DevRoof)
local ItemFactory = require(Server.Util.ItemFactory)
local ProfileStore = require(Server.Vendor.ProfileStore)

local OwnerTestProfile = {}

function OwnerTestProfile.InMemory(profile: any, state: string): boolean
	return profile ~= nil and (profile.is_mock == true or state == "NoAccess" or state == "NoInternet")
end

function OwnerTestProfile.Is(player: Player): boolean
	return OwnerTestProfile.InMemory(DataService.Handlers.Profile(player), ProfileStore.DataStoreState)
end

export type Pick = (slot: number) -> (string?, string, number?)

-- Монстр на свободное место slot. Модель собирается до записи: между записью профиля и реестром ожиданий нет.
local function put(player: Player, plot: PlotService.Plot, slot: number, pick: Pick?): boolean
	local itemId, rarity, caught
	if pick then
		itemId, rarity, caught = pick(slot)
	else
		itemId, rarity = DevRoof.Pick(plot, slot)
	end
	if not itemId or not RoofSlots.Allowed(itemId, rarity, slot) then
		return false
	end
	local part = ItemFactory.Create(itemId, rarity, if RoofSlots.Is(slot) then "Roof" else "Pedestal")
	local uid = HttpService:GenerateGUID(false)
	local zone = caught or ThrowRules.NativeZone(itemId)
	local record = {
		id = itemId,
		mods = {},
		place = "slot",
		slot = slot,
		rot = 0,
		acquiredAt = os.time(),
		source = "map",
		rarity = rarity,
		zone = zone,
	}
	if not DataService.AddItem(player, uid, record) then
		part:Destroy()
		return false
	end
	if not ItemRegistry.Restore(uid, itemId, player.UserId, "slot", slot, part, rarity, zone) then
		DataService.RemoveItem(player, uid)
		part:Destroy()
		return false
	end
	MuseumService.PlaceExhibit(part, plot, slot, 0)
	return true
end

-- Музей игрока — уровня level, на свободных местах из slots — монстры. nil — отказ (профиль не в памяти или не готов).
function OwnerTestProfile.Place(player: Player, level: number, slots: { number }, pick: Pick?): number?
	local data, plot = DataService.GetData(player), PlotService.GetPlotOf(player)
	if not data or not plot or not OwnerTestProfile.Is(player) then
		return nil
	end
	if plot.model:FindFirstChild("MuseumFill") or plot.model:FindFirstChild("RoofShow") then
		DevRoof.Clear(plot) -- показ в своём музее стоял бы в тех же точках, что настоящие
	end
	if data.museumLevel ~= level then
		data.museumLevel = level
		MuseumUpgradeService.Refresh(player)
	end
	local count = 0
	for _, slot in slots do
		-- экспонат, который сейчас уносит вор, место за собой держит: и в профиле, и в реестре
		if DataService.IsSlotFree(player, slot) and not ItemRegistry.GetSlotItem(player.UserId, slot) then
			if put(player, plot, slot, pick) then
				count += 1
			end
			task.wait() -- по одной модели за кадр
			if DataService.GetData(player) ~= data or PlotService.GetPlotOf(player) ~= plot then
				return count -- игрок вышел
			end
		end
	end
	InventoryService.Sync(player)
	IncomeService.Handlers.Refresh(player)
	DataService.RequestSave(player)
	return count
end

function OwnerTestProfile.Fill(player: Player): number?
	local top = MuseumRules.MaxLevel(GameConfig)
	local slots = {}
	for slot = 1, MuseumRules.Slots(GameConfig, top) do
		table.insert(slots, slot)
	end
	for index = 1, RoofSlots.Count do
		table.insert(slots, RoofSlots.Slot(index))
	end
	return OwnerTestProfile.Place(player, top, slots)
end

local function copy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for key, inner in value do
		out[key] = copy(inner)
	end
	return out
end

function OwnerTestProfile.Restart(player: Player): boolean
	local data, plot = DataService.GetData(player), PlotService.GetPlotOf(player)
	if not data or not plot or not OwnerTestProfile.Is(player) then
		return false
	end
	-- как PlayerSession.Leave
	TheftService.OnPlayerLeaving(player)
	DefenseService.OnPlayerLeaving(player)
	TutorialService.OnPlayerLeaving(player)
	GuideService.OnPlayerLeaving(player)
	RaidGuideService.OnPlayerLeaving(player) -- память подсказок первой Судной ночи
	RaidService.OnPlayerLeaving(player)
	-- игрок остаётся в игре: прежняя подсказка и пульс щита сами не уйдут — новая память о них уже не знает
	Remotes.FireClient(Remotes.Names.RaidHint, player, nil)
	InventoryService.OnPlayerLeaving(player) -- ноша и брошенные — в прежний профиль: в новый не вернутся
	CarryService.LoseCarried(player, "обучение заново (тестовый сервер владельца)")
	MuseumService.UnloadMuseum(player)
	RoofBossService.Hide(player)
	-- профиль новичка: та же таблица, поля шаблона; обучение D55 выключено — засчитано (как при загрузке, D103)
	table.clear(data)
	for key, value in ProfileTemplate :: any do
		data[key] = copy(value)
	end
	if not GameConfig.Throw.OldLoop then
		TutorialRules.Skip(data)
	end
	-- как PlayerSession.Join
	PvpService.OnPlayerLoaded(player)
	MuseumUpgradeService.Refresh(player) -- здание, монеты, инвентарь, защита
	GymService.OnPlayerLoaded(player, plot)
	IncomeService.Handlers.Refresh(player)
	ShopService.Sync(player)
	SettingsService.Sync(player)
	TutorialService.OnPlayerLoaded(player)
	GuideService.OnPlayerLoaded(player)
	DataService.RequestSave(player)
	return true
end

return OwnerTestProfile
