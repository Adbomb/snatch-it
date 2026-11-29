"""Обработка звуков показа (D75), версия 2 (замеры дизайнера 2026-11-29): варианты assets/audio/sfx_variants/*.mp3 →
выбор (как прежде, scripts/audio/sfx_pick.json) → OGG Vorbis в assets/audio/sfx/<имя>.ogg. Работает в Blender (aud +
numpy, без внешних программ).

Громкость — по LUFS (ITU-R BS.1770: K-взвешивание, сумма каналов), а не по пику:
  разовые звуки — максимум кратковременной громкости (окно 3 с; короче 3 с — весь звук) ≈ −14 LUFS, удар о землю
  (Land) — один из самых громких (−12), треск и качание (Crack, Wobble) — −15 (не тише −18); фанфары и «ПОЙМАН!» —
  −12; петли (Beam, Flight) — интегральная −20.
True peak (передискретизация ×4) — не выше −1 dBTP: при превышении мягкий лимитер (предпросмотр 1.5 мс, отпускание
60 мс), громкость после него догоняется заново. Петли — перекрёстное затухание конца в начало (80 мс, равная мощность),
шва нет. Разовые — затухание на входе 4 мс и на выходе 10 мс. Звуки у Ловибума (луч, треск, рывок, качание, рёв) —
моно; остальные — стерео. Таблица громкости и пиков до/после — scripts/audio/sfx_levels.json (и docs/AUDIO.md).
Выбор варианта: CHOICE ниже (номер, если владелец назвал), иначе — по замерам (длина, начало, шов у петель).

Запуск: blender -b --factory-startup --python scripts/audio/process_sfx.py -- <репо> [имя ...]
"""

import json
import math
import os
import sys

import aud
import numpy as np

ROOT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
ONLY = set(sys.argv[sys.argv.index("--") + 2:])  # имена звуков (пусто — все); остальные файлы не трогаются
VAR = os.path.join(ROOT, "assets", "audio", "sfx_variants")
OUT = os.path.join(ROOT, "assets", "audio", "sfx")
PROMPTS = json.load(open(os.path.join(ROOT, "scripts", "audio", "sfx_prompts.json"), encoding="utf-8"))
PICK = os.path.join(ROOT, "scripts", "audio", "sfx_pick.json")
LEVELS = os.path.join(ROOT, "scripts", "audio", "sfx_levels.json")
RATE = 44100
CEIL = -1.0  # dBTP
MONO = {"Beam", "Crack", "Yank", "Wobble", "Roar", "Tick", "TrainPop", "Crack2", "Rumble", "Heartbeat", "Skid", "Scratch",
        "BeamSnap"}
# Полоса частот (владелец 2026-11-29: «звук поимки с помехами»): ниже HP — инфранизы, которые хрипят на маленьких
# динамиках, выше LP — шипение и «металл» генерации. По умолчанию 35 Гц … 15 кГц; исключения — ниже.
BAND = {"Beam": (60, 15000), "Crack2": (40, 12000), "LandChime2": (40, 12000), "Rumble": (28, 8000),
        "Heartbeat": (28, 8000)}
BAND_DEFAULT = (35, 15000)
CHOICE = {}  # имя → номер варианта, если владелец назвал (иначе — по замерам)
FADE_IN, FADE_OUT, XFADE = 0.004, 0.010, 0.080


def target(name, spec):
    """(вид замера, цель LUFS)."""
    if name == "Ambience":  # ветер под тиканьем (образец: −38 дБ против −13 у тиканья)
        return "integrated", -32.0
    if spec.get("loop"):
        return "integrated", -20.0
    # звуки по образцу владельца (2026-11-29): уровни — как в образце относительно друг друга
    if name == "Tick":
        return "short_max", -16.0
    if name in ("Riser", "RevealHit"):
        return "short_max", -12.0
    if name.startswith("Fanfare") or name == "Caught":
        return "short_max", -12.0
    if name == "Land":
        return "short_max", -12.0
    if name in ("Crack", "Wobble", "Crack2"):
        return "short_max", -15.0
    if name == "Rumble":  # гул под «ЧТО-ТО ЕЩЁ…»: фон, нарастает к прыжку босса
        return "short_max", -16.0
    return "short_max", -14.0


