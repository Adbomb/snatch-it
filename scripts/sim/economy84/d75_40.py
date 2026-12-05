"""Экономика D75 на 40 зон (10 биомов × 4 ступени, план docs/ZONES40_PLAN.md, «ок» владельца 2026-11-29): шаг 1 —
только отчёт владельцу. Модель — та же, что у d75_recalc.py (econ84c: день и ночь, Судная ночь, музей, гантели,
защита; бросок D75: дальность, удача по глубине, виды «фарм и охота», продажа капсул, запрет одинаковых этажей,
босс на крыше), отличия:
  1. 40 зон: ступень I биома N — нынешний порог силы и цена Бума биома N (D56, D61); ступени II–IV делят промежуток
     до следующего биома поровну в логарифме (у Свалки пороги — поровну по силе); отметки — формула D75; конец трассы
     15 000 м (сила конца — у обычного игрока, как в d75_recalc).
  2. Ступень k (0…3) биома: доход наград = доход биома × r^(k/5), r — во сколько раз доход следующего биома больше;
     удача × (1 / 1.15 / 1.3 / 1.5), шанс босса 1 из 2 500 / 1 900 / 1 400 / 1 000.
  3. Калибровка: множитель дохода K — по биому (у всех 4 ступеней один), подбирается так, чтобы обычный игрок
     приходил в ступень I следующего биома к цели плана; K биомов 1–2 = 1.
Уровни музея, гантели, защита — как прежде (по 10, к зонам не привязаны). Цены и пороги не меняются.

Варианты (второй аргумент): без него — вариант A (K биомов 3–9 по целям плана); keep — вариант B (биомы 1–6 как в
D75, K биомов 7–9 по целям плана); b2 — вариант B, K Банка–Замка по условиям владельца 2026-11-29 (зона 40 — 150–170 ч,
«9 из 10» ≤ 1.3 × медианы, промежуток ≤ 15 ч), один K на биом (подобран перебором, B2_K ниже); stage — то же, но K
у каждой ступени Банка–Замка свой (подбор по ступеням: приход в каждую следующую зону — на ровной линии до 160 ч);
eq — вариант B2 (те же K), но пороги и цены ступеней II–IV Банка–Замка — по равному времени внутри биома (решение
владельца 2026-11-29; ступени I — утверждённые, не меняются): место ступени между I этого и I следующего биома (доля
логарифма f, у Замка — до конца трассы) подбирается итерациями: у Банка — равные доли времени биома, у Вулкана–Замка —
приход на ровную линию от Вулкана I до зоны 40 к 160 ч (все промежутки равны — и внутри биома, и между биомами).

Запуск: python scripts/sim/economy84/d75_40.py [прогонов, по умолчанию 40] [keep|b2|stage] > report_d75_40[_вариант].md
(≈ 1 мин; stage — ≈ 4 мин)
"""

import io
import json
import math
import random
import statistics
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).parent
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40

# ── берём модель d75_recalc.py (без её калибровки и отчёта) ──────────────────────────────────────────────────────────
_src = (HERE / "d75_recalc.py").read_text(encoding="utf-8")
_src = _src[: _src.index("cfg74 = variant(False)")]
_src = _src.replace("sys.stdout.reconfigure(encoding=\"utf-8\")", "")
M = {"__file__": str(HERE / "d75_recalc.py"), "__name__": "d75_model"}
with redirect_stdout(io.StringIO()):
    exec(compile(_src, "d75_recalc", "exec"), M)

ZMAX, BIOMES, STEPS = 40, 10, 4
NAMES = ["Свалка", "Барахолка", "Подземка", "Пустыня", "Ледник", "Джунгли", "Банк", "Вулкан", "Космопорт", "Замок"]
ROMAN = ["I", "II", "III", "IV"]
TIER_LUCK = [1.0, 1.15, 1.3, 1.5]
TIER_BOSS = [1 / 2500, 1 / 1900, 1 / 1400, 1 / 1000]
# цель обычного игрока: приход в ступень I биома (план, п. 2); конец трассы — 200 ч
TARGET_I = {1: 0.0, 2: 0.3, 3: 1.2, 4: 3.5, 5: 8.0, 6: 16.0, 7: 30.0, 8: 55.0, 9: 95.0, 10: 145.0}
TARGET_END = 200.0
# утверждённые часы 10 зон (D56) и итог калибровки D75 (report_d75.md) — для сравнения середины игры
APPROVED = {2: 0.25, 3: 0.6, 4: 2.0, 5: 4.5, 6: 8.5, 7: 14.0, 8: 28.0, 9: 56.0, 10: 84.0}
D75_10 = {7: 10.1, 8: 22.6, 9: 57.3, 10: 75.7}


def biome(z):
    return (z - 1) // STEPS + 1


def step(z):
    return (z - 1) % STEPS


def geo(a, b, k, n=STEPS):
    return a * (b / a) ** (k / n)


# ── таблицы 40 зон из утверждённых 10 ────────────────────────────────────────────────────────────────────────────────
base = M["variant"](True, {})
S10 = [0] + list(base["S"][1:10])  # S10[b] — порог силы биома b + 1 (S10[0] = 0 — Свалка)
END_S_TYP = M["END_S"]["обычный"]


