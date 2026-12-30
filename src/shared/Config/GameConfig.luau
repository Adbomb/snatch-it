-- Общие настройки игры: числа баланса, размеры мира, лимиты запросов.
-- Читается и сервером, и клиентом. Зависит от Config/Progression (числа D29–D31), Config/MuseumSet (D101).

local MuseumSet = require(script.Parent.MuseumSet) -- набор музея (D117): раскладка (места, зоны защиты, лазеры) и числа
local MuseumLayout = MuseumSet.Layout
local Progression = require(script.Parent.Progression) -- таблицы силы, дохода, цен и мест музея (D122)

local GameConfig = {}

-- Режим разработчика: подробные логи в Output. Перед релизом выключить.
GameConfig.DevMode = true
-- «DevWalk» (D133, только Studio): точка «дома» в осях участка, сколько отступить от края полосы броска и от края места;
-- PaceSeconds — раз в сколько секунд честный прогон пишет темп ([Pace]).
GameConfig.Dev = { WalkHome = Vector3.new(0, 0, 20), WalkSide = 4, WalkSlot = 2.5, PaceSeconds = 60 }

GameConfig.Data = {
	-- D122: сохранения с нуля — новые имена; данные под прежними («PlayerData», «Transfers») не удаляются
	StoreName = "PlayerData7",
	KeyPrefix = "Player_",
	SaveCooldown = 10, -- секунд между внеочередными сохранениями после изменения профиля
	-- D52: запись ключа DataStore — не чаще раза в 6 с; наши сохранения профиля (подтверждение кражи, внеочередные) —
	-- не чаще раза в столько секунд
	MinSaveInterval = 7,
	TransferStoreName = "Transfers7", -- журнал передачи украденного (DESIGN §6, D46)
}

