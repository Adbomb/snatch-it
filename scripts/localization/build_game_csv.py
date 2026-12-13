"""D105 П3: таблица перевода src/localization/Game.csv из docs/localization/strings_P2.csv.

Rojo превращает CSV в LocalizationTable LocalizationService.Game. Колонки: Key, Source (английский), Context, Example,
ru (наш русский текст — ручной перевод, D105). Строки без вставок — без ключа: надпись с AutoLocalize находит перевод
по Source. Строки со вставками — с ключом (KEYS), шаблон {1}, {2}… — для Translator:FormatByKey (Loc.Msg).
Одинаковый en у разных русских строк — одна запись; русский — из RU_PICK или первый.
Служебные строки (internal, check) в таблицу не идут.

После П3 таблица живёт сама: правки — в Game.csv, этот скрипт — для пересборки из P2 до конца этапа D105.
Запуск: python scripts/localization/build_game_csv.py
Зависит только от стандартной библиотеки.
"""

import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "docs", "localization", "strings_P2.csv")
OUT = os.path.join(ROOT, "src", "localization", "Game.csv")

# Ключи строк со вставками: номер строки P2 → ключ. Одинаковый ключ — одна запись (русский — у первой).
KEYS = {
    252: "Rarity.LegendaryCatch",
    303: "Plaque.SpotForExhibit",
    304: "Plaque.SpotCaps",
    305: "Plaque.Spot",
    306: "Plaque.UnlocksAt",
    311: "Catch.ThrowsLeft",
    321: "Defense.OwnedMore",
    326: "Defense.LevelCount",
    327: "Defense.OldLevels",
    328: "Defense.KeptInStock",
    329: "Defense.LockpickName",
    330: "Defense.Owned",
    335: "Defense.CanPlaceHere",
    342: "Gym.DumbbellOf",
    343: "Gym.LevelName",
    346: "Gym.LevelUp",
    348: "Inventory.InMuseumSpot",
    353: "Inventory.ToSpot",
    355: "Income.PerSec",
    356: "Inventory.Spot",
    358: "Inventory.NameIncome",
    364: "Inventory.MoveWhere",
    365: "Inventory.PlaceWhere",
    370: "Inventory.LevelDash",
    373: "Inventory.WhatGoesHere",
    380: "Upgrade.Level",
    381: "Upgrade.SpotsOf",
    388: "Upgrade.SpotsOf",
    382: "Upgrade.Defense",
    383: "Upgrade.BalconyFrom",
    385: "Upgrade.AllOpen",
    387: "Upgrade.SpotsSame",
    389: "Upgrade.AllOpenMax",
    397: "Upgrade.LevelUp",
    399: "Upgrade.UpToDevices",
    411: "Shop.LegendaryX",
    418: "Shop.PriceFor",
    424: "Throw.RangeBonus",
    425: "Throw.PerSecShort",
    442: "Tutorial.StepOf",
    443: "Tutorial.StepOf",
    454: "Throw.OneOf",
    457: "Announce.BossCaught",
    458: "Announce.ZoneBoss",
    462: "Battle.BossWon",
    465: "Battle.BossBusy",
    480: "Battle.BossWoke",
    489: "Catch.BossBusy",
    490: "Catch.OnAlert",
    493: "Catch.NeedLevel",
    502: "Defense.NeedLockpick",
    508: "Defense.Placed",
    510: "Defense.Bought",
    511: "Defense.BoughtLockpick",
    514: "Defense.TrapCaught",
    515: "Defense.LaserAlarm",
    519: "Gym.NotYoursTrain",
    520: "Gym.NotYours",
    524: "Gym.NeedCoins",
    525: "Gym.Upgraded",
    531: "Inventory.Sent",
    538: "Museum.Displayed",
    551: "Museum.Displayed",
    540: "Museum.Replaced",
    542: "Inventory.Sold",
    545: "Museum.Pedestal",
    557: "Museum.Pedestal",
    553: "Museum.Moved",
    556: "Museum.Swapped",
    558: "Upgrade.NeedCoins",
    559: "Upgrade.Done",
    565: "Session.YourPlot",
    577: "Shop.Bought",
    578: "Theft.BackOnPedestal",
    584: "Theft.GotIt",
    585: "Theft.ThiefTook",
    589: "Theft.Snatched",
    590: "Theft.Robbed",
    644: "Theft.RetryIn",
    652: "Catch.MaxOfKind",
    663: "Defense.NoRoom",
    664: "Defense.WrongLevel",
}

# Строки, помеченные «со вставками» только из-за склейки: в таблицу — простой строкой (Source → ru).
PLAIN = {417, 419, 420}

