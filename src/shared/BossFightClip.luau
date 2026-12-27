--!strict
-- Чтение боя с Junkyard Dog (D139): поза пса и игрока, Ловибум, камера и дорожки эффектов в любой миг показа.
-- Оси сцены: X — вправо, Y — вверх, −Z — вперёд по трассе; начало — ступни игрока при старте; единица — стад при росте 5.
-- Повороты суставов — от родителя, в покое единичные. Между ключами — ровный переход, через склейку — никогда.
-- У нового пса (D142, Config/BossFightBody.Tracks) корпус, веки и повороты частей — из своих дорожек: строка — кадр 1/60 с, от
-- появления пса до захлопывания Ловибума (Dog); всё остальное общее.
-- Зависит от Config/BossFight (делает scripts/boss_fight_to_luau.py), Config/BossFightBody.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local Data = require(Config:WaitForChild("BossFight"))
local Tracks = require(Config:WaitForChild("BossFightBody")).Tracks

local BossFightClip = {}

export type Pose = {
	torso: CFrame, -- корпус пса (точка Torso скелета)
	size: number, -- доля размера пса: 1, при влёте меньше
	lid: number, -- веко: 0 — открыто, 1 — закрыто
	dog: { [string]: CFrame },
	hips: CFrame, -- таз игрока
	hero: { [string]: CFrame },
	ball: CFrame, -- низ Ловибума
	ballScale: number,
	open: number, -- раскрытие 0…1
	eye: Vector3,
	look: Vector3,
	fov: number,
	roll: number, -- градусы
}

type Block = { At: number, Count: number, Width: number, Columns: { [string]: { number } }, Scale: { number } }

BossFightClip.Duration = Data.Duration
BossFightClip.Marks = Data.Marks
BossFightClip.Events = Data.Events

