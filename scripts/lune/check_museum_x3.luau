--!nocheck
-- Проверка набора музея ×3 (D115–D117, docs/MUSEUM_X3_PLAN.md) без Roblox Studio (Lune), до стройки: поля обоих наборов
-- одинаковы; хранилище обычного размера — под полом, со свободным проходом от двери до комнаты; тумба у входа не
-- задевает крыльцо, статуи и поле качалки; пять повёрнутых участков, их тумбы, крыши и хранилища не пересекаются и стоят
-- на земле, место за полосой броска пустое; дальность «Украсть» — как в плане. Старый набор сверяет dump_museum.luau,
-- общую раскладку обоих — check_museum_layout.luau. Запуск: lune run scripts/lune/check_museum_x3.luau. Ошибка — код 1.

local process = require("@lune/process")

local Env = require("./env")

local roblox = Env.roblox
local Vector3, CFrame = roblox.Vector3, roblox.CFrame
Env.UseSet("X3")
local Shared = "ReplicatedStorage.Shared."
local MuseumSet = Env.Require(Shared .. "Config.MuseumSet")
local B = Env.Require(Shared .. "Config.MuseumLayoutB")
local Old = Env.Require(Shared .. "Config.MuseumSets.Old")
local X3 = Env.Require(Shared .. "Config.MuseumSets.X3")
local GameConfig = Env.Require(Shared .. "Config.GameConfig")
local Items = Env.Require(Shared .. "Config.Items")
local MonsterSize = Env.Require(Shared .. "MonsterSize")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
local L = MuseumSet.Layout

local HEAD = 5.5 -- рост персонажа с запасом
local EPS = 1e-3
local failed, passed = 0, 0
local function check(ok: boolean, message: string)
	if ok then
		passed += 1
	else
		failed += 1
		print("  ОШИБКА " .. message)
	end
end

print("Набор:")
check(MuseumSet.Name == "X3" and L ~= B, "выбран не X3")
-- Поля одинаковые: чего нет в одном из наборов — ошибка в игре только после включения.
local function same(a: any, b: any, path: string)
	if type(a) ~= "table" or type(b) ~= "table" then
		check(typeof(a) == typeof(b), path .. ": разные типы")
		return
	end
	for key in b do
		-- списки (деревья, лампы) могут быть разной длины
		check(type(key) == "number" or a[key] ~= nil, ("%s.%s: нет в старом"):format(path, tostring(key)))
	end
	for key, value in a do
		if type(key) == "string" then
			check(b[key] ~= nil, ("%s.%s: нет в ×3"):format(path, key))
			if b[key] ~= nil then
				same(value, b[key], path .. "." .. key)
			end
		end
	end
end
same(Old, X3, "набор")
for key, value in B do
	check(L[key] ~= nil, "раскладка: нет поля " .. key)
	if L[key] ~= nil and not table.find({ "Shell", "Colors", "MeshColors", "MeshScale", "PedestalScale" }, key) then
		same(value, L[key], "раскладка." .. key)
	end
end
for key in L do
	check(B[key] ~= nil or key == "Plinth", "раскладка: лишнее поле " .. key)
end

-- Прямоугольники в осях музея: { x0, x1, z0, z1 }.
local function rect(x0, x1, z0, z1)
	return { math.min(x0, x1), math.max(x0, x1), math.min(z0, z1), math.max(z0, z1) }
end
local function hit(a, b): boolean
	return a[1] < b[2] - EPS and b[1] < a[2] - EPS and a[3] < b[4] - EPS and b[3] < a[4] - EPS
end

