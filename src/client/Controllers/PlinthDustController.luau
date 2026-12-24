-- Немного пыли, когда Легендарный места 21 переходит между крышей и тумбой у входа (D118, только музей с тумбой): на
-- старом и новом месте сразу, без вспышек и звука. Знак — атрибут участка PlinthMovedAt (MuseumService). На низкой графике
-- пыли нет. Частицы — Config/CaptureVfx, событие Plinth (не больше 120 на все музеи).
-- Зависит от World/CaptureVfx, Shared/RoofSlots, Config/MuseumSet.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local MuseumSet = require(Shared:WaitForChild("Config"):WaitForChild("MuseumSet"))
local RoofSlots = require(Shared:WaitForChild("RoofSlots"))
local CaptureVfx = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("CaptureVfx"))

local SPREAD = 10 -- от середины места до точек пыли по x и z, стадов
local LIFT = 4 -- точки пыли выше места: снизу, с площади, край тумбы и карниз крыши закрывали бы клубы
local WHITE = Color3.new(1, 1, 1) -- цвет пыли — свой у слоя Dust

local PlinthDustController = {}

local function puff(plot: Instance)
	local origin, index = plot:GetAttribute("FloorOrigin"), plot:GetAttribute("PlotIndex")
	local spec = if type(index) == "number" then MuseumSet.Map.Plots[index] else nil
	if typeof(origin) ~= "CFrame" or not spec or CaptureVfx.Low() then
		return
	end
	for _, locked in { false, true } do
		local at = RoofSlots.Place(RoofSlots.Slot(1), origin, 0, spec.side, index :: number, locked)
		for _, x in { -SPREAD, SPREAD } do
			for _, z in { -SPREAD, SPREAD } do
				CaptureVfx.Event(workspace, "Plinth", (at * CFrame.new(x, LIFT, z)).Position, WHITE)
			end
		end
	end
end

function PlinthDustController.Init()
	if not RoofSlots.AtPlinth(RoofSlots.Slot(1), false) then
		return
	end
	local plots = workspace:WaitForChild("World"):WaitForChild("Plots")
	local function watch(plot: Instance)
		plot:GetAttributeChangedSignal("PlinthMovedAt"):Connect(function()
			puff(plot)
		end)
	end
	plots.ChildAdded:Connect(watch)
	for _, plot in plots:GetChildren() do
		watch(plot)
	end
end

return PlinthDustController
