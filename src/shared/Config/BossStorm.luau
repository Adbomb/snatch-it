-- Гроза на весь сервер, пока игрок бьётся с Junkyard Dog (D140 п. 2–6): расписание, вид неба, дождь, воронка. Секунды — от начала
-- боя. Молнии и моменты — из assets/audio/tracks/BossStorm.json (дизайнер): гром уже в дорожке BossStorm, отдельно не играть;
-- равенство сверяет scripts/lune/check_boss_fight.luau. Громкость — GameConfig.Sounds.Storm. Картинки — Config/BossFightFx.
-- Правила (доли неба, дождя, вспышек по секунде) — Shared/BossStormRules, у игрока — Controllers/StormController и World/ServerStorm.

local hex = Color3.fromHex

local BossStorm = {}

BossStorm.Length = 120
BossStorm.Peak = { 22.856, 32.943 } -- самое сильное место музыки
BossStorm.Roof = 51.277 -- молния в крышу у бросившего: с этого мига слышна гроза, а не дорожка боя
BossStorm.Clear = { 108.777, 120 } -- тучи расходятся
BossStorm.Dark = 3.5 -- с: небо темнеет с начала грозы
BossStorm.Cut = 5 -- с: гроза уходит раньше времени (подготовка к Судной ночи)
BossStorm.Change = 1.5 -- с: музыка переходит к новой грозе
-- Музыка идёт по часам сервера: ушла дальше — перескочить, ближе — догнать скоростью. Near — первые Settle с звучания (и после
-- смены грозы), потом Far: скачок посреди музыки слышен как заикание, а 0.25 с расхождения — нет (D141).
BossStorm.Sync = { Settle = 1, Near = 0.08, Far = 0.25 }
-- Бросивший после удара в крышу: громкость дорожки боя за Rise, потом общая за Fall.
BossStorm.Rise, BossStorm.Fall = 0.04, 4
BossStorm.HandOver = { 52.6, 53.7 } -- небо боя переходит в небо грозы сервера

BossStorm.Full = 0.8 -- вспышка на всё небо — у молний не слабее; остальные светят в тучах
BossStorm.Lightning = {
	{ t = 3.2, power = 0.5, side = 0.2 },
	{ t = 6.189, power = 0.8, side = -0.2 },
	{ t = 9.52, power = 0.3, side = 0.7 },
	{ t = 12.856, power = 0.6, side = -0.5 },
	{ t = 16.19, power = 0.3, side = 0.6 },
	{ t = 19.52, power = 0.6, side = 0.1 },
	{ t = 22.856, power = 1.0, side = 0 },
	{ t = 26.19, power = 0.4, side = -0.7 },
	{ t = 29.522, power = 0.5, side = 0.4 },
	{ t = 32.943, power = 1.0, side = 0.1 },
	{ t = 36.277, power = 0.4, side = -0.6 },
	{ t = 39.61, power = 0.8, side = 0.2 },
	{ t = 41.277, power = 0.5, side = -0.4 },
	{ t = 42.943, power = 0.6, side = 0.5 },
	{ t = 44.61, power = 0.5, side = -0.2 },
	{ t = 46.277, power = 0.9, side = 0 },
	{ t = 51.277, power = 1.0, side = 0 },
	{ t = 54.61, power = 0.3, side = -0.7 },
	{ t = 57.943, power = 0.6, side = 0.5 },
	{ t = 61.277, power = 0.3, side = -0.4 },
	{ t = 64.61, power = 0.8, side = -0.1 },
	{ t = 67.943, power = 0.3, side = 0.7 },
	{ t = 71.277, power = 0.6, side = -0.6 },
	{ t = 75.426, power = 0.9, side = 0.1 },
	{ t = 80.0, power = 0.3, side = -0.7 },
	{ t = 84.61, power = 0.6, side = 0.4 },
	{ t = 89.61, power = 0.3, side = 0.7 },
	{ t = 92.943, power = 0.7, side = -0.3 },
	{ t = 96.277, power = 0.3, side = 0.6 },
	{ t = 101.277, power = 0.6, side = -0.5 },
	{ t = 104.61, power = 0.4, side = 0.3 },
	{ t = 105.444, power = 0.7, side = 0 },
	{ t = 108.777, power = 0.9, side = 0 },
	{ t = 114.5, power = 0.2, side = 0.8 },
	{ t = 117.8, power = 0.1, side = -0.8 },
}

