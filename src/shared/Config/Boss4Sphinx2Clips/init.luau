-- Клипы босса 4 «Сфинкс-лежебока» (новая модель, D142 п. 17): имя → данные клипа (модуль загружается при первом обращении).
-- Сгенерировано scripts/bosses2/sphinx_game.py — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.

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
	heavy_paw = function()
		return require(script.HeavyPaw)
	end,
	tail_strike = function()
		return require(script.TailStrike)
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
	idle_yawn = function()
		return require(script.IdleYawn)
	end,
	idle_stretch = function()
		return require(script.IdleStretch)
	end,
	idle_wings = function()
		return require(script.IdleWings)
	end,
	idle_tail = function()
		return require(script.IdleTail)
	end,
	roof_wings = function()
		return require(script.RoofWings)
	end,
}

local Clips = {}

Clips.Names = { "sleep_idle", "wake", "combat_idle", "walk", "heavy_paw", "tail_strike", "hit", "victory", "defeat", "fall_asleep", "idle_yawn", "idle_stretch", "idle_wings", "idle_tail", "roof_wings" }

-- Данные клипа name (nil — такого клипа нет).
function Clips.Load(name: string): any
	local load = loaders[name]
	return if load then load() else nil
end

return Clips
