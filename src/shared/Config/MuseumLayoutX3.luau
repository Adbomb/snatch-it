-- Раскладка музея ×3 (D115–D117, docs/MUSEUM_X3_PLAN.md): тот же музей Б «Двор» (Config/MuseumLayoutB), втрое больше. Поля —
-- те же, что у MuseumLayoutB, оси те же; кто читает — Config/MuseumSet. Втрое — всё здание и места; прежнего, под
-- рост игрока, размера — хранилище со спуском и дверью, скамейки, сундук, бортик крыши, высота лазеров, низкая стенка
-- фасада; своё — высота постаментов, таблички, ступень главного пьедестала, лестница на крышу, свет и краски, место
-- лазера «Вход», полосы и штурвал двери взлома, зоны защиты (под плиту ловушки 7.8).
-- Зависит от Config/MuseumLayoutB.

local B = require(script.Parent.MuseumLayoutB)

type Box = B.Box
type Place = B.Place

local V = Vector3.new
local K = 3 -- во сколько раз здание больше

local MuseumLayoutX3 = {}

-- Копия значения, где числа и точки в K раз больше (таблицы — целиком).
local function times(value: any): any
	if type(value) == "number" or typeof(value) == "Vector3" then
		return value * K
	elseif type(value) == "table" then
		local out = {}
		for key, item in value do
			out[key] = times(item)
		end
		return out
	end
	return value
end

local function points(list: { Vector3 }): { Vector3 }
	return times(list)
end

local function b(x0, y0, z0, x1, y1, z1, role): Box
	return {
		lo = V(math.min(x0, x1), y0, math.min(z0, z1)),
		hi = V(math.max(x0, x1), y1, math.max(z0, z1)),
		role = role,
	}
end

MuseumLayoutX3.Size = times(B.Size)
local S = MuseumLayoutX3.Size
local W, D, WI, F, F2 = S.HalfWidth, S.Depth, S.InnerX, S.Floor, S.Floor2

-- Место 39 × 39. Постаменты: ширина ×3, высота — не ×3 (D116 п. 9): снизу монстра видно, и рост набирает монстр.
MuseumLayoutX3.Cell = times(B.Cell)
MuseumLayoutX3.Pedestal = {
	Common = { 15, 2 },
	Rare = { 19.5, 2.7 },
	Epic = { 33, 3.6 },
	Legendary = { 33, 4.5 },
}
-- Загон вместо тумбы (D123 п. 2, Shared/PenRules): по полу гуляют Обычные и те Редкие, кому хватает места. Field — сторона
-- поля по редкости (D125 п. 3а: Обычному — меньше, в большом он крошка), Center — на главном месте; Height — верх пола
-- (не выше Camera.FloorTolerance — для камеры это пол, а не преграда); Rim — бортики: ширина, верх, на Out шире пола
-- (совпадающих граней нет); Radius — радиус прогулки: половина поля − Gap − половина диагонали монстра, меньше Radius —
-- стоит на тумбе; Plaque — табличка на переднем бортике.
MuseumLayoutX3.Pen = {
	Field = { Common = 24, Rare = 33 },
	Center = { Common = 30, Rare = 42 },
	Height = 0.25,
	Rim = { Width = 0.6, Height = 1.1, Out = 0.1 },
	Gap = 1.25,
	Radius = 5,
	Plaque = { Y = 1.5, Tilt = 45 },
	Role = "Step", -- цвет пола — как у ступени главного пьедестала
}
-- Надбавка к дальности — от прежней ширины 5: «Украсть» 14 / 16.25 / 23 / 27.5 (Обычный … главный пьедестал).
MuseumLayoutX3.ReachBase = B.ReachBase
MuseumLayoutX3.FreeTop = times(B.FreeTop)
MuseumLayoutX3.FreeCube = { Size = 3, Lift = 4 }
MuseumLayoutX3.Stripe = { Width = 0.6, Height = 0.6, Thick = 0.6, At = 0.45 }
-- Главный пьедестал: ступень высотой 2.4 — тремя по StepHeight / Steps, нижние шире на Run (раздел 5 плана).
MuseumLayoutX3.Central = { Z = 69, Step = 60, StepHeight = 2.4, Width = 42, Height = 4.5, Velvet = 1.125 }
local STEPS, RUN = 3, 1
-- Таблички (D117 п. 11): пюпитр запечён в постамент, верх — 2.33 у Обычного, 2.1 у остальных; верх таблички 3.5.
-- У Обычных и пустых мест — меньше (владелец 2026-12-24: закрывать не больше 20 % роста Обычного): верх 3.21, закрыто
-- до 18 % с 60 стадов; большая закрывала бы до 26 %.
MuseumLayoutX3.Lectern = { Offset = 2.25, Top = 2.95, Tilt = 60, Size = V(10, 2.2, 0.2) }
MuseumLayoutX3.LecternBy = { Common = { Top = 2.8, Size = V(7.5, 1.65, 0.2) } }
MuseumLayoutX3.PlaquePixels = 60
MuseumLayoutX3.CentralPlaque = { Y = 2.25, Out = 0.78, Size = V(15.6, 1.8, 0.3) }

