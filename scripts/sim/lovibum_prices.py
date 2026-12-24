"""АРХИВ: не запускается и цен игры не описывает — прежних существ в Config/Items нет (D113), цен Бума по уровням в
Config/Catch — тоже (D121: Бум бесплатный, Турбо и Мега — по зоне силы). Нынешние цены — D122, их сверяет
scripts/lune/check_catch.luau.

Цены Ловибумов (D55, D56): цены боссов 1–3 владелец утвердил 2026-11-09, боссов 4–10 — 2026-11-11 (D56, из
согласованной модели экономики на 84 ч). Этот файл показывает утверждённые цены рядом с доходами и сверяет конфиг.

Модель (вывод — таблица Markdown):
  • доход существа — Config/Items (income) для боссов 1–3; 4–10 — утверждённое правило D56: среднее босса 3 × 3.2 за
    уровень (Common, Rare, Epic), Legendary = 3 × Epic, Secret = 3 × Legendary (Progression.CreatureIncome);
  • средний слот — шансы редкостей Progression.BossLoot; витрин — max(6, 2 × уровень) (GameConfig.Museum);
  • «новичок уровня» — только дошёл до босса L: витрины из существ уровня L − 1 (на боссе 1 — одно учебное Common);
    «прокачанный» — витрины из существ уровня L;
  • цены Бума — утверждённые (APPROVED: 1–3 продаются; UPCOMING: 4–10 утверждены D56, не продаются, пока нет боссов);
    Турбо = 2 Бума, Мега = 3 Бума (бонусы к шансу ×1 / ×1.5 / ×2 — D55);
  • стоимость поимки — цена / (0.7 попаданий × шанс), шансы D55.

  python scripts/sim/lovibum_prices.py           — таблица
  python scripts/sim/lovibum_prices.py --check   — сверить Config/Catch с трассой 40 зон (D76, D86): Boom — 40 цен,
      ступень I биома N — утверждённая цена N (APPROVED, UPCOMING); ступени II–IV Свалки–Джунглей — поровну в
      логарифме до следующего биома, Банка–Замка — по равному времени (economy84/d75_40_eq2_income_k.json, «boom»);
      всё округлено до 3 значащих цифр и растёт; KindPrice — Турбо = 2 Бума, Мега = 3 Бума; в продаже Levels = 12
      (зоны карты, D86)
"""

import json
import math
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ITEMS = ROOT / "src" / "shared" / "Config" / "Items.luau"
CATCH = ROOT / "src" / "shared" / "Config" / "Catch.luau"
R = ["Common", "Rare", "Epic", "Legendary", "Secret"]
BASE = {"Common": 0.6, "Rare": 0.35, "Epic": 0.3, "Legendary": 0.14, "Secret": 0.06}
BONUS = {"Boom": 1, "Turbo": 1.5, "Mega": 2}
PRICE_MULT = {"Boom": 1, "Turbo": 2, "Mega": 3}
HIT = 0.7
TIERS = [
    (1, 3, {"Common": 70, "Rare": 25, "Epic": 5, "Legendary": 0, "Secret": 0}),
    (4, 7, {"Common": 52, "Rare": 30, "Epic": 13, "Legendary": 5, "Secret": 0}),
    (8, 10, {"Common": 32.5, "Rare": 35, "Epic": 20, "Legendary": 11.25, "Secret": 1.25}),
]
NICE = (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10)
APPROVED = {1: 1000, 2: 10000, 3: 30000}  # Бум, утверждено владельцем 2026-11-09 (продаются)
# Бум боссов 4–10, утверждено владельцем 2026-11-11 (D56); не продаются, пока нет самих боссов
UPCOMING = {4: 300_000, 5: 4_000_000, 6: 20_000_000, 7: 80_000_000, 8: 400_000_000, 9: 2_000_000_000, 10: 8_000_000_000}
GROWTH, LEGENDARY_OF_EPIC, SECRET_OF_LEGENDARY = 3.2, 3, 3  # D56: доходы существ боссов 4–10


