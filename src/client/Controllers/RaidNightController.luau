-- Ночь заметна всем (D119 п. 4, D126 п. 11): в начале подготовки, Судной и лунной (любой обычной) ночи — крупная строка
-- сверху, ночью синеет небо (World/RaidSky; лунной — вполсилы). Фаза — атрибут Phase у ReplicatedStorage (TimeService).
-- Вошёл посреди ночи — небо синее сразу, строки задним числом нет. Тихая ночь (D126 п. 12) — своя строка вместо лунной и
-- ещё одна днём, когда круг стал тихим (атрибут RaidQuiet, D127). Кто сидит в пушке, строк сверху не видит — ему та же
-- строка уведомлением.
-- Воров на сервере нет, грабят только Робо-музей (D136) — строки не пугают, а зовут красть (SNATCH).
-- Зависит от Controllers/AnnounceController, Controllers/NotifyController, World/RaidSky, Util/Plots, Shared/GameTime,
-- Config/UITokens.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local AnnounceController = require(script.Parent:WaitForChild("AnnounceController"))
local NotifyController = require(script.Parent:WaitForChild("NotifyController"))
local Plots = require(Client:WaitForChild("Util"):WaitForChild("Plots"))
local RaidSky = require(Client:WaitForChild("World"):WaitForChild("RaidSky"))
local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameTime = require(Shared:WaitForChild("GameTime"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))

local TEXTS = {
	Preparation = "Raid Night in 2 minutes! Protect your museum!",
	DoomNight = "Raid Night! Guard your monsters!",
	Night = "Moon Night! Luck x2!",
}
local SNATCH = {
	Preparation = "Raid Night in 2 minutes! Get ready to snatch!",
	DoomNight = "Raid Night! Go snatch a monster!",
}
local QUIET = "No one to raid tonight. Moon Night! Luck x2!"
local QUIET_DAY = "No one to raid tonight" -- ещё днём: вместо подготовки
local SKY = { DoomNight = 1, Night = UITokens.RaidSky.Moon } -- доля синевы неба

local player = Players.LocalPlayer

local RaidNightController = {}

-- Строка ночи — объявлением. В пушке его слой спрятан, а удача нужна сейчас: там — уведомлением (D127). О Судной ночи —
-- всегда объявлением: из пушки в этот миг высаживают.
local function say(text: string, phase: string?)
	local seated = player:GetAttribute("InCannon") == true and player:GetAttribute("InFlight") ~= true
	if seated and phase ~= "DoomNight" then
		NotifyController.Show(text)
	else
		AnnounceController.Show(text, "Raid")
	end
end

-- Круг стал тихим (атрибут меняется раз за круг). Решено у самой ночи — промолчать: её строка скажет то же.
local function quietDay()
	local state = GameTime.Current()
	if GameTime.QuietDay(state) and state.endsAt - GameTime.Now() > UITokens.Announce.QuietLeft then
		say(QUIET_DAY)
	end
end

function RaidNightController.Init()
	RaidSky.Hold("Night", SKY[ReplicatedStorage:GetAttribute("Phase")] or 0)
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(function()
		local phase = ReplicatedStorage:GetAttribute("Phase")
		RaidSky.Hold("Night", SKY[phase] or 0)
		-- в тихом круге обычные ночи уже прошли: его ночь — последняя, вместо Судной
		local quiet = phase == "Night" and GameTime.Quiet() == GameTime.Current().cycle
		local text = if quiet then QUIET elseif Plots.Thieves() then TEXTS[phase] else SNATCH[phase] or TEXTS[phase]
		if text then
			say(text, phase)
		else
			AnnounceController.DropRaid() -- настал день: ждавшая под окном «Moon Night! Luck x2!» уже неправда
		end
	end)
	ReplicatedStorage:GetAttributeChangedSignal("RaidQuiet"):Connect(function()
		task.defer(quietDay) -- перевод времени (DevTools) приходит этим же кадром: считать уже с ним
	end)
end

return RaidNightController
