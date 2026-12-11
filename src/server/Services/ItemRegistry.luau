-- Серверный реестр экземпляров предметов: uid → состояние и данные (DESIGN.md §1).
-- Единственное место, где меняется состояние; недопустимый переход = отказ + warn.
-- Редкость особи (D100): своя у каждого экземпляра (entry.rarity, Config/Rarities; пусто — редкость вида из
-- Config/Items); на видимом предмете — атрибут Rarity (подписи, свечение, клиент читают его).
-- Зависит от HttpService, Config/Items, Config/Rarities, Util/Log.

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerScriptService = game:GetService("ServerScriptService")

local Items = require(ReplicatedStorage.Shared.Config.Items)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local Log = require(ServerScriptService.Server.Util.Log)

-- Floor — построенный этаж музея-небоскрёба (этап B, только режим башни DEV): у владельца не больше одного Floor
-- каждого itemId (индекс floorIndex); номер этажа реестр не хранит — это позиция в профиле (TowerRules).
export type State = "AtBoss" | "OnMap" | "Carried" | "Displayed" | "Stored" | "Lifting" | "Stolen" | "Dropped" | "Floor"

export type Entry = {
	uid: string,
	itemId: string,
	state: State,
	carrier: Player?, -- кто несёт (Carried, Stolen)
	thief: Player?, -- кто снимает экспонат с постамента (Lifting) и несёт его (Stolen), D46
	owner: number?, -- UserId владельца (Displayed / Stored)
	slot: number?, -- номер витрины (Displayed)
	part: BasePart?, -- видимый предмет в мире (у Stored его нет)
	boss: number?, -- босс-источник (D37): с какого уровня предмет (для дохода, этап 6)
	bossSlot: number?, -- слот у босса, пока предмет там (AtBoss)
	-- редкость особи (D100): ключ Config/Rarities; задаётся при создании награды броска или при выдаче после
	-- поимки у босса (AtBoss → Carried) и дальше живёт вместе с записью (перенос, витрина, кража, сохранение);
	-- nil — редкость вида (Config/Items)
	rarity: string?,
	-- ступень биома 1…4, где поймано (D87 п.1: доход ступени); задаётся при создании награды броска и живёт вместе с
	-- записью, как rarity; nil — ступень I
	stage: number?,
}

local STAGES = 4 -- ступеней в биоме (= GameConfig.StagesPerBiome)

-- Своя редкость из лестницы D101 (Common…Legendary) или nil.
local function validRarity(rarity: any): string?
	return if type(rarity) == "string" and table.find(Rarities.Order, rarity) then rarity else nil
end

local function validStage(stage: any): number?
	return if type(stage) == "number"
			and stage == math.floor(stage)
			and stage >= 1
			and stage <= STAGES
		then stage
		else nil
end

type Listener = (uid: string, fromState: State, toState: State?, entry: Entry) -> ()

-- Полный граф переходов из DESIGN.md §1 (+ AtBoss, D37). Реализованы все, кроме Dropped (D37: добыча вора не
-- падает — при провале экспонат сразу возвращается на свой постамент). Пока экспонат крадут (Lifting, Stolen), его
-- владелец и постамент в записи сохраняются (owner, slot), постамент остаётся за ним: возврат — на то же место.
local ALLOWED: { [State]: { [State]: boolean } } = {
	AtBoss = { Carried = true }, -- забрать у босса (после победы, этап 4; пока — тестовый режим Studio)
	OnMap = { Carried = true },
	Carried = { OnMap = true, Displayed = true, Stored = true },
	Displayed = { Stored = true, Lifting = true },
	Stored = { Displayed = true, Floor = true }, -- Floor: постройка этажа (этап B)
	Lifting = { Stolen = true, Displayed = true },
	Stolen = { Displayed = true, Stored = true, Dropped = true },
	Dropped = { Displayed = true },
	Floor = { Stored = true }, -- снять этаж: только DEV-команда RemoveFloor (этап B); кража этажа — этап E
}

local entries: { [string]: Entry } = {}
local carrierIndex: { [Player]: string } = {} -- кто что несёт
local slotIndex: { [number]: { [number]: string } } = {} -- [владелец][витрина] = uid
local floorIndex: { [number]: { [string]: string } } = {} -- [владелец][itemId] = uid построенного этажа
local listeners: { Listener } = {}

local ItemRegistry = {}

