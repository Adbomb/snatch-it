-- Окно «Настройки» (D80, Stud-UI D20): кнопка-шестерёнка в колонке меню слева (MenuHud «Settings», серая, пятая) и
-- маленькое окно с переключателями — «Музыка» (раньше отдельная кнопка меню: с шестой кнопкой колонка на телефоне
-- мельче D32), «Звуки», «Меньше вспышек» и «Меньше тряски» (слева название и подсказка, справа
-- кнопка «ВКЛ» зелёная / «ВЫКЛ» серая). Окно только показывает и просит: нажатие шлёт серверу желаемое значение
-- (Remotes SettingsAction: ключ, true | false), сервер пишет профиль и отвечает атрибутами игрока Music, Sounds,
-- LessFlashes, LessShake (Services/SettingsService); Music включает и выключает музыку (MusicController.SetEnabled),
-- Sounds — все эффекты, шаги и прыжок своего персонажа (Util/SoundBus). По атрибутам — при входе и при каждом
-- изменении — сцена поимки сразу получает настройки (World/CaptureGrade.SetComfort: вспышки → импульс яркости,
-- тряска × CaptureVfx.Comfort.ShakeScale).
-- Пока ответ не пришёл (не дольше UITokens.Settings.Wait), кнопка приглушена и повторно не шлёт.
-- Во время поимки (атрибут Catching) и броска (ThrowState от сервера) окно закрывается: сцена идёт без меню.
-- Адаптивно, как «Улучшение музея»: ширина — по экрану, на телефоне масштаб не меньше PhoneScale, кнопка на касании
-- не ниже MinTouch px экрана (D32); окно не выше экрана — строки в прокрутке, шапка и крестик на месте.
-- В Studio экран подменяют атрибуты игрока DevViewport и DevTouch.
-- Зависит от Shared/StudUI, Remotes, Config/GameConfig, Config/UITokens, UI/MenuHud, UI/HudIcons, World/CaptureGrade,
-- Controllers/MusicController, Util/SoundBus.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local Client = script.Parent.Parent
local HudIcons = require(Client:WaitForChild("UI"):WaitForChild("HudIcons"))
local MenuHud = require(Client:WaitForChild("UI"):WaitForChild("MenuHud"))
local CaptureGrade = require(Client:WaitForChild("World"):WaitForChild("CaptureGrade"))
local MusicController = require(Client:WaitForChild("Controllers"):WaitForChild("MusicController"))
local SoundBus = require(Client:WaitForChild("Util"):WaitForChild("SoundBus"))

local T = UITokens.Settings
local player = Players.LocalPlayer

-- Строки окна: ключ настройки (атрибут игрока и ключ профиля Settings), название и подсказка.
local ROWS = {
	{
		key = "Music",
		title = "Music",
		hint = "Music in the lobby and during launch",
	},
	{
		key = "Sounds",
		title = "Sounds",
		hint = "Training, launch and catching sounds",
	},
	{
		key = "LessFlashes",
		title = "Fewer flashes",
		hint = "Soft glow instead of flashes",
	},
	{
		key = "LessShake",
		title = "Less shaking",
		hint = "The camera barely shakes",
	},
}

local SettingsController = {}

type Profile = { key: string, window: Vector2, boost: number, button: Vector2, row: number, scroll: boolean }

local profile: Profile
local gui: ScreenGui? = nil
local menu: any = nil
local toggles: { [string]: GuiButton } = {}
local shown: { [string]: string } = {} -- что показано на кнопке: "on" | "off" | "wait" (перекраска — только при смене)
local pending: { [string]: number } = {} -- ключ → до какого os.clock() ждём ответа сервера

local function isOn(key: string): boolean
	return player:GetAttribute(key) == true
end

-- Настройки в сцену поимки (по атрибутам, которые ставит сервер).
local function apply()
	CaptureGrade.SetComfort(isOn("LessFlashes"), isOn("LessShake"))
	-- музыка: до ответа сервера (атрибута ещё нет) — играет, как по умолчанию в профиле
	MusicController.SetEnabled(player:GetAttribute("Music") ~= false)
	SoundBus.SetEnabled(player:GetAttribute("Sounds") ~= false)
