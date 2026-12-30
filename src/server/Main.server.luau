-- Точка входа сервера: создаёт RemoteEvent'ы и мир, запускает сервисы по порядку.
-- Вход и выход игрока — Services/PlayerSession. На тестовом сервере владельца (Util/OwnerTest) играет только
-- владелец, профиль — в памяти (ничего не сохраняется). Зависит от всех Services.

-- Пока карты нет, персонажи не появляются: без точки спавна Roblox ставит их в (0, 5, 0) — у жёлтой полосы, и пушка
-- сразу сажает игрока. Строка — до require: они занимают секунды. Включается после постройки карты.
game:GetService("Players").CharacterAutoLoads = false
-- Чеки за Robux ловятся с первой же строки (D143): без приёмника Roblox закрыл бы ранний чек, ничего не выдав.
require(game:GetService("ServerScriptService").Server.Util.ReceiptGate)

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local LegoMaterial = require(ReplicatedStorage.Shared.LegoMaterial)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local BattleService = require(Server.Services.BattleService)
local BossLootService = require(Server.Services.BossLootService)
local BossService = require(Server.Services.BossService)
local RoofAccessService = require(Server.Services.RoofAccessService)
local RoofBossService = require(Server.Services.RoofBossService)
local StormService = require(Server.Services.StormService)
local SellShopService = require(Server.Services.SellShopService)
local CarryService = require(Server.Services.CarryService)
local GymService = require(Server.Services.GymService)
local IncomeService = require(Server.Services.IncomeService)
local MoveGuard = require(Server.Services.MoveGuard)
local MuseumService = require(Server.Services.MuseumService)
local NeighborService = require(Server.Services.NeighborService)
local NightService = require(Server.Services.NightService)
local OwnerTestService = require(Server.Services.OwnerTestService)
local PlayerSession = require(Server.Services.PlayerSession)
local PlotService = require(Server.Services.PlotService)
local InventoryService = require(Server.Services.InventoryService)
local TheftService = require(Server.Services.TheftService)
local PvpService = require(Server.Services.PvpService)
local DefenseService = require(Server.Services.DefenseService)
local MuseumUpgradeService = require(Server.Services.MuseumUpgradeService)
local ShopService = require(Server.Services.ShopService)
local StoreService = require(Server.Services.StoreService)
local SettingsService = require(Server.Services.SettingsService)
local AnnounceService = require(Server.Services.AnnounceService)
local CatchService = require(Server.Services.CatchService)
local ThrowService = require(Server.Services.ThrowService)
local TutorialService = require(Server.Services.TutorialService)
local GuideService = require(Server.Services.GuideService)
local QuietNightService = require(Server.Services.QuietNightService)
local RaidService = require(Server.Services.RaidService)
local RaidGuideService = require(Server.Services.RaidGuideService)
local RaidRewardService = require(Server.Services.RaidRewardService)
local RaidSignService = require(Server.Services.RaidSignService)
local VaultService = require(Server.Services.VaultService)
local TimeService = require(Server.Services.TimeService)
local DevTools = require(Server.Util.DevTools)
local ItemFactory = require(Server.Util.ItemFactory)
local Log = require(Server.Util.Log)
local OwnerTest = require(Server.Util.OwnerTest)
local PartBuilder = require(Server.Util.PartBuilder)
local MeshBuilder = require(Server.World.MeshBuilder)
local ModelBuilder = require(Server.World.ModelBuilder)
local Preview = require(Server.World.Preview)
local WorldBuilder = require(Server.World.WorldBuilder)

-- Время этапов старта (этап C.2: долгая загрузка) — одной строкой в журнал после запуска сервисов.
local startedAt = os.clock()
local marks: { string } = {}
local function mark(name: string)
	table.insert(marks, ("%s %.2f"):format(name, os.clock() - startedAt))
end

-- Предпросмотр из режима редактирования в игру попадать не должен (карта и временные показы моделей из Blender).
Preview.Clear()
for _, name in { "__WondersPreview", "__BossPreview", "__ArtPreview" } do
	local folder = workspace:FindFirstChild(name)
	if folder then
		folder:Destroy()
	end
end

Remotes.CreateAll()
LegoMaterial.Apply()

local world = PartBuilder.CreateWorldFolder()
ModelBuilder.SetTemplateParent(ServerStorage)
WorldBuilder.Build(world)
WorldBuilder.BuildWater()
-- Baseplate шаблона закрыл бы воду вокруг острова.
local baseplate = workspace:FindFirstChild("Baseplate")
if baseplate then
	baseplate:Destroy()
end
-- Игроки появляются только на площади (D35): чужие SpawnLocation места (например, из шаблона) выключаются.
for _, spawn in workspace:GetDescendants() do
	if spawn:IsA("SpawnLocation") and not spawn:IsDescendantOf(world) then
		spawn.Enabled = false
		spawn.Transparency = 1
		spawn.CanCollide = false
		local decal = spawn:FindFirstChildOfClass("Decal")
		if decal then
			decal.Transparency = 1
		end
	end
end
-- Точка спавна готова: вошедшие раньше появляются на ней сейчас, остальных и возрождение ведёт Roblox.
Players.CharacterAutoLoads = true
for _, player in Players:GetPlayers() do
	task.spawn(player.LoadCharacterAsync, player)
