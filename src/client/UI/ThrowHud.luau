-- Интерфейс броска вдаль (D75) — строго по записи референса владельца (2026-11-28), размеры сняты с кадра 960 × 540
-- и пересчитываются по высоте экрана (UITokens.Throw, единица — пиксель кадра 540): шкала по центру экрана (капсула
-- зелёный верх → красный низ, пять делений, белый бегунок, справа — куда долетит без ветра «~178 m», под ней —
-- «Нажмите, чтобы бросить!», после нажатия — «Идеально!», и заряженный вид «Boom», «Turbo 2» (D125)), чёрные поля
-- кино, затемнение и вспышка; в полёте — светлая плашка:
-- бегущие метры, под ними ветер и удача, и тёмная полоса с названием зоны, над которой летим; с удара — строка итога
-- «Power 430 + Shot 45 − Wind 25 = 450 m» и «NEW RECORD!» (Sum), под ней — значок силы и «+580» (D131); на раскрытии — «1 из N» сверху, имя по буквам снизу;
-- на карточке — «Удача!» с лучами за числом, редкость этажа, имя, доход и метка «Новинка!». Шрифт — Montserrat Stud-UI
-- (D105: кириллица и другие языки). Нажатие в любом месте экрана — бросок. Панель у пушки — UI/ThrowPanel.
-- Только показ: что показывать, решает Controllers/ThrowController; появления считаются по времени в Update.
-- Тексты со вставками — Loc (D105). Зависит от Loc, CatchRules, HudMath, StudUI (лучи), Config/UITokens, UI/HudLayout.

