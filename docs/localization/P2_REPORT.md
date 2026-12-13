# D105 П2 — английский текст игры (2026-12-13)

Итог П2 по требованиям дизайнера (`docs/D105_PLAN.md`, «П2 — требования дизайнера»). Код в `src/` не менялся: замена — П3,
после «ок» владельца на термины и имена. **«Ок» получен 2026-12-13** с правками (раздел «Правки владельца» ниже).

- **Таблица:** `docs/localization/strings_P2.csv` (UTF-8 с BOM, открывается в Excel) — колонки П1 + `ru_fmt` и `en`.
- **Сборка:** `python scripts/localization/build_p2.py` — переводы, термины, проверки (вставки ru = en, имена ≤ 18 знаков).
- **Термины** — в начале скрипта (`TERMS`): поменять там — CSV пересобирается.

## Итог
| Вид | Строк | Что сделано |
|---|---|---|
| player | **672** | английский текст; вставки — `{1}`, `{2}`… под `Translator:FormatByKey`; русский с теми же `{1}` — колонка `ru_fmt` |
| check | 32 | решение п.4: только журнал (ниже) |
| internal | 199 | не переводим: 177 из П1 + 22 строки, которые игрок не видит |

22 строки П1 отнёс к служебным:
- журнал боя `fight.log` (снаряд, залп, «вернули в зону») — 7;
- журнал `DataService` — 3;
- имена шагов выхода игрока (`PlayerSession`) — 8;
- имена групп звука «Показ» — 2;
- причина `LoseCarried` в обучении — 1;
- редкость «Секретный» — 1 (снята D101: реестр её не принимает, показ — через `Rarities.Normalize`).

## 1. Термины
Варианты — в отчёте `reports/2026-12-13_1338_d105_p2_terminy` (по 3 на термин). Выбор владельца — все ★, кроме
Судной ночи (Raid Night); босс 7 — Armored Guard. Словарь — DESIGN.md, D105.


| ru | en |
|---|---|
| Ловибум / Ловибумы | Catchaboom / Catchabooms |
| Судная ночь | Raid Night |
| Бум / Турбо / Мега | Boom / Turbo / Mega |
| Утащить / кража / вор | snatch (только глагол и причастие) / heist, theft / thief |
| Музей | Museum |
| Хранилище | Vault |
| Свалка, Барахолка, Подземка, Пустыня, Ледник | Junkyard, Flea Market, Subway, Desert, Glacier |
| Джунгли, Банк, Вулкан, Космопорт, Замок | Jungle, Bank, Volcano, Spaceport, Castle |
| Боссы 1–5 | Junkyard Dog, Bargain Brute, King Squeak, Snoozy Sphinx, Collector Yeti |
| Боссы 6–10 | Grumpy Gorilla, Armored Guard, Lava Golem, Alien General, Dragon King |
| Подготовка / Безопасная зона | Prep Time / Safe Zone |
| Постамент, витрина / место / экспонат | pedestal / spot / exhibit |
| Устройство взлома / Взлом | lockpick / Break-in |
| Ловушка, Капкан, Лазер, Усиленная дверь, Робот-охранник | Trap, Snap Trap, Laser, Steel Door, Robo-Guard |

## 2. Имена (п.2)
- **Предметы и монстры.** Схема «предмет-зверь» по образцу дизайнера (Шина-черепаха → Tire Tortoise), до 18 знаков.
  Созвучия: Hedgehowl, Sneaky Sneaker, Munch Machine, Bargain Brute, Snoozy Sphinx.
- **Без запрещённых названий:** «Iron Guard» — название реальной фашистской организации, босс 7 — Armored Guard.
- **Без чужих имён:**
  - не берём «Rat King» (злодей «Черепашек»), «Riddler» (Бэтмен), «Sandworm» («Дюна»), «Kong».
  - Mimic — общее слово из сказок, не имя.
