--!strict
-- Движение новой сцены поимки босса «Гроза босса» (D138): по времени сцены t — где камера, где пёс, как повёрнут каждый его
-- сустав, сила грозы. Чистая функция времени: без часов, накопления по кадрам и Instance — любой миг можно остановить,
-- снять и проверить (scripts/lune/check_boss_scene). Числа — Config/BossScene, скелет — Config/Boss1DogRig, основа позы
-- (стойка, веки) — Shared/BossAnim.Pose.
-- Оси: X — вправо, Y — вверх, −Z — вперёд по трассе (как в мире), начало — ступни игрока; единица — стад при обычном
-- росте игрока (k = 1): большого аватара умножает вызывающий.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BossAnim = require(ReplicatedStorage.Shared.BossAnim)
local CaptureScene = require(ReplicatedStorage.Shared.CaptureScene)
local Config = require(ReplicatedStorage.Shared.Config.BossScene)
local Rig = require(ReplicatedStorage.Shared.Config.Boss1DogRig) :: any

local Motion = {}

export type Dog = {
	root: CFrame, -- корень: точка на земле (или над ней) между лапами, лицо — +Z
	size: number, -- множитель размера (рисованный удар и влёт), 1 — полный рост
	joints: { [string]: CFrame }, -- Transform суставов, сдвиги — в стадах скелета (умножить на масштаб модели)
	drawn: number?, -- рисованный удар: номер картинки 1…3
	fly: number?, -- влёт: 0…1
}

-- ── дорожки ────────────────────────────────────────────────────────────────────────────────────────────────────────
local EASE: { [string]: (number) -> number } = {
	lin = function(u)
		return u
	end,
	["in"] = function(u)
		return u * u
	end,
	in3 = function(u)
		return u * u * u
	end,
	out = function(u)
		return 1 - (1 - u) * (1 - u)
	end,
	out3 = function(u)
		return 1 - (1 - u) ^ 3
	end,
	io = function(u)
		return u * u * (3 - 2 * u)
	end,
	-- рывок с перелётом на 12 % (к 0.45 хода) и возврат
	back = function(u)
		if u < 0.45 then
			local v = u / 0.45
			return 1.12 * v * v * (3 - 2 * v)
		end
		local v = (u - 0.45) / 0.55
		return 1.12 - 0.12 * v * v * (3 - 2 * v)
	end,
	hold = function(u)
		return if u >= 1 then 1 else 0
	end,
}

-- Точка {вправо, вперёд, вверх} → вектор мира.
local function point(p: any): Vector3
	return Vector3.new(p[1], p[3] or 0, -p[2])
end

type Key = { t: number, v: any, e: string? }
type Track = { Key }

local function track(source: any, convert: ((any, number) -> any)?): Track
	local list: Track = {}
	for _, key in source do
		table.insert(list, { t = key[1], v = if convert then convert(key[2], key[1]) else key[2], e = key[3] })
	end
	return list
end

-- Скорость гладкой кривой в ключе i: через соседей, если они не за склейкой и не за своим ходом.
local function slope(list: Track, i: number): any
	local a, b, c = list[i - 1], list[i], list[i + 1]
	local before = a and b.e == nil
	local after = c and c.e == nil
	if before and after then
		return (c.v - a.v) / (c.t - a.t)
	elseif before then
		return (b.v - a.v) / (b.t - a.t)
	elseif after then
		return (c.v - b.v) / (c.t - b.t)
	end
	return b.v * 0
end

-- Значение дорожки в миг t; на склейке — уже новое.
local function at(list: Track, t: number): any
	local n = #list
	if t < list[1].t then
		return list[1].v
	end
	if t >= list[n].t then
		return list[n].v
	end
	local i = 1
	while i < n and list[i + 1].t <= t do
		i += 1
	end
	local a, b = list[i], list[i + 1]
	if b.e == "cut" then
		return a.v
	end
	local span = b.t - a.t
	local u = (t - a.t) / span
	if b.e then
		return a.v + (b.v - a.v) * EASE[b.e](u)
	end
	local u2, u3 = u * u, u * u * u
	return a.v * (2 * u3 - 3 * u2 + 1)
		+ slope(list, i) * ((u3 - 2 * u2 + u) * span)
		+ b.v * (3 * u2 - 2 * u3)
		+ slope(list, i + 1) * ((u3 - u2) * span)