end
-- Меши музеев и гантелей из Blender (ждёт загрузку один раз) — после карты: игроки её не ждут.
mark("карта")
MeshBuilder.Preload()
mark("меши музеев")
PlotService.Init(world)
VaultService.Init() -- хранилище только владельцу (D48-C)
ItemFactory.Preload() -- меши предметов из Blender (ждёт загрузку один раз)
PlotService.BuildStatues() -- статуи у музеев (D101): Цератопс-пагода и Цветущий кирин, нужны её меши
mark("меши предметов")
MoveGuard.Init() -- невозможные перемещения (D52)
CarryService.Init()
MuseumService.Init()
InventoryService.Init()
TheftService.Init()
RaidService.Init() -- кого грабить нельзя и гости Судной ночи (D126)
PvpService.Init()
DefenseService.Init()
RaidRewardService.Init() -- деньги хозяину за Судную ночь (D126 п. 9)
MuseumUpgradeService.Init() -- покупка уровней музея 2–10 (D56)
ShopService.Init() -- магазин Ловибумов (D55)
StoreService.Init() -- магазин за Robux (D143): отсюда чеки выдаются (ReceiptGate), даже при Store.Live = false
SettingsService.Init() -- настройки игрока «Меньше вспышек» и «Меньше тряски» (D80)
BossLootService.Init(world)
BossService.Init(world) -- модель босса 1 (меши грузятся один раз)
RoofBossService.Init() -- босс на крыше музея (D101 шаг 6)
StormService.Init() -- гроза на весь сервер, пока идёт бой с псом (D140)
mark("боссы")
BattleService.Init()
AnnounceService.Init() -- D74: объявления о редких этажах с других серверов
CatchService.Init() -- поимка «Ловибум» (D55): «Поймать» у существа → мини-игра → бой
ThrowService.Init() -- D75: бросок вдаль
SellShopService.Init(world) -- лавка SELL: продажа монстра из рук, с пустыми руками — инвентарь
TutorialService.Init(world) -- обязательное обучение новичка (D55)
GuideService.Init(world) -- мини-обучение нового цикла (D104)
RaidGuideService.Init() -- первая Судная ночь новичка: подсказки и защита (D119)
RaidSignService.Init() -- знак над музеем в Судную ночь (D126 п. 10)
IncomeService.Init()
GymService.Init()
QuietNightService.Init() -- тихая ночь (D126 п. 12): до первой объявленной фазы
NeighborService.Init() -- Робо-музей, когда грабить некого (D136)
TimeService.Init()
NightService.Init(world)
RoofAccessService.Init() -- лестница на крышу, подписи пустых плит и бортик (D112, D123)
DevTools.Init()
OwnerTestService.Init() -- тестовый режим владельца (только подтверждённое DEV-место, Util/OwnerTest)

if Players.MaxPlayers > GameConfig.World.PlotCount then -- лишнему игроку не хватит участка (D35)
	Log.Warn(
		"Main",
		("Max Players места — %d, а участков %d: на сайте поставить %d"):format(
			Players.MaxPlayers,
			GameConfig.World.PlotCount,
			GameConfig.World.PlotCount
		)
	)
end

mark("всё")
Log.Debug("Main", "Старт, с от начала: " .. table.concat(marks, ", "))

-- Листы в задних стенах музея ×3 — в фоне: игроки их не ждут, до них далёкие музеи видны как без листа.
task.spawn(function()
	local from = os.clock()
	local count = PlotService.BuildFarWalls()
	if count > 0 then
		Log.Debug(
			"Main",
			("Листы задних стен: музеев %d, за %.2f с"):format(count, os.clock() - from)
		)
	end
end)

local partCount = ModelBuilder.CountParts(world)
Log.Debug("Main", ("Карта: %d частей (бюджет %d)"):format(partCount, GameConfig.World.MaxParts))
if partCount > GameConfig.World.MaxParts then
	Log.Warn(
		"Main",
		("Карта превышает бюджет: %d > %d частей"):format(
			partCount,
			GameConfig.World.MaxParts
		)
	)
end

-- Вход игрока. Тестовый сервер владельца: чужих не пускает, профиль владельца — в памяти (ProfileStore.Mock: ни
-- PlayerData, ни Transfers не пишутся), обучение считается пройденным.
local function join(player: Player)
	if OwnerTest.IsTestServer() then
		if not OwnerTest.IsOwner(player) then
			player:Kick("Это закрытый тестовый сервер владельца.")
			return
		end
		if PlayerSession.Join(player, { mock = true, veteran = true }) then
			OwnerTestService.Welcome(player)
		end
		return
	end
	-- Studio, Workspace.DevProfile = "New" — вход новичком (D119): новый профиль в памяти, настоящий не читается и не
	-- пишется; каждый запуск Play — заново. Атрибут ставит проверка и снимает после себя
	if RunService:IsStudio() and GameConfig.DevMode and workspace:GetAttribute("DevProfile") == "New" then
		PlayerSession.Join(player, { mock = true })
		return
	end
	-- DevProfile = "Back" — вход уже игравшим (D120): тоже профиль в памяти, обучение пройдено
	if RunService:IsStudio() and GameConfig.DevMode and workspace:GetAttribute("DevProfile") == "Back" then
		PlayerSession.Join(player, { mock = true, veteran = true })
		return
	end
	PlayerSession.Join(player)
end

Players.PlayerAdded:Connect(join)
Players.PlayerRemoving:Connect(PlayerSession.Leave)
for _, player in Players:GetPlayers() do
	task.spawn(join, player)
end
