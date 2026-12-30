-- Кирпичики магазина за Robux (D143) — вид с макета дизайнера: окно со свечением и красной шапкой, кнопки разделов,
-- заголовок раздела, баннер, карточка (значок слева), высокая карточка (значок сверху), лестница силы, кнопка с ценой,
-- вспышка покупки. Только вид: что показывать, решает UI/StoreCards, что нажато — Controllers/StoreController.
-- Все координаты — точки макета (Config/UITokensStore), корень окна масштабирует WindowScale; StoreKit.SetScale говорит
-- этот масштаб — предел автоподбора текста Roblox считает в px экрана.
-- Картинки — Config/StoreImages; не загружена (0) — запасной вид: значок — кружок с буквой, фон — заливка.
-- Знак Robux — символ шрифта Roblox (U+E002). Тексты — Loc (D105).
-- Зависит от Config/StoreImages, Config/UITokens, Shared/StudUI, Shared/Loc.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local Images = require(Config:WaitForChild("StoreImages")) :: { [string]: number }
local Loc = require(Shared:WaitForChild("Loc"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))

local S = UITokens.Store
local WHITE = Color3.new(1, 1, 1)
local EDGE = 0.001 -- резкая граница цвета в заливке
local RAYS_PX = 512 -- сторона картинки лучей, px

local StoreKit = {}

StoreKit.ROBUX = utf8.char(0xE002)

-- Кнопки слева и разделы ленты, которые они открывают. «Passes» в меню по-русски короче заголовка раздела, поэтому ключ.
StoreKit.Menu = {
	{ Id = "offers", Name = "Offers", Icon = "giftbox", Color = "Red", Sections = { "offers", "packs" } },
	{ Id = "booms", Name = "Booms", Icon = "mega", Color = "Violet", Sections = { "booms" } },
	{ Id = "traps", Name = "Traps", Icon = "bubble", Color = "Blue", Sections = { "traps" } },
	{ Id = "passes", Name = Loc.Msg("Store.MenuPasses"), Icon = "crown", Color = "Gold", Sections = { "passes" } },
	{ Id = "coins", Name = "Coins", Icon = "coins", Color = "Green", Sections = { "coins" } },
} :: { { Id: string, Name: Loc.Text, Icon: string, Color: string, Sections: { string } } }

local scale = 1

function StoreKit.SetScale(value: number)
	scale = value
end

-- ── Основа ───────────────────────────────────────────────────────────────────────────────────────────────────

local function box(parent: Instance, name: string, x: number, y: number, w: number, h: number, z: number?): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.BackgroundTransparency = 1
	f.BorderSizePixel = 0
	f.Position = UDim2.fromOffset(x, y)
	f.Size = UDim2.fromOffset(w, h)
	f.ZIndex = z or 1
	f.Parent = parent
	return f
end
StoreKit.Box = box

local function fill(f: GuiObject, colors: { Color3 }, rotation: number?)
	f.BackgroundTransparency = 0
	f.BackgroundColor3 = WHITE
	UI.Gradient(f, ColorSequence.new(colors[1], colors[2]), rotation or S.Rotation)
end

local function image(key: string): string?
	local id = Images[key]
	return if id and id ~= 0 then "rbxassetid://" .. id else nil
end

-- Свечение вокруг прямоугольника: слои скруглённых рамок, к краю прозрачнее; вместе — непрозрачность glow.
local GLOW = 8 -- слоёв: меньше — видны ступени
local function halo(parent: Instance, x: number, y: number, w: number, h: number, radius: number, glow: any, z: number)
	local holder = box(parent, "Halo", x, y, w, h, z)
	for i = 1, GLOW do
		local out = glow.Spread * i / GLOW
		local ring = box(holder, "Ring", -out, -out, w + 2 * out, h + 2 * out)
		ring.BackgroundColor3 = glow.Color
		ring.BackgroundTransparency = glow.Transparency ^ (1 / GLOW)
		UI.Corner(ring, radius + out)
	end
	return holder
end
StoreKit.Halo = halo

type PlateSpec = {
	Name: string?,
	Z: number?,
	Border: number?,
	Radius: number?,
	Colors: { Color3 }?, -- заливка сверху вниз
	Rotation: number?,
	Fill: Color3?, -- или один цвет
	Transparency: number?,
	Inner: boolean?, -- тонкая белая линия внутри
	InnerTransparency: number?,
	White: number?, -- белая рамка снаружи
	Glow: any?,
}

-- Карточка с тёмным контуром: x, y, w, h — вместе с контуром. Возвращает середину (внутри контура), её размер.
function StoreKit.Plate(parent: Instance, x: number, y: number, w: number, h: number, spec: PlateSpec): (Frame, Vector2)
	local border, radius, z = spec.Border or S.Border, spec.Radius or S.Banner.Radius, spec.Z or 2
	if spec.Glow then
		halo(parent, x, y, w, h, radius, spec.Glow, z - 1)
	end
	if spec.White then
		local ring = box(parent, "White", x - spec.White, y - spec.White, w + 2 * spec.White, h + 2 * spec.White, z - 1)
		ring.BackgroundTransparency = 0
		ring.BackgroundColor3 = WHITE
		UI.Corner(ring, radius + spec.White)
	end
	local size = Vector2.new(w - 2 * border, h - 2 * border)
	local face = box(parent, spec.Name or "Plate", x + border, y + border, size.X, size.Y, z)
	if spec.Colors then
		fill(face, spec.Colors, spec.Rotation)
	elseif spec.Fill then
		face.BackgroundTransparency = spec.Transparency or 0
		face.BackgroundColor3 = spec.Fill
	end
	UI.Corner(face, radius - border)
	UI.Stroke(face, S.Ink, border)
	if spec.Inner then
		UI.InnerLine(
			face,
			"Inner",
			2 * S.InnerWidth,
			WHITE,
			S.InnerWidth,
			spec.InnerTransparency or S.Inner,
			math.max(radius - border - S.InnerWidth, 1),
			6
		)
	end
	return face, size
