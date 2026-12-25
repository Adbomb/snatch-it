--!nocheck
-- Проверка приземления на ноги (D128) без Roblox Studio: Shared/FlightPath.PoseAt на бросках 10 м и в зоны 1, 6 и 12 с
-- крайними разбросами (дуга ниже и выше, откат во все стороны, места поперёк трассы). От последней секунды полёта до
-- конца отката тело поворачивается не больше 45° за 0.1 с; вниз наклонено не круче Land.Down; в последние 0.2 с полёта
-- верх тела выше ног; на ударе стоит ровно, лицом от дула к месту покоя; от удара до покоя не поворачивается, а корень
-- скользит без подскока. Ещё: доля стойки (Upright) — 0 до последних Land.Turn с и 1 на ударе, путь без рывков.
-- Запуск из корня репозитория: lune run scripts/lune/check_landing.luau. Ошибка — код 1.

local process = require("@lune/process")
local roblox = require("@lune/roblox")

local Env = require("./env")
local Vector3, CFrame = roblox.Vector3, roblox.CFrame

local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local ThrowRules = Env.Require("ReplicatedStorage.Shared.ThrowRules")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
local Kit = Env.Require("ServerScriptService.Server.World.CannonKit")

-- карта для FlightPath: зоны одной строкой от края обрыва (как у сервера) — длина трассы нужна времени полёта
local function node(name, attributes, children, box)
	local self = { Name = name }
	function self:FindFirstChild(key)
		for _, c in children or {} do
			if c.Name == key then
				return c
			end
		end
		return nil
	end
	function self:GetChildren()
		return children or {}
	end
	function self:GetAttribute(key)
		return (attributes or {})[key]
	end
	function self:IsA(class)
		return class == "Model"
	end
	function self:GetBoundingBox()
		return box[1], box[2]
	end
	return self
end
local zones = {}
for i = 1, ThrowRules.Zones do
	local near, length = MapLayout.ZoneStartZ(i), MapLayout.ZoneLength(i)
	local center = Vector3.new(0, MapLayout.Heights.Path - 0.5, near - length / 2)
	local size = Vector3.new(2 * MapLayout.TrackHalf, 1, length)
	table.insert(zones, node("Zone" .. i, { Zone = i }, { node("Floor", nil, nil, { CFrame.new(center), size }) }))
end
Env.Globals.workspace = node("Workspace", nil, { node("World", nil, { node("Map", nil, { node("Zones", nil, zones) }) }) })
local FlightPath = Env.Require("ReplicatedStorage.Shared.FlightPath")

local failed = 0
local function check(ok: boolean, message: string)
	if not ok then
		print("  ОШИБКА " .. message)
		failed += 1
	end
end

check(FlightPath.Zone(12) ~= nil and FlightPath.Length() > 100, "карта для расчёта не собралась")

-- угол между двумя поворотами, градусы
local function angle(a, b): number
	local trace = a.RightVector:Dot(b.RightVector) + a.UpVector:Dot(b.UpVector) + a.LookVector:Dot(b.LookVector)
	return math.deg(math.acos(math.clamp((trace - 1) / 2, -1, 1)))
end

local Land = Throw.Cannon.Show.Land
local STAND = 3 -- корень над полом у обычного R15
local STEP = 1 / 120
local worst = { turn = 0, down = 0, late = 1, moved = 0 }
local count = 0

