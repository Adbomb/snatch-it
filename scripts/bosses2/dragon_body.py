"""Живое тело Дракона (босс 10, D142 п. 14): скелет из 36 частей, позы в точках листа, руки и ноги к точке, крылья и хвост волной.

Кадр тела — числа каналов (CHANNELS): таз, грудь, шея и голова повёрнуты в мире, поэтому голова держит взгляд, когда тело качается. Кисть
задана местом относительно груди (ha) или на земле (hg), hw — на сколько она стоит на земле; стопа — местом на земле. Крыло — веер (wg): четыре
числа dragon_skin.Fan, от разворота груди; крылья и хвост — пружины по времени, булава последней. Свечение (gl) — грудь, горло, пасть.
Позы пишутся теми же числами, что в scripts/blender/bosses2/dragon2_poses.py: точка листа — (отступ, столбец вида сбоку, строка), поворот —
(носом вниз, верхом к левому боку, лицом к левому боку), градусы. Сами кадры — в осях Roblox: X — левый бок, Y — вверх, Z — вперёд, стады.
Solid — выпуклые куски частей с мягкой кожей (dragon_skin.py): на сколько видимое в покое место одной части вошло в кусок другой.
Зависит от: dragon_skin.py, beast.py и fist_rig.py (повороты, пружины — только чтение), assets/models/Boss10Dragon2.rig.json и .solid.json (dragon2_export.py).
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
from dragon_skin import FLIP, Fan  # noqa: E402
from fist_rig import DOWN, ROOT, about, quat, smooth, unit  # noqa: E402,F401

MODEL = os.path.join(ROOT, "assets", "models", "Boss10Dragon2")
CY, GROUND, KP = 1500.0, 1060.0, 0.0165  # ось листа, земля, стадов на точку (dragon2_forms)
SIDES = ("L", "R")
SIGN = {"L": 1.0, "R": -1.0}
WING = ("WingArm", "WingFore", "Finger1", "Finger2")
TAIL = ("Tail1", "Tail2", "Tail3", "Tail4", "Club")
HUNG = tuple(n + t for n in WING for t in SIDES) + TAIL
SHUT, REACH, PAD = -24.0, 0.93, np.array([0.28, 0.18, 0.5])  # пасть закрыта; с какой доли длины рука и нога тянутся мягко; какую долю плеча повторяет наплечник (наклон, вокруг, вбок)
PAD_WAY = np.array([0.45, 4.5, 1.32])  # куда наплечник отходит от груди, когда рука поворачивается на 100° (вбок, вверх, вперёд, стады): иначе кант режет грудь
JAW_WAY = np.array([0.0, -0.866, 0.5])  # куда отвисает челюсть: так она обходит уступ горла на любом наклоне головы
CHANNELS = {"hip": 3, "pel": 3, "chest": 3, "neck": 3, "head": 3, "jaw": 1, "js": 1, "lid": 1, "brow": 2, "gl": 3} | {f"t{i}": 3 for i in range(1, 6)}
for _t in SIDES:
    CHANNELS |= {"ha" + _t: 3, "hr" + _t: 3, "hg" + _t: 3, "hq" + _t: 3, "hw" + _t: 1, "po" + _t: 3, "ft" + _t: 3, "fr" + _t: 3, "kn" + _t: 3, "sh" + _t: 1}
    CHANNELS["wg" + _t] = 4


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


def claw(up, out=0.0, turn=0.0):
    """Кисть в мире: up — насколько поднята (0 — пальцы вниз, 65 — ладонь на земле, 90 — вперёд, 150 — вверх, когтями к зрителю)."""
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


def soften(length, full):
    """Длина руки или ноги: до REACH — как есть, дальше — всё медленнее, до полной не доходит."""
    k, free = length / full, 0.995 - REACH
    return length if k <= REACH else full * (REACH + free * (1 - math.exp(-(k - REACH) / free)))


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


@njit(cache=True, fastmath=True)
def bent(co, idx, w, p, m):
    """Вершины с мягкой кожей: p, m — место и поворот каждой из костей (место уже за вычетом точки покоя)."""
    out = np.zeros_like(co)
    for i in range(len(co)):
        for k in range(4):
            a = w[i, k]
            if a > 0:
                b = idx[i, k]
                for r in range(3):
                    out[i, r] += a * (m[b, r, 0] * co[i, 0] + m[b, r, 1] * co[i, 1] + m[b, r, 2] * co[i, 2] + p[b, r])
    return out


@njit(cache=True, fastmath=True)
def sides(v, face, group, at):
    """Плоскости граней кусков; середины и радиусы кусков: group — номера вершин подряд, at — границы."""
    eq, cen, rad = np.zeros((len(face), 4)), np.zeros((len(at) - 1, 3)), np.zeros(len(at) - 1)
    for i in range(len(face)):
        a, b, c = v[face[i, 0]], v[face[i, 1]], v[face[i, 2]]
        x, y, z = b - a, c - a, np.zeros(3)
        z[0], z[1], z[2] = x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]
        n = max(math.sqrt(z[0] ** 2 + z[1] ** 2 + z[2] ** 2), 1e-9)
        eq[i, 0], eq[i, 1], eq[i, 2] = z[0] / n, z[1] / n, z[2] / n
        eq[i, 3] = -(eq[i, 0] * a[0] + eq[i, 1] * a[1] + eq[i, 2] * a[2])
    for k in range(len(at) - 1):
        for i in range(at[k], at[k + 1]):
            cen[k] += v[group[i]]
        cen[k] /= at[k + 1] - at[k]
        for i in range(at[k], at[k + 1]):
            d = v[group[i]] - cen[k]
            rad[k] = max(rad[k], d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
        rad[k] = math.sqrt(rad[k])
    return eq, cen, rad


@njit(cache=True, fastmath=True)
def close(p, cen, rad):
    """Номера точек, которые вообще рядом с частью: внутри общей коробки её кусков."""
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for k in range(len(cen)):
        for r in range(3):
            lo[r], hi[r] = min(lo[r], cen[k, r] - rad[k]), max(hi[r], cen[k, r] + rad[k])
    out = np.zeros(len(p), np.int64)
    n = 0
    for i in range(len(p)):
        if lo[0] < p[i, 0] < hi[0] and lo[1] < p[i, 1] < hi[1] and lo[2] < p[i, 2] < hi[2]:
            out[n] = i
            n += 1
    return out[:n]


class Solid:
    """Части — наборы выпуклых кусков с мягкой кожей; точки — вершины и середины граней крупнее step стадов, которые в покое снаружи."""

    def __init__(self, rig, path=MODEL + ".solid.json", step=1.3):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        num = {n: i for i, n in enumerate(rig.order)}
        self.order, self.pivots = rig.order, np.array([rig.pivot[n] for n in rig.order])
        self.co, self.idx, self.w, self.bones, self.face, self.start, self.group, self.spot, self.lump = {}, {}, {}, {}, {}, {}, {}, {}, {}
        for n, part in data["parts"].items():
            co = np.array(part["v"]) + rig.pivot[n]
            idx, w = np.zeros((len(co), 4), int), np.zeros((len(co), 4))
            for i, row in enumerate(part["hold"]):
                for k, (b, a) in enumerate(row):
                    idx[i, k], w[i, k] = num[b], a
            self.co[n], self.idx[n], self.w[n] = co, idx, w
            self.bones[n] = sorted({int(i) for i in idx[w > 0]})
            face, start, group, of, tri = [], [0], [], np.zeros(len(co), int), np.array(part["tris"])
            for k, (key, ids) in enumerate(part["pieces"]):
                of[ids] = k
                if key == "web":  # перепонка сама ничего не режет: тонкая, считаются только её точки
                    continue
                q = co[ids]
                try:
                    h = ConvexHull(q)
                except Exception:  # плоский кусок
                    continue
                t = h.simplices.copy()
                out = np.einsum("ij,ij->i", np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]), h.equations[:, :3]) < 0
                t[out] = t[out][:, ::-1]
                face.append(np.array(ids)[t])
                start.append(start[-1] + len(t))
                group.append(np.array(ids))
            if face:
                self.face[n], self.start[n] = np.concatenate(face), np.array(start)
                self.group[n] = np.concatenate(group), np.cumsum([0, *(len(g) for g in group)])
            a, b, c = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
            long = np.maximum.reduce([np.linalg.norm(p - q, axis=1) for p, q in ((a, b), (b, c), (c, a))])
            ids, bar = [], []
            for t, m in zip(tri, np.maximum(1, (long / step).astype(int))):
                for x in range(m + 1):
                    for y in range(m + 1 - x):
                        ids.append(t)
                        bar.append((1 - (x + y) / m, x / m, y / m))
            ids, bar = np.array(ids), np.array(bar)
            _, one = np.unique(np.round(np.einsum("nk,nkj->nj", bar, co[ids]), 2), axis=0, return_index=True)
            self.spot[n], self.lump[n] = (ids[one], bar[one]), of[ids[one][:, 0]]
        rest = rig.body_rest()
        shape = {n: self.shape(rest, n) for n in self.face}
        for n, (ids, bar) in self.spot.items():  # спрятанное в покое не считается: его никто не видит
            pts, out = self.world(rest, n), np.ones(len(ids), bool)
            for b, q in shape.items():
                if b != n:
                    out &= deepest(pts, *q, 0.0) < 0.12
            hold = np.zeros(len(self.co[n]))
            for k in range(4):
                hold += self.w[n][:, k] * np.isin(self.idx[n][:, k], [num["Torso"], num["Pelvis"]])
            web = n.startswith("WingFore") & (np.einsum("nk,nk->n", bar, hold[ids]) > 0.12)  # край перепонки прикреплён к боку
            self.spot[n], self.lump[n] = (ids[out & ~web], bar[out & ~web]), self.lump[n][out & ~web]
        self.calm = {}
        self.rest = {n: (self.world(rest, n), {}) for n in self.spot}
        self.still = shape

    def verts(self, j, n):
        """Вершины части в кадре j, мир."""
        p, m = np.zeros((len(self.order), 3)), np.zeros((len(self.order), 3, 3))
        for i in self.bones[n]:
            p[i], m[i] = j[self.order[i]]
            p[i] = p[i] - m[i] @ self.pivots[i]
        return bent(self.co[n], self.idx[n], self.w[n], p, m)

    def world(self, j, n):
        """Видимые точки части в мире."""
        ids, bar = self.spot[n]
        return np.einsum("nk,nkj->nj", bar, self.verts(j, n)[ids])

    def shape(self, j, n):
        """Куски части в кадре: грани (плоскости), границы кусков, середины и радиусы."""
        eq, cen, rad = sides(self.verts(j, n), self.face[n], *self.group[n])
        return eq, self.start[n], cen, rad

    def before(self, a, b):
        """На сколько точки части a и в покое сидят в части b."""
        pts, rows = self.rest[a]
        if b not in rows:
            rows[b] = deepest(pts, *self.still[b], 0.0)
        return rows[b]

    def deep(self, pts, j, n, gap=0.0):
        """На сколько точки мира вошли в часть n."""
        return deepest(pts, *self.shape(j, n), gap) if n in self.face else np.zeros(len(pts))

    def over(self, rig, j, a, b, pts=None, shape=None):
        """На сколько видимое место части a вошло в b глубже, чем в покое, стады."""
        pts, shape = self.world(j, a) if pts is None else pts, shape or self.shape(j, b)
        near = close(pts, shape[2], shape[3])
        return float((deepest(pts[near], *shape, 0.0) - self.before(a, b)[near]).max()) if len(near) else 0.0


# ── тело ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
class Dragon:
    def __init__(self, path=None):
        with open(path or os.environ.get("DRAGON_RIG") or MODEL + ".rig.json", encoding="utf-8") as f:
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
        self.solid, self.fan = None, Fan()

    # ── точки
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
        d = min(max(soften(far, la + lb), abs(la - lb) + 1e-3), (la + lb) * 0.999)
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
    def pose(self, pel=(0, 0, 0), move=(0, 0, 0), torso=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=-18.0, lid=1.0, brow=(0.0, 0.0), feet=None, arms=None,
             wing=(0.5, 42, 3, 8), wingR=None, tail=((0, 0, 0),) * 5, glow=(1.0, 1.0, 1.0), plant=0.0, lift=0.0, knees=0.3):
        """Как dragon2_poses.pose: повороты — от родителя. move — таз (вбок, назад, вниз), feet — {сторона: (щиколотка, (наклон, поворот))},
        arms — {сторона: (запястье, куда локоть или None, (up, out, turn) для claw)}, plant — кисть стоит на земле ({сторона: 0…1} или число),
        wing — (раскрытие, азимут, подъём, наклон) левого крыла, правое — зеркало или wingR; knees — насколько колени смотрят врозь ({сторона: число} или число); tail — четыре звена и булава; glow — свет груди, горла, пасти."""
        base = rot(*pel)
        chest = base @ rot(*torso)
        nape = chest @ rot(*neck)
        c = {"hip": np.array([move[0], -move[2], -move[1]]) * self.k, "pel": log(base), "chest": log(chest), "neck": log(nape), "head": log(nape @ rot(*head)), "jaw": [jaw], "js": [0.0], "lid": [lid], "brow": brow, "gl": glow}
        p = self.pivot["Pelvis"] + c["hip"] + base @ (self.pivot["Torso"] - self.pivot["Pelvis"])
        for t in SIDES:
            s = SIGN[t]
            goal, elbow, hand = arms[t]
            goal, hand = self.at(goal), claw(*hand)
            stand = plant.get(t, 0.0) if isinstance(plant, dict) else plant
            if stand:  # кисть на земле — ровно на земле
                goal[1] = 0.04 - float((self.hull["Hand" + t] @ hand.T)[:, 1].min())
            c["ha" + t], c["hr" + t], c["hg" + t], c["hq" + t] = chest.T @ (goal - p), log(chest.T @ hand), goal, log(hand)
            c["hw" + t], c["po" + t] = [stand], chest.T @ bl(elbow or (s, 0.6, 0.1))
            ankle, turn = feet[t]
            c["ft" + t], c["fr" + t], c["kn" + t], c["sh" + t] = self.at((ankle[0], ankle[1], 1018)), (turn[0], turn[1], 0.0), bl(((knees[t] if isinstance(knees, dict) else knees) * s, -1, 0.1)), [lift]
            if turn[0]:
                c["ft" + t] = self.foot(t, c["ft" + t], *turn)
            c["wg" + t] = wing if t == "L" or wingR is None else wingR
        for i, q in enumerate(tail):
            c[f"t{i + 1}"] = log(rot(*q))
        return {k: np.array(v, float) for k, v in c.items()}

    # ── кадр тела без крыльев и хвоста
    def body(self, c):
        """c — каналы кадра."""
        j = {"Pelvis": (self.pivot["Pelvis"] + c["hip"], exp(c["pel"]))}
        for n, up, ch in (("Torso", "Pelvis", "chest"), ("Neck", "Torso", "neck"), ("Head", "Neck", "head")):
            p, m = j[up]
            j[n] = (p + m @ (self.pivot[n] - self.pivot[up]), exp(c[ch]))
        self.child(j, "Jaw", RX(max(float(c["jaw"][0]), SHUT)))
        j["Jaw"] = (j["Jaw"][0] + j["Head"][1] @ (JAW_WAY * float(c["js"][0])), j["Jaw"][1])  # раскрытая челюсть чуть отвисает: вниз и вперёд
        root, chest = j["Torso"]
        for t in SIDES:
            s = SIGN[t]
            self.child(j, "Lid" + t, RX(30 * (1 - min(max(float(c["lid"][0]), 0.0), 1.0))))
            self.child(j, "Brow" + t, rot(float(c["brow"][0]), s * float(c["brow"][1])))
            # рука: место от груди или на земле; плечо чуть поднимается со вдохом
            w = smooth(min(max(float(c["hw" + t][0]), 0.0), 1.0))
            goal = (root + chest @ c["ha" + t]) * (1 - w) + c["hg" + t] * w + np.array([0, 10.0 * w * (1 - w), 0])  # ставится и снимается дугой, землю не чертит
            hand = chest @ exp(c["hr" + t])
            hand = exp(log(exp(c["hq" + t]) @ hand.T) * smooth(min(1.6 * w, 1.0))) @ hand
            up, low, end = "ArmUpper" + t, "ArmLower" + t, "Hand" + t
            top = root + chest @ (self.pivot[up] - self.pivot["Torso"] + np.array([0, float(c["sh" + t][0]), 0]))
            ru, rl = self.two(chest, top, goal, chest @ c["po" + t], up)
            j[up], j[low] = (top, ru), (top + ru @ (self.pivot[low] - self.pivot[up]), rl)
            j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), hand)
            lift = log(chest.T @ ru)
            self.child(j, "Pad" + t, exp(PAD * lift))
            a = min((math.hypot(np.linalg.norm(lift), 15.0) - 15.0) / 100, 1.2)
            j["Pad" + t] = (j["Pad" + t][0] + chest @ (PAD_WAY * a * [s, 1, 1]), j["Pad" + t][1])
            # нога
            up, low, end = "LegUpper" + t, "LegLower" + t, "Foot" + t
            p, m = j["Pelvis"]
            top = p + m @ (self.pivot[up] - self.pivot["Pelvis"])
            ru, rl = self.two(m, top, c["ft" + t], c["kn" + t], up)
            j[up], j[low] = (top, ru), (top + ru @ (self.pivot[low] - self.pivot[up]), rl)
            a, y, r = c["fr" + t]
            j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), rot(a, r, y))
        return j

    # ── крылья и хвост
    def hang(self, js, v, free=1.0, stiff=1.0, tight=1.0):
        """Крылья и хвост по всем кадрам js (60 к/с); v — каналы. free — как вольно качаются, stiff — во сколько раз туже хвост, tight — крылья."""
        n, step = len(js), np.full(len(js), 1.0 / FPS)

        def pull(pts, soft=3.0):
            """Ускорение точки по кадрам, стады/с²."""
            p = gaussian_filter1d(np.array(pts), soft, axis=0, mode="nearest")
            q = np.gradient(p, 1 / FPS, axis=0) if n > 2 else p * 0
            a = np.gradient(q, 1 / FPS, axis=0) if n > 2 else p * 0
            size = np.linalg.norm(a, axis=1, keepdims=True)
            return a / np.maximum(size, 1e-9) * (260 * np.tanh(size / 260))

        def run(name, goal, freq, damp, limit, gain, ease):
            up = self.parent[name]
            off = self.pivot[name] - self.pivot[up]
            acc = pull([j[up][0] + j[up][1] @ off for j in js])
            for j, turn in zip(js, follow(goal, step, freq, damp, limit * free, acc, unit(self.middle[name]), gain * free, ease)):
                j[name] = (j[up][0] + j[up][1] @ off, turn)

        # крыло-веер: плечо жёсткое, пальцы мягче и позже; оба пальца качаются одинаково — перепонка между ними цела
        for t in SIDES:
            flip = FLIP if t == "R" else np.eye(3)
            rows = [[flip @ r @ flip for r in self.fan.turns(v["wg" + t][i])] for i in range(n)]
            for k, (freq, damp, limit, gain) in enumerate(((2.4, 0.66, 9, 0.35), (2.1, 0.62, 7, 0.25), (1.7, 0.52, 11, 0.4), (1.7, 0.52, 11, 0.4))):
                goal = [(RY(yaw_of(j["Torso"][1])) if k == 0 else j[self.parent[WING[k] + t]][1]) @ r[k] for j, r in zip(js, rows)]
                run(WING[k] + t, goal, freq * tight, damp, limit, gain, 0.8)
        # хвост: звено за звеном, булава последней
        for i, (freq, damp, limit, gain) in enumerate(((2.0, 0.6, 14, 0.4), (1.7, 0.52, 18, 0.5), (1.5, 0.46, 22, 0.6), (1.35, 0.42, 24, 0.7), (1.2, 0.38, 24, 0.8))):
            run(TAIL[i], [j[self.parent[TAIL[i]]][1] @ exp(v[f"t{i + 1}"][q]) for q, j in enumerate(js)], freq * stiff, damp, limit, gain, 0.85)
        for t in SIDES:
            self.avoid(js, t)
            for i in (1, 2):
                self.clear(js, f"Finger{i}{t}", 0.08, "WingArm" + t)
        for name in ("Tail2", "Tail3", "Tail4", "Club"):
            self.clear(js, name, 0.06)
        self.clear(js, "Club", 0.06, "Tail3")  # остаток: булава низко — выше весь конец хвоста
        for t in SIDES:
            self.untangle(js, t)
        return js

    def avoid(self, js, t, gap=0.12, most=0.25):
        """Крыло не режет наплечник, руку, голову и туловище: вся ветка от плеча крыла отходит вверх и назад — заранее и плавно."""
        self.solid = self.solid or Solid(self)
        near = ("Pad" + t, "ArmUpper" + t, "ArmLower" + t, "Hand" + t, "Head", "Neck")
        axis = unit(np.array([0.0, 0.55, 0.85])) * SIGN[t]
        turn = np.zeros(len(js))
        for i in range(0, len(js), 2):
            j = js[i]
            p0, up = j["WingArm" + t][0], j["Torso"][1] @ axis
            pts, shape = np.concatenate([self.solid.world(j, n + t) for n in WING[1:]]), {n: self.solid.shape(j, n) for n in near}
            deep = lambda a: max(float(deepest((pts - p0) @ about(up, a).T + p0, *q, gap).max()) for q in shape.values())  # noqa: E731
            if deep(0.0) <= most:
                continue
            lo, hi = 0.0, 48.0
            for _ in range(7):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if deep(mid) > most else (lo, mid)
            turn[i] = hi
        turn[1::2] = np.maximum(turn[:-1:2], np.append(turn[2::2], 0.0)[: len(turn[1::2])]) if len(js) > 2 else turn[1::2]
        turn = even(turn, 9, 4.0)
        for j, a in zip(js, turn):
            if a > 0.05:
                self.turn_branch(j, "WingArm" + t, about(j["Torso"][1] @ axis, a))

    def untangle(self, js, t, most=0.27, floor=-0.05):
        """Остаток после avoid и clear, по каждому кадру: где крыло вошло глубже most (сверх покоя) в тело, руку, ногу или хвост либо ушло под
        землю, оно чуть отходит — в ту сторону, куда ближе. Повторяется, пока есть что поправлять."""
        self.solid = self.solid or Solid(self)
        near = ("Torso", "Pelvis", "Neck", "Head", "Tail1", "Tail2", "Tail3", "Tail4", "Club", *(n + t for n in ("Pad", "ArmUpper", "ArmLower", "Hand", "LegUpper", "LegLower")))

        def look(j):
            return [self.solid.world(j, n + t) for n in WING[1:]], {b: self.solid.shape(j, b) for b in near}

        def bad(j, r=None, seen=None):
            p0, worst = j["WingArm" + t][0], 0.0
            rows, shape = seen or look(j)
            for n, pts in zip(WING[1:], rows):
                if r is not None:
                    pts = (pts - p0) @ r.T + p0
                worst = max(worst, floor - float(pts[:, 1].min()), *(self.solid.over(self, j, n + t, b, pts, q) - most for b, q in shape.items()))
            return worst

        ways = [unit(np.array(a, float)) for a in ((0, 0.4, 1), (0, -0.4, -1), (0, 1, 0), (0, -1, 0))]  # вверх, вниз, назад, вперёд
        for _ in range(4):
            hot = [i for i, j in enumerate(js) if bad(j) > 0]
            if not hot:
                break
            best, seen = None, {i: look(js[i]) for i in hot}
            for way in ways:
                turn, lost = np.zeros(len(js)), 0.0
                for i in hot:
                    axis = js[i]["Torso"][1] @ (way * SIGN[t])
                    rows = [(bad(js[i], about(axis, a), seen[i]), a) for a in (1.0, 2.0, 3.5, 5.0, 7.0, 10.0)]
                    turn[i] = next((a for d, a in rows if d <= 0), min(rows)[1])
                    lost = max(lost, min(rows)[0])
                score = (round(max(lost, 0.0), 2), turn.max())
                if best is None or score < best[0]:
                    best = (score, way, turn)
            for j, a in zip(js, even(best[2], 15, 3.5)):
                if a > 0.02:
                    self.turn_branch(j, "WingArm" + t, about(j["Torso"][1] @ (best[1] * SIGN[t]), a))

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

    def clear(self, js, name, gap=0.05, by=None):
        """Не уходит под землю: ложится на неё — поворачивается сама или вся ветка от by; поправка плавная по времени."""
        by = by or name
        need, axes = np.zeros(len(js)), []
        for i, j in enumerate(js):
            p0 = j[by][0]
            far = j[name][0] + j[name][1] @ self.middle[name] - p0
            axes.append(np.cross(DOWN, unit(np.array([far[0], 1e-6, far[2] + 1e-6]))))
            if self.low(j, name) >= gap:
                continue
            pts = self.hull[name] @ j[name][1].T + j[name][0] - p0
            lo, hi = 0.0, 60.0
            for _ in range(12):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if float((pts @ about(axes[-1], mid).T)[:, 1].min()) + p0[1] < gap else (lo, mid)
            need[i] = hi
        if need.max() > 0:
            for j, axis, a in zip(js, axes, even(need, 9, 3.5)):
                if a > 0.02:
                    self.turn_branch(j, by, about(axis, a))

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
