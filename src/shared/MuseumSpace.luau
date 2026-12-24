-- Пространство музея (D47, D52, D101) — общее для сервера и клиента. «Внутри»: точка над внутренним полом музея Б
-- (оба этажа, запас HallMargin к стенам, от двери в воротах до задней стены), по высоте — HallHeight от пола первого
-- этажа; хранилище внизу и крыша — не «внутри». «Видно»: луч от точки до цели не упирается в стену или тумбу здания
-- участка (папки Building и Showcases); детали без столкновений (декор, таблички, голограммы) лучу не мешают — сквозь
-- них видно, сквозь стены нет. Используют защита (ловушка, капкан, робот, дверь), кражи (D52: красть только изнутри
-- и с прямой видимостью экспоната) и клиент (подсказка «Украсть» — только внутри музея). plot — таблица участка
-- сервера (PlotService.Plot) или на клиенте { model, floorOrigin, level } из атрибутов модели участка.
-- «На крыше» (D112, OnRoof) — отдельно, для кражи с крыши. «В музее целиком» (D123, WithinLocal) — зал, крыша и воздух между
-- ними, вся лестница на крышу: отсюда выставляют закрытая дверь и начало Судной ночи (DefenseService).
-- Зависит от Config/GameConfig, Config/MuseumSet, RoofSlots.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("GameConfig"))
local Layout = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("MuseumSet")).Layout
local RoofSlots = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("RoofSlots"))

local R = Layout.Roof
local ZONE = Layout.RoofAccess.Zone
local cfg = GameConfig.Defense
local STEP = 0.05 -- на сколько продвинуть луч за деталь без столкновений
local MAX_HITS = 12 -- сколько деталей без столкновений луч может пройти

local MuseumSpace = {}

-- Точка мира в осях участка (начало — середина фасада на полу первого этажа, вход в -z).
function MuseumSpace.Local(plot: any, world: Vector3): Vector3
	return plot.floorOrigin:PointToObjectSpace(world)
end

-- Точка (в осях участка) над внутренним полом музея за дверью ворот, на любой высоте.
local function overHall(at: Vector3): boolean
	local hall = cfg.Hall
	return at.X > hall.MinX - cfg.HallMargin
		and at.X < hall.MaxX + cfg.HallMargin
		and at.Z > cfg.Door.At.Z
		and at.Z < hall.MaxZ + cfg.HallMargin
end

-- Точка (в осях участка) внутри музея: над внутренним полом обоих этажей, за дверью ворот.
function MuseumSpace.InsideLocal(at: Vector3): boolean
	return at.Y > cfg.HallHeight.X and at.Y < cfg.HallHeight.Y and overHall(at)
end

-- Точка (в осях участка) на крыше музея: над площадками крыльев и босса, не над открытым двором.
function MuseumSpace.OnRoofLocal(at: Vector3): boolean
	local floor = R.Top - Layout.Size.Floor
	if at.Y < floor or at.Y > floor + ZONE.Above then
		return false
	end
	local x, m = math.abs(at.X), ZONE.Margin
	local wing = x > R.Inner - m and x < R.Outer + m and at.Z > R.Front - m and at.Z < R.Back + m
	return wing or (x <= R.Inner and at.Z > R.BossFront - m and at.Z < R.BossBack + m)
end

-- Точка (в осях участка) в музее целиком: зал, крыша и воздух между ними — двор над залом и лестница до самого верха.
-- Хранилище внизу — отдельно (VaultService.IsInside).
function MuseumSpace.WithinLocal(at: Vector3): boolean
	local ceiling = R.Top - Layout.Size.Floor + ZONE.Above
	return MuseumSpace.OnRoofLocal(at) or (at.Y > cfg.HallHeight.X and at.Y < ceiling and overHall(at))
end

-- Мировая точка внутри музея участка.
function MuseumSpace.Inside(plot: any, world: Vector3): boolean
	return MuseumSpace.InsideLocal(MuseumSpace.Local(plot, world))
end

function MuseumSpace.OnRoof(plot: any, world: Vector3): boolean
	return MuseumSpace.OnRoofLocal(MuseumSpace.Local(plot, world))
end

-- Откуда можно красть с места slot: с крыши — только стоя на крыше, с постамента — только внутри музея.
function MuseumSpace.CanStealFrom(plot: any, world: Vector3, slot: any): boolean
	if RoofSlots.Is(slot) then
		return MuseumSpace.OnRoof(plot, world)
	end
	return MuseumSpace.Inside(plot, world)
end

-- Из from видно to: луч не упирается в деталь здания или постамент со столкновениями. target — цель (деталь, её
-- потомки тоже): дойти до неё — значит видно.
function MuseumSpace.Sees(plot: any, from: Vector3, to: Vector3, target: Instance?): boolean
	local list: { Instance } = {}
	for _, name in { "Building", "Showcases" } do
		local folder = plot.model:FindFirstChild(name)
		if folder then
			table.insert(list, folder)
		end
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = list
	local origin = from
	for _ = 1, MAX_HITS do
		local direction = to - origin
		if direction.Magnitude < STEP then
			return true
		end
		local hit = workspace:Raycast(origin, direction, params)
		if not hit then
			return true
		end
		local part = hit.Instance
		if target and (part == target or part:IsDescendantOf(target)) then
			return true
		end
		if part:IsA("BasePart") and part.CanCollide then
			return false
		end
		origin = hit.Position + direction.Unit * STEP
	end
	return false
end

return MuseumSpace