-- Крыша: место 21 — первое, с той стороны (+x), где тумба; у участков со side −1 x мест отражается (D117 п. 3).
MuseumLayoutX3.Roof = times(B.Roof)
MuseumLayoutX3.Roof.First = B.Roof.First
-- Тумба Легендарного у входа (D117 п. 2–4) в осях музея: Size — ширина, верх от земли, глубина; x середины — своё у
-- каждого участка (Map.Plots: plinth в сторону side), Z — её z; Stand — z середины монстра и статуи. Stone — полуширина
-- каменного постамента статуи у крыльца (общая модель отделки): закрыт тумбой — статуя стоит на ней, открыт — на нём.
-- Layers — слои снизу вверх: пояс у земли, тело, золотой пояс, верхняя плита (пояс и плита — ровно Size). role — цвет слоя, без него — как у колонн; плита темнее: на солнце цвет
-- колонн выгорает в белый. Сзади тело отступает только на 0.2: прежний каменный постамент статуи (общая модель отделки:
-- x 41.25…72.75, z -38.55…-18.6, верх 6.75) целиком внутри него.
-- Sign — вывеска с именем хозяина (от середины тумбы, y — от земли): доска в золотой рамке Frame стоит в отступе тела,
-- за Size не выходит; Text — доля высоты под надпись. Statue — наибольшие длина, ширина и рост каменной статуи, когда
-- живого монстра на тумбе нет.
MuseumLayoutX3.Plinth = {
	Size = V(67.5, 7.5, 88),
	Z = -62.3,
	Stand = -66.3,
	Stone = 15.75,
	Layers = {
		{ name = "PlinthBase", y0 = 0, y1 = 0.9, inset = 0, back = 0 },
		{ name = "PlinthBody", y0 = 0.45, y1 = 7.2, inset = 0.75, back = 0.2 },
		{ name = "PlinthGold", y0 = 6.6, y1 = 7.05, inset = 0.4, back = 0.1, gold = true },
		{ name = "PlinthTop", y0 = 7.05, y1 = 7.5, inset = 0, back = 0, role = "Step" },
	},
	Sign = {
		Center = V(0, 3.75, -43.5),
		Size = V(54, 5, 0.3),
		Pixels = 20,
		Text = 0.8,
		Frame = { Center = V(0, 3.75, -43.3), Size = V(54.6, 5.5, 0.4) },
	},
	Statue = { length = 30, width = 17.4, height = 21 },
}
MuseumLayoutX3.RoofAccess = {
	Ladder = {
		Foot = B.RoofAccess.Ladder.Foot * K,
		Head = B.RoofAccess.Ladder.Head * K,
		Width = 5,
		Treads = 27,
		Rail = V(0.5, 1.2, 0),
		RailSink = 0.35,
		Tread = V(0, 0.3, 1),
		Guard = { Height = 4, Gap = 2.95, Short = 3 },
	},
	Sign = { Size = V(11, 2, 0.3), Low = 7.5, Back = 1, Post = 0.5, Pixels = 50 },
	-- Shift — на сколько доска стоит от середины плиты по z музея (места 21–24 по порядку и босс): в середине золотой ромб,
	-- ±14 у мест и ±20 у босса (roof_pad в scripts/blender/museum_b_kit.py, × K), доска его не режет
	Label = { Size = V(38, 5, 0.4), Sink = 0.3, Pixels = 20, Shift = { Places = { -15, -15, 15, 15 }, Boss = 21 } },
	Edge = { Height = 12, Thick = 0.5, Court = 60 },
	Floor = times(B.RoofAccess.Floor),
	Spot = { Height = 2.5, Reach = 41 }, -- «Украсть» — с 50, «Display» — с 49.5: меньше 34 не хватит до края крыла
	Zone = { Margin = 1, Above = 20 },
}
MuseumLayoutX3.Boss = times(B.Boss) -- рост 75

