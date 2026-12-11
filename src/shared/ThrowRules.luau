-- Правила «броска вдаль» (D75), чистые функции для сервера, клиента и проверок. Случайные числа и время даёт
-- вызывающий (сервер): здесь только расчёт.
--   трасса    — Metres (дальность по силе), Mark (отметка зоны), Landing (зона и глубина приземления), Biome и
--               StageOf (биом и ступень I–IV зоны трассы, D76/D86);
--   шкала     — ScalePosition (где маркер в момент t), Quality (качество нажатия 0…1), PressTime (момент нажатия с
--               учётом задержки и защитой от подделки), AccuracyMult;
--   бросок    — Distance (сила × точность × вид, не дальше зоны уровня Ловибума), Luck (удача по глубине и ступени),
--               Hunt (охота вида: Бум — фарм, Турбо и Мега поднимают верхние редкости), SuggestLevel (подсказка
--               магазина), BestBuy («Лучший для тебя» в магазине, D87);
--   розыгрыш  — CreatureWeights / RollCreature (редкость существа биома, D37 + удача; Легендарные Свалки — только на
--               ступени IV, D82), FloorWeights / RollFloor (редкость этажа, D74 + удача), BossChance / IsBoss (шанс
--               босса по ступени), Chance и OneIn («1 из N» для экрана выпадения и окна шансов);
--   награда   — RarityBase / RarityIncome (D100: доход особи — по её редкости и биому, с калибровкой и ступенью),
--               IncomeStep / StageIncome (доход ступени, D87), BossIncome, SellPrice, AutoSell (фильтр авто-продажи);
--               Income — прежний доход этажа (D74), только для башни DEV до шага 4 плана D101;
--   башня     — SameFloor / HasFloor (DEV: двух одинаковых этажей — то же существо и та же редкость этажа — нет).
-- Проверка — scripts/lune/check_throw_rules.luau.
-- Зона — номер зоны трассы (D86: ступень биома, 1…40; на карте — GameConfig.Zones); биом — номер биома (1…10: босс,
-- коллекция Config/Items.boss, шансы D37, калибровка дохода).
-- Зависит от Config/GameConfig, Config/Throw, Config/Progression, Config/FloorRarity, Config/Rarities, Config/Items,
-- Shared/FloorRules.

local Config = script.Parent.Config
local FloorRarity = require(Config.FloorRarity)
local GameConfig = require(Config.GameConfig)
local Items = require(Config.Items)
local Progression = require(Config.Progression)
local Rarities = require(Config.Rarities)
local Throw = require(Config.Throw)
local FloorRules = require(script.Parent.FloorRules)

local ThrowRules = {}

ThrowRules.Zones = #GameConfig.Zones -- зоны на карте (первый выпуск — 12)

local function number(x: any): boolean
	return type(x) == "number" and x == x and x ~= math.huge and x ~= -math.huge
end

-- ---------- трасса ----------

-- Биом зоны трассы zone (1…10): каждые StagesPerBiome зон подряд — один биом (D76). Мусор — 1.
function ThrowRules.Biome(zone: number): number
	if not number(zone) or zone < 1 then
		return 1
	end
	return math.ceil(math.floor(zone) / GameConfig.StagesPerBiome)
end

-- Ступень биома I…IV (1…4) зоны трассы zone. Мусор — 1.
function ThrowRules.StageOf(zone: number): number
	if not number(zone) or zone < 1 then
		return 1
	end
	return (math.floor(zone) - 1) % GameConfig.StagesPerBiome + 1
end

-- Дальность броска без бонусов, м, по силе игрока.
function ThrowRules.Metres(strength: number): number
	local s = if number(strength) then math.max(0, strength) else 0
	return Throw.Metre.K * (1 + s) ^ Throw.Metre.Power
end

-- Отметка начала зоны zone на трассе, м: зона 1 — с нуля, дальше — дальность при пороге силы зоны (D76,
-- Progression.ZoneStrength); после зоны 40 — конец трассы.
function ThrowRules.Mark(zone: number): number
	if zone <= 1 then
		return 0
	end
	local strength = Progression.ZoneStrength[zone]
	return if strength then ThrowRules.Metres(strength) else Throw.EndMark
end

