-- Шаблон профиля игрока строго по DESIGN.md §2. schema = 7 (D122): сохранения начаты с нуля под новыми именами хранилищ
-- (GameConfig.Data), прежние профили не переносятся. Поля items — Shared/Inventory (D46), defense —
-- Shared/DefenseRules (D56), tutorial — Shared/TutorialRules (D55), throw — DataService.Throw. Новые поля без миграции
-- добавляет Reconcile, схема не меняется.
-- Используется DataService: новые профили и Reconcile. Ни от чего не зависит.

return {
	schema = 7,
	coins = 0,
	museumLevel = 1,
	strength = 0,
	dumbbellLevel = 1,
	items = {},
	stats = { delivered = 0 },
	-- Защита (D37, D46, D56): купленные и не установленные устройства (вид → { L<уровень музея при покупке> →
	-- количество }: устройство ставится только на музей своего уровня), устройства взлома (L<уровень музея-цели> →
	-- количество) и установленные (вид → { cycle — круг их Судной ночи, level — уровень покупки }: списаны, вернутся
	-- в запас своего уровня, если ночь не наступила).
	defense = { owned = {}, hacks = {}, installed = {} },
	-- Метки передач украденного (DESIGN §6, Util/TransferJournal): id → { uid, at }. Ушло по краже / получено кражей.
	transfersOut = {},
	transfersIn = {},
	-- Обучение новичка (D55, Shared/TutorialRules): шаг, учебное существо и его uid (защита от кражи).
	tutorial = { step = "Intro" },
	-- Выстрел (D75, D121, D122): record — рекорд дальности, м; bosses — Z<биом> → сколько поймано; bossZone — Z<биом> →
	-- лучшая зона трассы, где пойман босс (доход на крыше); bossMeter — Z<биом> → счётчик 0…1 до верного босса; roof —
	-- биом босса на крыше; lovibums — запас { Turbo, Mega, Omega } (Shared/CatchRules; Бум бесплатный); autoSell — фильтр
	-- авто-продажи { below = доход/с } или пусто (DataService.Throw проверяет запись). Записи items — с зоной поимки zone (доход, D122) и
	-- редкостью особи rarity (D100; пусто — редкость вида).
	throw = { record = 0, bosses = {}, bossZone = {}, bossMeter = {}, lovibums = {} },
	-- Магазин за Robux (D143, Shared/StoreRules): receipts — номера последних чеков; starter — Starter Pack куплен; boost —
	-- секунд ×2 денег осталось; party — секунд своего праздника осталось (недоигранное при входе уходит в boost); traps —
	-- запас ловушек { Bubble, Disco } (годятся музею любого уровня); seen — неделя, когда игрок смотрел набор выходных. Пропуска здесь не хранятся — их каждый вход спрашивают у Roblox.
	store = { receipts = {}, starter = false, boost = 0, party = 0, traps = {}, seen = 0 },
	-- Настройки игрока (D80): музыка и звуки — вкл., «Меньше вспышек» и «Меньше тряски» — выкл. Ключи этой таблицы — весь список
	-- настроек, которые клиент может менять (Services/SettingsService, DataService.SetSetting); значения — только boolean.
	Settings = { Music = true, Sounds = true, LessFlashes = false, LessShake = false },
}
