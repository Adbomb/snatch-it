--!nocheck
-- Проверка каньонов по видео владельца (docs/LEVELS_VIDEO_SPEC.md §8 п.3; все зоны с темой CanyonThemes.Zones — 1–12,
-- зоны вне карты (> GameConfig.Zones) — за её концом подряд) без Roblox Studio (Lune):
--   1) свободная полоса |x| ≤ TrackHalf × Throw.Scatter.Side (24) — в ней только клетки пола (в зоне и на карте);
--   2) доля кромки под подтёками — одним правилом §1.4 (низ плиты — 15-й процентиль низа зелёного, подтёк — ниже на
--      полблока), цель темы ± 0.06;
--   3) плотность дыр на гранях с кладкой — в диапазоне темы (± 1 дыра), каждая дыра — углубление: перед гранью и в
--      глубине кладки пусто, за ней — сердцевина цвета дыр;
--   4) детали: зона ≤ CanyonThemes.Build.PartBudget, карта WorldBuilder ≤ 12 000 (музеи, башни и боссы считаются в
--      Studio — ModelBuilder.CountParts);
--   5) совпадающих граней (World/FaceCheck, D36) с участием зон-каньонов и конца трассы нет — на карте WorldBuilder.Build;
--   6) зоны карты без темы те же, что без каньонов (сравнение деталей сборки с каньонами и без них); обрывы за концом
--      каньонов те же;
--   6а) конец трассы (D84 п.5, WorldBuilder: TrackEnd): если последняя зона карты — каньон, за ней хвост CanyonTail —
--      весь за концом трассы, Anchored, без столкновений, запросов, касаний и теней;
--   7) длинная зона (DevTools «CanyonLong», 3 копии: первая, средняя, последняя) — тоже без совпадающих граней;
--   8) хвост длинной зоны (D83 п.10, Canyon.Tail / BuildTail): вне карты (за водой и островом), деталей при мешах
--      ≤ CanyonThemes.Long.TailBudget, у всех деталей нет столкновений, запросов, касаний и теней, всё Anchored,
--      модель CanyonTail; стык «последняя копия — копии хвоста (Part-версия вместо мешей) — силуэт» без совпадающих граней.
-- Запуск из корня репозитория: lune run scripts/lune/check_canyon.luau. Ошибка — код возврата 1.
-- Зависит от env, World/Models/Canyon, World/CanyonThemes, World/WorldBuilder, World/FaceCheck, World/MapLayout,
-- World/ModelBuilder, World/ShopKit, World/TrackThemes, World/CanyonMeshes, Config/Throw, Config/GameConfig.

local process = require("@lune/process")

local Env = require("./env")

local roblox = Env.roblox
local Vector3 = roblox.Vector3

local ModelBuilder = Env.Require("ServerScriptService.Server.World.ModelBuilder")
local MapLayout = Env.Require("ServerScriptService.Server.World.MapLayout")
local ShopKit = Env.Require("ServerScriptService.Server.World.ShopKit")
local FaceCheck = Env.Require("ServerScriptService.Server.World.FaceCheck")
local CanyonThemes = Env.Require("ServerScriptService.Server.World.CanyonThemes")
local Canyon = Env.Require("ServerScriptService.Server.World.Models.Canyon")
local TrackThemes = Env.Require("ServerScriptService.Server.World.TrackThemes")
local WorldBuilder = Env.Require("ServerScriptService.Server.World.WorldBuilder")
local Throw = Env.Require("ReplicatedStorage.Shared.Config.Throw")
local GameConfig = Env.Require("ReplicatedStorage.Shared.Config.GameConfig")
local CanyonMeshes = Env.Require("ServerScriptService.Server.World.CanyonMeshes")

