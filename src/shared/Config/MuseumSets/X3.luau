-- Числа музея ×3 подковой (набор "X3", D115–D117, docs/MUSEUM_X3_PLAN.md). Те же поля, что в Config/MuseumSets/Old, — там
-- и объяснение каждого. Раскладка здания — Config/MuseumLayoutX3. Набор игры (D123): имя — в Config/MuseumSetName.
-- Ни от чего не зависит.

local V = Vector3.new

return {
	Map = {
		-- крыши боковых музеев доходят до |x| 519.5, задних — до z 514.5: над обрывом не нависают
		SafeZone = { halfX = 524, back = 519 },
		CanyonOuter = 307, -- как у старого музея: зоны не сдвигаются
		-- подкова 1+3+1: боковые смотрят друг на друга, задние — на полосу; тумба у боковых — со стороны полосы, у задних
		-- крайних — со стороны середины. plinth у каждого своё (владелец 2026-12-24): тумба не закрывает ворота с полосы;
		-- у музеев 2 и 4 она правее каменного постамента статуи, между тумбами музеев 3 и 4 — 6.5
		Plots = {
			{ x = 305, z = 130, turn = 90, side = 1, plinth = 74 },
			{ x = 246, z = 300, turn = 0, side = -1, plinth = 110 },
			{ x = 0, z = 300, turn = 0, side = -1, plinth = 62 },
			{ x = -246, z = 300, turn = 0, side = 1, plinth = 110 },
			{ x = -305, z = 130, turn = -90, side = -1, plinth = 74 },
		},
		Order = { 3, 1, 5, 2, 4 }, -- сначала ближние к полосе
		-- с другой стороны от тумбы (она — не ближе x 28.25). size — поле 18 × 18 («Судная ночь», 5.13): от табла таблички
		-- до него 0.5; у старого музея своего размера нет (GameConfig.Gym.FieldSize)
		Yard = { field = Vector2.new(38, -52), size = Vector2.new(18, 18), sign = Vector2.new(24, -50) },
		Shops = { Aura = V(124, 0, 20), Sell = V(-124, 0, 20) },
		-- вода: с крыши (108) до её края — как со старой, около 4° под горизонтом; спереди — за концом каньона. Шире
		-- 3000 нельзя: дальше |x| 1500 стоят длинные зоны (CanyonThemes.Long)
		Water = { Size = Vector2.new(3000, 4340), Z = -120 },
		-- Terrace, Cliff — z на боковых террасах и верхних обрывах, Back — x на заднем обрыве; Field — по углам площади (x,
		-- z, во сколько раз выше обычного). По x — с обеих сторон
		Trees = {
			Terrace = { 262, 300, 345, 390, 440, 490 },
			Cliff = { 20, 75, 130, 185, 240, 290, 345, 400, 455, 510 },
			Back = { 30, 95, 160, 225, 290, 355, 410, 465, 520 },
			Field = {
				V(392, 268, 1.5),
				V(430, 284, 1.9),
				V(478, 266, 1.4),
				V(505, 298, 1.8),
				V(396, 330, 1.8),
				V(452, 338, 1.5),
				V(500, 362, 1.9),
				V(406, 392, 1.5),
				V(462, 410, 1.9),
				V(398, 456, 1.8),
				V(496, 446, 1.5),
				V(440, 486, 1.6),
			},
		},
		-- Площадь (World/Plaza). Edge — край каньона от |x| From до To. Walls — уступы стены каньона (их верх — 60 и 163.7,
		-- стена кончается на 257): столбы — выступы ростом Relief перед ней; дальше — от High вниз до Low, вглубь на Back. Room —
		-- дальше по z столбы не выходят (лавки — от z 3, крыши боковых музеев — от z 13); Width, Layer, Steps × Step — ширина, слои и выступ столба;
		-- Ledge — травяные уступы. Lines — ломаные дорожек от точки появления к воротам, в обход тумб; кусты — в Off от середины.
		Plaza = {
			Seed = 7,
			Edge = {
				From = 60,
				Walls = {
					{ To = 144, Relief = { 24, 48 }, Steps = 1, Room = 3 }, -- за лавками
					{ To = 257, Relief = { 72, 152 }, Steps = 3, Room = 12 },
				},
				To = 538,
				High = 168,
				Low = 112,
				Curve = 2,
				Back = 60,
				Room = 12,
				Block = 4,
				Width = { 16, 32 },
				Layer = { 12, 28 },
				Steps = 3,
				Step = 1.8,
				Recess = 1.2,
				Shade = 0.14,
				Grass = 3,
				Lip = 0.9,
				Drip = 8,
				Near = Color3.fromHex("7A4526"),
				Far = Color3.fromHex("A86C42"),
				Ledge = { From = 16, First = 40, Gap = { 28, 52 }, Under = 14, Out = { 2, 4 }, Grass = 2, Rock = 6 },
			},
			Paths = {
				Width = 25,
				Tile = 8,
				Rise = 0.2, -- над травой
				From = 32, -- до z 24 за полосой пусто: туда ставит «To Cannon»
				Reach = Vector2.new(284, 280), -- до крылец
				Colors = { Color3.fromRGB(222, 200, 152), Color3.fromRGB(206, 180, 130) },
				Lines = {
					{ Vector2.new(0, 32), Vector2.new(0, 72), Vector2.new(0, 282) },
					{ Vector2.new(0, 72), Vector2.new(228, 180), Vector2.new(246, 282) },
					{ Vector2.new(0, 72), Vector2.new(284, 130) },
				},
			},
			Bushes = {
				Off = 21,
				First = 30,
				Last = 12,
				Step = 18,
				Gap = 14,
				Clear = 9,
				Shop = 26,
				FromZ = 36,
				-- не выше 3: с полосы камера на высоте 4, кусты не закрывают имена хозяев на тумбах
				Kinds = {
					{ model = "BushPinkA", scale = 0.41 },
					{ model = "BushPink", scale = 0.75 },
					{ model = "BushPinkB", scale = 0.37 },
				},
			},
		},
	},
	Reach = {
		Steal = 9, -- видна и перед табличкой, как «Display»: у Обычного 14, у Редкого 16.25, у Эпического 23
		Display = 8.5, -- видна и перед табличкой пустого места, и высокому аватару (честный прогон 2026-12-25: 6.5 не хватало)
		PlaqueAhead = 3, -- от центра места: 15 у Редкого, 21.75 у Эпического (D119)
		Chest = 10,
		Pickup = 18, -- монстр в руках и на полу — до 18 в длину: с края до середины до 11.6
		Drop = 10.5, -- половина монстра 9 и половина игрока: брошенный не накрывает того, кто бросил
		DropAbove = 6.5, -- выше верха тумбы 7.5 и для маленького персонажа: иначе монстр оказывается внутри неё
		DropDown = 130, -- с пола крыши 109.8 до земли
		DropSolid = false, -- до 18 в длину: твёрдый перекрыл бы проход на минуту
	},
	Defense = {
		ChestClear = 8,
		DeviceGap = 12,
		Trap = 6,
		Robot = 20,
		Snare = 4.8,
		Hack = 20, -- от точки двери на высоте 3 (Layout.Plot.Door.Hack)
		DoorEject = V(0, 3, -12),
		HallMargin = 1.2,
		TrapHeight = 4,
		LaserHeight = 3,
		PushDepth = 6,
		BeamThick = 0.4,
		GhostSkips = 5,
		RobotTop = 20, -- выше — лестница на крышу и балкон (52)
	},
	Pvp = { Range = 9 },
	NightSpeed = { min = 28, max = 40 },
	Size = {
		Height = { Common = 4.5, Rare = 13.5, Epic = 31.5, Legendary = 67.5 } :: { [string]: number },
		HandMax = { Common = 4.5, Rare = 9, Epic = 13.5, Legendary = 13.5 } :: { [string]: number },
		HandWidth = 18,
		MaxWidth = 37.5,
	},
	-- перед крыльцом (оно кончается на z −18), между статуей и тумбой; камера — за монстром ростом 13.5
	Home = { At = V(0, 0, -25), Inside = V(0, 0, 24), Reach = 12, Eye = V(0, 9, 24), Look = V(0, 7, -8) },
	-- учебная ночь (D119 п. 6): те же места ×3, воришка чуть выше игрока
	Practice = {
		Gate = 13,
		Reach = 11,
		Lane = -3.5,
		From = -44,
		Near = -24,
		Stop = -3,
		Height = 7,
		Label = 3.6,
		Flee = 20,
		Drop = 20,
		Hit = 30,
	},
	Camera = {
		Ghost = 120,
		Carry = 24,
		Exhibit = 35,
		OtherRoom = 18,
		CarryNear = 16,
		RoofNear = 4,
		Away = { Per = 1.65, Height = 6.5, Near = 12.5, Far = 24 }, -- 4.5 → 12.5, 9 → 16.6, 13.5 → 24
	},
	See = {
		RoofBoss = Vector2.new(120, 240),
		OwnerTag = 450,
		Income = 90,
		IncomePlinth = 180,
		Load = 140, -- свой музей дальше: его ждать отдельно
		LoadOwn = true,
	},
	OwnerTag = Vector2.new(30, 24.6),
	Presentation = {
		ViewerRadius = 180,
		LightHeight = 30,
		LightRange = 54,
		LightBrightness = 2.4, -- белое не выгорает
		LiftHeight = 4.5,
		TitleHeight = 6,
		TitleMaxDistance = 360,
	},
}