-- Вид при полной грозе — поверх света любой зоны (ZoneAtmosphereController.Storm): сине-бирюзовый, светлее ночи боя — играть
-- удобно. Меры — кадры «ночь / гроза» в docs/BOSS_STORM_PLAN.md.
BossStorm.Look = {
	Lighting = {
		Ambient = hex("7C8E9C"),
		OutdoorAmbient = hex("7DA0AC"),
		Brightness = 1.3,
		ExposureCompensation = -0.25,
		EnvironmentDiffuseScale = 0.35,
		ColorShift_Top = hex("123A50"),
	} :: { [string]: any },
	Atmosphere = {
		Color = hex("2F6E7E"),
		Decay = hex("123C4C"),
		Density = 0.2,
		Haze = 1.4,
		Glare = 0,
	} :: { [string]: any },
	Clouds = { Cover = 1, Density = 0.9, Color = hex("1C4A5C") } :: { [string]: any },
	ColorCorrection = { Brightness = 0, Contrast = 0.06, Saturation = 0.08 } :: { [string]: any },
	BloomLook = { Intensity = 0.4, Size = 24, Threshold = 1.4 } :: { [string]: any },
	Bloom = 1,
	Sky = "Day",
}
-- Лампа босса на крыше (World/RoofBossLamp, D142 п. 10): Ahead, Above, Range — в наибольших размерах босса, Angle — прожектор;
-- Glow — вид босса → во сколько раз ярче его карта свечения (в ней слабая подсветка меха).
BossStorm.Lamp = {
	Color = hex("FFE3C4"),
	Brightness = 3,
	Ahead = 0.8,
	Above = 0.3,
	Range = 1.6,
	Angle = 90,
	Glow = { [101] = 2.7 } :: { [number]: number },
}
BossStorm.SkyAt = 0.6 -- небо места вместо неба зоны, пока доля грозы не меньше (во дворе ничего не меняется: тучи закрывают его целиком)
-- Вспышка на всё небо: во сколько раз светлее при силе 1.
BossStorm.Flash = { Sun = 1.1, Ambient = 0.7, Clouds = 1.6, Haze = 0.5 }

-- Дождь у камеры: живых частиц (сильное устройство, слабое).
BossStorm.Rain = {
	Speed = Vector3.new(17, -64, 7),
	Far = { Count = { 150, 45 }, Box = 84, Ahead = 34, Size = 7.8, Squash = 0.5, Color = hex("A8E2F0"), O = 0.38 },
	Near = { Count = { 45, 15 }, Box = 26, Ahead = 17, Size = 0.8, Squash = 1.6, Color = hex("C8EEFA"), O = 0.36 },
	Splash = { Count = { 50, 0 }, Box = 36, Color = hex("BFF0FF"), O = 0.5 },
	From = { 0.8, 5 }, -- начинается
	Till = { 106, 114 }, -- кончается
	Roof = 110, -- стадов над камерой ищем крышу: под ней дождя нет (от пола музея до крыши — 104; над двором — небо)
}

-- Воронка туч над каньоном: стоит в той же стороне неба, как бы далеко игрок ни ушёл. Только сильное устройство.
BossStorm.Vortex = {
	-- от камеры; дальше ~700 стадов движок картинки на детали не показывает — в небе пусто
	At = Vector3.new(0, 210, -430),
	Tilt = -12, -- градусов: раструбом к игроку
	Side = 1024, -- сторона детали
	Scale = 0.575,
	Sizes = { 765, 655, 486 },
	Shows = { 1, 0.95, 0.8 },
	Turns = { -0.2, 0.36, 0.62 }, -- рад/с
	Core = 220,
	CoreShow = 0.72,
	From = { 3, 11 },
	Till = { 106, 116 },
}

-- Молния на небе: сторона — как у грома в дорожке (side), от взгляда игрока; закрыта стеной или музеем — ближайшая сторона из
-- Sides (градусы от взгляда), где видны высоты See (доли пути сверху вниз). Hold — столько горит в полную силу, к Life гаснет.
-- Glow — сияние вокруг: во сколько раз шире и насколько видно. Fork — ветка: от какого звена, сколько звеньев.
BossStorm.Bolt = {
	Far = 420,
	Top = 230,
	Low = 15,
	Spread = 34,
	Sides = { 0, 8, -8, 16, -16, 24, -24, 32, -32 },
	See = { 0.2, 0.45, 0.7 },
	Width = 7,
	Glow = { Width = 6, O = 0.45, Color = hex("5FD4FF") },
	Hold = 0.16,
	Life = 0.6,
	Steps = 11,
	Jag = 18,
	Fork = { From = 4, Steps = 4, Reach = 26, Width = 0.5 },
}

return BossStorm
