"""Автопроверка записи перед отправкой владельцу (правка дизайнера 2026-11-29, пункт 4).

Берёт сырую запись Studio (video_capture: <id>.mp4 и pts.json рядом) и проверяет:
- звук: нет клиппинга (≥ 3 сэмпла подряд у |x| ≥ 0.999) и цифровой тишины (|x| < 1e-5 дольше 0.3 с между первым и
  последним звуком); Audiobox PQ и CE не ниже порогов (PQ_MIN, CE_MIN);
- кадры: выпавшие (кадров меньше, чем 30 к/с за длину записи) — не больше DROP_MAX доли; замирания (дыра в pts дольше
  STALL_S) — ни одного; неподвижная картинка дольше FREEZE_MAX — в сведения (спокойный план — не ошибка);
- вспышки: пары встречных перепадов яркости ≥ 0.1 (тёмный кадр < 0.8) в любом окне 2×2 из сетки 4×4 —
  не больше 3 за любую секунду;
- синхрон (с --track): дорожка показа ищется в записи по взаимной корреляции огибающих; для каждого её удара
  (scripts/audio/tracks.json) ближайшее событие картинки (скачок кадра или яркости) в ±0.25 с должно быть в ±50 мс.
  Удары без события картинки перечисляются отдельно (не ошибка: не на каждом ударе меняется кадр).
Выход — JSON (--out) и сводка в консоль; код выхода 0 — всё прошло, 1 — есть провал.
Запуск (окружение инструментов):
  python scripts/audio/autocheck.py <запись.mp4> [--track ShowNormal [--track ShowBoss]] [--out отчёт.json]
Зависит от: av (PyAV), numpy, librosa, soundfile, audiobox_aesthetics.
"""

import argparse
import json
import os
import sys

import av
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRACKS = os.path.join(ROOT, "scripts", "audio", "tracks.json")
SR = 22050
PQ_MIN, CE_MIN = 7.0, 5.0
DROP_MAX = 0.02  # доля выпавших кадров
STALL_S = 0.1  # дыра между кадрами, с — замирание
FREEZE_MAX = 0.5  # неподвижная картинка дольше, с — в сведения
SYNC_MS = 50
FLASH_DELTA, FLASH_DARK, FLASH_PER_S = 0.10, 0.80, 3


def decode(path):
    """Кадры (время, серая уменьшенная картинка 0…1) и звук (моно SR) одной записи."""
    times, frames, audio = [], [], []
    with av.open(path) as c:
        res = av.AudioResampler(format="flt", layout="mono", rate=SR)
        a0 = None
        for packet in c.demux():
            for fr in packet.decode():
                if isinstance(fr, av.VideoFrame):
                    times.append(float(fr.time))
                    frames.append(fr.reformat(width=160, height=66, format="gray").to_ndarray().astype(np.float32) / 255)
                elif isinstance(fr, av.AudioFrame):
                    if a0 is None:
                        a0 = float(fr.time or 0.0)
                    for r in res.resample(fr):
                        audio.append(r.to_ndarray().reshape(-1))
        for r in res.resample(None):
            audio.append(r.to_ndarray().reshape(-1))
    order = np.argsort(times)
    t = np.array(times)[order]
    f = np.stack([frames[i] for i in order])
    x = np.concatenate(audio) if audio else np.zeros(1, np.float32)
    return t, f, x, a0 or 0.0


def runs(mask):
    """Отрезки подряд идущих True: [(начало, длина)]."""
    d = np.diff(np.concatenate([[0], mask.astype(np.int8), [0]]))
    starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
    return [(int(a), int(b - a)) for a, b in zip(starts, ends)]


def turns_of(y, t):
    """Перепады яркости ≥ FLASH_DELTA (с гистерезисом от последнего экстремума), где тёмный уровень < FLASH_DARK."""
    out, direction, lo, hi = [], 0, y[0], y[0]
    for k in range(1, len(y)):
        v = y[k]
        if direction == 0:
            lo, hi = min(lo, v), max(hi, v)
            if v - lo >= FLASH_DELTA:
                direction, low = 1, lo
            elif hi - v >= FLASH_DELTA:
                direction, low = -1, v
            else:
                continue
            if low < FLASH_DARK:
                out.append(t[k])
            lo = hi = v
        elif direction == 1:
            if v > hi:
                hi = v
            elif hi - v >= FLASH_DELTA:
                if v < FLASH_DARK:
                    out.append(t[k])
                direction, lo = -1, v
        else:
            if v < lo:
                lo = v
            elif v - lo >= FLASH_DELTA:
                if lo < FLASH_DARK:
                    out.append(t[k])
                direction, hi = 1, v
    return out