end

local function smooth(x: number): number
	local u = math.clamp(x, 0, 1)
	return u * u * (3 - 2 * u)
end

-- ── время ──────────────────────────────────────────────────────────────────────────────────────────────────────────
local MARKS = CaptureScene.Timeline(CaptureScene.BossTier)
Motion.Marks = MARKS

-- Настоящее время мига t: часы сцены идут медленнее на Hold и стоят на щелчке (Config/Throw Show.Scene.Tiers.Boss).
function Motion.Real(t: number, slowScale: number, slowTime: number, stop: number): number
	local slow = slowScale * slowTime -- столько секунд сцены длится замедление
	local real = t + (1 / slowScale - 1) * math.clamp(t - MARKS.Hold, 0, slow)
	return if t > MARKS.Card then real + stop else real
end

-- Последняя склейка до t (0 — не было): за неё отставание головы и ушей не заглядывает.
local JUMPS = { 7.05, Config.Dog.Drawn.At }
local function since(t: number): number
	local last = 0
	for _, cut in JUMPS do
		if cut <= t then
			last = cut
		end
	end
	return last
end

function Motion.Shot(t: number): number
	local n = 1
	for _, cut in Config.Cuts do
		if t >= cut then
			n += 1
		end
	end
	return n
end

-- ── гроза ──────────────────────────────────────────────────────────────────────────────────────────────────────────
local STORM = track(Config.Storm)
function Motion.Storm(t: number): number
	return at(STORM, t)
end

-- ── пёс: место и корпус ────────────────────────────────────────────────────────────────────────────────────────────
local D = Config.Dog
local GROUND = track(D.Ground, function(p)
	return point({ p[1], p[2], 0 })
end)
local UP = track(D.Up)

-- Рост скелета от лап до макушки, стадов скелета.
local top = 0
for _, info in Rig.Parts do
	top = math.max(top, info.pivot.Y + info.center.Y + info.size.Y / 2)
end
Motion.RigHeight = top
Motion.Scale = D.Height / top -- масштаб модели при k = 1
local S = Motion.Scale

-- Большому аватару пёс тоже больше, а трасса прежняя: его путь прижимается к оси (Fit), чтобы не задеть кусты.
local narrow = 1
local PRESS = track(D.Press)
local function pressed(x: number, t: number): number
	return if narrow == 1 then x else x * (1 - (1 - narrow) * at(PRESS, t))
end
local function ground(t: number): Vector3
	local p = at(GROUND, t)
	return Vector3.new(pressed(p.X, t), 0, p.Z)
end

-- Точка {вправо, вперёд, вверх}, привязанная к псу в миг t: прижата к оси вместе с ним (эффекты — там же, где пёс).
function Motion.Spot(p: { number }, t: number): Vector3
	local v = point(p)
	return Vector3.new(pressed(v.X, t), v.Y, v.Z)
end

local function place(t: number): Vector3
	return ground(t) + Vector3.new(0, at(UP, t), 0)
end

-- Поворот на игрока из точки p, ° (0 — лицом к пушке, минус — влево от неё с камеры).
local function toPlayer(p: Vector3): number
	return math.deg(math.atan2(-p.X, -p.Z))
end

local YAW = track(D.Yaw, function(v, t)
	return if v == "me" then false else v
end)
for _, key in YAW do
	if key.v == false then
		-- ключ перед склейкой смотрит из места до неё
		key.v = toPlayer(ground(key.t))
	end
end
-- «На игрока» между двумя такими ключами — не среднее углов, а живой поворот из нынешнего места.
local function yawAt(t: number): number
	local source = D.Yaw :: any
	for i = 1, #source - 1 do
		if t >= source[i][1] and t < source[i + 1][1] then
			if source[i][2] == "me" and source[i + 1][2] == "me" then
				return toPlayer(ground(t))
			end
			break
		end
	end
	return at(YAW, t)
end

local DROP, PITCH, BANK = track(D.Drop), track(D.Pitch), track(D.Bank)
local HEAD, HEADYAW, HEADTILT, JAW = track(D.Head), track(D.HeadYaw), track(D.HeadTilt), track(D.Jaw)
local EARS, TIPS, TAIL, LIDS = track(D.Ears), track(D.EarTips), track(D.Tail), track(D.Lids)
local LEGS = {
	Front = track(D.Legs.Front),
	FrontBend = track(D.Legs.FrontBend),
	Back = track(D.Legs.Back),
	BackBend = track(D.Legs.BackBend),
}

