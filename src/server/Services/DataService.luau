-- Профили игроков через ProfileStore (с блокировкой сессии): загрузка, Reconcile, запись, сохранение.
-- Схема профиля — Config/ProfileTemplate (DESIGN.md §2). Повторы и pcall делает сам ProfileStore. При каждой загрузке
-- записи предметов проверяет Shared/Inventory.Normalize (D46): ничего не удаляется, экспонаты на
-- несуществующих или занятых постаментах уходят в инвентарь.
-- Кража (D46, DESIGN §6): передача записи между профилями (TransferItem), сохранение с ожиданием (SaveAndWait) и журнал
-- передач в DataStore «Transfers» (в Studio без доступа к API и у тестовых профилей — в памяти); при загрузке вора
-- незавершённые передачи решает Util/TransferJournal.
-- D122: схема 7, сохранения начаты с нуля под новыми именами (GameConfig.Data); прежние профили не переносятся.
-- Покупка и трата Ловибумов (throw.lovibums) — атомарно (монеты и запас в одном кадре, без yield); запас защиты —
-- по уровням музея (Shared/DefenseRules.Normalize); покупка уровня музея — UpgradeMuseum (монеты, уровень и продажа
-- старой защиты в одном кадре).
-- D101 шаг 5: башня снята — при загрузке поля прежней башни DEV (data.tower, builtAt у записей) стираются, записи
-- остаются обычными предметами в хранилище.
-- D80: настройки игрока Settings (Settings / SetSetting) — без смены схемы: поле добавляет Reconcile, запись проверяет
-- Settings при каждом чтении.
-- Зависит от Vendor/ProfileStore, ProfileTemplate, GameConfig, Config/Items, Config/ItemRenames, Shared/Inventory,
-- Shared/CatchRules, Shared/DefenseRules, Shared/MuseumRules, Shared/StoreRules, Shared/TutorialRules, Util/TransferJournal, Util/Log.

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local CatchRules = require(ReplicatedStorage.Shared.CatchRules)
local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
local Inventory = require(ReplicatedStorage.Shared.Inventory)
local MuseumRules = require(ReplicatedStorage.Shared.MuseumRules)
local StoreRules = require(ReplicatedStorage.Shared.StoreRules)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local TutorialRules = require(ReplicatedStorage.Shared.TutorialRules)
local ProfileTemplate = require(ReplicatedStorage.Shared.Config.ProfileTemplate)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local ItemRenames = require(ReplicatedStorage.Shared.Config.ItemRenames)
local ProfileStore = require(ServerScriptService.Server.Vendor.ProfileStore)
local Log = require(ServerScriptService.Server.Util.Log)
local TransferJournal = require(ServerScriptService.Server.Util.TransferJournal)

local store = ProfileStore.New(GameConfig.Data.StoreName, ProfileTemplate)
local profiles: { [Player]: any } = {}
local saveState: { [Player]: { last: number, pending: boolean } } = {}
-- тестовые профили (ProfileStore.Mock): журнал краж — в памяти; отметка остаётся и после выхода (D53: сохранённые
-- данные ушедшего тестового игрока читаются из того же хранилища в памяти)
local mockUsers: { [number]: boolean } = {}
local waiting: { [Player]: { string } } = {} -- передачи с решением «ждать» при загрузке (D53: проверяет TheftService)

-- Журнал передач (DESIGN §6): DataStore «Transfers», ключ to_<вор> → список записей. Пока ProfileStore работает с
-- DataStore (DataStoreState = "Access"), журнал — только там (с повторами при сбоях); без доступа к API (Studio) и у
-- тестовых профилей — в памяти сервера, как и сами профили в этом режиме.
local journalStore: DataStore? = nil
local journalMemory: { [string]: { any } } = {}
local JOURNAL_TRIES = 4

local function journalMode(user: number): string
	if mockUsers[user] then
		return "Memory"
	end
	local waited = 0
	while ProfileStore.DataStoreState == "NotReady" and waited < 15 do
		task.wait(0.25)
		waited += 0.25
	end
	if ProfileStore.DataStoreState ~= "Access" then
		return "Memory"
	end
	if not journalStore then
		journalStore = DataStoreService:GetDataStore(GameConfig.Data.TransferStoreName)
	end
	return "DataStore"
end

local function withRetries<T>(label: string, fn: () -> T): (boolean, T?)
	local delay = 0.5
	for attempt = 1, JOURNAL_TRIES do
		local ok, result = pcall(fn)
		if ok then
			return true, result
		end
		Log.Warn("DataService", ("%s, попытка %d: %s"):format(label, attempt, tostring(result)))
		if attempt < JOURNAL_TRIES then
			task.wait(delay)
			delay *= 2
		end
	end
	return false, nil
end

-- Следы башни DEV (этап B, снята D101 шаг 5): порядок этажей и признак «построен» у записей. Записи остаются.
local function stripTower(data: any)
	data.tower = nil
	for _, record in data.items or {} do
		if type(record) == "table" then
			record.builtAt = nil
		end
	end
end

local DataService = {}

-- Постаментов в музее уровня level (действующие правила, GameConfig.Museum.SlotsByLevel).
function DataService.SlotCountFor(level: number?): number
	local slots = GameConfig.Museum.SlotsByLevel
	return slots[level or 1] or slots[1]
end

