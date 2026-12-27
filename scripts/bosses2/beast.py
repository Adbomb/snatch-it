"""Живое тело зверя (D142 п. 10): общий генератор движений для боссов с гибким телом — пёс, потом Йети и Дракон.

Поза собирается от груди (Torso — её дорожка берётся готовой): таз, шея и голова, плечи, руки и ноги из трёх звеньев, хвост из
двух, уши, цепи. Движение складывается слоями:
  drive   — «волна»: одно движение тела в градусах; таз получает его раньше груди, голова и плечи — позже (LEAD);
  spine   — сгиб спины (таз относительно груди): минус — свернулся, плюс — прогнулся;
  spring  — каждая дорожка проходит через пружину: плавный разгон, проскок 12 %, успокоение около 0,3 с;
  knock   — отдача после удара: затухающее качание с мига касания;
  follow  — уши, хвост, кисти и ступни в воздухе — на своих пружинах: отстают, перелетают, докачиваются;
  опора   — кулак и ступня на земле стоят намертво, двигаются плечо, локоть и запястье над ними.
Время — секунды показа T; остановки на ударах (holds) вырезаются (Clock), чтобы пружины не «дёргались» после них.
Оси Roblox: X — левый бок, Y — вверх, Z — вперёд; повороты-добавки — вектор (наклон носом вниз, поворот влево, крен) в градусах.
Зависит от: fist_rig.py, numpy, scipy. Числа исполнения — в dog_flex_*.py.
"""

import json
import math
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fist_rig import DOWN, ROOT, SIDES, Rig, about, align, angle, frame, mat, quat, smooth, soften, unit  # noqa: E402,F401

FPS = 60
LEAD = {"pelvis": 0.065, "chest": 0.0, "shoulder": -0.05, "head": -0.075}  # с: насколько раньше груди приходит волна


# ── повороты ────────────────────────────────────────────────────────────────────────────────────────────────────────
def exp(v):
    """Вектор поворота, градусы → матрица."""
    a = float(np.linalg.norm(v))
    return np.eye(3) if a < 1e-6 else about(v, a)


def log(m):
    """Матрица → вектор поворота, градусы. Угол — по atan2: arccos на неровной от округления матрице врёт до 0,4° у нуля."""
    v = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    s, c = np.linalg.norm(v), np.trace(m) - 1
    if s < 1e-4:
        if c > 0:  # почти нет поворота
            return v / 2 * (180 / math.pi)
        w, q = np.linalg.eigh((m + m.T) / 2)  # почти полный оборот
        return q[:, int(np.argmax(w))] * 180.0
    return v / s * math.degrees(math.atan2(s, c))


def mixr(a, b, k):
    """Поворот между a и b."""
    return a if k <= 0 else b if k >= 1 else exp(log(b @ a.T) * k) @ a


def cap(v, limit):
    """Мягкий предел вектора: до 0,7 предела — как есть, дальше всё медленнее."""
    a = float(np.linalg.norm(v))
    free = 0.7 * limit
    return v if a <= free else v / a * (free + (limit - free) * (1 - math.exp(-(a - free) / (limit - free))))


# ── время ───────────────────────────────────────────────────────────────────────────────────────────────────────────
class Clock:
    """T (секунды показа) ↔ время тела: остановки на ударах вырезаны."""

    def __init__(self, holds=()):
        self.holds = [tuple(h) for h in holds]

    def body(self, t):
        t = np.asarray(t, float)
        return t - sum(np.clip(t - a, 0, d) for a, d in self.holds)


def keys(rows, t, clock=None):
    """Дорожка по ключам [(T, значение)…]: плавно, без проскоков (PCHIP); за краями — крайние значения."""
    x = np.array([r[0] for r in rows], float)
    y = np.array([r[1] for r in rows], float)
    if clock:
        x, t = clock.body(x), clock.body(t)
    if len(rows) == 1:
        return np.repeat(y, len(t), axis=0)
    return PchipInterpolator(x, y)(np.clip(t, x[0], x[-1]))


