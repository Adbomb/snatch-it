# Архитектура

Обновлено: 2026-11-02. Подробности решений — `DESIGN.md`.

## Сборка
- Rojo (`default.project.json`): `src/shared` → `ReplicatedStorage.Shared`, `src/server` → `ServerScriptService.Server`,
  `src/client` → `StarterPlayer.StarterPlayerScripts.Client`, `src/first` → `ReplicatedFirst` (D104: экран загрузки
  `LoadingScreen.client.luau`). Новый раздел в `default.project.json` Rojo подхватывает только после перезапуска
  `rojo serve` (правка файлов внутри — на лету).
- Там же свойства мест: `Workspace.StreamingEnabled = false` (D14), свет (LightingStyle Realistic,
  PrioritizeLightingQuality, Atmosphere, ColorCorrection, Bloom, SunRays, DepthOfField, Sky — последние четыре до 2026-11-03 были только в облачном месте), `MaterialService` с вариантами LegoSquares / LegoSquaresDeep / LegoSquaresSoft (D36) и `PlasticName`.
- Предметы-меши (V3): `scripts/blender/*.py` строит модель из LEGO-кирпичей в Blender без интерфейса →
  `assets/models/*.fbx` → импорт в Studio (File → Import 3D, делает заказчик) → ID меша и текстуры в
  `Config/ItemModels`. Текстура-палитра всех предметов — `assets/textures/item_palette.png` (4×4 цвета).
  Материал мешей — SmoothPlastic (пупырышки у модели свои). Оригинал импорта лежит в `ServerStorage.ImportedModels`.
- Произведения искусства (D39): `scripts/blender/art_style.py` (инструменты) + `art_boss<N>.py` (геометрия коллекции
  босса) → `assets/models/Art_Boss<N>.fbx` (меш `Art_<id>` на предмет; Blender z вверх, лицо в −y, низ на z = 0) и
  карты `assets/textures/art/<id>_{color,normal}.png` для SurfaceAppearance (шероховатость общая). Предпросмотр в
  Studio — EditableMesh из `<id>.json` (оси Roblox) через временный модуль `src/server/__Preview`.
  Прежняя коллекция босса 1 «Музей чудес» (D40) — `scripts/blender/art_wonders.py`: FBX на каждый предмет
  `assets/models/art/<id>.fbx`; с D81 (2026-12-04) убрана из игры, файлы остались — зона 1 теперь «Свалка» (D78,
  монстры, `pilot_bind.py --set junk`). Картина: `Art.paint_image` (изображение спереди в окно холста, пропорции сохраняются)
  и `uv_boost` (остров холста в развёртке крупнее: ≈ 500 × 650 пикселей на карте 1024²); исходники картин и их права —
  `assets/art_sources/` (`SOURCES.md`). Рамы ровняются по сетке квадратов D39 (планки 0.44–0.5, центры на шаге 0.6).
- Боссы (D40): `scripts/blender/boss<N>_<имя>.py` на тех же инструментах. Модель из подвижных частей (`Art.group`):
  после запекания `split_groups` режет меш на части с началом координат в точке вращения → FBX
  `assets/models/Boss<N>_<Имя>.fbx`, части `<Имя><Часть>`. Собирается в масштабе предметов (квадраты D39 того же
  вида) и увеличивается в SCALE раз; окклюзия печётся с разнесёнными частями (в любой позе нет чужих теней). Две
  карты 1024² (голова, тело). Позы (`POSES`: поворот части относительно родителя + сдвиг) → `rig.json` в осях Roblox
  для предпросмотра; анимации боя — процедурные Motor6D по этим частям и позам (D18, шаг 6 D40).
- Босс 3 «Крысиный король» (D54): `scripts/blender/boss3_ratking.py` → `assets/models/Boss3_RatKing.fbx` (21 часть:
  Torso → Head → Jaw, EyelidL/R, EarL/R, Crown; Torso → Cape, Pouch, Tail1 → Tail2; руки и ноги из двух частей;
  ArmLowerR → Scepter), карты `Boss3_RatKing{Head,Body,Limbs}_{color,normal}.png`. Формы — блоки и восьмигранники
  (`oct_x/oct_y/oct_z`, `regular_oct` — «пиксельный круг» ушей). Веки сдвигаются (как у пса): вверх под надбровье —
  прищур, назад внутрь головы — открыты. Скипетр в позах задаётся мировым углом (`held` считает поворот относительно
  предплечья). Режимы: `check` (сборка, грани), `quick` (рендеры без запекания; масштаб — у объекта, чтобы рисунок
  D39 был в единицах модели), `where` (где кисть, фонарь и корона в каждой позе), `rig` (модуль скелета
  `Config/Boss3RatKingRig.luau`, к игре подключается на шаге E). Листы рендеров — `assets/concepts/d54/boss3/`.
- Part-версия Крысиного короля в игре (визуальный QA, 2026-11-10; мешей нет): `scripts/blender/boss_parts.py`
  повторяет сборку `boss3_ratking.py` (подмена `Art.box/prism/frustum/extrude/frame`) и переводит 250 фигур в 387
  деталей: брусок — деталь того же размера и поворота, призма — полосы (восьмигранник — 3 ступени), усечённая
  пирамида — 2–3 ступени, рамка — бруски; оси Roblox `AX`, размер — по осям детали, поворот на 90° → без поворота
  (`aligned`). `separate()` разводит совпадающие грани (и одного цвета — пупырышки мерцают) при любом повороте
  деталей: сравнение по параллельным нормалям, перекрытие в плоскости — разделяющими осями (порог 0.04, с запасом
  к 0.05 FaceCheck); детали от больших к меньшим, веки — последними; внутри части грань меньшей — на OVERLAY 0.1,
  между частями — на 0.055; сдвиг ≤ 0.1 (своя часть) / ≤ 0.2 (другая, только внутрь; одного цвета — только наружу;
  веко — в любую сторону), деталь не уже половины исходной, 6 проходов. **Позы:** `scripts/lune/export_king_poses.luau`
  выгружает 48 поз из `Shared/BossAnim` (те же C0/C1/Transform, что в игре) в `assets/models/Boss3_RatKing.poses.json`;
  разводятся грани в покое и в 24 позах, что держатся (`held`: сон, бой, ходьба, возврат, стойка, победа,
  головокружение) — пары разных частей в позах с учётом видимости (сетка 5 × 5 по меньшей грани, как FaceCheck),
  внутри части и в покое — все. Переходы и пики ударов не разводятся (совпадение — кадр-два). `flush_pairs()` после
  разведения — видимых пар вровень 0 (с запасом и строго). Поворот в Luau — 5 знаков (4 давали пары на пороге).
  Позы сна и поражения после этого поправлены (вариант C2, 2026-11-10: мантия −7°, хвост из-под опушки) без
  пересборки деталей — `parts.json` разведён по позам D54, `poses.json` уже новый; новый запуск `boss_parts.py`
  разведёт по новым позам и может сдвинуть детали на сотые (в игре по новым позам совпадений нет).
  → `assets/models/Boss3_RatKing.parts.json` → `scripts/boss3_parts_to_luau.py` → `Config/Boss3RatKingParts.luau`.
  `BossService.makePart`: часть скелета — невидимая, блоки Plastic на Weld (`PART_BLOCKS[3]`). FaceCheck короля в
  Play — 0 пар (только покой и детали по осям); полная проверка в игре — OBB-пары по всем деталям в 15 позах — 0;
  сравнение с FBX — рендеры `king_*_{fbx,blocks}.png` (лист — `boss3_visual_qa/11`), итоговые кадры —
  `boss3_visual_qa/21`; Lune — габарит блоков части против скелета.
- Коллекция босса 3 по каталогу владельца 2026-11-08 (живые предметы и существа, D54) — `scripts/blender/art_rats.py`:
  тот же конвейер (check / quick / id…), FBX `assets/models/art/<id>.fbx`, карты `<id>_{color,normal}.png`. Свои
  помощники: `eye` (глаз-кубик лицом к −y: белок, зрачок со смещением look, блик, веко lid — прищур), `stand`
  (круглая подставка: Common — бирюзовая со светлой каймой, Rare — фиолетовая с золотой; Epic — своя гора золота),
  `chain` (хвосты из брусков), `peek_hole` (дырка в сыре с глазками). Общий кадр масштаба — каждый предмет на
  площадке 3.7 × 3.7 рядом с манекеном. Рендеры — `assets/concepts/d54/catalog_v2/` (партии — `common/` …).
  **Подвижные части (владелец 2026-11-08: предметы станут живыми существами, поимка — D55):** `part(a, имя, родитель,
  точка)` — следующие детали идут в часть скелета; корень — Stand (подставка/трон, у живого существа её можно
  скрыть). Запекание с разнесёнными частями (`explode`, как у босса) → `S.split_groups` → FBX из частей
  `Art_<id>_<Часть>` (начало координат — точка вращения) и скелет `assets/models/art/<id>.rig.json` (оси Roblox:
  parent, pivot, center, size, пробная поза). Проверка `rig_check` (каждая группа — часть, один корень) и кадр
  `Art_<id>_pose.png` в пробной позе `a.pose`; перед связыванием частей — `view_layer.update()`, иначе дети уезжают.
  Скрытые грани убираются только внутри своей части — при движении дыр нет.
  Проверка FBX против скелетов — `scripts/blender/check_rigs.py`; индекс для кода —
  `assets/models/art/Boss3Creatures.index.json` (`scripts/build_creature_index.py`); спецификация — `docs/BOSS3_CREATURES.md`.
- Поимка D55, данные и правила (этап B): `Config/Catch` (через `GameConfig.Catch`: виды и бонусы, шансы, цены — `Prices`
  утверждены для боссов 1–3, `PreliminaryPrices` 4–10 — только Studio + DevMode; `CatchRules.Prices(testMode)` собирает
  действующую таблицу 1…10, `IsPreliminary(level)`; мини-игра, блуждание, обучение), `Shared/CatchRules`
  (шанс, проверка покупки, запас `lovibums` = { L<уровень> → { вид → n } }; D103: `Catch.Free` — Бум зоны 1 не
  тратится и не продаётся, `IsFree` / `Has` вместо `Stock ≥ 1`; круг и попадание, автомат сессии, личная
  пауза), `Shared/CreatureMotion` (поза существа = функция общего времени и зерна uid: Wander / Catch / Flee / Calm;
  дискретные решения — хэш bit32, одинаков везде; FNV-1a зерна сверен с Python), `Shared/TutorialRules` (шаги
  Intro → Catch → Battle → Carry → Income → Done, миграция v3 → v4, защита стартового uid). Профиль schema 4:
  `lovibums`, `tutorial`; миграция в `DataService` после журнала передач и `Inventory.Normalize` (он теперь только
  повышает схему до 3); `DataService.BuyLovibums` / `SpendLovibum` / `Tutorial` / `SetTutorial` — без yield.
  Lune: `check_catch` (цены и запас, 20 000 случайных действий), `check_shop`, `check_tutorial`; `scripts/sim/lovibum_prices.py` — архив. Магазин: повторная покупка раньше `Catch.BuyGap` (0.3 с) не принимается, клиент после «Купить» ждёт
  ответа (`UITokens.Shop.BuyWait`).
- Модель броска D55 (общая): `Shared/CatchThrow` — камера поимки `Frame(home, params, height)` (от места существа
  в начале мини-игры `CreatureMotion.CatchBase` к ловящему, расстояние по размеру, FOV 70), жест `{dx, dy, speed,
  length}` в долях высоты экрана — `Parse` (не бросок: short / slow / side / bad), `Aim` (точка на вертикальной
  плоскости через место: направление → вбок, скорость → по высоте через ln), `GestureFor` (обратная, для тестов),
  `Origin`. Числа — `Config/Catch.Throw`, `Catch.Game.Camera`.
- Поимка D55 на клиенте (от первого лица): `Controllers/CatchController` — камера = `state.camera` от сервера (подлёт
  Tween), FOV, свой персонаж и HUD игры спрятаны, подписи предметов (BillboardGui у частей с ItemId) выключены;
  два ScreenGui: `CaptureVisee` (без вставок: кольца и 3D-Ловибум; координаты камеры → GUI = минус
  `AbsolutePosition + GuiInset`) и `Capture` (CoreUISafeInsets: «Уйти», заголовок, кнопка вида и список). Жест —
  только с Ловибума внизу; скорость — за последние `Throw.Window` секунд движения (замер ≤ `Grace` не обнуляет);
  шлёт «Throw», вид, жест, время; сразу `LovibumFx.LocalThrow` к той же точке. Studio: атрибуты `DevCatchScreen`
  (Vector3 ширина, высота, вырез — моделирование экрана телефона: интерфейс в рамке, снимок обрезать) и
  `DevTouch`. `Controllers/LovibumFxController` (CatchEffect: Start — Ловибум в руке у других; Throw — полёт,
  промах; попадание — вспышка, подскок, втягивание существа, падение, 3 покачивания (побег — после 1–3 по времени
  броска), поймано — закрытый Ловибум лежит, пока CatchMode = Hidden; свои броски — `pending` по времени
  отпускания, исход подставляется из CatchEffect; звуки — `GameConfig.Sounds.Lovibum`, пусто).
  `World/LovibumModel` — Part-версия из `Config/LovibumRigs` (Place одним BulkMoveTo, раскрытие когтей, SetLight).
- **Обучение новичка (D119 п. 3, было D104 п. 9):** `Services/GuideService` + `Shared/GuideRules`, 6 шагов: Strip → Shoot →
  Display → Earn → Raid → Train; шаг — `data.guide.step`, 0 — пройдено. События: `ThrowService.OnGuide` (Board / Left / Shot),
  `ItemRegistry.OnChanged` (бросил, поднял, продал, поставил), `GymService.OnTrained`, таймеры (`GameConfig.Guide`), карточка
  (`GuideAction` "RaidSeen"). Клиенту — `GuideChanged` { step, index, total, text, target } или { note, seconds }.
  Клиент: `TutorialController` (что показать), `UI/GuidePanel` (панель сверху по центру), `UI/GuideLine` (луч и «▼», линий может
  быть несколько), `UI/RaidCard` (карточка). Панель сообщает свой низ `HudLayout.SetTopCenter`; уведомления, плашка зоны и
  объявления встают под неё (`HudLayout.Under`). Слой «Tutoriel» включён всегда, прячется `Visible`. Модель двери для клиента —
  `ReplicatedStorage.RaidProps.Door`. DevTools: «Guide <userId> <0…6>»; в Studio кнопки — атрибут игрока DevGuide = "Skip" / "Close".
  ScreenGui с атрибутом KeepOnAim не прячется на шкале прицела, спрятанные сценой броска слои помечены HiddenByThrow.
  Открытое окно шкала закрывает в том же кадре — `StudMotion.CloseNow` (до `hideInterface`: окно само возвращает спрятанные им слои);
  «Инвентарь» в пушке, в полёте и под HiddenByThrow не открывается (D127). Проверка — `scripts/lune/check_windows.luau`.
- **Судная ночь заметна всем (D119 п. 4):** таймер — минуты (`GameTime.NextDoomAt`, `MinutesToDoom`), последние 5 минут — часы;
  что из подписей важнее — `GameTime.Caption` (D127: тихий круг — «No one to raid tonight» уже днём, обычная ночь — «Luck x2!»);
  `Controllers/RaidNightController` по атрибуту Phase показывает строку `AnnounceController.Show(text, "Raid")` (ждёт только
  последняя, утром — `DropRaid`) и держит синее небо
  `World/RaidSky.Hold(причина, да/нет)` (свой ColorCorrectionEffect; инициализация — после ZoneAtmosphereController). Значок
  Судной ночи — луна обычной ночи, цвет — `UITokens.TimeHud.Glyphs`.
- **Первая Судная ночь новичка (D119 п. 5):** запись `data.newcomer = { hint, night, shown }` (в шаблоне профиля её нет, заводит
  GuideService тем, кому назначено обучение), правила — `Shared/NewcomerRules`, такт 0.5 с — `Services/RaidGuideService`
  (подсказки `RaidHint`, счёт 40 с, номер ночи защиты, итог утром). Отказ вору — `newcomer` в TheftLedger и в начале взлома двери
  (отмычка не тратится). Клиент: `RaidHintController` → `TutorialController.Hint` (та же панель), `DefenseController.Guide`
  (пульс щита и кнопок), линия `Loot` к своему сундуку — любому вору. «Мест нет» считает стоящие устройства, не запас.
  `DefenseRules.Types` — порядок строк окна, дверь первая.
- **Учебная ночь (D119 п. 6, шаг 5):** ход и виды ступеней — `Shared/PracticeRules` (Run → Close → Rush → Hit → Won, конец —
  `Look(nil)`), сцена — `Controllers/PracticeController`, только у этого игрока, серверу ничего не шлёт. Начинает
  TutorialController перед карточкой. `Stop()` — единственный выход, звать можно сколько угодно: Skip, смерть, пушка, любой
  перенос (To Cannon), поимка, подготовка. На время сцены: `MenuHud.Override("Defense")` — щит закрывает учебную дверь,
  `PvpController.SetPractice` — удар идёт в сцену, `RaidSky.Hold("Practice")` — небо. Числа — `GameConfig.Practice` (там же
  `Enabled`), места — `MuseumSet.Practice`. Новое поле набора музея надо дописать и в `Config/MuseumSet`.
- **Вход игрока (D120):** `Main` держит `CharacterAutoLoads = false`, пока нет карты; `Services/ArrivalService` после чтения профиля
  переносит не-новичка в музей (`MuseumSet.Home.Inside`) и ставит атрибут Arrived (его ждёт экран загрузки); камеру поворачивает
  `Controllers/ArrivalController` по атрибуту ArriveAt. Studio: `Workspace.DevProfile` = "New" — новичок, "Back" — уже игравший.
- Обучение D55 (этап G): `Services/TutorialService` (шаги `TutorialRules`; личные существо и пёс в
  `World.Tutorial` с атрибутом TutorialOwner на `MapLayout.TutorialPoints()`; учебная поимка — `CatchService.BeginTutorial`;
  бой по сценарию на `BossService.BuildPersonal`; выдача — `ItemRegistry.CreateTutorial` (uid из профиля) → Carried;
  хуки: `CarryService.CanDrop`, `InventoryService.CanStore`, `MuseumService.CanBypassLock` / `OnDisplayed`,
  `IncomeService.OnPaid`, `NightService.IsExempt`; группа столкновений Student проходит NightBarrier; PvP, защита и
  кражи — по атрибуту игрока Tutorial (`ShopService.Sync`); `TheftLedger` — флаги student и protected).
  Выход — `TutorialService.OnPlayerLeaving` в шагах `PlayerSession.Leave` (прервать учебную поимку, убрать существо и
  пса; бой проверяет `gone()` после каждой паузы и ничего не выдаёт). Поимка — с пустыми руками; выдача (`giveCreature`)
  только на шаге Carry и без записи предмета в профиле, подобранное чужое кладёт на землю (`CarryService.Drop`).
  `CanStore` проверяют и сундук, и «снять с постамента» (`InventoryService.removeFromSlot`): стартовое на Income не
  снять. Цикл 0.5 с — `watchStudent` под pcall. Учебное существо на сервере CanCollide/CanQuery/CanTouch = false.
  Тестам и DevTools — `Handlers.Prompt(owner, who)`, `Handlers.Reset` (команда `Tutorial <uid> <шаг>` пересобирает).
  `Controllers/TutorialController` — панель задачи, Beam к цели (на экране поимки и после возрождения — заново), чужие
  учебные модели скрыты и не твёрдые, кнопка «Защита» скрыта. Раскладка (`fitPanel`, `placeStats`): панель слева
  сверху; если до капсулы таймера места меньше 460 px (узкий телефон, iPad) — уже и выше (текст не мельче MinText,
  GetTextBoundsAsync + полстроки запаса); если столбик монет и силы (GymHud.Stats, 0.42 высоты) налез бы на панель
  (телефон) — пока идёт обучение, он под панелью. В Studio экран подменяет атрибут игрока DevViewport.
- Поимка D55 на сервере (этап E): `Services/CatchService` — «Поймать» (подсказка `BossLootService`, `OnTakeRequest`) →
  проверки начала, `BossLootService.Reserve` + `SetOpen(false)`, атрибуты корня CatchMode/Since/Face, камера поимки
  `CatchThrow.Frame` (в Active и CatchState); бросок (`CatchAction` "Throw", вид, жест, время отпускания):
  `CatchThrow.Parse` (не бросок — ничего не списано) → `CatchRules.CheckThrow` → `DataService.SpendLovibum` → точка
  `CatchThrow.Aim` (считает сервер) → попадание (`CreatureMotion` в момент прилёта, кольцо `CatchRules.CircleRadius`)
  → шанс; `a.last` — исход и точка (тесты); `CatchEffect` всем в
  `Catch.Game.EffectRadius`, `CatchState` — ловящему; поимка → CatchMode Hidden → `BattleService.Begin(…, { caught =
  true })`; поражение / прерывание боя — `BossLootService.Release` снимает Hidden; конец без поимки — Flee, пауза
  `CatchRules.SetPause`, босс свободен. Учебная — `CatchService.BeginTutorial(player, target)` (onCaught, onEnd).
  Сторож раз в 0.5 с (бездействие, сторож, «кончились», нокаут). Бой Крысиного короля: `RIGS[3]` в BossService и
  BossAnimController, `BossModels[3]` (мешей нет — блоки), `Battle.Bosses[3]` (как у боссов 1–2, сила
  Progression.Bosses[3]). Тесты: `PlayerSession.Join(…, { veteran = true })`, `CatchService.Handlers.SetRoll`.
  DevTools: `Lovibums`, `Tutorial`, `CatchRoll`.
- После поимки у босса (старый цикл): сразу `BossLootService.Award` (катсцена D74 «съел» и редкость этажа сняты,
  D101 шаг 4).
- Трасса (D76, D86, D122): зона = ступень биома, на карте 12 зон (`GameConfig.MapZones`). `GameConfig.Biomes` — 10 биомов (босс, цвета;
  номер биома = `Items.boss`, `Progression.Bosses`, `BossLoot`, `throw.bosses` Z<биом>, `roof`); `GameConfig.Zones` — зоны карты: поля
  биома + `biome`, `stage`, свои `name` и `color` из `GameConfig.ZoneNames` (Green Forest … Crystal Deep).
  `ThrowRules.Biome/StageOf(зона)`; удача × `Throw.StageLuck`, шанс босса `Throw.StageBoss` и вес Легендарного
  `Throw.StageLegendary` — по ступени.
- **Награда (D122):** одна таблица `Progression.ZoneIncome` (Обычный по зоне поимки) × `RarityIncome`; босс — Легендарный его зоны ×
  `Throw.Boss.IncomeMult`. В записи монстра (профиль, реестр, атрибут детали `CaughtZone`) — `zone`, номер зоны трассы 1…12; зоны нет —
  `ThrowRules.NativeZone` вида. `Items[id].stage` — родная ступень вида, к доходу не относится. У босса — `throw.bossZone[Z<биом>]` (лучшая
  зона) и счётчик `throw.bossMeter[Z<биом>]` (`ThrowRules.BossStep`: копит шансы, на единице босс точно). Пороги силы —
  `Progression.ZoneStrength`; темп — `scripts/lune/sim_pace.luau` (модель: зона 12 первый раз на 175-й минуте, силой на 261-й).
- **Профиль — schema 7, новые хранилища `PlayerData7` и `Transfers7` (D122):** старые профили не переносятся, миграций прежних схем нет;
  данные под старыми именами не удалены. Запас Ловибумов — `throw.lovibums = { Turbo, Mega }`, до 9 каждого.
- **Выстрел (D121):** Ловибум не знает зону. `ThrowRules.Shot(сила, место маркера, вид, ветер)` → `{ power, press, turbo, wind, total, least }`,
  целые метры, строка итога сходится. Сила — `PowerMetres` (по логарифму между порогами), нажатие — `PressMetres` по `ScalePosition`
  (не по `Quality`: она — для звука и PERFECT), ветер — `WindMetres` из двух случайных чисел сервера после нажатия, меньше 10 м не бывает.
  Зона — 100 м (`Mark`, `Landing`); дальше 1200 — конец зоны 12, лишнее в удачу. Числа — `Config/Throw.Distance`, `Kinds` (Турбо +50 м,
  Мега — два розыгрыша редкости). Проверка — `check_throw_rules`.
  Сервер — `Services/ThrowService`: `Start(игрок, вид)` (нет Турбо — заряжен Бум и строка) → шкала (`ThrowState`) → `Press`
  (момент — `ThrowRules.PressTime`) → `resolve`: Ловибум, рекорд, монеты авто-продажи, босс и счётчик — в профиль (`DataService.Throw`), затем
  `ItemRegistry.CreateReward` → Carried; отказ реестра возвращает всё, вместе со счётчиком. Шаги обучения 1–3 — без Легендарных и босса.
  События `ThrowResult` (бросавшему) и `ThrowFlight` (всем) несут `shot`. `SellCarried`, `SetAutoSell`, `SetRoof`; подмены для тестов —
  `ThrowService.Random` (очередь: редкость, у Меги вторая, вид, босс), `.ForceWind`, `.Scale`; DevTools `ThrowWind <м> | off`.