def thr_biome(b):
    """Порог силы ступени I биома b (1…10); для b = 11 — сила конца трассы."""
    return 0.0 if b == 1 else (S10[b - 1] if b <= BIOMES else END_S_TYP)


THR = {}  # THR[z] — сила, с которой долетаешь до зоны z
for z in range(1, ZMAX + 1):
    b, k = biome(z), step(z)
    lo, hi = thr_biome(b), thr_biome(b + 1)
    THR[z] = lo + (hi - lo) * k / STEPS if b == 1 else geo(lo, hi, k)
THR[ZMAX + 1] = END_S_TYP

boom10 = base["boom"]
BOOM = {}
for z in range(1, ZMAX + 1):
    b, k = biome(z), step(z)
    nxt = boom10[b + 1] if b < BIOMES else boom10[b] * 4  # за Замком — тот же шаг ×√2 на ступень
    BOOM[z] = geo(boom10[b], nxt, k)

# доход ступени: биом × r^(k/5); r — по среднему доходу биомов
mean10, pool10 = base["mean"], base["pool"]


_RK = json.loads((HERE / "d75_income_k.json").read_text(encoding="utf-8"))  # = Config/Throw.IncomeK


def ratio(b):
    # D87 п.1: r — во сколько раз доход следующего биома больше, с калибровкой IncomeK (ThrowRules.StageIncome):
    # ступень IV (r^0.6) всегда ниже ступени I следующего биома
    nb = b + 1 if b < BIOMES else b
    pb = b if b < BIOMES else b - 1
    raw = mean10[nb]["Common"] / mean10[pb]["Common"]
    eff = raw * float(_RK[str(nb)]) / float(_RK[str(pb)])
    return max(1.0, min(raw, eff))


MEAN, POOL = {}, {}
for z in range(1, ZMAX + 1):
    b, k = biome(z), step(z)
    f = ratio(b) ** (k / 5)
    MEAN[z] = {r: v * f for r, v in mean10[b].items()}
    POOL[z] = {r: [x * f for x in xs] for r, xs in pool10[b].items()}

# ── модель на 40 зон: правки поверх src_d75 ─────────────────────────────────────────────────────────────────────────
src = M["src_d75"]


def patch(text, old, new, count=1):
    assert text.count(old) == count, (old[:70], text.count(old))
    return text.replace(old, new)


src = patch(src, "tier, short, slots_of, sig2, nice, base_cfg = (ns[k] for k in (",
            "_TIER10 = None\ntier, short, slots_of, sig2, nice, base_cfg = (ns[k] for k in (")
src = patch(src, "HACK_B = HACK[:6]", "_TIER10 = tier\ntier = lambda z: _TIER10(BIOME_OF(z))\nHACK_B = HACK[:6]")
src = patch(src, "if L < 10 else math.inf", "if L < ZMAX else math.inf")
src = patch(src, "        if L < 10 and S >= need:", "        if L < ZMAX and S >= need:")
src = patch(src, "            if L == 10:\n", "            if L == ZMAX:\n")
src = patch(src, "(L == 10 and t - end_t", "(L == ZMAX and t - end_t")
src = patch(src, "            luck = 1 + LUCK_DEPTH * f\n", "            luck = (1 + LUCK_DEPTH * f) * TIER_LUCK_Z[zone]\n")
src = patch(src, "            if rng.random() < P_BOSS:", "            if rng.random() < P_BOSS_Z[zone]:")
# рекорд дальности и первый бросок уровня (что ограничивает — сила или цена)
src = patch(src, '            stock[(L, kind)] -= 1\n            bonus = 1 + ACC_MAX',
            '            stock[(L, kind)] -= 1\n            cur.setdefault("first_throw", t)\n            bonus = 1 + ACC_MAX')
src = patch(src, '                coins -= price\n                cur["lov"] += price\n',
            '                coins -= price\n                cur["lov"] += price\n'
            '                cfg["max_price"] = max(cfg.get("max_price", 0.0), price)\n')
src = patch(src, "        day += 1\n",
            "        cfg['max_coins'] = max(cfg.get('max_coins', 0.0), coins)\n"
            "        cfg['max_inc'] = max(cfg.get('max_inc', 0.0), inc)\n        day += 1\n")

MARK = M["MARK"]
MARK.clear()
for z in range(1, ZMAX + 1):
    MARK[z] = M["metres"](THR[z]) if z > 1 else 0.0
MARK[ZMAX + 1] = M["END_MARK"]

g = {"__file__": str(HERE / "econ84c.py"), "ZMAX": ZMAX, "BIOME_OF": biome,
     "TIER_LUCK_Z": {z: TIER_LUCK[step(z)] for z in range(1, ZMAX + 1)},
     "P_BOSS_Z": {z: TIER_BOSS[step(z)] for z in range(1, ZMAX + 1)}}
