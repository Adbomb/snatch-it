"""Живое тело Дракона (босс 10, D142 п. 14): скелет из 36 частей, позы в точках листа, руки и ноги к точке, крылья и хвост волной.

Кадр тела — числа каналов (CHANNELS): таз, грудь, шея и голова повёрнуты в мире, поэтому голова держит взгляд, когда тело качается. Кисть
задана местом относительно груди (ha) или на земле (hg), hw — на сколько она стоит на земле; стопа — местом на земле. Крылья и хвост —
пружины по времени: плечо крыла жёстче, пальцы мягче, звено хвоста мягче прежнего, булава последней. Свечение (gl) — грудь, горло, пасть.
Позы пишутся теми же числами, что в scripts/blender/bosses2/dragon2_poses.py: точка листа — (отступ, столбец вида сбоку, строка), поворот —
(носом вниз, верхом к левому боку, лицом к левому боку), градусы. Сами кадры — в осях Roblox: X — левый бок, Y — вверх, Z — вперёд, стады.
Solid — выпуклые куски частей: на сколько одна часть вошла в другую (крылья и хвост не режут тело).
Зависит от: beast.py и fist_rig.py (повороты, пружины — только чтение), assets/models/Boss10Dragon2.rig.json и .solid.json (dragon2_export.py).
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

MODEL = os.path.join(ROOT, "assets", "models", "Boss10Dragon2")
CY, GROUND, KP = 1500.0, 1060.0, 0.0165  # ось листа, земля, стадов на точку (dragon2_forms)
SIDES = ("L", "R")
SIGN = {"L": 1.0, "R": -1.0}
WING = ("WingArm", "WingFore", "WingTip", "Finger")
TAIL = ("Tail1", "Tail2", "Tail3", "Tail4", "Club")
HUNG = tuple(n + t for n in WING for t in SIDES) + TAIL
SHUT, REACH, PAD = -24.0, 0.93, 0.5  # пасть закрыта; с какой доли длины рука и нога тянутся мягко; какую долю плеча повторяет наплечник
JAW_WAY = np.array([0.0, -0.866, 0.5])  # куда отвисает челюсть: так она обходит уступ горла на любом наклоне головы
CHANNELS = {"hip": 3, "pel": 3, "chest": 3, "neck": 3, "head": 3, "jaw": 1, "js": 1, "lid": 1, "brow": 2, "gl": 3} | {f"t{i}": 3 for i in range(1, 6)}
for _t in SIDES:
    CHANNELS |= {"ha" + _t: 3, "hr" + _t: 3, "hg" + _t: 3, "hq" + _t: 3, "hw" + _t: 1, "po" + _t: 3, "ft" + _t: 3, "fr" + _t: 3, "kn" + _t: 3, "sh" + _t: 1}
    CHANNELS |= {f"w{i}" + _t: 3 for i in range(1, 5)}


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


class Solid:
    """Части — наборы выпуклых кусков; точки — вершины и середины граней крупнее step стадов."""

    def __init__(self, path=MODEL + ".solid.json", step=1.3):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.body, self.pts, self.calm = {}, {}, {}
        for n, part in data["parts"].items():
            rows, co = [], np.array(part["v"])
            for key, ids in part["pieces"]:
                if key == "web":  # перепонка сама ничего не режет: тонкая, считаются только её точки
                    continue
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

    def over(self, rig, j, a, b, pts=None):
        """На сколько часть a вошла в b глубже, чем в покое, стады."""
        if (a, b) not in self.calm:
            r = rig.body_rest()
            self.calm[a, b] = float(self.deep(self.world(r, a), r, b).max())
        return float(self.deep(self.world(j, a) if pts is None else pts, j, b).max()) - self.calm[a, b]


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
        self.solid = None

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
             wing=((0, 0, 0),) * 4, wingR=None, tail=((0, 0, 0),) * 5, glow=(1.0, 1.0, 1.0), plant=0.0, lift=0.0):
        """Как dragon2_poses.pose: повороты — от родителя. move — таз (вбок, назад, вниз), feet — {сторона: (щиколотка, (наклон, поворот))},
        arms — {сторона: (запястье, куда локоть или None, (up, out, turn) для claw)}, plant — кисть стоит на земле ({сторона: 0…1} или число),
        wing — повороты четырёх частей левого крыла, правое — зеркало или wingR; tail — четыре звена и булава; glow — свет груди, горла, пасти."""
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
            c["ft" + t], c["fr" + t], c["kn" + t], c["sh" + t] = self.at((ankle[0], ankle[1], 1018)), (turn[0], turn[1], 0.0), bl((0.3 * s, -1, 0.1)), [lift]
            if turn[0]:
                c["ft" + t] = self.foot(t, c["ft" + t], *turn)
            for i, (x, y, z) in enumerate(wing if t == "L" or wingR is None else wingR):
                c[f"w{i + 1}{t}"] = log(rot(x, y * s, z * s))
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
            self.child(j, "Pad" + t, exp(PAD * log(chest.T @ ru)))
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

        def run(name, ch, freq, damp, limit, gain, ease):
            up = self.parent[name]
            off = self.pivot[name] - self.pivot[up]
            goal = [j[up][1] @ exp(v[ch][i]) for i, j in enumerate(js)]
            acc = pull([j[up][0] + j[up][1] @ off for j in js])
            for j, turn in zip(js, follow(goal, step, freq, damp, limit * free, acc, unit(self.middle[name]), gain * free, ease)):
                j[name] = (j[up][0] + j[up][1] @ off, turn)

        # крыло: плечо жёсткое, к кончикам пальцев всё мягче и позже
        for t in SIDES:
            for i, (freq, damp, limit, gain) in enumerate(((2.3, 0.62, 12, 0.5), (1.9, 0.55, 14, 0.6), (2.6, 0.6, 7, 0.3), (1.5, 0.46, 17, 0.9))):
                run(WING[i] + t, f"w{i + 1}{t}", freq * tight, damp, limit, gain, 0.8)
        # хвост: звено за звеном, булава последней
        for i, (freq, damp, limit, gain) in enumerate(((2.0, 0.6, 14, 0.4), (1.7, 0.52, 18, 0.5), (1.5, 0.46, 22, 0.6), (1.35, 0.42, 24, 0.7), (1.2, 0.38, 24, 0.8))):
            run(TAIL[i], f"t{i + 1}", freq * stiff, damp, limit, gain, 0.85)
        for t in SIDES:
            self.avoid(js, t)
            self.clear(js, "Finger" + t, 0.08, "WingArm" + t)
        for name in ("Tail2", "Tail3", "Tail4", "Club"):
            self.clear(js, name, 0.06)
        for t in SIDES:
            self.untangle(js, t)
        return js

    def avoid(self, js, t, gap=0.12, most=0.25):
        """Крыло не режет наплечник, руку, голову и туловище: вся ветка от плеча крыла отходит вверх и назад — заранее и плавно."""
        self.solid = self.solid or Solid()
        near = ("Pad" + t, "ArmUpper" + t, "ArmLower" + t, "Hand" + t, "Head", "Neck")
        axis = unit(np.array([0.0, 0.55, 0.85])) * SIGN[t]
        turn = np.zeros(len(js))
        for i in range(0, len(js), 2):
            j = js[i]
            p0, up = j["WingArm" + t][0], j["Torso"][1] @ axis
            pts = np.concatenate([self.solid.world(j, n + t) for n in ("WingFore", "WingTip", "Finger")])
            deep = lambda a: max(float(self.solid.deep((pts - p0) @ about(up, a).T + p0, j, n, gap).max()) for n in near)  # noqa: E731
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
        self.solid = self.solid or Solid()
        web = ("WingFore", "WingTip", "Finger")
        near = ("Torso", "Pelvis", "Neck", "Head", "Tail1", "Tail2", "Tail3", "Tail4", "Club", *(n + t for n in ("Pad", "ArmUpper", "ArmLower", "Hand", "LegUpper", "LegLower")))

        def bad(j, r=None):
            p0, worst = j["WingArm" + t][0], 0.0
            for n in web:
                pts = self.solid.world(j, n + t)
                if r is not None:
                    pts = (pts - p0) @ r.T + p0
                worst = max(worst, floor - float(pts[:, 1].min()), *(self.solid.over(self, j, n + t, b, pts) - most for b in near))
            return worst

        ways = [unit(np.array(a, float)) for a in ((0, 0.55, 0.85), (0, -0.55, -0.85), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0))]
        for _ in range(5):
            hot = [i for i, j in enumerate(js) if bad(j) > 0]
            if not hot:
                break
            best = None
            for way in ways:
                turn, lost = np.zeros(len(js)), 0.0
                for i in hot:
                    axis = js[i]["Torso"][1] @ (way * SIGN[t])
                    rows = [(bad(js[i], about(axis, a)), a) for a in (1.0, 2.0, 3.5, 5.0, 7.0, 10.0)]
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