-- Пандусы ×3 (угол прежний). Под левым — спуск в хранилище обычного размера (раздел 5 плана: дверь 4 × 11.4, пол на 3
-- ниже — толще пол музея): всё хранилище — прежнее, сдвинутое на VAULT по x и z, и на три ступени длиннее.
local ramp = times({ X0 = B.Ramp.X0, X1 = B.Ramp.X1, Z0 = B.Ramp.Z0, Z1 = B.Ramp.Z1, Side = B.Ramp.Side })
local VAULT = V(-60.2, 0, 90)
local DOOR = B.Ramp.Door
local VAULT_FLOOR = -16 -- пол хранилища от пола первого этажа
local MORE = 3 -- на столько ступеней (и стадов по z) спуск длиннее прежнего
local stair = { X0 = B.Plot.Stair.X0 + VAULT.X, X1 = B.Plot.Stair.X1 + VAULT.X, Z0 = B.Plot.Stair.Z0 + VAULT.Z }
local WELL = 151.5 -- конец колодца лестницы в полу музея: ниже шага 9 голова уже под потолком хранилища
local HALLWAY = 0.8 -- толщина стен прохода от двери до конца колодца

MuseumLayoutX3.Ramps = times(B.Ramps)
MuseumLayoutX3.Ramp = {
	Size = times(B.Ramp.Size),
	X0 = ramp.X0,
	X1 = ramp.X1,
	Z0 = ramp.Z0,
	Z1 = ramp.Z1,
	Slab = times(B.Ramp.Slab),
	Side = ramp.Side,
	Door = {
		X0 = DOOR.X0 + VAULT.X,
		X1 = DOOR.X1 + VAULT.X,
		Height = DOOR.Height,
		Z0 = ramp.Z0 + 0.3,
		Z1 = stair.Z0,
	},
}

-- Корпус ×3; пол — вокруг нового колодца, ступень главного пьедестала — тремя, спуск в хранилище — в своём проходе.
-- Низкие стенки фасада (z 0–3, x ±24…53.4) — прежней высоты: через них видны места 2 и 3 (D117, зал новичка).
local LOW_WALL = 1.2
local BALCONY = 0.6 -- толщина пола балкона
local shell: { Box } = {}
for _, box in B.Shell do
	if box.role ~= "Floor" and box.role ~= "Step" then
		local lo, hi = box.lo * K, box.hi * K
		if box.role == "Wall" and box.hi.Y <= B.Size.Floor + LOW_WALL + 0.01 then
			hi = V(hi.X, F + LOW_WALL, hi.Z)
		end
		if box.role == "Slab" and box.hi.Y < B.Size.Floor2 + 1 then
			-- пол балкона — верх перекрытия, цвет прежний; тёплый — только потолок под ним
			local seam = hi.Y - BALCONY
			table.insert(shell, { lo = V(lo.X, seam, lo.Z), hi = hi, role = "Balcony" })
			hi = V(hi.X, seam, hi.Z)
		end
		table.insert(shell, { lo = lo, hi = hi, role = box.role })
	end
end
table.insert(shell, b(-W, 0, -3 * K, W, F, stair.Z0, "Floor"))
table.insert(shell, b(stair.X1, 0, stair.Z0, W, F, D, "Floor"))
table.insert(shell, b(-W, 0, stair.Z0, stair.X0, F, D, "Floor"))
table.insert(shell, b(stair.X0, 0, WELL, stair.X1, F, D, "Floor"))
local C = MuseumLayoutX3.Central
for k = 1, STEPS do
	local half = C.Step / 2 + (STEPS - k) * RUN
	local y0, y1 = F + C.StepHeight * (k - 1) / STEPS, F + C.StepHeight * k / STEPS
	table.insert(shell, b(-half, y0, C.Z - half, half, y1, C.Z + half, "Step"))
