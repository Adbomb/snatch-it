--!strict
-- «Живые монстры» (D114): моргание и живинки поверх клипа покоя. Только показ на клиенте, сервер не участвует.
-- Расписание — чистая функция зерна особи и времени: время разбито на отрезки (BlinkEvery, MoveEvery), в каждом — одно
-- моргание (иногда двойное) и одно движение со случайным сдвигом внутри отрезка; у особей свои сдвиги — не в такт.
-- Моргание: веки — детали LidL и LidR на голове (rig.Lids, Util/ItemFactory; у открытого глаза прозрачны и лежат под
-- бровью), закрывая глаз, съезжают вниз по нему. У второй головы (rig.Lids[…].clock) своё расписание морганий. Вид без век
-- (GameConfig.MonsterLife.EyeGlow: глаза-огоньки) вместо них гасит свечение карты этой части.
-- Движения вида — Config/MonsterLife, дыхание — клип покоя вида.
-- Кто решает, живой ли монстр сейчас: Controllers/CreatureController (двор, крыша, руки) и World/CaptureFx (сцена поимки).
-- Зависит от Config/GameConfig (MonsterLife), Config/MonsterLife.

local Config = script.Parent.Config
local L = require(Config.GameConfig).MonsterLife
local Moves = require(Config.MonsterLife)

local HEAD_SEED = 4211 -- сдвиг зерна у каждой следующей головы: моргает не в такт первой

local CreatureLife = {}

-- Случайное число 0…1 по зерну особи, номеру отрезка и соли — одно и то же при каждом вызове.
local function roll(seed: number, n: number, salt: number): number
	return (math.sin((seed % 9973) * 12.9898 + (n % 4096) * 78.233 + salt * 37.719) * 43758.5453) % 1
end

-- Номер отрезка длиной every и время внутри него; у особи свой сдвиг.
local function slot(seed: number, t: number, every: number, salt: number): (number, number)
	local own = t + roll(seed, 0, salt) * every
	local n = math.floor(own / every)
	return n, own - n * every
end

local function smooth(x: number): number
	local k = math.clamp(x, 0, 1)
	return k * k * (3 - 2 * k)
end

-- Насколько закрыт глаз (0 — открыт, 1 — закрыт) через u с после начала моргания.
local function blinkAt(u: number): number
	if u <= 0 or u >= L.BlinkTime then
		return 0
	end
	local side = L.BlinkTime * L.BlinkSide -- закрывается и открывается по стольку, между ними закрыт
	return smooth(math.min(u, L.BlinkTime - u) / side)
end

-- Насколько закрыты глаза морганием в момент t: 0…1.
function CreatureLife.Blink(seed: number, t: number): number
	local n, u = slot(seed, t, L.BlinkEvery, 1)
	u -= roll(seed, n, 2) * L.BlinkSpread
	local again = if roll(seed, n, 3) < L.DoubleBlink then blinkAt(u - L.DoubleGap) else 0
	return math.max(blinkAt(u), again)
end

