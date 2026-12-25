-- Подбор («Поднять»), перенос над головой и бросок предметов карты; скорость от силы и груза (D24).
-- Смерть с предметом → предмет падает рядом; упасть некуда или деталь пропала — в инвентарь (TakeBack —
-- InventoryService; он же забирает ношу при выходе). Краденый экспонат (Stolen, D46) несётся так же, но не падает и не
-- исчезает: бросок, смерть и выход вызывают обработчик краж (SetStolenHandler — TheftService), и экспонат возвращается
-- владельцу.
-- Вес ноши — по редкости особи, краденое — всегда тяжёлое (GameConfig.Carry.Weight). Атрибуты игрока для клиента:
-- CarryingRarity, CarryingItemId и, пока ноша своя (Carried), CarryingUid и CarryingIncome — для «Sell» и «Replace».
-- Скорость в Судную ночь — прежняя шкала (D104 п.11): пересчёт всем в начале и в конце ночи (TimeService).
-- Зависит от DataService, ItemRegistry, TimeService, Util/ItemFactory, Util/Validate, Util/RateLimiter, Util/Notify,
-- Remotes, Speed, ThrowRules, Config.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local MonsterSize = require(ReplicatedStorage.Shared.MonsterSize)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Speed = require(ReplicatedStorage.Shared.Speed)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local DataService = require(ServerScriptService.Server.Services.DataService)
local ItemRegistry = require(ServerScriptService.Server.Services.ItemRegistry)
local TimeService = require(ServerScriptService.Server.Services.TimeService)
local ItemFactory = require(ServerScriptService.Server.Util.ItemFactory)
local Notify = require(ServerScriptService.Server.Util.Notify)
local RateLimiter = require(ServerScriptService.Server.Util.RateLimiter)
local Validate = require(ServerScriptService.Server.Util.Validate)

local CARRY_HEIGHT = 2.8 -- насколько выше центра персонажа держится низ предмета
local LADDER_TAG = "RoofLadder" -- лестница на крышу (RoofAccessService): монстра на неё не кладём — перекрыл бы проход

local pickupLimiter = RateLimiter.new(GameConfig.RateLimits.Pickup)
local dropLimiter = RateLimiter.new(GameConfig.RateLimits.Drop)

-- place — для какого места сейчас размер ноши (D112 п. 3), turn — номер последней смены размера.
type Hold = { uid: string, weld: Weld, weight: string, place: MonsterSize.Place, turn: number }
local holds: { [Player]: Hold } = {}
local prompts: { [string]: ProximityPrompt } = {}
local stolenHandler: ((player: Player, uid: string, reason: string) -> ())? = nil

local CarryService = {}

-- Монстр игрока без места в мире — в инвентарь (задаёт InventoryService); gone — его деталь уже уничтожается. false — не
-- принят.
CarryService.TakeBack = nil :: ((player: Player, uid: string, gone: boolean?) -> boolean)?

-- Показ броска у игрока ещё идёт (задаёт ThrowService, D128): ношу, которой он не видел, не бросить.
CarryService.IsShowing = nil :: ((player: any) -> boolean)?

local function setCarryPhysics(part: BasePart, carrying: boolean)
	part.CanCollide = not carrying
	part.CanTouch = not carrying
	part.Massless = carrying
end

-- Положение ноши над корнем персонажа: низ — на CARRY_HEIGHT выше его центра.
local function carryFrame(part: BasePart): CFrame
	return CFrame.new(0, CARRY_HEIGHT + part.Size.Y / 2, 0)
end

-- Ноша сразу получает размер для рук (перед тем как лечь на землю или уйти из рук) — и посреди плавной смены: после
-- выхода из хранилища place уже "Hand", а размер ещё растёт (SetPlace); новый turn эту смену кончает.
local function handSize(hold: Hold)
	hold.place = "Hand"
	hold.turn += 1
	local part = hold.weld.Part1
	if part and part.Parent then
		ItemFactory.Resize(part, "Hand") -- уже в этом размере — ничего не меняет
		hold.weld.C0 = carryFrame(part)
	end
