# -*- coding: utf-8 -*-
"""Звук боя с Junkyard Dog — цельная дорожка под events.json (время — секунды показа).

Внутри только то, что можно перезаливать как своё: ElevenLabs (тариф Creator, docs/AUDIO.md), Kenney CC0, наш синтез.
Звуков библиотеки Roblox / ProSoundEffects и записи из игры (a_full.wav) здесь нет — clip() пускает только папки ALLOW.
Все моменты берутся из events.json (сначала node events.mjs); шаги галопа — из fight.js + tempo.js через node (нет node — равномерно между метками).
Музыка — muzyka.py (свой синтез). Картинка для просмотра глазами — spektr.py.
Выход: snd.wav (44100, стерео, 16 бит, длина = duration), zvuk_spisok.json (время, звук, громкость, источник).
Запуск: venv/bin/python zvuk.py            — собрать и проверить числами
        venv/bin/python zvuk.py --check    — только проверить готовый snd.wav
        venv/bin/python zvuk.py --stems    — собрать и сохранить шины в _stems.npz (их рисует spektr.py)
После сборки рядом с snd.wav пишется fight_dog.ogg (Vorbis ≈ 160 кбит/с, ffmpeg).
Громкость звука — дБ по самому громкому окну 50 мс (RMS), до общего ограничителя.
"""
import json, os, re, subprocess, sys, types, wave, zlib
import numpy as np
sys.path.insert(0,'../boj5'); import muzyka
K4=2**(-4/12); K1=2**(-1/12)   # звуки сцены — в тональность трека владельца: соль-диез минор / си мажор
HERE_OUT=os.path.dirname(os.path.abspath(__file__))

HERE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../boj5')); REPO = '/home/user/snatch-it/assets/audio'; SRC = os.path.join(HERE, 'snd_src')
SR = 44100
EV = json.load(open(os.path.join(HERE, 'events.json'), encoding='utf-8')); DUR = float(EV['duration'])
def T(n):
    if n not in EV['events']: raise SystemExit('нет события в events.json: ' + n)
    return float(EV['events'][n]['T'])
N = int(round(DUR * SR)); TAIL = int(3 * SR); M = N + TAIL
CEIL = -2.4        # потолок, dBFS (требование ≤ −1.5; Vorbis после сжатия поднимает пик ещё на ≈ 0,6 дБ)
TRACK = -1.7; MASTER = -5.5      # общий подъём перед ограничителем, дБ
ALLOW = {'sfx_variants': 'ElevenLabs Sound Effects', 'music_variants': 'ElevenLabs Music', 'tracks/kenney_': 'Kenney CC0'}

# ── кирпичики ────────────────────────────────────────────────────────────────────────────────────
def fast(n):
    b = 1 << int(np.ceil(np.log2(n)))
    for k in (9 / 16, 5 / 8, 3 / 4, 27 / 32, 15 / 16):
        if b * k >= n: return int(b * k)
    return b
def ns(d): return int(d * SR + 1e-6)   # длина в сэмплах, одинаково везде
def db(x): return 10 ** (np.asarray(x, float) / 20)
def seed(name): return np.random.default_rng(zlib.crc32(name.encode()))
def mask(q, lo, hi):
    m = np.ones_like(q)
    if lo: m = m * np.exp(-np.maximum(0, (lo - q) / (lo * .45)) ** 2)
    if hi: m = m * np.exp(-np.maximum(0, (q - hi) / (hi * .45)) ** 2)
    return m
def filt(x, lo=None, hi=None):
    n = len(x); f = fast(n + 4000); F = np.fft.rfft(x, f, axis=0); m = mask(np.fft.rfftfreq(f, 1 / SR), lo, hi)
    return np.fft.irfft(F * (m[:, None] if x.ndim == 2 else m), f, axis=0)[:n]
def speed(x, k):
    """Скорость k (<1 — медленнее и ниже), точная передискретизация через спектр."""
    if abs(k - 1) < 1e-3: return x
    n = len(x); p = fast(n + 2000); m = int(round(p / k)); F = np.fft.rfft(x, p, axis=0)
    y = np.fft.irfft(F, m, axis=0) * m / p; return y[:int(n / k)]
def lin(points, n=None, t0=0.):
    n = M if n is None else n; a = np.array(sorted(points), float)
    g = np.interp(np.arange(0, n, 64) / SR + t0, a[:, 0], a[:, 1]); return np.interp(np.arange(n), np.arange(0, n, 64), g)
def fades(x, a=.0015, b=.02):
    x = x.copy(); n = len(x); i = max(1, min(int(a * SR), n // 2)); j = max(1, min(int(b * SR), n // 2)); w = lambda k: .5 - .5 * np.cos(np.pi * np.arange(k) / k)
    s = (slice(None), None) if x.ndim == 2 else slice(None); x[:i] *= w(i)[s]; x[n - j:] *= w(j)[::-1][s]; return x
def r50(x, w=.05):
    e = (x ** 2).mean(1) if x.ndim == 2 else x ** 2; k = int(w * SR); c = np.concatenate([[0], np.cumsum(e)])
    return np.sqrt(c[-1] / k + 1e-12) if len(e) <= k else np.sqrt(((c[k::64] - c[:-k:64][:len(c[k::64])]) / k).max() + 1e-12)

USED, LOG = {}, []
def clip(name, k=1., a=0., b=None, lo=None, hi=None, out=.03, rev=False):
    """Готовый звук: имя варианта → моно или стерео без тишины в начале, скорость k, обрезка a…b (с исходника), полоса lo…hi."""
    path = f'{REPO}/tracks/{name}.ogg' if name.startswith('kenney_') else f'{REPO}/{"music_variants" if name.startswith("Sting") else "sfx_variants"}/{name}.mp3'
    rel = path[len(REPO) + 1:]; src = next(v for p, v in ALLOW.items() if rel.startswith(p))  # чужая папка — ошибка, а не звук
    if name not in USED:
        os.makedirs(SRC, exist_ok=True); w = os.path.join(SRC, name + '.wav')
        if not os.path.exists(w): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ar', str(SR), '-c:a', 'pcm_f32le', w], check=True)
        raw = open(w, 'rb').read(); ch = int.from_bytes(raw[22:24], 'little'); d = raw.index(b'data'); n = int.from_bytes(raw[d + 4:d + 8], 'little')
        x = np.frombuffer(raw[d + 8:d + 8 + n // (4 * ch) * 4 * ch], '<f4').astype(float).reshape(-1, ch); x = x[:, 0] if ch == 1 else x[:, :2]
        x = x - x.mean(0); m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); x = x[max(0, int(np.argmax(m > .01 * m.max())) - 40):]
        USED[name] = (x, 'assets/audio/' + rel, src)
    x, rel, src = USED[name]; x = x[int(a * SR):None if b is None else int(b * SR)]; x = speed(x, k)
    if lo or hi: x = filt(x, lo, hi)
    x = fades(x, .001, out); x = x[::-1].copy() if rev else x
    return x, name, src, rel, k
SYN = 'наш синтез'
B = {k: np.zeros((M, 2)) for k in ('W', 'X', 'H', 'J', 'A', 'S', 'O', 'P')}   # мир, комикс, сердце/дыхание, победа, гроза; музыка: долгий тон, короткие смычки, ударные
def put(bus, x, t, lv, what='', pan=0., ref='on', trim=None):
    """Поставить звук: момент t — начало удара ('on'), самое громкое место ('pk') или конец ('end'); lv — дБ (окно 50 мс)."""
    name, src, rel, k = None, SYN, None, 1.
    if isinstance(x, tuple): x, name, src, rel, k = x
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
    if ref == 'on': o = int(np.argmax(m > .12 * m.max()))
    elif ref == 'end': o = len(m)
    elif ref == 'pk': h = 441; c = np.convolve(m ** 2, np.ones(h) / h, 'same'); o = int(np.argmax(c))
    else: o = int(ref * SR)
    if trim is not None: x = fades(x[:max(400, int(trim * SR) + o)], .0005, min(.12, trim * .3))
    y = x * db(lv) / r50(x); i = int(round(t * SR)) - o; st = i / SR
    if i < 0: y = fades(y[-i:], .003, .001); i = 0
    if y.ndim == 1: th = (pan + 1) * np.pi / 4; y = np.stack([y * np.cos(th), y * np.sin(th)], 1) * 1.0
    n = min(len(y), M - i)
    if n <= 0: return
    B[bus][i:i + n] += y[:n]
    LOG.append(dict(t=round(float(t), 3), start=round(max(0., st), 3), sound=name or 'синтез', what=what, level_db=round(float(lv), 1), speed=round(float(k), 3), source=src, file=rel or 'zvuk.py', bus=bus))

def boom(d=.8, f0=95, f1=34, k=14, dec=6, nz=.55, hi=900, sat=1.6, s='boom'):
    q = np.arange(ns(d)) / SR; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-q * k)) / SR; e = np.exp(-q * dec)
    x = np.tanh(sat * np.sin(ph) * e) / np.tanh(sat); z = filt(seed(s).normal(size=len(q)), 60, hi); return fades(x + nz * z / z.std() * .5 * np.exp(-q * 13) * np.minimum(1, q / .0015), .0008, .08)
def swn(d, f, a, bw=.6, s='sw', st=False):
    """Шум с плавающей полосой: f и a — точки (доля длины, частота Гц / сила)."""
    n = ns(d); u = np.linspace(0, 1, n); f = np.array(f, float); a = np.array(a, float); lf = np.interp(u, f[:, 0], np.log2(f[:, 1])); am = np.interp(u, a[:, 0], a[:, 1])
    p = fast(n + 2000); q = np.fft.rfftfreq(p, 1 / SR); lq = np.log2(np.maximum(q, 1)); c = np.arange(lf.min() - .8, lf.max() + .81, .5); g = seed(s); o = []
    for _ in range(2 if st else 1):
        F = np.fft.rfft(g.normal(size=p)); y = np.zeros(n)
        for m in c: y += np.fft.irfft(F * np.exp(-((lq - m) / .42) ** 2) * 2 ** (-m / 2 + 5), p)[:n] * np.exp(-((lf - m) / bw) ** 2)
        o.append(y * am)
    return np.stack(o, 1) if st else o[0]
def whoosh(d, lo=300, hi=2600, pk=.62, s='wh'): return fades(swn(d, [(0, lo), (pk, hi), (1, lo * 1.2)], [(0, 0), (pk * .55, .28), (pk, 1), (pk + (1 - pk) * .4, .35), (1, 0)], s=s), .01, .03)
def crackle(d, dens=90, s='cr', lo=1400, hi=7500, up=0.):
    n = ns(d); g = seed(s); u = np.linspace(0, 1, n); x = (g.random(n) < dens / SR * (1 + up * u)) * g.normal(size=n) * (.3 + g.random(n)); q = np.arange(int(.012 * SR)) / SR
    x = np.convolve(x, g.normal(size=len(q)) * np.exp(-q * 420))[:n]; return fades(filt(x, lo, hi), .004, .03)
def zap(d, f0=900, f1=180, s='zp'):
    n = ns(d); q = np.arange(n) / SR; ph = 2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-q * 9) + 40 * np.sin(2 * np.pi * 31 * q)) / SR
    return fades((np.sign(np.sin(ph)) * .3 + np.sin(2.01 * ph) * .4) * (np.exp(-q * 5 / d * .7) + 1.6 * np.exp(-q * 70)) * .6 + crackle(d, 500, s) / .25 * np.exp(-q * 4 / d) * .7, .001, .05)