def incomes():
    text = ITEMS.read_text(encoding="utf-8")
    out = {}
    # босс 1 — существа Свалки creature1(id, редкость, имя, вес, доход, …) (D81; прежде — чудеса wonder(…, вид, вес,
    # доход, …)), босс 2 — find(id, редкость, имя, вид, вес, доход, …): доход — первое число после строковых полей
    for fn, boss in (("wonder|creature1", 1), ("find", 2)):
        for m in re.finditer(r"\n(?:" + fn + r')\("(\w+)", "(\w+)", "[^"]*", (?:"\w+", )+(\d+(?:\.\d+)?)', text):
            out.setdefault(boss, {}).setdefault(m.group(2), []).append(float(m.group(3)))
    for m in re.finditer(r'\ncreature\("(\w+)", "(\w+)", "[^"]*", "\w+", (\d+(?:\.\d+)?)', text):
        out.setdefault(3, {}).setdefault(m.group(2), []).append(float(m.group(3)))
    # редкости, которых в коллекции ещё нет (Свалка — пока только Common, D81), выпадают ближайшей ниже, как в игре
    for L in (1, 2, 3):
        for i, r in enumerate(R[1:3], 1):
            if r not in out[L]:
                out[L][r] = out[L][R[i - 1]]
    mean = {L: {r: statistics.mean(v) for r, v in out[L].items()} for L in (1, 2, 3)}
    for L in range(4, 11):
        mean[L] = {r: mean[3][r] * GROWTH ** (L - 3) for r in ("Common", "Rare", "Epic")}
        mean[L]["Legendary"] = LEGENDARY_OF_EPIC * mean[L]["Epic"]
        mean[L]["Secret"] = SECRET_OF_LEGENDARY * mean[L]["Legendary"]
    return mean


def tier(level):
    return next(ch for a, b, ch in TIERS if a <= level <= b)


def nice(x):
    k = 10 ** int(math.floor(math.log10(x)))
    return min((n * k for n in NICE), key=lambda v: abs(math.log(v / x)))


def model():
    mean = incomes()
    slot = {L: sum(tier(L)[r] / 100 * mean[L].get(r, 0) for r in R) for L in range(1, 11)}
    slots = {L: max(6, 2 * L) for L in range(1, 11)}
    fresh = {1: mean[1]["Common"]}
    for L in range(2, 11):
        fresh[L] = slots[L] * slot[L - 1]
    adv = {L: slots[L] * slot[L] for L in range(1, 11)}
    boom = dict(APPROVED) | UPCOMING  # цены не пересчитываются: все утверждены владельцем
    return mean, slot, fresh, adv, boom


def short(n):
    for div, suf in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            return f"{n / div:.1f}".rstrip("0").rstrip(".") + suf
    return f"{n:.0f}"


def dur(sec):
    if sec < 60:
        return f"{sec:.0f} с"
    if sec < 3600:
        return f"{sec / 60:.1f} мин"
    return f"{sec / 3600:.1f} ч"


EQ2 = ROOT / "scripts" / "sim" / "economy84" / "d75_40_eq2_income_k.json"
ZONES, STAGES, GEO_BIOMES, MAP_ZONES = 40, 4, 6, 12  # D76: 10 биомов × 4 ступени; D86: на карте 12 зон


def sig3(x):
    return float(f"{x:.3g}")


def config_catch():
    """Из Config/Catch.luau: Бум зон 1..40, KindPrice (Бум, Турбо, Мега) и Levels (зоны в продаже)."""
    text = CATCH.read_text(encoding="utf-8")
    block = re.search(r"\n\tBoom = \{(.*?)\n\t\}", text, re.S)
    kinds = re.search(r"KindPrice = \{ Boom = (\d+), Turbo = (\d+), Mega = (\d+) \}", text)
    levels = re.search(r"\n\tLevels = (\d+),", text)
    if not block or not kinds or not levels:
        sys.exit("Не нашёл Boom / KindPrice / Levels в Config/Catch.luau — формат изменился, обнови разбор")
    boom = [float(x) for x in re.findall(r"^\s*([\d.e_]+),", block.group(1), re.M)]
    return boom, tuple(int(k) for k in kinds.groups()), int(levels.group(1))