def spring(x, step, freq=3.8, damp=0.55, lead=True):
    """Вторая степень: x — цель по кадрам, step — шаг кадра (с). freq — Гц, damp 0,55 — проскок 12 %. lead — вернуть
    запаздывание пружины: движение приходит вовремя."""
    x = np.asarray(x, float)
    w = 2 * math.pi * freq
    y, v = x[0].copy() if x.ndim > 1 else float(x[0]), 0.0
    out = np.empty_like(x)
    lag = 2 * damp / w if lead else 0.0
    if lag:
        at = np.cumsum(step)
        x = np.array([np.interp(at + lag, at, c) for c in x.T]).T if x.ndim > 1 else np.interp(at + lag, at, x)
        y = x[0].copy() if x.ndim > 1 else float(x[0])
    for i in range(len(x)):
        for _ in range(4):
            h = step[i] / 4
            v = v + (w * w * (x[i] - y) - 2 * damp * w * v) * h
            y = y + v * h
        out[i] = y
    return out


def knock(t, at, freq=2.6, fade=0.16):
    """Отдача: 0 до мига at, потом качание с размахом 1, гаснет за fade·3."""
    s = np.clip(np.asarray(t) - at, 0, None)
    k = np.sin(2 * math.pi * freq * s) * np.exp(-s / fade)
    top = math.exp(-0.25 / freq / fade)
    return k / top


def sway(t, freq, phase=0.0):
    return np.sin(2 * math.pi * (freq * np.asarray(t) + phase))


def even(values, wide, sigma):
    """Поправка заранее и плавно: не меньше нужной."""
    return gaussian_filter1d(maximum_filter1d(np.asarray(values, float), wide, mode="nearest"), sigma, mode="nearest")


def follow(goal, step, freq, damp, limit, force=None, axis=None, gain=0.0, ease=0.55):
    """Деталь на пружине: goal — куда её ставит родитель (матрицы по кадрам), ответ отстаёт и докачивается, но не дальше limit
    градусов. force — ускорение точки крепления (стады/с²), axis — направление детали в покое: инерция при толчках."""
    w = 2 * math.pi * freq
    r, spin, out = goal[0], log(goal[1] @ goal[0].T) / step[1] if len(goal) > 1 else np.zeros(3), []
    for i, g in enumerate(goal):
        was = goal[i - 1] if i else g
        turn = log(g @ was.T)
        rate = turn / step[i]
        for s in range(4):
            h = step[i] / 4
            now = exp(turn * (s + 1) / 4) @ was
            err = log(now @ r.T)
            acc = err * w * w + (rate * ease - spin) * 2 * damp * w
            if force is not None and gain:
                acc = acc - np.cross(r @ axis, force[i]) * gain
            spin = spin + acc * h
            r = exp(spin * h) @ r
            err = log(r @ now.T)
            size = np.linalg.norm(err)
            if size > limit * 0.7:
                r = exp(cap(err, limit)) @ now
                if size > limit:
                    way = err / size
                    spin = spin - way * max(way @ (spin - rate), 0)
        out.append(r)
    return out


