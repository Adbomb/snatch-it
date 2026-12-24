--!nocheck
-- Проверка обучения новичка без Roblox Studio (D55, Shared/TutorialRules): миграция старых профилей v3 → v4 (экспонаты
-- на постаменте, только в инвентаре, только «передаётся», пусто с монетами и силой, пусто, уже v4 — и повтор),
-- продолжение с каждого шага, переходы только вперёд, запись в порядке, защита стартового uid (только поставленный в
-- обучении, не у мигрировавших, не переносится), «Магазин» и «Защита» во время обучения закрыты; цепочка загрузки
-- DataService (Inventory.Normalize не откатывает схему шаблона — 7, D122).
-- Запуск: lune run scripts/lune/check_tutorial.luau.

local process = require("@lune/process")

local Env = require("./env")

local Inventory = Env.Require("ReplicatedStorage.Shared.Inventory")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local ProfileTemplate = Env.Require("ReplicatedStorage.Shared.Config.ProfileTemplate")
local TutorialRules = Env.Require("ReplicatedStorage.Shared.TutorialRules")
local CatchRules = Env.Require("ReplicatedStorage.Shared.CatchRules")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if ok then
		passed += 1
	else
		failed += 1
	end
end

-- обучение пришло со схемой 4 (TutorialRules.Schema), шаблон профиля ушёл дальше (D122 — схема 7): миграция обучения
-- привязана к своей схеме, а не к номеру шаблона (иначе профили v4 «мигрировали» бы обучение заново)
local SCHEMA = TutorialRules.Schema
check(
	SCHEMA == 4 and ProfileTemplate.schema == 7,
	"обучение — схема 4, шаблон профиля — 7"
)
check(
	ProfileTemplate.tutorial.step == "Intro" and next(ProfileTemplate.throw.lovibums) == nil,
	"шаблон: обучение с начала, запас Ловибумов пуст"
)

-- Загрузка как в DataService: Reconcile (недостающие поля шаблона) → Normalize (v2 → v3) → Migrate (v3 → v4) →
-- проверка Ловибумов и записи обучения.
local function deepCopy(t)
	local out = {}
	for k, v in t do
		out[k] = if type(v) == "table" then deepCopy(v) else v
	end
	return out
end
local function reconcile(data, template)
	for k, v in template do
		if data[k] == nil then
			data[k] = if type(v) == "table" then deepCopy(v) else v
		elseif type(v) == "table" and type(data[k]) == "table" then
			reconcile(data[k], v)
		end
	end
end
local function load(data)
	reconcile(data, ProfileTemplate)
	Inventory.Normalize(data, 6, Items, 45)
	local migrated = TutorialRules.Migrate(data, SCHEMA)
	data.throw.lovibums = CatchRules.Normalize(data.throw.lovibums)
	TutorialRules.Normalize(data)
	return migrated
end

local function v3(items, extra)
	local data =
		{ schema = 3, coins = 0, museumLevel = 1, strength = 0, dumbbellLevel = 1, items = items or {}, stats = {} }
	for k, v in extra or {} do
		data[k] = v
	end
	return data
end

print("· миграция v3 → v4")
local onSlot = v3({ a = { id = "Z3BonsaiCrab", place = "slot", slot = 1, rot = 0 } })
check(load(onSlot) and onSlot.schema == 4, "экспонат на постаменте: мигрировал")
check(onSlot.tutorial.step == "Done" and onSlot.tutorial.migrated == true, "  обучение засчитано")
check(
	onSlot.tutorial.uid == nil and not TutorialRules.IsProtected(onSlot, "a"),
	"  без стартового существа и защиты"
)
local inStorage = v3({ b = { id = "Z3BonsaiCrab", place = "storage" } })
load(inStorage)
check(inStorage.tutorial.step == "Done", "только в инвентаре — засчитано")
local pendingOnly = v3({ c = { id = "Z3BonsaiCrab", place = "storage", pending = "t1", from = 5 } })
load(pendingOnly)
check(
	pendingOnly.tutorial.step == "Intro",
	"только «передаётся» — обучение один раз"
)
local rich = v3({}, { coins = 1e9, strength = 5e6 })
load(rich)
check(
	rich.tutorial.step == "Intro" and rich.coins == 1e9,
	"пусто с монетами и силой — обучение, монеты целы"
)
local empty = v3({})
load(empty)
check(empty.tutorial.step == "Intro" and empty.schema == 4, "пусто — обучение")
local v2 = { schema = 2, coins = 5, items = { d = { id = "Z3BonsaiCrab", place = "slot", slot = 1 } }, stats = {} }
load(v2)
check(v2.schema == 4 and v2.tutorial.step == "Done", "v2 → v3 → v4 за одну загрузку")