-- Lune не грузит меши (нет AssetService): стены и растения проверяются в Part-версии. Меши canyon_kit.py и
-- canyon_plants.py собраны из тех же наборов брусков; сами меши смотрит World/FaceCheck на предпросмотре в Studio.
-- Куски зон 5–12 (D88 п.2, scripts/blender/canyon_pieces.py) — меши тех же брусков Part-версии, что проверяются здесь.
-- Наборы мешей запомнены до сброса: по ним считаются детали карты (п. 4) и хвоста (п. 8) при мешах.
local MESH_WALLS, MESH_PLACES = CanyonMeshes.Walls, CanyonMeshes.PlantPlaces
local MESH_PIECES, PIECE_COLLIDE = CanyonMeshes.Pieces, CanyonMeshes.PieceCollide
local pieceReady = CanyonMeshes.PieceReady
CanyonMeshes.Walls = {}
CanyonMeshes.PlantPlaces = {}
CanyonMeshes.Pieces = {}

-- Кусок k зоны — меши (как в игре после загрузки): все id заданы.
local function piecesReady(index, k): boolean
	local saved = CanyonMeshes.Pieces
	CanyonMeshes.Pieces = MESH_PIECES
	local ok = pieceReady(index, k)
	CanyonMeshes.Pieces = saved
	return ok
end

local K = CanyonThemes.Build
local FREE = MapLayout.TrackHalf * Throw.Scatter.Side
local MAP_PARTS = GameConfig.World.MaxParts -- D88: 12 000 (при мешах кусков зон 5–12)
local COVER_TOL = 0.06
local STEP = 0.02 -- шаг выборки кромки
local MAP_ZONES = #GameConfig.Zones
-- все зоны с темой каньона (World/CanyonZones подключает CanyonThemes)
local ZONES = {}
for index in CanyonThemes.Zones do
	table.insert(ZONES, index)
end
table.sort(ZONES)

-- Опции зоны: на карте — WorldBuilder.CanyonOptions; за концом карты (зоны 11, 12 до трассы 40 зон, D86) — подряд за
-- последней зоной карты, соседи — профили своих тем.
local function optionsFor(index: number)
	if index <= MAP_ZONES then
		return WorldBuilder.CanyonOptions(index)
	end
	local opts = table.clone(WorldBuilder.CanyonOptions(MAP_ZONES))
	opts.start = MapLayout.ZonesEnd - (index - MAP_ZONES - 1) * MapLayout.ZoneSize
	opts.length = MapLayout.ZoneSegment
	opts.prev = if CanyonThemes.Of(index - 1) then Canyon.Profile(index - 1, opts.outer) else nil
	opts.next = if CanyonThemes.Of(index + 1) then Canyon.Profile(index + 1, opts.outer) else nil
	return opts
