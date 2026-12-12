--!nocheck
-- Проверка цирковых пушек D101 (шаг 7) без Roblox Studio (Lune): набор World/CannonKit — частей ≤ 150 (корпус Part +
-- меши), просвет дула ≥ 4.5 (аватар R15 проходит плечами), высота ≤ 13, ствол наклонён 25–30°, у мешей есть ID;
-- места MapLayout.Cannons — 5 штук, x 0, ±16, ±32, дула на полосе броска (|x| ≤ ThrowEdge.halfX), между плитами 3,
-- крайние плиты внутри стен каньона (±halfX с запасом ≥ 1),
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
table.sort(C.xs)
check(#C.xs == 5, "пушек 5")
local want = { -32, -16, 0, 16, 32 }
local same = true
for i, x in want do
	same = same and C.xs[i] == x
end
check(
	same,
	"места x 0, ±16, ±32 (владелец 2026-12-12: при ±40 крайние в стенах каньона)"
)
local gaps = true
for i = 2, #C.xs do
	gaps = gaps and math.abs((C.xs[i] - C.xs[i - 1]) - 2 * halfX - 3) < EPS
end
check(gaps, "между плитами 3 стада, плиты не перекрываются")
check(
	C.xs[#C.xs] + halfX <= edge.halfX - 1 and C.xs[1] - halfX >= -edge.halfX + 1,
	"крайние плиты внутри стен каньона (±" .. edge.halfX .. ", запас ≥ 1)"
)
local muzzleZ = C.z + lo.z
local onStrip = true
for _, x in C.xs do
	onStrip = onStrip and math.abs(x) <= edge.halfX + EPS
end
check(onStrip, "дула всех пяти — на полосе броска ±" .. edge.halfX)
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