end

type LabelSpec = {
	Name: string?,
	Text: number,
	Stroke: number?,
	Color: Color3?,
	Align: Enum.TextXAlignment?,
	AlignY: Enum.TextYAlignment?,
	Transparency: number?,
	Z: number?,
}

-- Надпись в прямоугольнике: размер spec.Text, не помещается (другой язык) — мельче, но не меньше MinText px.
function StoreKit.Label(
	parent: Instance,
	text: Loc.Text?,
	x: number,
	y: number,
	w: number,
	h: number,
	spec: LabelSpec
): TextLabel
	-- место ниже строки — раздвинуть вокруг середины, иначе Roblox ужал бы текст
	local tall = math.max(h, spec.Text * S.FontLine + 1)
	local label = UI.Text(parent, "", {
		Name = spec.Name or "Label",
		Size = UDim2.fromOffset(w, tall),
		Position = UDim2.fromOffset(x, y - (tall - h) / 2),
		AnchorPoint = Vector2.zero,
		-- у Roblox эти пределы целые: вверх, иначе 12 стало бы 11.5
		Max = math.ceil(math.max(spec.Text * scale, S.MinText) * S.FontLine),
		Min = math.ceil(S.MinText * S.FontLine),
		Color = spec.Color,
		Stroke = S.Ink,
		Thickness = spec.Stroke or S.TextStroke,
		AlignX = spec.Align,
		AlignY = spec.AlignY,
		ZIndex = spec.Z or 8,
	})
	label.TextTransparency = spec.Transparency or 0
	if text then
		Loc.Set(label, text)
	end
	return label
end

-- Число или знак своей ширины (внутри строки с UIListLayout): без перевода.
local function chunk(parent: Instance, text: string, size: number, spec: LabelSpec): TextLabel
	local label = UI.Text(parent, "", {
		Name = spec.Name or "Chunk",
		Size = UDim2.fromOffset(0, size),
		TextSize = size * S.FontLine,
		AutoX = true,
		Color = spec.Color,
		Stroke = S.Ink,
		Thickness = spec.Stroke or S.TextStroke,
		ZIndex = spec.Z or 8,
	})
	label.TextTransparency = spec.Transparency or 0
	Loc.Raw(label, text)
	return label
end

-- Строка по середине прямоугольника: значок и число рядом.
local function row(parent: Instance, gap: number, z: number): Frame
	local f = box(parent, "Row", 0, 0, 0, 0, z)
	f.Size = UDim2.fromScale(1, 1)
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.VerticalAlignment = Enum.VerticalAlignment.Center
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, gap)
	list.Parent = f
	return f
end

-- Рисованный значок key с центром в (cx, cy). shadow — тень под ним; wide — сжатие по ширине (летящая монета).
function StoreKit.Icon(
	parent: Instance,
	key: string,
	cx: number,
	cy: number,
	size: number,
	z: number?,
	shadow: boolean?,
	wide: number?
): GuiObject
	local id = image(key)
	local at, dims = UDim2.fromOffset(cx, cy), UDim2.fromOffset(size * (wide or 1), size)
	if not id then
		local spare = box(parent, "Icon_" .. key, cx, cy, size * (wide or 1), size, z or 4)
		spare.AnchorPoint = Vector2.one / 2
		spare.BackgroundTransparency = 0.75
		spare.BackgroundColor3 = WHITE
		UI.Corner(spare, size / 2)
		StoreKit.Label(spare, nil, 0, 0, size * (wide or 1), size, { Text = size / 2 }).Text = key:sub(1, 1):upper()
		return spare
	end
	local function put(name: string, dy: number, depth: number): ImageLabel
		return UI.Image(parent, id, {
			Name = name,
			Size = dims,
			Position = at + UDim2.fromOffset(0, dy),
			ScaleType = if wide then Enum.ScaleType.Stretch else Enum.ScaleType.Fit,
			ZIndex = depth,
		})
	end
	if shadow then
		local dark = put("Shadow", S.Shadow.Y, (z or 4) - 1)
		dark.ImageColor3 = S.Shadow.Color
		dark.ImageTransparency = S.Shadow.Transparency
	end
	return put("Icon_" .. key, 0, z or 4)
end

-- Лучи на карточке: центр в (cx, cy); картинка вырезана по карточке, чтобы не выходила за скруглённые углы.
local function rays(face: Frame, size: Vector2, cx: number, cy: number, radius: number)
	local id = image("rays")
	if not id then
		return
	end
	local side = math.max(S.Rays.Size, 2 * cx, 2 * (size.X - cx), 2 * cy, 2 * (size.Y - cy))
	local px = RAYS_PX / side
	local label = UI.Image(
		face,
		id,
		{ Name = "Rays", Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Stretch, ZIndex = 1 }
	)
	label.ImageRectOffset = Vector2.new(side / 2 - cx, side / 2 - cy) * px
	label.ImageRectSize = size * px
	UI.Corner(label, radius)
end

-- ── Кнопка с ценой ───────────────────────────────────────────────────────────────────────────────────────────

-- Kind: "Robux" | "Coins" — цена; "Off" — серая; "Owned" — куплено; "Later" — ступень, до которой ещё не дошли.
-- Coin — цена в монетах и на серой кнопке.
export type Look = { Kind: string, Price: string?, Text: Loc.Text?, Coin: boolean? }
export type Button = { Hit: TextButton, Set: (look: Look) -> () }

