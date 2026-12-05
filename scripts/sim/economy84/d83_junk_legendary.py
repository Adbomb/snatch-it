"""D83 п.1–2: Легендарные Свалки — на ступени IV биома (Свалка IV) весом 0.42 среди редкостей (≈ 1 % у Бума, у Турбо и
Меги — × охота существ), и потолок уровня: Ловибум уровня 1 долетает только до конца Свалки I (ступени II–IV — с уровня 2;
временное правило до 40 уровней D76). Влияние на экономику — до (без правила ступени IV, уровень 1 долетает до конца
зоны 1) и после (D83), для Бума, Турбо и Меги.

Модель — d82_junk_legendary.py (econ84c через d75_recalc: день и ночь, Судная ночь, музей, гантели, защита; бросок D75),
трасса 10 зон, как в коде. Вес Легендарных и потолок — как Shared/ThrowRules (CreatureWeights, LevelReach): вес Legendary
заменяется на StageLegendary[1].weight до удачи и охоты; предел уровня 1 — глубина ступени II зоны 1 (сила 35, ≈ 0.711).

Коллекции Свалки: A — сейчас (D81, пачка 1: 6 Common, остальное откатом в Common); B — вся коллекция D78 с доходами-
заглушками (средние прежних чудес), Legendary 521.25.

Запуск: python scripts/sim/economy84/d83_junk_legendary.py [прогонов, по умолчанию 40]  (≈ 2–4 мин)
"""

import io
import math
import random
import statistics
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40

# ── модель d75_recalc.py (без её калибровки и отчёта) ────────────────────────────────────────────────────────────────
_src = (HERE / "d75_recalc.py").read_text(encoding="utf-8")
_src = _src[: _src.index("cfg74 = variant(False)")]
_src = _src.replace('sys.stdout.reconfigure(encoding="utf-8")', "")
M = {"__file__": str(HERE / "d75_recalc.py"), "__name__": "d75_model"}
with redirect_stdout(io.StringIO()):
    exec(compile(_src, "d75_recalc", "exec"), M)

R = ["Common", "Rare", "Epic", "Legendary", "Secret"]
K_GAME = {1: 1, 2: 1, 3: 0.45, 4: 0.3, 5: 0.3, 6: 0.3, 7: 0.3, 8: 0.34, 9: 0.3, 10: 0.3}  # Config/Throw.IncomeK
STAGE_STRENGTH = 105  # Config/Throw.StageStrength[1][4] — порог Свалки IV (D76)
WEIGHT = 0.42  # Config/Throw.StageLegendary[1].weight (D83 п.2)
STAGE2 = 35  # Config/Throw.StageStrength[1][2] — начало Свалки II: предел Ловибума уровня 1 (D83 п.1)
BOSS1_LEG = 521.25  # Progression.CreatureIncome.ByBoss[1].Legendary (D81)
KIND_HUNT, KINDS = M["KIND_HUNT"], M["KINDS"]
FLOOR_MULT, floor_weights, expected_mult = M["FLOOR_MULT"], M["floor_weights"], M["expected_mult"]


def metres(s):
    return M["metres"](s)


F4 = metres(STAGE_STRENGTH) / metres(140)  # глубина начала Свалки IV в зоне 1 (отметка зоны 1 — 0 м)
REACH = metres(STAGE2) / metres(140) - 1e-4  # ThrowRules.LevelReach(1, 1)

STATE = {"rule": False, "fallback": {}}


def creature_weights_d82(zone, f, tier_chances, R_, luck, hc):
    if STATE["rule"] and zone == 1 and f >= F4 - 1e-9:
        tier_chances = dict(tier_chances, Legendary=WEIGHT)  # ThrowRules.CreatureWeights: вес вместо шанса редкости
    return M["creature_weights"](tier_chances, R_, luck, hc)


def reach_cap(L):
    """Дальность до конца зоны L; по D83 у уровня 1 — только до конца Свалки I."""
    MARK = M["MARK"]
    if STATE["rule"] and L == 1:
        return MARK[1] + REACH * (MARK[2] - MARK[1])
    return MARK[L + 1]


def effective(zone, r):
    return STATE["fallback"].get((zone, r), r)


