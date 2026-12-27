--!strict
-- Конец боя с Junkyard Dog (D140, docs/BOSS_STORM_PLAN.md): всё после комикса, с 35,273 с, одним планом камеры без склеек.
-- Пёс упирается, луч отрывает его от земли, вихрь крутит и сжимает его до Ловибума; три рывка; «CAUGHT!»; камера уходит в
-- тучи и выходит из них над крышей своего музея. Позы — готовые куски клипа (герой держит луч, приземляется на колено,
-- держит и поднимает Ловибум; пёс упирается и висит в луче), здесь — порядок, переходы, путь пса и камеры.
-- At(t, place) — кадр в миг t: ничего не копится, любой миг можно остановить и снять. Эффекты — World/BossFightFinale.
-- Моменты стоят на ударах дорожки ShowBossDog (docs/AUDIO.md), сверяет их scripts/lune/check_boss_fight.luau.
-- У нового пса (D142) корпус, веки и повороты частей посчитаны заранее (Clip.Dog), размер — отсюда же; камера до первого рывка
-- своя (Config/BossFightBody.Arc): пёс крупнее и длиннее прежнего.
-- Зависит от Shared/BossFightClip, Config/BossFight, Config/BossFightBody, Config/BossFightFx, Config/Throw (Show.BossFight: Clouds, Roof, Length).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = Shared:WaitForChild("Config")
local Clip = require(Shared:WaitForChild("BossFightClip"))
local Body = require(Config:WaitForChild("BossFightBody"))
local Data = require(Config:WaitForChild("BossFight"))
local Fx = require(Config:WaitForChild("BossFightFx"))
local Throw = require(Config:WaitForChild("Throw"))

local BossFightEnd = {}

local SHOW = Throw.Show.BossFight
local hex = Color3.fromHex
local UP = Vector3.new(0, 1, 0)
local S = Data.DogScale

-- ── моменты (секунды боя) ───────────────────────────────────────────────────────────────────────────────────────────
local START = Clip.Marks.ink[5]
local LIFT, SPIN, SNAP, KNEEL = 36.277, 37.943, 39.610, 40.03
local JERKS = { { t = 41.277, k = 0.55 }, { t = 42.943, k = 0.95 }, { t = 44.610, k = 1.35 } }
local CAUGHT, RISE = 46.277, 48.360
local CLOUDS, ROOF, STOP = SHOW.Clouds, SHOW.Roof, SHOW.Length
BossFightEnd.Marks = {
	start = START,
	lift = LIFT,
	spin = SPIN,
	snap = SNAP,
	kneel = KNEEL,
	jerks = { JERKS[1].t, JERKS[2].t, JERKS[3].t },
	caught = CAUGHT,
	rise = RISE,
	clouds = CLOUDS,
	roof = ROOF,
	stop = STOP,
}
-- Молнии {T, сила}: BIG и сильнее — вспышка на весь кадр, слабее — свет в тучах.
local BIG = 0.8
local FLASHES = {
	{ LIFT, 0.4 },
	{ SNAP, 0.8 },
	{ JERKS[1].t, 0.5 },
	{ JERKS[2].t, 0.6 },
	{ JERKS[3].t, 0.7 },
	{ CAUGHT, 0.9 },
	{ ROOF, 1 },
}
local WHOLE = {} -- только сильные: их считает бюджет вспышек экрана
for _, own in FLASHES do
	if own[2] >= BIG then
		table.insert(WHOLE, own)
	end
end
BossFightEnd.Flashes = WHOLE
local FLASH_FALL = 5.5 -- насколько быстро гаснет, 1/с
-- Толчки камеры {T, стадов}.
local SHAKES = {
	{ LIFT, 0.22 },
	{ SPIN, 0.22 },
	{ SNAP, 0.4 },
	{ JERKS[1].t, 0.1 },
	{ JERKS[2].t, 0.17 },
	{ JERKS[3].t, 0.26 },
	{ CAUGHT, 0.22 },
	{ ROOF, 0.9 },
}
BossFightEnd.Jerks = JERKS
local COVER = { 49.5, 49.95, 50.36, 50.95 } -- тучи во весь кадр: проявились, закрыли целиком, редеют, ушли

