-- Редкости: порядок от низшей к высшей и названия для интерфейса.
-- Цвета редкостей — в UITokens (UI_KIT.md). Читается сервером и клиентом. Ни от чего не зависит.

local Rarities = {}

-- D101: редкостей 4 (Мифический — возможно позже, как событие). Secret остаётся только в старом каталоге и
-- сохранениях: такая особь считается Легендарной (Normalize).
Rarities.Order = { "Common", "Rare", "Epic", "Legendary" }

Rarities.Names = {
	Common = "Common",
	Rare = "Rare",
	Epic = "Epic",
	Legendary = "Legendary",
	Secret = "Secret", -- служебное: такой редкости в игре нет (D101), игрок её не видит
}

-- Объявление о пойманной особи (D100, владелец 2026-12-11): ключ строки таблицы перевода (D105; вставки — имя игрока,
-- имя монстра) для строки вверху у всех на своём сервере; редкостей без ключа не объявляют. Пойманный босс —
-- отдельно, на все серверы.
Rarities.Announce = {
	Legendary = "Rarity.LegendaryCatch", -- «{1} caught a Legendary monster: {2}!»
}
-- Объявление о боссе на все серверы (MessagingService): тема, не чаще раза в PublishGap с публикации, чужие — не чаще
-- раза в ShowGap с показа (было FloorRarity.Announce, D74; этажи сняты D101 шаг 4).
Rarities.BossAnnounce = { Topic = "BossJackpot", PublishGap = 20, ShowGap = 4 }

-- Редкость лестницы D101: своя, Secret → Legendary, неизвестная или пустая — Common.
function Rarities.Normalize(rarity: any): string
	if rarity == "Secret" then
		return "Legendary"
	end
	return if type(rarity) == "string" and table.find(Rarities.Order, rarity) then rarity else Rarities.Order[1]
end

-- Позиция редкости в Order (1 — Common): по Normalize (Secret — как Legendary, неизвестная — Common).
function Rarities.Rank(rarity: string): number
	return table.find(Rarities.Order, Rarities.Normalize(rarity)) or 1
end

return Rarities
