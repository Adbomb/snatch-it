-- Окно «Магазин» Ловибумов (D55, D121; Stud-UI). Окно — по экрану, как «Инвентарь»: наибольшее Window, на маленьком
-- экране — по экрану без Margin, не меньше MinWindow; на касании масштаб не меньше PhoneScale, кнопки не ниже
-- MinTouch px. Две карточки (Turbo и Mega), под ними строка «Boom — free, always», монеты и кнопка «Odds»; таблица
-- шансов (UI/ShopOdds) раскрывается на месте карточек. Размеры — px опорного экрана (масштаб — StudMotion), размеры
-- текста *Text — наибольшие, px экрана. Раздел UITokens.Shop (файл свой, чтобы окно правилось отдельно). Ни от чего
-- не зависит.

return {
	Window = Vector2.new(980, 600),
	MinWindow = Vector2.new(700, 380),
	Margin = 16,
	PhoneScale = 0.78,
	MinTouch = 52,
	Header = "green", -- как кнопка «Магазин»
	Pad = 14,
	PadCompact = 8, -- внутри карточки телефона
	Gap = 12, -- между карточками и до нижней строки
	CompactHeight = 470, -- окно ниже — раскладка телефона: фигурка слева, текст и «Купить» справа
	Button = 52, -- высота кнопок (на касании — не меньше MinTouch / масштаб)
	Pack = 58, -- ширина наклейки «×3» перед «Купить»
	PackGap = 8,
	PackText = 32,
	PackColor = Color3.fromHex("FFD23F"), -- жёлтая наклейка (Stud-UI: акцент)
	BuyText = 28,
	OddsButton = 160, -- ширина кнопки «Odds» / «Back»
	-- строки карточки: высота на ПК и доля места над «Купить» на телефоне (там эффект — в две строки)
	Lines = {
		Name = { Height = 38, Share = 0.24, Text = 36 },
		Effect = { Height = 28, Share = 0.36, Text = 23 },
		Stock = { Height = 27, Share = 0.2, Text = 23 },
		Price = { Height = 27, Share = 0.2, Text = 23 },
	},
	LinesGap = 4, -- телефон: от строк до «Купить»
	StageShare = 0.34, -- телефон: сторона фигурки — эта доля ширины карточки
	FreeText = 26, -- «Boom — free, always»
	CoinsText = 22,
	MinText = 12, -- мельче текст не сжимается
	Turn = 0.35, -- оборотов превью в секунду
	KindColor = {
		Boom = Color3.fromHex("FFC21A"),
		Turbo = Color3.fromHex("5AC8FF"),
		Mega = Color3.fromHex("C482FF"),
		Omega = Color3.fromHex("FF5C8A"),
	},
	BuyWait = 1.5, -- секунд: после «Купить» ждём ответа сервера, повторное нажатие не шлём
	-- таблица шансов: Zones — ширина столбца «Zones»; Columns — доли ширины группы под Обычный, Редкий, Эпический,
	-- Легендарный (по длине слова); GroupHead, RarityHead — высота двух строк шапки, не больше HeadShare высоты таблицы
	-- каждая; *Text здесь — доли ширины группы: все ячейки одного размера, и длинное слово помещается на любом экране
	Odds = {
		Zones = 84,
		Columns = { 0.23, 0.185, 0.255, 0.33 },
		Gap = 6, -- между столбцами «Boom, Turbo» и «Mega»
		RowGap = 5,
		CellPad = 3, -- отступ текста от края ячейки
		GroupHead = 44,
		RarityHead = 34,
		HeadShare = 0.15,
		GroupText = 0.065,
		RarityText = 0.047,
		ZonesText = 0.052,
		NumberText = 0.06,
	},
}
