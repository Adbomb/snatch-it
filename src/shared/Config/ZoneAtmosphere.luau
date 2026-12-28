-- Свет по зонам (план docs/LANES_PLAN.md, раздел Б; одобрен владельцем 2026-11-25): у зоны с профилем свет плавно
-- меняется, когда игрок в неё входит, и возвращается к исходному (настройки места) при выходе. Только у клиента.
-- Зоны 1–12 — каньоны по видео владельца (D84 п.9, D86).
-- Зоны 1–4 (Свалка I–IV по видео владельца, docs/LEVELS_VIDEO_SPEC.md §1.6, §2.6, §3.6, §4.6): начальные числа до
-- калибровки кадром (§0.3) — дымка Atmosphere (небо-градиент без картинки — приближённо: Color — горизонт, Decay — верх
-- неба), облака Terrain (Clouds), солнце по направлению GetSunDirection (контроллер подбирает ClockTime и
-- GeographicLatitude), частицы и острова (детали только у клиента, у зоны под камерой). Скайбокс-градиент (D82 п.1,
-- §7-5): грани генерирует scripts/sky/zone_skyboxes.py (assets/textures/sky/zone<N>/), id после загрузки — в SkyIds;
-- пока у зоны не вписаны все шесть id, небо — как у места. Зоны 5–12 (Барахолка I–IV, Подземка I–IV) — так же, по
-- замерам snatch-it-review/work/levels_video/zone<N>/SPEC.md.
-- Ни от чего не зависит.

export type Range = { number }

-- Частицы зоны: space "zone" — висят на месте над трассой зоны (area: x, y от пола, l от входа); "camera" — вокруг
-- камеры в коробке box (заворачиваются), дрейф drift ст/с, кувырок spin рад/с. Ядро core и ореол halo (Neon:
-- светящиеся шарики и светлячки; shape "square" — кубики), плоский лепесток (Petals) или палочка посыпки (Sprinkles;
-- оба Plastic). Цвета — по кругу (colors[i] — ядро, glow[i] — ореол).
export type Particles = {
	kind: string, -- Orbs | Petals | Fireflies | Sprinkles
	shape: string?, -- Orbs, Fireflies: "square" — кубики вместо шариков
	space: string, -- zone | camera
	count: number,
	area: { x: Range, y: Range, l: Range }?,
	box: Vector3?,
	core: Range,
	halo: Range?,
	haloTransparency: number?,
	soft: number?, -- оболочек от ядра до ореола (мягкий край; 1 или нет — один ореол)
	colors: { Color3 },
	glow: { Color3 }?,
	drift: Vector3?,
	wobble: number?, -- размах колыхания, ст
	spin: number?,
	seed: number,
}

