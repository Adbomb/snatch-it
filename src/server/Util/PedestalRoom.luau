-- Тумба стала шире или выросла на месте загона (D119 п. 1б, D123): всех живых, кто оказался внутри, поставить на пол
-- перед табличкой лицом к монстру. Точка — середина таблички + PedestalRoom.Ahead; занята — сдвиг на ± четверть ширины;
-- заняты все — верх тумбы (монстр не твёрдый). Через Recheck секунд — ещё раз: запоздавший пакет клиента мог вернуть его внутрь. Кто
-- стоит на месте (капкан, MoveGuard.Pin) — закреплён на новом. Кого ведёт сервер (полёт из пушки) — не трогаем.
--   Clear(showcase, before) — before — размер места до перемены; звать при любой смене формы и когда место опустело,
--     нужно ли кого-то двигать, решает Shared/PedestalSpace.
-- Не звать при повороте, на крыше и на тумбе у входа. Зависит от GameConfig, Shared/PedestalSpace, Services/MoveGuard,
-- Util/PartBuilder, Util/Standing, Util/Validate.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local PedestalSpace = require(ReplicatedStorage.Shared.PedestalSpace)
local Server = ServerScriptService.Server
local MoveGuard = require(Server.Services.MoveGuard)
local PartBuilder = require(Server.Util.PartBuilder)
local Standing = require(Server.Util.Standing)
local Validate = require(Server.Util.Validate)

local CFG = GameConfig.Museum.PedestalRoom
local PedestalRoom = {}

PedestalRoom.Extra = {} :: { [any]: true } -- тестовые игроки (Tests/ServerTests): в Players их нет

local function everyone(): { any }
	local list: { any } = Players:GetPlayers()
	for player in PedestalRoom.Extra do
		table.insert(list, player)
	end
	return list
end

-- Свободно ли место, где персонаж встанет в at (центр корня): коробка по его росту, чуть выше пола. Только твёрдое;
-- своё тело не мешает, чужое — мешает (двое из одной тумбы не встают друг в друга).
local function free(at: CFrame, root: BasePart, legs: number): boolean
	local height = legs + root.Size.Y / 2
	local params = OverlapParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { root.Parent :: Instance }
	params.RespectCanCollide = true
	params.MaxParts = 1
	local size = Vector3.new(root.Size.X, height - CFG.Floor, root.Size.X)
	local center = at * CFrame.new(0, -legs + CFG.Floor + size.Y / 2, 0)
	return #workspace:GetPartBoundsInBox(center, size, params) == 0
end

-- top — верх тумбы, на которой человек мог стоять: на первом проходе — прежний, потом — новый.
local function sweep(showcase: BasePart, top: number)
	local size = showcase.Size
	local base = showcase.CFrame * CFrame.new(0, -size.Y / 2, 0)
	local plaque = PartBuilder.PlaqueAt(showcase)
	for _, player in everyone() do
		local root, humanoid = Validate.GetLiveRoot(player)
		if not root or not humanoid or MoveGuard.IsGuided(player) then
			continue
		end
		local legs = Standing.Height(root, humanoid)
		if not PedestalSpace.Inside(size, base:PointToObjectSpace(root.Position), legs, top) then
			continue
		end
		local lift = CFrame.new(0, legs, 0)
		local spot = base * PedestalSpace.Top(size) * lift
		for _, exit in PedestalSpace.Exits(size, plaque) do
			local at = base * exit * lift
			if free(at, root, legs) then
				spot = at
				break
			end
		end
		local pinned = MoveGuard.IsPinned(player)
		MoveGuard.Teleport(player, spot)
		if pinned then
			MoveGuard.Pin(player)
		end
	end
end

function PedestalRoom.Clear(showcase: BasePart, before: Vector3)
	local top = PedestalSpace.Due(before, showcase.Size)
	if not top then
		return
	end
	sweep(showcase, top)
	task.delay(CFG.Recheck, function()
		if showcase.Parent and showcase.Size.Y > CFG.Step then -- за это время мог встать загон
			sweep(showcase, showcase.Size.Y)
		end
	end)
end

return PedestalRoom
