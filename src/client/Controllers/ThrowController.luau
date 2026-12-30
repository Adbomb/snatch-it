-- Бросок вдаль у бросающего (D75; D101 шаг 9 — игрок из пушки): игрок садится в свою пушку (E «В пушку», сервер
-- кладёт его в ствол) → камера за пушкой, интерфейс скрыт, шкала заряда (бегунок ведётся по времени сервера; ствол,
-- стрелка манометра и фитиль — World/CannonShot у всех; у бегунка — дальность без ветра, D125) → нажатие в любом месте
-- экрана → «Идеально!» → выстрел → игрок летит сам руками вперёд с Ловибумом в ладонях (World/FlightPose; корень ведёт
-- сервер по Shared/FlightPath, здесь — тот же план каждый кадр; камера-погоня, сверху бегут метры и ветер, под ними —
-- название зоны, над которой летим) → удар: строка итога «Power 430 + Shot 45 − Wind 25 = 450 m» (раньше итог не
-- виден), игрок — на ногах, Ловибум у него в руках → сцена поимки. Полёт и показ не пропускаются (D128). Прыжок на
-- заряде — выход рядом с пушкой без потерь.
-- Прежний показ: удар → затемнение → низкая дальняя камера медленно наезжает на Ловибум, сверху «1 из N», слева
-- выходит монстр, имя открывается по буквам → «Удача!», вспышка, лучи, столб света, карточка (редкость этажа, имя,
-- доход, «Новинка!») → монстра втягивает в Ловибум (решение владельца: монстр попадает в Ловибум), тот
-- захлопывается → белая вспышка, игрок снова у края с капсулой в руках. Втягивание — по редкости (решение
-- владельца 2026-11-28): обычное — луч, отрыв, сплющивание-вытягивание, спираль, хлопок; редкое — существо
-- сопротивляется, Ловибум качается 3 раза и щёлкает; босс — 3 попытки вырваться, «ПОЙМАН!». Исход решён сервером.
-- Результат решает сервер (ThrowAction → ThrowState / ThrowResult); здесь только показ. Всё движение считается каждый
-- кадр по времени (кривые и пружины), склеек, кроме затемнений, нет. Каким видом Ловибума зарядить, выбирает игрок на
-- панели у пушки (UI/ThrowPanel: сила в метрах, рекорд и три вида). Открытое окно меню шкала закрывает сразу
-- (StudMotion.CloseNow, D127): иначе размытие и угол камеры окна остались бы на всю сцену.
-- Звук — схема владельца по видео-образцу (2026-11-29, GameConfig.Sounds.CaptureShow): на шкале и в полёте — трек
-- броска; удар — звон и обрыв музыки; подлёт — ветер и тиканье; имя по буквам — нарастание с резким обрывом; пауза —
-- удар раскрытия; фанфара — только Золотой+ и босс; лобби возвращается в конце показа (MusicController).
-- «Sounds» выключены — лобби играет сразу с удара и не приглушается (D125 п. 4).
-- Экран сцены (тон, края, вспышки, тряска, замедление и остановка кадра) — World/CaptureGrade (D79 шаг 4).
-- Камера вида сбоку и кадров раскрытия проверяет линию взгляда до монстра и Ловибума — World/CaptureSight (D80 п. 3);
-- карточка босса держится, пока звучит его джингл, — World/CaptureCues.Holding (D80 п. 2).
-- Тексты со вставками — Loc (D105). Зависит от Loc, ThrowHud, ThrowPanel, Shared/FlightPath, FlightPose, LovibumModel, CaptureFx, CaptureVfx, CaptureGrade, CaptureSight,
-- Util/Spring, Shared/ThrowRules, GameTime, NumberFormat, TextCase, StudUI/StudMotion, Config (GameConfig, Items,
-- Rarities, BossModels, UITokens), Remotes.