end
local roof = F + DOOR.Height -- верх прохода
table.insert(shell, b(stair.X0 - HALLWAY, F, stair.Z0, stair.X0, roof, WELL + HALLWAY, "Wall"))
table.insert(shell, b(stair.X1, F, stair.Z0, stair.X1 + HALLWAY, roof, WELL + HALLWAY, "Wall"))
table.insert(shell, b(stair.X0, F, WELL, stair.X1, roof, WELL + HALLWAY, "Wall"))
table.insert(shell, b(stair.X0 - HALLWAY, roof, stair.Z0, stair.X1 + HALLWAY, roof + HALLWAY, WELL + HALLWAY, "Wall"))
-- Лист в толще задней стены (World/FarWalls, владелец 2026-12-24): на графике 1 Roblox не рисует деталь, до ближнего края
-- которой дальше 520–560 стадов, — в арках далёких музеев вместо стены видно небо. Лист от Lo до Hi склеен с кубиком Cube в
-- точке Corner — внутри пола у самого фасада: ближний край у них общий, и лист рисуется. По x уже стены на 0.1 с каждой
-- стороны: совпадающих граней нет.
MuseumLayoutX3.FarWall = { Lo = V(-103.4, 4.2, 180.8), Hi = V(103.4, 100.2, 181), Corner = V(102, 2, 4), Cube = 0.4 }
MuseumLayoutX3.Shell = shell

-- Места ×3. Зал новичка (D117 п. 10): первые места ближе к входу — 2 и 8, 3 и 9 меняются местами в зале, номера и
-- уровни открытия прежние.
local SWAP = { [2] = 8, [8] = 2, [3] = 9, [9] = 3 }
local places: { Place } = {}
for slot, own in B.Places do
	local spot = B.Places[SWAP[slot] or slot]
	local center = spot.center * K
	if spot.zone == "Center" then
		center = V(center.X, F + C.StepHeight, center.Z)
	end
	places[slot] = { slot = own.slot, zone = spot.zone, center = center, face = spot.face, unlock = own.unlock }
end
MuseumLayoutX3.Places = places
MuseumLayoutX3.BalconyLevel = B.BalconyLevel

-- Свет и мебель. Числа света — раздел 5а плана: на графике 1 не выгорает.
MuseumLayoutX3.ChandelierScale = B.ChandelierScale * K
MuseumLayoutX3.Chandeliers = points(B.Chandeliers)
MuseumLayoutX3.Lights = {
	Chandelier = { range = 60, brightness = 0.35 },
	Lantern = { range = 24, brightness = 0.31, y = 7.8 },
	Spot = { range = 72, brightness = 0.45, angle = 36 },
	Vault = B.Lights.Vault, -- хранилище прежнего размера
	-- Лампа главного места (1) — сверху. У остальных (D135) — спереди: от центра на ahead к зрителю, на высоте y над полом
	-- места, смотрит на точку aim над центром; ступень — по редкости. Bright — яркость: первый этаж (первая, где лоб пантеры 98 при стене 71, живот
	-- пингвина 180, грива бизона 215); балкон — 0.8 (владелец 2026-12-26: при 1.2 на графике 1
	-- белый живот пингвина спереди выгорал).
	Lamp = {
		y = 27.9,
		range = 42,
		angle = 55,
		brightness = 0.3,
		Front = {
			Common = { ahead = 18, y = 12, aim = 2.5, range = 34, angle = 80 },
			Rare = { ahead = 24, y = 16, aim = 7, range = 48, angle = 75 },
			Epic = { ahead = 32, y = 30, aim = 18, range = 60, angle = 65 },
		},
		Bright = { Floor = 1.2, Balcony = 0.8 },
		Color = Color3.fromHex("DCE8FF"),
	},
}
-- Тёплые потолки и арки (владелец 2026-12-24): перекрытия и меш арок; полы, стены, колонны и площадки крыши прежние.
MuseumLayoutX3.Colors = {
	Slab = Color3.fromRGB(226, 185, 132),
	Balcony = Color3.fromRGB(217, 194, 156),
	Floor = Color3.fromRGB(181, 162, 131),
	Porch = Color3.fromRGB(137, 113, 80),
	Step = Color3.fromRGB(192, 178, 149),
} :: { [string]: Color3 }
MuseumLayoutX3.MeshColors = {
	Mosaic = Color3.fromRGB(209, 204, 191),
	StoneArches = Color3.fromRGB(255, 226, 178),
} :: { [string]: Color3 }
-- Главные меши отделки — в полной точности: фасады смотрят с площади и с полосы, за 250 стадов Roblox их упрощает
MuseumLayoutX3.Precise = { "Stone", "StoneArches", "Gold", "RoofStone", "RoofGold" }
MuseumLayoutX3.MeshScale = { Default = K, Lantern = 2, Planter = 2, Bench = 1 } :: { [string]: number }
local function pedestal(rarity: string): Vector3
	return V(K, MuseumLayoutX3.Pedestal[rarity][2] / B.Pedestal[rarity][2], K)
