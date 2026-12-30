-- Проигрыватель клипов боссов (D18): у скелета с клипами (rig.Clips — босс 4 «Сфинкс-лежебока») BossAnim.Sample отдаёт
-- позу отсюда — кадры анимаций из Blender (Config/Boss4SphinxClips), а не две позы на состояние, как у боссов 1–3.
-- Всё считается из атрибутов модели и серверного времени, поэтому все клиенты видят одну и ту же фазу, а повторно
-- пришедшее то же состояние ничего не перезапускает.
--   Sleep — цикл сна, в начале — конец засыпания, если клип длиннее Timeline.FallAsleep (новый Сфинкс); Wake, StandUp, ToCombat — один клип пробуждения по Battle.Timeline (1.0 + 0.9 + 0.5 с);
--   Combat — цикл стойки, шаг при беге, выпады и реакция на удар; Victory, Defeat, FallAsleep — свои клипы;
--   ToStand — обратно из стойки, пробуждение с конца (босс на крыше ложится); Return — шаг домой поверх стойки. Смена состояния: прошлое движение продолжается и гаснет за BLEND.
-- Выпад: клиент начинает замах заранее по плану атаки (атрибуты PlanKind/PlanAt/PlanSeq/PlanCancelAt, пишет сервер),
-- выпад, начатый по плану, идёт от времени плана (AttackPlanAt); без плана — сокращённый замах догоняет попадание.
-- Урон считает только сервер (BattleService, через HitDelay после выпада) — клип только показывает.
-- Свои таблицы скелета (босс 10 «Король-дракон»): rig.AttackClips — вид выпада → клип (иначе общая таблица Сфинкса),
-- rig.AttackDefault — клип выпада без своего вида (босс 5), rig.HeadParts — что вздрагивает при ударе поверх выпада,
-- rig.Turn — шаг на месте, пока модель поворачивается
-- (input.turnDir, turnT, turnWeight считает BossAnimController); у скелета без них всё как раньше.
-- rig.Idle (новый Сторожевой пёс, D142 п. 11) — случайные дела в стойке: какое и когда — только от часов сервера (Deed),
-- поэтому у всех игроков одно и то же; рядом с выпадом и на шагу дело плавно гаснет. На крыше дело называет вход:
-- input.deed = { name, t } или false — сейчас никакого (Shared/RoofBossLife); там же input.span — стык состояния, секунд.
-- Level(…, канал) — прочие каналы клипов (levels): пар из пасти и свет трещин нового Йети (D142 п. 18), показ — World/BossBreath.
-- rig.Blend (новый Дракон, D142 п. 18) — за сколько секунд набирают силу и гаснут шаг (Walk) и шаг на месте (Turn). rig.RoofClips —
-- клипы состояний, которые на крыше свои (input.roof, Shared/RoofBossLife). Клип с base — это клип base, в котором другие только части
-- parts. Каналы клипа: eyes — глаза (Eyes), glow — свет огня: грудь, горло, пасть (Fire).
-- Зависит от Config/Battle.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Battle = require(ReplicatedStorage.Shared.Config.Battle)

export type Clip = {
	name: string,
	duration: number,
	loop: boolean,
	fps: number,
	count: number,
	events: { [string]: number },
	frames: { { [string]: CFrame } },
	lead: number, -- от начала клипа до начала выпада в игре (AttackAt), секунд; у не-выпадов 0
	moved: { string }, -- части, у которых в клипе есть сдвиг; у остальных — только поворот
	levels: { [string]: { number } }?, -- прочие каналы: время, значение, … (Level) — пар из пасти, свет карт
	eyes: { number }?, -- канал глаз (rig.Eyes): время, значение, … — 0 закрыты, 1 открыты; нет — открыты весь клип
	glow: { number }?, -- свет огня (rig.Fire): время, грудь, горло, пасть, … — во сколько раз ярче своей карты
}

type Pose = { [string]: CFrame }