local function refuse(uid: string, fromState: string, toState: string, reason: string): (boolean, string)
	Log.Warn("ItemRegistry", ("Отказ %s → %s (uid %s): %s"):format(fromState, toState, uid, reason))
	return false, reason
end

-- Носитель — настоящий игрок; в Studio ещё и тестовый игрок серверных тестов (Server/Tests/TestPlayer).
local function isCarrier(value: any): boolean
	if typeof(value) == "Instance" then
		return value:IsA("Player")
	end
	return RunService:IsStudio() and type(value) == "table" and value.IsTestPlayer == true
end

local function snapshot(entry: Entry): Entry
	return table.freeze(table.clone(entry))
end

local function notify(uid: string, fromState: State, toState: State?, entry: Entry)
	local copy = snapshot(entry)
	for _, listener in listeners do
		task.spawn(listener, uid, fromState, toState, copy)
	end
end

-- Снимает экземпляр со всех индексов текущего состояния (вызывается только после всех проверок).
local function detach(entry: Entry)
	if entry.carrier then
		carrierIndex[entry.carrier] = nil
		entry.carrier = nil
	end
	entry.thief = nil
	if entry.owner and entry.slot then
		local slots = slotIndex[entry.owner]
		if slots and slots[entry.slot] == entry.uid then
			slots[entry.slot] = nil
		end
	end
	if entry.owner then
		local floors = floorIndex[entry.owner]
		if floors and floors[entry.itemId] == entry.uid then
			floors[entry.itemId] = nil
		end
	end
	entry.owner = nil
	entry.slot = nil
	entry.bossSlot = nil
end

local function occupySlot(entry: Entry, owner: number, slot: number)
	slotIndex[owner] = slotIndex[owner] or {}
	slotIndex[owner][slot] = entry.uid
	entry.owner = owner
	entry.slot = slot
end

local function isSlotFree(owner: number, slot: number): boolean
	local slots = slotIndex[owner]
	return slots == nil or slots[slot] == nil
end

-- Подписка на любые изменения: listener(uid, было, стало (nil = удалён), копия записи).
function ItemRegistry.OnChanged(listener: Listener)
	table.insert(listeners, listener)
end

-- Редкость особи записи (D100): своя или, если её нет (старые сохранения, предметы с карты и у босса), — редкость
-- вида; Secret старых каталогов — Легендарный (D101: редкостей 4).
function ItemRegistry.RarityOf(entry: { itemId: string, rarity: string? }): string
	local def = Items[entry.itemId]
	return Rarities.Normalize(entry.rarity or (def and def.rarity))
end

-- Новый экземпляр на карте. uid выдаётся здесь и только здесь.
function ItemRegistry.CreateOnMap(itemId: string, part: BasePart): string
	assert(Items[itemId], "Нет предмета в Config/Items: " .. tostring(itemId))
	local uid = HttpService:GenerateGUID(false)
	while entries[uid] do
		uid = HttpService:GenerateGUID(false)
	end
	entries[uid] = { uid = uid, itemId = itemId, state = "OnMap", part = part }
	part:SetAttribute("ItemUid", uid)
	part:SetAttribute("Rarity", ItemRegistry.RarityOf(entries[uid]))
	Log.Debug("ItemRegistry", ("Появился %s (%s)"):format(itemId, uid))
	return uid
end

-- Награда броска (D75): новый экземпляр существа биома biome с уже разыгранной редкостью особи (D100) и ступенью,
-- где поймано (D87 п.1). Состояние OnMap — дальше обычный переход в руки (OnMap → Carried, граф §1 не меняется). uid
-- выдаётся здесь.
function ItemRegistry.CreateReward(
	itemId: string,
	part: BasePart,
	biome: number,
	rarity: string?,
	stage: number?
): string
	local uid = ItemRegistry.CreateOnMap(itemId, part)
	local entry = entries[uid]
	entry.boss = biome
	entry.stage = validStage(stage)
	entry.rarity = validRarity(rarity)
	part:SetAttribute("Stage", entry.stage)
	part:SetAttribute("Rarity", ItemRegistry.RarityOf(entry))
	return uid
end

