"""Клип Сфинкса (D142 п. 14): ключевые позы → живой кадр. Числа самих движений — в sphinx_moves.py.

Ключ — целая поза (Sphinx.pose), но части тела приходят к ней не разом: таз раньше груди, шея и голова позже (WAVE) — движение идёт волной.
Между ключами — плавно; тело проходит через мягкую пружину: проскок и успокоение, тяжёлый зверь — пружины мягче, чем у пса. Поверх — слои:
дыхание, моргание, отдача удара. Лапы стоят намертво, переставляются шагами с перекатом (step) или летят по точкам (fly). Крылья, хвост,
концы платка и подвеску считает sphinx_body.hang. Кадры — 60 к/с. Устройство — по образцу brute_clip.py (копия: чужой файл правит другой чат).
Зависит от: sphinx_body.py, sphinx_relax.py и sphinx_solid.py (часть не заходит в часть), beast.py (пружины — только чтение), numpy, scipy.
"""

import math

import numpy as np
from beast import even, knock, spring
from scipy.interpolate import PchipInterpolator
import sphinx_relax as relax
from sphinx_body import CHANNELS, FPS, HUNG, LEGS, SIDES, exp, log, smooth
from sphinx_solid import Solid

WAVE = {"hip": -0.08, "pel": -0.12, "chest": -0.03, "neck": 0.02, "head": 0.06, "jaw": 0.03, "wi": 0.03, "wt": 0.1, "t1": 0.0, "t2": 0.06, "t3": 0.12, "ts": 0.18, "ear": 0.05}
SOFT = {"hip": (2.4, 0.62), "pel": (2.3, 0.6), "chest": (2.3, 0.56), "neck": (2.3, 0.56), "head": (2.2, 0.55), "sh": (3.0, 0.6)}  # Гц, затухание
FEET = ("ft", "fr")
SOLID = Solid()


def base(ch):
    """Имя канала без стороны."""
    return ch[:2] if ch[:2] in ("ft", "fr", "kn") else ch[:-1] if ch[-1] in SIDES else ch


def settle(k):
    """0 → 1 для лапы в воздухе: вперёд — только пока она выше земли, без протяжки при отрыве и касании."""
    k = min(max((k - 0.07) / 0.86, 0.0), 1.0)
    return k * k * k * (k * (6 * k - 15) + 10)


def soften_in(x, step, freq, damp):
    """Пружина с проскоком, которая трогается с первого кадра плавно: опережение набирается за четверть секунды."""
    at = np.cumsum(step) - step[0]
    lag = np.array([damp / (math.pi * freq) * smooth(a / 0.25) for a in at])
    return spring(np.array([np.interp(at + lag, at, c) for c in x.T]).T, step, freq, damp, lead=False)


def bump(t, a, b, rise=0.3, fall=None):
    """0 → 1 от a, обратно к b."""
    return smooth((t - a) / rise) * (1 - smooth((t - b + (fall or rise)) / (fall or rise)))


