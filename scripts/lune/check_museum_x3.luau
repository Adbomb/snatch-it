--!nocheck
-- Проверка набора музея ×3 (D115–D117, docs/MUSEUM_X3_PLAN.md) без Roblox Studio (Lune), до стройки: поля обоих наборов
-- одинаковы; хранилище обычного размера — под полом, со свободным проходом от двери до комнаты; тумба у входа не
-- задевает крыльцо, статуи и поле качалки; низкая стенка фасада и кадки — как решено, проход свободен; зоны защиты держат
-- плиту ловушки 7.8 подальше от ступеней, луча, мебели и постаментов; дверь взлома и лазер «Вход» — на своих местах; пять повёрнутых участков, их тумбы, крыши и хранилища не пересекаются и стоят
-- на земле, место за полосой броска пустое; дальность «Украсть» — как в плане. Пять участков собираются кодом игры
-- (Util/PartBuilder, World/Models/MuseumB): место крыши 21 — со стороны тумбы, тумба — ровно по размеру и месту, на
-- вывеске — имя хозяина или название, статуя стоит на тумбе, прячется и возвращается; из закрытых мест в мире стоят только
-- два следующих за открытыми; вход в хранилище закрыт глухой стенкой, щелей нет. Лестница на крышу (D123) — тоже кодом
-- игры: закреплена и твёрдая, по ней и мимо неё проходят, табличка и подписи плит ничего не режут, вся она — «в музее»
-- (MuseumSpace.WithinLocal), а точка за дверью — снаружи и свободна. Старый набор сверяет
-- dump_museum.luau, общую раскладку обоих — check_museum_layout.luau.
-- Запуск: lune run scripts/lune/check_museum_x3.luau. Ошибка — код 1.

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
local DefenseRules = Env.Require(Shared .. "DefenseRules")
local DefenseModels = Env.Require("ServerScriptService.Server.World.Models.Defense")
local FurnitureMeshes = table.clone(Env.Require("ServerScriptService.Server.World.MuseumBKit").Meshes)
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
-- площадь, сдвиг досок крыши и свой размер поля качалки; лампа места спереди (D135) — целой веткой LAMP
local LAMP = "раскладка.Lights.Lamp"
local ONLY_X3 = { ["набор.Map"] = "Plaza", ["раскладка.RoofAccess.Label"] = "Shift", ["набор.Map.Yard"] = "size" }
local function same(a: any, b: any, path: string)
	if type(a) ~= "table" or type(b) ~= "table" then
		check(typeof(a) == typeof(b), path .. ": разные типы")
		return
	end
	for key in b do
		-- списки (деревья, лампы) могут быть разной длины
		check(
			type(key) == "number" or a[key] ~= nil or ONLY_X3[path] == key or key == "Shield" or path == LAMP, -- и щиты у ворот (D126)
			("%s.%s: нет в старом"):format(path, tostring(key))
		)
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
	if
		L[key] ~= nil
		and not table.find({ "Shell", "Colors", "MeshColors", "MeshScale", "PedestalScale", "LecternBy" }, key)
	then
		same(value, L[key], "раскладка." .. key)
	end
end
for key in L do
	check(
		B[key] ~= nil or key == "Plinth" or key == "FarWall" or key == "Pen", -- загоны — check_pens
		"раскладка: лишнее поле " .. key
	)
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
for rarity, want in { Common = 14, Rare = 16.25, Epic = 23 } do
	local reach = GameConfig.Theft.Distance + (L.Pedestal[rarity][1] - L.ReachBase) / 2
	check(math.abs(reach - want) < EPS, ("«Украсть» %s: %g вместо %g"):format(rarity, reach, want))
end
check(
	GameConfig.Theft.Distance + (L.Central.Width - L.ReachBase) / 2 == 27.5,
	"«Украсть» у главного не 27.5"
)
-- «Display» видна тому, кто встал перед табличкой пустого места, и высокому аватару: корень у него до 5.2 над полом, до
-- таблички — 1.5 (честный прогон 2026-12-25).
for rarity, want in { Common = 13.5, Rare = 15.75, Epic = 22.5 } do
	local size, plaque = L.Pedestal[rarity], (L.LecternBy[rarity] or L.Lectern).Size
	local reach = GameConfig.Museum.DisplayDistance + (size[1] - L.ReachBase) / 2
	local away = size[1] / 2 + L.Lectern.Offset + plaque.Y / 2 * math.sin(math.rad(L.Lectern.Tilt)) + 1.5
	local far = math.sqrt(away ^ 2 + (5.2 - size[2] / 2) ^ 2)
	check(math.abs(reach - want) < EPS, ("«Display» %s: %g вместо %g"):format(rarity, reach, want))
	check(far <= reach, ("«Display» %s не видна перед табличкой: %.1f дальше %g"):format(rarity, far, reach))
end
check(GameConfig.Theft.Distance + L.RoofAccess.Spot.Reach == 50, "«Украсть» на крыше не 50")
-- Таблички: у Обычного закрыто не больше 20 % его роста (владелец 2026-12-24). Монстр — плоскость в середине постамента,
-- камера на высоте h, игрок в dist стадах от неё, камера ещё на 12.5 дальше.
local tilt = math.rad(L.Lectern.Tilt)
local own = L.LecternBy.Common
local function covered(h: number, dist: number): number
	local far = dist + 12.5
	local y = own.Top + own.Size.Y / 2 * math.cos(tilt)
	local z = L.Pedestal.Common[1] / 2 + L.Lectern.Offset - own.Size.Y / 2 * math.sin(tilt)
	return math.max(0, h + (y - h) * far / (far - z) - L.Pedestal.Common[2]) / GameConfig.MonsterSize.Height.Common
end
for _, dist in { 20, 35, 60 } do
	for _, h in { 6, 7.7 } do -- 7.7 — обычная камера Roblox
		local share = covered(h, dist)
		check(
			share <= 0.2,
			("табличка закрывает %.0f %% Обычного с %d"):format(share * 100, dist)
		)
	end
end
local above = own.Top - own.Size.Y / 2 * math.cos(tilt) - 2.33 -- верх пюпитра у Обычного
check(
	above >= 0 and above < 0.15,
	("табличка Обычного висит над пюпитром на %.2f"):format(above)
)
check(L.Lights.Lantern.range == 24, "фонарь у крыльца — не 24")
check(
	GameConfig.Presentation.LightBrightness == 2.4 and Old.Presentation.LightBrightness == 6,
	"яркость прожектора показа"
)
for rarity, front in L.Lights.Lamp.Front do -- лампа — между местом и зрителем, выше монстра точка взгляда не бывает
	local size = L.Pedestal[rarity]
	check(
		front.ahead > size[1] / 2 and front.y > front.aim and front.range <= 120 and front.angle <= 180,
		"лампа места спереди: " .. rarity
	)
	check(front.range > math.sqrt(front.ahead ^ 2 + (front.y - front.aim) ^ 2) + 5, "лампа не достаёт: " .. rarity)
