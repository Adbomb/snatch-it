"""Клип Крысиного короля (D142 п. 14): ключевые позы → живой кадр. Числа самих движений — в ratking_moves.py.

Устроено как brute_clip.py. Ключ — целая поза (King.pose), но части тела приходят к ней не разом: таз раньше груди, голова и кисти позже
(WAVE) — движение идёт волной. Между ключами — плавно; таз, грудь и голова проходят через пружину: проскок и успокоение. Нос, усы и уши —
без пружины: у крысы они быстрые. Поверх — слои: дыхание, моргание, отдача удара. Стопы стоят намертво и переставляются шагами с перекатом.
Посох: plant — стоит низом на месте, лапа ходит вокруг него; вне plant — летит с кистью. Висящее считает ratking_body.hang. Кадры — 60 к/с.
Зависит от: ratking_body.py, beast.py (пружины — только чтение), numpy, scipy.
"""

import math

import numpy as np
from beast import even, knock, spring
from fist_rig import align, unit
from ratking_body import CHANNELS, FPS, HUNG, SIDES, exp, log, smooth
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

WAVE = {"hip": -0.1, "pel": -0.1, "chest": -0.03, "head": 0.04, "jaw": 0.02, "brow": 0.0, "fing": 0.06, "hr": 0.05, "ha": 0.03, "po": 0.03, "sh": -0.02, "tail": 0.06}
SOFT = {"hip": (2.6, 0.64), "pel": (2.8, 0.62), "chest": (2.6, 0.58), "head": (2.7, 0.62), "ha": (3.1, 0.64), "hr": (3.4, 0.64), "pad": (3.0, 0.55), "sh": (3.0, 0.5), "ear": (6.5, 0.45)}  # Гц, затухание
FEET = ("ft", "fr", "kn")


def base(ch):
    """Имя канала без стороны."""
    return ch[:-1] if ch[-1] in SIDES and ch not in CHANNELS_ONE else ch


