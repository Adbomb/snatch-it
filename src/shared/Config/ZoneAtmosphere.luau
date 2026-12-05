-- Свет по зонам (план docs/LANES_PLAN.md, раздел Б; одобрен владельцем 2026-11-25): у зоны с профилем свет плавно
-- меняется, когда игрок в неё входит, и возвращается к исходному (настройки места) при выходе. Только у клиента.
-- Зона 5 «Ледник»: голубые тени (Ambient, OutdoorAmbient), синеватая дымка с бледным вечерне-фиолетовым горизонтом
-- (Atmosphere: дальний ледник светлее и отделяется от неба), белое не выжигается (ExposureCompensation,
-- ColorCorrection). Aurora — мягкое северное сияние высоко за ледником (решение владельца по снимку: включено или нет).
-- Числа подобраны по кадрам от входа в зону.
-- Зоны 1–4 (Свалка I–IV по видео владельца, docs/LEVELS_VIDEO_SPEC.md §1.6, §2.6, §3.6, §4.6): начальные числа до
-- калибровки кадром (§0.3) — дымка Atmosphere (небо-градиент без картинки — приближённо: Color — горизонт, Decay — верх
-- неба), облака Terrain (Clouds), солнце по направлению GetSunDirection (контроллер подбирает ClockTime и
-- GeographicLatitude), частицы и острова (детали только у клиента, у зоны под камерой). Скайбокс-градиент (D82 п.1,
-- §7-5): грани генерирует scripts/sky/zone_skyboxes.py (assets/textures/sky/zone<N>/), id после загрузки — в SkyIds;
-- пока у зоны не вписаны все шесть id, небо — как у места.
-- Ни от чего не зависит.

export type Range = { number }

-- Частицы зоны: space "zone" — висят на месте над трассой зоны (area: x, y от пола, l от входа); "camera" — вокруг
-- камеры в коробке box (заворачиваются), дрейф drift ст/с, кувырок spin рад/с. Ядро core и ореол halo (Neon:
-- светящиеся шарики и светлячки) или плоский лепесток (Petals: Plastic). Цвета — по кругу (colors[i] — ядро,
-- glow[i] — ореол).
export type Particles = {
	kind: string, -- Orbs | Petals | Fireflies
	space: string, -- zone | camera
	count: number,
	area: { x: Range, y: Range, l: Range }?,
	box: Vector3?,
	core: Range,
	halo: Range?,
	haloTransparency: number?,
	colors: { Color3 },
	glow: { Color3 }?,
	drift: Vector3?,
	wobble: number?, -- размах колыхания, ст
	spin: number?,
	seed: number,
}

-- Остров: перевёрнутый конус (cone) или округлая скала (round) на угловом месте от взгляда вдоль −Z (yaw — вправо,
-- pitch — над горизонтом, градусы), угловая ширина width°, высота — height × ширина; дальность dist — дымка
-- Atmosphere (дальше — бледнее; на 600+ при Density 0.2–0.35 остров тонет в небе целиком) и порог перед стенами:
-- остров двигается вместе с камерой (без параллакса), поэтому dist ≥ (верх стен − глаз) / sin(pitch) — иначе со
-- стороны трассы он рисуется поверх кромки каньона. Сверху — пальма, гриб, кристаллы или пучок.
export type Island = {
	kind: string, -- cone | round
	yaw: number,
	pitch: number,
	width: number,
	height: number,
	dist: number,
	rock: Color3,
	rock2: Color3?,
	top: Color3?,
	plant: string?, -- Palm | Mushroom | Crystals | Tuft
	plantColors: { Color3 }?,
}

-- Свойства Sky зоны (только вместе с её скайбоксом): не заданное — как у нового Sky движка.
export type Celestial = {
	CelestialBodiesShown: boolean?,
	StarCount: number?,
	SunAngularSize: number?,
	MoonAngularSize: number?,
}

