-- Каталог монстров (D113): только виды зон D107 — у каждого биом (boss) и ступень (stage), где он свой; кто ловится в
-- зоне и с какой долей — ThrowRules.Pool. Редкость, рост, лицо и доход — у особи (D100, D108, D111), не у вида. Прежние
-- коллекции (произведения искусства, монстры Свалки, Барахолки и боссов 3–10) удалены: их записи в старых профилях
-- загрузка пропускает (Shared/Inventory, MuseumService); ID их моделей — assets/models/retired_d113_ids.json. id не
-- переиспользуются. Читается сервером и клиентом. Ни от чего не зависит.

export type ItemDef = {
	id: string,
	displayName: string,
	rarity: string, -- редкость вида — у всех Common; у особи своя (Config/Rarities)
	boss: number, -- биом 1–10
	kind: string, -- Creature
	source: string?, -- пометка для карточки
	shape: string, -- Enum.PartType заготовки: Block | Ball | Cylinder | Wedge (у Ball размер берётся по X)
	color: Color3,
	size: Vector3,
	material: Enum.Material?, -- по умолчанию Plastic; Neon — для свечения
	income: number, -- > 0 — приносит доход (сколько — Shared/ThrowRules.ItemIncome)
	noDrop: boolean?, -- не выпадает при броске (модель ещё не принята); у кого есть — остаётся
	stage: number?, -- своя ступень биома 1–4
}

local V = Vector3.new

local Items: { [string]: ItemDef } = {}

-- Новый монстр зоны D107 (D110): биом и ступень, где он свой. Любая особь — любой редкости (D100), доход — от редкости
-- и зоны, а income — только признак «приносит доход» (средний Обычный биома). Рост и лицо — Shared/MonsterSize.
local function creature107(
	id: string,
	boss: number,
	stage: number,
	displayName: string,
	income: number,
	color: string,
	size: Vector3
)
	assert(Items[id] == nil, "Повтор предмета " .. id)
	Items[id] = {
		id = id,
		displayName = displayName,
		rarity = "Common",
		boss = boss,
		kind = "Creature",
		source = "Zone monster",
		shape = "Block",
		color = Color3.fromHex(color),
		size = size,
		income = income,
		stage = stage,
	}
end

-- D107: новые монстры зон (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature107("Z1CanopyJackalope", 1, 1, "Canopy Jackalope", 13.7, "E2D4B6", V(4.028, 5, 3.905))
creature107("Z1BloomtailPeafowl", 1, 1, "Bloomtail Peafowl", 13.7, "3A9A2E", V(5.16, 5, 3.607))
creature107("Z1DaisywingDragonfly", 1, 1, "Daisywing Dragonfly", 13.7, "E0E4E9", V(7.741, 5, 9.523))
creature107("Z1GlowringAmphisbaena", 1, 1, "Glowring Amphisbaena", 13.7, "3C78A8", V(4.025, 5, 5.141))
creature107("Z1IslebackSaur", 1, 1, "Isleback Saur", 13.7, "E8743A", V(2.377, 5, 6.886))
creature107("Z1Glowpuff", 1, 1, "Glowpuff", 13.7, "3AA3E0", V(5.43, 5, 6.248))
creature107("Z2CactusHippo", 1, 2, "Cactus Hippo", 13.7, "ECB358", V(2.713, 5, 6.437))
creature107("Z2CactusCockatrice", 1, 2, "Cactus Cockatrice", 13.7, "5C9A2B", V(4.403, 5, 4.791))
creature107("Z3BlossomKirin", 1, 3, "Blossom Kirin", 13.7, "1F9C74", V(2.629, 5, 6.066))
creature107("Z3PagodaCeratops", 1, 3, "Pagoda Ceratops", 13.7, "9E6843", V(3.363, 5, 6.453))
creature107("Z3BonsaiCrab", 1, 3, "Bonsai Crab", 13.7, "FA6792", V(4.94, 5, 4.899))
creature107("Z4MushroomToad", 1, 4, "Mushroom Toad", 13.7, "2F6488", V(4.433, 5, 4.556))
creature107("Z4StumpChomper", 1, 4, "Stump Chomper", 13.7, "5E402D", V(5.035, 5, 3.696))
creature107("Z4SporeWolf", 1, 4, "Spore Wolf", 13.7, "3A4C6C", V(3.792, 5, 7.856))
creature107("Z2SolarScarab", 1, 2, "Solar Scarab", 13.7, "1B2156", V(4.963, 5, 5.484))
creature107("Z5PeppermintBoar", 2, 1, "Peppermint Boar", 37.6, "34476F", V(3.966, 5, 7.377))
creature107("Z5LollipopPanther", 2, 1, "Lollipop Panther", 37.6, "8A35A6", V(4.166, 5, 8.675))
creature107("Z8FrosthornRhino", 2, 4, "Frosthorn Rhino", 37.6, "7D9DB8", V(3.97, 5, 7.658))
creature107("Z8FrostplumePenguin", 2, 4, "Frostplume Penguin", 37.6, "263856", V(4.507, 5, 4.299))
creature107("Z8FrostmaneBison", 2, 4, "Frostmane Bison", 37.6, "A2BECD", V(3.526, 5, 6.768))
creature107("Z8IcespineBear", 2, 4, "Icespine Bear", 37.6, "7AA6B9", V(3.392, 5, 6.818))
creature107("Z7CloudStag", 2, 3, "Cloud Stag", 37.6, "C4AEFA", V(2.97, 5, 3.975))
creature107("Z8CloudWhale", 2, 4, "Cloud Whale", 37.6, "5A97AE", V(4.63, 5, 6.922))
creature107("Z9CandleWaxBeast", 3, 1, "Candlewax Beast", 108.9, "F0DEB8", V(3.656, 5, 4.938))
creature107("Z10OwlGargoyle", 3, 2, "Owl Gargoyle", 108.9, "CF3F62", V(4.514, 5, 4.45))
creature107("Z12GeodeBasilisk", 3, 4, "Geode Basilisk", 108.9, "948779", V(3.689, 5, 6.702))
creature107("Z12CrystalLion", 3, 4, "Crystal Lion", 108.9, "A3B6C6", V(2.932, 5, 6.8))
-- D107: конец списка

return Items