CHANNELS_ONE = ("hip", "pel", "chest", "head", "jaw", "lid", "brow", "nose", "fing", "tail", "high", "robe")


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
    def __init__(self, rig, name, title, long, first, last=None, loop=False, events=None, wave=1.0, soft=1.0):
        """first, last — позы на краях (у цикла — одна). wave — сила волны, soft — во сколько раз мягче пружины."""
        self.rig, self.name, self.title, self.long, self.loop, self.events = rig, name, title, long, loop, events or {}
        self.first, self.last = first, last if last is not None else first
        self.wave, self.soft = wave, soft
        self.rows = {ch: [] for ch in CHANNELS}
        self.steps, self.pins, self.canes, self.adds, self.blinks, self.knocks, self.after, self.knees, self.tips = {t: [] for t in SIDES}, [], [], [], [], [], [], None, {t: [] for t in SIDES}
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

    def step(self, t, a, b, spot, yaw=None, lift=0.8, roll=14.0, land=-6.0):
        """Стопа t (L, R) переступает с a до b секунд на место spot (точка листа — щиколотка ровной стопы)."""
        self.steps[t].append((a, b, self.rig.at(spot) if len(spot) == 3 and spot[1] > 100 else np.array(spot, float), yaw, lift, roll, land))
        return self

    def tip(self, t, a, b, deg, into=0.2, out=0.25):
        """Стоящая стопа t поднимается на носок на deg градусов: с a — into секунд вверх, до b — out секунд вниз."""
        self.tips[t].append((a, b, deg, into, out))
        return self

    def pin(self, t, a, b, into=0.1, out=0.25, at=None, hand=None):
        """Кисть t упёрта с a до b секунд. at — место запястья (точка листа) и hand — поворот в мире; без них — где была в секунду a."""
        self.pins.append((t, a, b, into, out, None if at is None else self.rig.at(at), hand))
        return self

    def plant(self, a, b, spot, lean, into=0.1, out=0.2):
        """Посох стоит с a до b секунд: spot — где его низ (точка листа), lean — наклон (как rot) или функция секунды."""
        self.canes.append((a, b, into, out, self.rig.at(spot), lean if callable(lean) else lambda t: lean))
        return self

    def add(self, ch, fn):
        """Слой поверх: fn(секунда) → добавка к каналу."""
        self.adds.append((ch, fn))
        return self

    def blink(self, *times):
        self.blinks += times
        return self

    def hit(self, t, down=0.28, nod=3.0, freq=2.3, fade=0.17):
        """Отдача: тело просело и качнулось."""
        self.knocks.append((t, down, nod, freq, fade))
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
        for at, down, nod, freq, fade in self.knocks:
            k = knock(t, at, freq, fade)
            out["hip"][:, 1] -= down * k
            out["chest"][:, 0] += nod * k
            out["head"][:, 0] += 0.8 * nod * knock(t, at + 0.05, freq, fade)
            for s in SIDES:
                out["sh" + s][:, 0] -= 0.12 * k
        for ch in out:
            hz = SOFT.get(base(ch))
            if hz and len(t) > 2:
                out[ch] = (spring if self.loop else soften_in)(out[ch], step, hz[0] / self.soft, hz[1])
        for at in self.blinks:
            out["lid"][:, 0] = np.minimum(out["lid"][:, 0], [1 - bump(s, at, at + 0.2, 0.08, 0.1) for s in t])
        for fn in self.after:
            fn(out, t)
        self.feet(out, t)
        return out

    def feet(self, out, t):
        for s in SIDES:
            spot, yaw = np.array(self.first["ft" + s], float), float(self.first["fr" + s][1])
            tip0 = float(self.first["fr" + s][0])
            pos, turn = np.zeros((len(t), 3)), np.zeros((len(t), 3))
            pos[:], turn[:] = spot, (tip0, yaw, 0)
            for a, b, to, turned, lift, roll, land in sorted(self.steps[s], key=lambda q: q[0]):
                to_yaw = yaw if turned is None else turned
                last = b >= self.long - 0.02 or b == max(q[1] for q in self.steps[s])
                tip1 = float(self.last["fr" + s][0]) if last else 0.0
                up, down = a + 0.24 * (b - a), a + 0.88 * (b - a)
                if tip0:  # стопа лежала на пятке: сразу в воздух
                    up = a
                off = self.rig.foot(s, spot, roll, yaw) if not tip0 else spot
                on = self.rig.foot(s, to, land, to_yaw) if not tip1 else to
                off_tip, on_tip = tip0 if tip0 else roll, tip1 if tip1 else land
                for i, x in enumerate(t):
                    if x < a:
                        continue
                    if x < up:
                        p = roll * smooth((x - a) / (up - a))
                        pos[i], turn[i] = self.rig.foot(s, spot, p, yaw), (p, yaw, 0)
                    elif x < down:
                        k = (x - up) / (down - up)
                        e = settle(k)
                        pos[i] = off + (on - off) * e + np.array([0, lift * math.sin(math.pi * k) ** 0.95, 0])
                        turn[i] = (off_tip + (on_tip - off_tip) * smooth(k * 1.25) + 6 * math.sin(math.pi * k) * smooth(k / 0.3), yaw + (to_yaw - yaw) * e, 0)
                    elif x < b:
                        p = on_tip + ((tip1 if tip1 else 0.0) - on_tip) * smooth((x - down) / (b - down))
                        pos[i], turn[i] = (to if tip1 else self.rig.foot(s, to, p, to_yaw)), (p, to_yaw, 0)
                    else:
                        pos[i], turn[i] = to, (tip1, to_yaw, 0)
                spot, yaw, tip0 = to, to_yaw, tip1
            for a, b, deg, into, out_ in self.tips[s]:  # пятка поднимается, носок стоит
                here = np.array(self.first["ft" + s], float)
                for q in sorted(self.steps[s], key=lambda q: q[0]):
                    here = q[2] if q[1] <= a + 1e-6 else here
                for i, x in enumerate(t):
                    p = deg * smooth((x - a) / into) * (1 - smooth((x - b + out_) / out_))
                    if p > 0:
                        pos[i], turn[i] = self.rig.foot(s, here, p, turn[i][1]), (p, turn[i][1], 0)
            out["ft" + s], out["fr" + s] = pos, turn
            out["kn" + s] = np.repeat(np.array(self.first["kn" + s], float)[None], len(t), axis=0)
            if not self.loop and np.abs(self.first["kn" + s] - self.last["kn" + s]).max() > 1e-3:  # сон: колени развалены
                a, b = self.knees
                k = np.array([smooth((x - a) / (b - a)) for x in t])[:, None]
                out["kn" + s] = self.first["kn" + s] * (1 - k) + self.last["kn" + s] * k

    # ── кадры
    def frames(self, long=None, start=0.0):
        """Кадры 60 к/с (у цикла — long секунд со start)."""
        rig = self.rig
        n = int(round((long or self.long) * FPS))
        t = start + np.arange(n + 1) / FPS
        v = self.values(t)
        body = lambda i, pins=None: rig.body({ch: v[ch][i] for ch in v}, pins)
        held = {}
        for t_, a, b, into, out, at, hand in self.pins:
            i = min(max(int(round((a - start) * FPS)), 0), n)
            j = body(i)
            p, m = j["Hand" + t_]
            if at is None:  # коснулся земли: лапа ровно на ней
                p = p - np.array([0, rig.low(j, "HandL", "FingersL"), 0])
            else:
                p, m = at, m if hand is None else hand
            held.setdefault(t_, []).append((a, b, into, out, p, m))

        def pins(x):
            got = {}
            for t_, rows in held.items():
                for a, b, into, out, p, m in rows:
                    w = 1.0 if a <= x <= b else smooth((x - a + into) / into) if x < a else 1 - smooth((x - b) / out)
                    if w > 0 and w > got.get(t_, (0, 0, 0))[2]:
                        got[t_] = (p, m, w)
            for a, b, into, out, spot, lean in self.canes:
                w = 1.0 if a <= x <= b else smooth((x - a + into) / into) if x < a else 1 - smooth((x - b) / out)
                if w > 0 and w > got.get("R", (0, 0, 0))[2]:
                    p, m = rig.cane(spot(x) if callable(spot) else spot, lean(x))
                    got["R"] = (p + (0, 0.8 * math.sqrt(w * (1 - w)), 0), m, w)  # сперва вверх, потом в сторону: низ не чертит по земле
            return got

        edge = 1.0 if self.loop else np.array([smooth(x / 0.22) * smooth((self.long - x) / 0.22) for x in t])  # края клипа — общие позы, их не трогать
        # ноги не вытягиваются в струну: где не хватает, таз ниже
        need = np.zeros(n + 1)
        high = np.array([smooth((y - 5.4) / 1.0) for y in v["hip"][:, 1] + rig.pivot["Torso"][1]])  # сидящему таз не опускать
        for _ in range(3):
            for i in range(n + 1):
                body(i)
                need[i] = min(max(rig.stretch["LegUpper" + s] for s in SIDES) - 0.972, 0.12) * high[i]
            if need.max() <= 0.002:
                break
            v["hip"][:, 1] -= even(np.clip(need, 0, None) * 4.9 * 1.25, 13, 4.0) * edge
        for _ in range(0 if self.loop else 3):  # колено не уходит под землю
            knee = np.array([max(0.03 - rig.low(body(i), "LegLowerL", "LegLowerR"), 0.0) for i in range(n + 1)])
            if knee.max() < 0.04:
                break
            v["hip"][:, 1] += even(knee * 1.6, 9, 3.0) * edge
        js = []
        for i, x in enumerate(t):
            hold = pins(x)
            j = body(i, hold)
            for s, parts in (("R", ("HandR", "Scepter")), ("L", ("HandL", "FingersL"))):  # ни посох, ни лапа не уходят под землю
                deep = rig.low(j, *parts)
                if deep < -0.004:
                    p, m = j["Hand" + s]
                    hold[s] = (p + np.array([0, -deep, 0]), m, 1.0)
                    j = body(i, hold)
            js.append(j)
        self.v, self.t = v, t
        return rig.hang(js, {k: v[k] for k in ("tail", "high", "robe")})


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