def thunder(d=3.2, crack=1., s='th'):
    n = ns(d); q = np.arange(n) / SR; g = seed(s); z = g.normal(size=(n, 2)); hit = np.exp(-q * 26)
    for k in range(5): a = g.uniform(.03, .34); hit = np.maximum(hit, (q > a) * np.exp(-np.maximum(0, q - a) * 22) * g.uniform(.25, .6))
    roll = np.interp(q, np.arange(0, d + .2, .16), np.abs(g.normal(size=len(np.arange(0, d + .2, .16)))) * .7 + .35)
    lo = filt(z, 38, 190); mid = filt(z, 150, 900); top = filt(z, 900, 9000); e = np.exp(-q * 3.1 / d)
    x = lo / lo.std() * (roll * e * np.minimum(1, q / .02))[:, None] + mid / mid.std() * (roll * e ** 1.8 * .42 * np.minimum(1, q / .01))[:, None] + top / top.std() * (hit * crack)[:, None]
    return fades(x, .0008, .5)
def rocks(d=1.1, cnt=16, s='rk'):
    n = ns(d); x = np.zeros(n); g = seed(s)
    for _ in range(cnt):
        u = g.random() ** 1.7; i = int((.05 + .85 * u) * n); L = int(g.uniform(.02, .07) * SR); q = np.arange(L) / SR; f = g.uniform(160, 900)
        w = (np.sin(2 * np.pi * f * q) + g.normal(size=L) * .5) * np.exp(-q * g.uniform(50, 120)) * (1 - u) ** .8 * g.uniform(.3, 1); m = min(L, n - i); x[i:i + m] += w[:m]
    return fades(filt(x, 90, 4200), .002, .05)
def growl(d, f=62, s='gr', depth=.5):
    n = ns(d); q = np.arange(n) / SR; g = seed(s); u = q / d; fr = f * (1 + .28 * np.sin(np.pi * u)) * (1 + .03 * np.interp(q, np.arange(0, d + .1, .03), g.normal(size=len(np.arange(0, d + .1, .03)))))
    ph = 2 * np.pi * np.cumsum(fr) / SR; am = 1 - depth + depth * np.sin(2 * np.pi * np.cumsum(23 + 5 * np.sin(2 * np.pi * 1.7 * q)) / SR); z = filt(g.normal(size=n), 110, 800)
    x = np.tanh(2.6 * (np.sin(ph) + .7 * np.sin(2 * ph) + .5 * np.sin(3.01 * ph))) * am + z / z.std() * .55 * am; return fades(filt(x, 55, 1500) * np.minimum(1, q / .06) * np.minimum(1, (d - q) / (.3 * d)), .003, .03)
def comp(c, amt=.6):
    """Выровнять силу звука внутри (рёв звучит сразу в полную силу, а не нарастает)."""
    x = c[0]; m = x if x.ndim == 1 else x.mean(1); e = np.sqrt(filt(m ** 2, None, 14).clip(0) + 1e-9); e = np.maximum(e, .12 * e.max()); g = (e / e.max()) ** -amt; x = x * (g if x.ndim == 1 else g[:, None]); return (fades(x, .001, .12),) + c[1:]
def smash(d=.5, dec=11, lo=110, hi=1700, s='sm'):
    q = np.arange(ns(d)) / SR; z = filt(seed(s).normal(size=len(q)), lo, hi); return fades(np.tanh(z / z.std() * .8) * (np.exp(-q * dec) + .9 * np.exp(-q * 60)) * np.minimum(1, q / .001), .0006, .06)
def drum(lv=1., f=62, s='dr'):
    q = np.arange(int(.55 * SR)) / SR; ph = 2 * np.pi * np.cumsum(f + 58 * np.exp(-q * 30)) / SR; z = filt(seed(s).normal(size=len(q)), 120, 1500)
    return fades(np.tanh(1.8 * np.sin(ph) * np.exp(-q * 8)) + z / z.std() * .32 * np.exp(-q * 55) * np.minimum(1, q / .001) * lv, .0006, .08)
def heart(t, lv, k=1., gap=.27, deep=False):
    for i, (a, g) in enumerate(((0, 0), (gap / k, -4))):
        q = np.arange(int(.42 / k * SR)) / SR; f = (46 if deep else 54); ph = 2 * np.pi * np.cumsum(f + 46 * np.exp(-q * 26 * k)) / SR
        put('H', fades(np.tanh(2.2 * np.sin(ph) * np.exp(-q * 11 * k)), .002, .06), t + a, lv + g, 'сердце' if not i else 'сердце, второй удар')
    put('H', clip('HeartR_v2', .8 * k), t, lv - 6, 'сердце — верх')
def bird(t, f, lv, pan, k=3):
    for i in range(k):
        q = np.arange(int(.075 * SR)) / SR; u = q / .075; fr = f * (1 + .22 * np.sin(np.pi * u) - .25 * u + .05 * i)
        put('J', np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.sin(np.pi * u) ** 2, t + i * .105, lv - i, 'птица', pan)
def loop(name, a=.06, b=2.15, xf=.2, lo=None, hi=None):
    x, *_ = clip(name, a=a, b=b, lo=lo, hi=hi, out=.001); x = x.mean(1) if x.ndim == 2 else x; m = int(xf * SR); w = np.linspace(0, 1, m); y = x[:-m].copy(); y[:m] = y[:m] * w + x[-m:] * (1 - w); return y / np.sqrt((y ** 2).mean())
def beam(t0, t1, lv, what, sp=((0, 1.), (1, 1.)), am=((0, 1.), (1, 1.)), hi=None, low=.75, pan=0., bus='W', cut=.05):
    """Гул луча от t0 до t1: низкий Beam_v4 + светлый Beam_v2 (его же играет игра), петли без шва; sp — высота, am — сила."""
    n = int((t1 - t0) * SR); u = np.linspace(0, 1, n); s = np.interp(u, *np.array(sp, float).T) * (1 + .012 * np.sin(2 * np.pi * 6.1 * np.arange(n) / SR)); ph = np.cumsum(s); o = 0
    for nm, g in (('Beam_v4', low), ('Beam_v2', 1 - low * .55)):
        L = loop(nm, hi=hi); y = np.interp(ph % len(L), np.arange(len(L) + 1), np.append(L, L[0])); o = o + g * y; rel = USED[nm]
        LOG.append(dict(t=round(t0, 3), sound=nm, what=f'{what} (до {t1:.2f} с)', level_db=round(lv + 20 * np.log10(g), 1), speed=round(float(s.mean()), 2), source=rel[2], file=rel[1], bus=bus))
    o = o * np.interp(u, *np.array(am, float).T); put(bus, fades(o, .03, cut), t0, lv, what + ' — сумма петель', pan, ref=0.); LOG.pop()

def voice(d, f, amp, open_, s='howl', cents=9, gr=.0):
    """Вой: голос пса. f — точки (с, Гц) высоты, open_ — точки (с, 0…1) раскрытия пасти (у → о → а), gr — хрипотца."""
    n = ns(d); q = np.arange(n) / SR; g = seed(s); lf = muzyka.smooth(np.interp(q, *np.array([(a, np.log2(b)) for a, b in f], float).T), .05); o = np.clip(muzyka.smooth(np.interp(q, *np.array(open_, float).T), .05), 0, 1); A = muzyka.smooth(np.interp(q, *np.array(amp, float).T), .012); y = np.zeros((n, 2))
    for i, (oc, lv, pn) in enumerate(((0, 1., 0), (0, .55, -.5), (0, .55, .5), (-1, .7, 0))):   # пёс, два его отзвука, грудь октавой ниже
        fr = 2 ** (lf + oc + (g.normal() * cents if i else 0) / 1200 + .013 * np.sin(2 * np.pi * 5.4 * q + i) * np.clip((q - .35) / .4, 0, 1)); ph = g.random() + np.cumsum(fr) / SR; x = 0; md = float(np.median(fr))
        for k, w in (('ch_u', np.clip(1 - 2 * o, 0, 1)), ('ch_o', 1 - np.abs(2 * o - 1)), ('ch_a', np.clip(2 * o - 1, 0, 1))): x = x + muzyka.read(ph, muzyka.table(k, md)) * w
        th = (pn + 1) * np.pi / 4; y += np.stack([x * np.cos(th), x * np.sin(th)], 1) * lv
    z = filt(g.normal(size=n), 350, 1900); am = 1 - gr * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(27 + 4 * np.sin(2 * np.pi * 2.1 * q)) / SR)); y = y * am[:, None] + (z / z.std() * .16 * (.4 + o))[:, None]
    return fades(y * A[:, None], .003, .05)
def pebbles(d, cnt, s='pb', up=1.6):
    """Камешки отрываются от земли: сухие щелчки, всё чаще и выше."""
    n = ns(d); x = np.zeros((n, 2)); g = seed(s)
    for _ in range(cnt):
        u = g.random() ** .55; L = int(g.uniform(.012, .035) * SR); q = np.arange(L) / SR; f = g.uniform(500, 1300) * up ** u; w = np.sin(2 * np.pi * f * q) * np.exp(-q * 190) * np.minimum(1, q / .0008) * g.uniform(.25, 1) * (.4 + .6 * u); i = int(u * (n - L - 1)); th = g.uniform(.15, .85) * np.pi / 2; x[i:i + L] += np.stack([w * np.cos(th), w * np.sin(th)], 1)
    return x
def power(t0, t1, notes, kind, st, am, lv, what, pan=0., growl_=0., vib=(6.5, 0.), low=.35):
    """Тон силы: янтарный (reed, низкий, с рокотом) или голубой (glass, высокий, с дрожью); st — полутоны, am — дБ, точки в секундах показа."""
    n = ns(t1 - t0); q = np.arange(n) / SR; x = muzyka.ens(notes, t1 - t0, kind + ('' if kind != 'br' else '_d'), kind + ('' if kind != 'br' else '_b'), [(0, .3), (t1 - t0, .8)], [(0, 0), (.02, 1), (t1 - t0 - .02, 1), (t1 - t0, 0)], 4, 9, vib, zlib.crc32(what.encode()) % 9999, .5, .01, [(a - t0, b) for a, b in st])
    if growl_: x = x * (1 - growl_ * (.5 + .5 * np.sin(2 * np.pi * np.cumsum(24 + 5 * np.sin(2 * np.pi * 1.9 * q)) / SR)))[:, None]
    g = db(np.interp(q + t0, *np.array(am, float).T)); put('W', x * muzyka.smooth(g, .02)[:, None], t0, lv, what, pan, 0.)
def comet(t0, t1, f, tone, kind, pan, lv, what):
    """Комета: рёв воздуха и тон силы летят со своей стороны в середину и растут до самого столкновения."""
    n = ns(t1 - t0); u = np.linspace(0, 1, n); a = .12 + .88 * u ** 1.7; x = fades(swn(t1 - t0, f, [(0, .5), (.12, .8), (1, 1)], .75, what), .004, .012) * a; y = muzyka.ens(tone, t1 - t0, kind, kind.replace('_d', '_b'), [(0, .2), (t1 - t0, 1)], [(0, 0), (.02, 1), (t1 - t0 - .012, 1), (t1 - t0, 0)], 3, 8, (7, 10), len(what), .3, .005, [(0, 0), (t1 - t0, 7)]).mean(1) * a
    z = x / r50(x) + .8 * y / r50(y); th = (pan * (1 - u) + 1) * np.pi / 4; put('W', np.stack([z * np.cos(th), z * np.sin(th)], 1), t0, lv, what, ref=0.)

