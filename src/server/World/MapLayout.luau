-- Раскладка карты (D36, утверждённый рисунок заказчика; D22) только данными. Безопасная зона — поле травы между
-- земляными обрывами: у дальней стены (+Z) пять музеев в ряд входом к полю, у каждого спереди слева (по +X —
-- левая рука игрока, смотрящего на музеи) поле качалки с огромной гантелью и табличкой «Улучшение»; у переднего
-- края — лавка «Продажа» сбоку от коридора уровней. Коридор уходит в -Z: зоны трассы подряд (D86: зона —
-- ступень биома, на карте GameConfig.MapZones), игрок проходит зону N, чтобы попасть в N+1.
-- Место музеев, размер площади, лавки и поля качалки — из набора музея (Config/MuseumSet, D117 п. 1): у старого и у
-- музея ×3 они разные. Зависит от GameConfig и Config/MuseumSet.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)
local MuseumSet = require(ReplicatedStorage.Shared.Config.MuseumSet)

local MAP = MuseumSet.Map
local MapLayout = {}

-- Обрыв (D75, решение владельца 2026-11-28): безопасная зона кончается обрывом, трасса зон лежит ниже на Drop.
-- С края обрыва игрок бросает Ловибум; вниз ведут спуски в полосах бега (Ramp).
MapLayout.Drop = 16 -- по снимкам референса: стена обрыва — четыре ряда клетки по 4 стада

-- Высоты верхних граней поверхностей: разные, чтобы плоскости не мерцали (у Baseplate шаблона верх на 0).
MapLayout.Heights = {
	Ground = 0.1, -- трава безопасной зоны
	Water = -1.2, -- уровень воды вокруг острова
	Track = 0.1 - MapLayout.Drop, -- земля коридора зон (под плитами полов)
	Path = 0.3 - MapLayout.Drop, -- полы зон
	Floor = MuseumSet.Layout.Size.Floor, -- пол музеев (PartBuilder.FloorTop): на ступень выше травы
}

-- Безопасная зона: от входа в коридор (z = 0) до дальней стены; коридор уровней — полоса ±CorridorHalf.
-- CanyonOuter — край плато каньона от оси: от ширины площади он не зависит (D117 п. 7).
MapLayout.SafeZone = MAP.SafeZone
MapLayout.CanyonOuter = MAP.CanyonOuter
MapLayout.Trees = MAP.Trees -- деревья на боковых террасах и обрывах: места по z (World/WorldBuilder, World/Plaza)
MapLayout.Water = MAP.Water -- вода вокруг острова: ширина и длина, z середины (WorldBuilder.BuildWater)
MapLayout.Plaza = MAP.Plaza -- площадь музея ×3: край каньона, дорожки, кусты (World/Plaza); у старого музея — nil
MapLayout.CorridorHalf = 92

-- Обрывы (D36): земля 30 с травой поверху; у безопасной зоны сзади и по бокам — уступом: нижняя терраса
-- Low высотой и Terrace вглубь, за ней верхний обрыв. Outer — ширина плато за обрывом.
MapLayout.Cliff = {
	height = 30,
	grass = 3,
	low = 12,
	lowGrass = 2,
	terrace = 14,
	outer = 60,
	lip = 1, -- трава нависает над гранью обрыва
}

-- Участки: начало музея (середина фасада на земле, вход в -Z; MuseumSet.Layout) — PlotCFrame; место и поворот — в
-- наборе. Участок 1 — по +X (левая рука игрока).
local PLOTS = MAP.Plots
MapLayout.PlotXs = {} :: { number }
for index, plot in PLOTS do
	MapLayout.PlotXs[index] = plot.x
end
MapLayout.PlotOrder = MAP.Order -- в каком порядке участки занимают игроки
assert(
	#PLOTS == GameConfig.World.PlotCount and #MAP.Order == #PLOTS,
	"MapLayout: число участков не совпадает с GameConfig.World.PlotCount"
)

