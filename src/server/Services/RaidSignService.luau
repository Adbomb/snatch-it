-- Знак над музеем в Судную ночь (D126 п. 10): OPEN, DOOR, SAFE, ROBBED или EMPTY. Решает сервер: атрибут RaidSign
-- модели участка (вид — RaidRules.Sign), его видят все; рисует и прячет у своего музея клиент (RaidSignController).
-- Пока вор снимает или несёт монстра — уже ROBBED (D127): второму вору здесь ничего не взять; вора сбили — снова OPEN.
-- Знака нет вне Судной ночи (и в лунную), у участка без хозяина и пока профиль хозяина грузится. Взлом, начало и конец
-- кражи и снятая защита меняют знак сразу (RaidService.Changed), остальное (вход, продажа, шаг обучения) — раз в
-- GameConfig.Theft.SignSeconds.
-- Зависит от DataService, DefenseService, PlotService, RaidService, TheftService, TimeService, Shared/GameTime,
-- Shared/RaidRules, GameConfig, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local GameTime = require(ReplicatedStorage.Shared.GameTime)
local RaidRules = require(ReplicatedStorage.Shared.RaidRules)
local Server = ServerScriptService.Server
local DataService = require(Server.Services.DataService)
local DefenseService = require(Server.Services.DefenseService)
local PlotService = require(Server.Services.PlotService)
local RaidService = require(Server.Services.RaidService)
local TheftService = require(Server.Services.TheftService)
local TimeService = require(Server.Services.TimeService)
local Log = require(Server.Util.Log)

local ATTRIBUTE = "RaidSign"

local RaidSignService = {}

local queued = false

local function signOf(plot: PlotService.Plot, now: number): RaidRules.Sign?
	local owner = plot.owner
	if not owner or GameTime.TheftPhase(now) ~= "Open" or not DataService.GetData(owner) then
		return nil
	end
	local reason, door = RaidService.Block(owner, GameTime.DoomEventId(now)), DefenseService.Door(owner).closed
	if reason == nil and not door and TheftService.IsRobbed(owner.UserId) then
		return "Robbed" -- кража ещё идёт: в профиле потери нет, поэтому Block молчит
	end
	return RaidRules.Sign(reason, door)
end

local function refresh()
	local now = GameTime.Now()
	for _, plot in PlotService.GetPlots() do
		local ok, sign = pcall(signOf, plot, now) -- ошибка в одном профиле не гасит знаки остальных
		if not ok then
			Log.Warn("RaidSignService", ("участок %d: %s"):format(plot.index, tostring(sign)))
		end
		plot.model:SetAttribute(ATTRIBUTE, if ok then sign else nil)
	end
end

function RaidSignService.Init()
	TimeService.OnPhaseChanged(refresh)
	RaidService.OnChanged(function()
		if queued then
			return
		end
		queued = true
		-- когда тот, кто позвал, всё записал; несколько событий кадра — один пересчёт
		task.defer(function()
			queued = false
			refresh()
		end)
	end)
	task.spawn(function()
		while true do
			task.wait(GameConfig.Theft.SignSeconds)
			if TimeService.Current().phase == "DoomNight" then
				refresh()
			end
		end
	end)
end

return RaidSignService