BossFightEnd.Cover = COVER

-- ── откуда позы (секунды клипа) ─────────────────────────────────────────────────────────────────────────────────────
-- Первый луч боя (герой держит, пёс упирается) развёрнут лицом к лицу финала: герой — там, где в клипе встаёт на колено.
local TURN = CFrame.new(-2.2, 0, 39.8) * CFrame.Angles(0, math.pi, 0)
local HOLD, HOLD_PULL = 12.95, 0.33 -- поза луча и насколько рывок двигает её вперёд по клипу
local AIR = { 35.4, 36.1 } -- пёс в воздухе, пастью к Ловибуму
-- Герой после захлопывания {T, секунда клипа}: колено, встал, три рывка в руках (что с ним при этом — TUGS), поднял.
local HERO = {
	{ SNAP, 37.70 },
	{ KNEEL + 0.42, 37.86 },
	{ JERKS[1].t - 0.12, 38.30 },
	{ JERKS[1].t, 38.337 },
	{ JERKS[1].t + 0.29, 38.625 },
	{ JERKS[2].t, 38.641 },
	{ JERKS[2].t + 0.29, 38.930 },
	{ JERKS[3].t, 38.946 },
	{ JERKS[3].t + 0.29, 39.215 },
	{ CAUGHT - 0.24, 39.249 },
	{ CAUGHT, 39.49 },
	{ CAUGHT + 0.53, 40.02 }, -- подпрыгнул и встал, Ловибум над головой
}
-- Рывки: Ловибум тянет героя за собой. side — куда (−1 — влево на экране), lean — крен корпуса, °, twist — плечи за
-- Ловибумом, °, reach — на сколько Ловибум уходит от груди, hip и sink — таз вбок и вниз, drag — протащило по земле, стадов;
-- hold — сколько тянет, back — к какой секунде рывка герой вернулся.
local TUGS = {
	{ side = -1, lean = 9, twist = 9, reach = Vector3.new(0.5, 0.14, 0.1), hip = 0.16, sink = 0.05, drag = 0 },
	{ side = 1, lean = 16.5, twist = 15, reach = Vector3.new(0.8, 0.3, 0.12), hip = 0.28, sink = 0.1, drag = 0 },
	{ side = -1, lean = 26, twist = 22, reach = Vector3.new(1.15, 0.24, 0.25), hip = 0.42, sink = 0.2, drag = 1.25 },
}
local TUG = { rise = 0.1, hold = { 0.14, 0.15, 0.2 }, back = { 0.44, 0.46, 0.5 }, brace = 0.16, drag = 0.34 }
local BRACE = { from = 40.5, to = 41.1, sink = 0.3 } -- встал на обе ноги, колени согнуты: упирается
-- Подошвы, пока упирается (по сторонам героя): стопы на полу, носки врозь.
local SOLES = {
	R = CFrame.lookAt(Vector3.new(-1.05, 0, 22.9), Vector3.new(-1.35, 0, 23.9)),
	L = CFrame.lookAt(Vector3.new(1.12, 0, 23.95), Vector3.new(1.42, 0, 24.95)),
}
local GRIP = 38.30 -- секунда клипа: ладони лежат на Ловибуме
-- Где пёс висит и вихрь, что его крутит.
local HANG = Vector3.new(0.4, 9.4, 38.2)
local SPIRAL = { radius = 3.4, turns = 2.25, roll = 3 }
local MUZZLE = Vector3.new(0, 1.5, 0) -- кристалл Ловибума от его низа
BossFightEnd.Muzzle, BossFightEnd.Jaw = MUZZLE, Body.Aim.Jaw.at * S

-- ── камера ──────────────────────────────────────────────────────────────────────────────────────────────────────────
type Key = { t: number, eye: Vector3, look: Vector3, fov: number }
local function key(t: number, eye: Vector3, look: Vector3, fov: number): Key
	return { t = t, eye = eye, look = look, fov = fov }
