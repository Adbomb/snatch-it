-- Единый инвентарь игрока (D46, бывшее хранилище): все его коллекционные предметы — записи профиля items[uid],
-- Stored (в инвентаре) или Displayed (на постаменте). Количество не ограничено. Входы:
--   сундук у входа — «В инвентарь»: несомый предмет становится собственностью (Carried → Stored), в любую фазу;
--   пустой постамент — «Выставить из инвентаря» (открывает окно на клиенте); tryStoreDisplayed (Displayed → Stored у
--   постамента) — только для серверных тестов: подсказки «В инвентарь» на постаменте нет (D104);
--   окно «Инвентарь» (RemoteEvent InventoryAction) откуда угодно: Display (uid, постамент), Remove (uid),
--   Replace (uid, постамент) — замена атомарна, Rotate (uid) и Move (uid, постамент) — D104: в окне, а не подсказками;
--   Sell (uid) и SellWorse — продажа хранимого, в любую фазу: в инвентаре его не украсть («Смысл игры», ч. 4); на шагах
--   обучения 1–3 — отказ (GuideRules.Learning, D125);
--   занятое своё место с монстром в руках — подсказка «Replace» (удержание): ноша в инвентарь, как через сундук, и
--   сразу обычная замена;
--   сам собой (TakeBack, D125 п. 1): ноша вышедшего — при выходе и при последней записи профиля (OnPlayerLeaving),
--   брошенный и никем не поднятый — бросившему (таймер — BossLootService), без места в мире (CarryService.TakeBack).
-- Замена убирает прежнего в инвентарь, а с тумбы входа — на первое пустое из мест крыши 22–24, если оно есть (D125).
-- Выставлять, снимать, заменять и переставлять нельзя в подготовку, Судную ночь и 10 с доставки
-- (MuseumService.ExhibitsUnlocked); поворот можно (D46).
-- Порядок как в правке 1.1: все проверки → в одном блоке без yield запись профиля и переход в ItemRegistry; реестр
-- отказал — запись профиля откатывается. Владельцу шлётся весь инвентарь (InventoryChanged), а для превью в окне
-- сервер держит в ReplicatedStorage.ItemPreviews по одной копии каждого предмета из инвентарей (без подписей и логики).
-- Тексты со вставками — Loc.Msg (D105). Зависит от Loc, ItemRegistry, CarryService, DataService, MuseumService, PlotService, Util/*, Remotes, Config.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local HatchRules = require(ReplicatedStorage.Shared.HatchRules)
local Inventory = require(ReplicatedStorage.Shared.Inventory)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local IncomeService = require(ServerScriptService.Server.Services.IncomeService)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MonsterSize = require(ReplicatedStorage.Shared.MonsterSize)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Loc = require(ReplicatedStorage.Shared.Loc)
local CarryService = require(ServerScriptService.Server.Services.CarryService)
local DataService = require(ServerScriptService.Server.Services.DataService)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local ItemRegistry = require(ServerScriptService.Server.Services.ItemRegistry)
local MuseumService = require(ServerScriptService.Server.Services.MuseumService)
local PlotService = require(ServerScriptService.Server.Services.PlotService)
local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
local Log = require(ServerScriptService.Server.Util.Log)
local Notify = require(ServerScriptService.Server.Util.Notify)
local Prompts = require(ServerScriptService.Server.Util.Prompts)
local RateLimiter = require(ServerScriptService.Server.Util.RateLimiter)
local PartBuilder = require(ServerScriptService.Server.Util.PartBuilder)
local Validate = require(ServerScriptService.Server.Util.Validate)

local MAX_UID_LENGTH = 64

local limiter = RateLimiter.new(GameConfig.RateLimits.Storage)
local stolenDelivery: ((player: Player, plot: PlotService.Plot) -> ())? = nil

local InventoryService = {}

-- Можно ли убрать предмет в инвентарь — несомое в сундук или экспонат с постамента (задаёт TutorialService, D55:
-- учебное — только на постамент, поставленное — до первого дохода не снять). Причина отказа или nil.
InventoryService.CanStore = nil :: ((player: any, uid: string) -> string?)?

local PREVIEW_FOLDER = "ItemPreviews"
local previewRequested: { [string]: boolean } = {}

-- Копия предмета для превью в окне «Инвентарь» (та же модель, что на постаменте, D39): одна на itemId (у нового монстра
-- зоны — на каждое лицо и золото, имя — Shared/MonsterSize.Preview), создаётся по первому запросу. Подписи убираются. Сварка и суставы остаются: в ViewportFrame они ничего не делают, а копия
-- монстра в сцене поимки (клиент) в мире держится на них и оживляется, как на постаменте.
local function ensurePreview(itemId: string, rarity: string?)
	if not Items[itemId] then
		return
	end
	local name = MonsterSize.Preview(itemId, rarity)
	if previewRequested[name] then
		return
	end
	previewRequested[name] = true
	task.spawn(function()
		local folder = ReplicatedStorage:FindFirstChild(PREVIEW_FOLDER)
		if not folder then
			folder = Instance.new("Folder")
			folder.Name = PREVIEW_FOLDER
			folder.Parent = ReplicatedStorage
		end
		local part = ItemFactory.CreatePreview(itemId, rarity)
		for _, d in part:GetDescendants() do
			if d:IsA("BillboardGui") then
				d:Destroy()
			end
		end
		local model = Instance.new("Model")
		model.Name = name
		part.Parent = model
		model.PrimaryPart = part
		model.Parent = folder
	end)
end

-- Модель монстра у клиентов для сцены поимки — эта копия (ThrowService зовёт при выпадении).
InventoryService.EnsurePreview = ensurePreview

local function nameOf(itemId: string): string
	local def = Items[itemId]
	return if def then def.displayName else itemId
end

-- Общие проверки: свой участок, профиль загружен. Возвращает данные профиля или nil.
local function ownPlotData(player: Player, plot: PlotService.Plot): any
	if plot.owner ~= player then
		Notify.Send(player, "This isn't your museum", "Stop")
		return nil
	end
	local data = DataService.GetData(player)
	if not data then
		Notify.Send(player, "Your save is still loading — please wait")
	end
	return data
end

-- Сдача краденого в сундук (D46): TheftService передаёт свою функцию, сундук зовёт её для добычи.
function InventoryService.SetStolenDelivery(handler: (player: Player, plot: PlotService.Plot) -> ())
	stolenDelivery = handler
end

-- Предметы игрока в реестре — в инвентаре и на местах — строками для окна и для Inventory.Worse.
local function rowsOf(player: Player): { any }
	local list = {}
	local data = DataService.GetData(player)
	for _, uid in ItemRegistry.GetOwnedBy(player.UserId) do
		local entry = ItemRegistry.Get(uid)
		if entry and (entry.state == "Stored" or entry.state == "Displayed") then
			local record = data and data.items[uid]
			local pending = record ~= nil and record.pending ~= nil
			local row = {
				uid = uid,
				itemId = entry.itemId,
				rarity = ItemRegistry.RarityOf(entry), -- D100: редкость и доход особи — для окна
				income = IncomeService.Of(entry.itemId, entry.rarity, entry.zone),
				slot = entry.slot,
				zone = entry.zone or ThrowRules.NativeZone(entry.itemId), -- D121: «Zone N» в карточке
				hatchAt = entry.hatchAt, -- D130: до срока — отдельной карточкой со временем
				pending = pending or nil,
			}
			table.insert(list, row)
		end
	end
	return list
end

-- Отправляет владельцу весь инвентарь: { uid, itemId, rarity, income, zone, hatchAt?, slot?, pending? } (slot — постамент, если
-- выставлен; pending — украденное ещё передаётся по журналу, выставить нельзя) и атрибуты для подсказок и интерфейса: StorageCount
-- (в инвентаре), MuseumSlots (постаментов в музее), MuseumLevel (уровень музея, D56).
local syncCount: { [Player]: number } = {} -- сколько раз слали инвентарь (отложенный Sync не повторяет прямой)

function InventoryService.Sync(player: Player)
	syncCount[player] = (syncCount[player] or 0) + 1
	local data = DataService.GetData(player)
	local list, stored = rowsOf(player), 0
	for _, row in list do
		ensurePreview(row.itemId, row.rarity)
		if not row.slot then
			stored += 1
		end
	end
	-- Украденное, которое ещё передаётся по журналу и не стоит в реестре (решится при подтверждении): только показать.
	if data then
		for uid, record in data.items do
			if type(record) == "table" and record.pending ~= nil and not ItemRegistry.Get(uid) then
				local rarity = if type(record.rarity) == "string" then record.rarity else nil
				table.insert(list, {
					uid = uid,
					itemId = record.id,
					rarity = rarity,
					income = IncomeService.Of(record.id, rarity, record.zone),
					zone = record.zone or ThrowRules.NativeZone(record.id),
					hatchAt = HatchRules.Valid(record.hatchAt),
					pending = true,
				})
			end
		end
	end
	table.sort(list, function(a, b)
		if a.itemId ~= b.itemId then
			return a.itemId < b.itemId
		end
		return a.uid < b.uid
	end)
	player:SetAttribute("StorageCount", stored)
	player:SetAttribute("MuseumSlots", MuseumService.SlotCount(player))
	player:SetAttribute("MuseumLevel", if data then data.museumLevel else nil) -- окно «Улучшение музея» (D56)
	Remotes.FireClient(Remotes.Names.InventoryChanged, player, list)
end

-- Sync в конце кадра, один раз на игрока, сколько бы изменений ни было; если действие уже само прислало инвентарь
-- после изменения — второй раз не шлётся (окно не пересобирает карточки дважды).
local syncQueued: { [Player]: boolean } = {}
local function queueSync(player: Player)
	if syncQueued[player] then
		return
	end
	syncQueued[player] = true
	local sent = syncCount[player] or 0
	task.defer(function()
		syncQueued[player] = nil
		if player.Parent and (syncCount[player] or 0) == sent then
			InventoryService.Sync(player)
		end
	end)
end

-- Новая запись монстра в профиле — в инвентаре, со всем, что о нём помнит реестр.
local function addRecord(player: Player, uid: string, entry: ItemRegistry.Entry): boolean
	return DataService.AddItem(player, uid, {
		id = entry.itemId,
		mods = {},
		place = "storage",
		rot = 0,
		acquiredAt = os.time(),
		source = if entry.boss then "boss" else "map",
		boss = entry.boss, -- уровень босса-источника: локация происхождения (D37, D46)
		rarity = entry.rarity, -- редкость особи (D100); пусто — редкость вида
		zone = entry.zone, -- зона трассы, где поймано (D122: доход); пусто — родная зона вида
		hatchAt = entry.hatchAt, -- вылупление (D130); пусто — уже вылупился
		ball = entry.ball,
	})
end

-- Ноша uid (Carried, проверена) — в инвентарь: запись профиля, потом реестр; отказ реестра убирает запись. Без yield.
-- Одна часть у сундука и у «Replace» с рук. false — монстр остался в руках, причина — игроку.
local function carriedToStorage(player: Player, uid: string, entry: ItemRegistry.Entry): boolean
	if not addRecord(player, uid, entry) then
		Notify.Send(player, "Couldn't save the item — it stays in your hands", "Stop")
		return false
	end
	if not ItemRegistry.Transition(uid, "Stored", { owner = player.UserId }) then
		DataService.RemoveItem(player, uid)
		Notify.Send(player, "Couldn't put the item away — it stays in your hands", "Stop")
		return false
	end
	local part = CarryService.ReleaseToMuseum(player, uid)
	if part then
		part:Destroy()
	end
	DataService.IncrementStat(player, "delivered")
	return true
end

-- Монстр игрока — своя ноша (Carried) или брошенный им и никем не поднятый (OnMap) — сам в инвентарь, без yield: запись
-- профиля, потом из реестра долой; отказ реестра убирает запись. stay — игрок остаётся в игре: монстр сразу и в реестре
-- хранимым, окно и сообщение; без него (выход) запись встанет в реестр при следующем входе. gone — деталь монстра уже
-- уничтожает кто-то другой: второй раз нельзя (ошибка посреди события Destroying). false — монстр не его,
-- учебный (D55) или профиль закрыт: всё как было.
function InventoryService.TakeBack(player: Player, uid: string, stay: boolean, gone: boolean?): boolean
	local entry = ItemRegistry.Get(uid)
	local mine = entry
		and (
			(entry.state == "Carried" and entry.carrier == player)
			or (entry.state == "OnMap" and entry.droppedBy == player)
		)
	local canStore = InventoryService.CanStore
	if not entry or not mine or (canStore and canStore(player, uid)) or not addRecord(player, uid, entry) then
		return false
	end
	if not ItemRegistry.Discard(uid, "сам вернулся в инвентарь") then
		DataService.RemoveItem(player, uid)
		return false
	end
	if stay then
		ItemRegistry.Restore(
			uid,
			entry.itemId,
			player.UserId,
			"storage",
			nil,
			nil,
			entry.rarity,
			entry.zone,
			entry.hatchAt,
			entry.ball
		)
	end
	CarryService.ReleaseToMuseum(player, uid) -- не в руках — ничего не делает
	if entry.part and not gone then
		entry.part:Destroy()
	end
	DataService.IncrementStat(player, "delivered")
	if stay then
		DataService.RequestSave(player)
		InventoryService.Sync(player)
		Notify.Send(player, Loc.Msg("Inventory.Back", Loc.Name(nameOf(entry.itemId))), "Go")
	end
	return true
end

-- Игрок уходит: своя ноша и брошенные им монстры — в профиль. Зовут и последняя запись профиля (DataService.OnClosing:
-- при остановке сервера профиль закрывается раньше выхода), и PlayerSession.Leave — второй вызов ничего не находит.
function InventoryService.OnPlayerLeaving(player: Player)
	local uids = ItemRegistry.GetDroppedBy(player)
	table.insert(uids, ItemRegistry.GetCarriedBy(player))
	for _, uid in uids do
		InventoryService.TakeBack(player, uid, false)
	end
end

-- Сундук: несомый предмет в инвентарь (Carried → Stored). В любую фазу и при свободных постаментах (D46).
local function tryStoreCarried(player: Player, plot: PlotService.Plot)
	if not limiter:Allow(player) then
		return
	end
	if not ownPlotData(player, plot) then
		return
	end
	if not Validate.IsNear(player, plot.chest.Position, GameConfig.Museum.ChestDistance) then
		return
	end
	local uid = ItemRegistry.GetCarriedBy(player)
	if not uid then
		Notify.Send(player, "Bring an item first", "Stop")
		return
	end
	local canStore = InventoryService.CanStore -- D55: учебное существо — только на постамент
	local refusal = canStore and canStore(player, uid)
	if refusal then
		Notify.Send(player, refusal, "Stop")
		return
	end
	if DataService.HasItem(player, uid) then
		Log.Warn(
			"InventoryService",
			("%s: uid %s уже в профиле — отклонено"):format(player.Name, uid)
		)
		return
	end
	local entry = ItemRegistry.Get(uid)
	if entry and entry.state == "Stolen" then
		if stolenDelivery then
			stolenDelivery(player, plot) -- добыча Судной ночи: передача владения (TheftService)
		end
		return
	end
	if not entry or entry.state ~= "Carried" or not carriedToStorage(player, uid, entry) then
		return
	end
	DataService.RequestSave(player)
	InventoryService.Sync(player)
	Notify.Send(player, Loc.Msg("Inventory.Sent", Loc.Name(nameOf(entry.itemId))), "Go")
end

-- Экспонат с постамента в инвентарь (Displayed → Stored): общая часть подсказки и окна.
local function removeFromSlot(player: Player, plot: PlotService.Plot, slot: number): boolean
	local data = DataService.GetData(player)
	local uid = ItemRegistry.GetSlotItem(player.UserId, slot)
	local entry = uid and ItemRegistry.Get(uid)
	if not data or not uid or not entry or entry.state ~= "Displayed" then
		Notify.Send(player, "The pedestal is empty", "Stop")
		return false
	end
	local canStore = InventoryService.CanStore -- D55: стартовое до первого дохода остаётся на постаменте
	local refusal = canStore and canStore(player, uid)
	if refusal then
		Notify.Send(player, refusal, "Stop")
		return false
	end
	local record = data.items[uid]
	if not record or record.place ~= "slot" or record.slot ~= slot then
		Log.Warn(
			"InventoryService",
			("%s: экспонат %s на постаменте %d не совпадает с профилем"):format(
				player.Name,
				uid,
				slot
			)
		)
		return false
	end
	if not DataService.SetItemPlace(player, uid, "storage") then
		Notify.Send(player, "Couldn't take down the exhibit", "Stop")
		return false
	end
	if not ItemRegistry.Transition(uid, "Stored", { owner = player.UserId }) then
		DataService.SetItemPlace(player, uid, "slot", slot)
		Notify.Send(player, "Couldn't take down the exhibit", "Stop")
		return false
	end
	MuseumService.ClearShowcase(plot, slot, entry.part)
	DataService.RequestSave(player)
	InventoryService.Sync(player)
	Notify.Send(player, Loc.Msg("Inventory.Sent", Loc.Name(nameOf(entry.itemId))), "Go")
	return true
end

-- Снять экспонат у постамента (игрок рядом) — только для серверных тестов: подсказки нет (D104), в игре — Remove.
local function tryStoreDisplayed(player: Player, plot: PlotService.Plot, slot: number)
	if not limiter:Allow(player) then
		return
	end
	if not ownPlotData(player, plot) or not MuseumService.IsValidSlot(player, slot) then
		return
	end
	if not MuseumService.ExhibitsUnlocked(player) then
		return
	end
	local showcase = plot.showcases[slot]
	if
		not Validate.IsNear(player, showcase.Position, GameConfig.Museum.DisplayDistance + PartBuilder.Reach(showcase))
	then
		return
	end
	removeFromSlot(player, plot, slot)
end

-- Предмет из инвентаря игрока (Stored, его и в профиле, и в реестре) или nil с сообщением.
local function storedItem(player: Player, data: any, uid: any): any
	if type(uid) ~= "string" or #uid > MAX_UID_LENGTH then
		return nil
	end
	local entry = ItemRegistry.Get(uid)
	local record = data.items[uid]
	if record and record.pending ~= nil then
		Notify.Send(player, "Your loot is still on its way — you can display it in a moment", "Stop")
		return nil
	end
	if
		not entry
		or entry.state ~= "Stored"
		or entry.owner ~= player.UserId
		or not record
		or record.place ~= "storage"
	then
		Log.Warn(
			"InventoryService",
			("%s: uid %s не в его инвентаре — отклонено"):format(player.Name, tostring(uid))
		)
		Notify.Send(player, "This item isn't in your inventory", "Stop")
		return nil
	end
	return entry
end

-- Можно ли особи на это место (Легендарный новый монстр — только на крыше, остальные — на постаментах); отказ — игроку.
local function slotAllowed(player: Player, uid: string, slot: number): boolean
	local entry = ItemRegistry.Get(uid) :: ItemRegistry.Entry
	return MuseumService.SlotAllowed(player, entry.itemId, ItemRegistry.RarityOf(entry), slot, false)
end

-- Окно «Инвентарь»: выставить (Stored → Displayed) на свободный постамент slot.
local function display(player: Player, plot: PlotService.Plot, data: any, uid: any, slot: number)
	if not storedItem(player, data, uid) or not slotAllowed(player, uid, slot) then
		return
	end
	if ItemRegistry.GetSlotItem(player.UserId, slot) or not DataService.IsSlotFree(player, slot) then
		Notify.Send(player, "This pedestal is taken", "Stop")
		return
	end
	local entry = ItemRegistry.Get(uid) :: ItemRegistry.Entry -- D101 §7 п.3: музей допускает повторы
	-- Шаблоны мешей загружены при старте (ItemFactory.Preload), Create не ждёт; но если когда-нибудь начнёт ждать —
	-- после него всё, включая фазу, проверяется заново.
	local part = ItemFactory.Create(
		entry.itemId,
		ItemRegistry.RarityOf(entry),
		if RoofSlots.Is(slot) then "Roof" else "Pedestal"
	)
	if
		not storedItem(player, data, uid)
		or ItemRegistry.GetSlotItem(player.UserId, slot)
		or not MuseumService.ExhibitsUnlocked(player)
	then
		part:Destroy()
		return
	end
	if not DataService.SetItemPlace(player, uid, "slot", slot) then
		part:Destroy()
		Notify.Send(player, "Couldn't display the item — it stays in your inventory", "Stop")
		return
	end
	if not ItemRegistry.Transition(uid, "Displayed", { owner = player.UserId, slot = slot, part = part }) then
		DataService.SetItemPlace(player, uid, "storage")
		part:Destroy()
		Notify.Send(player, "Couldn't display the item — it stays in your inventory", "Stop")
		return
	end
	MuseumService.PlaceExhibit(part, plot, slot, data.items[uid].rot or 0)
	DataService.RequestSave(player)
	InventoryService.Sync(player)
	MuseumService.TellDisplayed(player, entry.itemId, slot)
	MuseumService.Present(player, plot, slot, entry.itemId, ItemRegistry.RarityOf(entry))
end

-- Прежний Легендарный тумбы входа uid (замена уже убрала его в инвентарь) — на первое пустое из мест крыши 22–24, той же
-- моделью part, без своей строки и показа (D125). Без yield; отказ реестра откатывает запись. false — остался в инвентаре.
local function toRoof(player: Player, plot: PlotService.Plot, uid: string, part: BasePart): boolean
	for index = 2, RoofSlots.Count do
		local slot = RoofSlots.Slot(index)
		if not ItemRegistry.GetSlotItem(player.UserId, slot) and DataService.IsSlotFree(player, slot) then
			if not DataService.SetItemPlace(player, uid, "slot", slot) then
				return false
			end
			if not ItemRegistry.Transition(uid, "Displayed", { owner = player.UserId, slot = slot, part = part }) then
				DataService.SetItemPlace(player, uid, "storage")
				return false
			end
			MuseumService.PlaceExhibit(part, plot, slot, 0) -- на крыше поворота нет
			return true
		end
	end
	return false
end

-- Окно «Инвентарь» и «Replace» с рук: заменить экспонат на постаменте slot предметом uid из инвентаря (атомарно).
-- true — заменил.
local function replace(player: Player, plot: PlotService.Plot, data: any, uid: any, slot: number): boolean
	if not storedItem(player, data, uid) or not slotAllowed(player, uid, slot) then
		return false
	end
	local oldUid = ItemRegistry.GetSlotItem(player.UserId, slot)
	if not oldUid then
		display(player, plot, data, uid, slot) -- постамент освободился — просто выставить
		return false
	end
	local entry = ItemRegistry.Get(uid) :: ItemRegistry.Entry -- D101 §7 п.3: музей допускает повторы
	local part = ItemFactory.Create(
		entry.itemId,
		ItemRegistry.RarityOf(entry),
		if RoofSlots.Is(slot) then "Roof" else "Pedestal"
	)
	if not MuseumService.ExhibitsUnlocked(player) then
		part:Destroy()
		return false
	end
	local old = ItemRegistry.Get(oldUid)
	local oldRecord = data.items[oldUid]
	if
		not storedItem(player, data, uid)
		or ItemRegistry.GetSlotItem(player.UserId, slot) ~= oldUid
		or not old
		or not oldRecord
		or oldRecord.place ~= "slot"
		or oldRecord.slot ~= slot
	then
		part:Destroy()
		Notify.Send(player, "Couldn't replace the exhibit", "Stop")
		return false
	end
	if not DataService.ReplaceInSlot(player, oldUid, uid) then
		part:Destroy()
		Notify.Send(player, "Couldn't replace the exhibit", "Stop")
		return false
	end
	local ok, _, oldPart = ItemRegistry.ReplaceSlot(player.UserId, slot, uid, part)
	if not ok then
		DataService.ReplaceInSlot(player, uid, oldUid)
		part:Destroy()
		Notify.Send(player, "Couldn't replace the exhibit", "Stop")
		return false
	end
	local onRoof = oldPart ~= nil and MuseumService.AtPlinth(slot) and toRoof(player, plot, oldUid, oldPart)
	if oldPart and not onRoof then
		oldPart:Destroy()
	end
	MuseumService.PlaceExhibit(part, plot, slot, data.items[uid].rot or 0)
	DataService.RequestSave(player)
	InventoryService.Sync(player)
	Notify.Send(
		player,
		Loc.Msg( -- и куда делся прежний
			if onRoof
				then "Museum.PlinthReplacedToRoof"
				elseif MuseumService.AtPlinth(slot) then "Museum.PlinthReplaced"
				elseif RoofSlots.Is(slot) then "Museum.RoofReplaced"
				else "Museum.Replaced",
			if RoofSlots.Is(slot) then RoofSlots.Index(slot) else slot,
			Loc.Name(nameOf(entry.itemId)),
			Loc.Name(nameOf(old.itemId))
		),
		"Go"
	)
	MuseumService.Present(player, plot, slot, entry.itemId, ItemRegistry.RarityOf(entry))
	return true
end

-- Что было на месте slot (old) и в руках (uid), когда игрок начал удержание «Replace».
type Swap = { slot: number, old: string?, uid: string? }
local swaps: { [Player]: Swap } = {}

-- «Replace» с монстром в руках на занятом своём месте slot («Смысл игры», ч. 4). Сначала все проверки, потом без yield:
-- ноша в инвентарь, как через сундук, и обычная замена. Она отказала — монстр остаётся в инвентаре. За время удержания
-- сменился экспонат или ноша (seen) — отказ.
local function tryReplaceCarried(player: Player, plot: PlotService.Plot, slot: number, seen: Swap?)
	if not seen or seen.slot ~= slot or not limiter:Allow(player) then
		return
	end
	local data = ownPlotData(player, plot)
	if not data or not MuseumService.ExhibitsUnlocked(player, true) then
		return
	end
	if not MuseumService.IsValidSlot(player, slot) or not MuseumService.NearSlot(player, plot, slot, "Replace") then
		return
	end
	local uid = ItemRegistry.GetCarriedBy(player)
	local entry = uid and ItemRegistry.Get(uid)
	if not uid or not entry then
		Notify.Send(player, "Bring an item first", "Stop")
		return
	end
	if not MuseumService.SlotAllowed(player, entry.itemId, ItemRegistry.RarityOf(entry), slot, true) then
		return
	end
	local old = seen.old and ItemRegistry.Get(seen.old)
	if
		entry.state ~= "Carried"
		or uid ~= seen.uid
		or not old
		or old.state ~= "Displayed"
		or ItemRegistry.GetSlotItem(player.UserId, slot) ~= seen.old
	then
		Notify.Send(player, "Couldn't replace the exhibit", "Stop")
		return
	end
	local canStore = InventoryService.CanStore -- D55: учебное существо — только на постамент
	local refusal = canStore and canStore(player, uid)
	if refusal then
		Notify.Send(player, refusal, "Stop")
		return
	end
	if not carriedToStorage(player, uid, entry) then
		return
	end
	if not replace(player, plot, data, uid, slot) then
		DataService.RequestSave(player)
		InventoryService.Sync(player)
		Notify.Send(player, Loc.Msg("Inventory.Sent", Loc.Name(nameOf(entry.itemId))), "Go")
	end
end

-- Продать хранимое uids (каждый уже проверен): монеты — доход особи за Throw.SellSeconds секунд (D75). Каждый сам по
-- себе: запись убрана, монеты начислены → реестр; отказ возвращает его запись и монеты и не трогает остальных. Без
-- yield. Сколько продано и монет за них.
local function sellStored(player: Player, data: any, uids: { string }): (number, number)
	local count, total = 0, 0
	for _, uid in uids do
		local entry, record = ItemRegistry.Get(uid) :: ItemRegistry.Entry, data.items[uid]
		local price = ThrowRules.SellPrice(IncomeService.Of(entry.itemId, entry.rarity, entry.zone))
		DataService.RemoveItem(player, uid)
		if DataService.AddCoins(player, price) then
			if ItemRegistry.Unload(uid) then
				count += 1
				total += price
				continue
			end
			DataService.AddCoins(player, -price)
		end
		data.items[uid] = record
	end
	if count > 0 then
		player:SetAttribute("Coins", data.coins)
		DataService.RequestSave(player)
		InventoryService.Sync(player)
	else
		Notify.Send(player, "Couldn't sell the item", "Stop")
	end
	return count, total
end

-- Окно «Инвентарь»: продать предмет из инвентаря.
local function sell(player: Player, data: any, uid: any)
	local entry = storedItem(player, data, uid)
	if not entry then
		return
	end
	local count, total = sellStored(player, data, { uid })
	if count > 0 then
		Notify.Send(player, Loc.Msg("Inventory.Sold", Loc.Name(nameOf(entry.itemId)), NumberFormat.Short(total)), "Go")
	end
end

-- Окно «Инвентарь»: «Sell worse ones» — список считает сервер (Inventory.Worse), от клиента не берёт ничего.
local function sellWorse(player: Player, data: any)
	if MuseumService.HasFreeSlot(player) then
		Notify.Send(player, "Fill your empty pedestals first", "Stop")
		return
	end
	local uids = {}
	for _, row in Inventory.Worse(rowsOf(player), MuseumService.SlotCount(player), GameConfig.Sell.Keep) do
		local record = data.items[row.uid]
		if record and record.place == "storage" then
			table.insert(uids, row.uid)
		end
	end
	if #uids == 0 then
		Notify.Send(player, "Nothing worse to sell", "Stop")
		return
	end
	local count, total = sellStored(player, data, uids)
	if count > 0 then
		Notify.Send(player, Loc.Msg("Inventory.SoldMany", count, NumberFormat.Short(total)), "Go")
	end
end

-- RemoteEvent InventoryAction: (действие, uid, постамент). Всё проверяет сервер; лишние вызовы режет limiter.

local function tryAction(player: Player, action: any, uid: any, slot: any)
	if not limiter:Allow(player) then
		return
	end
	if
		action ~= "Display"
		and action ~= "Remove"
		and action ~= "Replace"
		and action ~= "Sell"
		and action ~= "SellWorse"
		and action ~= "Rotate"
		and action ~= "Move"
	then
		Log.Warn(
			"InventoryService",
			("%s: неизвестное действие %s — отклонено"):format(
				player.Name,
				tostring(action)
			)
		)
		return
	end
	local plot = PlotService.GetPlotOf(player)
	local data = plot and ownPlotData(player, plot)
	if not plot or not data then
		return
	end
	if (action == "Sell" or action == "SellWorse") and GuideRules.Learning(GuideRules.StepOf(data)) then
		Notify.Send(player, GuideRules.Texts.NoSell, "Stop")
		return
	end
	if action == "SellWorse" then
		sellWorse(player, data)
		return
	end
	if type(uid) ~= "string" or #uid > MAX_UID_LENGTH then
		return
	end
	if action == "Sell" then
		sell(player, data, uid) -- и ночью: хранимое украсть нельзя («Смысл игры», ч. 4)
		return
	end
	if action == "Rotate" then
		MuseumService.Rotate(player, uid) -- поворот разрешён в любую фазу (D46)
		return
	end
	if not MuseumService.ExhibitsUnlocked(player) then
		return
	end
	if action == "Move" then
		MuseumService.Move(player, uid, slot)
		return
	end
	if action == "Remove" then
		local entry = ItemRegistry.Get(uid)
		if not entry or entry.state ~= "Displayed" or entry.owner ~= player.UserId or not entry.slot then
			Notify.Send(player, "This item isn't on display in your museum", "Stop")
			return
		end
		removeFromSlot(player, plot, entry.slot)
		return
	end
	if not MuseumService.IsValidSlot(player, slot) then
		Log.Warn(
			"InventoryService",
			("%s: неверный постамент %s — отклонено"):format(player.Name, tostring(slot))
		)
		return
	end
	if action == "Display" then
		display(player, plot, data, uid, slot)
	else
		replace(player, plot, data, uid, slot)
	end
end

-- Подсказка «Replace» у места slot: в начале удержания запоминается, что на месте и что в руках; в конце то же самое —
-- меняем (tryReplaceCarried).
local function bindReplace(
	holder: Instance,
	objectText: Loc.Text,
	distance: number,
	plot: PlotService.Plot,
	slot: number
)
	Prompts.BindHold(Prompts.Create(holder, "Replace", objectText, distance), function(player)
		swaps[player] = {
			slot = slot,
			old = ItemRegistry.GetSlotItem(player.UserId, slot),
			uid = ItemRegistry.GetCarriedBy(player),
		}
	end, function(player)
		if swaps[player] and swaps[player].slot == slot then -- отмена опаздывает: могли уже взяться за другое место
			swaps[player] = nil
		end
	end, function(player)
		local seen = swaps[player]
		swaps[player] = nil
		tryReplaceCarried(player, plot, slot, seen)
	end)
end

function InventoryService.Init()
	DataService.OnClosing = InventoryService.OnPlayerLeaving
	CarryService.TakeBack = function(player: Player, uid: string, gone: boolean?): boolean
		return InventoryService.TakeBack(player, uid, true, gone)
	end
	-- Папка превью есть всегда (клиент ждёт её, даже если у игрока ещё нет предметов).
	if not ReplicatedStorage:FindFirstChild(PREVIEW_FOLDER) then
		local folder = Instance.new("Folder")
		folder.Name = PREVIEW_FOLDER
		folder.Parent = ReplicatedStorage
	end
	for _, plot in PlotService.GetPlots() do
		Prompts.Create(plot.chest, "ChestStore", "Chest", GameConfig.Museum.ChestDistance).Triggered
			:Connect(function(player)
				tryStoreCarried(player, plot)
			end)
		for slot, showcase in plot.showcases do
			-- «Выставить из инвентаря» открывает окно на клиенте; на сервер приходит InventoryAction. Подсказки
			-- «В инвентарь» на занятом постаменте нет (D104): «Снять» — в окне.
			Prompts.Create(showcase, "FromStorage", Loc.Msg("Museum.Pedestal", slot), GameConfig.Museum.DisplayDistance)
			bindReplace(showcase, Loc.Msg("Museum.Pedestal", slot), GameConfig.Museum.DisplayDistance, plot, slot)
		end
		local plinth = MuseumService.PlinthSpot(plot) -- тумба входа: рядом с «Display» (MuseumService.Init), та же дальность
		if plinth then
			local shown = plinth:FindFirstChildOfClass("ProximityPrompt") :: ProximityPrompt
			bindReplace(plinth, "Entrance", shown.MaxActivationDistance, plot, RoofSlots.Slot(1))
		end
	end
	Remotes.Get(Remotes.Names.InventoryAction).OnServerEvent:Connect(tryAction)
	Players.PlayerRemoving:Connect(function(player)
		syncCount[player] = nil
		swaps[player] = nil
	end)
	-- Экспонат встаёт на постамент и уходит с него не только через окно: из рук на витрину, перестановка, кража.
	-- Окно владельца видит любое изменение Stored/Displayed (проверка тремя клиентами, 2026-11-05).
	ItemRegistry.OnChanged(function(_uid, fromState, toState, entry)
		local inventory = fromState == "Stored"
			or fromState == "Displayed"
			or toState == "Stored"
			or toState == "Displayed"
		local player = inventory and entry.owner and Players:GetPlayerByUserId(entry.owner)
		if player then
			queueSync(player)
		end
	end)
end

-- Обработчики для серверных тестов (Server/Tests): те же функции, что вызывают подсказки и RemoteEvent.
InventoryService.Handlers = {
	StoreCarried = tryStoreCarried,
	StoreDisplayed = tryStoreDisplayed,
	ReplaceCarried = tryReplaceCarried,
	Action = tryAction,
	DisplayFromStorage = function(player: Player, uid: any, slot: any)
		tryAction(player, "Display", uid, slot)
	end,
}

return InventoryService
