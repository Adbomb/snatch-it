--!nocheck
-- Модель темпа первого выпуска (D122, docs/LOGIC_PLAN.md 3и): сколько минут новичок идёт до зоны 12. Правила — как в
-- игре (ThrowRules, CatchRules, MuseumRules, Progression, HatchRules), поведение — по плану: выстрел раз в 28 с (показ не
-- пропускается, D128); половину времени стреляет, половину качается, 10 % простоя; ошибка нажатия σ 0.09 от верха шкалы,
-- 8 % нажатий наугад; Турбо и Мега — по 10 % выстрелов, если набор не дороже 4 минут дохода; копит на самое дешёвое из
-- гантели и музея; в лунную ночь удача ×2 (D126); доход монстра — с вылупления (D130), сила музея — сразу; за полёт —
-- сила 10 секунд качания, за PERFECT — 20, кроме двух выстрелов обучения (D131). Игрок на сервере один (D136): каждую
-- Судную ночь уносит из Робо-музея Эпического зоны, куда достаёт его сила, сам никого не теряет, утром получает доход за
-- MorningSeconds. Итог — медиана 60 прогонов.
-- Запуск: lune run scripts/lune/sim_pace.luau [прогонов] [старый]. «старый» — без робота, как до D136: в каждую Судную ночь
-- с шансом 20 % теряет лучшего монстра музея. Код 1 — темп разошёлся с целью больше чем на треть.
-- Магазин (D143): lune run scripts/lune/sim_pace.luau <прогонов> магазин — темп с каждым Strength Power-Up и ×16 вместе с
-- ×2 Money, пропуска куплены с первой минуты; сверка с числами владельца. Код 1 — разошлось больше чем на 15 %.

local process = require("@lune/process")
local Env = require("./env")
Env.UseSet("X3") -- темп считаем для музея игры
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Progression = Env.Require("ReplicatedStorage.Shared.Config.Progression")
local CatchRules = Env.Require("ReplicatedStorage.Shared.CatchRules")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local HatchRules = Env.Require("ReplicatedStorage.Shared.HatchRules")
local MuseumRules = Env.Require("ReplicatedStorage.Shared.MuseumRules")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")

local RUNS = tonumber(process.args[1]) or 60
local ROBOT = process.args[2] ~= "старый"
local STORE = process.args[2] == "магазин"
local STEP = 5 -- шаг времени, с
local SHOT, IDLE, SPREAD, BLIND = 28, 0.1, 0.09, 0.08
local PACK_SHARE, PACK_MINUTES, LOSS = 0.1, 4, 0.2
local LESSON = 2 -- выстрелов до конца обучения: за них силы нет
local LIMIT = 600 * 60 -- дольше не считаем, с

-- Цель дизайнера, минуты.
local TARGET = { zone12 = 165, power12 = 242, dumbbell = { [2] = 5, [3] = 24, [4] = 74, [5] = 142, [6] = 242 } }

local function gauss(): number
	return math.sqrt(-2 * math.log(1 - math.random())) * math.cos(2 * math.pi * math.random())
end