local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CatchRules = require(Shared:WaitForChild("CatchRules"))
local HudMath = require(Shared:WaitForChild("HudMath"))
local Loc = require(Shared:WaitForChild("Loc"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local FightFx = require(Shared:WaitForChild("Config"):WaitForChild("BossFightFx"))
local HudIcons = require(script.Parent:WaitForChild("HudIcons"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))

local T = UITokens.Throw
local FONT = UI.Fonts.Heavy -- шрифт игры (Stud-UI); вид и слова — свои, от референса — только места и размеры
local WHITE = Color3.new(1, 1, 1)
local BLACK = Color3.new(0, 0, 0)

local ThrowHud = {}

ThrowHud.RaysImage = UI.Assets.Sunburst -- лучи (картинка Stud-UI): и за числом, и за существом в мире

local gui: ScreenGui
local overlay: Frame
local barTop: Frame
local barBottom: Frame
local tap: TextButton
local aim: Frame
local tube: Frame
local marker: Frame
local value: TextLabel
local caption: TextLabel
local kindLabel: TextLabel
local perfect: TextLabel
local flight: Frame
local plate: Frame
local metres: TextLabel
local windLabel: TextLabel
local luck: TextLabel
local band: Frame
local zoneLabel: TextLabel
local sumRow: Frame
local sumLabel: TextLabel
local recordLabel: TextLabel
local gainRow: Frame
local gainLabel: TextLabel
local reveal: Frame
local oneIn: TextLabel
local lucky: TextLabel
local rays: ImageLabel
local nameLabel: TextLabel
local card: Frame
local header: TextLabel
local kicker: TextLabel
local headerPill: any
local pillRow: Frame
local pills: { any } = {}
local banner: TextLabel
local cardName: TextLabel
local income: TextLabel
local coin: ImageLabel
local badge: Frame
local badgeLabel: TextLabel
local caught: TextLabel
local onTap: (() -> ())? = nil

local unit = 1 -- пикселей экрана в одном пикселе кадра 540
local strokes: { { stroke: UIStroke, px: number } } = {}
local layouts: { () -> () } = {}

type Pop = { scale: UIScale, from: number, started: number, dur: number }
local pops: { [UIScale]: Pop } = {}
local flash = { alpha = 0, decay = 0, color = T.Flash, at = -1, full = -math.huge, edge = 0, edgeDecay = 0 }
local speed: ImageLabel
local fade = 0
local fadeColor = T.Dip
local clock = 0
-- Отложенные появления карточки слоями (D79): { at = clock, fn }; убираются вместе с карточкой.
local later: { { at: number, fn: () -> () } } = {}
local bannerMoved = false -- надпись «SOMETHING ELSE…» стоит по-своему (бой D139)
local side = false -- подписи босса столбцом сбоку (BossSide, D138)
local shade: ImageLabel -- мягкая тёмная подложка под этим столбцом (D142 п. 19)
local details = true -- подписи карточки не спрятаны (CardDetails)

local function new(class: string, props: { [string]: any }, parent: Instance?): any
	local object = Instance.new(class)
	for key, v in props do
		(object :: any)[key] = v
	end
	object.Parent = parent
	return object
end

local function px(n: number): number
	return math.round(n * unit)
end

-- Место сверху: та же точка кадра 540, сдвинутая под полосу кнопок Roblox (topShift считает relayout).
local topShift = 0
local function fromTop(n: number): number
	return px(n) + topShift
end

-- Текст с чёрной обводкой; размер и место ставит layout (в пикселях кадра 540).
local function text(parent: Instance, name: string, size: number, color: Color3?): TextLabel
	local label = new("TextLabel", {
		Name = name,
		BackgroundTransparency = 1,
		FontFace = FONT,
		Text = "",
		TextColor3 = color or WHITE,
		AutomaticSize = Enum.AutomaticSize.XY,
		AnchorPoint = Vector2.new(0.5, 0.5),
		ZIndex = 10,
	}, parent)
	local stroke = new("UIStroke", { Color = BLACK, LineJoinMode = Enum.LineJoinMode.Round }, label)
	table.insert(strokes, { stroke = stroke, px = math.max(1.6, size * 0.085) })
	table.insert(layouts, function()
		label.TextSize = px(size)
	end)
	return label
end

-- Число со знаком: «+50», «−70», «0».
local function signed(n: number): string
	return if n > 0 then "+" .. n elseif n < 0 then "−" .. -n else "0"
end

-- Строка итога из слагаемых сервера (ThrowRules.Shot, целые метры): «Power 430 + Shot 45 − Wind 25 = 450 m»; у Турбо —
-- «+ Turbo 50»; сработал минимум (слагаемые не сходятся с итогом) — только «10 m». Платный вид без своих метров — в
-- начале: «Mega: Power 430 + …».
function ThrowHud.SumText(shot: any, kind: string): string
	local total = Loc.Text(Loc.Msg("Throw.Metres", shot.total))
	local named = not CatchRules.IsFree(kind) and shot.turbo == 0
	local head = if named then Loc.Tr(CatchRules.Config.Names[kind]) .. ": " else ""
	if shot.least then
		return head .. total
	end
	local out = head .. Loc.Text(Loc.Msg("Throw.SumPower", shot.power))
	local function add(key: string, n: number)
		out ..= (if n < 0 then " − " else " + ") .. Loc.Text(Loc.Msg(key, math.abs(n)))
	end
	add("Throw.SumShot", shot.press)
	if shot.turbo ~= 0 then
		if kind == "Omega" then -- D143: метры прибавил не Турбо
			out ..= " + " .. Loc.Text(Loc.Msg("Throw.SumOmega", shot.turbo))
		else
			add("Throw.SumTurbo", shot.turbo)
		end
	end
	add("Throw.SumWind", shot.wind)
	return out .. " = " .. total
end

export type Tone = { top: Color3, bottom: Color3, stroke: Color3 }

-- Надпись в цветах редкости: градиент сверху вниз и обводка тёмным тоном того же цвета (как лестница Stud-UI).
local function tone(label: TextLabel, colors: Tone?)
	local gradient = label:FindFirstChildOfClass("UIGradient")
	local stroke = label:FindFirstChildOfClass("UIStroke")
	if not colors then
		if gradient then
			gradient.Enabled = false
		end
		if stroke then
			stroke.Color = BLACK
		end
		return
	end
	local g: UIGradient = gradient or new("UIGradient", { Rotation = 90 }, label)
	g.Enabled = true
	g.Color = ColorSequence.new(colors.top, colors.bottom)
	label.TextColor3 = WHITE
	if stroke then
		stroke.Color = colors.stroke
	end
end

-- Плашка: скруглённая полоса с градиентом цвета редкости, тёмной обводкой и белым текстом с обводкой.
local function makePill(parent: Instance, size: number): any
	local frame = new("Frame", {
		Name = "Pill",
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundColor3 = WHITE,
		AnchorPoint = Vector2.new(0.5, 0.5),
		ZIndex = 11,
	}, parent)
	new("UICorner", { CornerRadius = UDim.new(1, 0) }, frame)
	local gradient = new("UIGradient", { Rotation = 90 }, frame)
	local stroke = new("UIStroke", { Color = BLACK, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }, frame)
	local pad = new("UIPadding", {}, frame)
	local label = new("TextLabel", {
		Name = "Text",
		BackgroundTransparency = 1,
		AutomaticSize = Enum.AutomaticSize.XY,
		FontFace = FONT,
		TextColor3 = WHITE,
		ZIndex = 12,
	}, frame)
	local labelStroke = new("UIStroke", { Color = BLACK, LineJoinMode = Enum.LineJoinMode.Round }, label)
	local K = T.Card
	table.insert(layouts, function()
		label.TextSize = math.max(K.PillMin, px(size))
		pad.PaddingLeft = UDim.new(0, px(K.PillPad.X))
		pad.PaddingRight = UDim.new(0, px(K.PillPad.X))
		pad.PaddingTop = UDim.new(0, px(K.PillPad.Y))
		pad.PaddingBottom = UDim.new(0, px(K.PillPad.Y))
		stroke.Thickness = math.max(1.5, px(2.5))
		labelStroke.Thickness = math.max(1.2, px(2))
	end)
	return { frame = frame, label = label, gradient = gradient, stroke = stroke, labelStroke = labelStroke }
end

-- Ряд надписей в одну строку, середина — в точке Position.
local function row(parent: Instance, name: string): (Frame, UIListLayout)
	local frame = new("Frame", {
		Name = name,
		BackgroundTransparency = 1,
		AutomaticSize = Enum.AutomaticSize.XY,
		AnchorPoint = Vector2.new(0.5, 0.5),
		ZIndex = 10,
	}, parent)
	local list = new("UIListLayout", {
		FillDirection = Enum.FillDirection.Horizontal,
		HorizontalAlignment = Enum.HorizontalAlignment.Center,
		VerticalAlignment = Enum.VerticalAlignment.Center,
		SortOrder = Enum.SortOrder.LayoutOrder,
	}, frame)
	return frame, list
end

local function setPill(pill: any, label: string?, colors: Tone?)
	pill.frame.Visible = label ~= nil and label ~= ""
	pill.label.Text = label or ""
	if colors then
		pill.gradient.Color = ColorSequence.new(colors.top, colors.bottom)
		pill.stroke.Color = colors.stroke
		pill.labelStroke.Color = colors.stroke
	end
end

local function scaleOf(object: GuiObject): UIScale
	return object:FindFirstChildOfClass("UIScale") or new("UIScale", {}, object)
end

local function pop(object: GuiObject, from: number?, dur: number?)
	local scale = scaleOf(object)
	pops[scale] = { scale = scale, from = from or 1.5, started = clock, dur = dur or 0.3 }
	scale.Scale = from or 1.5
end

local function backOut(t: number): number
	local x = math.clamp(t, 0, 1) - 1
	return 1 + x * x * (2.7 * x + 1.7)
end

local function relayout()
	local camera = workspace.CurrentCamera
	local height = if camera then camera.ViewportSize.Y else T.Design
	unit = math.max(T.MinUnit, height / T.Design)
	-- полоса кнопок Roblox: TopbarInset бывает 0 в первые кадры — не меньше Hud.TopBar
	local inset = math.max(UITokens.Hud.TopBar, GuiService.TopbarInset.Max.Y)
	topShift = math.max(0, math.round(inset + (T.TopMargin - T.TopEdge) * unit))
	for _, fn in layouts do
		fn()
	end
	for _, s in strokes do
		s.stroke.Thickness = math.max(1, s.px * unit)
	end
end

function ThrowHud.Init(parent: Instance)
	gui = UI.ScreenGui("ThrowHud", T.Order, { Parent = parent, Menu = false })
	gui.Enabled = false

	tap = new("TextButton", {
		Name = "Tap",
		Text = "",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		ZIndex = 1,
		Visible = false,
	}, gui)
	tap.Activated:Connect(function()
		if onTap then
			onTap()
		end
	end)

	-- шкала: по центру экрана
	local S = T.Scale
	aim = new("Frame", { Name = "Aim", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Visible = false }, gui)
	tube = new("Frame", {
		Name = "Tube",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(S.At.X, S.At.Y),
		BackgroundColor3 = WHITE,
		ZIndex = 4,
	}, aim)
	local corner = new("UICorner", {}, tube)
	local tubeStroke = new("UIStroke", { Color = BLACK }, tube)
	table.insert(strokes, { stroke = tubeStroke, px = S.Stroke })
	new("UIGradient", {
		Rotation = 90,
		Color = ColorSequence.new({
			ColorSequenceKeypoint.new(0, S.Top),
			ColorSequenceKeypoint.new(0.38, S.High),
			ColorSequenceKeypoint.new(0.7, S.Mid),
			ColorSequenceKeypoint.new(1, S.Low),
		}),
	}, tube)
	for i = 1, S.Ticks do
		new("Frame", {
			Name = "Tick",
			BackgroundColor3 = BLACK,
			BackgroundTransparency = 0.25,
			BorderSizePixel = 0,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, i / (S.Ticks + 1)),
			Size = UDim2.new(1, 0, 0, 2),
			ZIndex = 5,
		}, tube)
	end
	marker = new("Frame", {
		Name = "Marker",
		BackgroundColor3 = S.MarkerFill,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 1),
		ZIndex = 8,
	}, tube)
	local markerCorner = new("UICorner", {}, marker)
	local markerStroke = new("UIStroke", { Color = S.MarkerEdge }, marker)
	table.insert(strokes, { stroke = markerStroke, px = 2 })
	value = text(marker, "Value", S.Value)
	value.AnchorPoint = Vector2.new(0, 0.5)
	caption = text(aim, "Caption", S.Caption)
	kindLabel = text(aim, "Kind", S.Kind)
	perfect = text(aim, "Perfect", S.Perfect)
	perfect.Visible = false
	-- подпись и вид — под серединой шкалы; на касании, если подпись достаёт до кнопки прыжка, — левее, вплотную к её зоне
	local function placeCaption()
		local view, touch = HudLayout.Screen()
		local jump = HudMath.Jump(view, touch)
		local down = px(S.Size.Y / 2 + S.CaptionGap)
		local shift = 0
		if jump and view.Y * S.At.Y + down + px(S.Caption / 2) > view.Y - jump.Top then
			shift = math.min(0, view.X - jump.Left - (view.X * S.At.X + caption.TextBounds.X / 2))
		end
		caption.Position = UDim2.new(S.At.X, shift, S.At.Y, down)
		perfect.Position = UDim2.new(S.At.X, 0, S.At.Y, down)
		kindLabel.Position = UDim2.new(S.At.X, shift, S.At.Y, px(S.Size.Y / 2 + S.KindGap))
	end
	table.insert(layouts, function()
		local _, touch = HudLayout.Screen()
		caption.Text = if touch then "Tap to fire! Jump to exit" else "Click to fire! Jump to exit"
		tube.Size = UDim2.fromOffset(px(S.Size.X), px(S.Size.Y))
		corner.CornerRadius = UDim.new(0, px(S.Size.X / 2))
		marker.Size = UDim2.fromOffset(px(S.Marker.X), px(S.Marker.Y))
		markerCorner.CornerRadius = UDim.new(0, px(S.Marker.Y / 2))
		value.Position = UDim2.new(1, px(S.ValueGap), 0.5, 0)
		placeCaption()
	end)
	caption:GetPropertyChangedSignal("TextBounds"):Connect(placeCaption) -- ширина известна после перевода и вёрстки

	-- полёт: светлая плашка — метры, под ними ветер и удача; тёмная полоса с названием зоны
	local F = T.Flight
	flight = new(
		"Frame",
		{ Name = "Flight", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Visible = false },
		gui
	)
	plate = new("Frame", {
		Name = "Plate",
		AnchorPoint = Vector2.new(0.5, 0),
		BackgroundColor3 = WHITE,
		BackgroundTransparency = F.PlateAlpha,
		ZIndex = 20,
	}, flight)
	local plateCorner = new("UICorner", {}, plate)
	metres = text(plate, "Metres", F.Metres)
	local under, underList = row(plate, "Under")
	windLabel = text(under, "Wind", F.Small)
	windLabel.LayoutOrder = 1
	luck = text(under, "Luck", F.Small)
	luck.LayoutOrder = 2
	band = new("Frame", {
		Name = "Band",
		AnchorPoint = Vector2.new(0.5, 0),
		BackgroundColor3 = F.Band,
		BorderSizePixel = 0,
		ZIndex = 20,
	}, flight)
	new("UIGradient", {
		Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 1),
			NumberSequenceKeypoint.new(0.25, F.BandAlpha),
			NumberSequenceKeypoint.new(0.75, F.BandAlpha),
			NumberSequenceKeypoint.new(1, 1),
		}),
	}, band)
	zoneLabel = text(band, "Zone", F.Zone)
	table.insert(layouts, function()
		plate.Size = UDim2.fromOffset(px(F.Plate.X), px(F.Plate.Y))
		plate.Position = UDim2.new(0.5, 0, 0, fromTop(F.PlateTop))
		plateCorner.CornerRadius = UDim.new(0, px(F.Plate.Y * 0.45))
		metres.Position = UDim2.new(0.5, 0, 0, px(F.MetresAt))
		under.Position = UDim2.new(0.5, 0, 0, px(F.SmallAt))
		underList.Padding = UDim.new(0, px(F.SmallGap))
		band.Size = UDim2.new(F.BandWidth, 0, 0, px(F.BandHeight))
		band.Position = UDim2.new(0.5, 0, 0, fromTop(F.BandTop))
		zoneLabel.Position = UDim2.fromScale(0.5, 0.5)
	end)

	-- итог дальности: одна строка под кнопками Roblox — «NEW RECORD!» и слагаемые; место и предел ширины — placeSum
	local M = T.Sum
	local sumList
	sumRow, sumList = row(gui, "Sum")
	sumRow.Visible = false
	recordLabel = text(sumRow, "Record", M.Size)
	recordLabel.Text = "NEW RECORD!"
	recordLabel.LayoutOrder = 1
	tone(recordLabel, { top = T.Reveal.Gold, bottom = T.Reveal.Hot, stroke = T.Reveal.GoldStroke })
	sumLabel = text(sumRow, "Text", M.Size)
	sumLabel.LayoutOrder = 2
	table.insert(layouts, function()
		sumList.Padding = UDim.new(0, px(M.Gap))
		local size = math.max(M.Min, px(M.Size))
		recordLabel.TextSize, sumLabel.TextSize = size, size
	end)
	-- под ней — сила за полёт (D131): значок и «+580»; слова нет — «Power» в строке итога значит метры
	local gainList, gainIcon
	gainRow, gainList = row(gui, "Gain")
	gainRow.Visible = false
	gainIcon = new("ImageLabel", {
		Name = "Icon",
		BackgroundTransparency = 1,
		Image = (HudIcons.Get("Strength")),
		ScaleType = Enum.ScaleType.Fit,
		LayoutOrder = 1,
		ZIndex = 10,
	}, gainRow)
	gainLabel = text(gainRow, "Text", M.Size)
	gainLabel.LayoutOrder = 2
	table.insert(layouts, function()
		gainRow.Position = UDim2.new(0.5, 0, 0, fromTop(M.GainAt))
		gainList.Padding = UDim.new(0, px(M.GainGap))
		gainLabel.TextSize = math.max(M.Min, px(M.Size))
		gainIcon.Size = UDim2.fromOffset(px(M.GainIcon), px(M.GainIcon))
	end)

	-- раскрытие: «1 из N» сверху (с «Удача!» и лучами на карточке), имя по буквам снизу
	local R = T.Reveal
	reveal = new(
		"Frame",
		{ Name = "Reveal", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Visible = false },
		gui
	)
	rays = UI.Image(reveal, UI.Assets.Sunburst, { Name = "Rays", ZIndex = 8, Color = R.Rays })
	rays.Visible = false
	oneIn = text(reveal, "OneIn", R.OneIn)
	lucky = text(reveal, "Lucky", R.Lucky)
	lucky.Text = "Lucky!"
	lucky.Visible = false
	nameLabel = text(reveal, "Name", R.Name)
	table.insert(layouts, function()
		oneIn.Position = UDim2.new(0.5, 0, 0, fromTop(R.OneInAt))
		lucky.Position = UDim2.new(0.5, 0, 0, fromTop(R.LuckyAt))
		rays.Position = UDim2.new(0.5, 0, 0, fromTop(R.OneInAt))
		rays.Size = UDim2.fromOffset(px(R.RaysSize), px(R.RaysSize))
		nameLabel.Position = UDim2.new(0.5, 0, 0, px(R.NameAt))
		if side then
			oneIn.Position = UDim2.new(T.BossSide.X, 0, 0, fromTop(T.BossSide.OneIn))
			rays.Position = oneIn.Position
		end
	end)

	-- экран выпадения (владелец 2026-11-28): сверху «<РЕДКОСТЬ> ЭТАЖ!» (Золотой и выше) или плашка (Мраморный);
	-- внизу две плашки редкостей [ЭПИЧЕСКИЙ] [АЛМАЗНЫЙ ЭТАЖ], имя со значком за его правым краем, доход с монетой
	local K = T.Card
	local H = T.Header
	card =
		new("Frame", { Name = "Card", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Visible = false }, gui)
	header = text(card, "Header", H.Size)
	local headerFit = new("UITextSizeConstraint", {}) -- сбоку: длинное имя (русское) мельче, а не под мордой
	kicker = text(card, "Kicker", H.Kicker)
	headerPill = makePill(card, H.PillText)
	local pillList
	pillRow, pillList = row(card, "Pills")
	pillRow.ZIndex = 11
	for i = 1, 2 do
		local pill = makePill(pillRow, K.Pill)
		pill.frame.LayoutOrder = i
		table.insert(pills, pill)
	end
	shade = new("ImageLabel", {
		Name = "Shade",
		BackgroundTransparency = 1,
		Image = FightFx.Textures.Glow, -- мягкое пятно, растянутое по середине: края сходят на нет
		ImageColor3 = T.BossSide.Shade.Color,
		ImageTransparency = 1,
		ScaleType = Enum.ScaleType.Slice,
		SliceCenter = T.BossSide.Shade.Slice,
		AnchorPoint = Vector2.new(0.5, 0),
		Visible = false,
		ZIndex = 9, -- над лучами (8), под «1 of N» (10); остальные надписи — в card, она выше всего reveal
	}, reveal)
	banner = text(gui, "Banner", T.Banner.Size)
	banner.Text = T.Banner.Text
	banner.Visible = false
	cardName = text(card, "Name", K.Name, K.NameColor)
	income = text(card, "Income", K.Income, K.IncomeColor)
	coin = new("ImageLabel", {
		Name = "Coin",
		BackgroundTransparency = 1,
		AnchorPoint = Vector2.new(1, 0.5),
		Image = (HudIcons.Get("Coins")),
		ScaleType = Enum.ScaleType.Fit,
		ZIndex = 11,
	}, income)
	-- значок «Новое!»: маленькая наклонённая плашка за правым краем имени (место считается по TextBounds — у
	-- кириллицы запасной шрифт шире рамки надписи), без обводки
	badge = new("Frame", {
		Name = "Badge",
		AnchorPoint = Vector2.new(0, 0.5),
		AutomaticSize = Enum.AutomaticSize.XY,
		BackgroundColor3 = K.BadgeNew,
		Rotation = K.BadgeTurn,
		ZIndex = 12,
	}, card)
	local badgeCorner = new("UICorner", { CornerRadius = UDim.new(1, 0) }, badge)
	local badgePad = new("UIPadding", {}, badge)
	badgeLabel = new("TextLabel", {
		Name = "Text",
		BackgroundTransparency = 1,
		AutomaticSize = Enum.AutomaticSize.XY,
		FontFace = FONT,
		TextColor3 = K.BadgeText,
		ZIndex = 13,
	}, badge)
	caught = text(gui, "Caught", T.Caught.Size, T.Caught.Color)
	caught.Text = T.Caught.Text
	caught.Visible = false
	table.insert(layouts, function()
		header.Position = UDim2.new(0.5, 0, 0, fromTop(H.At))
		headerPill.frame.Position = header.Position
		kicker.Position = UDim2.new(0.5, 0, 0, fromTop(H.KickerAt))
		pillRow.Position = UDim2.new(0.5, 0, 0, px(K.SubAt))
		pillList.Padding = UDim.new(0, px(K.PillGap))
		banner.Position = UDim2.new(0.5, 0, 0, px(T.Banner.At))
		cardName.Position = UDim2.new(0.5, 0, 0, px(K.NameAt))
		income.AnchorPoint = Vector2.new(0.5, 0.5)
		income.Position = UDim2.new(0.5, px(K.Coin / 2), 0, px(K.IncomeAt))
		income.AutomaticSize = Enum.AutomaticSize.XY
		income.Size = UDim2.new()
		income.TextWrapped = side
		header.TextScaled = side
		header.AutomaticSize = if side then Enum.AutomaticSize.None else Enum.AutomaticSize.XY
		header.Size = UDim2.new()
		headerFit.Parent = if side then header else nil
		coin.Size = UDim2.fromOffset(px(K.Coin), px(K.Coin))
		coin.Position = UDim2.new(0, -px(4), 0.5, 0)
		badgeCorner.CornerRadius = UDim.new(1, 0)
		badgePad.PaddingLeft = UDim.new(0, px(K.BadgePad.X))
		badgePad.PaddingRight = UDim.new(0, px(K.BadgePad.X))
		badgePad.PaddingTop = UDim.new(0, px(K.BadgePad.Y))
		badgePad.PaddingBottom = UDim.new(0, px(K.BadgePad.Y))
		badgeLabel.TextSize = px(K.Badge)
		caught.Position = UDim2.new(0.5, 0, 0, px(T.Caught.At))
		if side then
			local B = T.BossSide
			header.Position = UDim2.new(B.X, 0, 0, fromTop(B.Header))
			header.Size = UDim2.new(B.HeaderWide, 0, 0, px(B.HeaderSize * 1.25)) -- одна строка
			headerFit.MaxTextSize = px(B.HeaderSize)
			kicker.Position = UDim2.new(B.X, 0, 0, fromTop(B.Kicker))
			-- длинная строка («Sold for … — a stronger boss is on your roof») переносится: сбоку она ушла бы за край
			income.AnchorPoint = Vector2.new(0.5, 0)
			income.Position = UDim2.new(B.X, 0, 0, fromTop(B.Income) - px(K.Income * 0.6))
			income.AutomaticSize = Enum.AutomaticSize.Y
			income.Size = UDim2.fromScale(B.X * B.Wide, 0)
			banner.Position = UDim2.new(0.5, 0, 0, px(B.BannerAt))
			banner.TextSize = px(B.Banner)
		end
	end)

	-- полосы скорости (полёт, рывки) — под интерфейсом показа
	speed = new("ImageLabel", {
		Name = "Speed",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		ScaleType = Enum.ScaleType.Stretch,
		ImageTransparency = 1,
		Visible = false,
		ZIndex = 3,
	}, gui)

	-- чёрные поля кино и затемнение/вспышка — поверх всего
	barTop = new("Frame", {
		Name = "BarTop",
		BackgroundColor3 = BLACK,
		BorderSizePixel = 0,
		Size = UDim2.fromScale(1, 0),
		ZIndex = 40,
	}, gui)
	barBottom = new("Frame", {
		Name = "BarBottom",
		BackgroundColor3 = BLACK,
		BorderSizePixel = 0,
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = UDim2.fromScale(1, 0),
		ZIndex = 40,
	}, gui)
	overlay = new("Frame", {
		Name = "Overlay",
		BackgroundColor3 = T.Dip,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		Size = UDim2.fromScale(1, 1),
		ZIndex = 50,
	}, gui)

	HudLayout.Track(relayout) -- размер экрана и касание (подпись «Tap» или «Click»)
	GuiService:GetPropertyChangedSignal("TopbarInset"):Connect(relayout)
