-- Общие настройки игры: числа баланса, размеры мира, лимиты запросов.
-- Читается и сервером, и клиентом. Зависит от Config/Progression (числа D29–D31), Config/MuseumLayout (D48-C).

local MuseumLayout = require(script.Parent.MuseumLayout) -- раскладка музея D48-C (места, зоны защиты, лазеры)

local GameConfig = {}

-- Режим разработчика: подробные логи в Output. Перед релизом выключить.
GameConfig.DevMode = true

GameConfig.Data = {
	StoreName = "PlayerData",
	KeyPrefix = "Player_",
	SaveCooldown = 10, -- секунд между внеочередными сохранениями после изменения профиля
	-- D52: запись ключа DataStore — не чаще раза в 6 с; наши сохранения профиля (подтверждение кражи, внеочередные) —
	-- не чаще раза в столько секунд
	MinSaveInterval = 7,
	TransferStoreName = "Transfers", -- журнал передачи украденного (DESIGN §6, D46)
}

-- Кража в Судную ночь (D37, D46). Лимиты (1 кража на вора, 1 потеря на музей за событие) и 10 с доставки — D37.
GameConfig.Theft = {
	HoldSeconds = 3, -- удержание «Украсть» (E на ПК, экранная кнопка на телефоне), D46
	HoldTolerance = 0.25, -- запас на сеть при проверке удержания на сервере
	Distance = 7, -- радиус «Украсть» у постамента (стадов; дальше — удержание прерывается)
	SaveTimeout = 20, -- сколько ждать записи профиля при передаче владения
	CheckSeconds = 0.5, -- как часто сервер проверяет, не вышло ли время кражи и доставки
	LiftGrace = 1, -- снятие дольше HoldSeconds + HoldTolerance + LiftGrace (удержание «залипло») — провал
	ConfirmSeconds = 60, -- сколько пытаться подтвердить сохранение жертвы после передачи
	ReadRetrySeconds = 2, -- жертва вышла: её финальное сохранение читать повторно с таким шагом (до SaveTimeout)
	-- D52: после отменённой или сорванной попытки вор ждёт столько секунд (бесконечно держать музей занятым нельзя)
	RetrySeconds = 5,
	-- D52: прямая видимость экспоната — луч от глаз вора (EyeHeight над корнем) к точке ExhibitLift над верхом тумбы
	EyeHeight = 1.5,
	ExhibitLift = 1,
	ReachSlack = 1.5, -- запас к Distance на сеть при проверке кражи (свой, не общий DistanceTolerance)
	-- D53: наименьшее время доставки (Util/DeliveryRules, только запись в лог): прямая от места снятия до сдачи минус
	-- переносы сервером и Slack ст., на наибольшей скорости за переноску × Tolerance, минус Lag с
	Delivery = { Tolerance = 1.2, Slack = 6, Lag = 1.5 },
	-- D53: передача при входе вора «ждёт» жертву — перепроверять журнал так часто, не дольше ResolveWindow с; дальше —
	-- при следующем входе (без подтверждения собственности предмет не выдаётся и не убирается)
	ResolveRetrySeconds = 30,
	ResolveWindow = 1800,
}

-- Проверка невозможных перемещений (D52, Services/MoveGuard). Копилка пути по горизонтали: пополняется со скоростью
-- Humanoid × Tolerance, ёмкость — Slack + скорость × Burst (лаги, рывок после зависания сети), с места — Slack.
-- Полёт: дольше HoverSeconds выше прыжка + HoverSlack над полом (пол — коробка FootSize вниз на HoverProbe; ферма
-- TrussPart ближе ClimbRadius — лазание); отсчёт сбрасывает только пол, опускание больше FallStep за проверку — падение.
-- Перенос сервером: путь до него проверяется, если игрока проверяли за последние Live секунд; после — TransferGrace
-- секунд точка до переноса не засчитывается. Капкан — дальше PinRadius от точки сервер возвращает (раз в Tick).
-- Enforce = false — режим логирования (решение владельца 2026-11-07): нарушения только в лог и атрибут MoveViolations,
-- кража не срывается, капкан не возвращает; true — включить после проверки на настоящих клиентах.
GameConfig.MoveGuard = {
	Enforce = false,
	Tolerance = 1.2,
	Slack = 6,
	Burst = 1.5,
	HoverSlack = 2,
	HoverSeconds = 1.5,
	HoverProbe = 60,
	FootSize = Vector3.new(3, 1, 3),
	ClimbRadius = 3,
	FallStep = 0.5,
	Live = 1,
	TransferGrace = 1,
	PinRadius = 3,
	Tick = 0.25,
}

