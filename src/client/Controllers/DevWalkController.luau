-- Ходьба пешком для честного прогона (D133), только Studio. DevTools «DevWalk <userId> <куда>» ставит игроку атрибут
-- DevWalk, а этот модуль ведёт персонажа, как палец на джойстике: каждый кадр Player:Move после PlayerModule. Положение,
-- скорость и CFrame персонажа не трогает. Путь — PathfindingService, камера поворачивает за шагом, как её повернул бы
-- игрок (подсказки видны только в кадре). Пока игра держит игрока (пушка, полёт, показ, поимка, нокаут, капкан), шаги не
-- подаются и застрявшим он не считается; отпустила — путь считается заново.
--   DevWalk: «<номер> point x y z» | «<номер> box x y z ширина глубина» (подойти к предмету с доступной стороны) |
--     «<номер> strip x y z» (полоса броска: конец пути — посадка в пушку) | «<номер> ahead сколько» | «<номер> stop»;
--   DevWalkState: «идёт» | «пришёл …» | «застрял …» | «остановлен». За Walk.StuckAfter с не сдвинулся — печатает место и
--     останавливается: в честном прогоне это баг, переносом его не обходят;
--   DevPrompt: удержать показанную подсказку, как палец: "" — ближайшую, иначе — по части надписи; ответ — DevPromptState.
-- Зависит от ThrowController, Config/UITokens (DevWalk).

