--!nocheck
-- Проверка магазина Ловибумов (D121, D122) и поимки старого цикла (D55) без Roblox Studio: таблица шансов (100 000
-- бросков на клетку, ±0.5 %); цена набора по зоне силы, бесплатный Бум, отказы покупки («Price changed», монеты, запас
-- 9, мусор) — при отказе монеты и Ловибумы целы; строка серой кнопки у пушки (D127, UI/ThrowPanel.None);
-- запас в профиле (Normalize); автомат мини-игры (броски, промах, побег,
-- поимка, конец, учебная), личная пауза только у этого игрока и босса, круг и попадание, движение существ
-- (Shared/CreatureMotion: одно зерно и время — одна поза, не дальше радиуса, на постаменте — без сдвига, уклонение с
-- замахом, одинаковый хэш), бросок (Shared/CatchThrow: камера поимки, жест → точка, не броски, обратная задача,
-- уклонение уводит из кольца).
-- Запуск из корня репозитория: lune run scripts/lune/check_catch.luau.

local process = require("@lune/process")

local Env = require("./env")

local Catch = Env.Require("ReplicatedStorage.Shared.Config.Catch")
local CatchRules = Env.Require("ReplicatedStorage.Shared.CatchRules")
local CreatureMotion = Env.Require("ReplicatedStorage.Shared.CreatureMotion")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")
local Vector3 = Env.roblox.Vector3

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	else
		passed += 1
	end
end
local function section(name: string)
	print("· " .. name)
end

check(GameConfig.Catch == Catch, "GameConfig.Catch — Config/Catch")

-- ── Шансы ─────────────────────────────────────────────────────────────────────────────────────────────────
section("шансы после попадания (утверждённая таблица D55)")
local TABLE = {
	Common = { Boom = 0.6, Turbo = 0.9, Mega = 1 },
	Rare = { Boom = 0.35, Turbo = 0.525, Mega = 0.7 },
	Epic = { Boom = 0.3, Turbo = 0.45, Mega = 0.6 },
	Legendary = { Boom = 0.14, Turbo = 0.21, Mega = 0.28 },
	Secret = { Boom = 0.06, Turbo = 0.09, Mega = 0.12 },
}
local rng = Env.Random.new(55)
for rarity, byKind in TABLE do
	for kind, want in byKind do
		local chance = CatchRules.Chance(rarity, kind)
		check(math.abs(chance - want) < 1e-9, ("%s / %s: %.4f, ждали %.4f"):format(rarity, kind, chance, want))
		local session = CatchRules.NewSession(1, 1, 1, "u", rarity, 0, false)
		local caught, n = 0, 100000
		for _ = 1, n do
			if CatchRules.Outcome(session, true, chance, rng:NextNumber()) == "Caught" then
				caught += 1
			end
		end
		check(math.abs(caught / n - want) <= 0.005, ("%s / %s: %d из %d"):format(rarity, kind, caught, n))
	end
end
check(
	CatchRules.Chance("Mythic", "Boom") == 0 and CatchRules.Chance("Common", "Ultra") == 0,
	"неизвестное — шанс 0"
)
check(
	CatchRules.Outcome(CatchRules.NewSession(1, 1, 1, "u", "Common", 0), false, 1, 0) == "Miss",
	"промах без шанса"
)

-- ── Покупка ───────────────────────────────────────────────────────────────────────────────────────────────
section("цена набора (D121, D122)")
-- Набор Турбо по зоне, куда достаёт сила, — из таблицы docs/LOGIC_PLAN.md 3б; Мега — 1.5 цены Турбо
local TURBO = { 5e3, 12e3, 30e3, 80e3, 140e3, 250e3, 500e3, 1e6, 2e6, 3.5e6, 6e6, 10e6 }
local TOP = #TURBO
check(
	#Catch.ZonePrice == TOP and #GameConfig.Zones == TOP,
	"цена — для каждой из 12 зон карты"
)
for zone, turbo in TURBO do
	check(CatchRules.Price(zone, "Turbo") == turbo, ("набор Турбо, зона %d — %d"):format(zone, turbo))
	check(
		CatchRules.Price(zone, "Mega") == 1.5 * turbo,
		("набор Меги, зона %d — 1.5 цены Турбо"):format(zone)
	)
	check(CatchRules.Price(zone, "Boom") == nil, ("зона %d: Бум не продаётся"):format(zone))
	check(zone == 1 or turbo > TURBO[zone - 1], ("зона %d дороже прошлой"):format(zone))
