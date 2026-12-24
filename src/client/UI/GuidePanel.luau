-- Крупная панель сверху по центру (D119 п. 3): строка шага обучения, точки шагов и «Skip»; без точек — короткая строка
-- (конец обучения, подсказки первой Судной ночи). Стоит сразу под кнопками Roblox; в пушке сдвигается влево, чтобы не
-- закрыть шкалу. Телефон — размеры в px (текст не мельче MinText, «Skip» — не ниже 44 px), ПК и планшет — в масштабе HUD
-- (Shared/HudMath.GuidePanel). Свой низ сообщает HudLayout.SetTopCenter: уведомления, плашка зоны и объявления встают
-- ниже. Слой «Tutoriel» включён всегда (его Enabled меняют только окна и сцена броска); панель прячется через Visible.
-- Зависит от Loc, Shared/HudMath, Shared/StudUI, Config/UITokens, UI/HudLayout.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local HudMath = require(Shared:WaitForChild("HudMath"))
local Loc = require(Shared:WaitForChild("Loc"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))

local T = UITokens.Tutorial
local player = Players.LocalPlayer

local GuidePanel = {}

export type Content = {
	text: Loc.Text,
	at: number?, -- шаг и сколько их всего: точки; нет — без точек
	total: number?,
	onSkip: (() -> ())?, -- нет — без «Skip»
}

type Parts = {
	frame: Frame,
	scale: UIScale,
	text: TextLabel,
	limit: UITextSizeConstraint,
	dots: Frame,
	skip: GuiButton,
	design: any,
}

local gui: ScreenGui? = nil
local parts: Parts? = nil
local shown: Content? = nil
local shownText: any = nil

-- Слой панели (KeepOnAim: виден и в пушке).
function GuidePanel.Layer(): ScreenGui
	if gui then
		return gui
	end
	local layer = UI.ScreenGui("Tutoriel", T.Order, { Menu = false, ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets })
	layer:SetAttribute("KeepOnAim", true)
	layer.Parent = player:WaitForChild("PlayerGui")
	gui = layer
	return layer
end

-- Точки шагов в рамке holder: пройденные и нынешняя — жёлтые, нынешняя шире.
function GuidePanel.Dots(holder: Frame, at: number, total: number, size: number)
	holder:ClearAllChildren()
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.VerticalAlignment = Enum.VerticalAlignment.Center
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, size)
	list.Parent = holder
	for i = 1, total do
		local dot = Instance.new("Frame")
		dot.Name = "Point" .. i
		dot.LayoutOrder = i
		dot.BorderSizePixel = 0
		dot.BackgroundColor3 = if i <= at then T.Guide else UI.Colors.White
		dot.BackgroundTransparency = if i <= at then 0 else T.DotIdle
		dot.Size = UDim2.fromOffset(if i == at then size * T.DotWide else size, size)
		dot.ZIndex = 7
		dot.Parent = holder
		UI.Corner(dot, size)
	end
end

local function build(design: any): Parts
	local frame = Instance.new("Frame")
	frame.Name = "Panneau"
	frame.BackgroundTransparency = 1
	frame.AnchorPoint = Vector2.new(0.5, 0)
	frame.Size = UDim2.fromOffset(design.Size.X, design.Size.Y)
	frame.Visible = false
	frame.Parent = GuidePanel.Layer()
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = frame
	local box = UI.InsetBox(frame, { Size = UDim2.fromScale(1, 1), Transparency = T.Transparency })
	local text = UI.Text(box, "", {
		Name = "Tache",
		Font = "Heavy",
		AnchorPoint = Vector2.zero,
		Max = design.Text,
		Min = T.MinText,
		Thickness = 2.2,
		ZIndex = 6,
	})
	text.TextWrapped = true
	local dots = Instance.new("Frame")
	dots.Name = "Points"
	dots.BackgroundTransparency = 1
	dots.AnchorPoint = Vector2.new(0, 1)
	dots.ZIndex = 7
	dots.Parent = box
	local skip = UI.Button(box, {
		Name = "Passer",
		Theme = "gray",
		Size = design.Skip,
		Position = UDim2.new(1, -(design.Skip.X / 2 + design.Pad), 0.5, 0),
		Text = "Skip",
		TextSize = design.SkipText,
		ZIndex = 7,
	})
	Motion.BindButton(skip, 1.04, nil, function()
		local onSkip = shown and shown.onSkip
		if onSkip then
			onSkip()
		end
	end)
	return {
		frame = frame,
		scale = scale,
		text = text,
		limit = text:FindFirstChildOfClass("UITextSizeConstraint") :: UITextSizeConstraint,
		dots = dots,
		skip = skip,
		design = design,
	}
end

local function layout()
	local content = shown
	if not content then
		if parts then
			parts.frame.Visible = false
		end
		HudLayout.SetTopCenter(0)
		return
	end
	local view, touch = HudLayout.Screen()
	local layer = GuidePanel.Layer()
	local width = HudLayout.LayerWidth(layer)
	local center, k, design = HudMath.GuidePanel(view, touch, width, player:GetAttribute("InCannon") == true)
	local p = parts
	if not p or p.design ~= design then
		if p then
			p.frame:Destroy()
		end
		p = build(design)
		parts = p
		shownText = nil
	end
	local panel = p :: Parts
	panel.scale.Scale = k
	panel.frame.Position = UDim2.fromOffset(math.floor(center), T.Top)
	-- текст: слева до «Skip» (если она есть), снизу — точки
	local pad = design.Pad
	local right = if content.onSkip then design.Skip.X + 2 * pad else pad
	local low = if content.at then design.Dot * 2 + 4 else 4
	panel.text.Size = UDim2.new(1, -(pad + right), 1, -(low + 3))
	panel.text.Position = UDim2.fromOffset(pad, 3)
	panel.limit.MaxTextSize = math.max(T.MinText, math.floor(design.Text * k))
	panel.dots.Size = UDim2.new(1, -(pad + right), 0, design.Dot)
	panel.dots.Position = UDim2.new(0, pad, 1, -design.Dot)
	panel.dots.Visible = content.at ~= nil
	if content.at and content.total then
		GuidePanel.Dots(panel.dots, content.at, content.total, design.Dot)
	end
	panel.skip.Visible = content.onSkip ~= nil
	panel.frame.Visible = true
	HudLayout.SetTopCenter(T.Top + design.Size.Y * k)
end

local function setText(text: Loc.Text)
	local key = if type(text) == "string" then text else text.key .. "|" .. table.concat(text.args, "|")
	if parts and key ~= shownText then
		shownText = key
		Loc.Set(parts.text, text)
	end
end

function GuidePanel.Show(content: Content)
	local before = shown
	shown = content
	if
		not before
		or not parts
		or not parts.frame.Visible
		or before.at ~= content.at
		or before.total ~= content.total
		or (before.onSkip ~= nil) ~= (content.onSkip ~= nil)
	then
		layout()
	end
	setText(content.text)
end

function GuidePanel.Hide()
	if shown then
		shown = nil
		layout()
	end
end

function GuidePanel.Init()
	GuidePanel.Layer():GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		if shown then
			layout()
			setText(shown.text)
		end
	end)
	HudLayout.Track(function()
		if shown then
			layout()
			setText(shown.text)
		end
	end)
	player:GetAttributeChangedSignal("InCannon"):Connect(function()
		if shown then
			layout()
			setText(shown.text)
		end
	end)
end

return GuidePanel
