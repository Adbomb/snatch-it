-- «Бросок вдаль» на сервере (D75, основной цикл; D101 — игрок из пушки; D102 — пушка появляется у игрока): встал на
-- полосу броска (MapLayout.OnThrowStrip) и все проверки прошли — сервер ставит пушку у него (MapLayout.CannonPlace:
-- до 5 пушек, между центрами ≥ 14, не в стенах; видна всем, у клиентов — облачко дыма) и сажает в ствол у казны, корень
-- закреплён; отказ (несёт монстра, Судная ночь…) — сообщение раз за заход. Пушка исчезает с облачком через Cannon.VanishAfter с
-- после выстрела, при выходе прыжком, уходе из игры и с Судной ночью (обычной ночью пушка работает: GameTime.TrackClosed). Заряд — шкала точности, сервер ведёт её фазу по
-- своему времени и принимает от клиента только момент нажатия (Shared/ThrowRules.PressTime: не раньше «сейчас − потолок
-- задержки» и не позже «сейчас» — подделка даёт не больше идеального попадания). По нажатию списывается один Ловибум
-- (Бум бесплатный) и сервер решает всё сразу (D121): метры = сила + нажатие + ветер + добавка Турбо (ThrowRules.Shot),
-- зону и глубину приземления, удачу (лунной ночью ×2, D126), редкость особи (Мега — лучшая из двух), босса зоны и его
-- счётчик (D122). Доход крыши от босса не вырос — босс продаётся сразу, сумма — в ThrowResult (D125 п. 1).
-- Мини-обучение, шаги 1–3 (новичок ещё ставит первого монстра): ни Легендарных, ни босса, ни продажи (D125), ветер
-- только попутный.
-- Награда — капсула в руки на площадке (реестр: новая запись → Carried, граф §1 не меняется) или сразу продажа, если
-- её берёт фильтр авто-продажи игрока (приносит меньше порога). Повтор «Уже есть» — в музее стоит тот же вид, и доход
-- у него не меньше.
-- Выстрел: игрок летит сам — сервер ведёт его корень по Shared/FlightPath (те же время, дуга, откат и отскок, что у
-- Ловибума) от дула до места покоя, MoveGuard.Guide на время полёта; после — перенос в место покоя. Конец показа
-- (ThrowAction «Shown» или Show.RevealAfter) — перенос к воротам своего музея с монстром в руках (D101 шаг 11). Время показа
-- держит сервер (D128): «Shown» раньше Show.ShownShare длины показа ждёт до неё, до тех пор ни сесть в пушку, ни продать,
-- ни бросить ношу. Туда же, пока
-- трасса открыта, — и того, кто сам оказался в каньоне: пешком оттуда не выйти (rescue, D125 п. 1). Отмена заряда
-- (прыжок — ThrowAction «Cancel», истекло время, ночь) — выход рядом с пушкой без потерь; сесть снова — сойти с
-- полосы и зайти; выход из игры и
-- гибель в пушке или в полёте снимают всё тем же release. Атрибуты игрока: InCannon (в стволе), InFlight (летит).
-- Заряд виден всем (D101 шаг 9): у модели пушки — атрибуты ChargeAt, ChargePeriod, ChargePhase (шкала, пока игрок
-- заряжает); клиенты по ним поднимают и трясут ствол, ведут стрелку манометра и искрят фитилём.
-- Клиент только показывает: шкалу (ThrowState), полёт (ThrowFlight — всем, с ником) и экран выпадения (ThrowResult).
-- Без спойлера (владелец 2026-11-28): капсула в руках скрыта (у всех; атрибут Veiled — клиент её не оживляет, иначе
-- видны веки), объявления (босс, Легендарный) ждут — до конца показа у бросавшего (ThrowAction «Shown») или до
-- Show.RevealAfter секунд; запись профиля — сразу.
-- Порядок: все проверки → запись профиля (Ловибум, рекорд, монеты, босс) → реестр; отказ реестра откатывает запись,
-- между ними нет yield.
-- Ещё: продажа монстра из рук (ThrowAction «Sell» с uid ноши: кнопка и лавка SELL — SellShopService), фильтр авто-продажи
-- (SetAutoSell; кнопки нет — действия у клиента тоже нет), выбор босса для крыши; кнопка «To Cannon» (D116 п. 3) — перенос
-- за полосу броска на место своего участка: ThrowAction «ToCannon» без аргументов, правила отказа — Shared/ToCannonRules,
-- пауза между переносами — Throw.ToCannon.Pause; место занято (другой игрок рядом, твёрдая деталь, брошенный
-- монстр — и не твёрдый тоже) — ближайшее свободное вбок, не на полосу. Атрибуты игрока для клиента: CannonAt (точка
-- переноса), CannonReadyAt (время сервера, с которого снова можно), CannonDenied (время сервера последнего отказа).
-- Точка падения разбросана (Throw.Scatter): место покоя поперёк трассы, откат, дуга и отскок решает сервер и шлёт в
-- landing; глубина и удача — по месту покоя, зону откат не меняет.
-- ThrowService.Random — подмена случайных чисел по очереди (тесты и DEV): редкость, у Меги — вторая редкость, предмет, босс.
-- ThrowService.ForceWind — ветер следующих выстрелов, м (тесты и DEV); очередь Random его не касается.
-- ThrowService.Scale — подмена периода и начала шкалы (тесты): { period, phase }.
-- ThrowService.Clock — подмена часов паузы «To Cannon» (тесты).
-- ThrowService.People — подмена списка игроков, рядом с которыми «To Cannon» не ставит (тесты: тестовых нет в Players).
-- ThrowService.ForceItem — только Studio (записи D79): существо следующего броска (случайные числа тратятся как обычно).
-- ThrowService.ForceRarity — только Studio: редкость особи следующего броска (D100, записи и проверки).
-- ThrowService.HatchScale — множитель срока вылупления (D130), обычно 1; меняется только в Studio (тесты, записи, команда
-- ThrowHatch): 0 — монстр сразу открыт.
-- ThrowService.ForceLand — только Studio (проверка D80 п. 3 — камера у стены): x места покоя следующего броска, без
-- отката поперёк (клиент держит его в пределах каньона); глубина, удача и розыгрыш — как обычно.
-- Зависит от MoveGuard, NightService (ночь ждёт конца показа), PlotService (музей игрока), World/Models/Cannon, Shared/FlightPath,
-- DataService, PerkService (Fast Hatch, D143), BossService (копия босса для показа), RoofBossService (босс на крыше музея), StormService (гроза на весь сервер), ItemRegistry, CarryService, IncomeService, AnnounceService, TimeService, Remotes,
-- Shared/ThrowRules, CatchRules, TutorialRules, ToCannonRules, GuideRules, CaptureScene (длина показа), GameTime, NumberFormat, Config/Catch, Config/Throw, Config/Items,
-- Config/Rarities, World/MapLayout, Util/ItemFactory, Standing, Notify, Validate, RateLimiter, Log.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Shared = ReplicatedStorage.Shared
local CaptureScene = require(Shared.CaptureScene)
local CatchRules = require(Shared.CatchRules)
local FlightPath = require(Shared.FlightPath)
local GameConfig = require(Shared.Config.GameConfig)
local Items = require(Shared.Config.Items)
local Rarities = require(Shared.Config.Rarities)
local Throw = require(Shared.Config.Throw)
local GameTime = require(Shared.GameTime)
local GuideRules = require(Shared.GuideRules)
local HatchRules = require(Shared.HatchRules)
local Loc = require(Shared.Loc)
local NumberFormat = require(Shared.NumberFormat)
local Remotes = require(Shared.Remotes)
local ThrowRules = require(Shared.ThrowRules)
local ToCannonRules = require(Shared.ToCannonRules)
local TutorialRules = require(Shared.TutorialRules)
local Server = ServerScriptService.Server
local AnnounceService = require(Server.Services.AnnounceService)
local BossService = require(Server.Services.BossService)
local CarryService = require(Server.Services.CarryService)
local DataService = require(Server.Services.DataService)
local GymService = require(Server.Services.GymService)
local IncomeService = require(Server.Services.IncomeService)
local MoveGuard = require(Server.Services.MoveGuard)
local NightService = require(Server.Services.NightService)
local PerkService = require(Server.Services.PerkService)
local PlotService = require(Server.Services.PlotService)
local InventoryService = require(Server.Services.InventoryService)
local ShopService = require(Server.Services.ShopService)
local ItemRegistry = require(Server.Services.ItemRegistry)
local RoofBossService = require(Server.Services.RoofBossService)
local StormService = require(Server.Services.StormService)
local TimeService = require(Server.Services.TimeService)
local ItemFactory = require(Server.Util.ItemFactory)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local OwnerTest = require(Server.Util.OwnerTest)
local RateLimiter = require(Server.Util.RateLimiter)
local Standing = require(Server.Util.Standing)
local Validate = require(Server.Util.Validate)
local MapLayout = require(Server.World.MapLayout)
local Cannon = require(Server.World.Models.Cannon)

