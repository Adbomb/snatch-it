-- Защита музея и взлом (D37, D46). Покупка — всегда, кроме Судной ночи (D126 п. 6): защита — по цене уровня своего
-- музея (доля цены взлома), отмычка — по уровню музея-цели. Установка и снятие — только в подготовку:
-- ловушка, робот и капкан — в разрешённых зонах пола своего зала (D48-C, Shared/DefenseRules.CheckFreeSpot),
-- усиленная дверь — на входе, лазер — «Вход» или «Галерея» поперёк дорожки; не больше min(уровень, 5), каждого вида по
-- одному. С началом Судной ночи музеи закрываются (D123, closeMuseums): всех чужих живых из зала, хранилища, с лестницы
-- и крыши — за дверь; ноша остаётся в руках, летящих из пушки и занятых поимкой не трогаем. После этого Стальная дверь и
-- её щиты (D126, у музея ×3 — Door.Shield) становятся твёрдыми для всех, кроме хозяина: группа барьера участка, как у
-- двери хранилища (Util/CharacterGroups); взломали или ночь кончилась — деталей нет. Потом раз в
-- GameConfig.Defense.Tick сервер проверяет чужих (воров) у устройств: дверь без взлома не пускает в музей (зал,
-- галереи, лестница и крыша; вора с добычей этого музея не выставляет), ловушка — урон и замедление (вариант в
-- конфиге), капкан — 10 с обездвижен
-- (одноразовый), лазер — урон и тревога владельцу, робот — бьёт воров в радиусе, если видит их (стены здания
-- закрывают) и вор ниже Robot.Top, ломается за Robot.Hits ударов любого вора (D124). Урон всех устройств — доля
-- наибольшего HP вора. Лазер, ловушка и капкан смотрят путь вора за такт с
-- высотой (DefenseRules.CrossedLaser, ZoneHit): бегущий вор не проскакивает их между проверками, перепрыгнувший — не задевает. Подсветка устройства: дежурит — бирюзовая, сработало — красная. Взлом двери — удержание, уроном не прерывается,
-- подсказка — у точки Door.Hack, дверь открыта для всех до конца ночи (D126): есть отмычка уровня двери или выше —
-- «Hack», тихо, HackSeconds, отмычка расходуется; нет — «Break», BreakSeconds, хозяину строка в начале и в конце. Вид
-- и время помнит сервер с начала удержания. Заняты руки, лимит кражи этой ночи потрачен (TheftService.Limit) или музей
-- грабить нельзя — отказ и до удержания, и в его конце: дверь и отмычка целы (D127). Закончить кражу при целой двери
-- нельзя нигде (SetAccessCheck). Устройство защиты списывается при установке (из data.defense.owned) и записывается
-- в data.defense.installed с номером круга Судной ночи: снял в подготовку или вышел до ночи — вернётся
-- (DefenseRules.Settle при входе), отработало ночь — исчезает; купленное и не установленное остаётся. Сервер закрылся в
-- подготовку — вернётся с последней записью профиля (DataService.OnClosing, D127). Ночь стала тихой (D126 п. 12) —
-- поставленное сразу в запас (CallOff).
-- D56: купленное устройство привязано к уровню музея на момент покупки (запас — по уровням, DefenseRules.Add / Take /
-- Stock) и ставится только на музей этого уровня; снятое и не отработавшее возвращается в запас своего уровня покупки.
-- D126 п. 7: запас прежних уровней продаётся по полной цене — при улучшении музея (DataService.UpgradeMuseum) и при
-- входе (OnPlayerLoaded).
-- D143: Bubble Trap и Disco Trap — за Robux, основа — капкан (PvpService.Snare на 5 с с видом). Запас — DataService.Store
-- (traps), место защиты — обычное. Поймала — потрачена, остальные утром, при выходе хозяина и после падения сервера снова в
-- запасе (DefenseRules.SettlePaid).
-- Тексты со вставками — Loc.Msg (D105). Зависит от Loc, MoveGuard (D52), DataService, ItemRegistry, NightService (IsThrowing),
-- PlotService, PvpService, RaidService, TimeService, VaultService (IsInside), Shared/DefenseRules, Shared/GameTime,
-- Shared/MuseumSpace, Shared/NumberFormat, World/Models/Defense,
-- World/ModelBuilder, Util/*, Remotes, GameConfig.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local DefenseRules = require(ReplicatedStorage.Shared.DefenseRules)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local MuseumSpace = require(ReplicatedStorage.Shared.MuseumSpace)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local UITokens = require(ReplicatedStorage.Shared.Config.UITokens)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local MoveGuard = require(Server.Services.MoveGuard)
local NightService = require(Server.Services.NightService)
local PlotService = require(Server.Services.PlotService)
local PvpService = require(Server.Services.PvpService)
local RaidService = require(Server.Services.RaidService)
local TheftService = require(Server.Services.TheftService)
local TimeService = require(Server.Services.TimeService)
local VaultService = require(Server.Services.VaultService)
local CharacterGroups = require(Server.Util.CharacterGroups)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local Prompts = require(Server.Util.Prompts)
local RateLimiter = require(Server.Util.RateLimiter)
local Standing = require(Server.Util.Standing)
local Validate = require(Server.Util.Validate)
local ModelBuilder = require(Server.World.ModelBuilder)
local DefenseModels = require(Server.World.Models.Defense)

local cfg = GameConfig.Defense
local TRANSFER_WINDOW = 0.3 -- запас к такту защиты: перенос сервером «за этот такт»
local FOLDER = "Defense"
local random = Random.new()

type Device = {
	kind: string,
	level: number, -- уровень музея, для которого устройство куплено (D56): в запас возвращается на этот уровень
	spot: any, -- имя фиксированного места или Vector3 (оси участка)
	model: Model,
	at: Vector3, -- центр в осях участка
	hp: number?, -- робот: сколько ударов ещё выдержит
	lastAttack: number?,
	broken: boolean?, -- робот сломан / капкан сработал
	solid: boolean?, -- дверь: твёрдая ли сейчас; nil — музей на ночь ещё не закрыт
}

type Museum = {
	-- до утра здесь всё, что стояло этой ночью: и сломанный робот, и взломанная дверь (цена — DefenseRules.Price по level)
	installed: { [string]: Device },
	hacked: boolean,
	cooldowns: { [string]: number }, -- "<вид>:<UserId>" → os.clock следующего срабатывания
	-- кто взламывает дверь: с какого os.clock и отмычкой какого уровня (nil — ломает без неё)
	hackBegan: { [any]: { at: number, pick: number? } },
	last: { [any]: { at: Vector3, root: BasePart } }, -- где был вор на прошлом такте (оси участка) и каким персонажем:
	-- лазер, ловушка и капкан смотрят весь путь
}

local museums: { [number]: Museum } = {}
local limiter = RateLimiter.new(GameConfig.RateLimits.Storage)

-- одноразовые, держат вора на месте: капкан и ловушки за Robux (D143)
local SNARES = { "Snare", "Bubble", "Disco" }

local HANDS_FULL = "Your hands are full — carry away or sell the monster first"

local DefenseService = {}

local function museumOf(ownerId: number): Museum
	local m = museums[ownerId]
	if not m then
		m = { installed = {}, hacked = false, cooldowns = {}, hackBegan = {}, last = {} }
		museums[ownerId] = m
	end
	return m
end

local function phase(): string
	return GameTime.At(GameTime.Now()).phase
end

local function doomOpen(): boolean
	return GameTime.TheftPhase(GameTime.Now()) == "Open"
end

local function levelOf(player: any): number
	local data = DataService.GetData(player)
	return if data then data.museumLevel or 1 else 1
end

local function toLocal(plot: PlotService.Plot, world: Vector3): Vector3
	return plot.floorOrigin:PointToObjectSpace(world)
end

-- Постаменты, которые стоят на этом уровне музея (места без постамента убраны из мира).
local function showcasesLocal(plot: PlotService.Plot): { Vector3 }
	local list = {}
	for _, showcase in plot.showcases do
		if showcase.Parent then
			table.insert(list, toLocal(plot, showcase.Position))
		end
	end
	return list
end

-- Подсветка устройства (детали Glow): цвет состояния; seconds — вернуть дежурный цвет через столько секунд.
local function glow(device: any, state: string, seconds: number?)
	local color = DefenseModels.States[state]
	if not color or not device.model then
		return
	end
	for _, part in device.model:GetDescendants() do
		if part:IsA("BasePart") and part.Name == "Glow" then
			part.Color = color
		end
	end
	if seconds then
		device.glowToken = (device.glowToken or 0) + 1
		local token = device.glowToken
		task.delay(seconds, function()
			if device.glowToken == token and not device.broken then
				glow(device, "idle")
			end
		end)
	end
end

local function freeDevices(m: Museum, except: string?): { Vector3 }
	local list = {}
	for kind, device in m.installed do
		if kind ~= except and DefenseRules.Placement[kind] == "Free" then
			table.insert(list, device.at)
		end
	end
	return list
end

local function participants(): { any }
	local list = {}
	for _, plot in PlotService.GetPlots() do
		if plot.owner then
			table.insert(list, plot.owner)
		end
	end
	return list
end

-- Почему музей этого хозяина грабить нельзя (RaidService): и дверь ему не ломать — отмычка пропала бы зря.
local function refusal(owner: any): string?
	return RaidService.Refusal(owner, GameTime.DoomEventId(GameTime.Now()))
end

-- Стальная дверь музея игрока (подсказки новичку, D119): закрыта ли, есть ли для неё место (не занято ли другими
-- устройствами — стоящими и запасом, как в CanBuyDefense), запас и цена.
function DefenseService.Door(player: any): { closed: boolean, room: boolean, stock: number, price: number? }
	local m = museums[player.UserId]
	local defense = DataService.Defense(player)
	local level = levelOf(player)
	local stock = if defense then DefenseRules.StockAt(defense.owned, level) else {}
	return {
		closed = m ~= nil and m.installed.Door ~= nil and not m.hacked,
		room = DefenseRules.Taken(if m then m.installed else {}, stock, "Door") < DefenseRules.MaxDevices(cfg, level),
		stock = stock.Door or 0,
		price = DefenseRules.Price(cfg, "Door", level),
	}
end

-- Цена устройств, стоявших у игрока этой ночью (D126 п. 9); сломанный робот и взломанная дверь тоже в счёте.
function DefenseService.NightPrice(player: any): number
	local m = museums[player.UserId]
	return if m then DefenseRules.NightPrice(cfg, m.installed) else 0
end

-- Состояние защиты владельцу (окно «Защита»).
function DefenseService.Sync(player: any)
	local defense = DataService.Defense(player)
	if not defense then
		return
	end
	local m = museumOf(player.UserId)
	local installed = {}
	for kind, device in m.installed do
		installed[kind] = { spot = device.spot, broken = device.broken == true }
	end
	local level = levelOf(player)
	local best = 0
	for number = 1, #cfg.HackPrices do
		best = if (defense.hacks["L" .. number] or 0) > 0 then number else best
	end
	player:SetAttribute("HackLevel", best) -- лучшая отмычка: вид подсказки у чужой двери (MuseumPromptController)
	Remotes.FireClient(Remotes.Names.DefenseChanged, player, {
		owned = DefenseRules.StockAt(defense.owned, level), -- вид → сколько куплено для музея этого уровня (D56)
		hacks = table.clone(defense.hacks),
		installed = installed,
		level = level,
		max = DefenseRules.MaxDevices(cfg, level),
		hacked = m.hacked,
		traps = table.clone((DataService.Store(player) :: any).traps), -- запас ловушек за Robux (D143): вид → штук
	})
end

local function coinsChanged(player: any)
	local data = DataService.GetData(player)
	if data then
		player:SetAttribute("Coins", data.coins)
	end
end

local function folderOf(plot: PlotService.Plot): Folder
	local folder = plot.model:FindFirstChild(FOLDER)
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = FOLDER
		folder.Parent = plot.model
	end
	return folder :: Folder
end

local function robotBar(device: Device)
	local head = device.model:FindFirstChild("Eye")
	if not head then
		return
	end
	local gui = device.model:FindFirstChild("HP", true) :: BillboardGui?
	if not gui then
		local bar = UITokens.Defense.RobotBar
		local g = Instance.new("BillboardGui")
		g.Name = "HP"
		g.Size = UDim2.fromScale(bar.Size.X, bar.Size.Y)
		g.StudsOffset = Vector3.new(0, bar.Lift, 0)
		g.MaxDistance = bar.MaxDistance
		local back = Instance.new("Frame")
		back.Name = "Fond"
		back.Size = UDim2.fromScale(1, 1)
		back.BackgroundColor3 = bar.Back
		back.Parent = g
		local fill = Instance.new("Frame")
		fill.Name = "Barre"
		fill.Size = UDim2.fromScale(1, 1)
		fill.BackgroundColor3 = bar.Fill
		fill.BorderSizePixel = 0
		fill.Parent = back
		g.Parent = head
		gui = g
	end
	local fill = (gui :: BillboardGui):FindFirstChild("Barre", true) :: Frame
	fill.Size = UDim2.fromScale(math.clamp((device.hp or 0) / cfg.Robot.Hits, 0, 1), 1)
end

-- Щиты фасада по бокам ворот (D126): стоят только вместе со Стальной дверью, начало — то же, что у её модели.
local function shields(): { ModelBuilder.Brick }
	local rule, list = (cfg.Door :: any).Shield, {}
	for _, side in if rule then { -1, 1 } else {} do
		local size = Vector3.new(rule.X1 - rule.X0, rule.Top, rule.Thick)
		local at = Vector3.new(side * (rule.X0 + rule.X1) / 2, rule.Top / 2, 0)
		local look = { name = "Shield", transparency = rule.Transparency }
		table.insert(list, ModelBuilder.Brick(size, at, rule.Color, look))
	end
	return list
end

-- Полотно и щиты закрытой двери: твёрдые — для всех, кроме хозяина участка (его группа с барьером не сталкивается).
local function setSolid(door: Device, plot: PlotService.Plot, solid: boolean)
	if door.solid == solid then
		return
	end
	door.solid = solid
	for _, part in door.model:GetChildren() do
		if part:IsA("BasePart") and (part.Name == "Panel" or part.Name == "Shield") then
			part.CollisionGroup = CharacterGroups.VaultBarrier(plot.index)
			part.CanCollide = solid
			part.CanQuery = solid
		end
	end
end

-- Модель устройства в музее. Возвращает центр в осях участка и модель.
local function buildDevice(plot: PlotService.Plot, kind: string, spot: any): (Model, Vector3)
	local bricks, localCFrame, center
	if kind == "Door" then
		bricks = DefenseModels.Door(cfg.Door)
		table.move(shields(), 1, 2, #bricks + 1, bricks)
		center = Vector3.new(0, 0, cfg.Door.At.Z)
		localCFrame = CFrame.new(center)
	elseif kind == "Laser" then
		local laser = cfg.Lasers[spot]
		bricks = DefenseModels.Laser(laser.x1 - laser.x0, laser.y, cfg.Laser.Beam)
		center = Vector3.new((laser.x0 + laser.x1) / 2, 0, laser.z)
		localCFrame = CFrame.new(center)
	else
		bricks = (DefenseModels :: any)[kind](DefenseRules.ModelScale(cfg, kind))
		center = Vector3.new(spot.X, 0, spot.Z)
		-- робот смотрит на вход (−Z участка)
		localCFrame = CFrame.new(center)
	end
	local model = ModelBuilder.Build("Defense_" .. kind, bricks, { collide = false, shadow = false })
	ModelBuilder.Place(model, plot.floorOrigin * localCFrame, folderOf(plot))
	glow({ model = model }, "idle")
	return model, center
end

local function removeDevice(m: Museum, kind: string)
	local device = m.installed[kind]
	if device then
		device.model:Destroy()
		m.installed[kind] = nil
	end
end

-- Точка в осях участка — внутри музея (за дверью ворот, оба этажа) — общая проверка пространства музея
-- (Shared/MuseumSpace, её же берут кражи, D52).
local insideHall = MuseumSpace.InsideLocal

-- Точка за дверью, куда выставить чужого, лицом к музею: GameConfig.Defense.DoorEject со случайным сдвигом по x — не в
-- стене, не в тумбе и не в другом игроке (Eject).
local function outside(plot: PlotService.Plot, player: any): CFrame
	local rule, others = cfg.Eject, {}
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.RespectCanCollide = true
	params.MaxParts = 1
	params:AddToFilter(player.Character)
	for _, other in participants() do
		local root = Validate.GetLiveRoot(other)
		if root and other ~= player then
			params:AddToFilter(other.Character)
			table.insert(others, root.Position)
		end
	end
	local base = plot.floorOrigin
		* CFrame.new(cfg.Door.At.X + cfg.DoorEject.X, cfg.DoorEject.Y, cfg.Door.At.Z + cfg.DoorEject.Z)
		* CFrame.Angles(0, math.pi, 0)
	local best, most = base, -1
	for _ = 1, rule.Tries do
		local at = base * CFrame.new(random:NextNumber(-rule.Spread, rule.Spread), 0, 0)
		local gap = rule.Apart
		for _, position in others do
			gap = math.min(gap, (position - at.Position).Magnitude)
		end
		if gap > most and #workspace:GetPartBoundsInBox(at, rule.Body, params) == 0 then
			best, most = at, gap
			if gap >= rule.Apart then
				break
			end
		end
	end
	return best
end

-- Судная ночь началась: музеи закрываются (D123) — чужие живые из зала, хранилища, с лестницы и крыши оказываются за
-- дверью. Летящего из пушки ведёт сервер, занятый поимкой смотрит показ — их не трогаем. Дверь становится твёрдой только
-- после этого, иначе гостя заперло бы внутри.
local function closeMuseums()
	for _, plot in PlotService.GetPlots() do
		for _, player in participants() do
			local root = Validate.GetLiveRoot(player)
			if
				player == plot.owner
				or not root
				or player:GetAttribute("InFlight")
				or player:GetAttribute("Catching")
				or MoveGuard.IsGuided(player)
				or (NightService.IsThrowing ~= nil and NightService.IsThrowing(player))
			then
				continue
			end
			local at = toLocal(plot, root.Position)
			if MuseumSpace.WithinLocal(at) or VaultService.IsInside(at) then
				MoveGuard.Teleport(player, outside(plot, player)) -- перенос сервером (D52)
				Notify.Send(player, "Raid Night! Visitors are out — sneak back in to snatch", "Stop")
			end
		end
		local m = plot.owner and museums[plot.owner.UserId]
		if m and m.installed.Door then
			setSolid(m.installed.Door, plot, true)
		end
	end
end

-- Робот видит вора: между корпусом и вором нет стен и тумб здания своего участка.
local function robotSees(plot: PlotService.Plot, from: Vector3, root: BasePart): boolean
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local list: { Instance } = {}
	for _, name in { "Building", "Showcases" } do
		local folder = plot.model:FindFirstChild(name)
		if folder then
			table.insert(list, folder)
		end
	end
	params.FilterDescendantsInstances = list
	return workspace:Raycast(from, root.Position - from, params) == nil
end

local function ready(m: Museum, key: string, seconds: number): boolean
	local now = os.clock()
	if (m.cooldowns[key] or 0) > now then
		return false
	end
	m.cooldowns[key] = now + seconds
	return true
end

local function nearDoor(thief: any, plot: PlotService.Plot): boolean
	local root = Validate.GetLiveRoot(thief)
	return root ~= nil and (root.Position - plot.floorOrigin * cfg.Door.Hack).Magnitude <= cfg.HackDistance
end

-- Уровень самой слабой отмычки, которая откроет дверь музея уровня need; nil — такой нет.
local function lockpick(defense: any, need: number): number?
	for level = need, #cfg.HackPrices do
		if (defense.hacks["L" .. level] or 0) > 0 then
			return level
		end
	end
	return nil
end

-- Почему вору взлом ничего не даст: заняты руки, лимиты кражи этой ночи, музей, который грабить нельзя (RaidService).
-- nil — можно. Спрашивают и начало удержания, и его конец: за это время ответ мог измениться (D127).
local function hackRefusal(thief: any, owner: any): Loc.Text?
	if ItemRegistry.GetCarriedBy(thief) then
		return HANDS_FULL
	end
	return TheftService.Limit(thief, owner) or refusal(owner)
end

-- Взлом двери: удержание «Hack» (с отмычкой) или «Break» (без неё). Начало засчитывается только по правилам: Судная
-- ночь, чужая закрытая дверь, взломщик рядом и не оглушён (иначе «начать заранее и сразу завершить» обошло бы удержание
-- у двери). Отказы, из-за которых держать незачем (hackRefusal), — сразу. Вид решается здесь и до конца удержания не
-- меняется; отмычку списывает hackComplete.
local function hackBegin(thief: any, owner: any, plot: PlotService.Plot)
	local m = museumOf(owner.UserId)
	m.hackBegan[thief] = nil
	if
		thief == owner
		or not doomOpen()
		or not m.installed.Door
		or m.hacked
		or thief:GetAttribute("Knocked")
		or not nearDoor(thief, plot)
	then
		return
	end
	local reason = hackRefusal(thief, owner)
	if reason then
		Notify.Send(thief, reason, "Stop")
		return
	end
	local defense = DataService.Defense(thief)
	if not defense then
		return
	end
	local pick = lockpick(defense, levelOf(owner))
	m.hackBegan[thief] = { at = os.clock(), pick = pick }
	PvpService.Unprotect(thief) -- начал взлом — защиты после нокаута больше нет (D126)
	if not pick and ready(m, "Break", cfg.BreakNotice) then
		Notify.Send(owner, "Someone is breaking your door!", "Stop") -- отмычка — тихая
	end
end

local function hackEnd(thief: any, owner: any)
	local m = museums[owner.UserId] -- не создавать: владелец мог уже выйти (отмена приходит с задержкой)
	if m then
		m.hackBegan[thief] = nil
	end
end

local function hackComplete(thief: any, owner: any, plot: PlotService.Plot)
	local m = museumOf(owner.UserId)
	local began = m.hackBegan[thief]
	m.hackBegan[thief] = nil
	local door = m.installed.Door
	if not door or m.hacked or thief == owner or not doomOpen() or thief:GetAttribute("Knocked") then
		return
	end
	if not began then
		return -- без удержания (подделанный Triggered) взлом не засчитывается
	end
	local need = if began.pick
		then cfg.HackSeconds - GameConfig.Theft.HoldTolerance
		else cfg.BreakSeconds - cfg.BreakTolerance
	if os.clock() - began.at < need then
		Notify.Send(thief, "Break-in failed — try again", "Stop")
		return
	end
	if not nearDoor(thief, plot) then
		return
	end
	local reason = hackRefusal(thief, owner)
	if reason then -- дверь и отмычка целы
		Notify.Send(thief, reason, "Stop")
		return
	end
	local defense = DataService.Defense(thief)
	if not defense then
		return
	end
	local key = began.pick and "L" .. began.pick
	if key and (defense.hacks[key] or 0) > 0 then
		defense.hacks[key] -= 1
	end
	m.hacked = true
	door.model:Destroy() -- полотно, щиты и подсказка; запись installed.Door — до утра
	RaidService.Changed()
	DataService.RequestSave(thief)
	DefenseService.Sync(thief)
	DefenseService.Sync(owner)
	Notify.Send(thief, "Door broken — it stays open until morning", "Go")
	if not began.pick then
		Notify.Send(owner, "Someone broke your door!", "Stop") -- отмычка — тихая до конца
	end
end

local function addDoorPrompt(device: Device, owner: any, plot: PlotService.Plot)
	local panel = device.model:FindFirstChild("Panel")
	if not panel or not panel:IsA("BasePart") then
		return
	end
	-- у высокой двери точка взлома далеко от середины полотна: подсказка — в ней
	local holder: any = panel
	local offset = DefenseModels.PromptOffset(cfg.Door)
	if offset then
		local point = Instance.new("Attachment")
		point.Name = "HackPoint"
		point.Position = offset
		point.Parent = panel
		holder = point
	end
	local prompt = Prompts.Create(holder, "Hack", "Steel Door", cfg.HackDistance - 2)
	prompt.HoldDuration = cfg.BreakSeconds -- с отмычкой — «Hack» и HackSeconds: ставит клиент, у каждого своё
	Prompts.BindHold(prompt, function(player)
		hackBegin(player, owner, plot)
	end, function(player)
		hackEnd(player, owner)
	end, function(player)
		hackComplete(player, owner, plot)
	end, function(player)
		return nearDoor(player, plot)
	end)
end

local function install(player: any, kind: any, spot: any)
	local plot = PlotService.GetPlotOf(player)
	local defense = DataService.Defense(player)
	if not plot or not defense or not DefenseRules.IsType(kind) then
		return
	end
	local m = museumOf(player.UserId)
	local level = levelOf(player)
	local traps = if DefenseRules.IsPaid(kind) then (DataService.Store(player) :: any).traps else nil -- D143
	local reason = DefenseRules.CanInstall(
		cfg,
		kind,
		phase(),
		level,
		m.installed,
		-- только купленные для музея этого уровня (D56); ловушки за Robux — для любого
		if traps then traps[kind] or 0 else DefenseRules.Stock(defense.owned, kind, level),
		DefenseRules.OtherStock(defense.owned, kind, level)
	)
	if not reason then
		if DefenseRules.Placement[kind] == "Free" then
			if typeof(spot) ~= "Vector3" then
				reason = "Pick a spot on the floor"
			else
				reason = DefenseRules.CheckFreeSpot(
					cfg,
					spot,
					showcasesLocal(plot),
					toLocal(plot, plot.chest.Position),
					freeDevices(m, kind)
				)
			end
		else
			local spots = DefenseRules.FixedSpots(cfg, kind) or {}
			if type(spot) ~= "string" or not table.find(spots, spot) then
				reason = "This device goes only on a marked spot"
			end
		end
	end
	if reason then
		Notify.Send(player, reason, "Stop")
		return
	end
	local model, center = buildDevice(plot, kind, spot)
	-- списание из запаса своего уровня (D56) — в том же кадре, что и проверка CanInstall выше (между ними нет yield)
	if traps then
		traps[kind] = if traps[kind] > 1 then traps[kind] - 1 else nil
	elseif not DefenseRules.Take(defense.owned, kind, level) then
		model:Destroy()
		return
	end
	local device: Device = { kind = kind, level = level, spot = spot, model = model, at = center }
	if kind == "Robot" then
		device.hp = cfg.Robot.Hits
		robotBar(device)
	elseif kind == "Door" then
		addDoorPrompt(device, player, plot)
	end
	m.installed[kind] = device
	-- ночь этого круга (подготовка — его последний день); level — в запас какого уровня вернуть, если ночь не наступит
	defense.installed[kind] = { cycle = GameTime.At(GameTime.Now()).cycle, level = level }
	DataService.RequestSave(player)
	DefenseService.Sync(player)
	Notify.Send(player, Loc.Msg("Defense.Placed", Loc.Name(DefenseRules.Names[kind])), "Go")
end

local function tryAction(player: any, action: any, a: any, b: any)
	if not limiter:Allow(player) then
		return
	end
	if player:GetAttribute("Tutorial") ~= nil then
		Notify.Send(player, "Defense opens after the tutorial", "Stop") -- D55
		return
	end
	local data = DataService.GetData(player)
	local defense = DataService.Defense(player)
	if not data or not defense then
		return
	end
	if action == "BuyDefense" then
		local level = levelOf(player)
		local own = museumOf(player.UserId).installed
		local stock = DefenseRules.StockAt(defense.owned, level)
		local have = DefenseRules.IsType(a) and (own[a] ~= nil or stock[a] ~= nil)
		local taken = DefenseRules.Taken(own, stock)
		local reason = DefenseRules.CanBuyDefense(cfg, a, phase(), data.coins, level, taken, have)
		if reason then
			Notify.Send(player, reason, "Stop")
			return
		end
		local price = DefenseRules.Price(cfg, a, level) :: number
		if not DataService.Spend(player, price) then
			return
		end
		DefenseRules.Add(defense.owned, a, level, 1) -- D56: устройство привязано к уровню музея на момент покупки
		coinsChanged(player)
		DataService.RequestSave(player)
		DefenseService.Sync(player)
		Notify.Send(player, Loc.Msg("Defense.Bought", Loc.Name(DefenseRules.Names[a])), "Go")
	elseif action == "BuyHack" then
		local reason = DefenseRules.CanBuyHack(cfg, a, phase(), data.coins)
		if reason then
			Notify.Send(player, reason, "Stop")
			return
		end
		if not DataService.Spend(player, DefenseRules.LockpickPrice(cfg, a)) then
			return
		end
		local key = "L" .. a
		defense.hacks[key] = (defense.hacks[key] or 0) + 1
		coinsChanged(player)
		DataService.RequestSave(player)
		DefenseService.Sync(player)
		Notify.Send(player, Loc.Msg("Defense.BoughtLockpick", a), "Go")
	elseif action == "Install" then
		install(player, a, b)
	elseif action == "Remove" then
		if phase() ~= "Preparation" or not DefenseRules.IsType(a) then
			Notify.Send(player, "You can remove defenses only during Prep Time", "Stop")
			return
		end
		local m = museumOf(player.UserId)
		local device = m.installed[a]
		if device then
			-- в запас своего уровня покупки (D56): по записи профиля, а без неё — по самому устройству
			local entry = defense.installed[a]
			local level = if type(entry) == "table" then entry.level else device.level
			removeDevice(m, a)
			if DefenseRules.IsPaid(a) then
				local traps = (DataService.Store(player) :: any).traps
				traps[a] = (traps[a] or 0) + 1
			else
				DefenseRules.Add(defense.owned, a, level, 1)
			end
			defense.installed[a] = nil
			DataService.RequestSave(player)
		end
		DefenseService.Sync(player)
	end
end

-- До какой высоты корня ловушка достаёт вора: у высокого аватара корень стоящего выше обычного — порог на столько же
-- выше, иначе такой вор ходит по ловушкам; сколько надо подпрыгнуть, для всех одинаково.
local function trapHeight(root: BasePart, humanoid: Humanoid): number
	return cfg.TrapHeight + math.max(0, Standing.Height(root, humanoid) - cfg.StandHeight)
end

-- Капкан или ловушка за Robux (kind) поймали вора на пути from → at не выше top: одноразовые — тратятся, только если
-- поймали.
local function snareWith(m: Museum, kind: string, owner: any, thief: any, from: Vector3?, at: Vector3, top: number)
	local device, rule = m.installed[kind], (cfg :: any)[kind]
	if
		not device
		or device.broken
		or not DefenseRules.ZoneHit(device.at, rule.Radius, top, from, at)
		or not PvpService.Snare(thief, rule.Seconds, if DefenseRules.IsPaid(kind) then kind else nil)
	then
		return
	end
	device.broken = true
	local function spent()
		glow(device, "broken")
		for _, part in device.model:GetDescendants() do
			if part:IsA("BasePart") then
				part.Transparency = 0.6
			end
		end
		if DefenseRules.IsPaid(kind) then
			device.model:SetAttribute("Used", true) -- огни гаснут (SnareFxController)
		end
	end
	if kind == "Disco" then
		task.delay(rule.Seconds, spent) -- пол горит, пока вор на нём танцует
	else
		spent()
	end
	if DefenseRules.IsPaid(kind) then
		local defense = DataService.Defense(owner)
		local entry = defense and defense.installed[kind]
		if entry then
			entry.used = true -- потрачена: утром и при выходе хозяина в запас не вернётся
			DataService.RequestSave(owner)
		end
	end
	Notify.Send(owner, Loc.Msg("Defense.TrapCaught", thief.Name), "Go")
end

-- Один такт защиты всех музеев (Судная ночь).
local function tick()
	-- фазу объявляет TimeService: до закрытия музеев (closeMuseums) устройства никого не трогают
	if not doomOpen() or TimeService.Current().phase ~= "DoomNight" then
		return
	end
	local players = participants()
	for _, plot in PlotService.GetPlots() do
		local owner = plot.owner
		local m = owner and museums[owner.UserId]
		if owner and m and next(m.installed) then
			local door = if m.hacked then nil else m.installed.Door
			local letOut = false -- вор с добычей этого музея внутри или в проёме: дверь его не выставляет, но и не запирает
			for _, thief in players do
				if m.hackBegan[thief] and not nearDoor(thief, plot) then
					m.hackBegan[thief] = nil -- отошёл или погиб, а клиент промолчал: удержание — заново
				end
				local root, humanoid = Validate.GetLiveRoot(thief)
				if
					thief == owner
					or not root
					or not humanoid
					or humanoid.Health <= 0
					or thief:GetAttribute("Knocked")
				then
					-- нокаут, смерть, нет персонажа: путь отсюда до точки после подъёма или возрождения — не бег (D52)
					m.last[thief] = nil
				else
					local at = toLocal(plot, root.Position)
					local id = tostring(thief.UserId)
					local inside = insideHall(at)
					-- путь за такт: бегущий вор проходит луч и ловушку между проверками; дальний скачок — перенос, только
					-- если переносил сервер (D52: иначе это прыжок или телепорт через устройство — путь проверяется)
					local last = m.last[thief]
					local from = if last and last.root == root then last.at else nil -- новый персонаж — без пути
					if
						from
						and (at - from).Magnitude > cfg.TrackStep
						and MoveGuard.TransferredWithin(thief, cfg.Tick + TRANSFER_WINDOW)
					then
						from = nil
					end
					m.last[thief] = { at = at, root = root }
					-- отброс от устройства — к выходу (источник чуть глубже в зале)
					local push = plot.floorOrigin * (at + Vector3.new(0, 0, cfg.PushDepth))
					-- вора с добычей этого музея дверь не выставляет (D123); кто ещё держит «Украсть» — без добычи
					local theft = TheftService.Current(thief)
					local loaded = theft ~= nil and theft.owner == owner.UserId and theft.stage ~= "Lifting"
					letOut = letOut or (loaded and MuseumSpace.WithinLocal(at + Vector3.new(0, 0, cfg.PushDepth)))
					if door and MuseumSpace.WithinLocal(at) and not loaded then
						MoveGuard.Teleport(thief, outside(plot, thief)) -- выброс у двери — перенос сервером (D52)
						if ready(m, "Door:" .. id, cfg.NoticeCooldown) then
							-- музей, который грабить нельзя, и взломом не открыть
							Notify.Send(thief, refusal(owner) or "Steel Door: break it open first", "Stop")
						end
						m.last[thief] = nil -- перенос: путь от зала до улицы — не бег через лазер
						continue -- выставлен наружу: остальные устройства его уже не видят
					end
					if PvpService.IsProtected(thief) then
						m.last[thief] = nil -- защищённого устройства не видят (D126), и путь под защитой — не в счёт
						continue
					end
					local trap, top = m.installed.Trap, trapHeight(root, humanoid)
					if trap and inside and DefenseRules.ZoneHit(trap.at, cfg.Trap.Radius, top, from, at) then
						if ready(m, "Trap:" .. id, cfg.Trap.Cooldown) then
							glow(trap, "active", 1)
							PvpService.DamagePlayer(thief, cfg.Trap.Damage, push)
							if cfg.Trap.Effect == "Slow" then
								PvpService.Slow(thief, cfg.Trap.Slow, cfg.Trap.SlowSeconds)
							elseif cfg.Trap.Effect == "Stun" then
								PvpService.Snare(thief, cfg.Trap.StunSeconds)
							end
						end
					end
					for _, kind in if inside then SNARES else {} do
						snareWith(m, kind, owner, thief, from, at, top)
					end
					local laser = m.installed.Laser
					if laser then
						local beam = cfg.Lasers[laser.spot]
						if
							beam
							and DefenseRules.CrossedLaser(cfg, beam, from, at, beam.y + cfg.LaserHeight)
							and ready(m, "Laser:" .. id, cfg.Laser.Cooldown)
						then
							glow(laser, "active", 1)
							-- тревога — до удара: сбил вора с добычей — последней придёт «You saved your monster!»
							Notify.Send(owner, Loc.Msg("Defense.LaserAlarm", thief.Name), "Stop")
							PvpService.DamagePlayer(thief, cfg.Laser.Damage, push)
						end
					end
					local robot = m.installed.Robot
					if
						robot
						and not robot.broken
						and inside
						and DefenseRules.InRobot(cfg, robot.at, at)
						and robotSees(plot, robot.model:GetPivot().Position + Vector3.new(0, cfg.RobotAim, 0), root)
					then
						local now = os.clock()
						if now - (robot.lastAttack or 0) >= cfg.Robot.Interval then
							robot.lastAttack = now
							local pivot = robot.model:GetPivot()
							robot.model:PivotTo(
								CFrame.lookAt(
									pivot.Position,
									Vector3.new(root.Position.X, pivot.Position.Y, root.Position.Z)
								)
							)
							glow(robot, "attack", cfg.Robot.Interval * 0.6)
							PvpService.DamagePlayer(thief, cfg.Robot.Damage, pivot.Position)
						end
					end
				end
			end
			if door and door.solid ~= nil then
				setSolid(door, plot, not letOut)
			end
		end
	end
end

-- Судная ночь закончилась: установленное исчезает (списано при установке), купленное остаётся (D37).
local function endNight()
	for ownerId, m in museums do
		local owner = nil
		for _, player in participants() do
			if player.UserId == ownerId then
				owner = player
			end
		end
		local defense = owner and DataService.Defense(owner)
		if defense and type(defense.installed) == "table" and next(defense.installed) then
			DefenseRules.SettlePaid(defense.installed, (DataService.Store(owner) :: any).traps) -- D143
			defense.installed = {} -- отработали ночь (списаны при установке)
			DataService.RequestSave(owner)
		end
		for kind in m.installed do
			removeDevice(m, kind)
		end
		m.hacked = false
		table.clear(m.cooldowns)
		table.clear(m.hackBegan)
		table.clear(m.last)
		if owner then
			DefenseService.Sync(owner)
		end
	end
end

-- Начало Судной ночи круга cycle (общее время).
local function nightStart(cycle: number): number
	local t = GameConfig.Time
	return t.Epoch + (cycle + 1) * GameTime.CycleLength() - t.DoomNightLength
end

-- Вход: устройства, поставленные к ещё не прошедшей ночи (вышел или упал сервер до неё), — снова в запасе; запас
-- прежних уровней музея (профили, где музей улучшен до D126 п. 7) — продан: деньги и очистка в одном кадре.
function DefenseService.OnPlayerLoaded(player: any)
	local defense = DataService.Defense(player)
	if not defense then
		return
	end
	local level = levelOf(player)
	local returned = DefenseRules.SettlePaid(defense.installed, (DataService.Store(player) :: any).traps)
	returned += DefenseRules.Settle(defense, GameTime.Now(), nightStart, level)
	local sold, removed = DefenseRules.SellOther(cfg, defense.owned, level)
	if sold > 0 then
		DataService.AddCoins(player, sold)
		coinsChanged(player)
		-- после остальных уведомлений входа (PlayerSession.Join): на телефоне видно только последнее
		task.defer(Notify.Send, player, Loc.Msg("Defense.OldSold", NumberFormat.Short(sold)), "Go")
	end
	if returned + removed > 0 then
		DataService.RequestSave(player)
	end
end

-- Модели устройств игрока убираются; now — поставленное к ночи, которая в этот момент ещё не наступила, снова в запасе.
local function takeDown(player: any, now: number?)
	local defense = DataService.Defense(player)
	if defense then
		DefenseRules.SettlePaid(defense.installed, (DataService.Store(player) :: any).traps) -- и посреди ночи (D143)
	end
	if defense and now then
		DefenseRules.Settle(defense, now, nightStart, levelOf(player))
	end
	local m = museums[player.UserId]
	if m then
		for kind in m.installed do
			removeDevice(m, kind)
		end
		museums[player.UserId] = nil
	end
end

-- Игрок вышел: поставленное к ещё не прошедшей ночи — снова в запасе, в Судную ночь — отработало.
function DefenseService.OnPlayerLeaving(player: any)
	takeDown(player, if doomOpen() then nil else GameTime.Now())
end

-- Судной ночи не будет (тихая, D126 п. 12): поставленное у всех — снова в запасе.
function DefenseService.CallOff()
	for _, owner in participants() do
		local m = museums[owner.UserId]
		if m and next(m.installed) then
			takeDown(owner, -math.huge)
			DataService.RequestSave(owner)
			DefenseService.Sync(owner)
		end
	end
end

function DefenseService.Init()
	-- копия усиленной двери для клиента (D119: картинка на карточке Судной ночи и дверь учебной ночи): сами модели —
	-- только на сервере
	local props = Instance.new("Folder")
	props.Name = "RaidProps"
	ModelBuilder.Build("Door", DefenseModels.Door(cfg.Door), { collide = false, shadow = false }).Parent = props
	props.Parent = ReplicatedStorage
	Remotes.Get(Remotes.Names.DefenseAction).OnServerEvent:Connect(tryAction)
	-- Остановка сервера: профиль закрывается раньше, чем приходит выход игрока, — поставленное к ещё не прошедшей ночи
	-- вернуть в запас сейчас (D127); второй вызов, от PlayerSession.Leave, ничего не находит.
	local before = DataService.OnClosing -- ноша игрока (InventoryService.Init)
	DataService.OnClosing = function(player)
		if before then
			before(player)
		end
		DefenseService.OnPlayerLeaving(player)
	end
	-- Закрытая усиленная дверь: начать кражу можно только изнутри музея (снаружи — через проём — нельзя). На крышу (D112)
	-- ведёт лестница изнутри: кто на крыше — тот внутри. Закончить нельзя нигде (D127): такт двери выставляет чужого за
	-- доли секунды, и достоять удержание внутри может только подделанный клиент.
	TheftService.SetAccessCheck(function(thief, owner, plot, finishing)
		local m = museums[owner.UserId]
		if not m or not m.installed.Door or m.hacked then
			return nil
		end
		local root = Validate.GetLiveRoot(thief)
		local outdoors = root ~= nil and not MuseumSpace.WithinLocal(toLocal(plot, root.Position))
		return if finishing or outdoors then "Steel Door: break it open first" else nil
	end)
	TimeService.OnPhaseChanged(function(state, previous)
		if previous and previous.phase == "DoomNight" and state.phase ~= "DoomNight" then
			endNight()
		elseif previous and state.phase == "DoomNight" then
			closeMuseums()
		end
	end)
	-- Нокаут стирает начатый взлом во всех музеях (D126): иначе, поднявшись, вор закончил бы его лёжа.
	PvpService.OnKnocked(function(player)
		for _, m in museums do
			m.hackBegan[player] = nil
		end
	end)
	-- Робот — цель для ударов воров (D37: вор может его уничтожить до конца ночи); каждый удар — один, сила не важна.
	PvpService.AddTargetProvider(function(attacker)
		local list = {}
		for _, plot in PlotService.GetPlots() do
			local owner = plot.owner
			local m = owner and museums[owner.UserId]
			local robot = m and m.installed.Robot
			if robot and owner ~= attacker and not robot.broken then
				table.insert(list, {
					position = robot.model:GetPivot().Position + Vector3.new(0, cfg.RobotAim, 0),
					onHit = function()
						robot.hp = (robot.hp or 0) - 1
						robotBar(robot)
						if robot.hp <= 0 then
							robot.broken = true
							robot.model:Destroy()
							Notify.Send(owner, "Your Robo-Guard got broken", "Stop")
							Notify.Send(attacker, "Robo-Guard broken", "Go")
						end
					end,
				})
			end
		end
		return list
	end)
	task.spawn(function()
		while true do
			task.wait(cfg.Tick)
			local ok, err = pcall(tick)
			if not ok then
				Log.Warn("DefenseService", "такт защиты: " .. tostring(err))
			end
		end
	end)
end

-- Для серверных тестов: те же функции, что у RemoteEvent и подсказки.
DefenseService.Handlers = {
	Action = tryAction,
	Tick = tick,
	EndNight = endNight,
	HackBegin = hackBegin,
	HackComplete = hackComplete,
	Museum = museumOf,
}

return DefenseService
