-- Меши каньонов зон 1–4 (docs/LEVELS_VIDEO_SPEC.md §1.7, §2.7, §3.7, §4.7): id по именам и загрузка шаблонов. Пока
-- меши не загружены (id пустые) — World/Models/Canyon строит Part-версию. Меши делают scripts/blender/canyon_kit.py
-- (стены) и canyon_plants.py (растения), загрузка — Open Cloud, привязка стен — scripts/canyon_bind.py (манифест
-- canyon_walls.json + canyon_ids.json): id, center (центр габарита меша), цвет и вариант материала вписываются сюда.
-- Стены: кусок 48 вдоль на ПРАВУЮ сторону (+X), начало — ось трассы на верху пола в середине зоны, −Z — вглубь; левая
-- сторона — тот же меш, повёрнутый на 180° вокруг середины зоны (§1.7). Роль меша — цвет из темы (CanyonThemes): Tone1…
-- Tone3 — тона стены, Holes — дыры, Patches — накладки, Layer — верхний слой с подтёками и кочками. Растения (35 загрузок
-- 2026-12-04, canyon_bind.py из canyon_plants.json): модель Blender → роль → меш; начало — центр основания, лицом к −X
-- (правая стена), у левой — поворот 180°; расстановка по зонам — PlantPlaces (как на листе сравнения), построители
-- Part-версии из PlantBricks остаются блоками (их модели — только для листа). Меши ложатся без поворота (Flip).
-- Зависит от AssetService.

local AssetService = game:GetService("AssetService")

-- color — цвет меша (hex, из манифеста Blender), variant — MaterialVariant; без них — цвет роли из темы и общий вариант.
-- height — высота части (растения: часть от COLLIDE_HEIGHT и выше — твёрдая, коробкой).
export type MeshRef = { id: string, center: Vector3, color: string?, variant: string?, height: number? }
-- Место растения в зоне: x поперёк, y от пола зоны, z от входа (0 … −48), turn — поворот вокруг вертикали, градусы.
export type PlantPlace = { model: string, at: Vector3, turn: number }

-- Часть растения ниже этого — декор без столкновений (как цветы и мелкие кубики Part-версии), выше — коробка.
local COLLIDE_HEIGHT = 3

local CanyonMeshes = {}

local function none(): MeshRef
	return { id = "", center = Vector3.zero }
end

