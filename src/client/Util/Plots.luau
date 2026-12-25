-- Участки-музеи глазами клиента (атрибуты модели — Services/PlotService): все (All), есть ли у игрока воры (Thieves) и
-- где стоит Робо-музей (Robot, D136). Воров нет — таймер, строка ночи и строка цели не пугают, а зовут красть.
-- Зависит от Shared/NeighborRules.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local NeighborRules = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("NeighborRules"))

local player = Players.LocalPlayer

local Plots = {}

function Plots.All(): { Instance }
	local world = workspace:FindFirstChild("World")
	local folder = world and world:FindFirstChild("Plots")
	return if folder then folder:GetChildren() else {}
end

-- Есть ли на сервере другой настоящий игрок с музеем: он может прийти красть.
function Plots.Thieves(): boolean
	local list = {}
	for _, plot in Plots.All() do
		table.insert(list, {
			owner = plot:GetAttribute("OwnerUserId") or 0,
			neighbor = plot:GetAttribute("Neighbor") == true,
		})
	end
	return NeighborRules.Thieves(list, player.UserId)
end

-- Участок Робо-музея; nil — робота нет.
function Plots.Robot(): Model?
	for _, plot in Plots.All() do
		if plot:GetAttribute("Neighbor") == true and (plot:GetAttribute("OwnerUserId") or 0) ~= 0 then
			return plot :: Model
		end
	end
	return nil
end

return Plots
