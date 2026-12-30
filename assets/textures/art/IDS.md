# Загруженные карты SurfaceAppearance (босс 1, D40)

Загружены через Studio MCP `upload_image` из этой папки. Шероховатость у всех общая: 120633114716941 (константа 0.5).
Меши загружены импортом FBX владельцем 2026-11-02 (`assets/models/Art_Boss1_MuseumOfWonders.fbx`, `Boss1_Dog.fbx`;
MeshId — `assets/models/Boss1_meshids.json`, в игре — `Config/ItemModels`, `Config/BossModels`). Карты в игре —
шаблоны `src/server/Looks` (`scripts/make_looks.py`).

| Предмет (id) | Редкость | color | normal | mesh |
|---|---|---|---|---|
| Moai | Common | 105253304964317 | 120032926441846 | 103135057319657 |
| EgyptianCat | Common | 94947747747723 | 95772578879363 | 77547660556391 |
| AnubisStatue | Common | 137440016885164 | 121294058519368 | 72471382385582 |
| TerracottaWarrior | Common | 114796888736421 | 122260531476182 | 77073529408916 |
| MiniStonehenge | Common | 80149207675845 | 73650756357876 | 99952358954292 |
| TriceratopsSkull | Common | 133225519991661 | 127260356018558 | 81000202521326 |
| EgyptianSarcophagus | Common | 128131075096087 | 77861039156361 | 72167735231107 |
| GladiatorHelmet | Common | 88385745895259 | 73391772408638 | 116895933236713 |
| Sunflowers | Rare | 131105502255082 | 92755479414938 | 128458988572967 |
| GreatWave | Rare | 80731527570741 | 126741554085708 | 101238889976695 |
| PearlEarring | Rare | 136037848067182 | 114861412054144 | 140488510279558 |
| TheScream | Rare | 80503607696065 | 117083610159219 | 94029497308524 |
| GreatSphinx | Rare | 134797811982324 | 84154981701716 | 94641147537472 |
| NefertitiBust | Rare | 95805399568175 | 84332980255120 | 114408460945483 |
| GizaPyramids | Rare | 133525199780651 | 133504341060199 | 121300305001766 |
| Colosseum | Rare | 76009389052440 | 90605462607478 | 130691704356145 |
| StarryNight | Epic | 73838980548932 | 101463536355680 | 108672604205460 |
| StatueOfLiberty | Epic | 112148975514927 | 93478835262330 | 89914358189856 |
| TRexSkeleton | Epic | 99458752211442 | 134574151071110 | 118278022347551 |
| TutMask | Epic | 85785727862394 | 132482211480983 | 76920497781136 |
| Boss1_Dog: голова (Head, Jaw, Eyelid, Ear) | босс | 114075578064919 | 72281207474806 |
| Boss1_Dog: тело (Torso, Tail, лапы) | босс | 94835517459826 | 94675390063511 |

Меши частей пса: BLowerL 137250136190249, BLowerR 124331422196767, BUpperL 104633290669632, BUpperR 125922436330102, EarL 106455314556039, EarR 139039230448770, EyelidL 90682315510664, EyelidR 102060066850738, FLowerL 119589483306303, FLowerR 103144601510934, FUpperL 89740211608879, FUpperR 76645415165349, Head 132977355807397, Jaw 85791501528323, Tail 106766032217885, Torso 103252526545154.

# Босс 2 «Торговец-громила» и «Музей безумных находок» (D42)

**Аккаунт владельца заблокирован Roblox 2026-11-02** (сначала на 7 дней, по словам владельца 2026-11-03 — бессрочно) (`docs/RECOVERY_STATUS.md`). Всё ниже загружено этим
аккаунтом до бана. При переносе на другой аккаунт или после бана карты загрузить заново из этой папки — только
после проверки каждой картинки на наготу.

| Что | color | normal |
|---|---|---|
| Boss2_Trader: голова (Head, Jaw) | 111835541987471 | 95234991557771 |
| Boss2_Trader: туловище (Torso, Sack) | 88982407819751 | 111891368383392 |
| Boss2_Trader: руки и ноги | 126025887496516 | 71574604601669 |

Шероховатость — общая 120633114716941. Меши босса 2 и предметов не загружались (импорт FBX — владелец):
`assets/models/Boss2_Trader.fbx` (12 частей), `assets/models/Art_Boss2_MadFinds.fbx` (30 предметов).
Карты 30 предметов (`<id>_{color,normal}.png`) в Roblox не загружены: две пачки загрузки 2026-11-02 оборвались
таймаутом, и какие ID успели появиться, неизвестно — считать незагруженными. Шаблоны карт торговца —
`src/server/Looks/Boss2_{Head,Body,Limbs}.model.json` (2026-11-03). После загрузки карт предметов их ID —
в `Boss2_maps.json` рядом и `scripts/bind_maps.py` (порядок — `docs/IMPORT_LEVEL2.md`).