- **Магазин (D121):** продаются Турбо и Мега, набор ×3; цена — `CatchRules.Price(ThrowRules.ReachZone(сила), вид)`. Клиент шлёт вид и цену,
  которую видит; у сервера больше — «Price changed», монеты целы (`CatchRules.CheckBuy`, `ShopService`).
  Одинаковых монстров выставлять можно (запрет `FindTwin` убран); продажа из инвентаря — действие `Sell`. Доход — `IncomeService.Of(вид, редкость, зона)` + `RoofOf` (босс на крыше).
  Карта D75 (2026-11-28): трасса зон ниже безопасной зоны на `MapLayout.Drop` = 10 (`Heights.Track` / `Path`); у
  входа — стена обрыва со свесом травы (`buildCliffs`), спуски-клинья `Ramp` в боковых полосах, полоса броска
  `ThrowEdge` у края (`MapLayout.InThrowEdge` — проверка сервера; `ThrowSpot` — её середина); вода под коридором
  вырезана (`BuildWater`). Зоны — чистая трасса: пол, граница, осевая линия, надпись (`buildTrackMarks`); длина —
  `MapLayout.ZoneLength`. Старый цикл выключен флагом `Throw.OldLoop = false`: `BossService` и `BossLootService`
  ничего не создают, `TutorialService` считает обучение неактивным, тесты старого цикла пропускаются
  (`ServerTests`, список `OLD_LOOP`). Карта — около 2 000 частей.
  Бросок у клиента (D75, по записи владельца; с D101 — из пушки): `Controllers/ThrowController` — режиссёр сцен
  Aim → Shot → Flight → Pov/Slide → Approach → Card → Capture → Fade → Out (шаг каждого кадра `BindToRenderStep`,
  камера — пружины `Util/Spring`); шкала — в пушке, нажатие шлёт `ThrowAction` «Press» с временем сервера;
  `UI/ThrowHud` — весь интерфейс (числа — `UITokens.Throw`, в пикселях кадра 540); поза полёта — `World/FlightPose`;
  `Shared/FlightPath` — точка приземления, время и дуга (общие с сервером и чужими полётами); монстр — копия из
  `ReplicatedStorage.ItemPreviews` (сервер готовит её в `ThrowService` через `InventoryService.EnsurePreview`);
  `Controllers/ThrowFlightController` — чужие полёты (Ловибум, след, ник). Времена сцен — `Throw.Show`.
  Обычный результат — короткий показ (Flight → Slide → Card на `Show.Quick` → Fade), полное шоу — у редкого
  (`isFull`); пропуска показа нет (D128); уход со шкалы — движением (`MoveDirection`); панель у пушки —
  `UI/ThrowPanel` (слой `ThrowPanel`, `KeepOnAim`): сила в метрах, рекорд (атрибут `ThrowRecord`), Boom ∞ / Turbo / Mega;
  строка итога — `ThrowHud.Sum`; слой `Toasts` виден и на шкале; свет зоны в полёте — `ZoneController.Probe`. Декор зон 1–5 строится
  только по бокам (`WorldBuilder.buildSideDecor`, детали целиком за `MapLayout.TrackHalf`); карта — 4 764 части.
  В Studio атрибут игрока `ThrowFullShow` включает полное шоу для любого результата (проверка сцен).
  Втягивание (`Capture`): уровни Normal / Rare (`Show.Capture`); выпал босс — второй акт, сцена `Boss`
  (`Show.BossAct`). `World/CaptureFx` — луч (Beam), позы через суставы (у монстра закреплён только корень: роли
  `CreatureAnim`, у боссов — общая «борьба» по Motor6D, жесты `Gesture` — поворот вокруг оси «вправо» модели; у
  скелетов боссов «вперёд» — +Z), контур `Outline`, трещины `Cracks`, борозды `Furrows` и сплющивание-вытягивание
  (модель «запекается»). Босс в сцене — копия `ReplicatedStorage.BossPreviews.Boss<N>` (`BossService.Preview`).
  Экран выпадения — `ThrowHud.Card(spec)` (заголовок, плашки, имя, доход), существо стоит на плите этажа
  `World/FloorPlate`, камера — `frameBoxes` по габаритам. Без спойлера: сервер скрывает капсулу в руках
  (`ThrowService` — «завеса») и откладывает объявления до `ThrowAction` «Shown» от клиента или `Show.RevealAfter`.
  На время завесы у капсулы атрибут `Veiled`: `CreatureController` её не оживляет, иначе были бы видны веки, которые красит клиент (D118, `check_monster_life`).
  `Items.<id>.noDrop` — временно не выпадает (Поезд-монстр). Эффекты показа — `World/CaptureVfx` (набор «Поимка»,
  числа и ID — `Config/CaptureVfx`, текстуры — `assets/textures/vfx/capture`): события слоями (`Event`), кольцо
  (`Ring`), вихрь, свечение, блики плиты, трещины; пост-эффекты у бросающего (`Bloom` по `ThrowHud.OnFlash`, `Punch`,
  `Focus`), замедление финала — `slowUntil` в `ThrowController.step`; пустой ID — встроенная текстура или без слоя.
  Звук показа (владелец 2026-11-29, по видео-образцу; `GameConfig.Sounds.CaptureShow`): удар — `LandChime` и обрыв
  музыки; подлёт (Approach) — петля `Ambience` и `Tick` каждые 60/144 с до первой буквы; с первой буквы — `Riser`,
  играет с такого места, чтобы его конец пришёлся на раскрытие, и обрывается в `revealSound`; через `HitPause` —
  `RevealHit`, у Золотого+ ещё через `FanfareAfter` — фанфара; `soundToken` гасит отложенные звуки после конца показа.
  Музыка — `Controllers/MusicController` (`Play(name, fade)`, `Stop(fade)`; петли `Sounds.Music.Lobby / Throw`):
  шкала — Throw, удар — `Stop(0)`, `restore` (капсула в руках или уход со шкалы) — Lobby за `MusicFade.Back`.
  Тренировка — `GymController`: «+N» → `Sounds.Training.Pop`, рост своей гантели → `LevelUp`.
  Микс показа (2026-11-29, `GameConfig.Sounds.ShowMix`): SoundGroup «Показ» и «Показ: акценты» с компрессором
  (`showGroup`); акценты (`ACCENTS`: RevealHit, Sting*, Caught, Fanfare*) вызывают `duck()` — «Показ» ×DuckSfx и
  `MusicController.Duck`; группа музыки «Музыка». Банк звуков: по одному загруженному Sound на ключ
  (`Bank_<key>`, PreloadAsync в Init), занятый — копия. Вставки `Sting*` — слои (обрезанная вставка Eleven Music + SubBoom
  + Shimmer, `scripts/audio/stingers.py`). Эпичные эффекты — `World/CaptureEpic` (Spotlights, ImpactFrame, Confetti,
  Lightning, FloorCracks, Pebbles), числа — `Throw.Show.Epic`, `Throw.BossAct` (Flicker, RoarZoom, Plans, FinalSlow,
  MinFace); позы редкого — `POSES` в `ThrowController`, жест ног — `CaptureFx.Gesture.legs`; тон вспышек —
  `ThrowHud.FlashTone` (≤ `UITokens.Throw.FlashMax`). Объявления узнают свой сервер по `AnnounceService.ServerId()`.
  Треск земли D77 убран на D101 шаге 12 — выстрел пушки (`World/CannonShot`: дым, кольца, откат). Звуки библиотеки
  в дорожке — `TrackLibrary` {t, id, volume, stop}.
  Отчёты для дизайнера — `scripts/review/review_image.py`, `review_video.py` → snatch-it-review.
  Камера второго акта — планы (`hitShot` на ударах звука, `shotFrame`): wide / face / medium / close / pull, числа —
  `Throw.BossAct` (MinHold, FaceTurn, FaceShare, FaceLow, FaceUp, MidLow, MaxRoot, CaughtHold, Card); голова — деталь
  `Head` (размер по высоте). `CaptureFx.Joints` у моделей без CreatureRigs качает только некорневые суставы. Редкий
  показ: на первой позе — ближний план по видимым деталям (`visibleBox`, `Epic.Share`), на захлопе — Ловибум
  (`Epic.BallShare`). Раскадровка записей в Blender: разрешение = размер видео × 50 % (иначе кадр обрезается).
  Карта строго по снимкам референса (2026-11-28, ночь): трасса — каньон `TrackHalf` = 40 глубиной `Drop` = 16,
  зоны `ZoneSize` = 48 (D88: 3 куска `ZoneSegment` = 48, `ZoneSize` = 144; `WorldBuilder.CanyonOptions(index, k)` —
  кусок k: `variant` = k, соседний профиль только на краях зоны; `buildCanyonZone` сливает куски в одну модель
  `Floor` и т. д.; `Canyon.Generate` — seed + variant × 104729, растения нечётного куска — `mirrorX`); по бокам до прежних обрывов — уступы высотой `Terrace` = 18 над базой (блоки в
  `buildCliffs`, их грани — стены каньона); все земляные блоки названы `CanyonWall` — клетку кладёт `paintCanyon`;
  полоса броска — шашечка из деталей (`buildThrowEdge`); зона — `buildTrack`: пол из клеток 4 × 4, белая линия,
  деревья (`Models/Tree`), кусты и пни у стен. Спуска, декора зон и разметки «Безопасная зона» на трассе D75 нет
  (`buildSafeLine` — только при `Throw.OldLoop`). Ночной барьер — шириной с трассу. Темы зон трассы — `World/TrackThemes` (стены, трава, пол, декор у стен по виду зоны). Карта — около 4 900 частей.
- **Строка цели (D123):** `Controllers/GoalController` + `UI/GoalLine` (слой `GoalHud`), что показать — `Shared/GoalRules.Pick`. Видна после
  обучения, если свободно место его панели (`TutorialController.Free` / `Changed`) и игрок не в пушке и не в полёте. Соседи сверху сдвигаются
  вместе — `HudLayout.Under`. **Отсчёт вору (D141):** `RaidHintController` + `UI/HurryLine` (слой `Hurry`), секунды — `GameTime.DeliveryLeft`; на это время
  панель и строка цели уступают место (`TutorialController.Yield`). Табличка гантели: «Museum bonus +N %» — атрибут игрока `MuseumBonus` (`GymService`).
- **Модели боссов для сцены поимки** (`BossPreviews`) собирает `ThrowService.Init` при старте сервера: сборка ждёт меши, между записью
  профиля и реестром ждать нельзя.
- Объявления (D101 шаг 4): `Services/AnnounceService` — Легендарный и босс (`Rarities.BossAnnounce`: тема,
  PublishGap, ShowGap), `Receive` с других серверов только для босса; подмены `Audience`/`Publish` в тестах.
- Живые существа (D55, этап D): поза у босса — `Shared/CreatureMotion` (общее время + зерно uid), сервер пишет на
  корень предмета атрибуты Home (CFrame низа места), Drop (высота места над полом), CatchMode / CatchSince /
  CatchFace / CatchAnchor; `Controllers/CreatureController` двигает корень локально у всех клиентов (у сервера он на
  месте), части — Transform моторов по ролям D54 (`Shared/CreatureAnim`: роль → ось, размах, ритм; пробная поза —
  направление; Yaw — сопряжение поворотом). Экспонат (атрибут Slot) — только суставы / покачивание Visual-сварки,
  корень не трогается; в руках — Held. Существа босса 3: `Config/CreatureRigs` (генерирует
  `scripts/creature_rigs_to_luau.py` из индекса D54, rig.json и `Boss3Creatures.parts.json`; он же вписывает 30
  строк `creature(...)` в `Config/Items` между метками), Part-версия — `scripts/blender/creature_parts.py`
  (вокселизация части, метка цвета ближайшей грани, жадное слияние; ≤ 40 блоков; скрываемая подставка не
  строится). `Util/ItemFactory.buildCreature`: первый блок части — сустав (Motor6D с именем части от блока предка),
  остальные блоки — Weld; лицо скелета D54 (+Z) повёрнуто вперёд (−Z). Lune `check_creatures`.
  Существа «особого внимания» (D54): генератор задаёт им свои роли (`SPECIAL_ROLES`) и оси вращения (`axis`:
  второе колесо — ось парного с пробной позой, пропеллер трёхголовой крысы — наклон 26°). Роли с `own` берут ось и
  размах роли, не пробную позу; виды движения snap / doze / dangle (три головы крысы), slam (створки сейфа: одна
  фаза у пары, навстречу, ≤ 96°), look (стражи сейфа — к камере: `Transforms(…, view)`, view — направление к
  зрителю в осях модели, считает `CreatureController`), follow (корона императора — фаза головы ×2 с отставанием).
  Тележки поезда-монстра — `bogie` (качание на оси, не вращение: в части рама с колёсами).
  Меши D54 вместо Part-версии (подготовлено 2026-11-10, импорта ещё нет): `ItemModels.Creatures[id][часть]` (блок
  `CREATURE_MESHES`, ключ `<id>_<Часть>`, пишет `scripts/bind_meshes.py`), `CreatureTurn` 180, `ForceCreatureParts`.
  `ItemFactory.Preload` грузит меш каждой части (коробка столкновений, Looks/<id>), `buildCreature` ставит видимую
  часть мешем (центр габарита `spec.center`, размер `spec.size` из CreatureRigs, поворот CreatureTurn) или блоками,
  если меша нет; сустав любой части — Motor6D с тем же C0 (точка вращения), C1 = смещение детали⁻¹. Только Studio:
  `ItemFactory.SetCreatureMeshes(id, parts?)`, `CreatureMeshCount(id)`; предпросмотр — `Tests/CreatureMeshPreview`
  (EditableMesh из `Tests/MeshFixture`, не в репозитории). Готовность моделей — `scripts/blender/check_creature_import.py`.
  Порядок импорта — docs/BOSS3_CREATURES.md.
- Существа босса 4 «Сфинкс-лежебока» (D57 — каталог и доходы, D58 — веса и подставки, D59 — площадка): модели
  `scripts/blender/art_oasis.py` → `assets/models/art/boss4/<id>.{fbx,rig.json}`, карты `assets/textures/art/boss4/`
  (№20 — файлы `FennecRiddler_v2.*`, id в игре `FennecRiddler`; объекты FBX `Art_FennecRiddler_<Часть>`). Индекс —
  `scripts/build_boss4_index.py` → `Boss4Creatures.index.json` (роли словами D54, точные оси лопастей грифа), Part-версия —
  `creature_parts.py --boss 4` → `Boss4Creatures.parts.json`, готовность к импорту — `check_boss4_import.py`.
  `scripts/creature_rigs_to_luau.py` пишет обе коллекции: `Config/CreatureRigs` (у босса 4 Order «родитель раньше детей»;
  у босса 3 ноги стоят раньше туловища и крепятся к корню — так утверждено, не менялось) и строки `creature4(...)` в
  `Config/Items` между метками D57 (зона 4; вес — из каталога, не пересчитывается). Подставка прячется у всех 30;
  детали композиции — свои части: №20 `Dot`, №21 `Haze`. Карты загружены (`Boss4_maps.json` → `bind_maps.py` →
  `make_looks.py`), меши частей — после импорта FBX (`bind_meshes.py`). Черновик «Египта» зоны 4 — `legacy`.
  После ручного импорта двух FBX: `scripts/studio/collect_boss4_meshes.luau` (Studio Edit, MCP execute_luau — блок
  BOSS4_IMPORT: имя|MeshId|размер|метки) → файл → `scripts/boss4_bind_after_import.py <файл>` (имена против
  CreatureRigs/Boss4SphinxRig, MeshId, размеры, карты; затем `bind_meshes.py`, сверка, check_project, Lune;
  `--dry-run`, `--synthetic`) → `assets/models/Boss4_meshids.json`. Скелеты и клипы — в коде, из FBX не нужны.
  Импорт 2026-11-13 сделан через Open Cloud (MCP `open_cloud_invoke`, `POST /assets/v1/assets`, тип Model, FBX из
  `assets/models`) → `insert_asset` в `ServerStorage.Boss4Import` (Edit) → сборщик → привязка: меши 30 существ (218)
  и Сфинкса (27) в `ItemModels`/`BossModels`; ориентация такая же, как у File → Import 3D (поворот 180°,
  `CreatureTurn`/`turn`), — сверено по вершинам.
  Зона 4 «Храм спящего Сфинкса» (D60, по `assets/concepts/boss4/zone4_temple/reference.png`): `World/Models/DesertOasis`
  — арена «Ложе Сфинкса» (высоты D59, мощение и синяя мозаика), борт из пяти ярусов r 32–41.5 сегментами по
  внутренней хорде (у 0°/90°/270° — проходы, у 180° — парадная лестница), жаровни, стелы, дороги и мощёные пути с
  меандром `DesertOasis.Lane` (|x| 48–66) и обход храма `DesertOasis.Bypass` (|x| 41.5–48, z ≥ 24) — свободны, `check_world`; `World/Models/DesertTemple` — колоннада у выхода
  (z 34.5–47.4, верх 39) с крыльями-водопадами и набор (Stele, Brazier, Pyramid, Palm, Ruin, Vase, Crate, Bush, Rock,
  CliffRock, Waterfall, Path, Road; у фасада — утопленный проём, карниз, анты); `World/Models/DesertCanyon` —
  ландшафт: слой песка `Sand` (LegoSquaresSoft), `Dune`, скала у стены `Cliff` (твёрдый низ ≤ `SolidTop` 21, верхние
  ярусы и шпиль без столкновений, повороты ≥ 3° — иначе FaceCheck считает их ровными), `Seam` между соседними скалами,
  `Flowers`, `Oasis` (два бассейна, кромка и ступени, водопад из расщелины). Стены коридора (`WorldBuilder.buildCliffs`)
  не меняются — их закрывают скалы. 1107 деталей, без света; неон — огонь, анхи, блики. `MapLayout.Arenas[4]` со
  своими местами `slots` (их берёт `MapLayout.ArtSlotPoints`). Босс 4 открыт (в `Config/Battle` нет `Closed`), Ловибумы
  уровня 4 — в `Config/Catch.Prices`. Проверки: Lune `check_creatures` (оба индекса), `check_config` (12/9/6/3,
  средние = ByBoss[4]), `check_world` (зона 4), `check_catch`; серверные тесты «Босс 4: …».
  Интеграция 30 существ (D55, 2026-11-10): `CreatureController.track` собирает суставы и сварку меша и сразу, и по
  `DescendantAdded` корня (модель приходит на клиент по частям; связь снимается, когда корень пропал);
  `CreatureAnim` у spin берёт угол `% TAU` до CFrame (t — время сервера ~1.8·10⁹ с, CFrame — float32).
  `BossLootService.Handlers.FillWith(boss, slot, itemId)` и DevTools `BossSlot <босс> <1–4> <предмет>` — положить
  нужное существо в слот (только Studio). Проверки: серверный тест «каждое из 30 существ — у короля…» (слот → Home,
  «Поймать», ≥ 2 суставов → победа в руки → постамент → доход каталога → в инвентарь), Lune `check_creatures` —
  раздел «все 30: живые и ловятся» (суставы движутся в Wander / Calm / Held, spin крутится, бросок в центр попадает
  3/3, верх к камере ≤ 30°).
  Обводка (визуальный QA босса 3): у ближайших `UITokens.CreatureOutline.Max` существ у боссов — Highlight только
  контуром. Highlight на детали обводит только её саму, а блоки — дети невидимого корня: на время обводки
  `CreatureController.setOutline` перекладывает блоки корня в локальную модель «Outline» внутри корня (её и обводит),
  при снятии — обратно (копия экспоната `PresentationController` и `ItemFactory.SetVisualTransparency` на сервере
  видят прежнее устройство). У меша — Highlight на «Visual».
- Ловибумы в игре (D55, этап A): геометрия v5 — `scripts/blender/lovibum_shapes.py` (общая с концептами; части
  `a.group`: Base, Core, Claw1…4, Crystal; `a.rig`, `a.axes` — ось раскрытия когтя, `a.lift`, `a.light`).
  `scripts/blender/lovibum_models.py` → `assets/models/lovibums/Lovibum_<Вид>.fbx` (меши Lovibum<Вид><Часть>,
  начало — точка вращения), `<Вид>.rig.json`, карты D39 512² `assets/textures/lovibums/`, `parts.json` — Part-версия:
  те же вызовы деталей пишет `PartArt` примитивами Roblox (брусок → Block; восьмигранник → Block + 2 Block + 4 Wedge,
  светящийся — Cylinder; пирамида → 4 CornerWedge, вершина CornerWedge — угол (+X, +Y, −Z), проверено лучами в
  Studio; многоугольник → Wedge по прямоугольным треугольникам; Wedge — прямой угол у (−Y, +Z)). Проверки: ≤ 2 000
  треуг., совпадающих граней 0 у меша и у Part-версии (точное перекрытие многоугольников, скрытые внутри деталей
  грани не считаются). `scripts/lovibum_rig_to_luau.py` → `src/shared/Config/LovibumRigs.luau` (сгенерирован, StyLua
  не запускать). Лист `scripts/d55_lovibum_sheets.py --models` → `assets/concepts/d55/lovibums_models/models.jpg`.
  Кристалл и ядро — Neon; меши не импортированы (импорт и загрузка запрещены владельцем) — в игре Part-версия.
- Концепты Ловибумов (D55, этап 0; не в игре; v5 «кристалл в когтях»; листы прежних версий — `assets/concepts/d55/`
  `lovibums/` (v1 с лицами, отклонён), `lovibums_v2/`, `lovibums_v3/` (капсулы, v3 — «батарейки», не утверждён),
  `lovibums_v4/` (направление верное, нужен проход силуэтов), их код — в истории git) —
  `scripts/blender/lovibum_concepts.py` на `art_style.Art` без запекания: `lovibum(name, opened)` → по виду `boom`,
  `turbo`, `mega` (`BUILD`); общие `claws`/`claw` (коготь-пластина в вертикальной плоскости: сегменты `bar_side`
  сужаются, чередуют толщину — без совпадающих граней; заклёпка-колпачок `cap`, одна широкая полоса `strip`, крючок;
  `opened` — поворот наружу вокруг основания на `OPEN_DEG`), `crystal` (бипирамида, поворот `turn`; у Меги два —
  «огранка»), детали по виду (защёлки, стабилизаторы `extrude`, зубцы-короны с камнями); кадры телефона 844 × 390
  (`phone_hand_*`, `phone_throw_*`, `phone_net_*`; лист `phone.jpg`
  1 : 1 без увеличения), светящиеся ключи
  (`GLOW`: сила эмиссии после `build`), свет ядра — точечный источник-ребёнок Ловибума; эффекты захвата — отдельные
  `Art` (`net_dome`, `net_cube`, `sparks`, `trail`); существо для кадров — FBX босса 3 с картой цвета (части FBX —
  верхние объекты, двигать каждую); манекены — родитель-пустышка, `view_layer.update()` перед `bounds`. Свечение:
  каждый главный кадр рендерится второй раз без света и неба (`<кадр>_glow.png`), листы `scripts/d55_lovibum_sheets.py`
  (Pillow) размывают его и добавляют экраном → `assets/concepts/d55/lovibums_v5/`. Проверка граней у повёрнутых
  деталей может давать ложные совпадения (сравнивает габариты).
- Прежняя коллекция босса 3 «Подземка» (D54, до замены каталога; модели сохранены, в игру не идут) — `scripts/blender/art_subway.py` (группы COMMON / RARE / EPIC): FBX
  на предмет `assets/models/art/<id>.fbx`, карты `<id>_{color,normal}.png`; режимы `check`, `quick` (без запекания),
  список id — только эти предметы. Свои помощники: `pixel_boxes` (пиксельный знак прямоугольниками без общих граней,
  в том числе на наклонной грани), `cushion` (бархатная подушка с кистями), `gem`, `sparkle` (блик из трёх брусков —
  «плюс» с любой стороны). Невыпуклое тело (головка сыра «пакманом», кольцо корки) — одной деталью `a.extrude`:
  из двух выпуклых половин проверка граней находит совпадения (она сравнивает габариты). Сыр без квадратов D39 —
  его рисунок дырки. Коллекционная вагонетка — красная с золотом (серые вагонетки — декор станции,
  `SubwayParts.MineCart`). Листы рендеров и кадр с манекеном — `assets/concepts/d54/items/` (партии — в подпапках,
  `batch1_common/` …). Ещё помощники: `text_rows` + `FONT6` — слово пиксельными буквами (бирка «НАЙДЕНО»),
  `a.transform` — поворот группы деталей (фонарь к главному ракурсу, кусок пиццы). Проверка граней сравнивает габариты:
  пиксельный знак, повёрнутый вокруг оси в своей плоскости или наклонённый, даёт ложные «совпадения» соседних
  пикселей — такие знаки ставить ровно (наклон вокруг оси X допустим, только если в знаке нет пикселей одного
  столбца, близких по высоте).
- Пачки моделей мира (шаг 3, D33): библиотека `scripts/blender/lego.py` (блоки с фаской 1–2 сегмента, цилиндры,
  купола, скаты, призмы, вазы, «пиксельные» диски и шары; координаты как в Roblox; bmesh; `rot()` — поворот в
  градусах вокруг осей Roblox) + скрипт пачки `scripts/blender/packN_*.py` → `assets/models/PackN.fbx` (без
  материалов и текстур) и `PackN.layout.json`. Деталь = «роль» = цвет, объект `<Модель>_<Роль>`; в layout для
  каждой: центр и размер в координатах модели (центр габаритов = точка опоры MeshPart), color (hex или Accent /
  AccentDark / DecorAccent — цвет участка), material (Plastic / Glass / Neon), decor (только чётные уровни),
  triangles. В игре MeshPart: Color, Material, без TextureID — квадратные пупырышки даёт MaterialVariant LegoSquares (D36).
  Музей: фасад z = −12, портик с колоннами z ≈ −19.4, вход 12×10, вывеска y = 11.5; высоты стен и ламп — в layout.
  Гантели (D34, `pack1_dumbbells.py`, диски — `Model.voxel_plate`): центр рукояти в начале, ось x; у светящихся в
  layout `lights` (PointLight без теней). Превью — Blender с текстурой пупырышков и ореолом неона.
- Концепты D48 v2 (не в игре): `scripts/blender/d48_kit.py` — Blender-детали ровно тех форм, что в Roblox (Block, Cylinder с осью X, Ball, Wedge скосом к −Z), координаты участка, повороты как у CFrame; выгрузка `assets/concepts/d48/v2/bricks/*.json` (shape, size, cframe, color, material, variant, group) — для сборки кодом через ModelBuilder без мешей (план — `docs/D48_INTEGRATION.md`).
- Финальные модули D48-C (не в игре, ждут фазы 3 и разрешения загрузок): `scripts/blender/d48_final.py` → `assets/models/Pack3_d48.*` (музей) и `d48_final_devices.py` → `Pack4_d48_defense.*` (защита), формат пачки как выше; где какой модуль на уровнях 1–10 — `assets/concepts/d48/c2/mesh_placement.json`, состояния устройств — `c2/defense_rigs.json` (начало подвижной части = точка вращения). Проверка — `scripts/blender/d48_check_fbx.py`. План внедрения — `docs/D48_INTEGRATION.md` §10.
- После импорта: модели → `ServerStorage.ImportedModels` (Rojo его не трогает), ID мешей →
  `assets/models/PackN.meshids.json`, затем `python scripts/models_to_luau.py` пишет `World/MeshModels.luau`.
  `World/MeshBuilder` грузит меши при старте (`CreateMeshPartAsync`) и собирает модель: деталь в центр из layout
  и поворот на π (импорт повернул меши), без столкновений и запросов; Glass — прозрачность из GameConfig.Models.
- `assets/textures` — LEGO-текстуры дизайнера (загружены в Roblox, ID в `Config/Textures`).
  `scripts/install-textures.ps1` копирует их в content установленной Studio (запасной путь `rbxasset://`).

## Данные
- Профиль — ProfileStore (`Server/Vendor`), шаблон `Config/ProfileTemplate` (schema 7, D122: сохранения с нуля, миграций прежних схем нет; обучение
  D55 — по своей схеме `TutorialRules.Schema`).
- Защита в профиле (D56, schema 5): `defense.owned[вид] = { ["L<уровень музея при покупке>"] = количество }`,
  `defense.installed[вид] = { cycle, level }`, `defense.hacks["L<уровень цели>"]`. Прежний формат (вид → число, вид →
  круг) переводит `Shared/DefenseRules.Normalize(defense, museumLevel)` — при каждой загрузке и в
  `DataService.Defense`: устройствам назначается сохранённый уровень музея игрока, количества и неизвестные виды не
  теряются. Менять запас — только `DefenseRules.Add / Take / SellOther`, читать — `Stock` (свой уровень), `OtherStock`,
  `StockAt`. Запас прежних уровней продаётся сам по полной цене (D126): в кадре `UpgradeMuseum` и при входе.
- Кого нельзя грабить (D126): `Shared/RaidRules.Block` (причина и строка вору) по фактам `Services/RaidService` — одно
  правило для начала кражи, взлома, подсказок новичку, тихой ночи и знаков над музеями. Защита новичка кончается и от закрытой в
  подготовку Стальной двери (D129, `RaidGuideService`). Строка цели зовёт красть, только если у чужого участка знак Open
  или Door (`GoalController.canSnatch`, раз в `Goal.LockCheck` с).
- Гость Судной ночи (D126 п. 8): `RaidService.Enter` при входе, до загрузки музея, — вошёл в ночь или меньше чем за `Raid.GuestLead` с до неё.
  Перезаход защиты не даёт: `stats.nightSeen` (номер ночи — всем в начале подготовки и входящим), `stats.leftAt` (`Raid.GuestReturn`).
  Напал сам — `PvpService.Unprotect` → `RaidService.Expose`: можно бить и грабить.
- Деньги ночи (D126 п. 9), все — через `IncomeService.Give`: `Services/RaidRewardService` — спас монстра (`stats.savedEvent`, цена
  устройств — `DefenseService.NightPrice`) и утро после окна сдачи (`stats.morningEvent`); хозяин вышел, пока вор несёт или сдаёт, —
  `TheftService.OnPlayerLeaving` → `payRobber` (`theftEvent` вора потрачен, `thefts` и `lost` не растут).
- Знак над музеем (D126 п. 10): `Services/RaidSignService` ставит атрибут участка `RaidSign` (Open, Door, Safe, Robbed, Empty; вне Судной
  ночи — nil) раз в `Theft.SignSeconds` и сразу по `RaidService.Changed`; рисует `Controllers/RaidSignController` (`UITokens.RaidSign`).
  Robbed — и пока вор снимает или несёт (`TheftService.IsRobbed`), D127.
- Взлом (D127): `DefenseService.hackRefusal` — и в начале, и в конце удержания; закончить кражу при целой двери нельзя нигде
  (`TheftService.SetAccessCheck`, признак завершения). Цена отмычки — `DefenseRules.LockpickPrice` (доля `LockpickShare`); `HackPrices` —
  только основа цен. Сервер закрывается в подготовку — защита возвращается в запас через `DataService.OnClosing` (обёрнут поверх ноши).
- Атрибут игрока `TheftNight` — номер ночи его последней кражи: по нему строка цели (`GoalRules`) больше не зовёт красть.
- Улучшение музея (D56): `Services/MuseumUpgradeService` — RemoteEvent MuseumUpgrade (клиент шлёт только номер
  следующего уровня) → ответ MuseumUpgradeResult `{ ok, code?, message?, level, slots, coins }`. Проверки по порядку:
  профиль и свой участок, обучение, последний уровень, «ровно следующий» (повторы и подделки — тихий отказ `Stale`),
  запрет по фазе (`Shared/GameTime.UpgradeLock`: подготовка, Судная ночь, 10 с после — причина и время открытия),
  монеты (`Shared/MuseumRules.Check`). Запись — `DataService.UpgradeMuseum(player, fromLevel)`: уровень в профиле
  обязан быть ровно `fromLevel`, цена — `MuseumRules.Price` из `Progression.Museum.Prices`, монеты и уровень меняются
  в одном кадре. Потом `MuseumUpgradeService.Refresh`: `PlotService.ShowLevel`, атрибуты игрока Coins, MuseumSlots и
  MuseumLevel (ставит `InventoryService.Sync`), `DefenseService.Sync`; сохранение. Предметы и доход не трогаются:
  20 постаментов стоят с начала, открываются места. Уровень музея при загрузке — `MuseumRules.Level` (1…10).
