-- Честный прогон (D133), только Studio: пока стоит атрибут Workspace.HonestRun, команды DevTools, которые переносят
-- персонажа, перематывают время или подставляют результат, отвечают отказом, а в журнал строками [Honest] идут смены фаз —
-- с тем, тихая ли ночь и почему (сколько хозяев можно грабить и сколько игроков могут красть). Падения, пол и переносы
-- пишет клиент (HonestRunController). Раз в минуту — строка [Pace] на игрока: выстрелы, PERFECT, секунды у гантели, сила,
-- доход, монеты, гантель, музей, рекорд. Порядок прогона — docs/HONEST_RUN.md.
--   Refuse(command) → причина отказа или nil; Init() — подписки (зовёт DevTools.Init).
-- Зависит от DataService, GymService, QuietNightService, ThrowService, TimeService, Shared/GameTime,
-- Shared/ThrowRules, Config/GameConfig (Dev.PaceSeconds).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local ThrowRules = require(ReplicatedStorage.Shared.ThrowRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local QuietNightService = require(Server.Services.QuietNightService)
local ThrowService = require(Server.Services.ThrowService)
local TimeService = require(Server.Services.TimeService)

-- Что можно и в честном прогоне: шаги, нажатия и кнопка игры «To Cannon». Остальное — отказ.
-- DevStore — покупка без Robux, разрешена владельцем для прогона магазина (D143 п. 13).
local ALLOWED = { DevWalk = true, ThrowPress = true, ToCannon = true, CannonCancel = true, DevStore = true }

local HonestRun = {}

function HonestRun.On(): boolean
	return workspace:GetAttribute("HonestRun") == true
end

function HonestRun.Refuse(command: string?): string?
	if HonestRun.On() and not ALLOWED[command or ""] then
		return ("отказ: идёт честный прогон, «%s» в нём запрещено"):format(
			tostring(command)
		)
	end
	return nil
end

local function phase(state: GameTime.State)
	if HonestRun.On() then
		print(
			("[Honest] %.1f с · фаза %s, день %d, круг %d · тихий круг: %s · музеев %d, можно грабить %d, могут красть %d"):format(
				workspace.DistributedGameTime,
				state.phase,
				state.day,
				state.cycle,
				if GameTime.Quiet() == state.cycle then "да" else "нет",
				QuietNightService.Reason()
			)
		)
	end
end

-- Темп одного игрока с начала прогона.
type Pace = { shots: number, perfect: number, gym: number }
local paces: { [Player]: Pace } = {}

local function paceOf(player: Player): Pace
	local pace = paces[player] or { shots = 0, perfect = 0, gym = 0 }
	paces[player] = pace
	return pace
end

local function writePace(player: Player, minute: number)
	local data = DataService.GetData(player)
	if not data then
		return
	end
	local pace = paceOf(player)
	print(
		("[Pace] %d мин · выстрелов %d, PERFECT %d · у гантели %d с · сила %d (зона %d) · доход %d/с · монет %d · гантель %d · музей %d · рекорд %d м"):format(
			minute,
			pace.shots,
			pace.perfect,
			math.floor(pace.gym + 0.5),
			data.strength,
			ThrowRules.ReachZone(data.strength),
			player:GetAttribute("Income") or 0, -- с боссом на крыше, как видит игрок
			data.coins,
			data.dumbbellLevel,
			data.museumLevel,
			math.floor(DataService.Throw(player).record + 0.5)
		)
	)
end

-- Пока прогон идёт: секунды у гантели (атрибут Training) копятся каждую секунду, строка — раз в PaceSeconds.
local function keepPace()
	paces = {}
	local began = os.clock()
	local last, written = began, 0
	while HonestRun.On() do
		task.wait(1)
		local now = os.clock()
		for _, player in Players:GetPlayers() do
			if player:GetAttribute("Training") then
				paceOf(player).gym += now - last
			end
		end
		last = now
		local count = math.floor((now - began) / GameConfig.Dev.PaceSeconds)
		if count > written then
			written = count
			for _, player in Players:GetPlayers() do
				writePace(player, math.floor((now - began) / 60 + 0.5))
			end
		end
	end
end

function HonestRun.Init()
	TimeService.OnPhaseChanged(phase)
	ThrowService.OnShot = function(player: any, quality: number)
		if HonestRun.On() then
			local pace = paceOf(player)
			pace.shots += 1
			pace.perfect += if quality >= 1 then 1 else 0
		end
	end
	local function switched()
		print("[Honest] самописец " .. (if HonestRun.On() then "включён" else "выключен"))
		phase(TimeService.Current())
		if HonestRun.On() then
			task.spawn(keepPace)
		end
	end
	workspace:GetAttributeChangedSignal("HonestRun"):Connect(switched)
	if HonestRun.On() then -- атрибут поставили раньше, чем запустился сервер
		task.defer(switched)
	end
end

return HonestRun