-- Защита музея и взлом (D37, D46). Утверждено: устройств min(уровень музея, MaxDevices), каждого вида по одному;
-- покупка и установка — только в подготовку, установленное исчезает после Судной ночи, купленное остаётся; цена
-- устройства — доля цены взлома того же уровня; взлом — одноразовое устройство, купленное днём, 5 с, уроном не
-- прерывается, дверь открыта до конца ночи; капкан — 10 с. D56: цены взлома уровней 7–10 — 1B / 10B / 30B / 80B
-- (уровни 1–6 — D37); купленное устройство защиты привязано к уровню музея на момент покупки и ставится только на
-- музей этого уровня (Shared/DefenseRules). Расстановка D46 в музее D48-C (зоны утверждены с фазой 1):
-- ловушка, робот и капкан — в боковых проходах вдоль павильона и за ним (Hall.Allowed), не на дорожке, у павильона,
-- открытой двери сейфа, во входной группе, у постаментов, у арок и в галереях (Hall.Forbidden, GalleryForbidden);
-- дверь — на входе, лазер — «Вход» и «Галерея» поперёк дорожки. «В музее» (для двери и устройств) — главный зал и, с
-- уровня Galleries.Level, галереи. Координаты — в осях участка (центр, пол зала, вход −Z; Config/MuseumLayout).
-- ПРЕДВАРИТЕЛЬНО (D37 не утвердил): эффекты ловушки, HP и урон робота, урон лазера; цена капкана не утверждена —
-- капкан не продаётся.
GameConfig.Defense = {
	MaxDevices = 5,
	-- взлом музея уровня 1…10: уровни 1–6 — D37, уровни 7–10 (1B / 10B / 30B / 80B) — D56
	HackPrices = { 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 3e10, 8e10 },
	Share = { Trap = 0.10, Laser = 0.15, Door = 0.20, Robot = 0.30 }, -- доля цены взлома (D37); Snare — нет цены
	HackSeconds = 5,
	Hall = {
		MinX = -MuseumLayout.Hall.InnerX, -- внутренний пол главного зала (до стен)
		MaxX = MuseumLayout.Hall.InnerX,
		MinZ = MuseumLayout.Hall.InnerZ0,
		MaxZ = MuseumLayout.Hall.InnerZ1,
		Allowed = MuseumLayout.Defense.Allowed, -- куда можно (x0, x1, z0, z1)
		Forbidden = MuseumLayout.Defense.Forbidden, -- куда нельзя
		GalleryForbidden = MuseumLayout.Defense.GalleryForbidden, -- ещё нельзя, когда есть галереи
		ShowcaseClear = 4.6, -- от центра постамента (5 × 5) до устройства по каждой оси
		ChestClear = 3.6, -- от центра сундука
		DeviceGap = 4, -- между устройствами
	},
	-- Галереи (с уровня Level) — тоже «в музее»: от стены зала до наружной стены галереи (|x|), по z — внутри.
	Galleries = {
		Level = MuseumLayout.Gallery.Level,
		MinX = MuseumLayout.Hall.InnerX,
		MaxX = MuseumLayout.Gallery.InnerX,
		MinZ = MuseumLayout.Gallery.InnerZ0,
		MaxZ = MuseumLayout.Gallery.InnerZ1,
	},
	Door = { Size = Vector3.new(12, 10, 0.6), At = Vector3.new(0, 5, -12.0) }, -- проём входа (Hall: DoorHalf 6, DoorHeight 10)
	Lasers = { -- лучи поперёк дорожки на высоте y (MuseumLayout.Lasers)
		Entrance = {
			z = MuseumLayout.Lasers.Entrance.z,
			x0 = -MuseumLayout.Lasers.Entrance.length / 2,
			x1 = MuseumLayout.Lasers.Entrance.length / 2,
			y = MuseumLayout.Lasers.Entrance.y,
		},
		Gallery = {
			z = MuseumLayout.Lasers.Gallery.z,
			x0 = -MuseumLayout.Lasers.Gallery.length / 2,
			x1 = MuseumLayout.Lasers.Gallery.length / 2,
			y = MuseumLayout.Lasers.Gallery.y,
		},
	},
	Trap = {
		Radius = 2,
		Damage = 0.2, -- ПРЕДВАРИТЕЛЬНО: доля максимального HP вора
		Effect = "Slow", -- ПРЕДВАРИТЕЛЬНО: "Slow" | "Stun" | "Damage" (D37: варианты в конфиге)
		Slow = 0.5, -- множитель скорости
		SlowSeconds = 3,
		StunSeconds = 2,
		Cooldown = 4, -- секунд до повторного срабатывания на того же вора
	},
	Laser = { Width = 1.2, Damage = 0.1, Cooldown = 2 }, -- ПРЕДВАРИТЕЛЬНО: урон — доля HP
	Robot = { HP = 300, Damage = 12, Interval = 1.2, Radius = 10 }, -- ПРЕДВАРИТЕЛЬНО (D37: не утверждено)
	Snare = { Radius = 1.6, Seconds = 10 }, -- 10 с — D37
	Tick = 0.2, -- как часто сервер проверяет воров у устройств
	-- путь вора за такт длиннее (стадов) и переносил сервер — это перенос: устройства смотрят только точку; без переноса
	-- сервером (прыжок, телепорт) — проверяется путь (D52)
	TrackStep = 10,
	HackDistance = 13, -- от середины двери до взломщика (стадов)
	DoorEject = Vector3.new(0, 3, -5), -- куда выставить чужого из зала: от двери наружу (оси участка)
	NoticeCooldown = 3, -- секунд между одинаковыми подсказками вору
	HallMargin = 1.2, -- «в зале»: пол зала + запас к стенам (у галерей — тоже)
	HallHeight = Vector2.new(-2, 14), -- «в зале»: высота от пола зала
	TrapHeight = 4, -- ловушка срабатывает, если вор не выше этого над полом
	LaserHeight = 3, -- лазер — если вор не выше луча на столько
	RobotAim = 2.3, -- высота корпуса робота (цель для ударов)
	PushDepth = 2, -- отброс от устройства — к выходу: источник на столько глубже в зал
}

-- PvP в Судную ночь (D37, D46): ручные удары (ЛКМ на ПК, кнопка «Удар» на телефоне), урон и HP — формула игрока из
-- боя с боссом (Config/Battle.Player, частота — AttackInterval, от силы не зависит). Нокаут — D37.
GameConfig.Pvp = {
	KnockSeconds = 15, -- лежит со звёздами, неуязвим, не двигается и не бьёт (D37)
	Range = 7, -- ПРЕДВАРИТЕЛЬНО: кого достаёт удар (стадов, центр — центр)
	FrontDot = -0.2, -- ПРЕДВАРИТЕЛЬНО: цель не за спиной (косинус угла между взглядом и целью)
	SpawnSafeRadius = 24, -- ПРЕДВАРИТЕЛЬНО: Safe Zone у места появления — урона нет (D37; границы не утверждены)
	EffectRadius = 90, -- кому показывать удар и нокаут (стадов)
	SwingTolerance = 0.1, -- запас перезарядки на сети (клиент шлёт не чаще AttackInterval)
}

-- Загрузка ассетов у клиента при входе (этап C.2, Controllers/AssetLoaderController): сначала материалы мира,
-- интерфейс и всё ближе CriticalRadius от персонажа, потом остальное — пачками по Batch. Неудачные (Failure,
-- TimedOut) повторяются после пауз RetryDelays (с), потом записываются в журнал. CharacterWait — сколько ждать
-- персонажа, чтобы взять «рядом» от него (иначе — от камеры). Добавленное сервером позже — раз в WatchInterval (с).
-- QueueWatch — сколько секунд от старта клиента следить за очередью ContentProvider (для замеров). Игру загрузка не
-- задерживает.
GameConfig.AssetLoad = {
	CriticalRadius = 140, -- стадов: площадь появления, свой музей и соседи
	Batch = 60,
	RetryDelays = { 2, 6, 15 },
	CharacterWait = 10,
	WatchInterval = 1,
	QueueWatch = 90,
}

-- Раскладка карты — в ServerScriptService.Server.World.MapLayout (D35: 5 музеев в линию, впереди уровни).
GameConfig.World = {
	PlotCount = 5, -- D35: до 5 игроков на сервере (Max Players места = 5)
	PlotSize = Vector3.new(44, 1, 44),
	-- D88 п.2: каньоны зон 1–12 — меши Blender по кускам, бюджет снова 12 000 (было временно 24 000)
	MaxParts = 12000, -- бюджет частей всей карты
	-- D88: зона карты — ZoneSegments кусков каньона по ZoneSegment стадов (MapLayout.ZoneSize = их произведение)
	ZoneSegment = 48,
	ZoneSegments = 3,
}

-- Музей D48-C (утверждено владельцем 2026-11-06): до MaxSlots мест, на уровне L открыто
-- max(SlotsMin, SlotsPerLevel × L) — 6, 6, 6, 8, 10 … 20; раскладка мест — Config/MuseumLayout. Уровни 2…10 покупаются
-- по одному (D56): цены — Progression.Museum.Prices, правила — Shared/MuseumRules.
local MUSEUM_SLOTS = { Min = 6, PerLevel = 2, Max = 20, Levels = 10 }
local slotsByLevel = {}
for level = 1, MUSEUM_SLOTS.Levels do
	slotsByLevel[level] = math.min(MUSEUM_SLOTS.Max, math.max(MUSEUM_SLOTS.Min, MUSEUM_SLOTS.PerLevel * level))
