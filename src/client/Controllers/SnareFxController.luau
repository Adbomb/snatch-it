-- Ловушки за Robux у всех на экране (D143). Кого и на сколько поймали, решает сервер (PvpService.Snare: атрибуты игрока
-- Snared и SnareLook = "Bubble" | "Disco"); здесь — только вид, свой у каждого клиента:
--   Bubble — вор поднят над площадкой и покачивается внутри прозрачного пузыря (сустав таза, корень стоит на месте);
--   Disco — вор танцует: танец Roblox из скрипта Animate его персонажа (включает его собственный клиент — анимация сама
--   видна всем), под диско-шаром — цветной свет.
-- Плитки диско-пола и шар всех ловушек (метки DiscoTile, DiscoBall) — раз в UITokens.Defense.Disco.Period (не чаще 3 смен в
-- секунду) меняют цвет; «Less Flashes» — цвета и свет стоят. Сработавшая ловушка (атрибут модели Used) — серая, её пузыри
-- лопнули; диско-пол сервер гасит, когда вор дотанцевал. Зависит от Config/UITokens, Util/Joints.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local UITokens = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("UITokens"))
local Joints = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("Joints"))

local BUBBLE, DISCO = UITokens.Defense.Bubble, UITokens.Defense.Disco
local TILE, BALL = "DiscoTile", "DiscoBall"
local KEY = "BubbleTrap" -- смещение сустава таза (Joints)
local R6_LEGS = 2 -- стадов: ноги персонажа R6 — HipHeight их не считает
local me = Players.LocalPlayer

type Effect = {
	look: string,
	character: Model,
	root: BasePart,
	hip: Joints.Joint?,
	bubble: BasePart?,
	size: number, -- поперечник пузыря
	middle: number, -- его середина — выше корня на столько
	light: PointLight?,
	lamp: BasePart?,
	dance: AnimationTrack?,
	since: number,
	out: number?, -- отпустили: с какого момента опускается
}

local effects: { [Player]: Effect } = {}
local beat = -1 -- номер последней смены цвета

local SnareFxController = {}

