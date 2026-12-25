-- Подземное хранилище музея — только для владельца (решение 2 D48-C, 2026-11-06; D101: музей Б — хранилище под
-- задним корпусом, спуск по лестнице под левым пандусом). Отдельной неуязвимости и Safe Zone нет: доступ ограничивают
-- архитектура и сервер.
-- • Сейчас закрыто для всех, и для хозяина (cfg.Closed, «Судная ночь», 5.13): в двери глухая стенка обычной группы
--   (World/Models/MuseumB), подсказок внутри нет, у двери ноша не уменьшается, а кто всё же внутри — переносится наружу.
--   Ниже — как всё работает, если снова открыть.
-- • Барьер: невидимая стенка в двери под пандусом (группа столкновений VaultBarrier_<участок>). Персонажа владельца
--   сервер переводит в группу VaultOwner_<участок>, которая с барьером своего участка не сталкивается; все
--   остальные (и владельцы других музеев) упираются в барьер.
-- • Страховка: раз в CheckSeconds сервер проверяет объём хранилища и лестницы под пандусом; чужой персонаж внутри
--   (телепорт, застревание, смена владельца) переносится к двери снаружи.
-- • Терминал (окно «Инвентарь») и центр безопасности (окно «Защита») — подсказки; сервер проверяет владельца и
--   расстояние и только тогда просит клиент открыть окно (Remotes.OpenWindow).
-- • Ноша владельца на подходе к двери, в проходе и в хранилище плавно уменьшается (D112 п. 3), на выходе возвращается:
--   раз в CarrySeconds сервер сверяет место владельца и просит CarryService сменить размер.
-- Группы персонажей — Util/CharacterGroups (общие с боем: стены зон боссов, D49).
-- Зависит от CarryService, MoveGuard (D52), GameConfig, Config/MuseumSet, PlotService, Util/CharacterGroups, Util/Prompts, Util/Notify,
-- Util/Validate, Util/RateLimiter, Util/Log, Remotes.

local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local Layout = require(ReplicatedStorage.Shared.Config.MuseumSet).Layout -- раскладка музея по набору (D117)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local CarryService = require(ServerScriptService.Server.Services.CarryService)
local PlotService = require(ServerScriptService.Server.Services.PlotService)
local CharacterGroups = require(ServerScriptService.Server.Util.CharacterGroups)
local Log = require(ServerScriptService.Server.Util.Log)
local MoveGuard = require(ServerScriptService.Server.Services.MoveGuard)
local Notify = require(ServerScriptService.Server.Util.Notify)
local Prompts = require(ServerScriptService.Server.Util.Prompts)
local RateLimiter = require(ServerScriptService.Server.Util.RateLimiter)
local Validate = require(ServerScriptService.Server.Util.Validate)

local cfg = GameConfig.Museum.Vault
local L = Layout.Plot
local RAMP = Layout.Ramp
local RISE = Layout.Size.Floor2 - Layout.Size.Floor -- подъём пандуса (от пола до пола балкона)

local openLimiter = RateLimiter.new(cfg.OpensPerSecond)
local noticeAt: { [any]: number } = {}

local VaultService = {}

local barrierGroup = CharacterGroups.VaultBarrier
local ownerGroup = CharacterGroups.VaultOwner

-- Точка участка at — внутри хранилища (под полом заднего корпуса) или на лестнице под левым пандусом (за дверью, ниже
-- наклонной плиты с запасом: стоящий на пандусе — снаружи).
function VaultService.IsInside(at: Vector3): boolean
	local v = L.Vault
	if at.X > v.X0 and at.X < v.X1 and at.Y > v.Floor - 1 and at.Y < v.Ceiling and at.Z > v.Z0 and at.Z < v.Z1 then
		return true
	end
	local under = RISE * (RAMP.Z1 - at.Z) / (RAMP.Z1 - RAMP.Z0) - 1.5 -- низ наклонной плиты с запасом
	return at.X > L.Stair.X0
		and at.X < -RAMP.X0
		and at.Z > RAMP.Door.Z1
		and at.Z < RAMP.Z1
		and at.Y > v.Floor - 1
		and at.Y < under
end

-- Нужна ли в точке участка at маленькая ноша: хранилище, лестница или подход к двери (small — уже маленькая: граница
-- подхода дальше на Out).
function VaultService.IsTight(at: Vector3, small: boolean): boolean
	if VaultService.IsInside(at) then
		return true
	elseif cfg.Closed then
		return false -- двери нет: у глухой стенки ноша не уменьшается
	end
	local a = L.VaultApproach
	local out = if small then a.Out else 0
	return at.X > a.X0 - 1
		and at.X < a.X1 + out
		and at.Z > a.Z0 - out
		and at.Z < a.Z1
		and at.Y > -1
		and at.Y < RAMP.Door.Height
end

-- Такт размера ноши у владельцев участков.
local function carryTick()
	for _, plot in PlotService.GetPlots() do
		local place = plot.owner and CarryService.PlaceOf(plot.owner)
		local root = place and Validate.GetLiveRoot(plot.owner)
		if root then
			local tight = VaultService.IsTight(plot.floorOrigin:PointToObjectSpace(root.Position), place == "Vault")
			CarryService.SetPlace(plot.owner, if tight then "Vault" else "Hand")
		end
	end
end