local function getActiveProfile(player: Player): any
	local profile = profiles[player]
	if profile and profile:IsActive() then
		return profile
	end
	return nil
end

-- Последняя запись профиля, сессия ещё открыта (остановка сервера, перехват другим сервером): задают InventoryService —
-- ноша игрока успевает в профиль — и поверх него DefenseService: поставленная к этой ночи защита — в запас (D127) — и
-- PerkService: остаток праздника — покупателю (D143). reason — "Shutdown" (сервер закрывается) | "External" (другой сервер).
DataService.OnClosing = nil :: ((player: Player, reason: string?) -> ())?

local finishLoad: (Player, any) -> boolean

-- Загружает профиль (ждёт). true — профиль готов; false — игрока кикнули или он уже вышел.
-- mock — профиль в памяти (ProfileStore.Mock), в DataStore не пишется: серверные тесты и тестовый сервер владельца.
function DataService.LoadAsync(player: Player, mock: boolean?): boolean
	mockUsers[player.UserId] = if mock then true else nil
	local source = if mock then store.Mock else store
	local profile = source:StartSessionAsync(GameConfig.Data.KeyPrefix .. player.UserId, {
		Cancel = function()
			return player.Parent ~= Players
		end,
	})
	if profile == nil then
		if player.Parent == Players then
			player:Kick("Couldn't load your save — please rejoin")
		end
		return false
	end
	return finishLoad(player, profile)
end

-- Загрузка после начала сессии. Конец сессии (её перехватил другой сервер) ловится сразу — в том числе пока ждём
-- журнал передач (DataStore); профиль, который уже не активен, игроку не отдаётся (D52: иначе игрок остался бы без
-- сохранения, а GetData — nil посреди входа).
finishLoad = function(player: Player, profile: any): boolean
	local ended = false
	profile.OnSessionEnd:Connect(function()
		ended = true
		if profiles[player] == profile then
			profiles[player] = nil
			saveState[player] = nil
		end
		if player.Parent == Players then
			player:Kick("Your save is open on another server — please rejoin")
		end
	end)
	if ended or not profile:IsActive() then
		-- сессию перехватили ещё до загрузки: обработчик выше уже не сработает — кикнуть здесь
		if player.Parent == Players then
			player:Kick("Your save is open on another server — please rejoin")
		end
		return false
	end
	profile.OnLastSave:Connect(function(reason)
		if profiles[player] ~= profile then
			return -- обычный выход (Release): ноша и время выхода уже записаны (PlayerSession.Leave)
		end
		DataService.SetStat(player, "leftAt", os.time()) -- D126 п. 8: как RaidService.OnPlayerLeaving
		local onClosing = DataService.OnClosing
		if onClosing then
			onClosing(player, reason)
		end
	end)

	profile:AddUserId(player.UserId)
	profile:Reconcile()
	if type(profile.Data.items) ~= "table" then
		profile.Data.items = {} -- нечитаемое поле предметов (Inventory.Normalize сделал бы то же)
	end
	-- Уровень музея — целое 1…10 (D56: от него зависят места, цена следующего уровня и запас защиты).
	local savedLevel = profile.Data.museumLevel
	profile.Data.museumLevel = MuseumRules.Level(GameConfig, savedLevel)
	if profile.Data.museumLevel ~= savedLevel then
		Log.Warn(
			"DataService",
			("%s: уровень музея %s исправлен на %d"):format(
				player.Name,
				tostring(savedLevel),
				profile.Data.museumLevel
			)
		)
	end
	-- Незавершённые передачи украденного (DESIGN §6): до проверки записей; подтверждение — после загрузки.
	local confirmLater, waitLater = DataService.ResolveTransfers(player, profile.Data)
	-- D46: проверка записей при каждой загрузке; переименованные предметы — новый id (D97).
	local report = Inventory.Normalize(
		profile.Data,
		DataService.SlotCountFor(profile.Data.museumLevel),
		Items,
		GameConfig.Museum.RotateStep,
		ItemRenames,
		RoofSlots.Is, -- места крыши (D112) есть на любом уровне музея
		#GameConfig.Zones,
		workspace:GetServerTimeNow() -- срок вылупления (D130)
	)
	if #report.moved > 0 or #report.unknown > 0 then
		Log.Warn(
			"DataService",
			("%s: в инвентарь с постаментов %d, неизвестных предметов %d"):format(
				player.Name,
				#report.moved,
				#report.unknown
			)
		)
	end
	-- Башня снята (D101 шаг 5): следы прежней башни DEV стираются, записи остаются предметами.
	stripTower(profile.Data)
	StoreRules.Load(profile.Data) -- запись магазина (D143): номера чеков, усиление, запас ловушек
	-- D55: обучение — по своим предметам (pending не считается); проверка записи обучения при каждой загрузке. Схема обучения — своя (TutorialRules.Schema), не шаблона.
	if TutorialRules.Migrate(profile.Data, TutorialRules.Schema) then
		Log.Debug(
			"DataService",
			("%s: миграция v3 → v4, обучение — %s"):format(player.Name, profile.Data.tutorial.step)
		)
	end
	TutorialRules.Normalize(profile.Data)
	-- D103: обучение D55 выключено (D75, Throw.OldLoop) — пока так, оно засчитано у всех (новые и застрявшие на любом
	-- шаге): выключенная система не оставляет проверок-замков (магазин и прочее), владелец 2026-12-12
	if not GameConfig.Throw.OldLoop and TutorialRules.Skip(profile.Data) then
		Log.Debug(
			"DataService",
			("%s: обучение D55 выключено — засчитано"):format(player.Name)
		)
	end
	-- D56: запас защиты — по уровням музея. Устройствам прежнего формата (без уровня) и стоявшим на
	-- момент выхода назначается сохранённый уровень музея игрока; ничего не удаляется. Проверка — при каждой загрузке
	-- (до любых действий игрока: позже уровень музея мог бы измениться).
	if type(profile.Data.defense) ~= "table" then
		profile.Data.defense = { owned = {}, hacks = {}, installed = {} }
	end
	local devices = DefenseRules.Normalize(profile.Data.defense, profile.Data.museumLevel)
	if devices > 0 then
		Log.Debug(
			"DataService",
			("%s: устройств защиты привязано к музею уровня %s: %d"):format(
				player.Name,
				tostring(profile.Data.museumLevel),
				devices
			)
		)
	end
	if profile.Data.schema ~= ProfileTemplate.schema then
		Log.Warn(
			"DataService",
			("%s: schema %s, ожидалась %d"):format(
				player.Name,
				tostring(profile.Data.schema),
				ProfileTemplate.schema
			)
		)
	end

	if player.Parent ~= Players then
		profile:EndSession()
		return false
	end
	if ended or not profile:IsActive() then
		-- сессию перехватили, пока шла загрузка (ждали журнал): без профиля играть нельзя
		Log.Warn(
			"DataService",
			player.Name .. ": сессия профиля закончилась во время загрузки"
		)
		if player.Parent == Players then
			player:Kick("Your save is open on another server — please rejoin")
		end
		return false
	end
	profiles[player] = profile
	waiting[player] = if waitLater and #waitLater > 0 then waitLater else nil
	if confirmLater and #confirmLater > 0 then
		task.spawn(DataService.ConfirmResolved, player, confirmLater)
	end
	Log.Debug(
		"DataService",
		("Профиль %s загружен, экспонатов: %d"):format(
			player.Name,
			DataService.CountItems(player)
		)
	)
	return true
