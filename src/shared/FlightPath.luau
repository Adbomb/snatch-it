-- Путь полёта при броске вдаль (D75, D101), общий для сервера и клиента: место покоя по зоне, глубине и разбросу
-- сервера (границы зон — по полам зон на карте), точка удара (место покоя минус откат), время полёта (не дольше
-- Show.FlightMax даже до конца трассы: скорость растёт с дальностью) и положение на дуге в долю времени u.
-- Полёт игрока из пушки (D101 шаг 8) — Plan / PlanAt: те же время, дуга и откат, что у Ловибума (Show), от дула до места
-- покоя, корень — на высоте стоящего персонажа. Сервер ведёт по нему корень, клиент показывает тот же путь. PoseAt — как
-- повёрнут корень: приземление на ноги (D128) — вниз не круче Land.Down, за последние Land.Turn с полёта — в стойку
-- (доля — Upright, той же долей переходит поза рук, World/FlightPose), от удара до покоя — стоя, лицом от дула.
-- Только расчёт, без объектов. Карту (зоны, полосу) читает из workspace.World.Map — её строит сервер до входа игроков.
-- Зависит от Config/GameConfig (Throw.Show, Throw.Cannon.Show.Land).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local GameConfig = require(Config:WaitForChild("GameConfig"))

local Show = GameConfig.Throw.Show
local Land = GameConfig.Throw.Cannon.Show.Land

local FlightPath = {}

export type Zone = { index: number, near: number, far: number, floor: number, halfX: number }

local zones: { [number]: Zone } = {}
local edge: { halfX: number, z0: number, z1: number, top: number }? = nil

-- Зоны и полоса броска с карты (один раз; карта строится сервером до входа игрока).
local function collect()
	if next(zones) then
		return
	end
	local world = workspace:FindFirstChild("World")
	local map = world and world:FindFirstChild("Map")
	local folder = map and map:FindFirstChild("Zones")
	if not folder then
		return
	end
	for _, zone in folder:GetChildren() do
		local index = zone:GetAttribute("Zone")
		local floor = zone:FindFirstChild("Floor")
		if type(index) == "number" and floor and floor:IsA("Model") then
			local cf, size = floor:GetBoundingBox()
			zones[index] = {
				index = index,
				near = cf.Position.Z + size.Z / 2,
				far = cf.Position.Z - size.Z / 2,
				floor = cf.Position.Y + size.Y / 2,
				halfX = size.X / 2,
			}
		end
	end
	local strip = map and map:FindFirstChild("ThrowEdge")
	if strip then
		edge = {
			halfX = strip:GetAttribute("HalfX") or 46,
			z0 = strip:GetAttribute("Z0") or 1.3,
			z1 = strip:GetAttribute("Z1") or 10.3,
			top = strip:GetAttribute("Top") or 0.22,
		}
	end
end

function FlightPath.Zone(index: number): Zone?
	collect()
	return zones[index]
end

-- Полоса броска у края обрыва (nil — карта ещё не пришла).
function FlightPath.Edge(): { halfX: number, z0: number, z1: number, top: number }?
	collect()
	return edge
end

-- Зона под точкой (по z) или nil.
function FlightPath.ZoneAt(z: number): number?
	collect()
	for index, zone in zones do
		if z <= zone.near and z > zone.far then
			return index
		end
	end
	return nil
end

-- Длина всей трассы, стадов.
function FlightPath.Length(): number
	collect()
	local near, far = 0, 0
	for _, zone in zones do
		near = math.max(near, zone.near)
		far = math.min(far, zone.far)
	end
	return math.max(1, near - far)
end

export type Landing = { x: number, rollX: number, rollZ: number, arc: number, bounce: number }

-- Место покоя Ловибума: зона, глубина 0…1 в ней и x. landing — разброс от сервера (место поперёк трассы решено
-- там); без него — у оси трассы со смещением от места броска (прежний показ).
function FlightPath.Landing(zone: number, depth: number, fromX: number, landing: Landing?): Vector3?
	local z = FlightPath.Zone(zone)
	if not z then
		return nil
	end
	local d = math.clamp(depth, 0.02, 0.98)
	local x = if landing and type(landing.x) == "number"
		then math.clamp(landing.x, -z.halfX + 4, z.halfX - 4)
		-- рядом с осевой линией (на 4 в сторону), а не на ней: линия не закрывает Ловибум на раскрытии
		else math.clamp(fromX * 0.15 - 4, -14, 14) -- середина каньона: у стен — деревья и кусты
	return Vector3.new(x, z.floor, z.near - d * (z.near - z.far))
end

-- Точка удара: место покоя минус откат (landing.rollX / rollZ — смещение от удара к покою, стадов); без разброса —
-- SlideLength назад по трассе.
function FlightPath.Impact(rest: Vector3, landing: Landing?, slideLength: number): Vector3
	if landing and type(landing.rollX) == "number" and type(landing.rollZ) == "number" then
		return rest - Vector3.new(landing.rollX, 0, landing.rollZ)
	end
	return rest + Vector3.new(0, 0, slideLength)
end

-- Время полёта от from до to, секунды.
function FlightPath.Duration(from: Vector3, to: Vector3): number
	local part = math.clamp(math.abs(to.Z - from.Z) / FlightPath.Length(), 0, 1)
	return Show.FlightMin + (Show.FlightMax - Show.FlightMin) * part ^ Show.FlightPower
