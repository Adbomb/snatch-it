-- Единый инвентарь игрока (D46, бывшее хранилище): все его коллекционные предметы — записи профиля items[uid],
-- Stored (в инвентаре) или Displayed (на постаменте). Количество не ограничено. Входы:
--   сундук у входа — «В инвентарь»: несомый предмет становится собственностью (Carried → Stored), в любую фазу;
--   пустой постамент — «Выставить из инвентаря» (открывает окно на клиенте); tryStoreDisplayed (Displayed → Stored у
--   постамента) — только для серверных тестов: подсказки «В инвентарь» на постаменте нет (D104);
--   окно «Инвентарь» (RemoteEvent InventoryAction) откуда угодно: Display (uid, постамент), Remove (uid),
--   Replace (uid, постамент) — замена атомарна, Sell (uid), Rotate (uid) и Move (uid, постамент) — D104: подсказок
--   хозяину на занятом постаменте больше нет.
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

-- Отправляет владельцу весь инвентарь: { uid, itemId, rarity, income, zone, slot?, pending? } (slot — постамент, если
-- выставлен; pending — украденное ещё передаётся по журналу, выставить нельзя) и атрибуты для подсказок и интерфейса: StorageCount
-- (в инвентаре), MuseumSlots (постаментов в музее), MuseumLevel (уровень музея, D56).
local syncCount: { [Player]: number } = {} -- сколько раз слали инвентарь (отложенный Sync не повторяет прямой)

function InventoryService.Sync(player: Player)
	syncCount[player] = (syncCount[player] or 0) + 1
	local list, stored = {}, 0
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
				pending = pending or nil,
			}
			table.insert(list, row)
			ensurePreview(entry.itemId, row.rarity)
			if entry.state == "Stored" then
				stored += 1
			end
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
	if not entry or entry.state ~= "Carried" then
		return
	end

	local recorded = DataService.AddItem(player, uid, {
		id = entry.itemId,
		mods = {},
		place = "storage",
		rot = 0,
		acquiredAt = os.time(),
		source = if entry.boss then "boss" else "map",
		boss = entry.boss, -- уровень босса-источника: локация происхождения (D37, D46)
		rarity = entry.rarity, -- редкость особи (D100); пусто — редкость вида
		zone = entry.zone, -- зона трассы, где поймано (D122: доход); пусто — родная зона вида
	})
	if not recorded then
		Notify.Send(player, "Couldn't save the item — it stays in your hands", "Stop")
		return
	end
	if not ItemRegistry.Transition(uid, "Stored", { owner = player.UserId }) then
		DataService.RemoveItem(player, uid)
		Notify.Send(player, "Couldn't put the item away — it stays in your hands", "Stop")
		return
	end
	local part = CarryService.ReleaseToMuseum(player, uid)
	if part then
		part:Destroy()
	end
	DataService.IncrementStat(player, "delivered")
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
	MuseumService.TellDisplayed(
		player,
		if MuseumService.AtPlinth(slot)
			then Loc.Msg("Museum.PlinthDisplayed", Loc.Name(nameOf(entry.itemId)))
			elseif RoofSlots.Is(slot) then Loc.Msg(
				"Museum.RoofDisplayed",
				Loc.Name(nameOf(entry.itemId)),
				RoofSlots.Index(slot)
			)
			else Loc.Msg("Museum.Displayed", Loc.Name(nameOf(entry.itemId)), slot)
	)
	MuseumService.Present(player, plot, slot, entry.itemId, ItemRegistry.RarityOf(entry))
end