-- Стены по зонам: роль → меш (роли и цвета — из манифеста Blender, 19 загрузок 2026-12-03). Пусто — Part-версия.
-- walls:begin (scripts/canyon_bind.py — не править руками)
CanyonMeshes.Walls = {
	[1] = {
		Holes = {
			id = "rbxassetid://75668439519820",
			center = Vector3.new(85.045, 87.31, 1.12),
			color = "1D0200",
			variant = "LegoSquaresDeep",
		},
		Layer = {
			id = "rbxassetid://129827870319689",
			center = Vector3.new(148.3, 99.22, 0),
			color = "076100",
			variant = "LegoSquares",
		},
		Tone1 = {
			id = "rbxassetid://84366283173284",
			center = Vector3.new(148.5, 86.8, 0),
			color = "471C01",
			variant = "LegoSquaresDeep",
		},
		Tone2 = {
			id = "rbxassetid://72582017234748",
			center = Vector3.new(148.5, 86.085, 0),
			color = "2A0B00",
			variant = "LegoSquaresDeep",
		},
	},
	[2] = {
		Edge = {
			id = "rbxassetid://93175462314257",
			center = Vector3.new(148.325, 56.474, 0),
			color = "963600",
			variant = "LegoSquaresDeep",
		},
		Holes = {
			id = "rbxassetid://77413447136976",
			center = Vector3.new(56.046, 50.359, -0.912),
			color = "3C0500",
			variant = "LegoSquaresDeep",
		},
		Sand = {
			id = "rbxassetid://126964216332791",
			center = Vector3.new(40.075, 14.134, 4.844),
			color = "B05510",
			variant = "LegoSquaresDeep",
		},
		ToneA = {
			id = "rbxassetid://88964680584375",
			center = Vector3.new(55.746, 40, 0),
			color = "6A1D00",
			variant = "LegoSquaresDeep",
		},
		ToneB = {
			id = "rbxassetid://111871191375160",
			center = Vector3.new(148.5, 51.95, 0),
			color = "561200",
			variant = "LegoSquaresDeep",
		},
		ToneC = {
			id = "rbxassetid://96840888309118",
			center = Vector3.new(56.571, 51.083, 0),
			color = "430800",
			variant = "LegoSquaresDeep",
		},
	},
	[3] = {
		Dark = {
			id = "rbxassetid://107440950521300",
			center = Vector3.new(148.5, 58.55, 0),
			color = "3A090C",
			variant = "LegoSquaresDeep",
		},
		Holes = {
			id = "rbxassetid://81413990012076",
			center = Vector3.new(59.332, 55.7, 1.333),
			color = "1D0000",
			variant = "LegoSquaresDeep",
		},
		Layer = {
			id = "rbxassetid://136426470789253",
			center = Vector3.new(148.3, 59.983, 0),
			color = "A45494",
			variant = "LegoSquares",
		},
		Light = {
			id = "rbxassetid://71788392895906",
			center = Vector3.new(148.5, 56.35, 0),
			color = "450C10",
			variant = "LegoSquaresDeep",
		},
	},
	[4] = {
		Dark = {
			id = "rbxassetid://134146851748246",
			center = Vector3.new(55.999, 44.335, 0),
			color = "0C001C",
			variant = "LegoSquaresDeep",
		},
		Holes = {
			id = "rbxassetid://91629916509004",
			center = Vector3.new(54.999, 48.335, 0.667),
			color = "040018",
			variant = "LegoSquaresDeep",
		},
		Light = {
			id = "rbxassetid://105496106070026",
			center = Vector3.new(55.999, 53.333, 0),
			color = "220225",
			variant = "LegoSquaresDeep",
		},
		Mid = {
			id = "rbxassetid://129970954152432",
			center = Vector3.new(148.5, 49, 0),
			color = "160025",
			variant = "LegoSquaresDeep",
		},
		Moss = {
			id = "rbxassetid://110424966516289",
			center = Vector3.new(148.35, 52.668, 0),
			color = "172B1B",
			variant = "LegoSquares",
		},
	},
} :: { [number]: { [string]: MeshRef } }
-- walls:end

