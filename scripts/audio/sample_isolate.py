"""Собственный спектр звука образца без музыки под ним — мерка для своих «таких же» звуков (владелец 2026-11-30).

Музыка в образце звучит под звуками. Спектр фона — медиана мел-спектра за BG_S до звука (если там другой звук — после
звука); фон вычитается из мел-спектра события по кадрам (ниже нуля — пол). Сам звук образца в наши звуки не входит:
отсюда берутся только мерки (спектр по полосам, огибающая, длина, частота пика) и мел-спектрограмма для сравнения.
Функции: isolated(x, a, b) → лог-мел события без фона; measure(...) → мерки. Отрезки — library_match.SEGMENTS.
Запуск: python scripts/audio/sample_isolate.py — печать мерок и лестницы шкалы, scripts/audio/sample_isolated.json.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from library_match import SAMPLE, SEGMENTS, SR  # noqa: E402
from sample_features import METER_STEPS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "scripts", "audio", "sample_isolated.json")
HOP, NMEL, BG_S = 256, 64, 0.35
MEL_HZ = librosa.mel_frequencies(n_mels=NMEL, fmax=SR / 2)


def melpow(x):
    return librosa.feature.melspectrogram(y=x, sr=SR, n_fft=1024, hop_length=HOP, n_mels=NMEL)


def load_sample():
    x, sr = sf.read(SAMPLE, always_2d=True, dtype="float32")
    return librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)


def isolated(x, a, b, bg=None):
    """Мел-мощность события [a, b] без фона; bg — (начало, конец) фона, по умолчанию BG_S до звука."""
    ev = melpow(x[int(a * SR) : int(b * SR)])
    ba, bb = bg or (max(0.0, a - BG_S), a)
    back = np.median(melpow(x[int(ba * SR) : int(bb * SR)]), axis=1, keepdims=True)
    clean = np.maximum(ev - back, ev.max() * 1e-6)
    return clean


def measure(clean):
    frame = clean.sum(axis=0)
    db = 10 * np.log10(frame + 1e-12)
    k = int(np.argmax(db))
    on = np.where(db > db[k] - 30)[0]
    hop_s = HOP / SR
    after = np.where(db[k:] < db[k] - 20)[0]
    spec = clean.mean(axis=1)
    return {
        "length": round((on[-1] - on[0] + 1) * hop_s, 3) if len(on) else 0.0,
        "attack": round((k - (on[0] if len(on) else 0)) * hop_s, 3),
        "decay": round((after[0] if len(after) else len(db) - k) * hop_s, 3),
        "peak_hz": round(float(MEL_HZ[int(np.argmax(spec))]), 1),
        "centroid_hz": round(float((MEL_HZ * spec).sum() / (spec.sum() + 1e-12)), 1),
        "mel_db": [round(float(v), 1) for v in 10 * np.log10(spec + 1e-12)],
        "env_db": [round(float(v), 1) for v in db],
    }


def main():
    x = load_sample()
    out = {"mel_hz": [round(float(f), 1) for f in MEL_HZ]}
    for ev, segs in SEGMENTS.items():
        out[ev] = [measure(isolated(x, a, b)) | {"t": [a, b]} for a, b in segs]
        m = out[ev][0]
        print(f"{ev:18s} длина {m['length']:.2f} атака {m['attack']:.3f} спад {m['decay']:.2f} "
              f"пик {m['peak_hz']:.0f} Гц центр {m['centroid_hz']:.0f} Гц")
    ladder = []
    for t in METER_STEPS:
        c = isolated(x, t, t + 0.12)
        spec = c.mean(axis=1)
        hi = MEL_HZ >= 1000
        ladder.append({"t": t, "peak_hz": round(float(MEL_HZ[hi][np.argmax(spec[hi])]), 1),
                       "all_peak_hz": round(float(MEL_HZ[np.argmax(spec)]), 1)})
    out["meter_ladder"] = ladder
    print("шкала, пик выше 1 кГц:", [round(s["peak_hz"]) for s in ladder])
    print("шкала, пик всего:", [round(s["all_peak_hz"]) for s in ladder])
    with open(OUT, "w", encoding="utf-8", newline="\n") as fo:
        json.dump(out, fo, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
