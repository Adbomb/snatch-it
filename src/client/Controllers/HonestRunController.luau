-- Самописец честного прогона (D133), только Studio, пока стоит атрибут Workspace.HonestRun: пишет в журнал строками
-- [Honest] то, чего в игре быть не должно, — игрок упал (состояние Humanoid и наклон корня), под ним нет пола, его
-- перенесло. Застревания печатает DevWalkController, фазы и причину тихой ночи — сервер (Util/HonestRun). Пока игра
-- держит игрока сама (пушка, полёт, показ, нокаут), не пишет. Ничего не чинит и не меняет.
-- Зависит от DevWalkController, Config/UITokens (DevWalk).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local UITokens = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("UITokens"))
local DevWalkController = require(script.Parent:WaitForChild("DevWalkController"))

local player = Players.LocalPlayer
local Honest = UITokens.DevWalk.Honest
local FALLEN = {
	[Enum.HumanoidStateType.FallingDown] = true,
	[Enum.HumanoidStateType.Ragdoll] = true,
	[Enum.HumanoidStateType.Physics] = true,
	[Enum.HumanoidStateType.PlatformStanding] = true,
	[Enum.HumanoidStateType.Dead] = true,
}

local HonestRunController = {}

local function on(): boolean
	return workspace:GetAttribute("HonestRun") == true
end

local function tilt(root: BasePart): number
	return math.deg(math.acos(math.clamp(root.CFrame.UpVector.Y, -1, 1)))
end

local function write(what: string, root: BasePart)
	print(
		("[Honest] %.1f с · %s · %s · место %s · наклон %.0f° · в руках: %s"):format(
			workspace.DistributedGameTime,
			tostring(ReplicatedStorage:GetAttribute("Phase")),
			what,
			DevWalkController.Place(root.Position),
			tilt(root),
			tostring(player:GetAttribute("CarryingItemId"))
		)
	)
end

local function watch(character: Model)
	local root = character:WaitForChild("HumanoidRootPart", Honest.Wait)
	local humanoid = character:WaitForChild("Humanoid", Honest.Wait)
	if not (root and root:IsA("BasePart") and humanoid and humanoid:IsA("Humanoid")) then
		return
	end
	humanoid.StateChanged:Connect(function(_, new)
		if on() and FALLEN[new] and not DevWalkController.Held() then
			write("упал: " .. new.Name, root)
		end
	end)
	local params = RaycastParams.new()
	params.FilterDescendantsInstances = { character }
	local last, tilted, lost = root.Position, 0, 0
	local said = { tilt = false, floor = false }
	local loop: RBXScriptConnection
	loop = RunService.Heartbeat:Connect(function(dt)
		if not character.Parent then
			loop:Disconnect()
			return
		end
		local at = root.Position
		local from = last
		last = at
		if not on() then
			return
		end
		local held = DevWalkController.Held()
		if (at - from).Magnitude > Honest.Jump then
			write(
				("перенос из %s%s"):format(
					DevWalkController.Place(from),
					if held then ", ведёт игра" else ""
				),
				root
			)
		end
		tilted = if not held and tilt(root) > Honest.Tilt then tilted + dt else 0
		if tilted > Honest.TiltTime and not said.tilt then
			write("лежит или наклонён", root)
		end
		said.tilt = tilted > Honest.TiltTime
		local floor = workspace:Raycast(at, Vector3.new(0, -Honest.Floor, 0), params)
		lost = if not held and not floor then lost + dt else 0
		if lost > Honest.FloorTime and not said.floor then
			write("под ногами нет пола", root)
		end
		said.floor = lost > Honest.FloorTime
	end)
end

function HonestRunController.Init()
	if not RunService:IsStudio() then
		return
	end
	player.CharacterAdded:Connect(watch)
	if player.Character then
		task.spawn(watch, player.Character)
	end
end

return HonestRunController
