--!nocheck
-- Проверка правил «броска вдаль» (D75, D121, D122) без Roblox Studio: зоны по 100 м, метры силы, нажатия и ветра, строка
-- итога, минимум и конец карты (лишние метры — в удачу), 20 000 бросков на каждом пороге против сверки плана, шкала на
-- времени сервера (задержка с потолком, подделка момента), шансы редкости по биомам и ступеням, вид Ловибума (Мега —
-- лучшая из двух), босс со счётчиком, «1 из N», доход по зонам, продажа, фильтр авто-продажи, доли видов, мусор на входе.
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

local D = Throw.Distance
local TOP = ThrowRules.Zones
local T = Progression.ZoneStrength

print("· трасса: зоны по 100 м, биом и ступень (D86, D121)")
do
	check(TOP == 12 and ThrowRules.MapEnd == 1200, "на карте 12 зон, конец — 1200 м")
	local same = true
	for zone = 1, 40 do
		same = same
			and ThrowRules.Mark(zone) == (zone - 1) * 100
			and ThrowRules.Biome(zone) == math.ceil(zone / 4)
			and ThrowRules.StageOf(zone) == (zone - 1) % 4 + 1
	end
	check(same, "зона n — с (n − 1) × 100 м; биом и ступень — по четыре")
	local table12 = { 0, 80, 500, 2e3, 5e3, 25e3, 65e3, 150e3, 450e3, 1.3e6, 3.5e6, 9e6, 25e6 }
	local ok, up = true, true
	for i, s in table12 do
		ok = ok and T[i] == s
	end
	for i = 2, #T do
		up = up and T[i] > T[i - 1]
	end
	check(
		ok and up and #T == 41,
		"пороги силы зон 1–12 и конца карты — из таблицы плана, дальше растут"
	)
	local z0, f0, e0 = ThrowRules.Landing(400)
	local z1, f1 = ThrowRules.Landing(450)
	local z2, f2 = ThrowRules.Landing(499)
	check(
		z0 == 5 and f0 == 0 and e0 == 0 and z1 == 5 and near(f1, 0.5, 1e-9) and z2 == 5 and near(f2, 0.99, 1e-9),
		"зона и глубина в ней"
	)
	local zn, fn, en = ThrowRules.Landing(NAN)
	check(zn == 1 and fn == 0 and en == 0, "мусор вместо дальности — начало трассы")
	local ze, fe, ee = ThrowRules.Landing(1200)
	local zf, ff, ef = ThrowRules.Landing(1330)
	local zm, fm, em = ThrowRules.Landing(1e9)
	check(ze == TOP and fe == 1 and ee == 0, "1200 м — конец зоны 12")
	check(zf == TOP and ff == 1 and ef == 130, "1330 м — конец зоны 12 и 130 лишних метров")
	check(zm == TOP and fm == 1 and em == D.ExtraMax, "лишних метров — не больше 200")
end

print("· метры силы")
do
	local onMark, up = true, true
	for zone = 1, TOP + 1 do
		onMark = onMark and near(ThrowRules.PowerMetres(T[zone]), (zone - 1) * 100, 1e-6)
		if zone <= TOP then
			local last = ThrowRules.PowerMetres(T[zone])
			for i = 1, 20 do
				local m = ThrowRules.PowerMetres(T[zone] + (T[zone + 1] - T[zone]) * i / 20)
				up = up and m > last
				last = m
			end
		end
	end
	check(onMark, "сила ровно на пороге зоны — ровно начало зоны")
	check(up, "больше сила — дальше")
	check(
		near(ThrowRules.PowerMetres(T[13] * (1 + T[13]) / (1 + T[12])), 1300, 0.01),
		"за концом карты — тем же шагом, что в зоне 12"
	)
	check(
		ThrowRules.PowerMetres(1e15) == 1400 and ThrowRules.PowerMetres(math.huge) >= 0,
		"сила — не дальше 1400 м"
	)
	check(
		ThrowRules.PowerMetres(NAN) == 0 and ThrowRules.PowerMetres(-5) == 0 and ThrowRules.PowerMetres("x") == 0,
		"мусор вместо силы — 0 м"
	)
	local zones = true
	for zone = 1, TOP do
		zones = zones
			and ThrowRules.ReachZone(T[zone]) == zone
			and (zone == 1 or ThrowRules.ReachZone(T[zone] * 0.9) < zone)
	end
	check(
		zones and ThrowRules.ReachZone(1e15) == TOP and ThrowRules.ReachZone(NAN) == 1,
		"зона цены — куда достаёт сила, до 12"
	)
