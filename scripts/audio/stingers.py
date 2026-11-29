"""Эпичные акценты показа (владелец 2026-11-29): музыкальные вставки Eleven Music (assets/audio/music_variants/
Sting*_v*.mp3) → разбор и подрезка 2–6 с → 3 лучших варианта каждой — лист прослушивания (владелец выбирает на слух) →
слоёный звук игры: саб-удар (SubBoom) + оркестровая вставка + блеск (Shimmer) → assets/audio/sfx/<Имя>.ogg. Также
выбор вариантов новых звуков борьбы (Skid, Scratch, BeamSnap) и слоёв (SubBoom, Shimmer) по замерам.

Вставка: начало — первый кадр громче −30 дБ от пика (тишина в начале срезается, затухание 4 мс); конец — где после
2 с огибающая падает ниже −24 дБ от пика (не дальше 6 с), затухание 250 мс. Оценка: резкость начала (пик в первые
0.6 с к общему), «живость» (нет провалов громкости в середине), длина ближе к цели, нет срыва в верхах.
Выбор владельца — CHOICE ниже (номер варианта по категориям); пока пусто — берётся лучший по оценке.
Громкость слоёного звука — макс. кратковременная −12 LUFS, true peak ≤ −1 dBTP (функции process_sfx.py).

Запуск: blender -b --factory-startup --python scripts/audio/stingers.py -- <репо> <папка листа прослушивания>
"""

import json
import math
import os
import sys

import aud
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx as P  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
ROOT, SHEET = os.path.abspath(args[0]), os.path.abspath(args[1])
RATE = P.RATE
MV = os.path.join(ROOT, "assets", "audio", "music_variants")
SV = os.path.join(ROOT, "assets", "audio", "sfx_variants")
OUT = os.path.join(ROOT, "assets", "audio", "sfx")
CATS = {"StingReveal": 3.0, "StingGold": 4.0, "StingMythic": 4.0, "StingDiamond": 5.0, "StingBoss": 5.0, "StingCaught": 3.5}
CHOICE = {}  # категория → номер варианта, когда владелец выберет на слух
os.makedirs(SHEET, exist_ok=True)


def read(path):
    x = np.asarray(aud.Sound(path).resample(RATE, True).data(), dtype=np.float64)
    x = x if x.ndim == 2 else x[:, None]
    return np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x


def envelope(x, hop=0.02):
    m = x.mean(axis=1)
    h = int(hop * RATE)
    e = np.array([math.sqrt(float(np.mean(m[i:i + h] ** 2)) + 1e-12) for i in range(0, max(1, len(m) - h), h)])
    return 20 * np.log10(e / e.max()), h