# ── правки поверх src_d75: ступень IV и откат редкости ───────────────────────────────────────────────────────────────
src = M["src_d75"]
src = src.replace(
    "(base_d * (1 + ACC_MAX * acc) - MARK[L]) / (MARK[L + 1] - MARK[L])",
    "(min(base_d * (1 + ACC_MAX * acc), reach_cap(L)) - MARK[L]) / (MARK[L + 1] - MARK[L])",
)
assert "reach_cap(L)" in src
src = src.replace(
    "dist = min(base_d * bonus * KIND_RANGE[kind], MARK[L + 1])",
    "dist = min(base_d * bonus * KIND_RANGE[kind], reach_cap(L))",
)
assert src.count("reach_cap(L)") == 2


def patch(text, old, new):
    assert text.count(old) == 1, (old[:70], text.count(old))
    return text.replace(old, new)


src = patch(
    src,
    "            r = rng.choices(R, weights=creature_weights(tier(zone), R, luck, hc))[0]\n",
    "            r = rng.choices(R, weights=creature_weights_d82(zone, f, tier(zone), R, luck, hc))[0]\n"
    "            stats['leg1'] = stats.get('leg1', 0) + (1 if zone == 1 and r == 'Legendary' else 0)\n"
    "            stats['z1'] = stats.get('z1', 0) + (1 if zone == 1 else 0)\n"
    "            stats['z4'] = stats.get('z4', 0) + (1 if zone == 1 and f >= F4 - 1e-9 else 0)\n"
    "            r = effective(zone, r)\n",
)
g = {"__file__": str(HERE / "econ84c.py"), "creature_weights_d82": creature_weights_d82, "effective": effective,
     "F4": F4, "reach_cap": reach_cap}
for key in ("FLOOR_MULT", "floor_weights", "expected_mult", "creature_weights", "metres", "value", "boss_income",
            "MARK", "ACC", "ACC_MAX", "KIND_RANGE", "KIND_HUNT", "KINDS", "MIX", "END_S", "LUCK_DEPTH", "T_SCALE",
            "T_FLY", "T_REVEAL", "T_QUICK", "T_CARRY", "P_BOSS", "SELL_S"):
    g[key] = M[key]
exec(compile(src, "econ84c_d82", "exec"), g)
TYP, SKL = g["TYP"], g["SKL"]
DEFAULT_MIX = {k: list(v) for k, v in M["MIX"].items()}


def spread(mean, n):
    return [mean * (0.8 + 0.4 * i / (n - 1)) for i in range(n)] if n > 1 else [mean]


def collection(cfg, full):
    """Пул и средние зоны 1 и откат редкости (как ThrowService.pool)."""
    if full:
        pool1 = {"Common": spread(13.6, 12), "Rare": spread(44.75, 9), "Epic": spread(173.75, 6),
                 "Legendary": spread(BOSS1_LEG, 3)}
    else:
        common = cfg["pool"][1]["Common"]
        pool1 = {"Common": list(common)}
    present = [r for r in R if r in pool1]
    fb = {}
    for zone in range(1, 11):
        have = pool1 if zone == 1 else cfg["pool"][zone]
        for i, r in enumerate(R):
            if r not in have or not have[r]:
                lower = next((R[j] for j in range(i - 1, -1, -1) if have.get(R[j])), None)
                if lower:
                    fb[(zone, r)] = lower
    STATE["fallback"] = fb
    cfg["pool"][1] = {r: pool1[r] for r in present}
    cfg["mean"][1] = {r: statistics.mean(pool1[r]) for r in present}
    cfg["mean"][1]["Legendary"] = BOSS1_LEG  # доход босса 1 на крыше — D81 (в обоих вариантах)


def make_tables(cfg):
    """Таблицы ценности броска (как d75_recalc.make_tables) — с правилом ступени IV и откатом редкости."""
    S = [0] + list(cfg["S"][1:10])
    MARK = M["MARK"]
    for n in range(1, 11):
        MARK[n] = metres(S[n - 1]) if n > 1 else 0.0
    MARK[11] = M["END_MARK"]
    GAIN = M["GAIN"]
    GAIN.clear()
    rng = random.Random(7)
    for zone in range(1, 11):
        for f in M["F_BUCKETS"]:
            luck = 1 + M["LUCK_DEPTH"] * f
            for kind in KINDS:
                hc, hf = KIND_HUNT[kind]
                xs = []
                for _ in range(1500):
                    r = rng.choices(R, weights=creature_weights_d82(zone, f, g["tier"](zone), R, luck, hc))[0]
                    r = effective(zone, r)
                    k = rng.choices(range(len(FLOOR_MULT)), weights=floor_weights(r, luck, hf))[0]
                    xs.append(rng.choice(cfg["pool"][zone][r]) / expected_mult(r) * FLOOR_MULT[k])
                xs.sort()
                tail = [0.0] * (len(xs) + 1)
                for i in range(len(xs) - 1, -1, -1):
                    tail[i] = tail[i + 1] + xs[i]
                GAIN[(zone, f, kind)] = (xs, tail)


