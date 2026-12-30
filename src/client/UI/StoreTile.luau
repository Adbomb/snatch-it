-- Плитка «×4 Strength» справа на экране игры (D143, макет дизайнера): следующая ступень силы и её цена, нажатие
-- открывает магазин на Special Offer. Только компьютер. Нет её: на телефоне и планшете, до конца обучения, когда куплена
-- самая большая ступень, пока магазин выключен, в пушке, полёте, поимке, бою с боссом и в Raid night.
-- Слой не выключает (слоями распоряжаются показ броска и сцена боя), прячется сама плитка.
-- Зависит от Config/UITokens, Shared/GuideRules, Loc, StoreRules, UI/HudLayout, UI/StoreKit, Shared/StudUI.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local Loc = require(Shared:WaitForChild("Loc"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))
local StoreKit = require(script.Parent:WaitForChild("StoreKit"))

local S = UITokens.Store
local H = S.Hud
local ZONE = S.Desk.Zone
local ICONS: { [string]: string } = { Strength2 = "d2", Strength4 = "d4", Strength8 = "d8", Strength16 = "d16" }
local HIDDEN_BY = { "InCannon", "InFlight", "Catching", "GuideStep" }

local player = Players.LocalPlayer
local gui: ScreenGui? = nil
local root: Frame? = nil
local shown = "" -- что нарисовано
local passes: StoreRules.Passes = {}
local checked = false -- сервер уже спросил Roblox про все пропуска: раньше плитка предложила бы купленное
local priceOf: (string) -> number? = function(_)
	return nil
end
local open: () -> () = function() end

local StoreTile = {}

StoreTile.LAYER = "StoreTile" -- окно магазина этот слой не прячет: на макете плитка видна рядом с ним

local function wanted(): string?
	local _, touch = HudLayout.Screen()
	if touch or not checked or not StoreRules.On() or player:GetAttribute("GuideStep") ~= GuideRules.Done then
		return nil
	end
	if ReplicatedStorage:GetAttribute("Phase") == "DoomNight" then
		return nil
	end
	if player:GetAttribute("InCannon") or player:GetAttribute("InFlight") or player:GetAttribute("Catching") ~= nil then
		return nil
	end
	local key = StoreRules.NextStrength(passes)
	return if key and StoreRules.Visible(key) then key else nil
end

local function draw(key: string, price: number?, view: Vector2)
	local layer = gui :: ScreenGui
	if root then
		root:Destroy()
	end
	local k = math.max(math.min(view.X / ZONE.X, view.Y / ZONE.Y), S.MinScale)
	StoreKit.SetScale(k)
	local holder = StoreKit.Box(layer, "Tile", 0, 0, H.Size.X, H.Size.Y)
	holder.AnchorPoint = Vector2.new(1, 0)
	holder.Position = UDim2.new(1, -H.Right * k, H.Top / ZONE.Y, 0)
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Scale = k
	scale.Parent = holder
	root = holder
	local hit = Instance.new("TextButton")
	hit.Name = "Open"
	hit.Text = ""
	hit.AutoButtonColor = false
	hit.BackgroundTransparency = 1
	hit.AnchorPoint = Vector2.one / 2
	hit.Position = UDim2.fromScale(0.5, 0.5)
	hit.Size = UDim2.fromScale(1, 1)
	hit.Parent = holder
	Motion.BindButton(hit, S.Button.Hover, nil, function()
		open()
	end)
	local face, size = StoreKit.Plate(hit, 0, 0, H.Size.X, H.Size.Y, {
		Name = "Face",
		Radius = H.Radius,
		Colors = S.Colors.Orange,
		White = H.White,
		Glow = H.Glow,
	})
	local lip = StoreKit.Box(face, "Lip", 0, size.Y - H.Lip, size.X, H.Lip)
	lip.BackgroundTransparency = S.Nav.Lip.Transparency
	lip.BackgroundColor3 = S.Ink
	UI.Corner(lip, H.Radius - S.Border)
	StoreKit.Icon(face, ICONS[key], size.X / 2, H.IconY, H.Icon)
	StoreKit.Label(
		face,
		Loc.Msg("Store.TimesStrength", StoreRules.Config.Products[key].strength),
		0,
		size.Y - H.TextBottom - 17,
		size.X,
		17,
		{ Text = H.Text }
	)
	local P = H.Price
	local text = if price then StoreKit.ROBUX .. " " .. price else nil
	local w = if text then 34 + 9 * #tostring(price) else 74
	local tag = StoreKit.Box(hit, "Price", H.Size.X + P.X - w, P.Y, w, P.Height, 5)
	tag.Rotation = P.Rotation
	local plate, inner = StoreKit.Plate(tag, 0, 0, w, P.Height, {
		Radius = P.Radius,
		Colors = { H.PriceTop, H.PriceBottom },
		Rotation = 90,
	})
	local label = StoreKit.Label(plate, "See price", 0, 0, inner.X, inner.Y, { Text = P.Text, Stroke = 1.5 })
	if text then
		Loc.Raw(label, text)
	end
end

function StoreTile.Refresh()
	if not gui then
		return
	end
	local key = wanted()
	if not key then
		if root then
			root:Destroy()
			root = nil
		end
		shown = ""
		return
	end
	local view = HudLayout.Screen()
	local price = priceOf(key)
	local now = table.concat({ key, tostring(price), tostring(view) }, "|")
	if now ~= shown then
		shown = now
		draw(key, price, view)
	end
end

-- Только Studio, проверки без мыши (StoreController, DevStoreUi = «tile»): нажать плитку, если она на экране.
function StoreTile.Press()
	if root then
		open()
	end
end

-- Купленные пропуска (StoreChanged).
function StoreTile.SetPasses(value: StoreRules.Passes, known: boolean)
	passes, checked = value, known
	StoreTile.Refresh()
end

function StoreTile.Init(price: (string) -> number?, onOpen: () -> ())
	priceOf, open = price, onOpen
	gui = UI.ScreenGui(StoreTile.LAYER, H.Layer, { Menu = false });
	(gui :: ScreenGui).Parent = player:WaitForChild("PlayerGui")
	for _, name in HIDDEN_BY do
		player:GetAttributeChangedSignal(name):Connect(StoreTile.Refresh)
	end
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(StoreTile.Refresh)
	HudLayout.Track(StoreTile.Refresh)
end

return StoreTile