print("Хранилище:")
local P, F = L.Plot, L.Size.Floor
local V, ST, DOOR, R = P.Vault, P.Stair, L.Ramp.Door, L.Ramp
check(V.Floor + F < 0 and V.Ceiling + F <= EPS, "потолок выше земли")
check(
	math.abs((V.Ceiling - V.Floor) - 11.8) < EPS and math.abs((V.X1 - V.X0) - (B.Plot.Vault.X1 - B.Plot.Vault.X0)) < EPS,
	"размер комнаты не прежний"
)
check(ST.Steps + 1 == -V.Floor, "ступени не доходят до пола")
check(ST.Z0 + ST.Steps <= V.Z1 - 2.5, "у низа лестницы нет площадки")
check(ST.X0 >= V.X0 - EPS and ST.X1 <= V.X1, "лестница мимо комнаты")
check(
	DOOR.X0 >= ST.X0 and DOOR.X1 <= ST.X1 and DOOR.X0 > -R.X1 and DOOR.X1 < -R.X0,
	"дверь не в торце пандуса над лестницей"
)
check(math.abs(DOOR.Z1 - ST.Z0) < EPS and DOOR.Z0 > R.Z0, "дверь не у начала лестницы")
check(
	DOOR.X1 - DOOR.X0 >= GameConfig.MonsterSize.VaultWidth and DOOR.Height == B.Ramp.Door.Height,
	"ноша не проходит в дверь"
)
-- проход от двери до комнаты: над каждой ступенью — рост персонажа, пока голова не ниже потолка комнаты
local function solid(x: number, y0: number, y1: number, z: number): string?
	for _, s in L.Shell do
		if
			x > s.lo.X + EPS
			and x < s.hi.X - EPS
			and z > s.lo.Z + EPS
			and z < s.hi.Z - EPS
			and y0 < s.hi.Y - EPS
			and y1 > s.lo.Y + EPS
		then
			return s.role
		end
	end
	return nil
end
local x = (DOOR.X0 + DOOR.X1) / 2
for z = R.Z0 - 3, ST.Z0 + ST.Steps + 2, 0.25 do
	local step = if z < ST.Z0 then 0 else math.min(math.floor(z - ST.Z0) + 1, -V.Floor)
	local foot = F - step
	local role = solid(x, foot + 0.05, foot + HEAD, z)
	check(role == nil, ("проход в хранилище закрыт (%s) на z %.2f"):format(tostring(role), z))
	-- наклонная плита пандуса — выше прохода
	if z > R.Z0 + 1.5 then
		local under = F + (L.Size.Floor2 - F) * (R.Z1 - z) / (R.Z1 - R.Z0) - R.Slab * 1.7
		check(under > F + DOOR.Height, "проход упирается в пандус")
	end
end
-- проход закрыт стенами: из-под пандуса в колодец не упасть и из прохода не выйти
for z = ST.Z0 + 0.25, ST.Z0 + ST.Steps, 0.5 do
	for _, side in { ST.X0 - 0.4, ST.X1 + 0.4 } do
		check(
			solid(side, F + 0.1, F + 3, z) == "Wall",
			("нет стены прохода x %.1f z %.1f"):format(side, z)
		)
	end
end
check(
	P.VaultTerminal.X > V.X0 + 3
		and P.VaultSecurity.X < V.X1 - 3
		and P.VaultTerminal.Z < V.Z1
		and P.VaultTerminal.Y > V.Floor + 1
		and P.VaultTerminal.Y < V.Floor + 4,
	"пульты не у задней стены комнаты"
)
for i, at in P.VaultLights do
	check(i == 3 or (at.X > V.X0 and at.X < V.X1 and at.Y < V.Ceiling), "лампа не в комнате: " .. i)
end
local exit = P.VaultExit
check(
	exit.Z < DOOR.Z0 - 1 and exit.X > DOOR.X0 and exit.X < DOOR.X1,
	"выставляет не перед дверью"
)
local near = P.VaultApproach
check(
	near.X0 < DOOR.X0
		and near.X1 > DOOR.X1 + GameConfig.MonsterSize.HandWidth / 2
		and DOOR.Z0 - near.Z0 >= GameConfig.MonsterSize.HandWidth / 2,
	"ноша уменьшается слишком поздно"
)

print("Места и постаменты:")
for slot, old in { [2] = 8, [8] = 2, [3] = 9, [9] = 3 } do
	local here, there = L.Places[slot], B.Places[old]
	check(
		(here.center - there.center * 3).Magnitude < EPS and here.zone == there.zone and here.face == there.face,
		"место " .. slot .. " не переехало"
	)
	check(here.unlock == B.Places[slot].unlock, "уровень места " .. slot .. " изменился")
