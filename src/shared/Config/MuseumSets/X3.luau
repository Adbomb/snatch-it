-- Числа музея ×3 подковой (набор "X3", D115–D117, docs/MUSEUM_X3_PLAN.md). Те же поля, что в Config/MuseumSets/Old, — там
-- и объяснение каждого. Раскладка здания — Config/MuseumLayoutX3. В игре не действует, пока Config/MuseumSetName — "Old".
-- Ни от чего не зависит.

local V = Vector3.new

return {
	Map = {
		-- крыши боковых музеев доходят до |x| 519.5, задних — до z 514.5: над обрывом не нависают
		SafeZone = { halfX = 524, back = 519 },
		CanyonOuter = 307, -- как у старого музея: зоны не сдвигаются
		-- подкова 1+3+1: боковые смотрят друг на друга, задние — на полосу; тумба у боковых — со стороны полосы, у задних
		-- крайних — со стороны середины
		Plots = {
			{ x = 305, z = 130, turn = 90, side = 1 },
			{ x = 246, z = 300, turn = 0, side = -1 },
			{ x = 0, z = 300, turn = 0, side = -1 },
			{ x = -246, z = 300, turn = 0, side = 1 },
			{ x = -305, z = 130, turn = -90, side = -1 },
		},
		Order = { 3, 1, 5, 2, 4 }, -- сначала ближние к полосе
		-- с другой стороны от тумбы (она — от x 40.25)
		Yard = { field = Vector2.new(37, -52), sign = Vector2.new(24, -50) },
		Shops = { Aura = V(124, 0, 20), Sell = V(-124, 0, 20) },
		Trees = { Terrace = { 25, 110, 195, 280, 365, 450 }, Cliff = { 10, 120, 230, 340, 450, 530 } },
	},
	Reach = {
		Steal = 7,
		Display = 6.5,
		Chest = 10,
		Pickup = 18, -- монстр в руках и на полу — до 18 в длину: с края до середины до 11.6
		Drop = 10.5, -- половина монстра 9 и половина игрока: брошенный не накрывает того, кто бросил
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
	},
	NightSpeed = { min = 28, max = 40 },
	Size = {
		Height = { Common = 4.5, Rare = 13.5, Epic = 31.5, Legendary = 67.5 } :: { [string]: number },
		HandMax = { Common = 4.5, Rare = 9, Epic = 13.5, Legendary = 13.5 } :: { [string]: number },
		HandWidth = 18,
		MaxWidth = 37.5,
	},
	-- перед крыльцом (оно кончается на z −18), между статуей и тумбой; камера — за монстром ростом 13.5
	Home = { At = V(0, 0, -25), Reach = 12, Eye = V(0, 9, 24), Look = V(0, 7, -8) },
	Camera = { Ghost = 120, Carry = 24, Exhibit = 35, OtherRoom = 18 },
	See = {
		Creature = 610,
		Boss = 580,
		Life = 180,
		OwnerTag = 450,
		Income = 90,
		Load = 140, -- свой музей дальше: его ждать отдельно (шаг 6 плана)
	},
	OwnerTag = Vector2.new(30, 24.6),
	Presentation = {
		ViewerRadius = 180,
		LightHeight = 30,
		LightRange = 54,
		LiftHeight = 4.5,
		TitleHeight = 6,
		TitleMaxDistance = 360,
	},
}
