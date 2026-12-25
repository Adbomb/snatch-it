-- Обучение новичка на сервере (D119 п. 3, было D104 п. 9; правила — Shared/GuideRules): шаг — в профиле (data.guide),
-- двигают его события: посадка в пушку, выход из неё и выстрел (ThrowService.OnGuide), судьба пойманного монстра
-- (ItemRegistry: бросил, подняли, сам вернулся в инвентарь, продал, убрал в хранилище, поставил), 5 секунд дохода и
-- предел качалки (таймеры), сила (GymService), закрытая карточка Судной ночи (клиент, GuideAction "RaidSeen").
-- Ученику — GuideChanged { step, index, total, text, target?, locked? } (панель, линия и метка — TutorialController);
-- locked — его монстр ждёт открытия постаментов: пока они заперты, на панели отсчёт; nil — обучения нет;
-- { note, seconds } — обучения больше нет, но на панели ещё несколько секунд строка («You're ready!» или напоминание о
-- Судной ночи после «Skip»). Шаг — и атрибутом игрока GuideStep (0 — пройдено; нет — профиль не загружен).
-- Цель линии: полоса броска (метка GuideStrip), свободный постамент, брошенный монстр, свой экспонат, своё поле качалки
-- (метки GuideField). Первого монстра новичок ставит в любую фазу (MuseumService.CanBypassLock).
-- Зависит от DataService, GymService, ItemRegistry, IncomeService, MuseumService, ThrowService, PlotService,
-- World/MapLayout, Remotes, Shared/GuideRules, Shared/GameTime, Shared/Loc, Config/GameConfig, Util/RateLimiter, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local Loc = require(ReplicatedStorage.Shared.Loc)
local NewcomerRules = require(ReplicatedStorage.Shared.NewcomerRules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local GymService = require(Server.Services.GymService)
local IncomeService = require(Server.Services.IncomeService)
local InventoryService = require(Server.Services.InventoryService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local MuseumService = require(Server.Services.MuseumService)
local PlotService = require(Server.Services.PlotService)
local RaidService = require(Server.Services.RaidService)
local ThrowService = require(Server.Services.ThrowService)
local MapLayout = require(Server.World.MapLayout)
local Log = require(Server.Util.Log)
local RateLimiter = require(Server.Util.RateLimiter)

local GuideService = {}

local cfg = GameConfig.Guide

-- Память об ученике на время сессии. uid — монстр, которого он ведёт к постаменту (реестр при броске и продаже уже не
-- помнит, чей он); dropped — лежит на полу; timer — метка идущего таймера шага: новый шаг или выход её меняет.
type State = { player: any, uid: string?, dropped: boolean, timer: any }

local limiter = RateLimiter.new(GameConfig.RateLimits.Guide)
local stripMark: BasePart? = nil
local fieldMarks: { [number]: BasePart } = {} -- номер участка → метка поля
local states: { [number]: State } = {} -- UserId → ученик с загруженным профилем (и тестовые игроки)

local function stepOf(player: any): number
	return GuideRules.StepOf(DataService.GetData(player))
end

-- Невидимая метка в мире — цель линии.
local function mark(name: string, position: Vector3, parent: Instance): BasePart
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	part.Size = Vector3.one
	part.CFrame = CFrame.new(position)
	part.Parent = parent
	return part
end

-- Монстр ученика на полу (нет — nil).
local function droppedPart(player: any): BasePart?
	local state = states[player.UserId]
	local entry = state and state.dropped and state.uid and ItemRegistry.Get(state.uid)
	return if entry and entry.state == "OnMap" then entry.part else nil
end

-- Цель линии для шага (BasePart) или nil.
local function targetOf(player: any, name: string): BasePart?
	if name == "Strip" then
		return stripMark
	end
	local plot = PlotService.GetPlotOf(player)
	if not plot then
		return nil
	end
	if name == "Train" then
		return fieldMarks[plot.index]
	elseif name ~= "Display" and name ~= "Earn" then
		return nil
	end
	local lying = name == "Display" and droppedPart(player)
	if lying then
		return lying
	end
	local state = states[player.UserId]
	local mine = name == "Earn" and state and state.uid and ItemRegistry.Get(state.uid)
	if mine and mine.state == "Displayed" and mine.owner == player.UserId and plot.showcases[mine.slot] then
		return plot.showcases[mine.slot] -- тот, которого он только что поставил: его и показывает камера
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

-- Доход монстра на постаменте, монет в секунду: того, которого он вёл, иначе — любого своего; 0 — экспонатов нет.
local function displayedIncome(player: any): number
	local state = states[player.UserId]
	local uids = ItemRegistry.GetOwnedBy(player.UserId)
	if state and state.uid then
		table.insert(uids, 1, state.uid)
	end
	for _, uid in uids do
		local entry = ItemRegistry.Get(uid)
		if entry and entry.owner == player.UserId and entry.state == "Displayed" then
			return IncomeService.Of(entry.itemId, entry.rarity, entry.zone)
		end
	end
	return 0
end

local function textOf(player: any, name: string): Loc.Text
	if name == "Earn" then
		local income = displayedIncome(player)
		return Loc.Msg("Guide.Earn." .. Loc.Form(income), income)
	elseif name == "Raid" then -- карточку собирает клиент; строка — запасная
		return if GameTime.Nobody()
			then GuideRules.NoRaid
			else Loc.Msg("Guide.RaidIn", GameTime.MinutesToDoom(GameTime.Now()))
	elseif name == "Display" and droppedPart(player) then
		return GuideRules.Texts.Dropped
	end
	return GuideRules.Texts[name]
end

-- Шаг «Display»: монстр не лежит на полу и на запертый постамент не встанет (он уже не первый: в хранилище).
local function waitsForPedestals(player: any): boolean
	local state = states[player.UserId]
	return state ~= nil
		and state.uid ~= nil
		and droppedPart(player) == nil
		and not (MuseumService.CanBypassLock and MuseumService.CanBypassLock(player, state.uid))
end

local function push(player: any, note: Loc.Text?)
	local step = stepOf(player)
	player:SetAttribute("GuideStep", step) -- D116: кнопка «To Cannon» — с шестого шага и после обучения
	local name = GuideRules.Name(step)
	if not name then
		local last = if note then { note = note, seconds = cfg.NoteHold } else nil
		Remotes.FireClient(Remotes.Names.GuideChanged, player, last)
		return
	end
	Remotes.FireClient(Remotes.Names.GuideChanged, player, {
		step = name,
		index = step,
		total = #GuideRules.Steps,
		text = textOf(player, name),
		target = targetOf(player, name),
		locked = if name == "Display" then waitsForPedestals(player) else nil,
	})
end

-- Через seconds — событие шага, если за это время шаг не сменился и игрок не вышел.
local function later(player: any, seconds: number, event: string)
	local state = states[player.UserId]
	if not state then
		return
	end
	local timer = {}
	state.timer = timer
	task.delay(seconds, function()
		if states[player.UserId] == state and state.timer == timer then
			GuideService.Event(player, event)
		end
	end)
end

-- Начало шага: таймеры прошлого шага не действуют; у шагов с временем — свой.
local function enter(player: any)
	local state = states[player.UserId]
	if state then
		state.timer = nil
	end
	local name = GuideRules.Name(stepOf(player))
	if name == "Earn" or name == "Raid" then
		InventoryService.EnsurePreview(GameConfig.Practice.Thief, "Common") -- воришка учебной ночи (D119 п. 6)
	end
	if name == "Earn" then
		later(player, if displayedIncome(player) > 0 then cfg.EarnHold else 0, "Earned")
	elseif name == "Train" then
		local data = DataService.GetData(player)
		local strong = data ~= nil and (data.strength or 0) >= cfg.TrainStrength
		later(player, if strong then 0 else cfg.TrainMax, "Trained")
	end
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
		enter(player)
		push(player, if after == GuideRules.Done then GuideRules.Texts.Ready else nil)
	end
	return after
end

-- «Пропустить». Профиль загружен — всегда отвечает шагом, даже если обучение уже пройдено: клиент спрятал панель сам и
-- ждёт подтверждения (D119). Пропустил идущее обучение — напоминание о Судной ночи, один раз.
local function skip(player: any)
	local data = DataService.GetData(player)
	if not data then
		return
	end
	local note: Loc.Text? = nil
	if type(data.guide) == "table" and data.guide.step ~= GuideRules.Done then
		data.guide.step = GuideRules.Done
		DataService.RequestSave(player)
		enter(player)
		-- воров нет (D136) — дверь не нужна
		note = if GameTime.Nobody()
			then GuideRules.NoRaid
			else Loc.Msg(
				if RaidService.Danger(player) then "Guide.Skipped" else "Guide.RaidIn",
				GameTime.MinutesToDoom(GameTime.Now())
			)
	end
	push(player, note)
end

-- Есть ли у игрока монстр в хранилище; возвращает его uid.
local function storedMonster(player: any): string?
	for _, uid in ItemRegistry.GetOwnedBy(player.UserId) do
		local entry = ItemRegistry.Get(uid)
		if entry and entry.state == "Stored" then
			return uid
		end
	end
	return nil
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
	if data.guide.step ~= GuideRules.Done then
		NewcomerRules.Start(data) -- новичок: подсказки и защита первой Судной ночи (D119 п. 5)
	end
	NewcomerRules.Normalize(data, GameConfig.Newcomer.HintSeconds)
	local stored = storedMonster(player)
	data.guide.step = GuideRules.Resume(data.guide.step, stored ~= nil)
	states[player.UserId] = { player = player, uid = stored, dropped = false, timer = nil }
	enter(player)
	push(player)
end

function GuideService.OnPlayerLeaving(player: any)
	local state = states[player.UserId]
	if state and state.player == player then
		state.timer = nil
		states[player.UserId] = nil
	end
end

-- Шаг заново (только Studio, DevTools «Guide <userId> <0…6>»).
function GuideService.Set(player: any, step: number): boolean
	local data = DataService.GetData(player)
	if not data or step ~= math.floor(step) or step < 0 or step > #GuideRules.Steps then
		return false
	end
	data.guide = { step = step }
	enter(player)
	push(player)
	return true
end

-- Монстр ученика сменил состояние: реестр при броске и продаже уже стёр, чей он, — помнит states.
local function onItem(uid: string, _from: string, to: string?, entry: any)
	if to == "Carried" and entry.carrier then
		local mine = states[entry.carrier.UserId]
		if mine and mine.player == entry.carrier then
			mine.uid, mine.dropped = uid, false
			if stepOf(mine.player) == GuideRules.Events.Displayed then
				push(mine.player) -- поднял того же или другого: «поставь» и линия к постаменту — для того, что в руках
			else
				GuideService.Event(mine.player, "Held")
			end
		end
	elseif to == "Stored" and entry.owner and states[entry.owner] then
		local mine = states[entry.owner]
		mine.uid, mine.dropped = uid, false
		if stepOf(mine.player) == GuideRules.Events.Displayed then
			push(mine.player) -- в хранилище он больше не «первый»: ночью постаменты для него заперты
		end
	elseif to == "Displayed" and entry.owner and states[entry.owner] then
		GuideService.Event(states[entry.owner].player, "Displayed")
	end
	for _, state in states do
		if state.uid == uid then
			local taken = to == "Carried" and entry.carrier ~= state.player
			if to == nil and DataService.HasItem(state.player, uid) then
				state.dropped = false -- сам вернулся в инвентарь (InventoryService.TakeBack): шаг и монстр те же
				if stepOf(state.player) == GuideRules.Events.Displayed then
					push(state.player)
				end
			elseif to == nil or taken then
				state.uid, state.dropped = nil, false
				GuideService.Event(state.player, "Lost") -- пропал или подобрал другой
			elseif to == "OnMap" then
				state.dropped = true
				if stepOf(state.player) == GuideRules.Events.Displayed then
					push(state.player)
				end
			end
		end
	end
end

local function onThrow(player: any, event: string)
	if event == "Left" and ItemRegistry.GetCarriedBy(player) ~= nil then
		event = "Shot" -- вышел, но монстр уже в руках: дальше — постамент
	end
	GuideService.Event(player, event)
end

function GuideService.Init(world: Instance)
	stripMark = mark("GuideStrip", MapLayout.ThrowSpot + Vector3.new(0, 0.5, 0), world)
	for _, plot in PlotService.GetPlots() do
		fieldMarks[plot.index] = mark("GuideField", plot.fieldCFrame.Position + Vector3.new(0, 0.5, 0), world)
	end

	ItemRegistry.OnChanged(onItem)
	GymService.OnTrained = function(player: any, strength: number)
		if strength >= cfg.TrainStrength then
			GuideService.Event(player, "Trained")
		end
	end
	ThrowService.OnGuide = onThrow
	local bypass = MuseumService.CanBypassLock
	MuseumService.CanBypassLock = function(player: any, uid: string): boolean
		return (bypass ~= nil and bypass(player, uid)) or GuideRules.FirstMonster(DataService.GetData(player))
	end
	Remotes.Get(Remotes.Names.GuideAction).OnServerEvent:Connect(function(player, action)
		-- пропуск идущего обучения не теряется: ограничитель — только для повторных нажатий
		if action == "Skip" and (stepOf(player) ~= GuideRules.Done or limiter:Allow(player)) then
			skip(player)
		elseif action == "RaidSeen" and limiter:Allow(player) then
			GuideService.Event(player, "RaidSeen") -- карточка закрыта: засчитывается только на шаге 5
		end
	end)
end

GuideService.Handlers = { Skip = skip, Push = push }

return GuideService
