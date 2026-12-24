-- Где игрок появляется при входе (D120): в первый раз — на спавне площади, при следующих заходах — в своём музее, на
-- ковре за воротами, лицом внутрь. Персонаж всегда появляется на спавне (Main), сюда его переносит сервер, как только
-- прочитан профиль: в это время ещё стоит экран загрузки — он ждёт атрибута Arrived. Камеру за спину ставит клиент
-- (атрибут ArriveAt, Controllers/ArrivalController). Возрождение после смерти — на спавне, без изменений.
-- Зависит от Config/MuseumSet (Home.Inside), MoveGuard, PlotService, Util/Validate, Util/Log.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)
local Server = ServerScriptService.Server
local MoveGuard = require(Server.Services.MoveGuard)
local PlotService = require(Server.Services.PlotService)
local Log = require(Server.Util.Log)
local Validate = require(Server.Util.Validate)

local ArrivalService = {}

local R6_LEGS = 2 -- стадов: длина ног персонажа R6
local TICK = 0.1 -- секунд между проверками, появился ли персонаж

-- Место в музее игрока: ноги — на полу первого этажа.
function ArrivalService.Spot(plot: PlotService.Plot, root: BasePart, humanoid: Humanoid): CFrame
	local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then R6_LEGS else 0 -- у R6 HipHeight их не считает
	local at = MuseumSet.Home.Inside + Vector3.new(0, legs + humanoid.HipHeight + root.Size.Y / 2, 0)
	return plot.floorOrigin * CFrame.lookAt(at, at + Vector3.zAxis)
end

-- Поставить игрока в его музей. false — персонажа или участка нет либо его ведёт сервер (пушка, полёт).
function ArrivalService.ToMuseum(player: any): boolean
	local plot = PlotService.GetPlotOf(player)
	local root, humanoid = Validate.GetLiveRoot(player)
	if not plot or not root or not humanoid then
		return false
	end
	if MoveGuard.IsGuided(player) or player:GetAttribute("InCannon") then
		return false
	end
	local spot = ArrivalService.Spot(plot, root, humanoid)
	MoveGuard.Teleport(player, spot)
	player:SetAttribute("ArriveAt", spot)
	return true
end

-- После чтения профиля (PlayerSession.Join). first — первый вход в игру: остаётся на спавне.
function ArrivalService.OnPlayerLoaded(player: Player, first: boolean)
	if first then
		player:SetAttribute("Arrived", true)
		return
	end
	task.spawn(function()
		local untilAt = os.clock() + GameConfig.Loading.MaxSeconds
		while player.Parent == Players and not Validate.GetLiveRoot(player) and os.clock() < untilAt do
			task.wait(TICK)
		end
		if player.Parent ~= Players then
			return
		end
		if not ArrivalService.ToMuseum(player) then
			Log.Warn(
				"ArrivalService",
				("%s: в музей не перенесён — остался на спавне"):format(player.Name)
			)
		end
		player:SetAttribute("Arrived", true)
	end)
end

return ArrivalService