for key in ("FLOOR_MULT", "floor_weights", "expected_mult", "creature_weights", "metres", "value", "boss_income",
            "MARK", "ACC", "ACC_MAX", "KIND_RANGE", "KIND_HUNT", "KINDS", "MIX", "END_S", "LUCK_DEPTH", "T_SCALE",
            "T_FLY", "T_REVEAL", "T_QUICK", "T_CARRY", "P_BOSS", "SELL_S"):
    g[key] = M[key]
exec(compile(src, "econ84c_d75_40", "exec"), g)
TYP, SKL = g["TYP"], g["SKL"]

# таблицы ценности броска для 40 зон (с удачей ступени)
GAIN = M["GAIN"]
GAIN.clear()
_rng = random.Random(7)
R = g["R"]
for z in range(1, ZMAX + 1):
    for fb in M["F_BUCKETS"]:
        luck = (1 + M["LUCK_DEPTH"] * fb) * TIER_LUCK[step(z)]
        for kind in M["KINDS"]:
            hc, hf = M["KIND_HUNT"][kind]
            xs = []
            for _ in range(1500):
                r = _rng.choices(R, weights=M["creature_weights"](g["tier"](z), R, luck, hc))[0]
                k = _rng.choices(range(len(M["FLOOR_MULT"])), weights=M["floor_weights"](r, luck, hf))[0]
                xs.append(_rng.choice(POOL[z][r]) / M["expected_mult"](r) * M["FLOOR_MULT"][k])
            xs.sort()
            tail = [0.0] * (len(xs) + 1)
            for i in range(len(xs) - 1, -1, -1):
                tail[i] = tail[i + 1] + xs[i]
            GAIN[(z, fb, kind)] = (xs, tail)


KZ = {}  # K по зонам (вариант stage) — перекрывает K биома


def make_cfg(kb):
    cfg = M["variant"](True, {})
    cfg["S"] = [None] + [THR[z + 1] for z in range(1, ZMAX + 1)]  # S[L] — порог перехода в зону L + 1
    cfg["boom"] = dict(BOOM)
    cfg["mean"], cfg["pool"] = MEAN, POOL
    cfg["K"] = {z: KZ.get(z, kb.get(biome(z), 1.0)) for z in range(1, ZMAX + 1)}
    cfg["stats"] = {}
    return cfg


def runs(cfg, sc, seed, n, stop_after=None, endgame_h=0.0):
    rng = random.Random(seed)
    sc = {s.name: s for s in (g["TYP"], g["SKL"], g["UNL"])}[sc.name]
    return [g["simulate3"](cfg, sc, rng, cap_h=700, stop_after=stop_after, endgame_h=endgame_h)[0] for _ in range(n)]


def need(cfg, L, sc):
    return cfg["S"][L] / (1 + M["ACC_MAX"] * M["ACC"][sc.name]) ** 4


def arrive(phs, z, cfg, sc):
    """Час прихода в зону z (конец этапа z − 1), по прогонам; inf — не дошёл."""
    if z == 1:
        return [0.0] * len(phs)
    out = []
    for ph in phs:
        L = z - 1
        ok = len(ph) >= L and ph[L - 1]["L"] == L and ph[L - 1]["S"] >= need(cfg, L, sc)
        out.append(ph[L - 1]["at"] / 3600 if ok else math.inf)
    return out


def med(xs):
    return statistics.median(xs)


# ── калибровка K по биомам ───────────────────────────────────────────────────────────────────────────────────────────
KB = {b: 1.0 for b in range(1, BIOMES + 1)}
bound = {}
K_MIN, K_MAX = 0.1, 3.0
# Вариант «как D75» (аргумент keep): у биомов 1–6 — утверждённые множители D75 (Config/Throw.IncomeK), подбираются
# только биомы 7–10 (ранние цели плана доходом не достигаются — темп там задаёт тренировка силы).
MODE = next((a for a in sys.argv[2:] if a in ("keep", "b2", "stage", "eq", "eq2")), "")
KEEP = MODE != ""
D75_K = json.loads((HERE / "d75_income_k.json").read_text(encoding="utf-8"))
if KEEP:
    for b in range(1, 7):
        KB[b] = float(D75_K[str(b)])
# Вариант b2: K Банка, Вулкана, Космопорта, Замка — перебором (2026-11-29). K Банка на время почти не влияет (его
# ступени ограничивает сила); K Вулкана задаёт темп всей второй половины; ниже ≈ 0.11–0.12 у Вулкана и ≈ 0.1 у
# Космопорта и Замка игрок попадает в «ловушку бедности» (доход отстаёт от цен — разброс и часы растут скачком).
B2_K = {7: 0.3, 8: 0.14, 9: 0.2, 10: 0.2}
# Вариант stage: линия прихода — от зоны 29 (Вулкан I, её даёт сила) до зоны 40 к STAGE_Z40 ч, шаг поровну.
STAGE_Z40, STAGE_FROM = 160.0, 29
EQ_ITERS, EQ_DAMP, EQ_Z40, EQ_EVALS = 6, 0.6, 160.0, 220
EQ2_K9, EQ2_ITERS = 0.26, 4
# нижняя граница K (порог «ловушки бедности» по пробам 2026-11-29: ниже — доход отстаёт от цен, разброс скачком)
K_TRAP = {8: 0.12, 9: 0.11, 10: 0.11}
TARGET_Z = {}
FR = {}  # вариант eq: доли f ступеней 0…4 по биомам (0 — ступень I, 1 — ступень I следующего биома)
EQ_LOG = []


