"""Проба 2026-11-30: 7 звуков показа — по 3 студийных звука ProSoundEffects, выбранных по названию и смыслу момента.
Видеолист: клип образца 1.5 с → карточка A и звук A → B → C. Звуки библиотеки записаны в Studio (только внутри Roblox,
для выбора владельцем); расписание — scripts/audio/pse_trial.json. Громкость выровнена (RMS −20 dBFS).
Запуск (окружение инструментов): python scripts/audio/pse_sheet.py <папка клипов образца> <папка отчёта> <запись1> …
"""

import json
import os
import sys

import av
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kenney_sheet import RATE, card, level, read_clip, write  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BATCHES = json.load(open(os.path.join(ROOT, "scripts", "audio", "pse_trial.json"), encoding="utf-8"))
SAMPLE_CLIP = {"step": "01_10_meter_step", "perfect": "02_11_perfect", "swing": "03_12_power_plus",
               "launch": "04_13_throw", "flight": "05_14_flight_loop", "riser": "09_18_riser",
               "reveal": "10_19_reveal_hit"}
TITLE = {"step": "шаг шкалы", "perfect": "«Идеально!»", "swing": "замах", "launch": "вылет", "flight": "полёт",
         "riser": "нарастание", "reveal": "удар раскрытия (тихий + через 0.5 с большой)"}


def decode(path):
    out = []
    with av.open(path) as c:
        res = av.AudioResampler(format="fltp", layout="mono", rate=RATE)
        for fr in c.decode(audio=0):
            for r in res.resample(fr):
                out.append(r.to_ndarray()[0])
    return np.concatenate(out)


def main():
    clips, out_dir, recs = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out_dir, exist_ok=True)
    cuts = {}
    for batch, rec in zip(BATCHES, recs):
        x = decode(rec)
        off = int(np.argmax(np.abs(x) > 0.01)) / RATE - batch[0]["parts"][0]["at"]
        for v in batch:
            a = int((off + v["at"]) * RATE)
            cuts[(v["sound"], v["var"])] = (x[a : a + int((v["len"] + 0.2) * RATE)], v)
    for i, (snd, clip) in enumerate(SAMPLE_CLIP.items(), 1):
        frames, a1 = read_clip(os.path.join(clips, f"{clip}_obrazets.mp4"))
        all_frames, audio = list(frames), [level(a1)[: int(len(frames) / 30 * RATE)]]
        for var in "ABC":
            y, v = cuts[(snd, var)]
            ids = ", ".join(str(p["id"]) for p in v["parts"])
            c = card(f"{var}: {TITLE[snd]}", f"{v['name']} — ProSoundEffects, {ids}")
            gap = np.zeros(int(0.35 * RATE), np.float32)
            seg = np.concatenate([gap, level(y)])
            n = int(np.ceil(len(seg) / RATE * 30))
            all_frames += [c] * n
            audio.append(np.pad(seg, (0, n * RATE // 30 - len(seg))) if n * RATE // 30 > len(seg) else seg)
        audio = np.concatenate(audio)
        audio = np.pad(audio, (0, max(0, int(len(all_frames) / 30 * RATE) - len(audio))))
        path = os.path.join(out_dir, f"{i:02d}_{snd}.mp4")
        write(path, all_frames, audio)
        print(os.path.basename(path), round(len(all_frames) / 30, 1), "с")


if __name__ == "__main__":
    main()