class Clip:
    def __init__(self, rig, name, title, long, first, last=None, loop=False, events=None, wave=1.0, soft=1.0, free=1.0):
        """first, last — позы на краях (у цикла — одна). wave — сила волны, soft — во сколько раз мягче пружины, free — как вольно качаются крылья и хвост."""
        self.rig, self.name, self.title, self.long, self.loop, self.events = rig, name, title, long, loop, events or {}
        self.first, self.last = first, last if last is not None else first
        self.wave, self.soft, self.free, self.stiff = wave, soft, free, 1.0  # stiff — во сколько раз туже хвост (в ударе)
        self.rows = {ch: [] for ch in CHANNELS}
        self.moves, self.adds, self.blinks, self.knocks, self.after = {q: [] for q in LEGS}, [], [], [], []
        self.shift = np.zeros(3)  # на сколько тело проехало за секунду (шаг)
        self.key(0.0, first)
        if not loop:
            self.key(long, self.last)

    # ── запись
    def key(self, t, pose, only=None, skip=(), wave=None):
        """Поза pose в секунду t. only, skip — каналы (без стороны или с ней)."""
        k = self.wave if wave is None else wave
        for ch, v in pose.items():
            b = base(ch)
            if b in FEET or ch in skip or b in skip or (only is not None and ch not in only and b not in only):
                continue
            at = t if t <= 0 or t >= self.long else min(max(t + WAVE.get(b, 0.0) * k, 0.55 * t), self.long - 0.02)
            self.rows[ch].append((at, np.array(v, float)))
        return self

    def step(self, leg, a, b, to, yaw=None, lift=0.8, roll=24.0, land=-5.0, fold=22.0):
        """Лапа leg (FL, FR, BL, BR) переступает с a до b секунд. to — место: (наружу, назад) от покоя в точках листа или место в мире;
        roll — перекат на пальцы при отрыве, land — наклон при касании, fold — кисть подгибается в воздухе."""
        spot = self.rig.spot(leg, *to) if len(to) == 2 else np.array(to, float)
        self.moves[leg].append((a, b, "step", (spot, yaw, lift, roll, land, fold)))
        return self

    def fly(self, leg, a, rows, roll=24.0):
        """Лапа летит по точкам: rows — [(секунда, (наружу, назад, вниз) от покоя, поворот (носом вниз, верхом к левому боку, лицом к левому боку))…];
        последняя точка — на земле."""
        got = [(t, self.rig.spot(leg, *p), np.array((r[0], r[2], r[1]), float)) for t, p, r in rows]
        self.moves[leg].append((a, got[-1][0], "fly", (got, roll)))
        return self

    def add(self, ch, fn):
        """Слой поверх: fn(секунда) → добавка к каналу."""
        self.adds.append((ch, fn))
        return self

    def both(self, ch, fn):
        """Слой паре каналов: fn(секунда, знак стороны)."""
        for t, s in zip(SIDES, (1.0, -1.0)):
            self.adds.append((ch + t, lambda x, s=s: fn(x, s)))
        return self

    def blink(self, *times):
        self.blinks += times
        return self

    def hit(self, t, down=0.3, nod=3.0, freq=1.9, fade=0.22, wings=5.0):
        """Отдача: тело просело и качнулось, крылья хлопнули."""
        self.knocks.append((t, down, nod, freq, fade, wings))
        return self

    # ── числа по кадрам
    def values(self, t):
        out = {}
        step = np.full(len(t), 1 / FPS)
        for ch, rows in self.rows.items():
            wide = CHANNELS[ch]
            if not rows:
                out[ch] = np.zeros((len(t), wide))
                continue
            rows = sorted(rows, key=lambda r: r[0])
            x, y = [], []
            for a, v in rows:  # два ключа в одном миге — берётся последний
                if x and a - x[-1] < 1e-3:
                    y[-1] = v
                else:
                    x.append(a)
                    y.append(v)
            v = np.repeat(np.array(y), len(t), axis=0) if len(x) == 1 else PchipInterpolator(np.array(x), np.array(y))(np.clip(t, x[0], x[-1]))
            out[ch] = v.reshape(len(t), wide)
        for ch, fn in self.adds:
            out[ch] = out[ch] + np.array([np.atleast_1d(fn(s)) for s in t], float).reshape(len(t), -1)
        for at, down, nod, freq, fade, wings in self.knocks:
            k = knock(t, at, freq, fade)
            out["hip"][:, 1] -= down * k
            out["chest"][:, 0] += nod * k
            out["neck"][:, 0] += 0.7 * nod * knock(t, at + 0.04, freq, fade)
            out["head"][:, 0] += 0.9 * nod * knock(t, at + 0.08, freq, fade)
            for s in SIDES:
                out["wi" + s][:, 0] += 0.6 * wings * knock(t, at + 0.05, freq, fade)
                out["wt" + s][:, 0] += wings * knock(t, at + 0.1, freq, fade)
        for ch in out:
            hz = SOFT.get(base(ch))
            if hz and len(t) > 2:
                out[ch] = (spring if self.loop else soften_in)(out[ch], step, hz[0] / self.soft, hz[1])
        for at in self.blinks:
            out["lid"][:, 0] = np.minimum(out["lid"][:, 0], [1 - bump(s, at, at + 0.26, 0.1, 0.13) for s in t])
        for fn in self.after:
            fn(out, t)
        self.feet(out, t)
        return out

    def feet(self, out, t):
        for q in LEGS:
            spot, turned = np.array(self.first["ft" + q], float), np.array(self.first["fr" + q], float)
            pos, turn = np.repeat(spot[None], len(t), axis=0), np.repeat(turned[None], len(t), axis=0)
            rows = sorted(self.moves[q], key=lambda r: r[0])
            for n, (a, b, kind, d) in enumerate(rows):
                if kind == "fly":
                    got, roll = d
                    up = a + 0.1
                    x = [up] + [r[0] for r in got]
                    line = PchipInterpolator(np.array(x), np.array([spot] + [r[1] for r in got]))
                    spin = PchipInterpolator(np.array(x), np.array([(roll, turned[1], 0)] + [r[2] for r in got]))
                    to, tip = got[-1][1], got[-1][2]
                    for i, s in enumerate(t):
                        if s < a:
                            continue
                        if s < up:
                            p = turned[0] + (roll - turned[0]) * smooth((s - a) / (up - a))
                            pos[i], turn[i] = self.rig.foot(q, spot, p, turned[1]), (p, turned[1], 0)
                        elif s < b:
                            turn[i] = spin(s)
                            pos[i] = self.rig.foot(q, line(s), min(max(turn[i][0], -60), 60), turn[i][1])
                        else:
                            pos[i], turn[i] = to, tip
                    spot, turned = to, tip
                    continue
                to, yaw, lift, roll, land, fold = d
                last = n == len(rows) - 1 and not self.loop
                end = np.array(self.last["fr" + q], float) if last else np.array([0.0, turned[1], 0.0])
                if yaw is not None:
                    end[1] = yaw
                flat = abs(turned[0]) < 0.5 and np.abs(turned[2]) < 0.5
                up, down = (a + 0.26 * (b - a) if flat else a), a + 0.88 * (b - a)
                t0, t1 = (roll if flat else turned[0]), (land if abs(end[0]) < 0.5 else end[0])
                for i, s in enumerate(t):
                    if s < a:
                        continue
                    if s < up:
                        p = roll * smooth((s - a) / (up - a))
                        pos[i], turn[i] = self.rig.foot(q, spot, p, turned[1]), (p, turned[1], 0)
                    elif s < down:
                        k = (s - up) / (down - up)
                        e = settle(k)
                        turn[i] = (t0 + (t1 - t0) * smooth(k * 1.1) + fold * math.sin(math.pi * min(k * 1.25, 1)) * smooth(k / 0.3), turned[1] + (end[1] - turned[1]) * e, turned[2] + (end[2] - turned[2]) * e)
                        # высота — от нижней точки подошвы: носок в подгибе не чертит по земле
                        pos[i] = self.rig.foot(q, spot + (to - spot) * e, turn[i][0], turn[i][1]) + np.array([0, lift * math.sin(math.pi * k) ** 0.95, 0])
                    elif s < b and abs(end[0]) < 0.5:
                        p = land * (1 - smooth((s - down) / (b - down)))
                        pos[i], turn[i] = self.rig.foot(q, to, p, end[1]), (p, end[1], end[2])
                    else:
                        pos[i], turn[i] = to, end
                spot, turned = to, end
            out["ft" + q], out["fr" + q] = pos, turn

    # ── кадры
    def frames(self, long=None, start=0.0):
        """Кадры 60 к/с (у цикла — long секунд со start)."""
        rig = self.rig
        n = int(round((long or self.long) * FPS))
        t = start + np.arange(n + 1) / FPS
        v = self.values(t)
        body = lambda i: rig.body({ch: v[ch][i] for ch in v})  # noqa: E731
        edge = 1.0 if self.loop else np.array([smooth(x / 0.22) * smooth((self.long - x) / 0.22) for x in t])  # края клипа — общие позы, их не трогать
        # лапы на земле не вытягиваются в струну: где не хватает, тело ниже
        for _ in range(4):
            need = np.zeros(n + 1)
            for i in range(n + 1):
                body(i)
                for q in LEGS:
                    if v["ft" + q][i][1] < rig.home[q][1] + 0.9:  # лапа в воздухе может и не достать
                        need[i] = max(need[i], min((rig.stretch[q] - 0.962) * (8.6 if q[0] == "F" else 6.3), 0.5))
            if need.max() <= 0.01:
                break
            v["hip"][:, 1] -= even(np.clip(need, 0, None) * 1.2, 15, 5.0) * edge
        # часть не заходит в часть: колени, плюсны и голова отводятся, тело не ниже земли
        for _ in range(3):
            if relax.floor(rig, v, [body(i) for i in range(n + 1)], edge) <= 0.02:
                break
        for _ in range(3):  # следующие проходы добирают то, что съело сглаживание
            js = [body(i) for i in range(n + 1)]
            relax.hind(rig, SOLID, v, js, self.loop)
            relax.nape(rig, SOLID, v, js, self.loop)
        relax.floor(rig, v, [body(i) for i in range(n + 1)], edge)
        js = []
        for i in range(n + 1):
            j = body(i)
            for q in LEGS:  # летящая лапа не уходит под землю
                deep = rig.low(j, rig.paw[q])
                if deep < -0.02:
                    v["ft" + q][i][1] -= deep
                    j = body(i)
            js.append(j)
        self.v, self.t = v, t
        return rig.hang(js, v, self.free, self.stiff, lambda rows, side, what: getattr(relax, what)(rig, SOLID, rows, side, self.loop))


