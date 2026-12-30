"""Живое тело Йети (босс 5, D142 п. 16): скелет из 31 части, позы в точках листа, руки и ноги к точке, мех, хвост и борода на пружинах.

Кадр тела — числа каналов (CHANNELS): таз, грудь, шея и голова повёрнуты в мире, поэтому голова держит взгляд, когда тело качается. Кисть
задана местом относительно груди (ha) или на земле (hg), hw — на сколько она стоит на земле; fc — на сколько сжаты пальцы и большой палец;
стопа — местом на земле. Борода, меховой фартук, хвост и уши — пружины по времени. Свечение (gl) — трещины груди, пасть, трещины рук.
Позы пишутся теми же числами, что в scripts/blender/bosses2/yeti2_poses.py: точка листа — (отступ, столбец вида сбоку, строка), поворот —
(носом вниз, верхом к левому боку, лицом к левому боку), градусы. Сами кадры — в осях Roblox: X — левый бок, Y — вверх, Z — вперёд, стады.
Solid — выпуклые куски частей: на сколько одна часть вошла в другую.
Устройство — по образцу dragon_body.py (копия: чужой файл правит другой чат).
Зависит от: beast.py и fist_rig.py (повороты, пружины — только чтение), assets/models/Boss5Yeti2.rig.json и .solid.json (yeti2_export.py).
"""

import json
import math
import os
import sys

import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast import FPS, cap, even, exp, follow, log  # noqa: E402,F401
from fist_rig import DOWN, ROOT, about, quat, smooth, unit  # noqa: E402,F401

MODEL = os.path.join(ROOT, "assets", "models", "Boss5Yeti2")
CY, GROUND, KP = 1560.0, 1055.0, 0.0172  # ось листа, земля, стадов на точку (yeti2_forms)
SIDES = ("L", "R")
SIGN = {"L": 1.0, "R": -1.0}
HUNG = ("Beard", "SkirtF", "TailA", "TailB", "EarL", "EarR")
SHUT, REACH, LEG = -41.0, 0.93, 0.975  # пасть закрыта; с какой доли длины рука и нога тянутся мягко
TUCK = np.array([0.0, 14.0, -15.0])  # веко в покое спрятано под бровью: сдвиг в точках листа (yeti2.TUCK)
CURL = (38.0, 24.0)  # градусов на единицу сжатия: пальцы, большой палец
CHANNELS = {"hip": 3, "pel": 3, "chest": 3, "neck": 3, "head": 3, "jaw": 1, "lid": 1, "brow": 2, "gl": 3, "bd": 3, "sk": 3, "t1": 3, "t2": 3}
for _t in SIDES:
    CHANNELS |= {"ha" + _t: 3, "hr" + _t: 3, "hg" + _t: 3, "hq" + _t: 3, "hw" + _t: 1, "po" + _t: 3, "ft" + _t: 3, "fr" + _t: 3, "kn" + _t: 3, "sh" + _t: 1, "fc" + _t: 2, "er" + _t: 3}


def RX(a):
    return about((1, 0, 0), a)


def RY(a):
    return about((0, 1, 0), a)