-- Растения: модель Blender → роль → меш; места по зонам; построители, которые остаются блоками. Пусто — Part-версия.
-- plants:begin (scripts/canyon_bind.py — не править руками)
CanyonMeshes.Plants = {
	BarrelBig = {
		Flower = {
			id = "rbxassetid://132452834024594",
			center = Vector3.new(0, 4.325, 0),
			color = "AE2947",
			variant = "LegoSquares",
			height = 1.038,
		},
		Green = {
			id = "rbxassetid://131371082946219",
			center = Vector3.new(0, 1.903, -0.346),
			color = "265D01",
			variant = "LegoSquares",
			height = 3.806,
		},
		Top = {
			id = "rbxassetid://118215290044228",
			center = Vector3.new(0, 4.671, 0),
			color = "AF6F11",
			variant = "LegoSquares",
			height = 1.73,
		},
	},
	BarrelLedge = {
		Flower = {
			id = "rbxassetid://78325205345276",
			center = Vector3.new(0, 4.498, 0),
			color = "AE2947",
			variant = "LegoSquares",
			height = 0.692,
		},
		Green = {
			id = "rbxassetid://118794909354229",
			center = Vector3.new(0, 2.076, 0),
			color = "265D01",
			variant = "LegoSquares",
			height = 4.152,
		},
		Top = {
			id = "rbxassetid://100091130631489",
			center = Vector3.new(0, 5.19, 0),
			color = "AF6F11",
			variant = "LegoSquares",
			height = 0.692,
		},
	},
	BushBlueFlat = {
		Leaves = {
			id = "rbxassetid://101955137209686",
			center = Vector3.new(0, 2.333, 0),
			color = "363DA9",
			variant = "LegoSquares",
			height = 4.667,
		},
	},
	BushCone = {
		Flowers = {
			id = "rbxassetid://80738037347369",
			center = Vector3.new(0, 4, 0),
			color = "894C21",
			variant = "LegoSquares",
			height = 8,
		},
		Leaves = {
			id = "rbxassetid://118834997802646",
			center = Vector3.new(0, 4.667, 0),
			color = "264225",
			variant = "LegoSquares",
			height = 9.333,
		},
	},
	BushGreen = {
		Leaves = {
			id = "rbxassetid://102736799233179",
			center = Vector3.new(0, 0.666, 0),
			color = "3C941A",
			variant = "LegoSquares",
			height = 1.333,
		},
	},
	BushPink = {
		Leaves = {
			id = "rbxassetid://113032731379768",
			center = Vector3.new(0, 1.666, 0),
			color = "BD3A91",
			variant = "LegoSquares",
			height = 3.333,
		},
	},
	BushPinkA = {
		Flowers = {
			id = "rbxassetid://96937095343073",
			center = Vector3.new(-0.358, 3.575, -0.358),
			color = "B73A69",
			variant = "LegoSquares",
			height = 5.72,
		},
		Leaves = {
			id = "rbxassetid://84381249340899",
			center = Vector3.new(0, 3.575, 0),
			color = "178100",
			variant = "LegoSquares",
			height = 7.15,
		},
	},
	BushPinkB = {
		Flowers = {
			id = "rbxassetid://100154150816954",
			center = Vector3.new(0.715, 3.933, -0.358),
			color = "B73A69",
			variant = "LegoSquares",
			height = 6.435,
		},
		Leaves = {
			id = "rbxassetid://126640772666515",
			center = Vector3.new(0, 3.932, 0),
			color = "178100",
			variant = "LegoSquares",
			height = 7.865,
		},
	},
	BushRound = {
		Leaves = {
			id = "rbxassetid://133984334484938",
			center = Vector3.new(0, 2.667, 0),
			color = "27393A",
			variant = "LegoSquares",
			height = 5.333,
		},
	},
	CactusPost = {
		Green = {
			id = "rbxassetid://114897387745535",
			center = Vector3.new(0.346, 2.249, 0),
			color = "265D01",
			variant = "LegoSquares",
			height = 4.498,
		},
	},
	Daisies = {
		Heads = {
			id = "rbxassetid://91727334743795",
			center = Vector3.new(0, 2.478, -0.179),
			color = "B7BDB5",
			variant = "LegoSquares",
			height = 2.845,
		},
		Stems = {
			id = "rbxassetid://76562209721480",
			center = Vector3.new(0, 1.235, -0.179),
			color = "064200",
			variant = "LegoSquares",
			height = 2.47,
		},
		Yellow = {
			id = "rbxassetid://70817339394089",
			center = Vector3.new(0, 1.413, -0.179),
			color = "9D8A0A",
			variant = "LegoSquares",
			height = 2.115,
		},
	},
	FlowersBlue = {
		Blue = {
			id = "rbxassetid://83516249932479",
			center = Vector3.new(0, 1.385, 0),
			color = "4952BE",
			variant = "LegoSquares",
			height = 2.63,
		},
		Stems = {
			id = "rbxassetid://107124344532838",
			center = Vector3.new(0, 0.685, 0),
			color = "264225",
			variant = "LegoSquares",
			height = 1.37,
		},
	},
	GiantTwins = {
		Cap = {
			id = "rbxassetid://125090150283352",
			center = Vector3.new(0, 19.333, 0),
			color = "BB0135",
			variant = "LegoSquares",
			height = 9.333,
		},
		Squares = {
			id = "rbxassetid://91706838113773",
			center = Vector3.new(0, 19, 0),
			color = "9D6FC4",
			variant = "LegoSquares",
			height = 10,
		},
		Stems = {
			id = "rbxassetid://71563575761069",
			center = Vector3.new(0, 7.333, 0),
			color = "8762C6",
			variant = "LegoSquares",
			height = 14.667,
		},
	},
	GrassTuft = {
		Leaves = {
			id = "rbxassetid://85190401441460",
			center = Vector3.new(0, 0.666, 0),
			color = "1A3016",
			variant = "LegoSquares",
			height = 1.333,
		},
	},
	HugeMushroom = {
		Belts = {
			id = "rbxassetid://95658962227012",
			center = Vector3.new(0, 30, 0),
			color = "523659",
			variant = "LegoSquares",
			height = 41.334,
		},
		Caps = {
			id = "rbxassetid://93362898063314",
			center = Vector3.new(0, 36, 0),
			color = "620000",
			variant = "LegoSquares",
			height = 48,
		},
		Stem = {
			id = "rbxassetid://97590278824677",
			center = Vector3.new(0, 24, 0),
			color = "8762C6",
			variant = "LegoSquares",
			height = 48,
		},
	},
	LedgeOrange = {
		Cap = {
			id = "rbxassetid://77707818287581",
			center = Vector3.new(0, 3.667, 0),
			color = "872E51",
			variant = "LegoSquares",
			height = 2,
		},
		White = {
			id = "rbxassetid://94686527030159",
			center = Vector3.new(0, 1.334, 0),
			color = "864DA7",
			variant = "LegoSquares",
			height = 2.667,
		},
	},
	LedgeRedSpots = {
		Cap = {
			id = "rbxassetid://72165770160219",
			center = Vector3.new(0, 4.334, 0),
			color = "A3074E",
			variant = "LegoSquares",
			height = 3.333,
		},
		White = {
			id = "rbxassetid://138098625132470",
			center = Vector3.new(-0.334, 3, 0.334),
			color = "8149A0",
			variant = "LegoSquares",
			height = 6,
		},
	},
	LedgeRedWhite = {
		Cap = {
			id = "rbxassetid://94029940186704",
			center = Vector3.new(0, 3.667, 0),
			color = "B60D6B",
			variant = "LegoSquares",
			height = 2,
		},
		White = {
			id = "rbxassetid://110425441257097",
			center = Vector3.new(0, 2.333, 0),
			color = "8D56BA",
			variant = "LegoSquares",
			height = 4.667,
		},
	},
	LedgeWhitePink = {
		Cap = {
			id = "rbxassetid://136793923452081",
			center = Vector3.new(0, 6.333, 0),
			color = "692C5D",
			variant = "LegoSquares",
			height = 4.667,
		},
		White = {
			id = "rbxassetid://128524893238311",
			center = Vector3.new(0, 2, 0),
			color = "6D4393",
			variant = "LegoSquares",
			height = 4,
		},
	},
	M1 = {
		Cap = {
			id = "rbxassetid://127659065633434",
			center = Vector3.new(0, 5.333, 0),
			color = "84272B",
			variant = "LegoSquares",
			height = 2.667,
		},
		White = {
			id = "rbxassetid://121424303105186",
			center = Vector3.new(0, 2, 0),
			color = "8762C6",
			variant = "LegoSquares",
			height = 4,
		},
	},
	M2 = {
		Cap = {
			id = "rbxassetid://96928218270834",
			center = Vector3.new(0, 2.5, 0),
			color = "B0002B",
			variant = "LegoSquares",
			height = 1.666,
		},
		Leaves = {
			id = "rbxassetid://82952233268646",
			center = Vector3.new(0.198, 0.167, -0.005),
			color = "1A3016",
			variant = "LegoSquares",
			height = 0.333,
		},
		White = {
			id = "rbxassetid://75797709289363",
			center = Vector3.new(0.166, 1.666, 0),
			color = "8762C6",
			variant = "LegoSquares",
			height = 3.333,
		},
	},
	M3 = {
		Cap = {
			id = "rbxassetid://98605183254914",
			center = Vector3.new(0, 5.333, 0),
			color = "862650",
			variant = "LegoSquares",
			height = 2.667,
		},
		Stem = {
			id = "rbxassetid://115274724140725",
			center = Vector3.new(0, 2, 0),
			color = "5B4F91",
			variant = "LegoSquares",
			height = 4,
		},
		White = {
			id = "rbxassetid://88223268526948",
			center = Vector3.new(0, 4, 0),
			color = "75214E",
			variant = "LegoSquares",
			height = 0,
		},
	},
	M4 = {
		Cap = {
			id = "rbxassetid://96623013355096",
			center = Vector3.new(0, 3, 0),
			color = "B0002B",
			variant = "LegoSquares",
			height = 2,
		},
		White = {
			id = "rbxassetid://118656595006503",
			center = Vector3.new(0, 2, 0),
			color = "8762C6",
			variant = "LegoSquares",
			height = 4,
		},
	},
	MushroomStriped = {
		Red = {
			id = "rbxassetid://123032574090544",
			center = Vector3.new(0, 7, 0),
			color = "B0002B",
			variant = "LegoSquares",
			height = 7.334,
		},
		White = {
			id = "rbxassetid://70832267562603",
			center = Vector3.new(0, 5, 0),
			color = "8762C6",
			variant = "LegoSquares",
			height = 10,
		},
	},
	Palm = {
		Leaves = {
			id = "rbxassetid://103517466070862",
			center = Vector3.new(1.6, 20.135, 0),
			color = "175EA7",
			variant = "LegoSquares",
			height = 4.27,
		},
		TrunkDark = {
			id = "rbxassetid://71022185653847",
			center = Vector3.new(0.745, 9.975, 0),
			color = "201830",
			variant = "LegoSquares",
			height = 19.95,
		},
		TrunkLight = {
			id = "rbxassetid://128752004526734",
			center = Vector3.new(0.851, 10.665, 0),
			color = "3A2C4E",
			variant = "LegoSquares",
			height = 18.67,
		},
	},
	PostLantern = {
		Lantern = {
			id = "rbxassetid://114114341543248",
			center = Vector3.new(0, 3.85, 0),
			color = "1D293F",
			variant = "LegoSquares",
			height = 7.7,
		},
		Red = {
			id = "rbxassetid://137040021850815",
			center = Vector3.new(0, 2.9, 0),
			color = "801306",
			variant = "LegoSquares",
			height = 4.4,
		},
		White = {
			id = "rbxassetid://117910085363871",
			center = Vector3.new(0, 3.185, 0),
			color = "E4E4E4",
			variant = "LegoSquares",
			height = 3.55,
		},
		Window = {
			id = "rbxassetid://132786369630791",
			center = Vector3.new(0, 7.025, 0),
			color = "839823",
			variant = "LegoSquares",
			height = 2.45,
		},
	},
	Rocks = {
		Dark = {
			id = "rbxassetid://116152640972093",
			center = Vector3.new(0.155, 1.55, 0),
			color = "8C5313",
			variant = "LegoSquares",
			height = 1.86,
		},
		Light = {
			id = "rbxassetid://128855601977075",
			center = Vector3.new(0, 1.55, 0),
			color = "B18744",
			variant = "LegoSquares",
			height = 3.1,
		},
	},
	SaguaroLedge = {
		Flower = {
			id = "rbxassetid://137932841245315",
			center = Vector3.new(0, 15.296, 0),
			color = "AE2947",
			variant = "LegoSquares",
			height = 0.792,
		},
		Green = {
			id = "rbxassetid://118013514386871",
			center = Vector3.new(0, 7.439, -0.001),
			color = "265D01",
			variant = "LegoSquares",
			height = 14.878,
		},
		Spines = {
			id = "rbxassetid://122324288965524",
			center = Vector3.new(0.026, 7.491, -0.009),
			color = "E8E2C8",
			variant = "LegoSquares",
			height = 11.478,
		},
	},
	SaguaroSmall = {
		Flower = {
			id = "rbxassetid://116687538829890",
			center = Vector3.new(0, 9.596, 0),
			color = "AE2947",
			variant = "LegoSquares",
			height = 0.792,
		},
		Green = {
			id = "rbxassetid://117004858608240",
			center = Vector3.new(0, 4.6, 0),
			color = "265D01",
			variant = "LegoSquares",
			height = 9.2,
		},
		Spines = {
			id = "rbxassetid://131539124354089",
			center = Vector3.new(-0.002, 4.495, 0.008),
			color = "E8E2C8",
			variant = "LegoSquares",
			height = 7.735,
		},
	},
	SaguaroWall = {
		Flower = {
			id = "rbxassetid://90941869603581",
			center = Vector3.new(-0.001, 13.696, 0.007),
			color = "AE2947",
			variant = "LegoSquares",
			height = 0.792,
		},
		Green = {
			id = "rbxassetid://113256885068005",
			center = Vector3.new(0, 6.65, 0.003),
			color = "265D01",
			variant = "LegoSquares",
			height = 13.3,
		},
		Spines = {
			id = "rbxassetid://83688033789694",
			center = Vector3.new(-0.003, 6.426, 0.021),
			color = "E8E2C8",
			variant = "LegoSquares",
			height = 11.623,
		},
	},
	TreeCloudHigh = {
		Crown = {
			id = "rbxassetid://102175525779189",
			center = Vector3.new(-4.002, 18, 0),
			color = "BD3A91",
			variant = "LegoSquares",
			height = 12,
		},
		Trunk = {
			id = "rbxassetid://109904008491640",
			center = Vector3.new(-0.001, 6.667, -0.001),
			color = "2F0913",
			variant = "LegoSquares",
			height = 13.333,
		},
	},
	TreeCloudLow = {
		Crown = {
			id = "rbxassetid://110051561418920",
			center = Vector3.new(-4.668, 11.333, 0.667),
			color = "BD3A91",
			variant = "LegoSquares",
			height = 12,
		},
		Trunk = {
			id = "rbxassetid://134383752299777",
			center = Vector3.new(-0.001, 3.25, -0.001),
			color = "2F0913",
			variant = "LegoSquares",
			height = 6.5,
		},
	},
	TreeDisc = {
		Crown = {
			id = "rbxassetid://126221241205469",
			center = Vector3.new(0, 15.01, 0),
			color = "0C7500",
			variant = "LegoSquares",
			height = 10.02,
		},
		Groove = {
			id = "rbxassetid://123778708476684",
			center = Vector3.new(0, 5.005, 0),
			color = "220100",
			variant = "LegoSquares",
			height = 7.15,
		},
		Ridge = {
			id = "rbxassetid://121358018139292",
			center = Vector3.new(0, 5, 0),
			color = "4A0E00",
			variant = "LegoSquares",
			height = 10,
		},
	},
	TreePagoda = {
		Crown = {
			id = "rbxassetid://94323461281005",
			center = Vector3.new(0, 16, 0),
			color = "BD3A91",
			variant = "LegoSquares",
			height = 29.334,
		},
		Trunk = {
			id = "rbxassetid://95296867886767",
			center = Vector3.new(-0.001, 0.666, -0.001),
			color = "2F0913",
			variant = "LegoSquares",
			height = 1.333,
		},
	},
	TreeTwoCrowns = {
		Crown = {
			id = "rbxassetid://103550110204645",
			center = Vector3.new(0, 15.333, 0),
			color = "1F7356",
			variant = "LegoSquares",
			height = 12,
		},
		Trunk = {
			id = "rbxassetid://82519948868055",
			center = Vector3.new(-0.001, 5.5, -0.001),
			color = "2B1530",
			variant = "LegoSquares",
			height = 11,
		},
	},
} :: { [string]: { [string]: MeshRef } }

