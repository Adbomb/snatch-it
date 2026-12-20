-- СГЕНЕРИРОВАНО scripts/museum_b_to_luau.py из assets/models/museum/museum_b_kit.json и
-- museum_b_kit.meshids.json — руками не править.
-- Набор отделки музея Б (D101, scripts/blender/museum_b_kit.py): меш, центр габарита и размер. Неподвижная
-- отделка — в координатах музея (начало — середина фасада на земле, вход в −z); повторяемые детали — вокруг своего
-- начала. Собирает World/Models/MuseumB. Ни от чего не зависит.

export type Mesh = { mesh: string, center: Vector3, size: Vector3, tris: number }

local MuseumBKit = {}

MuseumBKit.Asset = 132439535112458

MuseumBKit.Meshes = {
	Bench = {
		mesh = "rbxassetid://119624020155664",
		center = Vector3.new(0, 1.125, 0.05),
		size = Vector3.new(4.2, 2.25, 1.3),
		tris = 84,
	},
	CentralGold = {
		mesh = "rbxassetid://120128333371624",
		center = Vector3.new(0, 1.525, 0),
		size = Vector3.new(15.1, 2.15, 15.1),
		tris = 84,
	},
	CentralStone = {
		mesh = "rbxassetid://135445422101467",
		center = Vector3.new(0, 1.5, 0),
		size = Vector3.new(14.8, 3, 14.8),
		tris = 36,
	},
	ChandGlass = {
		mesh = "rbxassetid://86526854967608",
		center = Vector3.new(0, -3.125, 0),
		size = Vector3.new(3.8, 2.15, 3.8),
		tris = 204,
	},
	ChandGold = {
		mesh = "rbxassetid://70732195983521",
		center = Vector3.new(0, -1.615, 0),
		size = Vector3.new(4.5, 3.13, 4.5),
		tris = 384,
	},
	Cloth = {
		mesh = "rbxassetid://103393279955464",
		center = Vector3.new(0, 16.35, 26.75),
		size = Vector3.new(69.5, 31.3, 65.5),
		tris = 1080,
	},
	Glass = {
		mesh = "rbxassetid://123115114120102",
		center = Vector3.new(0, 20.6909, 29.205),
		size = Vector3.new(65.92, 18.8618, 60.51),
		tris = 2372,
	},
	GlassOut = {
		mesh = "rbxassetid://111665258605476",
		center = Vector3.new(0, 17.5409, 30.5),
		size = Vector3.new(69.4, 24.1618, 47.28),
		tris = 1856,
	},
	Gold = {
		mesh = "rbxassetid://110428911046706",
		center = Vector3.new(0, 17.91, 24.45),
		size = Vector3.new(70.2, 33.02, 74.3),
		tris = 8244,
	},
	Lantern = {
		mesh = "rbxassetid://88059509860630",
		center = Vector3.new(0, 2.35, 0),
		size = Vector3.new(0.9, 4.7, 0.9),
		tris = 120,
	},
	Lead = {
		mesh = "rbxassetid://132698935389125",
		center = Vector3.new(0, 16.65, 30.65),
		size = Vector3.new(69.2, 28.9, 57.9),
		tris = 564,
	},
	Mosaic = {
		mesh = "rbxassetid://73805798747581",
		center = Vector3.new(0, 1.44, 23),
		size = Vector3.new(33.94, 0, 33.94),
		tris = 1048,
	},
	PedCommon = {
		mesh = "rbxassetid://77043679981643",
		center = Vector3.new(0, 0.7, -0.4),
		size = Vector3.new(5.6, 1.4, 6.4),
		tris = 84,
	},
	PedEpic = {
		mesh = "rbxassetid://125931577978319",
		center = Vector3.new(0, 1.2, -0.4),
		size = Vector3.new(11.6, 2.4, 12.4),
		tris = 72,
	},
	PedEpicGold = {
		mesh = "rbxassetid://101284845352774",
		center = Vector3.new(0, 1.225, 0),
		size = Vector3.new(11.7, 1.75, 11.7),
		tris = 60,
	},
	PedLegendary = {
		mesh = "rbxassetid://124917521602318",
		center = Vector3.new(0, 1.5, -0.4),
		size = Vector3.new(11.6, 3, 12.4),
		tris = 72,
	},
	PedLegendaryGold = {
		mesh = "rbxassetid://134703201852244",
		center = Vector3.new(0, 1.525, 0),
		size = Vector3.new(11.8, 2.35, 11.8),
		tris = 72,
	},
	PedRare = {
		mesh = "rbxassetid://102681876927365",
		center = Vector3.new(0, 0.9, -0.4),
		size = Vector3.new(7.1, 1.8, 7.9),
		tris = 72,
	},
	PedRareGold = {
		mesh = "rbxassetid://134267889211741",
		center = Vector3.new(0, 1.4, 0),
		size = Vector3.new(6.7, 0.2, 6.7),
		tris = 12,
	},
	Planter = {
		mesh = "rbxassetid://87575212675399",
		center = Vector3.new(0.01, 1.95, 0.01),
		size = Vector3.new(3.52, 3.9, 3.48),
		tris = 108,
	},
	RoofGold = {
		mesh = "rbxassetid://134069603220289",
		center = Vector3.new(0, 32.505, 34.015),
		size = Vector3.new(78.56, 8.31, 75.53),
		tris = 2100,
	},
	RoofStone = {
		mesh = "rbxassetid://93882283174352",
		center = Vector3.new(0, 32.1, 33.975),
		size = Vector3.new(78.8, 9, 75.85),
		tris = 3948,
	},
	Stone = {
		mesh = "rbxassetid://136829082969023",
		center = Vector3.new(0, 17.06, 24.35),
		size = Vector3.new(70.1, 34.12, 74.4),
		tris = 7632,
	},
	StoneArches = {
		mesh = "rbxassetid://88138453013940",
		center = Vector3.new(0, 22.0351, 22.25),
		size = Vector3.new(66.2, 22.7299, 44.8),
		tris = 10824,
	},
	TopCentralCrystal = {
		mesh = "rbxassetid://75576435232894",
		center = Vector3.new(0.0438, 1.6938, 0.0125),
		size = Vector3.new(14.6875, 3.3875, 14.625),
		tris = 300,
	},
	TopCentralFire = {
		mesh = "rbxassetid://95217730047210",
		center = Vector3.new(0, 1.0375, 0),
		size = Vector3.new(14.6, 2.075, 14.6),
		tris = 168,
	},
	TopCentralVelvet = {
		mesh = "rbxassetid://96444448017205",
		center = Vector3.new(0, 0.375, 0),
		size = Vector3.new(14.6, 0.75, 14.6),
		tris = 36,
	},
	TopCentralVelvetGold = {
		mesh = "rbxassetid://125667959596872",
		center = Vector3.new(0, 0.6, 0),
		size = Vector3.new(14.6, 0.8, 14.6),
		tris = 96,
	},
	TopCrystalCommon = {
		mesh = "rbxassetid://95154107782853",
		center = Vector3.new(0.0192, 0.8013, 0.0055),
		size = Vector3.new(5.4385, 1.6025, 5.411),
		tris = 300,
	},
	TopCrystalEpic = {
		mesh = "rbxassetid://105268370580266",
		center = Vector3.new(0.0298, 1.1838, 0.0085),
		size = Vector3.new(11.4595, 2.3675, 11.417),
		tris = 300,
	},
	TopCrystalLegendary = {
		mesh = "rbxassetid://79806355389737",
		center = Vector3.new(0.035, 1.375, 0.01),
		size = Vector3.new(11.47, 2.75, 11.42),
		tris = 300,
	},
	TopCrystalRare = {
		mesh = "rbxassetid://122369199558429",
		center = Vector3.new(0.0245, 0.9925, 0.007),
		size = Vector3.new(6.949, 1.985, 6.914),
		tris = 300,
	},
	TopFireCommon = {
		mesh = "rbxassetid://137296568426630",
		center = Vector3.new(0, 0.5125, 0),
		size = Vector3.new(5.4, 1.025, 5.4),
		tris = 168,
	},
	TopFireEpic = {
		mesh = "rbxassetid://137954143272655",
		center = Vector3.new(0, 0.7375, 0),
		size = Vector3.new(11.4, 1.475, 11.4),
		tris = 168,
	},
	TopFireLegendary = {
		mesh = "rbxassetid://76227733747596",
		center = Vector3.new(0, 0.85, 0),
		size = Vector3.new(11.4, 1.7, 11.4),
		tris = 168,
	},
	TopFireRare = {
		mesh = "rbxassetid://100982321117226",
		center = Vector3.new(0, 0.625, 0),
		size = Vector3.new(6.9, 1.25, 6.9),
		tris = 168,
	},
	Wood = {
		mesh = "rbxassetid://112355348610391",
		center = Vector3.new(0, 10.925, 20.325),
		size = Vector3.new(66.2, 19.05, 40.85),
		tris = 2520,
	},
} :: { [string]: Mesh }

return MuseumBKit
