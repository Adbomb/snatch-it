-- Свой персонаж не падает (D128): состояния Humanoid «FallingDown» и «Ragdoll» выключены — после приземления, прыжка и
-- удара он встаёт на ноги, а не лежит. Нокаут — PlatformStand (PvpController), он не меняется. Состояния своего
-- персонажа считает его клиент, поэтому выключает их тоже он. Ни от чего не зависит.

local Players = game:GetService("Players")

local player = Players.LocalPlayer
local WAIT = 10 -- секунд ждать Humanoid
local OFF = { Enum.HumanoidStateType.FallingDown, Enum.HumanoidStateType.Ragdoll }

local UprightController = {}

local function steady(character: Model)
	local humanoid = character:WaitForChild("Humanoid", WAIT)
	if humanoid and humanoid:IsA("Humanoid") then
		for _, state in OFF do
			humanoid:SetStateEnabled(state, false)
		end
	end
end

function UprightController.Init()
	player.CharacterAdded:Connect(steady)
	if player.Character then
		task.spawn(steady, player.Character)
	end
end

return UprightController