function MapLayout.PlotCFrame(index: number): CFrame
	local plot = PLOTS[index]
	return CFrame.new(plot.x, 0, plot.z) * CFrame.Angles(0, math.rad(plot.turn), 0)
end

-- Поле качалки и табличка «Улучшение» участка — в координатах участка (x — от оси музея). У музея с тумбой Легендарного
-- (side) — с другой стороны от неё (D117 п. 5).
function MapLayout.PlotYard(index: number): { field: Vector2, sign: Vector2 }
	local k = if PLOTS[index].side > 0 then -1 else 1
	local yard = MAP.Yard
	return { field = yard.field * Vector2.new(k, 1), sign = yard.sign * Vector2.new(k, 1) }
end

-- Проём под хранилищем музея index (D101: под задним корпусом, со стенами): мировые x0, x1, z0, z1. Участок повёрнут
-- только на четверти оборота — проём остаётся по осям.
function MapLayout.VaultHole(index: number): (number, number, number, number)
	local plot, v = PLOTS[index], MuseumSet.Layout.Plot.Vault
	assert(plot.turn % 90 == 0, "MapLayout: участок повёрнут не на четверть оборота")
	local cos = math.round(math.cos(math.rad(plot.turn)))
	local sin = math.round(math.sin(math.rad(plot.turn)))
	local ax, az = v.X0 - v.Wall, v.Z0 - v.Wall
	local bx, bz = v.X1 + v.Wall, v.Z1 + v.Wall
	local x0, z0 = ax * cos + az * sin, az * cos - ax * sin
	local x1, z1 = bx * cos + bz * sin, bz * cos - bx * sin
	return plot.x + math.min(x0, x1), plot.x + math.max(x0, x1), plot.z + math.min(z0, z1), plot.z + math.max(z0, z1)
end

-- Занятые места перед музеем в координатах участка (середина и стороны по земле): тумба, поле качалки, табличка.
function MapLayout.PlotBusy(index: number): { { center: Vector2, size: Vector2 } }
	local yard, plinth = MapLayout.PlotYard(index), MuseumSet.Layout.Plinth
	local busy = {
		{ center = yard.field, size = GameConfig.Gym.FieldSize },
		{ center = yard.sign, size = GameConfig.Gym.SignSpace },
	}
	if plinth then
		table.insert(busy, {
			center = Vector2.new(PLOTS[index].side * PLOTS[index].plinth, plinth.Z),
			size = Vector2.new(plinth.Size.X, plinth.Size.Z),
		})
	end
	return busy
end

-- Лавка «Продажа» у переднего края сбоку от полосы броска, лицом к полю (D41: World/Models/Shops; D104 — ближе к уровням;
-- место — в наборе: у старого музея x −62; вид — D106). ~34 × 32 ст.: от полосы (|x| ≤ 40) — не меньше 4.8, от поля
-- качалки участка 4 (x -72…-60, z 42…54) — 5.8. Лавка «Аура» убрана с карты (LOGIC_PLAN 1з): механики у неё нет; модель
-- (World/ShopKit) и её место в наборе (MAP.Shops.Aura) остались — вернуть её значит вернуть строку сюда.
MapLayout.Shops = {
	{ kind = "Sell", position = MAP.Shops.Sell },
}

-- Оси лавки (World/ShopKit): начало — середина основания на земле, лицо (−z) — к полю (+Z).
function MapLayout.ShopFrame(position: Vector3): CFrame
	local base = position + Vector3.new(0, MapLayout.Heights.Ground, 0)
	return CFrame.lookAt(base, base + Vector3.new(0, 0, 1))
end

-- Точка появления посередине поля, лицом к уровням (D104).
MapLayout.Spawn = { position = Vector3.new(0, MapLayout.Heights.Ground, 52), size = Vector3.new(8, 0.4, 8) } -- D101 §8.4