-- Окно «Инвентарь»: заменить экспонат на постаменте slot предметом uid из инвентаря (атомарно).
local function replace(player: Player, plot: PlotService.Plot, data: any, uid: any, slot: number)
	if not storedItem(player, data, uid) or not slotAllowed(player, uid, slot) then
		return
	end
	local oldUid = ItemRegistry.GetSlotItem(player.UserId, slot)
	if not oldUid then
		display(player, plot, data, uid, slot) -- постамент освободился — просто выставить
		return
	end
	local entry = ItemRegistry.Get(uid) :: ItemRegistry.Entry -- D101 §7 п.3: музей допускает повторы
	local part = ItemFactory.Create(
		entry.itemId,
		ItemRegistry.RarityOf(entry),
		if RoofSlots.Is(slot) then "Roof" else "Pedestal"
	)
	if not MuseumService.ExhibitsUnlocked(player) then
		part:Destroy()
		return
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
		return
	end
	if not DataService.ReplaceInSlot(player, oldUid, uid) then
		part:Destroy()
		Notify.Send(player, "Couldn't replace the exhibit", "Stop")
		return
	end
	local ok, _, oldPart = ItemRegistry.ReplaceSlot(player.UserId, slot, uid, part)
	if not ok then
		DataService.ReplaceInSlot(player, uid, oldUid)
		part:Destroy()
		Notify.Send(player, "Couldn't replace the exhibit", "Stop")
		return
	end
	if oldPart then
		oldPart:Destroy()
	end
	MuseumService.PlaceExhibit(part, plot, slot, data.items[uid].rot or 0)
	DataService.RequestSave(player)
	InventoryService.Sync(player)
	Notify.Send(
		player,
		if MuseumService.AtPlinth(slot)
			then Loc.Msg("Museum.PlinthReplaced", Loc.Name(nameOf(entry.itemId)), Loc.Name(nameOf(old.itemId)))
			else Loc.Msg(
				if RoofSlots.Is(slot) then "Museum.RoofReplaced" else "Museum.Replaced",
				if RoofSlots.Is(slot) then RoofSlots.Index(slot) else slot,
				Loc.Name(nameOf(entry.itemId)),
				Loc.Name(nameOf(old.itemId))
			),
		"Go"
	)
	MuseumService.Present(player, plot, slot, entry.itemId, ItemRegistry.RarityOf(entry))
end

-- RemoteEvent InventoryAction: (действие, uid, постамент). Всё проверяет сервер; лишние вызовы режет limiter.
-- Окно «Инвентарь»: продать предмет из инвентаря (D75): монеты — доход особи за Throw.SellSeconds секунд.
-- Порядок: проверки → профиль (запись убрана, монеты начислены) → реестр; отказ реестра возвращает запись.
local function sell(player: Player, data: any, uid: any)
	local entry = storedItem(player, data, uid)
	if not entry then
		return
	end
	local record = data.items[uid]
	local price = ThrowRules.SellPrice(IncomeService.Of(entry.itemId, entry.rarity, entry.zone))
	DataService.RemoveItem(player, uid)
	if data.items[uid] ~= nil or not DataService.AddCoins(player, price) then
		data.items[uid] = record
		Notify.Send(player, "Couldn't sell the item", "Stop")
		return
	end
	if not ItemRegistry.Unload(uid) then
		data.items[uid] = record
		DataService.AddCoins(player, -price)
		Notify.Send(player, "Couldn't sell the item", "Stop")
		return
	end
	player:SetAttribute("Coins", data.coins)
	DataService.RequestSave(player)
	InventoryService.Sync(player)
	Notify.Send(player, Loc.Msg("Inventory.Sold", Loc.Name(nameOf(entry.itemId)), price), "Go")
end

local function tryAction(player: Player, action: any, uid: any, slot: any)
	if not limiter:Allow(player) then
		return
	end
	if
		action ~= "Display"
		and action ~= "Remove"
		and action ~= "Replace"
		and action ~= "Sell"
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
	if type(uid) ~= "string" or #uid > MAX_UID_LENGTH then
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
	if action == "Sell" then
		sell(player, data, uid)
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

function InventoryService.Init()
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
		end
	end
	Remotes.Get(Remotes.Names.InventoryAction).OnServerEvent:Connect(tryAction)
	Players.PlayerRemoving:Connect(function(player)
		syncCount[player] = nil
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
	Action = tryAction,
	DisplayFromStorage = function(player: Player, uid: any, slot: any)
		tryAction(player, "Display", uid, slot)
	end,
}

return InventoryService