end

-- Снимает предмет с персонажа (сварка, скорость, атрибут). Состояние меняет только ItemRegistry. sized — размер уже
-- выбран (бросок в хранилище: лежит маленьким), иначе — размер для рук.
local function releaseHold(player: Player, sized: boolean?)
	local hold = holds[player]
	holds[player] = nil
	if hold then
		if not sized then
			handSize(hold)
		end
		hold.weld:Destroy()
	end
	player:SetAttribute("CarryingItemId", nil)
	player:SetAttribute("CarryingRarity", nil)
	player:SetAttribute("CarryingUid", nil)
	player:SetAttribute("CarryingIncome", nil)
	CarryService.RefreshSpeed(player)
end

-- Место для нетвёрдого монстра (Carry.DropSolid = false): между игроком и местом нет стены, сам монстр ни стены, ни
-- скалы не задевает — по настоящей форме деталей, пробной деталью его размера. Сначала — на полу рядом с игроком; на
-- крутом пандусе такого места нет — над наклоном, не выше DropFit.Rise; потом — на полу внизу. Второе значение false —
-- не нашлось, это точка под ногами игрока.
local function clearDrop(
	origin: Vector3,
	flat: Vector3,
	size: Vector3,
	ignore: { Instance },
	group: string
): (CFrame?, boolean)
	local carry = GameConfig.Carry
	local fit = carry.DropFit
	local ray, touch = RaycastParams.new(), OverlapParams.new()
	for _, params in { ray, touch } :: { any } do
		params.FilterType = Enum.RaycastFilterType.Exclude
		params.FilterDescendantsInstances = ignore
		params.RespectCanCollide = true -- твёрдое: стены, скалы, барьер ночи; чужая ноша и другие брошенные — нет
		params.CollisionGroup = group -- своя дверь хранилища владельцу не стена
	end
	touch.MaxParts = 1
	local right = Vector3.new(-flat.Z, 0, flat.X)
	local low = math.min(fit.Lift, size.Y / 2)
	local probe = Instance.new("Part")
	probe.Name = "DropProbe"
	probe.Anchored = true
	probe.CanCollide, probe.CanTouch, probe.CanQuery = false, false, false
	probe.Transparency = 1
	probe.Size = Vector3.new(size.X - fit.Gap, size.Y - low - fit.Gap, size.Z - fit.Gap)
	probe.Parent = workspace

	-- место в ahead вперёд и side вбок, на up выше пола; across — монстр поперёк взгляда. Второе — свободно ли, третье —
	-- на сколько пол ниже ног игрока.
	local function spot(ahead: number, side: number, up: number, across: boolean): (CFrame?, boolean, number)
		local offset = flat * ahead + right * side
		if offset.Magnitude > 0.1 and workspace:Raycast(origin, offset, ray) then
			return nil, false, 0
		end
		local above = workspace:Raycast(origin + offset, Vector3.yAxis * carry.DropAbove, ray) -- низкий потолок
		local top = origin + offset + Vector3.yAxis * (if above then above.Distance - fit.Gap else carry.DropAbove)
		local floor = workspace:Raycast(top, Vector3.yAxis * -carry.DropDown, ray)
		if not floor then
			return nil, false, 0
		end
		local at = floor.Position + Vector3.yAxis * (size.Y / 2 + up)
		local frame = CFrame.lookAt(at, at + (if across then right else flat))
		probe.CFrame = frame * CFrame.new(0, (low - fit.Gap) / 2, 0)
		return frame, #workspace:GetPartsInPart(probe, touch) == 0, origin.Y - floor.Position.Y
	end

	-- на полу; below — насколько пол может быть ниже игрока
	local function flatSpot(below: number): CFrame?
		for _, side in fit.Sides do
			for ahead = carry.DropForward, -fit.Back, -fit.Step do
				local frame, free, down = spot(ahead, side, 0, false)
				if free and down <= below then
					return frame
				end
			end
		end
		return nil
	end

	-- на наклоне: чем ниже над полом, тем лучше; рядом с игроком, вдоль взгляда или поперёк
	local function slopeSpot(): CFrame?
		for up = 0, fit.Rise, fit.Step do
			for _, across in { false, true } do
				for _, side in fit.SlopeSides do
					for _, ahead in fit.SlopeAhead do
						local frame, free, down = spot(ahead, side, up, across)
						if
							frame
							and free
							and down <= fit.Below
							and (frame.Position - origin).Magnitude <= carry.PickupDistance
						then
							return frame
						end
					end
				end
			end
		end
		return nil
	end

	local found = flatSpot(fit.Below) or slopeSpot() or flatSpot(math.huge)
	local feet = if found then nil else spot(0, 0, 0, false)
	probe:Destroy()
	return found or feet, found ~= nil