end

print("· нажатие, ветер, строка итога")
do
	local function press(position: number, power: number?): number
		return ThrowRules.PressMetres(position, power or 200)
	end
	check(
		press(0) == -120
			and near(press(0.5), -70, 1e-9)
			and near(press(0.8), -10, 1e-9)
			and near(press(0.65), -40, 1e-9),
		"нажатие: 0 → −120, 0.5 → −70, 0.8 → −10, между точками — прямая"
	)
	check(
		press(0.9399) < 50 and press(0.9399) > 49.9 and press(0.94) == 80 and press(1) == 80,
		"до 0.94 → +50, PERFECT → +80"
	)
	check(
		ThrowRules.Quality(0.94) == 1 and ThrowRules.Quality(0.9399) < 1,
		"PERFECT метров и надписи — одно место шкалы"
	)
	check(
		press(NAN) == -120 and press(7) == 80 and press(-1) == -120,
		"нажатие: мусор и вне шкалы"
	)
	-- новичок (D125 п. 2): при силе 0 слабое нажатие — не ровно 10 м; к 200 метрам силы (сила 500) — прежние точки
	local start = {}
	for i, position in { 0, 0.5, 0.8, 0.9399, 0.94 } do
		start[i] = ThrowRules.Shot(0, position, "Boom", 0).total
	end
	check(
		table.concat(start, " ") == "10 25 40 50 80",
		"сила 0 без ветра: 0 / 0.5 / 0.8 / до 0.94 / PERFECT — 10 / 25 / 40 / 50 / 80 м, а не "
			.. table.concat(start, " / ")
	)
	check(
		near(press(0, 100), -55, 1e-9) and near(press(0.8, 100), 15, 1e-9) and press(0.94, 100) == 80,
		"сила 100 м — посередине между новичком и прежним, PERFECT тот же"
	)
	check(ThrowRules.PowerMetres(500) == 200, "сила 500 — ровно 200 м")
	local grown, further = true, true
	for i = 0, 200 do
		local position, last = i / 200, 0
		for _, strength in { 500, 501, 4e3, 1e6 } do
			grown = grown and near(press(position, ThrowRules.PowerMetres(strength)), press(position), 1e-9)
		end
		for strength = 0, 600, 5 do
			local metres = ThrowRules.PowerMetres(strength)
			local reach = metres + press(position, metres)
			further = further and reach >= last
			last = reach
		end
	end
	check(grown, "с силы 500 нажатие прежнее на всей шкале")
	check(further, "больше силы — при том же нажатии не ближе")
	check(
		press(0.8, NAN) == 40 and press(0.8, -5) == 40,
		"мусор вместо метров силы — новичок"
	)
	local wind = ThrowRules.WindMetres
	check(
		wind(0, 0) == -120 and wind(1, 1) == 120 and wind(0.5, 0.5) == 0 and wind(1, 0) == 0 and wind(NAN, 0.5) == 0,
		"ветер: две величины по ±60, вместе до ±120"
	)
	local sums, whole = true, true
	local rnd = uniform(77)
	for _ = 1, 5000 do
		local kind = ({ "Boom", "Turbo", "Mega" })[math.floor(rnd() * 3) + 1]
		local shot = ThrowRules.Shot(10 ^ (rnd() * 9), rnd(), kind, wind(rnd(), rnd()))
		local sum = shot.power + shot.press + shot.turbo + shot.wind
		sums = sums and (if shot.least then shot.total == D.Min and sum < D.Min else shot.total == sum)
		for _, x in { shot.power, shot.press, shot.turbo, shot.wind, shot.total } do
			whole = whole and x == math.floor(x)
		end
	end
	check(sums and whole, "строка итога сходится до метра, все числа целые")
	local shot = ThrowRules.Shot(T[5], 0.94, "Turbo", -25)
	check(
		shot.power == 400 and shot.press == 80 and shot.turbo == 50 and shot.wind == -25 and shot.total == 505,
		"сила 400 + нажатие 80 + Турбо 50 − ветер 25 = 505 м"
	)
	local low = ThrowRules.Shot(0, 0, "Boom", -120)
	check(low.total == 10 and low.least, "меньше 10 м не бывает")
	local bad = ThrowRules.Shot(NAN, NAN, "Нет", NAN)
	check(
		bad.total == 10 and bad.turbo == 0 and bad.wind == 0,
		"мусор: сила 0, низ шкалы, Бум, без ветра"
	)
