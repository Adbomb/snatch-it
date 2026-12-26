-- «Эпичность» экрана сцены поимки D79 по ступени (план docs/CAPTURE_SCENE_PLAN.md §1 п. 3, числа — §3.3) — одно место
-- для всего, что сцена делает с экраном:
--   * свой ColorCorrectionEffect «CaptureGrade» (зонный свет ZoneAtmosphereController не трогает): насыщенность,
--     контраст, доля цвета ступени и яркость — CaptureVfx.Grade[ступень] × тон 0…1 (Tone; тон — не раньше 40 % бега);
--   * края экрана цвета ступени (ThrowHud.Vignette, UITokens.Throw.VignetteTier / VignetteTint), у эпичной — пульс
--     ± VignettePulse в такт шагам (Footstep — от CapturePov);
--   * лучи за монстром (Rays → CaptureEpic.Spotlights): число и вращение — по ступени;
--   * вспышки по плану ступени (Flash(метка) → Grade[ступень].Flashes) с бюджетом: не больше FlashPerSecond в любую
--     секунду, полноэкранная — не чаще FlashFullEvery; что не в плане или сверх бюджета — импульс яркости < 10 %;
--   * тряска по «травме» (Trauma на ударах; сдвиг и поворот ∝ травма², спад CaptureVfx.Shake.Decay в секунду) —
--     ShakeCFrame поверх камеры;
--   * часы сцены: замедление Slow(множитель, с) и остановка кадра Freeze(с) — TimeScale(dt) отдаёт шаг сцены;
--     Mark(метка) ставит замедление ступени (Throw.Show.Scene.Tiers[*].Slow) и остановку кадра на щелчке (HitStop);
--   * свой вид второго акта (Begin, look — запись CaptureVfx.Grade, напр. BossStorm, D138) при той же ступени и разрешение
--     на вспышку без цветной накладки — Allow (молния, рисованный удар): тот же журнал и бюджет;
--   * настройки игрока «меньше вспышек» и «меньше тряски» (CaptureVfx.Comfort, SetComfort; LessFlashes и ShakeScale —
--     для эффектов мимо Grade: кадр-удар, толчки пружины камеры).
-- Без Begin (прежний показ, Throw.Show.Scene.Pov = false) — прежнее «настроение» Mood (бывший setMood ThrowController)
-- и прежние вспышки ThrowHud.Flash. Только показ у бросающего: ничего не решает и не шлёт серверу.
-- Зависит от UI/ThrowHud, World/CaptureEpic, Config/CaptureVfx, Config/Throw, Config/UITokens.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config")
local Throw = require(Config:WaitForChild("Throw"))
local UITokens = require(Config:WaitForChild("UITokens"))
local Vfx = require(Config:WaitForChild("CaptureVfx"))

local Client = script.Parent.Parent
local CaptureEpic = require(Client:WaitForChild("World"):WaitForChild("CaptureEpic"))
local ThrowHud = require(Client:WaitForChild("UI"):WaitForChild("ThrowHud"))

local T = UITokens.Throw
local Scene = Throw.Show.Scene
local SHAKE = Vfx.Shake
local WHITE = Color3.new(1, 1, 1)
local BLACK = Color3.new(0, 0, 0)

local CaptureGrade = {}

-- Журнал вспышек сцены (бюджет): времена вспышек за последнюю секунду и время последней полноэкранной.
export type FlashLog = { times: { number }, fullAt: number }

local state = {
	tier = nil :: string?, -- nil — сцена D79 не начата (прежний показ)
	look = nil :: string?, -- запись CaptureVfx.Grade вместо записи ступени (D138)
	edges = nil :: { color: Color3, alpha: number }?, -- свои края экрана (бой D139); nil — края ступени
	color = WHITE, -- цвет ступени (CaptureScene.Signal)
	tone = 0,
	flicker = 0, -- мигание света второго акта (прибавка яркости)
	pulse = 0, -- импульс яркости сейчас
	pulseRate = 0,
	trauma = 0,
	now = 0, -- часы настоящего времени (TimeScale), с
	slowUntil = 0,
	slowScale = 1,
	freezeUntil = 0,
	stepAt = -math.huge, -- последний шаг монстра (пульс краёв)
	log = { times = {}, fullAt = -math.huge } :: FlashLog,
	pending = {} :: { { at: number, flash: any } }, -- вспышки плана с dt после метки
	effect = nil :: ColorCorrectionEffect?,
	legacy = nil :: ColorCorrectionEffect?, -- «настроение» прежнего показа (ThrowMood)
	lessFlashes = Vfx.Comfort.LessFlashes,
	lessShake = Vfx.Comfort.LessShake,
}

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end