# ── шаги галопа ─────────────────────────────────────────────────────────────────────────────────
def footfalls():
    """Касания лап (секунды показа) из fight.js: gallop(t0,t1,T) и фазы лап; перевод времени — tempo.js. Нет node — по меткам."""
    try:
        f = open(os.path.join(HERE, 'fight.js'), encoding='utf-8').read(); ph = [float(v) for v in re.search(r'ph\s*=\s*\{\s*BL:\s*([\d.]+),\s*BR:\s*([\d.]+),\s*FL:\s*([\d.]+),\s*FR:\s*([\d.]+)\s*\}', f).groups()]
        g = [(float(a), float(b), float(c or .34)) for a, b, c in re.findall(r'(?m)^gallop\(([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)', f)][:2]; ss = [[c for p in ph for c in np.arange(a + p * k - k, b, k) if c >= a - .001 and c + .3 * k <= b + .02] for a, b, k in g]
        r = subprocess.run(['node', '--input-type=module', '-e', f"import {{Tof}} from '{HERE}/tempo.js';console.log(JSON.stringify([{json.dumps(ss)}.map(a=>a.map(Tof)),Tof(2.99)]))"], capture_output=True, text=True, timeout=15, check=True)
        a, chk = json.loads(r.stdout.strip().splitlines()[-1])
        if abs(chk - T('slam1')) > .02: raise ValueError(f'tempo.js не совпал с events.json ({chk:.3f} и {T("slam1"):.3f}) — пересобрать events.mjs')
        return [sorted(v) for v in a], 'fight.js + tempo.js'
    except Exception as e:
        print('шаги — по меткам, не по лапам:', str(e)[:160]); even = lambda a, b: sorted(x + o for x in np.arange(a, b, .7) for o in (0, .09, .32, .41) if x + o < b)
        return [even(T('gallop1_start') - .7, T('gallop1_end')), even(T('charge'), T('slide'))], 'по меткам'

def hit(t, lv, what, f0=100, f1=32, d=1.1, land='BossLandR_v4', lk=.85, metal=True, pan=0., dec=5.2):
    """Тяжёлый удар босса: щелчок-удар Kenney, низ, готовый удар, лязг, камни. Самое громкое место — в самый момент t."""
    put('W', boom(d, f0, f1, 15, dec, .9, 1400, s=what), t, lv, what + ': низкий удар', pan)
    put('W', smash(min(1., d), dec * 1.7, 120, 1700, what), t, lv - 2.5, what + ': плотная середина (слышно на телефоне)', pan); put('W', clip(land, lk), t, lv - 4, what + ': удар о землю', pan); put('W', clip('Land_v2', .72), t, lv - 4, what + ': удар, середина', pan); put('W', clip('kenney_16_land', .8), t, lv - 3, what + ': щелчок удара', pan)
    if metal: put('W', clip('kenney_13_throw', .72), t, lv - 9, what + ': лязг железа', pan + .15)
    put('W', rocks(1.2, 18, what), t + .03, lv - 13, what + ': камни', pan - .1)

def rage(bolt):
    """Вставка «ярость»: тишина → самая мощная молния → вой и сила пса → ветер → сила игрока → вдох перед прыжком."""
    t = T; h, z, w, wd, pu, st, lo, rn = map(t, 'rage_hush bolt2 rage_howl rage_wind power_up rage_stare power_low run2'.split()); L = z - h
    # тишина: низкий гул, дыхание, камешки
    q = np.arange(ns(L)) / SR; x = sum(np.sin(2 * np.pi * f * q + p) * a * (1 + .5 * np.sin(2 * np.pi * r * q)) for f, p, a, r in ((41.2, 0, 1, .9), (43.4, 1, .8, .7), (61.7, 2, .5, 1.3), (82.4, 0, .3, 1.1), (123.5, 1, .16, 1.7)))
    put('H', fades(x * (.35 + .65 * (q / L) ** 1.6), .12, .03), h, -29, 'тишина: низкий гул', 0, 0.)
    for o, d, f0, f1, lv, what in ((.02, .30, 420, 900, -34, 'пёс втягивает воздух'), (.32, .62, 900, 260, -29, 'пёс выдыхает пар')): put('H', fades(swn(d, [(0, f0), (1, f1)], [(0, 0), (.22 if f0 > f1 else .7, 1), (1, 0)], s=what, st=True), .03, .08), h + o, lv, what, 0, 0.)
    put('H', growl(.62, 44, 'brth', .75), h + .34, -31, 'пёс выдыхает: рокот в груди', 0, 0.); put('H', pebbles(L - .1, 46), h + .1, -33, 'камешки отрываются от земли', ref=0.); put('H', fades(swn(.30, [(0, 160), (1, 1300)], [(0, 0), (.6, .3), (1, 1)], s='suck', st=True), .04, .008), z - .05, -28, 'воздух втягивает перед молнией', 0, 'end'); put('H', crackle(.34, 260, 'pre', 1500, 5000, 6.), z - .4, -36, 'искры перед молнией', 0, 0.)
    # самая мощная молния боя: треск, разряды (сцена мигает раз в 0,095 с), раскат, глубокий бас
    m = np.arange(int(2.6 * SR)) / SR; ph = 2 * np.pi * np.cumsum(27 + 75 * np.exp(-m * 5)) / SR; y = np.tanh(2.6 * np.sin(ph) * np.exp(-m * 2.3)) + .3 * np.tanh(3 * np.sin(2 * ph)) * np.exp(-m * 3)
    put('W', fades(y, .001, .5), z, -8.5, 'МОЛНИЯ В ПСА: глубокий бас'); hit(z, -7.5, 'МОЛНИЯ В ПСА', 150, 32, 1.2, lk=.75, metal=False, dec=5.); bolt(z, -12, -.2, 'МОЛНИЯ В ПСА', 'b2'); bolt(z + .012, -15.5, .7, 'МОЛНИЯ В ПСА, вторая ветвь', 'b3'); put('W', smash(.42, 9, 300, 5200, 'krak'), z, -10.5, 'МОЛНИЯ В ПСА: треск')
    for i, (o, lv) in enumerate(((.095, -17), (.19, -15), (.475, -20), (.57, -23))): put('W', crackle(.10, 1300, f'rs{i}', 1200, 6500), z + o, lv - 2, 'разряды бегут по псу', .3 * (-1) ** i, 0.); put('W', smash(.14, 30, 200, 3000, f'rs{i}'), z + o, lv, 'разряды бегут по псу: хлопок', .3 * (-1) ** i)
    # вой: из груди вверх, держится на до — ми-бемоль, к взгляду на игрока опускается; потом эхо от стен
    d = st - w; D = d + .62; f = ((0, 131), (.10, 150), (.30, 247), (.42, 261.6), (d * .52, 262), (d * .66, 311), (d * .86, 311), (d + .08, 262), (d + .5, 175), (D, 156)); A = ((0, 0), (.02, .8), (.12, .72), (.32, 1), (d * .85, 1), (d + .1, .75), (d + .4, .2), (D, 0)); O = ((0, .1), (.25, .45), (d * .5, .55), (d * .75, .95), (d, .6), (d + .4, .1), (D, 0))
    x = voice(D, tuple((a, b * K4) for a, b in f), A, O, gr=.22); put('W', x, w, -11.5, 'ВОЙ', ref=0.); put('W', boom(.5, 130, 50, s='hw'), w, -9.5, 'вой: толчок груди'); put('W', smash(.25, 24, 150, 1900, 'hw'), w, -10.5, 'вой: выдох-толчок'); put('W', comp(clip('Roar_v2', .62, b=1.2, out=.5, hi=1800)), w, -19.5, 'вой: рык в груди', ref=.012); put('W', growl(d + .3, 66, 'hwl', .4), w, -22, 'вой: рокот', ref=0.); put('W', comp(clip('Roar_v1', .62, b=.35, out=.2)), w, -18, 'вой: начало', ref=.012)
    e = filt(x, 180, 1300)
    for i, (o, lv, pn) in enumerate(((.43, -21, -.8), (.80, -25, .8), (1.25, -30, -.5))): put('W', e.mean(1), w + o, lv, 'вой: эхо от стен трассы', pn, 0.)
    # гул силы пса растёт до ответа игрока
    power(z + .1, lo + .3, [32, 39, 44], 'br', ((0, 0), (wd, 0), (pu, 0), (lo + .3, -2)), ((z + .1, -9), (w, -6), (pu - .05, 0), (pu + .15, -8), (lo + .3, -26)), -19.5, 'сила пса: янтарный гул', -.1, .4)
    put('W', rocks(1.4, 34, 'lift'), z + .10, -19, 'камни взлетают', .1); put('W', clip('RumbleR_v4', .85, b=2.2, hi=280, out=.5), z + .1, -20, 'земля дрожит', 0, 0.)
    # кольцо ветра бежит на камеру и сносит игрока
    put('W', swn(1.7, [(0, 130), (.36, 900), (.6, 700), (1, 220)], [(0, 0), (.16, .25), (.355, 1), (.55, .7), (1, 0)], .8, 'ring1', True), wd, -18, 'кольцо ветра', 0, 'pk'); put('W', boom(.55, 105, 40, 18, 7, 1., 1100, s='wnd'), wd, -8, 'ветер ударил в игрока'); put('W', smash(.4, 14, 120, 1900, 'wnd'), wd, -8.5, 'ветер ударил в игрока: хлопок'); put('W', clip('Skid_v3', .55), wd + .06, -21, 'игрока сносит: юз', .25); put('W', clip('Throw_v1', .8), wd + .02, -20, 'игрока сносит', .2)
    # сила Ловибума: взмах вверх, звон кристалла, гул растёт, сердце
    put('W', whoosh(.5, 350, 2600, .8, 'pu'), pu - .02, -17, 'Ловибум вверх', .1, 'pk'); put('W', boom(.8, 170, 55, 16, 5, .6, 1800, s='pu'), pu, -9.5, 'сила игрока: вспышка'); put('W', smash(.35, 16, 250, 3600, 'pu'), pu, -11.5, 'сила игрока: хлопок'); put('W', clip('DingR_v3', .5 * K1), pu, -15, 'сила игрока: звон кристалла'); put('W', clip('Shimmer_v1', .7, hi=7000), pu + .02, -21, 'сила игрока: блеск'); put('W', zap(.45, 1300, 520, 'pu'), pu, -17, 'сила игрока: разряд', .1)
    put('W', growl(1.0, 50, 'stare', .65), st + .12, -21, 'пёс смотрит: низкий рык', -.3, 0.)
    beam(pu + .03, lo - .03, -20.5, 'сила игрока: гул Ловибума', ((0, .6), (.85, 1.3), (1, .9)), ((0, .4), (.8, 1.), (.93, .9), (1, .2)), low=.5, pan=.1); power(pu + .02, lo + .25, [59, 66, 71], 'glass', ((0, 0), (pu + .5, 0), (lo - .3, 2), (lo, 2), (lo + .25, -3)), ((pu, -10), (pu + .15, -4), (lo - .12, 0), (lo - .02, -9), (lo + .25, -26)), -20.5, 'сила игрока: голубой тон', .15, 0., (6.8, 18))
    put('W', fades(crackle(lo - pu, 45, 'parc', 1300, 5200, 3.), .01, .05), pu + .05, -25, 'искры вокруг игрока', .2, 0.); put('W', rocks(1.0, 20, 'pstn'), pu + .05, -23, 'трещины под игроком', .15)
    # вдох перед прыжком: шаг-упор, воздух втягивается, сердце чаще
    put('W', boom(.5, 105, 50, s='low'), lo, -11, 'игрок присел: упор'); put('W', clip('Land_v2', 1.), lo, -12, 'игрок присел: упор, земля'); put('W', smash(.2, 30, 150, 1800, 'low'), lo, -13, 'игрок присел: хруст'); put('H', fades(swn(rn - lo - .12, [(0, 280), (.8, 900), (1, 1500)], [(0, .1), (.55, .7), (.92, 1), (1, .1)], s='vdoh', st=True), .06, .05), lo + .1, -26, 'вдох перед прыжком', 0, 0.); put('W', growl(rn - lo + .1, 50, 'wait', .7), lo + .1, -25, 'пёс ждёт', -.35, 0.)
    for a, lv, k in ((pu + .40, -19, 1.), (pu + .86, -18, 1.05), (lo + .10, -16, 1.1), (lo + .48, -14.5, 1.2)): heart(a, lv, k)

