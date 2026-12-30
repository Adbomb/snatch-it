"""Живое тело Сфинкса (босс 4, D142 п. 14): скелет из 36 частей, позы в точках листа, четыре лапы к точке, крылья, хвост и всё, что висит.

Кадр тела — числа каналов (CHANNELS): грудь — место и поворот, таз, шея и голова держат свой поворот в мире, у каждой лапы — место на земле
(запястье или скакательный сустав ровно стоящей лапы), наклон и сторона сгиба. Висящее считается по времени и отстаёт: крыло — от плеча,
конец крыла — от запястья, хвост — звено за звеном, концы платка и подвеска — маятники, не входят в грудь.
Позы пишутся теми же числами, что в scripts/blender/bosses2/sphinx2_poses.py: точка листа — (отступ, столбец вида сбоку, строка), поворот —
(носом вниз, верхом к левому боку, лицом к левому боку), градусы. Кадры — в осях Roblox: X — левый бок, Y — вверх, Z — вперёд, стады.
Зависит от: beast.py и fist_rig.py (повороты, пружины — только чтение), assets/models/Boss4Sphinx2.rig.json (точки и оболочки частей).
"""

import json
import math
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d, map_coordinates

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast import FPS, cap, even, exp, follow, log  # noqa: E402,F401
from fist_rig import DOWN, ROOT, about, align, quat, smooth, unit  # noqa: E402,F401

RIG = os.environ.get("SPHINX_RIG") or os.path.join(ROOT, "assets", "models", "Boss4Sphinx2.rig.json")
CY, GROUND, KP = 1560.0, 1068.0, 0.0172  # ось листа, земля, стадов на точку (sphinx2_paint)
LID_OPEN = 73.0  # sphinx2.LID_OPEN
REACH = 0.965  # доля длины лапы, с которой она смягчается
SIDES = ("L", "R")
SIGN = {"L": 1.0, "R": -1.0}
LEGS = ("FL", "FR", "BL", "BR")
UP = np.array([0.0, 1.0, 0.0])
TAIL = ("Tail1", "Tail2", "Tail3", "Tassel")
TIP = (233, 2014, 955)  # конец хвоста
CHANNELS = {"hip": 3, "chest": 3, "pel": 3, "neck": 3, "head": 3, "jaw": 1, "lid": 1, "brow": 2, "pend": 1, "t1": 3, "t2": 3, "t3": 3, "ts": 3}
for _t in SIDES:
    CHANNELS |= {"ear" + _t: 2, "wi" + _t: 3, "wt" + _t: 3, "sh" + _t: 3, "hk" + _t: 1}
for _l in LEGS:
    CHANNELS |= {"ft" + _l: 3, "fr" + _l: 3, "kn" + _l: 3}
HINGE = unit(np.array([0.70754, -0.31212, 0.63401]))  # ось веера левого крыла: конец крыла ходит только вокруг неё (sphinx2_wing.HINGE)
FLEX = (-2.5, 4.5, 0.35)  # крыло — одно целое: верх только пружинит вместе с низом, середина ± размах, градусы, и доля от позы (шире — кажется, что крыльев два)


def spread(q, s):
    """Поворот конца крыла из позы: число — градусы вокруг оси запястья; тройка — как у всех частей. От обоих останется лёгкий прогиб, FLEX. s — сторона."""
    return rot(q[0], q[1] * s, q[2] * s) if isinstance(q, (tuple, list)) else about(HINGE * np.array([s, 1.0, 1.0]), s * q)


def fly(rise, back, lean=0.0):
    """Крыло целиком, поза для wing: rise — раскрыто и поднято в своей плоскости; back — отведено назад вдоль тела (0 — почти вбок, 22 — стойка): кость впереди, перья сзади,
    меньше −25 нельзя — крыло посмотрит вперёд; lean — наклон вперёд. Градусы."""
    m = rot(lean, 0, back) @ about(HINGE, rise)  # rot = RY(z)·RZ(−y)·RX(x), здесь — обратно в углы
    return math.degrees(math.atan2(-m[1, 2], m[1, 1])), -math.degrees(math.asin(m[1, 0])), math.degrees(math.atan2(-m[2, 0], m[0, 0]))


