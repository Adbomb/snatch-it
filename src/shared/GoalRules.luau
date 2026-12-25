-- Строка цели после обучения (D123 п. 3е, порядок — D125 п. 2и): что игроку делать дальше — одна подсказка, первая
-- подходящая по порядку:
--   монстр в руках — только Fill; ставить его некуда или нельзя (заперто, мест нет, Легендарный, краденый) — строки нет;
--   Robo    — Судная ночь, воров на сервере нет (D136): украсть из Робо-музея, даже если свой музей пуст; пока этой ночью
--             не крал и есть у кого;
--   Defend  — подготовка, на постаментах кто-то есть, и для устройства защиты есть место;
--   Guard   — Судная ночь, на постаментах кто-то есть; красть зовут, только если есть у кого (D129) и игрок этой
--             ночью ещё не крал (D127). Воров нет (D136) — ни Defend, ни Guard: беречь не от кого;
--   Fill    — в музее есть пустые открытые постаменты (крыша не считается); руки пусты, а в инвентаре лежат монстры для
--             постамента — зовёт поставить их;
--   Museum, Dumbbell — монет хватает на следующий уровень музея или гантель; хватает на оба — то, что дешевле;
--   Train   — полоска до следующей зоны: сила бросает на столько метров, зона начинается на стольких;
--   End     — последняя сотня метров карты; Extra — сила дальше конца карты.
-- Пока экспонаты и улучшения заперты (подготовка, Судная ночь и окно после неё) — locked, — Fill и Museum пропускаются.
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
	stored: number?, -- монстров для постамента в инвентаре (без Легендарных и тех, что ещё передаются)
	coins: number,
	museumPrice: number?, -- цена следующего уровня музея; nil — последний
	museumSpots: number?, -- сколько мест он добавит
	dumbbellPrice: number?, -- цена следующей гантели; nil — последняя
	strength: number,
	locked: boolean, -- экспонаты и улучшения заперты
	phase: string, -- фаза суток (GameTime)
	room: boolean, -- можно поставить ещё одно устройство защиты
	hands: Hands?, -- монстр в руках; nil — руки свободны
	night: number?, -- номер Судной ночи (GameTime.DoomEventId); nil — её нет
	theftNight: number?, -- ночь последней удачной кражи игрока (атрибут TheftNight)
	victims: boolean?, -- есть чужой музей, где можно украсть (знак OPEN или DOOR)
	thieves: boolean, -- на сервере есть другой настоящий игрок (NeighborRules.Thieves)
}

-- Чужой (краденый), свой Легендарный (его место — на крыше) или свой, которого ставят на постамент.
export type Hands = "Stolen" | "Legendary" | "Own"

export type Goal = {
	kind: string, -- Fill | Robo | Defend | Guard | Museum | Dumbbell | Train | End | Extra
	text: Loc.Text,
	share: number?, -- полоска 0…1 (Train, End)
	zone: number?, -- зона, до которой осталось (Train) — для цвета
}

-- Одна цель на сейчас; nil — строки нет.
function GoalRules.Pick(s: State): Goal?
	local key = if s.hands == nil and (s.stored or 0) > 0 then "Goal.Place" else "Goal.Fill"
	local fill: Goal? = if not s.locked and s.filled < s.spots
		then { kind = "Fill", text = Loc.Msg(key, s.filled, s.spots) }
		else nil
	if s.hands then
		return if s.hands == "Own" then fill else nil
	end
	local stole = s.night ~= nil and s.theftNight == s.night -- вторую кражу за ночь сервер не даст
	local snatch = s.phase == "DoomNight" and s.victims and not stole
	if snatch and not s.thieves then
		return { kind = "Robo", text = "Snatch a monster from the Robo Museum!" }
	elseif s.thieves and s.filled > 0 and s.phase == "Preparation" and s.room then
		return { kind = "Defend", text = "Set up your defenses!" }
	elseif s.thieves and s.filled > 0 and s.phase == "DoomNight" then
		return { kind = "Guard", text = if snatch then "Guard your monsters or snatch one!" else "Guard your monsters!" }
	elseif fill then
		return fill
	end
	local museum = if not s.locked and s.museumPrice and s.coins >= s.museumPrice then s.museumPrice else math.huge
	local dumbbell = if s.dumbbellPrice and s.coins >= s.dumbbellPrice then s.dumbbellPrice else math.huge
	if museum < math.huge and museum <= dumbbell then
		local more = s.museumSpots or 0
		return { kind = "Museum", text = Loc.Msg("Goal.Museum." .. Loc.Form(more), more) }
	elseif dumbbell < math.huge then
		return { kind = "Dumbbell", text = "New dumbbell! Go to the “Upgrade” sign" }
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