PI = {}  # вариант eq2: множитель цены Ловибума ступени I биома (≤ 1; владелец разрешил Космопорт и Замок)


def boom_i(b):
    return boom10[b] * PI.get(b, 1.0)


def apply_fr():
    for b in PI:
        BOOM[STEPS * (b - 1) + 1] = boom_i(b)
    for b, fr in FR.items():
        lo, hi = thr_biome(b), thr_biome(b + 1)
        nxt = boom_i(b + 1) if b < BIOMES else boom10[b] * 4
        for k in range(1, STEPS):
            z = STEPS * (b - 1) + 1 + k
            THR[z] = geo(lo, hi, fr[k] * STEPS)
            BOOM[z] = geo(boom_i(b), nxt, fr[k] * STEPS)
            MARK[z] = M["metres"](THR[z])


def biome_arrivals(ph, cfg, b):
    zI = STEPS * (b - 1) + 1
    A = [med(arrive(ph, zI + k, cfg, TYP)) for k in range(STEPS)]
    if b < BIOMES:
        A.append(med(arrive(ph, zI + STEPS, cfg, TYP)))
    else:
        ends = [x / 3600 for x in cfg.get("end_times", [])]
        A.append(med(ends) if len(ends) >= len(ph) / 2 else math.inf)
    return A


if MODE == "b2":
    KB.update(B2_K)
elif MODE == "eq":
    KB.update(B2_K)
    FR.update({b: [k / STEPS for k in range(STEPS + 1)] for b in range(7, BIOMES + 1)})
    # 1) Банк — равные доли времени биома (итерации обращения «доля → час прихода»)
    for it in range(EQ_ITERS):
        apply_fr()
        cfg = make_cfg(KB)
        ph = runs(cfg, TYP, 300 + it, 24, stop_after=STEPS * 7)
        A = biome_arrivals(ph, cfg, 7)
        for k in range(1, len(A)):
            A[k] = max(A[k], A[k - 1] + 1e-3)
        fr, new = FR[7], [0.0]
        for k in range(1, STEPS):
            want = A[0] + k / STEPS * (A[STEPS] - A[0])
            j = next(i for i in range(1, STEPS + 1) if A[i] >= want)
            f = fr[j - 1] + (fr[j] - fr[j - 1]) * (want - A[j - 1]) / (A[j] - A[j - 1])
            new.append(fr[k] + EQ_DAMP * (f - fr[k]))
        FR[7] = new + [1.0]
    # 2) Вулкан–Замок — все промежутки равны: приход в зоны 30…40 (и в ступени I) на ровную линию от Вулкана I до
    #    зоны 40 к EQ_Z40 ч; разброс «9 из 10» ≤ ×1.27. Поиск по координатам (доли 9 ступеней), прогоны с одним зерном.
    FR.update({8: [0, 0.26, 0.43, 0.8, 1], 9: [0, 0.2, 0.35, 0.55, 1], 10: [0, 0.29, 0.56, 0.88, 1]})

    def score():
        apply_fr()
        cfg = make_cfg(KB)
        ph = runs(cfg, TYP, 500, 24, stop_after=ZMAX - 1)
        a29 = med(arrive(ph, 29, cfg, TYP))
        step_h = (EQ_Z40 - a29) / (ZMAX - 29)
        s = 0.0
        for z in range(30, ZMAX + 1):
            xs = sorted(arrive(ph, z, cfg, TYP))
            m = med(xs)
            if not math.isfinite(m):
                return 1e9
            s += ((m - (a29 + (z - 29) * step_h)) / step_h) ** 2
            s += 40 * max(0.0, xs[min(len(xs) - 1, int(0.9 * len(xs)))] / m - 1.27) ** 2
        return s

    best = score()
    stepf, evals = 0.08, 1
    while stepf >= 0.01 and evals < EQ_EVALS:
        improved = False
        for b in (8, 9, 10):
            for k in (1, 2, 3):
                for d in (stepf, -stepf):
                    old = FR[b][k]
                    v = old + d
                    if not (FR[b][k - 1] + 0.03 <= v <= FR[b][k + 1] - 0.03):
                        continue
                    FR[b][k] = v
                    sc = score()
                    evals += 1
                    if sc < best - 1e-9:
                        best, improved = sc, True
                        break
                    FR[b][k] = old
        EQ_LOG.append({"шаг": stepf, "оценка": round(best, 2), "прогонов": evals})
        if not improved:
            stepf /= 2
    apply_fr()
