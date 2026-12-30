--!nocheck
-- Окно магазина за Robux (D143) без Roblox Studio: собирает настоящим кодом (UI/StoreKit, StoreCards, StoreOddsPage) окно,
-- ленту и страницу шансов из экземпляров @lune/roblox (чужое свойство или тип — ошибка) и проверяет: разделы и карточки по
-- состояниям игрока, ничего не вылезает из ленты, кнопки не меньше 44 точек, текст не мельче 12 px, картинки на месте.
-- Размеров текста и раскладку движка не проверяет — это снимки в Studio.
-- Запуск из корня репозитория: lune run scripts/lune/check_store_view.luau [файл.json] — с файлом пишет туда дерево окна для
-- просмотра в браузере (scripts/store/preview.py).

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local Env = require("./env")
local roblox = Env.roblox

local passed, failed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

-- ── Подмена движка: события, твины, перевод ─────────────────────────────────────────────────────────────────────
local signal = {
	Connect = function()
		return { Disconnect = function() end }
	end,
	Once = function() end,
	Wait = function() end,
}
for _, name in { "Activated", "MouseEnter", "MouseLeave", "MouseButton1Down", "MouseButton1Up" } do
	roblox.implementProperty("GuiButton", name, function()
		return signal
	end)
end
roblox.implementProperty("GuiObject", "InputBegan", function()
	return signal
end)
Env.Globals.TweenInfo = {
	new = function(...)
		return { ... }
	end,
}
Env.services.TweenService = {
	Create = function()
		return { Play = function() end, Completed = signal }
	end,
}
local presses = {} -- кнопка → что она делает
Env.Use("src/shared/StudUI/StudMotion.luau", {
	BindButton = function(button, _hover, _sounds, onPress)
		presses[button] = onPress
	end,
	Shake = function() end,
	ScreenScale = function()
		return 1
	end,
})

-- экран для плитки справа (UI/StoreTile): размер, палец или мышь; игрок и его атрибуты
local screen, touch = roblox.Vector2.new(1600, 900), false
local layer = roblox.Instance.new("Folder")
local refresh: any = nil
local playerAttributes: { [string]: any } = {}
local player = {
	WaitForChild = function()
		return layer
	end,
	GetAttribute = function(_, name: string)
		return playerAttributes[name]
	end,
	GetAttributeChangedSignal = function()
		return signal
	end,
}
Env.services.Players = { LocalPlayer = player }
Env.Use("src/client/UI/HudLayout.luau", {
	Screen = function()
		return screen, touch
	end,
	Track = function(place)
		refresh = place
		place()
	end,
})

local rows = serde.decode("json", process.exec("python", { "scripts/store/csv_json.py" }).stdout)
local byKey, bySource = {}, {}
for _, row in rows do
	if row.Key ~= "" then
		byKey[row.Key] = row
	end
	bySource[row.Source] = row
end
local russian = false
local missing = {}
local function tr(text: string): string
	if not russian then
		return text
	end
	local row = bySource[text]
	return if row then row.ru else text
end
local function read(value: any): string
	if type(value) == "string" then
		return tr(value)
	elseif type(value) == "table" and value.name then
		return tr(value.name)
	elseif type(value) == "table" and value.key then
		local row = byKey[value.key]
		if not row then
			missing[value.key] = true
			return value.key
		end
		return (
			(if russian then row.ru else row.Source):gsub("{(%d+)}", function(n)
				local arg = value.args[tonumber(n)]
				return if arg == nil then "" else read(arg)
			end)
		)
	end
	return tostring(value)
end
local Loc = Env.Require("ReplicatedStorage.Shared.Loc")
Loc.Set = function(label, value)
	label.Text = read(value)
end
Loc.Raw = function(label, text)
	label.Text = text
end
Loc.Text = read
Loc.Tr = tr

-- ── Настоящий код окна ──────────────────────────────────────────────────────────────────────────────────────────
local Images = Env.Require("ReplicatedStorage.Shared.Config.StoreImages")
local names = {} -- номер картинки → файл
do
	local n = 0
	for key in table.clone(Images) do
		n += 1
		if Images[key] == 0 or process.args[1] then
			Images[key] = n
		end
		names["rbxassetid://" .. Images[key]] = key
	end
