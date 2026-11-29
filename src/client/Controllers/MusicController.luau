-- Музыка у игрока (владелец 2026-11-29, по видео-образцу): постоянная петля лобби; на шкале, замахе и полёте — трек
-- броска; на ударе Ловибума музыка обрывается (показ идёт под звуки и тишину); когда капсула в руках — лобби
-- возвращается плавно. Только у себя (звук не реплицируется). ID и громкость — GameConfig.Sounds.Music / MusicVolume /
-- MusicFade; пусто — тишина. Все треки — в SoundGroup «Музыка»: Duck приглушает её под акцентами показа (удар
-- раскрытия, фанфары, «ПОЙМАН!» — GameConfig.Sounds.ShowMix), громкость треков при этом не трогается.
-- Зависит от GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))

local Sounds = GameConfig.Sounds
local MusicController = {}

local tracks: { [string]: Sound } = {}
local current: string? = nil
local group: SoundGroup? = nil
local duckToken = 0

local function musicGroup(): SoundGroup
	if not group then
		local g = Instance.new("SoundGroup")
		g.Name = "Музыка"
		g.Volume = 1
		g.Parent = SoundService
		group = g
	end
	return group :: SoundGroup
end

local function track(name: string): Sound?
	local id = (Sounds.Music :: any)[name]
	if type(id) ~= "string" or id == "" then
		return nil
	end
	local s = tracks[name]
	if not s then
		s = Instance.new("Sound")
		s.Name = "Music" .. name
		s.SoundId = id
		s.Looped = true
		s.Volume = 0
		s.SoundGroup = musicGroup()
		s.Parent = SoundService
		tracks[name] = s
	end
	return s
end

local function fadeTo(s: Sound, volume: number, time: number, stop: boolean)
	if time <= 0 then
		s.Volume = volume
		if stop then
			s:Stop()
		end
		return
	end
	local tween = TweenService:Create(s, TweenInfo.new(time, Enum.EasingStyle.Sine), { Volume = volume })
	tween.Completed:Connect(function(state)
		if stop and state == Enum.PlaybackState.Completed and current ~= s.Name:sub(6) then
			s:Stop()
		end
	end)
	tween:Play()
end

-- Включить трек name: остальные гаснут за time с, он нарастает за time с (с начала, если не играл).
function MusicController.Play(name: string, time: number?)
	local t = time or Sounds.MusicFade.Fade
	if current == name then
		return
	end
	current = name
	for other, s in tracks do
		if other ~= name and s.IsPlaying then
			fadeTo(s, 0, t, true)
		end
	end
	local s = track(name)
	if s then
		if not s.IsPlaying then
			s.TimePosition = 0
			s:Play()
		end
		fadeTo(s, (Sounds.MusicVolume :: any)[name] or 0.5, t, false)
	end
end

-- Выключить всю музыку: time = 0 — обрыв (удар Ловибума).
function MusicController.Stop(time: number?)
	current = nil
	for _, s in tracks do
		if s.IsPlaying then
			fadeTo(s, 0, time or 0, true)
		end
	end
end

-- Приглушить музыку до factor (доля громкости) на hold с: вход — fadeIn, выход — fadeOut.
function MusicController.Duck(factor: number, hold: number, fadeIn: number, fadeOut: number)
	local g = musicGroup()
	duckToken += 1
	local token = duckToken
	TweenService:Create(g, TweenInfo.new(fadeIn, Enum.EasingStyle.Sine), { Volume = factor }):Play()
	task.delay(fadeIn + hold, function()
		if token == duckToken then
			TweenService:Create(g, TweenInfo.new(fadeOut, Enum.EasingStyle.Sine), { Volume = 1 }):Play()
		end
	end)
end

function MusicController.Init()
	MusicController.Play("Lobby", Sounds.MusicFade.Back)
end

return MusicController
