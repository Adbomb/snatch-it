-- Музей игрока: подсказка «Выставить» на витринах, запись экспоната в профиль, восстановление при входе.
-- «Повернуть» и «Переставить» (D104) — из окна «Инвентарь» откуда угодно: InventoryService вызывает Rotate / Move по
-- uid. Свои экспонаты с витрины в руки не берутся (D2). Подсказки в чужом музее прячет клиент,
-- но каждый обработчик на сервере сам проверяет владельца, состояние и (у подсказок) расстояние.
-- Над экспонатом — его доход «+X/сек» (IncomeService.Label). Правило фаз D46 (ExhibitsUnlocked): в подготовку, Судную
-- ночь и 10 с доставки выставлять и переставлять нельзя, поворот — можно.
-- Места крыши (D112, номера 21–24, Shared/RoofSlots) — только для Легендарных новых видов: ставятся и снимаются из
-- окна «Инвентарь», смотрят на площадь (поворота нет), переставляются между собой; стоят в plot.roofExhibits. На 22–24
-- ставят и из рук, стоя на крыше (D125).
-- Музей с тумбой у входа (D117, D118): место 21 без замка экспонатов стоит на ней, под замком — на крыше (RoofSlots.Place).
-- Замок снимается посреди дня, без смены фазы, поэтому места сверяет такт Time.TickSeconds (и OnPhaseChanged сразу).
-- Из рук Легендарный встаёт на место 21 у тумбы, пока нет замка («Смысл игры», ч. 4; D124): подсказка — на точке Edge
-- детали PlinthSpot, расстояние — от края тумбы (NearSlot). «Replace» с рук на занятом месте — InventoryService.
-- Каменная статуя тумбы спрятана, только пока на ней живой экспонат (RefreshPlinth). Профиль и доход от этого не меняются.
-- Место под особь — тумба или загон (D123, Shared/PenRules): PlaceExhibit ставит форму и монстра в центр, EmptyPlace —
-- снова пустая тумба; оба выводят людей из новой тумбы (Util/PedestalRoom). По загону монстр гуляет только у клиента.
-- Переехал — строка хозяину (D123): вечером «на крыше», утром «снова у входа»; при входе в игру переезда нет.
-- Тексты со вставками — Loc.Msg (D105). Зависит от Loc, ItemRegistry, CarryService, DataService, IncomeService, PlotService,
-- RoofAccessService (подписи плит крыши), TimeService, World/Models/MuseumB, Shared/GameTime, Shared/MuseumSpace,
-- Shared/RoofSlots, Util/*, Config.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local HatchRules = require(ReplicatedStorage.Shared.HatchRules)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MuseumSpace = require(ReplicatedStorage.Shared.MuseumSpace)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local RoofSlots = require(ReplicatedStorage.Shared.RoofSlots)
local CarryService = require(ServerScriptService.Server.Services.CarryService)
local DataService = require(ServerScriptService.Server.Services.DataService)
local ItemRegistry = require(ServerScriptService.Server.Services.ItemRegistry)
local IncomeService = require(ServerScriptService.Server.Services.IncomeService)
local PlotService = require(ServerScriptService.Server.Services.PlotService)
local RoofAccessService = require(ServerScriptService.Server.Services.RoofAccessService)
local TimeService = require(ServerScriptService.Server.Services.TimeService)
local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
local Log = require(ServerScriptService.Server.Util.Log)
local Notify = require(ServerScriptService.Server.Util.Notify)
local PartBuilder = require(ServerScriptService.Server.Util.PartBuilder)
local PedestalRoom = require(ServerScriptService.Server.Util.PedestalRoom)
local Prompts = require(ServerScriptService.Server.Util.Prompts)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Loc = require(ReplicatedStorage.Shared.Loc)
local RateLimiter = require(ServerScriptService.Server.Util.RateLimiter)
local Validate = require(ServerScriptService.Server.Util.Validate)
local MuseumB = require(ServerScriptService.Server.World.Models.MuseumB)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)

local displayLimiter = RateLimiter.new(GameConfig.RateLimits.Display)
local moveLimiter = RateLimiter.new(GameConfig.RateLimits.Move)
local rotateLimiter = RateLimiter.new(GameConfig.RateLimits.Rotate)

local MuseumService = {}

local function slotCount(museumLevel: number): number
	return GameConfig.Museum.SlotsByLevel[museumLevel] or GameConfig.Museum.SlotsByLevel[1]
end

-- Сколько витрин у игрока сейчас (0 — профиль не загружен).
function MuseumService.SlotCount(player: Player): number
	local data = DataService.GetData(player)
	return if data then slotCount(data.museumLevel) else 0
end

-- Номер витрины пришёл от клиента: целое число в пределах музея игрока или место крыши (открыты всегда, D112).
function MuseumService.IsValidSlot(player: Player, slot: any): boolean
	if RoofSlots.Is(slot) then
		return DataService.GetData(player) ~= nil
	end
	return type(slot) == "number" and slot == math.floor(slot) and slot >= 1 and slot <= MuseumService.SlotCount(player)
end

-- Есть ли у игрока витрина, свободная и в реестре, и в профиле.
function MuseumService.HasFreeSlot(player: Player): boolean
	for slot = 1, MuseumService.SlotCount(player) do
		if not ItemRegistry.GetSlotItem(player.UserId, slot) and DataService.IsSlotFree(player, slot) then
			return true
		end
	end
	return false
end

-- Деталь места slot: тумба музея или невидимая точка места крыши (D112) — у неё атрибут Occupied и подсказка «Украсть».
function MuseumService.Holder(plot: PlotService.Plot, slot: number): BasePart
	return plot.showcases[slot] or plot.roofSpots[slot]
end

local PLINTH = RoofSlots.Slot(1) -- место 21: у музея с тумбой без замка стоит на ней

-- Стоит ли место slot сейчас на тумбе у входа (тексты и место на крыше — RoofSlots.AtPlinth, Place).
function MuseumService.AtPlinth(slot: number): boolean
	return RoofSlots.AtPlinth(slot, GameTime.ExhibitLock(GameTime.Now()) ~= nil)
end

-- Точка подсказок «Display» и «Replace» у тумбы входа (Init); nil — тумбы нет. Клиент держит её у ближайшего к игроку
-- края, сервер расстояние меряет сам.
function MuseumService.PlinthSpot(plot: PlotService.Plot): Attachment?
	local box = plot.model:FindFirstChild("PlinthSpot")
	return box and box:FindFirstChild("Edge") :: Attachment?
end

-- Стоит ли игрок у места slot: у постамента — DisplayDistance от середины (широкий — дальше на Reach), у тумбы входа —
-- PlinthDistance от её края и только без замка; у мест крыши 22–24 — на самой крыше, DisplayDistance + Reach от точки
-- места (D125), «Replace» там нет. action «Replace» у постамента — от края поля загона (D123).
function MuseumService.NearSlot(player: Player, plot: PlotService.Plot, slot: number, action: string?): boolean
	local showcase = plot.showcases[slot]
	if showcase then
		local reach = GameConfig.Museum.DisplayDistance + PartBuilder.Reach(showcase, action)
		return Validate.IsNear(player, showcase.Position, reach)
	end
	local root = Validate.GetLiveRoot(player)
	if root and slot ~= PLINTH then
		local spot = plot.roofSpots[slot]
		return action ~= "Replace"
			and MuseumSpace.OnRoof(plot, root.Position)
			and Validate.IsNear(player, spot.Position, GameConfig.Museum.DisplayDistance + PartBuilder.Reach(spot))
	end
	local box = plot.model:FindFirstChild("PlinthSpot") :: BasePart?
	if not box or not root or not MuseumService.AtPlinth(slot) then
		return false
	end
	return Validate.IsNear(
		player,
		RoofSlots.Edge(box.CFrame, box.Size, root.Position),
		GameConfig.Museum.PlinthDistance
	)
end

-- Поставить Легендарного на его место — крыша или тумба: одно присвоение CFrame. AtPlinth — для дальности «+X/сек».
-- Подпись плиты крыши видна, пока монстр у входа.
local function stand(part: BasePart, plot: PlotService.Plot, slot: number)
	local atPlinth = MuseumService.AtPlinth(slot)
	part.CFrame = RoofSlots.Place(slot, plot.floorOrigin, part.Size.Y, plot.side, plot.index, not atPlinth)
	part:SetAttribute("AtPlinth", if atPlinth then true else nil)
	RoofAccessService.ShowLabel(plot, slot, atPlinth)
	IncomeService.Label(part, part:GetAttribute("ItemId"))
end

-- Каменная статуя тумбы: спрятана, только если место 21 занято стоящим экспонатом (Displayed) и замка нет. Звать после
-- всего, что меняет место 21 или замок; меняет статую, только если ответ другой. Атрибут PlinthShow у участка — монстр
-- для показа (Util/DevRoof, только Studio). Тумбы нет — ничего не делает.
function MuseumService.RefreshPlinth(plot: PlotService.Plot)
	local building = plot.model:FindFirstChild("Building")
	if not RoofSlots.AtPlinth(PLINTH, false) or not building then
		return
	end
	local owner = plot.owner
	local uid = if owner then ItemRegistry.GetSlotItem(owner.UserId, PLINTH) else nil
	local entry = if uid then ItemRegistry.Get(uid) else nil
	local hidden = plot.model:GetAttribute("PlinthShow") == true
		or (entry ~= nil and entry.state == "Displayed" and MuseumService.AtPlinth(PLINTH))
	if hidden ~= (building:GetAttribute("PlinthStatueHidden") == true) then
		MuseumB.ShowPlinthStatue(building, not hidden)
	end
end

-- Место 21 всех музеев — по замку. Снимаемое и украденное (Lifting, Stolen) не трогает: вернётся — встанет само
-- (PlaceExhibit). PlinthMovedAt — знак клиенту: немного пыли на старом и новом месте (PlinthDustController).
local function settlePlinths()
	for _, plot in PlotService.GetPlots() do
		local owner = plot.owner
		local uid = if owner then ItemRegistry.GetSlotItem(owner.UserId, PLINTH) else nil
		local entry = if uid then ItemRegistry.Get(uid) else nil
		local part = if entry and entry.state == "Displayed" then entry.part else nil
		if
			part
			and part.Parent == plot.roofExhibits
			and (part:GetAttribute("AtPlinth") == true) ~= MuseumService.AtPlinth(PLINTH)
		then
			stand(part, plot, PLINTH)
			plot.model:SetAttribute("PlinthMovedAt", workspace:GetServerTimeNow())
			if not part:GetAttribute("AtPlinth") then -- утром строки нет: она закрывала бы итог ночи
				Notify.Send(owner, "Raid Night is coming — your Legendary moved to the roof!")
			end
		end
		MuseumService.RefreshPlinth(plot)
	end
end

-- Легендарный на крышу или тумбу: рост крыши, низ на плите места, лицом к площади (поворота нет).
local function placeOnRoof(part: BasePart, plot: PlotService.Plot, slot: number)
	part.Anchored = true
	part.CanCollide = false -- ночью по крыше ходят вор и хозяин: монстр занимает место почти целиком (D112)
	ItemFactory.Resize(part, "Roof")
	part:SetAttribute("Slot", slot)
	local label = part:FindFirstChild("Label")
	if label then
		label:Destroy()
	end
	part.Parent = plot.roofExhibits
	plot.roofSpots[slot]:SetAttribute("Occupied", true)
	stand(part, plot, slot)
	MuseumService.RefreshPlinth(plot)
end

-- Ставит Part экспоната на витрину с поворотом rot (градусы) и помечает витрину занятой.
function MuseumService.PlaceExhibit(part: BasePart, plot: PlotService.Plot, slot: number, rot: number)
	if RoofSlots.Is(slot) then
		placeOnRoof(part, plot, slot)
		return
	end
	local showcase = plot.showcases[slot]
	-- тумба или загон под эту особь (D101, D123): экспонат встаёт на верх
	local itemId = part:GetAttribute("ItemId")
	local def = Items[itemId]
	local before = showcase.Size
	PartBuilder.FitShowcase(showcase, itemId, Rarities.Normalize(part:GetAttribute("Rarity") or (def and def.rarity)))
	part.Anchored = true
	part.CanCollide = false -- корень монстра шире тумбы: твёрдый зажимал того, кто стоит рядом (D119)
	ItemFactory.Resize(part, "Pedestal") -- из рук: там рост не выше 6.5 (D111)
	PartBuilder.Stand(showcase, part, rot)
	part:SetAttribute("Slot", slot)
	-- название — на табличке постамента (D50, World/Plaque): плавающая подпись над экспонатом в музее не нужна
	local label = part:FindFirstChild("Label")
	if label then
		label:Destroy()
	end
	part.Parent = plot.exhibits
	showcase:SetAttribute("Occupied", true)
	IncomeService.Label(part, itemId) -- «+X/сек» над экспонатом (D40)
	PedestalRoom.Clear(showcase, before) -- тумба накрыла людей — их на пол перед табличкой (D119)
end

-- Место slot опустело (сняли, украли, переставили, хозяин вышел): экспонат part убрать, снова пустая тумба. Она выше
-- пола загона — людей с него выводит. Размер — до удаления: уход экспоната сам меняет форму места (Util/PartBuilder).
function MuseumService.EmptyPlace(plot: PlotService.Plot, slot: number, part: BasePart?)
	local showcase = plot.showcases[slot]
	local before = if showcase then showcase.Size else nil
	if part then
		part:Destroy()
	end
	MuseumService.Holder(plot, slot):SetAttribute("Occupied", false)
	if before then
		PartBuilder.FitShowcase(showcase)
		PedestalRoom.Clear(showcase, before)
	end
end

-- «Displayed: …» после выставления вида itemId — на какое место. В обучении (шаг 4, D119) — нет: в это время камера
-- показывает монстра, а строка закрыла бы его. Шаг к этому времени уже сменён: GuideService слышит переход реестра.
-- Закрытый в Ловибуме (D130) — «hatches in …»: доход пойдёт с вылупления, и сказать об этом больше негде.
function MuseumService.TellDisplayed(player: any, itemId: string, slot: number)
	if GuideRules.StepOf(DataService.GetData(player)) == GuideRules.Events.Earned then
		return
	end
	local name = Loc.Name(Items[itemId].displayName)
	local uid = ItemRegistry.GetSlotItem(player.UserId, slot)
	local entry = uid and ItemRegistry.Get(uid)
	local left = HatchRules.Left(entry and entry.hatchAt, workspace:GetServerTimeNow())
	Notify.Send(
		player,
		if left > 0
			then Loc.Msg("Museum.Hatching", name, GameTime.Clock(left))
			elseif MuseumService.AtPlinth(slot) then Loc.Msg("Museum.PlinthDisplayed", name)
			elseif RoofSlots.Is(slot) then Loc.Msg("Museum.RoofDisplayed", name, RoofSlots.Index(slot))
			else Loc.Msg("Museum.Displayed", name, slot),
		"Go"
	)
end

-- Презентация после успешного размещения: событие владельцу и игрокам в радиусе ViewerRadius.
-- Редкость и длительность клиент берёт из конфига; plot нужен, чтобы зрители нашли витрину.
function MuseumService.Present(player: Player, plot: PlotService.Plot, slot: number, itemId: string, rarity: string?)
	local remote = Remotes.Get(Remotes.Names.ExhibitPlaced)
	local payload = { itemId = itemId, rarity = rarity, slot = slot, plot = plot.index } -- rarity — особи (D100)
	local position = if RoofSlots.Is(slot)
		then RoofSlots.Place(slot, plot.floorOrigin, 0, plot.side, plot.index, not MuseumService.AtPlinth(slot)).Position
		else plot.showcases[slot].Position
	for _, other in Players:GetPlayers() do
		if other == player then
			remote:FireClient(other, payload)
		else
			local root = Validate.GetLiveRoot(other)
			if root and (root.Position - position).Magnitude <= GameConfig.Presentation.ViewerRadius then
				remote:FireClient(other, payload)
			end
		end
	end
end

-- Убирает Part экспоната с витрины (экспонат ушёл в хранилище).
function MuseumService.ClearShowcase(plot: PlotService.Plot, slot: number, part: BasePart?)
	MuseumService.EmptyPlace(plot, slot, part)
	MuseumService.RefreshPlinth(plot)
end

-- Правило фаз (D46): в подготовку, Судную ночь и 10 с доставки экспонаты не меняются. true — можно; иначе игрок
-- получает причину. Проверяет каждый обработчик выставления, снятия, замены и перестановки. fromHands — «Display» и
-- «Replace» у места: до конца Судной ночи строка говорит, куда деть свою ношу (D125).
function MuseumService.ExhibitsUnlocked(player: Player, fromHands: boolean?): boolean
	local now = GameTime.Now()
	local reason = GameTime.ExhibitLock(now)
	if not reason then
		return true
	end
	local uid = if fromHands and not GameTime.DeliveryWindowEnd(now) then ItemRegistry.GetCarriedBy(player) else nil
	local entry = if uid then ItemRegistry.Get(uid) else nil
	if entry and entry.state == "Carried" then
		reason = "Pedestals are locked until Raid Night ends — put your monster in the chest or sell it"
	end
	Notify.Send(player, reason, "Stop")
	return false
end

-- D55 (задаёт TutorialService): учебное существо ставится в любую фазу (ночь и подготовка не мешают обучению);
-- после выставления — отметка обучения в той же записи профиля (без yield).
MuseumService.CanBypassLock = nil :: ((player: any, uid: string) -> boolean)?
MuseumService.OnDisplayed = nil :: ((player: any, uid: string) -> ())?

-- Можно ли особи на место slot: Легендарный новый монстр зоны стоит только на крыше, остальные — только на постаментах
-- (D108 п. 4, D110, D112) — отказ и сообщение игроку. Проверяют все пути на место: из рук, из инвентаря, замена,
-- перестановка, вход в игру.
function MuseumService.SlotAllowed(
	player: Player,
	itemId: string,
	rarity: string?,
	slot: number,
	inHands: boolean
): boolean
	if RoofSlots.Allowed(itemId, rarity, slot) then
		return true
	end
	if RoofSlots.Is(slot) then
		Notify.Send(player, "Only Legendary monsters stand on the roof", "Stop")
		return false
	end
	Notify.Send(
		player,
		if inHands
			then "Legendary monsters don't fit on pedestals — carry it to the plinth at your entrance"
			else "Legendary monsters stand only on the roof — it stays in your inventory",
		"Stop"
	)
	return false
end

local function tryDisplay(player: Player, plot: PlotService.Plot, slot: number)
	if not displayLimiter:Allow(player) then
		return
	end
	local carried = ItemRegistry.GetCarriedBy(player)
	-- под замком место 21 — на крыше: на тумбу не ставит и первый монстр новичка
	local bypass = if RoofSlots.Is(slot) then nil else MuseumService.CanBypassLock
	if not (carried and bypass and bypass(player, carried)) and not MuseumService.ExhibitsUnlocked(player, true) then
		return
	end
	if plot.owner ~= player then
		Notify.Send(player, "This isn't your museum", "Stop")
		return
	end
	local data = DataService.GetData(player)
	if not data then
		Notify.Send(player, "Your save is still loading — please wait")
		return
	end
	if not MuseumService.IsValidSlot(player, slot) or not MuseumService.NearSlot(player, plot, slot) then
		return
	end
	local uid = ItemRegistry.GetCarriedBy(player)
	if not uid then
		Notify.Send(player, "Bring an item first", "Stop")
		return
	end
	if ItemRegistry.GetSlotItem(player.UserId, slot) or not DataService.IsSlotFree(player, slot) then
		Notify.Send(player, "This pedestal is taken", "Stop")
		return
	end
	if DataService.HasItem(player, uid) then
		Log.Warn("MuseumService", ("%s: uid %s уже в профиле — отказ"):format(player.Name, uid))
		return
	end
	local entry = ItemRegistry.Get(uid)
	if not entry or not entry.part or not entry.part.Parent then
		return
	end
	if not MuseumService.SlotAllowed(player, entry.itemId, ItemRegistry.RarityOf(entry), slot, true) then
		return
	end
	-- D101 §7 п.3: музей допускает повторы

	-- Сначала запись в профиль, потом переход. Между ними нет yield, поэтому откат записи
	-- не успевает попасть в DataStore, а обратного перехода Displayed → Carried в графе нет.
	local recorded = DataService.AddItem(player, uid, {
		id = entry.itemId,
		mods = {},
		place = "slot",
		slot = slot,
		rot = 0,
		acquiredAt = os.time(),
		source = if entry.boss then "boss" else "map",
		boss = entry.boss, -- уровень босса-источника (D37, доход — этап 6)
		rarity = entry.rarity, -- редкость особи (D100); пусто — редкость вида
		zone = entry.zone, -- зона трассы, где поймано (D122: доход); пусто — родная зона вида
		hatchAt = entry.hatchAt, -- вылупление (D130); пусто — уже вылупился
		ball = entry.ball,
	})
	if not recorded then
		Notify.Send(player, "Couldn't save the exhibit — the item stays in your hands", "Stop")
		return
	end
	if not ItemRegistry.Transition(uid, "Displayed", { owner = player.UserId, slot = slot }) then
		DataService.RemoveItem(player, uid)
		Notify.Send(player, "Couldn't display the item — it stays in your hands", "Stop")
		return
	end
	local onDisplayed = MuseumService.OnDisplayed
	if onDisplayed then
		onDisplayed(player, uid) -- обучение: «поставлено» в той же записи профиля, что и предмет
	end
	local part = CarryService.ReleaseToMuseum(player, uid) :: BasePart
	MuseumService.PlaceExhibit(part, plot, slot, 0)
	DataService.IncrementStat(player, "delivered")
	DataService.RequestSave(player)
	MuseumService.TellDisplayed(player, entry.itemId, slot)
	MuseumService.Present(player, plot, slot, entry.itemId, ItemRegistry.RarityOf(entry))
	-- D100: момента «редкий этаж встал на место» (D74) больше нет — этажей нет
end

-- Свой выставленный экспонат uid (D104: действия из окна «Инвентарь», откуда угодно — расстояние не проверяется):
-- свой участок, в реестре Displayed у этого игрока, запись профиля на том же постаменте. Возвращает участок,
-- постамент и запись профиля или nil.
local function ownExhibit(player: Player, uid: any): (PlotService.Plot?, number?, any)
	if type(uid) ~= "string" then
		return nil, nil, nil
	end
	local plot = PlotService.GetPlotOf(player)
	local data = DataService.GetData(player)
	local entry = ItemRegistry.Get(uid)
	if not plot or plot.owner ~= player or not data or not entry or entry.owner ~= player.UserId then
		Notify.Send(player, "This item isn't on display in your museum", "Stop")
		return nil, nil, nil
	end
	if entry.state ~= "Displayed" then
		return nil, nil, nil -- экспонат сейчас крадут (Lifting, Stolen): его деталь у вора
	end
	local slot = entry.slot
	local record = data.items[uid]
	if
		type(slot) ~= "number"
		or not record
		or record.place ~= "slot"
		or record.slot ~= slot
		or ItemRegistry.GetSlotItem(player.UserId, slot) ~= uid
	then
		return nil, nil, nil
	end
	return plot, slot, record
end

-- «Переставить» (окно «Инвентарь», D104): экспонат uid — на постамент toSlot своего музея. Свободный — перенос
-- (MoveSlot), занятый — обмен (SwapSlots). В подготовку, Судную ночь и 10 с доставки нельзя (ExhibitsUnlocked).
local function tryMove(player: Player, uid: any, toSlot: any)
	if not moveLimiter:Allow(player) then
		return
	end
	if not MuseumService.ExhibitsUnlocked(player) then
		return
	end
	local plot, fromSlot, recordA = ownExhibit(player, uid)
	if not plot or not fromSlot or not MuseumService.IsValidSlot(player, toSlot) or toSlot == fromSlot then
		return
	end
	local data = DataService.GetData(player)
	local entryA = ItemRegistry.Get(uid) :: ItemRegistry.Entry
	-- крыша — своим, постаменты — своим (D112): с крыши переставляют только на крышу
	if not MuseumService.SlotAllowed(player, entryA.itemId, ItemRegistry.RarityOf(entryA), toSlot, false) then
		return
	end
	local uidB = ItemRegistry.GetSlotItem(player.UserId, toSlot)

	if not uidB then
		if not DataService.IsSlotFree(player, toSlot) then
			Notify.Send(player, "This pedestal is taken", "Stop")
			return
		end
		if not DataService.SetItemPlace(player, uid, "slot", toSlot) then
			Notify.Send(player, "Couldn't move the exhibit", "Stop")
			return
		end
		if not ItemRegistry.MoveSlot(player.UserId, fromSlot, toSlot) then
			DataService.SetItemPlace(player, uid, "slot", fromSlot)
			Notify.Send(player, "Couldn't move the exhibit", "Stop")
			return
		end
		MuseumService.ClearShowcase(plot, fromSlot, nil)
		if entryA.part then
			MuseumService.PlaceExhibit(entryA.part, plot, toSlot, recordA.rot or 0)
		end
		Notify.Send(
			player,
			if MuseumService.AtPlinth(toSlot)
				then "Moved to the entrance (spot 1)"
				elseif RoofSlots.Is(toSlot) then Loc.Msg("Museum.RoofMoved", RoofSlots.Index(toSlot))
				else Loc.Msg("Museum.Moved", toSlot),
			"Go"
		)
	else
		local recordB = data.items[uidB]
		local entryB = ItemRegistry.Get(uidB)
		if not recordB or not entryB or recordB.place ~= "slot" or recordB.slot ~= toSlot then
			Notify.Send(player, "Couldn't swap the exhibits", "Stop")
			return
		end
		if entryB.state ~= "Displayed" then
			Notify.Send(player, "This exhibit isn't in place right now", "Stop")
			return
		end
		if not DataService.SwapItemSlots(player, uid, uidB) then
			Notify.Send(player, "Couldn't swap the exhibits", "Stop")
			return
		end
		if not ItemRegistry.SwapSlots(player.UserId, fromSlot, toSlot) then
			DataService.SwapItemSlots(player, uid, uidB)
			Notify.Send(player, "Couldn't swap the exhibits", "Stop")
			return
		end
		if entryA.part then
			MuseumService.PlaceExhibit(entryA.part, plot, toSlot, recordA.rot or 0)
		end
		if entryB.part then
			MuseumService.PlaceExhibit(entryB.part, plot, fromSlot, recordB.rot or 0)
		end
		if not RoofSlots.Is(toSlot) then -- с крыши меняются только с крышей
			PartBuilder.RefreshPlace(plot.showcases[fromSlot])
			PartBuilder.RefreshPlace(plot.showcases[toSlot])
		end
		Notify.Send(
			player,
			if MuseumService.AtPlinth(toSlot) or MuseumService.AtPlinth(fromSlot)
				then Loc.Msg("Museum.PlinthSwapped", RoofSlots.Index(math.max(fromSlot, toSlot)))
				elseif RoofSlots.Is(toSlot) then Loc.Msg(
					"Museum.RoofSwapped",
					RoofSlots.Index(fromSlot),
					RoofSlots.Index(toSlot)
				)
				else Loc.Msg("Museum.Swapped", fromSlot, toSlot),
			"Go"
		)
	end
	DataService.RequestSave(player)
end

-- «Повернуть» (окно «Инвентарь», D104): +RotateStep градусов, сохраняется в профиле (rot). Поворот разрешён в любую
-- фазу (D46), но не во время кражи (экспонат не Displayed).
local function tryRotate(player: Player, uid: any)
	if not rotateLimiter:Allow(player) then
		return
	end
	local plot, slot, record = ownExhibit(player, uid)
	local entry = plot and ItemRegistry.Get(uid)
	if not plot or not slot or not entry or not entry.part then
		return
	end
	if RoofSlots.Is(slot) then
		Notify.Send(player, "Roof monsters always face the square", "Stop")
		return
	end
	local rot = ((record.rot or 0) + GameConfig.Museum.RotateStep) % 360
	if not DataService.SetItemRotation(player, uid, rot) then
		return
	end
	MuseumService.PlaceExhibit(entry.part, plot, slot, rot)
	DataService.RequestSave(player)
end

-- Тумба у входа: невидимая коробка по её камню и точка подсказок. Дальность подсказки — от середины до угла и ещё
-- PlinthDistance: точку клиент двигает к игроку, а показывает — только у края. Occupied — как у места 21.
local function addPlinthSpot(plot: PlotService.Plot)
	local frame = RoofSlots.PlinthBox(plot.floorOrigin, plot.index)
	if not frame then
		return
	end
	local box = PartBuilder.MakePart({
		name = "PlinthSpot",
		size = MuseumSet.Layout.Plinth.Size,
		cframe = frame,
		color = plot.accent,
		transparency = 1,
		canCollide = false,
		parent = plot.model,
	})
	local edge = Instance.new("Attachment")
	edge.Name = "Edge"
	edge:SetAttribute("Slot", PLINTH)
	local spot = plot.roofSpots[PLINTH]
	local function mirror()
		edge:SetAttribute("Occupied", spot:GetAttribute("Occupied"))
	end
	spot:GetAttributeChangedSignal("Occupied"):Connect(mirror)
	mirror()
	edge.Parent = box
	Prompts.Create(edge, "Display", "Entrance", box.Size.Magnitude / 2 + GameConfig.Museum.PlinthDistance).Triggered
		:Connect(function(player)
			tryDisplay(player, plot, PLINTH)
		end)
end

function MuseumService.Init()
	-- D104: на постаменте — только «Выставить» (из рук) и «Выставить из инвентаря» (InventoryService) на пустом и
	-- «Украсть» вору (TheftService); поворот, перестановка и «Снять» — в окне «Инвентарь».
	local distance = GameConfig.Museum.DisplayDistance
	for _, plot in PlotService.GetPlots() do
		for slot, showcase in plot.showcases do
			Prompts.Create(showcase, "Display", Loc.Msg("Museum.Pedestal", slot), distance).Triggered
				:Connect(function(player)
					tryDisplay(player, plot, slot)
				end)
		end
		addPlinthSpot(plot)
		for slot, spot in plot.roofSpots do
			if slot ~= PLINTH then -- 21 — у тумбы входа
				Prompts.Create(spot, "Display", Loc.Msg("Inventory.RoofSpot", RoofSlots.Index(slot)), distance).Triggered
					:Connect(function(player)
						tryDisplay(player, plot, slot)
					end)
			end
		end
	end
	if RoofSlots.AtPlinth(PLINTH, false) then -- только музей с тумбой у входа (D118)
		TimeService.OnPhaseChanged(settlePlinths)
		task.spawn(function()
			while true do
				task.wait(GameConfig.Time.TickSeconds)
				settlePlinths()
			end
		end)
	end
end

-- Монстр из записи профиля — в реестр: на место slot с деталью part или (place = "storage") в инвентарь.
local function restore(uid: string, record: any, owner: number, place: string, slot: number?, part: BasePart?): boolean
	return (
		ItemRegistry.Restore(
			uid,
			record.id,
			owner,
			place,
			slot,
			part,
			record.rarity,
			record.zone,
			record.hatchAt,
			record.ball
		)
	)
end

-- После загрузки профиля: расставить сохранённые экспонаты по витринам.
function MuseumService.LoadMuseum(player: Player)
	local plot = PlotService.GetPlotOf(player)
	local data = DataService.GetData(player)
	if not plot or not data then
		return
	end
	local maxSlot = slotCount(data.museumLevel)
	for uid, record in data.items do
		if type(record) ~= "table" or not Items[record.id] then
			Log.Warn(
				"MuseumService",
				("%s: неизвестный или нечитаемый предмет (uid %s) пропущен"):format(
					player.Name,
					tostring(uid)
				)
			)
		elseif record.pending ~= nil then
			-- украденное ещё передаётся по журналу (D46): в реестр не ставится, в окне — «Передаётся…»
			continue
		elseif
			record.place == "slot"
			and type(record.slot) == "number"
			and not RoofSlots.Allowed(record.id, record.rarity, record.slot)
		then
			-- Легендарный на постаменте или остальные на крыше (D110, D112) — в инвентарь, запись не теряется
			DataService.SetItemPlace(player, uid, "storage")
			restore(uid, record, player.UserId, "storage")
		elseif record.place == "slot" then
			local slot = record.slot
			if type(slot) ~= "number" or slot < 1 or (slot > maxSlot and not RoofSlots.Is(slot)) then
				Log.Warn(
					"MuseumService",
					("%s: uid %s на несуществующей витрине %s"):format(
						player.Name,
						uid,
						tostring(slot)
					)
				)
			else
				local part =
					ItemFactory.Create(record.id, record.rarity, if RoofSlots.Is(slot) then "Roof" else "Pedestal")
				if restore(uid, record, player.UserId, "slot", slot, part) then
					MuseumService.PlaceExhibit(part, plot, slot, record.rot or 0)
				else
					part:Destroy()
				end
			end
		else
			restore(uid, record, player.UserId, record.place)
		end
	end
	Log.Debug(
		"MuseumService",
		("Музей %s восстановлен на участке %d"):format(player.Name, plot.index)
	)
end

-- Игрок вышел: убрать его экспонаты из мира и из реестра (в профиле они остаются).
function MuseumService.UnloadMuseum(player: Player)
	local plot = PlotService.GetPlotOf(player)
	for _, uid in ItemRegistry.GetOwnedBy(player.UserId) do
		local entry = ItemRegistry.Get(uid)
		local slot = entry and entry.slot
		ItemRegistry.Unload(uid)
		if entry and entry.part then
			if plot and slot and plot.showcases[slot] then
				MuseumService.EmptyPlace(plot, slot, entry.part)
			else
				entry.part:Destroy()
			end
		end
	end
	if plot then
		for _, showcase in plot.showcases do
			showcase:SetAttribute("Occupied", false)
		end
		for _, spot in plot.roofSpots do
			spot:SetAttribute("Occupied", false)
		end
		MuseumService.RefreshPlinth(plot)
	end
end

-- Обработчики для серверных тестов (Server/Tests): те же функции, что вызывают подсказки витрин.
MuseumService.Rotate = tryRotate
MuseumService.Move = tryMove
MuseumService.Handlers = { Display = tryDisplay, Move = tryMove, Rotate = tryRotate }

return MuseumService