end
check(B.Lights.Lamp.Front == nil, "у набора «B» лампа — как была")
for name, light in L.Lights do
	check(light.range <= 120, "свет дальше предела Roblox: " .. name)
end
for _, s in L.Shell do
	check(s.role ~= "Slab" or math.abs(s.hi.Y - L.Size.Floor2) > EPS, "пол балкона — тёплый")
end
for _, name in L.Precise do
	check(table.find(L.StaticMeshes, name) ~= nil, "нет такого меша отделки: " .. name)
end
check(L.Central.StepHeight / 3 <= 0.8 + EPS, "ступени главного пьедестала выше 0.8")
local ladder = L.RoofAccess.Ladder
local length = (ladder.Head - ladder.Foot).Magnitude
check(math.abs(length - 63.6) < 0.1 and length / ladder.Treads < 2.5, ("лестница %.1f"):format(length))

check(R.X1 + R.Side.Into > L.Size.InnerX, "щель между плитой пандуса и стеной")

print("Зал новичка (вариант А):")
local lowWalls = 0
for _, s in L.Shell do
	if s.role == "Wall" and s.lo.Z < EPS and s.hi.Z < 3 + EPS then
		local x0, x1 = math.min(math.abs(s.lo.X), math.abs(s.hi.X)), math.max(math.abs(s.lo.X), math.abs(s.hi.X))
		if math.abs(x0 - 24) < 1e-2 and math.abs(x1 - 53.4) < 1e-2 then
			lowWalls += 1
			check(
				math.abs(s.hi.Y - F - 1.2) < EPS and math.abs(s.lo.Y - F) < EPS,
				"низкая стенка фасада не 1.2"
			)
		end
	end
end
check(lowWalls == 2, "низких стенок фасада " .. lowWalls)
for i, want in
	{
		[1] = Vector3.new(-49, F, 12.6),
		[2] = Vector3.new(49, F, 12.6),
		[5] = Vector3.new(-30, 2.1, -13.8),
		[6] = Vector3.new(30, 2.1, -13.8),
	}
do
	check((L.Planters[i] - want).Magnitude < 1e-2, "кадка " .. i .. " не там")
end
for i, at in L.Planters do
	local old = B.Planters[i] * 3
	check(i <= 2 or i == 5 or i == 6 or (at - old).Magnitude < EPS, "кадка " .. i .. " сдвинулась")
	local h = FurnitureMeshes.Planter.size * L.MeshScale.Planter / 2
	for _, s in L.Shell do
		check(
			at.X + h.X <= s.lo.X
				or at.X - h.X >= s.hi.X
				or at.Z + h.Z <= s.lo.Z
				or at.Z - h.Z >= s.hi.Z
				or s.hi.Y <= at.Y + EPS
				or s.lo.Y >= at.Y + h.Y * 2,
			"кадка " .. i .. " в детали " .. s.role
		)
	end
end
-- через стенку проходят: над ней — рост персонажа, до стенки и за ней — пол
for wx = 26, 52, 2 do
	for z = -3, 8, 0.5 do
		local top = if z > 0 and z < 3 then F + 1.2 else F
		check(
			solid(wx, top + 0.05, top + HEAD, z) == nil,
			("над стенкой фасада занято: x %g z %g"):format(wx, z)
		)
	end
end

print("Зоны защиты (плита ловушки 7.8):")
local cfg = GameConfig.Defense
local plate = DefenseModels.Trap(DefenseRules.ModelScale(cfg, "Trap"))[1].size
check(math.abs(plate.X - 7.8) < EPS and math.abs(plate.Z - 7.8) < EPS, "плита ловушки не 7.8")
local DEVICE = 3.9 -- полуширина плиты
for name, want in
	{
		["зона 1"] = { P.Allowed[1], { -52.8, -35.9, 39, 104.9 } },
		["зона 2"] = { P.Allowed[2], { 35.9, 52.8, 39, 104.9 } },
		["зона 3"] = { P.Allowed[3], { -52.8, 52.8, 104.9, 107.1 } },
		["зона 4"] = { P.Allowed[4], { -52.8, 52.8, 114.9, 129.6 } },
		["ступень"] = { P.Forbidden[2], { -35.9, 35.9, 33.1, 104.9 } },
	}
do
	for k = 1, 4 do
		check(math.abs(want[1][k] - want[2][k]) < 1e-2, ("%s: %d-е число %g"):format(name, k, want[1][k]))
	end
end
-- что плита не должна задеть: { имя, прямоугольник } на полу первого этажа
local around = {}
local function block(name: string, at, hx: number, hz: number)
	table.insert(around, { name, rect(at.X - hx, at.X + hx, at.Z - hz, at.Z + hz) })
end
for _, s in L.Shell do
	if s.role == "Step" then
		table.insert(around, { "ступень", rect(s.lo.X, s.hi.X, s.lo.Z, s.hi.Z) })
	end
end
for name, beam in cfg.Lasers do
	table.insert(around, { "луч " .. name, rect(beam.x0, beam.x1, beam.z - EPS, beam.z + EPS) })
end
for _, bench in L.Benches do
	local size = FurnitureMeshes.Bench.size * L.MeshScale.Bench / 2 -- вдоль x, на месте повёрнута лицом по x
	block("скамейка", bench.center, size.Z, size.X)
end
for _, at in L.Planters do
	block("кадка", at, 1.4 * L.MeshScale.Planter, 1.4 * L.MeshScale.Planter) -- обод; листва выше ловушки
end
block("сундук", P.Chest.Center, GameConfig.Museum.ChestSize.Z / 2, GameConfig.Museum.ChestSize.X / 2)
local centers = {}
for _, place in L.Places do
	table.insert(centers, place.center)
	if place.center.Y < L.Size.Floor2 then
		local half = if place.zone == "Center" then L.Central.Width / 2 else L.Pedestal.Legendary[1] / 2
		block("постамент " .. place.slot, place.center, half, half)
	end
end
local spots, free = 0, {}
local bad: string? = nil -- первое место, где плита что-то задевает
local function trySpot(zone: number, px: number, pz: number)
	if DefenseRules.CheckFreeSpot(cfg, Vector3.new(px, 0, pz), centers, P.Chest.Center, {}) then
		return
	end
	spots += 1
	free[zone] = (free[zone] or 0) + 1
	local device = rect(px - DEVICE, px + DEVICE, pz - DEVICE, pz + DEVICE)
	for _, thing in around do
		if not bad and hit(device, thing[2]) then
			bad = ("ловушка на x %g z %g задевает: %s"):format(px, pz, thing[1])
		end
	end
end
for i, zone in P.Allowed do
	for px = zone[1], zone[2] + EPS, 0.3 do
		for pz = zone[3], zone[4] + EPS, 0.1 do
			trySpot(i, px, pz)
		end
		trySpot(i, px, zone[4])
	end