local ThrowService = {}

ThrowService.Random = nil :: (() -> number)?
ThrowService.Scale = nil :: { period: number, phase: number }?
ThrowService.Clock = nil :: (() -> number)?
ThrowService.People = nil :: (() -> { any })?
ThrowService.ForceItem = nil :: string?
-- Посадка в пушку («Board»), выход без выстрела («Left») и выстрел («Shot») — для обучения (задаёт GuideService, D104, D119).
ThrowService.OnGuide = nil :: ((player: any, event: string) -> ())?
ThrowService.OnShot = nil :: ((player: any, quality: number) -> ())? -- темп честного прогона (Util/HonestRun)
ThrowService.ForceRarity = nil :: string?
-- Просьба кнопки «Boss» владельца (D139): биом босса следующего подходящего броска. Действует только там, где testing().
ThrowService.NextBoss = {} :: { [any]: number }
ThrowService.HatchScale = 1
ThrowService.ForceWind = nil :: number?
ThrowService.ForceLand = nil :: number?

local FIGHT_LATE = 2 -- с: на столько в прошлое верим клиенту про начало боя с псом

type Session = {
	player: any,
	kind: string,
	startedAt: number, -- время сервера
	period: number,
	phase: number,
	token: number,
}

-- В пушке (D101, D102): модель пушки игрока, корень и как он был закреплён до посадки.
type Seat = { model: Model, root: BasePart, anchored: boolean }
-- В полёте: путь, время вылета (сервера), корень, его закрепление до посадки.
-- training — сила, которую даст приземление (D131), решена при выстреле
type Flight = { plan: FlightPath.Plan, at: number, root: BasePart, anchored: boolean, training: number }

local rng = Random.new()
local limiter = RateLimiter.new(GameConfig.RateLimits.Throw)
local sessions: { [any]: Session } = {}
local seats: { [any]: Seat } = {}
local flights: { [any]: Flight } = {}
-- D102: пушки на полосе (и после выстрела, пока не исчезли — их место занято); кто сейчас стоит на полосе.
local standing: { [Model]: true } = {}
local onStrip: { [any]: true } = {}
local tokens = 0
local itemsFolder: Folder? = nil
-- Ждут конца показа: скрытая капсула (что было видно до завесы) и объявления.
-- rest — где корень встал после полёта (перенос к музею — только оттуда, D101 шаг 13); ready — раньше этого времени
-- сервера показ не кончается (D128; полёта не было — nil), waiting — «Shown» пришёл раньше и ждёт ready.
type Pending = {
	part: BasePart?,
	saved: { [Instance]: any },
	announce: () -> (),
	token: number,
	rest: Vector3?,
	ready: number?,
	waiting: boolean?,
}
local pending: { [any]: Pending } = {}
-- Показ кончился, пока игрок ещё летел (ThrowService.Shown): перенос к музею — сразу после приземления, из точки rest.
local homeLater: { [any]: Vector3 } = {}
-- «To Cannon»: когда игроку снова можно (часы паузы — Clock или время сервера).
local cannonReady: { [any]: number } = {}
-- Когда игрок последний раз продал монстра из рук (os.clock) — JustSold.
local soldAt: { [any]: number } = {}

local function now(): number
	return workspace:GetServerTimeNow()
end

local function random(): number
	local hook = ThrowService.Random
	return if hook then hook() else rng:NextNumber()
end

local function count(): number
	local n = 0
	for _ in sessions do
		n += 1
	end
	return n
end

local function sendState(player: any, session: Session?)
	if not session then
		Remotes.FireClient(Remotes.Names.ThrowState, player, nil)
		return
	end
	Remotes.FireClient(Remotes.Names.ThrowState, player, {
		kind = session.kind,
		at = session.startedAt,
		period = session.period,
		phase = session.phase,
		timeout = Throw.Scale.Timeout,
	})
end

-- ── пушка (D102) ──────────────────────────────────────────────────────────────────────────────────────────────────
local cannonsFolder: Instance? = nil
local function holder(): Instance
	local f = cannonsFolder
	if f and f.Parent then
		return f
	end
	local found = workspace:FindFirstChild("Map", true)
	found = found and found:FindFirstChild("Cannons")
	if not found then
		found = Instance.new("Folder")
		found.Name = "Cannons"
		found.Parent = workspace
	end
	cannonsFolder = found
	return found :: Instance
end

-- Убрать пушку: у клиентов — облачко дыма (атрибут Vanish), через Cannon.VanishTime с сервер её удаляет; до того её
-- место занято (новая пушка не встанет поверх облачка).
local function vanish(model: Model?)
	if not model or not standing[model] or model:GetAttribute("Vanish") ~= nil then
		return
	end
	model:SetAttribute("Vanish", workspace:GetServerTimeNow())
	task.delay(Throw.Cannon.VanishTime, function()
		standing[model] = nil
		model:Destroy()
	end)
end

-- Заряд на пушке — всем (только вид): шкала игрока на атрибутах модели; session nil — снять.
local function showCharge(model: Model?, session: Session?)
	if not model or not model.Parent then
		return
	end
	model:SetAttribute("ChargeAt", if session then session.startedAt else nil)
	model:SetAttribute("ChargePeriod", if session then session.period else nil)
	model:SetAttribute("ChargePhase", if session then session.phase else nil)
end

-- Снять игрока с пушки или из полёта: шкала закрывается (Ловибум цел, если выстрела не было), корень — как был до
-- посадки, капкан и ведение сервером — прочь. exit — поставить рядом со своей пушкой (отмена заряда); без него —
-- выход из игры и гибель. Один путь для отмены и для выхода посреди полёта (решение владельца 2026-12-11).
local function release(player: any, exit: boolean)
	homeLater[player] = nil
	if sessions[player] then
		sessions[player] = nil
		sendState(player, nil)
	end
	local seat, flight = seats[player], flights[player]
	seats[player], flights[player] = nil, nil
	local held: any = seat or flight
	if not held then
		return
	end
	if seat then
		showCharge(seat.model, nil)
	end
	MoveGuard.Unpin(player)
	MoveGuard.Guide(player, false)
	player:SetAttribute("InCannon", nil)
	player:SetAttribute("InFlight", nil)
	local model = seat and seat.model
	local root, humanoid = Validate.GetLiveRoot(player)
	if exit and model and root and humanoid and root == held.root then
		local spot = Cannon.ExitPoint(model.WorldPivot) + Vector3.new(0, Standing.Height(root, humanoid), 0)
		MoveGuard.Teleport(player, CFrame.new(spot)) -- лицом к пушке (−z), за полосой
	end
	if held.root.Parent then
		held.root.Anchored = held.anchored
	end
	vanish(model) -- выход без выстрела, уход, гибель, ночь — пушка исчезает сразу
	if seat then
		onStrip[player] = nil -- вышел за полосу (или ушёл): следующий заход снова сажает
		local onGuide = ThrowService.OnGuide
		if onGuide then
			onGuide(player, "Left")
		end
	end
end

-- Показ броска ещё идёт (D128): до ready нельзя ни сесть в пушку, ни продать, ни бросить ношу — иначе быстрее всего
-- было бы сбросить персонажа в полёте.
local function showing(player: any): boolean
	local p = pending[player]
	return p ~= nil and p.ready ~= nil and now() < p.ready