# ── замеры ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def biquad_response(b, a, n_fft):
    w = np.linspace(0, math.pi, n_fft // 2 + 1)
    z = np.exp(-1j * w)
    return (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)


def k_filters(fs):
    # как pyloudnorm (BS.1770): полка +4 дБ на 1500 Гц (Q 1/√2) и срез ниже 38 Гц (Q 0.5)
    A, w0, q = 10 ** (4 / 40), 2 * math.pi * 1500 / fs, 1 / math.sqrt(2)
    al, c = math.sin(w0) / (2 * q), math.cos(w0)
    shelf = ([A * ((A + 1) + (A - 1) * c + 2 * math.sqrt(A) * al), -2 * A * ((A - 1) + (A + 1) * c),
              A * ((A + 1) + (A - 1) * c - 2 * math.sqrt(A) * al)],
             [(A + 1) - (A - 1) * c + 2 * math.sqrt(A) * al, 2 * ((A - 1) - (A + 1) * c),
              (A + 1) - (A - 1) * c - 2 * math.sqrt(A) * al])
    w0, q = 2 * math.pi * 38 / fs, 0.5
    al, c = math.sin(w0) / (2 * q), math.cos(w0)
    hp = ([(1 + c) / 2, -(1 + c), (1 + c) / 2], [1 + al, -2 * c, 1 - al])
    return shelf, hp


SHELF, HP = k_filters(RATE)


def k_weight(x):
    """K-взвешивание в частотной области (сигнал дополнен тишиной на 1 с — хвосты фильтров)."""
    n = len(x) + RATE
    n_fft = 1 << (n - 1).bit_length()
    H = biquad_response(*SHELF, n_fft) * biquad_response(*HP, n_fft)
    out = np.empty_like(x)
    for ch in range(x.shape[1]):
        X = np.fft.rfft(x[:, ch], n_fft)
        out[:, ch] = np.fft.irfft(X * H, n_fft)[: len(x)]
    return out


def ms_power(y, a, b):
    return float(np.sum(np.mean(y[a:b] ** 2, axis=0)))


def lufs(x, kind):
    y = k_weight(x)
    n = len(y)
    if kind == "integrated":
        blk, hop = int(0.4 * RATE), int(0.1 * RATE)
        z = [ms_power(y, i, i + blk) for i in range(0, max(1, n - blk + 1), hop)] or [ms_power(y, 0, n)]
        z = [p for p in z if -0.691 + 10 * math.log10(max(p, 1e-12)) > -70]
        if not z:
            return -99.0
        rel = -0.691 + 10 * math.log10(np.mean(z)) - 10
        z = [p for p in z if -0.691 + 10 * math.log10(p) > rel]
        return -0.691 + 10 * math.log10(max(np.mean(z), 1e-12))
    win = min(n, int(3.0 * RATE))
    hop = int(0.1 * RATE)
    best = max(ms_power(y, i, i + win) for i in range(0, max(1, n - win + 1), hop))
    return -0.691 + 10 * math.log10(max(best, 1e-12))


def oversample4(x):
    n = len(x)
    out = np.empty((n * 4, x.shape[1]))
    for ch in range(x.shape[1]):
        X = np.fft.rfft(x[:, ch])
        Y = np.zeros(n * 2 + 1, dtype=complex)
        Y[: len(X)] = X
        out[:, ch] = np.fft.irfft(Y, n * 4) * 4
    return out


def true_peak(x):
    return 20 * math.log10(max(float(np.max(np.abs(oversample4(x)))), 1e-9))


# ── обработка ────────────────────────────────────────────────────────────────────────────────────────────────────────
def limit(x, ceil_db):
    """Мягкий лимитер по true peak: требуемое ослабление по огибающей ×4, предпросмотр и отпускание."""
    ceil = 10 ** (ceil_db / 20)
    env = np.max(np.abs(oversample4(x)).reshape(len(x), 4, x.shape[1]), axis=(1, 2))
    need = np.minimum(1.0, ceil / np.maximum(env, 1e-9))
    look = max(1, int(0.0015 * RATE))
    # предпросмотр: минимум по окну вперёд
    pad = np.concatenate([need, np.ones(look)])
    ahead = np.min(np.lib.stride_tricks.sliding_window_view(pad, look + 1), axis=1)[: len(need)]
    rel = math.exp(-1 / (0.06 * RATE))
    g = np.empty_like(ahead)
    cur = 1.0
    for i, v in enumerate(ahead):
        cur = v if v < cur else v + (cur - v) * rel
        g[i] = cur
    return x * g[:, None]


def bandlimit(x, hp, lp):
    """Срез ниже hp и выше lp в частотной области (плавный край — косинус в октаву), без сдвига фазы."""
    n = len(x)
    n_fft = 1 << (n - 1).bit_length()
    f = np.fft.rfftfreq(n_fft, 1 / RATE)
    g = np.ones_like(f)
    lo = (f < hp)
    g[lo] = 0.5 - 0.5 * np.cos(np.pi * np.clip(np.log2(np.maximum(f[lo], 1e-3) / (hp / 2)), 0, 1))
    hi = f > lp
    g[hi] = 0.5 + 0.5 * np.cos(np.pi * np.clip(np.log2(f[hi] / lp), 0, 1))
    out = np.empty_like(x)
    for ch in range(x.shape[1]):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch], n_fft) * g, n_fft)[:n]
    return out