end
check(CatchRules.Price(TOP + 1, "Turbo") == TURBO[TOP], "за концом карты — цена зоны 12")
for _, bad in { 1.5, 0 / 0, math.huge, "1", {} } do
	check(CatchRules.Price(bad, "Turbo") == nil, "зона не число: " .. tostring(bad))
end
check(
	CatchRules.Price(nil, "Turbo") == nil and CatchRules.Price(1, "Ultra") == nil and CatchRules.Price(1, nil) == nil,
	"нет зоны или вида — цены нет"
)
-- клиент и сервер считают цену одинаково: зона — куда достаёт сила
local function priceAt(strength, kind)
	return CatchRules.Price(ThrowRules.ReachZone(strength), kind)
end
check(
	priceAt(0, "Turbo") == 5e3
		and priceAt(80, "Turbo") == 12e3
		and priceAt(149e3, "Turbo") == 500e3
		and priceAt(150e3, "Mega") == 1.5e6
		and priceAt(9e6, "Turbo") == 10e6,
	"сила 0, 80, 149K, 150K, 9M — цены зон 1, 2, 7, 8, 12"
)
check(
	priceAt(25e6, "Turbo") == 10e6 and priceAt(1e15, "Mega") == 15e6,
	"сила дальше 1200 м — цена зоны 12"
)
check(
	Catch.PerBuy == 3 and Catch.MaxStock == 9,
	"в наборе 3 Ловибума, запас вида — не больше 9"
)
check(
	Catch.Bonus.Boom == 1 and Catch.Bonus.Turbo == 1.5 and Catch.Bonus.Mega == 2,
	"бонусы к шансу старого цикла ×1 / ×1.5 / ×2 не менялись"
)

section("Бум — бесплатный и бесконечный")
check(
	CatchRules.IsFree("Boom") and not CatchRules.IsFree("Turbo") and not CatchRules.IsFree("Mega"),
	"бесплатный — только Бум"
)
check(
	CatchRules.Has({}, "Boom") and CatchRules.Has(nil, "Boom"),
	"Бум есть всегда, запас не нужен"
)
check(CatchRules.Stock({}, "Boom") == math.huge, "Бум не кончается")
check(
	not CatchRules.Has({}, "Turbo") and not CatchRules.Has(nil, "Mega") and CatchRules.Has({ Turbo = 1 }, "Turbo"),
	"Турбо и Мега — только из запаса"
)
check(not CatchRules.Has({ Turbo = 1 }, "Mega"), "запас у каждого вида свой")
check(CatchRules.CheckBuy(1, "Boom", 1e12, 1e12, {}) == nil, "Бум не купить")

section("серая кнопка у пушки (D127)")
do
	local Panel = Env.Require("StarterPlayer.StarterPlayerScripts.Client.UI.ThrowPanel")
	check(
		Panel.None(nil) and Panel.None({}) and Panel.None({ Turbo = 0, Mega = 0 }),
		"нет ни Турбо, ни Меги — «No Turbo or Mega yet»"
	)
	check(
		not Panel.None({ Turbo = 3 }) and not Panel.None({ Turbo = 0, Mega = 1 }),
		"есть другой вид — строка про один, которого нет"
	)
end

section("покупка: отказы и цена")
-- zone — считает сервер, seen — цена у клиента; по умолчанию клиент видит цену сервера
local function buy(zone, kind, coins, lovibums, seen)
	return CatchRules.CheckBuy(
		zone,
		kind,
		if seen == nil then CatchRules.Price(zone, kind) else seen,
		if coins == nil then 1e12 else coins,
		lovibums or {}
	)
end
for zone, turbo in TURBO do
	check(
		buy(zone, "Turbo") == turbo and buy(zone, "Mega") == 1.5 * turbo,
		("покупка в зоне %d"):format(zone)
	)
end
for _, bad in { "Ultra", "", 1, {} } do
	check(buy(1, bad, nil, nil, 1e12) == nil, "вид " .. tostring(bad))
