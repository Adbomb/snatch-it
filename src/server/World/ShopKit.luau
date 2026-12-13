-- СГЕНЕРИРОВАНО scripts/shops_to_luau.py из assets/models/shops/shops_kit.json и shops_kit.meshids.json —
-- руками не править (правка — в scripts/blender/shops_kit.py, затем выгрузка, загрузка и пересборка).
-- Набор лавок D106 «Продажа» и «Аура» в осях лавки (начало — середина основания на земле, лицо — в −z): меши
-- (центр габарита, размер), таблички (центр, размер, английский текст — D105, его переводит Roblox), свет,
-- столкновения (невидимые бруски) и вращающиеся детали (где стоят, наклон в градусах, скорость, покачивание).
-- Собирает World/Models/Shops. Ни от чего не зависит.

export type Mesh = { mesh: string, center: Vector3, size: Vector3, tris: number }
export type Label = { center: Vector3, size: Vector2, text: string, yaw: number }
export type Light = { at: Vector3, color: string, range: number, brightness: number }
export type Spin = { name: string, at: Vector3, tilt: Vector3, spin: number, bob: number }
-- Фигурки (D106 п.7): body — покачивается, head — покачивается и иногда поворачивается вокруг pivot.
export type Idle = { name: string, kind: string, pivot: Vector3? }
export type Shop = {
	labels: { [string]: Label },
	lights: { Light },
	collide: { { lo: Vector3, hi: Vector3 } },
	spin: { Spin },
	idle: { Idle },
}

local ShopKit = {}

ShopKit.Asset = 84408114347405

ShopKit.Meshes = {
	AuraBody = {
		mesh = "rbxassetid://87914350409551",
		center = Vector3.new(0, 9.56, -0.5),
		size = Vector3.new(33, 19.12, 29),
		tris = 5328,
	},
	AuraCrystalC = {
		mesh = "rbxassetid://136947591026291",
		center = Vector3.new(-0.1512, 8.3404, -1.5018),
		size = Vector3.new(31.4177, 15.9592, 27.5029),
		tris = 340,
	},
	AuraCrystalV = {
		mesh = "rbxassetid://140631632848323",
		center = Vector3.new(0.0261, 8.6781, -1.1198),
		size = Vector3.new(32.9463, 16.6438, 26.9016),
		tris = 340,
	},
	AuraFireO = {
		mesh = "rbxassetid://139540927332492",
		center = Vector3.new(0.2, 3.7, -3.05),
		size = Vector3.new(30.8445, 1.8, 20.4445),
		tris = 72,
	},
	AuraFireV = {
		mesh = "rbxassetid://92180639484045",
		center = Vector3.new(0.1236, 4.55, -3),
		size = Vector3.new(31.4032, 3.7, 20.9833),
		tris = 120,
	},
	AuraGem = {
		mesh = "rbxassetid://88707951505285",
		center = Vector3.new(0, 0, 0),
		size = Vector3.new(3.4, 5.2, 4.4),
		tris = 16,
	},
	AuraGlow = {
		mesh = "rbxassetid://96860489996159",
		center = Vector3.new(-3, 4.7, -4.78),
		size = Vector3.new(1.6, 1.6, 1.6),
		tris = 8,
	},
	AuraGold = {
		mesh = "rbxassetid://111581952455076",
		center = Vector3.new(0.2046, 11.1, -0.8717),
		size = Vector3.new(32.196, 19.6, 26.0434),
		tris = 848,
	},
	AuraOrbitA = {
		mesh = "rbxassetid://85072651043338",
		center = Vector3.new(0, 0, 0),
		size = Vector3.new(38.3458, 0.16, 38.3458),
		tris = 576,
	},
	AuraOrbitB = {
		mesh = "rbxassetid://103183927873360",
		center = Vector3.new(0, 0, -0.1945),
		size = Vector3.new(29.3473, 0.16, 29.0044),
		tris = 432,
	},
	AuraRingA = {
		mesh = "rbxassetid://90887733387596",
		center = Vector3.new(0, 0, 0),
		size = Vector3.new(7.0246, 0.22, 7.0246),
		tris = 432,
	},
	AuraRingB = {
		mesh = "rbxassetid://124958508047772",
		center = Vector3.new(0, 0, 0),
		size = Vector3.new(8.3869, 0.18, 8.3869),
		tris = 432,
	},
	AuraRune = {
		mesh = "rbxassetid://99563941410113",
		center = Vector3.new(0, 10.32, -3.2308),
		size = Vector3.new(25.44, 19.16, 25.3617),
		tris = 2968,
	},
	AuraWizard = {
		mesh = "rbxassetid://111210996589693",
		center = Vector3.new(-0.7305, 4.732, -1.9575),
		size = Vector3.new(6.597, 6.8639, 4.9149),
		tris = 108,
	},
	AuraWizardHead = {
		mesh = "rbxassetid://117925965828264",
		center = Vector3.new(-0.6, 11.26, -0.3),
		size = Vector3.new(4.32, 7.12, 4.32),
		tris = 204,
	},
	SellBody = {
		mesh = "rbxassetid://138716614953463",
		center = Vector3.new(0, 11.1847, 0),
		size = Vector3.new(34.4, 22.3694, 32.4),
		tris = 5860,
	},
	SellGlow = {
		mesh = "rbxassetid://112384783253708",
		center = Vector3.new(12.65, 8.45, -5.75),
		size = Vector3.new(1, 1.7, 1),
		tris = 12,
	},
	SellGold = {
		mesh = "rbxassetid://86339171139038",
		center = Vector3.new(-0.4522, 13.29, -1.7575),
		size = Vector3.new(32.4804, 25.38, 25.015),
		tris = 3664,
	},
	SellKeeper = {
		mesh = "rbxassetid://108853270449439",
		center = Vector3.new(-1.2, 3.7818, -1.843),
		size = Vector3.new(5.344, 6.4636, 4.8859),
		tris = 120,
	},
	SellKeeperHead = {
		mesh = "rbxassetid://118902492822353",
		center = Vector3.new(-1.2, 8.27, -0.77),
		size = Vector3.new(2.04, 2.64, 3.18),
		tris = 120,
	},
	SellRoof = {
		mesh = "rbxassetid://87759552067102",
		center = Vector3.new(0, 16.3223, 3),
		size = Vector3.new(27.2, 8.8554, 23.7882),
		tris = 3012,
	},
} :: { [string]: Mesh }