print("· повторная загрузка ничего не меняет")
local before = deepCopy(onSlot)
check(not load(onSlot), "миграция второй раз не идёт")
check(
	onSlot.tutorial.step == before.tutorial.step and onSlot.tutorial.migrated == true and onSlot.schema == 4,
	"  запись та же"
)
local done = v3({})
load(done)
done.tutorial = { step = "Done", itemId = "Z3BonsaiCrab", uid = "start", placed = true }
done.items.start = { id = "Z3BonsaiCrab", place = "slot", slot = 1 }
load(done)
check(
	done.schema == 4 and done.tutorial.step == "Done" and TutorialRules.IsProtected(done, "start"),
	"уже v4: награда одна, защита на месте"
)
local fresh = deepCopy(ProfileTemplate)
check(
	not load(fresh) and fresh.tutorial.step == "Intro",
	"новый профиль: миграции нет, обучение с начала"
)
check(
	Inventory.Normalize(fresh, 6, Items, 45) and fresh.schema == ProfileTemplate.schema,
	"Inventory.Normalize не откатывает схему нового профиля"
)
-- профиль v4 с начатым с нуля обучением и своим предметом: при новой схеме шаблона миграция обучения не повторяется
local v4intro = {
	schema = 4,
	items = { a = { id = "Z3BonsaiCrab", place = "storage" } },
	tutorial = { step = "Intro" },
	stats = {},
}
check(
	not load(v4intro) and v4intro.tutorial.step == "Intro" and v4intro.schema == 4,
	"профиль v4 миграцию обучения второй раз не проходит (схема шаблона новее)"
)

print("· старый сервер сохранил профиль v4 со схемой 3")
local rolled = {
	schema = 3,
	items = { start = { id = "Z3BonsaiCrab", place = "slot", slot = 1 } },
	tutorial = { step = "Done", itemId = "Z3BonsaiCrab", uid = "start", placed = true },
	throw = { lovibums = { Turbo = 4 } },
	stats = {},
}
load(rolled)
check(
	rolled.schema == 4 and rolled.tutorial.uid == "start" and rolled.tutorial.migrated == nil,
	"пройденное обучение не тронуто"
)
check(
	TutorialRules.IsProtected(rolled, "start") and rolled.throw.lovibums.Turbo == 4,
	"защита и Ловибумы на месте"
)
local carrying =
	{ schema = 3, items = {}, tutorial = { step = "Carry", itemId = "Z3BonsaiCrab", uid = "u7" }, stats = {} }
load(carrying)
check(
	carrying.tutorial.step == "Carry" and carrying.tutorial.uid == "u7",
	"начатое обучение (в руках) не сбрасывается"
)

print("· изменение записи обучения (SetTutorial)")
local rec = { tutorial = { step = "Catch", itemId = "Z3BonsaiCrab", uid = "u1" }, items = {} }
local t = TutorialRules.Normalize(rec)
check(not TutorialRules.Apply(t, rec.items, { uid = "u2" }), "uid второй раз не меняется")
check(
	not TutorialRules.Apply(t, rec.items, { itemId = "Z4MushroomToad" }),
	"itemId второй раз не меняется"
)
check(TutorialRules.Apply(t, rec.items, { uid = "u1" }), "тот же uid — можно")
check(not TutorialRules.Apply(t, rec.items, { step = "Done" }), "через шаги — нельзя")
check(not TutorialRules.Apply(t, rec.items, { step = "Nope" }), "несуществующий шаг — нельзя")
check(
	not TutorialRules.Apply(t, rec.items, { placed = true }),
	"placed без записи предмета — нельзя"
)
check(TutorialRules.Apply(t, rec.items, { step = "Battle" }) and t.step == "Battle", "вперёд на шаг")
rec.items.u1 = { id = "Z3BonsaiCrab", place = "slot", slot = 2 }
check(
	TutorialRules.Apply(t, rec.items, { placed = true }) and t.placed == true,
	"placed при записи предмета"
)
local bad = { tutorial = { step = "Ghost", itemId = "Z3BonsaiCrab", uid = "u9" }, items = {} }
TutorialRules.Normalize(bad)
check(
	bad.tutorial.uid == "u9" and bad.tutorial.itemId == "Z3BonsaiCrab" and bad.tutorial.step == "Catch",
	"испорченный шаг: существо и uid целы"
)
local twice = {
	tutorial = { step = "Carry", itemId = "Z3BonsaiCrab", uid = "u3" },
	items = { u3 = { id = "Z3BonsaiCrab", place = "slot", slot = 1 } },
}
TutorialRules.Normalize(twice)
check(
	twice.tutorial.step == "Income" and twice.tutorial.placed == true,
	"предмет уже записан — в руки второй раз не выдаётся"
)

