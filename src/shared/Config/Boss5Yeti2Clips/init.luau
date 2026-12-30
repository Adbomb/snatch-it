-- Клипы босса 5 «Йети» (новая модель, D142 п. 18): имя → данные клипа (модуль загружается при первом обращении).
-- Сгенерировано scripts/bosses2/yeti_game.py — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.

local loaders = {
	combat_idle = function()
		return require(script.CombatIdle)
	end,
	sleep_idle = function()
		return require(script.SleepIdle)
	end,
	idle_frost = function()
		return require(script.IdleFrost)
	end,
	idle_chest = function()
		return require(script.IdleChest)
	end,
	idle_shake = function()
		return require(script.IdleShake)
	end,
	idle_scratch = function()
		return require(script.IdleScratch)
	end,
	walk = function()
		return require(script.Walk)
	end,
	smash = function()
		return require(script.Smash)
	end,
	ice_clap = function()
		return require(script.IceClap)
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
	wake = function()
		return require(script.Wake)
	end,
}

local Clips = {}

Clips.Names = { "combat_idle", "sleep_idle", "idle_frost", "idle_chest", "idle_shake", "idle_scratch", "walk", "smash", "ice_clap", "hit", "victory", "defeat", "fall_asleep", "wake" }

-- Данные клипа name (nil — такого клипа нет).
function Clips.Load(name: string): any
	local load = loaders[name]
	return if load then load() else nil
end

return Clips
