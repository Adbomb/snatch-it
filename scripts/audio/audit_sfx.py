"""Проверка звуков на «помехи» (владелец 2026-11-29: «звук поимки с помехами»). Работает в Blender (aud + numpy).

Для каждого файла assets/audio/sfx/*.ogg (и записей, если переданы):
- пик (dBFS) и число сэмплов на потолке (|x| ≥ 0.999) — перегруз;
- шумовой пол: 10-й процентиль громкости по 50 мс относительно пика (дБ) — чем выше, тем больше шипения в паузах;
- доля энергии выше 10 кГц в тихих местах — шипение генерации;
- «металл»: в 2–12 кГц отношение самых сильных узких пиков спектра к медиане (дБ) — звенящие тональные артефакты;
- цифровая тишина в записях: отрезки ≥ 0.25 с, где |x| < 1e-4.
Пишет scripts/audio/sfx_audit.json. Запуск: blender -b --factory-startup --python scripts/audio/audit_sfx.py -- <репо> [запись.mp4 ...]
"""

import glob
import json
import math
import os
import sys

import aud
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
ROOT = os.path.abspath(args[0])
RECS = args[1:]
RATE = 44100


def read(path):
    x = np.asarray(aud.Sound(path).resample(RATE, True).data(), dtype=np.float64)
    return x if x.ndim == 2 else x[:, None]


def audit(path, rec=False):
    x = read(path)
    m = x.mean(axis=1)
    peak = float(np.abs(x).max())
    clip = int((np.abs(x) >= 0.999).sum())
    hop = int(0.05 * RATE)
    rms = np.array([math.sqrt(float(np.mean(m[i:i + hop] ** 2)) + 1e-12) for i in range(0, len(m) - hop, hop)])
    db = 20 * np.log10(rms / max(rms.max(), 1e-9))
    floor = float(np.percentile(db, 10)) if len(db) else 0.0
    # тихие куски (ниже −30 дБ от пика, но не цифровая тишина): доля энергии выше 10 кГц
    quiet = [i for i, v in enumerate(db) if -50 < v < -30]
    hf = 0.0
    if quiet:
        seg = np.concatenate([m[i * hop:(i + 1) * hop] for i in quiet[:200]])
        sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
        f = np.fft.rfftfreq(len(seg), 1 / RATE)
        hf = float(sp[f > 10000].sum() / (sp.sum() + 1e-12))
    # «металл»: узкие пики 2–12 кГц в громкой части
    loud = m[np.argmax(np.abs(m)):][: RATE] if len(m) > 2048 else m
    n = min(len(loud), 16384)
    sp = np.abs(np.fft.rfft(loud[:n] * np.hanning(n)))
    f = np.fft.rfftfreq(n, 1 / RATE)
    band = sp[(f > 2000) & (f < 12000)]
    metal = float(20 * np.log10(np.sort(band)[-5:].mean() / (np.median(band) + 1e-12))) if len(band) > 10 else 0.0
    out = {"peak_dbfs": round(20 * math.log10(max(peak, 1e-9)), 2), "clipped_samples": clip,
           "noise_floor_db": round(floor, 1), "hf_in_quiet": round(hf, 3), "metal_db": round(metal, 1),
           "dur": round(len(m) / RATE, 2)}
    if rec:
        silent = np.abs(m) < 1e-4
        runs, cur = [], 0
        for i, s in enumerate(silent):
            if s:
                cur += 1
            else:
                if cur >= 0.25 * RATE:
                    runs.append((round((i - cur) / RATE, 2), round(cur / RATE, 2)))
                cur = 0
        if cur >= 0.25 * RATE:
            runs.append((round((len(m) - cur) / RATE, 2), round(cur / RATE, 2)))
        out["digital_silence"] = runs
        # пики по секундам
        out["per_sec_peak_dbfs"] = [round(20 * math.log10(max(float(np.abs(x[i:i + RATE]).max()), 1e-9)), 1)
                                    for i in range(0, len(x), RATE)]
    return out


report = {"sfx": {}, "recordings": {}}
for p in sorted(glob.glob(os.path.join(ROOT, "assets", "audio", "sfx", "*.ogg"))):
    report["sfx"][os.path.basename(p)[:-4]] = audit(p)
for p in sorted(glob.glob(os.path.join(ROOT, "assets", "audio", "music", "*.ogg"))):
    report["sfx"]["Music." + os.path.basename(p)[:-4]] = audit(p)
for p in RECS:
    report["recordings"][os.path.basename(p)] = audit(p, rec=True)
json.dump(report, open(os.path.join(ROOT, "scripts", "audio", "sfx_audit.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
for k, v in report["sfx"].items():
    print("SFX", k, v)
for k, v in report["recordings"].items():
    print("REC", k, {kk: vv for kk, vv in v.items() if kk != "per_sec_peak_dbfs"})
