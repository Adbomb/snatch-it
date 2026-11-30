"""Лист сравнения «образец → наш» для владельца (решение 2026-11-30): по каждому звуку показа — отрезок видео-образца,
пауза, наш подогнанный звук (scripts/audio/own_fit.py, лучший вариант). Громкость выровнена: RMS звучащей части
−20 dBFS у обоих. Шаг шкалы — ещё последовательность: наш звук на лестнице высот образца в те же моменты, что шаги
первого броска (без звука образца). Файлы WAV во временную папку; MP3 делает Blender (scripts/review — в отчёт).
Запуск (окружение инструментов): python scripts/audio/own_sheet.py <папка>
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from library_match import SEGMENTS, SR  # noqa: E402
from sample_isolate import load_sample  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIT = json.load(open(os.path.join(ROOT, "scripts", "audio", "own_fit.json"), encoding="utf-8"))
ISO = json.load(open(os.path.join(ROOT, "scripts", "audio", "sample_isolated.json"), encoding="utf-8"))
OWN = r"C:\Users\uzhgb\snatch-it-tools\refs\own"
PAD, GAP = 0.25, 0.7


def level(y, rms_db=-20.0):
    loud = y[np.abs(y) > np.abs(y).max() * 0.05] if np.any(y) else y
    r = float(np.sqrt(np.mean(loud**2))) if len(loud) else 1e-6
    y = y * (10 ** (rms_db / 20) / max(r, 1e-6))
    return y * min(1.0, 0.89 / (np.abs(y).max() + 1e-9))


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    x = load_sample()
    sil = np.zeros(int(GAP * SR), dtype=np.float32)
    allparts = []
    for i, ev in enumerate(FIT, 1):
        a, b = SEGMENTS[ev][0]
        s = x[int((a - PAD) * SR) : int((b + PAD) * SR)]
        own, _ = sf.read(os.path.join(OWN, FIT[ev]["best"]["file"]), dtype="float32")
        clip = np.concatenate([level(s), sil, level(own)]).astype(np.float32)
        name = f"{i:02d}_{ev}.wav"
        sf.write(os.path.join(out, name), clip, SR)
        allparts += [clip, np.zeros(int(1.2 * SR), dtype=np.float32)]
        print(name, round(len(clip) / SR, 2), "с")
    # шаг шкалы на лестнице высот образца (моменты и частоты шагов первого броска)
    ladder = [s for s in ISO["meter_ladder"] if s["t"] < 60]
    base = FIT["10_meter_step"]["best"]
    step, _ = sf.read(os.path.join(OWN, base["file"]), dtype="float32")
    ref_hz = float(np.median([s["peak_hz"] for s in ladder]))
    t0 = ladder[0]["t"] - 0.2
    seq = np.zeros(int((ladder[-1]["t"] - t0 + 0.6) * SR), dtype=np.float32)
    for s in ladder:
        st = 12 * np.log2(s["peak_hz"] / ref_hz)
        z = librosa.effects.pitch_shift(step, sr=SR, n_steps=float(np.clip(st, -12, 12))) if abs(st) > 0.1 else step
        k = int((s["t"] - t0) * SR)
        seq[k : k + len(z)] += z[: len(seq) - k]
    sample_seq = x[int(t0 * SR) : int(t0 * SR) + len(seq)]
    clip = np.concatenate([level(sample_seq), sil, level(seq)]).astype(np.float32)
    sf.write(os.path.join(out, "11_shkala_lestnica.wav"), clip, SR)
    allparts += [clip]
    sf.write(os.path.join(out, "00_vse_podryad.wav"), np.concatenate(allparts).astype(np.float32), SR)
    print("лестница: шагов", len(ladder), "опорная частота", round(ref_hz), "Гц")


if __name__ == "__main__":
    main()