def make_cfg(full, rule, mix=None):
    STATE["rule"] = rule
    cfg = M["variant"](True, K_GAME)
    collection(cfg, full)
    make_tables(cfg)
    g["MIX"].clear()
    g["MIX"].update(mix or DEFAULT_MIX)
    return cfg


def runs(cfg, sc, seed, n):
    rng = random.Random(seed)
    sc = {s.name: s for s in (g["TYP"], g["SKL"], g["UNL"])}[sc.name]
    return [g["simulate3"](cfg, sc, rng, cap_h=700)[0] for _ in range(n)]


def arrive(phs, z, cfg, sc):
    out = []
    for ph in phs:
        L = z - 1
        need = cfg["S"][L] / (1 + M["ACC_MAX"] * M["ACC"][sc.name]) ** 4
        ok = len(ph) >= L and ph[L - 1]["L"] == L and ph[L - 1]["S"] >= need
        out.append(ph[L - 1]["at"] / 3600 if ok else math.inf)
    return out


def med(xs):
    return statistics.median(xs)


# ── 1. средний доход награды броска (формула, без башни) ─────────────────────────────────────────────────────────────
def ev_throw(full, rule, kind, zone, luck, f):
    """Средний доход награды броска, /с (с K зоны), и доля Легендарных Свалки."""
    STATE["rule"] = rule
    hc, hf = KIND_HUNT[kind]
    cfg = M["variant"](True, K_GAME)
    collection(cfg, full)
    w = creature_weights_d82(zone, f, g["tier"](zone), R, luck, hc)
    tot = sum(w)
    ev = leg = 0.0
    for r, x in zip(R, w):
        if not x:
            continue
        re_ = effective(zone, r)
        fw = floor_weights(re_, luck, hf)
        ev += x / tot * cfg["mean"][zone][re_] / expected_mult(re_) * sum(p * m for p, m in zip(fw, FLOOR_MULT))
        if re_ == "Legendary" and zone == 1:
            leg += x / tot
    return ev * K_GAME[zone], leg, cfg


print("# D83 п.1–2: Легендарные Свалки — весом 0.42 на Свалке IV; Ловибум уровня 1 — только до конца Свалки I\n")
print(f"Модель d75_recalc (econ84c), трасса 10 зон как в коде, {N} прогонов на вариант, одни зёрна до и после. "
      f"Свалка IV — глубина зоны 1 от {F4:.3f} (сила 105, D76). Коллекция A — сейчас (6 Common, остальное откатом "
      "в Common); B — вся коллекция D78 с доходами-заглушками (средние прежних чудес), Legendary 521.25.\n")

print("## 1. Средний доход награды броска на Свалке IV, /с (до продажи и запрета повторов)\n")
print("Удача ×1.97 — середина Свалки IV в нынешнем коде (глубина 0.93…1); ×2.25 — середина Свалки IV на трассе 40 "
      "зон (удача ступени ×1.5 по плану D76 × глубина 1…2).\n")
print("| Коллекция | Вид | удача | Легендарные до → после | доход броска до → после | прирост |")
print("|---|---|---|---|---|---|")
for full in (False, True):
    for kind in KINDS:
        for luck in (1.97, 2.25):
            b, lb, _ = ev_throw(full, False, kind, 1, luck, 1.0)
            a, la, _ = ev_throw(full, True, kind, 1, luck, 1.0)
            print(f"| {'B' if full else 'A'} | {kind} | ×{luck:g} | {lb * 100:.2f} % → {la * 100:.2f} % | "
                  f"{b:.1f} → {a:.1f} | {'+' if a >= b else ''}{(a / b - 1) * 100:.1f} % |")
print()

