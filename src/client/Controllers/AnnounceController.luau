-- Строка объявления вверху по центру (D100, владелец 2026-12-11): «<Игрок> поймал Легендарного монстра: <имя>!» — у всех на
-- своём сервере. Сервер шлёт Remotes.Announce (текст, редкость); цвет панели — по редкости (UITokens.Rarity).
-- Судная ночь (D119, RaidNightController) — та же строка крупнее и своего цвета (rarity = "Raid"), вне очереди.
-- Показывает по одному, остальные ждут в очереди (не больше UITokens.Announce.Queue). Строка ночи ждёт только одна,
-- последняя: под открытым окном меню иначе копились бы старые; утром она не нужна (DropRaid, D127). Стоит под плашкой
-- зоны.
-- Текст — строка или Loc.Msg (D105).
-- Зависит от Loc, Remotes, UITokens, StudUI, UI/HudLayout.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Loc = require(Shared:WaitForChild("Loc"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local HudLayout = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudLayout"))

local CFG = UITokens.Announce

local AnnounceController = {}

local group: CanvasGroup
local label: TextLabel
local panel: GuiObject
local screen: ScreenGui
local raid = false -- на экране строка Судной ночи: крупнее обычной
local queue: { { text: string, rarity: string } } = {}
local busy = false

local place: () -> ()

local function build(gui: ScreenGui)
	group = Instance.new("CanvasGroup")
	group.Name = "Announce"
	group.BackgroundTransparency = 1
	group.AnchorPoint = Vector2.new(0.5, 0)
	group.Size = UDim2.fromOffset(CFG.Size.X + 12, CFG.Size.Y + 12)
	group.Position = UDim2.new(0.5, 0, 0, CFG.Top)
	group.GroupTransparency = 1
	group.Visible = false
	group.Parent = gui
	local scale = Instance.new("UIScale")
	scale.Parent = group
	place = function()
		local k = HudLayout.Scale()
		scale.Scale = k
		local size = if raid then CFG.Raid.Size else CFG.Size
		local width = math.min(size.X, HudLayout.LayerWidth(gui) / k - 2 * CFG.Margin)
		group.Size = UDim2.fromOffset(width + 12, size.Y + 12)
		panel.Size = UDim2.fromOffset(width, size.Y)
		group.Position = UDim2.new(0.5, 0, 0, HudLayout.Under(CFG.Top)) -- под панелью обучения, если она есть
	end
	panel = UI.StudPanel(group, {
		Name = "Panneau",
		Size = UDim2.fromOffset(CFG.Size.X, CFG.Size.Y),
		Position = UDim2.fromOffset(6, 6),
		Gradient = UITokens.ToColorSequence(UITokens.Rarity.Legendary),
		Corner = 10,
	})
	label = UI.Text(panel, "", { Name = "Texte", Size = UDim2.new(1, -20, 1, -8), Max = CFG.Raid.TextMax, ZIndex = 10 })
	HudLayout.Track(place)
end

local function paint(rarity: string)
	raid = rarity == "Raid"
	local limit = label:FindFirstChildOfClass("UITextSizeConstraint")
	if limit then
		limit.MaxTextSize = if raid then CFG.Raid.TextMax else CFG.TextMax
	end
	place()
	local g = if raid then CFG.Raid.Gradient else (UITokens.Rarity[rarity] or UITokens.Rarity.Legendary)
	local grad = panel:FindFirstChild("Degrade") :: UIGradient?
	if grad then
		grad.Color = UITokens.ToColorSequence(g)
	end
end

local function pump()
	if busy or not screen.Enabled then -- слой спрятан сценой броска: строка подождёт, пока её видно
		return
	end
	local item = table.remove(queue, 1)
	if not item then
		return
	end
	busy = true
	Loc.Set(label, item.text)
	paint(item.rarity)
	group.Visible = true
	TweenService:Create(group, TweenInfo.new(CFG.In), { GroupTransparency = 0 }):Play()
	task.delay(CFG.In + CFG.Hold, function()
		local out = TweenService:Create(group, TweenInfo.new(CFG.Out), { GroupTransparency = 1 })
		out:Play()
		out.Completed:Wait()
		group.Visible = false
		busy = false
		pump()
	end)
end

-- Снять строку ночи, которая ещё ждёт (на экране — досмотрят).
function AnnounceController.DropRaid()
	for i = #queue, 1, -1 do
		if queue[i].rarity == "Raid" then
			table.remove(queue, i)
		end
	end
end

function AnnounceController.Show(text: Loc.Text, rarity: string?)
	if rarity == "Raid" then
		AnnounceController.DropRaid()
		table.insert(queue, 1, { text = text, rarity = rarity }) -- важнее чужих поимок
	elseif #queue >= CFG.Queue then
		return
	else
		table.insert(queue, { text = text, rarity = rarity or "Legendary" })
	end
	pump()
end

function AnnounceController.Init()
	local gui = UI.ScreenGui("Announce", 31, { Menu = false, ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets })
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	screen = gui
	build(gui)
	gui:GetPropertyChangedSignal("Enabled"):Connect(function()
		task.defer(pump) -- закрытое шкалой окно возвращает слой на миг, сцена тут же прячет его снова (StudMotion.CloseNow)
	end)
	Remotes.Get(Remotes.Names.Announce).OnClientEvent:Connect(function(text: Loc.Text, rarity: string?)
		if type(text) == "string" or Loc.IsMsg(text) then
			AnnounceController.Show(text, rarity)
		end
	end)
end

return AnnounceController
