--!strict
-- Правила грозы на весь сервер (D140): по секунде грозы t — сколько неба, дождя и воронки, какие вспышки, какая громкость у
-- бросившего. Чистые функции — проверяет scripts/lune/check_boss_fight.luau. Числа — Config/BossStorm.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Cfg = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("BossStorm"))

local BossStormRules = {}

local FALL = 5.5 -- вспышка гаснет, 1/с
local FLICKER = { 0.16, 0.55, 7 } -- тучи мигают второй раз: через сколько с, сила, спад

local function ramp(t: number, a: number, b: number): number
	local u = math.clamp((t - a) / (b - a), 0, 1)
	return u * u * (3 - 2 * u)
end

local function span(t: number, from: { number }, till: { number }): number
	return ramp(t, from[1], from[2]) * (1 - ramp(t, till[1], till[2]))
end

-- Доля неба грозы.
function BossStormRules.Sky(t: number): number
	return span(t, { 0, Cfg.Dark }, Cfg.Clear)
end

function BossStormRules.Rain(t: number): number
	return span(t, Cfg.Rain.From, Cfg.Rain.Till)
end

function BossStormRules.Vortex(t: number): number
	return span(t, Cfg.Vortex.From, Cfg.Vortex.Till)
end

-- Доля неба грозы в конце показа у бросившего: остальное — небо боя.
function BossStormRules.Entry(t: number): number
	return ramp(t, Cfg.HandOver[1], Cfg.HandOver[2])
end

-- Сколько осталось от грозы, которую прервали в миг cut (nil — не прерывали).
function BossStormRules.Left(now: number, cut: number?): number
	return if cut then 1 - ramp(now, cut, cut + Cfg.Cut) else 1
end

-- Когда прервать грозу у бросившего: не раньше конца его показа. cut — когда прервал сервер; mine — сервер ведёт его грозу
-- (нет — началась в подготовку к Судной ночи: уходит сразу после показа).
function BossStormRules.OwnCut(cut: number?, mine: boolean, shown: number): number?
	if mine and not cut then
		return nil
	end
	return math.max(cut or shown, shown)
end

-- Молния, что бьёт в отрезке (was, t]; nil — нет.
function BossStormRules.Strike(was: number, t: number): any
	for _, bolt in Cfg.Lightning do
		if bolt.t > was and bolt.t <= t then
			return bolt
		end
	end
	return nil
end

-- Свет молний: на всё небо (только сильные, один раз без повтора) и в тучах.
function BossStormRules.Flash(t: number): (number, number, any)
	local whole, clouds, last = 0, 0, nil
	for _, bolt in Cfg.Lightning do
		local d = t - bolt.t
		if d >= 0 and d < 1.2 then
			local k = bolt.power * math.exp(-d * FALL)
			if bolt.power >= Cfg.Full then
				whole = math.max(whole, k)
			end
			clouds = math.max(
				clouds,
				k,
				if d > FLICKER[1] then bolt.power * FLICKER[2] * math.exp(-(d - FLICKER[1]) * FLICKER[3]) else 0
			)
			last = bolt
		end
	end
	return whole, clouds, last
end

-- Дальше какого расхождения (с) музыку грозы перескакивать; since — сколько секунд она уже звучит.
function BossStormRules.Far(since: number): number
	return if since < Cfg.Sync.Settle then Cfg.Sync.Near else Cfg.Sync.Far
end

-- Музыка ушла от часов на off с: true — перескочить (дальше far), иначе скорость — чуть быстрее или медленнее, на слух не
-- заметно; ближе tight — обычная.
function BossStormRules.Hold(off: number, tight: number, far: number): (boolean, number)
	if math.abs(off) > far then
		return true, 1
	end
	return false, if math.abs(off) > tight then 1 - math.clamp(off * 0.8, -0.02, 0.02) else 1
end

-- Громкость грозы у бросившего в секунду его боя t: до удара в крышу — 0, потом громкость боя loud, потом общая common.
function BossStormRules.OwnVolume(t: number, loud: number, common: number): number
	local d = t - Cfg.Roof
	if d <= 0 then
		return 0
	elseif d < Cfg.Rise then
		return loud * d / Cfg.Rise
	end
	local k = math.clamp((d - Cfg.Rise) / Cfg.Fall, 0, 1)
	return loud + (common - loud) * k
end

return BossStormRules
