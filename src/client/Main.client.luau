-- Точка входа клиента: запускает контроллеры. Клиент только показывает и отправляет намерения.
-- Зависит от Controllers/*, Shared/LegoMaterial.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Controllers = script.Parent:WaitForChild("Controllers")

-- Запуск одного контроллера. Ошибка в нём попадает в журнал, а следующие всё равно запускаются: без этого поломка одного
-- гасила бы все, что ниже.
local function start(name: string, method: string?)
	local ok, err = xpcall(function()
		(require(Controllers:WaitForChild(name)) :: any)[method or "Init"]()
	end, debug.traceback)
	if not ok then
		task.spawn(error, ("%s failed to start: %s"):format(name, tostring(err)), 0)
	end
end

-- LEGO-пупырышки на всём Plastic (D13): замена материала действует только у того, кто её включил.
task.spawn(require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("LegoMaterial")).Apply)
-- Порядок загрузки ассетов (материалы мира → рядом с игроком → остальное), без ожидания: отдельный поток.
start("AssetLoaderController", "Start")

start("UprightController") -- D128: персонаж не падает
start("ArrivalController") -- D120: камера при входе в свой музей
start("NotifyController")
start("LocLabelController") -- D105: надписи в мире со вставками
start("CarryController")
start("InventoryController")
start("MuseumPromptController")
start("PresentationController")
start("GymController")
start("TrainingController")
start("TimeController")
start("BossAnimController")
start("BossVolleyController") -- босс 10: эффекты магического залпа
start("BossAuraController") -- босс 10: прототип ауры C.1 (только по атрибуту)
start("PlayerSwingController") -- анимация автоудара (пока без анимации)
start("ZoneController")
start("AnnounceController") -- D100: «поймал Легендарного» вверху
start("MonsterLightController") -- свет у монстра в руках в тёмной зоне (D110)
start("ZoneAtmosphereController") -- свет по зонам и сияние «Ледника»
start("RaidNightController") -- D119: строка и синее небо Судной ночи
start("DevCanyonController") -- кадры сравнения каньонов 1–4 (только Studio)
start("SlotGlowController") -- D71: пульсация подсветки постаментов
start("ShopIdleController") -- D106: дыхание фигурок лавок
start("OwnerTagController")
start("RaidSignController") -- D126: знак над чужим музеем в Судную ночь
start("ItemLabelController")
start("PvpController")
start("DefenseController")
start("SnareFxController") -- D143: пузырь и танец пойманного вора
start("VipController") -- D143: золотое имя и [VIP] в чате
start("ThiefMarkerController") -- D112: метка над вором у хозяина
start("StoreController") -- D143: магазин за Robux
start("ShopController") -- D55: магазин Ловибумов
start("MuseumUpgradeController") -- D56: улучшение музея
start("CreatureController") -- D55: живые существа
start("CatchController") -- D55: мини-игра поимки (ловящий)
start("LovibumFxController") -- D55: эффекты поимки у всех рядом
start("MusicController") -- музыка лобби и броска (по образцу владельца)
start("StormController") -- D140: гроза на весь сервер, пока кто-то бьётся с псом
start("ThrowController") -- D75: бросок вдаль с края обрыва
start("HatchController") -- D130: закрытый Ловибум до вылупления
start("ToCannonController") -- D116: кнопка «To Cannon» — перенос к пушке
start("SettingsController") -- D80: «Настройки» — меньше вспышек и тряски
start("DevMonsterController") -- пробные монстры D107 (только Studio, DevTools «Monster»)
start("DevStageController") -- записи монстров D78 (только Studio, DevTools)
start("DevWalkController") -- D133: ходьба пешком для честного прогона (только Studio)
start("HonestRunController") -- D133: самописец честного прогона (только Studio)
start("ThrowFlightController") -- D75: чужие полёты (Ловибум, след, ник)
start("TutorialController") -- D55: обучение новичка
start("RaidHintController") -- D119: первая Судная ночь новичка, линия вора
start("GoalController") -- D123: строка цели после обучения
start("OwnerTestController") -- кнопка «Тест» владельца (только DEV-место)
start("MuseumVisualController")
start("FarWallController") -- D117: лист в задней стене музея ×3
start("PlinthDustController") -- D118: пыль, когда Легендарный у входа меняет место
start("MuseumCameraController")