- **Настоящие экспонаты музеев** — имена как в музеях мира, подписи «автор, год» (Mona Lisa, The Ninth Wave, Olmec Head…).
  Где полное имя длиннее 18, взято короткое музейное: Winged Victory, Prague Clock, Van Gogh Portrait.
- **Одинаковые ru, разные en:**
  - «Живой сундук-мимик» (Барахолка) → Mimic Chest;
  - «Сундук-мимик» (Подземка, крыса) → Rat Mimic.
- **Описания** у предметов в коде — только подзаголовки «существо Свалки» и подписи «автор, год». Отдельных описаний нет —
  писать нечего. Если нужны смешные описания для карточек — это новое решение в DESIGN.md.

## 4. 32 причины отказа `ItemRegistry` — решение: **все только в журнал**
Проверил все вызовы: игроку эти причины не показываются. Сервисы пишут `if not ItemRegistry.Transition(...)` и
показывают своё сообщение. То, что игрок может исправить (руки заняты, место занято, не твой постамент), сервисы
проверяют раньше реестра своими строками. Ключи и перевод не нужны. В П3 эти строки не трогаем: журнал не переводим.

| n | ru (журнал) | что видит игрок |
|---|---|---|
| 698, 720 | витрина занята / целевая витрина занята | 536 «This pedestal is taken» |
| 703 | свой экспонат не крадут | 645 «This is your own exhibit» |
| 704 | уже несёт предмет | 470 / 648 «Hands full…» |
| 707 | сдать добычу может только вор, который её несёт | 586 «Can't deliver this» |
| 710 | выставить можно только в свой музей | 546 «This isn't your museum» |
| 711, 723 | предмет из чужого хранилища / нет в инвентаре | 535 «This item isn't in your inventory» |
| 714 | убрать можно только в своё хранилище | 623 «This isn't your Vault» |
| 715 | чужой экспонат | 543 «This item isn't on display in your museum» |
| 718 | на витрине нет экспоната | 532 «The pedestal is empty» |
| 719 | экспонат не на витрине | 555 «This exhibit isn't in place right now» |
| 721, 722 | нет экспоната на одной из витрин / своего на постаменте | 554 / 539 «Couldn't swap / replace…» |
| 695, 700, 701 | uid уже есть / нет uid / переход запрещён | сообщение сервиса (610, 529, 533, 535, 537) |
| 696, 697, 699, 702, 705, 706, 708, 709, 712, 713, 716, 717, 724–726 | ошибки кода, данных и защита от обмана | ничего — только журнал |

## 5. Сообщения
- **Тон.** Короткие, одним предложением, на «you», без канцелярита: «Your hands are full — drop the item first (G)»,
  «Snatch failed — try again in {1} s». Два исключения — обучение (446, 449): шаг объясняет действие и результат.
- **Вставки.** 84 строки со вставками — сразу с `{1}`, `{2}`, без склейки. Склейки `..` (7 строк: «Защита: », «Постамент »…)
  собраны в одну строку с `{1}` — в П3 код передаёт параметр.
- **Числа и формы.**
  - «3 дня / 5 дней» (434–436): в en всегда «days» (1 и 0 показываются отдельными строками). В ru — три ключа по форме.
  - `%%` → `%`.
- **Для П3:**
  - `leaderstats` «Доход/сек» → «Income/sec» — имя столбца, меняется вместе с кодом, который его читает;
  - короткие имена боссов в `GameConfig` («Сфинкс», «Горилла») → полные (Snoozy Sphinx, Grumpy Gorilla).

## Правки владельца (2026-12-13)
1. Босс 7: Iron Guard → **Armored Guard**. Iron Guard — название реальной фашистской организации; в репозитории его больше нет.
2. **Snatch** — только глагол или причастие («Snatch», «Snatched», «Snatch failed»). Вместо существительного — heist / theft.
3. «Секретный» → internal: игрок эту редкость не видит.
4. China Puppy → **Porcelain Puppy**.
5. Ski-Ear Hare → **Ski Hare**.
6. Описание игры (Dashboard, вносит владелец), ru без изменений:
   - en: Blast off from a cannon, catch wild monsters and show them off in your museum to earn coins! When Raid Night
     falls, sneak into other players' museums and snatch their best treasures — and defend your own!
   - ru: Взлетай из пушки, лови диких монстров и выставляй их в своём музее, чтобы зарабатывать монеты! А в Судную ночь
     пробирайся в чужие музеи, утаскивай лучшие сокровища — и защищай свои!