end
local S = Env.Require("ReplicatedStorage.Shared.Config.UITokens").Store
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local StoreRules = Env.Require("ReplicatedStorage.Shared.StoreRules")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")
local StoreOdds = Env.Require("ReplicatedStorage.Shared.StoreOdds")
local CLIENT = "StarterPlayer.StarterPlayerScripts.Client.UI."
local StoreKit = Env.Require(CLIENT .. "StoreKit")
local StoreCards = Env.Require(CLIENT .. "StoreCards")
local StoreOddsPage = Env.Require(CLIENT .. "StoreOddsPage")
local Products = StoreRules.Config.Products

StoreRules.Force = true
do
	local n = 100
	for _, product in Products do
		n += 1
		product.id = n
	end
end

local FRIDAY = StoreRules.Config.Weekend.From + 2901 * StoreRules.Config.Weekend.Every -- «сундук + мешок», как на макете
local function view(more: any?): any
	local buyer = {
		passes = { Strength2 = true },
		store = { receipts = {}, starter = false, boost = 0, party = 0, traps = {}, seen = 0 },
		lovibums = { Turbo = 3 },
		learning = false,
		checked = true,
		random = true,
		now = FRIDAY + 34 * 3600,
	}
	local out = {
		buyer = buyer,
		coins = 4.1e6,
		zone = 5,
		price = function(key)
			return Products[key].robux
		end,
	}
	for key, value in more or {} do
		if buyer[key] ~= nil then
			buyer[key] = value
		else
			out[key] = value
		end
	end
	return out
end

-- Окно size точек целиком, как строит его Controllers/StoreController.
local function build(size: Vector2, scale: number, state: any): any
	StoreKit.SetScale(scale)
	local root = roblox.Instance.new("Frame")
	root.Name = "Fenetre"
	root.BackgroundTransparency = 1
	root.Size = roblox.UDim2.fromOffset(size.X, size.Y)
	local left = S.Nav.Width + S.Nav.Space
	local window = StoreKit.Window(root, left, 0, size.X - left, size.Y)
	local list = roblox.Instance.new("ScrollingFrame")
	list.Name = "List"
	list.BackgroundTransparency = 1
	list.Size = roblox.UDim2.fromOffset(window.BodySize.X - S.List.Bar.Right, window.BodySize.Y)
	list.ZIndex = 5
	list.Parent = window.Body
	local width = window.BodySize.X - S.List.Left - S.List.Right
	local holder = StoreKit.Box(list, "Feed", S.List.Left, 0, width, 0)
	local calls = {}
	local feed = StoreCards.Build(holder, width, state, {
		Buy = function(key)
			table.insert(calls, key)
		end,
		BuyCoins = function(kind)
			table.insert(calls, "Coin" .. kind)
		end,
		Odds = function()
			table.insert(calls, "Odds")
		end,
	})
	holder.Size = roblox.UDim2.fromOffset(width, feed.Height)
	list.CanvasSize = roblox.UDim2.fromOffset(0, feed.Height)
	Loc.Raw(window.Wallet, "$4.1M")
	return { root = root, window = window, list = list, feed = feed, width = width, calls = calls }
end

local PHONE = roblox.Vector2.new(667 - 22, 375 - 22)
local DESK = S.Size

local function sections(feed: any): string
	local out = {}
	for _, one in feed.Sections do
		table.insert(out, one.Id)
	end
	return table.concat(out, " ")
end
local function textOf(hit: any): string
	local out = {}
	for _, d in hit:GetDescendants() do
		if d.ClassName == "TextLabel" then
			table.insert(out, d.Text)
		end
	end
	return table.concat(out, "")
end
local function priced(hit: any, price: string): boolean
	local text = textOf(hit)
	return text == StoreKit.ROBUX .. price or text == price .. StoreKit.ROBUX -- порядок потомков у Lune свой
end