end
check(CatchRules.CheckBuy(1, nil, 1e12, 1e12, {}) == nil, "вид не прислан")
-- сила выросла, пока окно открыто: у сервера цена больше — отказ; меньше увиденной — покупка по цене сервера
local dear, dearWhy = buy(3, "Turbo", 1e12, {}, TURBO[2])
check(
	dear == nil and dearWhy == "Price changed",
	"у сервера дороже, чем видит игрок, — «Price changed»"
)
check(
	select(2, buy(3, "Turbo", 1e12, {}, TURBO[3] - 1)) == "Price changed",
	"дороже на 1 монету — тоже отказ"
)
check(
	buy(2, "Turbo", 1e12, {}, TURBO[3]) == TURBO[2],
	"у сервера дешевле — покупка по цене сервера"
)
for _, bad in { 0 / 0, math.huge, -math.huge, 5000.5, "5000", {}, false } do
	check(
		select(2, buy(1, "Turbo", 1e12, {}, bad)) == "Price changed",
		"цена клиента не число: " .. tostring(bad)
	)
end
check(select(2, CatchRules.CheckBuy(1, "Turbo", nil, 1e12, {})) == "Price changed", "цена не прислана")
check(select(2, buy(1, "Turbo", TURBO[1] - 1)) == "Not enough coins", "на 1 монету меньше — нет")
check(buy(1, "Turbo", TURBO[1]) == TURBO[1], "ровно на цену — можно")
check(buy(1, "Turbo", 0 / 0) == nil and buy(1, "Turbo", "много") == nil, "монеты — не число")
check(buy(1, "Turbo", nil, { Turbo = 6 }) == TURBO[1], "запас 6 + 3 = 9 — можно")
local full, fullWhy = buy(1, "Turbo", nil, { Turbo = 7 })
check(full == nil and type(fullWhy) == "table" and fullWhy.key == "Catch.MaxOfKind", "запас 7 + 3 > 9 — нет")
check(
	buy(1, "Mega", nil, { Turbo = 9 }) == 1.5 * TURBO[1],
	"полный Турбо покупке Меги не мешает"
)

section("при отказе монеты и Ловибумы целы")
do
	-- профиль меняется как в DataService.BuyLovibums и SpendLovibum: только после согласия CheckBuy и Has
	local coins, lovibums = 1e6, {}
	local spent, earned, refused = 0, 0, 0
	local bought, thrown = { Turbo = 0, Mega = 0 }, { Turbo = 0, Mega = 0 }
	local why = {}
	local clean = true
	for i = 1, 20000 do
		if i % 40 == 0 then
			coins += 20e3 -- доход
			earned += 20e3
		end
		local kind = ({ "Turbo", "Mega", "Boom", "Ultra" })[rng:NextInteger(1, 4)]
		local zone = rng:NextInteger(1, 3)
		local before = { coins = coins, Turbo = lovibums.Turbo, Mega = lovibums.Mega }
		if rng:NextNumber() < 0.6 then
			local seen = CatchRules.Price(rng:NextInteger(1, 3), kind) -- окно могло устареть
			local price, reason = CatchRules.CheckBuy(zone, kind, seen, coins, lovibums)
			-- сама проверка ничего не списывает и не добавляет
			clean = clean and lovibums.Turbo == before.Turbo and lovibums.Mega == before.Mega
			clean = clean and (price == nil) == (reason ~= nil)
			if price then
				clean = clean and price == CatchRules.Price(zone, kind) and price <= seen and price <= coins
				coins -= price
				spent += price
				lovibums[kind] = CatchRules.Stock(lovibums, kind) + Catch.PerBuy
				bought[kind] += Catch.PerBuy
			else
				refused += 1
				why[if type(reason) == "table" then reason.key else reason] = true
			end
		elseif CatchRules.Has(lovibums, kind) and not CatchRules.IsFree(kind) then
			local left = CatchRules.Stock(lovibums, kind) - 1
			lovibums[kind] = if left > 0 then left else nil
			thrown[kind] += 1
		end
		clean = clean and coins >= 0
		for _, one in { "Turbo", "Mega" } do
			local n = CatchRules.Stock(lovibums, one)
			clean = clean and n <= Catch.MaxStock and n == bought[one] - thrown[one]
		end
	end
	check(
		clean,
		"проверка покупки ничего не меняет, запас и монеты сходятся на каждом шаге"
	)
	check(coins == 1e6 + earned - spent, "списано ровно по ценам покупок")
	check(
		bought.Turbo > 0 and bought.Mega > 0 and refused > 0,
		("были и покупки, и отказы (%d)"):format(refused)
	)
	for _, reason in { "Price changed", "Not enough coins", "Catch.MaxOfKind" } do
		check(why[reason] == true, "встретился отказ " .. reason)
	end
end