end

-- Точка на земле перед игроком (или под ним). nil — под игроком пустота. Второе — поместился ли монстр (у твёрдого не
-- проверяется).
local function findDropCFrame(player: Player, part: BasePart): (CFrame?, boolean)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local origin = if root and root:IsA("BasePart") then root.Position else part.Position
	local look = if root and root:IsA("BasePart") then root.CFrame.LookVector else Vector3.new(0, 0, -1)
	local flat = Vector3.new(look.X, 0, look.Z)
	flat = if flat.Magnitude > 0.01 then flat.Unit else Vector3.new(0, 0, -1)

	local ignore: { Instance } = { part }
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	for _, ladder in CollectionService:GetTagged(LADDER_TAG) do
		table.insert(ignore, ladder)
	end
	if not GameConfig.Carry.DropSolid then
		local group = if root and root:IsA("BasePart") then root.CollisionGroup else "Default"
		return clearDrop(origin, flat, part.Size, ignore, group)
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore

	for _, start in { origin + flat * GameConfig.Carry.DropForward, origin } do
		local hit = workspace:Raycast(
			start + Vector3.yAxis * GameConfig.Carry.DropAbove,
			Vector3.yAxis * -GameConfig.Carry.DropDown,
			params
		)
		if hit then
			local position = hit.Position + Vector3.new(0, part.Size.Y / 2, 0)
			return CFrame.lookAt(position, position + flat), true
		end
	end
	return nil, false
end

local function tryPickup(player: Player, uid: string)
	if not pickupLimiter:Allow(player) then
		return
	end
	local entry = ItemRegistry.Get(uid)
	if not entry or entry.state ~= "OnMap" then
		return
	end
	if ItemRegistry.GetCarriedBy(player) then
		Notify.Send(player, "Your hands are full — carry away or sell the monster first", "Stop")
		return
	end
	if not DataService.GetData(player) then -- без профиля монстра не сохранить: вышел бы — монстр пропал бы
		Notify.Send(player, "Your save is still loading — please wait", "Stop")
		return
	end
	local part = entry.part
	local root, humanoid = Validate.GetLiveRoot(player)
	if not part or not part.Parent or not root or not humanoid then
		return
	end
	if not Validate.IsNear(player, part.Position, GameConfig.Carry.PickupDistance) then
		return
	end
	if not ItemRegistry.Transition(uid, "Carried", { carrier = player }) then
		return
	end
	CarryService.AttachCarried(player, uid)
end

