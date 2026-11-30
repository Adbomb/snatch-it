"""Совпадение звуков образца со звуками библиотеки (задача владельца 2026-11-30: «тот же звук, а не похожий»).

Кандидаты записаны в Studio партиями (snatch-it-tools\\refs\\libcands\\log.jsonl: запись и моменты включения).
Партия выравнивается по первому звуку, каждый кандидат вырезается по своему моменту.
Для каждого события образца (SEGMENTS — точные отрезки по огибающей 20 мс) и кандидата:
- wave — нормированная взаимная корреляция формы волны (лучшее смещение; громкость выравнивается нормировкой);
- mel — корреляция лог-мел-спектрограмм при лучшем сдвиге по кадрам (устойчивее к музыке под звуком в образце);
- clap — CLAP «звук к звуку» (общая модель) к этому звуку образца;
- у шагов шкалы (PITCHED) — ещё сдвиг высоты ±7 полутонов (игра может играть звук с другой PlaybackSpeed).
«Тот же звук» — wave или mel ≥ SAME (0.8, правило владельца). Выход — scripts/audio/library_match.json, сводка.
Память: по одному звуку, ai_eval.guard (≤ 4 ГБ). Запуск: python scripts/audio/library_match.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import autocheck  # noqa: E402
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from scipy.signal import correlate  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLE = r"C:\Users\uzhgb\snatch-it-tools\refs\raw\sample.wav"
LOG = r"C:\Users\uzhgb\snatch-it-tools\refs\libcands\log.jsonl"
CUT_DIR = r"C:\Users\uzhgb\snatch-it-tools\refs\libcands\cuts"
BATCHES = json.load(open(os.path.join(ROOT, "scripts", "audio", "library_batches.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "scripts", "audio", "library_match.json")
SR = 22050
SAME = 0.8

# событие образца → отрезки (начало, конец, с); у шкалы и удара — несколько примеров, берётся лучший
SEGMENTS = {
    "10_meter_step": [(42.44, 42.52), (42.77, 42.88), (43.70, 43.86), (44.05, 44.50), (44.60, 44.86), (45.90, 46.07)],
    "11_perfect": [(47.26, 47.46), (85.37, 85.50)],
    "12_power_plus": [(47.75, 47.93), (85.85, 86.02)],
    "13_throw": [(47.95, 48.17), (86.06, 86.24)],
    "14_flight_loop": [(49.0, 53.0), (87.0, 91.0)],
    "15_approach_tick": [(54.0, 57.4), (92.6, 96.0)],
    "16_land": [(57.52, 57.62), (57.92, 58.02)],
    "17_ding_letters": [(98.55, 98.95)],
    "18_riser": [(59.36, 61.84), (97.84, 99.96)],
    "19_reveal_hit": [(61.94, 63.72), (100.06, 101.84)],
}
PITCHED = {"10_meter_step"}


def norm_xcorr(a, b):
    """Лучшая нормированная корреляция короткого a внутри длинного b (или наоборот)."""
    if len(a) > len(b):
        a, b = b, a
    if len(a) < 64:
        return 0.0
    c = np.abs(correlate(b, a, mode="valid", method="fft"))
    e = np.concatenate([[0.0], np.cumsum(b.astype(np.float64) ** 2)])
    local = np.sqrt(np.maximum(e[len(a):] - e[: len(e) - len(a)], 0))[: len(c)]
    # окна почти без звука не считаются (деление на ~0 давало «корреляцию» в тысячи)
    ok = local >= 0.1 * local.max()
    if not ok.any():
        return 0.0
    return float(min(1.0, (c[ok] / (local[ok] * np.linalg.norm(a) + 1e-12)).max()))


def logmel(x):
    m = librosa.feature.melspectrogram(y=x, sr=SR, n_fft=1024, hop_length=256, n_mels=64)
    return np.log(m + 1e-6)


def mel_corr(a, b):
    """Лучшая корреляция Пирсона лог-мел-спектрограмм при сдвиге короткой по длинной (по кадрам)."""
    A, B = logmel(a), logmel(b)
    if A.shape[1] > B.shape[1]:
        A, B = B, A
    n = A.shape[1]
    if n < 2:
        return 0.0
    best = -1.0
    va = A - A.mean()
    na = np.linalg.norm(va) + 1e-9
    for k in range(0, B.shape[1] - n + 1):
        w = B[:, k : k + n]
        vb = w - w.mean()
        best = max(best, float((va * vb).sum() / (na * (np.linalg.norm(vb) + 1e-9))))
    return best


def cut_candidates():
    os.makedirs(CUT_DIR, exist_ok=True)
    play = {r["id"]: r["play"] for b in BATCHES["batches"] for r in b}
    out = {}
    for line in open(LOG, encoding="utf-8"):
        rec = json.loads(line)
        _, _, x, _ = autocheck.decode(rec["video"])
        if SR != autocheck.SR:
            x = librosa.resample(x, orig_sr=autocheck.SR, target_sr=SR)
        plays = [(int(a), float(b)) for a, b in (p.split(":") for p in rec["plays"].split())]
        first = int(np.argmax(np.abs(x) > 0.01)) / SR
        off = first - plays[0][1]
        for aid, at in plays:
            a = int((off + at) * SR)
            seg = x[max(0, a - int(0.02 * SR)) : a + int((play[aid] + 0.15) * SR)]
            path = os.path.join(CUT_DIR, f"{aid}.wav")
            sf.write(path, seg, SR)
            out[aid] = path
        ai_eval.guard("(нарезка)")
    return out


def main():
    cand = cut_candidates()
    x, sr = sf.read(SAMPLE, always_2d=True, dtype="float32")
    x = librosa.resample(x.mean(axis=1), orig_sr=sr, target_sr=SR)
    events = {r["id"]: r["events"] for r in BATCHES["keep"]}
    model = ai_eval.clap_model(False)
    seg_files = {}
    for ev, segs in SEGMENTS.items():
        for i, (a, b) in enumerate(segs):
            p = os.path.join(os.path.dirname(CUT_DIR), f"sample_{ev}_{i}.wav")
            sf.write(p, x[int(a * SR) : int(b * SR)], SR)
            seg_files[(ev, i)] = p
    seg_emb = dict(zip(seg_files, ai_eval.audio_embed(model, list(seg_files.values()))))
    # проверка мерки: тот же звук в двух местах образца (под музыкой) — сколько дают wave и mel
    calib = {}
    for ev, segs in SEGMENTS.items():
        if len(segs) >= 2 and ev not in PITCHED:
            (a1, b1), (a2, b2) = segs[0], segs[1]
            s1, s2 = x[int(a1 * SR) : int(b1 * SR)], x[int(a2 * SR) : int(b2 * SR)]
            calib[ev] = {"wave": round(norm_xcorr(s1, s2), 3), "mel": round(mel_corr(s1, s2), 3),
                         "clap": round(float(seg_emb[(ev, 0)] @ seg_emb[(ev, 1)]), 3)}
            print(f"мерка {ev:18s} образец↔образец wave {calib[ev]['wave']:.2f} mel {calib[ev]['mel']:.2f} "
                  f"clap {calib[ev]['clap']:.2f}")
    result = {"_calibration": calib}
    for ev, segs in SEGMENTS.items():
        rows = []
        ids = [aid for aid, evs in events.items() if ev in evs and aid in cand]
        for aid in ids:
            y, _ = sf.read(cand[aid], dtype="float32")
            y = y[np.argmax(np.abs(y) > 0.005):] if np.any(np.abs(y) > 0.005) else y
            emb = ai_eval.audio_embed(model, [cand[aid]])[0]
            best = {"wave": 0.0, "mel": -1.0, "clap": -1.0, "seg": None, "semitones": 0}
            shifts = range(-7, 8) if ev in PITCHED else [0]
            for i, (a, b) in enumerate(segs):
                s = x[int(a * SR) : int(b * SR)]
                for st in shifts:
                    yy = y if st == 0 else librosa.resample(y, orig_sr=SR, target_sr=int(SR / 2 ** (st / 12)))
                    w, m = norm_xcorr(s, yy), mel_corr(s, yy)
                    if max(w, m) > max(best["wave"], best["mel"]):
                        best.update(wave=round(w, 3), mel=round(m, 3), seg=i, semitones=st)
                best["clap"] = max(best["clap"], round(float(emb @ seg_emb[(ev, i)]), 3))
            best.update(id=aid, same=max(best["wave"], best["mel"]) >= SAME)
            rows.append(best)
            ai_eval.guard(f"({ev})")
        rows.sort(key=lambda r: -max(r["wave"], r["mel"]))
        result[ev] = rows
        top = rows[0] if rows else None
        print(f"{ev:18s} кандидатов {len(rows):3d}  лучший "
              + (f"{top['id']} wave {top['wave']:.2f} mel {top['mel']:.2f} clap {top['clap']:.2f} "
                 f"{'ТОТ ЖЕ' if top['same'] else 'нет совпадения'}" if top else "—")
              + f"  | память {ai_eval.rss_gb():.1f} ГБ")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
