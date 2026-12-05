-- Каньоны зон 1–4 «Свалка I–IV» по видео владельца (docs/LEVELS_VIDEO_SPEC.md, замеры 2026-12-03): только данные —
-- масштаб k, клетка и тона пола, профиль ярусов (tiers), кладка стен, дыры, накладки, верхний слой и подтёки, растения,
-- кадр для сравнения (зоны 5–12 — модули World/CanyonZones/Zone<N>, замеры snatch-it-review/work/levels_video/
-- zone<N>/SPEC.md). Числа — из разделов §1–§4 спецификации (X — от оси, высоты — от верха пола зоны, z — от входа в
-- зону вглубь); цвета — цели кадра (§0.3), с них начинается калибровка. Строит World/Models/Canyon (стены, пол, слой),
-- World/Models/CanyonPlants (растения). Тема ищется по НОМЕРУ зоны (TrackThemes.Canyon).
-- Зависит от World/CanyonZones/Zone5…12.

export type Range = { number } -- { от, до } (или { от, мода, до } у распределений)

export type Tier = {
	face: number, -- X грани яруса
	top: number, -- верх яруса (вместе со слоем) над полом зоны
	layer: number, -- толщина верхнего слоя (0 — слоя нет, верх — порода)
	detail: boolean?, -- кладка с тонами и дырами-углублениями; иначе — один брусок среднего тона (дальние ярусы)
	drips: string?, -- вид подтёков с кромки (ключ layer.drips); nil — без подтёков
	bumps: boolean?, -- кочки на верхнем слое
	-- кладка тонами (ряды, полосы) без дыр и накладок — дальний ярус с рисунком стены в бюджете Part-версии (зоны 6, 7);
	-- только вместе с detail
	lite: boolean?,
}

export type DripStyle = {
	len: Range, -- длина ниже слоя: { мин, медиана, макс }
	width: Range, -- ширина: { мин, медиана, макс }
	gap: Range, -- промежуток: { мин, медиана, макс } (медиану подгоняет генератор под долю cover)
	quant: number, -- шаг ступенек (кратно блоку)
	cover: number, -- доля длины кромки под подтёками (правило §1.4, проверка Lune ±0.06)
	steps: number?, -- доля подтёков из двух столбиков разной длины (ступенька)
	alternate: boolean?, -- длины чередуются: короткий, длинный (§2.4)
}

export type Plant = {
	model: string, -- строитель World/Models/CanyonPlants
	at: string | number, -- "foot" — пол; 1, 2, 3… — верх яруса с этим номером (p.lift — ещё выше)
	x: number | Range, -- X центра основания (от оси, для обеих сторон)
	z: { number }, -- места вдоль зоны от входа
	side: string, -- "both" | "left" (−X) | "right" (+X)
	zRight: { number }?, -- у "both": свои места справа (иначе те же)
	p: { [string]: any }, -- размеры и цвета модели
}

export type Theme = {
	zone: number,
	name: string,
	video: string, -- каньон видео (snatch-it-review/work/levels_video/ZONE_MAP.md)
	k: number, -- масштаб: 80 / ширина каньона видео у подножия
	seed: number,
	pieces: boolean?, -- D88 п.2: меши по кускам карты (CanyonMeshes.Pieces), у копии хвоста — средний кусок
	cell: number, -- клетка пола, н (столбцы от оси, ряды от входа)
	floor: { string }, -- тон 1 (клетка у входа на оси), тон 2
	-- X шва клеток пола поперёк (зоны 11, 12: в видео шов не на ±cell/2); nil — клетка на оси. Тон 1 у входа — у клетки,
	-- в которой ось (у шва на оси — справа от неё)
	cellSeam: number?,
	free: number, -- свободный пол ±, н (растения не ближе)
	tiers: { Tier },
	wall: {
		bond: string, -- rows | strata | bands | full
		tones: { string },
		shares: { number }?,
		row: number?, -- высота ряда (rows, strata, full)
		len: { Range }?, -- длины блоков ряда (несколько групп — поровну)
		quant: number?, -- шаг длины блока
		cycle: { string }?, -- full: тона рядов снизу вверх по кругу
		bottom: string?, -- full: нижний ряд у пола
		bands: { { number | string } }?, -- bands: { низ, верх, тон } от видимого низа яруса
		depth: number, -- глубина кладки = глубина дыр-углублений
		plain: string?, -- тон дальних ярусов (иначе — средний по долям)
		edgeBands: { number }?, -- светлые полосы-кромки пластов (накладки), высоты от пола
		edgeBand: number?, -- их высота
		edgeDrips: string?, -- подтёки с полос-кромок (ключ layer.drips); nil — без подтёков
		variant: string?, -- MaterialVariant стен Part-версии (иначе LegoSquaresDeep; D85 — зона 2 LegoSquares)
		-- bands: волнистые границы полос (зона 7) — граница по длине ступенями len, сдвиг до ±amp (шаг amp / 2); сдвиг —
		-- брусок тона соседней полосы перед гранью на ToneOut (как выступающие блоки кладки rows)
		wave: { amp: number, len: Range }?,
	},
	holes: {
		size: { number }, -- ширина × высота
		alt: { number }?, -- вторая форма { ширина, высота, доля }
		hRange: Range?, -- высота дыры от … до (иначе size[2])
		wRange: Range?,
		per100: Range, -- дыр на 100 н² грани { от, до }
		color: string,
	},
	patches: {
		w: Range,
		h: Range,
		perSide: number?, -- на сторону зоны на каждый ярус с кладкой
		per100: number?, -- или плотность на 100 н²
		tiers: { number }?, -- только на этих ярусах (иначе — на всех с кладкой)
		band: number?, -- только в полосе этой высоты под подтёками (иначе — по всей грани)
		color: string,
		tee: number?, -- доля «Т» (полоса + выступ 1.3 × 0.7)
	},
	layer: {
		color: string,
		lit: string,
		bumps: { size: number, h: Range, every: number, color: string }?,
		drips: { [string]: DripStyle },
	},
	-- трава у подножия: полоса width × height у грани, кочки у растений с p.tuft (внутренний край tuft, высота tuftH);
	-- jag — внутренний край полосы ступенями (зона 9: ковёр листьев): куски длиной jag × 1…3, край ± jag
	grass: { width: number, height: number, color: string, tuft: Range, tuftH: number, jag: number? }?,
	-- вертикальные бруски мха на грани яруса 1 у подножия (зона 10): perSide на сторону зоны, ширина w вдоль стены,
	-- высота h, низ base над полом; накладки, как patches (lit — замер освещённой стороны, для калибровки)
	bars: { w: number, h: Range, base: Range, perSide: number, color: string, lit: string? }?,
	plants: { Plant },
	-- свои строители растений зоны (зоны 5–12, модуль World/CanyonZones/Zone<N>): имя модели → функция, как в
	-- World/Models/CanyonPlants (ищется сначала там, потом здесь)
	plantModels: { [string]: (any, any, any) -> { any } }?,
	-- хвост длинной зоны (D83 п.10, Canyon.Tail): ряд шаров-крон дальнего силуэта на верху ярусов at (по кругу)
	tail: {
		crowns: { string }, -- цвета шаров (как кроны и кусты темы)
		size: Range, -- диаметр шара
		inset: Range, -- центр шара от грани яруса вглубь
		at: { number }, -- номера ярусов
		haze: string, -- цвет дали (замер конца каньона в кадре видео): к нему тянутся цвета силуэта по расстоянию
		-- купол-холм в конце (зона 10): шар диаметром d на оси сразу за перемычкой, центр на y над полом
		dome: { d: number, y: number, color: string }?,
	}?,
	camera: {
		x: number,
		y: number, -- над полом
		yaw: number, -- градусы: + влево (к −X), − вправо (к +X)
		pitch: number, -- градусы: + вверх
		fov: number,
		z: number, -- место камеры от входа зоны (карта)
		zLong: number, -- то же в длинной зоне (от её входа)
		note: string,
	},
}

