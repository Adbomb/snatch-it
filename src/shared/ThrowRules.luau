-- Правила «броска вдаль» (D75; D121 «куда упал, там и ловишь»; D122 — доход зон), чистые функции для сервера, клиента и
-- проверок. Случайные числа и время даёт вызывающий (сервер): здесь только расчёт.
--   трасса    — Mark (начало зоны, м), Landing (зона, глубина и лишние метры), Biome и StageOf (биом и ступень I–IV);
--   дальность — PowerMetres (метры силы), PressMetres (метры за нажатие, новичку — мягче), WindMetres (ветер), Shot
--               (всё вместе, целые метры: сила + нажатие + вид + ветер), ReachZone (зона, куда достаёт сила, — по ней
--               цена Ловибумов);
--   шкала     — ScalePosition (где маркер в момент t), Quality (качество нажатия 0…1 — звук и надпись PERFECT),
--               PressTime (момент нажатия с учётом задержки и защитой от подделки);
--   розыгрыш  — Luck (удача по глубине, ступени, лишним метрам и луне), CreatureWeights / RollCreature / Better (редкость
--               существа биома, D37 + удача; у Меги — лучшая из двух), BossChance / BossStep (шанс босса и счётчик),
--               Pool / RollItem (вид), Chance и OneIn («1 из N»);
--   награда   — ZoneIncome, RarityIncome, ItemIncome, NativeZone, BossIncome (D122: доход = таблица[зона] × редкость,
--               биом вида не участвует), SellPrice, SellFilter, AutoSell.
-- Проверка — scripts/lune/check_throw_rules.luau.
-- Зона — номер зоны трассы (D86: ступень биома, 1…40; на карте — GameConfig.Zones); биом — номер биома (1…10: босс,
-- коллекция Config/Items.boss, шансы D37).
-- Зависит от Config/GameConfig, Config/Throw, Config/Progression, Config/Rarities, Config/Items.

local Config = script.Parent.Config
local GameConfig = require(Config.GameConfig)
local Items = require(Config.Items)
local Progression = require(Config.Progression)
local Rarities = require(Config.Rarities)
local Throw = require(Config.Throw)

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

-- Начало зоны zone на трассе, м: по Distance.Zone метров на зону.
function ThrowRules.Mark(zone: number): number
	return (math.max(1, zone) - 1) * Throw.Distance.Zone
end

-- Конец карты, м: дальше бросок ложится в конец последней зоны, лишние метры — в удачу.
ThrowRules.MapEnd = ThrowRules.Zones * Throw.Distance.Zone

-- Метры СИЛЫ (D121): сила ровно на пороге зоны n — ровно начало зоны n; между порогами — по логарифму (1 + сила), за
-- концом карты — тем же шагом, что в последней зоне, не выше Distance.PowerMax. Дробные.
function ThrowRules.PowerMetres(strength: number): number
	local s = if number(strength) then math.max(0, strength) else 0
	local marks = Progression.ZoneStrength
	local n = 1
	while n < ThrowRules.Zones and s >= marks[n + 1] do
		n += 1
	end
	local from, to = marks[n], marks[n + 1]
	local share = math.log((1 + s) / (1 + from)) / math.log((1 + to) / (1 + from))
	return math.min(Throw.Distance.PowerMax, (n - 1 + share) * Throw.Distance.Zone)
end

-- Зона, куда достаёт сила без нажатия, ветра и вида: 1…последняя зона карты. По ней — цена Ловибумов (D121).
function ThrowRules.ReachZone(strength: number): number
	local metres = math.floor(ThrowRules.PowerMetres(strength) + 0.5) -- как на экране: целые метры
	return math.clamp(math.floor(metres / Throw.Distance.Zone) + 1, 1, ThrowRules.Zones)
end

-- Зона приземления, глубина в ней (0 — у начала зоны, 1 — у конца) и лишние метры за концом карты (0…ExtraMax) по
-- дальности, м. За концом карты — конец последней зоны.
function ThrowRules.Landing(distance: number): (number, number, number)
	local d = if number(distance) then math.max(0, distance) else 0
	if d >= ThrowRules.MapEnd then
		return ThrowRules.Zones, 1, math.min(d - ThrowRules.MapEnd, Throw.Distance.ExtraMax)
	end
	local zone = math.floor(d / Throw.Distance.Zone) + 1
	return zone, d / Throw.Distance.Zone - (zone - 1), 0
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

-- Выпал босс (D138): место покоя x (стадов от оси) сжимается к оси трассы — не дальше Scatter.BossSide; глубина, откат и
-- удача — прежние. halfX — край обычного разброса.
function ThrowRules.BossSide(x: number, halfX: number): number
	if not number(x) or not number(halfX) or halfX <= 0 then
		return 0
	end
	return math.clamp(x / halfX, -1, 1) * Throw.Scatter.BossSide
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

