-- Точка входа клиента: запускает контроллеры. Клиент только показывает и отправляет намерения.
-- Зависит от Controllers/*, Shared/LegoMaterial.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Controllers = script.Parent:WaitForChild("Controllers")

-- LEGO-пупырышки на всём Plastic (D13): замена материала действует только у того, кто её включил.
task.spawn(require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("LegoMaterial")).Apply)
-- Порядок загрузки ассетов (материалы мира → рядом с игроком → остальное), без ожидания: отдельный поток.
require(Controllers:WaitForChild("AssetLoaderController")).Start()

require(Controllers:WaitForChild("UprightController")).Init() -- D128: персонаж не падает
require(Controllers:WaitForChild("ArrivalController")).Init() -- D120: камера при входе в свой музей
require(Controllers:WaitForChild("NotifyController")).Init()
require(Controllers:WaitForChild("LocLabelController")).Init() -- D105: надписи в мире со вставками
require(Controllers:WaitForChild("CarryController")).Init()
require(Controllers:WaitForChild("InventoryController")).Init()
require(Controllers:WaitForChild("MuseumPromptController")).Init()
require(Controllers:WaitForChild("PresentationController")).Init()
require(Controllers:WaitForChild("GymController")).Init()
require(Controllers:WaitForChild("TrainingController")).Init()
require(Controllers:WaitForChild("TimeController")).Init()
require(Controllers:WaitForChild("BossAnimController")).Init()
require(Controllers:WaitForChild("BossVolleyController")).Init() -- босс 10: эффекты магического залпа
require(Controllers:WaitForChild("BossAuraController")).Init() -- босс 10: прототип ауры C.1 (только по атрибуту)
require(Controllers:WaitForChild("PlayerSwingController")).Init() -- анимация автоудара (пока без анимации)
require(Controllers:WaitForChild("ZoneController")).Init()
require(Controllers:WaitForChild("AnnounceController")).Init() -- D100: «поймал Легендарного» вверху
require(Controllers:WaitForChild("MonsterLightController")).Init() -- свет у монстра в руках в тёмной зоне (D110)
require(Controllers:WaitForChild("ZoneAtmosphereController")).Init() -- свет по зонам и сияние «Ледника»
require(Controllers:WaitForChild("RaidNightController")).Init() -- D119: строка и синее небо Судной ночи
require(Controllers:WaitForChild("DevCanyonController")).Init() -- кадры сравнения каньонов 1–4 (только Studio)
require(Controllers:WaitForChild("SlotGlowController")).Init() -- D71: пульсация подсветки постаментов
require(Controllers:WaitForChild("ShopIdleController")).Init() -- D106: дыхание фигурок лавок
require(Controllers:WaitForChild("OwnerTagController")).Init()
require(Controllers:WaitForChild("RaidSignController")).Init() -- D126: знак над чужим музеем в Судную ночь
require(Controllers:WaitForChild("ItemLabelController")).Init()
require(Controllers:WaitForChild("PvpController")).Init()
require(Controllers:WaitForChild("DefenseController")).Init()
require(Controllers:WaitForChild("ThiefMarkerController")).Init() -- D112: метка над вором у хозяина
require(Controllers:WaitForChild("ShopController")).Init() -- D55: магазин Ловибумов
require(Controllers:WaitForChild("MuseumUpgradeController")).Init() -- D56: улучшение музея
require(Controllers:WaitForChild("CreatureController")).Init() -- D55: живые существа
require(Controllers:WaitForChild("CatchController")).Init() -- D55: мини-игра поимки (ловящий)
require(Controllers:WaitForChild("LovibumFxController")).Init() -- D55: эффекты поимки у всех рядом
require(Controllers:WaitForChild("MusicController")).Init() -- музыка лобби и броска (по образцу владельца)
require(Controllers:WaitForChild("ThrowController")).Init() -- D75: бросок вдаль с края обрыва
require(Controllers:WaitForChild("HatchController")).Init() -- D130: закрытый Ловибум до вылупления
require(Controllers:WaitForChild("ToCannonController")).Init() -- D116: кнопка «To Cannon» — перенос к пушке
require(Controllers:WaitForChild("SettingsController")).Init() -- D80: «Настройки» — меньше вспышек и тряски
require(Controllers:WaitForChild("DevMonsterController")).Init() -- пробные монстры D107 (только Studio, DevTools «Monster»)
require(Controllers:WaitForChild("DevStageController")).Init() -- записи монстров D78 (только Studio, DevTools)
require(Controllers:WaitForChild("ThrowFlightController")).Init() -- D75: чужие полёты (Ловибум, след, ник)
require(Controllers:WaitForChild("TutorialController")).Init() -- D55: обучение новичка
require(Controllers:WaitForChild("RaidHintController")).Init() -- D119: первая Судная ночь новичка, линия вора
require(Controllers:WaitForChild("GoalController")).Init() -- D123: строка цели после обучения
require(Controllers:WaitForChild("OwnerTestController")).Init() -- кнопка «Тест» владельца (только DEV-место)
require(Controllers:WaitForChild("MuseumVisualController")).Init()
require(Controllers:WaitForChild("FarWallController")).Init() -- D117: лист в задней стене музея ×3
require(Controllers:WaitForChild("PlinthDustController")).Init() -- D118: пыль, когда Легендарный у входа меняет место
require(Controllers:WaitForChild("MuseumCameraController")).Init()