def check_audio(x):
    clip = [r for r in runs(np.abs(x) >= 0.999) if r[1] >= 3]
    loud = np.where(np.abs(x) > 1e-3)[0]
    silence = []
    if len(loud):
        a, b = loud[0], loud[-1]
        silence = [(a + s / SR, n / SR) for s, n in runs(np.abs(x[a:b]) < 1e-5) if n / SR > 0.3]
    import torch
    from audiobox_aesthetics.infer import initialize_predictor

    pred = initialize_predictor()
    aes = pred.forward([{"path": torch.from_numpy(x[None, :].copy()), "sample_rate": SR}])[0]
    aes = {k: round(float(v), 2) for k, v in aes.items()}
    return {
        "clipping_runs": len(clip),
        "silence_gaps_s": [[round(a, 2), round(n, 2)] for a, n in silence],
        "aesthetics": aes,
        "ok": not clip and not silence and aes["PQ"] >= PQ_MIN and aes["CE"] >= CE_MIN,
    }


def check_frames(t, f, pts_path):
    step = 1 / 30
    if pts_path and os.path.exists(pts_path):
        pts = np.array([p["pts"] for p in json.load(open(pts_path))]) / 90000
    else:
        pts = t
    gaps = np.diff(pts)
    expected = int(round((pts[-1] - pts[0]) / step)) + 1
    dropped = max(0, expected - len(pts))
    # замирание игры — дыра во времени кадров (движок не отдал кадр дольше STALL_S); неподвижная картинка при
    # идущих кадрах — просто спокойный план (карточка, удержание), это сведения, не ошибка
    stalls = [[round(float(pts[i]), 2), round(float(g), 3)] for i, g in enumerate(gaps) if g > STALL_S]
    diff = np.array([0.0] + [float(np.mean(np.abs(f[i] - f[i - 1]))) for i in range(1, len(f))])
    still = [(float(t[s]), float(t[min(len(t) - 1, s + n)] - t[s])) for s, n in runs(diff < 0.002) if n >= 2]
    still = [(a, d) for a, d in still if d >= FREEZE_MAX]
    return {
        "frames": len(pts), "expected_at_30fps": expected, "dropped": dropped,
        "drop_share": round(dropped / max(1, expected), 3), "stalls": stalls,
        "still_s": [[round(a, 2), round(d, 2)] for a, d in still],
        "ok": dropped / max(1, expected) <= DROP_MAX and not stalls,
    }, diff


def flashes(t, f):
    h, w = f.shape[1:]
    grid = np.stack([[f[:, i * h // 4 : (i + 1) * h // 4, j * w // 4 : (j + 1) * w // 4].mean(axis=(1, 2))
                      for j in range(4)] for i in range(4)])  # 4 × 4 × кадры
    worst, where = 0, None
    for i in range(3):
        for j in range(3):
            turns = turns_of(grid[i : i + 2, j : j + 2].mean(axis=(0, 1)), t)
            pairs = np.array(turns[1::2])  # вспышка — пара встречных перепадов
            for k in range(len(pairs)):
                n = int(np.sum((pairs >= pairs[k]) & (pairs < pairs[k] + 1.0)))
                if n > worst:
                    worst, where = n, float(pairs[k])
    return {"max_flashes_per_s": worst, "at_s": where, "ok": worst <= FLASH_PER_S}


def visual_events(t, f, diff):
    lum = f.mean(axis=(1, 2))
    jump = np.abs(np.diff(lum, prepend=lum[0]))
    s = diff + jump
    med = float(np.median(s))
    mad = float(np.median(np.abs(s - med))) + 1e-6
    thr = max(0.03, med + 6 * mad)
    ev = []
    for k in range(1, len(s) - 1):
        if s[k] >= thr and s[k] >= s[k - 1] and s[k] >= s[k + 1]:
            ev.append(float(t[k] - (t[k] - t[k - 1]) / 2))  # перемена — между кадрами k-1 и k
    return ev


def locate(x, track_path):
    import librosa
    import soundfile as sf

    y, sr = sf.read(track_path, always_2d=True, dtype="float32")
    y = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=SR)
    hop = 128
    er = librosa.onset.onset_strength(y=x, sr=SR, hop_length=hop)
    et = librosa.onset.onset_strength(y=y, sr=SR, hop_length=hop)
    er, et = er - er.mean(), et - et.mean()
    c = np.correlate(er, et, mode="valid") if len(er) >= len(et) else np.zeros(1)
    k = int(np.argmax(c))
    seg = er[k : k + len(et)]
    score = float(c[k] / (np.linalg.norm(seg) * np.linalg.norm(et) + 1e-9))
    return k * hop / SR, score