- Кража (D46, D37): `Services/TheftService` — подсказка «Украсть» на каждом постаменте (удержание
  `GameConfig.Theft.HoldSeconds`; клиент показывает её чужим в Судную ночь), начало удержания резервирует экспонат,
  музей и вора (`Util/TheftLedger` — чистые правила: фаза, свой/чужой, Displayed, руки, лимиты события по профилю
  `stats.theftEvent` / `stats.lossEvent`, проверка времени удержания), отпускание или уход отменяет, завершение — Stolen
  у вора (`CarryService` несёт так же; бросок, смерть, выход, ночной вынос — возврат через `SetStolenHandler`).
  Сдача — в свой сундук (`InventoryService` зовёт TheftService): журнал DESIGN §6 (`Util/TransferJournal`,
  DataStore «Transfers» при `ProfileStore.DataStoreState == "Access"`, иначе память). Решение «чей предмет» — по меткам
  передачи, которые пишутся в одном кадре с переносом записи: у жертвы `data.transfersOut[id]`, у вора
  `data.transfersIn[id]` (не по наличию uid — uid мог потом законно уйти). Запись журнала удаляется только после
  сохранения, в котором есть результат (`DataService.SaveAndWait` с проверкой содержимого `last_saved_data`); при входе
  вора `ResolveTransfers` → grant / keep / drop / done / wait, подтверждение — `ConfirmResolved`. Запись вора с `pending`
  до подтверждения (выставить нельзя, в реестр при загрузке не ставится, в окне «Передаётся…»). Провал — экспонат на свой постамент; время
  проверяет цикл раз в `CheckSeconds`; ушедший владелец — кража отменена, экспонат у него (`OnPlayerLeaving`).
  Реестр: Displayed → Lifting → Stolen → Stored(вор) или обратно Displayed; владелец и постамент за экспонатом
  сохраняются, пока его крадут.
- Защита музея и взлом (D37, D46, D126): `Services/DefenseService` — RemoteEvent DefenseAction (BuyDefense и BuyHack —
  всегда, кроме Судной ночи; места заняты и стоящими устройствами, и запасом — `DefenseRules.Taken`; цена — `Shared/DefenseRules.Price`: доля цены взлома уровня своего музея, капкан без цены не продаётся;
  BuyHack — по уровню музея-цели; Install / Remove — в подготовку: свободно по `CheckFreeSpot` для ловушки, робота,
  капкана, дверь — «Entrance», лазер — места `GameConfig.Defense.Lasers`), событие DefenseChanged; купленное — в профиле
  `data.defense` (owned, hacks L1…L10), установленное — нет. D56: купленное устройство привязано к уровню музея на
  момент покупки и ставится только на музей этого уровня (`CanInstall` получает запас своего уровня и «чужих»
  уровней — причина отказа «куплено для музея другого уровня»); снятое и не отработавшее возвращается в запас
  своего уровня покупки; DefenseChanged несёт `owned` (вид → n для нынешнего уровня). Модели — `World/Models/Defense` (ModelBuilder) в папке
  Defense участка. Такт `Defense.Tick` в Судную ночь: дверь выставляет чужих из зала, ловушка (урон и вариант
  эффекта), капкан (10 с, одноразовый), лазер (урон и тревога владельцу), робот (10 % HP вора раз в 1.2 с, ломается за
  8 ударов — `PvpService.AddTargetProvider`). Лазер, ловушка и капкан смотрят путь вора за такт (`museum.last` →
  `DefenseRules.CrossedLaser` / `PathDistance`): бегущий вор не проскакивает их между проверками; скачок дальше
  `Defense.TrackStep` и выброс дверью — перенос, путь не считается. Дверь (D126) в Судную ночь твёрдая для всех, кроме
  хозяина: полотно и щиты фасада (`Door.Shield`, набор ×3) — в группе VaultBarrier участка; сначала чужих выводит
  `closeMuseums`, потом она твердеет; вор с добычей внутри — на это время открыта. Взлом — «Hack» (отмычка уровня ≥
  уровня музея, 5 с, тихо, расходуется) или «Break» (без неё, 12 с, хозяину строка не чаще раза в 5 с); вид и время
  сервер помнит с начала удержания (`hackBegan`), подсказку меняет клиент (атрибут HackLevel); нокаут и уход стирают
  начатое. Лимиты и `RaidService` — в начале, списание — в конце; дверь открыта до конца ночи. Устройство списывается при установке, в `data.defense.installed` пишется номер круга его
  ночи: снял в подготовку или вышел (упал сервер) до ночи — возвращается (`DefenseRules.Settle`, `OnPlayerLoaded`);
  ночь началась — отработало. Закрытая дверь: красть можно только изнутри зала (`TheftService.SetAccessCheck`).
  Клиент `DefenseController`: окно «Защита» (вкладки «Защита» / «Взлом»), расстановка по образцу (зелёный/красный,
  те же правила; над панелью образец замирает, на телефоне идёт за касанием, начатым по миру), атрибут игрока
  PlacingDefense; участок отдаёт оси атрибутом `FloorOrigin`. Числа — `UITokens.Defense`.
  Музей Б (D101): зоны расстановки — `GameConfig.Defense.Hall` Allowed / Forbidden (из `MuseumLayoutB.Plot`: двор у
  главного пьедестала, за ним, у пандусов), лазеры «Вход» и «Галерея» поперёк двора; «в музее» — `Plot.Inside`; робот бьёт, только если видит вора (луч до него не задевает Building и
  Showcases участка). Модели устройств — Part-версия в палитре D48, детали Glow — цвет состояния (`Defense.States`).
- Табличка места (D50): `World/Plaque` — плашка на лицевой грани постамента (`Plaque.Parts` — размеры и смещения,
  их же считает `check_museum_layout`) и у свободного места голограмма-куб (теги Spin и Bob, анимирует
  `ZoneController`). Пишет `PartBuilder.refreshPlace` при смене Open / Occupied и при появлении или уходе экспоната
  в папке Exhibits (замена на том же месте). Название экспоната — на табличке, плавающую подпись `Label` снимает
  `MuseumService.PlaceExhibit`; «+X/сек» над экспонатом — `IncomeService.Label` (D37), видна до 30 ст.
- Ноша в тесноте (D112 п. 3): в проходе под пандусом и хранилище монстр в руках — не больше 3.5 × 4
  (`MonsterSize.Place "Vault"`), на выходе — прежний. Решает сервер: `VaultService` 10 раз в секунду смотрит, где игрок
  (`MuseumLayoutB.Plot.VaultApproach`), `CarryService.SetPlace` меняет размер за 0.25 с (`ItemFactory.ScaleTo`). Ноша держится
  `Weld` «CarryWeld» с C0 (не WeldConstraint) — иначе при смене размера она съезжает.
- Крыша D112: числа — `MuseumLayoutB.Roof` и `Boss`. 4 места Легендарных — слоты профиля 21–24 (`Shared/RoofSlots`),
  открыты на любом уровне, в 20 мест не входят; детали — папка участка `RoofExhibits` (не `Exhibits`: камера, подсказки
  и кража их не трогают). Выставить, снять, переставить — `InventoryService` / `MuseumService.SlotAllowed`; поворота нет.
  Отделка — меши `RoofStone`, `RoofGold` (`museum_b_kit.build_roof`, оболочка — `scripts/lune/export_museum_shell.luau`).
  DevTools (`Util/DevRoof`): `RoofShow <участок 1…5> [биом босса] [4 вида | -]` / `off`; `Keep <userId> <вид> [редкость]` — в инвентарь;
  `Card <userId> <Display|Remove|Replace|Move|Rotate> <uid | вид> [место]`; атрибуты игрока `DevOpenInventory`, `DevPickInventory`, `DevPlaceInventory`.
  Таблица роста — `lune run scripts/lune/roof_heights.luau`. `Carry <userId> <предмет> [редкость]` — монстр в руки.
- **Монстры (D113, 2026-12-20): в игре только виды D107 — все 20 выпадают (биом 1 — 15, биом 2 — 2, биом 3 — 3).** `Config/Items` — строки `creature107`; `CreatureRigs`, `MonsterClips`,
  `ItemModels`, `Looks` — только они (генераторы `creature_rigs_to_luau.py`, `monster_clips_to_luau.py`). Описания старых
  коллекций ниже и в `CATALOG.md` — история; номера их загрузок — `assets/models/retired_d113_ids.json`, исходники — в `assets`.
  Вид по зоне — `ThrowRules.Pool(zone)` / `RollItem` (доли — `GameConfig.OwnMonsters`); доход редкостей зон 1–12 —
  `Progression.ZoneIncome` × `RarityIncome` (D122), от каталога не зависит (сверка — `check_config`, `check_throw_rules`).
  `CreatureAnim` играет только клипы. Золото и суровое лицо выбираются при `ItemFactory.Create(id, rarity)`.
  Неизвестный предмет профиля: запись остаётся, в реестр и мир не попадает.
- Кража с крыши (D112, вариант «в»): `Services/RoofAccessService` — папка `Plot_N.RoofAccess`: лестница (корень `Ramp`
  закреплён, остальное приварено; опускается по началу `DoomNight`, поднимается по концу; твёрдая только внизу),
  невидимый бортик и пол мест; числа — `MuseumLayoutB.RoofAccess`. Подъём — обычная ходьба по наклонной плите.
  Точки «Украсть» — `plot.roofSpots` (PartBuilder, атрибуты Slot, Occupied, Reach), деталь места любого вида —
  `MuseumService.Holder`. «На крыше» — `MuseumSpace.OnRoof`, откуда красть — `CanStealFrom` (сервер и клиент).
  Метка хозяину — атрибут вора `ThiefOf` → `ThiefMarkerController`: низ метки — на `UITokens.ThiefMarker.Gap` px выше самой
  верхней подписи ноши (`LabelLayout.Over`, `SizeOffset`), без ноши — над головой. Монстры крыши без столкновений всегда.
  DevTools: «RoofRaid host <виды; «вид:редкость» — на постамент> | steal <userId> [номер] | off».
- Лестница крыши — с тегом `RoofLadder` (пандус и оба бортика): `CarryService.findDropCFrame` не считает её полом, брошенный монстр ложится под
  неё (оба набора, D118 п. 11).
- Камера в музее (D50): `Controllers/MuseumCameraController` — пока персонаж в музее (оси участка из атрибута
  `FloorOrigin`, галереи — с `MuseumLevel` ≥ `Gallery.Level`), отрезок от фокуса камеры до места на выбранном игроком
  расстоянии (от `Camera.Focus` до `Camera.CFrame`, снято сразу после камеры Roblox) и 4 соседних луча
  проверяются против коробок деталей `Building` этого участка своими силами (у декора без столкновений CanQuery
  выключен). Найденные детали — `LocalTransparencyModifier` 0.75 сразу (до камеры Roblox, `BindToRenderStep`
  Camera − 2), остальные плавно возвращаются; выход, новый персонаж — сразу; пол и ступени ниже ног не гаснут никогда. Чужую локальную прозрачность (створки
  решётки у владельца) не трогает. Числа — `UITokens.MuseumCamera`.
  С ношей (босс 3): ещё отрезки от камеры к центру и верху ноши и 5 вертикальных сквозь неё (ноша — деталь на
  WeldConstraint с корнем, ItemId = `CarryingItemId`); в галерее (|x участка| > `Hall.HalfWidth`) камера не дальше
  `CarryGalleryZoom` 9 (CameraMaxZoomDistance), на выходе — прежний предел и расстояние. `MuseumCameraController.Blocked(a, b)`
  — закрыт ли отрезок деталью здания (для подписей экспонатов; постаменты не считаются).
  С ношей в наборе X3 (D117 п. 14е, D118 п. 5) — расстояние по росту ноши: `MuseumSet.Camera.Away`, расчёт — `Shared/CarryZoom`, двигаются только
  `CameraMin/MaxZoomDistance`. На переходе (0.5 с и пока камера догоняет) пределы зажаты, потом игрок двигает камеру сам: нижний предел обычный, в
  нокауте 8 (`PvpController` в X3 его не пишет), в галерее 16–24. Его расстояние (`held`) держится, пока руки не опустеют или не сменится монстр; галерея и
  нокаут меняют его только на время. Бросил — прежнее расстояние (`before`); отъехал с монстром дальше обычного — остаётся там. Выбор: дальше цели — сразу,
  ближе — если камера стоит там 0.25 с и сзади свободно (стена — не выбор). Проверка — `check_carry_zoom`.
  D55 (2026-11-10, «стены и постаменты не перекрывают игрока и экспонаты»): в коробках ещё постаменты (`Showcases`:
  тумба, Top, Plaque — гаснут целиком); отрезки — толстый «фокус → камера» (Probe), «камера → корпус», к ≤ ExhibitMax
  экспонатам той же части музея (зал / галерея, ≤ ExhibitRadius, в кадре; свой постамент не гаснет); гаснут и
  экспонаты между камерой и персонажем, детали ближе NearCamera к камере, передний план чужой части (OtherRoomRadius,
  когда камера в зале, а персонаж в галерее, и наоборот); SurfaceGui погашенной детали выключаются. После камеры
  Roblox (`Camera + 1`, `clampStep`) камеру внутри места (тумба + экспонат) подтягивает к персонажу до края места,
  отпускает плавно (ColumnRelease). Отсев: общий габарит отрезков → габарит каждого → сфера → плиты. Стоимость (ПК,
  музей 20 существ): 0.16–0.20 мс/кадр (старый — 0.34–0.41). Проверка — `scripts/studio/museum_camera_probe.luau`.
- Камера на крыше и у тумбы (набор X3, D118 п. 9–10): расчёт — чистый модуль `Shared/RoofCamera` (`Crosses`, `Groups`, `Radius`, `FadeInto`, `FloorHit`), ведёт
  `MuseumCameraController` отдельным проходом по всем участкам: `RoofExhibits` и теги `UITokens.MuseumCamera.RoofTags` (`RoofBoss`, `RoofShow`).
  Грубый шар по габариту (× `RoofSwell` 1.5: поза сна шире стойки) → коробки деталей; ближе `Camera.RoofNear` (X3 — 4, Old — 0 = код не
  выполняется) или между камерой и игроком — до 0.75; деталь, чью прозрачность сменил другой код, отпускается (`dropForeign`); украденный в руках
  (`Anchored` = false, но всё ещё в `RoofExhibits`) пропускается, радиус шара берётся каждый кадр. Камера под плитой
  — на плоскость верха крыши + 0.5. Проверка — `scripts/lune/check_roof_camera.luau`. Монстры показа на постаментах (`MuseumFill`, атрибут
  `ShowSlot`) гаснут в залах, как экспонаты.
- **HUD v3 (ТЗ владельца 2026-11-17, по референсу; заменяет раскладку HUD v2 ниже — DESIGN.md ещё не обновлён, ждёт
  согласования):** одна схема на телефоне и ПК.
  - Слева посередине — столбик квадратных кнопок со значком `UI/MenuHud` (48 px при масштабе 1; цвет и порядок —
    `UITokens.MenuHud.Themes/Order` по имени): Shop, Inventaire (клавиша B), Museum, Defense, Settings, OwnerTest (владельцу).
    **Телефон (D119 п. 2: касание, меньшая сторона ≤ 500 px, `HudMath.Phone`):** столбик сразу под кнопками Roblox, всегда 48 px (на
    568 × 320 — 43–48), в нём Shop, Inventaire и «…» (`More`, три кружка-Frame); «…» открывает вправо ряд `Rangee`. Кто где — чистый
    `Shared/MenuRules.Phone(имя, шаг обучения, фаза)`; место меняет только MenuHud переносом рамки (столбик / ряд / невидимый
    `Reserve`), `Visible` рамки — хозяева. Ряд закрывают: выбор, вторая кнопка «…», смена фазы, шага, экрана, спрятанный слой.
    `MenuHud.Get(имя)`, `OnMore(fn)`; в Studio ряд открывает атрибут игрока `DevMenuMore`.
  - Слева внизу — сила и монеты (`GymController.buildHud`), дохода нет: он в списке игроков Roblox —
    `IncomeService.publishIncome` ведёт `leaderstats/«Доход/сек»` (IntValue) вместе с атрибутом `Income`.
  - Справа внизу — таймер (`TimeController`): иконка фазы, «День 0:57» (RichText: фаза цветом, отсчёт белым), подпись
    про Судную ночь; без рамки. На касании с маленьким экраном — левее кнопки прыжка, на планшете — в углу под ней.
  - Низ по центру — `CarryController`: строка «Несёте: … · редкость · [Бросить]»; на узком телефоне, где строка не
    помещается (`CarryHud.MinFull`), — только кнопка с названием над ней.
  - Сверху по центру под кнопками Roblox — короткая плашка зоны (`ZoneController`, 250 × 46, ~1 с) и под её местом
    уведомления (`NotifyController`; колонка невысокая: на телефоне одно). «Удар» (`PvpController`) — у правого края
    над кнопкой прыжка. Панель обучения слева сверху сообщает свой низ (`HudLayout.SetLeftTop`) — меню встаёт ниже.
  - `UI/HudLayout` — экран (подмена `DevViewport`/`DevTouch` в Studio), масштабы, зоны, `Track`; занятое у нижнего
    края сообщают статы и таймер (`SetBottom` → `BottomBand`). Расчёты — чистый `Shared/HudMath` (Scale — кнопки, на
    касании ≥ 0.85; InfoScale — надписи, на касании ≥ 0.72; Jump — зона прыжка Roblox; Menu; Fit), их же гоняет Lune
    `check_hud` на 13 экранах (568 × 320 … 2560 × 1440).
  - Иконки HUD — свои (стиль D39): `scripts/blender/d48_icons.py` (рендер, аргумент — список имён) →
    `scripts/hud_icons.py` (контур, 256 px) → `assets/ui/hud/`, ID — `assets/ui/hud/IDS.md`, `UITokens.HudIcons`.
    Те же иконки — в шапках окон (магазин, инвентарь, музей, защита).
  - Проверка на экране: `scripts/studio/hud_probe.luau` (прямоугольники HUD и зон Roblox, пересечения).
  - Кнопка владельца «Тест»: `Controllers/OwnerTestController` — по атрибуту игрока `OwnerTest` ("Normal" | "Test",
    ставит `OwnerTestService` только владельцу в DEV-месте), панель действий правее меню, RemoteEvent `OwnerTest`
    (имя действия); сервер: `OwnerTestService.run` — владелец, вид сервера, пауза; действия те же, что у команд
    чата, плюс `Goto` («К дракону» без боя, `GameConfig.OwnerTest.ViewAt`).
    Кнопки приёмки музея ×3 (только тестовый сервер, 2026-12-24): `Fill` — свой музей настоящими монстрами (ур. 10, места 1–24), музеи без
    хозяина — показом (`DevRoof.FillFree`); `Raid` — сосед с четырьмя монстрами, дверью и ловушкой (тот же `Services/NeighborService`, что и робо-музей; D127, D136) и время — за `RaidLead` 5 с до подготовки Судной ночи; `Tutorial` — профиль новичка и обучение с шага 1
    (ночью и в подготовку наступает день). Всё, что пишет в профиль, — `Util/OwnerTestProfile`: только профиль в памяти (`InMemory`), настоящий —
    отказ. В Studio — DevTools `OwnerTest <userId> Fill|Raid|Tutorial`. Место панели на телефоне — `check_hud`.
- HUD v2 (D48 v2): иконки — `client/UI/HudIcons` по `UITokens.HudIcons` (путь CheckUIIcons или rbxassetid); колонка
  меню `UI/MenuHud` справа (иконка + подпись, значок клавиши B у «Инвентаря» — саму клавишу привязывает
  `InventoryController` через ContextActionService, колонка её не слушает), статистика слева (`GymController`), таймер —
  капсула сверху (`TimeController`, CoreUISafeInsets). Соседи отсчитываются от реального масштаба экрана
  (`client/UI/HudLayout`: низ таймера, левый край колонки меню): плашка входа в зону и уведомления — под таймером,
  уведомления — левее колонки и не ниже верха «Бросить», если на узком телефоне заходят на неё по ширине; «Удар» —
  только телефон (касание без клавиатуры) и Судная ночь, сразу под кнопками Roblox левее колонки (D50; масштаб не
  ниже `Pvp.MinTouch / Button.Y` — кнопка ≥ 52 px). Уведомления (D50, `NotifyController`): DisplayOrder 14 — поверх
  окон; пока видна плашка зоны и колонка заходит под неё — спрятаны; пока открыто окно меню (видна `Fenetre`, проверка
  4 раза в секунду) — в полосе справа от окна, а если она уже `minWidth` (телефон) — ждут закрытия окна (срок жизни
  уведомления идёт только пока колонка видна; под экраном загрузки и сценой броска — тоже ждут, D127). Окно Stud-UI (`StudMotion.Window`) отдаёт `menu.Destroy()` —
  отключить подписки при пересборке окна (инвентарь пересобирается при смене экрана; размер — по безопасной зоне). Подпись
  таймера — на тёмной капсуле: «до Судной ночи: N дней», «Судная ночь — завтра / сегодня». Фиксированные
  отступы ПК на телефоне (масштаб ~0.6) не годятся; проверка — `scripts/studio/hud_phone_sim.luau` (моделирование,
  `BANNER` — с плашкой зоны). Ниже — описание до D48 (колонка была слева).
- Колонка кнопок меню в HUD (`client/UI/MenuHud`): «Инвентарь», «Защита» — слева над столбиком надписей силы и монет,
  одна WindowScale (`UITokens.MenuHud`). StudMotion: список спрятанных GUI и базовое FOV общие для всех окон
  (переключение окон не теряет HUD и не растит FOV). Поиск — `Shared/TextCase.Lower` (кириллица, ё → е).
- PvP (D46, D37, D124): `Services/PvpService` — RemoteEvent PvpAttack без аргументов, цель и урон решает сервер
  (`Shared/PvpRules`: фаза — только Судная ночь, Safe Zone у места появления `GameConfig.Pvp.SpawnSafeRadius`,
  оглушение, перезарядка `Battle.Player.AttackInterval`, ближайший соперник впереди в `Range`). HP у всех 100
  (`Pvp.HP`, атрибуты `PvpHP` / `PvpMaxHP`), удар — доля HP цели `PvpRules.Share(Pvp.Blow, сила, сила цели, дома)`; хозяин в своём музее
  и на его крыше — ×1.5. Полоски HP над бойцами — `UI/HpBars` (5 с после удара). `DamagePlayer(цель, ДОЛЯ, от кого)`. HP 0 — нокаут: отброс (как у босса), скорость и прыжок 0, звёзды (BillboardGui, тег
  KnockStars), атрибут Knocked, 8 с неуязвим, потом полный HP; вор с добычей — `TheftService.OnDefeated`. Встал — 3 с под
  защитой (`Protect`, `Unprotect`, `IsProtected`, D126): не бьют и устройства не видят; попал сам, начал кражу или взлом — снята.
  Клиент `PvpController`: ЛКМ и кнопка «Удар» (Stud-UI, только телефон и Судная ночь), эффекты PvpEffect (замах плечом
  через `Util/Joints`, ключ Swing; вспышка Highlight, «-N», «НОКАУТ!», тряска камеры), свой нокаут — PlatformStand;
  числа — `UITokens.Pvp`.
- Пространство музея (D52): `Shared/MuseumSpace` (сервер и клиент: подсказка «Украсть» только внутри музея) — Inside (зал или открытая галерея в осях участка; ею же пользуется DefenseService) и Sees (луч через Building и Showcases участка, детали без столкновений лучу не мешают). `TheftService.reachable` — рядом, внутри и видит экспонат; `TheftLedger` — пауза RetrySeconds после провала по вине вора (Fail с now).
- Сохранения (D52): `DataService.saveIfAllowed` — единственный путь записи профиля из наших вызовов (SaveAndWait и таймер RequestSave): только активный профиль этого игрока и не чаще `GameConfig.Data.MinSaveInterval`; отказ таймера — перенос на позже. Загрузка — `finishLoad` (конец сессии ловится сразу, неактивный профиль не отдаётся, игрок кикнут; Join без данных — тоже кик), `DataService.Handlers` (FinishLoad, Profile) — для тестов; `PlayerSession.Leave` — шаги в pcall, Release всегда; `TheftService.OnPlayerLeaving` — каждый экспонат ушедшего хозяина в pcall с запасной очисткой; `TheftService.confirm` — у ушедшей жертвы читает сохранение повторно (`Theft.ReadRetrySeconds`, до SaveTimeout), дальше — журнал; `TransferJournal.Prune` чистит только transfersIn.
- Ждущие передачи и время доставки (D53): при загрузке вора `DataService.ResolveTransfers` возвращает и id передач с решением «ждать»; `TheftService.WatchTransfers` (из `PlayerSession.Join`) раз в `Theft.ResolveRetrySeconds` до `Theft.ResolveWindow` вызывает `DataService.ResolveWaiting` (все чтения — до решений; решение только однозначное: метка жертвы → выдать/оставить, нет живой сессии и метки → убрать; живая сессия — ждать) и ставит выданное в реестр (Stored), подтверждение — `ConfirmResolved`. Время доставки: `TheftService` (carries: место, время, скорость, `MoveGuard.TransferDistance` при снятии) → `Util/DeliveryRules.MinSeconds` при сдаче → лог и атрибут `SuspiciousDeliveries`, без блокировки.
- Невозможные перемещения (D52): `Services/MoveGuard` — Step: «копилка» пути по горизонтали (пополнение скорость Humanoid × Tolerance в секунду, ёмкость Slack + скорость × Burst, смещение тратит, минус — нарушение) и полёт (коробка FootSize вниз мимо персонажей: выше прыжка + HoverSlack дольше HoverSeconds; сбрасывает только пол, падение не нарушение, у TrussPart — лазание, в капкане не проверяется). Mark — отметка (начало кражи, тестовые переносы). Teleport — единственный перенос сервером: путь до него проверяется (если игрока проверяли за Live секунд; нарушение вернёт следующий Step), в новой точке отметка, TransferGrace секунд не засчитывается только точка до переноса; точку капкана не меняет. Вызывают: DefenseService выброс у двери, VaultService, NightService, BattleService.keepInZone, CheckPins. Новый персонаж — новая отметка сам. TransferredWithin — для защиты: путь дальнего скачка (> TrackStep) не проверяется, только если сервер переносил за этот такт. Pin/Unpin (капкан, PvpService), CheckPins раз в Tick. Числа — `GameConfig.MoveGuard`; `Enforce` = false — режим логирования (нарушения в лог и атрибут игрока `MoveViolations`; TheftService не срывает кражу, CheckPins не возвращает). TheftService: при переноске (sweep) и сдаче — Step; при Enforce нарушение → добыча владельцу. Без банов.
- Устройства защиты (D52): путь вора за такт проверяется с высотой — `DefenseRules.ZoneHit` (ловушка, капкан: круг радиуса по полу и высота меньше TrapHeight на отрезке пути), `CrossedLaser(..., top)` (высота на отрезке пересечения луча); высота между тактами — по прямой. `m.last` хранит точку и корень: нокаут, смерть, новый персонаж — без пути.
- Процедурные движения суставов (D18, D51): `client/Util/Joints` — сустав Motor6D или AnimationConstraint (так у R15 в
  Studio 2026-11-07); смещение позы по ключу накладывается на Transform аниматора в PreSimulation (у AnimationConstraint
  смещение точек крепления аниматор гасит), смещения складываются, без накопления. Сгибать — вокруг поперечной оси
  персонажа (`Joints.Axis`), так одинаково у R6 и R15. `Controllers/TrainingController` — подъём гантели у всех игроков с
  атрибутом Training: фаза по `workspace:GetServerTimeNow()`, верх подъёма в момент начисления силы; R15 — плечо, локоть,
  кисть, поясница; R6 — плечо; числа — `UITokens.Training`.
- Единый инвентарь (D46): все предметы игрока — `items[uid]`, place `slot` (Displayed) или `storage` (Stored), без
  ограничения количества. `Shared/Inventory` — чистые функции: `Normalize` (миграция и проверка при каждой загрузке:
  экспонаты на несуществующих или занятых постаментах — в инвентарь, ничего не удаляется, повтор не меняет данные),
  `Summary` (всего, выставлено, доход), `CountOnSlot`. Правило фаз — `Shared/GameTime`: `ExhibitLock(t)` (менять
  экспонаты нельзя в подготовку, Судную ночь и 10 с доставки), `TheftPhase(t)` (Open / Delivery),
  `DeliveryWindowEnd(t)`; `GameConfig.Time.DeliveryGrace` = 10.
  В профиль попадают только экспонаты (`Displayed`) и хранилище (`Stored`).
- Состояния экземпляра предмета — `ItemRegistry` (uid → state), граф в DESIGN.md §1:
  OnMap → Carried → Displayed ⇄ Stored, MoveSlot / SwapSlots на витринах.

## Сервер (`src/server`)
- `Main.server` — RemoteEvent'ы, LEGO-материал, постройка мира, запуск сервисов; вход/выход — `Services/PlayerSession`.
- Services: `DataService` (профиль), `PlotService` (5 участков, музей D48-C), `ItemRegistry` (состояния), `CarryService`
  (подбор/перенос/бросок, `AttachCarried`), `BossLootService` (4 предмета у каждого босса, D37, D10 исчезновение), `MuseumService`
  (выставить, переставить, повернуть, презентация), `InventoryService` (D46: единый инвентарь — сундук «В инвентарь», постамент «В инвентарь», окно: InventoryAction Display / Remove / Replace откуда угодно, правило фаз `MuseumService.ExhibitsUnlocked`, событие InventoryChanged — весь инвентарь; шлётся и по `ItemRegistry.OnChanged` (Stored/Displayed владельца, раз в кадр) — окно видит выставление из рук, перестановку и кражу), `GymService` (D34:
  такт качания — владелец в поле своего двора, сила = Power[уровень] × (1 + сила музея D31); гостю подсказка;
  «Улучшить» — подсказка на табло и запрос GymUpgrade, все проверки на сервере; атрибуты игрока Strength,
  Coins, DumbbellLevel; D51: огромной гантели во дворе нет — тренирующийся (своё поле, пустые руки, жив, не в
  нокауте; проверка каждые `Gym.StateCheck` с и сразу по CarryingItemId / Knocked / Died) получает атрибут Training и
  гантель уровня в правую руку — `World/HandDumbbell` (модель `Dumbbell01…10` из MeshModels, уменьшенная до
  `Gym.HandDumbbell.Length`, MeshPart без массы и столкновений, WeldConstraint к RightHand / Right Arm); сила — на
  границах `Gym.TickSeconds` общего серверного времени). Скорость от силы — `Shared/Speed` + `CarryService.RefreshSpeed`.