7. Словарь терминов — DESIGN.md, строка D105.

Изменённые строки en:

| n | ru | было | стало |
|---|---|---|---|
| 19 | Бронированный охранник | Iron Guard | Armored Guard |
| 98 | Фарфоровая собачка | China Puppy | Porcelain Puppy |
| 184 | Заяц-лыжник | Ski-Ear Hare | Ski Hare |
| 251 | Секретный | Secret | — (internal: редкость Secret снята D101: реестр её не принимает (validRarity), показ — через Normalize) |
| 391 | Подготовка к Судной ночи | Snatch Night Prep | Raid Night Prep |
| 392 | Идёт Судная ночь | Snatch Night is on! | Raid Night is on! |
| 393 | Судная ночь закончилась | Snatch Night is over | Raid Night is over |
| 437 | Кражи разрешены | Snatching is on! | Heist time! |
| 439 | Судная ночь — сегодня | Snatch Night — today | Raid Night — today |
| 440 | Судная ночь — завтра | Snatch Night — tomorrow | Raid Night — tomorrow |
| 441 | до Судной ночи:  | Snatch Night in {1} | Raid Night in {1} |
| 591 | Судная ночь закончилась — кража сорвалась | Snatch Night is over — snatch failed | Raid Night is over — snatch failed |
| 631 | PvP — только в Судную ночь | PvP only during Snatch Night | PvP only during Raid Night |
| 639 | Кража не начата | No snatch in progress | No heist in progress |
| 643 | Красть можно только в Судную ночь | You can snatch only during Snatch Night | You can snatch only during Raid Night |
| 676 | Судная ночь: экспонаты менять нельзя | Snatch Night: exhibits are locked | Raid Night: exhibits are locked |
| 679 | Судная ночь: музей улучшать нельзя | Snatch Night: museum upgrades are closed | Raid Night: museum upgrades are closed |
| 680 | Судная ночь только что закончилась: улучшение откроется через несколько секунд | Snatch Night just ended — upgrades open in a few seconds | Raid Night just ended — upgrades open in a few seconds |
| 684 | Судная ночь | Snatch Night | Raid Night |

## Таблица имён ru → en (263 строк группы item)
Сюда входят боссы, зоны, виды Ловибума, редкости и подписи, а не только предметы.

