-- Честный прогон (D133), только Studio: пока стоит атрибут Workspace.HonestRun, команды DevTools, которые переносят
-- персонажа, перематывают время или подставляют результат, отвечают отказом, а в журнал строками [Honest] идут смены фаз —
-- с тем, тихая ли ночь и почему (сколько хозяев можно грабить и сколько игроков могут красть). Падения, пол и переносы
-- пишет клиент (HonestRunController). Порядок прогона — docs/HONEST_RUN.md.
--   Refuse(command) → причина отказа или nil; Init() — подписки (зовёт DevTools.Init).
-- Зависит от QuietNightService, TimeService, Shared/GameTime.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameTime = require(ReplicatedStorage.Shared.GameTime)
local Server = ServerScriptService.Server
local QuietNightService = require(Server.Services.QuietNightService)
local TimeService = require(Server.Services.TimeService)

-- Что можно и в честном прогоне: шаги, нажатия и кнопка игры «To Cannon». Остальное — отказ.
local ALLOWED = { DevWalk = true, ThrowPress = true, ToCannon = true, CannonCancel = true }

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

function HonestRun.Init()
	TimeService.OnPhaseChanged(phase)
	workspace:GetAttributeChangedSignal("HonestRun"):Connect(function()
		print("[Honest] самописец " .. (if HonestRun.On() then "включён" else "выключен"))
		phase(TimeService.Current())
	end)
end

return HonestRun