-- Куда переносить чужого: перед дверью под пандусом, лицом из прохода.
local function exitCFrame(plot: PlotService.Plot): CFrame
	return plot.floorOrigin * CFrame.new(L.VaultExit)
end

local groupOf = CharacterGroups.GroupOf
local applyGroup = CharacterGroups.Apply
local watchCharacter = CharacterGroups.Watch

-- Владелец участка сменился (вход, выход): группа персонажа нового владельца. Вызывает PlayerSession после
-- выдачи участка; при выходе персонаж уходит вместе с игроком.
function VaultService.OnPlotAssigned(player: any)
	applyGroup(player)
end

-- Все, кто может оказаться в музее: игроки сервера и владельцы участков (в тестах — тестовые игроки).
local function everyone(): { any }
	local list = {}
	local seen = {}
	for _, player in Players:GetPlayers() do
		seen[player] = true
		table.insert(list, player)
	end
	for _, plot in PlotService.GetPlots() do
		if plot.owner and not seen[plot.owner] then
			table.insert(list, plot.owner)
		end
	end
	return list
end

-- Один такт проверки: чужой (закрыто — любой) в хранилище или на лестнице — к двери. Возвращает число переносов (для
-- тестов).
local function tick(): number
	local moved = 0
	local list = everyone()
	for _, plot in PlotService.GetPlots() do
		for _, player in list do
			if cfg.Closed or player ~= plot.owner then
				local root = Validate.GetLiveRoot(player)
				if root and VaultService.IsInside(plot.floorOrigin:PointToObjectSpace(root.Position)) then
					MoveGuard.Teleport(player, exitCFrame(plot)) -- перенос сервером (D52)
					moved += 1
					local now = os.clock()
					if not cfg.Closed and now - (noticeAt[player] or 0) >= cfg.NoticeCooldown then
						noticeAt[player] = now
						Notify.Send(player, "Only the museum owner can use the Vault", "Stop")
					end
				end
			end
		end
	end
	return moved
end

-- Подсказка «Инвентарь» / «Защита» в хранилище: владелец рядом — клиент открывает окно.
local function tryOpen(player: any, plot: PlotService.Plot, anchor: BasePart, window: string)
	if not openLimiter:Allow(player) then
		return
	end
	if plot.owner ~= player then
		Notify.Send(player, "This isn't your Vault", "Stop")
		return
	end
	if not Validate.IsNear(player, anchor.Position, cfg.PromptDistance) then
		return
	end
	Remotes.FireClient(Remotes.Names.OpenWindow, player, window)
end

local function anchorPart(plot: PlotService.Plot, name: string, at: Vector3, size: Vector3): BasePart
	local part = Instance.new("Part")
	part.Name = name
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = size
	part.CFrame = plot.floorOrigin * CFrame.new(at)
	part.Parent = plot.model
	return part
end

function VaultService.Init()
	for _, plot in PlotService.GetPlots() do
		local barrier, owner = barrierGroup(plot.index), ownerGroup(plot.index)
		CharacterGroups.Register(barrier)
		CharacterGroups.Register(owner)
		PhysicsService:CollisionGroupSetCollidable(owner, barrier, false)

		-- Барьер в двери под пандусом (проём видно; проходит только владелец).
		local door = RAMP.Door
		local wall = anchorPart(
			plot,
			"VaultBarrier",
			Vector3.new((door.X0 + door.X1) / 2, cfg.BarrierHeight / 2, (door.Z0 + door.Z1) / 2),
			Vector3.new(door.X1 - door.X0, cfg.BarrierHeight, door.Z1 - door.Z0)
		)
		wall.CanCollide = true
		wall.CollisionGroup = barrier
		if cfg.Closed then
			continue
		end

		-- Терминал инвентаря и центр безопасности у задней стены хранилища (пульты — World/Models/MuseumB).
		local terminal = anchorPart(plot, "VaultTerminal", L.VaultTerminal, Vector3.new(4.4, 1, 1.4))
		local security = anchorPart(plot, "VaultSecurity", L.VaultSecurity, Vector3.new(4.4, 1, 1.4))
		Prompts.Create(terminal, "VaultInventory", "Vault Terminal", cfg.PromptDistance).Triggered
			:Connect(function(player)
				tryOpen(player, plot, terminal, "Inventory")
			end)
		Prompts.Create(security, "VaultDefense", "Security Center", cfg.PromptDistance).Triggered
			:Connect(function(player)
				tryOpen(player, plot, security, "Defense")
			end)
	end

	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character)
			watchCharacter(player, character)
		end)
		if player.Character then
			watchCharacter(player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		noticeAt[player] = nil
	end)

	local function every(seconds: number, step: () -> any)
		task.spawn(function()
			while true do
				task.wait(seconds)
				local ok, err = pcall(step)
				if not ok then
					Log.Warn("VaultService", "такт хранилищ: " .. tostring(err))
				end
			end
		end)
	end
	every(cfg.CheckSeconds, tick)
	every(cfg.CarrySeconds, carryTick)
end

-- Для серверных тестов: такт проверки, группа персонажа, открытие окна.
VaultService.Handlers = {
	Tick = tick,
	CarryTick = carryTick,
	GroupOf = groupOf,
	ApplyGroup = applyGroup,
	Open = tryOpen,
	BarrierGroup = barrierGroup,
	OwnerGroup = ownerGroup,
}

return VaultService