**Запрещены навсегда** (Roblox: «sexual content», бан аккаунта): 115188607358965 — карта «Сотворения Адама»,
91016959329136 — карта «Рождения Венеры». Обе картины исключены из проекта.

## Босс 4 «Сфинкс-лежебока» (модель v2, D39)

Загружены через Studio MCP `upload_image` по одной 2026-11-12, после просмотра каждой карты (развёртки из цветных
блоков, без изображений). Меши загружены 2026-11-13 через Open Cloud (`assets/models/Boss4_Sphinx_game.fbx`,
7 916 треугольников) — модель-источник 99439807545957, 27 MeshId частей — `assets/models/Boss4_meshids.json`
и `Config/BossModels` (`SPHINX_MESHES`).

| Группа частей | color | normal |
|---|---|---|
| Head (голова, челюсть, веки, брови, уши, платок) | 70978354612891 | 100113950885464 |
| Body (туловище, хвост, кисть) | 137503317136619 | 130409217850998 |
| Limbs (лапы) | 79180327028035 | 130003429663958 |

## Босс 4 — 30 существ коллекции (D57, D58)

Загружены через Studio MCP `upload_image` 2026-11-13 пачками после просмотра каждой из 60 карт (развёртки цветных
блоков и кольца D39, карты нормалей — ровный фон с контурами; без изображений, текста и фигур). ID — в
`assets/textures/art/boss4/Boss4_maps.json` (`{id: {color, normal}}`), привязаны `scripts/bind_maps.py` (Config/ItemModels)
и `scripts/make_looks.py` (Server/Looks). №20 — карты `FennecRiddler_v2_*` (id в игре `FennecRiddler`), №20 и №21 —
после выноса точки «?» и марева в свои части (D58). Меши частей загружены 2026-11-13 через Open Cloud
(`assets/models/Boss4Creatures_all.fbx`, 218 частей) — модель-источник 133682008797203, MeshId частей —
`assets/models/Boss4_meshids.json` и `Config/ItemModels` (`CREATURE_MESHES`).

## 2026-11-14 — босс 2, Крысиный король и коллекции боссов 2–3 загружены (просьба владельца «добавь второго босса и все модельки, которые мы не добавляли»)

Нынешним аккаунтом (создатель места), после просмотра каждой карты: листы `assets/concepts/map_fixes_2026-11-14/10_boss2_maps_checked.jpg`
и `11_boss3_creature_maps_checked.jpg`. Наготы, романтики и людей нет; две картины коллекции босса 2 (Мона Лиза,
автопортрет Ван Гога, утверждены в D42) — одетые портреты. Карты нормалей — ровный сиреневый фон.

| Что | Где ID | Сколько |
|---|---|---|
| Карты 30 предметов босса 2 | `assets/textures/art/Boss2_maps.json` | 60 |
| Карты Крысиного короля (Head, Body, Limbs) | `assets/textures/art/Boss3_maps.json`, `Config/BossModels[3]` | 6 |
| Карты 30 существ босса 3 | `assets/textures/art/Boss3Creatures_maps.json` | 60 |
| Меши торговца — модель 134330107033271 (`Boss2_Trader.fbx`) | `assets/models/Boss2_meshids.json`, `TRADER_MESHES` | 12 |
| Меши 30 предметов босса 2 — модель 106186140879448 (`Art_Boss2_MadFinds.fbx`) | `assets/models/Boss2_meshids.json`, `MESHES` | 30 |
| Меши Крысиного короля — модель 113666622053915 (`Boss3_RatKing.fbx`) | `assets/models/Boss3_meshids.json`, `RATKING_MESHES` | 21 |
| Меши существ босса 3 — модель 106620490195736 (`Boss3Creatures_all.fbx`, собран `scripts/blender/pack_boss3_fbx.py`) | `assets/models/Boss3Creatures_meshids.json`, `CREATURE_MESHES` | 291 (263 видимых частей; скрытые подставки не привязаны) |

Карты торговца, загруженные до бана (таблица выше), открываются и нынешним аккаунтом (проверено 2026-11-14 загрузкой
в ImageLabel) — не перезагружались. Все четыре модели прошли модерацию (Approved). Встроенных картинок в FBX нет.