export type Profile = {
	Ambient: Color3?,
	OutdoorAmbient: Color3?,
	ExposureCompensation: number?,
	Brightness: number?,
	EnvironmentDiffuseScale: number?, -- доля света неба (скайбокса) в тени: голубое небо синит стены (D82)
	EnvironmentSpecularScale: number?,
	ColorShift_Top: Color3?, -- оттенок солнца
	Atmosphere: {
		Color: Color3?,
		Decay: Color3?,
		Density: number?,
		Offset: number?,
		Haze: number?,
		Glare: number?,
	}?,
	ColorCorrection: { TintColor: Color3?, Brightness: number?, Contrast: number?, Saturation: number? }?,
	Bloom: { Intensity: number?, Size: number?, Threshold: number? }?,
	-- размытие дальнего плана (D84 п.4): DepthOfFieldEffect этого клиента; ближний план резкий (NearIntensity 0)
	Depth: { FocusDistance: number, InFocusRadius: number, FarIntensity: number }?,
	Aurora: boolean?,
	-- небо по видео (сверху вниз) — цель калибровки; clouds — облака Terrain; skybox — грани Sky зоны (SkyIds);
	-- celestial — свойства этого Sky (солнце, луна, звёзды движка); paintedClouds — облака нарисованы на гранях:
	-- пока скайбокс зоны стоит, облака Terrain не включаются (clouds — только для неба места, без id)
	Sky: {
		gradient: { Color3 },
		clouds: { Cover: number, Density: number, Color: Color3 }?,
		skybox: { [string]: string }?, -- SkyboxBk, SkyboxDn, SkyboxFt, SkyboxLf, SkyboxRt, SkyboxUp
		celestial: Celestial?,
		paintedClouds: boolean?,
	}?,
	Sun: { dir: Vector3 }?, -- цель Lighting:GetSunDirection()
	Particles: Particles?,
	Islands: { Island }?,
}

local ZoneAtmosphere = {}

ZoneAtmosphere.Fade = 1.5 -- секунд на переход света
-- скайбоксы-градиенты зон 1–4 (D82 п.1): общий выключатель; зона без всех шести id и так остаётся с небом места
ZoneAtmosphere.SkyboxEnabled = true
-- D84 п.4: лёгкое размытие только дальнего плана (каньоны зон 1–4, как мягкость видео); на низкой графике выключено —
-- уровень графики игрока (UserGameSettings.SavedQualityLevel) ниже DepthMinQuality; «Автоматически» — включено
ZoneAtmosphere.DepthMinQuality = 5
ZoneAtmosphere.DepthDefault = { FocusDistance = 60, InFocusRadius = 60, FarIntensity = 0.18 }

local function hex(h: string): Color3
	return Color3.fromHex(h)
end

-- Грани скайбоксов зон 1–4: «rbxassetid://<id>» после загрузки файлов
-- assets/textures/sky/zone<N>/z<N>_<грань>.png (scripts/sky/zone_skyboxes.py). Пустая строка — не загружено.
-- загружены 2026-12-04, зона 3 — 2026-12-05 (upload_image, assets/textures/sky/zone<N>/z<N>_<Грань>.png)
ZoneAtmosphere.SkyIds = {
	[1] = {
		SkyboxBk = "rbxassetid://97277538696965",
		SkyboxDn = "rbxassetid://103122716906418",
		SkyboxFt = "rbxassetid://133207755800643",
		SkyboxLf = "rbxassetid://83071397139492",
		SkyboxRt = "rbxassetid://105054545128872",
		SkyboxUp = "rbxassetid://83635900644610",
	},
	[2] = {
		SkyboxBk = "rbxassetid://76731066908450",
		SkyboxDn = "rbxassetid://98174709927259",
		SkyboxFt = "rbxassetid://124825096393693",
		SkyboxLf = "rbxassetid://86546647810934",
		SkyboxRt = "rbxassetid://84958690125973",
		SkyboxUp = "rbxassetid://122537392180141",
	},
	[3] = {
		SkyboxBk = "rbxassetid://94867039223233",
		SkyboxDn = "rbxassetid://108729513784393",
		SkyboxFt = "rbxassetid://128319144249048",
		SkyboxLf = "rbxassetid://85509629209974",
		SkyboxRt = "rbxassetid://87052134450646",
		SkyboxUp = "rbxassetid://108080408220405",
	},
	[4] = {
		SkyboxBk = "rbxassetid://99874372110245",
		SkyboxDn = "rbxassetid://71366422121631",
		SkyboxFt = "rbxassetid://133246241865698",
		SkyboxLf = "rbxassetid://138982441281305",
		SkyboxRt = "rbxassetid://139285251326471",
		SkyboxUp = "rbxassetid://103645290730017",
	},
} :: { [number]: { [string]: string } }

local function skybox(zone: number): { [string]: string }
	return ZoneAtmosphere.SkyIds[zone]
end