-- Кража в Судную ночь (D37, D46). Лимиты (1 кража на вора, 1 потеря на музей за событие) и 10 с доставки — D37.
GameConfig.Theft = {
	HoldSeconds = 3, -- удержание «Украсть» (E на ПК, экранная кнопка на телефоне), D46
	HoldTolerance = 1, -- запас на сеть при проверке удержания на сервере: с 0.25 честную кражу срывал скачок сети
	Distance = MuseumSet.Reach.Steal, -- радиус «Украсть» у постамента (стадов; дальше — удержание прерывается)
	SaveTimeout = 20, -- сколько ждать записи профиля при передаче владения
	CheckSeconds = 0.5, -- как часто сервер проверяет, не вышло ли время кражи и доставки
	SignSeconds = 1, -- как часто в Судную ночь пересчитывать знаки над музеями (взлом и кража меняют их сразу)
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
-- покупка — всегда, кроме Судной ночи (D126), установка — только в подготовку, установленное исчезает после Судной ночи,
-- купленное остаётся; цена устройства — доля цены взлома того же уровня; взлом — одноразовая отмычка, 5 с, уроном не
-- прерывается, дверь открыта до конца ночи; капкан — 10 с. D56: цены взлома уровней 7–10 — 1B / 10B / 30B / 80B
-- (уровни 1–6 — D37); купленное устройство защиты привязано к уровню музея на момент покупки и ставится только на
-- музей этого уровня (Shared/DefenseRules). Расстановка D46 в музее Б (D101, §8.2 «защита — на пандусах»): ловушка,
-- робот и капкан — во дворе у главного пьедестала, за ним и у пандусов (Hall.Allowed), не на ковре и у ворот, не на
-- ступени пьедестала, не у мест, скамеек, кадок и двери хранилища (Hall.Forbidden); дверь — в воротах, лазер —
-- «Вход» у ворот и «Галерея» поперёк двора за пьедесталом (имя прежнее — оно в сохранениях). «В музее» — внутренний
-- пол обоих этажей. Координаты — в осях участка (середина фасада на полу, вход −Z; Layout.Plot).
-- ПРЕДВАРИТЕЛЬНО (D37 не утвердил): эффекты ловушки, урон лазера; цена капкана не утверждена — капкан не продаётся.
GameConfig.Defense = {
	MaxDevices = 5,
	-- взлом музея уровня 1…10 (D122): основа цен — устройства (Share) и отмычка (LockpickShare) стоят её долю
	HackPrices = { 1e3, 5e3, 2e4, 1e5, 5e5, 2e6, 8e6, 1.5e7, 4e7, 6e7 },
	Share = { Trap = 0.10, Laser = 0.15, Door = 0.20, Robot = 0.30 }, -- доля цены взлома (D37); Snare — нет цены
	LockpickShare = 0.2, -- отмычка — как дверь того же уровня (D127 п. 7)
	HackSeconds = 5, -- «Hack»: есть отмычка уровня двери или выше
	BreakSeconds = 12, -- «Break»: без отмычки (D126)
	BreakNotice = 5, -- не чаще, чем раз в столько секунд, хозяину «ломают дверь»
	BreakTolerance = 1, -- запас на сеть при проверке удержания «Break» (D127); у «Hack» — тоже 1 с, Theft.HoldTolerance
	Hall = {
		MinX = MuseumLayout.Plot.Inside.MinX, -- внутренний пол музея (оба этажа, до стен)
		MaxX = MuseumLayout.Plot.Inside.MaxX,
		MinZ = MuseumLayout.Plot.Inside.MinZ,
		MaxZ = MuseumLayout.Plot.Inside.MaxZ,
		Allowed = MuseumLayout.Plot.Allowed, -- куда можно (x0, x1, z0, z1)
		Forbidden = MuseumLayout.Plot.Forbidden, -- куда нельзя
		ShowcaseClear = MuseumLayout.Plot.ShowcaseClear, -- от центра места (13 × 13) до устройства по каждой оси
		ChestClear = MuseumSet.Defense.ChestClear, -- от центра сундука
		DeviceGap = MuseumSet.Defense.DeviceGap, -- между устройствами
	},
	Door = MuseumLayout.Plot.Door, -- дверь взлома в проёме ворот (размер, середина в осях участка)
	Lasers = { -- лучи поперёк прохода на высоте y (Layout.Plot.Lasers)
		Entrance = {
			z = MuseumLayout.Plot.Lasers.Entrance.z,
			x0 = -MuseumLayout.Plot.Lasers.Entrance.length / 2,
			x1 = MuseumLayout.Plot.Lasers.Entrance.length / 2,
			y = MuseumLayout.Plot.Lasers.Entrance.y,
		},
		Gallery = {
			z = MuseumLayout.Plot.Lasers.Gallery.z,
			x0 = -MuseumLayout.Plot.Lasers.Gallery.length / 2,
			x1 = MuseumLayout.Plot.Lasers.Gallery.length / 2,
			y = MuseumLayout.Plot.Lasers.Gallery.y,
		},
	},
	Trap = {
		Radius = MuseumSet.Defense.Trap,
		Damage = 0.2, -- ПРЕДВАРИТЕЛЬНО: доля максимального HP вора
		Effect = "Slow", -- ПРЕДВАРИТЕЛЬНО: "Slow" | "Stun" | "Damage" (D37: варианты в конфиге)
		Slow = 0.5, -- множитель скорости
		SlowSeconds = 3,
		StunSeconds = 2,
		Cooldown = 4, -- секунд до повторного срабатывания на того же вора
	},
	-- ПРЕДВАРИТЕЛЬНО: урон — доля HP; Beam — толщина видимого луча
	Laser = { Width = 1.2, Damage = 0.1, Cooldown = 2, Beam = MuseumSet.Defense.BeamThick },
	-- D124: бьёт раз в Interval с, Damage — доля максимального HP вора; ломается за Hits ударов любого вора, сила и
	-- уровень музея не важны. Top — выше этого над полом первого этажа вора не достаёт
	Robot = {
		Hits = 8,
		Damage = 0.1,
		Interval = 1.2,
		Radius = MuseumSet.Defense.Robot,
		Top = MuseumSet.Defense.RobotTop,
	},
	Snare = { Radius = MuseumSet.Defense.Snare, Seconds = 10 }, -- 10 с — D37
	Bubble = { Radius = MuseumSet.Defense.Snare, Seconds = 5 }, -- ловушки за Robux (D143): радиус — как у капкана
	Disco = { Radius = MuseumSet.Defense.Snare, Seconds = 5 },
	Tick = 0.2, -- как часто сервер проверяет воров у устройств
	-- путь вора за такт длиннее (стадов) и переносил сервер — это перенос: устройства смотрят только точку; без переноса
	-- сервером (прыжок, телепорт) — проверяется путь (D52)
	TrackStep = 10,
	HackDistance = MuseumSet.Defense.Hack, -- от середины двери до взломщика (стадов)
	DoorEject = MuseumSet.Defense.DoorEject, -- куда выставить чужого из зала: от двери наружу (оси участка)
	-- выброс за дверь (D123): случайный сдвиг по x до ±Spread; из Tries точек — первая свободная (Body — место под
	-- персонажа, середина — корень) не ближе Apart к другим людям, такой нет — самая просторная
	Eject = { Spread = 4, Tries = 16, Apart = 3, Body = Vector3.new(4, 5, 4) },
	NoticeCooldown = 3, -- секунд между одинаковыми подсказками вору
	HallMargin = MuseumSet.Defense.HallMargin, -- «в музее»: внутренний пол + запас к стенам
	HallHeight = Vector2.new(MuseumLayout.Plot.Inside.MinY, MuseumLayout.Plot.Inside.MaxY), -- «в музее»: от пола 1-го этажа
	TrapHeight = MuseumSet.Defense.TrapHeight, -- ловушка срабатывает, если вор не выше этого над полом
	StandHeight = 3, -- высота корня обычного аватара над полом: лишний рост высокого к TrapHeight прибавляется
	LaserHeight = MuseumSet.Defense.LaserHeight, -- лазер — если вор не выше луча на столько
	RobotAim = 2.3, -- высота корпуса робота (цель для ударов)
	PushDepth = MuseumSet.Defense.PushDepth, -- отброс от устройства — к выходу: источник на столько глубже в зал
}

-- PvP в Судную ночь (D37, D46, D124): ручные удары (ЛКМ на ПК, кнопка «Удар» на телефоне). HP у всех одно, удар и
-- защита музея снимают его долю (Shared/PvpRules): равные — 5 ударов, сильный — 4, слабый — 7. Частота ударов — как в
-- бою с боссом (Config/Battle.Player.AttackInterval), от силы не зависит. Нокаут — D37.
GameConfig.Pvp = {
	HP = 100, -- наибольшее HP любого бойца: атрибуты PvpHP и PvpMaxHP — проценты
	-- доля HP цели за удар: Share × ((1 + сила бьющего) / (1 + сила цели)) ^ Power, множитель силы — от Min до Max;
	-- хозяин в своём музее — ещё × Home
	Blow = { Share = 0.2, Power = 0.25, Min = 0.75, Max = 1.5, Home = 1.5 },
	Rest = 0.01, -- осталось меньше этой доли HP — ноль, нокаут
	KnockSeconds = 8, -- лежит со звёздами, неуязвим, не двигается и не бьёт (D37, D126)
	ProtectSeconds = 3, -- встал после нокаута — столько его не бьют и не трогает защита музеев (D126)
	ProtectedNoteGap = 3, -- «This player is protected for now» одному бьющему — не чаще раза в столько секунд (D127)
	Range = MuseumSet.Pvp.Range, -- ПРЕДВАРИТЕЛЬНО: кого достаёт удар (стадов, центр — центр)
	FrontDot = -0.2, -- ПРЕДВАРИТЕЛЬНО: цель не за спиной (косинус угла между взглядом и целью)
	SpawnSafeRadius = 24, -- ПРЕДВАРИТЕЛЬНО: Safe Zone у места появления — урона нет (D37; границы не утверждены)
	EffectRadius = 90, -- кому показывать удар и нокаут (стадов)
	SwingTolerance = 0.1, -- запас перезарядки на сети (клиент шлёт не чаще AttackInterval)
}

-- Гость Судной ночи (D126 п. 8, Shared/RaidRules, RaidService) и её деньги (D126 п. 9).
GameConfig.Raid = {
	GuestLead = 60, -- вошёл в Судную ночь или меньше чем за столько секунд до неё — гость: его не грабят и не бьют
	GuestReturn = 600, -- вернулся раньше чем через столько секунд — не гость
	OwnerLeftShare = 0.5, -- хозяин вышел, пока вор нёс добычу: вору — доля цены продажи монстра (TheftService)
	MorningSeconds = 120, -- утром — доход экспонатов за столько секунд (RaidRewardService)
	MorningNoteDelay = 4, -- строка об этих деньгах — на столько секунд позже них: не стирает строки о краже (D127)
	SavedShare = 0.5, -- вора с добычей сбили: хозяину — доля цены его устройств этой ночи (RaidRewardService)
}

-- Загрузка ассетов у клиента при входе (этап C.2, Controllers/AssetLoaderController): сначала материалы мира,
-- интерфейс и всё ближе CriticalRadius от персонажа, потом остальное — пачками по Batch. Неудачные (Failure,
-- TimedOut) повторяются после пауз RetryDelays (с), потом записываются в журнал. CharacterWait — сколько ждать
-- персонажа, чтобы взять «рядом» от него (иначе — от камеры). Добавленное сервером позже — раз в WatchInterval (с).
-- QueueWatch — сколько секунд от старта клиента следить за очередью ContentProvider (для замеров). Игру загрузка не
-- задерживает. Own — свой музей грузить первым, даже если он дальше CriticalRadius; OwnWait — сколько ждать, пока сервер
-- выдаст участок и расставит экспонаты (с).
GameConfig.AssetLoad = {
	CriticalRadius = MuseumSet.See.Load, -- стадов: площадь появления, свой музей и соседи
	Own = MuseumSet.See.LoadOwn,
	OwnWait = 5,
	Batch = 60,
	RetryDelays = { 2, 6, 15 },
	CharacterWait = 10,
	WatchInterval = 1,
	QueueWatch = 90,
	-- облик пойманной особи — до первого показа (World/MonsterWarm): копия размером Size стадов в Ahead стадах перед
	-- камерой, в доле Low половины кадра ниже центра; Wait — сколько секунд ждать копию от сервера
	Warm = { Size = 0.005, Ahead = 3, Low = 0.9, Wait = 3 },
}

-- Экран загрузки при входе (D104 п.8, ReplicatedFirst/LoadingScreen): не дольше MaxSeconds от старта клиента,
-- «Пропустить» — через SkipAfter секунд.
GameConfig.Loading = {
	MaxSeconds = 15,
	SkipAfter = 5,
	TipSeconds = 1.7, -- строка под полосой («Catch monsters!» и дальше, D119) меняется раз в столько секунд
}

-- Обучение новичка (D119 п. 3, Shared/GuideRules, GuideService).
GameConfig.Guide = {
	EarnHold = 5, -- секунд держится «+N coins every second!»
	CardHold = 12, -- секунд: карточка Судной ночи закрывается сама
	CardStep = 1.2, -- секунд между плитками карточки
	TrainStrength = 10, -- сила, с которой шаг качалки пройден
	TrainMax = 45, -- секунд: шаг качалки кончается и без силы
	NoteHold = 4, -- секунд держится последняя строка («You're ready!», напоминание после «Skip»)
	-- Шаг 4: камера один раз показывает монстра (клиент World/MonsterShow, кадр — Shared/MonsterView). Секунды: In — туда,
	-- Hold — показ, Out — обратно, Quick — обратно, если игрок двинулся или нажал «Skip», Wait — столько ждать монстра и
	-- пока игрок остановится (вместе — не дольше EarnHold).
	Show = {
		In = 0.6,
		Hold = 2,
		Out = 0.6,
		Quick = 0.2,
		Wait = 1.5,
		Walk = 2, -- стадов в секунду: быстрее — игрок пошёл, камера возвращается
		Settle = 0.15, -- секунд монстр уже стоит: пришла и его новая табличка
		Yaws = { 25, -25, 45, -45, 65, -65, 90, -90, 0 }, -- градусов вбок от таблички: первая сторона без преград
		Pitch = 12, -- градусов: камера чуть выше середины монстра
		Gap = 0.05, -- доля экрана под панелью: там «+N/сек» над монстром
		Low = 0.1, -- доля экрана у нижнего края и с боков, куда монстр не заходит
		Side = 0.08,
		Fill = 0.9, -- какую долю свободного места занимает
		Near = 1, -- стадов: ближе этого к камере монстр не бывает
		Seen = 0.8, -- преграды ищутся до точек внутри габарита: углы коробки обычно пустые
		Beyond = 1.1, -- луч к камере чуть длиннее: за спиной у неё тоже нет стены
		Hide = 0.5, -- доля пути камеры: дальше свой персонаж спрятан целиком, ближе — виден целиком
	},
}

-- Учебная Судная ночь на шаге 5 обучения (D119 п. 6, Shared/PracticeRules, клиент PracticeController): только на экране
-- новичка. Enabled = false — вместо сцены сразу карточка. Места и рост воришки — MuseumSet.Practice.
GameConfig.Practice = {
	Enabled = true,
	MinToPrep = 60, -- секунд: до настоящей подготовки меньше — сцены нет
	GateWait = 90, -- не пошёл к воротам — сразу карточка
	DoorWait = 8, -- не нажал на щит — дверь закроется сама
	RushTime = 1.8, -- воришка бежит к двери
	HitWait = 8, -- не бьёт — вор убегает сам
	Hits = 2, -- сколько ударов до победы
	WonHold = 3.5, -- держится «You saved your monster!»
	Jump = 25, -- стадов за кадр: игрока перенесли (To Cannon) — сцены больше нет
	Settle = 2, -- первые секунды сцены перенос её не обрывает: после выстрела игрока как раз ставят к его музею
	Thief = "Z2CactusCockatrice", -- вид воришки (обычный)
	DoorFall = 0.45, -- секунд падает дверь
	DoorClear = 0.8, -- прозрачность полотна двери: вора за ней видно
	DoorEdge = 0.25, -- прозрачность её полос, замка и огонька: сама дверь тоже видна
	-- вор ярко обведён и подсвечен (сквозь дверь и на низкой графике): цвет, заливка, свет рядом
	Glow = { Color = Color3.fromHex("FF4B4B"), Edge = Color3.fromHex("FFE14D"), Fill = 0.75, Light = 2, Range = 14 },
	Turn = 0.7, -- секунд камера один раз поворачивается к ворам
	Yaw = 20, -- градусов: взгляд чуть вбок, иначе персонаж закрывает воришку
	LookDown = 0.1, -- наклон взгляда вниз (доля единицы)
	Fall = 0.3, -- секунд воришка падает от последнего удара
	-- толчки в дверь: частота и глубина; Knock — отлетает от удара, Return — как быстро возвращается (доли роста)
	Push = { Rate = 9, Depth = 0.12, Knock = 0.7, Return = 5 },
	StarsAt = 0.9, -- звёзды над упавшим воришкой: доля роста
}

-- Первая настоящая Судная ночь новичка (D119 п. 5, Shared/NewcomerRules, RaidGuideService).
GameConfig.Newcomer = {
	HintSeconds = 40, -- столько секунд он должен видеть подсказку о двери: до этого у него не крадут (не дольше одной ночи)
	Tick = 0.5, -- секунд между проверками
	LineHold = 6, -- секунд держится разовая строка
	NightDelay = 5, -- секунд от начала ночи до подсказки: сначала крупная строка «Raid Night! …»
	MorningDelay = 1, -- секунд после доставки (Time.DeliveryGrace) до итога ночи
	MorningLast = 60, -- позже этого от рассвета итог не нужен
}

-- Робо-музей (D136, Shared/NeighborRules, Services/NeighborService): некого грабить — свободный участок занимает музей
-- робота. Уровень музея и зона монстров — самого слабого из игроков, кто может красть.
GameConfig.Neighbor = {
	Enabled = true,
	CheckSeconds = 5, -- раз в столько секунд — нужен ли робот
	FreePlots = 2, -- входит, если свободных участков не меньше: один остаётся живому игроку
	IdleSeconds = 60, -- столько секунд подряд не нужен — уходит (днём и обычной ночью)
	LevelMin = 2,
	LevelMax = 5,
	Monsters = { "Epic", "Rare", "Rare", "Common" }, -- редкости монстров на местах 1, 2, 3, 4; виды разные
	TrapLevel = 4, -- с этого уровня к двери — ловушка
	-- что и куда ставит на ночь (места — как у подсказок окна «Защита», ловушка — в осях участка)
	Spots = { Door = "Entrance" :: any, Trap = Vector3.new(44, 0, 48) :: any },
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

-- Музей (D48-C, D122): мест на уровнях 1…10 — таблица Progression.Museum.Slots (6 … 20); раскладка мест —
-- Config/MuseumSet. Уровни 2…10 покупаются по одному (D56): цены — Progression.Museum.Prices, правила —
-- Shared/MuseumRules.
GameConfig.Museum = {
	SlotsByLevel = Progression.Museum.Slots,
	MaxSlots = Progression.Museum.Slots[#Progression.Museum.Slots],
	LockedShown = 2, -- сколько следующих закрытых мест видно за открытыми; остальных в мире нет (PartBuilder.SetLevel)
	DisplayDistance = MuseumSet.Reach.Display, -- радиус подсказок у постамента
	ChestSize = Vector3.new(4, 3, 3),
	ChestDistance = MuseumSet.Reach.Chest, -- радиус подсказки «В инвентарь» на сундуке
	PlinthDistance = 7, -- «Display» и «Replace» у тумбы входа: от её края («Смысл игры», ч. 4)
	ReplaceHold = 0.5, -- удержание «Replace» с монстром в руках, с
	RotateStep = 45, -- градусов за одно «Повернуть»
	-- Тумба стала шире (D119, Shared/PedestalSpace): кто внутри (ближе ширина/2 + Pad), встаёт на пол в Ahead от середины
	-- таблички; место проверяется от Floor над полом; Step — ступни настолько ниже верха тумбы — человек не на ней;
	-- ещё раз — через Recheck секунд
	PedestalRoom = { Pad = 1, Ahead = MuseumSet.Reach.PlaqueAhead, Floor = 0.3, Step = 0.5, Recheck = 0.5 },
	-- Хранилище только владельцу (D48-C, Services/VaultService; D101 — под задним корпусом музея Б): проверка объёма,
	-- высота барьера в двери под пандусом, подсказки терминала и центра безопасности (выход — Layout.Plot).
	Vault = {
		Closed = true, -- закрыто для всех, и для хозяина: глухая стенка в двери, подсказок внутри нет («Судная ночь», 5.13)
		CheckSeconds = 0.25,
		BarrierHeight = MuseumLayout.Ramp.Door.Height, -- весь проём двери под пандусом (D112)
		CarrySeconds = 0.1, -- как часто проверять, не пора ли уменьшить ношу владельца у двери (D112 п. 3)
		PromptDistance = 7,
		OpensPerSecond = 2,
		NoticeCooldown = 3,
	},
}

-- Продажа монстров («Смысл игры», ч. 4; цена — Throw.SellSeconds). Confirm — эти редкости продаются после вопроса; Keep —
-- «Sell worse ones» и авто-продажа их не берут. Лавка SELL: Counter — точка подсказки в осях лавки (лицо — в −z),
-- Distance — её радиус: видна с края помоста лавки. Паузы от случайных нажатий (D125), с: AskDelay — «Sell» в окне-вопросе
-- ещё бледная; AfterShow — «Sell», «Drop» и G у ноши после конца показа поимки; AfterList — «Sell» и «Remove» других
-- карточек инвентаря после продажи или «Remove»; AfterSale — лавка пустым рукам не открывает инвентарь после продажи из рук.
GameConfig.Sell = {
	Confirm = { Epic = true, Legendary = true },
	Keep = { Legendary = true },
	AskDelay = 0.5,
	AfterShow = 1,
	AfterList = 0.7,
	AfterSale = 1,
	Counter = Vector3.new(0, 5, -6),
	Distance = 14,
}

-- Модели из Blender (World/MeshBuilder): гантели (D34).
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
	FieldSize = (MuseumSet.Map.Yard :: any).size or Vector2.new(12, 12), -- поле качалки: по X и Z (D36); у музея ×3 — своё
	SignSpace = Vector2.new(12, 12), -- место таблички «Улучшение»: кустам там не стоять (MapLayout.PlotBusy)
	FieldHeight = 8, -- до какой высоты над полем игрок считается «в поле»
	SignDistance = 12, -- радиус подсказки и кнопки «Улучшить» у таблички
	GuestHintCooldown = 5, -- секунд между подсказками «Это гантель игрока X»
	MaxStrength = 9e15, -- потолок силы (числа ≤ 9e15)
	UpgradesPerSecond = 2, -- лимит запросов «Улучшить» от игрока
}

-- Игровое время (D37): одно на всех серверах — фазу считает Shared/GameTime от общего времени.
GameConfig.Time = {
	DayLength = 270, -- секунд дня
	NightLength = 60, -- обычная ночь: лунная, удача × Throw.Luck.Moon (D126 п. 11)
	DoomNightLength = 90, -- Судная ночь (каждая DoomEvery-я)
	PreparationLength = 120, -- подготовка к Судной ночи: последние секунды DoomEvery-го дня (день не удлиняется)
	DoomEvery = 5, -- Судная ночь — раз в столько ночей: круг 1 680 с, 28 минут («Судная ночь», 5.14)
	DeliveryGrace = 10, -- секунд после Судной ночи, чтобы донести уже украденное (D37); новые кражи нельзя
	Epoch = 0, -- Unix-время начала отсчёта кругов (общее для всех серверов)
	TickSeconds = 0.25, -- как часто сервер проверяет смену фазы
	NightCheckSeconds = 0.5, -- как часто ночью сервер выводит игроков из коридора уровней
	SafeSpread = 6, -- разброс точки переноса в Safe Zone вокруг места появления, стадов
	-- Тихая ночь (D126 п. 12, D129, QuietNightService): грабить некого — вместо подготовки день, вместо Судной ночи лунная.
	QuietNight = true, -- false — Судная ночь всегда
	QuietLead = 1.5, -- решается за столько секунд до подготовки: клиенты узнают раньше, чем сменится фаза
	NobodyCheck = 1, -- раз в столько секунд — есть ли сейчас кого грабить (RaidNobody, D137)
}

-- Скорость в Судную ночь (D104 п.11, владелец 2026-12-12): прежняя шкала D24 — 14 при нулевой силе → 20 на потолке
-- (днём — Progression.Speed, вдвое); груз — те же множители Carry.WeightSpeed. Переход — в начале и в конце Судной
-- ночи (CarryService). Баланс ночи — как до D104: робот, число краж, PvP.
GameConfig.NightSpeed = MuseumSet.NightSpeed

GameConfig.Carry = {
	-- Скорость — от силы (D24, Progression.Speed); груз умножает её (D24).
	WeightSpeed = { Light = 1, Heavy = 0.8 },
	-- Вес ноши — по редкости особи; Stolen — краденое, любой редкости («Смысл игры», ч. 4)
	Weight = { Common = "Light", Rare = "Light", Epic = "Heavy", Legendary = "Heavy", Stolen = "Heavy" },
	PickupDistance = MuseumSet.Reach.Pickup, -- радиус подсказки «Поднять»
	DropForward = MuseumSet.Reach.Drop, -- на сколько стадов перед собой кладётся брошенный предмет
	DropAbove = MuseumSet.Reach.DropAbove, -- с какой высоты над игроком ищется пол под ним
	DropDown = MuseumSet.Reach.DropDown,
	DropSolid = MuseumSet.Reach.DropSolid,
	-- Свободное место для нетвёрдого (D117): от DropForward назад шагом Step, не дальше Back за спину, потом со сдвигом
	-- вбок Sides. Низ монстра до Lift не проверяется — тумбы и ступени ему не стена; Gap — зазор до касания. Пол не ниже
	-- игрока на Below; на пандусе — до Rise над наклоном, со сдвигами SlopeSides и SlopeAhead.
	DropFit = {
		Step = 1.5,
		Back = MuseumSet.Size.HandWidth / 2,
		Sides = { 0, 4.5, -4.5, 9, -9 },
		Lift = 4.6,
		Rise = 10.5,
		Below = 12,
		SlopeSides = { 0, 4.5, -4.5 },
		SlopeAhead = { 0, 3, -3, 6, -6 },
		Gap = 0.2,
	},
}

GameConfig.Spawn = {
	-- D10, D125: брошенный монстр, которого никто не поднял, возвращается бросившему; последние секунды мигает.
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
		name = "Junkyard",
		boss = "Junkyard Dog",
		floor = "8C7A60",
		accent = "8D6E63",
		mood = "😊",
		pattern = pattern("gravel", "4A3A2A", 11, 0.65),
	},
	-- Барахолка (D43, D44): пол зоны виден между павильонами, мощение и площадку босса кладёт декор
	-- (World/Models/FleaMarket), узора нет.
	{
		id = "Flea",
		name = "Flea Market",
		boss = "Bargain Brute",
		floor = "565D6D",
		accent = "2CB5A8",
		mood = "🙂",
	},
	-- Подземка (D54, заменила «Склад»): перрон, пути, платформы и площадку босса кладёт декор
	-- (World/Models/SubwayStation), узора нет.
	{
		id = "Subway",
		name = "Subway",
		boss = "King Squeak",
		floor = "8B8478",
		accent = "3D8EE0",
		mood = "😐",
	},
	{
		id = "Desert",
		name = "Desert",
		boss = "Snoozy Sphinx",
		floor = "DBAF5C",
		accent = "E08A1E",
		mood = "😬",
		pattern = pattern("waves", "C98B33", 28, 0.38),
	}, -- пол темнее на 8 %: был пересвет
	{
		id = "Glacier",
		name = "Glacier",
		boss = "Collector Yeti",
		floor = "DDF3FF",
		accent = "4FC3F7",
		mood = "😨",
		pattern = pattern("diamonds", "8FD3F5", 20, 0.45),
	},
	{
		id = "Jungle",
		name = "Jungle",
		boss = "Grumpy Gorilla",
		floor = "2E8B3A",
		accent = "1B7A2B",
		mood = "😠",
		pattern = pattern("tiles", "1E6B2A", 16, 0.45),
	},
	{
		id = "Bank",
		name = "Bank",
		boss = "Armored Guard",
		floor = "ECEFF1",
		accent = "F5A215",
		mood = "😡",
		pattern = pattern("grid", "D9A21E", 10, 0.7),
	},
	{
		id = "Volcano",
		name = "Volcano",
		boss = "Lava Golem",
		floor = "4E342E",
		accent = "FF5722",
		mood = "👹",
		pattern = pattern("waves", "FF6A1E", 22, 0.55),
	},
	{
		id = "Spaceport",
		name = "Spaceport",
		boss = "Alien General",
		floor = "3B3561",
		accent = "6A45F5",
		mood = "😈",
		pattern = pattern("grid", "9B7BFF", 12, 0.75),
	},
	{
		id = "Castle",
		name = "Castle",
		boss = "Dragon King",
		floor = "9E9E9E",
		accent = "C62828",
		mood = "☠️",
		pattern = pattern("tiles", "6E6E6E", 8, 0.4),
	},
}

-- Зоны карты (D86, трасса D76): зона = ступень биома, одной длины (MapLayout.ZoneSize), биомы идут подряд по 4 зоны.
-- Первый выпуск — зоны 1–12, 13–40 — обновлениями (MapZones растёт; пороги и доход — Progression.ZoneStrength и
-- ZoneIncome). Поля зоны — поля её биома и biome (номер биома), stage (ступень 1…4), name и color — своё имя и цвет
-- надписи по пейзажу зоны (D109, D121); у зоны без своего имени — имя биома и ступень.
GameConfig.MapZones = 12
GameConfig.StagesPerBiome = 4
GameConfig.StageNames = { "I", "II", "III", "IV" }
GameConfig.ZoneNames = {
	{ "Green Forest", "5BD75B" },
	{ "Desert", "F2C14E" },
	{ "Sakura", "FF9CCB" },
	{ "Mushroom Night", "A88BFF" },
	{ "Candy Canyon", "FF6FB5" },
	{ "Beach", "4FD6F2" },
	{ "Sunflowers", "FFD42E" },
	{ "Crystal Night", "7FA6FF" },
	{ "Autumn", "FF8F3A" },
	{ "Dark Moss", "8FC24A" },
	{ "Coral Reef", "FF7F6B" },
	{ "Crystal Deep", "3FE0D0" },
}
GameConfig.Zones = (function()
	local out = {}
	for index = 1, GameConfig.MapZones do
		local biome = math.ceil(index / GameConfig.StagesPerBiome)
		local stage = index - (biome - 1) * GameConfig.StagesPerBiome
		local zone = table.clone(GameConfig.Biomes[biome])
		local own = GameConfig.ZoneNames[index]
		zone.biome = biome
		zone.stage = stage
		zone.name = if own then own[1] else zone.name .. " " .. GameConfig.StageNames[stage]
		zone.color = if own then own[2] else zone.accent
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

-- Жизнь босса на крыше (D142 п. 12, Shared/RoofBossLife), секунды; пары — от и до. Пробуждение раз в Every ± Spread, стоит
-- Stand; первое дело — через Look после подъёма (до него осматривается), второе (доля Twice) — через Between после первого.
-- Своя гроза: рык раз в Roar, но не за Quiet до её конца, между делами Pause; спал — вскакивает за Rise до молнии. Rest — после грозы сам не встаёт.
-- Blend — стык состояний: пробуждение, рык, переступание кулаками.
GameConfig.RoofBossLife = {
	Every = 75,
	Spread = 5,
	Stand = { 12, 15 },
	Look = { 3.6, 4.6 },
	Between = { 0.8, 1.4 },
	Twice = 0.6,
	Roar = { 20, 25 },
	Quiet = 4.5,
	Pause = { 2.5, 5 },
	Rise = 1,
	Rest = 25,
	Blend = { Wake = 0.8, Roar = 0.35, Stand = 0.3 },
}

-- Сцена записей монстров D78 (только Studio, DevTools «MonsterStage», Controllers/DevStageController): место — на поле
-- Ahead стадов дальше середины полосы броска, игрок — Aside стадов в стороне; FOV камеры, доля кадра под существо
-- (Fill; «Морда» — FaceFill по голове), оборот «turn» за Turn с, бег — Track стадов, сглаживание камеры Smooth с.
GameConfig.DevStage =
	{ Ahead = 25, Aside = 18, Fov = 40, Fill = 0.62, FaceFill = 0.8, Turn = 8, Track = 24, Smooth = 0.12 }

-- Пробные монстры D107 (только Studio, DevTools «Monster», Controllers/DevMonsterController): дорожка — прямые Line и
-- развороты радиуса Radius, скорость Speed (ст/с), шаг Stride (стадов на цикл ног); Gait — размах проверочной походки в
-- градусах (пределы суставов D78 не превышает); Bob — стадов; копии — по Row в ряд, зазор Gap.
GameConfig.DevMonster = {
	Tag = "DevMonster",
	Line = 10,
	Radius = 4,
	Speed = 4,
	Stride = 3,
	Row = 5,
	Gap = 2,
	MaxCopies = 20,
	Near = { Row = 6, Step = 9, Ahead = 14, Depth = 12, Height = 5 }, -- расстояния — для роста Height
	Gait = {
		Hip = 18,
		Knee = 26,
		CrabSwing = 14,
		CrabLift = 12,
		CrabKnee = 16,
		Arm = 5,
		Claw = 8,
		ClawIn = 0.25,
		ClawRate = 1.6,
		Body = 2.5,
		Bob = 0.06,
		Head = 12,
		HeadRate = 0.9,
		Tail = 12,
		Lamp = 12,
		LampRate = 2.2,
		Wing = 14,
		WingRate = 2.5,
		Sway = 2.5,
		Jaw = 8,
		JawRate = 1.4,
	},
}

-- Тестовый режим владельца (решение владельца 2026-11-16: Король-дракон в опубликованной игре, обычный клиент Roblox).
-- Только подтверждённое DEV-место (вселенная UniverseId, место PlaceId) и только отдельный резервный сервер, куда
-- владельца переносит кнопка «Тест» в HUD (видна только владельцу; на телефоне — внутри «…», а во время обучения её
-- там нет, пока не нажат Skip) или команда чата /test. Там играет только
-- владелец, все профили — в памяти (ни PlayerData, ни Transfers не пишутся), закрытые боссы — на тестовых
-- площадках, действия — той же кнопкой («К дракону», «Бой», «Победа», «День», «Ночь», «Выход») или чатом; только
-- кнопкой — «Fill museums», «Raid», «Tutorial» (приёмка музея ×3, владелец 2026-12-24). Обычные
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
	NextBoss = 1, -- «Boss»: биом босса, которого встретит следующий подходящий бросок (Junkyard Dog, D139)
	RaidLead = 5, -- «Raid»: столько секунд остаётся до подготовки к Судной ночи
	TutorialDay = 90, -- «Tutorial»: дня осталось меньше стольких секунд — наступает новый день
}

-- D31: качалка — одно поле с огромной гантелью; уровни и сила гантели — Progression.Dumbbell (шаг 4).

-- Презентация экспоната после размещения (UI_KIT.md). 0 — только уведомление.
GameConfig.Presentation = {
	Duration = { Common = 0, Rare = 0, Epic = 1.5, Legendary = 3, Secret = 4 }, -- секунды
	ViewerRadius = MuseumSet.Presentation.ViewerRadius, -- другие игроки в этом радиусе видят прожектор и название
	LightHeight = MuseumSet.Presentation.LightHeight, -- прожектор над верхом витрины, стадов
	LightRange = MuseumSet.Presentation.LightRange,
	LightAngle = 40,
	LightBrightness = MuseumSet.Presentation.LightBrightness,
	LiftHeight = MuseumSet.Presentation.LiftHeight, -- подъём экспоната у владельца, стадов
	SpinTurns = 1, -- оборотов за презентацию
	TitleHeight = MuseumSet.Presentation.TitleHeight, -- название над верхом экспоната, стадов
	TitleSize = UDim2.fromOffset(320, 110),
	TitleMaxDistance = MuseumSet.Presentation.TitleMaxDistance,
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
		-- выстрел пушки (Launch) — пусто: выстрел беззвучный (владелец 2026-12-12: пробы не понравились, звук подберёт
		-- сам; прежний свист 9125807267 снят); полёт (Flight, петля) — ProSoundEffects из библиотеки Roblox, выбор
		-- владельца по пробе (2026-12-01): Magic Wind Airy Whooshy Wind 2. Шага шкалы нет (владелец 2026-12-01: в образце на шкале только музыка);
		-- «Идеально!» — PerfectChime
		Flight = "rbxassetid://9116431856",
		Launch = "", -- звук выстрела пушки выбирает владелец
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
		ShowBossDog = "rbxassetid://128118533181433", -- бой с Junkyard Dog (D139, конец — D140), трек владельца, 53.777 с
	},
	TrackVolume = 0.8,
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
	-- stop? = "<метка>" — обрыв на ней }. Сохранены выбранные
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
	SceneFade = { Switch = 0.25, End = 1.5 },
	-- Гантель (docs/LOGIC_PLAN.md ч. 7). Подход («+N», рука вверху) — случайный звук набора; Set — набор в игре,
	-- букву выбирает владелец. Звуки ProSoundEffects из библиотеки Roblox. LevelUp — новый уровень гантели.
	Training = {
		Set = "Iron",
		Sets = {
			-- А: чугунная гиря стучит о дерево
			Iron = {
				"rbxassetid://9126266458",
				"rbxassetid://9126266882",
				"rbxassetid://9126265362",
				"rbxassetid://9126266369",
			},
			-- Б: мягкие удары по деревянным коробочкам
			SoftWood = {
				"rbxassetid://9120917438",
				"rbxassetid://9120917609",
				"rbxassetid://9120917604",
				"rbxassetid://9120917605",
			},
			-- В: те же коробочки, глухие удары мягкой палочкой
			Mallet = { "rbxassetid://9119976006", "rbxassetid://9119976691", "rbxassetid://9119976843" },
		} :: { [string]: { string } },
		LevelUp = "rbxassetid://77164079651537",
	},
	TrainingVolume = { Rep = 0.25, LevelUp = 0.35 }, -- Rep — полная громкость подхода, громче нельзя
	-- Правила подхода (Shared/TrainSound): Pitch — разброс тона набора, доля; первые FullReps подходов — полная
	-- громкость, к QuietReps — QuietShare от неё; ResetAfter — с вне поля, после которых громкость снова полная
	TrainingRules = {
		Pitch = { Iron = 0.04, SoftWood = 0.01, Mallet = 0.01 },
		FullReps = 8,
		QuietReps = 30,
		QuietShare = 1 / 3,
		ResetAfter = 5,
	},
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
	-- Гроза на весь сервер (D140): музыка с громом и дождём внутри, 120 с, не петля (docs/AUDIO.md). Volume — общая громкость,
	-- заметно громче лобби; Duck — во сколько раз тише под своим показом поимки.
	Storm = { Id = "rbxassetid://83475843345946", Volume = 0.65, Duck = 0.3 },
	MusicFade = { Fade = 0.25, Back = 0.5 },
}

