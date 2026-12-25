-- Меню HUD (вид — по референсу владельца 2026-11-17): слева посередине — столбик квадратных плоских кнопок только
-- со значком, без подписей (решение владельца: подписи занимают лишнее место): «Магазин» (зелёная, корзина),
-- «Инвентарь» (голубая, рюкзак; клавиша B на ПК), «Музей» (оранжевая, здание с колоннами), «Защита» (красная, щит).
-- Значок — белый силуэт с чёрной обводкой (UI/HudIcons); на ПК у кнопки с клавишей — её значок в углу; наведение и
-- нажатие — пружина StudMotion. Кнопки добавляют контроллеры окон (Add); цвет и порядок — UITokens.MenuHud (по
-- имени кнопки); скрытая кнопка (Visible = false у её рамки) места не занимает. Название кнопки хранится в её
-- атрибуте Label (проверки, отладка); подписью оно рисуется, только если значка у кнопки нет.
-- Столбик стоит по центру экрана, но не выше кнопок Roblox и не ниже
-- монет и силы слева внизу; один масштаб на весь столбик (Shared/HudMath.Menu: на очень низком экране — мельче).
-- На телефоне (D119 п. 2: касание, меньшая сторона до 500 px) столбик — сразу под кнопками Roblox, кнопки 48 px, и в нём
-- только главное: «Магазин», «Инвентарь» и «…»; «…» открывает вправо ряд с остальными. Кто где — Shared/MenuRules (фаза,
-- шаг обучения, кнопка цели — Goal). Ряд закрывается после выбора, вторым нажатием, при смене фазы, шага, цели и экрана и
-- когда меню спрятано.
-- Место кнопки меняет только этот модуль — переносом рамки между столбиком, рядом и складом; Visible рамки — хозяева.
-- Зависит от Shared/StudUI, Shared/HudMath, Shared/MenuRules, Config/GameConfig, Config/UITokens, UI/HudIcons, UI/HudLayout.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local HudIcons = require(script.Parent:WaitForChild("HudIcons"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))
local HudMath = require(Shared:WaitForChild("HudMath"))

local MenuRules = require(Shared:WaitForChild("MenuRules"))

local T = UITokens.MenuHud
local MenuHud = {}

export type Options = {
	icon: string?, -- ключ UITokens.HudIcons
	key: Enum.KeyCode?, -- значок клавиши на ПК (саму клавишу привязывает контроллер окна, здесь — только значок)
}

local player = Players.LocalPlayer

type Entry = { name: string, holder: Frame, button: GuiButton, badge: Frame?, press: () -> () }

local layer: ScreenGui? = nil
local column: Frame? = nil -- столбик
local row: Frame? = nil -- ряд, который открывает «…» (телефон)
local store: Frame? = nil -- склад: кнопки, которым сейчас места нет; невидим
local scales: { UIScale } = {}
local entries: { Entry } = {}
local open = false -- ряд «…» открыт
local goal: string? = nil -- кнопка, которую зовёт нажать строка цели
local overrides: { [string]: () -> () } = {} -- кто временно забрал нажатие кнопки (учебная ночь)
local listeners: { (open: boolean) -> () } = {}
local seen: { size: Vector2, touch: boolean }? = nil -- экран прошлой раскладки

local function countOf(frame: Frame): number
	local count = 0
	for _, child in frame:GetChildren() do
		if child:IsA("GuiObject") and child.Visible then
			count += 1
		end
	end
	return count
end

-- Кнопку переносят между столбиком, рядом и складом; рамку (Visible) прячут и показывают только хозяева кнопок.
local function relayout()
	local gui, main, side, away = layer, column, row, store
	if not gui or not main or not side or not away then
		return
	end
	local view, touch = HudLayout.Screen()
	if not seen or seen.size ~= view or seen.touch ~= touch then
		seen = { size = view, touch = touch }
		MenuHud.CloseMore() -- повернули телефон или сменился экран
	end
	local phone = HudMath.Phone(view, touch)
	local guide = player:GetAttribute("GuideStep") :: number?
	local phase = ReplicatedStorage:GetAttribute("Phase") :: string?
	local line = 0 -- какая по счёту в столбике «…»
	local more = nil
	for _, entry in entries do
		local place: MenuRules.Place = if entry.name == MenuRules.More then "Hidden" else "Column"
		if phone then
			place = MenuRules.Phone(entry.name, guide, phase, goal)
		end
		local parent = if place == "Column" then main elseif place == "Row" then side else away
		if entry.holder.Parent ~= parent then
			entry.holder.Parent = parent
		end
		if entry.badge then
			entry.badge.Visible = not touch -- на касании клавиш нет
		end
		if entry.name == MenuRules.More and place == "Column" then
			more = entry.holder
		end
	end
	if more then
		for _, entry in entries do
			local holder = entry.holder
			if holder.Parent == main and holder.Visible and holder.LayoutOrder <= more.LayoutOrder then
				line += 1
			end
		end
	end
	-- рамка столбика — по экрану без верхней панели Roblox (IgnoreGuiInset), вырезы экрана уже учтены (DeviceSafeInsets)
	local topLimit = HudLayout.TopBar()
	local count = countOf(main)
	local top, s
	if phone then
		local height = HudLayout.LayerHeight(gui)
		local left, right = HudLayout.BottomBand()
		local cannon = HudMath.CannonTop(view, touch, height, left, right)
		top, s = HudMath.PhoneMenu(count, line, height, topLimit, HudLayout.InfoScale(), cannon)
	else
		top, s = HudMath.Menu(count, view.Y, HudLayout.Scale(), topLimit, HudLayout.InfoScale())
	end
	for _, scale in scales do
		scale.Scale = s
	end
	main.Position = UDim2.fromOffset(T.Margin, top)
	local step = (T.Button.Y + T.Gap) * s
	side.Position = UDim2.fromOffset(T.Margin + step, top + math.max(line - 1, 0) * step)
	side.Visible = open and more ~= nil
