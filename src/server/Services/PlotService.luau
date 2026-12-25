-- Участки-музеи (5 в ряд, D35): строит их при старте, выдаёт при входе, освобождает при выходе.
-- Хранит владельца участка на сервере; круглое фото и ник владельца над входом рисует клиент по атрибутам (D41).
-- Музей D48-C уровня владельца (здание, галереи, открытые места; у свободного участка — уровень 1); шаблон обстановки
-- хранилища для клиента владельца. Огромной гантели во дворе нет (D51: гантель — в руке у тренирующегося,
-- GymService); уровень гантели владельца — атрибут для таблички «Улучшение».
-- plot.side — с какой стороны входа тумба Легендарного (D117 п. 3): 1, -1 или 0 (тумбы нет), от неё — места крыши.
-- Атрибуты модели участка для клиента: OwnerUserId, OwnerName, MuseumLevel, FloorOrigin, DumbbellLevel (0 — нет),
-- Neighbor (true — музей робота, D136: он уступает участок живому игроку, OnFull).
-- Зависит от Util/PartBuilder, Util/PedestalRoom, World/MapLayout, Shared/NeighborRules, GameConfig, Util/Log.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local NeighborRules = require(ReplicatedStorage.Shared.NeighborRules)
local Log = require(ServerScriptService.Server.Util.Log)
local FarWalls = require(ServerScriptService.Server.World.FarWalls)
local MapLayout = require(ServerScriptService.Server.World.MapLayout)
local PartBuilder = require(ServerScriptService.Server.Util.PartBuilder)
local PedestalRoom = require(ServerScriptService.Server.Util.PedestalRoom)

export type Plot = {
	index: number,
	owner: Player?,
	model: Model,
	showcases: { [number]: BasePart },
	exhibits: Folder,
	roofExhibits: Folder, -- Легендарные на крыше (D112)
	roofSpots: { [number]: BasePart }, -- точки «Украсть» и «Display» у мест крыши
	chest: BasePart,
	floorOrigin: CFrame,
	side: number, -- сторона тумбы у входа: 1, -1 или 0 (её нет)
	accent: Color3,
	level: number,
	fieldCFrame: CFrame,
	signBoard: BasePart,
	signParts: { BasePart }, -- табло и стойка таблички «Улучшение» (D104: у свободного участка спрятаны)
}

local plots: { Plot } = {}
local plotByPlayer: { [Player]: Plot } = {}

local PlotService = {}

-- Свободных участков нет, а игрок вошёл: true — участок только что освободили (робот вышел, NeighborService).
PlotService.OnFull = nil :: (() -> boolean)?

-- Табличка «Улучшение» у свободного участка не стоит (D104): табло и стойка невидимы, не твёрдые и не ловят лучи.
local function showSign(plot: Plot, visible: boolean)
	for _, part in plot.signParts do
		part.Transparency = if visible then 0 else 1
		part.CanCollide = visible
		part.CanQuery = visible
	end
end

function PlotService.Init(world: Folder)
	local folder = Instance.new("Folder")
	folder.Name = "Plots"
	folder.Parent = world
	local count = GameConfig.World.PlotCount
	for index = 1, count do
		local parts = PartBuilder.BuildPlot(index, MapLayout.PlotCFrame(index), folder)
		plots[index] = {
			index = index,
			owner = nil,
			model = parts.model,
			showcases = parts.showcases,
			exhibits = parts.exhibits,
			roofExhibits = parts.roofExhibits,
			roofSpots = parts.roofSpots,
			chest = parts.chest,
			floorOrigin = parts.floorOrigin,
			side = parts.side,
			accent = parts.accent,
			level = 1,
			fieldCFrame = parts.fieldCFrame,
			signBoard = parts.signBoard,
			signParts = {},
		}
		local post = parts.model:FindFirstChild("SignPost")
		for _, part in { parts.signBoard, table.unpack(if post then post:GetDescendants() else {}) } do
			if part:IsA("BasePart") then
				table.insert(plots[index].signParts, part)
			end
		end
		showSign(plots[index], false)
		parts.model:SetAttribute("OwnerName", "")
		parts.model:SetAttribute("FloorOrigin", parts.floorOrigin) -- оси участка для расстановки защиты (D46)
		parts.model:SetAttribute("DumbbellLevel", 0)
	end