-- Светящиеся части существ (роль glow — стёкла фонарей сороконожки, владелец 2026-11-29): мягкий свет вокруг.
GameConfig.CreatureGlow = { Brightness = 1.5, Range = 7 }

-- «Живые монстры» (D114, Shared/CreatureLife): моргание раз в 2–6 с, живинки раз в 4–10 с — у всех монстров в музеях, на
-- крышах и тумбах, кто в кадре (Shared/InView, владелец 2026-12-24); дальность не ограничена, мелкие на экране — реже.
GameConfig.MonsterLife = {
	Margin = 0.25, -- запас кадра с каждой стороны, доля его ширины и высоты
	NearSizes = 2, -- монстр ближе стольких своих наибольших размеров — живой и вне кадра
	-- обновлений в секунду по доле высоты экрана (наибольший размер монстра); последняя строка — для всех остальных
	Rates = {
		{ Share = 0.2, PerSecond = 60 },
		{ Share = 0.05, PerSecond = 30 },
		{ Share = 0, PerSecond = 20 },
	},
	Slowest = 15, -- реже не обновлять и на слабом устройстве: иначе глаза закрываются не до конца
	Fade = 0.15, -- с: включение и выключение (жест, руки, дальность)
	BlinkEvery = 4, -- с: отрезок, в котором одно моргание; между соседними — от Every − Spread до Every + Spread
	BlinkSpread = 2,
	BlinkTime = 0.15, -- с: закрыть и открыть
	BlinkSide = 0.4, -- доля BlinkTime на закрытие (и столько же на открытие), остальное закрыт
	DoubleBlink = 0.2, -- доля двойных морганий
	DoubleGap = 0.28, -- с: второе моргание после начала первого
	MoveEvery = 7, -- с: то же для живинок
	MoveSpread = 3,
	MoveBlinkFade = 0.08, -- с: за сколько гаснет моргание, когда веки ведёт сама живинка (прищур)
	LidShown = 0.05, -- веко закрыто меньше чем на эту долю — не рисуется
	EyeGlow = { Z9CandleWaxBeast = "Head" } :: { [string]: string }, -- глаза-огоньки: век нет, гаснет свечение этой части
}

