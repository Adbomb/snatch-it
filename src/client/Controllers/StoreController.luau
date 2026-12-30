-- Окно магазина за Robux (D143): одна прокручиваемая лента и пять кнопок разделов слева; кнопка «Shop» и «+» у монет
-- открывают его вместо прежнего окна Ловибумов (ShopController), пока StoreRules.On().
--   лента   — UI/StoreCards, вид — UI/StoreKit, шансы — UI/StoreOddsPage, плитка на экране игры — UI/StoreTile;
--   цены    — клиент спрашивает у Roblox (GetProductInfoAsync) с повторами; не пришла — «See price», покупка работает;
--             в Studio у товара без номера — цена из Config/Store;
--   покупка — на сервер уходит только ключ товара (StoreAction), окно Roblox открывает сервер. Turbo и Mega за монеты —
--             как раньше, ShopAction. Отказ виден сразу (то же правило StoreRules.CheckBuy), сервер проверяет сам;
--   купил   — StoreBought: вспышка карточки («Less Flashes» — без неё) и строка, что получено.
-- Живость (монеты качаются, ступень силы пульсирует) и таймер выходных идут, только пока окно открыто. Само окно не
-- открывается никогда. Во время поимки закрыто.
-- Экран: точки макета × масштаб; телефон — по безопасной зоне (вырез), кнопки разделов — ниже кнопок Roblox, имя в шапке —
-- правее них (GuiService.TopbarInset). В Studio экран подменяют атрибуты DevViewport и DevTouch (HudLayout).
-- Зависит от Config/UITokens, Shared/CatchRules, GuideRules, Loc, Remotes, StoreRules, ThrowRules, Shared/StudUI,
-- UI/HudLayout, StoreCards, StoreKit, StoreOddsPage, StoreTile, Controllers/NotifyController.

local GuiService = game:GetService("GuiService")
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CatchRules = require(Shared:WaitForChild("CatchRules"))
local GuideRules = require(Shared:WaitForChild("GuideRules"))
local Loc = require(Shared:WaitForChild("Loc"))
local NumberFormat = require(Shared:WaitForChild("NumberFormat"))
local Remotes = require(Shared:WaitForChild("Remotes"))
local StoreRules = require(Shared:WaitForChild("StoreRules"))
local ThrowRules = require(Shared:WaitForChild("ThrowRules"))
local UITokens = require(Shared:WaitForChild("Config"):WaitForChild("UITokens"))
local UI = require(Shared:WaitForChild("StudUI"):WaitForChild("StudUI"))
local Motion = require(Shared:WaitForChild("StudUI"):WaitForChild("StudMotion"))
local Client = script.Parent.Parent
local HudLayout = require(Client:WaitForChild("UI"):WaitForChild("HudLayout"))
local StoreCards = require(Client:WaitForChild("UI"):WaitForChild("StoreCards"))
local StoreKit = require(Client:WaitForChild("UI"):WaitForChild("StoreKit"))
local StoreOddsPage = require(Client:WaitForChild("UI"):WaitForChild("StoreOddsPage"))
local StoreTile = require(Client:WaitForChild("UI"):WaitForChild("StoreTile"))
local NotifyController = require(script.Parent:WaitForChild("NotifyController"))

local S = UITokens.Store
local Store = StoreRules.Config
local player = Players.LocalPlayer
local LAYER = "Store"
local WAIT = 1.5 -- секунд ждать ответа сервера на покупку: повторное нажатие не шлём
local ASK = { Tries = 6, First = 2 } -- цена: попыток и первая пауза, дальше вдвое длиннее
local RESIZE = 0.25 -- секунд после последней смены размера экрана — тогда открытое окно собирается заново
local ZONE = "StoreZone" -- пустой слой: его размер — безопасная зона экрана (вырез телефона)

-- Кнопки слева и разделы ленты, которые они открывают.
local NAV = {
	{ Id = "offers", Name = "Offers", Icon = "giftbox", Color = "Red", Sections = { "offers", "packs" } },
	{ Id = "booms", Name = "Booms", Icon = "mega", Color = "Violet", Sections = { "booms" } },
	{ Id = "traps", Name = "Traps", Icon = "bubble", Color = "Blue", Sections = { "traps" } },
	{ Id = "passes", Name = "Passes", Icon = "crown", Color = "Gold", Sections = { "passes" } },
	{ Id = "coins", Name = "Coins", Icon = "coins", Color = "Green", Sections = { "coins" } },
}

