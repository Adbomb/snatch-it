"""Свои «такие же» звуки (решение владельца 2026-11-30): вариант ElevenLabs подгоняется к конкретному звуку образца.

Мерка — собственный спектр звука образца без музыки (sample_isolate.isolated); сам звук образца в результат не входит.
Подгонка варианта:
1) тишина в начале срезается; длина — растяжение без смены высоты (librosa time_stretch, ×0.5…2), иначе — обрезка;
   петли (14, 15) — просто первые L секунд;
2) высота — у звуков с тоном (TONAL) перебор сдвига ±7 пт по оценке (пик спектра образца сбит музыкой);
3) эквалайзер — разница средних мел-спектров по полосам, сглаженная, ±12 дБ (STFT);
4) огибающая — разница громкости по кадрам (±12 дБ, сглажено);
5) пик −1 дБ.
Оценка: mel — как мерка «образец ↔ образец»: наш звук на музыке образца перед событием против отрезка образца (mix_score);
порог SAME 0.8; среди прошедших — лучший по CLAP «звук к звуку» к отрезку образца. Память — ai_eval.guard.
Выход: snatch-it-tools\\refs\\own\\<событие>_<вариант>.wav, scripts/audio/own_fit.json, сводка.
Запуск (окружение инструментов): python scripts/audio/own_fit.py [событие ...]
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from library_match import SEGMENTS, SR  # noqa: E402
from sample_isolate import HOP, MEL_HZ, NMEL, isolated, load_sample, measure, melpow  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VAR = os.path.join(ROOT, "assets", "audio", "sfx_variants")
OUT_DIR = r"C:\Users\uzhgb\snatch-it-tools\refs\own"
OUT = os.path.join(ROOT, "scripts", "audio", "own_fit.json")
SAME = 0.8
NAMES = {"10_meter_step": "M10_Step", "11_perfect": "M11_Perfect", "12_power_plus": "M12_Power",
         "13_throw": "M13_Throw", "14_flight_loop": "M14_Flight", "15_approach_tick": "M15_Approach",
         "16_land": "M16_Land", "17_ding_letters": "M17_Ding", "18_riser": "M18_Riser",
         "19_reveal_hit": "M19_Reveal"}
TONAL = {"10_meter_step", "11_perfect", "12_power_plus", "17_ding_letters", "18_riser", "19_reveal_hit"}
LOOPS = {"14_flight_loop", "15_approach_tick"}
N_FFT = 1024


def peak_hz(melspec, lo=300.0):
    spec = melspec.mean(axis=1)
    m = MEL_HZ >= lo
    return float(MEL_HZ[m][np.argmax(spec[m])])


def mel_corr_mats(A, B):
    """Лучшая корреляция Пирсона двух лог-мел-спектрограмм при сдвиге короткой по длинной."""
    if A.shape[1] > B.shape[1]:
        A, B = B, A
    n = A.shape[1]
    va = A - A.mean()
    na = np.linalg.norm(va) + 1e-9
    best = -1.0
    for k in range(0, B.shape[1] - n + 1):
        w = B[:, k : k + n]
        vb = w - w.mean()
        best = max(best, float((va * vb).sum() / (na * (np.linalg.norm(vb) + 1e-9))))
    return best


def mix_score(z, x, a, b):
    """Сравнение в тех же условиях, что мерка «образец ↔ образец» (0.89–0.99): наш звук кладётся на музыку образца
    перед событием (тот же уровень, что у звука образца над музыкой) и сравнивается с отрезком образца по лог-мел.
    Музыка — только подложка для мерки; звук образца в результат не входит."""
    n = int((b - a) * SR)
    ev = x[int(a * SR) : int(a * SR) + n]
    bg = x[max(0, int((a - 0.02) * SR) - n) : int((a - 0.02) * SR)]
    if len(bg) < n:
        bg = np.pad(bg, (n - len(bg), 0))
    own_energy = max(float((ev**2).sum() - (bg**2).sum()), float((ev**2).sum()) * 0.05)
    zz = np.zeros(n, dtype=np.float32)
    zz[: min(n, len(z))] = z[:n]
    g = np.sqrt(own_energy / (float((zz**2).sum()) + 1e-12))
    mix = bg + g * zz
    return mel_corr_mats(np.log(melpow(ev) + 1e-6), np.log(melpow(mix) + 1e-6))


def smooth(v, k=3):
    return np.convolve(v, np.ones(k) / k, mode="same")


def fit(y, target, ev, length, shift=None):
    loud = np.abs(y) > np.abs(y).max() * 0.01
    y = y[np.argmax(loud):] if loud.any() else y
    # длина
    if ev in LOOPS:
        y = y[: int(length * SR)]
    else:
        db = 20 * np.log10(librosa.feature.rms(y=y, frame_length=512, hop_length=128)[0] + 1e-9)
        on = np.where(db > db.max() - 30)[0]
        own = (on[-1] - on[0] + 1) * 128 / SR if len(on) else len(y) / SR
        rate = own / max(length, 0.03)
        if 0.5 <= rate <= 2.0:
            y = librosa.effects.time_stretch(y, rate=rate)
        y = y[: int((length + 0.05) * SR)]
    # высота
    shift = float(shift or 0.0)
    if shift and len(y) >= 2048:
        y = librosa.effects.pitch_shift(y, sr=SR, n_steps=shift)
    # эквалайзер по полосам мел → по частотам STFT
    S = librosa.stft(y, n_fft=N_FFT, hop_length=HOP)
    freqs = librosa.fft_frequencies(sr=SR, n_fft=N_FFT)
    tgt = 10 * np.log10(target.mean(axis=1) + 1e-12)
    cur = 10 * np.log10(melpow(y).mean(axis=1) + 1e-12)
    diff = smooth(np.clip((tgt - tgt.max()) - (cur - cur.max()), -12, 12))
    gain = 10 ** (np.interp(freqs, MEL_HZ, diff) / 20)
    S = S * gain[:, None]
    # огибающая по кадрам
    y = librosa.istft(S, hop_length=HOP, length=len(y))
    te = 10 * np.log10(target.sum(axis=0) + 1e-12)
    ye = 10 * np.log10(melpow(y).sum(axis=0) + 1e-12)
    n = min(len(te), len(ye))
    if n > 2:
        d = np.clip((te[:n] - te.max()) - (ye[:n] - ye.max()), -12, 12)
        d = smooth(d)
        frame_gain = 10 ** (np.concatenate([d, np.full(max(0, len(ye) - n), d[-1])]) / 20)
        S = librosa.stft(y, n_fft=N_FFT, hop_length=HOP)
        S = S * frame_gain[None, : S.shape[1]]
        y = librosa.istft(S, hop_length=HOP, length=len(y))
    y = y * (10 ** (-1 / 20) / (np.abs(y).max() + 1e-9))
    return y.astype(np.float32), shift


def main():
    events = sys.argv[1:] or list(NAMES)
    x = load_sample()
    os.makedirs(OUT_DIR, exist_ok=True)
    model = ai_eval.clap_model(False)
    result = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for ev in events:
        a, b = SEGMENTS[ev][0]
        target = isolated(x, a, b)
        m = measure(target)
        seg_path = os.path.join(OUT_DIR, f"sample_{ev}.wav")
        sf.write(seg_path, x[int(a * SR) : int(b * SR)], SR)
        seg_emb = ai_eval.audio_embed(model, [seg_path])[0]
        T = np.log(target + 1e-6)
        rows = []
        name = NAMES[ev]
        files = sorted(f for f in os.listdir(VAR) if f.startswith(name + "_v"))
        for f in files:
            y, sr = sf.read(os.path.join(VAR, f), always_2d=True, dtype="float32")
            y = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=SR)
            raw = mix_score(y, x, a, b)
            # высота — перебором по оценке в тех же условиях (пик спектра образца сбит музыкой): шаг 2, затем ±1
            shifts = [0]
            if ev in TONAL:
                coarse = {s: mix_score(fit(y, target, ev, m["length"], s)[0], x, a, b) for s in range(-7, 8, 2)}
                c0 = max(coarse, key=coarse.get)
                shifts = sorted({c0 - 1, c0, c0 + 1, 0} & set(range(-7, 8)))
            scored = [(mix_score(fit(y, target, ev, m["length"], s)[0], x, a, b), s) for s in shifts]
            mel, best_shift = max(scored)
            z, shift = fit(y, target, ev, m["length"], best_shift)
            out_path = os.path.join(OUT_DIR, f"{ev}_{f.replace('.mp3', '.wav')}")
            sf.write(out_path, z, SR)
            clap = float(ai_eval.audio_embed(model, [out_path])[0] @ seg_emb)
            rows.append({"variant": f, "raw_mel": round(raw, 3), "mel": round(mel, 3), "clap": round(clap, 3),
                         "shift_st": shift, "file": os.path.basename(out_path), "pass": mel >= SAME})
            ai_eval.guard(f"({ev})")
        passed = [r for r in rows if r["pass"]]
        best = max(passed, key=lambda r: r["clap"]) if passed else max(rows, key=lambda r: r["mel"])
        result[ev] = {"target": {k: m[k] for k in ("length", "attack", "decay", "peak_hz", "centroid_hz")},
                      "best": best, "variants": rows}
        print(f"{ev:18s} прошли {len(passed):2d}/{len(rows)}  лучший {best['variant']:18s} mel {best['mel']:.2f} "
              f"(до подгонки {best['raw_mel']:.2f}) clap {best['clap']:.2f} сдвиг {best['shift_st']:+.0f} пт"
              f"  | память {ai_eval.rss_gb():.1f} ГБ")
        with open(OUT, "w", encoding="utf-8", newline="\n") as fo:
            json.dump(result, fo, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
