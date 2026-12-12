-- Каталог произведений искусства и существ (D37, D40, D42): у каждого из 10 боссов своя коллекция. Босс 1 «Свалка»
-- (D78, D81) — монстры «зверь + хлам» (пачка 1 — 6 Common, Config/CreatureRigs), босс 2 «Музей безумных находок» (D42)
-- — 30 предметов (docs/CATALOG.md): модели из Blender (Config/ItemModels, пока меш не загружен — заготовка цвета и
-- размера модели) и свой доход в секунду (income, предварительный баланс, без множителей редкости). Босс 3 «Крысиный
-- король» (D54) — 30 живых существ D55 (Config/CreatureRigs). Коллекции боссов 4–10 — черновик (вид — заготовка,
-- дохода нет), до их очереди. legacy — прежние предметы (народные промыслы босса 1 D38, антиквариат-черновик босса 2):
-- у босса не появляются, но описание остаётся, чтобы старые сохранения загружались. id не повторяются и не
-- переиспользуются для другого произведения. Шансы редкостей у боссов — Progression.BossLoot.
-- Читается сервером и клиентом. Ни от чего не зависит.

export type ItemDef = {
	id: string,
	displayName: string,
	rarity: string, -- Common | Rare | Epic | Legendary | Secret (см. Config/Rarities)
	boss: number, -- босс (уровень 1–10), в чьей коллекции предмет
	kind: string, -- Painting | Sculpture | Vase | Mask | Artifact | Jewel | Instrument | Textile | Creature (D55)
	source: string?, -- автор и время для реальных произведений
	weight: string, -- Light | Medium | Heavy
	shape: string, -- Enum.PartType заготовки: Block | Ball | Cylinder | Wedge (у Ball размер берётся по X)
	color: Color3,
	size: Vector3,
	material: Enum.Material?, -- по умолчанию Plastic; Neon — для свечения
	income: number, -- доход в секунду на витрине музея (D37, D40); 0 — не приносит
	legacy: boolean?, -- прежний предмет: только для старых сохранений, у босса не появляется
	noDrop: boolean?, -- временно не выпадает при броске (модель на переделке); у кого есть — остаётся
}

local Items: { [string]: ItemDef } = {}

local function art(
	id: string,
	boss: number,
	rarity: string,
	displayName: string,
	kind: string,
	weight: string,
	shape: string,
	color: string,
	size: Vector3,
	source: string?
)
	assert(Items[id] == nil, "Повтор предмета " .. id)
	Items[id] = {
		id = id,
		displayName = displayName,
		rarity = rarity,
		boss = boss,
		kind = kind,
		source = source,
		weight = weight,
		shape = shape,
		color = Color3.fromHex(color),
		size = size,
		income = 0,
	}
end

-- Предмет коллекции с моделью из Blender и своим доходом в секунду (D42 — босс 2; существа боссов 1, 3–5). Форма,
-- цвет и размер — запасной вид, пока меш не загружен; размер равен размеру модели.
local function collectible(
	boss: number,
	id: string,
	rarity: string,
	displayName: string,
	kind: string,
	weight: string,
	income: number,
	color: string,
	size: Vector3,
	source: string
)
	art(id, boss, rarity, displayName, kind, weight, "Block", color, size, source)
	Items[id].income = income
end

local function find(...)
	collectible(2, ...)
end

-- Живая находка Барахолки (D94, D95): монстр D78 — скелет и клипы в Config/CreatureRigs. Строки пишет
-- scripts/creature_rigs_to_luau.py из прежних find(...) — название, редкость, вес и доход прежние.
local function creature2(
	id: string,
	rarity: string,
	displayName: string,
	weight: string,
	income: number,
	color: string,
	size: Vector3
)
	collectible(2, id, rarity, displayName, "Creature", weight, income, color, size, "находка Барахолки")
end

local V = Vector3.new

-- 1. Свалка — «Сторожевой пёс»: коллекция Свалки «зверь + хлам» (D78; пачка 1 — 6 Common, числа D81,
-- docs/CATALOG.md). Модель — монстр D78 (Config/CreatureRigs: скелет, клипы, Part-версия до импорта мешей). Доход —
-- предварительный баланс (D81). 20 чудес света «Музея чудес» (D40) убраны совсем (D78, D80 п.5, D81): их id в старых
-- сохранениях загрузка пропускает (Inventory.Normalize), как заготовки D69.
local function creature1(
	id: string,
	rarity: string,
	displayName: string,
	weight: string,
	income: number,
	color: string,
	size: Vector3
)
	collectible(1, id, rarity, displayName, "Creature", weight, income, color, size, "существо Свалки")
end

