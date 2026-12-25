--!strict
-- Единый инвентарь игрока (D46): все его коллекционные предметы — записи профиля items[uid], один экземпляр — одна
-- запись. place = "slot" (Displayed, на постаменте slot) или "storage" (Stored, в инвентаре). Здесь — чистые функции
-- без Instance: миграция и проверка профиля (схема 3), подсчёты, доход, список «Sell worse ones» (Worse) и нужен ли
-- монстр музею (Needed). Их вызывают DataService (при каждой загрузке), сервисы музея и интерфейс; проверяют
-- scripts/lune/check_inventory.luau и check_sell.
-- Описания предметов (Config/Items) и время передаются аргументом. Зависит от Shared/HatchRules (срок вылупления, D130).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local HatchRules = require(ReplicatedStorage.Shared.HatchRules)
local Throw = require(ReplicatedStorage.Shared.Config.Throw)

local Inventory = {}

Inventory.Schema = 3

export type Record = {
	id: string,
	mods: { string }?,
	place: string, -- "slot" | "storage"
	slot: number?,
	rot: number?,
	acquiredAt: number?,
	source: string?, -- "map" | "boss" | "raid"
	boss: number?, -- уровень босса-источника (локация происхождения)
	floor: string?, -- редкость этажа (D74)
	zone: number?, -- зона трассы 1…число зон, где поймано (D122: доход); пусто — родная зона вида
	hatchAt: number?, -- время сервера, когда монстр вылупится (D130); пусто — уже вылупился
	ball: string?, -- вид его Ловибума (Config/Throw.Kinds)
	from: number?, -- UserId прежнего владельца (украденное, D46)
}

export type Report = {
	moved: { string }, -- uid, снятые с несуществующего или занятого постамента в инвентарь
	fixed: { string }, -- uid, у которых исправлены поля (место, поворот, mods)
	unknown: { string }, -- uid предметов, которых нет в Config/Items (остаются в профиле)
	total: number,
	displayed: number,
	changed: boolean,
}

-- Кто остаётся на постаменте, если на одном месте несколько записей: раньше полученный, затем меньший uid.
local function older(a: { uid: string, record: any }, b: { uid: string, record: any }): boolean
	local ta = if type(a.record.acquiredAt) == "number" then a.record.acquiredAt else 0
	local tb = if type(b.record.acquiredAt) == "number" then b.record.acquiredAt else 0
	if ta ~= tb then
		return ta < tb
	end
	return a.uid < b.uid
end

local function isWhole(n: any): boolean
	return type(n) == "number" and n == n and n == math.floor(n)
end