def expected_boom():
    """Ожидаемый Бум зон 1..40 по D76: ступень I — утверждённая цена биома, II–IV — см. --check."""
    biome = {**APPROVED, **UPCOMING}
    eq2 = json.loads(EQ2.read_text(encoding="utf-8"))["boom"]
    out = {}
    for b in range(1, 11):
        for k in range(STAGES):
            z = (b - 1) * STAGES + k + 1
            if k == 0:
                out[z] = float(biome[b])
            elif b <= GEO_BIOMES:
                out[z] = sig3(biome[b] * (biome[b + 1] / biome[b]) ** (k / STAGES))
            else:
                out[z] = sig3(eq2[str(z)])
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    mean, slot, fresh, adv, boom = model()
    if "--check" in sys.argv:
        boom, kinds, levels = config_catch()
        want = expected_boom()
        bad = []
        if len(boom) != ZONES:
            bad.append(f"Boom: {len(boom)} цен вместо {ZONES}")
        bad += [f"зона {z}: {short(boom[z - 1])} вместо {short(want[z])}"
                for z in range(1, min(len(boom), ZONES) + 1) if boom[z - 1] != want[z]]
        bad += [f"зона {z} не дороже зоны {z - 1}" for z in range(2, len(boom) + 1) if boom[z - 1] <= boom[z - 2]]
        if kinds != (PRICE_MULT["Boom"], PRICE_MULT["Turbo"], PRICE_MULT["Mega"]):
            bad.append(f"KindPrice {kinds} вместо (1, 2, 3)")
        if levels != MAP_ZONES:
            bad.append(f"Levels = {levels} вместо {MAP_ZONES}")
        print("Config/Catch совпадает: 40 зон по D76, в продаже 12, Турбо = 2 Бума, Мега = 3 Бума" if not bad
              else "РАСХОЖДЕНИЕ:\n  " + "\n  ".join(bad))
        sys.exit(1 if bad else 0)
    print("## Цены Ловибумов: 1–3 утверждены 2026-11-09 (D55), 4–10 — 2026-11-11 (D56; ⚠ не продаются: боссов ещё нет)\n")
    print("| Босс | Бум | Турбо | Мега | Средний доход существа, /с | Новичок: 1 / 3 Бума | Прокачанный: 1 / 3 Бума |")
    print("|---|---|---|---|---|---|---|")
    for L in range(1, 11):
        p, mark = boom[L], "" if L in APPROVED else " ⚠"
        print(f"| {L}{mark} | {short(p)} | {short(2 * p)} | {short(3 * p)} | {short(slot[L])} | "
              f"{dur(p / fresh[L])} / {dur(3 * p / fresh[L])} | {dur(p / adv[L])} / {dur(3 * p / adv[L])} |")
    print("\n### Стоимость успешной поимки (Бумом, 70 % попаданий; в скобках — окупаемость существа)\n")
    print("| Босс | " + " | ".join(R) + " |")
    print("|---|" + "---|" * len(R))
    for L in range(1, 11):
        cells = []
        for r in R:
            if tier(L)[r] == 0:
                cells.append("—")
                continue
            cost = boom[L] / (HIT * min(1, BASE[r]))
            cells.append(f"{short(cost)} ({dur(cost / mean[L][r])})")
        print(f"| {L}{'' if L in APPROVED else ' ⚠'} | " + " | ".join(cells) + " |")
    print("\n### Бросков на поимку / стоимость в Бумах\n")
    print("| | Бум | Турбо | Мега |\n|---|---|---|---|")
    for r in R:
        cells = [f"{1 / (HIT * min(1, BASE[r] * BONUS[k])):.1f} / {PRICE_MULT[k] / (HIT * min(1, BASE[r] * BONUS[k])):.1f}"
                 for k in BONUS]
        print(f"| {r} | " + " | ".join(cells) + " |")


main()
