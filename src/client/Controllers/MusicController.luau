-- Музыка у игрока (владелец 2026-11-29, по видео-образцу): постоянная петля лобби; на шкале, замахе и полёте — трек
-- броска; на ударе Ловибума музыка обрывается (показ идёт под звуки и тишину); когда капсула в руках — лобби
-- возвращается плавно. Только у себя (звук не реплицируется). ID и громкость — GameConfig.Sounds.Music / MusicVolume /
-- MusicFade; пусто — тишина. Все треки — в SoundGroup «Музыка»: Duck приглушает её под акцентами показа (удар
-- раскрытия, фанфары, «ПОЙМАН!» — GameConfig.Sounds.ShowMix), громкость треков при этом не трогается.
-- Лобби (дизайнер 2026-11-29): 3–4 трека по очереди (Sounds.LobbyPlaylist) с паузами Sounds.LobbyPause, на 6 дБ тише;
-- кнопка «Музыка: вкл/выкл» в меню слева (выбор — до выхода из игры).
-- Зависит от GameConfig, UI/MenuHud, UI/HudIcons.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))

local Sounds = GameConfig.Sounds
local MusicController = {}

local enabled = true
local playlistIndex = 0
local playlistToken = 0
local playlistConn: RBXScriptConnection? = nil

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

-- Трек плейлиста лобби: имя Lobby<N>, по кругу, без петли (после конца — пауза и следующий).
local function playlistId(name: string): string?
	local n = tonumber(string.match(name, "^Lobby(%d+)$"))
	local list = Sounds.LobbyPlaylist :: { string }
	return if n and list[n] then list[n] else nil
end

local function track(name: string): Sound?
	local id = playlistId(name) or (Sounds.Music :: any)[name]
	if type(id) ~= "string" or id == "" then
		return nil
	end
	local s = tracks[name]
	if not s then
		s = Instance.new("Sound")
		s.Name = "Music" .. name
		s.SoundId = id
		s.Looped = playlistId(name) == nil
		s.Volume = 0
		s.SoundGroup = musicGroup()
		s.Parent = SoundService
		tracks[name] = s
	end
	return s
end

-- Остановить трек: трек плейлиста — на паузу (после показа лобби продолжается с того же места: без повторов вступления
-- и без тишины в его начале — у треков библиотеки 0.4–0.9 с), остальные — с начала.
local function halt(s: Sound)
	if playlistId(s.Name:sub(6)) then
		s:Pause()
	else
		s:Stop()
	end
end

local function fadeTo(s: Sound, volume: number, time: number, stop: boolean)
	if time <= 0 then
		s.Volume = volume
		if stop then
			halt(s)
		end
		return
	end
	local tween = TweenService:Create(s, TweenInfo.new(time, Enum.EasingStyle.Sine), { Volume = volume })
	tween.Completed:Connect(function(state)
		if stop and state == Enum.PlaybackState.Completed and (not enabled or current ~= s.Name:sub(6)) then
			halt(s)
		end
	end)
	tween:Play()
end

-- Включить трек name: остальные гаснут за time с, он нарастает за time с (с начала, если не играл; трек плейлиста на
-- паузе — с места паузы). «Lobby» при непустом плейлисте — его текущий трек, дальше по очереди.
local playName: (string, number?) -> ()
function MusicController.Play(name: string, time: number?)
	if name == "Lobby" and #(Sounds.LobbyPlaylist :: { string }) > 0 then
		if playlistIndex == 0 then
			playlistIndex = 1
		end
		name = "Lobby" .. playlistIndex
	end
	playName(name, time)
end

playName = function(name: string, time: number?)
	local t = time or Sounds.MusicFade.Fade
	if current == name or not enabled then
		current = name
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
			if playlistId(name) and s.IsPaused and s.TimePosition > 0 and s.TimePosition < s.TimeLength - 0.5 then
				s:Resume()
			else
				s.TimePosition = 0
				s:Play()
			end
		end
		local volumeKey = if playlistId(name) then "Lobby" else name
		fadeTo(s, (Sounds.MusicVolume :: any)[volumeKey] or 0.5, t, false)
		if playlistId(name) then
			-- конец трека — пауза, затем следующий трек плейлиста (если лобби всё ещё играет)
			playlistToken += 1
			local token = playlistToken
			if playlistConn then
				playlistConn:Disconnect()
			end
			playlistConn = s.Ended:Connect(function()
				task.delay(Sounds.LobbyPause, function()
					if token == playlistToken and current == name and enabled then
						current = nil
						playlistIndex = playlistIndex % #(Sounds.LobbyPlaylist :: { string }) + 1
						MusicController.Play("Lobby", Sounds.MusicFade.Back)
					end
				end)
			end)
		end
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

-- Музыка вкл/выкл (кнопка меню): выкл — всё гаснет, Play только запоминает трек; вкл — играет запомненный.
function MusicController.SetEnabled(on: boolean)
	if enabled == on then
		return
	end
	enabled = on
	local want = current
	if not on then
		for _, s in tracks do
			if s.IsPlaying then
				fadeTo(s, 0, 0.3, true)
			end
		end
	else
		current = nil
		if want then
			playName(want, Sounds.MusicFade.Back)
		end
	end
end

function MusicController.IsEnabled(): boolean
	return enabled
end

-- Кнопка «Музыка» в меню слева: значок — нота или перечёркнутая нота.
local function addButton()
	local Client = script.Parent.Parent
	local MenuHud = require(Client:WaitForChild("UI"):WaitForChild("MenuHud"))
	local HudIcons = require(Client:WaitForChild("UI"):WaitForChild("HudIcons"))
	local onImage = HudIcons.Get("MusicOn")
	local offImage = HudIcons.Get("MusicOff")
	local button: GuiButton
	button = MenuHud.Add("Music", "Музыка", "purple", 5, function()
		MusicController.SetEnabled(not enabled)
		local from, to = if enabled then offImage else onImage, if enabled then onImage else offImage
		for _, d in button:GetDescendants() do
			if d:IsA("ImageLabel") and d.Image == from then
				d.Image = to
			end
		end
		button:SetAttribute("Label", if enabled then "Музыка: вкл" else "Музыка: выкл")
	end, { icon = "MusicOn" })
	button:SetAttribute("Label", "Музыка: вкл")
end

function MusicController.Init()
	MusicController.Play("Lobby", Sounds.MusicFade.Back)
	task.spawn(addButton)
end

return MusicController