end

GameConfig.Museum = {
	SlotsByLevel = slotsByLevel,
	MaxSlots = MUSEUM_SLOTS.Max,
	ShowcaseSize = Vector3.new(5, 3, 5),
	DisplayDistance = 6.5, -- радиус подсказок у постамента: соседний в нише — 7.0 от прохода (не перехватит)
	ChestSize = Vector3.new(4, 3, 3),
	ChestDistance = 10, -- радиус подсказки «В инвентарь» на сундуке
	RotateStep = 45, -- градусов за одно «Повернуть»
	MoveSelectTimeout = 15, -- секунд, через которые выбор «Переставить» отменяется
	-- Графика здания (World/MuseumVisual): "Parts" — временная Part-версия; "Mesh" — модули Blender пачки Pack3_d48
	-- по MeshId из World/MeshModels. У модуля без MeshId — Part-версия, стены и столкновения одинаковы.
	Visual = "Parts",
	-- Хранилище только владельцу (D48-C, Services/VaultService): проверка объёма, куда выставлять чужого (от портала
	-- павильона наружу и над полом), высота барьера в портале, подсказки терминала и центра безопасности.
	Vault = {
		CheckSeconds = 0.25,
		ExitDistance = 3,
		ExitHeight = 3,
		BarrierHeight = 9.6, -- весь проём портала (MuseumLayout.Pavilion.Opening 9.5) и чуть выше
		PromptDistance = 7,
		OpensPerSecond = 2,
		NoticeCooldown = 3,
	},
}

-- Модели из Blender (World/MeshBuilder): гантели (D34) и, после импорта, модули музея D48 (World/MuseumVisual).
GameConfig.Models = {
	GlassTransparency = 0.35, -- стекло и кристаллы (то же число в scripts/blender/lego.py для превью)
	AccentDarken = 0.45, -- тёмный оттенок цвета участка (роль AccentDark: крыша, купол)
	DefaultAccent = "2F6FD6", -- цвет участка, если не задан
}

-- Качалка (D31, D34, D36): поле и огромная гантель перед каждым музеем. Сила в секунду и цены уровней —
-- Progression.Dumbbell, сила музея — Progression.MuseumPower.
GameConfig.Gym = {
	TickSeconds = 1, -- как часто владелец в поле получает силу (такт — по общему серверному времени, D51)
	StateCheck = 0.2, -- секунд между проверками «в поле, руки пустые» (гантель в руке появляется и пропадает, D51)
	FieldMargin = 0.75, -- тренирующийся выходит из поля на столько стадов дальше края (у края гантель не мигает)
	-- гантель в руке (D51, World/HandDumbbell): модель уровня, уменьшенная до длины Length по грифу; место в осях кисти
	-- R15 (RightHand) и руки R6 (Right Arm): гриф поворотом на 90° — вперёд по кисти (молотковый хват)
	HandDumbbell = {
		Length = 1.7,
		R15Hold = CFrame.new(0, -0.3, 0) * CFrame.Angles(0, math.rad(90), 0),
		R6Hold = CFrame.new(0, -1.1, 0) * CFrame.Angles(0, math.rad(90), 0),
	},
	FieldSize = Vector2.new(12, 12), -- поле качалки перед музеем: по X и Z (D36)
	FieldHeight = 8, -- до какой высоты над полем игрок считается «в поле»
	SignDistance = 12, -- радиус подсказки и кнопки «Улучшить» у таблички
	GuestHintCooldown = 5, -- секунд между подсказками «Это гантель игрока X»
	MaxStrength = 9e15, -- потолок силы (числа ≤ 9e15)
	UpgradesPerSecond = 2, -- лимит запросов «Улучшить» от игрока
}

-- Игровое время (D37): одно на всех серверах — фазу считает Shared/GameTime от общего времени.
GameConfig.Time = {
	DayLength = 300, -- секунд дня
	NightLength = 30, -- обычная ночь
	DoomNightLength = 90, -- Судная ночь (каждая DoomEvery-я)
	PreparationLength = 120, -- подготовка к Судной ночи: последние секунды DoomEvery-го дня (день не удлиняется)
	DoomEvery = 10,
	DeliveryGrace = 10, -- секунд после Судной ночи, чтобы донести уже украденное (D37); новые кражи нельзя
	Epoch = 0, -- Unix-время начала отсчёта кругов (общее для всех серверов)
	TickSeconds = 0.25, -- как часто сервер проверяет смену фазы
	NightCheckSeconds = 0.5, -- как часто ночью сервер выводит игроков из коридора уровней
	SafeSpread = 6, -- разброс точки переноса в Safe Zone вокруг места появления, стадов
}

GameConfig.Carry = {
	-- Скорость — от силы (D24, Progression.Speed); груз умножает её (D24).
	WeightSpeed = { Light = 1, Medium = 0.9, Heavy = 0.8 },
	PickupDistance = 10, -- радиус подсказки «Поднять»
	DropForward = 4, -- на сколько стадов перед собой кладётся брошенный предмет
}

GameConfig.Spawn = {
	-- D10: брошенный предмет, который никто не трогает, исчезает; последние секунды мигает.
	LooseDespawnTime = 60,
	LooseBlinkTime = 10,
	BlinkInterval = 0.25,
	BlinkTransparency = 0.8,
}

-- Биомы (D22; D86: биом — 4 ступени трассы D76): 10 биомов по порядку, у каждого босс и своя коллекция. boss — имя
-- босса биома (сила — Progression.Bosses[номер биома]), floor — цвет пола, accent — цвет голограммы и полосы-границы
-- зоны. mood — смайлик плашки входа в уровень (от доброго к страшному, D41). pattern — узор пола (Config/ZonePatterns):
-- kind, color, tile (стадов на плитку узора), alpha (непрозрачность узора, 0…1).
-- Предметы у боссов — Progression.BossLoot (D37), коллекции — Config/Items (поле boss — номер биома).
local function pattern(kind: string, color: string, tile: number, alpha: number)
	return { kind = kind, color = color, tile = tile, alpha = alpha }