section("запас в профиле")
local lov = CatchRules.Normalize({ Turbo = 3, Mega = 1e9, Boom = 5, Ultra = 2, L1 = { Boom = 4 }, X = 1 })
check(lov.Turbo == 3, "Турбо на месте")
check(
	lov.Mega == Catch.MaxStored,
	"мусорное число — не больше предела записи (D143)"
)
check(CatchRules.Normalize({ Turbo = 19 }).Turbo == 19, "купленное за Robux сверх 9 цело (D143)")
check(
	lov.Boom == nil and lov.Ultra == nil and lov.L1 == nil and lov.X == nil,
	"Бум, чужие виды и прежние уровни убраны"
)
for _, bad in { 0, -2, 2.5, 0 / 0, math.huge, "3", true } do
	check(CatchRules.Normalize({ Turbo = bad }).Turbo == nil, "запас " .. tostring(bad) .. " — убран")
	check(CatchRules.Stock({ Turbo = bad }, "Turbo") == 0, "запас " .. tostring(bad) .. " — это 0")
end
for n = 1, Catch.MaxStock do
	check(CatchRules.Normalize({ Mega = n }).Mega == n, "запас " .. n .. " — на месте")
end
check(
	next(CatchRules.Normalize(nil)) == nil and next(CatchRules.Normalize(5)) == nil,
	"не таблица — пусто"
)
local same = { Turbo = 2 }
check(CatchRules.Normalize(same) == same, "меняется та же таблица (профиль)")
check(CatchRules.Stock(lov, "Turbo") == 3 and CatchRules.Stock(lov, "Ultra") == 0, "Stock")

-- ── Мини-игра ─────────────────────────────────────────────────────────────────────────────────────────────
section("автомат мини-игры")
local g = Catch.Game
local T0 = 1700000000
local s = CatchRules.NewSession(7, 2, 3, "uid", "Rare", T0, false)
check(CatchRules.CheckThrow(s, T0 + 1, "Boom", 5, T0 + 1) == nil, "первый бросок")
check(CatchRules.CheckThrow(s, T0 + 1, "Boom", 0, T0 + 1) ~= nil, "нет Ловибумов — нельзя")
check(CatchRules.CheckThrow(s, T0 + 1, "Ultra", 5, T0 + 1) ~= nil, "чужой вид")
check(
	CatchRules.CheckThrow(s, T0 + 1, "Boom", 5, T0 + 1 + g.ClockSlack + 0.1) ~= nil,
	"время из будущего"
)
check(CatchRules.CheckThrow(s, T0 + 1, "Boom", 5, 0 / 0) ~= nil, "время NaN")
check(CatchRules.CheckThrow(s, T0 + 1, "Boom", 5, "x") ~= nil, "время строкой")
CatchRules.AfterThrow(s, "Miss", T0 + 1)
check(s.state == "Aim" and s.throws == 1, "промах — дальше")
check(CatchRules.CheckThrow(s, T0 + 1.5, "Boom", 5, T0 + 1.5) == "Wait", "броски чаще паузы")
CatchRules.AfterThrow(s, "Escape", T0 + 4)
check(s.state == "Aim" and s.throws == 2, "побег — дальше")
CatchRules.AfterThrow(s, "Escape", T0 + 7)
check(s.state == "Over" and s.endReason == "Throws", "три неудачи — конец")
check(CatchRules.CheckThrow(s, T0 + 20, "Boom", 5, T0 + 20) ~= nil, "четвёртого броска нет")
local s2 = CatchRules.NewSession(7, 2, 3, "uid", "Rare", T0, false)
CatchRules.AfterThrow(s2, "Caught", T0 + 2)
check(s2.state == "Caught", "поимка")
local s3 = CatchRules.NewSession(7, 2, 3, "uid", "Rare", T0, false)
check(CatchRules.ShouldEnd(s3, T0 + g.Idle + 1, 5) == "Idle", "бездействие")
check(CatchRules.ShouldEnd(s3, T0 + 5, 0) == "Empty", "кончились Ловибумы уровня")
check(CatchRules.ShouldEnd(s3, T0 + 5, 3) == nil, "идёт")
s3.lastActive = T0 + g.Watchdog
check(CatchRules.ShouldEnd(s3, T0 + g.Watchdog + 1, 3) == "Watchdog", "сторож")
local tut = CatchRules.NewSession(7, 1, 0, "tut", "Common", T0, true)
for i = 1, 6 do
	check(
		CatchRules.CheckThrow(tut, T0 + i * 3, nil, 0, T0 + i * 3) == nil,
		"учебный бросок " .. i .. " бесплатный"
	)
	CatchRules.AfterThrow(tut, "Miss", T0 + i * 3)