end

function ThrowHud.Gui(): ScreenGui
	return gui
end

-- Полосы по краям экрана (затемнение краёв и вспышка по краям): четыре полосы с градиентом от края, без картинок.
local function edgeStrips(name: string, z: number): { Frame }
	local list = {}
	for _, side in { { 0, 0, 1, 0.3, 90 }, { 0, 0.7, 1, 0.3, 270 }, { 0, 0, 0.22, 1, 0 }, { 0.78, 0, 0.22, 1, 180 } } do
		local frame = new("Frame", {
			Name = name,
			BackgroundColor3 = BLACK,
			BorderSizePixel = 0,
			Position = UDim2.fromScale(side[1], side[2]),
			Size = UDim2.fromScale(side[3], side[4]),
			Visible = false,
			ZIndex = z,
		}, gui)
		new("UIGradient", { Rotation = side[5] }, frame)
		table.insert(list, frame)
	end
	return list
end

-- Полосы: непрозрачность у края alpha (к середине — 0), цвет color.
local function paintStrips(list: { Frame }, alpha: number, color: Color3)
	local a = math.clamp(alpha, 0, 1)
	for _, frame in list do
		frame.Visible = a > 0.01
		frame.BackgroundColor3 = color
		local gradient = frame:FindFirstChildOfClass("UIGradient") :: UIGradient
		gradient.Transparency = NumberSequence.new(1 - a, 1)
	end