-- Полоса броска вдаль (D75): вдоль края обрыва у входа в коридор, между спусками; площадки нет. Игрок на полосе
-- (|x| ≤ halfX, z от края обрыва до z1) видит шкалу и бросает; сервер проверяет то же место (InThrowEdge).
-- z0…z1 — сама светлая полоса на траве (за красной линией Safe Zone).
MapLayout.ThrowEdge = { halfX = 40, z0 = -1, z1 = 9 } -- по снимку: 20 клеток по 4 в ширину, ряды 4, 4 и 2

function MapLayout.InThrowEdge(position: Vector3): boolean
	local edge = MapLayout.ThrowEdge
	-- запас 6 по z: сервер видит бегущего игрока позади его настоящего места (задержка сети)
	return math.abs(position.X) <= edge.halfX + 3 and position.Z >= -1.5 and position.Z <= edge.z1 + 6
end

-- Цирковые пушки D102 (владелец 2026-12-12; заменяет пять мест D101 п. 12): пушка появляется у игрока, вставшего на
-- полосу броска, видна всем; дулом к обрыву (−z), центр плиты 13 × 17 — на x игрока, зажатом в ±max (крайние плиты
-- целиком внутри стен каньона x ±halfX, запас 1.5). Между центрами пушек — не меньше gap (свободное место ≥ 14 стад):
-- занято — ближайшее свободное место. Место выбирается так, чтобы для остальных игроков (до count пушек — участков 5)
-- место оставалось всегда: иначе три пушки через 19 стад закрыли бы всю полосу. Плита стоит на клетках полосы (верх
-- клеток — Ground + 0.12, buildThrowEdge), свешивается дулом над краем; z — центр плиты.
MapLayout.Cannons =
	{ max = 32, gap = 14, count = GameConfig.World.PlotCount, z = 8.6, y = MapLayout.Heights.Ground + 0.12 }

function MapLayout.CannonFrame(x: number): CFrame
	local c = MapLayout.Cannons
	return CFrame.new(x, c.y, c.z)
end

-- Сколько ещё пушек встанет на полосу рядом с занятыми местами taken (жадно слева направо — для отрезка это наибольшее
-- число).
local function room(taken: { number }): number
	local c = MapLayout.Cannons
	local n, x = 0, -c.max
	while x <= c.max + 1e-6 do
		local block = nil
		for _, t in taken do
			if math.abs(t - x) < c.gap - 1e-6 then
				block = math.max(block or -math.huge, t + c.gap)
			end
		end
		if block then
			x = block
		else
			n += 1
			x += c.gap
		end
	end
	return n
end

-- Место новой пушки для игрока на x (D102): ближайшее к x свободное (до занятых taken — не меньше gap, внутри ±max), после
-- которого остальным ещё хватит места; nil — места нет (пушек уже count).
function MapLayout.CannonPlace(x: number, taken: { number }): number?
	local c = MapLayout.Cannons
	local need = c.count - #taken - 1 -- сколько пушек должно встать после этой
	if need < 0 then
		return nil
	end
	-- кандидаты: сам x и границы, где меняется свобода и запас (шаг gap от занятых и от краёв)
	local candidates = { math.clamp(x, -c.max, c.max) }
	local anchors = { -c.max, c.max }
	for _, t in taken do
		table.insert(anchors, t)
	end
	for _, a in anchors do
		for k = -c.count, c.count do
			table.insert(candidates, a + k * c.gap)
		end
	end
	local best: number? = nil
	for _, p in candidates do
		if p >= -c.max - 1e-6 and p <= c.max + 1e-6 and (best == nil or math.abs(p - x) < math.abs(best - x)) then
			local free = true
			for _, t in taken do
				free = free and math.abs(t - p) >= c.gap - 1e-6
			end
			if free then
				local after = table.clone(taken)
				table.insert(after, p)
				if room(after) >= need then
					best = p
				end
			end
		end
	end
	return best
end

-- Стоит ли игрок на полосе броска (D102: пушка появляется сама) — сама шашечка, без запаса InThrowEdge, на земле.
function MapLayout.OnThrowStrip(position: Vector3): boolean
	local edge = MapLayout.ThrowEdge
	return math.abs(position.X) <= edge.halfX
		and position.Z >= edge.z0
		and position.Z <= edge.z1
		and position.Y <= MapLayout.Heights.Ground + 8