end
check(tut.state == "Aim", "учебная: промахи без лимита")
check(
	CatchRules.Outcome(tut, true, 0, 0.999) == "Caught",
	"учебная: первое попадание — захват"
)
check(CatchRules.ShouldEnd(tut, T0 + 20, 0) == nil, "учебная: без Ловибумов не кончается")

section("личная пауза у босса")
local pauses = {}
CatchRules.SetPause(pauses, 7, 2, T0)
check(
	math.abs(CatchRules.PauseLeft(pauses, 7, 2, T0 + 1) - (g.FailPause - 1)) < 1e-9,
	"пауза у этого босса"
)
check(CatchRules.PauseLeft(pauses, 7, 3, T0 + 1) == 0, "другой босс — сразу")
check(CatchRules.PauseLeft(pauses, 8, 2, T0 + 1) == 0, "другой игрок — сразу")
check(CatchRules.PauseLeft(pauses, 7, 2, T0 + g.FailPause + 0.01) == 0, "после 10 с — можно")
check(g.FailPause == 10 and g.MaxThrows == 3, "пауза 10 с и 3 броска (утверждено)")

section("круг и попадание")
local c = g.Circle
check(math.abs(CatchRules.CircleRadius(T0, T0, 1) - c.Max) < 1e-9, "начало — большой круг")
check(math.abs(CatchRules.CircleRadius(T0 + c.Period * 0.999, T0, 1) - c.Min) < 0.01, "конец — малый")
check(CatchRules.CircleRadius(T0 + c.Period + 0.001, T0, 1) > c.Max - 0.01, "и снова")
check(CatchRules.CircleRadius(T0, T0, 2) == 2 * c.Max, "масштаб существа")
check(
	CatchRules.IsHit(Vector3.new(1, 0, 0), Vector3.zero, 1)
		and not CatchRules.IsHit(Vector3.new(1.01, 0, 0), Vector3.zero, 1),
	"попадание по радиусу"
)

-- ── Движение существ ──────────────────────────────────────────────────────────────────────────────────────
section("движение существ")
check(
	CreatureMotion.SeedOf("abc") == CreatureMotion.SeedOf("abc")
		and CreatureMotion.SeedOf("abc") ~= CreatureMotion.SeedOf("abd"),
	"зерно из uid"
)
check(
	CreatureMotion.SeedOf("2F6D0A54-0C3B-4B2A-9C8E-1A2B3C4D5E6F") == 2657439381,
	"FNV-1a (как у эталона Python) не изменился (иначе разойдутся клиенты)"
)
check(CreatureMotion.Hash(12345, 678) == CreatureMotion.Hash(12345, 678), "хэш стабилен")
local hashes = {}
for k = 1, 2000 do
	local h = CreatureMotion.Hash(987654321, k)
	check(h >= 0 and h < 1, "хэш в [0, 1)")
	table.insert(hashes, h)
end
local mean = 0
for _, h in hashes do
	mean += h / #hashes
end
check(math.abs(mean - 0.5) < 0.03, ("хэш равномерный (среднее %.3f)"):format(mean))

local maxDist, maxCatch, maxCalm = 0, 0, 0
for i = 1, 40 do
	local seed = CreatureMotion.SeedOf("creature-" .. i)
	for _, zone in { 1, 2, 3 } do
		local p =
			{ seed = seed, radius = CreatureMotion.WanderRadius(zone), scale = 1 + (i % 3) * 0.4, mode = "Wander" }
		local prev
		for step = 0, 600 do
			local t = T0 + step * 0.05 + i
			local pose = CreatureMotion.Pose(p, t)
			local again = CreatureMotion.Pose(p, t)
			check(pose.offset == again.offset and pose.yaw == again.yaw, "одно время — одна поза")
			local flat = Vector3.new(pose.offset.X, 0, pose.offset.Z).Magnitude
			maxDist = math.max(maxDist, flat / p.radius)
			check(
				flat <= p.radius + 1e-6,
				("зона %d: %.3f за радиусом %.2f"):format(zone, flat, p.radius)
			)
			check(
				pose.offset.Y >= -1e-9 and pose.offset.Y <= Catch.Creature.HopHeight * p.scale + 1e-6,
				"прыжок в пределах"
			)
			if prev then
				check((pose.offset - prev).Magnitude < 0.6 * p.scale + p.radius * 0.2, "без телепортов")
			end
			prev = pose.offset
		end
		local cp = table.clone(p)
		cp.mode, cp.since, cp.face = "Catch", T0, 0.7
		for step = 0, 400 do
			local pose = CreatureMotion.Pose(cp, T0 + step * 0.05)
			local flat = Vector3.new(pose.offset.X, 0, pose.offset.Z).Magnitude
			maxCatch = math.max(maxCatch, flat)
			check(
				flat <= p.radius + (Catch.Creature.Sway + Catch.Creature.DodgeSide) * cp.scale + 1e-6,
				"мини-игра: недалеко"
			)
		end
		local mp = { seed = seed, radius = 0, scale = 1, mode = "Calm" }
		for step = 0, 200 do
			local pose = CreatureMotion.Pose(mp, T0 + step * 0.1)
			maxCalm = math.max(maxCalm, pose.offset.Magnitude)
		end
	end