end

-- Игрок вышел: сохранить и снять блокировку сессии.
function DataService.Release(player: Player)
	local profile = profiles[player]
	profiles[player] = nil
	saveState[player] = nil
	waiting[player] = nil
	if profile then
		profile:EndSession()
	end
end

-- Который это вход игрока в игру по профилю (1 — первый); профиль не загружен — 0. Счёт ведёт ProfileStore.
function DataService.Visits(player: Player): number
	local profile = profiles[player]
	return if profile then profile.SessionLoadCount else 0
end

-- Данные профиля только для чтения; менять их можно лишь функциями ниже.
function DataService.GetData(player: Player): any
	local profile = getActiveProfile(player)
	return if profile then profile.Data else nil
end

-- Сколько у игрока монстров — в музее и в инвентаре. Украденное, которое ещё передаётся (pending), пока не его.
function DataService.CountItems(player: Player): number
	local data = DataService.GetData(player)
	local count = 0
	if data then
		for _, record in data.items do
			count += if type(record) == "table" and record.pending == nil then 1 else 0
		end
	end
	return count
end

function DataService.HasItem(player: Player, uid: string): boolean
	local data = DataService.GetData(player)
	return data ~= nil and data.items[uid] ~= nil
end

function DataService.IsSlotFree(player: Player, slot: number): boolean
	local data = DataService.GetData(player)
	if not data then
		return false
	end
	for _, record in data.items do
		if type(record) == "table" and record.place == "slot" and record.slot == slot then
			return false
		end
	end
	return true
end

-- Запись экспоната. Один экземпляр — одно место: uid и витрина не должны быть заняты.
function DataService.AddItem(player: Player, uid: string, record: { [string]: any }): boolean
	local data = DataService.GetData(player)
	if not data then
		Log.Warn(
			"DataService",
			player.Name .. ": профиль не загружен, запись отклонена"
		)
		return false
	end
	if data.items[uid] ~= nil then
		Log.Warn("DataService", ("%s: uid %s уже есть в профиле"):format(player.Name, uid))
		return false
	end
	if record.place == "slot" and not DataService.IsSlotFree(player, record.slot) then
		Log.Warn(
			"DataService",
			("%s: витрина %s уже занята в профиле"):format(player.Name, tostring(record.slot))
		)
		return false
	end
	data.items[uid] = record
	return true
end

-- Перенос записи между витриной и хранилищем. Поворот (rot) сохраняется.
-- Откат — тот же вызов со старыми place/slot в том же кадре.
function DataService.SetItemPlace(player: Player, uid: string, place: string, slot: number?): boolean
	local data = DataService.GetData(player)
	local record = data and data.items[uid]
	if not record then
		Log.Warn("DataService", ("%s: uid %s нет в профиле"):format(player.Name, uid))
		return false
	end
	if place == "slot" then
		if type(slot) ~= "number" or not DataService.IsSlotFree(player, slot) then
			Log.Warn(
				"DataService",
				("%s: витрина %s занята или не указана"):format(player.Name, tostring(slot))
			)
			return false
		end
	elseif place ~= "storage" then
		return false
	end
	record.place = place
	record.slot = if place == "slot" then slot else nil
	return true