-- После перехода в Carried (подбор с карты или предмет у босса, D37) или Stolen (кража, D46): предмет над головой,
-- скорость от груза, атрибут CarryingItemId. false — предмет не в руках этого игрока или нет персонажа.
function CarryService.AttachCarried(player: Player, uid: string): boolean
	local entry = ItemRegistry.Get(uid)
	local root = Validate.GetLiveRoot(player)
	local carried = entry and (entry.state == "Carried" or entry.state == "Stolen")
	if not entry or not carried or entry.carrier ~= player or not entry.part or not root then
		return false
	end
	local part = entry.part
	local prompt = prompts[uid]
	if prompt then
		prompt.Enabled = false
	end
	ItemFactory.Resize(part, "Hand") -- с постамента (кража): в руках рост не выше 6.5 (D111)
	part.CFrame = root.CFrame * carryFrame(part)
	setCarryPhysics(part, true)
	part.CanQuery = true -- лежал нетвёрдым (Drop)
	-- Weld, а не WeldConstraint: ноша меняет размер в руках (SetPlace), сдвиг сварки меняется вместе с ней
	local weld = Instance.new("Weld")
	weld.Name = "CarryWeld"
	weld.Part0 = root
	weld.Part1 = part
	weld.C0 = carryFrame(part)
	weld.Parent = part
	part.Anchored = false
	local own = entry.state == "Carried"
	local rarity = ItemRegistry.RarityOf(entry)
	local weight = GameConfig.Carry.Weight[if own then rarity else "Stolen"]
	holds[player] = { uid = uid, weld = weld, weight = weight, place = "Hand", turn = 0 }
	CarryService.RefreshSpeed(player)
	player:SetAttribute("CarryingRarity", rarity) -- D100: редкость особи (всё — до CarryingItemId)
	player:SetAttribute("CarryingUid", if own then uid else nil)
	player:SetAttribute(
		"CarryingIncome",
		if own then ThrowRules.ItemIncome(entry.itemId, entry.rarity, entry.zone) else nil
	)
	player:SetAttribute("CarryingItemId", entry.itemId)
	return true
end

-- Размер ноши для места place (D112 п. 3: «Vault» — проход под пандусом и хранилище, «Hand» — везде): плавно за
-- MonsterSize.ChangeSeconds, тем же предметом. Зовёт VaultService; новая смена отменяет начатую.
function CarryService.SetPlace(player: Player, place: MonsterSize.Place)
	local hold = holds[player]
	local part = hold and hold.weld.Part1
	if not hold or not part or hold.place == place then
		return
	end
	hold.place = place
	hold.turn += 1
	local turn = hold.turn
	local from = part:GetAttribute("RigScale") or 1
	local want = MonsterSize.Scale(part:GetAttribute("ItemId"), part:GetAttribute("Rarity"), place)
	if want == from then
		return
	end
	local started = os.clock()
	task.spawn(function()
		local done = 0
		while done < 1 do
			task.wait(1 / 30)
			if holds[player] ~= hold or hold.turn ~= turn or not part.Parent then
				return
			end
			done = math.min(1, (os.clock() - started) / GameConfig.MonsterSize.ChangeSeconds)
			ItemFactory.ScaleTo(part, from + (want - from) * done)
			hold.weld.C0 = carryFrame(part)
		end
	end)
end

-- Для какого места сейчас размер ноши игрока (nil — руки пусты).
function CarryService.PlaceOf(player: Player): MonsterSize.Place?
	local hold = holds[player]
	return hold and hold.place
end

-- Монстр игрока остался без места в мире: в инвентарь; не принят (нет профиля, учебное существо) — пропадает.
local function keepOrLose(player: Player, uid: string, reason: string, gone: boolean?)
	local takeBack = CarryService.TakeBack
	if takeBack and takeBack(player, uid, gone) then
		return
	end
	ItemRegistry.Discard(uid, reason)
	local hold = holds[player]
	if hold and hold.uid == uid then
		releaseHold(player)
	end
end

local function onPartDestroyed(uid: string)
	prompts[uid] = nil
	local entry = ItemRegistry.Get(uid)
	if not entry or (entry.state ~= "Carried" and entry.state ~= "OnMap") then
		return
	end
	local owner = entry.carrier or entry.droppedBy
	if owner then
		keepOrLose(owner, uid, "Part уничтожен", true)
	else
		ItemRegistry.Discard(uid, "Part уничтожен")
	end