end

-- Раскладка под текущий экран (как у «Улучшения музея»).
local function measure(): Profile
	local fake = GameConfig.DevMode and player:GetAttribute("DevViewport")
	local inset = GuiService:GetGuiInset().Y
	local viewport = if typeof(fake) == "Vector2" then fake else workspace.CurrentCamera.ViewportSize
	local screen = math.clamp(
		math.min(viewport.X / Motion.REFERENCE.X, viewport.Y / Motion.REFERENCE.Y),
		Motion.MIN_SCALE,
		Motion.MAX_SCALE
	)
	local touch = if typeof(fake) == "Vector2"
		then player:GetAttribute("DevTouch") == true
		else UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
	local scale = if touch then math.max(screen, T.PhoneScale) else screen
	local w = math.clamp(math.floor((viewport.X - 2 * T.Margin) / scale), T.MinWindow.X, T.Window.X)
	local height = if touch then math.max(T.Button.Y, math.ceil(T.MinTouch / scale)) else T.Button.Y
	local row = math.max(T.Row, height + 2 * T.RowPad)
	-- окно — между кнопками Roblox и нижним краем экрана; строки, что не влезли, — в прокрутке
	local room = math.floor((viewport.Y - inset - 2 * T.Margin) / scale)
	local full = T.HeaderHeight + T.Pad + #ROWS * (row + T.Pad)
	local h = math.min(full, room)
	return {
		key = ("%dx%d:%d"):format(w, h, height),
		window = Vector2.new(w, h),
		boost = scale / Motion.ScreenScale(),
		button = Vector2.new(T.Button.X, height),
		row = row,
		scroll = full > room,
	}
end

-- Кнопки строк по атрибутам: «ВКЛ» зелёная, «ВЫКЛ» серая; ждём ответа — приглушена.
local function render()
	for key, button in toggles do
		local waiting = pending[key] ~= nil and os.clock() < (pending[key] :: number)
		local on = isOn(key)
		local state = if waiting then "wait" elseif on then "on" else "off"
		if shown[key] ~= state then
			shown[key] = state
			UI.Recolor(button, if on then "green" else "gray")
			UI.SetButtonText(button, if on then "ON" else "OFF")
			UI.SetDisabled(button, waiting)
			button:SetAttribute("On", on)
		end
	end
end

-- Просьба серверу: переключить настройку key (шлётся желаемое значение, не «переключи»: повтор не меняет итог).
local function request(key: string)
	local now = os.clock()
	if pending[key] and now < pending[key] then
		return -- прошлый запрос ещё не подтверждён сервером
	end
	pending[key] = now + T.Wait
	Remotes.Get(Remotes.Names.SettingsAction):FireServer(key, not isOn(key))
	render()
	task.delay(T.Wait, function()
		-- ответа нет (отказ сервера или частые нажатия) — кнопка снова доступна
		if pending[key] and os.clock() >= pending[key] then
			pending[key] = nil
			render()
		end
	end)
end