local function faceColors(colors: { Color3 }, height: number): ColorSequence
	local B = S.Button
	local top, lip = B.Top / height, 1 - B.Lip / height
	local P = ColorSequenceKeypoint.new
	return ColorSequence.new({
		P(0, colors[4]),
		P(top, colors[4]),
		P(top + EDGE, colors[1]),
		P(B.Middle, colors[2]),
		P(lip - EDGE, colors[3]),
		P(lip, colors[5]),
		P(1, colors[5]),
	})
end

-- Кнопка с центром в (cx, cy): вид w × h, зона нажатия не меньше MinTouch. Нажатие — пружина (StudMotion).
function StoreKit.Button(
	parent: Instance,
	cx: number,
	cy: number,
	w: number,
	h: number,
	onPress: () -> (),
	z: number?
): Button
	local B = S.Button
	local hit = Instance.new("TextButton")
	hit.Name = "Buy"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.AnchorPoint = Vector2.one / 2
	hit.Position = UDim2.fromOffset(cx, cy)
	hit.Size = UDim2.fromOffset(math.max(w, S.MinTouch), math.max(h, S.MinTouch))
	hit.ZIndex = z or 10
	hit.Parent = parent
	local size = hit.Size
	Motion.BindButton(hit, B.Hover, nil, onPress)

	local shown = ""
	local view: Frame? = nil
	local function set(look: Look)
		local key = table.concat({ look.Kind, look.Price or "", if look.Text then Loc.English(look.Text) else "" }, "|")
		if key == shown then
			return
		end
		shown = key
		if view then
			view:Destroy()
		end
		local holder = box(hit, "View", (size.X.Offset - w) / 2, (size.Y.Offset - h) / 2, w, h, 1)
		view = holder
		local spec: PlateSpec = { Name = "Face", Radius = B.Radius }
		if look.Kind == "Owned" then
			spec.Fill = B.Owned.Fill
		elseif look.Kind == "Later" then
			spec.Fill, spec.Transparency = WHITE, B.Later.Transparency
		end
		local face, inner = StoreKit.Plate(holder, 0, 0, w, h, spec)
		local colors = (B :: any)[look.Kind]
		if look.Kind == "Robux" or look.Kind == "Coins" or look.Kind == "Off" then
			face.BackgroundTransparency = 0
			face.BackgroundColor3 = WHITE
			UI.Gradient(face, faceColors(colors, inner.Y), 90)
		end
		local faded = if look.Kind == "Later" then B.Later.Text else 0
		if look.Price then
			local line = row(face, B.Gap, 3)
			line.Size = UDim2.fromOffset(inner.X, inner.Y - (if spec.Fill then 0 else B.Lip / 2))
			if look.Coin then
				StoreKit.Icon(line, "coin", 0, 0, B.Icon, 3).LayoutOrder = 1
			else
				chunk(line, StoreKit.ROBUX, B.Icon, { Text = B.Icon, Transparency = faded }).LayoutOrder = 1
			end
			chunk(line, look.Price, B.Text, { Text = B.Text, Stroke = B.Stroke, Transparency = faded }).LayoutOrder = 2
		elseif look.Text then
			local owned = look.Kind == "Owned"
			StoreKit.Label(face, look.Text, 3, 1, inner.X - 6, inner.Y - (if owned then 2 else B.Lip), {
				Text = if owned then B.Owned.Size else B.Long,
				Color = if owned then B.Owned.Text else nil,
				Transparency = faded,
				Z = 3,
			})
		end
	end
	return { Hit = hit, Set = set }
end

-- ── Окно ─────────────────────────────────────────────────────────────────────────────────────────────────────

export type Window = {
	Win: Frame,
	Body: Frame,
	BodySize: Vector2,
	Wallet: TextLabel,
	Shift: (px: number) -> (), -- сдвинуть значок и имя в шапке: слева — кнопки Roblox
}