end

local edgeFlash: { Frame } = {}

function ThrowHud.SetEnabled(on: boolean)
	gui.Enabled = on
	if on then
		relayout()
		return
	end
	tap.Visible = false
	aim.Visible = false
	flight.Visible = false
	reveal.Visible = false
	card.Visible = false
	ThrowHud.Sum(nil)
	table.clear(later)
	onTap = nil
	ThrowHud.Bars(0)
	ThrowHud.Vignette(0)
	ThrowHud.Caught(false)
	ThrowHud.CardDetails(true)
	ThrowHud.Banner(false)
	ThrowHud.Speed(0)
	fade = 0
	flash.alpha = 0
	flash.edge = 0
	if #edgeFlash > 0 then
		paintStrips(edgeFlash, 0, flash.color)
	end
	overlay.BackgroundTransparency = 1
end

-- Затемнение (режиссёр ставит каждый кадр): alpha 0…1.
function ThrowHud.Fade(alpha: number, color: Color3?)
	fade = math.clamp(alpha, 0, 1)
	fadeColor = color or T.Dip
end

ThrowHud.OnFlash = nil :: (() -> ())? -- полноэкранная вспышка случилась (Bloom у бросающего; по краям — без него)

-- Цвет вспышек показа (владелец 2026-11-29: вспышки — в цвете редкости или босса, не белые): ставит режиссёр.
ThrowHud.FlashTone = nil :: Color3?

