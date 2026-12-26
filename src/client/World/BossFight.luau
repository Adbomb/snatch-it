--!strict
-- Бой с Junkyard Dog (D139, docs/BOSS_FIGHT_PLAN.md) — второй акт показа вместо «Грозы босса». Играть ли его, решает сервер.
-- Пока пусто: Begin отвечает false, и идёт прежний второй акт.

local BossFight = {}

function BossFight.Preload() end

function BossFight.Begin(_api: any): boolean
	return false
end

function BossFight.Step(_s: any, _dt: number): boolean
	return true
end

function BossFight.Clear() end

return BossFight