print("· продолжение после входа")
for _, step in TutorialRules.Steps do
	local resume = TutorialRules.ResumeStep(step)
	check(TutorialRules.IsStep(resume), step .. " → " .. resume)
end
check(
	TutorialRules.ResumeStep("Battle") == "Catch",
	"бой прерван выходом — снова поимка (ничего не выдано)"
)
check(TutorialRules.ResumeStep("Carry") == "Carry", "в руках — снова в руках")
check(TutorialRules.ResumeStep("Income") == "Income", "поставлено — ждём доход")
check(TutorialRules.ResumeStep("???") == "Intro", "мусор — с начала")

print("· переходы")
check(
	TutorialRules.CanAdvance("Intro", "Catch") and TutorialRules.CanAdvance("Catch", "Battle"),
	"вперёд по одному"
)
check(TutorialRules.CanAdvance("Battle", "Catch"), "бой прерван — к поимке")
check(
	not TutorialRules.CanAdvance("Intro", "Carry") and not TutorialRules.CanAdvance("Carry", "Done"),
	"через шаг нельзя"
)
check(not TutorialRules.CanAdvance("Done", "Intro"), "назад после Done нельзя")

print("· запись обучения в порядке")
local broken = { tutorial = { step = "Nope", itemId = 5, uid = {} }, items = {} }
TutorialRules.Normalize(broken)
check(broken.tutorial.step == "Intro" and broken.tutorial.itemId == nil, "испорченная — с начала")
local lost = { tutorial = { step = "Income", itemId = "Z3BonsaiCrab", uid = "u1", placed = true }, items = {} }
TutorialRules.Normalize(lost)
check(
	lost.tutorial.step == "Carry" and lost.tutorial.uid == "u1",
	"Income без предмета — снова Carry тем же uid"
)
local ok = {
	tutorial = { step = "Income", itemId = "Z3BonsaiCrab", uid = "u1", placed = true },
	items = { u1 = { id = "Z3BonsaiCrab" } },
}
TutorialRules.Normalize(ok)
check(ok.tutorial.step == "Income", "Income с предметом — как было")

print("· защита стартового существа")
local data = { tutorial = { step = "Done", itemId = "Z3BonsaiCrab", uid = "start", placed = true }, items = {} }
check(TutorialRules.IsProtected(data, "start"), "стартовый uid защищён")
check(
	not TutorialRules.IsProtected(data, "other"),
	"другой предмет — нет (даже последний в музее)"
)
data.tutorial.placed = nil
check(
	not TutorialRules.IsProtected(data, "start"),
	"не поставлен в обучении — нет защиты"
)
check(
	not TutorialRules.IsProtected({ tutorial = { step = "Done", uid = "x", placed = true, migrated = true } }, "x"),
	"мигрировавший — нет защиты"
)
check(
	not TutorialRules.IsProtected(nil, "x") and not TutorialRules.IsProtected({}, "x"),
	"без записи — нет"
)

print("· «Магазин» и «Защита»")
check(
	not TutorialRules.ShopAllowed({ tutorial = { step = "Catch" } }),
	"во время обучения закрыты"
)
check(TutorialRules.ShopAllowed({ tutorial = { step = "Done" } }), "после — открыты")
check(
	TutorialRules.IsActive({}) and TutorialRules.IsActive(nil),
	"без записи — обучение идёт (сервер подставит)"
)

print("· D103: обучение выключено — засчитано (Skip)")
local fresh = { tutorial = TutorialRules.Default(), items = {} }
check(TutorialRules.Skip(fresh) and fresh.tutorial.step == "Done", "новый профиль: Intro → Done")
check(
	fresh.tutorial.migrated == true and TutorialRules.ShopAllowed(fresh),
	"  без существа, магазин открыт"
)
check(not TutorialRules.Skip(fresh), "  второй раз ничего не меняет")
local placedOne = { tutorial = { step = "Income", itemId = "x", uid = "start", placed = true }, items = { start = {} } }
check(TutorialRules.Skip(placedOne) and placedOne.tutorial.step == "Done", "застрявший на Income: Done")
check(
	TutorialRules.IsProtected(placedOne, "start"),
	"  поставленное существо осталось под защитой"
)
local carrying = { tutorial = { step = "Carry", itemId = "x", uid = "lost" }, items = {} }
check(
	TutorialRules.Skip(carrying) and carrying.tutorial.migrated == true,
	"застрявший на Carry: Done без защиты"
)
check(
	not TutorialRules.IsProtected(carrying, "lost"),
	"  несохранённое существо не защищено"
)
local noRecord = {}
check(
	TutorialRules.Skip(noRecord) and noRecord.tutorial.step == "Done",
	"без записи — тоже засчитано"
)

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