-- Остров: перевёрнутый конус (cone), округлая скала (round) или плита с плоским низом (slab) на угловом месте от взгляда вдоль −Z (yaw — вправо,
-- pitch — над горизонтом, градусы), угловая ширина width°, высота — height × ширина; дальность dist — дымка
-- Atmosphere (дальше — бледнее; на 600+ при Density 0.2–0.35 остров тонет в небе целиком) и порог перед стенами:
-- остров двигается вместе с камерой (без параллакса), поэтому dist ≥ (верх стен − глаз) / sin(pitch) — иначе со
-- стороны трассы он рисуется поверх кромки каньона. Сверху — пальма, гриб, кристаллы или пучок.
export type Island = {
	kind: string, -- cone | round | slab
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
		SkyboxBk = "rbxassetid://140004356123230",
		SkyboxDn = "rbxassetid://99395532335684",
		SkyboxFt = "rbxassetid://117370786440363",
		SkyboxLf = "rbxassetid://71473436384951",
		SkyboxRt = "rbxassetid://131054127645012",
		SkyboxUp = "rbxassetid://125609259116845",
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
		SkyboxBk = "rbxassetid://76744314464933",
		SkyboxDn = "rbxassetid://71366422121631",
		SkyboxFt = "rbxassetid://94256282703721",
		SkyboxLf = "rbxassetid://85694734950590",
		SkyboxRt = "rbxassetid://81150845745062",
		SkyboxUp = "rbxassetid://117219999624342",
	},
	-- зоны 5–8: загружены 2026-12-05 (upload_image)
	[5] = {
		SkyboxBk = "rbxassetid://132452204001244",
		SkyboxDn = "rbxassetid://110429701835177",
		SkyboxFt = "rbxassetid://125479120988619",
		SkyboxLf = "rbxassetid://111753103120211",
		SkyboxRt = "rbxassetid://136160833928010",
		SkyboxUp = "rbxassetid://126764455505198",
	},
	[6] = {
		SkyboxBk = "rbxassetid://99665041332865",
		SkyboxDn = "rbxassetid://103045465182444",
		SkyboxFt = "rbxassetid://102775414592270",
		SkyboxLf = "rbxassetid://123600461513461",
		SkyboxRt = "rbxassetid://121915949644742",
		SkyboxUp = "rbxassetid://109289693910036",
	},
	[7] = { -- 2026-12-05: повторно, синее (солнечнее)
		SkyboxBk = "rbxassetid://114561530714394",
		SkyboxDn = "rbxassetid://93962204648923",
		SkyboxFt = "rbxassetid://121733658064872",
		SkyboxLf = "rbxassetid://140552745091589",
		SkyboxRt = "rbxassetid://95288414584831",
		SkyboxUp = "rbxassetid://104392684199422",
	},
	[8] = {
		SkyboxBk = "rbxassetid://120677229906629",
		SkyboxDn = "rbxassetid://83636301560816",
		SkyboxFt = "rbxassetid://136564654781089",
		SkyboxLf = "rbxassetid://121547798061272",
		SkyboxRt = "rbxassetid://88340012866623",
		SkyboxUp = "rbxassetid://116661710452851",
	},
} :: { [number]: { [string]: string } }
-- зоны 9–12 загружены 2026-12-05 (upload_image); 9 и 12 — повторно, с gain под свет Studio
ZoneAtmosphere.SkyIds[9] = {
	SkyboxBk = "rbxassetid://134374959219561",
	SkyboxDn = "rbxassetid://110236647052050",
	SkyboxFt = "rbxassetid://110243417346595",
	SkyboxLf = "rbxassetid://128321442143093",
	SkyboxRt = "rbxassetid://122404731335134",
	SkyboxUp = "rbxassetid://119226388946501",
}
ZoneAtmosphere.SkyIds[10] = {
	SkyboxBk = "rbxassetid://137980620721156",
	SkyboxDn = "rbxassetid://108689064856941",
	SkyboxFt = "rbxassetid://121266689685746",
	SkyboxLf = "rbxassetid://76035987456081",
	SkyboxRt = "rbxassetid://89917258743474",
	SkyboxUp = "rbxassetid://130364940987191",
}
ZoneAtmosphere.SkyIds[11] = {
	SkyboxBk = "rbxassetid://94773008425684",
	SkyboxDn = "rbxassetid://122422835629555",
	SkyboxFt = "rbxassetid://86827889921821",
	SkyboxLf = "rbxassetid://102015301252496",
	SkyboxRt = "rbxassetid://105250866535887",
	SkyboxUp = "rbxassetid://111890258486906",
}
ZoneAtmosphere.SkyIds[12] = {
	SkyboxBk = "rbxassetid://83884398855978",
	SkyboxDn = "rbxassetid://84455424114398",
	SkyboxFt = "rbxassetid://92636360890740",
	SkyboxLf = "rbxassetid://138099562679549",
	SkyboxRt = "rbxassetid://114486707191163",
	SkyboxUp = "rbxassetid://78273595063210",
}

local function skybox(zone: number): { [string]: string }
	return ZoneAtmosphere.SkyIds[zone]
end