local G = D.Gallop
-- Доля цикла галопа и сила (0 — не бежит).
local function gallop(t: number): (number, number)
	if t < G.From or t >= G.To then
		return 0, 0
	end
	return ((t - G.From) / G.Period) % 1, smooth((t - G.From) / 0.1)
end

type Body = { root: CFrame, torso: CFrame, yaw: number, pitch: number }

-- Корпус в миг t: корень и Transform туловища (наклон носом вверх — минус вокруг X модели).
local function body(t: number): Body
	local p = place(t)
	local yaw, pitch, drop = yawAt(t), at(PITCH, t), at(DROP, t)
	local phase, run = gallop(t)
	if run > 0 then
		-- отрыв — в середине полёта (Reach); от земли до земли — по дуге
		local back, front = G.Back[2], G.Front[1]
		local air = math.clamp((phase - back) / (front - back), 0, 1)
		p += Vector3.new(0, G.Air * 4 * air * (1 - air) * run, 0)
		pitch += G.Nod * math.sin((phase - 0.05) * 2 * math.pi) * run
	end
	local root = CFrame.new(p) * CFrame.Angles(0, math.rad(yaw), 0)
	local torso = CFrame.new(0, drop, 0)
		* CFrame.Angles(0, 0, math.rad(at(BANK, t)))
		* CFrame.Angles(-math.rad(pitch), 0, 0)
	return { root = root, torso = torso, yaw = yaw, pitch = pitch }
end

-- ── лапы ───────────────────────────────────────────────────────────────────────────────────────────────────────────
local TORSO = Rig.Parts.Torso.pivot
type Leg = {
	name: string,
	front: boolean,
	side: number,
	pivot: Vector3,
	knee: Vector3, -- от плеча до локтя
	foot: Vector3, -- от локтя до середины подошвы
	paw: number, -- полдлины подошвы
}
local LEG: { Leg } = {}
for _, spec in
	{ { "FUpperL", "FLowerL" }, { "FUpperR", "FLowerR" }, { "BUpperL", "BLowerL" }, { "BUpperR", "BLowerR" } }
do
	local upper, lower = Rig.Parts[spec[1]], Rig.Parts[spec[2]]
	table.insert(LEG, {
		name = spec[1]:sub(1, 1) .. "%s" .. spec[1]:sub(-1),
		front = spec[1]:sub(1, 1) == "F",
		side = if upper.pivot.X > 0 then 1 else -1,
		pivot = upper.pivot,
		knee = lower.pivot - upper.pivot,
		foot = Vector3.new(0, -lower.pivot.Y, 0),
		paw = lower.size.Z / 2,
	})
end

type Step = { from: number, to: number, spot: Vector3?, ahead: number, wide: number, drag: boolean }

local STEPS: { [boolean]: { Step } } = { [true] = {}, [false] = {} }
for front, name in { [true] = "Front", [false] = "Back" } :: { [boolean]: string } do
	for _, s in (D.Steps :: any)[name] do
		table.insert(
			STEPS[front],
			{
				from = s[1],
				to = s[2],
				when = s[3],
				ahead = s[4],
				wide = s[5],
				drag = s[6] == true,
			} :: any
		)
	end
	-- опоры галопа: место — под плечом в середине опоры
	local window = (G :: any)[name]
	local start = G.From
	while start < G.To do
		local a, b = start + window[1] * G.Period, start + window[2] * G.Period
		if a < G.To and (front or start > G.From) then
			table.insert(
				STEPS[front],
				{
					from = a,
					to = b,
					when = math.min((a + b) / 2, G.To - 1e-3),
					ahead = 0,
					wide = G.Spread,
					drag = false,
				} :: any
			)
		end
		start += G.Period
	end
	table.sort(STEPS[front], function(a, b)
		return a.from < b.from
	end)
end

