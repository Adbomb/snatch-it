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
-- Куски зон 5–12 (D88 п.2): Pieces — зона → кусок 0…2 → меш на цвет (scripts/blender/canyon_pieces.py из брусков
-- Part-версии, обе стороны трассы, растения и трава вместе); начало — ось трассы на верху пола в середине куска, без
-- поворота. PieceCollide — невидимые коробки столкновений растений куска (стены — бруски столкновений Canyon).
-- Зависит от AssetService.

local AssetService = game:GetService("AssetService")

-- color — цвет меша (hex, из манифеста Blender), variant — MaterialVariant; без них — цвет роли из темы и общий вариант.
-- height — высота части (растения: часть от COLLIDE_HEIGHT и выше — твёрдая, коробкой).
export type MeshRef = {
	id: string,
	center: Vector3,
	color: string?,
	variant: string?,
	height: number?,
	material: string?, -- Enum.Material (иначе Plastic)
}
-- Коробка столкновений в координатах куска.
export type Box = { center: Vector3, size: Vector3 }
-- Место растения в зоне: x поперёк, y от пола зоны, z от входа (0 … −48), turn — поворот вокруг вертикали, градусы,
-- scale — масштаб меша от основания (разные размеры одной модели, зона 4).
export type PlantPlace = { model: string, at: Vector3, turn: number, scale: number? }

-- Часть растения ниже этого — декор без столкновений (как цветы и мелкие кубики Part-версии), выше — коробка.
local COLLIDE_HEIGHT = 3

local CanyonMeshes = {}

local function none(): MeshRef
	return { id = "", center = Vector3.zero }
end

-- Стены по зонам: роль → меш (роли и цвета — из манифеста Blender, 19 загрузок 2026-12-03). Пусто — Part-версия.
-- WallPieces — куски 1 и 2 зон 1–4 (D88 п.2, 38 загрузок 2026-12-05): своя раскладка подтёков, дыр и пятен; кусок 0 — Walls.
-- walls:begin (scripts/canyon_bind.py — не править руками)
CanyonMeshes.Walls = {
	[1] = {
		Holes = {
			id = "rbxassetid://80648659218088",
			center = Vector3.new(85.045, 86.995, 1.12),
			color = "1D0200",
			variant = "LegoSquaresDeep",
		},
		Layer = {
			id = "rbxassetid://74403860036610",
			center = Vector3.new(148.3, 93.7, 0),
			color = "1F8A05",
			variant = "LegoSquares",
		},
		Tone1 = {
			id = "rbxassetid://105176349874367",
			center = Vector3.new(148.5, 87, 0),
			color = "471C01",
			variant = "LegoSquaresDeep",
		},
		Tone2 = {
			id = "rbxassetid://101951586224895",
			center = Vector3.new(148.5, 86.285, 0),
			color = "2A0B00",
			variant = "LegoSquaresDeep",
		},
	},
	[2] = {
		Edge = {
			id = "rbxassetid://84949092609207",
			center = Vector3.new(148.154, 56.466, 0),
			color = "640D00",
			variant = "LegoSquares",
		},
		Holes = {
			id = "rbxassetid://81562738187906",
			center = Vector3.new(41.567, 18.33, 0.818),
			color = "240200",
			variant = "LegoSquares",
		},
		Sand = {
			id = "rbxassetid://132940920156159",
			center = Vector3.new(41.071, 19.714, -10.6),
			color = "B05510",
			variant = "LegoSquares",
		},
		ToneA = {
			id = "rbxassetid://125830202731682",
			center = Vector3.new(55.921, 40, 0),
			color = "5B0E00",
			variant = "LegoSquares",
		},
		ToneB = {
			id = "rbxassetid://127946362149190",
			center = Vector3.new(148.675, 51.604, 0),
			color = "540B00",
			variant = "LegoSquares",
		},
		ToneC = {
			id = "rbxassetid://106537136649262",
			center = Vector3.new(148.5, 56.108, 0),
			color = "470700",
			variant = "LegoSquares",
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
			color = "16AA00",
			variant = "LegoSquares",
		},
	},
} :: { [number]: { [string]: MeshRef } }

CanyonMeshes.WallPieces = {
	[1] = {
		[1] = {
			Holes = {
				id = "rbxassetid://112291184073221",
				center = Vector3.new(85.045, 86.995, 1.12),
				color = "1D0200",
				variant = "LegoSquaresDeep",
			},
			Layer = {
				id = "rbxassetid://71558721149150",
				center = Vector3.new(148.3, 100.135, 0),
				color = "1F8A05",
				variant = "LegoSquares",
			},
			Tone1 = {
				id = "rbxassetid://120212794424399",
				center = Vector3.new(148.5, 87, 0),
				color = "471C01",
				variant = "LegoSquaresDeep",
			},
			Tone2 = {
				id = "rbxassetid://124713952382060",
				center = Vector3.new(148.5, 86.285, 0),
				color = "2A0B00",
				variant = "LegoSquaresDeep",
			},
		},
		[2] = {
			Holes = {
				id = "rbxassetid://124616666375335",
				center = Vector3.new(85.045, 86.995, 1.12),
				color = "1D0200",
				variant = "LegoSquaresDeep",
			},
			Layer = {
				id = "rbxassetid://72691607196128",
				center = Vector3.new(148.3, 95.845, 0),
				color = "1F8A05",
				variant = "LegoSquares",
			},
			Tone1 = {
				id = "rbxassetid://75910784333062",
				center = Vector3.new(148.5, 87, 0),
				color = "471C01",
				variant = "LegoSquaresDeep",
			},
			Tone2 = {
				id = "rbxassetid://122919201951589",
				center = Vector3.new(148.5, 86.285, 0),
				color = "2A0B00",
				variant = "LegoSquaresDeep",
			},
		},
	},
	[2] = {
		[1] = {
			Edge = {
				id = "rbxassetid://120401311768218",
				center = Vector3.new(148.154, 56.466, 0),
				color = "640D00",
				variant = "LegoSquares",
			},
			Holes = {
				id = "rbxassetid://113284033086983",
				center = Vector3.new(41.567, 17.638, 1.164),
				color = "240200",
				variant = "LegoSquares",
			},
			Sand = {
				id = "rbxassetid://107142410889169",
				center = Vector3.new(41.071, 17.984, 15.35),
				color = "B05510",
				variant = "LegoSquares",
			},
			ToneA = {
				id = "rbxassetid://92779150463474",
				center = Vector3.new(55.921, 40, 0),
				color = "5B0E00",
				variant = "LegoSquares",
			},
			ToneB = {
				id = "rbxassetid://137098394832235",
				center = Vector3.new(148.675, 51.604, 0),
				color = "540B00",
				variant = "LegoSquares",
			},
			ToneC = {
				id = "rbxassetid://74935485695670",
				center = Vector3.new(148.5, 56.108, 0),
				color = "470700",
				variant = "LegoSquares",
			},
		},
		[2] = {
			Edge = {
				id = "rbxassetid://118536238033535",
				center = Vector3.new(148.154, 56.466, 0),
				color = "640D00",
				variant = "LegoSquares",
			},
			Holes = {
				id = "rbxassetid://128389053304345",
				center = Vector3.new(41.567, 17.638, 0.818),
				color = "240200",
				variant = "LegoSquares",
			},
			Sand = {
				id = "rbxassetid://89028226244772",
				center = Vector3.new(41.596, 34.584, 8.084),
				color = "B05510",
				variant = "LegoSquares",
			},
			ToneA = {
				id = "rbxassetid://82089381252278",
				center = Vector3.new(55.921, 40, 0),
				color = "5B0E00",
				variant = "LegoSquares",
			},
			ToneB = {
				id = "rbxassetid://104422478257085",
				center = Vector3.new(148.675, 51.604, 0),
				color = "540B00",
				variant = "LegoSquares",
			},
			ToneC = {
				id = "rbxassetid://70555504973676",
				center = Vector3.new(148.5, 56.108, 0),
				color = "470700",
				variant = "LegoSquares",
			},
		},
	},
	[3] = {
		[1] = {
			Dark = {
				id = "rbxassetid://106473344775556",
				center = Vector3.new(148.5, 58.55, 0),
				color = "3A090C",
				variant = "LegoSquaresDeep",
			},
			Holes = {
				id = "rbxassetid://127052937074381",
				center = Vector3.new(59.332, 55.7, 0.667),
				color = "1D0000",
				variant = "LegoSquaresDeep",
			},
			Layer = {
				id = "rbxassetid://112147541679026",
				center = Vector3.new(148.3, 61.65, 0),
				color = "A45494",
				variant = "LegoSquares",
			},
			Light = {
				id = "rbxassetid://111556308817983",
				center = Vector3.new(148.5, 56.35, 0),
				color = "450C10",
				variant = "LegoSquaresDeep",
			},
		},
		[2] = {
			Dark = {
				id = "rbxassetid://73721854036749",
				center = Vector3.new(148.5, 58.55, 0),
				color = "3A090C",
				variant = "LegoSquaresDeep",
			},
			Holes = {
				id = "rbxassetid://108523155247398",
				center = Vector3.new(59.332, 55.7, 0.667),
				color = "1D0000",
				variant = "LegoSquaresDeep",
			},
			Layer = {
				id = "rbxassetid://112722154760769",
				center = Vector3.new(148.3, 60.983, 0),
				color = "A45494",
				variant = "LegoSquares",
			},
			Light = {
				id = "rbxassetid://132034531007502",
				center = Vector3.new(148.5, 56.35, 0),
				color = "450C10",
				variant = "LegoSquaresDeep",
			},
		},
	},
	[4] = {
		[1] = {
			Dark = {
				id = "rbxassetid://95805841201215",
				center = Vector3.new(55.999, 44.335, 0),
				color = "0C001C",
				variant = "LegoSquaresDeep",
			},
			Holes = {
				id = "rbxassetid://119118369186072",
				center = Vector3.new(54.999, 47.668, 0.333),
				color = "040018",
				variant = "LegoSquaresDeep",
			},
			Light = {
				id = "rbxassetid://100982409388705",
				center = Vector3.new(55.999, 53.333, 0),
				color = "220225",
				variant = "LegoSquaresDeep",
			},
			Mid = {
				id = "rbxassetid://105894533146023",
				center = Vector3.new(148.5, 49, 0),
				color = "160025",
				variant = "LegoSquaresDeep",
			},
			Moss = {
				id = "rbxassetid://118008587071270",
				center = Vector3.new(148.35, 52.001, 0),
				color = "16AA00",
				variant = "LegoSquares",
			},
		},
		[2] = {
			Dark = {
				id = "rbxassetid://125077860830745",
				center = Vector3.new(55.999, 44.335, 0),
				color = "0C001C",
				variant = "LegoSquaresDeep",
			},
			Holes = {
				id = "rbxassetid://127832020477558",
				center = Vector3.new(54.999, 47.335, 0.333),
				color = "040018",
				variant = "LegoSquaresDeep",
			},
			Light = {
				id = "rbxassetid://87264748563627",
				center = Vector3.new(55.999, 53.333, 0),
				color = "220225",
				variant = "LegoSquaresDeep",
			},
			Mid = {
				id = "rbxassetid://88295327748250",
				center = Vector3.new(148.5, 49, 0),
				color = "160025",
				variant = "LegoSquaresDeep",
			},
			Moss = {
				id = "rbxassetid://115448774753066",
				center = Vector3.new(148.35, 52.001, 0),
				color = "16AA00",
				variant = "LegoSquares",
			},
		},
	},
} :: { [number]: { [number]: { [string]: MeshRef } } }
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
			color = "EA51B6",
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
			color = "3A9A05",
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
			color = "3A9A05",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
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
			color = "E6DCF0",
			variant = "LegoSquares",
			height = 4,
		},
		White = {
			id = "rbxassetid://88223268526948",
			center = Vector3.new(0, 4, 0),
			color = "E6DCF0",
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
			id = "rbxassetid://98122773447393",
			center = Vector3.new(-2.6, 18, 0.5),
			color = "F267CB",
			variant = "LegoSquares",
			height = 12,
		},
		Trunk = {
			id = "rbxassetid://98553369670916",
			center = Vector3.new(0, 6, 0),
			color = "2F0913",
			variant = "LegoSquares",
			height = 12,
		},
	},
	TreeCloudLow = {
		Crown = {
			id = "rbxassetid://85903119683032",
			center = Vector3.new(-4.1, 11.5, 0),
			color = "F267CB",
			variant = "LegoSquares",
			height = 13,
		},
		Trunk = {
			id = "rbxassetid://138138829441227",
			center = Vector3.new(0, 3.5, 0),
			color = "2F0913",
			variant = "LegoSquares",
			height = 7,
		},
	},
	TreeDisc = {
		Crown = {
			id = "rbxassetid://131267704221740",
			center = Vector3.new(0, 14.3, 0),
			color = "2A9006",
			variant = "LegoSquares",
			height = 10.01,
		},
		Groove = {
			id = "rbxassetid://123778708476684",
			center = Vector3.new(0, 5.005, 0),
			color = "220100",
			variant = "LegoSquares",
			height = 7.15,
		},
		Ridge = {
			id = "rbxassetid://78223170916171",
			center = Vector3.new(0, 5.005, 0),
			color = "4A0E00",
			variant = "LegoSquares",
			height = 10.01,
		},
	},
	TreePagoda = {
		Crown = {
			id = "rbxassetid://87941279149411",
			center = Vector3.new(-0.55, 13.75, 0.55),
			color = "F267CB",
			variant = "LegoSquares",
			height = 20.9,
		},
		Trunk = {
			id = "rbxassetid://104032672477855",
			center = Vector3.new(0, 1.65, 0),
			color = "2F0913",
			variant = "LegoSquares",
			height = 3.3,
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
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -6), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -42), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -18), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -30), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -30), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -18), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(36.5, 0, -42), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-36.5, 0, -6), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(47.5, 40, -14), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-47.5, 40, -34), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(61, 75.7, -8), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-61, 75.7, -40), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(61, 75.7, -32), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-61, 75.7, -16), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(134, 179.4, -12), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-134, 179.4, -36), turn = 180 },
		{ model = "TreeDisc", at = Vector3.new(134, 179.4, -36), turn = 0 },
		{ model = "TreeDisc", at = Vector3.new(-134, 179.4, -12), turn = 180 },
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
		{ model = "M1", at = Vector3.new(-36.5, 0, -2), turn = 180, scale = 1.3 },
		{ model = "M2", at = Vector3.new(-37, 0, -12), turn = 180 },
		{ model = "BushCone", at = Vector3.new(-34.5, 0, -17.6), turn = 180 },
		{ model = "FlowersBlue", at = Vector3.new(-37, 0, -27.7), turn = 180 },
		{ model = "GiantTwins", at = Vector3.new(-33, 0, -34.6), turn = 180 },
		{ model = "BushRound", at = Vector3.new(-36, 0, -41.2), turn = 180 },
		{ model = "M3", at = Vector3.new(-37, 0, -45.1), turn = 180, scale = 0.7 },
		{ model = "LedgeRedSpots", at = Vector3.new(-43.5, 37.33, -9), turn = 180 },
		{ model = "LedgeOrange", at = Vector3.new(-43, 37.33, -17.5), turn = 180 },
		{ model = "LedgeRedWhite", at = Vector3.new(-43, 37.33, -44), turn = 180 },
		{ model = "LedgeWhitePink", at = Vector3.new(-58.5, 70.67, -13), turn = 180 },
		{ model = "HugeMushroom", at = Vector3.new(35.5, 0, -36), turn = 0 },
		{ model = "M2", at = Vector3.new(30, 0, -27), turn = 0 },
		{ model = "FlowersBlue", at = Vector3.new(33, 0, -46), turn = 0 },
		{ model = "BushRound", at = Vector3.new(29.5, 0, -44), turn = 0 },
		{ model = "M2", at = Vector3.new(36.5, 0, -8), turn = 0, scale = 0.6 },
		{ model = "M1", at = Vector3.new(36, 0, -17), turn = 0, scale = 0.8 },
		{ model = "Palm", at = Vector3.new(-60, 70.67, -30), turn = 180 },
		{ model = "Palm", at = Vector3.new(-76, 102.7, -8), turn = 180 },
		{ model = "Palm", at = Vector3.new(-76, 102.7, -40), turn = 180 },
		{ model = "Palm", at = Vector3.new(60, 70.67, -40), turn = 0 },
		{ model = "Palm", at = Vector3.new(76, 102.7, -20), turn = 0 },
		{ model = "M2", at = Vector3.new(-37.5, 0, -8.5), turn = 180, scale = 0.6 },
		{ model = "M2", at = Vector3.new(-28, 0, -24), turn = 180, scale = 0.5 },
		{ model = "M2", at = Vector3.new(-28, 0, -31), turn = 180, scale = 0.7 },
	},
} :: { [number]: { PlantPlace } }