function StoreKit.Window(parent: Instance, x: number, y: number, w: number, h: number): Window
	local W, H = S.Window, S.Head
	local radius = W.Radius - W.Border
	local frameImage = image("glow")
	if frameImage then
		local out = W.Frame.Out
		local rim = UI.Image(parent, frameImage, {
			Name = "Rim",
			Size = UDim2.fromOffset(w + 2 * out, h + 2 * out),
			Position = UDim2.fromOffset(x - out, y - out),
			AnchorPoint = Vector2.zero,
			ScaleType = Enum.ScaleType.Slice,
			ZIndex = 1,
		})
		rim.SliceCenter = W.Frame.Slice
		rim.SliceScale = W.Frame.Scale
	else
		halo(parent, x, y, w, h, W.Radius, { Color = W.GlowOuter, Spread = 18, Transparency = 0.45 }, 1)
		halo(parent, x, y, w, h, W.Radius, { Color = W.Glow, Spread = 9, Transparency = 0.3 }, 1)
	end
	local win, size = StoreKit.Plate(parent, x, y, w, h, {
		Name = "Window",
		Border = W.Border,
		Radius = W.Radius,
		Fill = W.Fill,
		White = if frameImage then nil else W.White,
		Z = 2,
	})

	-- шапка: заливка идёт и под верх тела — нижних скруглений не видно
	local headH = H.Height - H.Line
	local head = box(win, "Head", 0, 0, size.X, H.Height + radius, 1)
	head.BackgroundTransparency = 0
	head.BackgroundColor3 = WHITE
	local shown = headH / (H.Height + radius)
	local top = 2 / (H.Height + radius)
	UI.Gradient(
		head,
		ColorSequence.new({
			ColorSequenceKeypoint.new(0, H.Light),
			ColorSequenceKeypoint.new(top, H.Light),
			ColorSequenceKeypoint.new(top + EDGE, H.Top),
			ColorSequenceKeypoint.new(shown, H.Bottom),
			ColorSequenceKeypoint.new(1, H.Bottom),
		}),
		90
	)
	UI.Corner(head, radius)
	local shine = image("shine")
	if shine then
		UI.Image(head, shine, {
			Name = "Shine",
			Size = UDim2.fromOffset(H.Shine.Size.X, headH),
			Position = UDim2.fromOffset(size.X * H.Shine.X - H.Shine.Out, 0),
			AnchorPoint = Vector2.zero,
			ScaleType = Enum.ScaleType.Crop,
			ZIndex = 1,
		})
	end
	local bright = box(win, "HeadLight", 0, headH - 2, size.X, 2, 2)
	bright.BackgroundTransparency = 0.45
	bright.BackgroundColor3 = WHITE
	local line = box(win, "HeadLine", 0, headH, size.X, H.Line, 4)
	line.BackgroundTransparency = 0
	line.BackgroundColor3 = S.Ink

	local lead = box(win, "Lead", 0, 0, size.X, headH, 3)
	StoreKit.Icon(lead, "giftbox", H.Pad + H.Icon / 2, headH / 2, H.Icon)
	StoreKit.Label(lead, "Shop", 2 * H.Pad + H.Icon, 0, 170, headH, {
		Name = "Title",
		Text = H.Text,
		Stroke = H.Stroke,
		Align = Enum.TextXAlignment.Left,
	})

	local C = H.Close
	local close = Instance.new("TextButton")
	close.Name = "Fermer" -- имя, которое ищет Motion.Window
	close.Text = ""
	close.AutoButtonColor = false
	close.BackgroundTransparency = 1
	close.AnchorPoint = Vector2.one / 2
	close.Position = UDim2.fromOffset(size.X - 5 - C.Size / 2, headH / 2)
	close.Size = UDim2.fromOffset(S.MinTouch, S.MinTouch)
	close.ZIndex = 9
	close.Parent = win
	local pad = (S.MinTouch - C.Size) / 2
	local cross, crossSize = StoreKit.Plate(close, pad, pad, C.Size, C.Size, {
		Name = "Cross",
		Radius = C.Radius,
		Colors = { C.Top, C.Bottom },
		Rotation = 90,
		Inner = true,
		InnerTransparency = 0.55,
	})
	StoreKit.Label(cross, nil, 0, 0, crossSize.X, crossSize.Y, { Text = C.Text, Stroke = 2 })
	Loc.Raw(cross:FindFirstChild("Label") :: TextLabel, "X")

	local K = H.Wallet
	local wallet = box(win, "Wallet", size.X - 5 - C.Size - H.Pad, headH / 2, 0, K.Height, 5)
	wallet.AnchorPoint = Vector2.new(1, 0.5)
	wallet.AutomaticSize = Enum.AutomaticSize.X
	wallet.BackgroundTransparency = K.Transparency
	wallet.BackgroundColor3 = K.Color
	UI.Corner(wallet, K.Height / 2)
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft, padding.PaddingRight = UDim.new(0, 6), UDim.new(0, K.Pad)
	padding.Parent = wallet
	local content = row(wallet, 4, 1)
	content.Size = UDim2.fromScale(0, 1)
	content.AutomaticSize = Enum.AutomaticSize.X
	StoreKit.Icon(content, "coins", 0, 0, K.Icon).LayoutOrder = 1
	local coins = chunk(content, "$0", K.Text, { Text = K.Text, Color = S.Money })
	coins.LayoutOrder = 2

	-- тело: плитка пупырышков, нижние углы скруглены вместе с окном
	local bodyH = size.Y - H.Height
	local body = box(win, "Body", 0, H.Height, size.X, bodyH, 3)
	body.ClipsDescendants = true
	local studs = image("studs")
	local floor: GuiObject
	if studs then
		local tile = UI.Image(body, studs, {
			Name = "Studs",
			Size = UDim2.fromOffset(size.X, bodyH + radius),
			Position = UDim2.fromOffset(0, -radius),
			AnchorPoint = Vector2.zero,
			ScaleType = Enum.ScaleType.Tile,
			ZIndex = 1,
		})
		tile.TileSize = UDim2.fromOffset(W.Studs, W.Studs)
		floor = tile
	else
		floor = box(body, "Studs", 0, -radius, size.X, bodyH + radius)
		floor.BackgroundTransparency = 0
		floor.BackgroundColor3 = W.Fill
	end
	UI.Corner(floor, radius)

	return {
		Win = win,
		Body = body,
		BodySize = Vector2.new(size.X, bodyH),
		Wallet = coins,
		Shift = function(px: number)
			lead.Position = UDim2.fromOffset(px, 0)
		end,
	}
end

-- ── Кнопки разделов ──────────────────────────────────────────────────────────────────────────────────────────

export type Nav = { Hit: TextButton, SetOn: (on: boolean) -> (), SetNew: (on: boolean) -> () }

