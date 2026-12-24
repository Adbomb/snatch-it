-- Набор музея (D117 п. 1): все числа, которые у старого музея и музея ×3 разные. Набор выбирает Config/MuseumSetName;
-- в Studio — атрибут MuseumSet у Workspace ("Old" или "X3"), если он есть. Сервер и клиент берут один и тот же набор.
--   Name   — имя набора;
--   Layout — раскладка здания (Config/MuseumLayoutB или Config/MuseumLayoutX3 — поля одинаковые);
--   остальное — Config/MuseumSets/<имя>: карта, рост, радиусы, ночь, камера, дальности.
-- GameConfig сам читает этот модуль, поэтому здесь его не подключать. Чего нет в наборе — одинаково для обоих музеев.
-- Зависит от Config/MuseumSetName, Config/MuseumSets, Config/MuseumLayoutB, Config/MuseumLayoutX3.

local RunService = game:GetService("RunService")

local MuseumLayoutB = require(script.Parent.MuseumLayoutB)
local Old = require(script.Parent.MuseumSets.Old)

export type Numbers = typeof(Old)
export type Layout = typeof(MuseumLayoutB)
export type Place = MuseumLayoutB.Place
export type Box = MuseumLayoutB.Box

local function pick(): string
	if RunService:IsStudio() then
		local own = workspace:GetAttribute("MuseumSet")
		if own == "Old" or own == "X3" then
			return own
		end
	end
	return require(script.Parent.MuseumSetName) :: string
end

local MuseumSet = {}

MuseumSet.Name = pick()
assert(MuseumSet.Name == "Old" or MuseumSet.Name == "X3", "MuseumSet: набора нет — " .. MuseumSet.Name)
local x3 = MuseumSet.Name == "X3"

local numbers: Numbers = if x3 then require(script.Parent.MuseumSets.X3) :: any else Old
MuseumSet.Layout = (if x3 then require(script.Parent.MuseumLayoutX3) :: any else MuseumLayoutB) :: Layout
MuseumSet.Map = numbers.Map
MuseumSet.Reach = numbers.Reach
MuseumSet.Defense = numbers.Defense
MuseumSet.Pvp = numbers.Pvp
MuseumSet.NightSpeed = numbers.NightSpeed
MuseumSet.Size = numbers.Size
MuseumSet.Home = numbers.Home
MuseumSet.Practice = numbers.Practice
MuseumSet.Camera = numbers.Camera
MuseumSet.See = numbers.See
MuseumSet.OwnerTag = numbers.OwnerTag
MuseumSet.Presentation = numbers.Presentation

return MuseumSet