ZoneAtmosphere.Profiles = {
	[5] = {
		Ambient = Color3.new(0.36, 0.42, 0.55),
		OutdoorAmbient = Color3.new(0.5, 0.58, 0.75),
		ExposureCompensation = -0.45,
		Atmosphere = {
			Color = Color3.new(0.84, 0.86, 0.99),
			Decay = Color3.new(0.62, 0.58, 0.88),
			Density = 0.36,
			Haze = 1.9,
			Glare = 0,
		},
		ColorCorrection = { TintColor = Color3.new(0.92, 0.96, 1), Brightness = -0.04 },
		Aurora = true,
	} :: Profile,
	-- Трасса броска D75 (владелец 2026-11-28): у каждой зоны свой свет, полы в полёте — насыщеннее. Дальше зоны 4 —
	-- оттенок и свет биома (Джунгли — зелёный, Банк — тёмный с золотом, Вулкан — красный, Космопорт — холодный синий,
	-- Замок — сиреневые сумерки). Зоны 1–4 — по видео владельца (ниже; §6-9: прежняя насыщенность заменена).
	-- §1.6 «зелёный лес»: голубое небо, слабый голубой туман, редкие светящиеся шарики, 2–4 острова; стены в тени.
	[1] = {
		-- D82 (калибровка по f0124, 2026-12-04): солнце слабое, свет почти белый и тёплый — стены и кусты близки к цвету
		-- материала, как в видео; свет неба в тени ослаблен (иначе голубое небо синит стены); дымка тоньше
		OutdoorAmbient = hex("FFF4E0"),
		Ambient = hex("C8B8A0"),
		Brightness = 0.6,
		EnvironmentDiffuseScale = 0.5,
		ColorShift_Top = hex("FFE8C8"),
		-- D83 п.10 (2026-12-05): дымка плотнее и светлее (даль в видео 9EEE9B — бледная, не синяя), Offset 0 — небо
		-- не трогает; Bloom с порогом 0.75 — мягкое свечение светлого пола; медианы участков ±12
		Atmosphere = { Color = hex("D8EFD0"), Decay = hex("0F88DA"), Density = 0.22, Offset = 0, Haze = 0.6, Glare = 0 },
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
		Bloom = { Intensity = 0.7, Size = 40, Threshold = 0.75 },
		Depth = ZoneAtmosphere.DepthDefault,
		Sky = {
			gradient = {
				hex("0068C7"),
				hex("0578D0"),
				hex("0F88DA"),
				hex("1F99E2"),
				hex("31AEE8"),
				hex("49BEEB"),
				hex("63CAEB"),
				hex("69C3E1"),
			},
			clouds = { Cover = 0.32, Density = 0.45, Color = Color3.new(1, 1, 1) }, -- редкие белые у верха
			skybox = skybox(1),
		},
		Sun = { dir = Vector3.new(-0.08, 0.97, 0.21) }, -- высота 75–80°, чуть сзади-слева; уверенность низкая
		Particles = {
			kind = "Orbs",
			space = "zone", -- висят неподвижно над трассой на ≈ 28.6; очень редко (3 в кадре из 10)
			count = 3,
			area = { x = { -30, 30 }, y = { 27.6, 29.6 }, l = { 4, 44 } },
			core = { 0.57, 0.57 },
			halo = { 1.0, 1.0 },
			haloTransparency = 0.7,
			colors = { hex("ECE8F1") },
			seed = 11,
		},
		Islands = {
			-- D82 п.5: 2 перевёрнутых конуса с пальмой в просвете неба кадра f0124 (замер 2026-12-04: (594, 107) и
			-- (422, 112), ширина 25 и 18 px); низ песочно-оранжевый, верх зелёный. Прежние ±24° и 31° стояли за стенами.
			-- dist 260: дымка слабее, чем на 600 (там остров тонул в небе), и ≥ (75.7 − 3) / sin 19.6° = 217 — за террасой
			{
				kind = "cone",
				yaw = 11,
				pitch = 20.2,
				width = 3.5,
				height = 1.1,
				dist = 260,
				rock = hex("D99A4E"),
				top = hex("2E9811"),
				plant = "Palm",
				plantColors = { hex("6B3A12"), hex("2E9811") },
			},
			{
				kind = "cone",
				yaw = -12,
				pitch = 19.6,
				width = 2.5,
				height = 1.1,
				dist = 260,
				rock = hex("D99A4E"),
				top = hex("2E9811"),
				plant = "Palm",
				plantColors = { hex("6B3A12"), hex("2E9811") },
			},
		},
	} :: Profile,
	-- §2.6 «пустыня»: тёплая дымка (стена светлеет к F9BC64 у ≈ 550), без облаков и частиц, 2 оранжевых острова; свет
	-- мягкий сверху, солнце впереди в дымке (высота не замерена — калибровка).
	[2] = {
		-- D82 (калибровка по f0296, 2026-12-04): оранжевое небо через свет окружения желтило пол (синий канал −50 %),
		-- поэтому верхний свет и свет снаружи — холодноватые, солнце сильнее; насыщенность +0.15 возвращает стенам
		-- оранжевый. Дымка тонкая: плотнее 0.15 она поднимает зелёный и синий на стенах (+20). Цвета стен и пола под
		-- этот свет — в CanyonThemes[2] и canyon_kit.py
		OutdoorAmbient = hex("B4BED7"),
		Ambient = hex("9696A0"),
		Brightness = 1.6,
		EnvironmentDiffuseScale = 0.5,
		ColorShift_Top = hex("C8DCFF"),
		Atmosphere = {
			Color = hex("F9BC64"),
			Decay = hex("E16817"),
			Density = 0.12,
			Offset = 0,
			Haze = 2,
			Glare = 0,
		},
		Bloom = { Intensity = 0.6, Size = 48, Threshold = 0.9 }, -- D83 п.10: мягкое свечение, светлый пол не пересвечен
		Depth = ZoneAtmosphere.DepthDefault,
		ColorCorrection = { Saturation = 0.15, Contrast = 0, Brightness = 0.06, TintColor = Color3.new(1, 1, 1) },
		Sky = {
			gradient = {
				hex("C89D61"),
				hex("D1A866"),
				hex("DAB468"),
				hex("E1BC67"),
				hex("E9C066"),
				hex("F2C268"),
				hex("F6C066"),
				hex("F9BC64"),
			},
			skybox = skybox(2),
			-- диска солнца в кадре f0296 нет (солнце впереди в дымке): без солнца и луны движка
			celestial = { CelestialBodiesShown = false, StarCount = 0 },
		},
		Sun = { dir = Vector3.new(0, 0.57, -0.82) }, -- впереди (−Z), высота ≈ 35° — допущение
		Islands = {
			-- X −130 и +143, ≈ 248 над полом, 705–775 впереди; ≈ 35 × 48 (§2.6). Углы и ширина — замер кадра f0296
			-- (2026-12-04): (422, 125) и (602, 152), 20 и 15 px. dist 400: на 740 остров тонул в дымке целиком;
			-- ≥ (108 − 3) / sin 15.7° = 388 — за кромкой каньона
			{
				kind = "cone",
				yaw = -10.4,
				pitch = 18.6,
				width = 2.3,
				height = 1.35,
				dist = 400,
				rock = hex("E6943E"),
				rock2 = hex("E8B55D"),
				top = hex("EDB65E"),
				plant = "Palm",
				plantColors = { hex("8A5A2A"), hex("6B8A1A") },
			},
			{
				kind = "cone",
				yaw = 10.5,
				pitch = 15.7,
				width = 1.8,
				height = 1.35,
				dist = 400,
				rock = hex("E6943E"),
				rock2 = hex("E8B55D"),
				top = hex("EDB65E"),
				plant = "Palm",
				plantColors = { hex("8A5A2A"), hex("6B8A1A") },
			},
		},
	} :: Profile,
	-- §3.6 «розовый сад»: синее небо, лёгкий туман 74516B, белые облака над правой стеной, лепестки, 1 остров; солнце
	-- высоко (65–68°) за правой стеной.
	[3] = {
		-- D82 (калибровка по f0450, 2026-12-04): солнце за правой стеной слабое (иначе пол пересвечен, кроны в тени
		-- тёмные), свет снаружи белый; дымка голубая — в видео горизонт светло-голубой, сиреневая давала тёмную полосу.
		-- Цвета пола и крон под этот свет — в CanyonThemes[3] и canyon_plants.py
		OutdoorAmbient = hex("FFFFFF"),
		Ambient = hex("B0A8B8"),
		Brightness = 0.3,
		EnvironmentDiffuseScale = 0.3,
		Atmosphere = { Color = hex("A9C8E6"), Decay = hex("5C8EC4"), Density = 0.15, Offset = 0, Haze = 0.8, Glare = 0 },
		Bloom = { Intensity = 0.6, Size = 40, Threshold = 0.8 }, -- D83 п.10: мягкое свечение (медианы участков без сдвига)
		Depth = ZoneAtmosphere.DepthDefault,
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
		Sky = {
			gradient = { hex("003F94"), hex("0050A3"), hex("0F68B0"), hex("2880B6"), hex("4B8EBD"), hex("667AA3") },
			clouds = { Cover = 0.45, Density = 0.6, Color = hex("DACBE5") },
			skybox = skybox(3),
		},
		Sun = { dir = Vector3.new(0.4, 0.92, 0) }, -- составляющая вдоль трассы не замерена
		Particles = {
			kind = "Petals",
			space = "camera", -- 8–10 в кадре: половина в небе, половина перед стенами
			count = 18,
			box = Vector3.new(90, 50, 90),
			core = { 0.4, 0.8 },
			colors = { hex("D79CA9"), hex("E49DAA"), hex("D6959D") },
			drift = Vector3.new(1.6, -0.5, 0.4),
			wobble = 1.2,
			spin = 1.6,
			seed = 31,
		},
		Islands = {
			-- камень 9D6757, по краю верха трава 177F9A, сверху 2 фиолетовых кристалла; 32° над горизонтом, 28° правее.
			-- dist 300: на 533 остров в кадре рыжел от дымки; ≥ (117 + 20 крон − 3) / sin 32° = 253 — за верхом стены
			{
				kind = "cone",
				yaw = 28,
				pitch = 32,
				width = 5.6,
				height = 0.87,
				dist = 300,
				rock = hex("9D6757"),
				top = hex("177F9A"),
				plant = "Crystals",
				plantColors = { hex("9F38D4") },
			},
		},
	} :: Profile,
	-- §4.6 «грибная ночь»: сине-фиолетовое небо, плотный туман 5A2CA0 (50 % на ≈ 135, 85 % на 200), светлячки, 2 острова
	-- в дымке; ближняя стена почти чёрно-фиолетовая. Солнце не определяется — калибровка (Sun нет: как у места).
	[4] = {
		-- D82 (калибровка по f0185, 2026-12-04): без света неба (синее небо делало стены сине-зелёными), свет снаружи
		-- пурпурный, солнце сильнее — пол жёлто-зелёный, как в видео; дымка светло-сиреневая — конец каньона светлеет.
		-- TintColor гасит синий у пола; небо под эту цветокоррекцию поднято множителем в zone_skyboxes.py (gain)
		OutdoorAmbient = hex("6A2048"),
		Ambient = hex("2A1028"),
		Brightness = 2,
		EnvironmentDiffuseScale = 0,
		Atmosphere = { Color = hex("A47CF0"), Decay = hex("404DC3"), Density = 0.35, Offset = 0, Haze = 2, Glare = 0 },
		Bloom = { Intensity = 0.8, Size = 56, Threshold = 0.7 }, -- D83 п.10: ночь — светлячки и светлый конец каньона
		Depth = ZoneAtmosphere.DepthDefault,
		ColorCorrection = { Saturation = 0.15, Contrast = 0.05, TintColor = Color3.new(1, 0.92, 0.9) },
		Sky = {
			gradient = { hex("8B68B5"), hex("7F5CA6"), hex("404DC3"), hex("3945C2"), hex("3A2CB0"), hex("572B90") },
			clouds = { Cover = 0.5, Density = 0.55, Color = hex("9573BF") }, -- сиренево-розовые вверху
			skybox = skybox(4),
			-- облака, редкие звёзды у зенита и светлая дымка в конце каньона нарисованы на гранях; луны в кадре f0185
			-- нет, звёзды движка легли бы поверх нарисованных облаков — без солнца, луны и звёзд движка
			paintedClouds = true,
			celestial = { CelestialBodiesShown = false, StarCount = 0 },
		},
		Particles = {
			kind = "Fireflies",
			space = "camera", -- 13–18 в кадре по всей высоте; медленный дрейф вверх и вбок
			-- замер f0185 (2026-12-05): ≈ 14 точек в кадре, ядро ≈ 6 px, свечение ≈ 16 px из 1024 — мельче и чаще §4.6
			count = 70,
			box = Vector3.new(110, 60, 110),
			core = { 0.7, 0.9 },
			halo = { 1.5, 2.1 },
			haloTransparency = 0.75,
			colors = { hex("A1BED6"), hex("DE92E8"), hex("B3D9E0"), hex("EE97FA") },
			glow = { hex("44828F"), hex("8D5291"), hex("83BAC9"), hex("DC7EEC") },
			drift = Vector3.new(0.4, 0.5, 0.2),
			wobble = 1.5,
			seed = 41,
		},
		Islands = {
			-- замер кадра f0185 (2026-12-04; камера §4.8): конус с пальмой (615, 92), 33 px; округлая скала с пучком
			-- (695, 147), 32 px — оба левее оси каньона, в дымке. Цвета — из кадра: камень 6343CA / 653CD2, листья
			-- 1A4CC8, ствол 3C2BBA, пучок 1A50CE. dist 320 ≥ (133 − 3) / sin 25.7° = 300 — за 4-й ступенью
			{
				kind = "cone",
				yaw = -28.3,
				pitch = 33.3,
				width = 4.3,
				height = 1.1,
				dist = 320,
				rock = hex("6344C7"),
				plant = "Palm",
				plantColors = { hex("3C2BBA"), hex("1A4CC8") },
			},
			{
				kind = "round",
				yaw = -18.6,
				pitch = 25.7,
				width = 4.2,
				height = 0.8,
				dist = 320,
				rock = hex("663CD2"),
				plant = "Tuft",
				plantColors = { hex("1A50CE") },
			},
		},
	} :: Profile,
	[6] = {
		OutdoorAmbient = Color3.new(0.4, 0.55, 0.38),
		ColorCorrection = { Saturation = 0.25, TintColor = Color3.new(0.93, 1, 0.92), Contrast = 0.06 },
	} :: Profile,
	[7] = {
		Ambient = Color3.new(0.3, 0.28, 0.25),
		OutdoorAmbient = Color3.new(0.42, 0.38, 0.3),
		ColorCorrection = {
			Saturation = 0.15,
			TintColor = Color3.new(1, 0.95, 0.84),
			Brightness = -0.05,
			Contrast = 0.1,
		},
	} :: Profile,
	[8] = {
		OutdoorAmbient = Color3.new(0.6, 0.36, 0.3),
		ColorCorrection = { Saturation = 0.25, TintColor = Color3.new(1, 0.88, 0.82), Contrast = 0.1 },
	} :: Profile,
	[9] = {
		OutdoorAmbient = Color3.new(0.38, 0.42, 0.62),
		ColorCorrection = { Saturation = 0.2, TintColor = Color3.new(0.88, 0.92, 1), Contrast = 0.08 },
	} :: Profile,
	[10] = {
		OutdoorAmbient = Color3.new(0.5, 0.42, 0.6),
		ColorCorrection = { Saturation = 0.2, TintColor = Color3.new(0.95, 0.9, 1), Brightness = -0.03 },
	} :: Profile,
}