end
for rarity, want in { Common = 12, Rare = 14.25, Epic = 21 } do
	local reach = GameConfig.Theft.Distance + (L.Pedestal[rarity][1] - L.ReachBase) / 2
	check(math.abs(reach - want) < EPS, ("«Украсть» %s: %g вместо %g"):format(rarity, reach, want))
end
check(
	GameConfig.Theft.Distance + (L.Central.Width - L.ReachBase) / 2 == 25.5,
	"«Украсть» у главного не 25.5"
)
check(GameConfig.Theft.Distance + L.RoofAccess.Spot.Reach == 48, "«Украсть» на крыше не 48")
local plaque = L.Lectern
local top = plaque.Top + plaque.Size.Y / 2 * math.cos(math.rad(plaque.Tilt))
check(
	top <= L.Pedestal.Common[2] + GameConfig.MonsterSize.Height.Common / 3 + 0.05,
	("табличка закрывает Обычного: верх %.2f"):format(top)
)
check(L.Central.StepHeight / 3 <= 0.8 + EPS, "ступени главного пьедестала выше 0.8")
local ladder = L.RoofAccess.Ladder
local length = (ladder.Head - ladder.Foot).Magnitude
check(math.abs(length - 63.6) < 0.1 and length / ladder.Treads < 2.5, ("лестница %.1f"):format(length))

check(R.X1 + R.Side.Into > L.Size.InnerX, "щель между плитой пандуса и стеной")
-- нижняя ступень главного пьедестала (роль Step) не задевает зоны защиты; капкан и ловушка — полуширина 1.3
for _, s in L.Shell do
	if s.role == "Step" then
		for i, zone in P.Allowed do
			local wide = { zone[1] - 1.3 + EPS, zone[2] + 1.3 - EPS, zone[3] - 1.3 + EPS, zone[4] + 1.3 - EPS }
			local step = { s.lo.X, s.hi.X, s.lo.Z, s.hi.Z }
			local covered = P.Forbidden[2]
			local blocked = covered[1] <= step[1] - 1.3 + EPS
				and covered[2] >= step[2] + 1.3 - EPS
				and covered[3] <= step[3] - 1.3 + EPS
				and covered[4] >= step[4] + 1.3 - EPS
			check(
				not hit(wide, step) or blocked,
				("зона защиты %d заходит на ступень"):format(i)
			)
		end
	end
end
check(
	GameConfig.Carry.DropForward >= GameConfig.MonsterSize.HandWidth / 2 + 1,
	"брошенный монстр накрывает игрока"
)

print("Тумба у входа:")
local T = L.Plinth
local plinth = rect(T.At.X - T.Size.X / 2, T.At.X + T.Size.X / 2, T.At.Z - T.Size.Z / 2, T.At.Z + T.Size.Z / 2)
check(plinth[4] < L.Size.Porch, "тумба задевает крыльцо")
check(plinth[1] > P.Door.Size.X / 2, "тумба закрывает ворота")
local yard = X3.Map.Yard
local field = rect(-yard.field.X - 6, -yard.field.X + 6, yard.field.Y - 6, yard.field.Y + 6)
check(
	not hit(plinth, field) and field[4] < L.Size.Porch,
	"поле качалки у тумбы или на крыльце"
)
for _, s in L.Statues do
	check(s.top.Y < T.Size.Y, "постамент статуи выше тумбы")
	local half = Vector3.new(15.6, 0, 9.9) -- низ каменного постамента статуи в общей модели ×3
	local base = rect(s.top.X - half.X, s.top.X + half.X, s.top.Z - half.Z, s.top.Z + half.Z)
	check(not hit(field, base), "поле качалки под статуей")
	if s.top.X > 0 then
		check(
			base[1] >= plinth[1] and base[2] <= plinth[2],
			"постамент статуи торчит из тумбы"
		)
	end
end
local longest, widest = 0, 0
for id, def in Items do
	if def.stage then
		local size = MonsterSize.Size(id, "Legendary", "Roof")
		longest, widest = math.max(longest, size.Z), math.max(widest, size.X)
	end
