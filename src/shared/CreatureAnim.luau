--!strict
-- Анимации монстров клипами (rig.Clips, Config/MonsterClips): покой, шаг, бег и сопротивление. Результат — Transform
-- суставов Motor6D (имя мотора = имя части, Util/ItemFactory). Режимы: Wander (шагает, пока идёт), Catch (мини-игра),
-- Flee (добегание), Calm (экспонат на постаменте), Held (в руках: «трепыхание»). Анимация по ролям частей была только у
-- прежних существ без клипов — убрана вместе с ними (D113). Зависит от Shared/BossClips; вызывают
-- Controllers/CreatureController, Controllers/DevStageController, World/CaptureFx.

local CreatureAnim = {}

-- ── Режим → клип ─────────────────────────────────────────────────────────────────────────────────────────────────────
-- Calm (постамент, этаж) — покой в полную силу и темп 1 (решение владельца 2026-12-01); Wander — шаг, пока идёт,
-- быстрее шага — бег; Catch — покой, бег только на рывке уклонения (по фазе уклонения, не по скорости); Flee — бег, стоя — покой; Held — сопротивление.
-- Темп клипов шага и бега — скорость / скорость опоры клипа (ClipSpeed), в пределах RateMin…RateMax. Смена клипа —
-- плавно за Blend. Состояние (веса и свои часы клипов) — gait у каждого существа (CreatureAnim.NewGait); без него —
-- один клип по режиму по общему времени (проверки, предпросмотр).
local CLIP_NAMES = { "idle", "walk", "run", "struggle" }
local CLIP = {
	Blend = 0.25, -- секунд на смену клипа (как BLEND у боссов)
	RateMin = 0.6,
	RateMax = 1.6,
	Still = 0.05, -- стад/с: медленнее — стоит
}

local BossClips = require(script.Parent.BossClips)

export type Gait = {
	weight: { [string]: number },
	rate: { [string]: number },
	clock: { [string]: number },
	scale: number, -- масштаб модели (ScaleTo не масштабирует Transform моторов — сдвиги клипа умножаются на него)
}

-- Состояние походки существа: веса клипов (вначале — покой), свои часы клипов со сдвигом фазы по зерну.
function CreatureAnim.NewGait(seed: number): Gait
	local offset = ((seed % 997) * 0.618) % 1 * 10
	local g: Gait = { weight = {}, rate = {}, clock = {}, scale = 1 }
	for _, name in CLIP_NAMES do
		g.weight[name] = if name == "idle" then 1 else 0
		g.rate[name] = 1
		g.clock[name] = offset
	end
	return g
end

-- Целевой клип и его темп по режиму и скорости существа (стад/с, по земле).
local function clipFor(rig: any, mode: string, moving: boolean, speed: number): (string, number)
	local cs = rig.ClipSpeed or {}
	local function rateBy(name: string): number
		local base = cs[name]
		return if base and base > 0 then math.clamp(speed / base, CLIP.RateMin, CLIP.RateMax) else 1
	end
	if mode == "Held" then
		return "struggle", 1
	elseif mode == "Calm" then
		return "idle", 1
	elseif mode == "Catch" then
		-- moving здесь — рывок уклонения (|dodge| ≈ 1, CreatureController), а не скорость: на рывке существо прыгает
		-- вверх, и скорость по земле — только покачивание
		return if moving then "run" else "idle", 1
	elseif mode == "Flee" then
		return if moving and speed > CLIP.Still then "run" else "idle", if moving then rateBy("run") else 1
	end
	if not moving or speed <= CLIP.Still then
		return "idle", 1
	elseif cs.walk and speed > cs.walk * CLIP.RateMax then
		return "run", rateBy("run")
	end
	return "walk", rateBy("walk")
end

-- Шаг походки на dt секунд: вес целевого клипа растёт, остальных — гаснет; часы всех клипов идут своим темпом.
-- rate — свой темп целевого клипа вместо темпа по скорости (сопротивление по силе борьбы, бег глазами в такт образца).
function CreatureAnim.StepGait(
	g: Gait,
	rig: any,
	mode: string,
	moving: boolean,
	speed: number,
	dt: number,
	rate: number?
)
	local target, byMode = clipFor(rig, mode, moving, speed)
	g.rate[target] = rate or byMode
	local k = math.clamp(dt / CLIP.Blend, 0, 1)
	for _, name in CLIP_NAMES do
		local w = g.weight[name]
		g.weight[name] = if name == target then math.min(w + k, 1) else math.max(w - k, 0)
		g.clock[name] += dt * g.rate[name]
	end
end

