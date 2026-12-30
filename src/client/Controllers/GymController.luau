-- Качалка на клиенте (D34, D35): табличка «Улучшение» во дворе каждого музея — SurfaceGui в PlayerGui на обеих сторонах табло
-- участка, текст каждому свой: владельцу — «+1/s > +6/s» (сила за секунду: гантель сейчас и следующая, без прибавки
-- музея), «Museum bonus +N %» (прибавка экспонатов к силе, атрибут игрока MuseumBonus от GymService; 0 — строки нет)
-- и кнопка с ценой, гостю — «Гантель игрока <имя>: уровень N»;
-- у свободного участка таблички нет (D104: доску прячет PlotService, надпись — здесь). При качании над головой
-- всплывает «+N». Слева внизу — статистика (вид — по референсу владельца 2026-11-17): цветная 2D-наклейка и число
-- жирным курсивом с чёрной обводкой, без рамок — сила (белая) и монеты (зелёные); иконки — UI/HudIcons; доход в
-- секунду — в списке игроков Roblox (IncomeService). Только показывает и
-- просит: улучшение проверяет сервер. Зависит от Remotes, GameConfig, NumberFormat, UITokens, UI/UIKit, Shared/StudUI,
-- UI/HudIcons, UI/HudLayout, Util/SoundBus. Новый уровень гантели — звон Sounds.Training.LevelUp; звук подхода («+N»)
-- играет TrainingController.

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Loc = require(Shared:WaitForChild("Loc"))
local GameConfig = require(Shared:WaitForChild("Config"):WaitForChild("GameConfig"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UIKit = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("UIKit"))
local HudLayout = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudLayout"))
local HudIcons = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudIcons"))
local StoreController = require(script.Parent:WaitForChild("StoreController"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local StudUI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local SoundBus = require(script.Parent.Parent:WaitForChild("Util"):WaitForChild("SoundBus"))

local player = Players.LocalPlayer
local Dumbbell = GameConfig.Progression.Dumbbell
local MAX_LEVEL = Dumbbell.MaxLevel
local SIGN = UITokens.GymSign
local BICEPS = "💪" -- всплывающая прибавка силы над головой
local GAIN = UITokens.GymGain

type Sign = {
	plot: Model,
	gui: SurfaceGui,
	title: TextLabel,
	line: TextLabel,
	bonus: TextLabel,
	buy: UIKit.ButtonHandle,
}

local signs: { Sign } = {}

local levelUp: Sound -- звон нового уровня: один, загружен заранее (новый Sound при первом Play опаздывает)

local GymController = {}

-- Сколько силы даёт гантель уровня level за секунду.
local function perSecond(level: number): string
	return NumberFormat.Short(Dumbbell.Power[level] / GameConfig.Gym.TickSeconds)
end

local function refresh(sign: Sign)
	local plot = sign.plot
	local owner = plot:GetAttribute("OwnerUserId")
	local level = plot:GetAttribute("DumbbellLevel") or 0
	local mine = owner == player.UserId
	local bonus = player:GetAttribute("MuseumBonus") or 0
	sign.buy.Instance.Visible = false
	sign.bonus.Visible = mine and bonus > 0
	if sign.bonus.Visible then
		Loc.Set(sign.bonus, Loc.Msg("Gym.MuseumBonus", bonus))
	end
	sign.line.TextColor3 = UITokens.Colors.TextOnColor
	if sign.gui:GetAttribute("HiddenByThrow") ~= true then -- показ броска спрятал: вернётся — обновимся
		-- D104: у свободного участка таблички нет; у Робо-музея — тоже (D136)
		sign.gui.Enabled = owner ~= nil and owner ~= 0 and plot:GetAttribute("Neighbor") ~= true
	end
	if not owner or owner == 0 or level == 0 then
		Loc.Set(sign.title, "")
		Loc.Set(sign.line, "")
	elseif not mine then
		Loc.Set(sign.title, Loc.Msg("Gym.DumbbellOf", tostring(plot:GetAttribute("OwnerName") or "")))
		Loc.Set(sign.line, Loc.Msg("Gym.LevelName", level, Loc.Name(Dumbbell.Names[level] or "")))
	elseif level >= MAX_LEVEL then
		Loc.Set(sign.title, "Upgrade")
		Loc.Set(sign.line, "MAX")
		sign.line.TextColor3 = SIGN.Level
	else
		local price = Dumbbell.Prices[level]
		Loc.Set(sign.title, "Upgrade")
		Loc.Set(sign.line, Loc.Msg("Gym.PowerUp", perSecond(level), perSecond(level + 1)))
		sign.line.TextColor3 = SIGN.Level
		sign.buy:SetText("$" .. NumberFormat.Short(price))
		sign.buy:SetKind(if (player:GetAttribute("Coins") or 0) >= price then "Go" else "Disabled")
		sign.buy.Instance.Visible = true
	end
end

-- Кнопка с ценой на своей табличке.
local function upgrade()
	Remotes.Get(Remotes.Names.GymUpgrade):FireServer()
end

-- Одна сторона табло: SurfaceGui на грани face (Front — к полю качалки, Back — к музею), текст и кнопки те же.
local function buildFace(plot: Model, board: BasePart, face: Enum.NormalId, suffix: string)
	local gui = Instance.new("SurfaceGui")
	gui.Name = "UpgradeSign_" .. plot.Name .. suffix
	gui.Adornee = board
	gui.Face = face
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = SIGN.PixelsPerStud
	gui.MaxDistance = SIGN.MaxDistance
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.Parent = player:WaitForChild("PlayerGui")

	local rows = SIGN.Rows
	local function text(row: { number }, textSize: number, color: Color3?): TextLabel
		return UIKit.Text({
			text = "",
			textSize = textSize,
			color = color,
			size = UDim2.fromScale(SIGN.Width, row[2]),
			position = UDim2.fromScale((1 - SIGN.Width) / 2, row[1]),
			parent = gui,
		})
	end
	local sign: Sign = {
		plot = plot,
		gui = gui,
		title = text(rows.Title, SIGN.TitleSize),
		line = text(rows.Line, SIGN.LineSize),
		bonus = text(rows.Bonus, SIGN.BonusSize, SIGN.Bonus),
		buy = UIKit.Button({
			kind = "Go",
			text = "",
			textSize = SIGN.ButtonSize,
			size = UDim2.fromScale(SIGN.ButtonWidth, rows.Button[2]),
			position = UDim2.fromScale((1 - SIGN.ButtonWidth) / 2, rows.Button[1]),
			parent = gui,
		}),
	}
	sign.buy:OnClick(upgrade)
	table.insert(signs, sign)
	for _, attribute in { "OwnerUserId", "OwnerName", "DumbbellLevel" } do
		plot:GetAttributeChangedSignal(attribute):Connect(function()
			refresh(sign)
		end)
	end
	gui:GetAttributeChangedSignal("HiddenByThrow")
		:Connect(function() -- хозяин мог выйти, пока шёл показ
			refresh(sign)
		end)
	refresh(sign)
end

-- Повышение уровня своей гантели — звон (одно наблюдение на участок, не на сторону табло). 0 — гантели не было: при входе
-- игрока сервер ставит уровень из профиля (0 → N), это не повышение.
local function watchLevel(plot: Model)
	local last = plot:GetAttribute("DumbbellLevel") or 0
	plot:GetAttributeChangedSignal("DumbbellLevel"):Connect(function()
		local level = plot:GetAttribute("DumbbellLevel") or 0
		if last > 0 and level > last and plot:GetAttribute("OwnerUserId") == player.UserId then
			levelUp.TimePosition = 0
			levelUp:Play()
		end
		last = level
	end)
end

-- Табло двустороннее (этап C.2, решение владельца 2026-11-16): с обратной стороны (от входа в музей) раньше была
-- пустая тёмная грань.
local function buildSign(plot: Model)
	local board = plot:WaitForChild("UpgradeBoard", 30)
	if not board or not board:IsA("BasePart") then
		return
	end
	watchLevel(plot)
	buildFace(plot, board, Enum.NormalId.Front, "")
	buildFace(plot, board, Enum.NormalId.Back, "_Back")
end

local function refreshAll()
	for _, sign in signs do
		refresh(sign)
	end
end

-- «+N 💪» над головой: всплывает и тает.
local function showGain(amount: number)
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then
		return
	end
	local billboard = Instance.new("BillboardGui")
	billboard.Size = GAIN.Size
	billboard.AlwaysOnTop = true
	local dx = (math.random() * 2 - 1) * GAIN.Spread
	billboard.StudsOffset = Vector3.new(dx, GAIN.Start, 0)
	billboard.Adornee = head
	local label = UIKit.Text({
		text = ("+%s %s"):format(NumberFormat.Short(amount), BICEPS),
		textSize = GAIN.TextSize,
		color = GAIN.Color,
		parent = billboard,
	})
	billboard.Parent = player:WaitForChild("PlayerGui")
	local info = TweenInfo.new(GAIN.Time, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	TweenService:Create(billboard, info, { StudsOffset = Vector3.new(dx, GAIN.Start + GAIN.Rise, 0) }):Play()
	local fade = TweenService:Create(label, info, { TextTransparency = 1 })
	fade:Play()
	fade.Completed:Connect(function()
		billboard:Destroy()
	end)
end

-- Статистика HUD v3 слева внизу (ТЗ владельца 2026-11-17): сила и монеты — иконка (наклон Stud-UI) и число с
-- объёмной тенью, без рамок и подписей. Доход в секунду — в стандартном списке игроков Roblox (leaderstats).
-- Касания не перехватывает (под ним на телефоне — джойстик), кроме «+» у монет.

-- «+» рядом с монетами (D143): открывает магазин на разделе Coins. Видимый кружок меньше зоны касания (не меньше
-- UITokens.Store.Plus.Touch px экрана). Нет его, пока магазин закрыт (обучение) и пока в разделе нечего продать.
-- Возвращает, как поставить кнопку: x — правый край числа монет, scale — масштаб столбика.
local function buildPlus(row: Frame): (x: number, scale: number) -> ()
	local P = UITokens.Store.Plus
	local button = Instance.new("TextButton")
	button.Name = "Plus"
	button.Text = ""
	button.AutoButtonColor = false
	button.BackgroundTransparency = 1
	-- зона касания тянется от кружка влево, на число монет: правее кружка столбик не шире — там место ноши
	button.AnchorPoint = Vector2.new(1, 0.5)
	button.Parent = row
	local face = Instance.new("Frame")
	face.Name = "Face"
	face.AnchorPoint = Vector2.new(1, 0.5)
	face.Position = UDim2.fromScale(1, 0.5)
	face.Size = UDim2.fromOffset(P.Size, P.Size)
	face.BackgroundColor3 = Color3.new(1, 1, 1)
	face.Parent = button
	local green = UITokens.Store.Button.Robux
	StudUI.Gradient(face, ColorSequence.new(green[1], green[3]))
	StudUI.Corner(face, P.Size / 4)
	StudUI.Stroke(face, UITokens.Store.Ink, UITokens.Store.Border)
	local sign = StudUI.Text(face, "", { TextSize = P.Text, Stroke = UITokens.Store.Ink, Thickness = 2 })
	Loc.Raw(sign, "+")
	local function press()
		StoreController.Open("coins")
	end
	Motion.BindButton(button, UITokens.Store.Button.Hover, nil, press)
	-- только Studio, проверки без мыши: атрибут игрока DevPlus — нажать «+», если он на экране
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("DevPlus"):Connect(function()
			if player:GetAttribute("DevPlus") and button.Visible then
				press()
			end
			player:SetAttribute("DevPlus", nil)
		end)
	end
	local function refresh()
		local sold = false
		for _, key in { "Handful", "Bag", "Chest", "Boost" } do
			sold = sold or StoreRules.Visible(key)
		end
		button.Visible = sold and player:GetAttribute("GuideStep") == GuideRules.Done
	end
	player:GetAttributeChangedSignal("GuideStep"):Connect(refresh)
	refresh()
	return function(x: number, scale: number)
		local touch = math.max(P.Size, P.Touch / math.max(scale, 0.01))
		button.Size = UDim2.fromOffset(touch, touch)
		button.Position = UDim2.new(0, x + P.Gap + P.Size, 0.5, 0)
	end
end

local function buildHud()
	local cfg = UITokens.StatsHud
	local gui = StudUI.ScreenGui("GymHud", 3, { Menu = false })
	gui.Parent = player:WaitForChild("PlayerGui")
	local column = Instance.new("Frame")
	column.Name = "Stats"
	column.BackgroundTransparency = 1
	column.AnchorPoint = Vector2.new(0, 1)
	column.Position = UDim2.new(0, cfg.Margin.X, 1, -cfg.Margin.Y)
	column.Size = UDim2.fromOffset(0, 0)
	column.AutomaticSize = Enum.AutomaticSize.XY
	column.Parent = gui
	local list = Instance.new("UIListLayout")
	list.Padding = UDim.new(0, cfg.Gap)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.HorizontalAlignment = Enum.HorizontalAlignment.Left
	list.Parent = column
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = column
	HudLayout.Track(function()
		scale.Scale = HudLayout.InfoScale()
	end)
	-- правый край столбика — граница свободной полосы у нижнего края (строка «Несёте: …» встаёт правее)
	local function reportEdge()
		HudLayout.SetBottom("Left", cfg.Margin.X + column.AbsoluteSize.X)
	end
	column:GetPropertyChangedSignal("AbsoluteSize"):Connect(reportEdge)
	reportEdge()
	local widest = math.max(cfg.Rows.Strength.icon, cfg.Rows.Coins.icon)
	-- строка: иконка в общей по ширине ячейке (числа стоят в одну линию) и число
	local function row(key: string, order: number): (TextLabel, TextLabel)
		local spec = cfg.Rows[key]
		local frame = Instance.new("Frame")
		frame.Name = key
		frame.BackgroundTransparency = 1
		frame.Size = UDim2.fromOffset(0, spec.icon)
		frame.AutomaticSize = Enum.AutomaticSize.X
		frame.LayoutOrder = order
		frame.Parent = column
		StudUI.Image(frame, (HudIcons.Get(key)), {
			Size = UDim2.fromOffset(spec.icon, spec.icon),
			Position = UDim2.fromOffset(widest / 2, spec.icon / 2),
		})
		local text, shadow = StudUI.ShadowText(frame, "", {
			Name = "Valeur",
			ShadowName = "ValeurOmbre",
			Font = StudUI.Fonts.Italic,
			Size = UDim2.fromOffset(0, spec.text + 4),
			Position = UDim2.new(0, widest + cfg.TextGap, 0.5, 0),
			AnchorPoint = Vector2.new(0, 0.5),
			AlignX = Enum.TextXAlignment.Left,
			TextSize = spec.text,
			AutoX = true,
			Color = spec.color,
			Stroke = StudUI.Flat.Stroke,
			Thickness = 3,
		})
		return text, shadow
	end
	local strength, strengthShadow = row("Strength", 1)
	local coins, coinsShadow = row("Coins", 2)
	local placePlus = buildPlus(coins.Parent :: Frame)
	local function movePlus()
		local k = math.max(scale.Scale, 0.01)
		placePlus(widest + cfg.TextGap + coins.AbsoluteSize.X / k, k)
	end
	coins:GetPropertyChangedSignal("AbsoluteSize"):Connect(movePlus)
	scale:GetPropertyChangedSignal("Scale"):Connect(movePlus)
	movePlus()
	local function set(label: TextLabel, shadow: TextLabel, text: string)
		label.Text = text
		shadow.Text = text
	end
	local function update()
		set(coins, coinsShadow, "$" .. NumberFormat.Short(player:GetAttribute("Coins") or 0))
		set(strength, strengthShadow, NumberFormat.Short(player:GetAttribute("Strength") or 0))
	end
	player:GetAttributeChangedSignal("Strength"):Connect(update)
	player:GetAttributeChangedSignal("Coins"):Connect(update)
	update()
end

function GymController.Init()
	-- только Studio, проверки без мыши: атрибут игрока DevGymBuy — нажать кнопку с ценой; как игрок — рядом со своей табличкой
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("DevGymBuy"):Connect(function()
			if player:GetAttribute("DevGymBuy") == nil then
				return
			end
			player:SetAttribute("DevGymBuy", nil)
			for _, sign in signs do
				local board = sign.gui.Adornee :: BasePart
				if
					sign.plot:GetAttribute("OwnerUserId") == player.UserId
					and sign.buy.Instance.Visible
					and sign.gui.Enabled
					and player:DistanceFromCharacter(board.Position) <= SIGN.MaxDistance
				then
					upgrade()
					return
				end
			end
		end)
	end
	buildHud()
	levelUp = SoundBus.New(GameConfig.Sounds.Training.LevelUp, GameConfig.Sounds.TrainingVolume.LevelUp)
	task.spawn(function()
		ContentProvider:PreloadAsync({ levelUp })
	end)
	Remotes.Get(Remotes.Names.GymGain).OnClientEvent:Connect(showGain)
	player:GetAttributeChangedSignal("Coins"):Connect(refreshAll)
	player:GetAttributeChangedSignal("MuseumBonus"):Connect(refreshAll)
	task.spawn(function()
		local plots = workspace:WaitForChild("World"):WaitForChild("Plots")
		plots.ChildAdded:Connect(function(plot)
			if plot:IsA("Model") then
				task.spawn(buildSign, plot)
			end
		end)
		for _, plot in plots:GetChildren() do
			if plot:IsA("Model") then
				task.spawn(buildSign, plot)
			end
		end
	end)
end

return GymController