CanyonMeshes.PlantBricks = {
	[2] = { Mesa = true },
} :: { [number]: { [string]: boolean } }
-- plants:end

-- Куски зон 5–12 (D88 п.2): меши по цветам и коробки столкновений растений. Пустой id — меш не загружен (Part-версия).
-- pieces:begin (scripts/canyon_bind.py — не править руками)
CanyonMeshes.Pieces = {
	[5] = {
		[0] = {
			D_140000 = {
				id = "rbxassetid://97804870553265",
				center = Vector3.new(0, 37.4, 0),
				color = "140000",
				variant = "LegoSquaresDeep",
			},
			D_1B0000 = {
				id = "rbxassetid://93337836645551",
				center = Vector3.new(0, 47.6, 0),
				color = "1B0000",
				variant = "LegoSquaresDeep",
			},
			D_2C0001 = {
				id = "rbxassetid://124814212558964",
				center = Vector3.new(0, 66.05, 0.05),
				color = "2C0001",
				variant = "LegoSquaresDeep",
			},
			D_42040A = {
				id = "rbxassetid://92272044033551",
				center = Vector3.new(0, 33.1, 0),
				color = "42040A",
				variant = "LegoSquaresDeep",
			},
			P_0E61B4 = {
				id = "rbxassetid://128816522453389",
				center = Vector3.new(0.003, 1.083, 5.997),
				color = "0E61B4",
			},
			P_1E7BE0 = { id = "rbxassetid://95062711037562", center = Vector3.new(-36, 4.35, 22), color = "1E7BE0" },
			P_2E8B1E = {
				id = "rbxassetid://73942524189740",
				center = Vector3.new(0.301, 7.825, -3.051),
				color = "2E8B1E",
			},
			P_2F7FD9 = { id = "rbxassetid://102695398459893", center = Vector3.new(-36.3, 2.2, 4), color = "2F7FD9" },
			P_2FB04A = { id = "rbxassetid://113184756196217", center = Vector3.new(-48, 44.75, 6), color = "2FB04A" },
			P_3FC4C9 = {
				id = "rbxassetid://104538778935724",
				center = Vector3.new(-6.811, 54.568, -0.197),
				color = "3FC4C9",
			},
			P_89357E = {
				id = "rbxassetid://91384068561939",
				center = Vector3.new(-0.11, 62.34, 0.322),
				color = "89357E",
			},
			P_A0032E = { id = "rbxassetid://105429667555540", center = Vector3.new(0, 5.442, 0), color = "A0032E" },
			P_A14394 = { id = "rbxassetid://125277610430056", center = Vector3.new(0, 84.15, 0.125), color = "A14394" },
			P_B78400 = {
				id = "rbxassetid://82136266345947",
				center = Vector3.new(-0.039, 1.054, -8.042),
				color = "B78400",
			},
			P_C737A7 = {
				id = "rbxassetid://103587678209853",
				center = Vector3.new(1.127, 2.34, -3.877),
				color = "C737A7",
			},
			P_C794C7 = {
				id = "rbxassetid://128723577229736",
				center = Vector3.new(1.225, 5.497, -3.975),
				color = "C794C7",
			},
			P_E25AC8 = {
				id = "rbxassetid://133964689275005",
				center = Vector3.new(-6.774, 53.768, -0.949),
				color = "E25AC8",
			},
			P_E8A6D8 = { id = "rbxassetid://85702703572644", center = Vector3.new(0, 70.05, 2.15), color = "E8A6D8" },
			P_F0E6EE = { id = "rbxassetid://137999614600554", center = Vector3.new(0, 5.25, 0), color = "F0E6EE" },
			P_F2C200 = { id = "rbxassetid://87650967487394", center = Vector3.new(-45, 43.4, -10), color = "F2C200" },
			P_F4E9F2 = {
				id = "rbxassetid://119102704307212",
				center = Vector3.new(-6.907, 47.6, -0.09),
				color = "F4E9F2",
			},
			P_FFFFFF = { id = "rbxassetid://137318904004403", center = Vector3.new(0, 70.07, 2.15), color = "FFFFFF" },
		},
		[1] = {
			D_140000 = {
				id = "rbxassetid://97804870553265",
				center = Vector3.new(0, 37.4, 0),
				color = "140000",
				variant = "LegoSquaresDeep",
			},
			D_1B0000 = {
				id = "rbxassetid://88460916416718",
				center = Vector3.new(0, 47.6, 0),
				color = "1B0000",
				variant = "LegoSquaresDeep",
			},
			D_2C0001 = {
				id = "rbxassetid://122472427817955",
				center = Vector3.new(0, 66.05, 0),
				color = "2C0001",
				variant = "LegoSquaresDeep",
			},
			D_42040A = {
				id = "rbxassetid://118471837328591",
				center = Vector3.new(0, 33.1, 0),
				color = "42040A",
				variant = "LegoSquaresDeep",
			},
			P_0E61B4 = {
				id = "rbxassetid://130900974693850",
				center = Vector3.new(-0.003, 1.083, 5.997),
				color = "0E61B4",
			},
			P_1E7BE0 = { id = "rbxassetid://95062711037562", center = Vector3.new(36, 4.35, 22), color = "1E7BE0" },
			P_2E8B1E = {
				id = "rbxassetid://105500522459022",
				center = Vector3.new(-0.301, 7.825, -3.051),
				color = "2E8B1E",
			},
			P_2F7FD9 = { id = "rbxassetid://102695398459893", center = Vector3.new(36.3, 2.2, 4), color = "2F7FD9" },
			P_2FB04A = { id = "rbxassetid://113184756196217", center = Vector3.new(48, 44.75, 6), color = "2FB04A" },
			P_3FC4C9 = {
				id = "rbxassetid://111903395898771",
				center = Vector3.new(6.811, 54.568, -0.197),
				color = "3FC4C9",
			},
			P_89357E = {
				id = "rbxassetid://82848191595631",
				center = Vector3.new(-0.04, 62.32, -1.193),
				color = "89357E",
			},
			P_A0032E = { id = "rbxassetid://135410103914532", center = Vector3.new(0, 5.442, 0), color = "A0032E" },
			P_A14394 = { id = "rbxassetid://119522777728319", center = Vector3.new(0, 84.15, 0), color = "A14394" },
			P_B78400 = {
				id = "rbxassetid://83600906349353",
				center = Vector3.new(0.039, 1.054, -8.042),
				color = "B78400",
			},
			P_C737A7 = {
				id = "rbxassetid://75282090894604",
				center = Vector3.new(-1.127, 2.34, -3.877),
				color = "C737A7",
			},
			P_C794C7 = {
				id = "rbxassetid://111165914175696",
				center = Vector3.new(-1.225, 5.497, -3.975),
				color = "C794C7",
			},
			P_E25AC8 = {
				id = "rbxassetid://131594475995506",
				center = Vector3.new(6.774, 53.768, -0.949),
				color = "E25AC8",
			},
			P_E8A6D8 = { id = "rbxassetid://95261901035782", center = Vector3.new(0, 70.05, 2.15), color = "E8A6D8" },
			P_F0E6EE = { id = "rbxassetid://72458603136700", center = Vector3.new(0, 5.25, 0), color = "F0E6EE" },
			P_F2C200 = { id = "rbxassetid://87650967487394", center = Vector3.new(45, 43.4, -10), color = "F2C200" },
			P_F4E9F2 = {
				id = "rbxassetid://110306164253635",
				center = Vector3.new(6.907, 47.6, -0.09),
				color = "F4E9F2",
			},
			P_FFFFFF = { id = "rbxassetid://130610768202378", center = Vector3.new(0, 70.07, 2.15), color = "FFFFFF" },
		},
		[2] = {
			D_140000 = {
				id = "rbxassetid://97804870553265",
				center = Vector3.new(0, 37.4, 0),
				color = "140000",
				variant = "LegoSquaresDeep",
			},
			D_1B0000 = {
				id = "rbxassetid://87937730500092",
				center = Vector3.new(0, 47.6, 0),
				color = "1B0000",
				variant = "LegoSquaresDeep",
			},
			D_2C0001 = {
				id = "rbxassetid://116197039270158",
				center = Vector3.new(0, 66.05, -0.05),
				color = "2C0001",
				variant = "LegoSquaresDeep",
			},
			D_42040A = {
				id = "rbxassetid://130507135301487",
				center = Vector3.new(0, 33.1, 0),
				color = "42040A",
				variant = "LegoSquaresDeep",
			},
			P_0E61B4 = {
				id = "rbxassetid://128816522453389",
				center = Vector3.new(0.003, 1.083, 5.997),
				color = "0E61B4",
			},
			P_1E7BE0 = { id = "rbxassetid://95062711037562", center = Vector3.new(-36, 4.35, 22), color = "1E7BE0" },
			P_2E8B1E = {
				id = "rbxassetid://73942524189740",
				center = Vector3.new(0.301, 7.825, -3.051),
				color = "2E8B1E",
			},
			P_2F7FD9 = { id = "rbxassetid://102695398459893", center = Vector3.new(-36.3, 2.2, 4), color = "2F7FD9" },
			P_2FB04A = { id = "rbxassetid://113184756196217", center = Vector3.new(-48, 44.75, 6), color = "2FB04A" },
			P_3FC4C9 = {
				id = "rbxassetid://104538778935724",
				center = Vector3.new(-6.811, 54.568, -0.197),
				color = "3FC4C9",
			},
			P_89357E = {
				id = "rbxassetid://104023771834254",
				center = Vector3.new(-0.51, 62.33, 0.142),
				color = "89357E",
			},
			P_A0032E = { id = "rbxassetid://105429667555540", center = Vector3.new(0, 5.442, 0), color = "A0032E" },
			P_A14394 = { id = "rbxassetid://74473468651266", center = Vector3.new(0, 84.15, -0.125), color = "A14394" },
			P_B78400 = {
				id = "rbxassetid://82136266345947",
				center = Vector3.new(-0.039, 1.054, -8.042),
				color = "B78400",
			},
			P_C737A7 = {
				id = "rbxassetid://103587678209853",
				center = Vector3.new(1.127, 2.34, -3.877),
				color = "C737A7",
			},
			P_C794C7 = {
				id = "rbxassetid://128723577229736",
				center = Vector3.new(1.225, 5.497, -3.975),
				color = "C794C7",
			},
			P_E25AC8 = {
				id = "rbxassetid://133964689275005",
				center = Vector3.new(-6.774, 53.768, -0.949),
				color = "E25AC8",
			},
			P_E8A6D8 = { id = "rbxassetid://85702703572644", center = Vector3.new(0, 70.05, 2.15), color = "E8A6D8" },
			P_F0E6EE = { id = "rbxassetid://137999614600554", center = Vector3.new(0, 5.25, 0), color = "F0E6EE" },
			P_F2C200 = { id = "rbxassetid://87650967487394", center = Vector3.new(-45, 43.4, -10), color = "F2C200" },
			P_F4E9F2 = {
				id = "rbxassetid://119102704307212",
				center = Vector3.new(-6.907, 47.6, -0.09),
				color = "F4E9F2",
			},
			P_FFFFFF = { id = "rbxassetid://137318904004403", center = Vector3.new(0, 70.07, 2.15), color = "FFFFFF" },
		},
	},
	[6] = {
		[0] = {
			D_311400 = {
				id = "rbxassetid://139842005768113",
				center = Vector3.new(0, 38.35, 0),
				color = "311400",
				variant = "LegoSquaresDeep",
			},
			D_694600 = {
				id = "rbxassetid://137770670134828",
				center = Vector3.new(0, 41.9, 0),
				color = "694600",
				variant = "LegoSquaresDeep",
			},
			D_825900 = {
				id = "rbxassetid://115284241742106",
				center = Vector3.new(0, 58.65, 0),
				color = "825900",
				variant = "LegoSquaresDeep",
			},
			D_A37400 = {
				id = "rbxassetid://70561273796407",
				center = Vector3.new(0, 75.6, 0),
				color = "A37400",
				variant = "LegoSquaresDeep",
			},
			D_B18205 = {
				id = "rbxassetid://130339271051714",
				center = Vector3.new(0, 50.05, 0),
				color = "B18205",
				variant = "LegoSquaresDeep",
			},
			D_BD8A07 = {
				id = "rbxassetid://109852277516605",
				center = Vector3.new(0, 65.1, 0),
				color = "BD8A07",
				variant = "LegoSquaresDeep",
			},
			D_C9910A = {
				id = "rbxassetid://128253222904632",
				center = Vector3.new(0, 58.9, 0),
				color = "C9910A",
				variant = "LegoSquaresDeep",
			},
			D_DBA813 = {
				id = "rbxassetid://118381364132981",
				center = Vector3.new(0, 69.35, 0),
				color = "DBA813",
				variant = "LegoSquaresDeep",
			},
			P_02A30A = {
				id = "rbxassetid://134772743373994",
				center = Vector3.new(0.071, 77.436, 0.971),
				color = "02A30A",
			},
			P_0EB212 = {
				id = "rbxassetid://104836250644450",
				center = Vector3.new(0.059, 77.396, -1.025),
				color = "0EB212",
			},
			P_2A6FD0 = { id = "rbxassetid://114768632223578", center = Vector3.new(0, 0.15, -10.5), color = "2A6FD0" },
			P_2C517D = { id = "rbxassetid://113081569255635", center = Vector3.new(0, 25.381, -3), color = "2C517D" },
			P_4E2300 = { id = "rbxassetid://100319891805032", center = Vector3.new(0, 67.044, 0), color = "4E2300" },
			P_68A9C9 = { id = "rbxassetid://104254552399160", center = Vector3.new(35, 0.15, 5), color = "68A9C9" },
			P_6B5A10 = { id = "rbxassetid://99376733155174", center = Vector3.new(-36.2, 11.25, -20), color = "6B5A10" },
			P_754D14 = { id = "rbxassetid://93909377104922", center = Vector3.new(0, 66.275, 0), color = "754D14" },
			P_7593AD = { id = "rbxassetid://124402357962805", center = Vector3.new(0, 25.7, -3), color = "7593AD" },
			P_828D5D = { id = "rbxassetid://88351202002935", center = Vector3.new(0, 78.105, 0.125), color = "828D5D" },
			P_88A4BB = {
				id = "rbxassetid://109615277384908",
				center = Vector3.new(-0.025, 28.631, -1.441),
				color = "88A4BB",
			},
			P_8A9260 = { id = "rbxassetid://76452925273769", center = Vector3.new(0, 41.85, 0.15), color = "8A9260" },
			P_8E7C1A = { id = "rbxassetid://97908501372139", center = Vector3.new(-35.88, 5.15, -20), color = "8E7C1A" },
			P_9F8B20 = { id = "rbxassetid://123142130848331", center = Vector3.new(-36.2, 5.15, -20), color = "9F8B20" },
			P_A20000 = {
				id = "rbxassetid://76688526596482",
				center = Vector3.new(-0.026, 28.385, -2.919),
				color = "A20000",
			},
			P_C0121A = {
				id = "rbxassetid://71487042083637",
				center = Vector3.new(-36.2, 11.75, -20.75),
				color = "C0121A",
			},
			P_E8EEF2 = { id = "rbxassetid://90264226247588", center = Vector3.new(35, 0.35, 5), color = "E8EEF2" },
		},
		[1] = {
			D_311400 = {
				id = "rbxassetid://139842005768113",
				center = Vector3.new(0, 38.35, 0),
				color = "311400",
				variant = "LegoSquaresDeep",
			},
			D_694600 = {
				id = "rbxassetid://92233576728870",
				center = Vector3.new(0, 41.9, 0),
				color = "694600",
				variant = "LegoSquaresDeep",
			},
			D_825900 = {
				id = "rbxassetid://117395185459365",
				center = Vector3.new(0, 58.65, 0),
				color = "825900",
				variant = "LegoSquaresDeep",
			},
			D_A37400 = {
				id = "rbxassetid://125540623914554",
				center = Vector3.new(0, 75.6, 0),
				color = "A37400",
				variant = "LegoSquaresDeep",
			},
			D_B18205 = {
				id = "rbxassetid://77529255390212",
				center = Vector3.new(0, 50.05, 0),
				color = "B18205",
				variant = "LegoSquaresDeep",
			},
			D_BD8A07 = {
				id = "rbxassetid://128680657425568",
				center = Vector3.new(0, 65.1, 0),
				color = "BD8A07",
				variant = "LegoSquaresDeep",
			},
			D_C9910A = {
				id = "rbxassetid://128253222904632",
				center = Vector3.new(0, 58.9, 0),
				color = "C9910A",
				variant = "LegoSquaresDeep",
			},
			D_DBA813 = {
				id = "rbxassetid://111974820113045",
				center = Vector3.new(0, 69.35, 0),
				color = "DBA813",
				variant = "LegoSquaresDeep",
			},
			P_02A30A = {
				id = "rbxassetid://99780181579113",
				center = Vector3.new(-0.071, 77.436, 0.971),
				color = "02A30A",
			},
			P_0EB212 = {
				id = "rbxassetid://73506721960466",
				center = Vector3.new(-0.059, 77.396, -1.025),
				color = "0EB212",
			},
			P_2A6FD0 = { id = "rbxassetid://122291010339968", center = Vector3.new(0, 0.15, -10.5), color = "2A6FD0" },
			P_2C517D = { id = "rbxassetid://137558083823911", center = Vector3.new(0, 25.381, -3), color = "2C517D" },
			P_4E2300 = { id = "rbxassetid://80656117389314", center = Vector3.new(0, 67.044, 0), color = "4E2300" },
			P_68A9C9 = { id = "rbxassetid://81891579256218", center = Vector3.new(-35, 0.15, 5), color = "68A9C9" },
			P_6B5A10 = { id = "rbxassetid://113387609260937", center = Vector3.new(36.2, 11.25, -20), color = "6B5A10" },
			P_754D14 = { id = "rbxassetid://103910434512837", center = Vector3.new(0, 66.275, 0), color = "754D14" },
			P_7593AD = { id = "rbxassetid://122330686832653", center = Vector3.new(0, 25.7, -3), color = "7593AD" },
			P_828D5D = { id = "rbxassetid://84775897649550", center = Vector3.new(0, 78.105, 0), color = "828D5D" },
			P_88A4BB = {
				id = "rbxassetid://86374233441198",
				center = Vector3.new(0.025, 28.631, -1.441),
				color = "88A4BB",
			},
			P_8A9260 = { id = "rbxassetid://133092042808407", center = Vector3.new(0, 36.75, -0.45), color = "8A9260" },
			P_8E7C1A = { id = "rbxassetid://99125083288986", center = Vector3.new(35.88, 5.15, -20), color = "8E7C1A" },
			P_9F8B20 = { id = "rbxassetid://123142130848331", center = Vector3.new(36.2, 5.15, -20), color = "9F8B20" },
			P_A20000 = {
				id = "rbxassetid://104251965186611",
				center = Vector3.new(0.026, 28.385, -2.919),
				color = "A20000",
			},
			P_C0121A = {
				id = "rbxassetid://101802653405283",
				center = Vector3.new(36.2, 11.75, -20.75),
				color = "C0121A",
			},
			P_E8EEF2 = { id = "rbxassetid://90264226247588", center = Vector3.new(-35, 0.35, 5), color = "E8EEF2" },
		},
		[2] = {
			D_311400 = {
				id = "rbxassetid://139842005768113",
				center = Vector3.new(0, 38.35, 0),
				color = "311400",
				variant = "LegoSquaresDeep",
			},
			D_694600 = {
				id = "rbxassetid://85190062551339",
				center = Vector3.new(0, 41.9, 0),
				color = "694600",
				variant = "LegoSquaresDeep",
			},
			D_825900 = {
				id = "rbxassetid://98870746053341",
				center = Vector3.new(0, 58.65, 0),
				color = "825900",
				variant = "LegoSquaresDeep",
			},
			D_A37400 = {
				id = "rbxassetid://83924038260840",
				center = Vector3.new(0, 75.6, 0),
				color = "A37400",
				variant = "LegoSquaresDeep",
			},
			D_B18205 = {
				id = "rbxassetid://116615615564479",
				center = Vector3.new(0, 50.05, 0),
				color = "B18205",
				variant = "LegoSquaresDeep",
			},
			D_BD8A07 = {
				id = "rbxassetid://71004509460911",
				center = Vector3.new(0, 65.1, 0),
				color = "BD8A07",
				variant = "LegoSquaresDeep",
			},
			D_C9910A = {
				id = "rbxassetid://136093011508768",
				center = Vector3.new(0, 58.9, -0.05),
				color = "C9910A",
				variant = "LegoSquaresDeep",
			},
			D_DBA813 = {
				id = "rbxassetid://108307409867231",
				center = Vector3.new(0, 69.35, 0),
				color = "DBA813",
				variant = "LegoSquaresDeep",
			},
			P_02A30A = {
				id = "rbxassetid://134772743373994",
				center = Vector3.new(0.071, 77.436, 0.971),
				color = "02A30A",
			},
			P_0EB212 = {
				id = "rbxassetid://104836250644450",
				center = Vector3.new(0.059, 77.396, -1.025),
				color = "0EB212",
			},
			P_2A6FD0 = { id = "rbxassetid://114768632223578", center = Vector3.new(0, 0.15, -10.5), color = "2A6FD0" },
			P_2C517D = { id = "rbxassetid://113081569255635", center = Vector3.new(0, 25.381, -3), color = "2C517D" },
			P_4E2300 = { id = "rbxassetid://100319891805032", center = Vector3.new(0, 67.044, 0), color = "4E2300" },
			P_68A9C9 = { id = "rbxassetid://104254552399160", center = Vector3.new(35, 0.15, 5), color = "68A9C9" },
			P_6B5A10 = { id = "rbxassetid://99376733155174", center = Vector3.new(-36.2, 11.25, -20), color = "6B5A10" },
			P_754D14 = { id = "rbxassetid://93909377104922", center = Vector3.new(0, 66.275, 0), color = "754D14" },
			P_7593AD = { id = "rbxassetid://124402357962805", center = Vector3.new(0, 25.7, -3), color = "7593AD" },
			P_828D5D = {
				id = "rbxassetid://122972367735450",
				center = Vector3.new(0, 78.105, -0.125),
				color = "828D5D",
			},
			P_88A4BB = {
				id = "rbxassetid://109615277384908",
				center = Vector3.new(-0.025, 28.631, -1.441),
				color = "88A4BB",
			},
			P_8A9260 = { id = "rbxassetid://135710654520484", center = Vector3.new(0, 38.25, -0.45), color = "8A9260" },
			P_8E7C1A = { id = "rbxassetid://97908501372139", center = Vector3.new(-35.88, 5.15, -20), color = "8E7C1A" },
			P_9F8B20 = { id = "rbxassetid://123142130848331", center = Vector3.new(-36.2, 5.15, -20), color = "9F8B20" },
			P_A20000 = {
				id = "rbxassetid://76688526596482",
				center = Vector3.new(-0.026, 28.385, -2.919),
				color = "A20000",
			},
			P_C0121A = {
				id = "rbxassetid://71487042083637",
				center = Vector3.new(-36.2, 11.75, -20.75),
				color = "C0121A",
			},
			P_E8EEF2 = { id = "rbxassetid://90264226247588", center = Vector3.new(35, 0.35, 5), color = "E8EEF2" },
		},
	},
	[7] = {
		[0] = {
			D_200100 = {
				id = "rbxassetid://106633176626083",
				center = Vector3.new(0, 17, 0),
				color = "200100",
				variant = "LegoSquaresDeep",
			},
			D_290703 = {
				id = "rbxassetid://127688130909629",
				center = Vector3.new(0, 32.9, 0),
				color = "290703",
				variant = "LegoSquaresDeep",
			},
			D_360C04 = {
				id = "rbxassetid://99555955370637",
				center = Vector3.new(0, 35.05, 0),
				color = "360C04",
				variant = "LegoSquaresDeep",
			},
			D_380C05 = {
				id = "rbxassetid://126299256612393",
				center = Vector3.new(0, 37, 0),
				color = "380C05",
				variant = "LegoSquaresDeep",
			},
			D_3B0E04 = {
				id = "rbxassetid://82223529553164",
				center = Vector3.new(0, 57, 0.05),
				color = "3B0E04",
				variant = "LegoSquaresDeep",
			},
			D_431106 = {
				id = "rbxassetid://101760336073463",
				center = Vector3.new(0, 30.75, 0),
				color = "431106",
				variant = "LegoSquaresDeep",
			},
			D_431205 = {
				id = "rbxassetid://112130987348169",
				center = Vector3.new(0, 43.6, 0),
				color = "431205",
				variant = "LegoSquaresDeep",
			},
			D_521706 = {
				id = "rbxassetid://106093902757609",
				center = Vector3.new(0, 47.85, 0),
				color = "521706",
				variant = "LegoSquaresDeep",
			},
			P_075C00 = { id = "rbxassetid://95693976317660", center = Vector3.new(0, 1.35, 1.75), color = "075C00" },
			P_084600 = { id = "rbxassetid://105674167333428", center = Vector3.new(0, 43.35, 0), color = "084600" },
			P_136E0C = { id = "rbxassetid://98025080900479", center = Vector3.new(0, 4.791, 0.237), color = "136E0C" },
			P_18760A = { id = "rbxassetid://123048518228679", center = Vector3.new(0, 76.575, 0.125), color = "18760A" },
			P_1A64AC = {
				id = "rbxassetid://100155190219604",
				center = Vector3.new(0.069, 4.123, 0.336),
				color = "1A64AC",
			},
			P_268A12 = { id = "rbxassetid://90555763770416", center = Vector3.new(0, 16.35, 2.55), color = "268A12" },
			P_400606 = { id = "rbxassetid://109624647929030", center = Vector3.new(0, 10.754, 5), color = "400606" },
			P_561109 = { id = "rbxassetid://96416463168291", center = Vector3.new(0, 7.195, 4.5), color = "561109" },
			P_5E1BA1 = {
				id = "rbxassetid://124052571968236",
				center = Vector3.new(-0.014, 4.655, -12.438),
				color = "5E1BA1",
			},
			P_A38388 = { id = "rbxassetid://96169271937335", center = Vector3.new(27.25, 64.2, -8), color = "A38388" },
			P_AB8789 = { id = "rbxassetid://93302058259212", center = Vector3.new(91.9, 132.674, 0), color = "AB8789" },
			P_AD8120 = {
				id = "rbxassetid://102479978618918",
				center = Vector3.new(0.003, 4.378, -0.185),
				color = "AD8120",
			},
			P_C1A7AD = {
				id = "rbxassetid://128340982233840",
				center = Vector3.new(-0.399, 8.441, -1.285),
				color = "C1A7AD",
			},
			P_C77796 = {
				id = "rbxassetid://86278228430909",
				center = Vector3.new(-0.746, 44.087, -0.636),
				color = "C77796",
			},
			P_D1940E = { id = "rbxassetid://104895855466682", center = Vector3.new(0, 10.754, 5), color = "D1940E" },
			P_D70219 = { id = "rbxassetid://131952084878672", center = Vector3.new(-34.8, 13.7, -16), color = "D70219" },
			P_D70B27 = { id = "rbxassetid://73374488156216", center = Vector3.new(91.9, 135, 0), color = "D70B27" },
		},
		[1] = {
			D_200100 = {
				id = "rbxassetid://106633176626083",
				center = Vector3.new(0, 17, 0),
				color = "200100",
				variant = "LegoSquaresDeep",
			},
			D_290703 = {
				id = "rbxassetid://100073017847507",
				center = Vector3.new(0, 32.9, -0),
				color = "290703",
				variant = "LegoSquaresDeep",
			},
			D_360C04 = {
				id = "rbxassetid://128515593580028",
				center = Vector3.new(0, 35.05, 0),
				color = "360C04",
				variant = "LegoSquaresDeep",
			},
			D_380C05 = {
				id = "rbxassetid://120643228300249",
				center = Vector3.new(0, 37, -0),
				color = "380C05",
				variant = "LegoSquaresDeep",
			},
			D_3B0E04 = {
				id = "rbxassetid://105413151313347",
				center = Vector3.new(0, 57, 0),
				color = "3B0E04",
				variant = "LegoSquaresDeep",
			},
			D_431106 = {
				id = "rbxassetid://74732263399425",
				center = Vector3.new(0, 30.75, 0),
				color = "431106",
				variant = "LegoSquaresDeep",
			},
			D_431205 = {
				id = "rbxassetid://131118678995363",
				center = Vector3.new(0, 43.6, 0),
				color = "431205",
				variant = "LegoSquaresDeep",
			},
			D_521706 = {
				id = "rbxassetid://90613245939498",
				center = Vector3.new(0, 48.025, -0),
				color = "521706",
				variant = "LegoSquaresDeep",
			},
			P_075C00 = { id = "rbxassetid://90939099177534", center = Vector3.new(0, 1.35, 1.75), color = "075C00" },
			P_084600 = { id = "rbxassetid://116302364405642", center = Vector3.new(0, 43.35, 0), color = "084600" },
			P_136E0C = { id = "rbxassetid://138362998455554", center = Vector3.new(-0, 4.791, 0.237), color = "136E0C" },
			P_18760A = { id = "rbxassetid://126561685481113", center = Vector3.new(0, 76.575, 0), color = "18760A" },
			P_1A64AC = {
				id = "rbxassetid://137665224949244",
				center = Vector3.new(-0.069, 4.123, 0.336),
				color = "1A64AC",
			},
			P_268A12 = { id = "rbxassetid://118357041610899", center = Vector3.new(0, 16.3, -0.6), color = "268A12" },
			P_400606 = { id = "rbxassetid://75086504844232", center = Vector3.new(-0, 10.754, 5), color = "400606" },
			P_561109 = { id = "rbxassetid://122445999255996", center = Vector3.new(0, 7.195, 4.5), color = "561109" },
			P_5E1BA1 = {
				id = "rbxassetid://117108370974955",
				center = Vector3.new(0.014, 4.655, -12.438),
				color = "5E1BA1",
			},
			P_A38388 = { id = "rbxassetid://107505158225757", center = Vector3.new(-27.25, 64.2, -8), color = "A38388" },
			P_AB8789 = {
				id = "rbxassetid://140721207479885",
				center = Vector3.new(-91.9, 132.674, 0),
				color = "AB8789",
			},
			P_AD8120 = {
				id = "rbxassetid://114477518626130",
				center = Vector3.new(-0.003, 4.378, -0.185),
				color = "AD8120",
			},
			P_C1A7AD = {
				id = "rbxassetid://81447495244595",
				center = Vector3.new(0.399, 8.441, -1.285),
				color = "C1A7AD",
			},
			P_C77796 = {
				id = "rbxassetid://131795125578191",
				center = Vector3.new(0.746, 44.087, -0.636),
				color = "C77796",
			},
			P_D1940E = { id = "rbxassetid://100000643915905", center = Vector3.new(-0, 10.754, 5), color = "D1940E" },
			P_D70219 = { id = "rbxassetid://125185198259012", center = Vector3.new(34.8, 13.7, -16), color = "D70219" },
			P_D70B27 = { id = "rbxassetid://70741563911747", center = Vector3.new(-91.9, 135, 0), color = "D70B27" },
		},
		[2] = {
			D_200100 = {
				id = "rbxassetid://106633176626083",
				center = Vector3.new(0, 17, 0),
				color = "200100",
				variant = "LegoSquaresDeep",
			},
			D_290703 = {
				id = "rbxassetid://105056222342517",
				center = Vector3.new(0, 32.9, -0),
				color = "290703",
				variant = "LegoSquaresDeep",
			},
			D_360C04 = {
				id = "rbxassetid://84321084693165",
				center = Vector3.new(0, 35.05, 0),
				color = "360C04",
				variant = "LegoSquaresDeep",
			},
			D_380C05 = {
				id = "rbxassetid://83017528821732",
				center = Vector3.new(0, 37, 0),
				color = "380C05",
				variant = "LegoSquaresDeep",
			},
			D_3B0E04 = {
				id = "rbxassetid://130134964036552",
				center = Vector3.new(0, 57, -0.05),
				color = "3B0E04",
				variant = "LegoSquaresDeep",
			},
			D_431106 = {
				id = "rbxassetid://85541883236405",
				center = Vector3.new(0, 30.75, 0),
				color = "431106",
				variant = "LegoSquaresDeep",
			},
			D_431205 = {
				id = "rbxassetid://136736261641815",
				center = Vector3.new(0, 43.6, 0),
				color = "431205",
				variant = "LegoSquaresDeep",
			},
			D_521706 = {
				id = "rbxassetid://118523076381530",
				center = Vector3.new(0, 47.85, 0),
				color = "521706",
				variant = "LegoSquaresDeep",
			},
			P_075C00 = { id = "rbxassetid://95693976317660", center = Vector3.new(0, 1.35, 1.75), color = "075C00" },
			P_084600 = { id = "rbxassetid://105674167333428", center = Vector3.new(0, 43.35, 0), color = "084600" },
			P_136E0C = { id = "rbxassetid://98025080900479", center = Vector3.new(0, 4.791, 0.237), color = "136E0C" },
			P_18760A = { id = "rbxassetid://80875133881861", center = Vector3.new(0, 76.575, -0.125), color = "18760A" },
			P_1A64AC = {
				id = "rbxassetid://100155190219604",
				center = Vector3.new(0.069, 4.123, 0.336),
				color = "1A64AC",
			},
			P_268A12 = { id = "rbxassetid://132711428133249", center = Vector3.new(0, 16.4, 0.1), color = "268A12" },
			P_400606 = { id = "rbxassetid://109624647929030", center = Vector3.new(0, 10.754, 5), color = "400606" },
			P_561109 = { id = "rbxassetid://96416463168291", center = Vector3.new(0, 7.195, 4.5), color = "561109" },
			P_5E1BA1 = {
				id = "rbxassetid://124052571968236",
				center = Vector3.new(-0.014, 4.655, -12.438),
				color = "5E1BA1",
			},
			P_A38388 = { id = "rbxassetid://96169271937335", center = Vector3.new(27.25, 64.2, -8), color = "A38388" },
			P_AB8789 = { id = "rbxassetid://93302058259212", center = Vector3.new(91.9, 132.674, 0), color = "AB8789" },
			P_AD8120 = {
				id = "rbxassetid://102479978618918",
				center = Vector3.new(0.003, 4.378, -0.185),
				color = "AD8120",
			},
			P_C1A7AD = {
				id = "rbxassetid://128340982233840",
				center = Vector3.new(-0.399, 8.441, -1.285),
				color = "C1A7AD",
			},
			P_C77796 = {
				id = "rbxassetid://86278228430909",
				center = Vector3.new(-0.746, 44.087, -0.636),
				color = "C77796",
			},
			P_D1940E = { id = "rbxassetid://104895855466682", center = Vector3.new(0, 10.754, 5), color = "D1940E" },
			P_D70219 = { id = "rbxassetid://131952084878672", center = Vector3.new(-34.8, 13.7, -16), color = "D70219" },
			P_D70B27 = { id = "rbxassetid://73374488156216", center = Vector3.new(91.9, 135, 0), color = "D70B27" },
		},
	},
	[8] = {
		[0] = {
			D_000030 = {
				id = "rbxassetid://86559316513075",
				center = Vector3.new(0, 35.05, 0),
				color = "000030",
				variant = "LegoSquaresDeep",
			},
			D_00004D = {
				id = "rbxassetid://110563360460715",
				center = Vector3.new(0, 35.05, -0),
				color = "00004D",
				variant = "LegoSquaresDeep",
			},
			D_00004E = {
				id = "rbxassetid://83982475198600",
				center = Vector3.new(0, 35.6, 0),
				color = "00004E",
				variant = "LegoSquaresDeep",
			},
			D_000054 = {
				id = "rbxassetid://103042454698417",
				center = Vector3.new(0, 51.7, 0.05),
				color = "000054",
				variant = "LegoSquaresDeep",
			},
			D_000055 = {
				id = "rbxassetid://97109847126448",
				center = Vector3.new(0, 48.8, -0),
				color = "000055",
				variant = "LegoSquaresDeep",
			},
			D_000056 = {
				id = "rbxassetid://129090173566326",
				center = Vector3.new(0, 29, -0),
				color = "000056",
				variant = "LegoSquaresDeep",
			},
			D_00005A = {
				id = "rbxassetid://97074617779833",
				center = Vector3.new(0, 40, -0),
				color = "00005A",
				variant = "LegoSquaresDeep",
			},
			D_00006A = {
				id = "rbxassetid://88506883280935",
				center = Vector3.new(0, 44.4, 0),
				color = "00006A",
				variant = "LegoSquaresDeep",
			},
			LegoSquaresCanyon_6C10DA = {
				id = "rbxassetid://128046211667592",
				center = Vector3.new(-37.8, 2.255, 3.1),
				color = "6C10DA",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_8A46F2 = {
				id = "rbxassetid://73356283734975",
				center = Vector3.new(-2.335, 22.58, -1.414),
				color = "8A46F2",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_8C7FCD = {
				id = "rbxassetid://121989168853803",
				center = Vector3.new(-42, 45.15, 7.639),
				color = "8C7FCD",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_C0B0FF = {
				id = "rbxassetid://131381231646759",
				center = Vector3.new(-2.885, 20.2, -12.575),
				color = "C0B0FF",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_D8D0F0 = {
				id = "rbxassetid://118968515895911",
				center = Vector3.new(-39.095, 23.6, 8.457),
				color = "D8D0F0",
				variant = "LegoSquaresCanyon",
			},
			P_201496 = { id = "rbxassetid://89719437550098", center = Vector3.new(0, 71.4, 0.125), color = "201496" },
			P_2618CD = { id = "rbxassetid://111472209263667", center = Vector3.new(0, 34.15, 0.3), color = "2618CD" },
			P_49408B = { id = "rbxassetid://92092963832741", center = Vector3.new(33, 0.7, -2), color = "49408B" },
			P_8C7FCD = { id = "rbxassetid://82614437350747", center = Vector3.new(33, 2.1, -1.8), color = "8C7FCD" },
		},
		[1] = {
			D_000030 = {
				id = "rbxassetid://86559316513075",
				center = Vector3.new(0, 35.05, 0),
				color = "000030",
				variant = "LegoSquaresDeep",
			},
			D_00004D = {
				id = "rbxassetid://96792265638532",
				center = Vector3.new(0, 35.05, 0),
				color = "00004D",
				variant = "LegoSquaresDeep",
			},
			D_00004E = {
				id = "rbxassetid://72379873061853",
				center = Vector3.new(0, 35.6, 0),
				color = "00004E",
				variant = "LegoSquaresDeep",
			},
			D_000054 = {
				id = "rbxassetid://81098709647330",
				center = Vector3.new(0, 51.7, 0),
				color = "000054",
				variant = "LegoSquaresDeep",
			},
			D_000055 = {
				id = "rbxassetid://90647388504340",
				center = Vector3.new(0, 48.8, 0),
				color = "000055",
				variant = "LegoSquaresDeep",
			},
			D_000056 = {
				id = "rbxassetid://102745726707066",
				center = Vector3.new(0, 29, -0),
				color = "000056",
				variant = "LegoSquaresDeep",
			},
			D_00005A = {
				id = "rbxassetid://76951167660309",
				center = Vector3.new(0, 40, 0),
				color = "00005A",
				variant = "LegoSquaresDeep",
			},
			D_00006A = {
				id = "rbxassetid://75763065686995",
				center = Vector3.new(0, 44.4, 0),
				color = "00006A",
				variant = "LegoSquaresDeep",
			},
			LegoSquaresCanyon_6C10DA = {
				id = "rbxassetid://119574710530149",
				center = Vector3.new(37.8, 2.255, 3.1),
				color = "6C10DA",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_8A46F2 = {
				id = "rbxassetid://137825806877302",
				center = Vector3.new(2.335, 22.58, -1.414),
				color = "8A46F2",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_8C7FCD = {
				id = "rbxassetid://121989168853803",
				center = Vector3.new(42, 45.15, 7.639),
				color = "8C7FCD",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_C0B0FF = {
				id = "rbxassetid://90806599338464",
				center = Vector3.new(2.885, 20.2, -12.575),
				color = "C0B0FF",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_D8D0F0 = {
				id = "rbxassetid://98526681882322",
				center = Vector3.new(39.095, 23.6, 8.457),
				color = "D8D0F0",
				variant = "LegoSquaresCanyon",
			},
			P_201496 = { id = "rbxassetid://71463699808886", center = Vector3.new(0, 71.03, 0), color = "201496" },
			P_2618CD = { id = "rbxassetid://101039609970741", center = Vector3.new(0, 34.65, -0.6), color = "2618CD" },
			P_49408B = { id = "rbxassetid://92092963832741", center = Vector3.new(-33, 0.7, -2), color = "49408B" },
			P_8C7FCD = { id = "rbxassetid://91220598520249", center = Vector3.new(-33, 2.1, -1.8), color = "8C7FCD" },
		},
		[2] = {
			D_000030 = {
				id = "rbxassetid://86559316513075",
				center = Vector3.new(0, 35.05, 0),
				color = "000030",
				variant = "LegoSquaresDeep",
			},
			D_00004D = {
				id = "rbxassetid://80058907313098",
				center = Vector3.new(0, 35.05, -0),
				color = "00004D",
				variant = "LegoSquaresDeep",
			},
			D_00004E = {
				id = "rbxassetid://74113895792325",
				center = Vector3.new(0, 35.6, 0),
				color = "00004E",
				variant = "LegoSquaresDeep",
			},
			D_000054 = {
				id = "rbxassetid://95283883807009",
				center = Vector3.new(0, 51.7, -0.05),
				color = "000054",
				variant = "LegoSquaresDeep",
			},
			D_000055 = {
				id = "rbxassetid://134314485492202",
				center = Vector3.new(0, 48.8, 0),
				color = "000055",
				variant = "LegoSquaresDeep",
			},
			D_000056 = {
				id = "rbxassetid://103819229340869",
				center = Vector3.new(0, 29, 0),
				color = "000056",
				variant = "LegoSquaresDeep",
			},
			D_00005A = {
				id = "rbxassetid://110382142216695",
				center = Vector3.new(0, 40, 0),
				color = "00005A",
				variant = "LegoSquaresDeep",
			},
			D_00006A = {
				id = "rbxassetid://98280492593709",
				center = Vector3.new(0, 44.4, 0),
				color = "00006A",
				variant = "LegoSquaresDeep",
			},
			LegoSquaresCanyon_6C10DA = {
				id = "rbxassetid://128046211667592",
				center = Vector3.new(-37.8, 2.255, 3.1),
				color = "6C10DA",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_8A46F2 = {
				id = "rbxassetid://73356283734975",
				center = Vector3.new(-2.335, 22.58, -1.414),
				color = "8A46F2",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_8C7FCD = {
				id = "rbxassetid://121989168853803",
				center = Vector3.new(-42, 45.15, 7.639),
				color = "8C7FCD",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_C0B0FF = {
				id = "rbxassetid://131381231646759",
				center = Vector3.new(-2.885, 20.2, -12.575),
				color = "C0B0FF",
				variant = "LegoSquaresCanyon",
			},
			LegoSquaresCanyon_D8D0F0 = {
				id = "rbxassetid://136690930310657",
				center = Vector3.new(-39.095, 23.6, 8.457),
				color = "D8D0F0",
				variant = "LegoSquaresCanyon",
			},
			P_201496 = { id = "rbxassetid://118684826030881", center = Vector3.new(0, 71.03, -0.125), color = "201496" },
			P_2618CD = { id = "rbxassetid://100285192038501", center = Vector3.new(0, 35.55, -0.2), color = "2618CD" },
			P_49408B = { id = "rbxassetid://92092963832741", center = Vector3.new(33, 0.7, -2), color = "49408B" },
			P_8C7FCD = { id = "rbxassetid://82614437350747", center = Vector3.new(33, 2.1, -1.8), color = "8C7FCD" },
		},
	},
	[9] = {
		[0] = {
			D_340300 = {
				id = "rbxassetid://78894013570419",
				center = Vector3.new(0, 37.85, 0),
				color = "340300",
				variant = "LegoSquaresDeep",
			},
			D_370100 = {
				id = "rbxassetid://75528249462573",
				center = Vector3.new(0, 37.85, 0),
				color = "370100",
				variant = "LegoSquaresDeep",
			},
			D_530E09 = {
				id = "rbxassetid://76039344923848",
				center = Vector3.new(0, 58.15, 0.05),
				color = "530E09",
				variant = "LegoSquaresDeep",
			},
			D_651209 = {
				id = "rbxassetid://100948950906218",
				center = Vector3.new(0, 37.85, 0),
				color = "651209",
				variant = "LegoSquaresDeep",
			},
			P_3C530A = { id = "rbxassetid://138507937586723", center = Vector3.new(0, 4.104, -1), color = "3C530A" },
			P_590A01 = { id = "rbxassetid://123715843188431", center = Vector3.new(0, 67.373, 0), color = "590A01" },
			P_790200 = { id = "rbxassetid://105638464846995", center = Vector3.new(0, 0.1, 0), color = "790200" },
			P_913113 = { id = "rbxassetid://129178843092933", center = Vector3.new(-38.5, 3.95, -8), color = "913113" },
			P_9E1001 = { id = "rbxassetid://136642473069556", center = Vector3.new(0, 76.425, 0.125), color = "9E1001" },
			P_A91907 = { id = "rbxassetid://70713595952573", center = Vector3.new(0, 36.85, 1.1), color = "A91907" },
			P_D8C3A0 = { id = "rbxassetid://129213222499645", center = Vector3.new(-38.5, 1.5, -8), color = "D8C3A0" },
		},
		[1] = {
			D_340300 = {
				id = "rbxassetid://135291058427232",
				center = Vector3.new(0, 37.85, 0),
				color = "340300",
				variant = "LegoSquaresDeep",
			},
			D_370100 = {
				id = "rbxassetid://75528249462573",
				center = Vector3.new(0, 37.85, 0),
				color = "370100",
				variant = "LegoSquaresDeep",
			},
			D_530E09 = {
				id = "rbxassetid://136912459463036",
				center = Vector3.new(0, 58.15, 0),
				color = "530E09",
				variant = "LegoSquaresDeep",
			},
			D_651209 = {
				id = "rbxassetid://120969519409476",
				center = Vector3.new(0, 37.85, 0),
				color = "651209",
				variant = "LegoSquaresDeep",
			},
			P_3C530A = { id = "rbxassetid://124876573191697", center = Vector3.new(0, 4.104, -1), color = "3C530A" },
			P_590A01 = { id = "rbxassetid://102398282848418", center = Vector3.new(0, 67.373, 0), color = "590A01" },
			P_790200 = { id = "rbxassetid://77731660041906", center = Vector3.new(0, 0.1, 0), color = "790200" },
			P_913113 = { id = "rbxassetid://100662019017919", center = Vector3.new(38.5, 3.95, -8), color = "913113" },
			P_9E1001 = { id = "rbxassetid://86974129041633", center = Vector3.new(0, 77.855, 0), color = "9E1001" },
			P_A91907 = { id = "rbxassetid://119771688014456", center = Vector3.new(0, 34.8, -0.5), color = "A91907" },
			P_D8C3A0 = { id = "rbxassetid://108864745722149", center = Vector3.new(38.5, 1.5, -8), color = "D8C3A0" },
		},
		[2] = {
			D_340300 = {
				id = "rbxassetid://93839282276687",
				center = Vector3.new(0, 37.85, 0),
				color = "340300",
				variant = "LegoSquaresDeep",
			},
			D_370100 = {
				id = "rbxassetid://75528249462573",
				center = Vector3.new(0, 37.85, 0),
				color = "370100",
				variant = "LegoSquaresDeep",
			},
			D_530E09 = {
				id = "rbxassetid://102365969026761",
				center = Vector3.new(0, 58.15, -0.05),
				color = "530E09",
				variant = "LegoSquaresDeep",
			},
			D_651209 = {
				id = "rbxassetid://138086945462629",
				center = Vector3.new(0, 37.85, 0),
				color = "651209",
				variant = "LegoSquaresDeep",
			},
			P_3C530A = { id = "rbxassetid://138507937586723", center = Vector3.new(0, 4.104, -1), color = "3C530A" },
			P_590A01 = { id = "rbxassetid://123715843188431", center = Vector3.new(0, 67.373, 0), color = "590A01" },
			P_790200 = { id = "rbxassetid://84481318311617", center = Vector3.new(0, 0.1, -0), color = "790200" },
			P_913113 = { id = "rbxassetid://129178843092933", center = Vector3.new(-38.5, 3.95, -8), color = "913113" },
			P_9E1001 = { id = "rbxassetid://140477316747382", center = Vector3.new(0, 77.14, -0.125), color = "9E1001" },
			P_A91907 = { id = "rbxassetid://108148250064831", center = Vector3.new(0, 35.55, -1.4), color = "A91907" },
			P_D8C3A0 = { id = "rbxassetid://129213222499645", center = Vector3.new(-38.5, 1.5, -8), color = "D8C3A0" },
		},
	},
	[10] = {
		[0] = {
			D_000403 = {
				id = "rbxassetid://75130230453341",
				center = Vector3.new(0, 34.3, 0),
				color = "000403",
				variant = "LegoSquaresDeep",
			},
			D_000501 = {
				id = "rbxassetid://70908387698101",
				center = Vector3.new(0, 34.3, 0),
				color = "000501",
				variant = "LegoSquaresDeep",
			},
			D_000B07 = {
				id = "rbxassetid://93763128129419",
				center = Vector3.new(0, 50.45, 0.05),
				color = "000B07",
				variant = "LegoSquaresDeep",
			},
			D_00110D = {
				id = "rbxassetid://140340975249038",
				center = Vector3.new(0, 34.3, 0),
				color = "00110D",
				variant = "LegoSquaresDeep",
			},
			P_001400 = { id = "rbxassetid://94957216927032", center = Vector3.new(-35, 3.5, 2), color = "001400" },
			P_032605 = { id = "rbxassetid://71478477819624", center = Vector3.new(0, 4.4, 1.8), color = "032605" },
			P_062D10 = { id = "rbxassetid://119148234798270", center = Vector3.new(0, 54.1, 0.125), color = "062D10" },
			P_08362B = { id = "rbxassetid://122401862727459", center = Vector3.new(0, 76.3, 2.15), color = "08362B" },
			P_092D17 = { id = "rbxassetid://112247201027361", center = Vector3.new(-32.9, 2.05, -4), color = "092D17" },
			P_09401F = { id = "rbxassetid://106102205296874", center = Vector3.new(0.297, 0.35, -4), color = "09401F" },
			P_1B402C = { id = "rbxassetid://126605347157067", center = Vector3.new(-32.9, 0.85, -4), color = "1B402C" },
			P_2D1F71 = { id = "rbxassetid://92803911986928", center = Vector3.new(33.4, 2.378, 2), color = "2D1F71" },
			P_454C63 = { id = "rbxassetid://72387524063198", center = Vector3.new(33.4, 1.907, 2), color = "454C63" },
			P_F0E8F0 = { id = "rbxassetid://74125682221271", center = Vector3.new(-0.03, 0.715, -4), color = "F0E8F0" },
		},
		[1] = {
			D_000403 = {
				id = "rbxassetid://75130230453341",
				center = Vector3.new(0, 34.3, 0),
				color = "000403",
				variant = "LegoSquaresDeep",
			},
			D_000501 = {
				id = "rbxassetid://81165700737034",
				center = Vector3.new(0, 34.3, -0),
				color = "000501",
				variant = "LegoSquaresDeep",
			},
			D_000B07 = {
				id = "rbxassetid://129094611130820",
				center = Vector3.new(0, 50.45, 0),
				color = "000B07",
				variant = "LegoSquaresDeep",
			},
			D_00110D = {
				id = "rbxassetid://123594880066531",
				center = Vector3.new(0, 34.3, 0),
				color = "00110D",
				variant = "LegoSquaresDeep",
			},
			P_001400 = { id = "rbxassetid://132742830209802", center = Vector3.new(35, 3.5, 2), color = "001400" },
			P_032605 = { id = "rbxassetid://82494102689729", center = Vector3.new(0, 4.9, 0.85), color = "032605" },
			P_062D10 = { id = "rbxassetid://134981950562966", center = Vector3.new(0, 54.55, 0), color = "062D10" },
			P_08362B = { id = "rbxassetid://102534418364663", center = Vector3.new(0, 76.3, 2.15), color = "08362B" },
			P_092D17 = { id = "rbxassetid://140488602773117", center = Vector3.new(32.9, 2.05, -4), color = "092D17" },
			P_09401F = { id = "rbxassetid://130623759878062", center = Vector3.new(-0.297, 0.35, -4), color = "09401F" },
			P_1B402C = { id = "rbxassetid://123324852894649", center = Vector3.new(32.9, 0.85, -4), color = "1B402C" },
			P_2D1F71 = { id = "rbxassetid://106714549714832", center = Vector3.new(-33.4, 2.378, 2), color = "2D1F71" },
			P_454C63 = { id = "rbxassetid://106132644244659", center = Vector3.new(-33.4, 1.907, 2), color = "454C63" },
			P_F0E8F0 = { id = "rbxassetid://99449492674730", center = Vector3.new(0.03, 0.715, -4), color = "F0E8F0" },
		},
		[2] = {
			D_000403 = {
				id = "rbxassetid://75130230453341",
				center = Vector3.new(0, 34.3, 0),
				color = "000403",
				variant = "LegoSquaresDeep",
			},
			D_000501 = {
				id = "rbxassetid://110435967233164",
				center = Vector3.new(0, 34.3, 0),
				color = "000501",
				variant = "LegoSquaresDeep",
			},
			D_000B07 = {
				id = "rbxassetid://100750375474087",
				center = Vector3.new(0, 50.45, -0.05),
				color = "000B07",
				variant = "LegoSquaresDeep",
			},
			D_00110D = {
				id = "rbxassetid://75066932811029",
				center = Vector3.new(0, 34.3, 0),
				color = "00110D",
				variant = "LegoSquaresDeep",
			},
			P_001400 = { id = "rbxassetid://94957216927032", center = Vector3.new(-35, 3.5, 2), color = "001400" },
			P_032605 = { id = "rbxassetid://125418019709421", center = Vector3.new(0, 4.5, -5.1), color = "032605" },
			P_062D10 = { id = "rbxassetid://120915036414497", center = Vector3.new(0, 54.15, -0.125), color = "062D10" },
			P_08362B = { id = "rbxassetid://122401862727459", center = Vector3.new(0, 76.3, 2.15), color = "08362B" },
			P_092D17 = { id = "rbxassetid://112247201027361", center = Vector3.new(-32.9, 2.05, -4), color = "092D17" },
			P_09401F = { id = "rbxassetid://106102205296874", center = Vector3.new(0.297, 0.35, -4), color = "09401F" },
			P_1B402C = { id = "rbxassetid://126605347157067", center = Vector3.new(-32.9, 0.85, -4), color = "1B402C" },
			P_2D1F71 = { id = "rbxassetid://92803911986928", center = Vector3.new(33.4, 2.378, 2), color = "2D1F71" },
			P_454C63 = { id = "rbxassetid://72387524063198", center = Vector3.new(33.4, 1.907, 2), color = "454C63" },
			P_F0E8F0 = { id = "rbxassetid://74125682221271", center = Vector3.new(-0.03, 0.715, -4), color = "F0E8F0" },
		},
	},
	[11] = {
		[0] = {
			D_181D00 = {
				id = "rbxassetid://103900508961641",
				center = Vector3.new(0, 43.65, 0),
				color = "181D00",
				variant = "LegoSquaresDeep",
			},
			D_3A3F11 = {
				id = "rbxassetid://102113075569036",
				center = Vector3.new(0, 30.1, 0),
				color = "3A3F11",
				variant = "LegoSquaresDeep",
			},
			D_4E541D = {
				id = "rbxassetid://101102439376026",
				center = Vector3.new(0, 82.15, 0),
				color = "4E541D",
				variant = "LegoSquaresDeep",
			},
			D_676D2B = {
				id = "rbxassetid://89808239738855",
				center = Vector3.new(0, 48.75, 0),
				color = "676D2B",
				variant = "LegoSquaresDeep",
			},
			P_007D07 = {
				id = "rbxassetid://123396156433781",
				center = Vector3.new(-0.048, 60.28, 0.802),
				color = "007D07",
			},
			P_03A509 = {
				id = "rbxassetid://101693765546450",
				center = Vector3.new(-0.048, 61.697, 0.802),
				color = "03A509",
			},
			P_18AA1E = {
				id = "rbxassetid://132869451943119",
				center = Vector3.new(-0.013, 62.005, -0.272),
				color = "18AA1E",
			},
			P_211100 = {
				id = "rbxassetid://88761464005396",
				center = Vector3.new(-0.044, 55.616, 0.097),
				color = "211100",
			},
			P_330788 = {
				id = "rbxassetid://123904622023596",
				center = Vector3.new(-32.705, 0.225, 1.263),
				color = "330788",
			},
			P_4B3F06 = {
				id = "rbxassetid://74715965148672",
				center = Vector3.new(-0.044, 56.241, 0.097),
				color = "4B3F06",
			},
			P_5A24A6 = {
				id = "rbxassetid://93096951169774",
				center = Vector3.new(-32.505, 1.29, 1.263),
				color = "5A24A6",
			},
			P_5E5520 = {
				id = "rbxassetid://88143897364422",
				center = Vector3.new(0.044, 56.116, 0.031),
				color = "5E5520",
			},
			P_5E815F = { id = "rbxassetid://97036636576125", center = Vector3.new(0, 86.05, 0.125), color = "5E815F" },
			P_5F3500 = {
				id = "rbxassetid://123935078929142",
				center = Vector3.new(-36.177, 0.325, -6),
				color = "5F3500",
			},
			P_62ABA6 = { id = "rbxassetid://133281013227015", center = Vector3.new(33.09, 0.8, -1), color = "62ABA6" },
			P_711E6A = { id = "rbxassetid://86327035171850", center = Vector3.new(-36.358, 0.96, 10), color = "711E6A" },
			P_754800 = {
				id = "rbxassetid://119246446468506",
				center = Vector3.new(-36.212, 4.532, -6),
				color = "754800",
			},
			P_7D2477 = {
				id = "rbxassetid://130148469778800",
				center = Vector3.new(-0.182, 41.409, 3.864),
				color = "7D2477",
			},
			P_7D2B7A = {
				id = "rbxassetid://92185778910323",
				center = Vector3.new(-36.358, 9.878, 10),
				color = "7D2B7A",
			},
			P_886298 = {
				id = "rbxassetid://81915495602944",
				center = Vector3.new(-36.358, 15.352, 10),
				color = "886298",
			},
			P_9156D4 = {
				id = "rbxassetid://120346059779836",
				center = Vector3.new(-32.956, 2.281, 0.723),
				color = "9156D4",
			},
			P_936AA1 = {
				id = "rbxassetid://135267968289448",
				center = Vector3.new(-36.358, 15.162, 10),
				color = "936AA1",
			},
			P_955E03 = {
				id = "rbxassetid://132402118348759",
				center = Vector3.new(0.016, 4.109, -0.771),
				color = "955E03",
			},
			P_963D96 = {
				id = "rbxassetid://77784239987634",
				center = Vector3.new(-0.121, 50.313, 3.686),
				color = "963D96",
			},
			P_965899 = {
				id = "rbxassetid://91246690280509",
				center = Vector3.new(-35.339, 7.783, 10),
				color = "965899",
			},
			P_996EA9 = {
				id = "rbxassetid://119623374177954",
				center = Vector3.new(-0.109, 55.206, 3.825),
				color = "996EA9",
			},
			P_9B923B = {
				id = "rbxassetid://124726518375630",
				center = Vector3.new(-36.212, 9.619, -6),
				color = "9B923B",
			},
			P_9C9062 = {
				id = "rbxassetid://116079253996118",
				center = Vector3.new(33.015, 0.035, -0.656),
				color = "9C9062",
			},
			P_A474B4 = {
				id = "rbxassetid://118626799572898",
				center = Vector3.new(0.079, 48.136, 3.729),
				color = "A474B4",
			},
			P_A8A452 = { id = "rbxassetid://74226937689341", center = Vector3.new(-36.22, 12.16, -6), color = "A8A452" },
			P_AA7BBB = {
				id = "rbxassetid://73143733257523",
				center = Vector3.new(-0.078, 54.786, 3.7),
				color = "AA7BBB",
			},
			P_B0879C = {
				id = "rbxassetid://96658152085605",
				center = Vector3.new(33.015, 0.32, -0.656),
				color = "B0879C",
			},
			P_ECF5F7 = {
				id = "rbxassetid://98050650179857",
				center = Vector3.new(33.136, 0.8, -1.229),
				color = "ECF5F7",
			},
		},
		[1] = {
			D_181D00 = {
				id = "rbxassetid://103900508961641",
				center = Vector3.new(0, 43.65, 0),
				color = "181D00",
				variant = "LegoSquaresDeep",
			},
			D_3A3F11 = {
				id = "rbxassetid://102144900027915",
				center = Vector3.new(0, 30.1, -0),
				color = "3A3F11",
				variant = "LegoSquaresDeep",
			},
			D_4E541D = {
				id = "rbxassetid://107399466868860",
				center = Vector3.new(0, 82.15, 0),
				color = "4E541D",
				variant = "LegoSquaresDeep",
			},
			D_676D2B = {
				id = "rbxassetid://72438758442589",
				center = Vector3.new(0, 48.75, -0),
				color = "676D2B",
				variant = "LegoSquaresDeep",
			},
			P_007D07 = {
				id = "rbxassetid://116129508535597",
				center = Vector3.new(0.048, 60.28, 0.802),
				color = "007D07",
			},
			P_03A509 = {
				id = "rbxassetid://136250930122759",
				center = Vector3.new(0.048, 61.697, 0.802),
				color = "03A509",
			},
			P_18AA1E = {
				id = "rbxassetid://72485081938005",
				center = Vector3.new(0.013, 62.005, -0.272),
				color = "18AA1E",
			},
			P_211100 = {
				id = "rbxassetid://90609821508325",
				center = Vector3.new(0.044, 55.616, 0.097),
				color = "211100",
			},
			P_330788 = {
				id = "rbxassetid://109453391723234",
				center = Vector3.new(32.705, 0.225, 1.263),
				color = "330788",
			},
			P_4B3F06 = {
				id = "rbxassetid://87638982923295",
				center = Vector3.new(0.044, 56.241, 0.097),
				color = "4B3F06",
			},
			P_5A24A6 = {
				id = "rbxassetid://123743008760247",
				center = Vector3.new(32.505, 1.29, 1.263),
				color = "5A24A6",
			},
			P_5E5520 = {
				id = "rbxassetid://86321608135532",
				center = Vector3.new(-0.044, 56.116, 0.031),
				color = "5E5520",
			},
			P_5E815F = { id = "rbxassetid://87704650210207", center = Vector3.new(0, 85.6, 0), color = "5E815F" },
			P_5F3500 = {
				id = "rbxassetid://123935078929142",
				center = Vector3.new(36.177, 0.325, -6),
				color = "5F3500",
			},
			P_62ABA6 = { id = "rbxassetid://109566834474178", center = Vector3.new(-33.09, 0.8, -1), color = "62ABA6" },
			P_711E6A = { id = "rbxassetid://82963433711130", center = Vector3.new(36.358, 0.96, 10), color = "711E6A" },
			P_754800 = { id = "rbxassetid://98401440183803", center = Vector3.new(36.212, 4.532, -6), color = "754800" },
			P_7D2477 = {
				id = "rbxassetid://139295255683112",
				center = Vector3.new(0.182, 41.409, 3.864),
				color = "7D2477",
			},
			P_7D2B7A = {
				id = "rbxassetid://102333895249086",
				center = Vector3.new(36.358, 9.878, 10),
				color = "7D2B7A",
			},
			P_886298 = {
				id = "rbxassetid://116281315274045",
				center = Vector3.new(36.358, 15.352, 10),
				color = "886298",
			},
			P_9156D4 = {
				id = "rbxassetid://105865165640434",
				center = Vector3.new(32.956, 2.281, 0.723),
				color = "9156D4",
			},
			P_936AA1 = {
				id = "rbxassetid://128914290532488",
				center = Vector3.new(36.358, 15.162, 10),
				color = "936AA1",
			},
			P_955E03 = {
				id = "rbxassetid://98656815014646",
				center = Vector3.new(-0.016, 4.109, -0.771),
				color = "955E03",
			},
			P_963D96 = {
				id = "rbxassetid://88150175213666",
				center = Vector3.new(0.121, 50.313, 3.686),
				color = "963D96",
			},
			P_965899 = { id = "rbxassetid://73733096837793", center = Vector3.new(35.339, 7.783, 10), color = "965899" },
			P_996EA9 = {
				id = "rbxassetid://108290614159409",
				center = Vector3.new(0.109, 55.206, 3.825),
				color = "996EA9",
			},
			P_9B923B = { id = "rbxassetid://95548386558786", center = Vector3.new(36.212, 9.619, -6), color = "9B923B" },
			P_9C9062 = {
				id = "rbxassetid://127930843006741",
				center = Vector3.new(-33.015, 0.035, -0.656),
				color = "9C9062",
			},
			P_A474B4 = {
				id = "rbxassetid://122546532173040",
				center = Vector3.new(-0.079, 48.136, 3.729),
				color = "A474B4",
			},
			P_A8A452 = { id = "rbxassetid://117335539414225", center = Vector3.new(36.22, 12.16, -6), color = "A8A452" },
			P_AA7BBB = {
				id = "rbxassetid://125276948739557",
				center = Vector3.new(0.078, 54.786, 3.7),
				color = "AA7BBB",
			},
			P_B0879C = {
				id = "rbxassetid://134330059675258",
				center = Vector3.new(-33.015, 0.32, -0.656),
				color = "B0879C",
			},
			P_ECF5F7 = {
				id = "rbxassetid://120490308077744",
				center = Vector3.new(-33.136, 0.8, -1.229),
				color = "ECF5F7",
			},
		},
		[2] = {
			D_181D00 = {
				id = "rbxassetid://133382258877924",
				center = Vector3.new(0, 43.65, 0),
				color = "181D00",
				variant = "LegoSquaresDeep",
			},
			D_3A3F11 = {
				id = "rbxassetid://99119968800856",
				center = Vector3.new(0, 30.1, -0),
				color = "3A3F11",
				variant = "LegoSquaresDeep",
			},
			D_4E541D = {
				id = "rbxassetid://87800052670661",
				center = Vector3.new(0, 82.15, -0.05),
				color = "4E541D",
				variant = "LegoSquaresDeep",
			},
			D_676D2B = {
				id = "rbxassetid://128734138936746",
				center = Vector3.new(0, 48.75, -0),
				color = "676D2B",
				variant = "LegoSquaresDeep",
			},
			P_007D07 = {
				id = "rbxassetid://75616624342496",
				center = Vector3.new(-0.048, 60.28, 0.802),
				color = "007D07",
			},
			P_03A509 = {
				id = "rbxassetid://101693765546450",
				center = Vector3.new(-0.048, 61.697, 0.802),
				color = "03A509",
			},
			P_18AA1E = {
				id = "rbxassetid://132869451943119",
				center = Vector3.new(-0.013, 62.005, -0.272),
				color = "18AA1E",
			},
			P_211100 = {
				id = "rbxassetid://125802568409394",
				center = Vector3.new(-0.044, 55.616, 0.097),
				color = "211100",
			},
			P_330788 = {
				id = "rbxassetid://123904622023596",
				center = Vector3.new(-32.705, 0.225, 1.263),
				color = "330788",
			},
			P_4B3F06 = {
				id = "rbxassetid://134932914423532",
				center = Vector3.new(-0.044, 56.241, 0.097),
				color = "4B3F06",
			},
			P_5A24A6 = {
				id = "rbxassetid://93096951169774",
				center = Vector3.new(-32.505, 1.29, 1.263),
				color = "5A24A6",
			},
			P_5E5520 = {
				id = "rbxassetid://130827116002361",
				center = Vector3.new(0.044, 56.116, 0.031),
				color = "5E5520",
			},
			P_5E815F = { id = "rbxassetid://112006601313693", center = Vector3.new(0, 85.55, -0.125), color = "5E815F" },
			P_5F3500 = {
				id = "rbxassetid://106132363656220",
				center = Vector3.new(-36.177, 0.325, -6),
				color = "5F3500",
			},
			P_62ABA6 = { id = "rbxassetid://138920845573268", center = Vector3.new(33.09, 0.8, -1), color = "62ABA6" },
			P_711E6A = { id = "rbxassetid://86327035171850", center = Vector3.new(-36.358, 0.96, 10), color = "711E6A" },
			P_754800 = {
				id = "rbxassetid://119246446468506",
				center = Vector3.new(-36.212, 4.532, -6),
				color = "754800",
			},
			P_7D2477 = {
				id = "rbxassetid://130764279795804",
				center = Vector3.new(-0.182, 41.409, 3.864),
				color = "7D2477",
			},
			P_7D2B7A = {
				id = "rbxassetid://121743594237392",
				center = Vector3.new(-36.358, 9.878, 10),
				color = "7D2B7A",
			},
			P_886298 = {
				id = "rbxassetid://88126692288983",
				center = Vector3.new(-36.358, 15.352, 10),
				color = "886298",
			},
			P_9156D4 = {
				id = "rbxassetid://82947594042110",
				center = Vector3.new(-32.956, 2.281, 0.723),
				color = "9156D4",
			},
			P_936AA1 = {
				id = "rbxassetid://135267968289448",
				center = Vector3.new(-36.358, 15.162, 10),
				color = "936AA1",
			},
			P_955E03 = {
				id = "rbxassetid://94729203911384",
				center = Vector3.new(0.016, 4.109, -0.771),
				color = "955E03",
			},
			P_963D96 = {
				id = "rbxassetid://85349154995582",
				center = Vector3.new(-0.121, 50.313, 3.686),
				color = "963D96",
			},
			P_965899 = {
				id = "rbxassetid://73091460773650",
				center = Vector3.new(-35.339, 7.783, 10),
				color = "965899",
			},
			P_996EA9 = {
				id = "rbxassetid://120749457282874",
				center = Vector3.new(-0.109, 55.206, 3.825),
				color = "996EA9",
			},
			P_9B923B = {
				id = "rbxassetid://107002972332486",
				center = Vector3.new(-36.212, 9.619, -6),
				color = "9B923B",
			},
			P_9C9062 = {
				id = "rbxassetid://130057594475478",
				center = Vector3.new(33.015, 0.035, -0.656),
				color = "9C9062",
			},
			P_A474B4 = {
				id = "rbxassetid://111636925922571",
				center = Vector3.new(0.079, 48.136, 3.729),
				color = "A474B4",
			},
			P_A8A452 = { id = "rbxassetid://74226937689341", center = Vector3.new(-36.22, 12.16, -6), color = "A8A452" },
			P_AA7BBB = {
				id = "rbxassetid://77115405048886",
				center = Vector3.new(-0.078, 54.786, 3.7),
				color = "AA7BBB",
			},
			P_B0879C = {
				id = "rbxassetid://96658152085605",
				center = Vector3.new(33.015, 0.32, -0.656),
				color = "B0879C",
			},
			P_ECF5F7 = {
				id = "rbxassetid://110350087569235",
				center = Vector3.new(33.136, 0.8, -1.229),
				color = "ECF5F7",
			},
		},
	},
	[12] = {
		[0] = {
			D_00061F = {
				id = "rbxassetid://132580051925251",
				center = Vector3.new(0, 17.25, 0),
				color = "00061F",
				variant = "LegoSquaresDeep",
			},
			D_000A33 = {
				id = "rbxassetid://96790250170714",
				center = Vector3.new(0, 34.85, 0),
				color = "000A33",
				variant = "LegoSquaresDeep",
			},
			D_00122A = {
				id = "rbxassetid://116746135872088",
				center = Vector3.new(0, 30.35, 0),
				color = "00122A",
				variant = "LegoSquaresDeep",
			},
			D_001245 = {
				id = "rbxassetid://93263935590048",
				center = Vector3.new(0, 47.55, 0.05),
				color = "001245",
				variant = "LegoSquaresDeep",
			},
			D_001F59 = {
				id = "rbxassetid://122575963443643",
				center = Vector3.new(0, 38.55, 0),
				color = "001F59",
				variant = "LegoSquaresDeep",
			},
			P_004211 = {
				id = "rbxassetid://120659999987676",
				center = Vector3.new(1.925, 1.4, 2.475),
				color = "004211",
			},
			P_0196A0 = { id = "rbxassetid://72713666958598", center = Vector3.new(0, 63.3, 0.125), color = "0196A0" },
			P_02ADB6 = { id = "rbxassetid://128084127563706", center = Vector3.new(38, 0.6, -2), color = "02ADB6" },
			P_04BBBD = {
				id = "rbxassetid://122994509496629",
				center = Vector3.new(38.041, 1.6, -2.027),
				color = "04BBBD",
			},
			P_06B3BB = {
				id = "rbxassetid://73030673385558",
				center = Vector3.new(-0.175, 67.625, -0.135),
				color = "06B3BB",
			},
			P_089AA8 = { id = "rbxassetid://90267349498686", center = Vector3.new(0, 28.9, 1.2), color = "089AA8" },
			P_83C29A = {
				id = "rbxassetid://72048774931050",
				center = Vector3.new(0.48, 1.898, -4.405),
				color = "83C29A",
			},
		},
		[1] = {
			D_00061F = {
				id = "rbxassetid://76634168017520",
				center = Vector3.new(0, 17.25, 0),
				color = "00061F",
				variant = "LegoSquaresDeep",
			},
			D_000A33 = {
				id = "rbxassetid://120747161797529",
				center = Vector3.new(0, 34.85, -0),
				color = "000A33",
				variant = "LegoSquaresDeep",
			},
			D_00122A = {
				id = "rbxassetid://116746135872088",
				center = Vector3.new(0, 30.35, 0),
				color = "00122A",
				variant = "LegoSquaresDeep",
			},
			D_001245 = {
				id = "rbxassetid://135033393399686",
				center = Vector3.new(0, 47.55, 0),
				color = "001245",
				variant = "LegoSquaresDeep",
			},
			D_001F59 = {
				id = "rbxassetid://125992286539304",
				center = Vector3.new(0, 38.55, 0),
				color = "001F59",
				variant = "LegoSquaresDeep",
			},
			P_004211 = {
				id = "rbxassetid://71974678705708",
				center = Vector3.new(-1.925, 1.4, 2.475),
				color = "004211",
			},
			P_0196A0 = { id = "rbxassetid://95128076190478", center = Vector3.new(0, 63.3, 0), color = "0196A0" },
			P_02ADB6 = { id = "rbxassetid://128084127563706", center = Vector3.new(-38, 0.6, -2), color = "02ADB6" },
			P_04BBBD = {
				id = "rbxassetid://122994509496629",
				center = Vector3.new(-38.041, 1.6, -2.027),
				color = "04BBBD",
			},
			P_06B3BB = {
				id = "rbxassetid://125580673922615",
				center = Vector3.new(-0.245, 67.615, -0.885),
				color = "06B3BB",
			},
			P_089AA8 = { id = "rbxassetid://114060326777234", center = Vector3.new(0, 30.15, 0.35), color = "089AA8" },
			P_83C29A = {
				id = "rbxassetid://105142483343479",
				center = Vector3.new(-0.48, 1.898, -4.405),
				color = "83C29A",
			},
		},
		[2] = {
			D_00061F = {
				id = "rbxassetid://76634168017520",
				center = Vector3.new(0, 17.25, 0),
				color = "00061F",
				variant = "LegoSquaresDeep",
			},
			D_000A33 = {
				id = "rbxassetid://129981017498990",
				center = Vector3.new(0, 34.85, 0),
				color = "000A33",
				variant = "LegoSquaresDeep",
			},
			D_00122A = {
				id = "rbxassetid://116746135872088",
				center = Vector3.new(0, 30.35, 0),
				color = "00122A",
				variant = "LegoSquaresDeep",
			},
			D_001245 = {
				id = "rbxassetid://131142601319801",
				center = Vector3.new(0, 47.55, 0),
				color = "001245",
				variant = "LegoSquaresDeep",
			},
			D_001F59 = {
				id = "rbxassetid://125992286539304",
				center = Vector3.new(0, 38.55, 0),
				color = "001F59",
				variant = "LegoSquaresDeep",
			},
			P_004211 = {
				id = "rbxassetid://120659999987676",
				center = Vector3.new(1.925, 1.4, 2.475),
				color = "004211",
			},
			P_0196A0 = { id = "rbxassetid://132257459094857", center = Vector3.new(0, 63.3, 0), color = "0196A0" },
			P_02ADB6 = { id = "rbxassetid://128084127563706", center = Vector3.new(38, 0.6, -2), color = "02ADB6" },
			P_04BBBD = {
				id = "rbxassetid://122994509496629",
				center = Vector3.new(38.041, 1.6, -2.027),
				color = "04BBBD",
			},
			P_06B3BB = {
				id = "rbxassetid://84938370611113",
				center = Vector3.new(0.785, 67.625, 0.695),
				color = "06B3BB",
			},
			P_089AA8 = { id = "rbxassetid://135195777678842", center = Vector3.new(0, 29.55, -0.7), color = "089AA8" },
			P_83C29A = {
				id = "rbxassetid://72048774931050",
				center = Vector3.new(0.48, 1.898, -4.405),
				color = "83C29A",
			},
		},
	},
} :: { [number]: { [number]: { [string]: MeshRef } } }

CanyonMeshes.PieceCollide = {
	[5] = {
		[0] = {
			{ center = Vector3.new(-34.4, 5.25, 18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(-34.4, 5.25, -18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(34.4, 5.25, 18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(34.4, 5.25, -18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(-36.3, 10.783, 4), size = Vector3.new(6.9, 21.565, 9.957) },
			{ center = Vector3.new(37.5, 8.583, 10), size = Vector3.new(2.822, 17.165, 10.157) },
			{ center = Vector3.new(34.5, 5.85, -6), size = Vector3.new(7.2, 11.7, 7.2) },
			{ center = Vector3.new(-34, 2.1, 0), size = Vector3.new(3.3, 4.2, 3.3) },
			{ center = Vector3.new(-47, 52.225, -6), size = Vector3.new(3.2, 19.85, 3.2) },
			{ center = Vector3.new(47, 52.225, 16), size = Vector3.new(3.2, 19.85, 3.2) },
			{ center = Vector3.new(-61.3, 89.35, 0), size = Vector3.new(2.6, 16.899, 2.6) },
			{ center = Vector3.new(61.3, 89.35, -12), size = Vector3.new(2.6, 16.9, 2.6) },
			{ center = Vector3.new(47, 50.888, -16), size = Vector3.new(3.403, 17.177, 10.035) },
			{ center = Vector3.new(-61, 89.489, 16), size = Vector3.new(2.8, 17.178, 9.247) },
			{ center = Vector3.new(-61, 89.489, -16), size = Vector3.new(2.8, 17.178, 9.842) },
		},
		[1] = {
			{ center = Vector3.new(-34.4, 5.25, 18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(-34.4, 5.25, -18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(34.4, 5.25, 18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(34.4, 5.25, -18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(-37.5, 8.583, 10), size = Vector3.new(2.822, 17.165, 10.157) },
			{ center = Vector3.new(36.3, 10.783, 4), size = Vector3.new(6.9, 21.565, 9.957) },
			{ center = Vector3.new(-34.5, 5.85, -6), size = Vector3.new(7.2, 11.7, 7.2) },
			{ center = Vector3.new(34, 2.1, 0), size = Vector3.new(3.3, 4.2, 3.3) },
			{ center = Vector3.new(-47, 52.225, 16), size = Vector3.new(3.2, 19.85, 3.2) },
			{ center = Vector3.new(47, 52.225, -6), size = Vector3.new(3.2, 19.85, 3.2) },
			{ center = Vector3.new(-61.3, 89.35, -12), size = Vector3.new(2.6, 16.9, 2.6) },
			{ center = Vector3.new(61.3, 89.35, 0), size = Vector3.new(2.6, 16.899, 2.6) },
			{ center = Vector3.new(-47, 50.888, -16), size = Vector3.new(3.403, 17.177, 10.035) },
			{ center = Vector3.new(61, 89.489, 16), size = Vector3.new(2.8, 17.178, 9.247) },
			{ center = Vector3.new(61, 89.489, -16), size = Vector3.new(2.8, 17.178, 9.842) },
		},
		[2] = {
			{ center = Vector3.new(-34.4, 5.25, 18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(-34.4, 5.25, -18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(34.4, 5.25, 18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(34.4, 5.25, -18), size = Vector3.new(4.7, 10.5, 1.95) },
			{ center = Vector3.new(-36.3, 10.783, 4), size = Vector3.new(6.9, 21.565, 9.957) },
			{ center = Vector3.new(37.5, 8.583, 10), size = Vector3.new(2.822, 17.165, 10.157) },
			{ center = Vector3.new(34.5, 5.85, -6), size = Vector3.new(7.2, 11.7, 7.2) },
			{ center = Vector3.new(-34, 2.1, 0), size = Vector3.new(3.3, 4.2, 3.3) },
			{ center = Vector3.new(-47, 52.225, -6), size = Vector3.new(3.2, 19.85, 3.2) },
			{ center = Vector3.new(47, 52.225, 16), size = Vector3.new(3.2, 19.85, 3.2) },
			{ center = Vector3.new(-61.3, 89.35, 0), size = Vector3.new(2.6, 16.899, 2.6) },
			{ center = Vector3.new(61.3, 89.35, -12), size = Vector3.new(2.6, 16.9, 2.6) },
			{ center = Vector3.new(47, 50.888, -16), size = Vector3.new(3.403, 17.177, 10.035) },
			{ center = Vector3.new(-61, 89.489, 16), size = Vector3.new(2.8, 17.178, 9.247) },
			{ center = Vector3.new(-61, 89.489, -16), size = Vector3.new(2.8, 17.178, 9.842) },
		},
	},
	[6] = {
		[0] = {
			{ center = Vector3.new(-32.988, 8.789, 15.689), size = Vector3.new(13.413, 17.578, 20.209) },
			{ center = Vector3.new(33.31, 8.789, -5.707), size = Vector3.new(12.768, 17.578, 19.028) },
			{ center = Vector3.new(-36.041, 5.15, -14.071), size = Vector3.new(7.173, 10.3, 10.344) },
			{ center = Vector3.new(36.041, 5.15, 12.071), size = Vector3.new(7.173, 10.3, 10.344) },
			{ center = Vector3.new(-34.435, 10.642, -0.66), size = Vector3.new(10.401, 21.284, 15.43) },
			{ center = Vector3.new(34.284, 10.642, -19.995), size = Vector3.new(10.599, 21.284, 17.079) },
			{ center = Vector3.new(-44.221, 48.908, 20.001), size = Vector3.new(15.657, 17.817, 16.035) },
			{ center = Vector3.new(-44.065, 48.909, -11.299), size = Vector3.new(13.875, 17.817, 13.722) },
			{ center = Vector3.new(44.21, 48.908, 20.169), size = Vector3.new(16.873, 17.817, 16.544) },
			{ center = Vector3.new(44.164, 48.909, -10.995), size = Vector3.new(14.667, 17.818, 15.332) },
			{ center = Vector3.new(-43.6, 45.381, 7), size = Vector3.new(13.943, 10.762, 13.943) },
			{ center = Vector3.new(-43.6, 45.381, -22), size = Vector3.new(14.124, 10.762, 14.124) },
			{ center = Vector3.new(43.6, 45.381, 7), size = Vector3.new(14.021, 10.762, 14.021) },
			{ center = Vector3.new(43.6, 45.381, -22), size = Vector3.new(13.897, 10.762, 13.897) },
			{ center = Vector3.new(-68.569, 91.33, 4.183), size = Vector3.new(17.757, 19.66, 16.833) },
			{ center = Vector3.new(68.305, 91.33, 3.828), size = Vector3.new(17.362, 19.66, 17.602) },
			{ center = Vector3.new(-89.573, 131.123, 14.003), size = Vector3.new(17.618, 17.046, 19.503) },
			{ center = Vector3.new(-90.004, 131.124, -16.293), size = Vector3.new(17.753, 17.047, 17.25) },
			{ center = Vector3.new(89.381, 131.123, 13.596), size = Vector3.new(19.235, 17.047, 18.942) },
			{ center = Vector3.new(89.748, 131.124, -15.999), size = Vector3.new(17.279, 17.048, 18.916) },
			{ center = Vector3.new(-36.2, 6.05, -20), size = Vector3.new(7, 12.2, 12.3) },
		},
		[1] = {
			{ center = Vector3.new(-33.31, 8.789, -5.707), size = Vector3.new(12.768, 17.578, 19.028) },
			{ center = Vector3.new(32.988, 8.789, 15.689), size = Vector3.new(13.413, 17.578, 20.209) },
			{ center = Vector3.new(-36.041, 5.15, 12.071), size = Vector3.new(7.173, 10.3, 10.344) },
			{ center = Vector3.new(36.041, 5.15, -14.071), size = Vector3.new(7.173, 10.3, 10.344) },
			{ center = Vector3.new(-34.284, 10.642, -19.995), size = Vector3.new(10.599, 21.284, 17.079) },
			{ center = Vector3.new(34.435, 10.642, -0.66), size = Vector3.new(10.401, 21.284, 15.43) },
			{ center = Vector3.new(-44.21, 48.908, 20.169), size = Vector3.new(16.873, 17.817, 16.544) },
			{ center = Vector3.new(-44.164, 48.909, -10.995), size = Vector3.new(14.667, 17.818, 15.332) },
			{ center = Vector3.new(44.221, 48.908, 20.001), size = Vector3.new(15.657, 17.817, 16.035) },
			{ center = Vector3.new(44.065, 48.909, -11.299), size = Vector3.new(13.875, 17.817, 13.722) },
			{ center = Vector3.new(-43.6, 45.381, 7), size = Vector3.new(14.021, 10.762, 14.021) },
			{ center = Vector3.new(-43.6, 45.381, -22), size = Vector3.new(13.897, 10.762, 13.897) },
			{ center = Vector3.new(43.6, 45.381, 7), size = Vector3.new(13.943, 10.762, 13.943) },
			{ center = Vector3.new(43.6, 45.381, -22), size = Vector3.new(14.124, 10.762, 14.124) },
			{ center = Vector3.new(-68.305, 91.33, 3.828), size = Vector3.new(17.362, 19.66, 17.602) },
			{ center = Vector3.new(68.569, 91.33, 4.183), size = Vector3.new(17.757, 19.66, 16.833) },
			{ center = Vector3.new(-89.381, 131.123, 13.596), size = Vector3.new(19.235, 17.047, 18.942) },
			{ center = Vector3.new(-89.748, 131.124, -15.999), size = Vector3.new(17.279, 17.048, 18.916) },
			{ center = Vector3.new(89.573, 131.123, 14.003), size = Vector3.new(17.618, 17.046, 19.503) },
			{ center = Vector3.new(90.004, 131.124, -16.293), size = Vector3.new(17.753, 17.047, 17.25) },
			{ center = Vector3.new(36.2, 6.05, -20), size = Vector3.new(7, 12.2, 12.3) },
		},
		[2] = {
			{ center = Vector3.new(-32.988, 8.789, 15.689), size = Vector3.new(13.413, 17.578, 20.209) },
			{ center = Vector3.new(33.31, 8.789, -5.707), size = Vector3.new(12.768, 17.578, 19.028) },
			{ center = Vector3.new(-36.041, 5.15, -14.071), size = Vector3.new(7.173, 10.3, 10.344) },
			{ center = Vector3.new(36.041, 5.15, 12.071), size = Vector3.new(7.173, 10.3, 10.344) },
			{ center = Vector3.new(-34.435, 10.642, -0.66), size = Vector3.new(10.401, 21.284, 15.43) },
			{ center = Vector3.new(34.284, 10.642, -19.995), size = Vector3.new(10.599, 21.284, 17.079) },
			{ center = Vector3.new(-44.221, 48.908, 20.001), size = Vector3.new(15.657, 17.817, 16.035) },
			{ center = Vector3.new(-44.065, 48.909, -11.299), size = Vector3.new(13.875, 17.817, 13.722) },
			{ center = Vector3.new(44.21, 48.908, 20.169), size = Vector3.new(16.873, 17.817, 16.544) },
			{ center = Vector3.new(44.164, 48.909, -10.995), size = Vector3.new(14.667, 17.818, 15.332) },
			{ center = Vector3.new(-43.6, 45.381, 7), size = Vector3.new(13.943, 10.762, 13.943) },
			{ center = Vector3.new(-43.6, 45.381, -22), size = Vector3.new(14.124, 10.762, 14.124) },
			{ center = Vector3.new(43.6, 45.381, 7), size = Vector3.new(14.021, 10.762, 14.021) },
			{ center = Vector3.new(43.6, 45.381, -22), size = Vector3.new(13.897, 10.762, 13.897) },
			{ center = Vector3.new(-68.569, 91.33, 4.183), size = Vector3.new(17.757, 19.66, 16.833) },
			{ center = Vector3.new(68.305, 91.33, 3.828), size = Vector3.new(17.362, 19.66, 17.602) },
			{ center = Vector3.new(-89.573, 131.123, 14.003), size = Vector3.new(17.618, 17.046, 19.503) },
			{ center = Vector3.new(-90.004, 131.124, -16.293), size = Vector3.new(17.753, 17.047, 17.25) },
			{ center = Vector3.new(89.381, 131.123, 13.596), size = Vector3.new(19.235, 17.047, 18.942) },
			{ center = Vector3.new(89.748, 131.124, -15.999), size = Vector3.new(17.279, 17.048, 18.916) },
			{ center = Vector3.new(-36.2, 6.05, -20), size = Vector3.new(7, 12.2, 12.3) },
		},
	},
	[7] = {
		[0] = {
			{ center = Vector3.new(-37, 7.195, 4.5), size = Vector3.new(2.9, 14.39, 2.9) },
			{ center = Vector3.new(37, 7.195, 4.5), size = Vector3.new(2.9, 14.39, 2.9) },
			{ center = Vector3.new(-34.8, 9.2, -16), size = Vector3.new(9.6, 18.4, 17.7) },
			{ center = Vector3.new(-46, 43.35, 12), size = Vector3.new(18.7, 6.7, 13.09) },
			{ center = Vector3.new(46, 43.35, -12), size = Vector3.new(18.7, 6.7, 13.09) },
			{ center = Vector3.new(91.9, 130.65, 0), size = Vector3.new(17, 21.3, 17.4) },
		},
		[1] = {
			{ center = Vector3.new(-37, 7.195, 4.5), size = Vector3.new(2.9, 14.39, 2.9) },
			{ center = Vector3.new(37, 7.195, 4.5), size = Vector3.new(2.9, 14.39, 2.9) },
			{ center = Vector3.new(34.8, 9.2, -16), size = Vector3.new(9.6, 18.4, 17.7) },
			{ center = Vector3.new(-46, 43.35, -12), size = Vector3.new(18.7, 6.7, 13.09) },
			{ center = Vector3.new(46, 43.35, 12), size = Vector3.new(18.7, 6.7, 13.09) },
			{ center = Vector3.new(-91.9, 130.65, 0), size = Vector3.new(17, 21.3, 17.4) },
		},
		[2] = {
			{ center = Vector3.new(-37, 7.195, 4.5), size = Vector3.new(2.9, 14.39, 2.9) },
			{ center = Vector3.new(37, 7.195, 4.5), size = Vector3.new(2.9, 14.39, 2.9) },
			{ center = Vector3.new(-34.8, 9.2, -16), size = Vector3.new(9.6, 18.4, 17.7) },
			{ center = Vector3.new(-46, 43.35, 12), size = Vector3.new(18.7, 6.7, 13.09) },
			{ center = Vector3.new(46, 43.35, -12), size = Vector3.new(18.7, 6.7, 13.09) },
			{ center = Vector3.new(91.9, 130.65, 0), size = Vector3.new(17, 21.3, 17.4) },
		},
	},
	[8] = {
		[0] = {
			{ center = Vector3.new(-36.2, 1.55, 16.9), size = Vector3.new(1.803, 3.1, 8.176) },
			{ center = Vector3.new(-37.8, 2.75, 3.1), size = Vector3.new(3.87, 5.5, 4.3) },
			{ center = Vector3.new(-37.5, 3.05, -3), size = Vector3.new(2.025, 6.1, 7.25) },
			{ center = Vector3.new(-37, 20.2, -16), size = Vector3.new(5, 40.4, 14.1) },
			{ center = Vector3.new(-32, 4.35, -17), size = Vector3.new(9.88, 8.7, 13) },
			{ center = Vector3.new(31, 9.6, -6), size = Vector3.new(5.46, 19.2, 7.8) },
			{ center = Vector3.new(35, 4.65, -19), size = Vector3.new(6.44, 9.3, 9.2) },
			{ center = Vector3.new(-42, 43.8, 19.5), size = Vector3.new(1.782, 6.8, 8.079) },
			{ center = Vector3.new(-42, 45.15, 10.5), size = Vector3.new(1.975, 9.5, 8.955) },
			{ center = Vector3.new(-42, 42.05, 1.7), size = Vector3.new(1.96, 3.3, 2.8) },
		},
		[1] = {
			{ center = Vector3.new(36.2, 1.55, 16.9), size = Vector3.new(1.803, 3.1, 8.176) },
			{ center = Vector3.new(37.8, 2.75, 3.1), size = Vector3.new(3.87, 5.5, 4.3) },
			{ center = Vector3.new(37.5, 3.05, -3), size = Vector3.new(2.025, 6.1, 7.25) },
			{ center = Vector3.new(37, 20.2, -16), size = Vector3.new(5, 40.4, 14.1) },
			{ center = Vector3.new(32, 4.35, -17), size = Vector3.new(9.88, 8.7, 13) },
			{ center = Vector3.new(-31, 9.6, -6), size = Vector3.new(5.46, 19.2, 7.8) },
			{ center = Vector3.new(-35, 4.65, -19), size = Vector3.new(6.44, 9.3, 9.2) },
			{ center = Vector3.new(42, 43.8, 19.5), size = Vector3.new(1.782, 6.8, 8.079) },
			{ center = Vector3.new(42, 45.15, 10.5), size = Vector3.new(1.975, 9.5, 8.955) },
			{ center = Vector3.new(42, 42.05, 1.7), size = Vector3.new(1.96, 3.3, 2.8) },
		},
		[2] = {
			{ center = Vector3.new(-36.2, 1.55, 16.9), size = Vector3.new(1.803, 3.1, 8.176) },
			{ center = Vector3.new(-37.8, 2.75, 3.1), size = Vector3.new(3.87, 5.5, 4.3) },
			{ center = Vector3.new(-37.5, 3.05, -3), size = Vector3.new(2.025, 6.1, 7.25) },
			{ center = Vector3.new(-37, 20.2, -16), size = Vector3.new(5, 40.4, 14.1) },
			{ center = Vector3.new(-32, 4.35, -17), size = Vector3.new(9.88, 8.7, 13) },
			{ center = Vector3.new(31, 9.6, -6), size = Vector3.new(5.46, 19.2, 7.8) },
			{ center = Vector3.new(35, 4.65, -19), size = Vector3.new(6.44, 9.3, 9.2) },
			{ center = Vector3.new(-42, 43.8, 19.5), size = Vector3.new(1.782, 6.8, 8.079) },
			{ center = Vector3.new(-42, 45.15, 10.5), size = Vector3.new(1.975, 9.5, 8.955) },
			{ center = Vector3.new(-42, 42.05, 1.7), size = Vector3.new(1.96, 3.3, 2.8) },
		},
	},
	[9] = {
		[0] = {
			{ center = Vector3.new(-38.5, 6.676, 19), size = Vector3.new(2.4, 13.351, 2.4) },
			{ center = Vector3.new(-38.5, 7.062, -17), size = Vector3.new(2.4, 14.125, 2.4) },
			{ center = Vector3.new(38.5, 6.841, -19), size = Vector3.new(2.4, 13.683, 2.4) },
			{ center = Vector3.new(-38.5, 7.475, 1), size = Vector3.new(2.4, 14.95, 2.4) },
			{ center = Vector3.new(38.5, 7.475, -4), size = Vector3.new(2.4, 14.95, 2.4) },
			{ center = Vector3.new(37, 4, 15), size = Vector3.new(2.4, 8, 2.4) },
			{ center = Vector3.new(-38.5, 2.45, -8), size = Vector3.new(3.6, 4.9, 3.24) },
			{ center = Vector3.new(-47, 51.325, 4), size = Vector3.new(2.4, 20.65, 2.4) },
			{ center = Vector3.new(47, 51.325, -10), size = Vector3.new(2.4, 20.65, 2.4) },
			{ center = Vector3.new(-47, 45.075, -14), size = Vector3.new(2.4, 8.15, 2.4) },
			{ center = Vector3.new(47, 45.075, 16), size = Vector3.new(2.4, 8.15, 2.4) },
			{ center = Vector3.new(-67, 88.607, -12), size = Vector3.new(2.4, 14.614, 2.4) },
			{ center = Vector3.new(67, 88.607, 12), size = Vector3.new(2.4, 14.614, 2.4) },
			{ center = Vector3.new(-86, 128.322, 14), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(-86, 128.322, -10), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(86, 128.322, 2), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(-86, 128.323, 0), size = Vector3.new(2.4, 12.845, 2.4) },
			{ center = Vector3.new(86, 128.323, -16), size = Vector3.new(2.4, 12.845, 2.4) },
		},
		[1] = {
			{ center = Vector3.new(-38.5, 6.841, -19), size = Vector3.new(2.4, 13.683, 2.4) },
			{ center = Vector3.new(38.5, 6.676, 19), size = Vector3.new(2.4, 13.351, 2.4) },
			{ center = Vector3.new(38.5, 7.062, -17), size = Vector3.new(2.4, 14.125, 2.4) },
			{ center = Vector3.new(-38.5, 7.475, -4), size = Vector3.new(2.4, 14.95, 2.4) },
			{ center = Vector3.new(38.5, 7.475, 1), size = Vector3.new(2.4, 14.95, 2.4) },
			{ center = Vector3.new(-37, 4, 15), size = Vector3.new(2.4, 8, 2.4) },
			{ center = Vector3.new(38.5, 2.45, -8), size = Vector3.new(3.6, 4.9, 3.24) },
			{ center = Vector3.new(-47, 51.325, -10), size = Vector3.new(2.4, 20.65, 2.4) },
			{ center = Vector3.new(47, 51.325, 4), size = Vector3.new(2.4, 20.65, 2.4) },
			{ center = Vector3.new(-47, 45.075, 16), size = Vector3.new(2.4, 8.15, 2.4) },
			{ center = Vector3.new(47, 45.075, -14), size = Vector3.new(2.4, 8.15, 2.4) },
			{ center = Vector3.new(-67, 88.607, 12), size = Vector3.new(2.4, 14.614, 2.4) },
			{ center = Vector3.new(67, 88.607, -12), size = Vector3.new(2.4, 14.614, 2.4) },
			{ center = Vector3.new(-86, 128.322, 2), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(86, 128.322, 14), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(86, 128.322, -10), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(-86, 128.323, -16), size = Vector3.new(2.4, 12.845, 2.4) },
			{ center = Vector3.new(86, 128.323, 0), size = Vector3.new(2.4, 12.845, 2.4) },
		},
		[2] = {
			{ center = Vector3.new(-38.5, 6.676, 19), size = Vector3.new(2.4, 13.351, 2.4) },
			{ center = Vector3.new(-38.5, 7.062, -17), size = Vector3.new(2.4, 14.125, 2.4) },
			{ center = Vector3.new(38.5, 6.841, -19), size = Vector3.new(2.4, 13.683, 2.4) },
			{ center = Vector3.new(-38.5, 7.475, 1), size = Vector3.new(2.4, 14.95, 2.4) },
			{ center = Vector3.new(38.5, 7.475, -4), size = Vector3.new(2.4, 14.95, 2.4) },
			{ center = Vector3.new(37, 4, 15), size = Vector3.new(2.4, 8, 2.4) },
			{ center = Vector3.new(-38.5, 2.45, -8), size = Vector3.new(3.6, 4.9, 3.24) },
			{ center = Vector3.new(-47, 51.325, 4), size = Vector3.new(2.4, 20.65, 2.4) },
			{ center = Vector3.new(47, 51.325, -10), size = Vector3.new(2.4, 20.65, 2.4) },
			{ center = Vector3.new(-47, 45.075, -14), size = Vector3.new(2.4, 8.15, 2.4) },
			{ center = Vector3.new(47, 45.075, 16), size = Vector3.new(2.4, 8.15, 2.4) },
			{ center = Vector3.new(-67, 88.607, -12), size = Vector3.new(2.4, 14.614, 2.4) },
			{ center = Vector3.new(67, 88.607, 12), size = Vector3.new(2.4, 14.614, 2.4) },
			{ center = Vector3.new(-86, 128.322, 14), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(-86, 128.322, -10), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(86, 128.322, 2), size = Vector3.new(2.4, 12.844, 2.4) },
			{ center = Vector3.new(-86, 128.323, 0), size = Vector3.new(2.4, 12.845, 2.4) },
			{ center = Vector3.new(86, 128.323, -16), size = Vector3.new(2.4, 12.845, 2.4) },
		},
	},
	[10] = {
		[0] = {
			{ center = Vector3.new(-35, 3.5, 14), size = Vector3.new(8.36, 7, 11) },
			{ center = Vector3.new(-35, 3.5, -10), size = Vector3.new(8.36, 7, 11) },
			{ center = Vector3.new(33.4, 2.05, 2), size = Vector3.new(8.8, 4.1, 8.8) },
			{ center = Vector3.new(-43.6, 44.4, -6), size = Vector3.new(3.8, 7.2, 3.8) },
			{ center = Vector3.new(-63, 77.5, 10), size = Vector3.new(2.4, 4, 2.4) },
			{ center = Vector3.new(63, 77.5, -12), size = Vector3.new(2.4, 4, 2.4) },
			{ center = Vector3.new(-80, 109.8, -6), size = Vector3.new(3, 4, 3) },
			{ center = Vector3.new(80, 109.8, 16), size = Vector3.new(3, 4, 3) },
		},
		[1] = {
			{ center = Vector3.new(35, 3.5, 14), size = Vector3.new(8.36, 7, 11) },
			{ center = Vector3.new(35, 3.5, -10), size = Vector3.new(8.36, 7, 11) },
			{ center = Vector3.new(-33.4, 2.05, 2), size = Vector3.new(8.8, 4.1, 8.8) },
			{ center = Vector3.new(43.6, 44.4, -6), size = Vector3.new(3.8, 7.2, 3.8) },
			{ center = Vector3.new(-63, 77.5, -12), size = Vector3.new(2.4, 4, 2.4) },
			{ center = Vector3.new(63, 77.5, 10), size = Vector3.new(2.4, 4, 2.4) },
			{ center = Vector3.new(-80, 109.8, 16), size = Vector3.new(3, 4, 3) },
			{ center = Vector3.new(80, 109.8, -6), size = Vector3.new(3, 4, 3) },
		},
		[2] = {
			{ center = Vector3.new(-35, 3.5, 14), size = Vector3.new(8.36, 7, 11) },
			{ center = Vector3.new(-35, 3.5, -10), size = Vector3.new(8.36, 7, 11) },
			{ center = Vector3.new(33.4, 2.05, 2), size = Vector3.new(8.8, 4.1, 8.8) },
			{ center = Vector3.new(-43.6, 44.4, -6), size = Vector3.new(3.8, 7.2, 3.8) },
			{ center = Vector3.new(-63, 77.5, 10), size = Vector3.new(2.4, 4, 2.4) },
			{ center = Vector3.new(63, 77.5, -12), size = Vector3.new(2.4, 4, 2.4) },
			{ center = Vector3.new(-80, 109.8, -6), size = Vector3.new(3, 4, 3) },
			{ center = Vector3.new(80, 109.8, 16), size = Vector3.new(3, 4, 3) },
		},
	},
	[11] = {
		[0] = {
			{ center = Vector3.new(-36.358, 9.669, 10), size = Vector3.new(3.507, 19.238, 18.922) },
			{ center = Vector3.new(-36.177, 7.68, -6), size = Vector3.new(7.045, 15.26, 13.433) },
			{ center = Vector3.new(35.071, 5.664, 15.327), size = Vector3.new(8.884, 11.229, 8.884) },
			{ center = Vector3.new(34.634, 9.275, -5.72), size = Vector3.new(10.133, 18.449, 11.917) },
			{ center = Vector3.new(-50.459, 48.925, 16), size = Vector3.new(3.146, 16.95, 18.114) },
			{ center = Vector3.new(-50.461, 50.432, -8), size = Vector3.new(3.689, 19.964, 19.371) },
			{ center = Vector3.new(50.46, 49.378, 16), size = Vector3.new(2.415, 17.856, 16.939) },
			{ center = Vector3.new(50.462, 48.535, -8), size = Vector3.new(2.958, 16.171, 18.196) },
			{ center = Vector3.new(-55.771, 51.388, 2.272), size = Vector3.new(11.568, 21.876, 11.568) },
			{ center = Vector3.new(55.819, 49.526, -12.226), size = Vector3.new(11.88, 18.151, 11.88) },
			{ center = Vector3.new(-84.632, 103.078, -11.772), size = Vector3.new(11.863, 20.056, 11.864) },
			{ center = Vector3.new(84.611, 103.716, 11.749), size = Vector3.new(11.713, 21.331, 11.713) },
		},
		[1] = {
			{ center = Vector3.new(36.358, 9.669, 10), size = Vector3.new(3.507, 19.238, 18.922) },
			{ center = Vector3.new(36.177, 7.68, -6), size = Vector3.new(7.045, 15.26, 13.433) },
			{ center = Vector3.new(-35.071, 5.664, 15.327), size = Vector3.new(8.884, 11.229, 8.884) },
			{ center = Vector3.new(-34.634, 9.275, -5.72), size = Vector3.new(10.133, 18.449, 11.917) },
			{ center = Vector3.new(-50.46, 49.378, 16), size = Vector3.new(2.415, 17.856, 16.939) },
			{ center = Vector3.new(-50.462, 48.535, -8), size = Vector3.new(2.958, 16.171, 18.196) },
			{ center = Vector3.new(50.459, 48.925, 16), size = Vector3.new(3.146, 16.95, 18.114) },
			{ center = Vector3.new(50.461, 50.432, -8), size = Vector3.new(3.689, 19.964, 19.371) },
			{ center = Vector3.new(-55.819, 49.526, -12.226), size = Vector3.new(11.88, 18.151, 11.88) },
			{ center = Vector3.new(55.771, 51.388, 2.272), size = Vector3.new(11.568, 21.876, 11.568) },
			{ center = Vector3.new(-84.611, 103.716, 11.749), size = Vector3.new(11.713, 21.331, 11.713) },
			{ center = Vector3.new(84.632, 103.078, -11.772), size = Vector3.new(11.863, 20.056, 11.864) },
		},
		[2] = {
			{ center = Vector3.new(-36.358, 9.669, 10), size = Vector3.new(3.507, 19.238, 18.922) },
			{ center = Vector3.new(-36.177, 7.68, -6), size = Vector3.new(7.045, 15.26, 13.433) },
			{ center = Vector3.new(35.071, 5.664, 15.327), size = Vector3.new(8.884, 11.229, 8.884) },
			{ center = Vector3.new(34.634, 9.275, -5.72), size = Vector3.new(10.133, 18.449, 11.917) },
			{ center = Vector3.new(-50.459, 48.925, 16), size = Vector3.new(3.146, 16.95, 18.114) },
			{ center = Vector3.new(-50.461, 50.432, -8), size = Vector3.new(3.689, 19.964, 19.371) },
			{ center = Vector3.new(50.46, 49.378, 16), size = Vector3.new(2.415, 17.856, 16.939) },
			{ center = Vector3.new(50.462, 48.535, -8), size = Vector3.new(2.958, 16.171, 18.196) },
			{ center = Vector3.new(-55.771, 51.388, 2.272), size = Vector3.new(11.568, 21.876, 11.568) },
			{ center = Vector3.new(55.819, 49.526, -12.226), size = Vector3.new(11.88, 18.151, 11.88) },
			{ center = Vector3.new(-84.632, 103.078, -11.772), size = Vector3.new(11.863, 20.056, 11.864) },
			{ center = Vector3.new(84.611, 103.716, 11.749), size = Vector3.new(11.713, 21.331, 11.713) },
		},
	},
	[12] = {
		[0] = {
			{ center = Vector3.new(-32.05, 1.898, 0), size = Vector3.new(2.98, 3.796, 2.98) },
		},
		[1] = {
			{ center = Vector3.new(32.05, 1.898, 0), size = Vector3.new(2.98, 3.796, 2.98) },
		},
		[2] = {
			{ center = Vector3.new(-32.05, 1.898, 0), size = Vector3.new(2.98, 3.796, 2.98) },
		},
	},
} :: { [number]: { [number]: { Box } } }
-- pieces:end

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

-- D88 п.2: меши стен куска k (0…2) зоны 1–4 — у кусков 1 и 2 своя раскладка (WallPieces), если загружена; иначе — куска 0.
function CanyonMeshes.WallSet(index: number, k: number?): { [string]: MeshRef }
	local zone = CanyonMeshes.WallPieces[index]
	local set = if zone and k then zone[k] else nil
	if set and ready(set) then
		return set
	end
	return CanyonMeshes.Walls[index]
end

-- Все меши куска k (0…2) зоны заданы (тогда кусок — меши, бруски столкновений стен и коробки растений).
function CanyonMeshes.PieceReady(index: number, k: number): boolean
	local zone = CanyonMeshes.Pieces[index]
	return zone ~= nil and ready(zone[k])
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
	for _, zone in CanyonMeshes.WallPieces do
		for _, set in zone do
			for _, ref in set do
				if ref.id ~= "" then
					ids[ref.id] = true
				end
			end
		end
	end
	for _, zone in CanyonMeshes.Pieces do
		for _, set in zone do
			for _, ref in set do
				if ref.id ~= "" then
					ids[ref.id] = true
				end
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
	solid: boolean?,
	scale: number?
)
	local k = scale or 1
	for role, ref in set do
		local template = CanyonMeshes.Template(ref.id)
		if template then
			local part = template:Clone()
			part.Name = role
			part.Anchored = true
			part.CanCollide = solid == true and (ref.height or 0) * k >= COLLIDE_HEIGHT
			part.CanQuery = part.CanCollide
			part.CanTouch = false
			if k ~= 1 then
				part.Size *= k
			end
			part.CFrame = frame * CFrame.new(ref.center * k) * CanyonMeshes.Flip
			part.Color = if ref.color then Color3.fromHex(ref.color) else colors[role] or part.Color
			part.Material = if ref.material then (Enum.Material :: any)[ref.material] else Enum.Material.Plastic
			local v = ref.variant or variant
			if v then
				part.MaterialVariant = v
			end
			part.Parent = parent
		end
	end
end

return CanyonMeshes