-- Прогулка по загону (D123 п. 2, Shared/PenWalk; размеры загона — MuseumSet.Layout.Pen): прошёл Path стадов, постоял Rest
-- секунд. Скорость — клип шага × масштаб × Pace; Turn — градусов в секунду по редкости (D125 п. 3в: крупный Редкий — вдвое
-- медленнее); пока цель в стороне больше чем на Aim градусов, поворачивается на месте; Blend — разгон и торможение.
GameConfig.MonsterWalk = {
	Path = { 3, 10 },
	Rest = { 3, 7 },
	Look = { 25, 70 }, -- градусов: осматриваясь на остановке, повернулся на столько
	Pace = 1.3,
	Turn = { Common = 150, Rare = 75 } :: { [string]: number },
	Aim = 35,
	Face = 15, -- градусов: стоит и меньше этого за игроком не доворачивает
	Blend = 0.25,
	Wait = 8, -- с после постановки — в центре
	Meet = 3, -- свой игрок ближе половины длины монстра + Meet — остановился и смотрит на него
	Leave = 1, -- с: игрок отошёл — идёт дальше
	Far = 150, -- стадов от камеры: дальше — стоит и дышит
	Check = 0.25, -- с: как часто сверять фазу дня
	-- Постановка: падение с Height за Seconds с одним отскоком; Land — доля Seconds до касания, Bounce — доля высоты
	Drop = { Height = 3, Seconds = 0.35, Land = 0.4, Bounce = 0.12 },
}

