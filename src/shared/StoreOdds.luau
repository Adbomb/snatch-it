--!strict
-- Шансы одного выстрела для кнопки «Odds» магазина (D143), чистые функции: каждый монстр зоны по редкостям и босс для
-- выбранного Ловибума. Своих чисел здесь нет — всё из ThrowRules, теми же функциями, что у сервера (ThrowService).
-- За выстрел розыгрышей два: монстр (вид × редкость, в сумме 1) и отдельно босс вдобавок (выпал или нет, в сумме 1).
-- Правила Roblox для платных случайных предметов: все исходы с процентами до покупки, в сумме ровно 100 %. Показ — по
-- слову владельца (2026-12-30): два знака после точки, сумма на экране ровно 100 %. Проверка — scripts/lune/check_store.luau.
-- Зависит от Config/Items, Config/Rarities, Config/Throw, Shared/ThrowRules.

local Items = require(script.Parent.Config.Items) :: any
local Rarities = require(script.Parent.Config.Rarities)
local Throw = require(script.Parent.Config.Throw)
local ThrowRules = require(script.Parent.ThrowRules)

local StoreOdds = {}

-- Виды Ловибумов на вкладках окна: платные.
StoreOdds.Kinds = { "Turbo", "Mega", "Omega" }
StoreOdds.PLACES = 2 -- знаков после точки

-- Условия выстрела: зона приземления, глубина в ней 0…1, метры за концом карты, лунная ночь, счётчик босса 0…1.
export type Shot = { zone: number, depth: number, extra: number, moon: boolean, meter: number }
export type Item = {
	id: string,
	name: string,
	chances: { number }, -- по Rarities.Order, доли 0…1
	total: number,
}
export type Odds = {
	luck: number,
	rolls: number,
	items: { Item },
	rarities: { number }, -- шанс редкости, все монстры вместе
	boss: number, -- шанс босса с этого выстрела вместе со счётчиком
	bossStep: number, -- столько прибавит к счётчику выстрел без босса
}

function StoreOdds.Of(kind: string, shot: Shot): Odds
	local zone = math.clamp(math.floor(shot.zone), 1, ThrowRules.Zones)
	local biome, stage = ThrowRules.Biome(zone), ThrowRules.StageOf(zone)
	-- метры за концом карты бывают только в конце последней зоны (ThrowRules.Landing)
	local extra = if zone == ThrowRules.Zones then math.clamp(shot.extra, 0, Throw.Distance.ExtraMax) else 0
	local depth = if extra > 0 then 1 else math.clamp(shot.depth, 0, 1)
	local luck = ThrowRules.Luck(depth, stage, extra, shot.moon)
	local rarities: { number } = {}
	for i, rarity in Rarities.Order do
		rarities[i] = ThrowRules.Chance(biome, luck, kind, rarity, stage)
	end
	local items: { Item } = {}
	for _, entry in ThrowRules.Pool(zone) do
		local chances: { number } = {}
		for i, chance in rarities do
			chances[i] = chance * entry.weight
		end
		table.insert(
			items,
			{ id = entry.id, name = Items[entry.id].displayName, chances = chances, total = entry.weight }
		)
	end
	local bossStep = ThrowRules.BossChance(stage)
	return {
		luck = luck,
		rolls = ThrowRules.Rolls(kind),
		items = items,
		rarities = rarities,
		-- набралась единица — босс точно (ThrowRules.BossStep)
		boss = if math.clamp(shot.meter, 0, 1) + bossStep >= 1 - 1e-9 then 1 else bossStep,
		bossStep = bossStep,
	}
end

-- Знаков после точки у процентов percent: два; мельче 0,01 % — столько, чтобы не вышел ноль.
local function places(percent: number): number
	if percent <= 0 or percent >= 10 ^ -StoreOdds.PLACES then
		return StoreOdds.PLACES
	end
	return math.ceil(-math.log10(percent) - 1e-9)
end

-- Целое число долей процента (10^digits в одном проценте) — текстом; ровные 0 и 100 — без дробной части.
local function write(units: number, digits: number): string
	local one = 10 ^ digits
	if units == 0 or units == 100 * one then
		return ("%d%%"):format(units / one)
	end
	return ("%." .. digits .. "f%%"):format(units / one)
end