elif MODE == "eq2":
    # Основа — «ровная линия» (eq, d75_40_eq_income_k.json). Владелец 2026-11-29: можно менять K Космопорта и Замка и
    # (если K не хватает) снизить цену ступени I Замка / Космопорта. Пробы (40 прогонов, как в отчёте): K Замка на время
    # почти не влияет — Замок ограничивает сила; K Космопорта ≥ 0.26 убирает долгие ожидания денег (промежутки ≤ 15 ч),
    # но игра короче; снижение цены Замка I не нужно. Здесь: K Космопорта EQ2_K9, ступени II–IV Космопорта и Замка —
    # по равному времени внутри биома (итерации «доля → час», у Замка — до конца трассы).
    KB.update(B2_K)
    KB[9] = EQ2_K9
    base = json.loads((HERE / "d75_40_eq_income_k.json").read_text(encoding="utf-8"))
    FR.update({int(b): list(v) for b, v in base["stage_share"].items()})
    PI.update({9: 1.0, 10: 1.0})
    for it in range(EQ2_ITERS):
        apply_fr()
        cfg = make_cfg(KB)
        ph = runs(cfg, TYP, 100, 40, endgame_h=60)
        row = {}
        for b in (9, 10):
            A = biome_arrivals(ph, cfg, b)
            row[b] = [round(x, 1) for x in A]
            if not all(math.isfinite(x) for x in A):
                continue
            for k in range(1, STEPS + 1):
                A[k] = max(A[k], A[k - 1] + 1e-3)
            fr, new = FR[b], [0.0]
            for k in range(1, STEPS):
                want = A[0] + k / STEPS * (A[STEPS] - A[0])
                j = next(i for i in range(1, STEPS + 1) if A[i] >= want)
                f = fr[j - 1] + (fr[j] - fr[j - 1]) * (want - A[j - 1]) / (A[j] - A[j - 1])
                new.append(fr[k] + EQ_DAMP * (f - fr[k]))
            for k in range(1, STEPS):
                new[k] = min(max(new[k], new[k - 1] + 0.03), 1 - 0.03 * (STEPS - k))
            FR[b] = new + [1.0]
        EQ_LOG.append({"итерация": it + 1, **{NAMES[b - 1]: v for b, v in row.items()}})
    apply_fr()
elif MODE == "stage":
    KB.update(B2_K)
    cfg = make_cfg(KB)
    t29 = med(arrive(runs(cfg, TYP, 100, 24, stop_after=STAGE_FROM - 1), STAGE_FROM, cfg, TYP))
    for z in range(STAGE_FROM, ZMAX):
        TARGET_Z[z + 1] = t29 + (STAGE_Z40 - t29) * (z + 1 - STAGE_FROM) / (ZMAX - STAGE_FROM)
        # доход ступени z − 1 оплачивает Ловибум ступени z: её K и задаёт, сколько игрок ждёт денег в зоне z
        lo, hi = 0.02, 1.0  # выше ≈ 1 время снова растёт (модель не монотонна) — потолок 1
        for _ in range(10):
            mid = math.sqrt(lo * hi)
            KZ[z - 1] = mid
            cfg = make_cfg(KB)
            m_ = med(arrive(runs(cfg, TYP, 100, 16, stop_after=z), z + 1, cfg, TYP))
            if m_ > TARGET_Z[z + 1]:
                lo = mid
            else:
                hi = mid
        KZ[z - 1] = round(math.sqrt(lo * hi), 3)
    KZ[ZMAX] = KZ[ZMAX - 1] = KZ[ZMAX - 2]
for b in (range(7, BIOMES) if MODE == "keep" else range(3, BIOMES) if not KEEP else ()):
    zi = STEPS * b + 1  # ступень I следующего биома
    target = TARGET_I[b + 1]
    lo, hi = max(K_MIN, 0.3 * KB[b - 1]), K_MAX
    for _ in range(9):
        mid = math.sqrt(lo * hi)
        KB[b] = mid
        cfg = make_cfg(KB)
        m_ = med(arrive(runs(cfg, TYP, 100, 16, stop_after=zi - 1), zi, cfg, TYP))
        if m_ > target:
            lo = mid
        else:
            hi = mid
    KB[b] = round(math.sqrt(lo * hi), 3)
    bound[b] = "низ" if KB[b] <= max(K_MIN, 0.3 * KB[b - 1]) * 1.03 else ("верх" if KB[b] >= K_MAX * 0.97 else "")
if MODE in ("", "keep"):
    KB[BIOMES] = KB[BIOMES - 1]
_kname = {"": "d75_40_income_k.json", "keep": "d75_40_keep_income_k.json", "b2": "d75_40_b2_income_k.json",
          "stage": "d75_40_stage_income_k.json", "eq": "d75_40_eq_income_k.json",
          "eq2": "d75_40_eq2_income_k.json"}[MODE]
_kout = {str(b): KB[b] for b in KB}
if KZ:
    _kout["zones"] = {str(z): KZ[z] for z in sorted(KZ)}
if PI:
    _kout["stage_i_price_mult"] = {str(b): PI[b] for b in PI}
if FR:
    _kout["stage_share"] = {str(b): [round(x, 4) for x in FR[b]] for b in FR}
    _kout["thr"] = {str(z): THR[z] for z in range(25, ZMAX + 1)}
    _kout["boom"] = {str(z): BOOM[z] for z in range(25, ZMAX + 1)}