-- Зона приземления и глубина в ней (0 — у начала зоны, 1 — у конца) по дальности, м. level — уровень Ловибума (D75:
-- уровень N не улетает дальше зоны N): бросок, упёршийся в конец зоны level, остаётся в её конце (а не в начале
-- следующей зоны).
function ThrowRules.Landing(distance: number, level: number?): (number, number)
	local d = if number(distance) then math.clamp(distance, 0, Throw.EndMark) else 0
	local zone = 1
	for n = ThrowRules.Zones, 2, -1 do
		if d >= ThrowRules.Mark(n) then
			zone = n
			break
		end
	end
	if number(level) and zone > math.max(1, math.floor(level :: number)) then
		return math.max(1, math.floor(level :: number)), 1
	end
	local from, to = ThrowRules.Mark(zone), ThrowRules.Mark(zone + 1)
	return zone, math.clamp((d - from) / (to - from), 0, 1)
end

-- Разброс точки падения (владелец 2026-12-02) по четырём случайным числам 0…1 сервера: side — точка удара поперёк
-- трассы, доля полуширины каньона −Side…Side (с запасом на откат: место покоя не дальше Side); arc — множитель
-- высоты дуги; roll — откат после удара, стадов; angle — его направление, радианы (0 — вглубь трассы, −Z); bounce —
-- множитель высоты отскоков. Мусор вместо числа — середина.
function ThrowRules.Scatter(
	r1: number,
	r2: number,
	r3: number,
	r4: number,
	r5: number
): {
	side: number,
	arc: number,
	roll: number,
	angle: number,
	bounce: number,
}
	local function unit(x: any): number
		return if number(x) then math.clamp(x, 0, 1) else 0.5
	end
	local S = Throw.Scatter
	return {
		side = (unit(r1) * 2 - 1) * S.Side,
		arc = 1 + (unit(r2) * 2 - 1) * S.Arc,
		roll = S.Roll[1] + (S.Roll[2] - S.Roll[1]) * unit(r3),
		angle = unit(r4) * math.pi * 2,
		bounce = S.Bounce[1] + (S.Bounce[2] - S.Bounce[1]) * unit(r5),
	}
end

-- Место покоя после отката: точка удара поперёк (x, стадов от оси) и глубина в зоне длиной length стадов; откат roll
-- в направлении angle (0 — вглубь, −Z). Возвращает x места покоя (не дальше halfX — края разброса), смещение отката
-- (dx, dz) в мире и глубину места покоя 0…1 — по ней удача. limit — предел глубины (без limit — до конца зоны).
function ThrowRules.Rest(
	x: number,
	depth: number,
	length: number,
	halfX: number,
	roll: number,
	angle: number,
	limit: number?
): (number, number, number, number)
	local dx, dz = math.sin(angle) * roll, -math.cos(angle) * roll
	local restX = math.clamp(x + dx, -halfX, halfX)
	dx = restX - x
	local top = if number(limit) then math.clamp(limit :: number, 0, 1) else 1
	local d = if number(depth) then math.clamp(depth, 0, top) else 0
	local rest = math.clamp(d - dz / math.max(1, length), 0, top)
	dz = -(rest - d) * math.max(1, length)
	return restX, dx, dz, rest
end

-- ---------- шкала точности ----------

-- Положение маркера на шкале 0…1 через elapsed секунд после начала: ходит туда-обратно за period секунд, начиная с
-- доли phase (0…1) своего пути.
function ThrowRules.ScalePosition(elapsed: number, period: number, phase: number?): number
	if not number(elapsed) or not number(period) or period <= 0 then
		return 0
	end
	local turn = (math.max(0, elapsed) / period + (if number(phase) then phase :: number else 0)) % 1
	return if turn < 0.5 then turn * 2 else 2 - turn * 2
end

-- Качество нажатия 0…1 по положению маркера: 1 — в зоне «идеально» у середины шкалы, к краям — линейно до 0.
function ThrowRules.Quality(position: number): number
	if not number(position) then
		return 0
	end
	local p = math.clamp(position, 0, 1)
	local top = 1 - Throw.Scale.Perfect
	if p >= top - 1e-9 then -- граница зоны входит в неё (погрешность дробных чисел)
		return 1
	end
	return math.clamp(p / top, 0, 1)
end

-- Момент нажатия, который принимает сервер: заявленный клиентом claimed (время сервера в его оценке), но не раньше
-- «сейчас − LagCap» и не позже «сейчас». Мусор вместо числа — «сейчас».
function ThrowRules.PressTime(serverNow: number, claimed: any): number
	if not number(claimed) then
		return serverNow
	end
	return math.clamp(claimed, serverNow - Throw.Scale.LagCap, serverNow)
