--!strict
-- Гроза на весь сервер у этого игрока (D140 п. 2–6): когда началась и когда уходит — атрибуты ReplicatedStorage StormAt, StormBy,
-- StormCut (Services/StormService), остальное — отсюда: небо, дождь, воронка, молнии (World/ServerStorm) и музыка BossStorm.
-- Вошёл посреди грозы — всё идёт с этого места по часам сервера. Новая гроза — отсчёт заново: небо не светлеет, музыка переходит
-- за Change с. Музыка грозы главнее лобби и броска (MusicController.Cover), под своим показом поимки тише (Sounds.Storm.Duck),
-- «Музыка» выключена — не слышна.
-- У бросившего часы — его боя: Fight (начало боя) заводит BossStorm беззвучно на той же секунде, что ShowBossDog, и держит вровень;
-- в Roof он вступает (BossStormRules.OwnVolume). Небо до конца показа ведёт бой, ShowOver — конец показа: дальше — отсюда.
-- Правила — Shared/BossStormRules. Зависит от Config/BossStorm, Config/GameConfig (Sounds), MusicController,
-- World/ServerStorm, World/RaidSky, World/CaptureGrade, World/CaptureVfx.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Client = script.Parent.Parent
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Cfg = require(Shared:WaitForChild("Config"):WaitForChild("BossStorm"))
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local Rules = require(Shared:WaitForChild("BossStormRules"))
local CaptureGrade = require(Client:WaitForChild("World"):WaitForChild("CaptureGrade"))
local CaptureVfx = require(Client:WaitForChild("World"):WaitForChild("CaptureVfx"))
local MusicController = require(script.Parent:WaitForChild("MusicController"))
local RaidSky = require(Client:WaitForChild("World"):WaitForChild("RaidSky"))
local ServerStorm = require(Client:WaitForChild("World"):WaitForChild("ServerStorm"))

local StormController = {}

local LOUD = GameConfig.Sounds.TrackVolume -- громкость дорожки боя
local SOUND = GameConfig.Sounds.Storm
local MIX = GameConfig.Sounds.ShowMix
local KEEP = 5 -- с: прежнее небо держится хотя бы столько (небо боя темнеет чуть медленнее)
local SAME = 3 -- с: гроза сервера с таким расхождением начала — своя же
local player = Players.LocalPlayer

-- since — с какого os.clock звучит (nil — ещё не начала).
type Voice = { sound: Sound, gain: number, out: number?, since: number? }
-- Часы грозы: at — начало (часы сервера), cut — с какого мига уходит.
type Storm = { at: number, cut: number? }
-- Свой бой: time — секунда боя (nil — уже кончился), track — его дорожка.
export type Fight = { time: () -> number?, track: () -> Sound? }

local fight: { api: Fight, at: number, over: number?, t: number }? = nil
local current: Storm? = nil
-- Сколько неба, дождя и воронки было у прежней грозы: пока новая набирает силу, меньше не становится.
local floors = { sky = 0, rain = 0, vortex = 0 }
local lastT = 0
local voice: Voice? = nil
local old: { Voice } = {}
local bus: SoundGroup? = nil
local flashOn = 0 -- вспышка на всё небо разрешена (0 — нет): решает удар
local duck, sounding = 1, 0
local fullAt = -math.huge

local function group(): SoundGroup
	if not bus then
		local g = Instance.new("SoundGroup")
		g.Name = "Storm"
		g.Volume = 1 -- у новой SoundGroup в Roblox 0.5: без этой строки гроза вдвое тише дорожки боя
		-- те же настройки, что у группы «Показ» с дорожкой боя: одна и та же музыка звучит одинаково громко
		local comp = Instance.new("CompressorSoundEffect")
		comp.Threshold, comp.Ratio, comp.Attack, comp.Release = MIX.Threshold, MIX.Ratio, MIX.Attack, MIX.Release
		comp.Parent = g
		g.Parent = SoundService
		bus = g
	end
	return bus :: SoundGroup
end

local function soundOf(): Sound
	local s = Instance.new("Sound")
	s.Name = "MusicBossStorm"
	s.SoundId = SOUND.Id
	s.Looped = false
	s.Volume = 0
	s.SoundGroup = group()
	s.Parent = SoundService
	return s
