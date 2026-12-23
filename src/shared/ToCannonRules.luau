-- Кнопка «To Cannon» (D116 п. 3): правила, общие для клиента (кнопка видна) и сервера (перенос разрешён), — чистые
-- функции без Instance. Клиент спрашивает Refusal с порогом Throw.ToCannon.Far, сервер — на Slack мягче (задержка сети);
-- решает сервер (ThrowService.ToCannon). Место — за полосой броска, по номеру участка с шагом пушек: на самой полосе
-- пушка сажает сама. Проверка — scripts/lune/check_to_cannon.luau.
-- Зависит от Shared/GameTime (ночь), Shared/GuideRules (шаги мини-обучения).

local GameTime = require(script.Parent.GameTime)
local GuideRules = require(script.Parent.GuideRules)

export type Strip = { halfX: number, z0: number, z1: number } -- полоса броска (MapLayout.ThrowEdge)

export type State = {
	phase: any, -- фаза GameTime; nil — ещё не известна
	guide: number?, -- шаг мини-обучения (GuideRules.Done — пройдено); nil — профиль не загружен
	alive: boolean, -- жив, корень на месте
	seated: boolean, -- в пушке
	flying: boolean, -- в полёте
	showing: boolean, -- идёт показ поимки
	carrying: boolean, -- в руках любой предмет
	stuck: boolean, -- капкан, нокаут, закреплён сервером
	distance: number, -- до полосы броска по земле, стадов
	wait: number, -- до конца паузы после прошлого переноса, с
}

local ToCannonRules = {}

-- Отказ → текст игроку (английский, перевод — Game.csv, D105).
ToCannonRules.Texts = {
	Loading = "Your save is still loading",
	Dead = "Not now — you can't move",
	Seated = "You're already in the cannon",
	Flying = "You're still in flight",
	Showing = "Finish catching first",
	Night = "The launch track is closed at night",
	Hands = "Hands full — put the monster down first",
	Stuck = "Not now — you can't move",
	Guide = "Put your monster on a pedestal first",
	Near = "The cannons are right here",
	Wait = "Wait a few seconds",
}

-- Расстояние по земле от точки до полосы броска, стадов (на полосе — 0).
function ToCannonRules.Distance(position: Vector3, strip: Strip): number
	local dx = math.max(math.abs(position.X) - strip.halfX, 0)
	local dz = math.max(position.Z - strip.z1, strip.z0 - position.Z, 0)
	return math.sqrt(dx * dx + dz * dz)
end

-- Почему к пушке нельзя (ключ Texts) или nil — можно. far — дальше этого от полосы перенос есть.
function ToCannonRules.Refusal(s: State, far: number): string?
	if s.guide == nil or s.phase == nil then
		return "Loading"
	elseif not s.alive then
		return "Dead"
	elseif s.seated then
		return "Seated"
	elseif s.flying then
		return "Flying"
	elseif s.showing then
		return "Showing"
	elseif GameTime.IsNight(s.phase) then
		return "Night"
	elseif s.carrying then
		return "Hands"
	elseif s.stuck then
		return "Stuck"
	elseif s.guide ~= GuideRules.Done and s.guide <= GuideRules.Events.Displayed then
		return "Guide" -- новичок ещё не поставил монстра (шаг «Display»)
	elseif not (s.distance > far) then -- NaN — тоже отказ
		return "Near"
	elseif s.wait > 0 then
		return "Wait"
	end
	return nil
end

-- x места игрока за полосой: участки 1…count через gap, средний — в 0, участок 1 — по +X (как музеи); нет участка — 0.
function ToCannonRules.SpotX(plot: number?, count: number, gap: number): number
	if not plot or plot < 1 or plot > count then
		return 0
	end
	return ((count + 1) / 2 - plot) * gap
end

return ToCannonRules