end
check(maxCalm == 0, "на постаменте музея — без сдвига")
check(maxDist > 0.5, "существа действительно ходят")
check(maxCatch > 0.5, "в мини-игре уклоняются")

-- уклонение начинается с замаха: за DodgeWindup до рывка существо уже приседает (squash < 1) — видно заранее
local seen, warned = 0, 0
for i = 1, 60 do
	local p =
		{ seed = CreatureMotion.SeedOf("dodge-" .. i), radius = 2.4, scale = 1, mode = "Catch", since = T0, face = 0 }
	local wasDodging = false
	for step = 0, 600 do
		local t = T0 + step * 0.02
		local pose = CreatureMotion.Pose(p, t)
		local dodging = math.abs(pose.dodge) >= 0.99
		if dodging and not wasDodging then
			seen += 1
			-- бросок, который прилетел бы во время рывка (отпущен позже, чем за полёт до него), игрок делает, уже видя
			-- присед: замах заметен раньше, чем за полёт + 0.1 с до рывка
			local before = CreatureMotion.Pose(p, t - g.FlightTime - 0.1)
			if before.squash < 0.9 and math.abs(before.dodge) > 0.25 then
				warned += 1
			end
		end
		wasDodging = dodging
	end
end
check(
	seen > 20 and warned == seen,
	("присед виден до броска, который попал бы в рывок (%d из %d)"):format(
		warned,
		seen
	)
)
check(Catch.Creature.DodgeWindup >= g.FlightTime + 0.3, "замах дольше полёта")
local first = { seed = 5, radius = 2.4, scale = 1, mode = "Catch", since = T0, face = 0 }
local calmStart = true
for step = 0, math.floor(Catch.Creature.DodgeEvery / 0.05) - 1 do
	calmStart = calmStart and math.abs(CreatureMotion.Pose(first, T0 + step * 0.05).dodge) < 1e-9
end
check(calmStart, "первый цикл мини-игры без уклонения")

local fp = { seed = 9, radius = 0.45, scale = 1, mode = "Flee", since = T0, face = 0, drop = 2.5 }
local far = CreatureMotion.Pose(fp, T0 + g.FleeTime * 0.4)
check(
	far.offset.Magnitude > g.FleeDistance * 0.9 and math.abs(far.offset.Y + 2.5) < 1e-6,
	"побег: спрыгнул и отбежал"
)
local after = T0 + g.FleeTime + g.Blend + 0.01
local home = CreatureMotion.Pose(fp, after)
local wander = CreatureMotion.Pose({ seed = 9, radius = 0.45, scale = 1, mode = "Wander" }, after)
check(home.offset == wander.offset, "после побега — снова блуждает")

-- без скачков на сменах режима: блуждание → мини-игра → побег → блуждание
for i = 1, 30 do
	local base = { seed = CreatureMotion.SeedOf("modes-" .. i), radius = 2.4, scale = 1.2, drop = 0 }
	local catchAt, fleeAt = T0 + 7.3 + i * 0.37, T0 + 19.1 + i * 0.37
	local function at(t)
		local q = table.clone(base)
		if t < catchAt then
			q.mode = "Wander"
		elseif t < fleeAt then
			q.mode, q.since, q.face = "Catch", catchAt, 0.4
		else
			q.mode, q.since, q.anchor, q.face = "Flee", fleeAt, catchAt, 0.4
		end
		return CreatureMotion.Pose(q, t)
	end
	local worst = 0
	for _, edge in { catchAt, fleeAt, fleeAt + g.FleeTime, fleeAt + g.FleeTime + g.Blend } do
		worst = math.max(worst, (at(edge - 1 / 60).offset - at(edge + 1 / 60).offset).Magnitude)
	end
	check(worst < 0.35, ("смена режима без телепорта (%.2f ст.)"):format(worst))
