-- Метка над вором (D112): хозяин музея видит надпись «THIEF» со стрелкой над тем, кто несёт его экспонат или снимает
-- Легендарного с крыши, — сквозь стены и с любого расстояния. Кого метить, решает сервер: атрибут игрока ThiefOf =
-- UserId хозяина (Services/TheftService); метка есть только у этого хозяина. Метка стоит над самой верхней подписью
-- ноши (название и «+X/сек», их раскладывает ItemLabelController) с зазором в пикселях: на любом расстоянии и при любом
-- росте ноши надписи не накрывают друг друга. Пока ноши нет — над головой вора.
-- Зависит от Config/UITokens, Shared/LabelLayout, StudUI.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local LabelLayout = require(Shared:WaitForChild("LabelLayout"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))

local T = UITokens.ThiefMarker
local player = Players.LocalPlayer
local markers: { [Player]: BillboardGui } = {}
local shown: { [BillboardGui]: { character: Model, above: number? } } = {} -- метка → чей персонаж

local ThiefMarkerController = {}

-- Ноша в руках персонажа: деталь на сварке CarryWeld (CarryService).
local function loadOf(character: Model): BasePart?
	local root = character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		for _, joint in root:GetJoints() do
			if joint.Name == "CarryWeld" and joint:IsA("Weld") and joint.Part1 then
				return joint.Part1
			end
		end
	end
	return nil
end

-- Место метки: низ — на T.Gap px выше верха самой верхней подписи ноши.
local function place(gui: BillboardGui, character: Model, above: number?)
	local camera = Workspace.CurrentCamera
	local load = loadOf(character)
	if not load or not camera then
		gui.Adornee = (character:FindFirstChild("Head") or character.PrimaryPart) :: BasePart?
		gui.StudsOffset = Vector3.new(0, above or T.Above, 0)
		gui.SizeOffset = Vector2.zero
		return
	end
	local labels: { LabelLayout.Label } = { { lift = load.Size.Y / 2, h = 0 } } -- без подписей — над верхом ноши
	for _, child in load:GetChildren() do
		if child:IsA("BillboardGui") then
			table.insert(labels, { lift = child.StudsOffset.Y, h = child.Size.Y.Offset })
		end
	end
	local depth = math.max(camera:WorldToViewportPoint(load.Position).Z, 1)
	local studsPerPixel = 2 * math.tan(math.rad(camera.FieldOfView) / 2) / camera.ViewportSize.Y * depth
	local lift, up = LabelLayout.Over(labels, studsPerPixel, T.Gap)
	gui.Adornee = load
	gui.StudsOffset = Vector3.new(0, lift, 0)
	gui.SizeOffset = Vector2.new(0, 0.5 + up / T.Size.Y) -- в долях высоты метки: зазор в px не зависит от расстояния
end

-- Метка над вором character; above — своя высота над головой, стадов (воришка учебной ночи: он маленький, D119).
function ThiefMarkerController.Show(character: Model, above: number?): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = "ThiefMarker"
	gui.Size = UDim2.fromOffset(T.Size.X, T.Size.Y)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	for k, text in { "THIEF", "▼" } do
		UI.Text(gui, text, {
			Name = if k == 1 then "Texte" else "Fleche",
			Size = UDim2.fromScale(1, 0.5),
			Position = UDim2.fromScale(0.5, k / 2 - 0.25),
			TextSize = T.Text,
			Color = T.Color,
		})
	end
	place(gui, character, above)
	gui.Parent = player:WaitForChild("PlayerGui")
	if next(shown) == nil then
		local connection: RBXScriptConnection
		connection = RunService.RenderStepped:Connect(function()
			for marker, owner in shown do
				if marker.Parent then
					place(marker, owner.character, owner.above)
				else
					shown[marker] = nil
				end
			end
			if next(shown) == nil then
				connection:Disconnect()
			end
		end)
	end
	shown[gui] = { character = character, above = above }
	return gui
end

local function refresh(thief: Player)
	local old = markers[thief]
	if old then
		old:Destroy()
		markers[thief] = nil
	end
	local character = thief.Character
	local head = character and character:FindFirstChild("Head")
	if thief == player or thief:GetAttribute("ThiefOf") ~= player.UserId or not (character and head) then
		return
	end
	markers[thief] = ThiefMarkerController.Show(character)
end

local function watch(thief: Player)
	thief:GetAttributeChangedSignal("ThiefOf"):Connect(function()
		refresh(thief)
	end)
	thief.CharacterAppearanceLoaded:Connect(function()
		refresh(thief)
	end)
	refresh(thief)
end

function ThiefMarkerController.Init()
	Players.PlayerAdded:Connect(watch)
	Players.PlayerRemoving:Connect(function(thief)
		if markers[thief] then
			markers[thief]:Destroy()
			markers[thief] = nil
		end
	end)
	for _, other in Players:GetPlayers() do
		watch(other)
	end
end

return ThiefMarkerController