local function grade(): any
	return Vfx.Grade[state.look or state.tier or "Common"] or Vfx.Grade.Common
end

-- ── бюджет вспышек (чистая логика: проверка — scripts/lune/check_capture_scene.luau) ───────────────────────────────
function CaptureGrade.NewLog(): FlashLog
	return { times = {}, fullAt = -math.huge }
end

-- Что показать вместо вспышки в момент now (с) по журналу log: "full" — полноэкранная (по плану full и прошло не меньше
-- FlashFullEvery с прошлой полноэкранной), "edge" — по краям экрана, "pulse" — только импульс яркости (за последнюю
-- секунду уже FlashPerSecond вспышек или включено «меньше вспышек»). Журнал пополняется здесь же.
function CaptureGrade.Admit(log: FlashLog, now: number, full: boolean, less: boolean?): string
	if less then
		return "pulse"
	end
	local recent = 0
	for i = #log.times, 1, -1 do
		if now - log.times[i] < 1 then
			recent += 1
		else
			table.remove(log.times, i)
		end
	end
	if recent >= T.FlashPerSecond then
		return "pulse"
	end
	table.insert(log.times, now)
	if full and now - log.fullAt >= T.FlashFullEvery then
		log.fullAt = now
		return "full"
	end
	return "edge"
end

-- Сила тряски при травме trauma: доля 0…1 от наибольших сдвига и поворота (травма², с «меньше тряски» — × ShakeScale
-- уже при добавлении травмы).
function CaptureGrade.ShakeAmount(trauma: number): number
	local k = math.clamp(trauma, 0, 1)
	return k * k
end

-- ── начало и конец ──────────────────────────────────────────────────────────────────────────────────────────────────
-- Сцена D79 началась (удар Ловибума) или второй акт (tier = "Boss"): ступень и её цвет; тон — с нуля. Журнал вспышек
-- не сбрасывается — бюджет общий на весь показ. ColorCorrectionEffect появляется в Update, когда есть что показать.
-- look — другая запись CaptureVfx.Grade для вида экрана (цвет — её Color); ступень остаётся tier.
function CaptureGrade.Begin(tier: string, color: Color3?, look: string?)
	state.tier = if Vfx.Grade[tier] then tier else "Common"
	state.look = if look and Vfx.Grade[look] then look else nil
	local own = grade().Color
	state.color = if own then Color3.fromHex(own) else color or WHITE
	state.edges = nil
	state.tone = 0
	state.flicker = 0
end

-- Идёт ли сцена D79 (после Begin, до Clear).
function CaptureGrade.Active(): boolean
	return state.tier ~= nil
end

function CaptureGrade.Tier(): string?
	return state.tier
end

-- Конец показа (и CharacterAdded): эффекты сняты, края чистые, часы идут обычно.
function CaptureGrade.Clear()
	if state.effect then
		state.effect:Destroy()
		state.effect = nil
	end
	if state.legacy then
		state.legacy:Destroy()
		state.legacy = nil
	end
	state.tier, state.look, state.edges = nil, nil, nil
	state.tone, state.flicker, state.pulse, state.trauma = 0, 0, 0, 0
	state.slowUntil, state.freezeUntil, state.slowScale = 0, 0, 1
	state.stepAt = -math.huge
	state.log = CaptureGrade.NewLog()
	table.clear(state.pending)
	ThrowHud.Vignette(0)
end

-- Настройки игрока (по умолчанию — CaptureVfx.Comfort): вспышки → импульс яркости; травма × ShakeScale.
function CaptureGrade.SetComfort(lessFlashes: boolean?, lessShake: boolean?)
	state.lessFlashes = lessFlashes == true
	state.lessShake = lessShake == true
end

-- Включено ли «меньше вспышек» в сцене D79 (без сцены — false: прежний показ как был). Кадр-удар (тёмный контрастный
-- кадр захлопа) — тоже вспышка: при true его нет.
function CaptureGrade.LessFlashes(): boolean
	return state.tier ~= nil and state.lessFlashes
end

-- Множитель толчков камеры мимо травмы (пружина позы сопротивления, отскок): в сцене D79 с «меньше тряски» —
-- Comfort.ShakeScale, иначе 1.
function CaptureGrade.ShakeScale(): number
	return if state.tier ~= nil and state.lessShake then Vfx.Comfort.ShakeScale else 1
end

-- ── тон и края ──────────────────────────────────────────────────────────────────────────────────────────────────────
-- Тон экрана ступени 0…1 (держится, пока не задан другой).
function CaptureGrade.Tone(k: number)
	state.tone = math.clamp(k, 0, 1)
end