end
GameConfig.Biomes = {
	{
		id = "Junk",
		name = "Свалка",
		boss = "Сторожевой пёс",
		floor = "8C7A60",
		accent = "8D6E63",
		mood = "😊",
		pattern = pattern("gravel", "4A3A2A", 11, 0.65),
	},
	-- Барахолка (D43, D44): пол зоны виден между павильонами, мощение и площадку босса кладёт декор
	-- (World/Models/FleaMarket), узора нет.
	{
		id = "Flea",
		name = "Барахолка",
		boss = "Торговец-громила",
		floor = "565D6D",
		accent = "2CB5A8",
		mood = "🙂",
	},
	-- Подземка (D54, заменила «Склад»): перрон, пути, платформы и площадку босса кладёт декор
	-- (World/Models/SubwayStation), узора нет.
	{
		id = "Subway",
		name = "Подземка",
		boss = "Крысиный король",
		floor = "8B8478",
		accent = "3D8EE0",
		mood = "😐",
	},
	{
		id = "Desert",
		name = "Пустыня",
		boss = "Сфинкс",
		floor = "DBAF5C",
		accent = "E08A1E",
		mood = "😬",
		pattern = pattern("waves", "C98B33", 28, 0.38),
	}, -- пол темнее на 8 %: был пересвет
	{
		id = "Glacier",
		name = "Ледник",
		boss = "Йети-коллекционер",
		floor = "DDF3FF",
		accent = "4FC3F7",
		mood = "😨",
		pattern = pattern("diamonds", "8FD3F5", 20, 0.45),
	},
	{
		id = "Jungle",
		name = "Джунгли",
		boss = "Горилла",
		floor = "2E8B3A",
		accent = "1B7A2B",
		mood = "😠",
		pattern = pattern("tiles", "1E6B2A", 16, 0.45),
	},
	{
		id = "Bank",
		name = "Банк",
		boss = "Бронированный охранник",
		floor = "ECEFF1",
		accent = "F5A215",
		mood = "😡",
		pattern = pattern("grid", "D9A21E", 10, 0.7),
	},
	{
		id = "Volcano",
		name = "Вулкан",
		boss = "Лавовый голем",
		floor = "4E342E",
		accent = "FF5722",
		mood = "👹",
		pattern = pattern("waves", "FF6A1E", 22, 0.55),
	},
	{
		id = "Spaceport",
		name = "Космопорт",
		boss = "Пришелец-генерал",
		floor = "3B3561",
		accent = "6A45F5",
		mood = "😈",
		pattern = pattern("grid", "9B7BFF", 12, 0.75),
	},
	{
		id = "Castle",
		name = "Замок",
		boss = "Король-дракон",
		floor = "9E9E9E",
		accent = "C62828",
		mood = "☠️",
		pattern = pattern("tiles", "6E6E6E", 8, 0.4),
	},
}

-- Зоны карты (D86, трасса D76): зона = ступень биома, одной длины (MapLayout.ZoneSize); ступени идут подряд — Свалка
-- I → II → III → IV → Барахолка I … Первый выпуск — зоны 1–12 (Свалка, Барахолка, Подземка I–IV), 13–40 — обновлениями
-- (MapZones растёт, пороги и цены зон уже есть: Progression.ZoneStrength, Catch.Boom). Поля зоны — поля её биома и
-- biome (номер биома), stage (ступень 1…4), name — «Свалка II».
GameConfig.MapZones = 12
GameConfig.StagesPerBiome = 4
GameConfig.StageNames = { "I", "II", "III", "IV" }
GameConfig.Zones = (function()
	local out = {}
	for index = 1, GameConfig.MapZones do
		local biome = math.ceil(index / GameConfig.StagesPerBiome)
		local stage = index - (biome - 1) * GameConfig.StagesPerBiome
		local zone = table.clone(GameConfig.Biomes[biome])
		zone.biome = biome
		zone.stage = stage
		zone.biomeName = zone.name
		zone.name = zone.name .. " " .. GameConfig.StageNames[stage]
		out[index] = zone
	end
	return out
end)()

-- Боссы (D37, D40, D42): 4 предмета у каждого. Забрать предмет — победой в автобое (BattleService, Config/Battle); у
-- боссов, у которых боя ещё нет (3–10), без боя — только в тестовом режиме Studio (DevMode), в опубликованной игре —
-- нельзя.
GameConfig.Bosses = {
	FreeTakeInStudio = true,
	TakeDistance = 10, -- радиус подсказки «Забрать» у предмета
	TakeHold = 0.5, -- секунды удержания
}

-- Сцена записей монстров D78 (только Studio, DevTools «MonsterStage», Controllers/DevStageController): место — на поле
-- Ahead стадов дальше середины полосы броска, игрок — Aside стадов в стороне; FOV камеры, доля кадра под существо
-- (Fill; «Морда» — FaceFill по голове), оборот «turn» за Turn с, бег — Track стадов, сглаживание камеры Smooth с.
GameConfig.DevStage =
	{ Ahead = 25, Aside = 18, Fov = 40, Fill = 0.62, FaceFill = 0.8, Turn = 8, Track = 24, Smooth = 0.12 }

-- Тестовый режим владельца (решение владельца 2026-11-16: Король-дракон в опубликованной игре, обычный клиент Roblox).
-- Только подтверждённое DEV-место (вселенная UniverseId, место PlaceId) и только отдельный резервный сервер, куда
-- владельца переносит кнопка «Тест» в HUD (видна только владельцу) или команда чата /test. Там играет только
-- владелец, все профили — в памяти (ни PlayerData, ни Transfers не пишутся), закрытые боссы — на тестовых
-- площадках, действия — той же кнопкой («К дракону», «Бой», «Победа», «День», «Ночь», «Выход») или чатом. Обычные
-- серверы, прогрессия, экономика и сохранения не меняются. Enabled = false — режим выключен целиком (команд нет,
-- резервные серверы не создаются). Server/Util/OwnerTest, Server/Services/OwnerTestService.
GameConfig.OwnerTest = {
	Enabled = true,
	UniverseId = 10776417796, -- Snatch It DEV (закрытая)
	PlaceId = 81392528393796,
	Zone = 10, -- босс тестового боя без числа (/fight, кнопка «Бой») — Король-дракон; /fight N — босс зоны N
	Slot = 1, -- предмет у босса, за который идёт тестовый бой
	FightHp = 1e12, -- HP бойца и босса только этого боя: длинный бой (сон → бой → залпы); числа боя не меняются
	BossHp = 1e12,
	-- Место бойца в осях босса (x — левый бок, z — вперёд): FightAt — при /fight, WinAt — при /win (HP босса 1,
	-- следующий удар бойца побеждает); WinAt нет — боец остаётся, где стоит (босс сам подходит к нему).
	Spots = {
		[10] = { FightAt = Vector2.new(0, 30), WinAt = Vector2.new(0, 15) }, -- дракон не ходит: залпы издалека, затем к морде
	},
	DefaultSpot = { FightAt = Vector2.new(0, 16) }, -- боссы 1–9 ходят за бойцом
	ViewAt = Vector2.new(-12, 42), -- «К дракону»: место владельца перед спящим драконом, без боя
	CommandCooldown = 2, -- секунд между действиями владельца (кнопка «Тест» и команды чата)
}

-- D31: качалка — одно поле с огромной гантелью; уровни и сила гантели — Progression.Dumbbell (шаг 4).