end

print(
	"· 20 000 бросков на каждом пороге: доли зон против сверки плана (±2 %)"
)
do
	local rnd = uniform(20261224)
	local function shares(strength: number, position: number): { [number]: number }
		local hits = {}
		for _ = 1, 20000 do
			local zone = ThrowRules.Landing(
				ThrowRules.Shot(strength, position, "Boom", ThrowRules.WindMetres(rnd(), rnd())).total
			)
			hits[zone] = (hits[zone] or 0) + 1 / 20000
		end
		return hits
	end
	-- сверка плана — для зон 3–10: доли зон n−2, n−1, n (нажатие 0.8) и n−1, n, n+1 (PERFECT). У краёв карты то же
	-- самое, но доли за краем достаются зоне 1 или 12; порог 13 — конец карты. novice — доли зон 1, 2, 3 на порогах 1
	-- и 2: там нажатие 0.8 мягче (D125 п. 2: без ветра 40 и 115 м)
	local PRESSES = {
		{
			name = "нажатие 0.8",
			position = 0.8,
			from = -2,
			want = { 0.03, 0.55, 0.42 },
			novice = { { 0.875, 0.125 }, { 0.383, 0.575, 0.042 } },
		},
		{ name = "PERFECT", position = 0.94, from = -1, want = { 0.06, 0.60, 0.34 } },
	}
	for zone = 1, TOP + 1 do
		for _, press in PRESSES do
			local got = shares(T[zone], press.position)
			local novice = press.novice and press.novice[zone]
			local want = if novice then table.clone(novice) else {}
			for i, share in if novice then {} else press.want do
				local at = math.clamp(zone + press.from + i - 1, 1, TOP)
				want[at] = (want[at] or 0) + share
			end
			local ok, row = true, {}
			for at = 1, TOP do
				ok = ok and near(got[at] or 0, want[at] or 0, 0.02)
				if want[at] then
					table.insert(row, ("зона %d — %.0f %%"):format(at, (got[at] or 0) * 100))
				end
			end
			check(ok, ("порог зоны %d, %s: %s"):format(zone, press.name, table.concat(row, ", ")))
		end
	end
	local z = shares(0, 0.94)
	check(
		near(z[2] or 0, 0.34, 0.02) and near((z[1] or 0) + (z[2] or 0), 1, 1e-3),
		"сила 0 и PERFECT: 34 % — зона 2, иначе зона 1"
	)
end

print("· удача: глубина, ступень, лишние метры")
check(
	ThrowRules.Luck(0) == 1 and ThrowRules.Luck(1) == 2 and near(ThrowRules.Luck(0.5), 1.5, 1e-9),
	"удача по глубине: ×1 … ×2"
)
check(
	ThrowRules.Luck(NAN) == 1 and ThrowRules.Luck(7) == 2 and ThrowRules.Luck(-3) == 1,
	"мусор и глубина вне 0…1"
)
check(
	near(ThrowRules.Luck(0, 2), 1.15, 1e-12)
		and near(ThrowRules.Luck(1, 3), 2.6, 1e-12)
		and ThrowRules.Luck(1, 4) == 3
		and ThrowRules.Luck(1, NAN) == 2
		and ThrowRules.Luck(1, 9) == 2,
	"удача ступени ×1 / ×1.15 / ×1.3 / ×1.5; мусор — ×1"
)
check(
	near(ThrowRules.Luck(1, 4, 100), 4.5, 1e-12)
		and near(ThrowRules.Luck(1, 4, 200), 6, 1e-12)
		and near(ThrowRules.Luck(1, 4, 9999), 6, 1e-12)
		and ThrowRules.Luck(1, 4, NAN) == 3,
	"лишние метры: 3 × (1 + 0.5 × лишние / 100), лишних не больше 200"
)
check(
	ThrowRules.Luck(0, nil, nil, true) == 2
		and near(ThrowRules.Luck(0.5, 2, 0, true), 2 * ThrowRules.Luck(0.5, 2), 1e-12)
		and near(ThrowRules.Luck(1, 4, 200, true), 12, 1e-12)
		and ThrowRules.Luck(1, 4, 0, false) == 3,
	"лунная ночь (D126): удача вдвое больше"
)