local LEAD_EVENT = "начало выпада в игре (AttackAt)"
-- Вид выпада на сервере (BattleService) → клип: каждый третий — «Хвост-кистень», остальные — «Тяжёлая лапа».
local ATTACK_CLIP = { bite = "heavy_paw", swipe = "tail_strike" }
local BLEND = 0.25 -- стык состояний: прошлое движение гаснет, новое набирает силу, секунд
local ATTACK_IN = 0.12 -- выпад входит из стойки или шага
local ATTACK_OUT = 0.15 -- и выходит обратно (клипы кончаются позой combat, стойка качается рядом)
local CATCH_UP = 0.15 -- выпад без плана: замах короче на столько и догоняет время попадания
local PLAN_MATCH = 0.2 -- выпад позже плана больше чем на столько — считается начатым без плана
local CANCEL_FADE = 0.3 -- отменённый замах гаснет за столько
local IDLE_FADE = 0.45 -- раскачка стойки гаснет перед выпадом и набирается после него: между выпадами — поза combat
local DEED_FADE = 0.3 -- случайное дело набирает силу из стойки и гаснет в неё
local HIT_IN, HIT_OUT = 0.06, 0.12
local HIT_ON_TOP = 0.8 -- сила реакции на удар поверх выпада или шага (только голова, морда, уши, платок)
local HEAD_PARTS = { "Head", "Jaw", "EyelidL", "EyelidR", "BrowL", "BrowR", "EarL", "EarR", "NemesL", "NemesR" }

-- Клип выпада вида kind у скелета rig (nil — такого выпада у скелета нет).
local function attackClipName(rig: any, kind: string?): string?
	if not kind then
		return nil
	end
	local map = rig.AttackClips or ATTACK_CLIP
	return map[kind]
end

local BossClips = {}

local decoded: { [any]: { [string]: Clip } } = {}
local poses: { [any]: { [string]: Pose } } = {}
local IDENTITY = CFrame.new()

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