end

-- Отказ посадки (сообщение) или nil.
local function boardRefusal(player: any): string?
	if not DataService.GetData(player) then
		return "Your save is still loading"
	end
	if flights[player] then
		return "You're still in flight"
	end
	if showing(player) then
		return "Finish catching first"
	end
	if GameTime.TrackClosed(TimeService.Current().phase) then
		return "The launch track is closed on Raid Night"
	end
	if player:GetAttribute("Catching") then
		return "Finish catching first"
	end
	if ItemRegistry.GetCarriedBy(player) then
		return "Your hands are full — carry away or sell the monster first"
	end
	-- капкан и нокаут (PvpService): пушка не должна снимать их и уносить от нападающих
	if player:GetAttribute("Snared") or player:GetAttribute("Knocked") or MoveGuard.IsPinned(player) then
		return "Not now — you can't move"
	end
	local root = Validate.GetLiveRoot(player)
	if not root or not MapLayout.OnThrowStrip(root.Position) then
		return "Step on the strip at the edge — the cannon will appear"
	end
	return nil
end

-- Посадка (D102): игрок на полосе — пушка у него (ближайшее свободное место), он в стволе у казны. true — сел. Отказ —
-- сообщение (сидящему и летящему — молча false).
function ThrowService.Board(player: any): boolean
	if seats[player] or flights[player] then
		return false
	end
	Cannon.Preload() -- меши набора (обычно уже загружены при постройке мира); дальше до посадки yield нет
	if seats[player] or flights[player] then
		return false
	end
	local reason = boardRefusal(player)
	if reason then
		Notify.Send(player, reason, "Stop")
		return false
	end
	local root = Validate.GetLiveRoot(player) :: BasePart
	local taken = {}
	for model in standing do
		if model:GetAttribute("OwnerUserId") == player.UserId then
			-- своя прежняя (после выстрела ещё не исчезла): уходит сейчас, её место — новой; у игрока одна пушка
			vanish(model)
			standing[model] = nil
		else
			table.insert(taken, model.WorldPivot.X)
		end
	end
	local x = MapLayout.CannonPlace(root.Position.X, taken)
	if not x then
		Notify.Send(player, "It's crowded at the edge — wait a moment", "Stop")
		return false
	end
	local model = Cannon.Build(MapLayout.CannonFrame(x), holder(), player.UserId, now())
	standing[model] = true
	seats[player] = { model = model, root = root, anchored = root.Anchored }
	MoveGuard.Teleport(player, Cannon.SeatFrame(model.WorldPivot)) -- в стволе у казны, головой к дулу
	root.Anchored = true
	MoveGuard.Pin(player)
	player:SetAttribute("InCannon", true)
	local onGuide = ThrowService.OnGuide
	if onGuide then
		onGuide(player, "Board")
	end
	return true
end

-- Полоса (D102): зашёл на полосу — посадка (отказ — раз за заход); сошёл — следующий заход снова сажает.
local function watchStrip(player: any)
	local root = Validate.GetLiveRoot(player)
	if not root or not MapLayout.OnThrowStrip(root.Position) then
		if not seats[player] then
			onStrip[player] = nil
		end
		return
	end
	if onStrip[player] then
		return
	end
	onStrip[player] = true
	ThrowService.Board(player)
end

-- Судная ночь кончилась (D119): кто простоял её на полосе, получил отказ за этот заход, и без новой отметки утром пушка
-- бы его не взяла. Только ночь: полные руки и нокаут — по-прежнему новый заход.
local function onPhase(phase: GameTime.Phase, before: GameTime.Phase)
	if not GameTime.TrackClosed(before) or GameTime.TrackClosed(phase) then
		return
	end
	for player in onStrip do
		if not seats[player] then
			onStrip[player] = nil
		end
	end
end

-- Выстрел: игрок из ствола — в полёт к месту покоя (решено сервером); training — сила за приземление (D131).
-- Возвращает данные полёта для клиентов или nil.
local function launch(
	player: any,
	zone: number,
	depth: number,
	landing: { [string]: number },
	training: number
): { [string]: any }?
	local seat = seats[player]
	local model = seat and seat.model
	local root, humanoid = Validate.GetLiveRoot(player)
	if not seat or not model or not root or not humanoid or root ~= seat.root then
		return nil
	end
	local from = Cannon.MuzzlePoint(model.WorldPivot)
	local rest = FlightPath.Landing(zone, depth, from.X, landing :: any)
	if not rest then -- полов зон на карте нет (не построены): по раскладке
		rest = Vector3.new(
			landing.x,
			MapLayout.Heights.Path,
			MapLayout.ZoneStartZ(zone) - math.clamp(depth, 0.02, 0.98) * MapLayout.ZoneLength(zone)
		)
	end
	local impact = FlightPath.Impact(rest :: Vector3, landing :: any, 0)
	local stand = Standing.Height(root, humanoid)
	local plan = FlightPath.Plan(from, impact, rest :: Vector3, stand, landing.arc, landing.bounce)
	seats[player] = nil
	showCharge(model, nil)
	task.delay(Throw.Cannon.VanishAfter, vanish, model) -- игрок уже вылетел: пушка исчезает с облачком
	MoveGuard.Guide(player, true) -- снимает и капкан
	flights[player] = { plan = plan, at = now(), root = root, anchored = seat.anchored, training = training }
	player:SetAttribute("InCannon", nil)
	player:SetAttribute("InFlight", true)
	local onGuide = ThrowService.OnGuide
	if onGuide then
		onGuide(player, "Shot")
	end
	root.CFrame = FlightPath.PoseAt(plan, 0)
	return {
		cannon = model, -- пушка (у всех — откат, кольца, дым у дула)
		from = from,
		impact = impact,
		rest = rest,
		stand = stand,
		flight = plan.flight,
		total = plan.total,
	}
end

local sendHome: (player: any, rest: Vector3?) -> () -- ниже: перенос к музею после показа

-- Приземлился: перенос в место покоя (отметка MoveGuard — там же), корень — как был до посадки.
local function land(player: any)
	local flight = flights[player]
	if not flight then
		return
	end
	flights[player] = nil
	MoveGuard.Guide(player, false)
	player:SetAttribute("InFlight", nil)
	local root = flight.root
	if root.Parent then
		local plan = flight.plan
		MoveGuard.Teleport(player, FlightPath.PoseAt(plan, plan.total))
		root.Anchored = flight.anchored
		Standing.Report(player, "Land")
	end
	if flight.training > 0 then
		GymService.Give(player, flight.training)
	end
	local rest = homeLater[player]
	if rest then
		homeLater[player] = nil
		sendHome(player, rest)
	end
end

-- Упал или сбежал в каньон (D125 п. 1): пешком оттуда не выйти, а с монстром в руках пушка не берёт — к воротам своего
-- музея, ноша едет с ним. Пока трасса открыта (ночью выводит NightService), игрок ниже края обрыва и ничем не занят:
-- пушка, полёт, показ, ожидание переноса. Краденое и обездвиженных не берёт sendHome. Только что перенесён сервером —
-- не раньше TransferGrace: запоздавшие пакеты ещё показывают его внизу.
local function rescue(player: any)
	local root = Validate.GetLiveRoot(player)
	if not root or root.Position.Y >= MapLayout.Heights.Ground or not MapLayout.InDangerZone(root.Position) then
		return
	end
	if
		GameTime.TrackClosed(TimeService.Current().phase)
		or MoveGuard.TransferredWithin(player, GameConfig.MoveGuard.TransferGrace)
		or seats[player]
		or flights[player]
		or pending[player]
		or homeLater[player]
		or player:GetAttribute("Catching")
		or player:GetAttribute("DevStage") -- сцена записей внизу (только Studio, DevTools)
	then
		return
	end
	sendHome(player, root.Position)
end