local CanyonThemes = {}

-- Общие числа построения (вид, не баланс).
CanyonThemes.Build = {
	Overhang = 0.2, -- слой и подтёки выступают над гранью (D36: ≥ 0.1)
	PatchOut = 0.15, -- накладки на грани — толщина перед гранью
	ToneOut = 0.1, -- кладка rows/strata: блоки не главного тона выступают перед полосой главного (меньше деталей)
	EndReach = 24, -- подтёки торцов — только до стольких от грани яруса (дальше по плато — слой без подтёков)
	EndPlate = 0.1, -- облицовка торца яруса на границе зон
	EndLip = 0.25, -- слой и подтёки над торцом
	Margin = 0.5, -- от торцов зоны до подтёков, дыр и кочек
	Sink = 0.5, -- низ стен ниже низа земли трассы (Heights.Track − 2): без совпадающих граней с ней
	PartBudget = 1300, -- деталей на зону в Part-версии (меши — §5: 47–169); проверка Lune
	MeshBudget = 200, -- деталей на зону, когда меши стен загружены
	Threshold = 0.5, -- подтёк — ниже низа плиты не меньше чем на полблока (§1.4)
	Percentile = 0.15, -- низ плиты — 15-й процентиль низа зелёного по кромке (§1.4)
	-- Пол зон 1–4 (D82 п.4): квадраты без шашки 4 × 4 — клетку пола даёт только cell и тона floor (Config/Textures)
	FloorVariant = "LegoSquaresCanyon",
}

-- Режим «длинная зона» для листа сравнения (§8 п.4): вид зоны N повторён Copies раз, вне острова (вода до ±1500).
-- За последней копией — хвост (D83 п.10, Canyon.BuildTail): каньон не обрывается, стены и растения уходят в дымку.
CanyonThemes.Long = {
	Origin = 2200,
	Copies = 5,
	TailCopies = 1, -- копий зоны сразу за концом (меши стен и растений) — без столкновений и теней
	TailFar = 720, -- конец дальнего силуэта от входа длинной зоны, н
	TailCrowns = 8, -- шаров-крон на сторону в дальнем силуэте
	TailSit = 0.3, -- центр шара-кроны над верхом яруса, доля диаметра (низ шара утоплен в плато)
	TailRecess = 0.15, -- бруски силуэта глубже граней ярусов (D36: грани не совпадают)
	TailSink = 0.08, -- плита пола силуэта ниже пола зоны (D36)
	TailBend = 2, -- толщина дальней перемычки (конец силуэта: под горизонтом нет пустоты)
	TailBudget = 400, -- деталей на весь хвост при мешах (проверка Lune; у зоны 2 — 17 ярусов × 3 отрезка дымки)
	-- воздушная перспектива силуэта: длина делится на отрезки, цвет каждого — доля пути к theme.tail.haze (дымка
	-- Atmosphere на 700 н слабая, а плотнее — синит ближние стены, D82); перемычка в конце — TailHazeEnd
	TailHaze = { 0.3, 0.55, 0.75 },
	TailHazeEnd = 0.88,
	-- конец настоящей трассы (D84 п.5): за последней зоной карты, если она каньон, — такой же хвост; длина силуэта от
	-- конца последней зоны (как у длинной зоны: TailFar минус Copies зон)
	TrackEndFar = 480,
}