end

local function watchCharacter(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid", 10)
	if humanoid and humanoid:IsA("Humanoid") then
		CarryService.RefreshSpeed(player)
		humanoid.Died:Connect(function()
			if player.Parent == Players then
				CarryService.Drop(player)
			end
		end)
	end
end

local function watchPlayer(player: Player)
	player.CharacterAdded:Connect(function(character)
		watchCharacter(player, character)
	end)
	if player.Character then
		task.spawn(watchCharacter, player, player.Character)
	end
end

-- Скорость ходьбы от силы (атрибут Strength) и груза в руках (D24). Вызывается при подборе, броске,
-- появлении персонажа и росте силы.
function CarryService.RefreshSpeed(player: Player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		if player:GetAttribute("Knocked") == true or player:GetAttribute("Snared") == true then
			humanoid.WalkSpeed = 0 -- нокаут PvP или капкан (D37)
			return
		end
		local hold = holds[player]
		local doom = TimeService.Current().phase == "DoomNight"
		local speed = Speed.Walk(player:GetAttribute("Strength") or 0, hold and hold.weight, doom)
		local slowUntil = player:GetAttribute("SlowUntil")
		if type(slowUntil) == "number" and workspace:GetServerTimeNow() < slowUntil then
			speed *= player:GetAttribute("SlowFactor") or 1 -- ловушка (D37)
		end
		humanoid.WalkSpeed = speed
	end
end

-- Просьба игрока бросить ношу (DropItem).
local function onDrop(player: any)
	if not dropLimiter:Allow(player) then
		return
	end
	local showing = CarryService.IsShowing
	if showing and showing(player) then
		Notify.Send(player, "Finish catching first", "Stop")
		return
	end
	CarryService.Drop(player)
end

function CarryService.Init()
	-- D104 п.11: в начале и в конце Судной ночи — скорость всем по своей шкале
	TimeService.OnPhaseChanged(function(state, previous)
		if (state.phase == "DoomNight") ~= (previous ~= nil and previous.phase == "DoomNight") then
			for _, player in Players:GetPlayers() do
				CarryService.RefreshSpeed(player)
			end
		end
	end)
	Remotes.Get(Remotes.Names.DropItem).OnServerEvent:Connect(onDrop)
	Players.PlayerAdded:Connect(watchPlayer)
	for _, player in Players:GetPlayers() do
		watchPlayer(player)
	end
end

-- Делает предмет на карте поднимаемым: подсказка «Поднять» и защита от потери Part.
function CarryService.RegisterMapItem(uid: string, part: BasePart)
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Pick up"
	prompt.ObjectText = Items[part:GetAttribute("ItemId") :: string].displayName
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = GameConfig.Carry.PickupDistance
	prompt.RequiresLineOfSight = false
	prompt.Parent = part
	prompts[uid] = prompt
	prompt.Triggered:Connect(function(player)
		tryPickup(player, uid)
	end)
	part.Destroying:Connect(function()
		onPartDestroyed(uid)
	end)
end

-- Обработчик краденого (TheftService): что делать, если вор бросил, погиб или вышел.
function CarryService.SetStolenHandler(handler: (player: Player, uid: string, reason: string) -> ())
	stolenHandler = handler
end

-- Краденое снимается с вора (возврат владельцу или сдача в сундук): сварка, скорость, атрибут. Возвращает Part.
function CarryService.ReleaseStolen(player: Player, uid: string): BasePart?
	local hold = holds[player]
	if not hold or hold.uid ~= uid then
		return nil
	end
	local part = hold.weld.Part1
	releaseHold(player)
	if part then
		part.Anchored = true
		setCarryPhysics(part, false)
	end
	return part
end

local function stolenLost(player: Player, uid: string, reason: string): boolean
	local entry = ItemRegistry.Get(uid)
	if entry and entry.state == "Stolen" then
		if stolenHandler then
			stolenHandler(player, uid, reason)
		end
		return true
	end
	return false
end

-- Бросить то, что игрок несёт: предмет ложится на землю перед ним и снова доступен всем.
-- Можно ли бросить несомое (задаёт TutorialService, D55: учебное существо — только на постамент). Причина или nil.
CarryService.CanDrop = nil :: ((player: any, uid: string) -> string?)?

function CarryService.Drop(player: Player)
	local uid = ItemRegistry.GetCarriedBy(player)
	if not uid then
		return
	end
	local canDrop = CarryService.CanDrop
	local refusal = canDrop and canDrop(player, uid)
	if refusal then
		Notify.Send(player, refusal, "Stop")
		return
	end
	if stolenLost(player, uid, "вор бросил добычу") then
		return
	end
	local entry = ItemRegistry.Get(uid)
	local part = entry and entry.part
	if not part or not part.Parent then
		keepOrLose(player, uid, "Part потерян")
		return
	end
	local held = holds[player]
	local place = held and held.place
	if held then
		handSize(held)
	end
	local target, fits = findDropCFrame(player, part)
	if not GameConfig.Carry.DropSolid and target and not fits and place == "Vault" then
		-- в хранилище в полный рост не помещается: лежит маленьким, в руках вырастет снова
		ItemFactory.Resize(part, "Vault")
		target = findDropCFrame(player, part)
	end
	if not target then
		keepOrLose(player, uid, "под игроком пустота")
		part:Destroy()
		return
	end
	if not ItemRegistry.Transition(uid, "OnMap") then
		return
	end
	releaseHold(player, true) -- размер — выше: для рук или, в тесном хранилище, маленький
	part.Anchored = true
	part.CFrame = target
	setCarryPhysics(part, false)
	if not GameConfig.Carry.DropSolid then
		-- не твёрдый: сквозь него ходят, и лучи (пол под игроком, место защиты) его не видят
		part.CanCollide, part.CanTouch, part.CanQuery = false, false, false
	end
	local prompt = prompts[uid]
	if prompt then
		prompt.Enabled = true
	end
end

-- Вызывается после перехода Carried → Displayed или Carried → Stored: снимает предмет с персонажа
-- и убирает «Поднять» (D2). Возвращает Part (для Stored его удаляет вызывающий).
function CarryService.ReleaseToMuseum(player: Player, uid: string): BasePart?
	local hold = holds[player]
	if not hold or hold.uid ~= uid then
		return nil
	end
	local part = hold.weld.Part1
	releaseHold(player)
	local prompt = prompts[uid]
	prompts[uid] = nil
	if prompt then
		prompt:Destroy()
	end
	if part then
		part.Anchored = true
		setCarryPhysics(part, false)
	end
	return part
end

-- Несомый предмет снимается с рук и с сервера: продан, учебное существо (D55). Краденый — владельцу. true — он был.
function CarryService.LoseCarried(player: Player, reason: string): boolean
	local uid = ItemRegistry.GetCarriedBy(player)
	if uid and stolenLost(player, uid, reason) then
		return true
	end
	if uid then
		local entry = ItemRegistry.Get(uid)
		ItemRegistry.Discard(uid, reason)
		if entry and entry.part then
			entry.part:Destroy()
		end
	end
	releaseHold(player)
	return uid ~= nil
end

-- Игрок вышел: краденое — владельцу; своя ноша к этому шагу уже в инвентаре (InventoryService.OnPlayerLeaving).
function CarryService.OnPlayerRemoving(player: Player)
	CarryService.LoseCarried(player, "игрок вышел")
end

-- Обработчики для серверных тестов (Server/Tests): та же функция, что вызывает подсказка «Поднять».
CarryService.Handlers = { Pickup = tryPickup, Drop = onDrop }

return CarryService
