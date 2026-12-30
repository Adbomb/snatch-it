# Товары магазина за Robux (D143) — таблица для сайта Roblox

**Ничего из этого ещё не создано.** Создаёт владелец на сайте (create.roblox.com → игра → Monetization): 7 пропусков —
раздел Passes, 13 обычных товаров — раздел Developer Products. Значки готовы: `assets/store/site/<ключ>.png`, 512 × 512,
рисунок целиком внутри круга (собирает `scripts/store/site_icons.py`).

После создания номер каждого товара вписать в `src/shared/Config/Store.luau`, поле `id` у того же ключа. Больше номера нигде
не нужны. Пока номер 0 — в игре товара не видно.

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

Цена на сайте и в игре — одна: игра берёт её у Roblox. Поле `robux` в `Config/Store` — справочное, для этой таблицы.

## Порядок включения (владелец)

1. Создать 20 товаров по таблице и вписать номера в `Config/Store`.
2. Поставить `Live = true` там же и опубликовать.
3. Закрыть старые серверы: на них нового магазина и выдачи по чекам нет.
4. Купить одну дешёвую вещь самому (например, ×2 Strength за 8) и посмотреть, что она пришла.