- `Services/PlayerSession` — вход (участок → профиль → здание и гантель → музей → хранилище → сообщение) и выход;
  один путь для игры и тестов (`Join(player, { mock = true })` — профиль в памяти, ProfileStore.Mock).
- Тесты (`Server/Tests`, только Studio, в Play): `ServerTests.Run()` через `ServerStorage.DevTools.RunServerTests`
  — 23 сценария (двое тестовых игроков, время и ночь, предметы у боссов) (`TestPlayer`: таблица с полями Player и персонаж-манекен, UserId < 0).
  Действия — теми же обработчиками, что подсказки (`MuseumService/InventoryService/GymService/CarryService.Handlers`).
  События клиенту — `Remotes.FireClient` (тестовому игроку пишет в журнал `Sent`). Это серверная симуляция:
  подсказки, интерфейс и сеть проверяются только на настоящих клиентах.
- Время (D37): `Shared/GameTime` — фаза, день и границы фазы как функция общего времени
  (`workspace:GetServerTimeNow()`, `GameConfig.Time`), круг 1 680 с (Судная ночь — раз в 5 ночей), одинаково на всех серверах и у клиента.
  `Services/TimeService` — такт 0.25 с, атрибуты ReplicatedStorage (Phase, Day, Cycle, PhaseStartsAt, PhaseEndsAt),
  `OnPhaseChanged`; обычная ночь — лунная: удача × `Throw.Luck.Moon`, небо вполсилы (D126). Тихая ночь (D126 п. 12, D129):
  `Services/QuietNightService` один раз за круг, за `Time.QuietLead` с до подготовки, решает по `Shared/QuietRules`, есть ли кого
  грабить (объявили подготовку — Судная ночь идёт вся); нет —
  атрибут RaidQuiet = номер круга, и `GameTime.At` вместо подготовки даёт день, вместо Судной ночи — лунную (`Plan` —
  расписание без подмены). Выключатель — `GameConfig.Time.QuietNight`. Studio: `DevTools.TimeScale/TimeSkip/TimeReset` (атрибуты TimeScale, TimeAnchorReal,
  TimeAnchorGame — их читает и клиент). `Services/NightService` — в Судную ночь (`GameTime.TrackClosed`; обычной ночью трасса и пушка
  работают, D124) барьер `NightBarrier` в воротах уровня 1
  (только на ночь), потеря несомого (`CarryService.LoseCarried`), вывод из коридора (`MapLayout.InDangerZone`) к
  месту появления и проверка раз в 0.5 с. Клиент: `Controllers/TimeController` — панель Stud-UI внизу справа
  (`UITokens.TimeHud`), фазу считает сам через `GameTime`.
- Босс 1 и бой (D40): `Config/Boss1DogRig` (скелет пса: 16 частей, точки вращения, габариты, 13 ключевых поз —
  генерирует `scripts/blender/boss1_dog.py -- . <превью> rig`), `Config/BossModels` (MeshId частей после импорта и
  карты), `Config/Battle` (тестовые числа боя, длительности состояний). `Services/BossService` — модель из частей на
  Motor6D от невидимого корня с AlignPosition/AlignOrientation (владелец — сервер), атрибуты для анимаций (State,
  StateAt, Moving, AttackSeq/Kind/At, HitSeq/At, HP/MaxHP); пока меша нет — блок цвета части. `Services/BattleService`
  — автобой: «Забрать» у предмета (BossLootService.OnTakeRequest) → Reserve предмета, подсказки босса выключены
  (SetOpen) → Wake → StandUp → ToCombat → Combat (удары по интервалам в цикле 0.1 с, урон в момент удара, промах если
  отошёл) → win (Award: предмет в руки) / lose (отброс LinearVelocity, без телепорта) / night / abort → Victory или
  Defeat → Return → FallAsleep (подсказки открыты) → Sleep. D49: побега нет — босс не уходит дальше Leash от места,
  боец заперт в зоне: стены `World/BattleWalls/ZoneWall_<n>` на границах зон (группа ZoneLock) сталкиваются только с
  группой ZoneFighter (атрибут InBattle → `Util/CharacterGroups`), сервер возвращает вышедшего в зону. Полоска HP
  (BillboardGui) — только над боссом; HP бойца — в Humanoid (MaxHealth = HP боя, Health ≥ 1, после боя прежнее) —
  стандартная полоса Roblox. Клиент: `Shared/BossAnim` (Transform суставов по состоянию и времени — смешение поз, циклы дыхания,
  шагов, выпады и попадания поверх) + `Controllers/BossAnimController` (Stepped, у всех клиентов одинаково, «Z z z»).
  Стыки без скачков (2026-11-10): каждый переход идёт по прежнему пути между ключевыми позами (`bridge`), а живые
  отклонения того, что играло (дыхание, покачивание стойки, шаг, выпад, танец, качание головы), гаснут, того, что
  будет, — нарастают; прямое смешение живой позы с ключевой нельзя: у пса задние ноги в позах сна и ходьбы повёрнуты
  почти на 180°, и `CFrame:Lerp` выбирал то одну, то другую сторону (скачок голени 1.4 ст. за кадр). Шаг в бою и по
  дороге домой включается и гаснет за WALK_BLEND (полшага) от смены Moving — атрибут `MovingAt`; уснув, дыхание и
  подёргивание уха набирают силу за полвдоха; разбудили, пока засыпал, — пробуждение с позы, где застали
  (`FromState`/`FromAt`, BossService.SetState); последний удар игрока в начале поражения не накладывается дважды.
  BattleService.goHome засыпает, когда босс остановился (Moving = false, не дольше `Battle.StopWait`), а не на ходу с
  `ArriveDistance`. Длительности `Battle.Timeline`, темп ходьбы и позы не менялись; проверка —
  `scripts/lune/check_boss_anim.luau` (75: стыки совпадают ≤ 1e-4, по кадрам нет одиночных скачков). Остаётся сетевая
  задержка (~2 кадра): новое состояние приходит с t ≈ 0.03, короткий рывок «бой → поражение» (0.15 с) начинается не с
  нуля — быстрая поза, не скачок.
- Босс 2 (D42, D43): `Config/Boss2TraderRig` (12 частей, 13 поз с теми же именами — `boss2_trader.py -- . <превью>
  rig`), `BossModels[2]` (карты Head/Body/Limbs, `TRADER_MESHES` пусто до импорта). Скелеты по номеру зоны — `RIGS`
  в BossService и BossAnimController (боссов без скелета нет на карте, их предметы без боя только в Studio).
  `BossService.Height` — рост по скелету (полоска HP над макушкой), сообщения боя — с `GameConfig.Biomes[i].boss`.
- Босс 4 «Сфинкс-лежебока» (интеграция 2026-11-12, решения D57 ещё нет — владелец запретил править DESIGN.md):
  клипы вместо поз. `scripts/boss4_to_luau.py` из `assets/models/Boss4_Sphinx.{rig,anim,colors}.json` пишет
  `Config/Boss4SphinxRig` (27 частей, 13 поз, `Clips`) и `Config/Boss4SphinxClips/<Клип>` (10 модулей, ≤ 85 тыс.
  знаков; сон и стойка — 15 кадров/с, остальное 30; кватернион + сдвиг только у частей со сдвигом). `BossAnim.Sample`:
  у скелета с `Clips` — `Shared/BossClips` (боссы 1–3 прежним путём). BossClips: Sleep — sleep_idle от StateAt;
  Wake/StandUp/ToCombat — один клип wake по Timeline; Combat — combat_idle, шаг walk по MovingAt, выпад, реакция на
  удар (во время выпада или шага — только голова и платок); Victory/Defeat/FallAsleep — свои клипы; Return — walk
  поверх позы stand; смена состояния — прошлое продолжается и гаснет за 0.25 с (разбудили, пока засыпал, — за
  Timeline.Wake). Раскачка стойки гаснет рядом с выпадами (`Calm`): клипы выпадов начинаются и кончаются позой combat,
  иначе хвост дёргался на стыке. **План атаки** (только боссы с клипами): BattleService пишет `PlanKind/PlanAt/PlanSeq`
  (время сервера будущего выпада + `Battle.AttackPlan.ExpectedDelay` 0.055 — средняя задержка цикла 0.1 с), первый —
  в начале ToCombat (запас 0.66 с на задержку сети), отмена — `PlanCancelAt` (игрок вне дальности, конец боя), у
  выпада — `AttackPlanAt` (пишется ДО AttackSeq). Клиент ведёт замах и выпад от времени плана; выпад без плана —
  сокращённый замах догоняет попадание. Время выпада, урон, HitDelay, интервалы — прежние. `Battle.Bosses[4].Closed` —
  босс строится только в Studio с DevMode (`BossService.ClosedAllowed`), в опубликованной игре зона 4 как раньше.
  Модель: игровая копия `assets/models/Boss4_Sphinx_game.{blend,fbx}` (7 916 треугольников, `boss4_sphinx_optimize.py`
  сняла 57 невидимых граней; утверждённая v2 не меняется), карты загружены (`assets/textures/art/IDS.md`, шаблоны
  `Server/Looks/Boss4_*`), мешей нет — блоки-заготовки цвета `colors.json`. Предпросмотр без загрузки:
  `scripts/blender/boss4_sphinx_fixture.py` → `Tests/MeshFixture/Boss4_*` (.gitignore) → `Tests/BossMeshPreview`
  (Edit, MCP). Проверки — `scripts/lune/check_boss4_player.luau` (50) и серверные тесты «Босс 4».
- Босс 5 «Йети-коллекционер» (шаг 2 D64, этап П — производство в Blender, в игру не подключён): каталог —
  `docs/BOSS5_CATALOG.md`, план файлов — `docs/BOSS5_STEP2.md`. Модель — `scripts/blender/boss5_yeti.py` (модуль и
  скрипт): формы утверждённого концепта `boss5/yeti.py`, 30 частей (Torso → Head/Jaw/EyelidL,R/BrowL,R/Monocle;
  UpperArm → ForeArm → Hand → Fingers; Thigh → Shin → Foot; Block (лёд) → BlockFrame, BlockTop (лёд) →
  BlockTopFrame, 4 экспоната Ex*), карты Head/Body/Limbs 1024², масштаб 2.03 (рост 24 стада). Позы — параметры
  скелета концепта (`frames(P)` → `pose_world` → `transforms` как у Motor6D; ноги — обратная кинематика по целям стоп;
  глыба на спине или в мире, `blend` матриц), у руки пятый параметр — поворот внутрь. Пишет `Boss5_Yeti.{fbx,blend,
  rig.json,colors.json}` (rig: 13 поз, `head_parts`, `ice_parts`, `attack_clips` bite→smash, swipe→ice_clap).
  Клипы — `boss5_yeti_anim.py` → `Boss5_Yeti.anim.json` (10 клипов, формат Сфинкса; проверка провала под землю с
  допуском 0.1 ед. и недотяга ног). Существа — `scripts/blender/creature_kit.py` (цикл art_oasis.py без изменений
  поведения, карта по редкости: Common 512²) + `art_glacier.py` (30 строителей) → `assets/models/art/boss5/`,
  `assets/textures/art/boss5/`; собирать по одному существу на процесс (`scripts/run_glacier.sh`): в одном процессе
  свет студии копится. Листы на просмотр и таблица весов D58 — `scripts/boss5_sheets.py` → `assets/concepts/boss5/sheets/`.
  Набор анатомии (D64) — `scripts/blender/anatomy_kit.py` (`import anatomy_kit as A`): `body` (ярусы-усечённые
  призмы по профилю egg / barrel / drop / pear / ball / dome, фаска D39, кольца яруса подобны — грани плоские, низы
  разных тел на разной высоте — без совпадений), `ball`, `limb` (звенья + шар-сустав), `flipper`, `foot`,
  `folded_wing`, `eye` (по нормали, утоплен ≥ 0.05; `closed` — сон), `snout`, `beak`, `facial_disc`. Мелкие тела
  (< 0.3) без фаски — бюджет треугольников. `GLACIER_OUT` — полная сборка вне assets (листы «до/после»).
  Анатомия (D64): `scripts/blender/joint_check.py` — `check_joints` (щель часть↔родитель > 0.05 стада, летающие куски,
  ось дальше 0.5 стада; тело на подставке может опираться на ноги-детей или ноги-соседей) и `check_bends` (пустота
  вокруг оси — сгиб раскрывается); вызывается из `creature_kit.run` и `boss5_yeti.py` (у Йети — во всех позах,
  экспонаты Ex* вне проверки — вморожены по замыслу). Лист-аудит — `scripts/boss5_anatomy_audit.py` (быстрая сборка
  `bash scripts/run_glacier.sh assets/concepts/boss5/audit/creatures quick` и
  `YETI_SHOTS=none … boss5_yeti.py -- . assets/concepts/boss5/audit/yeti quick` → отчёты).
- Подсветка мест добычи цветом редкости (D71, 2026-11-25): `World/SlotGlow` — `Ring(zone, slot, at, rIn, rOut, neutral,
  {height, sides 8|4, light})` строит кольцо из сторон (8-гранник: хорды по внешнему краю, через одну тоньше — без
  совпадающих граней; 4 — квадрат из длинных и коротких сторон) с меткой CollectionService `SlotGlow` и атрибутами
  Zone/Slot/Neutral (+ невидимый кубик со светом снизу), `Rim` — обод в стиле арены, `Mark` — пометить готовый неоновый
  диск. `ModelBuilder.Brick` понимает `tags` и `attributes`. `BossLootService.fill` красит место
  (`SlotGlow.Paint` → Neon цвета `UITokens.RarityColor`, свет 0.8), уход предмета из AtBoss (забрали, поймали, замена на
  рассвете) — нейтральный Plastic, свет 0; место ищется по своей таблице `glowOf` (реестр стирает `bossSlot` до
  уведомления). «Свалка» (арены нет, постаменты 4.4 × 4.4): `Ring(…, {hideEmpty, pulse})` r 3.25–3.55 (неон, h 0.14) +
  `Halo` r 3.55–4.3 (полупрозрачный неон 0.62, h 0.07; бруски + клинья встык — без тёмных нахлёстов); атрибут Alpha —
  без предмета Transparency 1, `Lit` и пульсация — `Controllers/SlotGlowController` (Pulse/PulsePeriod, 2.6 с), без
  света. «Барахолка» — 8-гранник r 3.0–3.5 и обод (латунь), без света (бюджет);
  «Подземка» — квадратная рамка 3.6–3.95 за монетами (пустая — жёлтая разметка), без света; «Оазис» — кольцо r 3.2–3.7
  вокруг золотого обода, со светом; «Ледник» — прежний неоновый диск под плитой помечен `Mark` (пустой — голубой).
- Подставки существ (D71): цвета — `scripts/blender/stand_colors.py` (читает `UITokens.Rarity` из UITokens.luau);
  `creature_kit.stand/epic_stand/legendary_stand` и листы концептов (`boss5/sheet.py`, `boss6/sheet.py`,
  `concepts510/sheets.py`) берут их оттуда. Epic — фиолетовый холм с друзами аметистов, Legendary — золото редкости
  (свои ключи `legBody/legS/legB`, золото существа не перекрашивается). Копии в `art_oasis.py` (босс 4) и `art_rats.py`
  (босс 3, исключение — гора золота трёх эпиков) не трогаем.
- Коллекция джунглей (босс 6, шаг 2): `scripts/blender/art_jungle.py` (вход, `quick` до утверждения аудита) + пакет
  `scripts/blender/jungle/`: `jungle_kit.py` (набор из концепта v2), `common/rare/epic/legendary.py` (порядок каталога,
  `collect` — свои функции и модули существ, сломанный модуль пропускается с `SKIP`), по модулю на существо
  (`<snake_case>.py` с `ITEM`). Кадры — `assets/concepts/bosses_5_10/boss6_prod/creatures/` (вне git). Лист аудита D64 —
  `scripts/boss6_anatomy_audit.py` (находки — `boss6_prod/audit.json`, таблица — `docs/BOSS6_ANATOMY_AUDIT.md`).
- Босс 5 «Йети-коллекционер» подключён 2026-11-24 (`docs/BOSS5_INTEGRATION_PLAN.md`), закрыт до выпуска (D64 п. 7):
  `scripts/boss5_to_luau.py` (rig.json + anim.json + colors.json) → `Config/Boss5YetiRig` (31 часть, 13 поз; поза
  `sleep` — первый кадр клипа сна: в rig.json нет опускания корня; `AttackClips` bite → smash, swipe → ice_clap,
  `AttackDefault`; `Eyes` — линза `Lens` (Neon, гаснет по каналу `lens` клипов); `Body` — выпуклый контур корпуса и ног;
  `Transparent` — лёд глыбы 0.45) и `Config/Boss5YetiClips/*` (10 клипов, в `.styluaignore`). Место глыбы во сне —
  `boss5_yeti.sleep_block` (4.9, 2.4, 145°), подобрано `scripts/blender/boss5_block_clearance.py` (пересечения рук и
  глыбы по треугольникам в позах sleep / alert / вдох — 0). Модель Open Cloud — 81588590365439 (v2, 2026-11-25; прежняя 115856961352655 —
  `Boss5_models.json`, отклонена). `BossService.makePart`:
  часть с `eye` — Neon без карт, `rig.Transparent` — прозрачность меша. `Battle.Bosses[5]`: база 1–4, сила D56,
  `BodyRange` (удар от контура, 3.5 ст.), ходит за игроком (`Leash` 40): погоня останавливает центр дальше на вынос
  контура в сторону игрока (`BattleService`, `outline`). Коллекция: `build_boss5_index.py` (роли ROLES5, OVERRIDE для
  ходуль кита, transparency желе и купола) → `creature_parts.py --boss 5` → `creature_rigs_to_luau.py` (метки D64,
  `creature5`); `ItemFactory` даёт части `transparency` и атрибут `GlassTransparency` (мигание D10 от неё). Меши —
  `Boss5_meshids_flat.json` → `bind_meshes.py` (`Boss5Yeti` → `YETI_MESHES`), карты — `bind_maps.py`, шаблоны —
  `make_looks.py`. Пока босс закрыт, `BossLootService` не выставляет слоты закрытого босса с живой коллекцией вне
  Studio/теста владельца (заготовки зон 6–10 стоят, как раньше).
  Зона 5 «Ледник» — `World/Models/GlacierHall` (772 части, 7 светов; D66, D67). Три прямых свободных прохода:
  центр |x| ≤ 7 (вход → площадка → перевал в леднике → выход) и полосы `MapLayout.Lane` |x| 48–66; каната нет,
  декор между проходами без столкновений. «Замёрзшее озеро» r 32 — насыщенный синий (к краю темнее; верх центра —
  `Arenas[5].floor` 0.7, плиты существ — `top` 1.08), снежинка — шесть тонких ломаных трещин с «ёлочками» (чуть
  темнее льда, не неон), неоновое кольцо по краю; плиты существ — тёмный круг, золотой обод, неоновое кольцо снизу.
  Задник — природный ледник (не замок; 2026-11-25, четыре захода по кадрам и двум кругам разбора критиков):
  ступенчатый массив — наклонные ярусы-скаты `TIER1` (бледный лёд) и `TIER2` (синие глыбы со снегом на верхнем
  крае; между глыбами щели 1–1.6 с тёмной глубиной `crevDeep` — расселины); из-за массива — пики `PEAKS` (`summit`:
  поворот и крен, снег `snowSide` на левом освещённом склоне и кончик на правом, у некоторых плечо; силуэт «V»: за
  Йети низко), позади отдельно — бледный дальний хребет `BACK` (воздушная перспектива; пики не заходят в него), обломки
  `RUBBLE`; над каждой полосой — перевал между двумя пиками с отвесным склоном к полосе (основания до |x| 47.4 и от
  66.6); у стен в конце зоны — ярусы (твёрдые ≤ 24) и пики без столкновений. Мостов, карнизов и сосулек нет; задние
  углы оснований не дальше z 47.4. Снег на склоне шире на ≥ 0.06 и задней гранью на 0.05 от оси вершины (иначе
  FaceCheck находит совпадения на крутых пиках). Таблички «В ДЖУНГЛИ» — на столбиках у полос и слева от центрального
  перевала. Ледяные скалы у стен: средний и верхний ярус наклонены к стене и повёрнуты, над каждой — пик своей
  высоты, без сосулек и снежной полки. Ели, 2 витрины, 2 пруда со светом, кристаллы, сугробы, наледи; кромки дорожек —
  спокойный голубой. Свет и сияние зоны — `Config/ZoneAtmosphere` (ниже).
  Проверки: `scripts/lune/check_boss5_clips.luau` (скелет, клипы = экспорт, подошвы, стыки, линза, контур),
  `check_creatures` и `check_world` с зоной 5, `check_project.py` (раздел босса 5), ServerTests «Босс 5: …» (4 теста).
- Босс 10 «Король-дракон» (этапы A и B, 2026-11-15; DESIGN.md не правился — исключение D52 для залпа ждёт записи):
  тот же путь, что у Сфинкса, — `scripts/blender/dragon10/v7_export.py` (поверх `v7_anim5.py`) →
  `assets/models/Boss10_Dragon.{rig,anim}.json` → `scripts/boss10_to_luau.py` → `Config/Boss10DragonRig` (52 части:
  49 дракона + 3 скипетра, `AttackClips`, `Turn`, `HeadParts`, `Membranes`, `Body` — контур тела, `VolleyOrigin`) и
  `Config/Boss10DragonClips/*` (15 клипов, 1.34 млн знаков; сон и стойка через кадр). До этапа C части — блоки.
  Новое включается только полями `Battle.Bosses[10]` (у 1–9 их нет, путь прежний):
  - `BodyRange` — дальность от контура тела в осях дракона (`BattleService.bodyDistance`, выпуклый многоугольник),
    иначе от центра; `reach = AttackRange + Reach` (D52) для обоих — 2.5 + 1 = 3.5 ст.
  - `Leash = 0` — не бежит, стоит на месте (`MoveTo(home)`), поворачивается к игроку; `TurnRate` (°/с) ограничивает
    `AlignOrientation.MaxAngularVelocity`. Клиент считает скорость поворота корня и ведёт клип «шаг на месте»
    (`Turn.Left/Right`, 90° за цикл) по накопленному углу — `BossAnimController.turnInput` → `BossAnim.Input.turn*`.
  - `AttackSides` — вид выпада по стороне игрока (спереди по кругу, слева хвост, справа укус); урон и интервал прежние.
  - `Volley` — залп (`Shared/BossVolley` — математика, общая с Lune): готов, если игрок вне ближнего боя, дальше
    `MinDistance` от круга и перед мордой (`FacingAngle`); объявляется планом `kind = "volley"` за `Announce`, затем
    `BattleService.startVolley` — цикл на Heartbeat: фиксация на `Lock` (`VolleyDir`), выстрел на `Fire` — Spherecast
    по карте (без босса и персонажей, RespectCanCollide) и земля, полёт — отрезок против капсулы, допуск `Grace`, урон
    `roll(bossDamage) × DamageScale` не больше `MaxHits` за залп. `finish` и пропажа цели — `endVolley` (отмена,
    `VolleyCancelAt`). Атрибуты модели `VolleySeq/At/Origin/LockAt/Dir/FireAt/EndL|C|R/CancelAt` → клиент
    `Controllers/BossVolleyController` (круг, руны, полосы, снаряды Neon с Trail, вспышки; без источников света).
  - Удар игрока: сервер на каждом автоударе пишет игроку `BattleSwingAt`/`BattleSwingSeq`;
    `Controllers/PlayerSwingController` играет `Battle.Player.Swing.Animation` (Action, движение не трогает) только
    в зонах `Swing.Zones` — анимации нет (`nil`), механизм молчит.
  - Перепонки (вариант A): `Rig.Membranes` + `BossAnimController.membraneBones` (`Bone.Transform = rest⁻¹·T·rest`) —
    спят до импорта skinned MeshPart (этап C). Проверки: Lune `check_boss10_clips` (68), `_player` (14), `_volley` (10),
    серверные тесты «Босс 10» (4), `check_project.py` (подключение).
  - Этап C (2026-11-15, настоящая модель): `scripts/blender/dragon10/v7_game_export.py` запекает 6 атласов 1024²
    (BodyA/BodyB — половины корпуса, Head, Front, Hind + скипетр, Tail + перепонки; ~17 текселей/стад, кольца D39 —
    1.3–1.5 текселя) и пишет `Boss10_Dragon_game.fbx` (52 части + Body_2 + EyeL/R) и `Boss10_Dragon_wings_game.fbx`
    (перепонки + скелет крыльев, ≤ 2 кости на вершину), сводку `Boss10_Dragon_game.json`; режим `eyes` — канал глаз
    клипов → `Boss10_Dragon.eyes.json`. Загрузка — Open Cloud (Model 139253334200457 и 104012151110699), карты —
    upload_image (`assets/textures/art/boss10/Boss10_maps.json`); привязка — `scripts/boss10_bind_after_import.py`
    (вывод сборщика в Studio → BossModels `DRAGON_MESHES`, `Boss10_meshids.json`, `Boss10_wings_bones.json`), затем
    `make_looks.py` и `boss10_to_luau.py` (Extras, MembraneMesh, Eyes, eyes в клипах). BossService: добавочные меши на
    Weld к суставу, перепонки на Weld к Body, их Bone — на частях своих суставов (их двигает тот же Motor6D; клиент
    кости не трогает). Глаза: `BossClips.Eyes` (тот же клип и время, что поза) → BossAnimController `applyEyes`
    (Neon FFB020 ↔ SmoothPlastic 43258F). Закрытый дракон в Studio стоит на `World/Models/TestArena`
    (`MapLayout.TestArenas[10]`, x 330, в полосе z зоны 10). DevTools `FightTest` — HP боя и место бойца (Studio).
  - Этап C.1 (2026-11-15, на просмотре): клипы перевыгружены через `scripts/blender/dragon10/v7_paw_fix.py`
    (подменяет поправку наручей v7_anim5: норма касаний — от обеих стоек, отвод — огибающая ≤ 3°/кадр; режимы
    export / check / diag; прежние данные — `assets/models/backup_anim5/`). Текстуры v2 (не подключены):
    `scripts/blender/dragon10/v7_tex_v2.py` запекает по загруженным FBX (та же развёртка) окклюзию всех частей вместе
    (1.4 и 6 ст.), нормаль и высоту → `scripts/boss10_tex_v2.py` собирает цвет поверх v1 + карты металла,
    шероховатости и маску свечения (`assets/textures/art/boss10_v2/`, ID — `Boss10v2_maps.json`). Подключение —
    новые Looks (make_looks) с этими ID; поменять ColorMap во время игры нельзя (новая картинка не грузится).
- Доход (D40): `Config/Items.income` у каждого предмета; `Services/IncomeService` — раз в секунду монеты владельцу за
  экспонаты Displayed, атрибуты Coins и Income, надпись «+X/сек» над экспонатом (MuseumService.PlaceExhibit);
  клиент — плашка «+X/сек» над монетами (GymController).
- Модели предметов D39: `Config/ItemModels` (Models: MeshId из импорта, карты, размер, turn; Roughness);
  `Util/ItemFactory` — MeshPart + копия SurfaceAppearance из `Server/Looks`, приварен к невидимому хитбоксу; без меша —
  заготовка из Items. `Server/Looks/*.model.json` — шаблоны карт (Rojo; `scripts/make_looks.py` из ItemModels и
  BossModels): свойства карт SurfaceAppearance скрипт игры задать не может. MeshId после импорта —
  `scripts/bind_meshes.py <json>` (json — имена MeshPart импорта → MeshId).
- Предметы у боссов (D37, D38): `Config/Items` — коллекции босса 1 «Свалка» (D78/D81: монстры `creature1`, пачками;
  20 чудес D40 убраны из игры) и босса 2
  «Музей безумных находок» (30, D42, `find`; до импорта — заготовки), черновые 3–10 (вид — заготовка), прежние
  предметы боссов 1–2 — `legacy` (только для старых сохранений);
  `Progression.BossLoot` — шансы по группам боссов. `Services/BossLootService` — слоты `MapLayout.ArtSlotPoints()`
  вокруг `MapLayout.BossSpot` в каждой зоне (верх постаментов или площадка `MapLayout.Arenas[i]` с поворотами), заполнение при старте и на каждом рассвете (`TimeService`), состояние реестра
  `AtBoss` (`ItemRegistry.CreateAtBoss`, у записи `boss`), подсказка «Забрать» — без боя только в Studio+DevMode
  (`GameConfig.Bosses.FreeTakeInStudio`), D10 для брошенных. В профиле у экспоната `boss` и `source = "boss"`.
