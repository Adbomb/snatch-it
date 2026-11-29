"""Обработка звуков показа (D75): варианты assets/audio/sfx_variants/<имя>_v<N>.mp3 → замеры, выбор лучшего, выравнивание
громкости, OGG Vorbis в assets/audio/sfx/<имя>.ogg. Работает в Blender (модуль aud, без внешних программ).

Выбор (послушать варианты сам скрипт не может — только замеры; все варианты остаются, владелец может заменить):
длина ближе к заказанной, звук начинается сразу (разовые), мало тишины, у петель — незаметный шов (громкость и
сигнал на стыке конца и начала). Громкость: среднеквадратичная к TARGET_RMS, пик не выше PEAK.
Замеры и выбор — scripts/audio/sfx_pick.json.

Запуск: blender -b --factory-startup --python scripts/audio/process_sfx.py -- <репо>
"""

import json
import math
import os
import sys

import aud
import numpy as np

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
VAR = os.path.join(ROOT, "assets", "audio", "sfx_variants")
OUT = os.path.join(ROOT, "assets", "audio", "sfx")
PROMPTS = json.load(open(os.path.join(ROOT, "scripts", "audio", "sfx_prompts.json"), encoding="utf-8"))
PICK = os.path.join(ROOT, "scripts", "audio", "sfx_pick.json")
TARGET_RMS = 10 ** (-18 / 20)  # −18 dBFS
PEAK = 10 ** (-1 / 20)  # −1 dBFS
os.makedirs(OUT, exist_ok=True)


def db(x):
    return 20 * math.log10(max(x, 1e-9))


def measure(path, spec):
    s = aud.Sound(path)
    rate = int(s.specs[0])
    a = s.data()
    mono = a.mean(axis=1) if a.ndim > 1 else a
    n = len(mono)
    dur = n / rate
    fr = max(1, int(0.02 * rate))
    frames = [mono[i:i + fr] for i in range(0, n - fr + 1, fr)]
    rms_f = np.array([math.sqrt(float(np.mean(f * f))) for f in frames]) if frames else np.array([0.0])
    peak = float(np.max(np.abs(mono))) if n else 0.0
    rms = math.sqrt(float(np.mean(mono * mono))) if n else 0.0
    loud = rms_f > 10 ** (-45 / 20)
    silence = 1 - float(np.mean(loud)) if len(loud) else 1.0
    onset = next((i * 0.02 for i, v in enumerate(rms_f) if v > 10 ** (-30 / 20)), dur)
    seam = 0.0
    if spec.get("loop") and n > 2 * fr:
        head = math.sqrt(float(np.mean(mono[:fr] ** 2)))
        tail = math.sqrt(float(np.mean(mono[-fr:] ** 2)))
        seam = abs(db(head) - db(tail)) + 20 * abs(float(mono[0] - mono[-1]))
    want = spec["seconds"]
    pen = 3 * abs(dur - want) / want + 2 * max(0.0, silence - (0.35 if not spec.get("loop") else 0.05))
    if not spec.get("loop"):
        pen += 4 * max(0.0, onset - 0.06)
    pen += 0.15 * seam
    pen += 0.5 if rms < 10 ** (-40 / 20) else 0.0  # почти тишина
    return {"dur": round(dur, 2), "peak_db": round(db(peak), 1), "rms_db": round(db(rms), 1),
            "silence": round(silence, 2), "onset": round(onset, 2), "seam": round(seam, 2), "penalty": round(pen, 3),
            "rms": rms, "peak": peak}


pick = {}
for name, spec in PROMPTS.items():
    variants = sorted(f for f in os.listdir(VAR) if f.startswith(name + "_v") and f.endswith(".mp3"))
    if not variants:
        print("нет вариантов", name)
        continue
    scores = {f: measure(os.path.join(VAR, f), spec) for f in variants}
    best = min(scores, key=lambda f: scores[f]["penalty"])
    m = scores[best]
    gain = min(TARGET_RMS / max(m["rms"], 1e-9), PEAK / max(m["peak"], 1e-9))
    snd = aud.Sound(os.path.join(VAR, best)).volume(gain)
    path = os.path.join(OUT, name + ".ogg")
    if os.path.exists(path):
        os.remove(path)
    snd.write(path, 44100, aud.CHANNELS_STEREO, aud.FORMAT_FLOAT32, aud.CONTAINER_OGG, aud.CODEC_VORBIS, 160000)
    pick[name] = {"best": best, "gain_db": round(db(gain), 1), "loop": bool(spec.get("loop")),
                  "variants": {f: {k: v for k, v in s.items() if k not in ("rms", "peak")} for f, s in scores.items()}}
    print("PICK", name, best, f"усиление {db(gain):+.1f} дБ")
json.dump(pick, open(PICK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ГОТОВО", len(pick))
