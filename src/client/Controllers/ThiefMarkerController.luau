-- Метка над вором (D112): хозяин музея видит надпись «THIEF» со стрелкой над тем, кто несёт его экспонат или снимает
-- Легендарного с крыши, — сквозь стены и с любого расстояния. Кого метить, решает сервер: атрибут игрока ThiefOf =
-- UserId хозяина (Services/TheftService); метка есть только у этого хозяина.
-- Зависит от Config/UITokens, StudUI.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))

local T = UITokens.ThiefMarker
local player = Players.LocalPlayer
local markers: { [Player]: BillboardGui } = {}

local ThiefMarkerController = {}

-- Метка над головой head.
function ThiefMarkerController.Show(head: BasePart): BillboardGui
	local gui = Instance.new("BillboardGui")
	gui.Name = "ThiefMarker"
	gui.Size = UDim2.fromOffset(T.Size.X, T.Size.Y)
	gui.StudsOffsetWorldSpace = Vector3.new(0, T.Above, 0)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.Adornee = head
	for k, text in { "THIEF", "▼" } do
		UI.Text(gui, text, {
			Name = if k == 1 then "Texte" else "Fleche",
			Size = UDim2.fromScale(1, 0.5),
			Position = UDim2.fromScale(0.5, k / 2 - 0.25),
			TextSize = T.Text,
			Color = T.Color,
		})
	end
	gui.Parent = player:WaitForChild("PlayerGui")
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
	if thief == player or thief:GetAttribute("ThiefOf") ~= player.UserId or not (head and head:IsA("BasePart")) then
		return
	end
	markers[thief] = ThiefMarkerController.Show(head)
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
