-- Раскладка музея Б «Двор» (D101, болванка v3 и отделка v2 приняты владельцем 2026-12-11; docs/D101_PLAN.md §8):
-- корпус буквой П вокруг двора, два этажа, главный пьедестал в центре двора, 19 мест 13 × 13 в галереях, босс на
-- крыше заднего корпуса. Оси музея: начало — середина фасада на земле, x поперёк, y вверх, вход в −z.
-- Корпус — детали Part (столкновения), отделка — меши набора World/MuseumBKit. Ни от чего не зависит.

export type Box = { lo: Vector3, hi: Vector3, role: string }
export type Place = { slot: number, zone: string, center: Vector3, face: Vector3, unlock: number }

local V = Vector3.new

local MuseumLayoutB = {}

-- Габариты: полуширина, глубина, внутренняя грань боковых стен, пол первого и второго этажа, крыша, колоннада
-- двора (x), колоннада заднего корпуса (z), край балкона, крыльцо.
MuseumLayoutB.Size = {
	HalfWidth = 34.5,
	Depth = 61,
	InnerX = 33.1,
	Floor = 1.4,
	Floor2 = 18.8,
	Roof = 34.8,
	CourtX = 18.5,
	BackZ = 44,
	Balcony = 14.5,
	Porch = -6,
}

-- Место 13 × 13 у всех; постамент по редкости особи: ширина верха и высота (D100).
MuseumLayoutB.Cell = 13
MuseumLayoutB.Pedestal = {
	Common = { 5, 1.2 },
	Rare = { 6.5, 1.8 },
	Epic = { 8.5, 2.4 },
	Legendary = { 11, 3 },
}
-- Главный пьедестал двора: ступень 20 × 20 × 0.8, пьедестал 14 × 14 × 3, центр по z.
MuseumLayoutB.Central = { Z = 23, Step = 20, StepHeight = 0.8, Width = 14, Height = 3 }
-- Пюпитр с табличкой: отступ от лица постамента (как LECT в museum_b_kit.py), верх пюпитра, наклон таблички.
MuseumLayoutB.Lectern = { Offset = 0.75, Top = 1.72, Tilt = 55, Size = V(2.4, 0.9, 0.12) }
-- Пойманный босс на крыше заднего корпуса: точка на крыше, рост и наибольшая ширина.
MuseumLayoutB.Boss = { Center = V(0, 34.8, 51), Height = 11, MaxWidth = 24 }

local W, D, WI = 34.5, 61, 33.1
local F, F2, TOP = 1.4, 18.8, 34.8
local CX, BZ = 18.5, 44

local function b(x0, y0, z0, x1, y1, z1, role): Box
	return {
		lo = V(math.min(x0, x1), y0, math.min(z0, z1)),
		hi = V(math.max(x0, x1), y1, math.max(z0, z1)),
		role = role,
	}
end

-- Корпус: пол, крыльцо, стены, столбы, перекрытия, колонны, крыша (светлая плита + терракотовый слой 0.2),
-- парапеты заднего корпуса. Роли красит World/Models/MuseumB.
local shell = {
	b(-W, 0, -3, W, F, D, "Floor"),
	b(-W, 0, -6, W, 0.7, -3, "Porch"),
	b(-W, F, 1.4, -WI, 33.4, D - 1.4, "Wall"),
	b(WI, F, 1.4, W, 33.4, D - 1.4, "Wall"),
	b(-W, F, D - 1.4, W, 33.4, D, "Wall"),
	b(-8, F, 0, -6, 20, 1.4, "Pillar"),
	b(6, F, 0, 8, 20, 1.4, "Pillar"),
	b(-6, 17.4, 0, 6, 20, 1.4, "Pillar"),
	b(-10, 20, 0, 10, 23, 1.4, "Wall"),
	b(-WI, 17.4, 0.1, -(CX - 4), F2, 40, "Slab"),
	b(CX - 4, 17.4, 0.1, WI, F2, 40, "Slab"),
	b(-WI, 17.4, 40, WI, F2, D - 1.4, "Slab"),
	b(-W, 33.4, 0, -CX, TOP - 0.2, 40, "Slab"),
	b(CX, 33.4, 0, W, TOP - 0.2, 40, "Slab"),
	b(-W, 33.4, 40, W, TOP - 0.2, D, "Slab"),
	b(-W, TOP - 0.2, 0, -CX, TOP, 40, "Roof"),
	b(CX, TOP - 0.2, 0, W, TOP, 40, "Roof"),
	b(-W, TOP - 0.2, 40, W, TOP, D, "Roof"),
	b(-W, TOP, D - 1, W, TOP + 1.2, D, "Parapet"),
	b(-W, TOP, 40, -W + 1, TOP + 1.2, D - 1, "Parapet"),
	b(W - 1, TOP, 40, W, TOP + 1.2, D - 1, "Parapet"),
	b(-CX, TOP, 40, CX, TOP + 1.2, 41, "Parapet"),
	b(-10, F, 13, 10, F + 0.8, 33, "Step"),
}
for _, sx in { -1, 1 } do
	table.insert(shell, b(sx * W, F, 0, sx * WI, 33.4, 1.4, "Wall"))
	table.insert(shell, b(sx * (CX - 0.7), F, 0, sx * (CX + 0.7), 33.4, 1.4, "Pillar"))
	table.insert(shell, b(sx * (CX + 0.7), 15.9, 0, sx * WI, 17.4, 1.4, "Pillar"))
	table.insert(shell, b(sx * (CX + 0.7), 31.9, 0, sx * WI, 33.4, 1.4, "Pillar"))
	for _, z in { 15.15, 28.65, 42.15 } do
		table.insert(shell, b(sx * CX - 0.5, F, z - 0.5, sx * CX + 0.5, 17.4, z + 0.5, "Pillar"))
	end
	table.insert(shell, b(sx * 8, F, 0, sx * (CX - 0.7), F + 1.2, 1, "Wall"))