local function ghost(name: string, parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Parent = parent
	return part
end

-- Стандартный танец из скрипта Animate персонажа: Animate.dance — папка с анимациями Roblox (R15 и R6).
local function dance(character: Model): AnimationTrack?
	local animate = character:FindFirstChild("Animate")
	local folder = animate and animate:FindFirstChild("dance")
	local clip = folder and folder:FindFirstChildWhichIsA("Animation")
	local animator = character:FindFirstChildWhichIsA("Animator", true)
	if not clip or not animator then
		return nil
	end
	local track = animator:LoadAnimation(clip)
	track.Looped = true
	track.Priority = Enum.AnimationPriority.Action
	track:Play()
	return track
end

local function clear(player: Player)
	local fx = effects[player]
	effects[player] = nil
	if not fx then
		return
	end
	if fx.hip and fx.hip.Parent then
		Joints.SetOffset(fx.hip, KEY, nil)
	end
	if fx.bubble then
		fx.bubble:Destroy()
	end
	if fx.lamp then
		fx.lamp:Destroy()
	end
	if fx.dance then
		fx.dance:Stop()
		fx.dance:Destroy()
	end
end

local function begin(player: Player, look: string)
	clear(player)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not character or not root or not root:IsA("BasePart") then
		return
	end
	local fx: Effect = { look = look, character = character, root = root, size = 0, middle = 0, since = os.clock() }
	if look == "Bubble" then
		-- R15: сустав таза Root; у R6 его роль — RootJoint
		fx.hip = Joints.Find(character, "Root") or Joints.Find(character, "RootJoint")
		-- пузырь — от ступней до Top: у высокого аватара он больше
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		local legs = if humanoid and humanoid.RigType == Enum.HumanoidRigType.R6 then R6_LEGS else 0
		local low = legs + (if humanoid then humanoid.HipHeight else 2) + root.Size.Y / 2 + BUBBLE.Under
		fx.size, fx.middle = low + BUBBLE.Top, (BUBBLE.Top - low) / 2
		local bubble = ghost("TrapBubble", workspace)
		bubble.Shape = Enum.PartType.Ball
		bubble.Material = Enum.Material.Glass
		bubble.Color = BUBBLE.Color
		bubble.Transparency = BUBBLE.Transparency
		bubble.Size = Vector3.one * 0.1
		fx.bubble = bubble
	else
		local lamp = ghost("DiscoLamp", workspace)
		lamp.Transparency = 1
		lamp.Size = Vector3.one * 0.2
		lamp.CFrame = root.CFrame + Vector3.new(0, DISCO.LampUp, 0)
		local light = Instance.new("PointLight")
		light.Range = DISCO.Light.Range
		light.Brightness = DISCO.Light.Brightness
		light.Color = DISCO.Colors[1]
		light.Parent = lamp
		fx.lamp, fx.light = lamp, light
		if player == me then
			fx.dance = dance(character)
		end
	end
	effects[player] = fx
end

-- Насколько вор поднят в пузыре: 0 — на полу, 1 — наверху.
local function lifted(fx: Effect, now: number): number
	local up = math.clamp((now - fx.since) / BUBBLE.Rise, 0, 1)
	local down = if fx.out then 1 - math.clamp((now - fx.out) / BUBBLE.Rise, 0, 1) else 1
	local k = math.min(up, down)
	return k * k * (3 - 2 * k)
end

local function floatUp(player: Player, fx: Effect, now: number)
	local k = lifted(fx, now)
	if fx.out and k <= 0 then
		clear(player)
		return
	end
	local swing = math.sin((now - fx.since) / BUBBLE.BobPeriod * 2 * math.pi)
	local up = Vector3.new(0, BUBBLE.Lift * k + BUBBLE.Bob * swing * k, 0)
	if fx.hip then
		-- поднять и чуть повернуть вокруг вертикали персонажа — в осях сустава
		local axis = Joints.Axis(fx.hip, fx.root.CFrame.UpVector)
		local turn = CFrame.fromAxisAngle(axis, math.rad(BUBBLE.Turn) * swing * k)
		Joints.SetOffset(fx.hip, KEY, CFrame.new(axis * up.Y) * turn)
	end
	local bubble = fx.bubble :: BasePart
	bubble.Size = Vector3.one * math.max(fx.size * k, 0.1)
	bubble.CFrame = CFrame.new(fx.root.Position + up + Vector3.new(0, fx.middle * k, 0))
	bubble.LocalTransparencyModifier = if fx.out then 1 - k else 0
end

local function step(dt: number)
	local now = os.clock()
	for player, fx in effects do
		if not fx.root.Parent then
			clear(player)
		elseif fx.look == "Bubble" then
			floatUp(player, fx, now)
		end
	end
	for _, ball in CollectionService:GetTagged(BALL) do
		if ball:IsA("BasePart") then
			ball.CFrame *= CFrame.Angles(0, math.rad(DISCO.Spin) * dt, 0)
		end
	end
	-- цвета: общий такт на все полы — не чаще 3 смен в секунду
	local count = if me:GetAttribute("LessFlashes") == true then 0 else math.floor(now / DISCO.Period)
	if count == beat then
		return
	end
	beat = count
	for i, tile in CollectionService:GetTagged(TILE) do
		if tile:IsA("BasePart") then
			local used = tile.Parent and tile.Parent:GetAttribute("Used")
			tile.Color = if used then DISCO.Off else DISCO.Colors[(i + count) % #DISCO.Colors + 1]
		end
	end
	for _, fx in effects do
		if fx.light then
			fx.light.Color = DISCO.Colors[count % #DISCO.Colors + 1]
		end
	end
end

local function follow(player: Player)
	local function refresh()
		local look = player:GetAttribute("SnareLook")
		local fx = effects[player]
		if type(look) == "string" then
			begin(player, look)
		elseif fx and fx.look == "Bubble" then
			fx.out = fx.out or os.clock() -- опускается, потом clear
		else
			clear(player)
		end
	end
	player:GetAttributeChangedSignal("SnareLook"):Connect(refresh)
	if player:GetAttribute("SnareLook") then
		refresh()
	end
end

-- Деталь ловушки с меткой появилась у клиента (или уже была, когда игрок вошёл): сработает ловушка — её пузыри лопнут,
-- плитки погаснут; уже сработала — сразу.
local function trackPart(part: Instance)
	local model = part.Parent
	if model and model:IsA("Model") and model.Name:match("^Defense_") and part:IsA("BasePart") then
		local function used()
			if model:GetAttribute("Used") and part.Name == "Bubble" then
				part.LocalTransparencyModifier = 1
			end
			beat = -1
		end
		local watch = model:GetAttributeChangedSignal("Used"):Connect(used)
		part.Destroying:Once(function()
			watch:Disconnect()
		end)
		used()
	end
	beat = -1 -- новые плитки — сразу цветные
end

function SnareFxController.Init()
	for _, player in Players:GetPlayers() do
		follow(player)
	end
	Players.PlayerAdded:Connect(follow)
	Players.PlayerRemoving:Connect(clear)
	for _, tag in { "BubbleTrap", TILE } do
		CollectionService:GetInstanceAddedSignal(tag):Connect(trackPart)
		for _, part in CollectionService:GetTagged(tag) do
			trackPart(part)
		end
	end
	RunService.PreSimulation:Connect(step)
end

return SnareFxController