def replant(rig, js, canes):
    """После сведения краёв посох, что стоит на земле, снова стоит ровно на своём месте: рука дотягивается до него заново."""
    parts = ("ArmUpperR", "ArmLowerR", "HandR")
    for i, j in enumerate(js):
        x = i / FPS
        for a, b, _, _, spot, lean in canes:
            if not a <= x <= b:
                continue
            foot = spot(x) if callable(spot) else spot
            goal, m = rig.cane(foot, lean(x))
            root, elbow = j[parts[0]][0], j[parts[1]][0]
            long = sum(np.linalg.norm(b) for b in rig.bones[parts[0]][2:])
            for _ in range(12):  # не достаёт — посох клонится к плечу, низ стоит
                far = np.linalg.norm(goal - root) / long
                if far <= 0.945:
                    break
                near = foot + unit(root + (goal - root) * 0.94 / far - foot) * np.linalg.norm(rig.pole)
                goal, m = near, align(goal - foot, near - foot) @ m
            way = (j[parts[2]][0] - root) / np.linalg.norm(j[parts[2]][0] - root)
            pole = elbow - root - way * ((elbow - root) @ way)  # локоть смотрит туда же
            ru, rl, _ = rig.two(j["Torso"][1], root, goal, pole, parts[0])
            low = root + ru @ (rig.pivot[parts[1]] - rig.pivot[parts[0]])
            wrist = low + rl @ (rig.pivot[parts[2]] - rig.pivot[parts[1]])
            j[parts[0]], j[parts[1]], j[parts[2]] = (root, ru), (low, rl), (wrist, m)
            j["Scepter"] = (wrist + m @ (rig.pivot["Scepter"] - rig.pivot["HandR"]), m)
            j["Tassels"] = (j["Scepter"][0] + m @ (rig.pivot["Tassels"] - rig.pivot["Scepter"]), j["Tassels"][1])
    return js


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


def calm(row, sigma):
    return gaussian_filter1d(row, sigma, axis=0, mode="nearest")