- Util: `ItemFactory` (вид предмета: корень-Part; если есть меш в `Config/ItemModels` — корень невидимый хитбокс,
  а меш «Visual» приварен Weld'ом; `Preload` грузит меши при старте), `PartBuilder` (участок: части с механикой — Floor,
  Showcases/Showcase_i, Chest, Sign, Lamps/Lamp_i/Bulb/PresentationLight, Exhibits; здание `Building` — меши
  музея уровня ceil(L/2), декор на чётных, `SetBuilding`; невидимые стены `Walls`; окружение витрин — `Models/Museum`),
  `Prompts` (подсказки музея с атрибутом Action; `BindHold` — удержание «Украсть»/«Взломать»: отмена ждёт
  `GameConfig.HoldRelease.ReleaseGrace`, т. к. конец удержания приходит раньше Triggered; начало до `BeginGrace` ждёт,
  пока сервер увидит игрока на месте — параметр `ready`), `Validate`, `RateLimiter`,
  `Notify`, `Log`, `DevTools` (только Studio + DevMode: `ServerStorage.DevTools` — BindableFunction Info, GiveCoins,
  RunServerTests и TimeScale/TimeSkip/TimeReset; из MCP — атрибуты `RunTests` → `TestReport` и `Command` →
  `CommandResult`; команда `BossSlot` кладёт выбранный предмет в слот босса).
- Тестовый режим владельца (решение владельца 2026-11-16, проверка дракона обычным клиентом): `Util/OwnerTest` —
  вид сервера `Off` (Studio, `GameConfig.OwnerTest.Enabled = false` или не DEV-место 10776417796 / 81392528393796),
  `Normal` (обычный сервер DEV-места), `Test` (резервный сервер DEV-места: `PrivateServerId` есть,
  `PrivateServerOwnerId == 0`; создаёт только `OwnerTestService` — check_project следит, что `ReserveServer` /
  `ShouldReserveServer` больше нигде нет). Владелец — `game.CreatorId` при `CreatorType.User`. `OwnerTestService` —
  команды чата через `Player.Chatted` (место на старом `LegacyChatService`): на обычном сервере `/test` → перенос
  владельца `TeleportAsync` с `ShouldReserveServer`; на тестовом `/fight` (бой за слот 1 дракона, HP бойца и босса
  только этого боя из `GameConfig.OwnerTest`; `/fight N` — с боссом зоны N 1…10, решение владельца 2026-11-24; зона
  без боя — отказ `BattleService.Begin`; место бойца — `OwnerTest.Spots[N]` или `DefaultSpot`), `/win` (HP босса 1,
  боец на `WinAt`, если оно есть — у дракона; ходящие боссы подходят сами), `/day`, `/night`
  (`TimeService.SkipTo` разрешён и тут), `/exit`, `/help`. `Main`: на тестовом сервере чужих кикает, владельцу —
  `PlayerSession.Join(player, { mock = true, veteran = true })`: профиль `ProfileStore.Mock`, журнал Transfers в
  памяти — в DataStore ничего не пишется. `BossService.ClosedAllowed` = Studio+DevMode или тестовый сервер.
- Участок (D35, музей Б D101): `PartBuilder.BuildPlot` — постоянные части: невидимая точка `Floor` (OwnerTag),
  здание `MuseumB.BuildBuilding`, 20 мест `Showcase_n` (невидимое столкновение размером постамента; дочерние `Top` —
  верх-индикатор, `Lamp` — SpotLight; атрибуты Slot, Occupied, Open, Zone, UnlockLevel, Reach), `Chest`, двор: GymField,
  SignPost. `PartBuilder.SetLevel` (из `PlotService.ShowLevel`) — открыты места с `slot ≤ GameConfig.Museum.SlotsByLevel`, за
  ними стоят ещё `Museum.LockedShown` (2) закрытых, остальные — без родителя (деталь — в `plot.showcases`);
  атрибут участка MuseumLevel. Участки — `MapLayout.PlotXs` (шаг 90), фасады на z 80. `PlotService.ShowDumbbell` — огромная гантель уровня владельца.
- **D101 пушки (шаг 7; D102 — появляется у игрока):** `World/Models/Cannon.Build(cf, parent, ownerUserId, bornAt)` — корпус 16 Part (LegoSquares, со столкновением)
  + 5 мешей набора без столкновений (`World/CannonKit`, генерирует `scripts/cannon_to_luau.py` из
  `assets/models/cannon/cannon_kit.json` + meshids; набор и FBX — `scripts/blender/cannon_preview.py … export`,
  ассет 134152594484326); золото — Metal ECB23A, искра — Neon. Ствол — модель `Barrel` (3 меша), `WorldPivot` на оси
  цапф (`CannonKit.Pivot`), LookVector — к дулу (27°). Метка `Cannon`, атрибуты OwnerUserId, BornAt, Vanish, Bore,
  ModelStreamingMode Atomic. **D102:** в мире пушек нет (`WorldBuilder` — пустая `Map.Cannons` и `Cannon.Preload`);
  место — `MapLayout.CannonPlace(x, taken)` (ближайшее к игроку, между центрами ≥ `Cannons.gap` 14, |x| ≤ `max` 32 —
  не в стенах; выбирает так, чтобы до `count` 5 пушек место было всегда — иначе 3 пушки через 19 стад закрыли бы
  полосу), `CannonFrame(x)` (z 8.6, на клетках полосы); полоса — `MapLayout.OnThrowStrip`. Таблички и подсказки нет.
- **D116 кнопка «To Cannon»:** `Controllers/ToCannonController` (кнопка внизу по центру, видимость раз в 0.2 с) → `ThrowController.ToCannon`
  (сцена `STEPS.ToCannon`: темнота, запрос, ответ; управление и интерфейс на это время убраны) → `ThrowAction` «ToCannon» без аргументов →
  `ThrowService.ToCannon` (решает сервер, `MoveGuard.Teleport`). Правила отказа и места общие — `Shared/ToCannonRules`, числа —
  `Config/Throw.ToCannon` и `UITokens.ToCannon`. Атрибуты игрока: `GuideStep`, `CannonAt`, `CannonReadyAt`, `CannonDenied`. Команда
  D117: кнопки нет ещё `HandsPause` (1 с) после освобождения рук — только у клиента; занятое место (`ThrowService.spotFree`: другой игрок,
  твёрдая деталь) — ближайшее свободное вбок (`ToCannonRules.FreeX`, x ±32). `ThrowService.People` — подмена списка игроков в тестах.
  В X3 брошенный монстр не твёрдый: место с ним занято по `ItemRegistry` (`ToCannonRules.Lying`, `Covered`, габарит по осям мира), дальше — вбок. Проверка — `check_to_cannon X3`.
  DevTools «ToCannon <userId>» нажимает кнопку без мыши, мимо проверки видимости. Проверки — `check_to_cannon`, `check_hud`, серверный тест D116.
- **D101 пушка-сервер (шаг 8; D102):** `ThrowService.Board(player)` — Heartbeat (`watchStrip`) замечает заход на
  полосу и сажает (отказ — сообщение раз за заход, флаг `onStrip` сбрасывается вне полосы и при выходе); пушка — в
  `standing` (занятые места, пока не удалена; своя прежняя уходит сразу), корень закреплён в стволе у казны
  (`Cannon.SeatFrame`, `MoveGuard.Pin`); исчезает (`vanish`: атрибут Vanish → через `Cannon.VanishTime` удаление) через
  `Cannon.VanishAfter` после выстрела и сразу при `release`; шкала `Start` только из пушки; выстрел `launch` — корень ведёт
  сервер каждый Heartbeat по `Shared/FlightPath.Plan/PlanAt` (числа — `Throw.Show` полёта Ловибума), `MoveGuard.Guide`
  снимает проверку; приземление — `MoveGuard.Teleport` в место покоя. Отмена (Cancel, время, ночь), выход
  из игры и гибель — один `release`. Полёт клиентам — поле `cannon` события ThrowFlight (from, impact, rest, stand,
  flight, total). Клиент берёт путь прямо из `Shared/FlightPath`. Тестам — `Handlers.Land/Flight/Step/Watch/Reset`; в `cannon` —
  модель пушки.
- **D101 пушка-клиент (шаг 9):** заряд у всех — атрибуты модели пушки `ChargeAt/ChargePeriod/ChargePhase` (ставит
  ThrowService), их читает `World/CannonShot.Step` (ствол `Barrel` PivotTo, стрелка `Needle` от вложения `Dial` на
  `DialFace`); выстрел — `CannonShot.Fire` по событию ThrowFlight (у всех; звук — у чужих). Свой полёт —
  `ThrowController` (`D79.flyer`: корень по `FlightPath.PoseAt` каждый кадр, время — `FlightPath.CatchUp` к часам
  сервера), чужой — `ThrowFlightController`. ThrowResult тоже несёт `cannon`. Studio: DevTools `CannonBoard`,
  `CannonCancel`, `CannonGhost <uid> <x> [с]` (D102: пушка у копии персонажа рядом, заряд и полёт — чужой полёт в
  одном клиенте). D102: облачко `CannonShot.Puff` (новая пушка — по BornAt, исчезающая — по Vanish) в
  `ThrowFlightController`; панель выбора Ловибума — у полосы (`D79.nearStrip`: атрибуты модели ThrowEdge,
  `Cannon.PanelReach`); `CannonBoard <uid> [x]` — на полосу.
- **D101 шаги 10–11 (поимка у игрока, перенос):** после удара — режим рук `D79.hands` (`FlightPose.Start(ch, "Hold")`):
  сцена по-прежнему считает `s.rest` точкой на земле, `placeBall` поднимает шар в ладони (`D79.ballLift`) и растит до
  `LovibumScale` за `HoldGrow`; в Pov игрок поворачивается к монстру (`hands.face`), монстр бежит к шару
  (`HoldReach`). Камера: старт — `D79.chaseStart` (`Show.StartEye` от пушки, над стволом ≥ `StartClear`), погоня —
  `Show.ChaseEye` в осях тела летящего (`D79.course`/`alongCourse`: вправо, от спины, назад с наклоном дуги)
  × `D79.bodyScale` (голова–стопа ÷ `BodyNorm`) + упреждение 2v/k пружины. Перенос: `ThrowService.sendHome` в
  `reveal(player, true)` (Shown, таймер; не при новом броске и выходе) → `MoveGuard.Teleport` к `Cannon.Home` в осях
  пола музея Б, атрибут игрока `HomeAt`; клиент `STEPS.Out` держит затемнение до `HomeAt` (≤ `Show.HomeWait`).
  Studio: атрибут игрока `DevShotSound` — пробный звук выстрела (свой — `D79.launchSound`, чужой — `CannonShot`).
- **D128 бросок без пропуска, посадка на ноги (2026-12-25):** одна поза полёта `FlightPose` (своя и чужие; время —
  `pose:Time(plan, t)`): за `Cannon.Show.Land.Turn` до касания тело встаёт (`FlightPath.Upright`), наклон вниз ≤
  `Land.Down`, у R15 присед `Crouch`; после касания корень вертикален, лицом по полёту. Капсула — в ладонях и у чужих, пыль — у
  ног. `Controllers/UprightController` выключает FallingDown и Ragdoll у своего персонажа. Сервер: `Util/Standing` —
  высота корня над полом (`Height`: у R6 + 2), пол под ногами (`Ground`: только твёрдое, без чужих тел и ноши),
  строка журнала `[Landing]` через 1 с после посадки и переноса (`Report`); `MoveGuard.Teleport` гасит вращение.
  Конец показа держит сервер: `Pending.ready` = посадка + `Show.ShownShare` × `CaptureScene.Duration` (босс — оба
  акта), ранний «Shown» ждёт до него; пока показ идёт — посадка, «Sell» и «Drop» отвечают «Finish catching first»
  (`CarryService.IsShowing`), действия `AutoSell` у ThrowAction нет. Проверка — `scripts/lune/check_landing.luau`.
- **D130 вылупление (2026-12-25):** правила — `Shared/HatchRules` (срок по цене, шар, рост шара), числа — `Throw.Hatch`.
  Поля особи `hatchAt` (время сервера) и `ball` (вид Ловибума) — в реестре, в записи профиля (`Inventory.Normalize`
  чистит негодные), в строках окна инвентаря и атрибутами детали `HatchAt`, `HatchBall`. Срок ставит
  `ThrowService.resolve` в миг выстрела (не в обучении и не боссу; множитель `HatchScale` — только Studio). Доход:
  `IncomeService.TotalFor(userId, now?)` пропускает закрытых, сообщение «hatched!» — оттуда же, раз за такт, первый
  такт после входа молчит. Клиент: `CreatureController` прячет закрытого (и под завесой) и ведёт список `Closed`;
  `HatchController` рисует шар «Hatch» внутри корня монстра, подпись (`Shared/ItemLabel`, общий с `ItemFactory`),
  раскрытие и прыжок с пылью (`PresentationController.Drop`), показ редкого гостя — `PresentationController.Hatched`;
  за `Hatch.Soon` с собирает карты монстра (`MonsterWarm`), иначе он выскочил бы серым. Инвентарь: закрытый —
  отдельной карточкой со временем. DevTools: `ThrowHatch <множитель>|off`; атрибуты папки `HatchAfter` (с) и
  `HatchBall` — монстры `Exhibit`, `Keep` закрыты. Проверка — `scripts/lune/check_hatch.luau`, `check_inventory`.
- **D131–D132 сила за полёт, босс чаще, гости (2026-12-25):** `GymService.Gain(игрок, секунд)` — сила за N секунд качания
  своей гантелью с бонусом музея, `Give` — начислить (профиль, атрибут, скорость; «+N» и `OnTrained` остались у гантели).
  Число считает `ThrowService.resolve` один раз, до `launch` (`Throw.Training`: Land 10, Perfect 20; обучение не пройдено — 0),
  несёт `flights[игрок].training` и `ThrowResult.training`, начисляет `land` — смерть и выход в полёте силы не дают. Показ —
  `ThrowHud.Sum(…, gain)`: значок и «+N» под строкой метров, до «1 из N». Босс — `Throw.StageBoss` 1/250…1/100 (D134). Гости зон
  5–12 — `GameConfig.OwnMonsters.Guests`, `ThrowRules.Pool`: свои — тот же биом и ступень, остальные — прошлые зоны четвёрки
  и гости. Проверки — `check_throw_rules`, темп — `sim_pace` (зона 12: 150 мин, сила: 215, первый босс: 114).
- **D101 шаг 12 (уборка):** удалены `World/ThrowPose`, `World/GroundCrack`, обёртка `World/ThrowPath` (путь — прямо
  `Shared/FlightPath`, без `OnEdge`/`NearEdge`), `Throw.Show.Windup`, `Throw.Crack`, `Sounds.GroundCrack`,
  `Capture.Throw`, `LaunchDelay`, числа камеры замаха. `DevShotSound` — слои через «+» (выстрел + свист через 0.05 с).
  Подписи над предметами (`ItemLabelController.hudZones`): запретные зоны — таймер, плашка зоны, строка объявления
  (`Announce`) и каждое уведомление (`Toasts/Column`); задевшая подпись — `LabelLayout.BelowZones` (вниз под зону не
  дальше `ItemLabel.ZoneDrop` высот), иначе гаснет.
  Шаг 13: «Shown» во время полёта — `homeLater[player] = rest`, перенос из `land()`; `sendHome(player, rest)` — только
  в `Cannon.HomeReach` от места приземления (`pending.rest` = `plan.rest`), не с Stolen, не в капкане/нокауте/пине;
  `boardRefusal` — отказ при `Snared`/`Knocked`/`MoveGuard.IsPinned`; ночь снимает и сидящих в стволе.
- **D100 золото:** `ItemFactory` (dressRarity) — при Rarity = Legendary карты `Looks/<вид>` → `Looks/<вид>_Gold`
  (`make_looks.py` из `assets/textures/gold_maps.json`); нет шаблона — свои карты.
- **Набор музея (D117, `Config/MuseumSet`):** все числа, зависящие от размера музея, — в одном наборе: `MuseumSets/X3` + `MuseumLayoutX3` (в игре с 2026-12-24, D123) или
  `MuseumSets/Old` + `MuseumLayoutB` (прежний музей; `MuseumLayoutB` не удалять — из него считается X3). Имя — `Config/MuseumSetName`; в Studio без правки файла —
  атрибут `MuseumSet` у `Workspace` до запуска. Код берёт `MuseumSet.Layout` (раскладка здания), `Map` (границы, край каньона, участки с поворотом и
  стороной тумбы, порядок, качалка, лавки, деревья), `Reach`, `Defense`, `NightSpeed`, `Size`, `Home`, `Camera`, `See`, `OwnerTag`,
  `Presentation`; `MuseumLayoutB` напрямую не звать. `MuseumSet` не зовёт `GameConfig` (тот читает набор). Проверки Lune: `check_museum_layout`,
  `check_roof_boss`, `check_defense`, `roof_heights` принимают имя набора словом (пусто — набор игры); `check_museum_x3` — новый набор целиком (поля, хранилище,
  тумба, пять участков); `dump_museum <файл> [Old|X3]` — слепок: сравнить `diff` до и после правки, старый набор не должен меняться.
- **Площадь музея ×3 (D117 п. 5):** `World/Plaza` (только при `MapLayout.Plaza`, у старого набора — nil) — земля, дорожки, кусты, деревья, край
  каньона по числам `MuseumSets/X3` → `Map.Plaza`; `World/Blocks` — общие кубики для столбов. Участок поворачивается целиком
  (`Plots[i].turn`), `side` ±1 — с какой стороны крыльца тумба; при −1 `RoofSlots` отражает x мест крыши, чтобы место 21 было у входа. Тумба
  — `MuseumB` по `MuseumLayoutX3`, имя хозяина на `Building.PlinthSign`. Ширина каньона (`Map.CanyonOuter`) — отдельно от ширины площади.
  Вода — `Map.Water` набора (`WorldBuilder.BuildWater`); шире 3000 нельзя: за |x| 1500 стоят длинные зоны (`CanyonThemes.Long`).
  `Reach.DropAbove` — на сколько выше ноги игрока ищут пол для брошенного монстра: в X3 6.5, иначе он оказывался внутри тумбы 7.5.
  `RoofShow <участок> …` в X3 ставит первого Легендарного на тумбу, если место 21 пустое. x тумбы — `Map.Plots[i].plinth`.
  `MuseumFill <участки | all> [off]` — все места живыми монстрами для показа (без ItemUid и Slot: кража, доход и реестр их не видят; `LifeSeed`,
  босс — тег `RoofBoss`), постаменты — `PartBuilder.ShowPlace`.
- **Переезд места 21 (D118, только при `Layout.Plinth`):** место считает одна функция `RoofSlots.Place(slot, origin, height, side, plot, locked)`: без `ExhibitLock` место 21 —
  тумба, остальное — крыша; её зовут выставление, такт и показ нового экспоната. Замок снимается на 10-й секунде дня без смены фазы, поэтому `MuseumService.settlePlinths` идёт
  тактом `Time.TickSeconds` и из `OnPhaseChanged` (в Old такта нет); двигает только деталь в состоянии Displayed. Статуя — только `MuseumService.RefreshPlinth(plot)` (атрибут
  `PlinthStatueHidden` здания). Знак клиенту — атрибут участка `PlinthMovedAt` → `PlinthDustController` (`Config/CaptureVfx`, событие Plinth; `hold` — доля жизни без прозрачности; точки на 4
  выше места, иначе снизу их закрывает кромка тумбы). Подпись дохода — `See.IncomePlinth` 180, на крыше 90. Тест — «D117 переезд места 21».
- **Защита по набору (D118):** ширина ловушки и капкана — `DefenseRules.ModelScale` (радиус срабатывания / радиус рисунка): её берут модель (`World/Models/Defense`) и образец
  расстановки. Луч — `Defense.Laser.Beam`; робот — `DefenseRules.InRobot` (корень ниже `Robot.Top`: ×3 — 20, прежний — без предела). Вид двери — `Layout.Plot.Door.Look`. Подсказка взлома —
  у `Door.Hack`: если точка дальше 1 стада от середины полотна, то на Attachment `HackPoint` внутри `Panel`. Закрытую дверь держит сервер (`DefenseService.tick`, 0.2 с): низкие стенки и арки
  крыльев открыты. Луч указателя пропускает погашенное камерой (`UITokens.Defense.GhostRay`; только X3, 5 раз).
- **Опущенная лестница крыши** — `CanCollide` и `CanQuery` вместе; поднятая и в движении — ни того, ни другого.
- **Просветы на графике 1 (D117 п. 14б):** `World/FarWalls` — лист в толще задней стены, `UnionAsync` один раз в pcall после появления точки спавна, копии на
  пять музеев; `FarWallController` прячет лист своего музея, пока игрок внутри. Числа — `MuseumLayoutX3.FarWall`.
- **Брошенный монстр:** `CarryService.clearDrop` — на полу рядом (`DropFit.Sides`, `Back`), потом над наклоном до `Rise`, потом на полу внизу; пробная деталь
  его размера без низа до `Lift`. В X3 не твёрдый (`Reach.DropSolid`).
- **D101 музей Б (с шага 3.2 — на всех участках; `Util/PartBuilder`):** `Config/MuseumLayoutB` — корпус, 20 мест, свет и мебель
  в осях музея (начало — середина фасада на земле, вход в −z); `World/MuseumBKit` — меши набора отделки (генерирует
  `scripts/museum_b_to_luau.py`; неподвижная отделка — в осях музея, повторяемые — вокруг своего начала, без поворота
  FLIP); `World/Models/MuseumB.Build(origin, parent, {owner, exhibits})` — корпус Part с collide, меши без столкновений.
  Проверка граней отделки с корпусом — в `scripts/blender/museum_b_kit.py` (`museum_b_shell.json`).
  На участке: тумба `Showcase_n` — невидимое столкновение размером постамента редкости особи (`FitShowcase`, атрибут
  `Reach` — на столько дальше работают подсказки и проверки), вид — `MuseumB.DressPlace` (папка Dress), табличка —
  `Plaque.Write` с местом на пюпитре (`MuseumLayoutB.Lectern` 4.4 × 1.4, наклон 45°; у главного — `CentralPlaque`
  5.2 × 1.2 на лицевой грани; имя — 66 % высоты, читается с обычной камеры, D105 П5); `MuseumLayoutB.Plot` — хранилище, лестница, дверь, лазеры, зоны защиты в осях
  участка (пол 1-го этажа); статуи у крыльца — `PlotService.BuildStatues` после `ItemFactory.Preload`.
  Музей D48-C снят на шаге 3.4 (`MuseumVisual`, `Models/MuseumD48`, `Config/MuseumLayout` удалены).
  Босс на крыше (шаг 6): `Services/RoofBossService.Show/Hide` — `Plot_N.RoofBoss` (без подиума, D112;
  копия `BossService.Preview`, уменьшенная целиком по `Shared/RoofBossRules`, тег `RoofBoss`, State Sleep, без
  столкновений); показ — после `LoadMuseum`, `SetRoof` и конца показа броска (`reveal`); оживляет
  `BossAnimController` (сдвиги суставов × `RoofScale`). Размеры — `MuseumLayoutB.Boss`, проверка — `check_roof_boss`.
- Хранилище — СЕЙЧАС ЗАКРЫТО для всех (`GameConfig.Museum.Vault.Closed`, «Судная ночь», 5.13): в двери глухая стенка, кто
  внутри — переносится наружу. Как работает, если открыть (D48-C; D101 — под задним корпусом, дверь в торце левого пандуса): `Services/VaultService` — барьер в двери (группа VaultBarrier_<участок>), персонаж
  владельца — VaultOwner_<участок> (с барьером своего участка не сталкивается); раз в 0.25 с чужого в объёме хранилища
  или павильона переносит к порталу; подсказки терминала и центра безопасности → `Remotes.OpenWindow` после проверки
  владельца и расстояния. В плите травы — проёмы под хранилищами, Terrain-вода вырезана по объёму хранилища на сетке
  вокселей (`WorldBuilder.VaultVolume`).
- World: `MapLayout` (раскладка аллеи, коридора зон и контур острова данными), `WorldBuilder` (строит карту;
  `BuildWater` — вода Terrain, только в Play), `ModelBuilder`
  (модель из списка кирпичей, шаблоны в `ServerStorage.Templates`), `Models/*` (кирпичные модели),
  `Signs` (надписи на вывесках), `Palette`, `Studs`, `Preview` + `FreshRequire` (предпросмотр в Edit).

## Клиент (`src/client`)
- `Main.client` — LEGO-материал на клиенте, запуск контроллеров.
- `MuseumVisualController` (D48-C): у своего участка — копия обстановки хранилища, открытая решётка павильона
  (LocalTransparencyModifier), зелёный сканер; окна по `Remotes.OpenWindow`.
- Controllers: `NotifyController` (тосты), `CarryController` («Бросить», «Ты несёшь…»),
  `InventoryController` (D46, Stud-UI: окно «Инвентарь» — карточки с 3D-превью из `ReplicatedStorage.ItemPreviews` (копии моделей делает `InventoryService`), редкость, доход, локация, статус, «×N» повторы; выставленные — по одной с «Снять», в инвентаре — стопкой с «Выставить» → выбор постамента «Поставить» / «Заменить»; сортировка по доходу и редкости, фильтр по локации, поиск, счётчики; правило фаз — неактивные кнопки и причина; кнопка «Инвентарь» в HUD слева посередине, клавиша B; подсказка постамента открывает окно для него — `OpenForSlot`; размеры — `UITokens.Inventory`; вид D50: компактные карточки с тонкой рамкой цвета редкости, «чипы» сортировки и фильтра, сетка по ширине окна; окно собирается при первом открытии и заново при смене экрана (`measure` → профиль); низкое окно (телефон) — карточки-строки, счётчики в шапке, кнопки и «чипы» на касании ≥ 52 px; в Studio экран телефона подменяют атрибуты игрока `DevViewport` (Vector2) и `DevTouch`, только при `GameConfig.DevMode`), `MuseumPromptController` (какие подсказки показывать, подсветка
  перестановки, «Улучшить гантель» на своей табличке), `PresentationController` (прожектор и название при
  выставлении), `GymController` (табличка «Улучшение» — SurfaceGui в PlayerGui на обеих сторонах UpgradeBoard каждого участка,
  текст владельцу/гостю свой; «+N» над головой; временные надписи силы и монет внизу слева).
- `UI/UIKit` — фабрики интерфейса по UI_KIT.md.
- C.2: `AssetLoaderController` (запускается первым в `Main.client`, без ожидания) — порядок загрузки ассетов:
  MaterialVariant LEGO → интерфейс и всё ближе `GameConfig.AssetLoad.CriticalRadius` от персонажа → остальное (ближние
  вперёд) → добавленное сервером позже (раз в WatchInterval). `ContentProvider:PreloadAsync` пачками, неудачные —
  повторы по `RetryDelays`, оставшиеся — `warn` с ID; замеры — атрибуты игрока `AssetLoad*`, `AssetQueueMax`,
  `AssetQueueEmptyAt`. Качество графики и StreamingEnabled не трогает. Сервер пишет время этапов старта
  (`[Main] Старт, с от начала: …`).
- C.2: `World/LovibumModel` — кристалл Ловибума стеклянный (решение владельца 2026-11-15): оболочка той же формы
  (SmoothPlastic, прозрачность 0.5, отражение 0.25, цвет кристалла светлее) и Neon-сердце ×0.55 внутри (группа Crystal, двигается
  с ним); у деталей хранятся свой размер и своя прозрачность (`SetTransparency` — поверх стекла).