end
-- Оси сцены: дуга от плеча героя к его лицу, потом вверх, в тучи.
local ARC: { Key } = {
	key(START, Vector3.new(19.5, 6.6, 13.5), Vector3.new(0.6, 9.4, 33), 63),
	key(LIFT, Vector3.new(25.5, 6.4, 22.5), Vector3.new(0.4, 10.2, 33), 65),
	key(SPIN, Vector3.new(26, 6.2, 33.5), Vector3.new(0.2, 9.4, 31), 63),
	key(SNAP, Vector3.new(14.5, 4.4, 39.5), Vector3.new(0.2, 4, 26), 54),
	key(JERKS[1].t, Vector3.new(9, 3.2, 39), Vector3.new(0.1, 2.9, 24.4), 48),
	key(JERKS[3].t, Vector3.new(3.4, 2.9, 38), Vector3.new(0, 3.2, 23.9), 46),
	key(CAUGHT, Vector3.new(1.4, 2.7, 39.6), Vector3.new(-0.7, 4.3, 23.7), 54),
	key(RISE, Vector3.new(-0.8, 3.6, 40.8), Vector3.new(-1, 5, 23.4), 54),
	key(49.0, Vector3.new(-0.8, 19, 38), Vector3.new(-0.4, 40, 10), 58),
	key(49.6, Vector3.new(-0.5, 78, 20), Vector3.new(0, 135, -40), 62),
	key(CLOUDS, Vector3.new(0, 190, -20), Vector3.new(0, 330, -130), 64),
}
if Body.Arc then -- у нового пса — свои первые ключи, дальше путь общий
	local own: { Key } = {}
	for _, one in Body.Arc do
		table.insert(own, key(one[1], one[2], one[3], one[4]))
	end
	for _, one in ARC do
		if one.t >= JERKS[1].t then
			table.insert(own, one)
		end
	end
	ARC = own
end
-- Оси музея (начало — середина фасада на земле, x поперёк, вход в −z). Последний ключ — камера за спиной игрока.
local ROOFTOP: { Key } = {
	key(CLOUDS, Vector3.new(-76, 300, -96), Vector3.new(-10, 190, 90), 64),
	key(50.62, Vector3.new(-62, 214, -28), Vector3.new(0, 152, 126), 60),
	key(ROOF, Vector3.new(-46, 168, 16), Vector3.new(0, 146, 142), 56),
	key(52.2, Vector3.new(-34, 153, 18), Vector3.new(0, 143, 142), 55),
	key(52.85, Vector3.new(-20, 120, -52), Vector3.new(0, 92, 60), 62),
	key(STOP, Vector3.new(0, 12, -49), Vector3.new(0, 10, -17), 70),
}
BossFightEnd.Arc, BossFightEnd.Rooftop = ARC, ROOFTOP
-- Воронка за музеем (оси музея): наклонена раструбом к камере — плоская видна ребром. Перед концом гаснет: дальше небо
-- ведёт гроза сервера (World/ServerStorm).
local SKY = CFrame.new(25, 300, 470) * CFrame.Angles(math.rad(28), 0, 0) -- дальше ~700 стадов её не видно
local SKY_SCALE = 0.55
local SKY_FADE = { 52.6, 53.5 }

local function clamp(x: number): number
	return math.clamp(x, 0, 1)