local PathfindingService = game:GetService("PathfindingService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local UITokens = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("UITokens"))
local ThrowController = require(script.Parent:WaitForChild("ThrowController"))

local player = Players.LocalPlayer
local Walk = UITokens.DevWalk
local MOVE, TURN = "DevWalkMove", "DevWalkTurn"
local HELD = { "InCannon", "InFlight", "Catching", "Knocked", "Snared" }

type Goal = { kind: string, at: Vector3, half: Vector3, started: number }
local goal: Goal? = nil
local points: { PathWaypoint } = {}
local index = 1
local planning = false
local wasHeld = false
local heading: Vector3? = nil -- куда идём: туда же поворачивает камера
local anchorAt, anchorSince = Vector3.zero, 0 -- где и с какого времени стоим почти на месте
local shown: { [ProximityPrompt]: boolean } = {}

local DevWalkController = {}

local function body(): (BasePart?, Humanoid?)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return if root and root:IsA("BasePart") then root else nil, humanoid
end

local function flat(v: Vector3): Vector3
	return Vector3.new(v.X, 0, v.Z)
end

function DevWalkController.Place(at: Vector3): string
	return ("%.1f, %.1f, %.1f"):format(at.X, at.Y, at.Z)
end

-- Игра держит игрока сама: пушка, полёт, показ, поимка, нокаут, капкан.
function DevWalkController.Held(): boolean
	for _, name in HELD do
		local value = player:GetAttribute(name)
		if value ~= nil and value ~= false then
			return true
		end
	end
	return ThrowController.Busy()
end

local function say(text: string)
	player:SetAttribute("DevWalkState", text)
	print("[DevWalk] " .. text)
end

local function finish(word: string)
	local root = body()
	local now = goal
	goal, heading = nil, nil
	points = {}
	player:Move(Vector3.zero, false)
	if now and root then
		say(("%s: %s, за %.1f с"):format(word, DevWalkController.Place(root.Position), os.clock() - now.started))
	else
		say(word)
	end
end

-- Точки, к которым можно подойти: сама цель, а у предмета — четыре его стороны, ближняя первой.
local function doors(g: Goal, from: Vector3): { Vector3 }
	if g.kind ~= "box" then
		return { g.at }
	end
	local list = {
		g.at + Vector3.new(g.half.X, 0, 0),
		g.at - Vector3.new(g.half.X, 0, 0),
		g.at + Vector3.new(0, 0, g.half.Z),
		g.at - Vector3.new(0, 0, g.half.Z),
	}
	table.sort(list, function(a, b)
		return (a - from).Magnitude < (b - from).Magnitude
	end)
	return list
end

local function plan()
	local g, root = goal, body()
	if not g or not root or planning then
		return
	end
	planning = true
	local found: { PathWaypoint }? = nil
	for _, target in doors(g, root.Position) do
		local path = PathfindingService:CreatePath(Walk.Agent)
		local ok = pcall(path.ComputeAsync, path, root.Position, target)
		if ok and path.Status == Enum.PathStatus.Success then
			found = path:GetWaypoints()
			break
		end
	end
	planning = false
	if goal ~= g then
		return
	end
	if not found then -- прямой ход: упрётся — напечатает место
		print("[DevWalk] путь не найден, иду прямо: " .. DevWalkController.Place(g.at))
		found = { PathWaypoint.new(g.at, Enum.PathWaypointAction.Walk) }
	end
	points, index = found :: { PathWaypoint }, 1
	anchorAt, anchorSince = root.Position, os.clock()
end

-- Кадр ходьбы: после PlayerModule, иначе он обнулит шаг.
local function step()
	local g = goal
	if not g then
		return
	end
	local root, humanoid = body()
	if not root or not humanoid or humanoid.Health <= 0 then
		wasHeld = true
		return
	end
	if g.kind == "strip" and player:GetAttribute("InCannon") == true then
		finish("пришёл, в пушке")
		return
	end
	if DevWalkController.Held() then
		wasHeld, heading = true, nil
		return
	end
	if wasHeld then -- отпустила: игра могла перенести
		wasHeld = false
		points = {}
		task.spawn(plan)
	end
	local point = points[index]
	if not point then
		if not planning then
			finish("пришёл")
		end
		return
	end
	local last = index == #points
	local near = math.max(if last then Walk.NearLast else Walk.Near, humanoid.WalkSpeed * Walk.NearTime)
	local way = flat(point.Position - root.Position)
	if way.Magnitude <= near then
		index += 1
		return -- следующая точка — со следующего кадра
	end
	if point.Action == Enum.PathWaypointAction.Jump then
		humanoid.Jump = true
	end
	heading = way.Unit
	player:Move(way.Unit, false)
	local now = os.clock()
	if (root.Position - anchorAt).Magnitude > Walk.StuckMove then
		anchorAt, anchorSince = root.Position, now
	elseif now - anchorSince > Walk.StuckAfter then
		finish(("застрял на пути к %s"):format(DevWalkController.Place(point.Position)))
	end
end

-- Камера плавно поворачивает за шагом: ведёт её по-прежнему игра, меняется только взгляд.
local function turn(dt: number)
	local camera = workspace.CurrentCamera
	if not heading or camera.CameraType ~= Enum.CameraType.Custom then
		return
	end
	local look = flat(camera.CFrame.LookVector)
	if look.Magnitude < 1e-3 then
		return
	end
	local angle = math.atan2(look.Unit:Cross(heading).Y, look.Unit:Dot(heading))
	local most = Walk.TurnSpeed * dt
	camera.CFrame = CFrame.new(camera.CFrame.Position)
		* CFrame.Angles(0, math.clamp(angle, -most, most), 0)
		* camera.CFrame.Rotation
end

local function read(line: any)
	if type(line) ~= "string" then
		return
	end
	local words = string.split(line, " ")
	local function number(i: number): number
		return tonumber(words[i]) or 0
	end
	local kind = words[2]
	if kind == "stop" then
		finish("остановлен")
		return
	end
	local root = body()
	if not root then
		say("нет персонажа")
		return
	end
	local at = Vector3.new(number(3), number(4), number(5))
	if kind == "ahead" then
		at = root.Position + flat(root.CFrame.LookVector).Unit * number(3)
	end
	goal = {
		kind = kind,
		at = at,
		half = Vector3.new(number(6), 0, number(7)),
		started = os.clock(),
	}
	points, wasHeld = {}, false
	say("идёт")
	if kind == "ahead" then
		points, index = { PathWaypoint.new(at, Enum.PathWaypointAction.Walk) }, 1
		anchorAt, anchorSince = root.Position, os.clock()
	else
		planning = false
		task.spawn(plan)
	end
end

-- Удержать показанную подсказку, как палец. text — часть надписи («» — ближайшая).
local function hold(text: string)
	local root = body()
	local best: ProximityPrompt?, distance = nil, math.huge
	for prompt in shown do
		local parent = prompt.Parent
		local words = prompt.ActionText .. " " .. prompt.ObjectText
		if not prompt.Enabled or not parent or not root or not string.find(words, text, 1, true) then
			continue
		end
		local at = if parent:IsA("Attachment")
			then parent.WorldPosition
			elseif parent:IsA("PVInstance") then parent:GetPivot().Position
			else root.Position
		if (at - root.Position).Magnitude < distance then
			best, distance = prompt, (at - root.Position).Magnitude
		end
	end
	if not best then
		player:SetAttribute("DevPromptState", "подсказки нет")
		return
	end
	local name = best.ActionText
	player:SetAttribute("DevPromptState", "держу: " .. name)
	best:InputHoldBegin()
	task.wait(best.HoldDuration + Walk.HoldSpare)
	best:InputHoldEnd()
	player:SetAttribute("DevPromptState", "нажато: " .. name)
end

function DevWalkController.Init()
	if not RunService:IsStudio() then
		return
	end
	RunService:BindToRenderStep(MOVE, Enum.RenderPriority.Input.Value + 1, step)
	RunService:BindToRenderStep(TURN, Enum.RenderPriority.Camera.Value - 1, turn)
	ProximityPromptService.PromptShown:Connect(function(prompt)
		shown[prompt] = true
	end)
	ProximityPromptService.PromptHidden:Connect(function(prompt)
		shown[prompt] = nil
	end)
	player:GetAttributeChangedSignal("DevWalk"):Connect(function()
		read(player:GetAttribute("DevWalk"))
	end)
	player:GetAttributeChangedSignal("DevPrompt"):Connect(function()
		local text = player:GetAttribute("DevPrompt")
		if type(text) == "string" then
			player:SetAttribute("DevPrompt", nil)
			hold(text)
		end
	end)
end

return DevWalkController