local function build()
	profile = measure()
	if gui then
		if menu and menu.Destroy then
			menu.Destroy()
		end
		gui:Destroy()
	end
	table.clear(toggles)
	table.clear(shown)
	local screen = UI.ScreenGui("Reglages", 12)
	screen.Enabled = false
	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen
	local inset = GuiService:GetGuiInset().Y
	local win = UI.Window(screen, {
		Size = profile.window,
		Title = "Settings",
		Header = T.Header,
		Icon = HudIcons.Get("Settings"),
		TitleWidth = profile.window.X - 180,
		Position = UDim2.new(0.5, 0, 0.5, inset / 2),
	})
	local corps = win.Corps
	local W = win.Width - 5
	local b = profile.button
	local rowH = profile.row
	local rowW = W - 2 * T.Pad
	local textW = rowW - 3 * T.RowPad - b.X
	local titleH = math.floor((rowH - 2 * T.RowPad) * T.TitleGap)
	local list = UI.ScrollList(corps, {
		Size = UDim2.fromOffset(W, corps.Size.Y.Offset),
		Position = UDim2.new(),
		Padding = T.Pad,
		PadTop = T.Pad,
		PadLeft = T.Pad,
		PadBottom = T.Pad,
		BarThickness = if profile.scroll then nil else 0,
		ZIndex = 3,
	})
	list.ScrollingEnabled = profile.scroll
	for i, row in ROWS do
		local box = UI.InsetBox(list, {
			Name = "Ligne_" .. row.key,
			Size = UDim2.fromOffset(rowW, rowH),
			LayoutOrder = i,
			ZIndex = 4,
		})
		UI.Text(box, row.title, {
			Name = "Titre",
			Size = UDim2.fromOffset(textW, titleH),
			Position = UDim2.fromOffset(T.RowPad, T.RowPad),
			AnchorPoint = Vector2.zero,
			AlignX = Enum.TextXAlignment.Left,
			Max = T.TitleText,
			Min = T.MinText,
			ZIndex = 6,
		})
		UI.Text(box, row.hint, {
			Name = "Aide",
			Font = "Bold",
			Color = T.Hint,
			Size = UDim2.fromOffset(textW, rowH - 2 * T.RowPad - titleH),
			Position = UDim2.fromOffset(T.RowPad, T.RowPad + titleH),
			AnchorPoint = Vector2.zero,
			AlignX = Enum.TextXAlignment.Left,
			Max = T.HintText,
			Min = T.MinText,
			ZIndex = 6,
		})
		local button = UI.Button(box, {
			Name = "Interrupteur",
			Theme = "gray",
			Size = b,
			Position = UDim2.new(1, -T.RowPad - b.X / 2, 0.5, 0),
			Text = "OFF",
			TextSize = T.ButtonText,
			ZIndex = 7,
		})
		button:SetAttribute("Key", row.key)
		Motion.BindButton(button, 1.05, nil, function()
			request(row.key)
		end)
		toggles[row.key] = button
	end
	-- крестик «Fermer» привязывает сам Motion.Window
	menu = Motion.Window(screen, win.Fenetre, { Keep = { Toasts = true, Reglages = true }, Size = profile.boost })
	render()
end

local function isOpen(): boolean
	return menu ~= nil and menu.IsOpen
end

-- Открыть окно (кнопка меню). Во время поимки — нельзя: сцена идёт без меню.
function SettingsController.Open()
	if player:GetAttribute("Catching") then
		return
	end
	if not menu or measure().key ~= profile.key then
		build()
	end
	render()
	menu.Open()
end

function SettingsController.Close()
	if isOpen() then
		menu.Close()
	end
end

local function toggle()
	if isOpen() then
		menu.Close()
	else
		SettingsController.Open()
	end
end

function SettingsController.Init()
	MenuHud.Add("Settings", "Settings", "gray", 5, toggle, { icon = "Settings" })
	SoundBus.OwnSteps(player)
	apply()
	for _, row in ROWS do
		player:GetAttributeChangedSignal(row.key):Connect(function()
			pending[row.key] = nil -- сервер ответил
			apply()
			render()
		end)
	end
	player:GetAttributeChangedSignal("Catching"):Connect(function()
		if player:GetAttribute("Catching") then
			SettingsController.Close()
		end
	end)
	Remotes.Get(Remotes.Names.ThrowState).OnClientEvent:Connect(function(state)
		if state ~= nil then
			SettingsController.Close() -- шкала броска пошла: окно не мешает сцене
		end
	end)
	if GameConfig.DevMode then -- только Studio: проверка окна из MCP без ввода (атрибут игрока DevSettingsOpen)
		player:GetAttributeChangedSignal("DevSettingsOpen"):Connect(function()
			if player:GetAttribute("DevSettingsOpen") then
				SettingsController.Open()
			else
				SettingsController.Close()
			end
		end)
	end
end

return SettingsController