end

local function setOpen(value: boolean)
	if open == value then
		return
	end
	open = value
	for _, listener in listeners do
		listener(value)
	end
	relayout()
end

-- Ряд «…»: закрыть (после выбора, при смене фазы и экрана, пока меню спрятано).
function MenuHud.CloseMore()
	setOpen(false)
end

-- Кнопка, которую зовёт нажать строка цели (GoalController): на телефоне она в столбике, а не под «…»; nil — никакую.
function MenuHud.Goal(name: string?)
	if goal == name then
		return
	end
	goal = name
	MenuHud.CloseMore()
	relayout()
end

-- Вызвать listener, когда ряд «…» открылся или закрылся.
function MenuHud.OnMore(listener: (open: boolean) -> ())
	table.insert(listeners, listener)
end

local function strip(gui: ScreenGui, name: string, direction: Enum.FillDirection): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.BackgroundTransparency = 1
	frame.AnchorPoint = Vector2.zero
	local vertical = direction == Enum.FillDirection.Vertical
	frame.Size = if vertical then UDim2.fromOffset(T.Button.X, 0) else UDim2.fromOffset(0, T.Button.Y)
	frame.AutomaticSize = if vertical then Enum.AutomaticSize.Y else Enum.AutomaticSize.X
	frame.Parent = gui
	local list = Instance.new("UIListLayout")
	list.Padding = UDim.new(0, T.Gap)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.FillDirection = direction
	list.HorizontalAlignment = Enum.HorizontalAlignment.Left
	list.Parent = frame
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = frame
	table.insert(scales, scale)
	return frame
end

-- Три белых кружка на кнопке «…»: рамки поверх значка, растут вместе с кнопкой при нажатии.
local function dots(button: GuiButton)
	for i = -1, 1 do
		local dot = Instance.new("Frame")
		dot.Name = "Point"
		dot.BackgroundColor3 = UI.Colors.White
		dot.AnchorPoint = Vector2.new(0.5, 0.5)
		dot.Size = UDim2.fromOffset(T.Dot.Size, T.Dot.Size)
		dot.Position = UDim2.new(0.5, i * (T.Dot.Size + T.Dot.Gap), 0.5, 0)
		dot.ZIndex = 9
		dot.Parent = button
		UI.Corner(dot, T.Dot.Size)
		UI.Stroke(dot, UI.Flat.Stroke, 2)
	end
end

local function getColumn(): Frame
	if column then
		return column
	end
	local gui = UI.ScreenGui("MenuHud", 4, { Menu = false })
	gui.Parent = player:WaitForChild("PlayerGui")
	local main = strip(gui, "Colonne", Enum.FillDirection.Vertical)
	local side = strip(gui, "Rangee", Enum.FillDirection.Horizontal)
	side.Visible = false
	local away = Instance.new("Frame")
	away.Name = "Reserve"
	away.Visible = false
	away.Parent = gui
	layer, column, row, store = gui, main, side, away
	MenuHud.Add(MenuRules.More, "More", "purple", 3, function()
		setOpen(not open)
	end)
	HudLayout.Track(relayout)
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(relayout)
	gui:GetPropertyChangedSignal("Enabled"):Connect(function()
		if not gui.Enabled then
			MenuHud.CloseMore() -- окно или сцена броска: после них ряд сам не возвращается
		end
	end)
	local function changed()
		MenuHud.CloseMore()
		relayout()
	end
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(changed)
	player:GetAttributeChangedSignal("GuideStep"):Connect(changed)
	-- только Studio, проверки без мыши: атрибут игрока DevMenuMore = true — открыть ряд, DevMenuPress = имя кнопки — нажать
	-- её (как игрок: спрятанная не нажимается)
	if GameConfig.DevMode then
		player:GetAttributeChangedSignal("DevMenuMore"):Connect(function()
			setOpen(player:GetAttribute("DevMenuMore") == true)
		end)
		player:GetAttributeChangedSignal("DevMenuPress"):Connect(function()
			local name = player:GetAttribute("DevMenuPress")
			player:SetAttribute("DevMenuPress", nil)
			for _, entry in entries do
				local shown = entry.holder.Visible and entry.holder.Parent ~= store and gui.Enabled
				if entry.name == name and shown then
					entry.press()
				end
			end
		end)
	end
	return main