def trim(x, target):
    db, h = envelope(x)
    on = int(np.argmax(db > -30))
    end = len(db)
    for i in range(on + int(2.0 / 0.02), len(db)):
        if db[i] < -24 and np.all(db[i:i + 10] < -20):
            end = i
            break
    end = min(end, on + int(6.0 / 0.02))
    y = x[on * h:end * h].copy()
    a = int(0.004 * RATE)
    y[:a] *= np.linspace(0, 1, a)[:, None]
    b = min(len(y) // 4, int(0.25 * RATE))
    y[len(y) - b:] *= np.linspace(1, 0, b)[:, None]
    return y, on * 0.02


def score(x, target):
    db, _ = envelope(x)
    dur = len(x) / RATE
    first = db[: int(0.6 / 0.02)]
    attack = float(first.max())  # 0 дБ — пик в начале
    mid = db[int(0.3 / 0.02): max(int(0.3 / 0.02) + 1, len(db) - int(0.6 / 0.02))]
    holes = float(np.mean(mid < -24)) if len(mid) else 1.0
    sp = np.abs(np.fft.rfft(x.mean(axis=1) * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    harsh = float(sp[f > 9000].sum() / (sp.sum() + 1e-12))
    s = 3 + attack / 6 - 4 * holes - abs(dur - target) / 2 - 10 * max(0.0, harsh - 0.05)
    return round(s, 3), {"dur": round(dur, 2), "attack_db": round(attack, 1), "holes": round(holes, 2),
                         "harsh": round(harsh, 3)}


def write_mp3(path, y):
    snd = aud.Sound.buffer(np.ascontiguousarray(y, dtype=np.float32), RATE)
    if os.path.exists(path):
        os.remove(path)
    snd.write(path, RATE, aud.CHANNELS_STEREO, aud.FORMAT_S16, aud.CONTAINER_MP3, aud.CODEC_MP3, 192000)


def loudnorm(y, goal=-12.0):
    ceil = P.CEIL - 0.3
    gain = 10 ** ((goal - P.lufs(y, "short_max")) / 20)
    z = y * gain
    for _ in range(40):
        z = y * gain
        if P.true_peak(z) > ceil:
            z = P.limit(z, ceil)
        err = goal - P.lufs(z, "short_max")
        if abs(err) < 0.2:
            break
        gain *= 10 ** (err / 20)
    return z


# ── новые звуки борьбы и слои: выбор по полосам ──
def bands(path):
    m = read(path).mean(axis=1)
    sp = np.abs(np.fft.rfft(m * np.hanning(len(m)))) ** 2
    f = np.fft.rfftfreq(len(m), 1 / RATE)
    tot = sp.sum() + 1e-12
    return {k: float(sp[(f >= lo) & (f < hi)].sum() / tot) for k, (lo, hi) in
            {"sub": (0, 60), "low": (60, 250), "mid": (250, 2000), "hmid": (2000, 6000), "high": (6000, 22050)}.items()}


WANT = {"Skid": lambda b: b["mid"] + b["hmid"] - 2 * b["high"], "Scratch": lambda b: b["mid"] + b["hmid"] - 2 * b["high"],
        "BeamSnap": lambda b: b["mid"] + b["hmid"] - 1.5 * b["high"], "SubBoom": lambda b: b["sub"] + b["low"] - b["mid"] - 2 * b["high"],
        "Shimmer": lambda b: b["hmid"] + 0.5 * b["high"] - b["sub"] - b["low"]}
pick_path = os.path.join(HERE, "sfx_pick.json")
pick = json.load(open(pick_path, encoding="utf-8"))
for name, fn in WANT.items():
    rows = {f"{name}_v{v}.mp3": round(fn(bands(os.path.join(SV, f"{name}_v{v}.mp3"))), 3) for v in range(1, 5)
            if os.path.exists(os.path.join(SV, f"{name}_v{v}.mp3"))}
    best = max(rows, key=rows.get)
    pick[name] = {"best": best, "loop": False, "variants": rows, "by": "полосы (2026-11-29, эпичная поимка)"}
    print("PICK", name, best, rows, flush=True)
json.dump(pick, open(pick_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
sub = read(os.path.join(SV, pick["SubBoom"]["best"]))
shim = read(os.path.join(SV, pick["Shimmer"]["best"]))

# ── вставки: оценка, подрезка, лист прослушивания, слоёный звук ──
report = {}
for cat, target in CATS.items():
    rows = []
    for v in range(1, 7):
        path = os.path.join(MV, f"{cat}_v{v}.mp3")
        if not os.path.exists(path):
            continue
        y, cut = trim(read(path), target)
        sc, info = score(y, target)
        rows.append({"variant": v, "score": sc, "cut_start_s": round(cut, 2), **info, "_y": y})
    rows.sort(key=lambda r: -r["score"])
    top = rows[:3]
    for rank, r in enumerate(top, 1):
        write_mp3(os.path.join(SHEET, f"{cat}_{rank}_v{r['variant']}.mp3"), loudnorm(r["_y"], -14.0))
    chosen = next((r for r in rows if r["variant"] == CHOICE.get(cat)), top[0])
    y = chosen["_y"]
    n = len(y)
    mix = y.copy()
    s = sub[: n] * 10 ** (-4 / 20)
    mix[: len(s)] += s
    off = int(0.05 * RATE)
    sh = shim[: max(0, n - off)] * 10 ** (-9 / 20)
    mix[off:off + len(sh)] += sh
    mix = P.bandlimit(mix, 35, 15000)
    ceil_shift = 0.0
    for _attempt in range(4):  # кодек поднимает пик — потолок ниже и заново
        P.CEIL = -1.0 - ceil_shift
        out = loudnorm(mix, -12.0)
        P.write(os.path.join(OUT, cat + ".ogg"), out)
        fin = P.read(os.path.join(OUT, cat + ".ogg"))
        tp = P.true_peak(fin)
        if tp <= -1.0:
            break
        ceil_shift += tp + 1.0 + 0.2
    P.CEIL = -1.0
    report[cat] = {"chosen": chosen["variant"], "by": "владелец" if cat in CHOICE else "оценка (пока владелец не выбрал)",
                   "top3": [{k: v for k, v in r.items() if k != "_y"} for r in top],
                   "all": [{k: v for k, v in r.items() if k != "_y"} for r in rows],
                   "layered": {"lufs": round(P.lufs(fin, "short_max"), 1), "tp": round(P.true_peak(fin), 1),
                               "dur": round(len(fin) / RATE, 2)}}
    print("STING", cat, "chosen v", chosen["variant"], report[cat]["layered"], [(r["variant"], r["score"]) for r in rows], flush=True)
json.dump(report, open(os.path.join(HERE, "stingers.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ГОТОВО")