ShopKit.Sell = {
	labels = {
		SellBoard = {
			center = Vector3.new(14.2, 8.15, -10.1),
			size = Vector2.new(4.9, 3.3),
			text = "SELL MONSTERS HERE →",
			yaw = 0,
		},
		SellBoardSmall = {
			center = Vector3.new(14.2, 5.25, -10.1),
			size = Vector2.new(4.9, 2.1),
			text = "MONSTER = COINS",
			yaw = 0,
		},
		SellCushion = {
			center = Vector3.new(-5.5, 4.65, -8.7),
			size = Vector2.new(3.8, 1.5),
			text = "+ COINS",
			yaw = 0,
		},
		SellRibbon = {
			center = Vector3.new(0, 16, -6.3),
			size = Vector2.new(16.4, 2.6),
			text = "MONSTER DROP-OFF",
			yaw = 0,
		},
		SellTitle = { center = Vector3.new(0, 23.6, 1.5), size = Vector2.new(15, 6), text = "SELL", yaw = 0 },
	},
	lights = {
		{ at = Vector3.new(12.65, 8.4, -5.75), color = "FFC46B", range = 14, brightness = 1.6 },
	},
	collide = {
		{ lo = Vector3.new(-11.6, 0, -6.4), hi = Vector3.new(11.6, 12.6, 11.6) }, -- house
		{ lo = Vector3.new(-7.5, 0, -5), hi = Vector3.new(9, 4.9, -1.8) }, -- counter
		{ lo = Vector3.new(-16.4, 0, -5.5), hi = Vector3.new(-11.8, 3, -1.5) }, -- chest
		{ lo = Vector3.new(7.2, 0, -9.6), hi = Vector3.new(14.6, 3.75, -5.6) }, -- crates
		{ lo = Vector3.new(-8, 0, -11.7), hi = Vector3.new(-3, 3.75, -8.3) }, -- stand
		{ lo = Vector3.new(-11.9, 0, -13.7), hi = Vector3.new(-8.5, 3, -11.1) }, -- ironchest
		{ lo = Vector3.new(11.3, 0, -10.2), hi = Vector3.new(17.1, 10.4, -9.1) }, -- board
		{ lo = Vector3.new(-17.2, 0, -16.2), hi = Vector3.new(17.2, 0.6, 16.2) }, -- base
	},
	spin = {},
	idle = {
		{ name = "SellKeeper", kind = "body" },
		{ name = "SellKeeperHead", kind = "head", pivot = Vector3.new(-1.2, 7.91, -0.2) },
	},
} :: Shop

