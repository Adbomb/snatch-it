-- Презентация экспоната после размещения (UI_KIT.md): Common/Uncommon — только уведомление сервера; в музее ×3 Обычный и
-- Редкий падают на место с пылью (D123: CreatureController.Drop) — кроме своего показа на шаге обучения Earned;
-- Rare/Legendary/Secret — прожектор на витрину и крупное название с плашкой редкости над экспонатом.
-- Владелец дополнительно видит баннер на экране, подъём-вращение экспоната и слышит звук (если задан).
-- Всё создаётся только на этом клиенте. Зависит от Remotes, GuideRules, PenRules, Items, Rarities, GameConfig, UIKit,
-- UITokens, UI/HudLayout, World/CaptureVfx, CreatureController, Util/SoundBus.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local Items = require(Shared:WaitForChild("Config"):WaitForChild("Items"))
local PenRules = require(Shared:WaitForChild("PenRules"))
local Rarities = require(Shared:WaitForChild("Config"):WaitForChild("Rarities"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local RoofSlots = require(Shared:WaitForChild("RoofSlots"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local CaptureVfx = require(script.Parent.Parent:WaitForChild("World"):WaitForChild("CaptureVfx"))
local HudLayout = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudLayout"))
local UIKit = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("UIKit"))
local CreatureController = require(script.Parent:WaitForChild("CreatureController"))
local SoundBus = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("SoundBus"))

type Payload = { itemId: string, rarity: string?, slot: number, plot: number } -- rarity — особи (D100)

local EXHIBIT_WAIT = 1 -- секунд ждём, пока Part экспоната дойдёт до клиента

local player = Players.LocalPlayer
local gui: ScreenGui

local PresentationController = {}

local function findPlot(index: number): Model?
	local world = workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("PlotIndex") == index then
			return plot :: Model
		end
	end
	return nil
end

local function findExhibit(plot: Model, slot: number): BasePart?
	local deadline = os.clock() + EXHIBIT_WAIT
	repeat
		local exhibits = plot:FindFirstChild(if RoofSlots.Is(slot) then "RoofExhibits" else "Exhibits")
		for _, part in if exhibits then exhibits:GetChildren() else {} do
			if part:IsA("BasePart") and part:GetAttribute("Slot") == slot then
				return part
			end
		end
		task.wait()
	until os.clock() > deadline
	return nil
end

-- Прожектор цветом редкости: SpotLight в лампе ниши над постаментом (Showcase_<slot>/Lamp/PresentationLight, D48-C).
-- Если лампы нет — временный прожектор над постаментом. Возвращает функцию, которая всё возвращает как было.
local function addSpotlight(showcase: BasePart, rarity: string): () -> ()
	local cfg = GameConfig.Presentation
	local lamp = showcase:FindFirstChild("Lamp")
	local light = lamp and lamp:FindFirstChild("PresentationLight")
	if light and light:IsA("SpotLight") then
		light.Color = UITokens.RarityColor(rarity)
		light.Range = cfg.LightRange
		light.Angle = cfg.LightAngle
		light.Brightness = cfg.LightBrightness
		light.Shadows = true
		light.Enabled = true
		return function()
			light.Enabled = false
		end
	end
	local attachment = Instance.new("Attachment")
	attachment.Name = "PresentationLight"
	attachment.Position = Vector3.new(0, showcase.Size.Y / 2 + cfg.LightHeight, 0)
	local spot = Instance.new("SpotLight")
	spot.Face = Enum.NormalId.Bottom
	spot.Color = UITokens.RarityColor(rarity)
	spot.Range = cfg.LightRange
	spot.Angle = cfg.LightAngle
	spot.Brightness = cfg.LightBrightness
	spot.Shadows = true
	spot.Parent = attachment
	attachment.Parent = showcase
	return function()
		attachment:Destroy()
	end
end

-- Крупное название и плашка редкости над экспонатом (BillboardGui в PlayerGui, Adornee — экспонат).
local function addTitle(adornee: BasePart, def: Items.ItemDef): Instance
	local cfg = GameConfig.Presentation
	local billboard = Instance.new("BillboardGui")
	billboard.Name = "PresentationTitle"
	billboard.Adornee = adornee
	billboard.Size = cfg.TitleSize
	billboard.StudsOffset = Vector3.new(0, adornee.Size.Y / 2 + cfg.TitleHeight, 0)
	billboard.MaxDistance = cfg.TitleMaxDistance
	billboard.AlwaysOnTop = true
	billboard.ResetOnSpawn = false

	local layout = Instance.new("UIListLayout")
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = billboard
	UIKit.Text({
		text = def.displayName,
		textSize = UITokens.TextSize.Huge,
		color = UITokens.RarityColor(def.rarity),
		parent = billboard,
		size = UDim2.fromScale(1, 0.62),
		layoutOrder = 1,
	})
	UIKit.RarityTag(def.rarity, { parent = billboard, size = UDim2.fromScale(0.55, 0.34), layoutOrder = 2 })
	billboard.Parent = player:WaitForChild("PlayerGui")
	return billboard
end

-- Баннер на экране владельца: название и редкость. Стоит под строкой цели и первым уведомлением («Pedestal 3: … instead
-- of …» приходит вместе с ним) — на телефоне они ложились друг на друга.
local function addBanner(def: Items.ItemDef): Instance
	local cfg = UITokens.Layout.PresentationBanner
	local under = HudLayout.Under(UITokens.LevelBanner.Top)
		+ UITokens.Layout.Toasts.itemHeight
		+ UITokens.Spacing.Medium
	local top = math.max(cfg.position.Y.Scale * HudLayout.LayerHeight(gui), under)
	local panel, body = UIKit.Panel({
		parent = gui,
		anchorPoint = Vector2.new(0.5, 0),
		position = UDim2.new(cfg.position.X.Scale, 0, 0, top),
		size = cfg.size,
	})
	UIKit.Constrain(panel, { minSize = cfg.minSize, maxSize = cfg.maxSize })
	local layout = Instance.new("UIListLayout")
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = body
	UIKit.Text({
		text = def.displayName,
		onLight = true,
		textSize = UITokens.TextSize.Huge,
		parent = body,
		size = UDim2.fromScale(1, 0.58),
		layoutOrder = 1,
	})
	UIKit.RarityTag(def.rarity, { parent = body, size = UDim2.fromScale(0.45, 0.38), layoutOrder = 2 })
	return panel
end

-- Подъём и оборот экспоната у владельца: двигается локальная копия, оригинал на время скрыт.
local function liftAndSpin(exhibit: BasePart, duration: number): () -> ()
	local cfg = GameConfig.Presentation
	local copy = exhibit:Clone()
	-- У копии оставляем только детали (модель «Visual»), подпись и прочее убираем.
	for _, child in copy:GetChildren() do
		if not child:IsA("BasePart") then
			child:Destroy()
		end
	end
	copy.Anchored = true
	copy.CanCollide = false
	copy.CanQuery = false
	copy.Parent = workspace
	local hidden = { exhibit }
	for _, d in exhibit:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(hidden, d)
		end
	end
	for _, p in hidden do
		p.LocalTransparencyModifier = 1
	end
	local label = exhibit:FindFirstChild("Label")
	if label and label:IsA("BillboardGui") then
		label.Enabled = false
	end

	local base = exhibit.CFrame
	local progress = Instance.new("NumberValue")
	progress.Changed:Connect(function(t: number)
		copy.CFrame = base
			* CFrame.new(0, cfg.LiftHeight * math.sin(math.pi * t), 0)
			* CFrame.Angles(0, 2 * math.pi * cfg.SpinTurns * t, 0)
	end)
	local tween = TweenService:Create(progress, TweenInfo.new(duration, Enum.EasingStyle.Sine), { Value = 1 })
	tween:Play()

	return function()
		tween:Cancel()
		progress:Destroy()
		copy:Destroy()
		for _, p in hidden do
			p.LocalTransparencyModifier = 0
		end
		if label and label:IsA("BillboardGui") then
			label.Enabled = true
		end
	end
end

-- Монстр падает на место; пыль — когда коснулся пола, размером с монстра.
local function drop(plot: Model, slot: number)
	local exhibit = findExhibit(plot, slot)
	if not exhibit then
		return
	end
	local cfg = GameConfig.MonsterWalk.Drop
	local foot = exhibit.Position - Vector3.new(0, exhibit.Size.Y / 2, 0)
	CreatureController.Drop(exhibit)
	task.delay(cfg.Seconds * cfg.Land, function()
		local scale = exhibit.Size.Y / GameConfig.MonsterSize.Height.Common
		CaptureVfx.Event(workspace, "Drop", foot, Color3.new(1, 1, 1), scale) -- цвет пыли — свой у слоя Dust
	end)
end

local function present(payload: Payload)
	if type(payload) ~= "table" or type(payload.itemId) ~= "string" then
		return
	end
	local species = Items[payload.itemId]
	if not species then
		return
	end
	-- D100: редкость — особи (сервер), без неё — вида
	local def = table.clone(species)
	if type(payload.rarity) == "string" and table.find(Rarities.Order, payload.rarity) then
		def.rarity = payload.rarity
	end
	local isOwnerEvent = false
	local plot = findPlot(payload.plot)
	if plot then
		isOwnerEvent = plot:GetAttribute("OwnerUserId") == player.UserId
	end
	if isOwnerEvent then
		SoundBus.PlayOnce(GameConfig.Sounds.Place)
	end
	local earned = isOwnerEvent and player:GetAttribute("GuideStep") == GuideRules.Events.Earned
	if plot and PenRules.Drops(def.rarity) and not RoofSlots.Is(payload.slot) and not earned then
		task.spawn(drop, plot, payload.slot)
	end
	local duration = GameConfig.Presentation.Duration[def.rarity] or 0
	if duration <= 0 or not plot then
		return
	end
	local showcases = plot:FindFirstChild("Showcases")
	local showcase = showcases and showcases:FindFirstChild("Showcase_" .. payload.slot)
	local exhibit = findExhibit(plot, payload.slot)
	local onRoof = RoofSlots.Is(payload.slot) -- на крыше тумбы нет: без прожектора и оборота, только имя и баннер (D112)
	if not exhibit or (not onRoof and not (showcase and showcase:IsA("BasePart"))) then
		return
	end

	local cleanup: { () -> () } = {}
	if not onRoof then
		table.insert(cleanup, addSpotlight(showcase :: BasePart, def.rarity))
	end
	local title = addTitle(exhibit, def)
	table.insert(cleanup, function()
		title:Destroy()
	end)
	if isOwnerEvent then
		-- шаг 4 обучения: монстра показывает камера (World/MonsterShow) — без баннера поверх и без подъёма из кадра
		if not earned then
			local banner = addBanner(def)
			table.insert(cleanup, function()
				banner:Destroy()
			end)
			if not onRoof then
				table.insert(cleanup, liftAndSpin(exhibit, duration))
			end
		end
		SoundBus.PlayOnce(GameConfig.Sounds.Presentation[def.rarity] or "")
	end
	task.delay(duration, function()
		for _, step in cleanup do
			step()
		end
	end)
end

function PresentationController.Init()
	gui = UIKit.ScreenGui("Presentation", 8)
	Remotes.Get(Remotes.Names.ExhibitPlaced).OnClientEvent:Connect(present)
end

return PresentationController