end

-- Середина полосы броска: куда ставят игрока тесты и где появляется награда, если игрока уже нет.
MapLayout.ThrowSpot = Vector3.new(0, MapLayout.Heights.Ground, (MapLayout.ThrowEdge.z0 + MapLayout.ThrowEdge.z1) / 2)

-- Трасса зон (D75) — строго по снимкам референса владельца (2026-11-28), размеры сняты по клеткам (клетка — 4
-- стада): каньон шириной 2 × TrackHalf = 80 (20 клеток), зоны одной длины ZoneSize (D88 — ниже; D76 — у всех 40),
-- на карте — GameConfig.MapZones (D86). По бокам каньона, до прежних обрывов (±CorridorHalf), — уступы высотой
-- Terrace над безопасной зоной: стены каньона поднимаются выше базы, наверху трава и деревья. DecorSize — длина зоны, под которую сделан прежний декор зон
-- (на трассе D75 он не строится).
-- D88 (2026-12-05): зона — ZoneSegments кусков каньона по ZoneSegment = 48 (12 клеток), ZoneSize = 144.
MapLayout.ZoneSegment = GameConfig.World.ZoneSegment
MapLayout.ZoneSegments = GameConfig.World.ZoneSegments
MapLayout.ZoneSize = MapLayout.ZoneSegment * MapLayout.ZoneSegments
MapLayout.ZoneGrowth = 1
MapLayout.TrackHalf = 40
MapLayout.Terrace = 18
MapLayout.DecorSize = 95

function MapLayout.ZoneLength(index: number): number
	return math.round(MapLayout.ZoneSize * MapLayout.ZoneGrowth ^ (index - 1))
end
MapLayout.ZoneHalfWidth = MapLayout.TrackHalf
-- Рамок, ворот и стен между зонами нет (D41): зоны различают пол с узором, полоса-граница и голограмма названия.
MapLayout.HologramSize = Vector2.new(40, 7) -- надпись уровня, стадов (D49: только название)
-- Масштаб надписи по зоне (id из GameConfig.Zones), остальные — 1. «ПУСТЫНЯ» на 35 % меньше (решение владельца
-- 2026-11-13): крупная надпись перекрывала площадку Сфинкса на подходе.
MapLayout.HologramScale = { Desert = 0.65 } :: { [string]: number }
-- Центр надписи над полом: низ на 16.5 — выше головы и выше боссов (пёс 9.8, торговец 14.9), не мешает обзору.
MapLayout.HologramHeight = 20
MapLayout.HologramInset = 10 -- от входа в зону вглубь
MapLayout.PylonX = 86 -- светящиеся столбики на границах зон, у обрывов
-- Сквозные полосы (D66): во всех 10 зонах по обе стороны от площадки босса — прямой свободный бег от входа до выхода
-- зоны. В полосах |x| Lane[1]..Lane[2] нет ни одной твёрдой детали на высоте LaneHeight[1]..LaneHeight[2] над полом
-- зоны (ступени и поддоны ниже — пробегаются, крыши и мосты выше — не мешают). Проверка — scripts/lune/check_world.
MapLayout.Lane = { 48, 66 }
MapLayout.LaneHeight = { 1.1, 7 }
MapLayout.SafeLabel = Vector2.new(54, 6) -- надпись «БЕЗОПАСНАЯ ЗОНА» на траве у входа в коридор
-- Ночной барьер (D41): сплошная стена во всю ширину коридора на входе в опасную зону, только ночью. height — высота
-- стены, которая не пускает (её края уходят в стены каньона, невидима). Видимое полотно (D104: не уходит краями в
-- стены) — по проёму: шириной 2 × (ZoneHalfWidth − inset), высотой curtainHeight. Замер 2026-12-12: внутренние грани
-- стен каньона зоны 1 у входа — x = ±40, их верх — 24.3 (полотно до 24.1).
MapLayout.Barrier = { height = 28, thickness = 1, inset = 0.1, curtainHeight = 24 }
local ZONES_START = 0
local ZONE_COUNT = #GameConfig.Zones
local STARTS: { number } = {} -- мировая z входа в зону; [ZONE_COUNT + 1] — конец трассы
do
	local z = ZONES_START
	for index = 1, ZONE_COUNT do
		STARTS[index] = z
		z -= MapLayout.ZoneLength(index)
	end
	STARTS[ZONE_COUNT + 1] = z
