"""Нарезка эталонов стиля звука (правка дизайнера 2026-11-29): звуки библиотеки Roblox (партнёры ProSoundEffects и
APM Music — лицензированная библиотека, бесплатна для игр Roblox), записанные в Studio по расписанию, и звуки
видео-образца владельца по отрезкам (docs/AUDIO.md). Эталоны лежат вне репозитория: snatch-it-tools\\refs (только
для сравнения внутри работы над игрой; файлы никуда не выкладываются).

Запуск (окружение инструментов): python scripts/audio/cut_refs.py
Вход: refs\\raw\\g1..g3.wav (записи Studio), scratchpad ref.wav не нужен — образец берётся из refs\\raw\\sample.wav.
Выход: refs\\<класс>_<имя>.wav и refs\\refs.json (класс, источник, Asset ID, длина).
"""

import json
import os

import numpy as np
import soundfile as sf

REFS = r"C:\Users\uzhgb\snatch-it-tools\refs"
RAW = os.path.join(REFS, "raw")

# запись Studio: (имя, класс, Asset ID, длина, с, время старта по расписанию, с)
GROUPS = {
    "g1": [
        ("pop_airy8", "pop", 9117842018, 0.84, 1.017), ("pop_airy7", "pop", 9117841863, 0.84, 2.567),
        ("pop_suction3", "pop", 9119668978, 0.47, 4.117), ("ding4", "ding", 9126073001, 1.16, 5.300),
        ("ding1", "ding", 9126073318, 1.60, 7.166), ("ding3", "ding", 9126073011, 2.50, 9.467),
        ("whoosh_impact1", "whoosh", 9120730275, 2.55, 12.667), ("whoosh_fast3", "whoosh", 9119467149, 2.33, 15.917),
    ],
    "g2": [
        ("earlybird", "jingle", 9040476898, 2.64, 1.017), ("mascot", "jingle", 9045119921, 3.87, 4.366),
        ("spinning", "jingle", 1839881844, 5.42, 8.932), ("shootingstars", "jingle", 9045294353, 4.94, 15.066),
    ],
    "g3": [
        ("cartoontime", "jingle", 1844278029, 5.39, 1.017), ("throughroof", "jingle", 1840076509, 2.25, 7.116),
        ("gameday", "boom", 9047102381, 3.29, 10.082), ("bigbang", "boom", 1841488866, 3.04, 14.082),
        ("bludgeon", "boom", 1841250549, 3.47, 17.833),
    ],
}
# видео-образец владельца: (имя, класс, начало, конец, с) — отрезки из docs/AUDIO.md
SAMPLE = [
    ("sample_tick", "pop", 54.39, 54.50), ("sample_riser", "sparkle", 59.35, 61.85),
    ("sample_revealhit", "boom", 61.90, 63.75), ("sample_landchime", "sparkle", 92.00, 92.35),
    ("sample_trainpop", "pop", 7.15, 7.25), ("sample_levelup", "ding", 17.85, 18.15),
]


def first_onset(x, sr, thr=0.02):
    m = np.abs(x).max(axis=1)
    idx = np.argmax(m > thr)
    return idx / sr


def main():
    meta = []
    for g, items in GROUPS.items():
        x, sr = sf.read(os.path.join(RAW, g + ".wav"), always_2d=True)
        offset = first_onset(x, sr) - items[0][4]
        for name, cls, aid, length, start in items:
            a = max(0, int((offset + start - 0.02) * sr))
            b = int((offset + start + length + 0.05) * sr)
            out = os.path.join(REFS, f"{cls}_{name}.wav")
            sf.write(out, x[a:b], sr)
            meta.append({"file": os.path.basename(out), "class": cls, "source": "Roblox library", "asset": aid,
                         "seconds": round((b - a) / sr, 2)})
    sample = os.path.join(RAW, "sample.wav")
    if os.path.exists(sample):
        x, sr = sf.read(sample, always_2d=True)
        for name, cls, a0, a1 in SAMPLE:
            a, b = int((a0 - 0.02) * sr), int((a1 + 0.15) * sr)
            out = os.path.join(REFS, f"{cls}_{name}.wav")
            sf.write(out, x[a:b], sr)
            meta.append({"file": os.path.basename(out), "class": cls, "source": "owner sample video",
                         "seconds": round((b - a) / sr, 2)})
    with open(os.path.join(REFS, "refs.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("эталонов:", len(meta))


if __name__ == "__main__":
    main()