def check_sync(x, a0, events, names):
    meta = json.load(open(TRACKS, encoding="utf-8"))
    out, ok = [], True
    for name in names:
        lag, score = locate(x, os.path.join(ROOT, meta[name]["file"]))
        lag += a0  # звук записи начинается в a0 на общей шкале кадров
        found = score >= 0.3
        hits = []
        for h in meta[name]["hits"]:
            at = lag + h["t"]
            near = [e for e in events if abs(e - at) <= 0.25]
            if near:
                e = min(near, key=lambda e: abs(e - at))
                hits.append({"sound": h["sound"], "t": h["t"], "offset_ms": round((e - at) * 1000)})
            else:
                hits.append({"sound": h["sound"], "t": h["t"], "offset_ms": None})
        matched = [h["offset_ms"] for h in hits if h["offset_ms"] is not None]
        bad = [h for h in hits if h["offset_ms"] is not None and abs(h["offset_ms"]) > SYNC_MS]
        track_ok = found and not bad
        ok = ok and track_ok
        out.append({"track": name, "start_s": round(lag, 3), "match_score": round(score, 2), "found": found,
                    "hits": hits, "matched": len(matched),
                    "median_offset_ms": round(float(np.median(matched))) if matched else None,
                    "out_of_sync": [f"{h['sound']}@{h['t']}: {h['offset_ms']} мс" for h in bad], "ok": track_ok})
    return out, ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--track", action="append", default=[])
    ap.add_argument("--out")
    a = ap.parse_args()
    t, f, x, a0 = decode(a.video)
    pts = os.path.join(os.path.dirname(a.video), "pts.json")
    rep = {"video": os.path.basename(a.video), "seconds": round(float(t[-1] - t[0]), 2), "audio_start_s": round(a0, 3),
           "video_start_s": round(float(t[0]), 3)}
    rep["audio"] = check_audio(x)
    rep["frames"], diff = check_frames(t, f, pts)
    rep["flashes"] = flashes(t, f)
    if a.track:
        rep["sync"], sync_ok = check_sync(x, a0, visual_events(t, f, diff), a.track)
    else:
        sync_ok = True
    rep["ok"] = rep["audio"]["ok"] and rep["frames"]["ok"] and rep["flashes"]["ok"] and sync_ok
    if a.out:
        with open(a.out, "w", encoding="utf-8", newline="\n") as fo:
            json.dump(rep, fo, ensure_ascii=False, indent=1)
    au, fr, fl = rep["audio"], rep["frames"], rep["flashes"]
    print(f"{rep['video']}: {rep['seconds']} с — {'ПРОШЛА' if rep['ok'] else 'ПРОВАЛ'}")
    print(f"  звук: клиппинг {au['clipping_runs']}, тишина {au['silence_gaps_s']}, PQ {au['aesthetics']['PQ']}"
          f" CE {au['aesthetics']['CE']} — {'ок' if au['ok'] else 'ПРОВАЛ'}")
    print(f"  кадры: {fr['frames']} из {fr['expected_at_30fps']} (выпало {fr['drop_share']:.1%}), замирания"
          f" {fr['stalls'][:6]} — {'ок' if fr['ok'] else 'ПРОВАЛ'}; неподвижно (сведения) {fr['still_s']}")
    print(f"  начало звука {rep['audio_start_s']} с, кадров {rep['video_start_s']} с")
    print(f"  вспышки: до {fl['max_flashes_per_s']} в секунду — {'ок' if fl['ok'] else 'ПРОВАЛ'}")
    for s in rep.get("sync", []):
        print(f"  синхрон {s['track']}: начало {s['start_s']} с (совпадение {s['match_score']}), ударов с картинкой"
              f" {s['matched']}/{len(s['hits'])}, медиана {s['median_offset_ms']} мс, мимо {s['out_of_sync']}"
              f" — {'ок' if s['ok'] else 'ПРОВАЛ'}")
    sys.exit(0 if rep["ok"] else 1)


if __name__ == "__main__":
    main()
