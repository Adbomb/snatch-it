-- Свет по зонам (план docs/LANES_PLAN.md, раздел Б; одобрен владельцем 2026-11-25): у зоны с профилем свет плавно
-- меняется, когда игрок в неё входит, и возвращается к исходному (настройки места) при выходе. Только у клиента.
-- Зона 5 «Ледник»: голубые тени (Ambient, OutdoorAmbient), синеватая дымка с бледным вечерне-фиолетовым горизонтом
-- (Atmosphere: дальний ледник светлее и отделяется от неба), белое не выжигается (ExposureCompensation,
-- ColorCorrection). Aurora — мягкое северное сияние высоко за ледником (решение владельца по снимку: включено или нет).
-- Числа подобраны по кадрам от входа в зону.
-- Зоны 1–4 (Свалка I–IV по видео владельца, docs/LEVELS_VIDEO_SPEC.md §1.6, §2.6, §3.6, §4.6): начальные числа до
-- калибровки кадром (§0.3) — дымка Atmosphere (небо-градиент без картинки — приближённо: Color — горизонт, Decay — верх
-- неба), облака Terrain (Clouds), солнце по направлению GetSunDirection (контроллер подбирает ClockTime и
-- GeographicLatitude), частицы и острова (детали только у клиента, у зоны под камерой). Скайбокс-градиент — только
-- крючок (SkyboxEnabled = false, id пустые: загрузки — §7-5, решение владельца).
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
-- pitch — над горизонтом, градусы), угловая ширина width°, высота — height × ширина; дальность dist — только для
-- дымки (без параллакса: остров двигается вместе с камерой). Сверху — пальма, гриб, кристаллы или пучок.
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

export type Profile = {
	Ambient: Color3?,
	OutdoorAmbient: Color3?,
	ExposureCompensation: number?,
	Brightness: number?,
	Atmosphere: {
		Color: Color3?,
		Decay: Color3?,
		Density: number?,
		Offset: number?,
		Haze: number?,
		Glare: number?,
	}?,
	ColorCorrection: { TintColor: Color3?, Brightness: number?, Contrast: number?, Saturation: number? }?,
	Aurora: boolean?,
	-- небо по видео (сверху вниз) — цель калибровки и данные скайбокса; clouds — облака Terrain
	Sky: {
		gradient: { Color3 },
		clouds: { Cover: number, Density: number, Color: Color3 }?,
		skybox: { [string]: string }?, -- SkyboxBk, SkyboxDn, SkyboxFt, SkyboxLf, SkyboxRt, SkyboxUp
	}?,
	Sun: { dir: Vector3 }?, -- цель Lighting:GetSunDirection()
	Particles: Particles?,
	Islands: { Island }?,
}

local ZoneAtmosphere = {}

ZoneAtmosphere.Fade = 1.5 -- секунд на переход света
ZoneAtmosphere.SkyboxEnabled = false -- скайбоксы-градиенты зон 1–4 (§7-5): включить, когда id загружены

local function hex(h: string): Color3
	return Color3.fromHex(h)
end

