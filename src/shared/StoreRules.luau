--!strict
-- Правила магазина за Robux (D143), чистые функции для сервера, клиента и проверок: включён ли магазин и какие товары видны;
-- ступени силы и множители; монеты по зоне; выходные; можно ли купить (CheckBuy); выдача в профиль и номера чеков (Grant,
-- HasReceipt). Время, пропуска и профиль даёт вызывающий.
-- Grant меняет профиль целиком в одном вызове, без ожиданий: деньги, запасы и номер чека попадают в одну запись.
-- Причины отказа — английский текст или Loc.Msg (D105). Проверка — scripts/lune/check_store.luau.
-- Зависит от Config/Store, Config/GameConfig, Shared/CatchRules, Shared/Loc.

local RunService = game:GetService("RunService")

local CatchRules = require(script.Parent.CatchRules)
local GameConfig = require(script.Parent.Config.GameConfig)
local Loc = require(script.Parent.Loc)
local Store = require(script.Parent.Config.Store)

local StoreRules = {}

StoreRules.Config = Store

-- Что пришло по чеку: строка окна «что получено» и сообщение. what: "Coins" | "Boost" | "Party" | вид Ловибума | вид ловушки.
export type Got = { what: string, n: number }
export type Passes = { [string]: boolean }

-- ── Включён ли магазин ───────────────────────────────────────────────────────────────────────────────────────

-- Только проверки в Studio: true или false — вместо Store.Live и Studio; nil — как в игре.
StoreRules.Force = nil :: boolean?

local function studio(): boolean
	return GameConfig.DevMode and RunService:IsStudio()
end

-- Новый магазин работает: в опубликованной игре — по флагу, в Studio — всегда.
function StoreRules.On(): boolean
	if StoreRules.Force ~= nil then
		return StoreRules.Force
	end
	return Store.Live or studio()
end

-- Виден ли товар: в игре — только созданный на сайте (id не 0), в Studio — все.
function StoreRules.Visible(key: any): boolean
	local product = if type(key) == "string" then Store.Products[key] else nil
	if not product or not StoreRules.On() then
		return false
	end
	return product.id ~= 0 or (StoreRules.Force == nil and studio())
end

-- Ключ товара по номеру из чека; nil — незнакомый (или 0).
function StoreRules.KeyOf(id: any): string?
	if type(id) ~= "number" or id == 0 then
		return nil
	end
	for key, product in Store.Products do
		if product.kind == "Product" and product.id == id then
			return key
		end
	end
	return nil
end

-- ── Сила и деньги ────────────────────────────────────────────────────────────────────────────────────────────

-- Множитель силы: самый большой из купленных, они не перемножаются.
function StoreRules.Strength(passes: Passes): number
	local best = 1
	for _, key in Store.Strength do
		if passes[key] then
			best = math.max(best, Store.Products[key].strength or 1)
		end
	end
	return best
end

-- Следующая ступень силы: первая больше действующей; nil — куплена самая большая.
function StoreRules.NextStrength(passes: Passes): string?
	local have = StoreRules.Strength(passes)
	for _, key in Store.Strength do
		if (Store.Products[key].strength or 1) > have then
			return key
		end
	end
	return nil
end

-- Множитель денег: пропуск, усиление и праздник прибавляют по одному — вместе ×4, больше не бывает.
function StoreRules.Money(pass: boolean, boost: boolean, party: boolean): number
	return 1 + (if pass then 1 else 0) + (if boost then 1 else 0) + (if party then 1 else 0)
end