local function decode(parts: { string }, size: number): buffer
	local value = table.create(256, 0) :: { number }
	local letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
	for i = 1, #letters do
		value[string.byte(letters, i)] = i - 1
	end
	local out = buffer.create(size + 3) -- запас: последняя тройка может быть неполной
	local at = 0
	for _, text in parts do
		for i = 1, #text, 4 do
			local a, b, c, d = string.byte(text, i, i + 3)
			local n = value[a] * 262144 + value[b] * 4096 + (value[c] or 0) * 64 + (value[d] or 0)
			buffer.writeu8(out, at, n // 65536)
			buffer.writeu8(out, at + 1, n // 256 % 256)
			buffer.writeu8(out, at + 2, n % 256)
			at += 3
		end
	end
	return out
end

local bytes: buffer? = nil
local own: buffer? = nil -- дорожки нового пса

-- Разобрать данные один раз (это долго: полмиллиона знаков): звать заранее, вместе с загрузкой дорожек, а не в первый
-- кадр сцены.
function BossFightClip.Prepare(): buffer
	local ready = bytes
	if ready then
		return ready
	end
	local made = decode(Data.Parts :: { string }, Data.Bytes)
	bytes = made
	if Tracks then
		own = decode(Tracks.Parts, Tracks.Bytes)
	end
	return made
end

local cuts: { [number]: boolean } = {}
for _, list in { Data.Cuts, Data.Jumps } do
	for _, frame in list do
		cuts[frame] = true
	end
end

local function raw(block: Block, row: number, column: number): number
	return buffer.readi16(BossFightClip.Prepare(), block.At + ((row * block.Width) + column) * 2)
end

-- Строка блока и доля пути к следующей в миг t. На склейке доля 0: держится последний кадр старого плана.
local function find(block: Block, t: number): (number, number)
	local frame = t * Data.Fps + 1e-3 -- запас на округление: ключ в свой миг уже наступил
	local a, b = 0, block.Count - 1
	if frame <= raw(block, 0, 0) then
		return 0, 0
	elseif frame >= raw(block, b, 0) then
		return b, 0
	end
	while b - a > 1 do
		local m = (a + b) // 2
		if raw(block, m, 0) <= frame then
			a = m
		else
			b = m
		end
	end
	local from, to = raw(block, a, 0), raw(block, b, 0)
	return a, if cuts[to] then 0 else (frame - from) / (to - from)
end

local Move = Data.Blocks.Move :: Block
local C = Move.Columns

local function turnOf(row: number, at: number): (number, number, number, number)
	local x, y, z = raw(Move, row, at) / 32767, raw(Move, row, at + 1) / 32767, raw(Move, row, at + 2) / 32767
	return x, y, z, math.sqrt(math.max(0, 1 - x * x - y * y - z * z)) -- w ≥ 0: знак выровнен при выгрузке
end

local function placeOf(row: number, at: number): CFrame
	local s = Move.Scale[at + 1]
	return CFrame.new(
		raw(Move, row, at) * s,
		raw(Move, row, at + 1) * s,
		raw(Move, row, at + 2) * s,
		raw(Move, row, at + 3) / 32767,
		raw(Move, row, at + 4) / 32767,
		raw(Move, row, at + 5) / 32767,
		raw(Move, row, at + 6) / 32767
	)
end

local breaks: { [number]: boolean } = {} -- склейки дорожек нового пса
if Tracks then
	for _, frame in Tracks.Cuts :: { number } do
		breaks[frame] = true
	end
end

-- Новый пёс в секунду показа t: корпус, повороты частей и веко (0 — открыто, 1 — закрыто). nil — пёс прежний.
BossFightClip.Dog = if Tracks
	then function(t: number): (CFrame, { [string]: CFrame }, number)
		BossFightClip.Prepare()
		local from = own :: buffer
		local width, space = Tracks.Width, Tracks.Space
		-- комикс кончается между кадрами: до этого мига конец боя ещё не начался
		local last = if t < Data.Marks.ink[5] then Tracks.EndFrom - Tracks.From - 1 else Tracks.Count - 1
		local at = math.clamp(t * Data.Fps - Tracks.From + 1e-3, 0, last) -- запас на округление: кадр в свой миг уже наступил
		local row = math.min(math.floor(at), last)
		local k = if row == last or breaks[row + 1 + Tracks.From] then 0 else at - row
		local function read(line: number, column: number): number
			return buffer.readi16(from, (line * width + column) * 2)
		end
		local function torso(line: number): CFrame
			return CFrame.new(
				read(line, 0) * space,
				read(line, 1) * space,
				read(line, 2) * space,
				read(line, 3) / 32767,
				read(line, 4) / 32767,
				read(line, 5) / 32767,
				read(line, 6) / 32767
			)
		end
		local function turn(line: number, column: number): CFrame
			local x, y, z = read(line, column) / 32767, read(line, column + 1) / 32767, read(line, column + 2) / 32767
			return CFrame.new(0, 0, 0, x, y, z, math.sqrt(math.max(0, 1 - x * x - y * y - z * z)))
		end
		local mix = k > 0.01
		local body, dog, lid = torso(row), {}, read(row, 7) / 32767
		if mix then
			body = body:Lerp(torso(row + 1), k)
			lid += (read(row + 1, 7) / 32767 - lid) * k
		end
		for i, name in Tracks.Joints :: { string } do
			local column = 5 + i * 3
			local a = turn(row, column)
			dog[name] = if mix then a:Lerp(turn(row + 1, column), k) else a
		end
		return body, dog, lid
	end
	else nil

-- Поза в миг t (секунды показа).
function BossFightClip.Pose(t: number): Pose
	local row, k = find(Move, t)
	local function number(at: number): number
		local a = raw(Move, row, at)
		return (if k > 0 then a + (raw(Move, row + 1, at) - a) * k else a) * Move.Scale[at + 1]
	end
	local function place(at: number): CFrame
		local a = placeOf(row, at)
		return if k > 0 then a:Lerp(placeOf(row + 1, at), k) else a
	end
	local function turn(at: number): CFrame
		local a = CFrame.new(0, 0, 0, turnOf(row, at))
		return if k > 0 then a:Lerp(CFrame.new(0, 0, 0, turnOf(row + 1, at)), k) else a
	end
	local torso: CFrame, dog: { [string]: CFrame }, hero = CFrame.identity, {}, {}
	local lid = number(C.lid[1])
	local track = BossFightClip.Dog
	if track then
		torso, dog, lid = track(t)
	else
		torso = place(C.torso[1])
		for _, name in Data.Dog do
			dog[name] = turn(C["dog" .. name][1])
		end
	end
	for _, name in Data.Hero do
		hero[name] = turn(C["hero" .. name][1])
	end
	local ball, camera = C.ball[1], C.camera[1]
	return {
		torso = torso,
		size = number(C.size[1]),
		lid = lid,
		dog = dog,
		hips = place(C.hips[1]),
		hero = hero,
		ball = place(ball),
		ballScale = number(ball + 7),
		open = number(ball + 8),
		eye = Vector3.new(number(camera), number(camera + 1), number(camera + 2)),
		look = Vector3.new(number(camera + 3), number(camera + 4), number(camera + 5)),
		fov = number(camera + 6),
		roll = number(camera + 7),
	}
end

-- Дорожка эффекта name (World, Vortex, Power, Comic, Light…) в миг t: { столбец = число } или nil — ещё рано или уже всё.
-- Последний ключ World — на 20 мс раньше конца показа. Дорожка, дошедшая до него, держит последнее значение: nil у неё нет.
function BossFightClip.Fx(name: string, t: number): { [string]: number }?
	local block = (Data.Blocks :: any)[name] :: Block
	local world = Data.Blocks.World :: Block
	local frame = t * Data.Fps + 1e-3 -- запас на округление: ключ в свой миг уже наступил
	local last = raw(block, block.Count - 1, 0)
	if frame < raw(block, 0, 0) or (frame > last and last < raw(world, world.Count - 1, 0)) then
		return nil
	end
	local row, k = find(block, t)
	local out = {}
	for key, column in block.Columns do
		local at = column[1]
		local a = raw(block, row, at)
		out[key] = (if k > 0 then a + (raw(block, row + 1, at) - a) * k else a) * block.Scale[at + 1]
	end
	return out
end

-- Ладонь героя (L — "L" или "R"): по ней место Ловибума в руке.
function BossFightClip.Palm(pose: any, L: string): CFrame
	local side = if L == "R" then 1 else -1
	return pose.hips
		* pose.hero.Torso
		* CFrame.new(1.5 * side, 1.7, 0)
		* pose.hero["UArm" .. L]
		* CFrame.new(0, -0.95, 0)
		* pose.hero["FArm" .. L]
		* CFrame.new(0, -1.2, 0)
end

-- Часы мира: в комиксе идут в 4–9 раз медленнее показа. По ним живут дождь, языки силы, камешки, волны плит. После комикса
-- (D140) кадр ведёт Shared/BossFightEnd — часы идут вровень с показом.
local FREE = Data.Marks.ink[5]
function BossFightClip.Clock(t: number): number
	local world = BossFightClip.Fx("World", math.clamp(t, 0, FREE))
	return (if world then world.clock else t) + math.max(0, t - FREE)
end

-- Сколько прошло по часам мира с мига at (секунды показа) к мигу t.
function BossFightClip.Since(t: number, at: number): number
	return BossFightClip.Clock(t) - BossFightClip.Clock(at)
end

return BossFightClip
