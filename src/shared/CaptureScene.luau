-- Сцена поимки D79: чистые правила показа (без Instance) для клиента и проверок; исход уже решён сервером (ThrowResult),
-- здесь только «как показать».
--   Tier(result)        — ступень первого акта: "Common" | "Rare" | "Epic" (старшая из «существо» и «этаж»; босс в
--                         первом акте — ступень существа);
--   BossTier            — ступень второго акта ("Boss");
--   Signal(result)      — чем красить экран: этаж или существо (цвет не ниже старшего из двух), { tier, source, key,
--                         color };
--   Timeline(tier)      — метки сцены, секунды по часам сцены от удара Ловибума (у босса — от начала второго акта);
--   Order(tier)         — те же метки по порядку;
--   Duration(tier)      — длина сцены в настоящем времени (с остановкой кадра и замедлением);
--   Locomotion(rig)     — как монстр бежит: "legs" | "wheels" | "float" | "glide" (по ролям частей CreatureRigs);
--   SkipAllowed(tier, t) — можно ли пропустить касанием через t секунд;
--   Rock(after, count, pause, rock) — качания закрытого Ловибума после хлопка и время щелчка;
--   Squash(u)           — сплющивание Ловибума через u секунд после щелчка: (вширь, ввысь);
--   GestureOf(itemId)   — жест такта перед раскрытием: вид жеста существа (Kind его CaptureVfx.Gag) или "Hop" —
--                         подскок (D82 п. 8).
-- Проверка — scripts/lune/check_capture_scene.luau.
-- Зависит от Config/Throw (Show.Scene, Show.Capture, Show.BossAct), Config/CaptureVfx (Grade), Config/Rarities,
-- Config/FloorRarity, Config/UITokens (цвета ступеней, слои раскрытия), Config/GameConfig (Sounds.Scene — джингл
-- босса, D80), Config/CreatureRigs (скелет существа для жеста).

local Config = script.Parent.Config
local CaptureVfx = require(Config.CaptureVfx)
local CreatureRigs = require(Config.CreatureRigs) :: any
local FloorRarity = require(Config.FloorRarity)
local GameConfig = require(Config.GameConfig)
local Rarities = require(Config.Rarities)
local Throw = require(Config.Throw)
local UITokens = require(Config.UITokens)

local Show = Throw.Show
local Scene = Show.Scene

local CaptureScene = {}

CaptureScene.BossTier = "Boss"
-- Ступени первого акта от тихой к эпичной.
CaptureScene.Tiers = { "Common", "Rare", "Epic" }

local function rank(tier: string): number
	return table.find(CaptureScene.Tiers, tier) or 1
end

-- Ступень одного признака: существо (kind = "Creatures") или этаж (kind = "Floors").
local function tierOf(kind: string, key: string): string
	for i = #CaptureScene.Tiers, 2, -1 do
		local name = CaptureScene.Tiers[i]
		local set = Scene.Tiers[name][kind]
		if set and set[key] == true then
			return name
		end
	end
	return "Common"
end

local function keysOf(result: any): (string, string)
	local rarity = if type(result) == "table" and type(result.rarity) == "string" then result.rarity else nil
	local floor = if type(result) == "table" and type(result.floor) == "string" then result.floor else nil
	rarity = Rarities.Normalize(rarity) -- D101: 4 редкости; Secret старых данных — Легендарный, мусор — Common
	if floor == nil or table.find(FloorRarity.Order, floor) == nil then
		floor = FloorRarity.Default
	end
	return rarity :: string, floor :: string
end

-- Ступень первого акта по результату броска (поля ThrowResult: rarity, floor). Мусор на входе — Common.
function CaptureScene.Tier(result: any): string
	local rarity, floor = keysOf(result)
	local a, b = tierOf("Creatures", rarity), tierOf("Floors", floor)
	return if rank(a) >= rank(b) then a else b
end

-- Источник цвета: старший из «существо» и «этаж»; при равных — этаж (как прежний показ). Ступень Common почти
-- бесцветна — светло-серый Common лестницы Stud-UI.
function CaptureScene.Signal(result: any): { tier: string, source: string, key: string, color: Color3 }
	local rarity, floor = keysOf(result)
	local a, b = tierOf("Creatures", rarity), tierOf("Floors", floor)
	local tier = if rank(a) >= rank(b) then a else b
	if tier == "Common" then
		return { tier = tier, source = "none", key = "Common", color = UITokens.Rarity.Common.top }
	end
	if rank(b) >= rank(a) then
		return { tier = tier, source = "floor", key = floor, color = UITokens.Throw.FloorColors[floor] }
	end
	return { tier = tier, source = "creature", key = rarity, color = UITokens.RarityColor(rarity) }