end
MuseumLayoutX3.PedestalScale = {
	Common = pedestal("Common"),
	Rare = pedestal("Rare"),
	Epic = pedestal("Epic"),
	Legendary = pedestal("Legendary"),
	Center = V(K, C.Height / B.Central.Height, K),
} :: { [string]: Vector3 }
MuseumLayoutX3.Spots = points(B.Spots)
MuseumLayoutX3.SpotTarget = B.SpotTarget * K
MuseumLayoutX3.Lanterns = points(B.Lanterns)
MuseumLayoutX3.Planters = points(B.Planters)
-- Кадки у фасада (1 и 2) и на крыльце (5 и 6) — в стороне: не закрывают с точки «домой» места 2 и 3 (зал новичка)
for i, x in { [1] = -49, [2] = 49, [5] = -30, [6] = 30 } do
	local at = MuseumLayoutX3.Planters[i]
	MuseumLayoutX3.Planters[i] = V(x, at.Y, at.Z)
end
MuseumLayoutX3.Benches = {}
for i, bench in B.Benches do
	MuseumLayoutX3.Benches[i] = { center = bench.center * K, face = bench.face }
end
MuseumLayoutX3.Statues = {}
for i, statue in B.Statues do
	MuseumLayoutX3.Statues[i] = {
		kind = statue.kind,
		item = statue.item,
		top = statue.top * K,
		face = statue.face,
		length = statue.length * K,
		width = statue.width * K,
		height = statue.height * K,
	}
end
MuseumLayoutX3.Themes = B.Themes
MuseumLayoutX3.Sign = { Center = B.Sign.Center * K, Size = B.Sign.Size * K, Pixels = B.Sign.Pixels / K }
MuseumLayoutX3.OwnerTag = B.OwnerTag * K
MuseumLayoutX3.StaticMeshes = B.StaticMeshes

-- Механика в осях участка (y от пола первого этажа).
local P = B.Plot
local function moved(at: Vector3, y: number, z: number): Vector3
	return V(at.X + VAULT.X, y, at.Z + z)
end
-- Защита: зоны ×3, но под самое широкое устройство — плиту ловушки 7.8: она не ложится ни на нижнюю из трёх ступеней
-- главного пьедестала, ни на луч лазера «Галерея», ни на кадки, ни на постаменты 33.
local DEVICE = 3.9 -- полуширина плиты
local allowed, forbidden = times(P.Allowed), times(P.Forbidden)
local clear = C.Step / 2 + (STEPS - 1) * RUN + DEVICE
local beam = P.Lasers.Gallery.z * K
allowed[1][2], allowed[1][4] = -clear, C.Z + clear
allowed[2][1], allowed[2][4] = clear, C.Z + clear
allowed[3][3], allowed[3][4] = C.Z + clear, beam - DEVICE
allowed[4][3] = beam + DEVICE
forbidden[2] = { -clear, clear, C.Z - clear, C.Z + clear }
local pot = 1.4 * MuseumLayoutX3.MeshScale.Planter + DEVICE -- 1.4 — полуширина обода кадки (меш Planter)
for i, planter in { [5] = 3, [6] = 4 } do -- запретная зона → кадка за главным пьедесталом
	local at = MuseumLayoutX3.Planters[planter]
	forbidden[i] = { at.X - pot, at.X + pot, at.Z - pot, at.Z + pot }
