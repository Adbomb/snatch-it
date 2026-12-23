--!nocheck
-- Проверка правил «броска вдаль» (D75) без Roblox Studio: трасса 40 зон (D76, D86: зона — ступень биома, порог зоны
-- гарантирует её), биом и ступень зоны, потолок по уровню Ловибума, глубина и удача, шкала точности на времени сервера (задержка с потолком, подделка момента), шансы
-- редкости особи (без удачи — D37, с удачей — сдвиг вверх; этажи D74 сняты, D101 шаг 4), «1 из N», доход с калибровкой зоны, доход
-- босса, продажа, фильтр авто-продажи, защита от мусора на входе; удача и шанс босса по
-- ступеням, Легендарные Свалки только на Свалке IV (D82 п.6, D83 п.2).
-- Запуск из корня репозитория: lune run scripts/lune/check_throw_rules.luau.

local process = require("@lune/process")

local Env = require("./env")

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Progression = Env.Require("ReplicatedStorage.Shared.Config.Progression")
local Items = Env.Require("ReplicatedStorage.Shared.Config.Items")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
local ZL = MapLayout.ZoneSize -- длина зоны карты (D88)

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	else
		passed += 1
	end
end
local function near(a: number, b: number, eps: number): boolean
	return math.abs(a - b) <= eps
end
local NAN = 0 / 0
-- Случайные числа 0 ≤ x < 1 с зерном (в Lune нет Random): линейный конгруэнтный генератор, 2^31 − 1.
local function uniform(seed: number): () -> number
	local state = seed
	return function()
		state = state * 48271 % 2147483647
		return state / 2147483647
	end
end

print("· трасса 40 зон (D76, D86)")
-- отметки, м — docs/ZONES40_PLAN.md §2 (пороги силы ступеней, формула D75)
local marks = { 0, 24, 29, 32, 34, 39, 45, 51, 58, 78, 106, 145, 197 }
for zone = 1, #marks do
	check(
		near(ThrowRules.Mark(zone), marks[zone], 1),
		("отметка зоны %d: %.1f"):format(zone, ThrowRules.Mark(zone))
	)
end
for zone = 1, 40 do
	check(ThrowRules.Mark(zone + 1) > ThrowRules.Mark(zone), ("отметки растут: зона %d"):format(zone))
