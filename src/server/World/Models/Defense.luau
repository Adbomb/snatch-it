-- Устройства защиты музея кодом (D37, D46) — временная Part-версия в стиле D48-C (пачка Pack4_d48_defense, рендеры
-- assets/concepts/d48/c2/devices): тёмно-синий, белый, золото; детали Glow — подсветка состояния (цвет States,
-- ставит DefenseService: дежурит — бирюзовый, сработал — красный, сломан — серый). Ловушка, капкан, робот-охранник,
-- усиленная дверь, лазер; Bubble Trap и Disco Trap (D143): огни пола и шара переключает клиент (SnareFxController).
-- Начало координат — центр устройства на уровне пола зала (у лазера — середина луча на полу,
-- луч вдоль X). Всё Plastic, кроме неона (подсветка, луч, глаз робота). Совпадающих граней нет: накладки выступают ≥ 0.1
-- или детали встык. Размеры от набора музея передаёт DefenseService: ловушка и капкан — во сколько раз шире (высота не
-- меняется), дверь — размер и вид (Layout.Plot.Door), лазер — длина, высота и толщина луча; робот один и тот же.
-- Без загрузок в Roblox. Зависит от ModelBuilder, Config/UITokens (цвета диско-пола).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local UITokens = require(ReplicatedStorage.Shared.Config.UITokens)
local ModelBuilder = require(ServerScriptService.Server.World.ModelBuilder)

local B = ModelBuilder.Brick
local V = Vector3.new
local hex = Color3.fromHex
local UPRIGHT = CFrame.Angles(0, 0, math.rad(90)) -- ось цилиндра вертикально
local ALONG_Z = CFrame.Angles(0, math.rad(90), 0)
local PANEL_GAP = 0.1 -- полотно двери ниже проёма на столько
local PROMPT_NEAR = 1 -- точка взлома ближе этого к середине полотна — подсказка на самом полотне

local C = {
	navy = hex("26345E"),
	navyDark = hex("1A2440"),
	white = hex("F4F7FB"),
	gold = hex("E9B43C"),
	steel = hex("5E7186"),
	red = hex("FF3B3B"),
	blue = hex("1F6FE0"),
	bubble = hex("BFEFFF"),
	violet = hex("5A14C8"),
}

-- цвета плиток диско-пола (эти же — у клиента: Config/UITokens.Defense.Disco)
local DISCO = UITokens.Defense.Disco.Colors

local NEON = { material = Enum.Material.Neon, name = "Glow", shadow = false }

local Defense = {}

-- Цвета подсветки по состояниям (как в defense_rigs.json фазы 2).
Defense.States = {
	idle = hex("39E1FF"),
	detect = hex("FFB020"),
	active = hex("FF3B3B"),
	attack = hex("FF3B3B"),
	hit = hex("F4F7FB"),
	broken = hex("3A3D46"),
	hack = hex("FF7A1A"),
	open = hex("4CE07A"),
}

local function disc(radius: number, height: number, y: number, color: Color3, extra: { [string]: any }?)
	local props: { [string]: any } = { shape = "Cylinder" }
	for k, v in extra or {} do
		props[k] = v
	end
	return B(V(height, radius * 2, radius * 2), CFrame.new(0, y, 0) * UPRIGHT, color, props)
end

-- Ловушка: плита с золотой рамкой, подсвеченная середина, шипы. k — во сколько раз шире (DefenseRules.ModelScale).
function Defense.Trap(k: number): { ModelBuilder.Brick }
	local bricks = {
		B(V(2.6 * k, 0.2, 2.6 * k), V(0, 0.1, 0), C.navy),
		B(V(2.2 * k, 0.12, 2.2 * k), V(0, 0.26, 0), C.gold),
		B(V(1.6 * k, 0.06, 1.6 * k), V(0, 0.35, 0), C.red, NEON),
	}
	for _, at in { V(-0.75, 0, -0.75), V(0.75, 0, -0.75), V(-0.75, 0, 0.75), V(0.75, 0, 0.75) } do
		table.insert(bricks, B(V(0.3 * k, 0.5, 0.3 * k), at * k + V(0, 0.57, 0), C.white))
	end
	return bricks
end

-- Капкан: круглое основание, две стальные челюсти, подсвеченное кольцо. k — как у ловушки.
function Defense.Snare(k: number): { ModelBuilder.Brick }
	return {
		disc(1.0 * k, 0.2, 0.1, C.navy),
		disc(0.75 * k, 0.06, 0.23, C.red, NEON),
		B(V(1.7 * k, 0.45, 0.24 * k), V(0, 0.425, -0.72 * k), C.steel),
		B(V(1.7 * k, 0.45, 0.24 * k), V(0, 0.425, 0.72 * k), C.steel),
		disc(0.25 * k, 0.3, 0.4, C.gold),
	}
end

-- Bubble Trap (D143): светящаяся площадка и прозрачный пузырь над ней с пузырьками поменьше. k — как у ловушки.
function Defense.Bubble(k: number): { ModelBuilder.Brick }
	local function bubble(size: number, at: Vector3): ModelBuilder.Brick
		return B(V(size, size, size), at, C.bubble, {
			shape = "Ball",
			material = Enum.Material.Glass,
			transparency = 0.6,
			name = "Bubble",
			shadow = false,
			tags = { "BubbleTrap" },
		})
	end
	return {
		disc(1.25 * k, 0.24, 0.12, C.blue),
		disc(1.05 * k, 0.12, 0.3, C.white),
		disc(0.8 * k, 0.1, 0.41, C.red, NEON),
		bubble(1.3 * k, V(0, 0.65 * k + 0.7, 0)),
		bubble(0.36 * k, V(0.75 * k, 0.5 * k + 0.7, 0.3 * k)),
		bubble(0.24 * k, V(-0.7 * k, 1.1 * k + 0.7, -0.35 * k)),
	}