end
MuseumLayoutX3.Plot = {
	-- хранилище обычного размера: комната 66.2 × 22.2 × 11.8 под левой половиной заднего корпуса
	Vault = {
		X0 = P.Vault.X0 + VAULT.X,
		X1 = P.Vault.X1 + VAULT.X,
		Z0 = P.Vault.Z0 + VAULT.Z,
		Z1 = P.Vault.Z1 + VAULT.Z + MORE,
		Floor = VAULT_FLOOR,
		Ceiling = -F,
		Wall = P.Vault.Wall,
	},
	Stair = { X0 = stair.X0, X1 = stair.X1, Z0 = stair.Z0, Steps = -VAULT_FLOOR - 1 },
	VaultExit = V(P.VaultExit.X + VAULT.X, P.VaultExit.Y, ramp.Z0 - 2),
	-- подход к двери: ноша до 18 × 13.5 уменьшается за 11 стадов до проёма (прежде 3.6 — под ношу 12.5 × 6.5)
	VaultApproach = { X0 = -WI, X1 = -66, Z0 = 123, Z1 = stair.Z0 + 0.5, Out = 4.5 },
	VaultTerminal = moved(P.VaultTerminal, P.VaultTerminal.Y - MORE, VAULT.Z + MORE),
	VaultSecurity = moved(P.VaultSecurity, P.VaultSecurity.Y - MORE, VAULT.Z + MORE),
	-- две лампы — на прежней высоте от потолка, третья — над лестницей
	VaultLights = {
		moved(P.VaultLights[1], -F - 1.8, VAULT.Z + MORE / 2),
		moved(P.VaultLights[2], -F - 1.8, VAULT.Z + MORE / 2),
		moved(P.VaultLights[3], P.VaultLights[3].Y, VAULT.Z),
	},
	Chest = { Center = P.Chest.Center * K, Face = P.Chest.Face },
	Door = {
		Size = P.Door.Size * K,
		At = P.Door.At * K,
		Hack = V(0, 3, P.Door.At.Z * K),
		-- штурвал и лампа — на уровне игрока, а не в середине ворот высотой 48
		Look = {
			Band = 1.5,
			LowY = 3.6,
			HighY = 44.3,
			Wheel = 7.2,
			Hub = 2.7,
			WheelY = 8,
			Lamp = Vector2.new(2.4, 1.5),
			LampY = 13.3,
		},
		-- щиты по бокам ворот (D126) — только у ×3: от столба ворот до боковой стены, в толще фасада (z — как у двери), от
		-- пола до 47 над землёй: выше — перемычка корпуса
		Shield = {
			X0 = 24,
			X1 = P.Inside.MaxX * K,
			Top = 47 - F, -- над полом первого этажа
			Thick = 0.5,
			Color = Color3.fromHex("5AD1FF"),
			Transparency = 0.6,
		},
	},
	Lasers = { -- высота луча прежняя: перепрыгнуть можно так же
		-- «Вход» — вплотную за столбами ворот (их задняя грань — z 4.2), иначе луч обходят за столбом
		Entrance = { z = 5.8, length = P.Lasers.Entrance.length * K, y = P.Lasers.Entrance.y },
		Gallery = { z = beam, length = P.Lasers.Gallery.length * K, y = P.Lasers.Gallery.y },
	},
	Inside = {
		MinX = P.Inside.MinX * K,
		MaxX = P.Inside.MaxX * K,
		MinZ = P.Inside.MinZ * K,
		MaxZ = P.Inside.MaxZ * K,
		MinY = P.Inside.MinY,
		MaxY = P.Inside.MaxY * K,
	},
	Allowed = allowed,
	Forbidden = forbidden,
	ShowcaseClear = MuseumLayoutX3.Pedestal.Legendary[1] / 2 + DEVICE,
}

return MuseumLayoutX3