def RZ(a):
    return about((0, 0, 1), a)


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот позы: x — носом вниз, y — верхом к левому боку, z — лицом к левому боку."""
    return RY(z) @ RZ(-y) @ RX(x)


def bl(v):
    """Направление в осях модели (Blender) → оси Roblox."""
    return np.array([v[0], v[2], -v[1]], float)


def hand(up, out=0.0, turn=0.0):
    """Кисть в мире: up — насколько поднята вперёд (0 — пальцы вниз, 90 — вперёд, 150 — вверх), out — наклон пальцев к левому боку, turn — вокруг вертикали."""
    return rot(-up, out, turn)


def yaw_of(m):
    f = m @ np.array([0.0, 0.0, 1.0])
    return math.degrees(math.atan2(f[0], f[2]))


def frame(d, side):
    """Оси звена: вдоль, в сторону сустава, поперёк — звено не прокручивается вокруг себя."""
    d = unit(d)
    side = unit(side - d * (side @ d))
    return np.stack((d, side, np.cross(d, side)), 1)


def bend_of(a, b):
    """Куда в покое смотрит сустав, если глядеть вдоль звена a."""
    a = unit(a)
    return -(b - a * (b @ a))


def soften(length, full, reach=REACH):
    """Длина руки или ноги: до доли reach — как есть, дальше — всё медленнее, до полной не доходит."""
    k, free = length / full, 0.997 - reach
    return length if k <= reach else full * (reach + free * (1 - math.exp(-(k - reach) / free)))


# ── куски частей ──────────────────────────────────────────────────────────────────────────────────────────────────────
@njit(cache=True, fastmath=True)
def deepest(p, eq, start, cen, rad, gap):
    """Для каждой точки — на сколько она внутри самого глубокого куска (куски раздуты на gap)."""
    out = np.zeros(len(p))
    for i in range(len(p)):
        x, y, z = p[i]
        for k in range(len(start) - 1):
            dx, dy, dz = x - cen[k, 0], y - cen[k, 1], z - cen[k, 2]
            far = rad[k] + gap
            if dx * dx + dy * dy + dz * dz > far * far:
                continue
            m = -1e9
            for e in range(start[k], start[k + 1]):
                d = eq[e, 0] * x + eq[e, 1] * y + eq[e, 2] * z + eq[e, 3] - gap
                if d > m:
                    m = d
                    if m >= -out[i]:
                        break
            if -m > out[i]:
                out[i] = -m
    return out


class Solid:
    """Части — наборы выпуклых кусков; точки — вершины и середины граней крупнее step стадов."""

    def __init__(self, path=MODEL + ".solid.json", step=1.3):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.body, self.pts = {}, {}
        for n, part in data["parts"].items():
            rows, co = [], np.array(part["v"])
            for key, ids in part["pieces"]:
                p = co[ids]
                try:
                    q = ConvexHull(p).equations
                except Exception:  # плоский кусок
                    continue
                rows.append((q, p.mean(0), np.linalg.norm(p - p.mean(0), axis=1).max()))
            if rows:
                self.body[n] = (np.concatenate([r[0] for r in rows]), np.cumsum([0] + [len(r[0]) for r in rows]), np.array([r[1] for r in rows]), np.array([r[2] for r in rows]))
            out = []
            for tri in co[np.array(part["tris"])]:
                m = max(1, int(np.linalg.norm(np.roll(tri, 1, 0) - tri, axis=1).max() / step))
                out += [tri[0] + (tri[1] - tri[0]) * a / m + (tri[2] - tri[0]) * b / m for a in range(m + 1) for b in range(m + 1 - a)]
            self.pts[n] = np.unique(np.round(np.array(out), 2), axis=0)

    def world(self, j, n):
        p, m = j[n]
        return self.pts[n] @ m.T + p

    def deep(self, pts, j, n, gap=0.0):
        """На сколько точки мира вошли в часть n."""
        p, m = j[n]
        return deepest((pts - p) @ m, *self.body[n], gap) if n in self.body else np.zeros(len(pts))


# ── тело ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
class Yeti:
    def __init__(self, path=None):
        with open(path or os.environ.get("YETI_RIG") or MODEL + ".rig.json", encoding="utf-8") as f:
            data = json.load(f)
        parts = data["parts"]
        self.data, self.order, self.size = data, data["order"], data["size"]
        self.parent = {n: parts[n]["parent"] for n in self.order}
        self.pivot = {n: np.array(parts[n]["pivot"]) for n in self.order}
        self.hull = {n: np.array(parts[n]["hull"]) for n in self.order}
        self.middle = {n: np.array(parts[n]["center"]) for n in self.order}
        self.k = KP * self.size  # стадов на точку листа
        self.bones = {}
        for t in SIDES:
            for up, low, end in (("ArmUpper", "ArmLower", "Hand"), ("LegUpper", "LegLower", "Foot")):
                a, b = self.pivot[low + t] - self.pivot[up + t], self.pivot[end + t] - self.pivot[low + t]
                self.bones[up + t] = (a, b, frame(a, bend_of(a, b)), frame(b, bend_of(b, -a)))
        self.home = {t: self.pivot["Foot" + t] for t in SIDES}
        self.rolls = {t: self._roll("Foot" + t) for t in SIDES}
        self.stretch = {}
        self.solid = None

    # ── точки
    def grip(self, t, hand, curl):
        """Нижняя точка кисти с пальцами, стады от запястья: hand — поворот кисти в мире, curl — сжатие пальцев и большого (градусы)."""
        s, p0, out = SIGN[t], self.pivot["Hand" + t], []
        for n, r in (("Hand", np.eye(3)), ("Fingers", rot(0, curl[0] * s)), ("Thumb", rot(0, -curl[1] * s))):
            p = self.pivot[n + t] - p0 + self.hull[n + t] @ r.T
            out.append(float((p @ hand.T)[:, 1].min()))
        return min(out)

    def at(self, p):
        """Точка листа → место, стады."""
        return np.array([p[0] * self.k, (GROUND - p[2]) * self.k, (CY - p[1]) * self.k])

    def child(self, j, n, r):
        p, m = j[self.parent[n]]
        j[n] = (p + m @ (self.pivot[n] - self.pivot[self.parent[n]]), m @ r)

    def low(self, j, *names):
        """Нижняя точка частей."""
        return min(float((self.hull[n] @ j[n][1].T)[:, 1].min() + j[n][0][1]) for n in names)

    def two(self, base, root, goal, pole, up):
        """Два звена к точке goal, сустав — в сторону pole (мир): повороты звеньев в мире."""
        a, b, fa, fb = self.bones[up]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        way = goal - root
        far = np.linalg.norm(way)
        d = min(max(soften(far, la + lb, LEG if up.startswith("Leg") else REACH), abs(la - lb) + 1e-3), (la + lb) * 0.999)
        way = way / max(far, 1e-9)
        side = unit(pole - way * (pole @ way))
        q = (la * la - lb * lb + d * d) / (2 * d)
        knee = way * q + side * math.sqrt(max(la * la - q * q, 0))
        self.stretch[up] = far / (la + lb)
        return frame(knee, side) @ fa.T, frame(way * d - knee, side) @ fb.T

    def _roll(self, foot):
        """Перекат стопы: наклон (носком вверх — минус) → сдвиг щиколотки (вперёд, вверх), когда подошва катится без скольжения."""
        pts = self.hull[foot]
        base, h = pts[:, 1].min(), 0.25
        out = {0: (0.0, 0.0)}
        for way in (1, -1):
            z, y, a = 0.0, 0.0, 0.0
            for i in range(1, 221):
                n = (pts @ RX(a).T)[:, 1] + y
                p = pts @ RX(a).T
                edge = np.where(n < n.min() + 0.012)[0]
                v = pts[edge[np.argmax(way * p[edge, 2])]]  # катится через точку, что впереди по ходу
                was = RX(a) @ v + np.array([0, y, z])
                a += way * h
                now = RX(a) @ v + np.array([0, y, z])
                z, y = z + was[2] - now[2], y + was[1] - now[1]
                y += base - ((pts @ RX(a).T)[:, 1].min() + y)
                out[way * i] = (z, y)
        ks = sorted(out)
        return np.array([k * h for k in ks]), np.array([out[k][0] for k in ks]), np.array([out[k][1] for k in ks])

    def foot(self, t, spot, pitch=0.0, yaw=0.0):
        """Щиколотка стоящей стопы: spot — её место, когда подошва лежит ровно; pitch — перекат на пальцы (плюс) или на пятку."""
        x, z, y = self.rolls[t]
        return np.asarray(spot, float) + RY(yaw) @ np.array([0.0, np.interp(pitch, x, y), np.interp(pitch, x, z)])

    # ── поза в числах листа → каналы
    def pose(self, pel=(0, 0, 0), move=(0, 0, 0), torso=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=-12.0, lid=1.0, brow=(0.0, 0.0), feet=None, arms=None,
             curl=0.0, beard=(0, 0, 0), skirt=(0, 0, 0), tail=((0, 0, 0),) * 2, ears=(0, 0, 0), glow=(1.0, 1.0, 1.0), plant=0.0, lift=0.0, knee=0.35):
        """Как yeti2_poses.pose, но от таза: повороты — от родителя. move — таз (вбок, назад, вниз), feet — {сторона: (щиколотка, (наклон, поворот))},
        arms — {сторона: (запястье, куда локоть или None, (up, out, turn) для hand)}, plant — кулак или ладонь стоит на земле ({сторона: 0…1} или
        число), curl — на сколько сжаты пальцы (число или {сторона: число}), tail — корень и конец хвоста; knee — на сколько колени разведены (или пара: в стороны, вверх); glow — свет груди, пасти, рук."""
        base = rot(*pel)
        out, up = knee if isinstance(knee, (tuple, list)) else (knee, 0.1)
        chest = base @ rot(*torso)
        nape = chest @ rot(*neck)
        c = {"hip": np.array([move[0], -move[2], -move[1]]) * self.k, "pel": log(base), "chest": log(chest), "neck": log(nape), "head": log(nape @ rot(*head)), "jaw": [jaw], "lid": [lid], "brow": brow, "gl": glow,
             "bd": log(rot(*beard)), "sk": log(rot(*skirt)), "t1": log(rot(*tail[0])), "t2": log(rot(*tail[1]))}
        p = self.pivot["Pelvis"] + c["hip"] + base @ (self.pivot["Torso"] - self.pivot["Pelvis"])
        for t in SIDES:
            s = SIGN[t]
            goal, elbow, palm = arms[t]
            goal, palm = self.at(goal), hand(*palm)
            stand = plant.get(t, 0.0) if isinstance(plant, dict) else plant
            fist = curl.get(t, 0.0) if isinstance(curl, dict) else curl
            c["fc" + t] = np.array(CURL) * fist
            if stand:  # кисть на земле — ровно на земле
                goal[1] = 0.04 - self.grip(t, palm, c["fc" + t])
            c["ha" + t], c["hr" + t], c["hg" + t], c["hq" + t] = chest.T @ (goal - p), log(chest.T @ palm), goal, log(palm)
            c["hw" + t], c["po" + t] = [stand], chest.T @ bl(elbow or (s, 0.6, 0.1))
            ankle, turn = feet[t]
            c["ft" + t], c["fr" + t], c["kn" + t], c["sh" + t] = self.at((ankle[0], ankle[1], 1008)), (turn[0], turn[1], 0.0), bl((out * s, -1, up)), [lift]
            if turn[0]:
                c["ft" + t] = self.foot(t, c["ft" + t], *turn)
            c["er" + t] = log(rot(ears[0], ears[1] * s, ears[2] * s))
        return {k: np.array(v, float) for k, v in c.items()}

    # ── кадр тела без того, что висит
    def body(self, c):
        """c — каналы кадра."""
        j = {"Pelvis": (self.pivot["Pelvis"] + c["hip"], exp(c["pel"]))}
        for n, up, ch in (("Torso", "Pelvis", "chest"), ("Neck", "Torso", "neck"), ("Head", "Neck", "head")):
            p, m = j[up]
            j[n] = (p + m @ (self.pivot[n] - self.pivot[up]), exp(c[ch]))
        self.child(j, "Jaw", RX(max(float(c["jaw"][0]), SHUT)))
        root, chest = j["Torso"]
        for t in SIDES:
            s = SIGN[t]
            shut = 1 - min(max(float(c["lid"][0]), 0.0), 1.0)
            self.child(j, "Lid" + t, np.eye(3))  # веко съезжает из-под брови вниз и вперёд
            p, m = j["Lid" + t]
            j["Lid" + t] = (p + m @ np.array([0.0, TUCK[2], TUCK[1]]) * self.k * shut, m)
            self.child(j, "Brow" + t, rot(float(c["brow"][0]) + 10 * shut, s * (float(c["brow"][1]) - 6 * shut)))
            # рука: место от груди или на земле; плечо чуть поднимается со вдохом
            w = smooth(min(max(float(c["hw" + t][0]), 0.0), 1.0))
            side = smooth(min(w / 0.75, 1.0))  # вбок и вперёд кулак доходит раньше, чем опускается: по земле не едет
            free = root + chest @ c["ha" + t]
            goal = free + (c["hg" + t] - free) * np.array([side, w, side]) + np.array([0, 8.0 * w * (1 - w), 0])
            palm = chest @ exp(c["hr" + t])
            palm = exp(log(exp(c["hq" + t]) @ palm.T) * smooth(min(1.6 * w, 1.0))) @ palm
            up, low, end = "ArmUpper" + t, "ArmLower" + t, "Hand" + t
            top = root + chest @ (self.pivot[up] - self.pivot["Torso"] + np.array([0, float(c["sh" + t][0]), 0]))
            ru, rl = self.two(chest, top, goal, chest @ c["po" + t], up)
            j[up], j[low] = (top, ru), (top + ru @ (self.pivot[low] - self.pivot[up]), rl)
            j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), palm)
            self.child(j, "Fingers" + t, rot(0, float(c["fc" + t][0]) * s))
            self.child(j, "Thumb" + t, rot(0, -float(c["fc" + t][1]) * s))
            # нога
            up, low, end = "LegUpper" + t, "LegLower" + t, "Foot" + t
            p, m = j["Pelvis"]
            top = p + m @ (self.pivot[up] - self.pivot["Pelvis"])
            ru, rl = self.two(m, top, c["ft" + t], c["kn" + t], up)
            j[up], j[low] = (top, ru), (top + ru @ (self.pivot[low] - self.pivot[up]), rl)
            a, y, r = c["fr" + t]
            j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), rot(a, r, y))
        return j

    # ── борода, фартук, хвост, уши
    def hang(self, js, v, free=1.0, stiff=1.0):
        """Всё, что висит, по всем кадрам js (60 к/с); v — каналы. free — как вольно качается, stiff — во сколько раз туже."""
        n, step = len(js), np.full(len(js), 1.0 / FPS)

        def pull(pts, soft=3.0):
            """Ускорение точки по кадрам, стады/с²."""
            p = gaussian_filter1d(np.array(pts), soft, axis=0, mode="nearest")
            q = np.gradient(p, 1 / FPS, axis=0) if n > 2 else p * 0
            a = np.gradient(q, 1 / FPS, axis=0) if n > 2 else p * 0
            size = np.linalg.norm(a, axis=1, keepdims=True)
            return a / np.maximum(size, 1e-9) * (260 * np.tanh(size / 260))

        def run(name, ch, freq, damp, limit, gain, ease):
            up = self.parent[name]
            off = self.pivot[name] - self.pivot[up]
            goal = [j[up][1] @ exp(v[ch][i]) for i, j in enumerate(js)]
            acc = pull([j[up][0] + j[up][1] @ off for j in js])
            for j, turn in zip(js, follow(goal, step, freq * stiff, damp, limit * free, acc, unit(self.middle[name]), gain * free, ease)):
                j[name] = (j[up][0] + j[up][1] @ off, turn)

        run("Beard", "bd", 1.9, 0.5, 14, 0.6, 0.85)
        run("SkirtF", "sk", 1.8, 0.5, 14, 0.7, 0.85)
        run("TailA", "t1", 1.7, 0.52, 18, 0.6, 0.85)
        run("TailB", "t2", 1.35, 0.42, 24, 0.9, 0.85)
        for t in SIDES:
            run("Ear" + t, "er" + t, 3.0, 0.45, 12, 0.35, 0.85)
        front = np.array([-1.0, 0.0, 0.0])  # поворот, от которого низ идёт вперёд
        self.push(js, "SkirtF", "Pelvis", front, ("LegUpperL", "LegUpperR", "LegLowerL", "LegLowerR"), 0.3, 80)
        self.push(js, "Beard", "Jaw", front, ("Torso", "ArmLowerL", "ArmLowerR", "HandL", "HandR"), 0.2, 50)
        self.push(js, "TailA", "Pelvis", -front, ("LegUpperL", "LegUpperR", "LegLowerL", "LegLowerR", "Torso"), 0.3, 40)
        self.push(js, "TailB", "Pelvis", -front, ("LegUpperL", "LegUpperR", "LegLowerL", "LegLowerR", "Torso"), 0.3, 40)
        for name in ("SkirtF", "TailA", "TailB", "Beard"):
            self.clear(js, name, 0.04)
        return js

    def push(self, js, name, up, axis, near, most, limit):
        """Часть name отходит от соседей near: поворот вокруг оси axis родителя up — наименьший, при котором вход не глубже покоя и most стадов."""
        self.solid = self.solid or Solid()
        if not hasattr(self, "calm"):
            self.calm = {}
        rest = self.body_rest()
        need = np.zeros(len(js))
        axis = np.array(axis, float)
        pts0 = self.solid.pts[name]
        for b in near:
            if (name, b) not in self.calm:
                self.calm[name, b] = float(self.solid.deep(self.solid.world(rest, name), rest, b).max())
        for i in range(0, len(js), 2):
            j = js[i]
            p0, m0, w = j[name][0], j[name][1], j[up][1] @ axis
            over = lambda a: max(float(self.solid.deep(pts0 @ (about(w, a) @ m0).T + p0, j, b).max()) - self.calm[name, b] for b in near) - most  # noqa: E731,B023
            if over(0.0) <= 0:
                continue
            row = [(over(a), a) for a in range(4, limit + 1, 4)]
            good = next((a for d, a in row if d <= 0), None)
            if good is None:  # чисто не выходит нигде — берётся лучший из поворотов
                need[i] = min(row)[1]
                continue
            lo, hi = good - 4.0, float(good)
            for _ in range(4):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if over(mid) > 0 else (lo, mid)
            need[i] = hi
        if len(js) > 2:
            need[1::2] = np.maximum(need[:-1:2], np.append(need[2::2], 0.0)[: len(need[1::2])])
        if need.max() > 0:
            for j, a in zip(js, even(need, 9, 4.0)):
                if a > 0.05:
                    self.turn_branch(j, name, about(j[up][1] @ axis, a))

    def turn_branch(self, j, name, r):
        """Повернуть часть name и всё, что на ней держится, на r (мир) вокруг её точки."""
        p0 = j[name][0]
        for n in self.order:
            q = n
            while q and q != name:
                q = self.parent[q]
            if q and n in j:
                p, m = j[n]
                j[n] = (p0 + r @ (p - p0), r @ m)

    def clear(self, js, name, gap=0.05):
        """Не уходит под землю: ложится на неё; поправка плавная по времени."""
        need, axes = np.zeros(len(js)), []
        for i, j in enumerate(js):
            p0 = j[name][0]
            far = j[name][1] @ self.middle[name]
            axes.append(np.cross(DOWN, unit(np.array([far[0], 1e-6, far[2] + 1e-6]))))
            if self.low(j, name) >= gap:
                continue
            pts = self.hull[name] @ j[name][1].T
            lo, hi = 0.0, 80.0
            for _ in range(12):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if float((pts @ about(axes[-1], mid).T)[:, 1].min()) + p0[1] < gap else (lo, mid)
            need[i] = hi
        if need.max() > 0:
            for j, axis, a in zip(js, axes, even(need, 9, 3.5)):
                if a > 0.02:
                    self.turn_branch(j, name, about(axis, a))

    def body_rest(self):
        """Модель в покое: части на своих местах, без поворотов."""
        return {n: (self.pivot[n].copy(), np.eye(3)) for n in self.order}

    # ── суставы
    def joints(self, j):
        """Кадр → сустав: (сдвиг, поворот) от покоя — Transform для игры."""
        out = {}
        for n in self.order:
            up = self.parent[n]
            p, m = j[n]
            if up is None:
                out[n] = (p - self.pivot[n], m)
            else:
                q, w = j[up]
                out[n] = (w.T @ (p - q) - (self.pivot[n] - self.pivot[up]), w.T @ m)
        return out

    def back(self, t):
        """Суставы → кадр."""
        j = {}
        for n in self.order:
            up = self.parent[n]
            p, m = t[n]
            if up is None:
                j[n] = (self.pivot[n] + p, m)
            else:
                q, w = j[up]
                j[n] = (q + w @ (self.pivot[n] - self.pivot[up] + p), w @ m)
        return j


def pack(j):
    """Кадр для Blender и показа: место и кватернион каждой части."""
    return {n: [round(float(c), 4) for c in p] + [round(float(c), 5) for c in quat(m)] for n, (p, m) in j.items()}