ShopKit.Aura = {
	labels = {
		AuraBuy = {
			center = Vector3.new(14.13, 6.6, -9.6252),
			size = Vector2.new(4.2, 3.4),
			text = "BUY AURAS →",
			yaw = -30,
		},
		AuraTitle = { center = Vector3.new(-6.8, 16.3, -9), size = Vector2.new(8, 3.8), text = "AURA SHOP", yaw = 0 },
	},
	lights = {
		{ at = Vector3.new(-14.6, 3.6, -12.6), color = "B57BFF", range = 12, brightness = 1.4 },
		{ at = Vector3.new(15, 3.6, 6.6), color = "B57BFF", range = 12, brightness = 1.4 },
		{ at = Vector3.new(1.1, 23, 1.9), color = "7FE3FF", range = 16, brightness = 1.2 },
	},
	collide = {
		{ lo = Vector3.new(-16.5, 0, -15), hi = Vector3.new(16.5, 0.7, 14) }, -- base
		{ lo = Vector3.new(-13.2, 0, -8.7), hi = Vector3.new(13.2, 1.4, 13.4) }, -- platform
		{ lo = Vector3.new(9, 0, -6.5), hi = Vector3.new(12, 12.4, -3.5) }, -- pillarL
		{ lo = Vector3.new(-12, 0, -6.5), hi = Vector3.new(-9, 12.4, -3.5) }, -- pillarR
		{ lo = Vector3.new(-12, 0, 9), hi = Vector3.new(12, 12.6, 12.6) }, -- back
		{ lo = Vector3.new(-7.9, 0, -5.6), hi = Vector3.new(7.9, 5.1, -2) }, -- counter
		{ lo = Vector3.new(-13.6, 12.4, -7.6), hi = Vector3.new(13.6, 18.9, 13.2) }, -- roof
		{ lo = Vector3.new(11.8, 0, -10.6), hi = Vector3.new(16.2, 8.8, -8.2) }, -- buysign
	},
	spin = {
		{ name = "AuraGem", at = Vector3.new(1.1, 23.4, 1.9), tilt = Vector3.new(0, 0, 0), spin = 0.7, bob = 0.5 },
		{ name = "AuraRingA", at = Vector3.new(1.1, 23.4, 1.9), tilt = Vector3.new(70, 0, 0), spin = 0.9, bob = 0.5 },
		{ name = "AuraRingB", at = Vector3.new(1.1, 23.4, 1.9), tilt = Vector3.new(0, 0, -60), spin = -0.7, bob = 0.5 },
		{ name = "AuraOrbitA", at = Vector3.new(0, 9, -0.5), tilt = Vector3.new(3, 0, 2), spin = 0.25, bob = 0.3 },
		{ name = "AuraOrbitB", at = Vector3.new(0, 20.8, 2), tilt = Vector3.new(-3, 0, -3), spin = -0.2, bob = 0.3 },
	},
	idle = {
		{ name = "AuraWizard", kind = "body" },
		{ name = "AuraWizardHead", kind = "head", pivot = Vector3.new(-0.6, 8.66, -0.3) },
	},
} :: Shop

return ShopKit