-- Шаг кадра: летящих ведёт сервер; погибшие и ушедшие (в стволе и в полёте) снимаются; вставшие на полосу садятся,
-- застрявшие в каньоне — домой.
local function stepCannons()
	local t = now()
	for _, player in Players:GetPlayers() do
		-- только что перенесён сервером: запоздавшие пакеты клиента на кадр ставят его куда угодно, хоть на полосу
		if not MoveGuard.TransferredWithin(player, GameConfig.MoveGuard.TransferGrace) then
			watchStrip(player)
		end
		rescue(player)
	end
	for player, flight in flights do
		local root = Validate.GetLiveRoot(player)
		if not root or root ~= flight.root or player.Parent == nil then
			release(player, false)
		elseif t - flight.at >= flight.plan.total then
			land(player)
		else
			root.CFrame = FlightPath.PoseAt(flight.plan, t - flight.at)
		end
	end
	for player, seat in seats do
		local root = Validate.GetLiveRoot(player)
		if not root or root ~= seat.root or player.Parent == nil then
			release(player, false)
		end
	end
end

-- Отказ начала броска (сообщение) или nil.
local function refusal(player: any, kind: any): string?
	local data = DataService.GetData(player)
	if not data then
		return "Your save is still loading"
	end
	if GameConfig.Throw.OldLoop and TutorialRules.IsActive(data) then
		return "Finish the tutorial first"
	end
	if sessions[player] then
		return "You're already launching"
	end
	if not CatchRules.IsKind(kind) then
		return "No such Catchaboom"
	end
	if GameTime.TrackClosed(TimeService.Current().phase) then
		return "The launch track is closed on Raid Night"
	end
	if player:GetAttribute("Catching") then
		return "Finish catching first"
	end
	if ItemRegistry.GetCarriedBy(player) then
		return "Your hands are full — carry away or sell the monster first"
	end
	if not seats[player] then
		return "Step on the strip at the edge — the cannon will appear"
	end
	if count() >= Throw.Pad.Places then
		return "It's crowded at the edge — wait a moment"
	end
	return nil
end

-- Завеса: скрыть всё видимое у капсулы (части, наклейки, подписи), запомнив, как было. Атрибут Veiled — клиенту: веки
-- красит он (CreatureController), под завесой не трогает. Ставится до появления капсулы в мире, снимает его reveal.
local function veil(part: BasePart): { [Instance]: any }
	local saved: { [Instance]: any } = {}
	local function hide(d: Instance)
		local o = d :: any
		if d:IsA("BasePart") or d:IsA("Decal") or d:IsA("Texture") then
			saved[d] = o.Transparency
			o.Transparency = 1
		elseif d:IsA("LayerCollector") or d:IsA("Highlight") or d:IsA("Light") or d:IsA("ParticleEmitter") then
			saved[d] = o.Enabled
			o.Enabled = false
		end
	end
	hide(part)
	for _, d in part:GetDescendants() do
		hide(d)
	end
	part:SetAttribute("Veiled", true)
	return saved
end

-- Показ у бросавшего кончился (или вышло время): капсула видна всем, объявления уходят.
-- После показа (D101 шаг 11): игрока переносит к воротам своего музея — монстр в руках (Carried) едет с ним, дальше
-- «Выставить». Точка — Throw.Cannon.Home в осях музея (начало — середина фасада на земле, вход в −z), высота — по земле
-- под ней; лицом к воротам. Не в пушке и не в полёте (новая посадка уже началась — не трогать); только от места
-- приземления rest (не дальше Cannon.HomeReach), не с краденым и не обездвиженным.
function sendHome(player: any, rest: Vector3?)
	local plot = PlotService.GetPlotOf(player)
	local root = Validate.GetLiveRoot(player)
	if not (plot and root and rest) or seats[player] or flights[player] then
		return
	end
	-- только с места приземления этого броска и с честной ношей: не бесплатный перенос (сброс, чужая кража, капкан)
	local uid = ItemRegistry.GetCarriedBy(player)
	local entry = uid and ItemRegistry.Get(uid)
	if
		(root.Position - rest).Magnitude > Throw.Cannon.HomeReach
		or (entry and entry.state ~= "Carried")
		or player:GetAttribute("Snared")
		or player:GetAttribute("Knocked")
		or MoveGuard.IsPinned(player)
	then
		return
	end
	local humanoid = (root.Parent :: Instance):FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return
	end
	local origin = plot.floorOrigin
	local home = Throw.Cannon.Home
	local above = origin * Vector3.new(home.X, home.Y + 12, home.Z)
	local hit = Standing.Ground(above, 40, root.Parent)
	local ground = if hit then hit.Position else origin * Vector3.new(home.X, home.Y - Throw.Cannon.HomeFloor, home.Z)
	local spot = ground + Vector3.new(0, Standing.Height(root, humanoid), 0)
	local inward = origin:VectorToWorldSpace(Vector3.new(0, 0, 1))
	local face = Vector3.new(inward.X, 0, inward.Z)
	MoveGuard.Teleport(player, CFrame.lookAt(spot, spot + (if face.Magnitude > 1e-3 then face.Unit else Vector3.zAxis)))
	player:SetAttribute("HomeAt", spot) -- клиент держит затемнение, пока не окажется здесь
	Standing.Report(player, "Home")
end

-- Свободно ли место x за полосой броска (z — Throw.ToCannon.Z) для игрока: ближе Apart по земле нет другого живого
-- игрока, в объёме персонажа нет твёрдой детали (брошенный монстр). Объём — от Lift над землёй: земля не помеха;
-- нетвёрдого брошенного монстра (музей ×3, Carry.DropSolid = false) деталь не покажет — он считается по реестру;
-- персонажи — не помеха как детали (живых считает расстояние, свой и погибшие не мешают). Соседа, которого «To Cannon»
-- перенёс меньше TransferGrace с назад, сервер может ещё видеть на прежней точке (запоздавшие пакеты, MoveGuard) —
-- занята и точка его переноса. t — сейчас по часам паузы.
local function spotFree(player: any, root: BasePart, t: number): (x: number) -> boolean
	local cfg = Throw.ToCannon
	local hook = ThrowService.People
	local everyone = Players:GetPlayers()
	local others: { Vector3 } = {}
	local ignore: { Instance } = { workspace.Terrain, root.Parent :: Instance }
	for _, other in everyone do -- и при подмене People: персонаж настоящего игрока — тоже не деталь
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	for _, other in if hook then hook() else everyone do
		if other ~= player and other.Character then
			table.insert(ignore, other.Character) -- тестовых нет в Players
			local near = Validate.GetLiveRoot(other)
			if near then
				table.insert(others, near.Position)
				local ready, at = cannonReady[other], other:GetAttribute("CannonAt")
				if ready and at and t - (ready - cfg.Pause) < GameConfig.MoveGuard.TransferGrace then
					table.insert(others, at)
				end
			end
		end
	end
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true -- только твёрдые: ноша в чужих руках и подписи не мешают
	params.CollisionGroup = root.CollisionGroup
	params.MaxParts = 1
	local lying: { ToCannonRules.Lying } = {}
	if not GameConfig.Carry.DropSolid then
		for _, part in ItemRegistry.GetOnMapParts() do
			if part.Parent then
				table.insert(lying, ToCannonRules.Lying(part.CFrame, part.Size))
			end
		end
	end
	local y = MapLayout.Heights.Ground + cfg.Lift + cfg.Body.Y / 2
	return function(x: number): boolean
		for _, p in others do
			if Vector3.new(p.X - x, 0, p.Z - cfg.Z).Magnitude < cfg.Apart then
				return false
			end
		end
		for _, item in lying do
			if ToCannonRules.Covered(x, cfg.Z, cfg.Body, item) then
				return false
			end
		end
		return #workspace:GetPartBoundsInBox(CFrame.new(x, y, cfg.Z), cfg.Body, params) == 0
	end
end

