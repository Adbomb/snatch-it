-- Звук сцены поимки D79 по меткам (шаг 6, план docs/CAPTURE_SCENE_PLAN.md §3.4): подсказки GameConfig.Sounds.Scene
-- [ступень] — { at = метка, dt = с после неё, id, volume, stop? = метка обрыва, byFloor? = { этаж = id } } — звучат,
-- когда показ доходит до метки сцены (Shared/CaptureScene.Timeline / Order), а не по времени от удара: длина ступени,
-- замедление и остановка кадра синхрон не ломают. Дорожки v5 первого акта в новой сцене не играют (ThrowController),
-- второй акт — дорожка ShowBoss и подсказки ступени Boss.
--   Plan(tier, floor)  — подсказки ступени по порядку (чистая функция): метка, dt, якорь, задержка от якоря, id (этаж —
--                        byFloor), громкость, обрыв;
--   Begin(tier, floor) — новая сцена или второй акт (Boss): звучащее от прежней ступени затухает за SceneFade.Switch;
--   Mark(mark)         — показ дошёл до метки: её подсказки (dt — в настоящем времени), обрыв звуков, чья метка обрыва
--                        не позже неё; метки, через которые показ перескочил (пропуск касанием), отмечаются молча, а
--                        отложенные подсказки раньше этой метки отменяются; повтор метки и чужая метка — ничего;
--   Mutes(key)         — отдельный звук показа (ThrowController.sound) молчит: его место заняли подсказки (первый акт,
--                        Sounds.SceneMutes);
--   Active(), Tier()   — идёт ли сцена с подсказками и какая ступень;
--   Clear()            — конец показа: звучащее затухает за SceneFade.End, отложенное отменяется;
--   SetGroup(group), Preload() — SoundGroup «Показ» и звуки всех подсказок заранее (ThrowController.Init).
-- Подсказку на метке, которую показ сам не отмечает (не в Fired: Plates, Name, OneIn, метки второго акта кроме Start и
-- Caught), ведёт ближайшая предыдущая отмеченная метка с задержкой — разницей их времён в Timeline.
-- Журнал синхрона (OnLog → ThrowController.syncMark → scripts/audio/autocheck.py --synclog): запись
-- «<метка>+<dt>@Scene<ступень>@<опоздание, с>» — насколько звук вступил позже своей метки (+ dt); в журнале дорожек на
-- этом месте — позиция дорожки.
-- Hooks — воспроизведение, обрыв, часы и задержка (Lune-проверка подменяет их своими).
-- Только показ у бросающего: ничего не решает и не шлёт серверу.
-- Зависит от Config/GameConfig (Sounds.Scene, SceneMutes, SceneFade), Shared/CaptureScene.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local CaptureScene = require(Shared:WaitForChild("CaptureScene"))

local Sounds = GameConfig.Sounds :: any

local CaptureCues = {}

-- Метки, которые показ отмечает сам (ThrowController: D79.Cues.Mark); Wobble1…3 — по номеру качания.
CaptureCues.Fired = {
	Land = true,
	RunStart = true,
	ToneStart = true,
	Cut = true,
	Arrive = true,
	Roll = true,
	Beat = true,
	Reveal = true,
	CaptureStart = true,
	Snap = true,
	Wobble1 = true,
	Wobble2 = true,
	Wobble3 = true,
	Click = true,
	End = true,
	Start = true,
	Caught = true,
}

export type Cue = {
	at: string, -- метка подсказки
	dt: number, -- с после метки
	anchor: string, -- метка, которую отмечает показ (сама at или ближайшая перед ней)
	delay: number, -- с от якоря до звука
	time: number, -- момент звука по часам сцены (Timeline[at] + dt)
	id: string,
	volume: number,
	stop: string?, -- метка обрыва
}