end
local spare: Sound? = nil -- загружена заранее

local function hush(time: number)
	local v = voice
	voice = nil
	if v then
		v.out = time
		table.insert(old, v)
	end
end

local function speak()
	voice = { sound = spare or soundOf(), gain = 0, out = nil, since = nil }
	spare = nil
end

-- Держать звук на секунде want: дальше far — перескочить, рядом — скоростью.
local function hold(s: Sound, want: number, tight: number, far: number)
	local jump, speed = Rules.Hold(s.TimePosition - want, tight, far)
	if jump then
		s.TimePosition = want
	end
	s.PlaybackSpeed = speed
end

-- Какая гроза идёт сейчас: своя (бросившего) или сервера.
local function leading(now: number): Storm?
	local at, cut = ReplicatedStorage:GetAttribute("StormAt"), ReplicatedStorage:GetAttribute("StormCut")
	local server: Storm? = if type(at) == "number"
		then { at = at, cut = if type(cut) == "number" then cut else nil }
		else nil
	local own = fight
	if own then
		if not own.over then
			return { at = own.at, cut = nil }
		end
		local mine = server ~= nil
			and ReplicatedStorage:GetAttribute("StormBy") == player.UserId
			and math.abs(server.at - own.at) < SAME
		if not (server and not mine and server.at > own.at) then
			local storm =
				{ at = own.at, cut = Rules.OwnCut(if mine and server then server.cut else nil, mine, own.over) }
			if now - own.at < Cfg.Length and Rules.Left(now, storm.cut) > 0 then
				return storm
			end
		end
		fight = nil
	end
	if server and now - server.at < Cfg.Length and Rules.Left(now, server.cut) > 0 then
		return server
	end
	return nil
end

local function finish()
	if current then
		current = nil
		floors.sky, floors.rain, floors.vortex = 0, 0, 0
		lastT = 0
		hush(0.3)
		ServerStorm.End()
		RaidSky.Cover(false)
		MusicController.Cover(false, GameConfig.Sounds.MusicFade.Back)
	end
end

local function stepVoices(dt: number, now: number, t: number, storm: Storm)
	local own = fight
	local inFight = own ~= nil and not own.over
	-- свой показ поимки (музыка остановлена ударом Ловибума) — тише, но не до тишины
	duck += math.clamp(
		(if not inFight and MusicController.Hushed() then SOUND.Duck else 1) - duck,
		-dt / 0.25,
		dt / 0.6
	)
	sounding += math.clamp((if MusicController.IsEnabled() then 1 else 0) - sounding, -dt / 0.3, dt / 0.3)
	local v = voice
	if v and v.sound.IsLoaded and t < Cfg.Length then
		local s = v.sound
		local track = if inFight and own then own.api.track() else nil
		if not v.since then
			if not inFight or (track and track.IsPlaying) then
				v.since = os.clock()
				s.TimePosition = if track then track.TimePosition else t
				s:Play()
				MusicController.Cover(true, Cfg.Change)
			end
		elseif s.IsPlaying then
			if track and track.IsPlaying and t < Cfg.Roof - 0.05 then
				hold(s, track.TimePosition, 0.004, Cfg.Sync.Near) -- вровень с дорожкой боя, пока не слышна
			elseif own and math.abs(storm.at - own.at) < SAME then
				s.PlaybackSpeed = 1 -- своя уже слышна: дальше идёт сама; чужая — по часам сервера
			else
				hold(s, t, 0.03, Rules.Far(os.clock() - (v.since :: number)))
			end
		end
		local volume
		if own and (inFight or own.over and now - (own.over :: number) < Cfg.Rise + Cfg.Fall) and t >= Cfg.Roof then
			v.gain = 1
			volume = Rules.OwnVolume(if track and track.IsPlaying then track.TimePosition else t, LOUD, SOUND.Volume)
		elseif inFight then
			volume = 0
		else
			v.gain = math.min(1, v.gain + dt / (if t < Cfg.Change then 0.4 else Cfg.Change))
			volume = SOUND.Volume * v.gain
		end
		s.Volume = volume * duck * sounding * Rules.Left(now, storm.cut)
	end