-- «To Cannon» (D116 п. 3): перенос за полосу броска на место своего участка, лицом к уровням; место занято — вбок по x
-- (ToCannonRules.FreeX), занято всё — на своё место. Клиент только просит: место, расстояние, руки и паузу считает
-- сервер. true — перенёс; отказ — сообщение.
function ThrowService.ToCannon(player: any): boolean
	local data = DataService.GetData(player)
	local root, humanoid = Validate.GetLiveRoot(player)
	local hook = ThrowService.Clock
	local t = if hook then hook() else now()
	local cfg = Throw.ToCannon
	local reason = ToCannonRules.Refusal({
		phase = TimeService.Current().phase,
		guide = if data then GuideRules.StepOf(data) else nil,
		alive = root ~= nil,
		seated = seats[player] ~= nil or sessions[player] ~= nil,
		flying = flights[player] ~= nil,
		showing = pending[player] ~= nil or player:GetAttribute("Catching") ~= nil,
		carrying = ItemRegistry.GetCarriedBy(player) ~= nil,
		stuck = MoveGuard.IsPinned(player)
			or player:GetAttribute("Snared") ~= nil
			or player:GetAttribute("Knocked") ~= nil,
		distance = if root then ToCannonRules.Distance(root.Position, MapLayout.ThrowEdge) else 0,
		wait = (cannonReady[player] or t) - t,
	}, cfg.Far - cfg.Slack)
	if reason == "Hands" and player:GetAttribute("CarryingItemId") == nil then
		reason = "Wait" -- сдача краденого: с рук уже снято, журнал ещё пишется — переноса нет, но руки пусты
	end
	if reason or not root or not humanoid then
		local text = ToCannonRules.Texts[reason or "Dead"]
		if text then
			Notify.Send(player, text, "Stop")
		end
		player:SetAttribute("CannonDenied", now()) -- клиент снимает затемнение сразу
		return false
	end
	local plot = PlotService.GetPlotOf(player)
	local base = ToCannonRules.SpotX(plot and plot.index, MapLayout.Cannons.count, MapLayout.Cannons.gap)
	local x = ToCannonRules.FreeX(base, cfg.SideStep, cfg.SideMax, spotFree(player, root, t)) -- до переноса yield нет
	local spot = Vector3.new(x, MapLayout.Heights.Ground + Standing.Height(root, humanoid), cfg.Z)
	cannonReady[player] = t + cfg.Pause
	MoveGuard.Teleport(player, CFrame.lookAt(spot, spot - Vector3.zAxis))
	player:SetAttribute("CannonReadyAt", now() + cfg.Pause)
	player:SetAttribute("CannonAt", spot) -- клиент держит затемнение, пока не окажется здесь
	return true
end

-- Снять завесу с капсулы: видна всем, как была. Второй вызов ничего не делает.
local function unveil(p: any)
	for d, v in p.saved do
		local o = d :: any
		if d.Parent or d == p.part then
			if d:IsA("BasePart") or d:IsA("Decal") or d:IsA("Texture") then
				o.Transparency = v
			else
				o.Enabled = v
			end
		end
	end
	table.clear(p.saved)
	if p.part then
		p.part:SetAttribute("Veiled", nil) -- после деталей: у клиента веки оживают не раньше, чем видно тело
	end
end

-- Показ кончился: капсула видна всем, объявления уходят; home — и перенос к музею (конец показа у бросавшего или
-- запасной таймер; не при новом выстреле и не при выходе из игры).
local function reveal(player: any, home: boolean?)
	local p = pending[player]
	if not p then
		return
	end
	pending[player] = nil
	if not seats[player] then
		onStrip[player] = nil -- стоял на полосе, пока шёл показ, и получил отказ: теперь пушка его возьмёт
	end
	if home and p.rest then
		if flights[player] then
			homeLater[player] = p.rest -- ещё летит: перенос — сразу после приземления (land)
		else
			sendHome(player, p.rest)
		end
	end
	RoofBossService.Show(player) -- новый босс встаёт на крышу только после показа (без спойлера)
	unveil(p)
	p.announce()
end

-- «Fight» от клиента (D140): у бросавшего начался бой с псом — в этот миг at (часы сервера) у всех начинается гроза. Один раз за
-- показ и не раньше, чем бой мог начаться по длине первого акта; врёт про время — в пределах FIGHT_LATE секунд назад.
local function fightBegan(player: any, at: any): boolean
	local p = pending[player]
	local t = now()
	if not p or not p.fight or p.storm or not p.fightFrom or t < p.fightFrom then
		return false
	end
	p.storm = true
	local own = if type(at) == "number" and at == at then at else t
	return StormService.Start(player, math.clamp(own, t - FIGHT_LATE, t))
end

-- «Clouds» от клиента (D140): в конце боя экран бросавшего закрыт тучами — игрок с монстром в руках едет к своему музею,
-- а в миг strikeAt (часы сервера) молния ставит пса на крышу. Один раз за показ и не раньше ready. Остальное — по «Shown»:
-- второй перенос там не случится, игрок уже далеко от места приземления (HomeReach).
local function clouds(player: any, strikeAt: any): boolean
	local p = pending[player]
	if not p or not p.fight or p.clouds or showing(player) then
		return false
	end
	p.clouds = true
	local cfg = Throw.Show.BossFight
	local t = now()
	local own = if type(strikeAt) == "number" and strikeAt == strikeAt then strikeAt else t + cfg.Roof - cfg.Clouds
	if p.rest and not flights[player] then
		sendHome(player, p.rest)
	end
	unveil(p)
	RoofBossService.Strike(player, math.clamp(own, t, t + 2 * (cfg.Roof - cfg.Clouds)))
	return true
end

-- «Shown» от клиента: показ у него кончился. Раньше ready — ждём до него, один раз (D128: время показа держит сервер).
local function shown(player: any)
	local p = pending[player]
	if not p or p.waiting then
		return
	end
	if not showing(player) then
		reveal(player, true)
		return
	end
	p.waiting = true
	task.delay((p.ready :: number) - now(), function()
		if pending[player] == p then
			reveal(player, true)
		end
	end)
end

-- Полёт виден всем (ник над Ловибумом): каждому игроку сервера и бросавшему (тестового игрока нет в Players).
local function broadcastFlight(player: any, payload: { [string]: any })
	local sent = false
	for _, other in Players:GetPlayers() do
		Remotes.FireClient(Remotes.Names.ThrowFlight, other, payload)
		sent = sent or other == player
	end
	if not sent then
		Remotes.FireClient(Remotes.Names.ThrowFlight, player, payload)
	end
end

local function bossKey(biome: number): string
	return "Z" .. biome
end

-- Ветер выстрела, м: свои случайные числа — очередь тестов (Random) не сбивается. learning — шаги обучения 1–3: только
-- попутный (D125 п. 2), подмену ForceWind это не меняет.
local function gust(learning: boolean): number
	local wind = ThrowRules.WindMetres(rng:NextNumber(), rng:NextNumber())
	return ThrowService.ForceWind or (if learning then math.abs(wind) else wind)
end

-- Повтор «Уже есть»: в музее игрока стоит тот же вид, и доход у него не меньше income («Смысл игры», ч. 4).
local function hasSame(player: any, itemId: string, income: number): boolean
	for _, uid in ItemRegistry.GetOwnedBy(player.UserId) do
		local entry = ItemRegistry.Get(uid)
		if
			entry
			and entry.itemId == itemId
			and entry.state == "Displayed"
			and IncomeService.Of(itemId, entry.rarity, entry.zone) >= income
		then
			return true
		end
	end
	return false
end

-- Studio или тестовый сервер владельца: здесь действует просьба NextBoss, а бой с псом идёт и при Live = false (D139).
local function testing(): boolean
	return OwnerTest.IsTestServer() or game:GetService("RunService"):IsStudio()
end

-- Второй акт пса — бой (D139) или прежний: решается один раз, в миг броска. В подготовку к Судной ночи и у R6 — прежний.
-- workspace.BossFightOff = true (ставить на сервере) — прежний везде.
local function fightAllowed(player: any, biome: number): boolean
	local cfg = Throw.Show.BossFight
	local phase = TimeService.Current().phase
	if cfg.Bosses[biome] ~= true or phase == "Preparation" or phase == "DoomNight" then
		return false
	end
	local _, humanoid = Validate.GetLiveRoot(player)
	if not humanoid or humanoid.RigType ~= Enum.HumanoidRigType.R15 then
		return false -- R6: клипа нет
	end
	return (cfg.Live or testing()) and workspace:GetAttribute("BossFightOff") ~= true
end