print("· шкала точности")
local P = Throw.Scale.Period
check(P == 1.8, "период шкалы прежний — 1.8 с")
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
		best = math.max(best, ThrowRules.PressMetres(ThrowRules.ScalePosition(t - 990, P, 0.3), 200))
	end
	check(
		best <= D.Perfect,
		"подделка момента — не больше обычного идеального попадания"
	)
end

print("· шансы редкости существа: D37, ступень, удача")
local L = table.find(Rarities.Order, "Legendary")
do
	local tiers = Progression.BossLoot.Tiers
	for biome = 1, 10 do
		local tier
		for _, tr in tiers do
			if biome >= tr.from and biome <= tr.to then
				tier = tr.chances
			end
		end
		local staged = Throw.StageLegendary[biome]
		for stage = 1, 4 do
			local base = {}
			local total = 0
			for i, rarity in Rarities.Order do
				base[i] = if rarity == "Legendary" and staged then staged[stage] else tier[rarity]
				total += base[i]
			end
			local w = ThrowRules.CreatureWeights(biome, 1, stage)
			local sum, same = 0, #w == #Rarities.Order
			for i in Rarities.Order do
				sum += w[i]
				same = same and near(w[i], base[i] / total, 1e-9)
			end
			check(
				near(sum, 1, 1e-9) and same,
				("биом %d, ступень %d без удачи — веса D37 и ступени"):format(
					biome,
					stage
				)
			)
			check(
				ThrowRules.CreatureWeights(biome, 2, stage)[1] < w[1],
				("биом %d, ступень %d: с удачей Обычный реже"):format(biome, stage)
			)
		end
		local plain = ThrowRules.CreatureWeights(biome, 6, 4, true)
		check(
			plain[L] == 0 and near(plain[1] + plain[2] + plain[3], 1, 1e-9),
			("биом %d: в обучении Легендарных нет"):format(biome)
		)
	end
	local rule = Throw.StageLegendary
	local ok = rule[4] == nil
	for biome = 1, 3 do
		ok = ok and rule[biome][1] == 0.2 and rule[biome][2] == 0.2 and rule[biome][3] == 0.2 and rule[biome][4] == 0.7
	end
	check(
		ok,
		"биомы 1–3: вес Легендарного по ступеням 0.2 / 0.2 / 0.2 / 0.7; с 4-го — D37"
	)
	check(
		ThrowRules.CreatureWeights(5, 0.2)[1] == ThrowRules.CreatureWeights(5, 1)[1]
			and ThrowRules.CreatureWeights(5, NAN)[1] == ThrowRules.CreatureWeights(5, 1)[1]
			and ThrowRules.CreatureWeights(1, 1, NAN)[L] == ThrowRules.CreatureWeights(1, 1, 1)[L],
		"удача меньше 1 не бывает, мусор — ×1 и ступень I"
	)
end

