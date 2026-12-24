-- Бросок вдаль (D75): строго по записи референса владельца (2026-11-28). Размеры и места — в пикселях кадра
-- 960 × 540 этой записи (UI/ThrowHud пересчитывает их по высоте экрана); At — доли экрана.
-- Раздел UITokens.Throw (файл свой, чтобы окно правилось отдельно). Ни от чего не зависит.

return {
	Design = 540, -- высота кадра, в котором сняты размеры; единица — экран / Design, но не мельче MinUnit
	MinUnit = 0.4,
	Order = 60, -- DisplayOrder: поверх остального интерфейса
	-- Верх надписей показа — ниже полосы кнопок Roblox (дизайнер 2026-12-02: «Удача!» и заголовок не под кнопками):
	-- вся верхняя стопка сдвигается вниз на полосу (Hud.TopBar / GuiService.TopbarInset) + TopMargin − TopEdge.
	-- TopEdge — самый высокий верх надписей в кадре 540 (подложка полёта, «БОСС ЗОНЫ», «Удача!» на пике всплытия).
	TopMargin = 6,
	TopEdge = 10,
	Scale = {
		At = Vector2.new(0.72, 0.45), -- центр шкалы: правая треть экрана, пушка — в центре кадра (владелец 2026-12-12)
		Size = Vector2.new(70, 310),
		Stroke = 5,
		Marker = Vector2.new(86, 16),
		MarkerFill = Color3.fromHex("F4F4F4"),
		MarkerEdge = Color3.fromHex("5A5A5A"),
		Ticks = 5,
		Top = Color3.fromHex("9AD98A"), -- сверху вниз: светло-зелёный, жёлто-зелёный, оранжевый, красный
		High = Color3.fromHex("C2DD80"),
		Mid = Color3.fromHex("F0BE78"),
		Low = Color3.fromHex("E8533C"),
		Value = 26, -- число у бегунка
		ValueGap = 18, -- от бегунка до числа
		Caption = 26, -- «Нажмите, чтобы бросить!»
		CaptionGap = 37, -- от низа шкалы до середины подписи
		Perfect = 30, -- «Идеально!»
	},
	Bars = 0.107, -- чёрные поля кино, доля высоты экрана каждое
	Flight = {
		Plate = Vector2.new(304, 72),
		PlateTop = 10,
		PlateAlpha = 0.85, -- прозрачность светлой плашки
		Luck = 40,
		LuckAt = 36,
		Word = 14,
		WordAt = 72,
		Band = Color3.fromHex("14324A"),
		BandAlpha = 0.45,
		BandTop = 96,
		BandHeight = 40,
		BandWidth = 0.62, -- доля ширины экрана, края тают
		Zone = 26,
	},
	Reveal = {
		OneIn = 36, -- «1 из N» — золотом и крупнее (владелец 2026-11-28)
		OneInAt = 104,
		Lucky = 26,
		LuckyAt = 33,
		Rays = Color3.fromHex("FF4458"),
		RaysSize = 200,
		Name = 30,
		NameAt = 440,
		From = 100, -- «1 из N» показывается только от 1 из 100 (решение владельца 2026-11-28)
		ClearGap = 10, -- запас между нижним краем надписей сверху и верхом существа (ThrowHud.TopClear), px
		Grow = 0.7, -- чем реже — тем крупнее: до × (1 + Grow) у 1 из 100 000 и реже
		-- насыщенное золото (владелец 2026-11-28: не кремовое): градиент сверху вниз и тёмная обводка того же тона
		Gold = Color3.fromHex("FFD84A"),
		Hot = Color3.fromHex("F59A0C"),
		GoldStroke = Color3.fromHex("462200"),
		-- Сцена D79: слои раскрытия после удара, с — плашки редкостей, имя, «1 из N» (у ступени с Roll имя и «1 из N»
		-- уже показаны счётом до удара)
		Stagger = { Plates = 0.08, Name = 0.22, OneIn = 0.36 },
	},
	Vignette = 0.62, -- затемнение краёв экрана на полном шоу (непрозрачность у самого края); прежний показ
	-- Сцена D79: края экрана по ступени (непрозрачность у края; заменит Vignette, когда показ перейдёт на D79), у
	-- эпичной — пульс ± VignettePulse в такт шагам; VignetteTint — доля цвета ступени против чёрного.
	VignetteTier = { Common = 0.1, Rare = 0.25, Epic = 0.45, Boss = 0.6 },
	VignettePulse = { Common = 0, Rare = 0, Epic = 0.05, Boss = 0 },
	VignettePulseFade = 0.5, -- без нового шага пульс гаснет за столько шагов
	VignetteTint = 0.6,
	-- Бег глазами (World/CapturePov, UITokens.Throw.PovVignette) — края экрана ступенями, как в образце владельца (видео 2026-11-29, 54–58 с; замер
	-- яркости по расстоянию от середины, доля полуширины экрана → яркость против середины): до 0.65 — без изменений,
	-- дальше — кольцо за кольцом темнее (по 1 кольцу на ступень).
	PovVignette = {
		{ 0.70, 0.985 },
		{ 0.75, 0.955 },
		{ 0.80, 0.91 },
		{ 0.85, 0.84 },
		{ 0.90, 0.78 },
		{ 0.95, 0.68 },
		{ 1.00, 0.64 },
		{ 1.05, 0.54 },
		{ 1.10, 0.50 },
	},
	-- Полноэкранная вспышка — не чаще раза в столько секунд (безопасность для глаз, WCAG 2.3.1); чаще — вспышка только
	-- по краям экрана (ThrowHud.Flash). Вспышек сцены D79 — не больше FlashPerSecond в любую секунду, сверх — импульс
	-- яркости (World/CaptureGrade).
	FlashFullEvery = 1,
	FlashPerSecond = 3,
	-- Экран выпадения (владелец 2026-11-28, этажи сняты D101 шаг 4): «1 из N»; внизу — редкость особи, имя, доход с
	-- монетой; «Новое!» — значок у имени, а не кнопка.
	-- Заголовок карточки — только у босса (заголовки и плашки этажей D74 сняты, D101 шаг 4). Кикер — строка над
	-- заголовком («БОСС ЗОНЫ»).
	Header = {
		At = 56,
		Size = 46, -- заголовок по умолчанию
		PillText = 22,
		Kicker = 20,
		KickerAt = 20,
		Boss = 48, -- имя босса во втором акте
	},
	RarityStroke = { -- обводка плашки редкости существа (край вкладки Stud-UI)
		Common = Color3.fromHex("282A30"),
		Rare = Color3.fromHex("041E46"),
		Epic = Color3.fromHex("220446"),
		Legendary = Color3.fromHex("462200"),
		Secret = Color3.fromHex("080414"),
	},
	Boss = { top = Color3.fromHex("FF9AB0"), bottom = Color3.fromHex("EE2F57"), stroke = Color3.fromHex("3C000E") },
	-- Второй акт (босс-сюрприз): надпись по центру перед появлением босса.
	Banner = { Text = "SOMETHING ELSE…", Size = 44, At = 250 },
	Card = {
		-- Две плашки редкостей: [ЭПИЧЕСКИЙ] [АЛМАЗНЫЙ ЭТАЖ]; текст не мельче PillMin пикселей экрана (телефон, Stud-UI).
		Pill = 20,
		PillMin = 12,
		PillPad = Vector2.new(12, 4),
		PillGap = 10,
		SubAt = 404,
		Name = 28,
		NameAt = 440,
		Income = 26,
		IncomeAt = 480,
		Coin = 26, -- иконка монеты слева от дохода
		NameColor = Color3.fromHex("FFFFFF"),
		IncomeColor = Color3.fromHex("FFE15A"),
		Badge = 13, -- значок у имени: маленький, наклонён, без обводки-кнопки; стоит за правым краем имени
		BadgePad = Vector2.new(8, 3),
		BadgeGap = 12,
		BadgeTurn = -10,
		BadgeNew = Color3.fromHex("FFD23A"),
		BadgeHave = Color3.fromHex("B8BCC6"),
		BadgeSold = Color3.fromHex("F59E3A"),
		BadgeText = Color3.fromHex("3A2A00"),
	},
	Caught = { Text = "CAUGHT!", Size = 64, At = 250, Color = Color3.fromHex("FFE15A") },
	-- Панель выбора вида Ловибума у края обрыва (решение владельца 2026-11-28; в записи референса её нет):
	-- три плашки внизу по центру, выбранная — зелёная.
	Kinds = {
		Size = Vector2.new(124, 34),
		Gap = 8,
		Bottom = 64, -- от низа экрана до середины плашек
		Text = 16,
		Fill = Color3.fromHex("1B1530"),
		Alpha = 0.3,
		On = Color3.fromHex("2FBF4A"),
		Empty = Color3.fromHex("8E98A8"), -- текст вида, которого нет в запасе
	},
	Flash = Color3.fromHex("FFFFFF"),
	-- вспышки показа (владелец 2026-11-29): не дольше FlashMax с (не вымывают кадр), непрозрачность × FlashAlpha;
	-- цвет — редкости или босса (ThrowHud.FlashTone)
	FlashMax = 0.15,
	FlashAlpha = 0.7,
	Dip = Color3.fromHex("05070C"),
}