local StoreController = {}

type Place = { Key: string, Scale: number, Pos: Vector2, Size: Vector2 }

-- что прислал сервер
local lovibums: any = { lovibums = {}, coins = 0, open = false }
local state: any =
	{ passes = {}, checked = false, starter = false, boost = 0, traps = {}, seen = 0, random = false, meters = {} }
local stateAt = 0 -- когда пришло: усиление с тех пор убывает
local prices: { [string]: number } = {}

local zone: ScreenGui? = nil -- слой ZONE: живёт всегда, поэтому размер известен к первому открытию окна
local gui: ScreenGui? = nil
local menu: any = nil
local place: Place? = nil
local fenetre: Frame
local window: StoreKit.Window
local list: ScrollingFrame
local feed: StoreCards.Feed? = nil
local feedKey = ""
local navs: { [string]: StoreKit.Nav } = {}
local navFrame: Frame? = nil
local oddsPage: Frame? = nil

local target: GuiObject? = nil -- раздел, к которому едет лента
local targetSince = 0
local restAt: number? = nil -- лента стоит там, куда привела кнопка раздела: подсветка — её, пока игрок не сдвинул ленту
local active = "" -- подсвеченная кнопка раздела
local waitingUntil = 0
local coinBuy: { kind: string, stock: number }? = nil -- ждём ответа на покупку за монеты
local seenWeek = 0 -- набор выходных уже видели в этом сеансе
local ticking: RBXScriptConnection? = nil
local lastSecond = 0

local function send(...)
	Remotes.Get(Remotes.Names.StoreAction):FireServer(...)
end

local function isOpen(): boolean
	return menu ~= nil and menu.IsOpen
end

local function priceOf(key: string): number?
	local product = Store.Products[key]
	if product.id == 0 and RunService:IsStudio() then
		return product.robux -- только Studio: товара на сайте ещё нет
	end
	return prices[key]
end

local function reachZone(): number
	return ThrowRules.ReachZone(player:GetAttribute("Strength") or 0)
end

local function view(): StoreCards.View
	return {
		buyer = {
			passes = state.passes,
			checked = state.checked == true,
			store = {
				receipts = {},
				starter = state.starter,
				boost = math.max(state.boost - (os.clock() - stateAt), 0),
				party = 0,
				traps = state.traps,
				seen = state.seen,
			},
			lovibums = lovibums.lovibums,
			learning = player:GetAttribute("GuideStep") ~= GuideRules.Done,
			random = state.random == true,
			now = workspace:GetServerTimeNow(),
		},
		coins = lovibums.coins,
		zone = reachZone(),
		price = priceOf,
	}
end

-- ── Место окна ───────────────────────────────────────────────────────────────────────────────────────────────

local function measure(): Place
	local screen, touch = HudLayout.Screen()
	local layer = zone :: ScreenGui
	local spec = if touch then S.Phone else S.Desk
	local k = math.max(math.min(screen.X / spec.Zone.X, screen.Y / spec.Zone.Y), S.MinScale)
	local room = Vector2.new(
		(if touch then HudLayout.LayerWidth(layer) else screen.X) / k,
		(if touch then HudLayout.LayerHeight(layer) else screen.Y) / k
	)
	local size = Vector2.new(
		math.min(room.X - S.Phone.Left - S.Phone.Right, S.Size.X),
		math.min(room.Y - spec.Top - spec.Bottom, S.Size.Y)
	)
	-- на компьютере окно чуть левее середины, как на макете: справа — плитка силы
	local share = if touch then 0.5 else S.Desk.Left / (S.Desk.Zone.X - S.Size.X)
	local pos = Vector2.new((room.X - size.X) * share, (room.Y - size.Y) / 2)
	return {
		Key = ("%.2f:%dx%d:%d,%d"):format(k, size.X, size.Y, pos.X, pos.Y),
		Scale = k,
		Pos = pos,
		Size = size,
	}
end

-- Кнопки Roblox слева вверху: где кончаются по ширине и высоте, в точках макета от угла окна.
local function topbar(at: Place): (number, number)
	local ok, inset = pcall(function()
		return GuiService.TopbarInset
	end)
	local right = if ok and typeof(inset) == "Rect" then inset.Min.X else 0
	return right / at.Scale - at.Pos.X, HudLayout.TopBar() / at.Scale - at.Pos.Y