-- Миграция v2 → v3 и проверка при каждой загрузке (повторный вызов ничего не меняет). Ничего не удаляет:
-- экспонат на несуществующем постаменте (больше slotCount и не место крыши isRoof, D112), на занятом или с неверным
-- местом уходит в инвентарь;
-- неизвестный предмет (нет в itemDefs) остаётся в профиле, но с постамента уходит в инвентарь; поворот, не кратный
-- rotateStep (GameConfig.Museum.RotateStep), сбрасывается в 0. Переименованный предмет (renames: прежний id → новый,
-- Config/ItemRenames, D97) получает новый id, если тот есть в itemDefs, — до всех проверок. now — время сервера: срок
-- вылупления не число или дальше Throw.Hatch.Horizon вперёд — ошибка записи, монстр открыт (D130). Меняет data на месте.
function Inventory.Normalize(
	data: any,
	slotCount: number,
	itemDefs: { [string]: any },
	rotateStep: number?,
	renames: { [string]: string }?,
	isRoof: ((slot: number) -> boolean)?,
	zones: number?, -- число зон трассы (#GameConfig.Zones)
	now: number?
): Report
	local step = rotateStep or 45 -- GameConfig.Museum.RotateStep
	local report: Report = { moved = {}, fixed = {}, unknown = {}, total = 0, displayed = 0, changed = false }
	if type(data.items) ~= "table" then
		data.items = {}
		report.changed = true
	end
	local bySlot: { [number]: { { uid: string, record: any } } } = {}
	local uids = {}
	for uid in data.items do
		table.insert(uids, uid)
	end
	table.sort(uids, function(a, b)
		return tostring(a) < tostring(b)
	end)
	for _, uid in uids do
		local record = data.items[uid]
		report.total += 1
		if type(record) ~= "table" then
			table.insert(report.unknown, tostring(uid)) -- нечитаемая запись: не трогаем
			continue
		end
		local wasFixed = false
		local renamed = if renames and type(record.id) == "string" then renames[record.id] else nil
		if renamed and itemDefs[record.id] == nil and itemDefs[renamed] ~= nil then
			record.id = renamed
			wasFixed = true
		end
		if type(record.id) ~= "string" or itemDefs[record.id] == nil then
			table.insert(report.unknown, uid)
			if record.place ~= "storage" or record.slot ~= nil then
				record.place = "storage"
				record.slot = nil
				table.insert(report.moved, uid)
				report.changed = true
			end
			continue
		end
		if record.place ~= "slot" and record.place ~= "storage" then
			record.place = "storage"
			wasFixed = true
		end
		if record.place == "slot" then
			local slot = record.slot
			local onRoof = isWhole(slot) and isRoof ~= nil and isRoof(slot)
			if not onRoof and (not isWhole(slot) or slot < 1 or slot > slotCount) then
				record.place = "storage"
				record.slot = nil
				table.insert(report.moved, uid)
				report.changed = true
			else
				bySlot[slot] = bySlot[slot] or {}
				table.insert(bySlot[slot], { uid = uid, record = record })
			end
		elseif record.slot ~= nil then
			record.slot = nil
			wasFixed = true
		end
		local rot = record.rot
		local validRot = type(rot) == "number" and rot == rot and rot % step == 0 and rot >= 0 and rot < 360
		if not validRot then
			record.rot = 0
			wasFixed = true
		end
		if type(record.mods) ~= "table" then
			record.mods = {}
			wasFixed = true
		end
		local zone = record.zone
		if zone ~= nil and not (isWhole(zone) and zone >= 1 and zone <= (zones or math.huge)) then
			record.zone = nil -- нечитаемая зона — родная зона вида (D122)
			wasFixed = true
		end
		if record.hatchAt ~= nil or record.ball ~= nil then
			local hatchAt = HatchRules.Valid(record.hatchAt)
			if not hatchAt or hatchAt > (now or math.huge) + Throw.Hatch.Horizon then
				record.hatchAt, record.ball = nil, nil
				wasFixed = true
			elseif record.ball ~= HatchRules.Ball(record.ball) then
				record.ball = HatchRules.Ball(record.ball)
				wasFixed = true
			end
		end
		if record.boss == nil and type(itemDefs[record.id].boss) == "number" then
			record.boss = itemDefs[record.id].boss -- локация происхождения
			wasFixed = true
		end
		if wasFixed then
			table.insert(report.fixed, uid)
			report.changed = true
		end
	end
	for _, list in bySlot do
		table.sort(list, older)
		for i, item in list do
			if i == 1 then
				report.displayed += 1
			else
				item.record.place = "storage"
				item.record.slot = nil
				table.insert(report.moved, item.uid)
				report.changed = true
			end
		end
	end
	-- только повышение до 3: старшие схемы (4 — D55) ведёт DataService
	if type(data.schema) ~= "number" or data.schema < Inventory.Schema then
		data.schema = Inventory.Schema
		report.changed = true
	end
	return report
end

-- Всего предметов, выставлено и доход в секунду (только Displayed — D37, D46). incomeOf — доход особи по её записи
-- (ThrowRules.ItemIncome: модуль от чисел не зависит); без неё доход — 0.
function Inventory.Summary(items: { [string]: any }, incomeOf: ((record: any) -> number)?): (number, number, number)
	local total, displayed, income = 0, 0, 0
	for _, record in items do
		total += 1
		if type(record) == "table" and record.place == "slot" then
			displayed += 1
			income += if incomeOf then incomeOf(record) else 0
		end
	end
	return total, displayed, income
end

export type Row = { uid: string, income: number?, rarity: string?, slot: number?, pending: boolean? }

-- «Sell worse ones» («Смысл игры», ч. 4): всё хранимое, что приносит меньше худшего на постаментах 1…slots (крыша не в
-- счёт). Ещё передаваемое (pending) и редкости keep — нет. Есть пустое открытое место — пустой список: сначала поставь.
-- rows — как их шлёт InventoryService.Sync; окно и сервер считают одинаково.
function Inventory.Worse(rows: { Row }, slots: number, keep: { [string]: boolean }): { Row }
	local out: { Row } = {}
	local shown, worst = 0, math.huge
	for _, row in rows do
		if row.slot and row.slot <= slots then
			shown += 1
			worst = math.min(worst, row.income or 0)
		end
	end
	if slots < 1 or shown < slots then
		return out
	end
	for _, row in rows do
		if not row.slot and not row.pending and (row.income or 0) < worst and not keep[row.rarity or ""] then
			table.insert(out, row)
		end
	end
	return out
end

-- Нужен ли музею монстр, которого продают (D125): «Empty» — там, куда он встаёт, есть пустое место; «Better» — мест нет,
-- но он приносит больше худшего из стоящих; иначе nil. Легендарный встаёт на крышу (roof — её места), остальные — на
-- постаменты 1…slots. rows — как в Worse; сам монстр в них не стоит (он в руках или в инвентаре).
function Inventory.Needed(
	rarity: string?,
	income: number?,
	rows: { Row },
	slots: number,
	roof: { first: number, count: number }
): string?
	local first, count = 1, slots
	if rarity == "Legendary" then
		first, count = roof.first, roof.count
	end
	local shown, worst = 0, math.huge
	for _, row in rows do
		if row.slot and row.slot >= first and row.slot < first + count then
			shown += 1
			worst = math.min(worst, row.income or 0)
		end
	end
	if shown < count then
		return "Empty"
	end
	return if shown > 0 and (income or 0) > worst then "Better" else nil
end

-- Сколько записей стоит на постаменте slot (в целом профиле должно быть 0 или 1).
function Inventory.CountOnSlot(items: { [string]: any }, slot: number): number
	local n = 0
	for _, record in items do
		if type(record) == "table" and record.place == "slot" and record.slot == slot then
			n += 1
		end
	end
	return n
end

return Inventory