# ── 2. выгодно ли вернуться на Свалку IV дешёвым Ловибумом уровня 1 ─────────────────────────────────────────────────
print("## 2. Доход награды на 1 000 монет: Свалка IV Ловибумом уровня 1 против своей зоны (коллекция B)\n")
print("До D83 Ловибум уровня 1, брошенный дальше конца зоны 1, ложился на Свалку IV (глубина 1, удача ×2); после — "
      f"не дальше конца Свалки I (глубина {REACH:.3f}, удача ×{1 + M['LUCK_DEPTH'] * REACH:.2f}, Легендарных нет). Бросок стоит "
      "1 000 / 3 монет у Бума. Своя зона — середина (удача ×1.5), цена — утверждённый набор из 3 (D56, D61), доход × "
      "IncomeK зоны. Числа — доход /с, который в среднем приносит награда, купленная на 1 000 монет.\n")
print("| Вид | Свалка IV до → после | зона 2 | зона 3 | зона 4 | зона 5 |")
print("|---|---|---|---|---|---|")
boom = M["variant"](True, K_GAME)["boom"]
MULT_K = {"Boom": 1, "Turbo": 2, "Mega": 3}
for kind in KINDS:
    per = lambda zone: boom[zone] * MULT_K[kind] / M["PER_BUY"]  # noqa: E731
    b, _, _ = ev_throw(True, False, kind, 1, 2.0, 1.0)
    a, _, _ = ev_throw(True, True, kind, 1, 1 + M["LUCK_DEPTH"] * REACH, REACH)
    cells = [f"{b / per(1) * 1000:.2f} → {a / per(1) * 1000:.2f}"]
    for zone in (2, 3, 4, 5):
        e, _, _ = ev_throw(True, True, kind, zone, 1.5, 0.5)
        cells.append(f"{e / per(zone) * 1000:.2f}")
    print(f"| {kind} | " + " | ".join(cells) + " |")
print()

# ── 3. часы до порогов (симуляция) ──────────────────────────────────────────────────────────────────────────────────
ZONES = (2, 3, 4, 5, 7, 10)
MIXES = {"обычный (Бум 85 / Турбо 10 / Мега 5)": None,
         "только Бум": {"обычный": [100, 0, 0], "опытный": [100, 0, 0], "неудачливый": [100, 0, 0]},
         "Турбо, где окупается": {"обычный": [0, 100, 0], "опытный": [0, 100, 0], "неудачливый": [0, 100, 0]},
         "Мега, где окупается": {"обычный": [0, 0, 100], "опытный": [0, 0, 100], "неудачливый": [0, 0, 100]}}
print("## 3. Обычный игрок: приход в зону, медиана часов (до → после)\n")
print("Покупки видов: «Турбо/Мега, где окупается» — модель берёт этот вид, если бросок им окупается, иначе Бум "
      "(правило d75_recalc). Игрок модели покупает Ловибум уровня своей зоны.\n")
print("| Коллекция | Покупки | " + " | ".join(f"зона {z}" for z in ZONES) + " | бросков в зоне 1 | на Свалке IV | "
      "Легендарных Свалки на игрока |")
print("|---|---|" + "---|" * len(ZONES) + "---|---|---|")
for full in (False, True):
    for name, mix in MIXES.items():
        res = {}
        for rule in (False, True):
            cfg = make_cfg(full, rule, mix)
            phs = runs(cfg, TYP, 820, N)
            res[rule] = ([med(arrive(phs, z, cfg, TYP)) for z in ZONES], dict(cfg["stats"]))
        cells = [f"{res[False][0][i]:.2f} → {res[True][0][i]:.2f}" for i in range(len(ZONES))]
        st = res[True][1]
        extra = f"{st.get('z1', 0) / N:.1f} | {st.get('z4', 0) / N:.1f} | {st.get('leg1', 0) / N:.2f}"
        print(f"| {'B' if full else 'A'} | {name} | " + " | ".join(cells) + f" | {extra} |")
print()

print("## 4. Опытный игрок (Бум 70 / Турбо 20 / Мега 10): приход в зону, медиана часов (до → после)\n")
print("| Коллекция | " + " | ".join(f"зона {z}" for z in ZONES) + " | Легендарных Свалки на игрока |")
print("|---|" + "---|" * len(ZONES) + "---|")
for full in (False, True):
    res = {}
    for rule in (False, True):
        cfg = make_cfg(full, rule)
        phs = runs(cfg, SKL, 830, N)
        res[rule] = ([med(arrive(phs, z, cfg, SKL)) for z in ZONES], dict(cfg["stats"]))
    cells = [f"{res[False][0][i]:.2f} → {res[True][0][i]:.2f}" for i in range(len(ZONES))]
    print(f"| {'B' if full else 'A'} | " + " | ".join(cells) + f" | {res[True][1].get('leg1', 0) / N:.2f} |")
print()