end

-- ── Лента и кнопки разделов ──────────────────────────────────────────────────────────────────────────────────

local function sectionHead(id: string): GuiObject?
	for _, one in if feed then feed.Sections else {} do
		if one.Id == id then
			return one.Head
		end
	end
	return nil
end

local function closeOdds()
	if oddsPage then
		oddsPage:Destroy()
		oddsPage = nil
		list.Visible = true
	end
end

local function light(id: string)
	if id == active then
		return
	end
	active = id
	for navId, nav in navs do
		nav.SetOn(navId == id)
	end
end

-- Лента едет к разделу id кнопки слева.
local function go(id: string)
	closeOdds()
	for _, spec in NAV do
		if spec.Id == id then
			for _, section in spec.Sections do
				local head = sectionHead(section)
				if head then
					target, targetSince, restAt = head, os.clock(), nil
					light(id)
					return
				end
			end
		end
	end
end

local function weekendNow(): StoreRules.Weekend
	return StoreRules.Weekend(workspace:GetServerTimeNow())
end

-- Ярлык NEW! на Offers: набор выходных начался, а игрок его ещё не видел.
local function markNew()
	local nav = navs.offers
	if nav then
		local weekend = weekendNow()
		nav.SetNew(
			feed ~= nil and feed.Weekend ~= nil and weekend.active and math.max(state.seen, seenWeek) ~= weekend.week
		)
	end
end