end

-- Кнопка меню по имени (nil — ещё не добавлена): для пульса и подсказок. Прячет её только хозяин.
function MenuHud.Get(name: string): GuiButton?
	for _, entry in entries do
		if entry.name == name then
			return entry.button
		end
	end
	return nil
end

-- Временно забрать нажатие кнопки (учебная ночь D119: щит закрывает учебную дверь, а не открывает окно); nil — вернуть.
function MenuHud.Override(name: string, onClick: (() -> ())?)
	overrides[name] = onClick
end

-- Жёлтая стрелка справа от кнопки, качается к ней. Это «▼» на боку: «◀» телефоны рисуют цветной картинкой.
local function arrow(holder: Frame)
	local A = T.Arrow
	local rest = UDim2.new(1, A.Far + A.Size / 2, 0.5, 0)
	local mark = UI.Text(holder, "▼", {
		Name = "Fleche",
		Size = UDim2.fromOffset(A.Text, A.Text),
		Position = rest,
		AnchorPoint = Vector2.new(0.5, 0.5),
		TextSize = A.Text,
		Color = UITokens.Tutorial.Guide,
		Thickness = A.Edge,
		ZIndex = 14,
	})
	mark.Rotation = 90
	local scale = Instance.new("UIScale")
	scale.Scale = A.Scale
	scale.Parent = mark
	local swing = TweenInfo.new(A.Time, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true)
	TweenService:Create(mark, swing, { Position = rest - UDim2.fromOffset(A.Far - A.Near, 0) }):Play()
end

-- Подсказка «нажми сюда» (D119): кнопка пульсирует, рядом качается стрелка. Числа — UITokens.MenuHud.Pulse и Arrow.
function MenuHud.Pulse(name: string, on: boolean)
	local button = MenuHud.Get(name)
	local scale = button and button:FindFirstChild("ButtonScale") :: UIScale?
	if not button or not scale then
		return
	end
	local holder = button.Parent :: Frame
	local mark = holder:FindFirstChild("Fleche")
	if on then
		Motion.PulseScale(scale, T.Pulse.Amp, T.Pulse.Freq)
		if not mark then
			arrow(holder)
		end
	else
		Motion.StopIdle(scale)
		scale.Scale = 1
		if mark then
			mark:Destroy()
		end
	end
end

-- Кнопка меню: имя, название (атрибут Label; подписью не рисуется), тема кнопки и порядок сверху вниз (если имени нет в UITokens.MenuHud), действие;
-- opts — иконка и клавиша. Возвращает кнопку; прятать — её рамку (button.Parent.Visible).
function MenuHud.Add(
	name: string,
	text: string,
	theme: string,
	order: number,
	onClick: () -> (),
	opts: Options?
): GuiButton
	local o = opts or {}
	local holder = Instance.new("Frame")
	holder.Name = name
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromOffset(T.Button.X, T.Button.Y)
	holder.LayoutOrder = T.Order[name] or order
	holder.Parent = getColumn()
	local icon = HudIcons.Get(o.icon or name) -- силуэт отмечен в наборе: кнопка нарисует его с обводкой
	local button = UI.Button(holder, {
		Name = "Bouton",
		Theme = T.Themes[name] or theme,
		Size = T.Button,
		Position = UDim2.fromScale(0.5, 0.5),
		-- только значок; подпись — запасной вид для кнопки без значка
		Text = if icon == "" and name ~= MenuRules.More then text else nil,
		TextSize = T.Text,
		Icon = if icon ~= "" then icon else nil,
		IconSize = T.IconSize,
	})
	button:SetAttribute("Label", text)
	if name == MenuRules.More then
		dots(button)
	end
	local mark: Frame? = nil
	if o.key and UserInputService.KeyboardEnabled then
		local badge = Instance.new("Frame")
		badge.Name = "Touche"
		badge.BackgroundColor3 = UI.Colors.White
		badge.Size = UDim2.fromOffset(T.KeySize, T.KeySize)
		badge.AnchorPoint = Vector2.new(0.5, 0.5)
		badge.Position = UDim2.new(1, -3, 0, 3)
		badge.ZIndex = 12
		badge.Parent = holder
		mark = badge
		UI.Corner(badge, 5)
		UI.Stroke(badge, UI.Flat.Stroke, 2)
		UI.Text(badge, o.key.Name, {
			Name = "Texte",
			TextSize = T.KeySize - 7,
			ZIndex = 13,
			Color = UI.Flat.Stroke,
			Thickness = 0,
		})
	end
	local function press()
		if name ~= MenuRules.More then
			MenuHud.CloseMore() -- выбрали: ряд закрывается
		end
		(overrides[name] or onClick)()
	end
	table.insert(entries, { name = name, holder = holder, button = button, badge = mark, press = press })
	Motion.BindButton(button, T.Hover, nil, press)
	-- кнопку прячут и показывают её рамкой (обучение, магазин): место освобождается, столбик встаёт заново
	holder:GetPropertyChangedSignal("Visible"):Connect(relayout)
	relayout()
	return button
end

return MenuHud
