-- Клипы босса 3 «Крысиный король» (новая модель, D142 п. 18): имя → данные клипа (модуль загружается при первом обращении).
-- Сгенерировано scripts/bosses2/ratking_game.py — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.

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
	bite = function()
		return require(script.Bite)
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
	idle_sniff = function()
		return require(script.IdleSniff)
	end,
	idle_crown = function()
		return require(script.IdleCrown)
	end,
	idle_tap = function()
		return require(script.IdleTap)
	end,
	idle_cape = function()
		return require(script.IdleCape)
	end,
	roof_tap = function()
		return require(script.RoofTap)
	end,
}

local Clips = {}

Clips.Names = { "sleep_idle", "wake", "combat_idle", "walk", "bite", "slam", "hit", "victory", "defeat", "fall_asleep", "idle_sniff", "idle_crown", "idle_tap", "idle_cape", "roof_tap" }

-- Данные клипа name (nil — такого клипа нет).
function Clips.Load(name: string): any
	local load = loaders[name]
	return if load then load() else nil
end

return Clips