end
local function sm(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end
local function ramp(t: number, a: number, b: number): number
	return sm((t - a) / (b - a))
end
local function lerp(a: number, b: number, k: number): number
	return a + (b - a) * k
end

-- Плавный путь через ключи: в ключе скорость общая для соседних отрезков (среднее гармоническое их скоростей), поэтому нет ни
-- рывков, ни заносов за ключ. ends — в последнем ключе камера останавливается.
local function slope(before: number, after: number, from: number, to: number): number
	if before * after <= 0 then
		return 0
	end
	local a, b = 2 * to + from, to + 2 * from
	return (a + b) / (a / before + b / after)
end

local function along(keys: { Key }, t: number, ends: Key?): (Vector3, Vector3, number)
	local n = #keys
	local i = 1
	while i < n - 1 and t >= keys[i + 1].t do
		i += 1
	end
	local function at(j: number): Key
		return if j == n and ends then ends else keys[j]
	end
	local a, b = at(i), at(i + 1)
	local before: Key?, after: Key? = if i > 1 then at(i - 1) else nil, if i + 2 <= n then at(i + 2) else nil
	local h = b.t - a.t
	local u = math.clamp((t - a.t) / h, 0, 1)
	local u2, u3 = u * u, u * u * u
	local function curve(read: (Key) -> number): number
		local pa, pb = read(a), read(b)
		local d = (pb - pa) / h
		local into = if before then slope((pa - read(before)) / (a.t - before.t), d, a.t - before.t, h) else d
		local out = if after
			then slope(d, (read(after) - pb) / (after.t - b.t), h, after.t - b.t)
			elseif ends then 0
			else d
		return pa * (2 * u3 - 3 * u2 + 1) + into * h * (u3 - 2 * u2 + u) + pb * (3 * u2 - 2 * u3) + out * h * (u3 - u2)
	end
	local function point(name: string): Vector3
		return Vector3.new(
			curve(function(k: any)
				return k[name].X
			end),
			curve(function(k: any)
				return k[name].Y
			end),
			curve(function(k: any)
				return k[name].Z
			end)
		)
	end
	return point("eye"), point("look"), curve(function(k)
		return k.fov
	end)
end

local function shake(t: number): Vector3
	local out = Vector3.zero
	for _, hit in SHAKES do
		local d = t - hit[1]
		if d >= 0 and d < 0.9 then
			local k = hit[2] * math.exp(-d * 6) * math.min(1, d / 0.03)
			out += Vector3.new(math.sin(d * 71 + hit[1]), math.sin(d * 83 + hit[1] * 2), math.sin(d * 63 + hit[1] * 3)) * k
		end
	end
	return out
end

-- ── позы ────────────────────────────────────────────────────────────────────────────────────────────────────────────
local function turns(a: { [string]: CFrame }, b: { [string]: CFrame }, k: number): { [string]: CFrame }
	local out = {}
	for name, cf in a do
		out[name] = cf:Lerp(b[name] or cf, k)
	end
	return out
end

-- Рывок луча в миг at: резко на себя, потом отпускает.
local function yank(t: number, at: number): number
	local d = t - at
	return if d < 0 then 0 elseif d < 0.1 then sm(d / 0.1) else 1 - sm((d - 0.1) / 0.5)
end
BossFightEnd.Yank = yank

-- Секунда клипа для героя после захлопывания.
local function heroAt(t: number): number
	for i = 2, #HERO do
		if t < HERO[i][1] then
			local a, b = HERO[i - 1], HERO[i]
			return lerp(a[2], b[2], clamp((t - a[1]) / (b[1] - a[1])))
		end
	end
	local last = HERO[#HERO]
	return last[2] + 0.06 * (1 - math.cos((t - last[1]) * 2.2)) -- стоит и дышит
end

-- Герой держит луч: поза клипа, развёрнутая к псу; дрожь и рывки двигают её по клипу.
local function holding(t: number): any
	local pull = math.max(yank(t, LIFT), yank(t, SPIN), 0.55 * ramp(t, SPIN, SNAP))
	local pose: any = Clip.Pose(HOLD + HOLD_PULL * pull + 0.03 * math.sin(t * 9))
	pose.hips, pose.ball, pose.torso = TURN * pose.hips, TURN * pose.ball, TURN * pose.torso
	return pose
end

-- Насколько рывок i тянет через d секунд: рванул, держит, отпускает; brace — перед концом чуть перетянул обратно.
local function tugAt(i: number, d: number): number
	local hold, back = TUG.hold[i], TUG.back[i]
	if d <= 0 then
		return 0
	elseif d < TUG.rise then
		return sm(d / TUG.rise)
	elseif d < hold then
		return 1
	elseif d < back then
		return 1 - sm((d - hold) / (back - hold))
	end
	return if d < back + 0.4 then -TUG.brace * math.sin(math.pi * (d - back) / 0.4) ^ 2 else 0
end

local gripPose: any = nil
-- Герой упирается, Ловибум рвётся из рук: таз, корпус и голова идут за ним. Руки и ноги дотягивает
-- World/BossFightHero по настоящей фигуре: hold — ладони на Ловибуме, plant — подошвы на полу (k — насколько).
local function wrestle(own: any, t: number)
	local leave = 1 - ramp(t, CAUGHT - 0.24, CAUGHT - 0.04)
	local stand = ramp(t, BRACE.from, BRACE.to)
	local slide = Vector3.zero -- протащило; назад — прыжком на «CAUGHT!»
	local lean, twist, hipLean, hipTwist, look = 0, 0, 0, 0, 0
	local move, pull = Vector3.new(0, -BRACE.sink * stand * leave, 0), Vector3.zero
	for i, tug in TUGS do
		local d = t - JERKS[i].t
		-- Ловибум первым, за ним корпус, таз и голова
		local hands, chest, hips, head = tugAt(i, d), tugAt(i, d - 0.02), tugAt(i, d - 0.04), tugAt(i, d - 0.05)
		local side = tug.side
		pull += Vector3.new(tug.reach.X * side, tug.reach.Y, tug.reach.Z) * hands
		lean += side * tug.lean * chest
		twist += side * tug.twist * chest
		hipLean += side * tug.lean * 0.5 * hips
		hipTwist += side * tug.twist * 0.3 * hips
		look += side * tug.twist * 0.7 * head
		move += Vector3.new(side * tug.hip * hips, -tug.sink * math.max(0, hips), 0)
		if tug.drag > 0 and d > 0 then
			local u = clamp(d / TUG.drag)
			slide += Vector3.new(side, 0, 0.2).Unit * tug.drag * (1 - (1 - u) ^ 2.2)
		end
	end
	slide *= 1 - ramp(t, CAUGHT + 0.05, CAUGHT + 0.5)
	-- после третьего рывка прижал к себе
	local last = JERKS[#JERKS].t
	local hug = ramp(t, last + 0.36, last + 0.75) * leave
	pull += Vector3.new(0, 0.75, -0.15) * hug
	-- дрожит всегда, к рывку сильнее, под конец пёс затихает
	local shiver = 0.35 * (1 - ramp(t, last + 0.6, CAUGHT - 0.4))
	for i, jerk in JERKS do
		local from = if i == 1 then BRACE.from else JERKS[i - 1].t + 0.45
		if t >= from and t < jerk.t then
			shiver += jerk.k * ((t - from) / (jerk.t - from)) ^ 2
		elseif t >= jerk.t then
			shiver += 0.5 * jerk.k * math.exp(-(t - jerk.t) * 6)
		end
	end
	shiver *= ramp(t, BRACE.to - 0.2, BRACE.to) * leave
	pull += Vector3.new(math.sin(t * 47), 0.7 * math.sin(t * 53 + 1), 0.4 * math.sin(t * 41 + 2)) * 0.07 * shiver
	local shake =
		CFrame.Angles(math.rad(1.2) * shiver * math.sin(t * 51 + 2), 0, math.rad(1.6) * shiver * math.sin(t * 43))
	local function bend(roll: number, yaw: number, pitch: number): CFrame
		return CFrame.Angles(0, 0, -math.rad(roll)) * CFrame.Angles(math.rad(pitch), math.rad(yaw), 0)
	end
	local hips0 = own.hips
	local chest0 = hips0 * own.hero.Torso
	local head0 = chest0.Rotation * own.hero.Head
	local hips1 = CFrame.new(hips0.Position + move + slide) * bend(hipLean, hipTwist, 0) * hips0.Rotation
	local chest1 = CFrame.new(hips1.Position) * bend(lean, twist, 11 * hug) * shake * chest0.Rotation
	-- голова кренится вдвое меньше корпуса и смотрит за Ловибумом
	local head1 = bend(lean * 0.5, twist * 0.5 + look, 11 * hug) * shake * head0
	own.hips = hips1
	own.hero.Torso = hips1.Rotation:Inverse() * chest1.Rotation
	own.hero.Head = chest1.Rotation:Inverse() * head1
	own.ball = CFrame.new(pull) * chest1 * chest0:ToObjectSpace(own.ball)
	if not gripPose then
		gripPose = Clip.Pose(GRIP)
	end
	own.hold = { k = ramp(t, BRACE.to - 0.18, BRACE.to + 0.12) * leave, rest = gripPose, src = GRIP }
	own.plant = {
		k = stand * (1 - ramp(t, CAUGHT + 0.02, CAUGHT + 0.14)),
		R = SOLES.R + slide,
		L = SOLES.L + slide,
	}
end

-- Кадр героя и Ловибума; второе — секунда клипа (по ней — сколько рук на Ловибуме).
local function heroPose(t: number): (any, number)
	if t < SNAP then
		return holding(t), HOLD
	end
	local src = heroAt(t)
	local own: any = Clip.Pose(src)
	local k = ramp(t, SNAP, KNEEL)
	if k < 1 then
		-- Ловибум едет в ладони: место считается от неё, а не от двух дальних точек
		local from = holding(SNAP)
		local a, b = Clip.Palm(from, "R"):ToObjectSpace(from.ball), Clip.Palm(own, "R"):ToObjectSpace(own.ball)
		own.hips = from.hips:Lerp(own.hips, k)
		own.hero = turns(from.hero, own.hero, k)
		own.ball = Clip.Palm(own, "R") * a:Lerp(b, k)
	end
	-- пойманный пёс бьётся внутри: перед каждым рывком дрожь растёт
	local rattle = 0
	for i, jerk in JERKS do
		local from = if i == 1 then KNEEL + 0.3 else JERKS[i - 1].t + 0.45
		if t >= from and t < jerk.t then
			rattle = jerk.k * ((t - from) / (jerk.t - from)) ^ 2
		elseif t >= jerk.t then
			rattle = math.max(rattle, 2.2 * jerk.k * math.exp(-(t - jerk.t) * 6))
		end
	end
	if t < CAUGHT and rattle > 0 then
		local a = math.rad(5) * rattle
		own.ball *= CFrame.Angles(a * math.sin(t * 47), 0, a * math.sin(t * 39 + 1))
	end
	if t > BRACE.from and t < CAUGHT + 0.5 then
		wrestle(own, t)
	end
	return own, src
end

-- Пёс: корпус, размер, суставы. muzzle — кристалл Ловибума.
local function dogPose(t: number, muzzle: Vector3): (CFrame, number, any)
	local ground: any = holding(t)
	local half = (AIR[2] - AIR[1]) / 2
	local rate = if t < SPIN then 5.2 else 8
	local air: any = Clip.Pose(AIR[1] + half + half * math.sin((t - LIFT) * rate)) -- бьётся в воздухе туда-обратно
	local k = clamp((t - LIFT) / 0.5)
	k = 1 - (1 - k) ^ 3
	local sway = t - LIFT
	local hang = CFrame.new(
		HANG + Vector3.new(0.6 * math.sin(sway * 3.1), 0.5 * math.sin(sway * 4.3), -1.1 * yank(t, LIFT))
	) * air.torso.Rotation * CFrame.Angles(0, 0, 0.12 * math.sin(sway * 5))
	local body, size = ground.torso:Lerp(hang, k), 1
	if t >= SPIN then
		local u = clamp((t - SPIN) / (SNAP - SPIN))
		local out = hang.Position - muzzle
		local axis = out.Unit
		local x = UP:Cross(axis).Unit
		local y = axis:Cross(x)
		local far = out.Magnitude * (1 - u ^ 1.7)
		local r = SPIRAL.radius * math.sin(math.pi * u) * (1 - u) ^ 0.4
		local a = 2 * math.pi * SPIRAL.turns * u ^ 1.4
		local p = muzzle + axis * far + (x * math.cos(a) + y * math.sin(a)) * r
		-- пастью к Ловибуму и кругом вокруг луча
		local to = CFrame.lookAt(Vector3.zero, axis) * CFrame.Angles(0, 0, 2 * math.pi * SPIRAL.roll * u ^ 1.5)
		body = CFrame.new(p) * hang.Rotation:Lerp(to, sm(u / 0.25))
		size = 1 - 0.95 * sm(u) ^ 1.1
	end
	return body, size, { dog = turns(ground.dog, air.dog, k), lid = lerp(ground.lid, air.lid, k) }
end

-- ── кадр ────────────────────────────────────────────────────────────────────────────────────────────────────────────
export type Place = {
	origin: CFrame?, -- музей в осях сцены; nil — участка нет, камера остаётся в тучах
	home: CFrame?, -- камера за спиной игрока у музея, в осях сцены (nil — ещё не перенесён)
	roof: Vector3?, -- макушка того, кто на крыше, в осях сцены
	shake: number, -- доля тряски («меньше тряски»)
}

local spin: { [string]: number }? = nil -- воронка: вид и скорость слоёв — из клипа
local function vortexLook(): { [string]: number }
	local ready = spin
	if ready then
		return ready
	end
	local a, b = Clip.Fx("Vortex", START + 0.1) :: any, Clip.Fx("Vortex", START + 0.9) :: any
	local made = table.clone(b)
	for i = 1, 3 do
		made["rate" .. i] = (b["turn" .. i] - a["turn" .. i]) / Clip.Since(START + 0.9, START + 0.1)
	end
	spin = made
	return made
end

local function flashAt(t: number): (number, number)
	local whole, clouds = 0, 0
	for _, own in FLASHES do
		local d = t - own[1]
		if d >= 0 and d < 1.2 then
			-- молния мигает дважды: удар и слабый повтор
			local k = own[2]
				* math.max(math.exp(-d * FLASH_FALL), if d > 0.16 then 0.55 * math.exp(-(d - 0.16) * 7) else 0)
			if own[2] >= BIG then
				whole = math.max(whole, k)
			end
			clouds = math.max(clouds, k)
		end
	end
	return whole, clouds
end

local function spotLight(power: number, at: Vector3, to: Vector3?, color: Color3?): any
	local light: any = { power = power, x = at.X, y = at.Y, z = at.Z }
	if to then
		light.toX, light.toY, light.toZ = to.X, to.Y, to.Z
	end
	if color then
		light.r, light.g, light.b = color.R, color.G, color.B
	end
	return light
end

-- Всё о миге t ≥ START: поза, свет, небо, камера. Точки — в осях сцены.
function BossFightEnd.At(t: number, place: Place): any
	local away = t >= CLOUDS and place.origin ~= nil
	local pose, src = heroPose(math.min(t, CLOUDS))
	local muzzle = (pose.ball * CFrame.new(MUZZLE * pose.ballScale)).Position
	local body, size, own = dogPose(math.min(t, SNAP), muzzle)
	local track = Clip.Dog
	if track then
		body, own.dog, own.lid = track(math.min(t, SNAP))
	end
	pose.torso, pose.size, pose.dog, pose.lid = body, size, own.dog, own.lid
	pose.open = 1 - ramp(t, SNAP - 0.05, SNAP + 0.05)
	pose.roll = 0
	local pop = t - SNAP
	if pop >= 0 and pop < 0.5 then
		pose.ballScale *= 1 + 0.16 * math.exp(-pop * 7) * math.cos(pop * 20)
	end
	-- камера
	if away then
		local o = place.origin :: CFrame
		local last = ROOFTOP[#ROOFTOP]
		if place.home then
			local cam = o:ToObjectSpace(place.home)
			last = key(STOP, cam.Position, cam.Position + cam.LookVector * 32, 70)
		end
		local eye, look, fov = along(ROOFTOP, t, last)
		pose.eye, pose.look, pose.fov = o * eye, o * look, fov
	else
		pose.eye, pose.look, pose.fov = along(ARC, t)
	end
	local jolt = shake(t) * place.shake
	pose.eye += jolt
	pose.look += jolt * 0.6
	-- мир: ночь боя; вспышки — только у сильных молний
	local flash, clouds = flashAt(t)
	local world = {
		storm = 1,
		sun = Fx.Sun.Night * (1 + 1.39 * flash),
		hemi = Fx.Hemi.Night * (1 + 1.2 * flash),
		flash = flash,
		bloom = 1,
		speed = 1,
		clock = Clip.Clock(t),
	}
	-- воронка: над каньоном за спиной героя, после туч — за музеем
	local base = vortexLook()
	local mouth = if away then (place.origin :: CFrame) * SKY else CFrame.new(0, 150, -210)
	local since = Clip.Since(t, START + 0.9)
	local vortex: any = table.clone(base)
	vortex.x, vortex.y, vortex.z = mouth.X - pose.eye.X, mouth.Y - pose.eye.Y, mouth.Z - pose.eye.Z
	local axis, angle = mouth:ToAxisAngle()
	local bend = axis * math.sin(angle / 2)
	vortex.qx, vortex.qy, vortex.qz, vortex.qw = bend.X, bend.Y, bend.Z, math.cos(angle / 2)
	for i = 1, 3 do
		vortex["turn" .. i] = base["turn" .. i] + base["rate" .. i] * since
	end
	vortex.warm = if t > CAUGHT and not away then 1 - math.exp(-(t - CAUGHT) * 2.4) else 0
	vortex.coreShow = lerp(0.72, 1, vortex.warm)
	if away then
		local show = 1 - ramp(t, SKY_FADE[1], SKY_FADE[2])
		vortex.scale = SKY_SCALE
		vortex.coreShow *= show
		for i = 1, 3 do
			vortex["show" .. i] *= show
		end
	end
	vortex.windowShow, vortex.ringShow = 0, 0
	-- сила: у пса гаснет, пока его тянет, у героя — когда Ловибум захлопнулся
	local fade = 1 - ramp(t, SNAP, SNAP + 0.5)
	local head = body * (Body.Chest * S * size)
	local power = nil
	if t < SNAP + 0.5 then
		local mid = head:Lerp(muzzle, 0.5)
		power = {
			dog = 0.5 * (1 - ramp(t, LIFT, SPIN)),
			player = 0.5 * fade,
			eyes = 0,
			near = 1,
			cx = mid.X,
			cy = mid.Y,
			cz = mid.Z,
			mx = head.X,
			my = head.Y,
			mz = head.Z,
		}
	end
	-- огни
	local lights: any = {}
	local swing = 0
	if away then
		local top = place.roof
		if top then
			lights.Hit = spotLight(250 * clouds, top + Vector3.new(0, 6, -20), nil, hex("BFE4FF"))
		end
	else
		local hips = pose.hips.Position
		local beam = 1 - ramp(t, SNAP, SNAP + 0.3)
		for _, jerk in JERKS do
			if t >= jerk.t then
				swing = math.max(swing, jerk.k * (1 - ramp(t, jerk.t, jerk.t + 0.45)))
			end
		end
		local won = ramp(t, CAUGHT - 0.05, CAUGHT + 0.2)
		local pulse = math.max(math.exp(-math.max(0, t - SNAP) * 4) * (if t >= SNAP then 1 else 0), swing / 1.35)
		lights.Lovibum = spotLight(lerp(24, 40, beam) + 26 * won, muzzle + Vector3.new(0, 0.6, 2.2))
		lights.Hit = spotLight(
			90 * pulse + 60 * won * math.exp(-math.max(0, t - CAUGHT) * 1.5) + 40 * beam,
			muzzle + Vector3.new(0.6, 1.2, 2.5),
			nil,
			if t < SNAP then hex("7FD0FF") else hex("FFC66A")
		)
		lights.Player = spotLight(40 * beam, hips + Vector3.new(2.6, 1.4, 5))
		lights.Dog = spotLight(26 * beam * math.max(size, 0.15), body.Position + Vector3.new(3.5, 5, 0))
		lights.Key = spotLight(lerp(1.6, 2.6, won), hips + Vector3.new(9, 8, 13), hips + Vector3.new(0, 1.4, 0.6))
		lights.RimPlayer = spotLight(3, hips + Vector3.new(-9, 15, -13), hips + UP, hex("8FE3FF"))
	end
	local cover = ramp(t, COVER[1], COVER[2]) * (1 - ramp(t, COVER[3], COVER[4]))
	if place.origin == nil then
		cover = ramp(t, COVER[1], COVER[2])
	end
	return {
		pose = pose,
		src = src, -- секунда клипа у героя: сколько рук на Ловибуме
		seen = t < SNAP,
		world = world,
		clouds = clouds, -- свет в тучах
		flashes = WHOLE,
		vortex = vortex,
		lights = lights,
		power = power,
		swing = swing,
		muzzle = muzzle,
		cover = cover,
		away = away, -- камера уже у музея
		roof = place.roof,
	}
end

return BossFightEnd