print("· окно «Odds»: середина зоны, Бум и Мега против сверки плана")
do
	local want = {
		{ boom = { 64.5, 28.2, 6.9, 0.3 }, mega = { 41.6, 44.4, 13.3, 0.7 } },
		{ boom = { 62.5, 29.3, 7.7, 0.4 }, mega = { 39.1, 45.3, 14.8, 0.8 } },
		{ boom = { 60.8, 30.3, 8.5, 0.5 }, mega = { 36.9, 46.0, 16.1, 0.9 } },
		{ boom = { 57.8, 31.0, 9.3, 2.0 }, mega = { 33.4, 45.4, 17.4, 3.9 } },
	}
	for zone = 1, 12 do
		local stage, row = ThrowRules.StageOf(zone), {}
		local luck, ok = ThrowRules.Luck(0.5, stage), true
		for i, rarity in Rarities.Order do
			local boom = ThrowRules.Chance(ThrowRules.Biome(zone), luck, "Boom", rarity, stage) * 100
			local turbo = ThrowRules.Chance(ThrowRules.Biome(zone), luck, "Turbo", rarity, stage) * 100
			local mega = ThrowRules.Chance(ThrowRules.Biome(zone), luck, "Mega", rarity, stage) * 100
			ok = ok
				and near(boom, want[stage].boom[i], 0.06)
				and near(mega, want[stage].mega[i], 0.06)
				and boom == turbo
			table.insert(row, ("%.1f"):format(boom))
		end
		check(ok, ("зона %d: %s"):format(zone, table.concat(row, " / ")))
	end
	-- розыгрыши сходятся с формулой «лучшая из двух»
	local rnd, n, hits = uniform(4242), 100000, {}
	for _ = 1, n do
		local best =
			ThrowRules.Better(ThrowRules.RollCreature(1, 2.25, 4, rnd()), ThrowRules.RollCreature(1, 2.25, 4, rnd()))
		hits[best] = (hits[best] or 0) + 1
	end
	local ok = true
	for _, rarity in Rarities.Order do
		ok = ok and near((hits[rarity] or 0) / n, ThrowRules.Chance(1, 2.25, "Mega", rarity, 4), 0.006)
	end
	check(ok, "100 000 бросков Меги сходятся с шансами")
	check(
		ThrowRules.Rolls("Mega") == 2 and ThrowRules.Rolls("Turbo") == 1 and ThrowRules.Rolls("Нет") == 1,
		"Мега разыгрывает редкость дважды, остальные — раз"
	)
	check(
		ThrowRules.Better("Rare", "Epic") == "Epic" and ThrowRules.Better("Legendary", "Common") == "Legendary",
		"остаётся более редкая"
	)
end
check(
	ThrowRules.RollCreature(1, 1, 1, 0) == "Common"
		and ThrowRules.RollCreature(1, 1, 1, NAN) == "Common"
		and ThrowRules.RollCreature(1, 1, 1, 1) == "Legendary"
		and ThrowRules.RollCreature(1, 1, 1, 1, true) == "Epic",
	"края розыгрыша и мусор"
)

print("· босс: шанс ступени и счётчик (D122)")
do
	local ok = true
	for stage, n in { 250, 200, 150, 100 } do
		ok = ok and ThrowRules.OneIn(ThrowRules.BossChance(stage)) == n
	end
	check(ok, "1 из 250 / 200 / 150 / 100 по ступеням (D134)")
	check(
		ThrowRules.BossChance(nil) == ThrowRules.BossChance(1)
			and ThrowRules.BossChance(NAN) == ThrowRules.BossChance(1),
		"мусор вместо ступени — I"
	)
	local hit, meter = ThrowRules.BossStep(0.5, 0, 4)
	check(hit and meter == 0, "выпал бросок — босс, счётчик 0")
	local miss, next = ThrowRules.BossStep(0.5, 1 / 100, 4)
	check(
		not miss and near(next, 0.51, 1e-12),
		"не выпал — к счётчику прибавлен шанс зоны"
	)
	local bad, from = ThrowRules.BossStep(NAN, NAN, 1)
	check(not bad and near(from, 0.004, 1e-12), "мусор: счётчик с нуля, бросок не выпал")
	for stage, n in { 250, 200, 150, 100 } do
		local m, count, got = 0, 0, false
		repeat
			count += 1
			got, m = ThrowRules.BossStep(m, 0.999, stage)
		until got or count > n
		check(
			got and count == n,
			("ступень %d: не везёт — босс ровно на %d-м броске (%d)"):format(
				stage,
				n,
				count
			)
		)
	end
end

print("· «1 из N»")
check(near(ThrowRules.Chance(5, 1, nil, "Legendary"), 0.05, 1e-9), "Легендарный биома 5 — 5 %")
check(
	ThrowRules.OneIn(ThrowRules.Chance(5, 1, nil, "Legendary")) == 20,
	"Легендарный биома 5 — 1 из 20"
)
check(
	ThrowRules.OneIn(0) == math.huge
		and ThrowRules.OneIn(1) == 1
		and ThrowRules.OneIn(1 / 2500) == 2500
		and ThrowRules.OneIn(NAN) == math.huge
		and ThrowRules.Chance(5, 1, nil, "Нет") == 0,
	"края и чужие ключи"
)