-- Прежнее «настроение» (setMood): сцена темнеет и насыщается, края затемняются; k 0…1, flicker — прибавка яркости
-- (мигание света босса), tint — цвет (второй акт). В сцене D79 — тон ступени и мигание.
function CaptureGrade.Mood(k: number, flicker: number?, tint: Color3?)
	if state.tier then
		state.tone = math.clamp(k, 0, 1)
		state.flicker = flicker or 0
		return
	end
	local amount = math.clamp(k, 0, 1)
	if amount <= 0 then
		if state.legacy then
			state.legacy:Destroy()
			state.legacy = nil
		end
		ThrowHud.Vignette(0)
		return
	end
	local effect = state.legacy
	if not effect then
		effect = Instance.new("ColorCorrectionEffect")
		effect.Name = "ThrowMood"
		effect.Parent = Lighting
		state.legacy = effect
	end
	local P = Vfx.Mood
	local e = effect :: ColorCorrectionEffect
	e.Brightness = (if tint then P.TintBrightness else P.Brightness) * amount + (flicker or 0)
	e.Contrast = P.Contrast * amount
	e.Saturation = (if tint then P.TintSaturation else P.Saturation) * amount
	e.TintColor = if tint then WHITE:Lerp(tint, P.Tint * amount) else WHITE
	ThrowHud.Vignette(amount)
end

-- Свои края экрана (бой D139): цвет и доля, каждый кадр; nil — снова края ступени. Звать после Begin.
function CaptureGrade.Edges(color: Color3?, alpha: number?)
	state.edges = if color then { color = color, alpha = alpha or 0 } else nil
end

-- Шаг монстра (бег глазами и добегание): пульс краёв эпичной ступени в такт.
function CaptureGrade.Footstep()
	state.stepAt = state.now
end

-- ── вспышки ─────────────────────────────────────────────────────────────────────────────────────────────────────────
local function pulse()
	local g = grade()
	local amount = if g.Pulse > 0 then g.Pulse else Vfx.Comfort.FlashPulse
	if amount > state.pulse then
		state.pulse = amount
		state.pulseRate = amount / T.FlashMax
	end
end

local function fire(flash: any)
	local verdict = CaptureGrade.Admit(state.log, state.now, flash.full == true, state.lessFlashes)
	if verdict == "pulse" then
		pulse()
	else
		ThrowHud.Flash(flash.alpha, T.FlashMax, state.color, verdict == "edge")
	end
end

-- Можно ли сейчас вспышка, которую сцена рисует сама (скачок света мира, рисованный удар), full — на весь экран: тот же
-- журнал и бюджет, что у остальных. true — вспышка записана в журнал; «меньше вспышек» — всегда false.
function CaptureGrade.Allow(full: boolean?): boolean
	if full and state.now - state.log.fullAt < T.FlashFullEvery then
		return false
	end
	return CaptureGrade.Admit(state.log, state.now, full == true, state.lessFlashes) ~= "pulse"
end

-- Вспышка на метке kind. В сцене D79 — по плану ступени (Grade[*].Flashes; dt — позже метки), с бюджетом; метки нет в
-- плане — импульс яркости. Без сцены D79 — прежняя вспышка ThrowHud.Flash(alpha, seconds, color), если alpha задана.
function CaptureGrade.Flash(kind: string, alpha: number?, seconds: number?, color: Color3?)
	if not state.tier then
		if alpha then
			ThrowHud.Flash(alpha, seconds or T.FlashMax, color)
		end
		return
	end
	local planned = false
	for _, flash in grade().Flashes do
		if flash.at == kind then
			planned = true
			if (flash.dt or 0) > 0 then
				table.insert(state.pending, { at = state.now + flash.dt, flash = flash })
			else
				fire(flash)
			end
		end
	end
	if not planned then
		pulse()
	end
end

-- ── тряска ──────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Удар: травма + add (по умолчанию — травма ступени Grade[*].Trauma), не больше 1. Без сцены D79 — ничего.
function CaptureGrade.Trauma(add: number?)
	if not state.tier then
		return
	end
	local amount = add or grade().Trauma
	if state.lessShake then
		amount *= Vfx.Comfort.ShakeScale
	end
	state.trauma = math.min(1, state.trauma + amount)
end

-- Поворот и сдвиг поверх камеры (в её осях) по текущей травме; плавный шум, не дрожь кадра.
function CaptureGrade.ShakeCFrame(): CFrame
	local k = CaptureGrade.ShakeAmount(state.trauma)
	if k <= 0 then
		return CFrame.identity
	end
	local t = state.now * SHAKE.Rate
	local function n(seed: number): number
		return math.clamp(math.noise(seed, t) * 2, -1, 1)
	end
	local angle = math.rad(SHAKE.MaxAngle) * k
	local shift = SHAKE.MaxShift * k
	return CFrame.new(n(4.1) * shift, n(5.3) * shift, n(6.7) * shift)
		* CFrame.Angles(n(1.3) * angle, n(2.9) * angle, n(3.7) * angle)