-- Подсказки ступени tier (этаж floor — для byFloor) по порядку конфига; без метки, якоря или id — пропуск.
function CaptureCues.Plan(tier: string, floor: string?): { Cue }
	local list = Sounds.Scene[tier]
	local out: { Cue } = {}
	if type(list) ~= "table" then
		return out
	end
	local marks = CaptureScene.Timeline(tier)
	local order = CaptureScene.Order(tier)
	for _, cue in list do
		local index = type(cue) == "table" and table.find(order, cue.at) or nil
		if index then
			local anchor: string? = nil
			for j = index :: number, 1, -1 do
				if CaptureCues.Fired[order[j]] then
					anchor = order[j]
					break
				end
			end
			local id = if floor
					and type(cue.byFloor) == "table"
					and cue.byFloor[floor]
				then cue.byFloor[floor]
				else cue.id
			local dt = if type(cue.dt) == "number" then cue.dt else 0
			if anchor and type(id) == "string" and id ~= "" then
				table.insert(out, {
					at = cue.at,
					dt = dt,
					anchor = anchor,
					delay = marks[cue.at] - marks[anchor] + dt,
					time = marks[cue.at] + dt,
					id = id,
					volume = if type(cue.volume) == "number" then cue.volume else 1,
					stop = if marks[cue.stop] ~= nil then cue.stop else nil,
				})
			end
		end
	end
	return out
end

-- ── воспроизведение (Hooks) ─────────────────────────────────────────────────────────────────────────────────────────
-- Банк: один загруженный Sound на Asset ID (Preload); занят (звучит или затухает) — копия, она уходит сама.
local bank: { [string]: Sound } = {}
local fading: { [Sound]: boolean } = {}
local group: SoundGroup? = nil

local function bankSound(id: string): Sound
	local s = bank[id]
	if not s then
		s = Instance.new("Sound")
		s.Name = "Cue_" .. (id:match("%d+$") or "")
		s.SoundId = id
		s.SoundGroup = group
		s.Parent = SoundService
		bank[id] = s
	end
	return s
end

-- Сыграть подсказку; started(clock) — когда звук вступил (не загружен — по загрузке). Возвращает звук.
local function play(cue: Cue, started: (number) -> ()): any
	local base = bankSound(cue.id)
	local s = base
	if base.IsPlaying or fading[base] then
		s = base:Clone()
		s.Parent = SoundService
		s.Ended:Once(function()
			s:Destroy()
		end)
		s.Stopped:Once(function()
			s:Destroy()
		end)
	end
	s.Volume = cue.volume
	s.TimePosition = 0
	s:Play()
	if s.IsLoaded then
		started(os.clock())
	else
		-- подписка, а не ожидание: звук, который так и не загрузился, не держит поток навсегда
		s.Loaded:Once(function()
			started(os.clock())
		end)
	end
	return s
end

-- Оборвать звук (fade = 0) или увести в тишину за fade с.
local function stop(s: any, fade: number)
	if s.Parent == nil then
		return -- копия уже отзвучала и убрана
	end
	if fade <= 0 or not s.IsPlaying then
		s:Stop()
		return
	end
	fading[s] = true
	TweenService:Create(s, TweenInfo.new(fade), { Volume = 0 }):Play()
	task.delay(fade, function()
		fading[s] = nil
		s:Stop()
	end)
end

CaptureCues.Hooks = {
	play = play,
	stop = stop,
	now = os.clock,
	delay = function(seconds: number, fn: () -> ())
		task.delay(seconds, fn)
	end,
}

-- Журнал синхрона: (ключ «<метка>+<dt>», «Scene<ступень>», опоздание, с); nil — не пишется.
CaptureCues.OnLog = nil :: ((string, string, number) -> ())?

-- ── сцена ───────────────────────────────────────────────────────────────────────────────────────────────────────────
type Pending = { cue: Cue, dead: boolean }
type State = {
	tier: string,
	plan: { Cue },
	marks: { [string]: number },
	position: { [string]: number }, -- место метки в Order
	order: { string },
	fired: { [string]: boolean },
	pending: { Pending },
	playing: { [any]: Cue },
}

local current: State? = nil

