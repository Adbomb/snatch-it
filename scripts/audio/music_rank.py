"""Музыка лобби «как в видео» (задача владельца 2026-12-01): ранжирование треков APM, записанных в Studio
(scripts/audio/music_batches.json, записи snatch-it-tools\\refs\\music2\\bNN.mp4 — по 2 отрывка по 12 с).

Мерка — близость к музыке образца (scripts/audio/music_analysis.json):
- sim — CLAP (музыкальная модель, процессор, предел памяти 4 ГБ): косинус отрывка (10 с из 12) к среднему вектору
  окон образца;
- темп и тональность отрывка — как в music_analyze.py; tempo_fit = 1 − |темп − 144| / 144 с учётом половинного и
  двойного темпа;
- pizz — вес «pizzicato strings» в разборе инструментов отрывка (ведущий инструмент образца).
score = sim + 0.15 × tempo_fit + 0.1 × pizz. Выход — scripts/audio/music_rank.json.
Запуск (окружение инструментов, CUDA_VISIBLE_DEVICES=""): python scripts/audio/music_rank.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from music_analyze import INSTRUMENTS, SAMPLE, key_of  # noqa: E402
from pick_music import REF_WINDOWS, mono, to48  # noqa: E402
from pse_sheet import RATE, decode  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RECS = r"C:\Users\uzhgb\snatch-it-tools\refs\music2"
BATCHES = json.load(open(os.path.join(ROOT, "scripts", "audio", "music_batches.json"), encoding="utf-8"))["batches"]
OUT = os.path.join(ROOT, "scripts", "audio", "music_rank.json")
TARGET_BPM = 144


def embed(model, w, sr):
    with torch.no_grad():
        e = model.get_audio_embedding_from_data(x=to48(w, sr)[None, :], use_tensor=False)[0]
    ai_eval.guard("(CLAP)")
    return e / np.linalg.norm(e)


def tempo_fit(bpm):
    best = min(abs(bpm * m - TARGET_BPM) for m in (0.5, 1, 2))
    return max(0.0, 1 - best / TARGET_BPM * 4)  # 36 BPM мимо — 0


def main():
    model = ai_eval.clap_model(music=True)
    texts = ai_eval.text_embed(model, [f"music with {name}" for name in INSTRUMENTS])
    pi = INSTRUMENTS.index("pizzicato strings")
    x, sr = mono(SAMPLE)
    ref = np.stack([embed(model, x[int(a * sr) : int(b * sr)], sr) for a, b in REF_WINDOWS]).mean(axis=0)
    ref /= np.linalg.norm(ref)
    rows = []
    for n, batch in enumerate(BATCHES, 1):
        y = decode(os.path.join(RECS, f"b{n:02d}.mp4"))
        on = int(np.argmax(np.abs(y) > 0.01)) / RATE - batch[0]["at"]
        for tr in batch:
            a = int((on + tr["at"] + 0.5) * RATE)
            w = y[a : a + int(11 * RATE)]
            e = embed(model, w[: 10 * RATE], RATE)
            h, p = librosa.effects.hpss(w)
            bpm = float(np.atleast_1d(librosa.beat.beat_track(y=p, sr=RATE)[0])[0])
            r, key = key_of(librosa.feature.chroma_cqt(y=h, sr=RATE).mean(axis=1))
            s = e @ texts.T
            wts = np.exp((s - s.max()) / 0.02)
            pizz = float(wts[pi] / wts.sum())
            sim = float(e @ ref)
            score = sim + 0.15 * tempo_fit(bpm) + 0.1 * pizz
            rows.append({"id": tr["id"], "name": tr["name"], "batch": n, "at": tr["at"], "from": tr["from"],
                         "sim": round(sim, 3), "bpm": round(bpm, 1), "key": key, "pizz": round(pizz, 3),
                         "score": round(score, 3), "desc": tr["desc"]})
            print(f"{rows[-1]['score']:.3f} sim {sim:.3f} {bpm:5.1f} {key:9s} pizz {pizz:.2f} {tr['name']}")
    rows.sort(key=lambda r: -r["score"])
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"rss_gb": round(ai_eval.rss_gb(), 2), "rank": rows}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