end

-- Втягивание до хлопка: «редкое» (откинулось назад, позы сопротивления, рывок внутрь) — как прежнее полное шоу,
-- иначе Pull ступени.
local function pullOf(t: any): number
	if t.Resist then
		local c = Show.Capture
		return c.Brace + c.Jerks * c.Jerk + c.Pull
	end
	return t.Pull
end

-- Метки первого акта в порядке сцены.
local function firstAct(name: string): ({ [string]: number }, { string })
	local t = Scene.Tiers[name]
	local stagger = UITokens.Throw.Reveal.Stagger
	local marks, order = {}, {}
	local function mark(key: string, at: number)
		marks[key] = at
		table.insert(order, key)
	end
	local eyes = Scene.Eyes
	mark("Land", 0)
	-- вход в глаза: LandHold, затем в чёрное и чёрное (Eyes.Fade.Out + Hold); бег — с выхода из чёрного
	local fade = t.Fade or eyes.Fade -- у обычной ступени вход короче
	local run = t.LandHold + fade.Out + fade.Hold
	mark("RunStart", run)
	mark("ToneStart", run + t.ToneFrom * t.Run)
	local cut = run + t.Run
	mark("Cut", cut) -- склейка: из глаз монстра на вид сбоку (чёрный кадр, проявление за Exit)
	-- добегание: ArriveTime ступени (вместе с торможением) или шаги по Eyes.Steps + торможение
	local arrive = cut + (t.ArriveTime or (t.ArriveSteps / eyes.Steps + eyes.Arrive.Brake))
	mark("Arrive", arrive) -- монстр добежал и затормозил у Ловибума; дальше плита этажа и раскрытие
	mark("Roll", arrive) -- начало счёта «1 из N» и имени по буквам (Roll = 0 — нет счёта)
	local beat = arrive + t.Roll
	mark("Beat", beat) -- такт тишины
	local reveal = beat + t.Beat
	mark("Reveal", reveal) -- удар раскрытия
	mark("Plates", reveal + stagger.Plates)
	mark("Name", reveal + stagger.Name)
	mark("OneIn", reveal + stagger.OneIn)
	local capture = reveal + t.Hold
	mark("CaptureStart", capture)
	local snap = capture + pullOf(t)
	mark("Snap", snap) -- хлопок: существо внутри
	for i = 1, t.Wobbles do
		mark("Wobble" .. i, snap + i * t.WobblePause + (i - 1) * t.WobbleRock)
	end
	local click = snap + t.Wobbles * (t.WobblePause + t.WobbleRock)
	mark("Click", click) -- щелчок с остановкой кадра
	mark("End", click + t.After)
	return marks, order
end

-- Метки второго акта (от его начала; как ThrowController.bossTimes и stepBoss).
local function bossAct(): ({ [string]: number }, { string })
	local b = Show.BossAct
	local try3 = Scene.BossTry3
	local marks, order = {}, {}
	local function mark(key: string, at: number)
		marks[key] = at
		table.insert(order, key)
	end
	mark("Start", 0)
	mark("Dim", b.Pause) -- «ЧТО-ТО ЕЩЁ…», свет гаснет
	local fall = b.Pause + b.Dim
	mark("Fall", fall)
	local thud = fall + b.Fall
	mark("Thud", thud) -- босс ударился о трассу
	local fight = thud + b.Roar
	mark("Fight", fight)
	local t2 = fight + b.Tries[1]
	mark("Try2", t2)
	local t3 = t2 + b.Tries[2]
	mark("Try3", t3)
	mark("Hold", t3 + try3.Hold * b.Tries[3]) -- держится за край, замедление
	mark("Yank", t3 + try3.Yank * b.Tries[3])
	local caught = t3 + try3.Caught * b.Tries[3]
	mark("Caught", caught) -- «ПОЙМАН!»
	mark("Card", caught + b.CaughtHold)
	-- карточка держится не меньше Card с и, пока звучит джингл босса (подсказка hold на «ПОЙМАН!», D80), — до его
	-- конца: dt подсказки + длина, не больше Jingle.Max (здесь — по Jingle.Length; в игре — по TimeLength звука)
	local jingle = 0
	for _, cue in (GameConfig.Sounds :: any).Scene[CaptureScene.BossTier] or {} do
		if type(cue) == "table" and cue.hold == true and cue.at == "Caught" then
			jingle = math.max(jingle, (tonumber(cue.dt) or 0) + math.min(b.Jingle.Length, b.Jingle.Max))
		end
	end
	mark("End", caught + math.max(b.CaughtHold + b.Card, jingle))
	return marks, order
end

