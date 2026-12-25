-- Обучение новичка (D119 п. 3, было D104 п. 9): 6 шагов, шаг — в профиле (data.guide = { step }), 0 — пройдено или
-- пропущено. Только новые профили без монстров: при первой загрузке без записи guide — шаг 1, если у игрока нет
-- предметов и он ещё ни разу не стрелял (throw.record 0), иначе 0. Шаги двигает сервер по событиям
-- (Services/GuideService):
--   Board — сел в пушку (1 → 2), Shot — выстрел (→ 3; на шаге 6 — конец), Displayed — монстр на постаменте (→ 4):
--   эти три перескакивают вперёд; Held — поднял монстра на шаге 1 (→ 3): с полными руками пушка не берёт;
--   Earned — 5 с видна прибавка (4 → 5), RaidSeen — карточка Судной ночи закрыта (5 → 6), Trained — сила набрана или
--   вышло время (6 → конец): только на своём шаге, чтобы качалка на шаге 1 не перескочила пушку;
--   назад: Left — вышел из пушки без выстрела (2 → 1), Lost — монстр пропал (3 → 1).
-- На шагах 1–3 (Learning) монстров не продать никаким путём (D125): кнопок «Sell» нет, сервер отвечает Texts.NoSell.
-- Старые профили (5 шагов): 1–4 те же, 5 («Магазин») стал «Судной ночью», 0 остаётся 0 — схему профиля не поднимать.
-- Чистые функции без Instance (проверка — scripts/lune/check_guide.luau).

local GuideRules = {}

GuideRules.Steps = { "Strip", "Shoot", "Display", "Earn", "Raid", "Train" }
GuideRules.Done = 0

-- Событие → шаг, который оно завершает.
GuideRules.Events = { Board = 1, Shot = 2, Displayed = 3, Earned = 4, RaidSeen = 5, Trained = 6 }
local OWN_STEP = { Earned = true, RaidSeen = true, Trained = true } -- засчитываются только на своём шаге
local BACK = { Left = 2, Lost = 3 } -- с этого шага — снова на первый
local TRAIN = GuideRules.Events.Trained
local FIRST, HOLDS = 1, GuideRules.Events.Displayed -- Held: с первого шага — сразу к постаменту

-- Тексты шагов (D119 п. 3: слово в слово). Shoot — касание, ShootMouse — мышь; Dropped — монстр брошен на пол; Ready —
-- обучение кончилось. Со вставками (доход, ночь, минуты) — ключами Loc: Guide.*
GuideRules.Texts = {
	Strip = "Step on the yellow strip!",
	Shoot = "Tap to fire!",
	ShootMouse = "Click to fire!",
	Display = "Put your monster here!",
	Dropped = "Pick your monster up!",
	Train = "Train here: fly farther, hit harder!",
	Ready = "You're ready! Catch more monsters!",
	NoSell = "The practice creature can't be sold",
}
-- Вместо «Raid Night in N min» — в карточке и после «Skip», — пока грабить некого (GameTime.Nobody, D137).
GuideRules.NoRaid = "Raid Night comes when there is someone to raid"
-- Карточка Судной ночи (шаг 5): вторая и третья плитки и кнопка; первая — Loc.Msg("Guide.RaidIn", минут) или NoRaid.
GuideRules.Card = {
	Door = "Buy a Steel Door. Place it 2 min before",
	Thieves = "Real thieves are players. You can snatch too!",
	Close = "Got it!",
}

local function isStep(step: any): boolean
	return type(step) == "number" and step == math.floor(step) and step >= 0 and step <= #GuideRules.Steps
end

-- Первая загрузка: назначить шаг (новичок без монстров — 1, остальные — 0). true — запись создана сейчас.
function GuideRules.Start(data: any): boolean
	if type(data.guide) == "table" and isStep(data.guide.step) then
		return false
	end
	local hasItems = type(data.items) == "table" and next(data.items) ~= nil
	local threw = type(data.throw) == "table" and (tonumber(data.throw.record) or 0) > 0
	data.guide = { step = if hasItems or threw then GuideRules.Done else 1 }
	return true
end

-- Испорченная запись — обучение пройдено (не мешает игре).
function GuideRules.Normalize(data: any)
	if type(data.guide) ~= "table" or not isStep(data.guide.step) then
		data.guide = { step = GuideRules.Done }
	end
end

-- Вход с сохранённым шагом: в пушке игрока уже нет (2 → 1); ноша при выходе ушла в инвентарь (D125 п. 1), и постамент
-- (3) ждёт монстра оттуда — его нет, значит, снова пушка.
function GuideRules.Resume(step: number, stored: boolean): number
	if step == GuideRules.Events.Shot or (step == GuideRules.Events.Displayed and not stored) then
		return 1
	end
	return step
end

-- Шаг после события. Неизвестное событие и пройденное обучение — без изменений.
function GuideRules.Advance(step: number, event: string): number
	if step == GuideRules.Done or not isStep(step) then
		return step
	end
	if BACK[event] then
		return if step == BACK[event] then 1 else step
	end
	if event == "Held" then
		return if step == FIRST then HOLDS else step
	end
	local at = GuideRules.Events[event]
	if not at then
		return step
	end
	if event == "Shot" and step == TRAIN then
		return GuideRules.Done -- выстрелил сам: учить больше нечему
	end
	if at < step or (OWN_STEP[event] and at ~= step) then
		return step
	end
	return if at >= #GuideRules.Steps then GuideRules.Done else at + 1
end

-- Первый монстр в жизни профиля: его можно поставить в любую фазу (D119 п. 3), второго — по общим правилам.
function GuideRules.FirstMonster(data: any): boolean
	if type(data) ~= "table" or type(data.items) ~= "table" or type(data.stats) ~= "table" then
		return false
	end
	return next(data.items) == nil and (tonumber(data.stats.delivered) or 0) == 0
end

-- Шаг из профиля; записи нет — пройдено.
function GuideRules.StepOf(data: any): number
	local guide = data and data.guide
	return if type(guide) == "table" and type(guide.step) == "number" then guide.step else GuideRules.Done
end

-- Шаги 1–3: новичок ещё ведёт первого монстра к постаменту.
function GuideRules.Learning(step: any): boolean
	return type(step) == "number" and step ~= GuideRules.Done and step <= GuideRules.Events.Displayed
end

function GuideRules.Name(step: number): string?
	return GuideRules.Steps[step]
end

return GuideRules