-- Клип name скелета rig (данные разбираются в CFrame один раз).
function BossClips.Get(rig: any, name: string): Clip
	local byRig = decoded[rig]
	if not byRig then
		byRig = {}
		decoded[rig] = byRig
	end
	local clip = byRig[name]
	if clip then
		return clip
	end
	local data = rig.Clips.Load(name)
	assert(data and data.data, "Нет клипа " .. name)
	local moved = {}
	for _, part in data.moved do
		moved[part] = true
	end
	local base = data.base and BossClips.Get(rig, data.base) -- клип крыши: другие в нём только крылья
	assert(
		not base or base.count == data.frames,
		"Клип " .. name .. ": кадров не столько, сколько у base"
	)
	local d = data.data
	local frames = table.create(data.frames)
	local k = 1
	for f = 1, data.frames do
		local frame = if base then table.clone(base.frames[f]) else {}
		for _, part in data.parts or rig.Order do
			local qx, qy, qz, qw = d[k], d[k + 1], d[k + 2], d[k + 3]
			k += 4
			local n = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
			local x, y, z = 0, 0, 0
			if moved[part] then
				x, y, z = d[k], d[k + 1], d[k + 2]
				k += 3
			end
			frame[part] = CFrame.new(x, y, z, qx / n, qy / n, qz / n, qw / n)
		end
		frames[f] = frame
	end
	assert(k == #d + 1, "Клип " .. name .. ": данные не совпадают со скелетом")
	data.data = nil -- числа разобраны в CFrame: держать их ещё и массивом — вдвое больше памяти
	clip = {
		name = name,
		duration = data.duration,
		loop = data.loop,
		fps = data.fps,
		count = data.frames,
		events = data.events,
		frames = frames,
		moved = if base then base.moved else data.moved,
		lead = data.events[LEAD_EVENT] or 0,
		eyes = data.eyes,
		levels = data.levels,
		glow = data.glow,
	}
	byRig[name] = clip
	return clip
end

-- Ключевая поза скелета (формат Config/Boss<N>…Rig: {x, y, z, r00…r22}).
local function keyPose(rig: any, name: string): Pose
	local byRig = poses[rig]
	if not byRig then
		byRig = {}
		poses[rig] = byRig
	end
	local pose = byRig[name]
	if not pose then
		pose = {}
		for part, n in rig.Poses[name] do
			pose[part] = CFrame.new(n[1], n[2], n[3], n[4], n[5], n[6], n[7], n[8], n[9], n[10], n[11], n[12])
		end
		byRig[name] = pose
	end
	return pose
end

-- Поза клипа в момент t (циклы — по кругу, остальные — от первого до последнего кадра), между кадрами — Lerp.
function BossClips.At(rig: any, clip: Clip, t: number): Pose
	local n = clip.count
	local a, b, alpha
	if clip.loop then
		local f = (t % clip.duration) * clip.fps
		local i = math.floor(f)
		alpha = f - i
		a, b = clip.frames[i % n + 1], clip.frames[(i + 1) % n + 1]
	else
		local f = math.clamp(t, 0, clip.duration) * clip.fps
		local i = math.min(math.floor(f), n - 1)
		alpha = if i >= n - 1 then 0 else f - i
		a, b = clip.frames[i + 1], clip.frames[math.min(i + 2, n)]
	end
	local out = {}
	for _, part in rig.Order do
		out[part] = a[part]:Lerp(b[part], alpha)
	end
	return out
end

-- Два соседних кадра и доля между ними в момент t (как в At).
local function framesAt(clip: Clip, t: number): (Pose, Pose, number)
	local n = clip.count
	if clip.loop then
		local f = (t % clip.duration) * clip.fps
		local i = math.floor(f)
		return clip.frames[i % n + 1], clip.frames[(i + 1) % n + 1], f - i
	end
	local f = math.clamp(t, 0, clip.duration) * clip.fps
	local i = math.min(math.floor(f), n - 1)
	return clip.frames[i + 1], clip.frames[math.min(i + 2, n)], if i >= n - 1 then 0 else f - i
end

-- То же, что At, но в готовую таблицу out (без новых таблиц: так оживают десятки монстров D78 сразу).
function BossClips.AtInto(rig: any, clip: Clip, t: number, out: Pose): Pose
	local a, b, alpha = framesAt(clip, t)
	for _, part in rig.Order do
		out[part] = a[part]:Lerp(b[part], alpha)
	end
	return out
end

-- Подмешать позу клипа в момент t к позе out с долей w (0 — out без изменений, 1 — поза клипа).
function BossClips.BlendInto(rig: any, clip: Clip, t: number, w: number, out: Pose): Pose
	if w <= 0 then
		return out
	end
	local a, b, alpha = framesAt(clip, t)
	for _, part in rig.Order do
		local cf = a[part]:Lerp(b[part], alpha)
		local base = out[part]
		out[part] = if base and w < 1 then base:Lerp(cf, w) else cf
	end
	return out
end

-- Клип состояния: на крыше (input.roof) у скелета с rig.RoofClips — свой.
local function own(rig: any, input: any, name: string): Clip
	return BossClips.Get(rig, input.roof and rig.RoofClips and rig.RoofClips[name] or name)
end

local function play(rig: any, input: any, name: string, t: number): Pose
	return BossClips.At(rig, own(rig, input, name), t)
end

-- Часть part между a и b. Шестерня (rig.Teeth — градусов между зубьями) за дело делает несколько оборотов: коротким
-- путём она на половине круга перескочила бы в другую сторону, поэтому идёт к ближайшему зубу — круг через зуб тот же.
local function mix(rig: any, part: string, a: CFrame, b: CFrame, alpha: number): CFrame
	local tooth = rig.Teeth and rig.Teeth[part]
	if not tooth then
		return a:Lerp(b, alpha)
	end
	local way = a:Inverse() * b
	local axis, turn = way:ToAxisAngle()
	local step = math.rad(tooth)
	turn -= step * math.round(turn / step)
	if math.abs(turn) < 1e-4 then
		return a + (b.Position - a.Position) * alpha
	end
	return a * (CFrame.fromAxisAngle(axis, turn * alpha) + way.Position * alpha)
end

local function blend(rig: any, a: Pose, b: Pose, alpha: number): Pose
	if alpha <= 0 then
		return a
	elseif alpha >= 1 then
		return b
	end
	local out = {}
	for _, part in rig.Order do
		out[part] = mix(rig, part, a[part], b[part], alpha)
	end
	return out
end

-- Доля шага: 1 — идёт, 0 — стоит; после смены Moving — плавно за rig.Blend.Walk, без него — за полцикла шага.
local function walkWeight(rig: any, input: any): number
	local t = input.movingT
	if t == nil then
		return if input.moving then 1 else 0
	end
	local w = smooth(t / (if rig.Blend then rig.Blend.Walk else BossClips.Get(rig, "walk").duration / 2))
	return if input.moving then w else 1 - w
end

-- Последний начатый выпад: клип и время в нём (по плану — от времени плана; без плана — сокращённый замах догоняет
-- попадание) и сила входа; nil — выпадов не было.
local function lastAttack(rig: any, input: any): (Clip?, number, number)
	local kind, at = input.attackKind, input.attackT
	-- время сервера у клиента оценивается с погрешностью: выпад «из будущего» на доли секунды — уже начался
	if not kind or not at or at < -PLAN_MATCH then
		return nil, 0, 0
	end
	at = math.max(at, 0)
	local clip = BossClips.Get(
		rig,
		attackClipName(rig, kind) or rig.AttackDefault or (if rig.AttackClips then "claw_swipe" else "heavy_paw")
	)
	local lead = clip.lead
	local planT = input.attackPlanT
	if planT and planT - at <= PLAN_MATCH and planT - at >= -lead then
		local tau = lead + planT
		return clip, tau, smooth(tau / ATTACK_IN)
	end
	local hitDelay = Battle.HitDelay
	local tau = if at < hitDelay then lead - CATCH_UP + at * (1 + CATCH_UP / hitDelay) else lead + at
	-- rig.CatchUpIn (дракон, этап C.2): выпад без плана входит в силу до самого попадания, а не за ATTACK_IN —
	-- лапа не «выстреливает» из стойки в середину замаха; к попаданию поза та же (вес 1)
	return clip, tau, smooth(at / (rig.CatchUpIn or ATTACK_IN))
end

-- Следующий выпад по плану: клип, время в нём (минус — замах ещё впереди), сила и насколько он близко (1 — идёт
-- или вот-вот, 0 — далеко или отменён и погас); nil — плана нет.
local function nextAttack(rig: any, input: any): (Clip?, number, number, number)
	local pk, pt = input.planKind, input.planT
	if not pk or not pt or not attackClipName(rig, pk) then
		return nil, 0, 0, 0
	end
	if input.planSeq ~= nil and input.planSeq ~= (input.attackSeq or 0) + 1 then
		return nil, 0, 0, 0 -- этот план уже сыгран
	end
	local clip = BossClips.Get(rig, attackClipName(rig, pk) :: string)
	local tau = clip.lead + pt
	-- отменён (игрок ушёл из дальности, бой кончился) или выпад так и не пришёл: замах замирает и гаснет
	local cancelT = input.planCancelT
	if not cancelT and tau > clip.lead + PLAN_MATCH then
		cancelT = tau - (clip.lead + PLAN_MATCH)
	end
	if cancelT and cancelT >= 0 then
		local frozen = tau - cancelT
		if frozen < 0 then
			return nil, 0, 0, 0 -- отменили до начала замаха
		end
		local fade = 1 - smooth(cancelT / CANCEL_FADE)
		return clip, frozen, smooth(frozen / ATTACK_IN) * fade, fade
	end
	if tau < 0 then
		return clip, tau, 0, 1 - smooth(-tau / IDLE_FADE)
	end
	return clip, tau, smooth(tau / ATTACK_IN), 1
end

-- Выпад, который сейчас виден: клип, время в нём и сила (0 — нет выпада).
function BossClips.Attack(rig: any, input: any): (Clip?, number, number)
	local clip, tau, weight = nextAttack(rig, input)
	if clip and tau >= 0 and weight > 0 then
		return clip, tau, weight
	end
	clip, tau, weight = lastAttack(rig, input)
	if clip and tau < clip.duration then
		return clip, tau, weight * smooth((clip.duration - tau) / ATTACK_OUT)
	end
	return nil, 0, 0
end

-- Насколько далеко выпады (1 — давно не было и не скоро будет, 0 — идёт или рядом): сила раскачки стойки. Клипы
-- выпадов начинаются и кончаются позой combat — между ними стойка не раскачивается, хвост и голова не дёргаются.
function BossClips.Calm(rig: any, input: any): number
	local near = 0
	local clip, tau, weight = lastAttack(rig, input)
	if clip then
		-- выпад без плана входит в силу не сразу: стойка и начатое дело гаснут вместе с ним, а не за кадр
		near = if tau < clip.duration then weight else 1 - smooth((tau - clip.duration) / IDLE_FADE)
	end
	local _, _, _, soon = nextAttack(rig, input)
	return 1 - math.max(near, soon)
end

-- Поверх позы base — отклонение layer от ref у частей parts с силой w.
local function additive(rig: any, base: Pose, ref: Pose, layer: Pose, w: number, parts: { string }): Pose
	local out = table.clone(base)
	for _, part in parts do
		out[part] = base[part] * mix(rig, part, IDENTITY, ref[part]:Inverse() * layer[part], w)
	end
	return out
end

-- Доля 0…1 от целых чисел: одна и та же на всех устройствах.
local function roll(a: number, b: number): number
	local x = math.sin(a * 12.9898 + b * 78.233) * 43758.5453
	return x - math.floor(x)
end

-- Дело номер n из count: каждая связка из count дел — все по разу, подряд одно и то же не бывает.
local function pick(n: number, count: number): number
	local function order(pack: number): { number }
		local list = table.create(count, 0)
		for i = 1, count do
			list[i] = i
		end
		for i = count, 2, -1 do
			local j = 1 + math.floor(roll(pack % 100003, i) * i)
			list[i], list[j] = list[j], list[i]
		end
		return list
	end
	local pack = n // count
	local list = order(pack)
	if list[1] == order(pack - 1)[count] then
		list[1], list[2] = list[2], list[1]
	end
	return list[n % count + 1]
end

local function deedWeight(clip: Clip, t: number): number
	return smooth(t / DEED_FADE) * smooth((clip.duration - t) / DEED_FADE)
end

-- Случайное дело в стойке на часах сервера clock: клип, время в нём и сила; nil — сейчас просто стоит.
function BossClips.Deed(rig: any, clock: number): (Clip?, number, number)
	local idle = rig.Idle
	if not idle then
		return nil, 0, 0
	end
	local slot = math.floor(clock / idle.Every)
	local t = clock - slot * idle.Every - idle.Spread * roll(slot % 100003, 0)
	if t < 0 then
		return nil, 0, 0
	end
	local clip = BossClips.Get(rig, idle.Clips[pick(slot, #idle.Clips)])
	if t >= clip.duration then
		return nil, 0, 0
	end
	return clip, t, deedWeight(clip, t)
end

-- Дело сейчас: на крыше его называет вход, в бою — часы сервера.
local function deedNow(rig: any, input: any): (Clip?, number, number)
	if input.deed then
		local clip, t = BossClips.Get(rig, input.deed.name), input.deed.t
		return clip, t, deedWeight(clip, t)
	elseif input.deed == nil then
		return BossClips.Deed(rig, input.clock)
	end
	return nil, 0, 0
end

-- Стойка: цикл и поверх — случайное дело.
local function standing(rig: any, input: any): Pose
	local pose = play(rig, input, "combat_idle", input.t)
	local deed, t, w = deedNow(rig, input)
	return if deed and w > 0 then blend(rig, pose, BossClips.At(rig, deed, t), w) else pose
end

-- Бой: цикл стойки от начала боя, при беге — шаг, сверху выпады и реакция на удар.
local function fighting(rig: any, input: any): Pose
	local clip, tau, weight = BossClips.Attack(rig, input)
	local w = walkWeight(rig, input)
	local pose
	if clip and weight >= 1 and w <= 0 then
		pose = BossClips.At(rig, clip, tau) -- выпад в полную силу: стойка под ним не видна
	else
		local calm = BossClips.Calm(rig, input)
		local combat = keyPose(rig, "combat")
		if calm <= 0 then
			pose = combat
		elseif calm >= 1 then
			pose = standing(rig, input)
		else
			pose = additive(rig, combat, combat, standing(rig, input), calm, rig.Order)
		end
		if w > 0 then
			pose = blend(rig, pose, play(rig, input, "walk", input.clock), w)
		end
		-- поворот модели на месте (rig.Turn): шаги лап по пройденному углу — лапы не скользят
		local tw = input.turnWeight or 0
		if rig.Turn and tw > 0 and input.turnDir then
			local turn = BossClips.Get(rig, if input.turnDir > 0 then rig.Turn.Left else rig.Turn.Right)
			pose = blend(rig, pose, BossClips.At(rig, turn, input.turnT or 0), tw)
		end
		if clip and weight > 0 then
			pose = blend(rig, pose, BossClips.At(rig, clip, tau), weight)
		end
	end
	local ht = input.hitT
	local hit = BossClips.Get(rig, "hit")
	if ht and ht >= 0 and ht < hit.duration then
		local hw = smooth(ht / HIT_IN) * smooth((hit.duration - ht) / HIT_OUT)
		local reaction = BossClips.At(rig, hit, ht)
		local k = math.max(weight, w) -- сила выпада или шага: 0 — стойка, 1 — в полную силу
		if rig.Fade and k > 0 and k < 1 then
			-- дракон (этап C.2): выпад начался посреди реакции — тело выходит из неё по силе выпада, а не за кадр
			local headOnly = additive(rig, pose, hit.frames[1], reaction, hw * HIT_ON_TOP, rig.HeadParts or HEAD_PARTS)
			pose = blend(rig, blend(rig, pose, reaction, hw), headOnly, k)
		elseif k > 0 then
			-- выпад или шаг не ломаются: вздрагивают только голова, морда, уши и платок
			pose = additive(rig, pose, hit.frames[1], reaction, hw * HIT_ON_TOP, rig.HeadParts or HEAD_PARTS)
		else
			pose = blend(rig, pose, reaction, hw)
		end
	end
	return pose
end

-- Домой: шаг поверх стойки (победа и поражение кончаются позой stand).
local function returning(rig: any, input: any): Pose
	local w = walkWeight(rig, input)
	local stand = keyPose(rig, "stand")
	if w <= 0 then
		return stand
	end
	return blend(rig, stand, play(rig, input, "walk", input.clock), w)
end

-- Сон: цикл. Клип засыпания длиннее, чем даёт игра (новый Сфинкс, D142 п. 17: 2,4 с из 1,6), — его конец идёт уже во сне и
-- гаснет в цикл: тело оседает мягко, а бой и крыша живут по прежним часам. У клипов в 1,6 с ничего не меняется.
local function sleeping(rig: any, input: any): Pose
	local t = input.t
	local pose = play(rig, input, "sleep_idle", t)
	local clip = own(rig, input, "fall_asleep")
	local rest = clip.duration - Battle.Timeline.FallAsleep
	if rest <= 1e-3 or t >= rest then
		return pose
	end
	return blend(rig, BossClips.At(rig, clip, Battle.Timeline.FallAsleep + t), pose, smooth(t / rest))
end

-- Поза состояния без стыка с прошлым.
local function current(rig: any, input: any): Pose
	local tl = Battle.Timeline
	local state, t = input.state, input.t
	if state == "Sleep" then
		return sleeping(rig, input)
	elseif state == "Wake" then
		return play(rig, input, "wake", t)
	elseif state == "StandUp" then
		return play(rig, input, "wake", tl.Wake + t)
	elseif state == "ToCombat" then
		return play(rig, input, "wake", tl.Wake + tl.StandUp + t)
	elseif state == "ToStand" then
		return play(rig, input, "wake", tl.Wake + tl.StandUp + math.max(tl.ToCombat - t, 0))
	elseif state == "Combat" then
		return fighting(rig, input)
	elseif state == "Victory" then
		return play(rig, input, "victory", t)
	elseif state == "Defeat" then
		return play(rig, input, "defeat", t)
	elseif state == "Return" then
		return returning(rig, input)
	elseif state == "FallAsleep" then
		return play(rig, input, "fall_asleep", t)
	end
	return keyPose(rig, "stand")
end

-- Transform каждого сустава (формат BossAnim.Sample). Первые BLEND секунд нового состояния прошлое продолжается и
-- гаснет: выпад, начатый перед концом боя, доигрывает в победу или поражение без скачка; разбудили, пока засыпал, —
-- засыпание переходит в пробуждение дольше (за Timeline.Wake).
function BossClips.Sample(rig: any, input: any): Pose
	local pose = current(rig, input)
	local from, t = input.fromState, input.t
	if not from or from == input.state then
		return pose
	end
	local span = input.span or BLEND
	if from == "FallAsleep" and input.state == "Wake" then
		span = Battle.Timeline.Wake
	end
	if t >= span then
		return pose
	end
	local prev = table.clone(input)
	prev.state = from
	prev.t = (input.fromT or 0) + t
	prev.fromState = nil
	return blend(rig, current(rig, prev), pose, smooth(t / span))
end

-- Канал клипа keys (время, число, …) в момент t (как поза: циклы — по кругу, остальные — от первого до последнего кадра);
-- канала нет — none.
local function channel(clip: Clip, keys: { number }?, t: number, none: number): number
	if not keys then
		return none
	end
	t = if clip.loop then t % clip.duration else math.clamp(t, 0, clip.duration)
	if t <= keys[1] then
		return keys[2]
	end
	for i = 3, #keys, 2 do
		if t <= keys[i] then
			local t0, t1 = keys[i - 2], keys[i]
			local k = if t1 > t0 then (t - t0) / (t1 - t0) else 1
			return keys[i - 1] + (keys[i + 1] - keys[i - 1]) * k
		end
	end
	return keys[#keys]
end

local function eyesAt(clip: Clip, t: number): number
	return channel(clip, clip.eyes, t, 1)
end

-- Свет огня клипа в момент t: во сколько раз ярче своей карты горят грудь (X), горло (Y) и пасть (Z). Без канала — как карта.
local function glowAt(clip: Clip, t: number): Vector3
	local keys = clip.glow
	if not keys then
		return Vector3.one
	end
	t = if clip.loop then t % clip.duration else math.clamp(t, 0, clip.duration)
	local last = #keys - 3
	local function value(i: number): Vector3
		return Vector3.new(keys[i + 1], keys[i + 2], keys[i + 3])
	end
	for i = 5, last, 4 do
		if t <= keys[i] then
			local t0, t1 = keys[i - 4], keys[i]
			return value(i - 4):Lerp(value(i), if t1 > t0 then math.clamp((t - t0) / (t1 - t0), 0, 1) else 1)
		end
	end
	return value(last)
end

type Channel = {
	read: (Clip, number) -> any, -- значение клипа в момент t
	rest: (any) -> any, -- поза combat, к ней стойка гаснет рядом с выпадом (скелет)
	hit: (any, any, number) -> any, -- реакция на удар: что было, значение её клипа, её сила
}

local EYES: Channel = {
	read = eyesAt,
	rest = function()
		return 1
	end,
	hit = function(v, now)
		return math.min(v, now) -- прищур от удара — и поверх выпада
	end,
}
local FIRE: Channel = {
	read = glowAt,
	rest = function(rig)
		return glowAt(BossClips.Get(rig, "combat_idle"), 0)
	end,
	hit = function(v, now, w)
		return v + (v:Max(now) - v) * w -- удар только добавляет света: залп и укус он не гасит
	end,
}

-- Канал клипов без стыка с прошлым состоянием: какой клип и когда — как у позы (current).
local function channelNow(rig: any, input: any, kind: Channel): any
	local tl = Battle.Timeline
	local state, t = input.state, input.t
	local function at(name: string, time: number): any
		return kind.read(own(rig, input, name), time)
	end
	if state == "Sleep" then
		return at("sleep_idle", t)
	elseif state == "Wake" then
		return at("wake", t)
	elseif state == "StandUp" then
		return at("wake", tl.Wake + t)
	elseif state == "ToCombat" then
		return at("wake", tl.Wake + tl.StandUp + t)
	elseif state == "ToStand" then
		return at("wake", tl.Wake + tl.StandUp + math.max(tl.ToCombat - t, 0))
	elseif state == "Combat" then
		-- как fighting(): стойка и её дело гаснут рядом с выпадом (раскачка Calm), во время выпада — его клип
		local clip, tau, weight = BossClips.Attack(rig, input)
		local rest, v = kind.rest(rig), at("combat_idle", t)
		local deed, dt, w = deedNow(rig, input)
		if deed and w > 0 then
			v += (kind.read(deed, dt) - v) * w
		end
		v = rest + (v - rest) * BossClips.Calm(rig, input)
		if clip and weight > 0 then
			v += (kind.read(clip, tau) - v) * weight
		end
		local ht = input.hitT
		local hit = BossClips.Get(rig, "hit")
		if ht and ht >= 0 and ht < hit.duration then
			v = kind.hit(v, kind.read(hit, ht), smooth(ht / HIT_IN) * smooth((hit.duration - ht) / HIT_OUT))
		end
		return v
	elseif state == "Victory" then
		return at("victory", t)
	elseif state == "Defeat" then
		return at("defeat", t)
	elseif state == "FallAsleep" then
		return at("fall_asleep", t)
	end
	return kind.rest(rig)
end

-- Канал со стыком состояний — как у позы (BossClips.Sample).
local function channelAt(rig: any, input: any, kind: Channel): any
	local v = channelNow(rig, input, kind)
	local from, t = input.fromState, input.t
	if not from or from == input.state then
		return v
	end
	local span = input.span or BLEND
	if from == "FallAsleep" and input.state == "Wake" then
		span = Battle.Timeline.Wake
	end
	if t >= span then
		return v
	end
	local prev = table.clone(input)
	prev.state = from
	prev.t = (input.fromT or 0) + t
	prev.fromState = nil
	local p = channelNow(rig, prev, kind)
	return p + (v - p) * smooth(t / span)
end

-- Глаза (rig.Eyes): 0 — закрыты, 1 — открыты.
function BossClips.Eyes(rig: any, input: any): number
	return channelAt(rig, input, EYES)
end

-- Свет огня (rig.Fire): во сколько раз ярче своей карты горят грудь (X), горло (Y) и пасть (Z).
function BossClips.Fire(rig: any, input: any): Vector3
	return channelAt(rig, input, FIRE)
end

local function levelNow(rig: any, input: any, key: string, none: number): number
	local tl = Battle.Timeline
	local state, t = input.state, input.t
	local function of(clip: Clip, time: number): number
		return channel(clip, clip.levels and clip.levels[key], time, none)
	end
	local function at(name: string, time: number): number
		return of(BossClips.Get(rig, name), time)
	end
	if state == "Sleep" then
		return at("sleep_idle", t)
	elseif state == "Wake" then
		return at("wake", t)
	elseif state == "StandUp" then
		return at("wake", tl.Wake + t)
	elseif state == "ToCombat" then
		return at("wake", tl.Wake + tl.StandUp + t)
	elseif state == "ToStand" then
		return at("wake", tl.Wake + tl.StandUp + math.max(tl.ToCombat - t, 0))
	elseif state == "Combat" then
		-- как fighting(): стойка со случайным делом гаснет рядом с выпадом, поверх — шаг, выпад и удар по нему
		local v = at("combat_idle", t)
		local deed, dt, dw
		if input.deed then
			deed, dt = BossClips.Get(rig, input.deed.name), input.deed.t
			dw = deedWeight(deed, dt)
		elseif input.deed == nil then
			deed, dt, dw = BossClips.Deed(rig, input.clock)
		end
		if deed and dw > 0 then
			v += (of(deed, dt) - v) * dw
		end
		local rest = at("combat_idle", 0)
		v = rest + (v - rest) * BossClips.Calm(rig, input)
		v += (at("walk", input.clock) - v) * walkWeight(rig, input)
		local clip, tau, weight = BossClips.Attack(rig, input)
		if clip and weight > 0 then
			v += (of(clip, tau) - v) * weight
		end
		local ht = input.hitT
		local hit = BossClips.Get(rig, "hit")
		if ht and ht >= 0 and ht < hit.duration then
			v += (of(hit, ht) - v) * smooth(ht / HIT_IN) * smooth((hit.duration - ht) / HIT_OUT)
		end
		return v
	elseif state == "Victory" then
		return at("victory", t)
	elseif state == "Defeat" then
		return at("defeat", t)
	elseif state == "Return" then
		return at("walk", input.clock)
	elseif state == "FallAsleep" then
		return at("fall_asleep", t)
	end
	return at("combat_idle", 0)
end

-- Канал клипов key (levels: пар из пасти, свет карт — Boss5Yeti2Clips) в нынешнем состоянии; у клипа его нет — none. Стык
-- состояний — как у позы (BossClips.Sample).
function BossClips.Level(rig: any, input: any, key: string, none: number): number
	local v = levelNow(rig, input, key, none)
	local from, t = input.fromState, input.t
	if not from or from == input.state then
		return v
	end
	local span = if from == "FallAsleep" and input.state == "Wake" then Battle.Timeline.Wake else input.span or BLEND
	if t >= span then
		return v
	end
	local prev = table.clone(input)
	prev.state = from
	prev.t = (input.fromT or 0) + t
	prev.fromState = nil
	local p = levelNow(rig, prev, key, none)
	return p + (v - p) * smooth(t / span)
end

BossClips.AttackClip = ATTACK_CLIP
BossClips.LeadEvent = LEAD_EVENT

return BossClips