-- times — множитель силы, money — множитель дохода (D143); 1 — без покупок.
local function run(times: number, money: number): any
	local out = { zone = {}, power = {}, dumbbell = {}, museum = {}, boss = nil }
	local coins, strength, dumbbell, museum = 0, 0, 1, 1
	local shown: { any } = {} -- экспонаты: { income, rarity, hatch — когда вылупится }
	local stock = { Turbo = 0, Mega = 0 }
	local meters, boss = {}, 0
	local t, nextShot, shots = 0, 0, 0
	local cycle = GameTime.CycleLength()
	local nextDoom = cycle * math.random() -- новичок входит в случайное время круга
	local from = GameTime.NextDoomAt(0) - nextDoom -- то же время по часам игры
	local cap = Progression.MuseumPower.cap
	-- в музей, если лучше худшего; лишний — в лавку
	local function keep(gain: number, rarity: string, hatch: number)
		table.insert(shown, { income = gain, rarity = rarity, hatch = hatch })
		table.sort(shown, function(a, b)
			return a.income > b.income
		end)
		if #shown > MuseumRules.Slots(GameConfig, museum) then
			coins += ThrowRules.SellPrice(table.remove(shown).income)
		end
	end
	while t < LIMIT do
		local income, bonus = boss, 0
		for _, e in shown do
			income += if t >= e.hatch then e.income else 0
			bonus += Progression.MuseumPower.Rarity[e.rarity]
		end
		local plainIncome = income -- утренние деньги пропуск не удваивает
		income *= money
		t += STEP
		coins += income * STEP
		-- качается: половина времени без простоя
		local second = Progression.Dumbbell.Power[dumbbell] * (1 + math.min(bonus, cap)) * times
		strength += second * STEP * (1 - IDLE) / 2
		local minute = t / 60
		local reach = ThrowRules.ReachZone(strength)
		for zone = 1, reach do
			out.power[zone] = out.power[zone] or minute
		end
		-- выстрел: половина времени без простоя
		nextShot -= STEP * (1 - IDLE) / 2
		if nextShot <= 0 then
			nextShot += SHOT
			local kind, roll = "Boom", math.random()
			for i, k in { "Turbo", "Mega" } do
				if roll >= (i - 1) * PACK_SHARE and roll < i * PACK_SHARE then
					local price = CatchRules.Price(reach, k)
					if stock[k] < 1 and price <= income * 60 * PACK_MINUTES and coins >= price then
						coins -= price
						stock[k] += GameConfig.Catch.PerBuy
					end
					if stock[k] >= 1 then
						stock[k] -= 1
						kind = k
					end
				end
			end
			local position = if math.random() < BLIND
				then math.random()
				else math.max(0, 1 - math.abs(gauss()) * SPREAD)
			local wind = ThrowRules.WindMetres(math.random(), math.random())
			local plain = #shown == 0 -- шаги обучения 1–3: ветер только попутный, ни Легендарных, ни босса
			wind = if plain then math.abs(wind) else wind
			local shot = ThrowRules.Shot(strength, position, kind, wind)
			shots += 1
			if shots > LESSON then
				local training = GameConfig.Throw.Training
				strength += second * (if ThrowRules.Quality(position) >= 1 then training.Perfect else training.Land)
			end
			local zone, depth, extra = ThrowRules.Landing(shot.total)
			for z = 1, zone do
				out.zone[z] = out.zone[z] or minute
			end
			local biome, stage = ThrowRules.Biome(zone), ThrowRules.StageOf(zone)
			local luck = ThrowRules.Luck(depth, stage, extra, GameTime.At(from + t).phase == "Night")
			local rarity = ThrowRules.RollCreature(biome, luck, stage, math.random(), plain)
			for _ = 2, ThrowRules.Rolls(kind) do
				rarity = ThrowRules.Better(rarity, ThrowRules.RollCreature(biome, luck, stage, math.random(), plain))
			end
			local won, meter = ThrowRules.BossStep(meters[biome], math.random(), stage)
			meters[biome] = meter
			if won and not plain then
				boss = math.max(boss, ThrowRules.BossIncome(zone))
				out.boss = out.boss or minute
			end
			local gain = math.floor(ThrowRules.RarityIncome(zone, rarity) + 0.5)
			local hatch = if plain then t else t + HatchRules.Seconds(ThrowRules.SellPrice(gain))
			keep(gain, rarity, hatch)
		end
		-- покупка: самое дешёвое из гантели и музея
		local next1 = if dumbbell < Progression.Dumbbell.MaxLevel
			then Progression.Dumbbell.Prices[dumbbell]
			else math.huge
		local next2 = MuseumRules.Price(GameConfig, museum) or math.huge
		if next1 <= next2 and coins >= next1 then
			coins -= next1
			dumbbell += 1
			out.dumbbell[dumbbell] = minute
		elseif next2 < next1 and coins >= next2 then
			coins -= next2
			museum += 1
			out.museum[museum] = minute
		end
		if t >= nextDoom then
			nextDoom += cycle
			if ROBOT then
				local best = GameConfig.Neighbor.Monsters[1]
				keep(math.floor(ThrowRules.RarityIncome(reach, best) + 0.5), best, t)
				coins += plainIncome * GameConfig.Raid.MorningSeconds
			elseif math.random() < LOSS and #shown > 0 then
				table.remove(shown, 1)
			end
		end
		if out.power[ThrowRules.Zones] and dumbbell >= 6 then
			break
		end
	end
	return out
