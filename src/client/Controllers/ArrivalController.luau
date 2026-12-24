-- Вход в свой музей (D120): сервер перенёс игрока внутрь (атрибут ArriveAt, ArrivalService) — камера встаёт за спиной,
-- лицом в зал; иначе она смотрела бы туда же, куда на спавне. Точки камеры — Config/MuseumSet.Home (Eye, Look).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MuseumSet = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("MuseumSet"))

local player = Players.LocalPlayer
local NEAR = 6 -- стадов: перенос дошёл до клиента
local WAIT = 5 -- секунд ждать переноса

local ArrivalController = {}

local function face()
	local at = player:GetAttribute("ArriveAt")
	if typeof(at) ~= "CFrame" then
		return
	end
	local untilAt = os.clock() + WAIT
	while os.clock() < untilAt do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local camera = workspace.CurrentCamera
		if root and camera and (root.Position - at.Position).Magnitude < NEAR then
			if camera.CameraType == Enum.CameraType.Custom then
				camera.CFrame = CFrame.lookAt(at * MuseumSet.Home.Eye, at * MuseumSet.Home.Look)
			end
			return
		end
		task.wait()
	end
end

function ArrivalController.Init()
	player:GetAttributeChangedSignal("ArriveAt"):Connect(face)
	task.spawn(face)
end

return ArrivalController