end

-- Каменные статуи у крыльца всех музеев (D101) — после ItemFactory.Preload: черепаха — модель существа.
function PlotService.BuildStatues()
	for _, plot in plots do
		PartBuilder.BuildStatues(plot.model, MapLayout.PlotCFrame(plot.index), plot.index)
	end
end

-- Листы в задних стенах музеев для вида издалека (World/FarWalls, только у музея ×3); ждёт склейку. Возвращает, у
-- скольких музеев он есть.
function PlotService.BuildFarWalls(): number
	local museums = {}
	for index, plot in plots do
		local building = plot.model:FindFirstChild("Building")
		if building then
			table.insert(museums, { building = building, origin = MapLayout.PlotCFrame(index) })
		end
	end
	return FarWalls.Build(museums)
end

function PlotService.GetPlots(): { Plot }
	return plots
end

function PlotService.GetPlotOf(player: Player): Plot?
	return plotByPlayer[player]
end

-- Сколько участков свободно.
function PlotService.FreeCount(): number
	local count = 0
	for _, plot in plots do
		count += if plot.owner == nil then 1 else 0
	end
	return count
end

-- Выдаёт первый свободный участок в порядке MapLayout.PlotOrder. nil — свободных нет.
function PlotService.Assign(player: Player): Plot?
	if plotByPlayer[player] then
		return plotByPlayer[player]
	end
	local neighbor = NeighborRules.Is(player)
	if not neighbor and PlotService.FreeCount() == 0 and PlotService.OnFull then
		PlotService.OnFull()
	end
	for _, index in MapLayout.PlotOrder do
		local plot = plots[index]
		if plot and plot.owner == nil then
			plot.owner = player
			plotByPlayer[player] = plot
			plot.model:SetAttribute("Neighbor", if neighbor then true else nil) -- до OwnerUserId: по нему обновляются подписи
			plot.model:SetAttribute("OwnerUserId", player.UserId)
			plot.model:SetAttribute("OwnerName", player.DisplayName)
			showSign(plot, not neighbor)
			Log.Debug("PlotService", ("%s получил участок %d"):format(player.Name, plot.index))
			return plot
		end
	end
	Log.Warn("PlotService", "Нет свободного участка для " .. player.Name)
	return nil
end

-- Показывает музей уровня level на участке (D48-C): открытые места и следующие закрытые. Появилось место там, где
-- кто-то стоял, — его выводит на пол. Если уровень тот же — ничего не меняется.
function PlotService.ShowLevel(plot: Plot, level: number)
	if plot.level == level then
		return
	end
	plot.level = level
	for _, showcase in PartBuilder.SetLevel(plot, level) do
		PedestalRoom.Clear(showcase, Vector3.zero)
	end
end

-- Уровень гантели владельца участка (nil — участок свободен): атрибут DumbbellLevel для таблички «Улучшение».
function PlotService.ShowDumbbell(plot: Plot, level: number?)
	plot.model:SetAttribute("DumbbellLevel", level or 0) -- модели во дворе нет (D51), только уровень для таблички
end

function PlotService.Release(player: Player)
	local plot = plotByPlayer[player]
	if not plot then
		return
	end
	plotByPlayer[player] = nil
	plot.owner = nil
	plot.model:SetAttribute("OwnerUserId", 0)
	plot.model:SetAttribute("OwnerName", "")
	plot.model:SetAttribute("Neighbor", nil)
	PlotService.ShowDumbbell(plot, nil)
	PlotService.ShowLevel(plot, 1)
	showSign(plot, false)
	Log.Debug("PlotService", ("Участок %d освобождён"):format(plot.index))
end

return PlotService
