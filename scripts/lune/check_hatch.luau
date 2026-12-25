--!nocheck
-- Вылупление без Studio (D130, docs/LIVE_PLAN.md ч. 3): срок по цене продажи (Shared/HatchRules) на числах игры — зоны
-- 1, 4, 8, 12 и четыре редкости; дороже — никогда не быстрее; округление; мусор — 20 с; срок закрыт / осталось.
-- Запуск: lune run scripts/lune/check_hatch.luau. Ошибка — код возврата 1.

local process = require("@lune/process")

local Env = require("./env")
Env.UseSet("X3")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local GameTime = Env.Require("ReplicatedStorage.Shared.GameTime")
local HatchRules = Env.Require("ReplicatedStorage.Shared.HatchRules")
local Rarities = Env.Require("ReplicatedStorage.Shared.Config.Rarities")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")

local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

-- Срок особи зоны zone и редкости rarity — по цене продажи, как в ThrowService.resolve.
local function seconds(zone: number, rarity: string): number
	return HatchRules.Seconds(ThrowRules.SellPrice(ThrowRules.RarityIncome(zone, rarity)))
end

-- Таблица дизайнера: Обычный, Редкий, Эпический, Легендарный.
local WANT = {
	[1] = { "0:20", "0:30", "0:50", "1:20" },
	[4] = { "0:30", "0:50", "1:20", "2:10" },
	[8] = { "1:10", "1:50", "2:50", "4:30" },
	[12] = { "2:30", "3:50", "6:00", "9:40" },
}
for zone, row in WANT do
	for i, rarity in Rarities.Order do
		local got = GameTime.Clock(seconds(zone, rarity))
		check(got == row[i], ("зона %d %s: %s, ждали %s"):format(zone, rarity, got, row[i]))
	end
end
for i, rarity in Rarities.Order do
	for zone = 1, #GameConfig.Zones do
		local s = seconds(zone, rarity)
		check(s >= Throw.Hatch.Seconds and s <= Throw.Hatch.Max, ("зона %d %s: %d с вне пределов"):format(zone, rarity, s))
		check(zone == 1 or s >= seconds(zone - 1, rarity), ("зона %d %s быстрее прошлой зоны"):format(zone, rarity))
		check(i == 1 or s >= seconds(zone, Rarities.Order[i - 1]), ("зона %d %s быстрее прошлой редкости"):format(zone, rarity))
	end
end

-- Дороже — не быстрее, по всем ценам; шаг 5 с до минуты, дальше 10 с.
local last, price = 0, 1
while price < 1e12 do
	local s = HatchRules.Seconds(price)
	check(s >= last, ("цена %d: %d с после %d"):format(price, s, last))
	check(s % (if s < 60 then 5 else 10) == 0, ("цена %d: %d с не округлены"):format(price, s))
	last = s
	price = math.ceil(price * 1.03)
end
check(last == Throw.Hatch.Max, "самый дорогой — не " .. Throw.Hatch.Max)
check(HatchRules.Seconds(1) == 20 and HatchRules.Seconds(3000) == 20, "самый дешёвый — не 20 с")

for name, bad in { ["nil"] = false, ["строка"] = "3000", nan = 0 / 0, ["минус"] = -5, ["ноль"] = 0, inf = math.huge, t = {} } do
	check(HatchRules.Seconds(if bad == false then nil else bad) == 20, "мусор вместо цены: " .. name)
end

check(HatchRules.Closed(100, 99) and not HatchRules.Closed(100, 100) and not HatchRules.Closed(100, 101), "закрыт до срока")
check(not HatchRules.Closed(nil, 5) and not HatchRules.Closed("9", 5) and not HatchRules.Closed(0 / 0, 5), "нет срока — открыт")
check(not HatchRules.Closed(math.huge, 5), "бесконечный срок — открыт")
check(HatchRules.Left(100, 60) == 40 and HatchRules.Left(100, 160) == 0 and HatchRules.Left(nil, 1) == 0, "осталось")
check(HatchRules.Ball("Turbo") == "Turbo" and HatchRules.Ball("Mega") == "Mega", "вид Ловибума")
check(HatchRules.Ball("Cube") == "Boom" and HatchRules.Ball(nil) == "Boom" and HatchRules.Ball(3) == "Boom", "незнакомый — Бум")

print(("Вылупление: проверок %d, ошибок %d"):format(passed + failed, failed))
process.exit(if failed > 0 then 1 else 0)
