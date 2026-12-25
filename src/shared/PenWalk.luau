--!strict
-- Прогулка монстра по загону (D123 п. 2): точка в поле, шаг к ней, остановка — чистая логика без сервисов. Место и
-- поворот — в осях центра загона (атрибут Walk). У каждого клиента свои точки, но середина монстра нигде не отходит от
-- центра дальше radius: идёт только по прямой между точками круга, поворачивается на месте.
--   New(seed, radius, pace, scale, length, rarity) — монстр в центре, лицом к табличке; pace — скорость клипа шага,
--                         стад/с, scale — масштаб модели, length — длина, rarity — редкость особи (скорость поворота);
--   Step(walk, dt, home, at) — кадр. home — идти в центр и стоять (подготовка, замок, первые секунды, обучение); at —
--                         свой игрок в тех же осях или nil (на другом этаже). true — сдвинулся или повернулся;
--   Home(walk)          — сразу в центр (начало Судной ночи);
--   Frame(walk, center) — CFrame корня; Fall(t) — высота над местом через t с после постановки, nil — уже стоит.
-- Зависит от Config/GameConfig (MonsterWalk). Зовёт Controllers/CreatureController, проверяет scripts/lune/check_pens.

local W = require(script.Parent.Config.GameConfig).MonsterWalk

local AIM, FACE = math.rad(W.Aim), math.rad(W.Face)
local TRIES = 8 -- попыток найти сторону, где до края круга не меньше Path[1]; не вышло — к центру

export type Walk = {
	x: number,
	z: number,
	yaw: number, -- поворот от центра; 0 — лицом к табличке
	radius: number,
	pace: number, -- скорость для походки (CreatureAnim.StepGait), в размере модели
	full: number, -- скорость по полу, стад/с
	near: number, -- игрок ближе — остановиться
	turn: number, -- поворот, рад/с
	speed: number, -- сейчас
	toX: number,
	toZ: number,
	going: boolean, -- идёт к точке
	want: number, -- куда повернуться
	turning: boolean,
	moving: boolean, -- переступает: идёт или поворачивается (клип шага)
	rest: number, -- с: сколько ещё стоять
	look: number, -- с до конца остановки, когда осмотреться; 0 — уже
	seed: number,
}

local PenWalk = {}

-- Случайное число 0…1: у монстра своя последовательность.
local function roll(walk: Walk): number
	walk.seed = walk.seed * 16807 % 2147483647
	return walk.seed / 2147483647
end

local function between(walk: Walk, range: { number }): number
	return range[1] + (range[2] - range[1]) * roll(walk)
end

-- Поворот, при котором монстр (лицо — −z) смотрит в сторону (x, z).
local function heading(x: number, z: number): number
	return math.atan2(-x, -z)
end

local function stand(walk: Walk, seconds: number)
	walk.going, walk.speed, walk.rest = false, 0, seconds
	walk.look = seconds / 2
end

function PenWalk.New(seed: number, radius: number, pace: number, scale: number, length: number, rarity: string?): Walk
	local walk: Walk = {
		x = 0,
		z = 0,
		yaw = 0,
		radius = radius,
		pace = pace * W.Pace,
		full = pace * W.Pace * scale,
		near = length / 2 + W.Meet,
		turn = math.rad(W.Turn[rarity or ""] or W.Turn.Common),
		speed = 0,
		toX = 0,
		toZ = 0,
		going = false,
		want = 0,
		turning = false,
		moving = false,
		rest = 0,
		look = 0,
		seed = seed % 2147483646 + 1,
	}
	stand(walk, between(walk, W.Rest) * roll(walk)) -- соседи трогаются с места не вместе
	return walk
end

function PenWalk.Home(walk: Walk)
	walk.x, walk.z, walk.yaw, walk.want = 0, 0, 0, 0
	walk.moving, walk.turning = false, false
	stand(walk, between(walk, W.Rest))
end