CanyonMeshes.PlantPlaces = {
	[1] = {
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -5), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -43), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -15), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -33), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -25), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -23), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -35), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -13), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -45), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -3), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(47.5, 40, -10), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-47.5, 40, -38), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(47.5, 40, -22), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-47.5, 40, -26), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(47.5, 40, -34), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-47.5, 40, -14), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(47.5, 40, -46), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-47.5, 40, -2), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(61, 75.7, -4), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-61, 75.7, -44), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(61, 75.7, -16), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-61, 75.7, -32), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(61, 75.7, -28), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-61, 75.7, -20), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(61, 75.7, -40), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-61, 75.7, -8), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(134, 179.4, -8), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-134, 179.4, -40), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(134, 179.4, -24), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-134, 179.4, -24), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(134, 179.4, -40), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-134, 179.4, -8), turn = 180 },
		{ model = "BushPinkA", at = Vector3.new(35, 0, -20), turn = 0 },
		{ model = "BushPinkA", at = Vector3.new(-35, 0, -28), turn = 180 },
		{ model = "BushPinkB", at = Vector3.new(34.5, 0, -41), turn = 0 },
		{ model = "BushPinkB", at = Vector3.new(-34.5, 0, -7), turn = 180 },
		{ model = "Daisies", at = Vector3.new(33.5, 0, -11), turn = 0 },
		{ model = "Daisies", at = Vector3.new(-33.5, 0, -37), turn = 180 },
		{ model = "Daisies", at = Vector3.new(33, 0, -29.5), turn = 0 },
		{ model = "Daisies", at = Vector3.new(-33, 0, -18.5), turn = 180 },
		{ model = "PostLantern", at = Vector3.new(31.4, 0, -7), turn = 0 },
		{ model = "PostLantern", at = Vector3.new(-31.4, 0, -41), turn = 180 },
		{ model = "PostLantern", at = Vector3.new(31.4, 0, -40.6), turn = 0 },
		{ model = "PostLantern", at = Vector3.new(-31.4, 0, -7.4), turn = 180 },
	},
	[2] = {
		{ model = "BarrelBig", at = Vector3.new(31, 10.3, -15), turn = 0 },
		{ model = "SaguaroWall", at = Vector3.new(38, 0, -31), turn = 0 },
		{ model = "SaguaroLedge", at = Vector3.new(44.2, 40, -12), turn = 0 },
		{ model = "BarrelLedge", at = Vector3.new(44, 40, -37), turn = 0 },
		{ model = "SaguaroSmall", at = Vector3.new(30.5, 0, -44), turn = 0 },
		{ model = "Rocks", at = Vector3.new(29, 0, -26), turn = 0 },
		{ model = "Rocks", at = Vector3.new(30.5, 0, -3), turn = 0 },
		{ model = "CactusPost", at = Vector3.new(33, 0, -38), turn = 0 },
		{ model = "SaguaroSmall", at = Vector3.new(75, 108, -22), turn = 0 },
		{ model = "BarrelLedge", at = Vector3.new(-30, 5.7, -30), turn = 180 },
		{ model = "SaguaroWall", at = Vector3.new(-38, 0, -10), turn = 180 },
		{ model = "SaguaroLedge", at = Vector3.new(-44.2, 40, -38), turn = 180 },
		{ model = "Rocks", at = Vector3.new(-29, 0, -20), turn = 180 },
		{ model = "Rocks", at = Vector3.new(-30, 0, -44), turn = 180 },
		{ model = "CactusPost", at = Vector3.new(-34, 0, -6), turn = 180 },
	},
	[3] = {
		{ model = "TreeCloudHigh", at = Vector3.new(38.4, 0, -24), turn = 0 },
		{ model = "TreeCloudLow", at = Vector3.new(-38.4, 0, -20), turn = 180 },
		{ model = "TreePagoda", at = Vector3.new(45, 39.3, -10), turn = 0 },
		{ model = "TreePagoda", at = Vector3.new(63.5, 78.7, -36), turn = 0 },
		{ model = "TreePagoda", at = Vector3.new(82, 117.3, -18), turn = 0 },
		{ model = "TreePagoda", at = Vector3.new(-45, 39.3, -38), turn = 180 },
		{ model = "TreePagoda", at = Vector3.new(-82, 117.3, -30), turn = 180 },
		{ model = "BushPink", at = Vector3.new(33.3, 0, -40), turn = 0 },
		{ model = "BushGreen", at = Vector3.new(37, 0, -8), turn = 0 },
		{ model = "BushPink", at = Vector3.new(-33.3, 0, -6), turn = 180 },
		{ model = "BushGreen", at = Vector3.new(-37, 0, -42), turn = 180 },
	},
	[4] = {
		{ model = "M1", at = Vector3.new(-36.5, 0, -2), turn = 180 },
		{ model = "M2", at = Vector3.new(-37, 0, -12), turn = 180 },
		{ model = "BushCone", at = Vector3.new(-34.5, 0, -17.6), turn = 180 },
		{ model = "FlowersBlue", at = Vector3.new(-37, 0, -27.7), turn = 180 },
		{ model = "GiantTwins", at = Vector3.new(-33, 0, -34.6), turn = 180 },
		{ model = "BushRound", at = Vector3.new(-36, 0, -41.2), turn = 180 },
		{ model = "M3", at = Vector3.new(-37, 0, -45.1), turn = 180 },
		{ model = "LedgeRedSpots", at = Vector3.new(-43.5, 37.33, -9), turn = 180 },
		{ model = "LedgeOrange", at = Vector3.new(-43, 37.33, -17.5), turn = 180 },
		{ model = "LedgeRedWhite", at = Vector3.new(-43, 37.33, -44), turn = 180 },
		{ model = "LedgeWhitePink", at = Vector3.new(-58.5, 70.67, -13), turn = 180 },
		{ model = "HugeMushroom", at = Vector3.new(35.5, 0, -36), turn = 0 },
		{ model = "M2", at = Vector3.new(30, 0, -27), turn = 0 },
		{ model = "FlowersBlue", at = Vector3.new(33, 0, -46), turn = 0 },
		{ model = "BushRound", at = Vector3.new(29.5, 0, -44), turn = 0 },
	},
} :: { [number]: { PlantPlace } }