end
check(widest <= T.Size.X + EPS, "Легендарный шире тумбы")
check(T.Stand + longest / 2 < 0, "Легендарный входит в фасад")
print(
	("  самый длинный Легендарный %.1f: z %.1f…%.1f, тумба z %.1f…%.1f"):format(
		longest,
		T.Stand - longest / 2,
		T.Stand + longest / 2,
		plinth[3],
		plinth[4]
	)
)

print("Карта:")
local function world(index: number, r)
	local cf = MapLayout.PlotCFrame(index)
	local a, b = cf * Vector3.new(r[1], 0, r[3]), cf * Vector3.new(r[2], 0, r[4])
	return rect(a.X, b.X, a.Z, b.Z)
end
local plots = X3.Map.Plots
local solids = {} -- { участок, имя, прямоугольник }
local roof = rect(-L.Roof.Outer, L.Roof.Outer, L.Roof.Front, L.Roof.BossBack)
local safe = MapLayout.SafeZone
for i, plot in plots do
	check(math.abs(plot.side) == 1, "у участка " .. i .. " нет стороны тумбы")
	local s = plot.side
	table.insert(solids, { i, "крыша", world(i, roof) })
	table.insert(solids, { i, "тумба", world(i, rect(s * plinth[1], s * plinth[2], plinth[3], plinth[4])) })
	local at = MapLayout.PlotYard(i)
	check(
		at.field.X * s < 0 and at.sign.X * s < 0,
		"качалка участка " .. i .. " со стороны тумбы"
	)
	local f = rect(at.field.X - 6, at.field.X + 6, at.field.Y - 6, at.field.Y + 6)
	table.insert(solids, { i, "качалка", world(i, f) })
	local hole = world(i, rect(V.X0 - V.Wall, V.X1 + V.Wall, V.Z0 - V.Wall, V.Z1 + V.Wall))
	check(
		math.abs(hole[1]) < safe.halfX and hole[4] < safe.back,
		"хранилище " .. i .. " за краем земли"
	)
	-- боковой музей не поворачивается задом к полосе: вход — к середине площади
	local look = MapLayout.PlotCFrame(i).LookVector
	check(
		if plot.turn == 0 then look.Z < -0.99 else look.X * plot.x < 0,
		"участок " .. i .. " смотрит не туда"
	)
end
for _, shop in MapLayout.Shops do
	local p = shop.position
	table.insert(solids, { 0, "лавка " .. shop.kind, rect(p.X - 17, p.X + 17, p.Z - 17, p.Z + 17) })
end
table.insert(solids, { 0, "за полосой", rect(-32, 32, 17, 24) })
table.insert(solids, { 0, "полоса", rect(-MapLayout.ThrowEdge.halfX, MapLayout.ThrowEdge.halfX, -1, 9) })
local spawn = MapLayout.Spawn.position
table.insert(solids, { 0, "появление", rect(spawn.X - 6, spawn.X + 6, spawn.Z - 6, spawn.Z + 6) })
for i, a in solids do
	local r = a[3]
	check(
		r[1] >= -safe.halfX and r[2] <= safe.halfX and r[4] <= safe.back and r[3] >= -1.5,
		("%s %d за краем площади: x %.1f…%.1f, z %.1f…%.1f"):format(
			a[2],
			a[1],
			r[1],
			r[2],
			r[3],
			r[4]
		)
	)
	for j = i + 1, #solids do
		local b = solids[j]
		if a[1] ~= b[1] or a[1] == 0 or a[2] == "тумба" or b[2] == "тумба" then
			check(
				a[1] == b[1] and a[1] ~= 0 and (a[2] == "крыша" or b[2] == "крыша") or not hit(r, b[3]),
				("%s %d и %s %d пересекаются"):format(a[2], a[1], b[2], b[1])
			)
		end
	end
end
local seen = {}
for _, index in X3.Map.Order do
	check(index >= 1 and index <= #plots and not seen[index], "порядок участков")
	seen[index] = true
end
check(X3.Map.CanyonOuter == Old.Map.CanyonOuter, "каньон сдвинулся")

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
