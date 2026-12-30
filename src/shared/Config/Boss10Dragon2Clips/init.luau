-- Клипы босса 10 «Дракон» (новая модель, D142 п. 18): имя → данные клипа (модуль загружается при первом обращении).
-- Сгенерировано scripts/bosses2/dragon_game.py — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.

local loaders = {
	combat_idle = function()
		return require(script.CombatIdle)
	end,
	sleep_idle = function()
		return require(script.SleepIdle)
	end,
	idle_growl = function()
		return require(script.IdleGrowl)
	end,
	idle_wings = function()
		return require(script.IdleWings)
	end,
	idle_scrape = function()
		return require(script.IdleScrape)
	end,
	idle_tilt = function()
		return require(script.IdleTilt)
	end,
	walk = function()
		return require(script.Walk)
	end,
	turn_step_left = function()
		return require(script.TurnStepLeft)
	end,
	turn_step_right = function()
		return require(script.TurnStepRight)
	end,
	claw_swipe = function()
		return require(script.ClawSwipe)
	end,
	bite = function()
		return require(script.Bite)
	end,
	wing_buffet = function()
		return require(script.WingBuffet)
	end,
	tail_strike = function()
		return require(script.TailStrike)
	end,
	magic_volley = function()
		return require(script.MagicVolley)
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
	roof_combat_idle = function()
		return require(script.RoofCombatIdle)
	end,
	roof_wake = function()
		return require(script.RoofWake)
	end,
	roof_fall_asleep = function()
		return require(script.RoofFallAsleep)
	end,
	roof_victory = function()
		return require(script.RoofVictory)
	end,
	roof_idle_growl = function()
		return require(script.RoofIdleGrowl)
	end,
	roof_idle_wings = function()
		return require(script.RoofIdleWings)
	end,
	roof_idle_scrape = function()
		return require(script.RoofIdleScrape)
	end,
	roof_idle_tilt = function()
		return require(script.RoofIdleTilt)
	end,
}

local Clips = {}

Clips.Names = { "combat_idle", "sleep_idle", "idle_growl", "idle_wings", "idle_scrape", "idle_tilt", "walk", "turn_step_left", "turn_step_right", "claw_swipe", "bite", "wing_buffet", "tail_strike", "magic_volley", "hit", "victory", "defeat", "fall_asleep", "wake", "roof_combat_idle", "roof_wake", "roof_fall_asleep", "roof_victory", "roof_idle_growl", "roof_idle_wings", "roof_idle_scrape", "roof_idle_tilt" }

-- Данные клипа name (nil — такого клипа нет).
function Clips.Load(name: string): any
	local load = loaders[name]
	return if load then load() else nil
end

return Clips