end

-- Обмен витринами двух экспонатов одного игрока. Откат — тот же вызов ещё раз.
function DataService.SwapItemSlots(player: Player, uidA: string, uidB: string): boolean
	local data = DataService.GetData(player)
	local a = data and data.items[uidA]
	local b = data and data.items[uidB]
	if not a or not b or a.place ~= "slot" or b.place ~= "slot" or uidA == uidB then
		Log.Warn("DataService", ("%s: обмен %s ↔ %s невозможен"):format(player.Name, uidA, uidB))
		return false
	end
	a.slot, b.slot = b.slot, a.slot
	return true
end

-- Замена экспоната (D46): newUid из инвентаря встаёт на постамент oldUid, oldUid уходит в инвентарь.
-- Откат — тот же вызов с переставленными uid в том же кадре.
function DataService.ReplaceInSlot(player: Player, oldUid: string, newUid: string): boolean
	local data = DataService.GetData(player)
	local old = data and data.items[oldUid]
	local new = data and data.items[newUid]
	if not old or not new or old.place ~= "slot" or new.place ~= "storage" or oldUid == newUid then
		Log.Warn("DataService", ("%s: замена %s → %s невозможна"):format(player.Name, oldUid, newUid))
		return false
	end
	new.place, new.slot = "slot", old.slot
	old.place, old.slot = "storage", nil
	return true
end

function DataService.SetItemRotation(player: Player, uid: string, rot: number): boolean
	local data = DataService.GetData(player)
	local record = data and data.items[uid]
	if not record then
		return false
	end
	record.rot = rot
	return true
end

-- Только для отката AddItem в том же кадре (без yield между ними), если переход в ItemRegistry отказал.
function DataService.RemoveItem(player: Player, uid: string)
	local data = DataService.GetData(player)
	if data then
		data.items[uid] = nil
	end
end

-- ── Кража (D46, DESIGN §6) ─────────────────────────────────────────────────────────────────────────────────

-- Журнал вора: изменить (fn получает список и возвращает новый). Ждёт DataStore. true — записано.
function DataService.JournalUpdate(thief: number, fn: ({ any }) -> { any }): boolean
	local key = TransferJournal.Key(thief)
	if journalMode(thief) == "Memory" then
		journalMemory[key] = fn(table.clone(journalMemory[key] or {}))
		return true
	end
	local ok = withRetries("журнал " .. key .. " не записан", function()
		(journalStore :: DataStore):UpdateAsync(key, function(old)
			return fn(if type(old) == "table" then old else {})
		end)
		return true
	end)
	return ok
end

-- Журнал вора. nil — прочитать не удалось.
function DataService.JournalRead(thief: number): { any }?
	local key = TransferJournal.Key(thief)
	if journalMode(thief) == "Memory" then
		return table.clone(journalMemory[key] or {})
	end
	local ok, result = withRetries("журнал " .. key .. " не прочитан", function()
		return (journalStore :: DataStore):GetAsync(key)
	end)
	if not ok then
		return nil
	end
	return if type(result) == "table" then result else {}
end

-- Удалить из журнала вора записи с этими id.
function DataService.JournalRemove(thief: number, ids: { string }): boolean
	if #ids == 0 then
		return true
	end
	local drop = {}
	for _, id in ids do
		drop[id] = true
	end
	return DataService.JournalUpdate(thief, function(list)
		local keep = {}
		for _, entry in list do
			if type(entry) ~= "table" or not drop[entry.id] then
				table.insert(keep, entry)
			end
		end
		return keep
	end)
end

-- Сохранённые (не живые) данные игрока userId и есть ли у профиля живая сессия. nil — прочитать не удалось или
-- ProfileStore закрывается (ничего не известно).
function DataService.ReadSaved(userId: number): (any?, boolean)
	local source = if mockUsers[userId] then store.Mock else store
	local ok, result = pcall(function()
		return source:GetAsync(GameConfig.Data.KeyPrefix .. userId)
	end)
	if not ok or result == nil then
		return nil, false
	end
	return result.Data or {}, result.Session ~= nil
end

-- Сохранена ли у жертвы метка передачи id (TransferJournal.Resolve): true / false / nil — неизвестно.
local function victimOut(from: number, id: string, age: number): boolean?
	local data, active = DataService.ReadSaved(from)
	if data == nil then
		return nil
	end
	local marks = data.transfersOut
	if type(marks) == "table" and marks[id] ~= nil then
		return true
	end
	if active and age < TransferJournal.SessionGrace then
		return nil -- живая сессия могла ещё не сохранить удаление
	end
	return false
end

-- При загрузке вора: незавершённые передачи по журналу и меткам (TransferJournal). Меняет data до проверки записей.
-- Возвращает действия, которые надо подтвердить сохранением (ConfirmResolved), или nil, и id передач с решением
-- «ждать» (D53: их во время сессии перепроверяет TheftService.WatchTransfers).
function DataService.ResolveTransfers(player: Player, data: any): ({ any }?, { string }?)
	local entries = DataService.JournalRead(player.UserId)
	if entries == nil then
		Log.Warn(
			"DataService",
			player.Name
				.. ": журнал передач не прочитан — передачи решатся при следующем входе"
		)
		return nil
	end
	local now = os.time()
	local actions = TransferJournal.Resolve(entries, data, now, victimOut)
	local waits = {}
	for _, action in actions do
		if action.kind == "wait" then
			table.insert(waits, action.id)
		end
	end
	local done, confirm = TransferJournal.Apply(actions, data, now)
	TransferJournal.Prune(data, entries, now)
	if #done > 0 then
		DataService.JournalRemove(player.UserId, done)
	end
	if #confirm > 0 or #done > 0 or #waits > 0 then
		Log.Warn(
			"DataService",
			("%s: передач по журналу — решено %d, ждут сохранения %d, ждут жертву %d"):format(
				player.Name,
				#done,
				#confirm,
				#waits
			)
		)
	end
	return confirm, waits