end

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
	local opts = optionsFor(index)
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
	local L = opts.length or MapLayout.ZoneSegment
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
				local need = theme.k * K.Threshold - 1e-3 -- допуск float32 координат (подтёк ровно в полблока считается)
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
print(("  зоны с темой (%d) вместе: %d"):format(#ZONES, zonesTotal))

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
-- Детали лавок D106 (World/Models/Shops): меши набора, невидимые бруски столкновений, таблички и источники света.
local shopParts = 0
for _ in ShopKit.Meshes do
	shopParts += 1
end
for _, place in MapLayout.Shops do
	local shop = ShopKit[place.kind]
	shopParts += #shop.collide + #shop.lights
	for _ in shop.labels do
		shopParts += 1
	end
end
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

-- Детали копии хвоста так, как их считает Canyon.Build при мешах стен и растений (ghost — без брусков столкновений).
-- У зон без общего меша стен (5–12: меши — по кускам карты, копия хвоста не совпадает с куском) — Part-версия.
-- Шары и цилиндры куска (при мешах кусков остаются деталями).
local function roundCount(res): number
	local n = 0
	local function add(list)
		for _, brick in list do
			if brick.shape and brick.shape ~= "Block" then
				n += 1
			end
		end
	end
	for _, name in { "Walls", "Layer", "Overlays", "Grass" } do
		add(res.groups[name])
	end
	for _, placement in res.plants do
		add(placement.bricks)
	end
	return n
end

local function meshCount(index, res, opts): number
	if opts and opts.meshPiece and piecesReady(index, opts.meshPiece) then
		-- копия — средний кусок карты мешами (D88 п.2): пол и меши, без столкновений
		local roles = 0
		for _ in MESH_PIECES[index][opts.meshPiece] do
			roles += 1
		end
		return #res.groups.Floor + roles + roundCount(res)
	end
	if not MESH_WALLS[index] then
		return res.count
	end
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

-- Зоны с мешами (в игре стены и растения — меши): Lune строит их брусками, поэтому их детали пересчитываются так,
-- как их считает Canyon.Build при мешах (D88: по кускам зоны, с брусками столкновений)
local meshFix = 0
local meshPieces = 0
for index = 1, MAP_ZONES do
	for k = 0, MapLayout.ZoneSegments - 1 do
		if piecesReady(index, k) then
			-- D88 п.2: пол, бруски столкновений стен, коробки растений и меши куска
			local res = Canyon.Generate(index, WorldBuilder.CanyonOptions(index, k))
			local roles = 0
			for _ in MESH_PIECES[index][k] do
				roles += 1
			end
			local boxes = #((PIECE_COLLIDE[index] or {})[k] or {})
			meshFix += #res.groups.Floor + #res.collide + boxes + roles + roundCount(res) - res.count
			meshPieces += 1
		elseif MESH_WALLS[index] then
			local res = Canyon.Generate(index, WorldBuilder.CanyonOptions(index, k))
			meshFix += meshCount(index, res) + #res.collide - res.count
		end
	end
end
-- конец трассы: копия хвоста — средний кусок последней зоны мешами (D88 п.2), Lune строит её брусками
do
	local last = MAP_ZONES
	if CanyonThemes.Of(last) then
		local base = WorldBuilder.CanyonOptions(last)
		local plan = Canyon.Tail(last, {
			start = MapLayout.ZonesEnd,
			floorY = base.floorY,
			low = base.low,
			outer = base.outer,
			length = MapLayout.ZoneSegment,
		}, { copies = CanyonThemes.Long.TailCopies, far = CanyonThemes.Long.TrackEndFar })
		for _, nearOpts in plan.near do
			local res = Canyon.Generate(last, nearOpts)
			meshFix += meshCount(last, res, nearOpts) - res.count
		end
	end
end

print("Карта WorldBuilder:")
check(
	#after + shopParts + meshFix <= MAP_PARTS,
	(
		"деталей %d при мешах зон 1–4 и %d кусков зон 5–12 (брусками %d; без каньонов было %d, разница %+d); бюджет %d; "
		.. "музеи, башни, боссы — сверх, Studio CountParts"
	):format(
		#after + shopParts + meshFix,
		meshPieces,
		#after + shopParts,
		#before + shopParts,
		#after - #before,
		MAP_PARTS
	)
)

-- зоны карты без темы — те же детали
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
	if index and not CanyonThemes.Of(index) then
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
local plain = {}
for index = 1, MAP_ZONES do
	if not CanyonThemes.Of(index) then
		table.insert(plain, index)
	end
end
check(
	#changed == 0,
	("зоны без темы (%s) без изменений %s"):format(
		if #plain > 0 then table.concat(plain, ", ") else "нет",
		table.concat(changed, ", ")
	)
)
-- натёки и плиты обрывов за концом каньонов (первая зона подряд без темы или конец трассы) те же
local CANYON_END = MapLayout.ZonesEnd
for index = 1, MAP_ZONES do
	if not CanyonThemes.Of(index) then
		CANYON_END = MapLayout.ZoneStartZ(index)
		break
	end
end
local function cliffsBeyond(parts): { string }
	local out = {}
	local ce = CANYON_END
	for _, part in parts do
		if part.Parent and part.Parent.Name == "Cliffs" then
			local lo, hi = bounds(part.Size, part.CFrame)
			if lo.Z < ce - 1e-3 then
				-- передний обрыв укорочен до конца каньонов: сравниваем его часть за ним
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
if CANYON_END > MapLayout.ZonesEnd + 1e-3 then
	check(
		sameCliffs,
		("обрывы за концом каньонов (z < %.0f) те же (%d / %d деталей)"):format(
			CANYON_END,
			#ca,
			#cb
		)
	)
else
	-- все зоны карты — каньоны: за концом трассы хвост (D84 п.5), конца коридора и переднего обрыва за ним нет
	check(
		#cb == 0,
		("за концом трассы (z < %.0f) обрывов нет: %d (без каньонов %d)"):format(
			CANYON_END,
			#cb,
			#ca
		)
	)
end

-- полоса на карте: в папках зон-каньонов в ней только пол и линия границы
local mapBad, mapExample = 0, ""
for _, part in after do
	local index = tonumber(string.match(zoneOf(part), "^Zone(%d+)") or "")
	if index and CanyonThemes.Of(index) and part.Parent.Name ~= "Floor" and part.Name ~= "Border" then
		local lo, hi = bounds(part.Size, part.CFrame)
		if lo.X < FREE - 1e-3 and hi.X > -FREE + 1e-3 then
			mapBad += 1
			if mapExample == "" then
				mapExample = part.Parent.Name .. "/" .. part.Name
			end
		end
	end
end
check(
	mapBad == 0,
	("на карте в полосе зон-каньонов деталей %d %s"):format(mapBad, mapExample)
)

-- конец трассы (D84 п.5): хвост за последней зоной карты, если она каньон
do
	local last = MAP_ZONES
	local n, bad, early, example = 0, 0, 0, ""
	for _, part in after do
		if zoneOf(part) == "TrackEnd" then
			n += 1
			if not part.Anchored or part.CanCollide or part.CanQuery or part.CanTouch or part.CastShadow then
				bad += 1
				if example == "" then
					example = part:GetFullName()
				end
			end
			local _, hi = bounds(part.Size, part.CFrame)
			if hi.Z > MapLayout.ZonesEnd + 1e-3 then
				early += 1
			end
		end
	end
	if CanyonThemes.Of(last) then
		check(
			n > 0 and bad == 0 and early == 0,
			("конец трассы за зоной %d: деталей хвоста %d, со столкновением, запросом, касанием или тенью %d, ближе конца трассы %d %s"):format(
				last,
				n,
				bad,
				early,
				example
			)
		)
	else
		check(
			n == 0,
			("конец трассы: зона %d без каньона — хвоста нет (деталей %d)"):format(
				last,
				n
			)
		)
	end
end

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

-- пара с деталью зоны-каньона или конца трассы
local function isCanyonKey(key: string): boolean
	if string.find(key, "TrackEnd", 1, true) then
		return true
	end
	for index in string.gmatch(key, "Zone(%d+)_") do
		if CanyonThemes.Of(tonumber(index) :: number) then
			return true
		end
	end
	return false
end

local function canyonPairs(found): (number, number, { string })
	local mine, other, lines = 0, 0, {}
	for key, group in found do
		if isCanyonKey(key) then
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
check(mine == 0, ("пар с деталями зон-каньонов и конца трассы: %d"):format(mine))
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
	("пар под углом и у дисков с деталями зон-каньонов: %d"):format(anyMine)
)

print("Длинная зона (3 копии, без совпадающих граней):")
for _, index in ZONES do
	local opts = optionsFor(index)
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

-- Вода карты (WorldBuilder.BuildWater): центр на оси, ширина 3000 — до |x| = 1500.
local WATER_HALF = MapLayout.Water.Size.X / 2
local LT = CanyonThemes.Long

print("Хвост длинной зоны (D83 п.10):")
for _, index in ZONES do
	local opts = optionsFor(index)
	local copies = LT.Copies
	local tailOpts, tail = Canyon.TailOptions(copies, opts.floorY, opts.low, opts.outer, LT.Origin)
	local plan = Canyon.Tail(index, tailOpts, tail)

	-- детали: копии у конца (как при мешах) + силуэт
	local nearRes, count = {}, #plan.bricks
	for _, nearOpts in plan.near do
		local res = Canyon.Generate(index, nearOpts)
		table.insert(nearRes, res)
		count += meshCount(index, res, nearOpts)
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
		then ("Каньоны зон %s: всё в порядке"):format(table.concat(ZONES, ", "))
		else ("Каньоны зон %s: ошибок %d"):format(table.concat(ZONES, ", "), failed)
)
process.exit(if failed == 0 then 0 else 1)