end
check(bad == nil, tostring(bad))
for i = 1, #P.Allowed do
	check((free[i] or 0) > 0, "в зоне " .. i .. " некуда поставить ловушку")
end
check(cfg.Hall.DeviceGap >= DEVICE * 2 * math.sqrt(2), "две плиты 7.8 касаются")
print(("  проверено мест ловушки: %d"):format(spots))

print("Дверь взлома и лазер:")
local entrance = cfg.Lasers.Entrance
check(
	entrance.z == 5.8 and entrance.y == 2.4 and entrance.x1 == 18,
	"лазер «Вход» не там: z " .. entrance.z
)
check(cfg.Lasers.Gallery.z == 111 and cfg.Lasers.Gallery.y == 2.4, "лазер «Галерея» не там")
local door = DefenseModels.Door(cfg.Door)
for i, want in
	{
		{ "полотно", Vector3.new(35.8, 47.9, 1.8), 23.95 },
		{ "нижняя полоса", Vector3.new(35.8, 1.5, 2), 3.6 },
		{ "верхняя полоса", Vector3.new(35.8, 1.5, 2), 44.3 },
		{ "штурвал", Vector3.new(2.2, 7.2, 7.2), 8 },
		{ "ступица", Vector3.new(2.4, 2.7, 2.7), 8 },
		{ "лампа", Vector3.new(2.4, 1.5, 2.1), 13.3 },
	}
do
	local part = door[i]
	check(
		(part.size - want[2]).Magnitude < EPS and (part.cframe.Position - Vector3.new(0, want[3], 0)).Magnitude < EPS,
		("дверь, %s: %s на высоте %g"):format(want[1], tostring(part.size), part.cframe.Position.Y)
	)
end
local offset = DefenseModels.PromptOffset(cfg.Door)
check(
	offset ~= nil and (offset - Vector3.new(0, -20.95, 0)).Magnitude < EPS,
	"подсказка взлома не на высоте 3: " .. tostring(offset)
)
do -- щиты по бокам ворот (D126): от столба ворот до боковой стены, в толще фасада
	local s, z = cfg.Door.Shield, cfg.Door.At.Z
	check(
		math.abs(s.X0 - 24) < EPS and math.abs(s.X1 - 99.3) < EPS and math.abs(s.Top + F - 47) < EPS,
		"щиты не там"
	)
	check(
		s.Thick == 0.5 and s.Transparency == 0.6,
		"щиты не толщиной 0.5 или не прозрачные на 0.6"
	)
	for _, side in { -1, 1 } do
		check(
			solid(side * (s.X0 - 0.1), F + 1, F + 2, z) ~= nil and solid(side * (s.X1 + 0.1), F + 1, F + 2, z) ~= nil,
			"между щитом и стеной щель"
		)
	end
	for _, box in L.Shell do
		if box.hi.Y > F + EPS and box.lo.Y < 47 and box.hi.X > s.X0 and box.lo.X < s.X1 then
			for _, face in { box.lo.Z, box.hi.Z } do
				check(
					math.abs(math.abs(face - z) - s.Thick / 2) >= 0.1,
					"щит вровень с гранью корпуса: z " .. face
				)
			end
		end
	end
end
check(
	GameConfig.Carry.DropForward >= GameConfig.MonsterSize.HandWidth / 2 + 1,
	"брошенный монстр накрывает игрока"
)

print("Тумба у входа:")
local T = L.Plinth
-- тумба участка в осях музея, в сторону +x (у каждого участка своё plinth)
local function plinthOf(plot)
	local at = plot.plinth
	return rect(at - T.Size.X / 2, at + T.Size.X / 2, T.Z - T.Size.Z / 2, T.Z + T.Size.Z / 2)
end
local covers: { [any]: boolean } = {} -- участок → каменный постамент статуи закрыт тумбой
for i, plot in X3.Map.Plots do
	local plinth = plinthOf(plot)
	check(plinth[4] < L.Size.Porch, "тумба " .. i .. " задевает крыльцо")
	check(plinth[1] > P.Door.Size.X / 2 + 8, "тумба " .. i .. " закрывает ворота")
	covers[plot] = plinth[1] <= 57 - T.Stone
end
-- 2.4 — середина самого маленького персонажа над землёй: луч, начатый внутри тумбы, её не видит
check(
	GameConfig.Carry.DropAbove + 2.4 > T.Size.Y + 1,
	"брошенный у тумбы монстр окажется внутри неё"
)
local yard = X3.Map.Yard
-- Квадрат со сторонами size вокруг точки at во дворе (оси музея).
local function around(at, size)
	return rect(at.X - size.X / 2, at.X + size.X / 2, at.Y - size.Y / 2, at.Y + size.Y / 2)
end
local FIELD = GameConfig.Gym.FieldSize
check(
	yard.field.X == 38 and FIELD == roblox.Vector2.new(18, 18) and GameConfig.Gym.SignSpace == roblox.Vector2.new(12, 12),
	"поле качалки не 18 × 18 с серединой на x 38 или место таблички не 12 × 12"
)
local field = around(yard.field * roblox.Vector2.new(-1, 1), FIELD)
check(field[4] < L.Size.Porch, "поле качалки на крыльце")
do -- табличка «Улучшение»: ни табло, ни основание стойки не на поле
	local Gym = Env.Require("ServerScriptService.Server.World.Models.Gym")
	local own = around(yard.field, FIELD)
	local bricks = Gym.SignPost()
	table.insert(bricks, { size = Gym.SignBoard, cframe = CFrame.new() })
	for _, b in bricks do
		local x, z = yard.sign.X + b.cframe.Position.X, yard.sign.Y + b.cframe.Position.Z
		check(not hit(around(roblox.Vector2.new(x, z), roblox.Vector2.new(b.size.X, b.size.Z)), own), "табличка на поле")
	end
end
for i, plot in X3.Map.Plots do
	check(not hit(plinthOf(plot), field), "поле качалки у тумбы " .. i)