end

section("тайминг бросков")
local ts = CatchRules.NewSession(1, 1, 1, "u", "Common", T0, false)
check(
	CatchRules.CheckThrow(ts, T0 + 1, "Boom", 3, T0 + 1 + g.ClockAhead + 0.01) ~= nil,
	"время из будущего — нет"
)
check(
	CatchRules.CheckThrow(ts, T0 + 1, "Boom", 3, T0 + 1 - g.ClockSlack - 0.01) ~= nil,
	"слишком старое — нет"
)
CatchRules.AfterThrow(ts, "Escape", T0 + 1)
local ready = T0 + 1 + g.FlightTime + g.CaptureTime + g.EscapeRest
check(
	CatchRules.CheckThrow(ts, ready - 0.05, "Boom", 3, ready - 0.05) == "Wait",
	"до конца сети — нельзя"
)
check(CatchRules.CheckThrow(ts, ready + 0.01, "Boom", 3, ready + 0.01) == nil, "после сети — можно")
check(
	CatchRules.ShouldEnd(ts, ready - 0.1, 0) == nil and CatchRules.ShouldEnd(ts, ready + 0.01, 0) == "Empty",
	"«кончились» — после показа побега"
)
CatchRules.AfterThrow(ts, "Miss", ready + 0.01)
local again = ready + 0.01 + g.FlightTime + g.MissRest
check(
	CatchRules.CheckThrow(ts, ready + 0.5, "Boom", 3, ready + 0.5) == "Wait",
	"после промаха — короткая пауза"
)
check(CatchRules.CheckThrow(ts, again + 0.01, "Boom", 3, again + 0.01) == nil, "потом можно")

-- ── Бросок: жест → точка (сервер считает сам) ─────────────────────────────────────────────────────────────
section("бросок: камера поимки, жест, точка прилёта, уклонение")
local CatchThrow = Env.Require("ReplicatedStorage.Shared.CatchThrow")
local CFrame = Env.roblox.CFrame
local TH, CAM, GM = Catch.Throw, Catch.Game.Camera, Catch.Game
local home = CFrame.new(10, 2, -30) * CFrame.Angles(0, 0.7, 0)
local params = {
	seed = CreatureMotion.SeedOf("бросок"),
	radius = 0.45,
	scale = 1,
	mode = "Catch",
	since = 100,
	face = 0.4,
}
local height = 2
local cam, stage = CatchThrow.Frame(home, params, height)
check(
	(cam.LookVector - (stage - cam.Position).Unit).Magnitude < 1e-4,
	"камера смотрит в центр места"
)
local toward = home:VectorToWorldSpace(CFrame.Angles(0, 0.4, 0).LookVector)
local flatCam = Vector3.new(cam.Position.X - stage.X, 0, cam.Position.Z - stage.Z)
check(
	flatCam.Unit:Dot(Vector3.new(toward.X, 0, toward.Z).Unit) > 0.999,
	"камера — со стороны ловящего"
)
check(
	flatCam.Magnitude >= CAM.Min - 1e-6 and flatCam.Magnitude <= CAM.Max + 1e-6,
	"расстояние камеры в пределах"
)
check(cam.Position.Y > stage.Y, "камера чуть выше существа")
local cam2, stage2 = CatchThrow.Frame(home, params, height)
check(
	(cam2.Position - cam.Position).Magnitude < 1e-9 and stage2 == stage,
	"одни данные — одна камера"
)
local base = CreatureMotion.CatchBase(params)
local start = CreatureMotion.Pose(params, params.since)
check(
	math.abs(base.X - start.offset.X) < 1e-9 and math.abs(base.Z - start.offset.Z) < 1e-9,
	"место — где стояло"
)

local function aimOf(g)
	local parsed = CatchThrow.Parse(g)
	return parsed and CatchThrow.Aim(cam, stage, parsed)