## 2026-12-27 — новый Сторожевой пёс (D142 п. 6, разрешение владельца в промпте 2026-12-27)

Модель `assets/models/Boss1Dog2.fbx` — Open Cloud, модель-источник 126298161938459 (модерация Approved), 18 частей:
`assets/models/Boss1Dog2_meshids.json`, `BossModels[101]`. Карты 1024² (`assets/textures/art/Boss1Dog2/`, цвет, рельеф,
свечение для Head, Body, Limbs — 9 штук): номера — `assets/textures/art/Boss1Dog2_maps.json`, шаблоны `Looks/Boss101_*`.

## 2026-12-30 — новый Барахольщик (D142 п. 15, разрешение владельца в промпте 2026-12-30: одна загрузка)

Модель `assets/models/Boss2Brute2.fbx` — Open Cloud, модель-источник 115837537923764 (модерация Approved), 36 частей:
`assets/models/Boss2Brute2_meshids.json`, `BossModels[102]`. Карты (`assets/textures/art/Boss2Brute2/`, цвет и рельеф для Head,
Body, Pack, Limbs, свечение — только Head и Pack, всего 10 штук): номера — `assets/textures/art/Boss2Brute2_maps.json`, шаблоны
`Looks/Boss102_*`. Цвет перед загрузкой осветлён на 15–20 % (`LIFT` в `brute2_export.py`) — по примерке в зоне 2.

## 2026-12-30 — новый Сфинкс (D142 п. 17, разрешение владельца 2026-12-30: одна загрузка, 13 файлов)

Модель `assets/models/Boss4Sphinx2.fbx` — Open Cloud, модель-источник 122669852271935 (модерация Approved), 36 частей:
`assets/models/Boss4Sphinx2_meshids.json`, `BossModels[104]`. Карты (`assets/textures/art/Boss4Sphinx2/`, цвет, рельеф и свечение для Head,
Body, Wings, Limbs — 12 штук): номера — `assets/textures/art/Boss4Sphinx2_maps.json`, шаблоны `Looks/Boss104_*`. Цвет перед загрузкой
осветлён (`LIFT = 1,35` в `sphinx2_export.py`) — по примерке в зоне 4 и у музеев.

## 2026-12-30 — новый Крысиный король (D142 п. 18, разрешение владельца 2026-12-30: одна загрузка, 12 файлов)

Модель `assets/models/Boss3RatKing2.fbx` — Open Cloud, модель-источник 82600136694211 (модерация Approved), 36 частей:
`assets/models/Boss3RatKing2_meshids.json`, `BossModels[103]`. Карты (`assets/textures/art/Boss3RatKing2/`, цвет и свечение для Head,
Body, Cloth, Limbs, рельеф — кроме Cloth: там он пустой, — 11 штук): номера — `assets/textures/art/Boss3RatKing2_maps.json`, шаблоны
`Looks/Boss103_*`. Цвет перед загрузкой осветлён в 1,35 раза (`ratking2_export.py lift`).

## 2026-12-30 — новый Йети (D142 п. 18, разрешение владельца 2026-12-30: одна загрузка, 8 файлов)

Модель `assets/models/Boss5Yeti2.fbx` — Open Cloud, модель-источник 140302102252400 (модерация Approved), 31 часть:
`assets/models/Boss5Yeti2_meshids.json`, `BossModels[105]`. Карты (`assets/textures/art/Boss5Yeti2/`, цвет для Head, Torso, Limbs, Arms,
свечение — кроме Limbs, рельефа нет: он ровный, — 7 штук): номера — `assets/textures/art/Boss5Yeti2_maps.json`, шаблоны `Looks/Boss105_*`.
Цвет перед загрузкой осветлён в 1,15 раза (`yeti2_export.py lift`) — по примерке в зоне 5 и у музеев.

## 2026-12-30 — новый Дракон (D142 п. 18, разрешение владельца 2026-12-30: одна загрузка, 13 файлов)

Модель `assets/models/Boss10Dragon2.fbx` — Open Cloud, модель-источник 115716176482870 (модерация Approved), 36 частей с мягкой кожей:
`assets/models/Boss10Dragon2_meshids.json`, `BossModels[110]`. Карты (`assets/textures/art/Boss10Dragon2/`, цвет, рельеф и свечение для
Head, Body, Wings, Limbs — 12 штук): номера — `assets/textures/art/Boss10Dragon2_maps.json`, шаблоны `Looks/Boss110_*`. Цвет перед
загрузкой осветлён в 1,2 раза (`dragon2_export.py lift`) — по примерке днём и в грозу.