-- Бросок состоялся: position — место маркера на шкале 0…1. Все проверки заново — между шкалой и нажатием прошло время.
local function resolve(session: Session, position: number)
	local player = session.player
	if sessions[player] ~= session then
		return
	end
	sessions[player] = nil
	sendState(player, nil)
	local data = DataService.GetData(player)
	local throw = DataService.Throw(player)
	if not data or not throw then
		return
	end
	if GameTime.TrackClosed(TimeService.Current().phase) then
		Notify.Send(player, "The launch track is closed on Raid Night", "Stop")
		return
	end
	if ItemRegistry.GetCarriedBy(player) then
		Notify.Send(player, "Hands full — launch canceled", "Stop")
		return
	end
	local kind = session.kind

	-- расчёт: дальность, зона, удача, розыгрыш (сервер)
	local learning = GuideRules.Learning(GuideRules.StepOf(data)) -- D122: без Легендарных и босса
	local shot = ThrowRules.Shot(data.strength, position, kind, gust(learning))
	local distance = shot.total
	local zone, hit, extra = ThrowRules.Landing(distance)
	-- зона трассы — ступень биома (D86): коллекция и босс — биома, удача и шанс босса — ступени, доход — зоны (D122)
	local biome, stage = ThrowRules.Biome(zone), ThrowRules.StageOf(zone)
	-- разброс (владелец 2026-12-02): поперёк трассы, дуга, отскок и откат — свои случайные числа (не очередь тестов
	-- ThrowService.Random); удача — по глубине места покоя
	local scatter =
		ThrowRules.Scatter(rng:NextNumber(), rng:NextNumber(), rng:NextNumber(), rng:NextNumber(), rng:NextNumber())
	local spread = Throw.Scatter.Side * MapLayout.TrackHalf
	local x, rollX, rollZ, depth = ThrowRules.Rest(
		scatter.side * MapLayout.TrackHalf,
		hit,
		MapLayout.ZoneLength(zone),
		spread,
		scatter.roll,
		scatter.angle
	)
	local landing = { x = x, rollX = rollX, rollZ = rollZ, arc = scatter.arc, bounce = scatter.bounce }
	local forcedX = ThrowService.ForceLand
	if forcedX and game:GetService("RunService"):IsStudio() then
		landing.x, landing.rollX = forcedX, 0 -- только Studio: Ловибум ложится у стены (камера сбоку, D80), один бросок
		ThrowService.ForceLand = nil
	end
	local moon = TimeService.Current().phase == "Night" -- D126: фаза — в момент нажатия
	local luck = ThrowRules.Luck(depth, stage, extra, moon)
	-- D100: редкость особи (D37 + удача; Мега — лучшая из двух розыгрышей), вид — по долям зоны (D113, ThrowRules.Pool)
	local rarity = ThrowRules.RollCreature(biome, luck, stage, random(), learning)
	for _ = 2, ThrowRules.Rolls(kind) do
		rarity = ThrowRules.Better(rarity, ThrowRules.RollCreature(biome, luck, stage, random(), learning))
	end
	local rolled = ThrowRules.RollItem(zone, random())
	if not rolled then
		Notify.Send(player, "This zone isn't open yet", "Stop")
		return
	end
	local itemId: string = rolled
	local forced = ThrowService.ForceItem
	if forced and game:GetService("RunService"):IsStudio() and Items[forced] then
		itemId = forced -- только Studio: существо для записи сцены поимки, один бросок
		ThrowService.ForceItem = nil
	end
	local forcedRarity = ThrowService.ForceRarity
	if forcedRarity and game:GetService("RunService"):IsStudio() and table.find(Rarities.Order, forcedRarity) then
		rarity = forcedRarity -- только Studio: редкость особи для записи и проверок, один бросок
		ThrowService.ForceRarity = nil
	end
	InventoryService.EnsurePreview(itemId, rarity) -- модель монстра для показа поимки у клиента (ItemPreviews)
	local key = bossKey(biome)
	local boss, meter = ThrowRules.BossStep(throw.bossMeter[key], random(), stage)
	if learning then
		boss, meter = false, throw.bossMeter[key] or 0
	end
	local asked = if testing() and not learning then ThrowService.NextBoss[player] else nil
	if asked == biome then
		boss, meter = true, throw.bossMeter[key] or 0 -- счётчик босса просьба не меняет
	end
	local fight = boss and fightAllowed(player, biome)
	if boss and not forcedX then
		landing.x = ThrowRules.BossSide(landing.x, spread) -- сцене босса нужна вся ширина трассы (D138)
	end
	local chance = ThrowRules.Chance(biome, luck, kind, rarity, stage, learning) -- «1 из N» — шанс редкости особи
	local income = IncomeService.Of(itemId, rarity, zone)
	local duplicate = hasSame(player, itemId, income)
	local price = ThrowRules.SellPrice(income)
	local sold = not learning and ThrowRules.AutoSell(throw.autoSell, income, rarity)

	-- профиль: Ловибум, рекорд, монеты за авто-продажу, босс и его счётчик
	if not DataService.SpendLovibum(player, kind) then
		Notify.Send(player, "No such Catchaboom — buy one in the Shop", "Stop")
		return
	end
	local oldRecord, oldRoof, oldRoofIncome = throw.record, throw.roof, IncomeService.RoofOf(player)
	local oldZone, oldMeter = throw.bossZone[key], throw.bossMeter[key]
	local isRecord = distance > throw.record
	if isRecord then
		throw.record = distance
	end
	if sold then
		DataService.AddCoins(player, price)
	end
	if boss then
		-- модель босса для сцены поимки у клиента (BossPreviews): собрана при старте (Init); здесь — запас, без ожидания:
		-- между записью профиля и реестром нет yield
		task.spawn(BossService.Preview, biome)
		throw.bosses[key] = (throw.bosses[key] or 0) + 1
		throw.bossZone[key] = math.max(oldZone or zone, zone) -- доход босса — от лучшей зоны (D122)
		-- на крышу сам встаёт босс с большим доходом (D122)
		if not oldRoof or IncomeService.BossOf(throw, biome) > IncomeService.BossOf(throw, oldRoof) then
			throw.roof = biome
		end
	end
	throw.bossMeter[key] = if meter > 0 then meter else nil
	-- доход крыши не вырос (D125 п. 1) — босс продаётся: цена — по зоне этой поимки, а не по лучшей его зоне
	local bossPrice = if boss and IncomeService.RoofOf(player) <= oldRoofIncome
		then ThrowRules.SellPrice(IncomeService.BossAt(zone))
		else nil

	-- реестр: капсула в руки (если не продана)
	local uid: string? = nil
	local hidden: BasePart? = nil
	local saved: { [Instance]: any } = {}
	if not sold then
		local part = ItemFactory.Create(itemId, rarity)
		saved = veil(part) -- до конца показа капсулу не видит никто (иначе приз виден до полёта)
		hidden = part
		local root = Validate.GetLiveRoot(player)
		part.Anchored = true
		part.CFrame = if root then root.CFrame * CFrame.new(0, 0, -3) else CFrame.new(MapLayout.ThrowSpot)
		part.Parent = itemsFolder or workspace
		-- вылупление (D130): срок — от цены и пропуска Fast Hatch (D143), раз и навсегда; на шагах обучения 1–3 монстр сразу открыт
		local scale = if game:GetService("RunService"):IsStudio() then ThrowService.HatchScale else 1
		local hatchAt = if learning or scale <= 0
			then nil
			else now() + HatchRules.Seconds(price) * scale * PerkService.Hatch(player)
		local created = ItemRegistry.CreateReward(itemId, part, biome, rarity, zone, hatchAt, kind)
		if not ItemRegistry.Transition(created, "Carried", { carrier = player }) then
			-- откат записи профиля: Ловибум, рекорд, босс и его счётчик возвращаются как были
			ItemRegistry.Discard(created, "бросок: капсулу не удалось выдать")
			part:Destroy()
			DataService.RefundLovibum(player, kind)
			throw.record, throw.roof, throw.bossMeter[key] = oldRecord, oldRoof, oldMeter
			if boss then
				throw.bosses[key] = if throw.bosses[key] > 1 then throw.bosses[key] - 1 else nil
				throw.bossZone[key] = oldZone
			end
			Notify.Send(player, "Couldn't give you the monster — your Catchaboom is back", "Stop")
			return
		end
		CarryService.RegisterMapItem(created, part)
		CarryService.AttachCarried(player, created)
		uid = created
	end

	-- просьба «Boss» исполнена: только после выдачи монстра — ни отказ, ни откат её не съедают
	if asked == biome then
		ThrowService.NextBoss[player] = nil
	elseif asked then
		Notify.Send(player, ("Boss is waiting: land in zones %d–%d"):format(asked * 4 - 3, asked * 4), "Info")
	end
	player:SetAttribute("ThrowRecord", math.floor(throw.record + 0.5))
	if bossPrice then
		DataService.AddCoins(player, bossPrice) -- монстр уже выдан: отката после этого нет
	end
	if sold or bossPrice then
		player:SetAttribute("Coins", data.coins)
	end
	if boss then
		IncomeService.Handlers.Refresh(player)
	end
	reveal(player) -- прошлая завеса (если клиент не сообщил) — снимается сейчас
	tokens += 1
	local token = tokens
	pending[player] = {
		part = hidden,
		saved = saved,
		fight = fight,
		token = token,
		announce = function()
			-- D100: Легендарная особь — строкой вверху у всех на сервере; босс — на все серверы
			if boss then
				AnnounceService.BossWon(player, biome)
			else
				AnnounceService.RarityWon(player, rarity, itemId)
			end
		end,
	}
	local longer = if fight then CaptureScene.BossDuration(true) - CaptureScene.BossDuration(false) else 0
	task.delay(Throw.Show.RevealAfter + longer, function()
		local p = pending[player]
		if p and p.token == token then
			reveal(player, true)
		end
	end)
	DataService.RequestSave(player)
	ShopService.Sync(player) -- запас Ловибумов и монеты — клиенту
	Log.Debug(
		"ThrowService",
		("%s: %s — %d м (сила %d, нажатие %d, вид %d, ветер %d), зона %d (глубина %.2f, x %.1f, удача ×%.2f), %s «%s»%s%s"):format(
			player.Name,
			kind,
			distance,
			shot.power,
			shot.press,
			shot.turbo,
			shot.wind,
			zone,
			depth,
			landing.x,
			luck,
			itemId,
			Rarities.Names[rarity],
			if sold then (" — продано за %d"):format(price) else "",
			if bossPrice then " + БОСС (продан)" elseif boss then " + БОСС" else ""
		)
	)
	-- сила за полёт (D131) — один раз, до выстрела: выстрел на шаге 6 кончает обучение, а за него силы ещё нет
	local quality = ThrowRules.Quality(position) -- звук выстрела и надпись PERFECT
	local seconds = if quality >= 1 then Throw.Training.Perfect else Throw.Training.Land
	local training = if GuideRules.StepOf(data) == GuideRules.Done then GymService.Gain(player, seconds) else 0
	local path = launch(player, zone, depth, landing, training) -- игрок из ствола — в полёт (D101)
	if ThrowService.OnShot then
		ThrowService.OnShot(player, quality)
	end
	local flight = flights[player]
	local p = pending[player]
	if path and flight and p then
		p.rest = flight.plan.rest
		local show = CaptureScene.Duration(CaptureScene.Tier({ rarity = rarity }))
		p.fightFrom = flight.at + flight.plan.flight + Throw.Show.ShownShare * show
		if boss then
			show += CaptureScene.BossDuration(fight)
		end
		p.ready = flight.at + flight.plan.flight + Throw.Show.ShownShare * show
	end
	local at = now()
	broadcastFlight(player, {
		user = player.UserId,
		name = player.DisplayName or player.Name,
		vip = player:GetAttribute("VIP"), -- D143: золотой след
		kind = kind,
		distance = distance,
		shot = shot, -- D121: слагаемые дальности, целые метры { power, press, turbo, wind, total, least }
		zone = zone,
		depth = depth,
		landing = landing, -- место покоя поперёк, откат, дуга и отскок — решены сервером
		quality = quality, -- сила нажатия (D77)
		at = at,
		cannon = path, -- D101: пушка, дуло, удар, покой, рост корня, время полёта и с откатом (сервер ведёт корень)
	})
	Remotes.FireClient(Remotes.Names.ThrowResult, player, {
		at = at,
		kind = kind,
		quality = quality,
		distance = distance,
		shot = shot, -- D121: из чего сложилась дальность (строка итога)
		zone = zone,
		biome = biome,
		depth = depth,
		stage = stage, -- ступень биома I–IV (D76, D86: ступень зоны)
		landing = landing,
		luck = luck,
		itemId = itemId,
		rarity = rarity, -- редкость особи (D100)
		chance = chance,
		oneIn = ThrowRules.OneIn(chance),
		income = income,
		duplicate = duplicate,
		sold = sold,
		price = price,
		uid = uid,
		boss = if boss then biome else nil, -- номер биома босса
		bossFight = if fight then true else nil, -- второй акт — бой (D139)
		ready = if fight and p then p.ready else nil, -- до этого мига сервер держит показ, часы GetServerTimeNow
		bossPrice = bossPrice, -- босс продан за столько монет; nil — встал на крышу (D125 п. 1)
		record = isRecord and oldRecord > 0, -- «NEW RECORD!»: первый бросок в жизни профиля — не рекорд
		training = if path and training > 0 then training else nil, -- сила за приземление (D131)
		cannon = path, -- D101: полёт игрока (то же, что в ThrowFlight)
	})
