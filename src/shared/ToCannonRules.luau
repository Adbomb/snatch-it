-- Кнопка «To Cannon» (D116 п. 3): правила, общие для клиента (кнопка видна) и сервера (перенос разрешён), — чистые
-- функции без Instance. Клиент спрашивает Refusal с порогом Throw.ToCannon.Far, сервер — на Slack мягче (задержка сети);
-- решает сервер (ThrowService.ToCannon). После освобождения рук кнопки нет ещё Throw.ToCannon.HandsPause с (HandsWait):
-- она встаёт на место «Drop», второй щелчок по нему не должен уносить; это только у клиента. Место — за полосой броска,
-- по номеру участка с шагом пушек (SpotX): на самой полосе пушка сажает сама; занято — ближайшее свободное вбок (FreeX).
-- Брошенный монстр музея ×3 не твёрдый, лучи его не видят: место под ним занято по габариту (Lying, Covered).
-- Проверка — scripts/lune/check_to_cannon.luau.
-- Зависит от Shared/GameTime (Судная ночь), Shared/GuideRules (шаги мини-обучения).

local GameTime = require(script.Parent.GameTime)
local GuideRules = require(script.Parent.GuideRules)

export type Strip = { halfX: number, z0: number, z1: number } -- полоса броска (MapLayout.ThrowEdge)

export type Lying = { x: number, z: number, width: number, length: number } -- лежащий монстр: середина и габарит (x, z)

export type State = {
	phase: any, -- фаза GameTime; nil — ещё не известна
	guide: number?, -- шаг мини-обучения (GuideRules.Done — пройдено); nil — профиль не загружен
	alive: boolean, -- жив, корень на месте
	seated: boolean, -- в пушке
	flying: boolean, -- в полёте
	showing: boolean, -- идёт показ поимки
	carrying: boolean, -- в руках любой предмет
	handsWait: number?, -- до конца паузы после освобождения рук, с (HandsWait); сервер её не ждёт — nil
	stuck: boolean, -- капкан, нокаут, закреплён сервером
	distance: number, -- до полосы броска по земле, стадов
	wait: number, -- до конца паузы после прошлого переноса, с
}

local ToCannonRules = {}

-- Отказ → текст игроку (английский, перевод — Game.csv, D105). У шагов обучения (Guide) строки нет: кнопка спрятана, а
-- строка уводила бы от шага на панели.
ToCannonRules.Texts = {
	Loading = "Your save is still loading",
	Dead = "Not now — you can't move",
	Seated = "You're already in the cannon",
	Flying = "You're still in flight",
	Showing = "Finish catching first",
	Night = "The launch track is closed on Raid Night",
	Hands = "Your hands are full — carry away or sell the monster first",
	Stuck = "Not now — you can't move",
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
	elseif GameTime.TrackClosed(s.phase) then
		return "Night"
	elseif s.carrying then
		return "Hands"
	elseif s.stuck then
		return "Stuck"
	elseif s.guide ~= GuideRules.Done and s.guide < GuideRules.Events.Trained then
		return "Guide" -- обучение до качалки (шаги 1–5): кнопка увела бы от показа монстра и учебной ночи (D119)
	elseif not (s.distance > far) then -- NaN — тоже отказ
		return "Near"
	elseif s.wait > 0 or (s.handsWait or 0) > 0 then
		return "Wait"
	end
	return nil
end

-- Сколько ещё ждать после освобождения рук, с: heldAt — когда в руках последний раз что-то было (nil — не было), t —
-- сейчас по тем же часам, pause — Throw.ToCannon.HandsPause.
function ToCannonRules.HandsWait(heldAt: number?, t: number, pause: number): number
	return if heldAt then math.max(heldAt + pause - t, 0) else 0
end

-- x места игрока за полосой: участки 1…count через gap, средний — в 0, участок 1 — по +X (как музеи); нет участка — 0.
function ToCannonRules.SpotX(plot: number?, count: number, gap: number): number
	if not plot or plot < 1 or plot > count then
		return 0
	end
	return ((count + 1) / 2 - plot) * gap
end

-- Лежащий монстр: середина и габарит по осям мира — он может лежать под углом. frame и size — его корневой детали.
function ToCannonRules.Lying(frame: CFrame, size: Vector3): Lying
	local right, up, look = frame.RightVector, frame.UpVector, frame.LookVector
	return {
		x = frame.Position.X,
		z = frame.Position.Z,
		width = math.abs(right.X) * size.X + math.abs(up.X) * size.Y + math.abs(look.X) * size.Z,
		length = math.abs(right.Z) * size.X + math.abs(up.Z) * size.Y + math.abs(look.Z) * size.Z,
	}
end

-- Занято ли место (x, z) лежащим монстром: игрок занимает body (Throw.ToCannon.Body) вокруг места.
function ToCannonRules.Covered(x: number, z: number, body: Vector3, item: Lying): boolean
	return math.abs(x - item.x) < (item.width + body.X) / 2 and math.abs(z - item.z) < (item.length + body.Z) / 2
end

-- Свободное место у base: сама base, а занята — ближайшее вбок с шагом step, не дальше ±limit от середины (при равном
-- расстоянии первым — то, что к середине). free(x) — свободно ли. Всё занято — base и false: перенос всё равно будет.
function ToCannonRules.FreeX(base: number, step: number, limit: number, free: (x: number) -> boolean): (number, boolean)
	if free(base) then
		return base, true
	end
	local inward = if base > 0 then -step else step
	for i = 1, math.floor((limit + math.abs(base)) / step) do
		for _, shift in { inward * i, -inward * i } do
			local x = base + shift
			if math.abs(x) <= limit and free(x) then
				return x, true
			end
		end
	end
	return base, false
end

return ToCannonRules