end

-- Множитель дальности за точность: качество 0…1 → 1 … 1 + Max.
function ThrowRules.AccuracyMult(quality: number): number
	local q = if number(quality) then math.clamp(quality, 0, 1) else 0
	return 1 + Throw.Accuracy.Max * q
end

-- ---------- бросок ----------

local function kindOf(kind: any): string
	return if type(kind) == "string" and Throw.KindRange[kind] then kind else "Boom"
end

-- Дальность броска, м: сила × точность × вид; Ловибум уровня level не летит дальше конца своей зоны level.
function ThrowRules.Distance(strength: number, quality: number, kind: string, level: number): number
	local lv = if number(level) then math.clamp(math.floor(level), 1, ThrowRules.Zones) else 1
	local d = ThrowRules.Metres(strength) * ThrowRules.AccuracyMult(quality) * Throw.KindRange[kindOf(kind)]
	return math.min(d, ThrowRules.Mark(lv + 1))
end

-- Удача броска по глубине в зоне приземления и её ступени: (×1 у начала зоны … ×(1 + Depth) у конца) ×
-- StageLuck[ступень] (D76, план п. 4; без ступени — I).
function ThrowRules.Luck(depth: number, stage: number?): number
	local f = if number(depth) then math.clamp(depth, 0, 1) else 0
	local k = if number(stage) then Throw.StageLuck[math.floor(stage :: number)] else nil
	return (1 + Throw.Luck.Depth * f) * (k or 1)
end

-- Охота вида Ловибума: множители весов верхних редкостей существ и этажей (Бум — 1 и 1).
function ThrowRules.Hunt(kind: any): (number, number)
	local hunt = Throw.KindHunt[kindOf(kind)]
	return hunt.creature, hunt.floor
end

-- Уровень Ловибума, который стоит купить: самая дальняя зона, до которой игрок добивает при любом нажатии.
function ThrowRules.SuggestLevel(strength: number): number
	return (ThrowRules.Landing(ThrowRules.Metres(strength)))
end

-- «Лучший для тебя» в магазине (D87 п.2): уровень и вид Ловибума под силу игрока. Сначала самый сильный вид (Мега →
-- Турбо → Бум): уровень — зона, до которой этот вид добивает при любом нажатии (дальность вида Throw.KindRange), и
-- набор по цене price(уровень, вид) игроку по карману. Не по карману ни один — Бум своего уровня (копить на него).
-- price — цена набора или nil (уровень не продаётся).
function ThrowRules.BestBuy(
	strength: number,
	coins: number,
	price: (level: number, kind: string) -> number?
): (number, string)
	local metres = ThrowRules.Metres(if number(strength) then strength else 0)
	local money = if number(coins) then coins else 0
	local kinds: { string } = {}
	for kind in Throw.KindRange do
		table.insert(kinds, kind)
	end
	table.sort(kinds, function(a, b)
		return Throw.KindRange[a] > Throw.KindRange[b]
	end)
	local boom = (ThrowRules.Landing(metres * Throw.KindRange.Boom))
	for _, kind in kinds do
		local level = (ThrowRules.Landing(metres * Throw.KindRange[kind]))
		local cost = price(level, kind)
		if cost and money >= cost then
			return level, kind
		end
	end
	return boom, "Boom"
end

-- ---------- розыгрыш ----------

local function step(luck: number?): number
	local l = if number(luck) then math.max(1, luck :: number) else 1
	return l ^ Throw.Luck.Power
end

local function tierOf(biome: number): { [string]: number }
	for _, tier in Progression.BossLoot.Tiers do
		if biome >= tier.from and biome <= tier.to then
			return tier.chances
		end
	end
	return Progression.BossLoot.Tiers[1].chances
end