function StoreKit.Nav(
	parent: Instance,
	y: number,
	height: number,
	id: string,
	name: Loc.Text,
	icon: string,
	color: string,
	onPress: () -> ()
): Nav
	local N = S.Nav
	local hit = Instance.new("TextButton")
	hit.Name = "Nav_" .. id
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.AnchorPoint = Vector2.one / 2
	hit.Position = UDim2.fromOffset(N.Width / 2, y + height / 2)
	hit.Size = UDim2.fromOffset(N.Width, height)
	hit.ZIndex = 1
	hit.Parent = parent
	Motion.BindButton(hit, S.Button.Hover, nil, onPress)
	local view = box(hit, "View", N.Width / 2, height / 2, N.Width, height)
	view.AnchorPoint = Vector2.one / 2
	local grow = Instance.new("UIScale")
	grow.Name = "OnScale"
	grow.Parent = view
	local function shell(name2: string, spec: any): Frame
		local group = box(view, name2, 0, 0, N.Width, height, 1)
		halo(group, 0, 0, N.Width, height, N.Radius, spec.Glow, 1)
		local ring = box(group, "White", -spec.White, -spec.White, N.Width + 2 * spec.White, height + 2 * spec.White, 2)
		ring.BackgroundTransparency = 0
		ring.BackgroundColor3 = WHITE
		UI.Corner(ring, N.Radius + spec.White)
		return group
	end
	local off, on = shell("Off", N), shell("On", N.On)
	local face, size = StoreKit.Plate(view, 0, 0, N.Width, height, {
		Name = "Face",
		Radius = N.Radius,
		Colors = (S.Colors :: any)[color],
		Z = 3,
	})
	local lip = box(face, "Lip", 0, size.Y - N.Lip.Height, size.X, N.Lip.Height, 1)
	lip.BackgroundTransparency = N.Lip.Transparency
	lip.BackgroundColor3 = S.Ink
	UI.Corner(lip, N.Radius - S.Border)
	local light = box(face, "Light", 3, 0, size.X - 6, 2, 1)
	light.BackgroundTransparency = N.Shine
	light.BackgroundColor3 = WHITE
	StoreKit.Icon(face, icon, size.X / 2, size.Y / 2 - N.IconUp, math.min(N.Icon, size.Y - 12))
	StoreKit.Label(face, name, 0, size.Y - N.TextBottom - 15, size.X, 15, { Text = N.Text })

	local W = S.New
	local word = Loc.Tr("NEW!") -- перевод бывает длиннее: ярлык шире
	local badgeW = math.max(W.Size.X, (utf8.len(word) or 0) * W.Letter + W.Pad)
	local badge = box(view, "New", W.X, W.Y, badgeW, W.Size.Y, 5)
	badge.Rotation = W.Rotation
	local tag, tagSize = StoreKit.Plate(badge, 0, 0, badgeW, W.Size.Y, {
		Border = W.Border,
		Radius = W.Radius,
		Colors = { W.Top, W.Bottom },
		Rotation = 90,
	})
	Loc.Raw(StoreKit.Label(tag, nil, 0, 0, tagSize.X, tagSize.Y, { Text = W.Text, Stroke = 1 }), word)
	badge.Visible = false

	local function setOn(value: boolean)
		off.Visible, on.Visible = not value, value
		grow.Scale = if value then N.On.Scale else 1
		hit.ZIndex = if value then 2 else 1
	end
	setOn(false)
	return {
		Hit = hit,
		SetOn = setOn,
		SetNew = function(value: boolean)
			badge.Visible = value
		end,
	}
end

-- Голубая кнопка (Odds, вкладки и переключатели страницы шансов). Возвращает кнопку, надпись и смену цвета.
function StoreKit.Chip(
	parent: Instance,
	cx: number,
	cy: number,
	w: number,
	h: number,
	text: Loc.Text?,
	textSize: number,
	onPress: () -> ()
): (TextButton, TextLabel, (on: boolean) -> ())
	local hit = Instance.new("TextButton")
	hit.Name = "Chip"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.AnchorPoint = Vector2.one / 2
	hit.Position = UDim2.fromOffset(cx, cy)
	hit.Size = UDim2.fromOffset(math.max(w, S.MinTouch), S.MinTouch)
	hit.ZIndex = 10
	hit.Parent = parent
	Motion.BindButton(hit, S.Button.Hover, nil, onPress)
	local face, size = StoreKit.Plate(hit, (hit.Size.X.Offset - w) / 2, (S.MinTouch - h) / 2, w, h, {
		Name = "Face",
		Radius = S.Section.Odds.Radius,
		Colors = { S.OddsTop, S.OddsBottom },
		Rotation = 90,
	})
	local label = StoreKit.Label(face, text, 2, 0, size.X - 4, size.Y, { Text = textSize, Stroke = 1.25 })
	local gradient = face:FindFirstChildOfClass("UIGradient") :: UIGradient
	return hit,
		label,
		function(on: boolean)
			gradient.Color = if on then ColorSequence.new(S.OddsTop, S.OddsBottom) else ColorSequence.new(S.Odds.TabOff)
		end
end

-- ── Лента ────────────────────────────────────────────────────────────────────────────────────────────────────

-- Заголовок раздела «- Name -»; onOdds — справа кнопка Odds.
function StoreKit.Section(parent: Instance, y: number, w: number, name: string, onOdds: (() -> ())?): Frame
	local T = S.Section
	local head = box(parent, "Section_" .. name, 0, y, w, T.Height, 2)
	StoreKit.Label(head, Loc.Msg("Store.Section", Loc.Name(name)), 0, 0, w, T.Height, { Text = T.Text })
	if onOdds then
		local O = T.Odds
		StoreKit.Chip(head, w - O.Width / 2, O.Top + O.Height / 2, O.Width, O.Height, "Odds", O.Text, onOdds)
	end
	return head
end

export type TileSpec = { Icon: string, Text: Loc.Text, Color: Color3? }