-- Мягкий свет у монстра в тёмной зоне (D110 п. 4; World/MonsterLight): Zones — тёмные зоны трассы; место источника — от
-- середины монстра на Ahead его наибольшего размера к камере и на Above вверх, дальность — Range размеров. В руках —
-- не больше Max источников сразу, ближе Distance стадов от камеры, список ловцов — раз в Every с.
GameConfig.MonsterLight = {
	-- число у зоны — доля яркости прожектора сцены поимки (Scene): в зоне 8 полный свет выжигает белое (кит, снег бизона), 0.4 —
	-- вариант «Б» владельца (2026-12-23); в зоне 10 тёмно-серая горгулья просит вдвое больше
	Zones = { [4] = 1, [8] = 0.4, [10] = 2, [12] = 1 } :: { [number]: number },
	-- яркость света в руках (Carry) по зонам, где нужна своя; в остальных тёмных — Carry.Brightness
	CarryZones = { [8] = 1 } :: { [number]: number },
	-- босс второго акта (D142 п. 16): вид модели (Config/BossLooks) — доля яркости прожектора сцены, в любой зоне. Тон акта
	-- темнее обычного (CaptureVfx.Grade.Boss): тёмная кожа нового Барахольщика, латы нового Крысиного короля (п. 18), лапы и шея нового Сфинкса (п. 17) уходят в
	-- чёрное; тело Сфинкса светлое — при 3 выгорает, ему хватает 1.3; у
	-- нового Дракона — 1.8 (при 1.3 в зонах 10 и 12 темнеют руки, при 2.2 выгорает вспышка); у остальных боссов света нет
	Bosses = { [102] = 3, [103] = 2, [104] = 1.3, [110] = 1.8 } :: { [number]: number },
	-- белый босс (п. 18, Йети): в светлой зоне свет выжигает мех на срыве (при 0.4 — 1.3 % точек, без света — 0), в тёмной без света он
	-- чёрный. Поэтому свет — только в зонах, где Zones не меньше 1 (в зоне 8 морда выгорает и при 0.3), доля умножается на число зоны
	DarkBosses = { [105] = 0.7 } :: { [number]: number },
	-- холодный белый: тёплый красит белую шерсть в персик; сцена поимки — сильнее и холоднее (её кадр окрашен ступенью).
	-- Ahead, Above, Aim, Range — в наибольших размерах монстра; Angle — прожектор (World/MonsterLight)
	Carry = { Color = Color3.fromHex("DCE8FF"), Brightness = 0.6, Ahead = 1.1, Above = 1.1, Range = 3 },
	Scene = {
		Color = Color3.fromHex("C4DAFF"),
		Brightness = 1,
		Ahead = 1.5,
		Above = -0.1,
		Aim = 0,
		Angle = 75,
		Range = 3,
	},
	Max = 4,
	Distance = 120,
	Every = 0.25,
}

