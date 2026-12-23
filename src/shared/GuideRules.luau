-- Мини-обучение нового цикла (D104 п.9): 5 шагов, шаг — в профиле (data.guide = { step }), 0 — пройдено или
-- пропущено. Только новые профили без монстров: при первой загрузке без записи guide — шаг 1, если у игрока нет
-- предметов и он ещё ни разу не стрелял (throw.record 0), иначе 0. Ничего не блокирует; шаги двигает сервер по
-- событиям (Services/GuideService), событие более позднего шага перескакивает вперёд:
--   Board — сел в пушку на полосе (шаг 1 → 2), Shot — выстрел (→ 3), Displayed — монстр встал на постамент (→ 4),
--   Paid — первый доход (→ 5), ShopOpened — открыл магазин (только на шаге 5 → 0).
-- Чистые функции без Instance (проверка — scripts/lune/check_guide.luau).

local GuideRules = {}

GuideRules.Steps = { "Strip", "Shoot", "Display", "Earn", "Shop" }
GuideRules.Done = 0

-- Событие → шаг, который оно завершает.
GuideRules.Events = { Board = 1, Shot = 2, Displayed = 3, Paid = 4, ShopOpened = 5 }

-- Тексты шагов (D104: слово в слово по решению владельца).
GuideRules.Texts = {
	Strip = "Stand on the yellow strip by the cliff",
	Shoot = "Fire — the Boom is free",
	Display = "Put the monster on a pedestal — you're already at the museum",
	Earn = "Your monster makes coins — waiting for the first ones…",
	Shop = "Open the Shop: a stronger Catchaboom flies farther — to new zones with pricier monsters",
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

-- Шаг после события. Неизвестное событие и пройденное обучение — без изменений.
function GuideRules.Advance(step: number, event: string): number
	local at = GuideRules.Events[event]
	if step == GuideRules.Done or not isStep(step) or not at then
		return step
	end
	if event == "ShopOpened" then
		return if step == at then GuideRules.Done else step
	end
	if at < step then
		return step
	end
	return if at >= #GuideRules.Steps then GuideRules.Done else at + 1
end

-- Шаг из профиля; записи нет — пройдено.
function GuideRules.StepOf(data: any): number
	local guide = data and data.guide
	return if type(guide) == "table" and type(guide.step) == "number" then guide.step else GuideRules.Done
end

function GuideRules.Name(step: number): string?
	return GuideRules.Steps[step]
end

return GuideRules