end

local runs = {}
local function play(times: number, money: number)
	math.randomseed(20261224)
	for i = 1, RUNS do
		runs[i] = run(times, money)
	end
end
local function median(pick): number?
	local list = {}
	for _, r in runs do
		table.insert(list, pick(r) or math.huge)
	end
	table.sort(list)
	local value = list[math.ceil(#list / 2)]
	return if value < math.huge then value else nil
end
local function show(x: number?): string
	return if x then ("%3d"):format(math.floor(x + 0.5)) else "  —"
end

if STORE then
	-- владелец (D143): сила дошла до зоны 12, минуты
	local PLAN = { { 1, 1, 200 }, { 2, 1, 149 }, { 4, 1, 112 }, { 8, 1, 94 }, { 16, 1, 77 }, { 16, 2, 62 } }
	local worst = 0
	print(
		("Темп с магазином: %d прогонов, медиана, минуты до зоны 12"):format(
			RUNS
		)
	)
	for _, row in PLAN do
		play(row[1], row[2])
		local power = median(function(r)
			return r.power[ThrowRules.Zones]
		end)
		local first = median(function(r)
			return r.zone[ThrowRules.Zones]
		end)
		local off = if power then power / row[3] - 1 else math.huge
		worst = math.max(worst, math.abs(off))
		print(
			("%s сила ×%d, деньги ×%d: сила дошла %s, у владельца %d (%+.0f %%); первое падение %s"):format(
				if math.abs(off) <= 0.15 then "ок  " else "МИМО",
				row[1],
				row[2],
				show(power),
				row[3],
				off * 100,
				show(first)
			)
		)
	end
	process.exit(if worst > 0.15 then 1 else 0)
end
play(1, 1)

print(("Темп: %d прогонов, медиана, минуты"):format(RUNS))
print("зона | первое падение | сила дошла")
local zone12, power12
for zone = 1, ThrowRules.Zones do
	local first = median(function(r)
		return r.zone[zone]
	end)
	local power = median(function(r)
		return r.power[zone]
	end)
	zone12, power12 = first, power
	print(("%4d | %s            | %s"):format(zone, show(first), show(power)))
end
local bad = 0
local function compare(name: string, value: number?, target: number)
	local off = if value then math.abs(value - target) / target else math.huge
	-- первая гантель — минуты: на ней разница в пару минут не считается расхождением
	local ok = off <= 1 / 3 or (value ~= nil and math.abs(value - target) <= 3)
	bad += if ok then 0 else 1
	print(("%s %s: %s мин, цель %d"):format(if ok then "ок  " else "МИМО", name, show(value), target))
end
compare("первое падение в зону 12", zone12, TARGET.zone12)
compare("сила дошла до зоны 12", power12, TARGET.power12)
for level = 2, 6 do
	compare(
		("гантель %d"):format(level),
		median(function(r)
			return r.dumbbell[level]
		end),
		TARGET.dumbbell[level]
	)
end
local museum = {}
for level = 2, 10 do
	table.insert(
		museum,
		show(median(function(r)
			return r.museum[level]
		end))
	)
end
print("музей, уровни 2…10: " .. table.concat(museum, " "))
print("первый босс: " .. show(median(function(r)
	return r.boss
end)))
process.exit(if bad > 0 then 1 else 0)
