--!nocheck
-- Проверка каньонов зон 1–4 по видео владельца (docs/LEVELS_VIDEO_SPEC.md §8 п.3) без Roblox Studio (Lune):
--   1) свободная полоса |x| ≤ TrackHalf × Throw.Scatter.Side (24) — в ней только клетки пола (в зоне и на карте);
--   2) доля кромки под подтёками — одним правилом §1.4 (низ плиты — 15-й процентиль низа зелёного, подтёк — ниже на
--      полблока), цель темы ± 0.06;
--   3) плотность дыр на гранях с кладкой — в диапазоне темы (± 1 дыра), каждая дыра — углубление: перед гранью и в
--      глубине кладки пусто, за ней — сердцевина цвета дыр;
--   4) детали: зона ≤ CanyonThemes.Build.PartBudget, карта WorldBuilder ≤ 12 000 (музеи, башни и боссы считаются в
--      Studio — ModelBuilder.CountParts);
--   5) совпадающих граней (World/FaceCheck, D36) с участием зон 1–4 нет — на карте, собранной WorldBuilder.Build;
--   6) зоны 5–10 карты те же, что без каньонов (сравнение деталей сборки с каньонами и без них);
--   7) длинная зона (DevTools «CanyonLong», 3 копии: первая, средняя, последняя) — тоже без совпадающих граней;
--   8) хвост длинной зоны (D83 п.10, Canyon.Tail / BuildTail): вне карты (за водой и островом), деталей при мешах
--      ≤ CanyonThemes.Long.TailBudget, у всех деталей нет столкновений, запросов, касаний и теней, всё Anchored,
--      модель CanyonTail; стык «последняя копия — копии хвоста (Part-версия вместо мешей) — силуэт» без совпадающих граней.
-- Запуск из корня репозитория: lune run scripts/lune/check_canyon.luau. Ошибка — код возврата 1.
-- Зависит от env, World/Models/Canyon, World/CanyonThemes, World/WorldBuilder, World/FaceCheck, World/MapLayout,
-- World/ModelBuilder, World/Models/Shops, World/TrackThemes, World/CanyonMeshes, Config/Throw.

local process = require("@lune/process")

local Env = require("./env")

local roblox = Env.roblox
local Vector3 = roblox.Vector3

local ModelBuilder = Env.Require("ServerScriptService.Server.World.ModelBuilder")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
local Shops = Env.Require("ServerScriptService.Server.World.Models.Shops")
local FaceCheck = Env.Require("ServerScriptService.Server.World.FaceCheck")
local CanyonThemes = Env.Require("ServerScriptService.Server.World.CanyonThemes")
local Canyon = Env.Require("ServerScriptService.Server.World.Models.Canyon")
local TrackThemes = Env.Require("ServerScriptService.Server.World.TrackThemes")
local WorldBuilder = Env.Require("ServerScriptService.Server.World.WorldBuilder")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local CanyonMeshes = Env.Require("ServerScriptService.Server.World.CanyonMeshes")

-- Lune не грузит меши (нет AssetService): стены и растения проверяются в Part-версии. Меши canyon_kit.py и
-- canyon_plants.py собраны из тех же наборов брусков; сами меши смотрит World/FaceCheck на предпросмотре в Studio.
-- Наборы мешей запомнены до сброса: по ним считаются детали хвоста при мешах (п. 8).
local MESH_WALLS, MESH_PLACES = CanyonMeshes.Walls, CanyonMeshes.PlantPlaces
CanyonMeshes.Walls = {}
CanyonMeshes.PlantPlaces = {}

local K = CanyonThemes.Build
local FREE = MapLayout.TrackHalf * Throw.Scatter.Side
local MAP_PARTS = 12000
local COVER_TOL = 0.06
local STEP = 0.02 -- шаг выборки кромки
local ZONES = { 1, 2, 3, 4 }

local failed = 0
local function check(ok: boolean, message: string)
	print((if ok then "  ок   " else "  ОШИБКА ") .. message)
	if not ok then
		failed += 1
	end
end