local Z1_BLOCK = 1.43
local Z3_BLOCK = 4 / 3

CanyonThemes.Zones = {
	-- §1: C01 «зелёный лес», k = 1.43
	[1] = {
		zone = 1,
		name = "Свалка I",
		video = "C01",
		k = 1.43,
		seed = 101,
		cell = 17.1,
		floor = { "B0CD1F", "83C607" }, -- D82: калибровка по f0124 (× 0.925)
		free = 30,
		tiers = {
			-- слой 3.4 (D84 п.7: сплошная полоса кромки A в кадре видео 3.34–4.12, медиана 3.57; у нас при 3.8 — 3.95–4.03)
			{ face = 40, top = 40, layer = 3.4, detail = true, drips = "edge", bumps = true }, -- стена 1, плита A
			{ face = 55.7, top = 75.7, layer = 3.4, detail = true, drips = "edge", bumps = true }, -- стена 2, плита B
			{ face = 128.6, top = 179.4, layer = 3.4, drips = "edge", bumps = true }, -- дальний холм, плита C
		},
		wall = {
			bond = "rows",
			tones = { "471C01", "2A0B00" },
			shares = { 0.45, 0.55 },
			row = Z1_BLOCK,
			len = { { Z1_BLOCK, 4 * Z1_BLOCK } },
			quant = Z1_BLOCK,
			depth = Z1_BLOCK,
		},
		holes = {
			size = { Z1_BLOCK, Z1_BLOCK },
			alt = { 2 * Z1_BLOCK, Z1_BLOCK, 0.15 }, -- изредка 2 × 1 блок
			per100 = { 2.1, 2.8 }, -- 2.45 ± 15 %
			color = "1D0200",
		},
		patches = { w = { 2.86, 7.15 }, h = { 1.43, 4.29 }, perSide = 1, color = "1F8A05" },
		layer = {
			color = "1F8A05", -- D82: калибровка по f0124 (было 076100 / 0A7D00)
			lit = "34A709",
			bumps = { size = Z1_BLOCK, h = { Z1_BLOCK, Z1_BLOCK }, every = 7, color = "34A709" },
			drips = {
				-- D84 п.7 (кадр видео против нашего, кромка A): доля 0.655 в кадре = цель 0.58 (у нас кадр даёт +0.09),
				-- выемки шире (медиана в кадре 1.4–3.4), свес короче (медиана 1.7–2.1)
				edge = {
					len = { 1.43, 2.15, 3.58 },
					width = { 1.43, 3.3, 5.0 },
					gap = { 0.72, 2.15, 5.72 },
					quant = Z1_BLOCK / 2,
					cover = 0.58,
					steps = 0.3,
				},
			},
		},
		grass = { width = 1.8, height = 0.2, color = "084A00", tuft = { 30.5, 33 }, tuftH = 0.6 },
		plants = {
			{
				model = "DiscTree",
				at = "foot",
				x = { 34.3, 38.6 },
				-- D84 п.7 (замер f0124 2026-12-05): шаг 7–10 в (12.3 н), крона 6.3 в с поправкой на глубину (9.0 н),
				-- просвет ≈ 3 — отдельные деревья (было шаг 9.6 при кроне до 11.9 — сплошная лента)
				z = { 6, 18, 30, 42 },
				side = "both",
				p = {
					trunkH = { 8.6, 10.7 },
					crownH = { 9.7, 10.9 },
					crown = { 8.4, 9.4 },
					topW = 5.8,
					trunkW = 3.6,
					rings = { pitch = 1.8, ridge = 1.3 },
					colors = {
						crown = "2A9006",
						crown2 = "248205",
						trunk = "240300",
						ridge = "4A0E00",
						groove = "220100",
					},
					tuft = true,
				},
			},
			-- D84 п.7: уступ 1 — f0124 деревья на Z ≈ 70 (справа), 81 и 117 в (слева), на Z 35–70 ни одного: шаг 36–46 в
			-- (51–66 н) длиннее зоны → 1 на сторону, вразбежку (как PLACE canyon_plants.py: справа 14, слева 48 − 14)
			{
				model = "DiscTree",
				at = 1,
				x = { 47, 49 },
				z = { 34 },
				zRight = { 14 },
				side = "both",
				p = {
					trunkH = { 8.6, 10.7 },
					crownH = { 9.7, 10.9 },
					crown = { 8.4, 9.4 },
					topW = 5.8,
					trunkW = 3.6,
					colors = { crown = "2A9006", crown2 = "248205", trunk = "240300" },
				},
			},
			{
				model = "DiscTree",
				at = 2,
				x = { 61, 65 },
				-- терраса и холм: шаг по кадрам не замерить (вид сверху f0055/f0688 — деревья по одному, промежутки в
				-- 1–3 кроны) → 2 на сторону, шаг 24 (D84 п.7)
				z = { 16, 40 },
				zRight = { 8, 32 },
				side = "both",
				p = {
					trunkH = { 8.6, 10.7 },
					crownH = { 9.7, 10.9 },
					crown = { 8.4, 9.4 },
					topW = 5.8,
					trunkW = 3.6,
					colors = { crown = "2A9006", crown2 = "248205", trunk = "240300" },
				},
			},
			{
				model = "DiscTree",
				at = 3,
				x = { 134, 138 },
				z = { 12, 36 }, -- D84 п.7: 2 на сторону, шаг 24, как на террасе
				side = "both",
				p = {
					trunkH = { 8.6, 10.7 },
					crownH = { 9.7, 10.9 },
					crown = { 8.4, 9.4 },
					topW = 5.8,
					trunkW = 3.6,
					colors = { crown = "2A9006", crown2 = "248205", trunk = "240300" },
				},
			},
			{
				model = "FlowerBush",
				at = "foot",
				-- X куста в §1.5 (31.4) — по видимому переднему краю: центром 31.4 куст 12.9 заходил на свободный пол ±30
				-- и закрывал вид сбоку у стены (запись D80). Центр 33.4: задний край большого куста 39.85 — ещё перед
				-- выступом кладки стены (39.9), без совпадающих граней; передний край ≈ 27 (Blender-набор — 34.5–35, там
				-- куст входит в стену-меш)
				x = 33.4,
				z = { 14, 33.5 },
				side = "both",
				p = {
					sizes = { { 11.1, 7.1 }, { 12.9, 8.1 } },
					block = Z1_BLOCK,
					colors = { leaf = "178100", flower = "B73A69" },
				},
			},
			{
				model = "Daisies",
				at = "foot",
				x = { 32.9, 35.7 },
				z = { 11, 29.5 }, -- как PLACE canyon_plants.py (D84 п.7: у стволов нового шага 12)
				side = "both",
				p = {
					height = { 3.9, 4.6 },
					width = { 5.1, 6.1 },
					head = Z1_BLOCK,
					center = { 1.3, 0.65 },
					colors = { head = "B7BDB5", stem = "064200", center = "9D8A0A" },
				},
			},
			{
				model = "LanternPost",
				at = "foot",
				x = 31.4,
				z = { 7, 40.6 },
				side = "both",
				p = {
					height = { 8.1, 8.4 },
					pole = Z1_BLOCK,
					stripe = 0.71,
					lantern = { 2.3, 2.6 },
					base = { 3.3, 0.7 },
					window = { 0.5, 1.2 },
					knob = { 0.7, 0.55 },
					colors = {
						red = "801306",
						white = "E8E8E8",
						lantern = "1D293F",
						window = "839823",
						knob = "7F740D",
						base = "1A1A22",
					},
				},
			},
		},
		tail = {
			crowns = { "2A9006", "248205" },
			size = { 9, 12 },
			inset = { 5, 8 },
			at = { 1, 2, 3 },
			haze = "A8D8A8", -- f0124: даль 9EEE9B (пол), дальняя стена 64645A
		},
		camera = {
			x = 0,
			y = 20,
			yaw = 0,
			pitch = -3.1,
			fov = 70,
			z = 7 - 51.4, -- ближняя пара столбиков на 51.4 впереди (§1.8)
			zLong = 48 + 7 - 51.4,
			note = "f0124: ближняя пара столбиков 51.4, следующая 82.9 (у нас 85: зона 48)",
		},
	} :: Theme,

	-- §2: C05 «пустыня», k = 1.384
	[2] = {
		zone = 2,
		name = "Свалка II",
		video = "C05",
		k = 1.384,
		seed = 202,
		cell = 16.6,
		-- D87 п.5: синий +13 под насыщенность 0.3 (было D2D080 / BBAD5A)
		floor = { "CFD08D", "B8AD67" }, -- D82 п.4: соседние клетки f0296 (тёмная / светлая 0.844); D82 п.2: калибровка под свет зоны
		free = 25,
		tiers = {
			-- нижняя стена 40 → 41.4: отступы по 0.45 (§2.2) на кромках 11.5, 29.1, 33.2 — как меши canyon_kit.py
			{ face = 40, top = 11.5, layer = 1.5, detail = true, drips = "strata" },
			{ face = 40.45, top = 29.1, layer = 1.5, detail = true, drips = "strata" },
			{ face = 40.9, top = 33.2, layer = 1.5, detail = true, drips = "strata" },
			{ face = 41.4, top = 40, layer = 2.0, detail = true, drips = "ledge" }, -- уступ 1 до 47
			-- средняя стена: 9 пластов по 4.15, отступ 1.0 (склон ≈ 70°)
			{ face = 47, top = 44.15, layer = 0.8 },
			{ face = 48, top = 48.3, layer = 0.8 },
			{ face = 49, top = 52.45, layer = 0.8 },
			{ face = 50, top = 56.6, layer = 0.8 },
			{ face = 51, top = 60.75, layer = 1.6 }, -- кромки 60–65 сильнее
			{ face = 52, top = 64.9, layer = 1.6 },
			{ face = 53, top = 69.05, layer = 0.8 },
			{ face = 54, top = 73.2, layer = 1.6 }, -- кромка 73
			{ face = 55, top = 77.35, layer = 0.8 },
			{ face = 56, top = 82, layer = 2.0, drips = "ledge" }, -- уступ 2 до 69
			-- верхняя стена 69 → 72, кромка каньона 108
			{ face = 69, top = 90.7, layer = 0.8 },
			{ face = 70.5, top = 99.3, layer = 0.8 },
			{ face = 72, top = 108, layer = 2.0, drips = "ledge" },
		},
		wall = {
			bond = "strata",
			-- D84 п.7: оранжевые, как меши canyon_kit.py (кадр видео: оттенок нижней стены 15–16°, у нас был 11°;
			-- было 9E1000 / 820500 / 660100)
			tones = { "5B0E00", "540B00", "470700" }, -- D87 п.5: под тёплую дымку (было 982900 / 8C1F00 / 771300; ±16 к видео)
			shares = { 0.25, 0.45, 0.30 },
			row = 4.15,
			len = { { 2.4, 3.2 }, { 4.7, 5.7 } },
			quant = 0.1,
			depth = 0.7,
			plain = "972100", -- верх средней стены: средний по долям тон × 1.12, как было (D84 п.7; было 901400)
			edgeBands = { 9.1, 13.7, 16.5, 18.4, 21.2, 25.5 }, -- кромки пластов без отступа (33.2 — отступ, ярус 3)
			edgeBand = 0.8,
			edgeDrips = "strata", -- подтёки с кромок пластов (§2.4, строка «Пласты»)
			variant = "LegoSquares", -- D85: мелкие пупырышки (исключение из D36 для стен каньонов), как меши
		},
		holes = { size = { 0.7, 0.7 }, per100 = { 0.9, 1.8 }, color = "240200" },
		-- песочные блоки: 1–2 на сторону зоны (§2.3) — по одному на ярусах 1 и 2 нижней стены
		patches = { w = { 2.8, 4.2 }, h = { 1.4, 1.4 }, perSide = 1, tiers = { 1, 2 }, color = "B05510" },
		layer = {
			-- D85: кромка светлее и желтее тонов, как в видео (§3: кромка 963600 при грани 7D2100 — ×1.2 по R, ×1.6 по G,
			-- через поправку кадра canyon_kit.py); было 8C2900 (D84 п.7), 982800
			color = "640D00", -- D87 п.5: под тёплую дымку (D85: A62600)
			lit = "C55307",
			drips = {
				ledge = { -- от кромки 4.7–5.4 (3.6–7.3) минус полоса 2.0; ширина 1.4–2.1; шаг 4.6–5.8
					len = { 1.6, 3.0, 5.3 },
					width = { 1.4, 1.75, 2.1 },
					gap = { 2.0, 3.4, 4.4 },
					quant = 0.1,
					cover = 0.34,
					alternate = true,
				},
				strata = { -- от кромки 3.7–4.2 (до 4.8) минус полоса 1.5; ширина 0.8–1.7; шаг 3.7–4.3
					len = { 1.8, 2.4, 3.3 },
					width = { 0.8, 1.25, 1.7 },
					gap = { 2.0, 2.75, 3.5 },
					quant = 0.1,
					cover = 0.31,
					alternate = true,
				},
			},
		},
		plants = {
			{
				model = "Mesa",
				at = "foot",
				x = 25.9,
				z = { 30 },
				side = "right",
				p = {
					tiers = { 3.6, 3.6, 2.6 },
					slab = 0.5,
					depth = 11,
					length = 15.2,
					setback = { 0.9, 1.6 },
					colors = { a = "822401", b = "9E3E07", seam = "631700", top = "A67D30", top2 = "9A500B" },
				},
			},
			{
				model = "Mesa",
				at = "foot",
				x = 25.9,
				z = { 14 },
				side = "left",
				p = {
					tiers = { 1.9, 1.9, 1.9 },
					slab = 0.4,
					depth = 8,
					length = 9,
					setback = { 0.5, 1.0 },
					colors = { a = "822401", b = "9E3E07", seam = "631700", top = "A67D30", top2 = "9A500B" },
				},
			},
			{
				model = "Saguaro",
				at = "foot",
				x = 38,
				z = { 40 },
				zRight = { 8 },
				side = "both",
				p = {
					height = 13.4,
					width = 7.6,
					trunk = 3.0,
					arms = { 4.0, 10.2 },
					colors = { trunk = "295301", arm = "265D01", flower = "AE2947", spine = "E8E8E0" },
				},
			},
			{
				model = "Saguaro",
				at = 4, -- уступ 1
				x = 45,
				z = { 34 },
				zRight = { 12 },
				side = "both",
				p = {
					height = 15.0,
					width = 9.3,
					trunk = 3.7,
					arms = { 5.7, 13.4 },
					colors = { trunk = "295301", arm = "265D01", flower = "9C2F26", spine = "E8E8E0" },
				},
			},
			{
				model = "Saguaro",
				at = "foot",
				x = 30,
				z = { 28 },
				side = "left",
				p = {
					height = 9.3,
					width = 6.2,
					trunk = 2.4,
					arms = { 3.0, 6.5 },
					colors = { trunk = "295301", arm = "265D01", flower = "AE2947", spine = "E8E8E0" },
				},
			},
			{
				model = "Saguaro", -- одиночный кактус на кромке каньона, на фоне неба (0–1 на зону)
				at = 17,
				x = 76,
				z = { 24 },
				side = "left",
				p = {
					height = 9.3,
					width = 6.2,
					trunk = 2.4,
					arms = { 3.0, 6.5 },
					colors = { trunk = "295301", arm = "265D01", flower = "AE2947", spine = "E8E8E0" },
				},
			},
			{
				model = "Barrel",
				at = "foot",
				x = 33,
				z = { 30 },
				side = "right",
				p = {
					lift = 3.6 + 3.6 + 2.6 + 0.5, -- на верху большой мезы (ярусы + плита)
					height = 4.0,
					width = 6.6,
					flower = 1.4,
					colors = { body = "265D01", flower = "AE2947", top = "AF6F11" },
				},
			},
			{
				model = "Barrel",
				at = 4, -- уступ 1
				x = 44,
				z = { 20 },
				side = "left",
				p = {
					height = 4.3,
					width = 4.6,
					flower = 1.2,
					colors = { body = "265D01", flower = "963A2B", top = "AF6F11" },
				},
			},
			{
				model = "Column",
				at = "foot",
				x = 33,
				z = { 4 },
				zRight = { 44 },
				side = "both",
				p = { height = { 4.2, 4.7 }, width = { 1.9, 2.8 }, colors = { body = "265D01" } }, -- 66890A — цель кадра в дымке
			},
			{
				model = "RockPile",
				at = "foot",
				x = { 28.5, 31 },
				z = { 22, 35 },
				zRight = { 18, 42 },
				side = "both",
				p = {
					height = { 2.2, 3.9 },
					width = { 2.8, 6.9 },
					plate = { 0.55, 0.7 },
					palettes = { { "B18744", "8C5313" }, { "BD8529", "995A06" }, { "694811", "522901" } },
				},
			},
		},
		tail = {
			crowns = { "265D01", "295301" },
			size = { 3, 5 },
			inset = { 2.5, 4 },
			at = { 4, 14, 17 },
			haze = "E29077", -- даль видео: стена сливается с небом
		},
		camera = {
			x = 0,
			y = 14.3,
			yaw = 0,
			pitch = 0.5,
			fov = 61,
			z = 30 - 35, -- правая меза на 30–40 впереди (§2.8)
			zLong = 48 + 30 - 35,
			note = "f0296: FOV 61 (70, если глубина клетки окажется короче, §2.9-1)",
		},
	} :: Theme,

	-- §3: C12 «сакура», k = 4/3
	[3] = {
		zone = 3,
		name = "Свалка III",
		video = "C12",
		k = 4 / 3,
		seed = 303,
		cell = 16,
		-- соседние клетки в середине кадра f0450 (D82 п.4, замер 2026-12-04): L тёмной / светлой 0.87; прежняя пара
		-- ADC569 / 798B41 (k-means всего пола с тенью у стены, 0.70) давала жёсткую шашку
		floor = { "ABC660", "8CB542" }, -- D82 п.2: калибровка по f0450 (было C5D37F / A1C157)
		free = 28,
		tiers = {
			{ face = 40, top = 39.3, layer = 2.6, detail = true, drips = "edge", bumps = true },
			{ face = 58.7, top = 78.7, layer = 2.6, detail = true, drips = "edge", bumps = true },
			{ face = 77.3, top = 117.3, layer = 2.6, drips = "edge", bumps = true },
		},
		wall = {
			bond = "bands", -- пласты грани 1 снизу вверх (§3.3); ниже 3.5 не замерено — светлый
			tones = { "450C10", "3A090C" },
			bands = {
				{ 0, 3.5, 1 },
				{ 3.5, 6.7, 1 },
				{ 6.7, 7.7, 2 },
				{ 7.7, 12.2, 1 },
				{ 12.2, 13.2, 2 },
				{ 13.2, 16.6, 1 },
				{ 16.6, 21.3, 2 }, -- широкий тёмный
				{ 21.3, 23.9, 1 },
				{ 23.9, 25.3, 2 },
				{ 25.3, 30.1, 1 },
				{ 30.1, 31.8, 2 },
				{ 31.8, 40, 1 },
			},
			depth = Z3_BLOCK,
			plain = "420B0A",
		},
		holes = { size = { Z3_BLOCK, Z3_BLOCK }, per100 = { 1.7, 1.9 }, color = "1D0000" },
		patches = { w = { 2.7, 5.3 }, h = { 1.3, 2.7 }, per100 = 100 / 356, color = "A45494", tee = 0.3 },
		layer = {
			color = "A45494",
			lit = "B55DA3",
			bumps = { size = Z3_BLOCK, h = { 0.7, 1.3 }, every = 5, color = "8C3670" },
			drips = {
				edge = { -- столбики из блоков 1.33: длина 1.3–4.0 (мед. 2.5–2.9), ширина 1.3–4.7 (чаще 1.3), шаг 5.1
					len = { Z3_BLOCK, 2.7, 4.0 },
					width = { Z3_BLOCK, Z3_BLOCK, 4.0 },
					gap = { 1.0, 3.3, 6.7 },
					quant = Z3_BLOCK,
					cover = 0.35, -- выведено: средняя ширина / шаг
				},
			},
		},
		plants = {
			{
				model = "CloudTree",
				at = "foot",
				x = 38.3,
				z = { 30 },
				zRight = { 24 },
				side = "both",
				p = {
					-- D84 п.7 (круг 2, как меш TreeCloudLow): крона к трассе до 9.5 от ствола (свободный пол до 28), было 30.7
					inner = 28.8,
					-- правая (как меш TreeCloudHigh): замер f0450 x 618 — край 4.9–6.6 от ствола, меш 6.6 → 31.5
					innerRight = 31.5,
					trunk = 3.0,
					clear = 5, -- у дерева f0450 x 455: 4–6
					clearRight = 12.3, -- у дерева f0450 x 618 (кадр сравнения смотрит на правую стену)
					height = { 12, 13.3 },
					top = { 17.3, 24 }, -- верх кроны от пола (§3.5): у дерева x 618 — 22.3–24, крона ниже 12
					length = { 17.3, 18 }, -- D84 п.7: круглее (высота / ширина ≈ 0.67, как кроны f0450), меш 18
					colors = { crown = "EA51B6", lit = "FF6AD0", trunk = "2F0913" },
				},
			},
			{
				model = "Pagoda",
				at = 1,
				x = 45,
				z = { 14 },
				zRight = { 36 },
				side = "both",
				p = { ball = { 12, 16 }, colors = { crown = "EA51B6", trunk = "2F0913" } },
			},
			{
				model = "Pagoda",
				at = 2,
				x = 64,
				z = { 36 },
				side = "left",
				p = { ball = { 14, 18 }, colors = { crown = "EA51B6", trunk = "2F0913" } },
			},
			{
				model = "Pagoda",
				at = 3,
				x = 83,
				z = { 10 },
				side = "right",
				p = { ball = { 16, 22 }, colors = { crown = "EA51B6", trunk = "2F0913" } },
			},
			{
				model = "BlockBush",
				at = "foot",
				x = 33.3,
				z = { 8 },
				side = "left",
				p = { width = { 4, 4.7 }, height = 3.5, colors = { a = "EA51B6", b = "CC2A92" } },
			},
			{
				model = "BlockBush",
				at = "foot",
				x = 37,
				z = { 42 },
				side = "right",
				p = { width = { 2.7, 2.7 }, height = 1.6, colors = { a = "3C941A", b = "0A5E00" } },
			},
		},
		tail = {
			crowns = { "EA51B6", "FF6AD0" },
			size = { 12, 18 },
			inset = { 4.5, 6 },
			at = { 1, 2, 3 },
			haze = "A88AAE", -- f0450: дальняя стена 977194
		},
		camera = {
			x = -24,
			y = 11.3,
			yaw = -45,
			pitch = 10,
			fov = 70,
			z = 16, -- сдвиг кратен клетке 16: точно — по сетке ev_450_lattice.png (§3.8)
			zLong = 16,
			note = "f0450: 16 от левой стены, взгляд 45° вправо, вверх 10°",
		},
	} :: Theme,

	-- §4: C03 «ночной грибной», k = 4/3 (допущение §4.0, вопрос §7-1)
	[4] = {
		zone = 4,
		name = "Свалка IV",
		video = "C03",
		k = 4 / 3,
		seed = 404,
		cell = 16,
		-- светлая — у камеры (§4.1), тёмная — по соседним клеткам f0185 (D82 п.4, замер 2026-12-04): L 0.85 вместо 0.76
		floor = { "8EC200", "76A800" }, -- D82 п.2: калибровка по f0185 (было 8AA019 / 728A10)
		free = 24.5,
		tiers = {
			{ face = 40, top = 37.3, layer = 2.7, detail = true, drips = "moss" }, -- 9 рядов по 4.0 + мох
			{ face = 54.7, top = 70.7, layer = 2.7, detail = true, drips = "moss" },
			{ face = 69.3, top = 102.7, layer = 2.7, drips = "moss" }, -- отступ и высота — допущение (§4.9-2)
		},
		wall = {
			bond = "full", -- сплошные ряды во всю длину, вертикальных швов нет
			tones = { "0C001C", "160025", "220225" },
			row = 4.0,
			cycle = { "0C001C", "160025", "220225", "160025" },
			bottom = "08001C",
			depth = 0.8,
			plain = "160025",
		},
		holes = {
			size = { 0.8, 1.5 },
			wRange = { 0.7, 0.9 },
			hRange = { 1.1, 2.0 },
			per100 = { 2.15, 2.85 }, -- 2.5 ± 15 %
			color = "030018",
		},
		-- D85: мох (полоса, подтёки, «Т») — 16AA00 под ночной свет зоны (canyon_kit.py, ZONES[4]); было 1A3016 / 172B1B
		patches = { w = { 4, 4 }, h = { 1.3, 1.3 }, per100 = 0.75, color = "16AA00", tee = 1 }, -- мох «Т»
		layer = {
			color = "16AA00",
			lit = "233A25",
			drips = {
				moss = { -- ступеньки 0.67; ширина 1.3–2.7 (изредка 4); ниже слоя 1.3–2.7 (до 3.6); шаг мед. 4.7
					len = { 1.34, 2.0, 3.35 },
					width = { 1.34, 2.0, 4.0 },
					gap = { 0.67, 2.7, 5.4 },
					quant = 0.67,
					cover = 0.5,
					steps = 0.5,
				},
			},
		},
		plants = {
			-- у подножия левой стены (§4.5), z — от входа (z_l)
			{
				model = "Mushroom",
				at = "foot",
				x = 36,
				z = { 2 },
				side = "left",
				p = { -- M1: шляпка из 4–5 колец, белый низ
					height = 6.5,
					width = 7.1,
					under = 3.7,
					stem = 1.8,
					rings = 4,
					colors = { cap = "84272B", under = "8761C7", stem = "8761C7" },
				},
			},
			{
				model = "Mushroom",
				at = "foot",
				x = 35,
				z = { 12 },
				side = "left",
				p = { -- M2: красный в белых пятнах, листья у основания
					height = 3.5,
					width = 3.9,
					under = 1.9,
					stem = 1.0,
					spots = 3,
					leaves = true,
					colors = { cap = "B0002B", under = "8761C7", stem = "8761C7", spot = "9D6FC4", leaf = "1A3016" },
				},
			},
			{
				model = "StepBush",
				at = "foot",
				x = 34.5,
				z = { 17.6 },
				side = "left",
				p = { height = 9.9, width = 10.4, flowers = 4, colors = { leaf = "264225", flower = "894C21" } },
			},
			{
				model = "FlowerCubes",
				at = "foot",
				x = 36,
				z = { 26.5 }, -- было 27.7: вслед за сдвигом гигантских грибов, чтобы не входить в ножку
				side = "left",
				p = { height = 2.7, width = 4.1, colors = { flower = "4952BE", stem = "1A3016" } },
			},
			{
				model = "GiantMushroom",
				at = "foot",
				x = 35,
				z = { 34.6 }, -- сдвиг: шляпка 21–48 не нависает над зоной 5
				side = "left",
				p = {
					stemH = 14.7,
					stems = { 5.5, 5.5 },
					gap = 0.3,
					capLen = 26.7,
					inner = 24.5,
					outer = 39.6,
					capH = 9,
					colors = { cap = "BB0135", rim = "9D6FC4", stem = "8762C6" },
				},
			},
			{
				model = "RoundBush",
				at = "foot",
				x = 29.4,
				z = { 40 },
				side = "left",
				p = { height = 5.5, width = 7.9, colors = { leaf = "27393A" } },
			},
			{
				model = "Mushroom",
				at = "foot",
				x = 35,
				z = { 44 },
				side = "left",
				p = { -- M3: бурая шляпка
					height = 6.5,
					width = 5.3,
					under = 4.2,
					stem = 1.5,
					colors = { cap = "862650", under = "75214E", stem = "5B4F91" },
				},
			},
			-- правая сторона: огромный гриб у подножия (сдвиг к стене, §6.5) и мелочь у основания
			{
				model = "HugeMushroom",
				at = "foot",
				x = 32,
				z = { 36 },
				side = "right",
				p = {
					height = 58.7,
					stem = 7,
					inner = 24.6,
					outer = 39.5,
					caps = { 18, 15, 12, 9 },
					colors = { cap = "620000", belt = "523659", stem = "8762C6" },
				},
			},
			{
				model = "Mushroom",
				at = "foot",
				x = 37,
				z = { 25 },
				side = "right",
				p = {
					height = 3.5,
					width = 3.9,
					under = 1.9,
					stem = 1.0,
					spots = 3,
					colors = { cap = "B0002B", under = "8761C7", stem = "8761C7", spot = "9D6FC4" },
				},
			},
			{
				model = "FlowerCubes",
				at = "foot",
				x = 37,
				z = { 46 },
				side = "right",
				p = { height = 2.7, width = 4.1, colors = { flower = "4952BE", stem = "1A3016" } },
			},
			{
				model = "RoundBush",
				at = "foot",
				x = 34,
				z = { 18 },
				side = "right",
				p = { height = 5.5, width = 7.9, colors = { leaf = "27393A" } },
			},
			-- на уступах левой стены (у самой кромки)
			{
				model = "Mushroom",
				at = 1,
				x = 44.5,
				z = { 9 },
				side = "left",
				p = {
					height = 5.9,
					width = 8.0,
					under = 3.0,
					stem = 1.6,
					spots = 4,
					colors = { cap = "A3074E", under = "8149A0", stem = "8149A0", spot = "8149A0" },
				},
			},
			{
				model = "Mushroom",
				at = 1,
				x = 44.5,
				z = { 17.5 },
				side = "left",
				p = { -- оранжевая шляпка: в кадре 872E51 (ночной свет), материал оранжевый — калибровка
					height = 4.9,
					width = 7.9,
					under = 2.6,
					stem = 1.4,
					colors = { cap = "C8641E", under = "864DA7", stem = "864DA7" },
				},
			},
			{
				model = "Mushroom",
				at = 1,
				x = 43.8,
				z = { 44 },
				side = "left",
				p = {
					height = 4.7,
					width = 6.7,
					under = 2.4,
					stem = 1.3,
					spots = 3,
					colors = { cap = "B60D6B", under = "8D56BA", stem = "8D56BA", spot = "8D56BA" },
				},
			},
			{
				model = "Mushroom",
				at = 2,
				x = 59.5,
				z = { 13 },
				side = "left",
				p = {
					height = 8.4,
					width = 10.1,
					under = 4.4,
					stem = 2.0,
					colors = { cap = "742E5B", under = "6D4393", stem = "6D4393" },
				},
			},
		},
		tail = {
			crowns = { "A3074E", "742E5B", "27393A" },
			size = { 5, 9 },
			inset = { 3, 4.5 },
			at = { 1, 2 },
			haze = "6A50C0", -- даль видео 462CA2 (участок «даль» cal.py), 7E798D
		},
		camera = {
			x = 21.3,
			y = 11.3,
			yaw = 43,
			pitch = 10,
			fov = 67,
			z = 2 - 23.6, -- M1 на 23.6 впереди вдоль оси (§4.8): камера ещё в зоне 3
			zLong = 48 + 2 - 23.6,
			note = "f0185: 61.3 от левой стены, взгляд 43° к ней, вверх 10°",
		},
	} :: Theme,
}

-- Зоны 5–12 (D84 п.9): тема каждой — свой модуль World/CanyonZones/Zone<N>, возвращает { Theme = тема или nil }.
-- Модуль зоны не подключает CanyonThemes (иначе круговой require); общие детали растений — CanyonPlants.Kit.
local ZoneModules = script.Parent:WaitForChild("CanyonZones")
for n = 5, 12 do
	local mod = require(ZoneModules:WaitForChild("Zone" .. n)) :: any
	if mod.Theme then
		mod.Theme.pieces = true -- D88 п.2: зоны 5–12 — меши по кускам карты
		CanyonThemes.Zones[n] = mod.Theme :: Theme
	end
end

-- Тема каньона зоны по номеру (nil — у зоны нет каньона по видео).
function CanyonThemes.Of(index: number): Theme?
	return CanyonThemes.Zones[index]
end

return CanyonThemes