-- Доли видов в зоне (D110 п. 2, D113 п. 5; считает ThrowRules.Pool): свой вид зоны — в OwnTimes раз чаще чужого, все
-- свои вместе — не больше OwnMax. Чужие — виды прошлых зон той же четвёрки и гости зоны (Guests, D132) — виды других
-- зон, пока своих мало (зоны 5–12); доход и сцена у гостя — зоны, где он пойман.
GameConfig.OwnMonsters = {
	OwnTimes = 3,
	OwnMax = 0.5,
	Guests = {
		[5] = { "Z3BlossomKirin", "Z1BloomtailPeafowl", "Z1Glowpuff", "Z3PagodaCeratops" },
		[6] = { "Z3BonsaiCrab", "Z2CactusCockatrice", "Z2SolarScarab", "Z1BloomtailPeafowl" },
		[7] = { "Z1DaisywingDragonfly", "Z1CanopyJackalope", "Z1IslebackSaur", "Z2CactusHippo" },
		[8] = { "Z4SporeWolf", "Z4MushroomToad", "Z1GlowringAmphisbaena", "Z2SolarScarab" },
		[9] = { "Z2CactusCockatrice", "Z3PagodaCeratops", "Z1CanopyJackalope", "Z3BlossomKirin", "Z5PeppermintBoar" },
		[10] = { "Z4MushroomToad", "Z4SporeWolf", "Z1GlowringAmphisbaena", "Z3BonsaiCrab", "Z8CloudWhale" },
		[11] = { "Z1IslebackSaur", "Z2CactusHippo", "Z7CloudStag", "Z4MushroomToad" },
		[12] = { "Z1Glowpuff", "Z2SolarScarab", "Z4StumpChomper", "Z1DaisywingDragonfly" },
	} :: { [number]: { string } },
}

