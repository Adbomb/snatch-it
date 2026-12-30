-- Клипы босса 2 «Барахольщик» (новая модель, D142 п. 15): имя → данные клипа (модуль загружается при первом обращении).
-- Сгенерировано scripts/bosses2/brute_game.py — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.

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
	hook = function()
		return require(script.Hook)
	end,
	slam = function()
		return require(script.Slam)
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
	idle_heave = function()
		return require(script.IdleHeave)
	end,
	idle_sly = function()
		return require(script.IdleSly)
	end,
	idle_knock = function()
		return require(script.IdleKnock)
	end,
	idle_sigh = function()
		return require(script.IdleSigh)
	end,
}

local Clips = {}

Clips.Names = { "sleep_idle", "wake", "combat_idle", "walk", "hook", "slam", "hit", "victory", "defeat", "fall_asleep", "idle_heave", "idle_sly", "idle_knock", "idle_sigh" }

-- Данные клипа name (nil — такого клипа нет).
function Clips.Load(name: string): any
	local load = loaders[name]
	return if load then load() else nil
end

return Clips
