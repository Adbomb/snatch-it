-- Строка цели (D123 п. 3е): тёмная плашка с одной строкой на месте панели обучения (UI/GuidePanel), вдвое ниже её; под
-- текстом — полоска прогресса, если она у цели есть; без полоски плашка — по ширине текста (HudMath.GoalWidth). Что показать и когда, решает Controllers/GoalController.
-- Место и масштаб — как у панели обучения (Shared/HudMath.GuidePanel), размеры — UITokens.Goal. Свой низ сообщает
-- HudLayout.SetTopCenter: уведомления, плашка зоны и объявления встают ниже. Слой «GoalHud» включён всегда (его Enabled
-- меняют только окна и сцена броска: открытое окно прячет строку само); строка прячется через Visible. Касания не
-- перехватывает. Проверка размеров — scripts/lune/check_goal.luau.
-- Зависит от Loc, Shared/HudMath, Shared/StudUI, Config/UITokens, UI/HudLayout.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local HudMath = require(Shared:WaitForChild("HudMath"))
local Loc = require(Shared:WaitForChild("Loc"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))

local T = UITokens.Goal

local GoalLine = {}

type Parts = {
	layer: ScreenGui,
	frame: Frame,
	scale: UIScale,
	box: Frame, -- плашка: уже строки, если полоски нет
	fill: Frame,
	text: TextLabel,
	limit: UITextSizeConstraint,
}

local parts: Parts
local shownText: string? = nil -- что написано сейчас
local low = 0 -- какой низ строка сообщила HudLayout (0 — никакой)

-- Место строки на слое шириной layer: середина (px от левого края), масштаб и набор размеров.
function GoalLine.Place(view: Vector2, touch: boolean, layer: number): (number, number, any)
	local center, k = HudMath.GuidePanel(view, touch, layer, false)
	local design = if HudMath.Phone(view, touch) then T.Phone else T.Big
	return center, math.min(k, (layer - 2 * design.Pad) / design.Size.X), design
end

-- Занять место сверху или освободить его (px = 0) — только пока оно свободно или своё: панель обучения показывается на
-- кадр раньше, чем строка спрячется, и её низ сбивать нельзя.
local function claim(px: number)
	if HudLayout.TopCenter() == low then
		HudLayout.SetTopCenter(px)
		low = HudLayout.TopCenter()
	end
end

-- Ширина плашки: с полоской — вся строка, без неё — по тексту (он уже на языке игрока).
local function fit()
	local width = parts.frame.Size.X.Offset
	if not parts.fill.Visible then
		width = HudMath.GoalWidth(parts.text.TextBounds.X, parts.scale.Scale, width)
	end
	parts.box.Size = UDim2.new(0, width, 1, 0)
end

local function layout()
	if not parts.frame.Visible then
		return
	end
	local view, touch = HudLayout.Screen()
	local center, k, design = GoalLine.Place(view, touch, HudLayout.LayerWidth(parts.layer))
	parts.scale.Scale = k
	parts.frame.Size = UDim2.fromOffset(design.Size.X, design.Size.Y)
	parts.frame.Position = UDim2.fromOffset(math.floor(center), UITokens.Tutorial.Top)
	parts.text.Size = UDim2.new(1, -2 * design.Pad, 1, -2)
	parts.limit.MaxTextSize = math.max(T.MinText, math.floor(design.Text * k))
	fit()
	claim(UITokens.Tutorial.Top + design.Size.Y * k)
end

-- share — полоска 0…1 (nil — её нет), color — её цвет (nil — UITokens.Goal.Fill).
function GoalLine.Show(text: Loc.Text, share: number?, color: Color3?)
	local now = Loc.English(text)
	if now ~= shownText then
		shownText = now
		Loc.Set(parts.text, text)
	end
	parts.fill.Visible = share ~= nil
	parts.fill.Size = UDim2.fromScale(share or 0, 1)
	parts.fill.BackgroundColor3 = color or T.Fill
	if not parts.frame.Visible then
		parts.frame.Visible = true
		layout()
	else
		fit()
	end
end

function GoalLine.Hide()
	if parts.frame.Visible then
		parts.frame.Visible = false
		claim(0)
		low = 0
	end
end

function GoalLine.Init()
	local layer = UI.ScreenGui("GoalHud", T.Order, { Menu = false, ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets })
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
	local box = UI.InsetBox(frame, {
		Size = UDim2.fromScale(1, 1),
		Position = UDim2.fromScale(0.5, 0),
		AnchorPoint = Vector2.new(0.5, 0),
		Transparency = T.Transparency,
		Corner = T.Corner,
		ZIndex = 3,
	})
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.BorderSizePixel = 0
	fill.BackgroundTransparency = T.FillTransparency
	fill.ZIndex = 4
	fill.Parent = box
	UI.Corner(fill, T.Corner)
	local text = UI.Text(frame, "", { Name = "Goal", Font = "Heavy", Min = T.MinText, Thickness = 2.2, ZIndex = 6 })
	parts = {
		layer = layer,
		frame = frame,
		scale = scale,
		box = box,
		fill = fill,
		text = text,
		limit = text:FindFirstChildOfClass("UITextSizeConstraint") :: UITextSizeConstraint,
	}
	text:GetPropertyChangedSignal("TextBounds"):Connect(fit) -- перевод и шрифт приходят позже текста
	layer:GetPropertyChangedSignal("AbsoluteSize"):Connect(layout) -- размер слоя известен не сразу
	HudLayout.Track(layout)
end

return GoalLine