- C.1 (прототип, на просмотре): `BossAuraController` — фиолетовая аура Короля-дракона по `Config/BossAura` (варианты
  A/B), только при атрибуте `workspace.BossAuraPrototype` = "A" | "B". Эмиттеры и один PointLight — у клиента на
  частях дракона; сила по State/StateAt и залпу (VolleyAt), дальность камеры (Lod) и качество графики игрока;
  частицы — своим счётчиком через `Emit()` 10 раз в секунду (Rate = 0). Урона и сети нет.
  C.2: у настоящего босса — вариант `BossAura.Active` ("C2", на просмотре; nil — без ауры), атрибут
  `BossAuraPrototype` = "A" | "B" | "C2" | "off" перекрывает его. У варианта свои `state`, `sleepPulse`, `sleepLayer`,
  `bursts` (пробуждение, начало выпада); у слоя `byArea` частота части — по её площади (`AREA_REF` 150 ст.²).
  Доработка C.2: вариант C3 (Active, на утверждении) — на основе C2 через `tweak` слоёв: языки насыщеннее
  (LightEmission 0.25), дым темнее и плотнее, штрихи длиннее, плюс лапы, кости крыльев, весь хвост; во сне сила 1.
  Финал C.2 (2026-11-16): C3 не утверждена; три варианта энергетического поля на выбор — `Flow`, `Vortex`, `Veil`
  (Active пока "C3"). У варианта, кроме частиц `layers`, есть `ribbons` и `arcs`: `chains` — нити Beam вдоль цепочек
  частей (точка на поверхности вписанного эллипсоида части под углом нити `angles`/`twist`/`wobble`, не ниже пола,
  отрезки выгнуты наружу `bulge`, у каждого конца отрезка своя Attachment, открытые концы гаснут, `tip` — до конца
  последней части); `rings` — кольца из дуг Beam вокруг части (`toward` — нормаль на соседнюю часть, `shift` — вдоль
  неё); `arcs` — пул разрядов: Beam-молния между случайными точками поверхности частей на 0.08–0.2 с. Яркость лент —
  по силе (сон — `sleepLayer`), на низком качестве — только часть нитей. Свои текстуры —
  `scripts/blender/boss10_aura_textures.py` (Blender без интерфейса). Lune `check_boss10_aura` (44) проверяет части,
  свободные морду, корону, Neck4, скипетр с кругом и перепонки (пальцы — только лентами), лент ≤ 90, разрядов ≤ 6.
  RoyalAura (утверждена владельцем 2026-11-16, `BossAura.Active`): у варианта ещё `orbits` — Attachment на части кружит каждый кадр (только
  видимая аура), эмиттеры на ней выпускают частицы по касательной (EmissionDirection Top = ось Y точки); бюджет частиц
  общий со слоями. `vary` — волна силы слоя (период, глубина), `volleyLayer` — доля надбавки залпа по слою,
  `minQuality` у колец и лент — ниже такой доли качества графики не показываются. Аура держит одно соединение
  `DescendantAdded` модели: новая часть → пересборка через 0.5 с (части дракона приходят к клиенту после тега); всё
  созданное удаляется вместе с аурой. Правка владельца «броня у груди читается»: вихри корпуса (Body, Body_2) —
  отдельный слой с тем же именем `Swirl` (та же волна и залп), `zOffset` −2.5 и прозрачнее; кольцо груди
  `brightness` 0.45, орбита у груди — `ORBIT_LAYERS_CHEST` (тусклее). Слои с одинаковым именем допустимы: имя — ключ
  `sleepLayer`/`vary`/`volleyLayer`.
- `BossService`: у мешей боссов цвет основы — средний цвет части из рига (у добавочных — цвет сустава): если карты
  SurfaceAppearance не отрисуются (BUGS — пакеты текстур), часть своего цвета, а не серая.
- C.2: `BossAnimController` пропускает позу `BossAnim.Sample` через `Shared/PoseFade` (только у рига с `Fade`):
  смена источника позы (`PoseFade.Key`: состояние, номера выпада и плана, вид плана, отмена, ходьба) или пауза
  > 0.2 с при разнице > `Fade.Jump`° — плавный догон за `Fade.Time`. Внеплановый выпад входит за `rig.CatchUpIn`
  (`BossClips`). Сервер и тайминги боя не участвуют.
- D56: `MuseumUpgradeController` — окно «Улучшение музея» (Stud-UI, золотая шапка): карточки «Сейчас» и «После
  улучшения» (уровень, мест, устройств защиты, галереи), полоса из 20 мест, цена, состояние, кнопка. Данные — атрибуты
  игрока MuseumLevel и Coins, цена и места — `Shared/MuseumRules`, запрет и отсчёт — `GameTime.UpgradeLock`; шлёт
  только номер следующего уровня (MuseumUpgrade), показывает ответ (MuseumUpgradeResult). Размер — по экрану, как
  «Магазин» (`measure`, атрибуты DevViewport / DevTouch в Studio). Кнопка «Музей» — четвёртая в `UI/MenuHud`, скрыта в
  обучении.
- `UI/MenuHud` (D56): UIGridLayout; `ColumnsFor` — один столбик, если он умещается между кнопками Roblox и низом
  экрана (на касании — кнопкой прыжка), иначе сетка в два столбца между местом «Удара» и прыжком; число столбцов —
  в `UI/HudLayout.SetMenuColumns` (соседи из `HudLayout.Track` переставляются; «Удар» при сетке — над ней).
  Замеры: `scripts/studio/museum_upgrade_ui_probe.luau` (окно) и `scripts/studio/hud_phone_sim.luau` (весь HUD).

## Общее (`src/shared`)
- Config: `GameConfig` (баланс, 10 зон D22, лимиты `MaxOnMap`; `GameConfig.Progression` = `Progression.luau` — числа D29–D31,
  только данные; темп до зоны 12 считает `scripts/lune/sim_pace.luau`, прежний `scripts/sim/progression.py` — архив), `Items` (10 предметов), `Rarities`, `UITokens`, `Textures`.
- `NumberFormat.Short` — числа для игрока: 1.2K / 3.4M / 5.6B / 7.8T / 9.1Qa (D29).
- `Remotes` — имена RemoteEvent'ов, `LegoMaterial` — включение пупырышков.
- `StudUI/StudUI`, `StudUI/StudMotion`, `StudUI/CheckUIIcons` — стандарт интерфейса Stud-UI (D20), копия `src/`
  из Skill `stud-ui-clean-roblox` (MIT, LICENSE и THIRD_PARTY_NOTICES рядом). Пока не используются: переход
  интерфейса — шаг 8. Instance-имена набора французские (`Fenetre`, `Entete`, `Corps`…) — так требует Skill.

## Мир (D36, D22, D34)
- Безопасная зона: поле травы x ±183, z 0 … 131 между обрывами (`MapLayout.SafeZone`). Музеи у дальней стены:
  центры x 150, 75, 0, −75, −150, z 100 (участок 1 по +X — левая рука игрока, смотрящего на музеи), вход в −Z.
  Перед каждым спереди слева (`MapLayout.PlotYard`) поле качалки 12 × 12, у музея ×3 — 18 × 18 (`Map.Yard.size`) (x + 20, z − 32 от центра) с гантелью и
  табличка (x + 7, z − 30). Лавки «Аура» (+X) и «Продажа» (−X) на x ±92, z 12 — ларёк ×2.6 с табло. Точка
  появления (0, 40) лицом к музеям. Фонтана, дорожек, заборов нет.
- Коридор уровней x ±92 от z = 0 вниз: 10 зон по 95 (`ZoneSize`), вход в зону 1 — граница безопасной зоны. Рамок,
  ворот и стен нет (D41): у зоны — пол с узором (Texture на верхней грани, `Config/ZonePatterns`, картинки —
  `scripts/textures/zone_patterns.py`), неоновая полоса-граница цвета зоны, голограмма названия (`World/Hologram`:
  невидимая деталь с SurfaceGui, Brightness, тег Hologram, атрибут Night — гаснуть ночью; размеры и высота —
  `MapLayout.Hologram*`, у зоны свой масштаб `HologramScale[id]` — «ПУСТЫНЯ» ×0.65), столбики `Pylon_<зона>` у обрывов (`MapLayout.PylonX`). Уровень 1 — `Models/Junkyard`
  (вещи-функции кирпичей + `Junkyard.Zone()`; пол — `Junkyard.Ground()`: дорога из плит, бугры `MOUNDS`, мусор по
  `Random.new(41)` вне `KEEP_OUT`, высота мусора на бугре — `groundHeight`). Уровень 2 — D44 (полировка D45), три модуля:
  `Models/FleaKit` — цвета `C`, помощники (`Box`, `Disc`, `Round`, `Neon`, `Board`, `Gem`, `Gable` — двускатная
  крыша из клиньев, высокая сторона клина на +Z), список надписей (`Reset`/`Label`/`Signs`, таблички `Sign_<n>`) и
  мелкий товар (`CoinSacks`, `GoldChest`, `Suitcases`, `NeonCrates`, `GiftBoxes`, `GoldBars`, `Lamp`,
  `RarityPole` — детали столба названы «RarityPole» для проверки вывесок); `Models/FleaStalls` — павильоны
  (`Pagoda`, `Rotunda`, `Tent`, `Containers`, `Vault`, `PrizeTerminal`: начало — середина переднего края, ширина
  вдоль X, лицо −Z) и большие вещи (`TreasureHoard`,
  `PocketWatch`, `CoinStack`, `SymbolMast`, `UmbrellaCart`, `LightTower` — SpotLight на цель, `Bunting`,
  `ContainerStack`; щиты на обрывах убраны на этапе C.2); `Models/FleaMarket` — `Ground()` (слои пола `TOP` с шагом 0.05: мощение до |x| 30,
  променады до бордюра `CURB` 41.5, дорожка, площадка-монета r `Arenas[2].radius` 24, поле верхом `Arenas[2].top`
  0.3) и `Zone()` → (кирпичи, надписи): павильоны передним краем на |x| `FRONT` 43, гора сокровищ `HOARD` (0, 36.4),
  часы и монеты по бокам, башни (±28, 22), тележки у входа, фонари/столбы/гирлянды на |x| 39.7, щиты на обрывах.
  Надписи пишет WorldBuilder (`World/Signs`). Без Random; у зоны с `Arenas` постаментов нет.
  Уровень 3 «Подземка» (D54) — три модуля: `Models/SubwayKit` (цвета станции `C`, общие помощники из FleaKit — тот же
  список надписей, мелочь: крысята `RatMinion`, скамейки, мусор, шар-лампа, колёса), `Models/SubwayParts` (вагоны
  `Wagon`/`ThroneWagon` длиной вдоль X, дрезина и вагонетки вдоль Z на рельсах x = ±GAUGE/2, упоры, светофоры,
  колонны, рёбра свода `Rib`, эскалатор, касса, турникеты, табло, плакаты, фонари-прожекторы `SpotPost`),
  `Models/SubwayStation` (`Ground()` — перрон |x| < 30, пути на x ±39, боковые платформы с 47, ковровая дорожка и
  площадка «Королевский люк» r `Arenas[3].radius`; подушки под предметы — верх `Arenas[3].top` 0.6; `Zone()` — стены у
  обрывов с x 86 с проёмами тоннелей и решётки эскалатора, расстановка). Стороны — для входящего игрока: слева
  (`L` = +x зоны) вагон, касса, турникеты; справа (`R` = −x) дрезина, вагонетки, эскалатор. Свет — 6 источников.
  Стены высотой `WALL_TOP` 31.5 (закрывают срез обрыва) и навес `canopy` (x 66…86, низ `CANOPY.bottom` 29.5) кончаются
  на |z| `WALL_END` = HALF − 1.6: у границ зон на x ±`MapLayout.PylonX` (86) стоят столбики. Большие поверхности —
  `SubwayKit.SOFT` (LegoSquaresSoft): `FLOOR` у плит, `{ variant = SOFT }` у тела стены и навеса.
  `export_zone.luau` пишет у детали `var` (MaterialVariant), `preview_zone.py` берёт для Soft/Deep свои карты пупырышков;
  голограмма уровня в выгрузке — невидимая деталь с надписью (как в игре), без контура. Лавки (D106) — `Models/Shops.Build(kind, at, parent)` из мешей `World/ShopKit`
  (генерирует `scripts/shops_to_luau.py` из `scripts/blender/shops_kit.py`), `MapLayout.Shops` (`kind` = Sell; лавки Aura на карте нет с LOGIC_PLAN 1з, модель осталась); таблички —
  SurfaceGui с английским текстом (AutoLocalize), столкновение — невидимые Part; кристалл и кольца «Ауры» — теги Spin/Bob
  (вращает и покачивает ZoneController); фигурки продавцов — метка ShopIdle (дыхание и поворот головы на клиенте,
  `ShopIdleController`); кристаллы «Ауры» — цветное стекло; шрифт надписей — Montserrat (есть кириллица).
  У входа в коридор — `Map/SafeLine` (красная линия и «БЕЗОПАСНАЯ ЗОНА» на грани Top, холст идёт вдоль оси Z детали).
  Ночной барьер — `NightService.BuildBarrier` (невидимая стена + занавес-градиент SurfaceGui с обеих сторон + соты
  ForceField + неоновая полоса + надпись), `MapLayout.Barrier`. Постаменты — `MapLayout.ArtSlots`, место босса
  `BossSpot`, точки `ZoneEntrance(i)` и `NightReturn` (D21).
- Подписи предметов (D45): `Util/ItemFactory` — BillboardGui «Label» (Name цветом редкости, Info «Редкость ·
  +доход/сек», ширина по названию, атрибуты BaseWidth/BaseHeight/BaseLift); клиент `Controllers/ItemLabelController`
  раз в 0.1 с масштабирует подписи (Label и IncomeLabel) по высоте экрана и поднимает дальние над ближними
  (`Shared/LabelLayout.Place`, плавно); Enabled не трогает (им управляет PresentationController). Числа —
  `UITokens.ItemLabel`. Препятствия (визуальный QA босса 3): «Z z z» спящего босса — неподвижная подпись (весь путь
  подъёма); фигура босса — прямоугольники его частей на экране (`LabelLayout.Arrange` — стопка подписей и фигуры одним
  проходом: подпись дальше фигуры поднимается над ней до `BossLift` высот, иначе плавно гаснет и места не занимает —
  сквозь короля подписи не видны, поднятые не налезают друг на друга); таймер и плашка зоны — запретные
  зоны (`LabelLayout.InZone` → гаснет); подпись экспоната, у которой центр или края текста (`TextBounds`, не поля
  рамки) закрыты стеной музея (`MuseumCameraController.Blocked`), гаснет целиком; не больше `WallPerLayout` таких
  проверок за раскладку, результат помнится `WallEvery`. Угасание — множитель к исходным прозрачностям частей подписи.
- Клиент (D41): `Controllers/ZoneController` — плашка входа в уровень (CanvasGroup + StudPanel, `UITokens.LevelBanner`,
  смайлик `GameConfig.Zones[i].mood`; зона — по габаритам пола `World/Map/Zones/*/Floor`), покачивание голограмм, ночью
  они гаснут; `Controllers/OwnerTagController` — круглое фото (rbxthumb AvatarHeadShot) и ник над входом в музей
  (BillboardGui в стадах у Attachment `Floor/OwnerTag`, `MuseumHall.OwnerTag`, `UITokens.OwnerTag`).
- `Shared/TextCase.Upper` — заглавные для кириллицы (string.upper в Luau меняет только латиницу).
- Обрывы (`WorldBuilder.buildCliffs`): земля CliffDirt с вариантом LegoSquaresDeep, трава CliffGrass поверху,
  свесы травы и «натёки» на открытых гранях; сзади и по бокам поля — уступом (терраса 12 вглубь 14 с
  деревьями, выше обрыв 30), коридор — обрыв 30. Блоки не перекрываются, свесы обрезаны друг о друга.
  Земля (`Island`) — одна плита, вода Terrain вокруг (только Play).
- Музей (`World/Models/MuseumHall`): главный зал 36 × 33.4, высота 14.4, фасад z −12.7, вход 12 × 10, портик до
  z −23; уровни: 1–2 зал + портик 4 колонны; 3–4 + боковые залы x до ±29 (проход 8 × 8); 5–6 портик 6 колонн и
  парапеты; 7–8 купол; 9–10 позолота; чётные — кадки/фонари/знамёна/статуи/вазы. Все детали LegoSquaresSoft.
  Цвета — `Palette` (Museum*, Muted, Roof). Пол участка — Floor (MuseumFloor, LegoSquaresSoft).
- Проверка мерцания: `require(W.FreshRequire)(W.FaceCheck).Report(workspace.__Preview)` после Preview.Build.
  Вся карта ≈ 3 500 деталей без декора уровня 2; декор уровня 2 — 1 172 (D44), свет — 9. Предпросмотр в Edit:
  `local W = game.ServerScriptService.Server.World; require(W.FreshRequire)(W.Preview).Build()`.

## Проверки без Studio
`python scripts/check_project.py` — запрещённые ассеты и файлы (бан 2026-11-02), все `require` по путям Rojo, согласованность `Config/ItemModels` ↔ `server/Looks` ↔ MeshId ↔ FBX, шаблоны карт боссов, коллекция босса 2 в `Config/Items`, подключение босса 2 и «Барахолки». Код выхода 1 — есть ошибки. `rojo build default.project.json -o <файл>.rbxl` — локальное место из репозитория.
Lune (`~/.aftman/bin/lune`, из корня репозитория): `scripts/lune/env.luau` исполняет модули `src/` как после Rojo
(пути `game:GetService(…)`, `script.Parent`, типы из `@lune/roblox`, службы — заглушки);
`check_inventory.luau` — миграция профиля v2 → v3 на копиях данных и правило фаз (D46); `check_defense.luau` — цены, фазы, лимиты, места на полу, взлом, списание; `check_pvp.luau` — удар долей HP, полоски HP, частота, цель, запреты, нокаут; `check_theft.luau` —
правила и лимиты краж, гонки воров, номер события, 360 сценариев падения сервера при передаче (ни дублей, ни потерь);
`check_config.luau` — коллекции, скелеты, позы, анимации всех состояний (`Shared/BossAnim`), сила боя;
и раздел «Экономика D122»; `check_museum_upgrade.luau` — правила
улучшения музея (уровни, места, цены, коды отказа) и запрет по фазам на всём круге с шагом 0.5 с;
`check_boss_anim.luau` — стыки состояний и смены Moving у трёх скелетов: позы совпадают (≤ 1e-4), шаг включается со
скоростью обычной ходьбы, по кадрам внутри переходов нет одиночных скачков;
`check_world.luau` — `World/FaceCheck` декора зон 1–3 на плитах пола; у зон с площадкой босса (2 «Барахолка»,
3 «Подземка») — бюджет частей и света, пустая площадка (подушки предметов — тоже пол, до `Arenas.top`), круг боя
(r 34 от места босса) без декора выше 2, таблички надписей, столбы редкостей не закрывают надписи (лучи из 120 точек
камеры игрока), слоты; `check_config.luau` — ещё раскладка подписей (`LabelLayout`: Place, Clear, InZone, «Z z z») и
сцена «Свалки» без наложений на ПК и телефоне, а также токены интерфейса клиентских модулей (`local x =
UITokens.Раздел` → каждое `x.Имя` есть в разделе); `check_creatures.luau` — ещё Part-версия короля (части, размеры,
поворот, число блоков 150–450, габарит блоков части против скелета ≤ 0.45); `export_zone.luau <зона> <json> [id,…]` (детали, свет, надписи,
подписи предметов, окружение: соседние полы, обрывы, столбики, контур голограммы) +
`scripts/blender/preview_zone.py <json> <папка> [виды.json]` — рендер EEVEE, свет подогнан по снимку Studio
(`SUN`, `AMBIENT`, `EXPOSURE`; пупырышки картой LegoSquares, неон, стекло с прозрачностью детали, свет деталей,
надписи вывесок, фигурки игрока 5 стадов); у вида `"labels": "old" | "new"` — подписи предметов прежние или D45;
виды — в координатах зоны, `--fast` — Workbench.
Карты и меши после загрузки: `scripts/bind_maps.py` (карты → ItemModels), `scripts/bind_meshes.py` (MeshId,
дописывает), `scripts/make_looks.py` (шаблоны Looks всех предметов и боссов); порядок — `docs/IMPORT_LEVEL2.md`.

## 2026-11-14: Ловибумы ×3 (D61), пути к следующему уровню и мерцание (D62), импорт боссов 2–3
- Магазин Ловибумов (D61): одна покупка всегда 3 штуки (`Config/Catch.PerBuy`), количество от клиента не читается; уровней больше нет — D121, выше.
- `World/FaceCheck.ScanAny` — мерцание у деталей под любым углом, клиньев и торцов цилиндров (многоугольники граней,
  обрезка Сазерленда — Ходжмена; закрывают бруски, клинья, цилиндры, шары); `Report` и `check_world` считают обе
  проверки. Вся карта (предпросмотр, 6 917 деталей) — 0 пар.
- Пути к следующему уровню (D62): «Барахолка» — `FleaMarket.Exit` (перемычка за площадкой и дорожки |x| 16.5–20.5 в
  обход горы сокровищ), «Подземка» — `SubwayStation.Way` (те же |x|, от входа к кольцу и от кольца к выходу),
  зоны 5–10 — `ZoneDecor.Path` (вызывает `WorldBuilder.buildZone` у зон без своего оформления). `check_world.pathFree`
  — на путях нет твёрдого выше 0.3 и ниже 7. Указатели «К ПОДЗЕМКЕ», «В ПУСТЫНЮ».
- Меши и карты: торговец (`TRADER_MESHES`), Крысиный король (`RATKING_MESHES`, карты `BossModels[3]`), 30 предметов
  босса 2 (`MESHES`) и 30 существ босса 3 (`CREATURE_MESHES`) загружены и привязаны; Part-версии остались запасом
  на часть без меша. Сводный FBX существ — `scripts/blender/pack_boss3_fbx.py`; `bind_meshes.py` знает
  `Boss3_RatKing*`. ID — `assets/textures/art/IDS.md`.
- План боссов 5–10 (на утверждение) — `docs/BOSSES_5_10_PLAN.md`.

## Музей-небоскрёб (этапы B–C, 2026-11-18/19) — снят D101 шаг 5 (2026-12-11)
Башня, лифт, этажи из мешей, `Shared/Floors`, `FloorDna`, `MonsterFloor`, `ShowcaseFloor`, `ZoneRooms`, `ShowcaseKit`,
`FloorSignal`, `Config/FloorRarity`, DevTools башни, `TowerTests`, `check_tower`, `check_floor_dna`, ассеты
`assets/models/floors*` удалены; подробности — в истории git (до коммита «D101 шаг 5»). Состояния `Floor` в реестре
нет; `DataService` при загрузке стирает `data.tower` и `builtAt` прежних DEV-профилей. Скрипты Blender этажей
(`scripts/blender/floor*`) оставлены как архив.

## Мир трасс: свет, каньоны, полосы (2026-11-25 … 2026-12-05)
- Свет по зонам (D67, 2026-11-25): `Config/ZoneAtmosphere` (профили по номеру зоны, сияние `Aurora`) и
  `Controllers/ZoneAtmosphereController` — при `ZoneController.Changed` плавно (Fade 1.5 с) ведёт Ambient,
  OutdoorAmbient, ExposureCompensation, Atmosphere и ColorCorrection к профилю зоны, при выходе — к исходным настройкам
  места (запомнены при запуске). Сияние — локальная модель `workspace.Aurora`: на ленту — невидимая опора с двумя
  Attachment и два луча Beam без текстуры (ядро и вдвое шире ореол, FaceCamera, прозрачность к концам → 1, цвет
  вдоль ленты color → color2, S-изгиб
  через оси Attachment и CurveSize, колыхание — CurveSize); координаты — по полу зоны (`ZoneController.Bounds`),
  появляется и гаснет вместе со светом. Зона 5 — единственный профиль.
- Каньоны зон 1–4 (D82–D83, 2026-12-05): стены и ярусы — `World/Models/Canyon` по теме `World/CanyonThemes`, растения —
  меши `World/Models/CanyonPlants` + `World/CanyonMeshes` (генерирует `scripts/canyon_bind.py` из `canyon_ids.json`).
  Свет зон 1–4 — профили `Config/ZoneAtmosphere` (Atmosphere, ColorCorrection, Bloom). Длинная зона для листа сравнения
  (команда DevTools `CanyonLong N`, `Canyon.LongOptions`/`BuildLong`) кончается хвостом `Canyon.BuildTail`: копия зоны
  без столкновений (`ghost`) и силуэт до `TailFar` = 720 н в 3 отрезках дымки `TailHaze` (цвет тянется к `theme.tail.haze`
  — воздушная перспектива; Atmosphere сама вглубь почти не меняет медианы), в конце ступенчатая перемычка на всю высоту.
  Хвост длинной зоны — `Canyon.BuildTail`; тот же хвост в конце настоящей трассы — `WorldBuilder.buildTrackEnd`
  (если последняя зона карты — каньон; `Long.TrackEndFar` = 480). Проверка — `scripts/lune/check_canyon.luau` п.8.
  D87 п.5 (2026-12-05): у места растения необязательный `scale` (`canyon_plants.json` → `PlantPlace.scale`,
  `CanyonMeshes.Place(…, scale)`); у накладок стены `patches.band` — только полоса этой высоты под подтёками; у
  частиц `Particles.soft` — оболочки от ядра к ореолу (мягкий край, ×soft деталей на шарик). Небеса — PNG из
  `scripts/sky/zone_skyboxes.py` с `gain` (текстура = цель × gain, подобрано по кадрам Studio Play), id — в
  `ZoneAtmosphere.SkyIds`; подбор света — `CanyonLong` + `CanyonCam <uid> N long` и медианы участков против кадра видео.
- Меши каньонов по кускам (D88 п.2, 2026-12-05). `WorldBuilder.CanyonOptions(index, k)` передаёт `meshPiece` = k.
  Зоны 5–12 (`theme.pieces`): `Canyon.Build` при `CanyonMeshes.PieceReady(зона, k)` ставит меши куска
  `CanyonMeshes.Pieces[зона][k]` (роль `<вариант>_<цвет>[_<материал>]`, центр — от начала куска: ось трассы, верх пола,
  середина куска по z), шары и цилиндры — деталями `CanyonRound`, столкновения — `CanyonCollide` (бруски стен) и
  `PlantCollide` (невидимые коробки растений из `PieceCollide`). Конвейер: `lune run scripts/lune/export_canyon_pieces.luau
  <папка>` (бруски Canyon.Generate по кускам) → `blender … scripts/blender/canyon_pieces.py -- <репо> <папка>` (меш на
  цвет и материал, скрытые грани убраны, FBX `assets/models/canyon/pieces/Canyon<N>_<k>.fbx`, манифест
  `canyon_pieces.json`) → загрузка → `canyon_ids.json` «pieces» → `python scripts/canyon_bind.py`. Меш пересобирать
  при любой правке темы зоны 5–12 (иначе меш и Part-версия разойдутся; `check_canyon` считает детали по мешам).
  Зоны 1–4: стены — `canyon_kit.py`; кусок 0 — `CanyonMeshes.Walls`, куски 1–2 (`--pieces 1 2`, посев
  1000 + зона + k · 104729) — `CanyonMeshes.WallPieces`, выбор — `CanyonMeshes.WallSet(зона, k)`. Хвост зон с
  кусками — копия куска 1 (`Canyon.Tail`, `meshPiece` = 1).
- Зоны 5–12 (D84 п.9): тема — модуль `World/CanyonZones/Zone<N>` (`{ Theme }`, без require CanyonThemes),
  `CanyonThemes` подключает их циклом; свои растения — `Theme.plantModels`, общие детали — `CanyonPlants.Kit`.
- Размытие дали (D84 п.4): профиль `ZoneAtmosphere.Depth`, у клиента свой `DepthOfFieldEffect` «ZoneDepth»; на
  графике < `DepthMinQuality` (5) выключено; в Studio — атрибут workspace `DevDepthForce`.
- Кроны зоны 3 (D84 п.7): светотень — цвета вершин FBX (`canyon_mesh.export_fbx colors_type SRGB`, 5 тонов по таблице
  видео), Color части меша — `CROWN3_PART` (на экране Color × цвет вершины); Part-версия без цветов вершин.
- Сквозные полосы (D66, 2026-11-25): `MapLayout.Lane = {48, 66}`, `MapLayout.LaneHeight = {1.1, 7}`; `check_world`
  проверяет полосы во всех 10 зонах (зоны 6–10 собирает как `WorldBuilder`: `ZoneDecor`, `Path`, постаменты,
  столбики), «у стен твёрдое ≤ 24» и «декор не в стене» для зон 1, 2 (4 и 5 — свои блоки). Зоны 1–3 перестроены:
  «Свалка» — горы и кран у стен, дорожка из плит на x ±57; «Барахолка» — павильоны у стен (передний край 63.7–66.4),
  вывески у края прохода (`FleaStalls.StreetSign`, |x| ≈ 45), верх пагоды и ключ ломбарда без столкновений;
  «Подземка» — колонны на 46.1, короткий эскалатор, декор у стен (69–81). `ZoneDecor.Path` — центральная и две
  боковые дорожки (x ±57) у зон 6–10.


## 2026-12-13: монстры D107 — болванки и листы пачек

- Модуль вида `scripts/blender/d107/<вид>.py`: META (номер, ID `D107…`, имена en/ru, биом, ступень, тип тела,
  референс, поправки), PALETTE и DARK, HEAD (кадр лица), CHECKS (B1–B6 и 1–20), `build(b)` на построителе D99
  (`T107` из `d107_kit.py` — `T` с исправленным `loft`). Рендер — `d107_render.py` (замок — один Blender на всех
  агентов), лист — `d107_sheet.py` (референс | наш | пара с черепахой | лицо | поправки | чек-лист). Общие детали —
  `d107_parts.py` (reye — круглый ступенчатый глаз, mass — масса со скосами, FLEA — палитры Барахолки). Кадры и листы —
  `assets/concepts/monsters/d107/<вид>/` (не в git). Дальше — конвейер `pilot_prod`, план — `docs/D107_PLAN.md`.
- Глаз пачки `reye` — стиль C «как у боссов» по умолчанию (выбор владельца 2026-12-13, правило — CREATURE_QUALITY
  «Глаза»): глазница со срезанными углами, радужка 90 % приподнята, прямоугольный зрачок, 2 квадратных блика,
  веко ≤ 1/6 с тонкой ресницей; взгляд сведён на точку в 1 длину тела перед мордой. Длину и перед тела даёт
  `d107_kit` предварительной сборкой (`b.front_y`, `b.body_len`) — от порядка деталей в `build` не зависит.