-- пустые грани скайбокса (id вписываются после загрузки)
local function skybox(): { [string]: string }
	return { SkyboxBk = "", SkyboxDn = "", SkyboxFt = "", SkyboxLf = "", SkyboxRt = "", SkyboxUp = "" }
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
		OutdoorAmbient = hex("5E6E80"),
		Ambient = hex("3C4650"),
		Atmosphere = { Color = hex("69C3E1"), Decay = hex("0F88DA"), Density = 0.22, Offset = 0, Haze = 0.6, Glare = 0 },
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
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
			skybox = skybox(),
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
			-- 2–4 перевёрнутых конуса: низ песочно-оранжевый, верх зелёный; ширина 3–6°, 21–22° над горизонтом
			{
				kind = "cone",
				yaw = -24,
				pitch = 21.5,
				width = 5,
				height = 1.1,
				dist = 600,
				rock = hex("D99A4E"),
				top = hex("2E9811"),
				plant = "Palm",
				plantColors = { hex("6B3A12"), hex("2E9811") },
			},
			{
				kind = "cone",
				yaw = 9,
				pitch = 22,
				width = 3.5,
				height = 1.1,
				dist = 600,
				rock = hex("D99A4E"),
				top = hex("2E9811"),
				plant = "Mushroom",
				plantColors = { hex("ECE8F1"), hex("C8102E") },
			},
			{
				kind = "cone",
				yaw = 31,
				pitch = 21,
				width = 4.2,
				height = 1.1,
				dist = 600,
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
		OutdoorAmbient = hex("8A6A4A"),
		Ambient = hex("5A4030"),
		Atmosphere = {
			Color = hex("F9BC64"),
			Decay = hex("E16817"),
			Density = 0.34,
			Offset = 0,
			Haze = 2.2,
			Glare = 0.3,
		},
		ColorCorrection = { Saturation = 0.05, TintColor = Color3.new(1, 0.97, 0.92) },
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
			skybox = skybox(),
		},
		Sun = { dir = Vector3.new(0, 0.57, -0.82) }, -- впереди (−Z), высота ≈ 35° — допущение
		Islands = {
			-- X −130 и +143, ≈ 248 над полом, 705–775 впереди; ≈ 35 × 48. Угол — от камеры кадра (14.3 над полом, §2.8):
			-- atan((248 − 14.3) / 740) = 17.5°
			{
				kind = "cone",
				yaw = -10,
				pitch = 17.5,
				width = 2.8,
				height = 1.35,
				dist = 740,
				rock = hex("E6943E"),
				rock2 = hex("E8B55D"),
				top = hex("EDB65E"),
				plant = "Palm",
				plantColors = { hex("8A5A2A"), hex("6B8A1A") },
			},
			{
				kind = "cone",
				yaw = 11,
				pitch = 17.5,
				width = 2.8,
				height = 1.35,
				dist = 740,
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
		OutdoorAmbient = hex("6A5A78"),
		Ambient = hex("40384A"),
		Atmosphere = { Color = hex("74516B"), Decay = hex("2880B6"), Density = 0.26, Offset = 0, Haze = 0.8, Glare = 0 },
		ColorCorrection = { Saturation = 0.05 },
		Sky = {
			gradient = { hex("003F94"), hex("0050A3"), hex("0F68B0"), hex("2880B6"), hex("4B8EBD"), hex("667AA3") },
			clouds = { Cover = 0.45, Density = 0.6, Color = hex("DACBE5") },
			skybox = skybox(),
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
			-- камень 9D6757, по краю верха трава 177F9A, сверху 2 фиолетовых кристалла; 32° над горизонтом, 28° правее
			{
				kind = "cone",
				yaw = 28,
				pitch = 32,
				width = 5.6,
				height = 0.87,
				dist = 533,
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
		OutdoorAmbient = hex("3A2A5A"),
		Ambient = hex("221838"),
		Atmosphere = { Color = hex("5A2CA0"), Decay = hex("404DC3"), Density = 0.45, Offset = 0, Haze = 1.4, Glare = 0 },
		ColorCorrection = { Saturation = 0.05, Contrast = 0.05 },
		Sky = {
			gradient = { hex("8B68B5"), hex("7F5CA6"), hex("404DC3"), hex("3945C2"), hex("3A2CB0"), hex("572B90") },
			clouds = { Cover = 0.5, Density = 0.55, Color = hex("9573BF") }, -- сиренево-розовые вверху
			skybox = skybox(),
		},
		Particles = {
			kind = "Fireflies",
			space = "camera", -- 13–18 в кадре по всей высоте; медленный дрейф вверх и вбок
			count = 30,
			box = Vector3.new(110, 60, 110),
			core = { 1.8, 2.2 }, -- поперечник: ядро ≈ 2.0 (§4.6)
			halo = { 3.3, 4.7 }, -- свечение Ø 3.3–4.7
			haloTransparency = 0.75,
			colors = { hex("A1BED6"), hex("DE92E8"), hex("B3D9E0"), hex("EE97FA") },
			glow = { hex("44828F"), hex("8D5291"), hex("83BAC9"), hex("DC7EEC") },
			drift = Vector3.new(0.4, 0.5, 0.2),
			wobble = 1.5,
			seed = 41,
		},
		Islands = {
			-- положение не замерено (§4.6: оба целиком в дымке) — допущение
			{
				kind = "cone",
				yaw = -22,
				pitch = 14,
				width = 5.6,
				height = 1.1,
				dist = 520,
				rock = hex("6344C7"),
				plant = "Palm",
				plantColors = { hex("4A2C8A"), hex("5A3CB0") },
			},
			{
				kind = "round",
				yaw = 24,
				pitch = 11,
				width = 4,
				height = 0.8,
				dist = 520,
				rock = hex("663CD2"),
				plant = "Tuft",
				plantColors = { hex("5A3CB0") },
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
