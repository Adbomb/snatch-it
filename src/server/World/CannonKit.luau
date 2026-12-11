-- СГЕНЕРИРОВАНО scripts/cannon_to_luau.py из assets/models/cannon/cannon_kit.json и cannon_kit.meshids.json —
-- руками не править (правка — в scripts/blender/cannon_preview.py, затем выгрузка, загрузка и пересборка).
-- Набор цирковой пушки D101 (шаг 7): детали Part корпуса (lo, hi, цвет) и меши отделки (центр, размер, материал,
-- ствол ли) в осях пушки: начало — середина плиты на земле, дуло смотрит в −z. Ствол качается на оси цапф Pivot
-- (ось x), наклон в покое — Elev градусов. Собирает World/Models/Cannon. Ни от чего не зависит.

export type Box = { lo: Vector3, hi: Vector3, color: string }
export type Mesh = { mesh: string, center: Vector3, size: Vector3, tris: number, material: string, barrel: boolean }

local CannonKit = {}

CannonKit.Asset = 134152594484326
CannonKit.Pivot = Vector3.new(0, 6, 0.4) -- ось цапф
CannonKit.Elev = 27 -- наклон ствола в покое, градусы
CannonKit.Bore = 2.35 -- апофема канала: просвет дула между гранями — 2 × Bore
CannonKit.Muzzle = 9.5 -- срез дула по оси ствола от цапф
CannonKit.Gold = "ECB23A"
CannonKit.Spark = "FFB23A"

CannonKit.Parts = {
	{ lo = Vector3.new(-6.5, 0, -8.5), hi = Vector3.new(6.5, 0.5, 8.5), color = "93939A" },
	{ lo = Vector3.new(-6, 0.5, -8), hi = Vector3.new(6, 0.9, 8), color = "A9A9AD" },
	{ lo = Vector3.new(-4, 2.4, -6.4), hi = Vector3.new(4, 3.4, -0.6), color = "9C6436" },
	{ lo = Vector3.new(-4.1, 2.3, 4.4), hi = Vector3.new(-2.9, 3.9, 6), color = "84522B" },
	{ lo = Vector3.new(-4.1, 2.3, 3), hi = Vector3.new(-2.9, 4.6, 4.4), color = "84522B" },
	{ lo = Vector3.new(-4.1, 2.3, 1.8), hi = Vector3.new(-2.9, 5.4, 3), color = "84522B" },
	{ lo = Vector3.new(-4.1, 2.3, -1), hi = Vector3.new(-2.9, 6.6, 1.8), color = "84522B" },
	{ lo = Vector3.new(-4.1, 2.3, -3.6), hi = Vector3.new(-2.9, 5.6, -1), color = "84522B" },
	{ lo = Vector3.new(-4.1, 2.3, -6.5), hi = Vector3.new(-2.9, 4.6, -3.6), color = "84522B" },
	{ lo = Vector3.new(2.9, 2.3, 4.4), hi = Vector3.new(4.1, 3.9, 6), color = "84522B" },
	{ lo = Vector3.new(2.9, 2.3, 3), hi = Vector3.new(4.1, 4.6, 4.4), color = "84522B" },
	{ lo = Vector3.new(2.9, 2.3, 1.8), hi = Vector3.new(4.1, 5.4, 3), color = "84522B" },
	{ lo = Vector3.new(2.9, 2.3, -1), hi = Vector3.new(4.1, 6.6, 1.8), color = "84522B" },
	{ lo = Vector3.new(2.9, 2.3, -3.6), hi = Vector3.new(4.1, 5.6, -1), color = "84522B" },
	{ lo = Vector3.new(2.9, 2.3, -6.5), hi = Vector3.new(4.1, 4.6, -3.6), color = "84522B" },
	{ lo = Vector3.new(-2.9, 3.4, -6.5), hi = Vector3.new(2.9, 4.2, -3.6), color = "9C6436" },
} :: { Box }

CannonKit.Meshes = {
	Iskra = {
		mesh = "rbxassetid://85928202319487",
		center = Vector3.new(-0.9, 7.653, 6.5172),
		size = Vector3.new(1.2, 1.1328, 0.6695),
		tris = 60,
		material = "Neon",
		barrel = true,
	},
	LafetGold = {
		mesh = "rbxassetid://110463006400089",
		center = Vector3.new(0, 3.61, 0),
		size = Vector3.new(12.24, 6.42, 16.24),
		tris = 556,
		material = "Gold",
		barrel = false,
	},
	LafetPlastic = {
		mesh = "rbxassetid://102469255290242",
		center = Vector3.new(0, 2.8, -0.0141),
		size = Vector3.new(11.24, 3.8, 15.4052),
		tris = 2008,
		material = "Plastic",
		barrel = false,
	},
	StvolGold = {
		mesh = "rbxassetid://116571733417348",
		center = Vector3.new(0, 7.2089, -1.3843),
		size = Vector3.new(8.84, 11.2867, 15.9482),
		tris = 952,
		material = "Gold",
		barrel = true,
	},
	StvolPlastic = {
		mesh = "rbxassetid://93863364375080",
		center = Vector3.new(0, 7.3475, -1.0352),
		size = Vector3.new(9.94, 10.8024, 15.0642),
		tris = 656,
		material = "Plastic",
		barrel = true,
	},
} :: { [string]: Mesh }

return CannonKit
