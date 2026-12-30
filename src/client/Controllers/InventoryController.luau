-- Окно «Инвентарь» (D46, Stud-UI D20, вид — D50): все предметы игрока компактными карточками — 3D-превью (копия
-- модели из ReplicatedStorage.ItemPreviews) на мягком фоне цвета редкости, редкость, название, доход в секунду,
-- «Zone N» цветом зоны, где пойман (D121), статус («В музее · место N» или «В инвентаре»), повторы одного вида той же
-- редкости из той же зоны в инвентаре — стопка «×N» (у выставленных — без бейджа, D104 п.12). Карточка — тёмная
-- подложка со скруглением и тонкой рамкой цвета редкости (D50: вместо толстой чёрной рамки Stud-UI).
-- Кнопка «Выставить» открывает выбор постамента (свободный — «Поставить», занятый — «Заменить»), «Снять» возвращает
-- экспонат в инвентарь. У выставленного (D104, подсказок хозяину на постаменте больше нет) ещё «Переставить» — выбор
-- постамента (свободный — «Сюда», занятый — «Поменять») — и «Повернуть» (можно в любую фазу, D46). Сортировка по
-- доходу и редкости, фильтр по месту поимки — «Zones 1–4», «Zones 5–8»… (строка «чипов»), поиск по названию,
-- счётчики предметов, постаментов и дохода. Подсказка постамента «Выставить из инвентаря» открывает окно сразу для
-- этого постамента (OpenForSlot). Легендарный новый вид стоит только на крыше (D112, Shared/RoofSlots): выбор — из
-- 4 мест крыши, «Повернуть» нет, в счётчик постаментов не входит, к постаменту его окно не предлагает.
-- Адаптивно: размер окна — по экрану (ниже кнопок Roblox), на телефоне масштаб не меньше PhoneScale, кнопки на
-- касание не меньше MinTouch px (D32); число колонок сетки — по ширине окна, карточки растягиваются на всю строку.
-- В низком окне (телефон: высота меньше CompactBelow) карточки — строки: превью слева, текст, кнопка справа.
-- Окно собирается при первом открытии и пересобирается, если поменялся размер экрана. Пока идёт бросок (в пушке, в полёте
-- и до конца сцены поимки), оно не открывается и клавишей B (D127).
-- Только Studio: атрибут игрока DevOpenInventory открывает окно, DevPickInventory — выбор места, DevPlaceInventory — «Поставить» на это место.
-- Клиент только показывает и просит: InventoryAction проверяет сервер; в подготовку, Судную ночь и 10 с доставки
-- кнопки неактивны и окно объясняет почему (Shared/GameTime.ExhibitLock — то же правило, что на сервере).
-- Продажа хранимого («Смысл игры», ч. 4) — в любую фазу: «Sell $N» на карточке и плашка «Sell worse ones» — всё, что
-- приносит меньше худшего на постаментах (Shared/Inventory.Worse; список для продажи сервер считает сам). Вопрос перед
-- продажей ценного, нужного музею (Shared/Inventory.Needed) и многих — UI/SellAsk. На шагах обучения 1–3 кнопок «Sell» нет
-- (GuideRules.Learning). После продажи и «Remove» карточки переезжают: «Sell» и «Remove» других карточек молчат
-- Sell.AfterList с (D125).
-- Закрытый в Ловибуме (D130) — всегда отдельной карточкой, вместо дохода — «2:41»: раз в секунду меняется только текст,
-- вылупился — список собирается заново один раз.
-- Раздел «Ловибумы» («чип» в строке сортировки): запас Турбо и Меги (LovibumsChanged; D121: уровней нет, Бум бесконечный).
-- Тексты со вставками — Loc (D105). Зависит от Loc, Shared/StudUI, Shared/GameTime, Shared/GuideRules, Shared/HatchRules, Shared/NumberFormat,
-- Shared/TextBreak, Shared/TextCase, Shared/CatchRules, Shared/Inventory, Shared/PenRules, Shared/ThrowRules, Remotes,
-- Config/Items, Config/Rarities, Config/GameConfig, Config/UITokens, UI/MenuHud, UI/SellAsk.