(HERE / _kname).write_text(json.dumps(_kout, indent=1), encoding="utf-8")

# ── прогоны ──────────────────────────────────────────────────────────────────────────────────────────────────────────
cfg = make_cfg(KB)
data, stats = {}, {}
for sc in (TYP, SKL):
    cfg_s = make_cfg(KB)
    data[sc.name] = runs(cfg_s, sc, 100, N, endgame_h=60)
    stats[sc.name] = cfg_s
short = g["short"]

# ── отчёт ────────────────────────────────────────────────────────────────────────────────────────────────────────────
print(f"# Экономика D75 на 40 зон — шаг 1, отчёт владельцу (модель econ84c + бросок D75, {N} прогонов)\n")
print("Пороги силы ступеней I и цены Бума ступеней I — утверждённые (D56, D61); ступени II–IV — поровну в логарифме до "
      "следующего биома (план, п. 2). Доход ступени — биом × r^(k/5), удача и шанс босса растут по ступеням (план, "
      "п. 3–4). Множитель дохода K — по биому, подобран под цели плана. Уровни музея, гантели, защита — как прежде.\n")

TITLE = {"": "вариант A", "keep": "вариант B (K Банка–Замка по целям плана)",
         "b2": "вариант B2 — K Банка–Замка по условиям владельца, один K на биом",
         "stage": "вариант B3 — K Банка–Замка по условиям владельца, свой K у каждой ступени",
         "eq": "вариант B2 + ступени II–IV Банка–Замка по равному времени внутри биома (K 0.3 / 0.14 / 0.2 / 0.2)",
         "eq2": "«ровная линия» + K Космопорта 0.26 и ступени Космопорта и Замка по равному времени"}[MODE]
print(f"**{TITLE}.** Цены Ловибумов и пороги силы не менялись.\n")
print("## Калибровка дохода по биомам\n")
print("| Биом | K | цель прихода в ступень I следующего биома, ч | примечание |")
print("|---|---|---|---|")
for b in range(1, BIOMES + 1):
    note = {"низ": "нижний предел — цель доходом не достигается (слишком быстро)",
            "верх": "верхний предел — цель доходом не достигается (слишком медленно)"}.get(bound.get(b, ""), "")
    tgt = TARGET_I.get(b + 1, TARGET_END)
    if MODE in ("b2", "stage", "eq", "eq2") and b >= 7:
        note, tgt = ("K — по ступеням I / II / III / IV" if MODE == "stage" else "подбор перебором под условия владельца"), None
    if b <= 6 and KEEP:
        note, tgt = "как в D75 (не менялся)", None
    zk = [KZ[z] for z in range(STEPS * (b - 1) + 1, STEPS * b + 1) if z in KZ]
    kk = " / ".join(f"×{x:g}" for x in zk) if zk else f"×{KB[b]:g}"
    print(f"| {NAMES[b - 1]} | {kk} | {'' if tgt is None else f'{tgt:g}'} | {note} |")
print()
if KZ:
    print("K ступени действует на доход Ловибумов, пойманных в этой ступени. Ступени Банка — ×" + f"{KB[7]:g}"
          " (их ограничивает сила, K почти не влияет). Цель прихода в зону — ровная линия от зоны 29 до "
          f"{STAGE_Z40:g} ч в зоне 40: " + ", ".join(f"{z} → {h:.0f} ч" for z, h in sorted(TARGET_Z.items())) + ".\n")


def phase_of(ph, z):
    return ph[z - 1] if len(ph) >= z and ph[z - 1]["L"] == z else None


if FR:
    print("## Ступени II–IV Банка–Замка по равному времени\n")
    print("Место ступени — доля пути в логарифме от ступени I биома до ступени I следующего (у Замка — до силы конца "
          "трассы): было 0.25 / 0.5 / 0.75 (поровну в логарифме), стало — по равному времени обычного игрока: "
          "у Банка — внутри биома, у Вулкана–Замка — ровная линия от Вулкана I до зоны 40 к 160 ч "
          f"({EQ_ITERS} итераций по 24 прогона). Порог и цена Бума ступени — на этой доле; ступени I — прежние.\n")
    print("| Ступень | доля было → стало | порог было → стало | Бум было → стало |")
    print("|---|---|---|---|")
    for b in FR:
        lo, hi = thr_biome(b), thr_biome(b + 1)
        nxt = boom10[b + 1] if b < BIOMES else boom10[b] * 4
        if PI.get(b, 1.0) != 1.0:
            zi = STEPS * (b - 1) + 1
            print(f"| {zi} {NAMES[b - 1]} I | — | {short(THR[zi])} (не меняется) | {short(boom10[b])} → "
                  f"{short(BOOM[zi])} (×{PI[b]:g}) |")
        for k in range(1, STEPS):
            z = STEPS * (b - 1) + 1 + k
            print(f"| {z} {NAMES[b - 1]} {ROMAN[k]} | {k / STEPS:.2f} → {FR[b][k]:.3f} | {short(geo(lo, hi, k))} → "
                  f"{short(THR[z])} | {short(geo(boom10[b], nxt, k))} → {short(BOOM[z])} |")
    print()
    if MODE == "eq2":
        print(f"Подбор (eq2): K Космопорта ×{EQ2_K9:g} (было ×0.2), K Замка ×{KB[10]:g} (не влияет — Замок ограничивает "
              "сила), цены ступеней I — прежние; ступени II–IV Космопорта и Замка — по равному времени внутри биома "
              f"({EQ2_ITERS} итерации по 40 прогонов; Вулкан и Банк — как в «ровной линии»). Приход в ступени I–IV и "
              "следующую I (у Замка — конец трассы), ч, по итерациям: "
              + "; ".join(", ".join(f"{k} {v}" for k, v in r.items()) for r in EQ_LOG) + ".\n")
    if MODE == "eq":
        print("Подбор: Банк — итерации «доля → час прихода» к равным долям биома; Вулкан–Замок — поиск по координатам "
              "(9 долей) к ровной линии от Вулкана I до зоны 40 к 160 ч с разбросом ≤ ×1.27 (24 прогона на оценку, одно "
              "зерно): " + "; ".join(f"шаг {r['шаг']:g} — оценка {r['оценка']}, прогонов {r['прогонов']}"
                                     for r in EQ_LOG if "шаг" in r) + ".\n")