end
for _, x in { -27, -13.5, 0, 13.5, 27 } do
	table.insert(shell, b(x - 0.5, F, BZ - 0.5, x + 0.5, 17.4, BZ + 0.5, "Pillar"))
end
MuseumLayoutB.Shell = shell :: { Box }

-- Пандусы на балкон в углах заднего корпуса (клин 5 × 16 × 14, подъём к −z).
MuseumLayoutB.Ramps = { { center = V(-30.3, F + 8, 51.5) }, { center = V(30.3, F + 8, 51.5) } }

-- Места: слот 1 — главный пьедестал двора, 2–11 — первый этаж, 12–20 — балкон. Центр — на полу места, face — куда
-- смотрит лицо постамента. unlock — уровень музея (ПРЕДЛОЖЕНИЕ исполнителя: порядок роста по §8.2 «центр и задний
-- корпус → боковые пролёты → балкон», числа уровней как у D48; ждёт решения владельца).
local SX, BKZ = WI - 0.5 - 6.5, D - 1.4 - 0.5 - 6.5
local L, R, Bk = V(1, 0, 0), V(-1, 0, 0), V(0, 0, -1)
MuseumLayoutB.Places = {
	{ slot = 1, zone = "Center", center = V(0, F + 0.8, 23), face = Bk, unlock = 1 },
	{ slot = 2, zone = "Back", center = V(-6.75, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 3, zone = "Back", center = V(6.75, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 4, zone = "Back", center = V(-20.25, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 5, zone = "Back", center = V(20.25, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 6, zone = "Side", center = V(-SX, F, 35.4), face = L, unlock = 1 },
	{ slot = 7, zone = "Side", center = V(SX, F, 35.4), face = R, unlock = 4 },
	{ slot = 8, zone = "Side", center = V(-SX, F, 21.9), face = L, unlock = 4 },
	{ slot = 9, zone = "Side", center = V(SX, F, 21.9), face = R, unlock = 5 },
	{ slot = 10, zone = "Side", center = V(-SX, F, 8.4), face = L, unlock = 5 },
	{ slot = 11, zone = "Side", center = V(SX, F, 8.4), face = R, unlock = 6 },
	{ slot = 12, zone = "Back2", center = V(0, F2, BKZ), face = Bk, unlock = 6 },
	{ slot = 13, zone = "Back2", center = V(-13.5, F2, BKZ), face = Bk, unlock = 7 },
	{ slot = 14, zone = "Back2", center = V(13.5, F2, BKZ), face = Bk, unlock = 7 },
	{ slot = 15, zone = "Side2", center = V(-SX, F2, 35.4), face = L, unlock = 8 },
	{ slot = 16, zone = "Side2", center = V(SX, F2, 35.4), face = R, unlock = 8 },
	{ slot = 17, zone = "Side2", center = V(-SX, F2, 21.9), face = L, unlock = 9 },
	{ slot = 18, zone = "Side2", center = V(SX, F2, 21.9), face = R, unlock = 9 },
	{ slot = 19, zone = "Side2", center = V(-SX, F2, 8.4), face = L, unlock = 10 },
	{ slot = 20, zone = "Side2", center = V(SX, F2, 8.4), face = R, unlock = 10 },
} :: { Place }

-- Свет и мебель (точки в осях музея): люстры (точка подвеса), прожекторы на главный пьедестал, фонари, кадки,
-- скамейки (центр и куда смотрят), постаменты статуй у крыльца (верх).
MuseumLayoutB.Chandeliers = {
	V(-SX, 17.4, 21.9),
	V(SX, 17.4, 21.9),
	V(0, 17.4, 52.6),
	V(-SX, 33.4, 21.9),
	V(SX, 33.4, 21.9),
	V(0, 33.4, 49.5),
}
MuseumLayoutB.Spots = { V(-8.8, F + 2.3, 14.1), V(8.8, F + 2.3, 14.1) }
MuseumLayoutB.SpotTarget = V(0, F + 7, 23)
MuseumLayoutB.Lanterns = {
	V(-4.3, 0.7, -4.6),
	V(4.3, 0.7, -4.6),
	V(-3.8, F, 7),
	V(3.8, F, 7),
	V(-(W + 1.6), 0, -1.8),
	V(W + 1.6, 0, -1.8),
}
MuseumLayoutB.Planters = {
	V(-15.2, F, 4.2),
	V(15.2, F, 4.2),
	V(-15.5, F, 40.5),
	V(15.5, F, 40.5),
	V(-9.6, 0.7, -4.6),
	V(9.6, 0.7, -4.6),
	V(-(W + 1.9), 0, 3.6),
	V(W + 1.9, 0, 3.6),
	V(-(W + 1.9), 0, D + 1.9),
	V(W + 1.9, 0, D + 1.9),
}
MuseumLayoutB.Benches = { { center = V(-14, F, 23), face = L }, { center = V(14, F, 23), face = R } }
MuseumLayoutB.Statues = { V(-13, 2.8, -4.6), V(13, 2.8, -4.6) }
-- Табличка «Музей монстров» над воротами: центр и размер доски.
MuseumLayoutB.Sign = { Center = V(0, 22.1, -0.3), Size = V(18, 5, 0.6) }

-- Неподвижные меши отделки (в осях музея, World/MuseumBKit).
MuseumLayoutB.StaticMeshes = { "Stone", "StoneArches", "Gold", "Wood", "Cloth", "Lead", "Glass", "GlassOut", "Mosaic" }

return MuseumLayoutB