# Заменены записями EXTRA (до Судной ночи — три формы «день / дня / дней», ключ выбирает Loc по числу).
SKIP = {434, 435, 436, 441}

# Свои записи: (ключ, Source, ru).
EXTRA = [
    ("Caps", "{1}", "{1}"),  # Loc.Caps: перевод вставки, потом заглавные (TextCase.Upper)
    # П3: строки в одинарных кавычках, которых не было в выгрузке П1 (английский — мой, по словарю D105)
    ("Item.RarityTag", '<font color="#{1}">{2}</font>', '<font color="#{1}">{2}</font>'),
    ("Item.RarityIncome", '{1} · <font color="#{2}">+{3}/sec</font>', '{1} · <font color="#{2}">+{3}/сек</font>'),
    ("Catch.InfoLine", '{1}   ·   chance <font color="{2}">{3} %</font>   ·   {4}',
     '{1}   ·   шанс <font color="{2}">{3} %</font>   ·   {4}'),
    ("Defense.PlacedInHall", ' · <font color="#60E87A">placed in the hall</font>', ' · <font color="#60E87A">стоит в зале</font>'),
    ("Defense.PlacedAt", ' · <font color="#60E87A">placed: {1}</font>', ' · <font color="#60E87A">стоит: {1}</font>'),
    ("Defense.OldCount", ' · <font color="#{1}">older levels: {2}</font>', ' · <font color="#{1}">прежних уровней: {2}</font>'),
    ("Defense.Counter", 'Museum Lv. {1} · devices: <font color="{2}">{3}/{4}</font>',
     'Музей ур. {1} · устройств: <font color="{2}">{3}/{4}</font>'),
    ("Inventory.StatsCompact",
     'Items: <font color="{1}">{2}</font>  Spots: <font color="{3}">{4}/{5}</font>  <font color="#60E87A">+{6}/sec</font>',
     'Предметов: <font color="{1}">{2}</font>  Мест: <font color="{3}">{4}/{5}</font>  <font color="#60E87A">+{6}/сек</font>'),
    ("Inventory.Stats",
     'Items: <font color="{1}">{2}</font>   Pedestals: <font color="{3}">{4}/{5}</font>   '
     'Income: <font color="#60E87A">+{6}/sec</font>',
     'Предметов: <font color="{1}">{2}</font>   Постаменты: <font color="{3}">{4}/{5}</font>   '
     'Доход: <font color="#60E87A">+{6}/сек</font>'),
    ("Shop.FreeForAll", '<font color="#60E87A">Free</font> — for everyone, unlimited',
     '<font color="#60E87A">Бесплатно</font> — у всех, без счёта'),
    ("Shop.PriceForColored", 'Price: <font color="{1}">{2}</font> for ×{3}', 'Цена: <font color="{1}">{2}</font> за {3} шт.'),
    ("Shop.LevelBossShort", 'Level <font color="{1}">{2} — {3}</font>: boss “{4}” only',
     'Уровень <font color="{1}">{2} — {3}</font>: только босс «{4}»'),
    ("Shop.LevelBossLong", 'Level <font color="{1}">{2} — {3}</font>: catches only {4}\'s creatures',
     'Уровень <font color="{1}">{2} — {3}</font>: Ловибумы ловят только существ босса «{4}»'),
    ("Shop.Have", 'Have: <font color="{1}">{2}</font>', 'Есть: <font color="{1}">{2}</font>'),
    ("Shop.YouHave", 'You have: <font color="#60E87A">{1}</font>', 'У вас: <font color="#60E87A">{1}</font>'),
    ("Upgrade.SpotsMore", 'Spots: {1} <font color="{2}">(+{3})</font>', 'Мест: {1} <font color="{2}">(+{3})</font>'),
    ("Upgrade.DefenseMore", 'Defense: {1} <font color="{2}">(+{3})</font>', 'Защита: {1} <font color="{2}">(+{3})</font>'),
    ("Upgrade.BalconyOpens", '<font color="{1}">Balcony opens</font>', '<font color="{1}">Откроется балкон</font>'),
    ("Upgrade.SpotsTo", 'Spots: {1} <font color="{2}">→ {3}</font>', 'Места: {1} <font color="{2}">→ {3}</font>'),
    ("Upgrade.MaxLevel", '<font color="{1}">Museum at max level</font>', '<font color="{1}">Музей максимального уровня</font>'),
    ("Upgrade.PriceLine", 'Level {1} — <font color="{2}">{3}</font>', 'Уровень {1} — <font color="{2}">{3}</font>'),
    ("Upgrade.OpensIn", '<font color="{1}">{2}</font> · opens in {3}', '<font color="{1}">{2}</font> · откроется через {3}'),
    ("Upgrade.Short", 'Need <font color="{1}">{2}</font> more · you have {3}',
     'Не хватает <font color="{1}">{2}</font> · у вас {3}'),
    ("Upgrade.Enough", 'You have: <font color="{1}">{2}</font> — enough', 'У вас: <font color="{1}">{2}</font> — хватает'),
    ("Time.DoomIn.One", "Raid Night in {1} days", "до Судной ночи: {1} день"),
    ("Time.DoomIn.Few", "Raid Night in {1} days", "до Судной ночи: {1} дня"),
    ("Time.DoomIn.Many", "Raid Night in {1} days", "до Судной ночи: {1} дней"),
]