end
for _, s in L.Statues do
	check(s.top.Y < T.Size.Y, "постамент статуи выше тумбы")
	local half = Vector3.new(15.75, 0, 9.975) -- низ каменного постамента статуи в общей модели ×3 (museum_b_kit.py)
	local base = rect(s.top.X - half.X, s.top.X + half.X, s.top.Z - half.Z, s.top.Z + half.Z)
	check(not hit(field, base), "поле качалки под статуей")
	check(math.abs(math.abs(s.top.X) - 57) < EPS and T.Stone == half.X, "постамент статуи не там")
	for i, plot in if s.top.X > 0 then X3.Map.Plots else {} do
		-- постамент статуи либо целиком в тумбе, либо целиком снаружи (музеи 2 и 4)
		local plinth = plinthOf(plot)
		local inside = base[1] >= plinth[1] and base[2] <= plinth[2] and base[3] >= plinth[3] and base[4] <= plinth[4]
		check(
			if covers[plot] then inside else base[2] + 3 <= plinth[1],
			"постамент статуи торчит из тумбы " .. i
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
		T.Z - T.Size.Z / 2,
		T.Z + T.Size.Z / 2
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
local plinths, onPlinth = {}, {} -- { участок, прямоугольник }: тумбы и место самого большого Легендарного на них
local roof = rect(-L.Roof.Outer, L.Roof.Outer, L.Roof.Front, L.Roof.BossBack)
local safe = MapLayout.SafeZone
for i, plot in plots do
	check(math.abs(plot.side) == 1, "у участка " .. i .. " нет стороны тумбы")
	local s = plot.side
	table.insert(solids, { i, "крыша", world(i, roof) })
	local plinth = plinthOf(plot)
	table.insert(solids, { i, "тумба", world(i, rect(s * plinth[1], s * plinth[2], plinth[3], plinth[4])) })
	-- самый большой Легендарный на тумбе: крупнее тумбы только вперёд
	local x0, x1 = s * (plot.plinth - widest / 2), s * (plot.plinth + widest / 2)
	table.insert(onPlinth, { i, world(i, rect(x0, x1, T.Stand - longest / 2, T.Stand + longest / 2)) })
	table.insert(plinths, { i, world(i, rect(s * plinth[1], s * plinth[2], plinth[3], plinth[4])) })
	local at = MapLayout.PlotYard(i)
	check(
		at.field.X * s < 0 and at.sign.X * s < 0,
		"качалка участка " .. i .. " со стороны тумбы"
	)
	table.insert(solids, { i, "качалка", world(i, around(at.field, FIELD)) })
	local busy = MapLayout.PlotBusy(i)
	check(busy[1].size == FIELD and busy[2].size == GameConfig.Gym.SignSpace, "занятые места участка " .. i)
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
-- Соседние тумбы: между ними проходит игрок (не меньше 6), Легендарные друг в друга не входят
local function gap(a, b): number
	return math.max(a[1] - b[2], b[1] - a[2], a[3] - b[4], b[3] - a[4])
end
local nearest = math.huge
for i = 1, #plinths do
	for j = i + 1, #plinths do
		local d = gap(plinths[i][2], plinths[j][2])
		nearest = math.min(nearest, d)
		local who = ("тумбы %d и %d"):format(plinths[i][1], plinths[j][1])
		check(d >= 6 - EPS, ("%s: между ними %.1f"):format(who, d))
		check(
			gap(onPlinth[i][2], onPlinth[j][2]) > 0,
			who .. ": Легендарные входят друг в друга"
		)
	end
end
print(
	("  между ближними тумбами %.1f, самый широкий Легендарный %.1f"):format(
		nearest,
		widest
	)
)
local seen = {}
for _, index in X3.Map.Order do
	check(index >= 1 and index <= #plots and not seen[index], "порядок участков")
	seen[index] = true
end
check(X3.Map.CanyonOuter == Old.Map.CanyonOuter, "каньон сдвинулся")

print("Собранные участки:")
-- Чего нет у @lune/roblox (как в dump_museum.luau): сигналы детей, точки ламп, поворот и масштаб модели. Меши отделки
-- не строятся: здесь проверяются детали кода.
for _, name in { "ChildAdded", "ChildRemoved" } do
	roblox.implementProperty("Instance", name, function()
		return { Connect = function() end }
	end, function() end)
end
for _, name in { "Position", "WorldPosition" } do
	roblox.implementProperty("Attachment", name, function(self)
		return self:GetAttribute("Set" .. name) or Vector3.zero
	end, function(self, value)
		self:SetAttribute("Set" .. name, value)
	end)
end
local function pivotOf(model)
	return if model.PrimaryPart then model.PrimaryPart.CFrame else model.WorldPivot
end
local function partsOf(root)
	local list = {}
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(list, d)
		end
	end
	return list
end
roblox.implementMethod("Model", "GetPivot", pivotOf)
roblox.implementMethod("Model", "PivotTo", function(model, at)
	local move = at * pivotOf(model):Inverse()
	for _, part in partsOf(model) do
		part.CFrame = move * part.CFrame
	end
	model.WorldPivot = at
end)
roblox.implementMethod("Model", "GetScale", function(model)
	return model:GetAttribute("Scale") or 1
end)
roblox.implementMethod("Model", "ScaleTo", function(model, scale)
	local k, pivot = scale / model:GetScale(), pivotOf(model)
	for _, part in partsOf(model) do
		local at = pivot:ToObjectSpace(part.CFrame)
		part.CFrame = pivot * CFrame.new(at.Position * k) * at.Rotation
		part.Size *= k
	end
	model:SetAttribute("Scale", scale)
end)
table.clear(Env.Require("ServerScriptService.Server.World.MuseumBKit").Meshes)
-- вместо монстра статуи — невидимый корень и видимое тело со сдвигом от него
Env.Require("ServerScriptService.Server.Util.ItemFactory").Create = function()
	local root = roblox.Instance.new("Part")
	root.Size, root.Transparency = Vector3.new(8, 10, 12), 1
	local body = roblox.Instance.new("Part")
	body.Size, body.CFrame, body.Transparency = Vector3.new(5, 9, 11), CFrame.new(0.5, -0.4, 0.3), 0.25
	body.Parent = root
	return root
end
local PartBuilder = Env.Require("ServerScriptService.Server.Util.PartBuilder")
local MuseumB = Env.Require("ServerScriptService.Server.World.Models.MuseumB")
local FaceCheck = Env.Require("ServerScriptService.Server.World.FaceCheck")
local RoofSlots = Env.Require(Shared .. "RoofSlots")

local function close(a, b): boolean
	return (a - b).Magnitude < 5e-3
end
-- Габарит деталей (стоят по осям музея) в осях origin: наименьший и наибольший угол.
local function bounds(parts, origin)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, part in parts do
		local at = origin:ToObjectSpace(part.CFrame)
		local a, b = at * (part.Size / 2), at * (-part.Size / 2)
		lo, hi = lo:Min(a):Min(b), hi:Max(a):Max(b)
	end
	return lo, hi
end
-- Каменный постамент статуи со стороны +x в общей модели отделки ×3 (scripts/blender/museum_b_kit.py).
local STONE = { lo = Vector3.new(41.25, 0, -38.55), hi = Vector3.new(72.75, 6.75, -18.6) }
local PLAZA = Vector3.new(0, 0, -1)
local GROUND = 0.1 -- верх земли
check(math.abs(MapLayout.Heights.Ground - GROUND) < EPS, "верх земли не 0.1")
local folder = roblox.Instance.new("Folder")
local turns = {}
local museums = {}
do
	local far = L.FarWall
	local floor = false
	for _, box in L.Shell do
		local lo, hi = far.Corner - Vector3.one * far.Cube / 2, far.Corner + Vector3.one * far.Cube / 2
		floor = floor
			or box.role == "Floor"
				and (lo.X > box.lo.X and lo.Y > box.lo.Y and lo.Z > box.lo.Z)
				and (hi.X < box.hi.X and hi.Y < box.hi.Y and hi.Z < box.hi.Z)
	end
	check(floor and far.Corner.Z < 10, "кубик листа не внутри пола у фасада")
end
for i, plot in plots do
	local origin, s, tag = MapLayout.PlotCFrame(i), plot.side, " (участок " .. i .. ")"
	local built = PartBuilder.BuildPlot(i, origin, folder)
	local building = built.model:FindFirstChild("Building")
	turns[plot.turn] = true
	built.index = i
	table.insert(museums, built)
	check(built.side == s, "нет стороны тумбы" .. tag)

	-- места крыши: 21 — со стороны тумбы, при side −1 все четыре отражены
	for index, place in L.Roof.Places do
		local slot = RoofSlots.Slot(index)
		local want = Vector3.new(place.X * s, L.Roof.Top + L.Roof.Pad, place.Z)
		local frame = RoofSlots.Frame(slot, built.floorOrigin, 20, s)
		local at = origin:ToObjectSpace(frame)
		check(close(at.Position, want + Vector3.new(0, 10, 0)), "место " .. slot .. " не там" .. tag)
		check(close(at.LookVector, PLAZA), "место " .. slot .. " смотрит не на площадь" .. tag)
		local spot = origin:PointToObjectSpace(built.roofSpots[slot].CFrame.Position)
		local lift = Vector3.new(0, L.RoofAccess.Spot.Height, 0)
		check(close(spot, want + lift), "«Украсть» у места " .. slot .. " не там" .. tag)
	end
	-- закрытые места: за открытыми стоят два следующих — тумба, серый верх и табличка, — остальных в мире нет
	local standing = built.model:FindFirstChild("Showcases")
	local shown = 8 -- участок собран музеем 1-го уровня: открыты 6
	check(#standing:GetChildren() == shown, "мест у нового участка " .. #standing:GetChildren() .. tag)
	for _, case in { { 5, 12 }, { 9, 20 }, { 10, 20 }, { 1, 8 } } do
		local level, want = case[1], case[2]
		local at = (" на уровне %d"):format(level) .. tag
		local added = PartBuilder.SetLevel(built, level)
		check(#added == math.max(want - shown, 0), "появилось мест " .. #added .. at)
		shown = want
		check(#standing:GetChildren() == want, "стоит мест " .. #standing:GetChildren() .. at)
		for slot, showcase in built.showcases do
			local open = slot <= GameConfig.Museum.SlotsByLevel[level]
			check(showcase:GetAttribute("Open") == open, "место " .. slot .. " не по уровню" .. at)
			check((showcase.Parent == standing) == (slot <= want), "видно ли место " .. slot .. at)
			if slot <= want then
				local plaque = showcase:FindFirstChild("Plaque")
				local bar = plaque and plaque:FindFirstChild("Bar", true)
				check(showcase.CanCollide and showcase:FindFirstChild("Dress") ~= nil, "пустое место " .. slot .. at)
				check(
					bar ~= nil and (showcase:FindFirstChild("FreeCube") ~= nil) == open,
					"место " .. slot .. ": табличка не та" .. at
				)
			end
		end
	end
	local first = origin:PointToObjectSpace(built.roofSpots[21].CFrame.Position)
	check(first.X * s > 0, "место 21 не со стороны тумбы" .. tag)

	-- тумба: 67.5 × 7.5 × 88, x середины — plinth участка (в сторону side), z −106.3…−18.3
	local px, covered = plot.plinth, covers[plot]
	local list, byName, bricks = {}, {}, {}
	for _, part in building:GetChildren() do
		if string.find(part.Name, "^Plinth") then
			table.insert(list, part)
			byName[part.Name] = part
			check(part.CanCollide and part.Anchored, part.Name .. " не твёрдая" .. tag)
		end
		if part:IsA("Part") and (string.find(part.Name, "^Plinth") or part.Name == "Porch") then
			table.insert(bricks, { name = part.Name, size = part.Size, cframe = part.CFrame })
		end
	end
	check(#list >= 4 and #list <= 8, "деталей тумбы " .. #list .. tag)
	local lo, hi = bounds(list, origin)
	check(close(hi - lo, Vector3.new(67.5, 7.5, 88)), "размер тумбы " .. tostring(hi - lo) .. tag)
	check(
		close((lo + hi) / 2, Vector3.new(s * px, 3.75, -62.3)) and math.abs(lo.Y) < EPS,
		"место тумбы " .. tostring((lo + hi) / 2) .. tag
	)
	-- прежний каменный постамент статуи — внутри тела тумбы: до 0.45 от земли его закрывает нижний пояс
	local body, band = byName.PlinthBody, byName.PlinthBase
	local stoneX = { math.min(s * STONE.lo.X, s * STONE.hi.X), math.max(s * STONE.lo.X, s * STONE.hi.X) }
	for _, part in if covered then { body, band } else {} do
		local a, b = bounds({ part }, origin)
		check(
			a.X < stoneX[1] - 0.09 and b.X > stoneX[2] + 0.09 and a.Z < STONE.lo.Z - 0.09 and b.Z > STONE.hi.Z + 0.09,
			"каменный постамент торчит из " .. part.Name .. tag
		)
	end
	local bodyLo, bodyHi = bounds({ body }, origin)
	local _, bandHi = bounds({ band }, origin)
	check(
		bodyHi.Y > STONE.hi.Y and bodyLo.Y < bandHi.Y,
		"каменный постамент выше тела тумбы" .. tag
	)
	check(body.Color == building:FindFirstChild("Pillar").Color, "тумба не цвета колонн" .. tag)
	-- совпадающих граней нет: с землёй, крыльцом и между собой
	local under = Vector3.new(200, 1, 200)
	local ground = origin * CFrame.new(0, GROUND - under.Y / 2, -90)
	table.insert(bricks, { name = "Ground", size = under, cframe = ground })
	local twins, groups = FaceCheck.Scan(Env.FakeRoot({ { name = "Тумба", bricks = bricks } }))
	check(
		twins == 0,
		("совпадающих граней тумбы %d: %s"):format(twins, tostring((next(groups)))) .. tag
	)

	-- вывеска: лицом к площади, не выступает за тумбу; имя хозяина или название
	local board = byName.PlinthSign
	local boardLo, boardHi = bounds({ board }, origin)
	local frameLo = bounds({ byName.PlinthFrame }, origin)
	check(
		close(origin:VectorToObjectSpace(board.CFrame.LookVector), PLAZA),
		"вывеска не к площади" .. tag
	)
	check(
		boardLo.Z >= lo.Z - EPS and boardLo.Z <= frameLo.Z - 0.1,
		"вывеска торчит или утонула" .. tag
	)
	check(frameLo.Z <= bodyLo.Z - 0.1, "рамка вывески утонула в тумбе" .. tag)
	check(boardLo.Y > bandHi.Y and boardHi.Y < STONE.hi.Y, "вывеска заходит на пояса" .. tag)
	local onPlinth = board:FindFirstChild("Owner", true)
	local overGate = building:FindFirstChild("Sign"):FindFirstChild("Owner", true)
	check(
		onPlinth.Text == "MONSTER MUSEUM" and overGate.Text == "",
		"надписи свободного музея" .. tag
	)
	MuseumB.SetOwner(building, "Sofa_2012")
	check(onPlinth.Text == "Sofa_2012" and overGate.Text == "Sofa_2012", "нет имени хозяина" .. tag)
	check(not onPlinth.AutoLocalize and not overGate.AutoLocalize, "ник переводится" .. tag)
	MuseumB.SetOwner(building, "")
	check(
		onPlinth.Text == "MONSTER MUSEUM" and overGate.Text == "",
		"имя осталось после выхода" .. tag
	)
	check(onPlinth.AutoLocalize, "название не переводится" .. tag)

	-- хранилище закрыто для всех: в двери стенка цвета стен, весь торец под пандусом — без щелей
	local panel = building:FindFirstChild("VaultPanel")
	check(panel ~= nil and panel.CanCollide and panel.Anchored, "вход в хранилище открыт" .. tag)
	check(
		panel.CollisionGroup == "Default" and panel.Transparency == 0 and panel.Color == building:FindFirstChild("Wall").Color,
		"стенка хранилища не та" .. tag
	)
	local front = { bounds({ panel }, origin) }
	check(math.abs(front[1].Z - DOOR.Z0 - 0.1) < EPS, "стенка хранилища вровень с косяком" .. tag)
	local face = {}
	for _, part in building:GetChildren() do
		if part.Name == "VaultPanel" or part.Name == "VaultDoor" then
			local a, b = bounds({ part }, origin)
			table.insert(face, { a, b })
		end
	end
	for x = -L.Size.InnerX + 0.05, -R.X0 - 0.05, 0.25 do
		for y = F + 0.05, F + DOOR.Height + 1, 0.25 do
			local shut = false
			for _, box in face do
				shut = shut or x > box[1].X and x < box[2].X and y > box[1].Y and y < box[2].Y
			end
			check(shut, ("щель у входа в хранилище: x %.2f, y %.2f"):format(x, y) .. tag)
		end
	end

	-- статуи: с этой стороны крыльца — на тумбе (постамент закрыт — та же самая, открыт — вторая такая же, а своя — на
	-- постаменте), другая — на своём постаменте
	PartBuilder.BuildStatues(built.model, origin, i)
	local function statue(name: string)
		local model = building:FindFirstChild(name)
		return model, model:FindFirstChild("Part"):FindFirstChild("Part"), model:FindFirstChild("Outline")
	end
	-- какие статуи есть: { имя, вид, на тумбе ли }
	local list3 = {}
	for _, spec in L.Statues do
		local here = spec.top.X * s > 0
		if not (here and covered) then
			table.insert(list3, { "Statue" .. spec.kind, spec, false })
		end
		if here then
			table.insert(list3, { (if covered then "Statue" else "PlinthStatue") .. spec.kind, spec, true })
		end
	end
	check(#list3 == (if covered then 2 else 3), "статуй у музея " .. #list3 .. tag)
	local moved
	for _, item in list3 do
		local name, spec, onTop = item[1], item[2], item[3]
		local model, seen, outline = statue(name)
		local a, b = bounds({ seen }, origin)
		local want = if onTop then Vector3.new(s * px, 7.5, -66.3) else spec.top
		local limit = if onTop then T.Statue else spec
		local size = b - a
		check(close(Vector3.new((a.X + b.X) / 2, a.Y, (a.Z + b.Z) / 2), want), name .. " не там" .. tag)
		check(
			size.Z <= limit.length + EPS and size.X <= limit.width + EPS and size.Y <= limit.height + EPS,
			name .. " больше предела" .. tag
		)
		check(
			close(origin:VectorToObjectSpace(model:GetPivot().LookVector), PLAZA),
			name .. " не к площади" .. tag
		)
		check(seen.Transparency == 0.25 and outline.Enabled, name .. " не видна" .. tag)
		moved = if onTop then name else moved
	end
	local count = 0
	for _, child in building:GetChildren() do
		if string.find(child.Name, "Statue") then
			count += 1
		end
	end
	check(count == #list3 and moved ~= nil, "лишние статуи" .. tag)
	-- видна ли статуя тумбы; остальные видны всегда
	local function plinthShown(want: boolean, message: string)
		for _, item in list3 do
			local _, seen, outline = statue(item[1])
			local shown = seen.Transparency == 0.25 and outline.Enabled
			local hidden = seen.Transparency == 1 and not outline.Enabled
			check(if item[3] and not want then hidden else shown, item[1] .. ": " .. message .. tag)
		end
	end
	MuseumB.ShowPlinthStatue(building, false)
	MuseumB.ShowPlinthStatue(building, false)
	plinthShown(false, "под живым монстром")
	PartBuilder.BuildStatues(built.model, origin, i) -- поставлена заново — тоже спрятана
	plinthShown(false, "поставлена заново под монстром")
	MuseumB.ShowPlinthStatue(building, true)
	plinthShown(true, "монстр ушёл")

	-- лист для вида издалека (World/FarWalls) — целиком в толще задней стены этого музея
	local rear = false
	for _, part in building:GetChildren() do
		if part.Name == "Wall" then
			local a, b = bounds({ part }, origin)
			local lo, hi = L.FarWall.Lo, L.FarWall.Hi
			rear = rear
				or (lo.X >= a.X + 0.09 and lo.Z >= a.Z + 0.09 and lo.Y >= a.Y - EPS)
					and (hi.X <= b.X - 0.09 and hi.Z <= b.Z - 0.09 and hi.Y <= b.Y + EPS)
		end
	end
	check(rear, "лист не внутри задней стены" .. tag)

	-- монстр на тумбе: низ на её верху, лицом к площади
	local live = origin:ToObjectSpace(RoofSlots.Plinth(built.floorOrigin, 60, i))
	check(close(live.Position, Vector3.new(s * px, 37.5, -66.3)), "монстр не на тумбе" .. tag)
	check(close(live.LookVector, PLAZA), "монстр на тумбе не к площади" .. tag)
end
check(turns[0] and turns[90] and turns[-90], "нет прямого или повёрнутого участка")

do -- площадь — кодом игры (World/Plaza): дорожки не заходят на поля качалки, кусты — не ближе Clear
	local CanyonMeshes = Env.Require("ServerScriptService.Server.World.CanyonMeshes")
	local bushes = {}
	CanyonMeshes.Preload = function() end
	CanyonMeshes.Place = function(_, at)
		table.insert(bushes, at.Position)
	end
	local parent = roblox.Instance.new("Folder")
	Env.Require("ServerScriptService.Server.World.Plaza").Build(parent)
	local clear = X3.Map.Plaza.Bushes.Clear
	local tiles = parent:FindFirstChild("Paths"):GetChildren()
	check(#tiles > 50 and #bushes > 20, ("дорожек %d, кустов %d"):format(#tiles, #bushes))
	for i in plots do
		local f = world(i, around(MapLayout.PlotYard(i).field, FIELD))
		for _, tile in tiles do
			local at = tile.CFrame.Position
			check(
				not hit(f, around(roblox.Vector2.new(at.X, at.Z), roblox.Vector2.new(tile.Size.X, tile.Size.Z))),
				("поле качалки %d на дорожке: x %.0f, z %.0f"):format(i, at.X, at.Z)
			)
		end
		for _, at in bushes do
			local away = math.max(f[1] - at.X, at.X - f[2], f[3] - at.Z, at.Z - f[4])
			check(away >= clear - EPS, ("куст в %.1f от поля качалки %d"):format(away, i))
		end
	end
end

print("Лестница на крышу:")
Env.Require("ServerScriptService.Server.Services.PlotService").GetPlots = function()
	return museums
end
local RoofAccessService = Env.Require("ServerScriptService.Server.Services.RoofAccessService")
local MuseumSpace = Env.Require(Shared .. "MuseumSpace")
RoofAccessService.Init()
local BODY = 1.5 -- полуширина персонажа с запасом
-- Золото плит крыши (roof_pad в scripts/blender/museum_b_kit.py, × 3): полуразмеры плиты → ромб в середине и рамка изнутри
local function gold(hx: number, hz: number)
	return { rhomb = math.min(hx, hz) * 0.42 * 3, x = (hx - 2.35) * 3, z = (hz - 2.35) * 3 }
end
local PAD_GOLD, BOSS_GOLD = gold(11.1, 16.5), gold(15.9, 17.1)
local ALONG = { [21] = -15, [22] = -15, [23] = 15, [24] = 15, Boss = 21 } -- решённый сдвиг досок по z музея (D125)
local BALCONY = L.Size.Floor2
-- Габарит повёрнутой детали в осях музея: наименьший и наибольший угол. from, to — только часть длины (доли по z).
local function extents(part, origin, from: number?, to: number?)
	local z0, z1 = (from or 0) * 2 - 1, (to or 1) * 2 - 1
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for sx = -1, 1, 2 do
		for sy = -1, 1, 2 do
			for _, sz in { z0, z1 } do
				local at = origin:ToObjectSpace(part.CFrame) * (part.Size / 2 * Vector3.new(sx, sy, sz))
				lo, hi = lo:Min(at), hi:Max(at)
			end
		end
	end
	return lo, hi
end
local function apart(lo, hi, lo2, hi2): boolean
	return hi.X <= lo2.X or lo.X >= hi2.X or hi.Y <= lo2.Y or lo.Y >= hi2.Y or hi.Z <= lo2.Z or lo.Z >= hi2.Z
end
for i, built in museums do
	local origin, tag = MapLayout.PlotCFrame(i), " (участок " .. i .. ")"
	local access = built.model:FindFirstChild("RoofAccess")
	local count = { Ramp = 0, Guard = 0, RoofSign = 0, SignPost = 0, Tread = 0, Rail = 0 }
	for _, part in access:GetChildren() do
		if not count[part.Name] then
			continue
		end
		count[part.Name] += 1
		local hard = part.Name == "Ramp" or part.Name == "Guard"
		check(
			part.Anchored and part.CanCollide == hard,
			part.Name .. ": не закреплена или не та твёрдость" .. tag
		)
		check(hard == (part.Transparency == 1), part.Name .. ": не та видимость" .. tag)
		-- лестница и табличка не задевают ни корпус, ни люстры, ни соседние места балкона, ни главный пьедестал
		local lo, hi = extents(part, origin)
		check(lo.Y > BALCONY - 1.5, part.Name .. " ниже пола балкона" .. tag)
		-- пол балкона и край площадки босса — опоры лестницы; длинная деталь идёт наискосок — по кускам
		local pieces = math.ceil(part.Size.Z)
		for _, s in L.Shell do
			local rest = s.role == "Balcony" or s.role == "Platform" and s.lo.X * s.hi.X < 0
			for k = 1, if rest then 0 else pieces do
				local a, b = extents(part, origin, (k - 1) / pieces, k / pieces)
				check(apart(a, b, s.lo, s.hi), part.Name .. " в детали " .. s.role .. tag)
			end
		end
		for _, at in L.Chandeliers do
			local h = FurnitureMeshes.ChandGold.size * L.ChandelierScale
			local a, b = at - Vector3.new(h.X / 2, h.Y, h.Z / 2), at + Vector3.new(h.X / 2, 0, h.Z / 2)
			check(apart(lo, hi, a, b), part.Name .. " в люстре" .. tag)
		end
		for _, place in L.Places do
			local half = if place.zone == "Center" then L.Central.Step / 2 else L.Cell / 2
			check(
				math.abs(place.center.Y - BALCONY) > 1 and place.zone ~= "Center"
					or lo.X >= place.center.X + half
					or hi.X <= place.center.X - half
					or lo.Z >= place.center.Z + half
					or hi.Z <= place.center.Z - half,
				("%s над местом %d%s"):format(part.Name, place.slot, tag)
			)
		end
		if part.Name == "RoofSign" then
			check(lo.Y >= BALCONY + HEAD + 1, "табличка лестницы на высоте головы" .. tag)
			local texts = 0
			for _, gui in part:GetChildren() do
				texts += if gui:FindFirstChildOfClass("TextLabel").Text == "TO THE ROOF ↑" then 1 else 0
			end
			check(texts == 2, "надпись таблички лестницы не с двух сторон" .. tag)
		end
	end
	check(
		count.Ramp == 1 and count.Guard == 2 and count.Rail == 2 and count.Tread == ladder.Treads,
		"лестница не из тех деталей" .. tag
	)
	check(count.RoofSign == 1 and count.SignPost == 2, "нет таблички у лестницы" .. tag)

	-- подписи плит: на своей плите, утоплены в неё, видны сверху; доска — между золотым ромбом и рамкой, золото не режет
	local pads = { [RoofAccessService.Boss] = Vector3.new(0, 0, (L.Roof.BossFront + L.Roof.BossBack) / 2) }
	for index, place in L.Roof.Places do
		pads[RoofSlots.Slot(index)] = Vector3.new(place.X * plots[i].side, 0, place.Z)
	end
	for spot, center in pads do
		local board = access:FindFirstChild("SpotLabel" .. spot)
		local lo, hi = extents(board, origin)
		local pad = L.Roof.Top + L.Roof.Pad
		local lines = if spot == RoofAccessService.Boss then BOSS_GOLD else PAD_GOLD
		check(
			close((lo + hi) / 2 * Vector3.new(1, 0, 1), center + Vector3.new(0, 0, ALONG[spot])),
			"подпись не на плите " .. spot .. tag
		)
		check(
			lo.Z > center.Z + lines.rhomb or hi.Z < center.Z - lines.rhomb,
			"подпись режет золотой ромб " .. spot .. tag
		)
		check(
			math.max(hi.X - center.X, center.X - lo.X) < lines.x
				and math.max(hi.Z - center.Z, center.Z - lo.Z) < lines.z,
			"подпись режет рамку плиты " .. spot .. tag
		)
		check(
			lo.Y < pad - 0.1 and hi.Y > pad + 3 and not board.CanCollide,
			"подпись не стоит на плите" .. tag
		)
		check(hi.X - lo.X < L.Roof.Width, "подпись шире места" .. tag)
		local want = if spot == RoofAccessService.Boss
			then "BOSS SPOT"
			elseif spot == 21 then "RAID NIGHT SPOT"
			else "LEGENDARY SPOT"
		check(board:FindFirstChildOfClass("SurfaceGui"):FindFirstChildOfClass("TextLabel").Text == want, want .. tag)
		RoofAccessService.ShowLabel(built, spot, false)
		check(access:FindFirstChild("SpotLabel" .. spot) == nil, "подпись не спряталась" .. tag)
		RoofAccessService.ShowLabel(built, spot, true)
		check(board.Parent == access, "подпись не вернулась" .. tag)
	end
end
-- по лестнице поднимаются во весь рост; каждый её шаг и воздух над двором — «в музее», а под землёй и за дверью — нет
local toFloor = Vector3.new(0, F, 0)
for t = 0, 1, 0.02 do
	local at = ladder.Foot:Lerp(ladder.Head, t)
	for sx = -1, 1 do
		local role = solid(at.X + sx * BODY, at.Y + 0.1, at.Y + HEAD, at.Z)
		check(role == nil, ("на лестнице мешает %s, высота %.1f"):format(tostring(role), at.Y))
	end
	check(
		MuseumSpace.WithinLocal(at + Vector3.new(0, 3, 0) - toFloor),
		("лестница не «в музее»: %.1f"):format(at.Y)
	)
end
-- мимо начала лестницы по балкону проходят: до загона места — не меньше 4
local aside = ladder.Foot.X + ladder.Guard.Gap + 0.3
for _, place in L.Places do
	if place.zone == "Side2" and place.center.X > 0 then
		local room = place.center.X - L.Cell / 2 - aside
		check(
			room >= 4,
			("между лестницей и местом %d только %.1f"):format(place.slot, room)
		)
	end
end
for _, case in
	{
		{ "двор", Vector3.new(0, 3, 69), true },
		{ "балкон", Vector3.new(44.5, 55.2, 69), true },
		{ "крыло крыши", Vector3.new(-83, 108.6, 41), true },
		{ "плита босса", Vector3.new(0, 108.6, 162), true },
		{ "в прыжке с крыши во двор", Vector3.new(20, 100, 60), true },
		{ "под свесом крыши снаружи", Vector3.new(110, 60, 60), false },
		{ "перед воротами", Vector3.new(0, 3, -4), false },
		{ "хранилище", Vector3.new(-56.25, -13, 150), false },
	}
do
	check(MuseumSpace.WithinLocal(case[2]) == case[3], "«в музее» неверно: " .. case[1])
end
-- точка за дверью со сдвигом: снаружи, не в корпусе и не в тумбе ни одного участка
local eject, rule = cfg.DoorEject, cfg.Eject
for shift = -rule.Spread, rule.Spread do
	local at = Vector3.new(cfg.Door.At.X + eject.X + shift, eject.Y, cfg.Door.At.Z + eject.Z)
	local lo, hi = at + toFloor - rule.Body / 2, at + toFloor + rule.Body / 2
	check(not MuseumSpace.WithinLocal(at), "точка за дверью — в музее")
	for _, s in L.Shell do
		check(apart(lo, hi, s.lo, s.hi), "точка за дверью в детали " .. s.role)
	end
	check(lo.Z > T.Z + T.Size.Z / 2, "точка за дверью в тумбе")
end

print("Знак Судной ночи (D126 п. 10):")
do
	local S = Env.Require(Shared .. "Config.UITokens").RaidSign
	local WORD = 5.02 -- ширина самого длинного слова («ЗАЩИЩЁН», Montserrat Black) в размерах текста
	local TAN = math.tan(math.rad(35)) -- половина обзора камеры 70°
	local board = L.Sign.Center - Vector3.new(0, L.Sign.Size.Y / 2, 0) -- низ вывески с именем хозяина
	local top = S.At + toFloor
	check(not MuseumSpace.WithinLocal(S.At), "знак внутри музея")
	-- откуда смотрят: с полосы — на все музеи, от ворот соседа — на него, с дорожки — на ворота перед собой (ближе вывеску
	-- видно, только если поднять камеру)
	local views = {}
	for index = 1, 5 do
		for _, x in { -36, 0, 36 } do
			table.insert(views, { eye = Vector3.new(x, 8, -6), to = index, from = "полоса " .. x })
		end
	end
	for _, z in { -100, -150, -200 } do
		local eye = MapLayout.PlotCFrame(3):PointToWorldSpace(Vector3.new(0, 8, z))
		table.insert(views, { eye = eye, to = 3, from = "дорожка " .. -z })
	end
	for _, pair in { { 1, 2 }, { 2, 3 }, { 3, 4 }, { 4, 5 }, { 2, 1 }, { 3, 2 }, { 4, 3 }, { 5, 4 } } do
		local eye = MapLayout.PlotCFrame(pair[1]):PointToWorldSpace(Vector3.new(0, 10, -30))
		table.insert(views, { eye = eye, to = pair[2], from = "музей " .. pair[1] })
	end
	for _, height in { 390, 375 } do -- телефоны 844 × 390 и 667 × 375
		local least = math.huge
		for _, view in views do
			local origin = MapLayout.PlotCFrame(view.to)
			local at = origin:PointToWorldSpace(top)
			local look = CFrame.lookAt(view.eye, Vector3.new(at.X, view.eye.Y, at.Z))
			-- точка музея на экране: px вверх от середины и px на стад
			local function screen(point: Vector3): (number, number)
				local p = look:PointToObjectSpace(origin:PointToWorldSpace(point))
				local scale = height / 2 / TAN / -p.Z
				return p.Y * scale, scale
			end
			local y, scale = screen(top)
			local wide = S.Studs.X * scale + S.Pixels.X - 2 * S.Stroke
			local text = math.min(S.Studs.Y * scale + S.Pixels.Y, wide / WORD)
			least = math.min(least, text)
			local case = ("%s → музей %d, экран %d"):format(view.from, view.to, height)
			check((at - view.eye).Magnitude <= S.MaxDistance, case .. ": знак дальше своей дальности")
			check(y < screen(board), case .. ": знак на вывеске с именем")
		end
		check(least >= 15, ("экран %d: слово %.1f px, а нужно 15"):format(height, least))
	end
end

print(("Итог: %d проверок, ошибок %d"):format(passed + failed, failed))
if failed > 0 then
	process.exit(1)
end