def fades(x, loop):
    x = x.copy()
    n = len(x)
    if loop:
        k = min(int(XFADE * RATE), n // 3)
        t = np.linspace(0, math.pi / 2, k)[:, None]
        head = x[:k] * np.sin(t) + x[n - k:] * np.cos(t)  # конец перетекает в начало — шва нет
        return np.concatenate([head, x[k:n - k]])
    a = int(FADE_IN * RATE)
    x[:a] *= np.linspace(0, 1, a)[:, None]
    b = int(FADE_OUT * RATE)
    x[n - b:] *= np.linspace(1, 0, b)[:, None]
    return x


def read(path):
    s = aud.Sound(path).resample(RATE, aud.RESAMPLE_QUALITY_HIGH) if hasattr(aud, "RESAMPLE_QUALITY_HIGH") else \
        aud.Sound(path).resample(RATE, True)
    a = np.asarray(s.data(), dtype=np.float64)
    return a if a.ndim == 2 else a[:, None]


def write(path, x):
    mono = x.shape[1] == 1
    snd = aud.Sound.buffer(np.ascontiguousarray(x, dtype=np.float32), RATE)
    if os.path.exists(path):
        os.remove(path)
    snd.write(path, RATE, aud.CHANNELS_MONO if mono else aud.CHANNELS_STEREO, aud.FORMAT_FLOAT32,
              aud.CONTAINER_OGG, aud.CODEC_VORBIS, 160000)


def seam(x):
    return float(np.max(np.abs(x[0] - x[-1])))


def main():
    pick = json.load(open(PICK, encoding="utf-8")) if os.path.exists(PICK) else {}
    levels = {}
    old = json.load(open(LEVELS, encoding="utf-8")) if os.path.exists(LEVELS) else {}
    for name, spec in PROMPTS.items():
        if ONLY and name not in ONLY:
            if name in old:
                levels[name] = old[name]
            continue
        kind, goal = target(name, spec)
        loop = bool(spec.get("loop"))
        old_path = os.path.join(OUT, name + ".ogg")
        before = None
        if os.path.exists(old_path):
            ob = read(old_path)
            before = {"lufs": round(lufs(ob, kind), 1), "tp": round(true_peak(ob), 1),
                      "seam": round(seam(ob), 3) if loop else None, "ch": ob.shape[1]}
        best = (f"{name}_v{CHOICE[name]}.mp3" if name in CHOICE else pick.get(name, {}).get("best"))
        x = read(os.path.join(VAR, best))
        if name in MONO:
            x = x.mean(axis=1, keepdims=True)
        elif x.shape[1] == 1:
            x = np.repeat(x, 2, axis=1)
        x = bandlimit(x, *BAND.get(name, BAND_DEFAULT))
        x = fades(x, loop)
        src = x
        ceil = CEIL - 0.3  # запас на кодек
        for _attempt in range(4):
            gain = 10 ** ((goal - lufs(src, kind)) / 20)
            y = src
            for _ in range(60):
                y = src * gain
                if true_peak(y) > ceil:
                    y = limit(y, ceil)
                err = goal - lufs(y, kind)
                if abs(err) < 0.2:
                    break
                gain *= 10 ** (err / 20)  # лимитер срезал громкость — прибавить до цели
            write(old_path, y)
            fin = read(old_path)
            tp = true_peak(fin)
            if tp <= CEIL:
                break
            ceil -= tp - CEIL + 0.2  # кодек поднял пик — потолок ниже и заново
        after = {"lufs": round(lufs(fin, kind), 1), "tp": round(tp, 1),
                 "seam": round(seam(fin), 3) if loop else None, "ch": fin.shape[1]}
        levels[name] = {"variant": best, "measure": kind, "target": goal, "before": before, "after": after,
                        "dur": round(len(fin) / RATE, 2)}
        print("LEVEL", name, best, before, "→", after)
    json.dump(levels, open(LEVELS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ГОТОВО", len(levels))


if __name__ == "__main__":
    main()