# ── тело ────────────────────────────────────────────────────────────────────────────────────────────────────────────
class Beast(Rig):
    """Скелет с тазом, шеей, кистями и стопами. Концы рук и ног — из поз прежнего скелета."""

    ENDS = {"F": "FHand", "B": "BFoot"}

    def __init__(self, name, old):
        with open(os.path.join(ROOT, "assets", "models", f"{name}.rig.json"), encoding="utf-8") as f:
            self.data = json.load(f)
        with open(os.path.join(ROOT, "assets", "models", f"{old}.poses.json"), encoding="utf-8") as f:
            more = json.load(f)
        parts = self.data["parts"]
        self.name, self.order = name, self.data["order"]
        self.parent = {n: parts[n]["parent"] for n in self.order}
        self.pivot = {n: np.array(parts[n]["pivot"]) for n in self.order}
        self.hull = {n: np.array(parts[n]["hull"]) for n in self.order}
        self.lids = {t: np.array(v) for t, v in more["lids"].items()}
        self.keys = [k + t for k in "FB" for t, _ in SIDES]
        self.tip, self.bones = {}, {}
        for key in self.keys:
            up, low, end = self.names(key)
            self.tip[end] = self.pivot[low] + np.array(more["tips"][low]) - self.pivot[end]
            a, b = self.pivot[low] - self.pivot[up], self.pivot[end] - self.pivot[low]
            n = unit(np.cross(a, self.pivot[low] + np.array(more["tips"][low]) - self.pivot[low]))
            self.bones[key] = (np.linalg.norm(a), np.linalg.norm(b), frame(a, n), frame(b, n))
        self.poses = {k: {n: (np.array(v[:3]), np.array(v[3:]).reshape(3, 3)) for n, v in p.items()} for k, p in more["poses"].items()}

    def names(self, key):
        k, t = key
        return k + "Upper" + t, k + "Lower" + t, self.ENDS[k] + t

    def root(self, j, key, size, move=None):
        up = key[0] + "Upper" + key[1]
        p, m = j[self.parent[up]]
        off = self.pivot[up] - self.pivot[self.parent[up]]
        return p + m @ ((off if move is None else off + move) * size)

    def reach(self, j, key, tip, hand, pole, twist=(0.0, 0.0), size=1.0, move=None):
        """Рука или нога: кончик — в tip, кисть повёрнута hand (мир), локоть — в сторону pole. move — плечо поднято (стады)."""
        up, low, end = self.names(key)
        root = self.root(j, key, size, move)
        a, b, fa, fb = self.bones[key]
        a, b = a * size, b * size
        goal = tip - hand @ self.tip[end] * size
        way = goal - root
        far = np.linalg.norm(way)
        d = min(max(soften(far, a + b), abs(a - b) * 1.05), (a + b) * 0.995)
        way = way / max(far, 1e-6)
        side = unit(pole - way * (pole @ way))
        q = (a * a - b * b + d * d) / (2 * d)
        elbow = root + way * q + side * math.sqrt(max(a * a - q * q, 0))
        n = np.cross(side, way)
        wrist = root + way * d
        ru, rl = frame(elbow - root, n) @ fa.T, frame(wrist - elbow, n) @ fb.T
        if twist[0]:
            ru = about(elbow - root, twist[0]) @ ru
        if twist[1]:
            rl = about(wrist - elbow, twist[1]) @ rl
        j[up], j[low], j[end] = (root, ru), (elbow, rl), (wrist, hand)
        return far / (a + b)

    def body(self, chest, pelvis, head, neck=0.42, size=1.0, limit=(17.0, 48.0)):
        """Грудь (место, поворот), таз (добавка к груди, градусы), голова (поворот в мире). Шея берёт долю neck поворота
        головы от груди, но не больше limit[0] градусов."""
        j = {"Torso": chest}
        self.child(j, "Pelvis", exp(cap(np.asarray(pelvis, float), 36.0)), size=size)
        rel = log(chest[1].T @ head)
        bend = cap(rel * neck, limit[0])
        self.child(j, "Neck", exp(bend), size=size)
        rest = cap(log(exp(bend).T @ exp(rel)), limit[1])
        self.child(j, "Head", exp(rest), size=size)
        return j

    def hang(self, j, t, d, floor=None, size=1.0):
        """Цепь t вдоль d (мир), крепится к шее: не назад в грудь и не ниже пола — ложится на него вперёд и наружу."""
        name, s = "Chain" + t, dict(SIDES)[t]
        body, neck = j["Torso"][1], j[self.parent[name]][1]
        inner = body.T @ d
        inner[2], inner[0] = max(inner[2], 0.0), max(inner[0] * s, -0.05) * s
        d = body @ unit(inner)
        out = about((0, 1, 0), s * 35) @ np.array([0.0, 0.0, 1.0])
        out = unit(out - d * (out @ d))

        def put(deg):
            a = math.radians(deg)
            self.child(j, name, align(DOWN, neck.T @ (d * math.cos(a) + out * math.sin(a))), size=size)
            return self.low(j, name, size)

        if floor is not None and put(0.0) < floor:
            lo, hi = 0.0, 100.0
            for _ in range(12):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if put(mid) < floor else (lo, mid)
            put(hi)
        else:
            put(0.0)
        return j[name][1] @ DOWN


# ── меры ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def speeds(js, name, step, parent=None):
    """°/с по кадрам (первый — nan): в мире или от родителя."""
    out = [math.nan]
    for i in range(1, len(js)):
        a, b = (js[k][name][1] if parent is None else js[k][parent][1].T @ js[k][name][1] for k in (i - 1, i))
        out.append(float(np.linalg.norm(log(a.T @ b))) / step[i])
    return np.array(out)


def still(row, mask, limit=12.0):
    """Доля времени (%), когда медленнее limit °/с."""
    row = row[mask & ~np.isnan(row)]
    return 100.0 * float((row < limit).mean()) if len(row) else 0.0