-- Такой же монстр в музее владельца — повтор «Уже есть» для авто-продажи (D100, план D101 §7 п. 3): тот же вид той
-- же редкости особи (пустая редкость — редкость вида); uid выставленного экспоната или построенного этажа (DEV),
-- кроме exceptUid; nil — такого нет.
function ItemRegistry.FindTwin(owner: number, itemId: string, rarity: string?, exceptUid: string?): string?
	local want = Rarities.Normalize(validRarity(rarity) or (Items[itemId] and Items[itemId].rarity))
	for uid, entry in entries do
		if
			uid ~= exceptUid
			and entry.owner == owner
			and (entry.state == "Displayed" or entry.state == "Floor" or entry.state == "Lifting")
			and entry.itemId == itemId
			and ItemRegistry.RarityOf(entry) == want
		then
			return uid
		end
	end
	return nil
end

-- Новый экземпляр у босса boss в слоте slot (D37). uid выдаётся здесь.
function ItemRegistry.CreateAtBoss(itemId: string, part: BasePart, boss: number, slot: number): string
	local uid = ItemRegistry.CreateOnMap(itemId, part)
	local entry = entries[uid]
	entry.state = "AtBoss"
	entry.boss = boss
	entry.bossSlot = slot
	return uid
end

-- Учебное существо (D55): uid задан записью обучения (один на аккаунт, к нему привязана защита от кражи); как
-- предмет у босса 1 (AtBoss, слот 0) — дальше обычный переход в руки. false — такой uid уже есть.
function ItemRegistry.CreateTutorial(uid: string, itemId: string, part: BasePart): boolean
	if entries[uid] or not Items[itemId] then
		return false
	end
	entries[uid] = { uid = uid, itemId = itemId, state = "AtBoss", part = part, boss = 1, bossSlot = 0 }
	part:SetAttribute("ItemUid", uid)
	Log.Debug("ItemRegistry", ("Учебное существо %s (%s)"):format(itemId, uid))
	return true
end

-- Восстановление экспоната из сохранённого профиля (Displayed или Stored).
function ItemRegistry.Restore(
	uid: string,
	itemId: string,
	owner: number,
	place: string,
	slot: number?,
	part: BasePart?,
	rarity: string?,
	stage: number?
): (boolean, string?)
	if entries[uid] then
		return refuse(uid, entries[uid].state, "Restore", "uid уже есть на сервере")
	end
	if not Items[itemId] then
		return refuse(uid, "-", "Restore", "нет предмета в Config/Items: " .. tostring(itemId))
	end
	local entry: Entry = { uid = uid, itemId = itemId, state = "Stored", part = part }
	if place == "slot" then
		if type(slot) ~= "number" or not part then
			return refuse(uid, "-", "Displayed", "для витрины нужны номер и Part")
		end
		if not isSlotFree(owner, slot) then
			return refuse(uid, "-", "Displayed", ("витрина %d уже занята"):format(slot))
		end
		entry.state = "Displayed"
		occupySlot(entry, owner, slot)
	elseif place == "storage" then
		entry.owner = owner
	else
		return refuse(uid, "-", "Restore", "неизвестное place: " .. tostring(place))
	end
	entry.rarity = validRarity(rarity)
	entry.stage = validStage(stage)
	entries[uid] = entry
	if part then
		part:SetAttribute("ItemUid", uid)
		part:SetAttribute("Rarity", ItemRegistry.RarityOf(entry))
		part:SetAttribute("Stage", entry.stage)
	end
	return true, nil
end