local function buildNav()
	local at = place :: Place
	if navFrame then
		navFrame:Destroy()
	end
	navs = {}
	local N = S.Nav
	local column = StoreKit.Box(fenetre, "Nav", 0, 0, N.Width, at.Size.Y, 3)
	navFrame = column
	-- кнопки Roblox лежат поверх любого интерфейса: разделы — под ними, имя в шапке — правее них
	local right, bottom = topbar(at)
	local top = if right > 0 and bottom > 0 then bottom + N.TopGap else 0
	local headLeft = N.Width + N.Space + S.Window.Border + S.Head.Pad
	window.Shift(if right > headLeft and bottom > 0 then right - headLeft + S.Head.TopbarGap else 0)
	local shown = {}
	for _, spec in NAV do
		for _, section in spec.Sections do
			if sectionHead(section) then
				table.insert(shown, spec)
				break
			end
		end
	end
	local height = math.min(N.Height, (at.Size.Y - top - (#shown - 1) * N.Gap) / math.max(#shown, 1))
	for i, spec in shown do
		navs[spec.Id] = StoreKit.Nav(
			column,
			top + (i - 1) * (height + N.Gap),
			height,
			spec.Name,
			spec.Icon,
			spec.Color,
			function()
				go(spec.Id)
			end
		)
	end
	local was = active
	active = ""
	light(if navs[was] then was elseif shown[1] then shown[1].Id else "")
	markNew()
end

-- ── Покупка ──────────────────────────────────────────────────────────────────────────────────────────────────

local function refuse(hit: GuiObject?, reason: Loc.Text)
	if hit then
		Motion.Shake(hit)
	end
	StoreKit.Strip(window.Body, window.BodySize, reason, {}, false)
end

local function buy(key: string)
	local reason = StoreRules.CheckBuy(key, view().buyer)
	if reason then
		refuse(if feed then feed.Hits[key] else nil, reason)
		return
	end
	if os.clock() < waitingUntil then
		return
	end
	waitingUntil = os.clock() + WAIT
	send("Buy", key)
end

-- Turbo и Mega за монеты: цена — та, что на экране (ShopService).
local function buyCoins(kind: string)
	local hit = if feed then feed.Hits["Coin" .. kind] else nil
	if state.random ~= true then
		refuse(hit, StoreRules.Restricted)
		return
	end
	local zone = reachZone()
	local price = CatchRules.Price(zone, kind) or 0
	local stock = CatchRules.Stock(lovibums.lovibums, kind)
	if CatchRules.CheckBuy(zone, kind, price, lovibums.coins, lovibums.lovibums) == nil then
		local full = stock + CatchRules.Config.PerBuy > CatchRules.Config.MaxStock
		refuse(hit, if full then StoreRules.NoRoom else "Not enough coins")
		return
	end
	if os.clock() < waitingUntil then
		return
	end
	waitingUntil = os.clock() + WAIT
	coinBuy = { kind = kind, stock = stock }
	Remotes.Get(Remotes.Names.ShopAction):FireServer("Buy", kind, price)
end

local function celebrate(faceKey: string, text: Loc.Text, got: { StoreRules.Got })
	local face = feed and feed.Faces[faceKey]
	if face and player:GetAttribute("LessFlashes") ~= true then
		StoreKit.Flash(face)
	end
	StoreKit.Strip(window.Body, window.BodySize, text, StoreCards.Got(got), true)
end

local function openOdds()
	closeOdds()
	target = nil
	list.Visible = false
	oddsPage = StoreOddsPage.Build(window.Body, window.BodySize, {
		zone = reachZone(),
		moon = ReplicatedStorage:GetAttribute("Phase") == "Night",
		meters = state.meters,
	}, closeOdds)
end

-- ── Окно ─────────────────────────────────────────────────────────────────────────────────────────────────────

-- Лента заново: сменился её состав (купил пропуск, начались выходные, выросла зона). Место прокрутки то же.
local function buildFeed()
	local now = view()
	feedKey = StoreCards.Key(now)
	target = nil
	local old = list:FindFirstChild("Feed")
	if old then
		old:Destroy()
	end
	StoreKit.SetScale((place :: Place).Scale)
	local width = window.BodySize.X - S.List.Left - S.List.Right
	local holder = StoreKit.Box(list, "Feed", S.List.Left, 0, width, 0)
	local made = StoreCards.Build(holder, width, now, { Buy = buy, BuyCoins = buyCoins, Odds = openOdds })
	holder.Size = UDim2.fromOffset(width, made.Height)
	list.CanvasSize = UDim2.fromOffset(0, made.Height)
	feed = made
	buildNav()
end

local function render()
	if not isOpen() then
		return
	end
	Loc.Raw(window.Wallet, "$" .. NumberFormat.Short(lovibums.coins))
	if StoreCards.Key(view()) ~= feedKey then
		buildFeed()
	elseif feed then
		StoreKit.SetScale((place :: Place).Scale)
		feed.Update(view())
	end
end

local function build()
	if gui then
		menu.CloseNow()
		menu.Destroy()
		gui:Destroy()
	end
	local layer = UI.ScreenGui(LAYER, S.Layer)
	layer.Parent = player:WaitForChild("PlayerGui")
	gui = layer
	local at = measure()
	place = at
	StoreKit.SetScale(at.Scale)
	local frame = Instance.new("Frame")
	frame.Name = "Fenetre"
	frame.BackgroundTransparency = 1
	frame.AnchorPoint = Vector2.one / 2
	frame.Size = UDim2.fromOffset(at.Size.X, at.Size.Y)
	frame.Position = UDim2.fromOffset(
		math.round((at.Pos.X + at.Size.X / 2) * at.Scale),
		math.round((at.Pos.Y + at.Size.Y / 2) * at.Scale)
	)
	frame.Parent = layer
	fenetre = frame
	local left = S.Nav.Width + S.Nav.Space
	window = StoreKit.Window(frame, left, 0, at.Size.X - left, at.Size.Y)
	oddsPage, navFrame = nil, nil

	local scroll = Instance.new("ScrollingFrame")
	scroll.Name = "List"
	scroll.BackgroundTransparency = 1
	scroll.BorderSizePixel = 0
	scroll.Size = UDim2.fromOffset(window.BodySize.X - S.List.Bar.Right, window.BodySize.Y)
	scroll.ScrollingDirection = Enum.ScrollingDirection.Y
	scroll.ScrollBarThickness = S.List.Bar.Width
	scroll.ScrollBarImageColor3 = Color3.new(1, 1, 1)
	scroll.ScrollBarImageTransparency = S.List.Bar.Transparency
	scroll.CanvasSize = UDim2.new()
	scroll.ZIndex = 5
	scroll.Parent = window.Body
	list = scroll
	-- игрок листает сам — лента больше никуда не едет
	local function byHand(input: InputObject)
		if input.UserInputType == Enum.UserInputType.Touch or input.UserInputType == Enum.UserInputType.MouseWheel then
			target = nil
		end
	end
	scroll.InputBegan:Connect(byHand)
	scroll.InputChanged:Connect(byHand)

	buildFeed()
	menu = Motion.Window(layer, frame, {
		Keep = { Toasts = true, [LAYER] = true, [StoreTile.LAYER] = true, [ZONE] = true },
		Size = at.Scale / Motion.ScreenScale(),
	})
end

-- Кадр открытого окна: монеты, пульс, езда ленты, подсветка раздела, раз в секунду — таймер и состав ленты.
local function frameStep(dt: number)
	if not isOpen() or not feed then
		if ticking then
			ticking:Disconnect()
			ticking = nil
		end
		return
	end
	local now = os.clock()
	local C, P = S.CoinSway, S.Ladder.Pulse
	for i, coin in feed.Coins do
		coin.Icon.Rotation = coin.Base + C.Angle * math.sin(now * C.Speed + i)
	end
	if feed.Pulse then
		feed.Pulse.Scale = 1 + P.Amount * (0.5 + 0.5 * math.sin(now * P.Speed))
	end
	if list.Visible then
		local top = list.AbsolutePosition.Y
		if target then
			local gap = target.AbsolutePosition.Y - top
			local before = list.CanvasPosition.Y
			local there = math.abs(gap) <= S.List.Settle
			if not there then
				local move = gap * (1 - math.exp(-S.List.Follow * dt))
				if math.abs(move) < 1 then
					move = math.sign(gap)
				end
				list.CanvasPosition = Vector2.new(0, before + move)
			end
			-- доехала, упёрлась в конец ленты или едет слишком долго
			-- (сразу после открытия окна лента ещё не разложена: стоит на месте и раздел «совпадает» — это не конец)
			local stopped = there or math.abs(list.CanvasPosition.Y - before) < 0.01
			if now - targetSince > (if stopped then S.List.Wait else S.List.Longest) then
				target, restAt = nil, list.CanvasPosition.Y
			end
		elseif restAt and math.abs(list.CanvasPosition.Y - restAt) > S.List.Rest then
			restAt = nil
		elseif not restAt then
			local limit = top + list.AbsoluteSize.Y * S.List.Mark
			local id = ""
			for _, one in feed.Sections do
				if id == "" or one.Head.AbsolutePosition.Y <= limit then
					id = one.Id
				end
			end
			for _, spec in NAV do
				if table.find(spec.Sections, id) then
					light(spec.Id)
				end
			end
		end
		local deal = feed.Weekend
		if deal and seenWeek == 0 then
			local bottom = deal.AbsolutePosition.Y + deal.AbsoluteSize.Y
			if bottom <= top + list.AbsoluteSize.Y and deal.AbsolutePosition.Y >= top then
				local weekend = weekendNow()
				if weekend.active then
					seenWeek = weekend.week
					send("Seen")
					markNew()
				end
			end
		end
	end
	if now - lastSecond >= 1 then
		lastSecond = now
		render()
	end
end

-- Сменился экран (повернули телефон, тянут край окна Roblox): открытый магазин — под новый, когда размер устоялся.
local resizes = 0
local function relayout()
	resizes += 1
	local mine = resizes
	task.delay(RESIZE, function()
		if mine ~= resizes or not isOpen() or measure().Key == (place :: Place).Key then
			return
		end
		local section, odds = active, oddsPage ~= nil
		build()
		menu.Open()
		go(section)
		if odds then
			openOdds()
		end
	end)
end

-- Открыть окно; section — раздел: offers (по умолчанию), booms, traps, passes, coins.
function StoreController.Open(section: string?)
	if player:GetAttribute("Catching") or lovibums.open ~= true then
		return
	end
	if not gui or measure().Key ~= (place :: Place).Key then
		build()
	end
	closeOdds()
	if not isOpen() then
		list.CanvasPosition = Vector2.zero
		menu.Open()
		send("Open")
	end
	render()
	go(section or "offers")
	if not ticking then
		ticking = RunService.RenderStepped:Connect(frameStep)
	end
end

function StoreController.Close()
	if isOpen() then
		menu.Close()
	end
end

function StoreController.Toggle()
	if isOpen() then
		menu.Close()
	else
		StoreController.Open()
	end
end

-- ── Цены и сообщения сервера ─────────────────────────────────────────────────────────────────────────────────

local function askPrice(key: string)
	local product = Store.Products[key]
	local kind = if product.kind == "Pass" then Enum.InfoType.GamePass else Enum.InfoType.Product
	local pause = ASK.First
	for _ = 1, ASK.Tries do
		local ok, info = pcall(function()
			return (MarketplaceService :: any):GetProductInfoAsync(product.id, kind)
		end)
		local price = if ok and type(info) == "table" then info.PriceInRobux else nil
		if type(price) == "number" then
			prices[key] = price
			render()
			StoreTile.Refresh()
			return
		end
		task.wait(pause)
		pause *= 2
	end
end

local function onBought(payload: any)
	if type(payload) ~= "table" or not Store.Products[payload.key] then
		return
	end
	waitingUntil = 0
	local product = Store.Products[payload.key]
	local got = if type(payload.got) == "table" then payload.got else {}
	if isOpen() then
		if #got > 0 then
			celebrate(payload.key, "You got", got)
		else
			celebrate(payload.key, Loc.Msg("Store.Forever", Loc.Name(product.name)), got)
		end
	else -- чек дошёл при закрытом окне
		NotifyController.Show(Loc.Msg("Store.Delivered", Loc.Name(product.name)), "Go")
	end
end

-- Только Studio, проверки без мыши: атрибут игрока DevStoreUi = «open coins», «odds», «back», «buy Omega», «coins Mega»,
-- «scroll 300», «close».
local function devCommand(text: string)
	local words = text:split(" ")
	if words[1] == "open" then
		StoreController.Open(words[2])
	elseif words[1] == "close" then
		StoreController.Close()
	elseif isOpen() then
		if words[1] == "odds" then
			openOdds()
		elseif words[1] == "back" then
			closeOdds()
		elseif words[1] == "buy" and Store.Products[words[2]] then
			buy(words[2])
		elseif words[1] == "coins" then
			buyCoins(words[2])
		elseif words[1] == "scroll" then
			target = nil
			list.CanvasPosition = Vector2.new(0, tonumber(words[2]) or 0)
		end
	end
end

function StoreController.Init()
	Remotes.Get(Remotes.Names.StoreChanged).OnClientEvent:Connect(function(payload)
		if type(payload) == "table" then
			state, stateAt = payload, os.clock()
			StoreTile.SetPasses(state.passes, state.checked == true)
			render()
		end
	end)
	Remotes.Get(Remotes.Names.StoreBought).OnClientEvent:Connect(onBought)
	Remotes.Get(Remotes.Names.LovibumsChanged).OnClientEvent:Connect(function(payload)
		if type(payload) ~= "table" then
			return
		end
		lovibums = payload
		waitingUntil = 0
		if isOpen() and lovibums.open ~= true then
			menu.Close()
			return
		end
		render()
		local asked = coinBuy
		coinBuy = nil
		if asked and isOpen() then
			local more = CatchRules.Stock(lovibums.lovibums, asked.kind) - asked.stock
			if more > 0 then
				celebrate("Coin" .. asked.kind, "You got", { { what = asked.kind, n = more } })
			end
		end
	end)
	player:GetAttributeChangedSignal("Coins"):Connect(function()
		local coins = player:GetAttribute("Coins")
		if type(coins) == "number" then
			lovibums.coins = coins
			render()
		end
	end)
	player:GetAttributeChangedSignal("Strength"):Connect(render)
	player:GetAttributeChangedSignal("Catching"):Connect(function()
		if player:GetAttribute("Catching") then
			StoreController.Close()
		end
	end)
	if not StoreRules.On() then
		return
	end
	local probe = Instance.new("ScreenGui")
	probe.Name = ZONE
	probe.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets
	probe.ResetOnSpawn = false
	probe.Parent = player:WaitForChild("PlayerGui")
	zone = probe
	probe:GetPropertyChangedSignal("AbsoluteSize"):Connect(relayout)
	StoreTile.Init(priceOf, function()
		StoreController.Open("offers")
	end)
	pcall(function()
		GuiService:GetPropertyChangedSignal("TopbarInset"):Connect(function()
			if isOpen() then
				buildNav()
			end
		end)
	end)
	HudLayout.Track(relayout)
	for key, product in Store.Products do
		if product.id ~= 0 then
			task.spawn(askPrice, key)
		end
	end
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("DevStoreUi"):Connect(function()
			local text = player:GetAttribute("DevStoreUi")
			player:SetAttribute("DevStoreUi", nil)
			if type(text) == "string" then
				devCommand(text)
			end
		end)
	end
end

return StoreController
