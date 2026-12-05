--!nocheck
-- Проверка правил «броска вдаль» (D75) без Roblox Studio: отметки зон (сила босса N гарантирует зону N), потолок по
-- уровню Ловибума, глубина и удача, шкала точности на времени сервера (задержка с потолком, подделка момента), шансы
-- редкости существа и этажа (без удачи — D37 и D74, с удачей — сдвиг вверх), «1 из N», доход с калибровкой зоны, доход
-- босса, продажа, запрет одинаковых этажей и фильтр авто-продажи, защита от мусора на входе; ступени биома и
-- Легендарные Свалки только на Свалке IV (D82 п.6).
-- Запуск из корня репозитория: lune run scripts/lune/check_throw_rules.luau.

local process = require("@lune/process")

local Env = require("./env")

local FloorRarity = Env.Require("ReplicatedStorage.Shared.Config.FloorRarity")
local Progression = Env.Require("ReplicatedStorage.Shared.Config.Progression")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local FloorRules = Env.Require("ReplicatedStorage.Shared.FloorRules")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")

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

print("· трасса")
local marks = { 0, 34, 58, 197, 413, 758, 1316, 2698, 5351, 8651 } -- docs/D75_PLAN.md
for zone = 1, 10 do
	check(
		near(ThrowRules.Mark(zone), marks[zone], 1),
		("отметка зоны %d: %.1f"):format(zone, ThrowRules.Mark(zone))
	)
	check(ThrowRules.Mark(zone + 1) > ThrowRules.Mark(zone), ("отметки растут: зона %d"):format(zone))
end
check(
	ThrowRules.Mark(11) == Throw.EndMark and Throw.EndMark > ThrowRules.Mark(10),
	"конец трассы дальше зоны 10"
)
check(ThrowRules.Zones == 10, "зон 10")
for zone = 2, 10 do
	local s = Progression.Bosses[zone]
	local z = ThrowRules.Landing(ThrowRules.Distance(s, 0, "Boom", 10))
	check(
		z == zone,
		("сила босса %d гарантирует зону %d при худшем нажатии (вышла %d)"):format(
			zone,
			zone,
			z
		)
	)
	local below = ThrowRules.Landing(ThrowRules.Distance(s * 0.3, 1, "Mega", 10))
	check(
		below == zone - 1,
		("сила в 0.3 порога зоны %d: и лучший бросок не долетает (%d)"):format(
			zone,
			below
		)
	)
end
check(ThrowRules.Landing(ThrowRules.Distance(0, 0, "Boom", 10)) == 1, "новичок — зона 1")
-- лучший бросок: +18 % × Мега = ×1.32 дальности
check(
	near(ThrowRules.Distance(1e6, 1, "Mega", 10) / ThrowRules.Distance(1e6, 0, "Boom", 10), 1.18 * 1.12, 1e-9),
	"×1.32"
)
check(
	near(ThrowRules.Distance(1e6, 1, "Turbo", 10) / ThrowRules.Distance(1e6, 1, "Boom", 10), 1.06, 1e-9),
	"Турбо +6 %"
)

