-- Клипы босса 1 «Сторожевой пёс» (новая модель, D142): имя → данные клипа (модуль загружается при первом обращении).
-- Сгенерировано scripts/bosses2/fist_clips.py — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.

local loaders = {
	sleep_idle = function()
		return require(script.SleepIdle)
	end,
	wake = function()
		return require(script.Wake)
	end,
	combat_idle = function()
		return require(script.CombatIdle)
	end,
	walk = function()
		return require(script.Walk)
	end,
	slam = function()
		return require(script.Slam)
	end,
	swipe = function()
		return require(script.Swipe)
	end,
	hit = function()
		return require(script.Hit)
	end,
	victory = function()
		return require(script.Victory)
	end,
	defeat = function()
		return require(script.Defeat)
	end,
	fall_asleep = function()
		return require(script.FallAsleep)
	end,
}

local Clips = {}

Clips.Names = { "sleep_idle", "wake", "combat_idle", "walk", "slam", "swipe", "hit", "victory", "defeat", "fall_asleep" }

-- Данные клипа name (nil — такого клипа нет).
function Clips.Load(name: string): any
	local load = loaders[name]
	return if load then load() else nil
end

return Clips
