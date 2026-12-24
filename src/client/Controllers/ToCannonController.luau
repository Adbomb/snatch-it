-- Кнопка «To Cannon» (D116 п. 3): переносит игрока к пушке. Стоит у нижнего края по центру, на месте ноши (та видна
-- только с занятыми руками), на касании — выше таймера (Shared/HudMath.ToCannon). Видна, когда перенос разрешён правилами
-- Shared/ToCannonRules: день или подготовка, руки пустые, до полосы броска больше Throw.ToCannon.Far стадов, новичок уже
-- поставил монстра; в пушке, полёте, показе, расстановке защиты и в паузу после переноса кнопки нет; нет её и ещё
-- Throw.ToCannon.HandsPause с после освобождения рук и после расстановки защиты — иначе второй щелчок по «Drop», «Place»
-- или «Cancel» попадал бы в неё; окна меню прячут её слой сами (StudMotion.Window). Нажатие — затемнение и просьба
-- серверу (ThrowController.ToCannon); решает сервер.
-- Состояние — по атрибутам: Phase, GuideStep, CarryingItemId, InCannon, InFlight, Catching, Snared, Knocked, CannonReadyAt.
-- Зависит от ThrowController, Shared/ToCannonRules, HudMath, StudUI, Config (Throw, UITokens), UI/HudLayout.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Throw = require(Shared:WaitForChild("Config"):WaitForChild("Throw"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local HudMath = require(Shared:WaitForChild("HudMath"))
local ToCannonRules = require(Shared:WaitForChild("ToCannonRules"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local HudLayout = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudLayout"))
local ThrowController = require(script.Parent:WaitForChild("ThrowController"))

local T = UITokens.ToCannon
local player = Players.LocalPlayer

local ToCannonController = {}

local heldAt: number? = nil -- когда в руках последний раз что-то было или ставилась защита (os.clock)
local held = false -- было ли при прошлой проверке

-- Заняты ли руки (ноша или расстановка защиты); заодно отметка heldAt. Первая проверка с пустыми руками после занятых —
-- тоже отметка: сигнал атрибута может прийти позже кадра, а кнопка не должна мелькнуть.
local function carrying(): boolean
	local now = player:GetAttribute("CarryingItemId") ~= nil or player:GetAttribute("PlacingDefense") ~= nil
	if now or held then
		heldAt = os.clock()
	end
	held = now
	return now
end

local function available(): boolean
	local full = carrying() -- до остальных условий: отметка нужна и тогда, когда кнопки нет по другой причине
	if ThrowController.Busy() or player:GetAttribute("PlacingDefense") then
		return false
	end
	local strip = ThrowController.Strip()
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not strip or not root or not root:IsA("BasePart") or not humanoid then
		return false
	end
	local readyAt = player:GetAttribute("CannonReadyAt")
	return ToCannonRules.Refusal({
		phase = ReplicatedStorage:GetAttribute("Phase"),
		guide = player:GetAttribute("GuideStep"),
		alive = humanoid.Health > 0,
		seated = player:GetAttribute("InCannon") ~= nil,
		flying = player:GetAttribute("InFlight") ~= nil,
		showing = player:GetAttribute("Catching") ~= nil,
		carrying = full,
		handsWait = ToCannonRules.HandsWait(heldAt, os.clock(), Throw.ToCannon.HandsPause),
		stuck = player:GetAttribute("Snared") ~= nil or player:GetAttribute("Knocked") ~= nil,
		distance = ToCannonRules.Distance(root.Position, strip),
		wait = if type(readyAt) == "number" then readyAt - workspace:GetServerTimeNow() else 0,
	}, Throw.ToCannon.Far) == nil
end

function ToCannonController.Init()
	local gui = UI.ScreenGui("ToCannonHud", 4, { Menu = false })
	gui.Parent = player:WaitForChild("PlayerGui")
	local holder = Instance.new("Frame")
	holder.Name = "Holder"
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 1)
	holder.Size = UDim2.fromOffset(T.Button.X, T.Button.Y)
	holder.Visible = false
	holder.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = holder
	local button = UI.Button(holder, {
		Name = "ToCannon",
		Theme = T.Theme,
		Size = T.Button,
		Text = "To Cannon",
		FixedTextSize = T.Text,
	})

	local function place()
		local view, touch = HudLayout.Screen()
		local center, s, bottom = HudMath.ToCannon(view, touch, gui.AbsoluteSize.X, HudLayout.BottomBand())
		scale.Scale = s
		holder.Position = UDim2.new(0, math.floor(center), 1, -bottom)
	end
	HudLayout.Track(place)
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(place) -- размер слоя известен не сразу

	local function refresh()
		holder.Visible = available()
	end
	Motion.BindButton(button, 1.05, nil, function()
		if available() then
			ThrowController.ToCannon()
		end
		refresh()
	end)
	-- ноша встаёт на то же место — убрать сразу; любая смена — руки были заняты (взял и бросил между проверками)
	for _, name in { "CarryingItemId", "PlacingDefense" } do
		player:GetAttributeChangedSignal(name):Connect(function()
			heldAt = os.clock()
			refresh()
		end)
	end
	local elapsed = T.Refresh
	RunService.Heartbeat:Connect(function(dt)
		elapsed += dt
		if elapsed >= T.Refresh then
			elapsed = 0
			refresh()
		end
	end)
end

return ToCannonController
