-- Показывает короткие сообщения сервера уведомлениями-Toast в колонке справа (UI_KIT.md): левее колонки меню HUD v2
-- и ниже таймера (D49: не перекрывают «Инвентарь», «Защиту» и таймер). Сообщений не больше, чем помещается в высоту
-- колонки (на телефоне — 2), а на узком телефоне, где колонка по ширине заходит на «Бросить», — только до верха этой
-- кнопки. На узком телефоне, где колонка заходит под плашку входа в зону, на время показа плашки уведомления
-- спрятаны; при открытом окне меню — справа от окна поверх всего, а где места нет (телефон) — ждут закрытия окна
-- (D50). Под экраном загрузки колонка тоже спрятана: строка, пришедшая при входе (гостю — о защите, D127), ждёт его
-- конца. Новое сообщение выезжает справа и уезжает обратно, пробыв на экране lifetime секунд (время, пока колонка
-- или весь слой — сценой броска — спрятаны, не считается).
-- Текст — строка (переводит AutoLocalize) или сообщение Loc.Msg (собирает Loc на языке игрока, D105).
-- Зависит от Remotes, Loc, UIKit, UITokens, UI/HudLayout, UI/OpenWindow, CarryHud (кнопка «Бросить» —
-- CarryController), LevelBanner (плашка зоны — ZoneController), слоя загрузки «Chargement» (src/first/LoadingScreen).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Loc = require(Shared:WaitForChild("Loc"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UIKit = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("UIKit"))
local HudLayout = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudLayout"))
local OpenWindow = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("OpenWindow"))

local SLIDE_INFO = TweenInfo.new(UITokens.Motion.Slide, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local HIDDEN = UDim2.fromScale(1.2, 0) -- за правым краем колонки
local LOADING = "Chargement" -- слой экрана загрузки в PlayerGui

local NotifyController = {}

local column: Frame
local layer: ScreenGui
local order = 0

-- Сколько уведомлений помещается по высоте колонки (HUD v3: колонка невысокая — на телефоне одно уведомление,
-- персонажа не закрывает).
local function capacity(): number
	local cfg = UITokens.Layout.Toasts
	local pad = UITokens.Spacing.Medium
	return math.max(1, math.floor((column.AbsoluteSize.Y + pad) / (cfg.itemHeight + pad)))
end

local function hide(slot: Frame, toast: Frame)
	if not slot.Parent then
		return
	end
	local tween = TweenService:Create(toast, SLIDE_INFO, { Position = HIDDEN })
	tween.Completed:Once(function()
		slot:Destroy()
	end)
	tween:Play()
end

-- Показать сообщение (строка или Loc.Msg). kind: Info (по умолчанию), Stop (отказ), Go (успех).
function NotifyController.Show(text: Loc.Text, kind: UIKit.ButtonKind?)
	local cfg = UITokens.Layout.Toasts
	order += 1

	local slot = Instance.new("Frame")
	slot.Name = "ToastSlot"
	slot.BackgroundTransparency = 1
	slot.Size = UDim2.new(1, 0, 0, cfg.itemHeight)
	slot.LayoutOrder = order
	slot.Parent = column

	local toast = UIKit.Toast({ text = Loc.Text(text), kind = kind, parent = slot, position = HIDDEN })
	local label = toast:FindFirstChildWhichIsA("TextLabel")
	if label then
		label.AutoLocalize = not Loc.IsMsg(text) -- сообщение уже переведено
	end
	TweenService:Create(toast, SLIDE_INFO, { Position = UDim2.fromScale(0, 0) }):Play()
	-- срок жизни идёт, только пока колонка видна: спрятанное на время окна, плашки зоны (D50) или сцены броска (D127:
	-- строка ночи тому, кто сразу выстрелил) уведомление дождётся
	task.spawn(function()
		local left = cfg.lifetime
		while left > 0 and slot.Parent do
			local dt = task.wait(0.1)
			if column.Visible and layer.Enabled then
				left -= dt
			end
		end
		hide(slot, toast)
	end)

	local slots = {}
	for _, child in column:GetChildren() do
		if child:IsA("Frame") then
			table.insert(slots, child)
		end
	end
	table.sort(slots, function(a, b)
		return a.LayoutOrder < b.LayoutOrder
	end)
	for i = 1, #slots - math.min(cfg.maxCount, capacity()) do
		slots[i]:Destroy()
	end
end

-- HUD v3: колонка уведомлений — сверху по центру, сразу под верхней панелью Roblox (владелец 2026-11-29: ниже они
-- закрывали подпись над существом в руках и над игроком; плашка входа в зону короткая — на 1 с может наложиться;
-- справа сверху на ПК — список игроков Roblox). Пока открыто окно меню — в полосе справа
-- от окна, а если она уже minWidth (телефон) — спрятаны до закрытия окна (D50).
local function placeColumn()
	local cfg = UITokens.Layout.Toasts
	local viewport = workspace.CurrentCamera.ViewportSize
	local loaded = Players.LocalPlayer.PlayerGui:FindFirstChild(LOADING) == nil
	local window = OpenWindow.Get()
	if window then
		local free = viewport.X - window.AbsolutePosition.X - window.AbsoluteSize.X - 2 * cfg.menuGap
		column.AnchorPoint = Vector2.new(1, 0)
		column.Size = UDim2.new(0, math.min(free, cfg.maxWidth), cfg.size.Y.Scale, 0)
		column.Position = UDim2.new(1, -cfg.menuGap, 0, cfg.timerGap)
		column.Visible = loaded and free >= cfg.minWidth
		return
	end
	local zone = UITokens.LevelBanner
	column.AnchorPoint = Vector2.new(0.5, 0)
	column.Size = cfg.size
	column.Position = UDim2.new(0.5, 0, 0, HudLayout.Under(zone.Top)) -- под панелью обучения, если она есть (D119)
	column.Visible = loaded
end

function NotifyController.Init()
	local cfg = UITokens.Layout.Toasts
	-- поверх окон меню (12–13): окна оставляют уведомления видимыми, под окном они читались наполовину (D50)
	local gui = UIKit.ScreenGui("Toasts", UITokens.Layout.Toasts.displayOrder)
	layer = gui
	column = Instance.new("Frame")
	column.Name = "Column"
	column.BackgroundTransparency = 1
	column.AnchorPoint = Vector2.new(1, 0)
	column.Size = cfg.size
	column.Parent = gui
	HudLayout.Track(placeColumn)
	UIKit.Constrain(column, {
		minSize = Vector2.new(cfg.minWidth, 0),
		maxSize = Vector2.new(cfg.maxWidth, math.huge),
	})
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, UITokens.Spacing.Medium)
	layout.Parent = column

	Remotes.Get(Remotes.Names.Notify).OnClientEvent:Connect(function(text: Loc.Text, kind: string?)
		NotifyController.Show(text, kind :: any)
	end)
	-- окна меню открываются и закрываются в своих контроллерах: проверять несколько раз в секунду (дёшево)
	task.spawn(function()
		while true do
			task.wait(cfg.windowCheck)
			placeColumn()
		end
	end)
end

return NotifyController