print("## Часы до каждой зоны: медиана (1 из 10 быстрее – 9 из 10 не позже)\n")
print("«Ждёт денег» — сколько часов после прихода в зону игрок не может купить Ловибум этой ступени (медиана); "
      "если это больше половины этапа — зону ограничивает **цена**, иначе — **сила** (тренировка).\n")
print("| Зона | ступень | сила (порог) | Бум | цель | обычный | опытный | этап обычного, ч | ждёт денег, ч | что ограничивает |")
print("|---|---|---|---|---|---|---|---|---|---|")
gaps = []
rows_typ = {}
LIMIT = {}  # биом → что ограничивает по его ступеням
for z in range(1, ZMAX + 1):
    b, k = biome(z), step(z)
    a_t = arrive(data[TYP.name], z, cfg, TYP)
    a_s = arrive(data[SKL.name], z, cfg, SKL)
    nxt = arrive(data[TYP.name], z + 1, cfg, TYP) if z < ZMAX else [math.inf] * len(a_t)
    phase = [n_ - a_ for a_, n_ in zip(a_t, nxt) if math.isfinite(a_) and math.isfinite(n_)]
    waits = []
    for ph in data[TYP.name]:
        p = phase_of(ph, z)
        if p and "first_throw" in p:
            waits.append((p["first_throw"] - p["start"]) / 3600)
    ph_med = med(phase) if phase else math.nan
    w_med = med(waits) if waits else math.nan
    lim = "цена" if (phase and waits and w_med > 0.5 * ph_med) else ("сила" if phase else "—")
    rows_typ[z] = med(a_t)
    tgt = TARGET_I.get(b) if k == 0 and MODE not in ("b2", "stage", "eq", "eq2") else TARGET_Z.get(z)

    def fx(xs):
        fin = [x for x in xs if math.isfinite(x)]
        if len(fin) < len(xs) / 2:
            return "не дошёл"
        return f"**{med(xs):.1f}** ({sorted(xs)[int(0.1 * len(xs))]:.1f}–{sorted(xs)[min(len(xs) - 1, int(0.9 * len(xs)))]:.1f})"

    print(f"| {z} | {NAMES[b - 1]} {ROMAN[k]} | {short(THR[z]) if z > 1 else '0'} | {short(BOOM[z])} | "
          f"{'' if tgt is None else f'{tgt:g}'} | {fx(a_t)} | {fx(a_s)} | "
          f"{'—' if not phase else f'{ph_med:.1f}'} | {'—' if not waits else f'{w_med:.2f}'} | {lim} |")
    if phase:
        gaps.append((ph_med, z))
        LIMIT.setdefault(b, []).append(lim)
print()

ends =[x / 3600 for x in stats[TYP.name].get("end_times", [])]
print("## Конец трассы и зона 40\n")
z40 = med(arrive(data[TYP.name], ZMAX, cfg, TYP))
z40s = med(arrive(data[SKL.name], ZMAX, cfg, SKL))
print(f"- зона 40: обычный — {z40:.0f} ч, опытный — {z40s:.0f} ч "
      f"({'цель владельца 150–170 ч' if MODE in ('b2', 'stage', 'eq', 'eq2') else 'цель плана ≈ 186 ч, конец трассы ≈ 200 ч'});")
if ends:
    print(f"- конец трассы (15 000 м): обычный — {med(ends):.0f} ч ({len(ends) / N * 100:.0f} % прогонов дошли за 60 ч после зоны 40);")
else:
    print("- конец трассы: за 60 ч после зоны 40 обычный игрок не дошёл;")
gaps.sort(reverse=True)
print("- самые длинные промежутки между зонами (обычный игрок): "
      + "; ".join(f"зона {z} → {z + 1} ({NAMES[biome(z) - 1]} {ROMAN[step(z)]}) — {h:.1f} ч" for h, z in gaps[:3]) + ".\n")