# ── постановка ──────────────────────────────────────────────────────────────────────────────────
def score():
    e = {k: float(v['T']) for k, v in EV['events'].items()}; t = T
    # день, ветер, гром
    bird(.03, 3900, -35, -.5, 2); bird(max(.05, t('storm_start') - .06), 4400, -38, .5, 2)
    put('A', thunder(3.0, .0, 'far0'), t('storm_start') + .35, -27, 'далёкий гром', ref=0.); put('W', whoosh(max(.8, t('storm_full') - t('storm_start')) + .5, 180, 700, .72, 'gust'), t('storm_full') - .1, -26, 'порыв ветра', -.3, 'pk')
    def bolt(tt, lv, pan, w, s): put('W', thunder(3.0, 1.5, s) * np.array([1 - pan * .5, 1 + pan * .5]), tt, lv, w + ': треск и раскат', ref=0.); put('W', crackle(.22, 1500, s, 1500, 9000), tt, lv - 5, w + ': разряд', pan)
    bolt(t('bolt1'), -16.5, .1, 'молния 1', 'b1'); put('W', filt(growl(1.1, 58, 'g0'), 50, 700), t('bolt1') + .25, -26, 'пёс вдали рычит', .1)
    steps, how = footfalls(); a, b = steps[0][0], steps[0][-1]
    for i, s in enumerate(steps[0]):
        u = (s - a) / max(.1, b - a); put('W', boom(.34 + .2 * u, 88, 44, 22, 11, .8, 500 + 900 * u, s=f's{i}'), s, -31 + 16 * u ** 1.1, f'шаг пса ({how})', .12 * (-1) ** i)
        if u > .45: put('W', clip('kenney_16_land', .62), s, -36 + 16 * u, 'шаг пса: щелчок')
    # прыжок и удар
    put('W', clip('GrowlR_v3', .85), t('leap1') - .05, -19, 'пёс прыгает'); put('W', whoosh(t('slam1') - t('leap1'), 110, 900, .8, 'fly1'), t('slam1') - .16, -18, 'туша летит', .1, 'pk')
    put('W', clip('Throw_v1', .9), t('player_dive'), -22, 'игрок ныряет', -.3); hit(t('slam1'), -9, 'УДАР 1', 105, 32, 1.3, lk=.8, dec=4.)
    put('W', whoosh(.8, 350, 2200, .3, 'fl'), t('player_flung') + .08, -21, 'игрока подбросило', -.4, 'pk'); put('W', clip('Land_v2'), t('player_land1'), -20, 'игрок на колено', -.45)
    # рёв
    r0, r1 = t('roar1'), t('roar1_end'); d = r1 - r0
    put('W', fades(swn(max(.25, r0 - t('roar_inhale') + .02), [(0, 300), (1, 1500)], [(0, .1), (.8, 1), (1, .3)], s='inh'), .03, .05), t('roar_inhale'), -21, 'вдох пса', ref=0.)
    x = clip('Roar_v1', float(np.clip(1.40 / (d + .1), .55, 1.05)), b=1.52, out=.25); put('W', comp(x), r0, -16, 'РЁВ (растянут до конца)', ref=.012)
    put('W', comp(clip('Roar_v2', float(np.clip(1.28 / (d + .1), .5, .95)), b=1.45, out=.3)), r0, -18, 'РЁВ: низ', ref=.012); put('W', growl(d + .12, 74, 'roar', .35), r0, -20, 'РЁВ: гул в груди', ref=.01)
    put('W', boom(.7, 100, 40, s='rr'), r0, -15, 'РЁВ: толчок'); put('W', smash(.3, 22, 140, 2200, 'rr'), r0, -13, 'РЁВ: удар воздуха')
    # лапа
    put('W', clip('GrowlR_v2', .85), t('paw_windup'), -21, 'замах: рык', .2); put('W', whoosh(max(.3, t('paw_hit') - t('paw_windup')) + .22, 220, 2400, .74, 'paw'), t('paw_hit') - .05, -14, 'свист лапы', .15, 'pk')
    hit(t('paw_hit'), -12.5, 'лапа', 120, 42, .7, 'BossLandR_v3', 1., False, .1); put('W', whoosh(.75, 400, 2600, .35, 'sal'), t('paw_hit') + .3, -22, 'сальто', -.3, 'pk'); put('W', clip('Land_v2', .95), t('player_land2'), -21, 'приземление', -.35)
    put('W', growl(max(.3, t('slam2') - t('rear_up') + .05), 60, 'rear'), t('rear_up'), -20, 'встаёт на дыбы', ref=0.); put('W', whoosh(.5, 300, 1500, .5, 'roll'), t('player_roll') + .15, -25, 'перекат', -.4, 'pk')
    put('W', whoosh(.55, 160, 1300, .8, 'dn2'), t('slam2') - .07, -18, 'лапы падают', .1, 'pk'); hit(t('slam2'), -9.5, 'УДАР 2', 112, 36, 1.0, lk=.95)
    # луч 1
    put('W', zap(.35, 1100, 320, 'z1'), t('beam1'), -19, 'луч цепляет', -.1); put('W', smash(.16, 45, 300, 5000, 'b1'), t('beam1'), -17.5, 'луч цепляет: щелчок', -.1); beam(t('beam1'), t('beam1_snap'), -19.5, 'гул луча 1', ((0, .8), (.25, 1.), (.62, 1.05), (.66, .85), (1, 1.35)), ((0, .7), (.6, 1), (1, 1.5)))
    put('W', clip('YankR_v1', .85), t('beam1_yank'), -17, 'рывок', .1); put('W', clip('GrowlR_v3', .95, b=.8), t('beam1_yank') + .02, -17.5, 'пёс рвётся', .15)
    s = t('beam1_snap'); put('W', clip('SnapR_v1', .9), s, -17, 'луч лопнул'); put('W', clip('BeamSnap_v1', .85), s, -18, 'луч лопнул: разряд'); put('W', boom(.7, 150, 48, s='sn'), s, -15, 'луч лопнул: толчок'); put('W', smash(.3, 20, 160, 2600, 'snap'), s, -14, 'луч лопнул: хлопок')
    put('W', whoosh(max(.5, (t('player_land3') - s) * .8), 260, 1900, .3, 'bl'), s + .22, -21, 'игрок летит назад', -.3, 'pk')
    put('W', clip('Land_v2'), t('player_land3'), -18, 'приземление', -.25); put('W', clip('Skid_v3', .6), t('player_land3') + .02, -22, 'юз', -.25)
    put('W', growl(max(.4, t('charge') - t('stare') + .1), 52, 'st'), t('stare'), -23, 'переглядываются: рык', .1, 0.); heart(t('stare') + .12, -21)
    # галоп навстречу, скольжение
    put('W', clip('Roar_v2', .95, b=.9, out=.3), t('charge'), -17, 'пёс срывается', .1); a, b = t('charge'), t('slide')
    for i, s in enumerate(steps[1]):
        u = np.clip((s - a) / max(.1, b - a), 0, 1); put('W', boom(.42, 96, 46, 22, 10, .9, 1300, s=f'c{i}'), s, -19 + 4.5 * u, f'галоп ({how})', .1 * (-1) ** i); put('W', clip('kenney_16_land', .66), s, -23 + 4 * u, 'галоп: щелчок')
    for i, s in enumerate(np.arange(a + .25, b - .1, .21)): put('W', clip('kenney_16_land', 1.7, lo=300), s, -31, 'игрок бежит', -.3 + .1 * (i % 2))
    L = max(.8, t('beam2_end') - t('slide')); g = 1 - .45 * np.abs(filt(seed('grit').normal(size=ns(L)), 8, 45)) / .05
    put('W', fades(swn(L, [(0, 2300), (.25, 1500), (1, 480)], [(0, .5), (.08, 1), (.6, .55), (1, 0)], s='sld') * np.clip(g, .35, 1), .006, .1), t('slide'), -21, 'скольжение по земле', -.05, 0.); put('W', clip('Skid_v2', .55), t('slide'), -24, 'скольжение: песок')
    put('W', clip('RumbleR_v4', .8, b=2.4, hi=260, out=.6), (t('beam2') + t('beam2_end')) / 2, -17.5, 'брюхо над головой: гул', 0, .5 * min(L, 2.6), trim=min(L, 2.6) * .6)
    put('W', zap(.3, 700, 240, 'z2'), t('beam2'), -23, 'луч 2'); beam(t('beam2'), t('beam2_end'), -21, 'гул луча 2, глухой', ((0, .7), (.5, .78), (1, .66)), ((0, .7), (.5, 1), (1, .8)), hi=520, low=.95)
    # задняя лапа, падение
    put('W', zap(.35, 1200, 340, 'z3'), t('beam3'), -18, 'луч цепляет лапу', .1); put('W', smash(.16, 45, 300, 5000, 'b3'), t('beam3'), -16, 'луч цепляет лапу: щелчок', .1); beam(t('beam3'), t('crash') + .02, -19, 'гул луча 3', ((0, .85), (.4, 1.), (1, 1.4)), ((0, .8), (1, 1.4)), pan=.1); put('W', clip('Yank_v1', .8), t('stumble'), -16, 'рывок за лапу', .1)
    put('W', clip('ScratchR_v5', .6), t('stumble') + .05, -20, 'когти скребут', .15); put('W', clip('GrowlR_v1', 1.15), t('stumble') + .08, -17, 'пёс взвизгнул', .1); put('W', whoosh(.5, 140, 1000, .82, 'fall'), t('crash') - .05, -17, 'валится', .1, 'pk')
    hit(t('crash'), -6.5, 'ПАДЕНИЕ', 112, 27, 1.8, lk=.68, dec=3.2); put('W', clip('Land_v1', .7), t('crash'), -13, 'ПАДЕНИЕ: туша'); put('W', rocks(1.6, 30, 'crash2'), t('crash') + .12, -20, 'ПАДЕНИЕ: обломки', .2); put('W', clip('kenney_13_throw', .55), t('crash') + .19, -20, 'ПАДЕНИЕ: железо отскочило', .3)
    a, b = t('shake_off'), t('growl2'); n = max(3, int((b - a) / .105))
    for i in range(n): put('W', whoosh(.13, 350, 1700, .5, f'flap{i}'), a + .05 + (b - a - .08) * i / n, -23 - 5 * abs(i / n - .4), 'встряхивается: уши', .15 * (-1) ** i, 'pk')
    d = max(.6, t('rage_hush') - t('growl2') + .12); put('W', growl(d, 56, 'g2', .6), t('growl2'), -17, 'рычит', 0, 0.); put('W', clip('GrowlR_v3', float(np.clip(.95 / d, .7, 1.1))), t('growl2') + .02, -16.5, 'рычит: голос')
    rage(bolt)
    for i, s in enumerate(np.arange(t('run2') + .03, t('player_leap') - .05, .17)): put('W', clip('kenney_16_land', 1.7, lo=300), s, -27, 'игрок разбегается', -.3 + .1 * (i % 2))
    c = t('clash'); put('W', boom(.6, 100, 42, s='l2'), t('leap2'), -11.5, 'пёс отталкивается', -.15); put('W', smash(.3, 20, 120, 1500, 'l2'), t('leap2'), -12.5, 'пёс отталкивается: земля', -.15); put('W', clip('Roar_v1', .9, b=1.05, out=.25), t('leap2') + .03, -18, 'пёс летит с рыком', -.1)
    put('W', clip('Throw_v2', .9), t('player_leap'), -18, 'игрок прыгает', .3); put('W', boom(.4, 190, 70, 20, 9, .7, 2200, s='pl2'), t('player_leap'), -10.5, 'игрок прыгает: голубая вспышка', .25); put('W', smash(.25, 24, 220, 3000, 'pl2'), t('player_leap'), -11.5, 'игрок прыгает: хлопок', .25); put('W', zap(.35, 1100, 420, 'pl2'), t('player_leap'), -20, 'игрок прыгает: разряд', .3)
    comet(t('leap2') + .02, c - .012, [(0, 130), (1, 620)], [32, 39, 44], 'br_d', -.85, -14, 'янтарная комета'); comet(t('player_leap') + .01, c - .012, [(0, 600), (1, 2300)], [63, 68], 'glass', .85, -15.5, 'голубая комета')
    put('W', whoosh(max(.5, c - t('player_leap')), 200, 2800, .86, 'cl'), c - .05, -18, 'сближение', 0, 'pk')
    # столкновение и дуэль
    q = t('quiet'); hit(c, -7.5, 'СТОЛКНОВЕНИЕ', 130, 30, 1.5, lk=.85, dec=4.); bolt(c, -15, -.3, 'молния 3', 'b4'); put('W', zap(.5, 1500, 380, 'z4'), c, -16, 'три луча'); put('W', clip('SubBoom_v3', .8), c, -13, 'СТОЛКНОВЕНИЕ: земля проваливается', ref=0.); put('W', clip('Land_v1', .6), c, -13, 'СТОЛКНОВЕНИЕ: волна'); put('W', rocks(1.7, 40, 'glyby'), c + .06, -19, 'поднимаются глыбы', .15); put('W', clip('RumbleR_v4', .9, b=1.9, hi=300, out=.3), c + .05, -19, 'земля гудит', 0, 0.); put('W', filt(whoosh(1.5, 120, 900, .18, 'ring'), None, 1500), c + .12, -20, 'облака разлетаются кольцом', 0, 'pk')
    p1, p2 = (t('duel_push') - c) / (q - c), (t('duel_back') - c) / (q - c)
    beam(c + .02, q + .02, -21, 'гул трёх лучей', ((0, .9), (p1 * .9, 1.12), (p1 + .06, .92), (p2, 1.), (1, 1.75)), ((0, .45), (p1, .7), (p2, .85), (1, 1.5)), low=.7, cut=.03)
    d1, d2 = t('duel_push'), t('duel_back')   # спор двух тонов: пёс продавливает — янтарный громче и выше, голубой прогибается; игрок отжимает — наоборот
    power(c + .03, q, [32, 39, 44], 'br', ((c, 0), (d1 - .05, 0), (d1 + .15, 2), (d2 - .02, 3), (d2 + .1, 1), (q, 0)), ((c, -5), (d1 - .004, -6), (d1 + .03, 1), (d2 - .04, 2), (d2 + .06, -8), (q, -6)), -12, 'дуэль: янтарный тон пса', -.65, .45)
    power(c + .03, q, [63, 68, 75], 'glass', ((c, 0), (d1 - .05, 0), (d1 + .2, -2), (d2 - .03, -2), (d2 + .12, 3), (q, 5)), ((c, -5), (d1 - .004, -4), (d1 + .05, -11), (d2 - .04, -10), (d2 + .05, 1), (q, 2)), -12.5, 'дуэль: голубой тон игрока', .65, 0., (7.2, 22))
    put('W', fades(crackle(q - c, 160, 'arc', 1300, 8000, 7.) * np.linspace(.35, 1, ns(q - c)), .01, .03), c, -21, 'искры, гуще к концу', .2, 0.)
    put('W', clip('Riser_v3', float(np.clip(2.12 / (q - c), .7, 1.4)), b=2.14, out=.03), q, -17.5, 'нарастание: дробь', 0, 'end'); put('W', clip('M18_Riser_v10', float(np.clip(2.4 / (q - c), .7, 1.5)), out=.02), q, -20.5, 'нарастание: верх', 0, 'end')
    n = ns(q - c); u = np.linspace(0, 1, n); f = 65.4 * K4 * 2 ** (2.6 * u ** 1.5); ph = 2 * np.pi * np.cumsum(f) / SR; y = sum(np.sin(ph * k * r) / k for k in range(1, 9) for r in (1, 1.007)); put('W', fades(filt(y, 60, 2600) * u ** 1.4, .02, .03), q, -21, 'нарастание: тон вверх', 0, 'end')
    put('W', growl(max(.4, t('duel_back') - t('duel_push') + .1), 80, 'dp', .4), t('duel_push'), -16, 'пёс продавливает', -.25, 0.); put('W', boom(.5, 95, 40, s='dp'), t('duel_push'), -8, 'продавил: толчок', -.2); put('W', smash(.3, 20, 110, 1300, 'dp'), t('duel_push'), -8.5, 'продавил: удар', -.2); put('W', boom(.5, 150, 60, s='db'), t('duel_back'), -9.5, 'отжал: толчок', .2); put('W', smash(.3, 20, 180, 2600, 'db'), t('duel_back'), -11, 'отжал: удар', .2); put('W', zap(.4, 1500, 600, 'z5'), t('duel_back'), -15.5, 'луч сильнее', .25)
    # крупный план: сердце и дыхание
    i1 = t('ink1'); put('H', boom(.9, 70, 38, 6, 4, .1, 300, s='cut'), q, -20, 'всё оборвалось'); g = i1 - q
    for i, s in enumerate(np.arange(q + .30, i1 - .30, max(.62, min(.8, g / 2)))): heart(s, -18.5 + i, 1.)
    L = max(.5, g * .46)
    for i, (o, f0, f1, w) in enumerate(((.10, 420, 900, 'вдох пса, близко'), (.10 + g * .47, 800, 330, 'выдох пса, близко'))): put('H', fades(swn(L, [(0, f0), (1, f1)], [(0, 0), (.45, 1), (1, 0)], s=w), .05, .08), q + o, -30, w, .1, 0.)
    for o in (0, .11): put('H', clip('M10_Step_v6', .55, b=.12), t('blink') + o, -33, 'пёс моргает')
    # комикс: слоу-мо, под водой
    i2, ih, i3, ie, fl = t('ink2'), t('ink_hit'), t('ink3'), t('ink_end'), t('caught_flash')
    n = int((fl - i1 + .3) * SR); z = np.arange(n) / SR; y = sum(np.sin(2 * np.pi * f * z + p + .5 * np.sin(2 * np.pi * r * z)) * a for f, p, r, a in ((49 / K4 * K4 * K4, 0, .31, 1), (65.4 * K4, 1, .23, .8), (98.4 * K4, 2, .41, .5), (131.5 * K4, .4, .17, .28), (196.6 * K4, 1.4, .29, .14)))
    put('X', y * np.interp(z + i1, [i1, i1 + .3, ih - .12, ih, ie, fl - .05, fl], [0, 1, .85, .7, .9, 1.1, 0]), i1, -23, 'комикс: низкий гул под водой', 0, 0.)
    put('X', swn(fl - i1, [(0, 260), (.5, 380), (1, 300)], [(0, .2), (.1, 1), (.85, .8), (1, .1)], s='uw', st=True), i1, -33, 'комикс: толща воды', 0, 0.)
    d = max(.7, (ih - i1) * .8); m = np.arange(ns(d)) / SR; put('X', fades(np.sin(2 * np.pi * np.cumsum(44 + 150 * np.exp(-m * 3.2 / d)) / SR) * np.exp(-m * 2 / d), .003, .15), i1, -21, 'комикс: время проваливается')
    put('X', boom(.6, 120, 40, 9, 5, .8, 700, s='ink1'), i1, -14, 'комикс: удар смены кадра 1'); put('X', smash(.3, 16, 90, 800, 'ink1'), i1, -13, 'комикс: удар смены кадра 1, середина'); put('X', clip('kenney_16_land', .3, hi=700), i1 + .06, -26, 'комикс: растянутый удар, кадр 1'); put('X', filt(whoosh(max(.7, i2 - i1 + .1), 90, 520, .7, 'iw'), None, 700), i1 + (i2 - i1) * .72, -22, 'комикс: растянутый замах', -.2, 'pk')
    put('X', clip('BossLandR_v1', .6, hi=500), i2, -21, 'комикс: кадр 2'); put('X', clip('Shimmer_v1', .2, hi=900, b=.3, out=.2), i2, -31, 'комикс: белые лучи')
    gap = ih - i1
    for s in (i1 + .30 * gap / 1.55, i1 + 1.02 * gap / 1.55): heart(s, -19.5, .62, deep=True)
    put('X', swn(.55, [(0, 120), (1, 420)], [(0, 0), (.9, 1), (1, 0)], s='pre'), ih - .02, -21, 'комикс: втянуло перед ударом', 0, 'end')
    # самый глубокий и длинный удар
    m = np.arange(int(2.6 * SR)) / SR; ph = 2 * np.pi * np.cumsum(25.5 + 42 * np.exp(-m * 2.4)) / SR; y = np.tanh(2.4 * np.sin(ph) * np.exp(-m * 1.25)) + .35 * np.tanh(3 * np.sin(2 * ph)) * np.exp(-m * 2.2)
    put('X', fades(y, .0012, .5), ih, -9.5, 'УДАР комикса: самый низкий, длинный'); put('X', clip('BossLandR_v4', .42, hi=650), ih, -14, 'УДАР комикса: растянутый удар'); put('X', smash(.35, 14, 200, 4200, 'bam'), ih, -7.5, 'УДАР комикса: хлопок'); put('X', clip('kenney_16_land', .72, hi=1000), ih, -9.5, 'УДАР комикса: щелчок'); put('X', smash(.9, 6, 70, 700, 'inkhit'), ih, -10, 'УДАР комикса: плотная середина'); put('X', filt(thunder(3.2, .0, 'inkth'), None, 700), ih, -17, 'УДАР комикса: раскат', ref=0.); put('X', clip('SubBoom_v3', .6), ih + .02, -17, 'УДАР комикса: хвост', ref=0.)
    put('X', clip('Roar_v2', .42, b=1.3, hi=600, out=.6), i3 - .06, -21, 'комикс: пёс стонет, растянуто', .2, .05); put('X', filt(whoosh(max(.8, ie - i3), 100, 620, .35, 'fb'), None, 800), i3 + .25, -24, 'комикс: пса откидывает', .3, 'pk')
    for s in (ih + .95, ih + 1.95):
        if s < ie + .1: heart(s, -21.5, .62, deep=True)
    # обратное нарастание
    r = fl - .055; d = r - i3 - .15; put('X', fades(swn(d, [(0, 170), (.55, 420), (1, 5200)], [(0, 0), (.4, .06), (.7, .22), (.9, .62), (1, 1)], s='rev', st=True), .05, .012), r, -15.5, 'обратное нарастание: воздух', 0, 'end')
    put('X', clip('StingCaught_v1', .8 * K1, b=1.0, rev=True), r, -15.5, 'обратное нарастание: аккорд задом наперёд', 0, 'end'); put('X', clip('BossLandR_v4', .5, hi=900, rev=True), r, -15, 'обратное нарастание: удар задом наперёд', 0, 'end')
    put('X', clip('M18_Riser_v4', 1.05, a=.9, b=2.05, out=.015), r, -17.5, 'обратное нарастание: блеск', 0, 'end'); put('X', clip('PullR_v2', .62, b=.46, out=.015), r, -15, 'пса втягивает в Ловибум', 0, 'end')
    beam(ie, r, -20, 'гул лучей: втягивает', ((0, .55), (1, 1.7)), ((0, .15), (.5, .5), (1, 1.5)), low=.7, bus='X', cut=.012)
    # ПОЙМАН — самый громкий
    put('J', boom(2.0, 150, 30, 11, 3.0, 1.2, 2600, 2.2, s='caught'), fl, -5.5, 'ПОЙМАН: низкий удар'); put('J', smash(1.0, 4.5, 140, 3800, 'caught'), fl, -6.5, 'ПОЙМАН: плотная середина'); put('J', clip('PopR_v2', .85), fl, -8, 'ПОЙМАН: хлопок'); put('J', clip('kenney_16_land', .7), fl, -9, 'ПОЙМАН: щелчок удара')
    put('J', clip('Caught_v1', K1), fl, -8.5, 'ПОЙМАН: аккорд'); m = np.arange(int(2.4 * SR)) / SR; z = filt(seed('cym').normal(size=(len(m), 2)), 1500, 11000); put('J', fades(z * (np.exp(-m * 9) + .22 * np.exp(-m * 1.9))[:, None], .0008, .3), fl, -10, 'ПОЙМАН: вспышка-тарелка')
    put('J', clip('BeamSnap_v4', .9), fl, -11, 'ПОЙМАН: разряд'); w1, vic = t('wobble1'), t('victory')
    x = clip('StingCaught_v1', K1, b=max(.8, vic - fl + .15), out=.35); k = len(x[0]); g = np.interp(np.arange(k) / SR, [0, .9, w1 - fl - .2, 9], [1, .8, .2, .15]); put('J', (x[0] * (g[:, None] if x[0].ndim == 2 else g),) + x[1:], fl, -13.5, 'ПОЙМАН: вставка StingCaught (как в игре)', ref=.0)
    put('J', clip('Shimmer_v1', .8), t('victory'), -21, 'надпись CAUGHT!'); put('J', clip('DingR_v3', .75 * K1), t('victory'), -20, 'надпись CAUGHT!: звон')
    h = t('hero_land'); put('J', whoosh(.5, 250, 1500, .8, 'hl'), h - .05, -22, 'игрок падает', 0, 'pk'); put('J', boom(.7, 120, 42, s='hero'), h, -14, 'приземление героя'); put('J', clip('Land_v1', .95), h, -15, 'приземление героя: земля'); put('J', clip('kenney_16_land', .95), h, -15, 'приземление героя: щелчок'); put('J', rocks(.8, 10, 'hero'), h + .03, -25, 'приземление героя: камешки')
    for i, w in enumerate(('wobble1', 'wobble2', 'wobble3')): put('J', clip('WobbleR_v2', .94 + .06 * i), t(w), -17 + .5 * i, 'Ловибум дёргается', (-.15, .15, 0)[i]); put('J', boom(.2, 150, 80, 30, 18, .6, 1500, s=w), t(w), -21, 'Ловибум дёргается: стук')
    # победа: BossTaDaR (выбран в roblox_pick), тихая маримба в до мажоре, птицы, подброс
    put('J', clip('BossTaDaR_v4', K1, b=.62, lo=200, out=.2), vic, -60, 'джингл победы', ref=0.); put('J', smash(.35, 18, 180, 5000, 'vic'), vic, -12.5, 'победа: акцент'); put('J', boom(.5, 120, 60, s='vic'), vic, -13, 'победа: низ'); put('J', clip('ClickR_v4', 1.), vic, -19, 'щелчок замка')
    j = t('jump_cheer'); fc = t('final_cheer')
    def confetti(s, lv, n):
        g = seed(f'conf{n}')
        for i in range(n): put('J', clip('PopR_v2', float(g.uniform(1.25, 2.1)), b=.1), s + .05 + .55 * g.random() ** 1.5 * n / 9, lv - 8 * g.random(), 'конфетти', float(g.uniform(-.7, .7)))
    confetti(vic, -21, 9); put('J', clip('Shimmer_v3'), vic + .12, -25, 'солнце, блеск'); put('J', whoosh(.5, 350, 2000, .4, 'jc'), j + .1, -23, 'прыжок радости', 0, 'pk'); put('J', clip('Land_v2', 1.15), j + .38, -23, 'прыжок радости: касание')
    ts, tc = t('toss'), t('toss_catch'); put('J', clip('Throw_v3', .95), ts + .1, -19, 'подброс', 0, 'pk'); d = tc - ts
    for i in range(6): put('J', clip('DingR_v3', [.5, .5612, .63, .749, .841, 1][i] * K1, b=.3), ts + d * (.16 + .115 * i), -28 + i * .4, 'оборот в воздухе', -.4 + .16 * i)
    put('J', whoosh(.4, 1500, 500, .3, 'dwn'), tc - .15, -26, 'падает в руки', 0, 'pk'); put('J', clip('kenney_16_land', 1.15), tc, -16.5, 'поймал'); put('J', clip('LandR_v2', 1.), tc, -18, 'поймал: шлепок')
    y = t('eyes_in_ball'); put('J', clip('Shimmer_v3', .5, b=.8, out=.3), y, -27, 'глаза в кристалле'); put('J', clip('GrowlR_v2', 1.35, hi=900), y + .08, -24, 'пёс ворчит внутри'); jt = t('jolt'); put('J', clip('WobbleR_v2', .9), jt, -15.5, 'Ловибум дёрнулся в руках'); put('J', clip('GrowlR_v4', 1.5, hi=1100, b=.6), jt + .02, -21, 'пёс рявкнул внутри')
    put('J', clip('TaDaGoldR_v1', K1, b=.75, out=.15), fc, -16.5, 'финал: та-да', ref=0.); put('J', smash(.35, 16, 150, 5000, 'fin'), fc, -9.5, 'финал: акцент'); put('J', boom(.5, 120, 45, s='fin'), fc, -10.5, 'финал: низ'); confetti(fc, -20, 9); put('J', whoosh(.4, 400, 2200, .4, 'fc'), fc + .08, -24, 'победная поза', 0, 'pk')
    g = seed('birds'); [bird(s, float(g.uniform(3300, 4700)), -35, float(g.uniform(-.8, .8)), int(g.integers(2, 5))) for s in np.arange(vic + 1.1, DUR - .5, .85)]
    # малые молнии сцены — дальние раскаты: свет сразу, звук чуть позже, и тем тише и глуше, чем дальше
    for i, f in enumerate(EV['flashes']):
        dl = .14 + .10 * (i % 3); pn = float(np.clip(f['x'] / 45, -.8, .8)); lv = -25.5 + 6 * f['p']; put('A', filt(thunder(2.9, .5, f'fl{i}'), None, 2600 if f['p'] > .3 else 1500) * np.array([1 - max(0, pn), 1 + min(0, pn)]), f['T'] + dl, lv, 'дальний раскат малой молнии', ref=0.)
        put('A', filt(crackle(.16, 900, f'fc{i}', 900, 4200), None, 3000), f['T'] + .02, lv - 9, 'треск малой молнии', pn, 0.)
    return e