end

-- Disco Trap (D143): цветной пол 3 × 3 и диско-шар на стойке над головой вора (и высокого: до 8 стадов). Плитки и
-- грани шара — «Tile»: цвета переключает клиент. k — как у ловушки (шар и стойка по высоте те же).
function Defense.Disco(k: number): { ModelBuilder.Brick }
	local bricks = {
		B(V(2.5 * k, 0.2, 2.5 * k), V(0, 0.1, 0), C.violet),
		B(V(2.3 * k, 0.1, 2.3 * k), V(0, 0.25, 0), C.red, NEON),
		B(V(0.4, 10.6, 0.4), V(0, 5.5, 1.4 * k), C.steel), -- стойка сзади площадки
		B(V(0.4, 0.4, 1.4 * k + 0.4), V(0, 11, 0.7 * k), C.steel), -- перекладина
		B(V(0.2, 0.5, 0.2), V(0, 10.55, 0), C.steel),
		B(
			V(1.9, 1.9, 1.9),
			V(0, 9.4, 0),
			C.white,
			{ shape = "Ball", name = "DiscoBall", shadow = false, tags = { "DiscoBall" } }
		),
	}
	local step = 0.74 * k
	for x = -1, 1 do
		for z = -1, 1 do
			local color = DISCO[(x + 1 + (z + 1) * 2) % #DISCO + 1]
			table.insert(
				bricks,
				B(V(0.68 * k, 0.16, 0.68 * k), V(x * step, 0.38, z * step), color, {
					material = Enum.Material.Neon,
					name = "Tile",
					shadow = false,
					tags = { "DiscoTile" },
				})
			)
		end
	end
	return bricks
end

-- Робот-охранник: стоит на месте, лицо −Z (визор «Eye» — неон, над ним шкала HP).
function Defense.Robot(): { ModelBuilder.Brick }
	return {
		B(V(1.8, 0.8, 1.4), V(0, 0.4, 0), C.navy),
		B(V(2.4, 2.4, 1.8), V(0, 2.0, 0), C.white),
		B(V(1.4, 0.4, 0.1), V(0, 2.4, -0.95), C.red, NEON),
		B(V(0.5, 1.8, 0.6), V(-1.45, 2.0, 0), C.navy),
		B(V(0.5, 1.8, 0.6), V(1.45, 2.0, 0), C.navy),
		B(V(1.8, 1.3, 1.5), V(0, 3.85, 0), C.white),
		B(
			V(1.4, 0.35, 0.12),
			V(0, 3.95, -0.81),
			C.red,
			{ material = Enum.Material.Neon, name = "Eye", shadow = false }
		),
		B(V(0.2, 0.7, 0.2), V(0, 4.85, 0), C.gold),
		B(V(0.4, 0.4, 0.4), V(0, 5.4, 0), C.red, NEON),
	}
end

-- Усиленная дверь в проёме входа (door — Layout.Plot.Door): полотно с зазором 0.1 от откосов, золотые полосы, штурвал
-- замка и лампа выступают вперёд; их размеры и высоты — door.Look.
function Defense.Door(door: any): { ModelBuilder.Brick }
	local size, look = door.Size, door.Look
	local w, h, d = size.X - 0.2, size.Y - PANEL_GAP, size.Z
	local wheel = CFrame.new(0, look.WheelY, 0) * ALONG_Z
	return {
		B(V(w, h, d), V(0, h / 2, 0), C.navy, { name = "Panel" }),
		B(V(w, look.Band, d + 0.2), V(0, look.LowY, 0), C.gold),
		B(V(w, look.Band, d + 0.2), V(0, look.HighY, 0), C.gold),
		B(V(d + 0.4, look.Wheel, look.Wheel), wheel, C.gold, { shape = "Cylinder" }),
		B(V(d + 0.6, look.Hub, look.Hub), wheel, C.steel, { shape = "Cylinder" }),
		B(V(look.Lamp.X, look.Lamp.Y, d + 0.3), V(0, look.LampY, 0), C.red, NEON),
	}
end

-- Где на полотне «Panel» подсказка взлома: сдвиг от его середины до точки door.Hack; nil — середина и есть эта точка.
function Defense.PromptOffset(door: any): Vector3?
	local offset = door.Hack - V(0, (door.Size.Y - PANEL_GAP) / 2, door.At.Z)
	return if offset.Magnitude > PROMPT_NEAR then offset else nil
end

-- Лазер поперёк прохода: две стойки с золотыми колпаками и подсвеченными излучателями, луч на высоте y длиной length и
-- толщиной thick.
function Defense.Laser(length: number, y: number, thick: number): { ModelBuilder.Brick }
	local half = length / 2
	local bricks = {}
	for _, x in { -half, half } do
		table.insert(bricks, B(V(0.7, y + 0.6, 0.7), V(x, (y + 0.6) / 2, 0), C.navy))
		table.insert(bricks, B(V(0.9, 0.3, 0.9), V(x, y + 0.75, 0), C.gold))
		table.insert(bricks, B(V(0.8, 0.3, 0.8), V(x, y, 0), C.red, NEON))
	end
	table.insert(
		bricks,
		B(
			V(length - 0.8, thick, thick),
			V(0, y, 0),
			C.red,
			{ material = Enum.Material.Neon, name = "Beam", shadow = false }
		)
	)
	return bricks
end

return Defense