end

-- Доля пути в долю времени u: быстрый старт, к концу мягче (скорость в конце — 0.6 начальной), без остановок.
function FlightPath.Progress(u: number): number
	local t = math.clamp(u, 0, 1)
	return t * (1.4 - 0.4 * t)
end

-- Положение на дуге: from → to, u — доля времени 0…1; lift — множитель высоты дуги (разброс сервера, 1 — обычная).
-- Вторым числом — доля пути.
function FlightPath.At(from: Vector3, to: Vector3, u: number, lift: number?): (Vector3, number)
	local p = FlightPath.Progress(u)
	local flat = from:Lerp(to, p)
	local span = (Vector3.new(to.X, 0, to.Z) - Vector3.new(from.X, 0, from.Z)).Magnitude
	local arc = math.min(Show.ArcMax, Show.Arc * span + 2) * (if type(lift) == "number" then lift else 1)
	return flat + Vector3.new(0, arc * 4 * p * (1 - p), 0), p
end

-- Полёт игрока из пушки (D101 шаг 8). from — дуло, impact и rest — точки удара и покоя на полу зоны, stand — высота
-- корня стоящего персонажа над полом, lift и bounce — разброс сервера (landing.arc, landing.bounce; bounce — только у
-- Ловибума прежнего показа). Время полёта — Duration, после удара — откат Show.Slide к месту покоя, скольжением.
export type Plan = {
	from: Vector3,
	to: Vector3,
	rest: Vector3,
	lift: number,
	bounce: number,
	flight: number,
	total: number,
}

function FlightPath.Plan(
	from: Vector3,
	impact: Vector3,
	rest: Vector3,
	stand: number,
	lift: number?,
	bounce: number?
): Plan
	local up = Vector3.new(0, stand, 0)
	local flight = FlightPath.Duration(from, impact)
	return {
		from = from,
		to = impact + up,
		rest = rest + up,
		lift = if type(lift) == "number" then lift else 1,
		bounce = if type(bounce) == "number" then bounce else 1,
		flight = flight,
		total = flight + Show.Slide,
	}
end

-- Лицо игрока на ногах: от дула к месту покоя.
function FlightPath.Face(plan: Plan): Vector3
	local way = Vector3.new(plan.rest.X - plan.from.X, 0, plan.rest.Z - plan.from.Z)
	return if way.Magnitude > 1e-3 then way.Unit else Vector3.new(0, 0, -1)
end

-- Доля поворота из полёта в стойку в момент t с вылета: 0 — летит, 1 — стоит (с удара о землю).
function FlightPath.Upright(plan: Plan, t: number): number
	local k = math.clamp((t - plan.flight) / Land.Turn + 1, 0, 1)
	return k * k * (3 - 2 * k)
end

-- Корень в момент t с вылета: положение и направление движения (для позы). До удара — дуга, после — откат к месту
-- покоя скольжением, без подскока (D128); после total — место покоя.
function FlightPath.PlanAt(plan: Plan, t: number): (Vector3, Vector3)
	if t < plan.flight then
		local u = math.max(0, t) / plan.flight
		local a = FlightPath.At(plan.from, plan.to, u, plan.lift)
		local b = FlightPath.At(plan.from, plan.to, math.min(1, u + 0.02), plan.lift)
		local way = b - a
		return a, if way.Magnitude > 1e-4 then way.Unit else FlightPath.Face(plan)
	end
	local k = math.clamp((t - plan.flight) / Show.Slide, 0, 1)
	return plan.to:Lerp(plan.rest, 1 - (1 - k) ^ 2), FlightPath.Face(plan)
end

-- Время показа полёта у клиента: начинается с 0, когда весть о выстреле пришла (она опаздывает на задержку сети), и
-- догоняет время сервера target (до вдвое быстрее), а не прыгает к нему — без рывка у дула.
function FlightPath.CatchUp(t: number, target: number, dt: number): number
	local gap = target - t
	if gap <= 0 then
		return t + dt
	end
	return math.min(target, t + dt * (1 + math.min(gap * 3, 1)))
end

-- Корень в момент t с вылета (рамка): в полёте — руками вперёд (голова по ходу, лицом вниз; вниз — не круче
-- Land.Down), к удару поворачивается в стойку, на откате стоит — лицом от дула к месту покоя, в какую бы сторону ни
-- катило (D128). Сервер ставит её корню летящего, клиенты — у себя каждый кадр (плавно, без рывков сети).
function FlightPath.PoseAt(plan: Plan, t: number): CFrame
	local at, way = FlightPath.PlanAt(plan, t)
	local face = FlightPath.Face(plan)
	local k = FlightPath.Upright(plan, t)
	if k >= 1 then
		return CFrame.lookAt(at, at + face)
	end
	local flat = Vector3.new(way.X, 0, way.Z)
	local slope = math.max(math.atan2(way.Y, flat.Magnitude), -math.rad(Land.Down))
	local course = if flat.Magnitude > 1e-3 then flat.Unit:Lerp(face, k) else face
	return CFrame.lookAt(at, at + course) * CFrame.Angles((slope - math.pi / 2) * (1 - k), 0, 0)
end

return FlightPath
