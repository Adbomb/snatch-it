--!nocheck
-- Проверка магазина за Robux (D143) без Roblox Studio: 20 товаров и цены; что виден каждый (номер 0, Store.Live = false);
-- множители силы и денег; порядок ×2–×16; выходные; пачки и чеки (дважды, поздний, 100 последних номеров); запас и пределы;
-- монеты по зонам; «One by one»; причины отказа; шансы Odds = 100 % и числа владельца; ловушки и настройки вида; тексты.
-- Запуск из корня репозитория: lune run scripts/lune/check_store.luau.

local fs = require("@lune/fs")
local process = require("@lune/process")
local task = require("@lune/task")

local Env = require("./env")

local Store = Env.Require("ReplicatedStorage.Shared.Config.Store")
local Images = Env.Require("ReplicatedStorage.Shared.Config.StoreImages")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Template = Env.Require("ReplicatedStorage.Shared.Config.ProfileTemplate")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local CatchRules = Env.Require("ReplicatedStorage.Shared.CatchRules")
local DefenseRules = Env.Require("ReplicatedStorage.Shared.DefenseRules")
local StoreRules = Env.Require("ReplicatedStorage.Shared.StoreRules")
local StoreOdds = Env.Require("ReplicatedStorage.Shared.StoreOdds")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		print("  ОШИБКА " .. message)
		failed += 1
	end
end
local function near(a: number, b: number, eps: number): boolean
	return math.abs(a - b) <= eps
end

local Products = Store.Products

