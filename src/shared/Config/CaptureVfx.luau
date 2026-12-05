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
}

-- Низкая графика (уровень 1–3): частиц меньше, без вихря, бликов плиты, размытия и Bloom.
CaptureVfx.Low = { Level = 3, Particles = 0.4 }

-- Не больше стольких частиц от событий показа одновременно (бюджет ~300 на экране).
CaptureVfx.Budget = 260

-- Клубы пара жеста частями (Gag.Puffs): Stagger — задержка между клубами, с; Drag — торможение, доля скорости в
-- секунду; Alpha — прозрачность клуба в начале.
CaptureVfx.Steam = { Stagger = 0.04, Drag = 2.5, Alpha = 0.2 }

return CaptureVfx