end
check(#Progression.ZoneStrength == 40, "порогов 40")
check(
	ThrowRules.Mark(41) == Throw.EndMark and Throw.EndMark > ThrowRules.Mark(40),
	"конец трассы дальше зоны 40"
)
for biome = 1, 10 do
	local zone = (biome - 1) * 4 + 1
	check(
		Progression.ZoneStrength[zone] == Progression.Bosses[biome],
		("ступень I биома %d — порог D56"):format(biome)
	)
	check(
		ThrowRules.Biome(zone) == biome
			and ThrowRules.Biome(zone + 3) == biome
			and ThrowRules.StageOf(zone) == 1
			and ThrowRules.StageOf(zone + 3) == 4,
		("зоны %d–%d — биом %d, ступени I–IV"):format(zone, zone + 3, biome)
	)
end
check(
	ThrowRules.Biome(NAN) == 1 and ThrowRules.StageOf(NAN) == 1 and ThrowRules.Biome(0) == 1,
	"мусор вместо зоны — биом 1, ступень I"
)
check(ThrowRules.Zones == 12, "на карте 12 зон (первый выпуск)")
local TOP = ThrowRules.Zones
for zone = 2, TOP do
	local s = Progression.ZoneStrength[zone]
	local z = ThrowRules.Landing(ThrowRules.Distance(s, 0, "Boom", TOP))
	check(
		z == zone,
		("порог зоны %d гарантирует её при худшем нажатии (вышла %d)"):format(
			zone,
			z
		)
	)
	-- лучший бросок (×1.32) при силе на 1/1.32^4 ниже порога не долетает
	local below = ThrowRules.Landing(ThrowRules.Distance((1 + s) / 1.33 ^ 4 - 1, 1, "Mega", TOP))
	check(
		below < zone,
		("сила в 1/1.33⁴ порога зоны %d: и лучший бросок не долетает (%d)"):format(
			zone,
			below
		)
	)
end
check(ThrowRules.Landing(ThrowRules.Distance(0, 0, "Boom", TOP)) == 1, "новичок — зона 1")
-- лучший бросок: +18 % × Мега = ×1.32 дальности
check(
	near(ThrowRules.Distance(100, 1, "Mega", TOP) / ThrowRules.Distance(100, 0, "Boom", TOP), 1.18 * 1.12, 1e-9),
	"×1.32"
)
check(
	near(ThrowRules.Distance(100, 1, "Turbo", TOP) / ThrowRules.Distance(100, 1, "Boom", TOP), 1.06, 1e-9),
	"Турбо +6 %"
)

print("· потолок по уровню Ловибума (D75: уровень N — не дальше зоны N)")
for level = 1, TOP do
	local d = ThrowRules.Distance(1e15, 1, "Mega", level)
	local zone, depth = ThrowRules.Landing(d, level)
	check(
		near(d, ThrowRules.Mark(level + 1), 1e-9),
		("уровень %d не летит дальше конца своей зоны"):format(level)
	)
	check(
		zone == level and depth == 1,
		("уровень %d: упёрся в конец своей зоны — зона %d, глубина 1 (вышли %d, %.4f)"):format(
			level,
			level,
			zone,
			depth
		)
	)
end
check(
	ThrowRules.Landing(ThrowRules.Mark(5), 9) == 5,
	"уровень выше зоны приземления зону не меняет"
)
check(
	ThrowRules.Landing(ThrowRules.Mark(5), NAN) == 5,
	"мусор вместо уровня в Landing — без потолка"
)
check(
	ThrowRules.Distance(1e15, 1, "Mega", TOP) == ThrowRules.Mark(TOP + 1),
	"самый дальний бросок — конец зоны 12 (конец трассы на карте)"
)
check(
	ThrowRules.Distance(1e6, 0.5, "Boom", 99) == ThrowRules.Distance(1e6, 0.5, "Boom", TOP),
	"уровень выше зон карты — как последняя"
)
check(
	ThrowRules.Distance(1e6, 0.5, "Boom", NAN) <= ThrowRules.Mark(2),
	"мусор вместо уровня — уровень 1"
)
check(
	ThrowRules.Distance(NAN, 0.5, "Boom", TOP) == ThrowRules.Distance(0, 0.5, "Boom", TOP),
	"мусор вместо силы — 0"
)
check(
	ThrowRules.Distance(100, 5, "Нет", TOP) == ThrowRules.Distance(100, 1, "Boom", TOP),
	"точность > 1 и чужой вид"
)

print("· глубина, удача и подсказка магазина")
do
	local a, b = ThrowRules.Mark(5), ThrowRules.Mark(6)
	local z0, f0 = ThrowRules.Landing(a)
	local z1, f1 = ThrowRules.Landing((a + b) / 2)
	local z2, f2 = ThrowRules.Landing(b - 1e-6)
	check(z0 == 5 and f0 == 0, "начало зоны — глубина 0")
	check(z1 == 5 and near(f1, 0.5, 1e-9), "середина зоны — глубина 0.5")
	check(z2 == 5 and f2 > 0.999, "у конца зоны — глубина почти 1")
	local zn, fn = ThrowRules.Landing(NAN)
	check(zn == 1 and fn == 0, "мусор вместо дальности — начало трассы")
	local ze, fe = ThrowRules.Landing(1e9)
	check(ze == TOP and fe == 1, "дальше конца карты — конец зоны 12")
end
check(
	ThrowRules.Luck(0) == 1 and ThrowRules.Luck(1) == 2 and near(ThrowRules.Luck(0.5), 1.5, 1e-9),
	"удача: ×1 … ×2"
)
check(
	ThrowRules.Luck(NAN) == 1 and ThrowRules.Luck(7) == 2 and ThrowRules.Luck(-3) == 1,
	"мусор и глубина вне 0…1"
)
check(
	ThrowRules.Luck(0, 1) == 1
		and near(ThrowRules.Luck(0, 2), 1.15, 1e-12)
		and near(ThrowRules.Luck(1, 3), 2.6, 1e-12)
		and ThrowRules.Luck(1, 4) == 3
		and ThrowRules.Luck(1, NAN) == 2
		and ThrowRules.Luck(1, 9) == 2,
	"удача ступени ×1 / ×1.15 / ×1.3 / ×1.5 (план, п. 4); мусор — ×1"
)
check(
	ThrowRules.SuggestLevel(0) == 1 and ThrowRules.SuggestLevel(34) == 1,
	"подсказка: в Свалке I — уровень 1"
)
check(
	ThrowRules.SuggestLevel(35) == 2 and ThrowRules.SuggestLevel(69) == 2 and ThrowRules.SuggestLevel(140) == 5,
	"подсказка: с порога — зона (Свалка II, Барахолка I)"
)
check(ThrowRules.SuggestLevel(5.6e11) == TOP, "подсказка: не дальше зон карты")

print("· шкала точности")
local P = Throw.Scale.Period
check(
	ThrowRules.ScalePosition(0, P) == 0 and near(ThrowRules.ScalePosition(P / 2, P), 1, 1e-9),
	"маркер: 0 → 1 за полпериода"
)
check(
	near(ThrowRules.ScalePosition(P / 4, P), 0.5, 1e-9) and near(ThrowRules.ScalePosition(P * 0.75, P), 0.5, 1e-9),
	"середина — дважды за период"
)
check(near(ThrowRules.ScalePosition(P * 7.25, P), 0.5, 1e-9), "маркер ходит по кругу")
check(near(ThrowRules.ScalePosition(0, P, 0.25), 0.5, 1e-9), "своё начало у каждого броска")
check(
	ThrowRules.ScalePosition(NAN, P) == 0 and ThrowRules.ScalePosition(1, 0) == 0,
	"мусор вместо времени и периода"
)
check(
	ThrowRules.Quality(1) == 1 and ThrowRules.Quality(1 - Throw.Scale.Perfect) == 1,
	"зона «идеально» — у верха шкалы"
)
check(ThrowRules.Quality(0) == 0 and ThrowRules.Quality(-1) == 0, "низ шкалы — 0")
check(ThrowRules.Quality(0.8) > ThrowRules.Quality(0.2) and ThrowRules.Quality(2) == 1, "выше — лучше")
check(
	ThrowRules.Quality(0.3) > ThrowRules.Quality(0.2) and ThrowRules.Quality(NAN) == 0,
	"к верху — лучше; мусор — 0"
)
check(
	ThrowRules.AccuracyMult(0) == 1 and near(ThrowRules.AccuracyMult(1), 1.18, 1e-9),
	"точность: ×1 … ×1.18"
)
check(
	near(ThrowRules.AccuracyMult(99), 1.18, 1e-9) and ThrowRules.AccuracyMult(NAN) == 1,
	"подделка качества — не больше идеала"
)
-- момент нажатия: задержка с потолком, будущее и мусор — «сейчас»
local now = 1000
check(
	ThrowRules.PressTime(now, now - 0.1) == now - 0.1,
	"нажатие 100 мс назад — принято как есть"
)
check(
	ThrowRules.PressTime(now, now - 5) == now - Throw.Scale.LagCap,
	"нажатие «5 с назад» — не раньше потолка задержки"
)
check(ThrowRules.PressTime(now, now + 3) == now, "нажатие «из будущего» — сейчас")
check(
	ThrowRules.PressTime(now, NAN) == now and ThrowRules.PressTime(now, "x") == now,
	"мусор вместо момента — сейчас"
)
do -- любой заявленный момент даёт точность не выше идеальной
	local best = 0
	for i = -200, 200 do
		local t = ThrowRules.PressTime(now, now + i / 50)
		best = math.max(best, ThrowRules.AccuracyMult(ThrowRules.Quality(ThrowRules.ScalePosition(t - 990, P, 0.3))))
	end
	check(
		best <= 1.18 + 1e-9,
		"подделка момента — не больше обычного идеального попадания"
	)
end

print("· шансы редкости существа и этажа")
local tiers = Progression.BossLoot.Tiers
for zone = 1, 10 do
	local tier
	for _, tr in tiers do
		if zone >= tr.from and zone <= tr.to then
			tier = tr.chances
		end
	end
	local w = ThrowRules.CreatureWeights(zone, 1)
	-- D101: редкостей 4 — доли D37 без Secret, нормированные заново
	local base = 0
	for _, rarity in Rarities.Order do
		base += tier[rarity]
	end
	local sum, same = 0, #w == #Rarities.Order
	for i, rarity in Rarities.Order do
		sum += w[i]
		same = same and near(w[i] * 100, tier[rarity] / base * 100, 1e-6)
	end
	check(
		near(sum, 1, 1e-9) and same,
		("зона %d без удачи — шансы D37 (4 редкости)"):format(zone)
	)
	local lucky = ThrowRules.CreatureWeights(zone, 2, "Mega")
	check(lucky[1] < w[1], ("зона %d: с удачей и Мегой Common реже"):format(zone))
	for i, rarity in Rarities.Order do
		check(
			(tier[rarity] == 0) == (lucky[i] == 0),
			("зона %d: удача и охота не открывают редкость %s"):format(zone, rarity)
		)
	end
end
check(
	ThrowRules.CreatureWeights(5, 0.2)[1] == ThrowRules.CreatureWeights(5, 1)[1],
	"удача меньше 1 не бывает"
)
check(
	ThrowRules.CreatureWeights(5, NAN)[1] == ThrowRules.CreatureWeights(5, 1)[1],
	"мусор вместо удачи — ×1"
)

print("· охота: Бум — фарм, Турбо и Мега поднимают верхние редкости")
do
	local c1 = ThrowRules.Hunt("Boom")
	local c2 = ThrowRules.Hunt("Turbo")
	local c3 = ThrowRules.Hunt("Mega")
	local c0 = ThrowRules.Hunt("Нет")
	check(c1 == 1, "Бум без охоты")
	check(c0 == 1, "чужой вид — как Бум")
	check(c3 > c2 and c2 > 1, "Мега сильнее Турбо, Турбо сильнее Бума")
	local boom, mega = ThrowRules.CreatureWeights(5, 1.5, "Boom"), ThrowRules.CreatureWeights(5, 1.5, "Mega")
	check(near(mega[4] / boom[4], c3 / (1 + boom[4] * (c3 - 1)), 1e-9), "Legendary у Меги: вес × охота")
	check(
		mega[1] < boom[1] and near(mega[2] / mega[1], boom[2] / boom[1], 1e-9),
		"нижние редкости между собой — как были"
	)
	local plain = ThrowRules.CreatureWeights(2, 1.5)
	check(
		near(ThrowRules.CreatureWeights(2, 1.5, "Mega")[1], plain[1], 1e-12),
		"в зоне без Legendary охота существ не меняет"
	)
	-- роли за монету (Турбо = 2 Бума, Мега = 3): доход за монету у Бума лучше (зона 5, середина зоны; этажей нет)
	local base = { 1115, 3615, 14784, 44352, 0 } -- Progression.CreatureIncome.ByBoss[5]
	local function value(kind: string): number
		local income = 0
		local cw = ThrowRules.CreatureWeights(5, 1.5, kind)
		for i in Rarities.Order do
			income += cw[i] * (base[i] or 0)
		end
		return income
	end
	local ib, it, im = value("Boom"), value("Turbo"), value("Mega")
	check(
		it / 2 < ib and im / 3 < it / 2,
		"доход за монету: Бум лучше Турбо, Турбо лучше Меги"
	)
	check(
		it > ib and im > it,
		"доход за бросок: Мега больше Турбо, Турбо больше Бума"
	)
end

print("· броски по случайным числам")
check(ThrowRules.RollCreature(1, 1, nil, 0) == "Common", "зона 1: с нуля — Common")
check(
	ThrowRules.RollCreature(1, 1, nil, 0.6999) == "Common" and ThrowRules.RollCreature(1, 1, nil, 0.7) == "Rare",
	"зона 1: Common до 70 %"
)
check(ThrowRules.RollCreature(1, 1, nil, 0.96) == "Epic", "зона 1: Epic")
check(
	ThrowRules.RollCreature(1, 1, "Mega", 0.999999) == "Epic",
	"зона 1: Легендарных нет даже на краю и с Мегой"
)
check(
	ThrowRules.RollCreature(1, 2, nil, 1) == "Epic" and ThrowRules.RollCreature(1, 1, nil, NAN) == "Common",
	"roll = 1 и мусор"
)
check(
	ThrowRules.RollCreature(9, 1, nil, 0.999) == "Legendary",
	"зона 9: на краю — Легендарный (Secret нет, D101)"
)
do
	local counts, n = {}, 200000
	math.randomseed(12345)
	local rnd = math.random
	for _ = 1, n do
		local r = ThrowRules.RollCreature(5, 1.5, "Turbo", rnd())
		counts[r] = (counts[r] or 0) + 1
	end
	local w = ThrowRules.CreatureWeights(5, 1.5, "Turbo")
	local ok = true
	for i, rarity in Rarities.Order do
		ok = ok and near((counts[rarity] or 0) / n, w[i], 0.004)
	end
	check(ok, "200 000 бросков сходятся с шансами")
	local bosses = 0
	for _ = 1, n do
		if ThrowRules.IsBoss(rnd()) then
			bosses += 1
		end
	end
	check(bosses > 40 and bosses < 130, ("босс 1 из 2 500: %d на 200 000"):format(bosses))
end
check(
	ThrowRules.IsBoss(0) and not ThrowRules.IsBoss(ThrowRules.BossChance(1)) and not ThrowRules.IsBoss(1 / 2000),
	"босс: граница шанса ступени I"
)
check(
	ThrowRules.OneIn(ThrowRules.BossChance(1)) == 2500
		and ThrowRules.OneIn(ThrowRules.BossChance(2)) == 1900
		and ThrowRules.OneIn(ThrowRules.BossChance(3)) == 1400
		and ThrowRules.OneIn(ThrowRules.BossChance(4)) == 1000
		and ThrowRules.BossChance(nil) == ThrowRules.BossChance(1)
		and ThrowRules.BossChance(NAN) == ThrowRules.BossChance(1),
	"шанс босса ступеней I–IV: 1 из 2 500 / 1 900 / 1 400 / 1 000 (план, п. 4); мусор — I"
)
check(ThrowRules.IsBoss(1 / 1200, 4) and not ThrowRules.IsBoss(1 / 1200, 3), "босс: ступень IV чаще III")
check(not ThrowRules.IsBoss(NAN) and not ThrowRules.IsBoss(-1), "босс: мусор")

print("· «1 из N»")
check(near(ThrowRules.Chance(5, 1, nil, "Legendary"), 0.05, 1e-9), "Legendary в зоне 5 — 5 %")
check(ThrowRules.OneIn(ThrowRules.Chance(5, 1, nil, "Legendary")) == 20, "Legendary в зоне 5 — 1 из 20")
do -- в коллекции зоны нет Rare и Epic — они выпадают как Common: веса складываются (D81, зона 1 — только Common)
	local w = ThrowRules.CreatureWeights(1, 1, nil)
	local merged = ThrowRules.Chance(1, 1, nil, "Common", { "Common", "Rare", "Epic" })
	check(
		near(merged, w[1] + w[2] + w[3], 1e-12),
		"откат редкости: веса Common, Rare, Epic складываются"
	)
	check(ThrowRules.Chance(1, 1, nil, "Common") == w[1], "без rolled — только своя редкость")
	check(ThrowRules.Chance(1, 1, nil, "Common", { "Нет" }) == 0, "rolled с мусором — 0")
end
check(
	ThrowRules.Chance(1, 1, "Mega", "Secret") == 0 and ThrowRules.OneIn(0) == math.huge,
	"закрытая редкость — шанса нет"
)
check(
	ThrowRules.Chance(5, 1, nil, "Нет") == 0 and ThrowRules.Chance(5, 1, nil, "Common", { "Нет" }) == 0,
	"чужие ключи"
)
check(ThrowRules.OneIn(1) == 1 and ThrowRules.OneIn(1 / 2500) == 2500 and ThrowRules.OneIn(NAN) == math.huge, "OneIn")
do
	local sum = 0
	for _, rarity in Rarities.Order do
		sum += ThrowRules.Chance(8, 1.7, "Mega", rarity)
	end
	check(near(sum, 1, 1e-9), "шансы всех редкостей в сумме 100 %")
end

print("· ступени биома и Легендарные Свалки (D76, D82 п.6, D83 п.2, D86)")
do
	local rule = Throw.StageLegendary[1]
	check(
		rule ~= nil and rule.stage == 4 and rule.weight == 0.354 and rule.chance == nil,
		"Свалка: Легендарные — ступень IV (зона 4), вес 0.354 среди редкостей"
	)
	check(
		Throw.StageStrength == nil and ThrowRules.LevelReach == nil and ThrowRules.Stage == nil,
		"ступени по глубине убраны (D86)"
	)
	-- зона трассы = ступень: Свалка II–IV — зоны 2–4 со своими порогами 35 / 70 / 105 (D76)
	for k = 2, 4 do
		local s = Progression.ZoneStrength[k]
		local zone = ThrowRules.Landing(ThrowRules.Distance(s, 0, "Boom", 4), 4)
		local below = ThrowRules.Landing(ThrowRules.Distance(s - 1, 0, "Boom", 4), 4)
		check(
			s == ({ 35, 70, 105 })[k - 1] and zone == k and below == k - 1 and ThrowRules.StageOf(zone) == k,
			("сила %d — Свалка %d (зона %d), на единицу меньше — %d"):format(
				s,
				k,
				k,
				k - 1
			)
		)
	end
	-- D83 п.1 стал правилом D75: Ловибум уровня 1 — только Свалка I при любой силе, нажатии и виде
	for _, kind in { "Boom", "Turbo", "Mega" } do
		for _, s in { 35, 105, 139, 1e6 } do
			local zone, depth = ThrowRules.Landing(ThrowRules.Distance(s, 1, kind, 1), 1)
			check(
				zone == 1 and depth <= 1,
				("уровень 1, %s, сила %g, «Идеально!» — Свалка I (зона %d, глубина %.4f)"):format(
					kind,
					s,
					zone,
					depth
				)
			)
		end
	end

	local L = table.find(Rarities.Order, "Legendary")
	-- вес среди редкостей: 70 / 25 / 5 биома 1 и вес Легендарных, у всех × удача^(Power × ранг) и охота
	local function expected(luck: number, kind: string): number
		local sp = luck ^ Throw.Luck.Power
		local h = Throw.KindHunt[kind].creature
		local w = { 70, 25 * sp, 5 * sp ^ 2, Throw.StageLegendary[1].weight * sp ^ 3 * h }
		return w[4] / (w[1] + w[2] + w[3] + w[4])
	end
	for _, kind in { "Boom", "Turbo", "Mega" } do
		for _, luck in { 1.5, 2.2, 3 } do -- удача Свалки IV: (1 … 2) × 1.5
			local w4 = ThrowRules.CreatureWeights(1, luck, kind, 4)
			local plain = ThrowRules.CreatureWeights(1, luck, kind)
			local sum = 0
			for _, x in w4 do
				sum += x
			end
			check(
				near(w4[L], expected(luck, kind), 1e-12) and near(sum, 1, 1e-12) and w4[5] == nil,
				("Свалка IV, %s, удача ×%.2f: Легендарные %.3f %%"):format(
					kind,
					luck,
					w4[L] * 100
				)
			)
			check(
				near(w4[2] / w4[1], plain[2] / plain[1], 1e-12) and near(w4[3] / w4[1], plain[3] / plain[1], 1e-12),
				("Свалка IV, %s: Common, Rare и Epic — в прежних пропорциях"):format(kind)
			)
		end
	end
	do -- в среднем по глубине Свалки IV (зона 4, удача × StageLuck[4]) у Бума ≈ 1 % (D83 п.2), у Турбо и Меги больше
		local avg = { Boom = 0, Turbo = 0, Mega = 0 }
		for kind in avg do
			for i = 0, 100 do
				avg[kind] += ThrowRules.CreatureWeights(1, ThrowRules.Luck(i / 100, 4), kind, 4)[L] / 101
			end
		end
		check(
			near(avg.Boom, 0.01, 0.0002) and near(avg.Turbo, 0.0139, 0.0003) and near(avg.Mega, 0.0174, 0.0003),
			("Свалка IV в среднем: Бум %.3f %%, Турбо %.3f %%, Мега %.3f %% (D83 п.2: 1.00 / 1.39 / 1.74)"):format(
				avg.Boom * 100,
				avg.Turbo * 100,
				avg.Mega * 100
			)
		)
	end
	for stage = 1, 3 do
		check(
			ThrowRules.CreatureWeights(1, 2, "Mega", stage)[L] == 0,
			("Свалка %d: Легендарных нет даже у Меги на краю"):format(stage)
		)
	end
	check(
		ThrowRules.CreatureWeights(1, 2, "Mega")[L] == 0,
		"без ступени — ступень I: Легендарных нет"
	)
	do -- в других биомах ступень шансы не меняет
		local same = true
		for biome = 4, 10 do
			local a, b =
				ThrowRules.CreatureWeights(biome, 1.5, "Turbo", 4), ThrowRules.CreatureWeights(biome, 1.5, "Turbo")
			for i in a do
				same = same and a[i] == b[i]
			end
		end
		check(same, "биомы 4–10: ступень шансы не меняет")
	end
	for biome = 2, 3 do -- D97 п.4, D113 п.6: биомы 2 и 3 — как Свалка: Легендарные только на ступени IV, ≈ 1 % у Бума
		local rule2 = Throw.StageLegendary[biome]
		check(
			rule2 ~= nil and rule2.stage == 4 and rule2.weight == Throw.StageLegendary[1].weight,
			("биом %d: Легендарные — ступень IV (зона %d), вес как у Свалки"):format(
				biome,
				biome * 4
			)
		)
		local avg = { Boom = 0, Turbo = 0, Mega = 0 }
		for kind in avg do
			for i = 0, 100 do
				avg[kind] += ThrowRules.CreatureWeights(biome, ThrowRules.Luck(i / 100, 4), kind, 4)[L] / 101
			end
		end
		check(
			near(avg.Boom, 0.01, 0.0002) and near(avg.Turbo, 0.0139, 0.0003) and near(avg.Mega, 0.0174, 0.0003),
			("биом %d, ступень IV в среднем: Бум %.3f %%, Турбо %.3f %%, Мега %.3f %%"):format(
				biome,
				avg.Boom * 100,
				avg.Turbo * 100,
				avg.Mega * 100
			)
		)
		local none = true
		for stage = 1, 3 do
			none = none and ThrowRules.CreatureWeights(biome, 2, "Mega", stage)[L] == 0
		end
		check(
			none and ThrowRules.CreatureWeights(biome, 2, "Mega")[L] == 0,
			("биом %d, ступени I–III: Легендарных нет даже у Меги"):format(biome)
		)
	end
	check(
		ThrowRules.RollCreature(1, 2, nil, 0.995, 4) == "Legendary"
			and ThrowRules.RollCreature(1, 2, nil, 0.985, 4) ~= "Legendary"
			and ThrowRules.RollCreature(1, 2, nil, 0.995, 3) == "Epic",
		"бросок: Legendary — только на Свалке IV, верхний ≈ 1 %"
	)
	-- середина Свалки IV: удача (1 + 0.5) × 1.5 = ×2.25 — «1 из N» Легендарного ≈ 1 из 100
	do
		local boom = ThrowRules.OneIn(ThrowRules.Chance(1, 2.25, "Boom", "Legendary", nil, 4))
		local mega = ThrowRules.OneIn(ThrowRules.Chance(1, 2.25, "Mega", "Legendary", nil, 4))
		check(
			boom >= 97
				and boom <= 103
				and mega < boom * 0.6
				and ThrowRules.Chance(1, 2.25, "Boom", "Legendary", nil, 3) == 0,
			("«1 из N» Легендарного Свалки: 1 из %d у Бума, 1 из %d у Меги, на Свалке III — нет"):format(
				boom,
				mega
			)
		)
	end
	-- пока в коллекции Свалки только Common: Rare, Epic и Legendary выпадают как Common — «1 из N» = 1
	local all = { "Common", "Rare", "Epic", "Legendary" }
	check(
		near(ThrowRules.Chance(1, 2.25, "Mega", "Common", all, 4), 1, 1e-12),
		"откат редкости на Свалке IV: Common — все броски"
	)
	local sum = 0
	for _, rarity in Rarities.Order do
		sum += ThrowRules.Chance(1, 2.25, "Turbo", rarity, nil, 4)
	end
	check(near(sum, 1, 1e-9), "Свалка IV: шансы всех редкостей в сумме 100 %")
	local n, hits = 200000, 0
	math.randomseed(4242)
	for _ = 1, n do
		if ThrowRules.RollCreature(1, 2.25, "Boom", math.random(), 4) == "Legendary" then
			hits += 1
		end
	end
	check(
		hits > n * 0.009 and hits < n * 0.011,
		("200 000 бросков Бума на Свалке IV: Легендарных %d"):format(hits)
	)
end

print("· доход, босс, продажа")
check(#Throw.IncomeK == 10, "калибровка дохода — на 10 зон")
for zone = 1, 10 do
	local k = Throw.IncomeK[zone]
	check(k > 0 and k <= 1.2, ("IncomeK зоны %d в пределах"):format(zone))
	check(
		near(ThrowRules.RarityIncome(zone, "Rare"), ThrowRules.RarityBase(zone, "Rare") * k, 1e-9),
		("доход особи = средний редкости × калибровка зоны %d"):format(zone)
	)
	if zone > 1 then
		-- следующая зона выгоднее прошлой: каталог растёт в Growth раз за зону
		local growth = Progression.CreatureIncome.Growth
		check(k * growth > Throw.IncomeK[zone - 1], ("зона %d выгоднее зоны %d"):format(zone, zone - 1))
		check(
			ThrowRules.BossIncome(zone) > ThrowRules.BossIncome(zone - 1),
			("босс зоны %d доходнее прошлого"):format(zone)
		)
	end
end
check(near(ThrowRules.LegendaryBase(4), 13860, 1e-6), "Легендарное зоны 4 — из D56")
check(
	near(ThrowRules.LegendaryBase(1), 521.25, 1e-9),
	"Легендарное зоны 1 — закреплено D81 (521.25)"
)
check(
	near(ThrowRules.BossIncome(1), 521.25 * Throw.Boss.IncomeMult * (Throw.IncomeK[1] or 1), 1e-6),
	"босс зоны 1 на крыше — от закреплённых 521.25 (D81)"
)
check(ThrowRules.LegendaryBase(3) > ThrowRules.LegendaryBase(2), "зоны 2–3: 3 × Эпическое")
check(
	near(ThrowRules.BossIncome(4), 13860 * Throw.Boss.IncomeMult * Throw.IncomeK[4], 1e-6),
	"босс = Легендарное своей зоны × Throw.Boss.IncomeMult (прежний «на Золотом этаже»)"
)

print("· «Лучший для тебя» в магазине (D87 п.2)")
do
	local function price(level: number, kind: string): number?
		local mult = ({ Boom = 1, Turbo = 2, Mega = 3 })[kind]
		return if level <= 12 then 1000 * level * mult else nil
	end
	local l0, k0 = ThrowRules.BestBuy(0, 0, price)
	check(l0 == 1 and k0 == "Boom", ("новичок без денег: %d %s"):format(l0, k0))
	local l1, k1 = ThrowRules.BestBuy(0, 1e12, price)
	check(k1 == "Mega" and l1 >= 1, ("с деньгами — Мега: %d %s"):format(l1, k1))
	local s = 139
	local boomLevel = ThrowRules.SuggestLevel(s)
	local lm = ThrowRules.BestBuy(s, 1e12, price)
	check(lm >= boomLevel, "Мега добивает не ближе Бума")
	local lt, kt = ThrowRules.BestBuy(s, price(lm, "Mega") - 1, price)
	check(kt ~= "Mega", ("Мега не по карману — вид ниже: %s"):format(kt))
	local lb, kb = ThrowRules.BestBuy(s, 1, price)
	check(lb == boomLevel and kb == "Boom", "ни на что не хватает — Бум своего уровня")
	local lz, kz = ThrowRules.BestBuy(1e15, 1e15, price)
	check(
		lz == ThrowRules.Zones and kz == "Mega",
		("сильный — последняя зона карты: %d %s"):format(lz, kz)
	)
	check(lt >= 1, "уровень в пределах")
end

print("· доли видов по зонам (D110 п. 2, D113 п. 5)")
do
	local want = { -- зона: свои виды, их общая доля, всего видов
		{ 6, 1, 6 },
		{ 3, 0.5, 9 },
		{ 3, 0.5, 12 },
		{ 3, 3 / 7, 15 },
		{ 1, 0.5, 4 },
		{ 0, 0, 4 },
		{ 1, 0.5, 4 },
		{ 2, 0.5, 4 },
		{ 1, 0.5, 3 },
		{ 1, 0.5, 3 },
		{ 0, 0, 3 },
		{ 1, 0.5, 3 },
	}
	for zone, row in want do
		local own, share, sum, seen = 0, 0, 0, {}
		for _, item in ThrowRules.Pool(zone) do
			local def = Items[item.id]
			sum += item.weight
			seen[item.id] = true
			if def.stage == ThrowRules.StageOf(zone) then
				own += 1
				share += item.weight
			end
			check(
				def.boss == ThrowRules.Biome(zone),
				("зона %d: %s — чужой четвёрки"):format(zone, item.id)
			)
		end
		check(
			own == row[1] and near(share, row[2], 1e-9) and near(sum, 1, 1e-9) and #ThrowRules.Pool(zone) == row[3],
			("зона %d: своих %d (%.0f %%), всего %d"):format(
				zone,
				own,
				share * 100,
				#ThrowRules.Pool(zone)
			)
		)
		-- розыгрыш: частоты по равномерной сетке — доли набора; края не выходят за список
		local hits = {}
		for i = 0, 9999 do
			local id = ThrowRules.RollItem(zone, i / 10000)
			hits[id] = (hits[id] or 0) + 1
		end
		for _, item in ThrowRules.Pool(zone) do
			check(
				near((hits[item.id] or 0) / 10000, item.weight, 2e-4),
				("зона %d: доля %s"):format(zone, item.id)
			)
		end
		check(
			seen[ThrowRules.RollItem(zone, 1)] and seen[ThrowRules.RollItem(zone, 5)],
			"край розыгрыша — из списка"
		)
	end
	for zone = 13, 40 do
		check(
			#ThrowRules.Pool(zone) == 0 and ThrowRules.RollItem(zone, 0.5) == nil,
			("зона %d пока пуста"):format(zone)
		)
	end
end

print("· зона 4: все 15 видов биома 1 (D113 п. 5)")
do
	local FOUR, ROLLS = 4, 10000
	local OWN = { Z4MushroomToad = true, Z4StumpChomper = true, Z4SporeWolf = true }
	local INCOME = 4761.41 -- средний доход особи, монет в минуту: от набора видов не зависит (D100), до пня и волка — тот же
	local biome, stage = ThrowRules.Biome(FOUR), ThrowRules.StageOf(FOUR)
	local weights = ThrowRules.CreatureWeights(biome, ThrowRules.Luck(0.5, stage), "Boom", stage) -- Бум, середина зоны
	-- настоящие случайные числа (с зерном — итог повторяется): 10 000 розыгрышей вида
	local rng, hits = uniform(20261220), {}
	for _ = 1, ROLLS do
		local id = ThrowRules.RollItem(FOUR, rng())
		hits[id] = (hits[id] or 0) + 1
	end
	local mean, kinds = 0, 0
	for _, item in ThrowRules.Pool(FOUR) do
		local want = if OWN[item.id] then 1 / 7 else 1 / 21
		local got = (hits[item.id] or 0) / ROLLS
		kinds += 1
		check(
			near(item.weight, want, 1e-9) and near(got, want, 0.015),
			("%s: доля %.1f %%, выпало %.1f %%"):format(item.id, item.weight * 100, got * 100)
		)
		print(("  %-22s %5.2f %%, выпало %5.2f %%"):format(item.id, item.weight * 100, got * 100))
		for i, rarity in Rarities.Order do
			mean += item.weight * weights[i] * ThrowRules.ItemIncome(item.id, rarity, stage) * 60
		end
	end
	check(kinds == 15, ("ловятся все 15 видов (%d)"):format(kinds))
	check(
		near(mean, INCOME, 0.01),
		("средний доход зоны 4 — %.2f монет в минуту"):format(mean)
	)
	print(("  средний доход %.2f монет/мин"):format(mean))
end

print("· зоны 5–8: вепрь и носорог в поимке (владелец 2026-12-22)")
do
	local BOAR, STAG, WHALE, RHINO = "Z5PeppermintBoar", "Z7CloudStag", "Z8CloudWhale", "Z8FrosthornRhino"
	local HALF, SIXTH, FOURTH = 1 / 2, 1 / 6, 1 / 4
	local want = {
		[5] = { [BOAR] = HALF, [STAG] = SIXTH, [WHALE] = SIXTH, [RHINO] = SIXTH },
		[6] = { [BOAR] = FOURTH, [STAG] = FOURTH, [WHALE] = FOURTH, [RHINO] = FOURTH },
		[7] = { [STAG] = HALF, [BOAR] = SIXTH, [WHALE] = SIXTH, [RHINO] = SIXTH },
		[8] = { [BOAR] = FOURTH, [STAG] = FOURTH, [WHALE] = FOURTH, [RHINO] = FOURTH },
	}
	for zone = 5, 8 do
		local row, kinds = {}, 0
		local stage = ThrowRules.StageOf(zone)
		for _, item in ThrowRules.Pool(zone) do
			kinds += 1
			check(
				near(item.weight, want[zone][item.id] or 0, 1e-9),
				("зона %d: доля %s — %.1f %%"):format(zone, item.id, item.weight * 100)
			)
			-- доход особи — по редкости и ступени, а не по виду (целые монеты): средний доход зоны от набора не зависит
			for _, rarity in Rarities.Order do
				local base = ThrowRules.RarityIncome(ThrowRules.Biome(zone), rarity, stage)
				check(
					ThrowRules.ItemIncome(item.id, rarity, stage) == math.max(1, math.floor(base + 0.5)),
					("зона %d: доход %s %s — как у зоны"):format(zone, item.id, rarity)
				)
			end
			table.insert(row, ("%s %.1f %%"):format(item.id, item.weight * 100))
		end
		check(kinds == 4, ("зона %d: ловятся четверо (%d)"):format(zone, kinds))
		print(("  зона %d: %s"):format(zone, table.concat(row, ", ")))
	end
end

print("· доход ступени (D76 §3, D87 п.1)")
do
	local function common(b: number): number
		return Progression.CreatureIncome.ByBoss[b].Common
	end
	local steps = {}
	for b = 1, 10 do
		local r = ThrowRules.IncomeStep(b)
		table.insert(steps, ("%d:%.3f"):format(b, r))
		check(r >= 1 and r < 10, ("шаг дохода биома %d в пределах (%.3f)"):format(b, r))
		check(
			ThrowRules.StageIncome(b, 1) == 1 and ThrowRules.StageIncome(b, nil) == 1,
			("ступень I биома %d — ×1"):format(b)
		)
		for stage = 2, 4 do
			check(
				near(ThrowRules.StageIncome(b, stage), r ^ ((stage - 1) / 5), 1e-12),
				("ступень %d биома %d — r^(%d/5)"):format(stage, b, stage - 1)
			)
			check(
				r == 1 or ThrowRules.StageIncome(b, stage) > ThrowRules.StageIncome(b, stage - 1),
				("ступень %d биома %d доходнее ступени %d"):format(stage, b, stage - 1)
			)
		end
		check(
			ThrowRules.StageIncome(b, 9) == ThrowRules.StageIncome(b, 4),
			"ступень больше IV — как IV"
		)
		check(
			near(
				ThrowRules.RarityIncome(b, "Rare", 3),
				ThrowRules.RarityIncome(b, "Rare") * ThrowRules.StageIncome(b, 3),
				1e-9
			),
			("доход ступени III биома %d = доход биома × множитель ступени"):format(
				b
			)
		)
		if b < 10 then
			local iv = common(b) * Throw.IncomeK[b] * ThrowRules.StageIncome(b, 4)
			local nextI = common(b + 1) * Throw.IncomeK[b + 1]
			check(
				iv < nextI,
				("ступень IV биома %d (%.1f) ниже ступени I биома %d (%.1f)"):format(
					b,
					iv,
					b + 1,
					nextI
				)
			)
		end
	end
	print("  шаг r по биомам: " .. table.concat(steps, " "))
	check(
		near(ThrowRules.BossIncome(4, 4), ThrowRules.BossIncome(4) * ThrowRules.IncomeStep(4) ^ 0.6, 1e-9),
		"босс на крыше — от своей ступени"
	)
end

check(
	ThrowRules.SellPrice(100) == 100 * Throw.SellSeconds and ThrowRules.SellPrice(0) == 1,
	"продажа: секунды дохода, не меньше 1"
)
check(ThrowRules.SellPrice(NAN) == 1 and ThrowRules.SellPrice(-5) == 1, "продажа: мусор")

print("· авто-продажа")
local filter = { creature = "Rare", duplicates = true }
check(
	ThrowRules.AutoSell(filter, "Common", false) and ThrowRules.AutoSell(filter, "Rare", false),
	"фильтр: редкость особи не выше порога — продать"
)
check(
	not ThrowRules.AutoSell(filter, "Epic", false),
	"фильтр: редкость особи выше порога — оставить"
)
check(
	ThrowRules.AutoSell(filter, "Legendary", true),
	"повтор «Уже есть» продаётся, если включено"
)
check(
	not ThrowRules.AutoSell({ duplicates = false }, "Legendary", true),
	"повтор не продаётся, если выключено"
)
check(
	not ThrowRules.AutoSell(nil, "Common", true) and not ThrowRules.AutoSell({}, "Common", false),
	"без фильтра — ничего"
)
check(
	not ThrowRules.AutoSell({ creature = "Нет" }, "Common", false),
	"чужой ключ в фильтре — ничего"
)
check(
	ThrowRules.AutoSell({ creature = "Legendary" }, "Secret", false),
	"Secret старых записей — как Легендарный"
)

print("· доход особи (D100): по редкости и биому, вид не важен")
do
	local P = Progression.CreatureIncome
	check(near(ThrowRules.RarityBase(4, "Rare"), 1130, 1e-9), "биом 4, Редкий — 1130 (D56)")
	check(
		near(ThrowRules.RarityBase(4, "Legendary"), ThrowRules.LegendaryBase(4), 1e-9),
		"Легендарный = LegendaryBase"
	)
	check(
		near(ThrowRules.RarityBase(4, "Secret"), ThrowRules.RarityBase(4, "Legendary"), 1e-9),
		"Secret = Легендарный"
	)
	check(
		near(ThrowRules.RarityBase(4, "Нет"), ThrowRules.RarityBase(4, "Common"), 1e-9),
		"мусор = Обычный"
	)
	-- D113 п. 7: средние биомов 1–3 закреплены числами (средние прежних коллекций) — доход от видов не зависит
	for b, want in
		{
			{ 13.6667, 44.1111, 174, 521.25 },
			{ 37.5833, 126.2222, 455, 533.3333 },
			{ 108.9167, 353, 1443.75, 4331.25 },
		}
	do
		for i, rarity in Rarities.Order do
			check(
				near(ThrowRules.RarityBase(b, rarity), want[i], 1e-3),
				("биом %d, %s — %.4f закреплено"):format(b, rarity, want[i])
			)
		end
	end
	for b = 1, 10 do
		local prev = 0
		local up = true
		for _, rarity in Rarities.Order do
			local v = ThrowRules.RarityBase(b, rarity)
			up = up and v > prev
			prev = v
		end
		check(up, ("биом %d: доход растёт с редкостью"):format(b))
		check(
			near(
				ThrowRules.RarityIncome(b, "Epic", 3),
				ThrowRules.RarityBase(b, "Epic") * (Throw.IncomeK[b] or 1) * ThrowRules.StageIncome(b, 3),
				1e-6
			),
			("биом %d: доход = среднее редкости × K × ступень"):format(b)
		)
	end
	check(
		ThrowRules.RarityIncome(10, "Common") > ThrowRules.RarityIncome(5, "Legendary"),
		"Обычный последней зоны дороже Легендарного средней (владелец)"
	)
	-- доход босса — прежнее значение «Легендарный на Золотом этаже»
	for _, b in { 1, 4, 7 } do
		check(
			near(
				ThrowRules.BossIncome(b, 2),
				ThrowRules.LegendaryBase(b) * Throw.Boss.IncomeMult * Throw.IncomeK[b] * ThrowRules.StageIncome(b, 2),
				1e-6 * ThrowRules.BossIncome(b, 2)
			),
			("биом %d: доход босса прежний"):format(b)
		)
	end
	check(P.Growth > 1, "Growth для пропусков каталога")
end

print("· разброс точки падения (владелец 2026-12-02)")
do
	local S = Throw.Scatter
	local lo = ThrowRules.Scatter(0, 0, 0, 0, 0)
	local hi = ThrowRules.Scatter(1, 1, 1, 1, 1)
	check(math.abs(lo.side + S.Side) < 1e-9 and math.abs(hi.side - S.Side) < 1e-9, "поперёк — ±Side")
	check(math.abs(lo.arc - (1 - S.Arc)) < 1e-9 and math.abs(hi.arc - (1 + S.Arc)) < 1e-9, "дуга — ±Arc")
	check(lo.roll == S.Roll[1] and hi.roll == S.Roll[2], "откат — Roll")
	check(lo.bounce == S.Bounce[1] and hi.bounce == S.Bounce[2], "отскок — Bounce")
	check(
		S.Side <= 0.7 and S.Arc <= 0.15 and S.Roll[1] >= 0.5 and S.Roll[2] <= 3,
		"в пределах заказа владельца"
	)
	local mid = ThrowRules.Scatter(0 / 0, "x" :: any, nil :: any, math.huge, -1)
	check(mid.side == 0 and mid.arc == 1 and mid.bounce >= S.Bounce[1], "мусор — середина")
	-- откат вглубь (angle 0) прибавляет глубину, назад (π) — убавляет; поперёк — не дальше края разброса
	local x, dx, dz, d = ThrowRules.Rest(0, 0.5, ZL, 24, 3, 0)
	check(x == 0 and math.abs(dx) < 1e-9 and math.abs(dz + 3) < 1e-9, "откат вглубь: −Z на 3")
	check(math.abs(d - (0.5 + 3 / ZL)) < 1e-9, "глубина места покоя — после отката")
	local _, _, _, back = ThrowRules.Rest(0, 0.5, ZL, 24, 3, math.pi)
	check(math.abs(back - (0.5 - 3 / ZL)) < 1e-9, "откат назад — меньше глубина")
	local x2, dx2 = ThrowRules.Rest(23, 0.5, ZL, 24, 3, math.pi / 2)
	check(x2 == 24 and math.abs(dx2 - 1) < 1e-9, "поперёк — не дальше края разброса")
	local _, _, dz3, edge = ThrowRules.Rest(0, 1, ZL, 24, 3, 0)
	check(edge == 1 and math.abs(dz3) < 1e-9, "у конца зоны глубже 1 не катится")
	-- 10 бросков с одной силой — 10 разных мест покоя
	local seen, distinct = {}, 0
	local seed = 7
	local rnd = {
		NextNumber = function(_self): number -- своё зерно: в Lune нет Random
			seed = (seed * 1103515245 + 12345) % 2147483648
			return seed / 2147483648
		end,
	}
	for _ = 1, 10 do
		local sc =
			ThrowRules.Scatter(rnd:NextNumber(), rnd:NextNumber(), rnd:NextNumber(), rnd:NextNumber(), rnd:NextNumber())
		local zone, depth = ThrowRules.Landing(ThrowRules.Distance(0, rnd:NextNumber(), "Boom", 1), 1)
		local rx, _, _, rd = ThrowRules.Rest(sc.side * 40, depth, ZL, S.Side * 40, sc.roll, sc.angle)
		local key = ("%d:%.1f:%.1f"):format(zone, rx, rd * ZL)
		if not seen[key] then
			seen[key] = true
			distinct += 1
		end
	end
	check(distinct == 10, "10 бросков — 10 разных мест, а не " .. distinct)
end

print(
	"D104 п.10: Ловибум уровня 1 — только Свалка I (DESIGN стр. 103, бесплатный Бум D103)"
)
do
	local z2 = Progression.ZoneStrength[2]
	local strengths = { 0, 1, 5, z2 - 1, z2, z2 * 10, 1e6, GameConfig.Gym.MaxStrength, -5, 0 / 0 }
	local bad = {}
	for _, s in strengths do
		for _, q in { 0, 0.25, 0.5, 0.75, 1 } do
			for _, kind in { "Boom", "Turbo", "Mega" } do
				local d = ThrowRules.Distance(s, q, kind, 1)
				local zone, depth = ThrowRules.Landing(d, 1)
				if zone ~= 1 or depth < 0 or depth > 1 or d > ThrowRules.Mark(2) then
					table.insert(bad, ("%s/%s/%s → зона %d"):format(tostring(s), q, kind, zone))
				end
			end
		end
	end
	check(
		#bad == 0,
		"уровень 1 при любой силе, заряде и виде — зона 1: "
			.. table.concat(bad, "; ")
	)
	-- сила 0: не «недолёт» — дальность больше нуля, зона 1, глубина внутри зоны при любом заряде
	local zeroOk = true
	for _, q in { 0, 0.1, 0.5, 0.9, 1 } do
		local d = ThrowRules.Distance(0, q, "Boom", 1)
		local zone, depth = ThrowRules.Landing(d, 1)
		zeroOk = zeroOk and d > 0 and zone == 1 and depth > 0 and depth < 1
	end
	check(
		zeroOk,
		"сила 0, любой заряд — внутри Свалки I (не у начала и не за концом)"
	)
	check(
		ThrowRules.Mark(2) > ThrowRules.Metres(0) * ThrowRules.AccuracyMult(1),
		"полный заряд с силой 0 — не до конца зоны 1"
	)
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