# Поправки ключей из П2 после проверки кадров (ключ → (en, ru)); П5, дизайнер 2026-12-13.
KEY_FIX = {
    "Shop.LegendaryX": ("Legendary odds ×{1}", "шанс легендарного ×{1}"),
}

# Поправки текста (номер → (en, ru)): куски, что склеиваются в коде, — без пробелов и разделителей по краям.
FIX = {
    421: ("soon", "скоро"),
    422: ("Catchabooms of this level — soon", "Ловибумы этого уровня — скоро"),
    # причина возврата — служебная (журнал, русская): игроку без неё
    597: ("The loot went back to its owner", "Добыча вернулась владельцу"),
}

# Одинаковый en у разных русских строк: какой русский взять.
RU_PICK = {
    "Upgrade": "Улучшить",
    "Snoozy Sphinx": "Сфинкс-лежебока",
    "This pedestal is taken": "Этот постамент уже занят",
}


# Названия зон собирает код: биом + ступень («Junkyard II», GameConfig.Zones). В выгрузке П1 их нет или они служебные
# («Свалка I» — только в CanyonThemes), поэтому строки «биом + ступень» добавляются по переводу биома для всех биомов
# и ступеней из GameConfig (новый биом — сам попадёт в таблицу).
GAME_CONFIG = os.path.join(ROOT, "src", "shared", "Config", "GameConfig.luau")


def zone_names(plain):
    code = open(GAME_CONFIG, encoding="utf-8").read()
    block = re.search(r"^GameConfig\.Biomes = \{(.*?)^\}", code, re.S | re.M)
    stages = re.search(r"^GameConfig\.StageNames = \{([^}]*)\}", code, re.M)
    if not block or not stages:
        raise SystemExit("GameConfig: не найдены Biomes или StageNames")
    biomes = re.findall(r'^\t\tname = "([^"]+)",', block.group(1), re.M)
    out = []
    for biome in biomes:
        if biome not in plain:
            raise SystemExit(f"нет перевода биома «{biome}»")
        for stage in re.findall(r'"([^"]+)"', stages.group(1)):
            out.append((f"{biome} {stage}", f"{plain[biome]} {stage}"))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [r for r in csv.DictReader(open(SRC, encoding="utf-8-sig")) if r["kind"] == "player"]
    keyed, plain = {}, {}
    order = []
    for r in rows:
        n = int(r["n"])
        if n in SKIP:
            continue
        en, ru = FIX.get(n, (r["en"], r["ru_fmt"] or r["ru"]))
        if r["params"] and n not in PLAIN and n not in FIX:
            key = KEYS.get(n)
            if not key:
                print(f"нет ключа у строки со вставками n={n}: {r['en']}")
                continue
            if key not in keyed:
                keyed[key] = KEY_FIX.get(key, (en, r["ru_fmt"]))
                order.append(("k", key))
            continue
        if en not in plain:
            plain[en] = RU_PICK.get(en, ru)
            order.append(("p", en))
    for key, source, ru in EXTRA:
        keyed[key] = (source, ru)
        order.append(("k", key))
    for en, ru in zone_names(plain):
        if en not in plain:
            plain[en] = ru
            order.append(("p", en))
        elif plain[en] != ru:
            raise SystemExit(f"зона «{en}»: в П2 «{plain[en]}», по биому «{ru}»")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Key", "Source", "Context", "Example", "ru"])
        for kind, k in order:
            if kind == "k":
                source, ru = keyed[k]
                w.writerow([k, source, "", "", ru])
            else:
                w.writerow(["", k, "", "", plain[k]])
    print(f"Game.csv: {len(keyed)} ключей, {len(plain)} строк без ключа")


if __name__ == "__main__":
    main()
