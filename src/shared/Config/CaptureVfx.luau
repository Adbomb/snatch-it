--!strict
-- Набор эффектов «Поимка» (D75, решение владельца 2026-11-29): свои текстуры поимки и показа вместо встроенных
-- текстур Roblox. Картинки — assets/textures/vfx/capture (scripts/blender/capture_vfx_textures.py), белые: цвет под
-- редкость задаёт игра. ID — после загрузки (каждую картинку владелец видит до неё), список — IDS.md рядом с
-- картинками. Пустой ID — вместо своей текстуры встроенная (искры, дым) или старый способ (трещины-детали).
-- Числа частиц, времена и пост-эффекты — здесь же. Ни от чего не зависит.

local CaptureVfx = {}

-- Asset ID картинок набора (rbxassetid). Пусто — ещё не загружена.
CaptureVfx.Textures = {
	Beam = "139841870542960", -- beam_strip: лента энергии луча, бесшовная (Beam.Texture, бежит к Ловибуму)
	Swirl = "88941698650631", -- swirl_4x4: вихрь-спираль, флипбук 4×4
	Spark = "80397404562262", -- spark: искра-звёздочка
	Shock = "115175338975619", -- shock_ring: ударная волна-кольцо
	Dust = "125462338350413", -- dust_4x4: клубы пыли, флипбук 4×4
	Cracks = "124384107714328", -- cracks_3x1: светящиеся трещины, 3 стадии в ряд
	Glow = "134301170682817", -- glow: мягкое свечение
	Speed = "100470853823079", -- speed_lines: полосы скорости (экранная накладка)
	Glint = "120168736017643", -- plate_glint: блик алмазной грани
	Shimmer = "131934553449803", -- plate_shimmer_2x2: мифическое сияние, 4 вида
}

-- Запасные встроенные текстуры Roblox (пока своей нет); у свечения запасной нет — слой пропускается.
CaptureVfx.Fallback = {
	Spark = "rbxasset://textures/particles/sparkles_main.dds",
	Dust = "rbxasset://textures/particles/smoke_main.dds",
}

-- Слои событий: на каждом событии 2–3 эмиттера (ядро, искры, дым). count — частиц на высокой графике, на низкой —
-- × Low.Particles; size — стадов (× масштаб события); speed — стад/с; life — секунд.
CaptureVfx.Events = {
	Land = { -- удар Ловибума о трассу
		layers = {
			{ layer = "Dust", count = 8, size = 2.6, speed = 7, life = 1.1 },
			{ layer = "Spark", count = 6, size = 0.9, speed = 14, life = 0.5 },
		},
		ring = { from = 1, to = 7, time = 0.5 },
	},
	Reveal = { -- карточка полного шоу
		layers = {
			{ layer = "Glow", count = 1, size = 9, speed = 0, life = 0.5 },
			{ layer = "Spark", count = 18, size = 1.1, speed = 18, life = 0.9 },
		},
	},
	Pop = { -- существо влетело, Ловибум захлопнулся
		layers = {
			{ layer = "Glow", count = 1, size = 8, speed = 0, life = 0.4 },
			{ layer = "Spark", count = 20, size = 1, speed = 24, life = 0.7 },
			{ layer = "Dust", count = 4, size = 1.6, speed = 5, life = 0.8 },
		},
		ring = { from = 1, to = 10, time = 0.55 },
	},
	Click = { -- щелчок после третьего качания
		layers = {
			{ layer = "Glow", count = 1, size = 5, speed = 0, life = 0.3 },
			{ layer = "Spark", count = 16, size = 0.8, speed = 22, life = 0.6 },
		},
		ring = { from = 1, to = 9, time = 0.45 },
	},
	Dust = { -- из-под лап при сопротивлении
		layers = {
			{ layer = "Dust", count = 2, size = 1.2, speed = 3, life = 0.9 },
		},
	},
	Thud = { -- прыжок босса на трассу
		layers = {
			{ layer = "Dust", count = 16, size = 3.2, speed = 12, life = 1.4 },
			{ layer = "Spark", count = 8, size = 1.2, speed = 16, life = 0.6 },
		},
		ring = { from = 2, to = 22, time = 0.7 },
	},
	Break = { -- босс вырвался, луч лопнул
		layers = {
			{ layer = "Glow", count = 1, size = 6, speed = 0, life = 0.3 },
			{ layer = "Spark", count = 24, size = 0.9, speed = 30, life = 0.6 },
			{ layer = "Dust", count = 5, size = 1.8, speed = 6, life = 0.8 },
		},
	},
	Caught = { -- «ПОЙМАН!»
		layers = {
			{ layer = "Glow", count = 1, size = 14, speed = 0, life = 0.6 },
			{ layer = "Spark", count = 30, size = 1.2, speed = 34, life = 0.9 },
		},
		ring = { from = 2, to = 60, time = 0.9 },
	},
}

-- Вихрь вокруг существа при затягивании (флипбук OneShot): размер — × рост существа.
CaptureVfx.Swirl = { Size = 1.6, Life = 0.9, Count = 3 }
-- Луч: длина одного повтора ленты (стадов) и скорость бега к Ловибуму (стад/с).
CaptureVfx.Beam = { Length = 4, Speed = 3 }
-- Мягкое свечение Ловибума (× его рост) и плиты (× радиус); прозрачность.
CaptureVfx.Glow = { Ball = 2.6, Plate = 2.6, Alpha = 0.55 }
-- Блики плиты (Золотой и выше): частиц в секунду, размер (стадов).
CaptureVfx.Plate = {
	Gold = { texture = "Glint", rate = 3, size = 1 },
	Mythic = { texture = "Shimmer", rate = 4, size = 2.6 },
	Diamond = { texture = "Glint", rate = 7, size = 1.3 },
}
-- Полосы скорости: прозрачность в полёте (на пике) и на рывках.
CaptureVfx.Speed = { Flight = 0.55, Yank = 0.4 }

-- Пост-эффекты (только у бросающего): Bloom на вспышках, «удар» ColorCorrection (насыщенность и контраст на Punch
-- секунд), размытие фона на боссе (DepthOfField), замедление в финале (доля скорости, секунд).
CaptureVfx.Post = {
	Bloom = { Intensity = 1.4, Size = 32, Threshold = 0.9, Time = 0.35 },
	Punch = { Saturation = 0.35, Contrast = 0.25, Time = 0.2 },
	Focus = { FarIntensity = 0.55, NearIntensity = 0, InFocus = 8 },
	Slow = { Scale = 0.3, Time = 0.5 },
}

-- «Эпичность» экрана по ступеням сцены поимки D79 (World/CaptureGrade; ступень — Shared/CaptureScene).
-- ColorCorrection: Saturation, Contrast, Tint — доля цвета ступени в TintColor, Brightness. Spots — лучей за
-- монстром, Spin — их вращение, °/с. Trauma — «травма» тряски на ударе (тряска = травма², Shake ниже). Pulse —
-- импульс яркости на ударе раскрытия (< 0.1 — по WCAG не вспышка). Flashes — план вспышек цветом ступени:
-- { at = метка Timeline, dt? = с после неё, alpha, full? — полноэкранная }; не больше 3 в любую секунду,
-- полноэкранная — не чаще раза в секунду (UITokens.Throw.FlashFullEvery), не полноэкранная — по краям экрана; метки
-- не из плана (хлопок, счёт, разрывы луча) и сверх бюджета — импульс яркости Pulse (0 — Comfort.FlashPulse).
-- Trauma — на ударах раскрытия, хлопка и щелчка (World/CaptureGrade). SlowScale — множитель часов сцены на
-- замедлении ступени (когда и сколько — Throw.Show.Scene.Tiers[ступень].Slow). Края экрана — UITokens.Throw.VignetteTier.
CaptureVfx.Grade = {
	Common = {
		Saturation = 0.05,
		Contrast = 0.04,
		Tint = 0,
		Brightness = 0,
		Spots = 0,
		Spin = 0,
		Trauma = 0.15,
		Pulse = 0.08,
		Flashes = {},
		SlowScale = 1,
	},
	Rare = {
		Saturation = 0.12,
		Contrast = 0.08,
		Tint = 0.1,
		Brightness = 0,
		Spots = 4,
		Spin = 0,
		Trauma = 0.3,
		Pulse = 0,
		Flashes = { { at = "Reveal", alpha = 0.35 } },
		SlowScale = 1,
	},
	Epic = {
		Saturation = 0.3,
		Contrast = 0.15,
		Tint = 0.22,
		Brightness = -0.04,
		Spots = 10,
		Spin = 12,
		Trauma = 0.6,
		Pulse = 0,
		Flashes = { { at = "Reveal", alpha = 0.5, full = true }, { at = "Click", alpha = 0.4 } },
		SlowScale = 0.3,
	},
	-- второй акт: как прежний setMood с цветом босса (Mood.Tint*); вспышек 3 — прыжок, полная мощность (Try3),
	-- «ПОЙМАН!»; разрывы луча (прежде вспышки) — импульс яркости (ответ 11 владельца: безопасность важнее; шаг 4)
	Boss = {
		Saturation = 0.15,
		Contrast = 0.18,
		Tint = 0.45,
		Brightness = -0.22,
		Spots = 0, -- свои лучи и молнии второго акта
		Spin = 0,
		Trauma = 0.9,
		Pulse = 0,
		Flashes = {
			{ at = "Thud", alpha = 0.6 },
			{ at = "Try3", alpha = 0.5 },
			{ at = "Caught", alpha = 0.8, full = true },
		},
		SlowScale = 0.3, -- = Post.Slow.Scale
	},
}
-- Тряска по «травме» (World/CaptureGrade): при травме 1 — поворот до MaxAngle° и сдвиг до MaxShift стада (сила ∝
-- травма²); травма спадает на Decay в секунду; Rate — скорость плавного шума тряски (колебаний в секунду, порядок).
CaptureVfx.Shake = { MaxAngle = 3, MaxShift = 0.35, Decay = 1.8, Rate = 14 }
-- Прежнее «настроение» показа (Scene.Pov = false; бывший setMood ThrowController, теперь CaptureGrade.Mood): при k = 1
-- яркость Brightness, контраст Contrast, насыщенность Saturation; во втором акте с цветом босса — TintBrightness,
-- TintSaturation и доля цвета Tint. Числа прежние.
CaptureVfx.Mood = {
	Brightness = -0.1,
	Contrast = 0.18,
	Saturation = 0.4,
	TintBrightness = -0.22,
	TintSaturation = 0.15,
	Tint = 0.45,
}
-- Настройки игрока «меньше вспышек» и «меньше тряски» (ответ 15 владельца — делаем; по умолчанию выключены):
-- LessFlashes — вспышки ступени заменяются импульсом яркости FlashPulse (< 0.1); LessShake — травма × ShakeScale,
-- остановка кадра и замедление остаются.
CaptureVfx.Comfort = { LessFlashes = false, LessShake = false, FlashPulse = 0.08, ShakeScale = 0.25 }

