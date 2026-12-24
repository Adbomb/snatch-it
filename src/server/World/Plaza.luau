-- Площадь музея ×3 (D117, docs/MUSEUM_X3_PLAN.md §3): земля вокруг повёрнутых хранилищ, обрывы по краям, край каньона
-- (площадь шире каньона), дорожки от точки появления к воротам, низкие кусты вдоль них и деревья по краям. Числа — в
-- наборе музея (MapLayout.Plaza); у старого музея их нет, его площадь строит WorldBuilder (buildGround, buildCliffs).
-- Край каньона: столбы из камня с травой — у каньона почти вровень с его стеной, к боковым обрывам ниже; перед самой
-- стеной каньона — те же столбы выступами, чтобы она не была плоской и тёмной.
-- Место за полосой, куда ставит кнопка «To Cannon» (x −32…32, z 17…24), пустое. Совпадающих граней нет (D36).
-- Зависит от MapLayout, Blocks, ModelBuilder, Palette, CanyonMeshes (кусты), World/Models/Tree.

local ServerScriptService = game:GetService("ServerScriptService")

local World = ServerScriptService.Server.World
local Blocks = require(World.Blocks)
local CanyonMeshes = require(World.CanyonMeshes)
local MapLayout = require(World.MapLayout)
local ModelBuilder = require(World.ModelBuilder)
local Palette = require(World.Palette)
local Tree = require(World.Models.Tree)

local box = Blocks.Box
local H = MapLayout.Heights
local GROUND = 2 -- толщина плиты травы (как у WorldBuilder)
local OVER = 2 -- земля шире обрывов: боковые грани не совпадают
local DEEP = "LegoSquaresDeep"

type Bricks = { ModelBuilder.Brick }
type Rect = { number } -- { x0, x1, z0, z1 }

local Plaza = {}

-- Плита без проёмов: полосы по z между краями проёмов, в каждой — куски между проёмами.
local function around(bricks: Bricks, area: Rect, y0: number, y1: number, holes: { Rect })
	local cuts = { area[3], area[4] }
	for _, hole in holes do
		table.insert(cuts, hole[3])
		table.insert(cuts, hole[4])
	end
	table.sort(cuts)
	table.sort(holes, function(p, q)
		return p[1] < q[1]
	end)
	for i = 1, #cuts - 1 do
		local a, b = cuts[i], cuts[i + 1]
		if b - a > 1e-3 then
			local from = area[1]
			for _, hole in holes do
				if hole[3] < b - 1e-3 and hole[4] > a + 1e-3 then
					table.insert(bricks, box(from, hole[1], y0, y1, a, b, Palette.Field))
					from = hole[2]
				end
			end
			table.insert(bricks, box(from, area[2], y0, y1, a, b, Palette.Field))
		end
	end
end

local function buildGround(parent: Instance)
	local island, plaza = MapLayout.Island, MapLayout.Plaza
	local y0, y1 = H.Ground - GROUND, H.Ground
	local TH, CX, ZE = MapLayout.TrackHalf, MapLayout.CorridorHalf, MapLayout.ZonesEnd
	local far, edge = MapLayout.CanyonOuter + OVER, -plaza.Edge.Back - OVER
	local x1 = island.maxX + OVER
	local bricks: Bricks = {
		box(-CX - 0.5, CX + 0.5, y0, y1, island.minZ - OVER, ZE - 0.5, Palette.Field), -- за концом каньона
		-- земля каньона: уже трассы на 0.1 — боковые грани не совпадают с клетками пола у стен (D36, D88)
		box(-TH + 0.1, TH - 0.1, H.Track - GROUND, H.Track, ZE, 0, Palette.Field),
	}
	for _, s in { -1, 1 } do
		local function strip(a: number, b: number, z0: number)
			table.insert(bricks, box(math.min(s * a, s * b), math.max(s * a, s * b), y0, y1, z0, 0, Palette.Field))
		end
		strip(CX + 0.5, far, island.minZ - OVER) -- под плато каньона
		strip(far, x1, edge) -- под краем каньона
	end
	local holes: { Rect } = {}
	for index in MapLayout.PlotXs do
		table.insert(holes, { MapLayout.VaultHole(index) })
	end
	around(bricks, { -x1, x1, 0, island.maxZ + OVER }, y0, y1, holes)
	ModelBuilder.Build("Ground", bricks).Parent = parent
end

