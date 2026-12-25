-- Ночь заметна всем (D119 п. 4, D126 п. 11): в начале подготовки, Судной и лунной (любой обычной) ночи — крупная строка
-- сверху, ночью синеет небо (World/RaidSky; лунной — вполсилы). Фаза — атрибут Phase у ReplicatedStorage (TimeService).
-- Вошёл посреди ночи — небо синее сразу, строки задним числом нет.
-- Зависит от Controllers/AnnounceController, World/RaidSky, Config/UITokens.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Client = script.Parent.Parent
local AnnounceController = require(script.Parent:WaitForChild("AnnounceController"))
local RaidSky = require(Client:WaitForChild("World"):WaitForChild("RaidSky"))
local UITokens = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("UITokens"))

local TEXTS = {
	Preparation = "Raid Night in 2 minutes! Protect your museum!",
	DoomNight = "Raid Night! Guard your monsters!",
	Night = "Moon Night! Luck x2!",
}
local SKY = { DoomNight = 1, Night = UITokens.RaidSky.Moon } -- доля синевы неба

local RaidNightController = {}

function RaidNightController.Init()
	RaidSky.Hold("Night", SKY[ReplicatedStorage:GetAttribute("Phase")] or 0)
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(function()
		local phase = ReplicatedStorage:GetAttribute("Phase")
		RaidSky.Hold("Night", SKY[phase] or 0)
		local text = TEXTS[phase]
		if text then
			AnnounceController.Show(text, "Raid")
		end
	end)
end

return RaidNightController