end
MapLayout.ZonesEnd = STARTS[ZONE_COUNT + 1]

-- Опасная зона (D37): коридор уровней — от входа в зону 1 (z = 0) вглубь, в ширину коридора.
function MapLayout.InDangerZone(position: Vector3): boolean
	return position.Z < ZONES_START and math.abs(position.X) <= MapLayout.CorridorHalf + 2
end

-- Мировая z входа в зону index (сторона безопасной зоны).
function MapLayout.ZoneStartZ(index: number): number
	return STARTS[index]
end

-- CFrame зоны: центр пола, -Z смотрит на вход (к безопасной зоне), +Z — на выход в следующую зону.
function MapLayout.ZoneCFrame(index: number): CFrame
	local center = Vector3.new(0, MapLayout.Heights.Path, STARTS[index] - MapLayout.ZoneLength(index) / 2)
	return CFrame.lookAt(center, center + Vector3.new(0, 0, 1))
end

-- Точка перед входом в зону (снаружи, по центру проёма) — куда возвращать игрока.
function MapLayout.ZoneEntrance(index: number): Vector3
	return Vector3.new(0, MapLayout.Heights.Path, MapLayout.ZoneStartZ(index) + 4)
end

-- Куда ночью уводить всех из зон (D21): поле перед входом в коридор.
MapLayout.NightReturn = Vector3.new(0, MapLayout.Heights.Ground, 12)

-- Босс и его 4 предмета (D37) в локальных координатах зоны (x поперёк коридора, z от центра; вход на
-- z = -Size/2). Босс — в центре зоны (круг радиусом 16 свободен от оформления во всех зонах), постаменты
-- раскиданы вокруг него не в ряд; мимо проходят по бокам коридора.
MapLayout.BossSpot = Vector2.new(0, -5)
MapLayout.ArtSlots = {
	Vector2.new(-12, -13),
	Vector2.new(11, -11),
	Vector2.new(-9, 7),
	Vector2.new(13, 5),
}
MapLayout.PedestalHeight = 2.5

-- Площадка босса (D43): у зоны с записью предметы стоят прямо на площадке вокруг босса, без постаментов, каждый со
-- своим поворотом (turn, градусы вокруг вертикали; 0 — как на постаменте). Места те же, что у постаментов (ArtSlots),
-- top — высота площадки над полом зоны под предметами, radius — край площадки от места босса (декор — за ним).
-- Площадку строит декор зоны (World/Models/FleaMarket, SubwayStation). Зоны без записи — постаменты D37.
MapLayout.Arenas = {
	[2] = {
		top = 0.3,
		radius = 24,
		turns = { 28, -40, 115, -150 },
	},
	-- «Королевский люк» (D54): предметы на бархатных подушках, верх подушки — top (World/Models/SubwayStation).
	[3] = {
		top = 0.6,
		radius = 24,
		turns = { -25, 40, 145, -125 },
	},
	-- «Ложе Сфинкса» (D59): Сфинкс лежит на ковре 16 × 34 (лапы к входу), поэтому места существ — свои, дальше общих
	-- ArtSlots (slots, в координатах зоны): на краю площадки r 31, не под боссом и не на ковре; верх плиты — top.
	[4] = {
		floor = 0.34, -- верх поля площадки: на нём стоит и ходит Сфинкс (место босса — BossService.HomeOf)
		top = 0.58,
		radius = 31,
		turns = { -35, 30, 150, -140 },
		slots = { Vector2.new(-22, -18), Vector2.new(23, -16), Vector2.new(-22, 12), Vector2.new(21, 13) },
	},
	-- «Замёрзшее озеро» (D64, World/Models/GlacierHall): Йети (рост 24.7) стоит в центре на верху мозаики (floor), во сне
	-- глыба — рядом справа; места существ — на краю площадки r 32, не под Йети и не у глыбы; верх плиты — top.
	[5] = {
		floor = 0.7,
		top = 1.08,
		radius = 32,
		turns = { -35, 30, 150, -140 },
		slots = { Vector2.new(-22, -18), Vector2.new(23, -16), Vector2.new(-22, 12), Vector2.new(21, 13) },
	},
}