end

-- Передачи, которые при загрузке ждали жертву (id); забирает список (D53, TheftService.WatchTransfers).
function DataService.TakeWaitingTransfers(player: Player): { string }?
	local ids = waiting[player]
	waiting[player] = nil
	return ids
end

-- Повторная проверка передач ids во время сессии вора (D53). Решение — только однозначное: метка жертвы сохранена
-- (выдать или оставить) или у жертвы нет живой сессии и метки нет (кража не состоялась — убрать у вора). Живая
-- сессия без метки — ждать дальше: решение по сроку (TransferJournal.SessionGrace) принимается только при входе, как
-- раньше. Применяет решения к профилю в памяти в одном кадре после всех чтений. Возвращает применённые действия,
-- оставшиеся id и действия для ConfirmResolved; nil — профиль не загружен или журнал не прочитан.
function DataService.ResolveWaiting(player: Player, ids: { string }): ({ any }?, { string }, { any })
	local want: { [string]: boolean } = {}
	for _, id in ids do
		want[id] = true
	end
	local entries = DataService.JournalRead(player.UserId)
	local data = DataService.GetData(player)
	if entries == nil or data == nil then
		return nil, ids, {}
	end
	-- жертвы нужных передач: из журнала и из записей вора с pending (без журнала — from в записи)
	local sources: { [string]: number } = {}
	local chosen = {}
	for _, entry in entries do
		if type(entry) == "table" and type(entry.id) == "string" and want[entry.id] then
			table.insert(chosen, entry)
			sources[entry.id] = tonumber(entry.from) or 0
		end
	end
	for _, record in data.items do
		if type(record) == "table" and type(record.pending) == "string" and want[record.pending] then
			sources[record.pending] = sources[record.pending] or tonumber(record.from) or 0
		end
	end
	-- чтения сохранений жертв (ждут DataStore) — до решений
	local outcome: { [string]: boolean? } = {}
	for id, from in sources do
		local saved, active = DataService.ReadSaved(from)
		if saved ~= nil then
			local marks = saved.transfersOut
			if type(marks) == "table" and marks[id] ~= nil then
				outcome[id] = true
			elseif not active then
				outcome[id] = false
			end
		end
	end
	data = DataService.GetData(player)
	if data == nil then
		return nil, ids, {}
	end
	-- решения и применение — в одном кадре, без yield
	local now = os.time()
	local actions = {}
	for _, action in
		TransferJournal.Resolve(chosen, data, now, function(_from: number, id: string): boolean?
			return outcome[id]
		end)
	do
		if want[action.id] then
			table.insert(actions, action)
		end
	end
	local left, seen = {}, {}
	for _, action in actions do
		seen[action.id] = true
		if action.kind == "wait" then
			table.insert(left, action.id)
		end
	end
	local _, confirm = TransferJournal.Apply(actions, data, now)
	-- «уже закрыта» (done) — тоже через ConfirmResolved: запись журнала удаляется только после сохранения (D53, ревью)
	for _, action in actions do
		if action.kind == "done" and action.journal then
			table.insert(confirm, action)
		end
	end
	local applied = {}
	for _, action in actions do
		if action.kind ~= "wait" then
			table.insert(applied, action)
		end
	end
	for _, id in ids do
		if not seen[id] then
			-- ни записи журнала, ни pending: передачу уже закрыли (другим путём) — больше не ждать
			Log.Debug("DataService", ("%s: передача %s уже закрыта"):format(player.Name, id))
		end
	end
	return applied, left, confirm
end

-- После загрузки: дождаться сохранения, в котором есть решения журнала, и только тогда удалить записи журнала.
function DataService.ConfirmResolved(player: Player, actions: { any })
	local ok = DataService.SaveAndWait(player, 30, function(saved)
		for _, action in actions do
			if not TransferJournal.Confirmed(action, saved) then
				return false
			end
		end
		return true
	end)
	if ok then
		local ids = {}
		for _, action in actions do
			if action.journal then
				table.insert(ids, action.id)
			end
		end
		DataService.JournalRemove(player.UserId, ids)
	end
end