CanyonMeshes.PlantBricks = {
	[2] = { Mesa = true },
} :: { [number]: { [string]: boolean } }
-- plants:end

-- Поправка поворота меша. Экспорт canyon_kit.py уже в осях Roblox: загрузка Open Cloud (2026-12-03) кладёт меш как в
-- манифесте, без поворота 180° (с поворотом стена смотрела в трассу обратной стороной — проверено в Studio).
CanyonMeshes.Flip = CFrame.identity

local function ready(set: { [string]: MeshRef }?): boolean
	if not set or next(set) == nil then
		return false
	end
	for _, ref in set do
		if ref.id == "" then
			return false
		end
	end
	return true
end

-- Все меши стен зоны заданы (тогда — меши и невидимые бруски столкновений).
function CanyonMeshes.WallsReady(index: number): boolean
	return ready(CanyonMeshes.Walls[index])
end

function CanyonMeshes.PlantReady(model: string): boolean
	return ready(CanyonMeshes.Plants[model])
end

-- У зоны есть расстановка мешей и все её модели заданы (тогда растения — меши, кроме PlantBricks).
function CanyonMeshes.PlantsReady(index: number): boolean
	local places = CanyonMeshes.PlantPlaces[index]
	if not places or #places == 0 then
		return false
	end
	for _, place in places do
		if not CanyonMeshes.PlantReady(place.model) then
			return false
		end
	end
	return true
