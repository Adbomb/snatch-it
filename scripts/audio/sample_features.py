"""Мерки звуков образца для собственных «таких же» звуков (решение владельца 2026-11-30: точных совпадений в библиотеке
нет — делаем свои по конкретному звуку образца). Сам звук образца в наши звуки не входит — только его мерки.

Для каждого звука показа (SEGMENTS из library_match.py — точные отрезки по огибающей): слышимая длина, атака (до пика)
и спад (от пика до −20 дБ), основная частота (pyin; у ударов без тона — частота пика спектра), центр спектра, шумность
(spectral flatness), средний спектр по третьоктавам (для эквалайзера). У шага шкалы — лестница высот: частота каждого
шага в обоих бросках.
Выход — scripts/audio/sample_features.json. Запуск (окружение инструментов): python scripts/audio/sample_features.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from library_match import SEGMENTS, SR, SAMPLE  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "scripts", "audio", "sample_features.json")
# шаги шкалы в обоих бросках (scripts/audio/sample_events.json, группы шкалы)
METER_STEPS = [42.44, 42.77, 43.47, 43.70, 43.93, 44.05, 44.60, 44.97, 45.55, 45.90, 46.13, 46.81,
               80.87, 81.58, 81.81, 82.04, 82.15, 82.72, 83.68, 84.00, 84.21, 84.57, 84.93]
BANDS = [round(31.5 * 2 ** (i / 3), 1) for i in range(28)]  # 31.5 Гц … 16 кГц


def features(s):
    env = librosa.feature.rms(y=s, frame_length=220, hop_length=110)[0]  # 10 мс при 22 050
    db = 20 * np.log10(env + 1e-9)
    k = int(np.argmax(db))
    peak = db[k]
    audible = np.where(db > peak - 30)[0]
    length = (audible[-1] - audible[0] + 1) * 0.005 if len(audible) else len(s) / SR
    attack = k * 0.005 - (audible[0] * 0.005 if len(audible) else 0)
    after = np.where(db[k:] < peak - 20)[0]
    decay = after[0] * 0.005 if len(after) else (len(db) - k) * 0.005
    f0, voiced, _ = librosa.pyin(s, fmin=60, fmax=4000, sr=SR, frame_length=1024, hop_length=128) \
        if len(s) >= 1024 else (np.array([np.nan]), np.array([False]), None)
    pitch = float(np.nanmedian(f0[voiced])) if np.any(voiced) else None
    spec = np.abs(librosa.stft(s, n_fft=2048, hop_length=256)) ** 2
    freqs = librosa.fft_frequencies(sr=SR, n_fft=2048)
    mean = spec.mean(axis=1)
    peak_hz = float(freqs[np.argmax(mean[5:]) + 5])
    centroid = float((freqs * mean).sum() / (mean.sum() + 1e-12))
    flat = float(np.mean(librosa.feature.spectral_flatness(S=np.sqrt(spec))))
    bands = []
    for lo in BANDS:
        hi = lo * 2 ** (1 / 3)
        m = (freqs >= lo) & (freqs < hi)
        bands.append(round(float(10 * np.log10(mean[m].sum() + 1e-12)), 1) if m.any() else None)
    return {"length": round(length, 3), "attack": round(attack, 3), "decay": round(decay, 3),
            "pitch_hz": round(pitch, 1) if pitch else None, "peak_hz": round(peak_hz, 1),
            "centroid_hz": round(centroid, 1), "flatness": round(flat, 3), "bands_db": bands,
            "peak_db": round(float(peak), 1)}


def main():
    x, sr = sf.read(SAMPLE, always_2d=True, dtype="float32")
    x = librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)
    out = {"bands_hz": BANDS}
    for ev, segs in SEGMENTS.items():
        out[ev] = [features(x[int(a * SR) : int(b * SR)]) | {"t": [a, b]} for a, b in segs]
        f = out[ev][0]
        print(f"{ev:18s} длина {f['length']:.2f} атака {f['attack']:.3f} спад {f['decay']:.2f} тон {f['pitch_hz']} "
              f"пик {f['peak_hz']:.0f} центр {f['centroid_hz']:.0f} шум {f['flatness']:.2f}")
    ladder = []
    for t in METER_STEPS:
        f = features(x[int(t * SR) : int((t + 0.12) * SR)])
        ladder.append({"t": t, "pitch_hz": f["pitch_hz"], "peak_hz": f["peak_hz"]})
    out["meter_ladder"] = ladder
    print("лестница шкалы (пик, Гц):", [round(s["peak_hz"]) for s in ladder])
    print("лестница шкалы (тон, Гц):", [s["pitch_hz"] for s in ladder])
    with open(OUT, "w", encoding="utf-8", newline="\n") as fo:
        json.dump(out, fo, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