local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local Items = require(Config:WaitForChild("Items"))
local Rarities = require(Config:WaitForChild("Rarities"))
local BossModels = require(Config:WaitForChild("BossModels"))
local UITokens = require(Config:WaitForChild("UITokens"))
local Loc = require(Shared:WaitForChild("Loc"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local TextCase = require(Shared:WaitForChild("TextCase"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))

local Client = script.Parent.Parent
local LovibumModel = require(Client:WaitForChild("World"):WaitForChild("LovibumModel"))
local CaptureFx = require(Client:WaitForChild("World"):WaitForChild("CaptureFx"))
local CaptureVfx = require(Client:WaitForChild("World"):WaitForChild("CaptureVfx"))
local CaptureEpic = require(Client:WaitForChild("World"):WaitForChild("CaptureEpic"))
local FlightPose = require(Client:WaitForChild("World"):WaitForChild("FlightPose"))
local VfxConfig = require(Config:WaitForChild("CaptureVfx"))
local FlightPath = require(Shared:WaitForChild("FlightPath"))
local CannonShow = GameConfig.Throw.Cannon.Show
-- Сцена поимки D79 — одной таблицей (предел Luau — 200 имён верхнего уровня): зависимости, вид глазами и его шаги.
local D79 = {
	CaptureScene = require(Shared:WaitForChild("CaptureScene")),
	CreatureAnim = require(Shared:WaitForChild("CreatureAnim")),
	CreatureRigs = require(Config:WaitForChild("CreatureRigs")) :: any,
	CapturePov = require(Client:WaitForChild("World"):WaitForChild("CapturePov")),
	Gesture = require(Client:WaitForChild("World"):WaitForChild("CaptureGesture")),
	MonsterSize = require(Shared:WaitForChild("MonsterSize")),
	-- мягкий свет у монстра, если зона броска тёмная (D110 п. 4)
	MonsterLight = require(Client:WaitForChild("World"):WaitForChild("MonsterLight")),
	light = nil :: any,
	BossBreath = require(Client:WaitForChild("World"):WaitForChild("BossBreath")), -- пар из пасти босса (Йети, D142 п. 18)
	-- облик пойманной особи грузится, пока летит Ловибум: в первый показ монстр не серый
	MonsterWarm = require(Client:WaitForChild("World"):WaitForChild("MonsterWarm")),
	-- экран сцены по ступени: тон, края, лучи, вспышки с бюджетом, тряска, замедление и остановка кадра (шаг 4)
	Grade = require(Client:WaitForChild("World"):WaitForChild("CaptureGrade")),
	-- звук по меткам сцены (Sounds.Scene) вместо дорожек v5 первого акта (шаг 6)
	Cues = require(Client:WaitForChild("World"):WaitForChild("CaptureCues")),
	-- линия взгляда камеры (D80 п. 3): стена или дерево закрывает кадр — другая сторона, выше, ближе
	Sight = require(Client:WaitForChild("World"):WaitForChild("CaptureSight")),
	-- новая сцена босса «Гроза босса» (D138): включена — Config/Throw, Show.BossScene (пока только Studio, пёс)
	BossScene = require(Client:WaitForChild("World"):WaitForChild("BossScene")),
	-- бой с Junkyard Dog (D139): играть ли его, решает сервер (ThrowResult.bossFight)
	BossFight = require(Client:WaitForChild("World"):WaitForChild("BossFight")),
	Storm = require(script.Parent:WaitForChild("StormController")), -- гроза на весь сервер, пока идёт бой (D140)
	sight = nil :: any, -- поправка кадров раскрытия после добегания (сторона, подъём, предел вылета), выбрана один раз
	arriveSign = 1, -- сторона вида сбоку: 1 — к бросающему (+Z), −1 — другая (D80)
	duckTween = nil :: Tween?, -- музыка тише на такт перед раскрытием
	SoundBus = require(Client:WaitForChild("Util"):WaitForChild("SoundBus")), -- группа всех звуков: «Показ» — внутри
	Notify = require(script.Parent:WaitForChild("NotifyController")),
	Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion")), -- окна меню: на шкале закрыты
	view = nil :: any, -- бег глазами монстра: пока он идёт, тело монстра скрыто, экран чистый
	Eyes = nil :: any,
	edge = nil :: Instance?, -- полоса броска (D102: панель у пушки — рядом с полосой)
	near = false, -- игрок рядом с полосой (проверка — не каждый кадр: nearAt)
	nearAt = 0,
	thumbstick = nil :: GuiObject?, -- рамка джойстика телефона, спрятанная на шкале (hideInterface её возвращает)
}
local Spring = require(Client:WaitForChild("Util"):WaitForChild("Spring"))
local ThrowHud = require(Client:WaitForChild("UI"):WaitForChild("ThrowHud"))
local ThrowPanel = require(Client:WaitForChild("UI"):WaitForChild("ThrowPanel"))
local ZoneController = require(script.Parent:WaitForChild("ZoneController"))
local MusicController = require(script.Parent:WaitForChild("MusicController"))

local Throw = GameConfig.Throw
local Show = Throw.Show
local Capture = Show.Capture
local BossAct = Show.BossAct
local Epic = Show.Epic
local player = Players.LocalPlayer

local ThrowController = {}

-- Числа камеры и сцен (стады, градусы). Вид интерфейса — UITokens.Throw, времена — Throw.Show.
local C = {
	HideAimAt = 0.77, -- шкала гаснет и без ответа сервера о выстреле (с от нажатия)
	ChaseFov = 80,
	EdgeGap = 1.5, -- камера погони над полосой броска (z > края − EdgeGap) — не ниже её верха + EdgeClear
	EdgeClear = 1.6,
	SideEye = Vector3.new(0.5, 3.4, 9), -- после удара: камера оседает за Ловибумом
	SideLook = Vector3.new(0, 0.6, -2),
	-- раскрытие (владелец 2026-11-28): камера всегда смотрит вперёд по трассе (−Z) — фон — стены зоны приземления;
	-- камера остаётся с той же стороны, что в полёте, — склеек и затемнений нет; слева на экране — −X
	NearEye = Vector3.new(-1.2, 0.8, 7.5),
	NearLook = Vector3.new(-1.0, 1.9, 0), -- выше: голова существа ниже «1 из N» (владелец 2026-11-29)
	MidEye = Vector3.new(-2.6, 1.7, 14),
	MidLook = Vector3.new(-2.4, 2.7, 0),
	RevealFov = 55,
	CardEye = Vector3.new(1.2, 2.7, 15), -- полное шоу, карточка: существо крупно — чуть больше трети высоты экрана
	CardLook = Vector3.new(0.8, 2.6, 0), -- от места существа
	CardFov = 50,
	ShortEye = Vector3.new(2, 2.6, 10.5), -- обычный результат: со стороны полёта, Ловибум и существо в кадре
	ShortLook = Vector3.new(2, 1.8, 0), -- от Ловибума
	ShortFov = 58,
	MonsterFrom = Vector3.new(-10, 0, -7), -- откуда выходит монстр (от Ловибума): слева, из глубины кадра
	MonsterSide = -1, -- где встаёт монстр полного шоу: слева от Ловибума (−X)
	CaptureEye = Vector3.new(1.2, 2.9, 13.5), -- втягивание (полное шоу): от середины между Ловибумом и существом
	CaptureLook = Vector3.new(0, 2.4, 0),
	CaptureFov = 52,
	Hidden = Vector3.new(0, -300, 0), -- где монстр ждёт выхода (не виден)
	MonsterGap = 2.6, -- от края существа до центра Ловибума (плита этажа шире существа)
	Hops = 6,
	Bank = 2, -- крен камеры в полёте, градусов
	Home = require(Config:WaitForChild("MuseumSet")).Home, -- Eye, Look — после показа: за спиной игрока (в осях «лицом к музею»)
	Museum = require(Config:WaitForChild("MuseumSet")).Layout, -- размеры музея: крыша и место босса
}

local armed = true -- шкала появится при выходе на полосу (после отказа или показа — только с нового захода)
local retries = 0 -- повторные просьбы шкалы за один заход на полосу
local state = "Idle" -- Idle | Starting | Aim | Pressed | Show
local stateAt = 0
local clock = 0
local session: any = nil -- ThrowState от сервера
local result: any = nil -- ThrowResult

local controls: any = nil
local hidden: { [LayerCollector]: boolean } = {}
local cameraWas: { fov: number }? = nil
local eye = Spring.new(Vector3.zero, 14)
local look = Spring.new(Vector3.zero, 16)
local fov = Spring.new(70, 10)
local shake = Spring.new(Vector3.zero, 22)
local roll = 0
local kickVec = Vector3.zero -- отскок камеры (раскрытие): смещение глаза, гаснет само
local fovPunch = 0 -- толчок камеры (позы сопротивления): градусы FOV, гаснет сам

local pose: any = nil
local origin = Vector3.zero -- корень персонажа в стволе (на шкале)
local ball: Model? = nil -- Ловибум показа
local ballKind = "Boom"
local monster: Model? = nil
local monsterInfo: any = nil
local monsterBoss = false -- в сцене босс (копия из BossPreviews), а не существо
local plate: Model? = nil -- плиты этажа нет (D101 шаг 4): всегда nil, проверки ниже — для прежнего показа
local plateRadius = 2 -- круг под существом (борозды, жест): по ширине существа
local PLATE_HEIGHT = 0 -- существо стоит на земле
local fxFolder: Folder? = nil
local fx: { (number) -> boolean } = {} -- эффекты: шаг(dt) → false, когда закончился
-- Сцены показа: имя → шаг(dt, сцена). Функции сцен — сразу поля таблицы (в файле почти 200 имён верхнего уровня —
-- предел Luau; так их на 11 меньше).
local STEPS: { [string]: (number, any) -> () } = {}
local scene: any = nil -- текущая сцена показа: { name, t, ... }
local lastZone = 0 -- зона, над которой летим (0 — ещё ни над какой)
local walkWas: number? = nil -- скорость персонажа до шкалы (на шкале он стоит)

-- Звук сцены поимки: ID — GameConfig.Sounds.Capture (пусто — тишина). Микс (владелец 2026-11-29, «звук с помехами»):
-- все звуки показа — в SoundGroup «Показ», акценты (удар раскрытия, фанфары, «ПОЙМАН!») — в «Показ: акценты»; у обеих
-- компрессор (Sounds.ShowMix); пока звучит акцент, «Показ» тише на DuckSfx, музыка — на DuckMusic. Каждый звук — свой
-- экземпляр, запускается один раз; петли не перезапускаются; скорость воспроизведения не меняется.
local MIX = GameConfig.Sounds.ShowMix
local ACCENTS = {
	RevealHit = true,
	FanfareGold = true,
	FanfareMythic = true,
	FanfareDiamond = true,
	FanfareBoss = true,
	Caught = true,
	StingReveal = true,
	StingGold = true,
	StingMythic = true,
	StingDiamond = true,
	StingBoss = true,
	StingCaught = true,
}
local groups: { [string]: SoundGroup } = {}
local duckToken = 0

local function showGroup(name: string): SoundGroup
	local g = groups[name]
	if not g then
		g = Instance.new("SoundGroup")
		g.Name = name
		g.Volume = 1
		local comp = Instance.new("CompressorSoundEffect")
		comp.Threshold = MIX.Threshold
		comp.Ratio = MIX.Ratio
		comp.Attack = MIX.Attack
		comp.Release = MIX.Release
		comp.Parent = g
		g.Parent = D79.SoundBus.Group() -- выключатель «Sounds»: громкость вложенных групп умножается на общую
		groups[name] = g
	end
	return g
end

local function soundId(key: string): string?
	local id = (GameConfig.Sounds.Capture :: any)[key]
	return if type(id) == "string" and id ~= "" then id else nil
end

local function makeSound(key: string, id: string): Sound
	local s = Instance.new("Sound")
	s.Name = key
	s.SoundId = id
	s.Volume = (GameConfig.Sounds.CaptureVolume :: any)[key] or GameConfig.Sounds.CaptureVolume.Default
	s.SoundGroup = showGroup(if ACCENTS[key] then "Показ: акценты" else "Показ")
	s.Parent = SoundService
	return s
end

-- «Идеально!» (владелец 2026-12-01: мягче): три ноты шкатулки вверх, мягкая атака, верха срезаны (Sounds.PerfectChime).
local CHIME = GameConfig.Sounds.PerfectChime
local function perfectChime()
	for i, speed in CHIME.Speeds do
		task.delay((i - 1) * CHIME.Gap, function()
			local s = Instance.new("Sound")
			s.SoundId = CHIME.Id
			s.PlaybackSpeed = speed
			s.Volume = 0
			s.SoundGroup = showGroup("Показ")
			local eq = Instance.new("EqualizerSoundEffect")
			eq.HighGain = CHIME.HighGain
			eq.MidGain = 0
			eq.LowGain = 0
			eq.Parent = s
			s.Parent = SoundService
			s:Play()
			TweenService:Create(s, TweenInfo.new(CHIME.Attack), { Volume = CHIME.Volume }):Play()
			Debris:AddItem(s, CHIME.Length)
		end)
	end
end

-- Акцент: «Показ» тише на DuckSfx, музыка — на DuckMusic, на время DuckHold.
local function duck()
	duckToken += 1
	local token = duckToken
	local g = showGroup("Показ")
	TweenService:Create(g, TweenInfo.new(MIX.DuckIn), { Volume = MIX.DuckSfx }):Play()
	if D79.SoundBus.IsEnabled() then -- удара не слышно — музыку глушить незачем
		MusicController.Duck(MIX.DuckMusic, MIX.DuckHold, MIX.DuckIn, MIX.DuckOut)
	end
	task.delay(MIX.DuckIn + MIX.DuckHold, function()
		if token == duckToken then
			TweenService:Create(g, TweenInfo.new(MIX.DuckOut), { Volume = 1 }):Play()
		end
	end)
end

-- Банк: по одному загруженному экземпляру на звук (ThrowController.Init) — разовый звук играет из него сразу; новый
-- экземпляр Roblox подгружает уже при воспроизведении (до 0.35 с тишины на ударе Ловибума). Если звук из банка ещё
-- играет — отдельная копия.
local bank: { [string]: Sound } = {}

-- Дорожки показа (дизайнер 2026-11-29): звук сцены — цельной дорожкой по таймлайну (GameConfig.Sounds.Tracks,
-- scripts/audio/build_tracks.py); пока играет дорожка, отдельные звуки, вошедшие в неё (TRACK_KEYS), молчат, а звуки
-- библиотеки Roblox (их в дорожку не вклеивают) играют в свои моменты по Asset ID (Sounds.TrackLibrary). Пустой ID
-- дорожки — прежние отдельные звуки.
local TRACK_KEYS = {
	LandChime = true,
	RevealHit = true,
	StingReveal = true,
	Tick = true,
	Riser = true,
	Beam = true,
	Yank = true,
	Skid = true,
	Scratch = true,
	Pop = true,
	StingGold = true,
	StingMythic = true,
	StingDiamond = true,
	Wobble = true,
	Click = true,
	Rumble = true,
	Heartbeat = true,
	Land = true,
	Roar = true,
	StingBoss = true,
	BeamSnap = true,
	Crack = true,
	StingCaught = true,
	Caught = true,
	FanfareGold = true,
	FanfareMythic = true,
	FanfareDiamond = true,
	FanfareBoss = true,
}
local trackSound: Sound? = nil
local trackToken = 0
local trackBank: { [string]: Sound } = {}

-- Замер синхрона для scripts/audio/autocheck.py (только при атрибуте workspace.ShowSyncLog): удар картинки вызывает
-- sound(key) в тот же кадр, когда звук играет дорожка, — пишем, где в этот миг её воспроизведение. D79 (шаг 6):
-- подсказки по меткам пишут то же «ключ@где@секунды» — track = «Scene<ступень>», pos — опоздание звука от метки
-- (World/CaptureCues.OnLog).
local function syncMark(key: string, track: string?, pos: number?)
	local s = trackSound
	if (s or track) and workspace:GetAttribute("ShowSyncLog") then
		local log = workspace:GetAttribute("ShowSyncLogData") or ""
		if #log < 8000 then
			local where = track or (s :: Sound).Name:sub(6)
			local at = pos or (s :: Sound).TimePosition
			workspace:SetAttribute("ShowSyncLogData", `{log}{key}@{where}@{string.format("%.3f", at)};`)
		end
	end
end

local function sound(key: string)
	local id = soundId(key)
	if not id then
		return
	end
	if trackSound and TRACK_KEYS[key] then
		syncMark(key)
		return
	end
	if D79.Cues.Mutes(key) then
		return -- D79: этот звук играет подсказка по метке (Sounds.Scene)
	end
	if ACCENTS[key] then
		duck()
	end
	local s = bank[key]
	if s and s.IsLoaded and not s.IsPlaying then
		s.TimePosition = 0
		s:Play()
		return
	end
	local copy = makeSound(key, id)
	copy:Play()
	Debris:AddItem(copy, 10)
end

-- Тот же звук чуть позже (громкие звуки одного события разнесены: треск → рёв, удар → фанфара).
local soundToken = 0 -- отложенные звуки не играют после конца показа
local function soundLater(key: string, delay: number)
	local token = soundToken
	task.delay(delay, function()
		if token == soundToken then
			sound(key)
		end
	end)
end

-- Петли (свист полёта, гул луча): играют, пока сцена их не остановит; конец показа гасит все.
local loops: { [string]: Sound } = {}
local function startLoop(key: string)
	local id = soundId(key)
	if not id or loops[key] then
		return
	end
	if (trackSound and TRACK_KEYS[key]) or D79.Cues.Mutes(key) then
		syncMark(key)
		return
	end
	local s = makeSound(key, id)
	s.Looped = true
	s:Play()
	loops[key] = s
end

local function stopLoop(key: string?)
	for k, s in loops do
		if key == nil or k == key then
			s:Destroy()
			loops[k] = nil
		end
	end
end

-- Звук с середины файла (нарастание: играет с такого места, чтобы его конец пришёлся на раскрытие).
local function soundFrom(key: string, offset: number): Sound?
	local id = soundId(key)
	if not id then
		return nil
	end
	if (trackSound and TRACK_KEYS[key]) or D79.Cues.Mutes(key) then
		syncMark(key)
		return nil
	end
	local s = makeSound(key, id)
	s.TimePosition = math.max(0, offset)
	s:Play()
	Debris:AddItem(s, 10)
	return s
end

local libraryCut: { [Sound]: boolean } = {} -- звуки библиотеки с обрывом (stop), ещё звучат
local function stopTrack()
	trackToken += 1
	if trackSound then
		trackSound:Stop()
		trackSound = nil
	end
	for h in libraryCut do
		h:Stop()
	end
	table.clear(libraryCut)
end

-- Звук дорожки показа name (один на дорожку, грузится заранее в Init); пустой ID — nil.
local function trackSoundOf(name: string): Sound?
	local id = (GameConfig.Sounds.Tracks :: any)[name]
	if type(id) ~= "string" or id == "" then
		return nil
	end
	local s = trackBank[name]
	if not s then
		s = Instance.new("Sound")
		s.Name = "Track" .. name
		s.SoundId = id
		s.Volume = GameConfig.Sounds.TrackVolume
		s.SoundGroup = showGroup("Показ")
		s.Parent = SoundService
		trackBank[name] = s
	end
	return s
end

-- Удар звуком библиотеки Roblox (один звук на Asset ID, грузится заранее в Init).
local libraryBank: { [string]: Sound } = {}
local function librarySoundOf(id: string): Sound
	local s = libraryBank[id]
	if not s then
		s = Instance.new("Sound")
		s.Name = "TrackHit_" .. id:match("%d+$")
		s.SoundId = id
		s.SoundGroup = showGroup("Показ")
		s.Parent = SoundService
		libraryBank[id] = s
	end
	return s
end

-- Включить дорожку показа name (с её начала — удар Ловибума или начало второго акта). Если дорожка ещё грузится,
-- она вступает с того места, где была бы сейчас (картинка идёт по своему времени — синхрон не теряется).
-- offset — с какой секунды дорожки начать (D79: бег глазами вставлен перед видом сбоку — дорожка начинается на
-- склейке с того места, где прежний показ доходил до вида сбоку, и удары раскрытия совпадают с картинкой)
local function playTrack(name: string, offset: number?)
	local skip = offset or 0
	stopTrack()
	local s = trackSoundOf(name)
	if not s then
		return
	end
	trackSound = s
	if D79.duckTween then
		D79.duckTween:Cancel()
		D79.duckTween = nil
	end
	s.Volume = GameConfig.Sounds.TrackVolume
	local token = trackToken
	local started = os.clock()
	local function start()
		if token == trackToken then
			s.TimePosition = skip + os.clock() - started
			s:Play()
		end
	end
	if s.IsLoaded then
		start()
	else
		task.spawn(function()
			s.Loaded:Wait()
			start()
		end)
	end
	for _, hit in (GameConfig.Sounds.TrackLibrary :: any)[name] or {} do
		-- from — с какой секунды самого звука (сдвиг дорожки пришёлся на его середину — играет хвост)
		local function fire(from: number)
			if token == trackToken then
				local h = librarySoundOf(hit.id)
				h.Volume = hit.volume or GameConfig.Sounds.TrackVolume
				h.TimePosition = from
				h:Play()
				-- stop — момент дорожки, где звук обрывается (нарастание длиннее своего места, как в образце);
				-- дорожку остановили раньше — звук обрывает stopTrack
				if hit.stop then
					libraryCut[h] = true
					task.delay(hit.stop - hit.t - from, function()
						if token == trackToken then
							h:Stop()
							libraryCut[h] = nil
						end
					end)
				end
			end
		end
		-- удар в начале дорожки (удар Ловибума) — в тот же кадр, остальные — по времени; пропущенные сдвигом — нет,
		-- кроме долгих (stop) — сдвиг посреди нарастания (D79: счёт короче прежнего выхода) играет его остаток
		if hit.t <= 0 and skip <= 0 then
			fire(0)
		elseif hit.t > skip then
			task.delay(hit.t - skip, fire, 0)
		elseif hit.stop and hit.t > 0 and skip < hit.stop then
			fire(skip - hit.t)
		end
	end
end

-- Фанфара экрана выпадения — только Золотой этаж и выше (как в образце: у обычного — тишина после удара раскрытия).
local SHOW_SOUND = GameConfig.Sounds.CaptureShow
local riser: Sound? = nil -- нарастание под открытие имени: обрывается на раскрытии
local COUNTER = GameConfig.Sounds.CounterClick

-- Щелчок счётчика «1 из N» (u — доля пути от первой видимой цифры до раскрытия, 0…1): звук Tick из банка, выше тоном
-- к раскрытию. Играет всегда (смена цифр зависит от N — в дорожку не вклеить), поверх дорожки; громкость — на 6 дБ
-- тише нарастания в дорожке.
local function counterClick(u: number)
	local base = bank[COUNTER.Key]
	if not base then
		return
	end
	local s = base:Clone()
	s.Volume = COUNTER.Volume
	s.PlaybackSpeed = COUNTER.PitchFrom + (COUNTER.PitchTo - COUNTER.PitchFrom) * math.clamp(u, 0, 1)
	s.Parent = SoundService
	s:Play()
	Debris:AddItem(s, 1)
end
local rumble: Sound? = nil -- гул земли под «ЧТО-ТО ЕЩЁ…»: гаснет, когда босс приземлился

local function fadeRumble(time: number)
	local s = rumble
	rumble = nil
	if s then
		TweenService:Create(s, TweenInfo.new(time), { Volume = 0 }):Play()
		Debris:AddItem(s, time + 0.1)
	end
end

-- Подложка: ветер тихо звучит весь показ (от удара до конца) — цифровой тишины в показе нет.
local function bed(volume: number)
	startLoop("Ambience")
	local s = loops.Ambience
	if s then
		TweenService:Create(s, TweenInfo.new(0.4), { Volume = volume }):Play()
	end
end

-- Раскрытие: нарастание обрывается, пауза, удар (у полного шоу — слоёный StingReveal: саб, оркестр, блеск; фанфара
-- редкости — на захлопе Ловибума); ветер остаётся подложкой.
local function revealSound(full: boolean)
	bed(MIX.Bed)
	if riser then
		riser:Stop()
		riser = nil
	end
	soundToken += 1
	local token = soundToken
	task.delay(SHOW_SOUND.HitPause, function()
		if token == soundToken then
			sound(if full then "StingReveal" else "RevealHit")
		end
	end)
end

-- ── кривые ──────────────────────────────────────────────────────────────────────────────────────────────────────────
local function smooth(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * (3 - 2 * x)
end
local function easeIn(t: number): number
	local x = math.clamp(t, 0, 1)
	return x * x * x
end
local function easeOut(t: number): number
	local x = 1 - math.clamp(t, 0, 1)
	return 1 - x * x * x
end
local function backOut(t: number): number
	local x = math.clamp(t, 0, 1) - 1
	return 1 + x * x * (2.7 * x + 1.7)
end
local function mix(a: number, b: number, t: number): number
	return a + (b - a) * t
end

-- ── ступень показа ──────────────────────────────────────────────────────────────────────────────────────────────────
-- Редкий результат — полное шоу; обычный — коротко (Throw.Show.FullFloors, FullCreatures). Босс — второй акт
-- после поимки существа (любого).
local function isFull(r: any): boolean
	-- в Studio атрибут игрока ThrowFullShow включает полное шоу для любого результата (проверка сцен)
	if RunService:IsStudio() and player:GetAttribute("ThrowFullShow") == true then
		return true
	end
	-- D79: в новой сцене большой показ — по ступени CaptureScene (редкая и эпичная), чтобы дорожка, цвет, сдвиг ударов
	-- и втягивание совпадали с раскрытием (эпичное существо на простом этаже — тоже редкая ступень)
	if Show.Scene.Pov then
		return D79.CaptureScene.Tier(r) ~= "Common"
	end
	return Show.FullCreatures[r.rarity] == true
end

-- Цвет полного шоу (лучи, вспышка): цвет редкости особи (этажей нет, D101 шаг 4).
local function showColor(r: any): Color3
	if Show.Scene.Pov then
		-- D79: цвет по ступени (CaptureScene.Signal)
		local signal = D79.CaptureScene.Signal(r)
		if signal.tier ~= "Common" then
			return signal.color
		end
	end
	return UITokens.RarityColor(r.rarity)
end

-- ── персонаж, управление, интерфейс ─────────────────────────────────────────────────────────────────────────────────
local function rootOf(): (BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if root and root:IsA("BasePart") and humanoid and humanoid.Health > 0 then
		return root, humanoid
	end
	return nil, nil
end

local function getControls(): any
	if controls == nil then
		local ok, found = pcall(function()
			local module = player:WaitForChild("PlayerScripts"):FindFirstChild("PlayerModule")
			return module and (require(module) :: any):GetControls()
		end)
		controls = if ok and found then found else false
	end
	return controls or nil
end

-- Прячет интерфейс на сцену броска и возвращает его. keepTouch — шкала прицела: остаются кнопка прыжка телефона (выход
-- из пушки) и слои с атрибутом KeepOnAim (панель мини-обучения D104, панель у пушки UI/ThrowPanel); рамка джойстика
-- прячется: касание по ней — выстрел (processed = false). Уведомления на шкале тоже видны: строка «No Turbo left —
-- using Boom» приходит вместе с ней (D121). Спрятанный слой помечен атрибутом HiddenByThrow — его
-- владелец не включает слой сам, пока метка стоит.
local function hideInterface(hide: boolean, keepTouch: boolean?)
	local gui = player:FindFirstChildOfClass("PlayerGui")
	if not gui then
		return
	end
	if hide then
		for _, layer in gui:GetChildren() do
			-- слой касаний на шкале остаётся ради кнопки прыжка: прыжок — выход из пушки (движение шкалу не отменяет)
			local name = layer.Name
			local keep = keepTouch
				and (name == "TouchGui" or name == "Toasts" or layer:GetAttribute("KeepOnAim") == true)
			if layer:IsA("LayerCollector") and layer ~= ThrowHud.Gui() and layer.Enabled and not keep then
				hidden[layer] = true
				layer.Enabled = false
				layer:SetAttribute("HiddenByThrow", true)
			end
		end
		-- рамка есть только на телефоне и только у динамического джойстика; ищем каждый раз — слой мог пересоздаться
		local touch = keepTouch and gui:FindFirstChild("TouchGui")
		local frame = touch and touch:FindFirstChild("DynamicThumbstickFrame", true)
		if frame and frame:IsA("GuiObject") and frame.Visible then
			frame.Visible = false
			D79.thumbstick = frame
		end
	else
		for layer in hidden do
			if layer.Parent then
				layer.Enabled = true
				layer:SetAttribute("HiddenByThrow", nil)
			end
		end
		table.clear(hidden)
		local frame = D79.thumbstick
		D79.thumbstick = nil
		if frame and frame.Parent then -- прежняя рамка удалена — новую PlayerModule показывает сам
			frame.Visible = true
		end
	end
end

-- ── эффекты ─────────────────────────────────────────────────────────────────────────────────────────────────────────
local SPARKLES = CaptureVfx.Texture("Spark") :: string -- набор «Поимка» (пока ID пуст — встроенная искра)
local SMOKE = "rbxasset://textures/particles/smoke_main.dds" -- встроенная текстура Roblox

local function effects(): Folder
	if not fxFolder or not fxFolder.Parent then
		local folder = Instance.new("Folder")
		folder.Name = "ThrowFx"
		folder.Parent = workspace
		fxFolder = folder
	end
	return fxFolder :: Folder
end

local function ghost(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
end

-- Расходящийся круг по полу.
local function ring(at: Vector3, color: Color3, from: number, to: number, seconds: number)
	table.insert(fx, CaptureVfx.Ring(effects(), at, color, from, to, seconds))
end

-- Событие показа слоями (ядро, искры, дым) из набора «Поимка»; punch — «удар» насыщенности.
local function event(kind: string, at: Vector3, color: Color3, scale: number?, punch: boolean?)
	local stepper = CaptureVfx.Event(effects(), kind, at, color, scale)
	if stepper then
		table.insert(fx, stepper)
	end
	if punch then
		CaptureVfx.Punch()
	end
end

-- Разовый выброс частиц.
local function burst(at: Vector3, color: Color3, count: number, texture: string, speed: number, size: number)
	local anchor = Instance.new("Part")
	anchor.Name = "Burst"
	anchor.Transparency = 1
	anchor.Size = Vector3.new(0.4, 0.4, 0.4)
	anchor.CFrame = CFrame.new(at)
	ghost(anchor)
	anchor.Parent = effects()
	local emitter = Instance.new("ParticleEmitter")
	emitter.Texture = texture
	emitter.Color = ColorSequence.new(color, Color3.new(1, 1, 1))
	emitter.LightEmission = if texture == SMOKE then 0.1 else 0.9
	emitter.Size =
		NumberSequence.new({ NumberSequenceKeypoint.new(0, size), NumberSequenceKeypoint.new(1, size * 0.2) })
	emitter.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 1) })
	emitter.Lifetime = NumberRange.new(0.5, 1.1)
	emitter.Speed = NumberRange.new(speed * 0.5, speed)
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Drag = 3
	emitter.Rate = 0
	emitter.Parent = anchor
	emitter:Emit(CaptureVfx.Reserve(count, 1.1)) -- общий бюджет частиц (D138)
	Debris:AddItem(anchor, 1.6)
end

local function clearFx()
	table.clear(fx)
	if fxFolder then
		fxFolder:Destroy()
		fxFolder = nil
	end
end

local function glowOf(kind: string): Color3
	local rig = LovibumModel.Types[kind]
	return Color3.fromHex(if rig then rig.Glow else "FFFFFF")
end

-- ── Ловибум и монстр ────────────────────────────────────────────────────────────────────────────────────────────────
local function makeBall(kind: string)
	if ball then
		ball:Destroy()
	end
	ballKind = kind
	local model = LovibumModel.Build(kind)
	model.Parent = effects()
	ball = model
end

local function placeBall(cf: CFrame, open: number, scale: number, squash: Vector3?)
	if ball then
		-- D101 шаг 10: после удара Ловибум в руках игрока — сцена ставит его на землю в D79.hands.rest, здесь он
		-- переносится в ладони (сдвиг сохраняет качания и рывки сцены) и вырастает до размера показа
		local h = D79.hands
		if h then
			scale = 1 + (scale - 1) * math.clamp((clock - h.since) / CannonShow.HoldGrow, 0, 1)
			cf += D79.ballLift(h.rest, scale)
		end
		LovibumModel.Place(ball, cf, open, scale, nil, squash)
	end
end

-- Ловибум в полёте: центр в точке at, кувырок turn вокруг центра.
local function tumbleBall(at: Vector3, turn: CFrame, scale: number)
	if ball then
		local rig = LovibumModel.Types[ballKind]
		local half = (if rig then rig.Size.Y else 1.3) * scale / 2
		LovibumModel.Place(ball, CFrame.new(at) * turn * CFrame.new(0, -half, 0), 0, scale)
	end
end

-- Монстр показа: копия предмета из ItemPreviews (как в инвентаре), без столкновений.
local function adopt(source: Model, height: number, width: number): any
	local model = source:Clone()
	local root = model.PrimaryPart or model:FindFirstChild(source.Name) or model:FindFirstChild("Root")
	model.Name = "Monster"
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.CastShadow = false
			d.Massless = true
			d.Anchored = d == root -- суставы двигают части, закреплён только корень (позы — CaptureFx.Joints)
		elseif d:IsA("LayerCollector") or d:IsA("ProximityPrompt") or d:IsA("BaseScript") then
			d:Destroy()
		end
	end
	if not root then
		for _, d in model:GetDescendants() do
			if d:IsA("BasePart") then
				d.Anchored = true
			end
		end
	end
	local _, size = model:GetBoundingBox()
	-- рост — height, но плоское и длинное существо не шире width (иначе закрывает кадр)
	local w = math.max(size.X, size.Z)
	local fit = math.min(height / math.max(0.5, size.Y), width / math.max(0.5, w))
	local base = math.clamp(fit, 0.05, 9)
	-- след ног (дизайнер 2026-12-02: украшения плиты — вне следа): самый дальний от центра габарита вылет видимых
	-- частей у низа (нижняя полоса FootBand стадов показа); невидимый корень-хитбокс — во весь габарит, без него
	local boxCf = model:GetBoundingBox()
	local reach = 0
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Transparency < 1 then
			local rel = boxCf:ToObjectSpace(d.CFrame)
			local _, _, _, r00, r01, r02, r10, r11, r12, r20, r21, r22 = rel:GetComponents()
			local half = d.Size / 2
			local hx = math.abs(r00) * half.X + math.abs(r01) * half.Y + math.abs(r02) * half.Z
			local hy = math.abs(r10) * half.X + math.abs(r11) * half.Y + math.abs(r12) * half.Z
			local hz = math.abs(r20) * half.X + math.abs(r21) * half.Y + math.abs(r22) * half.Z
			if rel.Y - hy <= -size.Y / 2 + Show.FootBand / base then
				reach = math.max(reach, math.sqrt((math.abs(rel.X) + hx) ^ 2 + (math.abs(rel.Z) + hz) ^ 2))
			end
		end
	end
	model.Parent = effects()
	monster = model
	return { base = base, width = w, reach = reach }
end

local function makeMonster(itemId: string, rarity: string?): any
	local previews = ReplicatedStorage:FindFirstChild("ItemPreviews")
	local source = previews and previews:FindFirstChild(D79.MonsterSize.Preview(itemId, rarity))
	if not (source and source:IsA("Model")) then
		return nil
	end
	monsterBoss = false
	return adopt(source, Show.MonsterHeight, Show.MonsterWidth)
end

-- Существо этого броска (первый акт).
local function makeCreature(r: any): any
	return makeMonster(r.itemId, r.rarity)
end

-- Босс зоны (второй акт): его копия, которую сервер кладёт в BossPreviews; нет модели — nil.
local function makeBoss(zone: number): any
	local folder = ReplicatedStorage:FindFirstChild("BossPreviews")
	local source = folder and folder:FindFirstChild(("Boss%d"):format(zone))
	if source and source:IsA("Model") then
		if monster then
			monster:Destroy()
		end
		-- рост в кадре — по макушке, если над ней ещё рюкзак (атрибут Crown, D142 п. 15)
		local _, full = source:GetBoundingBox()
		local crown = source:GetAttribute("Crown") or full.Y
		local info = adopt(source, BossAct.Height * full.Y / crown, BossAct.Width)
		monsterBoss = true
		return info
	end
	return nil
end

-- Куда смотрит существо: между Ловибумом и камерой (¾ к зрителю — видно морду).
local function faceBetween(toBall: Vector3, toCamera: Vector3, share: number): Vector3
	local a = Vector3.new(toBall.X, 0, toBall.Z)
	local b = Vector3.new(toCamera.X, 0, toCamera.Z)
	a = if a.Magnitude > 1e-3 then a.Unit else Vector3.xAxis
	b = if b.Magnitude > 1e-3 then b.Unit else a
	return a:Lerp(b, share)
end

-- Где встаёт монстр полного шоу: сбоку от Ловибума (C.MonsterSide), зазор — по ширине монстра.
local function fullStop(rest: Vector3): Vector3
	local halfWidth = if monsterInfo then monsterInfo.width * monsterInfo.base / 2 else 2
	return rest + Vector3.new(C.MonsterSide * (C.MonsterGap + halfWidth), 0, -0.4)
end

-- Мягкий свет у монстра показа в тёмной зоне броска (D110 п. 4): идёт за монстром, уходит вместе с ним. У босса — только
-- там, где он назначен виду модели (GameConfig.MonsterLight.Bosses, D142 п. 16), зато в любой зоне.
function D79.lightMonster(model: Model, centre: Vector3, size: Vector3)
	local own = if monsterBoss then D79.MonsterLight.Boss(result and result.boss, result and result.zone) else nil
	local dark = own ~= nil or (not monsterBoss and result ~= nil and D79.MonsterLight.Dark(result.zone))
	local light = D79.light
	if light and (not dark or light.model ~= model) then
		light.handle:Destroy()
		light, D79.light = nil, nil
	end
	local camera = workspace.CurrentCamera
	if not dark or not camera then
		return
	end
	if not light then
		local power = own or D79.MonsterLight.Power(result and result.zone)
		light = { model = model, handle = D79.MonsterLight.New(effects(), GameConfig.MonsterLight.Scene, power) }
		D79.light = light
		model.Destroying:Once(function()
			light.handle:Destroy()
		end)
	end
	light.handle:Place(centre, size, camera.CFrame.Position)
end

-- Поставить монстра: низ в точке at, лицом по dir, масштаб k (от размера показа).
local function placeMonster(at: Vector3, dir: Vector3, k: number, tilt: CFrame?, lean: CFrame?)
	local model, info = monster, monsterInfo
	if not model or not info then
		return
	end
	local scale = math.max(0.02, info.base * k)
	if math.abs(model:GetScale() - scale) > 1e-3 then
		model:ScaleTo(scale)
	end
	local boxCf, size = model:GetBoundingBox()
	local offset = model:GetPivot():ToObjectSpace(boxCf)
	-- карниз горгульи (Perch) на бегу уходит под землю (клип сдвигает его вниз) — на земле стоят лапы, а не он
	if info.stand == nil then
		info.stand = false
		for _, d in model:GetDescendants() do
			if d:IsA("Motor6D") and d.Name == "Perch" then
				info.stand = d
			end
		end
	end
	local sink = if info.stand then math.min(0, info.stand.Transform.Position.Y) else 0
	local centre = at + Vector3.new(0, size.Y / 2 + sink, 0)
	local flat = Vector3.new(dir.X, 0, dir.Z)
	local facing = if flat.Magnitude > 1e-3 then flat.Unit else Vector3.new(-1, 0, 0)
	local want = CFrame.lookAt(centre, centre + facing) * (tilt or CFrame.identity)
	if lean then -- наклон всем телом вокруг точки у ног (упирается, откинувшись назад)
		want = CFrame.new(at) * lean * CFrame.new(-at) * want
	end
	model:PivotTo(want * offset:Inverse())
	D79.lightMonster(model, centre, size)
end

-- ── камера ──────────────────────────────────────────────────────────────────────────────────────────────────────────
local function takeCamera()
	local camera = workspace.CurrentCamera
	if not cameraWas then
		cameraWas = { fov = camera.FieldOfView }
		eye:Set(camera.CFrame.Position)
		look:Set(camera.CFrame.Position + camera.CFrame.LookVector * 30)
		fov:Set(camera.FieldOfView)
	end
end

local function releaseCamera()
	local camera = workspace.CurrentCamera
	if cameraWas then
		camera.CameraType = Enum.CameraType.Custom
		camera.FieldOfView = cameraWas.fov
		cameraWas = nil
	end
end

-- Цель камеры этого кадра: пружины догоняют её, встряска и крен — поверх.
local function aimCamera(dt: number, eyeTo: Vector3, lookTo: Vector3, fovTo: number, snap: boolean?)
	local camera = workspace.CurrentCamera
	if not cameraWas then
		return
	end
	if snap then
		eye:Set(eyeTo)
		look:Set(lookTo)
		fov:Set(fovTo)
	else
		eye:Step(eyeTo, dt)
		look:Step(lookTo, dt)
		fov:Step(fovTo, dt)
	end
	-- «меньше тряски» (D79, CaptureVfx.Comfort): все толчки пружины и отскоки камеры сцены — × ShakeScale
	local calm = D79.Grade.ShakeScale()
	local jolt = shake:Step(Vector3.zero, dt) * calm
	kickVec = kickVec * math.exp(-dt * 5)
	fovPunch = fovPunch * math.exp(-dt * 8)
	camera.CameraType = Enum.CameraType.Scriptable
	local from = eye.value + jolt + kickVec * calm
	-- тряска по «травме» сцены D79 (CaptureGrade) — поворот поверх
	camera.CFrame = CFrame.lookAt(from, look.value + jolt * 0.4)
		* CFrame.Angles(0, 0, math.rad(roll))
		* D79.Grade.ShakeCFrame()
	camera.Focus = CFrame.new(look.value)
	camera.FieldOfView = fov.value - fovPunch * calm
end

-- Отскок камеры назад (от того, куда смотрит) на back стадов и толчок FOV на punch градусов: оба гаснут сами.
local function kick(back: number, punch: number)
	local dir = eye.value - look.value
	if dir.Magnitude > 1e-3 then
		kickVec += dir.Unit * back
	end
	fovPunch += punch
end

-- Свой участок (Plot_N с OwnerUserId игрока) — куда смотреть после показа.
local function myPlot(): PVInstance?
	for _, d in workspace:GetDescendants() do
		if
			d:GetAttribute("OwnerUserId") == player.UserId
			and d:IsA("PVInstance")
			and string.sub(d.Name, 1, 5) == "Plot_"
		then
			return d
		end
	end
	return nil
end

-- Персонаж лицом по dir (вдоль земли), камера за спиной — всегда одинаково, а не куда смотрела сцена. Оси и камера.
function D79.behind(p: Vector3, dir: Vector3): (CFrame, CFrame)
	local axes = CFrame.lookAt(p, p + dir)
	return axes, CFrame.lookAt(axes:PointToWorldSpace(C.Home.Eye), axes:PointToWorldSpace(C.Home.Look))
end

function D79.face(root: BasePart, dir: Vector3)
	root.CFrame, workspace.CurrentCamera.CFrame = D79.behind(root.Position, dir)
end

-- Вдоль земли от персонажа к музею.
function D79.toPlot(root: BasePart, plot: PVInstance?): Vector3
	local to = if plot then plot:GetPivot().Position - root.Position else Vector3.new(0, 0, 1)
	local flat = Vector3.new(to.X, 0, to.Z)
	return if flat.Magnitude > 1 then flat.Unit else Vector3.new(0, 0, 1)
end

-- После показа: персонаж лицом к своему музею, камера за спиной.
local function facePlot()
	local root = rootOf()
	if root then
		D79.face(root, D79.toPlot(root, myPlot()))
	end
end

-- Сервер уже перенёс персонажа к музею (атрибут HomeAt) — его корень, иначе nil.
function D79.homeRoot(): BasePart?
	local root = rootOf()
	local at = player:GetAttribute("HomeAt")
	return if root and typeof(at) == "Vector3" and (root.Position - at).Magnitude < 8 then root else nil
end

-- Конец боя (D140): где музей (начало — середина фасада на земле), камера за спиной игрока, если он уже там, и темя
-- босса на крыше: в него бьёт молния. Без босса — середина места над плитой.
function D79.museum(plot: PVInstance?): (CFrame?, CFrame?, Vector3?)
	local floor = plot and plot:GetAttribute("FloorOrigin")
	if not plot or typeof(floor) ~= "CFrame" then
		return nil, nil, nil
	end
	local M = C.Museum
	local base = floor * CFrame.new(0, -M.Size.Floor, 0)
	local root = D79.homeRoot()
	local home = nil
	if root then
		local _, view = D79.behind(root.Position, D79.toPlot(root, plot))
		home = view
	end
	local top = base * Vector3.new(0, M.Roof.Top + M.Roof.Pad, M.Boss.Front + M.Boss.MaxDepth * 0.3)
	local holder = plot:FindFirstChild("RoofBoss")
	local boss = holder and holder:FindFirstChild("Boss")
	if boss and boss:IsA("Model") then
		local cf, size = boss:GetBoundingBox()
		local crown = boss:GetAttribute("Crown") -- над головой ещё рюкзак — лицо ниже верха габарита
		local face = if crown then crown * boss:GetScale() * 0.92 - size.Y / 2 else size.Y * 0.46
		top = cf * Vector3.new(0, face, size.Z * 0.25) -- лицо — по +Z модели
	end
	return base, home, top
end

-- Уборка боя (D139): ошибка в ней не должна оставить игрока без камеры, управления и «Shown».
function D79.clearFight()
	local ok, why = pcall(D79.BossFight.Clear)
	if not ok then
		warn("[BossFight] уборка: " .. tostring(why))
	end
	D79.Storm.ShowOver() -- D140: небо и музыку дальше ведёт гроза сервера, с этого же кадра
end

-- ── конец показа ────────────────────────────────────────────────────────────────────────────────────────────────────
local function restore()
	local shown = result ~= nil -- показ был: сервер снимает завесу с капсулы, камера — за спиной лицом к башне
	scene = nil
	session = nil
	result = nil
	state = "Idle"
	stateAt = clock
	armed = false -- новая шкала — только после выхода из пушки и новой посадки
	D79.flyer = nil
	D79.hands, D79.landAt, D79.landDir = nil, nil, nil
	if pose then
		pose:Stop()
		pose = nil
	end
	if ball then
		ball:Destroy()
		ball = nil
	end
	if D79.view then
		D79.view:End()
		D79.view = nil
	end
	D79.stopSteps()
	D79.MonsterWarm.Stop()
	D79.sight, D79.arriveSign = nil, 1
	ThrowHud.Fade(0)
	if monster then
		monster:Destroy()
		monster = nil
	end
	monsterInfo = nil
	monsterBoss = false
	plate = nil
	stopLoop()
	stopTrack()
	D79.Cues.Clear() -- подсказки: отложенные — прочь, звучащие затухают
	if riser then
		riser:Stop()
		riser = nil
	end
	soundToken += 1
	fadeRumble(0.2)
	D79.BossScene.Clear() -- гроза прочь: свет зоны на место
	ThrowHud.BossSide(false)
	D79.clearFight()
	ThrowHud.FlashTone = nil
	kickVec, fovPunch = Vector3.zero, 0
	MusicController.Play("Lobby", GameConfig.Sounds.MusicFade.Back) -- капсула в руках (или уход со шкалы)
	clearFx()
	CaptureVfx.Clear()
	D79.Grade.Clear() -- тон, края, замедление и остановка кадра — прочь (и при CharacterAdded)
	roll = 0
	eye.speed, look.speed = 14, 16
	if shown then
		Remotes.Get(Remotes.Names.ThrowAction):FireServer("Shown") -- капсула в руках становится видна всем
	end
	releaseCamera()
	if shown then
		facePlot()
	end
	local _, humanoid = rootOf()
	if humanoid then
		humanoid.AutoRotate = true
		-- только если корень всё ещё держит шкала: с ношей сервер уже поставил свою скорость (Эпический, Легендарный)
		if walkWas and humanoid.WalkSpeed == 0 then
			humanoid.WalkSpeed = walkWas
		end
	end
	walkWas = nil
	ZoneController.Probe(nil) -- свет — снова по месту игрока
	local c = getControls()
	if c then
		c:Enable()
	end
	UserInputService.ModalEnabled = false
	ThrowHud.SetEnabled(false)
	hideInterface(false)
end

-- ── сторож показа ───────────────────────────────────────────────────────────────────────────────────────────────────
-- Показ не пропускается (D128), поэтому ошибка в сцене оставила бы игрока в ней до Reset. Сторож идёт отдельно от step
-- (step сам может падать): показ длиннее самого долгого возможного — restore, а упал и он — вернуть главное по частям.
D79.stuck = 0 -- секунд от нажатия; на съёмке со стоп-кадром или замедлением не копится

function D79.showLimit(): number
	local limit = Show.FlightMax + Show.Slide + Show.StuckSpare
	limit += D79.CaptureScene.Duration(if result then D79.CaptureScene.Tier(result) else "Common")
	if result and result.boss then
		limit += D79.CaptureScene.BossDuration(result.bossFight)
	end
	return limit
end

function D79.rescue()
	local shown = result ~= nil
	warn(
		("[ThrowController] показ завис: сцена %s, %s — снимаю"):format(
			if scene then scene.name else "нет",
			state
		)
	)
	local ok, err = pcall(restore)
	if ok then
		return
	end
	warn("[ThrowController] restore упал: " .. tostring(err))
	scene, session, result = nil, nil, nil
	state, stateAt, armed = "Idle", clock, false
	D79.flyer, D79.hands = nil, nil
	for _, part in
		{
			function()
				local held = pose
				pose = nil
				if held then
					held:Stop()
				end
			end,
			clearFx,
			D79.BossScene.Clear,
			D79.BossFight.Clear,
			D79.Storm.ShowOver,
			CaptureVfx.Clear,
			D79.Grade.Clear,
			releaseCamera,
			function()
				local _, humanoid = rootOf()
				if humanoid then
					humanoid.AutoRotate = true
					if walkWas and humanoid.WalkSpeed == 0 then
						humanoid.WalkSpeed = walkWas
					end
				end
				walkWas = nil
			end,
			function()
				ThrowHud.Fade(0)
			end,
			function()
				ThrowHud.SetEnabled(false)
			end,
			function()
				hideInterface(false)
			end,
			function()
				UserInputService.ModalEnabled = false
				local c = getControls()
				if c then
					c:Enable()
				end
			end,
			function()
				if shown then
					Remotes.Get(Remotes.Names.ThrowAction):FireServer("Shown") -- сервер лишнее «Shown» пропускает
				end
			end,
		}
	do
		local done, why = pcall(part)
		if not done then
			warn("[ThrowController] " .. tostring(why))
		end
	end
end

function D79.guard(dt: number)
	if state ~= "Pressed" and state ~= "Show" then
		D79.stuck = 0
		return
	elseif player:GetAttribute("DevShowFreeze") ~= nil or player:GetAttribute("DevShowSpeed") ~= nil then
		return
	end
	D79.stuck += math.min(dt, 0.25)
	if D79.stuck > D79.showLimit() then
		D79.stuck = 0
		D79.rescue()
	end
end

-- ── шкала ───────────────────────────────────────────────────────────────────────────────────────────────────────────
local function requestStart()
	state = "Starting"
	stateAt = clock
	armed = false
	-- выбранный вид кончился — сервер сам зарядит Бум и скажет об этом (D121)
	Remotes.Get(Remotes.Names.ThrowAction):FireServer("Start", ThrowPanel.Kind())
end

local function beginAim(payload: any)
	local root, humanoid = rootOf()
	if not root or not humanoid then
		Remotes.Get(Remotes.Names.ThrowAction):FireServer("Cancel")
		state = "Idle"
		return
	end
	session = payload
	result = nil
	state = "Aim"
	stateAt = clock
	origin = root.Position
	-- корень держит сервер (лёжа в стволе у казны, головой к дулу); поза — руками вперёд, Ловибум в ладонях
	walkWas = walkWas or humanoid.WalkSpeed
	humanoid.WalkSpeed = 0
	humanoid.AutoRotate = false
	if not pose and player.Character then
		pose = FlightPose.Start(player.Character)
	end
	makeBall(payload.kind)
	ThrowPanel.Loaded(payload.kind)
	D79.Motion.CloseNow() -- до hideInterface: окно возвращает спрятанные им слои, их и надо спрятать
	hideInterface(true, true)
	ThrowHud.SetEnabled(true)
	ThrowHud.ShowAim(ThrowPanel.LoadedText())
	MusicController.Play("Throw")
	scene = { name = "Aim", t = 0, taken = false }
end

-- Бегунок и дальность при нажатии в этом месте шкалы — тем же ThrowRules.Shot, что у сервера, только без ветра.
function D79.showMarker(position: number)
	local strength = player:GetAttribute("Strength") or 0
	ThrowHud.SetMarker(position, ThrowRules.Shot(strength, position, session.kind, 0).total)
end

function ThrowController.Press()
	if state ~= "Aim" or not session then
		return
	end
	local now = workspace:GetServerTimeNow()
	Remotes.Get(Remotes.Names.ThrowAction):FireServer("Press", now)
	local position = ThrowRules.ScalePosition(now - session.at, session.period, session.phase)
	local perfect = ThrowRules.Quality(position) >= 1
	D79.showMarker(position)
	ThrowHud.AimResult(perfect)
	if perfect then
		perfectChime()
	end
	state = "Pressed"
	stateAt = clock
	-- на время показа управление и джойстик убраны
	local c = getControls()
	if c then
		c:Disable()
	end
	UserInputService.ModalEnabled = true
	hideInterface(true)
	takeCamera()
	scene = { name = "Shot", t = 0 }
end

-- Выход из пушки без выстрела (прыжок): Ловибум цел, игрок — рядом с пушкой (решает сервер); новая шкала — с новой
-- посадки. Работает и пока шкала не открылась (сидит в стволе).
function ThrowController.Cancel()
	local seated = player:GetAttribute("InCannon") == true
	if state == "Aim" or state == "Starting" or (state == "Idle" and seated and scene == nil) then
		Remotes.Get(Remotes.Names.ThrowAction):FireServer("Cancel")
		if state ~= "Idle" then
			restore()
		end
		armed = false
	end
end

-- ── сцены ───────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Ловибум в ладонях (поза полёта): обычного размера, «верх» — к небу.
function D79.holdBall()
	local hold = not D79.hands and pose and pose:Hold() -- после удара Ловибум ставит сцена (D79.hands)
	if hold then
		local rig = LovibumModel.Types[ballKind]
		placeBall(hold * CFrame.new(0, -(if rig then rig.Size.Y else 1.3) / 2, 0), 0, 1)
	end
end

-- Полоса броска: границы — атрибуты модели ThrowEdge (World/WorldBuilder); nil — карты ещё нет.
function ThrowController.Strip(): { halfX: number, z0: number, z1: number }?
	local edge = D79.edge
	if not edge or not edge.Parent then
		edge = workspace:FindFirstChild("ThrowEdge", true)
		D79.edge = edge
	end
	if not edge then
		return nil
	end
	local half, z0, z1 = edge:GetAttribute("HalfX"), edge:GetAttribute("Z0"), edge:GetAttribute("Z1")
	if type(half) ~= "number" or type(z0) ~= "number" or type(z1) ~= "number" then
		return nil
	end
	return { halfX = half, z0 = z0, z1 = z1 }
end

-- Рядом с полосой броска (D102: там появляется пушка).
function D79.nearStrip(position: Vector3): boolean
	local strip = ThrowController.Strip()
	if not strip then
		return false
	end
	local reach = Throw.Cannon.PanelReach
	return math.abs(position.X) <= strip.halfX + reach and position.Z >= strip.z0 - 2 and position.Z <= strip.z1 + reach
end

-- Своя пушка (D102: сервер ставит её игроку на полосе, OwnerUserId) и камера заряда за ней: глаз, точка взгляда (мир).
function D79.ownCannon(): Model?
	local c = D79.cannon
	if c and c.Parent and c:GetAttribute("OwnerUserId") == player.UserId then
		return c
	end
	D79.cannon = nil
	for _, model in CollectionService:GetTagged("Cannon") do
		if model:IsA("Model") and model:GetAttribute("OwnerUserId") == player.UserId then
			D79.cannon = model
			return model
		end
	end
	return nil
end

function D79.cannonCamera(): (Vector3, Vector3)
	local model = D79.ownCannon()
	local base = if model then model.WorldPivot else CFrame.new(origin)
	return base * CannonShow.AimEye, base * CannonShow.AimLook
end

-- Шкала у края: затемнение, камера за плечом, стойка, бегунок по времени сервера.
function STEPS.Aim(dt: number, s: any)
	s.t += dt
	-- без затемнения (владелец 2026-11-28: чёрный кадр — как сбой): камера плавно приезжает за плечо
	if not s.taken then
		s.taken = true
		takeCamera()
	end
	local eyeAt, lookAt = D79.cannonCamera()
	aimCamera(dt, eyeAt, lookAt, CannonShow.AimFov)
	D79.holdBall()
	if session and state == "Aim" then
		D79.showMarker(
			ThrowRules.ScalePosition(workspace:GetServerTimeNow() - session.at, session.period, session.phase)
		)
	end
end

-- Плиты этажа под существом больше нет (D101 шаг 4: редкость этажа снята); круг под существом — по его ширине (борозды
-- и жест считают от него).
local function makePlate()
	local width = if monsterInfo then monsterInfo.width * monsterInfo.base else 4
	local reach = if monsterInfo then (monsterInfo.reach or 0) * monsterInfo.base else 0
	plateRadius = math.clamp(math.max(width / 2 + 0.6, reach + 0.8), 2, 9)
end

local function placePlate(_at: Vector3, _k: number) end

-- Кадр по габаритам (владелец 2026-11-28): всё из boxes (существо, плита, Ловибум) — в средней части кадра высотой
-- share (0.5 — средняя половина: верхняя четверть — под заголовок и «1 из N», нижняя — под карточку). toEye —
-- откуда смотрит камера (от цели к глазу). Возвращает глаз и точку взгляда.
local function frameBoxes(boxes: { { any } }, toEye: Vector3, fovDeg: number, share: number): (Vector3, Vector3)
	local view = workspace.CurrentCamera.ViewportSize
	local aspect = if view.Y > 0 then view.X / view.Y else 16 / 9
	local back = toEye.Unit
	local right = (-back):Cross(Vector3.yAxis).Unit
	local up = right:Cross(-back).Unit
	local sum = Vector3.zero
	for _, b in boxes do
		sum += (b[1] :: CFrame).Position
	end
	local c0 = sum / math.max(1, #boxes)
	local minR, maxR, minU, maxU, near = math.huge, -math.huge, math.huge, -math.huge, 0
	for _, b in boxes do
		local cf: CFrame, half: Vector3 = b[1], b[2] / 2
		for _, sx in { -1, 1 } do
			for _, sy in { -1, 1 } do
				for _, sz in { -1, 1 } do
					local p = cf:PointToWorldSpace(Vector3.new(sx * half.X, sy * half.Y, sz * half.Z)) - c0
					local r, u = p:Dot(right), p:Dot(up)
					minR, maxR = math.min(minR, r), math.max(maxR, r)
					minU, maxU = math.min(minU, u), math.max(maxU, u)
					near = math.max(near, p:Dot(back))
				end
			end
		end
	end
	local centre = c0 + right * (minR + maxR) / 2 + up * (minU + maxU) / 2
	local tanV = math.tan(math.rad(fovDeg) / 2)
	local d = math.max((maxU - minU) / 2 / (share * tanV), (maxR - minR) / 2 / (0.8 * aspect * tanV)) + near * 0.5
	return centre + back * math.max(d, 4), centre
end

-- Рамка только видимых деталей модели (без невидимого корня-хитбокса), по осям мира.
local function visibleBox(model: Model): (CFrame, Vector3)
	local lo, hi = Vector3.new(math.huge, math.huge, math.huge), Vector3.new(-math.huge, -math.huge, -math.huge)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") and d.Transparency < 0.99 then
			local half = d.Size / 2
			for _, sx in { -1, 1 } do
				for _, sy in { -1, 1 } do
					for _, sz in { -1, 1 } do
						local p = d.CFrame:PointToWorldSpace(Vector3.new(sx * half.X, sy * half.Y, sz * half.Z))
						lo, hi = lo:Min(p), hi:Max(p)
					end
				end
			end
		end
	end
	if lo.X > hi.X then
		return model:GetBoundingBox()
	end
	return CFrame.new((lo + hi) / 2), hi - lo
end

-- Рамки того, что на экране выпадения: существо, плита, Ловибум.
local function shotBoxes(withBall: boolean): { { any } }
	local boxes = {}
	for _, m in { monster, plate, if withBall then ball else nil } do
		if m then
			local cf, size = (m :: Model):GetBoundingBox()
			table.insert(boxes, { cf, size })
		end
	end
	return boxes
end

-- ── линия взгляда камеры (D80 п. 3, World/CaptureSight) ─────────────────────────────────────────────────────────────
-- Что не загораживает кадр: сцена показа (монстр, Ловибум, плита, эффекты — папка ThrowFx) и персонажи игроков.
function D79.sightExclude(): { Instance }
	local list: { Instance } = { effects() }
	for _, p in Players:GetPlayers() do
		if p.Character then
			table.insert(list, p.Character)
		end
	end
	return list
end

-- Вектор кадра раскрытия (смещение от Ловибума или направление) с выбранной стороны: на другой стороне — отражён
-- через вертикальную плоскость линии монстр — Ловибум.
function D79.mirror(v: Vector3): Vector3
	local sight = D79.sight
	if sight and sight.sign < 0 then
		return D79.Sight.Mirror(v, sight.normal)
	end
	return v
end

-- Направление взгляда кадра раскрытия (от цели к глазу) — с выбранной стороны и с подъёмом.
function D79.arm(toEye: Vector3): Vector3
	local sight = D79.sight
	if not sight or (sight.sign > 0 and sight.raise == 0) then
		return toEye
	end
	return D79.mirror(toEye).Unit + Vector3.new(0, sight.raise, 0)
end

-- Глаз кадра key не дальше предела (крайний случай — камера ближе перед помехой, кадр шире FOV): глаз и FOV.
function D79.fit(key: string, eyeAt: Vector3, lookAt: Vector3, fovDeg: number): (Vector3, number)
	local sight = D79.sight
	return D79.Sight.Fit(eyeAt, lookAt, fovDeg, if sight then sight.reach[key] else nil)
end

-- Камера раскрытия — на другой стороне, чем вид сбоку: первый кадр раскрытия — склейкой (не пролетать сквозь монстра).
function D79.takeCut(): boolean
	local sight = D79.sight
	if sight and sight.cut then
		sight.cut = false
		return true
	end
	return false
end

-- Кадры раскрытия после добегания (rest — Ловибум, stop — где встал монстр): линия взгляда проверяется один раз — с
-- какой стороны и на какой высоте снимать (сначала — сторона вида сбоку); full — полное шоу (наезд, средний план,
-- карточка, втягивание), иначе — кадр обычной ступени.
function D79.decideSight(rest: Vector3, stop: Vector3, full: boolean)
	D79.sight = nil
	if not monster then
		return
	end
	local _, size = (monster :: Model):GetBoundingBox()
	local rigBall = LovibumModel.Types[ballKind]
	local ballHalf = (if rigBall then rigBall.Size.Y else 1.3) * Show.LovibumScale / 2
	local body = stop + Vector3.new(0, PLATE_HEIGHT + size.Y / 2, 0)
	local ballAt = rest + Vector3.new(0, ballHalf, 0)
	local boxes = { { CFrame.new(body), size }, { CFrame.new(ballAt), Vector3.one * ballHalf * 2 } }
	local axis = Vector3.new(rest.X - stop.X, 0, rest.Z - stop.Z)
	local normal = if axis.Magnitude > 1e-3 then Vector3.new(-axis.Z, 0, axis.X).Unit else Vector3.zAxis
	-- { кадр, направление взгляда, FOV, доля высоты кадра } — как в сценах Beat, Approach, Card, Capture
	local shots = if full
		then {
			{ "Near", C.NearEye - C.NearLook, C.RevealFov, 0.5 },
			{ "Mid", C.MidEye - C.MidLook, C.RevealFov, 0.5 },
			{ "Card", C.CardEye - C.CardLook, C.CardFov, 0.5 },
			{ "Capture", C.CaptureEye - C.CaptureLook, C.CaptureFov, 0.46 },
		}
		else { { "Short", C.ShortEye - C.ShortLook, C.ShortFov, 0.5 } }
	local sight = { sign = 1, raise = 0, normal = normal, reach = {}, cut = false }
	local function build(sign: number, raise: number): { any }
		sight.sign, sight.raise = sign, raise
		D79.sight = sight
		local views = {}
		for _, shot in shots do
			local eyeAt, lookAt = frameBoxes(boxes, D79.arm(shot[2]), shot[3], shot[4])
			table.insert(
				views,
				{ key = shot[1], eye = eyeAt, look = lookAt, fov = shot[3], targets = { body, ballAt } }
			)
		end
		return views
	end
	local sign, raise, views = D79.Sight.Choose(build, D79.arriveSign, D79.sightExclude())
	sight.sign, sight.raise = sign, raise
	for _, v in views do
		sight.reach[v.key] = v.reach
	end
	sight.cut = sign ~= D79.arriveSign
	D79.sight = sight
end

local function rarityTone(rarity: string): any
	local g = UITokens.Rarity[rarity] or UITokens.Rarity.Common
	return { top = g.top, bottom = g.bottom, stroke = UITokens.Throw.RarityStroke[rarity] or Color3.new(0, 0, 0) }
end

-- Экран выпадения существа: плашка редкости особи, имя, доход (заголовок и плашка этажа D74 сняты, D101 шаг 4).
local function cardSpec(r: any): any
	local K = UITokens.Throw.Card
	local def = Items[r.itemId]
	local spec: any = {
		pills = {
			{ text = TextCase.Upper(Loc.Tr(Rarities.Names[r.rarity] or r.rarity)), tone = rarityTone(r.rarity) },
		},
		name = if def then Loc.Tr(def.displayName) else "???",
		income = Loc.Text(Loc.Msg("Throw.PerSecShort", NumberFormat.Short(r.income))),
		badge = if r.sold then "Sold" elseif r.duplicate then "Got it" else "New!",
		badgeColor = if r.sold then K.BadgeSold elseif r.duplicate then K.BadgeHave else K.BadgeNew,
		rays = showColor(r),
	}
	return spec
end

-- Итог: вспышка, «1 из N» с лучами, карточка, существо на плите этажа. stop — где стоит существо (на полу; плита —
-- там же). short — обычный результат: карточка держится Show.Quick.
-- layered (D79 шаг 3) — раскрытие слоями: заголовок сразу, плашки, имя и «1 из N» — через UITokens.Throw.Reveal.Stagger;
-- у обычного результата «1 из N» и «Удача!» выходят своим слоем (у полного шоу число и имя уже насчитаны и остаются).
local function beginCard(rest: Vector3, stop: Vector3?, short: boolean, lucky: boolean, layered: boolean?)
	local r = result
	ThrowHud.Flight(false)
	ThrowHud.Reveal(true)
	local spec = cardSpec(r)
	if layered then
		spec.stagger = UITokens.Throw.Reveal.Stagger
		spec.nameShown = not short -- полное шоу: имя уже сложено по буквам — на ударе не гаснет
	end
	if layered and short then
		ThrowHud.SetReveal(1, "", false)
		spec.oneIn = r.oneIn
		spec.lucky = not lucky and r.oneIn >= Show.LuckyFrom
	else
		ThrowHud.SetReveal(r.oneIn, "", true)
		if not lucky and r.oneIn >= Show.LuckyFrom then
			ThrowHud.Lucky()
		end
	end
	ThrowHud.FlashTone = showColor(r)
	-- D79: вспышка по плану ступени (бюджет, иначе импульс яркости) и удар тряски; прежний показ — прежняя вспышка
	D79.Grade.Flash("Reveal", 0.75, 0.15)
	D79.Grade.Trauma()
	if stop and not plate then
		makePlate()
	end
	if stop and not short then
		-- полное шоу (владелец 2026-11-29): объёмные лучи-прожекторы за существом, большой взрыв частиц цвета
		-- редкости, камера отскакивает назад; D79 — число лучей и вращение по ступени (CaptureVfx.Grade)
		local color = showColor(r)
		-- D92 п. 3: лучи — за монстром от камеры карточки, не сквозь него (ленты поверх модели её перекрашивали)
		local toEye = D79.arm(C.CardEye - C.CardLook)
		local away = Vector3.new(-toEye.X, 0, -toEye.Z)
		away = if away.Magnitude > 1e-3 then away.Unit else Vector3.new(0, 0, -1)
		local radius = 0
		if monster then
			local _, size = visibleBox(monster :: Model)
			radius = Vector2.new(size.X, size.Z).Magnitude / 2
		end
		local rays = D79.Grade.Rays(
			effects(),
			stop + Vector3.new(0, 0.3, 0) + away * (radius + Epic.SpotGap),
			away,
			color,
			Epic.SpotHeight,
			Show.Card + 1.2,
			Epic.Spots
		)
		if rays then
			table.insert(fx, rays)
		end
		event("Reveal", stop + Vector3.new(0, 2, 0), color, 1.8, true)
		burst(stop + Vector3.new(0, 2.2, 0), color, 60, SPARKLES, 16, 0.9)
		kick(Epic.Kick, -6)
	end
	ThrowHud.Card(spec)
	revealSound(stop ~= nil and not short)
	D79.Cues.Mark("Reveal") -- удар раскрытия и джингл ступени
	scene = { name = "Card", t = 0, rest = rest, stop = stop, short = short }
end

-- Итог дальности с удара о землю: из чего сложились метры, «NEW RECORD!» (D121) и сила за полёт (D131).
function D79.showSum()
	ThrowHud.Sum(ThrowHud.SumText(result.shot, result.kind), result.record == true, result.training)
end

-- Выстрел: полёт игрока по плану сервера (c — данные пушки из ThrowResult): время — от вылета по часам сервера.
-- Ловибум в ладонях весь полёт и дальше; сцена поимки считает его место на земле в HoldReach перед игроком.
function D79.startShot(c: any)
	local r = result
	local landing = if type(r.landing) == "table" then r.landing else {}
	local plan = FlightPath.Plan(c.from, c.impact, c.rest, c.stand, landing.arc, landing.bounce)
	local way = Vector3.new(c.rest.X - c.from.X, 0, c.rest.Z - c.from.Z)
	local dir = if way.Magnitude > 1e-3 then way.Unit else Vector3.new(0, 0, -1)
	-- D101 шаг 10: Ловибум остаётся в руках — место сцены на земле перед игроком (к монстру его повернёт бег глазами)
	local ahead = dir * CannonShow.HoldReach
	local rig = LovibumModel.Types[ballKind]
	local half = (if rig then rig.Size.Y else 1.3) * Show.LovibumScale / 2
	D79.landAt = c.rest -- земля под игроком в месте покоя
	D79.landDir = dir
	local at = if type(r.at) == "number" then r.at else workspace:GetServerTimeNow()
	scene = {
		name = "Flight",
		t = 0,
		at = at,
		plan = plan,
		from = c.from,
		to = c.impact + ahead + Vector3.new(0, half, 0),
		floor = c.impact + ahead,
		feet = c.impact, -- где ноги коснулись земли: пыль удара
		rest = c.rest + ahead,
		lift = plan.lift,
		bounce = plan.bounce,
		duration = plan.flight,
		trail = nil,
	}
	D79.flyer = { plan = plan, at = at, t = 0 }
	lastZone = 0
	-- белый след: невидимая деталь с двумя точками, ведётся за игроком
	local carrier = Instance.new("Part")
	carrier.Name = "Trail"
	carrier.Transparency = 1
	carrier.Size = Vector3.new(0.5, 0.5, 0.5)
	ghost(carrier)
	carrier.Parent = effects()
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	-- след тоньше и прозрачнее у тела (правка 2026-12-12): камера в три четверти не теряет силуэт с Ловибумом
	a0.Position, a1.Position = Vector3.new(0, 0.55, 0), Vector3.new(0, -0.55, 0)
	a0.Parent, a1.Parent = carrier, carrier
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = a0, a1
	trail.Lifetime = 0.45
	trail.LightEmission = 0.6
	trail.Color = if player:GetAttribute("VIP")
		then UITokens.Store.Vip.Trail
		else ColorSequence.new(Color3.new(1, 1, 1))
	trail.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.7),
		NumberSequenceKeypoint.new(0.25, 0.45),
		NumberSequenceKeypoint.new(1, 1),
	})
	trail.WidthScale = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(1, 0.15) })
	trail.Parent = carrier
	scene.trail = carrier
	ThrowHud.SetZone(nil)
	ThrowHud.Flight(true)
	startLoop("Flight")