end

local templates: { [string]: MeshPart | false } = {}

-- Шаблон MeshPart по id (грузится один раз; ждёт загрузки). nil — не загрузился (тогда деталь пропускается).
function CanyonMeshes.Template(id: string): MeshPart?
	if id == "" then
		return nil
	end
	local cached = templates[id]
	if cached ~= nil then
		return cached or nil
	end
	local ok, part = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromUri(id), {
			CollisionFidelity = Enum.CollisionFidelity.Box,
			RenderFidelity = Enum.RenderFidelity.Automatic,
		})
	end)
	if not ok or not part then
		warn("CanyonMeshes: меш не загрузился", id, part)
		templates[id] = false
		return nil
	end
	templates[id] = part
	return part
end

-- Загрузить шаблоны всех мешей стен и растений разом (параллельно): по одному постройка карты ждала бы каждую
-- загрузку подряд (19 мешей — ~13 с вместо ~1).
function CanyonMeshes.Preload()
	local ids: { [string]: true } = {}
	for _, set in CanyonMeshes.Walls do
		for _, ref in set do
			if ref.id ~= "" then
				ids[ref.id] = true
			end
		end
	end
	for _, set in CanyonMeshes.Plants do
		for _, ref in set do
			if ref.id ~= "" then
				ids[ref.id] = true
			end
		end
	end
	local missing = {}
	for id in ids do
		if templates[id] == nil then
			table.insert(missing, id)
		end
	end
	local left = #missing
	if left == 0 then
		return
	end
	local waiting: thread? = nil
	for _, id in missing do
		task.spawn(function()
			CanyonMeshes.Template(id)
			left -= 1
			if left == 0 and waiting then
				task.spawn(waiting)
			end
		end)
	end
	if left > 0 then
		waiting = coroutine.running()
		coroutine.yield()
	end
end

-- Копии мешей набора в мир: frame — начало координат набора, colors — цвет по роли. solid — части от COLLIDE_HEIGHT
-- твёрдые (растения); без него всё без столкновений (у стен — свои невидимые бруски).
function CanyonMeshes.Place(
	set: { [string]: MeshRef },
	frame: CFrame,
	colors: { [string]: Color3 },
	variant: string?,
	parent: Instance,
	solid: boolean?
)
	for role, ref in set do
		local template = CanyonMeshes.Template(ref.id)
		if template then
			local part = template:Clone()
			part.Name = role
			part.Anchored = true
			part.CanCollide = solid == true and (ref.height or 0) >= COLLIDE_HEIGHT
			part.CanQuery = part.CanCollide
			part.CanTouch = false
			part.CFrame = frame * CFrame.new(ref.center) * CanyonMeshes.Flip
			part.Color = if ref.color then Color3.fromHex(ref.color) else colors[role] or part.Color
			part.Material = Enum.Material.Plastic
			local v = ref.variant or variant
			if v then
				part.MaterialVariant = v
			end
			part.Parent = parent
		end
	end
end

return CanyonMeshes