end
local plane = Vector3.new(cam.LookVector.X, 0, cam.LookVector.Z).Unit
local straight = aimOf({ dx = 0, dy = -1, speed = TH.Ideal, length = 0.3 })
check(
	straight ~= nil and (straight - stage).Magnitude < 1e-3,
	"прямо вверх с идеальной скоростью — в центр"
)
local right = aimOf({ dx = 0.3, dy = -1, speed = TH.Ideal, length = 0.3 })
local left = aimOf({ dx = -0.3, dy = -1, speed = TH.Ideal, length = 0.3 })
check(
	(right - stage):Dot(cam.RightVector) > 0.2 and (left - stage):Dot(cam.RightVector) < -0.2,
	"вбок — в ту сторону"
)
local slow = aimOf({ dx = 0, dy = -1, speed = TH.Ideal / 2, length = 0.3 })
local fast = aimOf({ dx = 0, dy = -1, speed = TH.Ideal * 2, length = 0.3 })
check(
	slow.Y < stage.Y - 0.3 and fast.Y > stage.Y + 0.3,
	"медленнее — недолёт ниже, быстрее — перелёт выше"
)
local long = aimOf({ dx = 0, dy = -1, speed = TH.Ideal, length = 1.5 })
check(
	(long - straight).Magnitude < 1e-9,
	"длина жеста силу не меняет — только скорость"
)
for _, a in { straight, right, left, slow, fast } do
	check(math.abs((a - stage):Dot(plane)) < 1e-3, "точка — на плоскости через место")
end
local huge = CatchThrow.Parse({ dx = 0, dy = -1, speed = 1e6, length = 0.3 })
check(huge ~= nil and huge.speed == TH.MaxSpeed, "быстрее MaxSpeed — как MaxSpeed")
local far = CatchThrow.Aim(cam, stage, huge)
check(
	(far - stage).Magnitude < CAM.Max * 1.2,
	"даже предельный жест — недалеко от места"
)
local NOT_THROWS = {
	{ { dx = 0, dy = -1, speed = 3, length = TH.MinSwipe * 0.5 }, "short", "короткий" },
	{ { dx = 0, dy = -1, speed = TH.MinSpeed * 0.5, length = 0.3 }, "slow", "медленный" },
	{ { dx = 1, dy = -0.2, speed = 3, length = 0.3 }, "side", "вбок" },
	{ { dx = 0, dy = 1, speed = 3, length = 0.3 }, "side", "вниз" },
	{ { dx = 0 / 0, dy = -1, speed = 3, length = 0.3 }, "bad", "NaN" },
	{ { dx = 0, dy = -1, speed = math.huge, length = 0.3 }, "bad", "бесконечная скорость" },
	{ { dx = 0, dy = -1, speed = 3, length = 50 }, "bad", "длина 50 экранов" },
	{ { dx = 0, dy = 0, speed = 3, length = 0.3 }, "bad", "без направления" },
	{ { dx = "0", dy = -1, speed = 3, length = 0.3 }, "bad", "строка" },
	{ "жест", "bad", "не таблица" },
	{ Vector3.new(1, 2, 3), "bad", "старый формат — точка прицела" },
}
for _, case in NOT_THROWS do
	local g, why = CatchThrow.Parse(case[1])
	check(g == nil and why == case[2], ("не бросок: %s (%s)"):format(case[3], tostring(why)))
end
for _, target in
	{
		stage,
		stage + cam.RightVector * 0.8,
		stage + Vector3.new(0, 0.6, 0),
		stage - cam.RightVector * 0.5 - Vector3.new(0, 0.4, 0),
	}
do
	local g = CatchThrow.GestureFor(cam, target)
	check(g ~= nil and (CatchThrow.Aim(cam, stage, g) - target).Magnitude < 1e-3, "GestureFor → та же точка")
end
local origin = CatchThrow.Origin(cam, 2)
local rel = cam:PointToObjectSpace(origin)
check(
	rel.Z < 0 and rel.Y < 0 and math.abs(rel.X) < 1e-4,
	"Ловибум — внизу по центру перед камерой"
)
-- попадание — по положению существа в момент прилёта: в рывке уклонения бросок в место — мимо
local missDodge, hitCalm = false, false
for i = 0, 600 do
	local t = params.since + 0.5 + i * 0.05
	local arrival = t + GM.FlightTime
	local pose = CreatureMotion.Pose(params, arrival)
	local center = CreatureMotion.Center(home, pose, height)
	local hit = CatchRules.IsHit(straight, center, CatchRules.CircleRadius(arrival, params.since, params.scale))
	if math.abs(pose.dodge) >= 0.99 and not hit then
		missDodge = true
	end
	if math.abs(pose.dodge) < 0.05 and hit then
		hitCalm = true
	end
end
check(missDodge, "в рывке уклонения бросок в место — мимо")
check(hitCalm, "без уклонения бросок в место — в кольце")

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
