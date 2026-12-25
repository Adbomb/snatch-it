-- Карточка Судной ночи (D119 п. 3, шаг 5 обучения): три плитки с картинками появляются по очереди — когда ночь, что
-- купить, кто ворует; сверху точки шагов, снизу одна кнопка — «Got it!». Мир не прячет, игрока не держит; закрывает её
-- TutorialController. Дверь — модель из ReplicatedStorage.RaidProps, остальные картинки — значки UITokens.HudIcons.
-- Зависит от Loc, Shared/GuideRules, Shared/GameTime, Shared/HudMath, Shared/StudUI, Config/GameConfig, Config/UITokens,
-- UI/HudIcons, UI/HudLayout, UI/GuidePanel.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local HudMath = require(Shared:WaitForChild("HudMath"))
local Loc = require(Shared:WaitForChild("Loc"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local GuidePanel = require(script.Parent:WaitForChild("GuidePanel"))
local HudIcons = require(script.Parent:WaitForChild("HudIcons"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))

local T = UITokens.RaidCard
local RaidCard = {}

export type Card = { show: (on: boolean) -> (), close: () -> () }

local current: Card? = nil
local place: (() -> ())? = nil -- раскладка нынешней карточки

-- Картинка двери: модель во ViewportFrame, лицом к зрителю.
local function doorView(parent: Instance): boolean
	local props = ReplicatedStorage:FindFirstChild("RaidProps")
	local source = props and props:FindFirstChild("Door")
	if not source or not source:IsA("Model") then
		return false
	end
	local view = Instance.new("ViewportFrame")
	view.Name = "Porte"
	view.BackgroundTransparency = 1
	view.Size = UDim2.fromScale(1, 1)
	view.Ambient = Color3.fromRGB(215, 215, 225) -- дверь тёмная: на плитке нужны штурвал и полосы
	view.LightColor = Color3.new(1, 1, 1)
	view.LightDirection = Vector3.new(-0.6, -1, 0.8)
	view.ZIndex = 8
	local model = source:Clone()
	model.Parent = view
	local cf, box = model:GetBoundingBox()
	local camera = Instance.new("Camera")
	camera.FieldOfView = 30
	local distance = math.max(box.X, box.Y) / 2 / math.tan(math.rad(camera.FieldOfView / 2)) * 1.12
	camera.CFrame = CFrame.lookAt(cf.Position + Vector3.new(-0.35, 0.12, -1).Unit * distance, cf.Position)
	camera.Parent = view
	view.CurrentCamera = camera
	view.Parent = parent
	return true
end

local function tile(parent: Instance, index: number, look: any, text: Loc.Text): Frame
	local holder = Instance.new("Frame")
	holder.Name = "Tuile" .. index
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Size = UDim2.fromOffset(T.Tile.X, T.Tile.Y)
	holder.Position =
		UDim2.fromOffset(T.Pad + T.Tile.X / 2 + (index - 1) * (T.Tile.X + T.Gap), T.Pad + T.Head + T.Gap + T.Tile.Y / 2)
	holder.ZIndex = 5
	holder.Parent = parent
	local scale = Instance.new("UIScale")
	scale.Name = "ButtonScale"
	scale.Parent = holder
	local panel = UI.StudPanel(holder, {
		Name = "Fond",
		Size = UDim2.fromScale(1, 1),
		Gradient = UITokens.ToColorSequence(look.Gradient),
		Corner = 10,
		ZIndex = 5,
	})
	local picture = Instance.new("Frame")
	picture.Name = "Image"
	picture.BackgroundTransparency = 1
	picture.AnchorPoint = Vector2.new(0.5, 0)
	picture.Size = UDim2.fromOffset(T.Picture, T.Picture)
	picture.Position = UDim2.new(0.5, 0, 0, T.PictureTop)
	picture.ZIndex = 7
	picture.Parent = panel
	if not (look.Door and doorView(picture)) then
		local image = HudIcons.Get(look.Icon)
		UI.Glyph(picture, image, { Size = UDim2.fromScale(1, 1), ZIndex = 8, Color = look.Color, Thickness = 3 })
	end
	local label = UI.Text(panel, "", {
		Name = "Texte",
		AnchorPoint = Vector2.new(0.5, 0),
		Size = UDim2.new(1, -12, 0, T.Tile.Y - T.TextTop - 6),
		Position = UDim2.new(0.5, 0, 0, T.TextTop),
		Max = T.Text,
		Min = UITokens.Tutorial.MinText,
		Thickness = 2.2,
		ZIndex = 9,
	})
	label.TextWrapped = true
	Loc.Set(label, text)
	return holder
end

-- Показать карточку: at и total — точки шагов; onClose — «Got it!». Прежняя карточка убирается.
function RaidCard.Show(at: number, total: number, onClose: () -> ()): Card
	RaidCard.Close()
	local layer = GuidePanel.Layer()
	local size =
		Vector2.new(3 * T.Tile.X + 2 * T.Gap + 2 * T.Pad, 2 * T.Pad + T.Head + T.Gap + T.Tile.Y + T.Gap + T.Button.Y)
	local frame = Instance.new("Frame")
	frame.Name = "Carte"
	frame.BackgroundTransparency = 1
	frame.AnchorPoint = Vector2.new(0.5, 0)
	frame.Size = UDim2.fromOffset(size.X, size.Y)
	frame.Parent = layer
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = frame
	local box = UI.InsetBox(frame, { Size = UDim2.fromScale(1, 1), Transparency = UITokens.Tutorial.Transparency })
	box.Active = true -- нажатие по карточке не уходит в мир
	local dots = Instance.new("Frame")
	dots.Name = "Points"
	dots.BackgroundTransparency = 1
	dots.Size = UDim2.new(1, 0, 0, T.Head)
	dots.Position = UDim2.fromOffset(0, T.Pad)
	dots.ZIndex = 6
	dots.Parent = box
	GuidePanel.Dots(dots, at, total, T.Dot)
	local close = UI.Button(box, {
		Name = "Fermer",
		Theme = "green",
		Size = T.Button,
		Position = UDim2.new(0.5, 0, 1, -(T.Button.Y / 2 + T.Pad)),
		Text = GuideRules.Card.Close,
		TextSize = T.ButtonText,
		ZIndex = 7,
	})
	Motion.BindButton(close, 1.04, nil, onClose)

	local function raidIn(): Loc.Text
		return if GameTime.Nobody()
			then GuideRules.NoRaid
			else Loc.Msg("Guide.RaidIn", GameTime.MinutesToDoom(GameTime.Now()))
	end
	local texts: { Loc.Text } = {
		raidIn(),
		GuideRules.Card.Door,
		GuideRules.Card.Thieves,
	}
	local tiles = {}
	for i, text in texts do
		tiles[i] = tile(box, i, T.Tiles[i], text)
		tiles[i].Visible = false
	end

	-- ночь стала тихой (D126 п. 12): минуты — уже до следующей; появился или ушёл тот, кого можно грабить (D137)
	local links = {}
	for _, name in { "RaidQuiet", "RaidNobody" } do
		local link = ReplicatedStorage:GetAttributeChangedSignal(name):Connect(function()
			Loc.Set(tiles[1]:FindFirstChild("Texte", true) :: TextLabel, raidIn())
		end)
		table.insert(links, link)
	end

	local function fit()
		if not frame.Visible then
			return
		end
		local view, touch = HudLayout.Screen()
		local width = HudLayout.LayerWidth(layer)
		local k = HudMath.Card(view, touch, width, size)
		scale.Scale = k
		frame.Position = UDim2.fromOffset(math.floor(width / 2), UITokens.Tutorial.Top)
		HudLayout.SetTopCenter(UITokens.Tutorial.Top + size.Y * k)
	end
	place = fit
	fit()

	local card: Card
	card = {
		-- спрятать на время (пушка, экран поимки) или вернуть: спрятанная места сверху не занимает
		show = function(on: boolean)
			if current == card and frame.Visible ~= on then
				frame.Visible = on
				if on then
					fit()
				else
					HudLayout.SetTopCenter(0)
				end
			end
		end,
		close = function()
			if current == card then
				current = nil
				place = nil
				HudLayout.SetTopCenter(0)
			end
			for _, link in links do
				link:Disconnect()
			end
			frame:Destroy()
		end,
	}
	current = card
	for i, holder in tiles do
		task.delay((i - 1) * GameConfig.Guide.CardStep, function()
			if current ~= card then
				return
			end
			holder.Visible = true
			local pop = holder:FindFirstChild("ButtonScale") :: UIScale
			pop.Scale = 0.6
			TweenService:Create(pop, Motion.RELEASE, { Scale = 1 }):Play()
		end)
	end
	return card
end

function RaidCard.Close()
	if current then
		current.close()
	end
end

HudLayout.Track(function()
	if place then
		place()
	end
end)

return RaidCard