end

-- Выстрел: камера за пушкой, ждём ответа сервера (ThrowResult с полётом); звук вылета — в миг выстрела.
function STEPS.Shot(dt: number, s: any)
	s.t += dt
	local eyeAt, lookAt = D79.cannonCamera()
	aimCamera(dt, eyeAt, lookAt, CannonShow.AimFov)
	D79.holdBall()
	if not s.hid and s.t >= C.HideAimAt then
		s.hid = true
		ThrowHud.HideAim()
	end
	if result and type(result.cannon) == "table" then
		D79.launchSound() -- вылет — в миг выстрела
		ThrowHud.HideAim()
		D79.startShot(result.cannon)
	elseif result then
		restore() -- сервер не смог выпустить из ствола (нет пушки, сменился корень): не застрять в кадре выстрела
	end
end

-- Старт погони (правка владельца 2026-12-12): первые StartTime с камера идёт от точки над и за стволом к погоне chase
-- и, пока она ближе StartReach к дулу по горизонтали, держится не ниже верха пушки + StartClear — сквозь ствол и
-- кольца не проходит. Пушка — своя (от неё начат полёт), её верх запоминается в s.cannonTop.
-- Звук вылета своего выстрела. Только Studio: атрибут игрока DevShotSound («rbxassetid://…», слои через «+») — звук
-- на пробу той же громкости (звуковой отчёт кандидатов, правка владельца 2026-12-12; чужим — World/CannonShot).
function D79.launchSound()
	local trial = if RunService:IsStudio() then player:GetAttribute("DevShotSound") else nil
	if type(trial) ~= "string" or trial == "" then
		sound("Launch")
		return
	end
	-- «id1+id2» — два слоя, как выстрел и свист вылета: второй через 0.05 с, громкость × 0.7
	for i, id in string.split(trial, "+") do
		task.delay((i - 1) * 0.05, function()
			local copy = makeSound("Launch", id)
			copy.Volume *= if i > 1 then 0.7 else 1
			copy:Play()
			Debris:AddItem(copy, 10)
		end)
	end
end

-- Курс полёта (единичный, с наклоном дуги): из скорости пути; если стоит — прежний, по умолчанию — вдоль трассы (−z).
function D79.course(vel: Vector3, was: Vector3?): Vector3
	if vel.Magnitude > 1 and Vector3.new(vel.X, 0, vel.Z).Magnitude > 0.1 then
		return vel.Unit
	end
	return was or Vector3.new(0, 0, -1)
end

-- Смещение камеры погони в осях тела летящего (правка 2026-12-12): x — вправо от курса, y — от спины (перпендикуляр
-- к курсу, к небу), z — назад по курсу с наклоном дуги. В осях мира «вбок» и «вверх» на косом и падающем полёте
-- уходили «за спину» и даже под живот — корпус закрывал руки с Ловибумом.
function D79.alongCourse(offset: Vector3, course: Vector3): Vector3
	local right = course:Cross(Vector3.yAxis).Unit
	local up = right:Cross(course)
	return right * offset.X + up * offset.Y - course * offset.Z
end

-- Размер своего аватара для камеры погони (правка 2026-12-12): от головы до стопы ÷ CannonShow.BodyNorm (обычный R15),
-- в пределах BodyMin…BodyMax — большой аватар не заслоняет кадр ногами, маленький не теряется вдали.
function D79.bodyScale(): number
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	local foot = character and (character:FindFirstChild("LeftFoot") or character:FindFirstChild("Left Leg"))
	if not (head and head:IsA("BasePart") and foot and foot:IsA("BasePart")) then
		return 1
	end
	local d = (head.Position - foot.Position).Magnitude
	return math.clamp(d / CannonShow.BodyNorm, CannonShow.BodyMin, CannonShow.BodyMax)
end

function D79.chaseStart(s: any, chase: Vector3): Vector3
	local model = D79.ownCannon()
	if not model then
		return chase
	end
	if not s.cannonTop then
		local cf, size = model:GetBoundingBox()
		s.cannonTop = cf.Position.Y + size.Y / 2
		s.startEye = model.WorldPivot * CannonShow.StartEye
	end
	local w = smooth(s.t / CannonShow.StartTime)
	local target = s.startEye:Lerp(chase, w)
	-- пружина отстаёт: проверка — по её нынешнему месту и по цели
	local near = Vector3.new(target.X - s.from.X, 0, target.Z - s.from.Z).Magnitude < CannonShow.StartReach
		or Vector3.new(eye.value.X - s.from.X, 0, eye.value.Z - s.from.Z).Magnitude < CannonShow.StartReach
	if near then
		target = Vector3.new(target.X, math.max(target.Y, s.cannonTop + CannonShow.StartClear), target.Z)
	end
	return target
end

-- Полёт: погоня на пружинах, метры, ветер, удача, смена зон.
function STEPS.Flight(dt: number, s: any)
	-- время полёта — по часам сервера с мягким догоном (как корень, его ставит шаг кадра)
	s.t = if D79.flyer then D79.flyer.t else math.max(s.t, workspace:GetServerTimeNow() - s.at)
	local u = math.clamp(s.t / s.duration, 0, 1)
	local p = FlightPath.Progress(u)
	local at = FlightPath.PoseAt(s.plan, s.t).Position -- корень игрока (его ставит шаг кадра)
	D79.holdBall()
	if s.trail then
		s.trail.CFrame = CFrame.new(at)
	end
	-- камера: три четверти за игроком (CannonShow.ChaseEye); чем ближе к концу — тем ниже и ближе
	local late = smooth((u - 0.8) / 0.2)
	s.body = s.body or D79.bodyScale()
	-- упреждение (правка 2026-12-12): пружина отстаёт от цели на 2v/k — без него камера на быстром полёте висит в 10+
	-- стадах прямо позади, и три четверти ChaseEye не видны
	local vel = (FlightPath.PoseAt(s.plan, s.t + 0.05).Position - at) / 0.05
	s.course = D79.course(vel, s.course)
	local back = D79.alongCourse(CannonShow.ChaseEye * s.body, s.course):Lerp(C.SideEye, late)
	eye.speed = mix(6, 13, smooth(s.t / 0.6))
	roll = math.sin(s.t * 1.4) * C.Bank * (1 - late)
	local chase = D79.chaseStart(s, at + back + vel * (2 / eye.speed))
	-- над безопасной зоной камера не ниже верха полосы броска (иначе низкая короткая дуга уводит её в край обрыва)
	local edge = FlightPath.Edge()
	if edge and chase.Z > edge.z0 - C.EdgeGap then
		chase = Vector3.new(chase.X, math.max(chase.Y, edge.top + C.EdgeClear), chase.Z)
	end
	local lookAt = at
		+ D79.alongCourse(CannonShow.ChaseLook * s.body, s.course):Lerp(C.SideLook, late)
		+ vel * (2 / look.speed)
	aimCamera(dt, chase, lookAt, mix(CannonShow.ChaseFov, C.ChaseFov, late))
	-- D121: без спойлера — метры и ветер бегут с пройденной долей пути, название — у зоны, над которой летим сейчас
	local index = if u >= 1 then result.zone else FlightPath.ZoneAt(at.Z) or lastZone
	if index ~= lastZone then
		lastZone = index
		ZoneController.Probe(index) -- свет зоны — за Ловибумом
		local zone = GameConfig.Zones[index]
		ThrowHud.SetZone(zone.name, Color3.fromHex(zone.color))
	end
	ThrowHud.SetFlight(
		math.floor(result.shot.total * p + 0.5),
		math.floor(result.shot.wind * p + 0.5),
		1 + (result.luck - 1) * p
	)
	ThrowHud.Speed(VfxConfig.Speed.Flight * smooth(s.t / 0.4) * (1 - late))
	if u >= 1 then
		D79.showSum()
		-- удар: белый круг по полу и пыль
		event("Land", s.feet, Color3.new(1, 1, 1), 1, true)
		stopLoop("Flight")
		-- дорожка показа (прежний показ): обычный — короткая; полное шоу — по этажу (Мифический, Алмазный, остальные —
		-- Золотой). D79 (шаг 6): в новой сцене дорожек v5 нет — звук подсказками по меткам (World/CaptureCues)
		if result and not Show.Scene.Pov then
			playTrack(if isFull(result) then "ShowGold" else "ShowNormal")
		end
		sound("LandChime")
		if D79.SoundBus.IsEnabled() then
			MusicController.Stop(0)
		else
			MusicController.Play("Lobby", GameConfig.Sounds.MusicFade.Back) -- показ немой: вместо тишины сразу лобби
		end
		bed(MIX.Bed)
		ThrowHud.Speed(0)
		shake:Kick(Vector3.new(0, -8, 0))
		roll = 0
		scene = {
			-- D79: бег глазами монстра перед видом сбоку (Show.Scene.Pov), иначе — прежний показ
			name = if Show.Scene.Pov and result then "Pov" else "Slide",
			t = 0,
			to = s.to,
			floor = s.floor,
			rest = s.rest,
			bounce = s.bounce,
			trail = s.trail,
			spin = s.t * 8.5,
			tier = if result then D79.CaptureScene.Tier(result) else "Common",
		}
		if scene.name == "Pov" then
			-- экран сцены по ступени: тон — с ToneFrom бега, цвет — старший из существа и этажа
			D79.Grade.Begin(scene.tier, D79.CaptureScene.Signal(result).color)
			D79.Cues.Begin(scene.tier) -- звук ступени по меткам
			D79.Cues.Mark("Land")
		end
	end
end

-- Сдвиг Ловибума с земли rest (низ шара) в ладони игрока при размере scale; без рук — ноль.
function D79.ballLift(rest: Vector3, scale: number): Vector3
	local hold = D79.hands and pose and pose:Hold()
	if not hold then
		return Vector3.zero
	end
	local rig = LovibumModel.Types[ballKind]
	local half = (if rig then rig.Size.Y else 1.3) * scale / 2
	return hold.Position - Vector3.new(0, half, 0) - rest
end

-- Удар о землю (D101 шаг 10): поза та же (руки уже опустились за последние Land.Turn с полёта, D128); сцена ставит
-- Ловибум в D79.hands.rest (земля перед игроком), placeBall переносит его в ладони.
function D79.holdAfterFlight()
	if not (pose and D79.landAt) then
		return
	end
	D79.hands = {
		rest = D79.landAt + (D79.landDir or Vector3.new(0, 0, -1)) * CannonShow.HoldReach,
		since = clock,
		face = nil,
		faced = true,
	}
end

-- Поворот игрока к монстру (один раз, когда сервер уже не ведёт корень): лицом к D79.hands.face.
function D79.faceHands(root: BasePart?)
	local h = D79.hands
	if not (h and h.face and not h.faced and root and not D79.flyer) then
		return
	end
	h.faced = true
	local p = root.Position
	root.CFrame = CFrame.lookAt(p, p + h.face)
	root.AssemblyLinearVelocity = Vector3.zero
end

-- Ловибум после удара в момент t сцены: докатывается от точки удара до места покоя и замирает. Возвращает точку на
-- земле под ним.
function D79.slideBall(s: any, t: number): Vector3
	if D79.hands then -- D101 шаг 10: Ловибум в руках игрока, не катится
		placeBall(CFrame.new(s.rest) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale)
		if s.trail then
			s.trail.CFrame = CFrame.new(s.rest + Vector3.new(0, 1, 0))
		end
		return s.rest
	end
	local k = easeOut(t / Show.Slide)
	local ground = s.floor:Lerp(s.rest, k)
	-- отскок — сила от сервера (landing.bounce); катится в сторону отката
	local hop = math.abs(math.sin(k * math.pi * 2)) * 0.7 * (s.bounce or 1) * (1 - k)
	local way = Vector3.new(s.rest.X - s.floor.X, 0, s.rest.Z - s.floor.Z)
	local axis = if way.Magnitude > 1e-3 then Vector3.new(-way.Z, 0, way.X).Unit else Vector3.xAxis
	local turn = CFrame.fromAxisAngle(axis, -(s.spin + k * 4)):Lerp(CFrame.Angles(0, math.pi, 0), smooth(k * 1.3))
	if k < 0.75 then
		tumbleBall(ground + Vector3.new(0, s.to.Y - s.floor.Y + hop, 0), turn, Show.LovibumScale)
	else
		placeBall(CFrame.new(ground) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale)
	end
	if s.trail then
		s.trail.CFrame = CFrame.new(ground + Vector3.new(0, 1, 0))
	end
	return ground
end

-- Обычный результат: коротко — существо выскакивает рядом с Ловибумом, доход. stop — монстр уже добежал (D79): стоит
-- там, плита выскакивает под ним; joints — его суставы.
function D79.beginShort(rest: Vector3, stop: Vector3?, joints: any?, tier: string?)
	if not (monster and monsterInfo) then
		monsterInfo = makeCreature(result)
	end
	local halfWidth = if monsterInfo then monsterInfo.width * monsterInfo.base / 2 else 2
	beginCard(rest, stop or rest + Vector3.new(C.MonsterGap + halfWidth, 0, 0.4), true, false)
	if stop then
		scene.arrived = true
		scene.joints = joints
		scene.faceFrom = rest - stop
	end
	scene.fast = D79.fast(tier)
end

-- Обычная ступень D79 — короткая (владелец 2026-12-02, вопрос 12: вся сцена ~4.0 с): карточка Hold ступени, втягивание
-- Pull + качания ступени (то же обычное втягивание, быстрее). Только при Show.Scene.Pov.
function D79.fast(tier: string?): boolean
	return Show.Scene.Pov and tier == "Common"
end

-- Сплющивание Ловибума после щелчка (Show.Scene.Squash, шаг 5 D79): s.squashAt — clock щелчка (настоящее время —
-- идёт и в остановке кадра). nil — нет сплющивания.
function D79.squash(s: any): Vector3?
	if not s.squashAt then
		return nil
	end
	local wide, flat = D79.CaptureScene.Squash(clock - s.squashAt)
	if wide == 1 and flat == 1 then
		return nil
	end
	return Vector3.new(wide, flat, wide)
end

-- Полное шоу: раскрытие с наездом камеры, выходом монстра, счётом «1 из N» и именем по буквам (stepApproach). stop —
-- монстр уже добежал (D79): стоит там, плита выскакивает под ним; joints — его суставы.
function D79.beginApproach(rest: Vector3, stop: Vector3?, joints: any?, tier: string?)
	ThrowHud.Flight(false)
	local def = Items[result.itemId]
	if not (monster and monsterInfo) then
		monsterInfo = makeCreature(result)
	end
	local name = if def then Loc.Tr(def.displayName) else "???" -- D105: по буквам — уже переведённое имя
	local letters: { string } = {}
	for _, code in utf8.codes(name) do
		table.insert(letters, utf8.char(code))
	end
	local order: { number } = {}
	for i, ch in letters do
		if ch ~= " " then
			table.insert(order, i)
		end
	end
	local rng = Random.new(#name * 7 + result.oneIn)
	for i = #order, 2, -1 do
		local j = rng:NextInteger(1, i)
		order[i], order[j] = order[j], order[i]
	end
	scene = {
		name = "Approach",
		t = 0,
		rest = rest,
		stop = stop or fullStop(rest),
		arrived = stop ~= nil,
		joints = joints,
		letters = letters,
		order = order,
		shown = 0,
		lucky = false,
		-- D79 шаг 3: ступень задаёт счёт «1 из N» и имя по буквам за Roll, затем такт (Beat); без неё — прежние 3 с
		tier = tier,
		len = if tier then (Show.Scene.Tiers[tier] or Show.Scene.Tiers.Epic).Roll else nil,
	}
	bed((GameConfig.Sounds.CaptureVolume :: any).Ambience)
	eye.speed, look.speed = 4, 6
	D79.Grade.Flash("Roll", 0.55, 0.3, showColor(result)) -- D79: не в плане ступени — импульс яркости
	ThrowHud.Reveal(true)
	ThrowHud.SetReveal(1, "", false)
	if not stop then
		placeMonster(rest + C.Hidden, Vector3.new(-1, 0, 0), 1)
	end
end

-- Где прежний показ доходил до вида сбоку (с от удара): обычный — Slide × 0.6, полное шоу — Slide × 0.55 + Dip.
function D79.sideAt(full: boolean): number
	return if full then Show.Slide * 0.55 + Show.Dip else Show.Slide * 0.6
end

-- После удара Ловибум докатывается и замирает; затем затемнение и сцена раскрытия.
function STEPS.Slide(dt: number, s: any)
	s.t += dt
	local ground = D79.slideBall(s, s.t)
	eye.speed, look.speed = 5, 8
	aimCamera(dt, ground + C.SideEye, ground + C.SideLook, C.ChaseFov - 14)
	if not isFull(result) then -- обычный результат: коротко — вспышка, существо рядом с Ловибумом, доход
		if s.t >= D79.sideAt(false) then
			if s.trail then
				s.trail:Destroy()
			end
			D79.beginShort(s.rest)
		end
		return
	end
	-- без затемнения (владелец 2026-11-28): короткая вспышка цвета редкости, камера плавно опускается к Ловибуму
	if s.t >= D79.sideAt(true) then
		if s.trail then
			s.trail:Destroy()
		end
		D79.beginApproach(s.rest)
	end
end

-- ── бег глазами монстра (D79, шаг 2; вид — World/CapturePov, по образцу владельца) ─────────────────────────────────
-- После удара Ловибум докатывается; через LandHold ступени — в чёрное (Eyes.Fade), из чёрного — глазами монстра: он в
-- родном размере (высота глаз своя) бежит к Ловибуму с той стороны, откуда потом выходит на виде сбоку; Ловибум всё
-- время в середине кадра и растёт, FOV FovFrom → FovTo, Run ступени секунд. Выход — как в образце (58.9 с): чёрный
-- кадр и проявление вида сбоку за Exit ступени (правка владельца 2026-12-02). Вид сбоку застаёт монстра на бегу:
-- последние ArriveSteps шагов с той же стороны, торможение у Ловибума (Eyes.Arrive), и только потом плита этажа и
-- прежний показ (обычный — карточка, полное шоу — раскрытие). Звук — подсказками по меткам (D79.Cues, шаг 6), дорожек
-- v5 нет. Модели монстра ещё нет — сразу прежний показ.
D79.Eyes = Show.Scene.Eyes
D79.steps = nil :: any -- тихие шаги монстра на виде сбоку (CapturePov без камеры)

D79.fadeToken = 0
function D79.fadeIn(time: number)
	D79.fadeToken += 1
	local token = D79.fadeToken
	local t = 0
	table.insert(fx, function(dt: number): boolean
		if token ~= D79.fadeToken then
			return false -- отменено
		end
		t += dt
		ThrowHud.Fade(1 - smooth(t / time))
		return t < time
	end)
end

-- Тихие шаги вида сбоку — прочь.
function D79.stopSteps()
	if D79.steps then
		D79.steps:End()
		D79.steps = nil
	end
end

-- Дальше — прежний показ: обычный — карточка, полное шоу — раскрытие. stop — где монстр затормозил (добегание; плита
-- выскакивает под ним), joints — его суставы (походка гаснет из бега в покой); без stop — прежний выход.
function D79.toReveal(s: any, stop: Vector3?, joints: any?)
	D79.stopSteps()
	D79.MonsterWarm.Stop() -- монстр уже в кадре — копия больше не нужна
	-- D79 шаг 3: монстр добежал — раскрытие по ступени (обычная — такт и карточка слоями; редкая и эпичная — счёт
	-- «1 из N» за Roll, такт, карточка слоями); без stop — прежний показ
	local layered = stop ~= nil
	local full = if layered then s.tier ~= "Common" else isFull(result)
	if layered then -- монстр добежал; счёт «1 из N» (Roll) — с этого же мига
		D79.Cues.Mark("Arrive")
		D79.Cues.Mark("Roll")
		D79.decideSight(s.rest, stop :: Vector3, full) -- D80: кадры раскрытия не закрывает стена (один раз)
	end
	if full then
		if not stop then
			aimCamera(0, s.rest + C.NearEye, s.rest + Vector3.new(0, 1, 0), C.RevealFov, true)
		end
		D79.beginApproach(s.rest, stop, joints, if layered then s.tier else nil)
	elseif layered then
		if not (monster and monsterInfo) then
			monsterInfo = makeCreature(result)
		end
		D79.beginBeat({ rest = s.rest, stop = stop, joints = joints, tier = s.tier, t = 0 }, false, 0)
	else
		aimCamera(0, s.rest + C.SideEye, s.rest + C.SideLook, C.ChaseFov - 14, true)
		D79.beginShort(s.rest, stop, joints, s.tier)
	end
end

-- Музыка тише на такт перед раскрытием (on) и обратно.
function D79.duckTrack(on: boolean)
	if D79.duckTween then
		D79.duckTween:Cancel()
		D79.duckTween = nil
	end
	local track = trackSound
	if not track then
		return
	end
	local g = Show.Scene.Gesture
	local volume = GameConfig.Sounds.TrackVolume * (if on then g.MusicDuck else 1)
	local tween = TweenService:Create(track, TweenInfo.new(g.Duck), { Volume = volume })
	D79.duckTween = tween
	tween:Play()
end

-- Куда смотрит монстр на карточке (и в такте перед ней): обычный — в камеру сбоку, полное шоу — ¾ к зрителю.
function D79.cardFace(s: any, near: boolean): Vector3
	return if near
		then s.rest + D79.mirror(C.ShortEye) - s.stop
		else faceBetween(s.rest - s.stop, D79.mirror(C.CardEye), 0.65)
end

-- Камера жеста сбоку (CaptureVfx.Gag[*].View, дизайнер 2026-12-02): глаз поворачивается вокруг точки взгляда на Yaw°
-- к стороне детали Flower, пока идёт жест, потом за Back с возвращается. elapsed — с начала такта. Сторона
-- выбирается один раз (s.viewSign): из двух поворотов — тот, где глаз ближе к цветку. Возвращает новый глаз.
function D79.gagEye(s: any, from: Vector3, lookAt: Vector3, elapsed: number): Vector3
	local gag = if monster and not monsterBoss then VfxConfig.Gag[result.itemId] else nil
	local view = gag and gag.View
	if not view then
		return from
	end
	local arm = from - lookAt
	local yaw = math.rad(view.Yaw)
	if s.viewSign == nil then
		s.viewSign = 0
		local flower: BasePart? = nil
		for _, d in (monster :: Model):GetDescendants() do
			if d:IsA("BasePart") and d.Name == gag.Flower then
				flower = d
				break
			end
		end
		if view.Sign then
			s.viewSign = view.Sign -- сторона задана в данных (у Двуглава: с неё видны обе головы)
		elseif flower then
			local centre = (monster :: Model):GetBoundingBox().Position
			local side = Vector3.new(flower.Position.X - centre.X, 0, flower.Position.Z - centre.Z)
			local plus = CFrame.Angles(0, yaw, 0):VectorToWorldSpace(arm)
			local minus = CFrame.Angles(0, -yaw, 0):VectorToWorldSpace(arm)
			s.viewSign = if plus:Dot(side) >= minus:Dot(side) then 1 else -1
		end
	end
	local w = 1 - smooth((elapsed - gag.Time) / view.Back) -- до конца жеста
	if s.viewSign == 0 or w <= 0 then
		return from
	end
	return lookAt + CFrame.Angles(0, yaw * s.viewSign * w, 0):VectorToWorldSpace(arm)
end

-- Рамки кадра такта и карточки (D92 п. 2) в осях корня монстра: s.body — рамка монстра в позе такта, s.reach —
-- углы видимых деталей по всему ходу жеста (без жеста — в позе). Один раз, после Joints:Pose и до Gesture:Apply.
function D79.measure(s: any)
	if s.body or not monster then
		return
	end
	if s.gesture then
		s.body = { D79.Gesture.Bounds(monster :: Model) }
		s.reach = s.gesture:Reach()
	else
		local points = {}
		s.body = { D79.Gesture.Bounds(monster :: Model, nil, points) }
		s.reach = points
	end
end

-- Кадр такта и карточки по габариту монстра (D92 п. 2, Show.Scene.Frame): монстр в позе такта — Share высоты кадра,
-- его середина на Raise кадра выше середины экрана; весь ход жеста — в доле Fit кадра и после наезда closer (доля
-- приближения камеры к концу карточки). Возвращает глаз и точку взгляда; без рамок — прежний кадр сцены.
function D79.monsterFrame(s: any, toEye: Vector3, fovDeg: number, closer: number): (Vector3, Vector3)
	if not (monster and s.body) then
		return frameBoxes(shotBoxes(true), toEye, fovDeg, 0.5)
	end
	local F = Show.Scene.Frame
	local view = workspace.CurrentCamera.ViewportSize
	local aspect = if view.Y > 0 then view.X / view.Y else 16 / 9
	local tanV = math.tan(math.rad(fovDeg) / 2)
	local back = toEye.Unit
	local right = (-back):Cross(Vector3.yAxis).Unit
	local up = right:Cross(-back).Unit
	local root = (monster :: Model).PrimaryPart
	local base = if root then root.CFrame else (monster :: Model):GetPivot()
	local function boxOf(r: { Vector3 }): { any }
		return { base * CFrame.new((r[1] + r[2]) / 2), r[2] - r[1] }
	end
	local function corners(b: { any }, each: (Vector3) -> ())
		local cf: CFrame, half: Vector3 = b[1], b[2] / 2
		for _, sx in { -1, 1 } do
			for _, sy in { -1, 1 } do
				for _, sz in { -1, 1 } do
					each(cf:PointToWorldSpace(half * Vector3.new(sx, sy, sz)))
				end
			end
		end
	end
	-- монстр — Share высоты кадра
	local body = boxOf(s.body)
	local c0: Vector3 = body[1].Position
	local minR, maxR, minU, maxU = math.huge, -math.huge, math.huge, -math.huge
	corners(body, function(p: Vector3)
		local v = p - c0
		minR, maxR = math.min(minR, v:Dot(right)), math.max(maxR, v:Dot(right))
		minU, maxU = math.min(minU, v:Dot(up)), math.max(maxU, v:Dot(up))
	end)
	local centre = c0 + right * (minR + maxR) / 2 + up * (minU + maxU) / 2
	-- дальность до середины монстра (без поправки на глубину: от обрезки бережёт Fit ниже)
	local d = (maxU - minU) / 2 / (F.Share * tanV)
	-- весь ход жеста (углы деталей, не общая коробка: у длинного монстра в ¾ её угол — лишний) — в доле Fit кадра
	-- и после наезда; середина кадра сдвигается вместе с дальностью. Плита и Ловибум кадр не отодвигают (широкая
	-- плита у ног съедала размер монстра): край плиты уходит под надписи
	local fit: { Vector3 } = table.create(#s.reach)
	for i, q in s.reach do
		fit[i] = base:PointToWorldSpace(q)
	end
	local keep = math.max(1 - closer, 0.05)
	local lookAt = centre
	for _ = 1, 4 do
		lookAt = centre - up * (F.Raise * 2 * tanV * d)
		local need = d
		for _, p in fit do
			local v = p - lookAt
			local depth = v:Dot(back)
			need = math.max(
				need,
				(depth + math.abs(v:Dot(up)) / (F.Fit * tanV)) / keep,
				(depth + math.abs(v:Dot(right)) / (F.Fit * aspect * tanV)) / keep
			)
		end
		if need <= d + 1e-3 then
			break
		end
		d = need
	end
	lookAt = centre - up * (F.Raise * 2 * tanV * d)
	d = math.max(d, 4)
	-- надписи сверху: верх монстра (рамка модели, как в clearTop) опускается под них — не больше Drop кадра
	local limit = ThrowHud.TopClear()
	if limit then
		local height = workspace.CurrentCamera.ViewportSize.Y
		local shot = CFrame.lookAt(lookAt + back * d, lookAt)
		local cf, size = (monster :: Model):GetBoundingBox()
		local top = math.huge
		corners({ cf, size }, function(p: Vector3)
			local v = shot:PointToObjectSpace(p)
			if v.Z < -0.1 then
				top = math.min(top, 0.5 - v.Y / -v.Z / tanV / 2)
			end
		end)
		local drop = math.clamp(limit / math.max(height, 1) - top, 0, F.Drop)
		lookAt += up * (drop * 2 * tanV * d)
	end
	return lookAt + back * d, lookAt
end

-- Такт перед раскрытием (владелец 2026-12-02): Beat ступени, музыка тише; монстр поворачивает голову к камере и делает
-- свой жест (World/CaptureGesture). since — сколько секунд он уже стоит (плита выскакивает от остановки).
function D79.beginBeat(s: any, full: boolean, since: number)
	local tier = Show.Scene.Tiers[s.tier] or Show.Scene.Tiers.Common
	D79.Cues.Mark("Beat") -- обрыв нарастания (Light Cone Suck)
	local stop = s.stop
	local gesture = nil
	if monster then
		gesture = D79.Gesture.New(
			monster,
			if monsterBoss then nil else result.itemId,
			effects(),
			fx,
			tier.Beat,
			{ y = stop.Y + PLATE_HEIGHT, ground = stop.Y, center = stop, radius = plateRadius }
		)
	end
	D79.duckTrack(true)
	scene = {
		name = "Beat",
		t = 0,
		rest = s.rest,
		stop = stop,
		tier = s.tier,
		full = full,
		joints = s.joints,
		faceFrom = s.rest - stop,
		since = since,
		len = tier.Beat,
		beat = tier.Beat, -- для камеры жеста (len у Approach — флаг счёта, в Card не передаётся)
		-- часы позы без скачка: полное шоу — дальше от счёта (Approach позирует по s.t), обычное — как прежде с 3
		pose = if full then since else 3,
		lucky = s.lucky == true,
		near = s.near,
		mid = s.mid,
		gesture = gesture,
	}
end

-- Удар раскрытия после такта: карточка слоями; монстр, плита, жест — дальше в сцене Card.
function D79.reveal(s: any)
	D79.duckTrack(false)
	beginCard(s.rest, s.stop, not s.full, s.lucky, true)
	scene.arrived = true
	scene.joints = s.joints
	scene.faceFrom = s.faceFrom
	scene.since = s.since + s.t
	scene.gesture = s.gesture
	scene.body, scene.reach = s.body, s.reach
	scene.pose = s.pose + s.t
	scene.viewSign, scene.viewAt, scene.beat = s.viewSign, s.t, s.beat
	scene.tier = s.tier
	scene.hold = (Show.Scene.Tiers[s.tier] or Show.Scene.Tiers.Common).Hold
	scene.fast = D79.fast(s.tier)
	D79.Grade.Tone(1)
	D79.Grade.Mark("Reveal") -- эпичная: одно замедление — на ударе раскрытия (ответ 4 владельца)
end

function STEPS.Beat(dt: number, s: any)
	s.t += dt
	local rest, stop = s.rest, s.stop
	placeBall(CFrame.new(rest) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale)
	if not monsterInfo then
		monsterInfo = makeCreature(result)
	end
	if monsterInfo and not plate then
		makePlate()
	end
	local rise = math.max(0.02, backOut((s.since + s.t) / Show.Scene.PlateRise))
	placePlate(stop, rise)
	local lift, body = 0, 0
	if s.gesture then
		lift, body = s.gesture:Step(dt)
	end
	local near = not s.full
	placeMonster(
		stop + Vector3.new(0, PLATE_HEIGHT * math.min(rise, 1.2) + lift, 0),
		faceBetween(s.faceFrom, D79.cardFace(s, near), body),
		1
	)
	if monster and not s.joints then
		s.joints = CaptureFx.Joints(monster, if monsterBoss then nil else result.itemId)
	end
	if s.joints then
		s.joints.lively = not s.gesture or s.gesture:Over() -- D114: во время жеста не моргает и не отвлекается
		s.joints:Pose(s.pose + s.t, 0.2)
	end
	D79.measure(s) -- D92 п. 2: рамки монстра и хода жеста — до жеста
	local camera = workspace.CurrentCamera
	if s.gesture and camera then
		s.gesture:Apply(camera.CFrame.Position)
	end
	-- камера: по габариту монстра и хода жеста (D92 п. 2); обычный — кадр карточки (плита растёт), полное шоу —
	-- средний план (D80: сторона, подъём и предел вылета — D79.arm / D79.fit, выбраны при остановке)
	if near then
		local toEye = D79.arm(C.ShortEye - C.ShortLook)
		s.eyeTo, s.lookTo = D79.monsterFrame(s, toEye, C.ShortFov, 0)
		local eyeAt, fovAt = D79.fit("Short", D79.gagEye(s, s.eyeTo, s.lookTo, s.t), s.lookTo, C.ShortFov)
		aimCamera(dt, eyeAt, s.lookTo, fovAt, D79.takeCut())
	else
		if not s.mid then
			s.mid = { D79.monsterFrame(s, D79.arm(C.MidEye - C.MidLook), C.RevealFov, 0) }
		end
		local eyeAt, fovAt = D79.fit("Mid", D79.gagEye(s, s.mid[1], s.mid[2], s.t), s.mid[2], C.RevealFov)
		aimCamera(dt, eyeAt, s.mid[2], fovAt, D79.takeCut())
	end
	if s.t >= s.len then
		D79.reveal(s)
	end
end

-- Склейка из глаз (образец 58.9 с): чёрный кадр — сразу вид сбоку, проявление за Exit ступени.
function D79.cutToSide(s: any)
	if D79.view then
		D79.view:End()
		D79.view = nil
	end
	if s.trail then
		s.trail:Destroy()
		s.trail = nil
	end
	placeBall(CFrame.new(s.rest) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale)
	local tier = Show.Scene.Tiers[s.tier] or Show.Scene.Tiers.Common
	D79.Cues.Mark("Cut")
	D79.showSum() -- на бег глазами строка итога пряталась
	ThrowHud.Fade(1)
	D79.fadeIn(tier.Exit)
	D79.Grade.Tone(1) -- вид сбоку — в полном тоне ступени
	if not D79.beginArrive(s, tier) then
		D79.toReveal(s)
	end
end

-- Вид сбоку: монстр (в размере показа) добегает ArriveSteps шагов по той же линии, что бежал глазами, и тормозит
-- центром на Arrive.Gap своих ростов от Ловибума. false — модели нет или бег глазами не начинался.
function D79.beginArrive(s: any, tier: any): boolean
	local model = monster
	local dir = s.runDir
	if not (model and monsterInfo and dir) then
		return false
	end
	local A = D79.Eyes.Arrive
	local rig = D79.CreatureRigs[result.itemId]
	placeMonster(s.rest + C.Hidden, dir, 1) -- размер показа
	local _, size = (model :: Model):GetBoundingBox()
	local height = size.Y
	local speed = D79.Eyes.Speed * height / Show.MonsterHeight
	-- ArriveTime ступени — всё добегание вместе с торможением (обычная: 2 шага за ~0.6 с); без него — шаги по Eyes.Steps
	local brake = tier.ArriveBrake or A.Brake
	local runTime = if tier.ArriveTime then tier.ArriveTime - brake else tier.ArriveSteps / D79.Eyes.Steps
	local cadence = tier.ArriveSteps / runTime / D79.Eyes.Steps -- темп шагов относительно бега глазами
	local rigBall = LovibumModel.Types[ballKind]
	local ballHalf = (if rigBall then math.max(rigBall.Size.X, rigBall.Size.Z) else 1.3) * Show.LovibumScale / 2
	local halfLength = monsterInfo.width * monsterInfo.base / 2
	-- плита этажа выскочит под ним (радиус — как makePlate): ни монстр, ни плита не заходят на Ловибум
	local plateHalf = math.clamp(halfLength + 0.6, 1.6, 6)
	local gap = math.max(A.Gap * height, ballHalf + math.max(halfLength, plateHalf) + A.Clear)
	local stop = s.rest - dir * gap
	local from = stop - dir * (speed * runTime + speed * brake / 2)
	-- камера сбоку — со стороны трассы к бросающему (+Z), чуть впереди монстра; кадр — путь и Ловибум, к концу наезд
	local side = Vector3.new(-dir.Z, 0, dir.X)
	if side.Z < 0 then
		side = -side
	end
	local body = Vector3.new(halfLength * 2, height, halfLength * 2)
	local up = Vector3.new(0, height / 2, 0)
	local ballAt = s.rest + Vector3.new(0, ballHalf, 0)
	local ballBox = { CFrame.new(ballAt), Vector3.one * ballHalf * 2 }
	-- D80 п. 3: перед кадром — линия взгляда от камеры до монстра (в начале пути и в конце наезда) и до Ловибума;
	-- закрыта стеной или деревом — другая сторона (sign = −1), не помогает — выше (raise), на крайний случай — ближе
	local function build(sign: number, raise: number): { any }
		local toEye = (side * sign + dir * A.Ahead).Unit + Vector3.new(0, A.Up + raise, 0)
		local eyeFrom, lookFrom = frameBoxes(
			{ { CFrame.new(from + up), body }, { CFrame.new(stop + up), body }, ballBox },
			toEye,
			A.Fov,
			A.Share
		)
		local eyeTo, lookTo = frameBoxes({ { CFrame.new(stop + up), body }, ballBox }, toEye, A.Fov, A.Share)
		return {
			{ eye = eyeFrom, look = lookFrom, fov = A.Fov, targets = { from + up, ballAt } },
			{
				eye = eyeFrom:Lerp(eyeTo, A.Push),
				look = lookFrom:Lerp(lookTo, A.Push),
				fov = A.Fov,
				targets = { stop + up, ballAt },
			},
		}
	end
	local sign, _, views = D79.Sight.Choose(build, 1, D79.sightExclude())
	D79.arriveSign = sign
	D79.stopSteps()
	D79.steps = D79.CapturePov.Begin(model :: Model, rig, true)
	D79.steps.OnStep = D79.Grade.Footstep -- пульс краёв в такт шагам
	local joints = CaptureFx.Joints(model :: Model, result.itemId)
	-- застать на бегу: походка сразу в беге (веса и часы клипов — из бега глазами), без смешивания из покоя
	if joints.gait and s.gait then
		for name, w in s.gait.weight do
			joints.gait.weight[name] = w
			joints.gait.clock[name] = s.gait.clock[name]
		end
	end
	scene = {
		name = "Arrive",
		t = 0,
		rest = s.rest,
		tier = s.tier,
		from = from,
		stop = stop,
		dir = dir,
		speed = speed,
		runTime = runTime,
		brake = brake,
		joints = joints,
		rate = if rig and rig.Clips then D79.CapturePov.RunRate(rig) * cadence else nil,
		eyeFrom = views[1].eye,
		lookFrom = views[1].look,
		fovFrom = views[1].fov,
		eyeTo = views[2].eye,
		lookTo = views[2].look,
		fovTo = views[2].fov,
	}
	roll = 0
	STEPS.Arrive(0, scene)
	return true
end

-- Добегание: бег с постоянной скоростью runTime с, торможение brake с (скорость гаснет до нуля), затем — плита этажа и
-- прежний показ.
function STEPS.Arrive(dt: number, s: any)
	s.t += dt
	local placed: number
	local speedNow: number
	if s.t <= s.runTime then
		placed = s.speed * s.t
		speedNow = s.speed
	else
		local u = math.min((s.t - s.runTime) / s.brake, 1)
		placed = s.speed * s.runTime + s.speed * s.brake * (u - u * u / 2)
		speedNow = s.speed * (1 - u)
	end
	local at = s.from + s.dir * placed
	placeMonster(at, s.dir, 1)
	local share = speedNow / s.speed
	-- темп клипа гаснет вместе со скоростью; почти стоит — клип бега гаснет в покой
	local moving = share > 0.3
	s.joints:Run(s.t, dt, if moving then speedNow else 0, if s.rate then s.rate * math.max(share, 0.5) else nil)
	if D79.steps and moving then
		D79.steps:Camera(CFrame.lookAt(at, at + s.dir), s.joints.gait, s.t) -- только шаги: кадр не берём
	end
	local k = smooth(s.t / (s.runTime + s.brake))
	placeBall(CFrame.new(s.rest) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale)
	aimCamera(dt, s.eyeFrom:Lerp(s.eyeTo, k), s.lookFrom:Lerp(s.lookTo, k), mix(s.fovFrom, s.fovTo, k), true)
	if s.t >= s.runTime + s.brake then
		D79.toReveal(s, s.stop, s.joints)
	end
end

function STEPS.Pov(dt: number, s: any)
	s.t += dt
	local tier = Show.Scene.Tiers[s.tier] or Show.Scene.Tiers.Common
	local f = tier.Fade or D79.Eyes.Fade -- у обычной ступени вход короче (владелец 2026-12-02)
	local ground = D79.slideBall(s, s.t)
	local enter = tier.LandHold -- начало затемнения входа
	local runFrom = enter + f.Out + f.Hold -- в чёрном — уже глазами; выход из чёрного — первые Fade.In бега
	local runTo = runFrom + tier.Run
	if s.t < runFrom then
		eye.speed, look.speed = 5, 8
		aimCamera(dt, ground + C.SideEye, ground + C.SideLook, C.ChaseFov - 14)
		ThrowHud.Fade(smooth((s.t - enter) / f.Out))
		return
	end
	if not s.started then
		s.started = true
		D79.Cues.Mark("RunStart")
		ThrowHud.Flight(false) -- экран чистый (образец): ни зоны, ни строки итога
		ThrowHud.Sum(nil)
		ThrowHud.Speed(0)
		if s.trail then
			s.trail:Destroy()
			s.trail = nil
		end
		if not (monster and monsterInfo) then
			monsterInfo = makeCreature(result)
		end
		local model = monster
		local root = model and (model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart"))
		if not (model and root) then
			ThrowHud.Fade(0)
			D79.cutToSide(s) -- модели ещё нет: сразу прежний показ
			return
		end
		local rig = D79.CreatureRigs[result.itemId]
		D79.view = D79.CapturePov.Begin(model :: Model, rig)
		D79.view.OnStep = D79.Grade.Footstep -- пульс краёв в такт шагам
		local _, size = (model :: Model):GetBoundingBox()
		local rigBall = LovibumModel.Types[ballKind]
		local ballHeight = (if rigBall then rigBall.Size.Y else 1.3) * Show.LovibumScale
		-- скорость — по росту (Speed при росте Show.MonsterHeight); бег кончается, когда Ловибум — EndShare кадра
		local speed = D79.Eyes.Speed * size.Y / Show.MonsterHeight
		local stopAt = ballHeight / D79.Eyes.EndShare / (2 * math.tan(math.rad(D79.Eyes.FovTo) / 2))
		local away = Vector3.new(C.MonsterFrom.X, 0, C.MonsterFrom.Z).Unit -- откуда монстр выходит на виде сбоку
		local length = speed * tier.Run + stopAt
		local edge = FlightPath.Edge()
		if edge and math.abs(s.rest.X + away.X * length) > edge.halfX - D79.Eyes.WallGap then
			away = Vector3.new(-away.X, 0, away.Z) -- у стены каньона — с другой стороны
		end
		-- D101 шаг 10: в чёрном кадре игрок поворачивается к монстру, Ловибум в руках — между ними
		if D79.hands and D79.landAt then
			s.rest = D79.landAt + away * CannonShow.HoldReach
			D79.hands.rest = s.rest
			D79.hands.face = away
			D79.hands.faced = false
		end
		s.runFrom = s.rest + away * length
		s.runDir = -away
		s.runLength = speed * tier.Run
		s.speed = speed
		s.half = (root :: BasePart).Size.Y / 2
		s.ballHeight = ballHeight
		s.rig = rig
		s.gait = if rig and rig.Clips then D79.CreatureAnim.NewGait(0) else nil
		s.rate = if rig and rig.Clips then D79.CapturePov.RunRate(rig) else nil
	end
	local view = D79.view
	if not view then
		return
	end
	local r = math.clamp((s.t - runFrom) / tier.Run, 0, 1)
	local at = s.runFrom + s.runDir * (s.runLength * r)
	local up = Vector3.new(0, s.half, 0)
	local rootCf = CFrame.lookAt(at + up, at + up + s.runDir)
	if s.gait then
		D79.CreatureAnim.StepGait(s.gait, s.rig, "Flee", true, s.speed, dt, s.rate)
	end
	-- Ловибум — в середине кадра (у игрока в руках — выше земли)
	local target = ground + Vector3.new(0, s.ballHeight * 0.5, 0) + D79.ballLift(ground, Show.LovibumScale)
	local camera = workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable
	camera.CFrame = view:Camera(rootCf, s.gait, s.t, target) * D79.Grade.ShakeCFrame()
	camera.FieldOfView = mix(D79.Eyes.FovFrom, D79.Eyes.FovTo, smooth(r))
	-- тон экрана ступени — не раньше ToneFrom бега, к склейке — полный
	D79.Grade.Tone(smooth((r - tier.ToneFrom) / (1 - tier.ToneFrom)))
	if r >= tier.ToneFrom then
		D79.Cues.Mark("ToneStart") -- эпичная: нарастание — с тона
	end
	-- выход из чёрного в начале бега; в конце — склейка без затемнения (образец)
	if s.t < runFrom + f.In then
		ThrowHud.Fade(1 - smooth((s.t - runFrom) / f.In))
	end
	if s.t >= runTo then
		D79.cutToSide(s)
	end
end

-- Имя с пропусками: открыто share букв (в случайном порядке); пока share < 0 — ничего.
local function masked(s: any, share: number): string
	if share < 0 then
		return ""
	end
	local open: { [number]: boolean } = {}
	for i = 1, math.floor(#s.order * math.clamp(share, 0, 1) + 0.001) do
		open[s.order[i]] = true
	end
	local out = table.create(#s.letters)
	for i, ch in s.letters do
		out[i] = if ch == " " or open[i] then ch else "_"
	end
	return table.concat(out)
end

-- Раскрытие, как в записи: низкая дальняя камера медленно наезжает на Ловибум (сверху «1 из 1»), слева выходит
-- монстр, камера отходит на средний план, растёт «1 из N», имя открывается по буквам; в конце — «Удача!» и круг.
function STEPS.Approach(dt: number, s: any)
	s.t += dt
	local len = s.len or Show.Approach
	local k = math.clamp(s.t / len, 0, 1)
	if not s.len then -- прежний показ: сцена темнеет с наездом (D79 — тон ступени уже полный)
		D79.Grade.Mood(smooth(k / 0.25))
	end
	local rest = s.rest
	placeBall(CFrame.new(rest) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale)
	-- монстр выходит сразу (0…0.32), дальше стоит и слегка покачивается
	if not monsterInfo then -- модель монстра могла ещё не прийти с сервера
		monsterInfo = makeCreature(result)
		if monsterInfo then
			s.stop = fullStop(rest)
		end
	end
	local walk = if s.arrived then 1 else smooth(k / 0.32)
	local from = rest + C.MonsterFrom
	local at = from:Lerp(s.stop, walk)
	local hop = if s.arrived then 0 else math.abs(math.sin(walk * math.pi * C.Hops)) * 0.8 * (1 - walk * 0.5)
	if monsterInfo and not plate then
		makePlate()
	end
	if s.arrived then -- D79: монстр затормозил — плита выскакивает под ним и поднимает его
		local rise = backOut(s.t / Show.Scene.PlateRise)
		placePlate(s.stop, rise)
		hop += PLATE_HEIGHT * math.clamp(rise, 0, 1.2)
	else
		placePlate(s.stop, backOut((k - 0.12) / 0.16))
		hop += PLATE_HEIGHT * smooth((walk - 0.8) / 0.2) -- последним прыжком — на плиту
	end
	local idle = if walk >= 1 then math.sin(s.t * 3) * 0.06 else 0
	local scale0 = 1
	local settle = smooth((k - 0.3) / 0.15)
	local face = if walk < 1
		then s.stop - from
		else faceBetween(rest - s.stop, rest + C.MidEye * scale0 - s.stop, 0.65 * settle)
	if s.len then -- D79: на счёте смотрит на Ловибум; к камере повернётся в такте (голова и жест)
		face = rest - s.stop
	end
	placeMonster(at + Vector3.new(0, hop + math.max(0, idle), 0), face, 1)
	if s.joints then
		s.joints:Pose(s.t, if walk < 1 then 0.6 else 0.15)
	elseif monster then
		s.joints = CaptureFx.Joints(monster, if monsterBoss then nil else result.itemId)
	end
	-- камера: наезд (до 0.4), затем средний план
	local scale = 1
	if s.arrived then
		-- D79: монстр встал там, где затормозил, — кадр по габаритам (монстр, плита, Ловибум), с тех же сторон, что и
		-- прежний наезд и средний план; считается один раз на план (без дрожи от покачивания)
		-- (D80: сторона, подъём и предел вылета — D79.arm / D79.fit, выбраны при остановке)
		if k < 0.4 or s.len then -- D79: весь короткий счёт — наезд, средний план — с такта
			if not s.near then
				s.near = { frameBoxes(shotBoxes(true), D79.arm(C.NearEye - C.NearLook), C.RevealFov, 0.5) }
			end
			local eyeAt, fovAt = D79.fit("Near", s.near[1], s.near[2], C.RevealFov)
			aimCamera(dt, eyeAt, s.near[2], fovAt, D79.takeCut())
		else
			if not s.mid then
				s.mid = { frameBoxes(shotBoxes(true), D79.arm(C.MidEye - C.MidLook), C.RevealFov, 0.5) }
			end
			local eyeAt, fovAt = D79.fit("Mid", s.mid[1], s.mid[2], C.RevealFov)
			aimCamera(dt, eyeAt, s.mid[2], fovAt, D79.takeCut())
		end
	elseif k < 0.4 then
		local push = smooth(k / 0.4)
		aimCamera(dt, rest + C.NearEye * scale, rest + Vector3.new(0, 1, 0):Lerp(C.NearLook, push), C.RevealFov)
	else
		aimCamera(dt, rest + C.MidEye * scale, rest + C.MidLook, C.RevealFov)
	end
	-- «1 из N» растёт с выходом монстра до выпавшего; имя — по буквам с 0.4
	local grow = if k < 0.32 then mix(0.05, 0.3, k / 0.32) else mix(0.3, 1, smooth((k - 0.32) / 0.58))
	local n = math.max(1, math.floor(result.oneIn ^ grow + 0.5))
	local share = if k < 0.36 then -1 else (k - 0.4) / 0.5
	-- звук: с первой буквы — нарастание, его конец — на раскрытии (k = 1); смена цифр «1 из N» — мягкий щелчок
	-- (дизайнер 2026-11-30): чаще с ускорением счёта (не чаще Gap), выше к раскрытию; последняя цифра — «дзынь» в дорожке
	if share >= 0 and not s.riser then
		s.riser = true
		riser = soundFrom("Riser", SHOW_SOUND.Riser - (len - s.t))
	end
	-- щёлкают только видимые цифры («1 из N» — от Reveal.From); от первой видимой цифры к раскрытию щелчки чаще
	-- (промежуток GapFrom → GapTo) и выше тоном
	if n >= UITokens.Throw.Reveal.From and n > s.shown and k < 1 then
		s.clickFrom = s.clickFrom or k
		local u = math.clamp((k - s.clickFrom) / math.max(1e-3, 1 - s.clickFrom), 0, 1)
		local gap = COUNTER.GapFrom + (COUNTER.GapTo - COUNTER.GapFrom) * u
		if s.t - (s.clickAt or -1) >= gap then
			s.clickAt = s.t
			counterClick(u)
		end
	end
	ThrowHud.SetReveal(n, masked(s, share), n > s.shown)
	s.shown = n
	if not s.lucky and k > 0.9 and result.oneIn >= Show.LuckyFrom then
		s.lucky = true
		ThrowHud.Lucky()
		ring(s.stop, Color3.new(1, 1, 1), 1, 14, 0.6)
	end
	if k >= 1 then
		ThrowHud.SetReveal(result.oneIn, masked(s, 1), true)
		if s.len then
			D79.beginBeat(s, true, s.t)
		else
			beginCard(rest, s.stop, false, s.lucky)
			scene.joints = s.joints
		end
	end
end

local beginCapture: (s: any) -> ()
local beginBoss: (s: any) -> ()
local beamTexture: () -> any

-- Верх существа — вся модель, с усиками и антеннами (дизайнер 2026-11-30: усики заходили на «1 из N»), — ниже
-- нижнего края надписей сверху (ThrowHud.TopClear). Если с глаза eyeAt верх выше края, камера отходит назад по той же
-- линии шагами Epic.ClearStep (не больше Epic.ClearSteps); модель качается и облёт приближает — проверка каждый кадр.
local function clearTop(eyeAt: Vector3, lookAt: Vector3, fovDeg: number): Vector3
	local limit = ThrowHud.TopClear()
	if not limit or not monster then
		return eyeAt
	end
	local cf, size = (monster :: Model):GetBoundingBox()
	local half = size / 2
	local corners: { Vector3 } = {}
	for _, sx in { -1, 1 } do
		for _, sy in { -1, 1 } do
			for _, sz in { -1, 1 } do
				table.insert(corners, cf:PointToWorldSpace(Vector3.new(sx * half.X, sy * half.Y, sz * half.Z)))
			end
		end
	end
	local height = workspace.CurrentCamera.ViewportSize.Y
	local tanV = math.tan(math.rad(fovDeg) / 2)
	local arm = eyeAt - lookAt
	for _ = 1, Epic.ClearSteps do
		local view = CFrame.lookAt(lookAt + arm, lookAt)
		local top = math.huge
		for _, p in corners do
			local v = view:PointToObjectSpace(p)
			if v.Z < -0.1 then
				top = math.min(top, (0.5 - v.Y / -v.Z / tanV / 2) * height)
			end
		end
		if top >= limit then
			break
		end
		arm *= Epic.ClearStep
	end
	return lookAt + arm
end

-- Карточка: существо стоит на плите этажа, камера держит всё в средней половине кадра; затем втягивание.
function STEPS.Card(dt: number, s: any)
	s.t += dt
	local rest = s.rest
	placeBall(CFrame.new(rest) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale)
	if s.stop then
		if not monsterInfo then -- модель могла ещё не прийти с сервера
			monsterInfo = makeCreature(result)
		end
		if monsterInfo and not plate then
			makePlate()
		end
		local near = s.short -- обычный результат: существо выскакивает рядом и смотрит в камеру
		local grow = if near then math.max(0.05, backOut(s.t / 0.35)) else 1
		local face = if near
			then rest + D79.mirror(C.ShortEye) - s.stop
			else faceBetween(rest - s.stop, D79.mirror(C.CardEye), 0.65)
		local size = grow
		local lift = 0
		if s.arrived then -- D79: монстр добежал — стоит в полный рост, плита выскакивает под ним, он поворачивается к нам
			local since = (s.since or 0) + s.t
			grow = math.max(0.02, backOut(since / Show.Scene.PlateRise))
			size = 1
			local turn = smooth(since / Show.Scene.PlateRise)
			if s.gesture then -- после такта: голова у камеры, корпус довёрнут, жест закрывается
				lift, turn = s.gesture:Step(dt)
			end
			face = faceBetween(s.faceFrom, face, turn)
		end
		placePlate(s.stop, grow)
		local idle = math.max(0, math.sin(s.t * 3) * 0.06)
		placeMonster(s.stop + Vector3.new(0, PLATE_HEIGHT * math.min(grow, 1.2) + idle + lift, 0), face, size)
		if monster and not s.joints then
			s.joints = CaptureFx.Joints(monster, result.itemId)
		end
		if s.joints then
			s.joints.lively = not s.gesture or s.gesture:Over()
			s.joints:Pose((s.pose or 3) + s.t, 0.2)
		end
		if size * grow > 0.6 then
			D79.measure(s) -- без такта (прежний показ) — рамка монстра здесь
		end
		local camera = workspace.CurrentCamera
		if s.gesture and camera then
			s.gesture:Apply(camera.CFrame.Position)
		end
		local toEye = D79.arm(if near then C.ShortEye - C.ShortLook else C.CardEye - C.CardLook)
		local fovTo = if near then C.ShortFov else C.CardFov
		if size * grow > 0.6 then -- D92 п. 2: по габариту монстра и хода жеста, с наездом полного шоу
			s.eyeTo, s.lookTo = D79.monsterFrame(s, toEye, fovTo, if near then 0 else Epic.Closer)
		end
		if s.eyeTo then
			local eyeTo = s.eyeTo
			if not near then -- полное шоу: камера медленно облетает существо на Orbit° и чуть приближается
				local k = smooth(s.t / Show.Card)
				local arm = (s.eyeTo - s.lookTo) * (1 - Epic.Closer * k)
				eyeTo = s.lookTo + CFrame.Angles(0, math.rad(Epic.Orbit) * k, 0):VectorToWorldSpace(arm)
			end
			if s.viewAt then -- после такта камера жеста возвращается сбоку (s.eyeTo не трогаем — его берёт втягивание)
				eyeTo = D79.gagEye(s, eyeTo, s.lookTo, s.viewAt + s.t)
			end
			-- D80: не дальше предела вылета (крайний случай — ближе перед помехой, кадр шире FOV)
			local eyeAt, fovAt =
				D79.fit(if near then "Short" else "Card", clearTop(eyeTo, s.lookTo, fovTo), s.lookTo, fovTo)
			aimCamera(dt, eyeAt, s.lookTo, fovAt, D79.takeCut())
		end
	else
		aimCamera(dt, rest + C.SideEye, rest + C.SideLook, C.ChaseFov - 14)
	end
	local hold = s.hold or if s.fast then Show.Scene.Tiers.Common.Hold elseif s.short then Show.Quick else Show.Card
	if s.t >= hold then
		beginCapture(s)
	end
end

-- Лента энергии луча (своя текстура набора; нет — луч без текстуры).
function beamTexture(): any
	if CaptureVfx.Has("Beam") then
		return { id = CaptureVfx.Texture("Beam"), length = VfxConfig.Beam.Length, speed = VfxConfig.Beam.Speed }
	end
	return nil
end

-- Точка «внутри» Ловибума: туда влетает существо и оттуда бьёт луч.
local function coreOf(rest: Vector3): Vector3
	local rig = LovibumModel.Types[ballKind]
	return rest
		+ Vector3.new(0, (if rig then rig.Size.Y else 1.3) * Show.LovibumScale * 0.55, 0)
		+ D79.ballLift(rest, Show.LovibumScale)
end

-- Финальный рывок (общий для всех уровней): u 0…1. Сплющивание перед прыжком → отрыв и вытягивание вверх →
-- спираль к Ловибуму с вытягиванием вдоль пути и уменьшением. Модель «запекается» в начале (неравный масштаб).
local function pullIn(s: any, u: number)
	if not monster then
		return
	end
	if not s.baked then
		if s.joints then
			s.joints:Rest()
		end
		local cf, size = monster:GetBoundingBox()
		s.bakeCf = cf
		s.half = size.Y / 2
		s.baked = CaptureFx.Bake(monster, cf)
		CaptureVfx.Swirl(effects(), cf.Position, size.Y, glowOf(ballKind))
	end
	local base: CFrame = s.bakeCf
	local start = base.Position
	local core = s.core
	if u < 0.25 then -- присед: сплющило
		local q = math.sin(u / 0.25 * math.pi)
		local long, side = CaptureFx.Squash(1 - 0.32 * q)
		s.baked:Apply(base * CFrame.new(0, -s.half * (1 - long), 0), Vector3.new(side, long, side))
	elseif u < 0.5 then -- отрыв: вверх, вытянуло
		local v = easeOut((u - 0.25) / 0.25)
		local long, side = CaptureFx.Squash(mix(1, 1.4, v))
		local at = start + Vector3.new(0, 2.4 * v, 0) + (core - start) * 0.18 * v
		local yaw = if monsterBoss then 0 else v * 1.2
		s.baked:Apply(CFrame.new(at) * base.Rotation * CFrame.Angles(0, yaw, 0), Vector3.new(side, long, side))
	else -- спираль к Ловибуму
		local v = easeIn((u - 0.5) / 0.5)
		local lifted = start + Vector3.new(0, 2.4, 0) + (core - start) * 0.18
		local along = lifted:Lerp(core, v)
		local dir = core - along
		dir = if dir.Magnitude > 1e-3 then dir.Unit else Vector3.yAxis
		local right = dir:Cross(Vector3.yAxis)
		right = if right.Magnitude > 1e-3 then right.Unit else Vector3.xAxis
		local spin = v * math.pi * 5
		local radius = 1.8 * (1 - v)
		local swirl = (right * math.cos(spin) + right:Cross(dir) * math.sin(spin)) * radius
		local shrink = mix(1, 0.05, v)
		local long, side = CaptureFx.Squash(mix(1.4, 2.1, v))
		-- босс не вращается куклой (дизайнер 2026-11-29): корень качается не больше MaxRoot°, тянет его по спирали
		local frame = if monsterBoss
			then CFrame.new(along + swirl) * base.Rotation * CFrame.Angles(
				0,
				math.rad(BossAct.MaxRoot) * 0.8 * math.sin(spin),
				0
			)
			else CFrame.fromMatrix(along + swirl, right, dir) * CFrame.Angles(0, spin * 2, 0)
		s.baked:Apply(frame, Vector3.new(side, long, side) * shrink)
	end
end

-- Существо внутри: хлопок, Ловибум захлопывается, вспышка.
local function popIn(s: any, big: boolean, epic: boolean?)
	if monster then
		monster:Destroy()
		monster = nil
	end
	s.popped = true
	s.poppedAt = s.t
	for _, key in { "beam", "beam2", "beam3" } do
		if s[key] then
			s[key]:Destroy()
			s[key] = nil
		end
	end
	-- кадр не вымывается; D79 — хлопок не в плане вспышек ступени: импульс яркости и удар тряски по ступени
	D79.Grade.Flash("Snap", if epic then 0.5 elseif big then 0.8 else 0.6, 0.15)
	event("Pop", s.core, glowOf(ballKind), if big or epic then 1.6 else 1, true)
	if D79.Grade.Active() then
		D79.Grade.Trauma()
	else
		shake:Kick(Vector3.new(0, if big or epic then 26 else 10, 0))
	end
	stopLoop("Beam")
	sound("Pop")
	D79.Cues.Mark("Snap") -- хлопок (у эпичной — и фанфара этажа)
	if epic and result then
		-- захлоп редкого (владелец 2026-11-29): ударная волна по полу, кадр-удар (контрастный силуэт), взрыв частиц
		-- цвета редкости, короткая музыкальная фанфара
		local color = showColor(result)
		ring(s.rest + Vector3.new(0, 0.1, 0), color, 1, 18, 0.7)
		if not D79.Grade.LessFlashes() then -- кадр-удар — тоже вспышка: «меньше вспышек» его снимает
			table.insert(fx, CaptureEpic.ImpactFrame(color))
		end
		burst(s.core, color, 70, SPARKLES, 20, 1)
		soundLater("StingGold", SHOW_SOUND.Stagger)
	end
end

function beginCapture(s: any)
	-- D79 шаг 5 (сцена идёт — CaptureGrade): ступень первого акта задаёт втягивание (Resist — «редкое» с позами
	-- сопротивления, иначе обычное за Pull ступени), качания, щелчок и итог (Show.Scene.Tiers); прежний показ — по isFull
	local stage = if D79.Grade.Active() then Show.Scene.Tiers[D79.Grade.Tier() or ""] else nil
	local resist = if stage then stage.Resist == true else isFull(result)
	local tier = if resist then "Rare" else "Normal"
	local stop = s.stop or (s.rest + Vector3.new(3, 0, 0.4))
	scene = {
		name = "Capture",
		t = 0,
		tier = tier,
		rest = s.rest,
		ground = stop,
		gesture = s.gesture, -- голова у камеры после такта: втягивание возвращает её за Gesture.Release
		from = stop + Vector3.new(0, if plate then PLATE_HEIGHT else 0, 0),
		core = coreOf(s.rest),
		beam = CaptureFx.Beam(effects(), glowOf(ballKind), beamTexture()),
		glow = CaptureVfx.Glow(effects(), glowOf(ballKind)),
		joints = s.joints,
		near = s.short,
		eyeTo = s.eyeTo,
		lookTo = s.lookTo,
		popped = false,
		dust = 0,
		stage = stage, -- ступень D79 (nil — прежний показ: длина Capture[tier], качания только у «редкого»)
	}
	if tier == "Rare" and monster then -- цвета существа не гаснут: только цветной контур
		scene.outline = CaptureFx.Outline(monster, showColor(result))
		scene.furrows = CaptureFx.Furrows(effects(), plateRadius, Color3.fromRGB(70, 58, 48))
		-- Ловибум раскрывается со светом изнутри, за ним — воронка
		CaptureVfx.Swirl(effects(), scene.core + Vector3.new(0, 0.4, -1.2), 4, glowOf(ballKind))
	end
	if ball then
		LovibumModel.SetLight(ball, 9, 0.9) -- в упор яркий свет засвечивает существо
	end
	startLoop("Beam")
	D79.Cues.Mark("CaptureStart")
end

-- Сила, с которой рвётся существо, и где оно: p — доля пути к Ловибуму (0 — на месте), lift — над землёй, стад;
-- lean — насколько откинулось назад, от Ловибума (1 — на Capture.Lean градусов); face — куда смотрит (иначе
-- между Ловибумом и камерой).
local function struggle(s: any, effort: number, p: number, lift: number, lean: number, face: Vector3?)
	local from: Vector3 = s.from
	local at = from:Lerp(s.core - Vector3.new(0, 1, 0), p) + Vector3.new(0, lift, 0)
	local k = if monsterBoss then mix(1, 0.62, p) else mix(1, 0.7, p)
	local toBall = s.rest - from
	local flat = Vector3.new(toBall.X, 0, toBall.Z)
	local axis = if flat.Magnitude > 1e-3 then Vector3.new(0, 1, 0):Cross(flat.Unit) else Vector3.xAxis
	local leanDeg = Capture.Lean * lean
	local shiver = 4 * effort
	if monsterBoss then -- корень босса — не больше MaxRoot° вместе с дрожью
		shiver = math.min(shiver, 5)
		leanDeg = math.clamp(leanDeg, -(BossAct.MaxRoot - shiver), BossAct.MaxRoot - shiver)
	end
	placeMonster(
		at,
		face or faceBetween(toBall, D79.mirror(C.CaptureEye), 0.5),
		k,
		CFrame.Angles(0, 0, math.rad(shiver) * math.sin(s.t * 23)),
		CFrame.fromAxisAngle(axis, -math.rad(leanDeg))
	)
	if s.joints then
		s.joints:Pose(s.t, effort)
	end
	local camera = workspace.CurrentCamera
	if s.gesture and camera then
		s.gesture:Apply(camera.CFrame.Position, 1 - smooth(s.t / Show.Scene.Gesture.Release))
	end
	s.at = at
	return at
end

-- Луч от ядра Ловибума к существу: кончается у его края, а не в середине (не засвечивает существо).
local function beamTo(s: any, beam: any, width: number, alpha: number, swing: number?)
	if not beam or not monster then
		return
	end
	local cf, size = monster:GetBoundingBox()
	local centre = cf.Position
	local toCore = s.core - centre
	local edge = if toCore.Magnitude > 1e-3 then toCore.Unit * math.min(size.X, size.Z) * 0.45 else Vector3.zero
	local sideways = if swing then Vector3.new(0, swing, 0) else Vector3.zero
	beam:Set(s.core + sideways * 0.3, centre + edge + sideways, width, alpha)
end

-- Качания закрытого Ловибума (пауза — качание), после последнего — щелчок и искры. after — с хлопка; stage — ступень
-- D79 (Wobbles качаний по WobblePause + WobbleRock), без неё — 3 качания Show.Capture. Наклон, рад.
local function wobble(s: any, after: number, stage: any?): number
	local count = if stage then stage.Wobbles else 3
	local pause = if stage then stage.WobblePause else Capture.Pause
	local rock = if stage then stage.WobbleRock else Capture.Rock
	local n, q, click = D79.CaptureScene.Rock(after, count, pause, rock)
	local tilt = 0
	if n > 0 then
		tilt = math.rad(Capture.Tilt) * math.sin(q * math.pi * 2)
		if (s.rocked or 0) < n then
			s.rocked = n
			sound("Wobble")
			D79.Cues.Mark("Wobble" .. n)
		end
	end
	if click and not s.clicked then
		s.clicked = true
		s.clickedAt = s.t
		-- D79: вспышка щелчка по плану ступени, удар тряски, остановка кадра (Tiers[*].HitStop) и сплющивание
		-- Ловибума (Scene.Squash, в настоящем времени — и в остановке кадра)
		D79.Grade.Flash("Click", 0.5, 0.15)
		D79.Grade.Trauma()
		D79.Grade.Mark("Click")
		if D79.Grade.Active() then
			s.squashAt = clock
		end
		event("Click", s.core, Color3.fromRGB(255, 220, 90))
		sound("Click")
		D79.Cues.Mark("Click")
		if (s.tier == "Rare" or s.name == "Boss") and result then
			local color = if s.name == "Boss" then UITokens.Throw.BossGlow else showColor(result)
			table.insert(
				fx,
				CaptureEpic.Confetti(
					effects(),
					s.core + Vector3.new(0, 0.6, 0),
					{ color, Color3.new(1, 1, 1), color:Lerp(Color3.new(1, 0.85, 0.3), 0.5) },
					Epic.Confetti,
					s.rest.Y
				)
			)
		end
	end
	return tilt
end

local function endCapture(s: any)
	if result and result.boss then
		beginBoss(s)
	else
		D79.Cues.Mark("End")
		-- Ловибум досплющивается и под затемнением (D79: итог после щелчка короче возврата сплющивания)
		scene = { name = "Fade", t = 0, rest = if s.squashAt then s.rest else nil, squashAt = s.squashAt }
	end
end

-- Позы сопротивления редкого (lean — откинулось назад, доля Capture.Lean; p — доля пути к Ловибуму; arms, head,
-- legs — градусы жеста; sound — звук рывка в позу; sparks — искры из-под лап; furrows — борозды).
local POSE0 = { lean = 0.4, p = 0, arms = 0, head = 0, legs = 0 }
local POSES = {
	{ lean = 1.35, p = 0.03, arms = 130, head = 25, legs = 15, sound = "Yank" }, -- откинулось назад
	{ lean = 0.75, p = 0.09, arms = 45, head = -5, legs = 35, sound = "Skid", sparks = true, furrows = true }, -- упёрлось
	{ lean = -0.35, p = 0.15, arms = -45, head = -18, legs = -20, sound = "Scratch", furrows = true }, -- вцепилось в пол
}

-- Втягивание: обычное — луч, присед, отрыв, спираль, хлопок; редкое — упирается (откинулось назад, 3 рывка к
-- Ловибуму со скольжением, пылью и бороздами), рывок внутрь, хлопок, 3 качания и щелчок.
function STEPS.Capture(dt: number, s: any)
	s.t += dt
	local t = s.t
	local rest = s.rest
	local open = if s.popped then math.max(0, 1 - (t - s.poppedAt) / 0.12) else backOut(t / 0.2)
	local tilt = 0
	local beamWidth, beamAlpha = 0.55, 0
	local stage = s.stage
	if s.tier == "Normal" then
		-- луч → присед, отрыв, спираль (0.2…1.35) → хлопок → Ловибум подпрыгивает и замирает; D79 (stage) — за Pull
		-- ступени (луч держит PullLead доли), после хлопка — качания ступени и щелчок
		local pull0, pull1 = 0.2, 1.35
		if stage then
			pull0, pull1 = stage.Pull * Show.Scene.PullLead, stage.Pull
		end
		if not s.popped then
			if t < pull0 then
				struggle(s, 0.5, 0, 0, 0)
			else
				pullIn(s, (t - pull0) / (pull1 - pull0))
				beamWidth = mix(0.55, 0.9, (t - pull0) / (pull1 - pull0))
			end
			if t >= pull1 then
				popIn(s, false)
			end
		elseif stage then
			tilt = wobble(s, t - s.poppedAt, stage)
		end
	else -- Rare
		local fight0 = Capture.Brace
		local pull0 = fight0 + Capture.Jerks * Capture.Jerk
		local pull1 = pull0 + Capture.Pull
		if not s.popped then
			if t < fight0 then
				struggle(s, 0.6, 0, 0, smooth(t / fight0))
			elseif t < pull0 then
				-- три позы сопротивления (владелец 2026-11-29): откинулось назад → упёрлось ногами (искры, борозды) →
				-- вцепилось в пол; каждая: замах против движения, рывок в позу, фиксация 0.15 с, пружинящая доводка;
				-- на рывке — толчок камеры и свой звук
				local i = math.floor((t - fight0) / Capture.Jerk)
				local v = (t - fight0 - i * Capture.Jerk) / Capture.Jerk
				local pz = POSES[i + 1]
				local prev = POSES[i] or POSE0
				local a = Epic.PoseIn / Capture.Jerk
				local b = (Epic.PoseIn + Epic.PoseAct) / Capture.Jerk
				local c = (Epic.PoseIn + Epic.PoseAct + Epic.PoseHold) / Capture.Jerk
				local w
				if v < a then
					w = -0.18 * smooth(v / a) -- замах: чуть против движения
				elseif v < b then
					w = mix(-0.18, 1, easeOut((v - a) / (b - a))) -- рывок в позу
				else
					w = 1
				end
				local settle = if v > c
					then math.sin((v - c) / (1 - c) * math.pi * 2) * 0.08 * (1 - (v - c) / (1 - c))
					else 0
				local lean = mix(prev.lean, pz.lean, w) + settle
				local p = mix(prev.p, pz.p, math.max(0, w))
				if v >= a and s.posed ~= i then
					s.posed = i
					sound(pz.sound)
					if not s.close and monster then
						-- на ударе первой позы — ближний план: существо Epic.Share высоты кадра до захлопа
						s.close = true
						local cf, size = visibleBox(monster)
						s.eyeTo, s.lookTo = frameBoxes(
							{ { cf, size } },
							D79.arm(C.CaptureEye - C.CaptureLook),
							C.CaptureFov,
							Epic.Share
						)
					end
					-- «меньше тряски» (D79) — толчки слабее: × ShakeScale в aimCamera
					shake:Kick(Vector3.new(0, 8 + 4 * i, 0))
					kick(0, 5 + i)
					ThrowHud.Speed(VfxConfig.Speed.Yank)
				end
				if v >= a and v < b then
					ThrowHud.Speed(VfxConfig.Speed.Yank * (1 - (v - a) / (b - a)))
				end
				local effort = if v >= b and v < c then 0.35 else 1.1 -- в фиксации поза читается
				local at = struggle(s, effort, p, 0, lean)
				if monster then
					CaptureFx.Gesture(monster, {
						arms = mix(prev.arms, pz.arms, w),
						head = mix(prev.head, pz.head, w),
						legs = mix(prev.legs, pz.legs, w),
					}, false)
				end
				if s.furrows and pz.furrows then
					s.furrows:Grow(s.from - Vector3.new(0, PLATE_HEIGHT - 0.05, 0), at)
				end
				s.dust -= dt
				if v >= a and v < c and s.dust <= 0 then -- из-под лап: искры (упёрлось) или пыль
					s.dust = 0.05
					if pz.sparks then
						burst(at + Vector3.new(0, 0.15, 0), Color3.fromRGB(255, 190, 90), 10, SPARKLES, 9, 0.45)
					else
						event("Dust", at + Vector3.new(0, 0.2, 0), Color3.fromRGB(235, 225, 205))
					end
				end
				beamWidth = 0.6 + 0.2 * math.sin(t * 31)
			else
				pullIn(s, (t - pull0) / (pull1 - pull0))
				s.push = smooth((t - pull0) / (pull1 - pull0)) -- наезд камеры со сменой угла
				beamWidth = 0.95
				-- замедление 0.4 с перед захлопом — только прежний показ (D79: одно замедление на сцену, на раскрытии)
				if not s.slowed and not D79.Grade.Active() and t >= pull1 - Epic.Slow * VfxConfig.Post.Slow.Scale then
					s.slowed = true
					D79.Grade.Slow(VfxConfig.Post.Slow.Scale, Epic.Slow)
				end
			end
			if t >= pull1 then
				popIn(s, false, true)
			end
		else
			tilt = wobble(s, t - s.poppedAt, stage)
		end
	end
	beamTo(s, s.beam, beamWidth, beamAlpha)
	if s.glow then -- мягкое свечение Ловибума: ярче, пока тянет
		local rig = LovibumModel.Types[ballKind]
		local h = (if rig then rig.Size.Y else 1.3) * Show.LovibumScale
		s.glow:Set(s.core, h * VfxConfig.Glow.Ball, if s.popped then 0.4 else 0.8)
	end
	-- Ловибум: раскрыт, пока тянет; после хлопка — закрыт и качается
	local hop = if s.popped then math.abs(math.sin(math.min(1, (t - s.poppedAt) / 0.35) * math.pi)) * 0.6 else 0
	placeBall(
		CFrame.new(rest + Vector3.new(0, hop, 0)) * CFrame.Angles(0, math.pi, tilt),
		open,
		Show.LovibumScale * (if s.popped then 1 else 1.08),
		D79.squash(s)
	)
	-- камера: обычное — как на карточке; редкое — всё в кадре по габаритам, после хлопка — стоит (D80: сторона,
	-- подъём и предел вылета — D79.arm / D79.fit, выбраны при остановке монстра)
	if s.near or s.tier == "Normal" then
		if s.eyeTo then
			local eyeAt, fovAt = D79.fit(if s.near then "Short" else "Card", s.eyeTo, s.lookTo, C.ShortFov)
			aimCamera(dt, eyeAt, s.lookTo, fovAt)
		else
			aimCamera(dt, rest + D79.mirror(C.ShortEye), rest + D79.mirror(C.ShortLook), C.ShortFov)
		end
	else
		if not s.popped and monster and not s.baked and not s.close then
			s.eyeTo, s.lookTo = frameBoxes(shotBoxes(true), D79.arm(C.CaptureEye - C.CaptureLook), C.CaptureFov, 0.46)
		end
		if s.popped and s.close and ball and not s.ballShot then
			-- захлоп (удар звука) — план на Ловибум: после ближнего плана существа он был у края кадра
			s.ballShot = true
			s.push = 0
			local cf, size = (ball :: Model):GetBoundingBox()
			s.eyeTo, s.lookTo =
				frameBoxes({ { cf, size } }, D79.arm(C.CaptureEye - C.CaptureLook), C.CaptureFov, Epic.BallShare)
		end
		if s.eyeTo then
			local eyeTo = s.eyeTo
			local push = s.push or 0
			if push > 0 then
				local arm = (s.eyeTo - s.lookTo) * (1 - Epic.Push * push)
				eyeTo = s.lookTo + CFrame.Angles(0, math.rad(Epic.PushTurn) * push, 0):VectorToWorldSpace(arm)
			end
			local eyeAt, fovAt = D79.fit("Capture", eyeTo, s.lookTo, C.CaptureFov)
			aimCamera(dt, eyeAt, s.lookTo, fovAt)
		end
	end
	-- D79: итог After ступени после щелчка (метка End); прежний показ — по длине Capture[tier]
	local done = if stage then s.clicked == true and t >= s.clickedAt + stage.After else t >= Capture[s.tier]
	if done then
		endCapture(s)
	end
end

-- ── второй акт: босс ────────────────────────────────────────────────────────────────────────────────────────────────
-- Времена второго акта (секунды от его начала).
local function bossTimes(): any
	local fall = BossAct.Pause + BossAct.Dim
	local land = fall + BossAct.Fall
	local fight = land + BossAct.Roar
	local tries = BossAct.Tries
	local try2 = fight + tries[1]
	local try3 = try2 + tries[2]
	return { fall = fall, land = land, fight = fight, try2 = try2, try3 = try3, done = try3 + tries[3] }
end

-- Верх экрана во втором акте: «БОСС ЗОНЫ», имя босса, «1 из N» по шансу босса.
local function bossSpec(final: boolean): any
	local T = UITokens.Throw
	local def = BossModels[result.boss]
	local name = Loc.Tr(if def then def.name else "Boss")
	return {
		kicker = "ZONE BOSS",
		header = TextCase.Upper(name),
		headerTone = T.Boss,
		headerSize = T.Header.Boss,
		pills = {},
		name = if final then name else "",
		income = if not final
			then nil
			elseif result.bossPrice then Loc.Text(Loc.Msg("Throw.BossSold", NumberFormat.Short(result.bossPrice)))
			else "→ to the museum roof",
		coin = false,
		rays = T.BossGlow,
	}
end

-- Бой с Junkyard Dog (World/BossFight, D139) вместо второго акта. false — боя нет (решил сервер) или он не собрался: идёт
-- прежний второй акт.
function D79.beginFight(s: any): boolean
	if not (result.bossFight == true and monster and monsterBoss) then
		return false -- monsterBoss: нет копии в BossPreviews — в monster всё ещё обычный монстр
	end
	local plot = myPlot()
	local ok, began = pcall(D79.BossFight.Begin, {
		folder = effects(),
		model = monster,
		character = player.Character,
		pose = pose,
		feet = D79.landAt or s.rest,
		-- не placeBall: он сдвигает Ловибум в ладони настоящего персонажа, а бой идёт в другой точке
		ball = function(cf, open, scale)
			if ball then
				LovibumModel.Place(ball, cf, open, scale)
			end
		end,
		light = function(range, brightness)
			if ball then
				LovibumModel.SetLight(ball, range, brightness)
			end
		end,
		sound = sound,
		track = function()
			return trackSound
		end,
		title = function(final)
			local spec = bossSpec(final)
			local kicker = Loc.Tr(spec.kicker)
			local chance = ThrowRules.OneIn(ThrowRules.BossChance(result and result.stage))
			local oneOf = Loc.Text(Loc.Msg("Throw.OneOf", chance))
			if final then
				local income = if result.bossPrice then spec.income else Loc.Tr(spec.income)
				ThrowHud.FightCard(UITokens.Throw.CardFight, { spec.header, kicker .. " · " .. oneOf, income })
			else
				ThrowHud.FightCard(UITokens.Throw.TitleFight, { kicker, spec.header, oneOf })
			end
		end,
		place = function()
			return D79.museum(plot)
		end,
		leave = function(strikeAt)
			Remotes.Get(Remotes.Names.ThrowAction):FireServer("Clouds", strikeAt)
		end,
		arrive = function()
			if pose then -- у музея персонаж стоит как обычно: поза и Ловибум показа остались в бою
				pose:Stop()
				pose = nil
			end
			if ball then
				ball.Parent = nil
			end
		end,
		grade = D79.Grade,
		hud = ThrowHud,
	})
	if not (ok and began) then
		warn("[BossFight] не собрался: " .. tostring(began)) -- причина — в журнал
		D79.clearFight()
		if D79.Grade.Active() then -- Begin мог успеть включить вид BossFight: прежнему акту — его тон, вспышки и тряска
			D79.Grade.Begin(D79.CaptureScene.BossTier, UITokens.Throw.BossGlow)
		end
		return false
	end
	D79.Cues.Clear() -- подсказки первого акта: затухают; без этого Cues.Mutes глушит Pop и Wobble
	playTrack("ShowBossDog")
	ThrowHud.FlashTone = UITokens.Throw.BossGlow -- затемнение в конце — цветом босса, как у прежних актов
	local own = { name = "Boss", fight = true, t = 0 } -- имя "Boss" не менять: по нему останавливает DevShowFreeze
	scene = own
	-- гроза на весь сервер (D140): у остальных — с этого мига, у бросившего её часы — часы боя
	D79.Storm.Fight({
		time = function()
			return own.t
		end,
		track = function()
			return trackSound
		end,
	})
	Remotes.Get(Remotes.Names.ThrowAction):FireServer("Fight", workspace:GetServerTimeNow())
	return true
end

-- Бой не собрался или упал, а сервер держит показ по его длине (D128): карточка стоит до ready, потом обычный конец.
-- Настоящий бой длиннее ready — в нём ждать нечего.
function D79.early(): boolean
	local till = result and result.ready
	return type(till) == "number" and workspace:GetServerTimeNow() < till
end

-- Подписи второго акта столбцом сбоку (ThrowHud.BossSide, D142 п. 17): имя, «1 of N», лучи; final — карточка после
-- поимки, с «→ to the museum roof».
function D79.bossTitle(final: boolean)
	local spec = bossSpec(final)
	spec.name = "" -- имя босса — в заголовке столбца
	spec.headerSize = UITokens.Throw.BossSide.HeaderSize
	ThrowHud.SetReveal(ThrowRules.OneIn(ThrowRules.BossChance(result and result.stage)), "", not final)
	ThrowHud.Card(spec)
	ThrowHud.CardDetails(final)
end

-- Новая сцена босса «Гроза босса» (World/BossScene, D138): модель и руки — отсюда, звук и надписи показа — функциями.
-- false — сцена выключена или нет модели: идёт прежняя.
function D79.beginStorm(s: any): boolean
	if not (monster and D79.BossScene.Wanted(result.boss)) then
		return false
	end
	local rest = s.rest
	local rig = LovibumModel.Types[ballKind]
	local now = {
		name = "Boss",
		storm = true,
		t = 0,
		rest = rest,
		half = (if rig then rig.Size.Y else 1.3) * Show.LovibumScale / 2,
		core = coreOf(rest),
		popped = false,
		squashAt = s.squashAt,
	}
	scene = now
	ThrowHud.FlashTone = UITokens.Throw.BossGlow
	D79.BossScene.Begin({
		folder = effects(),
		model = monster,
		character = player.Character,
		root = (rootOf()),
		pose = pose,
		feet = D79.landAt or rest,
		body = D79.bodyScale(),
		ballColor = glowOf(ballKind),
		beamTexture = beamTexture(),
		core = function()
			return coreOf(rest)
		end,
		ball = function(cf, open, glow)
			placeBall(cf, open, Show.LovibumScale * (1 + 0.06 * glow), D79.squash(now))
			if ball then
				LovibumModel.SetLight(ball, 6 + 3 * glow, 0.6 + 0.8 * glow)
			end
		end,
		pop = function()
			now.core = coreOf(rest)
			popIn(now, true)
		end,
		wobble = function(after)
			now.core = coreOf(rest)
			-- 3 качания укладываются в CaughtHold с, как в прежней сцене
			return wobble(now, after * 3 * (Capture.Pause + Capture.Rock) / BossAct.CaughtHold)
		end,
		sound = sound,
		soundLater = function(key, steps)
			soundLater(key, SHOW_SOUND.Stagger * steps)
		end,
		startLoop = startLoop,
		rumble = function(on)
			if on then
				rumble = soundFrom("Rumble", 0)
			else
				fadeRumble(0.3)
			end
		end,
		title = D79.bossTitle,
		clearTitle = function()
			ThrowHud.Card(nil)
			ThrowHud.SetReveal(1, "", false)
		end,
		music = function()
			MusicController.Play("Lobby", GameConfig.Sounds.MusicFade.Back)
		end,
		later = function(step)
			table.insert(fx, step)
		end,
		group = showGroup("Показ"),
		grade = D79.Grade,
		cues = D79.Cues,
		hud = ThrowHud,
	})
	return true
end

function beginBoss(s: any)
	D79.sight = nil -- поправка кадров первого акта (D80) боссу не нужна: у второго акта свои планы
	CaptureVfx.Decide() -- полная или лёгкая версия — одна на весь акт
	if D79.Grade.Active() then -- D79: второй акт — ступень «Босс» (тон, края, план вспышек, тряска), цвет босса
		D79.Grade.Begin(D79.CaptureScene.BossTier, UITokens.Throw.BossGlow)
	end
	if s.beam then
		s.beam:Destroy()
		s.beam = nil
	end
	if s.furrows then
		s.furrows:Destroy()
	end
	if plate then
		plate:Destroy()
		plate = nil
	end
	-- лучи и столб света первого акта не остаются за боссом
	for _, d in effects():GetChildren() do
		if d.Name == "Rays" or d.Name == "Pillar" or d.Name == "FxGlow" then
			d:Destroy()
		end
	end
	ThrowHud.Card(nil)
	ThrowHud.SetReveal(1, "", false)
	ThrowHud.CardDetails(true)
	ThrowHud.Caught(false)
	ThrowHud.Sum(nil) -- верх экрана — боссу
	monsterInfo = makeBoss(result.boss)
	if D79.beginFight(s) then -- до дорожки: не собрался — прежний второй акт идёт под свой звук
		return
	end
	playTrack("ShowBoss") -- второй акт — своя дорожка с его начала
	if D79.Cues.Active() then -- D79: подсказки ступени «Босс» (джингл после «ПОЙМАН!»); джингл первого акта затухает
		D79.Cues.Begin(D79.CaptureScene.BossTier)
		D79.Cues.Mark("Start")
	end
	if D79.beginStorm(s) then
		return
	end
	ThrowHud.BossSide(true) -- морда открыта на всех планах (D142 п. 17); на прежнее место — restore()
	local rest = s.rest
	-- кадр: низкий ракурс, три четверти спереди; босс — около Share высоты кадра, Ловибум на переднем плане
	local tanV = math.tan(math.rad(BossAct.Fov) / 2)
	local d = BossAct.Height / (2 * BossAct.Share * tanV)
	-- Ловибум — справа на переднем плане, не перед боссом
	local eyeAt = rest + Vector3.new(-1.5, 1.3, BossAct.Behind)
	local land = rest + Vector3.new(-6.5, 0, -(d - BossAct.Behind))
	local toEye = Vector3.new(eyeAt.X - land.X, 0, eyeAt.Z - land.Z).Unit
	-- скелеты боссов смотрят в +Z (существа — в −Z): лицом к камере — обратное направление
	local face = -CFrame.fromAxisAngle(Vector3.yAxis, math.rad(28)):VectorToWorldSpace(toEye)
	scene = {
		name = "Boss",
		t = 0,
		rest = rest,
		core = coreOf(rest),
		land = land,
		from = land,
		face = face,
		eyeAt = eyeAt,
		lookAt = land + Vector3.new(0, BossAct.Height * 0.62, 0),
		times = bossTimes(),
		cracks = if CaptureVfx.Has("Cracks")
			then CaptureVfx.Cracks(effects(), Color3.fromRGB(255, 240, 170))
			else CaptureFx.Cracks(effects(), Color3.fromRGB(255, 240, 170)),
		furrows = nil,
		beam = nil,
		beam2 = nil,
		joints = nil,
		popped = false,
		dust = 0,
		squashAt = s.squashAt, -- сплющивание щелчка первого акта договаривается (без скачка размера)
	}
	placeMonster(rest + C.Hidden, face, 1)
	if monster then
		scene.outline = CaptureFx.Outline(monster, UITokens.Throw.BossGlow)
	end
	-- прибытие (владелец 2026-11-29): трещины расползаются по полу там, куда упадёт босс; вспышки — цветом босса
	ThrowHud.FlashTone = UITokens.Throw.BossGlow
	scene.floorCracks = CaptureEpic.FloorCracks(effects(), land, UITokens.Throw.BossGlow, BossAct.Width * 0.55)
end

-- Голова босса: деталь Head (иначе — верх рамки).
local function headPos(s: any): (Vector3, number)
	if monster then
		if not s.head or not s.head.Parent then
			s.head = nil
			for _, d in monster:GetDescendants() do
				if d.Name == "Head" and d:IsA("BasePart") then
					s.head = d
					break
				end
			end
		end
		local head = s.head
		if head and head:IsA("BasePart") then
			-- размер головы — по высоте (ширину дают уши — кадр широкий, они помещаются)
			return head.Position, math.max(head.Size.Y, BossAct.Height * 0.25)
		end
		local cf, size = monster:GetBoundingBox()
		return cf.Position + Vector3.new(0, size.Y * 0.3, 0), BossAct.Height * 0.3
	end
	return s.lookAt, BossAct.Height * 0.3
end

-- Сменить план камеры второго акта — только на ударе звука и не раньше MinHold с от прошлой смены (иначе план ждёт
-- следующего удара). Средний и близкий планы и крупный план морды считаются в момент смены и дальше едут за боссом.
local function hitShot(s: any, name: string)
	if s.t - (s.shotAt or 0) < BossAct.MinHold then
		s.shotNext = name
		return
	end
	s.shotNext = nil
	if name == s.shot then
		return
	end
	s.shot, s.shotAt, s.cut = name, s.t, true
	local head, span = headPos(s)
	local anchor = s.at or s.land
	s.shotScale = if monster then monster:GetScale() else 1
	s.headF = head
	if name == "face" then
		-- спереди лица: скелеты боссов смотрят в +Z, то есть против s.face; камера повёрнута от взгляда на FaceTurn°
		-- к прежней стороне (угол взгляда и камеры < 45°), чуть ниже глаз, голова целиком в кадре
		local fwd = Vector3.new(-s.face.X, 0, -s.face.Z).Unit
		local side = Vector3.new(s.eyeAt.X - head.X, 0, s.eyeAt.Z - head.Z)
		local turn = if fwd:Cross(side).Y >= 0 then BossAct.FaceTurn else -BossAct.FaceTurn
		local dir = CFrame.fromAxisAngle(Vector3.yAxis, math.rad(turn)):VectorToWorldSpace(fwd)
		local dist = span / (BossAct.FaceShare * 2 * math.tan(math.rad(BossAct.Fov) / 2))
		-- смотрим чуть выше середины головы (корона и уши — в кадре); всё — от головы (сглаженной), камера едет с ней
		s.shotEye = dir * dist - Vector3.new(0, span * BossAct.FaceLow, 0)
		s.shotLook = Vector3.new(0, span * BossAct.FaceUp, 0)
	elseif name == "medium" or name == "close" then
		local plan = BossAct.Plans[if name == "medium" then 2 else 3]
		local toEye = s.eyeAt - head
		local dist = math.max(toEye.Magnitude * (1 - 0.6 * plan), BossAct.Height * BossAct.MinFace)
		local eyeTo = head + toEye.Unit * dist
		-- не снизу: камера не ниже MidLow голов под головой (дизайнер 2026-11-29: «затылок и бок снизу»)
		eyeTo = Vector3.new(eyeTo.X, math.max(eyeTo.Y, head.Y - span * BossAct.MidLow), eyeTo.Z)
		s.shotEye = eyeTo - anchor
		s.shotLook = s.lookAt:Lerp(head, plan) - anchor
	end
end

-- Куда смотрит камера в нынешнем плане; true — план едет за боссом жёстко (без отставания пружин: голова не уходит
-- из кадра). Крупный план — от головы (сглажена: дрожь суставов не трясёт кадр), средний и близкий — от корня;
-- босса при втягивании уменьшает — расстояния уменьшаются с ним. Камера не ниже пола трассы.
local function shotFrame(s: any, dt: number): (Vector3, Vector3, boolean)
	local name = s.shot or "wide"
	local eyeTo, lookTo, rigid = s.eyeAt, s.lookAt, false
	if name == "face" or name == "medium" or name == "close" then
		local r = if monster and s.shotScale and s.shotScale > 0 then monster:GetScale() / s.shotScale else 1
		local anchor
		if name == "face" then
			local head = headPos(s)
			s.headF = (s.headF or head):Lerp(head, 1 - math.exp(-dt * 12))
			anchor = s.headF
		else
			anchor = s.at or s.land
		end
		eyeTo, lookTo, rigid = anchor + s.shotEye * r, anchor + s.shotLook * r, true
	elseif name == "pull" then
		eyeTo, lookTo = s.eyeAt, s.rest:Lerp(s.lookAt, 0.35)
	end
	local floor = s.rest.Y + 0.6
	if eyeTo.Y < floor then
		eyeTo = Vector3.new(eyeTo.X, floor, eyeTo.Z)
	end
	return eyeTo, lookTo, rigid
end

-- Бой кончился камерой за спиной игрока у его музея (D140): заливки нет, обычная камера подхватывает с того же места.
function D79.handOver()
	local camera = workspace.CurrentCamera
	local from, wide = camera.CFrame.Position, camera.FieldOfView
	ThrowHud.Card(nil)
	ThrowHud.Caught(false)
	restore()
	local own, t = "ThrowHandOver", 0
	local time = Show.BossFight.HandOver
	RunService:BindToRenderStep(own, Enum.RenderPriority.Camera.Value + 1, function(dt)
		t += dt
		local k = smooth(t / time)
		if k >= 1 or camera.CameraType ~= Enum.CameraType.Custom then
			RunService:UnbindFromRenderStep(own)
			return
		end
		camera.CFrame = camera.CFrame.Rotation + from:Lerp(camera.CFrame.Position, k)
		camera.FieldOfView = wide + (camera.FieldOfView - wide) * k
	end)
end

function STEPS.Boss(dt: number, s: any)
	if s.fight then -- бой (D139): часы — его, до s.t += dt
		local ok, done = pcall(D79.BossFight.Step, s, dt)
		if not ok then
			warn("[BossFight] упал: " .. tostring(done)) -- без pcall ошибка шла бы каждый кадр до сторожа
			D79.clearFight()
			ThrowHud.Card(bossSpec(true)) -- игрок ждёт ready с карточкой пса, а не с пустым экраном
			ThrowHud.CardDetails(true)
		end
		if ok and done and D79.homeRoot() then
			D79.handOver()
		elseif not ok or done then -- перенос не дошёл: ждём его под заливкой цвета туч
			scene = { name = "Fade", t = 0, color = UITokens.Throw.FightClouds }
		end
		return
	end
	s.t += dt
	if s.storm then -- «Гроза босса» (D138)
		if D79.BossScene.Step(s) then
			scene = { name = "Fade", t = 0 }
		end
		return
	end
	local t = s.t
	local tm = s.times
	local rest = s.rest
	local boss, bossGlow = UITokens.Throw.Boss, UITokens.Throw.BossGlow
	local tilt, knock, open, glow = 0, 0, 0, 0
	local dim, flicker = 1, 0
	local gesture: CaptureFx.Gesture? = nil
	if not s.joints and monster then
		s.joints = CaptureFx.Joints(monster)
	end
	if s.joints and not s.baked then
		s.joints:Rest() -- поза собирается заново каждый кадр (жест — поверх)
	end
	-- «ЧТО-ТО ЕЩЁ…» (владелец 2026-11-29): низкий гул земли нарастает к прыжку босса, редкое сердцебиение
	if not s.rumbled then
		s.rumbled = true
		rumble = soundFrom("Rumble", 0)
	end
	for i, at in SHOW_SOUND.Heartbeat do
		if t >= at and (s.beats or 0) < i then
			s.beats = i
			sound("Heartbeat")
		end
	end
	if t < BossAct.Pause then -- пауза: Ловибум закрыт
		dim = 0.3
	elseif t < tm.fall then -- земля дрожит, свет гаснет до цвета босса, «ЧТО-ТО ЕЩЁ…»
		local k = (t - BossAct.Pause) / BossAct.Dim
		dim = mix(0.3, 1, smooth(k))
		shake:Kick(Vector3.new(math.sin(t * 53), math.cos(t * 47), 0) * 1.4 * k * dt * 60)
		flicker = if math.floor(t * BossAct.Flicker * 2) % 2 == 0 then 0.14 * k else 0 -- 2 раза в секунду
		if s.floorCracks then
			s.floorCracks:Grow(0.7 * smooth(k))
		end
		if not s.bannered then
			s.bannered = true
			ThrowHud.Banner(true, boss)
		end
	elseif not s.popped then
		if t < tm.land then -- падает сверху на трассу
			local k = easeIn((t - tm.fall) / BossAct.Fall)
			placeMonster(s.land + Vector3.new(0, 40 * (1 - k), 0), s.face, 1)
			gesture = { arms = 60, head = -10 }
		else
			if not s.landed then -- удар: кольцо пыли, тряска
				s.landed = true
				ThrowHud.Banner(false)
				event("Thud", s.land + Vector3.new(0, 0.5, 0), Color3.fromRGB(235, 225, 205), 1.4, true)
				shake:Kick(Vector3.new(14, -48, 0))
				table.insert(fx, CaptureEpic.Pebbles(effects(), s.land, 28, Color3.fromRGB(150, 130, 110), s.land.Y))
				if s.floorCracks then
					s.floorCracks:Grow(1)
				end
				-- «БОСС ЗОНЫ» с молниями цвета босса
				for i = 1, 3 do
					local off = Vector3.new(math.cos(i * 2.1) * 6, 0, math.sin(i * 2.1) * 4 - 2)
					table.insert(
						fx,
						CaptureEpic.Lightning(
							effects(),
							s.land + off + Vector3.new(0, 34, 0),
							s.land + off,
							bossGlow,
							0.35 + 0.1 * i
						)
					)
				end
				-- вспышки второго акта (D79 — план ступени «Босс» с бюджетом: прыжок, полная мощность,
				-- «ПОЙМАН!»; прежний показ — прежние, не чаще 3 в секунду — ThrowHud.Flash)
				D79.Grade.Flash("Thud", 0.8, 0.15)
				sound("Land")
				soundLater("StingBoss", SHOW_SOUND.Stagger * 2)
				fadeRumble(0.3)
				D79.bossTitle(false)
			end
			if t < tm.fight then -- рёв: руки вверх, голова назад, пасть открыта
				local k = smooth((t - tm.land) / 0.35)
				struggle(s, 0.3, 0, 0, 0, s.face)
				gesture = { arms = 150 * k, head = 35 * k, jaw = 30 * k }
				if not s.roared and k > 0.5 then
					s.roared = true
					sound("Roar")
					hitShot(s, "face") -- рёв — крупный план морды
					shake:Kick(Vector3.new(6, 10, 0))
				end
			elseif t < tm.try2 then -- попытка 1: луч хватает → упирается, когти бороздят → вырвался, луч лопнул
				local v = (t - tm.fight) / BossAct.Tries[1]
				open = 1
				if not s.beam then
					s.beam = CaptureFx.Beam(effects(), glowOf(ballKind), beamTexture())
					startLoop("Beam")
					hitShot(s, "wide") -- луч схватил — общий план
					s.furrows = CaptureFx.Furrows(effects(), BossAct.Width * 0.35, Color3.fromRGB(60, 50, 42))
				end
				local p, lean, alpha = 0, 0.8, 0
				if v < 0.12 then
					alpha = 1 - v / 0.12
				elseif v < 0.62 then
					p = 0.12 * smooth((v - 0.12) / 0.5)
					lean = 1
				else
					p = mix(0.12, 0.03, smooth((v - 0.62) / 0.2))
					alpha = 1
					lean = -0.2
					if not s.broke1 then
						s.broke1 = true
						event("Break", (s.core + (s.at or s.land)) / 2, glowOf(ballKind), 1.3, true)
						burst((s.core + (s.at or s.land)) / 2, glowOf(ballKind), 40, SPARKLES, 18, 0.7)
						s.cracks:Add(2)
						D79.Grade.Flash("Break", 0.5, 0.15, glowOf(ballKind)) -- D79: импульс яркости
						shake:Kick(Vector3.new(16, 20, 0))
						kick(0, 6)
						sound("BeamSnap")
						hitShot(s, "medium") -- вырвался — средний план
						soundLater("Crack", SHOW_SOUND.Stagger)
						soundLater("Roar", SHOW_SOUND.Stagger * 2)
					end
					knock = 1.2 * math.sin(math.clamp((v - 0.62) / 0.25, 0, 1) * math.pi)
					gesture = { arms = 120, head = 25, jaw = 25 }
				end
				local at = struggle(s, 1.2, p, 0, lean, s.face)
				s.furrows:Grow(s.land, at)
				beamTo(s, s.beam, 1, alpha)
				glow = if s.broke1 then 0.5 else 0.2
			elseif t < tm.try3 then -- попытка 2: два луча, поднимает над землёй, тянет наполовину → снова вырвался
				local v = (t - tm.try2) / BossAct.Tries[2]
				open = 1
				if not s.beam2 then
					s.beam2 = CaptureFx.Beam(effects(), glowOf(ballKind), beamTexture())
				end
				local p, lift, alpha = 0.03, 0, 0
				if v < 0.12 then
					alpha = 1 - v / 0.12
				elseif v < 0.65 then
					local w = smooth((v - 0.12) / 0.53)
					p, lift = mix(0.03, 0.5, w), 2.2 * w
				else
					local w = smooth((v - 0.65) / 0.2)
					p, lift = mix(0.5, 0.1, w), mix(2.2, 0, w)
					alpha = 1
					if not s.broke2 then
						s.broke2 = true
						event("Break", s.core, glowOf(ballKind), 1.6, true)
						burst(s.core, glowOf(ballKind), 50, SPARKLES, 20, 0.8)
						s.cracks:Add(3)
						D79.Grade.Flash("Break", 0.6, 0.15, glowOf(ballKind)) -- D79: импульс яркости
						shake:Kick(Vector3.new(24, 30, 0))
						kick(0, 7)
						sound("BeamSnap")
						hitShot(s, "close") -- снова вырвался — близкий план
						soundLater("Crack", SHOW_SOUND.Stagger)
						soundLater("Roar", SHOW_SOUND.Stagger * 2)
					end
					knock = 1.6 * math.sin(math.clamp((v - 0.65) / 0.25, 0, 1) * math.pi)
					gesture = { arms = 140, head = 30, jaw = 30 }
					-- свет зоны мигает BossAct.Flicker раз в секунду (не чаще 3)
					flicker = if math.floor(t * BossAct.Flicker * 2) % 2 == 0 then 0.16 else 0
				end
				local at = struggle(s, 1.3, p, lift, if v < 0.65 then 0.9 else -0.3, s.face)
				if lift < 0.1 then
					s.furrows:Grow(s.land, at)
				end
				beamTo(s, s.beam, 1.1, alpha, 0.5)
				beamTo(s, s.beam2, 1.1, alpha, -0.5)
				glow = if s.broke2 then 1 else 0.6
				shake:Kick(Vector3.new(math.sin(t * 57), math.cos(t * 41), 0) * 1.6 * dt * 60)
			else -- попытка 3: полная мощность, держится за край, замедление, рывок внутрь
				local v = (t - tm.try3) / BossAct.Tries[3]
				open = 1
				glow = 1
				if not s.cracked3 and s.cracks then -- полная мощность: сеть трещин (стадия 3), три луча и воронка
					s.cracked3 = true
					s.cracks:Add(4)
					D79.Grade.Flash("Try3") -- D79: вспышка полной мощности (прежний показ — без неё)
					sound("Crack")
					hitShot(s, "face") -- полная мощность — крупный план морды до рывка
					s.beam2 = s.beam2 or CaptureFx.Beam(effects(), glowOf(ballKind), beamTexture())
					s.beam3 = CaptureFx.Beam(effects(), glowOf(ballKind), beamTexture())
					CaptureVfx.Swirl(
						effects(),
						s.land + Vector3.new(0, BossAct.Height * 0.5, 0),
						BossAct.Height,
						glowOf(ballKind)
					)
				end
				-- чистый кадр перед «ПОЙМАН!» (владелец 2026-11-29): последние ~1.5 с без надписей, камера та же
				if not s.cleared and t >= tm.try3 + 0.82 * BossAct.Tries[3] - BossAct.Clean then
					s.cleared = true
					ThrowHud.Card(nil)
					ThrowHud.SetReveal(1, "", false)
				end
				if v < 0.45 then
					local w = smooth(v / 0.45)
					struggle(s, 1.3, mix(0.1, 0.8, w), 0.8 * w, 0.8, s.face)
					gesture = { arms = 95 * w, head = 15, jaw = 20 }
				elseif v < 0.62 then -- замедление: держится руками за край, почти замер, крупный план морды
					struggle(s, 0.25, 0.8 + 0.02 * (v - 0.45) / 0.17, 0.8, 0.8, s.face)
					gesture = { arms = 95, head = 20, jaw = 25 }
					if not s.held then
						s.held = true
						-- = прежнее Post.Slow.Scale × BossAct.FinalSlow (Grade.Boss.SlowScale × Tiers.Boss.Slow.Time)
						D79.Grade.Slow(VfxConfig.Grade.Boss.SlowScale, Show.Scene.Tiers.Boss.Slow.Time)
					end
				else
					local w = (v - 0.62) / 0.2
					if not s.yanked then
						s.yanked = true
						sound("Yank")
						hitShot(s, "pull") -- рывок внутрь — план на Ловибум, держится до карточки
						for _, key in { "beam2", "beam3" } do
							if s[key] then
								s[key]:Destroy()
								s[key] = nil
							end
						end
					end
					pullIn(s, 0.25 + 0.75 * math.clamp(w, 0, 1))
					if w >= 1 then
						popIn(s, true)
						s.cracks:Destroy()
						s.cracks = nil
						event("Caught", rest + Vector3.new(0, 1, 0), bossGlow, 1.4, true)
						ring(rest + Vector3.new(0, 0.1, 0), bossGlow, 2, 60, 1.1) -- ударная волна на всю зону
						if not D79.Grade.LessFlashes() then -- «меньше вспышек» — без кадра-удара
							table.insert(fx, CaptureEpic.ImpactFrame(bossGlow))
						end
						D79.Grade.Flash("Caught", 1, 0.15)
						ThrowHud.Caught(true)
						soundLater("StingCaught", SHOW_SOUND.Stagger)
						D79.Cues.Mark("Caught")
					end
				end
				-- спираль частиц вокруг луча
				s.dust -= dt
				if s.dust <= 0 and s.at then
					s.dust = 0.04
					local u = (t * 2.3) % 1
					local along = s.core:Lerp(s.at + Vector3.new(0, 2, 0), u)
					local swirl = Vector3.new(math.cos(t * 14), math.sin(t * 14), 0) * 1.4
					burst(along + swirl, glowOf(ballKind), 2, SPARKLES, 2, 0.8)
				end
				if s.beam then
					beamTo(s, s.beam, 1.6, 0)
				end
				beamTo(s, s.beam2, 1.2, 0, 0.6)
				beamTo(s, s.beam3, 1.2, 0, -0.6)
				shake:Kick(Vector3.new(math.sin(t * 61), math.cos(t * 43), 0) * 2 * dt * 60)
			end
		end
	else -- пойман: 3 качания и щелчок, затем карточка «→ на крышу музея»
		local after = t - s.poppedAt
		-- 3 качания укладываются в CaughtHold с (дизайнер 2026-11-29: «ПОЙМАН!» и карточка — 2 с)
		tilt = wobble(s, after * 3 * (Capture.Pause + Capture.Rock) / BossAct.CaughtHold)
		if s.clicked and not s.final then
			s.final = true
			s.finalAt = t
			ThrowHud.Caught(false)
			D79.bossTitle(true)
			if not D79.Cues.Holding() then -- джингл босса звучит один, музыка лобби — после него (D80)
				MusicController.Play("Lobby", GameConfig.Sounds.MusicFade.Back)
			end
		end
		-- D80 (владелец 2026-12-03): карточка держится не меньше Card с и, пока звучит джингл босса, — до его конца
		-- (длиннее BossAct.Jingle.Max — обрезан затуханием, World/CaptureCues)
		if s.final and t - s.finalAt >= BossAct.Card and not D79.Cues.Holding() then
			MusicController.Play("Lobby", GameConfig.Sounds.MusicFade.Back)
			scene = { name = "Fade", t = 0 }
		end
	end
	if gesture and monster then
		CaptureFx.Gesture(monster, gesture, true)
	end
	if monster and s.steam == nil then
		s.steam = D79.BossBreath.Steam(monster, monster:GetScale()) or false
	end
	if s.steam then -- пар — только на рыке; когда держится за край, морда у самой камеры: не заслоняет
		local roar = gesture and (gesture.arms or 0) >= BossAct.SteamArms
		s.steam:Show(if roar then BossAct.Steam else 0)
	end
	D79.Grade.Mood(dim, flicker, bossGlow)
	-- Ловибум: открыт, пока тянет; отброшен при срыве; трещины светятся
	local rig = LovibumModel.Types[ballKind]
	local half = (if rig then rig.Size.Y else 1.3) * Show.LovibumScale / 2
	local hop = if s.popped then math.abs(math.sin(math.min(1, (t - s.poppedAt) / 0.35) * math.pi)) * 0.6 else 0
	local scale = Show.LovibumScale * (1 + 0.06 * glow)
	local base = CFrame.new(rest + Vector3.new(0, hop, knock)) * CFrame.Angles(0, math.pi, tilt)
	placeBall(base, if s.popped then 0 else open, scale, D79.squash(s))
	if ball then
		LovibumModel.SetLight(ball, 6 + 3 * glow, 0.6 + 0.8 * glow) -- свет Ловибума — на нём самом, босса не пересвечивает
	end
	if s.cracks then
		local centre = base * CFrame.new(0, half, 0)
		local cam = workspace.CurrentCamera.CFrame.Position
		s.cracks:Place(
			CFrame.lookAt(centre.Position, centre.Position - (cam - centre.Position)),
			half,
			0.4 + 0.6 * glow
		)
	end
	CaptureVfx.Focus(if s.popped or t < tm.fall then nil else (s.eyeAt - s.lookAt).Magnitude)
	-- камера (дизайнер 2026-11-29): планы — общий (падение, луч схватил) → крупный план морды (рёв) → средний и
	-- близкий (после разрывов луча) → крупный план морды (полная мощность, держится за край) → на Ловибум (рывок,
	-- «ПОЙМАН!», карточка); смена — резкая, только на ударе звука, план держится не меньше MinHold с
	local eyeTo, focus, rigid = shotFrame(s, dt)
	aimCamera(dt, eyeTo, focus, BossAct.Fov, s.cut or rigid)
	s.cut = false
end

-- Белая вспышка — и обратно к краю: камера, управление и интерфейс возвращаются.
function STEPS.Fade(dt: number, s: any)
	if D79.early() then
		return
	end
	s.t += dt
	if s.rest then -- D79: сплющивание щелчка договаривается под затемнением
		placeBall(CFrame.new(s.rest) * CFrame.Angles(0, math.pi, 0), 0, Show.LovibumScale, D79.squash(s))
	end
	local out = s.t / 0.25
	-- переход к краю — цветом редкости или босса (владелец 2026-11-29: не белым), не до конца непрозрачный
	s.color = s.color or ThrowHud.FlashTone or UITokens.Throw.Flash
	ThrowHud.Fade(smooth(out) * 0.85, s.color)
	if out >= 1 then
		ThrowHud.Card(nil)
		ThrowHud.Caught(false)
		restore()
		-- restore() снимает затемнение; без этого один кадр обычной камеры между двумя цветными — мигание (flash_check)
		ThrowHud.Fade(0.85, s.color)
		ThrowHud.SetEnabled(true) -- белая вспышка гаснет уже на обычной камере
		scene = { name = "Out", t = 0, color = s.color }
	end
end

-- После показа (D101 шаг 11): затемнение держится, пока сервер не перенёс игрока к воротам его музея (атрибут HomeAt,
-- не дольше CannonShow.HomeWait с), затем камера — к музею и затемнение гаснет.
function STEPS.Out(dt: number, s: any)
	s.t += dt
	local color = s.color or UITokens.Throw.Flash
	if not s.home then
		local arrived = D79.homeRoot() ~= nil
		ThrowHud.Fade(0.85 + 0.15 * smooth(s.t / 0.2), color)
		if arrived or s.t >= CannonShow.HomeWait then
			s.home, s.t = true, 0
			facePlot()
		end
		return
	end
	ThrowHud.Fade((1 - smooth(s.t / 0.35)) * 0.85, color)
	if s.t >= 0.35 then
		ThrowHud.SetEnabled(false)
		scene = nil
	end
end

-- «To Cannon» (D116 п. 3): короткое затемнение; в темноте — просьба серверу и ожидание ответа: перенос (атрибут
-- CannonAt) или отказ (CannonDenied, причина — сообщением), не дольше ToCannon.Wait с. После переноса камера — к уровням;
-- затемнение гаснет, интерфейс и управление возвращаются.
function STEPS.ToCannon(dt: number, s: any)
	s.t += dt
	local F, cfg = UITokens.ToCannon.Fade, Throw.ToCannon
	if s.done then
		ThrowHud.Fade(1 - smooth(s.t / F.In))
		if s.t >= F.In then
			ThrowHud.SetEnabled(false)
			hideInterface(false)
			local c = getControls()
			if c then
				c:Enable()
			end
			scene = nil
		end
		return
	end
	ThrowHud.Fade(smooth(s.t / F.Out))
	if s.t < F.Out then
		return
	end
	if not s.asked then
		s.asked, s.denied = true, player:GetAttribute("CannonDenied")
		Remotes.Get(Remotes.Names.ThrowAction):FireServer("ToCannon")
	end
	local root = rootOf()
	local at = player:GetAttribute("CannonAt")
	local arrived = root ~= nil and typeof(at) == "Vector3" and (root.Position - at).Magnitude < cfg.Reach
	local denied = player:GetAttribute("CannonDenied") ~= s.denied
	if arrived or denied or s.t >= F.Out + cfg.Wait then
		s.done, s.t = true, 0
		if arrived then
			D79.face(root :: BasePart, -Vector3.zAxis)
		end
	end
end

-- Кнопка «To Cannon» (Controllers/ToCannonController): во время показа и шкалы не действует. На время переноса убраны
-- управление (зажатое «вперёд» сразу увело бы на полосу, а оттуда в пушку: на полосу игрок шагает сам) и кнопки под
-- затемнением; возвращает их STEPS.ToCannon, при возрождении — restore.
function ThrowController.ToCannon()
	if ThrowController.Busy() then
		return
	end
	local c = getControls()
	if c then
		c:Disable()
	end
	hideInterface(true, true)
	ThrowHud.SetEnabled(true)
	scene = { name = "ToCannon", t = 0 }
end

-- Идёт шкала, показ или перенос.
function ThrowController.Busy(): boolean
	return state ~= "Idle" or scene ~= nil
end

-- Только Studio (DevMode), для проверки кадров: атрибут игрока DevShowSpeed — множитель времени сцены показа;
-- DevShowFreeze «<сцена> <секунды>» (например «Card 0.4») — стоп-кадр, когда сцена простояла столько секунд.
local function devTime(sdt: number): number
	if not (RunService:IsStudio() and GameConfig.DevMode) or workspace:GetAttribute("HonestRun") == true then
		return sdt -- в честном прогоне (D133) показ идёт в настоящее время
	end
	local speed = player:GetAttribute("DevShowSpeed")
	if type(speed) == "number" then
		sdt *= speed
	end
	local freeze = player:GetAttribute("DevShowFreeze")
	if type(freeze) == "string" and scene and type(scene.t) == "number" then
		local name, at = string.match(freeze, "^(%S+)%s+([%d%.]+)$")
		if name == scene.name then -- последний шаг обрезан: сцена встаёт ровно на заданном миге
			return math.clamp((tonumber(at) or 0) - scene.t, 0, sdt)
		end
	end
	return sdt
end

-- ── каждый кадр ─────────────────────────────────────────────────────────────────────────────────────────────────────
local function step(dt: number)
	clock += dt
	-- замедление и остановка кадра (только у бросающего, CaptureGrade): сцена и эффекты идут медленнее или стоят
	local sdt = devTime(D79.Grade.TimeScale(dt))
	for i = #fx, 1, -1 do
		local ok, alive = pcall(fx[i], sdt)
		if not ok then
			warn("[ThrowController] эффект снят: " .. tostring(alive)) -- один сломанный эффект показ не держит
		end
		if not (ok and alive) then
			table.remove(fx, i)
		end
	end
	CaptureVfx.Update()
	-- свой полёт: корень — по плану сервера каждый кадр (сервер ведёт так же; у себя — плавно, время догоняет часы
	-- сервера); поза идёт по тому же времени
	local flyer = D79.flyer
	local own = rootOf()
	if flyer and own then
		flyer.t = FlightPath.CatchUp(flyer.t, workspace:GetServerTimeNow() - flyer.at, dt)
		if pose then
			pose:Time(flyer.plan, flyer.t)
		end
		if flyer.t < flyer.plan.total then
			own.CFrame = FlightPath.PoseAt(flyer.plan, flyer.t)
		else
			D79.flyer = nil
		end
		-- скорость, набранная до полёта и на дуге, не должна бросить персонажа, когда корень отпустят
		own.AssemblyLinearVelocity = Vector3.zero
		own.AssemblyAngularVelocity = Vector3.zero
		if flyer.t >= flyer.plan.flight and pose and not D79.hands then
			D79.holdAfterFlight()
		end
	end
	D79.faceHands(own)
	if scene then
		STEPS[scene.name](sdt, scene)
		ThrowHud.Update(dt)
	end
	D79.Grade.Update(dt) -- тон, края, спад тряски и импульсов — в настоящем времени
	local root, humanoid = rootOf()
	-- панель у пушки (D102: пушки нет, пока игрок не встал на полосу): вся — у полосы (за PanelReach стадов) и в стволе
	-- до шкалы, на шкале — только сила и рекорд; с ношей — нет: её строка стоит на том же месте
	if clock - D79.nearAt > 0.25 then
		D79.nearAt = clock
		D79.near = root ~= nil and D79.nearStrip(root.Position)
	end
	local mode: ThrowPanel.Mode? = nil
	local seat = player:GetAttribute("InCannon") == true
	if state == "Aim" or (state == "Starting" and seat) then
		mode = "Aim"
	elseif state == "Idle" and scene == nil and player:GetAttribute("CarryingItemId") == nil then
		mode = if seat or D79.near then "Edge" else nil
	end
	ThrowPanel.Show(mode)
	if state == "Idle" then
		-- в своей пушке — шкала заряда (сервер посадил, когда игрок встал на полосу, D102)
		local seated = root ~= nil and player:GetAttribute("InCannon") == true
		if not seated then
			armed = true
			retries = 0
		elseif
			armed
			and scene == nil
			and clock - stateAt > 0.3
			and player:GetAttribute("CarryingItemId") == nil
			and not GameTime.TrackClosed(ReplicatedStorage:GetAttribute("Phase"))
		then
			requestStart()
		end
	elseif state == "Starting" then
		if clock - stateAt > 1.2 then -- ответа нет: одна повторная просьба (сервер мог видеть игрока ещё не у края)
			state = "Idle"
			stateAt = clock
			if retries < 1 then
				retries += 1
				armed = true
			end
		end
	elseif state == "Aim" then
		if not root or not humanoid then
			ThrowController.Cancel()
		end
	elseif state == "Pressed" then
		if result then
			state = "Show"
		elseif clock - stateAt > 3 then -- ответа нет (Судная ночь, заняты руки): показ отменяется
			restore()
		end
	end
end

function ThrowController.Init()
	-- звуки показа — заранее, в банк: на ударе Ловибума не должно быть паузы, пока звук грузится (цифровая тишина)
	task.spawn(function()
		local list = {}
		for key, id in GameConfig.Sounds.Capture do
			if type(id) == "string" and id ~= "" then
				local s = makeSound(key, id)
				s.Name = "Bank_" .. key
				bank[key] = s
				table.insert(list, s)
			end
		end
		-- дорожки показа и удары библиотеки: без этого первая дорожка сессии вступала на ~0.4 с позже картинки
		for name in GameConfig.Sounds.Tracks do
			local s = trackSoundOf(name)
			if s then
				table.insert(list, s)
			end
		end
		for _, hits in GameConfig.Sounds.TrackLibrary :: any do
			for _, hit in hits do
				table.insert(list, librarySoundOf(hit.id))
			end
		end
		-- D79: подсказки по меткам (Sounds.Scene) — в группе «Показ», журнал синхрона — тот же, что у дорожек
		D79.Cues.SetGroup(showGroup("Показ"))
		D79.Cues.OnLog = syncMark
		for _, s in D79.Cues.Preload() do
			table.insert(list, s)
		end
		-- «Идеально!»: звук уже загружен (в кадр с картинкой)
		-- (Sound, а не строка ID: строку загрузчик принимает за картинку — «Asset type does not match»)
		local seen: { [string]: boolean } = {}
		local function preloadSound(id: string)
			if not seen[id] then
				seen[id] = true
				local s = Instance.new("Sound")
				s.SoundId = id
				table.insert(list, s)
			end
		end
		preloadSound(CHIME.Id)
		game:GetService("ContentProvider"):PreloadAsync(list)
	end)
	task.spawn(D79.BossFight.Preload) -- отдельно: долгая загрузка картинок боя не задержит звуки остальных показов
	local gui = player:WaitForChild("PlayerGui")
	ThrowHud.Init(gui)
	ThrowPanel.Init(gui)
	ThrowPanel.OnPick = function()
		if state == "Idle" and player:GetAttribute("InCannon") == true then
			armed = true -- сидит в стволе без шкалы (сервер отказал в заряде): новая просьба — с новым видом
		end
	end
	ThrowPanel.OnEmpty = function(kind, none)
		D79.Notify.Show(
			if none
				then "No Turbo or Mega yet — buy some in the Shop"
				else Loc.Msg("Throw.NoKind", Loc.Name(GameConfig.Catch.Names[kind])),
			"Stop"
		)
	end
	-- Bloom на вспышке — только не во втором акте: там вспышки идут по экрану цветом, модель босса не пересвечивается
	-- (дизайнер 2026-11-29: на разрывах луча босс становился почти белым)
	ThrowHud.OnFlash = function()
		if not (scene and scene.name == "Boss") then
			CaptureVfx.Bloom()
		end
	end
	if CaptureVfx.Has("Speed") then
		ThrowHud.SetSpeedImage(CaptureVfx.Texture("Speed") :: string)
	end
	Remotes.Get(Remotes.Names.LovibumsChanged).OnClientEvent:Connect(function(payload)
		if type(payload) == "table" and type(payload.lovibums) == "table" then
			ThrowPanel.SetStock(payload.lovibums)
		end
	end)
	Remotes.Get(Remotes.Names.ThrowState).OnClientEvent:Connect(function(payload)
		if type(payload) == "table" then
			if state == "Starting" then
				beginAim(payload)
			end
		elseif state == "Aim" then
			restore() -- шкала закрыта сервером (время вышло)
		end
	end)
	Remotes.Get(Remotes.Names.ThrowResult).OnClientEvent:Connect(function(payload)
		if type(payload) == "table" and (state == "Pressed" or state == "Aim") then
			result = payload
			if type(payload.itemId) == "string" then
				D79.MonsterWarm.Begin(D79.MonsterSize.Preview(payload.itemId, payload.rarity), effects())
			end
		elseif type(payload) == "table" and (state == "Idle" or state == "Starting") then
			-- ответ опоздал, показ уже снят: сцены не будет — сразу к музею, а не RevealAfter секунд в каньоне
			Remotes.Get(Remotes.Names.ThrowAction):FireServer("Shown")
		end
	end)
	player.CharacterAdded:Connect(function()
		if state ~= "Idle" or scene then
			restore()
		end
	end)
	-- нажатие в любом месте экрана (мышь, касание), Enter, E или R2: на шкале — бросок; в полёте и во время показа не
	-- делает ничего (D128). Касания кнопок (прыжок, панели) приходят с processed = true и не бросают. Касание
	-- динамического джойстика — с processed = false, как по пустому месту, поэтому на шкале его рамка спрятана
	-- (hideInterface).
	-- Только Studio (владелец 2026-12-01: Studio работает в фоне, управление — командами): DevTools «ThrowPress»
	-- ставит игроку атрибут DevThrowPress — касание без клавиш и мыши: на шкале — бросок. С местом («<номер> <место>») —
	-- ждёт, пока бегунок на пути вверх дойдёт до него или повернёт вниз (ThrowRules.PressNow).
	-- «DevThrowCancel» — то же, что прыжок на заряде (выход из пушки); «DevToCannon» — кнопка «To Cannon».
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("DevThrowPress"):Connect(function()
			local line = tostring(player:GetAttribute("DevThrowPress"))
			local place = tonumber(string.split(line, " ")[2])
			local aim = session
			local before, up = nil :: number?, false
			while place and aim and state == "Aim" and session == aim do
				local here = ThrowRules.ScalePosition(workspace:GetServerTimeNow() - aim.at, aim.period, aim.phase)
				if before and ThrowRules.PressNow(before, here, up, place) then
					break
				end
				up = before ~= nil and here > before
				before = here
				RunService.RenderStepped:Wait()
				if player:GetAttribute("DevThrowPress") ~= line then
					return -- пришло новое касание
				end
			end
			if state == "Aim" and (not place or session == aim) then
				ThrowController.Press()
			end
		end)
		player:GetAttributeChangedSignal("DevThrowCancel"):Connect(function()
			ThrowController.Cancel()
		end)
		player:GetAttributeChangedSignal("DevToCannon"):Connect(function()
			ThrowController.ToCannon()
		end)
	end
	-- прыжок на заряде (пробел, кнопка прыжка на экране) — выход из пушки рядом с ней, Ловибум цел
	UserInputService.JumpRequest:Connect(function()
		ThrowController.Cancel()
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		if processed then
			return
		end
		local kind, key = input.UserInputType, input.KeyCode
		local go = kind == Enum.UserInputType.MouseButton1
			or kind == Enum.UserInputType.Touch
			or key == Enum.KeyCode.Return
			or key == Enum.KeyCode.E
			or key == Enum.KeyCode.ButtonR2 -- ButtonA на шкале — прыжок, то есть выход из пушки (как пробел)
		if go and state == "Aim" then
			ThrowController.Press()
		end
	end)
	RunService:BindToRenderStep("ThrowShow", Enum.RenderPriority.Camera.Value + 5, step)
	RunService.Heartbeat:Connect(D79.guard)
end

return ThrowController
