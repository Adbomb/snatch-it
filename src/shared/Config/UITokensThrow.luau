-- Бросок вдаль (D75): строго по записи референса владельца (2026-11-28). Размеры и места — в пикселях кадра
-- 960 × 540 этой записи (UI/ThrowHud и UI/ThrowPanel пересчитывают их по высоте экрана); At — доли экрана.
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
		Value = 26, -- у бегунка: куда долетит без ветра
		ValueGap = 18, -- от бегунка до числа
		Caption = 26, -- «Нажмите, чтобы бросить!»
		CaptionGap = 37, -- от низа шкалы до середины подписи
		Kind = 26, -- заряженный вид: «Turbo 2»
		KindGap = 67, -- от низа шкалы до середины вида: под подписью, левее кнопки прыжка Roblox (check_hud)
		Perfect = 30, -- «Идеально!»
	},
	Bars = 0.107, -- чёрные поля кино, доля высоты экрана каждое
	Flight = {
		Plate = Vector2.new(304, 72),
		PlateTop = 10,
		PlateAlpha = 0.85, -- прозрачность светлой плашки
		Metres = 40, -- пройденные метры (D121)
		MetresAt = 36,
		Small = 20, -- под ними в ряд: ветер и удача
		SmallAt = 72,
		SmallGap = 16,
		WindPlus = Color3.fromHex("8CF29A"), -- попутный ветер — зелёный, встречный — красный
		WindMinus = Color3.fromHex("FF8A78"),
		Band = Color3.fromHex("14324A"),
		BandAlpha = 0.45,
		BandTop = 96,
		BandHeight = 40,
		BandWidth = 0.62, -- доля ширины экрана, края тают
		Zone = 26,
	},
	-- Итог дальности с удара и до конца показа поимки (D121): одна строка под кнопками Roblox — «NEW RECORD!» и
	-- «Power 430 + Shot 45 − Wind 25 = 450 m». At — середина строки; пока на экране «1 из N», она ниже «Удачи!»
	-- (UnderLucky). Min — px экрана: мельче строка, только если не помещается между полями Margin.
	Sum = {
		Size = 20,
		Min = 16,
		At = 24,
		UnderLucky = 65,
		Gap = 14,
		Margin = 14,
		GainAt = 52, -- под строкой — сила за полёт (D131): значок GainIcon и «+580»; с «1 из N» её нет
		GainIcon = 26,
		GainGap = 4,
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
	-- Свет сцены босса (D138): вспышки, контур, молнии, края экрана, заливка в конце — янтарные; красный Boss — только буквы
	BossGlow = Color3.fromHex("FFB23E"),
	-- Второй акт (босс-сюрприз): надпись по центру перед появлением босса.
	Banner = { Text = "SOMETHING ELSE…", Size = 44, At = 250 },
	-- Второй акт всех боссов и «Гроза босса» (D138, D142 п. 17): подписи босса столбцом сбоку — X доли ширины экрана,
	-- места — середины строк (кадр 540, ниже полосы кнопок Roblox); надпись перед боссом — мельче и в нижней трети.
	BossSide = {
		X = 0.18,
		Wide = 1.55, -- ширина строки под шансом — в долях от X (дальше — перенос)
		Kicker = 60,
		Header = 96,
		HeaderSize = 34,
		HeaderWide = 0.28, -- имя не шире этой доли экрана: длинное — мельче; правее 0.32 — морда босса (16:9)
		OneIn = 140,
		Income = 180,
		Banner = 28,
		BannerAt = 440,
		-- Мягкая тёмная подложка под столбцом (владелец 2026-12-31, D142 п. 19): золотое «1 of 100» сливалось с золотым
		-- посохом. Без рамки: Edge — ширина растворяющегося края; Side, Up и Down — запас по бокам текста, над «ZONE BOSS» и
		-- под нижней строкой. Цвет почти чёрный: на тёмном экране подложки не видно.
		Shade = {
			Color = Color3.fromRGB(6, 3, 10),
			Alpha = 0.74,
			Edge = 56,
			Side = 36,
			Up = 44,
			Down = 76, -- и нижнюю половину лучей за числом
			Slice = Rect.new(127, 127, 129, 129), -- середина картинки 256 × 256 (Config/BossFightFx, Glow)
			Fade = 0.25, -- с
		},
	},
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
	-- Надписи боя с псом (D139): точки кадра 960 × 540 (X — от левого или правого края), мельче FightMin px не бывают.
	FightMin = 14,
	BannerFight = { Size = 24, At = 486, Color = Color3.fromHex("FF8F9D") },
	FightClouds = Color3.fromHex("0F2A38"), -- заливка, если перенос к музею из туч не дошёл (D140)
	CaughtFight = { Size = 72, At = 482, Color = Color3.fromHex("FFD23E"), Pop = 1.8, PopTime = 0.35 },
	TitleFight = { -- имя на рёве, слева вверху
		X = 33,
		Name = 2, -- какая строка — имя (влетает)
		Lines = {
			{ At = 69, Size = 15, Color = Color3.fromHex("FFD36A") },
			{ At = 99, Size = 34, Color = Color3.fromHex("FF8A5C") },
			{ At = 136, Size = 22, Color = Color3.fromHex("FFD23E") },
		},
	},
	CardFight = { -- карточка в конце, справа внизу
		X = 30,
		Right = true,
		Name = 1,
		Lines = {
			{ At = 404, Size = 40, Color = Color3.fromHex("FF8A5C") },
			{ At = 438, Size = 20, Color = Color3.fromHex("FFD23E") },
			{ At = 468, Size = 18, Color = Color3.fromHex("FFFFFF") },
		},
		Shadow = { X = 140, At = 430, Size = Vector2.new(660, 190), Color = Color3.fromRGB(24, 14, 40), Alpha = 0.5 },
	},
	Caught = { Text = "CAUGHT!", Size = 64, At = 250, Color = Color3.fromHex("FFE15A") },
	-- Панель у пушки (D121, UI/ThrowPanel): сила в метрах и рекорд, под ними — три кнопки вида Ловибума, выбранная —
	-- зелёная, вида нет в запасе — серая. На касании кнопка не меньше Touch px экрана и стоит над силой, монетами и
	-- таймером (на TouchGap px), текст — не мельче TouchText и TouchInfo px.
	Panel = {
		Button = Vector2.new(124, 34),
		Touch = Vector2.new(104, 50),
		Gap = 8,
		Bottom = 47, -- от низа экрана до кнопок (ПК)
		TouchGap = 8,
		Text = 16,
		TouchText = 18,
		Info = 18, -- «Power 430 m» и рекорд
		TouchInfo = 16,
		InfoGap = 6, -- от кнопок до строки силы
		InfoBetween = 18, -- между силой и рекордом
		AimBottom = 14, -- на шкале кнопок нет: строка силы — у самого низа
		Fill = Color3.fromHex("1B1530"),
		Alpha = 0.3,
		On = Color3.fromHex("2FBF4A"),
		OnAlpha = 0.05,
		Off = Color3.fromHex("5E6675"), -- вида нет в запасе: серая
		OffText = Color3.fromHex("B4BBC8"),
		Record = Color3.fromHex("FFD84A"),
	},
	Flash = Color3.fromHex("FFFFFF"),
	-- вспышки показа (владелец 2026-11-29): не дольше FlashMax с (не вымывают кадр), непрозрачность × FlashAlpha;
	-- цвет — редкости или босса (ThrowHud.FlashTone)
	FlashMax = 0.15,
	FlashAlpha = 0.7,
	Dip = Color3.fromHex("05070C"),
}