-- Обрывы площади (как у старого музея): нижняя терраса, за ней верхний обрыв — сзади и по бокам, натёки травы.
local function buildCliffs(parent: Instance)
	local c, plaza = MapLayout.Cliff, MapLayout.Plaza
	local SX, SZ = MapLayout.SafeZone.halfX, MapLayout.SafeZone.back
	local D, HI, LO, L = c.terrace, c.height, c.low, c.lip
	local UX, UZ = SX + D, SZ + D -- грани верхнего обрыва
	local dirt, grass = Palette.CliffDirt, Palette.CliffGrass
	local deep = { variant = DEEP, name = "CanyonWall" }
	local bricks: Bricks = {}
	local function block(x0: number, x1: number, z0: number, z1: number, top: number, grassH: number)
		table.insert(bricks, box(x0, x1, 0, top, z0, z1, dirt, deep))
		table.insert(bricks, box(x0, x1, top, top + grassH, z0, z1, grass))
	end
	local function lip(x0: number, x1: number, z0: number, z1: number, top: number, grassH: number)
		table.insert(bricks, box(x0, x1, top, top + grassH, z0, z1, grass))
	end
	block(-SX, SX, SZ, UZ, LO, c.lowGrass)
	block(-UX, UX, UZ, UZ + c.outer, HI, c.grass)
	lip(-SX, SX, SZ - L, SZ, LO, c.lowGrass)
	lip(-UX, UX, UZ - L, UZ, HI, c.grass)
	local random = Random.new(plaza.Seed)
	Blocks.Drips(bricks, random, "x", -SX, SX, SZ, -1, LO, 4)
	Blocks.Drips(bricks, random, "x", -UX, UX, UZ, -1, HI, 6)
	for _, s in { -1, 1 } do
		local function X(a: number, b: number): (number, number)
			return math.min(s * a, s * b), math.max(s * a, s * b)
		end
		local x0, x1 = X(SX, UX)
		block(x0, x1, 0, UZ, LO, c.lowGrass)
		x0, x1 = X(UX, UX + c.outer)
		block(x0, x1, -plaza.Edge.Back, UZ + c.outer, HI, c.grass) -- до края каньона
		x0, x1 = X(SX - L, SX)
		lip(x0, x1, 0, SZ - L, LO, c.lowGrass)
		x0, x1 = X(UX - L, UX)
		lip(x0, x1, L, UZ - L, HI, c.grass)
		Blocks.Drips(bricks, random, "z", plaza.Edge.Room, SZ, s * SX, -s, LO, 4)
		Blocks.Drips(bricks, random, "z", plaza.Edge.Room, UZ, s * UX, -s, HI, 6)
	end
	-- стена обрыва под полосой броска (D75), до самой полосы — как в WorldBuilder.buildCliffs
	local TH, LOW = MapLayout.TrackHalf, H.Track - GROUND
	table.insert(bricks, box(-TH, TH, LOW, H.Ground - GROUND, 0, 8, dirt, deep))
	table.insert(bricks, box(-TH, TH, LOW, H.Ground - 0.88, -0.5, 0, dirt, deep))
	ModelBuilder.Build("Cliffs", bricks).Parent = parent
end