-- Временные тестовые площадки закрытых боссов (этап C босса 10, 2026-11-15): только в Studio с DevMode — там, где
-- закрытый босс вообще строится (BossService.ClosedAllowed); в опубликованной игре их нет. Площадка — ровный пол сбоку
-- от карты (x — центр, за коридором ±CorridorHalf), в полосе z своей зоны: D49 держит бойца в зоне по z. Зона, её
-- декор и пути не меняются. Удалить площадку — убрать запись (и World/Models/TestArena).
MapLayout.TestArenas = {
	[10] = { x = 330, size = Vector2.new(150, 92) },
} :: { [number]: { x: number, size: Vector2 } }

-- Место обучения (D55) в зоне 1 «Свалка»: у входа слева, вне круга настоящего пса и мест его предметов, на свободной
-- от декора площадке (проверено по кирпичам Junkyard). creature — учебное существо, dog — личный учебный пёс.
MapLayout.Tutorial = { zone = 1, creature = Vector2.new(-46, -36), dog = Vector2.new(-48, -16) }

-- CFrame низа учебного существа (лицом ко входу) и места личного пса (лицом к существу).
function MapLayout.TutorialPoints(): (CFrame, CFrame)
	local cfg = MapLayout.Tutorial
	local frame = MapLayout.ZoneCFrame(cfg.zone)
	local creature = frame * CFrame.new(cfg.creature.X, 0, cfg.creature.Y)
	local dogAt = (frame * CFrame.new(cfg.dog.X, 0, cfg.dog.Y)).Position
	return creature, CFrame.lookAt(dogAt, Vector3.new(creature.Position.X, dogAt.Y, creature.Position.Z))
end

-- Границы острова (трава и плато за обрывами) — для земли и воды вокруг.
local cliff = MapLayout.Cliff
local OUTER_X = MapLayout.SafeZone.halfX + cliff.terrace + cliff.outer
MapLayout.Island = {
	minX = -OUTER_X,
	maxX = OUTER_X,
	minZ = MapLayout.ZonesEnd - cliff.outer,
	maxZ = MapLayout.SafeZone.back + cliff.terrace + cliff.outer,
}

-- Точки предметов у боссов: верх постаментов (D37), лицом ко входу в зону; у зоны с площадкой (Arenas) — на
-- площадке, со своим поворотом (у площадки со своими местами slots — на них).
export type ArtSlotPoint = { name: string, cframe: CFrame, zone: number, slot: number }

function MapLayout.ArtSlotPoints(): { ArtSlotPoint }
	local points: { ArtSlotPoint } = {}
	for zone = 1, math.min(ZONE_COUNT, #GameConfig.Biomes) do -- старый цикл (OldLoop): зона N — босс биома N
		local frame = MapLayout.ZoneCFrame(zone)
		local arena = MapLayout.Arenas[zone]
		for slot, spot in (arena and arena.slots) or MapLayout.ArtSlots do
			local top = if arena
				then frame * CFrame.new(spot.X, arena.top, spot.Y) * CFrame.Angles(0, math.rad(arena.turns[slot]), 0)
				else frame * CFrame.new(spot.X, MapLayout.PedestalHeight, spot.Y)
			local name = ("Boss%d_Slot%d"):format(zone, slot)
			table.insert(points, { name = name, cframe = top, zone = zone, slot = slot })
		end
	end
	return points
end

return MapLayout
