--!strict
-- Жизнь босса на крыше музея (D142 п. 12): что он делает в миг clock — только из часов сервера и атрибутов модели, поэтому
-- у всех игроков одно и то же, а сервер его не двигает. Только у босса с новым телом — у скелета с таблицей rig.Roof
-- ({ название дела, секунд }); у остальных — прежние атрибуты State и StateAt.
--   Обычно он спит; раз в Every ± Spread с встаёт на Stand с, осматривается, делает одно-два дела и ложится. На каждой крыше
--   свой сдвиг (LifePhase). Перед сном переступает кулаками назад («ToStand») — иначе они проехали бы по плите.
--   После своего боя: молния и рык в GrowlAt (спал — вскакивает за Rise с до неё), потом стойка с делами и рык раз в Roar с
--   до конца этой грозы (LieAt); начатое дело или рык доводит и ложится. Рано после грозы (Rest) сам не просыпается.
-- Атрибуты модели (ставит Services/RoofBossService): LifePhase, GrowlAt, RiseAt (когда сервер узнал о молнии), LieAt,
-- LastLie (когда уснул после прошлой грозы), ShowAt = GrowlAt — босса принесла сама молния, до неё его не видно.
--   Spec(model) — атрибуты таблицей; Plan(rig, spec, clock) — порядок действий вокруг мига clock, годен с plan.from до plan.to;
--   Read(plan, clock) — что сейчас, в полях BossAnim.Sample; Down(rig, spec) — когда уснёт после своей грозы.
-- Проверка — scripts/lune/check_boss1_dog2.luau. Зависит от Config/GameConfig (RoofBossLife), Config/Battle (Timeline).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Battle = require(ReplicatedStorage.Shared.Config.Battle)
local GameConfig = require(ReplicatedStorage.Shared.Config.GameConfig)

local C = GameConfig.RoofBossLife
local T = Battle.Timeline
local UP = T.Wake + T.StandUp + T.ToCombat
local LONGEST = 600 -- гроза с мусором вместо конца — не дольше, секунд
local BIG = 100003 -- числа для случая — небольшие: от них берётся синус

export type Spec = {
	phase: number,
	growlAt: number?,
	riseAt: number?,
	lieAt: number?,
	lastLie: number?,
	born: boolean,
}
type Row = { state: string, at: number, rate: number?, span: number? }
type Deed = { name: string, at: number, long: number }
export type Plan = { from: number, to: number, rows: { Row }, deeds: { Deed } }

local RoofBossLife = {}

-- Доля 0…1 от целых чисел: одна и та же на всех устройствах.
local function roll(a: number, b: number): number
	local x = math.sin((a % BIG) * 12.9898 + b * 78.233) * 43758.5453
	return x - math.floor(x)
end

local function between(range: { number }, share: number): number
	return range[1] + (range[2] - range[1]) * share
end

-- Дело: номер which от seed; not_ — прошлое, подряд одно и то же не бывает.
local function choose(rig: any, seed: number, which: number, not_: number?): number
	local count = #rig.Roof
	if not not_ then
		return 1 + math.floor(roll(seed, which) * count)
	end
	return (not_ + math.floor(roll(seed, which) * (count - 1))) % count + 1
end

function RoofBossLife.Spec(model: Instance): Spec
	local function number(name: string): number?
		local value = model:GetAttribute(name)
		return if type(value) == "number" then value else nil
	end
	local growlAt = number("GrowlAt")
	return {
		phase = number("LifePhase") or 0,
		growlAt = growlAt,
		riseAt = number("RiseAt"),
		lieAt = number("LieAt"),
		lastLie = number("LastLie"),
		born = growlAt ~= nil and number("ShowAt") == growlAt,
	}
end

-- ── обычное время ────────────────────────────────────────────────────────────
local function seedOf(spec: Spec, k: number): number
	return k * 7 + math.floor(spec.phase)
end

local function wakeAt(spec: Spec, k: number): number
	return spec.phase + k * C.Every + C.Spread * (2 * roll(seedOf(spec, k), 1) - 1)
end

local function standFor(spec: Spec, k: number): number
	return between(C.Stand, roll(seedOf(spec, k), 2))
end

local function asleepAt(spec: Spec, k: number): number
	return wakeAt(spec, k) + UP + standFor(spec, k) + T.ToCombat + T.FallAsleep
end

-- Спит с sleepAt, потом пробуждение номер k целиком.
local function ordinary(rig: any, spec: Spec, k: number, sleepAt: number): Plan
	local at, seed = wakeAt(spec, k), seedOf(spec, k)
	local combat = at + UP
	local down = combat + standFor(spec, k)
	local deeds: { Deed } = {}
	local start = combat + between(C.Look, roll(seed, 3))
	local last: number? = nil
	for i = 1, if roll(seed, 4) < C.Twice then 2 else 1 do
		local index = choose(rig, seed, 4 + i, last)
		local name, long = rig.Roof[index][1], rig.Roof[index][2]
		if start + long > down then
			break
		end
		table.insert(deeds, { name = name, at = start, long = long })
		last = index
		start += long + between(C.Between, roll(seed, 7))
	end
	return {
		from = sleepAt,
		to = asleepAt(spec, k),
		rows = {
			{ state = "Sleep", at = sleepAt },
			{ state = "Wake", at = at, span = C.Blend.Wake },
			{ state = "StandUp", at = at + T.Wake },
			{ state = "ToCombat", at = at + T.Wake + T.StandUp },
			{ state = "Combat", at = combat },
			{ state = "ToStand", at = down, span = C.Blend.Stand },
			{ state = "FallAsleep", at = down + T.ToCombat },
		} :: { Row },
		deeds = deeds,
	}
end