ZoneAtmosphere.Profiles = {
	-- Зоны 1–4 — по видео владельца (§6-9: прежняя насыщенность трассы D75 заменена).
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
		-- D87 п.5 (дизайнер, лист 2026-12-05): тёплая дымка вглубь — плотнее (0.12 → 0.32), оранжевая; Decay в тон неба
		-- (E16817 красил небо в оранжевый). Дымка гасит насыщенность стен — насыщенность 0.15 → 0.3, стены темнее
		-- (canyon_kit.py, ZONES[2]); ближняя стена f0296 ±16, пол ±6
		Atmosphere = {
			Color = hex("F2A04A"),
			Decay = hex("F0B060"),
			Density = 0.32,
			Offset = 0,
			Haze = 1.5,
			Glare = 0,
		},
		Bloom = { Intensity = 0.6, Size = 48, Threshold = 0.9 }, -- D83 п.10: мягкое свечение, светлый пол не пересвечен
		Depth = ZoneAtmosphere.DepthDefault,
		ColorCorrection = { Saturation = 0.3, Contrast = 0.05, Brightness = 0.06, TintColor = Color3.new(1, 1, 1) },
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
			-- замер f0185 (2026-12-05): ≈ 14 точек в кадре, ядро ≈ 6 px, свечение ≈ 16 px из 1024 — мельче и чаще §4.6;
			-- дизайнер (лист 2026-12-05): мягкие точки, не кольца — ядро и ореол вдвое мельче, ореол прозрачнее
			count = 90,
			box = Vector3.new(110, 60, 110),
			core = { 0.35, 0.45 },
			halo = { 0.85, 1.15 },
			haloTransparency = 0.88,
			soft = 4,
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
	-- Зоны 5–12 (D84 п.9, D86: Барахолка I–IV, Подземка I–IV) — числа из замеров snatch-it-review/work/levels_video/
	-- zone<N>/SPEC.md (§5 «Небо, туман, частицы, острова, свет»); где в SPEC чисел нет (Ambient, Brightness, солнце) —
	-- стартовые как у зон 1–4 того же света, до калибровки кадром (медианы участков ±12). Острова — не больше двух
	-- (D82 п.5), dist ≥ (верх стен − глаз) / sin(pitch).
	-- C06 «конфетный каньон»: розово-сиреневая дымка, стены тёмно-вишнёвые, посыпка падает, 2 острова.
	[5] = {
		OutdoorAmbient = hex("A8A098"), -- D87 п.5 (Studio, f0328): с розовым небом FFF4E0 пересвечивал пол (+55) и стены
		Ambient = hex("C8B8A0"),
		Brightness = 0.5, -- 0.4–0.6 по калибровке
		EnvironmentDiffuseScale = 0.5,
		ColorShift_Top = hex("FFE8C8"),
		-- цели: ближняя грань 440002, дальняя у точки схода 7A1342, пол на средней глубине светлеет к A4E8F2
		Atmosphere = { Color = hex("EBB2EC"), Decay = hex("C88DBC"), Density = 0.2, Offset = 0, Haze = 0.8, Glare = 0 },
		Bloom = { Intensity = 0.6, Size = 40, Threshold = 0.8 },
		Depth = ZoneAtmosphere.DepthDefault,
		Sky = {
			gradient = { hex("C187B4"), hex("C88DBC"), hex("CC8BC1"), hex("D49BCF"), hex("C9A3E1"), hex("EBB2EC") },
			clouds = { Cover = 0.5, Density = 0.55, Color = hex("F0C2EA") }, -- розовые
			skybox = skybox(5),
		},
		Sun = { dir = Vector3.new(0, 0.95, 0.3) }, -- направление не замерено
		Particles = {
			kind = "Sprinkles", -- плоские палочки посыпки, Plastic, не светятся
			space = "camera",
			count = 12,
			box = Vector3.new(90, 50, 90),
			core = { 0.54, 0.72 },
			colors = { hex("F2C200"), hex("FF8A1E"), hex("FFFFFF"), hex("3FC4C9") },
			drift = Vector3.new(0, -1.5, 0),
			spin = 1,
			seed = 51,
		},
		Islands = {
			-- dist 600 / 640 ≥ (138 − 3) / sin(pitch): за верхом 4-го яруса
			{
				kind = "cone",
				yaw = 16,
				pitch = 22.5,
				width = 3.5,
				height = 1.2,
				dist = 600,
				rock = hex("592F78"),
				plant = "Palm",
				plantColors = { hex("44667B") },
			},
			{ kind = "cone", yaw = -6.4, pitch = 12.3, width = 1.4, height = 1.2, dist = 640, rock = hex("B79BD0") },
		},
	} :: Profile,
	-- C04 «пляж»: дневной свет, голубое небо без облаков, белые искры висят почти неподвижно. Остров (конфетный конус,
	-- SPEC §5.4) не ставится: цветов и места в SPEC нет, может принадлежать соседнему каньону (§8-6) — вопрос.
	[6] = {
		OutdoorAmbient = hex("FFF4E0"),
		Ambient = hex("C8B8A0"),
		Brightness = 0.6, -- калибровка по r0205
		ExposureCompensation = 0.1, -- SPEC: 0…+0.2
		EnvironmentDiffuseScale = 0.5,
		ColorShift_Top = hex("FFE8C8"),
		Atmosphere = { Color = hex("C8E0F0"), Decay = hex("0C87C5"), Density = 0.18, Offset = 0, Haze = 0.5, Glare = 0 },
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
		Bloom = { Intensity = 0.6, Size = 40, Threshold = 0.8 },
		Depth = ZoneAtmosphere.DepthDefault,
		Sky = {
			gradient = {
				hex("0049A8"),
				hex("0054B1"),
				hex("005FB9"),
				hex("006BBE"),
				hex("007AC4"),
				hex("0C87C5"),
				hex("1A92C2"),
				hex("2895BC"),
				hex("3B95C0"),
				hex("478CB5"),
			},
			skybox = skybox(6),
		},
		Sun = { dir = Vector3.new(0.3, 0.9, -0.3) }, -- высоко, спереди-справа (§5.5); уверенность низкая
		Particles = {
			kind = "Orbs",
			space = "zone", -- белые мягкие искры, 3–5 в кадре, висят почти неподвижно (§5.3)
			count = 5,
			area = { x = { -34, 34 }, y = { 6, 40 }, l = { 4, 44 } },
			core = { 1.3, 1.6 },
			colors = { hex("D2CDCA"), hex("C4B9B4") },
			seed = 61,
		},
	} :: Profile,
	-- C02 «подсолнухи»: синее небо, крупные светлые облака, лепестки; дымка сиреневая.
	[7] = {
		OutdoorAmbient = hex("FFFFFF"),
		Ambient = hex("B0A8B8"),
		Brightness = 0.3,
		EnvironmentDiffuseScale = 0.5,
		Atmosphere = { Color = hex("726591"), Decay = hex("6187B1"), Density = 0.15, Offset = 0, Haze = 0.8, Glare = 0 },
		Bloom = { Intensity = 0.6, Size = 40, Threshold = 0.75 },
		Depth = ZoneAtmosphere.DepthDefault,
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
		Sky = {
			gradient = {
				hex("004799"),
				hex("00499F"),
				hex("0554A6"),
				hex("045AAC"),
				hex("0C63B0"),
				hex("126DB6"),
				hex("1D77BA"),
				hex("2981BC"),
				hex("398ABF"),
				hex("488BBB"),
				hex("598CB7"),
				hex("6187B1"),
			},
			-- D87 п.5 (Studio, p0149): крупные белые облака, как в видео (было 0.4 / 0.5 / D4C1D6 — почти не видны);
			-- 2026-12-05 (владелец): легче — солнечное небо, облака прозрачнее (было 0.55 / 0.6; 0.45 / 0.3 — не видно)
			clouds = { Cover = 0.5, Density = 0.42, Color = hex("F2EEF4") },
			skybox = skybox(7),
		},
		Sun = { dir = Vector3.new(-0.45, 0.89, 0) },
		Particles = {
			kind = "Petals",
			space = "camera",
			count = 8,
			box = Vector3.new(90, 50, 90),
			core = { 0.4, 0.8 },
			colors = { hex("C77796"), hex("DE9BBB") },
			drift = Vector3.new(1.6, -0.5, 0.4),
			wobble = 1.2,
			spin = 1.6,
			seed = 71,
		},
		Islands = {
			-- в SPEC 4 острова; по D82 п.5 — два ближних. height не замерен (как у конусов зон 1, 4); dist ≥ (120 − 3) /
			-- sin(pitch): 255 и 375
			{
				kind = "cone",
				yaw = 18,
				pitch = 27.3,
				width = 4.1,
				height = 1.1,
				dist = 260,
				rock = hex("9C705B"),
				plant = "Palm",
				plantColors = { hex("4F415E"), hex("287763") },
			},
			{
				kind = "cone",
				yaw = 14.5,
				pitch = 18.2,
				width = 2.3,
				height = 1.1,
				dist = 380,
				rock = hex("9A5D70"),
				plant = "Tuft",
			},
		},
	} :: Profile,
	-- C14 «кристальная ночь»: без света неба, стены 000041–00006C, пол 5634D9 / 472AD7, сиреневые облака, светящиеся
	-- шарики. Цели дымки: 50 % к 89 н, 75 % к 111, 90 % к 190.
	[8] = {
		OutdoorAmbient = hex("2A2A80"),
		Ambient = hex("100830"),
		EnvironmentDiffuseScale = 0,
		Atmosphere = { Color = hex("262DB4"), Decay = hex("1A25B8"), Density = 0.4, Offset = 0, Haze = 1.5, Glare = 0 },
		Bloom = { Intensity = 0.8, Size = 56, Threshold = 0.7 }, -- светятся только шарики
		Depth = ZoneAtmosphere.DepthDefault,
		Sky = {
			gradient = { hex("5E5DB5"), hex("BA9FDE"), hex("2F5BBE"), hex("2F3CBC"), hex("262DB4") },
			clouds = { Cover = 0.45, Density = 0.5, Color = hex("BA9FDE") },
			skybox = skybox(8),
			paintedClouds = true, -- сиреневые облака на гранях (zone_skyboxes.py)
			celestial = { CelestialBodiesShown = false, StarCount = 0 },
		},
		Particles = {
			kind = "Orbs",
			space = "camera",
			count = 40,
			box = Vector3.new(110, 60, 110),
			-- D87 п.5 (дизайнер): шары мельче и мягче (было ядро 1.2–1.6, ореол 2.8–3.6 при 0.7)
			core = { 0.5, 0.65 },
			halo = { 1.1, 1.45 },
			haloTransparency = 0.88,
			soft = 4,
			colors = { hex("EDF5FF"), hex("D2C5CD") },
			drift = Vector3.new(0.1, 0.6, 0.1),
			wobble = 1,
			seed = 81,
		},
		Islands = {
			-- плоская плита со светло-лиловыми блоками сверху; dist ≥ (108.8 − 3) / sin 22° = 283
			{
				kind = "slab",
				yaw = 7,
				pitch = 22,
				width = 11,
				height = 0.85,
				dist = 600,
				rock = hex("110363"),
				top = hex("8C7FCD"),
			},
		},
	} :: Profile,
	-- C08 «осень»: голубое небо, конец каньона в рыжей дымке 8A5149, падающие листья; островов нет (в видео они зимние,
	-- над C09).
	[9] = {
		OutdoorAmbient = hex("FFFFFF"),
		Ambient = hex("B0A8B8"),
		Brightness = 0.3,
		EnvironmentDiffuseScale = 0.3,
		Atmosphere = { Color = hex("8A5149"), Decay = hex("8A5149"), Density = 0.22, Offset = 0, Haze = 1, Glare = 0 },
		Bloom = { Intensity = 0.6, Size = 40, Threshold = 0.8 },
		Depth = ZoneAtmosphere.DepthDefault,
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
		Sky = {
			gradient = { hex("003D80"), hex("125E91"), hex("407081") },
			clouds = { Cover = 0.5, Density = 0.6, Color = hex("F0E8EC") }, -- 2026-12-05: 0.35 почти не видно; в видео крупные
			skybox = skybox(9),
		},
		Sun = { dir = Vector3.new(0.4, 0.9, 0) }, -- уверенность низкая
		Particles = {
			kind = "Petals", -- падающие листья, 3–8 в кадре
			space = "camera",
			count = 6,
			box = Vector3.new(90, 50, 90),
			core = { 0.7, 1.4 },
			colors = { hex("A94336"), hex("DC3507"), hex("C86906") },
			drift = Vector3.new(1.6, -0.5, 0.4),
			wobble = 1.2,
			spin = 1.6,
			seed = 91,
		},
	} :: Profile,
	-- C16 «тёмный мох»: плотная зелёно-бирюзовая дымка 2B6B60, без облаков, солнца и звёзд, квадратные светлячки; в
	-- конце трассы — купол-холм (хвост каньона, CanyonThemes tail.dome). Стенка 1 на 45–68 н 00110D, на 68–106 н
	-- 001813–031E18, купол ≥ 90 % тумана.
	[10] = {
		OutdoorAmbient = hex("1E4A30"),
		Ambient = hex("0A1A12"),
		Brightness = 0.5,
		EnvironmentDiffuseScale = 0,
		ColorShift_Top = hex("2E6B3C"), -- зелёный, подбирается калибровкой
		-- 2026-12-05: 0.3 темнит небо и пол (−60): дымка здесь и даёт свет дали; 0.45 → 0.4 (стены +18 по G)
		Atmosphere = { Color = hex("2B6B60"), Decay = hex("4E7754"), Density = 0.4, Offset = 0, Haze = 2, Glare = 0 },
		Bloom = { Intensity = 0.8, Size = 50, Threshold = 0.7 },
		Depth = ZoneAtmosphere.DepthDefault,
		Sky = {
			gradient = { hex("436845"), hex("486E4A"), hex("4E7754"), hex("588463"), hex("568365") },
			skybox = skybox(10),
			celestial = { CelestialBodiesShown = false, StarCount = 0 },
		},
		Particles = {
			kind = "Fireflies",
			shape = "square", -- квадратные (§5.3)
			space = "camera",
			count = 70, -- 8–14 в кадре
			box = Vector3.new(110, 60, 110),
			-- 2026-12-05 (f0520): мягкие точки, как в видео, — не квадратные ореолы-коробки
			core = { 0.45, 0.7 },
			halo = { 1.1, 1.6 },
			haloTransparency = 0.88,
			soft = 4,
			colors = { hex("AFD294"), hex("C9E786"), hex("BEDC95") },
			glow = { hex("647237"), hex("48580C") },
			drift = Vector3.new(0.4, 0.5, 0.2),
			wobble = 1.5,
			seed = 101,
		},
	} :: Profile,
	-- C13 «коралловый риф»: голубое небо без облаков, бело-голубые шарики без дрейфа, 2 острова в дали.
	[11] = {
		OutdoorAmbient = hex("FFF4E0"),
		Ambient = hex("C8B8A0"),
		Brightness = 0.8, -- 0.6–1, по медианам пластов
		EnvironmentDiffuseScale = 0.5,
		ColorShift_Top = hex("FFE8C8"),
		Atmosphere = { Color = hex("C8EDE0"), Decay = hex("3BCAF5"), Density = 0.2, Offset = 0, Haze = 0.6, Glare = 0 },
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
		Bloom = { Intensity = 0.7, Size = 40, Threshold = 0.75 },
		Depth = ZoneAtmosphere.DepthDefault,
		Sky = {
			gradient = {
				hex("0063C0"),
				hex("006CC7"),
				hex("0076CF"),
				hex("0082D6"),
				hex("008EDC"),
				hex("0B9AE1"),
				hex("13A9E8"),
				hex("1EB5ED"),
				hex("2ABDF1"),
				hex("3BCAF5"),
			},
			skybox = skybox(11),
			celestial = { CelestialBodiesShown = false },
		},
		Sun = { dir = Vector3.new(0, 0.84, -0.54) },
		Particles = {
			kind = "Orbs",
			space = "camera", -- 7–9 в кадре
			count = 40,
			box = Vector3.new(110, 60, 110),
			-- 2026-12-05 (f0472): в видео — мелкие светящиеся точки, у нас были белые диски
			core = { 0.35, 0.5 },
			halo = { 0.9, 1.2 },
			haloTransparency = 0.88,
			soft = 4,
			colors = { hex("ECF5F7") },
			glow = { hex("E2E2EC") },
			seed = 111,
		},
		Islands = {
			-- dist ≥ (170 − 3) / sin(pitch): 676 и 1080
			{
				kind = "cone",
				yaw = 10.9,
				pitch = 14.3,
				width = 2.1,
				height = 1.1,
				dist = 1000,
				rock = hex("004C7E"),
				top = hex("66CED4"),
			},
			{
				kind = "cone",
				yaw = 7.2,
				pitch = 8.9,
				width = 2.1,
				height = 1.1,
				dist = 1100,
				rock = hex("7FC7FA"),
				top = hex("7FC7FA"),
				plant = "Tuft",
				plantColors = { hex("7FC7FA") },
			},
		},
	} :: Profile,
	-- C15 «кристальная глубина»: пещера, солнца нет; стены у подножия 000930, всё уходит в дымку 007495; светлячки.
	[12] = {
		OutdoorAmbient = hex("164078"), -- 2026-12-05: пол и даль темнее видео на 25–50
		Ambient = hex("061838"),
		Brightness = 0.7, -- 0.5–1
		EnvironmentDiffuseScale = 0,
		Atmosphere = { Color = hex("1590AA"), Decay = hex("0A7AA8"), Density = 0.3, Offset = 0, Haze = 1.8, Glare = 0 }, -- даль 148CA6 (r0503)
		Bloom = { Intensity = 0.9, Size = 48, Threshold = 0.7 },
		Depth = ZoneAtmosphere.DepthDefault,
		Sky = {
			gradient = {
				hex("005C96"),
				hex("00719D"),
				hex("0084A5"),
				hex("0796AC"),
				hex("17A5B1"),
				hex("28B2B6"),
				hex("39BABB"),
				hex("45BDBE"),
			},
			skybox = skybox(12),
			celestial = { CelestialBodiesShown = false, StarCount = 0 },
		},
		Particles = {
			kind = "Fireflies",
			space = "camera",
			count = 60,
			box = Vector3.new(110, 60, 110),
			-- 2026-12-05 (r0503): мягкие жёлто-зелёные точки, не кольца
			core = { 0.35, 0.55 },
			halo = { 0.9, 1.4 },
			haloTransparency = 0.88,
			soft = 4,
			colors = { hex("E8F0C8"), hex("E7EDF0") },
			glow = { hex("A0C160"), hex("63B166"), hex("449A69") },
			drift = Vector3.new(0.3, 0.4, 0.2),
			wobble = 1.5,
			seed = 121,
		},
		Islands = {
			-- dist ≥ (100.2 − 3) / sin 17.9° = 317; дальний холм-купол по оси (SPEC) — вопрос, не ставится
			{
				kind = "cone",
				yaw = 15.7,
				pitch = 17.9,
				width = 2.5,
				height = 1.0,
				dist = 320,
				rock = hex("099EDD"),
				plant = "Tuft",
				plantColors = { hex("0BABD1") },
			},
		},
	} :: Profile,
}