-- Все звуки сцены s — затухнуть за fade с; отложенные — отменить.
local function release(s: State, fade: number)
	for _, p in s.pending do
		p.dead = true
	end
	for sound in s.playing do
		CaptureCues.Hooks.stop(sound, fade)
	end
	table.clear(s.playing)
end

local function fire(s: State, cue: Cue, due: number)
	if current ~= s or (cue.stop and s.fired[cue.stop]) then
		return -- сцена сменилась или метка обрыва уже прошла (пропуск)
	end
	local tier = s.tier
	local sound = CaptureCues.Hooks.play(cue, function(at: number)
		local log = CaptureCues.OnLog
		if log then
			log(("%s+%g"):format(cue.at, cue.dt), "Scene" .. tier, at - due)
		end
	end)
	if sound then
		s.playing[sound] = cue
	end
end

function CaptureCues.Begin(tier: string, floor: string?)
	local was = current
	if was then
		release(was, Sounds.SceneFade.Switch)
	end
	local order = CaptureScene.Order(tier)
	local position = {}
	for i, mark in order do
		position[mark] = i
	end
	current = {
		tier = tier,
		plan = CaptureCues.Plan(tier, floor),
		marks = CaptureScene.Timeline(tier),
		position = position,
		order = order,
		fired = {},
		pending = {},
		playing = {},
	}
end

function CaptureCues.Mark(mark: string)
	local s = current
	if not s then
		return
	end
	local index = s.position[mark]
	if not index or s.fired[mark] then
		return
	end
	local now = CaptureCues.Hooks.now()
	-- перескок: метки, которые показ отмечает сам, пройдены молча (пропуск касанием)
	local jumped = false
	for j = 1, index - 1 do
		local earlier = s.order[j]
		if not s.fired[earlier] then
			s.fired[earlier] = true
			jumped = jumped or CaptureCues.Fired[earlier] == true
		end
	end
	s.fired[mark] = true
	for sound, cue in s.playing do
		local cut = cue.stop and s.position[cue.stop]
		if cut and cut <= index then
			CaptureCues.Hooks.stop(sound, 0)
			s.playing[sound] = nil
		end
	end
	if jumped then
		for _, p in s.pending do
			if p.cue.time < s.marks[mark] then
				p.dead = true
			end
		end
	end
	for _, cue in s.plan do
		if cue.anchor == mark then
			local due = now + cue.delay
			if cue.delay <= 0 then
				fire(s, cue, due)
			else
				local entry: Pending = { cue = cue, dead = false }
				table.insert(s.pending, entry)
				CaptureCues.Hooks.delay(cue.delay, function()
					if not entry.dead then
						entry.dead = true
						fire(s, cue, due)
					end
				end)
			end
		end
	end
end

function CaptureCues.Mutes(key: string): boolean
	local s = current
	return s ~= nil and s.tier ~= CaptureScene.BossTier and Sounds.SceneMutes[key] == true
end

function CaptureCues.Active(): boolean
	return current ~= nil
end

function CaptureCues.Tier(): string?
	return if current then current.tier else nil
end

function CaptureCues.Clear()
	local s = current
	current = nil
	if s then
		release(s, Sounds.SceneFade.End)
	end
end

function CaptureCues.SetGroup(g: SoundGroup)
	group = g
	for _, s in bank do
		s.SoundGroup = g
	end
end

-- Звуки всех подсказок всех ступеней (и byFloor) — в банк; список для ContentProvider:PreloadAsync.
function CaptureCues.Preload(): { Sound }
	local list: { Sound } = {}
	local seen: { [string]: boolean } = {}
	local function add(id: any)
		if type(id) == "string" and id ~= "" and not seen[id] then
			seen[id] = true
			table.insert(list, bankSound(id))
		end
	end
	for _, cues in Sounds.Scene do
		for _, cue in cues do
			add(cue.id)
			if type(cue.byFloor) == "table" then
				for _, id in cue.byFloor do
					add(id)
				end
			end
		end
	end
	return list
end

return CaptureCues
