-- Строка цели после обучения (D123 п. 3е): что игроку делать дальше — одна подсказка, первая подходящая по порядку:
--   Fill    — в музее есть пустые открытые постаменты (крыша не считается);
--   Museum  — монет хватает на следующий уровень музея;
--   Dumbbell — монет хватает на следующую гантель;
--   Train   — полоска до следующей зоны: сила бросает на столько метров, зона начинается на стольких;
--   End     — последняя сотня метров карты; Extra — сила дальше конца карты.
-- Пока экспонаты и улучшения заперты (Судная ночь и окно после неё) — locked, — Fill и Museum пропускаются.
-- Чистые функции без Instance; показывает строку Controllers/GoalController, проверка — scripts/lune/check_goal.luau.
-- Зависит от Shared/ThrowRules (метры силы, начало зон), Shared/Loc, Config/GameConfig (имена зон), Config/Throw.

local Config = script.Parent.Config
local GameConfig = require(Config.GameConfig)
local Throw = require(Config.Throw)
local Loc = require(script.Parent.Loc)
local ThrowRules = require(script.Parent.ThrowRules)

local GoalRules = {}

export type State = {
	filled: number, -- своих экспонатов на постаментах музея (без крыши)
	spots: number, -- открытых мест музея
	coins: number,
	museumPrice: number?, -- цена следующего уровня музея; nil — последний
	museumSpots: number?, -- сколько мест он добавит
	dumbbellPrice: number?, -- цена следующей гантели; nil — последняя
	strength: number,
	locked: boolean, -- экспонаты и улучшения заперты ночью
}

export type Goal = {
	kind: string, -- Fill | Museum | Dumbbell | Train | End | Extra
	text: Loc.Text,
	share: number?, -- полоска 0…1 (Train, End)
	zone: number?, -- зона, до которой осталось (Train) — для цвета
}

-- Одна цель на сейчас.
function GoalRules.Pick(s: State): Goal
	if not s.locked and s.filled < s.spots then
		return { kind = "Fill", text = Loc.Msg("Goal.Fill", s.filled, s.spots) }
	elseif not s.locked and s.museumPrice and s.coins >= s.museumPrice then
		local more = s.museumSpots or 0
		return { kind = "Museum", text = Loc.Msg("Goal.Museum." .. Loc.Form(more), more) }
	elseif s.dumbbellPrice and s.coins >= s.dumbbellPrice then
		return { kind = "Dumbbell", text = "Upgrade your dumbbell!" }
	end
	local step, last = Throw.Distance.Zone, ThrowRules.MapEnd
	local metres = math.floor(ThrowRules.PowerMetres(s.strength) + 0.5)
	if metres >= last then
		return { kind = "Extra", text = "Extra metres = more luck" }
	end
	local mark = (math.floor(metres / step) + 1) * step
	local share = (metres - (mark - step)) / step
	if mark >= last then
		return { kind = "End", text = Loc.Msg("Goal.End", metres, last), share = share }
	end
	local zone = mark / step + 1
	return {
		kind = "Train",
		text = Loc.Msg("Goal.Train", metres, Loc.Name(GameConfig.Zones[zone].name), mark),
		share = share,
		zone = zone,
	}
end

return GoalRules