- D107 в игре (2026-12-21; 22 вида в каталоге, с 2026-12-22 выпадают все; «Monster near …» — рядами перед игроком): номера и размеры мешей — `scripts/studio/d107_mesh_ids.luau` (Edit) → `scripts/d107_mesh_ids.py` (сверка, запись) → `d107_ids.json` → `scripts/d107_trial_bind.py` → `Config/DevMonsters` и
  шаблоны `Server/Looks`; ставит DevTools «Monster» (`Server/Util/DevMonsters`, сборка — `ItemFactory`), проверочная
  ходьба — `Controllers/DevMonsterController`. Правила для всех видов: сила свечения по площади (мелкие огни 3, больше
  2 % карты — 1.6: Bloom топит зрачок), крупный рог, кристалл или фонарь на 3 выгорает до белого — поправка вида
  в `GLOW_FIX` (0.35–1.8; большие белые массы в светлых зонах — 0.35–0.6; подбирать в Play, чтобы были видны грани); `GLOW_FIX` главнее подсветки тела; `LIFT` в `d107_boss_export.py` поднимает яркость золота (пень и волк — 0.04). Видам тёмных зон (зона 4) — карта свечения с подсветкой тела `<ID>_fill.png`
  (`make_fill` экспортёра, 36 из 255), в светлых зонах без неё, а золоту — тон `GOLD_TINT`; карта металла разницы не даёт.
  Большая плоская светлая грань, повёрнутая к солнцу, без рисунка выгорает в зоне 1 до чисто белого (ореол Bloom, порог 0.75):
  белое держать ≤ ~0.95 и рисовать квадраты D39 — так у крыльев стрекозы (`d107_wing_map.py`, сам зовётся из экспортёра).
  Песочным и жёлтым видам золото рисует `d107_gold_shine.py` (блики по граням, без тона: `SHINE`, `GOLD_SHINE`).
  Общий лист 18 видов — `d107_lineup18.py` (один свет, камера и рост; лица отдельно); 15 видов зон 1–4 и их
  силуэты — `d107_lineup_zones.py` (незапечённый вид строится из своего модуля).
- **D107 в поимке (D110, пробный вид — Дискорог):** `shared/MonsterSize` — рост, ширина и лицо по редкости (числа —
  `GameConfig.MonsterSize`; только виды с полем `stage`), сервер и клиент считают одинаково; `ItemFactory.Create(вид,
  редкость)` строит нужное лицо и размер, редкость передают все места, где строится модель. Рост зависит
  от места (D111): `MonsterSize.Size(вид, редкость, "Hand" | "Pedestal" | "Roof")` — в руках ≤ 6.5 (`HandMax`), на крыше без
  предела ширины (вызовет шаг музея); готовую модель в другой рост переводит `ItemFactory.Resize` (зовут `PlaceExhibit` и
  `AttachCarried`, подсказки и uid целы). Легендарный — только на крыше: `MuseumService.PedestalAllowed` отказывает двору, запись двора при входе уходит в инвентарь. `noDrop` в
  `Items` — вид есть, но не выпадает и не меняет средний доход. Свет в тёмных зонах — `World/MonsterLight` (числа —
  `GameConfig.MonsterLight`: `Scene` — SpotLight с `Angle` со стороны камеры на уровне груди, `Carry` — PointLight слабее; у
  каждого свои `Ahead`/`Above`/`Range`): в сцене ставит `ThrowController`, в руках —
  `MonsterLightController` (не больше `Max` ближайших). Жест `Moves` умеет `Near` (лапа, что ближе к камере), `Lights`
  (вспышки по тактам), `View` (камера такта сбоку, знак — по детали `Flower`).
  (Список вспышек — `Glow`: одна или несколько, у каждой свой цвет; `Dim = true` — огонь гаснет до `To`.) Смещение вспышки
  и частиц — в осях меша, а он повёрнут на 180° (`CreatureTurn`): «вперёд» и «вправо» берутся с обратным знаком.
  Клипы пачки 2 (`pilot_prod/clips_rig.py`): `SLIDE` — нога-палка без колена (короткое бедро, слитная стопа), `HOP` —
  прыжок жабы, `TRIPOD` — шесть ног краба, `TAILS` — волна хвоста; двуглав — `coils`, волна по телу. Тело двуглава режет
  `d107_amphis_split.py` (экспортёр зовёт сам, карты и развёртка прежние). Доход особи на табличке — `ThrowRules.ItemIncome`.
  **Пачка 1:** прожектор сцены — доля `Scene` по зоне (`MonsterLight.Zones`: 4 — 1, 8 — 0.2, 10 — 2, 12 — 1; нет зоны в
  таблице — нет света), `Carry` везде одинаков. У босса второго акта света нет, кроме видов из `MonsterLight.Bosses`
  (вид модели → доля, в любой зоне; пока только 102 — новый Барахольщик, D142 п. 16). `client/World/MonsterWarm` — при поимке грузит облик только этой особи
  (меш, карты, лицо, золото редкости), сцену не ждёт. Клипы (`clips_rig.py`): кит — плывёт без ног, `PERCH` — горгулья на
  карнизе (на бегу карниз под землёй), скарабей — `TRIPOD`.
  DevTools: «ThrowSell <id>» (продать из рук, чтобы бросать подряд), «MonsterStage … run|idle … [редкость]»,
  «ThrowItem <предмет> [редкость]», «Exhibit … [предмет] [редкость]», «Monster <вид> Rare …».
- Переключатели рендера: `D107_EYE` (v1/A/B/C), `D107_VIEWS` (только эти виды, без пар), `D107_OUTSUB` (подпапка
  вывода), `D107_GOLD=1` (палитра через `goldify` — золотой Легендарный D100, лицо и свечение своего цвета; яркость растягивается по ключам вида, `GOLD_KEEP` вида — ключи своего цвета, `GOLD_SWAP` — свои цвета золотой версии),
  `D107_MOOD=stern` (лицо Эпического и Легендарного D108). `D107_EYE` — по умолчанию F (фэнтези-глаз D108 п. 2:
  светящийся миндаль без белка, ключи палитры `iris`, `eyeC` со свечением, `pupil`, `socket`; рта нет); C и H — прежние.
  Листы: `d107_sheet.py --batch a,b,… color <png>` (пачка 3/4 с черепахой), `--gold a,b <png>` (обычный и золотой).
- Материал «дерево» для существ (2026-12-20, пень): `a.paint(key, код, rings={"wood": {axis, step, long, width, tone, grain, moss…}})` →
  `art_style._wood_material` — редкие чёткие трещины вдоль оси по каждой грани, тон плахи, мох пикселями; `step` 0 — гладкое.
  Ещё опции материала: `holes` (тёмная круглая дырка), `brick`/`gap`/`seam` (плиты шерсти), `fade` (темнее книзу), `spots` (пятна шляпок), `end`.
  Набор: `CFG["YK"]` — растяжение вдоль тела; `D107_VARIANT` и `paint:<вид>:<лицо>:<вариант>` — пробная краска варианта в Studio.
  `a.finish = {"skip": (ключи свечения и глаз)}` — тёплая тень стыков и светлая кромка прямо в краске (`_paint_light`, узлы AO и
  Bevel: видны только в Cycles, кадры вида — `cycles(scene)`); `bake` таким видам второй раз окклюзию не множит. У остальных видов
  выключено. `finish["own"] = {краска: {"shadow": …}}` — своя тень отдельных красок (леденцы пантеры). `d107_family_row.py <slug>` — новый вид
  в одном ряду с волком, вепрем и кирином, печатает насыщенность и крупные цвета; `--close` — плечо и бедро крупно. Контур: `ring["mid"]` —
  середина сетки по x у парных деталей (целый квадрат на грани ноги). `D107_VIEWS=front,face_q34` — только эти кадры. Пробная краска в Studio до запекания —
  `d107_studio_fixture.py --size 1024 paint:<slug>:<kind|stern>` (запекает во временную папку, место на карте и рельеф — как в `d107_boss_export`; `draft:` — только ровные цвета).
  Щели, проведённые рукой (пальцы), — `rings["wood"]["seams"]`: плоскости в координатах модели. После запекания линия уже
  ~0.03 студа теряется (карта — около 50 пикселей на студ): у пня `width` 0.034, `edge` 0.036, место на карте делит `uv_plan`;
  `ROUGH` модуля — своя шероховатость вида. Свет места в Edit — `MonsterLight.New(…, GameConfig.MonsterLight.Scene | Carry)`.
- Виды «методом боссов» (свой скрипт на `art_style`, первый — `z3_kirin_boss.py`): запекание и выгрузка — `d107/d107_boss_export.py <slug> [bake|gold|preview|all]`
  (карта как у Сфинкса и Йети, части и rig.json — формат `d107_export.py`; модуль даёт `build`, `cull`, `META`, `RIG`, `BEND`, `EYES`,
  `GLOW`, `FACE`, `SHARP`); кадры `preview` — в свете модели до запекания, вид `pose` — проверка суставов. Запекание двух лиц — ~3 мин.
- Живой Blender владельца (MCP): `d107/set9_live.py` — `show(<вид>)` кладёт модуль вида D107 в коллекцию `set9_<вид>_d39` в цвете D39, сцену не сбрасывает; листы и пара с черепахой — по-прежнему `d107_render.py` (фон). set9: `set9_mammoth.py` — мамонт по договору модуля на скелете `set9_skeletons`; ярусы шерсти — `coat` (оболочка над сечением тела с острыми прядями, подол висит до замера листа). Кубический лист владельца (`refs_d107/set9_mammoth_voxel.jpg`): `set9_skeleton_kubik.py` (1 px = 0.05, земля y 572, центры видов 160 / 565 / 840) + `set9_mammoth_kubik.py` (крупные блоки v4, `drip` — ступенчатые капли шерсти со льдинкой); сверка `set9_kubik_sheet.py skel|model|trio|pair <папка>`; детали рецепта кубического листа для всех видов — `d107_parts.fur_edge`, `sweep`, `nail_plates`, `reye(brow="block")` (масштаб по шее и бедру из info.json joints_side). Для любого вида по кубическому листу (зона 1, 2026-12-15): скелет `<вид>_skel.py` (CR, SHEET, K) + модуль `<вид>.py`; сверка `d107_kubik_sheet.py <skel> <вид> skel|model|pair <папка>` (info.json даёт lo/hi/ortho/res для наложения); кадр видов в каньоне зоны 1 — `d107_zone_shot.py` (blender --background, один рост, 4 кадра: близко, издали, стена на солнце и в тени); бровь под маленький глаз — `reye(..., brow_fit={kind, stern, depth, len, tall})`, без него — числа мамонта. Тело целое (2026-12-16): `d107_gaps.py <вид> […]` — связные куски меша, касания (щель ≤ 0.05), ОТОРВАНО / ЧАСТЬ рига без касания родителя / ВИСИТ (`FLOAT` модуля вида), отчёт `check/gaps.json`; вызывается из каждого рендера `d107_kit.py`. Выгрузка вида для игры — `d107_export.py <вид> [kind|stern|gold|preview|all]`: FBX, rig/colors/meta.json в `assets/models/monsters/d107/`, карты в `assets/textures/monsters/d107/`, золото D100 — `assets/textures/gold/<ID>Stern_gold.png`; рост меша 5 стадов, бюджет 6 500.

## 2026-12-02: монстры D78 в игре (пилот П0) и вид глазами

- **Данные.** Блок-аут и модель — `scripts/blender/pilot/<модуль>.py` → `pilot_prod/build.py` (FBX, rig.json, карты;
  перед подсчётом и экспортом убирает вырожденные грани) → `pilot_prod/clips.py` (anim.json) →
  `pilot_prod/part_colors.py` (`<ID>.colors.json` — цвет блока Part-версии) → загрузка (Open Cloud, ID —
  `assets/models/monsters/pilot/pilot_ids.json`). Привязка: `scripts/monster_clips_to_luau.py` → `Config/MonsterClips/<ID>`;
  `scripts/creature_rigs_to_luau.py` — если есть файлы пилота, скелет по клипам (Order и родители — anim.json, без
  подставки, точка вращения — `rest.pivots`, center пересчитан, Clips, ClipSpeed, EyeCam, один блок на часть);
  `scripts/pilot_bind.py` — карты, меши (старые строки частей убираются), Looks; `--set junk` — пачки Свалки
  (`assets/models/monsters/junk/junk_ids.json`), `--remove <ID…>` — убрать предметы из привязки (D81: чудеса). Скорпион: в модели L = −X, в клипах
  L = +X — имена скелета по клипам, меш берётся у части с другой буквой (`model_name`).
- **Живость (D114: `Z4SporeWolf`, по 7 видов пачек 1, 2 и 3 — все 22).** `Shared/CreatureLife` — моргание и живинки поверх клипа: чистая
  функция от номера особи и времени (сервер ничего не шлёт), числа — `GameConfig.MonsterLife`, движения видов —
  `Config/MonsterLife`. Веки — 2 MeshPart на голове (`LidL`, `LidR`; `CreatureRigs[вид].Lids`, строит `ItemFactory`):
  открыто — Transparency 1 и убрано под бровь, закрыто — съезжает по `Slide`, наполовину — прищур; в живинке веки ведут ключи
  `Eyes` {время, 0…1}, моргание на это время гаснет; ключ `Eyes` не больше 0.5 — полностью глаз закрывает только моргание (ловит проверка). В руках — сопротивление и `CreatureAnim.Breathe` поверх него. Двор, крыша и руки — `CreatureController`
  (все, кто в кадре: `Shared/InView` — шар по габариту, запас `Margin`; частота — `Rates` по доле высоты экрана, не реже `Slowest`; вышел из
  кадра — `CreatureLife.Open`; клипы покоя разбираются заранее, по виду за кадр), сцена — `CaptureFx.Joints` (`lively = false` до `Gesture:Over()`: начатое моргание догорает за `Fade`, новое не начинается —
  `eyes[голова].closed` в `CreatureLife.Step`).
  Вторая голова (двуглав) — `Lid2L`, `Lid2R` с `clock = 1`: своё расписание морганий. Вид без век (Восковой зверь) —
  `GameConfig.MonsterLife.EyeGlow` {вид = часть}: на моргание гаснет `EmissiveStrength` карты этой части.
  Дыхание в руках — не больше 2 % роста и от первого кадра покоя (`liftOf` в `CreatureAnim`): парящие не висят над руками.
  Веки пачки — один общий файл на загрузку (`D114_Lids_1.fbx` … `D114_Lids_3.fbx`; `D114_Lids_3b.fbx` — новые веки кирина и Цветохвоста; номера — `d107_ids.json` → `lids`). Цвет
  века — `strip` (полоска), `skin` (кожа у глаза) или, если их нет, бровь: поле лица в `lids.py`; тон к этому месту — `lift`, развёртка грани ровная (`spread`), иначе карта нормалей рисует на веке треугольники.
  Веки строит `scripts/blender/d107/lids.py`, примеряет до загрузки `d107_lids_fixture.py` → `scripts/studio/d107_lids_preview.luau`
  (Edit: веки из EditableMesh на трёх лицах, яркость века, брови и кожи), проверяет `scripts/lune/check_monster_life.luau`; замер к/с — атрибут
  `workspace.DevLifeMax` (0 — живость выключена, только Studio).
- **Анимация.** `CreatureAnim.Transforms` у рига с `Clips` — клипы, а не роли (`clipTransforms`): постамент и этаж —
  покой (темп 1), у босса — шаг или бег по скорости, мини-игра — покой и бег только на рывке (> `CLIP.Dash`), побег —
  бег, в руках — сопротивление. Состояние — `CreatureAnim.NewGait` (веса и свои часы клипов) у каждого существа в
  `CreatureController`; `BossClips.AtInto/BlendInto` без новых таблиц. Существа без клипов — как раньше (снимок
  145 000 поз совпал). Сдвиги клипа × масштаб модели (`gait.scale`: ScaleTo этажей и сцены поимки не масштабирует
  Transform).
- **EyeCam** — Attachment в части `rig.EyeCam.part` (`ItemFactory`): точка глаз в покое и взгляд +Z скелета с наклоном
  `pitch`. У Верблюжонка точка перед мордой (`EYE_CAM` модуля, 2026-12-02).
- **Вид глазами — `World/CapturePov`** (по образцу владельца, D79 уточнение 2026-12-02): тело скрыто, камера на высоте
  EyeCam (замер в покое при `Begin`), взгляд по бегу на `Eyes.Pitch`, шаги по меткам «касается земли» клипа бега
  (`CapturePov.Contacts` — без повторов; `RunRate` — темп клипа под `Eyes.Steps`), «тук» — встроенный звук шагов
  (`Sounds.Capture.Step`, один удар петли), провал камеры и крен, кольца по краям (`UITokens.Throw.PovVignette`:
  окружности с толстой обводкой наружу — `UIStroke.BorderStrokePosition = Outer`), чёрный вход (`SetFade`). Работает
  в сцене поимки (`Show.Scene.Pov = true`) и в сцене записей.
- **Бег глазами в сцене поимки** (`Show.Scene.Pov = true`, владелец 2026-12-02): `ThrowController` сцена `Pov` после
  удара — Ловибум докатывается (`D79.slideBall`), в чёрное (`ThrowHud.Fade`, `Eyes.Fade`), глазами монстра в родном
  размере: он бежит к Ловибуму со стороны `C.MonsterFrom` (у стены каньона — с другой), Ловибум в середине кадра
  (`CapturePov` Camera с target), FOV `FovFrom → FovTo`, бег — `Tiers[ступень].Run`; в конце — в чёрное, склейка
  `D79.cutToSide` → прежний показ (обычный — карточка рядом `beginShort`, полное шоу — `beginApproach`), из чёрного.
  Дорожка показа начинается на склейке с места прежнего вида сбоку (`playTrack(name, sideAt)`). Всё новое D79 в
  ThrowController — в таблице `D79`, сцены — поля `STEPS`: в файле почти предел Luau (200 имён верхнего уровня; было
  200, стало 191). DevTools «ThrowItem <предмет>» (только Studio) — существо следующего броска.
- **Выход из глаз и добегание** (правки владельца 2026-12-02): конец бега — чёрный кадр (`ThrowHud.Fade(1)`) и сразу
  вид сбоку, проявление за `Tiers[ступень].Exit` (образец 58.9 с: без затемнения). Сцена `Arrive`
  (`D79.beginArrive` → `STEPS.Arrive`): монстр в размере показа бежит `ArriveSteps` шагов (по `Eyes.Steps` в секунду)
  по той же линии, что глазами (`s.runDir`), тормозит за `Eyes.Arrive.Brake` и встаёт центром на `Arrive.Gap` своих
  ростов от Ловибума; камера сбоку (со стороны +Z, кадр по габаритам — `frameBoxes`, наезд `Push`); ноги —
  `CaptureFx.Joints:Run` (клип бега, темп гаснет со скоростью, затем покой), тихие шаги — `CapturePov.Begin(..., true)`
  (`D79.steps`). Затем `D79.toReveal`: дорожка показа (`playTrack(name, sideAt)`), полное шоу — `beginApproach(rest,
  stop, joints)` (кадры наезда и среднего плана — по габаритам), обычный — `beginShort(rest, stop, joints)`; флаг
  `arrived`: плита выскакивает под монстром за `Show.Scene.PlateRise`, монстр не вырастает из нуля. Шкала
  `CaptureScene.Timeline`: бег — после входа в чёрное, `Arrive` = склейка + шаги + торможение.
- **Короткая обычная ступень** (вопрос 12, владелец 2026-12-02: обычная сцена ≤ ~4.0 с): у `Tiers.Common` свои
  `Fade` (вход в глаза 0.15/0.05/0.25), `ArriveTime` (всё добегание с торможением `ArriveBrake`; темп клипа бега
  ускоряется, чтобы уложить `ArriveSteps`), карточка — `Hold`, втягивание — то же обычное, но в `Capture.Normal /
  D79.captureTime()` раз быстрее (`Pull` + качания); флаг `scene.fast` (`D79.fast(tier)`). Походка добегания берёт
  веса и часы клипов из бега глазами (застать на бегу без смешивания из покоя); зазор до Ловибума учитывает радиус
  плиты. Пропуска показа нет (D128): касания во время показа ничего не делают, DevTools «ThrowPress» — только нажатие
  на шкале.
- **Раскрытие слоями и такт (D79 шаг 3)** — монстр добежал (`D79.toReveal` со `stop`): обычная ступень — сразу такт,
  редкая и эпичная — сначала счёт «1 из N» с буквами за `Tiers[*].Roll` (сцена `Approach` с `s.len`), потом такт.
  Такт `Beat` (`D79.beginBeat`, длина `Tiers[*].Beat` 0.15–0.3 с): музыка тише (`D79.duckTrack`), монстр — голова к
  камере и свой жест (`World/CaptureGesture`: числа `Scene.Gesture`, вид `CaptureVfx.Gag`; жесты есть у трёх пилотов,
  у остальных — подскок). Удар раскрытия — `D79.reveal` → `beginCard(..., layered)`: `ThrowHud.Card` со `stagger`
  (плашки → имя → «1 из N», очередь `ThrowHud.After`; «Удача!» — только без заголовка этажа). Жест живёт в `Card`
  (закрывается) и в `Capture` (голова от камеры за `Gesture.Release`); часы позы `scene.pose` без скачка. Выброс
  (брызги, струи, батончики, россыпь хлама `Gag.Bits` — кусочки Part ложатся на пол и тают, D93) — шаги в `fx`, пол — плита или земля за её краем. **Кадр такта и карточки (D92 п. 2):**
  `D79.measure` (после `Joints:Pose`, до `Gesture:Apply`) — рамка монстра `CaptureGesture.Bounds` и углы деталей по
  всему ходу жеста `Gesture:Reach()` (FK по Motor6D: Part0 · C0 · Transform · жест · C1⁻¹, детали не двигаются);
  `D79.monsterFrame` — монстр `Scene.Frame.Share` высоты кадра, ход жеста в `Fit` с учётом `Epic.Closer`; плита и
  Ловибум кадр не двигают; верх под надписями — сдвиг вниз до `Drop`, остальное `clearTop`. Лучи Epic
  (`CaptureEpic.Spotlights`) — от точки за монстром на его габарит + `Epic.SpotGap` от камеры карточки (D92 п. 3). В новой сцене (`Scene.Pov`) `isFull`
  = ступень ≠ Common: дорожка, цвет (`CaptureScene.Signal`), сдвиг ударов и втягивание — по ступени; сдвиг дорожки
  посреди долгого удара (`stop`) играет его остаток.
  Правки дизайнера 2026-12-02: имя, сложенное по буквам, остаётся с удара (`CardSpec.nameShown`). Верхние надписи
  ставятся через `fromTop` (сдвиг на полосу кнопок `max(Hud.TopBar, TopbarInset)` + `TopMargin − TopEdge`); у
  ScreenGui с IgnoreGuiInset AbsolutePosition отсчитывается от низа полосы (верх экрана = −58). Плита
  (`FloorPlate`): части Body / Rim / Ring / Inlay; Rim — на стенке ниже `H − Below` и снаружи следа ног, радиус
  `FloorPlate.Radius(width, reach)` (`reach` — след ног из `adopt`, полоса `Show.FootBand`). Камера такта у жестов
  с `Gag.View` поворачивается на Yaw к стороне цветка, пока летит выброс, и за Back с возвращается (`D79.gagEye`;
  в `Card` — от `viewAt`). Позы Автомата и Верблюжонка сами опускают кулак/копыто до 0.1 ниже верха плиты.
- **Экран, втягивание, звук по ступени (D79 шаги 4–6, 2026-12-03)**:
  - `World/CaptureGrade` — всё, что сцена делает с экраном: свой ColorCorrection «CaptureGrade» (тон `CaptureVfx.Grade
    [ступень]`, создаётся лениво), цветные края `ThrowHud.Vignette(тон, цвет)` (эпичная пульсирует в такт шагам
    `CapturePov.OnStep`), вспышки по плану ступени с бюджетом (`Admit`: ≤ `UITokens.Throw.FlashPerSecond` = 3 в
    секунду, полноэкранная — не чаще `FlashFullEvery`, иначе по краям или импульс яркости < 0.1), травма-тряска
    (trauma² × MaxAngle/MaxShift, `Shake`), часы сцены (`Slow`, `Freeze`, `TimeScale`; `Mark("Reveal")` — замедление
    эпичной, `Mark("Click")` — остановка кадра `Tiers[*].HitStop`), лучи `CaptureEpic.Spotlights` с `spin`, прежний
    `Mood`. «Меньше вспышек / тряски» — `CaptureVfx.Comfort` + `SetComfort` (в меню настроек пока нет). Прежний путь
    (`Scene.Pov = false`) Grade не включает. `restore()` → `Grade.Clear()`.
  - Втягивание: ступень из сцены (`scene.stage`); обычная и редкая — луч держит `Pull × PullLead`, затем присед,
    спираль, хлопок за `Tiers[*].Pull`, качания `CaptureScene.Rock` (те же числа, что метки Wobble1…/Click шкалы),
    щелчок + `After`; эпичная — позы сопротивления (`Show.Capture.Brace`). Сплющивание щелчка `Squash` с `Overshoot`
    (в настоящем времени — и в остановке кадра), `LovibumModel.Place` держит низ.
  - `World/CaptureCues` (`D79.Cues`) — звук по меткам, не по времени от удара: `Plan(tier, floor)` (якорь — ближайшая
    сработавшая метка), `Mark`; `Sounds.SceneMutes` глушат прежние
    отдельные звуки показа в первом акте, `Sounds.SceneFade` — затухание на переходе ко второму акту и в конце.
  - Конец показа: `STEPS.Fade` после `restore()` снова ставит цветное затемнение — иначе кадр обычной камеры между
    двумя цветными (мигание, найдено `scripts/review/flash_check.py`).
- **Сцена записей (только Studio)** — DevTools «MonsterStage <userId> <предмет> <режим> [с]» → атрибуты игрока
  `DevStage`/`DevStageAt` → `Controllers/DevStageController` (копия из ItemPreviews без uid, свои клипы и камера;
  режимы front / 34 / side / back / face / turn / run / eyes / off). Числа — `GameConfig.DevStage`.
- **Проверки:** Lune `check_monster_clips` (кадры = экспорт, скелет игры = клипы), `check_creatures` (ветка пилота),
  серверный тест «Монстры D78 (пилот П0)…», `scripts/blender/pilot_prod/floor_fit.py` (монстр на своём этаже-витрине:
  интерьер FBX против меша в месте и масштабе темы, запас — замер покоя в Studio).

## Инструменты вне репозитория (2026-11-29)

Папка `C:\Users\uzhgb\snatch-it-tools` — не в git, без ключей. Около 10 ГБ:
- `venv` — Python 3.11.9, 5.1 ГБ;
- `models` — 4.8 ГБ: CLAP 4.0 ГБ, кэш HF 1.3 ГБ;
- `mocap` — 38 МБ.

- **Окружение** `venv\Scripts\python.exe`:
  - torch / torchaudio 2.11.0+cu128, torchvision 0.26.0+cu128 (CUDA 12.8 — нужна для RTX 5060 Ti, проверено на видеокарте);
  - laion_clap 1.1.7, audiobox_aesthetics 0.0.4, transformers 5.24.1;
  - librosa 0.11.0, soundfile 0.14.0, numpy 1.26.4, huggingface_hub 2.5.0;
  - av (PyAV) 18.1.1 — кадры и звук из MP4 записей для `scripts/audio/autocheck.py`.
  - Синхрон показа меряется в игре: атрибут клиента `workspace.ShowSyncLog` = true. ThrowController пишет в
    `workspace.ShowSyncLogData` «ключ@дорожка@позиция;» на каждый удар картинки. Журнал — в `autocheck.py --synclog`.
  
  Ставить так:
  ```
  venv\Scripts\python.exe -m pip install --use-feature=truststore …
  ```
  PyTorch — с `--index-url https://download.pytorch.org/whl/cu128`.
- **Модели** `models` (`HF_HOME = models\hf`):
  - CLAP — `models\clap\630k-audioset-best.pt` (звуки) и `music_audioset_epoch_15_esc_90.14.pt` (музыка, `--music`);
  - Audiobox Aesthetics — `facebook/audiobox-aesthetics` в кэше HF;
  - текстовые части CLAP (roberta-base и др.) — там же.
  
  Скачивание — `snatch-it-tools\dl_models.py`.
- **Оценка звуков** — `scripts/audio/ai_eval.py`: PQ / CE / CU / PC (Audiobox) и CLAP «к тексту» и «звук к звуку».
  Запуск — из `venv`.
- **Захват движения** — `mocap\<категория>\*.bvh`: 31 движение CMU; источник и условия — `docs/MOCAP.md`.
  Перенос на босса из частей — `scripts/blender/mocap_retarget.py`: по направлениям костей, кадры для проверки.
- **Звуки самого Roblox** (автор — Roblox) лежат в установке Studio:
  `%LOCALAPPDATA%\Roblox\Versions\<версия>\content\sounds`.
  Звуки «библиотеки» в магазине загружены партнёрами (ProSoundEffects и др.), а не аккаунтом Roblox.