-- Передача владения (шаг 2 журнала): у жертвы запись удаляется и ставится метка transfersOut[id], вору добавляется
-- запись с pending = id и метка transfersIn[id]. Один кадр, без yield. false — записи нет у жертвы, uid уже у вора или
-- профиль не загружен.
function DataService.TransferItem(
	victim: Player,
	thief: Player,
	uid: string,
	record: { [string]: any },
	transferId: string
): boolean
	local from = DataService.GetData(victim)
	local to = DataService.GetData(thief)
	if not from or not to or from.items[uid] == nil or to.items[uid] ~= nil then
		Log.Warn(
			"DataService",
			("передача %s: %s → %s невозможна"):format(uid, victim.Name, thief.Name)
		)
		return false
	end
	local now = os.time()
	local copy = table.clone(record)
	copy.pending = transferId
	from.transfersOut = if type(from.transfersOut) == "table" then from.transfersOut else {}
	to.transfersIn = if type(to.transfersIn) == "table" then to.transfersIn else {}
	from.items[uid] = nil
	from.transfersOut[transferId] = { uid = uid, at = now }
	to.items[uid] = copy
	to.transfersIn[transferId] = { uid = uid, at = now }
	return true
end

-- Откат TransferItem в том же кадре (реестр отказал).
function DataService.UndoTransfer(
	victim: Player,
	thief: Player,
	uid: string,
	original: { [string]: any },
	transferId: string
)
	local from = DataService.GetData(victim)
	local to = DataService.GetData(thief)
	if to then
		to.items[uid] = nil
		if type(to.transfersIn) == "table" then
			to.transfersIn[transferId] = nil
		end
	end
	if from then
		from.items[uid] = original
		if type(from.transfersOut) == "table" then
			from.transfersOut[transferId] = nil
		end
	end
end

-- Передача подтверждена: у записи вора снимается pending.
function DataService.ClearPending(player: Player, uid: string, transferId: string)
	local data = DataService.GetData(player)
	local record = data and data.items[uid]
	if record and record.pending == transferId then
		record.pending = nil
	end
end

local function stateOf(player: Player): { last: number, pending: boolean }
	local state = saveState[player]
	if not state then
		state = { last = -math.huge, pending = false }
		saveState[player] = state
	end
	return state
end

-- Запросить запись профиля, если с прошлой нашей прошло MinSaveInterval (лимит DataStore — запись ключа раз в 6 с,
-- D52). true — запрошено.
local function saveIfAllowed(player: Player, profile: any): boolean
	if profiles[player] ~= profile or not profile:IsActive() then
		return false -- игрок вышел: закрытый профиль не пишем и состояние не заводим заново
	end
	local state = stateOf(player)
	if os.clock() - state.last < GameConfig.Data.MinSaveInterval then
		return false
	end
	state.last = os.clock()
	profile:Save()
	return true
end

-- Сохранить профиль и дождаться записи, в которой выполнено check(сохранённые данные), не дольше timeout секунд.
-- Сохранение, начатое раньше (снимок до изменений), не засчитывается: проверяется содержимое. true — записано.
-- Запросы записи — не чаще MinSaveInterval (D52), включая внеочередные сохранения (RequestSave).
function DataService.SaveAndWait(player: Player, timeout: number, check: ((any) -> boolean)?): boolean
	local profile = getActiveProfile(player)
	if not profile then
		return false
	end
	local saved = false
	local connection = profile.OnAfterSave:Connect(function(lastSaved)
		if check == nil or (type(lastSaved) == "table" and check(lastSaved)) then
			saved = true
		end
	end)
	local started = os.clock()
	saveIfAllowed(player, profile)
	while not saved and os.clock() - started < timeout and profile:IsActive() do
		task.wait(0.1)
		if not saved then
			saveIfAllowed(player, profile)
		end
	end
	connection:Disconnect()
	return saved
end

-- Есть ли в последней записанной копии профиля то, что проверяет check (чек уже сохранён — ждать нечего, D143).
function DataService.IsSaved(player: Player, check: (any) -> boolean): boolean
	local profile = getActiveProfile(player)
	return profile ~= nil and type(profile.LastSavedData) == "table" and check(profile.LastSavedData)
end

-- Запись магазина за Robux (D143, StoreRules.Record); nil — профиль не загружен.
function DataService.Store(player: Player): StoreRules.Record?
	local data = DataService.GetData(player)
	return if data then StoreRules.Normalize(data) else nil
end

-- Списать монеты (покупки защиты и взлома, D37). false — не хватает или профиль не загружен.
function DataService.Spend(player: Player, amount: number): boolean
	local data = DataService.GetData(player)
	if not data or amount ~= amount or amount < 0 or data.coins < amount then
		return false
	end
	data.coins -= amount
	return true
end

-- ── Ловибумы (D55) ─────────────────────────────────────────────────────────────────────────────────────────

-- Запас Ловибумов (throw.lovibums = { Turbo, Mega, Omega }, D121, D143), проверенный; nil — профиль не загружен.
function DataService.Lovibums(player: Player): { [string]: number }?
	local throw = DataService.Throw(player)
	return if throw then throw.lovibums else nil
end

-- Покупка (D61, D121): цена списывается один раз, в запас — ровно CatchRules.Config.PerBuy штук; монеты и запас — в
-- одном кадре (без yield). price — цена набора (CatchRules.Price; проверки — в ShopService, здесь последняя защита
-- данных). false — не хватает монет, переполнение запаса, вид не продаётся или профиль не загружен.
function DataService.BuyLovibums(player: Player, kind: string, price: number): boolean
	local data = DataService.GetData(player)
	local lovibums = DataService.Lovibums(player)
	if not data or not lovibums or CatchRules.Config.KindPrice[kind] == nil then
		return false
	end
	if not CatchRules.IsWhole(price) or price <= 0 or data.coins < price then
		return false
	end
	local count = CatchRules.Config.PerBuy
	local have = CatchRules.Stock(lovibums, kind)
	if have + count > CatchRules.Config.MaxStock then
		return false
	end
	data.coins -= price
	lovibums[kind] = have + count
	return true