end

-- Начать бросок: шкала пошла. Выбранный вид кончился — заряжен Бум (D121). true — началось.
function ThrowService.Start(player: any, kind: any): boolean
	local reason = refusal(player, kind)
	if reason then
		Notify.Send(player, reason, "Stop")
		return false
	end
	if not CatchRules.Has(DataService.Lovibums(player), kind) then
		Notify.Send(player, Loc.Msg("Throw.NoneLeft", Loc.Name(CatchRules.Config.Names[kind])), "Info")
		kind = CatchRules.Config.Free
	end
	local scale = ThrowService.Scale
	local jitter = (rng:NextNumber() * 2 - 1) * Throw.Scale.PeriodJitter
	tokens += 1
	local session: Session = {
		player = player,
		kind = kind,
		startedAt = now(),
		period = if scale then scale.period else Throw.Scale.Period + jitter,
		phase = if scale then scale.phase else 0, -- бегунок начинает снизу
		token = tokens,
	}
	sessions[player] = session
	sendState(player, session)
	local seat = seats[player]
	showCharge(if seat then seat.model else nil, session)
	task.delay(Throw.Scale.Timeout, function()
		if sessions[player] == session then
			ThrowService.Cancel(player) -- не нажал: шкала закрывается, Ловибум цел
		end
	end)
	return true
end

-- Нажатие: claimed — момент нажатия по оценке клиента (время сервера). true — бросок состоялся.
function ThrowService.Press(player: any, claimed: any): boolean
	local session = sessions[player]
	if not session then
		return false
	end
	local t = ThrowRules.PressTime(now(), claimed)
	local position = ThrowRules.ScalePosition(t - session.startedAt, session.period, session.phase)
	resolve(session, position)
	if seats[player] then
		release(player, true) -- выстрела не было (отказ в розыгрыше): выход рядом с пушкой
	end
	return true
end

-- Отменить заряд до выстрела (прыжок, истекло время, ночь): шкала закрывается, Ловибум не тратится,
-- игрок выходит рядом с пушкой. В полёте не действует.
function ThrowService.Cancel(player: any)
	if not flights[player] then
		release(player, true)
	end
end

-- Сидит ли игрок в пушке / летит ли.
function ThrowService.InCannon(player: any): boolean
	return seats[player] ~= nil
end

function ThrowService.Flying(player: any): boolean
	return flights[player] ~= nil
end

-- Идёт ли у игрока шкала.
function ThrowService.Throwing(player: any): boolean
	return sessions[player] ~= nil
end