def ambience():
    """Подложка грозы на всю длину: дождь, ветер, далёкий гром, низкий тревожный тон. После победы — дневной ветерок."""
    t = T; ss, sf, q, i1, ie, fl, v = map(t, ('storm_start', 'storm_full', 'quiet', 'ink1', 'ink_end', 'caught_flash', 'victory')); g = seed('amb'); u = lambda *p: lin(p)
    wt = [(0, 330)] + [(x, float(g.uniform(230, 620))) for x in np.arange(.5, DUR + 3, .8)]; d = M / SR
    wind = swn(d, [(a / d, f) for a, f in wt if a <= d], [(a / d, float(g.uniform(.55, 1))) for a in np.arange(0, d + .5, .55)], .55, 'wind', True); wind /= wind.std()
    z = g.normal(size=(M, 2)); rain = filt(z, 1300, 8500); rain /= rain.std(); dr = (g.random((M, 2)) < 420 / SR) * g.exponential(1, (M, 2)); k = np.arange(260) / SR; ker = np.sin(2 * np.pi * 2600 * k) * np.exp(-k * 900)
    p = fast(M + 400); dr = np.fft.irfft(np.fft.rfft(dr, p, axis=0) * np.fft.rfft(ker, p)[:, None], p, axis=0)[:M]; dr /= dr.std(); rain = .75 * rain + .6 * dr
    x = np.arange(M) / SR; tone = sum(np.sin(2 * np.pi * f * x + a) * w * (1 + .35 * np.sin(2 * np.pi * r * x + a)) for f, a, w, r in ((65.4 * K4, 0, 1, .21), (69.3 * K4, 1, .45, .33), (98.1 * K4, 2, .5, .27), (131 * K4, 3, .22, .19)))
    tone = np.tanh(tone) / np.tanh(tone).std(); off = -90
    B['A'] += wind * db(u((0, -36), (ss, -35), (sf, -27), (t('clash'), -26), (fl, -30), (v, -31), (v + 1.4, -38), (d, -38)))[:, None]
    B['A'] += rain * db(u((0, off), (ss + .2, -60), (sf - .1, -36), (sf + .3, -32), (t('clash'), -30.5), (fl, -33), (v - .2, -34), (v + 1.2, -62), (v + 2, off)))[:, None]
    B['A'] += tone[:, None] * db(u((0, off), (ss, -62), (sf, -33), (t('stare'), -31), (t('clash'), -30), (q, -28), (q + .2, -34), (i1, -32), (fl - .1, -32), (fl, -45), (v, -60), (v + .5, off)))[:, None]
    for i, (a, l) in enumerate(((sf + .1, -29), (t('paw_windup'), -29), (t('beam1_snap') + .35, -28), (t('beam2_end'), -29), (t('hero_land') + .2, -30))): put('A', thunder(3.4, 0., f'far{i + 1}'), a, l, 'далёкий гром', ref=0.)
    h, z2 = t('rage_hush'), t('bolt2'); hush = [(0, 0), (h - .1, 0), (h + .3, -15), (z2 - .02, -17), (z2 + .02, 0), (d, 0)]; B['A'] = under(B['A'], [(0, 16000), (h - .1, 16000), (h + .3, 900), (z2 - .02, 700), (z2 + .02, 16000), (d, 16000)]) * db(u(*hush))[:, None]
    LOG.append(dict(t=0., sound='синтез', what='ветер, вся дорожка', level_db=-27., speed=1., source=SYN, file='zvuk.py', bus='A')); LOG.append(dict(t=round(ss, 3), sound='синтез', what=f'дождь (до {v + 1.2:.1f} с)', level_db=-32., speed=1., source=SYN, file='zvuk.py', bus='A')); LOG.append(dict(t=round(ss, 3), sound='синтез', what=f'низкий тревожный тон (до {v:.1f} с)', level_db=-31., speed=1., source=SYN, file='zvuk.py', bus='A'))

