--!nocheck
-- Проверка единого инвентаря без Roblox Studio (D46): миграция профиля v2 → v3 на копиях данных (Shared/Inventory),
-- подсчёты и доход по зоне поимки и редкости (D122), зона в записи, правило «когда можно менять экспонаты» и фазы кражи
-- (Shared/GameTime). Реальные сохранения не трогаются: все профили — таблицы в памяти.
-- Запуск из корня репозитория: lune run scripts/lune/check_inventory.luau. Ошибка — код возврата 1.

local process = require("@lune/process")

local Env = require("./env")

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local Inventory = Env.Require("ReplicatedStorage.Shared.Inventory")
local RoofSlots = Env.Require("ReplicatedStorage.Shared.RoofSlots")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

local function deepCopy(value)
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for k, v in value do
		out[k] = deepCopy(v)
	end
	return out
end

local function deepEqual(a, b): boolean
	if type(a) ~= type(b) then
		return false
	end
	if type(a) ~= "table" then
		return a == b
	end
	for k, v in a do
		if not deepEqual(v, b[k]) then
			return false
		end
	end
	for k in b do
		if a[k] == nil then
			return false
		end
	end
	return true
end

-- Предметы босса 1 с доходом (настоящие id из каталога), по имени — чтобы тест был воспроизводимым.
local ids = {}
for id, def in Items do
	if type(def) == "table" and def.boss == 1 and not def.legacy and (def.income or 0) > 0 then
		table.insert(ids, id)
	end