-- Шансы редкости существа биома biome (в порядке Rarities.Order, в сумме 1): D37, вес каждой следующей редкости ×
-- удача^Power, веса верхних редкостей × охота вида kind (без kind — Бум). stage — ступень зоны (ThrowRules.StageOf; без
-- неё — I): на ступени Throw.StageLegendary у Легендарных свой вес weight среди редкостей (D83 п.2) — как у всех, ×
-- удача и охота.
function ThrowRules.CreatureWeights(biome: number, luck: number?, kind: string?, stage: number?): { number }
	local chances, s = tierOf(biome), step(luck)
	local hunt = ThrowRules.Hunt(kind)
	local rule = Throw.StageLegendary[biome]
	local staged = rule ~= nil and stage == rule.stage
	local weights, total = {}, 0
	for i, rarity in Rarities.Order do
		local base = if staged and rarity == "Legendary" then (rule :: any).weight else chances[rarity] or 0
		local w = base * s ^ (i - 1) * (if Throw.HuntCreatures[rarity] then hunt else 1)
		weights[i] = w
		total += w
	end
	for i, w in weights do
		weights[i] = w / total
	end
	return weights
end

-- Шансы редкости этажа (в порядке FloorRarity.Order, в сумме 1): D74 со сдвигом от редкости существа и от удачи,
-- веса верхних редкостей × охота вида kind (без kind — Бум).
function ThrowRules.FloorWeights(creatureRarity: string?, luck: number?, kind: string?): { number }
	local shift = (FloorRarity.Shift[creatureRarity or ""] or 1) * step(luck)
	local _, hunt = ThrowRules.Hunt(kind)
	local weights, total = {}, 0
	for i, key in FloorRarity.Order do
		local w = FloorRarity.Chance[key] * shift ^ (i - 1) * (if Throw.HuntFloors[key] then hunt else 1)
		weights[i] = w
		total += w
	end
	for i, w in weights do
		weights[i] = w / total
	end
	return weights
end

local function pick(weights: { number }, order: { string }, roll: number): string
	if not number(roll) then
		return order[1]
	end
	local acc = 0
	for i, w in weights do
		acc += w
		if roll < acc then
			return order[i]
		end
	end
	for i = #order, 1, -1 do -- roll ≥ 1 или накопленная погрешность: самая редкая из возможных
		if weights[i] > 0 then
			return order[i]
		end
	end
	return order[1]
end

-- Редкость существа биома biome: roll — случайное число 0 ≤ roll < 1 (сервер); stage — ступень зоны (без неё — I).
function ThrowRules.RollCreature(biome: number, luck: number?, kind: string?, roll: number, stage: number?): string
	return pick(ThrowRules.CreatureWeights(biome, luck, kind, stage), Rarities.Order, roll)
end

-- Редкость этажа: roll — случайное число 0 ≤ roll < 1 (сервер).
function ThrowRules.RollFloor(creatureRarity: string?, luck: number?, kind: string?, roll: number): string
	return pick(ThrowRules.FloorWeights(creatureRarity, luck, kind), FloorRarity.Order, roll)
end

-- Шанс босса биома с броска на ступени stage (D76, план п. 4; без ступени — I).
function ThrowRules.BossChance(stage: number?): number
	local k = if number(stage) then Throw.StageBoss[math.floor(stage :: number)] else nil
	return k or Throw.StageBoss[1]
end

-- Выпал ли босс биома: roll — своё случайное число 0 ≤ roll < 1 (сервер); stage — ступень зоны (без неё — I).
function ThrowRules.IsBoss(roll: number, stage: number?): boolean
	return number(roll) and roll >= 0 and roll < ThrowRules.BossChance(stage)
end

-- Шанс сочетания «существо редкости creatureRarity на этаже floorRarity» в биоме при удаче и виде Ловибума, доля
-- 0…1. Без floorRarity — шанс редкости существа. rolled — выпавшие редкости, которые в биоме становятся
-- creatureRarity (в коллекции нет своей редкости — выпадает ближайшая ниже, ThrowService.pool): их веса складываются;
-- без rolled — только своя. stage — ступень зоны (без неё — I), как у RollCreature.
function ThrowRules.Chance(
	biome: number,
	luck: number?,
	kind: string?,
	creatureRarity: string,
	floorRarity: string?,
	rolled: { string }?,
	stage: number?
): number
	if not table.find(Rarities.Order, creatureRarity) then
		return 0
	end
	local weights = ThrowRules.CreatureWeights(biome, luck, kind, stage)
	local p = 0
	for _, rarity in rolled or { creatureRarity } do
		local i = table.find(Rarities.Order, rarity)
		p += if i then weights[i] else 0
	end
	if floorRarity == nil then
		return p
	end
	local k = table.find(FloorRarity.Order, floorRarity)
	return if k then p * ThrowRules.FloorWeights(creatureRarity, luck, kind)[k] else 0
