-- Раскладка музея Б «Двор» (D101, болванка v3 и отделка v2 приняты владельцем 2026-12-11; docs/D101_PLAN.md §8):
-- корпус буквой П вокруг двора, два этажа, главный пьедестал в центре двора, 19 мест 13 × 13 в галереях, на крыше —
-- 4 места Легендарных и босс (D112). Оси музея: начало — середина фасада на земле, x поперёк, y вверх, вход в −z.
-- Корпус — детали Part (столкновения), отделка — меши набора World/MuseumBKit. Хранилище — под задним корпусом, спуск
-- по лестнице под левым пандусом (единственное свободное место заднего корпуса: 19 мест плана Б v3 не двигаются).
-- Данные механики (хранилище, сундук, дверь, лазеры, зоны защиты) — в таблице Plot, в осях участка: начало — середина
-- фасада на полу первого этажа (y = Size.Floor над землёй), вход в −z (так их берут GameConfig.Defense и сервисы).
-- Ни от чего не зависит.

export type Box = { lo: Vector3, hi: Vector3, role: string }
-- Слой тумбы: высоты от земли, отступ внутрь от Size спереди и по бокам (inset) и сзади (back), золото или камень.
export type PlinthLayer = {
	name: string,
	y0: number,
	y1: number,
	inset: number,
	back: number,
	gold: boolean?,
	role: string?, -- цвет по роли (World/Models/MuseumB); без неё — как у колонн
}
export type Plinth = {
	Size: Vector3,
	Z: number,
	Stand: number,
	Stone: number,
	Layers: { PlinthLayer },
	Sign: {
		Center: Vector3,
		Size: Vector3,
		Pixels: number,
		Text: number,
		Frame: { Center: Vector3, Size: Vector3 },
	},
	Statue: { length: number, width: number, height: number },
}
-- Лист в толще задней стены для вида издалека (World/FarWalls): углы листа, середина и сторона кубика у фасада.
export type FarWall = { Lo: Vector3, Hi: Vector3, Corner: Vector3, Cube: number }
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
	Epic = { 11, 2.4 }, -- D112 п. 4 (было 8.5): под рост 10.5; высота прежняя
	Legendary = { 11, 3 },
}
-- Постамент шире ReachBase: на половину разницы дальше работают подсказки и проверки расстояния (PartBuilder.Reach).
MuseumLayoutB.ReachBase = 5
-- Верх-индикатор свободного и закрытого места (ширина), голограмма свободного места (размер, подъём над верхом тумбы),
-- полоса редкости на лице постамента (доля ширины, высота, толщина, на какой доле высоты) — PartBuilder, Plaque, MuseumB.
MuseumLayoutB.FreeTop = 4.6
MuseumLayoutB.FreeCube = { Size = 1, Lift = 1.9 }
MuseumLayoutB.Stripe = { Width = 0.6, Height = 0.4, Thick = 0.2, At = 0.45 }
-- Главный пьедестал двора: ступень 20 × 20 × 0.8, пьедестал 14 × 14 × 3, центр по z; Velvet — толщина бархата на нём
-- (меш TopCentralVelvet): экспонат без темы верха стоит на бархате, а не в нём.
MuseumLayoutB.Central = { Z = 23, Step = 20, StepHeight = 0.8, Width = 14, Height = 3, Velvet = 0.75 }
-- Пюпитр с табличкой: отступ от лица постамента (как LECT в museum_b_kit.py), центр таблички над полом, наклон, размер.
-- Табличка шире пюпитра: имя читается с обычной камеры игрока (D105 П5, дизайнер; было 2.4 × 0.9, наклон 55); нижний
-- край над верхом пюпитра (1.4), верхний — перед крышкой постамента «Эпический» (зазор ≈ 0.04).
MuseumLayoutB.Lectern = { Offset = 0.75, Top = 1.97, Tilt = 45, Size = V(4.4, 1.4, 0.12) }
MuseumLayoutB.PlaquePixels = 120 -- точек на стад у текста табличек
-- Своя табличка у редкости места (Common — и пустое, и закрытое): Top и Size вместо Lectern; нет записи — как у всех
MuseumLayoutB.LecternBy = {} :: { [string]: { Top: number, Size: Vector3 } }
-- Меши отделки, которые Roblox не упрощает вдали (дальше 250 стадов)
MuseumLayoutB.Precise = {} :: { string }
-- Табличка главного постамента — на его лицевой грани, поверх золотой рамки (y — центр над полом).
MuseumLayoutB.CentralPlaque = { Y = 1.5, Out = 0.26, Size = V(5.2, 1.2, 0.1) }
-- Крыша (D112 п. 5–6, владелец 2026-12-20): площадки с выступом наружу на кронштейнах. Top — верх плит, Pad — верх
-- плиты места над ними (мешь RoofStone), на нём стоят Легендарные и босс, лицом к площади (−z). Крылья — x Inner…Outer
-- (Outer 39: до крыши соседа остаётся 12), z Front…Back; площадка босса — между ними, z BossFront…BossBack: продлена
-- за заднюю стену (z 61), иначе длинные боссы ниже Легендарных. First — номер первого места крыши в профиле (после
-- мест музея), Places — середины мест (1 и 2 — передние, нечётные — слева, если смотреть с площади), Width и Depth — сколько модель занимает на месте (GameConfig.MonsterSize).
MuseumLayoutB.Roof = {
	Top = 36,
	Pad = 0.6,
	Inner = 16.3,
	Outer = 39,
	Front = -3,
	Back = 64,
	BossFront = 36.5,
	BossBack = 71.5,
	First = 21,
	Width = 22.5,
	Depth = 33.3,
	Places = { V(27.65, 0, 13.75), V(-27.65, 0, 13.75), V(27.65, 0, 47.25), V(-27.65, 0, 47.25) },
}
-- Тумба Легендарного у входа (D117 п. 2–4) — только у музея ×3 (Config/MuseumLayoutX3); здесь её нет.
MuseumLayoutB.Plinth = nil :: Plinth?
-- Лист в задней стене для вида издалека — тоже только у музея ×3: у этого с полосы видно всё.
MuseumLayoutB.FarWall = nil :: FarWall?
-- Доступ на крышу (D112, D123, Services/RoofAccessService): лестница у перил балкона слева, если смотреть с площади, —
-- от пола балкона (Foot) к переднему краю площадки босса (Head), наискосок, чтобы голова не задевала край крыла.
-- Width — ширина, Guard — невидимые поручни. Sign — табличка над началом лестницы: доска Size, её низ на Low над полом, на
-- Back перед первой ступенью, столбы толщиной Post. Label — подпись пустого места на плите крыши: доска Size в середине
-- плиты, утоплена на Sink. Pixels — точек на стад у надписи.
-- Edge — невидимый бортик по наружному краю крыши и поперёк двора над фасадом (наружу не спрыгнуть, во двор — можно).
-- Spot — невидимые точки «Украсть» в середине мест: высота над плитой; Reach — насколько дальше обычного они
-- работают (монстр занимает почти всё место). Zone — запас к контуру крыши и высота проверки «на крыше».
MuseumLayoutB.RoofAccess = {
	Ladder = {
		Foot = V(16.6, 18.8, 24.4),
		Head = V(13.4, 36, 36.35),
		Width = 2.6,
		Treads = 9,
		Rail = V(0.3, 0.9, 0),
		RailSink = 0.25, -- тетива ниже плоскости ступеней на столько
		Tread = V(0, 0.3, 1),
		Guard = { Height = 4, Gap = 1.75, Short = 3 },
	},
	Sign = { Size = V(5, 1.2, 0.2), Low = 6, Back = 0.6, Post = 0.3, Pixels = 80 },
	Label = { Size = V(16, 2.2, 0.3), Sink = 0.2, Pixels = 45 },
	Edge = { Height = 12, Thick = 0.5, Court = 20 }, -- Court — от какой высоты перекрыт фасад над двором
	-- невидимый пол поверх плит мест: площадка босса ±Boss по x, крыло от WingIn до WingOut; Gap — отступ от краёв по z
	Floor = { Boss = 15.9, BossGap = 0.4, WingIn = 16.55, WingOut = 38.75, WingGap = 0.25 },
	Spot = { Height = 2.5, Reach = 9 },
	Zone = { Margin = 1, Above = 20 },
}
-- Пойманный босс на крыше (правила — Shared/RoofBossRules): рост Height — самый большой на крыше (D111), вдоль крыши
-- (x) не шире MaxWidth, спереди назад (z) не глубже MaxDepth; не влезает — масштаб целиком. Перед габарита — Front.
MuseumLayoutB.Boss = {
	Height = 25,
	MaxWidth = 32.4,
	MaxDepth = 34.4,
	Front = 37,
}