-- Рост новых монстров зон по редкости особи, стадов (D111: ×1 / ×3 / ×7 / ×15), по всей высоте модели; числа — в наборе
-- музея (Config/MuseumSet, D117 п. 1). HandMax — предел роста в руках, по редкости: выше закрывает обзор и упирается в
-- проёмы (D110). HandWidth и MaxWidth — предел по x и z в руках и на постаменте двора: шире — уменьшается целиком
-- (D100); на крыше — своё место RoofWidth × RoofDepth (D112 п. 5). Stern —
-- редкости с суровым лицом (D108), RoofOnly — стоят только на крыше, на постамент двора не ставятся (D110). VaultHeight,
-- VaultWidth — предел ноши в проходе под пандусом и в хранилище (D112 п. 3), ChangeSeconds — за сколько ноша меняет там
-- размер. Считает Shared/MonsterSize; прежних монстров (без stage в Config/Items) касается только предел хранилища.
GameConfig.MonsterSize = {
	Height = MuseumSet.Size.Height,
	HandMax = MuseumSet.Size.HandMax,
	HandWidth = MuseumSet.Size.HandWidth,
	MaxWidth = MuseumSet.Size.MaxWidth,
	RoofWidth = MuseumLayout.Roof.Width,
	RoofDepth = MuseumLayout.Roof.Depth,
	Stern = { Epic = true, Legendary = true } :: { [string]: boolean },
	RoofOnly = { Legendary = true } :: { [string]: boolean },
	VaultHeight = 3.5,
	VaultWidth = 4,
	ChangeSeconds = 0.25,
}