end

-- «1 из N» по шансу (доля 0…1): целое N ≥ 1; нулевой шанс — math.huge.
function ThrowRules.OneIn(chance: number): number
	if not number(chance) or chance <= 0 then
		return math.huge
	end
	return math.max(1, math.floor(1 / chance + 0.5))
end

-- ---------- награда ----------

local function incomeK(biome: number): number
	return Throw.IncomeK[biome] or 1
end

local commonMean: { [number]: number } = {}

-- Средний доход Обычного существа биома по каталогу: Progression.CreatureIncome (биомы 4–10) или коллекция биома в
-- Config/Items (без старых и невыпадающих). 0 — в биоме нет Обычных.
local function commonBase(biome: number): number
	if commonMean[biome] then
		return commonMean[biome]
	end
	local value = (Progression.CreatureIncome.ByBoss[biome] or {}).Common
	if not value then
		local sum, n = 0, 0
		for _, def in Items do
			if
				def.boss == biome
				and def.rarity == "Common"
				and not def.legacy
				and not def.noDrop
				and def.income > 0
			then
				sum += def.income
				n += 1
			end
		end
		value = if n > 0 then sum / n else 0
	end
	commonMean[biome] = value
	return value
end

local stepCache: { [number]: number } = {}

-- Шаг дохода биома r (D76 §3, D87 п.1): во сколько раз доход наград следующего биома больше, чем этого, — по среднему
-- Обычному существу; не больше того же шага с калибровкой IncomeK (ступень IV = r^0.6 всегда ниже ступени I следующего
-- биома, новая коллекция выгоднее). У последнего биома — шаг от предыдущего. Не меньше 1.
function ThrowRules.IncomeStep(biome: number): number
	if stepCache[biome] then
		return stepCache[biome]
	end
	local last = #GameConfig.Biomes
	local b = math.clamp(math.floor(biome), 1, last)
	local this, nextB = if b < last then b else b - 1, if b < last then b + 1 else b
	local a, c = commonBase(this), commonBase(nextB)
	local r = 1
	if a > 0 and c > 0 then
		local raw = c / a
		r = math.max(1, math.min(raw, raw * incomeK(nextB) / incomeK(this)))
	end
	stepCache[biome] = r
	return r
end

-- Множитель дохода ступени (D76 §3, D87 п.1): r^((ступень − 1)/5), ступень I — ×1. Без ступени (старые записи) — I.
function ThrowRules.StageIncome(biome: number, stage: number?): number
	local k = if number(stage) then math.clamp(math.floor(stage :: number), 1, GameConfig.StagesPerBiome) - 1 else 0
	return ThrowRules.IncomeStep(biome) ^ (k / 5)
end

-- Доход этажа в секунду (дробный): доход существа ÷ средний множитель этажа × множитель редкости этажа (D74) ×
-- калибровка биома существа (D75, D76) × доход ступени, где поймано (D87 п.1; без ступени — I).
function ThrowRules.Income(
	baseIncome: number,
	creatureRarity: string?,
	floorRarity: any,
	biome: number,
	stage: number?
): number
	return FloorRules.Income(baseIncome, creatureRarity, floorRarity)
		* incomeK(biome)
		* ThrowRules.StageIncome(biome, stage)
end

local legendary: { [number]: number } = {}

-- Средний доход Легендарного существа биома по каталогу: Progression.CreatureIncome (биомы 4–10) или коллекция биома в
-- Config/Items; в биомах без Легендарных — LegendaryOfEpic × средний Эпический.
function ThrowRules.LegendaryBase(biome: number): number
	if legendary[biome] then
		return legendary[biome]
	end
	local income = Progression.CreatureIncome
	local row = income.ByBoss[biome] or {}
	local value = row.Legendary
	if not value then
		local sums: { [string]: { number } } = { Legendary = { 0, 0 }, Epic = { 0, 0 } }
		for _, def in Items do
			local s = sums[def.rarity]
			if s and def.boss == biome and not def.legacy and def.income > 0 then
				s[1] += def.income
				s[2] += 1
			end
		end
		if sums.Legendary[2] > 0 then
			value = sums.Legendary[1] / sums.Legendary[2]
		else
			local epic = row.Epic or (if sums.Epic[2] > 0 then sums.Epic[1] / sums.Epic[2] else 0)
			value = epic * income.LegendaryOfEpic
		end
	end
	legendary[biome] = value
	return value
