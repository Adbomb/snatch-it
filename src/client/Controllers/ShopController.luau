-- Окно «Магазин» Ловибумов (D55, D121, Stud-UI D20: зелёные кнопка и шапка — магазин). Две карточки: Турбо
-- («Flies 50 m farther») и Мега («Rolls twice, keeps the rarer one») — вращающаяся 3D-модель (World/LovibumModel), что
-- даёт, запас «N/9», цена набора, наклейка «×3» и «Купить»: одна покупка — всегда набор из Catch.PerBuy штук (D61).
-- Бум бесплатный — о нём строка внизу. Кнопка «Odds» показывает на месте карточек таблицу шансов (UI/ShopOdds), внизу —
-- шанс босса на первой и последней ступени биома; «Back» — возвращает карточки.
-- Цену клиент считает сам по зоне, куда достаёт сила (CatchRules.Price, ThrowRules.ReachZone); с ростом силы она
-- меняется на экране, и в «Buy» уходит ровно та, что на экране. Покупку проверяет и проводит сервер (ShopAction →
-- ShopService): стала дороже — откажет строкой «Price changed»; окно показывает его ответ (LovibumsChanged).
-- «Купить» серая — не хватает монет или набор не помещается в запас («No room», запас красный).
-- Кнопки «Магазин» нет, пока сервер не открыл магазин (open); во время поимки (атрибут Catching) окно не открывается и
-- закрывается.
-- Адаптивно, как «Инвентарь»: размер окна — по экрану (ниже кнопок Roblox), на телефоне масштаб не меньше PhoneScale,
-- кнопки на касание не ниже MinTouch px; в Studio экран подменяют атрибуты игрока DevViewport и DevTouch. Низкое окно
-- (телефон) — в карточке фигурка слева, текст и «Купить» справа; высокое — фигурка сверху.
-- Включён магазин за Robux (StoreRules.On, D143) — кнопка «Shop» открывает его окно (StoreController), это окно — нет.
-- Тексты со вставками — Loc (D105). Зависит от Loc, Shared/StudUI, Shared/NumberFormat, Shared/CatchRules,
-- Shared/ThrowRules, Remotes, Config/GameConfig, Config/UITokens, UI/MenuHud, UI/HudIcons, UI/ShopOdds,
-- World/LovibumModel.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local CatchRules = require(Shared:WaitForChild("CatchRules"))
local GameConfig = require(Config:WaitForChild("GameConfig"))
local Loc = require(Shared:WaitForChild("Loc"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local Client = script.Parent.Parent
local HudIcons = require(Client:WaitForChild("UI"):WaitForChild("HudIcons"))
local MenuHud = require(Client:WaitForChild("UI"):WaitForChild("MenuHud"))
local ShopOdds = require(Client:WaitForChild("UI"):WaitForChild("ShopOdds"))
local StoreController = require(script.Parent:WaitForChild("StoreController"))
local LovibumModel = require(Client:WaitForChild("World"):WaitForChild("LovibumModel"))

local T = UITokens.Shop
local Catch = GameConfig.Catch
local player = Players.LocalPlayer

-- Что даёт вид: добавка к дальности — из Config/Throw.Kinds.
local EFFECTS: { [string]: Loc.Text } = {
	Turbo = Loc.Msg("Shop.AddMetres", GameConfig.Throw.Kinds.Turbo.Metres),
	Mega = "Rolls twice, keeps the rarer one",
}

local ShopController = {}

type Profile = {
	key: string,
	window: Vector2,
	boost: number,
	button: number,
	compact: boolean,
}
type Card = {
	stock: TextLabel,
	price: TextLabel,
	buy: GuiButton,
	cost: number?, -- цена на экране: она и уходит на сервер
	ready: boolean, -- «Купить» активна
	camera: Camera,
	center: Vector3,
	distance: number,
}

local state: any = { lovibums = {}, coins = 0, open = false }
local waitingUntil = 0 -- после «Купить» — ждём ответа сервера (LovibumsChanged), повторное нажатие не шлём
local profile: Profile
local gui: ScreenGui? = nil
local menu: any
local cards: { [string]: Card } = {}
local cardsRow: Frame -- карточки и таблица шансов стоят на одном месте: видно одно из двух
local oddsTable: Frame
local oddsButton: GuiButton
local note: TextLabel -- «Boom — free, always»; у таблицы — для какой глубины шансы
local coinsLabel: TextLabel
local bossLabel: TextLabel -- на странице шансов — вместо монет
local hudButton: GuiButton? = nil
local spin = 0

local function money(n: number): string
	return "$" .. NumberFormat.Short(n)
end

local function hex(color: Color3): string
	return "#" .. color:ToHex()
end

-- Раскладка под текущий экран (как у «Инвентаря»).
local function measure(): Profile
	local fake = GameConfig.DevMode and player:GetAttribute("DevViewport")
	local inset = GuiService:GetGuiInset().Y
	local viewport = if typeof(fake) == "Vector2" then fake else workspace.CurrentCamera.ViewportSize
	local screen = math.clamp(
		math.min(viewport.X / Motion.REFERENCE.X, viewport.Y / Motion.REFERENCE.Y),
		Motion.MIN_SCALE,
		Motion.MAX_SCALE
	)
	local touch = if typeof(fake) == "Vector2"
		then player:GetAttribute("DevTouch") == true
		else UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	local scale = if touch then math.max(screen, T.PhoneScale) else screen
	local w = math.clamp(math.floor((viewport.X - 2 * T.Margin) / scale), T.MinWindow.X, T.Window.X)
	local h = math.clamp(math.floor((viewport.Y - inset - 2 * T.Margin) / scale), T.MinWindow.Y, T.Window.Y)
	local button = if touch then math.max(T.Button, math.ceil(T.MinTouch / scale)) else T.Button
	return {
		key = ("%dx%d:%d"):format(w, h, button),
		window = Vector2.new(w, h),
		boost = scale / Motion.ScreenScale(),
		button = button,
		compact = h < T.CompactHeight,
	}
end

local function send(...)
	Remotes.Get(Remotes.Names.ShopAction):FireServer(...)
end

-- 3D-превью Ловибума: модель во ViewportFrame, камера обходит её по кругу (модель не двигается).
local function preview(parent: GuiObject, kind: string, z: number): (Camera, Vector3, number)
	local view = Instance.new("ViewportFrame")
	view.Name = "Apercu"
	view.BackgroundTransparency = 1
	view.Size = UDim2.fromScale(1, 1)
	view.Ambient = Color3.fromRGB(170, 170, 180)
	view.LightColor = Color3.new(1, 1, 1)
	view.LightDirection = Vector3.new(-0.5, -1, -0.7)
	view.ZIndex = z
	view.Parent = parent
	local model = LovibumModel.Build(kind)
	LovibumModel.Place(model, CFrame.new(), 0, 1, true)
	model.Parent = view
	local size, center = LovibumModel.Bounds(kind)
	local camera = Instance.new("Camera")
	camera.FieldOfView = 32
	camera.Parent = view
	view.CurrentCamera = camera
	local distance = size.Magnitude / 2 / math.sin(math.rad(camera.FieldOfView / 2)) * 1.08
	return camera, center, distance
end

local function placeCamera(card: Card, angle: number)
	local dir = Vector3.new(math.sin(angle), 0.42, math.cos(angle)).Unit -- лицо Ловибума смотрит в +Z
	card.camera.CFrame = CFrame.lookAt(card.center + dir * card.distance, card.center)
end

-- «Buy» на карточке вида kind.
local function press(kind: string)
	local c = cards[kind]
	if not c.ready then
		Motion.Shake(c.buy) -- причина видна на карточке
		return
	end
	if os.clock() < waitingUntil then
		return -- прошлая покупка ещё не подтверждена сервером
	end
	waitingUntil = os.clock() + T.BuyWait
	send("Buy", kind, c.cost)
end

-- Строка покупки: наклейка «×3» (одна покупка — набор, D61) и «Купить» на остальную ширину.
local function buyRow(parent: Instance, kind: string, x: number, top: number, width: number): GuiButton
	local b = profile.button
	local pack = UI.Text(parent, "×" .. tostring(Catch.PerBuy), {
		Name = "Lot",
		Size = UDim2.fromOffset(T.Pack, b),
		Position = UDim2.fromOffset(x, top),
		AnchorPoint = Vector2.zero,
		TextSize = T.PackText,
		Color = T.PackColor,
		ZIndex = 8,
	})
	pack.AutoLocalize = false
	local left = T.Pack + T.PackGap
	local buy = UI.Button(parent, {
		Name = "Acheter",
		Theme = "green",
		Size = Vector2.new(width - left, b),
		Position = UDim2.fromOffset(x + (left + width) / 2, top + b / 2),
		Text = "Buy",
		TextSize = T.BuyText,
		ZIndex = 7,
	})
	Motion.BindButton(buy, 1.05, nil, function()
		press(kind)
	end)
	return buy
end

-- Карточка вида: фигурка, название, что даёт, запас, цена и строка покупки. ПК — фигурка сверху, телефон — слева.
local function card(parent: Instance, kind: string, x: number, width: number, height: number)
	local compact = profile.compact
	local pad = if compact then T.PadCompact else T.Pad
	local buyTop = height - pad - profile.button
	local box = UI.InsetBox(parent, {
		Name = "Carte_" .. kind,
		Size = UDim2.fromOffset(width, height),
		Position = UDim2.fromOffset(x, 0),
		ZIndex = 4,
	})
	local lines = T.Lines
	local stageSize, textX, textTop
	if compact then
		stageSize = math.min(height - 2 * pad, math.floor(width * T.StageShare))
		textX, textTop = 2 * pad + stageSize, pad
	else
		local text = lines.Name.Height + lines.Effect.Height + lines.Stock.Height + lines.Price.Height
		textX, textTop = pad, buyTop - pad - text
		stageSize = textTop - pad
	end
	local textW = width - textX - pad

	local stage = Instance.new("Frame")
	stage.Name = "Scene"
	stage.BackgroundTransparency = 1
	stage.Size = UDim2.fromOffset(stageSize, stageSize)
	stage.AnchorPoint = Vector2.new(0.5, 0.5)
	stage.Position = if compact
		then UDim2.new(0, pad + stageSize / 2, 0.5, 0)
		else UDim2.new(0.5, 0, 0, pad + stageSize / 2)
	stage.ZIndex = 5
	stage.Parent = box
	UI.Sunburst(stage, stageSize * 0.9).ZIndex = 5
	local camera, center, distance = preview(stage, kind, 6)

	local y = textTop
	local function line(name: string, spec: { Height: number, Share: number, Text: number }, color: Color3?): TextLabel
		local h = if compact then math.floor((buyTop - T.LinesGap - textTop) * spec.Share) else spec.Height
		local label = UI.Text(box, "", {
			Name = name,
			Font = if spec == lines.Name then "Heavy" else "Bold",
			Size = UDim2.fromOffset(textW, h),
			Position = UDim2.fromOffset(textX, y),
			AnchorPoint = Vector2.zero,
			AlignX = Enum.TextXAlignment.Left,
			Max = spec.Text,
			Min = T.MinText,
			Color = color,
			Rich = true,
			ZIndex = 7,
		})
		y += h
		return label
	end
	line("Nom", lines.Name, T.KindColor[kind]).Text = Catch.Names[kind]
	Loc.Set(line("Effet", lines.Effect), EFFECTS[kind])
	local c: Card = {
		stock = line("Stock", lines.Stock),
		price = line("Prix", lines.Price),
		buy = buyRow(box, kind, textX, buyTop, textW),
		cost = nil,
		ready = false,
		camera = camera,
		center = center,
		distance = distance,
	}
	cards[kind] = c
	placeCamera(c, spin)
end

-- Показать таблицу шансов (odds) или карточки.
local function showPage(odds: boolean)
	cardsRow.Visible = not odds
	oddsTable.Visible = odds
	UI.SetButtonText(oddsButton, if odds then "Back" else "Odds")
	note.Text = if odds then "Odds in the middle of a zone" else "Boom — free, always"
	note.TextColor3 = if odds then UI.Colors.White else T.KindColor.Boom
	coinsLabel.Visible, bossLabel.Visible = not odds, odds
end

local function build()
	profile = measure()
	if gui then
		if menu and menu.Destroy then
			menu.Destroy()
		end
		gui:Destroy()
	end
	local screen = UI.ScreenGui("Magasin", 12)
	screen.Enabled = false
	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen
	local inset = GuiService:GetGuiInset().Y
	local win = UI.Window(screen, {
		Size = profile.window,
		Title = "Catchaboom Shop",
		Header = T.Header,
		Icon = HudIcons.Get("Shop"),
		TitleWidth = math.min(620, profile.window.X - 180),
		Position = UDim2.new(0.5, 0, 0.5, inset / 2),
	})
	local corps = win.Corps
	local W = win.Width - 5
	local H = corps.Size.Y.Offset
	local pad = T.Pad
	local b = profile.button

	-- нижняя строка: слева две надписи, справа «Odds» / «Back»
	local footTop = H - pad - b
	local function line(name: string, y: number, max: number): TextLabel
		return UI.Text(corps, "", {
			Name = name,
			Font = "Bold",
			Size = UDim2.fromOffset(W - 2 * pad - T.OddsButton - T.Gap, b / 2),
			Position = UDim2.fromOffset(pad, y),
			AnchorPoint = Vector2.zero,
			AlignX = Enum.TextXAlignment.Left,
			Max = max,
			Min = T.MinText,
			Rich = true,
			ZIndex = 5,
		})
	end
	note = line("Note", footTop, T.FreeText)
	coinsLabel = line("Pieces", footTop + b / 2, T.CoinsText)
	bossLabel = line("Boss", footTop + b / 2, T.CoinsText)
	local function bossOneIn(stage: number): number
		return ThrowRules.OneIn(ThrowRules.BossChance(stage))
	end
	Loc.Set(bossLabel, Loc.Msg("Shop.BossOdds", bossOneIn(1), bossOneIn(GameConfig.StagesPerBiome)))
	oddsButton = UI.Button(corps, {
		Name = "VoirChances",
		Theme = "blue",
		Size = Vector2.new(T.OddsButton, b),
		Position = UDim2.fromOffset(W - pad - T.OddsButton / 2, footTop + b / 2),
		Text = "Odds",
		TextSize = T.BuyText,
		ZIndex = 5,
	})
	Motion.BindButton(oddsButton, 1.05, nil, function()
		showPage(not oddsTable.Visible)
	end)

	-- карточки продаваемых видов и на том же месте таблица шансов
	local pageW, pageH = W - 2 * pad, footTop - T.Gap - pad
	cardsRow = Instance.new("Frame")
	cardsRow.Name = "Cartes"
	cardsRow.BackgroundTransparency = 1
	cardsRow.Size = UDim2.fromOffset(pageW, pageH)
	cardsRow.Position = UDim2.fromOffset(pad, pad)
	cardsRow.ZIndex = 4
	cardsRow.Parent = corps
	local sold = {}
	for _, kind in Catch.Kinds do
		if Catch.KindPrice[kind] then -- Omega (D143) за монеты не продаётся
			table.insert(sold, kind)
		end
	end
	local cardW = math.floor((pageW - (#sold - 1) * T.Gap) / #sold)
	cards = {}
	for i, kind in sold do
		card(cardsRow, kind, (i - 1) * (cardW + T.Gap), cardW, pageH)
	end
	oddsTable = ShopOdds.Build(corps, pageW, pageH)
	oddsTable.Position = UDim2.fromOffset(pad, pad)
	showPage(false)
	-- крестик «Fermer» привязывает сам Motion.Window
	menu = Motion.Window(screen, win.Fenetre, { Keep = { Toasts = true, Magasin = true }, Size = profile.boost })
	Motion.SpinSunbursts(screen)
end

local function render()
	if not menu then
		return
	end
	local zone = ThrowRules.ReachZone(player:GetAttribute("Strength") or 0)
	for kind, c in cards do
		local stock = CatchRules.Stock(state.lovibums, kind)
		local price = CatchRules.Price(zone, kind) or 0
		local room = stock + Catch.PerBuy <= Catch.MaxStock
		local afford = state.coins >= price
		c.cost = price
		-- можно ли купить — тем же правилом, что у сервера
		c.ready = state.open == true and CatchRules.CheckBuy(zone, kind, price, state.coins, state.lovibums) ~= nil
		Loc.Set(
			c.stock,
			Loc.Msg(
				"Shop.Have",
				if room then UI.Colors.HighlightHex else hex(UI.Colors.Danger),
				("%d/%d"):format(stock, Catch.MaxStock)
			)
		)
		Loc.Set(
			c.price,
			Loc.Msg(
				"Shop.PriceForColored",
				hex(if afford then UI.Colors.Positive else UI.Colors.Danger),
				money(price),
				Catch.PerBuy
			)
		)
		UI.SetButtonText(c.buy, if room then "Buy" else "No room")
		UI.Recolor(c.buy, if c.ready then "green" else "gray")
		UI.SetDisabled(c.buy, not c.ready)
	end
	Loc.Set(coinsLabel, Loc.Msg("Shop.YouHave", money(state.coins)))
end

local function isOpen(): boolean
	return menu ~= nil and menu.IsOpen
end

-- Открыть магазин (кнопка HUD) — всегда на карточках. Во время поимки и обучения — нельзя (сервер всё равно откажет в
-- покупке).
function ShopController.Open()
	if StoreRules.On() then
		StoreController.Open()
		return
	end
	if player:GetAttribute("Catching") then
		return
	end
	if not state.open then
		return
	end
	if not menu or measure().key ~= profile.key then
		build()
	end
	showPage(false)
	render()
	menu.Open()
	send("Open")
end

local function toggle()
	if StoreRules.On() then
		StoreController.Toggle()
		return
	end
	if isOpen() then
		menu.Close()
	else
		ShopController.Open()
	end
end

local function updateHud()
	if hudButton and hudButton.Parent then
		(hudButton.Parent :: GuiObject).Visible = state.open == true
	end
end

function ShopController.Init()
	-- Кнопка «Магазин» в колонке меню HUD v2 (третья, под «Защитой»); у ученика её нет до конца обучения.
	hudButton = MenuHud.Add("Shop", "Shop", "green", 3, toggle, { icon = "Shop" })
	updateHud()
	Remotes.Get(Remotes.Names.LovibumsChanged).OnClientEvent:Connect(function(payload)
		if type(payload) ~= "table" then
			return
		end
		state = payload
		waitingUntil = 0 -- сервер ответил
		updateHud()
		if isOpen() then
			if not state.open then
				menu.Close()
			else
				render()
			end
		end
	end)
	player:GetAttributeChangedSignal("Coins"):Connect(function()
		local coins = player:GetAttribute("Coins")
		if type(coins) == "number" then
			state.coins = coins
			if isOpen() then
				render()
			end
		end
	end)
	-- сила выросла — цена могла стать другой
	player:GetAttributeChangedSignal("Strength"):Connect(function()
		if isOpen() then
			render()
		end
	end)
	player:GetAttributeChangedSignal("Catching"):Connect(function()
		if player:GetAttribute("Catching") and isOpen() then
			menu.Close()
		end
	end)
	-- окно может открыть сервер (Remotes.OpenWindow «Shop»: подсказки, проверки в Studio)
	Remotes.Get(Remotes.Names.OpenWindow).OnClientEvent:Connect(function(window)
		if window == "Shop" and not isOpen() then
			ShopController.Open()
		end
	end)
	-- только Studio, проверки без мыши: атрибут игрока DevShopBuy = вид — нажать «Buy» на его карточке в открытом окне
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("DevShopBuy"):Connect(function()
			local kind = player:GetAttribute("DevShopBuy")
			player:SetAttribute("DevShopBuy", nil)
			if type(kind) == "string" and cards[kind] and isOpen() and cardsRow.Visible then
				press(kind)
			end
		end)
	end
	-- превью медленно обходит Ловибумов, пока открыты карточки
	RunService.RenderStepped:Connect(function(dt)
		if not isOpen() or not cardsRow.Visible then
			return
		end
		spin += dt * T.Turn * 2 * math.pi
		for _, c in cards do
			placeCamera(c, spin)
		end
	end)
end

return ShopController