print("· разделы и карточки")
do
	local all = build(PHONE, 1, view()).feed
	check(
		sections(all) == "offers packs booms traps passes coins",
		"порядок разделов: " .. sections(all)
	)
	local n = 0
	for key in all.Faces do
		n += 1
	end
	check(n == 20, "4 ступени, 3 пропуска, 11 товаров и 2 за монеты: " .. n) -- из трёх наборов выходных виден один
	check(
		all.Weekend ~= nil and all.Pulse ~= nil and #all.Coins == 4 * 6,
		"выходные, пульс, монеты: " .. #all.Coins
	)
	local student = build(PHONE, 1, view({ learning = true })).feed
	check(sections(student) == "booms", "до конца обучения: " .. sections(student))
	check(
		student.Faces.CoinTurbo ~= nil and student.Faces.Omega == nil,
		"до конца обучения — только Turbo и Mega"
	)
	local bare = {}
	for key, product in Products do
		bare[key], product.id = product.id, 0
	end
	local empty = build(PHONE, 1, view()).feed
	check(
		sections(empty) == "booms" and next(empty.Faces) ~= nil,
		"без номеров товаров: " .. sections(empty)
	)
	for key, product in Products do
		product.id = bare[key]
	end
	local maxed = build(
		PHONE,
		1,
		view({
			passes = { Strength16 = true, Money2 = true, VIP = true, FastHatch = true },
		})
	).feed
	check(
		maxed.Pulse == nil and textOf(maxed.Hits.Strength2) == "Owned",
		"×16 куплен: все ступени — Owned"
	)
	check(textOf(maxed.Faces.Strength16):find("MAX", 1, true) ~= nil, "×16 куплен — «MAX»")
	local after = build(
		PHONE,
		1,
		view({
			store = {
				receipts = {},
				starter = true,
				boost = 0,
				party = 0,
				traps = {},
				seen = 0,
			},
			now = FRIDAY - 3600,
		})
	).feed
	check(after.Faces.Starter == nil, "Starter Pack куплен, а виден")
	check(after.Weekend == nil and next(after.Hits) ~= nil, "в будни — набор без кнопки")
	local named = false
	for key in after.Hits do
		named = named or key:find("Weekend", 1, true) ~= nil
	end
	check(not named, "в будни у набора кнопка")
end

