"""Клип Дракона (D142 п. 14): ключевые позы → живой кадр. Числа самих движений — в dragon_moves.py.

Ключ — целая поза (Dragon.pose), но части тела приходят к ней не разом: таз раньше груди, шея и голова позже, кисти за ними (WAVE) — движение
идёт волной, крылья и хвост последними. Между ключами — плавно; тело проходит через мягкую пружину: проскок и успокоение, дракон — самый
тяжёлый босс, пружины мягче, чем у остальных. Поверх — слои: дыхание, моргание, отдача удара. Стопы стоят намертво, переставляются шагами с
перекатом (step); кисть, которая стоит на земле, с места не сходит. Крылья и хвост считает dragon_body.hang. Кадры — 60 к/с.
Устройство — по образцу sphinx_clip.py (копия: чужой файл правит другой чат).
Зависит от: dragon_body.py, beast.py (пружины — только чтение), numpy, scipy.
"""

import math

import numpy as np
from beast import even, knock, spring
from dragon_body import CHANNELS, FPS, HUNG, RX, SIDES, Solid, exp, log, smooth
from scipy.interpolate import PchipInterpolator

WAVE = {"hip": -0.08, "pel": -0.12, "chest": -0.02, "neck": 0.04, "head": 0.09, "jaw": 0.06, "ha": 0.05, "hr": 0.1, "w1": 0.03, "w2": 0.07, "w3": 0.09, "w4": 0.13, "t1": 0.0, "t2": 0.06, "t3": 0.12, "t4": 0.18, "t5": 0.23}
SOFT = {"hip": (1.9, 0.66), "pel": (1.8, 0.62), "chest": (1.8, 0.58), "neck": (1.9, 0.58), "head": (1.8, 0.56), "ha": (2.3, 0.62), "hr": (2.0, 0.55), "sh": (2.4, 0.6)}  # Гц, затухание
FEET = ("ft", "fr")
REST, CALM = 0.3, 0.42  # за сколько секунд до конца клипа успокаиваются тело, крылья и хвост
BELLY, CHIN, JAW, SLIDE = -0.26, -0.05, 0.31, 0.45  # живот и подбородок не ниже (стады от земли); челюсть в шею и грудь — не глубже (сверх покоя), отвисает она не дальше SLIDE; D142 п. 16


def base(ch):
    """Имя канала без стороны."""
    return ch[:-1] if ch[-1] in SIDES else ch


