--!nocheck
-- Доход по зонам без Roblox Studio (D113 п. 7): монет в минуту от монстра среднего броска — Бум, середина зоны, без
-- босса. Числа не зависят от видов: средние зон 1–12 закреплены в Progression.CreatureIncome.ByBoss.
-- Запуск из корня репозитория: lune run scripts/lune/zone_income.luau [зона с] [зона по].

local process = require("@lune/process")

local Env = require("./env")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")

for zone = tonumber(process.args[1]) or 1, tonumber(process.args[2]) or 12 do
	local biome, stage = ThrowRules.Biome(zone), ThrowRules.StageOf(zone)
	local weights = ThrowRules.CreatureWeights(biome, ThrowRules.Luck(0.5, stage), "Boom", stage)
	local sum, each = 0, {}
	for i, rarity in Rarities.Order do
		local income = ThrowRules.RarityIncome(biome, rarity, stage)
		sum += weights[i] * income
		table.insert(each, ("%s %.2f (%.2f%%)"):format(rarity, income * 60, weights[i] * 100))
	end
	print(("зона %2d: %.1f | %s"):format(zone, sum * 60, table.concat(each, ", ")))
end