def verb(x, rt, lo, hi, wet, s):
    n = int(rt * 1.1 * SR); q = np.arange(n) / SR; ir = seed(s).normal(size=(n, 2)) * np.exp(-6.9 * q / rt)[:, None] * np.minimum(1, q / .03)[:, None]
    for a, g in ((.09, 9), (.17, 6), (.27, 4)): i = int(a * SR); ir[i] += g; ir[i + 37, 1] += g * .7
    ir = filt(ir, lo, hi); ir /= np.sqrt((ir ** 2).sum(0)); p = fast(M + n); return np.fft.irfft(np.fft.rfft(x, p, axis=0) * np.fft.rfft(ir, p, axis=0), p, axis=0)[:M] * db(wet)

def under(x, points):
    """Плавный «уход под воду»: полоса сверху по точкам (время, Гц); переход — между копиями с одной фазой, без щелчков."""
    st = [380, 760, 1500, 3200, 7000]; F = np.fft.rfft(x, fast(M + 4000), axis=0); p = fast(M + 4000); q = np.fft.rfftfreq(p, 1 / SR); pos = np.interp(lin([(a, np.log2(f)) for a, f in points]), np.log2(st + [16000]), np.arange(6)); o = np.zeros_like(x)
    for i, h in enumerate(st + [None]):
        w = np.maximum(0, 1 - np.abs(pos - i))
        if w.max() > 0: o += (x if h is None else np.fft.irfft(F * mask(q, None, h)[:, None], p, axis=0)[:M]) * w[:, None]
    return o