print("· потолок по уровню Ловибума")
for level = 1, 10 do
	local d = ThrowRules.Distance(1e15, 1, "Mega", level)
	local zone, depth = ThrowRules.Landing(d, level)
	local reach = ThrowRules.LevelReach(level, level) -- уровень 1 — конец Свалки I (D83 п.1), остальные — конец зоны
	local from, to = ThrowRules.Mark(level), ThrowRules.Mark(level + 1)
	check(
		near(d, from + (to - from) * reach, 1e-9) and (level == 1) == (reach < 1),
		("уровень %d не летит дальше предела своей зоны (глубина %.4f)"):format(
			level,
			reach
		)
	)
	check(
		zone == level and near(depth, reach, 1e-9),
		("уровень %d: упёрся в предел своей зоны — зона %d, глубина %.4f"):format(
			level,
			level,
			reach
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
	ThrowRules.Distance(1e15, 1, "Mega", 10) == Throw.EndMark,
	"самый дальний бросок — конец трассы"
)
check(
	ThrowRules.Distance(1e6, 0.5, "Boom", 99) == ThrowRules.Distance(1e6, 0.5, "Boom", 10),
	"уровень выше 10 — как 10"
)
check(
	ThrowRules.Distance(1e6, 0.5, "Boom", NAN) <= ThrowRules.Mark(2),
	"мусор вместо уровня — уровень 1"
)
check(
	ThrowRules.Distance(NAN, 0.5, "Boom", 10) == ThrowRules.Distance(0, 0.5, "Boom", 10),
	"мусор вместо силы — 0"
)
check(
	ThrowRules.Distance(1e6, 5, "Нет", 10) == ThrowRules.Distance(1e6, 1, "Boom", 10),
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
	check(ze == 10 and fe == 1, "дальше конца трассы — конец зоны 10")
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
	ThrowRules.SuggestLevel(0) == 1 and ThrowRules.SuggestLevel(34) == 1,
	"подсказка: в Свалке I — уровень 1"
)
check(
	ThrowRules.SuggestLevel(35) == 2 and ThrowRules.SuggestLevel(139) == 2,
	"подсказка: дальше Свалки I — уровень 2 (D83 п.1, предел уровня 1)"
)
check(
	ThrowRules.SuggestLevel(140) == 2 and ThrowRules.SuggestLevel(5.6e11) == 10,
	"подсказка: с порога — зона"
)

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
	local sum, same = 0, true
	for i, rarity in Rarities.Order do
		sum += w[i]
		same = same and near(w[i] * 100, tier[rarity], 1e-6)
	end
	check(near(sum, 1, 1e-9) and same, ("зона %d без удачи — шансы D37"):format(zone))
	local lucky = ThrowRules.CreatureWeights(zone, 2, "Mega")
	check(lucky[1] < w[1], ("зона %d: с удачей и Мегой Common реже"):format(zone))
	for i, rarity in Rarities.Order do
		check(
			(tier[rarity] == 0) == (lucky[i] == 0),
			("зона %d: удача и охота не открывают редкость %s"):format(zone, rarity)
		)
	end
end
for _, rarity in Rarities.Order do
	local a, b = ThrowRules.FloorWeights(rarity, 1), FloorRules.Weights(rarity)
	local same, sum = true, 0
	for i in FloorRarity.Order do
		same = same and near(a[i], b[i], 1e-12)
		sum += a[i]
	end
	check(same and near(sum, 1, 1e-9), ("этаж без удачи = D74 (%s)"):format(rarity))
	local lucky = ThrowRules.FloorWeights(rarity, 2)
	check(
		lucky[6] > a[6] * 2 and lucky[1] < a[1],
		("удача ×2 поднимает Алмазный (%s)"):format(rarity)
	)
end
check(
	near(ThrowRules.FloorWeights("Common", 2)[6] * 100, 0.43, 0.01),
	"Алмазный при удаче ×2 — 0.43 % (report_d75)"
)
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
	local c1, f1 = ThrowRules.Hunt("Boom")
	local c2, f2 = ThrowRules.Hunt("Turbo")
	local c3, f3 = ThrowRules.Hunt("Mega")
	local c0, f0 = ThrowRules.Hunt("Нет")
	check(c1 == 1 and f1 == 1, "Бум без охоты")
	check(c0 == 1 and f0 == 1, "чужой вид — как Бум")
	check(
		c3 > c2 and c2 > 1 and f3 > f2 and f2 > 1,
		"Мега сильнее Турбо, Турбо сильнее Бума"
	)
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
	local fb, fm = ThrowRules.FloorWeights("Common", 1, "Boom"), ThrowRules.FloorWeights("Common", 1, "Mega")
	check(
		fm[6] > fb[6] * 3 and fm[5] > fb[5] * 3,
		"Мифический и Алмазный у Меги — больше чем втрое чаще"
	)
	check(
		near(fm[2] / fm[1], fb[2] / fb[1], 1e-9),
		"нижние редкости этажа между собой — как были"
	)
	-- роли за монету (Турбо = 2 Бума, Мега = 3): доход чуть хуже, редкий этаж — лучше (зона 5, середина зоны)
	local base = { 1115, 3615, 14784, 44352, 0 } -- Progression.CreatureIncome.ByBoss[5]
	local function value(kind: string): (number, number)
		local income, diamond = 0, 0
		local cw = ThrowRules.CreatureWeights(5, 1.5, kind)
		for i, rarity in Rarities.Order do
			local fw = ThrowRules.FloorWeights(rarity, 1.5, kind)
			local mult = 0
			for k, key in FloorRarity.Order do
				mult += fw[k] * FloorRarity.Mult[key]
			end
			income += cw[i] * base[i] / FloorRules.ExpectedMult(rarity) * mult
			diamond += cw[i] * fw[6]
		end
		return income, diamond
	end
	local ib, db = value("Boom")
	local it, dt = value("Turbo")
	local im, dm = value("Mega")
	check(
		it / 2 < ib and im / 3 < it / 2,
		"доход за монету: Бум лучше Турбо, Турбо лучше Меги"
	)
	check(
		im / 3 > ib * 0.6,
		"Мега по доходу за монету не хуже 0.6 от Бума (без учёта дальности)"
	)
	check(
		dt / 2 > db * 1.15 and dm / 3 > db * 1.15,
		"Алмазный за монету: и Турбо, и Мега лучше Бума (без учёта дальности)"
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
check(ThrowRules.RollCreature(9, 1, nil, 0.999) == "Secret", "зона 9: Secret на краю")
check(ThrowRules.RollFloor("Common", 1, nil, 0.9995) == "Diamond", "этаж: Алмазный на краю")
check(ThrowRules.RollFloor("Common", 1, nil, 0) == "Wood", "этаж: с нуля — Деревянный")
check(
	ThrowRules.RollFloor("Common", 1, nil, 0.9985) == "Mythic",
	"этаж: Мифический перед Алмазным"
)
check(ThrowRules.RollFloor("Common", 2, nil, 0.9985) == "Diamond", "удача двигает границу")
check(ThrowRules.RollFloor("Common", 1, "Mega", 0.9975) == "Diamond", "охота двигает границу")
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
check(ThrowRules.IsBoss(0) and not ThrowRules.IsBoss(Throw.BossChance), "босс: граница шанса")
check(not ThrowRules.IsBoss(NAN) and not ThrowRules.IsBoss(-1), "босс: мусор")

print("· «1 из N»")
check(near(ThrowRules.Chance(5, 1, nil, "Legendary"), 0.05, 1e-9), "Legendary в зоне 5 — 5 %")
check(
	near(ThrowRules.Chance(5, 1, "Boom", "Common", "Diamond"), 0.52 * 0.001, 1e-9),
	"Common на Алмазном — 0.052 %"
)
check(ThrowRules.OneIn(ThrowRules.Chance(5, 1, nil, "Common", "Diamond")) == 1923, "1 из 1 923")
do -- в коллекции зоны нет Rare и Epic — они выпадают как Common: веса складываются (D81, зона 1 — только Common)
	local w = ThrowRules.CreatureWeights(1, 1, nil)
	local merged = ThrowRules.Chance(1, 1, nil, "Common", nil, { "Common", "Rare", "Epic" })
	check(
		near(merged, w[1] + w[2] + w[3], 1e-12),
		"откат редкости: веса Common, Rare, Epic складываются"
	)
	check(
		near(
			ThrowRules.Chance(1, 1, nil, "Common", "Gold", { "Common", "Rare", "Epic" }),
			merged * ThrowRules.FloorWeights("Common", 1, nil)[table.find(FloorRarity.Order, "Gold")],
			1e-12
		),
		"откат редкости: этаж — по выпавшей редкости"
	)
	check(ThrowRules.Chance(1, 1, nil, "Common") == w[1], "без rolled — только своя редкость")
	check(ThrowRules.Chance(1, 1, nil, "Common", nil, { "Нет" }) == 0, "rolled с мусором — 0")
end
check(
	ThrowRules.Chance(1, 1, "Mega", "Secret") == 0 and ThrowRules.OneIn(0) == math.huge,
	"закрытая редкость — шанса нет"
)
check(
	ThrowRules.Chance(5, 1, nil, "Нет") == 0 and ThrowRules.Chance(5, 1, nil, "Common", "Нет") == 0,
	"чужие ключи"
)
check(
	ThrowRules.OneIn(1) == 1 and ThrowRules.OneIn(Throw.BossChance) == 2500 and ThrowRules.OneIn(NAN) == math.huge,
	"OneIn"
)
do
	local sum = 0
	for _, rarity in Rarities.Order do
		for _, floor in FloorRarity.Order do
			sum += ThrowRules.Chance(8, 1.7, "Mega", rarity, floor)
		end
	end
	check(near(sum, 1, 1e-9), "шансы всех сочетаний в сумме 100 %")
end

print("· ступени биома и Легендарные Свалки (D76, D82 п.6, D83 п.1–2)")
do
	local rule = Throw.StageLegendary[1]
	check(
		rule ~= nil and rule.stage == 4 and rule.weight == 0.42 and rule.chance == nil,
		"Свалка: Легендарные — ступень IV, вес 0.42 среди редкостей"
	)
	local st = Throw.StageStrength[1]
	check(
		#st == 4 and st[1] == 0 and st[2] == 35 and st[3] == 70 and st[4] == 105 and st[4] < Progression.Bosses[2],
		"пороги ступеней Свалки D76: 0 / 35 / 70 / 105, ниже Барахолки I"
	)
	local want = { 0, 0.711, 0.842, 0.931 } -- отметки 24.5 / 29.0 / 32.1 м из 34.5 м зоны 1
	for k = 1, 4 do
		check(
			near(ThrowRules.StageDepth(1, k), want[k], 0.002),
			("Свалка %d начинается с глубины %.3f"):format(k, ThrowRules.StageDepth(1, k))
		)
	end
	check(
		ThrowRules.StageDepth(2, 3) == 0 and ThrowRules.StageDepth(1, 5) > 1 and ThrowRules.StageDepth(1, NAN) == 0,
		"глубина ступени: зона без порогов, ступень сверх порогов, мусор"
	)
	check(
		ThrowRules.Stage(1, 0) == 1
			and ThrowRules.Stage(1, 0.5) == 1
			and ThrowRules.Stage(1, 0.75) == 2
			and ThrowRules.Stage(1, 0.9) == 3
			and ThrowRules.Stage(1, 0.95) == 4
			and ThrowRules.Stage(1, 1) == 4,
		"ступень Свалки по глубине"
	)
	local edge = ThrowRules.StageDepth(1, 4)
	check(
		ThrowRules.Stage(1, edge) == 4 and ThrowRules.Stage(1, edge - 1e-6) == 3,
		"граница ступени IV входит в неё"
	)
	check(
		ThrowRules.Stage(1, NAN) == 1 and ThrowRules.Stage(1, 7) == 4 and ThrowRules.Stage(1, -1) == 1,
		"ступень: мусор и выход за 0…1"
	)
	check(
		ThrowRules.Stage(2, 1) == 1 and ThrowRules.Stage(5, 0.99) == 1 and ThrowRules.Stage(NAN, 1) == 1,
		"у зон без порогов ступень всегда I"
	)
	-- сила порога ступени при худшем нажатии приводит в эту ступень (Бум уровня 2 — без предела в зоне 1, без отката)
	for k = 2, 4 do
		local _, depth = ThrowRules.Landing(ThrowRules.Distance(st[k], 0, "Boom", 2), 2)
		local _, below = ThrowRules.Landing(ThrowRules.Distance(st[k] - 1, 0, "Boom", 2), 2)
		check(
			ThrowRules.Stage(1, depth) == k and ThrowRules.Stage(1, below) == k - 1,
			("сила %d — Свалка %d, на единицу меньше — %d"):format(st[k], k, k - 1)
		)
	end
	-- D83 п.1 (временно): Ловибум уровня 1 — только Свалка I при любой силе, нажатии и виде
	local reach = ThrowRules.LevelReach(1, 1)
	check(
		near(reach, ThrowRules.StageDepth(1, 2) - Throw.StageCapGap, 1e-12) and ThrowRules.Stage(1, reach) == 1,
		("предел уровня 1 в зоне 1 — конец Свалки I (глубина %.4f)"):format(reach)
	)
	check(
		ThrowRules.LevelReach(1, 2) == 1
			and ThrowRules.LevelReach(2, 2) == 1
			and ThrowRules.LevelReach(5, 5) == 1
			and ThrowRules.LevelReach(1, nil) == 1
			and ThrowRules.LevelReach(1, NAN) == 1
			and ThrowRules.LevelReach(NAN, 1) == 1,
		"предел уровня: зона ниже уровня, зоны без ступеней, без уровня и мусор — до конца зоны"
	)
	for _, kind in { "Boom", "Turbo", "Mega" } do
		for _, s in { 35, 105, 139, 1e6 } do
			local zone, depth = ThrowRules.Landing(ThrowRules.Distance(s, 1, kind, 1), 1)
			check(
				zone == 1 and ThrowRules.Stage(1, depth) == 1 and depth <= reach,
				("уровень 1, %s, сила %g, «Идеально!» — Свалка I (глубина %.4f)"):format(
					kind,
					s,
					depth
				)
			)
		end
	end
	do -- откат не уносит за предел уровня, даже вглубь на 3 стада от самого предела
		local _, _, dz, rest = ThrowRules.Rest(0, reach, 48, 24, 3, 0, reach)
		local _, _, _, back = ThrowRules.Rest(0, reach, 48, 24, 3, math.pi, reach)
		local _, _, _, free = ThrowRules.Rest(0, reach, 48, 24, 3, 0)
		check(
			rest <= reach and dz == 0 and back < reach and free > reach and ThrowRules.Stage(1, rest) == 1,
			"откат: предел уровня держит место покоя в Свалке I (назад — можно, без предела — дальше)"
		)
	end
	-- уровень 2 долетает до Свалки IV
	local deepZone, deep = ThrowRules.Landing(ThrowRules.Distance(139, 0, "Boom", 2), 2)
	check(
		deepZone == 1 and ThrowRules.Stage(1, deep) == 4,
		"уровень 2, сила 139, слабое нажатие — Свалка IV"
	)

	local L = table.find(Rarities.Order, "Legendary")
	-- вес среди редкостей: 70 / 25 / 5 зоны 1 и 0.42 Легендарных, у всех × удача^(Power × ступень) и охота
	local function expected(luck: number, kind: string): number
		local sp = luck ^ Throw.Luck.Power
		local h = Throw.KindHunt[kind].creature
		local w = { 70, 25 * sp, 5 * sp ^ 2, 0.42 * sp ^ 3 * h }
		return w[4] / (w[1] + w[2] + w[3] + w[4])
	end
	for _, kind in { "Boom", "Turbo", "Mega" } do
		for _, luck in { 1, 1.93, 2 } do
			local w4 = ThrowRules.CreatureWeights(1, luck, kind, 4)
			local plain = ThrowRules.CreatureWeights(1, luck, kind)
			local sum = 0
			for _, x in w4 do
				sum += x
			end
			check(
				near(w4[L], expected(luck, kind), 1e-12) and near(sum, 1, 1e-12) and w4[5] == 0,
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
	do -- в среднем по глубине Свалки IV у Бума ≈ 1 % (D83 п.2), у Турбо и Меги больше
		local from = ThrowRules.StageDepth(1, 4)
		local avg = { Boom = 0, Turbo = 0, Mega = 0 }
		for kind in avg do
			for i = 0, 100 do
				local depth = from + (1 - from) * i / 100
				avg[kind] += ThrowRules.CreatureWeights(1, ThrowRules.Luck(depth), kind, 4)[L] / 101
			end
		end
		check(
			near(avg.Boom, 0.01, 0.0005) and avg.Turbo > avg.Boom * 1.35 and avg.Mega > avg.Turbo,
			("Свалка IV в среднем: Бум %.3f %%, Турбо %.3f %%, Мега %.3f %%"):format(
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
	do -- в других зонах ступень шансы не меняет
		local same = true
		for zone = 2, 10 do
			local a, b =
				ThrowRules.CreatureWeights(zone, 1.5, "Turbo", 4), ThrowRules.CreatureWeights(zone, 1.5, "Turbo")
			for i in a do
				same = same and a[i] == b[i]
			end
		end
		check(same, "зоны 2–10: ступень шансы не меняет")
	end
	check(
		ThrowRules.RollCreature(1, 2, nil, 0.995, 4) == "Legendary"
			and ThrowRules.RollCreature(1, 2, nil, 0.985, 4) ~= "Legendary"
			and ThrowRules.RollCreature(1, 2, nil, 0.995, 3) == "Epic",
		"бросок: Legendary — только на Свалке IV, верхний ≈ 1 %"
	)
	do
		local boom = ThrowRules.OneIn(ThrowRules.Chance(1, 1.97, "Boom", "Legendary", nil, nil, 4))
		local mega = ThrowRules.OneIn(ThrowRules.Chance(1, 1.97, "Mega", "Legendary", nil, nil, 4))
		check(
			boom >= 97
				and boom <= 103
				and mega < boom * 0.6
				and ThrowRules.Chance(1, 1.97, "Boom", "Legendary", nil, nil, 3) == 0,
			("«1 из N» Легендарного Свалки: 1 из %d у Бума, 1 из %d у Меги, на Свалке III — нет"):format(
				boom,
				mega
			)
		)
	end
	-- пока в коллекции Свалки только Common: Rare, Epic и Legendary выпадают как Common — «1 из N» = 1
	local all = { "Common", "Rare", "Epic", "Legendary" }
	check(
		near(ThrowRules.Chance(1, 1.97, "Mega", "Common", nil, all, 4), 1, 1e-12),
		"откат редкости на Свалке IV: Common — все броски"
	)
	local sum = 0
	for _, rarity in Rarities.Order do
		for _, floor in FloorRarity.Order do
			sum += ThrowRules.Chance(1, 1.97, "Turbo", rarity, floor, nil, 4)
		end
	end
	check(near(sum, 1, 1e-9), "Свалка IV: шансы всех сочетаний в сумме 100 %")
	local n, hits = 200000, 0
	math.randomseed(4242)
	for _ = 1, n do
		if ThrowRules.RollCreature(1, 1.97, "Boom", math.random(), 4) == "Legendary" then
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
		near(ThrowRules.Income(1000, "Rare", "Gold", zone), FloorRules.Income(1000, "Rare", "Gold") * k, 1e-9),
		("доход = D74 × калибровка зоны %d"):format(zone)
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
check(
	ThrowRules.Income(1000, "Rare", "Gold", 99) == FloorRules.Income(1000, "Rare", "Gold"),
	"чужая зона — без калибровки"
)
check(near(ThrowRules.LegendaryBase(4), 13860, 1e-6), "Легендарное зоны 4 — из D56")
check(
	near(ThrowRules.LegendaryBase(1), 521.25, 1e-9),
	"Легендарное зоны 1 — закреплено D81 (521.25)"
)
check(
	near(ThrowRules.BossIncome(1), 521.25 / FloorRules.ExpectedMult("Legendary") * 8 * (Throw.IncomeK[1] or 1), 1e-6),
	"босс зоны 1 на крыше — от закреплённых 521.25 (D81)"
)
check(ThrowRules.LegendaryBase(3) > ThrowRules.LegendaryBase(2), "зоны 2–3: 3 × Эпическое")
check(
	near(ThrowRules.BossIncome(4), 13860 / FloorRules.ExpectedMult("Legendary") * 8 * Throw.IncomeK[4], 1e-6),
	"босс = Легендарное на Золотом этаже своей зоны"
)
check(
	ThrowRules.SellPrice(100) == 100 * Throw.SellSeconds and ThrowRules.SellPrice(0) == 1,
	"продажа: секунды дохода, не меньше 1"
)
check(ThrowRules.SellPrice(NAN) == 1 and ThrowRules.SellPrice(-5) == 1, "продажа: мусор")

print("· одинаковые этажи и авто-продажа")
check(
	ThrowRules.SameFloor("PizzaRat", "Gold", "PizzaRat", "Gold"),
	"то же существо и та же редкость — одинаковые"
)
check(
	not ThrowRules.SameFloor("PizzaRat", "Gold", "PizzaRat", "Wood"),
	"та же крыса на другом этаже — можно"
)
check(not ThrowRules.SameFloor("PizzaRat", "Gold", "YetiCub", "Gold"), "другое существо — можно")
check(ThrowRules.SameFloor("PizzaRat", nil, "PizzaRat", "Wood"), "пустая редкость = Деревянный")
local tower = { { itemId = "PizzaRat", floor = "Gold" }, { itemId = "YetiCub", floor = nil } }
check(
	ThrowRules.HasFloor(tower, "PizzaRat", "Gold") and ThrowRules.HasFloor(tower, "YetiCub", "Wood"),
	"повтор найден"
)
check(
	not ThrowRules.HasFloor(tower, "PizzaRat", "Diamond") and not ThrowRules.HasFloor({}, "PizzaRat", "Gold"),
	"не повтор"
)
do -- одного существа — до 6 этажей, по одному на редкость
	local list, placed = {}, 0
	for _ = 1, 3 do
		for _, floor in FloorRarity.Order do
			if not ThrowRules.HasFloor(list, "PizzaRat", floor) then
				table.insert(list, { itemId = "PizzaRat", floor = floor })
				placed += 1
			end
		end
	end
	check(placed == 6, "одного существа — не больше 6 этажей")
end
local filter = { creature = "Rare", floor = "Stone", duplicates = true }
check(
	ThrowRules.AutoSell(filter, "Common", "Wood", false) and ThrowRules.AutoSell(filter, "Rare", "Stone", false),
	"фильтр: не выше порога — продать"
)
check(
	not ThrowRules.AutoSell(filter, "Epic", "Wood", false),
	"фильтр: существо выше порога — оставить"
)
check(
	not ThrowRules.AutoSell(filter, "Common", "Marble", false),
	"фильтр: этаж выше порога — оставить"
)
check(
	ThrowRules.AutoSell(filter, "Secret", "Diamond", true),
	"повтор «Уже есть» продаётся, если включено"
)
check(
	not ThrowRules.AutoSell({ duplicates = false }, "Secret", "Diamond", true),
	"повтор не продаётся, если выключено"
)
check(
	not ThrowRules.AutoSell(nil, "Common", "Wood", true) and not ThrowRules.AutoSell({}, "Common", "Wood", false),
	"без фильтра — ничего"
)
check(
	not ThrowRules.AutoSell({ creature = "Нет", floor = "Wood" }, "Common", "Wood", false),
	"чужой ключ в фильтре — ничего"
)
check(
	ThrowRules.AutoSell({ creature = "Common", floor = "Wood" }, "Common", nil, false),
	"пустая редкость этажа = Деревянный"
)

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
	local x, dx, dz, d = ThrowRules.Rest(0, 0.5, 48, 24, 3, 0)
	check(x == 0 and math.abs(dx) < 1e-9 and math.abs(dz + 3) < 1e-9, "откат вглубь: −Z на 3")
	check(math.abs(d - (0.5 + 3 / 48)) < 1e-9, "глубина места покоя — после отката")
	local _, _, _, back = ThrowRules.Rest(0, 0.5, 48, 24, 3, math.pi)
	check(math.abs(back - (0.5 - 3 / 48)) < 1e-9, "откат назад — меньше глубина")
	local x2, dx2 = ThrowRules.Rest(23, 0.5, 48, 24, 3, math.pi / 2)
	check(x2 == 24 and math.abs(dx2 - 1) < 1e-9, "поперёк — не дальше края разброса")
	local _, _, dz3, edge = ThrowRules.Rest(0, 1, 48, 24, 3, 0)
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
		local rx, _, _, rd = ThrowRules.Rest(sc.side * 40, depth, 48, S.Side * 40, sc.roll, sc.angle)
		local key = ("%d:%.1f:%.1f"):format(zone, rx, rd * 48)
		if not seen[key] then
			seen[key] = true
			distinct += 1
		end
	end
	check(distinct == 10, "10 бросков — 10 разных мест, а не " .. distinct)
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