def settle(k):
    """0 → 1 для стопы в воздухе: вперёд — только пока она выше земли, без протяжки при отрыве и касании."""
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
        self.wave, self.soft, self.free, self.stiff, self.tight = wave, soft, free, 1.0, 1.0  # stiff, tight — во сколько раз туже хвост и крылья (в ударе)
        self.rows = {ch: [] for ch in CHANNELS}
        self.moves, self.adds, self.blinks, self.knocks, self.after = {q: [] for q in SIDES}, [], [], [], []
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

    def step(self, leg, a, b, to, yaw=None, lift=2.2, roll=26.0, land=-7.0, fold=16.0):
        """Лапа leg (L, R) переступает с a до b секунд. to — место щиколотки: (отступ, столбец) листа или место в мире;
        roll — перекат на пальцы при отрыве, land — наклон при касании, fold — стопа подгибается в воздухе."""
        spot = self.rig.at((*to, 1018.0)) if len(to) == 2 else np.array(to, float)
        self.moves[leg].append((a, b, (spot, yaw, lift, roll, land, fold)))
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

    def hit(self, t, down=0.9, nod=3.0, freq=1.5, fade=0.28, wings=6.0):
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
            if not self.loop and len(x) > 1:  # с места и до места: на краях скорость — ноль
                x, y = [x[0] - 0.2, *x, x[-1] + 0.2], [y[0], *y, y[-1]]
            v = np.repeat(np.array(y), len(t), axis=0) if len(x) == 1 else PchipInterpolator(np.array(x), np.array(y))(np.clip(t, x[0], x[-1]))
            out[ch] = v.reshape(len(t), wide)
        for ch, fn in self.adds:
            out[ch] = out[ch] + np.array([np.atleast_1d(fn(s)) for s in t], float).reshape(len(t), -1)
        for at, down, nod, freq, fade, wings in self.knocks:
            k = knock(t, at, freq, fade)
            out["hip"][:, 1] -= down * k
            out["chest"][:, 0] += nod * k
            out["neck"][:, 0] += 0.8 * nod * knock(t, at + 0.05, freq, fade)
            out["head"][:, 0] += 1.1 * nod * knock(t, at + 0.1, freq, fade)
            for s, k in zip(SIDES, (1, -1)):
                out["w1" + s][:, 2] -= 0.5 * k * wings * knock(t, at + 0.05, freq, fade)
                out["w4" + s][:, 2] -= k * wings * knock(t, at + 0.14, freq, fade)
        for ch in out:
            hz = SOFT.get(base(ch))
            if hz and len(t) > 2:
                out[ch] = (spring if self.loop else soften_in)(out[ch], step, hz[0] / self.soft, hz[1])
        for at in self.blinks:
            out["lid"][:, 0] = np.minimum(out["lid"][:, 0], [1 - bump(s, at, at + 0.26, 0.1, 0.13) for s in t])
        for fn in self.after:
            fn(out, t)
        if not self.loop:  # к последнему кадру тело успокоилось: каналы плавно сходятся в общую позу
            w = np.array([smooth((s - self.long + REST) / REST) for s in t])[:, None]
            for ch in out:
                if base(ch) not in FEET:
                    out[ch] = out[ch] * (1 - w) + np.asarray(self.last[ch], float).reshape(1, -1) * w
        self.feet(out, t)
        return out

    def feet(self, out, t):
        for q in SIDES:
            spot, turned = np.array(self.first["ft" + q], float), np.array(self.first["fr" + q], float)
            pos, turn = np.repeat(spot[None], len(t), axis=0), np.repeat(turned[None], len(t), axis=0)
            rows = sorted(self.moves[q], key=lambda r: r[0])
            for n, (a, b, d) in enumerate(rows):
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

    def tidy(self, v):
        """Тело не уходит в землю и само в себя (D142 п. 16): таз выше — живот лежит на земле; шея выше — на земле лежит подбородок; раскрытая
        челюсть чуть отвисает, а где этого мало, шея подаётся вперёд и голова откидывается — челюсть не входит в шею и грудь. Поправки заранее и плавно, миг касания не сдвигается."""
        rig, n = self.rig, len(v["hip"])
        rig.solid = rig.solid or Solid()
        body = lambda i, **more: rig.body({ch: more.get(ch, v[ch][i]) for ch in v})  # noqa: E731
        rows = [body(i) for i in range(n)]
        v["hip"][:, 1] += even([max(0.0, BELLY - rig.low(j, "Pelvis"), CHIN - rig.low(j, "Torso")) for j in rows], 17, 5.0)
        neck = lambda i, a: {"neck": log(exp(v["neck"][i]) @ RX(-a))}  # noqa: E731
        head = lambda i, a: {"neck": log(exp(v["neck"][i]) @ RX(0.6 * a)), "head": log(exp(v["head"][i]) @ RX(-0.4 * a))}  # noqa: E731
        slide = lambda i, a: {"js": v["js"][i] + min(a / 8.0 * SLIDE, SLIDE - v["js"][i][0])}  # noqa: E731
        deep = lambda j: max(rig.solid.over(rig, j, "Jaw", b) for b in ("Neck", "Torso")) - JAW  # noqa: E731
        for turn, bad in ((neck, lambda j: CHIN - rig.low(j, "Jaw")), (slide, deep), (head, deep), (neck, lambda j: CHIN - rig.low(j, "Jaw"))):
            for _ in range(3):
                need = np.zeros(n)
                for i in range(n):
                    if bad(body(i)) > 0.004:
                        a = [(bad(body(i, **turn(i, 0.5 * k))), 0.5 * k) for k in range(1, 17)]
                        need[i] = next((x for d, x in a if d <= 0), min(a)[1])
                if not need.any():
                    break
                for i, a in enumerate(even(need, 17, 4.0)):
                    if a > 0.01:
                        for ch, x in turn(i, a).items():
                            v[ch][i] = x

    # ── кадры
    def frames(self, long=None, start=0.0):
        """Кадры 60 к/с (у цикла — long секунд со start)."""
        rig = self.rig
        n = int(round((long or self.long) * FPS))
        t = start + np.arange(n + 1) / FPS
        v = self.values(t)
        body = lambda i: rig.body({ch: v[ch][i] for ch in v})  # noqa: E731
        edge = 1.0 if self.loop else np.array([smooth(x / 0.22) * smooth((self.long - x) / 0.22) for x in t])  # края клипа — общие позы, их не трогать
        # ноги на земле не вытягиваются в струну: где не хватает, тело ниже
        for _ in range(4):
            need = np.zeros(n + 1)
            for i in range(n + 1):
                body(i)
                for q in SIDES:
                    if v["ft" + q][i][1] < rig.home[q][1] + 1.2:  # стопа в воздухе может и не достать
                        need[i] = max(need[i], min((rig.stretch["LegUpper" + q] - 0.955) * 16.0, 1.6))
            if need.max() <= 0.01:
                break
            v["hip"][:, 1] -= even(np.clip(need, 0, None) * 1.2, 17, 6.0) * edge
        self.tidy(v)
        js = []
        for i in range(n + 1):
            j = body(i)
            fix = False
            for q in SIDES:  # летящая стопа и кисть не уходят под землю
                deep = rig.low(j, "Foot" + q)
                if deep < -0.03:
                    v["ft" + q][i][1] -= deep
                    fix = True
                deep = rig.low(j, "Hand" + q) - 0.03
                if deep < 0:
                    v["hg" + q][i][1] -= deep
                    v["ha" + q][i] -= exp(v["chest"][i]).T @ np.array([0, deep, 0])
                    fix = True
            if fix:
                j = body(i)
            js.append(j)
        self.v, self.t = v, t
        return rig.hang(js, v, self.free, self.stiff, self.tight)


def meet(rig, js, first=None, last=None, span=0.35):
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
                ts[i] = {k: v if at and k in HUNG else (v[0] + gap[k][0] * w, exp(gap[k][1] * w) @ v[1]) for k, v in ts[i].items()}
            w = 1 - smooth((n - 1 - i) / FPS / min(CALM, 0.6 * n / FPS))
            if at and w > 0:  # крылья и хвост в конце клипа останавливаются, а не обрываются на ходу
                ts[i].update({k: (ts[i][k][0], exp(log(g[k][1] @ ts[i][k][1].T) * w) @ ts[i][k][1]) for k in HUNG})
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
