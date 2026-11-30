"""Автопроверка записи перед отправкой владельцу (правка дизайнера 2026-11-29, пункт 4).

Берёт сырую запись Studio (video_capture: <id>.mp4 и pts.json рядом) и проверяет:
- звук: нет клиппинга (≥ 3 сэмпла подряд у |x| ≥ 0.999) и цифровой тишины (|x| < 1e-5 дольше 0.3 с между первым и
  последним звуком); Audiobox PQ и CE не ниже порогов (PQ_MIN, CE_MIN);
- кадры: выпавшие (кадров меньше, чем 30 к/с за длину записи) — не больше DROP_MAX доли; замирания (дыра в pts дольше
  STALL_S) — ни одного; неподвижная картинка дольше FREEZE_MAX — в сведения (спокойный план — не ошибка);
- вспышки: пары встречных перепадов яркости ≥ 0.1 (тёмный кадр < 0.8) в любом окне 2×2 из сетки 4×4 —
  не больше 3 за любую секунду;
- дорожка (с --track): должна звучать в записи — ищется формой волны (нормированная взаимная корреляция): пик ≥ 0.5
  или пик ≥ 0.25 и в 2.5 раза выше любого другого места (своя дорожка — 0.36–0.96 и ×2.6–24, чужая — 0.10 и ×1.1).
  Дорожку, оборванную следующей (второй акт), сравнивает только по прозвучавшей части;
- синхрон картинки и звука (с --synclog): в игре при workspace.ShowSyncLog каждый удар картинки пишет, где в этот миг
  воспроизведение дорожки (ThrowController.syncMark); удар картинки сверяется с ударом дорожки (scripts/audio/
  tracks.json, KEY_TO_HIT) — расхождение не больше ±50 мс. Это замер в движке, без задержки вывода звука.
  По кадрам записи (visual_events) — только сведения: камера всё время движется, мелкие вспышки в уменьшенном
  кадре не видны, и точности ±50 мс такой замер не даёт.
Выход — JSON (--out) и сводка в консоль; код выхода 0 — всё прошло, 1 — есть провал.
Запуск (окружение инструментов):
  python scripts/audio/autocheck.py <запись.mp4> [--track ShowNormal [--track ShowBoss]] [--synclog журнал.txt]
         [--out отчёт.json]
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
WARMUP_S = 1.0  # начало записи без проверки тишины, с
TRACK_MIN, TRACK_RATIO = 0.25, 2.5  # дорожка звучит: пик совпадения и во сколько раз он выше остального
TRACK_STRONG = 0.5  # такой пик — дорожка звучит и без отношения (чужая дорожка даёт около 0.1)
NOVELTY_FRAMES, NOVELTY_ON, NOVELTY_PEAK = 8, 0.02, 0.03  # события картинки (visual_events)
# звук показа (sound(key) в ThrowController) → удар дорожки (build_tracks.py)
KEY_TO_HIT = {
    "LandChime": "K16Land", "RevealHit": "K19Reveal", "StingReveal": "K19Reveal", "Yank": "YankR", "Skid": "SkidR",
    "Scratch": "ScratchR", "Pop": "PopR", "StingGold": "TaDaGoldR", "StingMythic": "TaDaMythicR",
    "StingDiamond": "TaDaDiamondR", "Wobble": "WobbleR", "Click": "ClickR", "Rumble": "RumbleR", "Heartbeat": "HeartR",
    "Land": "BossLandR", "Roar": "GrowlR", "BeamSnap": "SnapR", "Crack": "SnapR", "StingCaught": "BossTaDaR",
}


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
        # первые WARMUP_S записи не смотрим: захват включается, музыка нарастает с нуля
        a, b = max(loud[0], int(WARMUP_S * SR)), loud[-1]
        silence = [((a + s) / SR, n / SR) for s, n in runs(np.abs(x[a:b]) < 1e-5) if n / SR > 0.3]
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


def visual_events(t, f):
    """Начала резких перемен картинки. Камера всё время движется, поэтому событие — не величина перемены, а её рост:
    перемена кадра в самой изменившейся области сетки 4×4 минус медиана за 8 прошлых кадров (NOVELTY_FRAMES).
    Событие — первый кадр выше NOVELTY_ON, если за 0.2 с рост доходит до NOVELTY_PEAK; время — между кадрами."""
    h, w = f.shape[1:]
    d = np.abs(np.diff(f, axis=0))
    reg = np.stack([d[:, i * h // 4 : (i + 1) * h // 4, j * w // 4 : (j + 1) * w // 4].mean(axis=(1, 2))
                    for i in range(4) for j in range(4)], axis=1).max(axis=1)
    s = np.concatenate([[0.0], reg])
    nov = np.array([s[k] - np.median(s[max(0, k - NOVELTY_FRAMES) : k]) if k else 0.0 for k in range(len(s))])
    ev, above = [], False
    for k in range(1, len(nov)):
        if nov[k] >= NOVELTY_ON and not above:
            window = nov[k : k + 1 + int(round(0.2 / max(1e-3, t[k] - t[k - 1])))]
            if window.max() >= NOVELTY_PEAK:
                ev.append(float(t[k] - (t[k] - t[k - 1]) / 2))
        above = nov[k] >= NOVELTY_ON
    return ev


def locate(x, track_path, max_seconds=None):
    import librosa
    import soundfile as sf

    y, sr = sf.read(track_path, always_2d=True, dtype="float32")
    from scipy.signal import correlate

    # дорожка лежит в записи как есть (под музыкой и ветром) — ищем её формой волны: нормированная взаимная
    # корреляция (FFT); огибающие путаются с музыкой лобби до броска
    y = librosa.resample(y.mean(axis=1), orig_sr=sr, target_sr=SR)
    y = y[: min(len(y), len(x) - 1)]
    if max_seconds is not None:  # дорожку оборвала следующая (второй акт) — сравнивается только прозвучавшая часть
        y = y[: max(int(0.5 * SR), int(max_seconds * SR))]
    c = np.abs(correlate(x, y, mode="valid", method="fft"))
    energy = np.concatenate([[0.0], np.cumsum(x.astype(np.float64) ** 2)])
    local = np.sqrt(energy[len(y) :] - energy[: len(energy) - len(y)])[: len(c)]
    score = c / (local * np.linalg.norm(y) + 1e-9)
    k = int(np.argmax(score))
    # выраженность: пик против лучшего совпадения дальше 0.5 с (в плотном миксе полного шоу пик ниже — 0.4, но
    # остальное — 0.03; чужая дорожка даёт пик ≈ остальному)
    far = np.abs(np.arange(len(score)) - k) > int(0.5 * SR)
    second = float(score[far].max()) if far.any() else 0.0
    return k / SR, float(score[k]), float(score[k]) / max(second, 1e-6)


def check_sync(x, a0, events, names):
    meta = json.load(open(TRACKS, encoding="utf-8"))
    out, ok = [], True
    found_at = [locate(x, os.path.join(ROOT, meta[n]["file"]))[0] for n in names]
    for i, name in enumerate(names):
        # следующая дорожка вступила раньше конца этой (второй акт обрывает первую) — сравнить прозвучавшую часть
        cut = None
        if i + 1 < len(names) and found_at[i + 1] - found_at[i] < meta[name]["seconds"]:
            cut = found_at[i + 1] - found_at[i]
        lag, score, ratio = locate(x, os.path.join(ROOT, meta[name]["file"]), cut)
        lag += a0  # звук записи начинается в a0 на общей шкале кадров
        found = score >= TRACK_STRONG or (score >= TRACK_MIN and ratio >= TRACK_RATIO)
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
        ok = ok and found
        out.append({"track": name, "start_s": round(lag, 3), "match_score": round(score, 2),
                    "match_ratio": round(ratio, 1), "found": found,
                    "frame_hits_info": hits, "frame_matched": len(matched),
                    "frame_median_offset_ms": round(float(np.median(matched))) if matched else None, "ok": found})
    return out, ok


def check_synclog(path):
    """Журнал ThrowController.syncMark: «ключ@дорожка@позиция;…» → расхождение удара картинки с ударом дорожки."""
    meta = json.load(open(TRACKS, encoding="utf-8"))
    raw = open(path, encoding="utf-8").read().strip()
    marks, unmatched = [], []
    for item in filter(None, raw.split(";")):
        key, track, pos = item.split("@")
        pos = float(pos)
        want = KEY_TO_HIT.get(key)
        cands = [h for h in meta.get(track, {}).get("hits", []) if h["sound"] == want and abs(h["t"] - pos) <= 0.5]
        if not cands:
            unmatched.append(f"{key}@{track}@{pos:.2f}")
            continue
        h = min(cands, key=lambda h: abs(h["t"] - pos))
        marks.append({"key": key, "track": track, "hit": want, "t": h["t"], "pos": round(pos, 3),
                      "offset_ms": round((pos - h["t"]) * 1000)})
    bad = [m for m in marks if abs(m["offset_ms"]) > SYNC_MS]
    offs = [m["offset_ms"] for m in marks]
    return {"marks": marks, "unmatched_info": unmatched, "matched": len(marks),
            "median_ms": round(float(np.median(offs))) if offs else None,
            "max_abs_ms": max((abs(o) for o in offs), default=None),
            "out_of_sync": [f"{m['key']}→{m['hit']}@{m['t']}: {m['offset_ms']} мс" for m in bad],
            "ok": bool(marks) and not bad}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--track", action="append", default=[])
    ap.add_argument("--synclog")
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
        rep["sync"], sync_ok = check_sync(x, a0, visual_events(t, f), a.track)
    else:
        sync_ok = True
    if a.synclog:
        rep["engine_sync"] = check_synclog(a.synclog)
        sync_ok = sync_ok and rep["engine_sync"]["ok"]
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
        print(f"  дорожка {s['track']}: звучит с {s['start_s']} с (совпадение {s['match_score']},"
              f" ×{s['match_ratio']} к остальному) —"
              f" {'ок' if s['ok'] else 'НЕ НАЙДЕНА'}; по кадрам (сведения) {s['frame_matched']}/"
              f"{len(s['frame_hits_info'])} ударов, медиана {s['frame_median_offset_ms']} мс")
    if "engine_sync" in rep:
        e = rep["engine_sync"]
        print(f"  синхрон в движке: ударов {e['matched']}, медиана {e['median_ms']} мс, наибольшее {e['max_abs_ms']} мс,"
              f" мимо {e['out_of_sync']} — {'ок' if e['ok'] else 'ПРОВАЛ'}; без удара в дорожке (сведения)"
              f" {e['unmatched_info']}")
    sys.exit(0 if rep["ok"] else 1)


if __name__ == "__main__":
    main()