local ContextActionService = game:GetService("ContextActionService")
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
local GameTime = require(Shared:WaitForChild("GameTime"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local HatchRules = require(Shared:WaitForChild("HatchRules"))
local Inventory = require(Shared:WaitForChild("Inventory"))
local Items = require(Config:WaitForChild("Items"))
local MonsterSize = require(Shared:WaitForChild("MonsterSize"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local PenRules = require(Shared:WaitForChild("PenRules"))
local Rarities = require(Config:WaitForChild("Rarities"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local RoofSlots = require(Shared:WaitForChild("RoofSlots"))
local TextBreak = require(Shared:WaitForChild("TextBreak"))
local TextCase = require(Shared:WaitForChild("TextCase"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local MenuHud = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("MenuHud"))
local HudIcons = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudIcons"))
local SellAsk = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("SellAsk"))

local T = UITokens.Inventory
local player = Players.LocalPlayer

type Owned = {
	uid: string,
	itemId: string,
	rarity: string?, -- редкость особи (D100, сервер); пусто — редкость вида
	income: number?, -- доход особи в секунду (сервер, IncomeService.Of)
	zone: number?, -- зона трассы, где поймана (D121, сервер); пусто — родная зона вида
	hatchAt: number?, -- когда вылупится (D130, сервер); пусто — уже вылупился
	slot: number?,
	pending: boolean?,
}
type Card = {
	itemId: string,
	rarity: string?,
	income: number?,
	zone: number,
	uids: { string },
	hatchAt: number?,
	slot: number?,
	count: number,
	pending: boolean?,
	stack: string?, -- стопка в инвентаре: вид, редкость и зона
}
-- Раскладка под экран: размер окна (px опорного экрана), множитель масштаба окна, высота кнопок и карточки.
type Profile = {
	key: string,
	window: Vector2,
	boost: number,
	button: number,
	card: number, -- высота карточки (в компактном режиме — строки)
	chip: number, -- высота «чипов» сортировки и фильтра и поля поиска (на касании — как у кнопок, D32)
	chipText: number,
	touch: boolean,
	compact: boolean,
}

local InventoryController = {}

local owned: { Owned } = {}
local sortMode = "Income" -- "Income" | "Rarity"
local origin: number? = nil -- фильтр по месту поимки: четвёрка зон (1 — зоны 1–4), nil — все
local query = ""
local picking: Card? = nil -- выбран предмет — показан выбор постамента
local pickMode = "Display" -- выбор постамента для: "Display" (из инвентаря) | "Move" (D104: перестановка выставленного)
local forSlot: number? = nil -- окно открыто с постамента: выбрать предмет для него
local section = "Items" -- "Items" | "Lovibums" (запас Ловибумов)
local lovibums: { [string]: number } = {} -- { Turbo?, Mega? }

local gui: ScreenGui? = nil
local win: any
local menu: any = nil
local profile: Profile
local corps: Frame
local statsText: TextLabel
local sortBar: ScrollingFrame
local grid: ScrollingFrame
local gridWidth = 0 -- ширина сетки, px опорного экрана
local lockPill: Frame
local lockText: TextLabel
local actionButtons: { GuiButton } = {}
local timers: { { label: TextLabel, hatchAt: number } } = {} -- «2:41» на карточках закрытых (D130)
local lastLock: string? = nil

local function def(itemId: string): any
	return Items[itemId] or { displayName = itemId, rarity = "Common" }
end

-- Описание особи (D100): вид из каталога, редкость и доход — свои, от сервера (дохода нет — по тем же правилам, D122).
local function cardDef(x: { itemId: string, rarity: string?, income: number?, zone: number? }): any
	local d = def(x.itemId)
	local out = table.clone(d)
	out.rarity = x.rarity or d.rarity
	out.income = x.income or ThrowRules.ItemIncome(x.itemId, x.rarity, x.zone)
	return out
end

-- Зона, где поймана особь (D121); сервер её не прислал — родная зона вида.
local function caughtZone(item: Owned): number
	return item.zone or ThrowRules.NativeZone(item.itemId)
end

-- Цвет надписи «Zone N»; зоны нет на карте — как у второстепенного текста.
local function zoneColor(index: number): Color3
	local place = GameConfig.Zones[index]
	return if place then Color3.fromHex(place.color) else T.Muted
end

local function rarityGradient(rarity: string): ColorSequence
	return UITokens.ToColorSequence(UITokens.Rarity[rarity] or UITokens.Rarity.Common)
end

local function lockReason(): string?
	return GameTime.ExhibitLock(GameTime.Now())
end

local ANYTIME = { Sell = true, SellWorse = true, Rotate = true } -- продажу и поворот замок экспонатов не закрывает

local function send(action: string, uid: string?, slot: number?)
	if lockReason() and not ANYTIME[action] then
		return
	end
	Remotes.Get(Remotes.Names.InventoryAction):FireServer(action, uid, slot)
end

local zone: ScreenGui? = nil

-- Безопасная зона экрана (без выреза и скруглённых углов телефона): окно строится в ScreenGui Stud-UI с
-- DeviceSafeInsets, поэтому и размер — по ней, а не по всему экрану (у iPhone с вырезом окно иначе шире зоны).
local function safeArea(): Vector2
	if not zone then
		local probe = Instance.new("ScreenGui")
		probe.Name = "InventaireZone"
		probe.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets
		probe.ResetOnSpawn = false
		probe.Parent = player:WaitForChild("PlayerGui")
		zone = probe
	end
	local size = (zone :: ScreenGui).AbsoluteSize
	return if size.X > 0 and size.Y > 0 then size else workspace.CurrentCamera.ViewportSize
end

-- Раскладка под текущий экран (см. шапку).
-- В Studio (GameConfig.DevMode) экран можно подменить атрибутами игрока DevViewport (Vector2, px) и DevTouch —
-- проверка раскладки телефона без эмулятора: окно собирается тем же кодом в размере телефона.
local function measure(): Profile
	local fake = GameConfig.DevMode and player:GetAttribute("DevViewport")
	local viewport = if typeof(fake) == "Vector2" then fake else safeArea()
	local screen = math.clamp(
		math.min(viewport.X / Motion.REFERENCE.X, viewport.Y / Motion.REFERENCE.Y),
		Motion.MIN_SCALE,
		Motion.MAX_SCALE
	)
	local touch = if typeof(fake) == "Vector2"
		then player:GetAttribute("DevTouch") == true
		else UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	local scale = if touch then math.max(screen, T.PhoneScale) else screen
	local inset = GuiService:GetGuiInset().Y
	local w = math.clamp(math.floor((viewport.X - 2 * T.Margin) / scale), T.MinWindow.X, T.Window.X)
	local h = math.clamp(math.floor((viewport.Y - inset - 2 * T.Margin) / scale), T.MinWindow.Y, T.Window.Y)
	local button = if touch then math.max(T.ButtonHeight, math.ceil(T.MinTouch / scale)) else T.ButtonHeight
	local compact = h < T.CompactBelow
	return {
		key = ("%dx%d:%d"):format(w, h, button),
		window = Vector2.new(w, h),
		boost = scale / Motion.ScreenScale(), -- множитель к масштабу окна StudMotion (по настоящему экрану)
		button = button,
		card = if compact then math.max(T.Row.Height, button + 2 * T.CardPad) else T.CardBody + button,
		chip = if touch then math.max(T.Chip.Height, button) else T.Chip.Height,
		chipText = if touch then T.Chip.TouchText else T.Chip.Text,
		touch = touch,
		compact = compact,
	}
end

-- Карточки: выставленные — по одной (у каждого своя кнопка «Снять»), в инвентаре — стопкой по виду, редкости и зоне.
-- «×N» — сколько особей в самой карточке (D104 п.12): у выставленной и передаваемой — одна, бейджа нет.
local function buildCards(): { Card }
	local cards: { Card } = {}
	local now = workspace:GetServerTimeNow()
	local stacks: { [string]: Card } = {}
	for _, item in owned do
		if item.slot then
			table.insert(cards, {
				itemId = item.itemId,
				rarity = item.rarity,
				income = item.income,
				zone = caughtZone(item),
				uids = { item.uid },
				hatchAt = item.hatchAt,
				slot = item.slot,
				count = 1,
			})
		elseif item.pending or HatchRules.Closed(item.hatchAt, now) then
			-- украденное ещё передаётся по журналу (D46) — отдельная карточка без кнопки; закрытый в Ловибуме (D130) — отдельная,
			-- со своим временем
			table.insert(cards, {
				itemId = item.itemId,
				rarity = item.rarity,
				income = item.income,
				zone = caughtZone(item),
				uids = { item.uid },
				hatchAt = item.hatchAt,
				count = 1,
				pending = item.pending,
			})
		else
			-- D100, D122: стопка — тот же вид той же редкости из той же зоны (доход одинаковый)
			local caught = caughtZone(item)
			local key = ("%s|%s|%d"):format(item.itemId, item.rarity or "", caught)
			local stack = stacks[key]
			if not stack then
				stack = {
					itemId = item.itemId,
					rarity = item.rarity,
					income = item.income,
					zone = caught,
					uids = {},
					count = 0,
					stack = key,
				}
				stacks[key] = stack
				table.insert(cards, stack)
			end
			table.insert(stack.uids, item.uid)
			stack.count += 1
		end
	end
	local q = TextCase.Lower(query, true) -- кириллица: string.lower её не меняет
	local out = {}
	for _, card in cards do
		local d = cardDef(card)
		-- поиск — по имени на языке игрока (D105)
		local fits = (origin == nil or ThrowRules.Biome(card.zone) == origin)
			and (q == "" or string.find(TextCase.Lower(Loc.Tr(d.displayName), true), q, 1, true) ~= nil)
			-- к постаменту — только то, что на него встаёт (Легендарный новый вид — на крышу, D112)
			and (forSlot == nil or (card.slot == nil and RoofSlots.Allowed(card.itemId, card.rarity, forSlot)))
		if fits then
			table.insert(out, card)
		end
	end
	table.sort(out, function(a, b)
		local da, db = cardDef(a), cardDef(b)
		local ia, ib = da.income or 0, db.income or 0
		local ra, rb = Rarities.Rank(da.rarity), Rarities.Rank(db.rarity)
		if sortMode == "Rarity" and ra ~= rb then
			return ra > rb
		end
		if ia ~= ib then
			return ia > ib
		end
		if ra ~= rb then
			return ra > rb
		end
		if (a.slot ~= nil) ~= (b.slot ~= nil) then
			return a.slot ~= nil
		end
		if da.displayName ~= db.displayName then
			return da.displayName < db.displayName
		end
		return (a.slot or 0) < (b.slot or 0)
	end)
	return out
end

-- 3D-превью: копия модели из ItemPreviews во ViewportFrame; пока её нет — круг цвета редкости с буквой.
local function preview(parent: GuiObject, itemId: string, rarity: string?, z: number)
	local folder = ReplicatedStorage:FindFirstChild("ItemPreviews")
	local source = folder and folder:FindFirstChild(MonsterSize.Preview(itemId, rarity))
	if source and source:IsA("Model") then
		local view = Instance.new("ViewportFrame")
		view.Name = "Apercu"
		view.BackgroundTransparency = 1
		view.Size = UDim2.fromScale(1, 1)
		view.Ambient = Color3.fromRGB(165, 165, 175)
		view.LightColor = Color3.new(1, 1, 1)
		view.LightDirection = Vector3.new(-0.6, -1, -0.8)
		view.ZIndex = z
		local model = source:Clone()
		model.Parent = view
		local cf, box = model:GetBoundingBox()
		local camera = Instance.new("Camera")
		camera.FieldOfView = 30
		local radius = box.Magnitude / 2
		local distance = radius / math.sin(math.rad(camera.FieldOfView / 2)) * 1.05
		local dir = CFrame.Angles(0, math.rad(T.Turn), 0) * Vector3.new(0, 0.35, -1).Unit -- лицо модели смотрит в −Z
		camera.CFrame = CFrame.lookAt(cf.Position + dir * distance, cf.Position)
		camera.Parent = view
		view.CurrentCamera = camera
		view.Parent = parent
		return
	end
	local d = def(itemId)
	local dot = Instance.new("Frame")
	dot.Name = "Pastille"
	dot.Size = UDim2.fromScale(0.55, 0.55)
	dot.SizeConstraint = Enum.SizeConstraint.RelativeYY
	dot.Position = UDim2.fromScale(0.5, 0.5)
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.BackgroundColor3 = Color3.new(1, 1, 1)
	dot.ZIndex = z
	UI.Corner(dot, 999)
	UI.Gradient(dot, rarityGradient(d.rarity), 90)
	UI.Stroke(dot, T.CardColor, 2)
	UI.Text(dot, utf8.char(utf8.codepoint(d.displayName, 1)), { TextSize = 34, ZIndex = z + 1 })
	dot.Parent = parent
end

-- Карточка D50: тёмная подложка со скруглением, тонкая рамка цвета accent (редкость) или нейтральная.
local function cardFrame(parent: Instance, order: number, accent: Color3?): Frame
	local card = Instance.new("Frame")
	card.Name = "Carte"
	card.BackgroundColor3 = T.CardColor
	card.BackgroundTransparency = T.CardTransparency
	card.BorderSizePixel = 0
	card.LayoutOrder = order
	card.ZIndex = 2
	UI.Corner(card, T.CardCorner)
	UI.Stroke(card, accent or T.CardNeutral, T.CardStroke, if accent then 0.1 else 0.4, nil, "Bord")
	card.Parent = parent
	return card
end

-- Кнопка карточки (cellWidth — ширина ячейки сетки, px опорного экрана): в карточке — внизу во всю ширину,
-- в строке (телефон) — справа посередине.
-- Место кнопки в карточке (D104): ряд row из rows (0 — нижний) и доля ширины области кнопок [from, to].
type Place = { row: number, rows: number, from: number, to: number }
local FULL: Place = { row = 0, rows = 1, from = 0, to = 1 }

-- always — кнопка работает и в подготовку, Судную ночь и доставку («Повернуть», D46): блокировка окна её не гасит.
local function actionButton(
	parent: Instance,
	cellWidth: number,
	text: string,
	theme: string,
	onClick: () -> (),
	place: Place?,
	always: boolean?
): GuiButton
	local at = place or FULL
	local span = if profile.compact then T.Row.Button else cellWidth - 2 * T.CardPad
	local left = span * at.from + (if at.from > 0 then T.ActionGap / 2 else 0)
	local right = span * at.to - (if at.to < 1 then T.ActionGap / 2 else 0)
	local x0 = if profile.compact then cellWidth - T.CardPad - span else T.CardPad
	local step = profile.button + T.ActionGap
	local button = UI.Button(parent, {
		Name = "Action",
		Theme = theme,
		Size = Vector2.new(right - left, profile.button),
		Position = if profile.compact
			then UDim2.new(0, x0 + (left + right) / 2, 0.5, ((at.rows - 1) / 2 - at.row) * step)
			else UDim2.new(0, x0 + (left + right) / 2, 1, -(profile.button / 2 + T.CardPad + at.row * step)),
		Text = text,
		TextSize = T.ButtonText,
		ZIndex = 5,
	})
	Motion.BindButton(button, 1.04, nil, function()
		if not always and lockReason() then
			Motion.Shake(button)
			return
		end
		onClick()
	end)
	if not always then
		table.insert(actionButtons, button)
	end
	return button
end

local function clearGrid()
	table.clear(actionButtons)
	table.clear(timers)
	for _, child in grid:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
end

-- Рамка имени width × height (px опорного экрана) в px экрана: предел размера шрифта Roblox меряет после масштаба окна.
local function nameBox(width: number, height: number): TextBreak.Box
	local px = Motion.ScreenScale() * profile.boost
	return { width = width * px, height = height * px, max = T.NameText }
end

-- Наименьший размер имени — как у строки дохода, тоже в px экрана.
local function nameMin(): number
	return math.min(T.NameText, T.IncomeText * Motion.ScreenScale() * profile.boost)
end

-- Строка текста карточки: по умолчанию во всю ширину с отступами; opts.X и opts.W — свой столбец (строка-карточка).
local function line(parent: Instance, name: string, text: string, y: number, h: number, opts: { [string]: any })
	local x, w = opts.X, opts.W
	opts.X, opts.W = nil, nil
	local props = {
		Name = name,
		Size = if w then UDim2.fromOffset(w, h) else UDim2.new(1, -2 * T.CardPad, 0, h),
		Position = UDim2.fromOffset(x or T.CardPad, y),
		AnchorPoint = Vector2.zero,
		AlignX = opts.AlignX or Enum.TextXAlignment.Left,
		Stroke = UI.Colors.StrokeSlot,
		Thickness = opts.Thickness or 1.5,
		ZIndex = 6,
	}
	for k, v in opts do
		props[k] = v
	end
	return UI.Text(parent, text, props)
end

-- «Zone N» цветом зоны, где пойман (D121): в строке дохода, справа, тем же размером текста. opts — столбец (X и W).
local function zoneLine(parent: Instance, index: number, y: number, h: number, opts: { [string]: any })
	opts.Font = "Bold"
	opts.AlignX = Enum.TextXAlignment.Right
	opts.TextSize = T.IncomeText
	opts.Color = zoneColor(index)
	line(parent, "Origine", Loc.Text(Loc.Msg("Zone.Number", index)), y, h, opts)
end

-- Строка дохода карточки — «+X/sec»; у закрытого в Ловибуме — время до вылупления (D130). opts — столбец (X и W).
local function incomeLine(parent: Instance, card: Card, income: number, y: number, h: number, opts: { [string]: any })
	local now = workspace:GetServerTimeNow()
	opts.Font = "Gotham"
	opts.TextSize = T.IncomeText
	if card.hatchAt and HatchRules.Closed(card.hatchAt, now) then
		local label = line(parent, "Revenu", GameTime.Clock(card.hatchAt - now), y, h, opts)
		table.insert(timers, { label = label, hatchAt = card.hatchAt })
		return
	end
	opts.Gradient = UI.TextGradients.Money
	opts.Stroke = Color3.fromRGB(15, 51, 0)
	line(parent, "Revenu", Loc.Text(Loc.Msg("Income.PerSec", NumberFormat.Short(income))), y, h, opts)
end

local render: () -> ()

-- Превью на мягком фоне цвета редкости (положение и размер — px опорного экрана внутри карточки).
local function stageFor(
	frame: Frame,
	itemId: string,
	rarity: string?,
	rarityColor: Color3,
	position: UDim2,
	size: UDim2
)
	local stage = Instance.new("Frame")
	stage.Name = "Vitrine"
	stage.BackgroundColor3 = rarityColor
	stage.BorderSizePixel = 0
	stage.Size = size
	stage.Position = position
	stage.ZIndex = 3
	UI.Corner(stage, T.CardCorner - 2)
	local glow = Instance.new("UIGradient")
	glow.Rotation = 90
	glow.Transparency = NumberSequence.new(T.PreviewGlow, 0.97)
	glow.Parent = stage
	stage.Parent = frame
	preview(stage, itemId, rarity, 4)
end

-- Место стоит на тумбе у входа (D118: место 21 у музея ×3, пока нет замка экспонатов).
local function atPlinth(slot: number): boolean
	return RoofSlots.AtPlinth(slot, lockReason() ~= nil)
end

-- Статус предмета и его цвет.
local function statusOf(card: Card): (string, Color3)
	local status = if card.slot and atPlinth(card.slot)
		then Loc.Tr("At the entrance · spot 1")
		elseif card.slot and RoofSlots.Is(card.slot) then Loc.Text(
			Loc.Msg("Inventory.OnRoofSpot", RoofSlots.Index(card.slot))
		)
		elseif card.slot then Loc.Text(Loc.Msg("Inventory.InMuseumSpot", card.slot))
		elseif card.pending then Loc.Tr("Transferring…")
		else Loc.Tr("In inventory")
	return status, if card.slot then UI.Colors.Positive elseif card.pending then T.Muted else UI.Colors.TagGold
end

-- Чем музею нужен монстр, которого продают из рук или из инвентаря (Shared/Inventory.Needed); nil — не нужен.
function InventoryController.Needed(rarity: string?, income: number?): string?
	local slots = player:GetAttribute("MuseumSlots") or GameConfig.Museum.SlotsByLevel[1]
	return Inventory.Needed(rarity, income, owned :: any, slots, { first = RoofSlots.Slot(1), count = RoofSlots.Count })
end

local quietUntil = 0 -- os.clock: до этого «Sell» и «Remove» молчат — второй щелчок попал бы в другую карточку
local quietExcept: string? = nil -- кроме «Sell» той же стопки: её продают подряд

local function hush(stack: string?)
	quietUntil, quietExcept = os.clock() + GameConfig.Sell.AfterList, stack
end

local function quiet(stack: string?): boolean
	return os.clock() < quietUntil and (stack == nil or stack ~= quietExcept)
end

local function learning(): boolean
	return GuideRules.Learning(player:GetAttribute("GuideStep"))
end

-- Продать первую особь стопки.
local function sellOne(card: Card)
	local uid, d = card.uids[1], cardDef(card)
	SellAsk.Run({
		title = d.displayName,
		rarity = d.rarity,
		need = InventoryController.Needed(d.rarity, d.income),
		price = ThrowRules.SellPrice(card.income or 0),
		valid = function()
			for _, item in owned do
				if item.uid == uid then
					return menu.IsOpen and item.slot == nil
				end
			end
			return false
		end,
		onYes = function()
			send("Sell", uid)
			hush(card.stack)
		end,
	})
end

-- «Sell worse ones»: число и сумма — для вопроса; пришёл новый инвентарь — вопрос закрывается, числа уже не те.
local function sellWorse(worse: { Inventory.Row })
	local seen, total = owned, 0
	for _, item in worse do
		total += ThrowRules.SellPrice(item.income or 0)
	end
	SellAsk.Run({
		title = Loc.Msg("Inventory.WorseCount", #worse),
		note = "Each earns less than your worst exhibit",
		price = total,
		valid = function()
			return menu.IsOpen and owned == seen
		end,
		onYes = function()
			send("SellWorse")
			hush()
		end,
	})
end

-- Есть ли у карточки второй ряд кнопок: выставленный (D104) и хранимый — «Sell $N».
local function twoRows(card: Card): boolean
	return card.slot ~= nil or not (card.pending or forSlot or learning())
end

-- Кнопки предмета: выставленный — «Переставить», «Повернуть» (не на крыше, D112; гуляющему в загоне незачем, D123),
-- «Снять» (D104); «На место N» (окно открыто с постамента); «Выставить» и «Sell $N».
local function cardAction(frame: Frame, card: Card, cellWidth: number)
	if card.pending then
		return
	elseif card.slot then
		local uid = card.uids[1]
		actionButton(frame, cellWidth, "Move", "blue", function()
			picking = card
			pickMode = "Move"
			render()
		end, { row = 1, rows = 2, from = 0, to = 1 })
		local noTurn = RoofSlots.Is(card.slot) or PenRules.Walks(card.slot, card.itemId, card.rarity)
		-- «Повернуть» и «Снять» делят ряд по длине слов на языке игрока: у обоих буквы одного размера
		local turn, remove = utf8.len(Loc.Tr("Rotate")) or 1, utf8.len(Loc.Tr("Remove")) or 1
		local share = if noTurn then 0 else turn / (turn + remove)
		if not noTurn then
			actionButton(frame, cellWidth, "Rotate", "blue", function()
				send("Rotate", uid)
			end, { row = 0, rows = 2, from = 0, to = share }, true)
		end
		-- «Снять» — спокойная серая (красный в Stud-UI — уничтожить), «Выставить» — главная зелёная
		actionButton(frame, cellWidth, "Remove", "gray", function()
			if not quiet() then
				send("Remove", uid)
				hush()
			end
		end, { row = 0, rows = 2, from = share, to = 1 })
	elseif forSlot then
		actionButton(frame, cellWidth, Loc.Text(Loc.Msg("Inventory.ToSpot", forSlot)), "green", function()
			local slot = forSlot :: number
			send("Display", card.uids[1], slot)
			menu.Close()
		end)
	else
		actionButton(frame, cellWidth, "Display", "green", function()
			picking = card
			pickMode = "Display"
			render()
		end, if twoRows(card) then { row = 1, rows = 2, from = 0, to = 1 } else FULL)
		if not twoRows(card) then
			return
		end
		local price = NumberFormat.Short(ThrowRules.SellPrice(card.income or 0))
		actionButton(frame, cellWidth, Loc.Text(Loc.Msg("Inventory.Sell", price)), UITokens.SellAsk.Theme, function()
			if not quiet(card.stack) then
				sellOne(card)
			end
		end, { row = 0, rows = 2, from = 0, to = 1 }, true)
	end
end

-- Карточка-строка (телефон): превью слева; редкость и «×N», название, доход и зона, статус; кнопки справа.
-- extra — добавка к высоте строки (twoRows): содержимое слева — по центру.
local function itemRow(card: Card, order: number, cellWidth: number, extra: number)
	local d = cardDef(card)
	local rarityColor = UITokens.RarityColor(d.rarity)
	local frame = cardFrame(grid, order, rarityColor)
	local pad = T.CardPad
	local side = profile.card - 2 * pad
	local top = pad + extra / 2
	stageFor(frame, card.itemId, card.rarity, rarityColor, UDim2.fromOffset(pad, top), UDim2.fromOffset(side, side))
	local x = pad + side + 10
	local w = cellWidth - x - T.Row.Button - 2 * pad
	-- имя на языке игрока; длинное — на 2 строки (по пробелу или после дефиса) не мельче строки дохода (D105 П5)
	local twoLines = 2 * T.IncomeText + 2
	local shown = TextBreak.Name(Loc.Tr(d.displayName), nameBox(w, twoLines))
	local nameH = if string.find(shown, "\n", 1, true) then twoLines else 24
	local gap = math.max(0, (side - 16 - nameH - 18 - 16) / 3)
	local y = top
	line(frame, "Rarete", Rarities.Names[d.rarity] or d.rarity, y, 16, {
		X = x,
		W = w,
		TextSize = T.InfoText,
		Gradient = rarityGradient(d.rarity),
	})
	if card.count > 1 then
		line(frame, "Quantite", "×" .. card.count, y, 16, {
			X = x,
			W = w,
			AlignX = Enum.TextXAlignment.Right,
			TextSize = T.InfoText + 1,
			Color = UI.Colors.TagGold,
		})
	end
	y += 16 + gap
	local name = line(frame, "Nom", shown, y, nameH, {
		X = x,
		W = w,
		Max = T.NameText,
		Min = nameMin(),
		Thickness = 2,
	})
	name.TextWrapped = true -- без него TextScaled показывает только первую строку
	name.AutoLocalize = false -- уже на языке игрока
	y += nameH + gap
	incomeLine(frame, card, d.income or 0, y, 18, { X = x, W = w })
	zoneLine(frame, card.zone, y, 18, { X = x, W = w })
	y += 18 + gap
	local status, color = statusOf(card)
	line(frame, "Statut", status, y, 16, {
		X = x,
		W = w,
		Font = "Bold",
		Max = T.InfoText,
		Min = T.MinText,
		Color = color,
	})
	cardAction(frame, card, cellWidth)
end

-- extra — добавка к высоте карточки (twoRows); у карточек с одним рядом кнопок на неё больше превью.
local function itemCard(card: Card, order: number, cellWidth: number, extra: number)
	if profile.compact then
		itemRow(card, order, cellWidth, extra)
		return
	end
	local grow = if twoRows(card) then 0 else extra
	local d = cardDef(card)
	local rarityColor = UITokens.RarityColor(d.rarity)
	local frame = cardFrame(grid, order, rarityColor)
	local pad = T.CardPad
	line(frame, "Rarete", Rarities.Names[d.rarity] or d.rarity, pad, 18, {
		TextSize = T.InfoText,
		Gradient = rarityGradient(d.rarity),
	})
	if card.count > 1 then
		line(frame, "Quantite", "×" .. card.count, pad, 18, {
			AlignX = Enum.TextXAlignment.Right,
			TextSize = T.InfoText + 1,
			Color = UI.Colors.TagGold,
		})
	end
	stageFor(
		frame,
		card.itemId,
		card.rarity,
		rarityColor,
		UDim2.fromOffset(pad, pad + 22),
		UDim2.new(1, -2 * pad, 0, T.Preview + grow)
	)
	local y = pad + 22 + T.Preview + grow + 6
	-- имя на языке игрока: длинное — на 2 строки по пробелу или после дефиса, шрифт как у коротких и не мельче строки
	-- дохода (D105 П5, дизайнер)
	local shown = TextBreak.Name(Loc.Tr(d.displayName), nameBox(cellWidth - 2 * pad, 42))
	local name = line(frame, "Nom", shown, y, 42, {
		AlignX = Enum.TextXAlignment.Center,
		Max = T.NameText,
		Min = nameMin(),
		Thickness = 2,
	})
	name.TextWrapped = true
	name.AutoLocalize = false -- уже на языке игрока
	y += 44
	incomeLine(frame, card, d.income or 0, y, 20, {})
	zoneLine(frame, card.zone, y, 20, {})
	y += 22
	local status, color = statusOf(card)
	line(frame, "Statut", status, y, 18, {
		Font = "Bold",
		AlignX = Enum.TextXAlignment.Center,
		Max = T.InfoText,
		Min = T.MinText,
		Color = color,
	})
	cardAction(frame, card, cellWidth)
end

-- «Поставить» (или «Сюда») у свободного постамента. В обучении окно закрывается: дальше камера показывает монстра в зале
-- (World/MonsterShow).
local function place(card: Card, slot: number, moving: boolean)
	send(if moving then "Move" else "Display", card.uids[1], slot)
	picking = nil
	render()
	if not moving and player:GetAttribute("GuideStep") == GuideRules.Events.Displayed then
		menu.Close()
	end
end

-- Выбор постамента для picking: свободный — «Поставить», занятый — «Заменить» (атомарно на сервере). Перестановка
-- (D104, pickMode "Move"): свободный — «Сюда», занятый — «Поменять», свой — «Сейчас здесь» без кнопки.
local function pedestalCard(slot: number, order: number, cellWidth: number)
	local occupant: Owned? = nil
	for _, item in owned do
		if item.slot == slot then
			occupant = item
		end
	end
	local frame = cardFrame(grid, order, if occupant then nil else UI.Colors.Positive)
	local pad = T.CardPad
	-- строка (телефон): текст слева от кнопки; карточка — по центру над кнопкой
	local column = if profile.compact
		then { X = pad + 6, W = cellWidth - T.Row.Button - 3 * pad - 6, AlignX = Enum.TextXAlignment.Left }
		else { AlignX = Enum.TextXAlignment.Center }
	local function col(opts: { [string]: any }): { [string]: any }
		for k, v in column do
			opts[k] = v
		end
		return opts
	end
	line(
		frame,
		"Numero",
		if atPlinth(slot)
			then Loc.Tr("Entrance spot 1")
			elseif RoofSlots.Is(slot) then Loc.Text(Loc.Msg("Inventory.RoofSpot", RoofSlots.Index(slot)))
			else Loc.Text(Loc.Msg("Inventory.Spot", slot)),
		pad,
		28,
		col({ TextSize = T.NameText, Thickness = 2 })
	)
	local card = picking :: Card
	local moving = pickMode == "Move"
	if moving and card.slot == slot then
		line(
			frame,
			"Ici",
			"Here now",
			pad + 36,
			22,
			col({
				Font = "Bold",
				TextSize = T.InfoText + 2,
				Color = T.Muted,
			})
		)
	elseif occupant then
		local d = cardDef(occupant)
		local text =
			Loc.Text(Loc.Msg("Inventory.NameIncome", Loc.Name(d.displayName), NumberFormat.Short(d.income or 0)))
		line(
			frame,
			"Occupant",
			text,
			pad + 32,
			40,
			col({
				Font = "Bold",
				Max = T.InfoText,
				Min = T.MinText,
				Color = T.Muted,
			})
		).TextWrapped =
			true
		actionButton(frame, cellWidth, if moving then "Swap" else "Replace", "orange", function()
			send(if moving then "Move" else "Replace", card.uids[1], slot)
			picking = nil
			render()
		end)
	else
		line(
			frame,
			"Libre",
			"Empty",
			pad + 36,
			22,
			col({
				Font = "Bold",
				TextSize = T.InfoText + 2,
				Color = UI.Colors.Positive,
			})
		)
		actionButton(frame, cellWidth, if moving then "Here" else "Place", "green", function()
			place(card, slot, moving)
		end)
	end
end

local function updateLock()
	local reason = lockReason()
	lastLock = reason
	lockPill.Visible = reason ~= nil
	lockText.Text = reason or ""
	for _, button in actionButtons do
		if button.Parent then
			UI.SetDisabled(button, reason ~= nil)
		end
	end
end

local function updateStats()
	local slots = player:GetAttribute("MuseumSlots") or GameConfig.Museum.SlotsByLevel[1]
	local displayed = 0
	for _, item in owned do
		if item.slot and not RoofSlots.Is(item.slot) then
			displayed += 1
		end
	end
	-- в компактной шапке места мало: короткие подписи
	Loc.Set(
		statsText,
		Loc.Msg(
			if profile.compact then "Inventory.StatsCompact" else "Inventory.Stats",
			UI.Colors.HighlightHex,
			#owned,
			UI.Colors.HighlightHex,
			displayed,
			slots,
			NumberFormat.Short(player:GetAttribute("Income") or 0)
		)
	)
end

-- «Чип» сортировки и фильтра (D50): плоская плашка в стиле референса владельца, выбранная — голубая.
local function chip(text: string, active: boolean, order: number, onClick: () -> ())
	local c = T.Chip
	local button = Instance.new("TextButton")
	button.Name = "Filtre"
	button.AutoButtonColor = false
	button.AutomaticSize = Enum.AutomaticSize.X
	button.Size = UDim2.fromOffset(0, profile.chip)
	button.BackgroundColor3 = if active then c.Active else c.Idle
	button.BackgroundTransparency = if active then 0 else c.IdleTransparency
	button.BorderSizePixel = 0
	button.FontFace = UI.Fonts.Heavy
	button.TextSize = profile.chipText
	button.TextColor3 = Color3.new(1, 1, 1)
	button.Text = text
	button.LayoutOrder = order
	button.ZIndex = 4
	UI.Corner(button, c.Corner)
	if active then
		UI.Stroke(button, c.ActiveStroke, 2, 0, nil, "Bord")
	end
	UI.Stroke(button, UI.Flat.Stroke, 2, 0, Enum.ApplyStrokeMode.Contextual, "Contour")
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, c.Pad)
	padding.PaddingRight = UDim.new(0, c.Pad)
	padding.Parent = button
	Motion.BindButton(button, 1.05, nil, onClick)
	button.Parent = sortBar
	return button
end

-- Сортировка и фильтр по месту поимки (D121) — четвёрками зон карты, только те, откуда у игрока есть монстры.
local function buildBar()
	for _, child in sortBar:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	if picking then
		chip("← Back", false, 1, function()
			picking = nil
			render()
		end)
		local question = UI.Text(
			sortBar,
			Loc.Text(
				Loc.Msg(
					if pickMode == "Move" then "Inventory.MoveWhere" else "Inventory.PlaceWhere",
					Loc.Name(def((picking :: Card).itemId).displayName)
				)
			),
			{
				Name = "Question",
				Size = UDim2.fromOffset(700, profile.chip),
				AlignX = Enum.TextXAlignment.Left,
				Max = T.NameText,
				ZIndex = 4,
			}
		)
		question.LayoutOrder = 2
		return
	end
	-- раздел «Ловибумы» — первый «чип»; в нём сортировки и фильтры не нужны
	chip("Catchabooms", section == "Lovibums", 0, function()
		section = if section == "Lovibums" then "Items" else "Lovibums"
		render()
	end)
	if section == "Lovibums" then
		return
	end
	local slots = player:GetAttribute("MuseumSlots") or GameConfig.Museum.SlotsByLevel[1]
	local worse = if forSlot or learning() then {} else Inventory.Worse(owned :: any, slots, GameConfig.Sell.Keep)
	if #worse > 0 then
		local button = chip("Sell worse ones", false, -1, function()
			if not quiet() then
				sellWorse(worse)
			end
		end)
		button.BackgroundColor3, button.BackgroundTransparency = T.Chip.Sell, 0
	end
	chip("By income", sortMode == "Income", 1, function()
		sortMode = "Income"
		render()
	end)
	chip("By rarity", sortMode == "Rarity", 2, function()
		sortMode = "Rarity"
		render()
	end)
	local present: { [number]: boolean } = {}
	for _, item in owned do
		present[ThrowRules.Biome(caughtZone(item))] = true
	end
	local divider = Instance.new("Frame")
	divider.Name = "Separateur"
	divider.BackgroundColor3 = T.Chip.IdleStroke
	divider.BorderSizePixel = 0
	divider.Size = UDim2.fromOffset(2, profile.chip - 10)
	divider.LayoutOrder = 3
	divider.Parent = sortBar
	chip("All", origin == nil, 4, function()
		origin = nil
		render()
	end)
	local per, count = GameConfig.StagesPerBiome, #GameConfig.Zones
	for group = 1, math.ceil(count / per) do
		if present[group] then
			local zones = Loc.Msg("Inventory.Zones", (group - 1) * per + 1, math.min(group * per, count))
			chip(Loc.Text(zones), origin == group, 4 + group, function()
				origin = if origin == group then nil else group
				render()
			end)
		end
	end
end

-- Сетка: столько колонок, сколько помещается карточек не уже Card.X; карточки растягиваются на всю строку.
-- Возвращает ширину ячейки.
local function fitGrid(cellHeight: number, minWidth: number): number
	local layout = grid:FindFirstChildOfClass("UIGridLayout") :: UIGridLayout
	local usable = gridWidth - 2 * T.GridPad - 8 -- полоса прокрутки
	-- строки (телефон) на узком экране — одной колонкой, карточки — не меньше двух колонок
	local columns = math.max(if profile.compact then 1 else 2, math.floor((usable + T.Gap) / (minWidth + T.Gap)))
	local width = math.floor((usable - T.Gap * (columns - 1)) / columns)
	layout.CellSize = UDim2.fromOffset(width, cellHeight)
	return width
end

-- Раздел «Ловибумы» (D121): карточка на продаваемый вид — имя и запас (Бум бесконечный, его здесь нет); пусто —
-- подсказка про «Магазин».
local function lovibumGrid()
	local catch = GameConfig.Catch
	local kinds, total = {}, 0
	for _, kind in catch.Kinds do
		if not CatchRules.IsFree(kind) and CatchRules.Shown(lovibums, kind) then
			table.insert(kinds, kind)
			total += CatchRules.Stock(lovibums, kind)
		end
	end
	if total > 0 then
		fitGrid(T.LovibumRow, T.LovibumMin)
		for order, kind in kinds do
			local n = CatchRules.Stock(lovibums, kind)
			local frame = cardFrame(grid, order, nil)
			local height = T.LovibumRow - 2 * T.CardPad
			line(frame, "Espece", catch.Names[kind], T.CardPad, height, { TextSize = T.NameText })
			line(frame, "Stock", "×" .. n, T.CardPad, height, {
				AlignX = Enum.TextXAlignment.Right,
				TextSize = T.NameText,
				Color = if n > 0 then UI.Colors.TagGold else T.Muted,
			})
		end
	else
		local layout = grid:FindFirstChildOfClass("UIGridLayout") :: UIGridLayout
		layout.CellSize = UDim2.fromOffset(gridWidth - 2 * T.GridPad - 8, 90)
		UI.Text(
			grid,
			if player:GetAttribute("Tutorial")
				then "Catchabooms are sold in the Shop — it opens after the tutorial"
				else "No Turbo or Mega yet — buy some in the Shop",
			{
				Name = "Vide",
				Font = "Bold",
				Size = UDim2.fromOffset(gridWidth - 80, 60),
				Max = 24,
				Color = T.Muted,
				ZIndex = 4,
			}
		).LayoutOrder =
			1
	end
end

render = function()
	if not win then
		return
	end
	if forSlot then
		-- в компактной шапке справа счётчики: коротко (кнопки карточек и так «На место N»)
		local spot = Loc.Msg("Inventory.Spot", forSlot)
		Loc.Set(win.Titre, if profile.compact then spot else Loc.Msg("Inventory.WhatGoesHere", spot))
	else
		Loc.Set(win.Titre, "Inventory")
	end
	buildBar()
	clearGrid()
	if section == "Lovibums" and not picking then
		lovibumGrid()
	elseif picking then
		local height = if profile.compact then profile.card else T.Pedestal.Y + profile.button
		local width = fitGrid(height, if profile.compact then T.Row.MinWidth else T.Pedestal.X)
		local slots = player:GetAttribute("MuseumSlots") or GameConfig.Museum.SlotsByLevel[1]
		local card = picking :: Card
		if RoofSlots.Allowed(card.itemId, card.rarity, RoofSlots.Slot(1)) then
			for index = 1, RoofSlots.Count do
				pedestalCard(RoofSlots.Slot(index), index, width)
			end
		else
			for slot = 1, slots do
				pedestalCard(slot, slot, width)
			end
		end
	else
		local cards = buildCards()
		-- у кого-то два ряда кнопок — место под второй ряд у всех карточек (сетка одной высоты)
		local extra = 0
		for _, card in cards do
			if twoRows(card) then
				extra = profile.button + T.ActionGap
			end
		end
		local height = profile.card
		if extra > 0 then
			height = if profile.compact
				then math.max(profile.card, 2 * profile.button + T.ActionGap + 2 * T.CardPad)
				else profile.card + extra
		end
		local width = fitGrid(height, if profile.compact then T.Row.MinWidth else T.Card.X)
		for order, card in cards do
			itemCard(card, order, width, height - profile.card)
		end
		if #cards == 0 then
			local layout = grid:FindFirstChildOfClass("UIGridLayout") :: UIGridLayout
			layout.CellSize = UDim2.fromOffset(gridWidth - 2 * T.GridPad - 8, 90) -- пустое состояние — во всю ширину
			UI.Text(
				grid,
				if #owned == 0 then "Empty for now — catch a monster with the cannon!" else "Nothing found",
				{
					Name = "Vide",
					Font = "Bold",
					Size = UDim2.fromOffset(gridWidth - 80, 60),
					Max = 24,
					Color = T.Muted,
					ZIndex = 4,
				}
			).LayoutOrder =
				1
		end
	end
	updateStats()
	updateLock()
end

local function build()
	profile = measure()
	local old = gui
	if old then
		if menu and menu.Destroy then
			menu.Destroy() -- подписки прежнего окна на экран, клавиши и персонажа (иначе копятся при пересборке)
		end
		old:Destroy()
	end
	local screen = UI.ScreenGui("Inventaire", 12)
	screen.Enabled = false
	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen
	local inset = GuiService:GetGuiInset().Y
	win = UI.Window(screen, {
		Size = profile.window,
		Title = "Inventory",
		Header = T.Header,
		Icon = HudIcons.Get("Inventory"), -- HUD v3: та же иконка, что у кнопки меню (как у магазина и музея)
		TitleWidth = math.min(640, profile.window.X - 200),
		Position = UDim2.new(0.5, 0, 0.5, inset / 2), -- ниже кнопок Roblox
	})
	corps = win.Corps
	local W = win.Width - 5
	-- телефон (низкое окно): счётчики — в шапке справа от названия, поиск — в одной строке с «чипами»;
	-- иначе счётчики и поиск — первая строка, «чипы» — вторая
	local compact = profile.compact
	local bar = if compact then 0 else math.max(T.BarHeight, profile.chip + 6)
	local searchWidth = if compact then T.Row.Search else T.SearchWidth
	local chipsY = 12 + (if compact then 0 else bar + 6)

	statsText = UI.Text(if compact then win.Entete else corps, "", {
		Name = "Compteurs",
		Size = if compact
			then UDim2.fromOffset(W - T.Row.TitleSpace - T.Row.CloseSpace, T.StatsText + 8)
			else UDim2.fromOffset(W - T.SearchWidth - 48, bar),
		Position = if compact
			then UDim2.fromOffset(W - T.Row.CloseSpace, win.HeaderHeight / 2)
			else UDim2.fromOffset(18, 12 + bar / 2),
		AnchorPoint = if compact then Vector2.new(1, 0.5) else Vector2.new(0, 0.5),
		AlignX = if compact then Enum.TextXAlignment.Right else Enum.TextXAlignment.Left,
		Max = T.StatsText,
		Min = T.MinText,
		Rich = true,
		ZIndex = if compact then 11 else 4,
	})
	local searchHeight = if compact then profile.chip else bar - 6
	local searchFrame = UI.InsetBox(corps, {
		Name = "Recherche",
		Size = UDim2.fromOffset(searchWidth, searchHeight),
		Position = if compact
			then UDim2.new(1, -18, 0, chipsY + (profile.chip + 6) / 2)
			else UDim2.new(1, -18, 0, 12 + bar / 2),
		AnchorPoint = Vector2.new(1, 0.5),
		ZIndex = 4,
	})
	local searchBox = Instance.new("TextBox")
	searchBox.Name = "Saisie"
	searchBox.BackgroundTransparency = 1
	searchBox.Size = UDim2.new(1, -24, 1, 0)
	searchBox.Position = UDim2.fromOffset(12, 0)
	searchBox.FontFace = UI.Fonts.Bold
	searchBox.TextSize = T.SearchText
	searchBox.TextColor3 = Color3.new(1, 1, 1)
	searchBox.PlaceholderText = "Search by name"
	searchBox.PlaceholderColor3 = T.Muted
	searchBox.TextXAlignment = Enum.TextXAlignment.Left
	searchBox.ClearTextOnFocus = false
	searchBox.Text = query
	searchBox.ZIndex = 6
	searchBox.Parent = searchFrame
	local typed = 0
	searchBox:GetPropertyChangedSignal("Text"):Connect(function()
		typed += 1
		local mark = typed
		task.delay(T.SearchDelay, function()
			if mark == typed then -- перерисовать один раз после паузы в наборе
				query = searchBox.Text
				if not picking then
					render()
				end
			end
		end)
	end)

	sortBar = Instance.new("ScrollingFrame")
	sortBar.Name = "Tri"
	sortBar.BackgroundTransparency = 1
	sortBar.BorderSizePixel = 0
	sortBar.ScrollingDirection = Enum.ScrollingDirection.X
	sortBar.ScrollBarThickness = 3
	sortBar.ScrollBarImageColor3 = Color3.new(1, 1, 1)
	sortBar.AutomaticCanvasSize = Enum.AutomaticSize.X -- больше локаций, чем помещается, — полоса прокручивается
	sortBar.CanvasSize = UDim2.new()
	sortBar.Size = UDim2.fromOffset(W - 36 - (if compact then searchWidth + 12 else 0), profile.chip + 6)
	sortBar.Position = UDim2.fromOffset(18, chipsY)
	sortBar.ZIndex = 4
	sortBar.Parent = corps
	local chips = Instance.new("UIListLayout")
	chips.FillDirection = Enum.FillDirection.Horizontal
	chips.VerticalAlignment = Enum.VerticalAlignment.Center
	chips.SortOrder = Enum.SortOrder.LayoutOrder
	chips.Padding = UDim.new(0, T.Chip.Gap)
	chips.Parent = sortBar

	local top = chipsY + profile.chip + 6 + 10
	gridWidth = W - 8
	grid = UI.ScrollList(corps, {
		Name = "Grille",
		Size = UDim2.fromOffset(gridWidth, corps.Size.Y.Offset - top - 6),
		Position = UDim2.fromOffset(4, top),
		Grid = T.Card,
		GridGap = T.Gap,
		PadTop = 4,
		PadLeft = T.GridPad,
		PadBottom = 60,
		ZIndex = 3,
	})

	lockPill = UI.Pill(corps, "", {
		Name = "Verrou",
		Width = math.min(W - 120, 760),
		Height = 40,
		TextSize = 20,
		Position = UDim2.new(0.5, 0, 1, -30),
		ZIndex = 30,
	})
	lockText = lockPill:FindFirstChild("Texte") :: TextLabel
	lockText.TextColor3 = UI.Colors.Danger
	lockPill.Visible = false

	-- крестик «Fermer» привязывает сам Motion.Window (второй BindButton давал двойные твины и Close)
	menu = Motion.Window(screen, win.Fenetre, { Keep = { Toasts = true, Inventaire = true }, Size = profile.boost })
end

-- Идёт бросок: игрок в пушке, летит или сцена ещё держит меню спрятанным (InFlight гаснет при приземлении, а поимка идёт
-- дальше; метку слою ставит ThrowController).
local function throwing(): boolean
	local button = MenuHud.Get("Inventaire")
	local layer = button and button:FindFirstAncestorWhichIsA("LayerCollector")
	return player:GetAttribute("InCannon") == true
		or player:GetAttribute("InFlight") == true
		or (layer ~= nil and layer:GetAttribute("HiddenByThrow") == true)
end

local function open(slot: number?)
	if player:GetAttribute("PlacingDefense") then
		return -- идёт расстановка защиты: сначала поставить или отменить
	end
	if throwing() then
		return -- кнопки меню спрятаны, но клавиша B работает: окно легло бы на сцену и сбило угол камеры
	end
	if not menu or measure().key ~= profile.key then
		build() -- первое открытие или другой экран (поворот, окно ПК)
	end
	forSlot = slot
	picking = nil
	if slot then
		section = "Items" -- с постамента — выбор предмета
	end
	render()
	menu.Open()
end

local function isOpen(): boolean
	return menu ~= nil and menu.IsOpen
end

-- Время на карточках закрытых (D130): меняется только текст; кто-то вылупился — список заново, один раз. Карточки при этом
-- переезжают (вылупившийся — в свою стопку): «Sell» и «Remove» молчат, как после продажи.
local function tickTimers()
	local now = workspace:GetServerTimeNow()
	for _, timer in timers do
		if timer.hatchAt <= now then
			hush(nil)
			render()
			return
		end
		local text = GameTime.Clock(timer.hatchAt - now)
		if timer.label.Text ~= text then
			timer.label.Text = text
		end
	end
end

-- Доход экспоната на своём месте slot (подсказка «Replace» с рук).
function InventoryController.IncomeOnSlot(slot: number): number
	for _, item in owned do
		if item.slot == slot then
			return item.income or 0
		end
	end
	return 0
end

-- Открыть окно (из HUD или клавишей).
function InventoryController.Open()
	open(nil)
end

-- Окно для своего пустого постамента slot (подсказка «Выставить из инвентаря»).
function InventoryController.OpenForSlot(slot: number)
	open(slot)
end

local function toggle()
	if isOpen() then
		menu.Close()
	else
		InventoryController.Open()
	end
end

function InventoryController.Init()
	-- Кнопка «Инвентарь» в колонке меню HUD v2 (UI/MenuHud: справа, портфель, клавиша B на ПК).
	MenuHud.Add("Inventaire", "Inventory", "blue", 1, toggle, { icon = "Inventory", key = Enum.KeyCode.B })
	Remotes.Get(Remotes.Names.InventoryChanged).OnClientEvent:Connect(function(list: { Owned })
		owned = list
		if quiet() then
			quietUntil = os.clock() + GameConfig.Sell.AfterList -- карточки переезжают сейчас, а не при нажатии
		end
		if isOpen() then
			if picking then
				-- выбранного предмета уже нет там, откуда его выбрали (выставлен, заменён, снят или украден) — к списку
				local still = false
				for _, item in owned do
					if item.uid == (picking :: Card).uids[1] and (item.slot ~= nil) == (pickMode == "Move") then
						still = true
					end
				end
				if not still then
					picking = nil
				end
			end
			render()
		end
	end)
	if GameConfig.DevMode then
		-- только Studio: атрибут игрока DevOpenInventory (сервер, MCP) открывает окно — для кадров без нажатий
		player:GetAttributeChangedSignal("DevOpenInventory"):Connect(function()
			if player:GetAttribute("DevOpenInventory") and not isOpen() then
				open()
			end
		end)
		-- DevPickInventory — id вида: выбор места для его карточки («Выставить» или «Переставить»), пусто — к списку
		player:GetAttributeChangedSignal("DevPickInventory"):Connect(function()
			local want = player:GetAttribute("DevPickInventory")
			picking = nil
			for _, card in buildCards() do
				if card.itemId == want then
					picking = card
					pickMode = if card.slot then "Move" else "Display"
				end
			end
			if isOpen() then
				render()
			end
		end)
		-- DevPlaceInventory — место: нажать «Поставить» («Сюда») у этого постамента для выбранной карточки
		player:GetAttributeChangedSignal("DevPlaceInventory"):Connect(function()
			local slot = player:GetAttribute("DevPlaceInventory")
			if not picking or type(slot) ~= "number" then
				return
			end
			for _, item in owned do
				if item.slot == slot and pickMode ~= "Move" then -- занято: та же просьба, что у кнопки «Заменить»
					send("Replace", picking.uids[1], slot)
					picking = nil
					render()
					return
				end
			end
			place(picking, slot, pickMode == "Move")
		end)
	end
	Remotes.Get(Remotes.Names.LovibumsChanged).OnClientEvent:Connect(function(payload)
		if type(payload) == "table" and type(payload.lovibums) == "table" then
			lovibums = payload.lovibums
			if isOpen() and section == "Lovibums" then
				render()
			end
		end
	end)
	player:GetAttributeChangedSignal("GuideStep"):Connect(function()
		if isOpen() then
			render() -- шаг 4: кнопки «Sell» появляются и в открытом окне
		end
	end)
	player:GetAttributeChangedSignal("Income"):Connect(function()
		if isOpen() then
			updateStats()
		end
	end)
	ContextActionService:BindAction("InventaireToggle", function(_, inputState)
		if inputState == Enum.UserInputState.Begin then
			toggle()
		end
		return Enum.ContextActionResult.Pass
	end, false, T.HotKey)
	-- Пока окно открыто: время до вылупления на карточках (D130); раз в Refresh секунд — проверка фазы (кнопки и причина запрета).
	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		if not isOpen() then
			return
		end
		tickTimers()
		acc += dt
		if acc < T.Refresh then
			return
		end
		acc = 0
		if lockReason() ~= lastLock then
			if RoofSlots.AtPlinth(RoofSlots.Slot(1), false) then
				render() -- у места 21 другие слова: у входа или на крыше (D118); запрет render обновляет сам
			else
				updateLock()
			end
		end
	end)
	-- Превью появляются по мере того, как сервер создаёт копии (первый предмет в инвентаре): перерисовать окно.
	task.spawn(function()
		local folder = ReplicatedStorage:WaitForChild("ItemPreviews")
		folder.ChildAdded:Connect(function(child)
			if not isOpen() or picking then
				return
			end
			for _, item in owned do
				if MonsterSize.Preview(item.itemId, item.rarity) == child.Name then
					render() -- пришло превью своего предмета (чужие не перерисовывают окно)
					return
				end
			end
		end)
	end)
end

return InventoryController