print("· кнопки: вид и что нажато")
do
	local made = build(PHONE, 1, view())
	local hits = made.feed.Hits
	check(textOf(hits.Strength2) == "Owned", "×2 куплен: " .. textOf(hits.Strength2))
	check(priced(hits.Strength4, "24"), "×4 — цена: " .. textOf(hits.Strength4))
	for key, hit in hits do
		presses[hit]()
		check(
			made.calls[#made.calls] == key,
			key .. ": нажатие ушло как " .. tostring(made.calls[#made.calls])
		)
	end
	made.feed.Update(view({
		price = function()
			return nil
		end,
	}))
	check(textOf(hits.Omega) == "See price", "цены нет: " .. textOf(hits.Omega))
	check(not textOf(made.feed.Faces.Starter):find("One by one 0", 1, true), "сумма без цен")
	made.feed.Update(view({ random = false }))
	for _, key in { "Omega", "Crate", "CoinTurbo", "CoinMega" } do
		check(textOf(hits[key]) == "Not available", key .. " при запрете: " .. textOf(hits[key]))
	end
	check(priced(hits.Bubble, "59"), "ловушки при запрете продаются")
	made.feed.Update(view({ lovibums = { Turbo = 90, Omega = 97 } }))
	check(textOf(hits.Omega) == "No room" and textOf(hits.CoinTurbo) == "No room", "запас полон")
end

-- прямоугольник x, y, w, h потомка в точках предка root; UIScale — единица
local function rect(object: any, root: any): (number, number, number, number)
	if object == root then
		return 0, 0, root.Size.X.Offset, root.Size.Y.Offset
	end
	local px, py, pw, ph = rect(object.Parent, root)
	local size, at, anchor = object.Size, object.Position, object.AnchorPoint
	local w, h = size.X.Scale * pw + size.X.Offset, size.Y.Scale * ph + size.Y.Offset
	return px + at.X.Scale * pw + at.X.Offset - anchor.X * w, py + at.Y.Scale * ph + at.Y.Offset - anchor.Y * h, w, h
end

print("· размеры")
for _, case in
	{
		{ "телефон 667", PHONE, 1, false },
		{ "компьютер", DESK, 1.6, false },
		{ "телефон, русский", PHONE, 1, true },
	}
do
	russian = case[4]
	local made = build(case[2], case[3], view({ random = false }))
	local feed = made.root:FindFirstChild("List", true):FindFirstChild("Feed")
	local rects = {}
	for _, child in feed:GetChildren() do
		local x, y, w, h = rect(child, feed)
		if child.Name ~= "Halo" and child.Name ~= "White" then
			check(x >= -0.01 and x + w <= made.width + 0.01, ("%s: %s шире ленты"):format(case[1], child.Name))
			check(y >= -0.01 and y + h <= made.feed.Height, ("%s: %s ниже ленты"):format(case[1], child.Name))
			table.insert(rects, { child.Name, x, y, w, h })
		end
	end
	for i, a in rects do
		for j = i + 1, #rects do
			local b = rects[j]
			local cross = a[2] + a[4] > b[2] + 0.5
				and b[2] + b[4] > a[2] + 0.5
				and a[3] + a[5] > b[3] + 0.5
				and b[3] + b[5] > a[3] + 0.5
			check(not cross, ("%s: %s и %s друг на друге"):format(case[1], a[1], b[1]))
		end
	end
	for _, d in made.root:GetDescendants() do
		if d.ClassName == "TextButton" then
			local _, _, w, h = rect(d, made.root)
			check(
				w >= 44 - 0.01 and h >= 44 - 0.01,
				("%s: %s — касание %d × %d"):format(case[1], d.Name, w, h)
			)
		elseif d.ClassName == "UITextSizeConstraint" then
			check(
				d.MinTextSize >= 12 and d.MaxTextSize >= d.MinTextSize,
				case[1] .. ": мелкий текст «" .. d.Parent.Text .. "»"
			)
		elseif d.ClassName == "TextLabel" and not d.TextScaled then
			check(d.TextSize * case[3] >= 12, case[1] .. ": мелкий текст «" .. d.Text .. "»")
		elseif d.ClassName == "ImageLabel" then
			check(names[d.Image] ~= nil, case[1] .. ": картинка " .. d.Image)
		end
	end
end
russian = false

print("· страница шансов")
do
	for _, size in { PHONE, DESK } do
		local made = build(size, 1, view())
		local back = 0
		local page = StoreOddsPage.Build(made.window.Body, made.window.BodySize, {
			zone = 4,
			moon = false,
			meters = { Z1 = 0.4 },
		}, function()
			back += 1
		end)
		local function chip(text: string): any
			for _, d in page:GetDescendants() do
				if d.ClassName == "TextButton" and textOf(d) == text then
					return d
				end
			end
			error("нет кнопки " .. text)
		end
		local function has(text: string): boolean
			for _, d in page:GetDescendants() do
				if d.ClassName == "TextLabel" and d.Text == text then
					return true
				end
			end
			return false
		end
		presses[chip("Omega")]()
		check(
			has("6.4498%") and has("48.643%") and has("35.527%") and has("9.3802%"),
			"Omega, зона 4: «все монстры», первая значащая цифра и ещё четыре"
		)
		check(has("100%"), "сумма 100 %")
		presses[chip("−")]()
		check(has("Zone 3"), "зона назад")
		for _ = 1, 9 do
			presses[chip("+")]()
		end
		check(has("Zone 12"), "до зоны 12")
		presses[chip("Lands:\nMiddle")]()
		check(has("Lands:\nEnd"), "глубина")
		presses[chip("Moon Night:\noff")]()
		check(has("Moon Night:\non"), "лунная ночь")
		presses[chip("Past the end:\n0 m")]()
		check(has("Past the end:\n100 m"), "метры за концом")
		for _ = 1, 3 do
			presses[chip("+")]()
		end
		check(has("Zone 3"), "по кругу")
		presses[chip("Back")]()
		check(back == 1, "назад")
		for _, d in page:GetDescendants() do
			if d.ClassName == "UITextSizeConstraint" then
				check(d.MinTextSize >= 12, "мелкий текст «" .. d.Parent.Text .. "»")
			end
		end
	end
	check(ThrowRules.Zones == 12 and GameConfig.Catch.Names.Omega == "Omega", "зоны и имя")
end

print("· плитка справа")
do
	local StoreTile = Env.Require(CLIENT .. "StoreTile")
	local opened = 0
	playerAttributes.GuideStep = Env.Require("ReplicatedStorage.Shared.GuideRules").Done
	StoreTile.Init(function(key)
		return Products[key].robux
	end, function()
		opened += 1
	end)
	local function tile(): any
		refresh()
		return layer:FindFirstChild("StoreTile"):FindFirstChild("Tile")
	end
	local function shows(text: string): boolean
		local one = tile()
		return one ~= nil and textOf(one):find(text, 1, true) ~= nil
	end
	check(tile() == nil, "пропуска ещё не проверены, а плитка есть")
	StoreTile.SetPasses({}, true)
	check(shows("×2 Strength") and shows("8"), "ничего не куплено — ×2 за 8")
	StoreTile.SetPasses({ Strength2 = true }, true)
	check(shows("×4 Strength") and shows("24"), "куплен ×2 — следующая ×4 за 24")
	presses[tile():FindFirstChild("Open")]()
	check(opened == 1, "нажатие открывает магазин")
	for _, case in { { "InCannon", true }, { "InFlight", true }, { "Catching", "x" }, { "GuideStep", 3 } } do
		local was = playerAttributes[case[1]]
		playerAttributes[case[1]] = case[2]
		check(tile() == nil, "плитка видна при " .. case[1])
		playerAttributes[case[1]] = was
	end
	Env.Attributes.Phase = "DoomNight"
	check(tile() == nil, "плитка видна в Raid night")
	Env.Attributes.Phase = nil
	touch = true
	check(tile() == nil, "плитка видна на телефоне")
	touch = false
	StoreRules.Force = false
	check(tile() == nil, "плитка видна при выключенном магазине")
	StoreRules.Force = true
	check(tile() ~= nil, "плитка не вернулась")
	StoreTile.SetPasses({ Strength16 = true }, true)
	check(tile() == nil, "куплен ×16, а плитка есть")
	StoreTile.SetPasses({ Strength2 = true }, true)
end

for key in missing do
	check(false, "нет ключа " .. key .. " в Game.csv")
end

-- ── Дерево окна для браузера ────────────────────────────────────────────────────────────────────────────────────
local function hex(color: any): string
	return ("#%02x%02x%02x"):format(math.round(color.R * 255), math.round(color.G * 255), math.round(color.B * 255))
end
local function dump(object: any): any
	local out = { class = object.ClassName, name = object.Name, kids = {} }
	if object:IsA("GuiObject") then
		local p, s, a = object.Position, object.Size, object.AnchorPoint
		out.pos = { p.X.Scale, p.X.Offset, p.Y.Scale, p.Y.Offset }
		out.size = { s.X.Scale, s.X.Offset, s.Y.Scale, s.Y.Offset }
		out.anchor = { a.X, a.Y }
		out.z, out.rot, out.show = object.ZIndex, object.Rotation, object.Visible
		out.bg, out.alpha = hex(object.BackgroundColor3), 1 - object.BackgroundTransparency
		out.auto, out.clip, out.order = object.AutomaticSize.Name, object.ClipsDescendants, object.LayoutOrder
		if object.ClassName == "TextLabel" then
			out.text, out.color, out.fade = object.Text, hex(object.TextColor3), 1 - object.TextTransparency
			out.ax, out.ay = object.TextXAlignment.Name, object.TextYAlignment.Name
			out.px = if object.TextScaled then nil else object.TextSize
		elseif object.ClassName == "ImageLabel" then
			out.image, out.fit = names[object.Image], object.ScaleType.Name
			out.tint, out.fade = hex(object.ImageColor3), 1 - object.ImageTransparency
			out.tile = object.TileSize.X.Offset
			out.rect = {
				object.ImageRectOffset.X,
				object.ImageRectOffset.Y,
				object.ImageRectSize.X,
				object.ImageRectSize.Y,
			}
			local c = object.SliceCenter
			out.slice = { c.Min.X, c.Min.Y, c.Max.X, c.Max.Y, object.SliceScale }
		end
	elseif object.ClassName == "UICorner" then
		out.radius = object.CornerRadius.Offset
	elseif object.ClassName == "UIStroke" then
		out.color, out.width, out.fade = hex(object.Color), object.Thickness, 1 - object.Transparency
	elseif object.ClassName == "UIGradient" then
		out.stops, out.rot = {}, object.Rotation
		for _, k in object.Color.Keypoints do
			table.insert(out.stops, { k.Time, hex(k.Value) })
		end
	elseif object.ClassName == "UITextSizeConstraint" then
		out.max, out.min = object.MaxTextSize, object.MinTextSize
	elseif object.ClassName == "UIScale" then
		out.scale = object.Scale
	elseif object.ClassName == "UIListLayout" then
		out.gap = object.Padding.Offset
	elseif object.ClassName == "UIPadding" then
		out.left, out.right = object.PaddingLeft.Offset, object.PaddingRight.Offset
	end
	for _, child in object:GetChildren() do
		table.insert(out.kids, dump(child))
	end
	return out
end
if process.args[1] then
	local shots = {}
	local shot
	function shot(
		id: string,
		size: Vector2,
		scale: number,
		ru: boolean,
		on: number,
		section: string,
		tall: boolean?,
		zone: number?
	)
		russian = ru
		local made = build(size, scale, view())
		local ends = made.window.BodySize.Y
		if section == "odds" then
			made.list.Visible = false
			local page = StoreOddsPage.Build(
				made.window.Body,
				made.window.BodySize,
				{ zone = zone or 4, moon = zone ~= nil, meters = {} },
				function() end
			)
			for _, d in page:GetDescendants() do -- вкладка Omega — как в промпте владельца
				if d.ClassName == "TextButton" and textOf(d) == tr("Omega") then
					presses[d]()
					break
				end
			end
			local rows = page:FindFirstChild("Table")
			ends = rows.Position.Y.Offset + rows.CanvasSize.Y.Offset
		else
			ends = made.feed.Height
			for _, one in made.feed.Sections do
				if one.Id == section then
					local most = made.feed.Height - made.window.BodySize.Y
					local feed = made.list:FindFirstChild("Feed")
					feed.Position = roblox.UDim2.fromOffset(S.List.Left, -math.min(one.Head.Position.Y.Offset, most))
				end
			end
		end
		local column = StoreKit.Box(made.root, "Nav", 0, 0, S.Nav.Width, size.Y, 3)
		local height = math.min(S.Nav.Height, (size.Y - 4 * S.Nav.Gap) / 5)
		for i, one in StoreKit.Menu do
			local nav = StoreKit.Nav(
				column,
				(i - 1) * (height + S.Nav.Gap),
				height,
				one.Id,
				one.Name,
				one.Icon,
				one.Color,
				function() end
			)
			nav.SetOn(i == on)
			nav.SetNew(i == 1)
		end
		if tall then -- окно такой высоты, что листать нечего
			return shot(id, roblox.Vector2.new(size.X, size.Y - made.window.BodySize.Y + ends), scale, ru, on, section)
		end
		table.insert(shots, { name = id, scale = scale, w = size.X, h = size.Y, tree = dump(made.root) })
	end
	shot("pc_offers", DESK, 1.6, false, 1, "offers")
	shot("pc_odds", DESK, 1.6, false, 5, "odds")
	shot("pc_all", DESK, 1.6, false, 1, "offers", true)
	local WHERE = { offers = 1, packs = 1, booms = 2, traps = 3, passes = 4, coins = 5, odds = 5 }
	for _, id in { "offers", "packs", "booms", "traps", "passes", "coins", "odds" } do
		shot("phone_en_" .. id, PHONE, 1, false, WHERE[id], id)
		shot("phone_ru_" .. id, PHONE, 1, true, WHERE[id], id)
	end
	for _, id in { "offers", "odds" } do
		local name = if id == "odds" then "odds_all" else "all"
		shot("phone_en_" .. name, PHONE, 1, false, WHERE[id], id, true)
		shot("phone_ru_" .. name, PHONE, 1, true, WHERE[id], id, true)
	end
	for _, ru in { false, true } do -- последняя зона: видна и третья кнопка, метры за концом карты
		shot("phone_" .. (if ru then "ru" else "en") .. "_odds_zone12", PHONE, 1, ru, 5, "odds", false, 12)
	end
	russian = false
	refresh()
	local tile = layer:FindFirstChild("StoreTile"):FindFirstChild("Tile")
	tile.AnchorPoint, tile.Position = roblox.Vector2.one / 2, roblox.UDim2.fromScale(0.5, 0.5)
	table.insert(shots, { name = "tile", scale = 1, text = 1.6, w = 200, h = 180, tree = dump(tile) })
	-- все строки таблицы шансов, какие бывают на телефоне: просмотр меряет настоящим шрифтом, не касаются ли столбцы
	local O = S.Odds
	local body = build(PHONE, 1, view()).window.BodySize
	local nameW, columns = StoreOddsPage.Columns(StoreOddsPage.TableWidth(body.X))
	local rows, seen = {}, {}
	local function row(cells: { string })
		local key = table.concat(cells, "|")
		if not seen[key] then
			seen[key] = true
			table.insert(rows, cells)
		end
	end
	for _, ru in { false, true } do
		russian = ru
		local function heads(): { string }
			local made = build(PHONE, 1, view())
			local page = StoreOddsPage.Build(
				made.window.Body,
				made.window.BodySize,
				{ zone = 1, moon = false, meters = {} },
				function() end
			)
			local out, y = {}, nil
			for _, label in page:FindFirstChild("Table"):GetChildren() do -- шапка — строка второй подложки
				if label.ClassName == "Frame" and not y then
					y = label.Position.Y.Offset
				elseif label.ClassName == "TextLabel" and y and #out < #columns + 1 then
					table.insert(out, label.Text)
				end
			end
			return out
		end
		row(heads())
		for _, kind in StoreOdds.Kinds do
			for zone = 1, ThrowRules.Zones do
				for _, depth in O.Depths do
					for _, moon in { false, true } do
						for _, extra in if zone == ThrowRules.Zones then O.Metres else { 0 } do
							local odds = StoreOdds.Of(
								kind,
								{ zone = zone, depth = depth[2], extra = extra, moon = moon, meter = 0 }
							)
							local function add(name: string, chances: { number }, total: number)
								local cells = { Loc.Tr(name) }
								for _, chance in chances do
									table.insert(cells, StoreOdds.Percent(chance))
								end
								table.insert(cells, StoreOdds.Percent(total))
								row(cells)
							end
							for _, item in odds.items do
								add(item.name, item.chances, item.total)
							end
							add("All monsters", odds.rarities, 1)
						end
					end
				end
			end
		end
	end
	russian = false
	local widths = { nameW }
	for _, column in columns do
		table.insert(widths, column.Width)
	end
	fs.writeFile(
		process.args[1],
		serde.encode("json", {
			shots = shots,
			odds = { rows = rows, widths = widths, text = math.ceil(O.Small * S.FontLine) / S.FontLine, stroke = 1.25 },
		})
	)
end

-- таблица шансов на телефоне: самое длинное имя (мерка Roblox) помещается целиком, столбцы — ровно вся таблица
do
	local O = S.Odds
	local total = O.Name
	for _, width in O.Columns do
		total += width
	end
	check(O.Name > O.Longest, "шансы: имя помещается в столбец")
	check(
		total == StoreOddsPage.TableWidth(build(PHONE, 1, view()).window.BodySize.X),
		"шансы: столбцы — вся таблица"
	)
end

print(("ИТОГ: пройдено %d, ошибок %d"):format(passed, failed))
process.exit(if failed == 0 then 0 else 1)
