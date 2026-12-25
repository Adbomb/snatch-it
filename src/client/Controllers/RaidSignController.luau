-- Знак над чужим музеем в Судную ночь (D126 п. 10): слово OPEN, DOOR, SAFE, ROBBED или EMPTY над дорожкой к воротам.
-- Какой — решает сервер: атрибут участка RaidSign (Services/RaidSignService), вне Судной ночи его нет. У своего музея
-- знака нет; нет его и у музея, внутри или на крыше которого камера: через ворота он был бы виден сзади. Стены его
-- закрывают, как и имя хозяина (OwnerTagController). Прячется слово, а не слой: слои подписей включают и выключают
-- сцены броска.
-- Зависит от Shared/Loc, Shared/MuseumSpace, Config/UITokens.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Loc = require(Shared:WaitForChild("Loc"))
local MuseumSpace = require(Shared:WaitForChild("MuseumSpace"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))

local player = Players.LocalPlayer
local T = UITokens.RaidSign
local TEXTS = {
	Open = "RaidSign.Open",
	Door = "RaidSign.Door",
	Safe = "RaidSign.Safe",
	Robbed = "RaidSign.Robbed",
	Empty = "RaidSign.Empty",
}

local RaidSignController = {}

local shown: { [TextLabel]: { floorOrigin: CFrame } } = {} -- слово → музей: сейчас есть что показать
local watching = false

local function place()
	local camera = workspace.CurrentCamera
	for label, plot in shown do
		label.Visible = not (camera and MuseumSpace.WithinLocal(MuseumSpace.Local(plot, camera.CFrame.Position)))
	end
end

-- Пока есть хоть один знак — смотреть, не внутри ли камера.
local function watch()
	if watching then
		return
	end
	watching = true
	task.spawn(function()
		while next(shown) do
			place()
			task.wait(T.Check)
		end
		watching = false
	end)
end

local function build(plot: Instance, floor: BasePart)
	local point = Instance.new("Attachment")
	point.Name = "RaidSign"
	point.Position = T.At
	point.Parent = floor

	local gui = Instance.new("BillboardGui")
	gui.Name = "RaidSign_" .. plot.Name
	gui.Adornee = point
	gui.Size = UDim2.new(T.Studs.X, T.Pixels.X, T.Studs.Y, T.Pixels.Y)
	gui.SizeOffset = Vector2.new(0, -0.5) -- точка — верх знака
	gui.LightInfluence = 0
	gui.Brightness = T.Brightness
	gui.MaxDistance = T.MaxDistance
	gui.ResetOnSpawn = false

	local label = Instance.new("TextLabel")
	label.Name = "Sign"
	label.BackgroundTransparency = 1
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromScale(0.5, 0.5)
	label.Size = UDim2.new(1, -2 * T.Stroke, 1, 0)
	label.FontFace = UITokens.Fonts.Translated
	label.TextScaled = true
	label.Visible = false
	label.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Color = UITokens.OwnerTag.RingDark
	stroke.Thickness = T.Stroke
	stroke.Parent = label

	local function refresh()
		local kind = plot:GetAttribute("RaidSign")
		local owner = plot:GetAttribute("OwnerUserId")
		local key = TEXTS[kind]
		if key and owner ~= 0 and owner ~= player.UserId then
			label.TextColor3 = T.Colors[kind]
			Loc.Set(label, Loc.Msg(key))
			shown[label] = { floorOrigin = floor.CFrame }
			place()
			watch()
		else
			shown[label] = nil
			label.Visible = false
		end
	end
	plot:GetAttributeChangedSignal("RaidSign"):Connect(refresh)
	plot:GetAttributeChangedSignal("OwnerUserId"):Connect(refresh)
	refresh()
	gui.Parent = player:WaitForChild("PlayerGui")
end

function RaidSignController.Init()
	local function track(plot: Instance)
		local floor = plot:WaitForChild("Floor", 30)
		if floor and floor:IsA("BasePart") then
			build(plot, floor)
		end
	end
	task.spawn(function()
		local plots = workspace:WaitForChild("World"):WaitForChild("Plots")
		plots.ChildAdded:Connect(track)
		for _, plot in plots:GetChildren() do
			task.spawn(track, plot)
		end
	end)
end

return RaidSignController