end

-- Прежние голоса гаснут.
local function stepOld(dt: number)
	for i = #old, 1, -1 do
		local v = old[i]
		local s = v.sound
		s.Volume = math.max(0, s.Volume - dt / math.max(v.out or 0.3, 0.05) * SOUND.Volume)
		if s.Volume <= 0 then
			s:Stop()
			if spare then
				s:Destroy()
			else
				spare = s
			end
			table.remove(old, i)
		end
	end
end

local function step(dt: number)
	local now = workspace:GetServerTimeNow()
	local own = fight
	if own and not own.over then
		local t = own.api.time()
		if t then
			own.t, own.at = t, now - t
		end
	end
	ServerStorm.Now.own = own ~= nil and not own.over
	stepOld(dt)
	local storm = leading(now)
	if not storm then
		finish()
		return
	end
	own = fight
	local inFight = own ~= nil and not own.over
	local before = current
	if not before or math.abs(before.at - storm.at) > (if own then SAME else 0.01) then
		-- новая гроза: небо не светлее, чем было, музыка — с её начала
		if before then
			local was = now - before.at
			floors.sky = math.max(floors.sky, Rules.Sky(was))
			floors.rain = math.max(floors.rain, Rules.Rain(was))
			floors.vortex = math.max(floors.vortex, Rules.Vortex(was))
		end
		lastT = now - storm.at
		if voice then
			hush(if inFight then 0.4 else Cfg.Change)
		end
		speak()
		ServerStorm.Begin(CaptureVfx.Low())
		RaidSky.Cover(true)
	end
	current = storm
	local t = now - storm.at
	local left = Rules.Left(now, storm.cut)
	stepVoices(dt, now, t, storm)

	local function least(key: string, value: number): number
		if value >= floors[key] and t > KEEP then
			floors[key] = 0
		end
		return math.max(value, floors[key])
	end
	-- до конца боя небо ведёт он: отсюда нужна только прежняя гроза, а после Roof — эта (переход — HandOver)
	local sky = least("sky", Rules.Sky(t))
	local share = if inFight and t < Cfg.Roof then floors.sky else sky
	local less = player:GetAttribute("LessFlashes") == true
	local cam = workspace.CurrentCamera.CFrame
	local bolt = Rules.Strike(lastT, t)
	if bolt and bolt.power >= Cfg.Full and not inFight then
		-- одна вспышка на весь экран в секунду — вместе со вспышками показа
		local allowed = not less
			and os.clock() - fullAt >= 1
			and (not CaptureGrade.Active() or CaptureGrade.Allow(true))
		flashOn = if allowed then 1 else 0
		if allowed then
			fullAt = os.clock()
			ServerStorm.Strike(cam, bolt.side, bolt.power, math.floor(bolt.t * 1000))
		end
	end
	lastT = t
	local whole, clouds = Rules.Flash(t)
	ServerStorm.Paint(share * left, whole * flashOn * left, clouds * left * (if less then 0.4 else 1), inFight)
	local out = if inFight then left * Rules.Entry(t) else left
	ServerStorm.Step(
		dt,
		t,
		cam,
		least("rain", Rules.Rain(t)) * out,
		least("vortex", Rules.Vortex(t)) * out,
		clouds * (if less then 0.4 else 1)
	)
end

-- Свой бой с псом начался: небо, гром и музыку до конца показа ведёт он, гроза идёт беззвучно на той же секунде.
function StormController.Fight(api: Fight)
	local t = api.time() or 0
	fight = { api = api, at = workspace:GetServerTimeNow() - t, over = nil, t = t }
end

-- Показ кончился (или сорвался): дальше небо и музыка — отсюда, с этого же кадра.
function StormController.ShowOver()
	local own = fight
	if own and not own.over then
		own.over = workspace:GetServerTimeNow()
		step(0)
	end
end

function StormController.Init()
	spare = soundOf()
	RunService:BindToRenderStep("ServerStorm", Enum.RenderPriority.Last.Value, step)
end

return StormController