-- Касание проверки (DevTools «ThrowPress <id> <место>»): жать ли на этом кадре. before и here — положение маркера кадром
-- раньше и сейчас, up — шёл ли он вверх до этого кадра, place — нужное место. На пути вверх — как только дошёл; повернул
-- вниз, не дойдя (ровно верх кадр не ловит), — тоже. Место уже позади — ждать следующего пути вверх.
function ThrowRules.PressNow(before: number, here: number, up: boolean, place: number): boolean
	if here >= before then
		return before < place and here >= place
	end
	return up and before < place
end

-- Качество нажатия 0…1 по положению маркера: 1 — в зоне PERFECT у верха шкалы, к низу — линейно до 0. Только звук и
-- надпись (D121): метры считает PressMetres.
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

-- ---------- бросок ----------

local function kindOf(kind: any): { Metres: number, Rolls: number }
	return if type(kind) == "string" and Throw.Kinds[kind] then Throw.Kinds[kind] else Throw.Kinds.Boom
end

-- Метры в месте p шкалы по точкам points: между ними — прямая.
local function along(points: { { number } }, p: number): number
	for i = #points - 1, 1, -1 do
		local a, b = points[i], points[i + 1]
		if p >= a[1] then
			return a[2] + (b[2] - a[2]) * (p - a[1]) / (b[1] - a[1])
		end
	end
	return points[1][2]
end

