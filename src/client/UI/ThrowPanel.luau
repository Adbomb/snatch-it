-- Панель у пушки (D121): «Power 430 m» — сколько даёт сила (ThrowRules.PowerMetres), рекорд (атрибут ThrowRecord, нет
-- рекорда — не видно) и кнопки вида Ловибума: Boom ∞, Turbo N, Mega N, а Omega N (D143) — только пока она есть. Вида нет
-- в запасе — кнопка серая и не
-- выбирается: нажатие — OnEmpty (строка «No Turbo or Mega yet…», а если другой вид есть — «No Mega yet…», D127). Выбор
-- помнится между выстрелами, пока запас есть; кончился — на панели сразу Бум, а серверу уходит прежний вид: он сам
-- заряжает Бум и пишет игроку строку «No Turbo left — using Boom».
-- У края полосы (Edge) видна вся панель, на шкале (Aim) — только сила и рекорд внизу: вид уже заряжен, и касание в
-- любом месте — выстрел. Когда что показывать, решает Controllers/ThrowController; сила и рекорд — атрибуты игрока.
-- Слой включён всегда (KeepOnAim: виден и на шкале), панель прячется сама; Enabled меняют только окна и сцена броска.
-- Зависит от Loc, Shared/CatchRules, ThrowRules, HudMath, StudUI, Config/UITokens (Throw.Panel), UI/HudLayout.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CatchRules = require(Shared:WaitForChild("CatchRules"))
local HudMath = require(Shared:WaitForChild("HudMath"))
local Loc = require(Shared:WaitForChild("Loc"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))

local T = UITokens.Throw
local P = T.Panel
local Catch = CatchRules.Config
local BLACK = Color3.new(0, 0, 0)
local WHITE = Color3.new(1, 1, 1)
local player = Players.LocalPlayer

local ThrowPanel = {}

ThrowPanel.OnPick = nil :: (() -> ())? -- игрок выбрал вид
ThrowPanel.OnEmpty = nil :: ((kind: string, none: boolean) -> ())? -- нажал на серую кнопку; none — нет и другого вида

export type Mode = "Edge" | "Aim"

local gui: ScreenGui
local holder: Frame
local info: Frame
local power: TextLabel
local record: TextLabel
local buttons: Frame
local pills: { [string]: { frame: TextButton, label: TextLabel } } = {}
local place: () -> ()

local lovibums: any = {} -- запас (LovibumsChanged)
local chosen: string = Catch.Free -- что выбрал игрок; по умолчанию Бум: купленные сами не тратятся
local mode: Mode? = nil

-- Чем зарядится пушка: выбранный вид, а кончился — Бум.
function ThrowPanel.Selected(kind: string, stock: any): string
	return if CatchRules.Has(stock, kind) then kind else Catch.Free
end

-- Купленных Ловибумов нет совсем: ни Турбо, ни Меги (проверяется без Studio).
function ThrowPanel.None(stock: any): boolean
	for _, kind in Catch.Kinds do
		if not CatchRules.IsFree(kind) and CatchRules.Has(stock, kind) then
			return false
		end
	end
	return true
end

export type Layout = {
	button: Vector2,
	gap: number,
	bottom: number, -- от низа слоя до кнопок
	text: number,
	info: number,
	infoGap: number,
	between: number,
	aimBottom: number, -- от низа слоя до строки силы на шкале
}

-- Размеры на экране view, px (проверяется без Studio).
function ThrowPanel.Layout(view: Vector2, touch: boolean): Layout
	local unit = math.max(T.MinUnit, view.Y / T.Design)
	local function px(n: number): number
		return math.round(n * unit)
	end
	local out = {
		button = Vector2.new(px(P.Button.X), px(P.Button.Y)),
		gap = px(P.Gap),
		bottom = px(P.Bottom),
		text = px(P.Text),
		info = px(P.Info),
		infoGap = px(P.InfoGap),
		between = px(P.InfoBetween),
		aimBottom = px(P.AimBottom),
	}
	if touch then
		out.button = Vector2.new(math.max(out.button.X, P.Touch.X), math.max(out.button.Y, P.Touch.Y))
		out.bottom = math.ceil(HudMath.StatsHeight() * HudMath.InfoScale(view, touch)) + P.TouchGap
		out.text = math.max(out.text, P.TouchText)
		out.info = math.max(out.info, P.TouchInfo)
	end
	return out
end

local function label(parent: Instance, name: string, color: Color3, order: number): TextLabel
	local out = Instance.new("TextLabel")
	out.Name = name
	out.BackgroundTransparency = 1
	out.AutomaticSize = Enum.AutomaticSize.XY
	out.FontFace = UI.Fonts.Heavy
	out.TextColor3 = color
	out.LayoutOrder = order
	out.Parent = parent
	UI.Stroke(out, BLACK, 2, 0, Enum.ApplyStrokeMode.Contextual)
	return out
end

local function row(name: string): (Frame, UIListLayout)
	local out = Instance.new("Frame")
	out.Name = name
	out.BackgroundTransparency = 1
	out.AutomaticSize = Enum.AutomaticSize.XY
	out.AnchorPoint = Vector2.new(0.5, 1)
	out.Parent = holder
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.VerticalAlignment = Enum.VerticalAlignment.Center
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = out
	return out, list