local function tile(parent: Instance, x: number, y: number, spec: TileSpec)
	local T = S.Tile
	local face, size = StoreKit.Plate(parent, x, y, T.Size, T.Size, {
		Name = "Tile_" .. spec.Icon,
		Border = T.Border,
		Radius = T.Radius,
		Fill = T.Dark,
		Transparency = T.Transparency,
		Inner = true,
		InnerTransparency = S.TileInner,
		Z = 5,
	})
	StoreKit.Icon(face, spec.Icon, size.X / 2, size.Y / 2 - 5, T.Icon)
	StoreKit.Label(face, spec.Text, 0, size.Y - 18, size.X, 15, { Text = T.Text, Stroke = 1.5, Color = spec.Color })
end

export type BannerSpec = {
	Fill: string, -- пара цветов: пока фон не загружен
	Image: string,
	Icon: string,
	Coins: boolean?, -- летящие монеты
	Title: Loc.Text,
	Slogan: Loc.Text,
	Tiles: { TileSpec },
	Lines: { Loc.Text }, -- одна — на две строки, две — по одной
	OnBuy: (() -> ())?, -- нет — баннер без кнопки
}
export type Coin = { Icon: GuiObject, Base: number }
export type Banner = { Face: Frame, Slogan: TextLabel, Lines: { TextLabel }, Button: Button?, Coins: { Coin } }

