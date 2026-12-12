-- Строит карту (D36, D22) по MapLayout: остров травы, земляные обрывы с травой поверху вокруг безопасной зоны
-- (сзади и по бокам — уступом с травяной террасой) и коридора уровней, деревья на террасах и плато, лавки
-- «Аура» и «Продажа», точку появления и 10 зон одним коридором без рамок (D41) — пол с узором зоны, полоса-граница
-- цвета зоны, голографическое название, постаменты (у зоны с площадкой босса — без них, D43), декор; у входа в
-- коридор — разметка «Безопасная зона».
-- Воду вокруг острова строит BuildWater (Terrain; только в Play), под музеями — без воды по объёму хранилищ (D48-C);
-- в плите травы — проёмы под хранилищами. Участки-музеи с полем качалки строит PlotService.
-- Совпадающих граней у разных деталей нет (D36): трава обрывов, свесы и «натёки» лежат встык или с выступом.
-- Зоны 1–4 трассы — каньоны по видео владельца (docs/LEVELS_VIDEO_SPEC.md): пол клеткой зоны, стены, слой, подтёки и
-- растения строит World/Models/Canyon по теме зоны (TrackThemes.Canyon); на z этих зон вместо переднего обрыва — плато
-- их последнего яруса до края острова (§6.7), клетка paintCanyon на них не ставится.
-- Зависит от MapLayout, ModelBuilder, Palette, Studs, Hologram, Signs, World/Models/*, GameConfig, ZonePatterns,
-- Config/MuseumLayoutB, TrackThemes.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local MuseumLayoutB = require(ReplicatedStorage.Shared.Config.MuseumLayoutB)
local ZonePatterns = require(ReplicatedStorage.Shared.Config.ZonePatterns)
local World = ServerScriptService.Server.World
local Hologram = require(World.Hologram)
local MapLayout = require(World.MapLayout)
local ModelBuilder = require(World.ModelBuilder)
local Palette = require(World.Palette)
local Signs = require(World.Signs)
local Studs = require(World.Studs)
local Canyon = require(World.Models.Canyon)
local Cannon = require(World.Models.Cannon)
local FleaMarket = require(World.Models.FleaMarket)
local SubwayStation = require(World.Models.SubwayStation)
local Junkyard = require(World.Models.Junkyard)
local DesertOasis = require(World.Models.DesertOasis)
local GlacierHall = require(World.Models.GlacierHall)
local Shops = require(World.Models.Shops)
local Tree = require(World.Models.Tree)
local TrackThemes = require(World.TrackThemes)
local CanyonThemes = require(World.CanyonThemes)
local ZoneDecor = require(World.Models.ZoneDecor)

local B = ModelBuilder.Brick
local H = MapLayout.Heights
local SLAB = 0.4 -- толщина плит покрытия
local GROUND = 2 -- толщина плиты травы
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- ось цилиндра вертикально
local LINE = { width = 1, height = 0.2 } -- полосы на полу: граница Safe Zone и границы зон
local SAFE_LINE = Color3.fromHex("E5484D")
local DEEP = "LegoSquaresDeep" -- рельеф обрывов
local DRIP_SEED = 7

local WorldBuilder = {}

local function folder(name: string, parent: Instance): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

-- Плита покрытия с верхом на высоте top.
local function slab(name: string, size: Vector2, center: Vector3, top: number, color: Color3, parent: Instance): Model
	local model = ModelBuilder.Build(name, {
		B(Vector3.new(size.X, SLAB, size.Y), Vector3.new(center.X, top - SLAB / 2, center.Z), color),
	})
	model.Parent = parent
	return model
end

local function place(key: string, build: () -> { ModelBuilder.Brick }, at: CFrame, parent: Instance): Model
	local model = ModelBuilder.FromTemplate(key, function()
		return ModelBuilder.Build(key, build())
	end)
	return ModelBuilder.Place(model, at, parent)
end

-- Брусок по границам (x0 < x1, z0 < z1).
local function box(
	x0: number,
	x1: number,
	y0: number,
	y1: number,
	z0: number,
	z1: number,
	color: Color3,
	extra: { [string]: any }?
)
	local size = Vector3.new(x1 - x0, y1 - y0, z1 - z0)
	return B(size, Vector3.new((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color, extra)
end

-- Проём под хранилищем музея index (D101: под задним корпусом музея Б, со стенами): мировые x0, x1, z0, z1.
local function vaultHole(index: number): (number, number, number, number)
	local c = MapLayout.PlotCFrame(index).Position
	local v = MuseumLayoutB.Plot.Vault
	return c.X + v.X0 - v.Wall, c.X + v.X1 + v.Wall, c.Z + v.Z0 - v.Wall, c.Z + v.Z1 + v.Wall
end

local function buildGround(parent: Instance)
	local island = MapLayout.Island
	-- Шире обрывов на 2: боковые грани земли и обрывов не совпадают (D36). Плита травы — вокруг проёмов под
	-- хранилищами пяти музеев (D48-C): полоса до проёмов, полоса за ними и куски между проёмами.
	local x0, x1 = island.minX - 2, island.maxX + 2
	local y0, y1 = H.Ground - GROUND, H.Ground
	local holes = {}
	for index = 1, GameConfig.World.PlotCount do
		local a, b, c, d = vaultHole(index)
		table.insert(holes, { a, b, c, d })
	end
	table.sort(holes, function(p, q)
		return p[1] < q[1]
	end)
	local hz0, hz1 = holes[1][3], holes[1][4]
	for _, hole in holes do
		assert(
			hole[3] == hz0 and hole[4] == hz1,
			"WorldBuilder: проёмы хранилищ не в одном ряду"
		)
	end
	-- Трасса зон ниже безопасной зоны (обрыв D75): плита травы безопасной зоны кончается у входа в коридор (z = 0),
	-- по бокам каньона (террасы) и за его концом она продолжается на той же высоте, в каньоне — своя плита на
	-- высоте H.Track. Стены каньона, свесы травы и натёки — buildCliffs.
	local TH, CX, ZE = MapLayout.TrackHalf, MapLayout.CorridorHalf, MapLayout.ZonesEnd
	local bricks = {
		box(x0, x1, y0, y1, 0, hz0, Palette.Field),
		box(x0, -CX - 0.5, y0, y1, island.minZ - 2, 0, Palette.Field), -- под наружными обрывами
		box(CX + 0.5, x1, y0, y1, island.minZ - 2, 0, Palette.Field),
		box(-CX - 0.5, CX + 0.5, y0, y1, island.minZ - 2, ZE - 0.5, Palette.Field), -- за концом каньона
		-- земля каньона: уже трассы на 0.1 — боковые грани не совпадают с клетками пола у стен (D36, D88)
		box(-TH + 0.1, TH - 0.1, H.Track - GROUND, H.Track, ZE, 0, Palette.Field),
		box(x0, x1, y0, y1, hz1, island.maxZ + 2, Palette.Field),
	}
	local from = x0
	for _, hole in holes do
		table.insert(bricks, box(from, hole[1], y0, y1, hz0, hz1, Palette.Field))
		from = hole[2]
	end
	table.insert(bricks, box(from, x1, y0, y1, hz0, hz1, Palette.Field))
	ModelBuilder.Build("Ground", bricks).Parent = parent
end

-- «Натёки» травы на грани обрыва: бруски разной длины свисают с травы. Грань — along ("x" или "z") от a до b
-- на fixed, inward — куда смотрит грань (±1 по другой оси), top — верх земли, maxLen — длиннейший натёк.
-- Натёк выступает из грани на 1.4 (дальше свеса травы на 1), верх уходит в траву.
local function drips(
	bricks: { ModelBuilder.Brick },
	random: Random,
	along: string,
	a: number,
	b: number,
	fixed: number,
	inward: number,
	top: number,
	maxLen: number,
	color: Color3?
)
	local t = a + 2 -- от края грани отступ: натёк не совпадает гранью со свесом соседней грани
	while t < b - 2 do
		local w = math.min(random:NextInteger(3, 7), b - 2 - t)
		local len = random:NextInteger(1, maxLen)
		local c = fixed + inward * 0.4
		local center = t + w / 2
		local y = top - len / 2 + 0.5
		if along == "x" then
			table.insert(bricks, B(Vector3.new(w, len + 1, 2), Vector3.new(center, y, c), color or Palette.CliffGrass))
		else
			table.insert(bricks, B(Vector3.new(2, len + 1, w), Vector3.new(c, y, center), color or Palette.CliffGrass))
		end
		t += w + random:NextInteger(1, 4)
	end
end

-- Последняя зона карты — каньон (D84 п.5): за концом трассы — хвост каньона (buildTrackEnd), конца коридора (земляной
-- стены за последней зоной) нет.
local function hasTrackEnd(): boolean
	return not GameConfig.Throw.OldLoop and TrackThemes.Canyon(#GameConfig.Zones) ~= nil
end

-- Мировая z конца зон-каньонов по видео (зоны 1, 2, … подряд с темой TrackThemes.Canyon); 0 — таких зон нет. На этих z
-- передний обрыв не строится: его место занимают стены и плато каньонов.
local function canyonEnd(): number
	local z = 0
	for index = 1, #GameConfig.Zones do
		if not TrackThemes.Canyon(index) then
			break
		end
		z = MapLayout.ZoneStartZ(index + 1)
	end
	return z
end

-- Обрывы вокруг безопасной зоны и коридора. Земляные блоки не перекрываются; трава поверху — по их следу,
-- свесы травы (lip) — отдельными полосами вдоль открытых граней, обрезанными так, чтобы не накладываться.
local function buildCliffs(parent: Instance)
	local f = folder("Cliffs", parent)
	local c = MapLayout.Cliff
	local SX, SZ, CX = MapLayout.SafeZone.halfX, MapLayout.SafeZone.back, MapLayout.CorridorHalf
	local D, HI, LO, L = c.terrace, c.height, c.low, c.lip
	local ZE = MapLayout.ZonesEnd
	local OX = SX + D + c.outer
	local CE = canyonEnd() -- до этой z передний обрыв — стены каньонов
	local tail = hasTrackEnd() -- за концом трассы — хвост каньона: ни конца коридора, ни переднего обрыва за ним
	local deep = { variant = DEEP, name = "CanyonWall" }
	local dirt, grass = Palette.CliffDirt, Palette.CliffGrass
	local bricks: { ModelBuilder.Brick } = {}
	local LOW = H.Track - GROUND -- низ стен каньона трассы (обрыв D75)
	local function block(x0, x1, z0, z1, top, grassH, bottom: number?)
		table.insert(bricks, box(x0, x1, bottom or 0, top, z0, z1, dirt, deep))
		table.insert(bricks, box(x0, x1, top, top + grassH, z0, z1, grass))
	end
	-- Нижние террасы: сзади и по бокам безопасной зоны.
	block(-SX, SX, SZ, SZ + D, LO, c.lowGrass)
	-- Верхний обрыв сзади.
	block(-(SX + D), SX + D, SZ + D, SZ + D + c.outer, HI, c.grass)
	-- Конец коридора.
	if not tail then
		block(-CX, CX, ZE - c.outer, ZE, HI, c.grass)
	end
	for _, s in { -1, 1 } do
		local function X(a: number, b: number): (number, number)
			return math.min(s * a, s * b), math.max(s * a, s * b)
		end
		local x0, x1 = X(SX, SX + D)
		block(x0, x1, 0, SZ + D, LO, c.lowGrass)
		x0, x1 = X(SX + D, OX)
		block(x0, x1, 0, SZ + D + c.outer, HI, c.grass)
		-- Передний обрыв: от коридора до края острова, вдоль коридора (кроме зон-каньонов).
		x0, x1 = X(CX, OX)
		if not tail then
			block(x0, x1, ZE - c.outer, CE, HI, c.grass)
		end

		-- Свесы травы: боковая терраса, боковой верхний обрыв, передний обрыв со стороны поля, стенка коридора.
		x0, x1 = X(SX - L, SX)
		table.insert(bricks, box(x0, x1, LO, LO + c.lowGrass, 0, SZ - L, grass))
		x0, x1 = X(SX + D - L, SX + D)
		table.insert(bricks, box(x0, x1, HI, HI + c.grass, L, SZ + D - L, grass))
		if CE == 0 then
			x0, x1 = X(CX, SX + D)
			table.insert(bricks, box(x0, x1, HI, HI + c.grass, 0, L, grass))
		end
		x0, x1 = X(CX - L, CX)
		if CE > ZE + L then
			table.insert(bricks, box(x0, x1, HI, HI + c.grass, ZE + L, CE, grass))
		end
	end
	table.insert(bricks, box(-SX, SX, LO, LO + c.lowGrass, SZ - L, SZ, grass))
	table.insert(bricks, box(-(SX + D), SX + D, HI, HI + c.grass, SZ + D - L, SZ + D, grass))
	if not tail then
		table.insert(bricks, box(-(CX - L), CX - L, HI, HI + c.grass, ZE, ZE + L, grass))
	end

	-- Каньон трассы (D75): стена обрыва под полосой броска (с облицовкой до самой полосы — на снимках стена идёт до
	-- оранжевой кромки) и торец каньона. Уступы по бокам (стены каньона) строит buildTrack: у каждой зоны свои цвета.
	local gy = H.Ground
	local TH = MapLayout.TrackHalf
	table.insert(bricks, box(-TH, TH, LOW, gy - GROUND, 0, 8, dirt, deep))
	table.insert(bricks, box(-TH, TH, LOW, gy - 0.88, -0.5, 0, dirt, deep))
	if not tail then
		table.insert(bricks, box(-TH, TH, LOW, 0, ZE - 8, ZE, dirt, deep))
	end

	-- Натёки травы на открытых гранях.
	local random = Random.new(DRIP_SEED)
	drips(bricks, random, "x", -SX, SX, SZ, -1, LO, 4)
	drips(bricks, random, "x", -(SX + D), SX + D, SZ + D, -1, HI, 6)
	-- у хвоста за концом трассы натёков конца коридора нет, но случайные числа тратятся те же
	local endDrips: { ModelBuilder.Brick } = {}
	drips(endDrips, random, "x", -CX, CX, ZE, 1, HI, 8)
	if not tail then
		table.move(endDrips, 1, #endDrips, #bricks + 1, bricks)
	end
	for _, s in { -1, 1 } do
		drips(bricks, random, "z", 0, SZ, s * SX, -s, LO, 4)
		drips(bricks, random, "z", 0, SZ + D, s * (SX + D), -s, HI, 6)
		local a, b = math.min(s * CX, s * (SX + D)), math.max(s * CX, s * (SX + D))
		-- у зон-каньонов натёки не ставятся, но случайные числа тратятся те же: натёки зон 5+ — как раньше
		local front: { ModelBuilder.Brick } = {}
		drips(front, random, "x", a, b, 0, 1, HI, 8)
		local wall: { ModelBuilder.Brick } = {}
		drips(wall, random, "z", ZE, 0, s * CX, -s, HI, 8)
		if CE == 0 then
			table.move(front, 1, #front, #bricks + 1, bricks)
		end
		for _, brick in wall do
			if brick.cframe.Position.Z - brick.size.Z / 2 < CE then
				table.insert(bricks, brick)
			end
		end
	end
	ModelBuilder.Build("Cliffs", bricks).Parent = f

	-- Деревья: на задней террасе — в просветах между музеями и по углам, на боковых террасах, на плато у края.
	local trees: { { pos: Vector3, size: string } } = {}
	local terrace = LO + c.lowGrass
	local xs = MapLayout.PlotXs
	local gaps = { -(SX - 9), SX - 9 } -- по углам и в просветах между музеями
	for i = 1, #xs - 1 do
		table.insert(gaps, (xs[i] + xs[i + 1]) / 2)
	end
	for _, x in gaps do
		table.insert(trees, { pos = Vector3.new(x, terrace, SZ + D / 2), size = "M" })
	end
	for _, s in { -1, 1 } do
		for _, z in { 25, 70, 112 } do
			table.insert(trees, { pos = Vector3.new(s * (SX + D / 2), terrace, z), size = "M" })
		end
		for _, z in { 10, 60, 120, 160 } do
			table.insert(trees, { pos = Vector3.new(s * (SX + D + 9), HI + c.grass, z), size = "L" })
		end
	end
	for _, x in xs do
		table.insert(trees, { pos = Vector3.new(x + 20, HI + c.grass, SZ + D + 10), size = "L" })
	end
	for i, tree in trees do
		local color = i % #Palette.Leaves + 1
		place(("Tree_%s_%d"):format(tree.size, color), function()
			return Tree(tree.size, color)
		end, CFrame.new(tree.pos) * CFrame.Angles(0, i, 0), f)
	end
end

-- Лавки «Аура» и «Продажа» (D41, World/Models/Shops): павильоны лицом к полю (+Z), название — голограмма над крышей.
-- Детали с именами Spin и Bob получают теги (вращение и покачивание делает клиент), у кристалла ауры — искры.
local SHOP_BUILD = { ["Продажа"] = Shops.Sell, ["Аура"] = Shops.Aura }
local SHOP_STYLE = {
	["Продажа"] = {
		title = "💰 Продажа",
		accent = Color3.fromHex("2EBD4E"),
		size = Vector2.new(22, 5.5),
		height = Shops.SellTitleHeight,
		z = 2,
	},
	["Аура"] = {
		title = "✨ Аура",
		accent = Color3.fromHex("B04BFF"),
		size = Vector2.new(18, 5.5),
		height = Shops.AuraTitleHeight,
		z = 0,
	},
}
local SPARKLES = "rbxasset://textures/particles/sparkles_main.dds" -- встроенная текстура Roblox

local function buildShops(parent: Instance)
	local f = folder("Shops", parent)
	for _, shop in MapLayout.Shops do
		local model = ModelBuilder.Build(shop.title, SHOP_BUILD[shop.title]())
		model:ScaleTo(MapLayout.ShopScale)
		local base = shop.position + Vector3.new(0, H.Ground, 0)
		local at = CFrame.lookAt(base, base + Vector3.new(0, 0, 1))
		ModelBuilder.Place(model, at, f)
		for _, part in model:GetChildren() do
			if part.Name == "Spin" or part.Name == "Bob" then
				CollectionService:AddTag(part, part.Name)
				if part.Name == "Bob" then
					part:SetAttribute("BobHeight", 0.4)
				end
			end
		end
		local style = SHOP_STYLE[shop.title]
		if shop.title == "Продажа" then
			-- «$» на обеих сторонах монеты (круглые грани цилиндра — Left и Right)
			for _, part in model:GetChildren() do
				if part.Name == "Spin" and part.Size.X > 1.1 then
					for _, face in { Enum.NormalId.Left, Enum.NormalId.Right } do
						local gui = Instance.new("SurfaceGui")
						gui.Face = face
						gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
						gui.PixelsPerStud = 14
						gui.LightInfluence = 0.3
						gui.Parent = part
						local label = Instance.new("TextLabel")
						label.BackgroundTransparency = 1
						label.Size = UDim2.fromScale(1, 1)
						label.TextScaled = true
						label.FontFace = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy)
						label.TextColor3 = Color3.fromHex("FFF4C2")
						label.Text = "$"
						label.Parent = gui
						local stroke = Instance.new("UIStroke")
						stroke.Color = Color3.fromHex("8A5A12")
						stroke.Thickness = 4
						stroke.Parent = label
					end
				end
			end
		else
			for _, part in model:GetChildren() do
				if part.Name == "Spin" then
					local sparks = Instance.new("ParticleEmitter")
					sparks.Texture = SPARKLES
					sparks.Color = ColorSequence.new(Color3.fromHex("FFB8F0"), Color3.fromHex("9FE8FF"))
					sparks.LightEmission = 1
					sparks.Rate = 14
					sparks.Lifetime = NumberRange.new(1.2, 2)
					sparks.Speed = NumberRange.new(1, 2.5)
					sparks.SpreadAngle = Vector2.new(180, 180)
					sparks.Size =
						NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.6), NumberSequenceKeypoint.new(1, 0) })
					sparks.Parent = part
				end
			end
		end
		Hologram.Build({
			title = style.title,
			accent = style.accent,
			size = style.size * MapLayout.ShopScale,
		}, at * CFrame.new(0, style.height * MapLayout.ShopScale, -style.z * MapLayout.ShopScale), model)
	end
end

local function buildSpawn(parent: Instance)
	-- Точка появления игроков лицом к уровням (D104: к обрыву и полосе броска, -Z; было — к музеям). Своя
	-- SpawnLocation; чужие выключает Main (только в Play).
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "FieldSpawn"
	spawn.Anchored = true
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Size = MapLayout.Spawn.size
	local center = MapLayout.Spawn.position + Vector3.new(0, MapLayout.Spawn.size.Y / 2, 0)
	spawn.CFrame = CFrame.lookAt(center, center + Vector3.new(0, 0, -1))
	spawn.Transparency = 1 -- видна площадка вокруг
	local decal = spawn:FindFirstChildOfClass("Decal")
	if decal then
		decal:Destroy()
	end
	local f = folder("Spawn", parent)
	spawn.Parent = f
	-- Круглая площадка появления: светлая плита в два яруса и голубое светящееся кольцо (D41).
	local ground = MapLayout.Spawn.position
	local pad = ModelBuilder.Build("SpawnPad", {
		B(Vector3.new(0.3, 16, 16), CFrame.new(0, 0.15, 0) * UPRIGHT, Palette.MuseumTrim, { shape = "Cylinder" }),
		B(Vector3.new(0.12, 14.2, 14.2), CFrame.new(0, 0.36, 0) * UPRIGHT, Color3.fromHex("5CB0FF"), {
			shape = "Cylinder",
			material = Enum.Material.Neon,
			collide = false,
			shadow = false,
		}),
		B(Vector3.new(0.2, 13, 13), CFrame.new(0, 0.4, 0) * UPRIGHT, Palette.White, { shape = "Cylinder" }),
	})
	ModelBuilder.Place(pad, CFrame.new(ground), f)
end

-- Граница Safe Zone у входа в коридор (D41, как у референса владельца): красная линия поперёк и надпись
-- «БЕЗОПАСНАЯ ЗОНА» на траве — со стороны Safe Zone, читается, когда идёшь к уровням.
local function buildSafeLine(parent: Instance)
	local f = folder("SafeLine", parent)
	local half = MapLayout.CorridorHalf
	local line = Instance.new("Part")
	line.Name = "Line"
	line.Anchored = true
	line.Color = SAFE_LINE
	-- по обе стороны от полосы броска: на краю каньона линии нет (там полоса)
	local inner = MapLayout.TrackHalf
	line.Size = Vector3.new(half - inner - 0.2, LINE.height, LINE.width)
	line.CFrame = CFrame.new((half + inner) / 2, H.Ground + LINE.height / 2, LINE.width / 2 + 0.1)
	line.Parent = f
	Studs.Apply(line)
	local other = line:Clone()
	other.CFrame = CFrame.new(-(half + inner) / 2, H.Ground + LINE.height / 2, LINE.width / 2 + 0.1)
	other.Parent = f

	local label = Instance.new("Part")
	label.Name = "Label"
	label.Anchored = true
	label.CanCollide = false
	label.CanQuery = false
	label.CanTouch = false
	label.CastShadow = false
	label.Transparency = 1
	-- Холст грани Top идёт вдоль оси Z детали: длинная сторона — по Z, поворот на −90° кладёт её поперёк коридора,
	-- надпись читается со стороны Safe Zone (проверено в Studio).
	label.Size = Vector3.new(MapLayout.SafeLabel.Y, 0.2, MapLayout.SafeLabel.X)
	-- за полосой броска (D75)
	label.CFrame = CFrame.new(0, H.Ground + 0.15, MapLayout.ThrowEdge.z1 + 1.5 + MapLayout.SafeLabel.Y / 2)
		* CFrame.Angles(0, -math.pi / 2, 0)
	label.Parent = f
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Top
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 10 -- TextScaled не крупнее 100 px
	gui.LightInfluence = 0.4
	gui.Parent = label
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.fromScale(1, 1)
	text.TextScaled = true
	text.FontFace = Font.new("rbxasset://fonts/families/Montserrat.json", Enum.FontWeight.Heavy)
	text.TextColor3 = Color3.new(1, 1, 1)
	text.TextTransparency = 0.1
	text.Text = "🛡 БЕЗОПАСНАЯ ЗОНА 🛡"
	text.Parent = gui
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromHex("1E3A5A")
	stroke.Thickness = 2
	stroke.Transparency = 0.2
	stroke.Parent = text
end

-- Полоса броска вдаль (D75), как на снимках референса: оранжевая шашечка во всю ширину каньона у самого края
-- (клетка 4 стада) и белая светящаяся кромка со стороны поля. На ней у игрока появляется шкала
-- (Controllers/ThrowController); место проверяет сервер (MapLayout.InThrowEdge). Атрибуты — для клиента.
local THROW_EDGE = Color3.fromHex("F0BD28")
local THROW_TILES = Color3.fromHex("EA8A29")
local function buildThrowEdge(parent: Instance)
	local edge = MapLayout.ThrowEdge
	local top = H.Ground + 0.12
	local TILE = 4 -- клетка шашечки, стадов (по снимку: 20 клеток в ширину, ряды 4, 4 и 2 от края)
	local bricks: { ModelBuilder.Brick } = {}
	local row = 0
	local z = edge.z0
	while z < edge.z1 - 1e-3 do
		local depth = math.min(TILE, edge.z1 - z)
		local column = 0
		local x = -edge.halfX
		while x < edge.halfX - 1e-3 do
			local color = if (row + column) % 2 == 0 then THROW_TILES else THROW_EDGE
			-- толщиной в стад: первый ряд свешивается над стеной, оранжевый торец виден с трассы
			table.insert(bricks, box(x, x + TILE, top - 1, top, z, z + depth, color, { name = "Strip" }))
			x += TILE
			column += 1
		end
		z += depth
		row += 1
	end
	table.insert(
		bricks,
		box(-edge.halfX, edge.halfX, top - SLAB, top + 0.16, edge.z1, edge.z1 + 1, Palette.White, {
			name = "Rim",
			material = Enum.Material.Neon,
			shadow = false,
		})
	)
	local model = ModelBuilder.Build("ThrowEdge", bricks)
	model:SetAttribute("HalfX", edge.halfX)
	model:SetAttribute("Z0", edge.z0)
	model:SetAttribute("Z1", edge.z1)
	model:SetAttribute("Top", top)
	model:SetAttribute("Drop", MapLayout.Drop)
	model.Parent = parent
end

-- Крупная клетка на стенах каньона (как на снимках референса): узор поверх земли на всех гранях стен. Детали каньонов
-- зон 1–4 (World/Models/Canyon) называются иначе — на них клетки нет (в видео её нет, §0.5).
local WALL_TILES = Color3.fromHex("6E4022")
local function paintCanyon(map: Instance)
	for _, d in map:GetDescendants() do
		if d:IsA("BasePart") and d.Name == "CanyonWall" then
			local tint = d:GetAttribute("TileTint")
			for _, face in { Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right } do
				local texture = Instance.new("Texture")
				texture.Name = "Tiles"
				texture.Face = face
				texture.Texture = ZonePatterns.tiles
				texture.Color3 = if typeof(tint) == "Color3" then tint else WALL_TILES
				texture.Transparency = 0.3
				texture.StudsPerTileU = 8
				texture.StudsPerTileV = 8
				texture.Parent = d
			end
		end
	end
end

-- Зона трассы (D75): размеры — со снимков референса (пол клеткой 4 стада, белая линия между зонами, уступы по
-- бокам), вид — свой у каждой зоны (World/TrackThemes): цвет пола, стены каньона и трава уступов, у стен — деревья
-- с кронами из кубов, кактусы, лёд или мрамор с золотом. Середина (|x| < 24) пустая; надписей и построек нет.
local TRACK_TILE = 4

-- Верх соседа зоны-каньона по X над полом трассы (§6.3, §6.4): каньон — его ярусы; зона трассы без каньона — уступ до
-- прежнего обрыва и передний обрыв; перед зоной 1 — безопасная зона (поле, нижняя терраса, боковой обрыв).
local function neighborProfile(index: number): { Canyon.Segment }
	local c = MapLayout.Cliff
	local SX, D = MapLayout.SafeZone.halfX, c.terrace
	local OX = SX + D + c.outer
	local TH, CX = MapLayout.TrackHalf, MapLayout.CorridorHalf
	if index < 1 then
		return {
			{ x0 = TH, x1 = SX, top = H.Ground - H.Path },
			{ x0 = SX, x1 = SX + D, top = c.low + c.lowGrass - H.Path },
			{ x0 = SX + D, x1 = OX, top = c.height + c.grass - H.Path },
		}
	end
	if index > #GameConfig.Zones and hasTrackEnd() then
		return Canyon.Profile(#GameConfig.Zones, OX) -- за концом трассы — копия последней зоны (хвост)
	end
	if index <= #GameConfig.Zones and TrackThemes.Canyon(index) then
		return Canyon.Profile(index, OX)
	end
	return {
		{ x0 = TH, x1 = CX, top = MapLayout.Terrace + H.Ground - H.Path },
		{ x0 = CX, x1 = OX, top = c.height + c.grass - H.Path },
	}
end

-- Опции Canyon для куска segment (0 … ZoneSegments − 1, по умолчанию 0) зоны index на карте (D88: зона — куски по
-- ZoneSegment подряд; у входа первого куска — профиль соседа, у выхода последнего — тоже, между кусками — свой).
function WorldBuilder.CanyonOptions(index: number, segment: number?): Canyon.Options
	local c = MapLayout.Cliff
	local k = segment or 0
	local outer = MapLayout.SafeZone.halfX + c.terrace + c.outer
	local own = Canyon.Profile(index, outer)
	return {
		start = MapLayout.ZoneStartZ(index) - k * MapLayout.ZoneSegment,
		floorY = H.Path,
		low = H.Track - GROUND - CanyonThemes.Build.Sink,
		outer = outer,
		length = MapLayout.ZoneSegment,
		variant = k,
		meshPiece = k, -- D88 п.2: у зон 5–12 кусок — меши CanyonMeshes.Pieces (если загружены)
		prev = if k == 0 then neighborProfile(index - 1) else own,
		next = if k == MapLayout.ZoneSegments - 1 then neighborProfile(index + 1) else own,
	}
end

-- Собирает куски зоны в parent одним набором: дочерние модели и папки с одним именем (Floor, Canyon, Plants …)
-- сливаются в первую — у зоны один Floor (его границы читают ZoneController и ThrowPath у клиента).
local function buildCanyonZone(index: number, parent: Instance)
	local first: { [string]: Instance } = {}
	for k = 0, MapLayout.ZoneSegments - 1 do
		local piece = Instance.new("Folder")
		Canyon.Build(index, piece, WorldBuilder.CanyonOptions(index, k))
		for _, child in piece:GetChildren() do
			local into = first[child.Name]
			if into then
				for _, item in child:GetChildren() do
					item.Parent = into
				end
				child:Destroy()
			else
				first[child.Name] = child
				child.Parent = parent
			end
		end
		piece:Destroy()
	end
end

local function buildTrack(index: number, zone: any, parent: Instance)
	local theme = TrackThemes.Of(zone.id)
	local canyon = TrackThemes.Canyon(index) -- зоны 1–4: каньон по видео владельца
	local start, length = MapLayout.ZoneStartZ(index), MapLayout.ZoneLength(index)
	local half = MapLayout.TrackHalf
	local z0, z1 = start - length, start
	if canyon then
		buildCanyonZone(index, parent)
	else
		local tiles: { ModelBuilder.Brick } = {}
		local row = 0
		local z = z0
		while z < z1 - 1e-3 do
			local column = 0
			local x = -half
			while x < half - 1e-3 do
				local color = if (row + column) % 2 == 0 then theme.floor else theme.light
				table.insert(tiles, box(x, x + TRACK_TILE, H.Path - SLAB, H.Path, z, z + TRACK_TILE, color))
				x += TRACK_TILE
				column += 1
			end
			z += TRACK_TILE
			row += 1
		end
		ModelBuilder.Build("Floor", tiles).Parent = parent
	end
	if index > 1 then
		local line = Instance.new("Part")
		line.Name = "Border"
		line.Anchored = true
		line.CanCollide = false
		line.CanQuery = false
		line.CanTouch = false
		line.CastShadow = false
		line.Material = Enum.Material.SmoothPlastic
		line.Color = Palette.White
		-- у каньона — не доходя до выступающих блоков кладки стен и до торца травы у подножия (иначе грани совпали
		-- бы с их торцами)
		local reach = if canyon then half - 2 * CanyonThemes.Build.ToneOut else half
		line.Size = Vector3.new(reach * 2, 0.12, 0.6)
		line.CFrame = CFrame.new(0, H.Path + 0.06, start)
		line.Parent = parent
	end
	if canyon then
		return
	end

	-- уступы по бокам: стены каньона этой зоны, сверху трава со свесами и натёками
	local c = MapLayout.Cliff
	local CX, L = MapLayout.CorridorHalf, c.lip
	local top = MapLayout.Terrace + H.Ground
	local low = H.Track - GROUND
	local random = Random.new(index * 97)
	local wall = { variant = DEEP, name = "CanyonWall", attributes = { TileTint = theme.tile } }
	local ledges: { ModelBuilder.Brick } = {}
	for _, s in { -1, 1 } do
		local a, b = math.min(s * half, s * CX), math.max(s * half, s * CX)
		table.insert(ledges, box(a, b, low, top - c.grass, z0, z1, theme.wall, wall))
		table.insert(ledges, box(a, b, top - c.grass, top, z0, z1, theme.grass))
		local la, lb = math.min(s * (half - L), s * half), math.max(s * (half - L), s * half)
		table.insert(ledges, box(la, lb, top - c.grass, top, z0, z1, theme.grass))
		drips(ledges, random, "z", z0, z1, s * half, -s, top - c.grass, 6, theme.grass)
		if index == 1 then -- передняя стена уступа — по сторонам от полосы броска
			table.insert(ledges, box(a, b, top - c.grass, top, 0, L, theme.grass))
			drips(ledges, random, "x", a, b, 0, 1, top - c.grass, 6, theme.grass)
		end
	end
	ModelBuilder.Build("Ledges", ledges).Parent = parent

	-- у стен и на уступах — своё у каждой темы; места — по зерну зоны
	local kind = theme.kind
	if kind == "none" then
		return
	end
	local function prop(key: string, build: () -> { ModelBuilder.Brick }, at: Vector3)
		place(key, build, CFrame.new(at) * CFrame.Angles(0, random:NextNumber(0, 6.28), 0), parent)
	end
	local inside = if kind == "jungle" then 4 else 2 -- сколько стоит у каждой стены
	local above = if kind == "jungle" then 3 else 2 -- и на каждом уступе
	local leaf, leaf2 = theme.leaf or Palette.Leaves[1], theme.leaf2 or Palette.Leaves[2]
	local greens: { ModelBuilder.Brick } = {}
	for _, s in { -1, 1 } do
		for k = 1, math.max(inside, above) do
			local zIn = z1 - length * ((k - 0.5) / inside) + random:NextNumber(-3, 3)
			local zUp = z1 - length * ((k - 0.5) / above) + random:NextNumber(-5, 5)
			local atIn = Vector3.new(s * random:NextNumber(31, 35), H.Path, zIn)
			local atUp = Vector3.new(s * random:NextNumber(52, 80), top, zUp)
			if kind == "trees" or kind == "jungle" then
				local tag = ("%s_%s"):format(leaf:ToHex(), leaf2:ToHex())
				if k <= inside then
					prop("TrackTree_S_" .. tag, function()
						return TrackThemes.Tree("S", leaf, leaf2)
					end, atIn)
				end
				if k <= above then
					prop("TrackTree_L_" .. tag, function()
						return TrackThemes.Tree("L", leaf, leaf2)
					end, atUp)
				end
			else
				local key = if kind == "cacti" then "TrackCactus" elseif kind == "ice" then "TrackIce" else "TrackVault"
				local build = if kind == "cacti"
					then TrackThemes.Cactus
					elseif kind == "ice" then TrackThemes.Ice
					else TrackThemes.Vault
				if k <= inside then
					prop(key, build, atIn)
				end
				if k <= above then
					prop(key, build, atUp)
				end
			end
		end
		if kind == "trees" or kind == "jungle" then -- куст и пень у стены
			local bx, bz = s * random:NextNumber(27, 33), z1 - length * random:NextNumber(0.2, 0.8)
			table.insert(greens, B(Vector3.new(7, 2.4, 4), Vector3.new(bx, H.Path + 1.2, bz), leaf))
			table.insert(greens, B(Vector3.new(4.4, 1.8, 3), Vector3.new(bx + 0.6, H.Path + 3.3, bz), leaf2))
			local px, pz = s * random:NextNumber(26, 34), z1 - length * random:NextNumber(0.1, 0.9)
			table.insert(greens, B(Vector3.new(2.2, 1.6, 2.2), Vector3.new(px, H.Path + 0.8, pz), Palette.Trunk))
		end
	end
	ModelBuilder.Build("Greens", greens).Parent = parent
end

-- Конец трассы (D84 п.5): если последняя зона карты — каньон, за ней каньон не обрывается — хвост, как у длинной
-- зоны (Canyon.BuildTail: копия зоны без столкновений и силуэт, уходящий в дымку). Иначе ничего.
local function buildTrackEnd(parent: Instance)
	local last = #GameConfig.Zones
	if not hasTrackEnd() then
		return
	end
	local base = WorldBuilder.CanyonOptions(last)
	local opts: Canyon.Options = {
		start = MapLayout.ZonesEnd,
		floorY = base.floorY,
		low = base.low,
		outer = base.outer,
		length = MapLayout.ZoneSegment,
	}
	local f = folder("TrackEnd", parent)
	Canyon.BuildTail(last, f, opts, { copies = CanyonThemes.Long.TailCopies, far = CanyonThemes.Long.TrackEndFar })
end

local function buildZone(index: number, parent: Instance)
	local zone = GameConfig.Zones[index]
	local frame = MapLayout.ZoneCFrame(index)
	local size = MapLayout.ZoneLength(index)
	local f = folder(("Zone%d_%s"):format(index, zone.id), parent)
	f:SetAttribute("Zone", index)
	local ground = CFrame.new(frame.Position.X, H.Track, frame.Position.Z) * frame.Rotation
	local accent = Color3.fromHex(zone.accent)

	-- Трасса D75: зона — пол в шашечку, белая линия и зелень у стен (строго по снимкам референса)
	if not GameConfig.Throw.OldLoop then
		buildTrack(index, zone, f)
		return
	end

	-- Пол с узором зоны (Texture поверх пупырышков): зоны различаются полом, а не рамками (D41).
	local floor = slab(
		"Floor",
		Vector2.new(MapLayout.ZoneHalfWidth * 2, size),
		frame.Position,
		H.Path,
		Color3.fromHex(zone.floor),
		f
	)
	local spec = zone.pattern
	local top = floor:FindFirstChildWhichIsA("BasePart")
	if spec and top then
		local texture = Instance.new("Texture")
		texture.Name = "Pattern"
		texture.Face = Enum.NormalId.Top
		texture.Texture = ZonePatterns[spec.kind]
		texture.Color3 = Color3.fromHex(spec.color)
		texture.Transparency = 1 - spec.alpha
		texture.StudsPerTileU = spec.tile
		texture.StudsPerTileV = spec.tile
		texture.Parent = top
	end

	-- Граница с предыдущей зоной — светящаяся полоса цвета зоны поперёк коридора (у зоны 1 — линия Safe Zone).
	if index > 1 then
		local line = Instance.new("Part")
		line.Name = "Border"
		line.Anchored = true
		line.Material = Enum.Material.Neon
		line.Color = if GameConfig.Throw.OldLoop then accent else Palette.White -- на трассе D75 — белая, как в референсе
		line.Transparency = 0.2
		line.CastShadow = false
		line.Size = Vector3.new(MapLayout.ZoneHalfWidth * 2 - 0.4, LINE.height, LINE.width)
		line.CFrame = CFrame.new(0, H.Path + LINE.height / 2, MapLayout.ZoneStartZ(index))
		line.Parent = f
	end

	-- Голографическое название уровня высоко над входом, лицом к входящему (D41): только название (D49 — без номера
	-- уровня и имени босса). Низ надписи — выше головы игрока и выше босса: не закрывает обзор.
	Hologram.Build({
		title = zone.name,
		accent = accent,
		size = MapLayout.HologramSize * (MapLayout.HologramScale[zone.id] or 1),
		hideAtNight = true,
	}, ground * CFrame.new(0, MapLayout.HologramHeight, -size / 2 + MapLayout.HologramInset), f)

	-- Светящиеся столбики у обрывов на границе с предыдущей зоной (цвет зоны): смена уровня без рамок.
	if index > 1 then
		for _, x in { -MapLayout.PylonX, MapLayout.PylonX } do
			local at = CFrame.new(x, H.Path, MapLayout.ZoneStartZ(index))
			place("Pylon_" .. zone.id, function()
				return {
					B(Vector3.new(3, 1, 3), Vector3.new(0, 0.5, 0), Palette.Stone),
					B(Vector3.new(1.6, 8, 1.6), Vector3.new(0, 5, 0), accent:Lerp(Palette.White, 0.35)),
					B(Vector3.new(2.6, 0.4, 2.6), Vector3.new(0, 9, 0), accent:Lerp(Palette.Black, 0.4)),
					B(Vector3.new(2.2, 2.2, 2.2), Vector3.new(0, 10.3, 0), accent, {
						material = Enum.Material.Neon,
						collide = false,
						shadow = false,
						light = { range = 16, brightness = 1.2, color = accent },
					}),
				}
			end, at, f)
		end
	end

	-- Постаменты под 4 предмета босса (D37); у зоны с площадкой босса предметы стоят на площадке (D43).
	if not MapLayout.Arenas[index] then
		for i, spot in MapLayout.ArtSlots do
			place("Pedestal_" .. zone.id, function()
				return ZoneDecor.Pedestal(accent)
			end, frame * CFrame.new(spot.X, 0, spot.Y), f).Name = "Pedestal_"
				.. i
		end
	end

	-- Декор по теме зоны.
	local decor: { ModelBuilder.Brick } = {}
	local signs: { FleaMarket.Sign } = {}
	if zone.id == "Junk" then
		decor = Junkyard.Zone() -- уровень 1 «Свалка» (D41)
	elseif zone.id == "Flea" then
		decor, signs = FleaMarket.Zone() -- уровень 2 «Барахолка» (D43)
	elseif zone.id == "Subway" then
		decor, signs = SubwayStation.Zone() -- уровень 3 «Подземка» (D54)
	elseif zone.id == "Desert" then
		decor, signs = DesertOasis.Zone() -- уровень 4 «Пустыня», логово Сфинкса (D59)
	elseif zone.id == "Glacier" then
		decor, signs = GlacierHall.Zone() -- уровень 5 «Ледник», галерея Йети-коллекционера (D64)
	elseif zone.id == "Bank" then
		decor = ZoneDecor.Bank(size)
	elseif zone.id == "Jungle" then
		decor = ZoneDecor.Jungle()
		for i, spot in { Vector2.new(-24, -14), Vector2.new(24, -4), Vector2.new(-24, 26), Vector2.new(24, 20) } do
			place("Tree_L_2", function()
				return Tree("L", 2)
			end, frame * CFrame.new(spot.X, 0, spot.Y) * CFrame.Angles(0, i, 0), f)
		end
	elseif ZoneDecor[zone.id] then
		decor = ZoneDecor[zone.id]()
	end
	-- зоны без своего оформления (6–10): видимый путь к следующему уровню по середине (у 1–5 — свои пути)
	if
		not (
			zone.id == "Junk"
			or zone.id == "Flea"
			or zone.id == "Subway"
			or zone.id == "Desert"
			or zone.id == "Glacier"
		)
	then
		for _, brick in ZoneDecor.Path(size, accent) do
			table.insert(decor, brick)
		end
	end
	local model = ModelBuilder.Place(ModelBuilder.Build("Decor", decor), frame, f)
	for _, sign in signs do
		local part = model:FindFirstChild(sign.name)
		if part and part:IsA("BasePart") then
			for _, face in sign.faces do
				Signs.Write(part, face, { { text = sign.text, scale = 0.8 } }, part.Color)
			end
		end
	end
end

-- Цирковые пушки D102: в мире их нет — ThrowService ставит пушку игроку на полосе в папку Map.Cannons; меши набора
-- загружаются заранее, чтобы пушка появлялась сразу.
local function buildCannons(parent: Instance)
	folder("Cannons", parent)
	task.spawn(Cannon.Preload)
end

function WorldBuilder.Build(parent: Instance)
	local map = folder("Map", parent)
	buildGround(map)
	buildCliffs(map)
	buildShops(map)
	buildSpawn(map)
	if GameConfig.Throw.OldLoop then
		buildSafeLine(map) -- на трассе D75 красной линии и надписи нет: на снимках референса их нет
	end
	buildThrowEdge(map)
	buildCannons(map)
	local zones = folder("Zones", map)
	for index in GameConfig.Zones do
		buildZone(index, zones)
	end
	buildTrackEnd(zones)
	paintCanyon(map) -- после зон: уступы зон тоже в клетку
end

-- Вода до горизонта и песчаное дно (Terrain). Только в Play: в режиме редактирования Terrain
-- сохранился бы в месте.
local WATER_SIZE = 3000
local WATER_DEPTH = 10

function WorldBuilder.BuildWater()
	local terrain = workspace.Terrain
	terrain.WaterColor = Palette.Water
	terrain.WaterTransparency = 0.4
	terrain.WaterWaveSize = 0.1
	local island = MapLayout.Island
	local center = Vector3.new(0, H.Water - WATER_DEPTH / 2, (island.minZ + island.maxZ) / 2)
	terrain:FillBlock(CFrame.new(center), Vector3.new(WATER_SIZE, WATER_DEPTH, WATER_SIZE), Enum.Material.Water)
	terrain:FillBlock(
		CFrame.new(center - Vector3.new(0, WATER_DEPTH / 2 + 2, 0)),
		Vector3.new(WATER_SIZE, 4, WATER_SIZE),
		Enum.Material.Sand
	)
	-- Под каждым музеем — хранилище (D48-C): вода и песок вырезаются по его объёму (контур зала, от низа пола
	-- хранилища до низа пола зала), выровненному на сетку вокселей Terrain (4 ст.). Ровно по объёму нельзя: вокселей
	-- на границе вода остаётся целиком и заходит в комнату до 1.6 ст. (проверено в Play на участках 2–4). Сетка
	-- добавляет не больше 4 ст. за наружными стенами — это под плитой травы, снаружи не видно. Только в Play —
	-- исходное место не меняется.
	-- Коридор зон ниже уровня воды (обрыв D75): воду и песок под ним вырезаем с запасом в 4 ст. — края выреза
	-- уходят внутрь обрывов и стены у входа, вода в коридор не заходит.
	local CX, ZE = MapLayout.TrackHalf, MapLayout.ZonesEnd
	terrain:FillRegion(
		Region3.new(Vector3.new(-CX - 4, H.Track - GROUND - 6, ZE - 4), Vector3.new(CX + 4, 0, 4)):ExpandToGrid(4),
		4,
		Enum.Material.Air
	)
	for index = 1, GameConfig.World.PlotCount do
		local volume = WorldBuilder.VaultVolume(index)
		local half = volume.size / 2
		local mid = volume.cframe.Position
		terrain:FillRegion(Region3.new(mid - half, mid + half):ExpandToGrid(4), 4, Enum.Material.Air)
	end
end

-- Объём хранилища участка index в мире: центр и размер (контур зала × от низа пола хранилища до низа пола зала).
function WorldBuilder.VaultVolume(index: number): { cframe: CFrame, size: Vector3 }
	local x0, x1, z0, z1 = vaultHole(index)
	local floor = H.Floor
	local v = MuseumLayoutB.Plot.Vault
	local bottom = floor + v.Floor - v.Wall
	local top = floor + v.Ceiling
	return {
		cframe = CFrame.new((x0 + x1) / 2, (bottom + top) / 2, (z0 + z1) / 2),
		size = Vector3.new(x1 - x0, top - bottom, z1 - z0),
	}
end

return WorldBuilder