HUNG = ("WingL", "WingR", "WingTipL", "WingTipR", *TAIL, "NemesL", "NemesR", "Pendant")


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
    """Направление модели в Blender (вбок, назад, вверх) → оси Roblox."""
    return np.array([v[0], v[2], -v[1]], float)


def yaw_of(m):
    """Куда смотрит часть, без наклона: поворот вокруг вертикали, градусы."""
    f = m @ np.array([0.0, 0.0, 1.0])
    return math.degrees(math.atan2(f[0], f[2]))


def pitch_of(rel):
    """Наклон носом вниз поворота rel, градусы."""
    d = rel @ DOWN
    return math.degrees(math.atan2(-d[2], -d[1]))


def soften(length, full):
    """Длина лапы: до REACH — как есть, дальше — всё медленнее, до полной не доходит."""
    k, free = length / full, 0.995 - REACH
    return length if k <= REACH else full * (REACH + free * (1 - math.exp(-(k - REACH) / free)))


class Sphinx:
    def __init__(self, path=RIG):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        parts = data["parts"]
        self.data, self.order, self.size = data, data["order"], data["size"]
        self.parent = {n: parts[n]["parent"] for n in self.order}
        self.pivot = {n: np.array(parts[n]["pivot"]) for n in self.order}
        self.hull = {n: np.array(parts[n]["hull"]) for n in self.order}
        self.middle = {n: np.array(parts[n]["center"]) for n in self.order}
        self.k = KP * self.size  # стадов на точку листа
        with open(os.path.join(ROOT, "assets", "models", "Boss4Sphinx2.front.json"), encoding="utf-8") as f:  # рельеф груди: sphinx2_motion_show.py front
            relief = json.load(f)
        self.front = (relief["x"], relief["y"], np.array(relief["z"]))
        self.lie = {n: self.sunk(n, self.pivot[n] - self.pivot["Torso"], np.eye(3)) + 0.04 for n in ("NemesL", "NemesR")}
        self.bones = {}
        for t in SIDES:
            for up, low, end in (("FUpper", "FLower", "FPaw"), ("BUpper", "BLower", "BHock")):
                up, low, end = up + t, low + t, end + t
                self.bones[up] = (low, end, self.pivot[low] - self.pivot[up], self.pivot[end] - self.pivot[low])
        self.paw = {q: ("FPaw" if q[0] == "F" else "BPaw") + q[1] for q in LEGS}
        self.home = {q: self.pivot[self.paw[q]] for q in LEGS}
        self.rolls = {q: self._roll(self.paw[q]) for q in LEGS}
        self.hock = {t: self.pivot["BHock" + t] - self.pivot["BPaw" + t] for t in SIDES}
        self.stretch = {}

    # ── точки
    def at(self, p):
        """Точка листа → место, стады."""
        return np.array([p[0] * self.k, (GROUND - p[2]) * self.k, (CY - p[1]) * self.k])

    def spot(self, leg, out=0.0, back=0.0, down=0.0):
        """Место лапы: сдвиг от покоя — наружу, назад, вниз (точки листа)."""
        return self.home[leg] + np.array([out * SIGN[leg[1]], -down, -back]) * self.k

    def child(self, j, n, r, move=None):
        p, m = j[self.parent[n]]
        off = self.pivot[n] - self.pivot[self.parent[n]]
        j[n] = (p + m @ (off if move is None else off + move), m @ r)

    def sunk(self, name, off, m):
        """Насколько конец платка ушёл в грудь, стады: off — его точка вращения, m — поворот, всё в осях груди."""
        p = self.hull[name]
        p = p[p[:, 1] < 0.35 * p[:, 1].min()] @ m.T + off
        (x0, dx), (y0, dy), z = self.front
        i, k = (p[:, 1] - y0) / dy, (p[:, 0] - x0) / dx
        far = map_coordinates(z, [i, k], order=1, mode="nearest")
        return float((far - p[:, 2]).max())

    def low(self, j, *names):
        """Нижняя точка частей."""
        return min(float((self.hull[n] @ j[n][1].T)[:, 1].min() + j[n][0][1]) for n in names)

    def two(self, base, root, goal, pole, up):
        """Два звена к точке goal, сустав — в сторону pole (мир): повороты звеньев в мире и доля вытянутости."""
        _, _, a, b = self.bones[up]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        way, pole = base.T @ (goal - root), base.T @ pole
        far = np.linalg.norm(way)
        d = min(max(soften(far, la + lb), abs(la - lb) + 1e-3), (la + lb) * 0.999)
        way = way / max(far, 1e-9)
        if up[0] == "B":  # колено гнётся в плоскости лапы, куда бы ни смотрела голень: не перекидывается, когда зверь ложится
            side = unit(np.cross(base.T @ np.cross(DOWN, base @ pole), way))
        else:
            side = unit(pole - way * (pole @ way))
        q = (la * la - lb * lb + d * d) / (2 * d)
        knee = way * q + side * math.sqrt(max(la * la - q * q, 0))
        ru = align(a, knee)
        rl = align(ru @ b, way * d - knee) @ ru
        return base @ ru, base @ rl, far / (la + lb)

    def _roll(self, foot):
        """Перекат лапы: наклон (носком вверх — минус) → сдвиг сустава (вперёд, вверх), когда подошва катится без скольжения."""
        pts = self.hull[foot]
        base, h = pts[:, 1].min(), 0.25
        out = {0: (0.0, 0.0)}
        for way in (1, -1):
            z, y, a = 0.0, 0.0, 0.0
            for i in range(1, 281):
                p = pts @ RX(a).T
                n = p[:, 1] + y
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

    def foot(self, leg, spot, pitch=0.0, yaw=0.0):
        """Сустав стоящей лапы: spot — его место, когда подошва лежит ровно; pitch — перекат на пальцы (плюс) или на пятку."""
        x, z, y = self.rolls[leg]
        return np.asarray(spot, float) + RY(yaw) @ np.array([0.0, np.interp(pitch, x, y), np.interp(pitch, x, z)])

    def heel(self, t, hip, ft, pitch):
        """Наклон плюсны сам собой: лапа сзади — пятка поднята, впереди — плюсна откинута, таз низко — пятка ложится на землю; градусы."""
        back = (hip[2] - ft[2]) / self.k - 6.0  # точек от бедра назад
        low = (self.pivot["BUpper" + t][1] - hip[1]) / self.k  # на сколько таз ниже стойки
        return 0.42 * back + 0.6 * max(pitch, 0.0) * (1 - 0.8 * smooth(low / 70)) - 3.0 * math.log1p(math.exp((low - 52.0) / 5.0))

    # ── поза в числах листа → каналы
    def pose(self, torso=(0, 0, 0), move=(0, 0, 0), pel=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=0.0, lid=1.0, brow=(0.0, 0.0), ear=0.0, fore=None, hind=None,
             wing=(0, 0, 0), tip=(0, 0, 0), wingR=None, tipR=None, tail=((0, 0, 0),) * 4, ways=None, pend=0.0, sh=None):
        """Как sphinx2_poses.pose: повороты — от родителя; fore — {сторона: (наружу, назад, вниз, поворот лапы, куда локоть)}, hind — {сторона:
        (наружу, назад, вниз, наклон плюсны, поворот лапы, куда колено)}; brow — (злость, вниз); tail — повороты звеньев или ways — их направления."""
        chest = rot(*torso)
        hips, nape = chest @ rot(*pel), chest @ rot(*neck)
        c = {"hip": np.array([move[0], -move[2], -move[1]]) * self.k, "chest": log(chest), "pel": log(hips), "neck": log(nape), "head": log(nape @ rot(*head)), "jaw": [jaw], "lid": [lid], "brow": brow, "pend": [pend]}
        ear = ear if isinstance(ear, (tuple, list)) else (ear, ear)
        p0 = self.pivot["Torso"] + c["hip"]
        pelvis = p0 + chest @ (self.pivot["Pelvis"] - self.pivot["Torso"])
        for i, t in enumerate(SIDES):
            s = SIGN[t]
            w, q = (wing if t == "L" or wingR is None else wingR), (tip if t == "L" or tipR is None else tipR)
            c["wi" + t], c["wt" + t] = log(rot(w[0], w[1] * s, w[2] * s)), log(spread(q, s))
            c["ear" + t], c["sh" + t] = [0.0, ear[i]], np.array((sh or {}).get(t, (0, 0, 0)), float) * self.k
            f = (fore or {}).get(t, (0, 0, 0, (0, 0, 0)))
            c["ftF" + t], r = self.spot("F" + t, *f[:3]), f[3]
            c["frF" + t], c["knF" + t] = (r[0], r[2], r[1]), bl(f[4] if len(f) > 4 else (0.35 * s, 1, 0.1))
            b = (hind or {}).get(t, (0, 0, 0, 0, (0, 0, 0)))
            c["ftB" + t], r = self.spot("B" + t, *b[:3]), b[4]
            c["frB" + t], c["knB" + t] = (r[0], r[2], r[1]), bl(b[5] if len(b) > 5 else (0.25 * s, -1, 0.2))
            c["hk" + t] = [b[3] - self.heel(t, pelvis + hips @ (self.pivot["BUpper" + t] - self.pivot["Pelvis"]), c["ftB" + t], r[0])]
        if ways:
            tail, up = [], hips
            for n, to, way in zip(TAIL, [self.pivot[k] for k in TAIL[1:]] + [self.at(TIP)], ways):
                m = align(up @ (to - self.pivot[n]), bl(way)) @ up
                tail.append(up.T @ m)
                up = m
            tail = [log(m) for m in tail]
        else:
            tail = [log(rot(*q)) for q in tail]
        c["t1"], c["t2"], c["t3"], c["ts"] = tail
        return {k: np.array(v, float) for k, v in c.items()}

    # ── кадр тела без висящих вещей
    def body(self, c):
        """c — каналы кадра."""
        root, chest = self.pivot["Torso"] + c["hip"], exp(c["chest"])
        j = {"Torso": (root, chest)}
        for n, up, ch in (("Pelvis", "Torso", "pel"), ("Neck", "Torso", "neck"), ("Head", "Neck", "head")):
            p, m = j[up]
            j[n] = (p + m @ (self.pivot[n] - self.pivot[up]), exp(c[ch]))
        self.child(j, "Jaw", RX(max(float(c["jaw"][0]), 0.0)))
        for t in SIDES:
            s = SIGN[t]
            self.child(j, "Eyelid" + t, about(bl((0.78, 0.62 * s, 0)), LID_OPEN * (1 - min(max(float(c["lid"][0]), 0.0), 1.0))))
            self.child(j, "Brow" + t, rot(float(c["brow"][1]), -s * float(c["brow"][0])))
            self.child(j, "Ear" + t, rot(float(c["ear" + t][0]), 0, s * float(c["ear" + t][1])))
            # передняя лапа: плечо чуть скользит по груди, как лопатка у кошки
            up, low, end = "FUpper" + t, "FLower" + t, "FPaw" + t
            top = root + chest @ (self.pivot[up] - self.pivot["Torso"] + c["sh" + t])
            ru, rl, self.stretch["F" + t] = self.two(chest, top, c["ftF" + t], c["knF" + t], up)
            j[up], j[low] = (top, ru), (top + ru @ (self.pivot[low] - self.pivot[up]), rl)
            a, y, r = c["frF" + t]
            j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), rot(a, r, y))
            self.hind(j, c, t)
        return j

    def hind(self, j, c, t):
        """Задняя нога t в кадр j: бедро и голень ведут скакательный сустав, плюсна и лапа ставятся сами."""
        s, up, low, end, paw = SIGN[t], "BUpper" + t, "BLower" + t, "BHock" + t, "BPaw" + t
        p, m = j["Pelvis"]
        top = p + m @ (self.pivot[up] - self.pivot["Pelvis"])
        a, y, r = c["frB" + t]
        heel = RY(0.6 * y) @ RX(float(c["hk" + t][0]) + self.heel(t, top, c["ftB" + t], a))
        wide = np.array([0.55 * s * smooth((self.pivot[up][1] - top[1]) / self.k / 60), 0, 0])  # таз низко — колени в стороны, мимо лап
        ru, rl, self.stretch["B" + t] = self.two(m, top, c["ftB" + t] + heel @ self.hock[t], c["knB" + t] + wide, up)
        j[up], j[low] = (top, ru), (top + ru @ (self.pivot[low] - self.pivot[up]), rl)
        j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), heel)
        j[paw] = (j[end][0] - heel @ self.hock[t], rot(a, r, y))

    # ── висящее
    def hang(self, js, v, free=1.0, stiff=1.0, aside_of=None):
        """Крылья, хвост, концы платка и подвеска по всем кадрам js (60 к/с); v — каналы. free — насколько вольно они качаются, stiff — во сколько раз туже хвост (и меньше его проскок),
        aside_of(кадры, сторона, что) — отвести крыло от лап и тела, конец платка от груди (sphinx_relax)."""
        n, step = len(js), np.full(len(js), 1.0 / FPS)

        def pull(pts, soft=2.0):
            """Ускорение точки по кадрам, стады/с²."""
            p = gaussian_filter1d(np.array(pts), soft, axis=0, mode="nearest")
            v = np.gradient(p, 1 / FPS, axis=0) if n > 2 else p * 0
            a = np.gradient(v, 1 / FPS, axis=0) if n > 2 else p * 0
            size = np.linalg.norm(a, axis=1, keepdims=True)
            return a / np.maximum(size, 1e-9) * (240 * np.tanh(size / 240))

        def place(name, turns):
            up = self.parent[name]
            off = self.pivot[name] - self.pivot[up]
            for i, j in enumerate(js):
                p, m = j[up]
                j[name] = (p + m @ off, turns[i])

        # крылья: плечо жёстче, конец мягче — волна идёт к перьям
        aside = gaussian_filter1d(np.array([max(abs(yaw_of(j["Torso"][1].T @ j["Head"][1])) - 7.0, 0.0) for j in js]), 6.0, mode="nearest") * 0.5  # голова повернулась — крылья отклоняются, не задевая платок
        for t in SIDES:
            for name, up, ch, freq, damp, limit, gain in (("Wing" + t, "Torso", "wi" + t, 2.3, 0.5, 16, 2.4), ("WingTip" + t, "Wing" + t, "wt" + t, 1.7, 0.42, 22, 2.8)):
                off, mid = self.pivot[name] - self.pivot[up], self.middle[name]
                goal = [j[up][1] @ (RX(-aside[i]) if up == "Torso" else np.eye(3)) @ exp(v[ch][i]) for i, j in enumerate(js)]
                acc = pull([j[up][0] + j[up][1] @ off for j in js])
                place(name, follow(goal, step, freq, damp, limit * free, acc, unit(mid), gain * free, 0.75))
                if aside_of and up == "Torso":
                    aside_of(js, t, "wing")
                if up == "Torso":
                    for j in js:
                        self.clear(j, name, 0.1)
                else:
                    self.fan(js, t)
            self.lift(js, t)
        # хвост: звено за звеном
        for name, ch, freq, damp, limit, gain in zip(TAIL, ("t1", "t2", "t3", "ts"), (2.1, 1.8, 1.6, 1.5), (0.5, 0.42, 0.38, 0.36), (22, 30, 34, 34), (2.0, 3.0, 4.0, 5.0)):
            up = self.parent[name]
            goal = [j[up][1] @ exp(v[ch][i]) for i, j in enumerate(js)]
            off = self.pivot[name] - self.pivot[up]
            acc = pull([j[up][0] + j[up][1] @ off for j in js])
            place(name, follow(goal, step, freq * stiff, damp, limit * free / math.sqrt(stiff), acc, unit(self.middle[name]), gain * free / stiff, 0.8))
            for j in js:
                self.clear(j, name, 0.02)
        # концы платка: отвесно, лежат на груди
        for t in SIDES:
            name = "Nemes" + t
            goal = []
            for j in js:
                m, w = j["Head"][1], j["Torso"][1]
                hang = RY(yaw_of(m)) @ exp(np.array([0, 0, 0.35]) * log(RY(yaw_of(m)).T @ m))
                into = pitch_of(w.T @ hang)  # плюс — низ уходит в грудь
                goal.append(about(w @ np.array([1.0, 0, 0]), -max(into - 14.0, 0.0)) @ hang)
            off = self.pivot[name] - self.pivot["Head"]
            acc = pull([j["Head"][0] + j["Head"][1] @ off for j in js])
            turn = follow(goal, step, 1.7, 0.32, 11 * free, acc, DOWN, 5.0 * free, 0.6)
            for i, j in enumerate(js):  # назад, в грудь, качается меньше, чем вперёд
                deep = pitch_of(goal[i].T @ turn[i])
                turn[i] = about(goal[i] @ np.array([1.0, 0, 0]), -max(deep, 0.0) * 0.75) @ turn[i]
            lift = np.zeros(n)
            for i, j in enumerate(js):  # грудь подалась вперёд или голова назад — конец платка ложится сверху
                w = j["Torso"][1]
                at, m = w.T @ (j["Head"][0] + j["Head"][1] @ off - j["Torso"][0]), w.T @ turn[i]
                if self.sunk(name, at, m) > self.lie[name]:
                    lo, hi = 0.0, 75.0
                    for _ in range(9):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if self.sunk(name, at, RX(-mid) @ m) > self.lie[name] else (lo, mid)
                    lift[i] = hi
            lift = even(lift, 9, 3.0)
            for i, j in enumerate(js):
                w = j["Torso"][1]
                turn[i] = w @ RX(-lift[i]) @ w.T @ turn[i]
            place(name, turn)
            if aside_of:
                aside_of(js, t, "cloth")
        # подвеска: отвесно, но не в грудь
        goal, off = [], self.pivot["Pendant"] - self.pivot["Torso"]
        for i, j in enumerate(js):
            w = j["Torso"][1]
            goal.append(w @ RX(min(-0.8 * pitch_of(w), 0.0) + float(v["pend"][i][0])))
        acc = pull([j["Torso"][0] + j["Torso"][1] @ off for j in js])
        turn = follow(goal, step, 1.5, 0.26, 24 * free, acc, DOWN, 9.0 * free, 0.6)
        for i, j in enumerate(js):
            w = j["Torso"][1]
            turn[i] = about(w @ np.array([1.0, 0, 0]), -max(pitch_of(w.T @ turn[i]) - 1.0, 0.0)) @ turn[i]
        place("Pendant", turn)
        return js

    def fan(self, js, t):
        """Крыло раскрывается целиком от плеча; верх лишь пружинит на несколько градусов вокруг оси запястья — перья верха и низа не расходятся и не режут друг друга."""
        name, up, axis = "WingTip" + t, "Wing" + t, HINGE * np.array([SIGN[t], 1.0, 1.0])
        mid, most, share = FLEX
        for j in js:
            q = quat(j[up][1].T @ j[name][1])
            a = SIGN[t] * math.degrees(2 * math.atan2(float(np.dot(q[:3], axis)), float(q[3])))
            a = mid + most * math.tanh((share * ((a + 180) % 360 - 180) + 0.5) / most)
            j[name] = (j[name][0], j[up][1] @ about(axis, SIGN[t] * a))

    def lift(self, js, t, gap=0.06):
        """Перья в земле (грудь наклонилась или вдохнула): крыло целиком приподнимается от плеча, плавно."""
        name, tip = "Wing" + t, "WingTip" + t

        def raised(j, a):
            (p, m), (q, n), x = j[name], j[tip], j["Torso"][1] @ np.array([1.0, 0, 0])
            r = about(x, a)
            return {name: (p, r @ m), tip: (p + r @ (q - p), r @ n)}

        need = np.zeros(len(js))
        for i, j in enumerate(js):
            if self.low(j, tip) < gap:
                lo, hi = 0.0, 40.0
                for _ in range(10):
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if self.low(raised(j, mid), tip) < gap else (lo, mid)
                need[i] = hi
        if need.max() > 0:
            need = even(need, 15, 5.0)
            for j, a in zip(js, need):
                j.update(raised(j, a))

    def clear(self, j, name, gap=0.03):
        """Висящее не уходит под землю: ложится на неё."""
        deep = self.low(j, name)
        if deep >= gap:
            return
        p, m = j[name]
        far = m @ self.middle[name]
        out = np.array([far[0], 0, far[2]])
        if np.linalg.norm(out) < 1e-6:
            return
        axis = np.cross(DOWN, unit(out))
        lo, hi = 0.0, 80.0
        for _ in range(12):
            mid = (lo + hi) / 2
            j[name] = (p, about(axis, mid) @ m)
            lo, hi = (mid, hi) if self.low(j, name) < gap else (lo, mid)
        j[name] = (p, about(axis, hi) @ m)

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
