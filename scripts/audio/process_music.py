"""Постоянная музыка игры по образцу владельца (2026-11-29): вариант ElevenLabs Music → подгонка к образцу → бесшовная
петля OGG в assets/audio/music/<имя>.ogg. Работает в Blender (aud + numpy); замеры громкости — из process_sfx.py.

1. Эквалайзер по образцу: долгий спектр образца (отрезки ref ниже, без показа броска) и трека по 1/3 октавы;
   поправка = разность, сглажена по соседним полосам, не больше ±9 дБ, ниже 60 Гц — только вниз (тон — как в
   образце, мелодия — своя).
2. Ширина стерео: боковой сигнал усиливается, пока «бок / середина» не станет как в образце (не больше ×3).
3. Петля: длина — целое число тактов (темп из music_prompts.json, 4/4), начало — сильная доля в первых 2 с;
   перекрёстное затухание 100 мс (равная мощность): хвост после конца петли перетекает в её начало — шва нет.
4. Громкость: интегральная −22 LUFS (под звуками показа −14), true peak ≤ −1 dBTP.
Замеры до/после — scripts/audio/music_levels.json.

Запуск: blender -b --factory-startup --python scripts/audio/process_music.py -- <репо> <образец.wav> <имя> <вариант>
"""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx as P  # noqa: E402  (тот же sys.argv: первый аргумент после «--» — репо)

args = sys.argv[sys.argv.index("--") + 1:]
ROOT, REF, NAME, VARIANT = os.path.abspath(args[0]), args[1], args[2], args[3]
RATE = P.RATE
SPEC = json.load(open(os.path.join(HERE, "music_prompts.json"), encoding="utf-8"))[NAME]
REF_SPANS = [(0.0, 5.8), (19.0, 38.0), (68.0, 79.0), (104.0, 112.0)]  # музыка лобби в образце
OUT = os.path.join(ROOT, "assets", "audio", "music")
TARGET_LUFS, BARS_MAX, XF = -22.0, 64, 0.100
EDGES = 25 * 2 ** (np.arange(0, 30) / 3)  # 1/3 октавы от 25 Гц


def ltas(x):
    """Долгий спектр (дБ по 1/3 октавы) и «бок / середина» (дБ)."""
    m = x.mean(axis=1)
    win, hop = 8192, 4096
    f = np.fft.rfftfreq(win, 1 / RATE)
    acc = np.zeros(len(f))
    for i in range(0, len(m) - win, hop):
        acc += np.abs(np.fft.rfft(m[i:i + win] * np.hanning(win))) ** 2
    bands = np.array([acc[(f >= lo) & (f < hi)].sum() + 1e-12 for lo, hi in zip(EDGES[:-1], EDGES[1:])])
    side = (x[:, 0] - x[:, 1]) / 2
    sm = 20 * math.log10(math.sqrt(float(np.mean(side ** 2))) / math.sqrt(float(np.mean(m ** 2))))
    return 10 * np.log10(bands / bands.sum()), sm


def eq(x, gains_db):
    """Поправка спектра: усиление по полосам, линейно между центрами (в частотной области, весь трек)."""
    n = len(x)
    n_fft = 1 << (n - 1).bit_length()
    f = np.fft.rfftfreq(n_fft, 1 / RATE)
    centers = np.sqrt(EDGES[:-1] * EDGES[1:])
    g = 10 ** (np.interp(np.log(np.maximum(f, 1)), np.log(centers), gains_db) / 20)
    out = np.empty_like(x)
    for ch in range(x.shape[1]):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch], n_fft) * g, n_fft)[:n]
    return out


def widen(x, k):
    m, s = x.mean(axis=1), (x[:, 0] - x[:, 1]) / 2 * k
    return np.stack([m + s, m - s], axis=1)


def downbeat(x, bpm):
    """Сильная доля: наибольший всплеск в первых 2 с, сдвинутый так, чтобы следующие доли тоже попадали на всплески."""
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


ref = P.read(REF)
rx = np.concatenate([ref[int(a * RATE):int(b * RATE)] for a, b in REF_SPANS])
x = P.read(os.path.join(ROOT, "assets", "audio", "music_variants", VARIANT))
if x.shape[1] == 1:
    x = np.repeat(x, 2, axis=1)
r_sp, r_sm = ltas(rx)
t_sp, t_sm = ltas(x)
d = np.clip(r_sp - t_sp, -9, 9)
d = np.convolve(np.pad(d, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")  # сглаживание
centers = np.sqrt(EDGES[:-1] * EDGES[1:])
d[centers < 60] = np.minimum(d[centers < 60], 0)  # ниже 60 Гц не поднимаем (гул)
y = eq(x, d)
k = min(3.0, 10 ** ((r_sm - ltas(y)[1]) / 20)) if r_sm > t_sm else 1.0
y = widen(y, k)
# петля из целых тактов
bpm = float(SPEC["bpm"])
bar = 4 * 60 / bpm
s0 = downbeat(y, bpm)
xf = int(XF * RATE)
bars = min(BARS_MAX, int((len(y) - s0 - xf) / RATE / bar))
L = int(round(bars * bar * RATE))
seg = y[s0:s0 + L].copy()
tail = y[s0 + L:s0 + L + xf]
t = np.linspace(0, math.pi / 2, xf)[:, None]
seg[:xf] = seg[:xf] * np.sin(t) + tail * np.cos(t)
# громкость и пик
gain = 10 ** ((TARGET_LUFS - P.lufs(seg, "integrated")) / 20)
out = seg * gain
if P.true_peak(out) > P.CEIL - 0.3:
    out = P.limit(out, P.CEIL - 0.3)
os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, NAME + ".ogg")
P.write(path, out)
fin = P.read(path)
f_sp, f_sm = ltas(fin)
levels = {"variant": VARIANT, "bpm": bpm, "bars": bars, "loop_s": round(L / RATE, 3), "start_s": round(s0 / RATE, 3),
          "eq_db": [round(float(v), 1) for v in d], "side_gain": round(k, 2),
          "side_mid_db": {"образец": round(r_sm, 1), "до": round(t_sm, 1), "после": round(f_sm, 1)},
          "spectrum_rms_diff_db": {"до": round(float(np.sqrt(np.mean((r_sp - t_sp)[3:28] ** 2))), 1),
                                   "после": round(float(np.sqrt(np.mean((r_sp - f_sp)[3:28] ** 2))), 1)},
          "lufs": round(P.lufs(fin, "integrated"), 1), "tp": round(P.true_peak(fin), 1),
          "seam": round(float(np.max(np.abs(fin[0] - fin[-1]))), 3)}
lp = os.path.join(HERE, "music_levels.json")
allv = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
allv[NAME] = levels
json.dump(allv, open(lp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("MUSIC", json.dumps(levels, ensure_ascii=False))