local function go(walk: Walk, x: number, z: number)
	walk.toX, walk.toZ, walk.going = x, z, true
end

-- Новая точка: случайная сторона и расстояние Path, но не дальше края круга.
local function choose(walk: Walk)
	local x, z, shortest = walk.x, walk.z, W.Path[1]
	for _ = 1, TRIES do
		local angle = roll(walk) * 2 * math.pi
		local dx, dz = math.cos(angle), math.sin(angle)
		local along = x * dx + z * dz
		local edge = math.sqrt(math.max(0, along * along + walk.radius * walk.radius - x * x - z * z)) - along
		if edge >= shortest then
			local path = shortest + (math.min(W.Path[2], edge) - shortest) * roll(walk)
			go(walk, x + dx * path, z + dz * path)
			return
		end
	end
	local r = math.max(math.sqrt(x * x + z * z), 1e-3)
	go(walk, x - x / r * shortest, z - z / r * shortest)
end

function PenWalk.Step(walk: Walk, dt: number, home: boolean, at: Vector3?): boolean
	local wasX, wasZ, wasYaw = walk.x, walk.z, walk.yaw
	local dx, dz = 0, 0
	if at then
		dx, dz = at.X - walk.x, at.Z - walk.z
	end
	if home then
		if walk.x ~= 0 or walk.z ~= 0 then
			go(walk, 0, 0)
		else
			walk.want = 0
			if walk.going then
				stand(walk, between(walk, W.Rest))
			end
		end
	elseif at and dx * dx + dz * dz < walk.near * walk.near then
		stand(walk, W.Leave)
		walk.look = 0
		walk.want = heading(dx, dz)
	elseif not walk.going then
		walk.rest -= dt
		if walk.rest <= 0 then
			choose(walk)
		elseif walk.look > 0 and walk.rest <= walk.look then
			walk.look = 0
			walk.want = walk.yaw + math.rad(between(walk, W.Look)) * (if roll(walk) < 0.5 then -1 else 1)
		end
	end
	local left = 0
	if walk.going then
		local x, z = walk.toX - walk.x, walk.toZ - walk.z
		left = math.sqrt(x * x + z * z)
		if left > 1e-3 then
			walk.want = heading(x, z)
		end
	end
	local off = (walk.want - walk.yaw + math.pi) % (2 * math.pi) - math.pi
	walk.turning = math.abs(off) > (if walk.going or walk.turning or home then 1e-3 else FACE)
	if walk.turning then
		walk.yaw += math.clamp(off, -walk.turn * dt, walk.turn * dt)
	end
	if walk.going then
		if math.abs(off) <= AIM then
			local change = walk.full / W.Blend
			local brake = math.sqrt(2 * change * left) + change * dt / 2
			walk.speed = math.min(walk.full, walk.speed + change * dt, brake)
		else
			walk.speed = 0
		end
		local path = walk.speed * dt
		if path >= left then
			walk.x, walk.z = walk.toX, walk.toZ
			stand(walk, between(walk, W.Rest))
		else
			walk.x += (walk.toX - walk.x) / left * path
			walk.z += (walk.toZ - walk.z) / left * path
		end
	end
	walk.moving = walk.going or walk.turning
	return walk.x ~= wasX or walk.z ~= wasZ or walk.yaw ~= wasYaw
end

function PenWalk.Frame(walk: Walk, center: CFrame): CFrame
	return center * CFrame.new(walk.x, 0, walk.z) * CFrame.Angles(0, walk.yaw, 0)
end

local DROP = W.Drop

function PenWalk.Fall(t: number): number?
	local k = t / DROP.Seconds
	if k >= 1 then
		return nil
	elseif k < DROP.Land then
		return DROP.Height * (1 - (k / DROP.Land) ^ 2)
	end
	local bounce = (k - DROP.Land) / (1 - DROP.Land)
	return DROP.Height * DROP.Bounce * 4 * bounce * (1 - bounce)
end

return PenWalk
