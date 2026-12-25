-- Как стоит персонаж (D128): высота корня над полом — одна для всех, кто ставит игрока на ноги (бросок, возврат к музею,
-- вход в свой музей, «To Cannon»); луч к земле, который не принимает за неё игроков и ношу; журнал приземления [Landing].
-- Зависит от Config/Throw (Cannon.Journal), Util/Log, Util/Validate.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Throw = require(ReplicatedStorage.Shared.Config.Throw)
local Server = ServerScriptService.Server
local Log = require(Server.Util.Log)
local Validate = require(Server.Util.Validate)

local Standing = {}

local Journal = Throw.Cannon.Journal
local R6_LEGS = 2 -- стадов: длина ног персонажа R6 — HipHeight их не считает

-- Высота корня стоящего персонажа над полом.
function Standing.Height(root: BasePart, humanoid: Humanoid): number
	local legs = if humanoid.RigType == Enum.HumanoidRigType.R6 then R6_LEGS else 0
	return legs + humanoid.HipHeight + root.Size.Y / 2
end

-- Земля под точкой from не дальше reach: персонажи и нетвёрдое (ноша в руках, брошенный монстр) — не земля. own —
-- персонаж, которого ставим (тестовых игроков нет в Players).
function Standing.Ground(from: Vector3, reach: number, own: Instance?): RaycastResult?
	local ignore: { Instance } = {}
	if own then
		table.insert(ignore, own)
	end
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(ignore, other.Character)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	params.RespectCanCollide = true
	return workspace:Raycast(from, Vector3.new(0, -reach, 0), params)
end

-- Строка журнала через Journal.After с после того, как сервер поставил игрока: ровно ли он стоит. stage — где («Land» —
-- приземлился, «Home» — перенесён к музею); tilt — наклон корня (1 — ровно), height — на сколько корень выше или ниже
-- стоящего, стадов.
function Standing.Report(player: any, stage: string)
	if typeof(player) ~= "Instance" then
		return -- тестовый игрок: манекен без тела, стоит как поставили
	end
	task.delay(Journal.After, function()
		local root, humanoid = Validate.GetLiveRoot(player)
		if not root or not humanoid then
			return
		end
		local tilt = root.CFrame.UpVector.Y
		local hit = Standing.Ground(root.Position, Journal.Ray, root.Parent)
		local off = if hit then root.Position.Y - hit.Position.Y - Standing.Height(root, humanoid) else math.huge
		local line = ("%s: %s, %s, HipHeight %.2f, tilt %.2f, height %+.2f, floor %s, ping %d ms"):format(
			player.Name,
			stage,
			humanoid.RigType.Name,
			humanoid.HipHeight,
			tilt,
			off,
			if hit then hit.Instance.Name else "none",
			math.floor(player:GetNetworkPing() * 1000 + 0.5)
		)
		if tilt < Journal.Tilt or math.abs(off) > Journal.Height then
			Log.Warn("Landing", line)
		else
			Log.Debug("Landing", line)
		end
	end)
end

return Standing