# ── условия владельца (2026-11-29) ───────────────────────────────────────────────────────────────────────────────────
def p90(xs):
    return sorted(xs)[min(len(xs) - 1, int(0.9 * len(xs)))]


print("## Условия владельца (2026-11-29)\n")
spread = []
for z in range(2, ZMAX + 1):
    a_t = arrive(data[TYP.name], z, cfg, TYP)
    m_ = med(a_t)
    spread.append((p90(a_t) / m_ if m_ > 0 and math.isfinite(m_) else math.inf, z))
bad_sp = [(r, z) for r, z in spread if r > 1.3]
bank_i, volc_i = rows_typ[STEPS * 6 + 1], rows_typ[STEPS * 7 + 1]
big = [(h, z) for h, z in gaps if h > 15]
sp_max = max(spread)


def okm(c):
    return "✅" if c else "❌"


print("| условие | цель | итог | выполнено |")
print("|---|---|---|---|")
print(f"| зона 40, медиана обычного | 150–170 ч | {z40:.0f} ч | {okm(150 <= z40 <= 170)} |")
print(f"| «9 из 10 не позже» на каждой зоне | ≤ 1.3 × медианы | наибольшее ×{sp_max[0]:.2f} (зона {sp_max[1]}) | "
      f"{okm(not bad_sp)} |")
print(f"| самый длинный промежуток | ≤ 15 ч | {gaps[0][0]:.1f} ч (зона {gaps[0][1]} → {gaps[0][1] + 1}) | {okm(not big)} |")
print(f"| Банк I | ≈ 8–10 ч | {bank_i:.1f} ч | {okm(7.5 <= bank_i <= 10.5)} |")
print(f"| Вулкан I | ≈ 20–25 ч | {volc_i:.1f} ч | {okm(19.5 <= volc_i <= 25.5)} |")
print()
if bad_sp:
    print("- разброс больше ×1.3: " + ", ".join(f"зона {z} (×{r:.2f})" for r, z in bad_sp) + ";")
if big:
    print("- промежутки длиннее 15 ч: "
          + ", ".join(f"{z} → {z + 1} — {h:.1f} ч" for h, z in sorted(big, key=lambda x: x[1])) + ".")
print()

print("## Середина игры: 40 зон против утверждённых часов\n")
print("Цель «зона 40 ≈ 200 ч» растягивает игру: ступени I биомов приходят позже, чем утверждённые биомы 10-зонной игры "
      "(D56: цели 14 / 28 / 56 / 84 ч; итог калибровки D75: 10.1 / 22.6 / 57.3 / 75.7 ч).\n")
print("| Биом | 10 зон: цель D56, ч | 10 зон: итог D75, ч | 40 зон: ступень I, ч (обычный) | разница |")
print("|---|---|---|---|---|")
for b in range(2, BIOMES + 1):
    z = STEPS * (b - 1) + 1
    a40 = rows_typ[z]
    ap = APPROVED.get(b)
    d10 = D75_10.get(b)
    ref = d10 if d10 is not None else ap
    diff = f"×{a40 / ref:.1f}" if ref and math.isfinite(a40) and ref > 0 else "—"
    print(f"| {NAMES[b - 1]} I | {ap:g} | {'' if d10 is None else f'{d10:g}'} | {a40:.1f} | {diff} |")
print()

mx_coins = max(stats[s].get("max_coins", 0.0) for s in stats)
mx_inc = max(stats[s].get("max_inc", 0.0) for s in stats)
mx_price = max(stats[s].get("max_price", 0.0) for s in stats)
print("## Числа ≤ 9e15\n")
print(f"- наибольшая сила (конец трассы, обычный): {short(END_S_TYP)}; наибольший порог зоны 40: {short(THR[ZMAX])};")
print(f"- наибольшая цена Ловибума в прогонах: {short(mx_price)} (Мега зоны 40 по таблице — {short(BOOM[ZMAX] * 3)});")
print(f"- наибольший запас монет в прогонах: {short(mx_coins)}; наибольший доход: {short(mx_inc)}/с.")
ok = max(mx_coins, mx_inc, mx_price, END_S_TYP) <= 9e15
print(f"- **{'все числа ≤ 9e15' if ok else 'есть числа больше 9e15 — нужна правка'}**.\n")

print("## Что ограничивает — по биомам (обычный игрок)\n")
print("Если ограничивает **сила**, ускорить можно только тренировкой (бонус музея к силе не трогаем — решение владельца); "
      "если **цена** — доходом (K) или ценами Ловибумов.\n")
print("| Биом | ступени I–IV | итог |")
print("|---|---|---|")
for b in range(1, BIOMES + 1):
    ls = LIMIT.get(b, [])
    n_price = sum(1 for x in ls if x == "цена")
    verdict = "цена" if n_price * 2 > len(ls) else ("сила" if ls else "—")
    print(f"| {NAMES[b - 1]} | {' / '.join(ls) or '—'} | **{verdict}** |")
print()
