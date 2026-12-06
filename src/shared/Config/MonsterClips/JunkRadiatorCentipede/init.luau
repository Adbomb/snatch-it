-- Клипы монстра JunkRadiatorCentipede (D78): имя → данные клипа (модуль загружается при первом обращении). Сгенерировано
-- scripts/monster_clips_to_luau.py — руками не править. Проигрыватель — Shared/BossClips (через CreatureAnim).
-- Ни от чего не зависит.

local loaders = {
	idle = function()
		return require(script.Idle)
	end,
	run = function()
		return require(script.Run)
	end,
	walk = function()
		return require(script.Walk)
	end,
	struggle = function()
		return require(script.Struggle)
	end,
}

local Clips = {}

Clips.Names = { "idle", "run", "walk", "struggle" }

-- Данные клипа name (nil — такого клипа нет).
function Clips.Load(name: string): any
	local load = loaders[name]
	return if load then load() else nil
end

return Clips