-- Вспышка: сама гаснет за seconds, но не дольше T.FlashMax (≤ 0.15 с — не вымывает кадр); цвет — color, иначе
-- FlashTone. Не чаще 3 раз в секунду (безопасно для зрения): чаще — только усиливает текущую. edge — только по краям
-- экрана (D79); полноэкранная — не чаще раза в T.FlashFullEvery с, чаще — тоже по краям.
function ThrowHud.Flash(alpha: number, seconds: number, color: Color3?, edge: boolean?)
	if clock - flash.at < 0.34 then -- усиливает текущую: полноэкранную (если она идёт) или по краям
		if not edge and flash.alpha > 0 then
			flash.alpha = math.max(flash.alpha, alpha * 0.5)
		else
			flash.edge = math.max(flash.edge, alpha * 0.5 * T.FlashAlpha)
			flash.edgeDecay = math.max(flash.edgeDecay, flash.edge / T.FlashMax)
		end
		return
	end
	flash.at = clock
	flash.color = color or ThrowHud.FlashTone or T.Flash
	local time = math.clamp(seconds, 0.01, T.FlashMax)
	if edge or clock - flash.full < T.FlashFullEvery then
		flash.edge = alpha * T.FlashAlpha
		flash.edgeDecay = flash.edge / time
		return -- по краям — без Bloom: свечение на весь кадр сделало бы её полноэкранной
	end
	flash.full = clock
	flash.alpha = alpha * T.FlashAlpha
	flash.decay = flash.alpha / time
	local hook = ThrowHud.OnFlash
	if hook then
		hook()
	end
end

-- Полосы скорости (экранная накладка, набор «Поимка»): картинка и непрозрачность 0…1.
function ThrowHud.SetSpeedImage(image: string)
	speed.Image = image
end

-- at — куда сходятся (доли экрана), по умолчанию — середина.
function ThrowHud.Speed(alpha: number, at: Vector2?)
	local c = at or Vector2.new(0.5, 0.5)
	speed.AnchorPoint = Vector2.new(0.5, 0.5)
	speed.Position = UDim2.fromScale(c.X, c.Y)
	-- картинка закрывает экран и при сдвиге
	speed.Size = UDim2.fromScale(2 * math.max(c.X, 1 - c.X), 2 * math.max(c.Y, 1 - c.Y))
	speed.Visible = alpha > 0.01 and speed.Image ~= ""
	speed.ImageTransparency = 1 - math.clamp(alpha, 0, 1)
end

-- Чёрные поля кино: 0…1.
function ThrowHud.Bars(amount: number)
	local h = T.Bars * math.clamp(amount, 0, 1)
	barTop.Size = UDim2.fromScale(1, h)
	barBottom.Size = UDim2.fromScale(1, h)
end

-- Шкала появилась: нажатие в любом месте экрана — handler.
function ThrowHud.ShowAim(kind: string)
	onTap = nil
	Loc.Raw(kindLabel, kind)
	perfect.Visible = false
	caption.Visible = true
	aim.Visible = true
	tap.Visible = false -- нажатия ловит Controllers/ThrowController (джойстик телефона остаётся свободным)
end

-- Метры в надписи label («{1} m»); текст пересобирается, только когда число сменилось (зовут каждый кадр).
local written: { [TextLabel]: string } = {}
local function put(label: TextLabel, key: string, arg: string)
	if written[label] ~= arg then
		written[label] = arg
		Loc.Set(label, Loc.Msg(key, arg))
	end