print("· доход по зонам (D122)")
do
	local want = { 10, 15, 22, 33, 66, 100, 150, 225, 450, 675, 1000, 1500 }
	local income, ok, up = Progression.ZoneIncome, true, true
	for zone, coins in want do
		ok = ok and income[zone] == coins
	end
	for zone = 2, #income do
		up = up and income[zone] > income[zone - 1]
	end
	check(
		ok and up and #income == 40,
		"доход Обычного зон 1–12 — из таблицы плана, дальше растёт"
	)
	local by = Progression.RarityIncome
	check(
		by.Common == 1 and by.Rare == 3 and by.Epic == 9 and by.Legendary == 30,
		"редкость: ×1 / ×3 / ×9 / ×30"
	)
	for zone = 1, TOP - 3 do
		check(
			ThrowRules.RarityIncome(zone + 3, "Common") >= ThrowRules.RarityIncome(zone, "Rare"),
			("Обычный зоны %d не дешевле Редкого зоны %d"):format(zone + 3, zone)
		)
	end
	-- вид из чужого биома приносит доход зоны, где пойман; без зоны — родной
	local boar = "Z5PeppermintBoar"
	check(
		ThrowRules.ItemIncome(boar, "Rare", 1) == 30
			and ThrowRules.ItemIncome(boar, "Rare", 12) == 4500
			and ThrowRules.ItemIncome(boar, "Rare") == ThrowRules.ItemIncome(boar, "Rare", ThrowRules.NativeZone(boar))
			and ThrowRules.NativeZone(boar) == 5,
		"доход — по зоне поимки, биом вида не участвует; зоны нет — родная"
	)
	check(
		ThrowRules.ItemIncome("Нет", "Rare", 3) == 0
			and ThrowRules.ItemIncome(boar, "Rare", NAN) == ThrowRules.ItemIncome(boar, "Rare", 5)
			and ThrowRules.ZoneIncome(NAN) == 10
			and ThrowRules.ZoneIncome(99) == income[#income]
			and ThrowRules.NativeZone("Нет") == 1,
		"мусор: чужой вид, зона не число, зона вне таблицы"
	)
	check(
		near(ThrowRules.BossIncome(12), 1500 * 30 * 2.364, 1e-6),
		"босс = Легендарный своей зоны × 2.364"
	)
	check(
		ThrowRules.SellPrice(100) == 30000 and ThrowRules.SellPrice(0) == 1,
		"продажа: доход × 300 с, не меньше 1"
	)
end

print(
	"· доли видов по зонам: свои, прошлые зоны четвёрки и гости (D110 п. 2, D113 п. 5, D132)"
)
do
	local want = { -- зона: свои виды, их общая доля, всего видов
		{ 6, 1, 6 },
		{ 3, 0.5, 9 },
		{ 3, 0.5, 12 },
		{ 3, 3 / 7, 15 },
		{ 2, 0.5, 6 },
		{ 0, 0, 6 },
		{ 1, 1 / 3, 7 },
		{ 5, 0.5, 12 },
		{ 1, 3 / 8, 6 },
		{ 1, 1 / 3, 7 },
		{ 0, 0, 6 },
		{ 2, 0.5, 8 },
	}
	local Guests = GameConfig.OwnMonsters.Guests
	for zone, row in want do
		local own, share, sum, seen = 0, 0, 0, {}
		for _, item in ThrowRules.Pool(zone) do
			local def = Items[item.id]
			sum += item.weight
			seen[item.id] = true
			-- свой — тот же биом и та же ступень: гость другой четвёрки бывает той же ступени
			local family, stage = def.boss == ThrowRules.Biome(zone), ThrowRules.StageOf(zone)
			if family and def.stage == stage then
				own += 1
				share += item.weight
			end
			check(
				(family and def.stage <= stage) or table.find(Guests[zone] or {}, item.id) ~= nil,
				("зона %d: %s — ни свой, ни прошлой зоны, ни гость"):format(
					zone,
					item.id
				)
			)
		end
		for _, id in Guests[zone] or {} do
			check(
				seen[id] and Items[id].boss ~= ThrowRules.Biome(zone),
				("зона %d: гость %s не ловится или он своей четвёрки"):format(
					zone,
					id
				)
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
	local biome, stage = ThrowRules.Biome(FOUR), ThrowRules.StageOf(FOUR)
	local weights = ThrowRules.CreatureWeights(biome, ThrowRules.Luck(0.5, stage), stage) -- середина зоны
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
			mean += item.weight * weights[i] * ThrowRules.ItemIncome(item.id, rarity, FOUR)
		end
	end
	check(kinds == 15, ("ловятся все 15 видов (%d)"):format(kinds))
	local flat = 0 -- средний доход зоны не зависит от набора видов (D100, D122)
	for i, rarity in Rarities.Order do
		flat += weights[i] * ThrowRules.RarityIncome(FOUR, rarity)
	end
	check(
		near(mean, flat, 1e-9),
		("средний доход особи зоны 4 — %.1f монет в секунду"):format(mean)
	)
end

print("· зоны 5–8: свои, прошлые и гости — доли по видам (D132)")
do
	local BOAR, STAG, WHALE, RHINO = "Z5PeppermintBoar", "Z7CloudStag", "Z8CloudWhale", "Z8FrosthornRhino"
	local PANTHER, PENGUIN, BISON = "Z5LollipopPanther", "Z8FrostplumePenguin", "Z8FrostmaneBison"
	local BEAR = "Z8IcespineBear"
	local own = { [5] = { BOAR, PANTHER }, [6] = {}, [7] = { STAG }, [8] = { WHALE, RHINO, PENGUIN, BISON, BEAR } }
	local past = { [5] = {}, [6] = { BOAR, PANTHER }, [7] = { BOAR, PANTHER }, [8] = { BOAR, PANTHER, STAG } }
	local shares = { [5] = 1 / 2, [6] = 0, [7] = 1 / 3, [8] = 1 / 2 } -- доля всех своих вместе
	local want = {}
	for zone = 5, 8 do
		local others = table.clone(past[zone])
		for _, id in GameConfig.OwnMonsters.Guests[zone] do
			table.insert(others, id)
		end
		want[zone] = {}
		for _, id in own[zone] do
			want[zone][id] = shares[zone] / #own[zone]
		end
		for _, id in others do
			want[zone][id] = (1 - shares[zone]) / #others
		end
	end
	for zone = 5, 8 do
		local row, kinds = {}, 0
		for _, item in ThrowRules.Pool(zone) do
			kinds += 1
			check(
				near(item.weight, want[zone][item.id] or 0, 1e-9),
				("зона %d: доля %s — %.1f %%"):format(zone, item.id, item.weight * 100)
			)
			-- доход особи — по зоне и редкости, а не по виду
			for _, rarity in Rarities.Order do
				local base = ThrowRules.RarityIncome(zone, rarity)
				check(
					ThrowRules.ItemIncome(item.id, rarity, zone) == math.max(1, math.floor(base + 0.5)),
					("зона %d: доход %s %s — как у зоны"):format(zone, item.id, rarity)
				)
			end
			table.insert(row, ("%s %.1f %%"):format(item.id, item.weight * 100))
		end
		local all = 0
		for _ in want[zone] do
			all += 1
		end
		check(kinds == all, ("зона %d: ловятся все %d видов (%d)"):format(zone, all, kinds))
		print(("  зона %d: %s"):format(zone, table.concat(row, ", ")))
	end
end

check(ThrowRules.SellPrice(NAN) == 1 and ThrowRules.SellPrice(-5) == 1, "продажа: мусор")

print(
	"· касание проверки: место на пути вверх, верх, место уже позади"
)
do
	for _, fps in { 15, 30, 60 } do
		for _, place in { 1, 0.96, 0.9, 0.83, 0.75, 0 } do
			for _, phase in { 0, 0.3, 0.49, 0.5, 0.8 } do
				local period = 1.6
				local before, up, pressed, at = nil :: number?, false, nil :: number?, 0
				for frame = 0, fps * 5 do
					at = frame / fps
					local here = ThrowRules.ScalePosition(at, period, phase)
					if before and ThrowRules.PressNow(before, here, up, place) then
						pressed = here
						break
					end
					up = before ~= nil and here > before
					before = here
				end
				local step = 1.5 * 2 / (period * fps) -- полтора кадра хода: поворот у верха виден на кадр позже
				check(
					pressed ~= nil and math.abs(pressed - place) <= step + 1e-9 or place == 0,
					("касание: %d к/с, место %.2f, фаза %.2f — %s"):format(
						fps,
						place,
						phase,
						tostring(pressed)
					)
				)
			end
		end
	end
end

print("· авто-продажа")
local filter = { below = 14 }
check(
	ThrowRules.AutoSell(filter, 13, "Common") and ThrowRules.AutoSell(filter, 13, "Epic"),
	"фильтр: приносит меньше порога — продать, редкость не важна"
)
check(
	not ThrowRules.AutoSell(filter, 14, "Common"),
	"фильтр: приносит столько же — оставить"
)
check(
	not ThrowRules.AutoSell(filter, 1, "Legendary") and not ThrowRules.AutoSell(filter, 1, "Secret"),
	"Легендарный (и Secret старых записей) не продаётся"
)
check(
	not ThrowRules.AutoSell(nil, 1, "Common") and not ThrowRules.AutoSell({}, 1, "Common"),
	"без фильтра — ничего"
)
check(
	ThrowRules.SellFilter({ creature = "Rare", duplicates = true }) == nil,
	"прежние поля фильтра отбрасываются"
)
check(
	ThrowRules.SellFilter({ below = NAN }) == nil
		and ThrowRules.SellFilter({ below = "9" }) == nil
		and ThrowRules.SellFilter({ below = 0 }) == nil
		and ThrowRules.SellFilter("9") == nil,
	"мусор в фильтре — выключен"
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
	local x, dx, dz, d = ThrowRules.Rest(0, 0.5, ZL, 24, 3, 0)
	check(x == 0 and math.abs(dx) < 1e-9 and math.abs(dz + 3) < 1e-9, "откат вглубь: −Z на 3")
	check(math.abs(d - (0.5 + 3 / ZL)) < 1e-9, "глубина места покоя — после отката")
	local _, _, _, back = ThrowRules.Rest(0, 0.5, ZL, 24, 3, math.pi)
	check(math.abs(back - (0.5 - 3 / ZL)) < 1e-9, "откат назад — меньше глубина")
	local x2, dx2 = ThrowRules.Rest(23, 0.5, ZL, 24, 3, math.pi / 2)
	check(x2 == 24 and math.abs(dx2 - 1) < 1e-9, "поперёк — не дальше края разброса")
	local _, _, dz3, edge = ThrowRules.Rest(0, 1, ZL, 24, 3, 0)
	check(edge == 1 and math.abs(dz3) < 1e-9, "у конца зоны глубже 1 не катится")
	local _, _, dz4, start = ThrowRules.Rest(0, 0, ZL, 24, 3, math.pi)
	local side = Throw.Scatter.BossSide
	check(
		side == 2
			and near(ThrowRules.BossSide(24, 24), side, 1e-9)
			and near(ThrowRules.BossSide(-12, 24), -side / 2, 1e-9)
			and ThrowRules.BossSide(0, 24) == 0
			and ThrowRules.BossSide(100, 24) == side
			and ThrowRules.BossSide(NAN, 24) == 0,
		"выпал босс — место покоя не дальше 2 стадов от оси (D138)"
	)
	check(
		start == 0 and math.abs(dz4) < 1e-9,
		"у начала зоны назад не катится: откат зону не меняет"
	)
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
		local zone, depth = ThrowRules.Landing(ThrowRules.Shot(T[2], rnd:NextNumber(), "Boom", 0).total)
		local rx, _, _, rd = ThrowRules.Rest(sc.side * 40, depth, ZL, S.Side * 40, sc.roll, sc.angle)
		local key = ("%d:%.1f:%.1f"):format(zone, rx, rd * ZL)
		if not seen[key] then
			seen[key] = true
			distinct += 1
		end
	end
	check(distinct == 10, "10 бросков — 10 разных мест, а не " .. distinct)
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
process.exit(if failed == 0 then 0 else 1)