-- Границы кирпича (или детали) по осям мира.
local function bounds(size, cframe)
	local r = cframe:VectorToWorldSpace(size / 2)
	r = Vector3.new(math.abs(r.X), math.abs(r.Y), math.abs(r.Z))
	return cframe.Position - r, cframe.Position + r
end

local function inside(pt, brick): boolean
	local lo, hi = bounds(brick.size, brick.cframe)
	return pt.X > lo.X + 1e-3
		and pt.X < hi.X - 1e-3
		and pt.Y > lo.Y + 1e-3
		and pt.Y < hi.Y - 1e-3
		and pt.Z > lo.Z + 1e-3
		and pt.Z < hi.Z - 1e-3
end

-- ── Зоны отдельно ───────────────────────────────────────────────────────────────────────────────────────────────────

local results = {}
for _, index in ZONES do
	local opts = WorldBuilder.CanyonOptions(index)
	results[index] = { res = Canyon.Generate(index, opts), opts = opts }
end

print("Свободная полоса |x| ≤ " .. FREE .. ":")
for _, index in ZONES do
	local res, opts = results[index].res, results[index].opts
	local bad, example = 0, ""
	local function test(brick, label: string)
		local lo, hi = bounds(brick.size, brick.cframe)
		if lo.X < FREE - 1e-3 and hi.X > -FREE + 1e-3 then
			bad += 1
			if example == "" then
				example = ("%s %s у %s"):format(label, brick.name or "?", tostring(brick.cframe.Position))
			end
		end
	end
	for group, list in res.groups do
		if group ~= "Floor" then
			for _, brick in list do
				test(brick, group)
			end
		end
	end
	for _, brick in res.collide do
		test(brick, "Collide")
	end
	for _, placement in res.plants do
		for _, brick in placement.bricks do
			test(brick, placement.model)
		end
	end
	local floorUp = 0
	for _, brick in res.groups.Floor do
		local _, hi = bounds(brick.size, brick.cframe)
		if hi.Y > opts.floorY + 1e-3 then
			floorUp += 1
		end
	end
	check(
		bad == 0 and floorUp == 0,
		("зона %d: в полосе деталей %d, клеток выше пола %d %s"):format(
			index,
			bad,
			floorUp,
			example
		)
	)
end

