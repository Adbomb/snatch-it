-- Тихая ночь (D126 п. 12, D129): грабить некого — вместо подготовки идёт день, вместо Судной ночи — лунная. Чистые
-- правила: когда решать (Due — один раз, до подготовки) и тихая ли ночь (Quiet); кто жертва и кто вор, решает сервер
-- (Services/QuietNightService). Проверка — scripts/lune/check_quiet.luau. Зависит от Shared/GameTime.

local GameTime = require(script.Parent.GameTime)

local QuietRules = {}

export type Museum = {
	victim: boolean, -- хозяина можно грабить (RaidService.Block — nil)
	thief: boolean, -- хозяин сам может красть
}

-- Грабить некого: нет жертвы, у которой на сервере есть другой игрок-вор.
function QuietRules.Quiet(museums: { Museum }): boolean
	for i, owner in museums do
		for j, other in museums do
			if i ~= j and owner.victim and other.thief then
				return false
			end
		end
	end
	return true
end

-- Пора ли решать: до подготовки по расписанию не больше lead секунд. done — прошлое решение: одно на круг, и объявленная
-- подготовка всегда кончается Судной ночью (D129). nil — не пора.
function QuietRules.Due(now: number, lead: number, done: GameTime.State?): GameTime.State?
	local state = GameTime.Plan(now + lead)
	if state.phase ~= "Preparation" or (done and done.cycle == state.cycle) then
		return nil
	end
	return state
end

return QuietRules