end

-- Бегунок: position 0 (низ) … 1 (верх), рядом — куда долетит без ветра, если нажать сейчас: «~178 m».
function ThrowHud.SetMarker(position: number, total: number)
	marker.Position = UDim2.fromScale(0.5, 1 - math.clamp(position, 0, 1))
	put(value, "Throw.Metres", "~" .. total)
end

-- Нажал: число у бегунка всплывает (владелец 2026-11-28: одна надпись — две наезжали друг на друга и на шкалу);
-- «Идеально!» под шкалой — только при идеальном попадании.
function ThrowHud.AimResult(isPerfect: boolean)
	tap.Visible = false
	caption.Visible = false
	pop(value, 1.6, 0.3)
	perfect.Text = "Perfect!"
	perfect.Visible = isPerfect
	if isPerfect then
		pop(perfect, 1.6, 0.34)
	end
end

function ThrowHud.HideAim()
	aim.Visible = false
	tap.Visible = false
	onTap = nil
end

function ThrowHud.Flight(on: boolean)
	flight.Visible = on
	plate.Visible = on
end

-- Полёт: пройденные метры, набежавший ветер (целые, цвет ветра — по знаку) и удача.
function ThrowHud.SetFlight(distance: number, wind: number, luckValue: number)
	local F = T.Flight
	put(metres, "Throw.Metres", tostring(distance))
	put(windLabel, "Throw.Wind", signed(wind))
	windLabel.TextColor3 = if wind > 0 then F.WindPlus elseif wind < 0 then F.WindMinus else WHITE
	put(luck, "Throw.Luck", ("%.2f"):format(luckValue))
end

-- Зона, над которой летим: название всплывает её цветом; nil — ещё ни над какой.
function ThrowHud.SetZone(zone: string?, color: Color3?)
	band.Visible = zone ~= nil
	if zone then
		zoneLabel.Text = zone
		zoneLabel.TextColor3 = color or WHITE
		pop(zoneLabel, 1.5, 0.32)
	end
end

-- Место строки итога: «1 из N» на экране — над ним стоит «Удача!», строка встаёт между ними. Не помещается в ширину —
-- обе надписи мельче (длинный перевод, узкий телефон); пока строка всплывает, её ширина не меряется.
local function placeSum()
	local M = T.Sum
	local crowded = reveal.Visible and oneIn.Visible
	local at = if crowded then M.UnderLucky else M.At
	if crowded then
		gainRow.Visible = false -- строке силы места больше нет
	end
	sumRow.Position = UDim2.new(0.5, 0, 0, fromTop(at))
	if pops[scaleOf(sumRow)] then
		return
	end
	local wide = sumLabel.TextBounds.X
	if recordLabel.Visible then
		wide += recordLabel.TextBounds.X + px(M.Gap)
	end
	local room = gui.AbsoluteSize.X - 2 * px(M.Margin)
	if wide > room and room > 0 then
		local size = math.floor(sumLabel.TextSize * room / wide)
		recordLabel.TextSize, sumLabel.TextSize = size, size
	end
end

-- Итог дальности (ThrowHud.SumText) вместо плашки полёта; record — «NEW RECORD!» перед ним; gain — сила за полёт
-- строкой ниже, до «1 из N»; nil — убрать.
function ThrowHud.Sum(label: string?, record: boolean?, gain: number?)
	if not label then
		sumRow.Visible = false
		gainRow.Visible = false
		return
	end
	plate.Visible = false
	Loc.Raw(sumLabel, label)
	recordLabel.Visible = record == true
	local size = math.max(T.Sum.Min, px(T.Sum.Size))
	recordLabel.TextSize, sumLabel.TextSize = size, size
	if gain and not gainRow.Visible then
		gainLabel.Text = "+" .. NumberFormat.Short(gain)
		gainRow.Visible = true
		pop(gainRow, 1.3, 0.3)
	end
	placeSum()
	if not sumRow.Visible then
		sumRow.Visible = true
		pop(sumRow, 1.3, 0.3)
	end
end

function ThrowHud.Reveal(on: boolean)
	reveal.Visible = on
	if on then
		lucky.Visible = false
		rays.Visible = false
	end
end

-- Нижний край надписей сверху экрана (заголовок этажа, плашка, «1 из N», «Удача!») в пикселях окна — как
-- Camera:WorldToViewportPoint (интерфейс без отступа Roblox сверху), с запасом Reveal.ClearGap; nil — сверху пусто.
-- Для рамки камеры (дизайнер 2026-11-30): верх существа — ниже этого края.
function ThrowHud.TopClear(): number?
	if not gui.Enabled then
		return nil
	end
	local half = workspace.CurrentCamera.ViewportSize.Y * 0.45
	local bottom: number? = nil
	for _, root in { reveal, card } do
		if root.Visible then
			for _, d in root:GetDescendants() do
				if (d:IsA("TextLabel") or d:IsA("ImageLabel")) and d.Name ~= "Rays" then
					local shown = true
					local node: Instance? = d
					while node and node ~= root do
						if node:IsA("GuiObject") and not node.Visible then
							shown = false
							break
						end
						node = node.Parent
					end
					local top, size = d.AbsolutePosition.Y, d.AbsoluteSize.Y
					if shown and size > 0 and top + size / 2 < half then
						bottom = math.max(bottom or 0, top + size)
					end
				end
			end
		end
	end
	return if bottom then bottom + px(T.Reveal.ClearGap) else nil
end

-- Раскрытие: «1 из N» и имя с пропусками; bump — число выросло (лёгкий толчок). Число видно только от Reveal.From;
-- чем реже — тем крупнее и ярче.
function ThrowHud.SetReveal(n: number, name: string, bump: boolean)
	local R = T.Reveal
	nameLabel.Text = name
	-- нулевой шанс (math.huge) — только Studio ForceItem вне ступени редкости: числа нет
	if n < R.From or n == math.huge then
		oneIn.Visible = false
		lucky.Visible = false
		rays.Visible = false
		return
	end
	local rare = math.clamp(math.log10(n / R.From) / 3, 0, 1)
	oneIn.Visible = true
	Loc.Set(oneIn, Loc.Msg("Throw.OneOf", n))
	oneIn.TextSize = px(R.OneIn * (1 + R.Grow * rare))
	tone(oneIn, { top = R.Gold, bottom = R.Hot, stroke = R.GoldStroke })
	if bump then
		pop(oneIn, 1.18, 0.16)
	end
end

-- «Удача!» над числом (редкий результат).
function ThrowHud.Lucky()
	if oneIn.Visible then
		lucky.Visible = true
		pop(lucky, 1.8, 0.34)
	end
end

