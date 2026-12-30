-- Страница «Odds» магазина за Robux (D143, правила Roblox для платных случайных предметов): открывается до покупки поверх
-- ленты. Вкладки Turbo · Mega · Omega; зона, место в зоне, лунная ночь, метры за концом карты; таблица — каждый монстр
-- зоны по редкостям (в сумме 100 %), ниже — босс (выпал или нет, тоже 100 %) со счётчиком игрока и чем шанс меняется.
-- Числа — только Shared/StoreOdds (те же функции, что у сервера). Зависит от Config/GameConfig, Rarities, Throw,
-- UITokens, Shared/Loc, StoreOdds, ThrowRules, UI/StoreKit, Shared/StudUI.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local Loc = require(Shared:WaitForChild("Loc"))
local Rarities = require(Config:WaitForChild("Rarities"))
local StoreOdds = require(Shared:WaitForChild("StoreOdds"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local StoreKit = require(script.Parent:WaitForChild("StoreKit"))

local S = UITokens.Store
local O = S.Odds
local Throw = GameConfig.Throw

-- Короткие имена редкостей в шапке таблицы: по-русски полные не влезают в столбец телефона. В Game.csv английский текст
-- этих строк — с пробелом на конце: у одинаковых английских строк перевод должен быть один.
local HEADS: { [string]: Loc.Text } = {
	Epic = Loc.Msg("StoreOdds.ColEpic"),
	Legendary = Loc.Msg("StoreOdds.ColLegendary"),
}

local StoreOddsPage = {}

export type State = {
	zone: number, -- с какой зоны начать: куда достаёт сила
	moon: boolean, -- лунная ночь сейчас
	meters: { [string]: number }, -- счётчики босса игрока по биомам: «Z1»…
}

local kind = StoreOdds.Kinds[1]

-- Столбцы таблицы шириной w: ширина имени и у каждого числа (редкости и «всего») — место слева и ширина.
function StoreOddsPage.Columns(w: number): (number, { { X: number, Width: number } })
	local spare = w - O.Name
	for _, width in O.Columns do
		spare -= width
	end
	local add = math.max(0, spare) / (#O.Columns + 1)
	local out, x = {}, O.Name + add
	for i, width in O.Columns do
		out[i] = { X = x, Width = width + add }
		x += width + add
	end
	return O.Name + add, out
end

-- Ширина таблицы на странице шириной width: от O.Left до полосы прокрутки.
function StoreOddsPage.TableWidth(width: number): number
	return width - O.Left - S.List.Bar.Width - S.List.Bar.Right
end

-- Построить страницу в теле окна body размером size; onBack — вернуться к ленте.
function StoreOddsPage.Build(body: Frame, size: Vector2, state: State, onBack: () -> ()): Frame
	local page = StoreKit.Box(body, "Odds", 0, 0, size.X, size.Y, 15)
	page.BackgroundTransparency = 0
	page.BackgroundColor3 = S.Window.Fill
	page.Active = true -- касания не проходят к ленте под страницей
	local w = size.X - O.Pad - S.List.Right
	local zone = math.clamp(state.zone, 1, ThrowRules.Zones)
	local depth, metres, moon = 2, 1, state.moon
	local render: () -> ()

	-- первая строка: назад и вкладки видов
	local y = O.Row / 2
	local backW = 74
	StoreKit.Chip(page, O.Pad + backW / 2, y, backW, O.Chip, "Back", O.Text, onBack)
	local tabs: { [string]: (boolean) -> () } = {}
	local tabW = math.min((w - backW - 3 * O.Gap) / 3, 130)
	for i, one in StoreOdds.Kinds do
		local cx = O.Pad + w - (3 - i) * (tabW + O.Gap) - tabW / 2
		local _, _, paint = StoreKit.Chip(page, cx, y, tabW, O.Chip, GameConfig.Catch.Names[one], O.Text, function()
			kind = one
			render()
		end)
		tabs[one] = paint
	end

	-- вторая строка: условия выстрела
	y += O.Row
	local arrow, zoneW = 34, 92
	StoreKit.Chip(page, O.Pad + arrow / 2, y, arrow, O.Tall, "−", O.Text, function()
		zone = if zone > 1 then zone - 1 else ThrowRules.Zones
		render()
	end)
	local zoneLabel =
		StoreKit.Label(page, nil, O.Pad + arrow + 2, y - O.Chip / 2, zoneW - 4, O.Chip, { Text = O.Text + 2 })
	StoreKit.Chip(page, O.Pad + arrow * 1.5 + zoneW, y, arrow, O.Tall, "+", O.Text, function()
		zone = if zone < ThrowRules.Zones then zone + 1 else 1
		render()
	end)
	local left = O.Pad + 2 * arrow + zoneW + O.Gap
	local chipW = (O.Pad + w - left - 2 * O.Gap) / 3
	local function toggle(i: number, onPress: () -> ()): (TextLabel, (boolean) -> (), GuiObject)
		local cx = left + (i - 1) * (chipW + O.Gap) + chipW / 2
		local hit, label, paint = StoreKit.Chip(page, cx, y, chipW, O.Tall, nil, O.Small, function()
			onPress()
			render()
		end)
		return label, paint, hit
	end
	-- название и значение — на своих строках: в одну они касались бы краёв, а перенос Roblox отрывает «м» от числа
	local function two(label: TextLabel, value: Loc.Text)
		label.TextWrapped = true -- без него с «\n» видна только первая строка
		local text = if type(value) == "string" then Loc.Tr(value) else Loc.Text(value)
		Loc.Raw(label, (text:gsub(": ", ":\n", 1)))
	end
	local depthLabel = toggle(1, function()
		depth = depth % #O.Depths + 1
	end)
	local moonLabel, moonPaint = toggle(2, function()
		moon = not moon
	end)
	local farLabel, farPaint, farHit = toggle(3, function()
		metres = metres % #O.Metres + 1
	end)

	-- таблица
	y += O.Row / 2 + 4
	local list = Instance.new("ScrollingFrame")
	list.Name = "Table"
	list.BackgroundTransparency = 1
	list.BorderSizePixel = 0
	list.Position = UDim2.fromOffset(0, y)
	list.Size = UDim2.fromOffset(size.X - S.List.Bar.Right, size.Y - y)
	list.ScrollingDirection = Enum.ScrollingDirection.Y
	list.ScrollBarThickness = S.List.Bar.Width
	list.ScrollBarImageColor3 = Color3.new(1, 1, 1)
	list.ScrollBarImageTransparency = S.List.Bar.Transparency
	list.CanvasSize = UDim2.new()
	list.ZIndex = 3
	list.Parent = page

	function render()
		for one, paint in tabs do
			paint(one == kind)
		end
		local last = zone == ThrowRules.Zones
		farHit.Visible = last -- метры за концом карты бывают только в последней зоне
		local extra = if last then O.Metres[metres] else 0
		local meter = state.meters["Z" .. ThrowRules.Biome(zone)] or 0
		local odds = StoreOdds.Of(kind, {
			zone = zone,
			depth = O.Depths[depth][2],
			extra = extra,
			moon = moon,
			meter = meter,
		})
		Loc.Set(zoneLabel, Loc.Msg("Zone.Number", zone))
		-- выстрел за конец карты всегда ложится в конец последней зоны
		local place = if extra > 0 then O.Depths[#O.Depths][1] else O.Depths[depth][1]
		two(depthLabel, Loc.Msg("StoreOdds.Depth", Loc.Name(place)))
		two(moonLabel, if moon then "Moon Night: on" else "Moon Night: off")
		moonPaint(moon)
		two(farLabel, Loc.Msg("StoreOdds.Past", O.Metres[metres]))
		farPaint(extra > 0)

		list:ClearAllChildren()
		local at = 0
		local tableX, tableW = O.Left, StoreOddsPage.TableWidth(size.X)
		local nameW, columns = StoreOddsPage.Columns(tableW)
		local function text(value: Loc.Text?, x: number, width: number, height: number, color: Color3?, side: boolean?)
			return StoreKit.Label(list, value, x, at, width, height, {
				Text = O.Small,
				Stroke = 1.25,
				Color = color,
				Align = if side then Enum.TextXAlignment.Left else nil,
				Z = 3,
			})
		end
		local function band(height: number, strong: boolean)
			local f = StoreKit.Box(list, "Band", tableX - 4, at, tableW + 4, height, 1)
			f.BackgroundColor3 = S.Tile.Dark
			f.BackgroundTransparency = if strong then S.Tile.Transparency else O.Even
			UI.Corner(f, 4)
		end
		local function numbers(values: { number })
			for i, value in values do
				local rarity = Rarities.Order[i]
				Loc.Raw(
					text(
						nil,
						tableX + columns[i].X,
						columns[i].Width,
						O.Line,
						if rarity then UITokens.RarityColor(rarity) else nil
					),
					StoreOdds.Percent(value)
				)
			end
		end
		local function line(value: Loc.Text, lines: number, color: Color3?)
			local label = text(value, tableX, w, lines * 15 + 2, color, true)
			label.TextYAlignment = Enum.TextYAlignment.Top
			at += lines * 15 + 4
		end

		local name, luck = Loc.Name(GameConfig.Catch.Names[kind]), ("%.2f"):format(odds.luck)
		line(
			if odds.rolls > 1
				then Loc.Msg("StoreOdds.Head", name, odds.rolls, luck)
				else Loc.Msg("StoreOdds.HeadOne", name, luck),
			1
		)
		band(O.Line, true)
		text("Monster", tableX, nameW, O.Line, S.Muted, true)
		for i, rarity in Rarities.Order do
			text(
				HEADS[rarity] or Rarities.Names[rarity],
				tableX + columns[i].X,
				columns[i].Width,
				O.Line,
				UITokens.RarityColor(rarity)
			)
		end
		local total = columns[#columns]
		text("Total", tableX + total.X, total.Width, O.Line, S.Muted)
		at += O.Line
		for i, item in odds.items do
			if i % 2 == 0 then
				band(O.Line, false)
			end
			text(item.name, tableX, nameW, O.Line, nil, true)
			local values = table.clone(item.chances)
			table.insert(values, item.total)
			numbers(values)
			at += O.Line
		end
		band(O.Line, true)
		text("All monsters", tableX, nameW, O.Line, S.Slogan, true)
		local totals = table.clone(odds.rarities)
		table.insert(totals, 1)
		numbers(totals)
		at += O.Line + 8

		-- босс — отдельный розыгрыш того же выстрела
		band(O.Line, true)
		text("Boss, extra roll of the same shot", tableX, w * 0.5, O.Line, S.Slogan, true)
		text(Loc.Msg("StoreOdds.Boss", StoreOdds.Percent(odds.boss)), tableX + w * 0.5, w * 0.25, O.Line)
		text(Loc.Msg("StoreOdds.NoBoss", StoreOdds.Percent(1 - odds.boss)), tableX + w * 0.75, w * 0.25, O.Line)
		at += O.Line + 4
		line(Loc.Msg("StoreOdds.Meter", StoreOdds.Percent(meter), StoreOdds.Percent(odds.bossStep)), 2)

		-- чем шанс меняется
		line("What changes your odds", 1, S.Slogan)
		line(Loc.Msg("StoreOdds.RuleDepth", 1 + Throw.Luck.Depth), 2)
		line(Loc.Msg("StoreOdds.RuleMoon", Throw.Luck.Moon), 1)
		line(
			Loc.Msg(
				"StoreOdds.RulePast",
				ThrowRules.MapEnd,
				Throw.Distance.ExtraLuck * 100,
				Throw.Distance.Zone,
				Throw.Distance.ExtraMax
			),
			1
		)
		line(
			Loc.Msg(
				"StoreOdds.RuleRolls",
				Throw.Kinds.Turbo.Metres,
				ThrowRules.Rolls("Turbo"),
				ThrowRules.Rolls("Mega"),
				Throw.Kinds.Omega.Metres,
				ThrowRules.Rolls("Omega")
			),
			1
		)
		line("Boom is free and catches the same monsters", 1)
		line("Probabilities are rounded; total of displayed individual probabilities may not equal 100%.", 2, S.Muted)
		list.CanvasSize = UDim2.fromOffset(0, at + S.List.Bottom)
	end
	render()
	return page
end

return StoreOddsPage
