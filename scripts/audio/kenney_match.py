"""Звуки образца против наборов Kenney (CC0) — та же мерка, на процессоре (решение владельца 2026-11-30).

Мерка — own_fit.mix_score: звук кладётся на музыку образца перед событием (уровень звука образца) и сравнивается с
отрезком образца по лог-мел-спектру; «тот же звук в двух местах образца» даёт 0.89–0.99. Порог «тот же» — SAME 0.85.
У шага шкалы — ещё сдвиг высоты ±7 пт (игра может играть звук с другой высотой). Пять лучших — CLAP «звук к звуку»
(на процессоре, CUDA отключена). Без записи в Studio и без видеокарты.
Выход — scripts/audio/kenney_match.json; сводка. Запуск: python scripts/audio/kenney_match.py
"""

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""  # только процессор (правило владельца)

import json  # noqa: E402
import sys  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from library_match import SEGMENTS, SR  # noqa: E402
from own_fit import mix_score  # noqa: E402
from sample_isolate import load_sample  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KENNEY = r"C:\Users\uzhgb\snatch-it-tools\kenney"
OUT = os.path.join(ROOT, "scripts", "audio", "kenney_match.json")
SAME = 0.85
PITCHED = {"10_meter_step"}


def load(path):
    y, sr = sf.read(path, always_2d=True, dtype="float32")
    y = y.mean(axis=1)
    if sr != SR:
        y = librosa.resample(y, orig_sr=sr, target_sr=SR)
    loud = np.abs(y) > np.abs(y).max() * 0.02 if np.any(y) else np.zeros(1, bool)
    return y[np.argmax(loud):] if loud.any() else y


def main():
    x = load_sample()
    files = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(KENNEY) for f in fs
                   if f.lower().endswith((".ogg", ".wav", ".mp3")))
    sounds = {f: load(f) for f in files}
    print("файлов", len(files), f"| память {ai_eval.rss_gb():.1f} ГБ")
    result = {}
    for ev, segs in SEGMENTS.items():
        rows = []
        for f, y in sounds.items():
            best = (-1.0, 0, 0)
            for si, (a, b) in enumerate(segs):
                for st in (range(-7, 8) if ev in PITCHED else [0]):
                    z = y if st == 0 else librosa.effects.pitch_shift(y[: int(1.0 * SR)], sr=SR, n_steps=st)
                    s = mix_score(z, x, a, b)
                    if s > best[0]:
                        best = (s, si, st)
            rows.append({"file": os.path.relpath(f, KENNEY), "score": round(best[0], 3), "seg": best[1],
                         "shift_st": best[2], "len": round(len(y) / SR, 3)})
        ai_eval.guard(f"({ev})")
        rows.sort(key=lambda r: -r["score"])
        result[ev] = {"top": rows[:20]}
        print(f"{ev:18s} лучший {rows[0]['file'][:48]:48s} {rows[0]['score']:.2f} "
              f"{'ТОТ ЖЕ' if rows[0]['score'] >= SAME else 'ближайший'}  | память {ai_eval.rss_gb():.1f} ГБ")
    # CLAP — только пять лучших на событие, на процессоре
    model = ai_eval.clap_model(False)
    tmp = os.path.join(KENNEY, "_seg")
    os.makedirs(tmp, exist_ok=True)
    for ev, v in result.items():
        a, b = SEGMENTS[ev][0]
        sp = os.path.join(tmp, f"{ev}.wav")
        sf.write(sp, x[int(a * SR) : int(b * SR)], SR)
        se = ai_eval.audio_embed(model, [sp])[0]
        for r in v["top"][:5]:
            r["clap"] = round(float(ai_eval.audio_embed(model, [os.path.join(KENNEY, r["file"])])[0] @ se), 3)
        ai_eval.guard("(CLAP)")
        top5 = v["top"][:5]
        same = [r for r in top5 if r["score"] >= SAME]
        v["pick"] = max(same, key=lambda r: r["clap"]) if same else top5[0]
        v["same"] = bool(same)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    for ev, v in result.items():
        p = v["pick"]
        print(f"{ev:18s} → {p['file'][:50]:50s} мерка {p['score']:.2f} CLAP {p.get('clap', 0):.2f} "
              f"{'ТОТ ЖЕ' if v['same'] else 'ближайший'} сдвиг {p['shift_st']:+d} пт")


if __name__ == "__main__":
    main()
