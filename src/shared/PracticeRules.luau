-- Учебная Судная ночь (D119 п. 6, шаг 5 обучения): ход сцены и что в ней включено — чистые правила без Instance.
--   Run — добеги до ворот (не пошёл GateWait секунд — конец); Close — нажми на щит (не нажал DoorWait — дверь закроется
--   сама); Rush — дверь падает, воришка бежит и упирается; Hit — ударь Hits раз (не бьёт HitWait — вор убегает сам); Won —
--   «ты спас монстра». Проиграть нельзя, и сцена всегда кончается: дольше Longest она не идёт.
-- Что включено на каждой ступени — Look: клиент (Controllers/PracticeController) приводит экран к этому виду, а конец сцены
-- (ступени нет) — это Look(nil), где не включено ничего. Проверка — scripts/lune/check_practice.luau. Зависит от GameTime.

local GameTime = require(script.Parent.GameTime)

local PracticeRules = {}

export type Stage = "Run" | "Close" | "Rush" | "Hit" | "Won"
export type State = { stage: Stage?, time: number, hits: number, fled: boolean }
export type Input = { near: boolean, pressed: boolean, hits: number } -- у ворот; нажал щит; ударов вору всего
export type Look = {
	text: string?,
	line: boolean, -- линия к воротам
	sky: boolean, -- небо синее
	shield: boolean, -- щит пульсирует и закрывает дверь
	guard: boolean, -- щит принадлежит сцене: нажатие не открывает настоящее окно «Защита»
	thief: boolean,
	door: boolean,
	hit: boolean, -- кнопка Hit (на ПК — клик) бьёт вора
}

PracticeRules.Texts = {
	Run = "Thieves are coming! Run to the gate!",
	Close = "Close the door!",
	Rush = "Thieves are coming!",
	Hit = "The door held! Hit the thief!",
	Won = "You saved your monster!",
}

local ON: { [string]: { string } } = {
	Run = { "line" },
	Close = { "sky", "shield", "guard", "thief" },
	Rush = { "sky", "guard", "thief", "door" },
	Hit = { "sky", "guard", "thief", "door", "hit" },
	Won = { "guard", "thief", "door" },
}

-- Можно ли начать сцену в момент now: не подготовка, не Судная ночь и до подготовки не меньше MinToPrep секунд.
function PracticeRules.CanStart(cfg: any, now: number): boolean
	local phase = GameTime.At(now).phase
	if not cfg.Enabled or phase == "Preparation" or phase == "DoomNight" then
		return false
	end
	return GameTime.NextPrepAt(now) - now >= cfg.MinToPrep
end

function PracticeRules.New(): State
	return { stage = "Run", time = 0, hits = 0, fled = false }
end

-- Что включено на ступени stage; nil — сцены нет.
function PracticeRules.Look(stage: string?): Look
	local look = { line = false, sky = false, shield = false, guard = false, thief = false, door = false, hit = false }
	for _, key in if stage then ON[stage] else {} do
		(look :: any)[key] = true
	end
	local result = look :: any
	result.text = if stage then PracticeRules.Texts[stage] else nil
	return result
end

-- Шаг сцены на dt секунд. true — ступень сменилась (stage == nil — конец).
function PracticeRules.Step(cfg: any, s: State, dt: number, input: Input): boolean
	local stage = s.stage
	if not stage then
		return false
	end
	s.time += math.max(dt, 0)
	local after: Stage? = stage
	if stage == "Run" then
		if input.near then
			after = "Close"
		elseif s.time >= cfg.GateWait then
			after = nil
		end
	elseif stage == "Close" then
		if input.pressed or s.time >= cfg.DoorWait then
			after = "Rush"
		end
	elseif stage == "Rush" then
		if s.time >= cfg.RushTime then
			after = "Hit"
		end
	elseif stage == "Hit" then
		if input.hits > s.hits then
			s.hits = input.hits
			s.time = 0 -- бьёт: время ждать заново
		end
		if s.hits >= cfg.Hits then
			after = "Won"
		elseif s.time >= cfg.HitWait then
			s.fled = true
			after = "Won"
		end
	elseif s.time >= cfg.WonHold then
		after = nil
	end
	if after == stage then
		return false
	end
	s.stage = after
	s.time = 0
	return true
end

-- Дольше этого сцена не идёт, что бы игрок ни делал, секунд.
function PracticeRules.Longest(cfg: any): number
	return cfg.GateWait + cfg.DoorWait + cfg.RushTime + cfg.HitWait * math.max(cfg.Hits, 1) + cfg.WonHold
end

return PracticeRules
