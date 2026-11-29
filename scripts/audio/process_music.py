"""Музыка игры по образцу владельца (2026-11-29), версия 2 (правки владельца: стык петли и моно): вариант ElevenLabs
Music → подгонка к образцу → бесшовная петля OGG в assets/audio/music/<имя>.ogg. Работает в Blender (aud + numpy);
замеры громкости — из process_sfx.py. Параметры трека — scripts/audio/music_prompts.json: bpm, spans (отрезки
образца с этой музыкой), bars [от, до] (длина петли в тактах), lufs, pitch (полутонов; темп сервиса не совпал —
трек замедляется передискретизацией, высота опускается на столько же).

1. Эквалайзер по образцу: долгий спектр образца и трека по 1/3 октавы; поправка = разность, сглажена, ±9 дБ, ниже
   60 Гц — только вниз (тон — как в образце, мелодия — своя).
2. Стерео по полосам (владелец: ширину оставить, мелодию и бас — по центру): «бок / середина» ниже 200 Гц — −15 дБ,
   200–2000 Гц — −6 дБ (корреляция каналов ≥ 0.5), выше — как в образце, но потеря при сведении в моно ≤ 1.5 дБ.
3. Петля: окно из целых тактов от сильной доли, взятое там, где музыка звучит ровно: громкость первой и последней
   секунды — 0.8…1.25 средней по петле (у сервиса трек в конце затухает — конец не берётся); самое длинное такое окно.
   Перекрёстное затухание 100 мс (равная мощность): хвост после конца петли перетекает в её начало — шва нет.
4. Громкость: интегральная lufs (лобби −22, бросок −21), true peak ≤ −1 dBTP.
Замеры (корреляция 200–2000 Гц, потеря в моно, громкость начала и конца) — scripts/audio/music_levels.json.

Запуск: blender -b --factory-startup --python scripts/audio/process_music.py -- <репо> <образец.wav> <имя> <вариант>
"""

import json
import math
import os
import sys

import aud
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx as P  # noqa: E402  (тот же sys.argv: первый аргумент после «--» — репо)

args = sys.argv[sys.argv.index("--") + 1:]
ROOT, REF, NAME, VARIANT = os.path.abspath(args[0]), args[1], args[2], args[3]
RATE = P.RATE
SPEC = json.load(open(os.path.join(HERE, "music_prompts.json"), encoding="utf-8"))[NAME]
OUT = os.path.join(ROOT, "assets", "audio", "music")
XF = 0.100
EDGES = 25 * 2 ** (np.arange(0, 30) / 3)  # 1/3 октавы от 25 Гц
CENTERS = np.sqrt(EDGES[:-1] * EDGES[1:])
SIDE_LOW, SIDE_MID, MONO_LOSS = -15.0, -6.0, 1.5


def read_pitched(path, semitones):
    """Чтение с замедлением на semitones полутонов (отрицательное — ниже и медленнее)."""
    rate = RATE if not semitones else int(round(RATE * 2 ** (-semitones / 12)))
    x = np.asarray(aud.Sound(path).resample(rate, True).data(), dtype=np.float64)
    x = x if x.ndim == 2 else x[:, None]
    return np.repeat(x, 2, axis=1) if x.shape[1] == 1 else x


def band_powers(sig):
    n_fft = 1 << (len(sig) - 1).bit_length()
    sp = np.abs(np.fft.rfft(sig, n_fft)) ** 2
    f = np.fft.rfftfreq(n_fft, 1 / RATE)
    return np.array([sp[(f >= lo) & (f < hi)].sum() + 1e-12 for lo, hi in zip(EDGES[:-1], EDGES[1:])])


def ltas(x):
    """Долгий спектр середины (дБ по 1/3 октавы, доли) и «бок / середина» по полосам (дБ)."""
    m, s = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2
    pm, ps = band_powers(m), band_powers(s)
    return 10 * np.log10(pm / pm.sum()), 10 * np.log10(ps / pm), pm, ps


def apply_bands(sig, gains_db):
    n = len(sig)
    n_fft = 1 << (n - 1).bit_length()
    f = np.fft.rfftfreq(n_fft, 1 / RATE)
    g = 10 ** (np.interp(np.log(np.maximum(f, 1)), np.log(CENTERS), gains_db) / 20)
    return np.fft.irfft(np.fft.rfft(sig, n_fft) * g, n_fft)[:n]


def stereo_stats(x):
    """Корреляция каналов в 200–2000 Гц и потеря громкости при сведении в моно (дБ)."""
    def bandpass(sig):
        n_fft = 1 << (len(sig) - 1).bit_length()
        f = np.fft.rfftfreq(n_fft, 1 / RATE)
        X = np.fft.rfft(sig, n_fft)
        X[(f < 200) | (f > 2000)] = 0
        return np.fft.irfft(X, n_fft)[:len(sig)]
    lb, rb = bandpass(x[:, 0]), bandpass(x[:, 1])
    corr = float(np.sum(lb * rb) / math.sqrt(float(np.sum(lb ** 2) * np.sum(rb ** 2)) + 1e-12))
    mono = (x[:, 0] + x[:, 1]) / 2
    loss = 10 * math.log10(float(np.mean(mono ** 2)) / float(np.mean((x[:, 0] ** 2 + x[:, 1] ** 2) / 2)))
    return round(corr, 2), round(loss, 2)


def downbeat(x, bpm):
    """Сильная доля: сдвиг в первых 2 с, при котором доли чаще всего попадают на всплески."""
    m = np.abs(x.mean(axis=1))
    hop = 256
    env = np.array([m[i:i + hop].mean() for i in range(0, min(len(m), RATE * 12), hop)])
    flux = np.maximum(0, np.diff(env))
    beat = 60 / bpm * RATE / hop
    best, at = -1, 0
    for s in range(0, int(2 * RATE / hop)):
        idx = (s + beat * np.arange(0, 16)).astype(int)
        idx = idx[idx < len(flux)]
        sc = flux[idx].sum()
        if sc > best:
            best, at = sc, s
    return at * hop


