# Товары магазина за Robux (D143) — таблица для сайта Roblox

**Все 20 созданы на сайте 2026-12-31, сняты с продажи** (7 пропусков — раздел Passes, 13 обычных товаров — Developer Products;
Listed и Managed pricing выключены). Номера — в `src/shared/Config/Store.luau`, поле `id`, больше нигде в игре не нужны; копия для
скрипта — `assets/store/products.json`. Значки — `assets/store/site/<ключ>.png`, 512 × 512, рисунок целиком внутри круга (собирает
`scripts/store/site_icons.py`); модерацию прошли все.

## Пропуска (Passes) — навсегда

| Ключ | Имя | Описание | Robux | Картинка |
|---|---|---|---|---|
| `Strength2` | ×2 Strength | Forever: training and landings give twice the strength. The biggest Strength pass you own is the one that works. | 8 | `Strength2.png` |
| `Strength4` | ×4 Strength | Forever: training and landings give 4 times the strength. The biggest Strength pass you own is the one that works. | 24 | `Strength4.png` |
| `Strength8` | ×8 Strength | Forever: training and landings give 8 times the strength. The biggest Strength pass you own is the one that works. | 99 | `Strength8.png` |
| `Strength16` | ×16 Strength | Forever: training and landings give 16 times the strength. The biggest Strength pass you own is the one that works. | 499 | `Strength16.png` |
| `Money2` | ×2 Money | Forever: your museum and your roof earn twice as much money. | 349 | `Money2.png` |
| `FastHatch` | Fast Hatch | Forever: every monster you catch hatches in half the time. | 149 | `FastHatch.png` |
| `VIP` | VIP | Forever: golden name, golden museum sign, golden flight trail and a [VIP] tag in chat. Looks only. | 199 | `VIP.png` |

## Обычные товары (Developer Products)

| Ключ | Имя | Описание | Robux | Картинка |
|---|---|---|---|---|
| `Omega` | Omega ×3 | 3 Omega Catchabooms: +50 m of flight and the best of 5 rolls. The catch is random — see the exact odds in the Shop before you buy. | 99 | `Omega.png` |
| `Crate` | Big Crate | 10 Turbo and 10 Mega Catchabooms. The catch is random — see the exact odds in the Shop before you buy. | 79 | `Crate.png` |
| `Bubble` | Bubble Trap ×5 | 5 Bubble Traps for your museum: a thief floats in a bubble for 5 seconds. A trap is used up only when it catches a thief. | 59 | `Bubble.png` |
| `Disco` | Disco Trap ×5 | 5 Disco Traps for your museum: a thief has to dance for 5 seconds. A trap is used up only when it catches a thief. | 59 | `Disco.png` |
| `Handful` | Handful of Coins | Coins right away. The further your strength takes you, the more you get — the Shop shows the exact amount. | 49 | `Handful.png` |
| `Bag` | Bag of Coins | 3 times more coins than a Handful. The further your strength takes you, the more you get — the Shop shows the exact amount. | 129 | `Bag.png` |
| `Chest` | Chest of Coins | 9 times more coins than a Handful. The further your strength takes you, the more you get — the Shop shows the exact amount. | 299 | `Chest.png` |
| `Boost` | Money Boost | ×2 Money for 30 minutes. The time runs only while you play. | 59 | `Boost.png` |
| `Starter` | Starter Pack | Bag of Coins, 5 Bubble Traps and a 30 minute Money Boost. Once per player. | 99 | `Starter.png` |
| `Party` | Money Party | ×2 Money for everyone on your server for 15 minutes. | 149 | `Party.png` |
| `Weekend1` | Weekend Deal: Coins | Chest of Coins and Bag of Coins. | 299 | `Weekend1.png` |
| `Weekend2` | Weekend Deal: Traps | 5 Bubble Traps, 5 Disco Traps and a Bag of Coins. | 149 | `Weekend2.png` |
| `Weekend3` | Weekend Deal: Party | 2 Money Parties and a Bag of Coins. | 299 | `Weekend3.png` |

Цена на сайте и в игре — одна: игра берёт её у Roblox. Поле `robux` в `Config/Store` — справочное, для этой таблицы. Пока товар
снят с продажи, цены у него на сайте нет («Offsale»): Roblox её не хранит, она ставится вместе с продажей.

## Как товары созданы и как выставить их на продажу

Товары созданы руками на сайте, без ключа. Ключ Open Cloud Claude сам взять не может: во встроенном браузере приложения кнопка Copy
сайта не пишет в буфер, а ответ инструмента после нажатия приносит в переписку новый текст страницы — ключ был бы виден
(проверено 2026-12-31 на номере игры, ключ не создавался).

**Выставить на продажу — только по слову владельца «Включай магазин».** Любой из двух способов:
- **Руками на сайте** (Claude, во встроенном браузере): Monetization → Passes или Developer Products → товар → продажа и цена из
  таблицы. Managed pricing и Free trials не включать.
- **Скриптом** `python scripts/store/site_products.py sale --send` — если владелец сам создаст ключ: create.roblox.com → Open Cloud →
  API Keys, имя `snatch-it-store`, игра только Snatch It, права `game-pass` и `developer-product` (read и write), срок самый короткий;
  сохранить одной строкой в `C:\Users\uzhgb\roblox-key.txt`. Ключ — как пароль: в чат и в репозиторий его не класть; после
  работы удалить ключ на сайте и файл.

Новый товар руками: форма обычного товара сразу включает **Item for sale** и **Managed pricing** — оба выключить до Save; форма
пропуска ни цены, ни продажи не спрашивает. Номер — в списке раздела, вписать в `products.json` и `site_products.py write`.

## Важно

- **Listed не включать** (Monetization → Shop): такие товары Roblox продаёт и вне игры, а Starter Pack (один раз) и наборы выходных
  продаются только в своё время.
- На продажу — только вместе с `Live = true`: иначе пропуск можно купить на странице игры раньше, чем игра умеет его выдать.

## Порядок включения (владелец)

1. ~~Создать 20 товаров, номера вписать в `Config/Store`.~~ Сделано 2026-12-31.
2. По слову «Включай магазин»: выставить на продажу, `Live = true`, тесты, публикация (Alt+P нажимает владелец).
3. Закрыть старые серверы: на них нового магазина и выдачи по чекам нет.
4. Купить на пробу **обычный товар** — `Handful of Coins` за 49, самый дешёвый: монеты приходят сразу. Пропуск на пробу не купить:
   создатель игры и так считается владельцем всех её пропусков (ниже).

## Создатель игры владеет всеми пропусками

`UserOwnsGamePassAsync` отвечает создателю «да» на все 7, хотя он их не покупал и они сняты с продажи (проверено 2026-12-31 в Studio).
Пропуска действуют и при `Live = false`, поэтому с первой публикации с номерами у владельца в игре сразу сила ×16, деньги ×2,
вылупление вдвое быстрее и VIP. В Studio под его аккаунтом — то же самое, это сбивает честные прогоны. Других игроков не касается.