def over(x, u=4):
    n = len(x); p = fast(n + 500); return np.abs(np.fft.irfft(np.fft.rfft(x, p, axis=0), p * u, axis=0)[:n * u] * u).max(1)
def limiter(x, ceil):
    C = 10 ** (3 / 20); x = C * np.tanh(x / C); k = 32; n = len(x) // k; a = over(x)[:n * k * 4].reshape(n, k * 4).max(1); c = 10 ** (ceil / 20); r = 7; p = np.pad(a, r, mode='edge'); mx = np.max([p[i:i + n] for i in range(2 * r + 1)], 0); need = np.minimum(1, c / np.maximum(mx, 1e-9)); g = need.copy(); rel = 1 - np.exp(-k / SR / .09); cur = 1.
    for i in range(n): cur = need[i] if need[i] < cur else cur + (min(need[i], 1) - cur) * rel; g[i] = cur
    w = np.hanning(2 * r + 1); w /= w.sum(); g = np.convolve(np.pad(g, r, mode='edge'), w, 'valid'); g = np.interp(np.arange(len(x)), np.arange(n) * k + k / 2, g); y = x * g[:, None]; m = over(y).max()
    return y * min(1, c / m), g

def build():
    t = T; score(); ambience(); q, i1, ih, ie, fl, v = map(t, ('quiet', 'ink1', 'ink_hit', 'ink_end', 'caught_flash', 'victory')); big = ('slam1', 'paw_hit', 'slam2', 'beam1_snap', 'crash', 'bolt2', 'clash')
    W = B['W'] + verb(B['W'], 1.6, 130, 5200, -10.5, 'ir1'); X = B['X'] + verb(B['X'], 2.8, 60, 900, -10, 'ir2'); J = B['J'] + verb(B['J'], 1.3, 160, 7000, -13, 'ir3'); H = B['H'] + verb(B['H'], 1.8, 60, 900, -14, 'ir4'); bed = B['A']; S = (B['S'] + verb(B['S'], 2.0, 160, 5200, -12, 'ir5')) * db(-2.5); P = (B['P'] + verb(B['P'], 1.6, 90, 3800, -13, 'ir6')) * db(0); O = (B['O'] + verb(B['O'], 1.2, 200, 5200, -17, 'ir7')) * db(6.5)
    # гроза и барабан приседают под большие удары; перед ударом — короткий вдох
    x = np.arange(M) / SR; dk = np.zeros(M); hl = t('hero_land'); J *= db(lin([(0, 0), (hl + .15, 0), (t('wobble1') - .05, -9), (t('wobble1'), -5), (t('wobble3'), -2), (v - .01, -2), (v, 0), (DUR + 3, 0)]))[:, None]
    for n, d in [(b, 8) for b in big] + [('roar1', 5), ('caught_flash', 10)]: dk = np.maximum(dk, d * np.exp(-np.maximum(0, x - t(n)) / .3) * (x >= t(n) - .03) * np.clip((x - t(n) + .03) / .03, 0, 1))
    def dip(ts, w, d):
        g = np.zeros(M)
        for s in ts: g = np.maximum(g, d * np.clip((x - s + w + .03) / .03, 0, 1) * np.clip((s - .001 - x) / .004, 0, 1))
        return db(-g)[:, None]
    pre = dip([t(b) for b in ('slam1', 'slam2', 'crash')], .05, 8) * dip([t(b) for b in ('bolt2', 'clash')], .06, 16) * dip([t(b) for b in ('rage_wind', 'power_up', 'power_low', 'duel_push', 'duel_back')], .035, 5)
    cut = [(0, 16000), (q, 16000), (q + .12, 2200), (i1, 2200), (i1 + .10, 400), (ie - .1, 400), (ie + (fl - ie) * .55, 1500), (fl - .02, 7000), (fl, 16000), (DUR + 3, 16000)]
    z2, hw, lo, c = map(t, ('bolt2', 'rage_howl', 'power_low', 'clash')); W *= db(lin([(0, 0), (z2, 0), (z2 + .1, -1.5), (hw, -5.5), (lo - .1, -5.5), (lo, -2), (c - .1, -2), (c, .5), (c + .3, -2.5), (c + .6, -4.5), (q, -3), (DUR + 3, 0)]))[:, None]   # длинная сила — под ударами, а не вровень
    W = under(W * pre, cut) * db(lin([(0, 0), (q, 0), (q + .16, -13), (i1, -15), (i1 + .1, -13), (ie, -12), (fl - .1, -8), (fl, -4), (DUR + 3, 0)]))[:, None]
    bed = under(bed * pre * db(-dk)[:, None], cut) * db(lin([(0, 0), (q, 0), (q + .2, -7), (i1, -7), (i1 + .1, 0), (ie, 0), (fl, 0), (DUR + 3, 0)]))[:, None]
    X = X * dip([ih], .045, 12) * dip([fl], .035, 9); X *= db(lin([(0, 0), (i1, -1), (i1 + .25, -4), (ih - .01, -4), (ih, -1), (ih + .35, -1.5), (ih + .9, -4.5), (t('ink3') + .3, -8), (ie, -6), (fl, -3.5), (fl + .06, -14), (fl + .5, -40), (DUR + 3, -60)]))[:, None]; H = H * db(lin([(0, 0), (i1, 0), (i1 + .05, -3), (ih, -3), (ih + .1, -5), (fl - .3, -5), (fl, -30), (DUR + 3, -60)]))[:, None]
    # музыка: приседает под удары, рёв и вой; в ярости обрывается; в комиксе уходит под воду и поднимается к поимке
    h, z2, r0, r1, hw, st = map(t, ('rage_hush', 'bolt2', 'roar1', 'roar1_end', 'rage_howl', 'rage_stare')); D3 = DUR + 3
    au = db(lin([(0, 0), (r0 - .02, 0), (r0 + .06, -4.5), (r1 - .3, -4.5), (r1 + .1, 0), (h, 0), (h + .3, -45), (z2 - .01, -50), (z2, 0), (hw, 0), (hw + .15, -2.5), (st - .2, -2), (st, 0), (q, 0), (q + .16, -34), (i1 - .01, -44), (i1, -3), (ih - .02, -1), (ih, 0), (ih + .5, -2.5), (ie, -2), (fl - .05, 0), (fl, 0), (fl + .8, 0), (t('hero_land') + .1, -3), (t('wobble1') - .06, -13), (t('wobble1'), -7), (t('wobble2'), -5), (t('wobble3'), -2.5), (v, 0), (D3, 0)]))[:, None]
    wet = lambda a, b: [(0, 16000), (q, 16000), (q + .1, 1500), (i1 - .02, 700), (i1, a), (ih - .02, a * 1.15), (ih, b), (ih + .5, b * .6), (ih + 1., a), (ie, a), (ie + (fl - ie) * .6, 2600), (fl - .02, 9000), (fl, 16000), (D3, 16000)]
    S *= db(lin([(0, 0), (t('slam1'), 0), (t('slam1') + .6, -3), (z2 - .1, -3), (z2, 0), (D3, 0)]))[:, None]; S, O = (under(v * db(-dk * .45)[:, None], wet(620, 1500)) * au * pre * dip([ih], .05, 8) * dip([fl], .04, 12) for v in (S, O)); P = under(P * db(-dk * .2)[:, None], wet(420, 1300)) * au * pre * dip([ih], .05, 8) * dip([fl], .04, 12)
    TR = np.load(os.path.join(HERE_OUT, 'music.npy')).astype(float)[:M]; TR = np.pad(TR, ((0, M - len(TR)), (0, 0)))
    ta = db(lin([(0, -2.), (4.5, -1.), (6.2, 0), (r0, 0), (r0 + .08, -3), (r1 - .2, -3), (r1 + .1, 0), (h, 0), (z2 - .95, -5), (z2 - .4, -2.5), (z2 - .03, -.5), (z2, 1.2), (hw, 1.), (hw + .15, -.3), (st - .2, 0.), (st, 1.2), (q, 1.2), (i1, 0), (ih - .01, 0), (ih, .5), (ih + .3, 1.8), (fl, 1.2), (fl + .02, 0), (v - .01, 0), (v, 1.), (D3, 1.)]))[:, None]
    TR = TR * db(TRACK) * ta * db(-dk * .5)[:, None] * dip([t(b) for b in ('slam1', 'slam2', 'crash')], .05, 5) * dip([z2, c], .06, 9) * dip([ih], .05, 6) * dip([fl], .045, 14)
    parts = dict(W=W, bed=bed, X=X, H=H, J=J, TR=TR); mix = sum(parts.values())[:N] * db(MASTER)
    if '--stems' in sys.argv: np.savez(os.path.join(HERE_OUT, '_stems.npz'), **{n: (v[:N] * db(MASTER)).astype(np.float32) for n, v in parts.items()})
    mix = filt(mix, 24, None); mix, g = limiter(mix, CEIL); k = int(.14 * SR); mix[-k:] *= (.5 + .5 * np.cos(np.pi * np.arange(k) / k) * .97 + .015)[:, None]
    i16 = np.clip(np.round(mix * 32767 + seed('dith').random((N, 2)) - seed('dith2').random((N, 2))), -32768, 32767).astype('<i2')
    w = wave.open(os.path.join(HERE_OUT, 'snd.wav'), 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(i16.tobytes()); w.close()
    LOG.sort(key=lambda r: r['t']); src = {}
    for r in LOG:
        s = src.setdefault(r['sound'], dict(source=r['source'], file=r['file'], ok_to_upload=True, used_at=[])); s['used_at'].append(r['t'])
    json.dump(dict(duration=DUR, note='t — момент удара (или конца, если звук подводит к событию), start — начало звука; громкость — дБ в самом громком окне 50 мс до общего ограничителя; bus: W мир, X комикс, H сердце, J победа, A гроза, S музыка (долгий тон), O музыка (короткие смычки), P музыка (ударные)', sources=src, cues=LOG), open(os.path.join(HERE_OUT, 'zvuk_spisok.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for n in ('slam1', 'crash', 'bolt2', 'clash', 'ink_hit', 'caught_flash', 'victory', 'final_cheer'): i = int(t(n) * SR); print(f'ограничитель на {n}: {20 * np.log10(g[max(0, i - 200):i + 8000].min()):.1f} дБ', end='; ')
    print()

# ── проверка числами ────────────────────────────────────────────────────────────────────────────
HITS = 'bolt1 slam1 player_land1 roar1 paw_hit player_land2 slam2 beam1 beam1_snap player_land3 beam3 crash bolt2 rage_howl rage_wind power_up power_low leap2 player_leap clash duel_push duel_back ink1 ink_hit caught_flash hero_land wobble1 wobble2 wobble3 victory toss_catch jolt final_cheer'.split()
def kweight(x):
    f = fast(len(x) + 2000); z = np.exp(-2j * np.pi * np.fft.rfftfreq(f, 1 / SR) / SR); a = np.array
    h = (1.53084 - 2.65097 * z + 1.16909 * z ** 2) / (1 - 1.66364 * z + .71259 * z ** 2) * (1 - 2 * z + z ** 2) / (1 - 1.98917 * z + .98920 * z ** 2); return np.fft.irfft(np.fft.rfft(x, f, axis=0) * h[:, None], f, axis=0)[:len(x)]
def check():
    t = T; w = wave.open(os.path.join(HERE_OUT, 'snd.wav')); n = w.getnframes(); x = np.frombuffer(w.readframes(n), '<i2').reshape(-1, w.getnchannels()) / 32768.; bad = []; k = kweight(x); L = lambda v: 10 * np.log10(np.maximum(v, 1e-12))
    c = np.concatenate([[0], np.cumsum((k ** 2).sum(1))]); h = 441; mom = lambda a, b: max(-.691 + L((c[min(n, i + 17640)] - c[i]) / 17640) for i in range(max(0, int(a * SR)), max(1, min(n - 17640, int(b * SR))) + 1, h))
    pk = 20 * np.log10(np.abs(x).max()); tp = 20 * np.log10(over(x).max())
    print(f'длина {n / SR:.3f} (надо {DUR:.3f}); пик {pk:.2f} dBFS, истинный пик ×4 {tp:.2f} dBTP')
    if abs(n / SR - DUR) > .01: bad.append('длина не равна duration')
    if pk > -1.5: bad.append('пик выше −1.5')
    # удар: наибольшая сила (окно 10 мс, вес уха) рядом с меткой и момент самого резкого роста
    s = np.concatenate([[0], np.cumsum((k ** 2).sum(1))]); hop = 88; i = np.arange(0, n - 441, hop); e = (s[i + 441] - s[i]) / 441; tm = (i + 220) / SR; ed = L(e); pr = []
    for m in HITS:
        a = t(m); wn = min([.12] + [abs(t(o) - a) - .03 for o in HITS if o != m]); q = (tm > a - wn) & (tm < min(a + wn, DUR)); j = np.flatnonzero(q); p = tm[j[np.argmax(e[j])]] - a; j2 = j[(j > 5)]; r = tm[j2[np.argmax(ed[j2] - ed[j2 - 5])]] - .005 - a; rise = (ed[j2] - ed[j2 - 5]).max(); ok = abs(p) <= .03 and abs(r) <= .03
        pr.append((m, a, p * 1000, r * 1000, rise, mom(a - .02, a + .06), ok))
        if not ok: bad.append(f'{m}: пик {p * 1000:+.0f} мс, рост {r * 1000:+.0f} мс')
    print('событие        T       пик,мс рост,мс  скачок,дБ  громкость 0.4 с, LUFS'); [print(f'{m:14s}{a:7.3f} {p:+7.0f} {r:+7.0f} {ri:8.1f} {l:10.1f} {"" if ok else "  <<<"}') for m, a, p, r, ri, l, ok in pr]
    fl = t('caught_flash'); top = mom(fl - .1, fl + .2); rest = max((mom(a, a + .5), a) for a in np.arange(0, DUR - .5, .5) if a + .9 < fl or a > fl + .45); print(f'ПОЙМАН {top:.1f} LUFS; громче всего вне его: {rest[0]:.1f} на {rest[1]:.1f}–{rest[1] + .9:.1f} с')
    if top < rest[0] + 1: bad.append('ПОЙМАН не самый громкий')
    def integ(a, b): v = np.array([(c[min(n, i + 17640)] - c[i]) / 17640 for i in range(int(a * SR), int(b * SR) - 17640, 4410)]); v = v[L(v) > -60]; return -.691 + L(v[v > v.mean() / 10].mean())
    sec = dict(день_и_гроза=(0, t('slam1')), бой=(t('slam1'), t('rage_hush')), тишина_ярости=(t('rage_hush') + .1, t('bolt2') - .06), сила_пса=(t('bolt2'), t('power_up')), сила_игрока=(t('power_up'), t('power_low')), присел=(t('power_low') + .1, t('run2')), кометы=(t('run2'), t('clash')), дуэль=(t('clash'), t('quiet')), крупно=(t('quiet') + .15, t('ink1')), комикс_до_удара=(t('ink1') + .05, t('ink_hit') - .05), комикс_удар=(t('ink_hit'), t('ink_hit') + .5), комикс_после=(t('ink_hit') + .6, t('ink_end')), нарастание=(t('ink_end'), fl - .03), поймал=(fl, t('hero_land')), покачивания=(t('wobble1') - .3, t('victory')), победа=(t('victory'), DUR)); I = {a: integ(*b) for a, b in sec.items()}; print('средняя громкость, LUFS:', ' | '.join(f'{a} {b:.1f}' for a, b in I.items()), f'| вся {integ(0, DUR):.1f}')
    if max(I['комикс_до_удара'], I['комикс_после']) > I['бой'] - 3: bad.append('комикс не тише боя на 3 дБ')
    if I['тишина_ярости'] > min(I['бой'], I['сила_пса']) - 12: bad.append('тишина ярости не тише соседей на 12 дБ')
    if I['крупно'] > I['дуэль'] - 12: bad.append('тишина нос к носу не тише дуэли на 12 дБ')
    wb = [mom(t(f'wobble{i}') - .02, t(f'wobble{i}') + .06) for i in (1, 2, 3)]; print('покачивания, LUFS:', ' '.join(f'{v:.1f}' for v in wb))
    if not wb[0] < wb[1] < wb[2]: bad.append('покачивания не нарастают')
    if abs(integ(0, DUR) + 16) > .7: bad.append(f'громкость {integ(0, DUR):.1f}, а не −16 LUFS')
    ph = kweight(filt(x, 260, None)); c = np.concatenate([[0], np.cumsum((ph ** 2).sum(1))]); print('на динамике телефона (выше 260 Гц), LUFS:', ' | '.join(f'{a} {integ(*b):.1f}' for a, b in sec.items()))
    # глубина и длина ударов
    def deep(a, m='x'): y = x[int(a * SR):int((a + .8) * SR)].mean(1); P = np.abs(np.fft.rfft(y * np.linspace(1, 0, len(y)))) ** 2; q = np.fft.rfftfreq(len(y), 1 / SR); return (P * q).sum() / P.sum(), P[(q > 150)].sum() / P.sum() * 100
    def tail(a): v = L((s[i + 441] - s[i]) / 441)[(tm > a) & (tm < a + 2.5)]; y = np.convolve(10 ** (v / 10), np.ones(20) / 20, 'valid'); y = 10 * np.log10(y); z = np.flatnonzero(y < y[:30].max() - 12); return z[0] * hop / SR if len(z) else 2.5
    print('удар: центр спектра Гц / доля выше 150 Гц / спад на 12 дБ, с:', ' | '.join(f'{m} {deep(t(m))[0]:.0f} / {deep(t(m))[1]:.0f}% / {tail(t(m)):.2f}' for m in ('slam1', 'slam2', 'crash', 'bolt2', 'clash', 'ink_hit', 'caught_flash')))
    # тишина и щелчки
    r = np.sqrt(np.array([(x[a:a + 2205] ** 2).mean() for a in range(0, n - 2205, 441)])); m = int(np.argmin(r[:-8])); print(f'самое тихое окно 50 мс: {20 * np.log10(r[m] + 1e-9):.1f} dBFS на {m * .01:.2f} с'); bad += ['тишина ниже −50 dBFS'] if 20 * np.log10(r[m] + 1e-9) < -50 else []
    z = np.flatnonzero((np.abs(x).max(1) < 2 / 32768)); 
    d = np.abs(np.diff(x, 2, axis=0)).max(1); b = len(d) // 64; dm = d[:b * 64].reshape(b, 64); mx = dm.max(1); med = np.array([np.median(mx[max(0, i - 24):i + 25]) for i in range(b)]); rat = mx / (med + 3e-4); ts = np.arange(b) * 64 / SR; cand = [(rat[j], ts[j]) for j in np.argsort(-rat)[:400] if rat[j] > 9]; near = [r['t'] for r in json.load(open(os.path.join(HERE_OUT, 'zvuk_spisok.json'), encoding='utf-8'))['cues']]
    un = sorted({round(float(tt), 2) for ra, tt in cand if min(abs(tt - y) for y in near) > .015}); print(f'резких скачков формы волны: {len(cand)}, из них не на начале звука: {len(un)} {un[:12]}'); print('скачок на первых/последних сэмплах:', np.abs(x[0]).max().round(4), np.abs(x[-1]).max().round(4))
    if un: bad.append(f'проверить щелчки: {un[:12]}')
    print('ИТОГ:', 'всё сошлось' if not bad else 'НЕ СОШЛОСЬ — ' + '; '.join(bad)); return bad

if __name__ == '__main__':
    if '--check' not in sys.argv: build()
    bad = check()
    if '--check' not in sys.argv and not bad: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(HERE_OUT, 'snd.wav'), '-c:a', 'libvorbis', '-b:a', '180k', os.path.join(HERE_OUT, 'fight_dog.ogg')], check=True)