-- Какая живинка идёт в момент t и сколько секунд от её начала; nil — никакая.
function CreatureLife.Move(itemId: string, seed: number, t: number): (Moves.Move?, number)
	local list = Moves[itemId]
	if not list then
		return nil, 0
	end
	local n, u = slot(seed, t, L.MoveEvery, 4)
	u -= roll(seed, n, 5) * L.MoveSpread
	-- по кругу из #list движений: в каждом круге — все, начало круга и направление случайны (подряд одно и то же редко)
	local round = math.floor(n / #list)
	local step = n - round * #list
	local first = math.floor(roll(seed, round, 6) * #list)
	local dir = if roll(seed, round, 7) < 0.5 then 1 else -1
	local move = list[(first + dir * step) % #list + 1]
	if u < 0 or u >= move.Time then
		return nil, 0
	end
	return move, u
end

-- Насколько закрыты глаза живинкой в момент u: по ключам Eyes { время, 0…1 }.
local function eyesAt(keys: { Moves.Key }, u: number): number
	local a = keys[1]
	for i = 2, #keys do
		local b = keys[i]
		if u < b[1] then
			return a[2] + (b[2] - a[2]) * smooth((u - a[1]) / (b[1] - a[1]))
		end
		a = b
	end
	return a[2]
end

-- Поворот части по ключам дорожки в момент u (радианы).
local function track(keys: { Moves.Key }, u: number): (number, number, number)
	local a = keys[1]
	if u <= a[1] then
		return 0, 0, 0
	end
	for i = 2, #keys do
		local b = keys[i]
		if u < b[1] then
			local k = smooth((u - a[1]) / (b[1] - a[1]))
			return math.rad(a[2] + (b[2] - a[2]) * k),
				math.rad(a[3] + (b[3] - a[3]) * k),
				math.rad(a[4] + (b[4] - a[4]) * k)
		end
		a = b
	end
	return 0, 0, 0
end

-- Добавить живинку move (u — секунды от начала, weight — сила 0…1) к позе out ([часть] = Transform сустава).
-- Возвращает, насколько она закрывает глаза (0…1).
function CreatureLife.Pose(move: Moves.Move, u: number, weight: number, out: { [string]: CFrame }): number
	for name, keys in move.Tracks do
		local x, y, z = track(keys, u)
		out[name] = (out[name] or CFrame.identity) * CFrame.Angles(x * weight, y * weight, z * weight)
	end
	return if move.Eyes then weight * eyesAt(move.Eyes, u) else 0
end

type Lid = { motor: Motor6D, part: BasePart, slide: Vector3 }
export type Life = {
	itemId: string,
	seed: number,
	-- по головам: веки, видны ли они сейчас и насколько закрыт глаз в прошлом кадре (0…1)
	eyes: { { lids: { [string]: Lid }, shut: boolean, closed: number } },
	glow: BasePart?, -- часть с глазами-огоньками вместо век
	look: SurfaceAppearance?, -- её карта, пока огоньки притушены, и своё свечение этой карты
	power: number,
	blink: number, -- сила моргания и живинок 0…1: включаются и гаснут за Fade
	move: number,
}

-- Живость особи; nil — у вида нет ни век, ни живинок (прежний покой).
function CreatureLife.New(itemId: string, rig: any, seed: number): Life?
	if not rig or not (rig.Lids or Moves[itemId] or L.EyeGlow[itemId]) then
		return nil
	end
	local eyes = { { lids = {}, shut = false, closed = 0 } }
	for _, spec in rig.Lids or {} do
		for head = #eyes + 1, (spec.clock or 0) + 1 do
			eyes[head] = { lids = {}, shut = false, closed = 0 }
		end
	end
	return { itemId = itemId, seed = seed, eyes = eyes, glow = nil, look = nil, power = 0, blink = 0, move = 0 }
end

-- Сустав века пришёл на клиент; true — это веко (в позу скелета его не кладём).
function CreatureLife.Adopt(life: Life, rig: any, motor: Motor6D): boolean
	local spec = rig.Lids and rig.Lids[motor.Name]
	local part = motor.Part1
	if motor.Name == L.EyeGlow[life.itemId] then
		life.glow = part
	end
	if not spec or not part then
		return spec ~= nil
	end
	-- slide — у лица этой особи (обычное или суровое): его пишет ItemFactory
	local lid = { motor = motor, part = part, slide = part:GetAttribute("Slide") or spec.slide }
	life.eyes[(spec.clock or 0) + 1].lids[motor.Name] = lid
	return true
end

-- Поставить веки головы head: closed 0 — открыты и не рисуются, 1 — закрыты; scale — масштаб модели.
local function setLids(life: Life, head: number, closed: number, scale: number)
	local eyes = life.eyes[head]
	local shut = closed > L.LidShown
	if not shut and not eyes.shut then
		return
	end
	eyes.shut = shut
	for _, lid in eyes.lids do
		lid.part.Transparency = if shut then 0 else 1
		lid.motor.Transform = CFrame.new(lid.slide * ((1 - closed) * scale))
	end
end

-- Огоньки глаз: closed 0 — светятся, как у вида, 1 — погасли. Карту берём заново на каждое моргание: у Легендарного
-- ItemFactory меняет её на золотую.
local function setGlow(life: Life, closed: number)
	local shut = closed > L.LidShown
	local look = life.look
	if shut and not look and life.glow then
		look = life.glow:FindFirstChildOfClass("SurfaceAppearance")
		if look then
			life.look, life.power = look, look.EmissiveStrength
		end
	end
	if look then
		look.EmissiveStrength = if shut then life.power * (1 - closed) else life.power
		if not shut then
			life.look = nil
		end
	end
end

-- Кадр живости: blink и moves — разрешены ли сейчас; out — поза клипа (к ней добавляется живинка), scale — масштаб модели.
function CreatureLife.Step(
	life: Life,
	t: number,
	dt: number,
	blink: boolean,
	moves: boolean,
	out: { [string]: CFrame },
	scale: number
)
	local k = dt / L.Fade
	life.blink = math.clamp(life.blink + (if blink then k else -k), 0, 1)
	life.move = math.clamp(life.move + (if moves then k else -k), 0, 1)
	local own, squint = life.blink, 0 -- сила моргания и прищур живинки
	if life.move > 0 then
		local move, u = CreatureLife.Move(life.itemId, life.seed, t)
		if move then
			if move.Eyes then
				-- живинка сама ведёт веки: моргание на это время гаснет, иначе глаз закрыт дольше, чем в ней задано
				own *= 1 - smooth(math.min(u, move.Time - u) / L.MoveBlinkFade) * smooth(life.move)
			end
			squint = CreatureLife.Pose(move, u, smooth(life.move), out)
		end
	end
	for head in life.eyes do
		local blinked = if own > 0 then CreatureLife.Blink(life.seed + (head - 1) * HEAD_SEED, t) * own else 0
		local closed = math.max(blinked, squint)
		if not blink then
			-- моргать нельзя (жест поимки): начатое догорает за Fade, а новое не начинается — глаз только открывается
			closed = math.min(closed, life.eyes[head].closed)
		end
		life.eyes[head].closed = closed
		setLids(life, head, closed, scale)
		if head == 1 then
			setGlow(life, closed)
		end
	end
end

-- Глаза открыть сразу (модель сейчас «запекут» или спрячут).
function CreatureLife.Open(life: Life)
	life.blink, life.move = 0, 0
	for head, eyes in life.eyes do
		eyes.closed = 0
		setLids(life, head, 0, 1)
	end
	setGlow(life, 0)
end

return CreatureLife