-- Сияние (второй заход 2026-11-25: «мягкое», не бруски): каждая лента — луч Beam без текстуры, изогнутый
-- S-образно, прозрачность к концам плавно растёт до 1; поверх ядра — вдвое шире и бледнее ореол. Координаты зоны
-- (x поперёк, z вдоль от входа −47.5 к выходу +47.5, y от пола): x центра, y середины, z, длина, ширина, подъём
-- правого конца над левым, цвет.
-- Ленты тонкие, почти параллельные (не скрещиваются), высоко и далеко за ледником; вдоль ленты цвет переходит от
-- бледно-мятного к бледно-сиреневому (color → color2).
ZoneAtmosphere.Aurora = {
	Core = 0.6, -- прозрачность середины ядра (1 — не видно)
	Halo = 0.88, -- прозрачность середины ореола
	HaloWidth = 2.2, -- ореол шире ядра во столько раз
	Curve = 9, -- изгиб ленты (стадов)
	Sway = 3, -- колыхание изгиба (стадов)
	Period = 12, -- секунд
	Ribbons = {
		{
			x = -18,
			y = 78,
			z = 135,
			length = 120,
			width = 4,
			rise = 12,
			color = Color3.fromRGB(185, 245, 220),
			color2 = Color3.fromRGB(220, 205, 255),
		},
		{
			x = -6,
			y = 92,
			z = 150,
			length = 130,
			width = 3.2,
			rise = 12,
			color = Color3.fromRGB(200, 240, 250),
			color2 = Color3.fromRGB(225, 210, 255),
		},
		{
			x = 30,
			y = 70,
			z = 125,
			length = 70,
			width = 2.6,
			rise = 9,
			color = Color3.fromRGB(185, 245, 220),
			color2 = Color3.fromRGB(205, 235, 255),
		},
	},
}

return ZoneAtmosphere