-- Продать монстра из рук: монеты — доход особи за SellSeconds секунд. Краденое, учебное существо и любое на шагах
-- обучения 1–3 (D125) не продаются. wanted — uid, который игрок видел у кнопки: в руках уже не он — отказ (второе нажатие
-- не продаёт следующего); nil — того, что в руках (DevTools, тесты).
function ThrowService.SellCarried(player: any, wanted: string?): boolean
	local data = DataService.GetData(player)
	local uid = ItemRegistry.GetCarriedBy(player)
	if wanted and uid ~= wanted then
		return false
	end
	local entry = uid and ItemRegistry.Get(uid)
	if not data or not uid or not entry or entry.state ~= "Carried" or entry.carrier ~= player then
		Notify.Send(player, "You have no monster to sell", "Stop")
		return false
	end
	local tutorial = GameConfig.Throw.OldLoop and DataService.Tutorial(player) -- D103: обучение выключено — не замок
	if (tutorial and tutorial.uid == uid) or GuideRules.Learning(GuideRules.StepOf(data)) then
		Notify.Send(player, GuideRules.Texts.NoSell, "Stop")
		return false
	end
	local price = ThrowRules.SellPrice(IncomeService.Of(entry.itemId, entry.rarity, entry.zone))
	if not DataService.AddCoins(player, price) then
		return false
	end
	if not CarryService.LoseCarried(player, "продано") then
		DataService.AddCoins(player, -price)
		return false
	end
	soldAt[player] = os.clock()
	player:SetAttribute("Coins", data.coins)
	DataService.RequestSave(player)
	Notify.Send(
		player,
		Loc.Msg("Inventory.Sold", Loc.Name(Items[entry.itemId].displayName), NumberFormat.Short(price)),
		"Go"
	)
	return true
end

-- Продал ли игрок монстра из рук только что (Sell.AfterSale с) — всё равно, кнопкой или в лавке.
function ThrowService.JustSold(player: any): boolean
	return os.clock() - (soldAt[player] or -math.huge) < GameConfig.Sell.AfterSale
end

-- Фильтр авто-продажи («Смысл игры», ч. 4; кнопки нет): { below = доход, монет в секунду } — всё, что приносит меньше;
-- nil или не та запись — выключить (ThrowRules.SellFilter).
function ThrowService.SetAutoSell(player: any, filter: any): boolean
	local throw = DataService.Throw(player)
	if not throw then
		return false
	end
	throw.autoSell = ThrowRules.SellFilter(filter)
	DataService.RequestSave(player)
	return true
end

-- Какой из своих боссов стоит на крыше (zone — биом босса, который у игрока есть).
function ThrowService.SetRoof(player: any, zone: any): boolean
	local throw = DataService.Throw(player)
	if not throw or type(zone) ~= "number" or zone ~= math.floor(zone) or (throw.bosses[bossKey(zone)] or 0) < 1 then
		Notify.Send(player, "You don't have this boss", "Stop")
		return false
	end
	throw.roof = zone
	IncomeService.Handlers.Refresh(player)
	RoofBossService.Show(player)
	DataService.RequestSave(player)
	return true
end

local function onAction(player: any, action: any, a: any)
	if not limiter:Allow(player) then
		return
	end
	if action == "Start" then
		ThrowService.Start(player, a)
	elseif action == "Press" then
		ThrowService.Press(player, a)
	elseif action == "Cancel" then
		ThrowService.Cancel(player)
	elseif action == "Sell" then
		if showing(player) then
			Notify.Send(player, "Finish catching first", "Stop")
		elseif type(a) == "string" then -- без uid — не наш клиент
			ThrowService.SellCarried(player, a)
		end
	elseif action == "Roof" then
		ThrowService.SetRoof(player, a)
	elseif action == "Shown" then
		shown(player) -- показ кончился: капсула видна, объявления уходят, игрок — к своему музею
	elseif action == "Fight" then
		fightBegan(player, a) -- D140: начался бой с псом — гроза на весь сервер
	elseif action == "Clouds" then
		clouds(player, a) -- D140: конец боя, камера в тучах
	elseif action == "ToCannon" then
		ThrowService.ToCannon(player) -- D116: аргументы клиента не читаются
	else
		Log.Warn(
			"ThrowService",
			("%s: неизвестное действие %s — отклонено"):format(
				player.Name,
				tostring(action)
			)
		)
	end
end

-- Игрок вышел (в том числе из пушки или посреди полёта): шкала снимается, Ловибум не тратится, если выстрела не было;
-- выстрел уже записан в профиль.
function ThrowService.OnPlayerRemoving(player: any)
	onStrip[player] = nil
	cannonReady[player] = nil
	soldAt[player] = nil
	ThrowService.NextBoss[player] = nil
	release(player, false)
	sessions[player] = nil
	reveal(player) -- вышел во время показа: объявления всё равно уходят
end

-- Начало боя с псом (тесты; клиент шлёт ThrowAction «Fight»). true — гроза началась.
function ThrowService.FightBegan(player: any, at: any): boolean
	return fightBegan(player, at)
end

-- Перенос из туч (тесты; клиент шлёт ThrowAction «Clouds»). true — исполнен.
function ThrowService.Clouds(player: any, strikeAt: any): boolean
	return clouds(player, strikeAt)
end

-- Показ кончился сразу, не дожидаясь ready (тесты и DevTools; клиент шлёт ThrowAction «Shown»).
function ThrowService.Shown(player: any)
	reveal(player, true)
end

-- Ждёт ли бросок конца показа (капсула скрыта, объявления не ушли).
function ThrowService.Veiled(player: any): boolean
	return pending[player] ~= nil
end

function ThrowService.Init()
	local folder = Instance.new("Folder")
	folder.Name = "ThrowItems"
	folder.Parent = workspace
	itemsFolder = folder
	-- копии боссов трассы — заранее: сборка ждёт меши из сети
	task.spawn(function()
		for biome = 1, ThrowRules.Biome(#GameConfig.Zones) do
			BossService.Preview(biome)
		end
	end)
	game:GetService("RunService").Heartbeat:Connect(stepCannons)
	Remotes.Get(Remotes.Names.ThrowAction).OnServerEvent:Connect(onAction)
	Players.PlayerRemoving:Connect(ThrowService.OnPlayerRemoving)
	CarryService.IsShowing = showing
	NightService.IsThrowing = function(player: any): boolean
		return flights[player] ~= nil or pending[player] ~= nil
	end
	TimeService.OnPhaseChanged(function(state, previous)
		if previous then
			onPhase(state.phase, previous.phase)
		end
		if GameTime.TrackClosed(state.phase) then -- Судная ночь: трасса закрыта, начатые шкалы и сидящие в стволе снимаются
			local out = {}
			for player in sessions do
				out[player] = true
			end
			for player in seats do
				out[player] = true
			end
			for player in out do
				ThrowService.Cancel(player)
				Notify.Send(player, "The launch track is closed on Raid Night", "Stop")
			end
		end
	end)
end

-- Для серверных тестов.
ThrowService.Handlers = {
	Action = onAction,
	Session = function(player: any): Session?
		return sessions[player]
	end,
	-- полёт игрока (путь и время вылета) и мгновенное приземление — тестам, чтобы не ждать полёт
	Flight = function(player: any): Flight?
		return flights[player]
	end,
	Land = land,
	Pending = function(
		player: any
	): Pending? -- показ: где ждём и до какого времени (ready)
		return pending[player]
	end,
	Step = stepCannons,
	Watch = watchStrip, -- D102: заход на полосу (тесты — подставные игроки не в Players)
	Rescue = rescue, -- D125: застрял в каньоне
	Phase = onPhase, -- смена фазы: новая, прежняя
	Reset = function()
		for player in seats do
			release(player, false)
		end
		for player in flights do
			release(player, false)
		end
		-- пушки — сразу и все, вместе с исчезающими (облачко VanishTime): иначе пушка следующего теста встала бы в
		-- 14 стадах от игрока, а проверка граней видела бы прежние пушки на том же месте (полный прогон П5, 2026-12-13)
		table.clear(standing)
		for _, model in holder():GetChildren() do
			model:Destroy()
		end
		table.clear(onStrip)
		table.clear(cannonReady)
	end,
}

return ThrowService