end

-- Списать один Ловибум (выстрел: до результата). false — нет такого. Бум не тратится — всегда true.
function DataService.SpendLovibum(player: Player, kind: string): boolean
	local lovibums = DataService.Lovibums(player)
	if not lovibums or not CatchRules.Has(lovibums, kind) then
		return false
	end
	if not CatchRules.IsFree(kind) then
		local have = CatchRules.Stock(lovibums, kind)
		lovibums[kind] = if have > 1 then have - 1 else nil
	end
	return true
end

-- Вернуть один Ловибум (выстрел не состоялся после списания — откат записи). false — нечего возвращать. Бум не
-- списывался — запас не растёт.
function DataService.RefundLovibum(player: Player, kind: string): boolean
	local lovibums = DataService.Lovibums(player)
	if not lovibums or not CatchRules.IsKind(kind) then
		return false
	end
	if not CatchRules.IsFree(kind) then
		lovibums[kind] = CatchRules.Stock(lovibums, kind) + 1
	end
	return true
end

-- Запись выстрела, проверенная: { record = рекорд дальности, м; bosses = { Z<биом> → количество }; bossZone = { Z<биом> →
-- лучшая зона трассы, где пойман босс (D122: доход на крыше) }; bossMeter = { Z<биом> → счётчик 0…1 до верного босса };
-- roof = биом босса на крыше или nil; lovibums = { Turbo, Mega }; autoSell = { below = доход/с } или nil }. nil —
-- профиль не загружен.
function DataService.Throw(player: Player): any
	local data = DataService.GetData(player)
	if not data then
		return nil
	end
	local t = data.throw
	if type(t) ~= "table" then
		t = {}
		data.throw = t
	end
	if type(t.record) ~= "number" or t.record ~= t.record or t.record < 0 then
		t.record = 0
	end
	local biomes = #GameConfig.Biomes
	local function biomeOf(key: any): number?
		local biome = type(key) == "string" and tonumber(key:match("^Z(%d+)$"))
		return if biome and biome >= 1 and biome <= biomes then biome else nil
	end
	for _, field in { "bosses", "bossZone", "bossMeter" } do
		if type(t[field]) ~= "table" then
			t[field] = {}
		end
	end
	for key, n in t.bosses do
		if not biomeOf(key) or type(n) ~= "number" or n < 1 or n ~= math.floor(n) then
			t.bosses[key] = nil
		end
	end
	for key, zone in t.bossZone do
		if t.bosses[key] == nil or not CatchRules.IsWhole(zone) or zone < 1 or zone > #GameConfig.Zones then
			t.bossZone[key] = nil
		end
	end
	for key, meter in t.bossMeter do
		if not biomeOf(key) or type(meter) ~= "number" or not (meter > 0 and meter < 1) then
			t.bossMeter[key] = nil
		end
	end
	if type(t.roof) ~= "number" or (t.bosses["Z" .. t.roof] or 0) < 1 then
		t.roof = nil
	end
	t.autoSell = ThrowRules.SellFilter(t.autoSell) -- прежние поля (редкость, повторы) уходят
	t.lovibums = CatchRules.Normalize(t.lovibums)
	return t
end

-- ── Настройки игрока (D80) ─────────────────────────────────────────────────────────────────────────────────────────

-- Настройки игрока, проверенные: { LessFlashes, LessShake } — только ключи ProfileTemplate.Settings, значения boolean
-- (нет поля или не та запись — значение по умолчанию; чужие ключи убираются). nil — профиль не загружен.
function DataService.Settings(player: Player): { [string]: boolean }?
	local data = DataService.GetData(player)
	if not data then
		return nil
	end
	local settings = data.Settings
	if type(settings) ~= "table" then
		settings = {}
		data.Settings = settings
	end
	for key in settings do
		if ProfileTemplate.Settings[key] == nil then
			settings[key] = nil
		end
	end
	for key, default in ProfileTemplate.Settings do
		if type(settings[key]) ~= "boolean" then
			settings[key] = default
		end
	end
	return settings
end

-- Записать одну настройку: key — ключ ProfileTemplate.Settings, value — boolean. Без yield. false — отказ (профиль не
-- загружен, чужой ключ или не тот тип).
function DataService.SetSetting(player: Player, key: any, value: any): boolean
	if type(key) ~= "string" or ProfileTemplate.Settings[key] == nil or type(value) ~= "boolean" then
		return false
	end
	local settings = DataService.Settings(player)
	if not settings then
		return false
	end
	settings[key] = value
	return true
end

-- ── Обучение (D55) ─────────────────────────────────────────────────────────────────────────────────────────

-- Запись обучения (проверенная); nil — профиль не загружен. Менять — через SetTutorial.
function DataService.Tutorial(player: Player): TutorialRules.State?
	local data = DataService.GetData(player)
	return if data then TutorialRules.Normalize(data) else nil
end

-- Изменить запись обучения (TutorialRules.Apply: шаг — только вперёд, itemId и uid — один раз, placed — только при
-- записи предмета). Без yield. false — отказ.
function DataService.SetTutorial(player: Player, fields: { [string]: any }): boolean
	local data = DataService.GetData(player)
	if not data then
		return false
	end
	return TutorialRules.Apply(TutorialRules.Normalize(data), data.items, fields)