local function build(tier: string): ({ [string]: number }, { string })
	if tier == CaptureScene.BossTier then
		return bossAct()
	end
	return firstAct(if Scene.Tiers[tier] then tier else "Common")
end

-- Метки сцены ступени: { метка = секунды по часам сцены }.
function CaptureScene.Timeline(tier: string): { [string]: number }
	local marks = build(tier)
	return marks
end

-- Метки ступени по порядку сцены.
function CaptureScene.Order(tier: string): { string }
	local _, order = build(tier)
	return order
end

-- Длина сцены в настоящем времени: конец по часам сцены + остановка кадра на щелчке + то, на сколько замедление
-- растягивает время (Time × (1 − множитель)).
function CaptureScene.Duration(tier: string): number
	local name = if tier == CaptureScene.BossTier or Scene.Tiers[tier] then tier else "Common"
	local t = Scene.Tiers[name]
	local marks = build(name)
	local slow = 0
	if t.Slow then
		slow = t.Slow.Time * (1 - CaptureVfx.Grade[name].SlowScale)
	end
	return marks.End + t.HitStop + slow
end

-- Как монстр бежит в глазах: колёса → "wheels"; ноги (leg, tentacle) → "legs"; парит (float) → "float"; иначе
-- (ползёт, скользит, нет рига) → "glide". Скрытые части (подставка) не в счёт.
function CaptureScene.Locomotion(rig: any): string
	local roles = {}
	if type(rig) == "table" and type(rig.Parts) == "table" then
		for _, part in rig.Parts do
			if type(part) == "table" and not part.hidden and type(part.role) == "string" then
				roles[part.role] = true
			end
		end
	end
	if roles.wheel then
		return "wheels"
	elseif roles.leg or roles.tentacle then
		return "legs"
	elseif roles.float then
		return "float"
	end
	return "glide"
end

-- Качания закрытого Ловибума после хлопка (как метки WobbleN и Click в Timeline): after — секунд с хлопка, count
-- качаний, каждое — пауза pause и качание rock. Возвращает номер идущего качания (1…count; 0 — пауза или всё уже
-- откачалось), долю этого качания 0…1 и пора ли щёлкнуть (все качания позади).
function CaptureScene.Rock(after: number, count: number, pause: number, rock: number): (number, number, boolean)
	local cycle = pause + rock
	if cycle <= 0 or after ~= after then
		return 0, 0, cycle <= 0
	end
	local n = math.floor(math.max(0, after) / cycle)
	if n >= count then
		return 0, 0, true
	end
	local phase = after - n * cycle
	if phase > pause and rock > 0 then
		return n + 1, math.min(1, (phase - pause) / rock), false
	end
	return 0, 0, false
end

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

-- Сплющивание Ловибума на щелчке (Show.Scene.Squash) через u секунд после щелчка: множители (вширь, ввысь). За In
-- — до Wide × Flat; за Back — назад с перехлёстом Overshoot (первая половина) и к 1 (вторая). До щелчка и после — 1, 1.
function CaptureScene.Squash(u: number): (number, number)
	local q = Scene.Squash
	local k
	if type(u) ~= "number" or u ~= u or u < 0 or u >= q.In + q.Back then
		return 1, 1
	elseif u < q.In then
		k = smooth(u / q.In)
	else
		local v = (u - q.In) / q.Back
		k = if v < 0.5 then 1 + (-q.Overshoot - 1) * smooth(v / 0.5) else -q.Overshoot * (1 - smooth((v - 0.5) / 0.5))
	end
	return 1 + (q.Wide - 1) * k, 1 + (q.Flat - 1) * k
end

-- Пропуск касанием (ответ 3 владельца): обычная и редкая — сразу, эпичная и босс — не раньше SkipAfter секунд.
function CaptureScene.SkipAllowed(tier: string, t: number): boolean
	local s = Scene.Tiers[tier] or Scene.Tiers.Common
	return type(t) == "number" and t == t and t >= s.SkipAfter
end

-- Жест такта перед раскрытием (D79; D82 п. 8, владелец 2026-12-04): жест — у каждого существа, у которого он придуман в
-- концепте (запись CaptureVfx.Gag и скелет со своими клипами, на чьих суставах он играет), независимо от редкости и
-- ступени сцены; без жеста — подскок ("Hop"). Босс (itemId = nil) — подскок. Возвращает вид и запись жеста.
function CaptureScene.GestureOf(itemId: string?): (string, any?)
	if type(itemId) ~= "string" then
		return "Hop", nil
	end
	local gag = (CaptureVfx :: any).Gag[itemId]
	local rig = CreatureRigs[itemId]
	if gag and rig and rig.Clips then
		return gag.Kind, gag
	end
	return "Hop", nil
end

return CaptureScene
