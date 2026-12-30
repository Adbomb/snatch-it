-- Лента магазина за Robux (D143): какие разделы и карточки видны игроку и что на них написано. Порядок — как на макете:
-- Special Offer (лестница силы), Packs, Catchabooms, Traps, Passes, Coins. Товар без номера в опубликованной игре не виден
-- (StoreRules.Visible), пустой раздел — тоже; до конца обучения — только Turbo и Mega за монеты.
-- Вид кнопки решает то же правило, что у сервера (StoreRules.CheckBuy, CatchRules.CheckBuy): серая — сейчас не купить.
-- Key — от чего зависит состав ленты: сменился — Controllers/StoreController строит её заново, иначе только Update.
-- Зависит от Config/GameConfig, Config/UITokens, Shared/CatchRules, DefenseRules, Loc, NumberFormat, StoreRules,
-- UI/StoreKit.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local CatchRules = require(Shared:WaitForChild("CatchRules"))
local DefenseRules = require(Shared:WaitForChild("DefenseRules"))
local GameConfig = require(Config:WaitForChild("GameConfig"))
local Loc = require(Shared:WaitForChild("Loc"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local UITokens = require(Config:WaitForChild("UITokens"))
local StoreKit = require(script.Parent:WaitForChild("StoreKit"))

local S = UITokens.Store
local Store = StoreRules.Config
local Products = Store.Products
local Catch = GameConfig.Catch
local MINUTE, HOUR = 60, 3600

-- Рисунок товара или его части на плитке.
local ICONS: { [string]: string } = {
	Strength2 = "d2",
	Strength4 = "d4",
	Strength8 = "d8",
	Strength16 = "d16",
	Handful = "coins",
	Bag = "bag",
	Chest = "chest",
	Coins = "coins",
	Bubble = "bubble",
	Disco = "disco",
	Boost = "bolt",
	Party = "party",
	Turbo = "turbo",
	Mega = "mega",
	Omega = "omega",
}

-- Набор выходных: строка о составе.
local DEALS: { [string]: string } = {
	Weekend1 = "Coin Chest + Bag",
	Weekend2 = "Both traps + Bag",
	Weekend3 = "2 Money Parties + Bag",
}

export type View = {
	buyer: StoreRules.Buyer,
	coins: number,
	zone: number, -- куда достаёт сила
	price: (string) -> number?, -- цена товара от Roblox; nil — ещё не пришла
}
export type Actions = { Buy: (key: string) -> (), BuyCoins: (kind: string) -> (), Odds: () -> () }
export type Section = { Id: string, Head: Frame }
export type Feed = {
	Height: number,
	Sections: { Section },
	Faces: { [string]: GuiObject }, -- карточка товара: вспышка после покупки
	Hits: { [string]: GuiObject }, -- кнопка товара: дрожит при отказе
	Coins: { StoreKit.Coin },
	Pulse: UIScale?,
	Weekend: GuiObject?, -- баннер набора, пока выходные идут
	Update: (View) -> (),
}

local StoreCards = {}

local function money(n: number): string
	return "$" .. NumberFormat.Short(n)
end

local function minutes(seconds: number): Loc.Text
	return Loc.Msg("Store.Minutes", math.floor(seconds / MINUTE))
end

-- Плитки «что внутри»: одинаковые части сложены.
local function tilesOf(key: string, zone: number): { StoreKit.TileSpec }
	local order, count = {}, {}
	for _, part in StoreRules.Parts(key) do
		if not count[part] then
			table.insert(order, part)
		end
		count[part] = (count[part] or 0) + 1
	end
	local tiles: { StoreKit.TileSpec } = {}
	for _, part in order do
		local product, n = Products[part], count[part]
		local text: Loc.Text, color = "×" .. n, nil
		if product.minutes then
			text, color = money(StoreRules.Coins(product.minutes * n, zone)), S.Money
		elseif product.boost then
			text = minutes(product.boost * n)
		elseif product.traps then
			text = "×" .. n * (product.traps[part] or 1)
		end
		table.insert(tiles, { Icon = ICONS[part], Text = text, Color = color })
	end
	return tiles
end

-- Плитки строки «что получено» по чеку.
function StoreCards.Got(got: { StoreRules.Got }): { StoreKit.TileSpec }
	local tiles: { StoreKit.TileSpec } = {}
	for _, one in got do
		local text: Loc.Text, color = "×" .. one.n, nil
		if one.what == "Coins" then
			text, color = money(one.n), S.Money
		elseif one.what == "Boost" or one.what == "Party" then
			text = minutes(one.n)
		end
		table.insert(tiles, { Icon = ICONS[one.what] or "gift", Text = text, Color = color })
	end
	return tiles
end

local function visible(keys: { string }): { string }
	local out = {}
	for _, key in keys do
		if StoreRules.Visible(key) then
			table.insert(out, key)
		end
	end
	return out
end

function StoreCards.Key(view: View): string
	local buyer = view.buyer
	local weekend = StoreRules.Weekend(buyer.now)
	local owned = {}
	for _, key in Store.Passes do
		table.insert(owned, if buyer.passes[key] then "1" else "0")
	end
	return table.concat({
		tostring(buyer.learning),
		tostring(buyer.random),
		tostring(buyer.store.starter),
		table.concat(owned),
		weekend.key,
		tostring(weekend.active),
		tostring(view.zone),
	}, "|")
end

-- Вид кнопки товара key.
local function lookOf(key: string, view: View): StoreKit.Look
	if view.buyer.passes[key] then
		return { Kind = "Owned", Text = "Owned" }
	end
	local reason = StoreRules.CheckBuy(key, view.buyer)
	if reason == StoreRules.Restricted then
		return { Kind = "Off", Text = "Not available" }
	elseif reason == StoreRules.NoRoom then
		return { Kind = "Off", Text = "No room" }
	end
	-- пропуска ещё сверяются с Roblox (первые секунды) — кнопка обычная, нажатие скажет подождать
	local kind = if reason and reason ~= StoreRules.Checking then "Off" else "Robux"
	local price = view.price(key)
	return if price then { Kind = kind, Price = tostring(price) } else { Kind = kind, Text = "See price" }
end

-- «ENDS IN 1D 14H», в последний час — минуты.
local function endsIn(seconds: number): Loc.Text
	local left = math.max(0, seconds)
	if left < HOUR then
		return Loc.Msg("Store.EndsMinutes", math.ceil(left / MINUTE))
	end
	local hours = math.floor(left / HOUR)
	return Loc.Msg("Store.EndsHours", math.floor(hours / 24), hours % 24)
end

-- Построить ленту шириной width в parent (точки макета).
function StoreCards.Build(parent: Instance, width: number, first: View, act: Actions): Feed
	local y = 0
	local updates: { (View) -> () } = {}
	local feed: Feed = {
		Height = 0,
		Sections = {},
		Faces = {},
		Hits = {},
		Coins = {},
		Pulse = nil,
		Weekend = nil,
		Update = function(view)
			for _, update in updates do
				update(view)
			end
		end,
	}

	local function section(id: string, name: string, odds: boolean?)
		local head = StoreKit.Section(parent, y, width, name, if odds then act.Odds else nil)
		table.insert(feed.Sections, { Id = id, Head = head })
		y += S.Section.Height
	end
	local function buyer(key: string): () -> ()
		return function()
			act.Buy(key)
		end
	end
	-- кнопка товара: цена, запрет, «куплено»
	local function watch(key: string, face: GuiObject, button: StoreKit.Button)
		feed.Faces[key] = face
		feed.Hits[key] = button.Hit
		table.insert(updates, function(view)
			button.Set(lookOf(key, view))
		end)
	end
	local function banner(key: string?, spec: StoreKit.BannerSpec): StoreKit.Banner
		local made = StoreKit.Banner(parent, y, width, spec)
		y += S.Banner.Height + S.Banner.Gap
		table.move(made.Coins, 1, #made.Coins, #feed.Coins + 1, feed.Coins)
		if key and made.Button then
			watch(key, made.Face, made.Button)
		end
		return made
	end
	-- вторая строка набора — сумма цен тех же товаров; не все цены известны — строки нет
	local function oneByOne(key: string, label: TextLabel)
		table.insert(updates, function(view)
			local total = StoreRules.OneByOne(key, view.price)
			label.Visible = total ~= nil
			if total then
				Loc.Set(label, Loc.Msg("Store.OneByOne", StoreKit.ROBUX .. " " .. total))
			end
		end)
	end

	local learning = first.buyer.learning

	-- ── Special Offer ──
	local steps = if learning then {} else visible(Store.Strength)
	if #steps > 0 then
		section("offers", "Special Offer")
		local have = StoreRules.Strength(first.buyer.passes)
		local nextKey = StoreRules.NextStrength(first.buyer.passes)
		local specs: { StoreKit.StepSpec } = {}
		for i, key in steps do
			local mult = Products[key].strength or 1
			specs[i] = {
				Icon = ICONS[key],
				Mult = mult,
				State = if mult <= have then "Own" elseif key == nextKey then "Next" else "Later",
				OnBuy = buyer(key),
			}
		end
		local face, made = StoreKit.Ladder(parent, y, width, if nextKey then "FOREVER!" else "MAX", specs)
		for i, key in steps do
			local step, state = made[i], specs[i].State
			feed.Faces[key] = if state == "Next" then step.Face else face
			feed.Hits[key] = step.Button.Hit
			feed.Pulse = feed.Pulse or step.Pulse
			table.insert(updates, function(view)
				if state == "Own" then
					step.Button.Set({ Kind = "Owned", Text = "Owned" })
				elseif state == "Next" then
					step.Button.Set(lookOf(key, view))
				else
					local price = view.price(key)
					step.Button.Set({
						Kind = "Later",
						Price = if price then tostring(price) else nil,
						Text = if price then nil else "See price",
					})
				end
			end)
		end
		y += S.Ladder.Height + S.Banner.Gap
	end

	-- ── Packs ──
	local weekend = StoreRules.Weekend(first.buyer.now)
	local starter = not learning and StoreRules.Visible("Starter") and not first.buyer.store.starter
	local deal = not learning and StoreRules.Visible(weekend.key)
	local party = not learning and StoreRules.Visible("Party")
	if starter or deal or party then
		section("packs", "Packs")
	end
	if starter then
		local made = banner("Starter", {
			Fill = "Blue",
			Image = "banner_blue",
			Icon = "gift",
			Coins = true,
			Title = "STARTER PACK",
			Slogan = "ONCE PER PLAYER!",
			Tiles = tilesOf("Starter", first.zone),
			Lines = { "Coins, traps and boost", "" },
			OnBuy = buyer("Starter"),
		})
		oneByOne("Starter", made.Lines[2])
	end
	if deal then
		local made = banner(weekend.key, {
			Fill = "Purple",
			Image = "banner_purple",
			Icon = "chestgem",
			Coins = true,
			Title = "WEEKEND DEAL",
			Slogan = "NEXT DEAL: FRIDAY",
			Tiles = tilesOf(weekend.key, first.zone),
			Lines = { DEALS[weekend.key], "" },
			OnBuy = if weekend.active then buyer(weekend.key) else nil,
		})
		oneByOne(weekend.key, made.Lines[2])
		if weekend.active then
			feed.Weekend = made.Face
			table.insert(updates, function(view)
				Loc.Set(made.Slogan, endsIn(weekend.ends - view.buyer.now))
			end)
		end
	end
	if party then
		banner("Party", {
			Fill = "Green",
			Image = "banner_green",
			Icon = "party",
			Title = "MONEY PARTY",
			Slogan = "FOR EVERYONE!",
			Tiles = {
				{ Icon = "cash", Text = "×2" },
				{ Icon = "watch", Text = minutes(Products.Party.party or 0) },
			},
			Lines = { "×2 Money for the", "whole server" },
			OnBuy = buyer("Party"),
		})
	end

	-- карточки в ряд по columns штук; build рисует карточку в (x, ширина)
	local function grid(columns: number, count: number, height: number, build: (number, number, number) -> ())
		local w = (width - (columns - 1) * S.Gap) / columns
		for i = 1, count do
			build(i, ((i - 1) % columns) * (w + S.Gap), w)
		end
		y += height + S.Gap
	end

	-- ── Catchabooms ──
	section("booms", "Catchabooms", true)
	if not first.buyer.random then
		StoreKit.Note(parent, y, width, StoreRules.Restricted)
		y += S.Note.Height
	end
	local sold = {}
	for _, kind in Catch.Kinds do
		if Catch.KindPrice[kind] then
			table.insert(sold, kind)
		end
	end
	grid(2, #sold, S.Card.Height, function(i, x, w)
		local kind = sold[i]
		local throw = GameConfig.Throw.Kinds[kind]
		local made = StoreKit.Card(parent, x, y, w, {
			Fill = if kind == "Turbo" then "Navy" else "Violet",
			Icon = ICONS[kind],
			Name = Catch.Names[kind],
			Line = "",
			Tag = "×" .. Catch.PerBuy,
			OnBuy = function()
				act.BuyCoins(kind)
			end,
		})
		feed.Faces["Coin" .. kind], feed.Hits["Coin" .. kind] = made.Face, made.Button.Hit
		table.insert(updates, function(view)
			local lovibums = view.buyer.lovibums
			local stock = CatchRules.Stock(lovibums, kind)
			-- купленное за Robux лежит сверх предела за монеты
			local have = if stock <= Catch.MaxStock then ("%d/%d"):format(stock, Catch.MaxStock) else tostring(stock)
			Loc.Set(
				made.Line,
				if throw.Rolls > 1
					then Loc.Msg("Store.RollsHave", throw.Rolls, have)
					else Loc.Msg("Store.MetresHave", throw.Metres, have)
			)
			local price = CatchRules.Price(view.zone, kind) or 0
			local ready = CatchRules.CheckBuy(view.zone, kind, price, view.coins, lovibums) ~= nil
			if not view.buyer.random then
				made.Button.Set({ Kind = "Off", Text = "Not available" })
			elseif stock + Catch.PerBuy > Catch.MaxStock then
				made.Button.Set({ Kind = "Off", Text = "No room" })
			else
				made.Button.Set({
					Kind = if ready then "Coins" else "Off",
					Price = NumberFormat.Short(price),
					Coin = true,
				})
			end
		end)
	end)
	if not learning and StoreRules.Visible("Omega") then
		local throw = GameConfig.Throw.Kinds.Omega
		banner("Omega", {
			Fill = "Rose",
			Image = "banner_rose",
			Icon = "omega",
			Title = Loc.Msg("Store.OmegaTitle", (Products.Omega.lovibums :: any).Omega),
			Slogan = Loc.Msg("Store.BestOf", throw.Rolls),
			Tiles = {
				{ Icon = "far", Text = Loc.Msg("Store.PlusMetres", throw.Metres) },
				{ Icon = "dice", Text = Loc.Msg("Store.Rolls", throw.Rolls) },
			},
			Lines = { "Flies further and", "keeps the rarest" },
			OnBuy = buyer("Omega"),
		})
	end
	if not learning and StoreRules.Visible("Crate") then
		local inside = Products.Crate.lovibums :: { [string]: number }
		banner("Crate", {
			Fill = "Teal",
			Image = "banner_teal",
			Icon = "crate",
			Title = "BIG CRATE",
			Slogan = Loc.Msg("Store.CrateSlogan", inside.Turbo + inside.Mega),
			Tiles = {
				{ Icon = "turbo", Text = "×" .. inside.Turbo },
				{ Icon = "mega", Text = "×" .. inside.Mega },
			},
			Lines = { Loc.Msg("Store.PlusTurbo", inside.Turbo), Loc.Msg("Store.PlusMega", inside.Mega) },
			OnBuy = buyer("Crate"),
		})
	end

	-- ── Traps ──
	local traps = if learning then {} else visible({ "Bubble", "Disco" })
	if #traps > 0 then
		section("traps", "Traps")
		grid(2, #traps, StoreKit.TallHeight(S.Tall.Wide), function(i, x, w)
			local key = traps[i]
			local made = StoreKit.Tall(parent, x, y, w, S.Tall.Wide, {
				Fill = if key == "Bubble" then "Blue" else "Purple",
				Icon = ICONS[key],
				Name = DefenseRules.Names[key],
				Line = DefenseRules.About[key],
				Tag = "×" .. (Products[key].traps :: any)[key],
				OnBuy = buyer(key),
			})
			watch(key, made.Face, made.Button)
		end)
		StoreKit.Note(parent, y - S.Gap, width, "A trap is used up only when it catches a thief")
		y += S.Note.Height - S.Gap
	end

	-- ── Passes ──
	local perks = if learning then {} else visible({ "VIP", "FastHatch" })
	local double = not learning and StoreRules.Visible("Money2")
	if double or #perks > 0 then
		section("passes", "Passes")
	end
	if double then
		banner("Money2", {
			Fill = "Green",
			Image = "banner_green",
			Icon = "cash",
			Coins = true,
			Title = "×2 MONEY",
			Slogan = "FOREVER!",
			Tiles = { { Icon = "coins", Text = "×2", Color = S.Money } },
			Lines = { "Your museum earns", "twice as much" },
			OnBuy = buyer("Money2"),
		})
	end
	if #perks > 0 then
		grid(2, #perks, S.Card.Height, function(i, x, w)
			local key = perks[i]
			local made = StoreKit.Card(parent, x, y, w, {
				Fill = if key == "VIP" then "Gold" else "Violet",
				Icon = if key == "VIP" then "crown" else "hatch",
				Name = Products[key].name,
				Line = if key == "VIP" then "Gold name and trail" else "Hatch twice as fast",
				OnBuy = buyer(key),
			})
			watch(key, made.Face, made.Button)
		end)
	end

	-- ── Coins ──
	local piles = if learning then {} else visible({ "Handful", "Bag", "Chest" })
	local boost = not learning and StoreRules.Visible("Boost")
	if #piles > 0 or boost then
		section("coins", "Coins", true)
	end
	if #piles > 0 then
		grid(3, #piles, StoreKit.TallHeight(S.Tall.Narrow), function(i, x, w)
			local key = piles[i]
			local made = StoreKit.Tall(parent, x, y, w, S.Tall.Narrow, {
				Fill = "Navy",
				Icon = ICONS[key],
				Name = "",
				Line = Products[key].name,
				OnBuy = buyer(key),
			})
			Loc.Raw(made.Name, money(StoreRules.Coins(Products[key].minutes or 0, first.zone)))
			watch(key, made.Face, made.Button)
		end)
	end
	if boost then
		local made = banner("Boost", {
			Fill = "Teal",
			Image = "banner_teal",
			Icon = "bolt",
			Coins = true,
			Title = "MONEY BOOST",
			Slogan = "30 MINUTES!",
			Tiles = {
				{ Icon = "cash", Text = "×2" },
				{ Icon = "watch", Text = minutes(Products.Boost.boost or 0) },
			},
			Lines = { "Time runs only", "while you play" },
			OnBuy = buyer("Boost"),
		})
		table.insert(updates, function(view)
			local left = math.ceil(view.buyer.store.boost / MINUTE)
			Loc.Set(made.Slogan, if left > 0 then Loc.Msg("Store.BoostLeft", left) else "30 MINUTES!")
		end)
	end

	feed.Height = y + S.List.Bottom
	feed.Update(first)
	return feed
end

return StoreCards