## «Смысл игры», части 4–7 (2026-12-24)
- **Продажа и замена с рук (ч. 4):** `ThrowService.SellCarried` — одна продажа ноши для кнопки «Sell», лавки (`Services/SellShopService`, прилавок SELL)
  и инвентаря; вопрос перед продажей — `UI/SellAsk` (`GameConfig.Sell.Confirm`: Эпический, Легендарный и «Sell worse ones»), вид — `Config/UITokensSell`.
  «Replace» у занятого места — `MuseumService`, дальность — `PenRules.Reach` (атрибут `ReplaceReach`). У тумбы входа — только Легендарный, не при
  `GameTime.ExhibitLock`. Проверка — `scripts/lune/check_sell.luau`.
- **Загоны (ч. 5):** форму места решает только `Shared/PenRules.Form` (тумба или загон — по месту, виду и редкости). Пол и бортики строит
  `Util/PartBuilder` (`Stand`, `RefreshPlace`, пустое место — `EmptyPlace`), сервер монстра не двигает: ставит атрибуты `Walk`, `WalkSize`, `WalkFrom`.
  Прогулка — у клиента, `Shared/PenWalk` (чистые функции времени) из `CreatureController`, только видимые; числа — `GameConfig.MonsterWalk`. К Судной
  ночи все сходятся в середину — вор видит монстра там же, где сервер. Проверка — `scripts/lune/check_pens.luau`.
- **Лестница и закрытие музея (ч. 6):** `RoofAccessService` — лестница стоит всегда, табличка внизу, подписи плит (`ShowLabel`).
  `MuseumSpace.WithinLocal` — зал, крыша и воздух между ними; по ней чужих выводят в начале Судной ночи (`closeMuseums`), выбрасывает
  Стальная дверь (не вора, уже вышедшего с добычей этого музея) и считается «дома» в PvP.
- **Звуки эффектов (ч. 7):** `Util/SoundBus` — одна SoundGroup «Sounds» на гантель, новый уровень, показ, Ловибум, пушку и поимку; «Sounds»
  в настройках ставит её громкость в 0, музыка — отдельно. Гантель: правила — `Shared/TrainSound`, наборы — `GameConfig.Sounds.Training`,
  играет `TrainingController`; в Studio набор меняет атрибут игрока `DevTrainSound` (A, B, C). Открытое окно — `UI/OpenWindow`. Проверка —
  `scripts/lune/check_train_sound.luau`.

## Честный прогон (D133, 2026-12-25) — только Studio
- `Controllers/DevWalkController` — ходьба пешком: DevTools «DevWalk» ставит игроку атрибут `DevWalk`, клиент каждый кадр зовёт `Player:Move`
  после PlayerModule; путь — PathfindingService, камера поворачивает за шагом. `Held()` — игра держит игрока (пушка, полёт, показ, нокаут).
  `DevPrompt` удерживает показанную подсказку. Числа — `UITokens.DevWalk`, `GameConfig.Dev`.
- `Controllers/HonestRunController` и `Util/HonestRun` — самописец (`Workspace.HonestRun`): строки `[Honest]` о падении, наклоне, пустоте под ногами,
  переносах, фазах; DevTools пускает только `DevWalk`, `ThrowPress`, `ToCannon`, `CannonCancel`. Порядок — `docs/HONEST_RUN.md`.
- Нажатия без мыши: `DevShopBuy`, `DevUpgradeBuy`, `DevGymBuy` — теми же обработчиками, что кнопки.
- `Main.client` запускает каждый контроллер через `xpcall`: ошибка одного не гасит остальные.

## Локализация (D105)
- Язык источника — английский: в коде только английский текст игрока, его показывают TextLabel / SurfaceGui с AutoLocalize.
- **Один источник правды:** перевод — только в `src/localization/Game.csv` (Rojo → LocalizationTable). Облачная таблица
  игры заполняется только загрузкой этого же файла; руками в Dashboard перевод не правят. ru — ручной (наш текст),
  остальные языки — автоперевод Roblox (заполняет только пустые клетки).
- Буквы в меши и картинки не запекаются. Переводимые надписи — шрифт Montserrat (у LuckiestGuy/FredokaOne нет кириллицы).
- План этапа — `docs/D105_PLAN.md`.
- **Как устроено (П3, 2026-12-13), `src/shared/Loc.luau`:**
  - простой текст — английская строка в коде; клиентская надпись с AutoLocalize находит ru по Source в `Game.csv`;
  - текст со вставками — `Loc.Msg(key, ...)`: сервер шлёт таблицу `{key, args}` (Notify, ответы окон, объявления),
    клиент собирает `Loc.Text` → `Translator:FormatByKey` на языке игрока; имена из конфигов во вставке —
    `Loc.Name(text)` (переводится `Translator:Translate`), вложенные `Loc.Msg` можно; `Loc.Caps` — перевод, потом
    заглавные (`TextCase.Upper`, кириллица тоже);
  - надписи в мире и `ProximityPrompt.ObjectText` со вставками: сервер `Loc.Set` пишет английский + атрибуты
    `LocKey`/`LocArgs` + тег `LocText`, клиент `LocLabelController` пересобирает на своём языке;
  - на клиенте `Loc.Tr(text)` — перевод простой строки (для склеек, заглавных, раскрытия имени по буквам);
  - `Loc.English` — английский текст (журнал, тесты); без таблицы в Studio (Lune, Rojo без проекта) — `key(args)`;
  - тесты: `TestPlayer:WasNotified(строка | Loc.Msg)` — ищет и в английском тексте, и по ключу; Lune — по `msg.key`.
- **Таблица:** `scripts/localization/build_game_csv.py` собирает `src/localization/Game.csv` из `strings_P2.csv`
  (`KEYS` — строка → ключ, `EXTRA` — ключи, которых не было в П2: строки в одинарных кавычках, `Time.DoomIn.*`,
  `Caps`; имена 12 зон карты — `GameConfig.ZoneNames`; «биом + ступень» по `GameConfig.Biomes` и `StageNames` — только
  у зон без своего имени); `default.project.json` → `LocalizationService.Game` (720 записей: 106 с ключом, 614 без).
- **Проверка:** `scripts/localization/check_ru.py` (и правило в `check_project.py`) — русская строка игрока в `src`
  допустима, только если в `strings_P2.csv` она служебная (internal / check).
- **П5 (2026-12-13):** `Loc.Set` на клиенте запоминает надписи с `Loc.Msg`, поставленные до загрузки переводчика
  (тогда — английским), и пересобирает их, когда он загрузится (`Loc.OnReady`); склейки с часами и числами
  («День 3:22», «Бум ×3») — `Loc.Tr` куска + `Loc.Raw`; ники (табличка музея, метка над музеем, ник над Ловибумом) —
  `AutoLocalize = false`. Поиск в инвентаре — по имени на языке игрока.
- **Длинные имена (П5, дизайнер):** шрифт не мельчает — `Shared/TextBreak.Name(текст, рамка)` ставит один перенос
  по пробелу (пробел убирается) или после дефиса («Бетономешалка-» / «броненосец»), если так шрифт крупнее; замер —
  `TextService:GetTextSize` шрифтом `Enum.Font.GothamBlack` (= Montserrat Heavy). Инвентарь: имя переводится на
  клиенте (`Loc.Tr`) и делится, размер 20, минимум — как у дохода (18); строка телефона — 110 px (было 96), длинное
  имя в 2 строки. Табличка постамента: сервер ставит на заголовок атрибут `BreakBox` (рамка в px SurfaceGui),
  `LocLabelController` делит переведённое имя.

## Робо-музей (2026-12-25, D134–D137, `docs/ROBO_PLAN.md`)
- **Есть ли кого грабить** — атрибут `RaidNobody` на ReplicatedStorage (true / nil): раз в `GameConfig.Time.NobodyCheck` его
  ставит `QuietNightService` по `QuietRules.Quiet`. Читать — `GameTime.Nobody()`; пока он стоит, таймер (`GameTime.Caption` →
  «Nobody»), шаг 5 обучения и карточка (`GuideRules.NoRaid`) ночь не обещают. На решение о тихой ночи не влияет (D129).
- **Сторож показа** — `ThrowController` (`D79.guard`, Heartbeat, отдельно от `step`): показ длиннее `D79.showLimit()` (полёт +
  скольжение + сцена + `Throw.Show.StuckSpare`) → `D79.rescue()`: `restore`, а упал и он — главное по частям. Эффекты `fx` — через
  pcall; ответ, пришедший после снятого показа, сразу отвечает серверу «Shown».
- **Лампа места** — `PartBuilder.aimLamp`: у X3 спереди (`MuseumLayoutX3.Lights.Lamp.Front` по редкости, `Bright` — этаж и
  балкон), на том же Attachment и прожектор показа. Место 1 и набор «B» — сверху.
- **Робот-сосед (D136)** — `Services/NeighborService`: раз в `GameConfig.Neighbor.Check` с смотрит, нужен ли он (правила —
  `Shared/NeighborRules`, без Roblox API), и занимает свободный участок как обычный хозяин (`TestPlayer` с `IsNeighbor`, профиль в
  памяти, userId −1001). Признак в коде — `NeighborRules.Is(owner)`, на клиенте — атрибут участка `Neighbor` (`Util/Plots`: `Thieves`,
  `Robot`). `PlotService.OnFull` — робот отдаёт участок живому сразу. На время тестов — `NeighborService.Hold(true)`.
- **Кража у робота** — `TheftService.transferBody`: без журнала передачи и подтверждений, монстр сразу у вора. Денег роботу нет
  (`RaidRewardService`), гантель у его участка молчит и без таблички (`GymService`, `GymController`).
- **Воров нет — ночь зовёт красть**: сервер — `RaidService.Danger`, клиент — `Plots.Thieves()`; тексты «Get ready to snatch» у
  `RaidNightController`, `TimeController`, цель вида «Robo» — `GoalRules`; линию к воротам робота рисует `GoalController`.
- **Честный прогон (D133)** — при `Workspace.HonestRun` отказывают и функции `DevTools` (кроме `Info`), и `RunServerTests`;
  `ThrowPress <id> <место>` ждёт место шкалы (`ThrowRules.PressNow`); строка `[Pace]` раз в `GameConfig.Dev.PaceSeconds`.
- **Цвет букв редкости в мире** — `UITokens.RarityText` (светлый край); `RarityColor` — прожекторы, рамки, сцена.
- **Строка цели** — `Goal.Place`, когда в инвентаре лежат монстры для постамента; плашка по тексту — `HudMath.GoalWidth`.

## «Гроза босса» (2026-12-26, D138, `docs/BOSS_SCENE_PLAN.md`) — новая сцена второго акта, пока только пёс и только Studio
- **Выключатель:** `Config/Throw` → `Show.BossScene` = { Live = false, Bosses = { [1] = true } }. В Studio новая сцена идёт всегда,
  `workspace.BossSceneOld` = true — старая; `workspace.BossSceneBare` = true — новая без эффектов (листы движения).
- **Всё — функция времени сцены `t`:** любой миг можно остановить (`DevShowFreeze` = "Boss 9.900") и снять.
  - `Config/BossScene` — все числа: камера, дорожки тела и суставов пса (`Dog`), гроза, эффекты (`Fx`; пары = {полная, лёгкая});
  - `Shared/BossSceneMotion` — чистая логика: где пёс и суставы, угол морды снизу (`FaceAngle`), тень, глаза. Её же зовут Lune-проверки;
  - `World/BossScene` — ведёт сцену: камера, прямая кинематика пса (части закреплены), EVENTS (звук, надписи), уборка при обрыве;
  - `World/BossSceneFx` — плиты, обломки, вихрь, молния, рисованный удар, борозды, пыль, дождь; всё создаётся в начале и прячется;
  - `ZoneAtmosphereController` — один хозяин света: сцена даёт ему силу грозы 0…1 и скачок молнии;
  - `UI/ThrowHud.BossSide` — подписи столбцом слева, с D142 п. 17 — второй акт всех боссов (`D79.bossTitle`; у боя пса свои подписи): имя в одну строку не шире `UITokens.Throw.BossSide.HeaderWide`, длинное мельче; `CaptureGrade.Allow` — журнал вспышек; `CaptureVfx.Reserve` — общий бюджет частиц.
- **Лёгкая версия** решается один раз в начале показа (`CaptureVfx.Decide`): графика 1–3, «Автоматически» на сенсорном экране
  или средний кадр ≥ 0.025 с. «Меньше вспышек» — молния без скачка света, вместо рисованного удара — удержание позы.
- **Проверки:** раздел D138 в `check_capture_scene`; листы без Studio — `scripts/lune/boss_scene_dump.luau` + `scripts/review/boss_scene_sheet.py`.

## Бой с Junkyard Dog (D139, `docs/BOSS_FIGHT_PLAN.md`)
- **Выключатель:** `Config/Throw` → `Show.BossFight` = { Live = true, … }: включён для всех 2026-12-26. Решает сервер в миг броска (`bossFight` в ThrowResult):
  босс 1, R15, не подготовка к Судной ночи. Иначе и при ошибке боя — прежний второй акт. `BossFightOff` = true у workspace — выключить на пробу.
  `BossScene.Live` остаётся false. Точка боя — не ближе 102 стадов к обрыву (`BACK` в `World/BossFight`), иначе передняя стена каньона торчит в комиксе.
- **Данные:** `Config/BossFight/*` (клип: 43.753 с, позы пса, героя, Ловибума, камера — выгрузка дизайнера, руками не править), `Shared/BossFightClip` — чтение
  (`Prepare`, `Pose`, `Fx`), `Config/BossFightFx` — картинки, запасы, цвета, свет.
- **Клиент:** `World/BossFight` — ведёт время, пса, камеру, части; `BossFightHero` — копия аватара и настоящий персонаж невидимым; `BossFightHide` — прячет чужое, кусты у камеры,
  вывески с именами, на комикс — стены каньона; `BossFightDraw` — запасы карточек, лент и кубиков; `BossFightStorm` — ночь, воронка, дождь, источники; `BossFightHits` — удары;
  `BossFightPower` — ярость и сила; `BossFightComic` — три рисунка и доски в углах перед водой каньона (`corners`); `BossFightText` — надписи, глаза в кристалле, линии скорости, звук.
- «Меньше вспышек» — без комикса: ночная сцена и «BAM!». Лёгкая версия — `CaptureVfx.Low()`, решается в начале боя.
- Проверки: `check_boss_fight`, тесты D139; стоп-кадр — `DevShowFreeze` = "Boss <T>"; кнопка «Boss» — панель «Тест», команда `OwnerTest <userId> Boss`.

## Новые модели боссов: переключатель и генераторы (D142)
- **Переключатель — `Config/BossLooks`** (`NEW = { [1] = true }` с 2026-12-28): одно слово меняет пса сразу везде — модель, скелет, крыша, бой D139, конец D140, комикс. `Id(зона)` = 100 + зона
  у нового вида: по нему берутся `Config/BossModels`, карты `Looks/Boss101_*`, скелет. В Studio — атрибут `NewBoss1` у Workspace (в Edit, до Play), в игре он не действует; в Lune —
  `Env.UseNewBoss(1)` до первого `Env.Require`. С новым псом запасная сцена «Гроза босса» (D138) выключена: сорвался бой — обычный второй акт.
- **Тело в бою — `Config/BossFightBody`:** скелет, дорожки, точки пасти, глаз, живота, луча, пыли и трещин, три перекраски комикса. Прежнее и новое; код боя читает только его.
- **Новый пёс — гибкий, 25 частей (D142 п. 11)**, 8 665 треугольников: таз, шея, кисти, стопы, конец хвоста, цепи — отдельно, в сгибах меховые шары. Прежнего нового пса из
  18 частей в игре больше нет; его модель и генераторы (`dog2.py`, `fist_rig.py`, `fist_clips.py`, `dog2_fight.py`) остались для истории. Старый квадратный пёс — запасной, не трогать.
- **Движок движений — `scripts/bosses2/beast.py`, общий** (годится Йети и Дракону): волна от таза, пружины, дыхание, решение рук и ног с кистью, предел скорости сустава. Планы боя (ключи
  корпуса, головы, рук, когда что стоит) — `dog_flex_shots.py`, счёт — `dog_flex_fight.py`, вне боя — `dog_flex_life.py`.
- **Дорожки боя и конца — `Config/BossFightDog2`** (пишет `dog_flex_fight.py … --write`): 60 к/с, путь корпуса, время ударов и касания — из клипа дизайнера, `Config/BossFight/*` не тронут.
  В конце боя (`reel`) руки и ноги тащит луч: куда тянутся — долями длины от плеча; рука почти прямая, иначе локоть встаёт над спиной.
- **Вне боя — `Config/Boss1Dog2Rig`, `Config/Boss1Dog2Clips`:** 10 клипов и случайные дела в стойке — раз в 6–10 с, номер и время от часов сервера (у всех одинаково), бой или шаг
  плавно обрывают. Собирать все клипы сразу: от них считается `Rig.Room`.
- **`Rig.Room`** — место на все позы крыши сразу (сон, пробуждение, стойка, рык, четыре дела, засыпание), по вершинам, низ — подошвы: `RoofBossService.Copy` ставит по нему, а не по габариту покоя.
- **Жизнь на крыше (D142 п. 12) — `Shared/RoofBossLife`:** что делает босс, считает каждый клиент из часов сервера и атрибутов модели `LifePhase` (сдвиг участка), `GrowlAt`, `RiseAt`, `LieAt`,
  `LastLie`; сервер (`RoofBossService`) их только ставит, а `LieAt` переносит, когда гроза оборвалась (`StormAt`, `StormCut`). Обычно спит, раз в 65–85 с встаёт на 12–15 с; после своего боя
  стоит до конца этой грозы и рычит раз в 20–25 с. Числа — `GameConfig.RoofBossLife`. Включается таблицей `Roof` в скелете (дела и их длина, пишет генератор клипов); у босса без неё — прежние `State`.
  Новому боссу: в генераторе передать `roof` в `fist_clips.write`. Проверка — `check_boss1_dog2`, раздел «жизнь на крыше».
- **Камера конца боя нового пса — `Config/BossFightBody` → `Arc`** (T 35,27–39,61, дальше путь общий): отъезжает за край дорожки. Кусты на её пути прячет `BossFightHide` (`nearArc`) сразу
  после комикса. У старого пса `Arc` нет, камера прежняя.
- **Путь модели:** `scripts/blender/bosses2/dog2_flex.py` → `boss2_export.py` (запекание) → `glow_fill.py <босс> 92` (подсветка тела в свечении, грузить `_fill`) → загрузка →
  `dog_flex_life.py`, `dog_flex_fight.py <основа.pkl> <all.json> --write` → `boss2_meshdump.py` → `comic_maps.py`. Кадры — `boss_motion_show.py` (три Blender сразу: 8 к/с, пять — вдесятеро
  медленнее) → `motion_film.py`.
- **Шерсть пса (D142 п. 13, в игре с 2026-12-28) — `scripts/blender/bosses2/dog2_fur.py`**, имя `Boss1Dog2Fur` (его читают `dog_flex_*.py`, `fist_clips.py`, `comic_maps.py`, `boss_motion_show.py`): модель, скелет и
  точки вращения — из `dog2_flex.py`, клипы не изменились. `after(obj, a)` рисует ~8 500 прядей в одну картинку (атрибут углов `fur_uv`), `tufts(a)` ставит клоки; `boss2_export.py` сам зовёт `after`, если он есть у модуля, — до закрепления рисунка.
  Новая модель того же скелета: загрузка → номера в `Config/BossModels`, `Looks/Boss101_*`, `<имя>_meshids.json`, `<имя>_maps.json` → `dog_flex_life.py` (размеры частей в `Config/Boss1Dog2Rig`) → `boss2_meshdump.py` →
  `comic_maps.py` (развёртка другая — комикс рисовать заново, номера — `Config/BossFightBody` и `boss1dog2_comic/ids.json`).
- **Барахольщик (D142 п. 7) — `scripts/blender/bosses2/brute2*.py`:** `brute2.py` — голова, шарф, грудь; `_pack` и `_junk` — рюкзак и груз; `_arml` — рука с крюком и цепями; `_armr` — механическая
  рука; `_legs` — таз, юбка, ноги; `_paint` — краски узлами (таблицы `CLOTH`, `METAL`, `PLAIN`, поправки `HAND`; новая краска — строка в таблице); `_forms` — общие формы и скелет `RIG` (36 частей: имя → родитель,
  точка вращения); `_flex` — сборка и виды листа; `_poses` — шесть поз (`pose`, `grip` — хват крюка, `HANGS` и петля цепи `Loop` сами висят вниз; обе заслонки очков — одна часть `Lids`, ось у них общая). Роспись держится на метках вершин `hand`, `flow`, `spot`
  (их ставит `after`): перед выгрузкой в Roblox эти атрибуты убрать, как `rest` и `fur_uv` у пса.
  Запекание — `brute2_export.py`; движения — `scripts/bosses2/brute_{moves,body,clip,film}.py`, кадры ролика — `brute2_motion_show.py` (порядок и числа — `docs/bosses2/BOSS2.md`).
  Кадры — `tools/brute2_fast.py` (`draft` — черновик позы ~15 с, `poses` и `sheet` — с красками) и `tools/brute2_show.py` (рядом с псом, издалека); модель строится один раз и лежит рядом с папкой кадров
  (`tools/brute2_cache.py`, обновляется сама). Швы и заклёпки — в своих группах узлов: в одном дереве на тысячи узлов сборка шла 6 минут вместо двух.
- **Перенос в игру — `scripts/bosses2/brute_game.py`** (нужен python из venv: scipy): скелет `Config/Boss2Brute2Rig` и 15 клипов `Config/Boss2Brute2Clips` (удар «hit» — 60 к/с). Вид 102: `BossModels[102]`,
  `Looks/Boss102_*`, `BossLooks.NEW[2]` (атрибут `NewBoss2`). Необязательные поля скелета, без них у босса всё как было:
  `Crown` — рост по макушке: `RoofBossRules.Fit(rest, room, crown)` мерит рост крыши по ней, а не с рюкзаком (пригодится короне Крысиного короля), показ поимки ставит по ней рост и лицо;
  `Spin` — часть крутится сама поверх клипа, по часам сервера (ось, градусов в секунду); `Still` — суставы, которые в показе поимки не качаются (брови, веки, ткань на теле); `DoubleSided` — части с изнанкой.
- **Краски карт для игры светлее, чем в Blender:** `LIFT = 1.2` в `brute2_export.py` (шаг `lift`, исходник — `*_raw.png`). Примерка до загрузки: `boss2_fixture.py` → `MeshFixture`, замер яркости кусков в кадре игры и Blender.
- **Проверки:** `check_boss1_dog2`, `check_boss2_brute2`, `check_boss_fight` и `check_boss_fight New`; тесты мешей и крыши считают обоих псов и обоих Барахольщиков.

## Конец боя и гроза на весь сервер (D140, `docs/BOSS_STORM_PLAN.md`)
- **Конец боя, T ≥ 35.273:** `Shared/BossFightEnd` — чистый расчёт кадра (позы из секунд клипа, путь пса, камера двумя дугами `Arc` и `Rooftop`, огни, тучи `Cover`);
  `World/BossFightFinale` рисует луч, столб света, тучи во весь кадр и молнию в крышу. Клип после комикса больше не читается (`Clip.Duration` 43.753 короче `Throw.Show.BossFight.Length` 53.777).
- **Рывки Ловибума (41.277–46.277):** `BossFightEnd.wrestle` тянет таз, корпус и голову за Ловибумом (`TUGS`: сторона, крен, на сколько уводит, протащило) и отдаёт в позе
  `hold` (ладони на Ловибуме) и `plant` (подошвы на полу); руки и ноги дотягивает `BossFightHero.Solve` по настоящим длинам фигуры. Проверяет `check_boss_fight` на двух фигурах R15.
- **Перенос к музею** — внутри туч: клиент шлёт `ThrowAction` «Clouds» (миг молнии), сервер (`ThrowService.clouds`) везёт игрока домой раз за показ и не раньше срока и зовёт
  `RoofBossService.Strike`: атрибуты босса `ShowAt` (до него клиенты его прячут) и `GrowlAt` (рычит, потом засыпает; пёс с новым телом — стоит до конца грозы). На крыше босс сильнее — его не трогаем.
- **Гроза, сервер:** `Services/StormService` — только «когда»: атрибуты ReplicatedStorage `StormAt`, `StormBy`, `StormCut`. Начинает `ThrowAction` «Fight» от бросившего
  (`ThrowService.fightBegan`: раз за показ, не раньше конца первого акта, время не дальше 2 с в прошлом). Подготовка к Судной ночи — `Cut`.
- **Гроза, клиент:** `Shared/BossStormRules` — доли неба, дождя, воронки, вспышки и громкость по секунде грозы; `Controllers/StormController` — часы, музыка и приглушение; `World/ServerStorm` — картинка.
  Свет красит `ZoneAtmosphereController.Storm`; у боя с псом он свой целиком (`BossFightFx.Fight`: и солнце, и отражения, и оттенок, небо — `ZoneAtmosphere.NightSky`), чтобы в любой зоне бой был
  одного цвета; чего у грозы сервера нет, гаснет с долей боя (`stormLook.Own`). У грозы сервера солнце и прочее, чего гроза не красит, и под ней идёт за зоной игрока. Числа — `Config/BossStorm`, громкость — `GameConfig.Sounds.Storm`.
- **Музыка:** у бросившего `BossStorm` стоит беззвучно на секунде `ShowBossDog` (держит `PlaybackSpeed`), в 51.277 вступает. `MusicController.Cover` — гроза главнее лобби и броска, `Hushed` — идёт свой показ: грозе быть тише.
- **Проверка:** DevTools `Storm [с какой секунды] | cut | off`, кнопка «Storm» тестового сервера; `check_boss_fight` (разделы D140), тесты D140.

## Магазин за Robux (D143, `docs/DONATE_PLAN.md`) — в main с 2026-12-30, выключен (`Store.Live = false`)
- **Настройки:** `Config/Store` — флаг `Live`, 20 товаров (`Products`: номер, состав, цена для сайта), монеты по зонам, выходные,
  пределы; номера товаров — только здесь, 0 — товара нет. `Config/StoreImages` — номера картинок (`assets/store`),
  `Config/UITokensStore` — размеры и цвета макета (раздел `UITokens.Store`). Товары для сайта — `docs/DONATE_PRODUCTS.md`,
  значки — `assets/store/site` (`scripts/store/site_icons.py`), сверка — `scripts/store/check_products.py`. Создание на сайте —
  `scripts/store/site_products.py` (Open Cloud; без `--send` — пробный запуск), проверка на поддельном сервере — `check_site_products.py`.
  Все 20 созданы 2026-12-31. Создатель места бесплатных пропусков не получает (`StoreService.checkPass`), включает их «Passes»
  тестового сервера (`StoreService.TogglePasses`).
- **Правила:** `Shared/StoreRules` — чистые: включён ли магазин (`On`), виден ли товар, можно ли купить (`CheckBuy`), выдача чека
  вместе с записью номера (`Grant`), множители, выходные; `Force` — подмена для проверок. `Shared/StoreOdds` — шансы страницы Odds,
  считает теми же функциями `ThrowRules`, что и сервер; `Percent` — первая значащая цифра и ещё четыре (правило Roblox).
  Клиент и сервер читают одно и то же.
- **Сервер:** `Util/ReceiptGate` — приёмник чеков, первый require в Main: чек, пришедший раньше магазина, ждёт;
  `Services/StoreService` — выдача по чеку, окно покупки, пропуска (`UserOwnsGamePassAsync`), регион (`PolicyService`);
  `Services/PerkService` — что действует: сила (`GymService.Gain`), деньги (`IncomeService`), срок вылупления (`ThrowService`), VIP,
  праздник сервера. Поля профиля — `store` (чеки, Starter, усиление, остаток праздника, запас ловушек, просмотр Offers).
  Turbo и Mega за монеты продаёт прежний `ShopService`. Ловушки Bubble и Disco — в `DefenseService` (`DefenseRules.Paid`):
  стоят как капкан, запас — `store.traps`, утром не сработавшие возвращаются (`DefenseRules.SettlePaid`).
- **Клиент:** `Controllers/StoreController` — окно, лента, цены, события; `UI/StoreKit` — кирпичики вида, `UI/StoreCards` — что в
  ленте, `UI/StoreOddsPage` — шансы, `UI/StoreTile` — плитка силы справа (компьютер). `SnareFxController` — пузырь и танец,
  `VipController` — золотое имя и [VIP] в чате. При выключенном магазине окно открывает прежний `ShopController`.
- **Проверки:** `check_store.luau` (правила и шансы), `check_store_view.luau` (окно настоящим кодом из экземпляров Lune),
  `scripts/store/preview.py <папка>` — то же окно страницей для браузера и снимки вдвое чётче (`shoot.mjs`): шрифты Roblox вшиты, не
  загрузился шрифт, вылез текст, мало поле или касаются столбцы шансов (все зоны и условия) — ошибка вместо снимков; папка — вне репозитория. `sim_pace.luau <прогонов> магазин` — темп с множителями;
  серверные тесты «D143» (`Tests/StoreTests`). В Studio: DevTools `DevStore <userId> <товар | restricted | allowed>` — поддельный
  чек или пропуск тем же кодом; атрибут `DevStoreUi` — «open coins», «odds», «back», «buy Omega», «scroll 300», «close».