-- Запас к дистанции на сервере: позиция игрока на сервере слегка отстаёт от клиента — на путь за NetLag секунд на
-- наибольшей скорости (D104: скорость ×2 → было 4 при 20 ст/с, стало 8 при 40). Задаётся ниже, после Progression.
GameConfig.NetLag = 0.2
GameConfig.DistanceTolerance = 4

-- Подсказка с удержанием («Украсть», «Взломать»): Roblox на сервере шлёт конец удержания раньше Triggered, поэтому
-- отпускание считается отменой, только если за ReleaseGrace секунд не пришёл Triggered (Util/Prompts.BindHold).
-- Нажал на бегу — сервер ещё видит игрока до 6 стадов позади: столько секунд (BeginGrace) ждёт, пока увидит его на
-- месте, потом отказ. Меньше запаса удержания (Theft.HoldTolerance, Defense.BreakTolerance), иначе «Too fast».
GameConfig.HoldRelease = {
	ReleaseGrace = 0.3,
	BeginGrace = 0.5,
}

-- Не чаще N запросов в секунду на игрока.
GameConfig.RateLimits = {
	Pickup = 4,
	Display = 4,
	Drop = 4,
	Storage = 4,
	Move = 4,
	Rotate = 6,
	Guide = 2, -- «Пропустить» и закрытая карточка обучения (D104, D119)
	Steal = 4,
	PvpAttack = 4, -- запросов удара в секунду (сама частота ударов — Battle.Player.AttackInterval)
	Shop = 4, -- покупки Ловибумов (D55)
	Catch = 4, -- запросы мини-игры поимки (сами броски — не чаще Catch.Game.ThrowGap)
	MuseumUpgrade = 2, -- запросы «Улучшить музей» (D56)
	Throw = 6, -- действия броска вдаль (D75): шкала, нажатие, продажа
	Settings = 4, -- переключатели окна «Настройки» (D80)
}

-- Поимка «Ловибум», магазин, живые существа, обучение (D55) — Config/Catch. Цены (D121, D122): Бум бесплатный, Турбо и
-- Мега — по зоне, до которой достаёт сила.
GameConfig.Catch = require(script.Parent.Catch)

-- «Бросок вдаль» (D75, основной цикл) — Config/Throw.
GameConfig.Throw = require(script.Parent.Throw)

-- Долгая прогрессия (D29–D31): боссы, гантель, музей, сила музея, доход, редкость, каталог, скорость.
-- Отдельный файл: его читает и модель темпа scripts/lune/sim_pace.luau.
GameConfig.Progression = Progression
GameConfig.DistanceTolerance = GameConfig.Progression.Speed.max * GameConfig.NetLag -- D104: 40 × 0.2 = 8

return GameConfig
