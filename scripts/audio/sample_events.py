"""Разбор видео-образца владельца на отдельные звуки (задача владельца 2026-11-30: «те же звуки, что в образце»).

Вход — звук видео-образца (snatch-it-tools\\refs\\raw\\sample.wav, из «Desktop 2026.11.29 - 12.45.31.02.mp4»).
- Начала звуков: сильные всплески огибающей (librosa onset, с откатом к началу атаки), ближе MERGE_S — один звук.
- Конец: огибающая вернулась к фону перед звуком (+3 дБ) на 50 мс, не дольше MAX_S и не дальше следующего начала.
- Что это: CLAP (общая модель) по словам LABELS; «фоновая музыка» с долей ≥ 0.5 — такт музыки, не звук.
- Повторы одного звука: близость CLAP «звук к звуку» ≥ SAME — одна группа (звук 1, 2, …): искать в библиотеке нужно
  только по одному из группы (самый громкий).
Выход:
- snatch-it-tools\\refs\\sample_events\\<№>_<t>.wav — отрезки (вне репозитория: чужая игра, только для сравнения);
- scripts/audio/sample_events.json — таблица событий (время, длина, громкость, слово CLAP, группа);
- кадры видео в моменты звуков — scripts/audio/sample_frames.py.
Запуск (окружение инструментов): python scripts/audio/sample_events.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAMPLE = r"C:\Users\uzhgb\snatch-it-tools\refs\raw\sample.wav"
OUT_DIR = r"C:\Users\uzhgb\snatch-it-tools\refs\sample_events"
OUT_JSON = os.path.join(ROOT, "scripts", "audio", "sample_events.json")
SR = 44100
HOP = 256
MERGE_S, MAX_S = 0.08, 4.0
SAME = 0.9
LABELS = [
    "cartoon pop", "whoosh swoosh", "ding chime bell", "magic sparkle shimmer", "coin collect", "clock tick",
    "impact boom thud", "rising riser build up", "button click", "wind ambience", "fanfare jingle reward",
    "background music",
]


def main():
    x, sr = sf.read(SAMPLE, always_2d=True, dtype="float32")
    x = x.mean(axis=1)
    if sr != SR:
        x = librosa.resample(x, orig_sr=sr, target_sr=SR)
    env = librosa.onset.onset_strength(y=x, sr=SR, hop_length=HOP)
    frames = librosa.onset.onset_detect(onset_envelope=env, sr=SR, hop_length=HOP, backtrack=True, units="frames",
                                        delta=0.25, wait=int(MERGE_S * SR / HOP))
    starts = librosa.frames_to_time(frames, sr=SR, hop_length=HOP)
    rms = librosa.feature.rms(y=x, frame_length=441, hop_length=441)[0]  # 10 мс
    events = []
    for i, t0 in enumerate(starts):
        a = int(t0 * 100)
        floor = float(np.median(rms[max(0, a - 30) : a])) if a > 3 else float(rms[: max(1, a)].mean())
        nxt = starts[i + 1] if i + 1 < len(starts) else len(x) / SR
        limit = int(min(t0 + MAX_S, nxt) * 100)
        peak_k = a + int(np.argmax(rms[a : max(a + 1, min(limit, a + 30))]))
        end = limit
        quiet = 0
        for k in range(peak_k, limit):
            quiet = quiet + 1 if rms[k] < floor * 1.41 else 0
            if quiet >= 5:
                end = k - 4
                break
        t1 = max(t0 + 0.04, end / 100)
        seg = x[int(t0 * SR) : int(t1 * SR)]
        peak_db = 20 * np.log10(float(np.abs(seg).max()) + 1e-9)
        rise_db = 20 * np.log10((float(rms[peak_k]) + 1e-9) / (floor + 1e-9))
        events.append({"t": round(float(t0), 3), "len": round(float(t1 - t0), 3), "peak_db": round(peak_db, 1),
                       "rise_db": round(rise_db, 1)})
    os.makedirs(OUT_DIR, exist_ok=True)
    paths = []
    for n, e in enumerate(events, 1):
        p = os.path.join(OUT_DIR, f"{n:03d}_{e['t']:.2f}.wav")
        sf.write(p, x[int(e["t"] * SR) : int((e["t"] + e["len"]) * SR)], SR)
        e["n"], e["file"] = n, os.path.basename(p)
        paths.append(p)
    model = ai_eval.clap_model(False)
    emb = ai_eval.audio_embed(model, paths)
    import contextlib

    with open(os.devnull, "w") as quiet_out, contextlib.redirect_stdout(quiet_out):
        temb = model.get_text_embedding(LABELS, use_tensor=False)
    temb = temb / np.linalg.norm(temb, axis=1, keepdims=True)
    probs = np.exp(emb @ temb.T * 20)
    probs /= probs.sum(axis=1, keepdims=True)
    for e, p in zip(events, probs):
        order = np.argsort(-p)
        e["label"] = LABELS[order[0]]
        e["label2"] = LABELS[order[1]]
        e["music"] = round(float(p[LABELS.index("background music")]), 2)
        e["sfx"] = bool(e["music"] < 0.5 and e["rise_db"] >= 3)
    # группы одинаковых звуков (среди звуков, не тактов музыки)
    idx = [i for i, e in enumerate(events) if e["sfx"]]
    group = {}
    g = 0
    for i in idx:
        if i in group:
            continue
        g += 1
        group[i] = g
        for j in idx:
            if j not in group and float(emb[i] @ emb[j]) >= SAME and abs(events[i]["len"] - events[j]["len"]) < 0.5:
                group[j] = g
    for i, e in enumerate(events):
        e["group"] = group.get(i)
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(events, f, ensure_ascii=False, indent=1)
    n_sfx = sum(e["sfx"] for e in events)
    print(f"событий {len(events)}, звуков (не музыка) {n_sfx}, групп {g}")
    for e in events:
        if e["sfx"]:
            print(f"{e['n']:3d} {e['t']:7.2f} с  {e['len']:.2f} с  пик {e['peak_db']:6.1f}  +{e['rise_db']:4.1f} дБ  "
                  f"гр {e['group']:3d}  {e['label']} / {e['label2']}")


if __name__ == "__main__":
    main()
