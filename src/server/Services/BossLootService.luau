-- Предметы у боссов (D37): у каждого из 10 боссов 4 слота вокруг него — на постаментах (MapLayout.ArtSlots) или прямо
-- на площадке босса (MapLayout.Arenas, D43). Каждый слот независимо выбирает редкость по шансам группы босса
-- (Progression.BossLoot), затем предмет этой редкости из коллекции босса (Config/Items). После каждой ночи (на
-- рассвете) все 4 слота заполняются заново — нетронутые тоже, новые uid. Забранный предмет освобождает слот до
-- следующего рассвета. Забрать предмет — только победой над боссом: «Забрать» у предмета начинает бой (BattleService
-- через OnTakeRequest), на время боя предмет закреплён за бойцом, подсказки у занятого босса выключены. У боссов без
-- боя (пока 3–10) забрать без боя можно только в тестовом режиме Studio (GameConfig.Bosses.FreeTakeInStudio), в
-- опубликованной игре — нельзя.
-- D10, D125 п. 1: брошенный монстр, которого никто не поднял, мигает и возвращается в инвентарь бросившего.
-- Коллекция закрытого босса из живых существ (D64 п. 7) вне Studio и теста владельца не выставляется.
-- Зависит от BossService (ClosedAllowed), ItemRegistry, CarryService, InventoryService (TakeBack), TimeService,
-- Util/ItemFactory, Util/Validate, Util/Notify, Util/Log, World/MapLayout, World/SlotGlow, Shared/GameTime, Config.
-- D71: подсветка места (World/SlotGlow) — цвет редкости предмета на нём, пустое место — нейтральное.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Server = ServerScriptService.Server
local Battle = require(ReplicatedStorage.Shared.Config.Battle)
local BossService = require(Server.Services.BossService)
local CarryService = require(Server.Services.CarryService)
local InventoryService = require(Server.Services.InventoryService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local TimeService = require(Server.Services.TimeService)
local ItemFactory = require(Server.Util.ItemFactory)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local Validate = require(Server.Util.Validate)
local MapLayout = require(Server.World.MapLayout)
local SlotGlow = require(Server.World.SlotGlow)

type Slot = { boss: number, slot: number, point: CFrame, drop: number, uid: string?, reservedBy: any? }

local loot = GameConfig.Progression.BossLoot
local slots: { [number]: { [number]: Slot } } = {}
local pools: { [number]: { [string]: { string } } } = {} -- [босс][редкость] = id предметов
local looseTimers: { [string]: number } = {} -- uid → номер таймера D10
local timerCounter = 0
local glowOf: { [string]: { boss: number, slot: number } } = {} -- uid предмета у босса → его место (подсветка D71)
local itemsFolder: Folder
local random = Random.new()

local BossLootService = {}

-- Бой за предмет: задаёт BattleService. Возвращает true, если просьбу «Забрать» взял на себя бой этого босса.
BossLootService.OnTakeRequest = nil :: ((player: Player, boss: number, slot: number) -> boolean)?
local closed: { [number]: boolean } = {} -- босс занят боем или возвращается: подсказки выключены

-- Шансы редкостей (%) для босса boss.
function BossLootService.Chances(boss: number): { [string]: number }
	for _, tier in loot.Tiers do
		if boss >= tier.from and boss <= tier.to then
			return tier.chances
		end
	end
	error("Нет шансов для босса " .. tostring(boss))
end

-- Редкость одного слота босса boss (rng — для тестов).
function BossLootService.RollRarity(boss: number, rng: Random?): string
	local chances = BossLootService.Chances(boss)
	local roll = (rng or random):NextNumber(0, 100)
	for _, rarity in Rarities.Order do
		local chance = chances[rarity] or 0
		if chance > 0 and roll < chance then
			return rarity
		end
		roll -= chance
	end
	return Rarities.Order[1]
end

-- Предмет редкости rarity из коллекции босса (равные шансы). nil — в коллекции нет такой редкости.
function BossLootService.ChooseItem(boss: number, rarity: string, rng: Random?): string?
	local pool = pools[boss] and pools[boss][rarity]
	if not pool or #pool == 0 then
		return nil
	end
	return pool[(rng or random):NextInteger(1, #pool)]
end

-- Можно ли забрать предмет без боя: только тестовый режим Studio (D37), пока нет боя (этап 4).
function BossLootService.FreeTakeAllowed(): boolean
	return RunService:IsStudio() and GameConfig.DevMode and GameConfig.Bosses.FreeTakeInStudio
end

local tryTake: (Player, Slot) -> ()

local function addPrompt(part: BasePart, entry: Slot)
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "TakePrompt"
	prompt.ActionText = "Catch" -- D55: мини-игра «Ловибум», после поимки — бой
	prompt.ObjectText = Items[part:GetAttribute("ItemId") :: string].displayName
	prompt.HoldDuration = GameConfig.Catch.Game.PromptHold
	prompt.MaxActivationDistance = GameConfig.Catch.Game.PromptDistance
	prompt.RequiresLineOfSight = false
	prompt.Enabled = not closed[entry.boss]
	prompt.Parent = part
	prompt.Triggered:Connect(function(player)
		tryTake(player, entry)
	end)
end

-- Новый предмет в слоте (старый, если он ещё у босса, убирается). forced — какой именно (серверные тесты), иначе — по
-- шансам редкостей.
local function fill(entry: Slot, forced: string?)
	local old = entry.uid
	if old then
		local current = ItemRegistry.Get(old)
		if current and current.state == "AtBoss" then
			ItemRegistry.Discard(old, "обновление слотов босса (D37)")
			if current.part then
				current.part:Destroy()
			end
		end
		entry.uid = nil
	end
	entry.reservedBy = nil
	local itemId = forced
	if not itemId then
		local rarity = BossLootService.RollRarity(entry.boss)
		itemId = BossLootService.ChooseItem(entry.boss, rarity)
		-- Черновые коллекции боссов 3–10 неполные: нет нужной редкости — ближайшая ниже.
		local rank = Rarities.Rank(rarity)
		while not itemId and rank > 1 do
			rank -= 1
			itemId = BossLootService.ChooseItem(entry.boss, Rarities.Order[rank])
		end
	end
	if not itemId then
		Log.Warn(
			"BossLootService",
			("Босс %d: нет предмета нужной редкости"):format(entry.boss)
		)
		return
	end
	local part = ItemFactory.Create(itemId)
	part.Anchored = true
	part.CFrame = entry.point * CFrame.new(0, part.Size.Y / 2, 0)
	part:SetAttribute("Boss", entry.boss)
	part:SetAttribute("BossSlot", entry.slot)
	-- D55: живое существо — клиенты двигают его вокруг места Home (низ, CFrame) общей функцией Shared/CreatureMotion;
	-- Drop — высота места над полом зоны (убегая, существо спрыгивает с постамента)
	part:SetAttribute("Home", entry.point)
	part:SetAttribute("Drop", entry.drop)
	part.Parent = itemsFolder
	entry.uid = ItemRegistry.CreateAtBoss(itemId, part, entry.boss, entry.slot)
	glowOf[entry.uid :: string] = { boss = entry.boss, slot = entry.slot }
	SlotGlow.Paint(entry.boss, entry.slot, itemId)
	addPrompt(part, entry)
end

-- Заполнить заново все слоты всех боссов.
local function refresh()
	for _, bossSlots in slots do
		for _, entry in bossSlots do
			fill(entry)
		end
	end
	Log.Debug("BossLootService", "Слоты всех боссов обновлены")
end

-- Отдать предмет слота игроку в руки (после победы или в тестовом режиме). false — не получилось (руки заняты,
-- предмета уже нет); предмет тогда остаётся у босса.
local function give(player: Player, entry: Slot, rarity: string?): boolean
	local uid = entry.uid
	local item = uid and ItemRegistry.Get(uid)
	if not uid or not item or item.state ~= "AtBoss" or not item.part then
		return false
	end
	if not ItemRegistry.Transition(uid, "Carried", { carrier = player, rarity = rarity }) then
		return false
	end
	entry.uid = nil -- слот пуст до рассвета
	entry.reservedBy = nil
	-- D55: больше не живёт у босса — клиенты перестают двигать корень (дальше его ведёт перенос)
	for _, name in { "Home", "Drop", "CatchMode", "CatchSince", "CatchFace", "CatchAnchor" } do
		item.part:SetAttribute(name, nil)
	end
	local prompt = item.part:FindFirstChild("TakePrompt")
	if prompt then
		prompt:Destroy()
	end
	CarryService.RegisterMapItem(uid, item.part)
	CarryService.AttachCarried(player, uid)
	return true
end

tryTake = function(player: Player, entry: Slot)
	local uid = entry.uid
	local item = uid and ItemRegistry.Get(uid)
	if not uid or not item or item.state ~= "AtBoss" or not item.part then
		return
	end
	if closed[entry.boss] then
		Notify.Send(player, "The boss is busy — wait for the fight to end", "Stop")
		return
	end
	local hook = BossLootService.OnTakeRequest
	if hook and hook(player, entry.boss, entry.slot) then
		return
	end
	if not BossLootService.FreeTakeAllowed() then
		Notify.Send(player, "Beat the boss to take the item", "Stop")
		return
	end
	if GameTime.IsNight(TimeService.Current().phase) then
		return
	end
	if ItemRegistry.GetCarriedBy(player) then
		Notify.Send(player, "Your hands are full — carry away or sell the monster first", "Stop")
		return
	end
	if not Validate.IsNear(player, item.part.Position, GameConfig.Bosses.TakeDistance) then
		return
	end
	give(player, entry)
end

-- Предмет в слоте: uid и его Part (nil — слот пуст).
function BossLootService.SlotItem(boss: number, slot: number): (string?, BasePart?)
	local entry = slots[boss] and slots[boss][slot]
	local uid = entry and entry.uid
	local item = uid and ItemRegistry.Get(uid)
	if not uid or not item or item.state ~= "AtBoss" then
		return nil, nil
	end
	return uid, item.part
end

-- Подсказки «Забрать» у всех предметов босса: выключены, пока босс занят боем или возвращается.
function BossLootService.SetOpen(boss: number, open: boolean)
	closed[boss] = if open then nil else true
	for _, entry in slots[boss] or {} do
		local item = entry.uid and ItemRegistry.Get(entry.uid)
		local prompt = item and item.part and item.part:FindFirstChild("TakePrompt")
		if prompt then
			(prompt :: ProximityPrompt).Enabled = open
		end
	end
end

function BossLootService.IsOpen(boss: number): boolean
	return not closed[boss]
end

-- Закрепить предмет слота за бойцом на время боя (другие его не заберут).
function BossLootService.Reserve(boss: number, slot: number, player: any): boolean
	local entry = slots[boss] and slots[boss][slot]
	if not entry or not entry.uid or entry.reservedBy then
		return false
	end
	entry.reservedBy = player
	return true
end

-- Бой (или поимка) закончился без победы: предмет снова свободен (он не покидал своё место). D55: пойманное и
-- спрятанное в Ловибуме существо снова бродит у своего места (побег после поимки задаёт CatchService сам).
function BossLootService.Release(boss: number, slot: number)
	local entry = slots[boss] and slots[boss][slot]
	if entry then
		entry.reservedBy = nil
		local item = entry.uid and ItemRegistry.Get(entry.uid)
		if item and item.part and item.part:GetAttribute("CatchMode") == "Hidden" then
			for _, name in { "CatchMode", "CatchSince", "CatchFace", "CatchAnchor" } do
				item.part:SetAttribute(name, nil)
			end
		end
	end
end

-- Предмет слота — в руки тому, за кем он закреплён (поимка; D100: rarity — редкость особи, без неё — редкость вида).
-- false — не получилось, предмет остаётся у босса.
function BossLootService.Award(boss: number, slot: number, player: Player, rarity: string?): boolean
	local entry = slots[boss] and slots[boss][slot]
	if not entry or entry.reservedBy ~= player then
		return false
	end
	if not give(player, entry, rarity) then
		entry.reservedBy = nil
		return false
	end
	return true
end

-- D10: через LooseDespawnTime секунд без касания брошенный монстр возвращается в инвентарь бросившего (D125 п. 1),
-- последние LooseBlinkTime мигает. Вернуть некому — исчезает.
local function startLooseTimer(uid: string)
	local cfg = GameConfig.Spawn
	timerCounter += 1
	local timer = timerCounter
	looseTimers[uid] = timer
	task.spawn(function()
		task.wait(cfg.LooseDespawnTime - cfg.LooseBlinkTime)
		local blinkEnd = os.clock() + cfg.LooseBlinkTime
		local hidden = false
		while looseTimers[uid] == timer and os.clock() < blinkEnd do
			local entry = ItemRegistry.Get(uid)
			if not entry or not entry.part then
				return
			end
			hidden = not hidden
			ItemFactory.SetVisualTransparency(entry.part, if hidden then cfg.BlinkTransparency else 0)
			task.wait(cfg.BlinkInterval)
		end
		if looseTimers[uid] ~= timer then
			return
		end
		looseTimers[uid] = nil
		local entry = ItemRegistry.Get(uid)
		if not entry or entry.state ~= "OnMap" then
			return
		end
		if entry.droppedBy and InventoryService.TakeBack(entry.droppedBy, uid, true) then
			return
		end
		if ItemRegistry.Discard(uid, "лежал без дела (D10)") then
			if entry.part then
				entry.part:Destroy()
			end
		end
	end)
end

local function onRegistryChanged(uid: string, fromState: string, toState: string?, entry: ItemRegistry.Entry)
	-- предмет ушёл с места у босса (забрали, поймали, заменили на рассвете) — подсветка места гаснет (D71); реестр к этому
	-- времени уже стёр bossSlot, поэтому место — из своей таблицы glowOf
	local place = glowOf[uid]
	if place and fromState == "AtBoss" and toState ~= "AtBoss" then
		glowOf[uid] = nil
		local current = slots[place.boss] and slots[place.boss][place.slot]
		if not (current and current.uid and current.uid ~= uid) then
			SlotGlow.Paint(place.boss, place.slot, nil)
		end
	end
	if fromState == "Carried" and toState == "OnMap" then
		startLooseTimer(uid)
	elseif looseTimers[uid] and toState ~= "OnMap" then
		-- Подняли или удалили: таймер сброшен, предмет снова непрозрачный.
		looseTimers[uid] = nil
		if entry.part and not entry.part:GetAttribute("Veiled") then -- под завесой показа (ThrowService) — скрыт до конца
			ItemFactory.SetVisualTransparency(entry.part, 0)
		end
	end
end

function BossLootService.Init(world: Folder)
	for id, def in Items do
		if def.noDrop then
			continue -- noDrop — модель ещё не принята
		end
		pools[def.boss] = pools[def.boss] or {}
		pools[def.boss][def.rarity] = pools[def.boss][def.rarity] or {}
		table.insert(pools[def.boss][def.rarity], id)
	end
	for _, byRarity in pools do
		for _, pool in byRarity do
			table.sort(pool)
		end
	end
	itemsFolder = Instance.new("Folder")
	itemsFolder.Name = "Items"
	itemsFolder.Parent = world
	-- D64 п. 7: коллекция закрытого босса (живые существа, готовые к общему выпуску — босс 5) видна только там, где
	-- виден он сам (Studio с DevMode, тестовый сервер владельца); заготовки зон 6–10 стоят, как раньше
	local function unreleased(zone: number): boolean
		local cfg = Battle.Bosses[zone]
		if not (cfg and cfg.Closed) or BossService.ClosedAllowed() then
			return false
		end
		for _, byRarity in pools[zone] or {} do
			for _, id in byRarity do
				if Items[id].kind == "Creature" then
					return true
				end
			end
		end
		return false
	end
	for _, spec in MapLayout.ArtSlotPoints() do
		-- D75: старый цикл выключен — в зонах нет существ у боссов
		if unreleased(spec.zone) or not GameConfig.Throw.OldLoop then
			continue
		end
		slots[spec.zone] = slots[spec.zone] or {}
		local arena = MapLayout.Arenas[spec.zone]
		slots[spec.zone][spec.slot] = {
			boss = spec.zone,
			slot = spec.slot,
			point = spec.cframe,
			drop = if arena then arena.top else MapLayout.PedestalHeight,
			uid = nil,
		}
	end
	ItemRegistry.OnChanged(onRegistryChanged)
	refresh()
	TimeService.OnPhaseChanged(function(state, previous)
		if state.phase == "Day" and previous and GameTime.IsNight(previous.phase) then
			refresh()
		end
	end)
end

-- Для серверных тестов: слоты, обновление и попытка забрать.
BossLootService.Handlers = {
	Slots = function(): { [number]: { [number]: Slot } }
		return slots
	end,
	Refresh = refresh,
	-- положить в слот именно этот предмет (проверка каждого существа коллекции)
	FillWith = function(boss: number, slot: number, itemId: string)
		fill(slots[boss][slot], itemId)
	end,
	Take = function(player: Player, boss: number, slot: number)
		tryTake(player, slots[boss][slot])
	end,
}

return BossLootService