-- Единая функция смены состояния. args зависят от целевого состояния:
--   Carried   { carrier = Player }
--   OnMap     {}
--   Displayed { owner = UserId, slot = number, part = BasePart (только из Stored: у хранимого нет Part) }
--   Stored    { owner = UserId } — Part экспоната удаляет вызывающий сервис
function ItemRegistry.Transition(uid: string, toState: State, args: { [string]: any }?): (boolean, string?)
	local params = args or {}
	local entry = entries[uid]
	if not entry then
		return refuse(uid, "?", toState, "нет такого uid")
	end
	local fromState = entry.state
	local allowed = ALLOWED[fromState]
	if not (allowed and allowed[toState]) then
		return refuse(uid, fromState, toState, "переход запрещён")
	end

	if toState == "Lifting" then
		local thief = params.thief
		if not isCarrier(thief) then
			return refuse(uid, fromState, toState, "не указан вор")
		end
		if entry.owner == (thief :: Player).UserId then
			return refuse(uid, fromState, toState, "свой экспонат не крадут")
		end
		if carrierIndex[thief] then
			return refuse(uid, fromState, toState, thief.Name .. " уже несёт предмет")
		end
		entry.thief = thief
	elseif toState == "Stolen" then
		local thief = params.carrier
		if not isCarrier(thief) or entry.thief ~= thief then
			return refuse(uid, fromState, toState, "несёт не тот, кто снимал")
		end
		if carrierIndex[thief] then
			return refuse(uid, fromState, toState, thief.Name .. " уже несёт предмет")
		end
		entry.carrier = thief
		carrierIndex[thief] = uid
	elseif toState == "Displayed" and (fromState == "Lifting" or fromState == "Stolen") then
		-- Кража сорвалась: экспонат на свой постамент (owner и slot не менялись, постамент остался за ним).
		if params.owner ~= entry.owner or params.slot ~= entry.slot then
			return refuse(
				uid,
				fromState,
				toState,
				"вернуть можно только на свой постамент"
			)
		end
		if entry.carrier then
			carrierIndex[entry.carrier] = nil
			entry.carrier = nil
		end
		entry.thief = nil
		if params.part then
			entry.part = params.part
		end
	elseif toState == "Floor" then
		-- Постройка этажа (этап B): только свой предмет из инвентаря; второй этаж того же вида у владельца — отказ.
		local owner = params.owner
		if type(owner) ~= "number" or entry.owner ~= owner then
			return refuse(
				uid,
				fromState,
				toState,
				"этаж строится только из своего инвентаря"
			)
		end
		local floors = floorIndex[owner]
		if floors and floors[entry.itemId] ~= nil and floors[entry.itemId] ~= uid then
			return refuse(uid, fromState, toState, "у владельца уже есть этаж " .. entry.itemId)
		end
		floorIndex[owner] = floors or {}
		floorIndex[owner][entry.itemId] = uid
		entry.part = nil
	elseif toState == "Stored" and fromState == "Floor" then
		-- Снять этаж (этап B, только DEV RemoveFloor): предмет остаётся у владельца в инвентаре.
		if params.owner ~= entry.owner then
			return refuse(uid, fromState, toState, "чужой этаж")
		end
		local owner = entry.owner :: number
		detach(entry)
		entry.owner = owner
		entry.part = nil
	elseif toState == "Stored" and fromState == "Stolen" then
		-- Доставлено (журнал §6): экспонат прежнего владельца — в инвентарь вора.
		local owner = params.owner
		if type(owner) ~= "number" or not entry.carrier or (entry.carrier :: Player).UserId ~= owner then
			return refuse(
				uid,
				fromState,
				toState,
				"сдать добычу может только вор, который её несёт"
			)
		end
		detach(entry)
		entry.owner = owner
		entry.part = nil
	elseif toState == "Carried" then
		local carrier = params.carrier
		if not isCarrier(carrier) then
			return refuse(uid, fromState, toState, "не указан игрок")
		end
		if carrierIndex[carrier] then
			return refuse(uid, fromState, toState, carrier.Name .. " уже несёт предмет")
		end
		detach(entry)
		entry.carrier = carrier
		carrierIndex[carrier] = uid
		-- D100: редкость особи у предмета босса назначается один раз — при выдаче после поимки
		local rarity = validRarity(params.rarity)
		if fromState == "AtBoss" and rarity then
			entry.rarity = rarity
		end
	elseif toState == "OnMap" then
		detach(entry)
	elseif toState == "Displayed" then
		local owner, slot = params.owner, params.slot
		if type(owner) ~= "number" or type(slot) ~= "number" then
			return refuse(uid, fromState, toState, "не указан владелец или витрина")
		end
		if fromState == "Carried" and (entry.carrier :: Player).UserId ~= owner then
			return refuse(uid, fromState, toState, "выставить можно только в свой музей")
		end
		local part = params.part
		if fromState == "Stored" then
			if entry.owner ~= owner then
				return refuse(uid, fromState, toState, "предмет из чужого хранилища")
			end
			if typeof(part) ~= "Instance" or not part:IsA("BasePart") then
				return refuse(uid, fromState, toState, "для витрины нужен Part")
			end
		end
		if not isSlotFree(owner, slot) then
			return refuse(uid, fromState, toState, ("витрина %d уже занята"):format(slot))
		end
		detach(entry)
		occupySlot(entry, owner, slot)
		if fromState == "Stored" then
			entry.part = part
			part:SetAttribute("ItemUid", uid)
		end
	elseif toState == "Stored" then
		local owner = params.owner
		if type(owner) ~= "number" then
			return refuse(uid, fromState, toState, "не указан владелец")
		end
		if fromState == "Carried" and (entry.carrier :: Player).UserId ~= owner then
			return refuse(
				uid,
				fromState,
				toState,
				"убрать можно только в своё хранилище"
			)
		elseif fromState == "Displayed" and entry.owner ~= owner then
			return refuse(uid, fromState, toState, "чужой экспонат")
		elseif fromState ~= "Carried" and fromState ~= "Displayed" then
			return refuse(uid, fromState, toState, "переход ещё не реализован (этап 5)")
		end
		detach(entry)
		entry.owner = owner
		entry.part = nil
	else
		return refuse(uid, fromState, toState, "переход ещё не реализован")
	end

	entry.state = toState
	if entry.part then
		entry.part:SetAttribute("Rarity", ItemRegistry.RarityOf(entry)) -- подписи и клиент читают с предмета (D100)
	end
	if entry.part and entry.stage then
		entry.part:SetAttribute("Stage", entry.stage) -- ступень, где поймано (D87 п.1)
	end
	Log.Debug("ItemRegistry", ("%s: %s → %s"):format(uid, fromState, toState))
	notify(uid, fromState, toState, entry)
	return true, nil
