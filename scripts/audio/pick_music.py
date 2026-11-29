"""Выбор музыки лобби (правка дизайнера 2026-11-29: «надоедает»): 10+ вариантов Eleven Music и треки библиотеки
Roblox (APM Music) в характере трека видео-образца; выбор — CLAP (музыкальная модель) к треку образца + Audiobox CE.

Образец — музыка видео владельца snatch-it-tools\\refs\\raw\\sample.wav, окна по 10 с, где музыка без звуков показа
(REF_WINDOWS: CLAP «музыка» ≥ 0.89 против «звуковые эффекты»); треки библиотеки — отрывки по 12 с, записанные в Studio
(refs\\raw\\m1..m3.wav, по два трека подряд); наши — assets/audio/music_variants/LobbyR<N>_v1.mp3. CLAP берёт окна
по 10 с через 10 с; близость — среднее по окнам кандидата косинуса к среднему вектору образца (поровну для
60-секундных наших и 11.5-секундных отрывков библиотеки). Итог: score = sim + 0.03 × CE (CE — «нравится слушать», 0…10).
Выход — scripts/audio/music_pick.json и отрывки по 20 с трёх лучших наших для владельца:
snatch-it-tools\\music_review\\<место>_<имя>.wav (кусок с 10-й секунды).
Запуск (окружение инструментов): python scripts/audio/pick_music.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = r"C:\Users\uzhgb\snatch-it-tools\refs\raw"
OURS = os.path.join(ROOT, "assets", "audio", "music_variants")
REVIEW = r"C:\Users\uzhgb\snatch-it-tools\music_review"
OUT = os.path.join(ROOT, "scripts", "audio", "music_pick.json")

# окна образца с музыкой без звуков показа, с
REF_WINDOWS = [(15, 25), (20, 30), (25, 35), (30, 40), (35, 45), (40, 50), (70, 80), (75, 85)]

# отрывки библиотеки: файл записи → [(имя, Asset ID, начало в записи по расписанию, с)]
LIB = {
    "m1": [("Little Toys", 1835450413, 1.016), ("Crazy Games", 1835450912, 13.849)],
    "m2": [("Fun Kidz", 1839153331, 1.016), ("Super Fun", 1839223355, 13.850)],
    "m3": [("Sunny Groove (a)", 1841004684, 1.015), ("Cartoon Time 1", 1836459897, 13.833)],
}


def windows(x, sr, length=10.0, step=10.0):
    n, out = int(length * sr), []
    for a in range(0, max(1, len(x) - n + 1), int(step * sr)):
        out.append(x[a : a + n])
    return out or [x]


def to48(x, sr):
    import librosa

    return librosa.resample(x, orig_sr=sr, target_sr=48000) if sr != 48000 else x


def embed_windows(model, ws):
    vs = np.stack([model.get_audio_embedding_from_data(x=w[None, :], use_tensor=False)[0] for w in ws])
    return vs / np.linalg.norm(vs, axis=1, keepdims=True)


def mono(path):
    x, sr = sf.read(path, always_2d=True, dtype="float32")
    return x.mean(axis=1), sr


def first_onset(x, sr, thr=0.02):
    return int(np.argmax(np.abs(x) > thr)) / sr


def main():
    model = ai_eval.clap_model(True)
    x, sr = mono(os.path.join(RAW, "sample.wav"))
    x48 = to48(x, sr)
    rv = embed_windows(model, [x48[a * 48000 : b * 48000] for a, b in REF_WINDOWS]).mean(axis=0)
    rv = rv / np.linalg.norm(rv)
    cands = []
    for f in sorted(os.listdir(OURS)):
        if f.startswith("LobbyR") and f.endswith(".mp3"):
            x, sr = mono(os.path.join(OURS, f))
            cands.append({"name": f, "source": "ElevenLabs", "x": x, "sr": sr})
    for rec, items in LIB.items():
        x, sr = mono(os.path.join(RAW, rec + ".wav"))
        off = first_onset(x, sr) - items[0][2]
        for name, aid, start in items:
            a, b = int((off + start + 0.3) * sr), int((off + start + 11.8) * sr)
            cands.append({"name": name, "source": "Roblox library (APM)", "asset": aid, "x": x[a:b], "sr": sr})
    from audiobox_aesthetics.infer import initialize_predictor

    pred = initialize_predictor()
    for c in cands:
        c["sim"] = round(float((embed_windows(model, windows(to48(c["x"], c["sr"]), 48000)) @ rv).mean()), 3)
        mid = c["x"][: int(30 * c["sr"])]
        a = pred.forward([{"path": torch.from_numpy(mid[None, :]), "sample_rate": c["sr"]}])[0]
        c.update({k: round(float(v), 2) for k, v in a.items()})
        c["score"] = round(c["sim"] + 0.03 * c["CE"], 3)
    cands.sort(key=lambda c: -c["score"])
    os.makedirs(REVIEW, exist_ok=True)
    top = [c for c in cands if c["source"] == "ElevenLabs"][:3]
    for i, c in enumerate(top, 1):
        a = int(10 * c["sr"])
        sf.write(os.path.join(REVIEW, f"{i}_{c['name'].replace('.mp3', '')}.wav"), c["x"][a : a + int(20 * c["sr"])],
                 c["sr"])
    rows = [{k: v for k, v in c.items() if k not in ("x", "sr")} for c in cands]
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        print(f"{r['name']:22s} {r['source']:22s} sim {r['sim']:.3f} CE {r['CE']:.2f} PQ {r['PQ']:.2f} score {r['score']:.3f}")


if __name__ == "__main__":
    main()
