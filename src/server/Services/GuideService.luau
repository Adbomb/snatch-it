-- Мини-обучение нового цикла на сервере (D104 п.9, Shared/GuideRules): шаг — в профиле (data.guide), события шагов —
-- посадка в пушку на полосе и выстрел (ThrowService.OnGuide), переход предмета в Displayed (ItemRegistry),
-- начисление дохода (IncomeService.OnPaid) и открытие магазина (ShopService.OnOpened).
-- Ученику — GuideChanged { step, index, total, text, target? } (панель, линия и метка — TutorialController); nil —
-- обучения нет. «Пропустить» — GuideAction ("Skip"). Ничего не блокирует. Цель линии: полоса броска (невидимая
-- метка GuideStrip), свободный постамент своего музея, свой экспонат. Шаг — и атрибутом игрока GuideStep (0 —
-- пройдено; нет — профиль не загружен).
-- Зависит от DataService, ItemRegistry, IncomeService, ShopService, ThrowService, PlotService, World/MapLayout, Remotes,
-- Shared/GuideRules, Util/RateLimiter, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local IncomeService = require(Server.Services.IncomeService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local PlotService = require(Server.Services.PlotService)
local ShopService = require(Server.Services.ShopService)
local ThrowService = require(Server.Services.ThrowService)
local MapLayout = require(Server.World.MapLayout)
local Log = require(Server.Util.Log)
local RateLimiter = require(Server.Util.RateLimiter)

local GuideService = {}

local limiter = RateLimiter.new(GameConfig.RateLimits.Guide)
local stripMark: BasePart? = nil
local loaded: { [number]: any } = {} -- UserId → игрок с загруженным профилем (и тестовые игроки)

local function stepOf(player: any): number
	return GuideRules.StepOf(DataService.GetData(player))
end

-- Цель линии для шага (BasePart) или nil.
local function targetOf(player: any, step: number): BasePart?
	local name = GuideRules.Name(step)
	if name == "Strip" then
		return stripMark
	end
	local plot = PlotService.GetPlotOf(player)
	if not plot or (name ~= "Display" and name ~= "Earn") then
		return nil
	end
	for slot, showcase in plot.showcases do
		local occupied = ItemRegistry.GetSlotItem(player.UserId, slot) ~= nil
		local open = showcase:GetAttribute("Open") ~= false
		if open and (if name == "Display" then not occupied else occupied) then
			return showcase
		end
	end
	return nil
end

local function push(player: any)
	local step = stepOf(player)
	player:SetAttribute("GuideStep", step) -- D116: кнопка «To Cannon» — только после шага «Display»
	local name = GuideRules.Name(step)
	if not name then
		Remotes.FireClient(Remotes.Names.GuideChanged, player, nil)
		return
	end
	Remotes.FireClient(Remotes.Names.GuideChanged, player, {
		step = name,
		index = step,
		total = #GuideRules.Steps,
		text = GuideRules.Texts[name],
		target = targetOf(player, step),
	})
end

-- Событие шага: двигает шаг в профиле и показывает новый. Возвращает новый шаг.
function GuideService.Event(player: any, event: string): number
	local data = DataService.GetData(player)
	if not data or type(data.guide) ~= "table" then
		return GuideRules.Done
	end
	local before = data.guide.step
	local after = GuideRules.Advance(before, event)
	if after ~= before then
		data.guide.step = after
		DataService.RequestSave(player)
		Log.Debug("GuideService", ("%s: обучение %s → %s (%s)"):format(player.Name, before, after, event))
		push(player)
	end
	return after
end

-- «Пропустить». Профиль загружен — всегда отвечает шагом, даже если обучение уже пройдено: клиент спрятал панель сам и
-- ждёт подтверждения (D119).
local function skip(player: any)
	local data = DataService.GetData(player)
	if not data then
		return
	end
	if type(data.guide) == "table" and data.guide.step ~= GuideRules.Done then
		data.guide.step = GuideRules.Done
		DataService.RequestSave(player)
	end
	push(player)
end

-- После загрузки профиля (PlayerSession.Join). veteran — тестовые профили и сервер владельца: обучение пройдено.
function GuideService.OnPlayerLoaded(player: any, veteran: boolean?)
	local data = DataService.GetData(player)
	if not data then
		return
	end
	if veteran and data.guide == nil then
		data.guide = { step = GuideRules.Done }
	end
	GuideRules.Start(data)
	GuideRules.Normalize(data)
	loaded[player.UserId] = player
	push(player)
end

function GuideService.OnPlayerLeaving(player: any)
	if loaded[player.UserId] == player then
		loaded[player.UserId] = nil
	end
end

-- Шаг заново (только Studio, DevTools «Guide <userId> <0…5>»).
function GuideService.Set(player: any, step: number): boolean
	local data = DataService.GetData(player)
	if not data or step ~= math.floor(step) or step < 0 or step > #GuideRules.Steps then
		return false
	end
	data.guide = { step = step }
	push(player)
	return true
end

function GuideService.Init(world: Instance)
	-- невидимая метка середины полосы броска — цель линии шага 1
	local mark = Instance.new("Part")
	mark.Name = "GuideStrip"
	mark.Anchored = true
	mark.CanCollide = false
	mark.CanQuery = false
	mark.CanTouch = false
	mark.CastShadow = false
	mark.Transparency = 1
	mark.Size = Vector3.one
	mark.CFrame = CFrame.new(MapLayout.ThrowSpot + Vector3.new(0, 0.5, 0))
	mark.Parent = world
	stripMark = mark

	ItemRegistry.OnChanged(function(_uid, _fromState, toState, entry)
		local player = toState == "Displayed" and entry.owner and loaded[entry.owner]
		if player then
			GuideService.Event(player, "Displayed")
		end
	end)
	IncomeService.OnPaid(function(player: any, amount: number)
		if amount > 0 and stepOf(player) ~= GuideRules.Done then
			GuideService.Event(player, "Paid")
		end
	end)
	ShopService.OnOpened = function(player: any)
		GuideService.Event(player, "ShopOpened")
	end
	ThrowService.OnGuide = function(player: any, event: string)
		GuideService.Event(player, event)
	end
	Remotes.Get(Remotes.Names.GuideAction).OnServerEvent:Connect(function(player, action)
		-- пропуск идущего обучения не теряется: ограничитель — только для повторных нажатий
		if action == "Skip" and (stepOf(player) ~= GuideRules.Done or limiter:Allow(player)) then
			skip(player)
		end
	end)
end

GuideService.Handlers = { Skip = skip, Push = push }

return GuideService
