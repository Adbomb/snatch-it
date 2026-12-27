-- Строка вору, который не успел до конца Судной ночи (D141): «Hurry! 7 s to your chest!» — крупная плашка на месте панели
-- обучения, сразу под кнопками Roblox. Когда её показывать и какое число — Controllers/RaidHintController. Свой низ сообщает
-- HudLayout.SetTopCenter: объявления, плашка зоны и уведомления встают ниже; панель обучения и строка цели на это время
-- уступают место (TutorialController.Yield). Слой включён всегда (его Enabled меняют только окна и сцена броска), плашка
-- прячется через Visible. Касания не перехватывает. Место и размеры на экранах — scripts/lune/check_goal.luau.
-- Зависит от Loc, Shared/HudMath, Shared/StudUI, Config/UITokens, UI/HudLayout.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local HudMath = require(Shared:WaitForChild("HudMath"))
local Loc = require(Shared:WaitForChild("Loc"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))

local T = UITokens.Hurry

local HurryLine = {}

type Parts = { layer: ScreenGui, frame: Frame, scale: UIScale, text: TextLabel, limit: UITextSizeConstraint }

local parts: Parts
local shown: number? = nil -- какое число написано сейчас

-- Место плашки на слое шириной layer: середина (px от левого края), масштаб и набор размеров.
function HurryLine.Place(view: Vector2, touch: boolean, layer: number): (number, number, any)
	local center, k = HudMath.GuidePanel(view, touch, layer, false)
	local design = if HudMath.Phone(view, touch) then T.Phone else T.Big
	return center, math.min(k, (layer - 2 * design.Pad) / design.Size.X), design
end

local function layout()
	local p = parts
	if not p.frame.Visible then
		return
	end
	local view, touch = HudLayout.Screen()
	local center, k, design = HurryLine.Place(view, touch, HudLayout.LayerWidth(p.layer))
	p.scale.Scale = k
	p.frame.Size = UDim2.fromOffset(design.Size.X, design.Size.Y)
	p.frame.Position = UDim2.fromOffset(math.floor(center), UITokens.Tutorial.Top)
	p.text.Size = UDim2.new(1, -2 * design.Pad, 1, -8)
	p.limit.MaxTextSize = math.max(T.MinText, math.floor(design.Text * k))
	HudLayout.SetTopCenter(UITokens.Tutorial.Top + design.Size.Y * k)
end

-- Слой — сразу при входе: окна и сцена броска прячут те слои, что уже есть.
function HurryLine.Init()
	local layer = UI.ScreenGui("Hurry", T.Order, { Menu = false, ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets })
	layer.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	local frame = Instance.new("Frame")
	frame.Name = "Panel"
	frame.BackgroundTransparency = 1
	frame.AnchorPoint = Vector2.new(0.5, 0)
	frame.Visible = false
	frame.Parent = layer
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = frame
	local panel = UI.StudPanel(frame, {
		Name = "Plate",
		Size = UDim2.fromScale(1, 1),
		Gradient = UITokens.ToColorSequence(UITokens.Announce.Raid.Gradient),
		Corner = 10,
	})
	local text = UI.Text(panel, "", { Name = "Hurry", Min = T.MinText, ZIndex = 10 })
	text.TextScaled = false -- в одну строку: перенос выключается до TextScaled
	text.TextWrapped = false
	text.TextScaled = true
	parts = {
		layer = layer,
		frame = frame,
		scale = scale,
		text = text,
		limit = text:FindFirstChildOfClass("UITextSizeConstraint") :: UITextSizeConstraint,
	}
	HudLayout.Track(layout)
end

-- Показать плашку с числом секунд.
function HurryLine.Show(seconds: number)
	if seconds ~= shown then
		shown = seconds
		Loc.Set(parts.text, Loc.Msg("Theft.Hurry", seconds))
	end
	if not parts.frame.Visible then
		parts.frame.Visible = true
		layout()
	end
end

function HurryLine.Hide()
	if parts.frame.Visible then
		parts.frame.Visible = false
		HudLayout.SetTopCenter(0)
	end
end

return HurryLine