end

-- Перестановка экспоната на пустую витрину того же владельца. Меняет только индекс витрин:
-- состояние остаётся Displayed, профиль меняет вызывающий сервис в том же кадре.
function ItemRegistry.MoveSlot(owner: number, fromSlot: number, toSlot: number): (boolean, string?)
	local label = ("MoveSlot %d→%d"):format(fromSlot, toSlot)
	local uid = ItemRegistry.GetSlotItem(owner, fromSlot)
	local entry = uid and entries[uid]
	if not uid or not entry then
		return refuse("-", "Displayed", label, "на витрине нет экспоната")
	end
	if entry.state ~= "Displayed" then
		return refuse(uid, entry.state, label, "экспонат не на витрине")
	end
	if fromSlot == toSlot or not isSlotFree(owner, toSlot) then
		return refuse(uid, entry.state, label, "целевая витрина занята")
	end
	local slots = slotIndex[owner]
	slots[fromSlot] = nil
	slots[toSlot] = uid
	entry.slot = toSlot
	Log.Debug("ItemRegistry", ("%s: витрина %d → %d"):format(uid, fromSlot, toSlot))
	notify(uid, "Displayed", "Displayed", entry)
	return true, nil
end

-- Обмен витринами двух экспонатов одного владельца. Обе записи меняются без yield, состояние — Displayed.
function ItemRegistry.SwapSlots(owner: number, slotA: number, slotB: number): (boolean, string?)
	local label = ("SwapSlots %d↔%d"):format(slotA, slotB)
	local uidA = ItemRegistry.GetSlotItem(owner, slotA)
	local uidB = ItemRegistry.GetSlotItem(owner, slotB)
	local a = uidA and entries[uidA]
	local b = uidB and entries[uidB]
	if not uidA or not uidB or not a or not b or slotA == slotB then
		return refuse(uidA or "-", "Displayed", label, "на одной из витрин нет экспоната")
	end
	if a.state ~= "Displayed" or b.state ~= "Displayed" then
		return refuse(uidA, a.state, label, "экспонат не на витрине")
	end
	local slots = slotIndex[owner]
	slots[slotA], slots[slotB] = uidB, uidA
	a.slot, b.slot = slotB, slotA
	Log.Debug("ItemRegistry", ("%s ↔ %s: витрины %d ↔ %d"):format(uidA, uidB, slotA, slotB))
	notify(uidA, "Displayed", "Displayed", a)
	notify(uidB, "Displayed", "Displayed", b)
	return true, nil
end

-- Замена экспоната (D46): на постамент slot владельца owner встаёт newUid из его инвентаря (Stored → Displayed),
-- прежний экспонат уходит в инвентарь (Displayed → Stored). Обе записи меняются за один вызов без yield.
-- part — Part нового экспоната; возвращает Part прежнего (его удаляет вызывающий сервис).
function ItemRegistry.ReplaceSlot(
	owner: number,
	slot: number,
	newUid: string,
	part: BasePart
): (boolean, string?, BasePart?)
	local label = ("ReplaceSlot %d"):format(slot)
	local oldUid = ItemRegistry.GetSlotItem(owner, slot)
	local old = oldUid and entries[oldUid]
	local new = entries[newUid]
	if not oldUid or not old or old.state ~= "Displayed" or old.owner ~= owner then
		return refuse(newUid, "Stored", label, "на постаменте нет своего экспоната")
	end
	if not new or new.state ~= "Stored" or new.owner ~= owner then
		return refuse(
			newUid,
			if new then new.state else "?",
			label,
			"предмета нет в инвентаре владельца"
		)
	end
	if typeof(part) ~= "Instance" or not part:IsA("BasePart") then
		return refuse(newUid, "Stored", label, "для постамента нужен Part")
	end
	local oldPart = old.part
	slotIndex[owner][slot] = newUid
	old.state = "Stored"
	old.slot = nil
	old.part = nil
	new.state = "Displayed"
	new.slot = slot
	new.part = part
	part:SetAttribute("ItemUid", newUid)
	Log.Debug("ItemRegistry", ("постамент %d: %s → %s"):format(slot, oldUid, newUid))
	notify(oldUid, "Displayed", "Stored", old)
	notify(newUid, "Stored", "Displayed", new)
	return true, nil, oldPart
