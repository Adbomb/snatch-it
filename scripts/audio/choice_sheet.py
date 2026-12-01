"""Общий лист выбора (задача владельца 2026-12-01): по каждому звуку — фрагмент образца (картинка и звук), затем карточки
A, B, C и их звук. Звуки — студийные ProSoundEffects из библиотеки Roblox, записаны в Studio по расписанию
scripts/audio/pse_trial2.json (батч 1: уровни выбранных звуков и лестницы шага шкалы, батч 2: «Идеально!» и треск,
батч 3: повтор лестницы C — в батче 1 её обрезал предел записи 30 с).
Громкость выровнена (RMS −20 dBFS). 1280 × 720, 30 к/с, H.264 CRF 28, AAC 128k.
Музыка лобби (--music): по каждому из 5 лучших треков APM (scripts/audio/music_rank.json) — 10 с музыки образца
(20–30 с видео, без звуков показа) и 20 с трека из записи Studio (snatch-it-tools/refs/music2/top_<буква>.mp4).
Запуск (окружение инструментов): python scripts/audio/choice_sheet.py <папка клипов образца> <видео-образец> <папка
отчёта> <запись батча 1> <запись батча 2> <запись батча 3>
python scripts/audio/choice_sheet.py --music <видео-образец> <папка отчёта>
"""

import json
import os
import sys

import av
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kenney_sheet import RATE, card, level, read_clip, write  # noqa: E402
from pse_sheet import decode  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BATCHES = json.load(open(os.path.join(ROOT, "scripts", "audio", "pse_trial2.json"), encoding="utf-8"))
GAME_AREA = (178, 50, 2382, 1290)  # кадр видео-образца 2560 × 1440
GROUPS = {
    "step": ("шаг шкалы — лестница из 12 шагов вверх", "clip", "01_10_meter_step_obrazets.mp4"),
    "perfect": ("«Идеально!»", "clip", "02_11_perfect_obrazets.mp4"),
    # в образце треска нет: фрагмент — момент броска (замах, вжух вылета, пыль у ног), 47.6–49.0 с
    "crack": ("треск земли при броске", "video", (47.6, 49.0)),
}


def sample_part(spec, clips, video):
    kind, src = spec[1], spec[2]
    if kind == "clip":
        return read_clip(os.path.join(clips, src))
    t0, t1 = src
    frames, audio = [], []
    with av.open(video) as c:
        s = c.streams.video[0]
        c.seek(int((t0 - 1) / s.time_base), stream=s)
        for fr in c.decode(s):
            t = float(fr.pts * s.time_base)
            if t < t0 - 1e-3:
                continue
            if t > t1:
                break
            # только поле игры, 16:9 (без чёрной полосы сверху и панели задач Windows снизу)
            frames.append(fr.to_image().crop(GAME_AREA))
    with av.open(video) as c:
        s = c.streams.audio[0]
        c.seek(int((t0 - 1) / s.time_base), stream=s)
        res = av.AudioResampler(format="fltp", layout="mono", rate=RATE)
        start = None
        for fr in c.decode(s):
            t = float(fr.pts * s.time_base)
            start = t if start is None else start
            for r in res.resample(fr):
                audio.append(r.to_ndarray()[0])
            if t > t1 + 0.5:
                break
    a = np.concatenate(audio)
    i = int((t0 - start) * RATE)
    return frames, a[i : i + int((t1 - t0) * RATE)]


def cuts(recs):
    out = {}
    for batch, rec in zip(BATCHES, recs):
        x = decode(rec)
        off = int(np.argmax(np.abs(x) > 0.01)) / RATE - batch[0]["parts"][0]["at"]
        for v in batch:
            a = int((off + v["at"]) * RATE)
            out[(v["sound"], v["var"])] = (x[a : a + int((v["len"] + 0.25) * RATE)], v)
    return out


def music(video, out_dir):
    rank = json.load(open(os.path.join(ROOT, "scripts", "audio", "music_rank.json"), encoding="utf-8"))["rank"][:5]
    frames, a1 = sample_part((None, "video", (20.0, 30.0)), None, video)
    frames = [f.resize((1280, 720)) for f in frames]
    for var, r in zip("ABCDE", rank):
        y = decode(f"C:/Users/uzhgb/snatch-it-tools/refs/music2/top_{var}.mp4")
        on = int(np.argmax(np.abs(y) > 0.01))
        y = y[on : on + 20 * RATE]
        all_frames = [card("ОБРАЗЕЦ", "музыка видео-образца, 10 с")] * 30 + frames
        c = card(f"{var}: {r['name']}", f"APM Music, Asset ID {r['id']} — {r['bpm']:.0f} BPM, {r['key']}")
        n = int(np.ceil(len(y) / RATE * 30)) + 15
        all_frames += [c] * n
        audio = np.concatenate([np.zeros(RATE, np.float32), level(a1)[: int(len(frames) / 30 * RATE)],
                                np.zeros(int(0.5 * RATE), np.float32), level(y)])
        total = int(len(all_frames) / 30 * RATE)
        audio = np.pad(audio, (0, max(0, total - len(audio))))[:total]
        path = os.path.join(out_dir, f"05_music_{var}.mp4")
        write(path, all_frames, audio)
        print(os.path.basename(path), round(len(all_frames) / 30, 1), "с", r["name"])


def main():
    if sys.argv[1] == "--music":
        music(sys.argv[2], sys.argv[3])
        return
    clips, video, out_dir, recs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    os.makedirs(out_dir, exist_ok=True)
    got = cuts(recs)
    for i, (snd, spec) in enumerate(GROUPS.items(), 1):
        frames, a1 = sample_part(spec, clips, video)
        frames = [f.resize((1280, 720)) for f in frames]
        all_frames = [card("ОБРАЗЕЦ", spec[0])] * 24 + frames
        audio = [np.zeros(int(24 / 30 * RATE), np.float32), level(a1)[: int(len(frames) / 30 * RATE)]]
        for var in "ABC":
            y, v = got[(snd, var)]
            ids = ", ".join(sorted({str(p["id"]) for p in v["parts"]}))
            c = card(f"{var}: {spec[0].split(' — ')[0]}", f"{v['name']}")
            c2 = card(f"{var}: {spec[0].split(' — ')[0]}", f"ProSoundEffects, Asset ID {ids}")
            seg = np.concatenate([np.zeros(int(0.35 * RATE), np.float32), level(y)])
            n = int(np.ceil(len(seg) / RATE * 30)) + 6
            all_frames += [c] * (n // 2) + [c2] * (n - n // 2)
            audio.append(np.pad(seg, (0, max(0, n * RATE // 30 - len(seg)))))
        audio = np.concatenate(audio)
        audio = np.pad(audio, (0, max(0, int(len(all_frames) / 30 * RATE) - len(audio))))[: int(len(all_frames) / 30 * RATE)]
        path = os.path.join(out_dir, f"{i:02d}_{snd}.mp4")
        write(path, all_frames, audio)
        print(os.path.basename(path), round(len(all_frames) / 30, 1), "с")


if __name__ == "__main__":
    main()
