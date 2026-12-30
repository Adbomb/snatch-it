-- Качалка (D31, D34, D35, D51): у каждого участка своё поле во дворе. Владелец, который стоит в поле своего двора
-- с пустыми руками, живой и не в нокауте, тренируется: у него атрибут Training и гантель своего уровня в правой руке
-- (World/HandDumbbell, видна всем; подъём рисует клиент, Controllers/TrainingController). Состояние проверяется
-- каждые GameConfig.Gym.StateCheck секунд и сразу при подъёме экспоната и нокауте; вышел, взял экспонат, нокаут,
-- смерть — гантель пропадает. Сила = сила гантели × (1 + сила музея, D31) — раз в TickSeconds по общему серверному
-- времени (клиенты по нему же ставят верх подъёма в момент начисления). Сколько силы дают N секунд качания — Gain,
-- начислить — Give: ими же ThrowService даёт силу за полёт (D131). Чужой в поле — только подсказка «Это гантель
-- игрока X». Улучшение гантели за монеты — подсказка «Улучшить гантель» и кнопка на табличке своего двора; сервер
-- сам проверяет владельца, расстояние, уровень и монеты. Сила, монеты и уровень гантели — в профиле; для
-- интерфейса — атрибуты игрока Strength, Coins, DumbbellLevel, Training и MuseumBonus (сила музея в целых процентах — для
-- таблички; обновляется, когда экспонат встал на место или ушёл с него).
-- Тексты со вставками — Loc.Msg (D105). Зависит от Loc, DataService, PerkService, PlotService, CarryService, ItemRegistry,
-- Config/Items, Config/Rarities, GameConfig, Remotes, NumberFormat, World/HandDumbbell, Util/Prompts, Util/Notify,
-- Util/RateLimiter, Util/Validate.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local Rarities = require(ReplicatedStorage.Shared.Config.Rarities)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local NumberFormat = require(ReplicatedStorage.Shared.NumberFormat)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Server = ServerScriptService.Server
local CarryService = require(Server.Services.CarryService)
local DataService = require(Server.Services.DataService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local PerkService = require(Server.Services.PerkService)
local PlotService = require(Server.Services.PlotService)
local HandDumbbell = require(Server.World.HandDumbbell)
local Notify = require(Server.Util.Notify)
local Prompts = require(Server.Util.Prompts)
local RateLimiter = require(Server.Util.RateLimiter)
local Validate = require(Server.Util.Validate)

local Dumbbell = GameConfig.Progression.Dumbbell
local MAX_LEVEL = Dumbbell.MaxLevel

local upgradeLimiter = RateLimiter.new(GameConfig.Gym.UpgradesPerSecond)
local lastHint: { [Player]: number } = {}
local training: { [Player]: boolean } = {} -- кто сейчас качается (атрибут Training и гантель в руке)

local GymService = {}

-- Сила музея для таблички: целые проценты.
local function syncBonus(player: Player)
	if DataService.GetData(player) then
		player:SetAttribute("MuseumBonus", math.floor(GymService.MuseumPower(player) * 100 + 0.5))
	end
end

-- Атрибуты игрока для интерфейса (табличка, «+N», надписи силы и монет) из профиля.
function GymService.SyncAttributes(player: Player)
	local data = DataService.GetData(player)
	if data then
		player:SetAttribute("Strength", data.strength)
		player:SetAttribute("Coins", data.coins)
		player:SetAttribute("DumbbellLevel", data.dumbbellLevel)
		player:SetAttribute("ThrowRecord", math.floor(DataService.Throw(player).record + 0.5)) -- панель у пушки (D121)
		syncBonus(player)
	end
end

-- Сила музея (D31): сумма бонусов экспонатов на витринах — редкость × вид (лучший из модификаторов), потолок cap.
function GymService.MuseumPower(player: Player): number
	local data = DataService.GetData(player)
	if not data then
		return 0
	end
	local cfg = GameConfig.Progression.MuseumPower
	local total = 0
	for _, record in data.items do
		local def = type(record) == "table" and Items[record.id]
		if def and record.place == "slot" then
			local variant = 1
			for _, mod in record.mods or {} do
				variant = math.max(variant, cfg.Variant[mod] or 1)
			end
			-- D100: редкость особи из записи (пусто — вида; Secret старых записей — Легендарный)
			local rarity = Rarities.Normalize(if type(record.rarity) == "string" then record.rarity else def.rarity)
			total += (cfg.Rarity[rarity] or 0) * variant
		end
	end
	return math.min(total, cfg.cap)
end

-- Участок, в поле которого стоит точка (или nil); margin — запас за краем поля (стадов).
local function fieldAt(position: Vector3, margin: number): PlotService.Plot?
	local size = GameConfig.Gym.FieldSize
	for _, plot in PlotService.GetPlots() do
		local p = plot.fieldCFrame:PointToObjectSpace(position)
		local inside = math.abs(p.X) <= size.X / 2 + margin and math.abs(p.Z) <= size.Y / 2 + margin
		if inside and p.Y >= 0 and p.Y <= GameConfig.Gym.FieldHeight then
			return plot
		end
	end
	return nil
end

-- Сила прибавилась в своём поле (новая сила) — для обучения (задаёт GuideService, D119).
GymService.OnTrained = nil :: ((player: any, strength: number) -> ())?

-- Сколько силы дают seconds секунд качания своей гантелью с бонусом музея и множителем Strength Power-Up (D143); 0 —
-- профиля нет.
function GymService.Gain(player: Player, seconds: number): number
	local data = DataService.GetData(player)
	if not data then
		return 0
	end
	local tick = Dumbbell.Power[data.dumbbellLevel] * (1 + GymService.MuseumPower(player))
	return tick * seconds / GameConfig.Gym.TickSeconds * PerkService.Strength(player)
end

-- Начислить силу: профиль, атрибут, скорость. Возвращает новую силу; nil — не начислено.
function GymService.Give(player: Player, gain: number): number?
	local strength = DataService.AddStrength(player, gain)
	if strength then
		player:SetAttribute("Strength", strength)
		CarryService.RefreshSpeed(player)
	end
	return strength
end

local function train(player: Player)
	local gain = GymService.Gain(player, GameConfig.Gym.TickSeconds)
	local strength = GymService.Give(player, gain)
	if strength then
		Remotes.FireClient(Remotes.Names.GymGain, player, gain)
		local onTrained = GymService.OnTrained
		if onTrained then
			onTrained(player, strength)
		end
	end
end

local function hintGuest(player: Player, owner: Player)
	local now = os.clock()
	if (lastHint[player] or -math.huge) + GameConfig.Gym.GuestHintCooldown > now then
		return
	end
	lastHint[player] = now
	Notify.Send(player, Loc.Msg("Gym.NotYoursTrain", owner.DisplayName))
end

-- Состояние у качалки: gain — сила идёт (владелец в поле своего двора, живой, руки пустые — правило силы как до
-- D51, нокаут его не меняет); visible — тренировка видна (gain и не в нокауте: лежачий гантель не поднимает); plot —
-- в чьём поле стоит. Уже тренирующийся выходит из поля на FieldMargin дальше края, чем входит: у края гантель не
-- мигает, и сила идёт там же, где гантель стучит.
local function stateOf(player: Player): (boolean, boolean, PlotService.Plot?)
	local root = Validate.GetLiveRoot(player)
	if not root then
		return false, false, nil
	end
	local plot = fieldAt(root.Position, 0)
	local near = if training[player] then fieldAt(root.Position, GameConfig.Gym.FieldMargin) else plot
	local gain = near ~= nil and near.owner == player and player:GetAttribute("CarryingItemId") == nil
	return gain, gain and player:GetAttribute("Knocked") ~= true, plot
end

-- Тренировка видна: атрибут Training и гантель уровня в руке; не тренируется — ни того ни другого.
local function setTraining(player: Player, on: boolean)
	local character = player.Character
	local data = DataService.GetData(player)
	if on and character and data then
		HandDumbbell.Attach(character, data.dumbbellLevel)
	else
		on = false
		HandDumbbell.Remove(character)
	end
	training[player] = if on then true else nil
	if player:GetAttribute("Training") ~= (if on then true else nil) then
		player:SetAttribute("Training", if on then true else nil)
	end
end

local function refresh(player: Player): (boolean, PlotService.Plot?)
	local gain, visible, plot = stateOf(player)
	setTraining(player, visible)
	return gain, plot
end

-- Такт качания одного игрока: владелец в своём поле с пустыми руками качается, гость — получает подсказку.
local function tickPlayer(player: Player)
	local gain, plot = refresh(player)
	if gain then
		train(player)
	elseif plot and plot.owner and plot.owner ~= player and not NeighborRules.Is(plot.owner) then
		hintGuest(player, plot.owner)
	end
end

-- Каждый игрок отдельно: ошибка у одного (порченый профиль, персонаж без частей) не останавливает качалку всем.
local function each(fn: (Player) -> ...any)
	for _, player in Players:GetPlayers() do
		local ok, err = pcall(fn, player)
		if not ok then
			warn(("[GymService] %s: %s"):format(player.Name, tostring(err)))
		end
	end
end

local function tick()
	each(tickPlayer)
end

-- Сразу прекратить или начать по событиям (экспонат в руках, нокаут, смерть), не дожидаясь проверки по времени.
local function watch(player: Player)
	for _, attribute in { "CarryingItemId", "Knocked" } do
		player:GetAttributeChangedSignal(attribute):Connect(function()
			refresh(player)
		end)
	end
	local function onCharacter(character: Model)
		local humanoid = character:WaitForChild("Humanoid", 10)
		if humanoid and humanoid:IsA("Humanoid") then
			humanoid.Died:Connect(function()
				setTraining(player, false)
			end)
		end
	end
	player.CharacterAdded:Connect(onCharacter)
	player.CharacterRemoving:Connect(function()
		training[player] = nil
		player:SetAttribute("Training", nil)
	end)
	if player.Character then
		task.spawn(onCharacter, player.Character)
	end
end

-- Улучшение гантели у таблички plot. Все проверки здесь: владелец, расстояние, уровень, монеты.
local function upgrade(player: Player, plot: PlotService.Plot?)
	if not plot then
		return
	end
	if plot.owner ~= player then
		local owner = plot.owner
		if NeighborRules.Is(owner) then
			return -- у Робо-музея таблички не видно (D136)
		end
		local text = if owner then Loc.Msg("Gym.NotYours", owner.DisplayName) else "This plot is free"
		Notify.Send(player, text, "Stop")
		return
	end
	if not Validate.IsNear(player, plot.signBoard.Position, GameConfig.Gym.SignDistance) then
		Notify.Send(player, "Go to the “Upgrade” sign by your museum", "Stop")
		return
	end
	local data = DataService.GetData(player)
	if not data then
		return
	end
	local level = data.dumbbellLevel
	if level >= MAX_LEVEL then
		Notify.Send(player, "Your dumbbell is already max level", "Info")
		return
	end
	local price = Dumbbell.Prices[level]
	if data.coins < price then
		Notify.Send(player, Loc.Msg("Gym.NeedCoins", NumberFormat.Short(price)), "Stop")
		return
	end
	if not DataService.UpgradeDumbbell(player, price, MAX_LEVEL) then
		return
	end
	GymService.SyncAttributes(player)
	PlotService.ShowDumbbell(plot, level + 1)
	if training[player] and player.Character then
		HandDumbbell.Attach(player.Character, level + 1) -- в руке — гантель нового уровня
	end
	DataService.RequestSave(player)
	Notify.Send(player, Loc.Msg("Gym.Upgraded", Loc.Name(Dumbbell.Names[level + 1]), level + 1), "Go")
end

-- Игрок загружен и получил участок: атрибуты, уровень гантели участка (для таблички), скорость от силы.
function GymService.OnPlayerLoaded(player: Player, plot: PlotService.Plot)
	GymService.SyncAttributes(player)
	PlotService.ShowDumbbell(plot, DataService.GetData(player).dumbbellLevel)
	CarryService.RefreshSpeed(player)
end

function GymService.Init()
	for _, plot in PlotService.GetPlots() do
		local prompt = Prompts.Create(plot.signBoard, "Upgrade", "Dumbbell", GameConfig.Gym.SignDistance)
		prompt.Triggered:Connect(function(player)
			if upgradeLimiter:Allow(player) then
				upgrade(player, plot)
			end
		end)
	end
	Remotes.Get(Remotes.Names.GymUpgrade).OnServerEvent:Connect(function(player)
		if upgradeLimiter:Allow(player) then
			upgrade(player, PlotService.GetPlotOf(player))
		end
	end)
	-- Бонус музея — у всех: когда вор сдаёт добычу, реестр называет уже его, а меняется бонус прежнего хозяина.
	ItemRegistry.OnChanged(function(_uid, fromState, toState)
		if fromState == "Displayed" or toState == "Displayed" or fromState == "Stolen" then
			each(syncBonus)
		end
	end)
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		lastHint[player] = nil
		training[player] = nil
	end)
	-- гантель в руке появляется и пропадает быстро (вошёл в поле, вышел)
	task.spawn(function()
		while true do
			task.wait(GameConfig.Gym.StateCheck)
			each(refresh)
		end
	end)
	-- сила — на границах TickSeconds общего серверного времени: клиенты по нему же ставят верх подъёма гантели
	task.spawn(function()
		local period = GameConfig.Gym.TickSeconds
		local last = -math.huge
		while true do
			local now = workspace:GetServerTimeNow()
			local index = GymService.NextTick(now, period, last)
			task.wait(math.max(0, index * period - now))
			last = index
			tick()
		end
	end)
end

-- Номер следующего такта силы: ближайшая граница period общего серверного времени после now, но не раньше
-- такта после last (на границе не начислить дважды). Время такта — номер × period.
function GymService.NextTick(now: number, period: number, last: number): number
	return math.max(math.floor(now / period) + 1, last + 1)
end

-- Обработчики для серверных тестов (Server/Tests): те же функции, что вызывают подсказки и такт.
GymService.Handlers = { Upgrade = upgrade, TickPlayer = tickPlayer, Refresh = refresh }

return GymService
