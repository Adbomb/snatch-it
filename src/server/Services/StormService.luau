-- Гроза на весь сервер, пока игрок бьётся с Junkyard Dog (D140 п. 2–6). Сервер держит только «когда»: атрибуты ReplicatedStorage
-- StormAt — часы сервера в начале грозы, StormBy — UserId бросившего (0 — команда проверки), StormCut — с какого мига она уходит
-- раньше времени (подготовка к Судной ночи). Небо, дождь, молнии и музыку каждый клиент считает сам (Controllers/StormController),
-- поэтому вошедший посреди грозы видит и слышит её с этого же места. Новая гроза — отсчёт заново.
-- Зовёт ThrowService в начале боя; без боя — DevTools «Storm» и кнопка «Storm» тестового сервера.
-- Зависит от TimeService, Config/BossStorm, Config/GameConfig, Loc, Util/Notify, Util/Log.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Cfg = require(ReplicatedStorage.Shared.Config.BossStorm)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Loc = require(ReplicatedStorage.Shared.Loc)
local Server = ServerScriptService.Server
local Log = require(Server.Util.Log)
local Notify = require(Server.Util.Notify)
local TimeService = require(Server.Services.TimeService)

local StormService = {}

StormService.Audience = nil :: (() -> { any })? -- тесты: кому сообщать о начале грозы

local BOSS_ZONE = 1 -- бой D139 — только с Junkyard Dog

local function now(): number
	return workspace:GetServerTimeNow()
end

local function calm(phase: string): boolean
	return phase ~= "Preparation" and phase ~= "DoomNight"
end

-- Когда кончится идущая гроза (nil — её нет).
function StormService.Over(): number?
	local at = ReplicatedStorage:GetAttribute("StormAt")
	if type(at) ~= "number" then
		return nil
	end
	local cut = ReplicatedStorage:GetAttribute("StormCut")
	local over = if type(cut) == "number" then math.min(at + Cfg.Length, cut + Cfg.Cut) else at + Cfg.Length
	return if now() < over then over else nil
end

-- Идёт ли гроза и с какого мига.
function StormService.At(): number?
	return if StormService.Over() then ReplicatedStorage:GetAttribute("StormAt") else nil
end

-- Грозы нет, сразу (проверка).
function StormService.Forget()
	for _, name in { "StormAt", "StormBy", "StormCut" } do
		ReplicatedStorage:SetAttribute(name, nil)
	end
end

-- Начать грозу в миг at. player — кто бьётся с псом (nil — проверка без боя). false — подготовка к Судной ночи и сама ночь.
function StormService.Start(player: any?, at: number?): boolean
	if not calm(TimeService.Current().phase) then
		return false
	end
	local from = at or now()
	ReplicatedStorage:SetAttribute("StormCut", nil)
	ReplicatedStorage:SetAttribute("StormBy", if player then player.UserId else 0)
	ReplicatedStorage:SetAttribute("StormAt", from) -- последним: по нему клиенты начинают
	Log.Debug(
		"StormService",
		("гроза: %s"):format(if player then player.Name else "проверка без боя")
	)
	task.delay(from + Cfg.Length + 1 - now(), function()
		if ReplicatedStorage:GetAttribute("StormAt") == from then
			StormService.Forget()
		end
	end)
	if player then
		local biome = GameConfig.Biomes[BOSS_ZONE]
		local text = Loc.Msg("Storm.Fight", player.DisplayName or player.Name, Loc.Name(biome.boss))
		for _, other in if StormService.Audience then StormService.Audience() else Players:GetPlayers() do
			if other ~= player then
				Notify.Send(other, text, "Go")
			end
		end
	end
	return true
end

-- Увести грозу за Cut секунд.
function StormService.Cut()
	if StormService.At() and ReplicatedStorage:GetAttribute("StormCut") == nil then
		ReplicatedStorage:SetAttribute("StormCut", now())
	end
end

-- Смена фазы: подготовка к Судной ночи уводит грозу.
function StormService.OnPhase(state: any)
	if not calm(state.phase) then
		StormService.Cut()
	end
end

function StormService.Init()
	TimeService.OnPhaseChanged(StormService.OnPhase)
end

return StormService