function StoreKit.Banner(parent: Instance, y: number, w: number, spec: BannerSpec): Banner
	local B = S.Banner
	local face, size = StoreKit.Plate(parent, 0, y, w, B.Height, {
		Name = "Banner_" .. spec.Icon,
		Colors = (S.Colors :: any)[spec.Fill],
		Inner = true,
	})
	local back = image(spec.Image)
	if back then
		local label = UI.Image(face, back, {
			Name = "Back",
			Size = UDim2.fromScale(1, 1),
			ScaleType = Enum.ScaleType.Crop,
			ZIndex = 1,
		})
		UI.Corner(label, B.Radius - S.Border)
	end
	local coins: { Coin } = {}
	if spec.Coins then
		for _, c in S.Coins do
			local coin = StoreKit.Icon(face, "coin", B.Art.X + c[1] + c[3] / 2, c[2] + c[3] / 2, c[3], 2, false, c[5])
			coin.Rotation = c[4]
			table.insert(coins, { Icon = coin, Base = c[4] })
		end
	end
	StoreKit.Icon(face, spec.Icon, B.Art.X + B.Art.Width / 2, size.Y / 2 + 2, B.Icon, 4, true)
	StoreKit.Label(face, spec.Title, B.Title.X, B.Title.Y, size.X * 0.62, B.Title.Height, {
		Name = "Title",
		Text = B.Title.Text,
		Stroke = B.Title.Stroke,
		Align = Enum.TextXAlignment.Left,
	})
	local slogan = StoreKit.Label(
		face,
		spec.Slogan,
		B.Art.X,
		size.Y - B.Slogan.Bottom - B.Slogan.Height,
		B.Art.Width,
		B.Slogan.Height,
		{ Name = "Slogan", Text = B.Slogan.Text, Stroke = B.Slogan.Stroke, Color = S.Slogan }
	)
	local R, T = B.Right, S.Tile
	for i, one in spec.Tiles do
		local x = size.X - R.Right - T.Size - (#spec.Tiles - i) * (T.Size + T.Gap)
		tile(face, x, R.Top, one)
	end
	local btn = S.Button.Size
	local bottom = size.Y - R.Bottom -- низ правой части
	local button: Button? = nil
	local textW = size.X - R.X - R.Right
	if spec.OnBuy then
		button = StoreKit.Button(face, size.X - R.Right - btn.X / 2, bottom - btn.Y / 2, btn.X, btn.Y, spec.OnBuy)
		textW -= btn.X + B.Lines.Gap
	end
	local labels = {}
	local L = B.Lines
	local first = bottom - btn.Y / 2 - L.Line
	for i, text in spec.Lines do
		local tall = if #spec.Lines == 1 then 2 * L.Line else L.Line
		labels[i] = StoreKit.Label(face, text, R.X, first + (i - 1) * L.Line, textW, tall, {
			Name = "Line",
			Text = L.Text,
			Stroke = L.Stroke,
			Align = Enum.TextXAlignment.Left,
		})
	end
	return { Face = face, Slogan = slogan, Lines = labels, Button = button, Coins = coins }
end

export type CardSpec = {
	Fill: string,
	Icon: string,
	Name: Loc.Text,
	Line: Loc.Text,
	Tag: string?, -- «×5» в углу
	NameColor: Color3?,
	OnBuy: () -> (),
}
export type Card = { Face: Frame, Name: TextLabel, Line: TextLabel, Button: Button }

local function tagOn(face: Frame, size: Vector2, text: string)
	local T = S.Tag
	local w = T.Pad * 2 + #text * 5 + 6
	local tag, inner = StoreKit.Plate(face, size.X - w + S.Border, -S.Border, w, T.Height + S.Border, {
		Name = "Tag",
		Radius = T.Radius,
		Colors = S.Colors.Red,
		Rotation = 90,
		Z = 7,
	})
	Loc.Raw(StoreKit.Label(tag, nil, 0, 1, inner.X, inner.Y - 1, { Text = T.Text, Stroke = T.Stroke }), text)
end

-- Карточка в ряд: значок слева, имя, строка и кнопка справа.
function StoreKit.Card(parent: Instance, x: number, y: number, w: number, spec: CardSpec): Card
	local C = S.Card
	local face, size = StoreKit.Plate(parent, x, y, w, C.Height, {
		Name = "Card_" .. spec.Icon,
		Radius = C.Radius,
		Colors = (S.Colors :: any)[spec.Fill],
		Inner = true,
	})
	rays(face, size, S.Rays.X, size.Y / 2, C.Radius - S.Border)
	StoreKit.Icon(face, spec.Icon, C.Art / 2, size.Y / 2, C.Icon, 4, true)
	local right = size.X - C.Art - C.Right
	local top = (size.Y - C.Name.Height - C.Line.Height - C.Line.Space - C.Button) / 2
	local name = StoreKit.Label(face, spec.Name, C.Art, top, right, C.Name.Height, {
		Name = "Title",
		Text = C.Name.Text,
		Stroke = C.Name.Stroke,
		Color = spec.NameColor,
		Align = Enum.TextXAlignment.Left,
	})
	local line = StoreKit.Label(face, spec.Line, C.Art, top + C.Name.Height, right, C.Line.Height, {
		Name = "Line",
		Text = C.Line.Text,
		Stroke = C.Line.Stroke,
		Align = Enum.TextXAlignment.Left,
	})
	local button = StoreKit.Button(
		face,
		C.Art + right / 2,
		top + C.Name.Height + C.Line.Height + C.Line.Space + C.Button / 2,
		right,
		C.Button,
		spec.OnBuy
	)
	if spec.Tag then
		tagOn(face, size, spec.Tag)
	end
	return { Face = face, Name = name, Line = line, Button = button }
end

-- Высота высокой карточки со значком icon точек.
function StoreKit.TallHeight(icon: number): number
	local T = S.Tall
	return 2 * S.Border
		+ T.Pad.Top
		+ icon
		- T.Name.Up
		+ T.Name.Height
		+ T.Line.Top
		+ T.Line.Height
		+ T.Line.Space
		+ S.Button.Size.Y
		+ T.Pad.Bottom
end

-- Высокая карточка: значок сверху, имя, строка и кнопка под ним.
function StoreKit.Tall(parent: Instance, x: number, y: number, w: number, icon: number, spec: CardSpec): Card
	local T = S.Tall
	local face, size = StoreKit.Plate(parent, x, y, w, StoreKit.TallHeight(icon), {
		Name = "Tall_" .. spec.Icon,
		Colors = (S.Colors :: any)[spec.Fill],
		Inner = true,
	})
	rays(face, size, size.X / 2, size.Y * T.RaysY, S.Banner.Radius - S.Border)
	StoreKit.Icon(face, spec.Icon, size.X / 2, T.Pad.Top + icon / 2, icon, 4, true)
	local inner = size.X - 2 * T.Pad.X
	local at = T.Pad.Top + icon - T.Name.Up
	local name = StoreKit.Label(face, spec.Name, T.Pad.X, at, inner, T.Name.Height, {
		Name = "Title",
		Text = T.Name.Text,
		Stroke = S.Card.Name.Stroke,
		Color = spec.NameColor,
	})
	at += T.Name.Height + T.Line.Top
	local line = StoreKit.Label(face, spec.Line, T.Pad.X, at, inner, T.Line.Height, {
		Name = "Line",
		Text = T.Line.Text,
		Stroke = S.Card.Line.Stroke,
	})
	at += T.Line.Height + T.Line.Space
	local button = StoreKit.Button(face, size.X / 2, at + S.Button.Size.Y / 2, inner, S.Button.Size.Y, spec.OnBuy)
	if spec.Tag then
		tagOn(face, size, spec.Tag)
	end
	return { Face = face, Name = name, Line = line, Button = button }
end

function StoreKit.Note(parent: Instance, y: number, w: number, text: Loc.Text, height: number?): TextLabel
	local N = S.Note
	return StoreKit.Label(parent, text, 0, y, w, height or N.Height, {
		Name = "Note",
		Text = N.Text,
		Stroke = N.Stroke,
		Color = S.Muted,
	})
end

export type StepSpec = { Icon: string, Mult: number, State: string, OnBuy: () -> () } -- State: "Own" | "Next" | "Later"
export type Step = { Face: Frame, Button: Button, Pulse: UIScale? }

-- Лестница силы: слева картинка и имя, справа ступени со стрелками. slogan — «FOREVER!» или «MAX».
function StoreKit.Ladder(
	parent: Instance,
	y: number,
	w: number,
	slogan: Loc.Text,
	steps: { StepSpec }
): (Frame, { Step })
	local L = S.Ladder
	local banner, size = StoreKit.Plate(parent, 0, y, w, L.Height, {
		Name = "Ladder",
		Colors = S.Colors.Orange,
		Inner = true,
	})
	local back = image("banner_strength")
	if back then
		local label = UI.Image(banner, back, {
			Name = "Back",
			Size = UDim2.fromScale(1, 1),
			ScaleType = Enum.ScaleType.Crop,
			ZIndex = 1,
		})
		UI.Corner(label, S.Banner.Radius - S.Border)
	end
	local A = L.Art
	StoreKit.Icon(banner, "arm", S.Banner.Art.X + A.Width / 2, A.Top + A.Icon / 2 + 8, A.Icon, 4, true)
	StoreKit.Label(banner, "STRENGTH POWER-UP", S.Banner.Title.X, 1, A.Width, L.Title.Height, {
		Name = "Title",
		Text = L.Title.Text,
		Stroke = S.Banner.Title.Stroke,
		Align = Enum.TextXAlignment.Left,
		AlignY = Enum.TextYAlignment.Top,
	})
	StoreKit.Label(banner, slogan, S.Banner.Art.X, size.Y - S.Banner.Slogan.Bottom - 20, A.Width, 20, {
		Name = "Slogan",
		Text = L.Slogan,
		Stroke = S.Banner.Slogan.Stroke,
		Color = S.Slogan,
	})
	local G = L.Steps
	local n = #steps
	local area = size.X - G.X - G.Right
	local stepW = (area - (n - 1) * (L.Arrow.X + 2 * G.Gap)) / n
	local stepH = size.Y - G.Top - G.Bottom
	local out: { Step } = {}
	for i, spec in steps do
		local x = G.X + (i - 1) * (stepW + L.Arrow.X + 2 * G.Gap)
		local holder = box(banner, "Step" .. spec.Mult, x + stepW / 2, G.Top + stepH / 2, stepW, stepH, 5)
		holder.AnchorPoint = Vector2.one / 2
		local pulse: UIScale? = nil
		local plate: PlateSpec = { Name = "Face", Radius = L.Radius }
		if spec.State == "Next" then
			plate.Colors, plate.Rotation = L.Next, 90
			plate.White, plate.Glow = L.NextWhite, L.NextGlow
			local grow = Instance.new("UIScale")
			grow.Name = "Pulse"
			grow.Parent = holder
			pulse = grow
			holder.ZIndex = 6
		elseif spec.State == "Own" then
			plate.Colors, plate.Rotation = L.Own, 90
		else
			plate.Fill, plate.Transparency = S.Tile.Dark, S.Tile.Transparency
			plate.Inner, plate.InnerTransparency = true, S.TileInner
		end
		local face, inner = StoreKit.Plate(holder, 0, 0, stepW, stepH, plate)
		StoreKit.Icon(face, spec.Icon, inner.X / 2, L.Pad + 1 + L.Icon / 2, L.Icon)
		local buttonTop = inner.Y - L.Pad - 1 - L.Button
		local free = buttonTop - (L.Pad + 1 + L.Icon - L.Mult.Up + L.Mult.Height)
		local multY = L.Pad + 1 + L.Icon - L.Mult.Up + free / 2
		Loc.Raw(
			StoreKit.Label(face, nil, 0, multY, inner.X, L.Mult.Height, {
				Name = "Mult",
				Text = L.Mult.Text,
				Stroke = L.Mult.Stroke,
			}),
			"×" .. spec.Mult
		)
		local button =
			StoreKit.Button(face, inner.X / 2, buttonTop + L.Button / 2, inner.X - 2 * L.Pad, L.Button, spec.OnBuy)
		out[i] = { Face = face, Button = button, Pulse = pulse }
		if i < n then
			local arrow = StoreKit.Label(
				banner,
				nil,
				x + stepW + G.Gap - 2,
				G.Top + stepH / 2 - L.Arrow.Y * (1 + L.ArrowUp),
				L.Arrow.X + 4,
				2 * L.Arrow.Y,
				{ Name = "Arrow", Text = L.Arrow.Y, Stroke = 1.25, Z = 5 }
			)
			Loc.Raw(arrow, "▶")
		end
	end
	return banner, out
end

-- ── Купил ────────────────────────────────────────────────────────────────────────────────────────────────────

-- Вспышка карточки: один раз, белым; при «Less Flashes» вызывающий её не зовёт.
function StoreKit.Flash(face: GuiObject)
	local flash = box(face, "Flash", 0, 0, 0, 0, 20)
	flash.Size = UDim2.fromScale(1, 1)
	flash.BackgroundColor3 = WHITE
	flash.BackgroundTransparency = 0.1
	UI.Corner(flash, S.Banner.Radius - S.Border)
	local tween = TweenService:Create(
		flash,
		TweenInfo.new(S.Bought.Flash, Enum.EasingStyle.Quad, Enum.EasingDirection.Out),
		{ BackgroundTransparency = 1 }
	)
	tween.Completed:Connect(function()
		flash:Destroy()
	end)
	tween:Play()
end

-- Плашка внизу ленты: «что получено» (значки с числами) или строка отказа. Сама уезжает через Bought.Time.
function StoreKit.Strip(body: Frame, size: Vector2, text: Loc.Text, tiles: { TileSpec }, good: boolean)
	local B = S.Bought
	local old = body:FindFirstChild("Strip")
	if old then
		old:Destroy()
	end
	local w = size.X - 2 * S.List.Right
	local shownAt = UDim2.fromOffset(S.List.Right, size.Y - B.Height - B.Bottom)
	local hiddenAt = UDim2.fromOffset(S.List.Right, size.Y + B.Height)
	local strip = box(body, "Strip", 0, 0, w, B.Height, 20)
	strip.Position = hiddenAt
	local face, inner = StoreKit.Plate(strip, 0, 0, w, B.Height, {
		Colors = if good then S.Colors.Green else S.Colors.Red,
		Rotation = 90,
		Inner = true,
	})
	local tilesW = #tiles * 86
	StoreKit.Label(face, text, 10, 0, inner.X - 20 - tilesW, inner.Y, {
		Text = B.Text,
		Align = if #tiles > 0 then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center,
	})
	for i, one in tiles do
		local x = inner.X - 6 - tilesW + (i - 1) * 86
		StoreKit.Icon(face, one.Icon, x + B.Icon / 2, inner.Y / 2, B.Icon)
		StoreKit.Label(face, one.Text, x + B.Icon + 3, 0, 86 - B.Icon - 5, inner.Y, {
			Text = 14,
			Color = one.Color,
			Align = Enum.TextXAlignment.Left,
		})
	end
	local info = TweenInfo.new(B.Slide, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(strip, info, { Position = shownAt }):Play()
	task.delay(B.Time, function()
		if strip.Parent then
			local away = TweenService:Create(strip, info, { Position = hiddenAt })
			away.Completed:Connect(function()
				strip:Destroy()
			end)
			away:Play()
		end
	end)
end

return StoreKit
