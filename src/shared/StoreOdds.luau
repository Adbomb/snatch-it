--!strict
-- Шансы одного выстрела для кнопки «Odds» магазина (D143), чистые функции: каждый монстр зоны по редкостям и босс для
-- выбранного Ловибума. Своих чисел здесь нет — всё из ThrowRules, теми же функциями, что у сервера (ThrowService).
-- За выстрел розыгрышей два: монстр (вид × редкость, в сумме 1) и отдельно босс вдобавок (выпал или нет, в сумме 1).
-- Точность — по правилу Roblox о платных случайных предметах (production/monetization/paid-random-items): все исходы с
-- процентами до покупки, длинные дроби — не меньше четырёх знаков после первой значащей цифры и приписка об округлении.
-- Каждое число округлено само по себе, под сумму 100 % ничего не подгоняется. Проверка — scripts/lune/check_store.luau.
-- Зависит от Config/Items, Config/Rarities, Config/Throw, Shared/ThrowRules.

local Items = require(script.Parent.Config.Items) :: any
local Rarities = require(script.Parent.Config.Rarities)
local Throw = require(script.Parent.Config.Throw)
local ThrowRules = require(script.Parent.ThrowRules)

local StoreOdds = {}

-- Виды Ловибумов на вкладках окна: платные.
StoreOdds.Kinds = { "Turbo", "Mega", "Omega" }
StoreOdds.DIGITS = 5 -- значащих цифр в процентах: первая и ещё четыре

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

-- «35.512%», «0.30713%»: первая значащая цифра и ещё четыре; ровные 0 и 100 — без дробной части.
function StoreOdds.Percent(chance: number): string
	local percent = chance * 100
	if percent <= 0 then
		return "0%"
	elseif percent >= 100 - 1e-9 then
		return "100%"
	end
	local places = math.max(0, StoreOdds.DIGITS - 1 - math.floor(math.log10(percent)))
	return ("%." .. places .. "f%%"):format(percent)
end

return StoreOdds
