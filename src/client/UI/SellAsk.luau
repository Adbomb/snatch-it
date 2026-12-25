-- Продажа с вопросом («Смысл игры», ч. 4) — одна на все места: «Sell» у ноши, лавка SELL, карточка инвентаря и «Sell worse
-- ones». Обычный и Редкий продаются сразу; Эпический, Легендарный (GameConfig.Sell.Confirm), нужный музею (need, D125) и
-- продажа многих — после окна с именем и ценой. «Sell» в окне первые Sell.AskDelay с бледная и не отвечает: второй щелчок
-- по кнопке, открывшей окно, не продаёт. Окно закрывается само, когда продавать уже нечего (valid) или его слой спрятало
-- другое меню. Цену и право считает сервер, здесь только вопрос.
--   SellAsk.Run(question) — спросить, если надо, и вызвать onYes; прежний вопрос закрывается.
-- Зависит от Loc, Shared/NumberFormat, StudUI, Config/GameConfig, Config/UITokens (SellAsk), UI/HudLayout.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local Loc = require(Shared:WaitForChild("Loc"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local HudLayout = require(script.Parent:WaitForChild("HudLayout"))

local T = UITokens.SellAsk
local SellAsk = {}

export type Question = {
	title: Loc.Text, -- имя монстра или сколько их
	rarity: string?, -- редкость особи: цвет имени и нужен ли вопрос; nil — продаются многие, спросить всегда
	need: string?, -- чем он нужен музею (Inventory.Needed): вопрос с пояснением NEED
	note: Loc.Text?, -- пояснение под именем, если need пуст
	price: number,
	valid: () -> boolean, -- ещё есть что продавать
	onYes: () -> (),
}

local NEED = { Empty = "You have an empty spot", Better = "Earns more than your worst exhibit" }

local gui: ScreenGui? = nil
local place: (() -> ())? = nil -- раскладка открытого окна
local press: (() -> ())? = nil -- «Sell» открытого окна: кнопка и DevSellAsk

local function close()
	if gui then
		gui:Destroy()
	end
	gui, place, press = nil, nil, nil
end

local function text(parent: Instance, name: string, look: any, props: { [string]: any }): TextLabel
	props.Name = name
	props.Size = UDim2.new(1, -2 * T.Pad, 0, look.Height)
	props.Position = UDim2.new(0.5, 0, 0, look.Y)
	props.AnchorPoint = Vector2.new(0.5, 0)
	props.TextSize = look.Text -- растёт вместе с окном (WindowScale)
	props.Color = look.Color
	props.ZIndex = 4
	local label = UI.Text(parent, "", props)
	label.TextWrapped = true
	return label
end

local function show(q: Question)
	close()
	local screen = UI.ScreenGui("SellAsk", T.Order, { Menu = false })
	gui = screen
	local shade = Instance.new("TextButton") -- нажатие мимо окна не уходит в инвентарь под ним и в мир
	shade.Name = "Voile"
	shade.AutoButtonColor = false
	shade.Text = ""
	shade.BackgroundColor3 = Color3.new(0, 0, 0)
	shade.BackgroundTransparency = T.Shade
	shade.BorderSizePixel = 0
	shade.Size = UDim2.fromScale(1, 1)
	shade.ZIndex = 0
	shade.Parent = screen
	local win = UI.Window(screen, {
		Size = T.Window,
		Title = "Sell?",
		Header = T.Header,
		Position = UDim2.new(0.5, 0, 0.5, GuiService:GetGuiInset().Y / 2), -- ниже кнопок Roblox
		Visible = true,
	})
	win.Fenetre.Active = true
	local colors = q.rarity and UITokens.Rarity[q.rarity]
	Loc.Set(
		text(win.Corps, "Nom", T.Name, { Gradient = if colors then UITokens.ToColorSequence(colors) else nil }),
		q.title
	)
	local note = if q.need then NEED[q.need] else q.note
	if note then
		Loc.Set(text(win.Corps, "Note", T.Note, { Font = "Bold", Thickness = 1.5 }), note)
	end
	Loc.Raw(
		text(win.Corps, "Prix", T.Price, { Font = "Gotham", Gradient = UI.TextGradients.Money }),
		"+$" .. NumberFormat.Short(q.price)
	)
	local function button(name: string, theme: string, label: string, side: number): GuiButton
		return UI.Button(win.Corps, {
			Name = name,
			Theme = theme,
			Size = T.Button,
			Position = UDim2.new(0.5, side * (T.Button.X + T.Pad) / 2, 1, -(T.Button.Y / 2 + T.Pad)),
			Text = label,
			TextSize = T.ButtonText,
			ZIndex = 4,
		})
	end
	Motion.BindButton(button("Garder", "gray", "Keep", -1), 1.04, nil, close)
	local sell, ready = button("Vendre", T.Theme, "Sell", 1), false
	UI.SetDisabled(sell, true)
	task.delay(GameConfig.Sell.AskDelay, function()
		if gui == screen then
			ready = true
			UI.SetDisabled(sell, false)
		end
	end)
	local function yes()
		if not ready then
			return
		end
		close()
		if q.valid() then
			q.onYes()
		end
	end
	Motion.BindButton(sell, 1.04, nil, yes)
	press = yes
	Motion.BindButton(win.Fermer, 1.06, nil, close)
	screen.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	place = function()
		win.WindowScale.Scale = HudLayout.Scale()
	end
	win.WindowScale.Scale = HudLayout.Scale() * T.Pop
	TweenService:Create(win.WindowScale, Motion.RELEASE, { Scale = HudLayout.Scale() }):Play()
	task.spawn(function()
		while gui == screen do
			if not screen.Enabled or not q.valid() then
				close()
				return
			end
			task.wait(T.Refresh)
		end
	end)
end

function SellAsk.Run(q: Question)
	if q.rarity and not q.need and not GameConfig.Sell.Confirm[q.rarity] then
		close()
		q.onYes()
	else
		show(q)
	end
end

if RunService:IsStudio() then -- проверка без мыши: атрибут игрока DevSellAsk = "Sell" или "Keep" — кнопки открытого окна
	Players.LocalPlayer:GetAttributeChangedSignal("DevSellAsk"):Connect(function()
		local what = Players.LocalPlayer:GetAttribute("DevSellAsk")
		Players.LocalPlayer:SetAttribute("DevSellAsk", nil)
		if what == "Sell" and press then
			press()
		elseif what == "Keep" then
			close()
		end
	end)
end

HudLayout.Track(function()
	if place then
		place()
	end
end)

return SellAsk