local W, D, WI = 34.5, 61, 33.1
local F, F2, TOP = 1.4, 18.8, 34.8
local CX, BZ = 18.5, 44
local RF = MuseumLayoutB.Roof

local function b(x0, y0, z0, x1, y1, z1, role): Box
	return {
		lo = V(math.min(x0, x1), y0, math.min(z0, z1)),
		hi = V(math.max(x0, x1), y1, math.max(z0, z1)),
		role = role,
	}
end

-- Лестница в хранилище (под левым пандусом): x, z начала спуска, конец колодца по z; проём двери в торце пандуса.
local STAIR_X0, STAIR_X1, STAIR_Z0 = -WI, -28.2, 45
local RAMP_X0, RAMP_X1, RAMP_Z0, RAMP_Z1 = 27.8, 32.8, 44.5, 58.5

-- Корпус: пол (с колодцем лестницы хранилища), крыльцо, стены, столбы, перекрытия (над пандусами — проёмы),
-- колонны, крыша (светлая плита + терракотовый слой 0.2), парапеты заднего корпуса. Роли красит World/Models/MuseumB.
local shell = {
	b(-W, 0, -3, W, F, STAIR_Z0, "Floor"),
	b(STAIR_X1, 0, STAIR_Z0, W, F, D, "Floor"),
	b(-W, 0, STAIR_Z0, STAIR_X0, F, D, "Floor"),
	b(STAIR_X0, 0, RAMP_Z1, STAIR_X1, F, D, "Floor"), -- колодец лестницы — только под пандусом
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
	b(-RAMP_X0, 17.4, 40, RAMP_X0, F2, D - 1.4, "Slab"),
	b(-W, 33.4, 0, -CX, TOP - 0.2, 40, "Slab"),
	b(CX, 33.4, 0, W, TOP - 0.2, 40, "Slab"),
	b(-W, 33.4, 40, W, TOP - 0.2, D, "Slab"),
	b(-W, TOP - 0.2, 0, -CX, TOP, 40, "Roof"),
	b(CX, TOP - 0.2, 0, W, TOP, 40, "Roof"),
	b(-W, TOP - 0.2, 40, W, TOP, D, "Roof"),
	b(-RF.Outer, TOP, RF.Front, -RF.Inner, RF.Top, RF.Back, "Platform"),
	b(RF.Inner, TOP, RF.Front, RF.Outer, RF.Top, RF.Back, "Platform"),
	b(-RF.Inner, TOP, RF.BossFront, RF.Inner, RF.Top, RF.BossBack, "Platform"),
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
	-- перекрытие заднего корпуса у пандуса: до пандуса и за ним
	table.insert(shell, b(sx * RAMP_X0, 17.4, 40, sx * WI, F2, RAMP_Z0, "Slab"))
	table.insert(shell, b(sx * RAMP_X0, 17.4, RAMP_Z1, sx * WI, F2, D - 1.4, "Slab"))
end
for _, x in { -27, -13.5, 0, 13.5, 27 } do
	table.insert(shell, b(x - 0.5, F, BZ - 0.5, x + 0.5, 17.4, BZ + 0.5, "Pillar"))
end
MuseumLayoutB.Shell = shell :: { Box }

-- Пандусы на балкон в углах заднего корпуса: клин 5 × 17.4 × 14 от пола до пола балкона, подъём к −z (верх — у
-- колоннады заднего корпуса, z RAMP_Z0). Правый — сплошной клин; левый — полый (Hollow): наклонная плита, боковая
-- стенка и торец с дверью в хранилище, под ним лестница.
MuseumLayoutB.Ramps = {
	{ center = V(-(RAMP_X0 + RAMP_X1) / 2, F + (F2 - F) / 2, (RAMP_Z0 + RAMP_Z1) / 2), hollow = true },
	{ center = V((RAMP_X0 + RAMP_X1) / 2, F + (F2 - F) / 2, (RAMP_Z0 + RAMP_Z1) / 2) },
}
MuseumLayoutB.Ramp = {
	Size = V(RAMP_X1 - RAMP_X0, F2 - F, RAMP_Z1 - RAMP_Z0),
	X0 = RAMP_X0,
	X1 = RAMP_X1,
	Z0 = RAMP_Z0,
	Z1 = RAMP_Z1,
	Slab = 0.8, -- толщина наклонной плиты полого пандуса
	-- полый пандус: толщина боковой стенки, её отступ внутрь, на сколько ниже плиты, верх косяка двери от пола балкона;
	-- Into — на сколько плита шире пандуса у наружной стены (прячется в ней, иначе вдоль стены щель)
	Side = { Thick = 0.5, Inset = 0.2, Drop = 0.3, Lintel = 1.2, Into = 0.5 },
	Door = { X0 = -32.6, X1 = -28.6, Height = 11.4, Z0 = 44.6, Z1 = 45 }, -- проём в торце (от пола; D112 п. 3, было 9.6)
}

-- Места: слот 1 — главный пьедестал двора, 2–11 — первый этаж, 12–20 — балкон. Центр — на полу места, face — куда
-- смотрит лицо постамента. unlock — уровень музея (D122: уровень 1 — главный пьедестал,
-- 4 задних внизу и одно боковое; боковые внизу — уровни 2–6; балкон — 6–10; число мест уровня — SlotsByLevel).
-- Задние места первого этажа (2–5) сдвинуты к оси (D112 п. 4; было ±6.75 и ±20.25), шаг 12.5 = MonsterSize.MaxWidth: с
-- постаментом 11 и монстром шириной 12.5 на местах 4 и 5 до пандуса остаётся 2.8 — персонаж проходит на балкон.
local SX, BKZ = WI - 0.5 - 6.5, D - 1.4 - 0.5 - 6.5
local L, R, Bk = V(1, 0, 0), V(-1, 0, 0), V(0, 0, -1)
MuseumLayoutB.Places = {
	{ slot = 1, zone = "Center", center = V(0, F + 0.8, 23), face = Bk, unlock = 1 },
	{ slot = 2, zone = "Back", center = V(-6.25, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 3, zone = "Back", center = V(6.25, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 4, zone = "Back", center = V(-18.75, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 5, zone = "Back", center = V(18.75, F, BKZ), face = Bk, unlock = 1 },
	{ slot = 6, zone = "Side", center = V(-SX, F, 35.4), face = L, unlock = 1 },
	{ slot = 7, zone = "Side", center = V(SX, F, 35.4), face = R, unlock = 2 },
	{ slot = 8, zone = "Side", center = V(-SX, F, 21.9), face = L, unlock = 3 },
	{ slot = 9, zone = "Side", center = V(SX, F, 21.9), face = R, unlock = 4 },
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

-- С какого уровня открыт балкон (первое место второго этажа).
MuseumLayoutB.BalconyLevel = 99
for _, p in MuseumLayoutB.Places do
	if p.center.Y > F + 1 and p.unlock < MuseumLayoutB.BalconyLevel then
		MuseumLayoutB.BalconyLevel = p.unlock
	end
end

-- Люстры (точка подвеса; D112 п. 1): размер ChandelierScale от меша набора, на границах между местами, над местом 12 —
-- две по бокам. Ни одна не заходит в объём места (13 × 13, до верха Эпического 10.5 на постаменте): на первом этаже низ
-- люстры 14.88 против 14.3. На втором потолок ниже (низ был бы 30.88 против 31.7), а между местами всего 0.5, поэтому
-- подвес утоплен в плиту крыши на Sunk — низ 31.75. Тест — scripts/lune/check_museum_layout.luau.
MuseumLayoutB.ChandelierScale = 0.6
local Sunk = 0.87
MuseumLayoutB.Chandeliers = { V(0, 17.4, BKZ), V(-6.75, 33.4 + Sunk, BKZ), V(6.75, 33.4 + Sunk, BKZ) }
for _, sx in { -SX, SX } do
	for _, z in { 15.15, 28.65 } do
		table.insert(MuseumLayoutB.Chandeliers, V(sx, 17.4, z))
		table.insert(MuseumLayoutB.Chandeliers, V(sx, 33.4 + Sunk, z))
	end
end
-- Свет и мебель (точки в осях музея): прожекторы на главный пьедестал, фонари, кадки, скамейки (центр и куда
-- смотрят), постаменты статуй у крыльца (верх).
-- Свет: дальность и яркость ламп (цвет — World/Models/MuseumB): люстры, фонари (y — высота огня), прожекторы главного
-- пьедестала (D112 п. 2: было 2, угол 50 — белое у монстров выгорало), хранилище. Lamp — лампа места над занятым
-- постаментом: высота над полом места (там же прожектор презентации), дальность, угол, яркость (PartBuilder).
MuseumLayoutB.Lights = {
	Chandelier = { range = 20, brightness = 0.75 }, -- D112: люстр 11 вместо 6
	Lantern = { range = 12, brightness = 0.9, y = 3.9 },
	Spot = { range = 24, brightness = 0.9, angle = 36 },
	Vault = { range = 26, brightness = 1 },
	Lamp = { y = 9.3, range = 14, angle = 55, brightness = 1 },
}
-- Свои краски набора: роли корпуса (World/Models/MuseumB, ROLE) и меши отделки по имени; пусто — обычные.
MuseumLayoutB.Colors = {} :: { [string]: Color3 }
MuseumLayoutB.MeshColors = {} :: { [string]: Color3 }
-- Размер мешей отделки: Default — у всех, остальные — по имени меша (люстры — ChandelierScale).
MuseumLayoutB.MeshScale = { Default = 1 } :: { [string]: number }
-- Размер мешей постамента по редкости и Center — у главного (пусто — Default): ширина и высота растут по-разному.
MuseumLayoutB.PedestalScale = {} :: { [string]: Vector3 }
MuseumLayoutB.Spots = { V(-8.8, F + 2.3, 14.1), V(8.8, F + 2.3, 14.1) }
MuseumLayoutB.SpotTarget = V(0, 8.2, 23)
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
-- Статуи (владелец 2026-12-11: вдвое крупнее, песчаник стен с тёмной обводкой): верх постамента, куда смотрит
-- монстр (D104: к уровням — от музея на поле, -Z; было — на ось ворот), наибольшие длина (вдоль взгляда), ширина и
-- рост модели. Верх постамента — 10.4 по x × 6.55 по z (scripts/blender/museum_b_kit.py).
MuseumLayoutB.Statues = {
	{
		kind = "Ceratops",
		item = "Z3PagodaCeratops",
		top = V(-19, 2.25, -9.525),
		face = V(0, 0, -1),
		length = 10,
		width = 5.8,
		height = 7,
	},
	{
		kind = "Kirin",
		item = "Z3BlossomKirin",
		top = V(19, 2.25, -9.525),
		face = V(0, 0, -1),
		length = 10,
		width = 5.8,
		height = 7,
	},
}
-- Темы верха постамента по монстру (меши Top<тема><редкость> набора); у остальных — верх постамента без темы, у
-- главного пьедестала — бархат (как пустой).
MuseumLayoutB.Themes = {} :: { [string]: string }
-- Табличка «Музей монстров» над воротами: центр и размер доски.
MuseumLayoutB.Sign = { Center = V(0, 22.1, -0.3), Size = V(18, 5, 0.6), Pixels = 40 }
-- Круглое фото и ник владельца над табличкой (D41), в осях участка (y — от пола первого этажа).
MuseumLayoutB.OwnerTag = V(0, 29.1, -1.5)

-- Неподвижные меши отделки (в осях музея, World/MuseumBKit).
MuseumLayoutB.StaticMeshes = {
	"Stone",
	"StoneArches",
	"Gold",
	"Wood",
	"Cloth",
	"Lead",
	"Glass",
	"GlassOut",
	"Mosaic",
	"RoofStone",
	"RoofGold",
}

-- Механика в осях участка (y от пола первого этажа). P — перевод точки из осей музея.
local function P(x: number, y: number, z: number): Vector3
	return V(x, y - F, z)
end
local VAULT_FLOOR = -13 -- пол хранилища от пола первого этажа (как у D48)
local DOOR_TOP = 16 - 0.1 -- верх полотна двери взлома (зазор до проёма — World/Models/Defense)
MuseumLayoutB.Plot = {
	-- хранилище под задним корпусом: внутренний объём и толщина стен; потолок — низ пола музея
	Vault = {
		X0 = -WI,
		X1 = WI,
		Z0 = 40.4,
		Z1 = D - 1.4,
		Floor = VAULT_FLOOR,
		Ceiling = -F,
		Wall = 0.8,
	},
	-- лестница: ширина по x, начало по z (ступени по 1 вниз к +z до пола хранилища)
	Stair = { X0 = STAIR_X0, X1 = STAIR_X1, Z0 = STAIR_Z0, Steps = -VAULT_FLOOR - 1 },
	-- куда выставить чужого (перед дверью под пандусом, лицом из прохода) и подсказки хранилища
	VaultExit = P(-30.6, F + 3, 42.6),
	-- подход к двери (x0, x1, z0, z1): ноша владельца уменьшается здесь, ещё до проёма (D112 п. 3); Out — запас на
	-- обратный рост, чтобы на границе размер не дёргался
	VaultApproach = { X0 = -WI, X1 = -22, Z0 = 41, Z1 = STAIR_Z0 + 0.5, Out = 1.5 },
	VaultTerminal = P(-20, F - 10.5, 58.4),
	VaultSecurity = P(-8, F - 10.5, 58.4),
	VaultLights = { P(-14, F - 3.2, 50), P(10, F - 3.2, 50), P(-30.6, F + 6, 50) },
	-- сундук «В инвентарь» во дворе у ворот слева, замок смотрит на ковёр
	Chest = { Center = P(-10.5, F, 6), Face = V(1, 0, 0) },
	-- дверь взлома в воротах (проём 12 × 16) и лазеры поперёк прохода: у ворот и за главным пьедесталом
	-- Hack — откуда мерить расстояние до взломщика, там же подсказка. Look — вид двери (World/Models/Defense), высоты от
	-- пола: две золотые полосы (толщина Band), штурвал и его ступица (диаметры), лампа (ширина, высота)
	Door = {
		Size = V(12, 16, 0.6),
		At = P(0, F + 8, 0.7),
		Hack = P(0, F + 8, 0.7),
		Look = {
			Band = 0.5,
			LowY = 1.2,
			HighY = DOOR_TOP - 1.2,
			Wheel = 2.4,
			Hub = 0.9,
			WheelY = DOOR_TOP / 2,
			Lamp = Vector2.new(0.8, 0.5),
			LampY = DOOR_TOP - 0.4,
		},
	},
	Lasers = {
		Entrance = { z = 3, length = 12, y = 2.4 },
		Gallery = { z = 37, length = 36, y = 2.4 }, -- имя прежнее (сохранения): поперёк двора за пьедесталом
	},
	-- «в музее»: внутренний пол (x, z) обоих этажей; высота — от пола первого этажа до потолка второго
	Inside = { MinX = -WI, MaxX = WI, MinZ = 0.1, MaxZ = D - 1.4, MinY = -2, MaxY = 32 - F },
	-- защита на полу первого этажа (x0, x1, z0, z1): ловушка, робот и капкан — во дворе у главного пьедестала, за ним
	-- и у пандусов; не на ковре и у ворот, не на ступени пьедестала, не у скамеек и кадок, не у двери хранилища
	Allowed = {
		{ -17.6, -10.8, 13, 33.6 },
		{ 10.8, 17.6, 13, 33.6 },
		{ -17.6, 17.6, 33.6, 35.8 }, -- за пьедесталом, по обе стороны от луча лазера «Галерея» (z 37)
		{ -17.6, 17.6, 38.2, 43.2 },
		{ -27.5, -19.6, 42, 44.4 },
		{ 19.6, 33.1, 42, 44.4 },
	},
	Forbidden = {
		{ -4.6, 4.6, 0, 13 }, -- ковёр, фонари и ворота
		{ -10.4, 10.4, 12.6, 33.4 }, -- ступень главного пьедестала и канат
		{ -16, -12, 20.6, 25.4 }, -- скамейки
		{ 12, 16, 20.6, 25.4 },
		{ -17.6, -13.4, 38.4, 42.6 }, -- кадки
		{ 13.4, 17.6, 38.4, 42.6 },
		{ -33.1, -27.5, 41.9, 45 }, -- дверь хранилища
	},
	ShowcaseClear = 6.6, -- от центра места (13 × 13)
}

return MuseumLayoutB
