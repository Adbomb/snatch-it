# -*- coding: utf-8 -*-
"""Музыка боя с Junkyard Dog: свой синтез (струнные, медь, хор, литавры, тайко, колокольчики), без записей и чужих звуков.

Зависит от zvuk.py: получает его набор кирпичиков (z) и кладёт партии в шины S (долгий тон), O (короткие смычки) и P (ударные).
Тональность: до минор (бой) → ми-бемоль мажор (ответ игрока) → до мажор (поимка и победа; в нём же готовые вставки StingCaught, TaDaGold).
Сетка: между соседними событиями целое число шестнадцатых (seg), поэтому каждый удар сцены — сильная доля:
  драка ≈ 98 уд/мин, ярость и кометы ≈ 109, дуэль ≈ 123, победа 122. Внутри отрезка шаг ровный, между соседними разница не больше 5–8 %.
Главная тема («герой»): соль — до — ре — ми…; в ярости её начинает валторна, в комиксе вспоминают колокольчики, в победе она звучит целиком.
"""
import numpy as np

SR = 44100
NT = 2048
_tab, _note = {}, {}

def hz(m): return 440. * 2 ** ((np.asarray(m, float) - 69) / 12)

# ── волны ─────────────────────────────────────────────────────────────────────────────────────────
def spec(kind, f):
    """Сила гармоник тембра kind на частоте f: всё сводится к нулю к 6–7 кГц, поэтому без писка."""
    k = np.arange(1, min(NT // 2 - 1, int(7500 / f) + 1) + 1); q = k * f; g = lambda c, w, a: a * np.exp(-((q - c) / w) ** 2)
    soft = lambda c: 1 / (1 + (q / c) ** 4)
    if kind == 'str_d': a = k ** -1.15 * (1 + g(260, 120, .5) + g(520, 180, .5)) * soft(1100)
    elif kind == 'str_b': a = k ** -.95 * (1 + g(260, 120, .4) + g(520, 180, .6) + g(1200, 400, .5)) * soft(3000)
    elif kind == 'br_d': a = k ** -1.3 * (1 + g(480, 240, .8)) * soft(700)
    elif kind == 'br_b': a = k ** -.72 * (1 + g(480, 240, .5) + g(1250, 500, .7)) * soft(2700)
    elif kind == 'ch_u': a = k ** -.8 * (g(330, 130, 1) + g(720, 160, .22) + g(2500, 300, .025) + .03) * soft(3200) + (k == 1) * .35
    elif kind == 'ch_o': a = k ** -.7 * (g(450, 150, 1) + g(830, 170, .5) + g(2600, 300, .05) + .03) * soft(3600) + (k == 1) * .3
    elif kind == 'ch_a': a = k ** -.6 * (g(710, 190, 1) + g(1120, 210, .62) + g(2650, 350, .13) + .05) * soft(4200) + (k == 1) * .3
    elif kind == 'glass': a = np.where(k <= 5, np.array([1, .34, .16, .07, .04] + [0] * len(k))[:len(k)], 0) * soft(4500)
    elif kind == 'reed': a = k ** -.9 * (1 + g(300, 160, .6) + g(900, 300, .5)) * soft(1500)
    return a
def table(kind, f):
    """Одна волна в таблице; у хора фазы гармоник случайные (много голосов — нет острых пиков)."""
    key = (kind, int(round(12 * np.log2(f))))
    if key not in _tab:
        a = spec(kind, f); F = np.zeros(NT // 2 + 1, complex); g = np.random.default_rng(key[1] + len(kind))
        F[1:len(a) + 1] = a * np.exp(1j * (g.uniform(0, 2 * np.pi, len(a)) if kind[:2] == 'ch' else np.full(len(a), -np.pi / 2)))
        t = np.fft.irfft(F, NT) * NT; _tab[key] = np.append(t, t[0]) / np.sqrt((t ** 2).mean())
    return _tab[key]
def read(ph, tb):
    p = (ph % 1.) * NT; i = p.astype(np.int64); i[i >= NT] = 0; r = p - i; return tb[i] * (1 - r) + tb[i + 1] * r
def pts(p, n):
    p = np.array(p, float); return np.interp(np.arange(n) / SR, p[:, 0], p[:, 1])
def smooth(e, w=.004):
    k = max(3, int(w * SR)); c = np.cumsum(np.pad(e, (k, k), mode='edge')); y = (c[k:] - c[:-k]) / k; o = k // 2; return y[o:o + len(e)]

def ens(notes, d, dark, bright, b, amp, voices=4, cents=7., vib=(5.2, 0.), s=0, wide=.8, jit=.01, bend=None):
    """Ансамбль: ноты (MIDI), длина d, тембр от dark к bright по кривой b, сила amp (точки секунда/сила); у каждого голоса свои строй, вибрато, место и вступление."""
    n = int(d * SR + 1e-6); o = np.zeros((n, 2)); g = np.random.default_rng(s); q = np.arange(n) / SR; B = smooth(pts(b, n)); A = smooth(pts(amp, n)); bd = 0 if bend is None else pts(bend, n) * 100
    for m in notes:
        f = float(hz(m))
        for v in range(voices):
            c = g.normal() * cents + bd
            if vib[1]: c = c + vib[1] * np.sin(2 * np.pi * vib[0] * (1 + .08 * g.normal()) * q + g.uniform(0, 6.3)) * np.minimum(1, q / .35)
            ph = g.random() + np.cumsum(np.broadcast_to(f * 2 ** (c / 1200), n)) / SR; x = read(ph, table(dark, f)) * (1 - B) + read(ph, table(bright, f)) * B
            i = int(g.random() * jit * SR); x = np.concatenate([np.zeros(i), x[:n - i]]) * A; th = (wide * ((v + .5) / voices * 2 - 1) * (1 if m % 2 else -1) + 1) * np.pi / 4
            o[:, 0] += x * np.cos(th); o[:, 1] += x * np.sin(th)
    return o / np.sqrt(len(notes) * voices)

# ── инструменты: все возвращают стерео ────────────────────────────────────────────────────────────
def brass(notes, d, v=1., s=1, rel=.18, att=.035, swell=None):
    """Валторны и тромбоны: чем громче, тем ярче; swell — точки (доля, сила) для нарастания."""
    if swell: amp = [(u * d, a) for u, a in swell]; b = [(u * d, a * a * .75 * v) for u, a in swell]
    else: amp = [(0, 0), (att, 1), (att + .16, .8), (max(att + .17, d - rel), .66), (d, 0)]; b = [(0, .05), (att * 1.1, .95 * v), (att + .2, .5 * v), (max(att + .21, d - rel), .3 * v), (d, 0)]
    return ens(notes, d, 'br_d', 'br_b', b, amp, 3, 6, (5., 4), s, .6, .008)
def choir(notes, d, amp, b, s=2, lo='ch_u', hi='ch_a', voices=5):
    """Хор без слов: гласная у → а по кривой b."""
    x = ens(notes, d, lo, hi, b, amp, voices, 11, (5.3, 16), s, .95, .05); g = np.random.default_rng(s + 7); n = len(x); z = g.normal(size=(n, 2)); z = z - np.roll(z, 1, 0) * .2
    z = np.stack([np.convolve(z[:, i], np.hanning(24), 'same') for i in (0, 1)], 1); return x + z / z.std() * .035 * smooth(pts(amp, n))[:, None] * x.std() / .3
def pad(notes, d, amp, b=((0, .1), (99, .1)), s=3, trem=0., rate=12.):
    """Струнные долгие; trem — глубина тремоло."""
    x = ens(notes, d, 'str_d', 'str_b', b, amp, 5, 9, (5.6, 9), s, .9, .03)
    if trem: q = np.arange(len(x)) / SR; g = np.random.default_rng(s); x = x * np.stack([1 - trem * (.5 + .5 * np.sin(2 * np.pi * rate * q + p + .6 * np.sin(2 * np.pi * 1.3 * q))) for p in g.uniform(0, 6.3, 2)], 1)
    return x
def spic(m, v, d=.15):
    """Короткий смычок: одна нота остинато (виолончели)."""
    key = ('sp', round(float(m), 2), round(v, 1), round(d, 2))
    if key not in _note:
        L = d + .12; g = np.random.default_rng(int(m * 10)); x = ens([m], L, 'str_d', 'str_b', [(0, .35 + .6 * v), (.05, .45 * v), (L, 0)], [(0, 0), (.006, 1), (.035, .5), (d * .8, .14), (L, 0)], 4, 8, (5, 0), int(m * 7), .5, .006); n = len(x)
        z = np.convolve(g.normal(size=n), np.hanning(18), 'same'); x += (z / z.std() * .24 * v * np.exp(-np.arange(n) / SR * 80))[:, None]; _note[key] = x
    return _note[key]
def pizz(m, v=1.):
    q = np.arange(int(.5 * SR)) / SR; f = float(hz(m)); x = sum(np.sin(2 * np.pi * f * k * q) * k ** -1.3 * np.exp(-q * (6 + 5 * k)) for k in range(1, 9) if f * k < 6000) * np.minimum(1, q / .002); return np.stack([x, x], 1) * v
def bell(m, v=1., d=1.3):
    """Кристалл/челеста: мягкий удар, без высоких призвуков громче основного тона."""
    q = np.arange(int(d * SR)) / SR; f = float(hz(m)); x = np.zeros(len(q))
    for r, a, k in ((1, 1, 3.4), (2.003, .3, 5), (2.76, .2, 8), (5.4, .06, 16)):
        if f * r < 7000: x += a * np.sin(2 * np.pi * f * r * q) * np.exp(-q * k)
    x *= np.minimum(1, q / .003) * np.minimum(1, (d - q) / .1); return np.stack([x, x], 1) * v
def mari(m, v=1.):
    q = np.arange(int(.6 * SR)) / SR; f = float(hz(m)); x = (np.sin(2 * np.pi * f * q) * np.exp(-q * 7) + .26 * np.sin(2 * np.pi * 3.93 * f * q) * np.exp(-q * 24)) * np.minimum(1, q / .002) * np.minimum(1, (.6 - q) / .06); return np.stack([x, x], 1) * v
def taiko(v=1., f=60, s=1, big=False):
    """Большой барабан; big — трое играют вместе."""
    key = ('tk', round(v, 1), f, s, big)
    if key not in _note:
        n = int(.75 * SR); q = np.arange(n) / SR; g = np.random.default_rng(s * 31 + f); o = np.zeros((n, 2))
        for i, (df, dl, pn) in enumerate(((0, 0, 0), (7, .006, -.6), (15, .011, .6))[:3 if big else 1]):
            x = np.tanh(1.9 * np.sin(2 * np.pi * np.cumsum(f + df + (50 + 25 * v) * np.exp(-q * 32)) / SR) * np.exp(-q * (6.5 if big else 9)))
            z = np.convolve(g.normal(size=n), np.hanning(26), 'same'); z = z - np.convolve(z, np.ones(180) / 180, 'same'); x = x + z / z.std() * (.3 + .35 * v) * np.exp(-q * 48); k = int(dl * SR); x = np.concatenate([np.zeros(k), x[:n - k]]) * np.minimum(1, q / .0012) * np.minimum(1, (.75 - q) / .1)
            th = (pn + 1) * np.pi / 4; o += np.stack([x * np.cos(th), x * np.sin(th)], 1)
        _note[key] = o
    return _note[key]
def tom(v=1., f=118, s=1):
    key = ('tm', round(v, 1), f, s)
    if key not in _note:
        n = int(.26 * SR); q = np.arange(n) / SR; g = np.random.default_rng(s * 13 + f); x = np.sin(2 * np.pi * np.cumsum(f + 45 * np.exp(-q * 45)) / SR) * np.exp(-q * 19); z = np.convolve(g.normal(size=n), np.hanning(16), 'same'); z = z - np.convolve(z, np.ones(90) / 90, 'same')
        x = (x + z / z.std() * (.2 + .3 * v) * np.exp(-q * 70)) * np.minimum(1, q / .001) * np.minimum(1, (.26 - q) / .05); th = (.25 * (-1) ** s + 1) * np.pi / 4; _note[key] = np.stack([x * np.cos(th), x * np.sin(th)], 1) * 1.2
    return _note[key]
def timp(m, v=1.):
    key = ('ti', m, round(v, 1))
    if key not in _note:
        n = int(1.3 * SR); q = np.arange(n) / SR; f = float(hz(m)); g = np.random.default_rng(m); fr = 1 + .03 * np.exp(-q * 30); x = sum(a * np.sin(2 * np.pi * np.cumsum(f * r * fr) / SR) * np.exp(-q * k) for r, a, k in ((1, 1, 3.2), (1.5, .55, 4.4), (1.99, .4, 5.5), (2.44, .2, 7)))
        z = np.convolve(g.normal(size=n), np.hanning(30), 'same'); x = (x + z / z.std() * .4 * v * np.exp(-q * 60)) * np.minimum(1, q / .0015) * np.minimum(1, (1.3 - q) / .2); _note[key] = np.stack([x, x], 1)
    return _note[key]
def noise(z, d, lo, hi, amp, s): x = z.filt(z.seed(s).normal(size=(z.ns(d), 2)), lo, hi); return x / x.std() * smooth(pts(amp, len(x)), .003)[:, None]
def cymb(z, d=2.2, s='cy', v=1.): return noise(z, d, 1300, 8500, [(0, 0), (.004, 1), (.12, .42), (.5, .2), (d * .6, .07), (d, 0)], s) * v
def swell(z, d, s='sw', lo=1100, hi=6500): return noise(z, d, lo, hi, [(d * i / 12, (i / 12) ** 2.6) for i in range(13)][:-1] + [(d - .012, 1), (d, 0)], s)
def roll(d, a0, a1, rate=21., s=5):
    """Дробь мягкими палочками, от a0 к a1."""
    n = int((d + .15) * SR); o = np.zeros((n, 2)); g = np.random.default_rng(s); t = 0.
    while t < d - .02:
        u = t / d; x = tom(min(1., .3 + .7 * u), 150, int(g.integers(1, 5))) * (a0 + (a1 - a0) * u ** 1.6) * g.uniform(.75, 1.05); i = int(t * SR); m = min(len(x), n - i); o[i:i + m] += x[:m]; t += (1 / rate) * g.uniform(.93, 1.07)
    return o
def dia(root, iv):
    """Ступень фигуры в ладу: у мажорных аккордов (ля-бемоль, си-бемоль, ми-бемоль) терция и секста большие, у соль — терция большая."""
    p = root % 12; return iv + (iv == 3 and p in (8, 10, 3, 7)) + (iv == 8 and p in (8, 10, 3))
class Line:
    """Партия: ноты кладутся в один отрезок, потом вся партия ставится на свою громкость."""
    def __init__(self, a, b, tail=.9): self.a = a; self.x = np.zeros((int((b - a + tail) * SR), 2))
    def add(self, y, t, v=1., pan=0.):
        i = int(round((t - self.a) * SR));
        if i < 0: return
        m = min(len(y), len(self.x) - i)
        if m > 0: self.x[i:i + m] += y[:m] * v * np.array([1 - max(0, pan), 1 + min(0, pan)])

# ── партитура ─────────────────────────────────────────────────────────────────────────────────────
OST = (0, 0, 7, 0, 8, 0, 7, 3)   # фигура остинато, полутоны от баса: тревожная малая секста
def score(z):
    t = z.T; put = z.put
    def S(x, a, lv, what, pan=0.): put('S', x, a, lv, 'музыка: ' + what, pan, ref=0.)
    def O(x, a, lv, what, pan=0.): put('O', x, a, lv, 'музыка: ' + what, pan, ref=0.)
    def P(x, a, lv, what): put('P', x, a, lv, 'музыка: ' + what, ref=0.)
    def ost(times, roots, lv, what, vel=None, fig=OST, up=12, d=.13):
        """Остинато шестнадцатыми: times — моменты, roots — бас на каждый момент, vel — сила 0…1."""
        L = Line(times[0], times[-1])
        for i, (a, r) in enumerate(zip(times, roots)):
            v = (1. if vel is None else vel[i]) * (1. if i % 4 == 0 else .72 if i % 2 == 0 else .58); m = r + dia(r, fig[i % len(fig)])
            L.add(spic(m, min(1, .35 + .6 * v), d), a, v, -.25)
            if up is not None: L.add(spic(m + up, min(1, .3 + .6 * v), d), a, v * .62, .3)
        put('O', L.x, times[0], lv, 'музыка: ' + what, ref=0.)
    def drums(times, big, small, lv, what, vel=None):
        """Рисунок по шестнадцатым: big — большие (сила), small — тихие томы между ними."""
        L = Line(times[0], times[-1])
        for i, a in enumerate(times):
            v = 1. if vel is None else vel[i]; b = big[i % len(big)]; q = small[i % len(small)]
            if b: L.add(taiko(b, 58 if b > .7 else 70, 1 + i % 3, b > .7), a, b * v)
            if q: L.add(tom(q, 118 if i % 4 < 2 else 146, 1 + i % 4), a, q * v * .55)
        P(L.x, times[0], lv, what)
    def grid(a, b, k): return [a + (b - a) * i / k for i in range(k)]
    def seg(*p): return [x for (a, k), (b, _) in zip(p, p[1:]) for x in grid(a, b, k)]   # (момент, сколько шестнадцатых до следующего) …
    def tutti(a, low, mid, lv, what, d=1.1, cym=-24, s=1, v=1.):
        """Общий удар: медь, литавры, тарелка."""
        S(brass(low, d, v, s), a, lv, what + ': низкая медь'); S(brass(mid, d * .9, .85 * v, s + 1), a, lv - 3.5, what + ': медь'); P(timp(low[0] if low[0] >= 36 else low[0] + 12, 1.), a, lv - 1, what + ': литавры'); P(taiko(1., 56, 2, True), a, lv + 1, what + ': большие барабаны')
        if cym: P(cymb(z, 2., what), a, cym, what + ': тарелка')
    ss, sf, b1, lp, s1, r0, r1, pw, ph, ru, s2, bm, sn, st, ch, sl, b2e, b3, cr = map(t, 'storm_start storm_full bolt1 leap1 slam1 roar1 roar1_end paw_windup paw_hit rear_up slam2 beam1 beam1_snap stare charge slide beam2_end beam3 crash'.split())
    rh, z2, hw, wd, pu, lo_, rn, l2, pl, c, q = map(t, 'rage_hush bolt2 rage_howl rage_wind power_up power_low run2 leap2 player_leap clash quiet'.split())
    i1, i2, ih, i3, ie, fl, hl, w1, w2, w3, vic, fc = map(t, 'ink1 ink2 ink_hit ink3 ink_end caught_flash hero_land wobble1 wobble2 wobble3 victory final_cheer'.split())

    # 1. тревожное начало: два беззаботных колокольчика, потом туча
    for a, m in ((.12, 79), (.42, 76), (.72, 72)): S(bell(m, 1, 1.4), a, -31, 'беззаботный колокольчик', .2)
    d = b1 - ss - .1; S(pad([36, 43, 48], d + .3, [(0, 0), (d * .5, .4), (d, 1), (d + .3, 0)], s=10, trem=.35), ss + .1, -25, 'туча: низкие струнные'); S(pad([60, 61], d + .1, [(0, 0), (d * .45, .1), (d, 1), (d + .1, 0)], [(0, 0), (d, .35)], 11, .7, 11), ss + .1, -29, 'туча: тревожная секунда')
    for i, a in enumerate((sf - .62, sf, b1 - .02 - (b1 - sf) / 2)): P(taiko(.5, 58, 1 + i), a, -27 + 2 * i, 'далёкий барабан')
    P(swell(z, 1.1, 'sw0'), b1 - 1.1, -31, 'тарелка подводит к молнии')
    tutti(b1, [36, 43], [48, 51], -19, 'силуэт', 1.0, -30, 20, .7)
    g = grid(b1, s1, 20); k = [i for i in range(20) if g[i] < lp - .02]; ost([g[i] for i in k], [36] * len(k), -23, 'остинато: пёс бежит', [.3 + .7 * i / len(k) for i in k], (0, 0, 0, 0, 7, 0, 0, 0)); drums([g[i] for i in k], (.8, 0, 0, .4, .6, 0, .5, 0), (0, .3, .3, .3), -20, 'барабаны: пёс бежит', [.35 + .65 * i / len(k) for i in k])
    d = s1 - lp - .04; S(choir([56, 60, 63, 68], d, [(0, 0), (d * .3, .35), (d * .95, 1), (d, 0)], [(0, 0), (d, .8)], 21), lp, -24, 'прыжок: хор замирает'); S(pad([68, 72, 75], d, [(0, 0), (.3, .3), (d * .96, 1), (d, 0)], [(0, 0), (d, .5)], 22, .6, 13), lp, -27, 'прыжок: тремоло'); P(swell(z, d, 'sw1'), lp, -27, 'прыжок: тарелка'); P(roll(d, .05, 1), lp, -24, 'прыжок: дробь')

    # 2. драка: slam1 → slam2, 20 восьмых
    tutti(s1, [36, 43], [48, 51, 55], -14.5, 'УДАР 1', 1.3, -23, 30); g = seg((s1, 7), (t('player_land1'), 4), (r0, 18), (ph, 5), (t('player_land2'), 8), (s2, 0)); ip = 29; e = (s2 - s1) / 20   # ip — номер шага удара лапой
    root = lambda i: 36 if i < ip - 8 else 32 if i < ip - 4 else 41 if i < ip - 2 else 43 if i < ip else 36 if i < ip + 2 else 32 if i < ip + 7 else 31
    vel = [float(np.interp(i, [2, 9, 11, 13, 20, 22, ip - 1, ip, ip + 4, 42], [.35, .6, .5, .3, .35, .6, .95, .7, .75, 1])) for i in range(42)]
    ost(g[2:], [root(i) for i in range(2, 42)], -20.5, 'остинато: драка', vel[2:]); drums(g[2:], (.6, 0, .45, 0, 1, 0, 0, .4, .8, 0, .55, 0, .95, 0, .5, .4), (.35, .3, .4, .3), -17, 'барабаны: драка', vel[2:])
    # тема босса: ми-бемоль — ре — до — си спускается к удару лапой
    S(brass([36, 43], r1 - r0 + .2, .7, 31, .5, .06), r0, -22, 'рёв: медь держит'); S(choir([48, 51, 55], r1 - r0 + .3, [(0, 0), (.25, 1), (r1 - r0, .8), (r1 - r0 + .3, 0)], [(0, .2), (.5, .7), (2, .3)], 32, 'ch_u', 'ch_o'), r0, -23, 'рёв: мужской хор')
    for i, m in enumerate((51, 50, 48, 47)): S(brass([m, m - 12], e * (1.05 if i < 3 else .9), .75 + .08 * i, 33 + i, .06), g[ip - 8 + 2 * i], -18.5 + .7 * i, 'тема босса')
    tutti(ph, [36, 48], [51, 55], -17, 'лапа', .55, -26, 38, .9); S(brass([44, 51, 56], 2.3 * e, .5, 39, swell=((0, .3), (.7, 1), (1, 0))), g[ip + 2], -20, 'медь растёт: ля-бемоль'); S(brass([43, 50, 55, 59], s2 - g[ip + 7] - .01, .9, 40, swell=((0, .25), (.92, 1), (1, 0))), g[ip + 7] - .02, -18, 'медь растёт: соль'); P(roll(1.6 * e, .1, 1), s2 - 1.65 * e, -22, 'дробь к удару')
    # slam2 → crash, 23 восьмых
    tutti(s2, [36, 43], [48, 51, 55], -15, 'УДАР 2', .8, -24, 45); g = seg((s2, 2), (bm, 6), (sn, 12), (ch, 8), (sl, 12), (b3, 8), (cr, 0)); hi = [60, 63, 60, 65, 62, 66, 63, 67]
    k = [i for i in range(2, 48) if g[i] < sn - .03]; ost([g[i] for i in k], [36 + (i - 2) // 2 for i in k], -20, 'перетягивание: вверх полутонами', [.6 + .4 * i / 8 for i in k], (0, 7, 0, 7)); d = sn - bm; S(pad([63, 67, 70], d, [(0, 0), (.08, .5), (d * .97, 1), (d, 0)], [(0, .1), (d, .6)], 46, .6, 14, ), bm, -23.5, 'перетягивание: тремоло')
    drums([g[i] for i in k], (.8, 0, .5, .4), (.3, .4, .5, .6), -18, 'барабаны: перетягивание'); tutti(sn, [37, 44], [53, 56, 61], -16.5, 'луч лопнул', 1.0, -23, 47); d = st - sn; S(pad([49, 56], d + .3, [(0, 1), (d, .25), (d + .3, 0)], s=48, trem=.4), sn, -25, 'отлетел')
    k = [i for i in range(48) if sn + .1 < g[i] < st - .05]; drums([g[i] for i in k], (.6, 0, 0, .4), (.3, .2, .3, 0), -22, 'барабаны стихают', [1 - .7 * j / len(k) for j in range(len(k))])
    S(pad([67, 68], ch - st + .25, [(0, 0), (.2, 1), (ch - st, 1), (ch - st + .25, 0)], [(0, .1), (1, .1)], 49, .8, 12), st, -28, 'переглядываются: тремоло'); S(pad([36], ch - st + .2, [(0, 0), (.1, 1), (ch - st + .2, 0)], s=50), st, -25, 'переглядываются: бас')
    k = [i for i in range(48) if ch - .05 <= g[i] < sl - .02]; bs = [36, 36, 36, 36, 38, 38, 39, 39, 41, 41, 43]; ost([g[i] for i in k], [bs[min(j, 10)] for j in range(len(k))], -18.5, 'остинато: навстречу', [.6 + .4 * j / len(k) for j in range(len(k))]); drums([g[i] for i in k], (1, 0, .5, .5, .9, 0, .6, .6), (.4, .4, .5, .5), -15.5, 'барабаны: навстречу', [.65 + .35 * j / len(k) for j in range(len(k))])
    d = sl - ch; S(brass([48, 55], d + .05, .8, 51, swell=((0, .35), (.95, 1), (1, 0))), ch, -19.5, 'медь: навстречу')
    # под брюхом: время тянется, музыка глухая
    d = b3 - sl + .1; S(choir([44, 51, 55, 60, 67], d, [(0, 0), (.12, 1), (d - .4, .75), (d, 0)], [(0, .35), (.5, .1), (d, .2)], 52, 'ch_u', 'ch_o'), sl, -21.5, 'под брюхом: хор'); [S(bell(m, 1, 1.1), t('beam2') + .165 * i, -29 - .3 * i, 'под брюхом: искры луча', (-1) ** i * .4) for i, m in enumerate((72, 75, 79, 80, 79, 75, 72, 75))]
    for i in range(4): P(taiko(.6, 54, 1 + i % 2), sl + (b3 - sl) * i / 4, -21, 'под брюхом: пульс')
    d = cr - b3; g = grid(b3, cr, 8); [O(spic(m, .9, .12), g[i], -27.5 + .8 * i, 'падает: струнные вверх', (-1) ** i * .3) for i, m in enumerate((55, 56, 59, 62, 63, 65, 67, 71))]; S(brass([43, 50, 53, 59], d - .03, 1., 53, swell=((0, .3), (.94, 1), (1, 0))), b3, -17.5, 'падает: медь'); P(roll(d - .04, .1, 1.), b3, -19, 'падает: дробь'); P(swell(z, d - .02, 'sw3'), b3, -26, 'падает: тарелка')
    # падение и ложная победа: валторна начинает тему героя — и обрывается
    tutti(cr, [36, 43], [48, 51, 55, 60], -13, 'ПАДЕНИЕ', 1.7, -21, 54); d = rh - cr; S(pad([36, 43, 48], d, [(0, 0), (.6, 1), (d - .5, .7), (d, 0)], s=55, trem=.3), cr, -25, 'пыль оседает')
    for a, m, l in ((cr + .78, 55, .24), (cr + 1.0, 60, .55), (cr + 1.53, 62, .2), (cr + 1.72, 63, .5)): S(brass([m], l + .12, .35, 56, .12, .05), a, -24.5, 'валторна: начало темы героя', -.2)
    for a in (cr + 1.0, cr + 1.62): P(taiko(.4, 54, 2), a, -25, 'пульс')

    # 3. ярость: полная пауза, молния, хор силы, ответ игрока; bolt2 → clash, 16 восьмых
    G = seg((z2, 2), (hw, 4), (wd, 5), (pu, 9), (lo_, 6), (rn, 4), (pl, 6), (c, 0)); a3 = G[9]; tutti(z2, [31, 36, 43], [48, 55, 60], -12, 'МОЛНИЯ', 1.5, -21, 60); S(brass([24, 36], 1.8, 1., 61, .9), z2, -14, 'МОЛНИЯ: самая низкая медь')
    def chd(a, b, nt, l0, l1, v0, v1, what, s, over=.16): d = b - a + over; S(choir(nt, d, [(0, 0), (.09, 10 ** ((l0 - l1) / 20)), (b - a, 1), (d, 0)], [(0, v0), (b - a, v1), (d, v1)], s), a - .04, l1, what)
    chd(hw, wd, [48, 55, 60, 63], -18, -14.5, .15, .45, 'хор силы: до минор', 62); chd(wd, a3, [44, 51, 60, 63, 68], -14.5, -12.5, .45, .75, 'хор силы: ля-бемоль', 63); chd(a3, pu + .05, [46, 53, 58, 65, 70], -12.5, -11, .75, 1., 'хор силы: си-бемоль', 64)
    d = pu - hw; S(brass([36, 43], d, .9, 65, swell=((0, .35), (.94, 1), (1, 0))), hw, -19, 'сила растёт: медь'); g = G; k = list(range(2, 11)); drums([g[i] for i in k], (1, 0, .5, 0, 1, 0, .6, .6, .8), (0, .3, .4, .4, 0, .4, .5, .6, .6), -15, 'боевые барабаны', [.6 + .4 * j / 8 for j in range(9)])
    ost([g[i] for i in k], [36, 36, 36, 36, 32, 32, 32, 34, 34], -20, 'сила растёт: остинато', [.45 + .55 * j / 8 for j in range(9)], (0, 0, 7, 0))
    # игрок: мажор, валторны с темой, струнные взлетают
    m1 = pu + (lo_ - pu) * .56; chd(pu, m1, [51, 58, 63, 67, 70], -21, -18.5, .5, .8, 'ответ игрока: ми-бемоль мажор', 66); chd(m1, lo_, [53, 60, 65, 69, 72], -18.5, -17, .8, 1., 'ответ игрока: фа мажор', 67, .28)
    for a, m, l in ((pu, 58, .17), (pu + .165, 63, .46), (pu + .62, 65, .16), (m1, 67, .24), (m1 + .24, 69, .34)): S(brass([m, m - 12], l + .08, .85, 68, .07), a, -16, 'тема героя: валторны', -.15)
    k = list(range(11, 20)); up_ = (39, 46, 51, 55, 58, 41, 48, 53, 57); ost([g[i] for i in k], [up_[j] for j in range(len(k))], -22, 'струнные взлетают', [.6 + .4 * j / len(k) for j in range(len(k))], (0, 0), 12); [S(bell(m, 1, 1.2), pu + .02 + .098 * j, -26.5 - .25 * j, 'сила игрока: кристалл', .5 * (-1) ** j) for j, m in enumerate((75, 79, 82, 87, 82, 87, 89, 84, 89, 93, 89))]
    drums([g[i] for i in k], (.9, 0, 0, .4, .6, 0, .5, 0), (0, .3, .3, .3), -19.5, 'барабаны: ответ')
    # присел: всё сжимается перед прыжком
    d = rn - lo_; S(pad([43, 50], d + .15, [(0, 0), (.2, .5), (d, 1), (d + .15, 0)], s=69, trem=.5), lo_, -26, 'сжатие: бас соль'); S(pad([67, 71, 74], d + .1, [(0, 0), (.25, .2), (d, 1), (d + .1, 0)], [(0, 0), (d, .4)], 70, .7, 13), lo_, -27, 'сжатие: тремоло')
    k = list(range(21, 26)); drums([g[i] for i in k], (.6, 0), (0, .2), -24, 'сжатие: пульс', [.5 + .5 * j / len(k) for j in range(len(k))])
    # разбег и две кометы: ля-бемоль → си-бемоль → удар
    k = list(range(26, 36)); n = len(k); ost([g[i] for i in k], [43 if g[i] < pl - .05 else 44 if i < 33 else 46 for i in k], -17.5, 'остинато: разбег', [.55 + .45 * j / n for j in range(n)]); drums([g[i] for i in k], (1, 0, .6, .5), (.5, .5, .6, .6), -14, 'барабаны: разбег', [.55 + .45 * j / n for j in range(n)])
    a2 = G[33]; chd(pl, a2, [44, 56, 60, 63, 68], -18, -15, .5, .9, 'кометы: хор, ля-бемоль', 71, .1); chd(a2, c - .05, [46, 58, 62, 65, 70], -15, -13, .9, 1., 'кометы: хор, си-бемоль', 72, .04); S(brass([44, 51, 56], a2 - pl + .06, .85, 73, .06), pl, -17, 'кометы: медь'); S(brass([46, 53, 58, 62], c - a2 - .03, 1., 74, .05), a2, -15, 'кометы: медь')
    d = c - l2 - .05; P(roll(d, .15, 1., 23), l2, -18, 'кометы: дробь'); P(swell(z, d, 'sw4'), l2, -23.5, 'кометы: тарелка')

    # 4. столкновение: общий удар, потом только пульс и нарастание — спорят два тона силы (они в zvuk.py)
    tutti(c, [36, 43], [48, 55, 60, 63], -12.5, 'СТОЛКНОВЕНИЕ', 1.0, -19, 80); g = seg((c, 7), (t('duel_push'), 4), (t('duel_back'), 3), (q, 0)); drums(g[1:], (.5, .6, .4, .8, .4, .6, 1, .4, .6, .5, 1, .6, .8), (.6, .6, .7, .7), -15.5, 'барабаны: дуэль', [.5 + .5 * j / 13 for j in range(13)]); ost(g[1:], [36 + (j > 5) * 1 + (j > 9) * 1 + (j > 11) * 1 for j in range(13)], -20, 'остинато: дуэль', [.6 + .4 * j / 13 for j in range(13)], (0, 0, 7, 0))
    d = q - t('duel_push'); S(choir([60, 63, 67, 72], d, [(0, 0), (d * .5, .4), (d - .03, 1), (d, 0)], [(0, .1), (d, 1)], 81), t('duel_push'), -17.5, 'дуэль: хор кричит в конце'); P(roll(d, .1, 1., 23), t('duel_push'), -18.5, 'дуэль: дробь')

    # 5. комикс: под водой (глушит фильтр в zvuk.py), аккорды медленно сменяются, колокольчики вспоминают тему героя
    chw = lambda a, b, nt, lv, what, s: S(choir(nt, b - a + .5, [(0, 0), (.35, 1), (b - a, .85), (b - a + .5, 0)], [(0, .2), (1, .4), (9, .4)], s, 'ch_u', 'ch_o', 4) * .8 + pad(nt[:3], b - a + .5, [(0, 0), (.4, 1), (b - a, .9), (b - a + .5, 0)], s=s + 1), a, lv, what)
    chw(i1 + .12, i2, [36, 43, 51, 55, 62], -20, 'под водой: до минор', 90); d = ih - i2; S(pad([44, 51, 56, 60], d + .02, [(0, 0), (.2, .5), (d * .96, 1), (d + .02, 0)], [(0, 0), (d, .8)], 92, .4, 7), i2, -19, 'под водой: замах растёт')
    for a in (i1, i2): P(taiko(1., 48, 3, True), a, -15, 'под водой: удар смены кадра')
    S(brass([24, 36, 43], 2.0, 1., 93, 1.2, .03), ih, -17, 'ВЗРЫВ комикса: медь'); P(taiko(1., 46, 1, True), ih, -16, 'ВЗРЫВ комикса: барабаны'); P(timp(36, 1.), ih, -20, 'ВЗРЫВ комикса: литавры'); P(cymb(z, 2.4, 'inkc'), ih, -20, 'ВЗРЫВ комикса: тарелка')
    im = (i3 + ie) / 2; chw(i3 - .25, im, [41, 48, 56, 60, 67], -20.5, 'под водой: фа минор', 94); chw(im - .1, ie, [43, 50, 55, 59, 67], -20, 'под водой: соль мажор', 96)
    for i, m in enumerate((67, 72, 74, 76)): S(bell(m, 1, 2.2), i3 + .22 + i * (ie - i3 - .3) / 3.4, -21, 'под водой: тема героя вспоминается', .2 * (-1) ** i)

    # 6. втягивание и ПОЙМАН: из-под воды наверх, соль мажор → до мажор
    d = fl - ie - .045; g = grid(ie, fl, 8); [O(spic(m, .95, .14) + .7 * spic(m + 12, .9, .14), g[i], -27 + i, 'наверх: струнные', (-1) ** i * .3) for i, m in enumerate((55, 57, 59, 60, 62, 64, 65, 67))]
    S(choir([55, 59, 62, 65, 71], d, [(0, 0), (.15, .25), (d * .97, 1), (d, 0)], [(0, 0), (d, 1)], 100), ie, -15, 'наверх: хор'); S(brass([43, 50, 55, 59], d, 1., 101, swell=((0, .15), (.97, 1), (1, 0))), ie, -16, 'наверх: медь'); P(roll(d, .05, 1., 23), ie, -17, 'наверх: дробь'); P(swell(z, d, 'sw6'), ie, -22, 'наверх: тарелка')
    d = hl - fl; S(brass([36, 43, 48], 1.25, 1., 102, .8), fl, -10.5, 'ПОЙМАН: низкая медь'); S(brass([55, 60, 64, 67], 1.2, 1., 103, .75), fl, -12, 'ПОЙМАН: медь'); S(choir([60, 64, 67, 72, 76], 1.7, [(0, 0), (.03, 1), (.4, .8), (.95, .4), (1.7, 0)], [(0, 1), (.6, .8), (1.9, .2)], 104), fl, -11, 'ПОЙМАН: хор'); P(timp(36, 1.), fl, -12, 'ПОЙМАН: литавры'); P(taiko(1., 52, 1, True), fl, -9, 'ПОЙМАН: барабаны'); P(cymb(z, 2.6, 'fl'), fl, -15, 'ПОЙМАН: тарелка')
    [S(bell(m, 1, 1.5), fl + .1 + .075 * i, -24 - i * .5, 'ПОЙМАН: брызги света', .5 * (-1) ** i) for i, m in enumerate((84, 88, 91, 96, 91, 88, 84))]
    P(taiko(1., 50, 2, True), hl, -18, 'приземление героя: барабаны'); S(brass([36, 43], .9, .5, 105, .5), hl, -20, 'приземление героя: медь')

    # 7. три покачивания: каждый раз выше и громче, потом замок щёлкает
    for i, (a, b, nt, m) in enumerate(((w1, w2, [55, 62], 43), (w2, w3, [57, 62, 65], 45), (w3, vic, [59, 65, 67, 71], 47))):
        d = b - a; lv = -27 + 3.5 * i; S(pad([n + 12 for n in nt], d + .02, [(0, 0), (.05, .8), (d * .9, 1), (d + .02, 0)], [(0, .05 + .1 * i), (d, .2 + .15 * i)], 110 + i, .7, 13), a, lv, f'качание {i + 1}: тремоло'); [S(pizz(n), a, lv + 1, f'качание {i + 1}: щипок') for n in nt]; P(timp(m, .8), a, lv + 6, f'качание {i + 1}: литавры')
    d = vic - w3 - .05; P(roll(d, .15, 1., 24), w3 + .02, -20, 'качание 3: дробь'); P(swell(z, d, 'sw7'), w3 + .03, -25, 'качание 3: тарелка')

    # 8. победа: марш до мажор, 2 такта и последний аккорд на final_cheer
    e = (fc - vic) / 16; B = lambda x: vic + x * 2 * e   # x — четверти
    har = ((0, [36, 43, 48], [60, 64, 67]), (2, [33, 45, 52], [60, 64, 69]), (4, [41, 48, 53], [60, 65, 69]), (6, [36, 43, 52], [60, 64, 67]), (7, [43, 47, 50], [59, 62, 67]))
    tutti(vic, [36, 43, 48], [60, 64, 67], -16, 'ПОБЕДА', .9, -20, 120)
    for i, (a, lw, md) in enumerate(har):
        b = har[i + 1][0] if i < 4 else 8; d = (b - a) * 2 * e; lv = -26 if a != 4 else -28; S(pad(lw[1:] + md, d + .1, [(0, 0), (.06, 1), (d, .8), (d + .1, 0)], [(0, .35), (9, .35)], 121 + i), B(a), lv, 'победа: струнные')
        for j in range(int((b - a) * 2)): x = B(a + j / 2); O(pizz(lw[0] + (12 if lw[0] < 36 else 0) + (7 if j % 2 else 0)), x, -24 + (0 if a != 4 else -4), 'победа: бас'); [O(mari(md[(0, 2, 1, 2, 2, 1, 0, 1)[(2 * j + h) % 8]] + 12), x + h * e / 2, -30.5 - 3 * h - (4 if a == 4 else 0), 'победа: маримба', .3 * (-1) ** (j + h)) for h in (0, 1)]
    mel = ((0, .72, 72), (1, .45, 67), (1.5, .45, 72), (2, .95, 76), (3, .45, 72), (3.5, .45, 76), (4, 1.4, 81), (5.5, .5, 79), (6, .5, 77), (6.5, .45, 76), (7, .55, 74), (7.5, .45, 79))
    for a, l, m in mel:
        quiet = 4 <= a < 6; d = l * 2 * e + .07; S(brass([m - 12], d, .55 if quiet else .9, 130, .08), B(a), -21 if quiet else -17, 'победа: тема героя, медь', -.12); S(pad([m, m + 12] if not quiet else [m], d, [(0, 0), (.02, 1), (d - .06, .8), (d, 0)], [(0, .5), (9, .4)], 131), B(a), -24, 'победа: тема героя, скрипки', .15); S(bell(m + 12, 1, .9), B(a), -29, 'победа: тема героя, колокольчики', .3)
    gr = [B(i / 4) for i in range(1, 32)]; drums(gr, (0, .25, .5, .25, .8, 0, .5, .3, .7, 0, .5, .25, .8, 0, .5, .5), (.4, .5, .4, .5), -13.5, 'победа: барабаны', [(.35 if 15 <= i < 24 else .75 if i < 24 else .8 + .2 * (i - 24) / 7) for i in range(31)]); P(swell(z, 1.0, 'sw8'), fc - 1.02, -26, 'победа: тарелка к финалу')
    tutti(fc, [36, 43, 48], [60, 64, 67, 72], -13, 'ФИНАЛ', .85, -19, 140); S(choir([60, 64, 67, 72, 76], .9, [(0, 0), (.03, 1), (.4, .7), (.9, 0)], [(0, 1), (.9, .4)], 141), fc, -16, 'ФИНАЛ: хор')