-- Части со сдвигом (не только с поворотом) хоть в одном из клипов, у которых сейчас есть вес; mask — эти клипы, по биту на
-- клип в порядке CLIP_NAMES. На масштаб умножаются только они: в покое это около 66 частей из 340 (владелец 2026-12-24).
local shifted: { [any]: { [number]: { string } } } = setmetatable({}, { __mode = "k" }) :: any
local function shiftedOf(rig: any, mask: number): { string }
	local byRig = shifted[rig]
	if not byRig then
		byRig = {}
		shifted[rig] = byRig
	end
	local list = byRig[mask]
	if not list then
		list = {}
		local seen: { [string]: boolean } = {}
		for i, name in CLIP_NAMES do
			if bit32.btest(mask, bit32.lshift(1, i - 1)) then
				for _, part in BossClips.Get(rig, name).moved do
					if not seen[part] then
						seen[part] = true
						table.insert(list, part)
					end
				end
			end
		end
		byRig[mask] = list
	end
	return list
end

local REST = CFrame.identity
local breath = {} -- поза дыхания (одна на всех, используется сразу)

-- Подъём корпуса в покое для дыхания в руках: откуда считать и во сколько раз уменьшить. Парящий висит над землёй и
-- качается сильнее дыхания — в руках высота покоя не нужна, а размах — не больше BREATH_MAX роста.
local BREATH_MAX = 0.02
local lifts: { [any]: { base: Vector3, k: number } } = setmetatable({}, { __mode = "k" }) :: any
local function liftOf(rig: any): { base: Vector3, k: number }
	local lift = lifts[rig]
	if not lift then
		local clip = BossClips.Get(rig, "idle")
		local lo, hi = math.huge, -math.huge
		for f = 1, clip.count do
			local y = clip.frames[f].Body.Position.Y
			lo, hi = math.min(lo, y), math.max(hi, y)
		end
		local most = BREATH_MAX * rig.Size.Y
		lift = { base = clip.frames[1].Body.Position, k = math.min(1, most / math.max(hi - lo, 1e-3)) }
		lifts[rig] = lift
	end
	return lift
end

-- Дыхание поверх сопротивления (D114: монстр в руках вырывается и при этом дышит): поза покоя добавляется к позе out
-- (после Transforms) с весом сопротивления — пока клипы смешиваются, дыхание не складывается само с собой.
function CreatureAnim.Breathe(rig: any, gait: Gait, out: { [string]: CFrame })
	local w = gait.weight.struggle
	if w <= 1e-3 then
		return
	end
	local lift = liftOf(rig)
	BossClips.AtInto(rig, BossClips.Get(rig, "idle"), gait.clock.idle, breath)
	for _, name in rig.Order do
		local cf = breath[name]
		local at = if name == "Body" then (cf.Position - lift.base) * lift.k else cf.Position
		cf = cf.Rotation + at * gait.scale
		out[name] *= if w < 1 then REST:Lerp(cf, w) else cf
	end
end

-- Transform суставов монстра rig в момент t: out[имя части] = CFrame (таблица out используется повторно). Без gait —
-- один клип по режиму по общему времени (moving — идёт).
function CreatureAnim.Transforms(
	rig: any,
	seed: number,
	t: number,
	mode: string,
	moving: boolean,
	out: { [string]: CFrame },
	gait: Gait?
): { [string]: CFrame }
	if not gait then
		local name = clipFor(rig, mode, moving, if moving then math.huge else 0)
		local offset = ((seed % 997) * 0.618) % 1 * 10
		return BossClips.AtInto(rig, BossClips.Get(rig, name), t + offset, out)
	end
	-- взвешенная смесь: первый клип с весом — как есть, следующие — подмешиваются долей w / (сумма до них)
	local total, mask = 0, 0
	for i, name in CLIP_NAMES do
		local w = gait.weight[name]
		if w > 1e-3 then
			total += w
			mask += bit32.lshift(1, i - 1)
			local clip = BossClips.Get(rig, name)
			if total == w then
				BossClips.AtInto(rig, clip, gait.clock[name], out)
			else
				BossClips.BlendInto(rig, clip, gait.clock[name], w / total, out)
			end
		end
	end
	if total == 0 then
		BossClips.AtInto(rig, BossClips.Get(rig, "idle"), gait.clock.idle, out)
		mask = 1 -- покой — первый в CLIP_NAMES
	end
	local s = gait.scale
	if s ~= 1 then
		for _, name in shiftedOf(rig, mask) do
			local cf = out[name]
			if cf then
				out[name] = cf.Rotation + cf.Position * s
			end
		end
	end
	return out
end

return CreatureAnim