def meet(rig, js, first=None, last=None, span=0.3):
    """Края клипа — ровно в общих позах: остаток от пружин сходит на нет за span секунд. Возвращает кадры и самый большой остаток."""
    ts = [rig.joints(j) for j in js]
    n, far = len(ts), (0.0, "")
    for goal, at in ((first, 0), (last, n - 1)):
        if goal is None:
            continue
        g = rig.joints(goal)
        gap = {k: (g[k][0] - ts[at][k][0], log(g[k][1] @ ts[at][k][1].T)) for k in rig.order}
        far = max(far, max((round(float(np.linalg.norm(v[1])), 1), k + (" в начале" if at == 0 else " в конце")) for k, v in gap.items() if k not in HUNG))
        for i in range(n):
            w = 1 - smooth(abs(i - at) / FPS / span)
            if w > 0:
                ts[i] = {k: (p + gap[k][0] * w, exp(gap[k][1] * w) @ m) for k, (p, m) in ts[i].items()}
    return [rig.back(t) for t in ts], far


def ring(rig, js, start, count, blend=24):
    """Цикл из середины длинного прогона: count кадров с места start; остаток шва сводится за последние blend кадров."""
    row = [rig.joints(j) for j in js[start : start + count + 1]]
    a, b = row[0], row[count]
    gap = {k: (a[k][0] - b[k][0], log(a[k][1] @ b[k][1].T)) for k in rig.order}
    far = max((round(float(np.linalg.norm(v[1])), 1), k) for k, v in gap.items())
    out = []
    for i, t in enumerate(row):
        w = smooth((i - count + blend) / blend)
        out.append(rig.back({k: (p + gap[k][0] * w, exp(gap[k][1] * w) @ m) for k, (p, m) in t.items()}))
    return out, far
