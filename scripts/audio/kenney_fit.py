"""Выбранные звуки Kenney (CC0) → подгонка высоты и длины под звук образца (решение владельца 2026-11-30).

Берётся выбор scripts/audio/kenney_match.json (тот же звук ≥ 0.85 или ближайший). Высота — перебор ±7 пт по мерке
own_fit.mix_score (у шкалы — сдвиг из поиска по всем шагам; у «того же» — без сдвига); длина — обрезка до длины звука
образца с затуханием 30 мс (без растяжения — без искажений); «тот же» и петли (полёт) — файл целиком. Пик −1 дБ.
Выход — assets/audio/tracks/kenney_<событие>.ogg (CC0, можно загружать) и scripts/audio/kenney_fit.json.
Запуск (окружение инструментов): python scripts/audio/kenney_fit.py
"""

import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""

import json  # noqa: E402
import sys  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
from kenney_match import KENNEY, load  # noqa: E402
from library_match import SEGMENTS, SR  # noqa: E402
from own_fit import mix_score  # noqa: E402
from sample_isolate import isolated, load_sample, measure  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MATCH = json.load(open(os.path.join(ROOT, "scripts", "audio", "kenney_match.json"), encoding="utf-8"))
OUT_DIR = os.path.join(ROOT, "assets", "audio", "tracks")
OUT = os.path.join(ROOT, "scripts", "audio", "kenney_fit.json")
LOOPS = {"14_flight_loop", "15_approach_tick"}


def write_ogg(path, y):
    with sf.SoundFile(path, "w", SR, 1, format="OGG", subtype="VORBIS") as f:
        for i in range(0, len(y), 4096):
            f.write(y[i : i + 4096])


def main():
    x = load_sample()
    out = {}
    for ev, v in MATCH.items():
        pick = v["pick"]
        y = load(os.path.join(KENNEY, pick["file"]))
        a, b = SEGMENTS[ev][0]
        length = measure(isolated(x, a, b))["length"]
        best = (mix_score(y, x, a, b), 0)
        if pick.get("shift_st"):  # сдвиг уже найден поиском по всем примерам события (шкала)
            best = (pick["score"], int(pick["shift_st"]))
        elif not v["same"]:
            for st in range(-7, 8):
                if st:
                    z = librosa.effects.pitch_shift(y, sr=SR, n_steps=st)
                    best = max(best, (mix_score(z, x, a, b), st))
        score, st = best
        z = librosa.effects.pitch_shift(y, sr=SR, n_steps=st) if st else y
        if ev not in LOOPS and not v["same"]:  # тот же звук не режем
            n = int((length + 0.05) * SR)
            if len(z) > n:
                z = z[:n].copy()
                f = int(0.03 * SR)
                z[-f:] *= np.linspace(1, 0, f)
        z = (z * (10 ** (-1 / 20) / (np.abs(z).max() + 1e-9))).astype(np.float32)
        path = os.path.join(OUT_DIR, f"kenney_{ev}.ogg")
        write_ogg(path, z)
        out[ev] = {"source": pick["file"], "same": v["same"], "score_pick": pick["score"], "score_fit": round(score, 3),
                   "shift_st": st, "length_s": round(len(z) / SR, 3), "file": os.path.relpath(path, ROOT).replace("\\", "/")}
        print(f"{ev:18s} {pick['file'][:46]:46s} {'ТОТ ЖЕ' if v['same'] else 'ближайший'} мерка {pick['score']:.2f}"
              f" → {score:.2f} сдвиг {st:+d} пт длина {len(z) / SR:.2f} с")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