print("Подтёки (правило §1.4: 15-й процентиль, полблока):")
for _, index in ZONES do
	local res, opts = results[index].res, results[index].opts
	local theme = res.theme
	local L = opts.length or MapLayout.ZoneSize
	local ox, fy, start = opts.originX or 0, opts.floorY, opts.start
	for _, s in { -1, 1 } do
		for i, t in theme.tiers do
			local style = t.drips and theme.layer.drips[t.drips]
			if style and t.layer > 0 then
				local yTop = fy + t.top - t.layer
				local drips = {}
				for _, brick in res.groups.Layer do
					local p = brick.cframe.Position
					local _, hi = bounds(brick.size, brick.cframe)
					local front = s * (p.X - ox) - brick.size.X / 2 -- ближний к оси край подтёка
					if
						brick.name == "Drip"
						and math.abs(front - (t.face - K.Overhang)) < 0.01
						and math.abs(hi.Y - yTop) < 0.01
					then
						table.insert(drips, brick)
					end
				end
				local bottoms = {}
				local n = math.floor(L / STEP)
				for k = 0, n - 1 do
					local z = start - (k + 0.5) * STEP
					local bottom = yTop
					for _, brick in drips do
						local lo, hi = bounds(brick.size, brick.cframe)
						if z > lo.Z and z < hi.Z then
							bottom = math.min(bottom, lo.Y)
						end
					end
					table.insert(bottoms, bottom)
				end
				local sorted = table.clone(bottoms)
				table.sort(sorted, function(a, b)
					return a > b
				end)
				local slab = sorted[math.max(1, math.ceil(K.Percentile * #sorted))]
				local need = theme.k * K.Threshold - 1e-6
				local under = 0
				for _, bottom in bottoms do
					if slab - bottom >= need then
						under += 1
					end
				end
				local cover = under / #bottoms
				check(
					math.abs(cover - style.cover) <= COVER_TOL,
					("зона %d, %s, ярус %d (%s): доля %.2f, цель %.2f, подтёков %d"):format(
						index,
						if s < 0 then "лево" else "право",
						i,
						t.drips,
						cover,
						style.cover,
						#drips
					)
				)
			end
		end
	end
end

print("Дыры (плотность и углубление):")
for _, index in ZONES do
	local res, opts = results[index].res, results[index].opts
	local theme = res.theme
	local ox, fy, start = opts.originX or 0, opts.floorY, opts.start
	local d = theme.wall.depth
	local solids = {}
	for _, group in { "Walls", "Overlays", "Layer" } do
		for _, brick in res.groups[group] do
			if brick.name ~= "Core" then
				table.insert(solids, brick)
			end
		end
	end
	local cores = {}
	for _, brick in res.groups.Walls do
		if brick.name == "Core" then
			table.insert(cores, brick)
		end
	end
	local holeColor = roblox.Color3.fromHex(theme.holes.color)
	for _, face in res.faces do
		local holes = {}
		for _, hole in res.holes do
			if hole.side == face.side and hole.tier == face.tier then
				table.insert(holes, hole)
			end
		end
		local per100 = #holes / face.area * 100
		local tol = 100 / face.area
		local blocked, noCore = 0, 0
		for _, hole in holes do
			local l, y = (hole.l0 + hole.l1) / 2, (hole.y0 + hole.y1) / 2
			local function at(u: number)
				return Vector3.new(ox + hole.side * u, fy + y, start - l)
			end
			for _, u in { hole.face - 0.05, hole.face + d / 2 } do
				for _, brick in solids do
					if inside(at(u), brick) then
						blocked += 1
						break
					end
				end
			end
			local found = false
			for _, brick in cores do
				if inside(at(hole.face + d + 0.05), brick) and brick.color == holeColor then
					found = true
				end
			end
			if not found then
				noCore += 1
			end
		end
		check(
			per100 >= face.per100[1] - tol and per100 <= face.per100[2] + tol and blocked == 0 and noCore == 0,
			("зона %d, %s, ярус %d: дыр %d, %.2f на 100 (цель %.1f–%.1f), закрытых %d, без сердцевины %d"):format(
				index,
				if face.side < 0 then "лево" else "право",
				face.tier,
				#holes,
				per100,
				face.per100[1],
				face.per100[2],
				blocked,
				noCore
			)
		)
	end
end

print("Детали зон (Part-версия):")
local zonesTotal = 0
for _, index in ZONES do
	local res = results[index].res
	zonesTotal += res.count
	check(res.count <= K.PartBudget, ("зона %d: %d из %d"):format(index, res.count, K.PartBudget))
end
print(("  зоны 1–4 вместе: %d"):format(zonesTotal))

-- ── Карта WorldBuilder ──────────────────────────────────────────────────────────────────────────────────────────────

-- В Lune у моделей нет PivotTo и ScaleTo: Place переносит детали сам, магазины считаются по кирпичам.
ModelBuilder.Place = function(model, at, parent)
	local pivot = model.WorldPivot
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CFrame = at * pivot:Inverse() * part.CFrame
		end
	end
	model.WorldPivot = at
	model.Parent = parent
	return model
end
local shopParts = #Shops.Sell() + #Shops.Aura()
MapLayout.Shops = {}

local function zoneOf(part): string
	local node = part.Parent
	while node and node.Parent do
		if node.Parent.Name == "Zones" then
			return node.Name
		end
		node = node.Parent
	end
	return ""
end

local function buildMap()
	local root = roblox.Instance.new("Folder")
	WorldBuilder.Build(root)
	local parts = {}
	for _, part in root:GetDescendants() do
		if part:IsA("BasePart") then
			table.insert(parts, part)
		end
	end
	return parts
end

local canyonFn = TrackThemes.Canyon
TrackThemes.Canyon = function()
	return nil
end
local before = buildMap()
TrackThemes.Canyon = canyonFn
local after = buildMap()

print("Карта WorldBuilder:")
check(
	#after + shopParts <= MAP_PARTS,
	("деталей %d (без каньонов было %d, разница %+d); музеи, башни, боссы — сверх, Studio CountParts"):format(
		#after + shopParts,
		#before + shopParts,
		#after - #before
	)
)

-- зоны 5–10 — те же детали
local function signature(parts, zone: string): { string }
	local out = {}
	for _, part in parts do
		if zoneOf(part) == zone then
			local p, sz = part.CFrame.Position, part.Size
			table.insert(
				out,
				("%s %.2f %.2f %.2f %.2f %.2f %.2f %s"):format(
					part.Name,
					p.X,
					p.Y,
					p.Z,
					sz.X,
					sz.Y,
					sz.Z,
					part.Color:ToHex()
				)
			)
		end
	end
	table.sort(out)
	return out
end
local zoneNames = {}
for _, part in before do
	local zone = zoneOf(part)
	if zone ~= "" then
		zoneNames[zone] = true
	end
end
local changed = {}
for zone in zoneNames do
	local index = tonumber(string.match(zone, "^Zone(%d+)"))
	if index and index > 4 then
		local a, b = signature(before, zone), signature(after, zone)
		local same = #a == #b
		if same then
			for k = 1, #a do
				if a[k] ~= b[k] then
					same = false
					break
				end
			end
		end
		if not same then
			table.insert(changed, zone)
		end
	end
end
check(#changed == 0, "зоны 5+ без изменений " .. table.concat(changed, ", "))
-- натёки и плиты обрывов вдоль зон 5+ те же
local function cliffsBeyond(parts): { string }
	local out = {}
	local ce = MapLayout.ZoneStartZ(5)
	for _, part in parts do
		if part.Parent and part.Parent.Name == "Cliffs" then
			local lo, hi = bounds(part.Size, part.CFrame)
			if lo.Z < ce - 1e-3 then
				-- передний обрыв укорочен до конца каньонов: сравниваем его часть в зонах 5+
				table.insert(
					out,
					("%.2f %.2f %.2f %.2f %.2f %.2f"):format(lo.X, lo.Y, lo.Z, hi.X, hi.Y, math.min(hi.Z, ce))
				)
			end
		end
	end
	table.sort(out)
	return out
end
local ca, cb = cliffsBeyond(before), cliffsBeyond(after)
local sameCliffs = #ca == #cb
if sameCliffs then
	for k = 1, #ca do
		if ca[k] ~= cb[k] then
			sameCliffs = false
			break
		end
	end
end
check(sameCliffs, ("обрывы вдоль зон 5+ те же (%d / %d деталей)"):format(#ca, #cb))

-- полоса на карте: в папках зон 1–4 в ней только пол и линия границы
local mapBad, mapExample = 0, ""
for _, part in after do
	local index = tonumber(string.match(zoneOf(part), "^Zone(%d+)") or "")
	if index and index <= 4 and part.Parent.Name ~= "Floor" and part.Name ~= "Border" then
		local lo, hi = bounds(part.Size, part.CFrame)
		if lo.X < FREE - 1e-3 and hi.X > -FREE + 1e-3 then
			mapBad += 1
			if mapExample == "" then
				mapExample = part.Parent.Name .. "/" .. part.Name
			end
		end
	end
end
check(mapBad == 0, ("на карте в полосе зон 1–4 деталей %d %s"):format(mapBad, mapExample))

-- ── Совпадающие грани ───────────────────────────────────────────────────────────────────────────────────────────────

local function fakeRoot(parts)
	local list, models = {}, {}
	for _, part in parts do
		local zone = zoneOf(part)
		local tag = (if zone ~= "" then zone .. ":" else "") .. (if part.Parent then part.Parent.Name else "?")
		models[tag] = models[tag] or { Name = tag }
		local isPart = part:IsA("Part")
		table.insert(list, {
			Name = part.Name,
			Parent = models[tag],
			Shape = if isPart then part.Shape else nil,
			Transparency = part.Transparency,
			CFrame = part.CFrame,
			Size = part.Size,
			Position = part.CFrame.Position,
			IsA = function(_, cls)
				return part:IsA(cls)
			end,
		})
	end
	return {
		GetDescendants = function()
			return list
		end,
	}
end

local function canyonPairs(found): (number, number, { string })
	local mine, other, lines = 0, 0, {}
	for key, group in found do
		if string.find(key, "Zone[1-4]_") then
			mine += group.n
			table.insert(lines, ("    %s: %d (%s)"):format(key, group.n, group.example))
		else
			other += group.n
		end
	end
	return mine, other, lines
end

print("Совпадающие грани (FaceCheck):")
local _, foundBefore = FaceCheck.Scan(fakeRoot(before))
local _, otherBefore = canyonPairs(foundBefore)
local _, foundAfter = FaceCheck.Scan(fakeRoot(after))
local mine, other, lines = canyonPairs(foundAfter)
for _, line in lines do
	print(line)
end
check(mine == 0, ("пар с деталями зон 1–4: %d"):format(mine))
check(
	other <= otherBefore,
	("прочих пар на карте: %d (без каньонов %d)"):format(other, otherBefore)
)
local _, anyFound = FaceCheck.ScanAny(fakeRoot(after))
local anyMine, _, anyLines = canyonPairs(anyFound)
for _, line in anyLines do
	print("  ∠" .. line)
end
check(
	anyMine == 0,
	("пар под углом и у дисков с деталями зон 1–4: %d"):format(anyMine)
)

print("Длинная зона (3 копии, без совпадающих граней):")
for _, index in ZONES do
	local opts = WorldBuilder.CanyonOptions(index)
	local groups = {}
	for c = 0, 2 do
		local res = Canyon.Generate(
			index,
			Canyon.LongOptions(index, c, 3, opts.floorY, opts.low, opts.outer, CanyonThemes.Long.Origin)
		)
		for name, list in res.groups do
			table.insert(groups, { name = ("Copy%d_%s"):format(c + 1, name), bricks = list })
		end
		for k, placement in res.plants do
			table.insert(
				groups,
				{ name = ("Copy%d_%s%d"):format(c + 1, placement.model, k), bricks = placement.bricks }
			)
		end
	end
	local n, found = FaceCheck.Scan(Env.FakeRoot(groups))
	local nAny = FaceCheck.ScanAny(Env.FakeRoot(groups))
	for key, group in found do
		print(("    %s: %d (%s)"):format(key, group.n, group.example))
	end
	check(
		n == 0 and nAny == 0,
		("зона %d: пар %d, под углом и у дисков %d"):format(index, n, nAny)
	)
end

-- ── Хвост длинной зоны (D83 п.10) ───────────────────────────────────────────────────────────────────────────────

-- Вода карты (WorldBuilder.BuildWater): квадрат WATER_SIZE = 3000 с центром на оси — до |x| = 1500.
local WATER_HALF = 1500
local LT = CanyonThemes.Long

-- Детали копии хвоста так, как их считает Canyon.Build при мешах стен и растений (ghost — без брусков столкновений).
local function meshCount(index, res): number
	local n = #res.groups.Floor + #res.groups.Grass
	local roles = 0
	for _ in MESH_WALLS[index] or {} do
		roles += 1
	end
	n += 2 * roles
	local keep = CanyonMeshes.PlantBricks[index] or {}
	for _, placement in res.plants do
		if keep[placement.model] then
			n += #placement.bricks
		end
	end
	for _, place in MESH_PLACES[index] or {} do
		for _ in CanyonMeshes.Plants[place.model] or {} do
			n += 1
		end
	end
	return n
end

print("Хвост длинной зоны (D83 п.10):")
for _, index in ZONES do
	local opts = WorldBuilder.CanyonOptions(index)
	local copies = LT.Copies
	local tailOpts, tail = Canyon.TailOptions(copies, opts.floorY, opts.low, opts.outer, LT.Origin)
	local plan = Canyon.Tail(index, tailOpts, tail)

	-- детали: копии у конца (как при мешах) + силуэт
	local nearRes, count = {}, #plan.bricks
	for _, nearOpts in plan.near do
		local res = Canyon.Generate(index, nearOpts)
		table.insert(nearRes, res)
		count += meshCount(index, res)
	end
	check(
		count <= LT.TailBudget,
		("зона %d: деталей хвоста при мешах %d из %d (силуэт %d, копий %d)"):format(
			index,
			count,
			LT.TailBudget,
			#plan.bricks,
			#plan.near
		)
	)

	-- вне карты: все бруски силуэта и копий хвоста за водой и островом по X (z — для справки: растения копии
	-- заходят в последнюю копию длинной зоны, как копии друг в друга)
	local minX, maxZ, farZ = math.huge, -math.huge, math.huge
	local function scan(list)
		for _, brick in list do
			local lo, hi = bounds(brick.size, brick.cframe)
			minX = math.min(minX, lo.X)
			maxZ = math.max(maxZ, hi.Z)
			farZ = math.min(farZ, lo.Z)
		end
	end
	scan(plan.bricks)
	for _, res in nearRes do
		for _, list in res.groups do
			scan(list)
		end
		scan(res.collide)
		for _, placement in res.plants do
			scan(placement.bricks)
		end
	end
	check(
		minX > math.max(WATER_HALF, MapLayout.Island.maxX) + 1e-3,
		("зона %d: хвост вне карты (x от %.1f, вода до %d; z от %.1f до %.1f, конец копий %.1f)"):format(
			index,
			minX,
			WATER_HALF,
			maxZ,
			farZ,
			tailOpts.start
		)
	)

	-- силуэт: ни одного бруска со столкновением или тенью
	local solid = 0
	for _, brick in plan.bricks do
		if brick.collide ~= false or brick.shadow ~= false then
			solid += 1
		end
	end
	check(
		solid == 0,
		("зона %d: брусков силуэта со столкновением или тенью %d"):format(
			index,
			solid
		)
	)

	-- в мире (Part-версия копий: меши в Lune не грузятся): всё Anchored, без столкновений, запросов, касаний, теней
	local holder = roblox.Instance.new("Folder")
	Canyon.BuildTail(index, holder, tailOpts, tail)
	local root = holder:FindFirstChild("CanyonTail")
	local parts, bad, example = 0, 0, ""
	if root then
		for _, d in root:GetDescendants() do
			if d:IsA("BasePart") then
				parts += 1
				if not d.Anchored or d.CanCollide or d.CanQuery or d.CanTouch or d.CastShadow then
					bad += 1
					if example == "" then
						example = d:GetFullName()
					end
				end
			end
		end
	end
	check(
		root ~= nil and root:IsA("Model") and parts > 0 and bad == 0,
		("зона %d: модель CanyonTail %s, деталей %d, со столкновением, запросом, касанием или тенью %d %s"):format(
			index,
			if root then "есть" else "НЕТ",
			parts,
			bad,
			example
		)
	)
	holder:Destroy()

	-- стык без совпадающих граней: последняя копия длинной зоны + копии хвоста + силуэт
	local groups = {}
	local last = Canyon.Generate(
		index,
		Canyon.LongOptions(index, copies - 1, copies, opts.floorY, opts.low, opts.outer, LT.Origin)
	)
	local function add(prefix, res)
		for name, list in res.groups do
			table.insert(groups, { name = prefix .. "_" .. name, bricks = list })
		end
		for k, placement in res.plants do
			table.insert(groups, { name = ("%s_%s%d"):format(prefix, placement.model, k), bricks = placement.bricks })
		end
	end
	add("Last", last)
	for c, res in nearRes do
		add("Near" .. c, res)
	end
	table.insert(groups, { name = "Far", bricks = plan.bricks })
	local n, found = FaceCheck.Scan(Env.FakeRoot(groups))
	local nAny, foundAny = FaceCheck.ScanAny(Env.FakeRoot(groups))
	for key, group in found do
		print(("    %s: %d (%s)"):format(key, group.n, group.example))
	end
	for key, group in foundAny do
		print(("    ∠%s: %d (%s)"):format(key, group.n, group.example))
	end
	check(
		n == 0 and nAny == 0,
		("зона %d: стык хвоста — пар %d, под углом и у дисков %d"):format(
			index,
			n,
			nAny
		)
	)
end

print(
	if failed == 0
		then "Каньоны зон 1–4: всё в порядке"
		else ("Каньоны зон 1–4: ошибок %d"):format(failed)
)
process.exit(if failed == 0 then 0 else 1)
