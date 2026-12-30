-- Окно «Защита» и расстановка (D37, D46; вид — Shared/StudUI, окно — по экрану, ниже кнопок Roblox). Вкладка «Защита»:
-- устройства, у которых есть цена (DefenseRules.Sold; капкан без цены не показан), — что делает (DefenseRules.About), цена
-- для своего музея (доля цены взлома), сколько куплено, что стоит; «Купить» — всегда, кроме Судной ночи, «Поставить» —
-- только в подготовку (D126 п. 6). Ловушка и робот ставятся свободно:
-- полупрозрачный образец, зелёный — можно, красный — нельзя с причиной (Shared/DefenseRules — те же правила, что на
-- сервере); «Поставить» на панели внизу или ЛКМ. Мышь: образец следует за курсором по полу своего зала (сквозь детали,
-- погашенные музейной камерой, указатель проходит). Палец: короткое касание (сдвиг меньше UITokens.Defense.TapShift)
-- закрепляет образец за точкой пола в осях участка — камера и игрок двигаются, образец стоит; новое короткое касание
-- переставляет; касания в рамке джойстика и над панелью не считаются. Дверь — на вход, лазер — на одно из размеченных
-- мест прохода.
-- D56: устройство привязано к уровню музея, для которого куплено: «куплено» — запас для музея нынешнего уровня; старые
-- продаются сами при улучшении музея (D126 п. 7).
-- Вкладка «Взлом»: отмычки для музеев уровней 1–10, тоже всегда, кроме Судной ночи; цена — как у двери того же уровня.
-- Отмычка уровня соседа — в начале списка, вместо описания — чей музей она откроет (D127 п. 7); соседи — чужие участки
-- World.Plots, собираются при каждой перерисовке. Всё проверяет сервер (DefenseAction).
-- Только в Studio (в фоне, без мыши): атрибут игрока DevPlace «Trap 0.5 0.6» — короткое касание в этой точке экрана
-- (доли ширины и высоты), «Trap 0.5 0.6 0.7 0.6» — палец проехал от первой точки до второй (образец не ставит), «ok» —
-- «Поставить», «buy Door» — нажать «Buy» двери, «buy 2» — отмычки 2-го уровня, «tab Hack» — вкладка «Break-in», nil —
-- убрать.
-- D119 п. 5: стальная дверь — первой строкой; не хватает монет — «Need $200», места заняты (стоящими и запасом) —
-- «No room»; «Buy» гаснет сразу после нажатия (у отмычек — тоже) и пока такое устройство стоит или лежит в запасе; в
-- подготовку сверху — «Works for one night».
-- Guide(true) — подсказка новичку: пульсирует щит меню, в окне — «Buy» двери, потом «At Entrance».
-- Room и событие Changed — строке цели: есть ли место ещё для одного устройства (D125 п. 2и).
-- D143: Bubble Trap и Disco Trap — строками после остальных, пока есть запас или ловушка стоит; без «Buy» (продаёт
-- магазин), ставятся как капкан. Запас — state.traps: мест он не занимает.
-- Кнопка «Защита» в HUD под «Инвентарём». Зависит от Shared/StudUI, Shared/DefenseRules, Shared/GameTime,
-- Shared/NumberFormat, Remotes, Config/GameConfig, Config/UITokens.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local Loc = require(Shared:WaitForChild("Loc"))
local DefenseRules = require(Shared:WaitForChild("DefenseRules"))
local GameConfig = require(Config:WaitForChild("GameConfig"))
local GameTime = require(Shared:WaitForChild("GameTime"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local UITokens = require(Config:WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local MenuHud = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("MenuHud"))
local HudIcons = require(script.Parent.Parent:WaitForChild("UI"):WaitForChild("HudIcons"))

local T = UITokens.Defense
local cfg = GameConfig.Defense
local player = Players.LocalPlayer

local DefenseController = {}

local state: any = { owned = {}, hacks = {}, installed = {}, level = 1, max = 1 }
local tab = "Defense" -- "Defense" | "Hack"
-- вид устройства или "L" .. уровень отмычки → когда нажали «Buy». Кнопка погашена: у устройства — до ответа сервера (или
-- BuyWait), у отмычки — всегда BuyWait: второе устройство не продаётся, а вторую отмычку купило бы быстрое нажатие
local buying: { [string]: number } = {}
local gui: ScreenGui
local builtFor = "" -- ключ экрана, под который собрано окно (measure)
local win: any
local menu: any
local list: ScrollingFrame
local info: TextLabel
local tabButtons: { [string]: GuiButton } = {}

-- Расстановка
local placing: string? = nil
local ghost: BasePart? = nil
local ghostSpot: Vector3? = nil
local ghostReason: string? = nil
local bar: Frame
local barText: TextLabel
local placeButton: GuiButton
local byTouch = false -- ставят пальцем: образец стоит в pinned, а не идёт за мышью
local pinned: Vector3? = nil -- точка пола (оси участка), выбранная коротким касанием
local touches: DefenseRules.Touches = {} -- пальцы на экране, кроме джойстика, панели и кнопок
-- Постаменты и сундук для localLists не двигаются: на время расстановки считаются один раз (образец обновляется
-- каждый кадр, а FindFirstChild с поиском по всему музею на слабом телефоне заметен).
local fixedLists: { plot: Model, origin: CFrame, showcases: { Vector3 }, chest: Vector3 }? = nil
local counter: TextLabel

local function currentPhase(): string
	return GameTime.At(GameTime.Now()).phase
end

local function send(...)
	Remotes.Get(Remotes.Names.DefenseAction):FireServer(...)
end

local function myPlot(): Model?
	local plots = workspace:FindFirstChild("World") and workspace.World:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		if plot:GetAttribute("OwnerUserId") == player.UserId then
			return plot :: Model
		end
	end
	return nil
end

-- Соседи по серверу: чужие занятые участки — ник и уровень музея.
local function neighbors(): { { name: string, level: number } }
	local out = {}
	local plots = workspace:FindFirstChild("World") and workspace.World:FindFirstChild("Plots")
	for _, plot in if plots then plots:GetChildren() else {} do
		local owner = plot:GetAttribute("OwnerUserId") or 0 -- 0 — участок свободен
		if owner ~= 0 and owner ~= player.UserId then
			local name = tostring(plot:GetAttribute("OwnerName") or "")
			if plot:GetAttribute("Neighbor") == true then
				name = Loc.Tr(name) -- «Robo Museum» (D136) — не ник, переводится
			end
			table.insert(out, { name = name, level = plot:GetAttribute("MuseumLevel") or 1 })
		end
	end
	return out
end

local function money(n: number): string
	return "$" .. NumberFormat.Short(n)
end

local function clearList()
	for _, child in list:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
end

-- width — ширина колонки текста, если она не TextWidth.
local function row(order: number, title: string, about: Loc.Text, details: string, width: number?): Frame
	local wide = width or T.TextWidth
	local frame = UI.InsetBox(list, { Name = "Ligne", Size = UDim2.fromOffset(T.Row.X, T.Row.Y), LayoutOrder = order })
	UI.Text(frame, title, {
		Name = "Nom",
		Size = UDim2.fromOffset(wide, 34),
		Position = UDim2.fromOffset(18, T.Lines.Name),
		AnchorPoint = Vector2.new(0, 0.5),
		AlignX = Enum.TextXAlignment.Left,
		TextSize = T.NameText,
		ZIndex = 5,
	})
	local effect = UI.Text(frame, "", {
		Name = "Effet",
		Font = "Bold",
		Size = UDim2.fromOffset(wide, 28),
		Position = UDim2.fromOffset(18, T.Lines.About),
		AnchorPoint = Vector2.new(0, 0.5),
		AlignX = Enum.TextXAlignment.Left,
		Max = T.InfoText,
		Min = 12,
		ZIndex = 5,
	})
	Loc.Set(effect, about) -- строка с никами — без AutoLocalize
	UI.Text(frame, details, {
		Name = "Infos",
		Font = "Bold",
		Size = UDim2.fromOffset(wide, 28),
		Position = UDim2.fromOffset(18, T.Lines.Info),
		AnchorPoint = Vector2.new(0, 0.5),
		AlignX = Enum.TextXAlignment.Left,
		Max = T.InfoText,
		Min = 12,
		Color = UI.Colors.Secondary,
		Rich = true,
		ZIndex = 5,
	})
	return frame
end

local function button(
	parent: Instance,
	text: string,
	theme: string,
	x: number,
	enabled: boolean,
	onClick: () -> ()
): UIScale
	local b = UI.Button(parent, {
		Name = "Bouton",
		Theme = theme,
		Size = T.Button,
		Position = UDim2.new(1, x, 0.5, 0),
		Text = text,
		TextSize = 22,
		ZIndex = 6,
	})
	UI.SetDisabled(b, not enabled)
	return Motion.BindButton(b, 1.05, nil, function()
		if enabled then
			onClick()
		else
			Motion.Shake(b)
		end
	end)
end

local startPlacing: (string) -> ()

local guiding = false -- подсказка новичку: пульс щита и кнопок двери
local pulsing: UIScale? = nil -- кнопка окна, которая пульсирует

local function pulse(scale: UIScale)
	pulsing = scale
	Motion.PulseScale(scale, UITokens.MenuHud.Pulse.Amp, UITokens.MenuHud.Pulse.Freq)
end

-- Сколько строк открытой вкладки (устройств или отмычек) по карману при стольких монетах: окно перерисовывается, только
-- когда это число меняется.
local shownRich = 0
local function affordable(coins: number): number
	local n = 0
	if tab == "Hack" then
		for level = 1, #cfg.HackPrices do
			n += if coins >= DefenseRules.LockpickPrice(cfg, level) then 1 else 0
		end
		return n
	end
	for _, kind in DefenseRules.Sold(cfg) do
		if coins >= (DefenseRules.Price(cfg, kind, state.level) or math.huge) then
			n += 1
		end
	end
	return n
end

local render: () -> ()

local changed = Instance.new("BindableEvent")
DefenseController.Changed = changed.Event -- сервер прислал новое состояние защиты

-- Есть ли куда поставить ещё одно устройство (строка цели, D125 п. 2и).
function DefenseController.Room(): boolean
	return DefenseRules.Room(cfg, state.level, state.installed, state.owned)
end

-- «Buy»: кнопка гаснет сразу, до ответа сервера — быстрые нажатия не покупают второе такое же. key — ключ в buying,
-- action и item — запрос серверу.
local function buyOnce(key: string, action: string, item: any)
	if buying[key] then
		return
	end
	local at = os.clock()
	buying[key] = at
	send(action, item)
	render()
	task.delay(T.BuyWait, function()
		if buying[key] == at then -- отмычка или отказ сервера (ответ — только уведомление): снова можно нажать
			buying[key] = nil
			if menu.IsOpen then
				render()
			end
		end
	end)
end

local function renderDefense(taken: number)
	local phase = currentPhase()
	local prep = phase == "Preparation"
	local sale = DefenseRules.ForSale(phase)
	local room = taken < state.max
	local coins = player:GetAttribute("Coins") or 0
	shownRich = affordable(coins)
	local sold = DefenseRules.Sold(cfg)
	for order, kind in sold do
		local price = DefenseRules.Price(cfg, kind, state.level) or math.huge
		local owned = state.owned[kind] or 0
		local installed = state.installed[kind]
		local where: Loc.Text = ""
		if installed then
			local spot = installed.spot
			where = if typeof(spot) == "Vector3"
				then Loc.Msg("Defense.PlacedInHall")
				else Loc.Msg("Defense.PlacedAt", Loc.Name(T.SpotNames[spot] or tostring(spot)))
		end
		local frame = row(
			order,
			DefenseRules.Names[kind],
			DefenseRules.About[kind],
			Loc.Text(Loc.Msg("Defense.OwnedMore", money(price), owned, where))
		)
		-- «Купить» левее мест расстановки: у лазера их два, у остальных — одна кнопка
		local buyX = if kind == "Laser" then -415 else -255
		local rich = coins >= price
		local have = installed ~= nil or owned > 0 -- такое уже стоит или лежит в запасе: второе не продаётся
		local buyText = if have or not sale
			then "Buy"
			elseif not room then "No room"
			elseif not rich then Loc.Text(Loc.Msg("Defense.NeedCoins", money(price)))
			else "Buy"
		local can = sale and room and rich and not have and not buying[kind]
		local buy = button(frame, buyText, "cash", buyX, can, function()
			buyOnce(kind, "BuyDefense", kind)
		end)
		if guiding and kind == "Door" and can then
			pulse(buy)
		end
		if installed then
			button(frame, "Remove", "red", -95, prep, function()
				send("Remove", kind)
			end)
		elseif kind == "Laser" then
			local spots = DefenseRules.FixedSpots(cfg, kind) or {}
			for i, spot in spots do
				button(frame, T.SpotButtons[spot] or spot, "green", -95 - (i - 1) * 160, prep and owned > 0, function()
					send("Install", kind, spot)
				end)
			end
		elseif kind == "Door" then
			local place = button(frame, "At Entrance", "green", -95, prep and owned > 0, function()
				send("Install", kind, "Entrance")
			end)
			if guiding and prep and owned > 0 then
				pulse(place)
			end
		else
			button(frame, "Place", "green", -95, prep and owned > 0, function()
				startPlacing(kind)
			end)
		end
	end
end

-- Ловушки за Robux: только «Place» и «Remove».
local function renderPaid(first: number)
	local prep = currentPhase() == "Preparation"
	for i, kind in DefenseRules.Paid do
		local stock, installed = (state.traps or {})[kind] or 0, state.installed[kind]
		if stock < 1 and not installed then
			continue
		end
		local where: Loc.Text = if installed then Loc.Msg("Defense.PlacedInHall") else ""
		local frame = row(
			first + i,
			DefenseRules.Names[kind],
			DefenseRules.About[kind],
			Loc.Text(Loc.Msg("Defense.PaidOwned", stock, where))
		)
		if installed then
			button(frame, "Remove", "red", -95, prep and not installed.broken, function()
				send("Remove", kind)
			end)
		else
			button(frame, "Place", "green", -95, prep and stock > 0, function()
				startPlacing(kind)
			end)
		end
	end
end

local function renderHack()
	local sale = DefenseRules.ForSale(currentPhase())
	local coins = player:GetAttribute("Coins") or 0
	shownRich = affordable(coins)
	local fits = DefenseRules.LockpickFits(neighbors(), T.LockpickNames)
	local count = #cfg.HackPrices
	for level = 1, count do
		local key = "L" .. level
		local price = DefenseRules.LockpickPrice(cfg, level)
		local opens = fits[level] -- чьи музеи этого уровня: такие строки — первыми
		local frame = row(
			if opens then level else count + level,
			Loc.Text(Loc.Msg("Defense.LockpickName", level)),
			if opens then Loc.Msg("Defense.LockpickOpens", opens) else DefenseRules.About.Lockpick,
			Loc.Text(Loc.Msg("Defense.Owned", money(price), state.hacks[key] or 0)),
			T.LockpickWidth
		)
		local rich = coins >= price
		local buyText = if sale and not rich then Loc.Text(Loc.Msg("Defense.NeedCoins", money(price))) else "Buy"
		button(frame, buyText, "cash", -95, sale and rich and not buying[key], function()
			buyOnce(key, "BuyHack", level)
		end)
	end
end

function render()
	if not win then
		return
	end
	if pulsing then
		Motion.StopIdle(pulsing)
		pulsing = nil
	end
	clearList()
	local taken = DefenseRules.Taken(state.installed, state.owned)
	local phase = currentPhase()
	info.Text = if not DefenseRules.ForSale(phase)
		then DefenseRules.NotForSale
		elseif tab == "Hack" then ""
		elseif phase == "Preparation" then "Works for one night"
		else "You can place defenses only during Prep Time"
	Loc.Set(counter, Loc.Msg("Defense.Counter", state.level or 1, UI.Colors.HighlightHex, taken, state.max))
	for name, b in tabButtons do
		UI.Recolor(b, if name == tab then "red" else "gray")
	end
	if tab == "Defense" then
		renderDefense(taken)
		renderPaid(#DefenseRules.Types)
	else
		renderHack()
	end
end

-- ── Свободная расстановка ─────────────────────────────────────────────────────────────────────────────────────

-- Точки ещё нет (мышь не на полу, пальцем не коснулись): что сделать — на панели, «Поставить» погашена.
local function resetBar()
	local text = if byTouch then "Tap the floor of your hall" else "Point at the floor of your hall"
	ghostSpot = nil
	ghostReason = text
	barText.Text = text
	barText.TextColor3 = UI.Colors.Danger
	UI.SetDisabled(placeButton, true)
end

local function stopPlacing()
	placing = nil
	fixedLists = nil
	byTouch = false
	pinned = nil
	table.clear(touches)
	if ghost then
		ghost:Destroy()
		ghost = nil
	end
	resetBar()
	bar.Visible = false
	player:SetAttribute("PlacingDefense", nil)
end

-- Мышь или палец над панелью расстановки: образец не двигается, ЛКМ не ставит. at — без вставки GUI сверху: так даёт
-- координаты касание и ждёт GetGuiObjectsAtPosition; у мыши (GetMouseLocation) вставку вычитает mouseOverBar.
local function overBar(at: Vector2): boolean
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	if not playerGui then
		return false
	end
	for _, object in playerGui:GetGuiObjectsAtPosition(at.X, at.Y) do
		if object:IsDescendantOf(bar) then
			return true
		end
	end
	return false
end

local function mouseOverBar(): boolean
	return overBar(UserInputService:GetMouseLocation() - GuiService:GetGuiInset())
end

-- Палец в рамке джойстика Roblox (на ПК её нет): им ходят. Её касания приходят с processed = false, как по миру.
local function overThumbstick(at: Vector2): boolean
	local playerGui = player:FindFirstChildOfClass("PlayerGui")
	local touchGui = playerGui and playerGui:FindFirstChild("TouchGui")
	local frame = touchGui and touchGui:FindFirstChild("DynamicThumbstickFrame", true)
	return frame ~= nil
		and frame:IsA("GuiObject")
		and frame.Visible
		and DefenseRules.InFrame(at, frame.AbsolutePosition, frame.AbsoluteSize)
end

local function localLists(plot: Model, origin: CFrame): ({ Vector3 }, Vector3, { Vector3 })
	if not fixedLists or fixedLists.plot ~= plot or fixedLists.origin ~= origin then
		local showcases = {}
		local folder = plot:FindFirstChild("Showcases")
		for _, showcase in if folder then folder:GetChildren() else {} do
			if showcase:IsA("BasePart") then
				table.insert(showcases, origin:PointToObjectSpace(showcase.Position))
			end
		end
		local chest = plot:FindFirstChild("Chest", true)
		local chestLocal = if chest and chest:IsA("BasePart")
			then origin:PointToObjectSpace(chest.Position)
			else Vector3.zero
		fixedLists = { plot = plot, origin = origin, showcases = showcases, chest = chestLocal }
	end
	local lists = fixedLists :: { plot: Model, origin: CFrame, showcases: { Vector3 }, chest: Vector3 }
	local showcases, chestLocal = lists.showcases, lists.chest
	local others = {}
	for kind, device in state.installed do
		if kind ~= placing and typeof(device.spot) == "Vector3" then
			table.insert(others, device.spot)
		end
	end
	return showcases, chestLocal, others
end

-- Куда смотрит указатель: первая деталь на луче; погашенные музейной камерой луч проходит (не больше GhostRay.Skips) —
-- сквозь них видно пол. Невидимое ему тогда тоже не помеха: бортик крыши (RoofAccess) и коробки экспонатов (Exhibits, у
-- самих монстров CanQuery = false); место под экспонатом всё равно отклонит CheckFreeSpot.
local function pointed(ray: Ray, plot: Model): RaycastResult?
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { ghost :: Instance, player.Character :: Instance }
	if T.GhostRay.Skips > 0 then
		for _, name in { "RoofAccess", "Exhibits" } do
			local unseen = plot:FindFirstChild(name)
			if unseen then
				params:AddToFilter(unseen)
			end
		end
	end
	local reach = ray.Direction * T.GhostRay.Length
	local hit = workspace:Raycast(ray.Origin, reach, params)
	for _ = 1, T.GhostRay.Skips do
		local part = hit and hit.Instance
		if not part or not part:IsA("BasePart") or part.LocalTransparencyModifier < T.GhostRay.Faded then
			break
		end
		params:AddToFilter(part)
		hit = workspace:Raycast(ray.Origin, reach, params)
	end
	return hit
end

local function updateGhost()
	local kind = placing
	local plot = myPlot()
	if not kind or not ghost or not plot then
		return
	end
	local origin = plot:GetAttribute("FloorOrigin")
	if typeof(origin) ~= "CFrame" then
		return
	end
	local spot = pinned
	if not byTouch then
		if mouseOverBar() then
			return
		end
		local mouse = UserInputService:GetMouseLocation() -- координаты вьюпорта (со вставкой GUI)
		local hit = pointed(workspace.CurrentCamera:ViewportPointToRay(mouse.X, mouse.Y), plot)
		spot = if hit then DefenseRules.FloorSpot(origin, hit.Position) else nil
	end
	if not spot then
		resetBar()
		return
	end
	local showcases, chest, others = localLists(plot, origin)
	ghostReason = DefenseRules.CheckFreeSpot(cfg, spot, showcases, chest, others)
	ghostSpot = spot
	local size = ghost.Size
	ghost.CFrame = origin * CFrame.new(spot + Vector3.new(0, size.Y / 2, 0))
	ghost.Color = if ghostReason then T.GhostBad else T.GhostOk
	if not ghost.Parent then
		ghost.Parent = workspace -- до первой точки образца не видно
	end
	Loc.Set(barText, ghostReason or Loc.Msg("Defense.CanPlaceHere", Loc.Name(DefenseRules.Names[kind])))
	barText.TextColor3 = if ghostReason then UI.Colors.Danger else UI.Colors.Positive
	UI.SetDisabled(placeButton, ghostReason ~= nil)
end

-- Короткое касание: образец закрепляется за точкой пола под пальцем (at — координаты касания, без вставки GUI). Мимо
-- мира (в небо) — остаётся, где стоял.
local function pinAt(at: Vector2)
	local plot = myPlot()
	local origin = plot and plot:GetAttribute("FloorOrigin")
	if not ghost or not plot or typeof(origin) ~= "CFrame" then
		return
	end
	local hit = pointed(workspace.CurrentCamera:ScreenPointToRay(at.X, at.Y), plot)
	if hit then
		byTouch = true
		pinned = DefenseRules.FloorSpot(origin, hit.Position)
		updateGhost()
	end
end

local function touchDown(finger: any, at: Vector2)
	if not overBar(at) and not overThumbstick(at) then
		DefenseRules.TouchDown(touches, finger, at)
	end
end

local function touchUp(finger: any, at: Vector2)
	if DefenseRules.TouchUp(touches, finger, at, T.TapShift) then
		pinAt(at)
	end
end

-- Окно открыли пальцем (или мыши нет): образец ждёт касания, за мышью не идёт.
local function startsByTouch(): boolean
	return (GameConfig.DevMode and player:GetAttribute("DevTouch") == true)
		or UserInputService:GetLastInputType() == Enum.UserInputType.Touch
		or (UserInputService.TouchEnabled and not UserInputService.MouseEnabled)
end

local function confirmPlacing()
	if placing and ghostSpot and not ghostReason then
		send("Install", placing, ghostSpot)
		stopPlacing()
	end
end

startPlacing = function(kind: string)
	menu.Close()
	stopPlacing()
	placing = kind
	local part = Instance.new("Part")
	part.Name = "ApercuDefense"
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Material = Enum.Material.SmoothPlastic
	part.Transparency = T.GhostTransparency
	local wide = DefenseRules.ModelScale(cfg, kind)
	part.Size = T.Ghost[kind] * Vector3.new(wide, 1, wide)
	ghost = part
	byTouch = startsByTouch()
	bar.Position = UDim2.new(0.5, 0, 1, -(if byTouch then T.BarBottom.Touch else T.BarBottom.Mouse))
	resetBar()
	bar.Visible = true
	player:SetAttribute("PlacingDefense", true)
	updateGhost()
end

local function buildBar()
	local hud = UI.ScreenGui("DefensePose", 13, { Menu = false })
	hud.Parent = player:WaitForChild("PlayerGui")
	bar = Instance.new("Frame")
	bar.Name = "Barre"
	bar.BackgroundTransparency = 1
	bar.Size = UDim2.fromOffset(T.Bar.X, T.Bar.Y)
	bar.Position = UDim2.new(0.5, 0, 1, -T.BarBottom.Mouse)
	bar.AnchorPoint = Vector2.new(0.5, 1)
	bar.Visible = false
	bar.Parent = hud
	local scale = Instance.new("UIScale")
	scale.Name = "WindowScale"
	scale.Parent = bar
	Motion.BindResponsive(scale)
	local box = UI.InsetBox(bar, { Size = UDim2.fromScale(1, 1), Transparency = 0.15 })
	barText = UI.Text(box, "", {
		Name = "Aide",
		Font = "Bold",
		Size = UDim2.new(1, -24, 0, T.BarText),
		Position = UDim2.new(0.5, 0, 0, 10 + T.BarText / 2),
		Max = 24,
		Min = UITokens.Inventory.MinText,
		ZIndex = 6,
	})
	placeButton = UI.Button(box, {
		Name = "Poser",
		Theme = "green",
		Size = T.Button,
		Position = UDim2.new(0.5, -90, 1, -40),
		Text = "Place",
		TextSize = 22,
		ZIndex = 6,
	})
	Motion.BindButton(placeButton, 1.05, nil, confirmPlacing)
	local cancel = UI.Button(box, {
		Name = "Annuler",
		Theme = "gray",
		Size = T.Button,
		Position = UDim2.new(0.5, 90, 1, -40),
		Text = "Cancel",
		TextSize = 22,
		ZIndex = 6,
	})
	Motion.BindButton(cancel, 1.05, nil, stopPlacing)
end

-- Окно под текущий экран: размер, поправка масштаба к масштабу экрана StudMotion и ключ (окно пересобирается, когда
-- он сменился). Ширина постоянная (строки устройств), высота — сколько помещается ниже кнопок Roblox; на касании
-- масштаб не меньше PhoneScale, но окно не шире экрана.
local function measure(): (Vector2, number, string)
	local fake = GameConfig.DevMode and player:GetAttribute("DevViewport")
	local viewport = if typeof(fake) == "Vector2" then fake else workspace.CurrentCamera.ViewportSize
	local inset = GuiService:GetGuiInset().Y
	local screen = Motion.ScreenScale()
	local touch = (GameConfig.DevMode and player:GetAttribute("DevTouch") == true)
		or (UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled)
	local scale = if touch then math.max(screen, T.PhoneScale) else screen
	scale = math.min(scale, (viewport.X - 2 * T.Margin) / T.Window.X)
	local height = math.clamp(math.floor((viewport.Y - inset - 2 * T.Margin) / scale), T.MinHeight, T.Window.Y)
	return Vector2.new(T.Window.X, height), scale / screen, ("%d:%.3f"):format(height, scale)
end

local function build()
	local size, boost, key = measure()
	builtFor = key
	if gui then
		if menu and menu.Destroy then
			menu.Destroy()
		end
		gui:Destroy()
		table.clear(tabButtons)
	end
	gui = UI.ScreenGui("Defense", 12)
	gui.Enabled = false
	gui.Parent = player:WaitForChild("PlayerGui")
	win = UI.Window(gui, {
		Size = size,
		Title = "Museum Defense",
		Header = T.Header,
		Icon = HudIcons.Get("Defense"), -- та же иконка, что у кнопки меню
		TitleWidth = 560,
		Position = UDim2.new(0.5, 0, 0.5, GuiService:GetGuiInset().Y / 2), -- ниже кнопок Roblox
	})
	local corps = win.Corps
	local W = win.Width - 5
	info = UI.Text(corps, "", {
		Name = "Etat",
		Font = "Bold",
		Size = UDim2.fromOffset(W - 380, 26),
		Position = UDim2.fromOffset(18, 22),
		AnchorPoint = Vector2.new(0, 0.5),
		AlignX = Enum.TextXAlignment.Left,
		Max = T.InfoText,
		Min = 12,
		ZIndex = 4,
	})
	-- одна строка: длинная подсказка становится мельче, а не обрезается (перенос выключается до TextScaled, иначе
	-- масштабирование по одной строке не включается)
	info.TextScaled = false
	info.TextWrapped = false
	info.TextScaled = true
	counter = UI.Text(corps, "", {
		Name = "Compteur",
		Font = "Bold",
		Size = UDim2.fromOffset(W - 380, 26),
		Position = UDim2.fromOffset(18, 48),
		AnchorPoint = Vector2.new(0, 0.5),
		AlignX = Enum.TextXAlignment.Left,
		TextSize = T.InfoText,
		Rich = true,
		ZIndex = 4,
	})
	for i, entry in { { "Defense", "Defense" }, { "Hack", "Break-in" } } do
		local b = UI.Button(corps, {
			Name = "Onglet",
			Style = "Chunky",
			Theme = "gray",
			Size = Vector2.new(160, 48),
			Position = UDim2.new(1, -(18 + 80 + (2 - i) * 170), 0, 34),
			Text = entry[2],
			TextSize = 22,
			ZIndex = 4,
		})
		Motion.BindButton(b, 1.05, nil, function()
			tab = entry[1]
			render()
		end)
		tabButtons[entry[1]] = b
	end
	list = UI.ScrollList(corps, {
		Name = "Liste",
		Size = UDim2.fromOffset(W - 8, corps.Size.Y.Offset - 80),
		Position = UDim2.fromOffset(4, 70),
		Padding = T.RowGap,
		PadTop = 6,
		PadLeft = 26,
		ZIndex = 3,
	})
	-- крестик «Fermer» привязывает сам Motion.Window (второй BindButton давал двойные твины и Close)
	menu = Motion.Window(gui, win.Fenetre, { Keep = { Toasts = true, Defense = true }, Size = boost })
end

-- Открыть окно «Защита» (центр безопасности хранилища D48-C).
function DefenseController.Open()
	if not menu.IsOpen then
		if select(3, measure()) ~= builtFor then
			build() -- экран сменился (поворот, окно ПК): окно собирается заново под него
		end
		stopPlacing()
		render()
		menu.Open()
	end
end

-- Подсказка новичку «купи и поставь дверь» (RaidHintController): пульс щита и нужной кнопки окна. Окно само не открывает.
function DefenseController.Guide(on: boolean)
	if guiding == on then
		return
	end
	guiding = on
	MenuHud.Pulse("Defense", on)
	if menu.IsOpen then
		render()
	end
end

-- Кнопка «Защита» в колонке меню HUD v2 (UI/MenuHud: справа, щит), под «Инвентарём».
local function buildHud()
	MenuHud.Add("Defense", "Defense", "red", 2, function()
		if menu.IsOpen then
			menu.Close()
		else
			DefenseController.Open()
		end
	end, { icon = "Defense" })
end

function DefenseController.Init()
	build()
	buildBar()
	buildHud()
	Remotes.Get(Remotes.Names.DefenseChanged).OnClientEvent:Connect(function(payload)
		if type(payload) == "table" then
			state = payload
			for _, kind in DefenseRules.Sold(cfg) do
				buying[kind] = nil
			end
			if menu.IsOpen then
				render()
			end
			changed:Fire()
		end
	end)
	player:GetAttributeChangedSignal("Coins"):Connect(function() -- «Need $200» ↔ «Buy»
		local rich = player:GetAttribute("Coins") or 0
		if menu.IsOpen and DefenseRules.ForSale(currentPhase()) and affordable(rich) ~= shownRich then
			render()
		end
	end)
	ReplicatedStorage:GetAttributeChangedSignal("Phase"):Connect(function()
		if placing and currentPhase() ~= "Preparation" then
			stopPlacing()
		end
		if menu.IsOpen then
			render()
		end
	end)
	UserInputService.InputBegan:Connect(function(input, processed)
		if not placing or processed then
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			if not mouseOverBar() then
				confirmPlacing()
			end
		elseif input.UserInputType == Enum.UserInputType.Touch then
			touchDown(input, Vector2.new(input.Position.X, input.Position.Y))
		end
	end)
	UserInputService.InputChanged:Connect(function(input)
		if not placing then
			return
		end
		if input.UserInputType == Enum.UserInputType.Touch then
			DefenseRules.TouchMove(touches, input, Vector2.new(input.Position.X, input.Position.Y))
		elseif input.UserInputType == Enum.UserInputType.MouseMovement and UserInputService.MouseEnabled then
			byTouch = pinned ~= nil -- ноутбук с сенсорным экраном: пальцем ещё не ставили, взялись за мышь
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if placing and input.UserInputType == Enum.UserInputType.Touch then
			touchUp(input, Vector2.new(input.Position.X, input.Position.Y))
		end
	end)
	RunService.RenderStepped:Connect(function()
		if placing then
			updateGhost()
		end
	end)
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("DevPlace"):Connect(function()
			local words = string.split(player:GetAttribute("DevPlace") or "", " ")
			local x, y = tonumber(words[2]), tonumber(words[3])
			if words[1] == "ok" then
				confirmPlacing()
			elseif words[1] == "buy" and DefenseRules.IsType(words[2]) then
				buyOnce(words[2], "BuyDefense", words[2])
			elseif words[1] == "buy" and x then
				buyOnce("L" .. x, "BuyHack", x)
			elseif words[1] == "tab" and tabButtons[words[2]] then
				tab = words[2]
				render()
			elseif x and y and T.Ghost[words[1]] then
				if placing ~= words[1] then
					startPlacing(words[1])
				end
				byTouch = true
				local view, inset = workspace.CurrentCamera.ViewportSize, GuiService:GetGuiInset()
				local from = Vector2.new(x, y) * view - inset
				local to = Vector2.new(tonumber(words[4]) or x, tonumber(words[5]) or y) * view - inset
				touchDown("DevPlace", from)
				touchUp("DevPlace", to)
			else
				stopPlacing()
			end
		end)
	end
end

return DefenseController
