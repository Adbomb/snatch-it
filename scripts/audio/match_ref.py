"""Выбор варианта звука по образцу владельца (видео 2026-11-29): для каждого имени с полем "ref" в sfx_prompts.json
(«начало-конец» в секундах образца) сравнивает варианты assets/audio/sfx_variants/<имя>_v<N>.mp3 с отрезком образца:
форма спектра (24 полосы 60 Гц – 16 кГц, дБ, без общей громкости), огибающая (громкость по 20 мс, 32 точки по
звучащей части) и длина звучащей части. Лучший вариант пишется в scripts/audio/sfx_pick.json (дальше —
process_sfx.py), расстояния — в sfx_match.json. Сам образец в репозиторий не кладётся (только путь в аргументе).

Запуск: blender -b --factory-startup --python scripts/audio/match_ref.py -- <репо> <образец.wav> [имя ...]
"""

import json
import math
import os
import sys

import aud
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
ROOT, REF = os.path.abspath(args[0]), args[1]
ONLY = set(args[2:])
A = os.path.join(ROOT, "scripts", "audio")
VAR = os.path.join(ROOT, "assets", "audio", "sfx_variants")
RATE = 44100
PROMPTS = json.load(open(os.path.join(A, "sfx_prompts.json"), encoding="utf-8"))
PICK = os.path.join(A, "sfx_pick.json")
EDGES = np.geomspace(60, 16000, 25)


def read(path):
    s = aud.Sound(path).resample(RATE, True)
    x = np.asarray(s.data(), dtype=np.float64)
    return (x if x.ndim == 2 else x[:, None]).mean(axis=1)


def active(m):
    """Звучащая часть: от первого до последнего кадра 20 мс не тише −30 дБ от пика."""
    hop = int(0.02 * RATE)
    env = np.array([math.sqrt(float(np.mean(m[i:i + hop] ** 2)) + 1e-12) for i in range(0, max(1, len(m) - hop), hop)])
    db = 20 * np.log10(env / env.max())
    on = np.where(db > -30)[0]
    a, b = (on[0], on[-1] + 1) if len(on) else (0, len(env))
    return m[a * hop:b * hop], db[a:b]


def features(m, loop=False):
    seg, db = active(m) if not loop else (m, np.zeros(32))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    f = np.fft.rfftfreq(len(seg), 1 / RATE)
    bands = np.array([sp[(f >= lo) & (f < hi)].sum() + 1e-12 for lo, hi in zip(EDGES[:-1], EDGES[1:])])
    shape = 10 * np.log10(bands)
    shape -= shape.max()
    shape = np.maximum(shape, -60)
    envp = np.interp(np.linspace(0, len(db) - 1, 32), np.arange(len(db)), db) if len(db) > 1 else np.zeros(32)
    return {"shape": shape, "env": np.maximum(envp, -30), "dur": len(seg) / RATE}


def distance(r, v, loop):
    d_spec = float(np.sqrt(np.mean((r["shape"] - v["shape"]) ** 2)))  # дБ
    if loop:
        return d_spec, d_spec, 0.0, 0.0
    d_env = float(np.mean(np.abs(r["env"] - v["env"])))  # дБ
    d_dur = abs(math.log(v["dur"] / r["dur"])) * 10
    return d_spec + 0.5 * d_env + d_dur, d_spec, d_env, d_dur


ref = read(REF)
pick = json.load(open(PICK, encoding="utf-8")) if os.path.exists(PICK) else {}
report = {}
for name, spec in PROMPTS.items():
    if "ref" not in spec or (ONLY and name not in ONLY):
        continue
    t0, t1 = (float(t) for t in spec["ref"].split("-"))
    loop = bool(spec.get("loop"))
    rf = features(ref[int(t0 * RATE):int(t1 * RATE)], loop)
    rows = {}
    for v in range(1, 9):
        fn = f"{name}_v{v}.mp3"
        p = os.path.join(VAR, fn)
        if not os.path.exists(p):
            continue
        tot, ds, de, dd = distance(rf, features(read(p), loop), loop)
        rows[fn] = {"score": round(tot, 2), "spectrum_db": round(ds, 1), "envelope_db": round(de, 1),
                    "length": round(dd / 10, 2)}
    best = min(rows, key=lambda k: rows[k]["score"])
    report[name] = {"ref": spec["ref"], "ref_len": round(rf["dur"], 2), "best": best, "variants": rows}
    pick[name] = {"best": best, "loop": loop, "variants": rows, "by": "образец владельца"}
    print("MATCH", name, best, rows[best], "ref_len", round(rf["dur"], 2))
json.dump(pick, open(PICK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(report, open(os.path.join(A, "sfx_match.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ГОТОВО", len(report))