-- Затемнение краёв экрана: amount 0…1 × непрозрачность у края edge (по умолчанию T.Vignette — прежнее полное шоу);
-- color — цвет краёв (сцена D79: цвет ступени против чёрного, World/CaptureGrade), по умолчанию чёрный.
local vignette: { Frame } = {}
function ThrowHud.Vignette(amount: number, color: Color3?, edge: number?)
	if #vignette == 0 then
		vignette = edgeStrips("Vignette", 2)
	end
	paintStrips(vignette, (edge or T.Vignette) * math.clamp(amount, 0, 1), color or BLACK)
end

export type PillSpec = { text: string, tone: Tone }

export type CardSpec = {
	header: string?, -- крупно сверху: «ЗОЛОТОЙ ЭТАЖ!» / «НЕВОЗМОЖНО!» / имя босса; nil — без заголовка
	headerTone: Tone?,
	headerSize: number?, -- в пикселях кадра 540
	headerPill: PillSpec?, -- плашка вместо заголовка
	kicker: string?, -- строка над заголовком («БОСС ЗОНЫ»)
	pills: { PillSpec }, -- внизу: редкость существа и этажа
	name: string,
	income: string?, -- «+15.5K/с» (с монетой) или подпись без монеты
	coin: boolean?,
	badge: string?, -- «Новое!» / «Уже есть» / «Продано»
	badgeColor: Color3?,
	rays: Color3?, -- лучи за «1 из N» — цвет того, что вызвало показ
	-- D79 шаг 3: раскрытие слоями — заголовок сразу, плашки, имя и «1 из N» — через свои задержки (Reveal.Stagger)
	stagger: { Plates: number, Name: number, OneIn: number }?,
	oneIn: number?, -- «1 из N» показать слоем OneIn (иначе — как поставил SetReveal)
	-- имя уже сложено по буквам (редкая и эпичная): на ударе не гаснет (владелец 2026-12-02), слоем Name — доход и значок
	nameShown: boolean?,
	lucky: boolean?, -- со слоем OneIn — «Удача!»
}

-- Экран выпадения: заголовок сверху, лучи за «1 из N», внизу плашки редкостей, имя со значком и доход. nil — убрать.
function ThrowHud.Card(spec: CardSpec?)
	table.clear(later)
	if not spec then
		card.Visible = false
		rays.Visible = false
		return
	end
	nameLabel.Text = ""
	lucky.Visible = false -- место «Удача!» занимает заголовок этажа
	rays.Visible = oneIn.Visible -- лучи — только за числом от 1 из 100
	rays.ImageColor3 = spec.rays or T.Reveal.Rays
	if oneIn.Visible then
		pop(rays, 0.3, 0.4)
		pop(oneIn, 1.5, 0.34)
	end
	header.Visible = spec.header ~= nil
	header.Text = spec.header or ""
	header.TextSize = px(spec.headerSize or T.Header.Size)
	tone(header, spec.headerTone)
	kicker.Visible = spec.kicker ~= nil
	kicker.Text = spec.kicker or ""
	tone(kicker, spec.headerTone)
	setPill(headerPill, spec.headerPill and spec.headerPill.text, spec.headerPill and spec.headerPill.tone)
	for i, pill in pills do
		local p = spec.pills[i]
		setPill(pill, p and p.text, p and p.tone)
	end
	cardName.Text = spec.name
	income.Text = spec.income or ""
	income.Visible = spec.income ~= nil
	coin.Visible = spec.coin ~= false
	badge.Visible = spec.badge ~= nil and spec.badge ~= ""
	badgeLabel.Text = spec.badge or ""
	badge.BackgroundColor3 = spec.badgeColor or T.Card.BadgeNew
	card.Visible = true
	if header.Visible then
		pop(header, 1.6, 0.36)
	end
	if headerPill.frame.Visible then
		pop(headerPill.frame, 1.5, 0.32)
	end
	pop(pillRow, 0.6, 0.3)
	pop(badge, 0.2, 0.38)
	local stagger = spec.stagger
	if not stagger then
		return
	end
	-- слоями: подписи прячутся и выходят каждая в свой момент
	local incomeOn, badgeOn = income.Visible, badge.Visible
	local nameShown = spec.nameShown == true
	pillRow.Visible = false
	cardName.Visible = nameShown and details
	if cardName.Visible then
		pop(cardName, 1.3, 0.3)
	end
	income.Visible = false
	badge.Visible = false
	ThrowHud.After(stagger.Plates, function()
		if details then
			pillRow.Visible = true
			pop(pillRow, 0.6, 0.3)
		end
	end)
	ThrowHud.After(stagger.Name, function()
		if details then
			income.Visible = incomeOn
			badge.Visible = badgeOn
			if not nameShown then
				cardName.Visible = true
				pop(cardName, 1.3, 0.3)
			end
			pop(badge, 0.2, 0.38)
		end
	end)
	local n = spec.oneIn
	if n then
		local withLucky = spec.lucky == true
		ThrowHud.After(stagger.OneIn, function()
			ThrowHud.SetReveal(n, nameLabel.Text, false)
			-- «Удача!» — на месте заголовка этажа: заголовок или плашка (Мраморный) уже там — без неё
			if withLucky and not header.Visible and not headerPill.frame.Visible then
				ThrowHud.Lucky()
			end
			rays.Visible = oneIn.Visible
			if oneIn.Visible then
				pop(rays, 0.3, 0.4)
				pop(oneIn, 1.5, 0.34)
			end
		end)
	end
end

-- Сделать fn через delay секунд показа (кадры ThrowHud.Update); Card и SetEnabled(false) отменяют.
function ThrowHud.After(delay: number, fn: () -> ())
	table.insert(later, { at = clock + delay, fn = fn })
end

-- Надпись по центру экрана («ЧТО-ТО ЕЩЁ…» перед боссом); false — убрать.
-- look — своё место, размер и цвет (бой с псом, D139).
function ThrowHud.Banner(on: boolean, colors: Tone?, look: any?)
	banner.Visible = on
	if (look ~= nil) ~= bannerMoved then
		bannerMoved = look ~= nil
		relayout()
	end
	if on then
		tone(banner, colors)
		banner.TextColor3 = if look then look.Color else WHITE
		if look then
			banner.Position = UDim2.new(0.5, 0, 0, px(look.At))
			banner.TextSize = math.max(T.FightMin, px(look.Size))
		end
		pop(banner, 1.6, 0.4)
	end
end

-- Подписи босса (имя, «ZONE BOSS», «1 из N», «→ на крышу») столбцом сбоку, надпись перед ним — мельче, в нижней трети
-- (D138, с D142 п. 17 — второй акт всех боссов); false — на прежних местах.
function ThrowHud.BossSide(on: boolean)
	if side ~= on then
		side = on
		relayout()
	end
end

-- Подписи карточки внизу (редкости, имя, доход) — спрятать или вернуть; заголовок и «1 из N» остаются.
function ThrowHud.CardDetails(on: boolean)
	details = on
	pillRow.Visible = on
	cardName.Visible = on
	income.Visible = on and income.Text ~= ""
	badge.Visible = on and badgeLabel.Text ~= ""
end