-- Фирменные жесты в такте перед раскрытием (D79, владелец 2026-12-02; World/CaptureGesture). Размеры и скорости — в
-- стадах скелета (умножаются на масштаб модели), углы — градусы вокруг оси «вправо» модели (> 0 — назад, вверх).
-- Вид — по концептам (scripts/blender/pilot/*.py, гэг-эффекты в модель не идут — MONSTER_PIPELINE §4): Plastic, вода —
-- цвет воды концепта. Motor — сустав жеста (Pop — подъём крышки, стад).
CaptureVfx.Gag = {
	-- Верблюжонок: крышка фляги откидывается назад на привязи, из горлышка — брызги (canteen_camel.py: капля r 0.085 × 1.35)
	CanteenCamel = {
		Kind = "Cap",
		Motor = "Cap",
		From = "Canteen",
		Angle = 115,
		Pop = 0.12,
		Drops = 7,
		Size = 0.22,
		Up = 9,
		Spread = 3.2,
		Gravity = 38,
		Life = 0.9,
		Water = Color3.fromHex("6FD6FF"),
		Shine = Color3.fromHex("D8FBFF"),
	},
	-- Скорпион: хвост наклоняет лейку, три струйки дугой на свой цветок (can_scorpion.py: 3 струи, капли r 0.075–0.085,
	-- изгиб 0.35, разнос ±0.16)
	CanScorpion = {
		Kind = "Water",
		Motor = "Tail2",
		Angle = -28,
		Can = "Can",
		Flower = "ClawR",
		Streams = 3,
		Drops = 5,
		Size = 0.17,
		Offset = 0.16,
		Bulge = 0.35,
		Flight = 0.3,
		Spacing = 0.05,
		Water = Color3.fromHex("6FD6FF"),
		-- камера такта сбоку (дизайнер 2026-12-02: спереди цветок закрывает лейку): поворот вокруг точки взгляда на
		-- Yaw° к стороне цветка, держится, пока летят струи, затем за Back с — обратно к кадру карточки
		View = { Yaw = 35, Back = 0.5 },
	},
	-- Автомат: лоток-челюсть хлопает и выплёвывает батончик (devourer_vending.py: 0.40 × 0.12 × 0.18, середина 0.12,
	-- жёлтые концы 0.07, обёртка 7B3FC4)
	DevourerVending = {
		Kind = "Candy",
		Motor = "Jaw",
		Angle = -35,
		Bar = Vector3.new(0.4, 0.12, 0.18),
		-- в кадре показа батончик концепта мелок: Grow — крупнее для читаемости; Count — сколько вылетает (концепт:
		-- 2–3 на бегу), разлёт в стороны от корпуса на Side
		Grow = 1.5,
		Count = 2,
		Side = 0.8,
		Band = 0.12,
		Ends = 0.07,
		Wrap = Color3.fromHex("7B3FC4"),
		Middle = Color3.fromHex("FFFFFF"),
		Tips = Color3.fromHex("FFC93C"),
		Ahead = 6,
		Up = 7,
		Spin = 14,
		Gravity = 38,
		Bounce = 0.35,
		Life = 1.3,
	},

	-- ── Свалка (D82 п. 8: жест у всех, у кого он придуман в концепте; у Свалки — у всех) ──
	-- Kind = "Moves" — жест частями скелета, по концепту (scripts/blender/pilot/junk_*.py, «Гэг»). Своё время в
	-- секундах от начала такта (а не доли Beat): такт обычной ступени — 0.15 с (владелец: 0.15–0.3 с, не растёт), а
	-- жест в 2–3 движения читается от ~0.5 с, и удлинить такт Common на длину жеста нельзя (сцена 3.77 с → 4.3 с при
	-- пределе 4.0 с, ответ 12). Поэтому жест начинается в такте и доигрывает на карточке (монстр в кадре карточки):
	-- Time — не дольше Beat + Hold обычной ступени (0.15 + 0.6 с; проверка check_capture_scene), к втягиванию он
	-- закончен. Moves — движения: Motor — сустав; Axis — ось поворота в осях скелета (лицо +Z, верх +Y; поворот —
	-- после позы клипа, Motor6D.Transform); Angle — градусы (у Spin — градусов в секунду на пике); Shift — сдвиг, стад
	-- скелета (× масштаб модели); At / Len — начало и длина от начала такта, с; In / Out — нарастание и спад, с.
	-- Shape: Hold — раскрыться и держать; Wave — качание с частотой Rate в секунду; Hops — Count толчков (Alternate —
	-- наклон через раз в другую сторону, Shift — на каждом толчке); Spin — раскрутка (угол копится, после жеста
	-- деталь остаётся, где остановилась). Like — клип, в котором сустав отклоняется в ту же сторону (check_capture_scene
	-- сверяет знак: челюсть открывается туда же, куда на бегу). Puffs — клубы пара (Plastic, белые, тают): From —
	-- деталь, Front — с переднего края детали, иначе с верха; At — когда; Count, Size, Rise (стад/с вверх), Spread
	-- (стад/с вбок), Grow (во сколько раз растут), Life (с).
	-- Сапог-такса «сапог просит каши» (junk_boot_dachshund.py, поза gag: jaw 32°, уши 45°, хвост 35°, брови +0.07):
	-- подошва-челюсть распахивается, уши-лоскуты взлетают, хвост-носок виляет, брови вверх. Языка нет (D83 п.6):
	-- сверху на подошве — тёмный рот в карте цвета.
	JunkBootDachshund = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 32,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.new(0.45, 0, 0.89),
				Angle = 45,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.25,
				Like = "run",
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.new(0.45, 0, -0.89),
				Angle = 45,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.25,
				Like = "run",
			},
			{
				Motor = "Tail",
				Shape = "Wave",
				Axis = Vector3.yAxis,
				Angle = 35,
				Rate = 4,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.15,
			},
			{
				Motor = "BrowL",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.07, 0),
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "BrowR",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.07, 0),
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.2,
			},
		},
	},
	-- Ведро-ёж (junk_bucket_hedgehog.py): носок на прищепке откидывается, как на бегу, и машет из стороны в сторону —
	-- «привет!» (мах вокруг оси спины).
	JunkBucketHedgehog = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Sock",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -30,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Sock",
				Shape = "Wave",
				Axis = Vector3.zAxis,
				Angle = 40,
				Rate = 3,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.15,
			},
		},
	},
	-- Банка-краб (junk_can_crab.py): заводной ключ раскручивается вовсю (ось и сторона — как в клипе покоя), крышка-рот
	-- клацает в такт клешням (3 раза).
	JunkCanCrab = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Key",
				Shape = "Spin",
				Axis = Vector3.new(0, 0, -1),
				Angle = 1080,
				At = 0,
				Len = 0.7,
				In = 0.2,
				Out = 0.2,
				Like = "idle",
			},
			{
				Motor = "Jaw",
				Shape = "Hops",
				Axis = Vector3.xAxis,
				Angle = 22,
				Count = 3,
				At = 0.05,
				Len = 0.6,
				Like = "run",
			},
			{
				Motor = "ClawL",
				Shape = "Hops",
				Axis = Vector3.yAxis,
				Angle = 25,
				Count = 3,
				At = 0.05,
				Len = 0.6,
				Like = "struggle",
			},
			{
				Motor = "ClawR",
				Shape = "Hops",
				Axis = Vector3.new(0, -1, 0),
				Angle = 25,
				Count = 3,
				At = 0.05,
				Len = 0.6,
				Like = "struggle",
			},
		},
	},
	-- Чайник-утконос «закипел» (junk_kettle_platypus.py): крышка-шапочка 3 раза подпрыгивает и дребезжит, наклоняясь то
	-- в одну, то в другую сторону; клюв приоткрывается, как свисток; пар из-под крышки и из клюва — эффект игры.
	JunkKettlePlatypus = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Cap",
				Shape = "Hops",
				Axis = Vector3.zAxis,
				Angle = 10,
				Alternate = true,
				Shift = Vector3.new(0, 0.16, 0),
				Count = 3,
				At = 0,
				Len = 0.6,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 18,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
		},
		Puffs = {
			{ From = "Cap", At = 0.05, Count = 4, Size = 0.3, Rise = 3, Spread = 1.2, Grow = 2.2, Life = 0.7 },
			{
				From = "Jaw",
				Front = true,
				At = 0.15,
				Count = 3,
				Size = 0.22,
				Rise = 2,
				Spread = 0.8,
				Grow = 2,
				Life = 0.6,
			},
		},
		Steam = Color3.fromHex("F4F8FF"),
	},
	-- Кастрюля-жаба (junk_pot_toad.py, поза pov: язык сдвиг 0.8, поворот −26°): крышка-рот приоткрывается, язык-половник
	-- выстреливает вперёд и вверх «шлёп!» и втягивается раньше, чем крышка закрывается (иначе ручка пройдёт сквозь нёбо).
	JunkPotToad = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 24,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Tongue",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -26,
				Shift = Vector3.new(0, 0, 0.8),
				At = 0.05,
				Len = 0.5,
				In = 0.07,
				Out = 0.15,
			},
		},
	},
	-- Шина-черепаха (junk_tire_turtle.py): колёсный диск раскручивается всё быстрее (ось и сторона — как в клипе покоя),
	-- черепаха гордо задирает голову.
	JunkTireTurtle = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Hub",
				Shape = "Spin",
				Axis = Vector3.new(0, 0.95, 0.31),
				Angle = 1440,
				At = 0,
				Len = 0.7,
				In = 0.45,
				Out = 0.15,
				Like = "idle",
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 12,
				At = 0.05,
				Len = 0.65,
				In = 0.15,
				Out = 0.2,
			},
		},
	},
	-- ── Свалка, пачка 2 (D83 п.8): углы и сдвиги — поза gag концепта против idle, пересчитанные в суставы игры
	-- (оси Roblox, точки вращения rig.json; поворот головы и корпуса к камере не берём — его делает игра).
	-- Коробка-кот «коробка закрылась» (junk_box_cat.py, поза gag: уши 156° вперёд-вниз и к шву 0.05, голова кивок 4°
	-- и ниже на 0.1, хвост виляет 30° и поднят 10°): клапаны-уши складываются крышкой на морду (150° — предел жеста;
	-- сдвиг — шарнир уха по ребру головы и к шву), кот втягивает голову, хвост виляет. Веки-прищур — без движения:
	-- полоска век при сдвиге легла бы поперёк глаза.
	JunkBoxCat = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.new(0.996, -0.087, 0.023),
				Angle = 150,
				Shift = Vector3.new(-0.039, 0.136, 0.049),
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.new(0.996, 0.087, -0.023),
				Angle = 150,
				Shift = Vector3.new(0.039, 0.136, 0.049),
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 4,
				Shift = Vector3.new(0, -0.1, 0),
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Wave",
				Axis = Vector3.yAxis,
				Angle = 30,
				Rate = 3,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.15,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 10,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.2,
			},
		},
	},
	-- Лампочка-цыплёнок «лампочку выкрутили» (junk_bulb_chick.py, поза gag: цоколь поворот 120°, крен 40°, вбок 0.66,
	-- вверх 0.36; помпон вверх 0.52; крылья 48° (покой 14°); клюв 26°): цоколь откручивается, потом выскочивший помпон
	-- сбивает его набок (крен и сдвиг — первым движением: сначала поворот, затем сдвиг и крен); помпон едет на цоколе,
	-- поэтому его движение — обратное к цоколю плюс подъём (в позе — ровно вверх над колбой); крылышки вверх, клюв
	-- раскрыт — «идея!».
	JunkBulbChick = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Cap",
				Shape = "Hold",
				Axis = Vector3.new(0, 0, -1),
				Angle = 40,
				Shift = Vector3.new(0.66, 0.36, 0),
				At = 0.12,
				Len = 0.58,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "Cap",
				Shape = "Hold",
				Axis = Vector3.yAxis,
				Angle = 120,
				At = 0,
				Len = 0.7,
				In = 0.2,
				Out = 0.2,
			},
			{
				Motor = "Tuft",
				Shape = "Hold",
				Axis = Vector3.new(-0.336, -0.922, 0.194),
				Angle = 124,
				Shift = Vector3.new(0.349, -0.334, -0.605),
				At = 0.12,
				Len = 0.58,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "WingL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 34,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "WingR",
				Shape = "Hold",
				Axis = Vector3.new(0, 0, -1),
				Angle = 34,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 26,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
		},
	},
	-- Вилка-цапля «камертон» (junk_fork_heron.py, поза gag: правая нога поджата под живот — бедро 99°, голень 128°,
	-- стопа 125°; хохолок дыбом 25° вокруг оси повёрнутой головы; клюв сомкнут): цапля встаёт на одну ногу, хохолок
	-- дыбом, зубцы вилки дрожат (дрожь — эффект игры по концепту: 4 толчка нижней половины клюва на 4°). Наклон
	-- корпуса 4° и шея −4° в позе гасят друг друга — их нет.
	JunkForkHeron = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "ThighR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 99,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "ShinR",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 128,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FootR",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 125,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Crest",
				Shape = "Hold",
				Axis = Vector3.new(0.643, 0, 0.766),
				Angle = 25,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Jaw",
				Shape = "Hops",
				Axis = Vector3.new(0.643, 0, 0.766),
				Angle = 4,
				Count = 4,
				At = 0.2,
				Len = 0.4,
				Like = "run",
			},
		},
	},
	-- Пружина-кузнечик «взвёл пружины» (junk_spring_hopper.py, поза gag: корпус ниже на 0.55 и носом вверх на 22°,
	-- задние голени-пружины сжаты 2.16 → 1.25, задние лапы шире, голова кивок 10°, усики вперёд 24°): садится на
	-- задние, нижние половины пружин въезжают в верхние, усики вперёд, в конце — короткий подскок на месте. Ноги — по
	-- позе (бедро, голень и сдвиг нижней половины пружины к лапе на земле). Брюшко в игре не сжимается: подъём 55°
	-- вместо 82° — при 82° несжатое брюшко торчит за головой, ниже 50° уходит под пол.
	JunkSpringHopper = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Body",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 22,
				Shift = Vector3.new(0, -0.594, 0),
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Body",
				Shape = "Hops",
				Shift = Vector3.new(0, 0.3, 0),
				Count = 1,
				At = 0.5,
				Len = 0.2,
			},
			{
				Motor = "FemurL1",
				Shape = "Hold",
				Axis = Vector3.new(-0.746, 0.056, 0.664),
				Angle = 32,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FemurR1",
				Shape = "Hold",
				Axis = Vector3.new(-0.746, -0.056, -0.664),
				Angle = 32,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "TibiaL1",
				Shape = "Hold",
				Axis = Vector3.new(0.913, -0.115, -0.392),
				Angle = 62,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "TibiaR1",
				Shape = "Hold",
				Axis = Vector3.new(0.913, 0.115, 0.392),
				Angle = 62,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FemurL2",
				Shape = "Hold",
				Axis = Vector3.new(0.325, -0.039, 0.945),
				Angle = 63,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FemurR2",
				Shape = "Hold",
				Axis = Vector3.new(0.325, 0.039, -0.945),
				Angle = 63,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "TibiaL2",
				Shape = "Hold",
				Axis = Vector3.new(-0.016, -0.175, -0.984),
				Angle = 56,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "TibiaR2",
				Shape = "Hold",
				Axis = Vector3.new(-0.016, 0.175, 0.984),
				Angle = 56,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FemurL3",
				Shape = "Hold",
				Axis = Vector3.new(0.461, 0.784, -0.415),
				Angle = 20,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FemurR3",
				Shape = "Hold",
				Axis = Vector3.new(0.461, -0.784, 0.415),
				Angle = 20,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "TibiaL3",
				Shape = "Hold",
				Axis = Vector3.new(-0.018, -0.102, 0.995),
				Angle = 29,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "TibiaR3",
				Shape = "Hold",
				Axis = Vector3.new(-0.018, 0.102, -0.995),
				Angle = 29,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FootL3",
				Shape = "Hold",
				Shift = Vector3.new(-0.027, 0.904, 0.092),
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "FootR3",
				Shape = "Hold",
				Shift = Vector3.new(0.027, 0.904, 0.092),
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 10,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "AntennaL",
				Shape = "Hold",
				Axis = Vector3.new(0.923, 0.081, -0.376),
				Angle = 26,
				At = 0.05,
				Len = 0.65,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "AntennaR",
				Shape = "Hold",
				Axis = Vector3.new(0.923, -0.081, 0.376),
				Angle = 26,
				At = 0.05,
				Len = 0.65,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 55,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
		},
	},
	-- Тостер-бульдог «тосты готовы» (junk_toaster_bulldog.py, поза gag: рычажок-хвост 40°, тосты-уши выпрыгивают на
	-- 0.3 ± 0.07 с наклоном −12° и назад 10° / 16°, брови вверх 0.07, лоток-челюсть 26°): рычажок щёлкает вверх, тосты
	-- выскакивают из щелей (D84), брови вверх, лоток отваливается; пар из щелей — эффект игры по концепту. Наклон
	-- корпуса −4° — без движения (ноги не переставляются). Язык на лотке — эффект концепта, в модели его нет.
	JunkToasterBulldog = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 40,
				At = 0,
				Len = 0.7,
				In = 0.06,
				Out = 0.2,
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.new(0.365, 0.006, 0.931),
				Angle = 28,
				Shift = Vector3.new(0.034, 0.431, -0.011),
				At = 0.06,
				Len = 0.64,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.new(0.975, 0.188, -0.122),
				Angle = 16,
				Shift = Vector3.new(-0.002, 0.272, -0.02),
				At = 0.06,
				Len = 0.64,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.084, 0),
				At = 0.06,
				Len = 0.64,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 26,
				At = 0.1,
				Len = 0.6,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
		},
		Puffs = {
			{ From = "EarL", At = 0.12, Count = 3, Size = 0.25, Rise = 2.5, Spread = 0.8, Grow = 2, Life = 0.6 },
			{ From = "EarR", At = 0.16, Count = 3, Size = 0.25, Rise = 2.5, Spread = 0.8, Grow = 2, Life = 0.6 },
		},
		Steam = Color3.fromHex("F4F8FF"),
	},
	-- Пылесос-муравьед «пропылесосил» (junk_vacuum_anteater.py, поза gag: морда-трубка задрана — кивок −72° вокруг оси
	-- головы, повёрнутой в покое на 15°; телескоп выдвинут на 0.05; щётка щетиной к зрителю; крышка пылесборника 35°;
	-- шнур-хвост вверх 25°): морда-трубка задирается, телескоп выдвигается, щётка поворачивается щетиной вперёд,
	-- крышка подскакивает 2 раза, шнур вверх; облачко пыли из щётки — эффект игры по концепту (серые клубы).
	JunkVacuumAnteater = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-0.966, 0, 0.259),
				Angle = 72,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Wand",
				Shape = "Hold",
				Shift = Vector3.new(0.011, -0.038, 0.041),
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "Brush",
				Shape = "Hold",
				Axis = Vector3.new(0.968, -0.009, -0.249),
				Angle = 60,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Lid",
				Shape = "Hops",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 35,
				Count = 2,
				At = 0.05,
				Len = 0.6,
				Like = "run",
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 25,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
			},
		},
		Puffs = {
			{ From = "Brush", At = 0.2, Count = 4, Size = 0.25, Rise = 1.5, Spread = 1.2, Grow = 2.2, Life = 0.7 },
		},
		Steam = Color3.fromHex("C9C2B8"),
	},
	-- ── Свалка, пачка 3 (Rare, D89): жесты по позам gag концептов ──
	-- Холодильник-медведь «ночной перекус» (junk_fridge_bear.py, поза gag: дверца-живот 108°, голова вниз 24°, брови
	-- +0.06, правая лапа к рыбе, левая держит дверцу): дверца-живот распахивается на петлях слева (D90: шире — 100°,
	-- ниша запечена отдельно светлой — лампочка и еда видны), голова наклоняется вниз и к дверце, левая лапа тянется к ней,
	-- брови вверх. Свет лампочки — только в карте (без источника света); гул компрессора и пар холода — нет.
	JunkFridgeBear = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Door",
				Shape = "Hold",
				Axis = Vector3.yAxis,
				Angle = 100,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.06, 0),
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				-- кивок вниз (+X) и поворот к дверце (+Y: лицо к левому боку +X, где петли) одной осью; в клипах кивка
				-- вниз нет (на бегу голова поднимается) — без Like
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(0.77, 0.64, 0),
				Angle = 22,
				At = 0.08,
				Len = 0.62,
				In = 0.15,
				Out = 0.2,
			},
			{
				-- левая лапа (сторона дверцы) тянется вперёд к дверце — ось маха как на бегу
				Motor = "ArmUpperL",
				Shape = "Hold",
				Axis = Vector3.new(-0.93, -0.07, -0.37),
				Angle = 45,
				At = 0.12,
				Len = 0.58,
				In = 0.15,
				Out = 0.2,
				Like = "run",
			},
			{
				-- локоть разгибается — лапа вытянута к дверце
				Motor = "ArmLowerL",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 15,
				At = 0.12,
				Len = 0.58,
				In = 0.15,
				Out = 0.2,
				Like = "run",
			},
		},
	},
	-- Стиралка-сова «стирка закончилась» (junk_washer_owl.py, поза gag: дверца на петле 100°, пена выдвинута из
	-- корпуса на (−0.12, −0.62, −0.32), клюв 36°, брови вверх 0.1 / 0.18, веко ручки поднято (0.33 → 0), барабан
	-- провёрнут 150°, крылья 38° (покой 4°), ушки торчком): дверца-иллюминатор распахивается моноклем, следом из
	-- барабана вываливается пена (Foam в покое спрятана в корпусе), барабан-зрачок прокручивается, клюв раскрыт —
	-- «ух!», брови и веко вверх, крылья приподняты. Поворот корпуса на 22° — без движения (ноги не переставляются).
	-- Брови — одна деталь: наклон «внутренние концы вверх» не повторить, только подъём.
	JunkWasherOwl = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Door",
				Shape = "Hold",
				Axis = Vector3.new(0, -1, 0),
				Angle = 100,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Foam",
				Shape = "Hold",
				Shift = Vector3.new(-0.12, -0.32, 0.62),
				At = 0.1,
				Len = 0.6,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Drum",
				Shape = "Spin",
				Axis = Vector3.zAxis,
				Angle = 720,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.25,
				Like = "run",
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 36,
				At = 0.08,
				Len = 0.62,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.14, 0),
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Lids",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.12, 0),
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "WingL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 34,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "WingR",
				Shape = "Hold",
				Axis = Vector3.new(0, 0, -1),
				Angle = 34,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.new(0.8, 0, 0.6),
				Angle = 10,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.new(0.8, 0, -0.6),
				Angle = 10,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
		},
	},
	-- Кресло-бегемот «Пора вздремнуть» (junk_armchair_hippo.py, поза gag: голова вверх 14°, зевок — челюсть 30° (D89),
	-- веки закрыты, уши назад 28°, хвост-кисточка вверх 30°, пружины на спине выстреливают выше спинки): морда
	-- задирается, пасть медленно зевает, веки прикрываются (в модели веко — накладка над глазом: сдвиг вниз, как
	-- моргание в idle), уши прижимаются, пружины 2 раза выпрыгивают из дыры сиденья «бойн» с наклоном наружу (в модели
	-- пружины жёсткие — не растягиваются), хвост поднимается и виляет. Оседание крупа — без движения (ноги не
	-- переставляются). Язык-подушечка — только в концепте, в модели в зевке видно розовое дно рта.
	JunkArmchairHippo = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 14,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 30,
				At = 0.1,
				Len = 0.6,
				In = 0.15,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Lids",
				Shape = "Hold",
				Shift = Vector3.new(0, -0.06, 0),
				At = 0.1,
				Len = 0.6,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 28,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 28,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "SpringL",
				Shape = "Hops",
				Axis = Vector3.new(0, 0, -1),
				Angle = 14,
				Shift = Vector3.new(0, 0.3, 0),
				Count = 2,
				At = 0.2,
				Len = 0.5,
			},
			{
				Motor = "SpringR",
				Shape = "Hops",
				Axis = Vector3.zAxis,
				Angle = 18,
				Shift = Vector3.new(0, 0.26, 0),
				Count = 2,
				At = 0.25,
				Len = 0.45,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 30,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Tail",
				Shape = "Wave",
				Axis = Vector3.yAxis,
				Angle = 20,
				Rate = 4,
				At = 0.1,
				Len = 0.6,
				In = 0.1,
				Out = 0.15,
			},
		},
	},
	-- Ванна-крокодил «Я просто ванна» (junk_bath_croc.py, поза gag: голова кивок −6° — морда вверх, пасть закрыта,
	-- хвост поджат вбок к правому боку — Tail1 +41°, Tail2 +44° вокруг вертикали, левый глаз зажмурен, правый широко
	-- открыт): крокодил замирает мебелью — голова поднимается и застывает, хвост поджимается вбок (35° на сустав —
	-- предел хвоста D78), веки (одна часть на оба глаза) прищуриваются, потом коротко приоткрываются — «подглядывает».
	-- Ноги и пасть — без движения (клип); капля из вентиля — эффект концепта, в модели её нет.
	JunkBathCroc = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 12,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Tail1",
				Shape = "Hold",
				Axis = Vector3.yAxis,
				Angle = 35,
				At = 0.05,
				Len = 0.65,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Tail2",
				Shape = "Hold",
				Axis = Vector3.yAxis,
				Angle = 35,
				At = 0.1,
				Len = 0.6,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Lids",
				Shape = "Hold",
				Shift = Vector3.new(0, -0.13, 0),
				At = 0.05,
				Len = 0.45,
				In = 0.08,
				Out = 0.12,
			},
			{
				Motor = "Lids",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.06, 0),
				At = 0.42,
				Len = 0.28,
				In = 0.06,
				Out = 0.12,
			},
		},
	},
	-- Утюг-носорог «разводит пары» (junk_iron_rhino.py, поза gag: голова вниз рогом вперёд, левая передняя роет землю,
	-- регулятор на максимум, уши прижаты назад 55°, брови вниз 0.05, челюсть-подошва 5°, хвост-шнур торчком): мотора
	-- головы нет (морда — передний скат корпуса), наклон корпуса — без движения (ноги не переставляются), поэтому
	-- «рог вниз» передан бровями вниз и прижатыми ушами; левая передняя трижды роет землю назад, регулятор нагрева
	-- проворачивается, подошва-челюсть приоткрыта, шнур-хвост вверх; из ноздрей — клубы пара вбок (эффект по концепту:
	-- ноздри у кончика морды над челюстью — пар с переднего края Jaw; клубы мельче, чем у чайника, — не
	-- закрывают морду, проверено в Studio 2026-12-06).
	JunkIronRhino = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Dial",
				Shape = "Spin",
				Axis = Vector3.yAxis,
				Angle = 600,
				At = 0,
				Len = 0.45,
				In = 0.1,
				Out = 0.2,
				Like = "struggle",
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -50,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -50,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, -0.065, 0),
				At = 0.04,
				Len = 0.66,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 12,
				At = 0.08,
				Len = 0.62,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "UpperFL",
				Shape = "Hops",
				Axis = Vector3.xAxis,
				Angle = 45,
				Count = 3,
				At = 0.1,
				Len = 0.6,
				Like = "struggle",
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 35,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.2,
			},
		},
		Puffs = {
			{
				From = "Jaw",
				Front = true,
				At = 0.12,
				Count = 4,
				Size = 0.18,
				Rise = 1,
				Spread = 2.2,
				Grow = 1.8,
				Life = 0.7,
			},
			{
				From = "Jaw",
				Front = true,
				At = 0.4,
				Count = 3,
				Size = 0.16,
				Rise = 1.2,
				Spread = 1.8,
				Grow = 1.7,
				Life = 0.6,
			},
		},
		Steam = Color3.fromHex("F2F6FB"),
	},
	-- Зонт-летучая мышь «вывернуло ветром» (junk_umbrella_bat.py, поза gag: крылья из покоя (взмах −4°, разворот 34°,
	-- подъём 12°) в (0°, 80°, 118°) — один поворот 116° вокруг оси у плеча; внешние половины-веера раскрываются
	-- 48° → 14° сложения (34° вокруг нормали крыла, ось — как в клипах); уши назад 42° и наружу +12° (один поворот
	-- 44°); рот 26°; голова вверх 10°; хвост-крючок назад 28°): крылья-зонт рывком задирает вверх чашей, веера
	-- выворачиваются, уши сдуло назад, рот «ой», ручка-крючок отлетает назад и качается. Поворот корпуса к камере
	-- (16°) и наклон назад (5°) в позе — подача кадра, их нет.
	JunkUmbrellaBat = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "WingL",
				Shape = "Hold",
				Axis = Vector3.new(0.427, -0.174, 0.887),
				Angle = 116,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "WingR",
				Shape = "Hold",
				Axis = Vector3.new(0.427, 0.174, -0.887),
				Angle = 116,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "WingTipL",
				Shape = "Hold",
				Axis = Vector3.new(0.811, 0.172, 0.559),
				Angle = 34,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "struggle",
			},
			{
				Motor = "WingTipR",
				Shape = "Hold",
				Axis = Vector3.new(0.811, -0.172, -0.559),
				Angle = 34,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
				Like = "struggle",
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.new(-0.96, -0.101, -0.263),
				Angle = 44,
				At = 0,
				Len = 0.7,
				In = 0.06,
				Out = 0.25,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.new(-0.96, 0.101, 0.263),
				Angle = 44,
				At = 0,
				Len = 0.7,
				In = 0.06,
				Out = 0.25,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 26,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 10,
				At = 0.05,
				Len = 0.65,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 28,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Wave",
				Axis = Vector3.zAxis,
				Angle = 15,
				Rate = 3,
				At = 0.15,
				Len = 0.55,
				In = 0.1,
				Out = 0.15,
			},
		},
	},
	-- ── Свалка, пачка 4 (3 Rare + 3 Epic, D91): жесты по позам gag концептов ──
	-- Торшер-фламинго «щёлк» (junk_lamp_flamingo.py, поза gag против покоя модели: покой — на двух ногах
	-- (PROD_IDLE_LEGS: с поджатой ногой в покое генератор клипов бежал на одной ноге), в гэге правая нога поднимается
	-- лапой вперёд-вверх к цепочке — бедро +15° (назад), колено +79° (голень вперёд-вверх), подставка-ступня носком
	-- вверх +29°; цепочка выключателя дёрнута вниз на 0.1 и качнулась вперёд на 8°; клюв 22° вокруг оси повёрнутой
	-- головы (hinge Jaw в rig.json); веки подняты (0.42 → 0, ≈ +0.04); крылья подняты на 28°): фламинго встаёт на
	-- одну ногу, лапа дёргает цепочку — щёлк, клюв приоткрыт «о!», глаза настежь, крылья вверх. Поворот корпуса 18°,
	-- наклон −3° и шея −6° в позе — без движения (голову к камере поворачивает сам такт). Свет абажура (в концепте —
	-- объект Light: светлый круг под краем и лучи вниз) — эффекта такого вида нет (Puffs/Steam не подходят); новый вид
	-- не придумываю — пока без света, решение за основной сессией.
	JunkLampFlamingo = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "ThighR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 15,
				At = 0,
				Len = 0.7,
				In = 0.14,
				Out = 0.2,
			},
			{
				Motor = "ShinR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -79,
				At = 0,
				Len = 0.7,
				In = 0.16,
				Out = 0.2,
			},
			{
				Motor = "FootR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 29,
				At = 0,
				Len = 0.7,
				In = 0.16,
				Out = 0.2,
			},
			{
				Motor = "Chain",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -8,
				Shift = Vector3.new(0, -0.1, 0),
				At = 0.16,
				Len = 0.54,
				In = 0.06,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.new(0.788, -0.033, 0.615),
				Angle = 22,
				At = 0.22,
				Len = 0.48,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Lids",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.04, 0),
				At = 0.2,
				Len = 0.5,
				In = 0.06,
				Out = 0.2,
			},
			{
				Motor = "WingL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 28,
				At = 0.22,
				Len = 0.48,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "WingR",
				Shape = "Hold",
				Axis = Vector3.new(0, 0, -1),
				Angle = 28,
				At = 0.22,
				Len = 0.48,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
		},
	},
	-- Бочка-жук «попытка взлёта» (junk_barrel_beetle.py, поза gag: створки-надкрылья из покоя в (подъём зада 28°,
	-- раскрытие вбок 68°) — один поворот 72.9° вокруг оси через шарнир EL_HINGE (передняя верхняя точка шва);
	-- усики вперёд 12° и наружу 22° (один поворот 25°); челюсть 8° → 16°; голова вверх 10°; брови +0.08): бочка
	-- раскалывается — створки распахиваются вверх и в стороны, усики торчком, брови вверх, рот «о-о», голова задрана,
	-- жук дважды подпрыгивает на месте (корпус с ногами вверх на 0.12, нос чуть вверх) — и не взлетает. В концепте он
	-- встаёт на цыпочки и задирает нос корпусом (подъём 0.3, наклон 9°): мотором Body ноги оторвались бы от пола —
	-- вместо этого два коротких подскока. Крошечные крылышки из нутра бочки (эффект Wings концепта) — вида эффекта
	-- для них нет (только Puffs/Steam), здесь не показаны; веер булав усиков (fan) — геометрия позы, мотором не
	-- передаётся. Нутро под створками — тёмное дерево в карте цвета (проверено на запечённой модели 2026-12-06).
	JunkBarrelBeetle = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "ElytraL",
				Shape = "Hold",
				Axis = Vector3.new(0.338, -0.228, 0.913),
				Angle = 73,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
				Like = "struggle",
			},
			{
				Motor = "ElytraR",
				Shape = "Hold",
				Axis = Vector3.new(0.338, 0.228, -0.913),
				Angle = 73,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
				Like = "struggle",
			},
			{
				Motor = "AntennaL",
				Shape = "Hold",
				Axis = Vector3.new(0.474, 0.092, -0.876),
				Angle = 25,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "AntennaR",
				Shape = "Hold",
				Axis = Vector3.new(0.474, -0.092, 0.876),
				Angle = 25,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.08, 0),
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 8,
				At = 0.1,
				Len = 0.6,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -10,
				At = 0.08,
				Len = 0.62,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Body",
				Shape = "Hops",
				Axis = Vector3.xAxis,
				Angle = -4,
				Shift = Vector3.new(0, 0.12, 0),
				Count = 2,
				At = 0.22,
				Len = 0.44,
			},
		},
	},
	-- Газонокосилка-баран «Бе-е-ДРРР!» (junk_mower_ram.py, поза gag: голова рогами вперёд 24°, «бе-е» — челюсть 22°,
	-- брови вниз (внутренние концы ниже), прищур, уши назад 45°, ручка стартера на моторе рывком торчком 80°,
	-- ручка-хвост встаёт 25°): голова опускается рогами вперёд (наклон 20° — в пределе шеи 30°), рот открывается
	-- «бе-е», брови вниз, уши прижимаются назад, ручка стартера выскакивает торчком — «мотор завёлся», ручка-хвост
	-- трижды подпрыгивает (Hops), мотор чихает облачком (Puffs с верха Body — над мотором). Поклон корпуса
	-- (грудь вниз, круп вверх) — без движения (ноги не переставляются). Отличие от Утюга-носорога: ноги землю не роют, нет пара из
	-- ноздрей — жест держится на рывке стартера, «бе-е» и рогах вперёд. Струя скошенной травы из бокового выброса
	-- справа (−x концепта, зелёные кубики летят вбок-вверх) — эффекта такого вида нет: описана здесь, в игре не
	-- показана; если появится — From = "Body", правый бок у короба выброса, цвет 7ED957.
	JunkMowerRam = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 20,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 22,
				At = 0.08,
				Len = 0.62,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, -0.04, 0),
				At = 0.04,
				Len = 0.66,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.yAxis,
				Angle = 45,
				At = 0.04,
				Len = 0.66,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.yAxis,
				Angle = -45,
				At = 0.04,
				Len = 0.66,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Starter",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 80,
				At = 0.15,
				Len = 0.55,
				In = 0.05,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Hops",
				Axis = Vector3.xAxis,
				Angle = 25,
				Count = 3,
				At = 0.15,
				Len = 0.55,
			},
		},
		Puffs = {
			{
				From = "Body",
				At = 0.2,
				Count = 3,
				Size = 0.2,
				Rise = 1.4,
				Spread = 1,
				Grow = 1.8,
				Life = 0.6,
			},
		},
		Steam = Color3.fromHex("DDE2EA"),
	},
	-- Ковш-тираннозавр «выгрузка» (junk_scoop_rex.py, поза gag: шея 8°, голова 10° вниз, ковш-челюсть 45°, хвост 20° и
	-- конец 10° вверх, лапки вперёд 55°, брови вверх, прищур): шея и голова кланяются, хромированный ковш откидывается
	-- и «высыпает» хлам, хвост задирается для равновесия, лапки вытягиваются вперёд «вуаля», брови вверх — доволен.
	-- Ковш ограничен 40° (в концепте 45°; дальше задний край ковша у пальца заходит в шею). Наклон корпуса (6° в
	-- позе) — без движения: ноги не переставляются. Высыпание хлама — в концепте комья земли, банка, гайка и кучка у
	-- ног (эффект Dump); эффекта-хлама в игре нет, поэтому — пыль клубами из переднего края ковша (Puffs, цвет земли);
	-- если хлам появится — Plastic: комья 6B4A2E r 0.1–0.12, банка C9B8A0 0.13 × 0.18, гайка B9C1CC r 0.07, падают
	-- из кромки ковша вперёд-вниз за 0.4 с, кучка у ног r 0.36.
	JunkScoopRex = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Neck",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 8,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 10,
				At = 0.03,
				Len = 0.67,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 40,
				At = 0.1,
				Len = 0.6,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Tail1",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 20,
				At = 0.04,
				Len = 0.66,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Tail2",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 10,
				At = 0.08,
				Len = 0.62,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "ArmUpperL",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -55,
				At = 0.06,
				Len = 0.64,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "ArmUpperR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -55,
				At = 0.06,
				Len = 0.64,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.04, 0),
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
		},
		Puffs = {
			{
				From = "Jaw",
				Front = true,
				At = 0.25,
				Count = 4,
				Size = 0.2,
				Rise = 0.4,
				Spread = 1.6,
				Grow = 1.8,
				Life = 0.6,
			},
		},
		Steam = Color3.fromHex("B89C7A"),
	},
	-- Кран-жираф «майна» (junk_crane_giraffe.py, поза gag: стрела-шея 50°/92° против 20°/50° в покое — нижняя секция
	-- вперёд на 30°, колено стрелы ещё на 12°, челюсть 28°, хвост-противовес вверх 34°, передние ноги-опоры врозь
	-- на 28°): стрела-шея опускается вперёд-вниз (Neck — палец на холке, Head — колено стрелы с головой), пасть
	-- раскрывается (синий язык), хромовая обойма с крюком качается под головой, хвост-противовес поднимается для
	-- равновесия, передние опоры чуть расходятся в стороны (в модели ноги не переставляются — только наклон бедра,
	-- без отрыва стоп от плиты глазом не видно). Покрышка на крюке — только в концепте (эффекта-покрышки в игре нет;
	-- если появится — Plastic: шина 2E2C30 r 0.28 × 0.18, диск B8BEC8 r 0.15, висит на крюке на 1.2 ниже точки
	-- подвеса Hook). Пара и брызг нет.
	JunkCraneGiraffe = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Neck",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 28,
				At = 0,
				Len = 0.7,
				In = 0.18,
				Out = 0.2,
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 12,
				At = 0.06,
				Len = 0.64,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 26,
				At = 0.12,
				Len = 0.58,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Hook",
				Shape = "Wave",
				Axis = Vector3.xAxis,
				Angle = 14,
				Rate = 2.5,
				At = 0.1,
				Len = 0.6,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 32,
				At = 0.04,
				Len = 0.66,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "UpperFL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 10,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "UpperFR",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = -10,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
			},
		},
	},
	-- Пианино-такса «Концертный выход» (junk_piano_dachshund.py, поза gag: крышка 55°, хвост-подпорка 78° → 111°,
	-- голова вверх 10° и к камере, пасть-клавиатура 10° → 26°, уши-крышки наружу 6° → 60°): крышка рояля
	-- распахивается парусом вокруг петель по левому (прямому) боку — ось вдоль корпуса (+Z), свободный край (+X)
	-- поднимается; хвост-подпорка взлетает вперёд-вверх и подпирает крышку снизу; такса задирает нос (поворот к камере
	-- делает сам показ — Head), раскрывает пасть-клавиатуру, уши-дощечки взлетают в стороны. Из раскрытого рояля —
	-- облачко пыли (Puffs, цвет пыли). Ноты (две тёмные ноты над роялем в концепте) — эффекта нот нет: в модель не
	-- идут, нужен отдельный эффект (частицы-ноты и аккорд) — вопрос дизайнеру. В клипах крышка неподвижна (роль stand).
	JunkPianoDachshund = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Lid",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 55,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 33,
				At = 0.05,
				Len = 0.65,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 10,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 16,
				At = 0.08,
				Len = 0.62,
				In = 0.1,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 54,
				At = 0.04,
				Len = 0.66,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = -54,
				At = 0.04,
				Len = 0.66,
				In = 0.1,
				Out = 0.2,
			},
		},
		Puffs = {
			{
				From = "Body",
				Front = false,
				At = 0.15,
				Count = 3,
				Size = 0.16,
				Rise = 1,
				Spread = 1.4,
				Grow = 1.6,
				Life = 0.6,
			},
		},
		Steam = Color3.fromHex("EDE6DC"),
	},
	-- Бетономешалка-броненосец «Замес» (junk_mixer_armadillo.py, поза gag: барабан провернулся на 75°, корпус мордой
	-- вверх 4°, голова вверх 16° и к камере 22°, зажмурился, уши в стороны 45°, жёлоб-хвост вбок 38° и вверх 12°, с
	-- конца жёлоба шлёпается комок бетона): барабан-панцирь раскручивается вокруг своей оси (ось части Drum — ось x
	-- rig.json: вдоль барабана, зад приподнят на 12°; знак — как на бегу), броненосец задирает морду (к камере голову
	-- поворачивает сам показ), уши расходятся в стороны, жёлоб-хвост отводит вбок к левому боку и чуть вверх — и с его
	-- нижней части срываются 3 серых комка бетона (Bits, кубики). Глаза запечены в карту (век нет) — «зажмурился» в
	-- игре не показан. Дуги вращения вокруг барабана (в концепте — три светлые дуги EEF1F6 из брусков 0.05 × 0.035 на
	-- радиусе 0.94–1.02 у переда, середины и зада барабана) — эффекта дуг нет: описаны здесь, в игре не показаны;
	-- вращение читается по уезжающим спиральным полосам, в игре — звук «шшух». Offset комков — низ рамки жёлоба
	-- (−0.5 по Y): рамка жёлоба диагональная (от шарнира под горловиной вниз-назад), её центр лежит на жёлобе.
	JunkMixerArmadillo = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Drum",
				Shape = "Spin",
				Axis = Vector3.new(0, 0.2079, -0.9781),
				Angle = 900,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.25,
				Like = "run",
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 16,
				At = 0.05,
				Len = 0.65,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = -28,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 28,
				At = 0.05,
				Len = 0.65,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.yAxis,
				Angle = -38,
				At = 0.12,
				Len = 0.58,
				In = 0.12,
				Out = 0.18,
			},
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 12,
				At = 0.12,
				Len = 0.58,
				In = 0.12,
				Out = 0.18,
			},
		},
		Bits = {
			{
				From = "Tail",
				Offset = Vector3.new(0, -0.5, 0),
				At = 0.3,
				Count = 3,
				Size = 0.16,
				Speed = 3,
				Dir = Vector3.new(0, 0.5, -1),
				Spread = 1.2,
				Gravity = 30,
				Spin = 6,
				Stagger = 0.06,
				Life = 1.0,
				Flat = false,
				Colors = { Color3.fromHex("A9A49B"), Color3.fromHex("8F8A82"), Color3.fromHex("BDB8AF") },
			},
		},
	},
	-- Батарея-сороконожка «стравить воздух» (junk_radiator_centipede.py, поза gag: маховик вентиля провёрнут на 55°
	-- вокруг штока VALVE_AX, голова вверх 16°, усики наружу 34° и назад 14°, глаза зажмурены, зад на цыпочках —
	-- наклон корпуса 7° и подъём 0.1): хромированный маховик вентиля раскручивается вокруг штока (ось — rig.json
	-- Valve.hinge / axes.x, оси Roblox), из крана-ниппеля с шипением бьёт клуб белого пара (Puffs с верха Valve —
	-- ниппель в корпусе вентиля сразу под маховиком), голова блаженно запрокидывается, усики обмякают в стороны.
	-- Подъём зада на цыпочках — без движения: наклон мотора Body оторвал бы задние стопы от плиты (ноги не
	-- переставляются). Зажмуренные глаза и рот «о» — только в концепте (глаза и рот запечены в карту, век нет).
	-- Дуги вращения маховика (эффект Steam концепта) — вида эффекта «дуги» нет, здесь не показаны. Bits не нужны.
	JunkRadiatorCentipede = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Valve",
				Shape = "Spin",
				Axis = Vector3.new(-0.386, 0.918, 0.092),
				Angle = 720,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.25,
				Like = "idle",
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 16,
				At = 0.1,
				Len = 0.6,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "AntennaL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = -32,
				At = 0.12,
				Len = 0.58,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "AntennaR",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 32,
				At = 0.12,
				Len = 0.58,
				In = 0.12,
				Out = 0.2,
			},
		},
		Puffs = {
			{
				From = "Valve",
				Front = false,
				At = 0.15,
				Count = 5,
				Size = 0.22,
				Rise = 2.2,
				Spread = 0.5,
				Grow = 2,
				Life = 0.65,
			},
		},
		Steam = Color3.fromHex("EEF3F8"),
	},
	-- Лодка-утка «мотор чихнул» (junk_boat_duck.py, поза gag: мотор-хвост откинут на 55° вокруг кронштейна на транце,
	-- вёсла-крылья из покоя (наружу 10°, подъём 8°, лопасть 0°) в (32°, 50°, 70°) — один поворот 73° у уключины,
	-- шея назад 12°, голова назад 14°, клюв 5° → 30°, веки 0.24 → 0 (глаза круглые), подскок 0.06 и наклон назад 6°):
	-- 1) хромовый мотор сам откидывается винтом назад-вверх, винт раскручивается, «чих» — серое облачко с винта и
	-- голубые капли вниз-назад; 2) утка подскакивает, вёсла-крылья взлетают «V»; 3) голова откинута, клюв «кря!».
	-- Ось оси винта — +Z скелета (вдоль лодки). Звук «чих-кря» — не здесь.
	JunkBoatDuck = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Tail",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 55,
				At = 0,
				Len = 0.7,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Prop",
				Shape = "Spin",
				Axis = Vector3.new(0, 0, -1), -- как в клипе run
				Angle = 1440,
				At = 0,
				Len = 0.7,
				In = 0.1,
				Out = 0.3,
				Like = "run",
			},
			{
				Motor = "WingL",
				Shape = "Hold",
				Axis = Vector3.new(0.763, 0.214, -0.61),
				Angle = 73,
				At = 0.1,
				Len = 0.6,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "WingR",
				Shape = "Hold",
				Axis = Vector3.new(0.763, -0.214, 0.61),
				Angle = 73,
				At = 0.1,
				Len = 0.6,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "Body",
				Shape = "Hops",
				Axis = Vector3.xAxis,
				Angle = -6,
				Shift = Vector3.new(0, 0.2, 0),
				Count = 1,
				At = 0.1,
				Len = 0.3,
			},
			{
				Motor = "Neck",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -12,
				At = 0.12,
				Len = 0.58,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -14,
				At = 0.14,
				Len = 0.56,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 25,
				At = 0.16,
				Len = 0.54,
				In = 0.06,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Lids",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.07, 0),
				At = 0.1,
				Len = 0.6,
				In = 0.05,
				Out = 0.2,
			},
		},
		Puffs = {
			{ From = "Prop", At = 0.1, Count = 4, Size = 0.26, Rise = 2.2, Spread = 1, Grow = 2.2, Life = 0.7 },
		},
		Steam = Color3.fromHex("C9CDD3"),
		Bits = {
			{
				From = "Prop",
				Offset = Vector3.new(0, -0.5, 0),
				At = 0.12,
				Count = 3,
				Size = 0.09,
				Speed = 4,
				Dir = Vector3.new(0, -0.3, -1),
				Spread = 1,
				Gravity = 30,
				Spin = 6,
				Stagger = 0.03,
				Life = 0.9,
				Flat = false,
				Colors = { Color3.fromHex("6EC3F0"), Color3.fromHex("A8E2FF") },
			},
		},
	},
	-- Король-енот «королевская щедрость» (junk_raccoon_king.py, поза gag против idle: голова — подбородок вверх 12° и
	-- поворот 8° влево, корона набекрень ещё на 10°, брови вверх 0.05, мантия отлетает назад ещё на 20°, хвост 10° и
	-- конец 22° вверх, уши назад 10°; правая рука — мах 22° → 165°, локоть 78° → 18°, вантуз переворачивается чашей
	-- вверх и вскинут над короной; левая рука — отведение 28° → 105°, мах 12° → 40°, локоть 70° → 15°: широкий жест
	-- в сторону-вперёд): король задирает подбородок, вскидывает золотой вантуз над короной и широким жестом левой
	-- лапы швыряет в толпу пригоршню пробок, как монеты; мантия-ковёр взлетает, корона съезжает набекрень. Оси и углы
	-- рук и вантуза — пересчёт поз концепта в повороты суставов (рука ← корпус, предплечье ← плечо, вантуз ←
	-- предплечье: поворот ребёнка после поворота родителя). Наклон корпуса (−4° в позе) — без движения: ноги не
	-- переставляются. Глаза-дуги и открытый рот концепта — в карте цвета их нет (глаза открыты, век нет): жест
	-- читается руками, вантузом и пробками. Пробки — Bits из кисти левой лапы (плоские «монетки» цветов пробок и
	-- золото), разлёт в сторону жеста: влево от короля (−X корпуса; в rig.json это +X), вверх и вперёд. Звон — в игре
	-- звук: короткий звон жестяных пробок, рассыпающихся по полу (как мелочь), плюс довольное «ха!» — описание для
	-- звука, эффекта нет.
	JunkRaccoonKing = {
		Kind = "Moves",
		Time = 0.72,
		Moves = {
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-0.831, 0.553, 0.058),
				Angle = 14,
				At = 0,
				Len = 0.72,
				In = 0.14,
				Out = 0.2,
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.05, 0),
				At = 0.04,
				Len = 0.68,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Crown",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = -10,
				At = 0.12,
				Len = 0.6,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "ArmUpperR",
				Shape = "Hold",
				Axis = Vector3.new(-0.974, 0.225, -0.006),
				Angle = 143,
				At = 0,
				Len = 0.72,
				In = 0.18,
				Out = 0.2,
			},
			{
				Motor = "ArmLowerR",
				Shape = "Hold",
				Axis = Vector3.new(0.978, -0.208, 0),
				Angle = 60,
				At = 0,
				Len = 0.72,
				In = 0.18,
				Out = 0.2,
			},
			{
				Motor = "Scepter",
				Shape = "Hold",
				Axis = Vector3.new(-0.941, -0.162, -0.296),
				Angle = 95,
				At = 0.02,
				Len = 0.7,
				In = 0.18,
				Out = 0.2,
			},
			{
				Motor = "ArmUpperL",
				Shape = "Hold",
				Axis = Vector3.new(-0.148, -0.341, 0.928),
				Angle = 81,
				At = 0.1,
				Len = 0.62,
				In = 0.14,
				Out = 0.2,
			},
			{
				Motor = "ArmLowerL",
				Shape = "Hold",
				Axis = Vector3.new(0.883, 0.469, 0),
				Angle = 55,
				At = 0.1,
				Len = 0.62,
				In = 0.14,
				Out = 0.2,
			},
			{
				Motor = "Mantle",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 20,
				At = 0.12,
				Len = 0.6,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Tail1",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 10,
				At = 0.04,
				Len = 0.68,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Tail2",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 22,
				At = 0.08,
				Len = 0.64,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -10,
				At = 0.04,
				Len = 0.68,
				In = 0.1,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = -10,
				At = 0.04,
				Len = 0.68,
				In = 0.1,
				Out = 0.2,
			},
		},
		Bits = {
			{
				From = "ArmLowerL",
				Offset = Vector3.new(0, -0.1, 0.6), -- кисть: конец предплечья к морде (+Z детали в покое)
				At = 0.26,
				Count = 12,
				Size = 0.17,
				Speed = 7,
				Dir = Vector3.new(-0.8, 0.6, 0.5), -- влево от короля (X корпуса — его правая сторона, RightVector), вверх, вперёд
				Spread = 2.5,
				Gravity = 30,
				Spin = 10,
				Stagger = 0.015,
				Life = 1.2,
				Flat = true,
				Colors = {
					Color3.fromHex("E8453C"),
					Color3.fromHex("F2C230"),
					Color3.fromHex("3D7BD9"),
					Color3.fromHex("F2C230"),
					Color3.fromHex("4CB860"),
				},
			},
		},
	},
	-- Мусорный кит-контейнер «Фонтан» (junk_dumpster_whale.py, поза gag: крышка −30°, колпак дыхала +0.5, хвост
	-- 12° / 20°, плавники вверх на 40°, нос вверх 7°): крышка-голова распахивается на петлях в широкой улыбке (видно
	-- розовое дно пасти, язык и банку — в карте цвета), хромовый колпак дыхала подпрыгивает на пружине, из дыхала бьёт
	-- фонтан мусора (D93, не вода): белые и кремовые бумажки и цветное конфетти (плоские), красные и серебристые банки и
	-- бумажный комок (кубики) — две записи Bits; хвост взлетает вверх (две части), плавники машут вверх. Нос вверх
	-- корпусом не делаем (ноги — дети Body, передние лапы оторвались бы от плиты); веки закрыть нельзя (Lids — брусок,
	-- сдвиг открыл бы глаз сверху) — глаза остаются открытыми. Звук «пфф» из дыхала — звуком игры (нет поля). Света,
	-- лучей и водяных струй нет.
	JunkDumpsterWhale = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Lid",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 30,
				At = 0,
				Len = 0.7,
				In = 0.12,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Cap",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.5, 0),
				At = 0.12,
				Len = 0.58,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Tail1",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 12,
				At = 0.04,
				Len = 0.66,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Tail2",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 20,
				At = 0.08,
				Len = 0.62,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "FinL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 40,
				At = 0.06,
				Len = 0.64,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "FinR",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = -40,
				At = 0.06,
				Len = 0.64,
				In = 0.12,
				Out = 0.2,
			},
		},
		Bits = {
			{ -- бумажки (белые, кремовые) и конфетти — плоские
				From = "Cap",
				Offset = Vector3.new(0, 1, 0),
				At = 0.2,
				Count = 16,
				Size = 0.22,
				Speed = 12, -- над поднятой крышкой (на 9 прятался за ней, на 15 улетал из кадра)
				Dir = Vector3.new(0, 1, 0.15),
				Spread = 3,
				Gravity = 30,
				Spin = 8,
				Stagger = 0.02,
				Life = 1.5,
				Flat = true,
				Colors = {
					Color3.fromHex("FFFDF4"),
					Color3.fromHex("F1E3C2"),
					Color3.fromHex("FF5FA2"),
					Color3.fromHex("FFFDF4"),
					Color3.fromHex("4FD1E8"),
					Color3.fromHex("8BE04E"),
					Color3.fromHex("F1E3C2"),
					Color3.fromHex("A66BFF"),
				},
			},
			{ -- банки (красные, серебристые) и бумажный комок — кубики
				From = "Cap",
				Offset = Vector3.new(0, 1, 0),
				At = 0.24,
				Count = 8,
				Size = 0.2,
				Speed = 10.5,
				Dir = Vector3.new(0, 1, 0.15),
				Spread = 2.5,
				Gravity = 30,
				Spin = 6,
				Stagger = 0.03,
				Life = 1.5,
				Colors = { Color3.fromHex("D8352A"), Color3.fromHex("C3CBD6"), Color3.fromHex("FFF6E4") },
			},
		},
	},
	-- Машинка-бульдог «Гав-БИП!» (junk_car_bulldog.py, поза gag: кузов носом вверх 24° вокруг задних бёдер, голова
	-- вверх ещё 10°, золотой бампер-челюсть 38°, брови-козырьки вверх (внутренние концы выше), уши-зеркала откинуты
	-- вверх 35°, труба-хвост 40°, передние лапы поджаты — бедро вперёд 70° / 55°, голень назад): бульдог встаёт на дыбы,
	-- как машина-«прыгунок» на подвеске, — Body носом вверх 22° вокруг задних бёдер, задние бёдра на столько же назад
	-- (задние лапы остаются на плите), передние лапы поджимаются «служу» (FL выше FR); голова задирается, бампер-челюсть
	-- отваливается в «гудке» — видны тёмная пасть и язык, брови вверх, уши-зеркала откидываются вверх, труба-хвост
	-- подпрыгивает дважды и пыхает серым облачком (Puffs с трубы). Лучи гудка (в концепте — по три жёлтых луча FFD84A
	-- веером у углов пасти, наружу-вперёд, длина 0.3 × 1.38) — эффекта лучей нет: описаны здесь, в игре не показаны;
	-- в игре — звук гудка. Bits не нужны (хлама из машины не летит).
	JunkCarBulldog = {
		Kind = "Moves",
		Time = 0.7,
		Moves = {
			{
				Motor = "Body",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 22,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "ThighBL",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 22,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "ThighBR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 22,
				At = 0,
				Len = 0.7,
				In = 0.15,
				Out = 0.2,
			},
			{
				Motor = "UpperFL",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 46,
				At = 0.03,
				Len = 0.67,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "UpperFR",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 31,
				At = 0.03,
				Len = 0.67,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "LowerFL",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 60,
				At = 0.03,
				Len = 0.67,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "LowerFR",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 55,
				At = 0.03,
				Len = 0.67,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Head",
				Shape = "Hold",
				Axis = Vector3.new(-1, 0, 0),
				Angle = 10,
				At = 0.05,
				Len = 0.65,
				In = 0.12,
				Out = 0.2,
			},
			{
				Motor = "Jaw",
				Shape = "Hold",
				Axis = Vector3.xAxis,
				Angle = 38,
				At = 0.12,
				Len = 0.58,
				In = 0.08,
				Out = 0.2,
				Like = "run",
			},
			{
				Motor = "Brow",
				Shape = "Hold",
				Shift = Vector3.new(0, 0.07, 0),
				At = 0.1,
				Len = 0.6,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarL",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = 35,
				At = 0.12,
				Len = 0.58,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "EarR",
				Shape = "Hold",
				Axis = Vector3.zAxis,
				Angle = -35,
				At = 0.12,
				Len = 0.58,
				In = 0.08,
				Out = 0.2,
			},
			{
				Motor = "Tail",
				Shape = "Hops",
				Axis = Vector3.xAxis,
				Angle = 40,
				Count = 2,
				At = 0.15,
				Len = 0.55,
			},
		},
		Puffs = {
			{
				From = "Tail",
				At = 0.2,
				Count = 3,
				Size = 0.22,
				Rise = 1.2,
				Spread = 1,
				Grow = 1.8,
				Life = 0.6,
			},
		},
		Steam = Color3.fromHex("DDE2EA"),
	},
}

-- Низкая графика (уровень 1–3): частиц меньше, без вихря, бликов плиты, размытия и Bloom.
CaptureVfx.Low = { Level = 3, Particles = 0.4 }

-- Не больше стольких частиц от событий показа одновременно (бюджет ~300 на экране).
CaptureVfx.Budget = 260

-- Клубы пара жеста частями (Gag.Puffs): Stagger — задержка между клубами, с; Drag — торможение, доля скорости в
-- секунду; Alpha — прозрачность клуба в начале.
CaptureVfx.Steam = { Stagger = 0.04, Drag = 2.5, Alpha = 0.2 }

return CaptureVfx
