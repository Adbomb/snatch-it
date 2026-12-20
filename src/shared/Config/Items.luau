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
	stage: number?, -- новый монстр зоны (D107): своя ступень биома 1–4; рост и лицо — по редкости особи (Shared/MonsterSize)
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
	collectible(2, id, rarity, displayName, "Creature", weight, income, color, size, "Flea Market find")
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
	collectible(1, id, rarity, displayName, "Creature", weight, income, color, size, "Junkyard creature")
end

-- D78: коллекция Свалки (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature1("JunkTireTurtle", "Common", "Tire Tortoise", "Heavy", 12, "3B414E", V(3.226, 2.455, 3.658))
creature1("JunkCanCrab", "Common", "Can Crab", "Heavy", 15, "C3CCD6", V(3.2, 3.312, 3.446))
creature1("JunkBucketHedgehog", "Common", "Bucket Hedgehog", "Heavy", 13, "2C9DE5", V(2.909, 3.082, 3.644))
creature1("JunkKettlePlatypus", "Common", "Kettle Platypus", "Heavy", 14, "E5703F", V(2.329, 2.694, 3.592))
creature1("JunkBootDachshund", "Common", "Boot Sausage Dog", "Heavy", 11, "EAB332", V(1.412, 1.778, 3.668))
creature1("JunkPotToad", "Common", "Pot Toad", "Heavy", 17, "3BB958", V(3.55, 3.433, 3.692))
creature1("JunkBoxCat", "Common", "Box Cat", "Medium", 12, "B48C5C", V(1.73, 3.131, 2.756))
creature1("JunkBulbChick", "Common", "Bulb Chick", "Heavy", 13, "F0CD58", V(3.045, 3.95, 2.641))
creature1("JunkForkHeron", "Common", "Fork Heron", "Heavy", 10, "EFEDE7", V(1.828, 3.702, 3.615))
creature1("JunkSpringHopper", "Common", "Spring Hopper", "Heavy", 16, "64AD32", V(2.714, 3.391, 3.288))
creature1("JunkToasterBulldog", "Common", "Toaster Bulldog", "Medium", 14, "D73D39", V(3, 2.989, 2.172))
creature1("JunkVacuumAnteater", "Common", "Vacuum Anteater", "Heavy", 17, "6A46B2", V(2.047, 2.587, 3.63))
creature1("JunkFridgeBear", "Rare", "Fridge Bear", "Heavy", 49, "8DD0BE", V(2.668, 3.528, 1.691))
creature1("JunkWasherOwl", "Rare", "Washer Owl", "Heavy", 42, "F1ECDF", V(3.283, 4.23, 2.72))
creature1("JunkArmchairHippo", "Rare", "Armchair Hippo", "Heavy", 46, "3D938F", V(2.44, 2.668, 3.449))
creature1("JunkBathCroc", "Rare", "Bathtub Croc", "Heavy", 53, "F3F0E6", V(2.152, 2.58, 3.612))
creature1("JunkIronRhino", "Rare", "Iron Rhino", "Heavy", 40, "548FC5", V(2.036, 2.58, 3.233))
creature1("JunkUmbrellaBat", "Rare", "Umbrella Bat", "Heavy", 36, "D8363B", V(3.687, 4.295, 2.167))
creature1("JunkLampFlamingo", "Rare", "Lamp Flamingo", "Heavy", 44, "E688A1", V(1.695, 4.222, 2.257))
creature1("JunkBarrelBeetle", "Rare", "Barrel Beetle", "Heavy", 39, "9A632C", V(3.373, 2.604, 3.48))
creature1("JunkMowerRam", "Rare", "Mower Ram", "Heavy", 48, "53A83E", V(2.613, 2.611, 3.639))
creature1("JunkScoopRex", "Epic", "Scoop Rex", "Heavy", 186, "DB9F22", V(1.538, 3.005, 3.598))
creature1("JunkCraneGiraffe", "Epic", "Crane Giraffe", "Heavy", 172, "DFA01A", V(1.08, 4.327, 3.589))
creature1("JunkPianoDachshund", "Epic", "Piano Sausage Dog", "Heavy", 164, "7E2F22", V(1.526, 2.05, 3.627))
creature1("JunkMixerArmadillo", "Epic", "Mixer Armadillo", "Heavy", 170, "BD5A1F", V(1.902, 2.506, 3.589))
creature1("JunkRadiatorCentipede", "Epic", "Radiator Centipede", "Heavy", 181, "26847F", V(2.64, 2.745, 3.503))
creature1("JunkBoatDuck", "Epic", "Boat Duck", "Heavy", 171, "8D552F", V(2.204, 3.623, 3.65))
creature1("JunkRaccoonKing", "Legendary", "Raccoon King", "Heavy", 549, "83858F", V(1.947, 4.196, 3.051))
creature1("JunkDumpsterWhale", "Legendary", "Dumpster Whale", "Heavy", 511, "3C70AE", V(3.523, 3.639, 3.56))
creature1("JunkCarBulldog", "Legendary", "Race Car Bulldog", "Heavy", 504, "369D91", V(3.093, 3.008, 3.651))
-- D78: конец коллекции Свалки

-- Прежние предметы босса 1 (народные промыслы D38): только для старых сохранений.
for _, entry in {
	{ "FolkWhistle", "Common", "Clay Whistle", "Sculpture", "Light", "Block", "E8D5B0", V(1.2, 1.6, 1.8) },
	{ "PaintedTray", "Common", "Painted Tray", "Artifact", "Light", "Cylinder", "1E1E1E", V(0.3, 2.6, 2.6) },
	{ "NestingDoll", "Rare", "Giant Nesting Doll", "Sculpture", "Medium", "Ball", "D93A3A", V(2.2, 2.2, 2.2) },
	{ "RockingHorse", "Rare", "Rocking Horse", "Sculpture", "Medium", "Wedge", "F2A93B", V(1.4, 2, 2.8) },
} do
	art(entry[1], 1, entry[2], entry[3], entry[4], entry[5], entry[6], entry[7], entry[8])
	Items[entry[1]].legacy = true
end

-- 2. Барахолка — «Торговец-громила»: «Музей безумных находок» (D42), 12 Common, 10 Rare, 8 Epic. Доход —
-- предварительный баланс, не утверждён. №20 и №22 — золотой микрофон и золотой геймпад вместо исключённых картин.
-- Common
creature2("GoldenBanana", "Common", "Golden Banana", "Light", 34, "E2B22E", V(3.247, 3.989, 2.66))
creature2("CursedTV", "Common", "Cursed TV", "Medium", 38, "C46624", V(3.153, 4.311, 3.237))
find("UfoJar", "Common", "UFO in a Jar", "Artifact", "Light", 42, "A8E6F0", V(1.88, 3.1, 2.01), "Flea Market find")
find("AstroCat", "Common", "Astro Cat", "Sculpture", "Medium", 40, "EEF0F3", V(2.24, 3.14, 2), "Flea Market find")
-- D96: «НЛО в банке» и «Кот в шлеме» уходят в Космопорт (D94) — больше не выпадают, у кого есть — остаются; их места
-- в Барахолке — швейная машинка и фотоаппарат-гармошка (доход — прежний, до этапа экономики)
Items.UfoJar.noDrop = true
Items.AstroCat.noDrop = true
creature2("SewingMachine", "Common", "Sewing Machine", "Medium", 42, "5EBEA4", V(1.444, 3.04, 2.58))
creature2("BellowsCamera", "Common", "Bellows Camera", "Light", 40, "825A3A", V(1.24, 3.148, 2.11))
-- D97: «Сказочный гриб» (id FairyMushroom; до D97 — MagicMushroom, «Магический гриб»: у прежнего имени в
-- английском значение наркотика). Старые записи профилей переводит Config/ItemRenames при загрузке.
creature2("FairyMushroom", "Common", "Fairy Mushroom", "Light", 36, "8543C8", V(2.84, 3.943, 2.946))
creature2("LivingCassette", "Common", "Living Cassette", "Light", 33, "2E2F37", V(2.62, 3.369, 2.317))
creature2("TrophyBurger", "Common", "Trophy Burger", "Medium", 35, "B67D20", V(2.92, 3.603, 2.17))
creature2("CrystalHotDog", "Common", "Crystal Hot Dog", "Light", 39, "FC638A", V(2.132, 2.157, 3.425))
creature2("RoboDuck", "Common", "Robo Duckling", "Light", 41, "F5C92C", V(2.061, 3.765, 2.717))
creature2("MagicSoda", "Common", "Magic Soda", "Light", 32, "C4348B", V(1.312, 3.954, 3.108))
creature2("MonsterRadio", "Common", "Monster Radio", "Medium", 37, "C42F26", V(3.072, 3.436, 3.024))
creature2("PocketSafe", "Common", "Pocket Safe", "Heavy", 44, "2E4F7C", V(3.101, 2.936, 2.665))
-- Rare
creature2("MimicChest", "Rare", "Mimic Chest", "Heavy", 120, "814A26", V(2.16, 2.582, 1.855))
creature2("PortalMirror", "Rare", "Portal Mirror", "Medium", 128, "582E9C", V(1.72, 3.43, 1.31))
creature2("AllSeeingEye", "Rare", "All-Seeing Eye", "Medium", 115, "EEEBF4", V(1.627, 3.447, 2.403))
creature2("RoyalDuck", "Rare", "Royal Duck", "Medium", 110, "F2C62B", V(1.54, 3.09, 2.35))
creature2("MonsterFlower", "Rare", "Monster Flower", "Medium", 112, "954E2F", V(1.511, 3.397, 1.26))
creature2("WorldInBottle", "Rare", "World in a Bottle", "Medium", 125, "7DC8DC", V(1.686, 2.553, 2.93))
find("MonaLisa", "Rare", "Mona Lisa", "Painting", "Medium", 150, "E8B530", V(3.18, 4.73, 1.28),
	"Leonardo da Vinci, 1503–1506")
creature2("GoldenMic", "Rare", "Golden Mic", "Light", 140, "C19429", V(1.15, 3.077, 1.884))
find("VanGoghSelfPortrait", "Rare", "Van Gogh Portrait", "Painting", "Medium", 132, "2F5BD8", V(3.28, 3.53,
	1.8), "Vincent van Gogh, 1887")
creature2("GoldenGamepad", "Rare", "Golden Gamepad", "Medium", 136, "EEBF31", V(2.16, 2.525, 1.774))
-- Epic
creature2("GoldenThrone", "Legendary", "Golden Throne", "Heavy", 480, "E9BB2E", V(1.478, 2.83, 1.266))
creature2("BlackCatIdol", "Epic", "Black Cat Idol", "Medium", 440, "24212C", V(1.237, 2.739, 2.285))
creature2("CrystalDino", "Legendary", "Crystal Dino", "Heavy", 520, "56D0E6", V(0.911, 2.709, 3.152))
creature2("PrizeMachine", "Epic", "Prize Machine", "Heavy", 460, "C23128", V(1.443, 3.44, 1.128))
find("PocketDragon", "Epic", "Pocket Dragon", "Sculpture", "Medium", 540, "3FBF5A", V(2.84, 2.42, 1.79),
	"Flea Market find")
creature2("NeonHeart", "Epic", "Neon Heart", "Medium", 420, "ED377D", V(2.604, 2.585, 1.827))
find("SpaceHelmet", "Epic", "Giant Space Helmet", "Artifact", "Medium", 450, "EEF0F3", V(2.52, 3.44,
	2.34), "Flea Market find")
creature2("ChaosCrown", "Legendary", "Dark Chaos Crown", "Medium", 600, "6F2680", V(1.951, 2.738, 1.715))
-- D96: «Портативный дракон» и «Космический шлем» уходят в Замок и Космопорт (D94) — больше не выпадают, у кого есть —
-- остаются; их места в Барахолке — Самовар и Поющий граммофон (доход — прежний, до этапа экономики; id граммофона
-- не Gramophone — он занят прежним предметом коллекции)
Items.PocketDragon.noDrop = true
Items.SpaceHelmet.noDrop = true
creature2("Samovar", "Epic", "Samovar", "Medium", 450, "AF5B32", V(2.24, 2.672, 1.874))
creature2("SingingGramophone", "Epic", "Singing Gramophone", "Medium", 540, "E9C244", V(1.912, 2.73, 1.355))
-- D96: «Снежный шар» — шестая находка Epic на место «ван Гога» (стеклянный шар со снегом и домиком, без мистики;
-- доход — предварительный, по нижней Epic Барахолки, до этапа экономики). Корона хаоса, Золотой трон и Кристальный
-- динозавр — Legendary (D95: 12/9/6/3)
creature2("SnowGlobe", "Epic", "Snow Globe", "Medium", 420, "ECF4F9", V(1.465, 2.558, 1.465))
-- D95: картины с людьми убраны (D69) — не выпадают, у кого есть — остаются; взамен «Рама-краб» и ещё одна находка
Items.MonaLisa.legacy = true
Items.VanGoghSelfPortrait.legacy = true
-- D96: «Рама-краб» — пустая позолоченная рама на крабьих ножках, без изображения (на место «Моны Лизы»; доход —
-- прежний, до этапа экономики)
creature2("FrameCrab", "Rare", "Frame Crab", "Medium", 150, "F0C849", V(3.528, 3.403, 1.421))

-- Черновик-антиквариат босса 2 до D42: только для старых сохранений.
art("PorcelainDog", 2, "Common", "Porcelain Puppy", "Sculpture", "Light", "Block", "F5F0E6", V(1.4, 1.8, 1.8))
art("MantelClock", 2, "Common", "Mantel Clock", "Artifact", "Light", "Block", "8A5A2B", V(2, 2, 1))
art("Gramophone", 2, "Rare", "Gramophone", "Instrument", "Medium", "Wedge", "C9A227", V(2, 2.6, 2.4))
art("MusicBox", 2, "Rare", "Music Box", "Artifact", "Light", "Block", "6B2E5F", V(2, 1.4, 1.4))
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
	collectible(3, id, rarity, displayName, "Creature", weight, income, color, size, "Subway creature")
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
	collectible(4, id, rarity, displayName, "Creature", weight, income, color, size, "Desert creature")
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
	collectible(5, id, rarity, displayName, "Creature", weight, income, color, size, "Glacier creature")
end

-- D55: коллекция босса 3 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature("LiveCheeseMonster", "Common", "Cheese Wedge", "Medium", 110, "EAA92B", V(2.8, 2.33, 1.405))
creature("PizzaRat", "Common", "Pizza Rat", "Heavy", 104, "E1B04C", V(3.393, 1.718, 3.42))
creature("RunawayTicket", "Common", "Runaway Ticket", "Medium", 98, "F7D974", V(2.96, 2.416, 1.321))
creature("RatKnight", "Common", "Rat Knight", "Medium", 95, "ACB3C0", V(2.401, 2.911, 2.066))
creature("MutantSoda", "Common", "Mutant Soda", "Medium", 108, "2DAD58", V(2.2, 2.6, 2.188))
creature("SubwaySnail", "Common", "Subway Snail", "Medium", 112, "2A609E", V(2.859, 1.848, 2.135))
creature("WalkingSuitcase", "Common", "Walking Suitcase", "Medium", 100, "E45946", V(2.201, 2.02, 1.245))
creature("AngryAlarmClock", "Common", "Angry Alarm Clock", "Medium", 115, "DB6336", V(1.942, 2.821, 1.125))
creature("SneakerTenant", "Common", "Sneaky Sneaker", "Heavy", 102, "D13439", V(3.22, 2.623, 2.076))
creature("DuckInspector", "Common", "Duck Inspector", "Light", 118, "E4BC37", V(2.146, 2.13, 2.196))
creature("PanicCone", "Common", "Panic Cone", "Medium", 120, "EAEBE4", V(2.14, 2.74, 1.78))
creature("CheeseSkater", "Common", "Cheese Skater", "Medium", 125, "BDBFC8", V(2.6, 2.163, 1.545))
creature("DevourerVending", "Rare", "Munch Machine", "Heavy", 380, "C62936", V(3.654, 4.172, 3.394))
creature("RoyalRatTrain", "Rare", "Royal Rat Train", "Medium", 340, "9F2E4E", V(2.914, 2.32, 1.95))
creature("BuffRat", "Rare", "Buff Rat", "Heavy", 320, "7486B3", V(3.11, 3.533, 1.798))
creature("TrashGobbler", "Rare", "Trash Gobbler", "Medium", 330, "2B67C7", V(1.96, 2.309, 1.584))
creature("RatWizard", "Rare", "Rat Wizard", "Heavy", 370, "4B2A8B", V(2.475, 3.316, 1.553))
creature("RatMimic", "Rare", "Rat Mimic", "Medium", 350, "76472A", V(2.021, 2.277, 2.643))
creature("ThreeHeadedRat", "Rare", "Three-Headed Rat", "Heavy", 345, "848DAC", V(3.114, 3.336, 2.166))
creature("TurnstileTerminator", "Rare", "Grabby Turnstile", "Heavy", 360, "283049", V(2.744, 3.28, 1.041))
creature("PizzaUfo", "Rare", "Pizza UFO", "Medium", 400, "D49B48", V(3.154, 3.108, 3.13))
creature("RubyThief", "Rare", "Ruby Thief", "Medium", 335, "4E5A6E", V(2.864, 2.65, 1.567))
creature("RatThrone", "Epic", "Rat Throne", "Heavy", 1500, "E2B734", V(3.56, 3.762, 3.56))
creature("MonsterTrain", "Epic", "Rail Centipede", "Medium", 1600, "C27129", V(3.195, 2.186, 2.181))
creature("CheeseDragon", "Epic", "Cheese Dragon", "Heavy", 1450, "EFA222", V(3.505, 3.283, 3.171))
creature("GoldenRatMech", "Epic", "Golden Rat Mech", "Heavy", 1300, "E1B42F", V(2.981, 3.795, 1.324))
creature("SubwayOctopus", "Epic", "Tunnel Octopus", "Heavy", 1400, "CA981F", V(3.5, 4.05, 3.5))
creature("D99tCrystalTurtle", "Epic", "Crystal Turtle", "Heavy", 1250, "9A5CC8", V(5.786, 5, 8.55))
creature("ClockGolem", "Epic", "Clock Golem", "Heavy", 1250, "212C57", V(3.08, 4.122, 0.961))
Items.ClockGolem.legacy = true -- заменён: D99tCrystalTurtle (D99)
creature("CheeseVaultHeart", "Epic", "Cheese Vault Heart", "Heavy", 1350, "E4B62D", V(3.321, 2.101, 2.414))
creature("ThreeTailEmperor", "Epic", "Three-Tail Emperor", "Heavy", 1700, "DEB22E", V(3.5, 4.55, 3.5))
-- D55: конец коллекции босса 3
-- Новые образы Подземки (владелец 2026-11-28/29: прежние похожи на известных персонажей): Рельсовая сороконожка,
-- Сырный клин, Мусорный обжора, Автомат-пожиратель — модели scripts/blender/art_rats.py, меши и карты привязаны
-- 2026-11-29 (Open Cloud, модель 112383811653049), снова выпадают.

-- Черновик «Склада» (запасники музея, D38) до D54: только для старых сохранений.
art("CratedVase", 3, "Common", "Crated Vase", "Vase", "Medium", "Block", "B98B5B", V(2.2, 2.2, 2.2))
art("PlasterBust", 3, "Common", "Plaster Bust", "Sculpture", "Medium", "Block", "EDEDED", V(1.6, 2.4, 1.4))
art("KnightArmor", 3, "Rare", "Knight Armor", "Sculpture", "Heavy", "Block", "A8B2BD", V(1.8, 3.4, 1.4))
art("BronzeHorse", 3, "Rare", "Bronze Horse", "Sculpture", "Heavy", "Wedge", "8C6A3D", V(1.4, 2.4, 3))
for _, id in { "CratedVase", "PlasterBust", "KnightArmor", "BronzeHorse" } do
	Items[id].legacy = true
end

-- 4. Пустыня — «Сфинкс-лежебока»: 30 живых существ (D57 — каталог и доходы, D58 — веса и подставки).
-- D57: коллекция босса 4 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature4("CactusBoxer", "Common", "Cactus Boxer", "Medium", 386, "3BA245", V(2.48, 2.384, 1.975))
creature4("FloppyFennec", "Common", "Floppy Fennec", "Medium", 328, "DCB365", V(1.921, 3.083, 1.369))
creature4("TumbleweedRunner", "Common", "Tumbleweed Runner", "Medium", 312, "B18437", V(1.967, 2.448, 2.017))
creature4("CanteenCamel", "Common", "Canteen Camel", "Medium", 376, "D2A46A", V(1.444, 3.631, 3.418))
creature4("DuneTurtle", "Common", "Dune Turtle", "Medium", 336, "E79F61", V(2.12, 1.392, 2.389))
creature4("UmbrellaLizard", "Common", "Umbrella Lizard", "Medium", 352, "FCFAF1", V(2.218, 2.511, 1.74))
creature4("MelonArmadillo", "Common", "Melon Armadillo", "Medium", 304, "489C3F", V(1.76, 1.361, 2.66))
creature4("StrawSnake", "Common", "Straw Snake", "Light", 344, "6D4122", V(2.177, 1.839, 1.371))
creature4("DropBeetle", "Common", "Droplet Beetle", "Light", 320, "3FC0D0", V(1.521, 2.046, 1.53))
creature4("MeerkatLookout", "Common", "Meerkat Lookout", "Light", 360, "CB9C56", V(1.484, 2.06, 2.193))
creature4("CanScorpion", "Common", "Sprinkler Scorpion", "Light", 402, "EA7A25", V(3.24, 3.8, 3.468))
creature4("SandChick", "Common", "Sand Chick", "Medium", 368, "EDC553", V(1.426, 3.1, 1.66))
creature4("AquariumCamel", "Rare", "Aquarium Camel", "Medium", 1220, "E0A351", V(2.868, 2.876, 1.228))
creature4("CactusAcrobats", "Rare", "Cactus Acrobats", "Heavy", 1160, "399E3F", V(1.507, 3.301, 1.34))
creature4("DrillWorm", "Rare", "Drill Worm", "Light", 1040, "BE5932", V(2, 1.721, 1.994))
creature4("FanVulture", "Rare", "Fan Vulture", "Medium", 1190, "8147B7", V(2.863, 2.24, 1.615))
creature4("CobraFountain", "Rare", "Fountain Cobra", "Medium", 1130, "D8C090", V(2.08, 2.416, 2.08))
creature4("DustDevil", "Rare", "Dust Devil", "Medium", 1070, "F6DDA8", V(2.603, 2.383, 2.196))
creature4("KaleidoChameleon", "Rare", "Kaleido Chameleon", "Medium", 1100, "D4AF35", V(2.673, 1.948, 0.82))
creature4("FennecRiddler", "Rare", "Riddle Fennec", "Heavy", 1250, "E29736", V(3.066, 3.894, 1.98))
creature4("MirageFish", "Rare", "Mirage Fish", "Light", 1010, "37C4CF", V(2.139, 2.362, 1.12))
creature4("DuneWhale", "Epic", "Dune Whale", "Medium", 4100, "E6CE98", V(2.841, 2.81, 2.66))
creature4("IslandTurtle", "Epic", "Island Turtle", "Medium", 5200, "349CCD", V(2.621, 2.07, 2.97))
creature4("BlazeOstrich", "Epic", "Blaze Ostrich", "Heavy", 4500, "D83B2B", V(2.393, 3.433, 2.483))
creature4("CloudCamel", "Epic", "Cloud Camel", "Heavy", 4900, "E2A355", V(2.889, 3.536, 1.7))
creature4("CrystalScorpion", "Epic", "Crystal Scorpion", "Medium", 4720, "D59931", V(2.12, 2.544, 2.055))
creature4("GiantCactus", "Epic", "Giant Cactus", "Heavy", 4300, "287B33", V(2.07, 3.367, 1.019))
creature4("SpringAntelope", "Legendary", "Spring Antelope", "Heavy", 12700, "E4E1DA", V(2.679, 3.409, 1.741))
creature4("PuzzlePhoenix", "Legendary", "Puzzle Phoenix", "Medium", 13880, "F1A533", V(2.776, 2.69, 2.126))
creature4("TornadoKing", "Legendary", "Tornado King", "Heavy", 15000, "5349A1", V(3.077, 4.04, 2.24))
-- D57: конец коллекции босса 4

-- Черновик «Древнего Египта» зоны 4 до D57 (заготовки без дохода): только для старых сохранений.
art("CanopicJar", 4, "Common", "Canopic Jar", "Vase", "Light", "Cylinder", "D9C7A1", V(2.2, 1.3, 1.3))
art("ScarabAmulet", 4, "Common", "Scarab Amulet", "Jewel", "Light", "Ball", "1F8A70", V(1.6, 1.6, 1.6))
art("BastetCat", 4, "Rare", "Bastet Cat Statue", "Sculpture", "Medium", "Block", "23262B", V(1.2, 2.8, 1.6))
art("GoldenAnkh", 4, "Rare", "Golden Ankh", "Jewel", "Light", "Block", "E3B341", V(1.6, 2.6, 0.5))
art("Nefertiti", 4, "Legendary", "Nefertiti Bust", "Sculpture", "Medium", "Block", "2C6EB5", V(1.6, 3, 1.8),
	"Thutmose, c. 1345 BC")
for _, id in { "CanopicJar", "ScarabAmulet", "BastetCat", "GoldenAnkh", "Nefertiti" } do
	Items[id].legacy = true
end

-- 5. Ледник — «Йети-коллекционер»: 30 живых существ (D64 — каталог docs/BOSS5_CATALOG.md, доходы по ступени 3.2, вес D58).
-- D64: коллекция босса 5 (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature5("PenguinGiraffe", "Common", "Penguin Giraffe", "Heavy", 1280, "243666", V(1.639, 4.289, 1.441))
creature5("SnowSlime", "Common", "Snow Slime", "Medium", 1150, "8CDCFB", V(2.624, 2.145, 2.436))
creature5("TwoHeadFox", "Common", "Two-Headed Fox", "Light", 1200, "D6D9DF", V(2.006, 2.14, 1.986))
creature5("FluffCyclops", "Common", "Fluffy Cyclops", "Heavy", 1230, "AD83E3", V(2.4, 3.44, 2.145))
creature5("MustacheWalrus", "Common", "Mustache Walrus", "Medium", 1180, "BB805C", V(2.879, 2.322, 2.826))
creature5("SealCaterpillar", "Common", "Seal Caterpillar", "Heavy", 1020, "A0AEC1", V(1.264, 1.556, 3.228))
creature5("HedgeOwl", "Common", "Hedgehowl", "Medium", 1070, "9F7049", V(2.565, 2.382, 2.35))
creature5("IceCrab", "Common", "Ice Floe Crab", "Medium", 1120, "E25338", V(3.128, 1.776, 2.91))
creature5("SkiEarHare", "Common", "Ski Hare", "Medium", 1110, "E0E4EB", V(1.19, 2.302, 3.069))
creature5("SnowWorm", "Common", "Snow Worm", "Medium", 1000, "DADFE8", V(2.509, 2.027, 2.176))
creature5("WalkingFish", "Common", "Walking Fish", "Medium", 970, "81998C", V(1.525, 2.31, 3.15))
creature5("AntlerFawn", "Common", "Antler Fawn", "Heavy", 1050, "EFDFBE", V(3.099, 3.281, 2.303))
creature5("SpringMammoth", "Rare", "Bouncy Mammoth", "Heavy", 3900, "BB6E39", V(1.521, 2.305, 3.324))
creature5("AccordionBear", "Rare", "Accordion Bear", "Heavy", 3710, "F0F4FB", V(1.138, 1.45, 3.202))
creature5("IceSpider", "Rare", "Ice Spider", "Medium", 3810, "E5E9EF", V(2.911, 1.786, 2.405))
creature5("LeggedNarwhal", "Rare", "Narwhal on Legs", "Heavy", 3615, "6277A4", V(1.806, 1.587, 3.403))
creature5("PenguinStack", "Rare", "Penguin Stack", "Medium", 4000, "949DB4", V(2.762, 2.454, 1.13))
creature5("SwivelOwl", "Rare", "Spinny Owl", "Medium", 3420, "BBBFC9", V(1.56, 2.791, 1.62))
creature5("WalkingJelly", "Rare", "Walking Jelly", "Heavy", 3330, "ED93C6", V(3.484, 2.692, 3.053))
creature5("ElephantSeal", "Rare", "Balloon Seal", "Heavy", 3520, "907A6A", V(2.012, 1.875, 3.418))
creature5("ToothBeaver", "Rare", "Toothy Beaver", "Medium", 3230, "7F5237", V(1.36, 2.164, 2.386))
creature5("WingedWalrus", "Epic", "Winged Walrus", "Medium", 15100, "AD7350", V(2.639, 2.958, 2.55))
creature5("OwlTotem", "Epic", "Owl Totem", "Heavy", 16600, "4871C6", V(1.458, 3.842, 1.375))
creature5("NestDeer", "Epic", "Nest Deer", "Heavy", 12720, "A27044", V(2.191, 3.699, 3.04))
creature5("GiantPenguin", "Epic", "Giant Penguin", "Heavy", 13800, "233565", V(3.377, 3.222, 2.492))
creature5("BallBear", "Epic", "Ball Bear", "Medium", 15700, "E4E8EF", V(3.196, 3.11, 2.971))
creature5("StiltWhale", "Epic", "Stilt Whale", "Heavy", 14784, "364F95", V(2.13, 4.223, 2.559))
creature5("YetiCub", "Legendary", "Collector Cub", "Heavy", 48000, "E7EAF1", V(2.401, 3.205, 1.919))
creature5("IcebergNarwhal", "Legendary", "Iceberg Narwhal", "Heavy", 44352, "46608F", V(2.993, 2.95, 3.56))
creature5("ThreeHeadSerpent", "Legendary", "Ice Serpent", "Heavy", 40704, "56B7DD", V(2.898, 3.626, 2.898))
-- D64: конец коллекции босса 5

-- Черновик «Полярного медведя» зоны 5 до D64 (заготовки без дохода): только для старых сохранений.
art("VikingFigure", 5, "Common", "Viking Figure", "Sculpture", "Light", "Block", "8D6E63", V(1.2, 2.2, 1.2))
art("RuneStone", 5, "Common", "Rune Stone", "Artifact", "Heavy", "Block", "8E9AA5", V(1.6, 2.8, 0.8))
art("Longship", 5, "Rare", "Viking Longship", "Sculpture", "Medium", "Wedge", "9C6B3C", V(1.2, 1.8, 3.4))
art("IceSwan", 5, "Rare", "Ice Swan", "Sculpture", "Medium", "Block", "BFE9FF", V(1.6, 2.4, 2.4))
art("NinthWave", 5, "Legendary", "The Ninth Wave", "Painting", "Medium", "Block", "3A8F8C", V(3.4, 2.2, 0.4),
	"Ivan Aivazovsky, 1850")
for _, id in { "VikingFigure", "RuneStone", "Longship", "IceSwan", "NinthWave" } do
	Items[id].legacy = true
end

-- Заготовки боссов 6–10 с названиями картин удалены (D69, 2026-11-25): «Поцелуй», «Мозаика Александра», «Звёздная
-- ночь над Роной», «Дама с единорогом». Их id в старых сохранениях загрузка пропускает (Inventory.Normalize).
-- 6. Джунгли — «Горилла»: Мезоамерика.
art("MayaVessel", 6, "Common", "Maya Vessel", "Vase", "Light", "Cylinder", "B5653A", V(2, 1.5, 1.5))
art("JadeMask", 6, "Common", "Jade Mask", "Mask", "Light", "Block", "3E9C6B", V(1.8, 2.2, 0.6))
art("JaguarTotem", 6, "Rare", "Jaguar Totem", "Sculpture", "Heavy", "Block", "C98A2B", V(1.4, 3.2, 1.4))
art("FeatheredSerpent", 6, "Rare", "Feathered Serpent", "Sculpture", "Medium", "Wedge", "2F9E5B", V(1.4, 1.8, 3))
art("OlmecHead", 6, "Epic", "Olmec Head", "Sculpture", "Heavy", "Block", "7D7A70", V(2.6, 2.8, 2.4),
	"Olmec, c. 1200 BC")
art("SunStone", 6, "Legendary", "Sun Stone", "Artifact", "Heavy", "Cylinder", "A89F91", V(0.8, 3.2, 3.2),
	"Aztec, 1502–1521")

-- 7. Банк — «Бронированный охранник»: сокровищница.
art("SilverMedal", 7, "Common", "Silver Medal", "Jewel", "Light", "Cylinder", "C9CED6", V(0.4, 2, 2))
art("Candelabra", 7, "Common", "Candelabra", "Artifact", "Light", "Block", "D9B45A", V(1.6, 2.8, 1))
art("JewelCasket", 7, "Rare", "Jewel Box", "Jewel", "Medium", "Block", "7A1F3D", V(2.2, 1.6, 1.6))
art("GoldenGoblet", 7, "Rare", "Golden Cup", "Jewel", "Light", "Cylinder", "E8C14A", V(2.4, 1.4, 1.4))
art("CoronationEgg", 7, "Legendary", "Coronation Egg", "Jewel", "Light", "Ball", "E5B93C", V(2, 2, 2),
	"Carl Fabergé, 1897")

-- 8. Вулкан — «Лавовый голем»: античность.
art("MeanderAmphora", 8, "Common", "Greek Key Amphora", "Vase", "Medium", "Cylinder", "C2662D", V(2.8, 1.5, 1.5))
art("IonicColumn", 8, "Common", "Ionic Column", "Sculpture", "Medium", "Cylinder", "ECE6D8", V(3, 1.2, 1.2))
art("HopliteHelmet", 8, "Rare", "Hoplite Helmet", "Artifact", "Medium", "Block", "B8862E", V(1.6, 2.2, 1.8))
art("GreekLyre", 8, "Rare", "Lyre", "Instrument", "Light", "Block", "C69C52", V(1.8, 2.6, 0.5))
art("WingedVictory", 8, "Legendary", "Winged Victory", "Sculpture", "Heavy", "Block", "F2EEE6", V(2.6, 3.4, 1.8),
	"Greece, c. 190 BC")
art("AgamemnonMask", 8, "Legendary", "Mask of Agamemnon", "Mask", "Medium", "Block", "E6B83A", V(2, 2.4, 0.8),
	"Mycenae, c. 1550 BC")

-- 9. Космопорт — «Пришелец-генерал»: небо и звёзды.
art("SaturnModel", 9, "Common", "Saturn Model", "Artifact", "Light", "Ball", "E3C07A", V(2, 2, 2))
art("Meteorite", 9, "Common", "Meteorite on Stand", "Artifact", "Medium", "Ball", "5B4E4A", V(1.8, 1.8, 1.8))
art("Astrolabe", 9, "Rare", "Astrolabe", "Instrument", "Light", "Cylinder", "C49A3A", V(0.4, 2.4, 2.4))
art("BrassTelescope", 9, "Rare", "Brass Telescope", "Instrument", "Medium", "Cylinder", "B5893A", V(3.2, 0.9, 0.9))
art("PragueOrloj", 9, "Legendary", "Prague Clock", "Artifact", "Heavy", "Cylinder", "2E5D9F", V(0.8, 3, 3),
	"Mikuláš of Kadaň, 1410")

-- 10. Замок — «Король-дракон»: королевская коллекция.
art("CrestGoblet", 10, "Common", "Crest Goblet", "Artifact", "Light", "Cylinder", "9AA3AD", V(2, 1.2, 1.2))
art("DragonShield", 10, "Common", "Dragon Shield", "Artifact", "Medium", "Block", "B3261E", V(2.4, 2.8, 0.5))
art("SwordInStone", 10, "Rare", "Sword in the Stone", "Artifact", "Heavy", "Block", "7C7F86", V(1.8, 3.2, 1.8))
art("MiniThrone", 10, "Rare", "Small Throne", "Artifact", "Heavy", "Block", "8E1F2F", V(2, 3, 2))
art("MonomakhCap", 10, "Legendary", "Cap of Monomakh", "Jewel", "Medium", "Cylinder", "D4A23A", V(2.2, 2, 2),
	"Rus, 13th–14th c.")
-- «Мона Лиза» черновика босса 10 убрана (D42): это произведение — в коллекции босса 2, id MonaLisa теперь его.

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
	collectible(boss, id, "Common", displayName, "Creature", "Heavy", income, color, size, "Zone monster")
	Items[id].stage = stage
end

-- D107: новые монстры зон (сгенерировано scripts/creature_rigs_to_luau.py — руками не править)
creature107("Z1CanopyJackalope", 1, 1, "Canopy Jackalope", 13.7, "E2D4B6", V(4.028, 5, 3.905))
Items.Z1CanopyJackalope.noDrop = true
creature107("Z1BloomtailPeafowl", 1, 1, "Bloomtail Peafowl", 13.7, "3A9A2E", V(5.16, 5, 3.607))
Items.Z1BloomtailPeafowl.noDrop = true
creature107("Z1DaisywingDragonfly", 1, 1, "Daisywing Dragonfly", 13.7, "E0E4E9", V(7.741, 5, 9.523))
Items.Z1DaisywingDragonfly.noDrop = true
creature107("Z1GlowringAmphisbaena", 1, 1, "Glowring Amphisbaena", 13.7, "3C78A8", V(4.025, 5, 5.141))
Items.Z1GlowringAmphisbaena.noDrop = true
creature107("Z1IslebackSaur", 1, 1, "Isleback Saur", 13.7, "E8743A", V(2.377, 5, 6.886))
Items.Z1IslebackSaur.noDrop = true
creature107("Z1Glowpuff", 1, 1, "Glowpuff", 13.7, "3AA3E0", V(5.43, 5, 6.248))
Items.Z1Glowpuff.noDrop = true
creature107("Z2CactusHippo", 1, 2, "Cactus Hippo", 13.7, "ECB358", V(2.713, 5, 6.437))
Items.Z2CactusHippo.noDrop = true
creature107("Z2CactusCockatrice", 1, 2, "Cactus Cockatrice", 13.7, "5C9A2B", V(4.403, 5, 4.791))
Items.Z2CactusCockatrice.noDrop = true
creature107("Z3BlossomKirin", 1, 3, "Blossom Kirin", 13.7, "1F9C74", V(2.629, 5, 6.066))
Items.Z3BlossomKirin.noDrop = true
creature107("Z3PagodaCeratops", 1, 3, "Pagoda Ceratops", 13.7, "9E6843", V(3.363, 5, 6.453))
Items.Z3PagodaCeratops.noDrop = true
creature107("Z3BonsaiCrab", 1, 3, "Bonsai Crab", 13.7, "FA6792", V(4.94, 5, 4.899))
Items.Z3BonsaiCrab.noDrop = true
creature107("Z4MushroomToad", 1, 4, "Mushroom Toad", 13.7, "2F6488", V(4.433, 5, 4.556))
Items.Z4MushroomToad.noDrop = true
creature107("Z2SolarScarab", 1, 2, "Solar Scarab", 13.7, "1B2156", V(4.963, 5, 5.484))
Items.Z2SolarScarab.noDrop = true
creature107("Z7CloudStag", 2, 3, "Cloud Stag", 37.6, "C4AEFA", V(2.97, 5, 3.975))
Items.Z7CloudStag.noDrop = true
creature107("Z8CloudWhale", 2, 4, "Cloud Whale", 37.6, "5A97AE", V(4.63, 5, 6.922))
Items.Z8CloudWhale.noDrop = true
creature107("Z9CandleWaxBeast", 3, 1, "Candlewax Beast", 108.9, "F0DEB8", V(3.656, 5, 4.938))
Items.Z9CandleWaxBeast.noDrop = true
creature107("Z10OwlGargoyle", 3, 2, "Owl Gargoyle", 108.9, "CF3F62", V(4.514, 5, 4.45))
Items.Z10OwlGargoyle.noDrop = true
creature107("Z12GeodeBasilisk", 3, 4, "Geode Basilisk", 108.9, "948779", V(3.689, 5, 6.702))
Items.Z12GeodeBasilisk.noDrop = true
-- D107: конец списка

return Items