-- Монеты за minutes минут по зоне, куда достаёт сила.
function StoreRules.Coins(minutes: number, zone: number): number
	local list = Store.CoinsPerSecond
	return minutes * 60 * list[math.clamp(math.floor(zone), 1, #list)]
end

-- ── Выходные ─────────────────────────────────────────────────────────────────────────────────────────────────

export type Weekend = {
	week: number, -- номер недели: по нему — набор и «уже видел»
	key: string, -- набор этой недели (в будни — следующий)
	active: boolean,
	ends: number, -- когда кончатся эти выходные; в будни — когда начнутся следующие (время Unix)
}

-- Выходные в момент now (время Unix, часы сервера): пятница 16:00 — понедельник 16:00 UTC, наборы по кругу по номеру недели.
function StoreRules.Weekend(now: number): Weekend
	local w = Store.Weekend
	local week = math.floor((now - w.From) / w.Every)
	local start = w.From + week * w.Every
	local active = now < start + w.Length
	if not active then
		week += 1
		start += w.Every
	end
	local deals = {}
	for key, product in Store.Products do
		if product.weekend then
			deals[product.weekend] = key
		end
	end
	return {
		week = week,
		key = deals[week % #deals + 1],
		active = active,
		ends = if active then start + w.Length else start,
	}
end

-- ── Запись профиля ───────────────────────────────────────────────────────────────────────────────────────────

-- Целое от 0 до most; остальное (не число, NaN) — 0.
local function whole(value: any, most: number): number
	if type(value) ~= "number" or value ~= value or value < 0 then
		return 0
	end
	return math.floor(math.min(value, most))
end

export type Record = {
	receipts: { string }, -- номера последних чеков, новые в конце
	starter: boolean, -- Starter Pack уже куплен
	boost: number, -- секунд ×2 денег осталось
	party: number, -- секунд своего праздника осталось (PerkService); при загрузке уходят в boost
	traps: { [string]: number }, -- запас ловушек: вид → штук
	seen: number, -- номер недели, когда игрок смотрел набор выходных
}

-- Запись магазина data.store в порядке. Меняет её на месте; нет — ставит новую.
function StoreRules.Normalize(data: any): Record
	local store = data.store
	if type(store) ~= "table" then
		store = {}
		data.store = store
	end
	if type(store.receipts) ~= "table" then
		store.receipts = {}
	end
	if type(store.traps) ~= "table" then
		store.traps = {}
	end
	for kind, n in store.traps do
		local count = whole(n, Store.MaxStored)
		store.traps[kind] = if count > 0 then count else nil
	end
	store.starter = store.starter == true
	store.boost = whole(store.boost, 1e9)
	store.party = whole(store.party, 1e9)
	store.seen = whole(store.seen, 1e9)
	return store
end

-- Загрузка профиля: праздник, который сервер не дал доиграть, — личным усилением.
function StoreRules.Load(data: any)
	local store = StoreRules.Normalize(data)
	store.boost += store.party
	store.party = 0
end

-- Выдан ли уже чек с этим номером.
function StoreRules.HasReceipt(data: any, id: string): boolean
	local store = data.store
	return type(store) == "table" and type(store.receipts) == "table" and table.find(store.receipts, id) ~= nil
end

-- Товары, из которых состоит key: сам товар или части набора.
function StoreRules.Parts(key: string): { string }
	return Store.Products[key].parts or { key }
end

-- Сколько чего даёт товар key игроку, чья сила достаёт до зоны zone: одинаковое сложено.
function StoreRules.Gives(key: string, zone: number): { Got }
	local list: { Got } = {}
	local function add(what: string, n: number)
		for _, got in list do
			if got.what == what then
				got.n += n
				return
			end
		end
		table.insert(list, { what = what, n = n })
	end
	for _, part in StoreRules.Parts(key) do
		local product = Store.Products[part]
		if product.minutes then
			add("Coins", StoreRules.Coins(product.minutes, zone))
		end
		for _, kind in CatchRules.Config.Kinds do -- порядок строк — один и тот же
			local n = product.lovibums and product.lovibums[kind]
			if n then
				add(kind, n)
			end
		end
		for _, kind in { "Bubble", "Disco" } do
			local n = product.traps and product.traps[kind]
			if n then
				add(kind, n)
			end
		end
		if product.boost then
			add("Boost", product.boost)
		end
		if product.party then
			add("Party", product.party)
		end
	end
	return list
end

-- Выдать товар key в профиль data и записать номер чека — в одном кадре, без ожиданий. Проверок «можно ли купить» здесь
-- нет: деньги уже заплачены, поздний чек выдаётся всегда, и сверх предела запаса. Праздник (Party) начинает вызывающий.
-- Возвращает, что выдано; nil — чек уже был (ничего не меняется).
function StoreRules.Grant(data: any, key: string, receipt: string, zone: number): { Got }?
	local store = StoreRules.Normalize(data)
	if StoreRules.HasReceipt(data, receipt) then
		return nil
	end
	local list = StoreRules.Gives(key, zone)
	for _, got in list do
		if got.what == "Coins" then
			data.coins += got.n
		elseif got.what == "Boost" then
			store.boost += got.n
		elseif Store.Products[got.what] and Store.Products[got.what].traps then
			store.traps[got.what] = math.min((store.traps[got.what] or 0) + got.n, Store.MaxStored)
		elseif got.what ~= "Party" then
			local lovibums = data.throw.lovibums
			lovibums[got.what] = math.min(CatchRules.Stock(lovibums, got.what) + got.n, Store.MaxStored)
		end
	end
	if Store.Products[key].once then
		store.starter = true
	end
	table.insert(store.receipts, receipt)
	while #store.receipts > Store.Receipts do
		table.remove(store.receipts, 1)
	end
	return list
end

-- ── Можно ли купить ──────────────────────────────────────────────────────────────────────────────────────────

export type Buyer = {
	passes: Passes,
	store: Record,
	lovibums: { [string]: number },
	learning: boolean, -- обучение ещё идёт
	checked: boolean, -- Roblox ответил, какие пропуска у него есть; нет — пропуска пока не продаём: мог бы купить лишний
	random: boolean, -- можно ли ему продавать платные случайные предметы (PolicyService); не известно — нет
	now: number, -- время Unix
}

StoreRules.Restricted = "Not available in your region. Boom is free and catches the same monsters"
StoreRules.NoRoom = "No room — use some first"
StoreRules.Checking = "Checking your passes — try again in a moment"

-- nil — можно открыть окно покупки Roblox; иначе — причина отказа. Клиент спрашивает то же правило для вида кнопок.
function StoreRules.CheckBuy(key: any, buyer: Buyer): Loc.Text?
	if not StoreRules.Visible(key) then
		return "This isn't for sale yet"
	end
	if buyer.learning then
		return "Finish the tutorial first"
	end
	local product = Store.Products[key]
	if product.kind == "Pass" then
		if buyer.passes[key] then
			return "You already have this"
		end
		if not buyer.checked then
			return StoreRules.Checking
		end
		if product.strength then
			if product.strength <= StoreRules.Strength(buyer.passes) then
				return "You already have a bigger one"
			end
			local nextKey = StoreRules.NextStrength(buyer.passes) :: string
			if nextKey ~= key then
				return Loc.Msg("Store.BuyFirst", Store.Products[nextKey].strength)
			end
		end
		return nil
	end
	if Store.Random[key] and not buyer.random then
		return StoreRules.Restricted
	end
	if product.once and buyer.store.starter then
		return "You already have this"
	end
	if product.weekend then
		local weekend = StoreRules.Weekend(buyer.now)
		if not weekend.active or weekend.key ~= key then
			return "This deal is over"
		end
	end
	for _, part in StoreRules.Parts(key) do -- у набора — всё, что внутри (вид в наборе не повторяется)
		local inside = Store.Products[part]
		for kind, n in inside.lovibums or {} do
			if CatchRules.Stock(buyer.lovibums, kind) + n > Store.MaxHeld then
				return StoreRules.NoRoom
			end
		end
		for kind, n in inside.traps or {} do
			if (buyer.store.traps[kind] or 0) + n > Store.MaxHeld then
				return StoreRules.NoRoom
			end
		end
		if inside.boost and buyer.store.boost > Store.BoostLimit then
			return "You already have hours of it"
		end
	end
	return nil
end

-- Сумма цен тех же товаров по одному («One by one»); price — цена товара или nil. Не все цены известны — nil.
function StoreRules.OneByOne(key: string, price: (string) -> number?): number?
	local total = 0
	for _, part in StoreRules.Parts(key) do
		local one = price(part)
		if not one then
			return nil
		end
		total += one
	end
	return total
end

return StoreRules