-- lie — когда уснул после своей грозы (nil — её не было): до lie + Rest сам не просыпается.
local function calm(rig: any, spec: Spec, clock: number, lie: number?): Plan
	local k = math.floor((clock - spec.phase) / C.Every) + 1
	while wakeAt(spec, k) > clock do
		k -= 1
	end
	local function valid(n: number): boolean
		return lie == nil or wakeAt(spec, n) >= lie + C.Rest
	end
	if valid(k) and clock < asleepAt(spec, k) then
		return ordinary(rig, spec, k, if valid(k - 1) then asleepAt(spec, k - 1) else lie :: number)
	end
	local sleepAt = if valid(k) then asleepAt(spec, k) else lie :: number
	k += 1
	while not valid(k) do
		k += 1
	end
	return ordinary(rig, spec, k, sleepAt)
end

-- ── своя гроза ───────────────────────────────────────────────────────────────
-- Рык, стойка с делами, снова рык … и сон. Начинается в growlAt.
local function stormy(rig: any, spec: Spec): Plan
	local at = spec.growlAt :: number
	local lie = math.clamp(spec.lieAt or at, at, at + LONGEST)
	local seed = math.floor(at)
	local rows: { Row }, deeds: { Deed } = {}, {}
	local from, round = at, 0
	local last: number? = nil
	while true do
		table.insert(rows, { state = "Victory", at = at, span = C.Blend.Roar })
		local stand = at + T.Victory
		if lie <= stand then
			table.insert(rows, { state = "FallAsleep", at = stand })
			return { from = from, to = stand + T.FallAsleep, rows = rows, deeds = deeds }
		end
		table.insert(rows, { state = "ToCombat", at = stand, span = C.Blend.Stand })
		local combat = stand + T.ToCombat
		table.insert(rows, { state = "Combat", at = combat })
		local nextAt = at + between(C.Roar, roll(seed, round * 10))
		lie = math.max(lie, combat)
		local start, i = combat, 0
		while true do
			i += 1
			start += between(C.Pause, roll(seed, round * 10 + 2 * i - 1))
			local index = choose(rig, seed, round * 10 + 2 * i, last)
			local name, long = rig.Roof[index][1], rig.Roof[index][2]
			if start >= lie or start + long + C.Pause[1] > nextAt then
				break
			end
			table.insert(deeds, { name = name, at = start, long = long })
			last = index
			start += long
			if lie < start then
				lie = start -- начатое доводит
			end
		end
		-- перед самым концом рыка уже нет: тучи разошлись. Quiet меньше, чем уходит прерванная гроза (BossStorm.Cut), — иначе
		-- обрыв отменил бы рык, который уже начался
		if lie < nextAt + C.Quiet then
			table.insert(rows, { state = "ToStand", at = lie, span = C.Blend.Stand })
			table.insert(rows, { state = "FallAsleep", at = lie + T.ToCombat })
			return { from = from, to = lie + T.ToCombat + T.FallAsleep, rows = rows, deeds = deeds }
		end
		at, round = nextAt, round + 1
	end
end

function RoofBossLife.Down(rig: any, spec: Spec): number?
	return if spec.growlAt then stormy(rig, spec).to else spec.lastLie
end

function RoofBossLife.Plan(rig: any, spec: Spec, clock: number): Plan
	local growlAt = spec.growlAt
	if not growlAt then
		return calm(rig, spec, clock, spec.lastLie)
	end
	local rise = math.max(growlAt - C.Rise, spec.riseAt or -math.huge)
	if clock < math.min(rise, growlAt) and not spec.born then
		local plan = calm(rig, spec, clock, spec.lastLie)
		plan.to = math.min(plan.to, rise)
		return plan
	end
	local storm = stormy(rig, spec)
	if clock >= storm.to then
		return calm(rig, spec, clock, storm.to)
	end
	if spec.born then
		storm.from = -math.huge -- до молнии его не видно
		return storm
	end
	-- что было до молнии: спал — вскакивает; стоял — стоит до неё; ложился — рык поднимет
	local before = calm(rig, spec, math.min(rise, growlAt), spec.lastLie)
	local rows: { Row } = {}
	local standing = false
	for _, row in before.rows do
		if row.at <= rise then
			table.insert(rows, row)
			standing = row.state ~= "Sleep"
		elseif row.at < growlAt and standing and row.state ~= "ToStand" and row.state ~= "FallAsleep" then
			table.insert(rows, row)
		end
	end
	if not standing and rise < growlAt then
		table.insert(rows, { state = "Wake", at = rise, rate = UP / (growlAt - rise), span = C.Blend.Wake })
	end
	for _, row in storm.rows do
		table.insert(rows, row)
	end
	for _, deed in before.deeds do
		if deed.at + deed.long <= growlAt then
			table.insert(storm.deeds, deed)
		end
	end
	storm.from, storm.rows = math.min(rise, growlAt), rows
	return storm
end

function RoofBossLife.Read(plan: Plan, clock: number): any
	local rows = plan.rows
	local i = 1
	while rows[i + 1] and rows[i + 1].at <= clock do
		i += 1
	end
	local row, prev = rows[i], rows[i - 1]
	local deed: any = false
	for _, own in plan.deeds do
		if clock >= own.at and clock < own.at + own.long then
			deed = { name = own.name, t = clock - own.at }
			break
		end
	end
	return {
		state = row.state,
		t = math.max(clock - row.at, 0) * (row.rate or 1),
		fromState = if prev then prev.state else nil,
		fromT = if prev then (row.at - prev.at) * (prev.rate or 1) else nil,
		span = row.span,
		deed = deed,
		roof = true, -- у скелета с rig.RoofClips здесь свои клипы: новый Дракон держит крылья уже и выше
		moving = false,
		clock = clock,
	}
end

return RoofBossLife