end

-- D3: предмет с карты, из рук или у босса (обновление слотов, D37) пропадает без следа. Сохранённые
-- экспонаты так удалить нельзя.
function ItemRegistry.Discard(uid: string, reason: string): boolean
	local entry = entries[uid]
	if not entry then
		return false
	end
	if entry.state ~= "OnMap" and entry.state ~= "Carried" and entry.state ~= "AtBoss" then
		refuse(uid, entry.state, "Discard", "сохраняемый предмет нельзя уничтожить")
		return false
	end
	local fromState = entry.state
	detach(entry)
	entries[uid] = nil
	Log.Debug("ItemRegistry", ("%s удалён (%s)"):format(uid, reason))
	notify(uid, fromState, nil, entry)
	return true
end

-- Владелец вышел: экспонат выгружается из памяти сервера (в профиле он остаётся). Крадущийся экспонат (Lifting,
-- Stolen) тоже: кража отменяется, у владельца в профиле он на месте.
function ItemRegistry.Unload(uid: string): boolean
	local entry = entries[uid]
	if not entry then
		return false
	end
	if
		entry.state ~= "Displayed"
		and entry.state ~= "Stored"
		and entry.state ~= "Lifting"
		and entry.state ~= "Stolen"
		and entry.state ~= "Floor"
	then
		refuse(uid, entry.state, "Unload", "выгружать можно только экспонаты")
		return false
	end
	local fromState = entry.state
	detach(entry)
	entries[uid] = nil
	notify(uid, fromState, nil, entry)
	return true
end

-- Копия записи только для чтения (изменить состояние через неё нельзя).
function ItemRegistry.Get(uid: string): Entry?
	local entry = entries[uid]
	return if entry then snapshot(entry) else nil
end

function ItemRegistry.GetCarriedBy(player: Player): string?
	return carrierIndex[player]
end

-- Экспонаты владельца, которые сейчас крадут (Lifting, Stolen).
function ItemRegistry.GetBeingStolenFrom(owner: number): { string }
	local result = {}
	for uid, entry in entries do
		if entry.owner == owner and (entry.state == "Lifting" or entry.state == "Stolen") then
			table.insert(result, uid)
		end
	end
	return result
end

function ItemRegistry.GetSlotItem(owner: number, slot: number): string?
	local slots = slotIndex[owner]
	return if slots then slots[slot] else nil
end

-- Экземпляры владельца: на постаментах, в инвентаре и построенные этажи (Floor — только режим башни DEV).
function ItemRegistry.GetOwnedBy(owner: number): { string }
	local result = {}
	for uid, entry in entries do
		if
			entry.owner == owner
			and (entry.state == "Displayed" or entry.state == "Stored" or entry.state == "Floor")
		then
			table.insert(result, uid)
		end
	end
	return result
end

-- Построенный этаж вида itemId у владельца (uid) или nil (этап B).
function ItemRegistry.GetFloor(owner: number, itemId: string): string?
	local floors = floorIndex[owner]
	return if floors then floors[itemId] else nil
end

-- Все построенные этажи владельца: uid (без порядка — порядок в профиле, TowerRules.Order).
function ItemRegistry.GetFloors(owner: number): { string }
	local result = {}
	for _, uid in floorIndex[owner] or {} do
		table.insert(result, uid)
	end
	return result
end

-- Сколько экземпляров лежит в хранилище владельца.
function ItemRegistry.CountStored(owner: number): number
	local count = 0
	for _, entry in entries do
		if entry.owner == owner and entry.state == "Stored" then
			count += 1
		end
	end
	return count
end

return ItemRegistry