def rms(a):
    return math.sqrt(float(np.mean(a ** 2)) + 1e-12)


def ends(seg):
    sec = RATE
    mean = rms(seg)
    return rms(seg[:sec]) / mean, rms(seg[-sec:]) / mean


ref = P.read(REF)
spans = SPEC["spans"]
rx = np.concatenate([ref[int(a * RATE):int(b * RATE)] for a, b in spans])
pitch = float(SPEC.get("pitch", 0))
x = read_pitched(os.path.join(ROOT, "assets", "audio", "music_variants", VARIANT), pitch)
bpm = float(SPEC["bpm"]) * (2 ** (pitch / 12) if pitch else 1) if SPEC.get("source_bpm") is None else \
    float(SPEC["source_bpm"]) * 2 ** (pitch / 12)
r_sp, r_side, _, _ = ltas(rx)
t_sp, t_side, _, _ = ltas(x)
# 1. эквалайзер (один на оба канала: на середину и бок одинаково)
d = np.clip(r_sp - t_sp, -9, 9)
d = np.convolve(np.pad(d, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
d[CENTERS < 60] = np.minimum(d[CENTERS < 60], 0)
m = apply_bands(x.mean(axis=1), d)
s = apply_bands((x[:, 0] - x[:, 1]) / 2, d)
# 2. стерео по полосам
_, side_now, pm, ps = ltas(np.stack([m + s, m - s], axis=1))
target = np.where(CENTERS < 200, SIDE_LOW, np.where(CENTERS <= 2000, SIDE_MID, r_side))
target = np.minimum(target, np.where(CENTERS > 2000, r_side, target))
for _ in range(20):  # верх ужимается, пока потеря в моно не станет ≤ MONO_LOSS
    want = pm * 10 ** (target / 10)
    loss = 10 * math.log10(1 + want.sum() / pm.sum())
    if loss <= MONO_LOSS - 0.1:
        break
    target = np.where(CENTERS > 2000, target - 0.5, target)
sg = np.clip(target - side_now, -30, 9.5)  # дБ к боку по полосам (не шире ×3)
sg = np.convolve(np.pad(sg, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
s = apply_bands(s, sg)
y = np.stack([m + s, m - s], axis=1)
# 3. петля: самое длинное окно из целых тактов с ровной громкостью на концах
bar = 4 * 60 / bpm
s0 = downbeat(y, bpm)
xf = int(XF * RATE)
bmin, bmax = SPEC["bars"]
best = None
for bars in range(bmax, bmin - 1, -1):
    L = int(round(bars * bar * RATE))
    k = 0
    while True:
        a = s0 + int(round(k * bar * RATE))
        if a + L + xf > len(y):
            break
        head, tail = ends(y[a:a + L])
        bad = max(abs(math.log(head)), abs(math.log(tail)))
        if head >= 0.8 and tail >= 0.8 and head <= 1.25 and tail <= 1.25 and (best is None or bad < best[0] - 1e-9
                                                                                  and best[1] == bars):
            best = (bad, bars, a, L)
        k += 1
    if best:
        break
if best is None:
    sys.exit(f"нет окна {bmin}–{bmax} тактов с ровными концами")
_, bars, a, L = best
seg = y[a:a + L].copy()
tail = y[a + L:a + L + xf]
t = np.linspace(0, math.pi / 2, xf)[:, None]
seg[:xf] = seg[:xf] * np.sin(t) + tail * np.cos(t)
# 4. громкость и пик
out = seg * 10 ** ((float(SPEC["lufs"]) - P.lufs(seg, "integrated")) / 20)
if P.true_peak(out) > P.CEIL - 0.3:
    out = P.limit(out, P.CEIL - 0.3)
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, NAME + ".ogg")
P.write(path, out)
fin = P.read(path)
f_sp, f_side, _, _ = ltas(fin)
corr0, loss0 = stereo_stats(x)
corr1, loss1 = stereo_stats(fin)
h, tl = ends(fin)
levels = {"variant": VARIANT, "pitch": pitch, "bpm": round(bpm, 1), "bars": bars, "loop_s": round(L / RATE, 3),
          "start_s": round(a / RATE, 3), "eq_db": [round(float(v), 1) for v in d],
          "side_db_by_band": [round(float(v), 1) for v in f_side],
          "corr_200_2000": {"до": corr0, "после": corr1}, "mono_loss_db": {"до": loss0, "после": loss1},
          "rms": {"средняя": round(rms(fin), 4), "первая секунда": round(rms(fin[:RATE]), 4),
                  "последняя секунда": round(rms(fin[-RATE:]), 4), "последние 0.5 с": round(rms(fin[-RATE // 2:]), 4),
                  "первая / средняя": round(h, 2), "последняя / средняя": round(tl, 2)},
          "spectrum_rms_diff_db": {"до": round(float(np.sqrt(np.mean((r_sp - t_sp)[3:28] ** 2))), 1),
                                   "после": round(float(np.sqrt(np.mean((r_sp - f_sp)[3:28] ** 2))), 1)},
          "lufs": round(P.lufs(fin, "integrated"), 1), "tp": round(P.true_peak(fin), 1),
          "seam": round(float(np.max(np.abs(fin[0] - fin[-1]))), 3)}
lp = os.path.join(HERE, "music_levels.json")
allv = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
allv[NAME] = levels
json.dump(allv, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("MUSIC", json.dumps(levels, ensure_ascii=False))
