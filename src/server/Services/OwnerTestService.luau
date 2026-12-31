-- Тестовый режим владельца: действия (решение владельца 2026-11-16; где и что разрешено — Util/OwnerTest).
-- Действия принимает только владелец места (сервер проверяет каждый раз: владелец, вид сервера, пауза между
-- действиями), остальным они ничего не делают. Два входа с одним обработчиком:
--   кнопка «Тест» в HUD владельца (Controllers/OwnerTestController, RemoteEvent OwnerTest — имя действия) —
--     добавлена 2026-11-17: на телефоне чат неудобен или недоступен, из-за чего дракона было не открыть;
--   команды чата (Player.Chatted): /test, /goto, /fight [N], /win, /day, /night, /exit, /help.
-- Обычный сервер подтверждённого DEV-места: Test — перенос на новый резервный тестовый сервер.
-- Тестовый сервер: Goto — к спящему дракону; Fight — бой за предмет Slot (HP бойца и босса только этого боя —
-- GameConfig.OwnerTest, профиль, сила и числа боя не меняются); /fight N — с боссом зоны N (1…10, решение владельца
-- 2026-11-24: для проверки боссов 5–9), без числа и кнопкой — с боссом OwnerTest.Zone (дракон); Win — HP босса 1 и
-- боец на место WinAt (следующий удар — победа); Day и Night — переход к фазе (бой ночью не начинается);
-- Exit — на обычный сервер. Приёмка музея ×3 (владелец 2026-12-24), только кнопками:
--   Fill — «Fill museums»: свой музей — 10-й уровень и настоящие монстры на всех свободных местах (Util/OwnerTestProfile),
--     музеи без хозяина — показ MuseumFill (Util/DevRoof). Повтор ничего не добавляет;
--   Raid — сосед, которого можно ограбить (Services/NeighborService, D136; повтор — тот же, монстров снова четыре), и время —
--     за RaidLead секунд до подготовки к Судной ночи. Профиль владельца не трогает;
--   Tutorial — профиль новичка и мини-обучение с шага 1, игрок — на точку появления; ночью, в подготовку и под
--     конец дня наступает новый день (иначе шаги закрыты). В бою и в полёте — отказ.
--   Boss — следующий бросок владельца, упавший в зоны 1–4, встречает Junkyard Dog (D139): просьба ThrowService.NextBoss.
--     Дальность, зона, рекорд и счётчик босса — настоящие; упал дальше — просьба ждёт. На шагах обучения 1–3 — отказ.
--   Storm — гроза на весь сервер без боя (Services/StormService, D140): посмотреть её и послушать. Профиль не трогает.
--   Passes — все 7 пропусков магазина включить или выключить (D143 п. 16): сам создатель места — обычный игрок, бесплатные
--     пропуска Roblox у него не действуют (Services/StoreService).
-- Fill, Tutorial и Boss пишут в профиль, сила от Passes туда попадёт, а соседа Raid можно обокрасть, поэтому, кроме вида сервера, все требуют профиль в
-- памяти (OwnerTestProfile.Is): с настоящим — отказ. Пока одно из них идёт, другие ждут (busy).
-- На тестовом сервере все профили — в памяти (Main: PlayerSession.Join с mock), поэтому ни бой, ни награда, ни
-- что-либо ещё не попадает в сохранения. Владельцу ставится атрибут игрока OwnerTest = "Normal" | "Test" — по нему
-- клиент показывает кнопку (сам атрибут прав не даёт).
-- Зависит от Util/OwnerTest, Util/OwnerTestProfile, Util/DevRoof, BattleService, BossLootService,
-- BossService, DataService, MoveGuard, NeighborService, StoreService, StormService, ThrowService, TimeService, World/MapLayout, GameConfig, Shared/GameTime,
-- Shared/Remotes, Util/Notify, Util/Log.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local TeleportService = game:GetService("TeleportService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local GuideRules = require(ReplicatedStorage.Shared.GuideRules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Server = ServerScriptService.Server
local BattleService = require(Server.Services.BattleService)
local BossLootService = require(Server.Services.BossLootService)
local BossService = require(Server.Services.BossService)
local DataService = require(Server.Services.DataService)
local MoveGuard = require(Server.Services.MoveGuard)
local NeighborService = require(Server.Services.NeighborService)
local StoreService = require(Server.Services.StoreService)
local StormService = require(Server.Services.StormService)
local ThrowService = require(Server.Services.ThrowService)
local TimeService = require(Server.Services.TimeService)
local DevRoof = require(Server.Util.DevRoof)
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local OwnerTest = require(Server.Util.OwnerTest)
local OwnerTestProfile = require(Server.Util.OwnerTestProfile)
local MapLayout = require(Server.World.MapLayout)

local OwnerTestService = {}

local lastAction: { [Player]: number } = {}
local teleporting: { [Player]: boolean } = {}
local busy: { [Player]: boolean } = {} -- идёт Fill, Raid или Tutorial: они меняют профили и длятся дольше паузы

local HELP =
	"Тест: кнопка «Тест» или чат — /goto, /fight, /fight 1…10, /win, /day, /night, /exit"
-- команда чата → действие
local CHAT = {
	["/test"] = "Test",
	["/goto"] = "Goto",
	["/fight"] = "Fight",
	["/win"] = "Win",
	["/day"] = "Day",
	["/night"] = "Night",
	["/exit"] = "Exit",
	["/help"] = "Help",
}

-- Перенос владельца: на новый резервный сервер (reserve) или на обычный сервер места.
local function teleport(player: Player, reserve: boolean)
	if teleporting[player] then
		return
	end
	teleporting[player] = true
	local options = Instance.new("TeleportOptions")
	options.ShouldReserveServer = reserve
	local ok, err = pcall(function()
		TeleportService:TeleportAsync(game.PlaceId, { player }, options)
	end)
	if not ok then
		teleporting[player] = nil
		Log.Warn("OwnerTestService", "перенос не удался: " .. tostring(err))
		Notify.Send(player, "Перенос не удался, попробуйте ещё раз", "Stop")
	end
end

-- Поставить персонажа в точку at осей босса (x — левый бок, z — вперёд), лицом к боссу.
local function standAt(player: Player, boss: any, at: Vector2): boolean
	local character = player.Character
	if not character then
		return false
	end
	local point = boss.root.CFrame:PointToWorldSpace(Vector3.new(at.X, 0, at.Y))
	local y = boss.home.Position.Y + 3
	local look = Vector3.new(boss.root.Position.X, y, boss.root.Position.Z)
	character:PivotTo(CFrame.lookAt(Vector3.new(point.X, y, point.Z), look))
	return true
end

-- Места бойца у босса зоны zone (GameConfig.OwnerTest.Spots, иначе DefaultSpot).
local function spotOf(zone: number): { FightAt: Vector2?, WinAt: Vector2? }
	local cfg = GameConfig.OwnerTest
	return cfg.Spots[zone] or cfg.DefaultSpot
end

-- HP только этого боя и место бойца (нет места — боец остаётся, где стоит).
local function setUp(fight: any, hp: number?, bossHp: number, at: Vector2?)
	if hp then
		fight.hp, fight.maxHp = hp, hp
		fight.player:SetAttribute("BattleMaxHP", hp)
	end
	fight.bossHp, fight.bossMax = bossHp, bossHp
	fight.boss.model:SetAttribute("MaxHP", bossHp)
	if at then
		standAt(fight.player, fight.boss, at)
	end
end

-- К спящему дракону: посмотреть модель, текстуры и ауру без боя.
local function goTo(player: Player)
	local cfg = GameConfig.OwnerTest
	if BattleService.Handlers.FightOf(player) then
		Notify.Send(player, "Идёт бой: «Победа» завершит его", "Stop")
		return
	end
	local boss = BossService.Get(cfg.Zone)
	if not boss or not standAt(player, boss, cfg.ViewAt) then
		Notify.Send(player, "Дракона или персонажа нет", "Stop")
		return
	end
	Notify.Send(player, "Король-дракон перед вами", "Go")
end

-- Тестовый бой с боссом зоны zone (нет — OwnerTest.Zone). Зоны без боя отказывает BattleService.Begin.
local function startFight(player: Player, zone: number?)
	local cfg = GameConfig.OwnerTest
	zone = zone or cfg.Zone
	if BattleService.Handlers.FightOf(player) then
		Notify.Send(player, "Бой уже идёт: «Победа» завершит его", "Stop")
		return
	end
	local _, part = BossLootService.SlotItem(zone :: number, cfg.Slot)
	local character = player.Character
	if not part or not character then
		Notify.Send(player, "Нет предмета у босса или персонажа", "Stop")
		return
	end
	character:PivotTo(CFrame.new(part.Position + Vector3.new(0, 3, 5)))
	task.wait(0.3)
	local fight = BattleService.Begin(player, zone :: number, cfg.Slot)
	if fight then -- отказ Begin уже сообщил игроку
		setUp(fight, cfg.FightHp, cfg.BossHp, spotOf(zone :: number).FightAt)
		Notify.Send(
			player,
			("Тестовый бой с боссом %d начат (в сохранения не попадает)"):format(
				zone :: number
			),
			"Go"
		)
	end
end

local function win(player: Player)
	local fight = BattleService.Handlers.FightOf(player)
	if not fight then
		Notify.Send(player, "Сначала начните бой", "Stop")
		return
	end
	setUp(fight, nil, 1, spotOf(fight.zone).WinAt)
	Notify.Send(player, "У босса 1 HP — следующий удар побеждает", "Go")
end

-- Действие, которое пишет в профиль или ставит соседа: только с профилем в памяти и по одному. Ошибка внутри не
-- оставляет busy.
local function withProfile(player: Player, action: (Player) -> ())
	if busy[player] then
		Notify.Send(player, "Подождите: прошлое действие ещё идёт", "Stop")
		return
	end
	if not DataService.GetData(player) then
		Notify.Send(player, "Профиль ещё загружается", "Stop")
		return
	end
	if not OwnerTestProfile.Is(player) then
		Notify.Send(player, "Отказ: профиль настоящий, тест его не меняет", "Stop")
		return
	end
	busy[player] = true
	local ok, err = pcall(action, player)
	busy[player] = nil
	if not ok then
		Log.Warn("OwnerTestService", "действие не выполнено: " .. tostring(err))
		Notify.Send(
			player,
			"Не получилось, подробности в журнале сервера",
			"Stop"
		)
	end
end

-- «Fill museums»: свой музей — настоящими монстрами, музеи без хозяина — показом.
local function fillMuseums(player: Player)
	Notify.Send(player, "Заполняю музеи…", "Info")
	local own = OwnerTestProfile.Fill(player)
	if not own then
		Notify.Send(player, "Профиль или участок не готов", "Stop")
		return
	end
	local shown = DevRoof.FillFree()
	Notify.Send(
		player,
		("Готово: у вас новых монстров %d, музеев с показом заполнено %d"):format(
			own,
			shown
		),
		"Go"
	)
end

-- «Raid», время: до подготовки к Судной ночи — RaidLead секунд.
local function raid(player: Player)
	local lead = GameConfig.OwnerTest.RaidLead
	local state = TimeService.SkipTo("Preparation", lead)
	Notify.Send(
		player,
		if state
			then ("Подготовка к Судной ночи — через %d с"):format(lead)
			else "Не получилось",
		"Info"
	)
end

-- «Raid» целиком: сначала сосед — защиту он ставит в начале подготовки, — потом время.
local NO_NEIGHBOR = {
	NoPlot = "Нет свободного участка для соседа",
	NotEntered = "Сосед не вошёл, попробуйте ещё раз",
	NotStocked = "Музей соседа не готов, попробуйте ещё раз",
}
local function raidNeighbor(player: Player)
	local refusal = NeighborService.Ensure(player)
	if refusal then
		Notify.Send(player, NO_NEIGHBOR[refusal], "Stop")
		return
	end
	raid(player)
end

-- «Tutorial»: игрок — новичок с пустым профилем в памяти, мини-обучение — с шага 1.
local function tutorial(player: Player)
	if BattleService.Handlers.FightOf(player) then
		Notify.Send(player, "Идёт бой: «Победа» завершит его", "Stop")
		return
	end
	if ThrowService.Flying(player) or ThrowService.Veiled(player) then
		Notify.Send(player, "Дождитесь конца броска", "Stop")
		return
	end
	ThrowService.Cancel(player) -- сидит в пушке или ждёт возврата к музею после броска
	if not OwnerTestProfile.Restart(player) then
		Notify.Send(player, "Профиль или участок не готов", "Stop")
		return
	end
	-- в Судную ночь закрыта трасса, в подготовку — экспонаты: шаги обучения не пройти, поэтому наступает день; и если дня осталось
	-- мало (сразу после «Raid»)
	local now, state = GameTime.Now(), TimeService.Current()
	if
		GameTime.IsNight(state.phase)
		or GameTime.ExhibitLock(now)
		or state.endsAt - now < GameConfig.OwnerTest.TutorialDay
	then
		TimeService.SkipTo("Day", -(GameConfig.Time.DeliveryGrace + 1))
	end
	-- из перестроенного музея — туда, где появляется новичок, лицом к полосе (Spawn, World/WorldBuilder)
	MoveGuard.Teleport(player, CFrame.new(MapLayout.Spawn.position + Vector3.new(0, 3, 0)))
	Notify.Send(
		player,
		"Обучение — с первого шага, профиль как у новичка",
		"Go"
	)
end

-- «Boss»: следующий подходящий бросок встречает босса NextBoss (D139).
local function nextBoss(player: Player)
	local data = DataService.GetData(player)
	if not data or GuideRules.Learning(GuideRules.StepOf(data)) then
		Notify.Send(
			player,
			"Сначала пройдите обучение: на шагах 1–3 боссов нет",
			"Stop"
		)
		return
	end
	ThrowService.NextBoss[player] = GameConfig.OwnerTest.NextBoss
	Notify.Send(player, "Босс ждёт: бросьте в зоны 1–4", "Go")
end

-- «Passes»: все пропуска магазина (D143 п. 16).
local function togglePasses(player: Player)
	local on = StoreService.TogglePasses(player)
	Notify.Send(
		player,
		if on
			then "Пропуска включены: сила ×16, деньги ×2, быстрое вылупление, VIP"
			else "Пропуска выключены: вы обычный игрок",
		if on then "Go" else "Info"
	)
end

-- Действие владельца на сервере вида kind; zone — номер босса для Fight (/fight N, уже проверен). Чужой игрок,
-- неизвестное действие, слишком частое или не для этого вида сервера — ничего не происходит.
local function run(player: Player, action: string, kind: OwnerTest.Kind, zone: number?)
	if not OwnerTest.IsOwner(player) then
		return
	end
	local now = os.clock()
	if now - (lastAction[player] or -math.huge) < GameConfig.OwnerTest.CommandCooldown then
		return
	end
	lastAction[player] = now
	if kind == "Normal" then
		if action == "Test" then
			Notify.Send(player, "Перенос на тестовый сервер…", "Info")
			teleport(player, true)
		end
		return
	end
	if kind ~= "Test" then
		return
	end
	if action == "Goto" then
		goTo(player)
	elseif action == "Fight" then
		startFight(player, zone)
	elseif action == "Win" then
		win(player)
	elseif action == "Day" or action == "Night" then
		local state = TimeService.SkipTo(action :: any, 0)
		Notify.Send(player, if state then "Фаза: " .. state.phase else "Не получилось", "Info")
	elseif action == "Fill" then
		withProfile(player, fillMuseums)
	elseif action == "Raid" then
		withProfile(player, raidNeighbor)
	elseif action == "Tutorial" then
		withProfile(player, tutorial)
	elseif action == "Boss" then
		withProfile(player, nextBoss)
	elseif action == "Passes" then
		withProfile(player, togglePasses)
	elseif action == "Storm" then
		local on = StormService.Start(nil)
		Notify.Send(
			player,
			if on then "Гроза началась" else "Перед Судной ночью грозы нет",
			"Info"
		)
	elseif action == "Exit" then
		Notify.Send(player, "Перенос на обычный сервер…", "Info")
		teleport(player, false)
	elseif action == "Help" then
		Notify.Send(player, HELP, "Info")
	end
end

-- Номер босса после /fight: целое 1…число зон; другое число или лишний текст — команда не выполняется.
local function zoneArg(rest: string): (boolean, number?)
	if rest == "" then
		return true, nil
	end
	local n = tonumber(string.match(rest, "^(%d%d?)$"))
	if n and n >= 1 and n <= #GameConfig.Biomes then
		return true, n
	end
	return false, nil
end

local function onChat(player: Player, message: string)
	local command, rest = string.match(message, "^%s*(/%S+)%s*(.-)%s*$")
	local action = CHAT[string.lower(command or "")]
	if not action then
		return
	end
	local zone: number? = nil
	if action == "Fight" then
		local ok, n = zoneArg(rest or "")
		if not ok then
			if OwnerTest.IsOwner(player) and OwnerTest.ServerKind() == "Test" then
				Notify.Send(
					player,
					("Номер босса — от 1 до %d: /fight 5"):format(#GameConfig.Biomes),
					"Stop"
				)
			end
			return
		end
		zone = n
	end
	run(player, action, OwnerTest.ServerKind(), zone)
end

-- Запрос кнопки HUD: клиент присылает только имя действия.
local function onRemote(player: Player, action: any)
	if type(action) ~= "string" or #action > 12 then
		return
	end
	run(player, action, OwnerTest.ServerKind())
end

local function watch(player: Player)
	if OwnerTest.IsOwner(player) then
		player:SetAttribute("OwnerTest", OwnerTest.ServerKind()) -- клиент покажет кнопку «Тест»
	end
	player.Chatted:Connect(function(message: string)
		onChat(player, message)
	end)
end

-- Владелец вошёл на тестовый сервер (Main, после загрузки профиля в памяти).
function OwnerTestService.Welcome(player: Player)
	Notify.Send(
		player,
		"Тестовый сервер владельца: прогресс здесь не сохраняется",
		"Info"
	)
	Notify.Send(
		player,
		"Кнопка «Тест» слева (на телефоне — внутри «…», в обучении — после Skip): дракон, бой, день и ночь, музеи, Судная ночь, обучение",
		"Info"
	)
end

function OwnerTestService.Init()
	local kind = OwnerTest.ServerKind()
	if kind == "Off" then
		return -- Studio, режим выключен или чужое место: ничего не создаётся, запросы никто не слушает
	end
	Remotes.Get(Remotes.Names.OwnerTest).OnServerEvent:Connect(onRemote)
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		lastAction[player] = nil
		teleporting[player] = nil
		busy[player] = nil
	end)
	TeleportService.TeleportInitFailed:Connect(function(player: Player, result, message: string)
		teleporting[player] = nil
		Log.Warn("OwnerTestService", ("перенос не начался: %s %s"):format(tostring(result), message))
		Notify.Send(player, "Перенос не удался, попробуйте ещё раз", "Stop")
	end)
	Log.Debug("OwnerTestService", "Тестовый режим владельца: сервер " .. kind)
end

-- Для серверных тестов (Raid — только время, соседа ставит Run).
OwnerTestService.Handlers = {
	OnChat = onChat,
	OnRemote = onRemote,
	Run = run,
	StartFight = startFight,
	GoTo = goTo,
	Win = win,
	Boss = function(player: Player)
		withProfile(player, nextBoss)
	end,
	Fill = function(player: Player)
		withProfile(player, fillMuseums)
	end,
	Raid = raid,
	Tutorial = function(player: Player)
		withProfile(player, tutorial)
	end,
	ZoneArg = zoneArg,
}

return OwnerTestService
