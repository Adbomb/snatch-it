--!nocheck
-- Проверка цирковых пушек D101 (шаг 7) без Roblox Studio (Lune): набор World/CannonKit — частей ≤ 150 (корпус Part +
-- меши), просвет дула ≥ 4.5 (аватар R15 проходит плечами), высота ≤ 13, ствол наклонён 25–30°, у мешей есть ID;
-- места пушек D102 (MapLayout.CannonPlace): до 5 пушек по игрокам — встают всегда, между центрами ≥ 14, не в стенах
-- каньона (±halfX с запасом ≥ 1), дула на полосе броска,
-- плиты не перекрываются, плита стоит на клетках полосы и не уходит за край обрыва назад от дула.
-- Запуск из корня репозитория: lune run scripts/lune/check_cannon.luau. Ошибка — код 1.

local process = require("@lune/process")

local Env = require("./env")

local Kit = Env.Require("ServerScriptService.Server.World.CannonKit")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")

local failed = 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if not ok then
		failed += 1
	end
end

local EPS = 1e-3
local parts, meshes, tris = #Kit.Parts, 0, 0
local lo, hi = { x = math.huge, y = math.huge, z = math.huge }, { x = -math.huge, y = -math.huge, z = -math.huge }
local function grow(a, b)
	lo.x, lo.y, lo.z = math.min(lo.x, a.X), math.min(lo.y, a.Y), math.min(lo.z, a.Z)
	hi.x, hi.y, hi.z = math.max(hi.x, b.X), math.max(hi.y, b.Y), math.max(hi.z, b.Z)
end
for _, box in Kit.Parts do
	grow(box.lo, box.hi)
	tris += 12
end
local ids, barrel = true, 0
for _, m in Kit.Meshes do
	meshes += 1
	tris += m.tris
	grow(m.center - m.size / 2, m.center + m.size / 2)
	ids = ids and string.match(m.mesh, "^rbxassetid://%d+$") ~= nil
	if m.barrel then
		barrel += 1
	end
end
print(
	("  пушка: Part %d + мешей %d, треугольников %d; габарит %.2f × %.2f × %.2f"):format(
		parts,
		meshes,
		tris,
		hi.x - lo.x,
		hi.y - lo.y,
		hi.z - lo.z
	)
)
check(parts + meshes <= 150, "частей на пушку ≤ 150 (D101)")
check(
	meshes == 5 and barrel == 3 and ids,
	"5 мешей с ID, у ствола — 3 (пластик, золото, искра)"
)
check(2 * Kit.Bore >= 4.5, ("просвет дула %.2f ≥ 4.5"):format(2 * Kit.Bore))
check(hi.y <= 13 + EPS and lo.y >= -EPS, ("высота %.2f ≤ 13, низ на земле"):format(hi.y))
check(Kit.Elev >= 25 and Kit.Elev <= 30, ("наклон ствола %g° в 25…30"):format(Kit.Elev))

local C, edge = MapLayout.Cannons, MapLayout.ThrowEdge
local plate = Kit.Parts[1] -- нижняя плита — самая большая
local halfX = (plate.hi.X - plate.lo.X) / 2
check(C.count == 5, "пушек на полосе — не больше 5 (участков 5)")
check(
	C.gap >= 2 * halfX + 1 and C.gap >= 14,
	("между центрами ≥ %g (плита %g + зазор, правило ≥ 14)"):format(C.gap, 2 * halfX)
)
check(
	C.max + halfX <= edge.halfX - 1,
	"крайние плиты внутри стен каньона (±" .. edge.halfX .. ", запас ≥ 1)"
)
-- D102: места по игрокам — 20 000 случайных заходов и уходов (до 5 пушек), а также худшие расстановки; каждая пушка
-- встаёт, плиты не пересекаются (центры ≥ gap) и не заходят в стены, на пустой полосе — почти у игрока
-- свой генератор (в Lune нет Random): линейный конгруэнтный, повторяемый
local seed = 102
local function nextNumber(lo: number, hi: number): number
	seed = (seed * 1103515245 + 12345) % 2147483648
	return lo + (hi - lo) * seed / 2147483648
end
local placedOk, overlapOk, wallOk, nearShift = true, true, true, 0
local taken = {}
for _ = 1, 20000 do
	if #taken > 0 and (#taken == C.count or nextNumber(0, 1) < 0.45) then
		table.remove(taken, math.floor(nextNumber(1, #taken + 1 - 1e-9)))
	else
		local x = nextNumber(-edge.halfX, edge.halfX)
		local p = MapLayout.CannonPlace(x, taken)
		if not p then
			placedOk = false
		else
			local cx = math.clamp(x, -C.max, C.max)
			local free = true
			for _, t in taken do
				overlapOk = overlapOk and math.abs(t - p) >= C.gap - EPS
				free = free and math.abs(t - cx) >= C.gap - EPS
			end
			wallOk = wallOk and math.abs(p) + halfX <= edge.halfX - 1 + EPS
			if free and #taken == 0 then
				nearShift = math.max(nearShift, math.abs(p - cx))
			end
			table.insert(taken, p)
		end
	end
end
-- худшее: три пушки через 19 стад (без запаса закрыли бы полосу) и плотные ряды — всё равно встают все пять
for _, start in { { 0 }, { -19, 0, 19 }, { -20, -6, 8, 22 }, { 32, -32 }, { 5 } } do
	local t = {}
	for _, x in start do
		local p = MapLayout.CannonPlace(x, t)
		placedOk = placedOk and p ~= nil
		table.insert(t, p)
	end
	while #t < C.count do
		local p = MapLayout.CannonPlace(nextNumber(-40, 40), t)
		placedOk = placedOk and p ~= nil
		if not p then
			break
		end
		for _, q in t do
			overlapOk = overlapOk and math.abs(q - p) >= C.gap - EPS
		end
		table.insert(t, p)
	end
	placedOk = placedOk and MapLayout.CannonPlace(0, t) == nil -- шестой — места нет
end
check(placedOk, "каждому из 5 игроков место есть, шестому — нет")
check(overlapOk, "пушки не пересекаются: между центрами ≥ " .. C.gap)
check(wallOk, "пушки не заходят в стены каньона")
-- запас на остальных (5 × 13 в 80) двигает первую пушку от игрока не больше чем на несколько стад
check(
	nearShift <= 4,
	("на пустой полосе пушка — у игрока (сдвиг до %.1f ≤ 4 стад)"):format(
		nearShift
	)
)
local onStrip = math.abs(MapLayout.CannonFrame(C.max).X) <= edge.halfX + EPS
local muzzleZ = C.z + lo.z
check(onStrip, "дула — на полосе броска ±" .. edge.halfX)
check(
	muzzleZ >= edge.z0 - 1,
	("дуло свешивается над краем не дальше 1 стада (z %.2f, край %g)"):format(
		muzzleZ,
		edge.z0
	)
)
check(C.z + plate.lo.Z >= edge.z0 - EPS, "плита не свешивается с обрыва")
check(
	math.abs(C.y - (MapLayout.Heights.Ground + 0.12)) < EPS,
	"плита стоит на клетках полосы (Ground + 0.12)"
)

print(if failed == 0 then "ИТОГ: ок" else ("ИТОГ: ошибок %d"):format(failed))
if failed > 0 then
	process.exit(1)
end