-- Место лапы leg опоры step на земле (мир сцены).
local spots: { [any]: { [string]: Vector3 } } = {}
local function spot(leg: Leg, step: any, t: number): Vector3
	local function under(when: number): Vector3
		local p = ground(when)
		local root = CFrame.new(p) * CFrame.Angles(0, math.rad(yawAt(when)), 0)
		return (root * CFrame.new((leg.pivot.X + leg.side * step.wide) * S, 0, (leg.pivot.Z + step.ahead) * S)).Position
	end
	if step.drag then
		return under(math.clamp(t, step.from, step.to))
	end
	local bank = spots[step]
	if not bank then
		bank = {}
		spots[step] = bank
	end
	if not bank[leg.name] then
		bank[leg.name] = under(step.when)
	end
	return bank[leg.name]
end

-- Углы лапы, чтобы подошва стала в точку target (мир сцены): вбок, плечо, локоть — радианы суставов.
local function reach(leg: Leg, b: Body, target: Vector3): (number, number, number)
	local hip = b.root
		* CFrame.new(TORSO * S)
		* CFrame.new(b.torso.Position * S)
		* b.torso.Rotation
		* CFrame.new((leg.pivot - TORSO) * S)
	local l1, l2 = leg.knee.Magnitude, leg.foot.Magnitude
	local bend = if leg.front then 1 else -1
	local lift = 0
	local side, upper, lower = 0, 0, 0
	for _ = 1, 5 do
		local v = hip:PointToObjectSpace(target + Vector3.new(0, lift, 0)) / S
		side = math.atan2(v.X, -v.Y)
		local down = math.sqrt(v.X * v.X + v.Y * v.Y)
		local far = math.clamp(math.sqrt(down * down + v.Z * v.Z), math.abs(l1 - l2) + 0.05, (l1 + l2) * 0.9995)
		local line = math.atan2(v.Z, down) -- вперёд от «вниз»
		local a = math.acos(math.clamp((l1 * l1 + far * far - l2 * l2) / (2 * l1 * far), -1, 1))
		local k = math.pi - math.acos(math.clamp((l1 * l1 + l2 * l2 - far * far) / (2 * l1 * l2), -1, 1))
		upper = line - bend * a
		lower = bend * k
		-- у лапы нет сустава подошвы: наклонилась — приподнять, чтобы край не ушёл в землю
		local tilt = leg.paw * S * math.abs(math.sin(upper + lower + math.rad(b.pitch)))
		lift += (tilt * D.Steps.Heel - lift) * 0.6
	end
	return side, -upper, -lower
end

-- Левая лапа чуть позже правой (за склейку не заглядывает).
local function late(leg: Leg, t: number): number
	return if leg.side > 0 then math.max(t - D.Steps.Left, since(t)) else t
end

-- Свободная поза лапы: вбок, плечо, локоть — радианы суставов.
local function loose(leg: Leg, t: number): (number, number, number)
	local when = late(leg, t)
	local forward, bend: number, number
	local phase, run = gallop(when)
	if run > 0 then
		local wave = math.cos((phase - G.Reach) * 2 * math.pi)
		local mid, amp = (G.Stretch - G.Gather) / 2, (G.Stretch + G.Gather) / 2
		forward = (mid + amp * wave) * (if leg.front then 1 else -1)
		bend = G.Bend * (0.5 - 0.5 * wave)
	else
		forward = at(if leg.front then LEGS.Front else LEGS.Back, when)
		bend = at(if leg.front then LEGS.FrontBend else LEGS.BackBend, when)
	end
	for _, p in D.Paddle do
		if t >= p[1] and t <= p[2] then
			local k = smooth((t - p[1]) / 0.15) * smooth((p[2] - t) / 0.15)
			-- по диагонали, как на бегу
			local turn = (t - p[1]) * p[4] * 2 * math.pi + (if (leg.side > 0) == leg.front then 0 else math.pi)
			forward += p[3] * math.sin(turn) * k
			bend += p[3] * 0.8 * (0.5 + 0.5 * math.cos(turn)) * k
		end
	end
	local sign = if leg.front then 1 else -1
	-- колено сзади гнётся вперёд, локоть спереди — назад
	return math.rad(3) * leg.side, -math.rad(forward), -math.rad(bend * sign)
end