local function fly(tag: string, distance: number, cannonX: number, r: { number })
	count += 1
	local zone, hit = ThrowRules.Landing(distance)
	local s = ThrowRules.Scatter(r[1], r[2], r[3], r[4], r[5])
	local x, rollX, rollZ, depth = ThrowRules.Rest(
		s.side * MapLayout.TrackHalf,
		hit,
		MapLayout.ZoneLength(zone),
		Throw.Scatter.Side * MapLayout.TrackHalf,
		s.roll,
		s.angle
	)
	local landing = { x = x, rollX = rollX, rollZ = rollZ, arc = s.arc, bounce = s.bounce }
	local cannon = MapLayout.CannonFrame(cannonX)
	local barrel = CFrame.new(Kit.Pivot) * CFrame.Angles(math.rad(Kit.Elev), 0, 0) * CFrame.new(0, 0, -Kit.Muzzle)
	local from = (cannon * barrel).Position
	local rest = FlightPath.Landing(zone, depth, from.X, landing)
	local plan = FlightPath.Plan(from, FlightPath.Impact(rest, landing, 0), rest, STAND, landing.arc, landing.bounce)
	local hitPose = FlightPath.PoseAt(plan, plan.flight)
	local face = Vector3.new(plan.rest.X - from.X, 0, plan.rest.Z - from.Z).Unit
	check(hitPose.UpVector.Y > 0.9999, tag .. ": на ударе стоит не ровно")
	check(hitPose.LookVector:Dot(face) > 0.9999, tag .. ": на ударе лицом не от дула к месту покоя")
	check(math.abs(FlightPath.Upright(plan, plan.flight - Land.Turn)) < 1e-6, tag .. ": поворот начался раньше")
	check(math.abs(FlightPath.Upright(plan, plan.flight) - 1) < 1e-6, tag .. ": к удару не в стойке")
	local before = FlightPath.PoseAt(plan, 0)
	for i = 1, math.ceil((plan.total + 0.5) / STEP) do
		local t = i * STEP
		local cf = FlightPath.PoseAt(plan, t)
		if t < plan.flight then
			worst.down = math.max(worst.down, -math.deg(math.asin(math.clamp(cf.UpVector.Y, -1, 1))))
		end
		if t >= plan.flight - 0.2 then
			worst.late = math.min(worst.late, cf.UpVector.Y)
		end
		if t >= plan.flight - 1 and t <= plan.total then
			worst.turn = math.max(worst.turn, angle(cf, FlightPath.PoseAt(plan, t + 0.1)))
		end
		if t >= plan.flight then
			worst.moved = math.max(worst.moved, angle(cf, hitPose))
			local floor = math.max(plan.to.Y, plan.rest.Y)
			check(cf.Position.Y <= floor + 1e-3, tag .. ": подскок на откате")
		end
		-- путь без рывков: за шаг не дальше, чем летит (до 90 стадов/с)
		local moved = (cf.Position - before.Position).Magnitude
		check(moved < 6, ("%s: рывок %.1f стада на %.2f с"):format(tag, moved, t))
		before = cf
	end
	local still = FlightPath.PoseAt(plan, plan.total)
	check((still.Position - plan.rest).Magnitude < 1e-3, tag .. ": встал не в месте покоя")
end

local zoneMetres = Throw.Distance.Zone
local throws = {
	{ "10 м", 10 },
	{ "зона 1", 0.5 * zoneMetres },
	{ "зона 6", 5.5 * zoneMetres },
	{ "зона 12", 11.5 * zoneMetres },
}
for _, throw in throws do
	for _, side in { 0, 0.5, 1 } do
		for _, arc in { 0, 1 } do
			for _, roll in { 0, 1 } do
				for turn = 0, 7 do
					local tag = ("%s, место %g, дуга %g, откат %g на %d°"):format(throw[1], side, arc, roll, turn * 45)
					fly(tag, throw[2], (side - 0.5) * 2 * MapLayout.Cannons.max, { side, arc, roll, turn / 8, 0.5 })
				end
			end
		end
	end
end

print(
	("  бросков %d: поворот за 0.1 с до %.1f°, вниз до %.1f°, верх тела в последние 0.2 с ≥ %.2f, после удара %.3f°"):format(
		count,
		worst.turn,
		worst.down,
		worst.late,
		worst.moved
	)
)
check(worst.turn <= 45, ("поворот %.1f° за 0.1 с"):format(worst.turn))
check(worst.down <= Land.Down + 0.5, ("вниз наклонён на %.1f°"):format(worst.down))
check(worst.late > 0, "в последние 0.2 с верх тела ниже ног")
check(worst.moved < 0.1, "от удара до покоя тело поворачивается")

if failed > 0 then
	print(("Приземление: ошибок %d"):format(failed))
	process.exit(1)
end
print("Приземление на ноги: порядок")