-- Прозрачность надписи вместе с обводкой.
local function fadeText(label: TextLabel, alpha: number)
	label.TextTransparency = 1 - alpha
	local stroke = label:FindFirstChildOfClass("UIStroke")
	if stroke then
		stroke.Transparency = 1 - alpha
	end
end

-- «ПОЙМАН!» по центру (финал поимки босса); false — убрать. look — свой вид только для боя с псом (D139).
function ThrowHud.Caught(on: boolean, look: any?)
	caught.Visible = on
	tone(caught, if look then nil else T.Boss)
	fadeText(caught, 1)
	if on then
		local L = look or T.Caught
		caught.Position = UDim2.new(0.5, 0, 0, px(L.At))
		caught.TextSize = px(L.Size)
		caught.TextColor3 = if look then L.Color else WHITE
		pop(caught, if look then L.Pop else 2.2, if look then L.PopTime else 0.4)
	end
end

function ThrowHud.CaughtFade(alpha: number)
	fadeText(caught, alpha)
end

-- Подписи боя с псом (D139): три строки столбцом. look — UITokens.Throw.TitleFight (имя на рёве) или CardFight
-- (карточка в конце), lines — готовые тексты по порядку строк; nil — убрать. Проявление ведёт FightFade.
local fight: { root: Frame, shadow: ImageLabel, labels: { TextLabel }, look: any }? = nil
function ThrowHud.FightCard(look: any?, lines: { string }?)
	if not look then
		if fight then
			fight.root:Destroy()
			fight = nil
		end
		return
	end
	ThrowHud.FightCard(nil)
	local root = new("Frame", {
		Name = "Fight",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		ZIndex = 9,
	}, gui)
	local shadow = new("ImageLabel", {
		Name = "Shadow",
		BackgroundTransparency = 1,
		Image = FightFx.Textures.Glow,
		ImageTransparency = 1,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Visible = look.Shadow ~= nil,
		ZIndex = 9,
	}, root)
	local own = { root = root, shadow = shadow, labels = {}, look = look }
	for i in look.Lines do
		local label = new("TextLabel", {
			Name = "Line" .. i,
			BackgroundTransparency = 1,
			FontFace = FONT,
			AutoLocalize = false, -- тексты уже переведены
			Text = lines and lines[i] or "",
			AutomaticSize = Enum.AutomaticSize.XY,
			ZIndex = 10,
		}, root)
		new("UIStroke", { Color = BLACK, LineJoinMode = Enum.LineJoinMode.Round }, label)
		own.labels[i] = label
	end
	fight = own
	ThrowHud.FightFade(0, 1)
end

-- alpha — видимость всех строк, grow — во сколько раз крупнее имя (влетает).
function ThrowHud.FightFade(alpha: number, grow: number)
	local own = fight
	if not own then
		return
	end
	local L = own.look
	local edge = if L.Right then 1 else 0
	local first = L.Lines[1]
	-- верхние строки — ниже кнопок Roblox
	local bar = math.max(UITokens.Hud.TopBar, GuiService.TopbarInset.Max.Y) + px(4)
	local shift = if L.Right then 0 else math.max(0, bar - px(first.At - first.Size / 2))
	for i, label in own.labels do
		local spec = L.Lines[i]
		local size = math.max(T.FightMin, px(spec.Size)) * (if i == L.Name then grow else 1)
		label.AnchorPoint = Vector2.new(edge, 0.5)
		label.Position = UDim2.new(edge, if L.Right then -px(L.X) else px(L.X), 0, px(spec.At) + shift)
		label.TextSize = size
		label.TextColor3 = spec.Color
		local stroke = label:FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Thickness = math.max(1, size * 0.085)
		end
		fadeText(label, alpha)
	end
	if L.Shadow then
		own.shadow.Position = UDim2.new(edge, -px(L.Shadow.X), 0, px(L.Shadow.At))
		own.shadow.Size = UDim2.fromOffset(px(L.Shadow.Size.X), px(L.Shadow.Size.Y))
		own.shadow.ImageColor3 = L.Shadow.Color
		own.shadow.ImageTransparency = 1 - L.Shadow.Alpha * alpha
	end
end

-- Подложка под столбцом подписей босса: по самой широкой строке, от «ZONE BOSS» до нижней видимой; проявляется за Fade с.
local function placeShade(dt: number)
	local on = side and card.Visible and header.Visible
	shade.Visible = on
	if not on then
		shade.ImageTransparency = 1
		return
	end
	local S = T.BossSide.Shade
	local top = fromTop(T.BossSide.Kicker) - px(S.Up)
	local last = if income.Visible
		then income.AbsolutePosition.Y - gui.AbsolutePosition.Y + income.AbsoluteSize.Y
		else fromTop(T.BossSide.OneIn) + oneIn.TextSize / 2
	local wide = 0
	for _, label in { kicker, header, oneIn, income } do
		if label.Visible then
			wide = math.max(wide, label.TextBounds.X)
		end
	end
	shade.SliceScale = px(S.Edge) / S.Slice.Min.X
	shade.Position = UDim2.new(T.BossSide.X, 0, 0, top)
	shade.Size = UDim2.fromOffset(wide + 2 * px(S.Side), last + px(S.Down) - top)
	shade.ImageTransparency = math.max(1 - S.Alpha, shade.ImageTransparency - S.Alpha * dt / S.Fade)
end

-- Каждый кадр: появления, лучи, вспышка, затемнение.
function ThrowHud.Update(dt: number)
	placeShade(dt)
	clock += dt
	local i = 1
	while i <= #later do
		local job = later[i]
		if clock >= job.at then
			table.remove(later, i)
			job.fn()
		else
			i += 1
		end
	end
	for scale, p in pops do
		local t = (clock - p.started) / p.dur
		if t >= 1 then
			scale.Scale = 1
			pops[scale] = nil
		else
			scale.Scale = p.from + (1 - p.from) * backOut(t)
		end
	end
	if rays.Visible then
		rays.Rotation = (clock * 40) % 360
	end
	if sumRow.Visible then
		placeSum()
	end
	if badge.Visible then
		local K = T.Card
		badge.Position = UDim2.new(0.5, cardName.TextBounds.X / 2 + px(K.BadgeGap), 0, px(K.NameAt - K.Name * 0.35))
	end
	if flash.alpha > 0 then
		flash.alpha = math.max(0, flash.alpha - flash.decay * dt)
	end
	-- вспышка по краям: выше сцены и надписей, ниже полноэкранной вспышки и затемнения (overlay)
	if flash.edge > 0 or (edgeFlash[1] and edgeFlash[1].Visible) then
		flash.edge = math.max(0, flash.edge - flash.edgeDecay * dt)
		if #edgeFlash == 0 then
			edgeFlash = edgeStrips("EdgeFlash", 45)
		end
		paintStrips(edgeFlash, flash.edge, flash.color)
	end
	if flash.alpha > fade then
		overlay.BackgroundColor3 = flash.color
		overlay.BackgroundTransparency = 1 - flash.alpha
	else
		overlay.BackgroundColor3 = fadeColor
		overlay.BackgroundTransparency = 1 - fade
	end
end

return ThrowHud