-- «35.51%», «0.004%». Почти 100 — не «100%»: сто бывает только у точного исхода.
function StoreOdds.Percent(chance: number): string
	local percent = math.clamp(chance * 100, 0, 100)
	local digits = places(percent)
	local units = math.round(percent * 10 ^ digits)
	if percent < 100 - 1e-9 then
		units = math.min(units, 100 * 10 ^ digits - 1)
	end
	return write(units, digits)
end

-- Два исхода одного розыгрыша, выпал и нет: в сумме на экране ровно 100 %.
function StoreOdds.Pair(chance: number): (string, string)
	local percent = math.clamp(chance * 100, 0, 100)
	local digits = math.max(places(percent), places(100 - percent))
	local whole = 100 * 10 ^ digits
	local units = math.round(percent * 10 ^ digits)
	return write(units, digits), write(whole - units, digits)
end

-- Целые числа рядом с values, в сумме ровно whole: вниз, остаток — самым большим дробным частям.
local function apportion(values: { number }, whole: number): { number }
	local out: { number }, order: { number } = {}, {}
	local left = whole
	for i, value in values do
		out[i] = math.floor(value + 1e-6)
		left -= out[i]
		order[i] = i
	end
	table.sort(order, function(a, b)
		local fa, fb = values[a] - out[a], values[b] - out[b]
		return if math.abs(fa - fb) > 1e-6 then fa > fb else a < b
	end)
	for i = 1, left do
		out[order[i]] += 1
	end
	return out
end

-- Таблица на экране: строка на монстра (редкости и «всего»), последняя — все монстры вместе. Округлено так, что сходится
-- всё: редкости монстра — с его «всего», столбцы — с последней строкой, итог — ровно 100 %; каждое число отличается от
-- точного меньше чем на 0,01 %. Появится шанс мельче 0,01 % — знаков прибавится у всей таблицы, иначе сумма не сошлась бы.
function StoreOdds.Table(odds: Odds): { { string } }
	local digits = StoreOdds.PLACES
	for _, item in odds.items do
		for _, chance in item.chances do
			digits = math.max(digits, places(chance * 100))
		end
	end
	local whole = 100 * 10 ^ digits
	local exact: { { number } }, cells: { { number } } = {}, {}
	local totals: { number } = {}
	for i, item in odds.items do
		exact[i], cells[i] = {}, {}
		totals[i] = item.total * whole
		for r, chance in item.chances do
			exact[i][r] = chance * whole
			cells[i][r] = math.floor(exact[i][r] + 1e-6)
		end
	end
	local rarities: { number } = {}
	for r, chance in odds.rarities do
		rarities[r] = chance * whole
	end
	local right, bottom = apportion(totals, whole), apportion(rarities, whole)
	-- сколько долей не хватает каждому столбцу; доли строк расставляются так, чтобы клетка выросла не больше чем на одну
	local need = table.clone(bottom)
	local added: { { number } } = {}
	for i, row in cells do
		added[i] = {}
		for r, units in row do
			need[r] -= units
			added[i][r] = 0
		end
	end
	local function place(i: number, seen: { [number]: boolean }, most: number): boolean
		local order = {}
		for r in need do
			order[r] = r
		end
		table.sort(order, function(a, b)
			local fa, fb = exact[i][a] - cells[i][a], exact[i][b] - cells[i][b]
			return if math.abs(fa - fb) > 1e-6 then fa > fb else a < b
		end)
		for _, r in order do
			if seen[r] or added[i][r] >= most then
				continue
			end
			seen[r] = true
			local free = need[r] > 0
			if free then
				need[r] -= 1
			else -- столбец полон: пусть другая строка отдаст ему свою долю и найдёт себе другой
				for other in cells do
					if other ~= i and added[other][r] > 0 and place(other, seen, most) then
						added[other][r] -= 1
						free = true
						break
					end
				end
			end
			if free then
				added[i][r] += 1
				return true
			end
		end
		return false
	end
	for i, row in cells do
		local left = right[i]
		for _, units in row do
			left -= units
		end
		for _ = 1, left do
			local most = 1
			while not place(i, {}, most) do
				most += 1
			end
		end
	end
	local out: { { string } } = {}
	for i, row in cells do
		out[i] = {}
		for r, units in row do
			out[i][r] = write(units + added[i][r], digits)
		end
		table.insert(out[i], write(right[i], digits))
	end
	local last: { string } = {}
	for r, units in bottom do
		last[r] = write(units, digits)
	end
	table.insert(last, write(whole, digits))
	table.insert(out, last)
	return out
end

return StoreOdds
