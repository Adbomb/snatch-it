--!nocheck
-- Проверка окна «Магазин» (D121, D122, LOGIC_PLAN 3г) без Roblox Studio: 32 числа таблицы «Odds» (UI/ShopOdds.Rows —
-- те же, что на экране) против сверки заказчика, ±0.05 после округления до 0.1; у Бума и Турбо одни шансы, у зон одной
-- ступени — тоже; цены наборов по зонам и порогам силы — из таблицы плана, Мега — 1.5 цены Турбо, дальше конца карты — цена
-- зоны 12; покупка по цене с экрана: хватает монет, запас 7…9 не вмещает набор, цена выросла — отказ.
-- Запуск из корня репозитория: lune run scripts/lune/check_shop.luau.

local process = require("@lune/process")

local Env = require("./env")

local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local Progression = Env.Require("ReplicatedStorage.Shared.Config.Progression")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local CatchRules = Env.Require("ReplicatedStorage.Shared.CatchRules")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")
local ShopOdds = Env.Require("StarterPlayer.StarterPlayerScripts.Client.UI.ShopOdds")

local Catch = GameConfig.Catch

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	else
		passed += 1
	end
end

print("· таблица «Odds»")
do
	-- сверка заказчика: столбец → строка → Обычный, Редкий, Эпический, Легендарный, %
	local PLAN = {
		{
			{ 64.5, 28.2, 6.9, 0.3 },
			{ 62.5, 29.3, 7.7, 0.4 },
			{ 60.8, 30.3, 8.5, 0.5 },
			{ 57.8, 31.0, 9.3, 2.0 },
		},
		{
			{ 41.6, 44.4, 13.3, 0.7 },
			{ 39.1, 45.3, 14.8, 0.8 },
			{ 36.9, 46.0, 16.1, 0.9 },
			{ 33.4, 45.4, 17.4, 3.9 },
		},
	}
	local ZONES = { "1 5 9", "2 6 10", "3 7 11", "4 8 12" }
	local rows = ShopOdds.Rows()
	check(#rows == #ZONES and #ShopOdds.Columns == #PLAN, "4 строки и 2 столбца")
	check(table.concat(Rarities.Order, " ") == "Common Rare Epic Legendary", "порядок редкостей")
	local numbers = 0
	for r, row in rows do
		check(table.concat(row.zones, " ") == ZONES[r], ("строка %d — зоны %s"):format(r, ZONES[r]))
		for c, odds in row.odds do
			for j, plan in PLAN[c][r] do
				local shown = math.floor(odds[j] * 10 + 0.5) / 10
				numbers += 1
				check(
					math.abs(shown - plan) <= 0.05,
					("%s, зоны %s, %s: %.1f, в плане %.1f"):format(
						ShopOdds.Columns[c].title,
						ZONES[r],
						Rarities.Order[j],
						shown,
						plan
					)
				)
			end
		end
	end
	check(numbers == 32, "чисел в таблице 32")
	-- одна строка — на все свои зоны, один столбец — на все свои виды
	for c, column in ShopOdds.Columns do
		for _, kind in column.kinds do
			for zone = 1, ThrowRules.Zones do
				local stage = ThrowRules.StageOf(zone)
				local luck = ThrowRules.Luck(0.5, stage)
				for j, rarity in Rarities.Order do
					local chance = ThrowRules.Chance(ThrowRules.Biome(zone), luck, kind, rarity, stage) * 100
					check(
						math.abs(chance - rows[stage].odds[c][j]) < 1e-9,
						("%s, зона %d, %s — как в таблице"):format(kind, zone, rarity)
					)
				end
			end
		end
	end
end

print("· цены")
do
	local TURBO = { 5e3, 12e3, 30e3, 80e3, 140e3, 250e3, 500e3, 1e6, 2e6, 3.5e6, 6e6, 10e6 }
	check(ThrowRules.Zones == #TURBO, "цен столько же, сколько зон на карте")
	for zone, price in TURBO do
		local at = ThrowRules.ReachZone(Progression.ZoneStrength[zone])
		check(at == zone, ("сила на пороге зоны %d достаёт до неё"):format(zone))
		check(CatchRules.Price(at, "Turbo") == price, ("Турбо, зона %d — %d"):format(zone, price))
		check(
			CatchRules.Price(at, "Mega") == price * 1.5,
			("Мега, зона %d — 1.5 цены Турбо"):format(zone)
		)
	end
	check(
		CatchRules.Price(ThrowRules.ReachZone(1e12), "Turbo") == TURBO[#TURBO],
		"дальше конца карты — цена последней зоны"
	)
	check(CatchRules.Price(1, "Boom") == nil, "Бум не продаётся")
end

print("· покупка по цене с экрана")
do
	local price = CatchRules.Price(3, "Turbo")
	check(
		CatchRules.CheckBuy(3, "Turbo", price, price, {}) == price,
		"монет ровно на набор — куплено"
	)
	check(
		CatchRules.CheckBuy(3, "Turbo", price, price - 1, {}) == nil,
		"не хватает монеты — отказ"
	)
	for stock = 0, Catch.MaxStock do
		local bought = CatchRules.CheckBuy(3, "Turbo", price, price, { Turbo = stock }) ~= nil
		check(bought == (stock <= 6), ("запас %d из 9"):format(stock))
	end
	local _, reason = CatchRules.CheckBuy(4, "Turbo", price, 1e9, {})
	check(reason == "Price changed", "сила доросла до новой зоны — «Price changed»")
end

print(("Итог: проверок %d, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