-- Сияние прежней зоны 5 «Ледник» (профиль с Aurora = true; сейчас ни у одной зоны нет — зона 5 стала каньоном C06).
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

-- Ночное небо боя с псом (D139): грани неба зоны 1, в какой бы зоне ни шёл бой, — синий свет в тени у всех один (D142 п. 12).
ZoneAtmosphere.NightSky = ZoneAtmosphere.SkyIds[1] :: { [string]: string }

-- Гроза сцены босса (D138): вид при силе 1, ложится поверх профиля любой зоны (ZoneAtmosphereController.Storm). Палитра
-- сине-фиолетовая; ClockTime, широту и картинки неба не трогает. Clouds — тёмные, на всё небо.
ZoneAtmosphere.Storm = {
	Lighting = {
		Ambient = Color3.fromHex("4A5088"),
		OutdoorAmbient = Color3.fromHex("5E68B0"),
		ExposureCompensation = -0.75,
		Brightness = 1.1,
		EnvironmentDiffuseScale = 0.3,
		ColorShift_Top = Color3.fromHex("1E2A66"),
	} :: { [string]: any },
	Atmosphere = {
		Color = Color3.fromHex("4B5190"),
		Decay = Color3.fromHex("23264F"),
		Density = 0.36,
		Haze = 1.6,
		Glare = 0,
	} :: { [string]: any },
	Clouds = {
		Cover = 1,
		Density = 0.9,
		Color = Color3.fromHex("3A3F6E"),
	} :: { [string]: any },
}

return ZoneAtmosphere