-- Метры за НАЖАТИЕ по месту маркера на шкале 0…1 (D121): по точкам Distance.Press, в зоне PERFECT — Distance.Perfect.
-- power — метры силы: меньше Distance.Novice.Till — мягче, при 0 — точки новичка (D125 п. 2). Мусор вместо места — низ
-- шкалы, вместо силы — новичок.
function ThrowRules.PressMetres(position: number, power: number): number
	local p = if number(position) then math.clamp(position, 0, 1) else 0
	local D = Throw.Distance
	if p >= D.Press[#D.Press][1] - 1e-9 then -- граница зоны входит в неё (погрешность дробных чисел)
		return D.Perfect
	end
	local novice = along(D.Novice.Press, p)
	local k = if number(power) then math.clamp(power / D.Novice.Till, 0, 1) else 0
	return novice + (along(D.Press, p) - novice) * k
end

-- ВЕТЕР, м, по двум независимым случайным числам 0…1 сервера: каждое — −Wind…+Wind, вместе — до ±2 × Wind.
function ThrowRules.WindMetres(r1: number, r2: number): number
	local function one(r: any): number
		return ((if number(r) then math.clamp(r, 0, 1) else 0.5) * 2 - 1) * Throw.Distance.Wind
	end
	return one(r1) + one(r2)
end

export type Shot = {
	power: number, -- метры силы
	press: number, -- метры за нажатие (со знаком)
	turbo: number, -- добавка вида Ловибума (Турбо)
	wind: number, -- ветер (со знаком)
	total: number, -- итог, не меньше Distance.Min
	least: boolean, -- сработал минимум: слагаемые в сумме меньше итога
}

-- Дальность выстрела, целые метры: СИЛА + НАЖАТИЕ + вид + ВЕТЕР. position — место маркера на шкале (не качество), wind —
-- WindMetres. Каждое слагаемое округлено, поэтому строка итога на экране всегда сходится.
function ThrowRules.Shot(strength: number, position: number, kind: string, wind: number): Shot
	local function whole(x: number): number
		return math.floor(x + 0.5)
	end
	local metres = ThrowRules.PowerMetres(strength)
	local power, press = whole(metres), whole(ThrowRules.PressMetres(position, metres))
	local turbo, gust = kindOf(kind).Metres, whole(if number(wind) then wind else 0)
	local sum = power + press + turbo + gust
	return {
		power = power,
		press = press,
		turbo = turbo,
		wind = gust,
		total = math.max(Throw.Distance.Min, sum),
		least = sum < Throw.Distance.Min,
	}
end

-- Удача броска: по глубине в зоне приземления (×1 у начала зоны … ×(1 + Depth) у конца) × StageLuck[ступень] (D76;
-- без ступени — I) × за лишние метры extra дальше конца карты (D121: + ExtraLuck за каждую сотню) × Luck.Moon в лунную
-- ночь (moon, D126 п. 11; решает сервер в момент нажатия).
function ThrowRules.Luck(depth: number, stage: number?, extra: number?, moon: boolean?): number
	local f = if number(depth) then math.clamp(depth, 0, 1) else 0
	local k = if number(stage) then Throw.StageLuck[math.floor(stage :: number)] else nil
	local far = if number(extra) then math.clamp(extra :: number, 0, Throw.Distance.ExtraMax) else 0
	local night = if moon then Throw.Luck.Moon else 1
	return (1 + Throw.Luck.Depth * f) * (k or 1) * (1 + Throw.Distance.ExtraLuck * far / Throw.Distance.Zone) * night
end

-- Сколько раз вид Ловибума разыгрывает редкость (остаётся лучшая): Мега — 2, остальные — 1.
function ThrowRules.Rolls(kind: any): number
	return kindOf(kind).Rolls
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

-- Шансы редкости существа биома biome с одного розыгрыша (в порядке Rarities.Order, в сумме 1): D37, вес каждой
-- следующей редкости × удача^Power. stage — ступень зоны (ThrowRules.StageOf; без неё — I): у Легендарных биомов 1–3 —
-- свой вес ступени (Throw.StageLegendary, D122). plain = true — Легендарных нет (обучение, шаги 1–3).
function ThrowRules.CreatureWeights(biome: number, luck: number?, stage: number?, plain: boolean?): { number }
	local chances, s = tierOf(biome), step(luck)
	local staged = Throw.StageLegendary[biome]
	local at = if number(stage) then math.clamp(math.floor(stage :: number), 1, GameConfig.StagesPerBiome) else 1
	local weights, total = {}, 0
	for i, rarity in Rarities.Order do
		local base = chances[rarity] or 0
		if rarity == "Legendary" then
			base = if plain then 0 elseif staged then staged[at] else base
		end
		local w = base * s ^ (i - 1)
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

-- Редкость существа биома biome с одного розыгрыша: roll — случайное число 0 ≤ roll < 1 (сервер); stage — ступень зоны
-- (без неё — I); plain — без Легендарных (обучение).
function ThrowRules.RollCreature(biome: number, luck: number?, stage: number?, roll: number, plain: boolean?): string
	return pick(ThrowRules.CreatureWeights(biome, luck, stage, plain), Rarities.Order, roll)
end

-- Более редкая из двух редкостей (Мега: «Rolls twice, keeps the rarer one»).
function ThrowRules.Better(a: string, b: string): string
	return if Rarities.Rank(b) > Rarities.Rank(a) then b else a
end

export type PoolItem = { id: string, weight: number }
local pools: { [number]: { PoolItem } } = {}

-- Кто ловится в зоне трассы zone и с какой долей (D110 п. 2, D113 п. 5): weight — доля вида, в сумме 1. Свои — виды
-- самой зоны (boss и stage), чужие — виды прошлых зон той же четвёрки и гости зоны из других четвёрок
-- (GameConfig.OwnMonsters.Guests, D132). Свой вид — в OwnTimes раз чаще чужого, но все свои вместе — не больше OwnMax. Нет чужих —
-- только свои, нет своих — только чужие, поровну. Пусто — в зоне некого ловить.
function ThrowRules.Pool(zone: number): { PoolItem }
	if pools[zone] then
		return pools[zone]
	end
	local cfg = GameConfig.OwnMonsters
	local biome, stage = ThrowRules.Biome(zone), ThrowRules.StageOf(zone)
	local own, others = {}, {}
	local guests = cfg.Guests[zone] or {}
	for id, def in Items do
		if def.stage and not def.noDrop and def.income > 0 then
			if def.boss == biome and def.stage == stage then
				table.insert(own, id)
			elseif (def.boss == biome and def.stage < stage) or table.find(guests, id) then
				table.insert(others, id)
			end
		end
	end
	table.sort(own)
	table.sort(others)
	local share = 0
	if #own > 0 then
		share = if #others == 0 then 1 else math.min(cfg.OwnMax, #own * cfg.OwnTimes / (#own * cfg.OwnTimes + #others))
	end
	local list: { PoolItem } = {}
	for _, id in own do
		table.insert(list, { id = id, weight = share / #own })
	end
	for _, id in others do
		table.insert(list, { id = id, weight = (1 - share) / #others })
	end
	pools[zone] = list
	return list
end

-- Вид монстра в зоне: roll — случайное число 0 ≤ roll < 1 (сервер). nil — ловить некого.
function ThrowRules.RollItem(zone: number, roll: number): string?
	local list = ThrowRules.Pool(zone)
	local acc = 0
	for _, item in list do
		acc += item.weight
		if roll < acc then
			return item.id
		end
	end
	return if #list > 0 then list[#list].id else nil
end

-- Шанс босса биома с броска на ступени stage (D122; без ступени — I).
function ThrowRules.BossChance(stage: number?): number
	local k = if number(stage) then Throw.StageBoss[math.floor(stage :: number)] else nil
	return k or Throw.StageBoss[1]
end

-- Босс и счётчик биома (D122): к счётчику meter (0…1, в профиле) прибавляется шанс зоны; набралась единица или выпал
-- бросок roll (своё случайное число 0 ≤ roll < 1, сервер) — босс, счётчик 0. Возвращает (босс?, новый счётчик).
function ThrowRules.BossStep(meter: number?, roll: number, stage: number?): (boolean, number)
	local chance = ThrowRules.BossChance(stage)
	local sum = (if number(meter) then math.clamp(meter :: number, 0, 1) else 0) + chance
	if sum >= 1 - 1e-9 or (number(roll) and roll >= 0 and roll < chance) then
		return true, 0
	end
	return false, sum
end

-- Шанс, что вид Ловибума kind принесёт особь редкости rarity, доля 0…1: у Меги — лучшая из двух розыгрышей. stage и
-- plain — как у RollCreature.
function ThrowRules.Chance(
	biome: number,
	luck: number?,
	kind: string?,
	rarity: string,
	stage: number?,
	plain: boolean?
): number
	local index = table.find(Rarities.Order, rarity)
	if not index then
		return 0
	end
	local weights = ThrowRules.CreatureWeights(biome, luck, stage, plain)
	local below = 0
	for i = 1, index - 1 do
		below += weights[i]
	end
	local rolls = ThrowRules.Rolls(kind)
	return (below + weights[index]) ^ rolls - below ^ rolls
end

-- «1 из N» по шансу (доля 0…1): целое N ≥ 1; нулевой шанс — math.huge.
function ThrowRules.OneIn(chance: number): number
	if not number(chance) or chance <= 0 then
		return math.huge
	end
	return math.max(1, math.floor(1 / chance + 0.5))
end

-- ---------- награда ----------

-- Доход Обычного монстра, пойманного в зоне zone, монет в секунду (Progression.ZoneIncome, D122). Мусор — зона 1.
function ThrowRules.ZoneIncome(zone: any): number
	local list = Progression.ZoneIncome
	return list[if number(zone) then math.clamp(math.floor(zone), 1, #list) else 1]
end

-- Доход особи редкости rarity из зоны zone в секунду (дробный, D122): таблица зоны × множитель редкости. Неизвестная
-- редкость — по Rarities.Normalize (Secret — Легендарный).
function ThrowRules.RarityIncome(zone: any, rarity: any): number
	return ThrowRules.ZoneIncome(zone) * (Progression.RarityIncome[Rarities.Normalize(rarity)] or 1)
end

-- Родная зона вида (его биом и ступень в Config/Items) — для записей без зоны поимки. Вида нет — 1.
function ThrowRules.NativeZone(itemId: any): number
	local def = Items[itemId]
	if not def or not def.boss then
		return 1
	end
	return (def.boss - 1) * GameConfig.StagesPerBiome + (def.stage or 1)
end

-- Доход особи вида itemId в секунду — целые монеты, как начисляется и как написано над экспонатом и на табличке
-- постамента: rarity пусто — редкость вида, zone — зона, где поймано (пусто — родная зона вида). У вида с доходом — не
-- меньше 1, у вида без дохода — 0.
function ThrowRules.ItemIncome(itemId: string, rarity: string?, zone: number?): number
	local def = Items[itemId]
	if not def or not def.boss or (def.income or 0) <= 0 then
		return 0
	end
	local at = if number(zone) then zone else ThrowRules.NativeZone(itemId)
	return math.max(1, math.floor(ThrowRules.RarityIncome(at, rarity or def.rarity) + 0.5))
end

-- Доход босса на крыше, в секунду (дробный): Легендарный зоны zone, где он пойман, × Throw.Boss.IncomeMult (D122).
function ThrowRules.BossIncome(zone: any): number
	return ThrowRules.RarityIncome(zone, Throw.Boss.Rarity) * Throw.Boss.IncomeMult
end

-- Цена продажи капсулы, монет: доход этажа за SellSeconds секунд, не меньше 1.
function ThrowRules.SellPrice(incomePerSecond: number): number
	local income = if number(incomePerSecond) then math.max(0, incomePerSecond) else 0
	return math.max(1, math.floor(income * Throw.SellSeconds + 0.5))
end

export type SellFilter = { below: number }

-- Фильтр авто-продажи из профиля или от клиента: { below = доход, монет в секунду } и ничего больше; иначе — nil
-- (выключена; прежние поля creature и duplicates отбрасываются).
function ThrowRules.SellFilter(filter: any): SellFilter?
	local below = if type(filter) == "table" then filter.below else nil
	return if number(below) and below > 0 then { below = below } else nil
end

-- Авто-продажа: награда приносит меньше filter.below. Редкости Sell.Keep (Легендарный) и босс не продаются никогда
-- (босса вызывающий сюда не передаёт).
function ThrowRules.AutoSell(filter: any, income: number, rarity: any): boolean
	local rule = ThrowRules.SellFilter(filter)
	return rule ~= nil and income < rule.below and not GameConfig.Sell.Keep[Rarities.Normalize(rarity)]
end

return ThrowRules
