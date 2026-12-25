-- PvP Судной ночи на клиенте (D46): только ввод и эффекты, всё решает сервер (PvpService).
-- Удар — ЛКМ на ПК или кнопка «Удар» (Stud-UI, справа вверху левее колонки меню; только на телефоне и в Судную
-- ночь — D48 v2, D50); клиент не чаще AttackInterval шлёт PvpAttack. Учебная ночь (D119 п. 6) на время забирает удар себе:
-- SetPractice — та же кнопка, тот же клик и та же пауза, но серверу ничего не уходит.
-- Эффекты по PvpEffect: замах руки ударившего (плечевой Motor6D, локально у каждого), вспышка цели, всплывающее «-N»
-- (процентов HP), полоски HP над обоими бойцами (UI/HpBars, D124; у учебного вора их нет), «НОКАУТ!», лёгкая тряска
-- камеры у того, по кому попали. Свой нокаут — лечь (PlatformStand), пока сервер не поднимет (атрибут Knocked), камера
-- смотрит на точку над телом (knockCamera); звёзды над головой (BillboardGui от сервера, тег KnockStars) крутятся у всех.
-- Без загруженных ассетов: только Motor6D, Highlight, BillboardGui и Stud-UI.
-- Кнопка на телефоне не ниже 52 px (D32, D50). Зависит от Remotes, Shared/StudUI, Config/Battle, Config/UITokens,
-- UI/HpBars, UI/HudLayout, Util/Joints.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local Battle = require(Config:WaitForChild("Battle"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local HpBars = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HpBars"))
local HudLayout = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudLayout"))
local Joints = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("Joints"))

local T = UITokens.Pvp
local player = Players.LocalPlayer

local PvpController = {}

local lastSent = -math.huge
local button: GuiButton
local practice: (() -> ())? = nil -- удар забрала учебная ночь
local spinning: { [BillboardGui]: true } = {}

local function doomNight(): boolean
	return ReplicatedStorage:GetAttribute("Phase") == "DoomNight"
end

-- Открыто окно меню или идёт расстановка защиты: клик — по интерфейсу, не удар. Открыто = видна рамка окна
-- (Fenetre): StudMotion при закрытии прячет только её, ScreenGui остаётся включённым.
local function busy(): boolean
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	for _, name in { "Inventaire", "Defense" } do
		local gui = playerGui and playerGui:FindFirstChild(name)
		local window = gui and gui:FindFirstChild("Fenetre")
		if gui and gui:IsA("ScreenGui") and gui.Enabled and window and window:IsA("GuiObject") and window.Visible then
			return true
		end
	end
	return player:GetAttribute("PlacingDefense") == true
end

local function attack()
	if
		not (doomNight() or practice)
		or player:GetAttribute("Knocked") == true
		or player:GetAttribute("Snared") == true
	then
		return -- лежит или в капкане: не бьёт (D37)
	end
	local now = os.clock()
	if now - lastSent < Battle.Player.AttackInterval then
		return
	end
	lastSent = now
	if practice then
		practice()
		return
	end
	Remotes.Get(Remotes.Names.PvpAttack):FireServer()
end

local function characterOf(userId: number?): Model?
	local other = userId and Players:GetPlayerByUserId(userId)
	return other and other.Character
end

-- Замах правой рукой: плечо (R15 RightShoulder, R6 Right Shoulder; Motor6D или AnimationConstraint) вперёд вокруг
-- поперечной оси персонажа и обратно — смещение поверх анимаций (Util/Joints, ключ "Swing"; D51: у обновлённых
-- суставов аватаров прежний замах через C0 не двигался). Второй замах до конца первого не начинается (Swinging).
local function swing(character: Model)
	local shoulder = Joints.Find(character, "RightShoulder") or Joints.Find(character, "Right Shoulder")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not shoulder or not root or not root:IsA("BasePart") or shoulder:GetAttribute("Swinging") then
		return
	end
	local joint = shoulder :: Joints.Joint
	shoulder:SetAttribute("Swinging", true)
	local axis = Joints.Axis(joint, root.CFrame.RightVector)
	local amount = Instance.new("NumberValue")
	amount.Changed:Connect(function(value)
		Joints.SetOffset(joint, "Swing", CFrame.fromAxisAngle(axis, math.rad(T.SwingAngle * value)))
	end)
	local half = TweenInfo.new(T.Swing / 2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	local forward = TweenService:Create(amount, half, { Value = 1 })
	forward:Play()
	forward.Completed:Connect(function()
		local back = TweenService:Create(amount, half, { Value = 0 })
		back:Play()
		back.Completed:Connect(function()
			Joints.SetOffset(joint, "Swing", nil)
			shoulder:SetAttribute("Swinging", nil)
			amount:Destroy()
		end)
	end)
end

local function floatText(character: Model, text: string, color: Color3)
	local head = character:FindFirstChild("Head") or character.PrimaryPart
	if not head then
		return
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "PvpTexte"
	gui.Size = UDim2.fromScale(T.Damage.X, T.Damage.Y)
	gui.StudsOffset = Vector3.new(math.random(-10, 10) / 10, 2, 0)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	local label = UI.Text(gui, text, { Font = "Gotham", Max = 60, Color = color, Thickness = 3 })
	gui.Parent = head
	local info = TweenInfo.new(T.DamageTime, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(gui, info, { StudsOffset = gui.StudsOffset + Vector3.new(0, T.DamageRise, 0) }):Play()
	local fade = TweenService:Create(label, info, { TextTransparency = 1 })
	fade:Play()
	fade.Completed:Connect(function()
		gui:Destroy()
	end)
end

local function flash(character: Model)
	local h = Instance.new("Highlight")
	h.FillColor = Color3.new(1, 1, 1)
	h.FillTransparency = 0.3
	h.OutlineTransparency = 1
	h.DepthMode = Enum.HighlightDepthMode.Occluded
	h.Parent = character
	task.delay(T.Flash, function()
		h:Destroy()
	end)
end

-- Тряска камеры у того, по кому попали: смещение после обновления камеры (иначе стандартная камера его перетрёт).
local function shake()
	local started = os.clock()
	RunService:UnbindFromRenderStep("PvpTryaska")
	RunService:BindToRenderStep("PvpTryaska", Enum.RenderPriority.Camera.Value + 1, function()
		local t = os.clock() - started
		if t > T.ShakeTime then
			RunService:UnbindFromRenderStep("PvpTryaska")
			return
		end
		local d = T.Shake * (1 - t / T.ShakeTime)
		local camera = workspace.CurrentCamera
		camera.CFrame *= CFrame.new(math.random(-10, 10) / 10 * d, math.random(-10, 10) / 10 * d, 0)
	end)
end

local function onEffect(payload: any)
	if type(payload) ~= "table" then
		return
	end
	local attacker = characterOf(payload.attacker)
	local target = characterOf(payload.target)
	if (payload.kind == "Swing" or payload.kind == "Hit") and payload.attacker ~= payload.target then
		if attacker then
			swing(attacker) -- урон от защиты (ударивший = цель) — без замаха
		end
	end
	if payload.kind == "Hit" then
		HpBars.Hit(payload.attacker, payload.target)
	end
	if payload.kind == "Hit" and target then
		flash(target)
		floatText(target, ("-%d"):format(math.max(1, math.floor((payload.damage or 0) + 0.5))), T.DamageColor)
		if payload.target == player.UserId then
			shake()
		end
	elseif payload.kind == "Knock" and target then
		floatText(target, "KO!", T.KnockColor)
	end
end

-- Камера лежащего: у стандартной камеры фокус — корень плюс смещение «вверх» в осях корня; лёжа это смещение
-- горизонтально, фокус на уровне тела, и стена позади притягивает камеру внутрь персонажа (проверено тремя
-- клиентами). На время нокаута камера следит за невидимой точкой над телом в мировых осях и не подходит ближе
-- MinZoom; после подъёма — снова за Humanoid, прежний предел приближения возвращается.
local focusPart: BasePart? = nil
local savedMinZoom: number? = nil
-- у музея ×3 пределы зума, и в нокауте тоже, ведёт MuseumCameraController: свои он не сохраняет и не возвращает
local ownZoom = UITokens.MuseumCamera.CarryAway.Per == 0

local function knockCamera(on: boolean)
	local camera = workspace.CurrentCamera
	RunService:UnbindFromRenderStep("PvpNokautCamera")
	if focusPart then
		focusPart:Destroy()
		focusPart = nil
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not on then
		if savedMinZoom then
			player.CameraMinZoomDistance = savedMinZoom
			savedMinZoom = nil
		end
		if humanoid and camera.CameraSubject ~= humanoid then
			camera.CameraSubject = humanoid
		end
		return
	end
	if not humanoid or not root then
		return
	end
	local lift = Vector3.new(0, T.KnockCamera.Height, 0)
	local part = Instance.new("Part")
	part.Name = "PointDeVue"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = Vector3.one * 0.2
	part.CFrame = CFrame.new(root.Position + lift)
	part.Parent = camera -- только у этого клиента
	focusPart = part
	if ownZoom then
		savedMinZoom = savedMinZoom or player.CameraMinZoomDistance
		player.CameraMinZoomDistance = math.max(savedMinZoom :: number, T.KnockCamera.MinZoom)
	end
	camera.CameraSubject = part
	RunService:BindToRenderStep("PvpNokautCamera", Enum.RenderPriority.Camera.Value - 1, function()
		if root.Parent then
			part.CFrame = CFrame.new(root.Position + lift)
		end
	end)
end

-- Свой нокаут: лечь (сервер держит скорость 0 и не даёт бить).
local function onKnocked()
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		knockCamera(false)
		return
	end
	if player:GetAttribute("Knocked") == true then
		humanoid.PlatformStand = true
		knockCamera(true)
	else
		knockCamera(false)
		humanoid.PlatformStand = false
		humanoid:ChangeState(Enum.HumanoidStateType.GettingUp)
	end
end

-- Сенсорный экран без клавиатуры (телефон, планшет): на ПК бьют ЛКМ, кнопка не нужна (D48 v2).
local function touchOnly(): boolean
	local _, touch = HudLayout.Screen()
	return touch
end

local function refreshButton()
	local holder = button.Parent :: GuiObject
	holder.Visible = (doomNight() or practice ~= nil) and touchOnly()
	UI.SetDisabled(button, player:GetAttribute("Knocked") == true or player:GetAttribute("Snared") == true)
end

local function buildButton()
	local gui = UI.ScreenGui("PvpHud", 6, { Menu = false })
	gui.Parent = player:WaitForChild("PlayerGui")
	local holder = Instance.new("Frame")
	holder.Name = "Racine"
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromOffset(T.Button.X, T.Button.Y)
	holder.AnchorPoint = Vector2.new(1, 1)
	holder.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = holder
	-- кнопка только на телефоне: масштаб HUD, но не ниже MinTouch px (D32)
	local floor = T.MinTouch / T.Button.Y
	scale:SetAttribute("MinScale", floor)
	-- HUD v3: у правого края прямо над кнопкой прыжка — под большим пальцем, меню теперь слева
	HudLayout.Track(function()
		scale.Scale = math.max(HudLayout.Scale(), floor)
		local jump = HudLayout.Jump()
		holder.Position = UDim2.new(1, -T.Right, 1, -((if jump then jump.Top else 0) + T.JumpGap))
	end)
	button = UI.Button(holder, {
		Name = "Frapper",
		Theme = "red",
		Size = T.Button,
		Position = UDim2.fromScale(0.5, 0.5),
		Text = "Hit",
		TextSize = 30,
	})
	Motion.BindButton(button, 1.06, nil, attack)
	refreshButton()
end

-- Учебная ночь: handler получает удары вместо сервера; nil — вернуть.
function PvpController.SetPractice(handler: (() -> ())?)
	practice = handler
	refreshButton()
end

-- Удар в учебной ночи: замах игрока; target — воришка, если достал; knocked — последний удар.
function PvpController.ShowPractice(target: Model?, knocked: boolean)
	local character = player.Character
	if character then
		swing(character)
	end
	if target then
		flash(target)
		floatText(target, "-" .. Battle.Player.BaseDamage, T.DamageColor)
		if knocked then
			floatText(target, "KO!", T.KnockColor)
		end
	end
end

PvpController.Press = attack -- проверка в Studio без мыши (DevGuide = "Hit")

local function trackStars(gui: Instance)
	if gui:IsA("BillboardGui") then
		spinning[gui] = true
		gui.Destroying:Connect(function()
			spinning[gui] = nil
		end)
	end
end

function PvpController.Init()
	buildButton()
	Remotes.Get(Remotes.Names.PvpEffect).OnClientEvent:Connect(onEffect)
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(refreshButton)
	player:GetAttributeChangedSignal("Knocked"):Connect(function()
		refreshButton()
		onKnocked()
	end)
	-- новый персонаж (смерть, выход из нокаута через возрождение): камера снова за Humanoid, предел — прежний
	player.CharacterAdded:Connect(function()
		knockCamera(false)
	end)
	player:GetAttributeChangedSignal("Snared"):Connect(refreshButton)
	UserInputService.LastInputTypeChanged:Connect(refreshButton) -- подключили клавиатуру к планшету и наоборот
	UserInputService.InputBegan:Connect(function(input, processed)
		if not processed and input.UserInputType == Enum.UserInputType.MouseButton1 and not busy() then
			attack()
		end
	end)
	CollectionService:GetInstanceAddedSignal("KnockStars"):Connect(trackStars)
	for _, gui in CollectionService:GetTagged("KnockStars") do
		trackStars(gui)
	end
	RunService.Heartbeat:Connect(function(dt)
		if next(spinning) == nil then
			return
		end
		for gui in spinning do
			local label = gui:FindFirstChild("Texte")
			if label and label:IsA("TextLabel") then
				label.Rotation = (label.Rotation + T.StarSpin * dt) % 360
			end
		end
	end)
end

return PvpController