-- Презентация экспоната после размещения (UI_KIT.md). 0 — только уведомление.
GameConfig.Presentation = {
	Duration = { Common = 0, Rare = 0, Epic = 1.5, Legendary = 3, Secret = 4 }, -- секунды
	ViewerRadius = 60, -- другие игроки в этом радиусе видят прожектор и название
	LightHeight = 10, -- прожектор над верхом витрины, стадов
	LightRange = 18,
	LightAngle = 40,
	LightBrightness = 6,
	LiftHeight = 1.5, -- подъём экспоната у владельца, стадов
	SpinTurns = 1, -- оборотов за презентацию
	TitleHeight = 3, -- название над верхом экспоната, стадов
	TitleSize = UDim2.fromOffset(320, 110),
	TitleMaxDistance = 120,
}

-- Звуки. Пустая строка — звук не играет. Asset id выбирает дизайнер, сюда вписывает его.
GameConfig.Sounds = {
	Presentation = { Rare = "", Legendary = "", Secret = "" }, -- презентация экспоната по редкости
	Place = "", -- любое выставление (и Common)
	-- D55: звуков пока нет (решение владельца 2026-11-08) — место для них; ID — от владельца
	Lovibum = { Throw = "", Open = "", Absorb = "", Wobble = "", Caught = "", Escape = "", Buy = "" },
	-- D75, втягивание в Ловибум (решение владельца 2026-11-28): места под звуки, ID — от владельца. Beam — луч,
	-- Pop — существо с хлопком влетает внутрь, Snap — Ловибум захлопнулся, Click — щелчок после третьего качания,
	-- Crack — Ловибум трещит (босс вырывается), Roar — босс рвётся, Caught — «ПОЙМАН!», Yank — рывок существа к
	-- Ловибуму, Thud — удар босса о трассу.
	-- Звуки показа (владелец 2026-11-29): свои, ElevenLabs Sound Effects API (тариф Creator, коммерческая лицензия),
	-- журнал запросов и лицензии — docs/AUDIO.md; файлы — assets/audio/sfx/*.ogg. Пусто — звука нет (ещё не загружен).
	-- Throw — бросок, Flight — свист полёта (петля), Land — удар о трассу (и прыжок босса), Reveal — раскрытие,
	-- Beam — гул луча (петля до хлопка), Pop — втягивание и хлопок, Wobble — качание, Click — щелчок, Crack — треск
	-- Ловибума, Yank — рывок, Roar — рёв босса, Caught — «ПОЙМАН!», Fanfare* — экран выпадения по редкости этажа
	-- (Common — Деревянный … Мраморный) и появление босса.
	Capture = {
		-- замах (Throw), вылет (Launch — через LaunchDelay после замаха), полёт (Flight, петля) — ProSoundEffects из
		-- библиотеки Roblox, выбор владельца по пробе (2026-12-01): Synth Air Whoosh Karate Swishes, Rising Whoosh
		-- Hissing Suck Burst, Magic Wind Airy Whooshy Wind 2. Шага шкалы нет (владелец 2026-12-01: в образце на шкале
		-- только музыка); «Идеально!» — PerfectChime, треск земли — GroundCrack (ниже)
		Throw = "rbxassetid://9126046496",
		Flight = "rbxassetid://9116431856",
		Launch = "rbxassetid://9125807267",
		Land = "rbxassetid://96251620594250",
		Reveal = "",
		Beam = "rbxassetid://93576266639015",
		Pop = "rbxassetid://111004450447331",
		Wobble = "rbxassetid://73178639492832",
		Click = "rbxassetid://130060304152882",
		Crack = "rbxassetid://79178539349196",
		Yank = "rbxassetid://105488869044053",
		Roar = "rbxassetid://111963075761586",
		Caught = "rbxassetid://118399231599809",
		FanfareCommon = "",
		FanfareGold = "rbxassetid://99934664272152",
		FanfareMythic = "rbxassetid://138677740406887",
		FanfareDiamond = "rbxassetid://140059215624926",
		FanfareBoss = "rbxassetid://120597073417188",
		-- по видео-образцу владельца (2026-11-29): LandChime — звон удара Ловибума, Ambience — ветер под подлётом
		-- камеры (петля), Tick — тиканье подлёта, Riser — нарастание под открытие имени (обрывается резко),
		-- RevealHit — удар раскрытия с блёстками
		LandChime = "rbxassetid://132752359166072",
		-- босс: низкий гул земли под «ЧТО-ТО ЕЩЁ…» (нарастает к прыжку) и сердцебиение (владелец 2026-11-29)
		Rumble = "rbxassetid://117242548546559",
		Heartbeat = "rbxassetid://97375922565472",
		-- эпичная поимка (владелец 2026-11-29): слоёные акценты — саб + оркестровая вставка Eleven Music + блеск
		-- (StingReveal — удар раскрытия полного шоу, StingGold/Mythic/Diamond — фанфара захлопа по редкости этажа,
		-- StingBoss — выход босса, StingCaught — «ПОЙМАН!»); позы сопротивления — Yank, Skid (упёрлось), Scratch
		-- (вцепилось); BeamSnap — босс рвёт луч
		StingReveal = "rbxassetid://79470787829204",
		StingGold = "rbxassetid://100239398047429",
		StingMythic = "rbxassetid://86235933054293",
		StingDiamond = "rbxassetid://115571992531382",
		StingBoss = "rbxassetid://92597878059632",
		StingCaught = "rbxassetid://111802291948055",
		Skid = "rbxassetid://140036255708132",
		Scratch = "rbxassetid://76252179013798",
		BeamSnap = "rbxassetid://89953403809596",
		Ambience = "rbxassetid://130770298173656",
		Tick = "rbxassetid://101581398032234",
		Riser = "rbxassetid://116655459896534",
		RevealHit = "rbxassetid://78271964618062",
		-- D79: шаг бега глазами монстра — короткий тихий «тук» (образец: 29 мс, ~3 кГц, 2.55 в секунду): встроенный звук
		-- шагов Roblox, один удар из петли (StepRegions — начало и конец, с; чередуются), ускорен в StepSpeed раз
		Step = "rbxasset://sounds/action_footsteps_plastic.mp3",
		StepRegions = { { 0.635, 0.69 }, { 0.765, 0.81 } },
		StepSpeed = 1.75,
	},
	-- Громкость звуков показа (файлы уже выровнены по громкости): по умолчанию Default, петли тише. 2026-11-29: −1.3 дБ
	-- (на записях рывки, треск и хлопок поверх гула луча и рёв с фанфарой босса упирались в потолок).
	-- Throw, Launch, Flight (2026-12-01) — звуки библиотеки: громкость по записи в Studio под уровень класса
	-- (scripts/audio/build_tracks.py: замах и вылет −20 дБ, полёт −22 дБ)
	CaptureVolume = {
		Default = 0.6,
		Flight = 1.04,
		Beam = 0.4,
		Wobble = 0.5,
		Click = 0.7,
		Ambience = 0.8,
		Throw = 1.49,
		Launch = 0.885,
		Step = 0.35,
	},
	-- Звуковая схема показа (владелец 2026-11-29, как в образце): удар — LandChime, музыка обрывается; подлёт —
	-- ветер и Tick каждые TickEvery с (доля темпа лобби 144); имя по буквам — Riser (длина файла Riser, с; играет с
	-- такого места, чтобы обрыв пришёлся на раскрытие); пауза HitPause — RevealHit; фанфара — только Золотой+ и босс,
	-- через FanfareAfter после удара раскрытия.
	CaptureShow = {
		TickEvery = 60 / 144,
		Riser = 2.5,
		HitPause = 0.1,
		FanfareAfter = 0.5,
		Stagger = 0.15,
		Heartbeat = { 0.3, 1.7 },
	},
	-- Микс показа (владелец 2026-11-29, «звук с помехами»): у групп «Показ» и «Показ: акценты» компрессор (порог, дБ;
	-- ratio; атака и отпускание, с); под акцентом (удар раскрытия, фанфары, «ПОЙМАН!») «Показ» — доля DuckSfx (−6 дБ),
	-- музыка — DuckMusic (−12 дБ) на DuckHold с; Bed — громкость ветра-подложки весь показ (без цифровой тишины).
	ShowMix = {
		Threshold = -12,
		Ratio = 4,
		Attack = 0.005,
		Release = 0.15,
		DuckSfx = 0.5,
		DuckMusic = 0.25,
		DuckHold = 1.4,
		DuckIn = 0.04,
		DuckOut = 0.35,
		Bed = 0.35,
	},
	-- Дорожки показа (дизайнер 2026-11-29, стиль симулятора Roblox): цельный звук сцены от удара Ловибума (ShowNormal,
	-- ShowGold, ShowMythic, ShowDiamond) или от начала второго акта (ShowBoss) — scripts/audio/build_tracks.py;
	-- пусто — прежние отдельные звуки. TrackLibrary — удары звуками библиотеки Roblox (партнёры ProSoundEffects, APM
	-- Music) в их моменты: { t = с, id = "rbxassetid://…", volume }.
	-- v5 2026-12-01: удар и буква — Kenney CC0; нарастание и раскрытие — звуки библиотеки (TrackLibrary); босс — v3
	Tracks = {
		ShowNormal = "rbxassetid://96109738957096",
		ShowGold = "rbxassetid://88307591726363",
		ShowMythic = "rbxassetid://119164260319324",
		ShowDiamond = "rbxassetid://89835370761849",
		ShowBoss = "rbxassetid://89538540664422",
	},
	TrackVolume = 0.8,
	-- Вылет — через LaunchDelay с после замаха.
	LaunchDelay = 0.2,
	-- «Идеально!» (владелец 2026-12-01: мягче, шкатулка, тише на 4–6 дБ, мягкая атака, без резких верхов): три ноты
	-- музыкальной шкатулки вверх (ProSoundEffects «Music Box Swan Lake Single Notes 3», PlaybackSpeed Speeds) через Gap
	-- с; громкость — уровень −23 дБ (на 5 дБ тише «дзынь»), нарастание за Attack с, верха срезаны на HighGain дБ,
	-- каждая нота звучит Length с.
	PerfectChime = {
		Id = "rbxassetid://9117042092",
		Speeds = { 1, 1.26, 1.498 },
		Gap = 0.11,
		Volume = 0.52,
		Attack = 0.04,
		HighGain = -8,
		Length = 1.3,
	},
	-- Треск земли (владелец 2026-12-01: эпичнее и по силе разлома, слоями ProSoundEffects, в кадр разлома): сила нажатия
	-- < MediumFrom — Weak, иначе Medium, «Идеально!» (1) — Perfect. Слой: { id, volume, length? (обрыв, с), fade? (с) };
	-- громкость — по записи в Studio под уровень (хруст −17…−18, осыпь −20, бум −13, гул −22 дБ). Light — доля громкости
	-- у других игроков (звук в мире у ног).
	-- Хруст — Shale Break Low End Crackling Rock 9; осыпь — Rock Crack Crackling Debris Splattering 1; бум — Sub Boom
	-- Slapback Element 1 (96 % энергии ниже 150 Гц); гул — Earthquake Cracking 3.
	GroundCrack = {
		MediumFrom = 0.5,
		Light = 0.5,
		Weak = { { id = "rbxassetid://9119050286", volume = 0.5 } },
		Medium = {
			{ id = "rbxassetid://9119050286", volume = 0.56 },
			{ id = "rbxassetid://9118582938", volume = 1.1 },
		},
		Perfect = {
			{ id = "rbxassetid://9119661511", volume = 0.99 },
			{ id = "rbxassetid://9119050286", volume = 0.56 },
			{ id = "rbxassetid://9118582938", volume = 1.24 },
			{ id = "rbxassetid://9114219864", volume = 0.33, length = 1.3, fade = 0.4 },
		},
	},
	-- Щелчки счётчика «1 из N» в полном шоу (дизайнер 2026-11-30): на смену видимых цифр; от первой видимой цифры к
	-- раскрытию промежуток GapFrom → GapTo с (ускоряются), тон PitchFrom → PitchTo; Volume — на 6 дБ тише нарастания
	-- в дорожке (Tick −8 дБ RMS → −27 дБ)
	CounterClick = { Key = "Tick", GapFrom = 0.16, GapTo = 0.05, Volume = 0.11, PitchFrom = 1.0, PitchTo = 1.6 },
	-- scripts/audio/tracks.json: удары звуками библиотеки Roblox (volume — под уровень класса; stop — момент дорожки, где
	-- звук обрывается). Выбор владельца 2026-12-01: нарастание — Light Cone Suck (обрыв за 0.1 с до раскрытия), удар
	-- раскрытия — Magic Poof Punchy, через 0.52 с Magic Burst 1 (как в образце)
	TrackLibrary = {
		ShowNormal = {
			{ t = 0.555, id = "rbxassetid://9116405618", volume = 1.265 },
			{ t = 1.075, id = "rbxassetid://9116384485", volume = 0.664 },
		},
		ShowGold = {
			{ t = 1.24, id = "rbxassetid://9125626602", volume = 0.875, stop = 3.61 },
			{ t = 3.712, id = "rbxassetid://9116405618", volume = 1.265 },
			{ t = 4.232, id = "rbxassetid://9116384485", volume = 0.664 },
		},
		ShowMythic = {
			{ t = 1.24, id = "rbxassetid://9125626602", volume = 0.875, stop = 3.61 },
			{ t = 3.712, id = "rbxassetid://9116405618", volume = 1.265 },
			{ t = 4.232, id = "rbxassetid://9116384485", volume = 0.664 },
			{ t = 9.515, id = "rbxassetid://9045294353" },
		},
		ShowDiamond = {
			{ t = 1.24, id = "rbxassetid://9125626602", volume = 0.875, stop = 3.61 },
			{ t = 3.712, id = "rbxassetid://9116405618", volume = 1.265 },
			{ t = 4.232, id = "rbxassetid://9116384485", volume = 0.664 },
			{ t = 9.515, id = "rbxassetid://1844278029" },
		},
		ShowBoss = {
			{ t = 2.987, id = "rbxassetid://9116384485", volume = 0.748 },
			{ t = 3.179, id = "rbxassetid://9113980319", volume = 1.617 },
			{ t = 6.123, id = "rbxassetid://9113980319", volume = 1.145 },
			{ t = 8.704, id = "rbxassetid://9113980319", volume = 1.285 },
		},
	},
	-- Сцена поимки D79 (владелец 2026-12-01, ответы 7–8): звук — подсказки по меткам сцены (Shared/CaptureScene.Timeline),
	-- а не по времени от удара: длина ступени не ломает синхрон. Дорожки ShowNormal/Gold/Mythic/Diamond в новой сцене
	-- не играют; ShowBoss и звуки второго акта — как сейчас. Подсказка: { at = "<метка>", dt = с после неё, id, volume,
	-- stop? = "<метка>" — обрыв на ней, byFloor? = { этаж = id } — вместо id на этих этажах }. Сохранены выбранные
	-- владельцем: нарастание Light Cone Suck 9125626602, удар раскрытия Magic Poof Punchy 9116405618 и через 0.52 с
	-- Magic Burst 1 9116384485 (громкости — как в TrackLibrary). Джинглы ступеней — временно рекомендации
	-- scripts/audio/tier_music.json (APM): обычная «Funny Time», редкая «Fairytown Waltz — Tag3», эпичная «Heraldic
	-- Entrance», босс «Olympic Victory — Sting Alt»; точная длина и хвост — проверить в Studio, меняются одной строкой.
	-- Шаги бега — Capture.Step на метках «касается земли» клипа бега монстра (без клипа — Throw.Show.Scene.Eyes.Steps
	-- в секунду).
	Scene = {
		Common = {
			{ at = "Reveal", dt = 0, id = "rbxassetid://9116405618", volume = 1.265 },
			{ at = "Reveal", dt = 0.52, id = "rbxassetid://9116384485", volume = 0.664 },
			{ at = "Reveal", dt = 0.1, id = "rbxassetid://1841172502", volume = 0.5 },
			{ at = "Snap", dt = 0, id = "rbxassetid://111004450447331", volume = 0.6 },
			{ at = "Wobble1", dt = 0, id = "rbxassetid://73178639492832", volume = 0.5 },
			{ at = "Click", dt = 0, id = "rbxassetid://130060304152882", volume = 0.7 },
		},
		Rare = {
			{ at = "RunStart", dt = 0, id = "rbxassetid://9125626602", volume = 0.875, stop = "Beat" },
			{ at = "Reveal", dt = 0, id = "rbxassetid://9116405618", volume = 1.265 },
			{ at = "Reveal", dt = 0.52, id = "rbxassetid://9116384485", volume = 0.664 },
			{ at = "Reveal", dt = 0.1, id = "rbxassetid://1848271878", volume = 0.6 },
			{ at = "Snap", dt = 0, id = "rbxassetid://111004450447331", volume = 0.6 },
			{ at = "Wobble1", dt = 0, id = "rbxassetid://73178639492832", volume = 0.5 },
			{ at = "Wobble2", dt = 0, id = "rbxassetid://73178639492832", volume = 0.5 },
			{ at = "Click", dt = 0, id = "rbxassetid://130060304152882", volume = 0.7 },
		},
		Epic = {
			{ at = "ToneStart", dt = 0, id = "rbxassetid://9125626602", volume = 0.875, stop = "Beat" },
			{ at = "Reveal", dt = 0, id = "rbxassetid://9116405618", volume = 1.265 },
			{ at = "Reveal", dt = 0.52, id = "rbxassetid://9116384485", volume = 0.664 },
			{ at = "Reveal", dt = 0.1, id = "rbxassetid://1841185010", volume = 0.7 },
			{ at = "Snap", dt = 0, id = "rbxassetid://111004450447331", volume = 0.6 },
			{
				at = "Snap",
				dt = 0.15,
				id = "rbxassetid://100239398047429",
				volume = 0.6,
				byFloor = { Mythic = "rbxassetid://86235933054293", Diamond = "rbxassetid://115571992531382" },
			},
			{ at = "Wobble1", dt = 0, id = "rbxassetid://73178639492832", volume = 0.5 },
			{ at = "Wobble2", dt = 0, id = "rbxassetid://73178639492832", volume = 0.5 },
			{ at = "Wobble3", dt = 0, id = "rbxassetid://73178639492832", volume = 0.5 },
			{ at = "Click", dt = 0, id = "rbxassetid://130060304152882", volume = 0.7 },
		},
		-- второй акт: дорожка ShowBoss, её удары и StingCaught — как сейчас; джингл босса — после «ПОЙМАН!»; hold — звучит
		-- до конца (не дольше Throw.Show.BossAct.Jingle.Max), карточка босса держится, пока он играет (D80)
		Boss = {
			{ at = "Caught", dt = 0.5, id = "rbxassetid://9043656149", volume = 0.7, hold = true },
		},
	},
	-- D79 шаг 6: в первом акте новой сцены эти отдельные звуки показа (Capture.*) молчат — их место заняли подсказки
	-- Sounds.Scene: удар раскрытия — Magic Poof + Magic Burst, нарастание под счёт — Light Cone Suck, хлопок, качания,
	-- щелчок и фанфара этажа на хлопке — по меткам (World/CaptureCues). Второй акт — как прежде (дорожка ShowBoss).
	SceneMutes = {
		RevealHit = true,
		StingReveal = true,
		Riser = true,
		Pop = true,
		Wobble = true,
		Click = true,
		StingGold = true,
		StingMythic = true,
		StingDiamond = true,
	},
	-- Затухание звучащих подсказок, с: Switch — переход ко второму акту (джингл первого акта не тянется под «ЧТО-ТО
	-- ЕЩЁ…»), End — конец показа (хвост джингла уходит под возвращение музыки лобби). [наше], проверить в Studio.
	-- Пропуск касанием во втором акте гасит джингл босса быстрее — Throw.Show.BossAct.Jingle.Skip (D80).
	SceneFade = { Switch = 0.25, End = 1.5 },
	-- Тренировка: Pop — каждый подход («+N»), LevelUp — повышение уровня гантели.
	Training = { Pop = "rbxassetid://75325620068296", LevelUp = "rbxassetid://77164079651537" },
	TrainingVolume = { Pop = 0.5, LevelUp = 0.7 },
	-- Музыка (владелец 2026-11-29, по образцу): Lobby — постоянная петля, Throw — шкала, замах и полёт (обрывается на
	-- ударе Ловибума). Пусто — тишина. Fade — сколько с затухает старая и нарастает новая; Back — возврат лобби после
	-- показа (капсула в руках).
	Music = { Lobby = "rbxassetid://79241664907496", Throw = "rbxassetid://126238713558123" },
	-- Лобби (дизайнер 2026-11-29: «надоедает»): на 6 дБ тише (0.5 → 0.25); 3–4 трека по очереди LobbyPlaylist, между
	-- ними пауза LobbyPause с; пустой список — прежняя одна петля Music.Lobby. Кнопка «Музыка: вкл/выкл» — в меню слева.
	-- Музыка «как в видео» (2026-12-01, scripts/audio/music_rank.json, лист reports/2026-12-01_1725_…): вариант A —
	-- «Woodland Walks» (APM: пиццикато струнных, 137 BPM, до мажор); стоит по решению владельца до его выбора из A–E
	LobbyPlaylist = {
		"rbxassetid://9043323476", -- Woodland Walks
	},
	LobbyPause = 6,
	MusicVolume = { Lobby = 0.25, Throw = 0.5 },
	MusicFade = { Fade = 0.25, Back = 0.5 },
}

-- Светящиеся части существ (роль glow — стёкла фонарей сороконожки, владелец 2026-11-29): мягкий свет вокруг.
GameConfig.CreatureGlow = { Brightness = 1.5, Range = 7 }

-- Запас к дистанции на сервере: позиция игрока на сервере слегка отстаёт от клиента.
GameConfig.DistanceTolerance = 4

-- Подсказка с удержанием («Украсть», «Взломать»): Roblox на сервере шлёт конец удержания раньше Triggered, поэтому
-- отпускание считается отменой, только если за ReleaseGrace секунд не пришёл Triggered (Util/Prompts.BindHold).
GameConfig.HoldRelease = {
	ReleaseGrace = 0.3,
}

-- Не чаще N запросов в секунду на игрока.
GameConfig.RateLimits = {
	Pickup = 4,
	Display = 4,
	Drop = 4,
	Storage = 4,
	Move = 4,
	Rotate = 6,
	Steal = 4,
	PvpAttack = 4, -- запросов удара в секунду (сама частота ударов — Battle.Player.AttackInterval)
	Shop = 4, -- покупки Ловибумов (D55)
	Catch = 4, -- запросы мини-игры поимки (сами броски — не чаще Catch.Game.ThrowGap)
	MuseumUpgrade = 2, -- запросы «Улучшить музей» (D56)
	TowerBuild = 4, -- «Построить этаж» (этап B, режим башни DEV)
	Elevator = 3, -- запросы лифта (этап B)
	Throw = 6, -- действия броска вдаль (D75): шкала, нажатие, продажа
	Settings = 4, -- переключатели окна «Настройки» (D80)
}

-- Музей-небоскрёб (этап B, docs/TOWER_PLAN.md v3): технический прототип только в Studio с DevMode, для явно
-- включённых игроков (Util/TowerMode). Числа — техника (размеры каркаса, LOD, анимации), не баланс. Оси башни: центр
-- Center от точки пола участка (Floor, вход в −Z), пол холла — на высоте пола музея; этаж i стоит на высоте
-- Lobby.Height + (i − 1) × FloorHeight (Shared/TowerRules.BaseY).
GameConfig.Tower = {
	DevOnly = true, -- этап B: башня — только Studio DevMode (в опубликованной игре всегда выключена)
	FloorHeight = 20, -- стандарт стыковки этажей, стадов
	Slab = 1, -- толщина плиты пола
	Wall = 1, -- толщина наружных стен каркаса
	Half = Vector2.new(18, 17), -- полуразмер каркаса по X и Z (контур зала музея 36 × 33.4 — закрывает проём хранилища)
	Center = Vector3.new(0, 0, 4), -- центр башни в осях участка
	Lobby = {
		Height = 20, -- холл — нулевой этаж той же высоты
		Door = Vector2.new(10, 10), -- проём входа (ширина, высота)
		Step = Vector2.new(1.6, 0.65), -- ступень с травы (глубина, высота)
		Rise = 1.3, -- пол музея над травой (MapLayout.Heights.Floor − Ground)
	},
	Landing = { Center = Vector3.new(0, 0, 12), Half = Vector2.new(4, 4) }, -- площадка лифта (всегда пуста)
	Spots = { -- места высадки лифта (оси этажа), по кругу
		Vector3.new(-2, 0, 10.5),
		Vector3.new(2, 0, 10.5),
		Vector3.new(-2, 0, 13.5),
		Vector3.new(2, 0, 13.5),
	},
	SpotHeight = 3, -- корень персонажа над полом при высадке
	SpotReuse = 2, -- секунд: место высадки, занятое недавно, пропускается
	ElevatorPoint = Vector3.new(0, 3, 12), -- подсказка «Лифт» (оси этажа)
	ElevatorDistance = 8, -- от точки лифта до игрока на сервере, стадов
	-- главный экспонат на тумбе временного этажа (у тем — своё место, Floors/<тема>.exhibit); Yaw — поворот лица
	-- предмета (лицо модели — −Z), 180: к игроку, который выходит из лифта сзади зала
	Exhibit = { Center = Vector3.new(0, 0, -3), Plinth = Vector3.new(6, 2, 6), Yaw = 180 },
	BuildSeconds = 2, -- анимация появления этажа
	ShiftSeconds = 1, -- анимация сдвига этажей после удаления
	ShiftLock = 1.5, -- лифт этой башни закрыт на время перестройки
	Lod = {
		Interior = 45, -- интерьер, если камера ближе к центру этажа (иначе — свой этаж ±1)
		Facade = 250, -- фасад; дальше — силуэт: он есть у каждого этажа всегда, башня видна целиком с любого места
		Hysteresis = 1.1, -- уровень покидается на 110 % порога
		MinSwap = 1, -- секунд: фасад и силуэт этажа меняются не чаще (кроме входа в интерьер)
		UnloadDelay = 5, -- интерьер выгружается через столько секунд после ухода
		Step = 0.25, -- секунд между проходами
	},
	BuildPartsPerFrame = 250, -- деталей убранства за кадр у клиента
	StressParts = 240, -- нагрузочный интерьер (атрибут Workspace TowerStress, замеры)
	FillMax = 100, -- этажей на башню в нагрузочной команде TowerFill
}

-- Поимка «Ловибум», магазин, живые существа, обучение (D55) — Config/Catch (цены боссов 1–3 утверждены D55,
-- 4–10 — D56; продаются только уровни готовых боссов).
GameConfig.Catch = require(script.Parent.Catch)

-- Катсцена «босс съел существо и отрыгнул этаж» (D74, этап А) — Config/Devour.
GameConfig.Devour = require(script.Parent.Devour)

-- «Бросок вдаль» (D75, основной цикл) — Config/Throw.
GameConfig.Throw = require(script.Parent.Throw)

-- Долгая прогрессия (D29–D31): боссы, гантель, музей, сила музея, доход, редкость, каталог, скорость.
-- Отдельный файл, чтобы его читал симулятор scripts/sim/progression.py.
GameConfig.Progression = require(script.Parent.Progression)

return GameConfig