end

local means: { [number]: { [string]: number } } = {}

-- Средний доход особи редкости rarity в биоме по каталогу (D100: доход — от редкости особи и зоны, не от вида):
-- Progression.CreatureIncome (биомы 4–10) или коллекция биома в Config/Items (без старых и невыпадающих); Легендарный
-- без своих — LegendaryBase; другой редкости нет в каталоге — ближайшая ниже × CreatureIncome.Growth за ступень.
-- Неизвестная редкость — по Rarities.Normalize (Secret — Легендарный). 0 — в биоме нет существ.
function ThrowRules.RarityBase(biome: number, rarity: any): number
	local key = Rarities.Normalize(rarity)
	means[biome] = means[biome] or {}
	local cached = means[biome][key]
	if cached then
		return cached
	end
	local value: number
	if key == "Legendary" then
		value = ThrowRules.LegendaryBase(biome)
	else
		value = (Progression.CreatureIncome.ByBoss[biome] or {})[key]
		if not value then
			local sum, n = 0, 0
			for _, def in Items do
				if def.boss == biome and def.rarity == key and not def.legacy and not def.noDrop and def.income > 0 then
					sum += def.income
					n += 1
				end
			end
			if n > 0 then
				value = sum / n
			else
				local rank = table.find(Rarities.Order, key) or 1
				value = if rank > 1
					then ThrowRules.RarityBase(biome, Rarities.Order[rank - 1]) * Progression.CreatureIncome.Growth
					else 0
			end
		end
	end
	means[biome][key] = value
	return value
end

-- Доход особи в секунду (дробный, D100): средний доход её редкости в биоме × калибровка биома (D75, D76) × доход
-- ступени, где поймано (D87 п.1; без ступени — I). Матожидание по броску — как у D56: вид больше не важен.
function ThrowRules.RarityIncome(biome: number, rarity: any, stage: number?): number
	return ThrowRules.RarityBase(biome, rarity) * incomeK(biome) * ThrowRules.StageIncome(biome, stage)
end

-- Доход босса биома на крыше, в секунду (дробный): прежнее значение «Легендарный на Золотом этаже» — средний
-- Легендарный биома × Throw.Boss.IncomeMult × калибровка × ступень, где босс пойман (D76 §4; без ступени — I).
function ThrowRules.BossIncome(biome: number, stage: number?): number
	return ThrowRules.LegendaryBase(biome)
		* Throw.Boss.IncomeMult
		* incomeK(biome)
		* ThrowRules.StageIncome(biome, stage)
end

-- Цена продажи капсулы, монет: доход этажа за SellSeconds секунд, не меньше 1.
function ThrowRules.SellPrice(incomePerSecond: number): number
	local income = if number(incomePerSecond) then math.max(0, incomePerSecond) else 0
	return math.max(1, math.floor(income * Throw.SellSeconds + 0.5))
end

-- ---------- башня ----------

-- Одинаковые ли этажи: то же существо и та же редкость этажа (пустая редкость = Деревянный).
function ThrowRules.SameFloor(itemA: string, floorA: any, itemB: string, floorB: any): boolean
	return itemA == itemB and FloorRules.Normalize(floorA) == FloorRules.Normalize(floorB)
end

-- Есть ли уже такой этаж среди floors — списка { itemId = …, floor = … }.
function ThrowRules.HasFloor(floors: { { itemId: string, floor: any } }, itemId: string, floor: any): boolean
	for _, f in floors do
		if ThrowRules.SameFloor(f.itemId, f.floor, itemId, floor) then
			return true
		end
	end
	return false
end

export type SellFilter = { creature: string?, duplicates: boolean? }

-- Авто-продажа по фильтру игрока (D100): продаётся повтор (duplicate — тот же вид той же редкости уже в музее), если
-- включено duplicates, и награда, у которой редкость особи не выше filter.creature. Босс не продаётся никогда
-- (вызывающий его сюда не передаёт).
function ThrowRules.AutoSell(filter: SellFilter?, rarity: string, duplicate: boolean): boolean
	if type(filter) ~= "table" then
		return false
	end
	if duplicate and filter.duplicates == true then
		return true
	end
	local max = table.find(Rarities.Order, filter.creature :: any)
	if not max then
		return false
	end
	return Rarities.Rank(rarity) <= max
end

return ThrowRules
