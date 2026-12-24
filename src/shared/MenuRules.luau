-- Где стоит кнопка меню HUD на телефоне (D119 п. 2): в столбике, в ряду «…» или нигде. Чистые правила — без экрана и
-- сервисов: ими пользуется Client/UI/MenuHud, их же проверяет Lune (scripts/lune/check_hud.luau). На ПК и планшете
-- правила не нужны: там все кнопки в столбике. Зависит только от Shared/GuideRules (номера шагов обучения).

local GuideRules = require(script.Parent.GuideRules)

local MenuRules = {}

export type Place = "Column" | "Row" | "Hidden"

MenuRules.More = "More" -- имя кнопки «…»

-- Место кнопки name на телефоне: guide — шаг обучения игрока (nil — профиль ещё не загружен, 0 — пройдено), phase —
-- фаза суток (ReplicatedStorage.Phase).
--   «Магазин» и «Инвентарь» — всегда в столбике;
--   шаги 1–3 (и пока профиль не загружен) — кроме них ничего;
--   дальше в обучении — ещё «Защита», на месте «…» (в столбике не больше трёх кнопок);
--   после обучения — «…» и ряд; в подготовку «Защита» сама встаёт в столбик, под «…» («…» с места не сходит).
function MenuRules.Phone(name: string, guide: number?, phase: string?): Place
	if name == "Shop" or name == "Inventaire" then
		return "Column"
	end
	local done = guide == GuideRules.Done
	if name == "Defense" then
		if not done then
			return if guide and guide > GuideRules.Events.Displayed then "Column" else "Hidden"
		end
		return if phase == "Preparation" then "Column" else "Row"
	end
	if not done then
		return "Hidden"
	end
	return if name == MenuRules.More then "Column" else "Row"
end

return MenuRules