-- D78: коллекция Свалки (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature1("JunkTireTurtle", "Common", "Шина-черепаха", "Heavy", 12, "3B414E", V(3.226, 2.455, 3.658))
creature1("JunkCanCrab", "Common", "Банка-краб", "Heavy", 15, "C3CCD6", V(3.2, 3.312, 3.446))
creature1("JunkBucketHedgehog", "Common", "Ведро-ёж", "Heavy", 13, "2C9DE5", V(2.909, 3.082, 3.644))
creature1("JunkKettlePlatypus", "Common", "Чайник-утконос", "Heavy", 14, "E5703F", V(2.329, 2.694, 3.592))
creature1("JunkBootDachshund", "Common", "Сапог-такса", "Heavy", 11, "EAB332", V(1.412, 1.778, 3.668))
creature1("JunkPotToad", "Common", "Кастрюля-жаба", "Heavy", 17, "3BB958", V(3.55, 3.433, 3.692))
creature1("JunkBoxCat", "Common", "Коробка-кот", "Medium", 12, "B48C5C", V(1.73, 3.131, 2.756))
creature1("JunkBulbChick", "Common", "Лампочка-цыплёнок", "Heavy", 13, "F0CD58", V(3.045, 3.95, 2.641))
creature1("JunkForkHeron", "Common", "Вилка-цапля", "Heavy", 10, "EFEDE7", V(1.828, 3.702, 3.615))
creature1("JunkSpringHopper", "Common", "Пружина-кузнечик", "Heavy", 16, "64AD32", V(2.714, 3.391, 3.288))
creature1("JunkToasterBulldog", "Common", "Тостер-бульдог", "Medium", 14, "D73D39", V(3, 2.989, 2.172))
creature1("JunkVacuumAnteater", "Common", "Пылесос-муравьед", "Heavy", 17, "6A46B2", V(2.047, 2.587, 3.63))
creature1("JunkFridgeBear", "Rare", "Холодильник-медведь", "Heavy", 49, "8DD0BE", V(2.668, 3.528, 1.691))
creature1("JunkWasherOwl", "Rare", "Стиралка-сова", "Heavy", 42, "F1ECDF", V(3.283, 4.23, 2.72))
creature1("JunkArmchairHippo", "Rare", "Кресло-бегемот", "Heavy", 46, "3D938F", V(2.44, 2.668, 3.449))
creature1("JunkBathCroc", "Rare", "Ванна-крокодил", "Heavy", 53, "F3F0E6", V(2.152, 2.58, 3.612))
creature1("JunkIronRhino", "Rare", "Утюг-носорог", "Heavy", 40, "548FC5", V(2.036, 2.58, 3.233))
creature1("JunkUmbrellaBat", "Rare", "Зонт-летучая мышь", "Heavy", 36, "D8363B", V(3.687, 4.295, 2.167))
creature1("JunkLampFlamingo", "Rare", "Торшер-фламинго", "Heavy", 44, "E688A1", V(1.695, 4.222, 2.257))
creature1("JunkBarrelBeetle", "Rare", "Бочка-жук", "Heavy", 39, "9A632C", V(3.373, 2.604, 3.48))
creature1("JunkMowerRam", "Rare", "Газонокосилка-баран", "Heavy", 48, "53A83E", V(2.613, 2.611, 3.639))
creature1("JunkScoopRex", "Epic", "Ковш-тираннозавр", "Heavy", 186, "DB9F22", V(1.538, 3.005, 3.598))
creature1("JunkCraneGiraffe", "Epic", "Кран-жираф", "Heavy", 172, "DFA01A", V(1.08, 4.327, 3.589))
creature1("JunkPianoDachshund", "Epic", "Пианино-такса", "Heavy", 164, "7E2F22", V(1.526, 2.05, 3.627))
creature1("JunkMixerArmadillo", "Epic", "Бетономешалка-броненосец", "Heavy", 170, "BD5A1F", V(1.902, 2.506, 3.589))
creature1("JunkRadiatorCentipede", "Epic", "Батарея-сороконожка", "Heavy", 181, "26847F", V(2.64, 2.745, 3.503))
creature1("JunkBoatDuck", "Epic", "Лодка-утка", "Heavy", 171, "8D552F", V(2.204, 3.623, 3.65))
creature1("JunkRaccoonKing", "Legendary", "Король-енот", "Heavy", 549, "83858F", V(1.947, 4.196, 3.051))
creature1("JunkDumpsterWhale", "Legendary", "Мусорный кит-контейнер", "Heavy", 511, "3C70AE", V(3.523, 3.639, 3.56))
creature1("JunkCarBulldog", "Legendary", "Машинка-бульдог", "Heavy", 504, "369D91", V(3.093, 3.008, 3.651))
-- D78: конец коллекции Свалки

-- Прежние предметы босса 1 (народные промыслы D38): только для старых сохранений.
for _, entry in {
	{ "FolkWhistle", "Common", "Глиняная свистулька", "Sculpture", "Light", "Block", "E8D5B0", V(1.2, 1.6, 1.8) },
	{ "PaintedTray", "Common", "Расписной поднос", "Artifact", "Light", "Cylinder", "1E1E1E", V(0.3, 2.6, 2.6) },
	{ "NestingDoll", "Rare", "Матрёшка-великан", "Sculpture", "Medium", "Ball", "D93A3A", V(2.2, 2.2, 2.2) },
	{ "RockingHorse", "Rare", "Лошадка-качалка", "Sculpture", "Medium", "Wedge", "F2A93B", V(1.4, 2, 2.8) },
} do
	art(entry[1], 1, entry[2], entry[3], entry[4], entry[5], entry[6], entry[7], entry[8])
	Items[entry[1]].legacy = true
end

-- 2. Барахолка — «Торговец-громила»: «Музей безумных находок» (D42), 12 Common, 10 Rare, 8 Epic. Доход —
-- предварительный баланс, не утверждён. №20 и №22 — золотой микрофон и золотой геймпад вместо исключённых картин.
-- Common
creature2("GoldenBanana", "Common", "Золотой банан", "Light", 34, "E2B22E", V(3.247, 3.989, 2.66))
creature2("CursedTV", "Common", "Проклятый телевизор", "Medium", 38, "C46624", V(3.153, 4.311, 3.237))
find("UfoJar", "Common", "НЛО в банке", "Artifact", "Light", 42, "A8E6F0", V(1.88, 3.1, 2.01), "находка Барахолки")
find("AstroCat", "Common", "Кот в шлеме", "Sculpture", "Medium", 40, "EEF0F3", V(2.24, 3.14, 2), "находка Барахолки")
-- D96: «НЛО в банке» и «Кот в шлеме» уходят в Космопорт (D94) — больше не выпадают, у кого есть — остаются; их места
-- в Барахолке — швейная машинка и фотоаппарат-гармошка (доход — прежний, до этапа экономики)
Items.UfoJar.noDrop = true
Items.AstroCat.noDrop = true
creature2("SewingMachine", "Common", "Швейная машинка", "Medium", 42, "5EBEA4", V(1.444, 3.04, 2.58))
creature2("BellowsCamera", "Common", "Фотоаппарат-гармошка", "Light", 40, "825A3A", V(1.24, 3.148, 2.11))
-- D97: «Сказочный гриб» (id FairyMushroom; до D97 — MagicMushroom, «Магический гриб»: у прежнего имени в
-- английском значение наркотика). Старые записи профилей переводит Config/ItemRenames при загрузке.
creature2("FairyMushroom", "Common", "Сказочный гриб", "Light", 36, "8543C8", V(2.84, 3.943, 2.946))
creature2("LivingCassette", "Common", "Живая кассета", "Light", 33, "2E2F37", V(2.62, 3.369, 2.317))
creature2("TrophyBurger", "Common", "Трофейный бургер", "Medium", 35, "B67D20", V(2.92, 3.603, 2.17))
creature2("CrystalHotDog", "Common", "Кристальный хот-дог", "Light", 39, "FC638A", V(2.132, 2.157, 3.425))
creature2("RoboDuck", "Common", "Робо-утёнок", "Light", 41, "F5C92C", V(2.061, 3.765, 2.717))
creature2("MagicSoda", "Common", "Магическая газировка", "Light", 32, "C4348B", V(1.312, 3.954, 3.108))
creature2("MonsterRadio", "Common", "Монстр-радио", "Medium", 37, "C42F26", V(3.072, 3.436, 3.024))
creature2("PocketSafe", "Common", "Карманный сейф", "Heavy", 44, "2E4F7C", V(3.101, 2.936, 2.665))
-- Rare
creature2("MimicChest", "Rare", "Живой сундук-мимик", "Heavy", 120, "814A26", V(2.16, 2.582, 1.855))
creature2("PortalMirror", "Rare", "Зеркало-портал", "Medium", 128, "582E9C", V(1.72, 3.43, 1.31))
creature2("AllSeeingEye", "Rare", "Всевидящее око", "Medium", 115, "EEEBF4", V(1.627, 3.447, 2.403))
creature2("RoyalDuck", "Rare", "Королевская утка", "Medium", 110, "F2C62B", V(1.54, 3.09, 2.35))
creature2("MonsterFlower", "Rare", "Цветок-монстр", "Medium", 112, "954E2F", V(1.511, 3.397, 1.26))
creature2("WorldInBottle", "Rare", "Мир в бутылке", "Medium", 125, "7DC8DC", V(1.686, 2.553, 2.93))
find("MonaLisa", "Rare", "Мона Лиза", "Painting", "Medium", 150, "E8B530", V(3.18, 4.73, 1.28),
	"Леонардо да Винчи, 1503–1506")
creature2("GoldenMic", "Rare", "Золотой микрофон", "Light", 140, "C19429", V(1.15, 3.077, 1.884))
find("VanGoghSelfPortrait", "Rare", "Автопортрет ван Гога", "Painting", "Medium", 132, "2F5BD8", V(3.28, 3.53,
	1.8), "Винсент ван Гог, 1887")
creature2("GoldenGamepad", "Rare", "Золотой геймпад", "Medium", 136, "EEBF31", V(2.16, 2.525, 1.774))
-- Epic
creature2("GoldenThrone", "Legendary", "Золотой трон", "Heavy", 480, "E9BB2E", V(1.478, 2.83, 1.266))
creature2("BlackCatIdol", "Epic", "Чёрная кошка-идол", "Medium", 440, "24212C", V(1.237, 2.739, 2.285))
creature2("CrystalDino", "Legendary", "Кристальный динозавр", "Heavy", 520, "56D0E6", V(0.911, 2.709, 3.152))
creature2("PrizeMachine", "Epic", "Автомат с призами", "Heavy", 460, "C23128", V(1.443, 3.44, 1.128))
find("PocketDragon", "Epic", "Портативный дракон", "Sculpture", "Medium", 540, "3FBF5A", V(2.84, 2.42, 1.79),
	"находка Барахолки")
creature2("NeonHeart", "Epic", "Сердце из неона", "Medium", 420, "ED377D", V(2.604, 2.585, 1.827))
find("SpaceHelmet", "Epic", "Гигантский космический шлем", "Artifact", "Medium", 450, "EEF0F3", V(2.52, 3.44,
	2.34), "находка Барахолки")
creature2("ChaosCrown", "Legendary", "Тёмная корона хаоса", "Medium", 600, "6F2680", V(1.951, 2.738, 1.715))
-- D96: «Портативный дракон» и «Космический шлем» уходят в Замок и Космопорт (D94) — больше не выпадают, у кого есть —
-- остаются; их места в Барахолке — Самовар и Поющий граммофон (доход — прежний, до этапа экономики; id граммофона
-- не Gramophone — он занят прежним предметом коллекции)
Items.PocketDragon.noDrop = true
Items.SpaceHelmet.noDrop = true
creature2("Samovar", "Epic", "Самовар", "Medium", 450, "AF5B32", V(2.24, 2.672, 1.874))
creature2("SingingGramophone", "Epic", "Поющий граммофон", "Medium", 540, "E9C244", V(1.912, 2.73, 1.355))
-- D96: «Снежный шар» — шестая находка Epic на место «ван Гога» (стеклянный шар со снегом и домиком, без мистики;
-- доход — предварительный, по нижней Epic Барахолки, до этапа экономики). Корона хаоса, Золотой трон и Кристальный
-- динозавр — Legendary (D95: 12/9/6/3)
creature2("SnowGlobe", "Epic", "Снежный шар", "Medium", 420, "ECF4F9", V(1.465, 2.558, 1.465))
-- D95: картины с людьми убраны (D69) — не выпадают, у кого есть — остаются; взамен «Рама-краб» и ещё одна находка
Items.MonaLisa.legacy = true
Items.VanGoghSelfPortrait.legacy = true
-- D96: «Рама-краб» — пустая позолоченная рама на крабьих ножках, без изображения (на место «Моны Лизы»; доход —
-- прежний, до этапа экономики)
creature2("FrameCrab", "Rare", "Рама-краб", "Medium", 150, "F0C849", V(3.528, 3.403, 1.421))

-- Черновик-антиквариат босса 2 до D42: только для старых сохранений.
art("PorcelainDog", 2, "Common", "Фарфоровая собачка", "Sculpture", "Light", "Block", "F5F0E6", V(1.4, 1.8, 1.8))
art("MantelClock", 2, "Common", "Каминные часы", "Artifact", "Light", "Block", "8A5A2B", V(2, 2, 1))
art("Gramophone", 2, "Rare", "Граммофон", "Instrument", "Medium", "Wedge", "C9A227", V(2, 2.6, 2.4))
art("MusicBox", 2, "Rare", "Музыкальная шкатулка", "Artifact", "Light", "Block", "6B2E5F", V(2, 1.4, 1.4))
for _, id in { "PorcelainDog", "MantelClock", "Gramophone", "MusicBox" } do
	Items[id].legacy = true
end

-- 3. Подземка — «Крысиный король»: коллекция «Крысиный король» (D54, каталог утверждён владельцем 2026-11-08,
-- docs/CATALOG.md) — 30 живых существ D55: 12 Common, 10 Rare, 8 Epic. Модель — из подвижных частей
-- (Config/CreatureRigs: скелет D54 и Part-версия до импорта мешей), цвет и размер — живого существа без подставки.
-- Доход — предварительный баланс, не утверждён.
local function creature(
	id: string,
	rarity: string,
	displayName: string,
	weight: string,
	income: number,
	color: string,
	size: Vector3
)
	collectible(3, id, rarity, displayName, "Creature", weight, income, color, size, "существо Подземки")
end
-- Живое существо босса 4 «Сфинкс-лежебока» (D57, D58): доход и вес утверждены, модель — Config/CreatureRigs.
local function creature4(
	id: string,
	rarity: string,
	displayName: string,
	weight: string,
	income: number,
	color: string,
	size: Vector3
)
	collectible(4, id, rarity, displayName, "Creature", weight, income, color, size, "существо Пустыни")
end
-- Живое существо босса 5 «Йети-коллекционер» (D64): доход — ступень 3.2 (вариант А), вес D58, модель — Config/CreatureRigs.
local function creature5(
	id: string,
	rarity: string,
	displayName: string,
	weight: string,
	income: number,
	color: string,
	size: Vector3
)
	collectible(5, id, rarity, displayName, "Creature", weight, income, color, size, "существо Ледника")
end

-- D55: коллекция босса 3 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature("LiveCheeseMonster", "Common", "Сырный клин", "Medium", 110, "EAA92B", V(2.8, 2.33, 1.405))
creature("PizzaRat", "Common", "Пицца-крыса", "Heavy", 104, "E1B04C", V(3.393, 1.718, 3.42))
creature("RunawayTicket", "Common", "Билетик-беглец", "Medium", 98, "F7D974", V(2.96, 2.416, 1.321))
creature("RatKnight", "Common", "Крыса-рыцарь", "Medium", 95, "ACB3C0", V(2.401, 2.911, 2.066))
creature("MutantSoda", "Common", "Газировка-мутант", "Medium", 108, "2DAD58", V(2.2, 2.6, 2.188))
creature("SubwaySnail", "Common", "Улитка-метро", "Medium", 112, "2A609E", V(2.859, 1.848, 2.135))
creature("WalkingSuitcase", "Common", "Чемодан на ножках", "Medium", 100, "E45946", V(2.201, 2.02, 1.245))
creature("AngryAlarmClock", "Common", "Злой будильник", "Medium", 115, "DB6336", V(1.942, 2.821, 1.125))
creature("SneakerTenant", "Common", "Кроссовок с жильцом", "Heavy", 102, "D13439", V(3.22, 2.623, 2.076))
creature("DuckInspector", "Common", "Утка-контролёр", "Light", 118, "E4BC37", V(2.146, 2.13, 2.196))
creature("PanicCone", "Common", "Конус-паникёр", "Medium", 120, "EAEBE4", V(2.14, 2.74, 1.78))
creature("CheeseSkater", "Common", "Сырный скейтер", "Medium", 125, "BDBFC8", V(2.6, 2.163, 1.545))
creature("DevourerVending", "Rare", "Автомат-пожиратель", "Heavy", 380, "C62936", V(3.654, 4.172, 3.394))
creature("RoyalRatTrain", "Rare", "Королевский крысовоз", "Medium", 340, "9F2E4E", V(2.914, 2.32, 1.95))
creature("BuffRat", "Rare", "Крыса-качок", "Heavy", 320, "7486B3", V(3.11, 3.533, 1.798))
creature("TrashGobbler", "Rare", "Мусорный обжора", "Medium", 330, "2B67C7", V(1.96, 2.309, 1.584))
creature("RatWizard", "Rare", "Крысиный маг", "Heavy", 370, "4B2A8B", V(2.475, 3.316, 1.553))
creature("RatMimic", "Rare", "Сундук-мимик", "Medium", 350, "76472A", V(2.021, 2.277, 2.643))
creature("ThreeHeadedRat", "Rare", "Трёхголовая крыса", "Heavy", 345, "848DAC", V(3.114, 3.336, 2.166))
creature("TurnstileTerminator", "Rare", "Турникет-хваталка", "Heavy", 360, "283049", V(2.744, 3.28, 1.041))
creature("PizzaUfo", "Rare", "Пицца-НЛО", "Medium", 400, "D49B48", V(3.154, 3.108, 3.13))
creature("RubyThief", "Rare", "Рубиновый воришка", "Medium", 335, "4E5A6E", V(2.864, 2.65, 1.567))
creature("RatThrone", "Epic", "Крысиный трон", "Heavy", 1500, "E2B734", V(3.56, 3.762, 3.56))
creature("MonsterTrain", "Epic", "Рельсовая сороконожка", "Medium", 1600, "C27129", V(3.195, 2.186, 2.181))
creature("CheeseDragon", "Epic", "Сырный дракон", "Heavy", 1450, "EFA222", V(3.505, 3.283, 3.171))
creature("GoldenRatMech", "Epic", "Золотой крысомех", "Heavy", 1300, "E1B42F", V(2.981, 3.795, 1.324))
creature("SubwayOctopus", "Epic", "Подземный осьминог", "Heavy", 1400, "CA981F", V(3.5, 4.05, 3.5))
creature("D99tCrystalTurtle", "Epic", "Кристальная черепаха", "Heavy", 1250, "9A5CC8", V(5.786, 5, 8.55))
creature("ClockGolem", "Epic", "Часовой голем", "Heavy", 1250, "212C57", V(3.08, 4.122, 0.961))
Items.ClockGolem.legacy = true -- заменён: D99tCrystalTurtle (D99)
creature("CheeseVaultHeart", "Epic", "Сердце сырного хранилища", "Heavy", 1350, "E4B62D", V(3.321, 2.101, 2.414))
creature("ThreeTailEmperor", "Epic", "Император трёх хвостов", "Heavy", 1700, "DEB22E", V(3.5, 4.55, 3.5))
-- D55: конец коллекции босса 3
-- Новые образы Подземки (владелец 2026-11-28/29: прежние похожи на известных персонажей): Рельсовая сороконожка,
-- Сырный клин, Мусорный обжора, Автомат-пожиратель — модели scripts/blender/art_rats.py, меши и карты привязаны
-- 2026-11-29 (Open Cloud, модель 112383811653049), снова выпадают.

-- Черновик «Склада» (запасники музея, D38) до D54: только для старых сохранений.
art("CratedVase", 3, "Common", "Ваза в ящике", "Vase", "Medium", "Block", "B98B5B", V(2.2, 2.2, 2.2))
art("PlasterBust", 3, "Common", "Гипсовый бюст", "Sculpture", "Medium", "Block", "EDEDED", V(1.6, 2.4, 1.4))
art("KnightArmor", 3, "Rare", "Рыцарские доспехи", "Sculpture", "Heavy", "Block", "A8B2BD", V(1.8, 3.4, 1.4))
art("BronzeHorse", 3, "Rare", "Бронзовый конь", "Sculpture", "Heavy", "Wedge", "8C6A3D", V(1.4, 2.4, 3))
for _, id in { "CratedVase", "PlasterBust", "KnightArmor", "BronzeHorse" } do
	Items[id].legacy = true
end

-- 4. Пустыня — «Сфинкс-лежебока»: 30 живых существ (D57 — каталог и доходы, D58 — веса и подставки).
-- D57: коллекция босса 4 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature4("CactusBoxer", "Common", "Кактус-боксёр", "Medium", 386, "3BA245", V(2.48, 2.384, 1.975))
creature4("FloppyFennec", "Common", "Фенек-лопоух", "Medium", 328, "DCB365", V(1.921, 3.083, 1.369))
creature4("TumbleweedRunner", "Common", "Перекати-поле-бегун", "Medium", 312, "B18437", V(1.967, 2.448, 2.017))
creature4("CanteenCamel", "Common", "Верблюжонок-фляга", "Medium", 376, "D2A46A", V(1.444, 3.631, 3.418))
creature4("DuneTurtle", "Common", "Черепаха-бархан", "Medium", 336, "E79F61", V(2.12, 1.392, 2.389))
creature4("UmbrellaLizard", "Common", "Ящерка-зонтик", "Medium", 352, "FCFAF1", V(2.218, 2.511, 1.74))
creature4("MelonArmadillo", "Common", "Арбуз-броненосец", "Medium", 304, "489C3F", V(1.76, 1.361, 2.66))
creature4("StrawSnake", "Common", "Змейка-соломинка", "Light", 344, "6D4122", V(2.177, 1.839, 1.371))
creature4("DropBeetle", "Common", "Жук-капелька", "Light", 320, "3FC0D0", V(1.521, 2.046, 1.53))
creature4("MeerkatLookout", "Common", "Сурикат-часовой", "Light", 360, "CB9C56", V(1.484, 2.06, 2.193))
creature4("CanScorpion", "Common", "Скорпион-лейка", "Light", 402, "EA7A25", V(3.24, 3.8, 3.468))
creature4("SandChick", "Common", "Страусёнок-песочник", "Medium", 368, "EDC553", V(1.426, 3.1, 1.66))
creature4("AquariumCamel", "Rare", "Верблюд-аквариум", "Medium", 1220, "E0A351", V(2.868, 2.876, 1.228))
creature4("CactusAcrobats", "Rare", "Кактусы-акробаты", "Heavy", 1160, "399E3F", V(1.507, 3.301, 1.34))
creature4("DrillWorm", "Rare", "Песчаный червь-бурильщик", "Light", 1040, "BE5932", V(2, 1.721, 1.994))
creature4("FanVulture", "Rare", "Гриф-вентилятор", "Medium", 1190, "8147B7", V(2.863, 2.24, 1.615))
creature4("CobraFountain", "Rare", "Кобра-фонтан", "Medium", 1130, "D8C090", V(2.08, 2.416, 2.08))
creature4("DustDevil", "Rare", "Смерч-озорник", "Medium", 1070, "F6DDA8", V(2.603, 2.383, 2.196))
creature4("KaleidoChameleon", "Rare", "Хамелеон-калейдоскоп", "Medium", 1100, "D4AF35", V(2.673, 1.948, 0.82))
creature4("FennecRiddler", "Rare", "Фенек-загадочник", "Heavy", 1250, "E29736", V(3.066, 3.894, 1.98))
creature4("MirageFish", "Rare", "Рыба-мираж", "Light", 1010, "37C4CF", V(2.139, 2.362, 1.12))
creature4("DuneWhale", "Epic", "Кит-бархан", "Medium", 4100, "E6CE98", V(2.841, 2.81, 2.66))
creature4("IslandTurtle", "Epic", "Черепаха-остров", "Medium", 5200, "349CCD", V(2.621, 2.07, 2.97))
creature4("BlazeOstrich", "Epic", "Жар-страус", "Heavy", 4500, "D83B2B", V(2.393, 3.433, 2.483))
creature4("CloudCamel", "Epic", "Верблюд-туча", "Heavy", 4900, "E2A355", V(2.889, 3.536, 1.7))
creature4("CrystalScorpion", "Epic", "Кристальный скорпион", "Medium", 4720, "D59931", V(2.12, 2.544, 2.055))
creature4("GiantCactus", "Epic", "Кактус-великан", "Heavy", 4300, "287B33", V(2.07, 3.367, 1.019))
creature4("SpringAntelope", "Legendary", "Антилопа-родник", "Heavy", 12700, "E4E1DA", V(2.679, 3.409, 1.741))
creature4("PuzzlePhoenix", "Legendary", "Феникс-головоломка", "Medium", 13880, "F1A533", V(2.776, 2.69, 2.126))
creature4("TornadoKing", "Legendary", "Царь-смерч", "Heavy", 15000, "5349A1", V(3.077, 4.04, 2.24))
-- D57: конец коллекции босса 4

-- Черновик «Древнего Египта» зоны 4 до D57 (заготовки без дохода): только для старых сохранений.
art("CanopicJar", 4, "Common", "Канопа", "Vase", "Light", "Cylinder", "D9C7A1", V(2.2, 1.3, 1.3))
art("ScarabAmulet", 4, "Common", "Амулет-скарабей", "Jewel", "Light", "Ball", "1F8A70", V(1.6, 1.6, 1.6))
art("BastetCat", 4, "Rare", "Статуэтка кошки Бастет", "Sculpture", "Medium", "Block", "23262B", V(1.2, 2.8, 1.6))
art("GoldenAnkh", 4, "Rare", "Золотой анх", "Jewel", "Light", "Block", "E3B341", V(1.6, 2.6, 0.5))
art("Nefertiti", 4, "Legendary", "Бюст Нефертити", "Sculpture", "Medium", "Block", "2C6EB5", V(1.6, 3, 1.8),
	"Тутмос, ок. 1345 до н. э.")
for _, id in { "CanopicJar", "ScarabAmulet", "BastetCat", "GoldenAnkh", "Nefertiti" } do
	Items[id].legacy = true
end

-- 5. Ледник — «Йети-коллекционер»: 30 живых существ (D64 — каталог docs/BOSS5_CATALOG.md, доходы по ступени 3.2, вес D58).
-- D64: коллекция босса 5 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature5("PenguinGiraffe", "Common", "Пингвин-жираф", "Heavy", 1280, "243666", V(1.639, 4.289, 1.441))
creature5("SnowSlime", "Common", "Снежный слизень", "Medium", 1150, "8CDCFB", V(2.624, 2.145, 2.436))
creature5("TwoHeadFox", "Common", "Двухголовый песец", "Light", 1200, "D6D9DF", V(2.006, 2.14, 1.986))
creature5("FluffCyclops", "Common", "Пушистик-циклоп", "Heavy", 1230, "AD83E3", V(2.4, 3.44, 2.145))
creature5("MustacheWalrus", "Common", "Морж-усач", "Medium", 1180, "BB805C", V(2.879, 2.322, 2.826))
creature5("SealCaterpillar", "Common", "Тюлень-гусеница", "Heavy", 1020, "A0AEC1", V(1.264, 1.556, 3.228))
creature5("HedgeOwl", "Common", "Сова-ёж", "Medium", 1070, "9F7049", V(2.565, 2.382, 2.35))
creature5("IceCrab", "Common", "Краб-льдина", "Medium", 1120, "E25338", V(3.128, 1.776, 2.91))
creature5("SkiEarHare", "Common", "Заяц-лыжник", "Medium", 1110, "E0E4EB", V(1.19, 2.302, 3.069))
creature5("SnowWorm", "Common", "Снежный червь", "Medium", 1000, "DADFE8", V(2.509, 2.027, 2.176))
creature5("WalkingFish", "Common", "Рыба на лапках", "Medium", 970, "81998C", V(1.525, 2.31, 3.15))
creature5("AntlerFawn", "Common", "Оленёнок-рога", "Heavy", 1050, "EFDFBE", V(3.099, 3.281, 2.303))
creature5("SpringMammoth", "Rare", "Мамонтёнок-пружина", "Heavy", 3900, "BB6E39", V(1.521, 2.305, 3.324))
creature5("AccordionBear", "Rare", "Медведь-гармошка", "Heavy", 3710, "F0F4FB", V(1.138, 1.45, 3.202))
creature5("IceSpider", "Rare", "Ледяной паук", "Medium", 3810, "E5E9EF", V(2.911, 1.786, 2.405))
creature5("LeggedNarwhal", "Rare", "Нарвал на ножках", "Heavy", 3615, "6277A4", V(1.806, 1.587, 3.403))
creature5("PenguinStack", "Rare", "Пингвинья пирамида", "Medium", 4000, "949DB4", V(2.762, 2.454, 1.13))
creature5("SwivelOwl", "Rare", "Филин-вертушка", "Medium", 3420, "BBBFC9", V(1.56, 2.791, 1.62))
creature5("WalkingJelly", "Rare", "Медуза-ходок", "Heavy", 3330, "ED93C6", V(3.484, 2.692, 3.053))
creature5("ElephantSeal", "Rare", "Морской слон-надувала", "Heavy", 3520, "907A6A", V(2.012, 1.875, 3.418))
creature5("ToothBeaver", "Rare", "Бобр-зубастик", "Medium", 3230, "7F5237", V(1.36, 2.164, 2.386))
creature5("WingedWalrus", "Epic", "Морж с крылышками", "Medium", 15100, "AD7350", V(2.639, 2.958, 2.55))
creature5("OwlTotem", "Epic", "Сова-тотем", "Heavy", 16600, "4871C6", V(1.458, 3.842, 1.375))
creature5("NestDeer", "Epic", "Олень-гнездо", "Heavy", 12720, "A27044", V(2.191, 3.699, 3.04))
creature5("GiantPenguin", "Epic", "Пингвин-гигант", "Heavy", 13800, "233565", V(3.377, 3.222, 2.492))
creature5("BallBear", "Epic", "Медведь-шар", "Medium", 15700, "E4E8EF", V(3.196, 3.11, 2.971))
creature5("StiltWhale", "Epic", "Кит на ходулях", "Heavy", 14784, "364F95", V(2.13, 4.223, 2.559))
creature5("YetiCub", "Legendary", "Йетёнок-коллекционер", "Heavy", 48000, "E7EAF1", V(2.401, 3.205, 1.919))
creature5("IcebergNarwhal", "Legendary", "Нарвал-айсберг", "Heavy", 44352, "46608F", V(2.993, 2.95, 3.56))
creature5("ThreeHeadSerpent", "Legendary", "Ледяной змей", "Heavy", 40704, "56B7DD", V(2.898, 3.626, 2.898))
-- D64: конец коллекции босса 5

-- Черновик «Полярного медведя» зоны 5 до D64 (заготовки без дохода): только для старых сохранений.
art("VikingFigure", 5, "Common", "Фигурка викинга", "Sculpture", "Light", "Block", "8D6E63", V(1.2, 2.2, 1.2))
art("RuneStone", 5, "Common", "Рунический камень", "Artifact", "Heavy", "Block", "8E9AA5", V(1.6, 2.8, 0.8))
art("Longship", 5, "Rare", "Ладья викингов", "Sculpture", "Medium", "Wedge", "9C6B3C", V(1.2, 1.8, 3.4))
art("IceSwan", 5, "Rare", "Ледяной лебедь", "Sculpture", "Medium", "Block", "BFE9FF", V(1.6, 2.4, 2.4))
art("NinthWave", 5, "Legendary", "Девятый вал", "Painting", "Medium", "Block", "3A8F8C", V(3.4, 2.2, 0.4),
	"Иван Айвазовский, 1850")
for _, id in { "VikingFigure", "RuneStone", "Longship", "IceSwan", "NinthWave" } do
	Items[id].legacy = true
end

-- Заготовки боссов 6–10 с названиями картин удалены (D69, 2026-11-25): «Поцелуй», «Мозаика Александра», «Звёздная
-- ночь над Роной», «Дама с единорогом». Их id в старых сохранениях загрузка пропускает (Inventory.Normalize).
-- 6. Джунгли — «Горилла»: Мезоамерика.
art("MayaVessel", 6, "Common", "Сосуд майя", "Vase", "Light", "Cylinder", "B5653A", V(2, 1.5, 1.5))
art("JadeMask", 6, "Common", "Нефритовая маска", "Mask", "Light", "Block", "3E9C6B", V(1.8, 2.2, 0.6))
art("JaguarTotem", 6, "Rare", "Тотем-ягуар", "Sculpture", "Heavy", "Block", "C98A2B", V(1.4, 3.2, 1.4))
art("FeatheredSerpent", 6, "Rare", "Пернатый змей", "Sculpture", "Medium", "Wedge", "2F9E5B", V(1.4, 1.8, 3))
art("OlmecHead", 6, "Epic", "Голова ольмеков", "Sculpture", "Heavy", "Block", "7D7A70", V(2.6, 2.8, 2.4),
	"Ольмеки, ок. 1200 до н. э.")
art("SunStone", 6, "Legendary", "Камень Солнца", "Artifact", "Heavy", "Cylinder", "A89F91", V(0.8, 3.2, 3.2),
	"Ацтеки, 1502–1521")

-- 7. Банк — «Бронированный охранник»: сокровищница.
art("SilverMedal", 7, "Common", "Серебряная медаль", "Jewel", "Light", "Cylinder", "C9CED6", V(0.4, 2, 2))
art("Candelabra", 7, "Common", "Канделябр", "Artifact", "Light", "Block", "D9B45A", V(1.6, 2.8, 1))
art("JewelCasket", 7, "Rare", "Шкатулка с самоцветами", "Jewel", "Medium", "Block", "7A1F3D", V(2.2, 1.6, 1.6))
art("GoldenGoblet", 7, "Rare", "Золотой кубок", "Jewel", "Light", "Cylinder", "E8C14A", V(2.4, 1.4, 1.4))
art("CoronationEgg", 7, "Legendary", "Коронационное яйцо", "Jewel", "Light", "Ball", "E5B93C", V(2, 2, 2),
	"Карл Фаберже, 1897")

-- 8. Вулкан — «Лавовый голем»: античность.
art("MeanderAmphora", 8, "Common", "Амфора с меандром", "Vase", "Medium", "Cylinder", "C2662D", V(2.8, 1.5, 1.5))
art("IonicColumn", 8, "Common", "Ионическая колонна", "Sculpture", "Medium", "Cylinder", "ECE6D8", V(3, 1.2, 1.2))
art("HopliteHelmet", 8, "Rare", "Шлем гоплита", "Artifact", "Medium", "Block", "B8862E", V(1.6, 2.2, 1.8))
art("GreekLyre", 8, "Rare", "Лира", "Instrument", "Light", "Block", "C69C52", V(1.8, 2.6, 0.5))
art("WingedVictory", 8, "Legendary", "Ника Самофракийская", "Sculpture", "Heavy", "Block", "F2EEE6", V(2.6, 3.4, 1.8),
	"Греция, ок. 190 до н. э.")
art("AgamemnonMask", 8, "Legendary", "Маска Агамемнона", "Mask", "Medium", "Block", "E6B83A", V(2, 2.4, 0.8),
	"Микены, ок. 1550 до н. э.")

-- 9. Космопорт — «Пришелец-генерал»: небо и звёзды.
art("SaturnModel", 9, "Common", "Модель Сатурна", "Artifact", "Light", "Ball", "E3C07A", V(2, 2, 2))
art("Meteorite", 9, "Common", "Метеорит на подставке", "Artifact", "Medium", "Ball", "5B4E4A", V(1.8, 1.8, 1.8))
art("Astrolabe", 9, "Rare", "Астролябия", "Instrument", "Light", "Cylinder", "C49A3A", V(0.4, 2.4, 2.4))
art("BrassTelescope", 9, "Rare", "Латунный телескоп", "Instrument", "Medium", "Cylinder", "B5893A", V(3.2, 0.9, 0.9))
art("PragueOrloj", 9, "Legendary", "Пражские куранты", "Artifact", "Heavy", "Cylinder", "2E5D9F", V(0.8, 3, 3),
	"Микулаш из Кадани, 1410")

-- 10. Замок — «Король-дракон»: королевская коллекция.
art("CrestGoblet", 10, "Common", "Кубок с гербом", "Artifact", "Light", "Cylinder", "9AA3AD", V(2, 1.2, 1.2))
art("DragonShield", 10, "Common", "Щит с драконом", "Artifact", "Medium", "Block", "B3261E", V(2.4, 2.8, 0.5))
art("SwordInStone", 10, "Rare", "Меч в камне", "Artifact", "Heavy", "Block", "7C7F86", V(1.8, 3.2, 1.8))
art("MiniThrone", 10, "Rare", "Малый трон", "Artifact", "Heavy", "Block", "8E1F2F", V(2, 3, 2))
art("MonomakhCap", 10, "Legendary", "Шапка Мономаха", "Jewel", "Medium", "Cylinder", "D4A23A", V(2.2, 2, 2),
	"Русь, XIII–XIV века")
-- «Мона Лиза» черновика босса 10 убрана (D42): это произведение — в коллекции босса 2, id MonaLisa теперь его.

return Items
