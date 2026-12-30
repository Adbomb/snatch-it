-- Вид магазина за Robux (D143) — размеры и цвета макета дизайнера (snatch-it-review, 2026-12-30_0530_donat-stil-hud,
-- maket/style.css). Числа — точки макета: телефон 667 × 375 — один к одному, компьютер — ×1.6 (зона 1000 × 562); весь
-- корень окна масштабирует WindowScale. Где макет отличается от Stud-UI, для магазина прав макет.
-- Раздел UITokens.Store (файл свой, чтобы окно правилось отдельно). Ни от чего не зависит.

local function hex(code: string): Color3
	return Color3.fromHex(code)
end

return {
	-- экран: по какой зоне считается масштаб, поля окна (слева, сверху, справа, снизу), наибольший размер окна с меню
	Phone = { Zone = Vector2.new(667, 375), Left = 10, Top = 11, Right = 12, Bottom = 11 },
	Desk = { Zone = Vector2.new(1000, 562), Left = 121, Top = 16, Right = 24, Bottom = 16 },
	Size = Vector2.new(704, 530), -- само окно — как на макете (611), кнопки разделов шире на 14
	MinScale = 1, -- мельче макета телефона не бывает: текст не меньше 12 px
	MinText = 12, -- px экрана
	-- Все размеры текста здесь — кегль макета. TextSize в Roblox — высота строки: у Montserrat она 1.219 кегля, поэтому
	-- StoreKit умножает (без этого буквы на 18 % мельче макета; сверено по снимкам игры 2026-12-24 и 2026-12-25).
	FontLine = 1.219,
	MinTouch = 44, -- точек: зона нажатия любой кнопки
	Layer = 12, -- слой окна (как у остальных окон)

	Ink = hex("120A22"), -- контур всего
	Border = 2.5, -- рамка карточек и кнопок
	Rotation = 75, -- наклон заливки карточек (165° в макете)
	Inner = 0.6, -- прозрачность тонкой белой линии внутри карточек
	InnerWidth = 1.5,
	Shadow = { Y = 3, Color = hex("0A0028"), Transparency = 0.6 }, -- тень под значком
	TextStroke = 1.75, -- контур текста, если не сказано иначе

	-- пары цветов заливки: сверху, снизу
	Colors = {
		Red = { hex("FF6A5A"), hex("D3122C") },
		Orange = { hex("FFC02E"), hex("FF4A2E") },
		Gold = { hex("FFE14D"), hex("F59A10") },
		Green = { hex("8DF04A"), hex("149C46") },
		Blue = { hex("2FC4FF"), hex("1F3FE0") },
		Purple = { hex("E04DFF"), hex("5A14C8") },
		Violet = { hex("B98AFF"), hex("6426DC") },
		Navy = { hex("6F86E6"), hex("33409A") },
		Rose = { hex("FF8A4A"), hex("E01F6E") },
		Teal = { hex("3FE0D0"), hex("0F7FB0") },
	},
	Money = hex("8DFF4A"), -- деньги
	Slogan = hex("FFE94A"), -- жёлтая строка баннера
	Muted = hex("DFE3FF"), -- примечания

	-- кнопки разделов слева
	Nav = {
		Width = 80, -- до внутреннего края рамки «Ловушкам» с обводкой остаётся по 3.7 с каждой стороны (нужно 3)
		Space = 13, -- до окна
		Gap = 6,
		Height = 74, -- не выше
		Radius = 9,
		Icon = 40,
		IconUp = 6, -- значок выше середины на столько
		Text = 12,
		TextBottom = 6,
		White = 2, -- белая рамка
		Glow = { Color = Color3.new(1, 1, 1), Spread = 9, Transparency = 0.62 },
		On = { Scale = 1.07, White = 3, Glow = { Color = hex("FFE14D"), Spread = 14, Transparency = 0.45 } },
		Lip = { Height = 5, Transparency = 0.72 }, -- тёмный край снизу
		Shine = 0.4, -- светлая черта сверху
		TopGap = 4, -- от кнопок Roblox, если меню под ними
	},
	-- ярлык NEW!
	New = {
		X = -7,
		Y = -7,
		Size = Vector2.new(42, 19), -- для «NEW!»; длинное слово — Letter на букву и Pad
		Letter = 9,
		Pad = 6,
		Radius = 5,
		Border = 2,
		Text = 12,
		Rotation = -9,
		Top = hex("FF5A4A"),
		Bottom = hex("D8101F"),
	},

	-- окно
	Window = {
		Border = 3,
		Radius = 11,
		Fill = hex("262433"),
		White = 2.5,
		Glow = hex("FF7A3C"),
		GlowOuter = hex("D03CFF"),
		-- рамка-картинка glow: точек от её края до окна, сетка 9-slice в px картинки, она нарисована вдвое крупнее
		Frame = { Out = 24, Slice = Rect.new(80, 80, 176, 176), Scale = 0.5 },
		Studs = 120, -- точек: плитка пупырышков (8 × 8)
	},
	Head = {
		Height = 42, -- вместе с нижней чертой Line
		Line = 3,
		Top = hex("FF5B4D"),
		Bottom = hex("D9182C"),
		Light = hex("FFB0A0"),
		Shine = { X = 0.44, Out = 34, Size = Vector2.new(256, 42) },
		Icon = 34,
		Pad = 7,
		Text = 25,
		Stroke = 2.5,
		Wallet = { Height = 26, Icon = 22, Text = 15, Pad = 11, Color = hex("120822"), Transparency = 0.38 },
		Close = { Size = 32, Radius = 7, Text = 18, Top = hex("FF6A5A"), Bottom = hex("C40F22") },
		TopbarGap = 6, -- от кнопок Roblox до значка шапки
	},
	List = {
		Left = 9,
		Right = 15,
		Bottom = 8,
		Bar = { Width = 6, Right = 4, Transparency = 0.45 },
		Follow = 11, -- лента догоняет раздел: доля остатка в секунду (больше — резче)
		Wait = 0.35, -- секунд: дольше стоит — доехала или упёрлась в конец
		Rest = 4, -- px: игрок сдвинул ленту дальше — подсветка снова по месту
		Settle = 1.5, -- px: ближе — доехала
		Longest = 1.6, -- секунд: дольше не едет
		Mark = 0.35, -- раздел «открыт», когда его верх выше этой доли высоты ленты
	},
	Section = { Height = 27, Text = 16, Odds = { Width = 62, Height = 22, Top = 3, Text = 12, Radius = 7 } },
	OddsTop = hex("7FE6FF"),
	OddsBottom = hex("1F9CF0"),

	-- баннер
	Banner = {
		Height = 112,
		Radius = 9,
		Gap = 7, -- под ним
		Art = { X = 4, Width = 150 },
		Icon = 112,
		Title = { X = 8, Y = 5, Height = 25, Text = 20, Stroke = 2.5 },
		Slogan = { Bottom = 5, Height = 17, Text = 13, Stroke = 2 },
		Right = { X = 178, Right = 7, Top = 6, Bottom = 7 },
		Lines = { Text = 13, Line = 17, Stroke = 1.5, Gap = 8 },
	},
	Tile = {
		Size = 54,
		Gap = 5,
		Radius = 6,
		Border = 2,
		Icon = 42,
		Text = 12,
		Dark = hex("140C30"),
		Transparency = 0.26,
	},
	TileInner = 0.78,
	-- монеты у баннера: x, y, размер, поворот, сжатие по ширине
	Coins = {
		{ 2, 34, 20, -20, 0.6 },
		{ 120, 24, 17, 25, 0.7 },
		{ -3, 68, 15, 10, 1 },
		{ 131, 56, 21, -15, 0.55 },
		{ 14, 16, 12, 0, 1 },
		{ 126, 82, 14, 30, 0.8 },
	},
	CoinSway = { Angle = 9, Speed = 1.7 }, -- покачивание: градусов, радиан в секунду

	-- кнопка с ценой
	Button = {
		Size = Vector2.new(122, 38),
		Radius = 7,
		Text = 19,
		Stroke = 2,
		Icon = 20,
		Gap = 5,
		Long = 14, -- слова вместо цены («See price», «No room»)
		Top = 2, -- светлая черта сверху
		Lip = 4, -- тёмный край снизу
		-- верхний цвет, середина (на Middle высоты), низ, светлая черта, край снизу
		Middle = 0.55,
		Robux = { hex("8BFF5A"), hex("2FCF3A"), hex("17A835"), hex("E2FFD6"), hex("0C7A28") },
		Coins = { hex("FFE95A"), hex("FFB81F"), hex("F59A10"), hex("FFF6B8"), hex("B8640A") },
		Off = { hex("8F93A8"), hex("6C7086"), hex("575B70"), hex("C9CCDA"), hex("3B3E50") },
		Owned = { Fill = hex("0F7A35"), Text = hex("B8FFAC"), Size = 14 },
		Later = { Transparency = 0.9, Text = 0.15 },
		Hover = 1.05,
	},

	-- лестница силы
	Ladder = {
		Height = 158,
		Art = { Width = 134, Top = 31, Icon = 100 }, -- кулак ниже надписи
		Title = { Height = 50, Text = 20 }, -- две строки
		Slogan = 15,
		Steps = { X = 140, Right = 7, Top = 8, Bottom = 9, Gap = 2 },
		Arrow = Vector2.new(9, 18), -- место между карточками и кегль знака «▶» (ширина 0.6, высота 0.48 кегля)
		ArrowUp = 0.12, -- доля кегля: «▶» в Montserrat ниже середины строки
		Radius = 8,
		Icon = 62,
		Mult = { Text = 25, Up = 19, Height = 29, Stroke = 2.5 },
		Button = 36,
		Pad = 3, -- на телефоне «499» и «Куплено» не касаются краёв
		Next = { hex("FFF08A"), hex("FFB81F") },
		NextGlow = { Color = hex("FFF27A"), Spread = 12, Transparency = 0.5 },
		NextWhite = 2.5,
		Own = { hex("4FD062"), hex("157A3A") },
		Pulse = { Amount = 0.025, Speed = 2.4 }, -- следующая ступень пульсирует мягко
	},

	-- карточки: Card — значок слева, Tall — значок сверху
	Gap = 7,
	Card = {
		Height = 88,
		Radius = 9,
		Art = 88,
		Icon = 72,
		Right = 8,
		Name = { Text = 18, Height = 21, Stroke = 2.25 },
		Line = { Text = 12, Height = 15, Stroke = 1.5, Space = 5 },
		Button = 36,
	},
	Tall = {
		Pad = { X = 9, Top = 6, Bottom = 8 },
		Wide = 116, -- значок, две карточки в ряд
		Narrow = 84, -- три в ряд
		Name = { Text = 20, Height = 23, Up = 3 },
		Line = { Text = 12, Height = 15, Top = 2, Space = 5 },
		RaysY = 0.34,
	},
	Rays = { Size = 420, X = 44 }, -- лучи: картинка на столько точек, центр карточки с значком слева
	Tag = { Height = 21, Pad = 8, Text = 13, Radius = 8, Stroke = 1.5 }, -- ярлык «×5» в углу
	Note = { Text = 12.5, Height = 31, Stroke = 1.5 },

	-- страница шансов
	Odds = {
		Pad = 9,
		Row = 44, -- строка кнопок: не меньше зоны нажатия
		Chip = 30,
		Tall = 44, -- условия выстрела: две строки текста с полем не меньше 3 сверху и снизу
		Radius = 7,
		Gap = 6,
		Text = 13,
		Line = 19, -- строка таблицы
		-- Ширина столбцов телефона, точек: имя и числа — Common, Rare, Epic, Legendary, Total. Мерка — сам Roblox на экране
		-- 667×375 (TextService): там буквы шире, чем в браузере, — «Кактусовый кокатрикс» 172, а не 163, «0.049900%» 79, а не
		-- 74. Не влезло имя — Roblox переносит его и прячет второе слово. Вместе — вся таблица (530): от Left до полосы
		-- прокрутки. Обводки соседей не касаются и там, а в браузере между ними не меньше 2.5 (scripts/store/preview.py).
		-- На компьютере лишнее — всем поровну.
		Left = 6,
		Longest = 172, -- самое длинное имя в Roblox, точек
		Name = 174,
		Columns = { 79, 63, 71, 80, 63 },
		Small = 12,
		Even = 0.55, -- прозрачность подложки строк
		Metres = { 0, 100, 200 }, -- за концом карты: Throw.Distance.ExtraMax — 200
		Depths = { { "Start", 0 }, { "Middle", 0.5 }, { "End", 1 } },
		TabOff = hex("4A4766"),
	},

	-- вспышка купленной карточки и строка «что получено»
	Bought = {
		Flash = 0.45,
		Height = 40,
		Bottom = 8,
		Icon = 30,
		Text = 15,
		Time = 4, -- секунд на экране
		Slide = 0.25,
	},

	-- плитка на экране игры (компьютер)
	Hud = {
		Size = Vector2.new(96, 92),
		Right = 42,
		Top = 210,
		Radius = 11,
		White = 2.5,
		Glow = { Color = hex("FFBE3C"), Spread = 14, Transparency = 0.5 },
		Icon = 52,
		IconY = 40,
		Text = 12, -- в Studio буквы шире макета: 13 касались краёв
		TextBottom = 9,
		Lip = 6,
		Price = { X = 10, Y = -13, Height = 24, Text = 13, Rotation = 7, Radius = 6 },
		PriceTop = hex("7DFF5A"),
		PriceBottom = hex("1CAE38"),
		Layer = 3,
	},
	-- «+» у монет внизу слева: видимый кружок и зона касания, px опорного экрана HUD
	Plus = { Size = 30, Touch = 48, Gap = 8, Text = 26 },

	-- VIP (Controllers/VipController): золотое имя и след полёта
	Vip = {
		Gold = hex("FFD23F"),
		Trail = ColorSequence.new(hex("FFE98A"), hex("FFB800")),
		Size = Vector2.new(220, 30),
		Text = 20,
		Up = 1.9, -- стадов над головой
		Wait = 10, -- секунд ждать персонажа
	},
}