end

local function render()
	holder.Visible = mode ~= nil
	if not mode then
		return
	end
	local strength, best = player:GetAttribute("Strength"), player:GetAttribute("ThrowRecord")
	Loc.Set(power, Loc.Msg("Throw.Power", math.floor(ThrowRules.PowerMetres(strength or 0) + 0.5)))
	record.Visible = type(best) == "number" and best > 0
	if record.Visible then
		Loc.Set(record, Loc.Msg("Throw.Record", best))
	end
	buttons.Visible = mode == "Edge"
	local selected = ThrowPanel.Selected(chosen, lovibums)
	for kind, pill in pills do
		local count = CatchRules.Stock(lovibums, kind)
		local has, on = count > 0, kind == selected
		pill.frame.Visible = CatchRules.Shown(lovibums, kind)
		-- D105: имя вида — на языке игрока, число приклеено
		Loc.Raw(pill.label, Loc.Tr(Catch.Names[kind]) .. " " .. (if count == math.huge then "∞" else tostring(count)))
		pill.label.TextColor3 = if has then WHITE else P.OffText
		pill.frame.BackgroundColor3 = if on then P.On elseif has then P.Fill else P.Off
		pill.frame.BackgroundTransparency = if on then P.OnAlpha else P.Alpha
	end
	place()
end

function ThrowPanel.Init(parent: Instance)
	gui = UI.ScreenGui("ThrowPanel", T.Order - 1, { Parent = parent, Menu = false })
	gui:SetAttribute("KeepOnAim", true)
	holder = Instance.new("Frame")
	holder.Name = "Panel"
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromScale(1, 1)
	holder.Visible = false
	holder.Parent = gui
	local infoList, buttonList
	info, infoList = row("Info")
	power = label(info, "Power", WHITE, 1)
	record = label(info, "Record", P.Record, 2)
	buttons, buttonList = row("Kinds")
	for i, kind in Catch.Kinds do
		local button = Instance.new("TextButton")
		button.Name = kind
		button.Text = ""
		button.AutoButtonColor = false
		button.LayoutOrder = i
		button.Parent = buttons
		UI.Corner(button, 9999)
		UI.Stroke(button, BLACK, 2)
		local text = label(button, "Text", WHITE, 1)
		text.AnchorPoint = Vector2.new(0.5, 0.5)
		text.Position = UDim2.fromScale(0.5, 0.5)
		pills[kind] = { frame = button, label = text }
		local function pick()
			if not CatchRules.Has(lovibums, kind) then
				local empty = ThrowPanel.OnEmpty
				if empty then
					empty(kind, ThrowPanel.None(lovibums))
				end
				return
			end
			chosen = kind
			render()
			local hook = ThrowPanel.OnPick
			if hook then
				hook()
			end
		end
		button.Activated:Connect(pick)
		if RunService:IsStudio() then -- проверка без мыши: атрибут игрока DevThrowKind = вид, пока кнопки видны
			player:GetAttributeChangedSignal("DevThrowKind"):Connect(function()
				if player:GetAttribute("DevThrowKind") == kind and mode == "Edge" then
					player:SetAttribute("DevThrowKind", nil)
					pick()
				end
			end)
		end
	end
	function place()
		local view, touch = HudLayout.Screen()
		local size = ThrowPanel.Layout(view, touch)
		infoList.Padding = UDim.new(0, size.between)
		buttonList.Padding = UDim.new(0, size.gap)
		power.TextSize, record.TextSize = size.info, size.info
		for _, pill in pills do
			pill.frame.Size = UDim2.fromOffset(size.button.X, size.button.Y)
			pill.label.TextSize = size.text
		end
		buttons.Position = UDim2.new(0.5, 0, 1, -size.bottom)
		local low = if mode == "Aim" then size.aimBottom else size.bottom + size.button.Y + size.infoGap
		info.Position = UDim2.new(0.5, 0, 1, -low)
	end
	HudLayout.Track(place)
	for _, name in { "Strength", "ThrowRecord" } do
		player:GetAttributeChangedSignal(name):Connect(render)
	end
	Loc.OnReady(render) -- имена видов — на языке игрока
end

-- Показать панель: "Edge" — вся, "Aim" — только сила и рекорд, nil — убрать.
function ThrowPanel.Show(what: Mode?)
	if mode ~= what then
		mode = what
		render()
	end
end

-- Запас Ловибумов { Turbo?, Mega?, Omega? } с сервера.
function ThrowPanel.SetStock(stock: any)
	lovibums = stock
	render()
end

-- Вид для просьбы о заряде: выбранный игроком, даже если он кончился.
function ThrowPanel.Kind(): string
	return chosen
end

-- Чем сервер зарядил пушку на самом деле.
function ThrowPanel.Loaded(kind: string)
	chosen = kind
	render()
end

-- Заряженный вид для подписи на шкале, на языке игрока: «Boom», «Turbo 2» (запас вместе с заряженным).
function ThrowPanel.LoadedText(): string
	local name = Loc.Tr(Catch.Names[chosen])
	return if CatchRules.IsFree(chosen) then name else name .. " " .. CatchRules.Stock(lovibums, chosen)
end

return ThrowPanel