end
table.sort(ids)
assert(#ids >= 4, "нужно хотя бы 4 предмета босса 1")
local A, B, C, D = ids[1], ids[2], ids[3], ids[4]
local SLOTS = GameConfig.Museum.SlotsByLevel[1]
local ZONES = #GameConfig.Zones

-- Доход особи по её записи — как в игре (IncomeService, InventoryService).
local function incomeOf(record): number
	return ThrowRules.ItemIncome(record.id, record.rarity, record.zone)
end

local function v2Profile(items)
	return { schema = 2, coins = 1234, museumLevel = 1, strength = 10, dumbbellLevel = 1, items = items, stats = {} }
end
local function rec(id, place, slot, extra)
	local r = { id = id, mods = {}, place = place, slot = slot, rot = 0, acquiredAt = 100, source = "boss", boss = 1 }
	for k, v in extra or {} do
		r[k] = v
	end
	return r
end
local function uidsOf(items)
	local out = {}
	for uid in items do
		table.insert(out, uid)
	end
	table.sort(out)
	return table.concat(out, ",")
end

print("Миграция профиля v2 → v3 (копии данных):")
do
	-- Обычный профиль: 3 на постаментах, 2 в инвентаре, повторы одного предмета — разные экземпляры.
	local original = v2Profile({
		u1 = rec(A, "slot", 1),
		u2 = rec(B, "slot", 2),
		u3 = rec(A, "slot", 3),
		u4 = rec(A, "storage"),
		u5 = rec(C, "storage"),
	})
	local data = deepCopy(original)
	local report = Inventory.Normalize(data, SLOTS, Items)
	check(data.schema == 3, "схема 2 → 3")
	check(
		#report.moved == 0 and #report.unknown == 0,
		"обычный профиль: ни один экспонат не сдвинут"
	)
	check(
		uidsOf(data.items) == uidsOf(original.items),
		"все uid на месте, новых нет (повторы A не объединены)"
	)
	local same = true
	for uid, r in original.items do
		local n = data.items[uid]
		same = same and n.id == r.id and n.place == r.place and n.slot == r.slot
	end
	check(same, "предметы, места и постаменты не изменились")
	local total, displayed, income = Inventory.Summary(data.items, incomeOf)
	check(
		total == 5 and displayed == 3 and income == 2 * incomeOf({ id = A }) + incomeOf({ id = B }) and income > 0,
		("доход — только с постаментов: %s = 2 × %s + %s"):format(tostring(income), A, B)
	)
	check(
		select(3, Inventory.Summary(data.items)) == 0,
		"без правила дохода — только подсчёт"
	)
	check(data.coins == 1234 and data.strength == 10, "монеты и сила не тронуты")

	local again = deepCopy(data)
	local second = Inventory.Normalize(again, SLOTS, Items)
	check(
		not second.changed and deepEqual(again, data),
		"повторная миграция ничего не меняет и не создаёт экземпляров"
	)
end

do
	-- Два экспоната на одном постаменте: остаётся раньше полученный, второй — в инвентарь (не теряется).
	local data = v2Profile({
		late = rec(A, "slot", 2, { acquiredAt = 500 }),
		early = rec(B, "slot", 2, { acquiredAt = 50 }),
	})
	local report = Inventory.Normalize(data, SLOTS, Items)
	check(
		data.items.early.place == "slot" and data.items.early.slot == 2 and data.items.late.place == "storage",
		"двойной постамент: старший экземпляр на месте, младший — в инвентарь"
	)
	check(#report.moved == 1 and report.moved[1] == "late", "в отчёте один перенос")
	check(Inventory.CountOnSlot(data.items, 2) == 1, "на постаменте 2 одна запись")
end

do
	-- Постамент вне музея, дробный, отрицательный; неверное место; кривой поворот.
	local data = v2Profile({
		far = rec(A, "slot", SLOTS + 1),
		frac = rec(B, "slot", 1.5),
		neg = rec(C, "slot", -1),
		odd = rec(D, "museum", 3),
		rot = rec(A, "slot", 4, { rot = 33 }),
		nomods = rec(B, "storage", nil, { mods = "x" }),
	})
	local report = Inventory.Normalize(data, SLOTS, Items)
	check(
		data.items.far.place == "storage" and data.items.frac.place == "storage" and data.items.neg.place == "storage",
		"постамент вне музея, дробный и отрицательный — в инвентарь"
	)
	check(
		data.items.odd.place == "storage" and data.items.odd.slot == nil,
		"неизвестное место → инвентарь"
	)
	check(
		data.items.rot.rot == 0 and data.items.rot.place == "slot",
		"кривой поворот → 0, экспонат на месте"
	)
	check(type(data.items.nomods.mods) == "table", "mods восстановлены")
	check(report.total == 6, "все 6 записей на месте")
end

do
	-- Неизвестный предмет и нечитаемая запись: остаются в профиле; неизвестный — с постамента в инвентарь.
	local data = v2Profile({ ghost = rec("NoSuchItem", "slot", 1), broken = "???", ok = rec(A, "slot", 2) })
	local report = Inventory.Normalize(data, SLOTS, Items)
	check(
		data.items.ghost ~= nil and data.items.ghost.place == "storage",
		"неизвестный предмет остался, ушёл в инвентарь"
	)
	check(data.items.broken == "???", "нечитаемая запись не тронута")
	check(
		#report.unknown == 2 and data.items.ok.slot == 2,
		"в отчёте 2 неизвестных, обычный экспонат на месте"
	)
	local again = deepCopy(data)
	check(
		not Inventory.Normalize(again, SLOTS, Items).changed,
		"повтор после исправлений ничего не меняет"
	)
end

do
	-- Пустой профиль, профиль без items, чужой профиль не меняется.
	local empty = v2Profile({})
	Inventory.Normalize(empty, SLOTS, Items)
	check(
		empty.schema == 3 and next(empty.items) == nil,
		"пустой профиль: схема 3, предметов нет"
	)
	local noItems = { schema = 2 }
	Inventory.Normalize(noItems, SLOTS, Items)
	check(type(noItems.items) == "table", "профиль без items: таблица создана")
	local mine = v2Profile({ a = rec(A, "slot", 1), b = rec(A, "slot", 1) })
	local other = v2Profile({ c = rec(B, "slot", 1) })
	local otherBefore = deepCopy(other)
	Inventory.Normalize(mine, SLOTS, Items)
	check(
		deepEqual(other, otherBefore),
		"миграция одного профиля не трогает другой"
	)
end

do
	-- D97: переименованный предмет (Config/ItemRenames) — новый id при загрузке; место, uid и поля прежние
	local Renames = { OldCrab = "Z3BonsaiCrab" } -- таблица игры пуста: прежних предметов нет (D113)
	local live = Env.Require("ReplicatedStorage.Shared.Config.ItemRenames")
	for old, new in live do
		check(Items[old] == nil and Items[new] ~= nil, "ItemRenames: " .. old .. " → " .. new)
	end
	local data = v2Profile({
		m = rec("OldCrab", "slot", 1, { boss = 2 }),
		x = rec("NoSuchItemAtAll", "slot", 2),
	})
	local report = Inventory.Normalize(data, SLOTS, Items, nil, Renames)
	check(
		data.items.m.id == "Z3BonsaiCrab"
			and data.items.m.place == "slot"
			and data.items.m.slot == 1
			and table.find(report.fixed, "m") ~= nil
			and table.find(report.unknown, "m") == nil,
		"краб со старым id: новый id, остался на постаменте 1"
	)
	check(
		data.items.x.id == "NoSuchItemAtAll"
			and data.items.x.place == "storage"
			and table.find(report.unknown, "x") ~= nil,
		"неизвестный предмет без переименования — как прежде: в инвентарь, запись цела"
	)
	local again = Inventory.Normalize(data, SLOTS, Items, nil, Renames)
	check(table.find(again.fixed, "m") == nil, "повторная загрузка краб не трогает")
	local plain = v2Profile({ m = rec("OldCrab", "storage") })
	Inventory.Normalize(plain, SLOTS, Items)
	check(plain.items.m.id == "OldCrab", "без таблицы переименований id не меняется")
end

do
	-- Большой инвентарь: 1000 экземпляров, 6 на постаментах — все сохраняются.
	local items = {}
	for i = 1, 1000 do
		items["big" .. i] =
			rec(ids[(i % #ids) + 1], if i <= SLOTS then "slot" else "storage", if i <= SLOTS then i else nil)
	end
	local data = v2Profile(items)
	local report = Inventory.Normalize(data, SLOTS, Items)
	local total, displayed = Inventory.Summary(data.items)
	check(
		total == 1000 and displayed == SLOTS and #report.moved == 0,
		"1000 экземпляров: все на месте, выставлено " .. SLOTS
	)
end

do
	-- Места крыши (D112): 21–24 есть на любом уровне музея; двое на одном — второй в инвентарь, соседние номера — нет.
	local items = {
		r1 = rec(ids[1], "slot", 21),
		r2 = rec(ids[2], "slot", 21),
		r4 = rec(ids[3], "slot", 24),
		r5 = rec(ids[4], "slot", 25),
		r0 = rec(ids[5], "slot", 20),
	}
	local data = v2Profile(items)
	Inventory.Normalize(data, SLOTS, Items, nil, nil, RoofSlots.Is)
	local n = data.items
	check(
		n.r1.slot == 21
			and n.r4.slot == 24
			and n.r2.place == "storage"
			and n.r5.place == "storage"
			and n.r0.place == "storage",
		"крыша: места 21–24 остаются, занятое, 25 и закрытое 20 — в инвентарь"
	)
end

do
	-- Зона, где поймано (D122): 1…12 остаётся — от неё доход; нечитаемая убирается, доход — по родной зоне вида.
	local items = {}
	for zone = 1, ZONES do
		items["z" .. zone] = rec(A, "storage", nil, { zone = zone, rarity = "Rare" })
	end
	for name, bad in { over = ZONES + 1, zero = 0, minus = -3, half = 2.5, nan = 0 / 0, big = math.huge, text = "IV" } do
		items[name] = rec(A, "storage", nil, { zone = bad, rarity = "Rare" })
	end
	items.none = rec(A, "storage", nil, { rarity = "Rare" })
	local data = v2Profile(items)
	local report = Inventory.Normalize(data, SLOTS, Items, nil, nil, nil, ZONES)
	local kept, grows, last = true, true, 0
	for zone = 1, ZONES do
		local record = data.items["z" .. zone]
		kept = kept and record.zone == zone
		grows = grows and incomeOf(record) == 3 * ThrowRules.ZoneIncome(zone) and incomeOf(record) > last
		last = incomeOf(record)
	end
	check(kept, "зоны 1…12 остаются в записи")
	check(
		grows,
		"доход Редкого — втрое больше Обычного той же зоны и растёт с зоной"
	)
	local gone, native = true, incomeOf({ id = A, rarity = "Rare", zone = ThrowRules.NativeZone(A) })
	for _, name in { "over", "zero", "minus", "half", "nan", "big", "text", "none" } do
		gone = gone and data.items[name].zone == nil and incomeOf(data.items[name]) == native
	end
	check(gone, "13, 0, −3, 2.5, NaN, «IV» убираются: доход — по родной зоне вида")
	check(
		#report.fixed == 7 and report.total == ZONES + 8,
		"исправлены 7 записей, ни одна не потеряна"
	)
	check(
		not Inventory.Normalize(data, SLOTS, Items, nil, nil, nil, ZONES).changed,
		"повторная загрузка зоны не трогает"
	)
end

print("Вылупление в записи (D130):")
do
	local NOW = 1.8e9
	local data = v2Profile({
		closed = rec(A, "storage", nil, { hatchAt = NOW + 580, ball = "Turbo" }),
		opened = rec(A, "storage", nil, { hatchAt = NOW - 3600, ball = "Boom" }),
		edge = rec(A, "storage", nil, { hatchAt = NOW + 86400, ball = "Mega" }),
		far = rec(A, "storage", nil, { hatchAt = NOW + 86401, ball = "Boom" }),
		nan = rec(A, "storage", nil, { hatchAt = 0 / 0, ball = "Boom" }),
		big = rec(A, "storage", nil, { hatchAt = math.huge, ball = "Boom" }),
		text = rec(A, "storage", nil, { hatchAt = "5", ball = "Boom" }),
		alone = rec(A, "storage", nil, { ball = "Boom" }),
		cube = rec(A, "storage", nil, { hatchAt = NOW + 60, ball = "Cube" }),
		empty = rec(A, "storage", nil, { hatchAt = NOW + 60 }),
		plain = rec(A, "storage", nil),
	})
	local report = Inventory.Normalize(data, SLOTS, Items, nil, nil, nil, ZONES, NOW)
	local items = data.items
	check(
		items.closed.hatchAt == NOW + 580 and items.closed.ball == "Turbo" and items.opened.hatchAt == NOW - 3600,
		"срок и Ловибум остаются в записи"
	)
	check(items.edge.hatchAt == NOW + 86400, "ровно сутки вперёд — ещё годится")
	local gone = true
	for _, name in { "far", "nan", "big", "text", "alone", "plain" } do
		gone = gone and items[name].hatchAt == nil and items[name].ball == nil
	end
	check(gone, "больше суток, NaN, бесконечность, строка, один Ловибум — убираются оба поля")
	check(items.cube.ball == "Boom" and items.empty.ball == "Boom", "незнакомый Ловибум — Бум")
	check(#report.fixed == 7, "исправлены 7 записей: " .. #report.fixed)
	check(
		not Inventory.Normalize(data, SLOTS, Items, nil, nil, nil, ZONES, NOW).changed,
		"повторная загрузка срок не трогает"
	)
	check(data.schema == Inventory.Schema, "схема профиля прежняя")
end

print("Когда можно менять экспонаты и красть (D46):")
do
	local cfg = GameConfig.Time
	local length = GameTime.CycleLength()
	local base = cfg.Epoch + length * 1000 -- какой-то круг далеко от начала
	local doomStart = base + (cfg.DoomEvery - 1) * (cfg.DayLength + cfg.NightLength) + cfg.DayLength
	local prepStart = doomStart - cfg.PreparationLength
	local doomEnd = doomStart + cfg.DoomNightLength
	local cases = {
		{ base + cfg.DeliveryGrace + 1, nil, nil, "день 1 после окна доставки" },
		{ base + 150, nil, nil, "день" },
		{ base + cfg.DayLength + 5, nil, nil, "обычная ночь" },
		{ prepStart - 0.01, nil, nil, "за миг до подготовки" },
		{ prepStart, "lock", nil, "начало подготовки" },
		{ doomStart - 0.01, "lock", nil, "конец подготовки" },
		{ doomStart, "lock", "Open", "начало Судной ночи" },
		{ doomEnd - 0.01, "lock", "Open", "конец Судной ночи" },
		{ doomEnd, "lock", "Delivery", "начало 10 с доставки" },
		{ doomEnd + cfg.DeliveryGrace - 0.01, "lock", "Delivery", "конец 10 с доставки" },
		{ doomEnd + cfg.DeliveryGrace, nil, nil, "после доставки" },
	}
	for _, case in cases do
		local t, lock, theft, name = case[1], case[2], case[3], case[4]
		local gotLock = GameTime.ExhibitLock(t)
		local gotTheft = GameTime.TheftPhase(t)
		check(
			(gotLock ~= nil) == (lock ~= nil) and gotTheft == theft,
			("%s: менять %s, кража %s"):format(
				name,
				if gotLock then "нельзя" else "можно",
				tostring(gotTheft)
			)
		)
	end
	check(
		cfg.DeliveryGrace == 10
			and cfg.PreparationLength == 120
			and cfg.DoomNightLength == 90
			and cfg.DayLength == 270
			and cfg.NightLength == 60,
		"числа D37: 120 / 90 / 10; день 270, ночь 60 (D126)"
	)
end

print(("Проверок: %d, не прошло: %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
print("Все проверки инвентаря прошли")
