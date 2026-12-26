--!strict
-- Числа эффектов боя с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md, разделы 4–6). Движения, камера и время ударов — в клипе
-- (Shared/BossFightClip), здесь только вид. Точки — {вправо, вперёд, вверх} от ступней игрока при старте, стадов; T — секунды боя.
-- Картинки: старые — ID из CaptureVfx и BossAura; новые загружены 2026-12-26 (файлы — assets/textures/vfx/boss_fight и
-- art/boss1_comic, в том же порядке, что раздел 8 docs/BOSS_FIGHT_PLAN.md).
-- Ни от чего не зависит.

local Fx = {}

Fx.Uploaded = true
Fx.Textures = {
	Beam = "rbxassetid://139841870542960",
	Swirl = "rbxassetid://88941698650631",
	Spark = "rbxassetid://80397404562262",
	Shock = "rbxassetid://115175338975619",
	Dust = "rbxassetid://125462338350413",
	Glow = "rbxassetid://134301170682817",
	Speed = "rbxassetid://100470853823079",
	Glint = "rbxassetid://120168736017643",
	Streak = "rbxassetid://109734776877204",
	Star = "rbxassetid://79866710951291",
	Smoke = "rbxassetid://88251907710058",
	Aura = "rbxassetid://95333945330440",
	-- новые
	Vortex = "rbxassetid://131469265367270",
	Clouds = "rbxassetid://93350864812391",
	Rain = "rbxassetid://129789311625693",
	Cracks = "rbxassetid://111485391761447",
	Flame = "rbxassetid://115815848709416",
	InkRush = "rbxassetid://86278807323169",
	InkBurst = "rbxassetid://114984184647317",
	InkDots = "rbxassetid://73196005711848",
	InkBolts = "rbxassetid://120866293431439",
	InkMarks = "rbxassetid://114113997863331",
	InkBlot = "rbxassetid://132655299191113",
	InkHole = "rbxassetid://72714965421535",
} :: { [string]: string }

-- Перекраски пса в комиксе: рисунок → карты тела и головы.
Fx.Comic = {
	{ Body = "rbxassetid://135728775314036", Head = "rbxassetid://101204674094625" },
	{ Body = "rbxassetid://89858022727541", Head = "rbxassetid://120456435333266" },
	{ Body = "rbxassetid://82220703829285", Head = "rbxassetid://109768633193864" },
}

-- Слово удара: размер и наклон — точки кадра 960 × 540 и радианы. Не переводится (D139).
Fx.ComicLook = {
	Word = "BAM!",
	WordColor = Color3.fromHex("FFC62E"),
	WordSize = 152,
	WordRoll = -0.12,
	-- вода за стенами каньона (WorldBuilder.BuildWater): |X| её края и высота, с запасом до клетки Terrain
	Water = Vector2.new(43.5, 0),
}

-- Запасы: сколько карточек с каждой картинкой и кубиков живёт сразу (полная и лёгкая версия).
Fx.Pool = {
	Cards = {
		Glow = 48,
		Streak = 120,
		Solid = 100,
		Shock = 22,
		Spark = 14,
		Cracks = 20,
		Aura = 8,
		Glint = 6,
		Swirl = 4,
		Smoke = 16,
		Beam = 6,
	},
	CardsLow = {
		Glow = 14,
		Streak = 28,
		Solid = 18,
		Shock = 8,
		Spark = 6,
		Cracks = 6,
		Aura = 4,
		Glint = 3,
		Swirl = 2,
		Smoke = 4,
		Beam = 4,
	},
	Cubes = 150,
	CubesLow = 50,
	Gain = 1, -- общий множитель яркости карточек
}

-- ── свет и небо (World/BossFightStorm) ─────────────────────────────────────────────────────────────────────────────
local hex = Color3.fromHex