local function legRaw(leg: Leg, b: Body, t: number): (number, number, number)
	local list = STEPS[leg.front] :: any
	local when = late(leg, t)
	local blend = D.Steps.Blend
	local s0, u0, l0 = loose(leg, t)
	for _, step in list do
		local w = 0
		if when >= step.from and when <= step.to then
			w = 1
		elseif when > step.to and when < step.to + blend and since(t) <= step.to then
			w = 1 - smooth((when - step.to) / blend)
		elseif when < step.from and when > step.from - blend and since(t) == since(step.from) then
			w = smooth((when - step.from + blend) / blend)
		end
		if w > 0 then
			local s1, u1, l1 = reach(leg, b, spot(leg, step, when))
			s0, u0, l0 = s0 + (s1 - s0) * w, u0 + (u1 - u0) * w, l0 + (l1 - l0) * w
		end
	end
	return s0, u0, l0
end

-- Углы лапы — среднее за ±Soft секунд: у прямой ноги колено от малой просадки сгибается рывком, так — за несколько кадров.
-- За склейку и за рисованный удар не заглядывает.
local WEIGHTS = { 1, 2, 3, 2, 1 }
local function around(t: number): { { t: number, w: number, body: Body } }
	local out = {}
	local floor, soft = since(t), D.Steps.Soft
	for i, w in WEIGHTS do
		local when = math.max(t + (i - 3) / 2 * soft, floor)
		if since(when) > floor then
			when = t
		end
		table.insert(out, { t = when, w = w / 9, body = body(when) })
	end
	return out
end

local function legAngles(leg: Leg, samples: { { t: number, w: number, body: Body } }): (number, number, number)
	local side, upper, lower = 0, 0, 0
	for _, s in samples do
		local a, b, c = legRaw(leg, s.body, s.t)
		side, upper, lower = side + a * s.w, upper + b * s.w, lower + c * s.w
	end
	return side, upper, lower
end

-- Лапы, что в миг t на земле: стоят (drag = false) или упёрлись и пашут (true).
local function grounded(t: number, drag: boolean): { [string]: Vector3 }
	local out = {}
	for _, leg in LEG do
		local when = late(leg, t)
		for _, step in STEPS[leg.front] :: any do
			if when >= step.from and when <= step.to and (step.drag == true) == drag then
				out[leg.name:format("Lower")] = spot(leg, step, when)
			end
		end
	end
	return out
end

-- Какие лапы стоят в миг t и где — для проверки «не скользит».
function Motion.Planted(t: number): { [string]: Vector3 }
	return grounded(t, false)
end

-- Какие лапы пашут землю (упёрся, его тянут) и где — для борозд.
function Motion.Dragged(t: number): { [string]: Vector3 }
	return grounded(t, true)
end

-- Толчки и касания: {когда, где, передняя ли, пашет ли} — пыль из-под лап.
function Motion.Contacts(): { { t: number, at: Vector3, front: boolean, drag: boolean } }
	local out = {}
	for _, leg in LEG do
		for _, step in STEPS[leg.front] :: any do
			if step.from > 0 then
				local when = step.from + (if leg.side > 0 then D.Steps.Left else 0)
				table.insert(out, { t = when, at = spot(leg, step, step.from), front = leg.front, drag = step.drag })
			end
		end
	end
	table.sort(out, function(a, b)
		return a.t < b.t
	end)
	return out
end

-- ── пёс целиком ────────────────────────────────────────────────────────────────────────────────────────────────────
local STAND, CLOSED = BossAnim.Pose(Rig, "stand"), BossAnim.Pose(Rig, "sleep")

local function angle(value: number, limit: number): number
	return math.clamp(value, -limit, limit)
end

-- Разница углов в градусах, −180…180.
local function turned(a: number, b: number): number
	return (a - b + 180) % 360 - 180
end

local function drawnPose(joints: { [string]: CFrame }, k: number)
	local P = D.Drawn.Pose
	joints.Torso = CFrame.Angles(-math.rad(P.Pitch), 0, 0)
	joints.Head = CFrame.Angles(-math.rad(P.Head), 0, 0)
	joints.Jaw = CFrame.Angles(math.rad(P.Jaw), 0, 0)
	joints.Tail = CFrame.Angles(math.rad(P.Tail), 0, 0)
	for _, side in { 1, -1 } do
		local L = if side > 0 then "L" else "R"
		joints["Ear" .. L] = CFrame.Angles(0, 0, math.rad(30 * side)) * CFrame.Angles(math.rad(P.Ears), 0, 0)
		joints["Eyelid" .. L] = STAND["Eyelid" .. L]
		-- лапы врозь на пару градусов: сбоку видно все четыре
		joints["FUpper" .. L] = CFrame.Angles(-math.rad(P.Front + 7 * side), 0, 0)
		joints["FLower" .. L] = CFrame.Angles(-math.rad(P.FrontBend), 0, 0)
		joints["BUpper" .. L] = CFrame.Angles(-math.rad(P.Back + 7 * side * k), 0, 0)
		joints["BLower" .. L] = CFrame.Angles(math.rad(P.BackBend), 0, 0)
	end
