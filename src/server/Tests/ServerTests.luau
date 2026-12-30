-- Серверные тесты на двух игроков (только Studio, в Play): владение участками, профили, запрет действий с чужими
-- витринами, сундуком, хранилищем, гантелью и полем качалки, один носитель у предмета, повторный вход, перестройка
-- музея; время и ночь (этап 2 D37); предметы у боссов (этап 3); босс 1 (Свалка, D81): каталог существ, модели,
-- автобой (победа, поражение с отбросом, повтор без ожидания, один бой на босса, ночь, побег, сила), доход экспонатов
-- и полный путь «победа → витрина → доход → повторный вход»; музей D48-C (места по уровням, хранилище только
-- владельцу, лестница и оболочка в режимах Parts и Mesh, Terrain под хранилищем); бросок вдаль (D75, D121, D122:
-- дальность, виды Ловибумов, счётчик босса, крыша, доход по зоне поимки), магазин Ловибумов, трасса обычной и Судной
-- ночью, драка и робот-охранник (D124). Тесты старого цикла (OLD_LOOP) не идут, пока он выключен (Throw.OldLoop).
-- Игроки — Tests/TestPlayer с профилями в памяти (ProfileStore.Mock): в DataStore ничего не пишется, участки берутся
-- свободные (настоящий игрок не трогается).
-- Вход и выход — тем же Services/PlayerSession, действия — теми же обработчиками, что вызывают подсказки
-- (Handlers). Это серверная симуляция: подсказки на клиенте, интерфейс, сеть и физику персонажа она не
-- проверяет — для этого нужен тест с настоящими клиентами.
-- Запуск через MCP в Play: game.ServerStorage.DevTools.RunServerTests:Invoke() → отчёт строкой.
-- Зависит от Services/*, Util/ItemFactory, Tests/TestPlayer, GameConfig.

local CollectionService = game:GetService("CollectionService")
local PhysicsService = game:GetService("PhysicsService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Battle = require(ReplicatedStorage.Shared.Config.Battle)
local BossLooks = require(ReplicatedStorage.Shared.Config.BossLooks)
local BossModels = require(ReplicatedStorage.Shared.Config.BossModels)
local Boss1DogRig = require(ReplicatedStorage.Shared.Config.Boss1DogRig)
local Boss1Dog2Rig = require(ReplicatedStorage.Shared.Config.Boss1Dog2Rig)
local Boss2TraderRig = require(ReplicatedStorage.Shared.Config.Boss2TraderRig)
local Boss2Brute2Rig = require(ReplicatedStorage.Shared.Config.Boss2Brute2Rig)
local Boss3RatKing2Rig = require(ReplicatedStorage.Shared.Config.Boss3RatKing2Rig)
local Boss4Sphinx2Rig = require(ReplicatedStorage.Shared.Config.Boss4Sphinx2Rig)
local Boss5Yeti2Rig = require(ReplicatedStorage.Shared.Config.Boss5Yeti2Rig)
local Boss10Dragon2Rig = require(ReplicatedStorage.Shared.Config.Boss10Dragon2Rig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Server = ServerScriptService.Server
local BattleService = require(Server.Services.BattleService)
local BossLootService = require(Server.Services.BossLootService)
local BossService = require(Server.Services.BossService)
local CarryService = require(Server.Services.CarryService)
local DataService = require(Server.Services.DataService)
local AnnounceService = require(Server.Services.AnnounceService)
local ThrowService = require(Server.Services.ThrowService)
local GymService = require(Server.Services.GymService)
local HandDumbbell = require(Server.World.HandDumbbell)
local IncomeService = require(Server.Services.IncomeService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local MuseumService = require(Server.Services.MuseumService)
local PlayerSession = require(Server.Services.PlayerSession)
local PlotService = require(Server.Services.PlotService)
local RoofAccessService = require(Server.Services.RoofAccessService)
local RoofBossService = require(Server.Services.RoofBossService)
local RoofBossLife = require(ReplicatedStorage.Shared.RoofBossLife)
local RoofBossRules = require(ReplicatedStorage.Shared.RoofBossRules)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local ProfileStore = require(Server.Vendor.ProfileStore)
local ProfileTemplate = require(ReplicatedStorage.Shared.Config.ProfileTemplate)
local NightService = require(Server.Services.NightService)
local InventoryService = require(Server.Services.InventoryService)
local TimeService = require(Server.Services.TimeService)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local MapLayout = require(Server.World.MapLayout)
local Cannon = require(Server.World.Models.Cannon)
local FlightPath = require(ReplicatedStorage.Shared.FlightPath)
local MuseumSpace = require(ReplicatedStorage.Shared.MuseumSpace)
local MuseumB = require(Server.World.Models.MuseumB)
local FaceCheck = require(Server.World.FaceCheck)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local Layout = MuseumSet.Layout -- раскладка музея по набору (D117)
-- Решённый рост монстров (D111; у музея ×3 — D115 и D116): вписан сюда нарочно, а не взят из набора — тест сверяет набор с решением
local TALL = if MuseumSet.Name == "X3"
	then { Common = 4.5, Rare = 13.5, Epic = 31.5, Legendary = 67.5 }
	else { Common = 1.5, Rare = 4.5, Epic = 10.5, Legendary = 22.5 }
local EPIC_HAND = if MuseumSet.Name == "X3" then 13.5 else 6.5 -- Эпический и Легендарный в руках
local X3 = MuseumSet.Name == "X3"
local V3 = Vector3.new
-- Решённые точки музея (D118) в осях участка: x, корень над полом первого этажа, z. Вписаны нарочно, как TALL. У музея ×3
-- точки двора — прежние × 3 по x и z, хранилище обычного размера — свои; близкие расстояния (удар, робот) не множатся.
local SPOT = if X3
	then {
		Trap = V3(-42, 0, 48), -- ловушка во дворе у пьедестала
		TrapRight = V3(42, 0, 48),
		Robot = V3(42, 0, 90),
		Slot6 = V3(-66, 0, 105), -- на постаменте места 6
		Forbidden = { V3(0, 0, 15), V3(0, 0, 60), V3(42, 0, 69), V3(-90, 0, 129), V3(-75, 0, 30) },
		SideHall = V3(-75, 3, 60), -- боковой проход
		VaultRoom = V3(-60, -13, 141),
		VaultStair = V3(-90.8, 2, 140),
		VaultDoor = V3(-90.8, 3, 131),
		Yard = V3(0, 3, 115),
	}
	else {
		Trap = V3(-14, 0, 16),
		TrapRight = V3(14, 0, 16),
		Robot = V3(14, 0, 30),
		Slot6 = V3(-22, 0, 35),
		-- на ковре, на ступени пьедестала, у скамейки, у двери хранилища, в боковом проходе
		Forbidden = { V3(0, 0, 5), V3(0, 0, 20), V3(14, 0, 23), V3(-30, 0, 43), V3(-25, 0, 10) },
		SideHall = V3(-25, 3, 20),
		VaultRoom = V3(-8, -10, 50),
		VaultStair = V3(-30.6, 4, 47),
		VaultDoor = V3(-30.6, 3, 43),
		Yard = V3(0, 3, 38),
	}
local ItemFactory = require(Server.Util.ItemFactory)
local Prompts = require(Server.Util.Prompts)
local TestPlayer = require(Server.Tests.TestPlayer)
local TheftService = require(Server.Services.TheftService)
local PvpService = require(Server.Services.PvpService)
local MoveGuard = require(Server.Services.MoveGuard)
local DefenseService = require(Server.Services.DefenseService)
local VaultService = require(Server.Services.VaultService)
local CharacterGroups = require(Server.Util.CharacterGroups)
local PartBuilder = require(Server.Util.PartBuilder)
local Standing = require(Server.Util.Standing)
local Throw = require(ReplicatedStorage.Shared.Config.Throw)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MonsterSize = require(ReplicatedStorage.Shared.MonsterSize)
local HatchRules = require(ReplicatedStorage.Shared.HatchRules)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local ToCannonRules = require(ReplicatedStorage.Shared.ToCannonRules)
local CatchRules = require(ReplicatedStorage.Shared.CatchRules)
local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
local CatchThrow = require(ReplicatedStorage.Shared.CatchThrow)
local CreatureMotion = require(ReplicatedStorage.Shared.CreatureMotion)
local CreatureRigs = require(ReplicatedStorage.Shared.Config.CreatureRigs)
local TutorialRules = require(ReplicatedStorage.Shared.TutorialRules)
local CatchService = require(Server.Services.CatchService)
local ShopService = require(Server.Services.ShopService)
local SettingsService = require(Server.Services.SettingsService)
local TutorialService = require(Server.Services.TutorialService)

local TEST_ITEM = "Z3BonsaiCrab" -- вид биома 1 (зона 3)
local ITEMS_FOLDER = "__TestItems"

-- note — строка с конкретным результатом теста: печатается в отчёте под строкой теста (D56)
type Context = { track: (any) -> (), items: { string }, note: (string) -> () }

local tests: { { name: string, fn: (any, any, Context) -> () } } = {}

local function test(name: string, fn: (any, any, Context) -> ())
	table.insert(tests, { name = name, fn = fn })
end

-- D75: старый цикл (существа и боссы в зонах, поимка, бой, обучение D55) выключен флагом Throw.OldLoop — его
-- тесты (по началу имени) не идут; уйдут вместе со старым кодом на шаге 8 плана D75.
local OLD_LOOP = {
	"Модели:",
	"Сила:",
	"Бой ",
	"Поражение:",
	"Один бой",
	"Ночь прерывает",
	"D49:",
	"Торговец:",
	"Босс ",
	"Боссы ",
	"Полный путь:",
	"Без боя",
	"D55 поимка",
	"D55 занятый",
	"D55 бросок жестом",
	"D55 прерывания",
	"D55 обучение",
	"D74 поимка",
	"D74 катсцена",
	"Тестовый режим",
}

local function oldLoop(name: string): boolean
	for _, prefix in OLD_LOOP do
		if string.sub(name, 1, #prefix) == prefix then
			return true
		end
	end
	return false
end

local function check(condition: any, message: string)
	if not condition then
		error(message, 0)
	end
end

-- Вход уже игравшим (D55: обучение пройдено, тесты обучения — свои). Такого вход ставит в его музей (D120), а тесты
-- начинаются с пустого неба над картой (TestPlayer.new): без возврата площадка «D52: бег…» оказывается под полом музея.
local function join(player: any): boolean
	local start = player.Character.PrimaryPart.Position
	local ok = PlayerSession.Join(player, { mock = true, veteran = true })
	if ok and player.Character then
		player:MoveTo(start)
		MoveGuard.Mark(player)
	end
	return ok
end

local function leave(player: any)
	player.Parent = nil
	PlayerSession.Leave(player)
	player.Character:Destroy()
end

local function plotOf(player: any): PlotService.Plot
	local plot = PlotService.GetPlotOf(player)
	check(plot, player.Name .. " без участка")
	return plot :: PlotService.Plot
end

-- Встать рядом с деталью (витрина, сундук, табличка): на 4 стада перед ней.
-- Игрок перед лицом постамента (у края тумбы, D101: тумбы разной ширины, лицо — сторона -Z тумбы).
-- В загоне (D123) — на его полу, где был бы край тумбы: поле шире, чем дотягивается вор.
local function near(player: any, part: BasePart)
	if part:GetAttribute("ReplaceReach") and part.Size.Y <= GameConfig.Museum.PedestalRoom.Step then
		local edge = PartBuilder.Reach(part) + Layout.ReachBase / 2
		player:MoveTo((part.CFrame * CFrame.new(0, 1 - part.Size.Y / 2, -(edge + 1.7))).Position)
		return
	end
	player:MoveTo((part.CFrame * CFrame.new(0, 0, -(part.Size.Z / 2 + 1.7))).Position)
end

-- Сколько деталей в мире помечено этим uid (больше одной — дубль).
local function countUid(uid: string): number
	local count = 0
	for _, d in workspace:GetDescendants() do
		if d:GetAttribute("ItemUid") == uid then
			count += 1
		end
	end
	return count
end

-- Предмет на карте в точке position (брошенный: Part, uid в реестре, подсказка «Поднять»).
-- rarity — редкость особи (nil — редкость вида).
local function mapItem(ctx: Context, position: Vector3, itemId: string?, rarity: string?): (string, BasePart)
	local folder = workspace:FindFirstChild(ITEMS_FOLDER)
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = ITEMS_FOLDER
		folder.Archivable = false
		folder.Parent = workspace
	end
	local part = ItemFactory.Create(itemId or TEST_ITEM)
	part.Anchored = true
	part.CFrame = CFrame.new(position)
	part.Parent = folder
	local uid = if rarity
		then ItemRegistry.CreateReward(itemId or TEST_ITEM, part, 1, rarity)
		else ItemRegistry.CreateOnMap(itemId or TEST_ITEM, part)
	CarryService.RegisterMapItem(uid, part)
	table.insert(ctx.items, uid)
	return uid, part
end

-- Игрок поднимает новый предмет с карты (через обработчик подсказки «Поднять»).
local function carry(ctx: Context, player: any, itemId: string?, rarity: string?): string
	local position = player.Character.PrimaryPart.Position + Vector3.new(0, 0, 3)
	local uid = mapItem(ctx, position, itemId, rarity)
	CarryService.Handlers.Pickup(player, uid)
	check(ItemRegistry.GetCarriedBy(player) == uid, player.Name .. " не поднял предмет")
	return uid
end

-- Игрок приносит предмет и выставляет его на свою витрину slot.
local function displayOwn(ctx: Context, player: any, slot: number, itemId: string?, rarity: string?): string
	local plot = plotOf(player)
	near(player, plot.showcases[slot])
	local uid = carry(ctx, player, itemId, rarity)
	MuseumService.Handlers.Display(player, plot, slot)
	local entry = ItemRegistry.Get(uid)
	local shown = entry and entry.state == "Displayed" and entry.slot == slot
	check(shown, player.Name .. " не выставил на витрину " .. slot)
	return uid
end

test(
	"Двум игрокам — разные участки и профили; участок освобождается при выходе",
	function(A, B)
		local plotA, plotB = plotOf(A), plotOf(B)
		check(plotA ~= plotB, "участки совпали")
		check(plotA.owner == A and plotB.owner == B, "владельцы участков перепутаны")
		check(plotA.model:GetAttribute("OwnerUserId") == A.UserId, "атрибут OwnerUserId участка A")
		check(DataService.GetData(A) ~= DataService.GetData(B), "у игроков один профиль")
		DataService.AddCoins(A, 500)
		check(DataService.GetData(B).coins == 0, "монеты A попали B")
		local index = plotA.index
		leave(A)
		check(PlotService.GetPlots()[index].owner == nil, "участок A не освободился")
		check(plotB.owner == B, "участок B освободился вместе с A")
	end
)

test("Своё выставление пишется только в свой профиль", function(A, B, ctx)
	local uid = displayOwn(ctx, A, 1)
	local record = DataService.GetData(A).items[uid]
	check(record and record.place == "slot" and record.slot == 1, "нет записи в профиле A")
	check(ItemRegistry.Get(uid).owner == A.UserId, "владелец в реестре не A")
	check(plotOf(A).showcases[1]:GetAttribute("Occupied") == true, "витрина A не занята")
	check(next(DataService.GetData(B).items) == nil, "у B появились экспонаты")
end)

test("Нельзя выставить в чужой музей", function(A, B, ctx)
	local plotA = plotOf(A)
	near(B, plotA.showcases[2])
	local uid = carry(ctx, B)
	MuseumService.Handlers.Display(B, plotA, 2)
	check(ItemRegistry.GetCarriedBy(B) == uid, "предмет ушёл из рук B")
	check(not plotA.showcases[2]:GetAttribute("Occupied"), "витрина A занята")
	local anySlot = ItemRegistry.GetSlotItem(A.UserId, 2) or ItemRegistry.GetSlotItem(B.UserId, 2)
	check(anySlot == nil, "реестр витрин")
	check(
		next(DataService.GetData(A).items) == nil and next(DataService.GetData(B).items) == nil,
		"профили изменились"
	)
	check(B:WasNotified("This isn't your museum"), "нет сообщения «Это чужой музей»")
end)

test(
	"Нельзя переставить, повернуть, убрать или подменить чужой экспонат",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local plotA = plotOf(A)
		near(B, plotA.showcases[1])
		-- D104: поворот и перестановка — из окна «Инвентарь» по uid; чужой uid сервер отклоняет
		InventoryService.Handlers.Action(B, "Move", uid, 2)
		task.wait(0.3) -- ограничитель частоты (settle объявлена ниже)
		InventoryService.Handlers.Action(B, "Rotate", uid)
		task.wait(0.3) -- ограничитель частоты (settle объявлена ниже)
		InventoryService.Handlers.StoreDisplayed(B, plotA, 1)
		local record = DataService.GetData(A).items[uid]
		check(
			record.place == "slot" and record.slot == 1 and record.rot == 0,
			"запись экспоната A изменилась"
		)
		check(
			ItemRegistry.Get(uid).state == "Displayed" and ItemRegistry.CountStored(B.UserId) == 0,
			"реестр изменился"
		)
		check(
			not plotA.showcases[2]:GetAttribute("Occupied"),
			"чужой экспонат переставлен на витрину 2"
		)
		-- свой экспонат B — на несуществующий постамент: отказ
		local own = displayOwn(ctx, B, 1)
		InventoryService.Handlers.Action(B, "Move", own, 999)
		task.wait(0.3) -- ограничитель частоты (settle объявлена ниже)
		check(ItemRegistry.GetSlotItem(B.UserId, 1) == own, "экспонат B ушёл с витрины 1")
		check(DataService.GetData(B).items[own].slot == 1, "запись экспоната B изменилась")
	end
)

test("Нельзя убрать предмет в чужой сундук", function(A, B, ctx)
	local plotA = plotOf(A)
	near(B, plotA.chest)
	local uid = carry(ctx, B)
	InventoryService.Handlers.StoreCarried(B, plotA)
	check(ItemRegistry.GetCarriedBy(B) == uid, "предмет ушёл из рук B")
	check(
		ItemRegistry.CountStored(A.UserId) == 0 and ItemRegistry.CountStored(B.UserId) == 0,
		"предмет в хранилище"
	)
	check(B:WasNotified("This isn't your museum"), "нет сообщения «Это чужой музей»")
end)

test(
	"Нельзя выставить предмет из чужого хранилища или по поддельному uid",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local plotA, plotB = plotOf(A), plotOf(B)
		near(A, plotA.showcases[1])
		InventoryService.Handlers.StoreDisplayed(A, plotA, 1)
		check(ItemRegistry.Get(uid).state == "Stored", "A не убрал экспонат в хранилище")
		near(B, plotB.showcases[1])
		for _, forged in { uid, "не-uid", 42 :: any, string.rep("x", 100) } do
			InventoryService.Handlers.DisplayFromStorage(B, forged, 1)
		end
		local entry = ItemRegistry.Get(uid)
		check(entry.state == "Stored" and entry.owner == A.UserId, "предмет A сдвинулся")
		check(
			ItemRegistry.GetSlotItem(B.UserId, 1) == nil and next(DataService.GetData(B).items) == nil,
			"у B экспонат"
		)
		check(DataService.GetData(A).items[uid].place == "storage", "запись A изменилась")
	end
)

-- Единый инвентарь (D46) ───────────────────────────────────────────────────────────────────────────────────

-- Пауза между вызовами одного входа: ограничитель частоты (GameConfig.RateLimits) режет лишние.
local function settle()
	task.wait(0.3)
end

-- Последнее событие name, отправленное игроку.
local function lastSent(player: any, name: string): any
	local found
	for _, sent in player.Sent do
		if sent.name == name then
			found = sent.args[1]
		end
	end
	return found
end

-- Сколько устройств kind в запасе игрока для музея его нынешнего уровня (D56: запас — по уровням покупки).
local function defenseStock(player: any, kind: string): number
	return DefenseRules.Stock(DataService.Defense(player).owned, kind, DataService.GetData(player).museumLevel)
end

-- Несёт новый предмет и сдаёт его в сундук своего музея (Carried → Stored).
local function toInventory(ctx: Context, player: any, itemId: string?): string
	local plot = plotOf(player)
	near(player, plot.chest)
	local uid = carry(ctx, player, itemId)
	InventoryService.Handlers.StoreCarried(player, plot)
	local entry = ItemRegistry.Get(uid)
	check(
		entry and entry.state == "Stored" and entry.owner == player.UserId,
		player.Name .. ": предмет не в инвентаре"
	)
	settle()
	return uid
end

local function farAway(player: any)
	player:MoveTo(Vector3.new(0, 5, 60)) -- место появления: далеко от музеев
end

test(
	"Инвентарь: выставить, снять и заменить из окна откуда угодно, доход пересчитывается",
	function(A, _B, ctx)
		local first = toInventory(ctx, A, "Z3BonsaiCrab")
		local second = toInventory(ctx, A, "Z9CandleWaxBeast") -- другая зона — доход другой
		farAway(A)
		InventoryService.Handlers.Action(A, "Display", first, 2)
		local e1 = ItemRegistry.Get(first)
		check(
			e1.state == "Displayed" and e1.slot == 2,
			"предмет не выставлен из окна издалека"
		)
		check(DataService.GetData(A).items[first].place == "slot", "профиль: не на постаменте")
		IncomeService.Handlers.Refresh(A)
		check(
			A:GetAttribute("Income") == IncomeService.Of("Z3BonsaiCrab"),
			"доход не равен доходу выставленного"
		)
		settle()
		InventoryService.Handlers.Action(A, "Replace", second, 2)
		local old, new = ItemRegistry.Get(first), ItemRegistry.Get(second)
		check(old.state == "Stored" and new.state == "Displayed" and new.slot == 2, "замена не прошла")
		local data = DataService.GetData(A)
		check(
			data.items[first].place == "storage" and data.items[second].slot == 2,
			"профиль после замены"
		)
		check(countUid(first) == 0 and countUid(second) == 1, "дубли деталей после замены")
		IncomeService.Handlers.Refresh(A)
		check(A:GetAttribute("Income") == IncomeService.Of("Z9CandleWaxBeast"), "доход после замены")
		settle()
		InventoryService.Handlers.Action(A, "Remove", second)
		check(ItemRegistry.Get(second).state == "Stored", "снять не получилось")
		check(not plotOf(A).showcases[2]:GetAttribute("Occupied"), "постамент остался занят")
		IncomeService.Handlers.Refresh(A)
		check((A:GetAttribute("Income") or 0) == 0, "доход остался после снятия")
		local total, displayed = 0, 0
		for _, record in DataService.GetData(A).items do
			total += 1
			displayed += if record.place == "slot" then 1 else 0
		end
		check(total == 2 and displayed == 0, "в инвентаре не 2 предмета")
	end
)

test(
	"Инвентарь: в подготовку, Судную ночь и 10 с доставки экспонаты не меняются (сервер)",
	function(A, _B, ctx)
		local shown = displayOwn(ctx, A, 1)
		local kept = toInventory(ctx, A)
		local plotA = plotOf(A)
		local function locked(label: string)
			near(A, plotA.showcases[1])
			InventoryService.Handlers.StoreDisplayed(A, plotA, 1)
			settle()
			InventoryService.Handlers.Action(A, "Remove", shown)
			settle()
			InventoryService.Handlers.Action(A, "Display", kept, 3)
			settle()
			InventoryService.Handlers.Action(A, "Replace", kept, 1)
			settle()
			InventoryService.Handlers.Action(A, "Move", shown, 2)
			settle()
			check(
				ItemRegistry.Get(shown).state == "Displayed" and ItemRegistry.Get(shown).slot == 1,
				label .. ": экспонат снят"
			)
			check(ItemRegistry.Get(kept).state == "Stored", label .. ": предмет выставлен")
			local record = DataService.GetData(A).items[shown]
			check(record.place == "slot" and record.slot == 1, label .. ": профиль изменился")
		end
		TimeService.SkipTo("Preparation", -5)
		check(GameTime.Current().phase == "Preparation", "не подготовка")
		locked("подготовка")
		check(A:WasNotified("Prep Time:"), "нет причины в сообщении")
		local delivered = toInventory(ctx, A) -- сундук принимает добычу в любую фазу
		check(
			ItemRegistry.Get(delivered).state == "Stored",
			"сундук не принял предмет в подготовку"
		)
		TimeService.SkipTo("DoomNight", -5)
		locked("Судная ночь")
		TimeService.SkipTo("Day", -3)
		check(GameTime.DeliveryWindowEnd(GameTime.Now()) ~= nil, "не окно доставки")
		locked("10 с доставки")
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		InventoryService.Handlers.Action(A, "Remove", shown)
		check(ItemRegistry.Get(shown).state == "Stored", "днём снять нельзя")
	end
)

test(
	"D104: на занятом постаменте хозяину — только «Replace» с монстром в руках; «Повернуть» и «Переставить» — из инвентаря откуда угодно",
	function(A, _B, ctx)
		local plotA = plotOf(A)
		local first = displayOwn(ctx, A, 1)
		local second = displayOwn(ctx, A, 2)
		-- подсказки постамента: «Выставить», «Выставить из инвентаря», «Replace» («Смысл игры», ч. 4) и «Украсть» вору
		local actions: { [string]: boolean } = {}
		for _, d in plotA.showcases[1]:GetDescendants() do
			if d:IsA("ProximityPrompt") then
				actions[d:GetAttribute("Action")] = true
			end
		end
		for _, name in { "Move", "Here", "Rotate", "Store" } do
			check(not actions[name], "на постаменте осталась подсказка " .. name)
		end
		check(
			actions.Display and actions.FromStorage and actions.Replace and actions.Steal,
			"нет «Выставить», «Replace» или «Украсть»"
		)
		farAway(A)
		task.wait(0.2)
		-- поворот из окна: +RotateStep, и в профиле, и у детали
		InventoryService.Handlers.Action(A, "Rotate", first)
		settle()
		check(
			DataService.GetData(A).items[first].rot == GameConfig.Museum.RotateStep,
			"поворот издалека не сработал"
		)
		-- перестановка на свободный постамент
		InventoryService.Handlers.Action(A, "Move", first, 3)
		settle()
		check(
			ItemRegistry.GetSlotItem(A.UserId, 3) == first,
			"не переставлен на свободный постамент 3"
		)
		check(ItemRegistry.GetSlotItem(A.UserId, 1) == nil, "постамент 1 не освободился")
		check(DataService.GetData(A).items[first].slot == 3, "профиль: не постамент 3")
		check(not plotA.showcases[1]:GetAttribute("Occupied"), "витрина 1 осталась занятой")
		-- обмен с занятым
		InventoryService.Handlers.Action(A, "Move", first, 2)
		settle()
		check(
			ItemRegistry.GetSlotItem(A.UserId, 2) == first and ItemRegistry.GetSlotItem(A.UserId, 3) == second,
			"обмен постаментов 2 и 3 не прошёл"
		)
		check(
			DataService.GetData(A).items[first].slot == 2 and DataService.GetData(A).items[second].slot == 3,
			"профиль после обмена"
		)
		check(
			DataService.GetData(A).items[first].rot == GameConfig.Museum.RotateStep,
			"поворот потерялся"
		)
		-- поддельный uid и не-строка: ничего не меняется
		InventoryService.Handlers.Action(A, "Move", "nope", 1)
		settle()
		InventoryService.Handlers.Action(A, "Rotate", 42)
		settle()
		check(
			ItemRegistry.GetSlotItem(A.UserId, 1) == nil,
			"поддельный uid встал на постамент"
		)
		-- в подготовку перестановка запрещена, поворот можно (D46)
		TimeService.SkipTo("Preparation", -5)
		InventoryService.Handlers.Action(A, "Move", first, 1)
		settle()
		check(ItemRegistry.GetSlotItem(A.UserId, 2) == first, "в подготовку переставили")
		InventoryService.Handlers.Action(A, "Rotate", first)
		settle()
		check(
			DataService.GetData(A).items[first].rot == 2 * GameConfig.Museum.RotateStep,
			"в подготовку не повернули"
		)
	end
)

test(
	"Инвентарь: повторные и чужие вызовы InventoryAction не дублируют и не трогают чужое",
	function(A, B, ctx)
		local mine = toInventory(ctx, A)
		local shown = displayOwn(ctx, A, 1)
		-- Одна и та же вещь на два постамента подряд: встаёт один раз.
		InventoryService.Handlers.Action(A, "Display", mine, 2)
		InventoryService.Handlers.Action(A, "Display", mine, 3)
		local entry = ItemRegistry.Get(mine)
		check(
			entry.state == "Displayed" and entry.slot == 2 and countUid(mine) == 1,
			"предмет на двух постаментах"
		)
		check(ItemRegistry.GetSlotItem(A.UserId, 3) == nil, "постамент 3 занят")
		settle()
		-- B: снять, заменить и выставить чужое, неверные аргументы, неизвестное действие.
		for _, args in
			{
				{ "Remove", shown },
				{ "Replace", mine, 1 },
				{ "Display", shown, 1 },
				{ "Display", mine, 99 },
				{ "Steal", shown, 1 },
				{ "Remove", 42 :: any },
				{ "Display", string.rep("y", 200), 1 },
			}
		do
			InventoryService.Handlers.Action(B, table.unpack(args))
			settle()
		end
		check(
			ItemRegistry.Get(shown).state == "Displayed" and ItemRegistry.Get(shown).owner == A.UserId,
			"чужой экспонат сдвинут"
		)
		check(next(DataService.GetData(B).items) == nil, "у B появились предметы")
		-- Лишние вызовы режет ограничитель: 20 подряд — не больше, чем позволяет частота.
		for _ = 1, 20 do
			InventoryService.Handlers.Action(A, "Remove", mine)
			InventoryService.Handlers.Action(A, "Display", mine, 2)
		end
		local after = ItemRegistry.Get(mine)
		check(
			after and (after.state == "Stored" or after.state == "Displayed") and countUid(mine) <= 1,
			"дубль после спама"
		)
		local recordOk = DataService.GetData(A).items[mine]
		check(
			recordOk and ((recordOk.place == "slot") == (after.state == "Displayed")),
			"профиль и реестр разошлись"
		)
	end
)

test(
	"Инвентарь без предела: 12 предметов (больше прежних 10), повторный вход без дублей",
	function(A, _B, ctx)
		local uids = {}
		for i = 1, 12 do
			uids[i] = toInventory(ctx, A, if i % 2 == 0 then "Z3BonsaiCrab" else "Z9CandleWaxBeast")
		end
		InventoryService.Handlers.Action(A, "Display", uids[1], 1)
		check(A:GetAttribute("StorageCount") == 11, "StorageCount не 11")
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл повторно")
		local total = 0
		for _ in DataService.GetData(again).items do
			total += 1
		end
		check(total == 12, ("после входа предметов %d, а не 12"):format(total))
		check(
			ItemRegistry.Get(uids[1]).state == "Displayed" and countUid(uids[1]) == 1,
			"экспонат не восстановлен"
		)
		for i = 2, 12 do
			check(
				ItemRegistry.Get(uids[i]).state == "Stored" and countUid(uids[i]) == 0,
				"предмет " .. i .. " не в инвентаре"
			)
		end
	end
)

-- Кража в Судную ночь (D37, D46) ───────────────────────────────────────────────────────────────────────────

-- Единственного монстра не крадут (D126 п. 1): тестовым хозяевам с одним монстром — запасной в инвентарь.
local function giveSpares()
	for _, plot in PlotService.GetPlots() do
		local owner = plot.owner :: any
		if type(owner) == "table" and DataService.CountItems(owner) == 1 then -- настоящих игроков Studio не трогать
			local uid = ("spare-%d-%d"):format(owner.UserId, os.clock() * 1000)
			DataService.AddItem(owner, uid, {
				id = TEST_ITEM,
				mods = {},
				place = "storage",
				rot = 0,
				acquiredAt = os.time(),
				source = "test",
			})
			ItemRegistry.Restore(uid, TEST_ITEM, owner.UserId, "storage")
		end
	end
end

local function doomNight()
	giveSpares()
	TimeService.SkipTo("DoomNight", -5)
	check(GameTime.TheftPhase(GameTime.Now()) == "Open", "не Судная ночь")
end

-- Вор держит «Украсть» у постамента slot музея владельца: начало, ожидание hold, завершение.
local function steal(thief: any, owner: any, slot: number, hold: number?)
	local plot = plotOf(owner)
	near(thief, plot.showcases[slot])
	TheftService.Handlers.Begin(thief, plot, slot)
	task.wait(hold or (GameConfig.Theft.HoldSeconds + 0.1))
	TheftService.Handlers.Complete(thief, plot, slot)
end

-- Снять паузу после сорванной попытки (D52) — в тестах, где вор сразу пробует снова; саму паузу проверяет
-- отдельный тест «D52: после сорванной попытки…».
local function rested(thief: any)
	TheftService.Handlers.Ledger.retryAt[thief.UserId] = nil
end

local function deliverHome(thief: any)
	local plot = plotOf(thief)
	near(thief, plot.chest)
	MoveGuard.Mark(thief) -- тестовый перенос — как перенос сервером; невозможные перемещения — тест D52
	InventoryService.Handlers.StoreCarried(thief, plot)
end

test(
	"Кража: удержание 3 с, доставка в инвентарь вора, у владельца удалено, лимиты D37",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local other = displayOwn(ctx, A, 2)
		local name = Items[ItemRegistry.Get(uid).itemId].displayName -- D105: в сообщениях — имя экспоната
		doomNight()
		steal(B, A, 1)
		local entry = ItemRegistry.Get(uid)
		check(
			entry.state == "Stolen" and entry.carrier == B and ItemRegistry.GetCarriedBy(B) == uid,
			"B не унёс экспонат"
		)
		check(not plotOf(A).showcases[1]:GetAttribute("Occupied"), "постамент не опустел")
		check(
			DataService.GetData(A).items[uid] ~= nil,
			"до доставки экспонат уже ушёл из профиля A"
		)
		local took = Loc.Msg("Theft.ThiefTook", Loc.Name(name), 1)
		check(
			A:WasNotified(took),
			"владельцу нет уведомления с именем «"
				.. name
				.. "» и постаментом 1"
		)
		ctx.note("владельцу: " .. Loc.English(took))
		deliverHome(B)
		check(
			B:WasNotified(Loc.Msg("Theft.Snatched", Loc.Name(name))),
			"вору нет уведомления с именем экспоната"
		)
		check(
			A:WasNotified(Loc.Msg("Theft.Robbed", Loc.Name(name))),
			"владельцу нет «украли» с именем экспоната"
		)
		local after = ItemRegistry.Get(uid)
		check(
			after and after.state == "Stored" and after.owner == B.UserId,
			"после доставки не в инвентаре B"
		)
		check(DataService.GetData(A).items[uid] == nil, "у A осталась запись — дубль")
		local record = DataService.GetData(B).items[uid]
		check(
			record and record.place == "storage" and record.source == "raid" and record.from == A.UserId,
			"запись B"
		)
		check(countUid(uid) == 0, "в мире осталась деталь украденного")
		-- подтверждение журнала (сохранения профилей) снимает pending
		local started = os.clock()
		while
			DataService.GetData(B).items[uid].pending ~= nil
			and os.clock() - started < GameConfig.Theft.SaveTimeout + 2
		do
			task.wait(0.2)
		end
		check(
			DataService.GetData(B).items[uid].pending == nil,
			"передача не подтверждена журналом"
		)
		-- лимиты: второй кражи у B нет, музей A больше не теряет
		steal(B, A, 2, 0.1)
		check(ItemRegistry.Get(other).state == "Displayed", "вторая кража B прошла")
		check(
			B:WasNotified("You already snatched an item tonight"),
			"нет причины отказа второй кражи"
		)
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		check(join(C), "C не вошёл")
		steal(C, A, 2, 0.1)
		check(ItemRegistry.Get(other).state == "Displayed", "музей A потерял второй предмет")
		check(C:WasNotified("This museum already lost an item tonight"), "нет причины отказа C")
	end
)

test(
	"Кража: провалы возвращают экспонат на постамент, лимиты не тратятся",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		doomNight()
		local plotA = plotOf(A)
		-- отпустил E раньше времени
		near(B, plotA.showcases[1])
		TheftService.Handlers.Begin(B, plotA, 1)
		check(ItemRegistry.Get(uid).state == "Lifting", "удержание не началось")
		TheftService.Handlers.Cancel(B)
		check(
			ItemRegistry.Get(uid).state == "Displayed" and ItemRegistry.Get(uid).slot == 1,
			"после отпускания не на месте"
		)
		-- поддельное завершение через 1 с
		rested(B)
		steal(B, A, 1, 1)
		check(ItemRegistry.Get(uid).state == "Displayed", "кража за 1 с прошла")
		-- Triggered без начала удержания
		TheftService.Handlers.Complete(B, plotA, 1)
		check(ItemRegistry.Get(uid).state == "Displayed", "кража без удержания прошла")
		-- поражение вора с добычей
		task.wait(0.3)
		rested(B)
		steal(B, A, 1)
		check(ItemRegistry.Get(uid).state == "Stolen", "вторая попытка не удалась")
		TheftService.OnDefeated(B)
		local back = ItemRegistry.Get(uid)
		check(
			back.state == "Displayed" and back.slot == 1 and back.owner == A.UserId,
			"после поражения не вернулся"
		)
		check(
			ItemRegistry.GetCarriedBy(B) == nil and countUid(uid) == 1,
			"добыча осталась у B или дубль"
		)
		check(
			plotA.showcases[1]:GetAttribute("Occupied") == true,
			"постамент не занят после возврата"
		)
		-- бросил добычу (G)
		task.wait(0.3)
		rested(B)
		steal(B, A, 1)
		CarryService.Drop(B)
		check(ItemRegistry.Get(uid).state == "Displayed", "брошенная добыча не вернулась")
		-- время доставки вышло
		task.wait(0.3)
		rested(B)
		steal(B, A, 1)
		check(ItemRegistry.Get(uid).state == "Stolen", "третья попытка не удалась")
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
		TheftService.Handlers.Sweep()
		check(ItemRegistry.Get(uid).state == "Displayed", "после 10 с доставки не вернулся")
		check(
			DataService.GetData(A).items[uid] ~= nil and next(DataService.GetData(B).items) == nil,
			"профили изменились"
		)
		check(
			DataService.GetStat(B, "theftEvent") == nil and DataService.GetStat(A, "lossEvent") == nil,
			"лимиты потрачены"
		)
	end
)

test(
	"Кража: два вора на один экспонат, Stored и свои — нельзя, в 10 с доставки новая не начинается",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local stored = toInventory(ctx, A)
		local own = displayOwn(ctx, B, 1)
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		check(join(C), "C не вошёл")
		doomNight()
		local plotA = plotOf(A)
		near(B, plotA.showcases[1])
		near(C, plotA.showcases[1])
		TheftService.Handlers.Begin(B, plotA, 1)
		TheftService.Handlers.Begin(C, plotA, 1)
		check(ItemRegistry.Get(uid).thief == B, "экспонат снимают двое")
		check(C:WasNotified("Someone is already snatching"), "C не получил причину")
		TheftService.Handlers.Cancel(B)
		-- свой экспонат и предмет из инвентаря
		rested(B)
		steal(B, B, 1, 0.1)
		check(ItemRegistry.Get(own).state == "Displayed", "B украл свой экспонат")
		check(ItemRegistry.Get(stored).state == "Stored", "предмет из инвентаря A сдвинулся")
		-- окно доставки: новая кража не начинается
		TimeService.SkipTo("Day", -3)
		check(GameTime.TheftPhase(GameTime.Now()) == "Delivery", "не окно доставки")
		near(C, plotA.showcases[1])
		TheftService.Handlers.Begin(C, plotA, 1)
		check(ItemRegistry.Get(uid).state == "Displayed", "кража в окне доставки началась")
	end
)

test(
	"D126: единственного монстра не крадут — ни с постамента, ни через дверь; второй в инвентаре — можно, украденный в пути не в счёт",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		doomNight()
		local items, spare = DataService.GetData(A).items, nil
		for id in items do
			spare = if id ~= uid then id else spare
		end
		local plotA, why = plotOf(A), "This is their only monster"
		local record = items[spare]
		local function begins(): boolean
			settle()
			rested(B)
			near(B, plotA.showcases[1])
			B:ClearSent()
			TheftService.Handlers.Begin(B, plotA, 1)
			local lifting = ItemRegistry.Get(uid).state == "Lifting"
			TheftService.Handlers.Cancel(B)
			return lifting
		end
		items[spare] = nil
		check(
			not begins() and B:WasNotified(why),
			"единственного крадут: " .. table.concat(B:Notices(), "; ")
		)
		-- дверь (D126 п. 1): то же правило
		DefenseService.Handlers.Museum(A.UserId).installed.Door =
			{ kind = "Door", level = 1, spot = "Entrance", hp = 0, lastAttack = 0, broken = false } :: any
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4))
		B:ClearSent()
		DefenseService.Handlers.HackBegin(B, A, plotA)
		DefenseService.Handlers.Museum(A.UserId).installed.Door = nil
		check(
			DefenseService.Handlers.Museum(A.UserId).hackBegan[B] == nil and B:WasNotified(why),
			"дверь к единственному ломают"
		)
		items[spare] = record
		record.pending = "journal" -- сам хозяин украл его, но журнал передачу ещё не подтвердил
		check(not begins() and B:WasNotified(why), "украденное в пути посчитано")
		record.pending = nil
		check(
			begins(),
			"второй в инвентаре, а красть нельзя: " .. table.concat(B:Notices(), "; ")
		)
	end
)

test(
	"D126: о краже с постамента хозяин узнаёт в начале — строка и метка вора; отпустил — метки нет, нажатия в паузу строк не шлют",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local line = Loc.Msg("Theft.Started", Loc.Name(Items[TEST_ITEM].displayName))
		doomNight()
		local plotA = plotOf(A)
		near(B, plotA.showcases[1])
		A:ClearSent()
		TheftService.Handlers.Begin(B, plotA, 1)
		check(ItemRegistry.Get(uid).state == "Lifting", "кража не началась")
		check(A:WasNotified(line), "хозяину нет строки: " .. table.concat(A:Notices(), "; "))
		check(B:GetAttribute("ThiefOf") == A.UserId, "нет метки над вором")
		TheftService.Handlers.Cancel(B)
		check(B:GetAttribute("ThiefOf") == nil, "отпустил, а метка осталась")
		A:ClearSent()
		for _ = 1, 3 do
			settle()
			TheftService.Handlers.Begin(B, plotA, 1)
			TheftService.Handlers.Cancel(B)
		end
		check(#A:Notices() == 0, "нажатия в паузу шлют хозяину строки: " .. #A:Notices())
		check(B:GetAttribute("ThiefOf") == nil, "метка без кражи")
		rested(B)
		steal(B, A, 1)
		check(
			ItemRegistry.Get(uid).state == "Stolen" and B:GetAttribute("ThiefOf") == A.UserId,
			"вор с добычей без метки"
		)
		TheftService.OnDefeated(B)
		check(B:GetAttribute("ThiefOf") == nil, "проиграл, а метка осталась")
	end
)

test(
	"D127 вор вышел с добычей — хозяину строка, что монстр вернулся; отпустил или вышел, пока снимал, — никому ничего",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local back = Loc.Msg("Theft.BackOnPedestal", Loc.Name(Items[TEST_ITEM].displayName), 1)
		doomNight()
		local plotA = plotOf(A)
		-- вор кончил так, как в stop; монстр на месте в любом случае
		local function stopped(when: string, stop: (any) -> ())
			A:ClearSent()
			B:ClearSent()
			stop(B)
			check(ItemRegistry.Get(uid).state == "Displayed", when .. ": монстр не на месте")
			check(#B:Notices() == 0, when .. ": вору " .. table.concat(B:Notices(), "; "))
		end
		for when, stop in
			{ ["отпустил"] = TheftService.Handlers.Cancel, ["вышел"] = TheftService.OnPlayerLeaving }
		do
			near(B, plotA.showcases[1])
			TheftService.Handlers.Begin(B, plotA, 1)
			check(ItemRegistry.Get(uid).state == "Lifting", when .. ": кража не началась")
			stopped(when, stop)
			check(#A:Notices() == 0, when .. ", а хозяину: " .. table.concat(A:Notices(), "; "))
			rested(B)
			settle()
		end
		steal(B, A, 1)
		check(ItemRegistry.Get(uid).state == "Stolen", "не украден: " .. table.concat(B:Notices(), "; "))
		stopped("вышел с добычей", TheftService.OnPlayerLeaving)
		check(
			#A:Notices() == 1 and A:WasNotified(back),
			"вышел с добычей, а хозяину: " .. table.concat(A:Notices(), "; ")
		)
	end
)

test(
	"D127 целая дверь: кражу не закончить и тому, кто уже внутри, — монстр на месте, руки пусты; взломана — закончить",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		TimeService.SkipTo("Preparation", -5)
		DefenseRules.Add(DataService.Defense(A).owned, "Door", 1, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Door, "дверь не встала")
		doomNight()
		local plotA = plotOf(A)
		-- начало и конец в одном кадре: иначе такт двери сам выставит вора
		local function take()
			near(B, plotA.showcases[1])
			B:ClearSent()
			TheftService.Handlers.Begin(B, plotA, 1)
			local theft = TheftService.Current(B) :: any
			check(theft, "кража не началась: " .. table.concat(B:Notices(), "; "))
			theft.startedAt -= GameConfig.Theft.HoldSeconds + 0.1
			TheftService.Handlers.Complete(B, plotA, 1)
		end
		take()
		check(
			ItemRegistry.Get(uid).state == "Displayed" and ItemRegistry.GetCarriedBy(B) == nil,
			"украл из-за целой двери"
		)
		check(B:WasNotified("Steel Door: break it open first"), "нет строки про взлом")
		rested(B)
		settle()
		museum.hacked = true
		take()
		check(
			ItemRegistry.Get(uid).state == "Stolen" and ItemRegistry.GetCarriedBy(B) == uid,
			"дверь взломана, а не украсть: " .. table.concat(B:Notices(), "; ")
		)
	end
)

test(
	"D127 кто этой ночью уже украл: атрибут TheftNight — номер ночи: сдал, хозяин вышел раньше сдачи, вошёл заново; пока несёт — нет",
	function(A, B, ctx)
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		check(join(C), "C не вошёл")
		displayOwn(ctx, A, 1)
		displayOwn(ctx, C, 1)
		doomNight()
		local event = GameTime.DoomEventId(GameTime.Now())
		steal(B, A, 1)
		check(TheftService.Current(B), "не украдено: " .. table.concat(B:Notices(), "; "))
		check(B:GetAttribute("TheftNight") == nil, "ещё несёт, а кража засчитана")
		deliverHome(B)
		check(
			event and B:GetAttribute("TheftNight") == event,
			"сдал: атрибут " .. tostring(B:GetAttribute("TheftNight"))
		)
		steal(A, C, 1)
		check(TheftService.Current(A), "не украдено у C: " .. table.concat(A:Notices(), "; "))
		leave(C)
		check(
			A:GetAttribute("TheftNight") == event,
			"хозяин вышел: атрибут " .. tostring(A:GetAttribute("TheftNight"))
		)
		local userId = B.UserId
		leave(B)
		local again = TestPlayer.new("Тест_B_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "B не вошёл снова")
		check(
			again:GetAttribute("TheftNight") == event,
			"вошёл заново: атрибут " .. tostring(again:GetAttribute("TheftNight"))
		)
	end
)

test(
	"D52: красть только изнутри музея и при прямой видимости экспоната",
	function(A, B, ctx)
		-- постамент Эпического у боковой стены (место 6): шире Обычного — дотянуться можно и из-за стены
		local SLOT = 6
		local uid = displayOwn(ctx, A, SLOT, nil, "Epic")
		doomNight()
		local plotA = plotOf(A)
		local showcase = plotA.showcases[SLOT]
		local at = plotA.floorOrigin:PointToObjectSpace(showcase.Position)
		local side = if at.X >= 0 then 1 else -1
		-- снаружи, за наружной стеной музея: до постамента в радиусе кражи, но не внутри и стена закрывает
		local outside = plotA.floorOrigin:PointToWorldSpace(Vector3.new(side * (Layout.Size.HalfWidth + 0.8), 3, at.Z))
		check(
			(
				(outside - showcase.Position).Magnitude
				< GameConfig.Theft.Distance + GameConfig.Theft.ReachSlack + PartBuilder.Reach(showcase)
			) == not X3,
			"точка снаружи: не та дальность до постамента"
		)
		B:MoveTo(outside)
		TheftService.Handlers.Begin(B, plotA, SLOT)
		check(
			ItemRegistry.Get(uid).state == "Displayed",
			"кража снаружи через стену началась"
		)
		if X3 then -- стена и подход втрое шире: снаружи до постамента уже не дотянуться
			check(
				B:WasNotified("Too far"),
				"нет причины «далеко»: " .. table.concat(B:Notices(), "; ")
			)
		else
			check(B:WasNotified("only from inside the museum"), "нет причины «изнутри музея»")
		end
		-- внутри, но между вором и экспонатом стена со столкновениями — не видно (стена перед вором: он в 1.7 от края тумбы,
		-- а середина пути до её центра у музея ×3 — уже внутри тумбы)
		near(B, showcase)
		local root = B.Character.PrimaryPart :: BasePart
		local wall = Instance.new("Part")
		wall.Name = "__TestWall"
		wall.Anchored = true
		wall.CanCollide = true
		wall.Size = Vector3.new(8, 8, 0.4)
		local flat = (showcase.Position - root.Position) * Vector3.new(1, 0, 1)
		wall.CFrame = CFrame.lookAlong(root.Position + flat.Unit * 0.85, flat)
		wall.Parent = plotA.model:FindFirstChild("Building")
		TheftService.Handlers.Begin(B, plotA, SLOT)
		local blockedState = ItemRegistry.Get(uid).state
		wall:Destroy()
		check(blockedState == "Displayed", "кража сквозь стену внутри зала началась")
		check(B:WasNotified("Can't see the exhibit"), "нет причины «не видно»")
		-- видно и внутри — начинается; ушёл наружу до конца удержания — сорвалась
		TheftService.Handlers.Begin(B, plotA, SLOT)
		check(
			ItemRegistry.Get(uid).state == "Lifting",
			"кража изнутри при видимости не началась"
		)
		task.wait(GameConfig.Theft.HoldSeconds + 0.1)
		B:MoveTo(outside)
		TheftService.Handlers.Complete(B, plotA, SLOT)
		check(ItemRegistry.Get(uid).state == "Displayed", "завершили снаружи")
		check(ItemRegistry.GetCarriedBy(B) == nil, "добыча у вора после провала")
		-- срыв в конце удержания — тоже пауза
		near(B, showcase)
		B:ClearSent()
		TheftService.Handlers.Begin(B, plotA, SLOT)
		check(
			ItemRegistry.Get(uid).state == "Displayed",
			"после срыва в конце удержания паузы нет"
		)
		check(B:WasNotified("Theft.RetryIn"), "нет причины паузы после срыва")
		-- внутри и видно, но дальше Distance + ReachSlack (свой допуск, не общий +4) — далеко
		rested(B)
		local far = GameConfig.Theft.Distance + GameConfig.Theft.ReachSlack + PartBuilder.Reach(showcase) + 1
		B:MoveTo(showcase.Position + (root.Position - showcase.Position).Unit * far)
		TheftService.Handlers.Begin(B, plotA, SLOT)
		check(ItemRegistry.Get(uid).state == "Displayed", "кража с " .. far .. " ст. началась")
		check(B:WasNotified("Too far"), "нет причины «далеко»")
		if not X3 then
			return
		end
		-- музей ×3: из хранилища под постаментом места 4 (в радиусе, но не «внутри музея»)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		local under = displayOwn(ctx, A, 4, nil, "Epic")
		local center = displayOwn(ctx, A, 1, nil, "Epic")
		doomNight()
		local function refused(when: string, slot: number, at: Vector3, reason: string)
			rested(B)
			settle()
			B:ClearSent()
			B:MoveTo(plotA.floorOrigin * at)
			TheftService.Handlers.Begin(B, plotA, slot)
			local item = if slot == 1 then center else under
			check(ItemRegistry.Get(item).state == "Displayed", when .. ": кража началась")
			check(B:WasNotified(reason), when .. ": не та причина: " .. table.concat(B:Notices(), "; "))
		end
		refused("из хранилища", 4, Vector3.new(-56.25, -13, 150), "only from inside the museum")
		-- этажи разнесены на 52.2: с балкона до главного пьедестала во дворе не дотянуться
		refused("с балкона", 1, Vector3.new(44.5, 55.2, 69), "Too far")
		refused("над главным пьедесталом", 1, Vector3.new(0, 55.2, 69), "Too far")
	end
)

test(
	"D52: после сорванной попытки — пауза 5 с; музей не занят повторным удержанием",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		doomNight()
		local plotA = plotOf(A)
		near(B, plotA.showcases[1])
		TheftService.Handlers.Begin(B, plotA, 1)
		check(ItemRegistry.Get(uid).state == "Lifting", "кража не началась")
		TheftService.Handlers.Cancel(B)
		B:ClearSent()
		TheftService.Handlers.Begin(B, plotA, 1)
		check(
			ItemRegistry.Get(uid).state == "Displayed",
			"повтор сразу после отмены начался"
		)
		check(B:WasNotified("Theft.RetryIn"), "нет причины паузы")
		-- музей свободен: другой вор начинает сразу
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		check(join(C), "C не вошёл")
		near(C, plotA.showcases[1])
		TheftService.Handlers.Begin(C, plotA, 1)
		check(
			ItemRegistry.Get(uid).state == "Lifting" and ItemRegistry.Get(uid).thief == C,
			"другой вор не смог начать"
		)
		TheftService.Handlers.Cancel(C)
		-- через RetrySeconds вор снова может
		task.wait(GameConfig.Theft.RetrySeconds + 0.1)
		TheftService.Handlers.Begin(B, plotA, 1)
		check(
			ItemRegistry.Get(uid).state == "Lifting" and ItemRegistry.Get(uid).thief == B,
			"после паузы не начать"
		)
		TheftService.Handlers.Cancel(B)
	end
)

-- Проверки MoveGuard в режиме «нарушение срывает кражу, капкан возвращает» (по умолчанию — режим логирования, D52).
local function enforced(fn: () -> ())
	local was = GameConfig.MoveGuard.Enforce
	GameConfig.MoveGuard.Enforce = true
	local ok, err = pcall(fn)
	GameConfig.MoveGuard.Enforce = was
	if not ok then
		error(err, 0)
	end
end

-- Площадка под тестовым игроком (высоко над картой, вдали от всего): ровный пол, над головой пусто. base — где стоит
-- корень на площадке.
local function onPlatform(player: any, fn: (base: Vector3, platform: Part) -> ())
	local root = player.Character.PrimaryPart :: BasePart
	local platform = Instance.new("Part")
	platform.Name = "MoveGuardTestFloor"
	platform.Anchored = true
	platform.Archivable = false
	platform.Size = Vector3.new(60, 1, 60)
	platform.CFrame = CFrame.new(root.Position - Vector3.new(0, 10, 0))
	platform.Parent = workspace
	local base = platform.Position + Vector3.new(0, platform.Size.Y / 2 + root.Size.Y / 2, 0)
	local ok, err = pcall(fn, base, platform)
	platform:Destroy()
	if not ok then
		error(err, 0)
	end
end

test(
	"D52: вор с добычей не телепортируется; рывок после лагов — можно; из капкана не уйти",
	function(A, B, ctx)
		enforced(function()
			local uid = displayOwn(ctx, A, 1)
			doomNight()
			local plotA, plotB = plotOf(A), plotOf(B)
			-- телепорт с добычей к своему сундуку: при переноске (sweep) — провал, экспонат владельцу
			steal(B, A, 1)
			check(ItemRegistry.Get(uid).state == "Stolen", "B не унёс экспонат")
			near(B, plotB.chest)
			TheftService.Handlers.Sweep()
			check(
				ItemRegistry.Get(uid).state == "Displayed",
				"телепорт с добычей не замечен при переноске"
			)
			check(B:WasNotified("Moving too fast"), "нет причины вору")
			-- телепорт прямо к сундуку и сдача сразу — сдача отклонена
			rested(B)
			steal(B, A, 1)
			near(B, plotB.chest)
			InventoryService.Handlers.StoreCarried(B, plotB)
			check(ItemRegistry.Get(uid).state == "Displayed", "сдача после телепорта прошла")
			check(
				DataService.GetData(A).items[uid] ~= nil and DataService.GetData(B).items[uid] == nil,
				"профили изменились"
			)
			-- честный бег челноком по залу не быстрее скорости (пол под ногами) — добыча остаётся
			rested(B)
			steal(B, A, 1)
			local humanoid = B.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
			local root = B.Character.PrimaryPart :: BasePart
			local origin = plotA.floorOrigin
			local half = humanoid.WalkSpeed * 0.75
			B:MoveTo(origin * Vector3.new(-half, 3, 4))
			MoveGuard.Mark(B) -- тестовый перенос в зал — как перенос сервером
			local step = humanoid.WalkSpeed * 0.25
			for i = 1, 4 do
				task.wait(0.25)
				B:MoveTo(origin * Vector3.new(-half + (i % 2) * step, 3, 4))
				TheftService.Handlers.Sweep()
			end
			check(ItemRegistry.Get(uid).state == "Stolen", "честный бег сочтён телепортом")
			-- сеть молчала 1.5 с, затем рывок на столько, сколько можно пробежать за это время — не нарушение
			task.wait(1.5)
			B:MoveTo(origin * Vector3.new(half, 3, 4))
			TheftService.Handlers.Sweep()
			check(
				ItemRegistry.Get(uid).state == "Stolen",
				"рывок после зависания сети сочтён телепортом"
			)
			-- телепорт, который сервер тут же «перенёс» (выброс из чужого хранилища), не прячет нарушение до переноса
			B:MoveTo(origin * Vector3.new(half, 3, 4) + Vector3.new(0, 0, 120))
			MoveGuard.Teleport(B, CFrame.new(origin * Vector3.new(0, 3, -20)))
			TheftService.Handlers.Sweep()
			check(
				ItemRegistry.Get(uid).state == "Displayed",
				"телепорт перед переносом сервером не замечен"
			)
			-- капкан: ушёл дальше PinRadius — сервер возвращает; перенос сервером точку капкана не меняет; после — свободен
			B:MoveTo(plotA.floorOrigin.Position + Vector3.new(0, 3, 0))
			check(PvpService.Handlers.Snare(B, 1), "капкан не сработал")
			local trapAt = root.Position
			local function away(): number
				return Vector3.new(root.Position.X - trapAt.X, 0, root.Position.Z - trapAt.Z).Magnitude
			end
			B:MoveTo(trapAt + Vector3.new(10, 0, 0))
			MoveGuard.CheckPins()
			check(away() <= GameConfig.MoveGuard.PinRadius, "из капкана ушёл: " .. away())
			MoveGuard.Teleport(B, CFrame.new(trapAt + Vector3.new(0, 0, 30))) -- например, выброс из хранилища
			MoveGuard.CheckPins()
			check(
				away() <= GameConfig.MoveGuard.PinRadius,
				"перенос сервером снял капкан: " .. away()
			)
			check(B:GetAttribute("Snared") == true, "капкан снялся от возврата")
			task.wait(1.2)
			check(
				not MoveGuard.IsPinned(B) and B:GetAttribute("Snared") == nil,
				"после капкана не свободен"
			)
			B:MoveTo(trapAt + Vector3.new(10, 0, 0))
			MoveGuard.CheckPins()
			check(
				(root.Position - (trapAt + Vector3.new(10, 0, 0))).Magnitude < 0.5,
				"после капкана вернули к нему"
			)
		end)
	end
)

test(
	"D52: режим логирования — нарушение записано, кража не срывается, капкан не возвращает",
	function(A, B, ctx)
		check(
			not MoveGuard.Enforced(),
			"по умолчанию должен быть режим логирования"
		)
		local uid = displayOwn(ctx, A, 1)
		doomNight()
		local plotA, plotB = plotOf(A), plotOf(B)
		steal(B, A, 1)
		local before = B:GetAttribute("MoveViolations") or 0
		near(B, plotB.chest)
		TheftService.Handlers.Sweep()
		check(
			ItemRegistry.Get(uid).state == "Stolen",
			"в режиме логирования кража сорвалась"
		)
		check((B:GetAttribute("MoveViolations") or 0) > before, "нарушение не записано")
		check(not B:WasNotified("Moving too fast"), "вору сообщили о срыве")
		CarryService.Drop(B)
		check(ItemRegistry.Get(uid).state == "Displayed", "брошенная добыча не вернулась")
		B:MoveTo(plotA.floorOrigin.Position + Vector3.new(0, 3, 0))
		check(PvpService.Handlers.Snare(B, 1), "капкан не сработал")
		local root = B.Character.PrimaryPart :: BasePart
		local spot = root.Position + Vector3.new(10, 0, 0)
		local count = B:GetAttribute("MoveViolations") or 0
		B:MoveTo(spot)
		MoveGuard.CheckPins()
		check(
			(root.Position - spot).Magnitude < 0.5,
			"в режиме логирования капкан вернул игрока"
		)
		check((B:GetAttribute("MoveViolations") or 0) == count + 1, "уход из капкана не записан")
		task.wait(1.2)
	end
)

test(
	"D52: проверка перемещений — переносы сервера, запоздавшие пакеты и новый персонаж не нарушение",
	function(A)
		local root = A.Character.PrimaryPart :: BasePart
		MoveGuard.Mark(A)
		-- перенос сервером
		local start = root.Position
		MoveGuard.Teleport(A, CFrame.new(start + Vector3.new(200, 0, 0)))
		check((MoveGuard.Step(A)), "перенос сервером сочтён телепортом")
		check(MoveGuard.TransferredWithin(A, 0.5), "перенос не отмечен для защиты")
		-- запоздавшие пакеты клиента ещё возвращают старую точку, потом — новую: не нарушение
		A:MoveTo(start)
		check(
			(MoveGuard.Step(A)),
			"старая точка сразу после переноса сочтена телепортом"
		)
		A:MoveTo(start + Vector3.new(200, 0, 0))
		check(
			(MoveGuard.Step(A)),
			"новая точка после переноса сочтена телепортом"
		)
		-- третья точка в отсрочке — нарушение: перенос не даёт бесплатного телепорта
		A:MoveTo(start + Vector3.new(200, 0, 100))
		check(
			not (MoveGuard.Step(A)),
			"телепорт в отсрочке после переноса не замечен"
		)
		task.wait(GameConfig.MoveGuard.TransferGrace + 0.1)
		check(not MoveGuard.TransferredWithin(A, 0.5), "перенос «недавний» через секунду")
		-- телепорт клиента без переноса сервером — нарушение
		A:MoveTo(root.Position + Vector3.new(200, 0, 0))
		check(not (MoveGuard.Step(A)), "телепорт на 200 ст. не замечен")
		-- телепорт клиента и сразу перенос сервером: нарушение до переноса вернёт следующая проверка
		MoveGuard.Mark(A)
		A:MoveTo(root.Position + Vector3.new(150, 0, 0))
		MoveGuard.Teleport(A, CFrame.new(root.Position + Vector3.new(0, 0, 20)))
		check(
			not (MoveGuard.Step(A)),
			"телепорт перед переносом сервером не замечен"
		)
		check((MoveGuard.Step(A)), "нарушение до переноса засчитано дважды")
		-- падение вниз (по вертикали) — не нарушение
		A:MoveTo(root.Position + Vector3.new(0, -60, 0))
		check((MoveGuard.Step(A)), "падение сочтено телепортом")
		-- новый персонаж (возрождение) — новая отметка
		local old = A.Character
		local copy = old:Clone()
		copy.Parent = old.Parent
		A.Character = copy
		copy.PrimaryPart.CFrame = CFrame.new(root.Position + Vector3.new(500, 0, 0))
		check((MoveGuard.Step(A)), "возрождение сочтено телепортом")
		A.Character = old
		copy:Destroy()
	end
)

test(
	"D52: бег вдвое быстрее, полёт и покачивание — нарушение; бег в допуске, прыжок, падение, край, ферма — нет",
	function(A)
		local humanoid = A.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
		local speed = humanoid.WalkSpeed
		local seconds = GameConfig.MoveGuard.HoverSeconds + 1
		onPlatform(A, function(base: Vector3, platform: Part)
			-- челноком по площадке, шаг раз в 0.25 с: rate — во сколько раз быстрее скорости персонажа
			local function shuttle(rate: number, steps: number): boolean
				A:MoveTo(base)
				MoveGuard.Mark(A)
				local side = 1
				for _ = 1, steps do
					task.wait(0.25)
					side = -side
					A:MoveTo(base + Vector3.new(side * speed * rate * 0.125, 0, 0))
					if not (MoveGuard.Step(A)) then
						return false
					end
				end
				return true
			end
			check(not shuttle(2, 10), "бег вдвое быстрее скорости не замечен")
			check(
				shuttle(1.1, 8),
				"бег в пределах допуска (×1.1) сочтён нарушением"
			)
			-- высота: путь — список высот над площадкой по шагам 0.25 с (последняя повторяется до конца)
			A:MoveTo(base)
			check(
				math.abs((MoveGuard.Gap(A) or -1)) < 0.1,
				"стоящий на площадке не на полу: " .. tostring(MoveGuard.Gap(A))
			)
			local limit = MoveGuard.HoverLimit(A)
			local function fly(at: Vector3, heights: { number }): boolean
				A:MoveTo(at + Vector3.new(0, heights[1], 0))
				MoveGuard.Mark(A)
				local started, i = os.clock(), 1
				while os.clock() - started < seconds do
					task.wait(0.25)
					i += 1
					A:MoveTo(at + Vector3.new(0, heights[math.min(i, #heights)], 0))
					if not (MoveGuard.Step(A)) then
						return false
					end
				end
				return true
			end
			check(fly(base, { limit - 2 }), "высота прыжка сочтена полётом")
			local fall = {}
			for k = 0, 7 do
				fall[k + 1] = limit + 14 - 2 * k -- падение 8 ст./с, всё время выше порога
			end
			fall[9] = 0
			check(fly(base, fall), "падение сочтено полётом")
			check(not fly(base, { limit + 3 }), "полёт выше прыжка не замечен")
			local bob = {}
			for k = 1, 12 do
				bob[k] = limit + (if k % 2 == 0 then 1 else 3) -- вверх-вниз на 2 ст. выше прыжка
			end
			check(not fly(base, bob), "покачивание выше прыжка не замечено")
			-- край площадки: центр корня над пустотой, стопа на краю — не полёт
			local edge = base + Vector3.new(platform.Size.X / 2 + 1, 0, 0)
			check(fly(edge, { 0 }), "стоящий на краю сочтён летящим")
			-- ферма (TrussPart) рядом — лазание, не полёт
			local truss = Instance.new("TrussPart")
			truss.Anchored = true
			truss.Archivable = false
			truss.Size = Vector3.new(2, 30, 2)
			truss.CFrame = CFrame.new(base + Vector3.new(0, 15, 2))
			truss.Parent = workspace
			local ok, climbed = pcall(fly, base, { limit + 6 })
			truss:Destroy()
			check(ok and climbed, "лазание по ферме сочтено полётом")
		end)
	end
)

test(
	"D52: прыжок над ловушкой — не касание; бег и телепорт по полу через неё — касание; перенос сервером — нет",
	function(A, B)
		DataService.AddCoins(A, 1e6)
		TimeService.SkipTo("Preparation", -5)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Trap)
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Trap ~= nil, "ловушка не встала")
		TimeService.SkipTo("DoomNight", -5)
		PvpService.Handlers.Reset()
		local origin = plotOf(A).floorOrigin
		local fb = PvpService.Handlers.Fighter(B)
		-- шаг вора по залу: off — вдоль зала от середины ловушки, y — корень над полом (стоя 3); и такт защиты
		local function stand(off: number, y: number?)
			B.Character.PrimaryPart.CFrame = CFrame.new(origin * (SPOT.Trap + Vector3.new(0, y or 3, off)))
			DefenseService.Handlers.Tick()
		end
		local function carried(off: number) -- перенос сервером
			MoveGuard.Teleport(B, CFrame.new(origin * (SPOT.Trap + Vector3.new(0, 3, off))))
			DefenseService.Handlers.Tick()
		end
		carried(if X3 then -33 else -11) -- в музей
		carried(if X3 then 33 else 11) -- через ловушку
		check(
			fb.hp == fb.maxHp,
			"перенос сервером через ловушку засчитан как пробег"
		)
		-- разбег, прыжок: над ловушкой — 9 над полом, приземление за ней (ловушка: радиус 2, у музея ×3 — 6)
		for _, step in if X3 then { { 12 }, { 7.5 }, { 0, 9 }, { -7.5 } } else { { 7 }, { 3 }, { 0, 9 }, { -4 } } do
			stand(step[1], step[2])
		end
		check(fb.hp == fb.maxHp, "прыжок над ловушкой засчитан как касание")
		-- бег по полу через ловушку за один такт — касание
		stand(if X3 then 0 else 4)
		check(fb.hp < fb.maxHp, "пробежал по полу через ловушку — не сработала")
		-- телепорт клиента по полу через ловушку (дальше TrackStep, сервер не переносил) — касание
		if X3 then
			stand(7.5)
		end
		table.clear(museum.cooldowns)
		fb.hp = fb.maxHp
		task.wait(GameConfig.Defense.Tick + 0.4) -- последний перенос сервером уже не «за этот такт»
		stand(if X3 then -18 else -11)
		check(fb.hp < fb.maxHp, "телепорт по полу через ловушку не замечен")
	end
)

test(
	"D52: ошибка при уходе хозяина посреди кражи — добыча не зависает у вора, экспонат у владельца",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local userId = A.UserId
		doomNight()
		steal(B, A, 1)
		check(
			ItemRegistry.Get(uid).state == "Stolen" and ItemRegistry.GetCarriedBy(B) == uid,
			"B не унёс экспонат"
		)
		local unload = ItemRegistry.Unload
		local failed = false
		ItemRegistry.Unload = function(...)
			if not failed then
				failed = true
				error("сбой выгрузки (проверка D52)")
			end
			return unload(...)
		end
		local ok = pcall(leave, A)
		ItemRegistry.Unload = unload
		check(ok and failed, "сбой не смоделирован или выход упал")
		check(
			ItemRegistry.Get(uid) == nil,
			"экспонат ушедшего хозяина остался в реестре"
		)
		check(
			ItemRegistry.GetCarriedBy(B) == nil and B:GetAttribute("CarryingItemId") == nil,
			"добыча осталась у вора"
		)
		check(countUid(uid) == 0, "деталь экспоната осталась в мире")
		check(B:WasNotified("Theft.OwnerLeft"), "вору не сообщили")
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "повторный вход не удался")
		local items = DataService.GetData(again).items
		check(items[uid] ~= nil and items[uid].place == "slot", "экспонат пропал у владельца")
		check(DataService.GetData(B).items[uid] == nil, "экспонат и у вора — дубль")
	end
)

test(
	"D52: жертва вышла до подтверждения — её финальное сохранение читается повторно",
	function(A, _B, ctx)
		local victim = TestPlayer.new("Тест_жертва") -- без профиля на сервере: как вышедшая
		ctx.track(victim)
		local id = "D52-проверка"
		local reads, cleared = 0, nil
		local readSaved, clearPending, saveAndWait =
			DataService.ReadSaved, DataService.ClearPending, DataService.SaveAndWait
		DataService.ReadSaved = function(userId: number, ...): (any?, boolean)
			if userId ~= victim.UserId then
				return readSaved(userId, ...)
			end
			reads += 1
			if reads < 3 then
				return nil, false -- финальная запись (конец сессии) ещё не дошла
			end
			return { transfersOut = { [id] = true } }, true
		end
		DataService.ClearPending = function(player: any, uid: string, transferId: string)
			if uid ~= "uid-D52" then
				return clearPending(player, uid, transferId)
			end
			cleared = uid .. "/" .. transferId
		end
		DataService.SaveAndWait = function(player: any, ...): boolean
			if player ~= victim and player ~= A then
				return saveAndWait(player, ...)
			end
			return false
		end
		local ok, err = pcall(TheftService.Handlers.Confirm, victim, A, "uid-D52", id)
		DataService.ReadSaved, DataService.ClearPending, DataService.SaveAndWait = readSaved, clearPending, saveAndWait
		check(ok, tostring(err))
		check(reads >= 3, "финальное сохранение прочитано раз: " .. reads)
		check(
			cleared == "uid-D52/" .. id,
			"передача не подтверждена после повторного чтения"
		)
	end
)

test(
	"D52: ошибка шага выхода не держит профиль и участок; повторный вход — всё на месте",
	function(A, _B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local stored = toInventory(ctx, A)
		local userId = A.UserId
		local original = TheftService.OnPlayerLeaving
		TheftService.OnPlayerLeaving = function()
			error("сбой шага выхода (проверка D52)")
		end
		local ok = pcall(leave, A)
		TheftService.OnPlayerLeaving = original
		check(ok, "выход упал целиком")
		check(DataService.GetData(A) == nil, "сессия профиля не закрыта")
		check(PlotService.GetPlotOf(A) == nil, "участок остался за ушедшим")
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "повторный вход не удался")
		local items = DataService.GetData(again).items
		check(
			items[uid] ~= nil and items[uid].place == "slot",
			"экспонат пропал после сбоя выхода"
		)
		check(
			items[stored] ~= nil and items[stored].place == "storage",
			"предмет из инвентаря пропал"
		)
		local count = 0
		for _ in items do
			count += 1
		end
		check(
			count == 2,
			"после повторного входа предметов "
				.. count
				.. " (дубль или потеря)"
		)
	end
)

test(
	"D52: сессию перехватили до или во время загрузки — профиль не отдаётся, игрок кикнут",
	function(_A, _B, ctx)
		local store = ProfileStore.New(GameConfig.Data.StoreName, ProfileTemplate).Mock
		-- перехват до конца загрузки
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		local first = store:StartSessionAsync(GameConfig.Data.KeyPrefix .. C.UserId)
		check(first ~= nil, "сессия не открылась")
		first:EndSession()
		check(
			not DataService.Handlers.FinishLoad(C, first),
			"неактивный профиль отдан игроку"
		)
		check(DataService.GetData(C) == nil, "у игрока есть данные без сессии")
		check(C.kicked ~= nil, "игрока с перехваченной сессией не кикнули")
		-- перехват посреди загрузки, пока ждём журнал передач
		local D = TestPlayer.new("Тест_D")
		ctx.track(D)
		local second = store:StartSessionAsync(GameConfig.Data.KeyPrefix .. D.UserId)
		check(second ~= nil, "вторая сессия не открылась")
		local resolve = DataService.ResolveTransfers
		DataService.ResolveTransfers = function()
			second:EndSession()
			return nil
		end
		local loaded = DataService.Handlers.FinishLoad(D, second)
		DataService.ResolveTransfers = resolve
		check(not loaded, "профиль, потерянный во время загрузки, отдан")
		check(DataService.GetData(D) == nil, "у игрока данные без сессии")
		check(D.kicked ~= nil, "игрока без профиля не кикнули")
	end
)

test(
	"D52: запросы записи профиля — не чаще MinSaveInterval (лимит DataStore)",
	function(A)
		local profile = DataService.Handlers.Profile(A)
		check(profile ~= nil, "нет профиля")
		local calls = {}
		local save = profile.Save
		profile.Save = function(self, ...)
			table.insert(calls, os.clock())
			return save(self, ...)
		end
		local interval = GameConfig.Data.MinSaveInterval
		DataService.RequestSave(A) -- внеочередное сохранение тоже не чаще интервала (D52)
		local ok = DataService.SaveAndWait(A, interval * 2 + 1, function()
			return false -- подтверждение не приходит: запросы повторяются
		end)
		DataService.RequestSave(A)
		task.wait(0.2)
		profile.Save = nil -- снова метод профиля
		check(not ok, "подтверждение пришло само")
		check(#calls >= 2, "повторных запросов нет: " .. #calls)
		for i = 2, #calls do
			check(
				calls[i] - calls[i - 1] >= interval - 0.05,
				("запросы чаще %d с: %.2f"):format(interval, calls[i] - calls[i - 1])
			)
		end
	end
)

-- D53: время доставки, ждущие передачи, выход во время записи журнала ─────────────────────────────────────

-- Сколько получит вор, если хозяин выйдет, пока он несёт монстра uid (D126 п. 9): половина цены продажи.
local function halfPrice(uid: string): number
	local entry = ItemRegistry.Get(uid) :: any
	return math.floor(ThrowRules.SellPrice(IncomeService.Of(entry.itemId, entry.rarity, entry.zone)) / 2 + 0.5)
end

-- Переноску «отодвинуть» в прошлое: как будто вор нёс добычу ещё seconds секунд.
local function carriedFor(thief: any, seconds: number)
	local carried = TheftService.Handlers.Carries[thief.UserId]
	check(carried ~= nil, "переноска не отмечена при снятии")
	carried.at -= seconds
end

-- Сколько раз uid встречается: в профилях игроков players (данные в памяти) и деталях мира.
local function owners(uid: string, players: { any }): number
	local count = 0
	for _, player in players do
		local data = DataService.GetData(player)
		if data and data.items[uid] ~= nil then
			count += 1
		end
	end
	return count
end

-- Есть ли запись id в журнале вора.
local function journaled(thief: any, id: string): boolean
	for _, entry in DataService.JournalRead(thief.UserId) or {} do
		if type(entry) == "table" and entry.id == id then
			return true
		end
	end
	return false
end

-- Условие выполнилось за seconds секунд (проверяется, пока не выполнится; после успеха — не вызывается).
local function eventually(seconds: number, condition: () -> boolean): boolean
	local started = os.clock()
	repeat
		if condition() then
			return true
		end
		task.wait(0.2)
	until os.clock() - started >= seconds
	return condition()
end

-- Незавершённая передача вручную: запись журнала вора; withRecord — у вора уже запись с pending и метка получения.
local function pendingTransfer(thief: any, victim: any, uid: string, itemId: string, id: string, withRecord: boolean)
	local record = {
		id = itemId,
		mods = {},
		place = "storage",
		rot = 0,
		acquiredAt = os.time(),
		source = "raid",
		from = victim.UserId,
	}
	check(
		DataService.JournalUpdate(thief.UserId, function(list)
			table.insert(list, { id = id, uid = uid, from = victim.UserId, record = record, at = os.time() })
			return list
		end),
		"журнал не записан"
	)
	if withRecord then
		local copy = table.clone(record)
		copy.pending = id
		local data = DataService.GetData(thief)
		data.items[uid] = copy
		data.transfersIn[id] = { uid = uid, at = os.time() }
	end
end

-- Жертва отдала экспонат по передаче id и сохранилась с меткой ухода (как после шага 2 и сохранения).
local function victimGave(victim: any, uid: string, id: string)
	local entry = ItemRegistry.Get(uid)
	local part = entry and entry.part
	ItemRegistry.Unload(uid)
	if part then
		part:Destroy()
	end
	local data = DataService.GetData(victim)
	data.items[uid] = nil
	data.transfersOut[id] = { uid = uid, at = os.time() }
	check(
		DataService.SaveAndWait(victim, 15, function(saved)
			return type(saved.transfersOut) == "table" and saved.transfersOut[id] ~= nil
		end),
		"жертва не сохранилась с меткой"
	)
end

test(
	"D53: время доставки — честная (и с лагом) не записана, телепорт записан и не заблокирован, перенос сервером засчитан",
	function(A, B, ctx)
		local first = displayOwn(ctx, A, 1)
		local second = displayOwn(ctx, A, 2)
		local third = displayOwn(ctx, A, 3)
		local plotB = plotOf(B)
		local function suspicious(): number
			return B:GetAttribute("SuspiciousDeliveries") or 0
		end
		-- честная: шёл по прямой на своей скорости, но события пришли на 1 с «раньше» (лаг)
		doomNight()
		steal(B, A, 1)
		local lifted = TheftService.Handlers.Carries[B.UserId]
		local offset = plotB.chest.Position - lifted.from
		local distance = Vector3.new(offset.X, 0, offset.Z).Magnitude
		check(
			distance > 30 and lifted.speed > 0,
			("путь %.1f, скорость %.1f"):format(distance, lifted.speed)
		)
		carriedFor(B, distance / lifted.speed - 1)
		deliverHome(B)
		check(ItemRegistry.Get(first).state == "Stored", "честная доставка не прошла")
		check(suspicious() == 0, "честная доставка записана как подозрительная")
		-- телепорт к сундуку сразу после кражи: записана, но сдача прошла (только лог, D53)
		doomNight()
		steal(B, A, 2)
		deliverHome(B)
		local entry = ItemRegistry.Get(second)
		check(
			entry.state == "Stored" and entry.owner == B.UserId,
			"подозрительная доставка заблокирована"
		)
		check(suspicious() == 1, "телепорт к сундуку не записан")
		-- перенос сервером к сундуку — не подозрительно
		doomNight()
		steal(B, A, 3)
		MoveGuard.Teleport(B, CFrame.new(plotB.chest.Position + Vector3.new(0, 0, -4)))
		InventoryService.Handlers.StoreCarried(B, plotB)
		check(
			ItemRegistry.Get(third).state == "Stored",
			"доставка после переноса сервером не прошла"
		)
		check(
			suspicious() == 1,
			"перенос сервером засчитан как подозрительная доставка"
		)
		check(
			owners(first, { A, B }) == 1 and owners(second, { A, B }) == 1 and owners(third, { A, B }) == 1,
			"дубли"
		)
	end
)

test(
	"D53: передача ждёт жертву после перезахода вора — решается во время сессии, без дублей и потерь",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		doomNight()
		local cfgT = GameConfig.Theft
		local confirmSeconds, retry = cfgT.ConfirmSeconds, cfgT.ResolveRetrySeconds
		local saveAndWait = DataService.SaveAndWait
		local profileA = DataService.Handlers.Profile(A)
		-- сбой DataStore у жертвы: её сохранения не проходят, подтверждение передачи сдаётся быстро
		profileA.Save = function() end
		DataService.SaveAndWait = function(player: any, ...): boolean
			if player == A then
				task.wait(0.1)
				return false
			end
			return saveAndWait(player, ...)
		end
		cfgT.ConfirmSeconds = 0.5
		cfgT.ResolveRetrySeconds = 0.3
		local ok, err = pcall(function()
			steal(B, A, 1)
			deliverHome(B)
			check(ItemRegistry.Get(uid).state == "Stored", "сдача не прошла")
			task.wait(1)
			local id = DataService.GetData(B).items[uid].pending
			check(type(id) == "string", "у вора нет pending")
			local userId = B.UserId
			leave(B)
			local again = TestPlayer.new("Тест_B_снова")
			again.UserId = userId
			ctx.track(again)
			check(join(again), "повторный вход вора не удался")
			local record = DataService.GetData(again).items[uid]
			check(record and record.pending == id, "после входа передача не ждёт жертву")
			check(ItemRegistry.Get(uid) == nil, "ждущая передача попала в реестр")
			task.wait(1)
			check(
				DataService.GetData(again).items[uid].pending == id,
				"без метки жертвы передача решилась"
			)
			-- жертва сохранилась с меткой: следующая перепроверка решает «оставить»
			profileA.Save = nil
			DataService.SaveAndWait = saveAndWait
			check(
				DataService.SaveAndWait(A, 15, function(saved)
					return type(saved.transfersOut) == "table" and saved.transfersOut[id] ~= nil
				end),
				"жертва не сохранилась с меткой"
			)
			check(
				eventually(3, function()
					local now = DataService.GetData(again).items[uid]
					return now ~= nil and now.pending == nil
				end),
				"передача не решилась во время сессии"
			)
			local entry = ItemRegistry.Get(uid)
			check(
				entry and entry.state == "Stored" and entry.owner == again.UserId,
				"решённое не в инвентаре вора"
			)
			check(owners(uid, { A, again }) == 1 and countUid(uid) == 0, "дубль после решения")
			check(
				eventually(20, function()
					return not journaled(again, id)
				end),
				"запись журнала не удалена после подтверждения"
			)
		end)
		profileA.Save = nil
		DataService.SaveAndWait = saveAndWait
		cfgT.ConfirmSeconds, cfgT.ResolveRetrySeconds = confirmSeconds, retry
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D53: ждущая передача — окно проверок закончилось: ничего не выдано и не убрано, решается при следующем входе",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local itemId = ItemRegistry.Get(uid).itemId
		local id = "D53-окно"
		pendingTransfer(B, A, uid, itemId, id, true)
		local cfgT = GameConfig.Theft
		local retry, window = cfgT.ResolveRetrySeconds, cfgT.ResolveWindow
		cfgT.ResolveRetrySeconds, cfgT.ResolveWindow = 0.2, 1
		local ok, err = pcall(function()
			local userId = B.UserId
			leave(B)
			local again = TestPlayer.new("Тест_B_снова")
			again.UserId = userId
			ctx.track(again)
			check(join(again), "вход вора не удался")
			task.wait(1.6) -- окно закончилось, жертва метку не сохраняла
			local record = DataService.GetData(again).items[uid]
			check(
				record and record.pending == id,
				"без подтверждения предмет выдан или убран"
			)
			check(
				journaled(again, id),
				"запись журнала пропала — при входе не восстановить"
			)
			check(
				DataService.GetData(A).items[uid] ~= nil and ItemRegistry.Get(uid).state == "Displayed",
				"у жертвы пропал"
			)
			-- жертва отдала и сохранилась уже после окна: частых проверок больше нет — до входа передача ждёт
			victimGave(A, uid, id)
			task.wait(cfgT.ResolveRetrySeconds * 3)
			check(
				DataService.GetData(again).items[uid].pending == id,
				"после окна перепроверки продолжились"
			)
			check(journaled(again, id), "запись журнала пропала после окна")
			-- вор снова входит — решение при входе
			leave(again)
			local third = TestPlayer.new("Тест_B_третий")
			third.UserId = userId
			ctx.track(third)
			check(join(third), "третий вход вора не удался")
			local now = DataService.GetData(third).items[uid]
			check(
				now and now.pending == nil,
				"при следующем входе передача не решилась"
			)
			check(
				ItemRegistry.Get(uid) and ItemRegistry.Get(uid).owner == third.UserId,
				"не в реестре у вора"
			)
			check(owners(uid, { A, third }) == 1, "дубль")
		end)
		cfgT.ResolveRetrySeconds, cfgT.ResolveWindow = retry, window
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D53: перепроверка во время сессии — выдать (метка у жертвы) и убрать (жертва вышла без метки), без дублей",
	function(A, B, ctx)
		-- выдать: жертва сохранила уход, у вора записи ещё нет (сервер упал до его сохранения)
		local given = displayOwn(ctx, A, 1)
		local itemId = ItemRegistry.Get(given).itemId
		victimGave(A, given, "D53-выдать")
		pendingTransfer(B, A, given, itemId, "D53-выдать", false)
		local left = TheftService.Handlers.ResolveWaitingOnce(B, { "D53-выдать" })
		check(#left == 0, "выдача не решилась")
		local record = DataService.GetData(B).items[given]
		check(
			record and record.pending == nil and DataService.GetData(B).transfersIn["D53-выдать"],
			"вор не получил"
		)
		check(
			ItemRegistry.Get(given) and ItemRegistry.Get(given).owner == B.UserId,
			"выданное не в реестре вора"
		)
		check(owners(given, { A, B }) == 1 and countUid(given) == 0, "дубль после выдачи")
		-- убрать: у вора запись с pending, жертва без метки — пока она в игре, ждать; вышла без метки — кража не состоялась
		local kept = displayOwn(ctx, A, 2)
		pendingTransfer(B, A, kept, ItemRegistry.Get(kept).itemId, "D53-убрать", true)
		left = TheftService.Handlers.ResolveWaitingOnce(B, { "D53-убрать" })
		check(
			#left == 1 and DataService.GetData(B).items[kept].pending == "D53-убрать",
			"живая жертва без метки — решено"
		)
		local userIdA = A.UserId
		leave(A)
		check(
			eventually(5, function()
				left = TheftService.Handlers.ResolveWaitingOnce(B, { "D53-убрать" })
				return #left == 0
			end),
			"после выхода жертвы без метки передача не решилась"
		)
		check(
			DataService.GetData(B).items[kept] == nil,
			"у вора осталось то, что жертва не отдала — дубль"
		)
		check(
			eventually(30, function()
				return not journaled(B, "D53-убрать") and not journaled(B, "D53-выдать")
			end),
			"записи журнала не удалены"
		)
		local againA = TestPlayer.new("Тест_A_снова")
		againA.UserId = userIdA
		ctx.track(againA)
		check(join(againA), "вход жертвы не удался")
		local items = DataService.GetData(againA).items
		check(
			items[kept] and items[kept].place == "slot",
			"у жертвы пропал неотданный экспонат"
		)
		check(items[given] == nil, "отданный вернулся жертве — дубль")
		check(countUid(kept) == 1, "деталей неотданного: " .. countUid(kept))
	end
)

test(
	"D53, D126: выход жертвы (и возврат) или вора во время записи журнала — монстр один, у жертвы; вору — половина цены, если вышла она",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local other = displayOwn(ctx, A, 2)
		local userIdA, userIdB = A.UserId, B.UserId
		local journalUpdate = DataService.JournalUpdate
		-- жертва выходит и сразу возвращается, пока пишется журнал
		doomNight()
		steal(B, A, 1)
		local hit, gone, back = false, false, false
		local half = halfPrice(uid)
		local againA = TestPlayer.new("Тест_A_снова")
		againA.UserId = userIdA
		ctx.track(againA)
		DataService.JournalUpdate = function(...)
			local result = journalUpdate(...)
			if not hit then
				hit = true
				leave(A)
				gone = ItemRegistry.Get(uid) == nil and countUid(uid) == 0
				back = join(againA)
			end
			return result
		end
		local ok, err = pcall(deliverHome, B)
		DataService.JournalUpdate = journalUpdate
		check(ok and hit, "сбой не смоделирован: " .. tostring(err))
		check(gone, "экспонат ушедшей жертвы остался на сервере")
		check(back, "вход жертвы не удался")
		check(
			DataService.GetData(B).items[uid] == nil,
			"вор получил экспонат ушедшей жертвы"
		)
		check(#(DataService.JournalRead(userIdB) or {}) == 0, "запись журнала осталась")
		check(
			DataService.GetData(B).coins == half and B:GetAttribute("Coins") == half,
			("вору %d монет, а не %d"):format(DataService.GetData(B).coins, half)
		)
		check(DataService.GetData(againA).items[uid].place == "slot", "у жертвы пропал экспонат")
		check(
			ItemRegistry.Get(uid).state == "Displayed",
			"экспонат вернувшейся жертвы не на постаменте"
		)
		check(countUid(uid) == 1, "деталей экспоната: " .. countUid(uid))
		-- вор выходит, пока пишется журнал
		doomNight()
		rested(B)
		steal(B, againA, 2)
		hit = false
		DataService.JournalUpdate = function(...)
			local result = journalUpdate(...)
			if not hit then
				hit = true
				leave(B)
			end
			return result
		end
		ok, err = pcall(deliverHome, B)
		DataService.JournalUpdate = journalUpdate
		check(ok and hit, "сбой не смоделирован: " .. tostring(err))
		local entry = ItemRegistry.Get(other)
		check(
			entry and entry.state == "Displayed" and entry.slot == 2 and countUid(other) == 1,
			"экспонат не вернулся"
		)
		check(DataService.GetData(againA).items[other].place == "slot", "у жертвы пропала запись")
		check(#(DataService.JournalRead(userIdB) or {}) == 0, "запись журнала вора осталась")
		local againB = TestPlayer.new("Тест_B_снова")
		againB.UserId = userIdB
		ctx.track(againB)
		check(join(againB), "вход вора не удался")
		check(DataService.GetData(againB).items[other] == nil, "вор получил экспонат — дубль")
		check(DataService.GetData(againB).coins == half, "вору заплатили, хотя вышел он сам")
	end
)

test(
	"D126: хозяин и вор вышли в любой миг кражи, в любом порядке — после входа монстр один: до сдачи у хозяина, после — у вора; хозяин раньше вора с ношей — вору половина цены, один раз",
	function(A, B, ctx)
		local function again(player: any): any
			local back = TestPlayer.new(player.Name)
			back.UserId = player.UserId
			ctx.track(back)
			check(join(back), player.Name .. ": повторный вход не удался")
			return back
		end
		local uid: string? = nil
		local coins = 0 -- сколько должно быть у вора
		for _, stage in { "снимает", "несёт", "пишется журнал", "сдал" } do
			for _, order in { "сначала хозяин", "сначала вор" } do
				local when = stage .. ", " .. order
				local shown = uid or displayOwn(ctx, A, 1)
				local function bothLeave()
					leave(if order == "сначала хозяин" then A else B)
					leave(if order == "сначала хозяин" then B else A)
				end
				doomNight()
				local event = GameTime.DoomEventId(GameTime.Now())
				local half = halfPrice(shown)
				if stage == "снимает" then
					near(B, plotOf(A).showcases[1])
					TheftService.Handlers.Begin(B, plotOf(A), 1)
					check(ItemRegistry.Get(shown).state == "Lifting", when .. ": кража не началась")
				else
					steal(B, A, 1)
					check(ItemRegistry.Get(shown).state == "Stolen", when .. ": не украден")
				end
				if stage == "пишется журнал" then
					local update, left = DataService.JournalUpdate, false
					DataService.JournalUpdate = function(...)
						local result = update(...)
						if not left then
							left = true
							bothLeave()
						end
						return result
					end
					local ok, err = pcall(deliverHome, B)
					DataService.JournalUpdate = update
					check(ok and left, when .. ": выход не смоделирован: " .. tostring(err))
				else
					if stage == "сдал" then
						deliverHome(B)
						check(ItemRegistry.Get(shown).owner == B.UserId, when .. ": сдача не прошла")
					end
					bothLeave()
				end
				check(
					ItemRegistry.Get(shown) == nil and countUid(shown) == 0,
					when .. ": на сервере остался монстр вышедших"
				)
				local paid = order == "сначала хозяин"
					and (stage == "несёт" or stage == "пишется журнал")
				check(
					B:WasNotified(Loc.Msg("Theft.OwnerLeft", NumberFormat.Short(half))) == paid,
					when .. ": строка вору — " .. table.concat(B:Notices(), "; ")
				)
				coins += if paid then half else 0
				TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
				A, B = again(A), again(B)
				local keeper = if stage == "сдал" then B else A
				check(
					eventually(GameConfig.Theft.ResolveRetrySeconds + 5, function()
						local record = DataService.GetData(keeper).items[shown]
						return record ~= nil and record.pending == nil and owners(shown, { A, B }) == 1
					end),
					when .. ": монстр не один или не у того"
				)
				local entry = ItemRegistry.Get(shown)
				check(
					entry and entry.owner == keeper.UserId and countUid(shown) == (if stage == "сдал" then 0 else 1),
					when .. ": не в музее хозяина или не в инвентаре вора"
				)
				check(
					DataService.GetData(B).coins == coins and DataService.GetData(A).coins == 0,
					("%s: у вора %d монет, а не %d"):format(when, DataService.GetData(B).coins, coins)
				)
				check(
					(DataService.GetStat(B, "theftEvent") == event) == (paid or stage == "сдал"),
					when .. ": его кража на ночь"
				)
				check(
					(DataService.GetStat(A, "lossEvent") == event) == (stage == "сдал"),
					when .. ": потеря хозяина"
				)
				uid = if stage == "сдал" then nil else shown
			end
		end
	end
)

-- PvP Судной ночи (D37, D46, D124) ────────────────────────────────────────────────────────────────────────────

-- B стоит в point, A — в 3 стадах позади по +Z и смотрит на него (−Z).
local function face(A: any, B: any, point: Vector3)
	B:MoveTo(point)
	A:MoveTo(point + Vector3.new(0, 0, 3))
	MoveGuard.Mark(A)
	MoveGuard.Mark(B)
	task.wait(0.2)
end

-- Перед музеем участка: здесь хозяин бьёт как все (×1.5 — только в своём музее).
local function street(owner: any): Vector3
	return plotOf(owner).floorOrigin * Vector3.new(0, 3, -40)
end

-- Драка до нокаута: сколько HP снял каждый удар A. Перезарядка снята — её проверяет «PvP: равные…».
local function blows(A: any, B: any): { number }
	PvpService.Handlers.Recover(A)
	PvpService.Handlers.Recover(B)
	PvpService.Unprotect(B) -- встал после прошлой драки — ещё под защитой (D126)
	local fa, fb = PvpService.Handlers.Fighter(A), PvpService.Handlers.Fighter(B)
	local list = {}
	while not B:GetAttribute("Knocked") and #list < 10 do
		local before = fb.hp
		fa.lastAttack = -math.huge
		settle() -- ограничитель частоты
		PvpService.Handlers.Attack(A)
		table.insert(list, before - fb.hp)
	end
	return list
end

-- Защита музея сняла с бойца f ровно долю share его наибольшего HP; before — сколько было.
local function tookShare(f: any, before: number, share: number): boolean
	return math.abs(before - f.hp - f.maxHp * share) < 1e-6
end

test(
	"PvP: равные — 5 ударов по 20 HP, перезарядка, нокаут 8 с, лежачего не добить, добыча вора — владельцу",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		doomNight()
		steal(B, A, 1)
		check(ItemRegistry.Get(uid).state == "Stolen", "B не унёс экспонат")
		face(A, B, street(A))
		local fb = PvpService.Handlers.Fighter(B)
		check(fb.hp == 100 and fb.maxHp == 100, "HP не 100: " .. tostring(fb.maxHp))
		local hits = 0
		local function hit() -- удар A: снял ли он ровно 20 HP и узнали ли об этом клиенты
			PvpService.Handlers.Attack(A)
			hits += 1
			local left = 100 - 20 * hits
			check(
				math.abs(fb.hp - left) < 1e-6,
				("после удара %d HP %.2f, а не %d"):format(hits, fb.hp, left)
			)
			check(
				B:GetAttribute("PvpHP") == fb.hp and B:GetAttribute("PvpMaxHP") == 100,
				"атрибуты HP цели не обновились"
			)
		end
		hit()
		for _, viewer in { A, B } do -- по этому событию клиент показывает полоски HP
			local shown = lastSent(viewer, Remotes.Names.PvpEffect)
			check(
				shown
					and shown.kind == "Hit"
					and shown.attacker == A.UserId
					and shown.target == B.UserId
					and math.abs(shown.damage - 20) < 1e-6,
				viewer.Name .. ": нет события об ударе"
			)
		end
		PvpService.Handlers.Attack(A)
		check(math.abs(fb.hp - 80) < 1e-6, "второй удар без перезарядки прошёл")
		for _ = 2, 5 do
			check(B:GetAttribute("Knocked") == nil, ("нокаут уже после удара %d"):format(hits))
			task.wait(Battle.Player.AttackInterval + 0.05)
			hit()
		end
		check(B:GetAttribute("Knocked") == true, "после пятого удара нокаута нет")
		local back = ItemRegistry.Get(uid)
		check(
			back.state == "Displayed" and back.slot == 1 and back.owner == A.UserId,
			"добыча не вернулась владельцу"
		)
		check(ItemRegistry.GetCarriedBy(B) == nil, "добыча осталась у B")
		local untilAt = fb.knockedUntil
		check(math.abs(untilAt - os.clock() - 8) < 1, "лежит не 8 с")
		task.wait(Battle.Player.AttackInterval + 0.05)
		PvpService.Handlers.Attack(A)
		check(fb.hp == 0 and fb.knockedUntil == untilAt, "лежачего добили")
		rested(B)
		steal(B, A, 1, 0.1)
		check(ItemRegistry.Get(uid).state == "Displayed", "оглушённый начал кражу")
		PvpService.Handlers.Recover(B)
		check(B:GetAttribute("Knocked") == nil and fb.hp == fb.maxHp, "не встал с полным HP")
	end
)

-- D124: числа вписаны нарочно — тест сверяет игру с решением, а не с конфигом. Последний удар снимает остаток.
test(
	"PvP: сильный — 4 удара, слабый — 7, без разброса; хозяин в своём музее сильнее — 4, 3 и 5, вор там же — нет",
	function(A, B)
		doomNight()
		PvpService.Handlers.Reset()
		local TOP = GameConfig.Progression.ZoneStrength[#GameConfig.Zones + 1] -- сила на конце карты
		local function fight(name: string, by: any, to: any, power: { number }, hits: number, damage: number)
			DataService.GetData(by).strength, DataService.GetData(to).strength = power[1], power[2]
			local list = blows(by, to)
			check(#list == hits, ("%s: ударов до нокаута %d, а не %d"):format(name, #list, hits))
			for i = 1, hits - 1 do
				check(
					math.abs(list[i] - damage) < 1e-6,
					("%s: удар %d снял %.2f HP, а не %.1f"):format(name, i, list[i], damage)
				)
			end
		end
		face(A, B, street(A))
		fight("сильный", A, B, { TOP, 0 }, 4, 30)
		fight("слабый", A, B, { 0, TOP }, 7, 15)
		local yard = plotOf(A).floorOrigin * SPOT.Yard
		face(A, B, yard)
		fight("хозяин равному", A, B, { TOP, TOP }, 4, 30)
		fight("сильный хозяин", A, B, { TOP, 0 }, 3, 45)
		fight("слабый хозяин", A, B, { 0, TOP }, 5, 22.5)
		face(B, A, yard)
		fight("вор равному хозяину в его музее", B, A, { TOP, TOP }, 5, 20)
	end
)

test(
	"D126 защита после нокаута: 3 с не бьют, ловушка, капкан, лазер и робот не видят; взмах в пустоту её не снимает, попадание, кража и взлом — снимают",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		DataService.GetData(A).museumLevel = 5 -- пять устройств
		TimeService.SkipTo("Preparation", -5)
		local spots: { [string]: any } =
			{ Trap = SPOT.Trap, Snare = SPOT.TrapRight, Robot = SPOT.Robot, Laser = "Entrance", Door = "Entrance" }
		local museum = DefenseService.Handlers.Museum(A.UserId)
		for kind, spot in spots do
			DefenseRules.Add(DataService.Defense(A).owned, kind, 5, 1)
			settle()
			DefenseService.Handlers.Action(A, "Install", kind, spot)
			check(museum.installed[kind], kind .. " не встал: " .. table.concat(A:Notices(), "; "))
		end
		museum.hacked = true -- дверь открыта: до взлома в конце теста её как нет
		doomNight()
		PvpService.Handlers.Reset()
		local plotA = plotOf(A)
		local origin, robot = plotA.floorOrigin, museum.installed.Robot
		local fa, fb = PvpService.Handlers.Fighter(A), PvpService.Handlers.Fighter(B)
		-- B стоит у каждого устройства по такту (без ожидания: такт сервера не вклинится) — видят ли его все
		local function devices(seen: boolean, when: string)
			for kind, spot in
				{
					Trap = SPOT.Trap + V3(0, 3, 0),
					Snare = SPOT.TrapRight + V3(0, 3, 0),
					Robot = SPOT.Robot + V3(0, 3, -3.5),
					Laser = V3(0, 3, GameConfig.Defense.Lasers.Entrance.z),
				}
			do
				B:MoveTo(origin * spot)
				table.clear(museum.last)
				table.clear(museum.cooldowns)
				robot.lastAttack = if kind == "Robot" then nil else math.huge
				fb.hp = fb.maxHp
				A:ClearSent()
				DefenseService.Handlers.Tick()
				local touched = fb.hp < fb.maxHp
					or B:GetAttribute("Snared") == true
					or B:GetAttribute("SlowUntil") ~= nil
					or #A:Notices() > 0
				check(touched == seen, ("%s: %s — задело: %s"):format(when, kind, tostring(touched)))
				PvpService.Handlers.Recover(B) -- снять капкан
				B:SetAttribute("SlowUntil", nil)
			end
			B:MoveTo(street(A))
			robot.lastAttack = math.huge
		end

		PvpService.DamagePlayer(B, 1, B.Character.PrimaryPart.Position)
		check(
			B:GetAttribute("Knocked") == true and not PvpService.IsProtected(B),
			"не в нокауте или под защитой"
		)
		PvpService.Handlers.Recover(B)
		local risen = os.clock()
		check(PvpService.IsProtected(B), "встал без защиты")
		face(A, B, street(A))
		PvpService.Handlers.Attack(A)
		check(fb.hp == fb.maxHp, "защищённого ударили")
		devices(false, "под защитой")
		A:MoveTo(street(A) + V3(0, 0, 200)) -- рядом никого: взмах в пустоту
		settle()
		PvpService.Handlers.Attack(B)
		check(fb.lastAttack > risen and PvpService.IsProtected(B), "взмах в пустоту снял защиту")
		task.wait(math.max(risen + 3.05 - os.clock(), 0))
		check(not PvpService.IsProtected(B), "защита дольше 3 с")
		devices(true, "защита кончилась")

		-- гость (D126 п. 8) — без срока: не бьют и не грабят, пока сам не нападёт
		local RaidService = require(Server.Services.RaidService)
		local event = GameTime.DoomEventId(GameTime.Now())
		local function robbable(): boolean
			return RaidService.Block(B, event) ~= "Guest"
		end
		local function guarded()
			local stats = DataService.GetData(B).stats
			stats.nightSeen, stats.leftAt = nil, nil
			PvpService.OnPlayerLoaded(B)
			PvpService.Protect(B, 0) -- короткая защита длинную не урезает
			check(PvpService.IsProtected(B) and not robbable(), "гость без защиты")
			fb.lastAttack = -math.huge
			settle()
		end
		guarded()
		face(B, A, street(A))
		PvpService.Handlers.Attack(B)
		check(
			fa.hp < fa.maxHp and not PvpService.IsProtected(B) and robbable(),
			"ударил игрока, а защита осталась"
		)
		A:MoveTo(street(A) + V3(0, 0, 200))
		guarded()
		B.Character.PrimaryPart.CFrame =
			CFrame.lookAt(origin * (SPOT.Robot + V3(0, 3, -3.5)), origin * (SPOT.Robot + V3(0, 3, 0)))
		local hits = robot.hp
		PvpService.Handlers.Attack(B)
		check(
			robot.hp == hits - 1 and not PvpService.IsProtected(B) and robbable(),
			"ударил робота, а защита осталась"
		)
		guarded()
		near(B, plotA.showcases[1])
		TheftService.Handlers.Begin(B, plotA, 1)
		check(
			ItemRegistry.Get(uid).state == "Lifting" and not PvpService.IsProtected(B) and robbable(),
			"начал кражу, а защита осталась: " .. table.concat(B:Notices(), "; ")
		)
		TheftService.Handlers.Cancel(B)
		guarded()
		museum.hacked = false
		DataService.Defense(B).hacks.L5 = 1
		B:MoveTo(origin * V3(0, 3, -4)) -- на крыльце у ворот
		DefenseService.Handlers.HackBegin(B, A, plotA)
		check(
			museum.hackBegan[B] and not PvpService.IsProtected(B) and robbable(),
			"начал взлом, а защита осталась"
		)
	end
)

test(
	"D126 гость: вошёл в Судную ночь или меньше чем за 60 с до неё; застал эту ночь или вернулся раньше 10 минут — нет; перезаход защиты не даёт",
	function(A, _B, ctx)
		local RaidService = require(Server.Services.RaidService)
		local function isGuest(player: any): boolean
			local guest = RaidService.IsGuest(player, TimeService.Current().cycle)
			check(
				PvpService.IsProtected(player) == guest,
				"бить гостя можно, а грабить нельзя — или наоборот"
			)
			return guest
		end
		local data = DataService.GetData(A)
		for _, case in
			{
				{ name = "за 61 с до ночи", before = 61, guest = false },
				{ name = "за 59 с до ночи", before = 59, guest = true },
				{ name = "в Судную ночь", before = -5, guest = true },
				{ name = "вернулся через 9 минут", before = -5, left = 540, guest = false },
				{ name = "вернулся через 10 минут", before = -5, left = 600, guest = true },
			}
		do
			TimeService.SkipTo("DoomNight", case.before)
			check(
				data.stats.nightSeen == TimeService.Current().cycle,
				case.name .. ": номер ночи не записан тому, кто на сервере"
			)
			PvpService.Protect(A)
			PvpService.Unprotect(A)
			data.stats.nightSeen = nil
			data.stats.leftAt = if case.left then os.time() - case.left else nil
			PvpService.OnPlayerLoaded(A)
			check(isGuest(A) == case.guest, case.name .. ": гость — " .. tostring(not case.guest))
			check(
				data.stats.nightSeen == TimeService.Current().cycle,
				case.name .. ": номер ночи не записан"
			)
		end

		-- настоящие вход и выход: новый игрок — гость, перезашёл — уже нет; выход из профиля виден по leftAt
		local C = TestPlayer.new("Тест_гость")
		ctx.track(C)
		check(join(C), "гость не вошёл")
		check(isGuest(C), "вошёл в Судную ночь, а не гость")
		local userId, profile = C.UserId, DataService.GetData(C)
		leave(C)
		check(math.abs(os.time() - profile.stats.leftAt) <= 2, "время выхода не записано")
		C = TestPlayer.new("Тест_гость_снова")
		C.UserId = userId
		ctx.track(C)
		check(join(C), "гость не вошёл снова")
		check(not isGuest(C), "перезашёл в ту же ночь — снова гость")
		-- в следующую ночь — тоже: вышел меньше 10 минут назад
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		leave(C)
		TimeService.SkipTo("DoomNight", 30)
		C = TestPlayer.new("Тест_гость_в_третий_раз")
		C.UserId = userId
		ctx.track(C)
		check(join(C), "гость не вошёл в третий раз")
		check(not isGuest(C), "вернулся раньше 10 минут, а гость")
		-- профиль закрыл сам ProfileStore (остановка сервера): время выхода тоже записано
		profile = DataService.GetData(C)
		profile.stats.leftAt = nil
		DataService.Handlers.Profile(C):EndSession()
		check(
			profile.stats.leftAt ~= nil,
			"остановка сервера: время выхода не записано"
		)
		leave(C) -- профиль закрыт не выходом: участок сам не освободится
	end
)

test(
	"D126 гость: не ограбить и не ударить, монстр на месте; ударил сам — бьют и грабят, перезаход не вернёт; утром — как все",
	function(A, B, ctx)
		local RaidService = require(Server.Services.RaidService)
		local uid = displayOwn(ctx, A, 1)
		local stats = DataService.GetData(A).stats
		local line = "This player just joined — try another museum"
		local fa = PvpService.Handlers.Fighter(A)
		-- B пробует обокрасть и ударить; дошло ли до кражи (хозяину сказали о воре) и сняло ли HP
		local function attacked(): (boolean, boolean)
			rested(B)
			A:ClearSent()
			B:ClearSent()
			steal(B, A, 1, 0.1) -- раньше срока: не унесёт, только начнёт
			local began = A:WasNotified("Theft.Started")
			face(B, A, street(A))
			PvpService.Handlers.Recover(A)
			fa = PvpService.Handlers.Fighter(A)
			PvpService.Handlers.Fighter(B).lastAttack = -math.huge
			settle()
			PvpService.Handlers.Attack(B)
			return began, fa.hp < fa.maxHp
		end
		doomNight()
		PvpService.Handlers.Reset()
		stats.nightSeen, stats.leftAt = nil, nil
		PvpService.OnPlayerLoaded(A)
		local began, hurt = attacked()
		check(
			not began and B:WasNotified(line),
			"гостя грабят или отказ не тот: " .. table.concat(B:Notices(), "; ")
		)
		check(not hurt, "гостя ударили")
		check(ItemRegistry.Get(uid).state == "Displayed", "монстр не на месте")
		-- ударил сам: защиты нет до конца ночи, вход заново её не вернёт
		face(A, B, street(A))
		PvpService.Handlers.Fighter(A).lastAttack = -math.huge
		settle()
		PvpService.Handlers.Attack(A)
		check(not PvpService.IsProtected(A), "гость ударил, а защита осталась")
		for _, when in { "ударил", "вошёл заново" } do
			began, hurt = attacked()
			check(began and hurt, ("%s: грабят %s, бьют %s"):format(when, tostring(began), tostring(hurt)))
			check(ItemRegistry.Get(uid).state == "Displayed", when .. ": монстр не на месте")
			PvpService.OnPlayerLoaded(A)
		end
		-- гостем пришёл на ту ночь, а в следующую — как все
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		doomNight()
		PvpService.Handlers.Reset()
		check(
			RaidService.Block(A, GameTime.DoomEventId(GameTime.Now())) == nil and not PvpService.IsProtected(A),
			"в следующую ночь всё ещё гость"
		)
	end
)

test(
	"D127 гостю при входе — строка о защите, последней, после «Old defenses sold»; днём, перезашедшему в ту же ночь и ученику — нет",
	function(_A, _B, ctx)
		local line = "You're protected tonight until you attack"
		local raid = GameConfig.Raid
		local back = raid.GuestReturn
		-- вход: прошедший обучение (veteran) или новичок; userId — тот же игрок ещё раз
		local function enter(name: string, veteran: boolean, userId: number?): any
			local player = TestPlayer.new(name)
			player.UserId = userId or player.UserId
			ctx.track(player)
			local ok = if veteran then join(player) else PlayerSession.Join(player, { mock = true })
			check(ok, name .. " не вошёл")
			task.wait() -- отложенные уведомления входа
			return player
		end
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		local ok, err = pcall(function()
			local C = enter("Тест_дневной", true)
			check(not C:WasNotified(line), "вошёл днём, а строка гостя пришла")
			local userId = C.UserId
			DefenseRules.Add(DataService.Defense(C).owned, "Trap", 2, 1) -- музей уровня 1: запас чужого продадут при входе
			leave(C)

			TimeService.SkipTo("DoomNight", 30)
			local D = enter("Тест_гость", true)
			local notices = D:Notices()
			check(PvpService.IsProtected(D), "вошёл за 30 с до ночи, а не гость")
			check(
				notices[#notices] == line,
				"гостю не сказано о защите: " .. table.concat(notices, "; ")
			)
			local guestId = D.UserId
			leave(D)
			raid.GuestReturn = 0 -- только что вышел: пусть будет «давно»
			D = enter("Тест_гость_снова", true, guestId)
			check(
				not PvpService.IsProtected(D) and not D:WasNotified(line),
				"перезашёл в ту же ночь, а строка гостя пришла"
			)
			leave(D)
			C = enter("Тест_со_старой_защитой", true, userId)
			notices = C:Notices()
			check(PvpService.IsProtected(C), "вернулся к другой ночи, а не гость")
			check(
				C:WasNotified("Defense.OldSold") and notices[#notices] == line,
				"строка гостя — не последняя: " .. table.concat(notices, "; ")
			)
			leave(C)
			local S = enter("Тест_ученик", false)
			check(PvpService.IsProtected(S), "новичок перед ночью — не гость")
			check(not S:WasNotified(line), "ученику — строка гостя")
			leave(S)
		end)
		raid.GuestReturn = back
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D127 удар по защищённому: рядом больше некого бить — строка, не чаще раза в 3 с каждому; есть другая цель или достать нельзя — без строки",
	function(A, B, ctx)
		local line = "This player is protected for now"
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		check(join(C), "C не вошёл")
		doomNight()
		PvpService.Handlers.Reset()
		local point = street(A)
		-- удар без перезарядки; сказали ли бьющему, что цель под защитой
		local function struck(player: any): boolean
			settle() -- ограничитель частоты
			player:ClearSent()
			PvpService.Handlers.Fighter(player).lastAttack = -math.huge
			PvpService.Handlers.Attack(player)
			return player:WasNotified(line)
		end
		PvpService.Protect(B)
		C:MoveTo(point + V3(0, 0, 200))
		face(A, B, point)
		local fa, fb = PvpService.Handlers.Fighter(A), PvpService.Handlers.Fighter(B)
		local first = os.clock()
		check(struck(A), "защищённого ударили, а бьющему — ни слова")
		check(fb.hp == fb.maxHp and PvpService.IsProtected(B), "защищённого ударили")
		check(not struck(A), "вторая строка сразу за первой")

		-- C ещё ничего не говорили: рядом есть кого бить — удар ему, строки нет
		C:MoveTo(point + V3(0, 0, 3))
		A:MoveTo(point + V3(2, 0, 0))
		MoveGuard.Mark(A)
		MoveGuard.Mark(C)
		check(
			not struck(C) and fa.hp < fa.maxHp,
			"другая цель есть, а ударили не её или пришла строка"
		)
		-- защищённый за спиной или далеко — взмах в пустоту
		A:MoveTo(point + V3(0, 0, 200))
		C:MoveTo(point + V3(0, 0, -5))
		check(not struck(C), "защищённый за спиной, а строка пришла")
		C:MoveTo(point + V3(0, 0, 30))
		check(not struck(C), "защищённый далеко, а строка пришла")
		C:MoveTo(point + V3(0, 0, 3))
		check(struck(C), "строка A отняла строку у C")

		face(A, B, point)
		C:MoveTo(point + V3(0, 0, 200))
		task.wait(math.max(first + 3.5 - os.clock(), 0))
		check(struck(A), "через 3 с строки снова нет")
		PvpService.Unprotect(B)
		check(not struck(A) and fb.hp < fb.maxHp, "защиты нет, а удар не прошёл")
	end
)

test(
	"D126 спас монстра: вора с добычей сбили — хозяину половина цены устройств этой ночи, раз за ночь; без устройств — только строка; бросил, вышел, ещё снимал — ничего",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local data = DataService.GetData(A)
		local plain = "You saved your monster!"
		data.museumLevel = 5
		TimeService.SkipTo("Preparation", -5)
		local museum = DefenseService.Handlers.Museum(A.UserId)
		for kind, spot in { Door = "Entrance", Robot = SPOT.Robot } :: { [string]: any } do
			DefenseRules.Add(DataService.Defense(A).owned, kind, 5, 1)
			settle()
			DefenseService.Handlers.Action(A, "Install", kind, spot)
			check(museum.installed[kind], kind .. " не встал: " .. table.concat(A:Notices(), "; "))
		end
		-- взломанная дверь и сломанный робот тоже в счёте
		museum.hacked = true
		museum.installed.Robot.broken = true

		-- B уносит монстра (lifting — только начинает), потом stop; сколько монет получил хозяин
		local function gained(when: string, stop: () -> (), lifting: boolean?): number
			settle()
			rested(B)
			if lifting then
				near(B, plotOf(A).showcases[1])
				TheftService.Handlers.Begin(B, plotOf(A), 1)
			else
				steal(B, A, 1)
			end
			local entry = ItemRegistry.Get(uid)
			check(entry.state == (if lifting then "Lifting" else "Stolen"), when .. ": кража не идёт")
			A:ClearSent()
			local before = data.coins
			stop()
			check(ItemRegistry.Get(uid).state == "Displayed", when .. ": монстр не вернулся")
			return data.coins - before
		end
		local function knock()
			PvpService.Handlers.Fighter(B)
			PvpService.DamagePlayer(B, 1, B.Character.PrimaryPart.Position)
			check(B:GetAttribute("Knocked") == true, "вор не в нокауте")
			PvpService.Handlers.Recover(B)
			PvpService.Unprotect(B)
		end
		local function silent(): boolean
			return not A:WasNotified("Raid.Saved") and not A:WasNotified(plain)
		end

		doomNight()
		PvpService.Handlers.Reset()
		local dropped = gained("бросил", function()
			CarryService.Drop(B)
		end)
		check(dropped == 0 and silent(), "вор бросил сам, а хозяину заплатили")
		local left = gained("вышел", function()
			TheftService.OnPlayerLeaving(B)
		end)
		check(left == 0 and silent(), "вор вышел, а хозяину заплатили")
		check(
			gained("снимал", knock, true) == 0 and silent(),
			"вор ещё снимал, а хозяину заплатили"
		)
		-- дверь 5-го уровня — 100K, робот — 150K
		check(gained("нёс", knock) == 125000, "не половина цены двери и робота")
		check(
			A:WasNotified(Loc.Msg("Raid.Saved", "125K")) and A:GetAttribute("Coins") == data.coins,
			"нет строки с деньгами или монеты на экране не те"
		)
		check(
			gained("второй раз", knock) == 0
				and table.find(A:Notices(), plain)
				and not A:WasNotified("Raid.Saved"),
			"второй раз за ночь: " .. table.concat(A:Notices(), "; ")
		)
		-- другая ночь, устройств нет
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		settle()
		doomNight()
		PvpService.Handlers.Reset()
		check(
			gained("без устройств", knock) == 0
				and table.find(A:Notices(), plain)
				and not A:WasNotified("Raid.Saved"),
			"без устройств: " .. table.concat(A:Notices(), "; ")
		)
	end
)

test(
	"D126 утро: окно сдачи закрылось — 120 с дохода экспонатов, раз за ночь; ограбленному — после чужой сдачи, за то, что осталось; гостю и вышедшему до утра — ничего",
	function(A, B, ctx)
		local RaidService = require(Server.Services.RaidService)
		local C = TestPlayer.new("Тест_гость")
		ctx.track(C)
		check(join(C), "C не вошёл")
		local uid = displayOwn(ctx, A, 1)
		displayOwn(ctx, A, 2)
		displayOwn(ctx, B, 1)
		displayOwn(ctx, C, 1)
		local each = IncomeService.TotalFor(B.UserId) * 120 -- за одного выставленного монстра
		check(each > 0, "экспонат без дохода")
		local function coins(player: any): number
			return DataService.GetData(player).coins
		end
		doomNight()
		-- C пришёл гостем и потом напал сам: утром ему всё равно ничего
		local stats = DataService.GetData(C).stats
		stats.nightSeen, stats.leftAt = nil, nil
		PvpService.OnPlayerLoaded(C)
		PvpService.Unprotect(C)
		check(RaidService.IsGuest(C, GameTime.DoomEventId(GameTime.Now())), "C не гость")
		steal(B, A, 1)
		check(ItemRegistry.Get(uid).state == "Stolen", "B не унёс: " .. table.concat(B:Notices(), "; "))
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace - 1))
		check(coins(A) == 0 and coins(B) == 0, "заплатили, пока окно сдачи открыто")
		-- сдача началась в окне, а журнал пишется дольше него: хозяину — только после неё
		local update, early = DataService.JournalUpdate, nil
		DataService.JournalUpdate = function(...)
			local result = update(...)
			if early == nil then
				early = -1
				task.wait(2)
				early = coins(A)
			end
			return result
		end
		local ok, err = pcall(deliverHome, B)
		DataService.JournalUpdate = update
		check(
			ok and early == 0,
			("посреди сдачи у хозяина %s монет; %s"):format(tostring(early), tostring(err))
		)
		check(
			ItemRegistry.Get(uid).owner == B.UserId,
			"сдача не прошла: " .. table.concat(B:Notices(), "; ")
		)
		local line = Loc.Msg("Raid.Morning", NumberFormat.Short(each))
		check(
			eventually(2, function()
				return coins(A) == each and coins(B) == each
			end),
			("утром у хозяина %d, у вора %d монет, а не по %d"):format(
				coins(A),
				coins(B),
				each
			)
		)
		check(A:GetAttribute("Coins") == each, "монеты на экране не те")
		check(
			eventually(5, function() -- строка — позже денег (D127)
				return A:WasNotified(line) and B:WasNotified(line)
			end),
			"нет строки с деньгами"
		)
		check(coins(C) == 0 and not C:WasNotified("Raid.Morning"), "гостю заплатили")

		-- следующая ночь: A за неё уже заплачено, B вышел в окно сдачи и вернулся, C — больше не гость
		doomNight()
		DataService.SetStat(A, "morningEvent", GameTime.DoomEventId(GameTime.Now()) :: number)
		A:ClearSent()
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace - 1))
		leave(B)
		local again = TestPlayer.new("Тест_B_снова")
		again.UserId = B.UserId
		ctx.track(again)
		check(join(again), "B не вошёл снова")
		check(
			eventually(3, function()
				return coins(C) == each
			end),
			"на вторую ночь C не заплатили"
		)
		check(
			eventually(5, function()
				return C:WasNotified(line)
			end),
			"нет строки C: строка A тоже могла бы ещё прийти"
		)
		check(coins(A) == each and not A:WasNotified("Raid.Morning"), "за одну ночь — дважды")
		check(coins(again) == each, "вышел до утра, а деньги получил")
	end
)

test(
	"D127 утро: деньги сразу, строка о них — на 4 с позже и с начисленной суммой; вышел и вернулся за эти 4 с — без строки",
	function(A, B, ctx)
		displayOwn(ctx, A, 1)
		displayOwn(ctx, B, 1)
		local each = IncomeService.TotalFor(A.UserId) * 120
		check(
			each > 0 and IncomeService.TotalFor(B.UserId) * 120 == each,
			"доход экспонатов не тот"
		)
		local function coins(player: any): number
			return DataService.GetData(player).coins
		end
		doomNight()
		A:ClearSent()
		B:ClearSent()
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
		check(
			eventually(2, function()
				return coins(A) == each and coins(B) == each
			end),
			("окно сдачи закрылось, а денег нет: %d и %d, а не по %d"):format(
				coins(A),
				coins(B),
				each
			)
		)
		local paid = os.clock()
		check(
			not A:WasNotified("Raid.Morning") and not B:WasNotified("Raid.Morning"),
			"строка пришла вместе с деньгами"
		)
		leave(B)
		local again = TestPlayer.new("Тест_B_снова")
		again.UserId = B.UserId
		ctx.track(again)
		check(join(again), "B не вошёл снова")
		check(coins(again) == each, "вышел после начисления, а деньги пропали")
		displayOwn(ctx, A, 2) -- доход вырос уже после начисления
		check(IncomeService.TotalFor(A.UserId) * 120 > each, "доход A не вырос")
		check(
			eventually(5, function()
				return A:WasNotified("Raid.Morning")
			end),
			"нет строки с деньгами: " .. table.concat(A:Notices(), "; ")
		)
		local late = os.clock() - paid
		check(late > 3.5, ("строка через %.1f с, а не через 4"):format(late))
		check(
			A:WasNotified(Loc.Msg("Raid.Morning", NumberFormat.Short(each))) and coins(A) == each,
			"в строке не начисленная сумма: " .. table.concat(A:Notices(), "; ")
		)
		task.wait(0.5)
		check(
			not B:WasNotified("Raid.Morning") and not again:WasNotified("Raid.Morning"),
			"вышедшему или вошедшему заново пришла чужая строка"
		)
	end
)

test(
	"D126 ученик (шаги 1–4): его не бьют, он не бьёт, защита музея урона не наносит",
	function(A, B)
		doomNight()
		PvpService.Handlers.Reset()
		local data, fa, fb = DataService.GetData(B), PvpService.Handlers.Fighter(A), PvpService.Handlers.Fighter(B)
		local guide = data.guide
		for _, step in { 2, 0 } do -- 0 — обучение пройдено
			data.guide = { step = step }
			fa.lastAttack, fb.lastAttack = -math.huge, -math.huge -- без перезарядки
			face(B, A, street(A))
			PvpService.Handlers.Attack(B)
			check(
				(fa.hp < fa.maxHp) == (step == 0),
				"шаг " .. step .. ": ученик бьёт или прошедший — нет"
			)
			face(A, B, street(A))
			PvpService.Handlers.Attack(A)
			check(
				(fb.hp < fb.maxHp) == (step == 0),
				"шаг " .. step .. ": ученика бьют или прошедшего — нет"
			)
			local hp = fb.hp
			PvpService.DamagePlayer(B, 0.1, B.Character.PrimaryPart.Position)
			check((fb.hp < hp) == (step == 0), "шаг " .. step .. ": урон защиты")
		end
		data.guide = guide
	end
)

test("PvP: у места появления и вне Судной ночи урона нет", function(A, B)
	doomNight()
	PvpService.Handlers.Reset()
	face(A, B, MapLayout.Spawn.position + Vector3.new(0, 3, 0))
	local fb = PvpService.Handlers.Fighter(B)
	PvpService.Handlers.Attack(A)
	check(fb.hp == fb.maxHp, "урон у места появления")
	TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
	check(
		B:GetAttribute("PvpHP") == nil and B:GetAttribute("PvpMaxHP") == nil,
		"после ночи HP не убраны"
	)
	face(A, B, street(A))
	fb = PvpService.Handlers.Fighter(B) -- после ночи боец новый
	task.wait(Battle.Player.AttackInterval + 0.05)
	PvpService.Handlers.Attack(A)
	check(fb.hp == fb.maxHp, "урон днём")
end)

test(
	"D118 удар в Судную ночь достаёт на 7 стадов, у музея ×3 — на 9; дальше — нет",
	function(A, B)
		doomNight()
		PvpService.Handlers.Reset()
		local reach = if X3 then 9 else 7
		local point = street(A)
		local fb = PvpService.Handlers.Fighter(B)
		local function blow(distance: number): boolean -- попал ли удар; A смотрит на B
			B:MoveTo(point)
			A.Character.PrimaryPart.CFrame = CFrame.lookAt(point + Vector3.new(0, 0, distance), point)
			MoveGuard.Mark(A)
			MoveGuard.Mark(B)
			task.wait(Battle.Player.AttackInterval + 0.05)
			fb.hp = fb.maxHp
			PvpService.Handlers.Attack(A)
			return fb.hp < fb.maxHp
		end
		check(not blow(reach + 0.2), "удар достал дальше " .. reach)
		check(blow(reach - 0.2), "удар не достал на " .. reach - 0.2)
	end
)

-- Защита музея и взлом (D37, D46) ─────────────────────────────────────────────────────────────────────────────

test(
	"Защита: покупка всегда, кроме Судной ночи; запас занимает место; установка — в подготовку; после ночи списано",
	function(A)
		DataService.AddCoins(A, 1e6)
		local cfg = GameConfig.Defense
		local data = DataService.GetData(A)
		local museum = DefenseService.Handlers.Museum(A.UserId)
		-- одно действие окна: сколько монет сняло; уведомления — только этого действия
		local function act(...): number
			settle()
			A:ClearSent()
			local before = data.coins
			DefenseService.Handlers.Action(A, ...)
			return before - data.coins
		end
		local price = DefenseRules.Price(cfg, "Trap", 1)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1)) -- прогон мог начаться обычной ночью
		check(GameTime.Current().phase == "Day", "тест начался не днём")
		check(
			act("BuyDefense", "Trap") == price and defenseStock(A, "Trap") == 1,
			"днём ловушка не купилась"
		)
		check(act("BuyHack", 2) == DefenseRules.LockpickPrice(cfg, 2), "днём отмычка не купилась")
		-- уровень 1, одно место: ловушка в запасе его уже заняла (D126 п. 6)
		check(
			act("BuyDefense", "Door") == 0 and defenseStock(A, "Door") == 0 and A:WasNotified("Defense.NoRoom"),
			"место занято запасом, а дверь продана"
		)
		check(
			not DefenseService.Door(A).room,
			"место занято запасом, а новичку советуют дверь"
		)
		act("Install", "Trap", SPOT.Trap)
		check(
			museum.installed.Trap == nil and A:WasNotified("You can place defenses only during Prep Time"),
			"ловушку поставили днём"
		)
		TimeService.SkipTo("Night", -5)
		check(GameTime.Current().phase == "Night", "не обычная ночь")
		check(
			act("BuyHack", 2) == DefenseRules.LockpickPrice(cfg, 2),
			"обычной ночью отмычка не купилась"
		)
		TimeService.SkipTo("Preparation", -5)
		check(
			act("BuyHack", 2) == DefenseRules.LockpickPrice(cfg, 2) and DataService.Defense(A).hacks.L2 == 3,
			"в подготовку отмычка не купилась"
		)
		check(
			act("BuyDefense", "Snare") == 0 and defenseStock(A, "Snare") == 0,
			"капкан без утверждённой цены продан"
		)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Slot6)
		check(museum.installed.Trap == nil, "ловушку поставили на постамент")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Trap)
		check(museum.installed.Trap ~= nil, "ловушка не встала во двор у пьедестала")
		check(
			act("BuyDefense", "Laser") == 0 and A:WasNotified("Defense.NoRoom"),
			"место занято стоящей ловушкой, а лазер продан"
		)
		DefenseRules.Add(DataService.Defense(A).owned, "Laser", 1, 1) -- такой запас бывает только у прежних профилей
		act("Install", "Laser", "Gallery")
		check(
			museum.installed.Laser == nil and A:WasNotified("Defense.NoRoom"),
			"музей ур. 1 принял второе устройство"
		)
		TimeService.SkipTo("DoomNight", -2)
		local refusal = "You can't buy this during Raid Night"
		check(
			act("BuyDefense", "Door") == 0 and A:WasNotified(refusal) and defenseStock(A, "Door") == 0,
			"в Судную ночь продана дверь"
		)
		check(
			act("BuyHack", 2) == 0 and A:WasNotified(refusal) and DataService.Defense(A).hacks.L2 == 3,
			"в Судную ночь продана отмычка"
		)
		DefenseService.Handlers.EndNight()
		check(
			defenseStock(A, "Trap") == 0 and defenseStock(A, "Laser") == 1,
			"после ночи списано не то"
		)
		check(next(museum.installed) == nil, "установленное не исчезло")
	end
)

test(
	"Защита: дверь не пускает вора, взлом 5 с, ловушка бьёт вора",
	function(A, B, ctx)
		DataService.AddCoins(A, 1e6)
		DataService.AddCoins(B, 1e6)
		DataService.GetData(A).museumLevel = 2 -- два устройства
		displayOwn(ctx, A, 1) -- пустой музей не ломают (D126)
		DefenseService.Handlers.Action(B, "BuyHack", 2)
		check((DataService.Defense(B).hacks.L2 or 0) == 1, "взлом днём не купился")
		TimeService.SkipTo("Preparation", -5)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Door")
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Trap)
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Door and museum.installed.Trap, "дверь и ловушка не встали")
		doomNight()
		PvpService.Handlers.Reset()
		local plotA = plotOf(A)
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, 10))
		DefenseService.Handlers.Tick()
		local inside = plotA.floorOrigin:PointToObjectSpace(B.Character.PrimaryPart.Position)
		check(inside.Z < GameConfig.Defense.Door.At.Z, "закрытая дверь пустила вора в зал")
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4)) -- на крыльце у ворот
		-- подсказка двери видна отсюда: её точка не дальше MaxActivationDistance (D118 — у двери ×3 середина на высоте 24)
		local prompt = museum.installed.Door.model:FindFirstChildWhichIsA("ProximityPrompt", true)
		check(prompt ~= nil, "у двери нет подсказки")
		local holder = prompt.Parent
		local away = (
			(if holder:IsA("Attachment") then holder.WorldPosition else holder.Position)
			- B.Character.PrimaryPart.Position
		).Magnitude
		check(
			away <= prompt.MaxActivationDistance,
			("до подсказки двери %.1f, а видна с %.1f"):format(
				away,
				prompt.MaxActivationDistance
			)
		)
		DefenseService.Handlers.HackBegin(B, A, plotA)
		task.wait(1)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(not museum.hacked, "взлом за 1 с прошёл")
		DefenseService.Handlers.HackBegin(B, A, plotA)
		task.wait(GameConfig.Defense.HackSeconds + 0.1)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(
			museum.hacked and (DataService.Defense(B).hacks.L2 or 0) == 0,
			"взлом не открыл дверь или устройство не списано"
		)
		B:MoveTo(plotA.floorOrigin * (SPOT.Trap + Vector3.new(0, 3, 0)))
		local fb = PvpService.Handlers.Fighter(B)
		DefenseService.Handlers.Tick()
		check(
			tookShare(fb, fb.maxHp, GameConfig.Defense.Trap.Damage),
			("ловушка сняла не свою долю HP: осталось %.1f"):format(fb.hp)
		)
		local inHall = plotA.floorOrigin:PointToObjectSpace(B.Character.PrimaryPart.Position)
		check(inHall.Z > 0, "после взлома вора всё равно выставило")
	end
)

test(
	"Защита: взлом отказывает до удержания — вор ученик, музей пуст, заняты руки (D125), вор уже крал, музей уже потерял; отмычка цела",
	function(A, B, ctx)
		DataService.AddCoins(A, 1e6)
		DataService.GetData(A).museumLevel = 2
		local shown = displayOwn(ctx, A, 1)
		TimeService.SkipTo("Preparation", -5)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Door")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Door, "дверь не встала")
		doomNight()
		local plotA = plotOf(A)
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4)) -- на крыльце у ворот
		local event = GameTime.DoomEventId(GameTime.Now()) :: number
		-- начать удержание: засчитано ли; уведомления — только этой попытки
		local function begin(): boolean
			B:ClearSent()
			DefenseService.Handlers.HackBegin(B, A, plotA)
			return museum.hackBegan[B] ~= nil
		end
		local data = DataService.GetData(B)
		local guide = data.guide
		data.guide = { step = 2 }
		check(
			not begin() and B:WasNotified("Finish the tutorial first"),
			"ученик ломает дверь, а бить его нельзя (D55)"
		)
		data.guide = guide
		local record = DataService.GetData(A).items[shown]
		record.place = "storage"
		check(
			not begin() and B:WasNotified("This museum is empty — try another one"),
			"пустой музей ломают (D126)"
		)
		record.place = "slot"
		DataService.Defense(B).hacks.L3 = 1
		-- полные руки: удержание не начинается; взял монстра за время удержания — отмычка цела
		local hands = "Your hands are full — carry away or sell the monster first"
		local own = carry(ctx, B)
		check(not begin() and B:WasNotified(hands), "с полными руками взлом начался")
		museum.hackBegan[B] = { at = os.clock() - GameConfig.Defense.HackSeconds - 1, pick = 3 }
		B:ClearSent()
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(
			not museum.hacked and DataService.Defense(B).hacks.L3 == 1 and B:WasNotified(hands),
			"с полными руками дверь открылась или отмычка списана"
		)
		check(ItemRegistry.GetCarriedBy(B) == own, "отказ у двери отнял ношу")
		CarryService.LoseCarried(B, "тест")

		DataService.SetStat(B, "theftEvent", event)
		check(
			not begin() and B:WasNotified("You already snatched an item tonight"),
			"вор уже крал этой ночью, а взлом начался"
		)
		DataService.SetStat(B, "theftEvent", event - 1) -- прошлой ночью — можно
		DataService.SetStat(A, "lossEvent", event)
		check(
			not begin() and B:WasNotified("This museum already lost an item tonight"),
			"музей уже потерял предмет, а взлом начался"
		)
		DataService.SetStat(A, "lossEvent", event - 1)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(
			not museum.hacked and DataService.Defense(B).hacks.L3 == 1,
			"после отказа дверь открылась или отмычка списана"
		)

		check(
			begin() and #B:Notices() == 0,
			"с отмычкой уровнем выше взлом не начался"
		)
		check(DataService.Defense(B).hacks.L3 == 1, "отмычка списана в начале удержания")
	end
)

test(
	"D127 конец взлома проверяется заново: уже украл, музей потерял, монстр остался один, не додержал — строка, дверь и отмычка целы; запас и у «Break», и у «Hack» — 1 с",
	function(A, B, ctx)
		local cfg = GameConfig.Defense
		local shown = displayOwn(ctx, A, 1)
		TimeService.SkipTo("Preparation", -5)
		DefenseRules.Add(DataService.Defense(A).owned, "Door", 1, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Door, "дверь не встала")
		doomNight()
		local plotA = plotOf(A)
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4)) -- на крыльце у ворот
		local event = GameTime.DoomEventId(GameTime.Now()) :: number
		local hacks = DataService.Defense(B).hacks
		hacks.L1 = 1
		-- начал по правилам и держал seconds: открылась ли дверь; meanwhile — что случилось за время удержания
		local function hack(seconds: number, meanwhile: (() -> ())?): boolean
			museum.hacked = false
			A:ClearSent()
			B:ClearSent()
			DefenseService.Handlers.HackBegin(B, A, plotA)
			local began = museum.hackBegan[B] :: any
			check(began, "взлом не начался: " .. table.concat(B:Notices(), "; "))
			began.at -= seconds
			if meanwhile then
				meanwhile()
			end
			DefenseService.Handlers.HackComplete(B, A, plotA)
			return museum.hacked
		end
		local function refused(when: string, reason: string, meanwhile: () -> ())
			check(not hack(cfg.HackSeconds, meanwhile), when .. ": дверь открылась")
			check(
				hacks.L1 == 1 and B:WasNotified(reason),
				("%s: отмычек %s, %s"):format(when, tostring(hacks.L1), table.concat(B:Notices(), "; "))
			)
		end

		B:ClearSent() -- строка входа о номере участка
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(
			not museum.hacked and #B:Notices() == 0,
			"поддельный конец без начала: дверь открылась или пришла строка"
		)
		refused("уже украл", "You already snatched an item tonight", function()
			DataService.SetStat(B, "theftEvent", event)
		end)
		DataService.SetStat(B, "theftEvent", event - 1)
		refused("музей потерял", "This museum already lost an item tonight", function()
			DataService.SetStat(A, "lossEvent", event)
		end)
		DataService.SetStat(A, "lossEvent", event - 1)
		local items, spare = DataService.GetData(A).items, nil :: any
		for id in items do
			spare = if id ~= shown then id else spare
		end
		local record = items[spare]
		refused("монстр остался один", "This is their only monster", function()
			items[spare] = nil
		end)
		items[spare] = record

		local early, broke = "Break-in failed — try again", "Someone broke your door!"
		check(
			not hack(cfg.HackSeconds - 1.1) and hacks.L1 == 1 and B:WasNotified(early),
			"«Hack» раньше запаса в 1 с: " .. table.concat(B:Notices(), "; ")
		)
		check(
			hack(cfg.HackSeconds - 0.9) and hacks.L1 == 0,
			"«Hack» в запасе 1 с не открыл: " .. table.concat(B:Notices(), "; ")
		)
		check(#A:Notices() == 0, "отмычка не тихая: " .. table.concat(A:Notices(), "; "))
		check(
			not hack(cfg.BreakSeconds - 1.1) and B:WasNotified(early) and not A:WasNotified(broke),
			"«Break» раньше запаса в 1 с: " .. table.concat(B:Notices(), "; ")
		)
		check(
			hack(cfg.BreakSeconds - 0.9) and A:WasNotified(broke),
			"«Break» в запасе 1 с не открыл или хозяин не узнал: "
				.. table.concat(B:Notices(), "; ")
		)
	end
)

test(
	"D126 дверь без отмычки: «Break» 12 с и строка хозяину не чаще раза в 5 с; с отмычкой — «Hack» 5 с, тихо; вид — с начала удержания, списание только у «Hack»",
	function(A, B, ctx)
		local cfg = GameConfig.Defense
		DataService.GetData(A).museumLevel = 2
		displayOwn(ctx, A, 1)
		TimeService.SkipTo("Preparation", -5)
		DefenseRules.Add(DataService.Defense(A).owned, "Door", 2, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Door, "дверь не встала")
		local prompt = museum.installed.Door.model:FindFirstChildWhichIsA("ProximityPrompt", true)
		check(
			prompt.ActionText == "Break" and prompt.HoldDuration == cfg.BreakSeconds,
			"подсказка не «Break» 12 с"
		)
		doomNight()
		local plotA = plotOf(A)
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4)) -- на крыльце у ворот
		local hacks = DataService.Defense(B).hacks
		local line = "Someone is breaking your door!"
		-- начать удержание заново: вид (nil — не началось) и пришла ли хозяину строка
		local function begin(): (string?, boolean)
			A:ClearSent()
			DefenseService.Handlers.HackBegin(B, A, plotA)
			local began = museum.hackBegan[B]
			return if not began then nil elseif began.pick then "Hack" else "Break", A:WasNotified(line)
		end

		hacks.L1 = 1 -- слабее музея: не отмычка для этой двери
		DefenseService.Sync(B)
		check(B:GetAttribute("HackLevel") == 1, "клиент не знает уровень отмычки")
		local kind, told = begin()
		check(
			kind == "Break" and told,
			"слабая отмычка: не «Break» или хозяин не узнал"
		)
		B:MoveTo(street(A)) -- отошёл, а клиент об этом промолчал
		DefenseService.Handlers.Tick()
		check(museum.hackBegan[B] == nil, "взлом идёт, а вора у двери нет")
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4))
		check(
			require(Server.Services.RaidGuideService).Handlers.Victims(B, GameTime.DoomEventId(GameTime.Now())),
			"закрытая дверь — не запрет, а красть будто не у кого"
		)
		kind, told = begin()
		check(kind == "Break" and not told, "вторая строка хозяину раньше 5 с")
		hacks.L2, hacks.L3 = 1, 1 -- появились посреди удержания: вид прежний
		task.wait(cfg.HackSeconds + 0.1)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(not museum.hacked, "«Break» открыл дверь за время отмычки")
		DefenseService.Sync(B)
		check(B:GetAttribute("HackLevel") == 3, "лучшая отмычка — не третья")
		hacks.L2, hacks.L3 = nil, nil
		kind, told = begin()
		check(kind == "Break" and told, "через 5 с строки хозяину нет")
		hacks.L2 = 1
		task.wait(cfg.BreakSeconds + 0.1)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(museum.hacked, "«Break» за 12 с не открыл дверь: " .. table.concat(B:Notices(), "; "))
		check(hacks.L1 == 1 and hacks.L2 == 1, "«Break» списал отмычку")

		-- взломанной двери как не было: та же ночь, снова целая
		museum.hacked = false
		hacks.L3 = 1
		kind, told = begin()
		check(
			kind == "Hack" and not told,
			"с отмычкой не «Hack» или хозяину пришла строка"
		)
		hacks.L2 = 0 -- кончилась посреди удержания: вид прежний
		task.wait(cfg.HackSeconds + 0.1)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(museum.hacked, "«Hack» за 5 с не открыл дверь: " .. table.concat(B:Notices(), "; "))
		check(hacks.L1 == 1 and hacks.L2 == 0 and hacks.L3 == 1, "списана не та отмычка")
	end
)

test(
	"D126 нокаут на первой секунде взлома стирает его во всех музеях: поднялся — дверь закрыта",
	function(A, B, ctx)
		displayOwn(ctx, A, 1)
		TimeService.SkipTo("Preparation", -5)
		DefenseRules.Add(DataService.Defense(A).owned, "Door", 1, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local museum, other = DefenseService.Handlers.Museum(A.UserId), DefenseService.Handlers.Museum(B.UserId)
		check(museum.installed.Door, "дверь не встала")
		doomNight()
		PvpService.Handlers.Reset()
		local plotA = plotOf(A)
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4)) -- на крыльце у ворот
		DefenseService.Handlers.HackBegin(B, A, plotA) -- без отмычки: «Break»
		check(museum.hackBegan[B], "взлом не начался")
		other.hackBegan[B] = museum.hackBegan[B]
		task.wait(1)
		PvpService.DamagePlayer(B, 1, B.Character.PrimaryPart.Position)
		check(B:GetAttribute("Knocked") == true, "нет нокаута")
		check(
			museum.hackBegan[B] == nil and other.hackBegan[B] == nil,
			"нокаут не стёр начатый взлом"
		)
		PvpService.Handlers.Recover(B)
		task.wait(GameConfig.Defense.BreakSeconds)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		check(not museum.hacked, "лежал в нокауте, а дверь открылась")
	end
)

test(
	"D126 знак над музеем: открыто → дверь → взлом → вор снимает или несёт (D127) → ограблен; ученик и гость — под защитой; пусто; днём, в подготовку и без хозяина знака нет",
	function(A, B, ctx)
		local RaidService = require(Server.Services.RaidService) :: any
		local plotA = plotOf(A)
		local tick = GameConfig.Theft.SignSeconds + 0.3
		local function want(plot: PlotService.Plot, sign: string?, message: string)
			local now = plot.model:GetAttribute("RaidSign")
			check(now == sign, ("%s: знак %s"):format(message, tostring(now)))
		end
		displayOwn(ctx, A, 1)
		want(plotA, nil, "днём")
		doomNight()
		task.wait(0.1)
		want(plotA, "Open", "двери нет")
		want(plotOf(B), "Empty", "на постаментах пусто")
		-- вход, выход и шаги обучения — со следующим тактом
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		check(join(C), "C не вошёл")
		local plotC = plotOf(C)
		local data = DataService.GetData(A)
		local guide = data.guide
		data.guide = { step = 2 }
		task.wait(tick)
		want(plotA, "Safe", "ученик")
		want(
			plotC,
			"Safe",
			"вошёл посреди ночи — гость (п. 8), и на пустых постаментах"
		)
		data.guide = guide
		leave(C)
		task.wait(tick)
		want(plotA, "Open", "обучение пройдено")
		want(plotC, nil, "музей без хозяина")

		TimeService.SkipTo("Preparation", -5)
		task.wait(0.1)
		want(plotA, nil, "в подготовку")
		DefenseRules.Add(DataService.Defense(A).owned, "Door", 1, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		doomNight()
		task.wait(0.1)
		want(plotA, "Door", "дверь стоит")

		-- дальше знак меняется сразу, не дожидаясь такта. Гость (п. 8) напал сам — защиты больше нет
		local block, guest = RaidService.Block, true
		RaidService.Block = function(owner: any, event: number?)
			return if guest and owner == A then "Guest" else block(owner, event)
		end
		PvpService.Protect(A)
		task.wait(tick)
		local before = plotA.model:GetAttribute("RaidSign")
		guest = false
		PvpService.Unprotect(A)
		task.wait(0.1)
		RaidService.Block = block
		check(before == "Safe", "гость: знак " .. tostring(before))
		want(plotA, "Door", "гость напал")
		DataService.Defense(B).hacks.L1 = 1
		B:MoveTo(plotA.floorOrigin * Vector3.new(0, 3, -4)) -- на крыльце у ворот
		DefenseService.Handlers.HackBegin(B, A, plotA)
		task.wait(GameConfig.Defense.HackSeconds + 0.1)
		DefenseService.Handlers.HackComplete(B, A, plotA)
		task.wait(0.1)
		want(plotA, "Open", "дверь взломана (" .. table.concat(B:Notices(), "; ") .. ")")
		-- кража идёт (D127): ограблен, пока вор снимает и несёт; отпустил или сбили — снова открыт
		near(B, plotA.showcases[1])
		TheftService.Handlers.Begin(B, plotA, 1)
		task.wait(0.1)
		want(plotA, "Robbed", "вор снимает (" .. table.concat(B:Notices(), "; ") .. ")")
		TheftService.Handlers.Cancel(B)
		task.wait(0.1)
		want(plotA, "Open", "вор отпустил")
		rested(B)
		steal(B, A, 1)
		want(plotA, "Robbed", "вор ещё несёт")
		TheftService.OnDefeated(B)
		task.wait(0.1)
		want(plotA, "Open", "вора сбили")
		rested(B)
		steal(B, A, 1)
		want(plotA, "Robbed", "вор несёт снова")
		deliverHome(B)
		task.wait(0.1)
		want(plotA, "Robbed", "украли (" .. table.concat(B:Notices(), "; ") .. ")")
		TimeService.SkipTo("Day", -1)
		task.wait(0.1)
		want(plotA, nil, "утром")
	end
)

-- D49 (проверка на трёх клиентах): вор бежит 14 стадов/с, такт 0.2 с — за такт 2.8 стада, луч 1.2: лазер срабатывал
-- случайно. Теперь смотрит путь вора за такт; перенос (скачок дальше TrackStep) лазер не задевает.
test("Защита: лазер ловит вора, пробежавшего луч за такт (D49)", function(A, B)
	DataService.AddCoins(A, 1e6)
	TimeService.SkipTo("Preparation", -5)
	settle()
	DefenseService.Handlers.Action(A, "BuyDefense", "Laser")
	settle()
	DefenseService.Handlers.Action(A, "Install", "Laser", "Entrance")
	check(DefenseService.Handlers.Museum(A.UserId).installed.Laser ~= nil, "лазер не встал")
	TimeService.SkipTo("DoomNight", -5)
	PvpService.Handlers.Reset()
	local origin = plotOf(A).floorOrigin
	local beam = GameConfig.Defense.Lasers.Entrance
	local function stand(z: number)
		B.Character.PrimaryPart.CFrame = CFrame.new(origin * Vector3.new(0, 3, z))
	end
	local fb = PvpService.Handlers.Fighter(B)
	MoveGuard.Teleport(B, CFrame.new(origin * Vector3.new(0, 3, beam.z - 30))) -- тестовый перенос (D52)
	DefenseService.Handlers.Tick()
	MoveGuard.Teleport(B, CFrame.new(origin * Vector3.new(0, 3, beam.z + 1.5))) -- перенос сервером через луч
	DefenseService.Handlers.Tick()
	check(fb.hp == fb.maxHp, "перенос через луч засчитан как пробег")
	stand(beam.z - 1.5) -- пробежал луч за такт: ни одна из двух точек не в луче
	DefenseService.Handlers.Tick()
	check(
		tookShare(fb, fb.maxHp, GameConfig.Defense.Laser.Damage),
		("лазер не поймал пробежавшего вора или снял не свою долю HP: осталось %.1f"):format(
			fb.hp
		)
	)
	check(A:WasNotified("Defense.LaserAlarm"), "владельцу не пришла тревога")
end)

-- D124: числа вписаны нарочно, как в «PvP: сильный…». Время не ждём, а сдвигаем (lastAttack): между строками без
-- ожидания такт защиты сервера не вклинится.
test(
	"Защита: робот — 10 % HP вора раз в 1.2 с, нокаут с десятого; ломается за 8 ударов любого, владельца не трогает",
	function(A, B)
		DataService.AddCoins(A, 1e6)
		TimeService.SkipTo("Preparation", -5)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Robot")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Robot", SPOT.Robot) -- двор за пьедесталом (музей Б)
		local robot = DefenseService.Handlers.Museum(A.UserId).installed.Robot
		check(robot ~= nil, "робот не встал")
		TimeService.SkipTo("DoomNight", -5)
		PvpService.Handlers.Reset()
		local origin = plotOf(A).floorOrigin
		local robotAt = origin * SPOT.Robot
		local function stand(player: any, spot: Vector3)
			local at = origin * spot
			player.Character.PrimaryPart.CFrame = CFrame.lookAt(at, Vector3.new(robotAt.X, at.Y, robotAt.Z))
		end
		stand(A, SPOT.Robot + Vector3.new(0, 3, -7))
		local fa = PvpService.Handlers.Fighter(A)
		DefenseService.Handlers.Tick()
		check(fa.hp == fa.maxHp, "робот ударил владельца")
		stand(A, Vector3.new(10, 3, -8))
		stand(B, if X3 then Vector3.new(-24, 3, 108) else Vector3.new(-8, 3, 36)) -- в музее, но дальше радиуса
		local fb = PvpService.Handlers.Fighter(B)
		DefenseService.Handlers.Tick()
		check(fb.hp == fb.maxHp, "робот ударил вора вне радиуса")
		if X3 then -- выше 20 над полом (лестница на крышу) робот не достаёт, хотя радиус 20; чуть ниже — бьёт
			robot.lastAttack = nil
			stand(B, SPOT.Robot + Vector3.new(0, 20.5, -3.5))
			DefenseService.Handlers.Tick()
			check(fb.hp == fb.maxHp, "робот достал вора на высоте 20.5")
			stand(B, SPOT.Robot + Vector3.new(0, 19.5, -3.5))
			DefenseService.Handlers.Tick()
			check(fb.hp < fb.maxHp, "робот не достал вора на высоте 19.5")
			fb.hp = fb.maxHp
			robot.lastAttack = nil
		end
		stand(B, SPOT.Robot + Vector3.new(0, 3, -3.5)) -- в радиусе робота и на расстоянии удара
		for blow = 1, 10 do
			local before = fb.hp
			robot.lastAttack = os.clock() - 1.15
			DefenseService.Handlers.Tick()
			check(fb.hp == before, "робот ударил раньше, чем через 1.2 с")
			robot.lastAttack = os.clock() - 1.25
			DefenseService.Handlers.Tick()
			check(
				tookShare(fb, before, 0.1),
				("удар робота %d: было %.1f HP, стало %.1f"):format(blow, before, fb.hp)
			)
			check(
				(B:GetAttribute("Knocked") == true) == (blow == 10),
				("нокаут от робота — не с десятого удара (удар %d)"):format(blow)
			)
		end
		-- вор ломает робота: каждый удар — один из восьми, сила не важна
		PvpService.Handlers.Recover(B)
		robot.lastAttack = math.huge -- робот молчит: считаются удары вора
		for blow = 1, 8 do
			check(robot.broken ~= true, ("робот сломался после удара %d"):format(blow - 1))
			DataService.GetData(B).strength = if blow % 2 == 0 then GameConfig.Gym.MaxStrength else 0
			fb.lastAttack = -math.huge -- без перезарядки
			settle() -- ограничитель частоты
			PvpService.Handlers.Attack(B)
		end
		check(
			robot.broken == true and robot.model.Parent == nil,
			"робот не сломался от восьми ударов вора"
		)
		check(B:WasNotified("Robo-Guard broken"), "вору не сообщили о поломке")
		local hp = fb.hp
		robot.lastAttack = nil
		DefenseService.Handlers.Tick()
		check(fb.hp == hp, "сломанный робот бьёт")
		check(A:WasNotified("Your Robo-Guard got broken"), "владельцу не сообщили о поломке")
	end
)

-- Проверки по ревью D46 (2026-11-05) ─────────────────────────────────────────────────────────────────────────

test(
	"Ревью: испорченный профиль через настоящую загрузку — двойной постамент, вне музея, нечитаемые записи",
	function(A, _B, ctx)
		local keep = displayOwn(ctx, A, 1)
		local data = DataService.GetData(A)
		data.items["dup-late"] = { id = TEST_ITEM, mods = {}, place = "slot", slot = 1, rot = 0, acquiredAt = 9e9 }
		data.items["far"] = { id = TEST_ITEM, mods = {}, place = "slot", slot = 99, rot = 0 }
		data.items["num"] = 5
		data.items["flag"] = true
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл с испорченным профилем")
		local items = DataService.GetData(again).items
		check(
			ItemRegistry.Get(keep).state == "Displayed" and ItemRegistry.Get(keep).slot == 1,
			"старший экспонат не на месте"
		)
		check(
			items["dup-late"].place == "storage" and ItemRegistry.Get("dup-late").state == "Stored",
			"второй на постаменте 1"
		)
		check(items["far"].place == "storage", "экспонат вне музея не в инвентаре")
		check(items["num"] == 5 and items["flag"] == true, "нечитаемые записи потеряны")
		check(
			require(Server.Services.RaidService).Block(again, 1) == nil,
			"с нечитаемой записью музей не ограбить (D126)"
		)
		check(
			not DataService.IsSlotFree(again, 1) and DataService.IsSlotFree(again, 2),
			"IsSlotFree споткнулся о запись"
		)
		check(countUid(keep) == 1, "дубль экспоната")
	end
)

test(
	"Ревью: предмет «передаётся» нельзя выставить; поворот и перестановка во время кражи — нет",
	function(A, B, ctx)
		local mine = toInventory(ctx, A)
		DataService.GetData(A).items[mine].pending = "test-transfer"
		InventoryService.Handlers.Action(A, "Display", mine, 2)
		check(
			ItemRegistry.Get(mine).state == "Stored",
			"выставили предмет, который ещё передаётся"
		)
		DataService.GetData(A).items[mine].pending = nil
		local shown = displayOwn(ctx, A, 1)
		doomNight()
		local plotA = plotOf(A)
		near(B, plotA.showcases[1])
		TheftService.Handlers.Begin(B, plotA, 1)
		check(ItemRegistry.Get(shown).state == "Lifting", "кража не началась")
		InventoryService.Handlers.Action(A, "Rotate", shown)
		check(
			DataService.GetData(A).items[shown].rot == 0,
			"повернули экспонат, который снимает вор"
		)
		TheftService.Handlers.Cancel(B)
		check(ItemRegistry.Get(shown).state == "Displayed", "после отмены не на месте")
	end
)

test(
	"Ревью: залипшее удержание и уход владельца во время кражи",
	function(A, B, ctx)
		local first = displayOwn(ctx, A, 1)
		doomNight()
		local plotA = plotOf(A)
		near(B, plotA.showcases[1])
		TheftService.Handlers.Begin(B, plotA, 1)
		local cfg = GameConfig.Theft
		task.wait(cfg.HoldSeconds + cfg.HoldTolerance + cfg.LiftGrace + 0.3)
		TheftService.Handlers.Sweep()
		check(
			ItemRegistry.Get(first).state == "Displayed",
			"залипшее удержание держит резерв"
		)
		task.wait(0.3)
		rested(B)
		steal(B, A, 1)
		check(ItemRegistry.Get(first).state == "Stolen", "B не унёс экспонат")
		local userId = A.UserId
		leave(A)
		check(
			ItemRegistry.Get(first) == nil and ItemRegistry.GetCarriedBy(B) == nil,
			"после ухода владельца добыча осталась"
		)
		check(countUid(first) == 0, "деталь добычи осталась в мире")
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл")
		check(DataService.GetData(again).items[first] ~= nil, "экспонат пропал у владельца")
		check(next(DataService.GetData(B).items) == nil, "у B появился предмет")
	end
)

test(
	"Ревью: капкан — 10 с не ходит и не бьёт, по нему бьют, нокаут снимает капкан",
	function(A, B)
		doomNight()
		PvpService.Handlers.Reset()
		face(A, B, street(A))
		check(
			PvpService.Handlers.Snare(B, GameConfig.Defense.Snare.Seconds) == true,
			"капкан не сработал"
		)
		check(
			not PvpService.Handlers.Snare(B, 1),
			"второй капкан сработал на пойманного"
		)
		check(B:GetAttribute("Snared") == true, "нет атрибута Snared")
		-- D53 (три клиента): прыжок в игре — по JumpPower; пойманный не ходит и не прыгает
		local humanoid = B.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
		check(
			humanoid.WalkSpeed == 0 and humanoid.JumpHeight == 0 and humanoid.JumpPower == 0,
			("пойманный может двигаться: скорость %s, прыжок %s/%s"):format(
				tostring(humanoid.WalkSpeed),
				tostring(humanoid.JumpHeight),
				tostring(humanoid.JumpPower)
			)
		)
		local fb = PvpService.Handlers.Fighter(B)
		PvpService.Handlers.Attack(A)
		check(fb.hp < fb.maxHp, "по пойманному не бьётся")
		-- пойманный B не бьёт A
		face(B, A, street(A))
		local fa = PvpService.Handlers.Fighter(A)
		PvpService.Handlers.Attack(B)
		check(fa.hp == fa.maxHp, "пойманный ударил")
		face(A, B, street(A))
		for _ = 1, 5 do -- равным хватит пяти ударов
			if B:GetAttribute("Knocked") then
				break
			end
			task.wait(Battle.Player.AttackInterval + 0.05)
			PvpService.Handlers.Attack(A)
		end
		check(
			B:GetAttribute("Knocked") == true and B:GetAttribute("Snared") == nil,
			"нокаут не снял капкан"
		)
		check(
			humanoid.JumpPower == 0 and humanoid.WalkSpeed == 0,
			"оглушённый может прыгать или ходить"
		)
		PvpService.Handlers.Recover(B)
		check(
			humanoid.JumpPower == game:GetService("StarterPlayer").CharacterJumpPower and humanoid.WalkSpeed > 0,
			"после подъёма прыжок или скорость не вернулись"
		)
	end
)

test(
	"Ревью: защита списывается при установке, возвращается до ночи; взлом вне ночи не начинается",
	function(A, B)
		DataService.AddCoins(A, 1e6)
		TimeService.SkipTo("Preparation", -5)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Trap)
		local defense = DataService.Defense(A)
		local placed = defense.installed.Trap
		check(defenseStock(A, "Trap") == 0, "установка не списала ловушку")
		check(
			type(placed) == "table" and placed.cycle == GameTime.Current().cycle and placed.level == 1,
			"запись об установке — не { круг, уровень покупки }"
		)
		settle()
		DefenseService.Handlers.Action(A, "Remove", "Trap")
		check(
			defenseStock(A, "Trap") == 1 and defense.installed.Trap == nil,
			"снятие не вернуло ловушку"
		)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Trap)
		DefenseService.OnPlayerLeaving(A) -- вышел в подготовку
		check(defenseStock(A, "Trap") == 1, "выход до ночи не вернул ловушку")
		DataService.AddCoins(B, 1e6)
		DefenseService.Handlers.HackBegin(B, A, plotOf(A))
		check(
			DefenseService.Handlers.Museum(A.UserId).hackBegan[B] == nil,
			"взлом начался в подготовку"
		)
	end
)

test(
	"D127 сервер закрылся в подготовку: поставленная дверь — в запасе, одна, и после входа в Судную ночь; ноша — в инвентаре",
	function(A, _B, ctx)
		TimeService.SkipTo("Preparation", -5)
		DefenseRules.Add(DataService.Defense(A).owned, "Door", 1, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local data, defense = DataService.GetData(A), DataService.Defense(A)
		check(
			defenseStock(A, "Door") == 0 and defense.installed.Door ~= nil,
			"дверь не встала: " .. table.concat(A:Notices(), "; ")
		)
		local uid = carry(ctx, A)
		-- ProfileStore при остановке сервера закрывает профили сам, выход игрока приходит потом
		DataService.Handlers.Profile(A):EndSession()
		check(DataService.GetData(A) == nil, "профиль ещё открыт")
		-- в запасе и записи об установке нет
		local function home(when: string, saved: any)
			local count = DefenseRules.Stock(saved.owned, "Door", 1)
			check(
				count == 1 and next(saved.installed) == nil,
				("%s: дверей в запасе %d, а не одна, или запись об установке осталась"):format(
					when,
					count
				)
			)
		end
		home("последняя запись профиля", defense)
		check(data.items[uid] ~= nil, "последняя запись профиля — без ноши")
		local userId = A.UserId
		leave(A)
		home("выход после неё", defense)
		doomNight()
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл снова")
		home("вход в Судную ночь", DataService.Defense(again))
	end
)

-- Проверка тремя клиентами (2026-11-05): сервер получает конец удержания раньше Triggered в том же кадре.
test(
	"Удержание: конец удержания перед Triggered — завершение, а не отмена",
	function()
		local began = Instance.new("BindableEvent")
		local ended = Instance.new("BindableEvent")
		local triggered = Instance.new("BindableEvent")
		local fake = {
			PromptButtonHoldBegan = began.Event,
			PromptButtonHoldEnded = ended.Event,
			Triggered = triggered.Event,
		}
		local log = {}
		Prompts.BindHold(fake :: any, function()
			table.insert(log, "begin")
		end, function()
			table.insert(log, "cancel")
		end, function()
			table.insert(log, "complete")
		end)
		-- игрок — экземпляр (BindableEvent копирует таблицы, у тестового игрока ключ был бы каждый раз другой)
		local who = Instance.new("Folder")
		local grace = GameConfig.HoldRelease.ReleaseGrace + 0.2
		local function run(order: { BindableEvent }): string
			table.clear(log)
			for _, event in order do
				event:Fire(who)
			end
			task.wait(grace)
			return table.concat(log, ",")
		end
		local roblox = run({ began, ended, triggered })
		check(roblox == "begin,complete", "порядок как в Roblox: " .. roblox)
		local reverse = run({ began, triggered, ended })
		check(reverse == "begin,complete", "обратный порядок: " .. reverse)
		local early = run({ began, ended }) -- отпустил раньше времени
		check(early == "begin,cancel", "отпускание не отменило: " .. early)
		-- отпустил и сразу нажал снова (ревью D47): прежнее удержание отменяется до нового начала
		local again = run({ began, ended, began, triggered })
		check(again == "begin,cancel,begin,complete", "повторное нажатие: " .. again)
		for _, event in { began, ended, triggered } do
			event:Destroy()
		end
		who:Destroy()
	end
)

-- Честный прогон 2026-12-25: вор нажал «Snatch» на бегу, сервер видел его на 6 стадов позади — «Too far», удержание впустую.
test(
	"Удержание: нажал на бегу — начало ждёт, пока сервер увидит игрока на месте",
	function(A, B)
		local began = Instance.new("BindableEvent")
		local ended = Instance.new("BindableEvent")
		local triggered = Instance.new("BindableEvent")
		local fake =
			{ PromptButtonHoldBegan = began.Event, PromptButtonHoldEnded = ended.Event, Triggered = triggered.Event }
		local log = {}
		local here = false
		Prompts.BindHold(fake :: any, function()
			table.insert(log, "begin")
		end, function()
			table.insert(log, "cancel")
		end, function()
			table.insert(log, "complete")
		end, function()
			return here
		end)
		local who = Instance.new("Folder")
		local hold = GameConfig.HoldRelease
		local function result(): string
			local text = table.concat(log, ",")
			table.clear(log)
			return text
		end
		began:Fire(who)
		task.wait(hold.BeginGrace * 0.4)
		check(#log == 0, "начал, не дождавшись места")
		here = true
		task.wait(0.1)
		check(#log == 1, "место есть, а начала нет")
		ended:Fire(who)
		triggered:Fire(who)
		task.wait(hold.ReleaseGrace + 0.2)
		local run = result()
		check(run == "begin,complete", "на бегу: " .. run)
		here = false -- так и не дошёл: отказ — в onBegin
		began:Fire(who)
		task.wait(hold.BeginGrace + 0.2)
		local late = result()
		check(late == "begin", "не дошёл: " .. late)
		began:Fire(who) -- отпустил, пока ждал: ничего не началось
		task.wait(0.1)
		ended:Fire(who)
		here = true
		task.wait(hold.BeginGrace + 0.2)
		local released = result()
		check(released == "cancel", "отпустил на бегу: " .. released)
		began:Fire(who)
		check(result() == "begin", "на месте — начало сразу")
		check(
			hold.BeginGrace < GameConfig.Theft.HoldTolerance,
			"ожидание съедает запас удержания кражи"
		)
		check(
			hold.BeginGrace < GameConfig.Defense.BreakTolerance,
			"ожидание съедает запас удержания взлома"
		)
		for _, event in { began, ended, triggered } do
			event:Destroy()
		end
		who:Destroy()
		local plot = plotOf(B)
		near(A, plot.showcases[1])
		check(TheftService.Handlers.InPlace(A, plot, 1), "стоит у места 1, а сервер не видит")
		near(A, plot.signBoard)
		check(
			not TheftService.Handlers.InPlace(A, plot, 1),
			"у таблички гантели — как у места 1"
		)
	end
)

test("Улучшить можно только свою гантель", function(A, B)
	local price = GameConfig.Progression.Dumbbell.Prices[1]
	DataService.AddCoins(A, price)
	DataService.AddCoins(B, price)
	local plotA = plotOf(A)
	near(B, plotA.signBoard)
	GymService.Handlers.Upgrade(B, plotA)
	check(
		DataService.GetData(B).dumbbellLevel == 1 and DataService.GetData(B).coins == price,
		"B улучшил чужую"
	)
	check(
		DataService.GetData(A).dumbbellLevel == 1 and DataService.GetData(A).coins == price,
		"у A списались монеты"
	)
	check(plotA.model:GetAttribute("DumbbellLevel") == 1, "гантель A сменилась от B")
	near(A, plotA.signBoard)
	GymService.Handlers.Upgrade(A, plotA)
	check(
		DataService.GetData(A).dumbbellLevel == 2 and DataService.GetData(A).coins == 0,
		"A не улучшил свою"
	)
	check(plotA.model:GetAttribute("DumbbellLevel") == 2, "модель гантели A не сменилась")
end)

test("В чужом поле качалки сила не растёт, в своём — растёт", function(A, B)
	local plotA = plotOf(A)
	local inField = plotA.fieldCFrame.Position + Vector3.new(1, 3, 1)
	B:MoveTo(inField)
	GymService.Handlers.TickPlayer(B)
	check(DataService.GetData(B).strength == 0, "B качается в чужом поле")
	check(B:WasNotified(Loc.Msg("Gym.NotYoursTrain", A.DisplayName)), "нет подсказки гостю")
	A:MoveTo(inField + Vector3.new(2, 0, 0))
	GymService.Handlers.TickPlayer(A)
	check(DataService.GetData(A).strength > 0, "A не качается в своём поле")
	-- поле: у музея ×3 — 18 × 18, у прежнего — 12 × 12; видно и работает до самого угла
	local side = if X3 then 18 else 12
	local size = plotA.model.GymField:GetExtentsSize()
	check(math.abs(size.X - side) < 0.01 and math.abs(size.Z - side) < 0.01, "поле " .. tostring(size))
	local out = side / 2 + GameConfig.Gym.FieldMargin + 0.2 -- кто уже качается, выходит чуть дальше края
	for _, case in { { side / 2 - 0.2, true }, { out, false } } do
		A:MoveTo((plotA.fieldCFrame * CFrame.new(case[1], 3, side / 2 - 0.2)).Position)
		local before = DataService.GetData(A).strength
		GymService.Handlers.TickPlayer(A)
		check(
			(DataService.GetData(A).strength > before) == case[2],
			("в %.1f от середины поля сила не та"):format(case[1])
		)
	end
end)

-- D51: огромной гантели во дворе нет; гантель уровня — в руке у владельца в своём поле с пустыми руками.
-- У манекена нет рук: кисть R15 для гантели — деталь, приваренная к корню (ходит вместе с ним).
local function giveHand(player: any): BasePart
	local root = player.Character.PrimaryPart :: BasePart
	local hand = Instance.new("Part")
	hand.Name = "RightHand"
	hand.Size = Vector3.new(0.6, 0.6, 0.6)
	hand.CanCollide = false
	hand.Transparency = 1
	hand.CFrame = root.CFrame * CFrame.new(1.5, -1, 0)
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = root
	weld.Part1 = hand
	weld.Parent = hand
	hand.Parent = player.Character
	return hand
end

local function trains(player: any): boolean
	return player:GetAttribute("Training") == true and HandDumbbell.Get(player.Character) ~= nil
end

local function idle(player: any): boolean
	return player:GetAttribute("Training") == nil and HandDumbbell.Get(player.Character) == nil
end

test(
	"D51: гантель в руке — в своём поле; выход, экспонат, нокаут, смерть прекращают; гостю нет",
	function(A, B, ctx)
		local plotA = plotOf(A)
		check(
			plotA.model:FindFirstChild("GiantDumbbell", true) == nil,
			"во дворе стоит огромная гантель"
		)
		local hand = giveHand(A)
		local inField = plotA.fieldCFrame.Position + Vector3.new(1, 3, 1)
		A:MoveTo(inField)
		local data = DataService.GetData(A)
		local before = data.strength
		local gain = GameConfig.Progression.Dumbbell.Power[data.dumbbellLevel] * (1 + GymService.MuseumPower(A))
		GymService.Handlers.TickPlayer(A)
		check(trains(A), "в своём поле тренировка не началась")
		check(
			data.strength == before + gain,
			"сила за такт изменилась: " .. tostring(data.strength - before)
		)
		local model = HandDumbbell.Get(A.Character) :: Model
		check(
			model:GetAttribute("Level") == data.dumbbellLevel,
			"в руке гантель не того уровня"
		)
		local _, size = model:GetBoundingBox()
		local longest = math.max(size.X, size.Y, size.Z)
		check(
			math.abs(longest - GameConfig.Gym.HandDumbbell.Length) < 0.1,
			"гантель не обычного размера: " .. longest
		)
		local parts = 0
		for _, part in model:GetChildren() do
			if part:IsA("BasePart") then
				parts += 1
				check(
					part:IsA("MeshPart"),
					"в руке не модель гантели, а примитив " .. part.Name
				)
				check(
					part.Massless and not part.CanCollide and not part.Anchored,
					"деталь гантели мешает: " .. part.Name
				)
				local welded = part:FindFirstChildOfClass("WeldConstraint")
				check(
					welded and welded.Part0 == hand,
					"деталь гантели не приварена к кисти"
				)
			end
		end
		check(parts > 0, "у гантели в руке нет деталей")
		-- гость в чужом поле: подсказка, без тренировки и гантели
		B:MoveTo(inField + Vector3.new(2, 0, 0))
		GymService.Handlers.TickPlayer(B)
		check(idle(B), "гость тренируется в чужом поле")
		-- экспонат в руках — тренировка прекращается, сила не растёт
		carry(ctx, A)
		GymService.Handlers.Refresh(A)
		check(idle(A), "с экспонатом гантель в руке")
		local carrying = data.strength
		GymService.Handlers.TickPlayer(A)
		check(data.strength == carrying, "с экспонатом в руках сила растёт")
		CarryService.Drop(A)
		GymService.Handlers.Refresh(A)
		check(trains(A), "после броска тренировка не вернулась")
		-- нокаут
		A:SetAttribute("Knocked", true)
		GymService.Handlers.Refresh(A)
		check(idle(A), "в нокауте гантель в руке")
		A:SetAttribute("Knocked", nil)
		GymService.Handlers.Refresh(A)
		check(trains(A), "после нокаута тренировка не вернулась")
		-- вышел из поля
		A:MoveTo(inField + Vector3.new(0, 0, GameConfig.Gym.FieldSize.Y))
		GymService.Handlers.Refresh(A)
		check(idle(A), "вне поля гантель в руке")
		-- смерть
		A:MoveTo(inField)
		GymService.Handlers.Refresh(A)
		check(trains(A), "в поле снова не тренируется")
		local humanoid = A.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
		humanoid.Health = 0
		GymService.Handlers.Refresh(A)
		check(idle(A), "у погибшего гантель в руке")
	end
)

test(
	"D51: гантель в руке меняется с уровнем и не копится, одна на персонажа",
	function(A)
		local cfg = GameConfig.Progression.Dumbbell
		check(GameConfig.Gym.TickSeconds == 1, "такт не 1 с — один подъём в секунду")
		giveHand(A)
		local first = HandDumbbell.Attach(A.Character, 1)
		check(
			first and HandDumbbell.Attach(A.Character, 1) == first,
			"та же гантель пересоздаётся"
		)
		for level = 2, #cfg.Power do
			local model = HandDumbbell.Attach(A.Character, level)
			check(
				model and model:GetAttribute("Level") == level,
				"гантель уровня " .. level .. " не встала"
			)
		end
		local count = 0
		for _, child in A.Character:GetChildren() do
			if child.Name == HandDumbbell.Name then
				count += 1
			end
		end
		check(count == 1, "в руке гантелей: " .. count)
		HandDumbbell.Remove(A.Character)
		check(HandDumbbell.Get(A.Character) == nil, "гантель не убралась")
		check(
			plotOf(A).model:GetAttribute("DumbbellLevel") == 1,
			"уровень гантели участка (табличка) не 1"
		)
	end
)

test(
	"D51: в нокауте сила идёт, гантели нет; у края поля — запас на выход, сила идёт вместе с гантелью (D125); R6; такт по серверному времени",
	function(A)
		local plotA = plotOf(A)
		giveHand(A)
		local field = plotA.fieldCFrame
		local half = GameConfig.Gym.FieldSize.X / 2
		local margin = GameConfig.Gym.FieldMargin
		A:MoveTo((field * CFrame.new(0, 3, 0)).Position)
		local data = DataService.GetData(A)
		-- нокаут: правило силы как до D51 (своё поле, пустые руки), но лежачий гантель не поднимает
		A:SetAttribute("Knocked", true)
		local before = data.strength
		GymService.Handlers.TickPlayer(A)
		check(data.strength > before, "в нокауте в своём поле сила перестала идти")
		check(idle(A), "в нокауте гантель в руке")
		A:SetAttribute("Knocked", nil)
		GymService.Handlers.Refresh(A)
		check(trains(A), "после нокаута тренировка не вернулась")
		-- у края: тренирующийся чуть за краем (в пределах запаса) продолжает, дальше — нет; новый за краем — не начинает
		A:MoveTo((field * CFrame.new(half + margin / 2, 3, 0)).Position)
		GymService.Handlers.Refresh(A)
		check(trains(A), "у края поля гантель мигает")
		local edge = data.strength
		GymService.Handlers.TickPlayer(A)
		check(data.strength > edge, "у края гантель стучит, а сила не идёт")
		local beyond = data.strength
		A:MoveTo((field * CFrame.new(half + margin + 0.5, 3, 0)).Position)
		GymService.Handlers.TickPlayer(A)
		check(
			idle(A) and data.strength == beyond,
			"за запасом края тренировка не прекратилась"
		)
		A:MoveTo((field * CFrame.new(half + margin / 2, 3, 0)).Position)
		GymService.Handlers.TickPlayer(A)
		check(idle(A) and data.strength == beyond, "за краем поля тренировка началась")
		-- R6: гантель — к низу правой руки (Right Arm)
		local r6 = Instance.new("Model")
		local arm = Instance.new("Part")
		arm.Name = "Right Arm"
		arm.Size = Vector3.new(1, 2, 1)
		arm.Anchored = true
		arm.CanCollide = false
		arm.CFrame = CFrame.new(0, 600, -3000)
		arm.Parent = r6
		r6.Parent = workspace
		local model = HandDumbbell.Attach(r6, 3)
		local ok = model ~= nil
		for _, part in if model then model:GetChildren() else {} do
			local weld = part:FindFirstChildOfClass("WeldConstraint")
			ok = ok and weld ~= nil and weld.Part0 == arm
		end
		local centre = if model then arm.CFrame:PointToObjectSpace(model:GetBoundingBox().Position) else Vector3.zero
		r6:Destroy()
		check(ok, "у R6 гантель не в правой руке")
		check(centre.Y < -0.5, "у R6 гантель не у кулака (низ руки): " .. tostring(centre))
		-- такт: граница целой секунды общего серверного времени, на одной границе — один раз
		check(GymService.NextTick(10.3, 1, -math.huge) == 11, "такт не на следующей границе")
		check(GymService.NextTick(10.999, 1, 10) == 11, "такт пропущен")
		check(GymService.NextTick(11.0001, 1, 11) == 12, "такт повторён на той же границе")
		check(
			GymService.NextTick(10.9999, 1, 11) == 12,
			"такт раньше времени после повтора"
		)
	end
)

test(
	"Предмет несёт только один игрок; чужой экспонат не поднять",
	function(A, B, ctx)
		local plotA = plotOf(A)
		near(A, plotA.showcases[3])
		local uid, part = mapItem(ctx, A.Character.PrimaryPart.Position + Vector3.new(0, 0, 3))
		B:MoveTo(part.Position + Vector3.new(0, 0, 2))
		CarryService.Handlers.Pickup(A, uid)
		CarryService.Handlers.Pickup(B, uid)
		check(
			ItemRegistry.GetCarriedBy(A) == uid and ItemRegistry.GetCarriedBy(B) == nil,
			"у предмета не один носитель"
		)
		MuseumService.Handlers.Display(A, plotA, 3)
		check(ItemRegistry.Get(uid).state == "Displayed", "A не выставил предмет")
		B:MoveTo(plotA.showcases[3].Position + Vector3.new(0, 0, -3))
		CarryService.Handlers.Pickup(B, uid)
		check(
			ItemRegistry.Get(uid).state == "Displayed" and ItemRegistry.GetCarriedBy(B) == nil,
			"B поднял чужой экспонат"
		)
	end
)

test(
	"Реестр не пускает предмет в чужой музей и чужое хранилище",
	function(A, B, ctx)
		local uid = carry(ctx, B)
		local toShowcase = ItemRegistry.Transition(uid, "Displayed", { owner = A.UserId, slot = 4 })
		local toStorage = ItemRegistry.Transition(uid, "Stored", { owner = A.UserId })
		check(not toShowcase and not toStorage, "реестр разрешил переход в чужой музей")
		check(ItemRegistry.GetCarriedBy(B) == uid, "предмет ушёл из рук B")
	end
)

test(
	"Повторный вход A при B: экспонаты, хранилище и монеты на месте, без дублей",
	function(A, B, ctx)
		local shown = displayOwn(ctx, A, 2)
		local stored = displayOwn(ctx, A, 3)
		local plotA = plotOf(A)
		near(A, plotA.showcases[3])
		InventoryService.Handlers.StoreDisplayed(A, plotA, 3)
		check(ItemRegistry.Get(stored).state == "Stored", "A не убрал экспонат в хранилище")
		DataService.AddCoins(A, 777)
		local ownB = displayOwn(ctx, B, 1)
		local userId = A.UserId
		leave(A)
		check(
			ItemRegistry.Get(shown) == nil and ItemRegistry.Get(stored) == nil,
			"экспонаты A остались в реестре"
		)
		check(countUid(shown) == 0, "экспонат A остался в мире")
		check(ItemRegistry.Get(ownB).state == "Displayed", "экспонат B пропал после выхода A")
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл повторно")
		local entry = ItemRegistry.Get(shown)
		check(
			entry and entry.state == "Displayed" and entry.slot == 2,
			"экспонат A не восстановлен на витрине 2"
		)
		check(
			ItemRegistry.Get(stored) and ItemRegistry.Get(stored).state == "Stored",
			"хранилище A не восстановлено"
		)
		check(DataService.GetData(again).coins == 777, "монеты A не сохранились")
		check(again:GetAttribute("StorageCount") == 1, "StorageCount A")
		check(countUid(shown) == 1 and countUid(stored) == 0, "дубли экспонатов A")
		check(#plotOf(again).exhibits:GetChildren() == 1, "лишние экспонаты на участке A")
		check(
			ItemRegistry.Get(ownB).state == "Displayed" and countUid(ownB) == 1,
			"экспонат B изменился"
		)
	end
)

test(
	"D125 выход с монстром в руках: после входа он один, в инвентаре, с теми же редкостью, зоной и боссом; профиль закрылся раньше выхода (остановка сервера) — то же",
	function(A, _B, ctx)
		local userId = A.UserId
		local player: any = A
		for count, shutdown in { false, true } do
			local why = if shutdown then "остановка сервера" else "выход"
			local part = ItemFactory.Create(TEST_ITEM, "Epic")
			part.Anchored = true
			part.Parent = workspace
			local uid = ItemRegistry.CreateReward(TEST_ITEM, part, 1, "Epic", 7)
			CarryService.RegisterMapItem(uid, part)
			check(ItemRegistry.Transition(uid, "Carried", { carrier = player }), "не в руках")
			CarryService.AttachCarried(player, uid)
			if shutdown then
				-- ProfileStore при остановке сервера закрывает профили сам, выход игрока приходит потом
				local data = DataService.GetData(player)
				DataService.Handlers.Profile(player):EndSession()
				check(DataService.GetData(player) == nil, "профиль ещё открыт")
				check(
					data.items[uid] ~= nil and ItemRegistry.Get(uid) == nil and ItemRegistry.GetCarriedBy(player) == nil,
					"последняя запись профиля — без ноши"
				)
			end
			leave(player)
			check(
				ItemRegistry.Get(uid) == nil and countUid(uid) == 0,
				why .. ": монстр остался на сервере"
			)
			player = TestPlayer.new("Тест_A_снова")
			player.UserId = userId
			ctx.track(player)
			check(join(player), why .. ": повторный вход не удался")
			local entry, record = ItemRegistry.Get(uid), DataService.GetData(player).items[uid]
			check(
				entry and entry.state == "Stored" and entry.owner == userId and record and record.place == "storage",
				why .. ": монстра нет в инвентаре"
			)
			check(
				entry.rarity == "Epic" and entry.zone == 7 and record.boss == 1 and record.source == "boss",
				why .. ": у монстра не те редкость, зона или босс"
			)
			check(
				DataService.CountItems(player) == count,
				("%s: предметов %d, а не %d"):format(why, DataService.CountItems(player), count)
			)
		end
	end
)

test(
	"Перестройка музея A (уровни 5, 10, 1) не трогает экспонаты A и B",
	function(A, B, ctx)
		local a1 = displayOwn(ctx, A, 1)
		local a5 = displayOwn(ctx, A, 5)
		local b2 = displayOwn(ctx, B, 2)
		local plotA, plotB = plotOf(A), plotOf(B)
		local buildingB = plotB.model:FindFirstChild("Building")
		for _, level in { 5, 10, 1 } do
			PlotService.ShowLevel(plotA, level)
			local buildings = 0
			for _, child in plotA.model:GetChildren() do
				if child.Name == "Building" then
					buildings += 1
				end
			end
			check(buildings == 1, ("уровень %d: зданий A %d"):format(level, buildings))
			check(
				#plotA.exhibits:GetChildren() == 2,
				("уровень %d: экспонатов A не 2"):format(level)
			)
			check(
				countUid(a1) == 1 and countUid(a5) == 1,
				("уровень %d: дубли или потери у A"):format(level)
			)
			check(
				plotA.showcases[1]:GetAttribute("Occupied") and plotA.showcases[5]:GetAttribute("Occupied"),
				"витрины A"
			)
			check(plotB.model:FindFirstChild("Building") == buildingB, "здание B перестроилось")
			check(#plotB.exhibits:GetChildren() == 1 and countUid(b2) == 1, "экспонаты B изменились")
		end
	end
)

test(
	"Когда свободных участков нет, новый игрок не получает чужой",
	function(_A, _B, ctx)
		local free = 0
		for _, plot in PlotService.GetPlots() do
			if plot.owner == nil then
				free += 1
			end
		end
		for i = 1, free do
			local extra = TestPlayer.new("Тест_X" .. i)
			ctx.track(extra)
			check(join(extra), "свободный участок не выдан")
		end
		local late = TestPlayer.new("Тест_лишний")
		ctx.track(late)
		check(join(late) == false and late.kicked ~= nil, "лишний игрок не получил отказ")
		check(PlotService.GetPlotOf(late) == nil, "лишний игрок получил участок")
	end
)

-- ── Время и ночь (этап 2 D37) ──────────────────────────────────────────────────────────────────────────

test("Время: фазы на границах круга", function()
	local length = GameTime.CycleLength()
	local days = GameConfig.Time.DoomEvery
	local last = (days - 1) * 330 -- начало последнего дня: день 270 + ночь 60 (D126)
	check(length == last + 360, "длина круга " .. length)
	local base = GameConfig.Time.Epoch + 123 * length -- любой круг: расписание одинаково
	local cases = {
		{ 0, "Day", 1 },
		{ 269.9, "Day", 1 },
		{ 270, "Night", 1 },
		{ 329.9, "Night", 1 },
		{ 330, "Day", 2 },
		{ last - 0.1, "Night", days - 1 },
		{ last, "Day", days },
		{ last + 149.9, "Day", days },
		{ last + 150, "Preparation", days },
		{ last + 269.9, "Preparation", days },
		{ last + 270, "DoomNight", days },
		{ last + 359.9, "DoomNight", days },
		{ last + 360, "Day", 1 },
	}
	for _, case in cases do
		local state = GameTime.At(base + case[1])
		check(
			state.phase == case[2] and state.day == case[3],
			("t=%s: %s день %d, ждали %s день %d"):format(
				case[1],
				state.phase,
				state.day,
				case[2],
				case[3]
			)
		)
	end
	check(GameTime.At(base + length).cycle == 124, "новый круг не начался")
end)

test(
	"Время: полный круг шагом 0.1 с — порядок и длительность фаз",
	function()
		local base = GameConfig.Time.Epoch + 77 * GameTime.CycleLength()
		local order, lengths = {}, {}
		local last: string? = nil
		for i = 0, GameTime.CycleLength() * 10 - 1 do
			local state = GameTime.At(base + i / 10)
			local key = state.phase .. state.day
			if key ~= last then
				last = key
				table.insert(order, state.phase)
				table.insert(lengths, state.endsAt - state.startsAt)
			end
		end
		local expected = {}
		for _ = 1, GameConfig.Time.DoomEvery - 1 do
			table.insert(expected, "Day")
			table.insert(expected, "Night")
		end
		for _, phase in { "Day", "Preparation", "DoomNight" } do
			table.insert(expected, phase)
		end
		check(
			table.concat(order, ",") == table.concat(expected, ","),
			"порядок фаз: " .. table.concat(order, ",")
		)
		local want = { Day = 270, Night = 60, Preparation = 120, DoomNight = 90 }
		for i, phase in order do
			local need = if phase == "Day" and i == #order - 2 then 150 else want[phase]
			check(math.abs(lengths[i] - need) < 1e-6, ("%s №%d длится %s"):format(phase, i, lengths[i]))
		end
	end
)

test(
	"Время: сервер публикует ту же фазу, что считает общая функция",
	function()
		TimeService.Update()
		local state = GameTime.Current()
		check(ReplicatedStorage:GetAttribute("Phase") == state.phase, "атрибут Phase")
		check(ReplicatedStorage:GetAttribute("Day") == state.day, "атрибут Day")
		check(ReplicatedStorage:GetAttribute("PhaseEndsAt") == state.endsAt, "атрибут PhaseEndsAt")
	end
)

-- ── Предметы у боссов (этап 3 D37) ────────────────────────────────────────────────────────────────────

local function bossSlots()
	return BossLootService.Handlers.Slots()
end

-- Днём, чтобы забрать предмет: если сейчас ночь, замок экспонатов (подготовка, 10 с доставки) или до ночи меньше полутора
-- минут (бой не должен застать ночь), перейти к дню — сразу после 10 с доставки: в них экспонаты под замком.
local function ensureDay(): boolean
	local state = TimeService.Current()
	if GameTime.IsNight(state.phase) or GameTime.ExhibitLock(GameTime.Now()) or state.endsAt - GameTime.Now() < 90 then
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
		task.wait(0.3)
		return true
	end
	return false
end

-- Часы по общей функции, без перевода времени сервера: день, обычная ночь, начало Судной ночи и рассвет после неё.
local DAWN = GameConfig.Time.Epoch + GameTime.CycleLength()
local CLOCK = {
	Day = GameTime.At(GameConfig.Time.Epoch),
	Night = GameTime.At(GameConfig.Time.Epoch + GameConfig.Time.DayLength),
	Doom = GameTime.At(DAWN - GameConfig.Time.DoomNightLength),
	Dawn = GameTime.At(DAWN),
}

test(
	"Судная ночь на трассе: не успел до Safe Zone — перенос вместе с монстром в руках (D125); на рассвете барьера нет",
	function(A, B, ctx)
		ensureDay()
		check(
			CLOCK.Night.phase == "Night" and CLOCK.Doom.phase == "DoomNight" and CLOCK.Dawn.phase == "Day",
			"часы теста не на своих фазах"
		)
		local corridor = Vector3.new(10, MapLayout.Heights.Path + 3, MapLayout.ZoneStartZ(1) - 40)
		A:MoveTo(corridor)
		local uidA = carry(ctx, A)
		local safe = MapLayout.Spawn.position + Vector3.new(20, 3, -20)
		B:MoveTo(safe)
		local uidB = carry(ctx, B)
		local bPosition = B.Character.PrimaryPart.Position
		local ok, err = pcall(function()
			NightService.Handlers.Apply(CLOCK.Doom, GameTime.At(CLOCK.Doom.startsAt - 1), { A, B })
			check(not MapLayout.InDangerZone(A.Character.PrimaryPart.Position), "A остался в коридоре")
			check(
				(A.Character.PrimaryPart.Position - MapLayout.Spawn.position).Magnitude < 20,
				"A не у места появления"
			)
			check(ItemRegistry.GetCarriedBy(A) == uidA, "предмет A (вне Safe Zone) потерян")
			check(ItemRegistry.GetCarriedBy(B) == uidB, "предмет B (в Safe Zone) потерян")
			check((B.Character.PrimaryPart.Position - bPosition).Magnitude < 0.01, "B в Safe Zone перенесли")
			check(NightService.Handlers.Barrier().Parent ~= nil, "барьер не поставлен")
			A:MoveTo(corridor)
			check(
				NightService.Handlers.Sweep({ A }) == 1,
				"зашедшего в Судную ночь в коридор не вывели"
			)
			NightService.Handlers.Apply(CLOCK.Dawn, CLOCK.Doom, { A, B })
			check(NightService.Handlers.Barrier().Parent == nil, "барьер не убран на рассвете")
		end)
		NightService.Handlers.Apply(TimeService.Current(), nil, {}) -- вернуть правила текущей фазы
		check(ok, tostring(err))
		-- донесённое до Safe Zone выставляется утром
		local plotB = plotOf(B)
		near(B, plotB.showcases[1])
		MuseumService.Handlers.Display(B, plotB, 1)
		check(
			ItemRegistry.Get(uidB).state == "Displayed",
			"B не смог выставить спасённый предмет"
		)
	end
)

test(
	"Шансы: редкостей 4 (D100), Legendary только у боссов 4–10; частоты как в таблице",
	function()
		for boss = 1, #GameConfig.Biomes do
			local chances = BossLootService.Chances(boss)
			check(((chances.Legendary or 0) > 0) == (boss >= 4), ("босс %d: Legendary"):format(boss))
			-- D100: Secret у боссов больше нет (его доля перешла в Legendary, 8e4b5e4)
			check((chances.Secret or 0) == 0, ("босс %d: Secret %s"):format(boss, tostring(chances.Secret)))
		end
		local rng = Random.new(37)
		local n = 200000
		for _, tier in GameConfig.Progression.BossLoot.Tiers do
			local total = 0
			for _, chance in tier.chances do
				total += chance
			end
			check(
				math.abs(total - 100) < 1e-9,
				("боссы %d–%d: сумма шансов %s"):format(tier.from, tier.to, total)
			)
			local counts = {}
			for _ = 1, n do
				local rarity = BossLootService.RollRarity(tier.from, rng)
				counts[rarity] = (counts[rarity] or 0) + 1
			end
			for _, rarity in Rarities.Order do
				local got = (counts[rarity] or 0) / n * 100
				local want = tier.chances[rarity] or 0
				local ok = if want == 0 then got == 0 else math.abs(got - want) < 0.3
				check(
					ok,
					("боссы %d–%d: %s %.2f%%, ждали %s%%"):format(tier.from, tier.to, rarity, got, want)
				)
			end
		end
	end
)

-- ── Босс 1: модели, автобой, доход, полный путь (D40) ────────────────────────────────────────────────────────

local function waitUntil(condition: () -> boolean, timeout: number): boolean
	local started = os.clock()
	while not condition() do
		if os.clock() - started > timeout then
			return false
		end
		task.wait(0.1)
	end
	return true
end

-- Босс зоны zone дома, спит или засыпает, подсказки открыты (после прошлого боя).
local function waitBossHome(zone: number): boolean
	local boss = BossService.Get(zone) :: BossService.Boss
	return waitUntil(function()
		return BossLootService.IsOpen(zone)
			and not BattleService.Handlers.IsReturning(zone)
			and (boss.state == "Sleep" or boss.state == "FallAsleep")
	end, 45)
end

local function waitDogHome(): boolean
	return waitBossHome(1)
end

-- Начало боя за слот slot босса zone (по умолчанию пса): день, босс дома, свежие предметы; игрок у предмета.
local function prepareFight(player: any, slot: number, zone: number?): (string, BasePart)
	local boss = zone or 1
	ensureDay()
	check(
		waitBossHome(boss),
		("босс %d не вернулся на место после прошлого боя"):format(boss)
	)
	BossLootService.Handlers.Refresh()
	local uid, part = BossLootService.SlotItem(boss, slot)
	check(uid and part, "слот пуст")
	player:MoveTo((part :: BasePart).Position + Vector3.new(0, 0, 4))
	return uid :: string, part :: BasePart
end

local function fightTo(fight: any, timeout: number): boolean
	return waitUntil(function()
		return not fight.active
	end, timeout)
end

test(
	"Модели: у всех частей пса и Барахольщика — и прежних, и новых (D142), у новых Крысиного короля, Сфинкса, Йети и Дракона — загружены настоящие меши (импорт FBX)",
	function()
		for id, rig in
			{
				[1] = Boss1DogRig,
				[101] = Boss1Dog2Rig,
				[2] = Boss2TraderRig,
				[102] = Boss2Brute2Rig,
				[103] = Boss3RatKing2Rig,
				[104] = Boss4Sphinx2Rig,
				[105] = Boss5Yeti2Rig,
				[110] = Boss10Dragon2Rig,
			} :: { [number]: any }
		do
			if not BossModels[id] then
				check(
					id > 100 and not BossLooks.IsNew(id - 100),
					("вид %d включён, а модель не загружена"):format(id)
				)
				continue
			end
			local parts = 0
			for _, name in rig.Order do
				if BossModels[id].meshes[name] then
					parts += 1
				end
			end
			check(parts == #rig.Order, ("у босса %d мешей %d из %d"):format(id, parts, #rig.Order))
		end
	end
)

test(
	"Сила: урон и HP растут с силой, частота ударов от силы не зависит",
	function()
		local hp0, dmg0 = BattleService.PlayerStats(0)
		local hp1, dmg1 = BattleService.PlayerStats(100)
		local hp2, dmg2 = BattleService.PlayerStats(1e6)
		check(hp0 == Battle.Player.BaseHP and dmg0 == Battle.Player.BaseDamage, "базовые HP и урон")
		check(hp1 > hp0 and dmg1 > dmg0 and hp2 > hp1 and dmg2 > dmg1, "HP и урон не растут с силой")
		check(type(Battle.Player.AttackInterval) == "number", "интервал ударов не число")
		local bossHp, bossDmg = BattleService.BossStats(1)
		check(bossHp > 0 and bossDmg > 0, "у босса 1 нет HP или урона")
	end
)

test(
	"Бой с псом (сила 50): проснулся, HP падают, победа — предмет в руках, соседние на месте, пёс уснул дома",
	function(A)
		DataService.AddStrength(A, 50)
		local uid = prepareFight(A, 2)
		local others = {}
		for slot = 1, 4 do
			if slot ~= 2 then
				others[slot] = BossLootService.SlotItem(1, slot)
			end
		end
		local boss = BossService.Get(1) :: BossService.Boss
		local fight = BattleService.Handlers.Begin(A, 1, 2)
		check(fight, "бой не начался: " .. table.concat(A:Notices(), "; "))
		check(boss.state == "Wake", "пёс не просыпается: " .. boss.state)
		check(
			not BossLootService.IsOpen(1),
			"подсказки у занятого босса не выключены"
		)
		local sawCombat = false
		check(
			waitUntil(function()
				sawCombat = sawCombat or boss.state == "Combat"
				return not fight.active
			end, 60),
			"бой не закончился за минуту"
		)
		check(sawCombat, "пёс не встал в боевую стойку")
		check(
			fight.result == "win",
			"результат " .. tostring(fight.result) .. ": " .. table.concat(fight.log, ", ")
		)
		check(fight.bossHp <= 0, "HP босса не дошло до нуля")
		check(ItemRegistry.GetCarriedBy(A) == uid, "предмет не у победителя")
		check(BossLootService.SlotItem(1, 2) == nil, "слот не опустел")
		for slot, other in others do
			check(
				BossLootService.SlotItem(1, slot) == other,
				("соседний слот %d тронут"):format(slot)
			)
		end
		check(
			waitUntil(function()
				return boss.state == "Sleep"
			end, 45),
			"пёс не уснул: " .. boss.state
		)
		check(
			BossService.DistanceHome(boss) <= Battle.ArriveDistance + 0.5,
			"пёс уснул не на своём месте"
		)
		check(BossLootService.IsOpen(1), "подсказки не открылись после возвращения")
		TimeService.ResetClock()
	end
)

test(
	"Бой при силе 0: удары по-настоящему, HP у обоих уменьшаются, исход — по ударам",
	function(A)
		prepareFight(A, 3)
		local fight = BattleService.Handlers.Begin(A, 1, 3)
		check(fight, "бой не начался: " .. table.concat(A:Notices(), "; "))
		local started = os.clock()
		check(fightTo(fight, 90), "бой не закончился за 90 с")
		local took = os.clock() - started
		local playerHits, bossHits = 0, 0
		for _, line in fight.log do
			if line:find("игрок") then
				playerHits += 1
			elseif line:find("босс −") then
				bossHits += 1
			end
		end
		check(fight.result == "win" or fight.result == "lose", "результат " .. tostring(fight.result))
		check(
			playerHits >= 3 and bossHits >= 1,
			("ударов игрока %d, босса %d"):format(playerHits, bossHits)
		)
		check(took > 5, ("бой длился %.1f с — слишком быстро для силы 0"):format(took))
		if ItemRegistry.GetCarriedBy(A) then
			CarryService.LoseCarried(A, "уборка после теста")
		end
		TimeService.ResetClock()
	end
)

test(
	"Поражение: отброс без телепорта, предмет на постаменте, пёс засыпает, новый бой — сразу",
	function(A)
		local uid = prepareFight(A, 1)
		local cfg = Battle.Bosses[1]
		local saved = cfg.Damage
		cfg.Damage = 1e6 -- первый же укус
		local before = A.Character.PrimaryPart.Position
		local fight = BattleService.Handlers.Begin(A, 1, 1)
		local ok = fight ~= nil and fightTo(fight, 30)
		cfg.Damage = saved
		check(ok, "бой не начался или не закончился")
		check(fight.result == "lose", "результат " .. tostring(fight.result))
		check(A:GetAttribute("KnockedAt") ~= nil, "проигравшего не отбросило")
		check(
			(A.Character.PrimaryPart.Position - before).Magnitude < 0.01,
			"проигравшего телепортировали"
		)
		check(BossLootService.SlotItem(1, 1) == uid, "предмет не вернулся на постамент")
		check(
			ItemRegistry.Get(uid).state == "AtBoss" and ItemRegistry.GetCarriedBy(A) == nil,
			"предмет у проигравшего"
		)
		check(waitDogHome(), "пёс не вернулся и не лёг")
		local again = BattleService.Handlers.Begin(A, 1, 1)
		check(again, "новый бой не начался сразу: " .. table.concat(A:Notices(), "; "))
		BattleService.Handlers.Finish(again, "abort")
		check(waitDogHome(), "пёс не вернулся после второго боя")
		TimeService.ResetClock()
	end
)

test(
	"Один бой на босса: второй игрок не начнёт бой и не заберёт предмет занятого пса",
	function(A, B)
		prepareFight(A, 1)
		local uidB, partB = BossLootService.SlotItem(1, 3)
		B:MoveTo((partB :: BasePart).Position + Vector3.new(0, 0, 4))
		local fight = BattleService.Handlers.Begin(A, 1, 1)
		check(fight, "бой A не начался")
		B:ClearSent()
		BossLootService.Handlers.Take(B, 1, 3)
		local second = BattleService.Handlers.Begin(B, 1, 3)
		local busyNoticed = B:WasNotified("Battle.BossBusy")
		local untouched = BossLootService.SlotItem(1, 3) == uidB and ItemRegistry.GetCarriedBy(B) == nil
		BattleService.Handlers.Finish(fight, "abort")
		check(second == nil, "второй бой с тем же боссом начался")
		check(busyNoticed, "B не сообщили, что босс занят")
		check(untouched, "B забрал предмет занятого босса")
		check(waitDogHome(), "пёс не вернулся")
		TimeService.ResetClock()
	end
)

test(
	"Ночь прерывает бой (предмет у пса, на рассвете — новый); отойти от пса — не побег (D49)",
	function(A)
		local uid = prepareFight(A, 4)
		local fight = BattleService.Handlers.Begin(A, 1, 4)
		check(fight, "бой не начался")
		TimeService.SkipTo("Night", 0)
		local ended = fightTo(fight, 5)
		local keptAtNight = BossLootService.SlotItem(1, 4) == uid and ItemRegistry.GetCarriedBy(A) == nil
		TimeService.SkipTo("Day", 0) -- рассвет: все 4 слота обновляются (D37)
		task.wait(0.3)
		local refreshed = BossLootService.SlotItem(1, 4)
		check(ended and fight.result == "night", "ночь не прервала бой: " .. tostring(fight.result))
		check(keptAtNight, "ночью предмет ушёл от пса")
		check(refreshed and refreshed ~= uid, "на рассвете слот не обновился")
		prepareFight(A, 4)
		local stay = BattleService.Handlers.Begin(A, 1, 4)
		check(stay, "второй бой не начался")
		local home = (BossService.Get(1) :: BossService.Boss).home.Position
		A:MoveTo(home + Vector3.new(0, 3, -(Battle.Bosses[1].Leash + 6)))
		local stopped = fightTo(stay, 2)
		BattleService.Handlers.Finish(stay, "abort")
		check(
			not stopped,
			"бой закончился, когда боец отошёл от пса: " .. tostring(stay.result)
		)
		check(waitDogHome(), "пёс не вернулся")
		TimeService.ResetClock()
	end
)

-- D49: боец заперт в зоне босса до конца боя (стены только для него), HP бойца — в здоровье персонажа ─────────────

test(
	"D49: боец заперт в зоне босса, стены только для него; HP — в здоровье персонажа, полоска только у босса",
	function(A, B)
		prepareFight(A, 2)
		local humanoid = A.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
		local savedMax = humanoid.MaxHealth
		local fight = BattleService.Handlers.Begin(A, 1, 2)
		check(fight, "бой не начался")
		local ok, err = pcall(function()
			local Fighter, Lock = CharacterGroups.Fighter, CharacterGroups.ZoneLock
			check(CharacterGroups.GroupOf(A) == Fighter, "боец не в группе стен зоны")
			check(
				A.Character.HumanoidRootPart.CollisionGroup == Fighter,
				"детали бойца не в группе стен"
			)
			check(CharacterGroups.GroupOf(B) ~= Fighter, "посторонний в группе стен")
			check(PhysicsService:CollisionGroupsAreCollidable(Fighter, Lock), "стены не держат бойца")
			check(not PhysicsService:CollisionGroupsAreCollidable("Default", Lock), "стены держат всех")
			check(
				not PhysicsService:CollisionGroupsAreCollidable(CharacterGroups.VaultOwner(plotOf(B).index), Lock),
				"стены держат владельцев музеев"
			)
			local walls = workspace:FindFirstChild("World") and workspace.World:FindFirstChild("BattleWalls")
			check(
				walls and walls:FindFirstChild("ZoneWall_1") and walls:FindFirstChild("ZoneWall_2"),
				"нет стен зоны 1"
			)
			check(
				A.Character.HumanoidRootPart:FindFirstChild("BattleBar") == nil,
				"полоска HP над бойцом"
			)
			check(
				(BossService.Get(1) :: BossService.Boss).root:FindFirstChild("BattleBar") ~= nil,
				"нет полоски над боссом"
			)
			check(
				math.abs(humanoid.MaxHealth - fight.maxHp) < 0.01,
				"здоровье персонажа — не HP боя"
			)
			-- вышел из зоны (телепорт в безопасную зону) — назад в зону, бой идёт
			local z0, z1 = BattleService.Handlers.ZoneBounds(1)
			A.Character.HumanoidRootPart.CFrame = CFrame.new(0, 5, z1 + 20)
			BattleService.Handlers.Step(fight)
			local z = A.Character.HumanoidRootPart.Position.Z
			check(z > z0 and z < z1, ("бойца не вернули в зону: z %.1f"):format(z))
			check(fight.active, "бой закончился после выхода из зоны")
		end)
		BattleService.Handlers.Finish(fight, "abort")
		check(ok, tostring(err))
		check(
			CharacterGroups.GroupOf(A) ~= CharacterGroups.Fighter,
			"после боя боец всё ещё в группе стен"
		)
		check(
			A.Character.HumanoidRootPart.CollisionGroup == CharacterGroups.GroupOf(A),
			"после боя группа деталей прежняя"
		)
		check(
			math.abs(humanoid.MaxHealth - savedMax) < 0.01 and humanoid.Health > 0,
			"здоровье после боя не вернулось"
		)
		check(waitDogHome(), "пёс не вернулся")
		TimeService.ResetClock()
	end
)

-- ── Босс 2 «Торговец-громила»: площадка и бой (D42, D43) ─────────────────────────────────────────────────────

test(
	"Торговец: модель из 12 частей на Motor6D; предметы на площадке без постаментов, у каждого свой поворот",
	function()
		local boss = BossService.Get(2)
		check(boss, "у зоны 2 нет босса")
		local trader = boss :: BossService.Boss
		check(
			trader.model:GetAttribute("BossName") == GameConfig.Biomes[2].boss,
			"имя босса не совпадает с зоной"
		)
		local joints = 0
		for _, name in Boss2TraderRig.Order do
			local part = trader.model:FindFirstChild(name)
			local joint = part and part:FindFirstChild(name)
			if joint and joint:IsA("Motor6D") then
				joints += 1
			end
		end
		check(joints == #Boss2TraderRig.Order, ("суставов %d из %d"):format(joints, #Boss2TraderRig.Order))
		check(
			(trader.home.Position - BossService.HomeOf(2).Position).Magnitude < 0.01,
			"торговец не на своём месте"
		)

		BossLootService.Handlers.Refresh()
		local arena = MapLayout.Arenas[2]
		local floorY = MapLayout.ZoneCFrame(2).Position.Y + arena.top
		local looks = {}
		for slot = 1, 4 do
			local uid, part = BossLootService.SlotItem(2, slot)
			check(uid and part, ("слот %d пуст"):format(slot))
			local item = part :: BasePart
			local bottom = item.Position.Y - item.Size.Y / 2
			local message = ("слот %d: низ предмета %.2f, площадка %.2f"):format(
				slot,
				bottom,
				floorY
			)
			check(math.abs(bottom - floorY) < 0.05, message)
			for _, other in looks do
				check(
					item.CFrame.LookVector:Dot(other) < 0.99,
					("слот %d повёрнут как другой"):format(slot)
				)
			end
			table.insert(looks, item.CFrame.LookVector)
		end
		local zones = { workspace:FindFirstChild("Zone1_Junk", true), workspace:FindFirstChild("Zone2_Flea", true) }
		check(zones[1] and zones[2], "нет папок зон 1 и 2")
		local pedestals = { 0, 0 }
		for zone, folder in zones do
			for _, child in (folder :: Instance):GetChildren() do
				if child.Name:sub(1, 9) == "Pedestal_" then
					pedestals[zone] += 1
				end
			end
		end
		local counted = ("постаментов: у пса %d, у торговца %d"):format(
			pedestals[1],
			pedestals[2]
		)
		check(pedestals[1] == 4 and pedestals[2] == 0, counted)
	end
)

test(
	"Бой с торговцем: при силе 0 — поражение, при силе 1000 — победа; имя в сообщениях, полоска HP над головой",
	function(A)
		local uid = prepareFight(A, 1, 2)
		local boss = BossService.Get(2) :: BossService.Boss
		local name = GameConfig.Biomes[2].boss
		A:ClearSent()
		local fight = BattleService.Handlers.Begin(A, 2, 1)
		check(fight, "бой не начался: " .. table.concat(A:Notices(), "; "))
		check(
			A:WasNotified(Loc.Msg("Battle.BossWoke", Loc.Name(name))),
			"нет сообщения с именем торговца"
		)
		local bar = boss.root:FindFirstChild("BattleBar") :: BillboardGui?
		check(
			bar and bar.StudsOffsetWorldSpace.Y > BossService.Height(boss),
			"полоска HP не над головой торговца"
		)
		check(fightTo(fight, 60), "бой не закончился за минуту")
		check(
			fight.result == "lose",
			"при силе 0 торговец должен победить: " .. tostring(fight.result)
		)
		check(
			A:WasNotified(Loc.Msg("Battle.BossWon", Loc.Name(name))),
			"нет сообщения о победе торговца"
		)
		check(
			BossLootService.SlotItem(2, 1) == uid and ItemRegistry.GetCarriedBy(A) == nil,
			"предмет ушёл с площадки"
		)
		check(waitBossHome(2), "торговец не вернулся и не лёг")
		DataService.AddStrength(A, 1000)
		prepareFight(A, 2, 2)
		local win = BattleService.Handlers.Begin(A, 2, 2)
		check(win and fightTo(win, 60), "второй бой не начался или не закончился")
		check(win.result == "win", "при силе 1000 бой не выигран: " .. tostring(win.result))
		local carried = ItemRegistry.GetCarriedBy(A)
		check(carried and ItemRegistry.Get(carried).boss == 2, "добыча торговца не в руках")
		CarryService.LoseCarried(A, "уборка после теста")
		check(waitBossHome(2), "торговец не вернулся после поражения")
		TimeService.ResetClock()
	end
)

-- Босс 4 «Сфинкс-лежебока» (интеграция 2026-11-12): выпады с отметками атрибутов модели в момент выпада.
type Swing = { kind: string, at: number, planned: number?, planBefore: number?, dist: number, canceled: boolean }
local function watchSwings(boss: BossService.Boss, fight: any): { Swing }
	local swings: { Swing } = {}
	local lastSeq = boss.model:GetAttribute("AttackSeq") or 0
	local planBefore = boss.model:GetAttribute("PlanAt")
	local cancelSeen = false
	local conn
	conn = boss.model:GetAttributeChangedSignal("AttackSeq"):Connect(function()
		local seq = boss.model:GetAttribute("AttackSeq") or 0
		if seq ~= lastSeq + 1 then
			lastSeq = seq
			return
		end
		lastSeq = seq
		local root = fight.player.Character and fight.player.Character:FindFirstChild("HumanoidRootPart")
		local flat = if root then (root.Position - boss.root.Position) * Vector3.new(1, 0, 1) else Vector3.zero
		table.insert(swings, {
			kind = boss.model:GetAttribute("AttackKind"),
			at = boss.model:GetAttribute("AttackAt"),
			planned = boss.model:GetAttribute("AttackPlanAt"),
			planBefore = planBefore,
			dist = flat.Magnitude,
			canceled = cancelSeen,
		})
		cancelSeen = false
	end)
	local planConn = boss.model:GetAttributeChangedSignal("PlanAt"):Connect(function()
		planBefore = boss.model:GetAttribute("PlanAt")
	end)
	local cancelConn = boss.model:GetAttributeChangedSignal("PlanCancelAt"):Connect(function()
		cancelSeen = cancelSeen or boss.model:GetAttribute("PlanCancelAt") ~= nil
	end)
	task.spawn(function()
		while fight.active do
			task.wait(0.1)
		end
		conn:Disconnect()
		planConn:Disconnect()
		cancelConn:Disconnect()
	end)
	return swings
end

test(
	"Босс 4: Сфинкс на карте (открыт с коллекцией, D59), все части на суставах, клипы; числа боя прежние, сила 150 000",
	function()
		local boss = BossService.Get(4)
		check(BossService.ClosedAllowed(), "тесты идут не в Studio с DevMode")
		check(boss ~= nil, "босса 4 нет на карте в Studio")
		if not boss then
			return
		end
		local rig = BossService.RigOf(4) :: any
		local joints = 0
		for _, name in rig.Order do
			local part = boss.model:FindFirstChild(name)
			local joint = part and part:FindFirstChild(name)
			if joint and joint:IsA("Motor6D") then
				joints += 1
			end
		end
		check(#rig.Order >= 27 and joints == #rig.Order, ("суставов %d из %d"):format(joints, #rig.Order))
		check(BossService.HasClips(boss), "у Сфинкса нет клипов")
		for zone = 1, 3 do
			local other = BossService.Get(zone) :: BossService.Boss
			check(not BossService.HasClips(other), ("у босса %d появились клипы"):format(zone))
		end
		check(Battle.Bosses[4].Closed ~= true, "босс 4 закрыт, хотя коллекция есть (D59)")
		local cfg, base = Battle.Bosses[4], Battle.Bosses[3]
		for _, key in { "HP", "Damage", "AttackInterval", "AttackRange", "Leash", "Speed" } do
			check(
				cfg[key] == base[key],
				("%s босса 4 %s, у боссов 1–3 %s"):format(key, tostring(cfg[key]), tostring(base[key]))
			)
		end
		check(cfg.Strength == 150000, "сила босса 4 " .. tostring(cfg.Strength))
		check(
			BossService.Height(boss) > 14 and BossService.Height(boss) < 19,
			"рост Сфинкса " .. BossService.Height(boss)
		)
		local home = BossService.HomeOf(4)
		check(
			(boss.root.Position - home.Position).Magnitude < 1,
			"Сфинкс не на своём месте в зоне 4"
		)
	end
)

test(
	"Босс 4: бой — замах объявлен заранее, каждый третий «Хвост-кистень», урон один раз за выпад, интервалы прежние",
	function(A, _B, ctx)
		DataService.AddStrength(A, 150000)
		prepareFight(A, 1, 4)
		local boss = BossService.Get(4) :: BossService.Boss
		local fight = BattleService.Handlers.Begin(A, 4, 1)
		check(fight, "бой не начался: " .. table.concat(A:Notices(), "; "))
		if not fight then
			return
		end
		local swings = watchSwings(boss, fight)
		-- первый выпад объявлен в начале ToCombat — запас на задержку сети
		check(
			waitUntil(function()
				return boss.state == "ToCombat"
			end, 5),
			"нет ToCombat"
		)
		task.wait(0.05)
		local planAt, stateAt = boss.model:GetAttribute("PlanAt"), boss.model:GetAttribute("StateAt")
		local ahead = if planAt and stateAt then planAt - stateAt else -1
		check(
			math.abs(ahead - (Battle.Timeline.ToCombat + 0.6 + Battle.AttackPlan.ExpectedDelay)) < 0.05,
			("первый выпад объявлен за %.2f с до него (от начала ToCombat)"):format(
				ahead
			)
		)
		check(boss.model:GetAttribute("PlanKind") == "bite", "первый — не «Тяжёлая лапа»")
		check(fightTo(fight, 90), "бой не закончился")
		check(fight.result == "win", "при силе 150 000 бой не выигран: " .. tostring(fight.result))
		local hits = 0
		for _, line in fight.log do
			if string.find(line, "босс −", 1, true) then
				hits += 1
			end
		end
		check(#swings >= 6, ("выпадов %d"):format(#swings))
		check(
			hits == #swings or hits == #swings - 1,
			("ударов по игроку %d при %d выпадах"):format(hits, #swings)
		)
		local thirds, planned, offs, worst, gaps = true, 0, 0, 0, {}
		local unplanned = {} -- выпад без плана — только после отмены (игрок был вне дальности)
		for i, s in swings do
			thirds = thirds and s.kind == (if i % 3 == 0 then "swipe" else "bite")
			if s.planned then
				planned += 1
				local off = s.at - s.planned
				offs += off
				worst = math.max(worst, math.abs(off))
			else
				table.insert(
					unplanned,
					("№%d (%.1f ст., %s)"):format(
						i,
						s.dist,
						if s.canceled then "план был снят" else "план не снимали"
					)
				)
				check(
					s.canceled,
					("выпад №%d без плана, хотя план не снимали"):format(i)
				)
			end
			if i > 1 then
				table.insert(gaps, s.at - swings[i - 1].at)
			end
		end
		check(thirds, "каждый третий выпад — не «Хвост-кистень»")
		check(
			planned >= #swings - 2,
			("по плану %d выпадов из %d; без плана: %s"):format(
				planned,
				#swings,
				table.concat(unplanned, ", ")
			)
		)
		ctx.note(
			("по плану %d из %d; без плана: %s"):format(
				planned,
				#swings,
				if #unplanned > 0 then table.concat(unplanned, ", ") else "нет"
			)
		)
		ctx.note(
			("выпад позже плана: в среднем %+.3f с, наибольшее %.3f с; ударов по игроку %d"):format(
				offs / math.max(planned, 1),
				worst,
				hits
			)
		)
		check(
			worst < 0.15,
			("выпад позже плана в среднем на %+.3f с, наибольшее расхождение %.3f с"):format(
				offs / math.max(planned, 1),
				worst
			)
		)
		local short = 0
		for _, g in gaps do
			if g < Battle.Bosses[4].AttackInterval - 0.01 then
				short += 1
			end
		end
		check(short == 0, ("выпадов чаще интервала: %d"):format(short))
		CarryService.LoseCarried(A, "уборка после теста")
		check(waitBossHome(4), "Сфинкс не вернулся и не уснул")
		check(
			BossService.DistanceHome(boss) <= Battle.ArriveDistance + 0.5,
			"Сфинкс уснул не на своём месте"
		)
		TimeService.ResetClock()
	end
)

test(
	"Босс 4: поражение при силе 0 посреди выпадов, план отменён; игрок ушёл — план снят, выпад без плана; повторный бой",
	function(A)
		prepareFight(A, 2, 4)
		local boss = BossService.Get(4) :: BossService.Boss
		local fight = BattleService.Handlers.Begin(A, 4, 2)
		check(fight, "бой не начался: " .. table.concat(A:Notices(), "; "))
		if not fight then
			return
		end
		check(fightTo(fight, 60), "бой не закончился")
		check(
			fight.result == "lose",
			"при силе 0 Сфинкс должен победить: " .. tostring(fight.result)
		)
		check(
			boss.state == "Victory",
			"после поражения игрока не победа Сфинкса: " .. boss.state
		)
		local cancel, plan = boss.model:GetAttribute("PlanCancelAt"), boss.model:GetAttribute("PlanAt")
		check(cancel ~= nil and plan ~= nil, "план не отменён в конце боя")
		check(waitBossHome(4), "Сфинкс не вернулся после победы")
		-- второй бой: игрок уходит из дальности — план снимается, вернулся — выпад без плана или с новым планом
		DataService.AddStrength(A, 150000)
		prepareFight(A, 3, 4)
		local again = BattleService.Handlers.Begin(A, 4, 3)
		check(again, "повторный бой не начался")
		if not again then
			return
		end
		local swings = watchSwings(boss, again)
		check(
			waitUntil(function()
				return #swings >= 1
			end, 10),
			"нет первого выпада"
		)
		local root = select(1, A.Character and A.Character:FindFirstChild("HumanoidRootPart")) :: BasePart?
		if root then
			A:MoveTo(root.Position + (root.Position - boss.root.Position).Unit * 9) -- дальше дальности выпада
		end
		check(
			waitUntil(function()
				return boss.model:GetAttribute("PlanCancelAt") ~= nil or not again.active
			end, 3),
			"игрок вне дальности — план не снят"
		)
		check(fightTo(again, 90), "повторный бой не закончился")
		check(again.result == "win", "повторный бой: " .. tostring(again.result))
		CarryService.LoseCarried(A, "уборка после теста")
		check(waitBossHome(4), "Сфинкс не вернулся после повторного боя")
		TimeService.ResetClock()
	end
)

test(
	"Босс 4 в зоне 4: во всех клипах не проваливается, не задевает декор и предметы слотов",
	function(_A, _B, ctx)
		local boss = BossService.Get(4) :: BossService.Boss
		-- настоящая форма — вершины из данных предпросмотра (Tests/MeshFixture, только локально); без них — габариты частей
		local Preview = require(Server.Tests.BossMeshPreview) :: any
		local points: { [string]: { Vector3 } } = {}
		local exact = Preview.Has(4)
		if exact then
			for _, part in (BossService.RigOf(4) :: any).Order do
				points[part] = Preview.Points(4, part)
			end
		end
		ctx.note(
			if exact
				then "по вершинам мешей (7 916 треугольников)"
				else "по габаритам частей (данных мешей нет)"
		)
		local rig = BossService.RigOf(4) :: any
		local BossClips = require(ReplicatedStorage.Shared.BossClips) :: any
		local turn = CFrame.Angles(0, math.rad(BossModels[4].turn), 0)
		local home = boss.home
		-- пол под Сфинксом
		local down = workspace:Raycast(
			home.Position + Vector3.new(0, 20, 0),
			Vector3.new(0, -40, 0),
			(function()
				local p = RaycastParams.new()
				p.FilterType = Enum.RaycastFilterType.Exclude
				p.FilterDescendantsInstances = { boss.model }
				return p
			end)()
		)
		local floor = if down then down.Position.Y else home.Y
		check(
			down ~= nil and math.abs(floor - home.Y) < 0.05,
			("пол под Сфинксом на %.2f, место босса на %.2f"):format(floor, home.Y)
		)
		local params = OverlapParams.new()
		params.FilterType = Enum.RaycastFilterType.Exclude
		params.FilterDescendantsInstances = { boss.model }
		local items: { [BasePart]: string } = {}
		for slot = 1, 4 do
			local uid, part = BossLootService.SlotItem(4, slot)
			if uid and part then
				items[part] = uid
			end
		end
		local lowest, lowestAt = math.huge, ""
		local decor: { [string]: { [string]: boolean } } = {} -- «где: деталь» → части и клипы
		local hitItems: { [string]: string } = {}
		local poses = 0
		local function sweep(root: CFrame, names: { string }, label: string)
			for _, name in names do
				local clip = BossClips.Get(rig, name)
				for t = 0, clip.duration, 1 / 15 do
					local pose = BossClips.At(rig, clip, t)
					poses += 1
					local joints = {}
					for _, part in rig.Order do
						local info = rig.Parts[part]
						local transform = pose[part]
						joints[part] = if info.parent
							then joints[info.parent] * CFrame.new(info.pivot - rig.Parts[info.parent].pivot) * transform
							else root * CFrame.new(info.pivot) * transform
						local box = joints[part] * CFrame.new(info.center) * turn
						local corners = {}
						if exact then
							for _, v in points[part] do
								table.insert(corners, joints[part]:PointToWorldSpace(v))
							end
						else
							local half = info.size / 2
							for _, sx in { -1, 1 } do
								for _, sy in { -1, 1 } do
									for _, sz in { -1, 1 } do
										table.insert(corners, box:PointToWorldSpace(half * Vector3.new(sx, sy, sz)))
									end
								end
							end
						end
						for _, c in corners do
							if c.Y < lowest then
								lowest, lowestAt = c.Y, ("%s в %s на %.2f с, %s"):format(part, name, t, label)
							end
						end
						for _, hit in workspace:GetPartBoundsInBox(box, info.size, params) do
							-- верх детали с учётом поворота (у плоского диска площадки Size.Y — диаметр, а не высота)
							local cf, size = hit.CFrame, hit.Size
							local halfY = (
								math.abs(cf.RightVector.Y) * size.X
								+ math.abs(cf.UpVector.Y) * size.Y
								+ math.abs(cf.LookVector.Y) * size.Z
							) / 2
							local solid = hit.CanCollide
								and hit.Transparency < 1
								and hit.Position.Y + halfY > floor + 0.3
							if not (items[hit] or (hit.Parent and items[hit.Parent :: any]) or solid) then
								continue
							end
							-- касание — если вершина части внутри детали (у мешей), иначе — пересечение габаритов
							local inside = not exact
							if exact then
								for _, c in corners do
									local local_ = hit.CFrame:PointToObjectSpace(c)
									local h = hit.Size / 2
									if
										math.abs(local_.X) < h.X
										and math.abs(local_.Y) < h.Y
										and math.abs(local_.Z) < h.Z
									then
										inside = true
										break
									end
								end
							end
							if inside then
								if items[hit] or (hit.Parent and items[hit.Parent :: any]) then
									hitItems[("%s в %s, %s"):format(part, name, label)] = hit:GetFullName()
								else
									local key = ("%s: %s.%s"):format(label, (hit.Parent :: Instance).Name, hit.Name)
									decor[key] = decor[key] or {}
									decor[key][part .. "/" .. name] = true
								end
							end
						end
					end
				end
			end
		end
		-- дома (сон, пробуждение, засыпание — и выпады, если бой начался у места) и в бою у каждого слота: игрок у предмета
		-- (как после поимки), Сфинкс подошёл от своего места на AttackRange − 1.5 и смотрит на него
		sweep(
			home,
			{ "sleep_idle", "wake", "combat_idle", "walk", "hit", "victory", "defeat", "fall_asleep" },
			"дома"
		)
		local atHome = table.clone(decor)
		table.clear(decor)
		sweep(home, { "heavy_paw", "tail_strike" }, "выпад дома")
		local cfg4 = Battle.Bosses[4]
		for slot = 1, 4 do
			local _, part = BossLootService.SlotItem(4, slot)
			if part then
				local at = part.Position + Vector3.new(0, 0, 4)
				local flat = Vector3.new(at.X - home.X, 0, at.Z - home.Z)
				local stop = home.Position
					+ flat.Unit * math.min(math.max(flat.Magnitude - (cfg4.AttackRange - 1.5), 0), cfg4.Leash)
				local root = CFrame.lookAt(stop, Vector3.new(at.X, stop.Y, at.Z)) * CFrame.Angles(0, math.pi, 0)
				sweep(
					root,
					{ "combat_idle", "walk", "heavy_paw", "tail_strike", "hit", "victory", "defeat" },
					"бой у слота " .. slot
				)
			end
		end
		ctx.note(
			("проверено поз: %d; нижняя точка %.2f над полом (%s)"):format(
				poses,
				lowest - floor,
				lowestAt
			)
		)
		check(
			lowest - floor > (if exact then -0.1 else -0.8),
			("часть уходит под пол на %.2f (%s)"):format(floor - lowest, lowestAt)
		)
		local function describe(map: { [string]: { [string]: boolean } }): { string }
			local out = {}
			for key, set in map do
				local parts = {}
				for k in set do
					table.insert(parts, k)
				end
				table.sort(parts)
				table.insert(
					out,
					("%s ← %s%s"):format(
						key,
						table.concat(parts, ", ", 1, math.min(#parts, 4)),
						if #parts > 4 then (" и ещё %d"):format(#parts - 4) else ""
					)
				)
			end
			table.sort(out)
			return out
		end
		local list = describe(atHome)
		check(
			#list == 0,
			("Сфинкс на своём месте задевает декор: %s"):format(table.concat(list, "; "))
		)
		-- выпады дома и бой у слотов зоны 4 (площадки босса 4 ещё нет — постаменты-заготовки D37): что задевается
		local summary = describe(decor)
		ctx.note(
			"в бою задевает: " .. (if #summary > 0 then table.concat(summary, "; ") else "ничего")
		)
		local touched = {}
		for by, what in hitItems do
			table.insert(touched, by .. " → " .. what)
		end
		ctx.note(
			("предметы слотов задеты Сфинксом на месте: %s"):format(
				if #touched > 0 then table.concat(touched, "; ") else "нет"
			)
		)
	end
)

test(
	"Боссы 1–3 без изменений: у них нет атрибутов плана атаки после боёв",
	function()
		for zone = 1, 3 do
			local model = (BossService.Get(zone) :: BossService.Boss).model
			for _, key in { "PlanKind", "PlanAt", "PlanSeq", "PlanCancelAt", "AttackPlanAt" } do
				check(model:GetAttribute(key) == nil, ("у босса %d есть %s"):format(zone, key))
			end
		end
	end
)

test(
	"Доход: свой у каждого экспоната на витрине, сумма в Income, надпись «+X/сек»; в руках и хранилище — 0",
	function(A, B, ctx)
		-- виды разных биомов: доход разный
		local crab = displayOwn(ctx, A, 1, "Z3BonsaiCrab")
		local dragon = displayOwn(ctx, A, 2, "Z7CloudStag")
		local m, s = IncomeService.Of("Z3BonsaiCrab"), IncomeService.Of("Z7CloudStag")
		local coins = DataService.GetData(A).coins
		IncomeService.Handlers.Tick({ A })
		check(DataService.GetData(A).coins == coins + m + s, "за секунду начислено не m + s")
		check(A:GetAttribute("Income") == m + s, "атрибут Income " .. tostring(A:GetAttribute("Income")))
		local label = (ItemRegistry.Get(crab) :: any).part:FindFirstChild("IncomeLabel")
		check(
			label
				and label.Text.Text == Loc.English(Loc.Msg("Income.PerSec", tostring(m)))
				and label.Text:GetAttribute("LocKey") == "Income.PerSec",
			"нет надписи дохода над экспонатом"
		)
		carry(ctx, A, "Z8CloudWhale")
		local plotA = plotOf(A)
		CarryService.LoseCarried(A, "тест")
		near(A, plotA.showcases[2])
		InventoryService.Handlers.StoreDisplayed(A, plotA, 2)
		check(ItemRegistry.Get(dragon).state == "Stored", "экспонат не убран в хранилище")
		coins = DataService.GetData(A).coins
		IncomeService.Handlers.Tick({ A })
		check(
			DataService.GetData(A).coins == coins + m,
			"хранилище или руки приносят доход"
		)
		check(A:GetAttribute("Income") == m, "Income не пересчитан после хранилища")
		coins = DataService.GetData(B).coins
		IncomeService.Handlers.Tick({ B })
		check(DataService.GetData(B).coins == coins, "доход A попал B")
	end
)

test(
	"Полный путь: победа → в руках → витрина → доход → повторный вход без дублей",
	function(A, _B, ctx)
		DataService.AddStrength(A, 50)
		local uid = prepareFight(A, 3)
		local fight = BattleService.Handlers.Begin(A, 1, 3)
		check(fight and fightTo(fight, 60) and fight.result == "win", "бой не выигран")
		check(ItemRegistry.GetCarriedBy(A) == uid, "добыча не в руках")
		local itemId = ItemRegistry.Get(uid).itemId
		local plotA = plotOf(A)
		near(A, plotA.showcases[1])
		MuseumService.Handlers.Display(A, plotA, 1)
		check(ItemRegistry.Get(uid).state == "Displayed", "добыча не выставлена")
		local record = DataService.GetData(A).items[uid]
		check(
			record and record.id == itemId and record.boss == 1 and record.source == "boss",
			"запись в профиле неполная"
		)
		local coins = DataService.GetData(A).coins
		IncomeService.Handlers.Tick({ A })
		check(
			DataService.GetData(A).coins == coins + IncomeService.Of(itemId),
			"доход добычи не начислен"
		)
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл повторно")
		local entry = ItemRegistry.Get(uid)
		check(
			entry and entry.state == "Displayed" and entry.slot == 1 and entry.itemId == itemId,
			"добыча не восстановлена"
		)
		check(countUid(uid) == 1, "дубли добычи после повторного входа")
		local label = (entry :: any).part:FindFirstChild("IncomeLabel")
		check(label ~= nil, "нет надписи дохода после повторного входа")
		coins = DataService.GetData(again).coins
		IncomeService.Handlers.Tick({ again })
		check(
			DataService.GetData(again).coins == coins + IncomeService.Of(itemId),
			"после входа доход не идёт"
		)
		check(waitDogHome(), "пёс не вернулся")
		TimeService.ResetClock()
	end
)

-- ── D48-C: музей на 20 мест, хранилище только владельцу, графика Parts/Mesh ───────────────────────────────────

-- Ловибумы в запас без покупки: только Турбо и Мега — Бум бесплатный и бесконечный (D121).
local function giveLovibums(player: any, kind: string, n: number)
	local lovibums = DataService.Lovibums(player) :: any
	lovibums[kind] = (lovibums[kind] or 0) + n
end

local function stockOf(player: any, kind: string): number
	return CatchRules.Stock(DataService.Lovibums(player), kind)
end

local POWER = GameConfig.Progression.ZoneStrength -- сила, с которой достаёшь до начала зоны n (D122)

-- Старый цикл, D55: у предмета у босса — «Поймать»; бросок в центр существа — попадание, шанс задаёт тест (SetRoll).

local CG = GameConfig.Catch.Game

-- Ждать, пока сервер разрешит следующий бросок (полёт и сеть / побег видны всем).
local function waitReady(player: any)
	local a = CatchService.Handlers.Active(player)
	while a and workspace:GetServerTimeNow() < a.session.readyAt + 0.05 do
		task.wait(0.05)
	end
end

-- Жест (как у клиента), который приведёт Ловибум в точку point (на плоскости броска камеры поимки этой мини-игры).
local function gestureTo(a: any, point: Vector3): any
	local look = a.camera.LookVector
	local plane = Vector3.new(look.X, 0, look.Z).Unit
	return CatchThrow.GestureFor(a.camera, point - plane * (point - a.stage):Dot(plane))
end

-- Бросок Ловибума kind жестом: в центр существа в момент прилёта (hit) или мимо кольца; время отпускания — сейчас.
-- Клиент шлёт только жест — точку прилёта считает сервер (CatchThrow.Aim).
local function throw(player: any, kind: string, hit: boolean)
	local a = CatchService.Handlers.Active(player)
	check(a, player.Name .. ": поимка не идёт")
	local t = workspace:GetServerTimeNow()
	local center = CatchService.Handlers.CenterAt(a.target, t + CG.FlightTime)
	local factor = if a.session.tutorial then GameConfig.Catch.Tutorial.CircleFactor else 1
	-- мимо — вбок, в сторону места (уклонившееся существо уже в стороне: туда область броска может не дотянуться)
	local side = if (center - a.stage):Dot(a.camera.RightVector) > 0 then -1 else 1
	local away = a.camera.RightVector * side * (CG.Circle.Max * a.target.params.scale * factor + 0.5)
	local g = gestureTo(a, if hit then center else center + away)
	check(g, player.Name .. ": жест для броска не нашёлся")
	CatchService.Handlers.Action(player, "Throw", kind, g, t)
end

-- Встать у существа в слоте и начать поимку (Ловибумы уровня даются заранее).
local function beginCatch(player: any, boss: number, slot: number): boolean
	local _, part = BossLootService.SlotItem(boss, slot)
	check(part, ("босс %d, слот %d пуст"):format(boss, slot))
	local home = (part :: BasePart):GetAttribute("Home") :: CFrame
	player:MoveTo(home.Position + Vector3.new(0, 3, -5))
	return CatchService.Begin(player, boss, slot)
end

-- Боссы 4 и 5 дерутся (босс 5 — с 2026-11-24, в Studio), поэтому «без боя» — на примере босса 6.
test(
	"Без боя (босс 6, тестовый режим): поимка — и в руки, слот пуст до рассвета, экспонат помнит босса",
	function(A, B)
		local shifted = ensureDay()
		BossLootService.Handlers.Refresh()
		local entry = bossSlots()[6][1]
		local uid = entry.uid :: string
		local part = (ItemRegistry.Get(uid) :: any).part
		A:MoveTo(part.Position + Vector3.new(0, 0, -3))
		CarryService.Handlers.Pickup(A, uid)
		local stillThere = ItemRegistry.Get(uid).state == "AtBoss"
		giveLovibums(A, "Mega", 3)
		CatchService.Handlers.SetRoll(0)
		local started = beginCatch(A, 6, 1)
		if started then
			throw(A, "Mega", true)
			waitUntil(function()
				return ItemRegistry.GetCarriedBy(A) == uid
			end, CG.FlightTime + CG.CaptureTime + 3)
		end
		CatchService.Handlers.SetRoll(nil)
		local taken = ItemRegistry.GetCarriedBy(A) == uid
		local emptied = entry.uid == nil
		B:MoveTo(part.Position + Vector3.new(0, 0, 3))
		BossLootService.Handlers.Take(B, 6, 1)
		local bEmpty = ItemRegistry.GetCarriedBy(B) == nil and not CatchService.IsCatching(B)
		if shifted then
			TimeService.ResetClock()
		end
		check(stillThere, "предмет у босса подняли обычным «Поднять»")
		check(started, "поимка не началась: " .. table.concat(A:Notices(), "; "))
		check(
			taken and ItemRegistry.Get(uid).boss == 6,
			"A не получил пойманное в тестовом режиме"
		)
		check(stockOf(A, "Mega") == 2, "Ловибум не списан")
		check(
			part:GetAttribute("Home") == nil and part:GetAttribute("CatchMode") == nil,
			"у пойманного остались атрибуты босса"
		)
		check(emptied and bEmpty, "слот не опустел или B что-то получил")
		local plotA = plotOf(A)
		near(A, plotA.showcases[1])
		MuseumService.Handlers.Display(A, plotA, 1)
		local record = DataService.GetData(A).items[uid]
		check(
			record and record.boss == 6 and record.source == "boss",
			"в профиле нет босса-источника"
		)
		BossLootService.Handlers.Refresh()
		check(entry.uid ~= nil, "слот не заполнен на рассвете")
		check(
			ItemRegistry.Get(uid).state == "Displayed",
			"рассвет тронул выставленный экспонат"
		)
	end
)

test("Без боя поймать нельзя вне тестового режима Studio (босс 6)", function(A)
	local shifted = ensureDay() -- ночью отказ был бы «ночь», а не «нет боя»
	BossLootService.Handlers.Refresh()
	local uid = bossSlots()[6][1].uid :: string
	A:MoveTo((ItemRegistry.Get(uid) :: any).part.Position + Vector3.new(0, 0, -3))
	giveLovibums(A, "Turbo", 1)
	local saved = GameConfig.Bosses.FreeTakeInStudio
	GameConfig.Bosses.FreeTakeInStudio = false
	local ok, err = pcall(BossLootService.Handlers.Take, A, 6, 1)
	GameConfig.Bosses.FreeTakeInStudio = saved
	check(ok, tostring(err))
	check(ItemRegistry.Get(uid).state == "AtBoss" and ItemRegistry.GetCarriedBy(A) == nil, "забрал без боя")
	check(not CatchService.IsCatching(A), "поимка у босса без боя началась")
	check(
		A:WasNotified("has no fight yet"),
		"нет сообщения «у этого босса пока нет боя»"
	)
	check(stockOf(A, "Turbo") == 1, "Ловибум списан без броска")
	if shifted then
		TimeService.ResetClock()
	end
end)

-- ── Магазин Ловибумов (D121), поимка и бой старого цикла (D55) ─────────────────────────────────────────────────────────

local function waitCatchEnd(player: any, timeout: number): boolean
	return waitUntil(function()
		return not CatchService.IsCatching(player)
	end, timeout)
end

test(
	"D121 магазин: набор ×3 по цене зоны, куда достаёт сила; без списания отказано — Бум, чужой вид, цена выросла, монет меньше, запас больше 9, поимка",
	function(A)
		local Catch = GameConfig.Catch
		local data = DataService.GetData(A)
		local function priceOf(kind: string): number
			return CatchRules.Price(ThrowRules.ReachZone(data.strength), kind) :: number
		end
		-- запрос клиента: seen — цена, которую видит игрок; пауза — между покупками (BuyGap) и лимит запросов
		local function buy(kind: any, seen: any)
			task.wait(Catch.BuyGap + 0.1)
			A:ClearSent()
			ShopService.Handlers.Action(A, "Buy", kind, seen)
		end
		local function refused(why: string, kind: any, seen: any, reason: string)
			local coins, turbo, mega = data.coins, stockOf(A, "Turbo"), stockOf(A, "Mega")
			buy(kind, seen)
			check(
				data.coins == coins and stockOf(A, "Turbo") == turbo and stockOf(A, "Mega") == mega,
				why .. ": монеты или запас изменились"
			)
			check(A:WasNotified(reason), why .. ": не та причина — " .. table.concat(A:Notices(), "; "))
		end
		-- набор — ровно PerBuy штук за цену один раз; цена — зоны, куда достаёт сила
		data.coins = 1e8
		for _, zone in { 1, 5 } do
			data.strength = POWER[zone]
			for _, kind in { "Turbo", "Mega" } do
				local coins, stock, price = data.coins, stockOf(A, kind), priceOf(kind)
				check(
					price == Catch.ZonePrice[zone] * Catch.KindPrice[kind],
					("%s, сила зоны %d: цена %s"):format(kind, zone, tostring(price))
				)
				buy(kind, price)
				check(
					stockOf(A, kind) == stock + Catch.PerBuy and data.coins == coins - price,
					("%s, сила зоны %d: не набор за одну цену"):format(kind, zone)
				)
				check(A:WasNotified("Shop.Bought"), kind .. ": нет уведомления о покупке")
				check(A:GetAttribute("Coins") == data.coins, "атрибут Coins не обновился")
				local sync = lastSent(A, Remotes.Names.LovibumsChanged)
				check(
					sync and sync.coins == data.coins and sync.lovibums[kind] == stock + Catch.PerBuy,
					"запас и монеты не ушли клиенту"
				)
			end
		end
		-- Бум бесплатный: не продаётся, выстрел его не тратит, возврат не копит
		refused("Бум", "Boom", 0, "Boom is free")
		check(
			DataService.SpendLovibum(A, "Boom")
				and DataService.RefundLovibum(A, "Boom")
				and DataService.Lovibums(A).Boom == nil,
			"Бум попал в запас"
		)
		for _, kind in { "Ultra", 1 :: any, {} :: any } do
			refused("чужой вид " .. tostring(kind), kind, 1e9, "No such Catchaboom")
		end
		refused("без вида", nil, 1e9, "No such Catchaboom")
		-- сила выросла, а окно показывает прежнюю цену (или прислали мусор) — «Price changed»
		local price = priceOf("Turbo")
		for _, seen in { Catch.ZonePrice[1], price - 1, price + 0.5, 0 / 0, tostring(price) :: any } do
			refused("увиденная цена " .. tostring(seen), "Turbo", seen, "Price changed")
		end
		refused("без цены", "Turbo", nil, "Price changed")
		-- монет меньше цены на 1 — отказ; ровно цена — можно; увиденная цена выше — списывается настоящая
		data.coins = price - 1
		refused("не хватает монет", "Turbo", price, "Not enough coins")
		data.coins = price
		buy("Turbo", price * 2)
		check(
			data.coins == 0 and stockOf(A, "Turbo") == Catch.MaxStock,
			"ровно на цену набора не купил"
		)
		-- запас одного вида — не больше MaxStock: набор, который не влезает целиком, не продаётся
		data.coins = 1e8
		refused("запас полон", "Turbo", price, "Catch.MaxOfKind")
		check(DataService.SpendLovibum(A, "Turbo"), "Турбо не списался")
		check(stockOf(A, "Turbo") == Catch.MaxStock - 1, "расход не по одной штуке")
		refused("запас без одного полон", "Turbo", price, "Catch.MaxOfKind")
		-- поимка старого цикла закрывает магазин
		local isCatching = ShopService.IsCatching
		ShopService.IsCatching = function()
			return true
		end
		local ok, err = pcall(refused, "во время поимки", "Mega", priceOf("Mega"), "while you're catching")
		ShopService.IsCatching = isCatching
		check(ok, tostring(err))
	end
)

test(
	"D121 магазин: двойное нажатие — одна покупка, после паузы — второй набор; запас и монеты сохраняются после входа",
	function(A, _B, ctx)
		local Catch = GameConfig.Catch
		local data = DataService.GetData(A)
		local price = CatchRules.Price(ThrowRules.ReachZone(data.strength), "Mega") :: number
		data.coins = price * 10
		for _ = 1, 4 do -- двойное нажатие или подделка в цикле
			ShopService.Handlers.Action(A, "Buy", "Mega", price)
		end
		check(
			stockOf(A, "Mega") == Catch.PerBuy and data.coins == price * 9,
			("из 4 запросов подряд выдано %d шт., монет %d"):format(
				stockOf(A, "Mega"),
				data.coins
			)
		)
		task.wait(1.1) -- пауза BuyGap и лимит запросов
		ShopService.Handlers.Action(A, "Buy", "Mega", price)
		check(
			stockOf(A, "Mega") == Catch.PerBuy * 2 and data.coins == price * 8,
			"после паузы второй набор не куплен"
		)
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл снова")
		check(
			stockOf(again, "Mega") == Catch.PerBuy * 2 and DataService.GetData(again).coins == price * 8,
			"купленные Ловибумы или монеты не сохранились"
		)
	end
)

test(
	"D55 поимка: три неудачи — побег, босс свободен для второго; у первого пауза 10 с только у этого босса",
	function(A, B)
		local shifted = ensureDay()
		check(waitBossHome(1), "пёс не дома")
		BossLootService.Handlers.Refresh()
		giveLovibums(A, "Turbo", 3)
		local uid = BossLootService.SlotItem(1, 2)
		check(beginCatch(A, 1, 2), "поимка не началась: " .. table.concat(A:Notices(), "; "))
		check(A:GetAttribute("Catching") == 1, "нет атрибута Catching")
		local part = (ItemRegistry.Get(uid :: string) :: any).part
		check(part:GetAttribute("CatchMode") == "Catch", "существо не в режиме мини-игры")
		check(not BossLootService.IsOpen(1), "подсказки у босса не выключены")
		for i = 1, 3 do
			waitReady(A)
			throw(A, "Turbo", false)
			check(stockOf(A, "Turbo") == 3 - i, ("бросок %d не списал Ловибум"):format(i))
		end
		check(
			waitCatchEnd(A, CG.FlightTime + CG.CaptureTime + 4),
			"мини-игра не кончилась после трёх бросков"
		)
		check(BossLootService.SlotItem(1, 2) == uid, "существо ушло со слота")
		check(part:GetAttribute("CatchMode") == "Flee", "существо не убегает")
		check(BossLootService.IsOpen(1), "босс не освободился")
		local left = CatchRules.PauseLeft(CatchService.Handlers.Pauses(), A.UserId, 1, workspace:GetServerTimeNow())
		check(left > 5 and left <= CG.FailPause, ("пауза у этого босса %.1f с"):format(left))
		check(
			CatchRules.PauseLeft(CatchService.Handlers.Pauses(), A.UserId, 2, workspace:GetServerTimeNow()) == 0,
			"пауза у другого босса"
		)
		-- второй игрок начинает сразу, первый — нет
		check(beginCatch(B, 1, 3), "B не начал поимку сразу: " .. table.concat(B:Notices(), "; "))
		CatchService.Handlers.Action(B, "Leave")
		giveLovibums(A, "Turbo", 1)
		check(not beginCatch(A, 1, 3), "A начал поимку в паузе")
		check(A:WasNotified("Catch.OnAlert"), "A не сказали про паузу")
		if shifted then
			TimeService.ResetClock()
		end
	end
)

test(
	"D74 поимка → без боя: существо сразу в руках (без этажа и катсцены, D101 шаг 4); D100: редкость особи (у предмета босса — вида) на постаменте, в доходе и после входа",
	function(A, _B, ctx)
		ensureDay()
		check(waitBossHome(1), "пёс не дома")
		BossLootService.Handlers.Refresh()
		giveLovibums(A, "Turbo", 2)
		local uid = BossLootService.SlotItem(1, 1) :: string
		local itemId = ItemRegistry.Get(uid).itemId
		local def = Items[itemId]
		CatchService.Handlers.SetRoll(0)
		check(beginCatch(A, 1, 1), "поимка не началась")
		throw(A, "Turbo", true)
		local part = (ItemRegistry.Get(uid) :: any).part
		local carried = waitUntil(function()
			return ItemRegistry.GetCarriedBy(A) == uid
		end, CG.FlightTime + CG.CaptureTime + 3)
		CatchService.Handlers.SetRoll(nil)
		check(carried, "после поимки существо не в руках")
		check(
			BattleService.Handlers.FightOf(A) == nil and not BattleService.InBattle(A),
			"после поимки начался бой"
		)
		local entry = ItemRegistry.Get(uid)
		local own = Rarities.Normalize(def.rarity) -- D100: у предмета босса редкость особи — редкость вида
		check(
			ItemRegistry.RarityOf(entry) == own and entry.rarity == nil,
			"редкость особи предмета босса не та: " .. tostring(entry.rarity)
		)
		check(part:GetAttribute("Rarity") == own, "редкости особи нет на предмете")
		check(
			part:GetAttribute("Home") == nil and part:GetAttribute("CatchMode") == nil,
			"в руках — атрибуты босса"
		)
		check(stockOf(A, "Turbo") == 1, "Ловибумы посчитаны неверно")
		check(BossLootService.SlotItem(1, 1) == nil, "слот не опустел до рассвета")
		check(
			BossLootService.IsOpen(1) and not BattleService.Busy(1),
			"после поимки босс остался занят"
		)
		-- доход особи без зоны поимки — по родной зоне вида (D122)
		local rich = IncomeService.Of(itemId)
		local expected = math.max(1, math.floor(ThrowRules.RarityIncome(ThrowRules.NativeZone(itemId), own) + 0.5))
		check(rich == expected, ("доход особи %s, ждали %s"):format(tostring(rich), tostring(expected)))
		check(
			IncomeService.Of(itemId, "Golden") == IncomeService.Of(itemId, "Common"),
			"чужой ключ редкости — не Обычный"
		)
		-- постамент: редкость уходит в профиль, доход идёт с множителем
		local plotA = plotOf(A)
		near(A, plotA.showcases[1])
		MuseumService.Handlers.Display(A, plotA, 1)
		entry = ItemRegistry.Get(uid)
		check(
			entry.state == "Displayed" and ItemRegistry.RarityOf(entry) == own,
			"на постаменте редкость особи потерялась"
		)
		local record = DataService.GetData(A).items[uid]
		check(record and record.floor == nil, "в профиле осталась редкость этажа")
		local coins = DataService.GetData(A).coins
		IncomeService.Handlers.Tick({ A })
		check(
			DataService.GetData(A).coins == coins + rich,
			"доход с множителем редкости не начислен"
		)
		check(A:GetAttribute("Income") == rich, "атрибут Income без множителя редкости")
		-- хранилище и обратно: редкость та же
		InventoryService.Handlers.StoreDisplayed(A, plotA, 1)
		check(
			ItemRegistry.RarityOf(ItemRegistry.Get(uid)) == own,
			"в хранилище редкость особи потерялась"
		)
		-- повторный вход: редкость восстановлена из профиля
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл повторно")
		entry = ItemRegistry.Get(uid)
		check(
			entry and entry.itemId == itemId and ItemRegistry.RarityOf(entry) == own,
			"после входа редкость особи не восстановлена"
		)
		check(
			entry.state == "Stored" and countUid(uid) == 0,
			"после входа существо не в хранилище или есть дубль"
		)
		check(waitBossHome(1), "пёс не вернулся")
		TimeService.ResetClock()
	end
)

-- D75, D121, бросок вдаль: игрок в пушке (D102 — встал на полосу броска, пушка появилась у него), случайные числа по
-- очереди (редкость, у Меги — вторая редкость, предмет, босс), ветер — свой (без него тест задаёт 0), шкала с заданным
-- началом (phase 0.5 — бегунок вверху шкалы: идеально; 0 — внизу). Сила ровно на пороге зоны n (POWER[n]) и идеальное
-- нажатие — бросок в зону n.
local function onPad(player: any, x: number?)
	ThrowService.Shown(player) -- прошлый бросок показа не ждёт (D128): иначе посадка отказана
	if ThrowService.InCannon(player) then
		return
	end
	local edge = MapLayout.ThrowEdge
	player:MoveTo(Vector3.new(x or 0, MapLayout.Heights.Ground + 3, (edge.z0 + edge.z1) / 2))
	ThrowService.Board(player) -- отказ (руки заняты, ночь) — проверяют сами тесты по Start
end

-- Пушка игрока на полосе (D102; исчезающие — не в счёт).
local function cannonOf(player: any): Model?
	for _, model in CollectionService:GetTagged(Cannon.Tag) do
		if model:GetAttribute("OwnerUserId") == player.UserId and model:GetAttribute("Vanish") == nil then
			return model :: Model
		end
	end
	return nil
end

local function throwRolls(...: number)
	local rolls, i = { ... }, 0
	ThrowService.ForceWind = 0
	ThrowService.Random = function()
		i += 1
		return rolls[i] or 0.5
	end
end

-- Бросок Ловибумом вида kind: perfect — идеальное нажатие (иначе низ шкалы), wind — ветер, м (false — случайный, как в
-- игре); возвращает событие результата.
local function throwOnce(player: any, kind: string, perfect: boolean, wind: (number | boolean)?, hatch: number?): any
	ThrowService.Scale = { period = 2, phase = if perfect then 0.5 else 0 }
	ThrowService.ForceWind = if wind == false then nil else (wind or 0) :: number
	ThrowService.HatchScale = hatch or 0 -- D130: вылупление — в своём тесте, остальным доход нужен сразу
	player:ClearSent()
	onPad(player)
	check(
		ThrowService.Start(player, kind),
		"бросок не начался: " .. table.concat(player:Notices(), "; ")
	)
	check(ThrowService.Press(player, workspace:GetServerTimeNow()), "нажатие не принято")
	local strength = DataService.GetData(player).strength
	ThrowService.Handlers.Land(player) -- полёт не ждём: сразу в месте покоя
	DataService.GetData(player).strength = strength -- сила за полёт (D131) — в своём тесте: здесь она сдвигала бы зону
	local result = lastSent(player, Remotes.Names.ThrowResult)
	check(result, "нет события результата: " .. table.concat(player:Notices(), "; "))
	return result
end

local function throwCleanup()
	ThrowService.Handlers.Reset() -- никто не остаётся в пушке и в полёте
	ThrowService.Random, ThrowService.Scale, ThrowService.ForceWind = nil, nil, nil
	ThrowService.HatchScale = 1
	AnnounceService.Audience, AnnounceService.Publish = nil, nil
	AnnounceService.Reset()
end

test(
	"D101 объявления: босс — всем на сервере и одним сообщением на все серверы, не чаще положенного; свой сервер по метке; этажей нет",
	function(A, B)
		ensureDay()
		local published: { any } = {}
		local ok, err = pcall(function()
			AnnounceService.Reset()
			AnnounceService.Audience = function()
				return { A, B }
			end
			AnnounceService.Publish = function(payload)
				table.insert(published, payload)
			end
			check(
				(AnnounceService :: any).FloorWon == nil and (AnnounceService :: any).Text == nil,
				"объявление этажа осталось"
			)
			A:ClearSent()
			B:ClearSent()
			AnnounceService.BossWon(A, 2)
			local text = Loc.English(AnnounceService.BossText(A.Name, 2))
			check(
				A:WasNotified(text) and B:WasNotified(text),
				"босс не объявлен всем на сервере"
			)
			check(
				#published == 1 and published[1].boss == 2 and published[1].name == A.Name,
				"босс не ушёл на другие серверы одним сообщением"
			)
			-- своё сообщение, вернувшееся с другого сервера, — не второй раз (метка сервера, не JobId: в Studio он пуст)
			B:ClearSent()
			check(
				not AnnounceService.Receive(published[1]),
				"своё объявление показано второй раз"
			)
			AnnounceService.BossWon(A, 2)
			check(
				#published == 1,
				"второй босс подряд опубликован (ограничение частоты)"
			)
			-- этаж с другого сервера (старый формат) не принимается
			AnnounceService.Reset()
			check(
				not AnnounceService.Receive({ name = "Гость", rarity = "Diamond", job = "другой" }),
				"принят этаж с другого сервера"
			)
			check(
				not AnnounceService.Receive({ name = string.rep("я", 60), boss = 1, job = "x" }),
				"принято длинное имя"
			)
			check(
				not AnnounceService.Receive("мусор") and not AnnounceService.Receive({ name = 5 }),
				"принят мусор"
			)
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D75 бросок: шкала на времени сервера, Бум не тратится (D121), капсула в руках с редкостью особи и зоной поимки (D100, D122), рекорд, продажа из рук",
	function(A, _B)
		ensureDay()
		local ok, err = pcall(function()
			onPad(A)
			local data = DataService.GetData(A)
			data.strength = 0
			local coins = data.coins
			throwRolls(0.1, 0, 0.9) -- Common, первый предмет зоны, не босс
			local result = throwOnce(A, "Boom", true)
			check(
				next(DataService.Lovibums(A)) == nil,
				"Бум попал в запас (D121: он бесплатный)"
			)
			check(result.quality == 1 and result.zone == 1, "идеальное нажатие, зона 1")
			check(
				result.distance == ThrowRules.Shot(0, 1, "Boom", 0).total and result.distance == Throw.Distance.Perfect,
				"дальность не по правилам: " .. tostring(result.distance)
			)
			check(result.rarity == "Common" and result.floor == nil and not result.sold, "награда не та")
			check(
				math.abs(result.luck - ThrowRules.Luck(result.depth, 1)) < 1e-9 and result.luck > 1,
				"удача по глубине"
			)
			check(result.oneIn == ThrowRules.OneIn(result.chance) and result.chance > 0, "«1 из N»")
			-- D100: «1 из N» — шанс редкости особи (вид — любой из коллекции биома)
			check(
				math.abs(result.chance - ThrowRules.Chance(1, result.luck, "Boom", "Common", 1)) < 1e-9,
				"«1 из N» не по редкости особи"
			)
			check(
				result.record == false and A:GetAttribute("ThrowRecord") == result.distance,
				"первый бросок: рекорд записан, «NEW RECORD!» нет (D125)"
			)
			check(DataService.Throw(A).record == result.distance, "рекорд не в профиле")
			local uid = ItemRegistry.GetCarriedBy(A)
			local entry = uid and ItemRegistry.Get(uid)
			check(entry and uid == result.uid, "капсула не в руках")
			check(
				entry.itemId == result.itemId and Items[entry.itemId].boss == 1,
				"существо не из набора зоны 1"
			)
			check(
				entry.rarity == "Common" and entry.boss == 1 and entry.zone == 1,
				"редкость особи, биом или зона не записаны"
			)
			check(
				entry.part:GetAttribute("Rarity") == "Common",
				"редкости особи нет на предмете"
			)
			local flight = lastSent(A, Remotes.Names.ThrowFlight)
			check(
				flight and flight.user == A.UserId and flight.zone == 1 and flight.name == A.Name,
				"полёт не разослан"
			)
			-- руки заняты — второй бросок не начинается
			A:ClearSent()
			check(
				not ThrowService.Start(A, "Boom") and A:WasNotified("hands are full"),
				"бросок с занятыми руками"
			)
			-- продажа капсулы из рук: доход особи за SellSeconds секунд
			local price = ThrowRules.SellPrice(ThrowRules.RarityIncome(1, "Common"))
			check(result.price == price, "цена продажи в событии")
			check(ThrowService.SellCarried(A), "капсула не продалась")
			check(
				ItemRegistry.GetCarriedBy(A) == nil and ItemRegistry.Get(uid) == nil,
				"после продажи капсула осталась"
			)
			check(data.coins == coins + price, "монеты за продажу")
			check(not ThrowService.SellCarried(A), "продажа пустых рук")
			-- край шкалы и подделанный момент нажатия: точность 0, не больше идеала
			throwRolls(0.1, 0, 0.9)
			ThrowService.Scale = { period = 2, phase = 0 }
			A:ClearSent()
			onPad(A)
			check(ThrowService.Start(A, "Boom"), "второй бросок не начался")
			local session = ThrowService.Handlers.Session(A)
			local state = lastSent(A, Remotes.Names.ThrowState)
			check(
				session and state and state.period == 2 and state.at == session.startedAt and state.kind == "Boom",
				"шкала не отправлена"
			)
			check(
				ThrowService.Press(A, workspace:GetServerTimeNow() + 100),
				"нажатие «из будущего» не принято"
			)
			ThrowService.Handlers.Land(A)
			local second = lastSent(A, Remotes.Names.ThrowResult)
			check(
				second and second.quality < 0.2,
				"подделанный момент дал точность " .. tostring(second and second.quality)
			)
			check(
				second.distance < result.distance and second.record == false,
				"подделка побила рекорд"
			)
			check(not ThrowService.Press(A, 0), "повторное нажатие после броска")
			ThrowService.SellCarried(A)
			-- отказы: не у края обрыва, чужой вид, мусор
			A:MoveTo(MapLayout.ThrowSpot + Vector3.new(200, 3, 0))
			A:ClearSent()
			check(
				not ThrowService.Start(A, "Boom") and A:WasNotified("strip"),
				"бросок не из пушки (D102: пушка — у полосы)"
			)
			onPad(A)
			for _, kind in { "Нет", 1 :: any, 0 / 0 :: any, {} :: any } do
				A:ClearSent()
				check(
					not ThrowService.Start(A, kind) and A:WasNotified("No such Catchaboom"),
					"чужой вид: " .. tostring(kind)
				)
			end
			-- зона трассы = ступень биома (D86): зона 4 — Свалка IV; её удача, шансы и доход — в награде
			data.strength = POWER[4]
			throwRolls(0.1, 0, 0.9)
			local deep = throwOnce(A, "Boom", true)
			check(
				deep.zone == 4
					and deep.biome == 1
					and deep.stage == 4
					and math.abs(deep.luck - ThrowRules.Luck(deep.depth, 4)) < 1e-9,
				("сила порога зоны 4: зона %s, биом %s, ступень %s, удача %s"):format(
					tostring(deep.zone),
					tostring(deep.biome),
					tostring(deep.stage),
					tostring(deep.luck)
				)
			)
			check(
				math.abs(deep.chance - ThrowRules.Chance(1, deep.luck, "Boom", deep.rarity, 4)) < 1e-9,
				"Свалка IV: «1 из N» не по редкости особи"
			)
			-- D122: зона поимки хранится в записи и даёт доход и цену
			entry = deep.uid and ItemRegistry.Get(deep.uid)
			check(
				entry ~= nil and entry.zone == 4 and entry.part and entry.part:GetAttribute("CaughtZone") == 4,
				"зона 4 не записана в награду"
			)
			check(
				deep.income == IncomeService.Of(deep.itemId, deep.rarity, 4)
					and deep.income > IncomeService.Of(deep.itemId, deep.rarity, 1),
				("доход зоны 4: %s"):format(tostring(deep.income))
			)
			check(
				deep.price == ThrowRules.SellPrice(deep.income),
				"цена продажи — не от зоны поимки"
			)
			coins = data.coins
			ThrowService.SellCarried(A)
			check(data.coins == coins + deep.price, "продано не по цене зоны поимки")
			-- восстановление из профиля сохраняет зону; нечитаемая — родная зона вида
			local known = ItemRegistry.Restore("d122-zone-7", deep.itemId, A.UserId, "storage", nil, nil, "Epic", 7)
			local broken = ItemRegistry.Restore("d122-zone-99", deep.itemId, A.UserId, "storage", nil, nil, "Gold", 99)
			check(
				known
					and broken
					and ItemRegistry.Get("d122-zone-7").zone == 7
					and ItemRegistry.Get("d122-zone-99").zone == nil,
				"зона из профиля"
			)
			-- D100: редкость особи из профиля; чужой ключ (прежний этаж) — редкость вида
			check(
				ItemRegistry.Get("d122-zone-7").rarity == "Epic" and ItemRegistry.Get("d122-zone-99").rarity == nil,
				"редкость особи из профиля"
			)
			ItemRegistry.Unload("d122-zone-7")
			ItemRegistry.Unload("d122-zone-99")
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D121 дальность: сила + нажатие + ветер + Турбо, слагаемые сходятся; не меньше 10 м; новичку нажатие мягче (D125); дальше конца карты — зона 12, лишнее в удачу; место покоя — в зоне итога; «NEW RECORD!» — не с первого броска",
	function(A)
		ensureDay()
		local ok, err = pcall(function()
			local D = Throw.Distance
			local data = DataService.GetData(A)
			local root = A.Character.PrimaryPart :: BasePart
			giveLovibums(A, "Turbo", 2)
			-- выстрел при силе strength и ветре wind; проверяет строку итога, зону и удачу
			local function shoot(label: string, kind: string, strength: number, perfect: boolean, wind: number): any
				ThrowService.SellCarried(A) -- руки свободны для следующего броска
				data.strength = strength
				throwRolls(0.1, 0, 0.9)
				local best = DataService.Throw(A).record
				local result = throwOnce(A, kind, perfect, wind)
				local shot = result.shot
				check(
					result.record == (best > 0 and result.distance > best),
					("%s: «NEW RECORD!» — %s при рекорде %s"):format(
						label,
						tostring(result.record),
						tostring(best)
					)
				)
				check(
					shot.power == math.floor(ThrowRules.PowerMetres(strength) + 0.5)
						and shot.turbo == Throw.Kinds[kind].Metres
						and shot.wind == wind,
					label .. ": слагаемые не те"
				)
				check(
					result.distance == shot.total
						and shot.total == math.max(D.Min, shot.power + shot.press + shot.turbo + shot.wind),
					("%s: слагаемые не сходятся с итогом %s"):format(
						label,
						tostring(result.distance)
					)
				)
				local zone, _, extra = ThrowRules.Landing(result.distance)
				check(
					result.zone == zone and FlightPath.ZoneAt(root.Position.Z) == zone,
					("%s: %s м, зона %s, место покоя в зоне %s"):format(
						label,
						tostring(result.distance),
						tostring(result.zone),
						tostring(FlightPath.ZoneAt(root.Position.Z))
					)
				)
				check(
					math.abs(result.luck - ThrowRules.Luck(result.depth, result.stage, extra)) < 1e-9,
					label .. ": удача не по месту покоя"
				)
				return result
			end
			-- сила ровно на пороге зоны и PERFECT; ветер и Турбо — сверху
			for _, zone in { 1, 3, 6, 9, ThrowRules.Zones } do
				local result = shoot("порог зоны " .. zone, "Boom", POWER[zone], true, 0)
				check(
					result.zone == zone and result.distance == ThrowRules.Mark(zone) + D.Perfect,
					("порог зоны %d: %s м"):format(zone, tostring(result.distance))
				)
			end
			local calm = ThrowRules.Mark(6) + D.Perfect
			check(
				shoot("попутный ветер", "Boom", POWER[6], true, 37).distance == calm + 37,
				"ветер не прибавился"
			)
			check(
				shoot("Турбо против ветра", "Turbo", POWER[6], true, -85).distance
					== calm + Throw.Kinds.Turbo.Metres - 85,
				"Турбо или встречный ветер посчитаны неверно"
			)
			-- новичок: слабое нажатие метры не отнимает; с 200 м силы (порог зоны 3) — прежние точки
			local weak = shoot("новичок, низ шкалы", "Boom", 0, false, 0)
			check(
				weak.shot.press >= 10 and weak.shot.press < 20 and not weak.shot.least,
				"новичок: низ шкалы — " .. tostring(weak.shot.press)
			)
			local strong = shoot("сила 200 м, низ шкалы", "Boom", POWER[3], false, 0)
			check(strong.shot.press < -100, "сила 200 м: низ шкалы — " .. tostring(strong.shot.press))
			-- меньше минимума не бывает
			local least = shoot("низ шкалы против ветра", "Boom", 0, false, -2 * D.Wind)
			check(least.distance == D.Min and least.shot.least == true and least.zone == 1, "не минимум")
			-- дальше конца карты: последняя зона, лишние метры (не больше ExtraMax) — в удачу
			local far = shoot("дальше карты", "Turbo", POWER[ThrowRules.Zones + 1], true, 2 * D.Wind)
			check(
				far.distance > ThrowRules.MapEnd + D.ExtraMax and far.zone == ThrowRules.Zones,
				("дальше карты: %s м, зона %s"):format(tostring(far.distance), tostring(far.zone))
			)
			check(
				math.abs(far.luck - ThrowRules.Luck(far.depth, far.stage) * (1 + D.ExtraLuck * D.ExtraMax / D.Zone))
					< 1e-9,
				"лишние метры не ушли в удачу"
			)
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D121 Мега: две редкости — остаётся лучшая, в любом порядке; «1 из N» — по двум розыгрышам; тратится одна",
	function(A)
		ensureDay()
		local ok, err = pcall(function()
			AnnounceService.Audience = function()
				return { A }
			end
			DataService.GetData(A).strength = POWER[4]
			giveLovibums(A, "Mega", 2)
			for i, rolls in { { 0.1, 0.9999 }, { 0.9999, 0.1 } } do
				throwRolls(rolls[1], rolls[2], 0.6, 0.9)
				local result = throwOnce(A, "Mega", true)
				check(
					result.rarity == ThrowRules.RollCreature(1, result.luck, 4, 0.9999) and result.rarity ~= "Common",
					"осталась не лучшая: " .. tostring(result.rarity)
				)
				check(
					result.itemId == ThrowRules.RollItem(4, 0.6) and result.boss == nil,
					"вторая редкость сбила очередь: вид и босс не те"
				)
				check(
					math.abs(result.chance - ThrowRules.Chance(1, result.luck, "Mega", result.rarity, 4)) < 1e-9,
					"«1 из N» не по двум розыгрышам"
				)
				check(
					result.shot.turbo == 0 and stockOf(A, "Mega") == 2 - i,
					"Мега добавила метры или не списана"
				)
				ThrowService.Shown(A)
				ThrowService.SellCarried(A)
			end
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D121 нет Турбо и Меги: заряжен Бум и строка игроку; есть — заряжен выбранный и тратится по одному",
	function(A)
		ensureDay()
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			for _, kind in { "Turbo", "Mega" } do
				onPad(A)
				A:ClearSent()
				check(ThrowService.Start(A, kind), kind .. ": заряд не начался")
				check(
					ThrowService.Handlers.Session(A).kind == "Boom"
						and lastSent(A, Remotes.Names.ThrowState).kind == "Boom",
					kind .. ": заряжен не Бум"
				)
				check(
					A:WasNotified("Throw.NoneLeft"),
					kind .. ": игроку не сказали, что вид кончился"
				)
				ThrowService.Cancel(A)
				giveLovibums(A, kind, 2)
				throwRolls(0.1, 0.1, 0.9, 0.9) -- и у Меги (вторая редкость), и у Турбо последнее число — не босс
				local result = throwOnce(A, kind, true)
				check(result.kind == kind and not A:WasNotified("Throw.NoneLeft"), kind .. ": выстрел не им")
				check(stockOf(A, kind) == 1, kind .. ": списан не один")
				ThrowService.SellCarried(A)
			end
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D122 счётчик босса: копит шанс ступени; дошёл до конца — босс точно и счётчик пуст; отказ реестра возвращает Ловибум, рекорд, босса, крышу и счётчик",
	function(A)
		ensureDay()
		local transition = ItemRegistry.Transition
		local ok, err = pcall(function()
			AnnounceService.Audience = function()
				return { A }
			end
			AnnounceService.Publish = function() end
			local data = DataService.GetData(A)
			local function meter(biome: number): number
				return DataService.Throw(A).bossMeter["Z" .. biome] or 0
			end
			local function shoot(zone: number, bossRoll: number): any
				data.strength = POWER[zone]
				throwRolls(0.1, 0, bossRoll)
				local result = throwOnce(A, "Boom", true)
				ThrowService.Shown(A)
				ThrowService.SellCarried(A)
				return result
			end
			-- мимо босса: счётчик биома растёт на шанс ступени зоны
			check(shoot(1, 0.9).boss == nil, "босс выпал при большом числе")
			check(
				math.abs(meter(1) - ThrowRules.BossChance(1)) < 1e-12,
				"счётчик не вырос на шанс зоны 1"
			)
			shoot(4, 0.9)
			check(
				math.abs(meter(1) - ThrowRules.BossChance(1) - ThrowRules.BossChance(4)) < 1e-12 and meter(2) == 0,
				"счётчик биома 1 не вырос на шанс зоны 4"
			)
			-- до единицы не хватает одного шанса — босс точно, каким бы ни было случайное число
			DataService.Throw(A).bossMeter.Z1 = 1 - ThrowRules.BossChance(4)
			local sure = shoot(4, 0.999999)
			local saved = DataService.Throw(A)
			check(
				sure.boss == 1 and saved.bosses.Z1 == 1 and saved.bossZone.Z1 == 4,
				"полный счётчик не дал босса"
			)
			check(
				saved.bossMeter.Z1 == nil and saved.roof == 1,
				"счётчик не сброшен или босс не на крыше"
			)
			-- реестр отказал: выпал бы босс 2 и новый рекорд — всё возвращается как было
			giveLovibums(A, "Turbo", 2)
			data.strength = POWER[6]
			saved.bossMeter.Z2 = 0.4
			local record = saved.record
			onPad(A)
			throwRolls(0.1, 0, 0)
			ThrowService.Scale = { period = 2, phase = 0.5 }
			A:ClearSent()
			check(ThrowService.Start(A, "Turbo"), "заряд не начался")
			ItemRegistry.Transition = function()
				return false
			end
			ThrowService.Press(A, workspace:GetServerTimeNow())
			ItemRegistry.Transition = transition
			saved = DataService.Throw(A)
			check(
				lastSent(A, Remotes.Names.ThrowResult) == nil and A:WasNotified("your Catchaboom is back"),
				"отказ реестра: выстрел состоялся или без сообщения"
			)
			check(stockOf(A, "Turbo") == 2, "Ловибум не вернулся")
			check(
				saved.record == record
					and saved.bossMeter.Z2 == 0.4
					and saved.bosses.Z2 == nil
					and saved.bossZone.Z2 == nil
					and saved.roof == 1,
				"рекорд, счётчик или босс не вернулись"
			)
			check(
				ItemRegistry.GetCarriedBy(A) == nil and not ThrowService.InCannon(A) and not ThrowService.Flying(A),
				"после отказа игрок с капсулой, в пушке или в полёте"
			)
			-- тот же выстрел без отказа: босс, рекорд и списание
			throwRolls(0.1, 0, 0)
			local result = throwOnce(A, "Turbo", true)
			saved = DataService.Throw(A)
			check(
				result.boss == 2 and saved.bossMeter.Z2 == nil and saved.record > record and stockOf(A, "Turbo") == 1,
				"после отказа обычный выстрел не прошёл"
			)
			ThrowService.Shown(A)
			ThrowService.SellCarried(A)
		end)
		ItemRegistry.Transition = transition
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D122 крыша: сам встаёт босс с большим доходом, с меньшим — нет: он сразу продан по цене своей зоны (D125), один раз и не при отказе реестра; доход босса — от лучшей зоны, где он пойман",
	function(A)
		ensureDay()
		local transition = ItemRegistry.Transition
		local ok, err = pcall(function()
			AnnounceService.Audience = function()
				return { A }
			end
			AnnounceService.Publish = function() end
			-- босс из зоны zone; после показа на крыше должен стоять босс биома biome, пойманный в зоне best; price — за
			-- сколько продан (nil — встал на крышу)
			local function win(zone: number, biome: number, best: number, price: number?)
				local data = DataService.GetData(A)
				data.strength = POWER[zone]
				throwRolls(0.1, 0, 0)
				local coins = data.coins
				local result = throwOnce(A, "Boom", true)
				check(result.boss == ThrowRules.Biome(zone), ("зона %d: босс не выпал"):format(zone))
				check(
					result.bossPrice == price and data.coins == coins + (price or 0),
					("зона %d: клиенту цена босса %s, начислено %d, ждали %s"):format(
						zone,
						tostring(result.bossPrice),
						data.coins - coins,
						tostring(price)
					)
				)
				check(
					price == nil or A:GetAttribute("Coins") == data.coins,
					"монеты за босса не на экране"
				)
				ThrowService.Shown(A)
				ThrowService.SellCarried(A)
				local saved = DataService.Throw(A)
				check(
					saved.roof == biome,
					("после босса зоны %d на крыше %s, ждали %d"):format(
						zone,
						tostring(saved.roof),
						biome
					)
				)
				check(
					IncomeService.RoofOf(A) == math.floor(ThrowRules.BossIncome(best) + 0.5),
					("после босса зоны %d доход крыши %s"):format(
						zone,
						tostring(IncomeService.RoofOf(A))
					)
				)
			end
			win(2, 1, 2)
			win(5, 2, 5) -- доход больше — встал сам
			win(4, 2, 5, 702000) -- босс 1 лучше прежнего, но до босса 2 не дотянул: 33 × 30 × 2.364 = 2340 в секунду × 300
			check(DataService.Throw(A).bossZone.Z1 == 4, "лучшая зона босса 1 не записана")
			-- монстра выдать не вышло: выстрела не было — и за босса не заплачено
			local data = DataService.GetData(A)
			local coins = data.coins
			onPad(A)
			throwRolls(0.1, 0, 0)
			ThrowService.Scale = { period = 2, phase = 0.5 }
			check(ThrowService.Start(A, "Boom"), "заряд не начался")
			ItemRegistry.Transition = function()
				return false
			end
			ThrowService.Press(A, workspace:GetServerTimeNow())
			ItemRegistry.Transition = transition
			check(
				data.coins == coins and DataService.Throw(A).bosses.Z1 == 2,
				"отказ реестра, а за босса заплачено или он записан"
			)
			check(ThrowService.SetRoof(A, 1), "свой босс не ставится на крышу")
			win(1, 1, 4, 212700) -- худшая зона доход босса 1 не уменьшает, а цена — по ней: 709 × 300
			win(4, 1, 4, 702000) -- тот же босс из той же зоны: доход крыши не вырос
			win(9, 3, 9)
		end)
		ItemRegistry.Transition = transition
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D122 обучение, шаги 1–3: ни Легендарного, ни босса даже при числах 0.9999 и 0, счётчик стоит, авто-продажи нет; с шага 4 выпадают",
	function(A, _B, ctx)
		ensureDay()
		local GuideService = require(Server.Services.GuideService)
		local S = TestPlayer.new("Тест_ученик_шансы")
		S.UserId = A.UserId + 7600
		ctx.track(S)
		check(PlayerSession.Join(S, { mock = true }), "новичок не вошёл")
		local ok, err = pcall(function()
			AnnounceService.Audience = function()
				return { S }
			end
			AnnounceService.Publish = function() end
			DataService.GetData(S).strength = POWER[4]
			ThrowService.SetAutoSell(S, { below = 1e9 })
			-- шаг ставится уже в пушке: посадка сама ведёт с шага 1 на шаг 2
			local function shoot(step: number, kind: string): any
				onPad(S)
				GuideService.Set(S, step)
				if kind == "Mega" then
					giveLovibums(S, "Mega", 1)
					throwRolls(0.9999, 0.9999, 0, 0)
				else
					throwRolls(0.9999, 0, 0)
				end
				local result = throwOnce(S, kind, true, nil, 1)
				ThrowService.Shown(S)
				local entry = ItemRegistry.Get(result.uid)
				check(
					(entry.hatchAt == nil and entry.ball == nil) == (step <= 3),
					("шаг %d: монстр %s (D130)"):format(
						step,
						if entry.hatchAt then "закрыт" else "открыт"
					)
				)
				CarryService.LoseCarried(S, "тест") -- на шагах 1–3 не продаётся (D125)
				return result
			end
			for step = 1, 3 do
				for _, kind in { "Boom", "Mega" } do
					local result = shoot(step, kind)
					local saved = DataService.Throw(S)
					check(
						result.rarity == "Epic" and result.boss == nil,
						("шаг %d, %s: выпал %s, босс %s"):format(
							step,
							kind,
							tostring(result.rarity),
							tostring(result.boss)
						)
					)
					check(not result.sold, ("шаг %d, %s: авто-продажа"):format(step, kind))
					check(
						math.abs(result.chance - ThrowRules.Chance(1, result.luck, kind, "Epic", 4, true)) < 1e-9,
						("шаг %d, %s: «1 из N» считает Легендарных"):format(step, kind)
					)
					check(
						next(saved.bossMeter) == nil and next(saved.bosses) == nil and saved.roof == nil,
						("шаг %d, %s: счётчик или босс в профиле"):format(step, kind)
					)
				end
			end
			local free = shoot(4, "Boom")
			check(
				free.rarity == "Legendary" and free.boss == 1,
				"на шаге 4 всё ещё без Легендарных и босса"
			)
		end)
		GuideService.Set(S, 0)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D125 ветер новичка: на шагах обучения 1–3 только попутный, с шага 4 — и встречный; подмена ветра — как задана",
	function(A, _B, ctx)
		ensureDay()
		local GuideService = require(Server.Services.GuideService)
		local S = TestPlayer.new("Тест_ученик_ветер")
		S.UserId = A.UserId + 7650
		ctx.track(S)
		check(PlayerSession.Join(S, { mock = true }), "новичок не вошёл")
		local ok, err = pcall(function()
			-- шаг ставится уже в пушке: посадка сама ведёт с шага 1 на шаг 2
			local function windAt(step: number, wind: number | boolean): number
				onPad(S)
				GuideService.Set(S, step)
				throwRolls(0.1, 0, 0.9)
				local result = throwOnce(S, "Boom", true, wind)
				ThrowService.Shown(S)
				GuideService.Set(S, 0) -- учебного монстра продать нельзя (D125): руки освобождаем вне обучения
				ThrowService.SellCarried(S)
				return result.shot.wind
			end
			for step = 1, 3 do
				for _ = 1, 5 do
					local wind = windAt(step, false)
					check(wind >= 0, ("шаг %d: встречный ветер %d м"):format(step, wind))
				end
				check(windAt(step, -30) == -30, ("шаг %d: подмена ветра изменена"):format(step))
			end
			local against = false
			for _ = 1, 40 do
				against = windAt(4, false) < 0
				if against then
					break
				end
			end
			check(against, "с шага 4 встречного ветра нет")
		end)
		GuideService.Set(S, 0)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D122 монстр зон 5–12: после сохранения и нового входа — та же зона поимки и тот же доход (в инвентаре и на постаменте)",
	function(A, _B, ctx)
		ensureDay()
		local caught: { [string]: { zone: number, income: number } } = {}
		local shown: string
		local ok, err = pcall(function()
			local plot = plotOf(A)
			local foreign = 0
			for zone = 5, ThrowRules.Zones do
				DataService.GetData(A).strength = POWER[zone]
				throwRolls(0.1, 0.999, 0.9) -- последний вид набора: чаще всего — гость из другой зоны
				local result = throwOnce(A, "Boom", true)
				check(
					result.zone == zone,
					("бросок в зону %d лёг в зону %s"):format(zone, tostring(result.zone))
				)
				check(
					result.income == math.floor(ThrowRules.RarityIncome(zone, result.rarity) + 0.5),
					("зона %d: доход %s"):format(zone, tostring(result.income))
				)
				foreign += if ThrowRules.NativeZone(result.itemId) ~= zone then 1 else 0
				ThrowService.Shown(A)
				caught[result.uid] = { zone = zone, income = result.income }
				if zone == ThrowRules.Zones then
					shown = result.uid
					near(A, plot.showcases[1])
					MuseumService.Handlers.Display(A, plot, 1)
				else
					near(A, plot.chest)
					InventoryService.Handlers.StoreCarried(A, plot)
				end
				settle()
			end
			check(
				foreign > 0,
				"все виды из своих зон: чужую зону поимки проверить нечем"
			)
		end)
		throwCleanup()
		check(ok, tostring(err))
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "повторный вход не удался")
		for uid, was in caught do
			local entry, record = ItemRegistry.Get(uid), DataService.GetData(again).items[uid]
			check(entry and record, ("монстр зоны %d пропал после входа"):format(was.zone))
			check(
				entry.zone == was.zone and record.zone == was.zone,
				("зона %d после входа: в реестре %s, в профиле %s"):format(
					was.zone,
					tostring(entry.zone),
					tostring(record.zone)
				)
			)
			check(
				IncomeService.Of(entry.itemId, entry.rarity, entry.zone) == was.income,
				("зона %d: доход после входа другой"):format(was.zone)
			)
		end
		check(
			ItemRegistry.Get(shown).state == "Displayed",
			"экспонат зоны 12 не на постаменте"
		)
		check(
			IncomeService.TotalFor(again.UserId) == caught[shown].income,
			"доход музея после входа — не доход зоны поимки"
		)
	end
)

test(
	"D130 вылупление: срок — по цене из итога выстрела; срок и Ловибум целы в руках, на полу, в инвентаре, на месте, после замены, кражи и нового входа; доход — с вылупления",
	function(A, B, ctx)
		ensureDay()
		local retry = GameConfig.Theft.ResolveRetrySeconds
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			local plotA = plotOf(A)
			-- выстрел: редкость особи rarity; hatch — множитель срока
			local function fire(rarity: string, kind: string, hatch: number): any
				if kind ~= "Boom" then
					giveLovibums(A, kind, 1)
				end
				throwRolls(0.1, 0, 0.9)
				ThrowService.ForceRarity = rarity
				local result = throwOnce(A, kind, true, nil, hatch)
				ThrowService.Shown(A)
				local entry = ItemRegistry.Get(result.uid)
				local want = HatchRules.Seconds(result.price) * hatch
				check(
					entry.hatchAt and math.abs(entry.hatchAt - result.at - want) <= 1,
					("%s: вылупится через %s с, цена %d — ждали %d"):format(
						rarity,
						tostring(entry.hatchAt and entry.hatchAt - result.at),
						result.price,
						want
					)
				)
				check(entry.ball == kind, rarity .. ": Ловибум " .. tostring(entry.ball))
				return result
			end
			local function store(uid: string)
				near(A, plotA.chest)
				InventoryService.Handlers.StoreCarried(A, plotA)
				check(ItemRegistry.Get(uid).state == "Stored", "не в инвентаре")
				settle()
			end

			store(fire("Legendary", "Boom", 1).uid)
			local other = fire("Common", "Boom", 1).uid -- его потом заменят
			store(other)

			-- путь одного монстра: срок и Ловибум — прежние в реестре, на детали и в профиле
			local caught = fire("Rare", "Turbo", 100)
			local uid = caught.uid
			local hatchAt = ItemRegistry.Get(uid).hatchAt
			local function intact(where: string, at: any, ball: any)
				-- сохранение округляет дробь: доли миллисекунды не в счёт
				check(
					type(at) == "number" and math.abs(at - hatchAt) < 1e-3 and ball == "Turbo",
					("%s: срок %s вместо %.3f, Ловибум %s"):format(
						where,
						tostring(at),
						hatchAt,
						tostring(ball)
					)
				)
			end
			local function same(tag: string, owner: any?)
				local entry = ItemRegistry.Get(uid)
				check(entry, tag .. ": нет в реестре")
				intact(tag .. ", реестр", entry.hatchAt, entry.ball)
				if entry.part then
					intact(
						tag .. ", деталь",
						entry.part:GetAttribute("HatchAt"),
						entry.part:GetAttribute("HatchBall")
					)
				end
				if owner then
					local record = DataService.GetData(owner).items[uid]
					check(record, tag .. ": нет в профиле")
					intact(tag .. ", профиль", record.hatchAt, record.ball)
				end
				return entry
			end
			same("в руках")
			CarryService.Drop(A)
			check(same("на полу").state == "OnMap", "не на полу")
			check(InventoryService.TakeBack(A, uid, true), "сам не вернулся")
			check(same("вернулся в инвентарь", A).state == "Stored", "не в инвентаре")
			local row
			for _, item in lastSent(A, Remotes.Names.InventoryChanged) do
				row = if item.uid == uid then item else row
			end
			check(
				row and row.hatchAt == hatchAt and row.income == caught.income,
				"строка окна: срок или доход"
			)

			settle()
			InventoryService.Handlers.Action(A, "Display", uid, 1)
			check(same("из инвентаря на место", A).state == "Displayed", "не на месте")
			check(
				ItemRegistry.Get(uid).part:FindFirstChild("IncomeLabel") ~= nil,
				"таблички дохода над закрытым нет"
			)
			check(IncomeService.TotalFor(A.UserId) == 0, "закрытый приносит доход")
			check(IncomeService.TotalFor(A.UserId, hatchAt - 0.5) == 0, "доход раньше срока")
			check(
				IncomeService.TotalFor(A.UserId, hatchAt) == caught.income,
				"вылупился — доход не полный"
			)
			local coins = DataService.GetData(A).coins
			check(
				IncomeService.Handlers.Tick({ A })[A] == nil and DataService.GetData(A).coins == coins,
				"такт начислил доход закрытого"
			)
			check(IncomeService.Handlers.Tick({ A }, hatchAt + 1)[A] == caught.income, "такт после срока")

			settle()
			InventoryService.Handlers.Action(A, "Replace", other, 1)
			check(same("заменили другим", A).state == "Stored", "замена не прошла")
			settle()
			InventoryService.Handlers.Action(A, "Replace", uid, 1)
			check(
				same("встал вместо другого", A).state == "Displayed",
				"обратная замена не прошла"
			)

			MuseumService.UnloadMuseum(A)
			MuseumService.LoadMuseum(A)
			same("музей загружен заново", A)

			-- украсть закрытого можно: срок идёт дальше у вора
			doomNight()
			steal(B, A, 1)
			check(same("у вора в руках", A).state == "Stolen", "закрытого не украсть")
			deliverHome(B)
			local entry = same("у вора в инвентаре", B)
			check(entry.owner == B.UserId and DataService.GetData(A).items[uid] == nil, "не у вора")
			leave(B)
			local again = TestPlayer.new("Тест_B_снова")
			again.UserId = B.UserId
			ctx.track(again)
			GameConfig.Theft.ResolveRetrySeconds = 0.5
			check(join(again), "повторный вход вора не удался")
			-- кража ждёт подтверждения жертвы (D53): монстр появляется, когда оно пришло
			local back = eventually(10, function(): boolean
				return ItemRegistry.Get(uid) ~= nil
			end)
			check(back, "после входа вора монстра нет в реестре")
			check(
				same("после нового входа", again).state == "Stored",
				"пропал после входа"
			)
		end)
		GameConfig.Theft.ResolveRetrySeconds = retry
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D130 вылупился Эпический или Легендарный — хозяину одно сообщение (на месте, в инвентаре, в руках); Обычный, у вора, на полу и без хозяина — молча",
	function(A, B, ctx)
		ensureDay()
		local ok, err = pcall(function()
			local tick = IncomeService.Handlers.Tick
			local at = workspace:GetServerTimeNow()
			-- монстр в руках хозяина, вылупится через after с
			local function closed(rarity: string, after: number): (string, any)
				near(A, plotOf(A).chest)
				local part = ItemFactory.Create(TEST_ITEM, rarity)
				part.Anchored = true
				part.Position = A.Character.PrimaryPart.Position + Vector3.new(0, 0, 3)
				part.Parent = workspace
				local uid = ItemRegistry.CreateReward(TEST_ITEM, part, 1, rarity, 1, at + after, "Mega")
				table.insert(ctx.items, uid)
				CarryService.RegisterMapItem(uid, part)
				CarryService.Handlers.Pickup(A, uid)
				check(ItemRegistry.GetCarriedBy(A) == uid, "не в руках")
				return uid,
					Loc.Msg(
						"Hatch.Done",
						Loc.Name(Items[TEST_ITEM].displayName),
						NumberFormat.Short(IncomeService.Of(TEST_ITEM, rarity, 1))
					)
			end
			local function told(player: any, text: any): number
				local n = 0
				for _, sent in player.Sent do
					if sent.name == Remotes.Names.Notify and Loc.English(sent.args[1]) == Loc.English(text) then
						n += 1
					end
				end
				return n
			end
			local epic, epicText = closed("Epic", 100)
			A:ClearSent()
			tick({ A }, at + 98)
			tick({ A }, at + 99)
			check(told(A, epicText) == 0, "сообщение раньше срока")
			tick({ A }, at + 100)
			tick({ A }, at + 101)
			check(told(A, epicText) == 1, "Эпический в руках: сообщений " .. told(A, epicText))
			InventoryService.Handlers.StoreCarried(A, plotOf(A))
			settle()

			local common, commonText = closed("Common", 200)
			tick({ A }, at + 199)
			tick({ A }, at + 201)
			check(told(A, commonText) == 0, "сообщение об Обычном")
			InventoryService.Handlers.StoreCarried(A, plotOf(A))
			settle()

			-- на полу — молча
			local dropped, legendText = closed("Legendary", 300)
			CarryService.Drop(A)
			tick({ A }, at + 299)
			tick({ A }, at + 301)
			check(told(A, legendText) == 0, "сообщение о брошенном")
			CarryService.Handlers.Pickup(A, dropped)
			InventoryService.Handlers.StoreCarried(A, plotOf(A))
			settle()

			-- без хозяина: первый такт после входа молчит
			local kept, keptText = closed("Epic", 400)
			InventoryService.Handlers.StoreCarried(A, plotOf(A))
			local userId = A.UserId
			leave(A)
			local again = TestPlayer.new("Тест_A_снова")
			again.UserId = userId
			ctx.track(again)
			check(join(again), "повторный вход не удался")
			tick({ again }, at + 500)
			tick({ again }, at + 501)
			check(told(again, keptText) == 0, "вылупился без хозяина — сообщение")
			check(
				ItemRegistry.Get(kept).owner == userId
					and ItemRegistry.Get(epic).owner == userId
					and ItemRegistry.Get(common).owner == userId,
				"монстр пропал"
			)
			check(told(B, epicText) == 0 and told(B, legendText) == 0, "сообщение чужому")
		end)
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D131 сила за полёт: приземление — как 10 с своей гантели с бонусом музея, PERFECT — как 20; ровно число выстрела; обучение не пройдено — ничего",
	function(A, _B, ctx)
		ensureDay()
		local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
		local GuideService = require(Server.Services.GuideService)
		local Power = GameConfig.Progression.Dumbbell.Power
		local S = TestPlayer.new("Тест_ученик_сила")
		S.UserId = A.UserId + 7700
		ctx.track(S)
		check(PlayerSession.Join(S, { mock = true }), "новичок не вошёл")
		local ok, err = pcall(function()
			displayOwn(ctx, A, 1, TEST_ITEM, "Epic") -- бонус музея
			local data = DataService.GetData(A)
			-- выстрел без посадки: событие результата; сила до посадки — прежняя
			local function fire(player: any, perfect: boolean): any
				ThrowService.Scale = { period = 2, phase = if perfect then 0.5 else 0 }
				ThrowService.ForceWind = 0
				ThrowService.HatchScale = 0
				throwRolls(0.1, 0, 0.9)
				player:ClearSent()
				onPad(player)
				local before = DataService.GetData(player).strength
				check(
					ThrowService.Start(player, "Boom"),
					"не началось: " .. table.concat(player:Notices(), "; ")
				)
				check(ThrowService.Press(player, workspace:GetServerTimeNow()), "нажатие не принято")
				check(DataService.GetData(player).strength == before, "сила пришла до посадки")
				return lastSent(player, Remotes.Names.ThrowResult)
			end
			local function free(player: any)
				ThrowService.Shown(player)
				CarryService.LoseCarried(player, "тест")
			end
			for _, case in { { false, Throw.Training.Land }, { true, Throw.Training.Perfect } } do
				data.strength, data.dumbbellLevel = 100, 3
				local bonus = GymService.MuseumPower(A)
				check(bonus > 0, "у музея нет бонуса")
				local want = Power[3] * (1 + bonus) * case[2]
				local result = fire(A, case[1] :: boolean)
				check(
					result.training and math.abs(result.training - want) < 1e-6,
					("в итоге %s, ждали %.2f"):format(tostring(result.training), want)
				)
				data.dumbbellLevel = 5 -- гантель стала другой в полёте: число — от выстрела
				ThrowService.Handlers.Land(A)
				check(
					math.abs(data.strength - 100 - want) < 1e-6 and A:GetAttribute("Strength") == data.strength,
					("после посадки сила %.2f, ждали %.2f"):format(data.strength, 100 + want)
				)
				ThrowService.Handlers.Land(A)
				check(
					math.abs(data.strength - 100 - want) < 1e-6,
					"вторая посадка снова дала силу"
				)
				check(lastSent(A, Remotes.Names.GymGain) == nil, "«+N» гантели за полёт")
				free(A)
			end

			-- обучение: до конца — ничего; выстрел на шаге 6 его кончает, но силы за него ещё нет
			local last = #GuideRules.Steps
			for step = 1, last do
				onPad(S)
				GuideService.Set(S, step)
				local result = fire(S, true)
				ThrowService.Handlers.Land(S)
				check(
					result.training == nil and DataService.GetData(S).strength == 0,
					("шаг %d: сила за полёт %s"):format(step, tostring(result.training))
				)
				free(S)
			end
			check(
				GuideRules.StepOf(DataService.GetData(S)) == GuideRules.Done,
				"выстрел на последнем шаге не кончил обучение"
			)
			local result = fire(S, false)
			ThrowService.Handlers.Land(S)
			check(
				result.training == Power[1] * Throw.Training.Land and DataService.GetData(S).strength == result.training,
				"после обучения силы за полёт нет"
			)
			free(S)
		end)
		GuideService.Set(S, 0)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D100 повтор «Уже есть» (тот же вид стоит в музее и приносит не меньше), музей допускает повторы, авто-продажа по доходу, продажа из инвентаря",
	function(A, _B)
		ensureDay()
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			local plotA = plotOf(A)
			-- бросок: первый вид зоны (itemRoll), не босс; rarity — редкость особи (ForceRarity, только Studio)
			local function throwSame(rarity: string, itemRoll: number?): any
				onPad(A)
				throwRolls(0.1, itemRoll or 0, 0.9)
				ThrowService.ForceRarity = rarity
				local result = throwOnce(A, "Boom", false)
				ThrowService.ForceRarity = nil
				return result
			end
			-- первый — на постамент
			local first = throwSame("Common")
			check(
				first.duplicate == false and first.rarity == "Common",
				"первый экземпляр помечен повтором"
			)
			near(A, plotA.showcases[1])
			MuseumService.Handlers.Display(A, plotA, 1)
			check(ItemRegistry.Get(first.uid).state == "Displayed", "первый не встал")
			-- второй такой же: «Уже есть», но музей повторы принимает (D101 §7 п.3)
			local second = throwSame("Common")
			check(second.duplicate == true and second.itemId == first.itemId, "повтор не помечен")
			near(A, plotA.showcases[2])
			MuseumService.Handlers.Display(A, plotA, 2)
			check(
				ItemRegistry.Get(second.uid).state == "Displayed",
				"повтор не встал на постамент"
			)
			-- третий — в инвентарь и продажа оттуда по доходу редкости особи
			local third = throwSame("Common")
			near(A, plotA.chest)
			InventoryService.Handlers.StoreCarried(A, plotA)
			check(ItemRegistry.Get(third.uid).state == "Stored", "третий не лёг в инвентарь")
			local coins = DataService.GetData(A).coins
			local price = ThrowRules.SellPrice(third.income)
			InventoryService.Handlers.Action(A, "Sell", third.uid)
			check(
				ItemRegistry.Get(third.uid) == nil and DataService.GetData(A).items[third.uid] == nil,
				"продажа не убрала предмет"
			)
			check(
				DataService.GetData(A).coins == coins + price,
				"монеты за продажу из инвентаря"
			)
			InventoryService.Handlers.Action(A, "Sell", first.uid)
			check(
				ItemRegistry.Get(first.uid).state == "Displayed",
				"продан выставленный экспонат"
			)
			InventoryService.Handlers.Action(A, "Sell", "нет такого")
			-- тот же вид, но приносит больше — не повтор
			local rare = throwSame("Rare")
			check(
				rare.itemId == first.itemId and rare.rarity == "Rare" and rare.duplicate == false,
				"приносит больше выставленного — не повтор"
			)
			ThrowService.SellCarried(A)
			-- авто-продажа: всё, что приносит меньше порога (кнопки нет, «Смысл игры», ч. 4)
			local income = IncomeService.Of(first.itemId, "Common", 1)
			check(
				ThrowService.SetAutoSell(A, { below = income + 1, duplicates = true, creature = "Rare" }),
				"фильтр не принят"
			)
			local filter = DataService.Throw(A).autoSell
			check(
				filter.below == income + 1 and filter.duplicates == nil and filter.creature == nil,
				"фильтр не очищен"
			)
			coins = DataService.GetData(A).coins
			local fourth = throwSame("Common")
			check(
				fourth.duplicate and fourth.sold and fourth.uid == nil,
				"приносит меньше порога, но не продан"
			)
			check(
				ItemRegistry.GetCarriedBy(A) == nil,
				"после авто-продажи в руках капсула"
			)
			check(DataService.GetData(A).coins == coins + fourth.price, "монеты за авто-продажу")
			-- другой вид с тем же доходом — продаётся, даже не повтор
			local other = throwSame("Common", 0.6)
			check(
				other.itemId ~= first.itemId and other.sold and not other.duplicate,
				"другой вид с доходом меньше порога не продан"
			)
			-- выше фильтра — остаётся в руках
			local kept = throwSame("Epic", 0.6)
			check(
				not kept.sold and ItemRegistry.GetCarriedBy(A) == kept.uid,
				"награда выше фильтра продана"
			)
			ThrowService.SetAutoSell(A, nil)
			check(DataService.Throw(A).autoSell == nil, "фильтр не выключился")
			-- профиль с прежними полями: фильтр уходит при первом обращении
			DataService.GetData(A).throw.autoSell = { creature = "Rare", duplicates = true }
			check(DataService.Throw(A).autoSell == nil, "прежний фильтр профиля остался")
		end)
		ThrowService.ForceRarity = nil
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

-- ── «Смысл игры», ч. 4: лишний монстр — не мусор ───────────────────────────────────────────────────────────────

test(
	"Продажа из рук: только та ноша, что видел игрок, — без uid, чужой, прошлый и краденый не продаются; вес — по редкости особи",
	function(A, B, ctx)
		local Speed = require(ReplicatedStorage.Shared.Speed)
		local SellShopService = require(Server.Services.SellShopService)
		local kind = "Z1CanopyJackalope"
		ensureDay()
		local data = DataService.GetData(A)
		local function carries(uid: string, coins: number, tag: string)
			check(ItemRegistry.GetCarriedBy(A) == uid, tag .. ": монстр ушёл из рук")
			check(data.coins == coins, tag .. ": монеты изменились")
		end
		local first = carry(ctx, A, kind, "Common")
		local entry = ItemRegistry.Get(first) :: any
		local income = IncomeService.Of(entry.itemId, entry.rarity, entry.zone)
		check(
			A:GetAttribute("CarryingUid") == first and A:GetAttribute("CarryingIncome") == income,
			"нет uid или дохода ноши для кнопки"
		)
		check(
			ThrowRules.SellPrice(income) >= 1000,
			"цена меньше тысячи: сокращать нечего"
		)
		local coins = data.coins
		ThrowService.Handlers.Action(A, "Sell")
		ThrowService.Handlers.Action(A, "Sell", 42)
		carries(first, coins, "без uid")
		check(not ThrowService.SellCarried(A, "не тот"), "чужой uid продан")
		carries(first, coins, "чужой uid")
		settle()
		ThrowService.Handlers.Action(A, "Sell", first)
		check(
			ItemRegistry.Get(first) == nil and data.coins == coins + ThrowRules.SellPrice(income),
			"не продан или не та цена"
		)
		check(
			A:WasNotified(
				Loc.Msg(
					"Inventory.Sold",
					Loc.Name(Items[kind].displayName),
					NumberFormat.Short(ThrowRules.SellPrice(income))
				)
			),
			"сумма в сообщении — не короткая: " .. table.concat(A:Notices(), "; ")
		)
		check(
			A:GetAttribute("CarryingUid") == nil and A:GetAttribute("CarryingIncome") == nil,
			"атрибуты остались"
		)
		-- второе нажатие той же кнопки: в руках уже следующий
		coins = data.coins
		local second = carry(ctx, A, kind, "Epic")
		ThrowService.Handlers.Action(A, "Sell", first)
		carries(second, coins, "прошлый uid")
		local hers = carry(ctx, B, kind, "Common")
		check(
			not ThrowService.SellCarried(A, hers) and ItemRegistry.GetCarriedBy(B) == hers,
			"продана ноша другого игрока"
		)
		ThrowService.SellCarried(A)
		ThrowService.SellCarried(B)

		-- вес: по редкости особи, а не вида
		local function speed(player: any, weight: string, doom: boolean, tag: string)
			local want = Speed.Walk(player:GetAttribute("Strength") or 0, weight, doom)
			local walk = player.Character:FindFirstChildOfClass("Humanoid").WalkSpeed
			check(math.abs(walk - want) < 0.05, ("%s: скорость %.2f, а не %.2f"):format(tag, walk, want))
		end
		for rarity, weight in { Common = "Light", Rare = "Light", Epic = "Heavy", Legendary = "Heavy" } do
			settle()
			carry(ctx, A, kind, rarity)
			speed(A, weight, false, rarity)
			ThrowService.SellCarried(A)
		end

		-- краденое: всегда тяжёлое, продать нельзя ни кнопкой, ни в лавке
		local loot = displayOwn(ctx, A, 1, kind, "Common")
		local ok, err = pcall(function()
			doomNight()
			steal(B, A, 1)
			check(ItemRegistry.GetCarriedBy(B) == loot, "B не унёс экспонат")
			speed(B, "Heavy", true, "краденое")
			check(
				B:GetAttribute("CarryingUid") == nil,
				"у краденого есть uid для кнопки «Sell»"
			)
			check(
				not ThrowService.SellCarried(B, loot) and not ThrowService.SellCarried(B),
				"краденое продано"
			)
			B:ClearSent()
			SellShopService.Handlers.Use(B, B.Character.PrimaryPart.Position)
			check(
				ItemRegistry.GetCarriedBy(B) == loot and B:WasNotified("Stolen loot can't be sold"),
				"лавка: краденое ушло из рук или нет причины"
			)
		end)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		check(ok, tostring(err))
	end
)

test(
	"Обучение, шаги 1–3: ни из рук, ни в лавке, ни из инвентаря монстра не продать — «The practice creature can't be sold»; с шага 4 — можно",
	function(A, _B, ctx)
		local GuideService = require(Server.Services.GuideService)
		local SellShopService = require(Server.Services.SellShopService)
		ensureDay()
		local data = DataService.GetData(A)
		local stored = toInventory(ctx, A)
		local held = carry(ctx, A)
		local at = A.Character.PrimaryPart.Position
		local ways = {
			["кнопка"] = function()
				ThrowService.Handlers.Action(A, "Sell", held)
			end,
			["лавка"] = function()
				SellShopService.Handlers.Use(A, at)
			end,
			["карточка"] = function()
				InventoryService.Handlers.Action(A, "Sell", stored)
			end,
			["слабые"] = function()
				InventoryService.Handlers.Action(A, "SellWorse")
			end,
		}
		local ok, err = pcall(function()
			local coins = data.coins
			for step = 1, 3 do
				GuideService.Set(A, step)
				for way, sell in ways do
					settle()
					A:ClearSent()
					sell()
					local tag = ("шаг %d, %s: "):format(step, way)
					check(A:WasNotified("The practice creature can't be sold"), tag .. "нет отказа")
					check(lastSent(A, Remotes.Names.OpenWindow) == nil, tag .. "открылось окно")
					check(
						data.coins == coins
							and ItemRegistry.GetCarriedBy(A) == held
							and data.items[stored] ~= nil
							and data.guide.step == step,
						tag .. "продано или сменился шаг"
					)
				end
			end
			GuideService.Set(A, 4)
			settle()
			ways["кнопка"]()
			ways["карточка"]()
			check(
				ItemRegistry.Get(held) == nil and ItemRegistry.Get(stored) == nil and data.coins > coins,
				"на шаге 4 не продаётся"
			)
		end)
		GuideService.Set(A, 0)
		check(ok, tostring(err))
	end
)

test(
	"Лавка SELL: со своей ношей любой редкости — просьба клиенту продать, сама не продаёт; с пустыми руками — инвентарь, но не секунду после продажи из рук; издалека — ничего",
	function(A, _B, ctx)
		local SellShopService = require(Server.Services.SellShopService)
		local use = SellShopService.Handlers.Use
		local kind = "Z1CanopyJackalope"
		ensureDay()
		local world = workspace:FindFirstChild("World") :: Instance
		local counter = world:FindFirstChild("SellCounter")
		check(counter and counter:FindFirstChild("SellShopPrompt"), "у лавки нет подсказки")
		local at = A.Character.PrimaryPart.Position
		A:ClearSent()
		use(A, at + Vector3.new(0, 0, 60))
		check(#A.Sent == 0, "издалека лавка ответила")
		use(A, at)
		check(
			lastSent(A, Remotes.Names.OpenWindow) == "Inventory",
			"пустые руки: инвентарь не открылся"
		)
		for _, rarity in { "Common", "Epic" } do
			settle()
			local uid = carry(ctx, A, kind, rarity)
			local coins = DataService.GetData(A).coins
			A:ClearSent()
			use(A, at)
			check(
				ItemRegistry.GetCarriedBy(A) == uid and DataService.GetData(A).coins == coins,
				rarity .. ": лавка продала сама"
			)
			check(
				lastSent(A, Remotes.Names.OpenWindow) == "Sell",
				rarity .. ": клиента не попросили продать"
			)
			check(ThrowService.SellCarried(A, uid), rarity .. ": не продан")
			local soldAt = os.clock()
			-- второе нажатие E: руки уже пустые, но инвентарь сразу не открывается
			settle()
			A:ClearSent()
			use(A, at)
			check(#A.Sent == 0, rarity .. ": после продажи лавка ответила")
			task.wait(GameConfig.Sell.AfterSale - (os.clock() - soldAt) + 0.05)
			use(A, at)
			check(
				lastSent(A, Remotes.Names.OpenWindow) == "Inventory",
				rarity .. ": через секунду инвентарь не открылся"
			)
		end
	end
)

test(
	"Инвентарь: «Sell» — и в Судную ночь, не передаваемое; «Sell worse ones» — список считает сервер, без Легендарных, при пустом постаменте — отказ",
	function(A, B, ctx)
		local kind = "Z1CanopyJackalope"
		ensureDay()
		local data = DataService.GetData(A)
		local function store(uid: string, rarity: string)
			DataService.AddItem(A, uid, {
				id = kind,
				mods = {},
				place = "storage",
				rot = 0,
				acquiredAt = os.time(),
				source = "map",
				rarity = rarity,
			})
			ItemRegistry.Restore(uid, kind, A.UserId, "storage", nil, nil, rarity)
		end
		local function act(player: any, action: string, uid: string?)
			InventoryService.Handlers.Action(player, action, uid)
			settle()
		end
		local function kept(uid: string): boolean
			local entry = ItemRegistry.Get(uid)
			return entry ~= nil and entry.state == "Stored" and data.items[uid] ~= nil
		end
		local price = ThrowRules.SellPrice(IncomeService.Of(kind, "Common"))
		store("worse-1", "Common")
		-- есть пустое место: сначала поставь
		act(A, "SellWorse")
		check(
			kept("worse-1") and A:WasNotified("Fill your empty pedestals"),
			"продано при пустом постаменте"
		)
		for slot = 1, MuseumService.SlotCount(A) do
			displayOwn(ctx, A, slot, kind, if slot == 1 then "Epic" else "Rare")
			settle()
		end
		store("worse-2", "Common")
		store("same", "Rare") -- как худший на постаменте
		store("better", "Epic")
		store("legend", "Legendary")
		store("coming", "Common")
		data.items["coming"].pending = "test" -- ещё передаётся по журналу кражи
		local ok, err = pcall(function()
			TimeService.SkipTo("Preparation", -5)
			local coins = data.coins
			act(A, "Sell", "coming")
			act(B, "Sell", "worse-1")
			check(
				kept("coming") and kept("worse-1") and data.coins == coins,
				"продано передаваемое или чужое"
			)
			act(A, "Sell", "worse-1")
			check(
				ItemRegistry.Get("worse-1") == nil and data.items["worse-1"] == nil and data.coins == coins + price,
				"ночью хранимое не продалось"
			)
			check(A:GetAttribute("Coins") == data.coins, "атрибут монет отстал")
			-- реестр отказал на одном: его запись и монеты на месте, остальные проданы
			store("worse-3", "Common")
			coins = data.coins
			local unload = ItemRegistry.Unload
			ItemRegistry.Unload = function(uid: string): boolean
				return uid ~= "worse-2" and unload(uid)
			end
			local sold, why = pcall(act, A, "SellWorse", "legend") -- присланное клиентом не важно
			ItemRegistry.Unload = unload
			check(sold, tostring(why))
			check(kept("worse-2") and not kept("worse-3"), "отказ на одном задел остальных")
			check(data.coins == coins + price, "отказ на одном: не те монеты")
			act(A, "SellWorse")
			check(not kept("worse-2") and data.coins == coins + 2 * price, "второй раз: не продан")
			check(
				A:WasNotified(Loc.Msg("Inventory.SoldMany", 1, NumberFormat.Short(price))),
				"нет итога продажи"
			)
			for _, uid in { "same", "better", "legend", "coming" } do
				check(kept(uid), "продан " .. uid)
			end
			act(A, "SellWorse")
			check(
				A:WasNotified("Nothing worse to sell") and data.coins == coins + 2 * price,
				"продавать нечего"
			)
		end)
		data.items["coming"].pending = nil
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		check(ok, tostring(err))
	end
)

test(
	"«Replace» с рук: ноша — на постамент, прежний — в инвентарь; сменилась ноша или экспонат, гость, далеко, ночь — отказ; второй шаг отказал — монстр в инвентаре",
	function(A, B, ctx)
		local kind = "Z1CanopyJackalope"
		local replace = InventoryService.Handlers.ReplaceCarried
		ensureDay()
		local plot, data = plotOf(A), DataService.GetData(A)
		local old = displayOwn(ctx, A, 1, kind, "Common")
		local new = carry(ctx, A, kind, "Rare")
		local seen = { slot = 1, old = old, uid = new }
		local function refused(tag: string)
			check(ItemRegistry.GetSlotItem(A.UserId, 1) == old, tag .. ": экспонат сменился")
			check(
				ItemRegistry.GetCarriedBy(A) == new and data.items[new] == nil,
				tag .. ": ноша ушла из рук"
			)
			settle()
		end
		replace(A, plot, 1, nil)
		refused("без начала удержания")
		replace(A, plot, 1, { slot = 1, old = old, uid = "другой" })
		refused("сменилась ноша")
		replace(A, plot, 1, { slot = 1, old = "другой", uid = new })
		refused("сменился экспонат")
		replace(A, plot, 2, { slot = 2, uid = new })
		refused("пустое место")
		check(ItemRegistry.GetSlotItem(A.UserId, 2) == nil, "на пустое место встал монстр")
		farAway(A)
		replace(A, plot, 1, seen)
		refused("издалека")
		near(A, plot.showcases[1])
		near(B, plot.showcases[1])
		local hers = carry(ctx, B, kind, "Epic")
		replace(B, plot, 1, { slot = 1, old = old, uid = hers })
		check(ItemRegistry.GetCarriedBy(B) == hers, "гость отдал ношу")
		refused("гость")
		local ok, err = pcall(function()
			TimeService.SkipTo("Preparation", -5)
			A:ClearSent()
			replace(A, plot, 1, seen)
			refused("замок экспонатов")
			check(
				A:WasNotified("put your monster in the chest"),
				"под замком не сказано, куда деть монстра"
			)
		end)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		check(ok, tostring(err))

		replace(A, plot, 1, seen)
		local function placed(uid: string, slot: number?, tag: string)
			local entry, record = ItemRegistry.Get(uid) :: any, data.items[uid]
			check(
				entry and entry.state == (if slot then "Displayed" else "Stored") and entry.slot == slot,
				tag .. ": реестр"
			)
			check(
				record and record.place == (if slot then "slot" else "storage") and record.slot == slot,
				tag .. ": профиль"
			)
		end
		placed(new, 1, "новый")
		placed(old, nil, "прежний")
		check(ItemRegistry.GetCarriedBy(A) == nil and A:GetAttribute("CarryingUid") == nil, "руки заняты")
		check(countUid(new) == 1 and countUid(old) == 0, "дубль или пропажа модели")
		check(A:WasNotified("is in your inventory"), "нет строки, что прежний в инвентаре")
		settle()

		-- второй шаг отказал: монстр в инвентаре, экспонат прежний, игроку — строка
		local third = carry(ctx, A, kind, "Epic")
		local swap = ItemRegistry.ReplaceSlot
		ItemRegistry.ReplaceSlot = function(): (boolean, string?, BasePart?)
			return false, "тест", nil
		end
		A:ClearSent()
		local ran, why = pcall(replace, A, plot, 1, { slot = 1, old = new, uid = third })
		ItemRegistry.ReplaceSlot = swap
		check(ran, tostring(why))
		placed(third, nil, "отказ второго шага")
		placed(new, 1, "отказ второго шага: экспонат")
		check(A:WasNotified("Inventory.Sent"), "нет строки, что монстр в инвентаре")
	end
)

test(
	"Легендарный из рук: на постамент — отказ и куда нести; у тумбы входа — «Display» и «Replace», дальше 7 от края, под замком и не Легендарный — отказ; прежний с тумбы — на пустое из 22–24, заняты или отказ реестра — в инвентарь",
	function(A, _B, ctx)
		ensureDay()
		local plot, data = plotOf(A), DataService.GetData(A)
		local edge = MuseumService.PlinthSpot(plot)
		if not edge then
			ctx.note("у набора нет тумбы входа — пропущено")
			return
		end
		local kind, one = "Z7CloudStag", RoofSlots.Slot(1)
		local box = edge.Parent :: BasePart
		local display, replace = MuseumService.Handlers.Display, InventoryService.Handlers.ReplaceCarried
		local function stand(away: number) -- away стадов от бокового края тумбы
			A:MoveTo((box.CFrame * CFrame.new(box.Size.X / 2 + away, 0, 0)).Position)
		end
		for _, name in { "DisplayPrompt", "ReplacePrompt" } do
			check(edge:FindFirstChild(name), "у тумбы нет подсказки " .. name)
		end
		near(A, plot.showcases[2])
		local first = carry(ctx, A, kind, "Legendary")
		local function held(uid: string, tag: string)
			check(ItemRegistry.GetCarriedBy(A) == uid and data.items[uid] == nil, tag .. ": ушёл из рук")
			settle()
		end
		display(A, plot, 2)
		check(A:WasNotified("carry it to the plinth"), "не сказано, куда нести")
		held(first, "постамент")
		stand(GameConfig.Museum.PlinthDistance + GameConfig.DistanceTolerance + 1)
		display(A, plot, one)
		held(first, "издалека")
		stand(GameConfig.Museum.PlinthDistance - 1)
		local ok, err = pcall(function()
			TimeService.SkipTo("Preparation", -5)
			A:ClearSent()
			display(A, plot, one)
			held(first, "под замком")
			check(
				A:WasNotified("put your monster in the chest"),
				"под замком не сказано, куда деть монстра"
			)
			-- Судная ночь кончилась, воры доносят добычу: ждать недолго — строка про них
			TimeService.SkipTo("Day", -1)
			A:ClearSent()
			display(A, plot, one)
			held(first, "10 с доставки")
			check(A:WasNotified("Thieves are delivering loot"), "10 с доставки: не та строка")
		end)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		check(ok, tostring(err))
		display(A, plot, one)
		local entry = ItemRegistry.Get(first) :: any
		check(entry.state == "Displayed" and entry.slot == one, "не встал у входа")
		check(data.items[first].place == "slot" and data.items[first].slot == one, "нет записи места")
		check(#plot.roofExhibits:GetChildren() == 1, "не одна модель")
		settle() -- занятость точки у тумбы ставит обработчик сигнала — не сразу
		check(edge:GetAttribute("Occupied") == true and MuseumService.AtPlinth(one), "тумба не занята")

		-- занята: «Display» — отказ, «Replace» — замена; прежний — на первое пустое из 22–24, строка и показ — одни
		local last = first -- кто на тумбе сейчас
		local function swap(slot: number?, text: string, models: number, tag: string)
			local new, old = carry(ctx, A, kind, "Legendary"), last
			display(A, plot, one)
			held(new, tag .. ": занятая тумба")
			A:ClearSent()
			local present, shown = MuseumService.Present, {}
			MuseumService.Present = function(_player, _plot, at: number)
				table.insert(shown, at)
			end
			local swapped, why = pcall(replace, A, plot, one, { slot = one, old = old, uid = new })
			MuseumService.Present = present
			check(swapped, tostring(why))
			last = new
			check(
				ItemRegistry.GetSlotItem(A.UserId, one) == new,
				tag .. ": замена у входа не прошла"
			)
			local before, record = ItemRegistry.Get(old) :: any, data.items[old]
			check(
				before.state == (if slot then "Displayed" else "Stored") and before.slot == slot,
				tag .. ": прежний в реестре не там"
			)
			check(
				record.place == (if slot then "slot" else "storage") and record.slot == slot,
				tag .. ": прежний в профиле не там"
			)
			if slot then
				local at = RoofSlots.Frame(slot, plot.floorOrigin, before.part.Size.Y, plot.side)
				check(
					before.part.Parent == plot.roofExhibits and (before.part.Position - at.Position).Magnitude < 0.05,
					tag .. ": прежний стоит не на своей плите"
				)
			end
			check(#plot.roofExhibits:GetChildren() == models, tag .. ": моделей не " .. models)
			check(
				countUid(new) == 1 and countUid(old) == (if slot then 1 else 0),
				tag .. ": дубль или пропажа"
			)
			check(#A:Notices() == 1 and A:WasNotified(text), tag .. ": " .. table.concat(A:Notices(), "; "))
			check(#shown == 1 and shown[1] == one, tag .. ": показов " .. #shown)
			settle()
		end
		local said = "Entrance spot 1: Cloud Stag. Cloud Stag "
		local toRoof, toStorage = said .. "moved to the roof", said .. "is in your inventory"
		swap(RoofSlots.Slot(2), toRoof, 2, "крыша пуста")
		-- реестр не принял прежнего на крышу: его запись — снова в инвентаре
		local transition = ItemRegistry.Transition
		ItemRegistry.Transition = function(uid: string, to: any, args: any): (boolean, string?)
			if to == "Displayed" then
				return false, "тест"
			end
			return transition(uid, to, args)
		end
		local ran, why = pcall(swap, nil, toStorage, 2, "отказ реестра")
		ItemRegistry.Transition = transition
		check(ran, tostring(why))
		check(
			DataService.IsSlotFree(A, RoofSlots.Slot(3)),
			"отказ реестра: место крыши занято"
		)
		swap(RoofSlots.Slot(3), toRoof, 3, "место 22 занято")
		swap(RoofSlots.Slot(4), toRoof, 4, "места 22 и 23 заняты")
		swap(nil, toStorage, 4, "крыша занята")

		-- не Легендарный у входа не встаёт
		local common = carry(ctx, A, "Z1CanopyJackalope", "Epic")
		replace(A, plot, one, { slot = one, old = last, uid = common })
		held(common, "Эпический у входа")
		check(ItemRegistry.GetSlotItem(A.UserId, one) == last, "Эпический встал у входа")
	end
)

test(
	"D101 музей Б: 20 мест (главный + 19), меши набора загружены, частей ≤ 450, совпадающих граней 0",
	function()
		check(#Layout.Places == 20, "мест " .. #Layout.Places)
		local folder = Instance.new("Folder")
		folder.Name = "__TestMuseumB"
		folder.Parent = workspace
		local ok, err = pcall(function()
			local full = {}
			for _, p in Layout.Places do
				full[p.slot] = { rarity = "Legendary", theme = "Crystal", name = "Тест" }
			end
			local m = MuseumB.Build(CFrame.new(0, 600, 0), folder, { owner = "Тест", exhibits = full })
			local meshes = 0
			for _, d in m:GetDescendants() do
				local statue = d:FindFirstAncestor("StatueCeratops") or d:FindFirstAncestor("StatueKirin")
				if d:IsA("MeshPart") and not statue then
					meshes += 1
				end
			end
			-- 11 неподвижных + 19 × 3 (постамент, золото, верх) + главный 3 + люстры 11 × 2 + фонари 6 + кадки 10 + скамейки 2
			check(meshes == 11 + 19 * 3 + 3 + 22 + 6 + 10 + 2, "мешей " .. meshes)
			-- D112: люстры не заходят в объём места — 13 × 13, до верха Эпического 10.5 на его постаменте
			local tall = Layout.Pedestal.Epic[2] + GameConfig.MonsterSize.Height.Epic
			local lamps = 0
			for _, d in m:GetDescendants() do
				if d:IsA("MeshPart") and (d.Name == "ChandGold" or d.Name == "ChandGlass") then
					lamps += 1
					local at, half = d.Position - Vector3.new(0, 600, 0), d.Size / 2
					for _, p in Layout.Places do
						local reach = (if p.zone == "Center" then Layout.Central.Step else Layout.Cell) / 2
						local off = at - p.center
						local over = math.abs(off.X) < reach + half.X and math.abs(off.Z) < reach + half.Z
						check(
							not (over and off.Y + half.Y > 0 and off.Y - half.Y < tall),
							("люстра %s в объёме места %d: низ %.2f, верх монстра %.2f"):format(
								tostring(at),
								p.slot,
								off.Y - half.Y,
								tall
							)
						)
					end
				end
			end
			check(lamps == 22, "деталей люстр " .. lamps)
			-- статуи у крыльца: камень цвета стен, обводка, с постаментом выше аватара R15 (≈ 5.2) — верх от 5.5
			for _, name in { "StatueCeratops", "StatueKirin" } do
				local statue = m:FindFirstChild(name, true) :: Model?
				check(
					statue ~= nil and statue:FindFirstChild("Outline") ~= nil,
					name .. ": нет статуи или обводки"
				)
				if statue then
					local cf, size = statue:GetBoundingBox()
					local top = cf.Position.Y - 600 + size.Y / 2
					-- верх — решённый: 2.25 + 7.5, у музея ×3 — на тумбе 7.55 + 21 (D101, D117)
					check(
						top >= 5.5 and top <= (if X3 then 28.55 else 9.75) + 1e-3,
						("%s: верх %.2f"):format(name, top)
					)
				end
			end
			local n = MuseumB.CountParts(m)
			check(n <= 450, "частей " .. n)
			local pairs_ = FaceCheck.Scan(m)
			check(pairs_ == 0, "совпадающих граней " .. pairs_)
			local tilted = FaceCheck.ScanAny(m) -- пандусы, стенка-клин, пюпитры
			check(tilted == 0, "совпадающих граней под углом " .. tilted)
		end)
		folder:Destroy()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D103 новичок: 0 монет и 0 Ловибумов — на полосе выстрел бесплатным Бумом ловит монстра, постамент, доход; второй выстрел — снова бесплатно",
	function(A, _B)
		ensureDay()
		local ok, err = pcall(function()
			-- новичок: ни монет, ни Ловибумов
			local data = DataService.GetData(A)
			data.coins = 0
			data.strength = 0
			local lovibums = DataService.Lovibums(A) :: any
			for key in lovibums do
				lovibums[key] = nil
			end
			-- Бум — бесплатно: поймал Обычного первого вида зоны 1, запас пуст как был
			throwRolls(0.1, 0, 0.9) -- Common, первый вид зоны, не босс
			local result = throwOnce(A, "Boom", true)
			check(
				result.zone == 1 and result.rarity == "Common" and not result.sold,
				"выстрел Бумом не поймал"
			)
			check(next(DataService.Lovibums(A)) == nil, "бесплатный Бум изменил запас")
			local uid = ItemRegistry.GetCarriedBy(A)
			check(uid ~= nil and uid == result.uid, "монстр не в руках")
			-- в музей: постамент и первый доход
			local plotA = plotOf(A)
			near(A, plotA.showcases[1])
			MuseumService.Handlers.Display(A, plotA, 1)
			local entry = ItemRegistry.Get(uid :: string)
			check(entry ~= nil and entry.state == "Displayed", "монстр не на постаменте")
			IncomeService.Handlers.Tick({ A })
			local income = A:GetAttribute("Income")
			check(
				type(income) == "number" and income > 0 and data.coins == income,
				("нет первого дохода: монет %s, доход %s"):format(
					tostring(data.coins),
					tostring(income)
				)
			)
			-- снова и снова — бесплатно
			throwRolls(0.1, 0, 0.9)
			local again = throwOnce(A, "Boom", true)
			check(
				again.zone == 1 and next(DataService.Lovibums(A)) == nil,
				"второй бесплатный выстрел"
			)
			ThrowService.SellCarried(A)
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)
test(
	"D119 обучение: 6 шагов по событиям игры — полоса, выстрел, постамент (бросил, поднял), доход, карточка, качалка; назад при выходе из пушки и потере монстра; чужие события шаг не двигают; первого монстра ставит и ночью",
	function(A, _B, ctx)
		ensureDay()
		local GuideService = require(Server.Services.GuideService)
		local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
		local guideCfg = GameConfig.Guide
		check(
			DataService.GetData(A).guide.step == 0,
			"у опытного профиля обучение не пройдено"
		)
		local S = TestPlayer.new("Тест_ученик")
		S.UserId = A.UserId + 7400
		ctx.track(S)
		check(PlayerSession.Join(S, { mock = true }), "новичок не вошёл")
		local hold, longest = guideCfg.EarnHold, guideCfg.TrainMax
		local ok, err = pcall(function()
			guideCfg.EarnHold = 1
			local data = DataService.GetData(S)
			local plot = plotOf(S)
			local function sent(): any
				return lastSent(S, Remotes.Names.GuideChanged)
			end
			-- шаг в профиле, атрибутом (D116: по нему клиент решает, видна ли кнопка «To Cannon») и у клиента
			local function at(want: number, name: string?, why: string)
				local got, last = data.guide.step, sent()
				check(got == want, ("%s: шаг %s вместо %d"):format(why, tostring(got), want))
				check(S:GetAttribute("GuideStep") == want, why .. ": атрибут GuideStep не тот")
				check(
					if name then last and last.step == name and last.index == want and last.total == 6 else true,
					why .. ": клиенту ушёл не тот шаг"
				)
			end
			at(1, "Strip", "после входа")
			check(sent().target and sent().target.Name == "GuideStrip", "нет цели «полоса»")
			for _, event in { "Trained", "Earned", "RaidSeen", "Left", "Lost" } do
				GuideService.Event(S, event)
				at(1, nil, "событие " .. event .. " на шаге 1")
			end
			GymService.OnTrained(S, 500) -- покачался раньше времени: пушку это не перескакивает
			at(1, nil, "качалка на шаге 1")

			onPad(S)
			at(2, "Shoot", "сел в пушку")
			ThrowService.Handlers.Reset()
			at(1, "Strip", "вышел из пушки")

			-- бесплатный Бум: посадка и выстрел — тем же путём, что в игре
			throwRolls(0.1, 0, 0.9)
			local result = throwOnce(S, "Boom", true)
			check(result.zone == 1 and not result.sold, "выстрел Бумом не поймал")
			at(3, "Display", "после выстрела")
			check(
				sent().target == plot.showcases[1],
				"цель шага 3 — не свободный постамент"
			)

			local uid = ItemRegistry.GetCarriedBy(S)
			check(uid, "монстра в руках нет")
			local entry = ItemRegistry.Get(uid)
			CarryService.Drop(S)
			at(3, "Display", "бросил монстра")
			check(
				sent().text == GuideRules.Texts.Dropped and sent().target == entry.part,
				"бросил: нет «Pick your monster up!» и линии к монстру"
			)
			settle()
			S:MoveTo(entry.part.Position + Vector3.new(0, 0, -3))
			CarryService.Handlers.Pickup(S, uid)
			check(
				ItemRegistry.GetCarriedBy(S) == uid
					and sent().text == GuideRules.Texts.Display
					and sent().target == plot.showcases[1],
				"поднял: не вернулись текст и линия к постаменту"
			)
			-- поднял на первом шаге: с полными руками пушка не берёт — сразу к постаменту
			CarryService.Drop(S)
			settle()
			GuideService.Set(S, 1)
			S:MoveTo(entry.part.Position + Vector3.new(0, 0, -3))
			CarryService.Handlers.Pickup(S, uid)
			at(3, "Display", "поднял монстра на шаге 1")
			check(
				sent().text == GuideRules.Texts.Display and sent().locked == false,
				"поднял на шаге 1: не «Put your monster here!»"
			)

			-- первого монстра новичок ставит в любую фазу, и ночью тоже
			TimeService.SkipTo("Night", -2)
			task.wait(0.3)
			check(
				MuseumService.CanBypassLock(S, uid),
				"первого монстра ночью нельзя поставить"
			)
			near(S, plot.showcases[1])
			S:ClearSent()
			MuseumService.Handlers.Display(S, plot, 1)
			at(4, "Earn", "после постамента")
			check(
				not table.find(S:NoticeKeys(), "Museum.Displayed"),
				"«Displayed: …» закрывает монстра на шаге 4"
			)
			check(
				not MuseumService.CanBypassLock(S, uid),
				"второго монстра можно ставить ночью"
			)
			local last = sent()
			check(
				last.target == plot.showcases[1]
					and string.sub(last.text.key, 1, 10) == "Guide.Earn"
					and last.text.args[1] == IncomeService.Of(entry.itemId, entry.rarity, entry.zone),
				"шаг 4: не тот доход или цель"
			)
			ensureDay()
			check(
				waitUntil(function()
					return data.guide.step == 5
				end, 3),
				"через EarnHold не шаг 5"
			)
			at(5, "Raid", "после дохода")
			check(
				if GameTime.Nobody() then sent().text == GuideRules.NoRaid else sent().text.key == "Guide.RaidIn",
				"у карточки нет минут"
			)
			GymService.OnTrained(S, 500)
			GuideService.Event(S, "Shot")
			at(5, "Raid", "качалка и выстрел на шаге 5")
			GuideService.Event(S, "RaidSeen")
			at(6, "Train", "карточка закрыта")
			check(sent().target and sent().target.Name == "GuideField", "нет линии к полю качалки")
			GymService.OnTrained(S, guideCfg.TrainStrength - 1)
			at(6, nil, "силы ещё мало")
			GymService.OnTrained(S, guideCfg.TrainStrength)
			at(0, nil, "сила набрана")
			check(
				sent().note == GuideRules.Texts.Ready and sent().seconds == guideCfg.NoteHold,
				"нет «You're ready!»"
			)

			-- качалка кончается и сама; прежний таймер новый шаг не трогает
			guideCfg.TrainMax = 1
			GuideService.Set(S, 6)
			GuideService.Set(S, 1)
			task.wait(1.4)
			at(1, "Strip", "таймер прошлого шага")
			GuideService.Set(S, 6)
			check(
				waitUntil(function()
					return data.guide.step == 0
				end, 3),
				"качалка не кончилась по времени"
			)
		end)
		guideCfg.EarnHold, guideCfg.TrainMax = hold, longest
		throwCleanup()
		ensureDay()
		if not ok then
			error(err, 0)
		end
	end
)
test(
	"D119 «Skip»: с любого шага — пройдено и одно напоминание о Судной ночи; при шаге 0 сервер всё равно отвечает; монстр пропал — снова полоса",
	function(A, _B, ctx)
		ensureDay()
		local GuideService = require(Server.Services.GuideService)
		local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
		local data = DataService.GetData(A)
		local function sent(): any
			return lastSent(A, Remotes.Names.GuideChanged)
		end
		local function answers(): number
			local count = 0
			for _, event in A.Sent do
				count += if event.name == Remotes.Names.GuideChanged then 1 else 0
			end
			return count
		end
		local ok, err = pcall(function()
			for step = 1, 6 do
				GuideService.Set(A, step)
				A:ClearSent()
				GuideService.Handlers.Skip(A)
				local last = sent()
				check(
					data.guide.step == 0 and A:GetAttribute("GuideStep") == 0,
					("«Skip» на шаге %d не сработал"):format(step)
				)
				local right = if GameTime.Nobody()
					then last.note == GuideRules.NoRaid
					else last.note.key == "Guide.Skipped" and last.note.args[1] >= 1
				check(
					answers() == 1 and right,
					("«Skip» на шаге %d: не одно напоминание"):format(step)
				)
			end
			A:ClearSent()
			GuideService.Handlers.Skip(A)
			check(answers() == 1 and sent() == nil, "на «Skip» при шаге 0 нет ответа")

			-- шаг 3, монстр в хранилище: он ждёт открытия постаментов (на панели — отсчёт)
			local plot = plotOf(A)
			carry(ctx, A, TEST_ITEM)
			GuideService.Set(A, 3)
			A:MoveTo(plot.chest.Position + Vector3.new(0, 0, -3))
			InventoryService.Handlers.StoreCarried(A, plot)
			check(not ItemRegistry.GetCarriedBy(A), "монстр не лёг в хранилище")
			check(
				data.guide.step == 3 and sent().step == "Display" and sent().locked == true,
				"в хранилище: клиент не знает, что монстр ждёт постамента"
			)

			carry(ctx, A, TEST_ITEM)
			GuideService.Set(A, 3)
			ItemRegistry.Discard(ItemRegistry.GetCarriedBy(A) :: string, "тест")
			check(data.guide.step == 1 and sent().step == "Strip", "монстр пропал — не шаг 1")
		end)
		GuideService.Set(A, 0)
		if not ok then
			error(err, 0)
		end
	end
)
test(
	"D119 шаг 3: бросил одного монстра и поднял другого — панель и линия ведут того, что в руках",
	function(A, _B, ctx)
		ensureDay()
		local GuideService = require(Server.Services.GuideService)
		local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
		local plot = plotOf(A)
		local function sent(): any
			return lastSent(A, Remotes.Names.GuideChanged)
		end
		-- бросил uid: панель зовёт к нему
		local function drop(uid: string)
			CarryService.Drop(A)
			local entry = ItemRegistry.Get(uid)
			check(entry and entry.state == "OnMap", "монстр не лёг на пол")
			check(
				sent().text == GuideRules.Texts.Dropped and sent().target == entry.part,
				"бросил: панель зовёт не к этому монстру"
			)
			settle()
			A:ClearSent()
		end
		local ok, err = pcall(function()
			near(A, plot.showcases[1])
			GuideService.Set(A, 3)
			drop(carry(ctx, A, TEST_ITEM))
			local second = carry(ctx, A, TEST_ITEM)
			local last = sent()
			check(last, "поднял другого: панель не обновилась")
			check(
				last.step == "Display" and last.text == GuideRules.Texts.Display and last.target == plot.showcases[1],
				"поднял другого, а панель зовёт не к постаменту"
			)
			drop(second)
		end)
		GuideService.Set(A, 0)
		if not ok then
			error(err, 0)
		end
	end
)
test(
	"D125 шаг 3: брошенный монстр сам вернулся в инвентарь — шаг тот же, панель ведёт к постаменту; вышел с монстром в руках, и сервер закрыл профиль раньше выхода — после входа шаг 3 и тот же монстр",
	function(A, _B, ctx)
		ensureDay()
		local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
		local cfg = GameConfig.Spawn
		local despawn, blink = cfg.LooseDespawnTime, cfg.LooseBlinkTime
		local userId = A.UserId + 7700
		local function student(): any
			local S = TestPlayer.new("Тест_ученик_ноша")
			S.UserId = userId
			ctx.track(S)
			check(PlayerSession.Join(S, { mock = true }), "ученик не вошёл")
			return S
		end
		local ok, err = pcall(function()
			local S = student()
			-- шаг 3 — в профиле, на экране — постамент для монстра uid
			local function atPedestal(uid: string, why: string)
				local last = lastSent(S, Remotes.Names.GuideChanged)
				check(
					DataService.GetData(S).guide.step == GuideRules.Events.Displayed,
					why .. ": шаг " .. tostring(DataService.GetData(S).guide.step)
				)
				check(
					last and last.step == "Display" and last.text == GuideRules.Texts.Display and last.locked == true,
					why .. ": панель зовёт не к постаменту"
				)
				local entry = ItemRegistry.Get(uid)
				check(entry and entry.state == "Stored", why .. ": монстра нет в инвентаре")
			end
			near(S, plotOf(S).showcases[1])
			cfg.LooseDespawnTime, cfg.LooseBlinkTime = 1, 0.5
			local uid = carry(ctx, S, TEST_ITEM)
			CarryService.Drop(S)
			check(
				lastSent(S, Remotes.Names.GuideChanged).text == GuideRules.Texts.Dropped,
				"бросил: нет «Pick your monster up!»"
			)
			check(
				waitUntil(function()
					return DataService.HasItem(S, uid)
				end, 4),
				"монстр не вернулся"
			)
			atPedestal(uid, "вернулся сам")
			for _, shutdown in { false, true } do
				near(S, plotOf(S).showcases[1])
				settle()
				local held = carry(ctx, S, TEST_ITEM)
				if shutdown then
					DataService.Handlers.Profile(S):EndSession()
				end
				leave(S)
				S = student()
				atPedestal(held, if shutdown then "остановка сервера" else "выход")
			end
		end)
		cfg.LooseDespawnTime, cfg.LooseBlinkTime = despawn, blink
		if not ok then
			error(err, 0)
		end
	end
)
test(
	"D119 первая Судная ночь новичка: накопи → купи → поставь → закрыта, и защита кончилась (D129); второе устройство не продаётся; защищённого украсть и сломать дверь нельзя одну ночь; бей воров; итог утром",
	function(A, B, ctx)
		local RaidGuideService = require(Server.Services.RaidGuideService)
		local data = DataService.GetData(A)
		local cfg = GameConfig.Newcomer
		local function hint(): any
			return lastSent(A, Remotes.Names.RaidHint)
		end
		local function serve(seconds: number)
			RaidGuideService.Handlers.Serve(A, seconds)
		end
		local function act(...)
			DefenseService.Handlers.Action(A, ...)
			task.wait(0.3) -- не чаще RateLimits.Storage
		end
		ensureDay()
		data.museumLevel = 1
		data.newcomer = { hint = 0, shown = {} }
		displayOwn(ctx, A, 1)
		local ok, err = pcall(function()
			local price = DefenseService.Door(A).price :: number
			data.coins = price - 1
			TimeService.SkipTo("Preparation", -3)
			serve(GameConfig.Guide.NoteHold)
			check(
				hint() and hint().text.key == "Newcomer.Save" and hint().text.args[1] == price,
				"не «накопи»"
			)
			check(data.newcomer.hint > 0, "секунды подсказки не идут")
			data.coins = 1e5
			serve(0)
			check(hint().text == "Buy a Steel Door!" and hint().door == true, "нет «купи дверь»")
			-- ночь началась, а двери нет: строка и пульс щита уходят в тот же такт, не дожидаясь строк ночи
			TimeService.SkipTo("DoomNight", -1)
			serve(0)
			check(hint() == nil, "«Buy a Steel Door!» висит и ночью")
			data.newcomer.night = nil
			TimeService.SkipTo("Preparation", -3)
			serve(0)
			check(
				hint().text == "Buy a Steel Door!",
				"в подготовку подсказка не вернулась"
			)
			act("BuyDefense", "Door")
			serve(0)
			check(hint().text == "Put the Steel Door at the entrance!", "нет «поставь дверь»")
			check(
				DefenseService.Door(A).room,
				"купленная дверь заняла место у самой себя"
			)
			act("Install", "Door", "Entrance")
			local coins = data.coins
			act("BuyDefense", "Trap")
			check(data.coins == coins, "мест нет, а второе устройство продано")
			serve(0)
			check(
				hint().text == "Door closed! Wait for the night" and hint().seconds == cfg.LineHold,
				"нет «дверь закрыта»"
			)
			check(
				data.newcomer.hint >= cfg.HintSeconds,
				"закрытая в подготовку дверь не сняла защиту"
			)
			data.newcomer.hint = 0 -- дальше — тот, кто дверь закрыть не успел

			doomNight()
			serve(0)
			local event = GameTime.DoomEventId(GameTime.Now())
			check(data.newcomer.night == event, "ночь защиты не записана")
			local refusal = "This player is new — try another museum"
			B:MoveTo(plotOf(A).floorOrigin * Vector3.new(0, 3, -4))
			DefenseService.Handlers.HackBegin(B, A, plotOf(A))
			check(B:WasNotified(refusal), "взлом двери новичка не отклонён")
			-- выбросило у двери: взлом тут не поможет — та же строка, а не «break it open first»
			B:ClearSent()
			B:MoveTo(plotOf(A).showcases[1].Position + Vector3.new(0, 0, -6))
			DefenseService.Handlers.Tick()
			check(
				B:WasNotified(refusal) and not B:WasNotified("Steel Door: break it open first"),
				"у двери новичка советуют взлом: " .. table.concat(B:Notices(), "; ")
			)
			DefenseService.Handlers.Museum(A.UserId).hacked = true -- двери как нет: крадут изнутри
			B:ClearSent()
			steal(B, A, 1, 0)
			check(
				ItemRegistry.GetCarriedBy(B) == nil and TheftService.Current(B) == nil,
				"у новичка начали красть"
			)
			check(B:WasNotified(refusal), "вору не сказали «это новичок»")
			-- красть у него нельзя, дверь взломана: «бей воров» не пишем и показанной не считаем (D127)
			RaidGuideService.Handlers.Session(A).free = 0
			serve(0)
			local night = hint()
			check(
				not (night and night.text == "Hit thieves near your monster!") and not data.newcomer.shown.Hit,
				"защищённого новичка зовут бить воров"
			)

			RaidGuideService.Handlers.Session(A).free = 0
			TimeService.SkipTo("DoomNight", -(cfg.NightDelay + 1))
			data.newcomer.night = GameTime.DoomEventId(GameTime.Now()) - 1 -- защита уже была в прошлую ночь
			serve(0)
			check(hint().text == "Hit thieves near your monster!", "нет «бей воров»")
			near(B, plotOf(A).showcases[1])
			TheftService.Handlers.Begin(B, plotOf(A), 1)
			check(
				TheftService.Current(B) ~= nil,
				"вторую ночь новичок всё ещё под защитой"
			)
			TheftService.Handlers.Cancel(B)
			serve(0)

			-- такая же строка о деньгах — и после первой ночи: дождаться её (она на 4 с позже денег, D127)
			local earned = Loc.Msg("Raid.Morning", NumberFormat.Short(IncomeService.TotalFor(A.UserId) * 120))
			local function told(): boolean
				return eventually(5, function()
					return A:WasNotified(earned)
				end)
			end
			check(told(), "нет денег за первую ночь: " .. table.concat(A:Notices(), "; "))
			RaidGuideService.Handlers.Session(A).free = 0
			DataService.SetStat(A, "lossEvent", -1)
			A:ClearSent()
			TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + cfg.MorningDelay + 2))
			serve(0)
			serve(0)
			-- монстры целы — вместо строки новичка деньги, как всем (D126 п. 9); унесли — его строка
			check(told(), "нет утренних денег: " .. table.concat(A:Notices(), "; "))
			check(
				data.newcomer.shown.Morning and hint() == nil,
				"монстры целы, а строка новичку: " .. tostring(hint() and hint().text)
			)
			data.newcomer.shown.Morning = nil
			RaidGuideService.Handlers.Session(A).night = event
			DataService.SetStat(A, "lossEvent", event)
			serve(0)
			check(
				hint().text == "A thief took one monster. Go catch a new one!",
				"нет строки о потере: " .. tostring(hint().text)
			)
		end)
		data.newcomer = nil
		DefenseService.Handlers.EndNight()
		if not ok then
			error(err, 0)
		end
	end
)

-- Тихая ночь (D126 п. 12, D129) ──────────────────────────────────────────────────────────────────────────────────
do
	local QuietNightService = require(Server.Services.QuietNightService)

	-- Кого считать на сервере: настоящий игрок Studio — не в счёт.
	local function present(...: any)
		local list = { ... }
		QuietNightService.Owners = function()
			return list
		end
	end

	-- Перейти к фазе расписания на первую секунду, разрешив кругу стать тихим; что объявил сервер.
	local function toPhase(phase: GameTime.Phase): GameTime.State
		TimeService.SkipTo(phase, -1, true)
		task.wait(0.3) -- подписчики фазы и хотя бы один такт времени
		local state = TimeService.Current()
		check(
			ReplicatedStorage:GetAttribute("Phase") == state.phase
				and ReplicatedStorage:GetAttribute("PhaseEndsAt") == state.endsAt,
			"атрибуты фазы — не те, что на сервере"
		)
		return state
	end

	local function quietTest(name: string, fn: (any, any, Context) -> ())
		test(name, function(A, B, ctx)
			if not GameConfig.Time.QuietNight then
				ctx.note("тихая ночь выключена")
				return
			end
			local function loudDay()
				TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
				task.wait(0.3)
				check(GameTime.Quiet() == nil, "SkipTo не вернул громкий круг")
			end
			loudDay()
			local ok, err = pcall(fn, A, B, ctx)
			QuietNightService.Owners = nil
			loudDay()
			if not ok then
				error(err, 0)
			end
		end)
	end

	quietTest(
		"D126 тихая ночь: один на сервере — вместо подготовки день без новой фазы, вместо Судной ночи лунная, утром сдачи нет; вошёл второй — не передумали",
		function(A, B, ctx)
			local changes = 0
			TimeService.OnPhaseChanged(function()
				changes += 1
			end)
			displayOwn(ctx, A, 1)
			displayOwn(ctx, B, 1)
			giveSpares()
			present(A)
			TimeService.SkipTo("Preparation", GameConfig.Time.QuietLead + 1, true)
			local before = TimeService.Current()
			check(before.phase == "Day" and GameTime.Quiet() == nil, "решили раньше времени")
			task.wait(0.1)
			changes = 0
			check(
				waitUntil(function()
					return GameTime.Quiet() ~= nil
				end, 3),
				"один на сервере, а круг не тихий"
			)
			check(
				GameTime.Now() < before.endsAt,
				"решили уже в подготовку: фаза успела смениться"
			)
			local night = before.endsAt + GameConfig.Time.PreparationLength
			check(
				GameTime.Quiet() == before.cycle and ReplicatedStorage:GetAttribute("PhaseEndsAt") == night,
				"день не продлился до ночи"
			)
			task.wait(before.endsAt - GameTime.Now() + 0.5)
			local now = GameTime.Now()
			check(
				ReplicatedStorage:GetAttribute("Phase") == "Day" and changes == 0 and GameTime.ExhibitLock(now) == nil,
				"началась подготовка"
			)
			local nextNight = night + GameTime.CycleLength()
			check(
				GameTime.NextDoomAt(now) == nextNight
					and GameTime.NextPrepAt(now) == nextNight - GameConfig.Time.PreparationLength,
				"ближайшая Судная ночь — не в следующем круге"
			)

			present(A, B)
			local state = toPhase("DoomNight")
			check(state.phase == "Night" and state.startsAt == night, "ночь не лунная: " .. state.phase)
			now = GameTime.Now()
			check(
				GameTime.DoomEventId(now) == nil and GameTime.TheftPhase(now) == nil,
				"в лунную ночь можно красть"
			)
			near(B, plotOf(A).showcases[1])
			TheftService.Handlers.Begin(B, plotOf(A), 1)
			check(TheftService.Current(B) == nil, "в лунную ночь начали красть")
			check(
				plotOf(A).model:GetAttribute("RaidSign") == nil,
				"в лунную ночь над музеем знак"
			)
			state = toPhase("Day")
			check(
				state.phase == "Day" and state.cycle == before.cycle + 1 and GameTime.ExhibitLock(GameTime.Now()) == nil,
				"после тихой ночи — окно доставки"
			)
			check(
				DataService.GetData(A).coins == 0 and not A:WasNotified("Raid.Morning"),
				"после тихой ночи — утренние деньги"
			)
		end
	)

	quietTest(
		"D126 тихая ночь: двое — громкая; посреди подготовки и ночи не меняется; вор вышел в подготовку — Судная ночь всё равно идёт (D129)",
		function(A, B, ctx)
			displayOwn(ctx, A, 1)
			present(A, B)
			check(
				toPhase("Preparation").phase == "Day",
				"у двоих один монстр на всех, а круг громкий"
			)
			giveSpares()
			check(toPhase("Preparation").phase == "Preparation", "двое, а подготовки нет")
			present(A)
			TimeService.Update()
			check(
				TimeService.Current().phase == "Preparation",
				"посреди подготовки передумали"
			)
			present(A, B)
			check(toPhase("DoomNight").phase == "DoomNight", "двое, а Судной ночи нет")
			present(A)
			TimeService.Update()
			check(TimeService.Current().phase == "DoomNight", "посреди ночи передумали")

			present(A, B)
			check(
				toPhase("Preparation").phase == "Preparation",
				"двое, а второй подготовки нет"
			)
			present(A)
			local state = toPhase("DoomNight")
			check(
				state.phase == "DoomNight" and GameTime.Quiet() ~= state.cycle,
				"подготовку объявили, а ночь — " .. state.phase
			)
		end
	)

	quietTest(
		"D126 тихая ночь: одни новички без дверей — подготовка и Судная ночь идут, украсть нельзя ни у кого; ночь защиты записана тем, у кого стоит монстр; на вторую её уже нет",
		function(A, B, ctx)
			local RaidGuideService = require(Server.Services.RaidGuideService)
			local RaidService = require(Server.Services.RaidService)
			local players = { A, B }
			for i = 1, 3 do -- вместе пятеро; настоящий игрок Studio занимает один из пяти участков
				local C = TestPlayer.new("Тест_новичок" .. i)
				ctx.track(C)
				if not join(C) then
					break
				end
				table.insert(players, C)
			end
			for i, player in players do
				DataService.GetData(player).newcomer = { hint = 0, shown = {} }
				if i < #players then
					displayOwn(ctx, player, 1)
				end
			end
			giveSpares()
			ctx.note(#players .. " новичков, у последнего музей пуст")
			present(table.unpack(players))
			check(
				toPhase("Preparation").phase == "Preparation",
				"новичков в начале подготовки сочли недоступными"
			)
			local state = toPhase("DoomNight")
			check(
				state.phase == "DoomNight" and GameTime.Quiet() == nil,
				"подготовку объявили, а ночь — " .. state.phase
			)
			for i, player in players do
				RaidGuideService.Handlers.Serve(player, 0)
				check(
					RaidService.Block(player, state.cycle) == "Newcomer",
					("%s: грабить нельзя — %s"):format(
						player.Name,
						tostring(RaidService.Block(player, state.cycle))
					)
				)
				local want = if i < #players then state.cycle else nil
				check(
					DataService.GetData(player).newcomer.night == want,
					player.Name
						.. ": ночь защиты — "
						.. tostring(DataService.GetData(player).newcomer.night)
				)
			end
			check(
				toPhase("Preparation").phase == "Preparation",
				"вторая подготовка не началась"
			)
			state = toPhase("DoomNight")
			check(
				state.phase == "DoomNight" and RaidService.Block(A, state.cycle) == nil,
				"вторая ночь новичков — под защитой"
			)
		end
	)

	quietTest(
		"D126 тихая ночь с поставленной дверью: дверь сразу в запасе, модели нет; музей не закрылся, удары не бьют; утром дверь на месте; вор вышел после объявления — дверь стоит всю Судную ночь (D129)",
		function(A, B, ctx)
			DataService.AddCoins(A, 1e6)
			displayOwn(ctx, A, 1)
			giveSpares()
			local function door(why: string): any
				present(A, B)
				check(toPhase("Preparation").phase == "Preparation", why .. ": подготовки нет")
				DefenseService.Handlers.Action(A, "BuyDefense", "Door")
				settle()
				DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
				local device = DefenseService.Handlers.Museum(A.UserId).installed.Door
				check(device and defenseStock(A, "Door") == 0, why .. ": дверь не встала")
				present(A)
				return device
			end
			-- тихой стала посреди подготовки (время перевели в её середину)
			local device = door("тихая")
			local inside = plotOf(A).floorOrigin * SPOT.Yard
			B:MoveTo(inside)
			B:ClearSent()
			TimeService.SkipTo("DoomNight", 5, true)
			task.wait(0.3)
			check(
				TimeService.Current().phase == "Day",
				"в середине подготовки не передумали: " .. TimeService.Current().phase
			)
			check(
				defenseStock(A, "Door") == 1 and next(DataService.Defense(A).installed) == nil,
				"дверь не вернулась в запас"
			)
			check(
				device.model.Parent == nil and not DefenseService.Door(A).closed,
				"дверь осталась у входа"
			)
			local state = toPhase("DoomNight")
			check(state.phase == "Night", "ночь — " .. state.phase)
			check(
				(B.Character.PrimaryPart.Position - inside).Magnitude < 0.05
					and not B:WasNotified("The museum closed for the night"),
				"музей закрылся"
			)
			face(A, B, street(A))
			local fb = PvpService.Handlers.Fighter(B)
			PvpService.Handlers.Attack(A)
			check(fb.hp == fb.maxHp, "в лунную ночь удар прошёл")
			toPhase("Day")
			check(defenseStock(A, "Door") == 1, "утром дверь списана")

			DataService.Defense(A).owned = {}
			door("громкая")
			state = toPhase("DoomNight")
			check(
				state.phase == "DoomNight" and DefenseService.Door(A).closed,
				"вор вышел после объявления: ночь — " .. state.phase
			)
		end
	)

	quietTest(
		"D129 объявили подготовку — Судная ночь идёт все 90 с: новички закрыли двери за 15 с, поставили ловушки, один вышел, оба продали монстров до одного",
		function(A, B, ctx)
			local RaidGuideService = require(Server.Services.RaidGuideService)
			local RaidService = require(Server.Services.RaidService)
			local need = GameConfig.Newcomer.HintSeconds
			local players = { A, B }
			for _, player in players do
				DataService.AddCoins(player, 1e6)
				displayOwn(ctx, player, 1)
			end
			local function guard(kind: string, spot: string)
				for _, player in players do
					DefenseService.Handlers.Action(player, "BuyDefense", kind)
				end
				settle()
				for _, player in players do
					DefenseService.Handlers.Action(player, "Install", kind, spot)
					check(
						DefenseService.Handlers.Museum(player.UserId).installed[kind] ~= nil,
						player.Name .. " не поставил " .. kind
					)
				end
			end
			local cases: { { name: string, block: string?, act: () -> () } } = {
				{
					name = "двери за 15 с",
					act = function()
						guard("Door", "Entrance")
					end,
				},
				{
					name = "ловушки вместо дверей",
					block = "Newcomer",
					act = function()
						guard("Trap", SPOT.Trap)
					end,
				},
				{
					name = "один вышел",
					block = "Newcomer",
					act = function()
						present(A)
					end,
				},
				{
					name = "не новички, продали до одного",
					block = "Only",
					act = function()
						for _, player in players do
							for _, uid in ItemRegistry.GetOwnedBy(player.UserId) do
								local entry = ItemRegistry.Get(uid)
								if entry and entry.state == "Stored" then
									InventoryService.Handlers.Action(player, "Sell", uid)
								end
							end
							check(
								DataService.CountItems(player) == 1,
								player.Name .. ": монстров не один"
							)
						end
					end,
				},
			}
			for _, case in cases do
				giveSpares()
				for _, player in players do
					DataService.GetData(player).newcomer = if case.block == "Only"
						then nil
						else { hint = 0, shown = {} }
				end
				present(A, B)
				-- первое решение — уже здесь: перевели время в подготовку, до ночи 15 с
				TimeService.SkipTo("DoomNight", 15, true)
				task.wait(0.3)
				check(
					TimeService.Current().phase == "Preparation",
					case.name .. ": подготовка — " .. TimeService.Current().phase
				)
				case.act()
				for _, player in players do
					RaidGuideService.Handlers.Serve(player, 0)
				end
				local state = toPhase("DoomNight")
				check(
					state.phase == "DoomNight"
						and GameTime.Quiet() == nil
						and state.endsAt - state.startsAt == GameConfig.Time.DoomNightLength,
					("%s: ночь — %s, %g с"):format(case.name, state.phase, state.endsAt - state.startsAt)
				)
				for _, player in players do
					local data = DataService.GetData(player)
					check(
						RaidService.Block(player, state.cycle) == case.block,
						("%s: %s, грабить нельзя — %s"):format(
							case.name,
							player.Name,
							tostring(RaidService.Block(player, state.cycle))
						)
					)
					local record = data.newcomer
					check(
						record == nil or (record.hint >= need) == (case.block == nil),
						("%s: %s, защита новичка — %s"):format(
							case.name,
							player.Name,
							tostring(record and record.hint)
						)
					)
				end
				toPhase("Day")
			end
			for _, player in players do
				DataService.GetData(player).newcomer = nil
			end
		end
	)

	quietTest(
		"D126 тихая ночь: сервер запустился в подготовку или Судную ночь — круг сразу тихий, днём — нет",
		function(A, B, ctx)
			displayOwn(ctx, A, 1)
			giveSpares()
			present(A, B)
			QuietNightService.Handlers.Start()
			check(GameTime.Quiet() == nil, "запуск днём сделал круг тихим")
			for _, phase in { "Preparation", "DoomNight" } :: { GameTime.Phase } do
				check(toPhase(phase).phase == phase, "двое, а круг не громкий: " .. phase)
				QuietNightService.Handlers.Start()
				TimeService.Update()
				local state = TimeService.Current()
				check(
					GameTime.Quiet() == state.cycle and state.phase == (if phase == "DoomNight" then "Night" else "Day"),
					phase .. ": после запуска — " .. state.phase
				)
				TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
			end
		end
	)

	quietTest(
		"D126 тихая ночь: SkipTo (тесты, TimeSkip, кнопка Raid) тихой её не делает, следующий круг — по общему правилу",
		function(A, _B, ctx)
			displayOwn(ctx, A, 1)
			present(A)
			TimeService.SkipTo("Preparation", 0.8)
			task.wait(1.3)
			check(TimeService.Current().phase == "Preparation", "подготовка после SkipTo — тихая")
			TimeService.SkipTo("DoomNight", 0.8)
			task.wait(1.3)
			check(
				TimeService.Current().phase == "DoomNight" and GameTime.Quiet() == nil,
				"Судная ночь после SkipTo — тихая"
			)
			local loud = TimeService.Current().cycle
			TimeService.SkipTo("DoomNight", -1)
			check(TimeService.Current().phase == "DoomNight", "SkipTo посреди ночи — тихая")
			check(TimeService.Current().cycle == loud + 1, "SkipTo не дошёл до следующей ночи")
			check(toPhase("Preparation").phase == "Day", "следующий круг не стал тихим")
		end
	)
end

test(
	"D120 вход: первый раз — на спавне, потом — в своём музее, на полу, лицом в зал и на свободном месте; из пушки не переносит",
	function(A, B, ctx)
		ensureDay()
		local ArrivalService = require(Server.Services.ArrivalService)
		local S = TestPlayer.new("Тест_вход")
		S.UserId = A.UserId + 7500
		ctx.track(S)
		local before = S.Character.PrimaryPart.Position
		check(PlayerSession.Join(S, { mock = true }), "новичок не вошёл")
		check(
			DataService.Visits(S) == 1
				and S:GetAttribute("Arrived") == true
				and S:GetAttribute("ArriveAt") == nil
				and (S.Character.PrimaryPart.Position - before).Magnitude < 3,
			"первый вход: игрока перенесло"
		)
		local ok, err = pcall(function()
			for _, player in { A, B } do
				player:MoveTo(MapLayout.Spawn.position + Vector3.new(0, 3, 0))
				check(ArrivalService.ToMuseum(player), "не перенесло в музей")
				local plot = plotOf(player)
				local root = player.Character.PrimaryPart :: BasePart
				local humanoid = player.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
				local spot = ArrivalService.Spot(plot, root, humanoid)
				check((root.Position - spot.Position).Magnitude < 1, "стоит не на своём месте")
				check(player:GetAttribute("ArriveAt") == spot, "клиенту не ушло место")
				check(MuseumSpace.Inside(plot, root.Position), "место — не в музее")
				check(
					spot.LookVector:Dot(plot.floorOrigin:VectorToWorldSpace(Vector3.zAxis)) > 0.99,
					"смотрит не в зал"
				)
				local params = OverlapParams.new()
				params.FilterDescendantsInstances = { player.Character }
				params.RespectCanCollide = true
				local body = spot * CFrame.new(0, 0.6, 0) -- выше пола
				local touching = workspace:GetPartBoundsInBox(body, Vector3.new(4, 4.5, 4), params)
				check(
					#touching == 0,
					"место занято: " .. (if touching[1] then touching[1]:GetFullName() else "")
				)
			end
			onPad(A)
			check(ThrowService.InCannon(A), "не сел в пушку")
			check(not ArrivalService.ToMuseum(A), "перенесло из пушки")
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)
test(
	"D119 постамент стал шире: стоявшие вплотную — на полу перед табличкой лицом к монстру, занято — рядом, закреплённый (Pin) — на новом месте; поворот и такая же редкость никого не двигают; монстр не твёрдый",
	function(A, B, ctx)
		ensureDay()
		local PedestalRoom = require(Server.Util.PedestalRoom)
		local plot = plotOf(A)
		local showcase = plot.showcases[2]
		local ahead = MuseumSet.Reach.PlaqueAhead
		local block: Part? = nil
		PedestalRoom.Extra[A], PedestalRoom.Extra[B] = true, true
		local ok, err = pcall(function()
			local function floorOf(): CFrame
				return showcase.CFrame * CFrame.new(0, -showcase.Size.Y / 2, 0)
			end
			local function put(player: any, x: number, z: number)
				player:MoveTo((floorOf() * CFrame.new(x, 1, z)).Position)
			end
			local function at(player: any): CFrame
				return floorOf():ToObjectSpace(player.Character.PrimaryPart.CFrame)
			end
			local function exitAt(): number
				return PartBuilder.PlaqueAt(showcase).Z - ahead
			end
			local edge = showcase.Size.X / 2 + 0.6
			-- A выставляет Редкого, B стоит вплотную сбоку: оба внутри новой тумбы
			local uid = carry(ctx, A, "Z1DaisywingDragonfly", "Rare")
			put(A, 0, -edge)
			put(B, edge, 0)
			MuseumService.Handlers.Display(A, plot, 2)
			local entry = ItemRegistry.Get(uid) :: any
			check(entry.state == "Displayed", "Редкий не встал на место")
			check(entry.part.CanCollide == false, "монстр на постаменте твёрдый")
			for _, who in { { A, "хозяин" }, { B, "сосед" } } do
				local pos = at(who[1])
				check(
					math.abs(pos.Position.X) < 0.05 and math.abs(pos.Position.Z - exitAt()) < 0.05,
					("%s в (%.1f, %.1f), ждали (0, %.1f)"):format(
						who[2],
						pos.Position.X,
						pos.Position.Z,
						exitAt()
					)
				)
				check(pos.LookVector.Z > 0.99, who[2] .. " не лицом к монстру")
				local body = who[1].Character
				local stand = Standing.Height(body.PrimaryPart, body.Humanoid)
				check(
					math.abs(pos.Position.Y - stand) < 0.3,
					("%s не на полу: %.2f"):format(who[2], pos.Position.Y)
				)
			end
			ctx.note(("Редкий: выход в %.2f от центра"):format(-exitAt()))
			task.wait(GameConfig.Museum.PedestalRoom.Recheck + 0.2)
			-- поворот: тумба та же — стоящего внутри не трогаем
			put(A, 0, -edge)
			MuseumService.Handlers.Rotate(A, uid)
			check(math.abs(at(A).Position.Z + edge) < 0.05, "поворот сдвинул игрока")
			-- обмен на Эпического (шире): прямо перед табличкой стена — встаёт сбоку от неё; закреплённый — там же
			near(A, plot.chest)
			local epic = carry(ctx, A, "Z1DaisywingDragonfly", "Epic")
			InventoryService.Handlers.StoreCarried(A, plot)
			check((ItemRegistry.Get(epic) :: any).state == "Stored", "Эпический не в инвентаре")
			settle()
			local width = MuseumSet.Layout.Pedestal.Epic[1]
			local z = -(width / 2 + MuseumSet.Layout.Lectern.Offset + ahead)
			block = Instance.new("Part")
			local wall = block :: Part
			wall.Anchored = true
			wall.Size = Vector3.new(1, 6, 1)
			wall.CFrame = floorOf() * CFrame.new(0, 3.2, z)
			wall.Parent = workspace
			put(A, 3, 0)
			MoveGuard.Pin(A)
			task.wait(0.6)
			InventoryService.Handlers.Action(A, "Replace", epic, 2)
			check(
				(ItemRegistry.Get(epic) :: any).state == "Displayed",
				"Эпический не встал вместо Редкого"
			)
			local pos = at(A).Position
			check(
				math.abs(math.abs(pos.X) - width / 4) < 0.05 and math.abs(pos.Z - z) < 0.05,
				("занято: игрок в (%.1f, %.1f), ждали (±%.1f, %.1f)"):format(
					pos.X,
					pos.Z,
					width / 4,
					z
				)
			)
			check(MoveGuard.IsPinned(A), "закрепление снято")
			local violations = A:GetAttribute("MoveViolations") or 0
			MoveGuard.CheckPins()
			check(
				(A:GetAttribute("MoveViolations") or 0) == violations,
				"закреплён на старом месте"
			)
		end)
		MoveGuard.Unpin(A)
		PedestalRoom.Extra[A], PedestalRoom.Extra[B] = nil, nil
		if block then
			block:Destroy()
		end
		if not ok then
			error(err, 0)
		end
	end
)
test(
	"D103 старт новичка: обучение D55 выключено — новый профиль засчитан при загрузке; бесплатный Бум → монстр → доход → магазин открыт, Турбо куплен; улучшение музея доступно",
	function(A, _B, ctx)
		ensureDay()
		local MuseumUpgradeService = require(Server.Services.MuseumUpgradeService)
		-- новый профиль (не «опытный»): в шаблоне обучение — Intro
		local S = TestPlayer.new("Тест_новичок")
		S.UserId = A.UserId + 7300
		ctx.track(S)
		check(PlayerSession.Join(S, { mock = true }), "новичок не вошёл")
		local ok, err = pcall(function()
			local data = DataService.GetData(S)
			check(
				data.tutorial.step == "Done" and S:GetAttribute("Tutorial") == nil,
				"обучение не засчитано при загрузке: " .. tostring(data.tutorial.step)
			)
			check(data.coins == 0 and next(DataService.Lovibums(S)) == nil, "новичок не с нуля")
			local sync = lastSent(S, Remotes.Names.LovibumsChanged)
			check(sync and sync.open == true, "клиенту магазин закрыт")
			-- бесплатный Бум → монстр в руках → постамент → доход
			throwRolls(0.1, 0, 0.9) -- Common, первый вид зоны, не босс
			local result = throwOnce(S, "Boom", true)
			check(result.zone == 1 and not result.sold, "выстрел Бумом не поймал")
			local uid = ItemRegistry.GetCarriedBy(S)
			check(uid ~= nil and uid == result.uid, "монстр не в руках")
			local plot = plotOf(S)
			near(S, plot.showcases[1])
			MuseumService.Handlers.Display(S, plot, 1)
			local entry = ItemRegistry.Get(uid :: string)
			check(entry ~= nil and entry.state == "Displayed", "монстр не на постаменте")
			IncomeService.Handlers.Tick({ S })
			check(data.coins > 0, "нет первого дохода")
			-- магазин открыт: Турбо покупается
			S:ClearSent()
			local price = CatchRules.Price(ThrowRules.ReachZone(data.strength), "Turbo") :: number
			data.coins += price
			local coins = data.coins
			ShopService.Handlers.Action(S, "Buy", "Turbo", price)
			check(
				stockOf(S, "Turbo") == GameConfig.Catch.PerBuy and data.coins == coins - price,
				"Турбо не куплен: " .. table.concat(S:Notices(), "; ")
			)
			-- улучшение музея: проверка обучения не закрывает
			data.coins = 1e12
			local level = data.museumLevel
			MuseumUpgradeService.Handlers.Upgrade(S, level + 1)
			check(data.museumLevel == level + 1, "музей не улучшен: " .. table.concat(S:Notices(), "; "))
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D102 пушка-сервер: на полосе — пушка у игрока (в Workspace, без таблички), вне полосы — отказ, второй игрок — не ближе 14, отказ раз за заход, заряд в стволе, отмена — пушка исчезает, подделка нажатия, полёт ведёт сервер, после выстрела пушка исчезает, приземление, выход посреди полёта",
	function(A, B)
		ensureDay()
		local ok, err = pcall(function()
			giveLovibums(A, "Turbo", 3) -- платный вид: списание проверяется (Бум бесплатный, D121)
			DataService.GetData(A).strength = 0
			local root = A.Character.PrimaryPart
			local edge = MapLayout.ThrowEdge
			local ground = MapLayout.Heights.Ground + 3
			local zMid = (edge.z0 + edge.z1) / 2
			-- вне полосы — сесть нельзя, пушки нет
			A:MoveTo(Vector3.new(0, ground, edge.z1 + 12))
			A:ClearSent()
			check(not ThrowService.Board(A) and A:WasNotified("strip"), "сел вне полосы")
			check(cannonOf(A) == nil, "пушка вне полосы")
			-- заход на полосу: пушка у игрока (видна всем — в Workspace), он в стволе у казны, корень закреплён
			A:MoveTo(Vector3.new(5, ground, zMid))
			ThrowService.Handlers.Watch(A)
			check(
				ThrowService.InCannon(A) and A:GetAttribute("InCannon") == true,
				"заход на полосу не посадил"
			)
			local cannonA = cannonOf(A) :: Model
			check(cannonA and cannonA:IsDescendantOf(workspace), "пушка не в Workspace")
			check(
				cannonA:FindFirstChild("Sign") == nil and type(cannonA:GetAttribute("BornAt")) == "number",
				"у пушки табличка или нет BornAt (облачко)"
			)
			local cfA = cannonA.WorldPivot
			check(
				math.abs(cfA.X - 5) <= 4 and math.abs(cfA.Z - MapLayout.Cannons.z) < 1e-3,
				("пушка не у игрока: x %.1f"):format(cfA.X)
			)
			check(
				(root.Position - Cannon.SeatFrame(cfA).Position).Magnitude < 0.05 and root.Anchored,
				"не в стволе у казны"
			)
			-- второй игрок рядом: его пушка — не ближе 14 стад по x; выход прыжком — пушка исчезает
			B:MoveTo(Vector3.new(8, ground, zMid))
			ThrowService.Handlers.Watch(B)
			local cannonB = cannonOf(B) :: Model
			check(
				ThrowService.InCannon(B) and cannonB and math.abs(cannonB.WorldPivot.X - cfA.X) >= 14 - 1e-3,
				"вторая пушка ближе 14 стад"
			)
			ThrowService.Handlers.Action(B, "Cancel")
			check(
				cannonB:GetAttribute("Vanish") ~= nil and not ThrowService.InCannon(B) and cannonOf(B) == nil,
				"выход не убрал пушку B"
			)
			-- отказ — раз за заход; сесть снова — только сойдя с полосы
			B:SetAttribute("Knocked", true)
			B:MoveTo(Vector3.new(-20, ground, zMid))
			B:ClearSent()
			ThrowService.Handlers.Watch(B)
			check(
				not ThrowService.InCannon(B) and B:WasNotified("you can't move"),
				"в нокауте сел или без отказа"
			)
			B:ClearSent()
			ThrowService.Handlers.Watch(B)
			check(#B:Notices() == 0, "отказ повторился без нового захода")
			B:SetAttribute("Knocked", nil)
			ThrowService.Handlers.Watch(B)
			check(not ThrowService.InCannon(B), "сел без нового захода")
			B:MoveTo(Vector3.new(-20, ground, edge.z1 + 12))
			ThrowService.Handlers.Watch(B)
			B:MoveTo(Vector3.new(-20, ground, zMid))
			ThrowService.Handlers.Watch(B)
			check(ThrowService.InCannon(B), "новый заход не посадил")
			ThrowService.Handlers.Action(B, "Cancel")
			-- отмена заряда прыжком (ThrowAction «Cancel»): шкала закрыта, выход рядом с пушкой, Ловибум цел; заряд на
			-- пушке (виден всем — атрибуты модели) появляется со шкалой и снимается с отменой, пушка исчезает
			check(ThrowService.Start(A, "Turbo"), "заряд не начался")
			local session = ThrowService.Handlers.Session(A)
			check(
				session
					and cannonA:GetAttribute("ChargeAt") == session.startedAt
					and cannonA:GetAttribute("ChargePeriod") == session.period,
				"заряд не виден на пушке"
			)
			ThrowService.Handlers.Action(A, "Cancel")
			check(cannonA:GetAttribute("ChargeAt") == nil, "отмена не сняла заряд с пушки")
			check(cannonA:GetAttribute("Vanish") ~= nil, "отмена не убрала пушку")
			check(
				not ThrowService.InCannon(A)
					and ThrowService.Handlers.Session(A) == nil
					and A:GetAttribute("InCannon") == nil,
				"отмена не сняла с пушки"
			)
			local exit = Cannon.ExitPoint(cfA)
			check(
				Vector3.new(root.Position.X - exit.X, 0, root.Position.Z - exit.Z).Magnitude < 0.05,
				"после отмены не рядом с пушкой"
			)
			check(
				not MapLayout.OnThrowStrip(root.Position),
				"выход — на полосе (снова сел бы сам)"
			)
			check(
				stockOf(A, "Turbo") == 3 and not MoveGuard.IsPinned(A),
				"отмена списала Ловибум или держит капкан"
			)
			-- подделка нажатия: без заряда не принимается; момент «из будущего» — не лучше идеала
			check(not ThrowService.Press(A, workspace:GetServerTimeNow()), "нажатие без заряда")
			onPad(A)
			cannonA = cannonOf(A) :: Model
			check(cannonA, "нет новой пушки")
			cfA = cannonA.WorldPivot
			throwRolls(0.1, 0, 0.9)
			ThrowService.Scale = { period = 2, phase = 0 }
			A:ClearSent()
			check(ThrowService.Start(A, "Turbo"), "заряд не начался")
			check(ThrowService.Press(A, workspace:GetServerTimeNow() + 100), "нажатие не принято")
			local result = lastSent(A, Remotes.Names.ThrowResult)
			check(result and result.quality < 0.2, "подделанный момент дал точность")
			local shotAt = os.clock()
			check(
				cannonA:GetAttribute("ChargeAt") == nil
					and type(result.cannon) == "table"
					and result.cannon.cannon == cannonA
					and cannonA:GetAttribute("Vanish") == nil,
				"после выстрела заряд на пушке, нет полёта в результате или пушка исчезла сразу"
			)
			-- полёт ведёт сервер: корень закреплён, клиент его не сдвинет — сервер возвращает на путь
			local flight = ThrowService.Handlers.Flight(A)
			local sent = lastSent(A, Remotes.Names.ThrowFlight)
			check(
				flight and ThrowService.Flying(A) and A:GetAttribute("InFlight") == true and MoveGuard.IsGuided(A),
				"нет полёта игрока"
			)
			check(
				sent and type(sent.cannon) == "table" and sent.cannon.cannon == cannonA,
				"полёт без данных пушки"
			)
			check(
				(sent.cannon.from - Cannon.MuzzlePoint(cfA)).Magnitude < 1e-3 and root.Anchored,
				"вылет не из дула"
			)
			task.wait(0.25)
			root.CFrame = root.CFrame + Vector3.new(40, 25, 0) -- «клиент» дёрнул корень
			ThrowService.Handlers.Step()
			local want = FlightPath.PlanAt(flight.plan, workspace:GetServerTimeNow() - flight.at)
			check((root.Position - want).Magnitude < 2, "сервер не вернул корень на путь")
			check(MoveGuard.Step(A), "полёт засчитан нарушением")
			-- приземление: ждём конец полёта по серверу — корень в месте покоя расчёта, в зоне результата
			local deadline = os.clock() + flight.plan.total + 2
			while ThrowService.Flying(A) and os.clock() < deadline do
				task.wait(0.1)
			end
			check(not ThrowService.Flying(A) and not MoveGuard.IsGuided(A), "полёт не кончился")
			-- пушка исчезает через VanishAfter после выстрела (облачко VanishTime, затем удалена)
			while os.clock() - shotAt < Throw.Cannon.VanishAfter + Throw.Cannon.VanishTime + 0.3 do
				task.wait(0.1)
			end
			check(cannonA.Parent == nil, "пушка не исчезла после выстрела")
			local rest = FlightPath.Landing(result.zone, result.depth, sent.cannon.from.X, result.landing)
			check(rest, "нет места покоя по карте")
			local landed = rest + Vector3.new(0, sent.cannon.stand, 0)
			check(
				(root.Position - landed).Magnitude < 0.05,
				("приземлился не там: %s"):format(tostring(root.Position))
			)
			check(
				FlightPath.ZoneAt(root.Position.Z) == result.zone,
				"приземлился не в зоне результата"
			)
			check(stockOf(A, "Turbo") == 2, "выстрел не списал Ловибум")
			-- выход посреди полёта: всё снято, выстрел записан (Ловибум списан один раз)
			ThrowService.SellCarried(A)
			onPad(A)
			check(ThrowService.Start(A, "Turbo"), "третий заряд не начался")
			check(ThrowService.Press(A, workspace:GetServerTimeNow()), "третье нажатие")
			check(ThrowService.Flying(A), "третий полёт не начался")
			ThrowService.OnPlayerRemoving(A)
			check(
				not ThrowService.Flying(A)
					and not ThrowService.InCannon(A)
					and not MoveGuard.IsGuided(A)
					and A:GetAttribute("InFlight") == nil,
				"выход посреди полёта оставил полёт"
			)
			check(
				stockOf(A, "Turbo") == 1,
				"выход посреди полёта: Ловибум списан не один раз"
			)
			ThrowService.SellCarried(A)
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D119 полоса после Судной ночи: простоял её на полосе — утром пушка сажает сама; сидящего и полные руки смена фазы не трогает",
	function(A, B, ctx)
		ensureDay()
		local ok, err = pcall(function()
			local edge = MapLayout.ThrowEdge
			local ground, z = MapLayout.Heights.Ground + 3, (edge.z0 + edge.z1) / 2
			local watch = ThrowService.Handlers.Watch
			doomNight()
			task.wait(0.3)
			check(GameTime.Current().phase == "DoomNight", "не Судная ночь")
			A:MoveTo(Vector3.new(5, ground, z))
			A:ClearSent()
			watch(A)
			check(
				not ThrowService.InCannon(A) and A:WasNotified("closed on Raid Night"),
				"в Судную ночь сел или без отказа"
			)
			A:ClearSent()
			watch(A)
			check(#A:Notices() == 0, "отказ повторился без нового захода")
			-- B с полными руками: до утра отказ «ночь», утром — «руки», и снова раз за заход
			B:MoveTo(Vector3.new(-20, ground, z))
			carry(ctx, B)
			watch(B)
			TimeService.SkipTo("Day", 0)
			task.wait(0.3)
			check(GameTime.Current().phase == "Day", "не день")
			watch(A)
			check(
				ThrowService.InCannon(A),
				"утром пушка не посадила стоящего на полосе"
			)
			B:ClearSent()
			watch(B)
			check(
				not ThrowService.InCannon(B) and B:WasNotified("hands are full"),
				"с полными руками сел или без отказа"
			)
			B:ClearSent()
			watch(B)
			check(#B:Notices() == 0, "отказ «руки» повторился без нового захода")
			-- смена дня на подготовку — не конец ночи: никого не трогает; сидящий остаётся сидеть
			ThrowService.Handlers.Phase("Preparation", "Day")
			watch(B)
			check(#B:Notices() == 0, "подготовка сняла отметку захода")
			ThrowService.Handlers.Phase("Day", "DoomNight")
			check(ThrowService.InCannon(A), "конец ночи снял сидящего")
		end)
		ThrowService.Handlers.Action(A, "Cancel")
		ensureDay()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D124, D126 лунная (обычная) ночь: пушка сажает и стреляет, удача ×2 — по нажатию, начатый заряд цел, барьера нет, из каньона не выносит, ношу не отнимает; в Судную — трасса закрыта, заряд снят",
	function(A)
		ensureDay()
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			TimeService.SkipTo("Night", -2)
			task.wait(0.3)
			check(TimeService.Current().phase == "Night", "не обычная ночь")
			check(
				not NightService.IsNight() and NightService.Handlers.Barrier().Parent == nil,
				"обычной ночью стоит барьер"
			)
			-- сел, выстрелил, поймал
			onPad(A)
			check(
				ThrowService.InCannon(A),
				"ночью пушка не посадила: " .. table.concat(A:Notices(), "; ")
			)
			throwRolls(0.1, 0, 0.9)
			local result = throwOnce(A, "Boom", true)
			local uid = ItemRegistry.GetCarriedBy(A)
			check(uid ~= nil and uid == result.uid, "ночной выстрел не дал монстра")
			check(
				math.abs(result.luck - 2 * ThrowRules.Luck(result.depth, result.stage)) < 1e-9
					and math.abs(result.chance - ThrowRules.Chance(1, result.luck, "Boom", result.rarity, 1)) < 1e-9,
				("лунная ночь: удача ×%.2f — не вдвое больше"):format(result.luck)
			)
			ThrowService.Shown(A)
			-- в каньоне с монстром в руках: наступление обычной ночи ничего не меняет
			local root = A.Character.PrimaryPart :: BasePart
			A:MoveTo(Vector3.new(10, MapLayout.Heights.Path + 3, MapLayout.ZoneStartZ(1) - 40))
			local at = root.Position
			check(MapLayout.InDangerZone(at), "место не в каньоне")
			A:ClearSent()
			NightService.Handlers.Apply(CLOCK.Night, CLOCK.Day, { A })
			check(
				NightService.Handlers.Barrier().Parent == nil and not NightService.IsNight(),
				"обычная ночь поставила барьер"
			)
			check((root.Position - at).Magnitude < 0.01, "обычная ночь вынесла из каньона")
			check(
				ItemRegistry.GetCarriedBy(A) == uid and #A:Notices() == 0,
				"обычная ночь отняла ношу: " .. table.concat(A:Notices(), "; ")
			)
			ThrowService.SellCarried(A)
			-- заряд, начатый днём, обычная ночь не снимает, Судная — снимает
			ensureDay()
			ThrowService.Scale = { period = 2, phase = 0 }
			onPad(A)
			check(ThrowService.Start(A, "Boom"), "заряд не начался")
			TimeService.SkipTo("Night", -2)
			task.wait(0.3)
			check(
				ThrowService.Throwing(A) and ThrowService.InCannon(A),
				"обычная ночь сняла заряд"
			)
			-- шкала пошла днём, а нажал ночью: удача — по фазе нажатия
			check(ThrowService.Press(A, workspace:GetServerTimeNow()), "нажатие не принято")
			result = lastSent(A, Remotes.Names.ThrowResult)
			check(
				math.abs(result.luck - 2 * ThrowRules.Luck(result.depth, result.stage)) < 1e-9,
				"заряд с дня, нажатие ночью: удача не лунная"
			)
			ThrowService.Handlers.Land(A)
			ThrowService.Shown(A)
			ThrowService.SellCarried(A)
			ensureDay()
			onPad(A)
			check(ThrowService.Start(A, "Boom"), "второй заряд не начался")
			A:ClearSent()
			doomNight()
			task.wait(0.3)
			check(
				not ThrowService.Throwing(A) and not ThrowService.InCannon(A) and A:WasNotified("closed on Raid Night"),
				"Судная ночь не сняла заряд"
			)
			check(NightService.Handlers.Barrier().Parent ~= nil, "в Судную ночь нет барьера")
			onPad(A)
			check(
				not ThrowService.InCannon(A) and not ThrowService.Start(A, "Boom"),
				"в Судную ночь пушка работает"
			)
		end)
		throwCleanup()
		ensureDay()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D139 бой с псом: решает сервер в миг броска — R15 днём и лунной ночью; подготовка, R6, BossFightOff и другой босс — прежний второй акт; ready — по длине боя",
	function(A, _B)
		local CaptureScene = require(ReplicatedStorage.Shared.CaptureScene)
		local Show = Throw.Show
		AnnounceService.Publish = function() end
		local humanoid = A.Character:FindFirstChildOfClass("Humanoid")
		local rig, off = humanoid.RigType, workspace:GetAttribute("BossFightOff")
		local ok, err = pcall(function()
			check(
				Show.BossFight.Live == true and Show.BossScene.Live == false,
				"бой выключен в опубликованной игре или включена «Гроза босса»"
			)
			DataService.GetData(A).strength = 0
			workspace:SetAttribute("BossFightOff", nil)
			humanoid.RigType = Enum.HumanoidRigType.R15
			local function throwBoss(name: string, fight: boolean, phase: string?)
				ensureDay()
				if phase then
					TimeService.SkipTo(phase, -5)
				end
				throwRolls(0.1, 0, 0)
				local result = throwOnce(A, "Boom", true)
				local p = ThrowService.Handlers.Pending(A)
				check(result.boss == 1, name .. ": босс — не пёс")
				check(
					result.bossFight == (if fight then true else nil),
					name .. ": bossFight " .. tostring(result.bossFight)
				)
				local show = CaptureScene.Duration(CaptureScene.Tier(result)) + CaptureScene.BossDuration(fight)
				local want = result.cannon.flight + Show.ShownShare * show
				check(
					p and p.ready and math.abs(p.ready - result.at - want) < 0.3,
					name .. ": ready не по длине показа"
				)
				check(
					result.ready == (if fight then p.ready else nil),
					name .. ": ready в ответе " .. tostring(result.ready)
				)
				ThrowService.Shown(A)
				CarryService.LoseCarried(A, "тест")
			end
			throwBoss("день", true)
			throwBoss("лунная ночь", true, "Night")
			throwBoss("подготовка", false, "Preparation")
			workspace:SetAttribute("BossFightOff", true)
			throwBoss("BossFightOff", false)
			workspace:SetAttribute("BossFightOff", nil)
			humanoid.RigType = Enum.HumanoidRigType.R6
			throwBoss("R6", false)
			check(CaptureScene.BossDuration(true) == Show.BossFight.Length, "длина боя")
			for biome = 2, 12 do
				check(Show.BossFight.Bosses[biome] ~= true, "бой у босса " .. biome)
			end
		end)
		humanoid.RigType = rig
		workspace:SetAttribute("BossFightOff", off)
		throwCleanup()
		ensureDay()
		check(ok, tostring(err))
	end
)

test(
	"D140 гроза на весь сервер: начинает только бой с псом и один раз, часы — бросившего; второй пёс — отсчёт заново; поздний вход видит начало; подготовка к Судной ночи уводит её",
	function(A, B)
		local StormService = require(Server.Services.StormService)
		local Storm = require(ReplicatedStorage.Shared.Config.BossStorm)
		AnnounceService.Publish = function() end
		StormService.Audience = function()
			return { A, B }
		end
		local humanoid = A.Character:FindFirstChildOfClass("Humanoid")
		local rig, off = humanoid.RigType, workspace:GetAttribute("BossFightOff")
		local clock = function(): number
			return workspace:GetServerTimeNow()
		end
		local function attr(name: string): any
			return ReplicatedStorage:GetAttribute(name)
		end
		local ok, err = pcall(function()
			ensureDay()
			StormService.Forget()
			workspace:SetAttribute("BossFightOff", nil)
			humanoid.RigType = Enum.HumanoidRigType.R15
			DataService.GetData(A).strength = 0
			local function throwAt(boss: boolean): any
				throwRolls(0.1, 0, if boss then 0 else 0.9)
				local result = throwOnce(A, "Boom", true)
				check((result.bossFight == true) == boss, "бросок: бой " .. tostring(result.bossFight))
				return ThrowService.Handlers.Pending(A)
			end
			local function drop()
				ThrowService.Shown(A)
				CarryService.LoseCarried(A, "тест")
			end
			-- начало: обычный монстр грозы не даёт, пёс — только когда бой мог начаться
			throwAt(false)
			check(not ThrowService.FightBegan(A, clock()) and StormService.At() == nil, "гроза без боя")
			drop()
			local p = throwAt(true)
			p.fightFrom = clock() + 5
			check(not ThrowService.FightBegan(A, clock()), "гроза раньше боя")
			p.fightFrom = clock() - 10
			local began = clock() - 0.3
			B:ClearSent()
			A:ClearSent()
			check(ThrowService.FightBegan(A, began), "бой начался, а грозы нет")
			check(
				StormService.At() == began and attr("StormAt") == began,
				"часы грозы — не часы боя"
			)
			check(attr("StormBy") == A.UserId and attr("StormCut") == nil, "чья гроза")
			check(
				B:WasNotified("is fighting the Junkyard Dog"),
				"остальным не сказали, кто бьётся"
			)
			check(
				not A:WasNotified("is fighting the"),
				"бросившему сказали про него самого"
			)
			check(
				not ThrowService.FightBegan(A, clock()) and StormService.At() == began,
				"второй раз за бой"
			)
			drop()
			-- второй пёс: отсчёт заново; враньё про время — не дальше двух секунд
			p = throwAt(true)
			p.fightFrom = clock() - 100
			check(ThrowService.FightBegan(A, clock() - 60), "второй пёс не начал грозу")
			local again = StormService.At() :: number
			check(again ~= began and clock() - again < 2.5, "часы второй грозы: " .. (clock() - again))
			drop()
			p = throwAt(true)
			p.fightFrom = clock() - 100
			check(ThrowService.FightBegan(A, clock() + 60), "третий пёс не начал грозу")
			check(StormService.At() :: number <= clock(), "гроза из будущего")
			drop()
			-- поздний вход: гроза — атрибуты ReplicatedStorage, они приходят вместе с игрой; кончилась — нет и часов
			StormService.Start(nil, clock() - 60)
			check(attr("StormAt") ~= nil and math.abs(clock() - attr("StormAt") - 60) < 0.5, "поздний вход")
			check(attr("StormBy") == 0, "проверка без боя — ничья")
			StormService.Start(nil, clock() - Storm.Length + 0.2)
			check(StormService.At() ~= nil, "гроза кончилась раньше срока")
			task.wait(0.4)
			check(StormService.At() == nil, "гроза не кончилась в срок")
			task.wait(1.2)
			check(attr("StormAt") == nil, "атрибуты грозы остались")
			-- подготовка к Судной ночи: уводит за Cut секунд, новая не начинается
			StormService.Start(nil, clock() - 10)
			TimeService.SkipTo("Preparation", -5)
			task.wait(0.3)
			local cut = attr("StormCut")
			check(type(cut) == "number" and clock() - cut < 2, "подготовка не увела грозу")
			check(
				StormService.At() ~= nil,
				"гроза оборвалась сразу, а не за " .. Storm.Cut .. " с"
			)
			check(StormService.Start(nil) == false, "в подготовку началась новая гроза")
			StormService.Cut()
			check(attr("StormCut") == cut, "второй уход сдвинул первый")
			StormService.Forget()
		end)
		StormService.Audience = nil
		StormService.Forget()
		humanoid.RigType = rig
		workspace:SetAttribute("BossFightOff", off)
		throwCleanup()
		ensureDay()
		check(ok, tostring(err))
	end
)

-- Что делает босс на крыше сейчас: у живого (скелет с Roof) — по Shared/RoofBossLife, у остальных — атрибут State.
local function roofBossDoes(boss: any): string
	local rig = BossService.RigOf(boss:GetAttribute("Zone"))
	if not rig.Roof then
		return tostring(boss:GetAttribute("State"))
	end
	local clock = workspace:GetServerTimeNow()
	return RoofBossLife.Read(RoofBossLife.Plan(rig, RoofBossLife.Spec(boss), clock), clock).state
end

test(
	"D142 п. 12: пёс на крыше стоит до конца своей грозы, обрыв и новая гроза её не продлевают; у каждой крыши своё время",
	function(A, B)
		if not BossService.RigOf(1).Roof then
			return -- в игре прежний пёс
		end
		local StormService = require(Server.Services.StormService)
		local Storm = require(ReplicatedStorage.Shared.Config.BossStorm)
		local function clock(): number
			return workspace:GetServerTimeNow()
		end
		local records = { DataService.Throw(A), DataService.Throw(B) }
		local was = { records[1].roof, records[2].roof }
		local had = { records[1].bosses.Z1, records[2].bosses.Z1 }
		local function boss(player: any): any
			local holder = plotOf(player).model:FindFirstChild(RoofBossService.Name)
			return holder and holder:FindFirstChild("Boss")
		end
		StormService.Audience = function()
			return {}
		end
		local ok, err = pcall(function()
			ensureDay()
			StormService.Forget()
			for i, player in { A, B } do
				RoofBossService.Hide(player)
				records[i].bosses.Z1, records[i].roof = 1, 1
				RoofBossService.Show(player)
				local deadline = os.clock() + 15
				repeat
					task.wait(0.05)
				until boss(player) or os.clock() > deadline
			end
			local dog, other = boss(A), boss(B)
			check(dog ~= nil and other ~= nil, "псов на крышах нет")
			check(
				type(dog:GetAttribute("LifePhase")) == "number"
					and dog:GetAttribute("LifePhase") ~= other:GetAttribute("LifePhase"),
				"на разных крышах одно время"
			)
			check(dog:GetAttribute("GrowlAt") == nil and dog:GetAttribute("LieAt") == nil, "гроза до боя")

			-- своя гроза: рык и стойка до её конца
			local began = clock() - 50
			check(StormService.Start(A, began), "гроза не началась")
			local strike = clock() + 0.4
			RoofBossService.Strike(A, strike)
			check(boss(A) == dog, "тот же пёс пересобран")
			check(math.abs(dog:GetAttribute("GrowlAt") - strike) < 1e-3, "рык не в миг молнии")
			check(
				math.abs(dog:GetAttribute("LieAt") - (began + Storm.Length)) < 1e-3,
				"ляжет не в конце грозы: " .. dog:GetAttribute("LieAt") - began
			)
			check(
				other:GetAttribute("GrowlAt") == nil,
				"чужая гроза разбудила другого пса"
			)
			task.wait(0.6)
			check(roofBossDoes(dog) == "Victory", "не рычит: " .. roofBossDoes(dog))
			task.wait(2.8)
			check(roofBossDoes(dog) == "Combat", "не стоит после рыка: " .. roofBossDoes(dog))

			-- новая гроза поверх: своя кончается, как была решена
			StormService.Start(nil, clock())
			check(
				math.abs(dog:GetAttribute("LieAt") - (began + Storm.Length)) < 1e-3,
				"чужая гроза продлила стойку"
			)
			-- гроза оборвалась: ляжет, когда она уйдёт
			StormService.Cut()
			task.wait()
			local cut = ReplicatedStorage:GetAttribute("StormCut")
			check(
				math.abs(dog:GetAttribute("LieAt") - (cut + Storm.Cut)) < 1e-3,
				"обрыв грозы пса не уложил"
			)
			StormService.Forget()
			task.wait()
			check(dog:GetAttribute("LieAt") <= clock() + 1e-3, "грозы нет, а пёс ждёт её конца")
			local deadline = os.clock() + 9 -- начатое дело доводит, потом 0,5 с на шаг назад и 1,6 с ложится
			repeat
				task.wait(0.1)
			until roofBossDoes(dog) == "Sleep" or os.clock() > deadline
			check(roofBossDoes(dog) == "Sleep", "не лёг: " .. roofBossDoes(dog))
		end)
		StormService.Forget()
		StormService.Audience = nil
		for i, player in { A, B } do
			RoofBossService.Hide(player)
			records[i].bosses.Z1, records[i].roof = had[i], was[i]
			RoofBossService.Show(player)
		end
		check(ok, tostring(err))
	end
)

-- Новый босс зоны zone (D142) на крыше A: своя модель с картами, запрет качания, рост по макушке, подошвы на плите, живёт сам.
local function newBossOnRoof(A: any, zone: number, name: string)
	local rig = BossService.RigOf(zone)
	if not rig.Crown then
		return -- в игре прежний босс
	end
	local StormService = require(Server.Services.StormService)
	local record = DataService.Throw(A)
	local key = "Z" .. zone
	local was, had = record.roof, record.bosses[key]
	local plot = plotOf(A)
	local function boss(): any
		local holder = plot.model:FindFirstChild(RoofBossService.Name)
		return holder and holder:FindFirstChild("Boss")
	end
	StormService.Audience = function()
		return {}
	end
	local ok, err = pcall(function()
		ensureDay()
		StormService.Forget()
		RoofBossService.Hide(A)
		record.bosses[key], record.roof = 1, zone
		RoofBossService.Show(A)
		local deadline = os.clock() + 15
		repeat
			task.wait(0.05)
		until boss() or os.clock() > deadline
		local it = boss()
		check(it ~= nil and it:GetAttribute("Zone") == zone, name .. " не встал на крышу")
		local id = BossLooks.Id(zone)
		for _, own in rig.Order do
			local part = it:FindFirstChild(own, true)
			check(
				part ~= nil and part:IsA("MeshPart") and part.MeshId == BossModels[id].meshes[own],
				("на крыше не модель %d: часть %s"):format(id, own)
			)
			check(part:FindFirstChildOfClass("SurfaceAppearance") ~= nil, "часть " .. own .. " без карт")
			if rig.DoubleSided[own] then
				check(part.DoubleSided, "изнанка части " .. own .. " не показывается")
			end
			local joint = part:FindFirstChildOfClass("Motor6D")
			check(
				(joint:GetAttribute("Still") == true) == (table.find(rig.Still, own) ~= nil),
				"сустав " .. own .. ": запрет качания не тот"
			)
			check(
				joint:GetAttribute("Show") == (if rig.Show then rig.Show[own] else nil)
					and joint:GetAttribute("Nod") == (if rig.Nod then rig.Nod[own] else nil)
					and joint:GetAttribute("Sway") == (if rig.Sway then rig.Sway[own] else nil),
				"сустав " .. own .. ": поза показа поимки не та"
			)
			if rig.Breath and rig.Breath.Part == own then
				local mouth = part:FindFirstChild("Breath")
				local pivot = part.CFrame * joint.C1
				local at = pivot * CFrame.new(rig.Breath.At * (it:GetAttribute("RoofScale") :: number))
				check(
					mouth ~= nil and (mouth.WorldPosition - at.Position).Magnitude < 0.05,
					"точка пара — не в пасти"
				)
				check(
					mouth.WorldCFrame.LookVector:Dot(pivot:VectorToWorldSpace(rig.Breath.Dir.Unit)) > 0.999,
					"пар идёт не туда"
				)
			end
		end
		-- рост — по макушке: либо ровно рост крыши, либо упёрся в ширину или глубину места
		local B, k = Layout.Boss, it:GetAttribute("RoofScale") :: number
		local size = (rig.Room.Max - rig.Room.Min) * k
		local crown = rig.Crown * k
		check(
			math.abs(math.max(crown, (rig.Top or 0) * k) - B.Height) < 0.05 -- Top — посох короля: и он не выше предела
				or math.abs(size.X - B.MaxWidth) < 0.05
				or math.abs(size.Z - B.MaxDepth) < 0.05,
			("макушка %.1f, а место ещё есть"):format(crown)
		)
		check(
			crown <= B.Height + 0.05 and size.X <= B.MaxWidth + 0.05 and size.Z <= B.MaxDepth + 0.05,
			("%.1f × %.1f × %.1f — не помещается"):format(size.X, crown, size.Z)
		)
		local feet = plot.floorOrigin:PointToObjectSpace(it:GetPivot().Position).Y + Layout.Size.Floor
		check(
			math.abs(feet - (Layout.Roof.Top + Layout.Roof.Pad)) < 0.05,
			("подошвы на высоте %.2f"):format(feet)
		)
		check(type(it:GetAttribute("LifePhase")) == "number", "сам не проснётся: нет LifePhase")
		-- чужая гроза его не будит и не поднимает
		check(StormService.Start(nil, workspace:GetServerTimeNow()), "гроза не началась")
		task.wait(0.3)
		for _, own in { "GrowlAt", "RiseAt", "LieAt", "ShowAt" } do
			check(it:GetAttribute(own) == nil, ("гроза пса перенесена: %s, %s"):format(name, own))
		end
	end)
	StormService.Forget()
	StormService.Audience = nil
	RoofBossService.Hide(A)
	record.bosses[key], record.roof = had, was
	RoofBossService.Show(A)
	check(ok, tostring(err))
end

test(
	"D142 п. 15: новый Барахольщик на крыше — своя модель, рост по макушке, подошвы на плите; просыпается сам, гроза пса его не трогает; в показе поимки веки и рюкзак не качаются",
	function(A)
		newBossOnRoof(A, 2, "Барахольщик")
	end
)

test(
	"D142 п. 18: новый Крысиный король на крыше — своя модель, рост по короне, верх посоха не выше предела, подошвы на плите; просыпается сам, гроза пса его не трогает; в показе поимки рука с посохом, веки и плащ не качаются",
	function(A)
		newBossOnRoof(A, 3, "Крысиный король")
	end
)

test(
	"D142 п. 17: новый Сфинкс на крыше — своя модель, рост по макушке, место — по телу без крыльев, подошвы на плите; просыпается сам, гроза пса его не трогает",
	function(A)
		newBossOnRoof(A, 4, "Сфинкс")
	end
)

test(
	"D142 п. 18: новый Йети на крыше — своя модель, рога в самом высоком движении — по пределу роста, подошвы на плите; точка пара в пасти, доля жеста показа у головы; просыпается сам, гроза пса его не трогает",
	function(A)
		newBossOnRoof(A, 5, "Йети")
	end
)

test(
	"D142 п. 18: новый Дракон на крыше — своя модель с мягкой кожей, рост по рогам, место — по телу без крыльев, подошвы на плите; просыпается сам, гроза пса его не трогает; в показе поимки веки, плечи и крылья не качаются",
	function(A)
		newBossOnRoof(A, 10, "Дракон")
		local rig = BossService.RigOf(10)
		if not rig.Soft then
			return -- в игре прежний Дракон
		end
		-- мягкая кожа: у каждого сустава, за который она держится, — ровно одна кость, на его точке вращения
		local model = BossService.Preview(10) :: Model
		check(model ~= nil, "копия Дракона не собрана")
		local need = {}
		for _, joints in rig.Soft do
			for _, joint in joints do
				need[joint] = true
			end
		end
		for joint in need do
			local bones = 0
			for _, d in model:GetDescendants() do
				if d:IsA("Bone") and d.Name == joint .. "Bone" then
					bones += 1
				end
			end
			check(bones == 1, ("костей %sBone — %d"):format(joint, bones))
		end
	end
)

test(
	"D140 конец боя: «Clouds» — раз за показ и не раньше срока, игрок с монстром едет к музею, пёс на крыше — в миг молнии, рычит и засыпает; на крыше кто-то другой — его не трогаем",
	function(A, _B)
		local RoofShow = require(Server.Services.RoofBossService)
		AnnounceService.Publish = function() end
		local humanoid = A.Character:FindFirstChildOfClass("Humanoid")
		local rig, off = humanoid.RigType, workspace:GetAttribute("BossFightOff")
		local saved = DataService.Throw(A)
		local roof = saved.roof
		local plot = plotOf(A)
		local function boss(): any
			local holder = plot.model:FindFirstChild(RoofShow.Name)
			return holder and holder:FindFirstChild("Boss")
		end
		local function waitBoss(ready: (any) -> boolean, limit: number): any
			local deadline = os.clock() + limit
			repeat
				task.wait(0.05)
			until os.clock() > deadline or (boss() and ready(boss()))
			return boss()
		end
		local ok, err = pcall(function()
			ensureDay()
			workspace:SetAttribute("BossFightOff", nil)
			humanoid.RigType = Enum.HumanoidRigType.R15
			DataService.GetData(A).strength = 0
			saved.roof = nil
			RoofShow.Show(A)
			local function fight(): any
				throwRolls(0.1, 0, 0)
				check(throwOnce(A, "Boom", true).bossFight == true, "бросок без боя")
				return ThrowService.Handlers.Pending(A)
			end
			local p = fight()
			check(saved.roof == 1, "пёс не записан на крышу")
			check(
				not ThrowService.Clouds(A, workspace:GetServerTimeNow() + 1),
				"перенос раньше срока"
			)
			p.ready = workspace:GetServerTimeNow() - 0.1
			local from = A.Character.HumanoidRootPart.Position
			local strike = workspace:GetServerTimeNow() + 1
			check(ThrowService.Clouds(A, strike), "перенос не исполнен")
			check(not ThrowService.Clouds(A, strike), "второй перенос за показ")
			check(
				(A.Character.HumanoidRootPart.Position - from).Magnitude > 60,
				"игрок остался на месте приземления"
			)
			check(ItemRegistry.GetCarriedBy(A) ~= nil, "монстр выпал из рук")
			local dog = waitBoss(function()
				return true
			end, 15)
			check(dog and dog:GetAttribute("Zone") == 1, "пса на крыше нет")
			check(math.abs(dog:GetAttribute("ShowAt") - strike) < 0.05, "миг молнии другой")
			-- у пса с новым телом состояние считается из атрибутов (D142 п. 12); грозы нет — рыкнул и лёг
			dog = waitBoss(function(b)
				return roofBossDoes(b) == "Victory"
			end, 3)
			check(roofBossDoes(dog) == "Victory", "не рычит: " .. roofBossDoes(dog))
			dog = waitBoss(function(b)
				return roofBossDoes(b) == "Sleep"
			end, 10)
			check(roofBossDoes(dog) == "Sleep", "не заснул: " .. roofBossDoes(dog))
			ThrowService.Shown(A)
			CarryService.LoseCarried(A, "тест")
			-- на крыше босс сильнее: молния бьёт в него, он как стоял, так и стоит
			saved.bosses.Z3, saved.roof = 1, 3
			RoofShow.Show(A)
			waitBoss(function(b)
				return b:GetAttribute("Zone") == 3
			end, 15)
			local was = boss()
			check(
				was ~= nil and was:GetAttribute("Zone") == 3,
				("босс 3 не встал на крышу: крыша %s, на ней %s"):format(
					tostring(saved.roof),
					tostring(was and was:GetAttribute("Zone"))
				)
			)
			p = fight()
			check(saved.roof == 3, "пёс согнал босса сильнее")
			p.ready = workspace:GetServerTimeNow() - 0.1
			check(ThrowService.Clouds(A, workspace:GetServerTimeNow() + 0.3), "перенос не исполнен")
			task.wait(0.8)
			check(
				boss() == was and was:GetAttribute("GrowlAt") == nil,
				"чужой удар поменял босса крыши"
			)
			ThrowService.Shown(A)
			CarryService.LoseCarried(A, "тест")
		end)
		saved.bosses.Z3, saved.roof = nil, roof
		RoofShow.Show(A)
		humanoid.RigType = rig
		workspace:SetAttribute("BossFightOff", off)
		throwCleanup()
		ensureDay()
		check(ok, tostring(err))
	end
)

test(
	"D139 кнопка «Boss»: следующий бросок в зоны 1–4 — пёс, счётчик босса прежний, второй бросок — без просьбы; дальше зоны 4 просьба ждёт",
	function(A, _B)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		AnnounceService.Publish = function() end
		ensureDay()
		local ok, err = pcall(function()
			local data = DataService.GetData(A)
			local throw = DataService.Throw(A)
			OwnerTestService.Handlers.Boss(A)
			check(ThrowService.NextBoss[A] == GameConfig.OwnerTest.NextBoss, "просьба не записана")
			-- далеко: просьба ждёт
			data.strength = 1e7
			throwRolls(0.1, 0, 0.9)
			local far = throwOnce(A, "Boom", true)
			check(far.biome ~= 1 and far.boss == nil, "дальний бросок: биом " .. tostring(far.biome))
			check(
				ThrowService.NextBoss[A] ~= nil and A:WasNotified("Boss is waiting"),
				"дальний бросок съел просьбу"
			)
			ThrowService.Shown(A)
			CarryService.LoseCarried(A, "тест")
			-- близко: пёс, счётчик прежний
			data.strength = 0
			throw.bossMeter["Z1"] = 0.4
			throwRolls(0.1, 0, 0.9)
			local near = throwOnce(A, "Boom", true)
			check(near.biome == 1 and near.boss == 1, "просьба не исполнена")
			check(throw.bossMeter["Z1"] == 0.4, "счётчик босса " .. tostring(throw.bossMeter["Z1"]))
			check(ThrowService.NextBoss[A] == nil, "просьба осталась")
			ThrowService.Shown(A)
			CarryService.LoseCarried(A, "тест")
			throwRolls(0.1, 0, 0.9)
			check(throwOnce(A, "Boom", true).boss == nil, "второй бросок — снова босс")
			-- ученик: отказ
			data.guide = { step = 1 }
			OwnerTestService.Handlers.Boss(A)
			check(ThrowService.NextBoss[A] == nil, "просьба ученика принята")
		end)
		ThrowService.NextBoss[A] = nil
		throwCleanup()
		check(ok, tostring(err))
	end
)

test(
	"D128 время показа держит сервер: ранний «Shown» ждёт, до того — ни посадки, ни продажи, ни броска из рук; стоявшего на полосе пушка берёт сама",
	function(A, _B)
		local CaptureScene = require(ReplicatedStorage.Shared.CaptureScene)
		local Show = Throw.Show
		ensureDay()
		AnnounceService.Publish = function() end
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			local clock = function(): number
				return workspace:GetServerTimeNow()
			end
			-- длина показа — по ступени особи; с боссом — и его акт
			for _, case in { { 0.1, 0.9 }, { 0.9999, 0.9 }, { 0.9999, 0 } } do
				throwRolls(case[1], 0, case[2])
				local result = throwOnce(A, "Boom", true)
				local p = ThrowService.Handlers.Pending(A)
				local show = CaptureScene.Duration(CaptureScene.Tier(result))
				if result.boss then
					show += CaptureScene.BossDuration(result.bossFight)
				end
				local want = result.cannon.flight + Show.ShownShare * show
				check(
					p and p.ready and math.abs(p.ready - result.at - want) < 0.3,
					("%s: ждать %.1f с, а не %.1f"):format(
						result.rarity,
						want,
						if p and p.ready then p.ready - result.at else 0
					)
				)
				ThrowService.Shown(A)
				check(not ThrowService.Veiled(A), "ThrowService.Shown ждёт")
				CarryService.LoseCarried(A, "тест")
			end
			throwRolls(0.1, 0, 0.9)
			local uid = throwOnce(A, "Boom", true).uid
			local p = ThrowService.Handlers.Pending(A)
			A:SetAttribute("HomeAt", nil)
			settle()
			-- продать, бросить, сесть — нельзя
			A:ClearSent()
			ThrowService.Handlers.Action(A, "Sell", uid)
			check(
				ItemRegistry.GetCarriedBy(A) == uid and A:WasNotified("Finish catching first"),
				"продан посреди показа"
			)
			A:ClearSent()
			CarryService.Handlers.Drop(A)
			check(
				ItemRegistry.GetCarriedBy(A) == uid and A:WasNotified("Finish catching first"),
				"брошен посреди показа"
			)
			CarryService.LoseCarried(A, "тест") -- как при сбросе персонажа: руки пусты, показ идёт
			local edge = MapLayout.ThrowEdge
			A:MoveTo(Vector3.new(0, MapLayout.Heights.Ground + 3, (edge.z0 + edge.z1) / 2))
			A:ClearSent()
			ThrowService.Handlers.Watch(A)
			check(
				not ThrowService.InCannon(A) and A:WasNotified("Finish catching first"),
				"сел посреди показа"
			)
			-- «Shown» раньше срока — ждёт, второй такой же ничего не меняет
			p.ready = clock() + 0.5
			ThrowService.Handlers.Action(A, "Shown")
			ThrowService.Handlers.Action(A, "Shown")
			check(ThrowService.Veiled(A), "ранний «Shown» кончил показ")
			ThrowService.Handlers.Watch(A)
			check(not ThrowService.InCannon(A), "сел раньше срока")
			local deadline = os.clock() + 3
			while ThrowService.Veiled(A) and os.clock() < deadline do
				task.wait(0.05)
			end
			check(not ThrowService.Veiled(A) and clock() >= p.ready, "показ не кончился в срок")
			-- стоял на полосе и получил отказ: теперь пушка берёт без нового захода
			ThrowService.Handlers.Watch(A)
			check(
				ThrowService.InCannon(A),
				"после показа пушка не взяла стоящего на полосе"
			)
			-- отложенный «Shown» прошлого броска новый показ не трогает
			throwRolls(0.1, 0, 0.9)
			throwOnce(A, "Boom", true)
			p = ThrowService.Handlers.Pending(A)
			p.ready = clock() + 0.3
			ThrowService.Handlers.Action(A, "Shown")
			ThrowService.Shown(A)
			CarryService.LoseCarried(A, "тест")
			throwRolls(0.1, 0, 0.9)
			throwOnce(A, "Boom", true)
			task.wait(0.5)
			check(ThrowService.Veiled(A), "«Shown» прошлого броска кончил новый показ")
			-- срок вышел: «Shown» сразу
			ThrowService.Handlers.Pending(A).ready = clock() - 0.1
			ThrowService.Handlers.Action(A, "Shown")
			check(not ThrowService.Veiled(A), "после срока «Shown» ждёт")
			ThrowService.SellCarried(A)
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D128 игрока ставят на ноги: у R6 ноги считаются, ноша и другие нетвёрдые детали — не земля, вращение гаснет",
	function(A, _B)
		ensureDay()
		local root = A.Character.PrimaryPart
		local r6, r15 = Instance.new("Humanoid"), Instance.new("Humanoid")
		r6.RigType, r15.RigType = Enum.HumanoidRigType.R6, Enum.HumanoidRigType.R15
		r6.HipHeight, r15.HipHeight = 0, 2
		check(Standing.Height(root, r6) == 2 + root.Size.Y / 2, "R6: ноги не посчитаны")
		check(Standing.Height(root, r15) == 2 + root.Size.Y / 2, "R15: рост не тот")
		r6:Destroy()
		r15:Destroy()
		local cover = Instance.new("Part")
		cover.Name = "Ноша"
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			throwRolls(0.1, 0, 0.9)
			throwOnce(A, "Boom", true)
			root.AssemblyAngularVelocity = Vector3.new(9, 0, 9)
			A:SetAttribute("HomeAt", nil)
			ThrowService.Shown(A)
			local clear = A:GetAttribute("HomeAt")
			check(typeof(clear) == "Vector3", "не перенесло к музею")
			check(root.AssemblyAngularVelocity.Magnitude < 0.01, "вращение осталось")
			check(root.CFrame.UpVector.Y > 0.99, "стоит не ровно")
			ThrowService.SellCarried(A)
			-- над тем же местом висит чужая ноша — земля та же
			cover.Anchored, cover.CanCollide = true, false
			cover.Size = Vector3.new(8, 1, 8)
			cover.Position = clear + Vector3.new(0, 4, 0)
			cover.Parent = workspace
			throwRolls(0.1, 0, 0.9)
			throwOnce(A, "Boom", true)
			A:SetAttribute("HomeAt", nil)
			ThrowService.Shown(A)
			local covered = A:GetAttribute("HomeAt")
			check(
				typeof(covered) == "Vector3" and (covered - clear).Magnitude < 0.05,
				"поставило на ношу: " .. tostring(covered)
			)
			ThrowService.SellCarried(A)
		end)
		cover:Destroy()
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D101 перенос к музею: показ кончился в полёте — после приземления; не от места приземления, в капкане и в нокауте — нет",
	function(A, _B)
		ensureDay()
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			local root = A.Character.PrimaryPart
			local function shoot(): any
				ThrowService.SellCarried(A)
				onPad(A)
				throwRolls(0.1, 0, 0.9)
				check(ThrowService.Start(A, "Boom"), "заряд не начался")
				check(ThrowService.Press(A, workspace:GetServerTimeNow()), "нажатие не принято")
				check(ThrowService.Flying(A), "полёт не начался")
				A:SetAttribute("HomeAt", nil)
				return ThrowService.Handlers.Flight(A)
			end
			-- показ кончился, пока игрок летит, — перенос сразу после приземления
			shoot()
			ThrowService.Shown(A)
			check(
				ThrowService.Flying(A) and A:GetAttribute("HomeAt") == nil,
				"перенос посреди полёта"
			)
			ThrowService.Handlers.Land(A)
			local home = A:GetAttribute("HomeAt")
			check(typeof(home) == "Vector3", "после приземления не перенесло к музею")
			check((root.Position - home).Magnitude < 0.5, "стоит не в точке переноса")
			-- ушёл от места приземления (сброс персонажа и т. п.) — «Shown» не переносит
			shoot()
			ThrowService.Handlers.Land(A)
			root.CFrame = root.CFrame + Vector3.new(0, 0, Throw.Cannon.HomeReach + 20)
			ThrowService.Shown(A)
			check(A:GetAttribute("HomeAt") == nil, "перенесло не от места приземления")
			-- в капкане — не переносит
			shoot()
			ThrowService.Handlers.Land(A)
			A:SetAttribute("Snared", true)
			ThrowService.Shown(A)
			A:SetAttribute("Snared", nil)
			check(A:GetAttribute("HomeAt") == nil, "перенесло из капкана")
			-- в нокауте в пушку не сесть
			ThrowService.SellCarried(A)
			A:SetAttribute("Knocked", true)
			onPad(A)
			A:SetAttribute("Knocked", nil)
			check(not ThrowService.InCannon(A), "в нокауте сел в пушку")
		end)
		A:SetAttribute("Snared", nil)
		A:SetAttribute("Knocked", nil)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D125 застрял в каньоне: с монстром в руках и без него — к воротам своего музея вместе с ношей; в полёте, на показе, в капкане, с краденым, сразу после переноса и в Судную ночь — нет",
	function(A, B, ctx)
		ensureDay()
		local cfg = GameConfig.MoveGuard
		local grace = cfg.TransferGrace
		local ok, err = pcall(function()
			cfg.TransferGrace = -1 -- пауза после переноса — отдельной проверкой ниже, остальным её не ждать
			DataService.GetData(A).strength = 0
			local root = A.Character.PrimaryPart
			local down = Vector3.new(10, MapLayout.Heights.Path + 3, MapLayout.ZoneStartZ(1) - 40)
			-- переносило ли из точки at (без ожидания: шаг сервера для подставного игрока не идёт)
			local function moved(at: Vector3): boolean
				A:MoveTo(at)
				A:SetAttribute("HomeAt", nil)
				ThrowService.Handlers.Rescue(A)
				return (root.Position - at).Magnitude > 0.01
			end
			local function saved(why: string)
				check(moved(down), why .. ": не перенесло")
				local home = A:GetAttribute("HomeAt")
				check(
					typeof(home) == "Vector3" and (root.Position - home).Magnitude < 0.5,
					why .. ": не у ворот музея"
				)
				check(not MapLayout.InDangerZone(root.Position), why .. ": остался в каньоне")
			end

			saved("руки пусты")
			cfg.TransferGrace = grace
			check(not moved(down), "сразу после переноса — ещё раз")
			cfg.TransferGrace = -1
			local uid = carry(ctx, A, TEST_ITEM, "Epic")
			saved("с монстром в руках")
			check(ItemRegistry.GetCarriedBy(A) == uid and countUid(uid) == 1, "ноша не доехала")
			CarryService.LoseCarried(A, "тест")

			-- выше края обрыва и внизу не в каньоне (хранилище) — стоит, где стоял
			check(
				not moved(Vector3.new(10, MapLayout.Heights.Ground + 3, MapLayout.ZoneStartZ(1) - 40)),
				"перенесло с края обрыва"
			)
			check(not moved(plotOf(A).floorOrigin * SPOT.VaultRoom), "перенесло из хранилища")
			for _, name in { "Snared", "Knocked", "Catching" } do
				A:SetAttribute(name, true)
				check(not moved(down), name .. ": перенесло")
				A:SetAttribute(name, nil)
			end

			-- краденое
			local exhibit = displayOwn(ctx, B, 1)
			check(
				ItemRegistry.Transition(exhibit, "Lifting", { thief = A })
					and ItemRegistry.Transition(exhibit, "Stolen", { carrier = A }),
				"экспонат не в руках вора"
			)
			check(not moved(down), "перенесло с краденым")
			check(
				ItemRegistry.Transition(exhibit, "Displayed", { owner = B.UserId, slot = 1 }),
				"экспонат не вернулся"
			)

			-- полёт и показ
			throwRolls(0.1, 0, 0.9)
			ThrowService.Scale = { period = 2, phase = 0.5 }
			onPad(A)
			check(ThrowService.Start(A, "Boom"), "заряд не начался")
			check(ThrowService.Press(A, workspace:GetServerTimeNow()), "нажатие не принято")
			check(ThrowService.Flying(A) and not moved(down), "перенесло в полёте")
			ThrowService.Handlers.Land(A)
			check(ThrowService.Veiled(A) and not moved(down), "перенесло посреди показа")
			A:MoveTo(plotOf(A).chest.Position)
			ThrowService.Shown(A)
			saved("показ кончился")

			-- Судная ночь: из каньона выводит NightService
			doomNight()
			check(not moved(down), "перенесло к музею в Судную ночь")
		end)
		for _, name in { "Snared", "Knocked", "Catching" } do
			A:SetAttribute(name, nil)
		end
		cfg.TransferGrace = grace
		throwCleanup()
		ensureDay()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D125 выход в полёте и во время показа: пойманный монстр после входа один, в инвентаре; рекорд цел; порядок обработчиков выхода не важен",
	function(A, _B, ctx)
		ensureDay()
		local userId = A.UserId
		local ok, err = pcall(function()
			local player: any = A
			for count, flying in { true, false } do
				local why = if flying then "в полёте" else "на показе"
				DataService.GetData(player).strength = 0
				throwRolls(0.1, 0, 0.9)
				ThrowService.Scale = { period = 2, phase = 0.5 }
				onPad(player)
				check(
					ThrowService.Start(player, "Boom"),
					"заряд не начался: " .. table.concat(player:Notices(), "; ")
				)
				check(ThrowService.Press(player, workspace:GetServerTimeNow()), "нажатие не принято")
				if not flying then
					ThrowService.Handlers.Land(player)
				end
				check(
					ThrowService.Flying(player) == flying and ThrowService.Veiled(player),
					why .. ": не тот миг"
				)
				local uid = ItemRegistry.GetCarriedBy(player)
				local was = uid and ItemRegistry.Get(uid)
				check(uid and was and was.state == "Carried", why .. ": монстр не в руках")
				local record = DataService.Throw(player).record
				if flying then
					leave(player)
					ThrowService.OnPlayerRemoving(player)
				else
					ThrowService.OnPlayerRemoving(player)
					leave(player)
				end
				check(
					ItemRegistry.Get(uid) == nil and countUid(uid) == 0,
					why .. ": монстр остался на сервере"
				)
				player = TestPlayer.new("Тест_A_снова")
				player.UserId = userId
				ctx.track(player)
				check(join(player), why .. ": повторный вход не удался")
				local entry = ItemRegistry.Get(uid)
				check(
					entry and entry.state == "Stored" and entry.owner == userId,
					why .. ": монстра нет в инвентаре"
				)
				check(
					entry.itemId == was.itemId and entry.rarity == was.rarity and entry.zone == was.zone,
					why .. ": вернулся не тот монстр"
				)
				check(
					DataService.CountItems(player) == count and DataService.Throw(player).record == record,
					why .. ": лишний монстр или рекорд не тот"
				)
			end
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D116 «To Cannon»: днём, в подготовку и обычной ночью — за полосу на место участка, не в пушку; Судная ночь, руки, пушка, полёт, показ, капкан, нокаут, шаг «Display», пауза — отказ; подделка места не меняет; место занято — рядом, не на полосу",
	function(A, B, ctx)
		ensureDay()
		local cfg = Throw.ToCannon
		local clock = 1000 -- часы паузы: 10 с не ждём
		ThrowService.Clock = function()
			return clock
		end
		ThrowService.People = function() -- тестовых нет в Players; настоящий игрок не мешает: ни рядом, ни как деталь
			return { A, B }
		end
		local ok, err = pcall(function()
			DataService.GetData(A).strength = 0
			local root = A.Character.PrimaryPart
			local humanoid = A.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
			local plot = plotOf(A)
			local wantX = ({ 28, 14, 0, -14, -28 })[plot.index]
			-- к воротам своего музея: дальше порога; отметка MoveGuard — здесь (ходьбы в тесте нет)
			local function away()
				local gate = MapLayout.PlotCFrame(plot.index) * CFrame.new(Throw.Cannon.Home)
				A:MoveTo(gate.Position + Vector3.new(0, 3, 0))
				MoveGuard.Mark(A)
			end
			local function nextTime()
				clock += cfg.Pause
				away()
			end
			local function arrived(why: string)
				local foot = root.Position.Y - Standing.Height(root, humanoid)
				check(
					math.abs(root.Position.X - wantX) < 0.01
						and math.abs(root.Position.Z - 20.6) < 0.01
						and math.abs(foot - MapLayout.Heights.Ground) < 0.01,
					("%s: стоит не на месте участка %d: %s"):format(
						why,
						plot.index,
						tostring(root.Position)
					)
				)
				check(root.CFrame.LookVector.Z < -0.99, why .. ": не лицом к уровням")
			end
			local function refused(why: string, code: string)
				local before = root.CFrame
				A:ClearSent()
				A:SetAttribute("CannonDenied", nil)
				check(not ThrowService.ToCannon(A), why .. ": перенесло")
				check(root.CFrame == before, why .. ": место изменилось")
				check(A:GetAttribute("CannonDenied") ~= nil, why .. ": клиент не узнал об отказе")
				check(
					code == "Guide" or A:WasNotified(ToCannonRules.Texts[code]),
					why .. ": не то сообщение: " .. table.concat(A:Notices(), "; ")
				)
			end

			-- день: перенос на место участка, на полосу и в пушку не ставит, MoveGuard спокоен
			away()
			check(ThrowService.ToCannon(A), "днём не перенесло: " .. table.concat(A:Notices(), "; "))
			arrived("день")
			check(not MapLayout.OnThrowStrip(root.Position), "поставило на полосу")
			ThrowService.Handlers.Watch(A)
			check(not ThrowService.InCannon(A), "после переноса сел в пушку сам")
			check(
				(A:GetAttribute("CannonAt") - root.Position).Magnitude < 0.01,
				"клиенту не сообщена точка переноса"
			)
			local readyIn = (A:GetAttribute("CannonReadyAt") or 0) - workspace:GetServerTimeNow()
			check(
				math.abs(readyIn - cfg.Pause) < 0.5,
				"клиенту не сообщён конец паузы: через " .. readyIn
			)
			check(A:GetAttribute("CannonDenied") == nil, "перенос отмечен как отказ")
			check((MoveGuard.Step(A)), "перенос сочтён нарушением")
			task.wait(0.3)
			check((MoveGuard.Step(A)), "после переноса — нарушение")

			-- пауза: раньше — отказ, после — снова можно
			away()
			refused("сразу второй раз", "Wait")
			clock += cfg.Pause - 0.1
			refused("за 0.1 с до конца паузы", "Wait")
			clock += 0.2
			check(ThrowService.ToCannon(A), "после паузы не перенесло")
			arrived("после паузы")

			-- рядом с полосой незачем; сервер мягче клиента на Slack
			clock += cfg.Pause
			local edge = MapLayout.ThrowEdge.z1 + cfg.Far - cfg.Slack
			A:MoveTo(Vector3.new(0, MapLayout.Heights.Ground + 3, edge - 1))
			MoveGuard.Mark(A)
			refused("рядом с полосой", "Near")
			A:MoveTo(Vector3.new(0, MapLayout.Heights.Ground + 3, edge + 1))
			MoveGuard.Mark(A)
			check(ThrowService.ToCannon(A), "в запасе на задержку сети не перенесло")

			-- подделка: лишние аргументы ничего не меняют
			local nan = 0 / 0
			for i, args in
				{
					{ Vector3.new(500, 80, -900) },
					{ { x = 1e9, position = Vector3.new(1, 2, 3) }, "Boom" },
					{ nan, Vector3.new(nan, nan, nan) },
				} :: { { any } }
			do
				nextTime()
				ThrowService.Handlers.Action(A, "ToCannon", table.unpack(args))
				arrived("поддельный запрос " .. i)
			end

			-- руки заняты
			nextTime()
			carry(ctx, A)
			refused("монстр в руках", "Hands")
			-- сдача краденого: с рук снято, запись журнала ещё идёт — отказ, но не про руки
			local held = A:GetAttribute("CarryingItemId")
			A:SetAttribute("CarryingItemId", nil)
			refused("идёт сдача добычи", "Wait")
			A:SetAttribute("CarryingItemId", held)
			check(ThrowService.SellCarried(A), "монстр не продан")

			-- капкан, нокаут, закреплён сервером, поимка
			for name, code in { Snared = "Stuck", Knocked = "Stuck", Catching = "Showing" } do
				A:SetAttribute(name, true)
				refused(name, code)
				A:SetAttribute(name, nil)
			end
			MoveGuard.Pin(A)
			refused("закреплён", "Stuck")
			MoveGuard.Unpin(A)

			-- обучение: шаги 1–5 — нет (кнопка спрятана, поэтому молча), на шестом — можно
			local guide = DataService.GetData(A).guide
			for step = 1, 5 do
				guide.step = step
				refused("шаг обучения " .. step, "Guide")
				check(#A:Notices() == 0, "шаг обучения " .. step .. ": лишняя строка")
			end
			guide.step = 6
			check(ThrowService.ToCannon(A), "на шаге качалки не перенесло")
			guide.step = 0

			-- в пушке, в полёте, пока показ не кончился
			clock += cfg.Pause
			onPad(A)
			check(ThrowService.InCannon(A), "не сел в пушку")
			refused("в пушке", "Seated")
			throwRolls(0.1, 0, 0.9)
			check(ThrowService.Start(A, "Boom"), "заряд не начался")
			refused("на заряде", "Seated")
			check(ThrowService.Press(A, workspace:GetServerTimeNow()), "нажатие не принято")
			check(ThrowService.Flying(A), "полёт не начался")
			refused("в полёте", "Flying")
			ThrowService.Handlers.Land(A)
			check(ThrowService.Veiled(A), "показ уже кончился")
			away()
			refused("показ не кончился", "Showing")
			ThrowService.Shown(A)
			ThrowService.SellCarried(A)
			away()
			check(ThrowService.ToCannon(A), "после показа не перенесло")

			-- подготовка и обычная ночь (D124) — можно, Судная ночь — нет
			TimeService.SkipTo("Preparation", 0)
			nextTime()
			check(ThrowService.ToCannon(A), "в подготовку не перенесло")
			TimeService.SkipTo("DoomNight", 0)
			nextTime()
			refused("Судная ночь", "Night")
			TimeService.SkipTo("Night", 0)
			nextTime()
			check(ThrowService.ToCannon(A), "обычной ночью не перенесло")
			ensureDay()

			-- место занято — ближайшее свободное вбок: за полосой, на земле, не дальше ±32
			local beside = CFrame.new(wantX, MapLayout.Heights.Ground + 3, cfg.Z)
			local function aside(why: string)
				nextTime()
				check(ThrowService.ToCannon(A), why .. ": не перенесло")
				local at = root.Position
				local foot = at.Y - Standing.Height(root, humanoid)
				check(math.abs(at.X - wantX) > 0.01, why .. ": поставило на занятое место")
				check(
					math.abs(at.X) <= 32
						and math.abs(at.Z - 20.6) < 0.01
						and math.abs(foot - MapLayout.Heights.Ground) < 0.01,
					why .. ": сдвинуло не туда: " .. tostring(at)
				)
				check(not MapLayout.OnThrowStrip(at), why .. ": поставило на полосу")
				check(
					(A:GetAttribute("CannonAt") - at).Magnitude < 0.01,
					why .. ": клиенту не сообщена точка"
				)
			end
			local function toPlace(why: string)
				nextTime()
				check(ThrowService.ToCannon(A), why .. ": не перенесло")
				arrived(why)
			end
			-- другой игрок на месте
			B:MoveTo(beside.Position)
			aside("на месте другой игрок")
			local gap = (root.Position - B.Character.PrimaryPart.Position) * Vector3.new(1, 0, 1)
			check(
				gap.Magnitude >= cfg.Apart and gap.Magnitude < cfg.Apart + cfg.SideStep,
				("до соседа %.1f"):format(gap.Magnitude)
			)
			-- соседа сервер поставил сюда только что, а запоздавшие пакеты показывают его на прежней точке: место занято
			-- (у B своё место участка — точка переноса подменена); позже TransferGrace — свободно
			local before = Vector3.new(0, 500, -2000)
			B:MoveTo(before)
			MoveGuard.Mark(B)
			nextTime()
			check(ThrowService.ToCannon(B), "соседа не перенесло: " .. table.concat(B:Notices(), "; "))
			B:SetAttribute("CannonAt", beside.Position)
			B:MoveTo(before)
			check(
				ThrowService.ToCannon(A),
				"рядом с перенесённым соседом не перенесло"
			)
			check(
				math.abs(root.Position.X - wantX) >= cfg.Apart,
				"поставило к соседу, которого сервер только что перенёс"
			)
			toPlace("соседа перенесло давно")
			-- брошенный монстр на месте: у прежнего музея он твёрдый; у музея ×3 — нет, но место занято и под ним (D118):
			-- полширины и пол-игрока (5 по x, 4 по z) вокруг его середины
			B:MoveTo(beside.Position + Vector3.new(0, 0, GameConfig.Carry.DropForward))
			local uid = carry(ctx, B)
			CarryService.Drop(B)
			B:MoveTo(Vector3.new(0, 500, -2000))
			local dropped = ItemRegistry.Get(uid).part
			check(
				dropped.CanCollide == GameConfig.Carry.DropSolid and math.abs(dropped.Position.X - wantX) < 0.01,
				"монстр не лежит на месте участка"
			)
			aside("на месте брошенный монстр")
			check(
				math.abs(root.Position.X - dropped.Position.X) >= (dropped.Size.X + 5) / 2,
				("поставило в монстра: до середины %.1f"):format(
					math.abs(root.Position.X - dropped.Position.X)
				)
			)
			if X3 then
				-- лежит дальше по z, чем полдлины и 2, — не мешает; чуть ближе — мешает
				local reach = (dropped.Size.Z + 4) / 2
				dropped.CFrame = CFrame.new(wantX, dropped.Position.Y, 20.6 + reach + 0.2)
				toPlace("монстр рядом, но не на месте")
				dropped.CFrame = CFrame.new(wantX, dropped.Position.Y, 20.6 + reach - 0.2)
				aside("край монстра на месте")
				-- поднял — уже не в состоянии «на карте»: место свободно
				B:MoveTo(dropped.Position)
				CarryService.Handlers.Pickup(B, uid)
				check(ItemRegistry.Get(uid).state ~= "OnMap", "монстр не поднят")
				CarryService.LoseCarried(B, "тест")
				-- и под широкой ношей соседа, который сам стоит дальше Apart, — тоже
				local load = ItemRegistry.Get(carry(ctx, B, "Z1DaisywingDragonfly", "Epic")).part
				B:MoveTo(beside.Position + Vector3.new(cfg.Apart + 0.5, 0, 0))
				check(
					math.abs(load.Position.X - wantX) < (load.Size.X + 5) / 2
						and math.abs(load.Position.Z - 20.6) < (load.Size.Z + 4) / 2,
					("ноша соседа не над местом: %s, размер %s"):format(
						tostring(load.Position),
						tostring(load.Size)
					)
				)
				toPlace("монстр в руках соседа")
			else
				dropped.CanCollide = false
				toPlace("деталь на месте не твёрдая")
			end
			dropped:Destroy()
			-- занято всё — своё место, перенос всё равно есть
			local wall = Instance.new("Part")
			wall.Name = "ToCannonTestWall"
			wall.Anchored = true
			wall.Size = Vector3.new(80, 6, 4)
			wall.CFrame = beside * CFrame.new(-wantX, 0, 0)
			wall.Parent = workspace
			local walled, wallErr = pcall(toPlace, "занято всё")
			wall:Destroy()
			check(walled, tostring(wallErr))
			-- погибший рядом не мешает
			B:MoveTo(beside.Position)
			local neighbour = B.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
			neighbour.Health = 0
			B.Character.PrimaryPart.CanCollide = true -- у манекена детали не твёрдые, у настоящего персонажа — твёрдые
			toPlace("на месте погибший")

			-- выход снимает паузу; без профиля и мёртвому — отказ
			nextTime()
			check(ThrowService.ToCannon(A), "утром не перенесло")
			ThrowService.OnPlayerRemoving(A)
			away()
			check(ThrowService.ToCannon(A), "пауза пережила выход")
			local stranger = TestPlayer.new("Тест_без_профиля")
			local denied = not ThrowService.ToCannon(stranger)
			stranger:Destroy()
			check(denied, "перенесло без профиля")
			nextTime()
			humanoid.Health = 0
			refused("погибший", "Dead")
		end)
		ThrowService.Clock, ThrowService.People = nil, nil
		for _, name in { "Snared", "Knocked", "Catching" } do
			A:SetAttribute(name, nil)
		end
		MoveGuard.Unpin(A)
		throwCleanup()
		ensureDay()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D102 пушки: в мире нет, у игроков на полосе — ≤ 150 частей, ствол на оси цапф 27°, манометр, грани с полосой 0",
	function(A, B)
		ensureDay()
		local ok, err = pcall(function()
			for _, model in CollectionService:GetTagged("Cannon") do
				check(model:GetAttribute("Vanish") ~= nil, "пушка в мире без игрока: " .. model.Name)
			end
			onPad(A, -30)
			onPad(B, 30)
			local cannons = { cannonOf(A), cannonOf(B) }
			check(cannons[1] and cannons[2], "пушки не появились у игроков на полосе")
			local folder = nil
			for _, model in cannons :: { Model } do
				check(
					math.abs(model.WorldPivot.X) <= MapLayout.Cannons.max + 1e-3
						and math.abs(model.WorldPivot.Z - MapLayout.Cannons.z) < 1e-3,
					model.Name .. " не на полосе"
				)
				local parts, meshes = 0, 0
				for _, d in model:GetDescendants() do
					if d:IsA("BasePart") then
						parts += 1
						if d:IsA("MeshPart") then
							meshes += 1
							check(not d.CanCollide, d.Name .. ": меш со столкновением")
						end
					end
				end
				check(
					parts <= 150 and meshes == 5,
					("%s: частей %d, мешей %d"):format(model.Name, parts, meshes)
				)
				local barrel = model:FindFirstChild("Barrel")
				-- у ствола — 3 меша набора и манометр шага 9 (циферблат, 2 шкалы, стрелка с осью «Dial»)
				local barrelMeshes = 0
				for _, d in if barrel then barrel:GetChildren() else {} do
					if d:IsA("MeshPart") then
						barrelMeshes += 1
					end
				end
				check(barrelMeshes == 3, model.Name .. ": у ствола не 3 меша")
				local needle = barrel and barrel:FindFirstChild("Needle")
				local face = barrel and barrel:FindFirstChild("DialFace")
				check(
					needle and face and face:FindFirstChild("Dial") and not needle.CanCollide,
					model.Name .. ": нет стрелки манометра или её оси"
				)
				local look = barrel.WorldPivot.LookVector
				local elev = math.deg(math.asin(look.Y))
				check(
					elev > 26.9 and elev < 27.1 and look.Z < 0,
					("%s: ствол %.1f° к −z"):format(model.Name, elev)
				)
				check((model:GetAttribute("Bore") or 0) >= 4.5, model.Name .. ": просвет дула < 4.5")
				folder = folder or model.Parent
			end
			local map = folder and folder.Parent
			check(map and map:FindFirstChild("ThrowEdge"), "нет Map.ThrowEdge рядом с пушками")
			local tmp = Instance.new("Folder")
			folder:Clone().Parent = tmp
			map.ThrowEdge:Clone().Parent = tmp
			local ground = map:FindFirstChild("Ground")
			if ground then
				ground:Clone().Parent = tmp
			end
			local flat, tilted = FaceCheck.Scan(tmp), FaceCheck.ScanAny(tmp)
			tmp:Destroy()
			check(
				flat == 0 and tilted == 0,
				("совпадающих граней %d, под углом %d"):format(flat, tilted)
			)
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D100 золото: Легендарная особь (и прежняя Secret) — золотые карты, остальные редкости — свои",
	function()
		local id = "Z1BloomtailPeafowl"
		check(
			Server.Looks:FindFirstChild(id .. "Stern_Gold"),
			"нет Looks/" .. id .. "Stern_Gold (scripts/make_looks.py)"
		)
		for _, rarity in { "Common", "Rare", "Epic", "Legendary", "Secret" } do
			local want = rarity == "Legendary" or rarity == "Secret"
			local part = ItemFactory.Create(id, rarity)
			local gold, plain = 0, 0
			for _, look in part:GetDescendants() do
				if look:IsA("SurfaceAppearance") then
					local golden = string.sub(look.Name, -5) == "_Gold"
					gold += if golden then 1 else 0
					plain += if golden then 0 else 1
				end
			end
			local flag = part:GetAttribute("Gold") == true
			part:Destroy()
			check(
				flag == want and (if want then gold > 0 and plain == 0 else gold == 0 and plain > 0),
				("%s: золотых %d, обычных %d, Gold %s"):format(rarity, gold, plain, tostring(flag))
			)
		end
	end
)

test(
	"D100 объявление: Легендарный — строкой вверху у всех на сервере после показа, Эпический — нет, босс — только своё",
	function(A, B)
		ensureDay()
		local published: { any } = {}
		local ok, err = pcall(function()
			AnnounceService.Reset()
			AnnounceService.Audience = function()
				return { A, B }
			end
			AnnounceService.Publish = function(payload)
				table.insert(published, payload)
			end
			DataService.GetData(A).strength = 0
			local function throwAs(rarity: string, bossRoll: number): any
				onPad(A)
				B:ClearSent()
				throwRolls(0.1, 0, bossRoll)
				ThrowService.ForceRarity = rarity
				local result = throwOnce(A, "Boom", false)
				ThrowService.ForceRarity = nil
				return result
			end
			-- Легендарный: до конца показа — тишина, после — строка у обоих, на другие серверы не уходит
			local legend = throwAs("Legendary", 0.9)
			check(legend.rarity == "Legendary" and not legend.boss, "не Легендарный или босс")
			check(
				lastSent(B, Remotes.Names.Announce) == nil,
				"Легендарный объявлен до конца показа"
			)
			ThrowService.Shown(A)
			local name = (A :: any).DisplayName or A.Name
			local text = AnnounceService.RarityText(name, "Legendary", legend.itemId)
			check(
				text ~= nil
					and text.key == "Rarity.LegendaryCatch"
					and text.args[1] == name
					and text.args[2].name == Items[legend.itemId].displayName,
				"текст: " .. (if text then Loc.English(text) else "нет")
			)
			local sentB, sentA = lastSent(B, Remotes.Names.Announce), lastSent(A, Remotes.Names.Announce)
			check(
				sentB ~= nil
					and sentA ~= nil
					and Loc.English(sentB) == Loc.English(text :: any)
					and Loc.English(sentA) == Loc.English(text :: any),
				"Легендарный не объявлен всем на сервере"
			)
			check(#published == 0, "Легендарный ушёл на другие серверы")
			ThrowService.SellCarried(A)
			-- Эпический и ниже — без объявления
			throwAs("Epic", 0.9)
			ThrowService.Shown(A)
			check(lastSent(B, Remotes.Names.Announce) == nil, "Эпический объявлен")
			check(
				AnnounceService.RarityText(name, "Epic", legend.itemId) == nil,
				"у Эпического есть текст"
			)
			ThrowService.SellCarried(A)
			-- босс: своё объявление (на все серверы), строки «Легендарного» нет
			local boss = throwAs("Legendary", 0)
			check(boss.boss == 1, "босс не выпал")
			ThrowService.Shown(A)
			check(B:WasNotified(AnnounceService.BossText(A.Name, 1)), "босс не объявлен")
			check(
				lastSent(B, Remotes.Names.Announce) == nil,
				"босс объявлен ещё и как Легендарный"
			)
		end)
		ThrowService.ForceRarity = nil
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D75 босс: выпал — в профиль и на крышу, доход по зоне поимки (D122), объявления — после показа; доход особи — по зоне и редкости, вид не важен",
	function(A, B)
		ensureDay()
		local published: { any } = {}
		local ok, err = pcall(function()
			AnnounceService.Reset()
			AnnounceService.Audience = function()
				return { A, B }
			end
			AnnounceService.Publish = function(payload)
				table.insert(published, payload)
			end
			giveLovibums(A, "Mega", 1)
			DataService.GetData(A).strength = 0
			onPad(A)
			IncomeService.Handlers.Refresh(A)
			local before = A:GetAttribute("Income") or 0
			B:ClearSent()
			throwRolls(0.1, 0.1, 0, 0) -- у Меги две редкости; босс
			local result = throwOnce(A, "Mega", true)
			check(result.boss == 1, "босс не выпал")
			local record = DataService.Throw(A)
			check(
				record.bosses.Z1 == 1 and record.bossZone.Z1 == 1 and record.roof == 1,
				"босс не в профиле или не на крыше"
			)
			local roof = IncomeService.RoofOf(A)
			check(
				roof == math.floor(ThrowRules.BossIncome(1) + 0.5) and roof > ThrowRules.RarityIncome(1, "Legendary"),
				"доход босса: " .. tostring(roof)
			)
			check(A:GetAttribute("Income") == before + roof, "доход босса не в общем доходе")
			local text = AnnounceService.BossText(A.Name, 1)
			-- без спойлера: до конца показа капсула скрыта и объявлений нет
			check(ThrowService.Veiled(A), "капсула не скрыта до конца показа")
			check(not B:WasNotified(text) and #published == 0, "босс объявлен до конца показа")
			local carried = ItemRegistry.Get(result.uid)
			local seen = 0
			for _, d in if carried and carried.part then carried.part:GetDescendants() else {} do
				if d:IsA("BasePart") and d.Transparency < 1 then
					seen += 1
				end
			end
			check(
				carried and carried.part and carried.part.Transparency == 1 and seen == 0,
				"капсула видна до конца показа"
			)
			check(
				carried.part:GetAttribute("Veiled") == true,
				"клиент не узнает о завесе — видны веки"
			)
			ThrowService.Shown(A)
			check(not ThrowService.Veiled(A), "завеса не снята по концу показа")
			check(
				carried.part:GetAttribute("Veiled") == nil,
				"завеса осталась: монстр не оживёт"
			)
			check(A:WasNotified(text) and B:WasNotified(text), "босс не объявлен всем")
			check(
				#published == 1 and published[1].boss == 1 and published[1].name == A.Name,
				"босс не ушёл на все серверы"
			)
			check(ItemRegistry.GetCarriedBy(A) == result.uid, "вместе с боссом нет капсулы")
			ThrowService.SellCarried(A)
			check(
				not ThrowService.SetRoof(A, 5) and DataService.Throw(A).roof == 1,
				"на крышу поставлен чужой босс"
			)
			check(ThrowService.SetRoof(A, 1), "свой босс не ставится на крышу")
			-- приём объявления о боссе с другого сервера
			AnnounceService.Reset()
			B:ClearSent()
			check(
				AnnounceService.Receive({ name = "Гость", boss = 4, job = "другой" }),
				"чужой босс не показан"
			)
			check(B:WasNotified(AnnounceService.BossText("Гость", 4)), "текст чужого босса")
			check(
				not AnnounceService.Receive({ name = "Гость", boss = 99 }),
				"принят босс несуществующей зоны"
			)
			-- D122: доход особи — таблица зоны × редкость: без зоны поимки — родная зона вида, с зоной — вид не важен
			for itemId, def in Items do
				if def.income > 0 then
					for _, rarity in Rarities.Order do
						local function expected(zone: number): number
							return math.floor(ThrowRules.RarityIncome(zone, rarity) + 0.5)
						end
						check(
							IncomeService.Of(itemId, rarity) == expected(ThrowRules.NativeZone(itemId))
								and IncomeService.Of(itemId, rarity, 7) == expected(7),
							("доход особи: %s, %s"):format(itemId, rarity)
						)
					end
					check(
						IncomeService.Of(itemId) == IncomeService.Of(itemId, def.rarity),
						"без редкости особи — редкость вида: " .. itemId
					)
				end
			end
			-- редкость особи не зависит от вида: Легендарный любой вид зоны 1, доход — Легендарного зоны 1
			onPad(A)
			throwRolls(0.1, 0, 0.9)
			ThrowService.ForceRarity = "Legendary"
			local legend = throwOnce(A, "Boom", true)
			ThrowService.ForceRarity = nil
			local entry = legend.uid and ItemRegistry.Get(legend.uid)
			check(
				legend.rarity == "Legendary"
					and entry
					and entry.rarity == "Legendary"
					and Items[entry.itemId].rarity ~= "Legendary"
					and entry.part:GetAttribute("Rarity") == "Legendary",
				"Легендарная особь Обычного вида не записана"
			)
			check(
				legend.income == math.floor(ThrowRules.RarityIncome(1, "Legendary") + 0.5),
				"доход Легендарной особи"
			)
			check(A:GetAttribute("CarryingRarity") == "Legendary", "редкость ноши не у игрока")
			ThrowService.SellCarried(A)
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D55 занятый босс: второй не ловит, не начинает бой; подделки бросков — отказ без списания",
	function(A, B)
		ensureDay()
		check(waitBossHome(1), "пёс не дома")
		BossLootService.Handlers.Refresh()
		giveLovibums(A, "Turbo", 5)
		giveLovibums(B, "Turbo", 1)
		check(beginCatch(A, 1, 1), "поимка A не началась")
		B:ClearSent()
		check(not beginCatch(B, 1, 3), "B поймал у занятого босса")
		check(B:WasNotified("Catch.BossBusy"), "B не сказали, что босс занят")
		check(BattleService.Handlers.Begin(B, 1, 3) == nil, "B начал бой с занятым боссом")
		local a = CatchService.Handlers.Active(A)
		local t = workspace:GetServerTimeNow()
		local center = CatchService.Handlers.CenterAt(a.target, t + CG.FlightTime)
		local good = gestureTo(a, center)
		check(good, "жест в существо не нашёлся")
		local TH = GameConfig.Catch.Throw
		local function with(field: string, value: any): any
			local g = table.clone(good)
			g[field] = value
			return g
		end
		local fakes = {
			{ "Mega", good, t }, -- вида нет в запасе
			{ "Ultra", good, t },
			{ "Turbo", good, t + 5 }, -- время из будущего
			{ "Turbo", good, t - 5 }, -- старое
			{ "Turbo", good, 0 / 0 },
			{ "Turbo", center, t }, -- точка прицела от клиента (старый формат) — не верим
			{ "Turbo", Vector3.new(0 / 0, 0, 0), t },
			{ "Turbo", with("length", TH.MinSwipe * 0.5), t }, -- короткий жест — не бросок
			{ "Turbo", with("speed", TH.MinSpeed * 0.5), t }, -- медленный
			{ "Turbo", with("dx", 5), t }, -- вбок
			{ "Turbo", with("dy", 1), t }, -- вниз
			{ "Turbo", with("speed", 0 / 0), t },
			{ "Turbo", with("length", math.huge), t },
			{ "Turbo", { dx = "0", dy = -1, speed = 3, length = 0.3 }, t },
			{ "Turbo", "строка", t },
		}
		for _, f in fakes do
			task.wait(0.3)
			CatchService.Handlers.Action(A, "Throw", f[1], f[2], workspace:GetServerTimeNow() + (f[3] - t))
		end
		check(stockOf(A, "Turbo") == 5 and a.session.throws == 0, "поддельный бросок засчитан")
		check(a.last == nil, "поддельный бросок дошёл до проверки попадания")
		CatchService.Handlers.Action(B, "Throw", "Turbo", good, workspace:GetServerTimeNow())
		check(stockOf(B, "Turbo") == 1, "бросок без своей мини-игры засчитан")
		throw(A, "Turbo", false)
		check(stockOf(A, "Turbo") == 4, "настоящий бросок не засчитан")
		throw(A, "Turbo", false)
		check(stockOf(A, "Turbo") == 4, "бросок раньше паузы засчитан")
		CatchService.Handlers.Action(A, "Leave")
		check(waitCatchEnd(A, 3), "«Уйти» не закончило поимку")
		TimeService.ResetClock()
	end
)

test(
	"D55 бросок жестом: точку считает сервер; в существо — попадание, в рывке уклонения — промах",
	function(A)
		ensureDay()
		check(waitBossHome(1), "пёс не дома")
		BossLootService.Handlers.Refresh()
		giveLovibums(A, "Turbo", 4)
		check(beginCatch(A, 1, 1), "поимка не началась")
		local a = CatchService.Handlers.Active(A)
		check(typeof(a.camera) == "CFrame" and typeof(a.stage) == "Vector3", "нет камеры поимки")
		check(
			(a.camera.Position - a.stage).Magnitude <= GameConfig.Catch.Game.Camera.Max * 1.1,
			"камера далеко от существа"
		)
		-- в существо: попадание (шанс — побег, чтобы не начинать бой); точка — та, что дал бы клиент
		CatchService.Handlers.SetRoll(0.999)
		local t = workspace:GetServerTimeNow()
		local center = CatchService.Handlers.CenterAt(a.target, t + CG.FlightTime)
		local g = gestureTo(a, center)
		check(g, "жест в существо не нашёлся")
		CatchService.Handlers.Action(A, "Throw", "Turbo", g, t)
		check(
			a.last and a.last.outcome == "Escape",
			"бросок в существо — не попадание: " .. tostring(a.last and a.last.outcome)
		)
		local parsed = CatchThrow.Parse(g)
		check(
			parsed and a.last and (a.last.aim - CatchThrow.Aim(a.camera, a.stage, parsed)).Magnitude < 1e-6,
			"сервер посчитал другую точку"
		)
		check(stockOf(A, "Turbo") == 3, "попадание не списало Ловибум")
		CatchService.Handlers.SetRoll(nil)
		-- в рывке уклонения: жест в место, где существо стоит обычно, — промах (сервер считает, где оно в момент прилёта)
		waitReady(A)
		local p, target = a.target.params, a.target
		local function dodging(at: number): boolean
			local arrival = at + CG.FlightTime
			local pose = CreatureMotion.Pose(p, arrival)
			local c = CreatureMotion.Center(target.home, pose, target.height)
			local r = CatchRules.CircleRadius(arrival, a.session.since, p.scale)
			return math.abs(pose.dodge) >= 0.99 and not CatchRules.IsHit(a.stage, c, r)
		end
		local found: number? = nil
		local from = workspace:GetServerTimeNow() + 0.3
		for i = 0, 600 do
			local at = from + i * 0.05
			if dodging(at) and dodging(at + 0.1) then
				found = at
				break
			end
		end
		check(found, "нет уклонения в ближайшие 30 с")
		while workspace:GetServerTimeNow() < (found :: number) do
			task.wait()
		end
		CatchService.Handlers.Action(A, "Throw", "Turbo", gestureTo(a, a.stage), workspace:GetServerTimeNow())
		check(
			a.last and a.last.outcome == "Miss",
			"в рывке уклонения — не промах: " .. tostring(a.last and a.last.outcome)
		)
		check(stockOf(A, "Turbo") == 2, "промах не списал Ловибум")
		CatchService.Handlers.Action(A, "Leave")
		check(waitCatchEnd(A, 3), "«Уйти» не закончило поимку")
		TimeService.ResetClock()
	end
)

test(
	"D55 прерывания: ночь, выход и гибель снимают закрепление, существо возвращается",
	function(A, B)
		ensureDay()
		check(waitBossHome(1), "пёс не дома")
		BossLootService.Handlers.Refresh()
		check(beginCatch(A, 1, 4), "поимка не началась")
		TimeService.SkipTo("Night", 0)
		check(waitCatchEnd(A, 3), "ночь не прервала поимку")
		check(BossLootService.IsOpen(1), "босс не освободился ночью")
		TimeService.ResetClock()
		ensureDay()
		BossLootService.Handlers.Refresh()
		check(beginCatch(B, 1, 2), "поимка B не началась")
		local _, humanoid = A.Character, B.Character and B.Character:FindFirstChildOfClass("Humanoid")
		if humanoid then
			humanoid.Health = 0
			check(waitCatchEnd(B, 3), "гибель не прервала поимку")
		else
			CatchService.Abort(B, "Died")
		end
		check(BossLootService.IsOpen(1), "босс не освободился после гибели")
		TimeService.ResetClock()
	end
)

test(
	"D104 ночь: в Судную ночь скорость 14 → 20 (музей ×3 — 28 → 40), днём — 28 → 40; груз — те же множители, переход по фазе",
	function(A)
		local Speed = require(ReplicatedStorage.Shared.Speed)
		local ok, err = pcall(function()
			local night, day = GameConfig.NightSpeed, GameConfig.Progression.Speed
			local low, high = if X3 then 28 else 14, if X3 then 40 else 20 -- D104 п. 11, D116 п. 4
			check(night.min == low and night.max == high, ("ночная шкала не %d → %d"):format(low, high))
			check(day.min == 28 and day.max == 40, "дневная шкала не 28 → 40")
			check(
				Speed.Walk(0, nil, true) == low and Speed.Walk(day.cap, nil, true) == high,
				"ночь: края шкалы"
			)
			check(Speed.Walk(0) == 28 and Speed.Walk(day.cap) == 40, "день: края шкалы")
			check(
				math.abs(Speed.Walk(0, "Heavy", true) - low * GameConfig.Carry.WeightSpeed.Heavy) < 1e-9,
				"ночь: груз не тот же множитель"
			)
			local humanoid = A.Character:FindFirstChildOfClass("Humanoid")
			local strength = A:GetAttribute("Strength") or 0
			doomNight()
			CarryService.RefreshSpeed(A) -- макет игрока не в Players:GetPlayers(): пересчёт фазы его не видит
			check(
				math.abs(humanoid.WalkSpeed - Speed.Walk(strength, nil, true)) < 0.05,
				("Судная ночь: скорость %.2f"):format(humanoid.WalkSpeed)
			)
			ensureDay()
			CarryService.RefreshSpeed(A)
			check(
				math.abs(humanoid.WalkSpeed - Speed.Walk(strength)) < 0.05,
				("день: скорость %.2f"):format(humanoid.WalkSpeed)
			)
		end)
		ensureDay()
		CarryService.RefreshSpeed(A)
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"Босс 4 после импорта: меши всех частей Сфинкса загружены, с картами",
	function()
		local sphinxOrder = (BossService.RigOf(4) :: any).Order
		local problems = {}
		local boss = BossService.Get(4) :: BossService.Boss
		for _, name in sphinxOrder do
			local part = boss.model:FindFirstChild(name)
			if not (part and part:IsA("MeshPart") and part:FindFirstChildOfClass("SurfaceAppearance")) then
				table.insert(problems, "Сфинкс/" .. name .. ": не меш с картами")
			end
		end
		check(#problems == 0, table.concat(problems, "; "))
	end
)

-- Уровень музея игрока: профиль и здание (как команда DevTools MuseumLevel).
local function setMuseumLevel(player: any, level: number)
	DataService.GetData(player).museumLevel = level
	PlotService.ShowLevel(plotOf(player), level)
end

test(
	"D101: места по уровням (SlotsByLevel), порядок открытия как утверждён, балкон с уровня 6; из закрытых видны 2 следующих",
	function(A, B, ctx)
		local plot = plotOf(A)
		for level = 1, 10 do
			setMuseumLevel(A, level)
			local standing, open, wrong = 0, 0, 0
			local shown = math.min(GameConfig.Museum.SlotsByLevel[level] + 2, 20)
			for slot, showcase in plot.showcases do
				local inWorld = showcase:IsDescendantOf(workspace)
				if inWorld then
					standing += 1
				end
				check(inWorld == (slot <= shown), ("ур. %d: видно ли место %d"):format(level, slot))
				local isOpen = showcase:GetAttribute("Open") == true
				if isOpen then
					open += 1
				end
				if isOpen ~= (Layout.Places[slot].unlock <= level) then
					wrong += 1
				end
			end
			check(
				standing == shown,
				("ур. %d: постаментов %d, ждали %d"):format(level, standing, shown)
			)
			check(
				open == GameConfig.Museum.SlotsByLevel[level],
				("ур. %d: открыто %d мест"):format(level, open)
			)
			check(wrong == 0, ("ур. %d: мест не по уровню открытия: %d"):format(level, wrong))
			check(
				MuseumService.SlotCount(A) == open,
				("ур. %d: сервер считает %d мест"):format(level, MuseumService.SlotCount(A))
			)
		end
		check(Layout.BalconyLevel == 6, "балкон не с уровня 6")
		-- закрытое место встаёт там, где кто-то стоял: его выводит на пол, внутри тумбы он не остаётся
		setMuseumLevel(A, 1)
		local late = plot.showcases[9]
		check(late.Parent == nil, "место 9 видно на уровне 1")
		local PedestalRoom = require(Server.Util.PedestalRoom)
		PedestalRoom.Extra[B] = true
		B:MoveTo((late.CFrame * CFrame.new(0, 1 - late.Size.Y / 2, 0)).Position)
		setMuseumLevel(A, 2)
		PedestalRoom.Extra[B] = nil
		local off = late.CFrame:PointToObjectSpace(B.Character.HumanoidRootPart.Position)
		check(
			late.Parent ~= nil and math.max(math.abs(off.X), math.abs(off.Z)) > late.Size.X / 2,
			"остался внутри появившегося места: " .. tostring(off)
		)
		-- на уровне 5 место 12 (балкон) закрыто: выставить нельзя; на уровне 6 — можно
		setMuseumLevel(A, 5)
		near(A, plot.showcases[12])
		local uid = carry(ctx, A)
		MuseumService.Handlers.Display(A, plot, 12)
		check(ItemRegistry.Get(uid).state == "Carried", "на закрытое место 12 выставилось")
		setMuseumLevel(A, 6)
		MuseumService.Handlers.Display(A, plot, 12)
		local entry = ItemRegistry.Get(uid)
		check(
			entry.state == "Displayed" and entry.slot == 12,
			"на открытое место 12 балкона не выставилось"
		)
		check(plot.showcases[12]:GetAttribute("Occupied") == true, "место 12 не занято")
		check(DataService.GetData(A).items[uid].slot == 12, "профиль: не место 12")
	end
)

-- Тест хранилища с открытой дверью: сейчас оно закрыто для всех (Vault.Closed), а код остался.
local function openVault(fn: (...any) -> ()): (...any) -> ()
	return function(...)
		local vault = GameConfig.Museum.Vault
		vault.Closed = false
		local ok, err = pcall(fn, ...)
		vault.Closed = true
		if not ok then
			error(err, 0)
		end
	end
end

test(
	"D126 хранилище закрыто для всех: в двери глухая стенка обычной группы, подсказок нет, кто внутри — у двери снаружи",
	function(A, B, _ctx)
		local plot = plotOf(A)
		local D = Layout.Ramp.Door
		local panel = plot.model.Building:FindFirstChild("VaultPanel") :: BasePart
		check(
			panel and panel.CanCollide and panel.Anchored and panel.Transparency == 0,
			"в двери хранилища нет твёрдой стенки"
		)
		check(panel.CollisionGroup == "Default", "группа стенки " .. panel.CollisionGroup)
		-- во весь проём, по углам и в середине: ни хозяин, ни чужой не проходят
		for _, player in { A, B } do
			VaultService.Handlers.ApplyGroup(player)
			local params = RaycastParams.new()
			params.CollisionGroup = player.Character.HumanoidRootPart.CollisionGroup
			params.RespectCanCollide = true
			-- прежний барьер — на том же месте и чужому тоже стена: проверяется только новая стенка
			params.FilterDescendantsInstances = { A.Character, B.Character, plot.model.VaultBarrier }
			for _, x in { D.X0 + 0.1, (D.X0 + D.X1) / 2, D.X1 - 0.1 } do
				for _, y in { 0.1, 3, D.Height - 0.1 } do
					local from = plot.floorOrigin * Vector3.new(x, y, D.Z0 - 2)
					local ahead = plot.floorOrigin:VectorToWorldSpace(Vector3.new(0, 0, 6))
					local hit = workspace:Raycast(from, ahead, params)
					check(
						hit ~= nil and hit.Instance == panel,
						("%s проходит в x %.1f, y %.1f"):format(player.Name, x, y)
					)
				end
			end
		end
		for _, d in plot.model:GetDescendants() do
			local action = if d:IsA("ProximityPrompt") then d:GetAttribute("Action") else nil
			check(action ~= "VaultInventory" and action ~= "VaultDefense", "подсказка " .. tostring(action))
		end
		-- оказался внутри — и хозяин, и чужой снаружи у двери, без строки
		for _, spot in { SPOT.VaultRoom, SPOT.VaultStair } do
			for _, player in { A, B } do
				player:ClearSent()
				player.Character.HumanoidRootPart.CFrame = plot.floorOrigin * CFrame.new(spot)
			end
			check(VaultService.Handlers.Tick() == 2, "не вынесены оба")
			for _, player in { A, B } do
				local at = plot.floorOrigin:PointToObjectSpace(player.Character.HumanoidRootPart.Position)
				check(at.Y > 0 and at.Z < D.Z0, player.Name .. " остался внутри")
				check(not player:WasNotified("Only the museum owner"), player.Name .. ": лишняя строка")
			end
		end
		check(
			VaultService.IsTight(SPOT.VaultRoom, false) and not VaultService.IsTight(SPOT.VaultDoor, true),
			"у глухой стенки ноша уменьшается"
		)
	end
)

test(
	"D48: хранилище — барьер только для своего владельца, чужого выставляет сервер",
	openVault(function(A, B, _ctx)
		local plotA, plotB = plotOf(A), plotOf(B)
		local ownA, barrierA =
			VaultService.Handlers.OwnerGroup(plotA.index), VaultService.Handlers.BarrierGroup(plotA.index)
		local barrierB = VaultService.Handlers.BarrierGroup(plotB.index)
		check(VaultService.Handlers.GroupOf(A) == ownA, "группа владельца A")
		check(
			not PhysicsService:CollisionGroupsAreCollidable(ownA, barrierA),
			"A не проходит свой барьер"
		)
		check(
			PhysicsService:CollisionGroupsAreCollidable(ownA, barrierB),
			"A проходит барьер чужого хранилища B"
		)
		check(
			PhysicsService:CollisionGroupsAreCollidable("Default", barrierA),
			"посторонний проходит барьер A"
		)
		local wall = plotA.model:FindFirstChild("VaultBarrier") :: BasePart
		check(
			wall and wall.CanCollide and wall.CollisionGroup == barrierA,
			"барьер в двери хранилища A"
		)
		VaultService.Handlers.ApplyGroup(A)
		check(A.Character.HumanoidRootPart.CollisionGroup == ownA, "персонаж A не в своей группе")
		-- чужой в хранилище A — к двери под пандусом; владелец остаётся
		local inside = plotA.floorOrigin * CFrame.new(SPOT.VaultRoom)
		B.Character.HumanoidRootPart.CFrame = inside
		A.Character.HumanoidRootPart.CFrame = inside * CFrame.new(4, 0, 0)
		check(VaultService.Handlers.Tick() >= 1, "чужого не выставили")
		local bAt = plotA.floorOrigin:PointToObjectSpace(B.Character.HumanoidRootPart.Position)
		local doorZ = Layout.Ramp.Door.Z0
		check(bAt.Y > 0 and bAt.Z < doorZ, "B не у двери хранилища")
		check(B:WasNotified("Only the museum owner"), "B не получил подсказку")
		local aAt = plotA.floorOrigin:PointToObjectSpace(A.Character.HumanoidRootPart.Position)
		check(aAt.Y < 0, "владельца A выставили из своего хранилища")
		-- на лестнице под пандусом за дверью — тоже
		B.Character.HumanoidRootPart.CFrame = plotA.floorOrigin * CFrame.new(SPOT.VaultStair)
		VaultService.Handlers.Tick()
		bAt = plotA.floorOrigin:PointToObjectSpace(B.Character.HumanoidRootPart.Position)
		check(bAt.Z < doorZ, "B остался на лестнице хранилища A")
		-- окна хранилища: только владельцу и рядом (пульты закрытого не ставятся — вместо терминала сундук)
		local terminal = plotA.chest
		B:MoveTo(terminal.Position)
		B:ClearSent()
		VaultService.Handlers.Open(B, plotA, terminal, "Inventory")
		for _, sent in B.Sent do
			check(
				sent.name ~= Remotes.Names.OpenWindow,
				"чужому открылось окно хранилища A"
			)
		end
		A:MoveTo(terminal.Position)
		A:ClearSent()
		VaultService.Handlers.Open(A, plotA, terminal, "Inventory")
		local opened = false
		for _, sent in A.Sent do
			opened = opened or (sent.name == Remotes.Names.OpenWindow and sent.args[1] == "Inventory")
		end
		check(opened, "владельцу не открылось окно «Инвентарь»")
	end)
)

test(
	"D112 крыша: босс ростом 25 (×3 — 75), выше любого Легендарного, на своей площадке, лицом к площади, лапы на плите",
	function(A, _B, _ctx)
		local plot = plotOf(A)
		local record = DataService.Throw(A)
		local B, R = Layout.Boss, Layout.Roof
		record.bosses.Z1 = 1
		record.roof = 1
		RoofBossService.Show(A)
		local holder
		for _ = 1, 100 do -- копия босса может собираться (меши)
			holder = plot.model:FindFirstChild(RoofBossService.Name)
			if holder then
				break
			end
			task.wait(0.1)
		end
		local boss = holder and holder:FindFirstChild("Boss")
		check(boss ~= nil and boss:IsA("Model"), "босс 1 не встал на крышу")
		if boss then
			check(
				CollectionService:HasTag(boss, RoofBossService.Tag) and boss:GetAttribute("Zone") == 1,
				"у копии нет тега RoofBoss или зоны (клиент не оживит)"
			)
			check(not CollectionService:HasTag(boss, "Boss"), "копия на крыше с тегом боя Boss")
			-- в профиле только номер зоны: у уже пойманного босса на крыше — та модель, что сейчас в игре (D142)
			local id = BossLooks.Id(1)
			for _, name in BossService.RigOf(1).Order do
				local part = boss:FindFirstChild(name, true)
				local mesh = BossModels[id].meshes[name]
				check(
					part ~= nil and part:IsA("MeshPart") and mesh ~= nil and part.MeshId == mesh,
					("на крыше не модель %d: часть %s"):format(id, name)
				)
			end
			local cf, size = boss:GetBoundingBox()
			-- у нового пса (D142) ширина и глубина — по всем позам крыши сразу, рост — по стойке: 75 или меньше, если упёрся в
			-- ширину места
			local room = BossService.RigOf(1).Room
			local tall, rest = if X3 then 75 else 25, size.Y
			if room then
				local k = boss:GetAttribute("RoofScale") :: number
				cf, size = boss:GetPivot() * CFrame.new((room.Min + room.Max) / 2 * k), (room.Max - room.Min) * k
				if size.X > B.MaxWidth - 0.05 or size.Z > B.MaxDepth - 0.05 then
					tall = math.min(tall, rest)
				end
			end
			local lim = 1e-2
			check(
				math.abs(rest - tall) < 0.05 and size.X <= B.MaxWidth + lim and size.Z <= B.MaxDepth + lim,
				("габарит %.2f × %.2f × %.2f: не рост крыши или шире места"):format(
					size.X,
					rest,
					size.Z
				)
			)
			local facing = plot.floorOrigin:VectorToObjectSpace(boss:GetPivot().ZVector)
			check(facing.Z < -0.99, "босс смотрит не на площадь (−z)")
			local center = plot.floorOrigin:PointToObjectSpace(cf.Position)
			local bottom = center.Y - size.Y / 2 + Layout.Size.Floor -- от земли
			check(
				math.abs(bottom - (R.Top + R.Pad)) < 0.05,
				("низ босса на высоте %.2f, не на плите"):format(bottom)
			)
			if BossService.RigOf(1).Roof then -- лапы — на плите, а не над ней (D142 п. 12)
				local feet = plot.floorOrigin:PointToObjectSpace(boss:GetPivot().Position).Y + Layout.Size.Floor
				check(math.abs(feet - (R.Top + R.Pad)) < 0.05, ("подошвы на высоте %.2f"):format(feet))
			end
			check(
				center.Z - size.Z / 2 > R.BossFront and center.Z + size.Z / 2 < R.BossBack,
				"босс свешивается со своей площадки"
			)
			local solid = 0
			for _, d in boss:GetDescendants() do
				if d:IsA("BasePart") and d.CanCollide then
					solid += 1
				end
			end
			check(solid == 0, ("у босса на крыше %d твёрдых частей"):format(solid))
			-- D112: любой босс выше любого Легендарного — на 0.5 и больше
			for zone = 1, #GameConfig.Biomes do
				local source = BossService.Preview(zone)
				if source then
					local _, full = source:GetBoundingBox()
					local rig = BossService.RigOf(zone)
					local all = rig.Room
					local height = full.Y * RoofBossRules.Fit(full, all and all.Max - all.Min, rig.Crown, rig.Top)
					check(
						height >= TALL.Legendary + 0.5,
						("босс биома %d на крыше %.1f — ниже %.1f"):format(
							zone,
							height,
							TALL.Legendary + 0.5
						)
					)
				end
			end
		end
		-- тот же босс — показ не пересобирается; выход — убран; крыша пуста — никого
		RoofBossService.Show(A)
		check(plot.model:FindFirstChild(RoofBossService.Name) == holder, "тот же босс пересобран")
		RoofBossService.Hide(A)
		check(plot.model:FindFirstChild(RoofBossService.Name) == nil, "босс не убран при выходе")
		record.roof = nil
		record.bosses.Z1 = nil
		RoofBossService.Show(A)
		task.wait(0.2)
		check(plot.model:FindFirstChild(RoofBossService.Name) == nil, "босс на пустой крыше")
	end
)

test(
	"D101: лестница хранилища под пандусом физическая, пол и стены хранилища",
	function(A, _B, _ctx)
		local plot = plotOf(A)
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Include
		params.FilterDescendantsInstances = { plot.model.Building }
		local st, v = Layout.Plot.Stair, Layout.Plot.Vault
		local function probe(): string?
			for k = 1, st.Steps do
				-- луч сверху над ступенью (под наклонной плитой пандуса) вниз
				local from = plot.floorOrigin * Vector3.new((st.X0 + st.X1) / 2, 0.9 - k, st.Z0 + k - 0.5)
				local hit = workspace:Raycast(from, Vector3.new(0, -30, 0), params)
				local top = hit and plot.floorOrigin:PointToObjectSpace(hit.Position).Y
				if not hit or not hit.Instance.CanCollide or math.abs(top + k) > 0.05 then
					return ("ступень %d: %s"):format(k, if hit then ("%.2f"):format(top) else "нет")
				end
			end
			-- середина комнаты: у пола потолка, на высоте 6 под полом двора; направления — в осях участка
			local room = if X3 then Vector3.new(-60, -6, 141) else Vector3.new(0, -3, 50)
			local floorHit = workspace:Raycast(plot.floorOrigin * room, Vector3.new(0, -30, 0), params)
			local floorTop = floorHit and plot.floorOrigin:PointToObjectSpace(floorHit.Position).Y
			if not floorHit or math.abs(floorTop - v.Floor) > 0.05 then
				return "пол хранилища"
			end
			local wallHit = workspace:Raycast(
				plot.floorOrigin * Vector3.new(room.X, -6, room.Z),
				plot.floorOrigin:VectorToWorldSpace(Vector3.new(40, 0, 0)),
				params
			)
			if not wallHit or not wallHit.Instance.CanCollide then
				return "стена хранилища"
			end
			-- над хранилищем — пол двора (кроме колодца лестницы под пандусом)
			local roofHit = workspace:Raycast(plot.floorOrigin * room, Vector3.new(0, 30, 0), params)
			if not roofHit or not roofHit.Instance.CanCollide then
				return "потолок хранилища"
			end
			return nil
		end
		local reason = probe()
		check(reason == nil, tostring(reason))
	end
)

test("D48: под хранилищем нет воды и песка (Terrain вырезан)", function(A, _B, _ctx)
	local plot = plotOf(A)
	-- комната хранилища: у музея ×3 она −93.3…−27.1 по x, 130.4…152.6 по z; у повёрнутого участка x и z меняются
	local center = plot.floorOrigin * (if X3 then Vector3.new(-60, -11, 141) else Vector3.new(0, -8, 50))
	local half = plot.floorOrigin:VectorToWorldSpace(Vector3.new(24, 4, 6)):Abs()
	local region = Region3.new(center - half, center + half):ExpandToGrid(4)
	local materials, occupancy = workspace.Terrain:ReadVoxels(region, 4)
	local wet = 0
	for x = 1, materials.Size.X do
		for y = 1, materials.Size.Y do
			for z = 1, materials.Size.Z do
				local m = materials[x][y][z]
				if (m == Enum.Material.Water or m == Enum.Material.Sand) and occupancy[x][y][z] > 0 then
					wet += 1
				end
			end
		end
	end
	check(wet == 0, ("в хранилище воды и песка: %d вокселей"):format(wet))
end)

test(
	"D101: защита в музее Б — зоны двора, лазер «Галерея», робот не бьёт через стену, дверь",
	function(A, B)
		DataService.AddCoins(A, 1e9)
		setMuseumLevel(A, 5) -- 5 устройств
		TimeService.SkipTo("Preparation", -5)
		for _, kind in { "Trap", "Laser", "Door", "Robot" } do
			settle()
			DefenseService.Handlers.Action(A, "BuyDefense", kind)
		end
		local museum = DefenseService.Handlers.Museum(A.UserId)
		-- на ковре, на ступени пьедестала, у скамейки, у двери хранилища, в боковом проходе — нельзя; во дворе — можно
		for _, spot in SPOT.Forbidden do
			settle()
			DefenseService.Handlers.Action(A, "Install", "Trap", spot)
			check(
				museum.installed.Trap == nil,
				("ловушку поставили в запретное место %s"):format(tostring(spot))
			)
		end
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Trap)
		check(museum.installed.Trap ~= nil, "ловушка не встала во двор у пьедестала")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Laser", "Gallery")
		check(museum.installed.Laser ~= nil, "лазер «Галерея» не встал")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Robot", SPOT.Robot)
		check(museum.installed.Robot ~= nil, "робот не встал во двор")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		check(museum.installed.Door ~= nil, "дверь не встала")
		TimeService.SkipTo("DoomNight", -5)
		PvpService.Handlers.Reset()
		local origin = plotOf(A).floorOrigin
		-- закрытая дверь выставляет вора и из бокового прохода
		B.Character.PrimaryPart.CFrame = origin * CFrame.new(SPOT.SideHall)
		DefenseService.Handlers.Tick()
		check(
			origin:PointToObjectSpace(B.Character.PrimaryPart.Position).Z < GameConfig.Defense.Door.At.Z,
			"дверь не выставила вора из бокового прохода"
		)
		museum.hacked = true -- дверь взломана: дальше — устройства
		local fb = PvpService.Handlers.Fighter(B)
		-- за стеной от робота (6 ст. — в радиусе): не бьёт
		local wall = Instance.new("Part")
		wall.Name = "__TestWall"
		wall.Anchored = true
		wall.CanCollide = true
		wall.Size = Vector3.new(10, 12, 0.6)
		wall.CFrame = origin * CFrame.new(SPOT.Robot + Vector3.new(0, 5, 3))
		wall.Parent = plotOf(A).model:FindFirstChild("Building")
		B.Character.PrimaryPart.CFrame = origin * CFrame.new(SPOT.Robot + Vector3.new(0, 3, 6))
		museum.installed.Robot.lastAttack = nil
		DefenseService.Handlers.Tick()
		wall:Destroy()
		check(fb.hp == fb.maxHp, "робот ударил вора через стену")
		-- во дворе на виду: бьёт
		B.Character.PrimaryPart.CFrame = origin * CFrame.new(SPOT.Robot + Vector3.new(0, 3, -5))
		museum.installed.Robot.lastAttack = nil
		DefenseService.Handlers.Tick()
		check(
			tookShare(fb, fb.maxHp, GameConfig.Defense.Robot.Damage),
			("робот не ударил вора во дворе или снял не свою долю HP: осталось %.1f"):format(
				fb.hp
			)
		)
		-- лазер «Галерея» поперёк двора за пьедесталом
		local hp = fb.hp
		B.Character.PrimaryPart.CFrame = origin * CFrame.new(0, 3, GameConfig.Defense.Lasers.Gallery.z)
		museum.installed.Robot.broken = true -- только лазер
		DefenseService.Handlers.Tick()
		check(
			tookShare(fb, hp, GameConfig.Defense.Laser.Damage),
			("лазер «Галерея» не ударил вора или снял не свою долю HP: было %.1f, стало %.1f"):format(
				hp,
				fb.hp
			)
		)
		TimeService.ResetClock()
	end
)

test(
	"D55 обучение: новичок при силе 0 — поимка, бой, в руки, постамент, доход; повтор входа и запреты",
	function(A, _B, ctx)
		-- A — новичок: выйти «опытным» и зайти новым профилем
		local userId = A.UserId + 7000
		local S = TestPlayer.new("Тест_ученик")
		S.UserId = userId
		ctx.track(S)
		check(PlayerSession.Join(S, { mock = true }), "ученик не вошёл")
		local t = DataService.Tutorial(S)
		check(
			t and t.step == "Intro" and t.itemId and t.uid,
			"нет записи обучения или существа"
		)
		check(t.itemId == "Z1CanopyJackalope", "учебное существо — не Common босса 1")
		check(S:GetAttribute("Tutorial") == "Intro", "нет атрибута Tutorial")
		local uid, itemId = t.uid, t.itemId
		local p = TutorialService.Handlers.Personal(S)
		check(
			p and p.creature and p.creature:GetAttribute("TutorialOwner") == userId,
			"нет личного существа"
		)
		-- магазин и защита — отказ
		DataService.GetData(S).coins = 1e6
		local price = CatchRules.Price(ThrowRules.ReachZone(0), "Turbo") :: number
		ShopService.Handlers.Action(S, "Buy", "Turbo", price)
		check(stockOf(S, "Turbo") == 0, "ученик купил Ловибум")
		-- поимка: бесплатно, первое попадание — захват
		S:MoveTo(p.creature.Position + Vector3.new(0, 2, -5))
		TutorialService.Handlers.StartCatch(S)
		check(CatchService.IsCatching(S), "учебная поимка не началась")
		check(DataService.Tutorial(S).step == "Catch", "шаг не Catch")
		waitReady(S)
		throw(S, "Boom", false) -- промах бесплатный
		waitReady(S)
		throw(S, "Boom", true)
		check(
			waitUntil(function()
				return DataService.Tutorial(S).step == "Carry"
			end, 25),
			"учебный бой не закончился победой: " .. DataService.Tutorial(S).step
		)
		check(ItemRegistry.GetCarriedBy(S) == uid, "учебное существо не в руках")
		check(next(DataService.Lovibums(S)) == nil, "учебные броски попали в запас")
		-- бросить и в сундук нельзя
		CarryService.Drop(S)
		check(
			ItemRegistry.GetCarriedBy(S) == uid and S:WasNotified("pedestal"),
			"учебное существо бросили"
		)
		-- выход с существом в руках — при входе снова в руках, тот же uid
		S.Parent = nil
		PlayerSession.Leave(S)
		S.Character:Destroy()
		local S2 = TestPlayer.new("Тест_ученик_снова")
		S2.UserId = userId
		ctx.track(S2)
		check(PlayerSession.Join(S2, { mock = true }), "ученик не вошёл снова")
		check(
			DataService.Tutorial(S2).step == "Carry" and DataService.Tutorial(S2).uid == uid,
			"обучение не продолжилось с Carry"
		)
		check(
			ItemRegistry.GetCarriedBy(S2) == uid,
			"после входа существо не в руках (или другое)"
		)
		-- на постамент: в той же записи — предмет и «поставлено»
		local plot = plotOf(S2)
		near(S2, plot.showcases[1])
		MuseumService.Handlers.Display(S2, plot, 1)
		local data = DataService.GetData(S2)
		check(data.items[uid] and data.items[uid].id == itemId, "предмет не записан")
		check(
			data.tutorial.step == "Income" and data.tutorial.placed == true,
			"«поставлено» не записано вместе с предметом"
		)
		-- кража стартового — отказ (TheftLedger.protected)
		check(TutorialRules.IsProtected(data, uid), "стартовое существо без защиты")
		-- первый доход — обучение пройдено
		IncomeService.Handlers.Tick({ S2 })
		check(
			data.tutorial.step == "Done",
			"обучение не завершилось по первому доходу"
		)
		check(S2:GetAttribute("Tutorial") == nil, "атрибут Tutorial остался")
		check(TutorialRules.IsProtected(data, uid), "после обучения защита пропала")
		ShopService.Handlers.Action(S2, "Buy", "Turbo", price)
		check(
			stockOf(S2, "Turbo") == GameConfig.Catch.PerBuy,
			"после обучения магазин не открылся (набор ×3)"
		)
	end
)

test(
	"D55 обучение: выход и вход на каждом шаге, ночь, чужой игрок, занятые руки — существо одно",
	function(_A, B, ctx)
		local TG = GameConfig.Catch.Tutorial
		local S = TestPlayer.new("Тест_ученик_1") -- свежий UserId: профиля ещё нет
		local userId = S.UserId
		local n = 1
		local function enter(player: any): any
			ctx.track(player)
			check(PlayerSession.Join(player, { mock = true }), player.Name .. " не вошёл")
			return player
		end
		local function rejoin(old: any): any
			leave(old)
			n += 1
			local again = TestPlayer.new("Тест_ученик_" .. n)
			again.UserId = userId
			return enter(again)
		end
		local function step(player: any): string
			return (DataService.Tutorial(player) :: any).step
		end
		-- учебных существ (ItemId) и псов ученика в мире
		local function personalCount(): (number, number)
			local creatures, dogs = 0, 0
			for _, d in workspace:GetDescendants() do
				if d:GetAttribute("TutorialOwner") == userId then
					if d:GetAttribute("ItemId") ~= nil then
						creatures += 1
					elseif d:IsA("Model") then
						dogs += 1
					end
				end
			end
			return creatures, dogs
		end
		local function toCreature(player: any)
			local p = TutorialService.Handlers.Personal(player)
			check(p and p.creature, player.Name .. ": нет учебного существа")
			player:MoveTo(p.creature.Position + Vector3.new(0, 2, -5))
		end
		local function catchIt(player: any)
			toCreature(player)
			TutorialService.Handlers.StartCatch(player)
			check(CatchService.IsCatching(player), player.Name .. ": учебная поимка не началась")
			waitReady(player)
			throw(player, "Boom", true)
		end

		-- Intro: выбор существа не меняется, существо одно
		enter(S)
		local t = DataService.Tutorial(S) :: any
		local uid, itemId = t.uid, t.itemId
		check(t.step == "Intro" and uid and itemId, "нет записи обучения")
		S = rejoin(S)
		t = DataService.Tutorial(S) :: any
		check(
			t.step == "Intro" and t.uid == uid and t.itemId == itemId,
			"вход на Intro сменил шаг или существо"
		)
		check(
			personalCount() == 1,
			"учебных существ после входа на Intro: " .. personalCount()
		)

		-- Catch, посреди поимки: чужой не мешает, Судная ночь не прерывает; выход — снова поимка, ничего не выдано
		toCreature(S)
		B:MoveTo(S.Character.PrimaryPart.Position + Vector3.new(3, 0, 0))
		TutorialService.Handlers.Prompt(S, B) -- чужой нажал «Поймать» у учебного существа S
		check(
			not CatchService.IsCatching(B) and not CatchService.IsCatching(S),
			"чужое нажатие начало учебную поимку"
		)
		TutorialService.Handlers.StartCatch(S)
		check(CatchService.IsCatching(S), "учебная поимка не началась")
		local session = (CatchService.Handlers.Active(S) :: any).session
		local throwsBefore = session.throws
		CatchService.Handlers.Action(B, "Leave") -- чужие запросы поимки — только к своей (у B её нет)
		TutorialService.Handlers.Prompt(S, B)
		check(
			CatchService.Handlers.Active(S) and session.throws == throwsBefore,
			"чужой изменил учебную поимку"
		)
		TimeService.SkipTo("DoomNight", -2)
		check(TimeService.Current().phase == "DoomNight", "Судная ночь не наступила")
		check(CatchService.IsCatching(S), "ночь или чужой прервали учебную поимку")
		TimeService.ResetClock()
		waitReady(S)
		throw(S, "Boom", false) -- промах: бесплатный
		local catching = S
		S = rejoin(S)
		check(
			CatchService.Handlers.Active(catching) == nil,
			"поимка ушедшего не закончилась"
		)
		check(step(S) == "Catch", "вход посреди поимки: шаг " .. step(S))
		check(ItemRegistry.Get(uid) == nil, "за прерванную поимку выдано существо")
		check(
			personalCount() == 1,
			"учебных существ после входа посреди поимки: " .. personalCount()
		)

		-- Battle, посреди боя: выход — снова поимка, старый бой ничего не выдаёт
		catchIt(S)
		check(
			waitUntil(function()
				local p = TutorialService.Handlers.Personal(S)
				return p ~= nil and p.dog ~= nil and p.fighting
			end, 20),
			"учебный бой не начался"
		)
		task.wait(TG.FightStep * 2)
		local fighting = S
		S = rejoin(S)
		check(step(S) == "Catch", "вход посреди боя: шаг " .. step(S))
		task.wait(TG.FightStep * 2) -- старый бой замечает уход
		check(
			TutorialService.Handlers.Personal(fighting) == nil,
			"учебные объекты ушедшего остались"
		)
		check(
			ItemRegistry.Get(uid) == nil and DataService.GetData(S).items[uid] == nil,
			"прерванный бой выдал существо"
		)
		local creatures, dogs = personalCount()
		check(
			creatures == 1 and dogs == 0,
			("после входа посреди боя: существ %d, псов %d"):format(creatures, dogs)
		)

		-- занятые руки: поимка — отказ; подобранное за время боя при выдаче — на земле, не пропало
		toCreature(S)
		local other = carry(ctx, S)
		TutorialService.Handlers.StartCatch(S)
		check(
			not CatchService.IsCatching(S) and S:WasNotified("hands are full"),
			"учебная поимка с занятыми руками"
		)
		CarryService.Drop(S)
		check(ItemRegistry.GetCarriedBy(S) == nil, "чужой предмет не бросился")
		catchIt(S)
		check(
			waitUntil(function()
				return step(S) == "Battle"
			end, 10),
			"бой не начался: " .. step(S)
		)
		task.wait(1.1) -- лимит подбора
		CarryService.Handlers.Pickup(S, other)
		check(ItemRegistry.GetCarriedBy(S) == other, "в бою не поднял предмет")
		check(
			waitUntil(function()
				return step(S) == "Carry"
			end, 25),
			"учебный бой не закончился победой: " .. step(S)
		)
		check(ItemRegistry.GetCarriedBy(S) == uid, "учебное существо не в руках")
		local otherEntry = ItemRegistry.Get(other)
		check(
			otherEntry and otherEntry.state == "OnMap",
			"подобранное в бою пропало при выдаче существа"
		)

		-- Carry в Судную ночь в коридоре: существо при нём, не переносят; чужой не поднимет
		local at = S.Character.PrimaryPart.Position
		check(MapLayout.InDangerZone(at), "место обучения не в коридоре")
		NightService.Handlers.Apply(CLOCK.Doom, CLOCK.Day, { S })
		check(ItemRegistry.GetCarriedBy(S) == uid, "ночь отняла учебное существо")
		check(NightService.Handlers.Sweep({ S }) == 0, "ученика ночью вывели из коридора")
		check((S.Character.PrimaryPart.Position - at).Magnitude < 0.01, "ученика ночью перенесли")
		NightService.Handlers.Apply(TimeService.Current(), nil, {})
		CarryService.Handlers.Pickup(B, uid)
		check(
			ItemRegistry.GetCarriedBy(S) == uid,
			"чужой забрал учебное существо из рук"
		)

		-- гибель с существом в руках: на землю не падает (не подобрать чужим), после возрождения — снова в руках тот же uid
		local humanoid = S.Character:FindFirstChildOfClass("Humanoid") :: Humanoid
		humanoid.Health = 0
		CarryService.Drop(S) -- как при Died (CarryService.watchCharacter)
		check(S:WasNotified("after you respawn"), "нет сообщения о возврате существа")
		task.wait() -- отложенная потеря
		check(
			ItemRegistry.GetCarriedBy(S) == nil and ItemRegistry.Get(uid) == nil,
			"у погибшего существо в руках или на земле"
		)
		humanoid:Destroy() -- «возродился»: погибший Humanoid не оживает — новый, как у нового персонажа
		local fresh = Instance.new("Humanoid")
		fresh.RequiresNeck = false
		fresh.Parent = S.Character
		check(
			waitUntil(function()
				return ItemRegistry.GetCarriedBy(S) == uid
			end, 3),
			"после возрождения существо не в руках"
		)
		check(
			DataService.GetData(S).items[uid] == nil,
			"существо попало в профиль до постамента"
		)

		-- выход с существом в руках — снова в руках, тот же uid, второго нет
		S = rejoin(S)
		check(step(S) == "Carry" and ItemRegistry.GetCarriedBy(S) == uid, "вход на Carry: не в руках")
		check(
			personalCount() == 0,
			"учебное существо на месте обучения осталось при Carry"
		)

		-- постамент в Судную ночь (экспонаты заперты): стартовое ставится
		local plot = plotOf(S)
		near(S, plot.showcases[1])
		TimeService.SkipTo("DoomNight", -5)
		check(GameTime.ExhibitLock(GameTime.Now()), "экспонаты не заперты")
		MuseumService.Handlers.Display(S, plot, 1)
		local data = DataService.GetData(S)
		check(
			data.items[uid] and data.tutorial.step == "Income" and data.tutorial.placed,
			"в Судную ночь не поставилось"
		)
		-- до первого дохода стартовое не снять в инвентарь (днём, когда экспонаты не заперты)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		settle()
		InventoryService.Handlers.StoreDisplayed(S, plot, 1)
		check(
			ItemRegistry.Get(uid).state == "Displayed" and S:WasNotified("first coins"),
			"стартовое сняли до дохода"
		)
		TimeService.ResetClock()

		-- Income: выход до первого дохода — экспонат на месте, в руки второй раз не выдаётся
		S = rejoin(S)
		data = DataService.GetData(S)
		local entry = ItemRegistry.Get(uid)
		check(step(S) == "Income" and data.items[uid], "вход на Income: шаг " .. step(S))
		check(
			entry and entry.state == "Displayed" and entry.owner == userId,
			"после входа экспонат не на витрине"
		)
		check(
			ItemRegistry.GetCarriedBy(S) == nil,
			"после входа на Income существо снова в руках (дубль)"
		)
		IncomeService.Handlers.Tick({ S })
		check(step(S) == "Done", "первый доход не завершил обучение")

		-- Done: ничего не появляется, в профиле — один предмет
		S = rejoin(S)
		data = DataService.GetData(S)
		local count = 0
		for _ in data.items do
			count += 1
		end
		check(
			step(S) == "Done" and S:GetAttribute("Tutorial") == nil,
			"вход после Done: обучение снова"
		)
		check(
			TutorialService.Handlers.Personal(S) == nil and personalCount() == 0,
			"после Done — учебные объекты"
		)
		check(
			count == 1 and data.items[uid] and ItemRegistry.Get(uid).state == "Displayed",
			"предметов в профиле: " .. count
		)
		check(TutorialRules.IsProtected(data, uid), "у стартового нет защиты")
	end
)

-- D56: защита привязана к уровню музея ───────────────────────────────────────────────────────────────────────

-- Последнее состояние защиты, отправленное игроку (DefenseChanged).
local function lastDefense(player: any): any
	local payload = nil
	for _, event in player.Sent do
		if event.name == "DefenseChanged" then
			payload = event.args[1]
		end
	end
	return payload
end

test(
	"D56 защита: устройство привязано к уровню музея при покупке — на другом уровне не ставится и не пропадает",
	function(A)
		local cfg = GameConfig.Defense
		local data = DataService.GetData(A)
		local museum = DefenseService.Handlers.Museum(A.UserId)
		local spot = SPOT.Trap
		DataService.AddCoins(A, 1e9)
		TimeService.SkipTo("Preparation", -5)
		-- музей уровня 1: ловушка по цене уровня 1, запас записан за уровнем 1
		local before = data.coins
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
		local defense = DataService.Defense(A)
		check(
			defense.owned.Trap.L1 == 1,
			"покупка на уровне 1 не записана за уровнем 1"
		)
		check(data.coins == before - DefenseRules.Price(cfg, "Trap", 1), "цена — не уровня 1")
		-- вторая такая же не продаётся: она в запасе; монеты целы
		A:ClearSent()
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
		check(
			defense.owned.Trap.L1 == 1
				and data.coins == before - DefenseRules.Price(cfg, "Trap", 1)
				and A:WasNotified("You already have this device"),
			"продана вторая ловушка, хотя первая в запасе"
		)
		DefenseRules.Add(defense.owned, "Trap", 1, 1) -- две бывают только у прежних профилей
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", spot)
		check(
			museum.installed.Trap ~= nil and defense.owned.Trap.L1 == 1,
			"до повышения ловушка не встала"
		)
		check(
			defense.installed.Trap.level == 1,
			"у установленной не записан уровень покупки"
		)
		settle()
		DefenseService.Handlers.Action(A, "Remove", "Trap")
		check(
			museum.installed.Trap == nil and defense.owned.Trap.L1 == 2,
			"снятая не вернулась в запас уровня 1"
		)
		-- музей стал уровня 2 мимо покупки (она бы продала старые, D126 п. 7): старые не ставятся
		setMuseumLevel(A, 2)
		A:ClearSent()
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", spot)
		check(museum.installed.Trap == nil, "ловушка уровня 1 встала на музей уровня 2")
		check(
			A:WasNotified("Defense.WrongLevel"),
			"нет причины отказа про другой уровень"
		)
		defense = DataService.Defense(A)
		check(
			defense.owned.Trap.L1 == 2 and defense.owned.Trap.L2 == nil,
			"старые устройства изменились"
		)
		DefenseService.Sync(A)
		local sent = lastDefense(A)
		check(sent and sent.level == 2 and sent.max == 2, "окну не пришёл уровень 2")
		check(sent.owned.Trap == nil, "окно считает ловушки уровня 1 годными")
		-- покупка на уровне 2: цена уровня 2, запас уровня 2; ставится
		before = data.coins
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
		check(data.coins == before - DefenseRules.Price(cfg, "Trap", 2), "цена — не уровня 2")
		check(
			defense.owned.Trap.L2 == 1 and defense.owned.Trap.L1 == 2,
			"покупка на уровне 2 смешалась с уровнем 1"
		)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", spot)
		check(
			museum.installed.Trap ~= nil and defense.installed.Trap.level == 2,
			"ловушка уровня 2 не встала"
		)
		check(
			defense.owned.Trap.L2 == nil and defense.owned.Trap.L1 == 2,
			"списано не из запаса уровня 2"
		)
		-- прежние ограничения действуют: каждого вида одно, не больше min(уровень, 5)
		before = data.coins
		A:ClearSent()
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
		check(
			defense.owned.Trap.L2 == nil and data.coins == before and A:WasNotified("You already have this device"),
			"продана вторая ловушка, хотя первая стоит"
		)
		for _, kind in { "Trap", "Laser", "Door" } do -- столько сразу бывает только у прежних профилей: место занимает и запас
			DefenseRules.Add(defense.owned, kind, 2, 1)
		end
		A:ClearSent()
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.TrapRight)
		check(
			A:WasNotified("You already have this device") and defense.owned.Trap.L2 == 1,
			"вторая ловушка встала"
		)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Laser", "Entrance")
		check(museum.installed.Laser ~= nil, "второе устройство на уровне 2 не встало")
		A:ClearSent()
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		check(
			museum.installed.Door == nil and A:WasNotified("Defense.NoRoom"),
			"третье устройство на уровне 2 встало"
		)
		-- вышел до ночи: каждое возвращается в запас своего уровня покупки, даже если уровень музея уже другой
		data.museumLevel = 3
		DefenseService.OnPlayerLeaving(A)
		defense = DataService.Defense(A)
		check(
			defense.owned.Trap.L2 == 2 and defense.owned.Laser.L2 == 1,
			"вернулось не в запас уровня покупки"
		)
		check(
			defense.owned.Trap.L1 == 2 and defense.owned.Trap.L3 == nil,
			"возврат задел другие уровни"
		)
		check(next(defense.installed) == nil, "запись об установке осталась")
	end
)

test(
	"D56 защита: после Судной ночи установленное исчезает, запас прежних уровней остаётся",
	function(A)
		DataService.AddCoins(A, 1e9)
		TimeService.SkipTo("Preparation", -5)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap") -- уровень 1
		setMuseumLevel(A, 2)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Trap") -- уровень 2: ловушка уровня 1 не мешает
		DefenseRules.Add(DataService.Defense(A).owned, "Trap", 2, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Trap", SPOT.Trap)
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Trap ~= nil, "ловушка уровня 2 не встала")
		TimeService.SkipTo("DoomNight", -2)
		DefenseService.Handlers.EndNight()
		local defense = DataService.Defense(A)
		check(
			next(museum.installed) == nil and next(defense.installed) == nil,
			"после ночи защита осталась"
		)
		check(defense.owned.Trap.L2 == 1, "после ночи запас уровня 2 — не 1")
		check(defense.owned.Trap.L1 == 1, "после ночи пропало устройство уровня 1")
	end
)

-- D56: покупка уровней музея 2–10 ────────────────────────────────────────────────────────────────────────────
do
	local MuseumRules = require(ReplicatedStorage.Shared.MuseumRules)
	local MuseumUpgradeService = require(Server.Services.MuseumUpgradeService)
	local prices = GameConfig.Progression.Museum.Prices
	local Upgrade = MuseumUpgradeService.Handlers.Upgrade

	-- Последний ответ сервера на «Улучшить музей» (MuseumUpgradeResult).
	local function lastUpgrade(player: any): any
		local payload = nil
		for _, event in player.Sent do
			if event.name == "MuseumUpgradeResult" then
				payload = event.args[1]
			end
		end
		return payload
	end

	-- Открытых мест и стоящих постаментов на участке.
	local function places(plot: PlotService.Plot): (number, number)
		local open, standing = 0, 0
		for _, showcase in plot.showcases do
			if showcase.Parent then
				standing += 1
			end
			if showcase:GetAttribute("Open") then
				open += 1
			end
		end
		return open, standing
	end

	local function money(n: number): string
		return "$" .. NumberFormat.Short(n)
	end

	test(
		"D56 музей: уровни 1 → 10 по одному — цена списана ровно, места открыты, здание одно; на 10 покупки нет",
		function(A, B, ctx)
			local data = DataService.GetData(A)
			local plot = plotOf(A)
			local total = 0
			for _, price in prices do
				total += price
			end
			DataService.AddCoins(A, total + 12345)
			check(
				data.museumLevel == 1 and A:GetAttribute("MuseumLevel") == 1,
				"новый игрок не на уровне 1"
			)
			for level = 1, 9 do
				local before = data.coins
				local openBefore = places(plot)
				A:ClearSent()
				Upgrade(A, level + 1)
				local open, standing = places(plot)
				check(data.museumLevel == level + 1, ("уровень %d не куплен"):format(level + 1))
				check(
					before - data.coins == prices[level],
					("ур. %d: списано %s, цена %s"):format(level + 1, before - data.coins, prices[level])
				)
				check(
					open == GameConfig.Progression.Museum.Slots[level + 1],
					("ур. %d: открыто %d мест"):format(level + 1, open)
				)
				check(open > openBefore, ("ур. %d: мест не прибавилось"):format(level + 1))
				check(
					standing == math.min(open + 2, 20),
					("ур. %d: постаментов стоит %d"):format(level + 1, standing)
				)
				check(
					MuseumService.SlotCount(A) == open,
					("ур. %d: сервер считает другое число мест"):format(level + 1)
				)
				check(
					A:GetAttribute("MuseumSlots") == open and A:GetAttribute("MuseumLevel") == level + 1,
					("ур. %d: атрибуты игрока не обновлены"):format(level + 1)
				)
				check(
					A:GetAttribute("Coins") == data.coins,
					("ур. %d: атрибут монет отстал"):format(level + 1)
				)
				check(
					plot.level == level + 1 and plot.model:GetAttribute("MuseumLevel") == level + 1,
					("ур. %d: участок не перестроен"):format(level + 1)
				)
				local buildings = 0
				for _, child in plot.model:GetChildren() do
					if child.Name == "Building" then
						buildings += 1
					end
				end
				check(buildings == 1, ("ур. %d: зданий %d"):format(level + 1, buildings))
				local sent = lastUpgrade(A)
				check(
					sent
						and sent.ok == true
						and sent.level == level + 1
						and sent.slots == open
						and sent.coins == data.coins,
					("ур. %d: ответ окну не совпал с профилем"):format(level + 1)
				)
				check(A:WasNotified("Upgrade.Done"), ("ур. %d: нет уведомления"):format(level + 1))
				ctx.note(
					("ур. %d → %d: −%s, мест %d → %d, постаментов стоит %d"):format(
						level,
						level + 1,
						money(prices[level]),
						openBefore,
						open,
						standing
					)
				)
			end
			check(
				data.coins == 12345,
				"после всех покупок остаток не 12345: " .. tostring(data.coins)
			)
			ctx.note(
				("всего списано %s, остаток $12 345 — до монеты"):format(money(total))
			)
			-- чужой музей не затронут
			check(DataService.GetData(B).museumLevel == 1 and plotOf(B).level == 1, "музей B изменился")
			-- максимум: покупки нет, монеты на месте
			for _, requested in { 11, 10, 2 } do
				A:ClearSent()
				Upgrade(A, requested)
				local sent = lastUpgrade(A)
				check(data.museumLevel == 10 and data.coins == 12345, "на уровне 10 что-то списано")
				check(
					sent and sent.ok == false and sent.code == MuseumRules.Codes.Max,
					"на уровне 10 нет отказа «Max»"
				)
			end
			check(
				A:WasNotified("already max level"),
				"нет сообщения о максимальном уровне"
			)
			ctx.note(
				"уровень 10: запросы 11, 10 и 2 — отказ «максимальный уровень», монеты не тронуты"
			)
		end
	)

	test(
		"D56 музей: не хватает монет — ничего не меняется; ровно цена — покупается; в обучении — закрыто",
		function(A)
			local data = DataService.GetData(A)
			local plot = plotOf(A)
			local building = plot.model:FindFirstChild("Building")
			check(data.coins == 0, "у нового игрока есть монеты")
			for _, coins in { 0, 1, prices[1] - 1 } do
				DataService.AddCoins(A, coins - data.coins)
				A:ClearSent()
				Upgrade(A, 2)
				local sent = lastUpgrade(A)
				check(
					data.museumLevel == 1 and data.coins == coins,
					("с %d монетами что-то изменилось"):format(coins)
				)
				check(
					sent and sent.ok == false and sent.code == MuseumRules.Codes.Coins,
					"нет отказа «Coins»"
				)
				check(sent.level == 1 and sent.coins == coins, "ответ окну — не из профиля")
				check(A:WasNotified("Upgrade.NeedCoins"), "нет сообщения о нехватке монет")
				check(
					plot.model:FindFirstChild("Building") == building,
					"здание перестроилось без покупки"
				)
			end
			DataService.AddCoins(A, 1) -- ровно цена
			Upgrade(A, 2)
			check(
				data.museumLevel == 2 and data.coins == 0,
				"ровно цена: уровень 2 не куплен или монеты не списаны"
			)
			-- обучение: закрыто, как «Защита» и «Магазин»
			DataService.AddCoins(A, prices[2])
			A:SetAttribute("Tutorial", "Catch")
			A:ClearSent()
			Upgrade(A, 3)
			local sent = lastUpgrade(A)
			check(data.museumLevel == 2 and data.coins == prices[2], "в обучении уровень куплен")
			check(
				sent and sent.code == MuseumRules.Codes.Tutorial and A:WasNotified("after the tutorial"),
				"нет отказа обучения"
			)
			A:SetAttribute("Tutorial", nil)
			Upgrade(A, 3)
			check(
				data.museumLevel == 3 and data.coins == 0,
				"после обучения уровень 3 не куплен"
			)
		end
	)

	test(
		"D56 музей: повторные, одновременные и поддельные запросы — одно списание; лимит запросов",
		function(A, B)
			local data = DataService.GetData(A)
			DataService.AddCoins(A, 1e9)
			local start = data.coins
			-- двойное нажатие: два запроса уровня 2 в одном кадре
			Upgrade(A, 2)
			Upgrade(A, 2)
			check(
				data.museumLevel == 2 and start - data.coins == prices[1],
				"двойное нажатие списало дважды или купило два уровня"
			)
			A:ClearSent()
			Upgrade(A, 2)
			local sent = lastUpgrade(A)
			check(
				sent and sent.ok == false and sent.code == MuseumRules.Codes.Stale and sent.level == 2,
				"повтор не отклонён как устаревший"
			)
			check(
				#A:Notices() == 0,
				"на повторное нажатие игроку пришло лишнее уведомление"
			)
			-- три запроса уровня 3 одновременно (разные потоки, один кадр)
			for _ = 1, 3 do
				task.spawn(Upgrade, A, 3)
			end
			check(
				data.museumLevel == 3 and start - data.coins == prices[1] + prices[2],
				"одновременные запросы: уровень " .. tostring(data.museumLevel)
			)
			-- подделки: через уровень, текущий, ниже, дробь, строка, NaN, таблица, огромное, отрицательное, ничего
			local before = data.coins
			for _, forged in { 5, 3, 1, 3.5, "4", 0 / 0, {}, 1e9, -1, math.huge, true } do
				Upgrade(A, forged)
			end
			Upgrade(A, nil)
			check(
				data.museumLevel == 3 and data.coins == before,
				"поддельный запрос изменил уровень или монеты"
			)
			-- клиент не задаёт цену и монеты: лишние аргументы не читаются, цена — из конфига
			local withExtra: any = Upgrade
			withExtra(A, 4, 0, 1e15)
			check(
				data.museumLevel == 4 and before - data.coins == prices[3],
				"цена взята не из конфига"
			)
			-- запрос игрока B меняет только музей B (чужой музей запросом не указать)
			local dataB = DataService.GetData(B)
			Upgrade(B, 2)
			check(
				dataB.museumLevel == 1 and data.museumLevel == 4,
				"запрос B без монет что-то изменил"
			)
			DataService.AddCoins(B, prices[1])
			Upgrade(B, 2)
			check(
				dataB.museumLevel == 2 and dataB.coins == 0 and data.museumLevel == 4,
				"покупка B задела A"
			)
			-- лимит запросов (вход RemoteEvent): 10 запросов подряд — проходят не больше лимита в секунду
			task.wait(1.1) -- полное «ведро» лимита
			before = data.coins
			local level = data.museumLevel
			for _ = 1, 10 do
				MuseumUpgradeService.Handlers.Request(A, data.museumLevel + 1)
			end
			local bought = data.museumLevel - level
			check(
				bought == GameConfig.RateLimits.MuseumUpgrade,
				("лимит запросов: куплено %d уровней за кадр"):format(bought)
			)
			check(
				before - data.coins == prices[4] + prices[5],
				"лимит запросов: списано не за два уровня"
			)
		end
	)

	test(
		"D56 музей: в подготовку, Судную ночь и 10 с после неё покупки нет (сервер); днём и обычной ночью — есть",
		function(A, _B, ctx)
			local data = DataService.GetData(A)
			local time = GameConfig.Time
			DataService.AddCoins(A, 1e9)
			local function locked(label: string, word: string)
				local before = data.coins
				local level = data.museumLevel
				A:ClearSent()
				Upgrade(A, level + 1)
				local sent = lastUpgrade(A)
				check(data.museumLevel == level and data.coins == before, label .. ": уровень куплен")
				check(
					sent and sent.ok == false and sent.code == MuseumRules.Codes.Locked,
					label .. ": нет отказа «Locked»"
				)
				check(A:WasNotified(word), label .. ": нет причины для игрока")
				ctx.note(("%s (%s) — отказ: «%s»"):format(label, GameTime.Current().phase, sent.message))
			end
			local function open(label: string)
				local before = data.coins
				local level = data.museumLevel
				Upgrade(A, level + 1)
				check(
					data.museumLevel == level + 1 and before - data.coins == prices[level],
					label .. ": уровень не куплен"
				)
				ctx.note(
					("%s (%s) — куплен уровень %d"):format(label, GameTime.Current().phase, level + 1)
				)
			end
			TimeService.SkipTo("Preparation", 1)
			check(GameTime.Current().phase == "Day", "за секунду до подготовки — не день")
			open("за 1 с до подготовки")
			TimeService.SkipTo("Preparation", -1)
			locked("1-я секунда подготовки", "Prep Time")
			TimeService.SkipTo("Preparation", -(time.PreparationLength - 1))
			locked("последняя секунда подготовки", "Prep Time")
			TimeService.SkipTo("DoomNight", -1)
			locked("1-я секунда Судной ночи", "Raid Night")
			TimeService.SkipTo("DoomNight", -(time.DoomNightLength - 1))
			locked("последняя секунда Судной ночи", "Raid Night")
			TimeService.SkipTo("Day", -1)
			check(
				GameTime.Current().phase == "Day" and GameTime.DeliveryWindowEnd(GameTime.Now()),
				"не окно 10 с после ночи"
			)
			locked("1-я секунда после Судной ночи", "just ended")
			TimeService.SkipTo("DoomNight", -1)
			TimeService.SkipTo("Day", -(time.DeliveryGrace - 1))
			locked("9-я секунда после Судной ночи", "just ended")
			TimeService.SkipTo("DoomNight", -1)
			TimeService.SkipTo("Day", -(time.DeliveryGrace + 1))
			open("11-я секунда после Судной ночи")
			TimeService.SkipTo("Night", -5)
			check(GameTime.Current().phase == "Night", "не обычная ночь")
			open("обычная ночь")
			check(data.museumLevel == 4, "итог: уровень " .. tostring(data.museumLevel))
			TimeService.SkipTo("Day", -5)
		end
	)

	test(
		"D56 музей: уровень, монеты, экспонаты и доход переживают выход и вход — без потерь и дублей",
		function(A, _B, ctx)
			local plot = plotOf(A)
			local a1 = displayOwn(ctx, A, 1)
			local a6 = displayOwn(ctx, A, 6)
			local stored = toInventory(ctx, A)
			local data = DataService.GetData(A)
			local income = IncomeService.TotalFor(A.UserId)
			local power = GymService.MuseumPower(A)
			check(
				income == 2 * IncomeService.Of(TEST_ITEM),
				"доход двух экспонатов до улучшения"
			)
			DataService.AddCoins(A, prices[1] + prices[2] + prices[3] + prices[4] + 500 - data.coins)
			for level = 1, 4 do
				Upgrade(A, level + 1)
				-- после каждой покупки: те же предметы на тех же местах, доход и бонус силы те же
				local e1, e6, es = ItemRegistry.Get(a1), ItemRegistry.Get(a6), ItemRegistry.Get(stored)
				check(
					e1 and e1.state == "Displayed" and e1.slot == 1,
					("ур. %d: экспонат места 1 сдвинулся"):format(level + 1)
				)
				check(
					e6 and e6.state == "Displayed" and e6.slot == 6,
					("ур. %d: экспонат места 6 сдвинулся"):format(level + 1)
				)
				check(
					es and es.state == "Stored",
					("ур. %d: предмет инвентаря изменился"):format(level + 1)
				)
				check(
					countUid(a1) == 1 and countUid(a6) == 1 and countUid(stored) == 0,
					("ур. %d: дубль или потеря"):format(level + 1)
				)
				check(
					#plot.exhibits:GetChildren() == 2,
					("ур. %d: экспонатов на участке не 2"):format(level + 1)
				)
				check(
					IncomeService.TotalFor(A.UserId) == income,
					("ур. %d: доход изменился"):format(level + 1)
				)
				check(
					GymService.MuseumPower(A) == power,
					("ур. %d: бонус силы изменился"):format(level + 1)
				)
				check(
					DataService.CountItems(A) == 3,
					("ур. %d: предметов в профиле не 3"):format(level + 1)
				)
				check(
					plot.showcases[1]:GetAttribute("Occupied") and plot.showcases[6]:GetAttribute("Occupied"),
					("ур. %d: места 1 и 6 не заняты"):format(level + 1)
				)
			end
			check(
				data.museumLevel == 5 and data.coins == 500,
				"после четырёх покупок: уровень или остаток"
			)
			-- доход начисляется как прежде
			IncomeService.Handlers.Tick({ A })
			check(
				data.coins == 500 + income,
				"такт дохода после улучшения начислил не доход экспонатов"
			)
			-- новое место 9 (галерея) открыто: выставляется, доход вырос ровно на один экспонат
			near(A, plot.showcases[9])
			local a9 = carry(ctx, A)
			MuseumService.Handlers.Display(A, plot, 9)
			check(
				ItemRegistry.Get(a9).state == "Displayed" and ItemRegistry.Get(a9).slot == 9,
				"на новое место 9 не выставилось"
			)
			check(
				IncomeService.TotalFor(A.UserId) == 3 * IncomeService.Of(TEST_ITEM),
				"доход с новым местом"
			)
			local coins, userId = data.coins, A.UserId
			ctx.note(
				("до выхода: уровень 5, монеты %d, экспонаты на местах 1, 6, 9, в инвентаре 1, доход %d/с"):format(
					coins,
					3 * IncomeService.Of(TEST_ITEM)
				)
			)
			leave(A)
			local again = TestPlayer.new("Тест_A_снова")
			again.UserId = userId
			ctx.track(again)
			check(join(again), "повторный вход не удался")
			local saved = DataService.GetData(again)
			local plotAgain = plotOf(again)
			local open = places(plotAgain)
			check(
				saved.museumLevel == 5 and saved.coins == coins,
				"уровень или монеты не сохранились"
			)
			check(
				plotAgain.level == 5 and open == 10,
				"после входа музей не уровня 5 (10 мест)"
			)
			check(
				again:GetAttribute("MuseumLevel") == 5 and again:GetAttribute("MuseumSlots") == 10,
				"атрибуты после входа"
			)
			for uid, slot in { [a1] = 1, [a6] = 6, [a9] = 9 } do
				local entry = ItemRegistry.Get(uid)
				check(
					entry and entry.state == "Displayed" and entry.slot == slot,
					("после входа экспонат не на месте %d"):format(slot)
				)
				check(
					countUid(uid) == 1,
					("после входа дубль экспоната места %d"):format(slot)
				)
			end
			check(
				ItemRegistry.Get(stored) and ItemRegistry.Get(stored).state == "Stored",
				"после входа предмет инвентаря пропал"
			)
			check(
				DataService.CountItems(again) == 4,
				"после входа предметов в профиле не 4"
			)
			check(
				#plotAgain.exhibits:GetChildren() == 3,
				"после входа экспонатов на участке не 3"
			)
			check(
				IncomeService.TotalFor(again.UserId) == 3 * IncomeService.Of(TEST_ITEM),
				"после входа доход другой"
			)
			ctx.note(
				("после входа: уровень %d, монеты %d, мест %d, экспонаты на местах 1, 6, 9, доход %d/с"):format(
					saved.museumLevel,
					saved.coins,
					open,
					IncomeService.TotalFor(again.UserId)
				)
			)
			-- следующий уровень покупается по своей цене и после входа
			DataService.AddCoins(again, prices[5])
			Upgrade(again, 6)
			check(
				saved.museumLevel == 6 and saved.coins == coins,
				"после входа уровень 6 не куплен по своей цене"
			)
		end
	)

	test(
		"D126 защита: покупка уровня днём — старые устройства проданы по полной цене, новая ставится",
		function(A, _B, ctx)
			local cfg = GameConfig.Defense
			local data = DataService.GetData(A)
			local museum = DefenseService.Handlers.Museum(A.UserId)
			local spot = SPOT.Trap
			DataService.AddCoins(A, 1e9)
			-- подготовка на музее уровня 1: две ловушки, одна стоит
			TimeService.SkipTo("Preparation", -5)
			settle()
			DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
			DefenseRules.Add(DataService.Defense(A).owned, "Trap", 1, 1)
			settle()
			DefenseService.Handlers.Action(A, "Install", "Trap", spot)
			check(
				museum.installed.Trap ~= nil,
				"до повышения ловушка уровня 1 не встала"
			)
			-- пока защита стоит (подготовка и ночь), уровень купить нельзя
			Upgrade(A, 2)
			check(data.museumLevel == 1, "уровень куплен в подготовку")
			TimeService.SkipTo("DoomNight", -2)
			Upgrade(A, 2)
			check(data.museumLevel == 1, "уровень куплен в Судную ночь")
			DefenseService.Handlers.EndNight()
			local defense = DataService.Defense(A)
			check(
				next(museum.installed) == nil and defense.owned.Trap.L1 == 1,
				"после ночи: установленная не исчезла или запас не 1"
			)
			-- днём после ночи: покупка уровня 2
			TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
			A:ClearSent()
			local before = data.coins
			Upgrade(A, 2)
			check(data.museumLevel == 2, "днём уровень 2 не куплен")
			defense = DataService.Defense(A)
			local refund = DefenseRules.Price(cfg, "Trap", 1)
			check(
				defense.owned.Trap.L1 == nil and data.coins == before - prices[1] + refund,
				"старое устройство не продано по полной цене"
			)
			check(
				A:WasNotified(Loc.Msg("Defense.OldSold", NumberFormat.Short(refund))),
				"о деньгах за старую защиту не сказано"
			)
			check(A:GetAttribute("Coins") == data.coins, "монеты на экране — не из профиля")
			local sent = lastDefense(A)
			check(
				sent and sent.level == 2 and sent.max == 2,
				"окну «Защита» не пришёл уровень 2"
			)
			check(sent.owned.Trap == nil, "окно показывает проданную ловушку")
			-- следующая подготовка на музее уровня 2
			TimeService.SkipTo("Preparation", -5)
			A:ClearSent()
			settle()
			DefenseService.Handlers.Action(A, "Install", "Trap", spot)
			check(
				museum.installed.Trap == nil and A:WasNotified("Buy this device first"),
				"проданная ловушка встала"
			)
			before = data.coins
			settle()
			DefenseService.Handlers.Action(A, "BuyDefense", "Trap")
			check(
				before - data.coins == DefenseRules.Price(cfg, "Trap", 2),
				"новая ловушка — не по цене уровня 2"
			)
			settle()
			DefenseService.Handlers.Action(A, "Install", "Trap", spot)
			check(
				museum.installed.Trap ~= nil and defense.installed.Trap.level == 2,
				"ловушка уровня 2 не встала"
			)
			settle()
			DefenseService.Handlers.Action(A, "BuyDefense", "Laser")
			settle()
			DefenseService.Handlers.Action(A, "Install", "Laser", "Entrance")
			check(
				museum.installed.Laser ~= nil,
				"на уровне 2 второе устройство не встало"
			)
			ctx.note(
				("музей ур. 2: ловушка ур. 1 продана за %s, новая за %s встала, второе устройство (лазер) встало"):format(
					money(refund),
					money(DefenseRules.Price(cfg, "Trap", 2))
				)
			)
		end
	)

	test(
		"D126 защита: отказ в улучшении запас не трогает; два улучшения подряд — деньги один раз; капкан — 0, отмычки целы",
		function(A)
			ensureDay()
			local cfg = GameConfig.Defense
			local data = DataService.GetData(A)
			local defense = DataService.Defense(A)
			DefenseRules.Add(defense.owned, "Door", 1, 1)
			DefenseRules.Add(defense.owned, "Trap", 1, 2)
			DefenseRules.Add(defense.owned, "Snare", 1, 3) -- цены нет
			defense.hacks.L1 = 2
			local refund = DefenseRules.Price(cfg, "Door", 1) + 2 * DefenseRules.Price(cfg, "Trap", 1)
			local function untouched(message: string)
				local owned = DataService.Defense(A).owned
				check(
					data.museumLevel == 1 and owned.Door.L1 == 1 and owned.Trap.L1 == 2 and owned.Snare.L1 == 3,
					message .. ": запас или уровень изменился"
				)
				check(not A:WasNotified("Defense.OldSold"), message .. ": сказано о продаже")
			end
			A:ClearSent()
			-- деньги за старую защиту в счёт цены не идут: не хватает одной монеты — отказ
			data.coins = prices[1] - 1
			Upgrade(A, 2)
			untouched("не хватает монет")
			check(
				not DataService.UpgradeMuseum(A, 2) and data.coins == prices[1] - 1,
				"чужой уровень: монеты"
			)
			untouched("чужой уровень")
			TimeService.SkipTo("Preparation", -5)
			data.coins = prices[1] + prices[2]
			Upgrade(A, 2)
			untouched("подготовка")
			TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))

			Upgrade(A, 2)
			check(
				data.museumLevel == 2 and data.coins == prices[2] + refund,
				("улучшение 1 → 2: монет %s, а не %s"):format(
					tostring(data.coins),
					tostring(prices[2] + refund)
				)
			)
			check(
				A:WasNotified("Defense.OldSold"),
				"о деньгах за старую защиту не сказано"
			)
			A:ClearSent()
			Upgrade(A, 3)
			check(
				data.museumLevel == 3 and data.coins == refund,
				("улучшение 2 → 3 вернуло деньги ещё раз: монет %s"):format(
					tostring(data.coins)
				)
			)
			check(
				not A:WasNotified("Defense.OldSold"),
				"второе улучшение снова говорит о продаже"
			)
			defense = DataService.Defense(A)
			for kind, byLevel in defense.owned do
				check(
					next(byLevel) == nil,
					"в запасе остались старые устройства: " .. kind
				)
			end
			check(defense.hacks.L1 == 2, "отмычки изменились")
		end
	)

	test(
		"D126 защита: вход со старым запасом — продан один раз; капкан — 0; свой уровень и отмычки целы",
		function(A, _B, ctx)
			local cfg = GameConfig.Defense
			local userId = A.UserId
			setMuseumLevel(A, 3)
			local data = DataService.GetData(A)
			local defense = DataService.Defense(A)
			DefenseRules.Add(defense.owned, "Laser", 1, 1)
			DefenseRules.Add(defense.owned, "Trap", 2, 2)
			DefenseRules.Add(defense.owned, "Trap", 3, 1)
			DefenseRules.Add(defense.owned, "Snare", 1, 4) -- цены нет
			defense.hacks.L2 = 1
			local refund = DefenseRules.Price(cfg, "Laser", 1) + 2 * DefenseRules.Price(cfg, "Trap", 2)
			local coins = data.coins
			leave(A)
			for visit = 1, 2 do
				local again = TestPlayer.new("Тест_A_снова")
				again.UserId = userId
				ctx.track(again)
				check(join(again), ("вход %d не удался"):format(visit))
				task.wait() -- сообщение о продаже — последнее из уведомлений входа: на телефоне видно одно
				local saved = DataService.GetData(again)
				check(
					saved.coins == coins + refund and again:GetAttribute("Coins") == saved.coins,
					("вход %d: монет %s, а не %s"):format(
						visit,
						tostring(saved.coins),
						tostring(coins + refund)
					)
				)
				local keys = again:NoticeKeys()
				check(
					if visit == 1 then keys[#keys] == "Defense.OldSold" else not again:WasNotified("Defense.OldSold"),
					("вход %d: сообщение о продаже"):format(visit)
				)
				local owned = DataService.Defense(again).owned
				check(
					DefenseRules.OtherStock(owned, "Laser", 3) == 0
						and DefenseRules.OtherStock(owned, "Trap", 3) == 0
						and DefenseRules.OtherStock(owned, "Snare", 3) == 0,
					("вход %d: старые устройства остались"):format(visit)
				)
				check(
					DefenseRules.Stock(owned, "Trap", 3) == 1 and DataService.Defense(again).hacks.L2 == 1,
					("вход %d: пропал запас своего уровня или отмычка"):format(
						visit
					)
				)
				if visit == 1 then
					leave(again)
				end
			end
		end
	)
end

-- ── Босс 10 «Король-дракон» (этап B интеграции, 2026-11-15) ──────────────────────────────────────────────────
-- Модель — блоки на суставах (меши — этап C). Цель — тестовый игрок, которого тест ставит по заданному пути.
-- Игрок ставится ступнями на землю в точку local (оси дракона: X — его левый бок, Z — вперёд).
local function placeNearDragon(player: any, boss: BossService.Boss, localPos: Vector3)
	local root = player.Character.PrimaryPart :: BasePart
	local humanoid = player.Character:FindFirstChildOfClass("Humanoid")
	local hip = if humanoid then humanoid.HipHeight else 2
	local ground = boss.root.CFrame:PointToWorldSpace(Vector3.new(localPos.X, 0, localPos.Z))
	player:MoveTo(Vector3.new(ground.X, boss.home.Position.Y + root.Size.Y / 2 + hip, ground.Z))
end

local function dragonFight(A: any, slot: number): any
	prepareFight(A, slot, 10)
	local fight = BattleService.Handlers.Begin(A, 10, slot)
	check(fight, "бой с драконом не начался: " .. table.concat(A:Notices(), "; "))
	if not fight then
		return nil
	end
	check(
		waitUntil(function()
			return fight.phase == "Fight"
		end, 6),
		"дракон не проснулся"
	)
	-- проверка дальности и залпа, не исхода: HP с запасом только на этот бой
	fight.hp, fight.maxHp = 1e15, 1e15
	fight.bossHp, fight.bossMax = 1e15, 1e15
	return fight
end

local function count(fight: any, prefix: string): number
	local n = 0
	for _, line in fight.log do
		if string.sub(line, 1, #prefix) == prefix then
			n += 1
		end
	end
	return n
end

test(
	"Босс 10: Король-дракон закрыт (Studio с DevMode), 52 сустава, числа боя — база 1–4 и сила D56; боссы 1–4 прежние",
	function()
		local cfg = Battle.Bosses[10]
		check(cfg and cfg.Closed == true, "босс 10 не закрыт")
		check(
			cfg.HP == 140 and cfg.Damage == 8 and cfg.AttackInterval == 1.4,
			"база дракона не как у боссов 1–4"
		)
		check(
			cfg.Strength == GameConfig.Progression.Bosses[10],
			"сила дракона не из Progression.Bosses[10]"
		)
		local hp, dmg = BattleService.BossStats(10)
		check(math.abs(hp - 104766407) < 2 and math.abs(dmg - 5986652) < 2, ("HP %.0f, урон %.0f"):format(hp, dmg))
		for zone = 1, 4 do
			local c = Battle.Bosses[zone]
			check(
				c.AttackRange == 9.5
					and c.Leash == 40
					and c.BodyRange == nil
					and c.Volley == nil
					and c.AttackSides == nil,
				("у босса %d появились правила дракона"):format(zone)
			)
		end
		local boss = BossService.Get(10)
		check(boss ~= nil, "в Studio с DevMode дракона нет на карте")
		if not boss then
			return
		end
		local motors = 0
		for _, d in boss.model:GetDescendants() do
			if d:IsA("Motor6D") then
				motors += 1
			end
		end
		check(motors == 52, ("суставов Motor6D %d"):format(motors))
		check(
			boss.orient.MaxAngularVelocity < math.rad(50.5),
			"поворот дракона не ограничен 50°/с"
		)
		check(BossService.HasClips(boss), "у дракона нет клипов")
	end
)

test(
	"Босс 10: дальность до тела 3.5 ст. — автоудары начинаются, прекращаются и возобновляются; бой идёт; дракон на месте и поворачивается не быстрее 50°/с",
	function(A, _B, ctx)
		local boss = BossService.Get(10) :: BossService.Boss
		local fight = dragonFight(A, 1)
		if not fight then
			return
		end
		local function hitsDuring(seconds: number): number
			local before = A:GetAttribute("BattleSwingSeq") or 0
			task.wait(seconds)
			return (A:GetAttribute("BattleSwingSeq") or 0) - before
		end
		-- граница дальности (2.5 + 1 = 3.5 ст., D52) по контуру: напротив середины каждой из сторон 3.4 ст. — в
		-- дальности, 3.6 — нет (расстояние считает сервер, BodyDistance)
		local reach = Battle.Bosses[10].AttackRange + Battle.Player.Reach
		local body = BossService.Rig(boss).Body
		local center = Vector2.zero
		for _, p in body do
			center += p / #body
		end
		local edgeErr = 0
		for i, a in body do
			local b = body[i % #body + 1]
			local mid = (a + b) / 2
			local n = Vector2.new(b.Y - a.Y, a.X - b.X).Unit
			if n:Dot(mid - center) < 0 then
				n = -n
			end
			for _, k in { 3.4, 3.6 } do
				local q = mid + n * k
				local world = boss.root.CFrame:PointToWorldSpace(Vector3.new(q.X, 0, q.Y))
				local d = BattleService.Handlers.BodyDistance(boss, world)
				edgeErr = math.max(edgeErr, math.abs(d - k))
				check(
					(d <= reach) == (k < reach),
					("сторона %d контура, %.1f ст.: расстояние %.2f"):format(i, k, d)
				)
			end
		end
		-- на оси дракона (он не доворачивается): 3.4 ст. — удары идут, 3.6 — нет
		local function onAxis(k: number): Vector3
			local lo, hi = 0, 40
			for _ = 1, 30 do
				local z = (lo + hi) / 2
				local world = boss.root.CFrame:PointToWorldSpace(Vector3.new(0, 0, z))
				if BattleService.Handlers.BodyDistance(boss, world) < k then
					lo = z
				else
					hi = z
				end
			end
			return Vector3.new(0, 0, (lo + hi) / 2)
		end
		placeNearDragon(A, boss, onAxis(3.4))
		local in34 = hitsDuring(2.2)
		placeNearDragon(A, boss, onAxis(3.6))
		task.wait(0.15)
		local out36 = hitsDuring(2.2)
		check(
			in34 >= 2 and out36 == 0,
			("у груди 3.4 ст. — ударов %d, 3.6 ст. — %d"):format(in34, out36)
		)
		ctx.note(
			("граница: %d сторон контура — 3.4 ст. в дальности, 3.6 нет (точность %.3f ст.); у груди 3.4 — %d уд., 3.6 — %d"):format(
				#body,
				edgeErr,
				in34,
				out36
			)
		)
		-- спереди у груди: 3 ст. до контура
		placeNearDragon(A, boss, Vector3.new(0, 0, 12.7 + 3))
		local d = BattleService.Handlers.MeleeDistance(fight, A.Character.PrimaryPart.Position)
		check(math.abs(d - 3) < 0.3, ("до контура спереди %.2f ст."):format(d))
		local atChest = hitsDuring(2.2)
		check(
			atChest >= 2,
			("в дальности (3 ст. от груди) ударов %d за 2.2 с"):format(atChest)
		)
		-- чуть дальше дальности: 4 ст.
		placeNearDragon(A, boss, Vector3.new(0, 0, 12.7 + 4))
		task.wait(0.15)
		local far = hitsDuring(2.2)
		check(far == 0, ("вне дальности (4 ст.) ударов %d"):format(far))
		check(fight.active, "бой кончился, когда игрок вышел из дальности")
		-- вернулся
		placeNearDragon(A, boss, Vector3.new(0, 0, 12.7 + 3))
		local again = hitsDuring(2.2)
		check(again >= 2, ("вернулся — ударов %d"):format(again))
		-- у бока (лапы и бок, не центр): 2 ст. от контура слева
		placeNearDragon(A, boss, Vector3.new(10 + 2, 0, 0))
		local side = hitsDuring(2.2)
		check(side >= 2, ("у левого бока (2 ст. от контура) ударов %d"):format(side))
		ctx.note(
			("ударов за 2.2 с: у груди %d, вне дальности %d, вернулся %d, у бока %d"):format(
				atChest,
				far,
				again,
				side
			)
		)
		-- далеко: дракон не бежит, только поворачивается — и не быстрее 50°/с
		local home = boss.home.Position
		placeNearDragon(A, boss, Vector3.new(-30, 0, -30)) -- сзади справа, далеко
		local function yaw(): number
			local z = boss.root.CFrame.ZVector
			return math.deg(math.atan2(z.X, z.Z))
		end
		local y0 = yaw()
		task.wait(0.5)
		local y1 = yaw()
		local rate = math.abs((y1 - y0 + 540) % 360 - 180) / 0.5
		check(rate <= 55, ("скорость поворота %.0f°/с"):format(rate))
		check(
			waitUntil(function()
				local p = boss.root.CFrame:PointToObjectSpace(A.Character.PrimaryPart.Position)
				return math.abs(math.deg(math.atan2(p.X, p.Z))) < 10
			end, 6),
			"дракон не развернулся к игроку"
		)
		check(
			BossService.DistanceHome(boss) < 0.5,
			("дракон ушёл с места на %.1f ст."):format(BossService.DistanceHome(boss))
		)
		-- все части — в круге арены (31) от места
		local worst = 0
		for _, part in boss.model:GetChildren() do
			if part:IsA("BasePart") and part.Name ~= "Root" then
				worst = math.max(worst, (Vector3.new(part.Position.X - home.X, 0, part.Position.Z - home.Z)).Magnitude)
			end
		end
		check(worst <= 31, ("центры частей до %.1f ст. от места (арена 31)"):format(worst))
		ctx.note(
			("поворот %.0f°/с; дальше всех часть в %.1f ст. от места"):format(
				rate,
				worst
			)
		)
		BattleService.Handlers.Finish(fight, "abort")
		check(waitBossHome(10), "дракон не уснул на месте")
	end
)

-- Арены зоны 10 ещё нет (этап D). С этапа C дракон в Studio стоит на временной площадке сбоку от карты — декор
-- «Замка» далеко, и выключать нечего; если площадки нет: вокруг дракона временный декор (навершия на высоте 13), и
-- развёрнутый к игроку дракон бьёт залпом прямо в навершие. На время проверки залпа декор зоны выше земли не ловит
-- снаряды — как будущая чистая площадка: сервер ищет препятствия с RespectCanCollide, поэтому выключаются и CanQuery, и
-- CanCollide; потом всё возвращается (и так только в этой сессии Play).
local function openDragonLanes(boss: BossService.Boss): () -> ()
	local zones = workspace:FindFirstChild("World")
	zones = zones and zones:FindFirstChild("Map")
	zones = zones and zones:FindFirstChild("Zones")
	local zone = zones and zones:FindFirstChild("Zone10_Castle")
	local changed: { { part: BasePart, query: boolean, collide: boolean } } = {}
	if zone then
		local ground = boss.home.Position.Y
		for _, d in zone:GetDescendants() do
			if d:IsA("BasePart") and d.Position.Y + d.Size.Y / 2 > ground + 1 then
				local p = boss.home:PointToObjectSpace(d.Position)
				if Vector3.new(p.X, 0, p.Z).Magnitude < 120 then
					table.insert(changed, { part = d, query = d.CanQuery, collide = d.CanCollide })
					d.CanQuery = false
					d.CanCollide = false
				end
			end
		end
	end
	return function()
		for _, c in changed do
			c.part.CanQuery = c.query
			c.part.CanCollide = c.collide
		end
	end
end

-- Залп против игрока: тест ставит его в place (оси дракона) и ждёт фиксации направления. Дальше — в мировых осях
-- (дракон ещё может доворачиваться к игроку, и его оси «плывут»): aside(t, pocket) — уход поперёк зафиксированной
-- центральной полосы, стадов (плюс — к левому боку дракона; t — от фиксации, pocket — середина между полосами на
-- дистанции игрока); onLock(origin, dir) — что поставить в момент фиксации (вернуть уборку). Возвращает число попаданий.
local function runVolley(
	fight: any,
	boss: BossService.Boss,
	A: any,
	place: Vector3,
	aside: ((number, number) -> number)?,
	onLock: ((Vector3, Vector3) -> () -> ())?
): number
	fight.nextVolley = 0
	placeNearDragon(A, boss, place)
	local before = count(fight, "залп −")
	local seq0 = boss.model:GetAttribute("VolleySeq") or 0
	check(
		waitUntil(function()
			return (boss.model:GetAttribute("VolleySeq") or 0) > seq0
		end, 4),
		"залп не начался"
	)
	local look0 = boss.root.CFrame.ZVector
	local turned = 0
	local function track()
		turned = math.max(turned, math.deg(math.acos(math.clamp(boss.root.CFrame.ZVector:Dot(look0), -1, 1))))
	end
	check(
		waitUntil(function()
			track()
			return boss.model:GetAttribute("VolleyLockAt") ~= nil
		end, 3),
		"направление не зафиксировано"
	)
	local lockAt = boss.model:GetAttribute("VolleyLockAt") :: number
	local origin = boss.model:GetAttribute("VolleyOrigin") :: Vector3
	local dir = boss.model:GetAttribute("VolleyDir") :: Vector3
	local cleanup = if onLock then onLock(origin, dir) else nil
	local start = (A.Character.PrimaryPart :: BasePart).Position
	local across = Vector3.new(dir.Z, 0, -dir.X).Unit
	if across:Dot(boss.root.CFrame.XVector) < 0 then
		across = -across
	end
	local flat = Vector3.new(start.X - origin.X, 0, start.Z - origin.Z).Magnitude
	local pocket = flat * math.tan(math.rad(Battle.Bosses[10].Volley.Spread)) / 2
	while fight.volley and fight.active do
		if aside then
			A:MoveTo(start + across * aside(workspace:GetServerTimeNow() - lockAt, pocket))
		end
		track()
		task.wait()
	end
	if cleanup then
		cleanup()
	end
	-- во время залпа дракон не поворачивается: круг у скипетра, лапы без шага не скользят
	check(turned < 3, ("дракон повернулся во время залпа на %.1f°"):format(turned))
	return count(fight, "залп −") - before
end

test(
	"Босс 10: залп — дальний игрок перед мордой; стоит — одно попадание; уходит влево или вправо — промах; колонна гасит снаряд",
	function(A, _B, ctx)
		local boss = BossService.Get(10) :: BossService.Boss
		local fight = dragonFight(A, 2)
		if not fight then
			return
		end
		local cfg = Battle.Bosses[10].Volley
		local origin = BossService.Rig(boss).VolleyOrigin
		local restoreLanes = openDragonLanes(boss)
		local ok, err = pcall(function()
			local D = 20
			local spot = Vector3.new(origin.X, 0, origin.Z + D)
			local pocket = D * math.tan(math.rad(cfg.Spread)) / 2
			-- стоит
			local logFrom = #fight.log
			local standHits = runVolley(fight, boss, A, spot, nil)
			local trace = {}
			for i = logFrom + 1, #fight.log do
				table.insert(trace, fight.log[i])
			end
			local feet = tostring(boss.root.CFrame:PointToObjectSpace(A.Character.PrimaryPart.Position))
			local path = table.concat(trace, "; ")
			ctx.note(("стоит: %s; игрок в осях дракона %s"):format(path, feet))
			check(
				standHits == 1,
				("стоит — урон залпом %d раз(а): %s; игрок %s"):format(standHits, path, feet)
			)
			-- уходит влево / вправо через 0.35 с после фиксации, 14 ст/с, на середину между полосами
			local function sidestep(sign: number): (number, number) -> number
				return function(t: number, gap: number): number
					return sign * math.clamp((t - 0.35) * 14, 0, gap)
				end
			end
			local leftHits = runVolley(fight, boss, A, spot, sidestep(1))
			check(leftHits == 0, ("ушёл влево — урон %d: %s"):format(leftHits, fight.log[#fight.log]))
			local rightHits = runVolley(fight, boss, A, spot, sidestep(-1))
			check(
				rightHits == 0,
				("ушёл вправо — урон %d: %s"):format(rightHits, fight.log[#fight.log])
			)
			-- колонна на центральной полосе в 12 ст. от круга (ставится в момент фиксации, до выстрела)
			local coverHits = runVolley(fight, boss, A, spot, nil, function(at: Vector3, dir: Vector3): () -> ()
				local flat = Vector3.new(dir.X, 0, dir.Z).Unit
				local pillar = Instance.new("Part")
				pillar.Name = "TestPillar"
				pillar.Anchored = true
				pillar.CanCollide = true
				pillar.Shape = Enum.PartType.Cylinder
				pillar.Size = Vector3.new(16, 3.2, 3.2)
				local base = at + flat * 12
				pillar.CFrame = CFrame.new(base.X, boss.home.Position.Y + 8, base.Z) * CFrame.Angles(0, 0, math.rad(90))
				pillar.Parent = workspace
				return function()
					pillar:Destroy()
				end
			end)
			check(coverHits == 0, ("за колонной — урон %d"):format(coverHits))
			ctx.note(
				("урон залпом: стоит %d, влево %d, вправо %d, за колонной %d; уход на %.1f ст. через 0.35 с после фиксации"):format(
					standHits,
					leftHits,
					rightHits,
					coverHits,
					pocket
				)
			)
		end)
		restoreLanes()
		if not ok then
			error(err, 0)
		end
		BattleService.Handlers.Finish(fight, "abort")
		check(waitBossHome(10), "дракон не уснул на месте")
	end
)

test(
	"Босс 10: конец боя во время подготовки и во время полёта — залп отменён, снаряды убраны, урона нет",
	function(A, _B, ctx)
		local boss = BossService.Get(10) :: BossService.Boss
		local origin
		for _, when in { "подготовка", "полёт" } do
			local fight = dragonFight(A, if when == "подготовка" then 3 else 4)
			if not fight then
				return
			end
			origin = origin or BossService.Rig(boss).VolleyOrigin
			fight.nextVolley = 0
			placeNearDragon(A, boss, Vector3.new(origin.X, 0, origin.Z + 20))
			local seq0 = boss.model:GetAttribute("VolleySeq") or 0
			check(
				waitUntil(function()
					return (boss.model:GetAttribute("VolleySeq") or 0) > seq0
				end, 4),
				"залп не начался"
			)
			local v = fight.volley
			if when == "подготовка" then
				task.wait(1.0)
			else
				check(
					waitUntil(function()
						return boss.model:GetAttribute("VolleyFireAt") ~= nil
					end, 3),
					"выстрела нет"
				)
				task.wait(0.2)
			end
			local before = count(fight, "залп −")
			BattleService.Handlers.Finish(fight, "abort")
			local cancelAt = boss.model:GetAttribute("VolleyCancelAt")
			check(cancelAt ~= nil, ("%s: залп не отменён (нет VolleyCancelAt)"):format(when))
			check(
				fight.volley == nil and (v == nil or v.conn == nil),
				("%s: цикл снарядов не остановлен"):format(when)
			)
			task.wait(1.5)
			check(count(fight, "залп −") == before, ("%s: урон после конца боя"):format(when))
			ctx.note(("%s: отменён, цикл снарядов остановлен"):format(when))
			check(waitBossHome(10), "дракон не уснул на месте")
		end
	end
)

test(
	"Босс 10 после импорта (этап C): 52 части — меши с картами, Body_2 и глаза на сварке, перепонки skinned, 14 костей на своих частях в покое",
	function(_A, _B, ctx)
		local boss = BossService.Get(10)
		check(boss ~= nil, "в Studio с DevMode дракона нет")
		if not boss then
			return
		end
		local rig = BossService.Rig(boss)
		local model = boss.model
		local meshes, looks = 0, 0
		for _, name in rig.Order do
			local part = model:FindFirstChild(name)
			if part and part:IsA("MeshPart") then
				meshes += 1
				if part:FindFirstChildOfClass("SurfaceAppearance") then
					looks += 1
				end
			end
		end
		check(
			meshes == #rig.Order,
			("мешей у частей %d из %d (остальные — блоки)"):format(meshes, #rig.Order)
		)
		check(looks == #rig.Order, ("карт у частей %d из %d"):format(looks, #rig.Order))
		local extras = 0
		for name, extra in rig.Extras do
			extras += 1
			local mesh = model:FindFirstChild(name)
			check(mesh ~= nil and mesh:IsA("MeshPart"), "нет меша " .. name)
			local weld = mesh and mesh:FindFirstChildOfClass("Weld")
			check(
				weld ~= nil and weld.Part0 == model:FindFirstChild(extra.joint),
				("%s не приварен к %s"):format(name, extra.joint)
			)
			if mesh and extra.eye then
				check(mesh.Material == Enum.Material.Neon, name .. ": глаз не Neon")
			elseif mesh then
				check(mesh:FindFirstChildOfClass("SurfaceAppearance") ~= nil, name .. ": нет карт")
			end
		end
		local membrane = rig.MembraneMesh
		local wings = model:FindFirstChild(membrane.name)
		check(
			wings ~= nil and wings:IsA("MeshPart") and wings.HasSkinnedMesh,
			"перепонки не skinned MeshPart"
		)
		check(
			wings ~= nil and wings:FindFirstChildOfClass("SurfaceAppearance") ~= nil,
			"у перепонок нет карт"
		)
		local bones, worst = 0, 0
		for name in membrane.bones do
			local holder = model:FindFirstChild(name) or boss.root
			local bone = nil -- у части есть и Motor6D с тем же именем — ищется именно Bone
			for _, child in holder:GetChildren() do
				if child:IsA("Bone") and child.Name == name then
					bone = child
				end
			end
			check(bone ~= nil and bone:IsA("Bone"), ("кость %s не на своей части"):format(name))
			local info = rig.Parts[name]
			if bone and info then
				-- на сервере суставы в покое (анимации — у клиентов): кость — в точке вращения своего сустава
				local p = boss.root.CFrame:PointToObjectSpace((bone :: Bone).WorldPosition)
				worst = math.max(worst, (p - info.pivot).Magnitude)
			end
			bones += 1
		end
		check(bones == 14, ("костей перепонок %d"):format(bones))
		check(
			worst < 0.01,
			("кость дальше %.3f ст. от точки вращения сустава"):format(worst)
		)
		ctx.note(
			("мешей частей %d с картами %d, добавочных %d, перепонки skinned, костей %d, отклонение %.4f ст."):format(
				meshes,
				looks,
				extras,
				bones,
				worst
			)
		)
	end
)

-- ── Тестовый режим владельца в опубликованном DEV-месте (решение владельца 2026-11-16) ───────────────────────────
test(
	"Тестовый режим владельца: только резервный сервер DEV-места и только владелец; в Studio и чужом месте выключен",
	function(A)
		local OwnerTest = require(Server.Util.OwnerTest)
		local OwnerTestService = require(Server.Services.OwnerTestService)
		local cfg = GameConfig.OwnerTest
		check(
			type(cfg) == "table" and type(cfg.Enabled) == "boolean",
			"нет настройки GameConfig.OwnerTest.Enabled"
		)
		check(
			cfg.UniverseId == 10776417796 and cfg.PlaceId == 81392528393796,
			"не подтверждённое DEV-место"
		)
		check(
			cfg.Zone == 10 and Battle.Bosses[10].Closed == true,
			"тестовый бой — с закрытым Королём-драконом"
		)
		local function info(fields: { [string]: any }): any
			local base = {
				studio = false,
				gameId = cfg.UniverseId,
				placeId = cfg.PlaceId,
				privateServerId = "",
				privateServerOwnerId = 0,
			}
			for k, v in fields do
				base[k] = v
			end
			return base
		end
		local on = table.clone(cfg)
		on.Enabled = true
		local off = table.clone(cfg)
		off.Enabled = false
		local reserved = { privateServerId = "abc" }
		local cases = {
			{ "резервный сервер DEV-места", on, info(reserved), "Test" },
			{ "обычный сервер DEV-места", on, info({}), "Normal" },
			{
				"частный сервер игрока",
				on,
				info({ privateServerId = "abc", privateServerOwnerId = 42 }),
				"Normal",
			},
			{ "Studio", on, info({ studio = true, privateServerId = "abc" }), "Off" },
			{ "выключен настройкой", off, info(reserved), "Off" },
			{ "чужая вселенная", on, info({ gameId = 1, privateServerId = "abc" }), "Off" },
			{ "чужое место", on, info({ placeId = 2, privateServerId = "abc" }), "Off" },
			{ "нет настройки", nil, info(reserved), "Off" },
		}
		for _, case in cases do
			local kind = OwnerTest.Kind(case[2], case[3])
			check(kind == case[4], ("%s: %s вместо %s"):format(case[1], kind, case[4]))
		end
		check(OwnerTest.IsOwnerId(77, Enum.CreatorType.User, 77), "создатель места — владелец")
		check(
			not OwnerTest.IsOwnerId(78, Enum.CreatorType.User, 77),
			"другой игрок — не владелец"
		)
		check(
			not OwnerTest.IsOwnerId(77, Enum.CreatorType.Group, 77),
			"место группы — владельца-игрока нет"
		)
		check(
			not OwnerTest.IsOwnerId(0, Enum.CreatorType.User, 0),
			"неизвестный создатель — не владелец"
		)
		-- здесь Studio: режим выключен, закрытые боссы — по DevMode, как раньше; команды ничего не делают
		check(
			OwnerTest.ServerKind() == "Off" and not OwnerTest.IsTestServer(),
			"в Studio тестовый режим включился"
		)
		check(not OwnerTest.IsOwner(A), "тестовый игрок оказался владельцем")
		OwnerTestService.Handlers.OnChat(A, "/fight")
		OwnerTestService.Handlers.OnChat(A, "/win")
		-- кнопка «Тест» (RemoteEvent OwnerTest): не владелец, мусор вместо действия, чужой вид сервера — ничего
		OwnerTestService.Handlers.OnRemote(A, "Fight")
		OwnerTestService.Handlers.OnRemote(A, { "Fight" })
		OwnerTestService.Handlers.OnRemote(A, string.rep("x", 200))
		OwnerTestService.Handlers.Run(A, "Fight", "Test")
		OwnerTestService.Handlers.Run(A, "Test", "Normal")
		check(Remotes.Names.OwnerTest ~= nil, "нет RemoteEvent OwnerTest")
		check(BattleService.Handlers.FightOf(A) == nil, "команда не владельца начала бой")
		check(
			BattleService.Handlers.Fight(cfg.Zone) == nil,
			"команда не владельца разбудила дракона"
		)
	end
)

test(
	"Тестовый режим владельца: /fight и /win на драконе — HP только этого боя, числа боя и сила прежние, победа",
	function(A, _B, ctx)
		local OwnerTestService = require(Server.Services.OwnerTestService)
		local cfg = GameConfig.OwnerTest
		prepareFight(A, cfg.Slot, cfg.Zone)
		local data = DataService.GetData(A)
		local strength = data and data.strength
		local bossHp, bossDamage = BattleService.BossStats(cfg.Zone)
		-- «К дракону»: рядом со спящим драконом, боя нет
		local dragon = BossService.Get(cfg.Zone) :: BossService.Boss
		local stateBefore = dragon.state -- после прошлого боя дракон может ещё засыпать (FallAsleep): бой из него начать можно
		OwnerTestService.Handlers.GoTo(A)
		local away = (A.Character:GetPivot().Position - dragon.root.Position).Magnitude
		check(
			away > 20 and away < 70,
			("«К дракону» поставил в %.0f ст. от дракона"):format(away)
		)
		check(
			BattleService.Handlers.FightOf(A) == nil and BattleService.Handlers.Fight(cfg.Zone) == nil,
			"«К дракону» начал бой"
		)
		check(
			dragon.state == stateBefore and (stateBefore == "Sleep" or stateBefore == "FallAsleep"),
			("«К дракону» изменил состояние дракона: %s → %s"):format(
				tostring(stateBefore),
				tostring(dragon.state)
			)
		)
		OwnerTestService.Handlers.StartFight(A)
		local fight = BattleService.Handlers.FightOf(A)
		check(fight ~= nil, "/fight не начал бой: " .. table.concat(A:Notices(), "; "))
		if not fight then
			return
		end
		check(
			fight.zone == cfg.Zone and fight.slot == cfg.Slot,
			"бой не с драконом за свой слот"
		)
		check(
			fight.maxHp == cfg.FightHp and fight.bossMax == cfg.BossHp and A:GetAttribute("BattleMaxHP") == cfg.FightHp,
			"HP боя не из GameConfig.OwnerTest"
		)
		local hp2, dmg2 = BattleService.BossStats(cfg.Zone)
		check(hp2 == bossHp and dmg2 == bossDamage, "числа боя дракона изменились")
		check(DataService.GetData(A).strength == strength, "сила игрока изменилась")
		check(
			waitUntil(function()
				return fight.phase == "Fight"
			end, 6),
			"дракон не проснулся"
		)
		OwnerTestService.Handlers.Win(A)
		check(fight.bossHp == 1 and fight.bossMax == 1, "/win не поставил HP босса 1")
		check(fightTo(fight, 25), "бой после /win не закончился")
		check(
			fight.result == "win",
			"результат " .. tostring(fight.result) .. ": " .. table.concat(fight.log, ", ")
		)
		ctx.note(("бой: %d записей, итог %s"):format(#fight.log, tostring(fight.result)))
	end
)

-- ── Босс 5 «Йети-коллекционер» (D64, подключение 2026-11-24) ─────────────────────────────────────────────────

test(
	"Босс 5: Йети закрыт до выпуска (D64 п. 7), 31 часть на суставах, клипы, линза Neon, лёд глыбы прозрачный; база боя 1–4, сила D56; стоит на «Леднике»",
	function()
		local cfg, base = Battle.Bosses[5], Battle.Bosses[4]
		check(cfg and cfg.Closed == true, "босс 5 не закрыт")
		for _, key in { "HP", "Damage", "AttackInterval", "Leash", "Speed" } do
			check(
				cfg[key] == base[key],
				("%s босса 5 %s, у боссов 1–4 %s"):format(key, tostring(cfg[key]), tostring(base[key]))
			)
		end
		check(cfg.Strength == GameConfig.Progression.Bosses[5], "сила Йети не из Progression.Bosses[5]")
		check(
			cfg.BodyRange == true and cfg.AttackRange == 2.5,
			"дальность Йети — не от контура тела (2.5 + 1)"
		)
		check(BossService.ClosedAllowed(), "тесты идут не в Studio с DevMode")
		local boss = BossService.Get(5)
		check(boss ~= nil, "в Studio с DevMode Йети нет на карте")
		if not boss then
			return
		end
		local rig = BossService.Rig(boss)
		local joints = 0
		for _, d in boss.model:GetDescendants() do
			if d:IsA("Motor6D") then
				joints += 1
			end
		end
		check(#rig.Order == 31 and joints == 31, ("суставов %d из %d"):format(joints, #rig.Order))
		check(BossService.HasClips(boss), "у Йети нет клипов")
		local lens = boss.model:FindFirstChild("Lens") :: BasePart?
		check(lens and lens.Material == Enum.Material.Neon, "линза не Neon")
		for name, value in rig.Transparent do
			local part = boss.model:FindFirstChild(name) :: BasePart?
			check(part and math.abs(part.Transparency - value) < 1e-3, name .. ": лёд не прозрачный")
		end
		local meshes = 0
		for _, name in rig.Order do
			if BossModels[5].meshes[name] then
				meshes += 1
			end
		end
		check(meshes == 31, ("мешей частей %d из 31"):format(meshes))
		local height = BossService.Height(boss)
		check(height > 22 and height < 27, "рост Йети " .. height)
		local home = BossService.HomeOf(5)
		local local_ = MapLayout.ZoneCFrame(5):PointToObjectSpace(home.Position)
		check(
			math.abs(local_.X - MapLayout.BossSpot.X) < 1e-3
				and math.abs(local_.Z - MapLayout.BossSpot.Y) < 1e-3
				and math.abs(local_.Y - MapLayout.Arenas[5].floor) < 1e-3,
			"место Йети — не центр площадки «Ледника»"
		)
		check(
			(boss.root.Position - home.Position).Magnitude < 1,
			"Йети не на своём месте в зоне 5"
		)
		for zone = 1, 4 do
			check(
				Battle.Bosses[zone].BodyRange == nil,
				("у босса %d появилась дальность до тела"):format(zone)
			)
		end
	end
)

test(
	"Босс 5: дальность удара до контура тела — 3.4 ст. от любой стороны в дальности, 3.6 — нет; в центре контура 0",
	function()
		local boss = BossService.Get(5) :: BossService.Boss
		if not boss then
			check(false, "Йети нет на карте")
			return
		end
		local reach = Battle.Bosses[5].AttackRange + Battle.Player.Reach
		check(math.abs(reach - 3.5) < 1e-6, "дальность не 3.5 ст.")
		local body = BossService.Rig(boss).Body
		local center = Vector2.zero
		for _, p in body do
			center += p / #body
		end
		for i, a in body do
			local b = body[i % #body + 1]
			if (b - a).Magnitude > 0.5 then
				local mid = (a + b) / 2
				local n = Vector2.new(b.Y - a.Y, a.X - b.X).Unit
				if n:Dot(mid - center) < 0 then
					n = -n
				end
				for _, k in { 3.4, 3.6 } do
					local q = mid + n * k
					local world = boss.root.CFrame:PointToWorldSpace(Vector3.new(q.X, 0, q.Y))
					local d = BattleService.Handlers.BodyDistance(boss, world)
					check(
						(d <= reach) == (k < reach),
						("сторона %d, %.1f ст.: расстояние %.2f"):format(i, k, d)
					)
				end
			end
		end
		check(
			BattleService.Handlers.BodyDistance(boss, boss.root.Position) == 0,
			"в центре Йети расстояние не 0"
		)
	end
)

test(
	"Босс 5: равная сила — победа, существо в руках; Йети вернулся и уснул; сила 0 — поражение, существо на месте",
	function(A, B)
		DataService.AddStrength(A, GameConfig.Progression.Bosses[5])
		local uid = prepareFight(A, 1, 5)
		local boss = BossService.Get(5) :: BossService.Boss
		local fight = BattleService.Handlers.Begin(A, 5, 1)
		check(fight, "бой не начался: " .. table.concat(A:Notices(), "; "))
		if not fight then
			return
		end
		check(boss.state == "Wake", "Йети не просыпается: " .. boss.state)
		check(fightTo(fight, 120), "бой не закончился")
		check(fight.result == "win", "при равной силе не победили: " .. tostring(fight.result))
		check(ItemRegistry.GetCarriedBy(A) == uid, "после победы существо не в руках")
		CarryService.LoseCarried(A, "уборка после теста")
		check(waitBossHome(5), "Йети не вернулся и не уснул после боя")
		-- сила 0: поражение, существо на своей плите
		local uid2 = prepareFight(B, 2, 5)
		local lost = BattleService.Handlers.Begin(B, 5, 2)
		check(lost, "второй бой не начался: " .. table.concat(B:Notices(), "; "))
		if not lost then
			return
		end
		check(fightTo(lost, 90), "второй бой не закончился")
		check(
			lost.result == "lose",
			"при силе 0 Йети должен победить: " .. tostring(lost.result)
		)
		check(
			BossLootService.SlotItem(5, 2) == uid2,
			"после поражения существо не на месте"
		)
		check(waitBossHome(5), "Йети не вернулся после победы")
		TimeService.ResetClock()
	end
)

test(
	"Босс 5: тестовый бой владельца с Йети (/fight 5 → /win) — проснулся, подошёл до контура, бьёт, победа",
	function(A)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		local cfg = GameConfig.OwnerTest
		local ok, err = pcall(function()
			ensureDay()
			check(waitBossHome(5), "Йети не дома")
			BossLootService.Handlers.Refresh()
			local boss = BossService.Get(5) :: BossService.Boss
			OwnerTestService.Handlers.StartFight(A, 5)
			local fight = BattleService.Handlers.FightOf(A)
			check(fight ~= nil, "/fight не начал бой с Йети: " .. table.concat(A:Notices(), "; "))
			if not fight then
				return
			end
			check(
				fight.zone == 5 and fight.maxHp == cfg.FightHp,
				"бой не с Йети или HP не из OwnerTest"
			)
			check(
				waitUntil(function()
					return fight.phase == "Fight"
				end, 8),
				"Йети не проснулся"
			)
			-- игрок стоит в 30 ст. перед Йети: тот идёт к нему и встаёт так, что до контура ≤ 3.5, но не внутри тела
			local reach = Battle.Bosses[5].AttackRange + Battle.Player.Reach
			local root = A.Character and A.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local closest = math.huge
			check(
				root ~= nil
					and waitUntil(function()
						closest = BattleService.Handlers.BodyDistance(boss, root.Position)
						return closest <= reach
					end, 15),
				("Йети не подошёл на дальность удара (до контура %.1f)"):format(
					closest
				)
			)
			local swings = A:GetAttribute("BattleSwingSeq") or 0
			task.wait(3)
			check(
				(A:GetAttribute("BattleSwingSeq") or 0) > swings,
				"игрок не бьёт Йети на дальности"
			)
			check(
				BattleService.Handlers.BodyDistance(boss, root.Position) > 0,
				"игрок оказался внутри контура тела Йети"
			)
			OwnerTestService.Handlers.Win(A)
			check(fightTo(fight, 25), "бой после /win не закончился")
			check(fight.result == "win", "результат " .. tostring(fight.result))
			CarryService.LoseCarried(A, "уборка после теста")
			check(waitBossHome(5), "Йети не вернулся после тестового боя")
		end)
		TimeService.ResetClock()
		check(ok, tostring(err))
	end
)

test(
	"Тестовый режим: номер босса в /fight N — 1…10, без числа — босс OwnerTest.Zone, остальное отказ",
	function(A)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		ensureDay()
		OwnerTestService.Handlers.StartFight(A, 6) -- у босса 6 пока нет боя: отказ, бой не начат
		check(BattleService.Handlers.FightOf(A) == nil, "/fight 6 начал бой с боссом без боя")
		check(#A:Notices() > 0, "/fight 6: игрок не узнал об отказе")
		local arg = OwnerTestService.Handlers.ZoneArg
		local okEmpty, zoneEmpty = arg("")
		check(okEmpty and zoneEmpty == nil, "без числа должен быть босс по умолчанию")
		for _, n in { 1, 5, 6, 10 } do
			local ok, zone = arg(tostring(n))
			check(ok and zone == n, "/fight " .. n .. " не принят")
		end
		for _, bad in { "0", "11", "-1", "5x", "5 6", "1.5", "abc", "100" } do
			check(not (arg(bad)), "/fight " .. bad .. " принят")
		end
		check(#GameConfig.Biomes == 10, "биомов не 10: " .. #GameConfig.Biomes)
	end
)

-- ── D80: настройки игрока «Меньше вспышек» и «Меньше тряски» (Services/SettingsService) ──────────────────────────

-- Пауза, после которой ограничитель частоты настроек снова пропускает запрос (отказ — только из-за проверки).
local function settingsPause()
	task.wait(1.1 / GameConfig.RateLimits.Settings)
end

test(
	"D80 настройки: по умолчанию выкл.; профиль до D80 и испорченная запись — значения по умолчанию",
	function(A)
		check(
			ProfileTemplate.Settings.LessFlashes == false and ProfileTemplate.Settings.LessShake == false,
			"в шаблоне профиля настройки не выкл."
		)
		local settings = DataService.Settings(A)
		check(
			settings ~= nil and settings.LessFlashes == false and settings.LessShake == false,
			"новый профиль: настройки не выкл."
		)
		check(
			ProfileTemplate.Settings.Music == true and settings.Music == true and A:GetAttribute("Music") == true,
			"новый профиль: музыка не включена"
		)
		check(
			A:GetAttribute("LessFlashes") == false and A:GetAttribute("LessShake") == false,
			"при входе атрибуты LessFlashes / LessShake не выставлены"
		)
		local data = DataService.GetData(A)
		data.Settings = nil -- профиль до D80
		settings = DataService.Settings(A)
		check(
			type(data.Settings) == "table" and settings.LessFlashes == false and settings.LessShake == false,
			"профиль без Settings не получил значения по умолчанию"
		)
		data.Settings = { LessFlashes = "да", LessShake = 1, Junk = true }
		settings = DataService.Settings(A)
		check(
			settings.LessFlashes == false and settings.LessShake == false and settings.Junk == nil,
			"испорченная запись Settings не исправлена"
		)
		data.Settings = "мусор"
		check(DataService.Settings(A).LessShake == false, "Settings не таблица — не исправлено")
	end
)

test(
	"D80 настройки: переключатели пишутся в профиль и атрибуты, сохраняются после повторного входа",
	function(A, B, ctx)
		local act = SettingsService.Handlers.Action
		check(act(A, "LessFlashes", true), "«Меньше вспышек» не принято")
		check(
			DataService.GetData(A).Settings.LessFlashes == true and A:GetAttribute("LessFlashes") == true,
			"«Меньше вспышек»: профиль или атрибут не включены"
		)
		check(act(A, "LessShake", true), "«Меньше тряски» не принято")
		check(
			DataService.GetData(A).Settings.LessShake == true and A:GetAttribute("LessShake") == true,
			"«Меньше тряски»: профиль или атрибут не включены"
		)
		check(
			B:GetAttribute("LessFlashes") == false and DataService.Settings(B).LessFlashes == false,
			"настройка A попала к B"
		)
		check(act(A, "LessFlashes", false), "выключение не принято")
		check(
			DataService.GetData(A).Settings.LessFlashes == false and A:GetAttribute("LessFlashes") == false,
			"«Меньше вспышек» не выключилось"
		)
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл повторно")
		check(
			again:GetAttribute("LessFlashes") == false and again:GetAttribute("LessShake") == true,
			"после повторного входа атрибуты не из профиля"
		)
		check(
			DataService.Settings(again).LessShake == true,
			"после повторного входа «Меньше тряски» не сохранилось"
		)
	end
)

test(
	"D80 настройки: чужой ключ, не boolean, NaN и пустые аргументы — отказ, профиль не меняется",
	function(A)
		local act = SettingsService.Handlers.Action
		local bad = {
			{ "Coins", true },
			{ "coins", true },
			{ "lessflashes", true },
			{ "LessFlashes", "true" },
			{ "LessFlashes", 1 },
			{ "LessFlashes", 0 / 0 },
			{ "LessFlashes", nil },
			{ nil, true },
			{ {}, true },
			{ 1, true },
		}
		local coins = DataService.GetData(A).coins
		for _, case in bad do
			settingsPause()
			check(
				not act(A, case[1], case[2]),
				("принято: %s = %s"):format(tostring(case[1]), tostring(case[2]))
			)
			local settings = DataService.Settings(A)
			check(
				settings.LessFlashes == false and settings.LessShake == false,
				"отказ изменил настройки"
			)
			check(A:GetAttribute("LessFlashes") == false, "отказ изменил атрибут")
		end
		local data = DataService.GetData(A)
		check(data.coins == coins and data.Coins == nil, "отказ записал чужое поле профиля")
		check(not DataService.SetSetting(A, "coins", true), "DataService.SetSetting принял чужой ключ")
		check(not DataService.SetSetting(A, "LessShake", "да"), "DataService.SetSetting принял не boolean")
		settingsPause()
		check(act(A, "LessShake", true), "после отказов верный запрос не принят")
	end
)

test(
	"D80 настройки: частые запросы — не больше RateLimits.Settings в секунду",
	function(A, _B, ctx)
		local act = SettingsService.Handlers.Action
		local rate = GameConfig.RateLimits.Settings
		local sent, accepted = rate * 5, 0
		for i = 1, sent do
			if act(A, "LessShake", i % 2 == 1) then
				accepted += 1
			end
		end
		ctx.note(
			("подряд принято %d из %d (предел %d в секунду)"):format(accepted, sent, rate)
		)
		check(accepted >= 1 and accepted <= rate + 1, ("принято %d из %d подряд"):format(accepted, sent))
		check(
			A:GetAttribute("LessShake") == DataService.Settings(A).LessShake,
			"атрибут разошёлся с профилем"
		)
		settingsPause()
		check(act(A, "LessFlashes", true), "после паузы запрос не принят")
	end
)

test(
	"Настройка «Sounds»: по умолчанию вкл., выключается отдельно от музыки и сохраняется",
	function(A, B, ctx)
		local act = SettingsService.Handlers.Action
		check(
			ProfileTemplate.Settings.Sounds == true
				and DataService.Settings(A).Sounds == true
				and A:GetAttribute("Sounds") == true,
			"новый профиль: звуки не включены"
		)
		DataService.GetData(A).Settings.Sounds = nil -- профиль до этой настройки
		check(DataService.Settings(A).Sounds == true, "профиль без Sounds не получил «вкл.»")
		check(act(A, "Sounds", false), "выключение не принято")
		check(
			DataService.GetData(A).Settings.Sounds == false and A:GetAttribute("Sounds") == false,
			"профиль или атрибут не выключены"
		)
		check(
			A:GetAttribute("Music") == true and B:GetAttribute("Sounds") == true,
			"вместе со звуками A изменилась музыка или звуки B"
		)
		local userId = A.UserId
		leave(A)
		local again = TestPlayer.new("Тест_A_снова")
		again.UserId = userId
		ctx.track(again)
		check(join(again), "A не вошёл повторно")
		check(
			again:GetAttribute("Sounds") == false and again:GetAttribute("Music") == true,
			"после повторного входа настройка не из профиля"
		)
	end
)

-- Монстры зон D107 в игре (D110, D113) ─────────────────────────────────────────────────────────────────

local ZONE_MONSTER = "Z1CanopyJackalope"
local ZONE_MONSTERS = {
	ZONE_MONSTER,
	"Z1BloomtailPeafowl",
	"Z1DaisywingDragonfly",
	"Z1GlowringAmphisbaena",
	"Z1IslebackSaur",
	"Z1Glowpuff",
	"Z2CactusHippo",
	"Z2CactusCockatrice",
	"Z3BlossomKirin",
	"Z3PagodaCeratops",
	"Z3BonsaiCrab",
	"Z4MushroomToad",
	"Z4StumpChomper",
	"Z4SporeWolf",
	"Z5PeppermintBoar",
	"Z5LollipopPanther",
	"Z8FrosthornRhino",
	"Z8FrostplumePenguin",
	"Z8FrostmaneBison",
	"Z8IcespineBear",
	"Z2SolarScarab",
	"Z7CloudStag",
	"Z8CloudWhale",
	"Z9CandleWaxBeast",
	"Z10OwlGargoyle",
	"Z12GeodeBasilisk",
	"Z12CrystalLion",
}
-- В каталоге, но пока не выпадают (noDrop): новый вид ждёт здесь включения в поимку. Сейчас — никто.
local WAITING: { [string]: boolean } = {}

-- Запись реестра сейчас: Get отдаёт снимок, после каждого действия его нужно взять заново.
local function now(uid: string): any
	return ItemRegistry.Get(uid) or {}
end

test(
	"D110 рост и лицо (D111): 1.5 / 4.5 / 10.5 / 22.5 по редкости (у музея ×3 — втрое), в руках не выше 6.5 (×3 — 13.5), на постаменте и в руках не шире предела; суровое лицо у Эпического и Легендарного, золото — у Легендарного, низ на земле",
	function()
		for _, kind in ZONE_MONSTERS do
			local def = Items[kind]
			-- широкий вид упирается в предел ширины и ниже положенного роста
			local size = GameConfig.MonsterSize
			local widest = size.MaxWidth / math.max(def.size.X, def.size.Z) * def.size.Y
			local widestHand = size.HandWidth / math.max(def.size.X, def.size.Z) * def.size.Y
			local function fit(height: number): number
				return math.min(height, widest)
			end
			local visible = 0
			for _, spec in (CreatureRigs :: any)[kind].Parts do
				visible += if spec.hidden then 0 else 1
			end
			for _ in (CreatureRigs :: any)[kind].Lids or {} do -- веки (D114): по мешу сверх скелета
				visible += 1
			end
			for rarity, height in TALL do
				local tag = kind .. " " .. rarity
				local tall = math.min(height, size.HandMax[rarity], widestHand) -- в руках
				local pedestal, full =
					MonsterSize.Size(kind, rarity, "Pedestal").Y, MonsterSize.Size(kind, rarity, "Roof")
				-- на крыше — свой рост, но не шире и не глубже места (D112 п. 5): широкий павлин 21.8, стрекоза 14.5
				local roof, place = full.Y, Layout.Roof
				local want = math.min(height, roof * math.min(place.Width / full.X, place.Depth / full.Z))
				check(
					math.abs(pedestal - fit(height)) < 0.01,
					("%s: рост на постаменте %.2f"):format(tag, pedestal)
				)
				check(
					math.abs(roof - want) < 0.01,
					("%s: рост на крыше %.2f, нужен %.2f"):format(tag, roof, want)
				)
				local part = ItemFactory.Create(kind, rarity)
				local ok, err = pcall(function()
					check(
						math.abs(part.Size.Y - tall) < 0.01,
						("%s: рост %.2f, нужен %g"):format(tag, part.Size.Y, tall)
					)
					check(
						(part.Size - def.size * (tall / def.size.Y)).Magnitude < 0.01,
						tag .. ": пропорции изменились"
					)
					check(
						math.max(part.Size.X, part.Size.Z) <= GameConfig.MonsterSize.MaxWidth + 0.01,
						tag .. ": шире предела"
					)
					local look = kind
						.. (if rarity == "Epic" or rarity == "Legendary" then "Stern" else "")
						.. (if rarity == "Legendary" then "_Gold" else "")
					local meshes, bottom = 0, math.huge
					for _, d in part:GetDescendants() do
						if d:IsA("MeshPart") then
							meshes += 1
							local face = d:FindFirstChildOfClass("SurfaceAppearance")
							check(
								face and face.Name == look,
								("%s: карты %s, нужны %s"):format(
									tag,
									if face then face.Name else "нет",
									look
								)
							)
							bottom = math.min(bottom, d.Position.Y - d.Size.Y / 2)
						end
					end
					check(meshes == visible, ("%s: мешей %d из %d"):format(tag, meshes, visible))
					check(
						math.abs(bottom - (part.Position.Y - part.Size.Y / 2)) < 0.05 * tall,
						("%s: низ не на земле (%.2f)"):format(
							tag,
							bottom - (part.Position.Y - part.Size.Y / 2)
						)
					)
					-- из рук на постамент и обратно: та же модель, все детали в одном масштабе
					local before = {}
					for _, d in part:GetDescendants() do
						if d:IsA("BasePart") then
							before[d] = { size = d.Size, at = part.CFrame:PointToObjectSpace(d.Position) }
						end
					end
					ItemFactory.Resize(part, "Pedestal")
					local f = pedestal / tall
					check(
						math.abs(part.Size.Y - pedestal) < 0.01,
						tag .. ": после Resize рост " .. part.Size.Y
					)
					for d, was in before do
						check(
							(d.Size - was.size * f).Magnitude < 0.01
								and (part.CFrame:PointToObjectSpace(d.Position) - was.at * f).Magnitude < 0.01,
							tag .. ": деталь не в масштабе: " .. d.Name
						)
					end
					ItemFactory.Resize(part, "Hand")
					check(
						math.abs(part.Size.Y - tall) < 0.01,
						tag .. ": обратно в руки рост " .. part.Size.Y
					)
				end)
				part:Destroy()
				check(ok, tostring(err))
			end
		end
	end
)

test(
	"D110 путь особи: поимка → руки → постамент → инвентарь → снова вход: вид, редкость, рост и лицо сохраняются",
	function(A, _B, ctx)
		ensureDay()
		local ok, err = pcall(function()
			onPad(A)
			throwRolls(0.1, 0, 0.9)
			ThrowService.ForceItem, ThrowService.ForceRarity = ZONE_MONSTER, "Epic"
			local result = throwOnce(A, "Boom", false)
			check(
				result.itemId == ZONE_MONSTER and result.rarity == "Epic",
				("поймано не то: %s, %s"):format(tostring(result.itemId), tostring(result.rarity))
			)
			ThrowService.Shown(A)
			local uid = ItemRegistry.GetCarriedBy(A) :: string
			local entry = uid and ItemRegistry.Get(uid)
			check(
				entry and entry.itemId == ZONE_MONSTER and entry.rarity == "Epic",
				"в руках не та особь"
			)
			local pedestal = MonsterSize.Size(ZONE_MONSTER, "Epic", "Pedestal").Y
			check(math.abs(now(uid).part.Size.Y - EPIC_HAND) < 0.01, "в руках рост " .. now(uid).part.Size.Y)
			check(
				ReplicatedStorage.ItemPreviews:FindFirstChild(ZONE_MONSTER .. "Stern"),
				"нет копии сурового лица для показа"
			)
			local plot = plotOf(A)
			near(A, plot.showcases[2])
			MuseumService.Handlers.Display(A, plot, 2)
			check(
				now(uid).state == "Displayed" and now(uid).slot == 2,
				"Эпический не встал на постамент"
			)
			check(
				math.abs(now(uid).part.Size.Y - pedestal) < 0.01,
				"на постаменте рост " .. now(uid).part.Size.Y
			)
			settle()
			InventoryService.Handlers.Action(A, "Remove", uid)
			check(now(uid).state == "Stored", "не убран в инвентарь")
			settle()
			InventoryService.Handlers.Action(A, "Display", uid, 2)
			check(now(uid).state == "Displayed", "не выставлен из инвентаря")
			check(
				math.abs(now(uid).part.Size.Y - pedestal) < 0.01,
				"из инвентаря рост " .. now(uid).part.Size.Y
			)
			local record = DataService.GetData(A).items[uid]
			check(record.rarity == "Epic" and record.place == "slot", "запись профиля")
			-- снова вход: та же запись профиля, музей расставляется заново
			MuseumService.UnloadMuseum(A, plot)
			MuseumService.LoadMuseum(A, plot)
			local again = ItemRegistry.Get(uid)
			check(
				again and again.state == "Displayed" and again.rarity == "Epic",
				"после входа особи на постаменте нет"
			)
			check(math.abs(again.part.Size.Y - pedestal) < 0.01, "после входа рост " .. again.part.Size.Y)
			ctx.note(
				("Эпический Дискорог: руки, постамент, инвентарь, вход — %.1f"):format(
					pedestal
				)
			)
		end)
		ThrowService.ForceItem, ThrowService.ForceRarity = nil, nil
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"Табличка постамента: доход особи, как над экспонатом, — после выставления, замены и повторного входа",
	function(A)
		ensureDay()
		local plot = plotOf(A)
		local showcase = plot.showcases[2]
		local function make(kind: string, rarity: string, zone: number): string
			local part = ItemFactory.Create(kind, rarity)
			part.Anchored = true
			part.Parent = workspace
			local uid = ItemRegistry.CreateReward(kind, part, 1, rarity, zone)
			CarryService.RegisterMapItem(uid, part)
			check(ItemRegistry.Transition(uid, "Carried", { carrier = A }), "не в руках")
			CarryService.AttachCarried(A, uid)
			return uid
		end
		local function same(tag: string, uid: string)
			task.wait(0.1) -- место обновляет сам экспонат (PartBuilder, ChildAdded)
			local entry = now(uid)
			local income = IncomeService.Of(entry.itemId, entry.rarity, entry.zone)
			local over = entry.part:FindFirstChild("IncomeLabel"):FindFirstChildWhichIsA("TextLabel").Text
			local plate = showcase.Plaque.Text.Sub.Text
			check(
				plate == over,
				("%s: на табличке «%s», над экспонатом «%s»"):format(tag, plate, over)
			)
			check(
				plate:find("+" .. require(ReplicatedStorage.Shared.NumberFormat).Short(income), 1, true) ~= nil,
				("%s: на табличке «%s», доход особи %d"):format(tag, plate, income)
			)
		end
		check(
			IncomeService.Of(ZONE_MONSTER, "Epic", 2) ~= IncomeService.Of(ZONE_MONSTER, "Common", 1),
			"доход не зависит от особи — проверять нечего"
		)
		local epic = make(ZONE_MONSTER, "Epic", 2)
		near(A, showcase)
		MuseumService.Handlers.Display(A, plot, 2)
		check(now(epic).state == "Displayed", "Эпический не на постаменте")
		same("Эпический", epic)
		-- замена на том же месте
		local common = make(ZONE_MONSTER, "Common", 1)
		near(A, plot.chest)
		InventoryService.Handlers.StoreCarried(A, plot)
		settle()
		InventoryService.Handlers.Action(A, "Replace", common, 2)
		check(now(common).state == "Displayed" and now(epic).state == "Stored", "замена не прошла")
		same("после замены", common)
		settle()
		InventoryService.Handlers.Action(A, "Replace", epic, 2)
		same("обратно", epic)
		MuseumService.UnloadMuseum(A)
		MuseumService.LoadMuseum(A)
		same("после входа", epic)
	end
)

test(
	"D111 кража Эпического: у вора в руках рост 6.5 (у музея ×3 — 13.5), вернулся на постамент — снова свой, стоит на верху тумбы",
	function(A, B)
		ensureDay()
		local part = ItemFactory.Create(ZONE_MONSTER, "Epic")
		part.Anchored = true
		part.Parent = workspace
		local uid = ItemRegistry.CreateReward(ZONE_MONSTER, part, 1, "Epic", 1)
		local plot = plotOf(A)
		local pedestal = MonsterSize.Size(ZONE_MONSTER, "Epic", "Pedestal").Y
		local function onTop(): boolean
			local item, showcase = now(uid).part, plot.showcases[2]
			local gap = item.Position.Y - item.Size.Y / 2 - (showcase.Position.Y + showcase.Size.Y / 2)
			return math.abs(item.Size.Y - pedestal) < 0.01 and math.abs(gap) < 0.01
		end
		CarryService.RegisterMapItem(uid, part)
		check(ItemRegistry.Transition(uid, "Carried", { carrier = A }), "не в руках")
		CarryService.AttachCarried(A, uid)
		near(A, plot.showcases[2])
		MuseumService.Handlers.Display(A, plot, 2)
		check(
			now(uid).state == "Displayed" and onTop(),
			"на постаменте не свой рост или не на тумбе"
		)
		doomNight()
		rested(B)
		steal(B, A, 2)
		check(now(uid).state == "Stolen", "кража не удалась")
		check(math.abs(now(uid).part.Size.Y - EPIC_HAND) < 0.01, "у вора рост " .. now(uid).part.Size.Y)
		TheftService.OnDefeated(B)
		check(
			now(uid).state == "Displayed" and onTop(),
			"после возврата не свой рост или не на тумбе"
		)
	end
)

test(
	"D112 ноша в проходе и хранилище: плавно до 3.5 × 4 и обратно, входит в проём 11.4; из хранилища — в руки и на постамент в своём росте",
	openVault(function(A)
		ensureDay()
		local S = GameConfig.MonsterSize
		for _, kind in ZONE_MONSTERS do
			for rarity in S.Height do
				local size = MonsterSize.Size(kind, rarity, "Vault")
				check(
					size.Y <= S.VaultHeight + 0.01
						and math.max(size.X, size.Z) <= S.VaultWidth + 0.01
						and size.Y <= MonsterSize.Size(kind, rarity).Y + 0.01,
					("%s %s: в хранилище %s"):format(kind, rarity, tostring(size))
				)
			end
		end
		local plot = plotOf(A)
		local wall = plot.model:FindFirstChild("VaultBarrier") :: BasePart
		check(math.abs(wall.Size.Y - 11.4) < 0.01, "барьер двери " .. wall.Size.Y)
		local function stand(at: Vector3)
			A.Character.HumanoidRootPart.CFrame = plot.floorOrigin * CFrame.new(at)
		end
		local function hold(kind: string, rarity: string): (string, BasePart)
			local part = ItemFactory.Create(kind, rarity)
			part.Anchored = true
			part.Parent = workspace
			local uid = ItemRegistry.CreateReward(kind, part, 1, rarity, 1)
			CarryService.RegisterMapItem(uid, part)
			check(ItemRegistry.Transition(uid, "Carried", { carrier = A }), "не в руках")
			CarryService.AttachCarried(A, uid)
			return uid, part
		end
		local function above(part: BasePart): number -- низ ноши над центром персонажа
			return part.Position.Y - part.Size.Y / 2 - A.Character.HumanoidRootPart.Position.Y
		end
		-- новый Эпический, Легендарный и прежний монстр: двор → подход → хранилище → двор
		for _, spec in { { ZONE_MONSTER, "Epic" }, { "Z8CloudWhale", "Legendary" }, { TEST_ITEM, "Common" } } do
			local tag = spec[1]
			stand(SPOT.Yard)
			local uid, part = hold(spec[1], spec[2])
			local full = part.Size
			local parts = {}
			for _, d in part:GetDescendants() do
				if d:IsA("BasePart") then
					parts[d] = { size = d.Size, at = part.CFrame:PointToObjectSpace(d.Position) }
				end
			end
			local small = MonsterSize.Scale(spec[1], spec[2], "Vault") / MonsterSize.Scale(spec[1], spec[2])
			VaultService.Handlers.CarryTick()
			check(CarryService.PlaceOf(A) == "Hand" and part.Size == full, tag .. ": уменьшен во дворе")
			stand(SPOT.VaultDoor)
			VaultService.Handlers.CarryTick()
			check(CarryService.PlaceOf(A) == "Vault", tag .. ": у двери не уменьшается")
			if small < 0.9 then
				task.wait(S.ChangeSeconds / 2)
				local k = part.Size.Y / full.Y
				check(k < 0.999 and k > small + 0.001, ("%s: размер скачком (%.2f)"):format(tag, k))
			end
			task.wait(S.ChangeSeconds + 0.15)
			check(
				(part.Size - full * small).Magnitude < 0.02,
				("%s: у двери %s"):format(tag, tostring(part.Size))
			)
			check(math.abs(above(part) - 2.8) < 0.05, ("%s: низ ноши %.2f"):format(tag, above(part)))
			local top = part.Position.Y + part.Size.Y / 2 - plot.floorOrigin.Position.Y
			check(top < 11.4, ("%s: верх ноши %.2f выше проёма"):format(tag, top))
			stand(SPOT.VaultRoom)
			VaultService.Handlers.CarryTick()
			check(CarryService.PlaceOf(A) == "Vault", tag .. ": в хранилище вырос")
			if X3 and spec[2] ~= "Common" then
				-- брошен в комнате хранилища: в полный рост не помещается — лежит маленьким под потолком и не растёт (D118)
				CarryService.Drop(A)
				check(now(uid).state == "OnMap", tag .. ": в хранилище не брошен")
				for _, pause in { 0, S.ChangeSeconds + 0.1 } do
					task.wait(pause)
					check(
						(part.Size - full * small).Magnitude < 0.02,
						("%s: на полу хранилища %s"):format(tag, tostring(part.Size))
					)
				end
				local head = plot.floorOrigin:PointToObjectSpace(part.Position).Y + part.Size.Y / 2
				check(head < -4.2, ("%s: верх в хранилище %.2f"):format(tag, head))
				check(
					ItemRegistry.Transition(uid, "Carried", { carrier = A }),
					tag .. ": из хранилища не в руках"
				)
				CarryService.AttachCarried(A, uid)
			end
			stand(SPOT.Yard)
			VaultService.Handlers.CarryTick()
			task.wait(S.ChangeSeconds + 0.15)
			check(
				(part.Size - full).Magnitude < 0.02,
				("%s: после выхода %s"):format(tag, tostring(part.Size))
			)
			for d, was in parts do
				check(
					(d.Size - was.size).Magnitude < 0.02
						and (part.CFrame:PointToObjectSpace(d.Position) - was.at).Magnitude < 0.05,
					tag .. ": деталь не вернулась: " .. d.Name
				)
			end
			-- брошен, пока ещё растёт после выхода (0.25 с): на полу сразу в своём росте и дальше не меняется (D118)
			stand(SPOT.VaultDoor)
			VaultService.Handlers.CarryTick()
			task.wait(S.ChangeSeconds + 0.15)
			stand(SPOT.Yard)
			VaultService.Handlers.CarryTick()
			task.wait(S.ChangeSeconds / 2)
			check(small > 0.9 or part.Size.Y < full.Y - 0.05, tag .. ": рост уже кончился")
			CarryService.Drop(A)
			check(
				(part.Size - full).Magnitude < 0.02,
				("%s: недоросший: %s"):format(tag, tostring(part.Size))
			)
			task.wait(S.ChangeSeconds + 0.1)
			check((part.Size - full).Magnitude < 0.02, tag .. ": после броска размер меняется")
			check(ItemRegistry.Transition(uid, "Carried", { carrier = A }), tag .. ": снова не в руках")
			CarryService.AttachCarried(A, uid)
			-- брошен у двери маленьким — на полу сразу в своём росте
			stand(SPOT.VaultDoor)
			VaultService.Handlers.CarryTick()
			task.wait(S.ChangeSeconds + 0.15)
			CarryService.Drop(A)
			check(now(uid).state == "OnMap", tag .. ": не брошен")
			check((part.Size - full).Magnitude < 0.02, ("%s: на полу %s"):format(tag, tostring(part.Size)))
			ItemRegistry.Discard(uid, "тест")
			part:Destroy()
		end
		-- маленьким от двери — на постамент: там свой рост
		local uid = hold(ZONE_MONSTER, "Epic")
		stand(SPOT.VaultDoor)
		VaultService.Handlers.CarryTick()
		task.wait(S.ChangeSeconds + 0.15)
		near(A, plot.showcases[2])
		MuseumService.Handlers.Display(A, plot, 2)
		check(
			now(uid).state == "Displayed"
				and math.abs(now(uid).part.Size.Y - MonsterSize.Size(ZONE_MONSTER, "Epic", "Pedestal").Y) < 0.01,
			"на постаменте не свой рост"
		)
		check(
			VaultService.IsTight(SPOT.VaultDoor, false)
				and not VaultService.IsTight(Vector3.new(0, 3, SPOT.VaultDoor.Z), false),
			"границы подхода к двери"
		)
	end)
)

test(
	"D117 бросок монстра: набор Old — твёрдый на DropForward; X3 — не твёрдый, не в стене, не за ней, с высоты находит пол, поднимается снова",
	function(A)
		ensureDay()
		local C = GameConfig.Carry
		local base = Vector3.new(0, 700, -2600) -- вдали от мира: свой пол и свои стены
		local stage = Instance.new("Folder")
		stage.Name = "DropTestStage"
		stage.Parent = workspace
		local function block(size: Vector3, at: Vector3): Part
			local p = Instance.new("Part")
			p.Anchored = true
			p.Size = size
			p.Position = base + at
			p.Parent = stage
			return p
		end
		block(Vector3.new(90, 1, 90), Vector3.new(0, -0.5, 0))
		local root = A.Character.HumanoidRootPart
		local function toss(kind: string, rarity: string, at: Vector3, look: Vector3?): (string, BasePart)
			root.CFrame = CFrame.lookAlong(base + at, look or Vector3.new(0, 0, -1))
			local part = ItemFactory.Create(kind, rarity)
			part.Anchored = true
			part.Parent = workspace
			local uid = ItemRegistry.CreateReward(kind, part, 1, rarity, 1)
			CarryService.RegisterMapItem(uid, part)
			check(ItemRegistry.Transition(uid, "Carried", { carrier = A }), "не в руках")
			CarryService.AttachCarried(A, uid)
			CarryService.Drop(A)
			check(ItemRegistry.Get(uid) and ItemRegistry.Get(uid).state == "OnMap", kind .. ": не брошен")
			return uid, part
		end
		local function gone(uid: string, part: BasePart)
			ItemRegistry.Discard(uid, "тест")
			part:Destroy()
		end
		-- стена задета, если настоящая форма монстра (коробка корня) входит в неё глубже 0.05
		local function inside(part: BasePart, wall: Part): boolean
			local low, high = part.Position - part.Size / 2, part.Position + part.Size / 2
			local a, b = wall.Position - wall.Size / 2, wall.Position + wall.Size / 2
			return high.X > a.X + 0.05
				and low.X < b.X - 0.05
				and high.Y > a.Y + 0.05
				and low.Y < b.Y - 0.05
				and high.Z > a.Z + 0.05
				and low.Z < b.Z - 0.05
		end
		local ok, err = pcall(function()
			for _, spec in { { ZONE_MONSTER, "Epic" }, { "Z1DaisywingDragonfly", "Epic" }, { ZONE_MONSTER, "Common" } } do
				local tag = spec[1] .. " " .. spec[2]
				local uid, part = toss(spec[1], spec[2], Vector3.new(0, 3, 20))
				local at = part.Position - base
				check(
					math.abs(at.X) < 0.01 and math.abs(at.Z - (20 - C.DropForward)) < 0.01,
					("%s: на пустом месте лёг в %s"):format(tag, tostring(at))
				)
				check(math.abs(at.Y - part.Size.Y / 2) < 0.02, tag .. ": не на полу")
				check(part.CanCollide == C.DropSolid and part.CanQuery == C.DropSolid, tag .. ": твёрдость")
				-- снова в руки: коробка опять видна лучам
				check(
					ItemRegistry.Transition(uid, "Carried", { carrier = A }),
					tag .. ": второй раз не в руках"
				)
				CarryService.AttachCarried(A, uid)
				check(part.CanQuery and not part.CanCollide, tag .. ": в руках не видна лучам")
				CarryService.Drop(A)
				gone(uid, part)
				if not C.DropSolid then
					local wall = block(Vector3.new(60, 20, 2), Vector3.new(0, 10, 15)) -- в 4 стадах перед игроком
					local uid2, part2 = toss(spec[1], spec[2], Vector3.new(0, 3, 20))
					check(not inside(part2, wall), tag .. ": в стене")
					check(part2.Position.Z - base.Z > 15, tag .. ": за стеной")
					check(
						(part2.Position - root.Position).Magnitude <= C.PickupDistance,
						tag .. ": не дотянуться"
					)
					gone(uid2, part2)
					wall:Destroy()
				end
			end
			if not C.DropSolid then
				-- с крыши музея: до пола далеко, но он есть
				local uid, part = toss(ZONE_MONSTER, "Epic", Vector3.new(0, 112.8, 20))
				check(
					math.abs(part.Position.Y - base.Y - part.Size.Y / 2) < 0.02,
					"с высоты крыши не на полу"
				)
				gone(uid, part)
				-- тесный проход: не помещается — под ноги, и предмет цел
				local left = block(Vector3.new(2, 20, 90), Vector3.new(-3, 10, 0))
				local right = block(Vector3.new(2, 20, 90), Vector3.new(3, 10, 0))
				local uid2, part2 = toss(ZONE_MONSTER, "Epic", Vector3.new(0, 3, 20))
				local at = part2.Position - base
				check(
					math.abs(at.X) < 0.01 and math.abs(at.Z - 20) < 0.01,
					"в проходе не под ногами"
				)
				gone(uid2, part2)
				left:Destroy()
				right:Destroy()
				-- пандус на балкон (42 × 52.2 между стенами): ровного места нет — монстр над наклоном, а не в нём
				local ramp = Instance.new("WedgePart")
				ramp.Anchored = true
				ramp.Size = Vector3.new(15, 52.2, 42)
				ramp.CFrame = CFrame.new(base + Vector3.new(0, 26.1, 0)) * CFrame.Angles(0, math.pi, 0) -- вверх к −z
				ramp.Parent = stage
				block(Vector3.new(1, 70, 42), Vector3.new(-8, 35, 0))
				block(Vector3.new(1, 70, 42), Vector3.new(8, 35, 0))
				for _, case in
					{
						{ "Common", 0, Vector3.new(0, 0, -1) },
						{ "Common", 5, Vector3.new(1, 0, 0) },
						{ "Epic", 0, Vector3.new(0, 0, -1) },
						{ "Epic", 5, Vector3.new(0, 0, -1) },
						{ "Epic", -4, Vector3.new(1, 0, 0) },
						{ "Epic", 0, Vector3.new(0, 0, 1) },
					}
				do
					local rarity, x, look = case[1], case[2], case[3]
					local tag = ("%s на пандусе, сдвиг %d, взгляд %s"):format(
						rarity,
						x,
						tostring(look)
					)
					local uid3, part3 = toss(ZONE_MONSTER, rarity, Vector3.new(x, 26.1 + 3, 0), look)
					local spot = part3.Position - base
					local along = math.abs(part3.CFrame.LookVector.Z) > 0.5
					local half = (if along then part3.Size.Z else part3.Size.X) / 2
					local wide = (if along then part3.Size.X else part3.Size.Z) / 2
					local slope = (21 - (spot.Z - half)) * 52.2 / 42 -- высота наклона у верхнего края монстра
					local belly = spot.Y - part3.Size.Y / 2 + math.min(C.DropFit.Lift, part3.Size.Y / 2)
					check(
						belly > math.min(slope, 52.2) - 0.3,
						("%s: низ тела %.1f, наклон %.1f"):format(tag, belly, slope)
					)
					check(math.abs(spot.X) + wide < 7.6, tag .. ": в боковой стене")
					check(
						(part3.Position - root.Position).Magnitude <= C.PickupDistance,
						tag .. ": не дотянуться"
					)
					gone(uid3, part3)
				end
			end
			check(workspace:FindFirstChild("DropProbe") == nil, "осталась пробная деталь")
		end)
		stage:Destroy()
		check(ok, tostring(err))
	end
)

test(
	"D110 Легендарный новый монстр не встаёт на постамент двора: из рук, из инвентаря и заменой — отказ с причиной, особь цела",
	function(A, _B, ctx)
		ensureDay()
		local ok, err = pcall(function()
			local plot = plotOf(A)
			local crab = displayOwn(ctx, A, 1) -- для проверки замены
			onPad(A)
			throwRolls(0.1, 0, 0.9)
			ThrowService.ForceItem, ThrowService.ForceRarity = ZONE_MONSTER, "Legendary"
			local result = throwOnce(A, "Boom", false)
			check(
				result.itemId == ZONE_MONSTER and result.rarity == "Legendary",
				"пойман не Легендарный"
			)
			ThrowService.Shown(A)
			local uid = ItemRegistry.GetCarriedBy(A) :: string
			local entry = uid and ItemRegistry.Get(uid)
			check(
				entry and math.abs(now(uid).part.Size.Y - EPIC_HAND) < 0.01,
				"в руках не рост " .. EPIC_HAND
			)
			-- из рук
			near(A, plot.showcases[2])
			A:ClearSent()
			MuseumService.Handlers.Display(A, plot, 2)
			check(now(uid).state == "Carried" and ItemRegistry.GetCarriedBy(A) == uid, "ушёл из рук")
			check(not plot.showcases[2]:GetAttribute("Occupied"), "постамент занят")
			check(
				DataService.GetData(A).items[uid] == nil,
				"в профиле появилась запись постамента"
			)
			check(A:WasNotified("don't fit on pedestals"), "нет причины (из рук)")
			-- в инвентарь — можно
			near(A, plot.chest)
			InventoryService.Handlers.StoreCarried(A, plot)
			check(now(uid).state == "Stored", "не убран в инвентарь")
			settle()
			-- из инвентаря на свободный постамент и заменой
			for _, try in { { "Display", 2 }, { "Replace", 1 } } do
				A:ClearSent()
				InventoryService.Handlers.Action(A, try[1], uid, try[2])
				check(now(uid).state == "Stored", try[1] .. ": особь ушла из инвентаря")
				check(
					DataService.GetData(A).items[uid].place == "storage",
					try[1] .. ": запись профиля изменилась"
				)
				check(A:WasNotified("stand only on the roof"), try[1] .. ": нет причины")
				settle()
			end
			check(
				ItemRegistry.Get(crab).state == "Displayed",
				"замена сняла прежний экспонат"
			)
			-- запись «на постаменте» из старого профиля при входе: в инвентарь, не теряется
			local record = DataService.GetData(A).items[uid]
			MuseumService.UnloadMuseum(A, plot)
			record.place, record.slot = "slot", 2
			MuseumService.LoadMuseum(A, plot)
			local again = ItemRegistry.Get(uid)
			check(
				again and again.state == "Stored" and record.place == "storage",
				"вход: Легендарный не в инвентаре"
			)
		end)
		ThrowService.ForceItem, ThrowService.ForceRarity = nil, nil
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D112 крыша: Легендарного из инвентаря — выставить, переставить, поменять, снять, заменить; доход как на постаменте; вход возвращает на крышу",
	function(A, _B, ctx)
		ensureDay()
		local plot = plotOf(A)
		local data = DataService.GetData(A)
		-- Легендарный нового вида сразу в инвентаре игрока
		local function store(itemId: string): string
			local uid = ("roof-%s-%d"):format(itemId, #ctx.items)
			DataService.AddItem(A, uid, {
				id = itemId,
				mods = {},
				place = "storage",
				rot = 90, -- поворот с постамента на крыше не действует
				acquiredAt = os.time(),
				source = "map",
				rarity = "Legendary",
			})
			check(
				ItemRegistry.Restore(uid, itemId, A.UserId, "storage", nil, nil, "Legendary"),
				"реестр не принял " .. itemId
			)
			table.insert(ctx.items, uid)
			return uid
		end
		local function act(action: string, uid: any, slot: any)
			A:ClearSent()
			InventoryService.Handlers.Action(A, action, uid, slot)
			settle()
		end
		local function at(uid: string, slot: number?): boolean
			local entry, record = ItemRegistry.Get(uid), data.items[uid]
			if not slot then
				return entry.state == "Stored" and record.place == "storage" and record.slot == nil
			end
			return entry.state == "Displayed"
				and entry.slot == slot
				and record.place == "slot"
				and record.slot == slot
				and ItemRegistry.GetSlotItem(A.UserId, slot) == uid
		end
		local R = Layout.Roof
		local one, two, four = RoofSlots.Slot(1), RoofSlots.Slot(2), RoofSlots.Slot(4)
		local stag, crab = store("Z7CloudStag"), store("Z3BonsaiCrab")
		A:MoveTo(plot.floorOrigin.Position + Vector3.new(0, 3, -60)) -- «откуда угодно» (D46)

		-- выставить: рост крыши, низ на плите, лицом к площади, деталь — в своей папке; музей уровня 1
		act("Display", stag, one)
		check(at(stag, one), "олень не на крыше")
		local part = ItemRegistry.Get(stag).part
		local spot = plot.floorOrigin:ToObjectSpace(part.CFrame)
		check(math.abs(part.Size.Y - TALL.Legendary) < 0.05, ("рост на крыше %.2f"):format(part.Size.Y))
		-- место 21 днём: у прежнего музея — на плите крыши, у музея ×3 — на тумбе у входа высотой 7.5 (D118)
		local top = if X3 then 7.5 else R.Top + R.Pad
		local bottom = spot.Y - part.Size.Y / 2 + Layout.Size.Floor
		check(math.abs(bottom - top) < 0.05, ("низ на высоте %.2f, а не %.2f"):format(bottom, top))
		check(spot.LookVector.Z < -0.99, "смотрит не на площадь")
		check(part.Parent == plot.roofExhibits, "деталь не в папке крыши")
		local income = IncomeService.Of("Z7CloudStag", "Legendary")
		check(
			income > 0 and IncomeService.TotalFor(A.UserId) == income,
			("доход с крыши %s, ждали %s"):format(
				tostring(IncomeService.TotalFor(A.UserId)),
				tostring(income)
			)
		)
		check(MuseumService.SlotCount(A) == 6, "места крыши попали в число мест музея")

		-- занятое место, поворот, перестановка и обмен
		act("Display", crab, one)
		check(at(crab, nil) and at(stag, one), "второй встал на занятое место")
		act("Display", crab, two)
		check(at(crab, two), "краб не на месте 2")
		act("Rotate", stag)
		check(
			A:WasNotified("always face the square")
				and data.items[stag].rot == 90
				and plot.floorOrigin:VectorToObjectSpace(part.CFrame.LookVector).Z < -0.99,
			"на крыше повернулся"
		)
		act("Move", stag, four)
		check(at(stag, four) and ItemRegistry.GetSlotItem(A.UserId, one) == nil, "олень не на месте 4")
		act("Move", stag, two)
		check(at(stag, two) and at(crab, four), "обмен на крыше не прошёл")
		act("Move", stag, 1)
		check(
			at(stag, two) and A:WasNotified("stand only on the roof"),
			"с крыши ушёл на постамент"
		)

		-- замена и снятие
		act("Remove", crab)
		check(at(crab, nil) and ItemRegistry.GetSlotItem(A.UserId, four) == nil, "краб не снят")
		act("Replace", crab, two)
		check(at(crab, two) and at(stag, nil), "замена на крыше не прошла")
		check(#plot.roofExhibits:GetChildren() == 1, "лишние детали на крыше")

		-- вход в игру: крыша на месте; не Легендарный с записью «на крыше» — в инвентарь
		local frog = displayOwn(ctx, A, 1, "Z4MushroomToad")
		MuseumService.UnloadMuseum(A)
		check(
			#plot.roofExhibits:GetChildren() == 0,
			"после выхода на крыше остался монстр"
		)
		data.items[frog].slot = one
		MuseumService.LoadMuseum(A)
		check(at(crab, two) and at(stag, nil), "вход: крыша не восстановлена")
		check(at(frog, nil), "вход: не Легендарный остался на крыше")
	end
)

test(
	"D112 крыша: отказ — не Легендарный, поддельный uid, чужой, неверное место, из рук, ночь",
	function(A, B, ctx)
		ensureDay()
		local plot = plotOf(A)
		local one = RoofSlots.Slot(1)
		local function refused(player: any, message: string)
			check(ItemRegistry.GetSlotItem(player.UserId, one) == nil, message .. ": место занято")
			check(#plotOf(player).roofExhibits:GetChildren() == 0, message .. ": деталь на крыше")
			settle()
		end
		-- не Легендарный: из инвентаря и с постамента
		local frog = displayOwn(ctx, A, 1, "Z4MushroomToad")
		A:ClearSent()
		InventoryService.Handlers.Action(A, "Move", frog, one)
		check(
			A:WasNotified("Only Legendary monsters") and ItemRegistry.Get(frog).slot == 1,
			"Обычный ушёл с постамента на крышу"
		)
		refused(A, "перестановка Обычного")
		InventoryService.Handlers.Action(A, "Remove", frog)
		settle()
		for _, action in { "Display", "Replace" } do
			A:ClearSent()
			InventoryService.Handlers.Action(A, action, frog, one)
			check(
				A:WasNotified("Only Legendary monsters") and ItemRegistry.Get(frog).state == "Stored",
				action .. ": Обычный не отклонён"
			)
			refused(A, action .. " Обычного")
		end
		-- Легендарный A: поддельные uid, чужой игрок, неверные места
		local stag = "roof-stag"
		DataService.AddItem(A, stag, {
			id = "Z7CloudStag",
			mods = {},
			place = "storage",
			rot = 0,
			acquiredAt = os.time(),
			source = "map",
			rarity = "Legendary",
		})
		ItemRegistry.Restore(stag, "Z7CloudStag", A.UserId, "storage", nil, nil, "Legendary")
		table.insert(ctx.items, stag)
		for _, forged in { "не-uid", 42 :: any, {} :: any, string.rep("x", 100) } do
			InventoryService.Handlers.Action(A, "Display", forged, one)
			refused(A, "поддельный uid")
		end
		InventoryService.Handlers.Action(B, "Display", stag, one)
		check(ItemRegistry.Get(stag).owner == A.UserId, "особь A сменила владельца")
		refused(B, "чужая особь")
		for _, slot in { 0, 25, 21.5, 0 / 0, math.huge, "21" :: any } do
			InventoryService.Handlers.Action(A, "Display", stag, slot)
			check(ItemRegistry.Get(stag).state == "Stored", "неверное место " .. tostring(slot))
			settle()
		end
		-- Судная ночь: крыша закрыта, как постаменты
		local ok, err = pcall(function()
			TimeService.SkipTo("Preparation", -5)
			InventoryService.Handlers.Action(A, "Display", stag, one)
			refused(A, "ночь")
		end)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		check(ok, tostring(err))
		InventoryService.Handlers.Action(A, "Display", stag, one)
		check(ItemRegistry.GetSlotItem(A.UserId, one) == stag, "днём не выставлен")
		check(#plot.roofExhibits:GetChildren() == 1, "нет детали на крыше")
	end
)

-- Кража с крыши (D112, вариант «в»): у A на крыше Легендарный itemId, ночь открыта. Возвращает uid, место и точку.
local function roofNight(A: any, ctx: any, itemId: string): (string, number, BasePart)
	ensureDay()
	local uid, slot = ("theft-%s"):format(itemId), RoofSlots.Slot(1)
	DataService.AddItem(A, uid, {
		id = itemId,
		mods = {},
		place = "storage",
		rot = 0,
		acquiredAt = os.time(),
		source = "map",
		rarity = "Legendary",
	})
	ItemRegistry.Restore(uid, itemId, A.UserId, "storage", nil, nil, "Legendary")
	table.insert(ctx.items, uid)
	InventoryService.Handlers.Action(A, "Display", uid, slot)
	check(ItemRegistry.Get(uid).state == "Displayed", "не выставлен на крышу")
	settle()
	return uid, slot, plotOf(A).roofSpots[slot]
end

-- Вор на крыше у точки spot.
local function onRoofAt(player: any, spot: BasePart)
	player:MoveTo(spot.Position + Vector3.new(4, 0.5, 0))
end

test(
	"D125 «Display» на крыше из рук: места 22–24, стоя на крыше; далеко, не с крыши, место 21, занято, не Легендарный, чужой, под замком — отказ",
	function(A, B, ctx)
		ensureDay()
		local plot, data = plotOf(A), DataService.GetData(A)
		local display, replace = MuseumService.Handlers.Display, InventoryService.Handlers.ReplaceCarried
		local two, three, four = RoofSlots.Slot(2), RoofSlots.Slot(3), RoofSlots.Slot(4)
		for index = 1, RoofSlots.Count do
			local spot = plot.roofSpots[RoofSlots.Slot(index)]
			local prompt = spot:FindFirstChild("DisplayPrompt") :: ProximityPrompt?
			check((prompt ~= nil) == (index > 1), "подсказка «Display» у места " .. index)
			check(spot:FindFirstChild("ReplacePrompt") == nil, "«Replace» у места крыши " .. index)
			if prompt and X3 then
				check(prompt.MaxActivationDistance == 49.5, "дальность " .. prompt.MaxActivationDistance)
			end
		end
		local uid = carry(ctx, A, "Z7CloudStag", "Legendary")
		local function refused(player: any, item: string, slot: number, tag: string)
			display(player, plot, slot)
			check(
				ItemRegistry.GetCarriedBy(player) == item and DataService.GetData(player).items[item] == nil,
				tag .. ": ушёл из рук"
			)
			settle()
		end
		-- у точки места, но не на крыше: над двором; на крыше, но у другого конца крыла
		local at = plot.floorOrigin:PointToObjectSpace(plot.roofSpots[two].Position)
		A:MoveTo(plot.floorOrigin * Vector3.new(math.sign(at.X) * (if X3 then 46.6 else 14), at.Y, at.Z))
		check(
			not MuseumSpace.OnRoof(plot, A.Character.PrimaryPart.Position),
			"точка над двором — на крыше"
		)
		refused(A, uid, two, "не с крыши")
		onRoofAt(A, plot.roofSpots[four])
		refused(A, uid, two, "далеко")
		onRoofAt(A, plot.roofSpots[RoofSlots.Slot(1)])
		refused(A, uid, RoofSlots.Slot(1), "место 21")
		onRoofAt(B, plot.roofSpots[two])
		refused(B, carry(ctx, B, "Z7CloudStag", "Legendary"), two, "чужой")
		onRoofAt(A, plot.roofSpots[two])
		local ok, err = pcall(function()
			TimeService.SkipTo("Preparation", -5)
			refused(A, uid, two, "под замком")
			check(
				A:WasNotified("put your monster in the chest"),
				"под замком не сказано, куда деть монстра"
			)
		end)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		check(ok, tostring(err))

		A:ClearSent()
		display(A, plot, two)
		local entry = ItemRegistry.Get(uid) :: any
		check(entry.state == "Displayed" and entry.slot == two, "не встал на место 22")
		check(data.items[uid].place == "slot" and data.items[uid].slot == two, "нет записи места")
		check(ItemRegistry.GetCarriedBy(A) == nil and countUid(uid) == 1, "руки заняты или дубль")
		local want = RoofSlots.Frame(two, plot.floorOrigin, entry.part.Size.Y, plot.side)
		check(
			entry.part.Parent == plot.roofExhibits and (entry.part.Position - want.Position).Magnitude < 0.05,
			"стоит не на плите 22"
		)
		check(math.abs(entry.part.Size.Y - TALL.Legendary) < 0.05, "на крыше не свой рост")
		check(A:WasNotified("Museum.RoofDisplayed"), "не та строка: " .. table.concat(A:Notices(), "; "))
		settle()

		local second = carry(ctx, A, "Z7CloudStag", "Legendary")
		refused(A, second, two, "занято")
		replace(A, plot, two, { slot = two, old = uid, uid = second })
		check(ItemRegistry.GetSlotItem(A.UserId, two) == uid, "«Replace» с рук на крыше")
		settle()
		onRoofAt(A, plot.roofSpots[three])
		display(A, plot, three)
		check(ItemRegistry.GetSlotItem(A.UserId, three) == second, "не встал на место 23")
		settle()
		onRoofAt(A, plot.roofSpots[four])
		refused(A, carry(ctx, A, "Z1CanopyJackalope", "Epic"), four, "Эпический")
		check(A:WasNotified("Only Legendary monsters"), "Эпический: не та причина")
	end
)

test(
	"D112 кража с крыши: 3 с у точки, доставка вору, метка и сообщения хозяину, лимит; монстр крыши не толкает; на лестнице — на опоре",
	function(A, B, ctx)
		local uid, slot, spot = roofNight(A, ctx, "Z7CloudStag")
		local plot = plotOf(A)
		local name = Loc.Name(Items.Z7CloudStag.displayName)
		check(spot:GetAttribute("Occupied") == true, "точка не занята")
		check(not ItemRegistry.Get(uid).part.CanCollide, "монстр на крыше толкает игроков")
		local prompt = spot:FindFirstChild("StealPrompt")
		check(
			prompt and prompt.HoldDuration == GameConfig.Theft.HoldSeconds,
			"нет подсказки «Украсть» 3 с"
		)
		doomNight()
		-- вор на середине лестницы — на опоре, а не летит (MoveGuard видит её, D118); корень
		-- настоящего игрока на этом наклоне — в 4.8 над плитой (замер в Play)
		local ramp = plot.model.RoofAccess.Ramp
		B:MoveTo((ramp.CFrame * CFrame.new(0, ramp.Size.Y / 2, 0)).Position + Vector3.new(0, 4.8, 0))
		local gap = MoveGuard.Gap(B)
		check(
			gap ~= nil and gap < MoveGuard.HoverLimit(B),
			"на лестнице — как в полёте: " .. tostring(gap)
		)
		onRoofAt(B, spot)
		TheftService.Handlers.Begin(B, plot, slot)
		check(
			ItemRegistry.Get(uid).state == "Lifting",
			"кража с крыши не началась: " .. table.concat(B:Notices(), "; ")
		)
		check(A:WasNotified(Loc.Msg("Theft.Started", name)), "хозяин не узнал о воре на крыше")
		check(B:GetAttribute("ThiefOf") == A.UserId, "нет метки над вором")
		task.wait(GameConfig.Theft.HoldSeconds + 0.1)
		TheftService.Handlers.Complete(B, plot, slot)
		local entry = ItemRegistry.Get(uid)
		check(entry.state == "Stolen" and entry.carrier == B, "Легендарный не у вора")
		check(spot:GetAttribute("Occupied") == false, "место на крыше не опустело")
		check(entry.part.Size.Y <= GameConfig.MonsterSize.HandMax.Legendary + 0.05, "в руках рост крыши")
		check(
			A:WasNotified(Loc.Msg("Theft.TookFromRoof", name)),
			"нет сообщения «унёс с крыши»"
		)
		deliverHome(B)
		local after = ItemRegistry.Get(uid)
		check(
			after and after.state == "Stored" and after.owner == B.UserId,
			"после доставки не у вора"
		)
		check(
			DataService.GetData(A).items[uid] == nil,
			"у хозяина осталась запись — дубль"
		)
		check(DataService.GetData(B).items[uid].rarity == "Legendary", "редкость потерялась")
		check(B:GetAttribute("ThiefOf") == nil, "метка осталась после доставки")
		check(countUid(uid) == 0 and #plot.roofExhibits:GetChildren() == 0, "в мире осталась деталь")
		check(
			DataService.GetStat(B, "theftEvent") ~= nil and DataService.GetStat(A, "lossEvent") ~= nil,
			"лимит одной кражи за ночь не записан"
		)
	end
)

test(
	"D118 бросок с лестницы на крышу: монстр падает на пол под ней, а не повисает — оба набора, вдоль и поперёк лестницы",
	function(A, _, ctx)
		ensureDay()
		local access = plotOf(A).model.RoofAccess
		local ramp = access.Ramp
		local solid = 0
		for _, d in access:GetDescendants() do
			if d:HasTag(RoofAccessService.LadderTag) then
				solid += 1
				check(
					d == ramp or d.Name == "Guard",
					d.Name .. ": не деталь лестницы, а с её тегом"
				)
			end
		end
		check(solid == 3, "деталей лестницы с тегом " .. solid)
		local middle = (ramp.CFrame * CFrame.new(0, ramp.Size.Y / 2, 0)).Position + Vector3.new(0, 4.8, 0)
		local up = ramp.CFrame.LookVector
		local along = Vector3.new(up.X, 0, up.Z).Unit
		for _, look in { along, -along, Vector3.new(along.Z, 0, -along.X) } do
			for _, rarity in { "Common", "Epic" } do
				A.Character.HumanoidRootPart.CFrame = CFrame.lookAlong(middle, look)
				local part = ItemFactory.Create(ZONE_MONSTER, rarity)
				part.Anchored = true
				part.Parent = workspace
				local uid = ItemRegistry.CreateReward(ZONE_MONSTER, part, 1, rarity, 1)
				CarryService.RegisterMapItem(uid, part)
				check(ItemRegistry.Transition(uid, "Carried", { carrier = A }), "не в руках")
				CarryService.AttachCarried(A, uid)
				CarryService.Drop(A)
				local entry = ItemRegistry.Get(uid)
				check(entry ~= nil and entry.state == "OnMap", rarity .. ": не брошен")
				-- под самым низом монстра — пол музея или двора, твёрдый и не лестница
				local params = RaycastParams.new()
				params.FilterType = Enum.RaycastFilterType.Exclude
				params.FilterDescendantsInstances = { part, A.Character }
				params.RespectCanCollide = true
				local low = part.Position - Vector3.new(0, part.Size.Y / 2 - 0.5, 0)
				local hit = workspace:Raycast(low, Vector3.new(0, -1, 0), params)
				check(
					hit ~= nil and not hit.Instance:HasTag(RoofAccessService.LadderTag),
					("%s: под монстром не пол, а %s"):format(
						rarity,
						if hit then hit.Instance:GetFullName() else "пусто"
					)
				)
				-- лежит прямо на нём (у нетвёрдого на наклоне — не выше DropFit.Rise). Пол — и сама крыша: у набора Old она
				-- в шаге от середины лестницы
				local carry = GameConfig.Carry
				local gap = low.Y - 0.5 - hit.Position.Y
				local most = if carry.DropSolid then 0.1 else carry.DropFit.Rise + 0.1
				check(gap > -0.1 and gap <= most, ("%s: над полом на %.2f"):format(rarity, gap))
				ctx.note(
					("%s: на «%s», пол %.1f от пола лестницы, над ним %.2f"):format(
						rarity,
						hit.Instance.Name,
						hit.Position.Y - (middle.Y - 4.8),
						gap
					)
				)
				ItemRegistry.Discard(uid, "тест")
				part:Destroy()
			end
		end
	end
)

test(
	"D125 «Drop»: никто не поднял — монстр снова в инвентаре бросившего; поднял другой — монстр его, ни таймер, ни выход бросившего не трогают; бросивший вышел — в его инвентаре; положить некуда — тоже",
	function(A, B, ctx)
		ensureDay()
		local cfg = GameConfig.Spawn
		local despawn, blink = cfg.LooseDespawnTime, cfg.LooseBlinkTime
		local ok, err = pcall(function()
			-- uid — у player в инвентаре, один на сервере; окно и строка — сразу
			local function back(player: any, uid: string, why: string)
				local entry, record = ItemRegistry.Get(uid), DataService.GetData(player).items[uid]
				check(
					entry and entry.state == "Stored" and entry.owner == player.UserId and entry.rarity == "Epic",
					why .. ": в реестре не хранимый"
				)
				check(record and record.place == "storage" and record.rarity == "Epic", why .. ": нет записи")
				check(countUid(uid) == 0, why .. ": остался в мире")
				local listed = false
				for _, row in lastSent(player, Remotes.Names.InventoryChanged) or {} do
					listed = listed or row.uid == uid
				end
				check(listed, why .. ": в окне инвентаря его нет")
				check(player:WasNotified("Inventory.Back"), why .. ": нет строки")
			end
			-- под игроком пустота (подставные игроки стоят высоко над картой)
			local fallen = carry(ctx, A, TEST_ITEM, "Epic")
			A:ClearSent()
			CarryService.Drop(A)
			back(A, fallen, "под игроком пустота")
			settle()
			local lost = carry(ctx, A, TEST_ITEM, "Epic")
			A:ClearSent();
			(ItemRegistry.Get(lost) :: any).part:Destroy()
			check(
				waitUntil(function()
					return DataService.HasItem(A, lost)
				end, 2),
				"деталь ноши пропала — монстр потерян"
			)
			back(A, lost, "деталь пропала")

			cfg.LooseDespawnTime, cfg.LooseBlinkTime = 1, 0.5
			local chest = plotOf(A).chest
			near(A, chest)
			settle()
			local first = carry(ctx, A, TEST_ITEM, "Epic")
			CarryService.Drop(A)
			local lying = ItemRegistry.Get(first)
			check(
				lying and lying.state == "OnMap" and lying.droppedBy == A and not DataService.HasItem(A, first),
				"монстр не на полу или реестр не помнит, кто бросил"
			)
			A:ClearSent()
			check(
				waitUntil(function()
					return DataService.HasItem(A, first)
				end, 4),
				"никто не поднял — монстр не вернулся"
			)
			back(A, first, "никто не поднял")

			-- А бросил, Б поднял, А вышел — монстр один, у Б
			settle()
			local taken = carry(ctx, A, TEST_ITEM, "Epic")
			CarryService.Drop(A)
			B:MoveTo((ItemRegistry.Get(taken) :: any).part.Position + Vector3.new(0, 0, -3))
			CarryService.Handlers.Pickup(B, taken)
			local held = ItemRegistry.Get(taken)
			check(
				held and held.carrier == B and held.droppedBy == nil,
				"Б не поднял или запись о бросившем осталась"
			)
			task.wait(1.4) -- прежний таймер уже кончился бы
			check(
				ItemRegistry.GetCarriedBy(B) == taken and not DataService.HasItem(A, taken),
				"таймер бросившего забрал монстра у Б"
			)
			settle()
			local left = carry(ctx, A, TEST_ITEM, "Epic") -- лежит, когда А выходит
			CarryService.Drop(A)
			local userA, userB = A.UserId, B.UserId
			leave(A)
			check(ItemRegistry.GetCarriedBy(B) == taken, "выход А забрал монстра у Б")
			check(
				ItemRegistry.Get(left) == nil and countUid(left) == 0,
				"брошенный остался после выхода бросившего"
			)
			leave(B)
			for userId, uids in { [userA] = { fallen, lost, first, left }, [userB] = { taken } } do
				local again = TestPlayer.new("Тест_снова")
				again.UserId = userId
				ctx.track(again)
				check(join(again), "повторный вход не удался")
				for _, uid in uids do
					local entry = ItemRegistry.Get(uid)
					check(
						entry and entry.state == "Stored" and entry.owner == userId,
						"монстра нет у своего хозяина"
					)
				end
				check(DataService.CountItems(again) == #uids, "лишний монстр в профиле")
			end
		end)
		cfg.LooseDespawnTime, cfg.LooseBlinkTime = despawn, blink
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D112 кража с крыши: срыв, проигрыш, бросок, выход вора — Легендарный на своём месте; выход хозяина — остаётся в его профиле",
	function(A, B, ctx)
		local uid, slot, spot = roofNight(A, ctx, "Z3BonsaiCrab")
		local plot = plotOf(A)
		doomNight()
		local function home(when: string)
			local entry = ItemRegistry.Get(uid)
			check(
				entry.state == "Displayed" and entry.slot == slot and entry.owner == A.UserId,
				when .. ": не на месте"
			)
			local part = entry.part
			check(
				part.Parent == plot.roofExhibits and not part.CanCollide,
				when .. ": деталь не на крыше"
			)
			check(
				math.abs(part.Size.X - TALL.Legendary) < 0.1 or math.abs(part.Size.Y - TALL.Legendary) < 0.1,
				when .. ": рост не крыши"
			)
			check(spot:GetAttribute("Occupied") == true, when .. ": точка не занята")
			check(B:GetAttribute("ThiefOf") == nil, when .. ": метка осталась")
			check(countUid(uid) == 1, when .. ": дубль")
		end
		local function take()
			task.wait(0.3)
			rested(B)
			onRoofAt(B, spot)
			TheftService.Handlers.Begin(B, plot, slot)
			task.wait(GameConfig.Theft.HoldSeconds + 0.1)
			TheftService.Handlers.Complete(B, plot, slot)
			check(ItemRegistry.Get(uid).state == "Stolen", "не украден: " .. table.concat(B:Notices(), "; "))
		end
		onRoofAt(B, spot)
		TheftService.Handlers.Begin(B, plot, slot)
		TheftService.Handlers.Cancel(B)
		home("отпустил кнопку")
		take()
		TheftService.OnDefeated(B)
		home("проиграл")
		check(
			A:WasNotified(Loc.Msg("Theft.BackOnRoof", Loc.Name(Items.Z3BonsaiCrab.displayName))),
			"нет «вернулся на крышу»"
		)
		take()
		CarryService.Drop(B)
		home("бросил")
		take()
		TheftService.OnPlayerLeaving(B)
		home("вор вышел")
		check(next(DataService.GetData(B).items) == nil, "у вора осталась запись")
		take()
		TheftService.OnPlayerLeaving(A)
		check(
			ItemRegistry.Get(uid) == nil and countUid(uid) == 0,
			"хозяин вышел: добыча осталась в мире"
		)
		local record = DataService.GetData(A).items[uid]
		check(
			record and record.place == "slot" and record.slot == slot,
			"хозяин вышел: запись не на крыше"
		)
		check(
			B:GetAttribute("ThiefOf") == nil and ItemRegistry.GetCarriedBy(B) == nil,
			"хозяин вышел: вор с добычей"
		)
	end
)

test(
	"D112 кража с крыши: отказ — днём, снаружи, со двора, с балкона, далеко, без удержания, своё, пустое место",
	function(A, B, ctx)
		local uid, slot, spot = roofNight(A, ctx, "Z2CactusHippo")
		local plot = plotOf(A)
		local function refused(when: string)
			check(ItemRegistry.Get(uid).state == "Displayed", when .. ": кража началась")
			check(B:GetAttribute("ThiefOf") == nil, when .. ": метка без кражи")
			rested(B)
			settle()
		end
		local function at(x: number, y: number, z: number)
			B:MoveTo(plot.floorOrigin * Vector3.new(x, y - Layout.Size.Floor, z))
		end
		onRoofAt(B, spot)
		TheftService.Handlers.Begin(B, plot, slot)
		refused("днём")
		doomNight()
		-- высоты от земли, x — от оси музея; место 21 — со стороны тумбы участка (RoofSlots.Side), иначе отказ был бы просто
		-- «далеко»
		local side = RoofSlots.Side(plot.side)
		local x, z = Layout.Roof.Places[1].X * side, Layout.Roof.Places[1].Z
		local outer = (Layout.Roof.Outer + 2) * side
		local roof, balcony = if X3 then 112.8 else 39, if X3 then 59.4 else 22
		check(
			MuseumSpace.OnRoof(plot, plot.floorOrigin * Vector3.new(x, roof - Layout.Size.Floor, z)),
			"точка не на крыше"
		)
		-- near — точка в пределах досягаемости: отказ «только с крыши», а не «далеко»; у музея ×3 до места с балкона не
		-- достать, достаёт только прыжок с него (66 от земли, до точки 46.3 из 49.5)
		for _, case in
			{
				{ "снаружи у стены", outer, roof, z, true },
				{ "снаружи на земле", outer, 3, z, false },
				{ "над двором", (if X3 then 46.6 else 14) * side, roof, z, true },
				{ "с балкона под крышей", x, balcony, z, not X3 },
				{ "в прыжке с балкона", x, if X3 then 66 else balcony, z, true },
				{ "с другого крыла", -x, roof, z, false },
			} :: { { any } }
		do
			at(case[2], case[3], case[4])
			B:ClearSent()
			TheftService.Handlers.Begin(B, plot, slot)
			local why = table.concat(B:Notices(), "; ")
			check(
				B:WasNotified("You can snatch this only from the roof") == case[5],
				("%s: не та причина отказа: %s"):format(case[1], why)
			)
			refused(case[1])
		end
		-- Triggered без начала удержания и раньше трёх секунд
		onRoofAt(B, spot)
		TheftService.Handlers.Complete(B, plot, slot)
		refused("без удержания")
		TheftService.Handlers.Begin(B, plot, slot)
		task.wait(1)
		TheftService.Handlers.Complete(B, plot, slot)
		refused("за 1 с")
		-- начал на крыше, к концу удержания — снаружи
		TheftService.Handlers.Begin(B, plot, slot)
		task.wait(GameConfig.Theft.HoldSeconds + 0.1)
		at(outer, roof, z)
		TheftService.Handlers.Complete(B, plot, slot)
		refused("ушёл с крыши")
		-- своё и пустое место
		onRoofAt(A, spot)
		TheftService.Handlers.Begin(A, plot, slot)
		refused("хозяин у себя")
		local empty = RoofSlots.Slot(2)
		onRoofAt(B, plot.roofSpots[empty])
		TheftService.Handlers.Begin(B, plot, empty)
		check(TheftService.Current(B) == nil, "кража с пустого места")
		refused("пустое место")
	end
)

-- D123: лестница на крышу, подписи плит, закрытие музея на Судную ночь, строки места 21 ─────────────────────────────

-- Точки музея в осях участка (корень над полом первого этажа), вписаны нарочно, как SPOT.
local CLIMB = if X3
	then {
		Middle = V3(45, 81, 91.1), -- середина лестницы на крышу
		Top = V3(41.8, 98, 103), -- под самым верхом: выше зала, но ещё не крыша
		Wing = V3(-83, 108.6, 141.7), -- крыло крыши
		BossPad = V3(0, 108.6, 162),
		Porch = V3(0, 3, -14), -- у ворот снаружи
	}
	else {
		Middle = V3(15, 29, 30.4),
		Top = V3(14, 33.5, 34),
		Wing = V3(-27.6, 37.6, 47.2),
		BossPad = V3(0, 37.6, 54),
		Porch = V3(0, 3, -5),
	}

-- Стоит ли игрок за дверью музея plot: у точки DoorEject, не дальше 4 по x, лицом к музею.
local function putOut(plot: PlotService.Plot, player: any): boolean
	local at = plot.floorOrigin:ToObjectSpace(player.Character.PrimaryPart.CFrame)
	return math.abs(at.X) <= 4.05
		and math.abs(at.Y - 3) < 0.05
		and math.abs(at.Z - (if X3 then -9.9 else -4.3)) < 0.05
		and at.LookVector.Z > 0.99
end

test(
	"D123 лестница на крышу: стоит всегда, твёрдая и закреплённая, табличка с двух сторон; подпись плиты — пока на ней никого",
	function(A, B, ctx)
		ensureDay()
		local plot = plotOf(A)
		local access = plot.model.RoofAccess
		local place = access.Ramp.CFrame
		local function standing(when: string)
			local solid = 0
			for _, d in access:GetDescendants() do
				if d:HasTag(RoofAccessService.LadderTag) then
					solid += 1
					check(
						d.Anchored and d.CanCollide and d.CanQuery,
						when .. ": не твёрдая деталь " .. d.Name
					)
				end
			end
			check(solid == 3 and access.Ramp.CFrame == place, when .. ": лестница не на месте")
		end
		local function labels(when: string, taken: { [any]: boolean })
			for _, spot in { 21, 22, 23, 24, RoofAccessService.Boss } do
				local want = not taken[spot]
				check(
					waitUntil(function()
						return (access:FindFirstChild("SpotLabel" .. spot) ~= nil) == want
					end, 1),
					("%s: подпись места %s %s"):format(
						when,
						spot,
						if want then "не видна" else "видна под монстром"
					)
				)
			end
		end
		local lines = 0
		for _, gui in access.RoofSign:GetChildren() do
			lines += if gui:FindFirstChildOfClass("TextLabel").Text == "TO THE ROOF ↑" then 1 else 0
		end
		check(lines == 2, "надпись таблички не с двух сторон")
		check(
			access.SpotLabel21:FindFirstChildWhichIsA("TextLabel", true).Text
				== (if X3 then "RAID NIGHT SPOT" else "LEGENDARY SPOT"),
			"подпись места 21"
		)
		check(
			access.SpotLabel22:FindFirstChildWhichIsA("TextLabel", true).Text == "LEGENDARY SPOT",
			"подпись места 22"
		)
		check(
			access.SpotLabelBoss:FindFirstChildWhichIsA("TextLabel", true).Text == "BOSS SPOT",
			"подпись места босса"
		)
		standing("день")
		labels("пустая крыша", {})

		-- место 21: днём монстр у входа — плита пуста, под замком он на ней; украден — снова пуста
		local uid, slot, spot = roofNight(A, ctx, "Z7CloudStag")
		local atGate = if X3 then {} else { [slot] = true }
		labels("место 21 днём", atGate)
		TimeService.SkipTo("Preparation", -1)
		standing("подготовка")
		labels("место 21 в подготовку", { [slot] = true })
		doomNight()
		standing("Судная ночь")
		onRoofAt(B, spot)
		TheftService.Handlers.Begin(B, plot, slot)
		task.wait(GameConfig.Theft.HoldSeconds + 0.1)
		TheftService.Handlers.Complete(B, plot, slot)
		check(ItemRegistry.Get(uid).state == "Stolen", "не украден: " .. table.concat(B:Notices(), "; "))
		labels("украден", {})
		TheftService.OnDefeated(B)
		labels("вернулся", { [slot] = true })
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		standing("утро")
		labels("утро", atGate)
		settle()
		InventoryService.Handlers.Action(A, "Move", uid, 22)
		labels("место 22 днём", { [22] = true })
		settle()
		InventoryService.Handlers.Action(A, "Remove", uid)
		labels("снят", {})

		local record = DataService.Throw(A)
		record.bosses.Z1, record.roof = 1, 1
		RoofBossService.Show(A)
		check(
			waitUntil(function()
				return plot.model:FindFirstChild(RoofBossService.Name) ~= nil
			end, 10),
			"босс не встал на крышу"
		)
		labels("босс на крыше", { [RoofAccessService.Boss] = true })
		RoofBossService.Hide(A)
		record.bosses.Z1, record.roof = nil, nil
		labels("босс ушёл", {})
	end
)

test(
	"D123 закрытие музея: с началом Судной ночи чужие из зала, хранилища, с лестницы и крыши — за дверью, порознь; ноша цела; хозяин, летящий и занятый поимкой — на месте",
	function(A, B, ctx)
		local C = TestPlayer.new("Тест_C")
		ctx.track(C)
		check(join(C), "C не вошёл")
		local plot = plotOf(A)
		local line = "Raid Night! Visitors are out"
		local function at(player: any, spot: Vector3)
			player:MoveTo(plot.floorOrigin * spot)
			player:ClearSent()
		end
		local function stays(player: any, spot: Vector3, when: string)
			local root = player.Character.PrimaryPart
			check((root.Position - plot.floorOrigin * spot).Magnitude < 0.05, when .. ": не на месте")
			check(not player:WasNotified(line), when .. ": лишняя строка")
		end
		TimeService.SkipTo("Preparation", -1)
		at(B, SPOT.Yard)
		local uid = carry(ctx, B)
		for index, case in
			{
				{ "зал", SPOT.Yard, SPOT.Yard },
				{ "верх лестницы и крыло крыши", CLIMB.Top, CLIMB.Wing },
				{ "лестница и площадка босса", CLIMB.Middle, CLIMB.BossPad },
				{ "хранилище и спуск в него", SPOT.VaultRoom, SPOT.VaultStair },
			} :: { { any } }
		do
			if index > 1 then
				TimeService.SkipTo("Preparation", -1)
			end
			at(A, SPOT.SideHall)
			at(B, case[2])
			at(C, case[3])
			doomNight()
			for _, player in { B, C } do
				check(putOut(plot, player), case[1] .. ": " .. player.Name .. " не за дверью")
				check(player:WasNotified(line), case[1] .. ": нет строки у " .. player.Name)
			end
			local apart = (B.Character.PrimaryPart.Position - C.Character.PrimaryPart.Position).Magnitude
			check(apart >= 2, ("%s: встали друг в друга, %.1f"):format(case[1], apart))
			check(
				ItemRegistry.GetCarriedBy(B) == uid and ItemRegistry.Get(uid).state == "Carried",
				case[1] .. ": ноша пропала"
			)
			stays(A, SPOT.SideHall, case[1] .. ", хозяин")
		end
		-- закрывают один раз: дальше ночью в музей без двери входят
		at(B, SPOT.Yard)
		TimeService.Update()
		DefenseService.Handlers.Tick()
		stays(B, SPOT.Yard, "вошёл ночью")

		TimeService.SkipTo("Preparation", -1)
		at(B, SPOT.Yard)
		at(C, SPOT.SideHall)
		B:SetAttribute("Catching", true)
		C:SetAttribute("InFlight", true)
		doomNight()
		B:SetAttribute("Catching", nil)
		C:SetAttribute("InFlight", nil)
		stays(B, SPOT.Yard, "занят поимкой")
		stays(C, SPOT.SideHall, "летит из пушки")
		TimeService.SkipTo("Preparation", -1)
		at(B, SPOT.Yard)
		at(C, CLIMB.Porch)
		doomNight()
		stays(C, CLIMB.Porch, "стоял у ворот снаружи")
		check(putOut(plot, B), "B не за дверью рядом с C")
	end
)

test(
	"D123 Стальная дверь: выставляет и с лестницы, и с крыши; вора с добычей этого музея — нет, без добычи — снова да",
	function(A, B, ctx)
		local uid = displayOwn(ctx, A, 1)
		local legend, slot, roofSpot = roofNight(A, ctx, "Z7CloudStag")
		local plot = plotOf(A)
		DataService.AddCoins(A, 1e6)
		TimeService.SkipTo("Preparation", -5)
		settle()
		DefenseService.Handlers.Action(A, "BuyDefense", "Door")
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local museum = DefenseService.Handlers.Museum(A.UserId)
		check(museum.installed.Door, "дверь не встала")
		doomNight()
		PvpService.Handlers.Reset()
		local function tickAt(spot: Vector3)
			B:MoveTo(plot.floorOrigin * spot)
			DefenseService.Handlers.Tick()
		end
		for name, spot in
			{
				["зал"] = SPOT.SideHall,
				["лестница"] = CLIMB.Middle,
				["верх лестницы"] = CLIMB.Top,
			}
		do
			tickAt(spot)
			check(putOut(plot, B), "закрытая дверь не выставила: " .. name)
		end
		for name, spot in { ["крыло крыши"] = CLIMB.Wing, ["площадка босса"] = CLIMB.BossPad } do
			tickAt(spot)
			check(putOut(plot, B), "закрытая дверь не выставила: " .. name)
		end
		check(B:WasNotified("Steel Door: break it open first"), "нет строки про взлом")

		-- держит «Украсть» у места крыши: метка вора уже есть, добычи ещё нет — дверь выставляет
		onRoofAt(B, roofSpot)
		TheftService.Handlers.Begin(B, plot, slot)
		check(
			ItemRegistry.Get(legend).state == "Lifting" and B:GetAttribute("ThiefOf") == A.UserId,
			"кража с крыши не началась: " .. table.concat(B:Notices(), "; ")
		)
		DefenseService.Handlers.Tick()
		check(
			putOut(plot, B),
			"закрытая дверь не выставила начавшего удержание на крыше"
		)
		TheftService.Handlers.Complete(B, plot, slot)
		check(
			ItemRegistry.Get(legend).state == "Displayed",
			"Легендарный ушёл через закрытую дверь"
		)
		rested(B)
		settle()

		museum.hacked = true
		steal(B, A, 1)
		check(ItemRegistry.Get(uid).state == "Stolen", "не украден: " .. table.concat(B:Notices(), "; "))
		museum.hacked = false
		for name, spot in { ["зал"] = SPOT.SideHall, ["верх лестницы"] = CLIMB.Top } do
			tickAt(spot)
			local root = B.Character.PrimaryPart
			check(
				(root.Position - plot.floorOrigin * spot).Magnitude < 0.05 and ItemRegistry.GetCarriedBy(B) == uid,
				"вора с добычей выставило или добыча пропала: " .. name
			)
		end
		TheftService.OnDefeated(B)
		tickAt(SPOT.SideHall)
		check(putOut(plot, B), "без добычи вора больше не выставляет")
	end
)

test(
	"D126 твёрдая дверь: до ночи насквозь; гостя Судной ночи с её началом выставило; чужого не пускают полотно и щиты, хозяин с ношей проходит, вор с добычей выходит; взломали — деталей нет, запись до утра",
	function(A, B, ctx)
		displayOwn(ctx, A, 1)
		TimeService.SkipTo("Preparation", -5)
		DefenseRules.Add(DataService.Defense(A).owned, "Door", 1, 1)
		settle()
		DefenseService.Handlers.Action(A, "Install", "Door", "Entrance")
		local museum = DefenseService.Handlers.Museum(A.UserId)
		local door = museum.installed.Door
		check(door, "дверь не встала")
		local plot = plotOf(A)
		local parts: { BasePart } = {}
		for _, part in door.model:GetChildren() do
			if part.Name == "Panel" or part.Name == "Shield" then
				table.insert(parts, part)
			end
		end
		check(#parts == (if X3 then 3 else 1), "полотно и щиты: деталей " .. #parts)
		local floor = Layout.Size.Floor
		for _, part in if X3 then parts else {} do
			if part.Name == "Shield" then
				local at = plot.floorOrigin:PointToObjectSpace(part.Position)
				check(
					math.abs(math.abs(at.X) - part.Size.X / 2 - 24) < 0.01
						and math.abs(math.abs(at.X) + part.Size.X / 2 - 99.3) < 0.01,
					"щит не от 24 до 99.3"
				)
				check(
					math.abs(at.Y - part.Size.Y / 2) < 0.01 and math.abs(at.Y + part.Size.Y / 2 + floor - 47) < 0.01,
					"щит не от пола до 47"
				)
				check(
					not part.CastShadow and math.abs(part.Transparency - 0.6) < 0.01,
					"щит с тенью или не 0.6"
				)
			end
		end
		-- упирается ли игрок в дверь: столкновения детали и группы его тела
		local function stops(player: any): boolean
			local group, hard = player.Character.PrimaryPart.CollisionGroup, 0
			for _, part in parts do
				local hits = part.CanCollide and PhysicsService:CollisionGroupsAreCollidable(part.CollisionGroup, group)
				hard += if hits then 1 else 0
			end
			check(hard == 0 or hard == #parts, "твёрдая не вся дверь: " .. hard)
			return hard > 0
		end
		check(not stops(B) and not stops(A), "до ночи дверь твёрдая")
		-- гость Судной ночи (п. 8) в чужом музее: в подготовку выйдет сам, с началом ночи — сначала за дверь, потом она твёрдая
		TimeService.SkipTo("DoomNight", 30)
		local stats = DataService.GetData(B).stats
		stats.nightSeen, stats.leftAt = nil, nil
		PvpService.OnPlayerLoaded(B)
		check(
			PvpService.IsProtected(B) and not stops(B),
			"не гость или заперт внутри в подготовку"
		)
		B:MoveTo(plot.floorOrigin * SPOT.Yard)
		local uid = carry(ctx, A)
		doomNight()
		check(putOut(plot, B), "гостя не выставило, а дверь закрылась")
		check(PvpService.IsProtected(B), "с началом ночи гость потерял защиту")
		check(stops(B) and not stops(A), "ночью чужой проходит или хозяин упёрся")
		check(
			ItemRegistry.GetCarriedBy(A) == uid and not (ItemRegistry.Get(uid) :: any).part.CanCollide,
			"ноша хозяина упрётся в дверь"
		)
		CarryService.Drop(A)

		-- вор с добычей этого музея внутри при целой двери: выпустить, вышел — снова закрыта
		museum.hacked = true
		steal(B, A, 1)
		museum.hacked = false
		check(ItemRegistry.GetCarriedBy(B) ~= nil, "не украдено: " .. table.concat(B:Notices(), "; "))
		DefenseService.Handlers.Tick()
		check(not stops(B), "вора с добычей заперло внутри")
		B:MoveTo(plot.floorOrigin * CLIMB.Porch)
		DefenseService.Handlers.Tick()
		check(stops(B), "вор вышел, а дверь осталась открытой")
		TheftService.OnDefeated(B)

		DataService.Defense(B).hacks.L1 = 1
		B:MoveTo(plot.floorOrigin * Vector3.new(0, 3, -4)) -- на крыльце у ворот
		DefenseService.Handlers.HackBegin(B, A, plot)
		task.wait(GameConfig.Defense.HackSeconds + 0.1)
		DefenseService.Handlers.HackComplete(B, A, plot)
		check(museum.hacked, "дверь не взломана: " .. table.concat(B:Notices(), "; "))
		for _, part in parts do
			check(
				part.Parent == nil or not part:IsDescendantOf(workspace),
				part.Name .. " после взлома на месте"
			)
		end
		check(
			museum.installed.Door == door and door.level == 1,
			"запись о двери пропала до утра"
		)
		DefenseService.Handlers.Tick()
		DefenseService.Handlers.EndNight()
		check(next(museum.installed) == nil, "утром запись о двери осталась")
	end
)

test(
	"D123 место 21: вечером строка хозяину — только при настоящем переезде, не при входе и не у пустого места; утром монстр снова у входа молча",
	function(A, _B, ctx)
		local uid = roofNight(A, ctx, "Z7CloudStag")
		local evening = "Raid Night is coming — your Legendary moved to the roof!"
		-- told — ждём ли строку; у прежнего музея тумбы нет — строки тоже
		local function moved(when: string, told: boolean)
			check(A:WasNotified(evening) == (X3 and told), when .. ": " .. table.concat(A:Notices(), "; "))
			A:ClearSent()
		end
		local function reload(when: string)
			MuseumService.UnloadMuseum(A)
			MuseumService.LoadMuseum(A)
			task.wait(GameConfig.Time.TickSeconds + 0.1)
			moved(when, false)
		end
		moved("выставлен днём", false)
		reload("вход днём")
		TimeService.SkipTo("Preparation", -1)
		moved("подготовка", true)
		reload("вход в подготовку")
		doomNight()
		moved("Судная ночь", false)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		check(
			not X3 or ItemRegistry.Get(uid).part:GetAttribute("AtPlinth") == true,
			"утром монстр не вернулся к входу"
		)
		check(
			not string.find(table.concat(A:Notices(), "; "), "Legendary", 1, true),
			"утром пришла строка: " .. table.concat(A:Notices(), "; ")
		)
		moved("утро", false)
		settle()
		InventoryService.Handlers.Action(A, "Remove", uid)
		check(ItemRegistry.Get(uid).state == "Stored", "не снят")
		A:ClearSent()
		TimeService.SkipTo("Preparation", -1)
		moved("пустое место, подготовка", false)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		moved("пустое место, утро", false)
	end
)

test(
	"D117 переезд места 21: днём на тумбе у входа, под замком на крыше; срыв кражи, снятие, перестановка, обмен, вход и выход; доход и профиль прежние",
	function(A, B, ctx)
		local uid, slot, spot = roofNight(A, ctx, "Z7CloudStag")
		local plot = plotOf(A)
		local building = plot.model.Building
		local data = DataService.GetData(A)
		local side = RoofSlots.Side(plot.side)
		-- решённые места (D112, D117): x от оси музея, низ монстра от земли, z; у прежнего музея тумбы нет
		local ROOF = if X3 then Vector3.new(82.95 * side, 109.8, 41.25) else Vector3.new(27.65 * side, 36.6, 13.75)
		local DOOR = if X3 then Vector3.new(({ 74, -110, -62, 110, -74 })[plot.index], 7.5, -66.3) else ROOF
		local ROOF_FAR, DOOR_FAR = if X3 then 90 else 30, if X3 then 180 else 30 -- «+X/sec» видна с
		local function standsAt(item: string, want: Vector3): boolean
			local part = ItemRegistry.Get(item).part
			local at = plot.floorOrigin:PointToObjectSpace(part.Position)
			local low = Vector3.new(at.X, at.Y - part.Size.Y / 2 + Layout.Size.Floor, at.Z)
			return (low - want).Magnitude < 0.05
		end
		-- статуя на тумбе: видна ли; статуя крыльца (участки 2 и 4, где тумба дальше) стоит всегда
		local function statue(): boolean?
			local shown: boolean? = nil
			for _, model in building:GetChildren() do
				if string.find(model.Name, "Statue", 1, true) and model:IsA("Model") then
					local visible = false
					for _, d in model:GetDescendants() do
						visible = visible or (d:IsA("BasePart") and d.Transparency < 1)
					end
					if model:GetAttribute("OnPlinth") then
						shown = visible
					else
						check(visible, "статуя крыльца пропала: " .. model.Name)
					end
				end
			end
			return shown
		end
		local function statueIs(when: string, shown: boolean)
			if X3 then
				check(
					statue() == shown,
					when
						.. (
							if shown
								then ": статуи на тумбе нет"
								else ": статуя и монстр вместе"
						)
				)
			else
				check(statue() == nil, when .. ": у прежнего музея статуя на тумбе")
			end
		end
		local HttpService = game:GetService("HttpService")
		local income = IncomeService.TotalFor(A.UserId)
		check(income > 0, "нет дохода")
		local saved = HttpService:JSONEncode(data.items[uid])
		local function expect(when: string, atDoor: boolean)
			local entry = ItemRegistry.Get(uid)
			check(entry.state == "Displayed" and entry.slot == slot, when .. ": не на месте 21")
			check(standsAt(uid, if atDoor then DOOR else ROOF), when .. ": стоит не там")
			check(
				entry.part.Parent == plot.roofExhibits and countUid(uid) == 1,
				when .. ": деталь не одна или не в папке"
			)
			check(
				entry.part.IncomeLabel.MaxDistance == (if atDoor then DOOR_FAR else ROOF_FAR),
				when .. ": дальность «+X/sec»"
			)
			check(IncomeService.TotalFor(A.UserId) == income, when .. ": доход другой")
			check(
				HttpService:JSONEncode(data.items[uid]) == saved,
				when .. ": запись профиля изменилась"
			)
			statueIs(when, not atDoor)
		end
		expect("день", true)
		TimeService.SkipTo("Preparation", -1)
		expect("подготовка", false)
		doomNight()
		expect("ночь", false)
		onRoofAt(B, spot)
		TheftService.Handlers.Begin(B, plot, slot)
		task.wait(GameConfig.Theft.HoldSeconds + 0.1)
		TheftService.Handlers.Complete(B, plot, slot)
		check(ItemRegistry.Get(uid).state == "Stolen", "не украден: " .. table.concat(B:Notices(), "; "))
		statueIs("у вора", true)
		A:ClearSent()
		TheftService.OnDefeated(B)
		expect("срыв кражи ночью", false)
		check(
			A:WasNotified(Loc.Msg("Theft.BackOnRoof", Loc.Name(Items.Z7CloudStag.displayName))),
			"нет «вернулся на крышу»"
		)

		-- замок снимается на 10-й секунде дня 1 без смены фазы: ждём, а не переводим часы
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace - 2))
		check(
			TimeService.Current().phase == "Day" and GameTime.ExhibitLock(GameTime.Now()) ~= nil,
			"не 10 с доставки"
		)
		expect("10 с доставки", false)
		local waited = os.clock()
		while GameTime.ExhibitLock(GameTime.Now()) and os.clock() - waited < 6 do
			task.wait()
		end
		task.wait(GameConfig.Time.TickSeconds + 0.1)
		expect("замок снят", true)

		-- вор не донёс за 10 с доставки: замка уже нет, возвращается сразу к входу
		doomNight()
		rested(B)
		onRoofAt(B, spot)
		TheftService.Handlers.Begin(B, plot, slot)
		task.wait(GameConfig.Theft.HoldSeconds + 0.1)
		TheftService.Handlers.Complete(B, plot, slot)
		check(
			ItemRegistry.Get(uid).state == "Stolen",
			"второй раз не украден: " .. table.concat(B:Notices(), "; ")
		)
		A:ClearSent()
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
		TheftService.Handlers.Sweep()
		expect("не донёс", true)
		check(
			A:WasNotified(
				Loc.Msg(
					if X3 then "Theft.BackAtEntrance" else "Theft.BackOnRoof",
					Loc.Name(Items.Z7CloudStag.displayName)
				)
			),
			"нет «вернулся» после доставки: " .. table.concat(A:Notices(), "; ")
		)

		-- снять, выставить, переставить, поменять, заменить
		local function act(action: string, item: string, to: number?)
			settle()
			A:ClearSent()
			InventoryService.Handlers.Action(A, action, item, to)
		end
		local function told(text: any, plain: any)
			local want = if X3 then text else plain
			check(A:WasNotified(want), "не то сообщение: " .. table.concat(A:Notices(), "; "))
		end
		local two = RoofSlots.Slot(2)
		act("Remove", uid)
		check(ItemRegistry.Get(uid).state == "Stored", "не снят")
		statueIs("снят", true)
		act("Display", uid, slot)
		saved = HttpService:JSONEncode(data.items[uid])
		expect("выставлен снова", true)
		told("At the entrance: Cloud Stag (spot 1)", "On the roof: Cloud Stag (spot 1)")
		act("Move", uid, two)
		local WING = Vector3.new(-ROOF.X, ROOF.Y, ROOF.Z)
		check(standsAt(uid, WING), "место 22: стоит не там")
		statueIs("место 21 пустое", true)
		act("Move", uid, slot)
		expect("вернулся на место 21", true)
		told("Moved to the entrance (spot 1)", "Moved to roof spot 1")
		local crab = "plinth-crab"
		DataService.AddItem(A, crab, {
			id = "Z3BonsaiCrab",
			mods = {},
			place = "storage",
			rot = 0,
			acquiredAt = os.time(),
			source = "map",
			rarity = "Legendary",
		})
		ItemRegistry.Restore(crab, "Z3BonsaiCrab", A.UserId, "storage", nil, nil, "Legendary")
		table.insert(ctx.items, crab)
		act("Display", crab, two)
		check(
			standsAt(crab, WING) and standsAt(uid, DOOR),
			"второй Легендарный сдвинул первого"
		)
		act("Move", crab, slot)
		check(standsAt(crab, DOOR) and standsAt(uid, WING), "обмен: стоят не там")
		told("Entrance spot 1 and roof spot 2 swapped monsters", "Roof spots 2 and 1 swapped monsters")
		statueIs("обмен", false)
		act("Remove", crab)
		check(standsAt(uid, WING), "с места 22 перешёл сам")
		statueIs("место 21 снова пустое", true)
		act("Display", crab, slot)
		act("Remove", uid)
		act("Replace", uid, slot)
		if X3 then -- из окна — как с рук (D125): прежний с тумбы — на пустое место крыши
			check(
				ItemRegistry.Get(crab).slot == two and standsAt(crab, WING),
				"заменённый не на месте 22"
			)
			act("Remove", crab)
		end
		expect("замена", true)
		check(ItemRegistry.Get(crab).state == "Stored", "заменённый не в инвентаре")
		statueIs("замена", false)

		-- вход хозяина днём и под замком, выход
		MuseumService.UnloadMuseum(A)
		check(#plot.roofExhibits:GetChildren() == 0, "после выхода остался монстр")
		statueIs("хозяин вышел", true)
		MuseumService.LoadMuseum(A)
		expect("вход днём", true)
		TimeService.SkipTo("Preparation", -1)
		MuseumService.UnloadMuseum(A)
		MuseumService.LoadMuseum(A)
		expect("вход под замком", false)
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		expect("новый день", true)
		leave(A)
		check(plot.owner == nil and #plot.roofExhibits:GetChildren() == 0, "участок не освободился")
		statueIs("участок свободен", true)
	end
)

test(
	"D110 Судная ночь во время полёта и показа: пойманный монстр цел, игрока не переносят; после показа — к своему музею с монстром",
	function(A)
		ensureDay()
		local ok, err = pcall(function()
			throwRolls(0.1, 0, 0.9)
			ThrowService.ForceItem, ThrowService.ForceRarity = ZONE_MONSTER, "Legendary"
			ThrowService.Scale = { period = 2, phase = 0.5 }
			onPad(A)
			check(
				ThrowService.Start(A, "Boom"),
				"бросок не начался: " .. table.concat(A:Notices(), "; ")
			)
			check(ThrowService.Press(A, workspace:GetServerTimeNow()), "нажатие не принято")
			local uid = ItemRegistry.GetCarriedBy(A)
			check(uid and ThrowService.Flying(A), "игрок не в полёте")
			A:ClearSent()
			NightService.Handlers.Apply(CLOCK.Doom, CLOCK.Day, { A })
			check(
				ItemRegistry.GetCarriedBy(A) == uid and ThrowService.Flying(A),
				"ночь прервала полёт"
			)
			ThrowService.Handlers.Land(A)
			local root = A.Character.PrimaryPart
			local at = root.Position
			check(MapLayout.InDangerZone(at), "место приземления не в зоне")
			check(NightService.Handlers.Sweep({ A }) == 0, "вывели посреди показа")
			NightService.Handlers.Apply(CLOCK.Doom, CLOCK.Day, { A })
			check((root.Position - at).Magnitude < 0.01, "перенесли посреди показа")
			check(
				ItemRegistry.GetCarriedBy(A) == uid,
				"ночь отняла пойманного посреди показа"
			)
			-- показ кончился: игрок у своего музея, монстр в руках, дальше — правила Судной ночи
			ThrowService.Shown(A)
			check(
				not MapLayout.InDangerZone(root.Position),
				"после показа игрок остался в зоне"
			)
			check(ItemRegistry.GetCarriedBy(A) == uid, "монстр пропал после показа")
			A:MoveTo(at)
			check(
				NightService.Handlers.Sweep({ A }) == 1,
				"без показа ночь не выводит из зоны"
			)
		end)
		NightService.Handlers.Apply(TimeService.Current(), nil, {})
		ThrowService.ForceItem, ThrowService.ForceRarity = nil, nil
		throwCleanup()
		if not ok then
			error(err, 0)
		end
	end
)

test(
	"D113 виды в игре: в каталоге только 27 видов зон, выпадают все, кроме ждущих (WAITING); бросок в зоне 1 ловит каждый своей долей, в зоне 4 — пня и волка, в зоне 5 — вепря и пантеру, в зоне 8 — носорога, пингвина, бизона и медведя, в зоне 12 — льва; доход особи — по зоне поимки и редкости, а не по виду, одинаков в сцене, в руках и на постаменте",
	function(A)
		ensureDay()
		check(#ZONE_MONSTERS == 27, "видов " .. #ZONE_MONSTERS)
		for id in Items do
			check(table.find(ZONE_MONSTERS, id), "в каталоге лишний предмет: " .. id)
		end
		for _, kind in ZONE_MONSTERS do
			local def = Items[kind]
			local zone = tonumber(kind:match("^Z(%d+)")) :: number -- зона трассы: по четыре ступени на биом
			check(
				(def.noDrop == true) == (WAITING[kind] == true)
					and def.stage == (zone - 1) % 4 + 1
					and def.boss == (zone - 1) // 4 + 1,
				"запись вида " .. kind
			)
		end
		for zone = 1, ThrowRules.Zones do
			for _, item in ThrowRules.Pool(zone) do
				check(
					not WAITING[item.id],
					("зона %d: выпадает ждущий вид %s"):format(zone, item.id)
				)
			end
		end
		-- бросок на сервере: вид — по тому же розыгрышу долей, что ThrowRules.Pool (доли по зонам — check_throw_rules)
		local ok, err = pcall(function()
			local at = 0
			for _, item in ThrowRules.Pool(1) do
				onPad(A)
				throwRolls(0.1, at + item.weight / 2, 0.9)
				at += item.weight
				local id = throwOnce(A, "Boom", false).itemId
				check(id == item.id, ("зона 1: выпал %s, по доле — %s"):format(id, item.id))
				ThrowService.Shown(A)
				ThrowService.SellCarried(A)
			end
			-- свои виды зон, включённые позже: розыгрышем, без подстановки вида; доход зоны — тот же в руках и на постаменте.
			local plot = plotOf(A)
			for _, case in
				{
					{ zone = 4, kinds = { "Z4SporeWolf", "Z4StumpChomper" } },
					{ zone = 5, kinds = { "Z5PeppermintBoar", "Z5LollipopPanther" } },
					{
						zone = 8,
						kinds = { "Z8FrosthornRhino", "Z8FrostplumePenguin", "Z8FrostmaneBison", "Z8IcespineBear" },
					},
					{ zone = 12, kinds = { "Z12CrystalLion" } },
				}
			do
				local caught = 0
				DataService.GetData(A).strength = POWER[case.zone]
				at = 0
				for _, item in ThrowRules.Pool(case.zone) do
					local roll = at + item.weight / 2
					at += item.weight
					if not table.find(case.kinds, item.id) then
						continue
					end
					caught += 1
					throwRolls(0.1, roll, 0.9)
					local result = throwOnce(A, "Boom", true)
					check(
						result.zone == case.zone and result.itemId == item.id,
						("зона %s: выпал %s, по доле — %s"):format(
							tostring(result.zone),
							tostring(result.itemId),
							item.id
						)
					)
					ThrowService.Shown(A)
					local uid = ItemRegistry.GetCarriedBy(A) :: string
					check(
						now(uid).zone == case.zone,
						"в руках особь без своей зоны: " .. item.id
					)
					local income = require(ReplicatedStorage.Shared.NumberFormat).Short(result.income)
					local function label(): string
						return now(uid).part:FindFirstChild("IncomeLabel"):FindFirstChildWhichIsA("TextLabel").Text
					end
					check(
						result.income == IncomeService.Of(item.id, result.rarity, case.zone)
							and result.income > IncomeService.Of(item.id, result.rarity, 1),
						("%s: доход в сцене не по зоне %d: %s"):format(
							item.id,
							case.zone,
							tostring(result.income)
						)
					)
					near(A, plot.showcases[2])
					MuseumService.Handlers.Display(A, plot, 2)
					check(
						now(uid).state == "Displayed" and now(uid).zone == case.zone,
						"не на постаменте: " .. item.id
					)
					check(
						label():find("+" .. income, 1, true) ~= nil,
						("на постаменте «%s», в сцене +%s"):format(label(), income)
					)
					settle()
					InventoryService.Handlers.Action(A, "Remove", uid)
					settle()
				end
				check(caught == #case.kinds, ("зона %d: своих в наборе %d"):format(case.zone, caught))
			end
		end)
		throwCleanup()
		if not ok then
			error(err, 0)
		end
		for _, rarity in Rarities.Order do
			check(
				IncomeService.Of(ZONE_MONSTER, rarity, 5) == IncomeService.Of(TEST_ITEM, rarity, 5),
				"доход особи зависит от вида: " .. rarity
			)
		end
	end
)

test(
	"D113 профиль: предметы прежних видов пропускаются при входе — профиль грузится, новые экспонаты на месте, прежние записи не мешают",
	function(_A, _B, ctx)
		local OLD = { "JunkCanCrab", "PocketDragon", "D99tCrystalTurtle", "MagicMushroom", "Moai" }
		local function record(id: string, place: string, slot: number?, rarity: string?): any
			return {
				id = id,
				mods = {},
				place = place,
				slot = slot,
				rot = 0,
				acquiredAt = 1,
				source = "map",
				boss = 1,
				rarity = rarity,
			}
		end
		local C = TestPlayer.new("Тест_Прежний")
		ctx.track(C)
		check(join(C), "новый игрок не вошёл")
		local data = DataService.GetData(C)
		data.items["old-slot"] = record(OLD[1], "slot", 1)
		data.items["old-roof"] = record(OLD[2], "slot", RoofSlots.Slot(1), "Legendary")
		for i = 3, #OLD do
			data.items["old-" .. i] = record(OLD[i], "storage")
		end
		data.items["new-slot"] = record("Z3BlossomKirin", "slot", 2, "Rare")
		data.items["new-store"] = record("Z4MushroomToad", "storage", nil, "Common")
		data.coins = 777
		leave(C)
		local userId = C.UserId
		C = TestPlayer.new("Тест_Прежний_снова")
		C.UserId = userId
		ctx.track(C)
		check(join(C), "профиль с прежними предметами не загрузился")
		data = DataService.GetData(C)
		check(data.coins == 777, "монеты " .. tostring(data.coins))
		check(
			ItemRegistry.Get("new-slot") and ItemRegistry.Get("new-slot").state == "Displayed",
			"новый экспонат не на постаменте"
		)
		check(
			ItemRegistry.Get("new-store") and ItemRegistry.Get("new-store").state == "Stored",
			"новый предмет не в инвентаре"
		)
		for uid in data.items do
			if string.sub(uid, 1, 4) == "old-" then
				check(ItemRegistry.Get(uid) == nil, "прежний предмет в реестре: " .. uid)
				check(countUid(uid) == 0, "прежний предмет в мире: " .. uid)
			end
		end
		local plot = plotOf(C)
		check(
			not plot.showcases[1]:GetAttribute("Occupied"),
			"место прежнего экспоната занято"
		)
		check(#plot.roofExhibits:GetChildren() == 0, "на крыше деталь прежнего вида")
		IncomeService.Handlers.Refresh(C)
		check(
			C:GetAttribute("Income") == IncomeService.Of("Z3BlossomKirin", "Rare"),
			"доход — только нового экспоната: " .. tostring(C:GetAttribute("Income"))
		)
		-- место свободно: новый монстр встаёт туда, где стоял прежний
		settle()
		InventoryService.Handlers.Action(C, "Display", "new-store", 1)
		check(
			ItemRegistry.Get("new-store").state == "Displayed",
			"место прежнего экспоната не освободилось"
		)
	end
)

-- ── Кнопки тестового сервера владельца «Fill museums», «Raid», «Tutorial» (владелец 2026-12-24) ──────────────────
-- Имена — не с «Тестовый режим»: те тесты относятся к старому циклу и не идут (OLD_LOOP).

-- Уборка: показ во всех музеях и общее время.
local function ownerButtonsCleanup()
	require(Server.Util.DevRoof).Fill({ "MuseumFill", "all", "off" })
	TimeService.ResetClock()
end

test(
	"Кнопки владельца: не владелец, другой вид сервера и настоящий профиль — ничего не происходит",
	function(A, B)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		local OwnerTestProfile = require(Server.Util.OwnerTestProfile) :: any
		local OwnerTest = require(Server.Util.OwnerTest) :: any
		local run = OwnerTestService.Handlers.Run
		local ACTIONS = { "Fill", "Raid", "Tutorial", "Boss" }
		ensureDay()
		local function state(player: any): string
			local data = DataService.GetData(player)
			return ("ур. %d, предметов %d, шаг %s, часы %s"):format(
				data.museumLevel,
				DataService.CountItems(player),
				tostring(data.guide and data.guide.step),
				tostring(ReplicatedStorage:GetAttribute("TimeAnchorGame"))
			)
		end
		local beforeA, beforeB = state(A), state(B)
		A:ClearSent()
		B:ClearSent()
		for _, action in ACTIONS do
			run(A, action, "Test") -- тестовый игрок — не владелец места
		end
		check(
			state(A) == beforeA and #A:Notices() == 0,
			"не владелец: что-то произошло — " .. state(A)
		)

		local isOwner, isMemory = OwnerTest.IsOwner, OwnerTestProfile.Is
		local ok, err = pcall(function()
			OwnerTest.IsOwner = function(player)
				return player == A or player == B
			end
			for _, action in ACTIONS do
				run(A, action, "Normal")
				run(B, action, "Off")
				task.wait(GameConfig.OwnerTest.CommandCooldown + 0.1) -- пауза между действиями — не причина отказа
			end
			check(state(A) == beforeA and #A:Notices() == 0, "вид Normal: " .. state(A))
			check(state(B) == beforeB and #B:Notices() == 0, "вид Off: " .. state(B))

			-- предохранитель: профиль не в памяти — отказ с уведомлением, профиль прежний
			OwnerTestProfile.Is = function()
				return false
			end
			for _, action in { "Fill", "Tutorial" } do
				A:ClearSent()
				OwnerTestService.Handlers[action](A)
				check(state(A) == beforeA, action .. " изменил настоящий профиль: " .. state(A))
				check(
					A:WasNotified("профиль настоящий"),
					action .. ": нет уведомления об отказе"
				)
			end
		end)
		OwnerTest.IsOwner, OwnerTestProfile.Is = isOwner, isMemory
		ownerButtonsCleanup()
		check(ok, tostring(err))

		local inMemory = OwnerTestProfile.InMemory
		check(inMemory({ is_mock = true }, "Access"), "ProfileStore.Mock — профиль в памяти")
		check(
			inMemory({ is_mock = false }, "NoAccess") and inMemory({ is_mock = false }, "NoInternet"),
			"без доступа к DataStore профиль — в памяти"
		)
		check(
			not inMemory({ is_mock = false }, "Access")
				and not inMemory({ is_mock = false }, "NotReady")
				and not inMemory(nil, "NoAccess"),
			"настоящий, неизвестный или незагруженный профиль принят за профиль в памяти"
		)
		check(OwnerTestProfile.Is(A), "профиль тестового игрока — не в памяти")
	end
)

test(
	"Кнопки владельца: Fill museums — все 20 мест и крыша настоящими, ур. 10, на месте 21 Легендарный; у соседей показ; повтор ничего не меняет",
	function(A, B, ctx)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		local MUSEUM_SLOTS = 20
		ownerButtonsCleanup() -- показ, оставленный до прогона, не мешает
		ensureDay()
		local own = displayOwn(ctx, A, 3, TEST_ITEM, "Rare") -- занятое место не трогается
		local ok, err = pcall(function()
			-- два нажатия подряд: второе ждёт, пока идёт первое
			local done = false
			A:ClearSent()
			task.spawn(function()
				OwnerTestService.Handlers.Fill(A)
				done = true
			end)
			OwnerTestService.Handlers.Fill(A)
			check(
				A:WasNotified("прошлое действие ещё идёт"),
				"второе нажатие не отказано"
			)
			check(
				waitUntil(function()
					return done
				end, 60),
				"Fill не закончился за 60 с"
			)

			local data, plot = DataService.GetData(A), plotOf(A)
			check(data.museumLevel == 10 and plot.level == 10, "уровень музея " .. data.museumLevel)
			local bySlot: { [number]: string } = {}
			local function survey(): number
				table.clear(bySlot)
				local found = 0
				for uid, record in data.items do
					local slot = record.slot
					check(
						record.place == "slot" and bySlot[slot] == nil,
						"запись не на месте или место занято дважды: "
							.. tostring(slot)
					)
					bySlot[slot] = uid
					found += 1
					local entry = ItemRegistry.Get(uid)
					check(
						entry and entry.state == "Displayed" and entry.slot == slot and entry.owner == A.UserId,
						("место %d: запись и реестр разошлись"):format(slot)
					)
					check(
						ItemRegistry.RarityOf(entry) == record.rarity,
						"редкость в реестре другая"
					)
					check(countUid(uid) == 1, ("место %d: деталей с uid не одна"):format(slot))
					check(
						RoofSlots.Allowed(record.id, record.rarity, slot),
						("%s (%s) не для места %d"):format(record.id, record.rarity, slot)
					)
					check(Items[record.id].noDrop ~= true, record.id .. " ещё не выпадает")
					check(
						MuseumService.Holder(plot, slot):GetAttribute("Occupied") == true,
						("место %d не помечено занятым"):format(slot)
					)
				end
				return found
			end
			local all = MUSEUM_SLOTS + RoofSlots.Count
			local total = survey()
			check(total == all, ("экспонатов %d, а мест %d"):format(total, all))
			check(bySlot[3] == own, "занятое место 3 заменено")
			for index = 1, RoofSlots.Count do
				local slot = RoofSlots.Slot(index)
				check(
					data.items[bySlot[slot]].rarity == "Legendary",
					("место крыши %d — не Легендарный"):format(slot)
				)
			end
			check((A:GetAttribute("Income") or 0) > 0, "доход не пересчитан")
			check(A:GetAttribute("MuseumLevel") == 10, "клиент не узнал уровень музея")

			-- участки без хозяина — показ; чужой музей не тронут
			local shows: { [any]: Instance } = {}
			for index, other in PlotService.GetPlots() do
				local show = other.model:FindFirstChild("MuseumFill")
				check(
					(show ~= nil) == (other.owner == nil),
					("участок %d: показ %s, хозяин %s"):format(
						index,
						tostring(show),
						tostring(other.owner)
					)
				)
				if show then
					shows[other] = show
					check(
						#other.model.Showcases:GetChildren() == MUSEUM_SLOTS,
						("участок %d: в показе стоят не все места"):format(index)
					)
					local tagged = 0
					for _, part in CollectionService:GetTagged("RoofShow") do
						if part:IsDescendantOf(show) then
							tagged += 1
						end
					end
					check(
						tagged == RoofSlots.Count,
						("участок %d: монстров крыши с тегом RoofShow %d"):format(
							index,
							tagged
						)
					)
				end
			end
			check(DataService.CountItems(B) == 0, "у соседа появились предметы")

			-- повтор
			local before = table.clone(bySlot)
			OwnerTestService.Handlers.Fill(A)
			check(survey() == all, "повтор изменил число экспонатов")
			for slot, uid in before do
				check(
					bySlot[slot] == uid,
					("повтор заменил экспонат на месте %d"):format(slot)
				)
			end
			for other, show in shows do
				check(
					other.model:FindFirstChild("MuseumFill") == show and show.Parent == other.model,
					"повтор пересобрал показ"
				)
			end
			local filled = 0
			for _ in shows do
				filled += 1
			end
			ctx.note(("своих экспонатов %d, музеев с показом %d"):format(total, filled))
		end)
		ownerButtonsCleanup()
		check(ok, tostring(err))
		for index, plot in PlotService.GetPlots() do
			check(
				plot.model:FindFirstChild("MuseumFill") == nil,
				("участок %d: показ не убран"):format(index)
			)
		end
	end
)

test(
	"Кнопки владельца: Fill museums под замком экспонатов — все места, место 21 на крыше; замок снят — на своём месте набора",
	function(A)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		ensureDay()
		local ok, err = pcall(function()
			TimeService.SkipTo("Preparation", -2)
			task.wait(0.3)
			check(GameTime.ExhibitLock(GameTime.Now()) ~= nil, "замка экспонатов нет")
			OwnerTestService.Handlers.Fill(A)
			check(
				DataService.CountItems(A) == 20 + RoofSlots.Count,
				"экспонатов " .. DataService.CountItems(A)
			)
			local slot = RoofSlots.Slot(1)
			local uid = ItemRegistry.GetSlotItem(A.UserId, slot)
			local entry = uid and ItemRegistry.Get(uid)
			local part = entry and entry.part
			check(part, "на месте 21 никого")
			check(part:GetAttribute("AtPlinth") == nil, "под замком Легендарный на тумбе")
			TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
			check(
				waitUntil(function()
					return (part:GetAttribute("AtPlinth") == true) == RoofSlots.AtPlinth(slot, false)
				end, 5),
				"замок снят, а Легендарный не на своём месте"
			)
		end)
		ownerButtonsCleanup()
		check(ok, tostring(err))
	end
)

test(
	"Кнопки владельца: Raid — день, до подготовки к Судной ночи RaidLead секунд; повтор — снова столько же; подготовка наступает",
	function(A)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		local lead = GameConfig.OwnerTest.RaidLead
		ensureDay()
		local ok, err = pcall(function()
			for press = 1, 2 do
				A:ClearSent()
				OwnerTestService.Handlers.Raid(A)
				local state = TimeService.Current()
				local left = state.endsAt - GameTime.Now()
				check(state.phase == "Day", ("нажатие %d: фаза %s"):format(press, state.phase))
				check(
					left <= lead and left > lead - 1,
					("нажатие %d: до конца дня %.1f с"):format(press, left)
				)
				check(
					GameTime.At(state.endsAt + 1e-3).phase == "Preparation",
					"после этого дня — не подготовка"
				)
				check(
					GameTime.ExhibitLock(GameTime.Now()) == nil,
					"экспонаты закрыты уже до подготовки"
				)
				check(#A:Notices() >= 1, "нет уведомления")
				if press == 1 then
					task.wait(1.5)
				end
			end
			check(
				waitUntil(function()
					return TimeService.Current().phase == "Preparation"
				end, lead + 2),
				"подготовка не наступила"
			)
		end)
		ownerButtonsCleanup()
		check(ok, tostring(err))
	end
)

test(
	"D127 кнопка «Raid»: два нажатия — робот один, монстров четыре (украденный возмещён обычной ночью), музей — уровня владельца; защиты нет до первой кражи, потом дверь и с 4-го уровня ловушка (44, 48) — в каждую подготовку, ночь громкая",
	function(A)
		local OwnerTest = require(Server.Util.OwnerTest) :: any
		local NeighborService = require(Server.Services.NeighborService)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		local QuietNightService = require(Server.Services.QuietNightService)
		QuietNightService.Owners = function() -- настоящий игрок Studio — не в счёт
			return { A }
		end
		ensureDay()

		-- нажатие «Raid» владельцем: до подготовки — RaidLead секунд, сосед в игре и один
		local function press(message: string): any
			A:ClearSent()
			OwnerTestService.Handlers.Run(A, "Raid", "Test")
			local host = NeighborService.Current()
			check(host, message .. ": соседа нет — " .. table.concat(A:Notices(), "; "))
			local met = 0
			for _, plot in PlotService.GetPlots() do
				met += if plot.owner and plot.owner.Name == host.Name then 1 else 0
			end
			check(met == 1, ("%s: соседей %d"):format(message, met))
			local state = TimeService.Current()
			check(
				state.phase == "Day" and state.endsAt - GameTime.Now() <= GameConfig.OwnerTest.RaidLead,
				message .. ": время не перед подготовкой — " .. state.phase
			)
			return host
		end
		local kinds = GameConfig.Neighbor.Monsters
		local function full(host: any, message: string)
			local plot, items = plotOf(host), DataService.GetData(host).items
			check(
				DataService.CountItems(host) == #kinds,
				("%s: монстров %d"):format(message, DataService.CountItems(host))
			)
			for slot, rarity in kinds do
				local uid = ItemRegistry.GetSlotItem(host.UserId, slot)
				local entry = uid and ItemRegistry.Get(uid)
				check(
					entry
						and entry.state == "Displayed"
						and items[uid]
						and items[uid].slot == slot
						and items[uid].rarity == rarity
						and plot.showcases[slot]:GetAttribute("Occupied") == true,
					("%s: на месте %d монстра нет"):format(message, slot)
				)
			end
		end
		local function guarded(host: any, message: string)
			local phase = TimeService.Current().phase
			check(phase == "Preparation", message .. ": фаза " .. phase)
			local installed = DefenseService.Handlers.Museum(host.UserId).installed
			local notices = table.concat(host:Notices(), "; ")
			check(
				installed.Door and installed.Door.model:IsDescendantOf(workspace),
				message .. ": двери нет — " .. notices
			)
			if X3 then -- место ловушки — для музея ×3
				check(
					installed.Trap
						and installed.Trap.model:IsDescendantOf(workspace)
						and installed.Trap.spot == V3(44, 0, 48),
					message .. ": ловушки нет — " .. notices
				)
			end
		end

		OwnerTestService.Handlers.Run(A, "Raid", "Test") -- тестовый игрок — не владелец места
		check(NeighborService.Current() == nil, "сосед вошёл не по кнопке владельца")
		-- свободных участков нет — отказ строкой (счёт участков подменён на один вызов без ожиданий)
		local free = PlotService.FreeCount
		PlotService.FreeCount = function()
			return 0
		end
		local called, refusal = pcall(NeighborService.Ensure, A)
		PlotService.FreeCount = free
		check(
			called and type(refusal) == "string" and NeighborService.Current() == nil,
			"нет свободного участка: " .. tostring(refusal)
		)

		local isOwner = OwnerTest.IsOwner
		local home: PlotService.Plot? = nil
		local ok, err = pcall(function()
			OwnerTest.IsOwner = function(player)
				return player == A
			end
			local host = press("первое нажатие")
			local plot = plotOf(host)
			home = plot
			full(host, "первое нажатие")
			check(
				DataService.GetData(host).museumLevel == 2 and plot.level == 2,
				"у владельца музей 1-го уровня, а у соседа — " .. plot.level
			)
			check(
				host.Character.PrimaryPart.Position.Y > 400,
				"манекен соседа остался в музее"
			)

			TimeService.SkipTo("Preparation", -1)
			task.wait(0.3)
			check(
				next(DefenseService.Handlers.Museum(host.UserId).installed) == nil,
				"защита у робота, пока владелец ни разу не украл"
			)

			-- весь путь: украсть и донести
			local function snatch(slot: number)
				steal(A, host, slot)
				local uid = ItemRegistry.GetCarriedBy(A)
				check(uid, "не украдено: " .. table.concat(A:Notices(), "; "))
				deliverHome(A)
				local entry = ItemRegistry.Get(uid) :: any
				check(
					entry.state == "Stored" and entry.owner == A.UserId and DataService.CountItems(host) == #kinds - 1,
					"не донесено: " .. table.concat(A:Notices(), "; ")
				)
			end
			doomNight()
			snatch(3)

			TimeService.SkipTo("Night", -1) -- обычная ночь возмещает украденное без нажатия
			check(
				waitUntil(function()
					return DataService.CountItems(host) == #kinds
				end, 5),
				"обычной ночью монстр соседа не возмещён"
			)
			full(host, "обычная ночь")

			-- с первого нажатия прошло больше CommandCooldown: кража — 3 с
			setMuseumLevel(A, 5)
			check(press("второе нажатие") == host, "второе нажатие: сосед другой")
			full(host, "второе нажатие")
			check(
				plot.level == 5,
				"музей соседа не поднялся за музеем владельца: " .. plot.level
			)
			TimeService.SkipTo("Preparation", -1)
			task.wait(0.3)
			guarded(host, "вторая подготовка")

			-- вторая ночь: сначала сломать дверь
			doomNight()
			local museum = DefenseService.Handlers.Museum(host.UserId)
			A:MoveTo(plot.floorOrigin * V3(0, 3, -4)) -- на крыльце у ворот
			DefenseService.Handlers.HackBegin(A, host, plot)
			check(museum.hackBegan[A], "взлом не начался: " .. table.concat(A:Notices(), "; "))
			museum.hackBegan[A].at -= GameConfig.Defense.BreakSeconds + 1
			DefenseService.Handlers.HackComplete(A, host, plot)
			check(museum.hacked, "дверь не сломана: " .. table.concat(A:Notices(), "; "))
			snatch(4)

			-- следующая ночь — без нажатия: утром защита снята, в подготовку — снова; кругу разрешено стать тихим
			TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
			task.wait(0.3)
			check(
				next(DefenseService.Handlers.Museum(host.UserId).installed) == nil,
				"утром защита не снята"
			)
			TimeService.SkipTo("Night", -1)
			check(
				waitUntil(function()
					return DataService.CountItems(host) == #kinds
				end, 5),
				"второй обычной ночью монстр соседа не возмещён"
			)
			TimeService.SkipTo("Preparation", -1, true)
			task.wait(0.3)
			guarded(host, "третья подготовка")
			full(host, "третья подготовка")
		end)
		OwnerTest.IsOwner = isOwner
		QuietNightService.Owners = nil
		NeighborService.Remove()
		ownerButtonsCleanup()
		check(ok, tostring(err))
		check(
			home and home.owner == nil and #home.exhibits:GetChildren() == 0,
			"участок соседа не освободился"
		)
	end
)

-- Робо-музей (D136) ───────────────────────────────────────────────────────────────────────────────────────────────
do
	local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
	local NeighborService = require(Server.Services.NeighborService)
	local QuietNightService = require(Server.Services.QuietNightService)
	local cfg = GameConfig.Neighbor

	-- Кого считать настоящими игроками: настоящий игрок Studio — не в счёт.
	local function present(...: any)
		local list = { ... }
		QuietNightService.Owners = function()
			return list
		end
	end

	-- Наименьшая сила, которая достаёт до зоны.
	local function strengthFor(zone: number): number
		local strength = 0
		while ThrowRules.ReachZone(strength) < zone do
			strength = math.max(1, math.ceil(strength * 1.02))
		end
		return strength
	end

	-- Робот вошёл сам (та же проверка, что раз в CheckSeconds) и поставил всех монстров.
	local function robot(message: string): any
		local ready = waitUntil(function()
			NeighborService.Handlers.Check(0)
			local host = NeighborService.Current()
			return host ~= nil and DataService.GetData(host) ~= nil and DataService.CountItems(host) == #cfg.Monsters
		end, 20)
		check(ready, message .. ": робот не пришёл или не готов")
		return NeighborService.Current()
	end

	-- Перейти к фазе расписания; кругу разрешено стать тихим.
	local function toPhase(phase: GameTime.Phase): GameTime.State
		TimeService.SkipTo(phase, -1, true)
		task.wait(0.3)
		return TimeService.Current()
	end

	-- Монстры робота: редкости по местам, виды разные и из зоны zone; зона — в записи и в реестре.
	local function stands(host: any, zone: number, message: string)
		local pool, seen = {}, {}
		for _, item in ThrowRules.Pool(zone) do
			pool[item.id] = true
		end
		for slot, rarity in cfg.Monsters do
			local uid = ItemRegistry.GetSlotItem(host.UserId, slot)
			local entry, record = uid and ItemRegistry.Get(uid), uid and DataService.GetData(host).items[uid]
			check(entry and record, ("%s: на месте %d пусто"):format(message, slot))
			check(
				record.rarity == rarity and record.zone == zone and entry.zone == zone and not record.hatchAt,
				("%s: место %d — %s, зона %s / %s"):format(
					message,
					slot,
					tostring(record.rarity),
					tostring(record.zone),
					tostring(entry.zone)
				)
			)
			check(
				pool[record.id] and not seen[record.id],
				("%s: место %d — %s не из зоны или второй такой же"):format(
					message,
					slot,
					record.id
				)
			)
			seen[record.id] = true
		end
	end

	local function robotTest(name: string, fn: (any, any, Context) -> ())
		test(name, function(A, B, ctx)
			local function loudDay()
				TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
				task.wait(0.3)
			end
			present(A)
			loudDay()
			NeighborService.Hold(false)
			local ok, err = pcall(fn, A, B, ctx)
			NeighborService.Hold(true)
			QuietNightService.Owners = nil
			loudDay()
			if not ok then
				error(err, 0)
			end
			check(NeighborService.Current() == nil, "робот остался после Hold")
			for _, plot in PlotService.GetPlots() do
				check(
					plot.owner == nil or not NeighborRules.Is(plot.owner),
					"участок робота не освободился"
				)
				check(
					plot.model:GetAttribute("Neighbor") == nil or plot.owner ~= nil,
					"на свободном участке метка робота"
				)
			end
		end)
	end

	robotTest(
		"D136 робот: игрок один — робот в музее, подготовка и ночь громкие; украл Эпического и донёс без ожидания сохранений, вторая кража той же ночью — отказ; сменилась зона — монстры новые, утром роботу не платят",
		function(A, _, _)
			local far, near1 = 8, 1
			DataService.GetData(A).strength = strengthFor(far)
			local host = robot("один игрок")
			local plot = plotOf(host)
			check(
				plot.model:GetAttribute("Neighbor") == true
					and plot.model:GetAttribute("OwnerName") == NeighborRules.Name
					and plot.model:GetAttribute("OwnerUserId") == host.UserId,
				"участок не помечен"
			)
			check(
				plot.level == cfg.LevelMin and DataService.GetData(host).museumLevel == cfg.LevelMin,
				"уровень музея робота " .. plot.level
			)
			local root = host.Character.PrimaryPart
			check(root.Transparency == 1 and root.Position.Y > 400, "тело робота на виду")
			stands(host, far, "зона 8")

			TimeService.SkipTo("Preparation", GameConfig.Time.QuietLead + 1, true)
			local prep = TimeService.Current().endsAt
			task.wait(prep - GameTime.Now() + 0.5)
			check(
				TimeService.Current().phase == "Preparation" and GameTime.Quiet() == nil,
				"с роботом подготовки нет: " .. TimeService.Current().phase
			)
			check(
				ReplicatedStorage:GetAttribute("RaidNobody") == nil,
				"«грабить некого», а робот здесь"
			)
			check(
				next(DefenseService.Handlers.Museum(host.UserId).installed) == nil,
				"защита до первой кражи"
			)
			check(toPhase("DoomNight").phase == "DoomNight", "с роботом ночь не громкая")

			local uid = ItemRegistry.GetSlotItem(host.UserId, 1) :: string
			local id = DataService.GetData(host).items[uid].id
			steal(A, host, 1)
			check(ItemRegistry.GetCarriedBy(A) == uid, "не украдено: " .. table.concat(A:Notices(), "; "))
			-- сдача — в одном кадре: ни журнала, ни «wait»
			near(A, plotOf(A).chest)
			MoveGuard.Mark(A)
			local finished = false
			task.spawn(function()
				InventoryService.Handlers.StoreCarried(A, plotOf(A))
				finished = true
			end)
			local record, entry = DataService.GetData(A).items[uid], ItemRegistry.Get(uid) :: any
			check(finished and record, "сдача чего-то ждёт")
			check(
				entry.state == "Stored" and entry.owner == A.UserId and DataService.GetData(host).items[uid] == nil,
				"монстр не у вора: " .. entry.state
			)
			check(
				record.pending == nil and record.from == nil,
				"у вора «wait» или хозяин, которого не дождаться"
			)
			check(
				record.id == id and record.rarity == "Epic" and record.zone == far,
				"особь изменилась: " .. tostring(record.zone)
			)
			check(DataService.GetData(A).stats.thefts == 1, "удачная кража не записана")
			rested(A)
			A:ClearSent()
			steal(A, host, 2)
			check(
				ItemRegistry.GetCarriedBy(A) == nil and DataService.CountItems(host) == #cfg.Monsters - 1,
				"вторая кража за ночь удалась"
			)
			check(#A:Notices() > 0, "отказ без строки")

			-- утро: роботу не платят; к обычной ночи вор слабее — монстры другой зоны, все места заняты
			toPhase("Day")
			check(DataService.GetData(host).coins == 0, "робот получил монеты")
			DataService.GetData(A).strength = 0
			toPhase("Night")
			check(
				waitUntil(function()
					return NeighborService.Handlers.Zone() == near1 and DataService.CountItems(host) == #cfg.Monsters
				end, 15),
				"обычной ночью монстры не обновились"
			)
			stands(host, near1, "зона 1")
			check(
				toPhase("Preparation").phase == "Preparation",
				"вторая подготовка — не громкая"
			)
			local installed = DefenseService.Handlers.Museum(host.UserId).installed
			check(
				installed.Door and not installed.Trap,
				"после первой удачной кражи у робота нет двери или есть ловушка"
			)
		end
	)

	robotTest(
		"D136 робот: ученику одному не нужен, но и «грабить некого» не пишут; доучился — пришёл; вошёл второй, у которого можно украсть, — ушёл через 60 с",
		function(A, B, ctx)
			local data = DataService.GetData(A)
			local guide = data.guide
			data.guide = { step = 1 }
			NeighborService.Handlers.Check(cfg.CheckSeconds)
			check(NeighborService.Current() == nil, "робот пришёл к ученику")
			check(
				waitUntil(function()
					return ReplicatedStorage:GetAttribute("RaidNobody") == nil
				end, 5),
				"ученику пишут, что грабить некого"
			)
			data.guide = guide
			local host = robot("доучился")

			displayOwn(ctx, B, 1)
			giveSpares()
			NeighborService.Handlers.Check(0) -- нужен: счёт сначала
			present(A, B)
			NeighborService.Handlers.Check(cfg.IdleSeconds - 20)
			check(NeighborService.Current() == host, "ушёл раньше времени")
			NeighborService.Handlers.Check(20)
			check(NeighborService.Current() == nil, "есть кого грабить, а робот не ушёл")
			check(host.Parent == nil and host.Character.Parent == nil, "тело робота осталось")
		end
	)

	robotTest(
		"D136 робот: последний участок в Судную ночь — живому игроку: робот вышел сразу, кто нёс его монстра — получил деньги, монстра нет ни у кого",
		function(A, _, ctx)
			local host = robot("один игрок")
			local home = plotOf(host)
			check(toPhase("Preparation").phase == "Preparation", "подготовка не громкая")
			check(toPhase("DoomNight").phase == "DoomNight", "ночь не громкая")
			steal(A, host, 1)
			local uid = ItemRegistry.GetCarriedBy(A)
			check(uid, "не украдено: " .. table.concat(A:Notices(), "; "))
			local coins = DataService.GetData(A).coins
			A:ClearSent()
			local last: any = nil
			for i = 1, 5 do
				check(NeighborService.Current() == host, "робот вышел, пока участки были")
				if PlotService.FreeCount() == 0 then
					last = TestPlayer.new("Тест_пятый")
					ctx.track(last)
					check(join(last), "живому игроку участка не дали")
					break
				end
				local C = TestPlayer.new("Тест_ещё" .. i)
				ctx.track(C)
				check(join(C), "свободный участок не дали")
			end
			check(last and NeighborService.Current() == nil, "робот не уступил участок")
			check(
				home.owner == last
					and home.model:GetAttribute("Neighbor") == nil
					and home.model:GetAttribute("OwnerUserId") == last.UserId,
				"участок робота — не у пятого"
			)
			check(
				ItemRegistry.GetCarriedBy(A) == nil and ItemRegistry.Get(uid) == nil and countUid(uid) == 0,
				"украденный монстр остался"
			)
			check(
				DataService.GetData(A).coins > coins and A:WasNotified("Theft.OwnerLeft"),
				"вору не заплатили: " .. table.concat(A:Notices(), "; ")
			)
			check(DataService.CountItems(last) == 0, "у пятого монстры робота")
		end
	)

	robotTest(
		"D136 робот: вор вышел в миг сдачи — монстр у него один и без «wait», вошёл снова — он в инвентаре",
		function(A, _, ctx)
			local host = robot("один игрок")
			check(toPhase("DoomNight").phase == "DoomNight", "ночь не громкая")
			steal(A, host, 2)
			local uid = ItemRegistry.GetCarriedBy(A) :: string
			check(uid, "не украдено: " .. table.concat(A:Notices(), "; "))
			deliverHome(A)
			local userId = A.UserId
			leave(A)
			local again = TestPlayer.new("Тест_A_снова")
			again.UserId = userId
			ctx.track(again)
			check(join(again), "повторный вход вора не удался")
			present(again)
			local record, entry = DataService.GetData(again).items[uid], ItemRegistry.Get(uid)
			check(record and record.pending == nil, "после входа монстр ждёт робота")
			check(
				entry and entry.state == "Stored" and entry.owner == again.UserId,
				"монстра нет в инвентаре"
			)
			check(
				DataService.GetData(host).items[uid] == nil and countUid(uid) == 0,
				"монстр остался и у робота"
			)
		end
	)
end

test(
	"Кнопки владельца: Tutorial — шаг 1 и профиль новичка в той же сессии; музей и руки пусты, доход шаг не двигает",
	function(A, _B, ctx)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		local GuideService = require(Server.Services.GuideService) :: any
		ensureDay()
		local ok, err = pcall(function()
			displayOwn(ctx, A, 2, TEST_ITEM, "Rare")
			carry(ctx, A, TEST_ITEM)
			local data, session = DataService.GetData(A), DataService.Handlers.Profile(A)
			data.museumLevel, data.coins, data.throw.record = 5, 12345, 900
			DataService.AddStrength(A, 500)
			A:ClearSent()
			OwnerTestService.Handlers.Tutorial(A)

			check(A.kicked == nil and A.Parent ~= nil, "игрока выкинуло: " .. tostring(A.kicked))
			check(
				DataService.Handlers.Profile(A) == session and session:IsActive(),
				"сессия профиля закончилась"
			)
			data = DataService.GetData(A)
			check(data.guide.step == 1 and A:GetAttribute("GuideStep") == 1, "шаг " .. tostring(data.guide.step))
			local sent = lastSent(A, "GuideChanged")
			check(sent and sent.step == "Strip" and sent.index == 1, "клиенту не ушёл шаг 1")
			check(
				next(data.items) == nil
					and data.museumLevel == 1
					and data.coins == 0
					and data.strength == 0
					and data.throw.record == 0,
				"профиль — не как у новичка"
			)
			check(
				data.items ~= ProfileTemplate.items and data.throw ~= ProfileTemplate.throw,
				"профиль ссылается на таблицы шаблона"
			)
			check(
				#ItemRegistry.GetOwnedBy(A.UserId) == 0 and ItemRegistry.GetCarriedBy(A) == nil,
				"в реестре остались предметы"
			)
			local plot = plotOf(A)
			check(
				#plot.exhibits:GetChildren() == 0 and plot.level == 1,
				"музей не пуст или не 1-го уровня"
			)
			for slot, showcase in plot.showcases do
				check(not showcase:GetAttribute("Occupied"), ("место %d занято"):format(slot))
			end
			check(
				A:GetAttribute("Coins") == 0 and A:GetAttribute("Strength") == 0 and A:GetAttribute("Income") == 0,
				"монеты, сила или доход у клиента прежние"
			)
			local root = A.Character.PrimaryPart :: BasePart
			check(
				(root.Position - MapLayout.Spawn.position).Magnitude < 8,
				"игрок не на точке появления"
			)

			-- такт дохода не перескакивает на шаг 5 («Paid»), событие шага 1 ведёт к шагу 2
			IncomeService.Handlers.Tick({ A })
			check(data.guide.step == 1, "доход сдвинул шаг: " .. data.guide.step)
			check(GuideService.Event(A, "Board") == 2, "после посадки в пушку — не шаг 2")

			-- новичок снова играет: предмет встаёт на место
			settle()
			displayOwn(ctx, A, 1, TEST_ITEM)

			-- в подготовку и ночью шаги закрыты, сразу после «Raid» до этого — секунды: наступает новый день
			for _, phase in { "Preparation", "Night", "Raid" } do
				if phase == "Raid" then
					OwnerTestService.Handlers.Raid(A)
				else
					TimeService.SkipTo(phase :: any, -2)
				end
				OwnerTestService.Handlers.Tutorial(A)
				local now, state = GameTime.Now(), TimeService.Current()
				check(
					state.phase == "Day" and GameTime.ExhibitLock(now) == nil and state.endsAt - now > 60,
					phase
						.. ": день не наступил, экспонаты закрыты или дня мало"
				)
			end
		end)
		ownerButtonsCleanup()
		check(ok, tostring(err))
	end
)

test(
	"Кнопки владельца: Tutorial забывает прежнюю Судную ночь — память подсказок новая, строка и пульс щита убраны",
	function(A, _B, ctx)
		local OwnerTestService = require(Server.Services.OwnerTestService) :: any
		local RaidGuideService = require(Server.Services.RaidGuideService)
		ensureDay()
		local ok, err = pcall(function()
			displayOwn(ctx, A, 1)
			local data = DataService.GetData(A)
			data.newcomer, data.coins = { hint = 0, shown = {} }, 1e5
			TimeService.SkipTo("Preparation", -3)
			RaidGuideService.Handlers.Serve(A, GameConfig.Guide.NoteHold)
			local hint = lastSent(A, Remotes.Names.RaidHint)
			check(
				hint and hint.door == true,
				"подсказки о двери нет — проверять нечего"
			)
			local before = RaidGuideService.Handlers.Session(A)
			before.night = 1 -- была ночь, в которую было что терять: из неё вышел бы итог утра

			A:ClearSent()
			OwnerTestService.Handlers.Tutorial(A)
			local cleared = false
			for _, event in A.Sent do
				if event.name == Remotes.Names.RaidHint then
					cleared = event.args[1] == nil
				end
			end
			check(cleared, "подсказка и пульс щита остались на экране")
			local after = RaidGuideService.Handlers.Session(A)
			check(
				after ~= before and after.night == nil and after.sent == nil and not after.guiding,
				"память подсказок осталась от прежнего профиля"
			)
		end)
		ownerButtonsCleanup()
		check(ok, tostring(err))
	end
)

-- Загоны (D123 п. 2) ─────────────────────────────────────────────────────────────────────────────────────────
do
	local WALKER, STANDER = "Z3BonsaiCrab", "Z1Glowpuff" -- Редкими: гуляет; стоит на тумбе (Shared/PenRules)
	local STEP = GameConfig.Museum.PedestalRoom.Step

	test(
		"D123 загон: Редкий → Эпический, загон → пусто, вор снял Обычного — кто стоял внутри новой тумбы, на полу перед табличкой; в загон встают, никого не двигая",
		function(A, B, ctx)
			if not X3 then
				ctx.note("загоны — только у музея ×3")
				return
			end
			ensureDay()
			local PedestalRoom = require(Server.Util.PedestalRoom)
			local plot = plotOf(A)
			PedestalRoom.Extra[A], PedestalRoom.Extra[B] = true, true
			local ok, err = pcall(function()
				local function floorOf(slot: number): CFrame
					local showcase = plot.showcases[slot]
					return showcase.CFrame * CFrame.new(0, -showcase.Size.Y / 2, 0)
				end
				local function put(player: any, slot: number, x: number, z: number)
					player:MoveTo((floorOf(slot) * CFrame.new(x, 1, z)).Position)
				end
				local function is(player: any, slot: number, x: number, z: number, message: string)
					local pos = floorOf(slot):PointToObjectSpace(player.Character.PrimaryPart.Position)
					check(
						math.abs(pos.X - x) < 0.05 and math.abs(pos.Z - z) < 0.05,
						("%s: в (%.1f, %.1f), ждали (%.1f, %.1f)"):format(message, pos.X, pos.Z, x, z)
					)
				end
				local function exitAt(slot: number): number
					return PartBuilder.PlaqueAt(plot.showcases[slot]).Z - MuseumSet.Reach.PlaqueAhead
				end
				local function sized(slot: number, width: number, pen: boolean, message: string)
					local size = plot.showcases[slot].Size
					check(
						math.abs(size.X - width) < 0.01 and (size.Y <= STEP) == pen,
						("%s: место %s"):format(message, tostring(size))
					)
				end
				local empty = Layout.Pedestal.Common[1]

				-- пусто → Редкий в загоне: пол ниже 0.5, стоявшие остались
				put(B, 2, 10, 0)
				local rare = displayOwn(ctx, A, 2, WALKER, "Rare")
				sized(2, 33, true, "Редкий")
				is(B, 2, 10, 0, "загон сдвинул соседа")
				-- Редкий в загоне → Эпический: тумба выросла сквозь обоих
				near(A, plot.chest)
				local epic = carry(ctx, A, WALKER, "Epic")
				InventoryService.Handlers.StoreCarried(A, plot)
				check(
					(ItemRegistry.Get(epic) :: any).state == "Stored",
					"Эпический не в инвентаре"
				)
				settle()
				put(A, 2, 3, -10)
				InventoryService.Handlers.Action(A, "Replace", epic, 2)
				check((ItemRegistry.Get(epic) :: any).state == "Displayed", "Эпический не встал")
				check((ItemRegistry.Get(rare) :: any).state == "Stored", "Редкий не в инвентаре")
				sized(2, Layout.Pedestal.Epic[1], false, "Эпический")
				is(A, 2, 0, exitAt(2), "хозяин после Эпического")
				is(B, 2, 0, exitAt(2), "сосед после Эпического")
				settle()

				-- загон → пусто (сняли): кто у центра — перед табличкой, кто у края поля — на месте
				local shown = displayOwn(ctx, A, 3, WALKER, "Common")
				sized(3, 24, true, "Обычный")
				check(
					GameConfig.Museum.DisplayDistance + PartBuilder.Reach(plot.showcases[3], "Replace") == 18,
					"«Заменить» у Обычного не с 18"
				)
				put(A, 3, 0, -5)
				put(B, 3, 10, 0)
				settle()
				InventoryService.Handlers.Action(A, "Remove", shown)
				check((ItemRegistry.Get(shown) :: any).state == "Stored", "Обычный не снят")
				sized(3, empty, false, "после снятия")
				is(A, 3, 0, exitAt(3), "хозяин после снятия")
				is(B, 3, 10, 0, "сосед у края поля")
				task.wait(GameConfig.Museum.PedestalRoom.Recheck + 0.2)

				-- вор снял Обычного, стоя на поле
				displayOwn(ctx, A, 3, WALKER, "Common")
				farAway(A)
				doomNight()
				put(B, 3, 0, -5)
				TheftService.Handlers.Begin(B, plot, 3)
				task.wait(GameConfig.Theft.HoldSeconds + 0.1)
				TheftService.Handlers.Complete(B, plot, 3)
				check(ItemRegistry.GetCarriedBy(B) ~= nil, "вор не унёс Обычного")
				sized(3, empty, false, "после кражи")
				is(B, 3, 0, exitAt(3), "вор после кражи")
				put(B, 3, 0, -5)
				check(
					(MoveGuard.Step(B)),
					"запоздавший пакет вора, которого перенёс сервер, — нарушение"
				)
			end)
			PedestalRoom.Extra[A], PedestalRoom.Extra[B] = nil, nil
			if not ok then
				error(err, 0)
			end
		end
	)

	test(
		"D123 загон: обмен занятых мест меняет и вид, и табличку — Обычный ↔ Эпический, Обычный ↔ Редкий",
		function(A, _B, ctx)
			if not X3 then
				ctx.note("загоны — только у музея ×3")
				return
			end
			ensureDay()
			local plot = plotOf(A)
			-- вид места: меши тумбы или бортики загона и тексты таблички
			local function look(slot: number): string
				local showcase = plot.showcases[slot]
				local list = { tostring(showcase.Size), tostring(showcase.Plaque.Size) }
				for _, d in showcase.Dress:GetChildren() do
					table.insert(list, ("%s %s %s"):format(d.Name, tostring(d.Size), tostring(d.Color)))
				end
				for _, name in { "Title", "Sub" } do
					table.insert(list, showcase.Plaque.Text[name].Text)
				end
				return table.concat(list, "; ")
			end
			local common = displayOwn(ctx, A, 2, STANDER, "Common")
			settle()
			displayOwn(ctx, A, 3, WALKER, "Epic")
			settle()
			displayOwn(ctx, A, 4, WALKER, "Rare")
			settle()
			local function swap(from: number, to: number, message: string)
				local mine, other = look(from), look(to)
				check(mine ~= other, message .. ": места не отличить")
				InventoryService.Handlers.Action(A, "Move", common, to)
				settle()
				check(ItemRegistry.GetSlotItem(A.UserId, to) == common, message .. ": обмен не прошёл")
				check(look(to) == mine, ("%s: место %d — %s"):format(message, to, look(to)))
				check(look(from) == other, ("%s: место %d — %s"):format(message, from, look(from)))
			end
			swap(2, 3, "Обычный ↔ Эпический")
			swap(3, 4, "Обычный ↔ Редкий")
		end
	)

	test(
		"D123 загон: пол твёрдый и виден, бортики — нет; Walk, WalkSize и WalkFrom — при постановке, повороте и входе; подсказки и проверка сервера — одни числа; крупный Редкий — на тумбе",
		function(A, B, ctx)
			if not X3 then
				ctx.note("загоны — только у музея ×3")
				return
			end
			ensureDay()
			local plot = plotOf(A)
			local showcase = plot.showcases[2]
			local function prompts(want: { [string]: number }, message: string)
				local seen = 0
				for _, d in showcase:GetChildren() do
					local action = d:IsA("ProximityPrompt") and d:GetAttribute("Action")
					if action and want[action] then
						seen += 1
						check(
							math.abs(d.MaxActivationDistance - want[action]) < 0.01,
							("%s, %s: с %.2f"):format(message, action, d.MaxActivationDistance)
						)
					end
				end
				check(seen == 3, message .. ": подсказок " .. seen)
			end
			prompts({ Steal = 14, Display = 13.5, FromStorage = 13.5 }, "пустое место")

			local uid = displayOwn(ctx, A, 2, WALKER, "Rare")
			local function walks(message: string)
				local part = (ItemRegistry.Get(uid) :: any).part :: BasePart
				local center = part:GetAttribute("Walk")
				check(
					typeof(center) == "CFrame" and center:FuzzyEq(part.CFrame, 1e-3),
					message .. ": Walk — не там, где монстр"
				)
				local off = showcase.CFrame:PointToObjectSpace(part.Position)
				check(
					math.abs(off.X) < 0.01 and math.abs(off.Z) < 0.01,
					message .. ": сервер поставил не в центр"
				)
				check(part:GetAttribute("WalkSize") == 33, message .. ": поле не 33")
				local left = part:GetAttribute("WalkFrom") - workspace:GetServerTimeNow()
				check(left > 7 and left <= 8, ("%s: пойдёт через %.1f с"):format(message, left))
			end
			walks("постановка")
			check(
				showcase.Transparency == 0 and showcase.CanCollide,
				"пол загона не виден или не твёрдый"
			)
			local rims = 0
			for _, d in showcase:GetDescendants() do
				if d:IsA("BasePart") and d.Name == "Rim" then
					rims += 1
					check(not d.CanCollide and not d.CanQuery, "бортик твёрдый")
				end
			end
			check(rims == 4, "бортиков " .. rims)
			prompts({ Steal = 16.25, Display = 15.75, FromStorage = 15.75 }, "Редкий в загоне")
			check(
				GameConfig.Museum.DisplayDistance + PartBuilder.Reach(showcase, "Replace") == 22.5,
				"«Заменить» не с 22.5"
			)
			settle()
			MuseumService.Handlers.Rotate(A, uid)
			walks("поворот")

			-- «Украсть»: сервер пускает с того же расстояния, что подсказка (+ ReachSlack на сеть), и не дальше
			doomNight()
			local limit = 16.25 + GameConfig.Theft.ReachSlack
			for _, case in { { limit + 0.3, "Displayed" }, { limit - 0.3, "Lifting" } } do
				rested(B)
				settle()
				B:MoveTo((showcase.CFrame * CFrame.new(0, 0, -case[1])).Position)
				TheftService.Handlers.Begin(B, plot, 2)
				local state = (ItemRegistry.Get(uid) :: any).state
				check(state == case[2], ("«Украсть» с %.2f: %s"):format(case[1], state))
			end
			TheftService.Handlers.Cancel(B)

			MuseumService.UnloadMuseum(A)
			check(
				showcase.Size.Y > STEP and showcase.Transparency == 1,
				"хозяин вышел, а загон остался"
			)
			MuseumService.LoadMuseum(A)
			walks("вход")

			ensureDay()
			near(A, plot.showcases[3])
			local big = displayOwn(ctx, A, 3, STANDER, "Rare")
			local part = (ItemRegistry.Get(big) :: any).part :: BasePart
			check(plot.showcases[3].Size.Y > STEP, "крупный Редкий — в загоне")
			check(
				part:GetAttribute("Walk") == nil and part:GetAttribute("WalkFrom") == nil,
				"крупный Редкий на тумбе, а гуляет"
			)
		end
	)
end

-- D143: тесты магазина за Robux — своим файлом (у этого почти кончились 200 local)
require(Server.Tests.StoreTests).Add({
	test = test,
	check = check,
	new = TestPlayer.new,
	join = join,
	leave = leave,
	plotOf = plotOf,
	carry = carry,
	displayOwn = displayOwn,
	settle = settle,
	lastSent = lastSent,
	farAway = farAway,
	face = face,
	doomNight = doomNight,
	ensureDay = ensureDay,
	eventually = eventually,
	giveLovibums = giveLovibums,
	throwRolls = throwRolls,
	throwOnce = throwOnce,
	throwCleanup = throwCleanup,
	-- показ окончен, пойманное из рук — убрать
	clearHands = function(player: any)
		ThrowService.Shown(player)
		CarryService.LoseCarried(player, "тест")
	end,
	spot = SPOT,
})

local ServerTests = {}

-- Прогоняет все тесты по очереди: свежие игроки A и B на каждый, после — выход и уборка. Отчёт строкой.
-- filter — часть имени: прогнать только подходящие тесты (долгие бои удобно запускать отдельно).
-- plots — какие участки игроки A и B занимают первыми, например { 5, 2 } (повёрнутый, тумба с другой стороны); занятый
-- настоящим игроком пропускается. nil — обычный порядок.
local function run(filter: string?, plots: { number }?): string
	if plots then
		local usual = MapLayout.PlotOrder
		local order = table.clone(plots)
		for _, index in usual do
			if not table.find(order, index) then
				table.insert(order, index)
			end
		end
		MapLayout.PlotOrder = order
		local ok, report = pcall(run, filter)
		MapLayout.PlotOrder = usual
		return if ok then report else error(report, 0)
	end
	local lines, passed, total = {}, 0, 0
	for _, case in tests do
		-- D46: в подготовку, Судную ночь и 10 с доставки экспонаты не меняются — каждый тест начинается днём
		-- (тест краж мог упасть посреди Судной ночи).
		if GameTime.ExhibitLock(GameTime.Now()) then
			TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 5))
		end
		if filter and not string.find(case.name, filter, 1, true) then
			continue
		end
		if not GameConfig.Throw.OldLoop and oldLoop(case.name) then
			table.insert(lines, "SKIP " .. case.name .. " (старый цикл выключен, D75)")
			continue
		end
		total += 1
		local A, B = TestPlayer.new("Тест_A"), TestPlayer.new("Тест_B")
		local tracked = { A, B }
		local notes: { string } = {}
		local ctx: Context = {
			track = function(player)
				table.insert(tracked, player)
			end,
			items = {},
			note = function(text)
				table.insert(notes, text)
			end,
		}
		local started = DateTime.now().UnixTimestampMillis
		local ok, err = pcall(function()
			check(join(A), "A не вошёл")
			check(join(B), "B не вошёл")
			case.fn(A, B, ctx)
		end)
		for _, player in tracked do
			if player.Parent ~= nil then
				leave(player)
			elseif player.Character.Parent then
				player.Character:Destroy()
			end
		end
		for _, uid in ctx.items do
			local entry = ItemRegistry.Get(uid)
			if entry and entry.state == "OnMap" then
				ItemRegistry.Discard(uid, "уборка после теста")
				if entry.part then
					entry.part:Destroy()
				end
			end
		end
		if ok then
			passed += 1
		end
		local mark = if ok then "OK  " else "FAIL"
		local reason = if ok then "" else ": " .. tostring(err)
		local seconds = (DateTime.now().UnixTimestampMillis - started) / 1000
		table.insert(lines, ("%s %s (%.1f с)%s"):format(mark, case.name, seconds, reason))
		for _, text in notes do
			table.insert(lines, "       · " .. text)
		end
	end
	table.insert(lines, 1, ("Серверные тесты: %d из %d пройдено"):format(passed, total))
	return table.concat(lines, "\n")
end

function ServerTests.Run(filter: string?, plots: { number }?): string
	if not RunService:IsStudio() then
		return "Серверные тесты запускаются только в Studio"
	end
	-- Робо-музей (D136) сам не приходит: он занял бы участок и сделал бы ночи тестов громкими
	local NeighborService = require(Server.Services.NeighborService)
	NeighborService.Hold(true)
	local ok, report = pcall(run, filter, plots)
	NeighborService.Hold(false)
	return if ok then report else error(report, 0)
end

return ServerTests
