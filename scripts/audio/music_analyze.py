"""Разбор музыки видео-образца (задача владельца 2026-12-01, «музыка лобби как в видео»): темп, тональность, доли
ударных и баса, ведущие инструменты. Нужен, чтобы искать в библиотеке Roblox (APM) треки того же склада, а не копию.

Образец — snatch-it-tools\\refs\\raw\\sample.wav, окна по 10 с без звуков показа (как в pick_music.py).
- Темп — librosa beat_track по ударной части (HPSS), медиана по окнам.
- Тональность — хрома CQT гармонической части против профилей Крумханзла (24 тональности).
- Доли — энергия ударной части (HPSS) и полосы баса (40–200 Гц) к общей.
- Инструменты — CLAP (музыкальная модель, на процессоре, порции ≤ 32, предел памяти 4 ГБ): близость окна к текстам
  «music with <инструмент>», вес — softmax по списку (температура 0.02), среднее по окнам.
Выход — scripts/audio/music_analysis.json. Запуск (окружение инструментов, CUDA_VISIBLE_DEVICES=""):
python scripts/audio/music_analyze.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import torch  # noqa: E402
from pick_music import REF_WINDOWS, mono, to48  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLE = r"C:\Users\uzhgb\snatch-it-tools\refs\raw\sample.wav"
OUT = os.path.join(ROOT, "scripts", "audio", "music_analysis.json")

INSTRUMENTS = [
    "ukulele", "acoustic guitar", "electric guitar", "piano", "toy piano", "marimba", "xylophone", "glockenspiel",
    "music box", "bells", "whistling", "flute", "recorder", "clarinet", "brass section", "trumpet", "tuba",
    "pizzicato strings", "string section", "accordion", "banjo", "harmonica", "synth lead", "square wave chiptune lead",
    "8-bit chiptune", "synth pad", "electric bass", "synth bass", "upright bass", "acoustic drum kit",
    "electronic drum machine", "hand claps", "shaker", "tambourine", "steel drums", "kalimba", "vocal choir",
]
MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
NOTES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def key_of(chroma):
    best = None
    for i in range(12):
        for mode, prof in (("мажор", MAJOR), ("минор", MINOR)):
            r = float(np.corrcoef(chroma, np.roll(prof, i))[0, 1])
            if best is None or r > best[0]:
                best = (r, f"{NOTES[i]} {mode}")
    return best


def main():
    x, sr = mono(SAMPLE)
    rows, embs = [], []
    model = ai_eval.clap_model(music=True)
    texts = ai_eval.text_embed(model, [f"music with {name}" for name in INSTRUMENTS])
    for a, b in REF_WINDOWS:
        w = x[int(a * sr) : int(b * sr)]
        h, p = librosa.effects.hpss(w)
        tempo, _ = librosa.beat.beat_track(y=p, sr=sr)
        chroma = librosa.feature.chroma_cqt(y=h, sr=sr).mean(axis=1)
        r, key = key_of(chroma)
        spec = np.abs(librosa.stft(w, n_fft=4096)) ** 2
        freqs = librosa.fft_frequencies(sr=sr, n_fft=4096)
        bass = float(spec[(freqs >= 40) & (freqs < 200)].sum() / spec.sum())
        perc = float((p**2).sum() / max((w**2).sum(), 1e-9))
        with torch.no_grad():
            e = model.get_audio_embedding_from_data(x=to48(w, sr)[None, :], use_tensor=False)[0]
        e = e / np.linalg.norm(e)
        embs.append(e)
        ai_eval.guard("(CLAP, окна образца)")
        rows.append({"window": [a, b], "tempo": round(float(np.atleast_1d(tempo)[0]), 1), "key": key,
                     "key_r": round(r, 2), "bass_share": round(bass, 3), "perc_share": round(perc, 3)})
        print(rows[-1])
    sims = np.stack(embs) @ texts.T  # окна × инструменты
    w = np.exp((sims - sims.max(axis=1, keepdims=True)) / 0.02)
    w = (w / w.sum(axis=1, keepdims=True)).mean(axis=0)
    order = np.argsort(-w)
    tags = [{"instrument": INSTRUMENTS[i], "weight": round(float(w[i]), 3), "sim": round(float(sims[:, i].mean()), 3)}
            for i in order]
    keys = {}
    for r in rows:
        keys[r["key"]] = keys.get(r["key"], 0) + 1
    result = {
        "windows": rows,
        "tempo_median": round(float(np.median([r["tempo"] for r in rows])), 1),
        "key_votes": keys,
        "bass_share": round(float(np.mean([r["bass_share"] for r in rows])), 3),
        "perc_share": round(float(np.mean([r["perc_share"] for r in rows])), 3),
        "instruments": tags,
        "rss_gb": round(ai_eval.rss_gb(), 2),
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("темп", result["tempo_median"], "тональность", keys, "бас", result["bass_share"], "ударные",
          result["perc_share"])
    for t in tags[:10]:
        print(t)


if __name__ == "__main__":
    main()