-- Вид зоны ночью (Fight) и после победы (FightWin): поля ZoneAtmosphere.Storm. Bloom — из клипа.
Fx.Fight = {
	Lighting = {
		Ambient = hex("515E68"),
		OutdoorAmbient = hex("4E727C"),
		Brightness = 1.1,
		ExposureCompensation = -0.75,
		EnvironmentDiffuseScale = 0.3,
		ColorShift_Top = hex("0F3A52"),
	} :: { [string]: any },
	Atmosphere = {
		Color = hex("2F8390"),
		Decay = hex("0F4452"),
		Density = 0.36,
		Haze = 1.8,
		Glare = 0,
	} :: { [string]: any },
	Clouds = { Cover = 1, Density = 0.9, Color = hex("1D5A6E") } :: { [string]: any },
	ColorCorrection = { Brightness = -0.01, Contrast = 0.12, Saturation = 0.14 } :: { [string]: any },
}
Fx.FightWin = {
	Lighting = {
		Ambient = hex("8A7A66"),
		OutdoorAmbient = hex("B8A070"),
		Brightness = 1.7,
		ExposureCompensation = -0.4,
		EnvironmentDiffuseScale = 0.6,
		ColorShift_Top = hex("FFC46A"),
	} :: { [string]: any },
	Atmosphere = {
		Color = hex("FFE3B0"),
		Decay = hex("6CC6FF"),
		Density = 0.25,
		Haze = 1.2,
		Glare = 0,
	} :: { [string]: any },
	Clouds = { Cover = 0.45, Density = 0.5, Color = hex("FFECCC") } :: { [string]: any },
	ColorCorrection = { Brightness = 0.02, Contrast = 0.1, Saturation = 0.15 } :: { [string]: any },
}
-- Комикс: бойцы ровным светом, как нарисованы (поля те же).
Fx.Flat = {
	Lighting = {
		Ambient = hex("FFFFFF"),
		OutdoorAmbient = hex("FFFFFF"),
		Brightness = 0,
		ExposureCompensation = 0,
		EnvironmentDiffuseScale = 0,
		EnvironmentSpecularScale = 0,
		ColorShift_Top = hex("000000"),
	} :: { [string]: any },
	Atmosphere = { Density = 0, Haze = 0, Glare = 0 } :: { [string]: any },
	Clouds = { Cover = 1, Density = 0.9, Color = hex("1D5A6E") } :: { [string]: any },
	ColorCorrection = { Brightness = 0, Contrast = 0, Saturation = 0, TintColor = hex("FFFFFF") } :: { [string]: any },
	BloomLook = { Intensity = 0, Size = 24, Threshold = 4 } :: { [string]: any },
	Bloom = 1,
	Sky = "Night",
}
-- Небо: тёмное без картинок — пока гроза сильнее Night, в финале — дневное небо места.
Fx.SkyNight = 0.7
Fx.Bloom = { Intensity = 0.55, Size = 24, Threshold = 1.25 } -- свечение боя: у зон своё, у боя одно
Fx.WinBloom = 0.45 -- свечение кадра в финале: иначе солнце заливает героя
-- Плотность тумана × k на отрезке T: пёс не тонет.
Fx.Thin = { From = 23.67, To = 24.7, K = 0.65 }

-- Сколько света в клипе — «обычно»: день до и после T 20, ночь.
Fx.Sun = { Day = { 2.7, 2.15 }, Night = 1.15, Turn = 20 }
Fx.Hemi = { Day = { 1.5, 2.3 }, Night = 1.15 }

-- Источники: Color — свой (нет — из дорожки), K — сила дорожки → Brightness, Range; Spot — угол, градусы.
Fx.Lights = {
	Lovibum = { Color = hex("B4E2FF"), K = 0.035, Range = 30 },
	Dog = { Color = hex("FF9A1F"), K = 0.035, Range = 60 },
	Player = { Color = hex("1F9DFF"), K = 0.05, Range = 40 },
	Hit = { K = 0.02, Max = 5, Range = 60 },
	Key = { Color = hex("FFDCAE"), K = 1, Range = 40, Spot = 71 },
	RimDog = { K = 0.75, Range = 60, Spot = 57 },
	RimPlayer = { K = 0.75, Range = 60, Spot = 48 },
	Fill = { Color = hex("FFF0DC"), Win = hex("FFE9C8"), K = 1, WinK = 0.8, Range = 60, Spot = 57 },
}

-- Воронка туч: слои одной плоскости (SurfaceGui), стадов.
Fx.Vortex = {
	Size = 2048, -- сторона детали (предел Roblox)
	Canvas = 1024,
	Colors = { hex("1F5A74"), hex("2F7F98"), hex("6CC6D6") },
	Flash = { 1.5, 1.1, 0.8 },
	Core = { hex("7FE6F2"), hex("FFE0A0") },
	Window = hex("D6E4E3"),
	Ring = hex("BFF3FF"),
	Inner = { hex("8FEAFF"), hex("6FC4E8") },
	Brightness = 1.6,
}

-- Ночная волна: детали мира в Radius от точки боя красятся по мере её хода; день возвращается от героя.
Fx.Tint = { Radius = 200, From = Vector3.new(0, 0, -420), Steps = 10, Edge = 30, BackEdge = 7 }

-- Дождь: скорость, размеры; числа — живых частиц (полная, лёгкая).
Fx.Rain = {
	Speed = Vector3.new(17, -64, 7),
	Far = { Count = { 170, 60 }, Box = 84, Ahead = 34, Size = 7.8, Squash = 0.5, Color = hex("A8E2F0"), O = 0.42 },
	Near = { Count = { 60, 24 }, Box = 26, Ahead = 17, Size = 0.8, Squash = 1.6, Color = hex("C8EEFA"), O = 0.4 },
	Splash = { Count = { 90, 20 }, Box = 40, Ahead = 13, Color = hex("BFF0FF"), O = 0.6 },
	Drops = { Count = { 60, 0 }, Color = hex("DFF8FF") },
}

return Fx
