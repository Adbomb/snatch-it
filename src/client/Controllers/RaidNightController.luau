-- Судная ночь заметна всем (D119 п. 4): в начале подготовки и ночи — крупная строка сверху, в саму ночь синеет небо
-- (World/RaidSky). Фаза — атрибут Phase у ReplicatedStorage (TimeService). Вошёл посреди ночи — небо синее сразу, строки
-- «осталось 2 минуты» задним числом нет. Зависит от Controllers/AnnounceController, World/RaidSky.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local AnnounceController = require(script.Parent:WaitForChild("AnnounceController"))
local RaidSky = require(Client:WaitForChild("World"):WaitForChild("RaidSky"))

local TEXTS = {
	Preparation = "Raid Night in 2 minutes! Protect your museum!",
	DoomNight = "Raid Night! Guard your monsters!",
}

local RaidNightController = {}

function RaidNightController.Init()
	RaidSky.Hold("Night", ReplicatedStorage:GetAttribute("Phase") == "DoomNight")
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(function()
		local phase = ReplicatedStorage:GetAttribute("Phase")
		RaidSky.Hold("Night", phase == "DoomNight")
		local text = TEXTS[phase]
		if text then
			AnnounceController.Show(text, "Raid")
		end
	end)
end

return RaidNightController