end

-- ── часы сцены ──────────────────────────────────────────────────────────────────────────────────────────────────────
-- Замедление: scale × скорость сцены на time секунд настоящего времени.
function CaptureGrade.Slow(scale: number, time: number)
	state.slowScale = math.clamp(scale, 0, 1)
	state.slowUntil = state.now + time
end

-- Остановка кадра (hit-stop) на time секунд: сцена стоит, тряска и интерфейс идут.
function CaptureGrade.Freeze(time: number)
	state.freezeUntil = math.max(state.freezeUntil, state.now + time)
end

-- Метка сцены: замедление ступени на своей метке (Tiers[*].Slow.At) и остановка кадра на щелчке (Tiers[*].HitStop).
function CaptureGrade.Mark(mark: string)
	local tier = state.tier and Scene.Tiers[state.tier]
	if not tier then
		return
	end
	if tier.Slow and tier.Slow.At == mark then
		CaptureGrade.Slow(grade().SlowScale, tier.Slow.Time)
	end
	if mark == "Click" and tier.HitStop then
		CaptureGrade.Freeze(tier.HitStop)
	end
end

-- Шаг сцены на этот кадр (раз в кадр, до сцены): часы идут на dt; в остановке кадра — 0, в замедлении — × scale.
function CaptureGrade.TimeScale(dt: number): number
	state.now += dt
	if state.now < state.freezeUntil then
		return 0
	elseif state.now < state.slowUntil then
		return dt * state.slowScale
	end
	return dt
end

-- ── лучи ────────────────────────────────────────────────────────────────────────────────────────────────────────────
-- Лучи-прожекторы за монстром: в сцене D79 — число и вращение ступени (0 — без лучей, nil), иначе count штук без
-- вращения (прежний показ). Шаг эффекта — в список fx вызывающего.
function CaptureGrade.Rays(
	parent: Instance,
	base: Vector3,
	away: Vector3,
	color: Color3,
	height: number,
	seconds: number,
	count: number
): ((number) -> boolean)?
	local spots, spin = count, 0
	if state.tier then
		local g = grade()
		spots, spin = g.Spots, g.Spin
	end
	if spots <= 0 then
		return nil
	end
	return CaptureEpic.Spotlights(parent, base, away, color, spots, height, seconds, spin)
end

-- ── каждый кадр ─────────────────────────────────────────────────────────────────────────────────────────────────────
-- После шага сцены (dt — настоящее время): отложенные вспышки, спад травмы и импульса, ColorCorrection и края.
function CaptureGrade.Update(dt: number)
	for i = #state.pending, 1, -1 do
		local job = state.pending[i]
		if state.now >= job.at then
			table.remove(state.pending, i)
			if state.tier then
				fire(job.flash)
			end
		end
	end
	state.trauma = math.max(0, state.trauma - SHAKE.Decay * dt)
	state.pulse = math.max(0, state.pulse - state.pulseRate * dt)
	local tier = state.tier
	if not tier then
		return
	end
	local effect = state.effect
	if not effect then
		-- свой экземпляр — только когда есть что показать (тон, импульс, мигание)
		if state.tone <= 0 and state.pulse <= 0 and state.flicker == 0 then
			return
		end
		local made = Instance.new("ColorCorrectionEffect")
		made.Name = "CaptureGrade"
		made.Parent = Lighting
		state.effect = made
		effect = made
	end
	local g = grade()
	local k = state.tone
	effect.Saturation = g.Saturation * k
	effect.Contrast = g.Contrast * k
	effect.TintColor = WHITE:Lerp(state.color, g.Tint * k)
	effect.Brightness = g.Brightness * k + state.flicker + state.pulse
	-- края: доля ступени, у эпичной — пульс в такт шагам (с шага +, к середине шага −, без шагов — гаснет)
	local edge = g.Edge or T.VignetteTier[tier] or T.VignetteTier.Common
	local beat = T.VignettePulse[tier] or 0
	if beat > 0 then
		local x = (state.now - state.stepAt) * Scene.Eyes.Steps
		local fade = T.VignettePulseFade
		local alive = 1 - smooth((x - 1) / fade)
		edge += beat * math.cos(2 * math.pi * math.min(x, 1 + fade)) * alive
	end
	local own = state.edges
	if own then
		ThrowHud.Vignette(1, own.color, own.alpha)
	else
		ThrowHud.Vignette(k, BLACK:Lerp(state.color, T.VignetteTint), edge)
	end
end

return CaptureGrade