| n | ru | en | заметка |
|---|---|---|---|
| 1 | Сторожевой пёс | Junkyard Dog |  |
| 2 | Торговец-громила | Bargain Brute |  |
| 3 | Крысиный король | King Squeak |  |
| 4 | Сфинкс-лежебока | Snoozy Sphinx |  |
| 5 | Йети-коллекционер | Collector Yeti |  |
| 6 | Король-дракон | Dragon King |  |
| 7 | Бум | Boom |  |
| 8 | Турбо | Turbo |  |
| 9 | Мега | Mega |  |
| 10 | Свалка | Junkyard |  |
| 11 | Барахолка | Flea Market |  |
| 12 | Подземка | Subway |  |
| 13 | Пустыня | Desert |  |
| 14 | Сфинкс | Snoozy Sphinx | в GameConfig короткое «Сфинкс» → полное имя босса |
| 15 | Ледник | Glacier |  |
| 16 | Джунгли | Jungle |  |
| 17 | Горилла | Grumpy Gorilla | в GameConfig короткое «Горилла» → полное имя босса |
| 18 | Банк | Bank |  |
| 19 | Бронированный охранник | Armored Guard |  |
| 20 | Вулкан | Volcano |  |
| 21 | Лавовый голем | Lava Golem |  |
| 22 | Космопорт | Spaceport |  |
| 23 | Пришелец-генерал | Alien General |  |
| 24 | Замок | Castle |  |
| 25 | существо Свалки | Junkyard creature |  |
| 26 | Шина-черепаха | Tire Tortoise |  |
| 27 | Банка-краб | Can Crab |  |
| 28 | Ведро-ёж | Bucket Hedgehog |  |
| 29 | Чайник-утконос | Kettle Platypus |  |
| 30 | Сапог-такса | Boot Sausage Dog |  |
| 31 | Кастрюля-жаба | Pot Toad |  |
| 32 | Коробка-кот | Box Cat |  |
| 33 | Лампочка-цыплёнок | Bulb Chick |  |
| 34 | Вилка-цапля | Fork Heron |  |
| 35 | Пружина-кузнечик | Spring Hopper |  |
| 36 | Тостер-бульдог | Toaster Bulldog |  |
| 37 | Пылесос-муравьед | Vacuum Anteater |  |
| 38 | Холодильник-медведь | Fridge Bear |  |
| 39 | Стиралка-сова | Washer Owl |  |
| 40 | Кресло-бегемот | Armchair Hippo |  |
| 41 | Ванна-крокодил | Bathtub Croc |  |
| 42 | Утюг-носорог | Iron Rhino |  |
| 43 | Зонт-летучая мышь | Umbrella Bat |  |
| 44 | Торшер-фламинго | Lamp Flamingo |  |
| 45 | Бочка-жук | Barrel Beetle |  |
| 46 | Газонокосилка-баран | Mower Ram |  |
| 47 | Ковш-тираннозавр | Scoop Rex |  |
| 48 | Кран-жираф | Crane Giraffe |  |
| 49 | Пианино-такса | Piano Sausage Dog |  |
| 50 | Бетономешалка-броненосец | Mixer Armadillo |  |
| 51 | Батарея-сороконожка | Radiator Centipede |  |
| 52 | Лодка-утка | Boat Duck |  |
| 53 | Король-енот | Raccoon King |  |
| 54 | Мусорный кит-контейнер | Dumpster Whale |  |
| 55 | Машинка-бульдог | Race Car Bulldog |  |
| 56 | Глиняная свистулька | Clay Whistle |  |
| 57 | Расписной поднос | Painted Tray |  |
| 58 | Матрёшка-великан | Giant Nesting Doll |  |
| 59 | Лошадка-качалка | Rocking Horse |  |
| 60 | Золотой банан | Golden Banana |  |
| 61 | Проклятый телевизор | Cursed TV |  |
| 62 | НЛО в банке | UFO in a Jar |  |
| 63 | Кот в шлеме | Astro Cat |  |
| 64 | Швейная машинка | Sewing Machine |  |
| 65 | Фотоаппарат-гармошка | Bellows Camera |  |
| 66 | Сказочный гриб | Fairy Mushroom |  |
| 67 | Живая кассета | Living Cassette |  |
| 68 | Трофейный бургер | Trophy Burger |  |
| 69 | Кристальный хот-дог | Crystal Hot Dog |  |
| 70 | Робо-утёнок | Robo Duckling |  |
| 71 | Магическая газировка | Magic Soda |  |
| 72 | Монстр-радио | Monster Radio |  |
| 73 | Карманный сейф | Pocket Safe |  |
| 74 | Живой сундук-мимик | Mimic Chest |  |
| 75 | Зеркало-портал | Portal Mirror |  |
| 76 | Всевидящее око | All-Seeing Eye |  |
| 77 | Королевская утка | Royal Duck |  |
| 78 | Цветок-монстр | Monster Flower |  |
| 79 | Мир в бутылке | World in a Bottle |  |
| 80 | Мона Лиза | Mona Lisa | настоящая картина — имя как в музеях |
| 81 | Леонардо да Винчи, 1503–1506 | Leonardo da Vinci, 1503–1506 |  |
| 82 | Золотой микрофон | Golden Mic |  |
| 83 | Автопортрет ван Гога | Van Gogh Portrait | настоящая картина; «Van Gogh Self-Portrait» длиннее 18 |
| 84 | Винсент ван Гог, 1887 | Vincent van Gogh, 1887 |  |
| 85 | Золотой геймпад | Golden Gamepad |  |
| 86 | Золотой трон | Golden Throne |  |
| 87 | Чёрная кошка-идол | Black Cat Idol |  |
| 88 | Кристальный динозавр | Crystal Dino |  |
| 89 | Автомат с призами | Prize Machine |  |
| 90 | Портативный дракон | Pocket Dragon |  |
| 91 | Сердце из неона | Neon Heart |  |
| 92 | Гигантский космический шлем | Giant Space Helmet |  |
| 93 | Тёмная корона хаоса | Dark Chaos Crown |  |
| 94 | Самовар | Samovar |  |
| 95 | Поющий граммофон | Singing Gramophone |  |
| 96 | Снежный шар | Snow Globe |  |
| 97 | Рама-краб | Frame Crab |  |
| 98 | Фарфоровая собачка | Porcelain Puppy |  |
| 99 | Каминные часы | Mantel Clock |  |
| 100 | Граммофон | Gramophone |  |
| 101 | Музыкальная шкатулка | Music Box |  |
| 102 | существо Подземки | Subway creature |  |
| 103 | существо Пустыни | Desert creature |  |
| 104 | существо Ледника | Glacier creature |  |
| 105 | Сырный клин | Cheese Wedge |  |
| 106 | Пицца-крыса | Pizza Rat |  |
| 107 | Билетик-беглец | Runaway Ticket |  |
| 108 | Крыса-рыцарь | Rat Knight |  |
| 109 | Газировка-мутант | Mutant Soda |  |
| 110 | Улитка-метро | Subway Snail |  |
| 111 | Чемодан на ножках | Walking Suitcase |  |
| 112 | Злой будильник | Angry Alarm Clock |  |
| 113 | Кроссовок с жильцом | Sneaky Sneaker |  |
| 114 | Утка-контролёр | Duck Inspector |  |
| 115 | Конус-паникёр | Panic Cone |  |
| 116 | Сырный скейтер | Cheese Skater |  |
| 117 | Автомат-пожиратель | Munch Machine |  |
| 118 | Королевский крысовоз | Royal Rat Train |  |
| 119 | Крыса-качок | Buff Rat |  |
| 120 | Мусорный обжора | Trash Gobbler |  |
| 121 | Крысиный маг | Rat Wizard |  |
| 122 | Сундук-мимик | Rat Mimic |  |
| 123 | Трёхголовая крыса | Three-Headed Rat |  |
| 124 | Турникет-хваталка | Grabby Turnstile |  |
| 125 | Пицца-НЛО | Pizza UFO |  |
| 126 | Рубиновый воришка | Ruby Thief |  |
| 127 | Крысиный трон | Rat Throne |  |
| 128 | Рельсовая сороконожка | Rail Centipede |  |
| 129 | Сырный дракон | Cheese Dragon |  |
| 130 | Золотой крысомех | Golden Rat Mech |  |
| 131 | Подземный осьминог | Tunnel Octopus |  |
| 132 | Кристальная черепаха | Crystal Turtle |  |
| 133 | Часовой голем | Clock Golem |  |
| 134 | Сердце сырного хранилища | Cheese Vault Heart |  |
| 135 | Император трёх хвостов | Three-Tail Emperor |  |
| 136 | Ваза в ящике | Crated Vase |  |
| 137 | Гипсовый бюст | Plaster Bust |  |
| 138 | Рыцарские доспехи | Knight Armor |  |
| 139 | Бронзовый конь | Bronze Horse |  |
| 140 | Кактус-боксёр | Cactus Boxer |  |
| 141 | Фенек-лопоух | Floppy Fennec |  |
| 142 | Перекати-поле-бегун | Tumbleweed Runner |  |
| 143 | Верблюжонок-фляга | Canteen Camel |  |
| 144 | Черепаха-бархан | Dune Turtle |  |
| 145 | Ящерка-зонтик | Umbrella Lizard |  |
| 146 | Арбуз-броненосец | Melon Armadillo |  |
| 147 | Змейка-соломинка | Straw Snake |  |
| 148 | Жук-капелька | Droplet Beetle |  |
| 149 | Сурикат-часовой | Meerkat Lookout |  |
| 150 | Скорпион-лейка | Sprinkler Scorpion |  |
| 151 | Страусёнок-песочник | Sand Chick |  |
| 152 | Верблюд-аквариум | Aquarium Camel |  |
| 153 | Кактусы-акробаты | Cactus Acrobats |  |
| 154 | Песчаный червь-бурильщик | Drill Worm |  |
| 155 | Гриф-вентилятор | Fan Vulture |  |
| 156 | Кобра-фонтан | Fountain Cobra |  |
| 157 | Смерч-озорник | Dust Devil |  |
| 158 | Хамелеон-калейдоскоп | Kaleido Chameleon |  |
| 159 | Фенек-загадочник | Riddle Fennec |  |
| 160 | Рыба-мираж | Mirage Fish |  |
| 161 | Кит-бархан | Dune Whale |  |
| 162 | Черепаха-остров | Island Turtle |  |
| 163 | Жар-страус | Blaze Ostrich |  |
| 164 | Верблюд-туча | Cloud Camel |  |
| 165 | Кристальный скорпион | Crystal Scorpion |  |
| 166 | Кактус-великан | Giant Cactus |  |
| 167 | Антилопа-родник | Spring Antelope |  |
| 168 | Феникс-головоломка | Puzzle Phoenix |  |
| 169 | Царь-смерч | Tornado King |  |
| 170 | Канопа | Canopic Jar |  |
| 171 | Амулет-скарабей | Scarab Amulet |  |
| 172 | Статуэтка кошки Бастет | Bastet Cat Statue |  |
| 173 | Золотой анх | Golden Ankh |  |
| 174 | Бюст Нефертити | Nefertiti Bust |  |
| 175 | Тутмос, ок. 1345 до н. э. | Thutmose, c. 1345 BC |  |
| 176 | Пингвин-жираф | Penguin Giraffe |  |
| 177 | Снежный слизень | Snow Slime |  |
| 178 | Двухголовый песец | Two-Headed Fox |  |
| 179 | Пушистик-циклоп | Fluffy Cyclops |  |
| 180 | Морж-усач | Mustache Walrus |  |
| 181 | Тюлень-гусеница | Seal Caterpillar |  |
| 182 | Сова-ёж | Hedgehowl |  |
| 183 | Краб-льдина | Ice Floe Crab |  |
| 184 | Заяц-лыжник | Ski Hare |  |
| 185 | Снежный червь | Snow Worm |  |
| 186 | Рыба на лапках | Walking Fish |  |
| 187 | Оленёнок-рога | Antler Fawn |  |
| 188 | Мамонтёнок-пружина | Bouncy Mammoth |  |
| 189 | Медведь-гармошка | Accordion Bear |  |
| 190 | Ледяной паук | Ice Spider |  |
| 191 | Нарвал на ножках | Narwhal on Legs |  |
| 192 | Пингвинья пирамида | Penguin Stack |  |
| 193 | Филин-вертушка | Spinny Owl |  |
| 194 | Медуза-ходок | Walking Jelly |  |
| 195 | Морской слон-надувала | Balloon Seal |  |
| 196 | Бобр-зубастик | Toothy Beaver |  |
| 197 | Морж с крылышками | Winged Walrus |  |
| 198 | Сова-тотем | Owl Totem |  |
| 199 | Олень-гнездо | Nest Deer |  |
| 200 | Пингвин-гигант | Giant Penguin |  |
| 201 | Медведь-шар | Ball Bear |  |
| 202 | Кит на ходулях | Stilt Whale |  |
| 203 | Йетёнок-коллекционер | Collector Cub |  |
| 204 | Нарвал-айсберг | Iceberg Narwhal |  |
| 205 | Ледяной змей | Ice Serpent |  |
| 206 | Фигурка викинга | Viking Figure |  |
| 207 | Рунический камень | Rune Stone |  |
| 208 | Ладья викингов | Viking Longship |  |
| 209 | Ледяной лебедь | Ice Swan |  |
| 210 | Девятый вал | The Ninth Wave |  |
| 211 | Иван Айвазовский, 1850 | Ivan Aivazovsky, 1850 |  |
| 212 | Сосуд майя | Maya Vessel |  |
| 213 | Нефритовая маска | Jade Mask |  |
| 214 | Тотем-ягуар | Jaguar Totem |  |
| 215 | Пернатый змей | Feathered Serpent |  |
| 216 | Голова ольмеков | Olmec Head |  |
| 217 | Ольмеки, ок. 1200 до н. э. | Olmec, c. 1200 BC |  |
| 218 | Камень Солнца | Sun Stone |  |
| 219 | Ацтеки, 1502–1521 | Aztec, 1502–1521 |  |
| 220 | Серебряная медаль | Silver Medal |  |
| 221 | Канделябр | Candelabra |  |
| 222 | Шкатулка с самоцветами | Jewel Box |  |
| 223 | Золотой кубок | Golden Cup |  |
| 224 | Коронационное яйцо | Coronation Egg |  |
| 225 | Карл Фаберже, 1897 | Carl Fabergé, 1897 |  |
| 226 | Амфора с меандром | Greek Key Amphora |  |
| 227 | Ионическая колонна | Ionic Column |  |
| 228 | Шлем гоплита | Hoplite Helmet |  |
| 229 | Лира | Lyre |  |
| 230 | Ника Самофракийская | Winged Victory | Ника Самофракийская; полное «Winged Victory of Samothrace» длиннее 18 |
| 231 | Греция, ок. 190 до н. э. | Greece, c. 190 BC |  |
| 232 | Маска Агамемнона | Mask of Agamemnon |  |
| 233 | Микены, ок. 1550 до н. э. | Mycenae, c. 1550 BC |  |
| 234 | Модель Сатурна | Saturn Model |  |
| 235 | Метеорит на подставке | Meteorite on Stand |  |
| 236 | Астролябия | Astrolabe |  |
| 237 | Латунный телескоп | Brass Telescope |  |
| 238 | Пражские куранты | Prague Clock | Пражские куранты; полное «Prague Astronomical Clock» длиннее 18 |
| 239 | Микулаш из Кадани, 1410 | Mikuláš of Kadaň, 1410 |  |
| 240 | Кубок с гербом | Crest Goblet |  |
| 241 | Щит с драконом | Dragon Shield |  |
| 242 | Меч в камне | Sword in the Stone |  |
| 243 | Малый трон | Small Throne |  |
| 244 | Шапка Мономаха | Cap of Monomakh |  |
| 245 | Русь, XIII–XIV века | Rus, 13th–14th c. |  |
| 246 | находка Барахолки | Flea Market find |  |
| 247 | Обычный | Common |  |
| 248 | Редкий | Rare |  |
| 249 | Эпический | Epic |  |
| 250 | Легендарный | Legendary |  |
| 252 | %s поймал Легендарного монстра: %s! | {1} caught a Legendary monster: {2}! |  |
| 253 | На тестовый сервер | To Test Server |  |
| 254 | К дракону | To the Dragon |  |
| 255 | Бой | Fight |  |
| 256 | Победа | Win |  |
| 257 | Выход | Exit |  |
| 258 | вход | entrance |  |
| 259 | галерея | gallery |  |
| 260 | Вход | Entrance |  |
| 261 | Галерея | Gallery |  |
| 262 | УТАЩИ ЭТО! | SNATCH IT! |  |
| 263 | ЧТО-ТО ЕЩЁ… | SOMETHING ELSE… |  |
| 264 | ПОЙМАН! | CAUGHT! |  |