end

-- Защита музея в профиле (D37, D56): { owned = { вид → { L<уровень покупки> → n } }, hacks = { L<уровень> → n },
-- installed = { вид → { cycle, level } } } — проверенная (DefenseRules.Normalize: запись прежнего формата
-- закрепляется за уровнем музея в профиле). Менять запас — функциями DefenseRules (Add, Take).
function DataService.Defense(player: Player): any
	local data = DataService.GetData(player)
	if not data then
		return nil
	end
	if type(data.defense) ~= "table" then
		data.defense = { owned = {}, hacks = {}, installed = {} }
	end
	DefenseRules.Normalize(data.defense, data.museumLevel)
	return data.defense
end

-- Числовое поле статистики (номер события кражи и т. п.).
function DataService.SetStat(player: Player, statName: string, value: number)
	local data = DataService.GetData(player)
	if data then
		data.stats[statName] = value
	end
end

function DataService.GetStat(player: Player, statName: string): number?
	local data = DataService.GetData(player)
	local value = data and data.stats[statName]
	return if type(value) == "number" then value else nil
end

-- Сила от качания (D30): прибавка, потолок GameConfig.Gym.MaxStrength. Возвращает новую силу или nil.
function DataService.AddStrength(player: Player, amount: number): number?
	local data = DataService.GetData(player)
	if not data or amount ~= amount or amount <= 0 then
		return nil
	end
	data.strength = math.min(data.strength + amount, GameConfig.Gym.MaxStrength)
	return data.strength
end

-- Улучшение гантели за монеты: списывает price и поднимает уровень на 1. false — не хватает монет
-- или уровень уже последний (проверки — в GymService, здесь последняя защита данных).
function DataService.UpgradeDumbbell(player: Player, price: number, maxLevel: number): boolean
	local data = DataService.GetData(player)
	if not data or data.dumbbellLevel >= maxLevel or data.coins < price then
		return false
	end
	data.coins -= price
	data.dumbbellLevel += 1
	return true
end

-- Улучшение музея за монеты (D56): списывает цену и поднимает уровень с fromLevel на следующий — одно действие, без
-- yield (либо и монеты списаны, и уровень выше, либо не изменилось ничего). Фазу, обучение и частоту запросов
-- проверяет MuseumUpgradeService; здесь — последняя защита данных: уровень в профиле должен быть ровно fromLevel
-- (повторный или одновременный запрос того же уровня второй раз не списывает), цена берётся из конфига по уровню
-- профиля, а не от вызывающего. Запас защиты прежних уровней на новом не ставится — в том же кадре он продан по полной
-- цене (D126 п. 7, DefenseRules.SellOther; в счёт цены улучшения не идёт). true — куплено; возвращает ещё новую сумму
-- монет, новый уровень и деньги за старую защиту.
function DataService.UpgradeMuseum(player: Player, fromLevel: number): (boolean, number?, number?, number?)
	local data = DataService.GetData(player)
	if not data or data.museumLevel ~= fromLevel then
		return false
	end
	local price = MuseumRules.Price(GameConfig, fromLevel)
	if not price or type(data.coins) ~= "number" or data.coins ~= data.coins or data.coins < price then
		return false
	end
	-- Defense закрепляет запас без уровня за прежним уровнем; сумма — до списания: запас сразу пуст, второй раз не вернут
	local sold = DefenseRules.SellOther(GameConfig.Defense, DataService.Defense(player).owned, fromLevel + 1)
	data.coins += sold - price
	data.museumLevel = fromLevel + 1
	return true, data.coins, data.museumLevel, sold
end

-- Монеты (только DevTools в Studio, пока нет экономики шага 7).
function DataService.AddCoins(player: Player, amount: number): number?
	local data = DataService.GetData(player)
	if not data or amount ~= amount then
		return nil
	end
	data.coins = math.max(data.coins + amount, 0)
	return data.coins
end

function DataService.IncrementStat(player: Player, statName: string)
	local data = DataService.GetData(player)
	if data then
		data.stats[statName] = (data.stats[statName] or 0) + 1
	end
end

-- Внеочередное сохранение, не чаще раза в SaveCooldown секунд (лишние запросы склеиваются).
function DataService.RequestSave(player: Player)
	if not getActiveProfile(player) then
		return
	end
	local state = stateOf(player)
	if state.pending then
		return
	end
	local cooldown = math.max(GameConfig.Data.SaveCooldown, GameConfig.Data.MinSaveInterval)
	local delay = state.last + cooldown - os.clock()
	state.pending = true
	task.delay(math.max(delay, 0), function()
		state.pending = false
		local profile = getActiveProfile(player)
		if profile and not saveIfAllowed(player, profile) then
			DataService.RequestSave(player) -- только что записывали (подтверждение кражи): позже, не чаще MinSaveInterval
		end
	end)
end

-- Для серверных тестов (Server/Tests): загрузка после начала сессии (моделирование перехвата сессии) и профиль игрока
-- (подсчёт запросов записи).
DataService.Handlers = {
	FinishLoad = function(player: Player, profile: any): boolean
		return finishLoad(player, profile)
	end,
	Profile = function(player: Player): any
		return profiles[player]
	end,
}

return DataService