-- Высота столба края в x: перед стеной каньона (relief — наименьшая и наибольшая) — случайный выступ, дальше — спуск к
-- боковому обрыву.
local function edgeHeight(random: Random, x: number, relief: { number }?): number
	local E = MapLayout.Plaza.Edge
	if relief then
		return random:NextInteger(relief[1] / E.Block, relief[2] / E.Block) * E.Block
	end
	local from = E.Walls[#E.Walls].To
	local t = ((x - from) / (E.To - from)) ^ E.Curve
	local h = E.High + (E.Low - E.High) * t + random:NextInteger(-2, 2) * E.Block
	return math.clamp(math.round(h / E.Block) * E.Block, E.Low, E.High)
end

-- Край каньона: столбы шириной E.Width от E.From до E.To (|x|), лицом к площади. Столб — слои двух тонов с разным
-- выступом, шапка травы с натёками, на высоких — травяные уступы. Дальше E.Room по z ничего не выходит.
local function buildEdge(parent: Instance)
	local E = MapLayout.Plaza.Edge
	local bricks: Bricks = {}
	local rock = { variant = DEEP, name = "EdgeRock" }
	for _, s in { -1, 1 } do
		local random = Random.new(MapLayout.Plaza.Seed + s)
		local x, last = E.From, 0
		while x < E.To do
			local w = random:NextInteger(E.Width[1] / E.Block, E.Width[2] / E.Block) * E.Block
			-- у конца уступа стены каньона (дальше стены столб стоит на своей земле) и у бокового обрыва столб кончается
			-- ровно на краю
			local wall = nil
			for _, part in E.Walls do
				if x < part.To then
					wall = part
					break
				end
			end
			local stop, steps = if wall then wall.To else E.To, if wall then wall.Steps else E.Steps
			if stop - x - w < E.Width[1] then
				w = stop - x
			end
			local h = edgeHeight(random, x + w / 2, wall and wall.Relief)
			if h == last then
				h += if wall or h >= E.High then -E.Block else E.Block -- соседи не вровень: край читается ступенями
			end
			last = h
			local x0, x1 = math.min(s * x, s * (x + w)), math.max(s * x, s * (x + w))
			local back = if wall then -1 else -E.Back
			local front = random:NextInteger(1, steps) * E.Step
			local tone = E.Near:Lerp(E.Far, math.clamp((x - E.From) / (E.To - E.From), 0, 1))
			-- тело: слои разной высоты; нечётный — глубже и темнее
			local y, k = 0, 0
			while y < h do
				local high = random:NextInteger(E.Layer[1] / E.Block, E.Layer[2] / E.Block) * E.Block
				if h - y - high < E.Layer[1] then
					high = h - y
				end
				local deep = k % 2 == 1
				local color = if deep then tone:Lerp(Color3.new(), E.Shade) else tone
				table.insert(
					bricks,
					box(x0, x1, y, y + high, back, front - (if deep then E.Recess else 0), color, rock)
				)
				y += high
				k += 1
			end
			table.insert(bricks, box(x0, x1, h, h + E.Grass, back, front + E.Lip, Palette.CliffGrass))
			-- натёки шапки: два-три бруска разной длины
			local a = x0 + 1
			while a < x1 - 4 do
				local width = math.min(random:NextInteger(3, 7), x1 - 1 - a)
				local len = random:NextInteger(2, E.Drip)
				local z0 = front - E.Recess - 0.5
				table.insert(bricks, box(a, a + width, h - len, h + 0.5, z0, front + E.Lip - 0.2, Palette.CliffGrass))
				a += width + random:NextInteger(2, 6)
			end
			-- травяные уступы на высоких столбах, один над другим
			local at = random:NextInteger(E.Ledge.From / E.Block, E.Ledge.First / E.Block) * E.Block + 1 -- не вровень со слоями
			while at < h - E.Ledge.Under do
				local out = front + random:NextInteger(E.Ledge.Out[1], E.Ledge.Out[2]) + 0.3
				out = math.min(out, if wall then wall.Room else E.Room)
				local l0, l1 = x0 + random:NextInteger(1, 5), x1 - random:NextInteger(1, 5)
				table.insert(bricks, box(l0, l1, at, at + E.Ledge.Grass, -0.5, out, Palette.CliffGrass))
				table.insert(bricks, box(l0 + 1, l1 - 1, at - E.Ledge.Rock, at, -0.5, out - 1, tone, rock))
				at += random:NextInteger(E.Ledge.Gap[1] / E.Block, E.Ledge.Gap[2] / E.Block) * E.Block
			end
			x += w
		end
	end
	ModelBuilder.Build("CanyonEdge", bricks).Parent = parent
end

-- Отрезки дорожек: каждая ломаная из набора и её отражение по x.
local function segments(): { { Vector2 } }
	local out: { { Vector2 } } = {}
	for _, line in MapLayout.Plaza.Paths.Lines do
		local mirrored = line[#line].X ~= 0
		for _, s in if mirrored then { -1, 1 } else { 1 } do
			for i = 1, #line - 1 do
				local k = Vector2.new(s, 1)
				table.insert(out, { line[i] * k, line[i + 1] * k })
			end
		end
	end
	return out
end

local function distance(p: Vector2, lines: { { Vector2 } }): number
	local best = math.huge
	for _, line in lines do
		local d = line[2] - line[1]
		local t = math.clamp((p - line[1]):Dot(d) / d:Dot(d), 0, 1)
		best = math.min(best, (p - (line[1] + d * t)).Magnitude)
	end
	return best
end

-- Дорожки: клетки сетки Tile, чья середина не дальше половины ширины; клетки ряда — одной плитой, ряды — двух тонов.
local function buildPaths(parent: Instance)
	local P = MapLayout.Plaza.Paths
	local lines = segments()
	local bricks: Bricks = {}
	local function row(j: number, first: number, last: number)
		local color = if j % 2 == 0 then P.Colors[1] else P.Colors[2]
		local x0, x1 = (first - 0.5) * P.Tile, (last + 0.5) * P.Tile
		table.insert(bricks, box(x0, x1, H.Ground - 0.4, H.Ground + P.Rise, j * P.Tile, (j + 1) * P.Tile, color))
	end
	local half = math.ceil(P.Reach.X / P.Tile)
	for j = math.ceil(P.From / P.Tile), math.floor(P.Reach.Y / P.Tile) - 1 do
		local start: number? = nil
		for i = -half, half + 1 do
			local center = Vector2.new(i * P.Tile, (j + 0.5) * P.Tile)
			local on = math.abs(center.X) + P.Tile / 2 <= P.Reach.X and distance(center, lines) <= P.Width / 2
			if on and not start then
				start = i
			elseif not on and start then
				row(j, start, i - 1)
				start = nil
			end
		end
	end
	ModelBuilder.Build("Paths", bricks, { collide = true, shadow = false }).Parent = parent
end

-- Места, где кустам не стоять: тумбы, поля качалки с табличками, лавки (x, z — середина, стороны — с запасом).
local function taken(p: Vector2): boolean
	local plaza = MapLayout.Plaza
	for index in MapLayout.PlotXs do
		local at = MapLayout.PlotCFrame(index):PointToObjectSpace(Vector3.new(p.X, 0, p.Y))
		for _, r in MapLayout.PlotBusy(index) do
			if
				math.abs(at.X - r.center.X) < r.size.X / 2 + plaza.Bushes.Clear
				and math.abs(at.Z - r.center.Y) < r.size.Y / 2 + plaza.Bushes.Clear
			then
				return true
			end
		end
	end
	for _, shop in MapLayout.Shops do
		if math.max(math.abs(p.X - shop.position.X), math.abs(p.Y - shop.position.Z)) < plaza.Bushes.Shop then
			return true
		end
	end
	return false
end

-- Низкие кусты по обе стороны дорожек (меши зоны 1, без столкновений — бегать и носить монстров не мешают).
local function buildBushes(parent: Instance)
	local B = MapLayout.Plaza.Bushes
	local lines = segments()
	local folder = Instance.new("Folder")
	folder.Name = "Bushes"
	folder.Parent = parent
	CanyonMeshes.Preload()
	local spots: { Vector2 } = {}
	local kind = 0
	for _, line in lines do
		local d = line[2] - line[1]
		local side = Vector2.new(-d.Y, d.X).Unit
		for t = B.First, d.Magnitude - B.Last, B.Step do
			for _, s in { -1, 1 } do
				local p = line[1] + d.Unit * t + side * s * B.Off
				local free = p.Y > B.FromZ and distance(p, lines) > B.Off - 1 and not taken(p)
				for _, other in spots do
					free = free and (other - p).Magnitude >= B.Gap
				end
				if free then
					table.insert(spots, p)
					kind = kind % #B.Kinds + 1
					local k = B.Kinds[kind]
					local at = CFrame.new(p.X, H.Ground - 0.05, p.Y) * CFrame.Angles(0, math.rad(90 * (#spots % 4)), 0)
					CanyonMeshes.Place(CanyonMeshes.Plants[k.model], at, {}, nil, folder, false, k.scale)
				end
			end
		end
	end
end

-- Деревья: по углам площади, на террасах и на верхних обрывах; высота — в разы (scale).
local function buildTrees(parent: Instance)
	local c, trees = MapLayout.Cliff, MapLayout.Trees
	local SX, SZ = MapLayout.SafeZone.halfX, MapLayout.SafeZone.back
	local low, high = c.low + c.lowGrass, c.height + c.grass
	local folder = Instance.new("Folder")
	folder.Name = "Trees"
	folder.Parent = parent
	local n = 0
	local function plant(x: number, y: number, z: number, scale: number)
		for _, s in { -1, 1 } do
			n += 1
			local color = n % #Palette.Leaves + 1
			local key = ("PlazaTree_%d_%d"):format(color, math.round(scale * 100))
			local model = ModelBuilder.FromTemplate(key, function()
				local bricks = Tree("L", color)
				for _, brick in bricks do
					brick.size *= scale
					brick.cframe = CFrame.new(brick.cframe.Position * scale) * brick.cframe.Rotation
				end
				return ModelBuilder.Build(key, bricks)
			end)
			ModelBuilder.Place(model, CFrame.new(s * x, y, z) * CFrame.Angles(0, n, 0), folder)
		end
	end
	for _, t in trees.Field do
		plant(t.X, H.Ground, t.Y, t.Z)
	end
	for _, z in trees.Terrace do
		plant(SX + c.terrace / 2, low, z, 1)
	end
	for _, z in trees.Cliff do
		plant(SX + c.terrace + 12, high, z, 1.4)
	end
	for _, x in trees.Back do
		plant(x, high, SZ + c.terrace + 12, 1.4)
	end
end

-- Собирает площадь набора в parent (Map): земля, обрывы, край каньона, дорожки, кусты, деревья.
function Plaza.Build(parent: Instance)
	buildGround(parent)
	local folder = Instance.new("Folder")
	folder.Name = "Cliffs"
	folder.Parent = parent
	buildCliffs(folder)
	buildEdge(folder)
	buildTrees(folder)
	buildPaths(parent)
	buildBushes(parent)
end

return Plaza