print("· товары и цены")
do
	-- таблица владельца (промпт D143): ключ → вид, Robux
	local PLAN = {
		Strength2 = { "Pass", 8 },
		Strength4 = { "Pass", 24 },
		Strength8 = { "Pass", 99 },
		Strength16 = { "Pass", 499 },
		Money2 = { "Pass", 349 },
		FastHatch = { "Pass", 149 },
		VIP = { "Pass", 199 },
		Omega = { "Product", 99 },
		Crate = { "Product", 79 },
		Bubble = { "Product", 59 },
		Disco = { "Product", 59 },
		Handful = { "Product", 49 },
		Bag = { "Product", 129 },
		Chest = { "Product", 299 },
		Boost = { "Product", 59 },
		Starter = { "Product", 99 },
		Party = { "Product", 149 },
		Weekend1 = { "Product", 299 },
		Weekend2 = { "Product", 149 },
		Weekend3 = { "Product", 299 },
	}
	local passes, products = 0, 0
	for key, plan in PLAN do
		local product = Products[key]
		check(product ~= nil and product.kind == plan[1] and product.robux == plan[2], key .. ": вид и цена")
		if plan[1] == "Pass" then
			passes += 1
		else
			products += 1
		end
	end
	local ids = {}
	for key, product in Products do
		check(PLAN[key] ~= nil, key .. ": товар не из таблицы")
		check(
			type(product.id) == "number" and product.id >= 0 and product.id % 1 == 0,
			key .. ": номер — целое"
		)
		if product.id ~= 0 then
			check(ids[product.id] == nil, key .. ": номер повторяется")
			ids[product.id] = key
		end
		for _, part in product.parts or {} do
			check(Products[part] ~= nil and Products[part].kind == "Product", key .. ": часть " .. part)
		end
	end
	check(passes == 7 and products == 13, "7 пропусков и 13 обычных товаров")
	check(#Store.Passes == 7, "список пропусков — 7")
	check(Store.Live == false, "Store.Live = false: включает владелец")
end

print("· что видно")
do
	StoreRules.Force = false
	check(not StoreRules.On() and not StoreRules.Visible("Omega"), "Live = false в игре: магазина нет")
	check(StoreRules.CheckBuy("Omega", {}) ~= nil, "Live = false: купить нельзя")
	StoreRules.Force = true
	check(StoreRules.On() and not StoreRules.Visible("Omega"), "номер 0 в игре: товара нет")
	Products.Omega.id = 11
	Products.VIP.id = 12
	check(StoreRules.Visible("Omega"), "товар с номером виден")
	check(not StoreRules.Visible("Nope") and not StoreRules.Visible(nil), "незнакомый ключ — нет")
	check(
		StoreRules.KeyOf(11) == "Omega" and StoreRules.KeyOf(0) == nil and StoreRules.KeyOf(99) == nil,
		"ключ по номеру"
	)
	check(StoreRules.KeyOf(12) == nil, "номер пропуска — не чек")
	Products.Omega.id, Products.VIP.id = 0, 0
end

-- дальше у всех товаров есть номера — как после создания на сайте
do
	local n = 100
	for _, product in Products do
		n += 1
		product.id = n
	end
end

local function data(): any
	return {
		coins = 0,
		strength = 0,
		throw = { lovibums = {} },
		store = table.clone(Template.store),
	}
end
local function fresh(): any
	local d = data()
	d.store.receipts, d.store.traps = {}, {}
	return d
end
local FRIDAY = Store.Weekend.From + 2900 * Store.Weekend.Every -- какая-то пятница 16:00 UTC
local function buyer(d: any, passes: any?, more: any?): any
	local out = {
		passes = passes or {},
		store = StoreRules.Normalize(d),
		lovibums = d.throw.lovibums,
		learning = false,
		checked = true,
		random = true,
		now = FRIDAY,
	}
	for key, value in more or {} do
		out[key] = value
	end
	return out
end

print("· множители")
do
	check(StoreRules.Strength({}) == 1, "без пропусков ×1")
	check(
		StoreRules.Strength({ Strength2 = true, Strength8 = true }) == 8,
		"действует самый большой, не ×16"
	)
	check(StoreRules.Strength({ Strength16 = true, Strength2 = true, Strength4 = true }) == 16, "×16")
	check(StoreRules.Money(false, false, false) == 1, "деньги ×1")
	check(
		StoreRules.Money(true, false, false) == 2 and StoreRules.Money(false, true, true) == 3,
		"деньги складываются"
	)
	check(StoreRules.Money(true, true, true) == 4, "вместе ×4, больше не бывает")
	-- порядок ступеней
	check(StoreRules.NextStrength({}) == "Strength2", "первая ступень — ×2")
	local passes = {}
	for i, key in Store.Strength do
		for j, other in Store.Strength do
			local reason = StoreRules.CheckBuy(other, buyer(fresh(), passes))
			check((reason == nil) == (i == j), ("есть %d ступеней: %s"):format(i - 1, other))
		end
		passes[key] = true
	end
	check(StoreRules.NextStrength(passes) == nil, "×16 куплен — дальше нет")
	check(StoreRules.CheckBuy("Strength8", buyer(fresh(), {})) ~= nil, "×8 без ×4 — отказ")
	check(
		StoreRules.NextStrength({ Strength8 = true }) == "Strength16",
		"×8 подарили без ×4 — дальше ×16"
	)
	check(
		StoreRules.CheckBuy("Strength4", buyer(fresh(), { Strength8 = true })) ~= nil,
		"×4 после ×8 — отказ"
	)
end

print("· выходные")
do
	local H = 3600
	local w = StoreRules.Weekend(FRIDAY)
	check(
		os.date("!%A %H:%M", FRIDAY) == "Friday 16:00",
		"начало — пятница 16:00 UTC: " .. os.date("!%A %H:%M", FRIDAY)
	)
	check(w.active and w.ends == FRIDAY + 72 * H, "идут 72 часа")
	check(os.date("!%A %H:%M", w.ends) == "Monday 16:00", "конец — понедельник 16:00 UTC")
	check(not StoreRules.Weekend(FRIDAY - 1).active, "за секунду до — нет")
	check(StoreRules.Weekend(FRIDAY + 72 * H - 1).active, "последняя секунда — да")
	local after = StoreRules.Weekend(FRIDAY + 72 * H)
	check(
		not after.active and after.ends == FRIDAY + 7 * 24 * H,
		"кончились: следующий — в пятницу"
	)
	check(
		after.key == StoreRules.Weekend(FRIDAY + 7 * 24 * H).key,
		"в будни назван набор следующих выходных"
	)
	local seen = {}
	for i = 0, 5 do
		seen[i] = StoreRules.Weekend(FRIDAY + i * 7 * 24 * H).key
	end
	check(
		seen[0] ~= seen[1] and seen[1] ~= seen[2] and seen[0] ~= seen[2],
		"три набора подряд разные"
	)
	check(seen[0] == seen[3] and seen[1] == seen[4] and seen[2] == seen[5], "по кругу")
	for key in { Weekend1 = 1, Weekend2 = 1, Weekend3 = 1 } do
		local allowed = StoreRules.CheckBuy(key, buyer(fresh())) == nil
		check(
			allowed == (key == w.key),
			key .. ": продаётся только набор этих выходных"
		)
		check(
			StoreRules.CheckBuy(key, buyer(fresh(), {}, { now = FRIDAY - 1 })) ~= nil,
			key .. ": в будни не продаётся"
		)
	end
end

print("· монеты")
do
	local PLAN = { 20, 50, 200, 500, 1300, 3000, 6500, 12000, 23000, 48000, 80000, 150000 }
	for zone, perSecond in PLAN do
		check(StoreRules.Coins(10, zone) == perSecond * 600, "Handful, зона " .. zone)
		check(StoreRules.Coins(30, zone) == perSecond * 1800, "Bag, зона " .. zone)
		check(StoreRules.Coins(90, zone) == perSecond * 5400, "Chest, зона " .. zone)
	end
	check(
		StoreRules.Coins(10, 0) == 12000 and StoreRules.Coins(10, 99) == 150000 * 600,
		"за краем — крайняя зона"
	)
	check(#PLAN == ThrowRules.Zones, "по числу на каждую зону карты")
end

print("· выдача и чеки")
do
	local d = fresh()
	local got = StoreRules.Grant(d, "Omega", "r1", 1)
	check(d.throw.lovibums.Omega == 3 and got[1].what == "Omega" and got[1].n == 3, "Omega ×3")
	check(StoreRules.HasReceipt(d, "r1"), "номер чека записан")
	check(
		StoreRules.Grant(d, "Omega", "r1", 1) == nil and d.throw.lovibums.Omega == 3,
		"тот же чек — второй раз ничего"
	)
	d.throw.lovibums.Turbo = 9
	StoreRules.Grant(d, "Crate", "r2", 1)
	check(d.throw.lovibums.Turbo == 19 and d.throw.lovibums.Mega == 10, "Big Crate — сверх 9")
	CatchRules.Normalize(d.throw.lovibums)
	check(
		d.throw.lovibums.Turbo == 19 and d.throw.lovibums.Omega == 3,
		"загрузка профиля купленное не обрезает"
	)
	StoreRules.Grant(d, "Starter", "r3", 4)
	check(d.coins == 500 * 1800, "Starter: Bag зоны 4")
	check(
		d.store.traps.Bubble == 5 and d.store.boost == 1800 and d.store.starter,
		"Starter: ловушки, усиление, один раз"
	)
	check(StoreRules.CheckBuy("Starter", buyer(d)) ~= nil, "второй Starter не продаётся")
	StoreRules.Grant(d, "Starter", "r4", 4)
	check(
		d.store.traps.Bubble == 10 and d.store.boost == 3600,
		"второй Starter поздним чеком — выдан"
	)
	StoreRules.Grant(d, "Weekend2", "r5", 1)
	check(d.store.traps.Bubble == 15 and d.store.traps.Disco == 5, "Weekend 2: по 5 каждой ловушки")
	local party = StoreRules.Grant(d, "Weekend3", "r6", 1)
	local seconds = 0
	for _, one in party do
		if one.what == "Party" then
			seconds += one.n
		end
	end
	check(seconds == 1800, "Weekend 3: два праздника по 15 минут")
	d.throw.lovibums.Omega = 99
	check(
		StoreRules.CheckBuy("Omega", buyer(d)) == StoreRules.NoRoom,
		"запас полон — не продаётся"
	)
	StoreRules.Grant(d, "Omega", "r7", 1)
	check(d.throw.lovibums.Omega == 102, "запас полон, чек пришёл — выдан")
	for i = 1, 150 do
		StoreRules.Grant(d, "Boost", "n" .. i, 1)
	end
	check(
		#d.store.receipts == 100 and d.store.receipts[100] == "n150",
		"помнит 100 последних чеков"
	)
	-- выдано не меньше показанного: сила растёт — зона не меньше
	for zone = 1, 11 do
		check(
			StoreRules.Gives("Bag", zone + 1)[1].n >= StoreRules.Gives("Bag", zone)[1].n,
			"выдача не меньше, зона " .. zone
		)
	end
end

print("· запись профиля")
do
	local d = { coins = 0, throw = { lovibums = {} } }
	StoreRules.Normalize(d)
	check(
		type(d.store.receipts) == "table" and d.store.boost == 0 and d.store.starter == false,
		"старое сохранение цело"
	)
	d.store =
		{ receipts = 5, starter = "да", boost = 0 / 0, party = -5, traps = { Bubble = 2.7, Disco = -1 }, seen = {} }
	StoreRules.Normalize(d)
	check(d.store.boost == 0 and d.store.party == 0 and d.store.starter == false, "мусор — в ноль")
	check(d.store.traps.Bubble == 2 and d.store.traps.Disco == nil, "запас — целые")
	d.store.boost, d.store.party = 100, 600
	StoreRules.Load(d)
	check(
		d.store.boost == 700 and d.store.party == 0,
		"недоигранный праздник — личным усилением"
	)
end

print("· отказы")
do
	local d = fresh()
	check(
		StoreRules.CheckBuy("Omega", buyer(d, {}, { random = false })) == StoreRules.Restricted,
		"регион: Omega"
	)
	check(
		StoreRules.CheckBuy("Crate", buyer(d, {}, { random = false })) == StoreRules.Restricted,
		"регион: Big Crate"
	)
	for key in Products do
		if key ~= "Omega" and key ~= "Crate" then
			local reason = StoreRules.CheckBuy(key, buyer(d, {}, { random = false }))
			check(reason ~= StoreRules.Restricted, "регион не мешает: " .. key)
		end
		check(StoreRules.CheckBuy(key, buyer(d, {}, { learning = true })) ~= nil, "обучение: " .. key)
	end
	d.store.boost = Store.BoostLimit
	check(StoreRules.CheckBuy("Boost", buyer(d)) == nil, "ровно 8 часов — ещё продаётся")
	d.store.boost = Store.BoostLimit + 1
	check(StoreRules.CheckBuy("Boost", buyer(d)) ~= nil, "больше 8 часов — нет")
	check(StoreRules.CheckBuy("VIP", buyer(d, { VIP = true })) ~= nil, "пропуск уже есть")
	check(
		StoreRules.CheckBuy("Strength2", buyer(d, {}, { checked = false })) == StoreRules.Checking,
		"Roblox ещё не ответил про пропуска — не продаём"
	)
	d.store.traps.Bubble = 94
	check(StoreRules.CheckBuy("Bubble", buyer(d)) == nil, "94 + 5 = 99 — можно")
	d.store.traps.Bubble = 95
	check(StoreRules.CheckBuy("Bubble", buyer(d)) == StoreRules.NoRoom, "95 + 5 — нет места")
	check(
		StoreRules.CheckBuy("Starter", buyer(d)) == StoreRules.NoRoom,
		"набор с ловушками — тоже нет места"
	)
end

print("· «One by one»")
do
	local function price(key: string): number?
		return Products[key].robux
	end
	for key, plan in { Starter = 247, Weekend1 = 428, Weekend2 = 247, Weekend3 = 427 } do
		check(StoreRules.OneByOne(key, price) == plan, ("%s — %d"):format(key, plan))
	end
	check(StoreRules.OneByOne("Starter", function(key)
		return if key == "Boost" then nil else 1
	end) == nil, "одна цена не пришла — строки нет")
end

print("· шансы (Odds)")
do
	check(
		ThrowRules.Rolls("Omega") == 5 and GameConfig.Throw.Kinds.Omega.Metres == 50,
		"Omega: 5 розыгрышей, +50 м"
	)
	-- владелец: Omega в середине зоны, %, Обычный … Легендарный
	local PLAN = {
		{ 11.2, 57.4, 29.7, 1.68 },
		{ 9.6, 55.9, 32.5, 2.01 },
		{ 8.3, 54.3, 35.0, 2.34 },
		{ 6.4, 48.6, 35.5, 9.38 },
	}
	for stage, plan in PLAN do
		local odds = StoreOdds.Of("Omega", { zone = stage, depth = 0.5, extra = 0, moon = false, meter = 0 })
		for i, want in plan do
			local eps = if i == 4 then 0.0051 else 0.051
			check(
				near(odds.rarities[i] * 100, want, eps),
				("Omega, ступень %d, %s: %.3f, у владельца %.2f"):format(
					stage,
					Rarities.Order[i],
					odds.rarities[i] * 100,
					want
				)
			)
		end
	end
	local shots = 0
	for _, kind in StoreOdds.Kinds do
		for zone = 1, ThrowRules.Zones do
			for _, depth in { 0, 0.5, 1 } do
				for _, moon in { false, true } do
					for _, extra in if zone == ThrowRules.Zones then { 0, 100, 200 } else { 0 } do
						local odds =
							StoreOdds.Of(kind, { zone = zone, depth = depth, extra = extra, moon = moon, meter = 0.4 })
						local all, rare = 0, 0
						for _, item in odds.items do
							for _, chance in item.chances do
								all += chance
							end
							check(type(item.name) == "string", "имя монстра")
						end
						for _, chance in odds.rarities do
							rare += chance
						end
						check(
							near(all, 1, 1e-9) and near(rare, 1, 1e-9),
							("%s, зона %d: сумма 100 %%"):format(kind, zone)
						)
						check(odds.boss > 0 and odds.boss <= 1, "шанс босса")
						shots += 1
					end
				end
			end
		end
	end
	check(shots == 3 * (12 * 6 + 2 * 6), "все условия перебраны: " .. shots)
	-- те же вероятности, что у розыгрыша сервера: 200 000 выстрелов Omega в зоне 4
	local zone, luck = 4, ThrowRules.Luck(0.5, 4, 0, false)
	math.randomseed(7)
	local hits, tries = {}, 200000
	for _ = 1, tries do
		local best = "Common"
		for _ = 1, ThrowRules.Rolls("Omega") do
			best = ThrowRules.Better(best, ThrowRules.RollCreature(1, luck, 4, math.random()))
		end
		local id = ThrowRules.RollItem(zone, math.random())
		hits[id .. best] = (hits[id .. best] or 0) + 1
	end
	for _, item in StoreOdds.Of("Omega", { zone = zone, depth = 0.5, extra = 0, moon = false, meter = 0 }).items do
		for i, chance in item.chances do
			local seen = (hits[item.id .. Rarities.Order[i]] or 0) / tries
			check(
				near(seen, chance, 0.005),
				("%s %s: розыгрыш %.4f, в окне %.4f"):format(item.id, Rarities.Order[i], seen, chance)
			)
		end
	end
	-- счётчик босса
	local step = ThrowRules.BossChance(4)
	local function boss(meter: number): number
		return StoreOdds.Of("Turbo", { zone = 4, depth = 0, extra = 0, moon = false, meter = meter }).boss
	end
	check(near(boss(0), step, 1e-12), "босс без счётчика — шанс зоны")
	check(boss(1 - step) == 1 and boss(1) == 1, "счётчик набрался — 100 %")
	-- проценты: два знака, мельче 0,01 % — столько, чтобы не вышел ноль, «100%» — только у точной сотни
	for _, case in
		{
			{ 0.35512345, "35.51%" },
			{ 0.004, "0.40%" },
			{ 0.0001, "0.01%" },
			{ 0.000043, "0.004%" },
			{ 0.0000000061, "0.0000006%" },
			{ 0.999999, "99.99%" },
			{ 0, "0%" },
			{ 1, "100%" },
		}
	do
		local text = StoreOdds.Percent(case[1])
		check(text == case[2], ("%s, а не %s"):format(text, case[2]))
	end
	local fell, missed = StoreOdds.Pair(0.000043)
	check(fell == "0.004%" and missed == "99.996%", "босс и без босса: " .. fell .. " " .. missed)

	-- таблица на экране: каждая сумма сходится точно, каждое число — рядом с настоящим
	local function table100(odds: any, name: string)
		local rows = StoreOdds.Table(odds)
		local digits = #(rows[1][1]:match("%.(%d+)%%") or "")
		local one = 10 ^ digits
		local function units(text: string): number
			local value = tonumber(text:sub(1, -2)) :: number * one
			check(near(value, math.round(value), 1e-6), name .. ": лишние знаки " .. text)
			return math.round(value)
		end
		local last = rows[#rows]
		local columns = table.create(#last, 0)
		for i, item in odds.items do
			local sum = 0
			for r, chance in item.chances do
				local shown = units(rows[i][r])
				sum += shown
				columns[r] += shown
				check(
					math.abs(shown - chance * 100 * one) < 1,
					("%s: %s, а точно %.6f"):format(name, rows[i][r], chance * 100)
				)
				check(shown > 0 or chance == 0, name .. ": ноль вместо шанса")
			end
			check(sum == units(rows[i][#last]), ("%s: строка %d не сходится"):format(name, i))
			columns[#last] += sum
		end
		for r, sum in columns do
			check(sum == units(last[r]), ("%s: столбец %d не сходится"):format(name, r))
		end
		check(columns[#last] == 100 * one and last[#last] == "100%", name .. ": в сумме не 100 %")
		return digits
	end
	for _, kind in StoreOdds.Kinds do
		for zone = 1, ThrowRules.Zones do
			for _, depth in { 0, 0.5, 1 } do
				for _, moon in { false, true } do
					for _, extra in if zone == ThrowRules.Zones then { 0, 100, 200 } else { 0 } do
						local shot = { zone = zone, depth = depth, extra = extra, moon = moon, meter = 0 }
						local name = ("%s, зона %d, %.1f, +%d%s"):format(
							kind,
							zone,
							depth,
							extra,
							if moon then ", луна" else ""
						)
						local digits = table100(StoreOdds.Of(kind, shot), name)
						check(digits == 2, name .. ": знаков " .. digits)
					end
				end
			end
		end
	end
	-- случайные таблицы: разные веса монстров и шансы мельче 0,01 %
	math.randomseed(143)
	for n = 1, 300 do
		local rarities, items = {}, {}
		local all, weights = 0, 0
		for r = 1, 4 do
			rarities[r] = math.random() ^ (if n % 3 == 0 then 12 else 3) + 1e-5
			all += rarities[r]
		end
		local count = math.random(1, 15)
		for i = 1, count do
			items[i] = { chances = {}, total = math.random(1, 9) }
			weights += items[i].total
		end
		for r in rarities do
			rarities[r] /= all
		end
		for _, item in items do
			item.total /= weights
			for r, chance in rarities do
				item.chances[r] = chance * item.total
			end
		end
		table100({ items = items, rarities = rarities }, "случайная " .. n)
	end
end

print("· Ловибумы и ловушки")
do
	check(CatchRules.CheckBuy(3, "Omega", 0, 1e9, {}) == nil, "Omega за монеты не продаётся")
	check(
		CatchRules.CheckBuy(3, "Turbo", CatchRules.Price(3, "Turbo"), 1e9, { Turbo = 6 }) ~= nil,
		"Turbo 6 — ещё набор"
	)
	check(
		CatchRules.CheckBuy(3, "Turbo", CatchRules.Price(3, "Turbo"), 1e9, { Turbo = 13 }) == nil,
		"13 — за монеты нельзя"
	)
	check(
		not CatchRules.Shown({}, "Omega") and CatchRules.Shown({ Omega = 1 }, "Omega"),
		"Omega видна, пока есть"
	)
	check(CatchRules.Shown({}, "Turbo") and CatchRules.Shown({}, "Boom"), "Turbo и Boom видны всегда")
	for _, kind in DefenseRules.Paid do
		check(DefenseRules.IsPaid(kind) and DefenseRules.Names[kind] ~= nil, kind .. ": имя")
		check(
			GameConfig.Defense[kind].Radius == GameConfig.Defense.Snare.Radius,
			kind .. ": радиус капкана"
		)
		check(GameConfig.Defense[kind].Seconds == 5, kind .. ": 5 секунд")
	end
	local period = Env.Require("ReplicatedStorage.Shared.Config.UITokens").Defense.Disco.Period
	check(1 / period <= 3, "диско — не больше 3 смен в секунду")
end

print("· картинки и тексты")
do
	local n = 0
	for key, id in Images do
		n += 1
		check(type(id) == "number" and id >= 0, "номер картинки " .. key)
		check(fs.isFile("assets/store/" .. key .. ".png"), "файл assets/store/" .. key .. ".png")
	end
	check(n == 36, "26 значков и 10 фонов: " .. n)
	-- английские строки окна есть в таблице перевода
	local csv = fs.readFile("src/localization/Game.csv")
	for _, file in { "UI/StoreCards", "UI/StoreOddsPage", "UI/StoreKit", "Controllers/StoreController" } do
		local source = fs.readFile("src/client/" .. file .. ".luau")
		source = source:gsub("%-%-[^\n]*", "")
		for text in source:gmatch('"([A-Z×+0-9][%w×+&!,.\'%-:;%% ]*)"') do
			if
				(text:find("%l%l") or text:find("%u%u%u"))
				and (text:find(" ") or text:find("!"))
				and not csv:find("," .. text .. ",", 1, true)
				and not csv:find(',"' .. text .. '",', 1, true)
			then
				check(false, ("нет перевода: %s: «%s»"):format(file, text))
			end
		end
	end
	for _, product in Products do
		check(
			csv:find("," .. product.name .. ",", 1, true) ~= nil,
			"нет перевода имени " .. product.name
		)
	end
end

-- Приёмник чеков (Util/ReceiptGate): стоит с первой строки Main; чек, пришедший до магазина, не закрывается
print("· ранний чек")
do
	local market, here = {}, true
	Env.services.MarketplaceService = market
	Env.services.Players = {
		GetPlayerByUserId = function()
			return if here then {} else nil
		end,
	}
	local Gate = Env.Require("ServerScriptService.Server.Util.ReceiptGate")
	local answer = nil
	local function ask()
		answer = nil
		task.spawn(function()
			answer = (market :: any).ProcessReceipt({ PlayerId = 1 })
		end)
	end
	ask()
	task.wait(0.6)
	check(answer == nil, "магазин не готов — чек ждёт")
	here = false
	task.wait(0.6)
	check(
		tostring(answer):find("NotProcessedYet", 1, true) ~= nil,
		"игрок ушёл — «ещё не обработано»"
	)
	here = true
	ask()
	Gate.Open(function(info)
		return "готово " .. info.PlayerId
	end)
	task.wait(0.6)
	check(answer == "готово 1", "магазин готов — чек выдан им")
	local main = fs.readFile("src/server/Main.server.luau")
	local gate, first = main:find("require(", 1, true), main:find("Util.ReceiptGate)", 1, true)
	check(gate ~= nil and first ~= nil and first - gate < 80, "приёмник — первый require в Main")
end

print(("ИТОГ: пройдено %d, ошибок %d"):format(passed, failed))
process.exit(if failed == 0 then 0 else 1)
