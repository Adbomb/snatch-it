-- Магазин за Robux (D143): флаг, номера товаров, состав, числа. Здесь — единственное место с номерами товаров: id — с сайта
-- Roblox (созданы 2026-12-31, таблица — docs/DONATE_PRODUCTS.md). id = 0 — товара ещё нет: в опубликованной
-- игре он не виден. robux — цена для сайта; игроку цену показывает клиент из MarketplaceService.
-- Правила — Shared/StoreRules, вид — Config/UITokensStore, картинки — Config/StoreImages. Ни от чего не зависит.

local MINUTE = 60
local HOUR = 60 * MINUTE

-- kind: "Pass" — пропуск навсегда, "Product" — обычный товар. Что даёт:
--   strength — множитель силы; perk — "Money" | "Hatch" | "VIP";
--   lovibums, traps — вид → штук; minutes — столько минут дохода монетами; boost — секунды ×2 денег игроку;
--   party — секунды ×2 денег всему серверу; parts — набор из других товаров; once — один раз на профиль;
--   weekend — номер в круге выходных.
export type Product = {
	kind: string,
	id: number,
	robux: number,
	name: string,
	strength: number?,
	perk: string?,
	lovibums: { [string]: number }?,
	traps: { [string]: number }?,
	minutes: number?,
	boost: number?,
	party: number?,
	parts: { string }?,
	once: boolean?,
	weekend: number?,
}

local Products: { [string]: Product } = {
	-- пропуска
	Strength2 = { kind = "Pass", id = 2135910691, robux = 8, name = "×2 Strength", strength = 2 },
	Strength4 = { kind = "Pass", id = 2135824869, robux = 24, name = "×4 Strength", strength = 4 },
	Strength8 = { kind = "Pass", id = 2135702962, robux = 99, name = "×8 Strength", strength = 8 },
	Strength16 = { kind = "Pass", id = 2135864902, robux = 499, name = "×16 Strength", strength = 16 },
	Money2 = { kind = "Pass", id = 2136002486, robux = 349, name = "×2 Money", perk = "Money" },
	FastHatch = { kind = "Pass", id = 2136044492, robux = 149, name = "Fast Hatch", perk = "Hatch" },
	VIP = { kind = "Pass", id = 2135372240, robux = 199, name = "VIP", perk = "VIP" },
	-- Ловибумы
	Omega = { kind = "Product", id = 3757030919, robux = 99, name = "Omega", lovibums = { Omega = 3 } },
	Crate = { kind = "Product", id = 3757031344, robux = 79, name = "Big Crate", lovibums = { Turbo = 10, Mega = 10 } },
	-- ловушки
	Bubble = { kind = "Product", id = 3757031667, robux = 59, name = "Bubble Trap", traps = { Bubble = 5 } },
	Disco = { kind = "Product", id = 3757031966, robux = 59, name = "Disco Trap", traps = { Disco = 5 } },
	-- монеты
	Handful = { kind = "Product", id = 3757032199, robux = 49, name = "Handful", minutes = 10 },
	Bag = { kind = "Product", id = 3757032432, robux = 129, name = "Bag", minutes = 30 },
	Chest = { kind = "Product", id = 3757032676, robux = 299, name = "Chest", minutes = 90 },
	Boost = { kind = "Product", id = 3757032923, robux = 59, name = "Money Boost", boost = 30 * MINUTE },
	-- наборы
	Starter = {
		kind = "Product",
		id = 3757033182,
		robux = 99,
		name = "Starter Pack",
		parts = { "Bag", "Bubble", "Boost" },
		once = true,
	},
	Party = { kind = "Product", id = 3757033431, robux = 149, name = "Money Party", party = 15 * MINUTE },
	Weekend1 = {
		kind = "Product",
		id = 3757033791,
		robux = 299,
		name = "Weekend Deal",
		parts = { "Chest", "Bag" },
		weekend = 1,
	},
	Weekend2 = {
		kind = "Product",
		id = 3757034093,
		robux = 149,
		name = "Weekend Deal",
		parts = { "Bubble", "Disco", "Bag" },
		weekend = 2,
	},
	Weekend3 = {
		kind = "Product",
		id = 3757034426,
		robux = 299,
		name = "Weekend Deal",
		parts = { "Party", "Party", "Bag" },
		weekend = 3,
	},
}

return {
	-- true — магазин включён (владелец, 2026-12-31, D143 п. 16). false — в опубликованной игре магазин прежний
	-- (Controllers/ShopController): ни Omega, ни новых ловушек, ни плитки справа; в Studio видно всё
	Live = true,

	Products = Products,
	-- ступени силы по порядку покупки
	Strength = { "Strength2", "Strength4", "Strength8", "Strength16" },
	Passes = { "Strength2", "Strength4", "Strength8", "Strength16", "Money2", "FastHatch", "VIP" },
	-- платные случайные предметы (PolicyService): Turbo и Mega за монеты — тоже, их проверяет ShopService
	Random = { Omega = true, Crate = true },

	-- монеты за секунду «дохода» в наборах монет — по зоне, куда достаёт сила (1…12)
	CoinsPerSecond = { 20, 50, 200, 500, 1300, 3000, 6500, 12000, 23000, 48000, 80000, 150000 },

	MaxHeld = 99, -- Ловибумов одного вида и ловушек одного вида: товар или набор, после которого стало бы больше, не продаётся
	MaxStored = 9999, -- предел записи в профиле: поздний чек кладёт и сверх MaxHeld
	HatchShare = 0.5, -- Fast Hatch: доля срока вылупления
	BoostLimit = 8 * HOUR, -- усиления осталось больше — не продаётся

	-- Weekend Deal: пятница 16:00 UTC — понедельник 16:00 UTC. From — первая такая пятница (2 января 1970, UTC)
	Weekend = { From = 24 * HOUR + 16 * HOUR, Every = 7 * 24 * HOUR, Length = 3 * 24 * HOUR },

	Receipts = 100, -- сколько последних номеров чеков помнит профиль
	SaveTimeout = 30, -- секунд ждать записи профиля в одном чеке; не дождались — Roblox пришлёт чек снова
	-- повторы запросов к Roblox (пропуска, регион): первая пауза, во сколько раз длиннее следующая, самая длинная
	Retry = { First = 2, Grow = 2, Most = 60, Bought = 10 }, -- Bought: столько раз первая пауза после покупки пропуска
	PromptGap = 1, -- секунд между окнами покупки одному игроку
}