end

-- Рисованный удар и влёт (план 10): target — где Ловибум (мир сцены, k = 1).
local function drawn(t: number, target: Vector3): Dog
	local P = D.Drawn
	local joints = table.clone(STAND)
	drawnPose(joints, 1)
	local n = math.clamp(math.floor((t - P.At) / P.Step + 1e-6) + 1, 1, #P.Frames)
	local frame = P.Frames[n] :: any
	local from, size = point(frame[1]) * Vector3.new(narrow, 1, 1), frame[2]
	local root = CFrame.new(from) * CFrame.Angles(0, math.rad(P.Yaw), 0)
	if t < P.Fly.From then
		return { root = root, size = size, joints = joints, drawn = n }
	end
	local u = math.clamp((t - P.Fly.From) / (P.Fly.To - P.Fly.From), 0, 1)
	local k = u * u -- разгон
	local scale = size + (P.Fly.Size - size) * k
	-- в Ловибум приходит середина туловища, а не корень
	local middle = Vector3.new(0, TORSO.Y * S, 0)
	local path = (from + middle * size):Lerp(target, k) + Vector3.new(0, 1.2 * math.sin(math.pi * u), 0)
	return { root = root.Rotation + path - middle * scale, size = scale, joints = joints, fly = u }
end

-- Подогнать путь пса под рост аватара k (звать до сцены): прижать к оси на Narrow за каждую единицу сверх обычного.
function Motion.Fit(k: number)
	narrow = 1 - D.Narrow * math.max(0, k - 1)
	table.clear(spots)
	for i, key in D.Yaw :: any do
		if key[2] == "me" then
			YAW[i].v = toPlayer(ground(key[1]))
		end
	end
end

-- Поза пса в миг t. target — где Ловибум (мир сцены, k = 1): туда он влетает.
function Motion.Dog(t: number, target: Vector3): Dog
	if t >= D.Drawn.At then
		return drawn(t, target)
	end
	local b = body(t)
	local Lag = D.Lag
	local floor = since(t)
	local function past(seconds: number): number
		return math.max(t - seconds, floor)
	end
	local joints = table.clone(STAND)
	joints.Torso = b.torso

	-- голова повторяет корпус с задержкой
	local late = body(past(Lag.Head))
	local nod = angle(late.pitch - b.pitch, Lag.HeadMax)
	local swing = angle(turned(late.yaw, b.yaw), Lag.HeadMax)
	joints.Head = CFrame.Angles(0, math.rad(at(HEADYAW, t) + swing), 0)
		* CFrame.Angles(0, 0, math.rad(at(HEADTILT, t)))
		* CFrame.Angles(-math.rad(at(HEAD, t) + nod), 0, 0)
	local jaw = at(JAW, t)
	for _, window in D.Roar.Times do
		if t >= window[1] and t <= window[2] then
			local k = smooth((t - window[1]) / 0.08) * smooth((window[2] - t) / 0.08)
			jaw += D.Roar.Tremble * math.sin((t - window[1]) * D.Roar.Hz * 2 * math.pi) * k
		end
	end
	joints.Jaw = CFrame.Angles(math.rad(math.clamp(jaw, 0, 40)), 0, 0)

	-- уши и хвост отстают ещё дольше: падает — кончики вверх, бежит — назад
	local when = past(Lag.Tail)
	local was = math.max(when - Lag.Over, floor)
	local old = body(when)
	local speed = if when > was then (place(when) - place(was)) / (when - was) else Vector3.zero
	local facing = old.root:VectorToWorldSpace(Vector3.zAxis)
	local fall, run = -speed.Y, speed:Dot(facing)
	local drag = angle(run * Lag.Run + (old.pitch - b.pitch) * 0.8, Lag.Max)
	local rise = angle(fall * Lag.Fall, Lag.Max)
	local side = angle(turned(old.yaw, b.yaw) * 1.2, Lag.Max)
	local tips = at(TIPS, t)
	for _, s in { 1, -1 } do
		local L = if s > 0 then "L" else "R"
		joints["Ear" .. L] = CFrame.Angles(0, 0, math.rad((tips + math.max(rise, -8)) * s + side * 0.4))
			* CFrame.Angles(math.rad(at(EARS, t) + drag), 0, 0)
		joints["Eyelid" .. L] = CLOSED["Eyelid" .. L]:Lerp(STAND["Eyelid" .. L], at(LIDS, t))
	end
	local wag = D.TailWag.Deg * math.sin(t * D.TailWag.Hz * 2 * math.pi)
	joints.Tail = CFrame.Angles(0, 0, math.rad(wag + side))
		* CFrame.Angles(math.rad(at(TAIL, t) + angle(rise - drag, Lag.Max)), 0, 0)

	local samples = around(t)
	for _, leg in LEG do
		local out, upper, lower = legAngles(leg, samples)
		joints[leg.name:format("Upper")] = CFrame.Angles(0, 0, out) * CFrame.Angles(upper, 0, 0)
		joints[leg.name:format("Lower")] = CFrame.Angles(lower, 0, 0)
	end
	return { root = b.root, size = 1, joints = joints }
end

-- Где каждая часть пса (мир сцены, k = 1): CFrame точки вращения — прямая кинематика по скелету.
function Motion.Joints(dog: Dog): { [string]: CFrame }
	local size = S * dog.size
	local out = {}
	for _, name in Rig.Order do
		local info = Rig.Parts[name]
		local move = dog.joints[name]
		local base, offset
		if info.parent then
			base, offset = out[info.parent], info.pivot - Rig.Parts[info.parent].pivot
		else
			base, offset = dog.root, info.pivot
		end
		out[name] = base * CFrame.new((offset + move.Position) * size) * move.Rotation
	end
	return out
end

-- Подошва каждой лапы (мир сцены, k = 1).
function Motion.Feet(joints: { [string]: CFrame }, size: number): { [string]: Vector3 }
	local out = {}
	for _, leg in LEG do
		local name = leg.name:format("Lower")
		out[name] = joints[name] * (leg.foot * S * size)
	end
	return out
end

-- Корпус пса для луча: точки прицела Config.Beams.Aim (мир сцены, k = 1).
function Motion.Aim(joints: { [string]: CFrame }, size: number, index: number): Vector3
	local p = Config.Beams.Aim[index]
	return joints.Torso * (Vector3.new(p[1], p[3], p[2]) * S * size)
end

-- Высота пса над землёй и точка тени: под ним, а в первом прыжке — там, куда он упадёт.
local LEAD = track(D.Shadow.Lead)
function Motion.Under(t: number): (Vector3, number)
	return ground(t):Lerp(ground(Config.Fx.Hits[1].At), at(LEAD, t)), at(UP, t)
end

-- ── дорожки для сцены ──────────────────────────────────────────────────────────────────────────────────────────────
-- Число дорожки name в миг t: Fill, Eyes, Shield, Raise, Crouch, Open, Glow, Knock.
local VALUES: { [string]: Track } = {
	Fill = track(D.Fill),
	Eyes = track(D.Eyes.On),
	Shield = track(Config.Player.Shield),
	Raise = track(Config.Player.Raise),
	Crouch = track(Config.Player.Crouch),
	Open = track(Config.Ball.Open),
	Glow = track(Config.Ball.Glow),
	Knock = track(Config.Ball.Knock),
}
function Motion.Value(name: string, t: number): number
	return at(VALUES[name], t)
end

-- Куда лицом игрок в миг t (вдоль земли): к псу, на карточке — к камере. start — куда смотрел до сцены.
function Motion.Facing(t: number, start: Vector3): Vector3
	local P = Config.Player
	local function yaw(v: Vector3): number
		return math.deg(math.atan2(-v.X, -v.Z))
	end
	local when = math.max(math.min(t, D.Drawn.At - 1e-3) - P.Lag, since(math.min(t, D.Drawn.At - 1e-3)))
	local now = yaw(ground(when))
	local k = smooth(t / P.Turn)
	now = yaw(start) + turned(now, yaw(start)) * k
	if t > MARKS.Card then
		local final = yaw(point({ P.Final[1], P.Final[2], 0 }))
		now += turned(final, now) * smooth((t - MARKS.Card) / P.Turn)
	end
	return CFrame.Angles(0, math.rad(now), 0).LookVector
end

-- ── камера ─────────────────────────────────────────────────────────────────────────────────────────────────────────
local C = Config.Camera
local EYE, LOOK = track(C.Eye, point), track(C.Look, point)
local FOV, ROLL = track(C.Fov), track(C.Roll)

-- Камера в миг t: где, куда смотрит (мир сцены, k = 1), угол обзора, крен °.
function Motion.Camera(t: number): (Vector3, Vector3, number, number)
	local fov, roll = at(FOV, t), at(ROLL, t)
	for _, punch in C.Punch do
		local u = (t - punch[1]) / punch[3]
		if u >= 0 and u < 1 then
			fov += punch[2] * math.min(1, u / 0.2) * (1 - smooth((u - 0.2) / 0.8))
		end
	end
	local F, O = C.Face, C.Orbit
	if t >= F.From and t < F.To then
		-- морда крупно: от головы вперёд и вбок, к игроку
		local dog = Motion.Dog(F.From, Vector3.zero)
		local joints = Motion.Joints(dog)
		local face = joints.Head * (point(F.At) * Vector3.new(1, 1, -1) * S)
		local ahead = dog.root:VectorToWorldSpace(Vector3.zAxis)
		local side = Vector3.new(ahead.Z, 0, -ahead.X) -- вбок от морды
		if side:Dot(-face) < 0 then
			side = -side
		end
		local u = (t - F.From) / (F.To - F.From)
		local eye = face + ahead * (F.Front - F.Push * u) + side * F.Side - Vector3.new(0, F.Down, 0)
		return eye, face, fov, roll
	end
	if t >= O.At then
		local u = smooth((t - O.At) / O.Time)
		local a, b = point(O.From), point(O.To)
		-- по дуге вокруг игрока, а не по прямой
		local flatA, flatB = Vector3.new(a.X, 0, a.Z), Vector3.new(b.X, 0, b.Z)
		local turnA, turnB = math.atan2(flatA.X, flatA.Z), math.atan2(flatB.X, flatB.Z)
		local turn = turnA + (turnB - turnA) * u
		local far = flatA.Magnitude + (flatB.Magnitude - flatA.Magnitude) * u
		local look0 = point({ 1, 13, 8.6 })
		local k = smooth((t - O.At) / 0.6)
		return Vector3.new(math.sin(turn) * far, a.Y + (b.Y - a.Y) * u, math.cos(turn) * far),
			look0:Lerp(point(O.Look), k),
			fov + (O.Fov - fov) * k,
			0
	end
	return at(EYE, t), at(LOOK, t), fov, roll
end

-- Угол, ° — насколько камера ниже морды пса в осях головы (0 — смотрит прямо в неё, 90 — точно снизу): от середины
-- габарита головы. До Config.Dog.Face.Max видно глаза и клыки, больше — подбородок.
function Motion.FaceAngle(t: number, target: Vector3): number
	local dog = Motion.Dog(t, target)
	local head = Motion.Joints(dog).Head * CFrame.new(Rig.Parts.Head.center * S * dog.size)
	local eye = head:PointToObjectSpace((Motion.Camera(t)))
	return math.deg(math.asin(-eye.Y / eye.Magnitude))
end

-- Тряска в миг t: сдвиг (вправо, вверх — в осях камеры, стадов) и крен, °.
function Motion.Shake(t: number): (number, number, number)
	local Sh = C.Shake
	local x, y, r = 0, 0, 0
	for i, s in Sh.List do
		local u = (t - s[1]) / s[3]
		if u >= 0 and u < 1 then
			local k = s[2] * (1 - u) * (1 - u)
			local w = (t - s[1]) * Sh.Hz
			x += k * math.sin(w * 5.1 + i * 1.7) * 0.6
			y += k * math.cos(w * 6.3 + i) -- первый толчок — вверх-вниз
			r += k * Sh.Turn * math.sin(w * 4.3 + i * 0.6)
		end
	end
	return x, y, r
end

return Motion
