"""Живое тело Крысиного короля (босс 3, D142 п. 14): скелет из 36 частей, позы в точках листа, руки и ноги к точке, посох, висящие вещи.

Кадр тела — числа каналов (CHANNELS): таз и грудь ходят порознь вокруг пояса, голова держит свой поворот в мире, кисть задана местом
относительно груди, стопа — местом на земле. Посох в правой лапе либо летит с кистью, либо стоит на земле: тогда неподвижен его низ, а кисть
ходит вокруг него. Всё, что висит, считается по времени: плащ — верх и три полотнища низа (сгиб не больше BEND), красная ткань, цепь и
кисти посоха — на пружинах; хвост лежит на земле, каждое звено поворачивается позже предыдущего.
Позы пишутся числами scripts/blender/bosses2/ratking2_poses.py: точка листа — (отступ, столбец вида сбоку, строка), поворот — (носом вниз,
верхом к левому боку, лицом к левому боку), градусы. Сами кадры — в осях Roblox: X — левый бок, Y — вверх, Z — вперёд, стады.
Устроено как brute_body.py. Зависит от: beast.py и fist_rig.py (повороты, пружины — только чтение), assets/models/Boss3RatKing2.rig.json.
"""

import json
import math
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from beast import FPS, cap, even, exp, follow, log  # noqa: E402,F401
from fist_rig import DOWN, ROOT, about, align, quat, smooth, soften, unit  # noqa: E402,F401

RIG = os.environ.get("KING_RIG") or os.path.join(ROOT, "assets", "models", "Boss3RatKing2.rig.json")
CY, GROUND, KP = 1630.0, 1240.0, 0.0115  # ось листа, земля, стадов на точку (ratking2_forms)
LID, FIST = 25.0, 62.0  # ratking2.LID; на сколько сжимаются пальцы левой лапы
BEND = 27.0  # больше низ плаща от верха не отгибается: дальше виден разрыв (решение владельца — 25–30°)
REACH = 0.94  # самая длинная рука в позе, доля полной длины
SIDES = ("L", "R")
UP = np.array([0.0, 1.0, 0.0])
CHANNELS = {"hip": 3, "pel": 3, "chest": 3, "head": 3, "jaw": 1, "lid": 1, "brow": 1, "nose": 3, "earL": 2, "earR": 2, "fing": 1, "tail": 3, "high": 1, "robe": 2}
for _t in SIDES:
    CHANNELS |= {"ha" + _t: 3, "po" + _t: 3, "hr" + _t: 3, "pad" + _t: 3, "sh" + _t: 1, "ps" + _t: 1, "ft" + _t: 3, "fr" + _t: 3, "kn" + _t: 3}
HUNG = ("Cape", "Cape2", "CapeL", "CapeR", "Skirt", "Chain", "Tassels", "Tail1", "Tail2", "Tail3")
HEM = ("Cape2", "CapeL", "CapeR")
LEGS = tuple(k + t for k in ("LegUpper", "LegLower", "Foot") for t in SIDES)


def RX(a):
    return about((1, 0, 0), a)


def RY(a):
    return about((0, 1, 0), a)


def RZ(a):
    return about((0, 0, 1), a)


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот позы: x — носом вниз, y — верхом к левому боку, z — лицом к левому боку."""
    return RY(z) @ RZ(-y) @ RX(x)


def yaw_of(m):
    """Куда смотрит часть, без наклона: поворот вокруг вертикали, градусы."""
    f = m @ np.array([0.0, 0.0, 1.0])
    return math.degrees(math.atan2(f[0], f[2]))


def pitch_of(rel):
    """Наклон поворота rel, градусы: плюс — носом вниз, у висящего — низом назад."""
    d = rel @ DOWN
    return math.degrees(math.atan2(-d[2], -d[1]))


class King:
    def __init__(self, path=RIG):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        parts = data["parts"]
        self.data, self.order, self.size = data, data["order"], data["size"]
        self.parent = {n: parts[n]["parent"] for n in self.order}
        self.pivot = {n: np.array(parts[n]["pivot"]) for n in self.order}
        self.hull = {n: np.array(parts[n]["hull"]) for n in self.order}
        self.k = KP * self.size  # стадов на точку листа
        self.bones = {}
        for up, low, end in [("ArmUpper" + t, "ArmLower" + t, "Hand" + t) for t in SIDES] + [("LegUpper" + t, "LegLower" + t, "Foot" + t) for t in SIDES]:
            self.bones[up] = (low, end, self.pivot[low] - self.pivot[up], self.pivot[end] - self.pivot[low])
        self.rolls = {t: self._roll("Foot" + t) for t in SIDES}
        self.stretch = {}
        pts = self.hull["Scepter"]
        self.tip = self.pivot["Scepter"] + pts[pts[:, 1] < pts[:, 1].min() + 0.03].mean(0)  # низ посоха в покое
        self.pole = self.pivot["HandR"] - self.tip  # от него до запястья
        # в модели кончик хвоста на 0,26 стада ниже земли — здесь он приподнят и лежит на ней
        tail = self.hull["Tail3"]
        axis = np.cross(UP, unit(tail[np.argmin(tail[:, 1])] * (1, 0, 1)))
        self.curl = next(m for m in (about(axis, -a) for a in np.arange(0, 20, 0.25)) if (tail @ m.T)[:, 1].min() > 0.02 - 37 * self.k)
        self.planes = {n: ConvexHull(self.hull[n]).equations for n in LEGS + ("Tail1", "Pelvis")}
        # свободный край ткани: у пришитого верха свои места
        self.free = {n: self.hull[n][self.hull[n][:, 1] < 0.35 * self.hull[n][:, 1].min()] for n in HEM + ("Skirt",)}
        built = {n: (self.pivot[n], np.eye(3)) for n in self.order}
        self.rest = {(n, b): self.inside(built, n, b) for n in HEM + ("Skirt",) for b in self.planes}

    # ── точки
    def at(self, p):
        """Точка листа → место, стады."""
        return np.array([p[0] * self.k, (GROUND - p[2]) * self.k, (CY - p[1]) * self.k])

    def child(self, j, n, r, move=None):
        p, m = j[self.parent[n]]
        off = self.pivot[n] - self.pivot[self.parent[n]]
        j[n] = (p + m @ (off if move is None else off + move), m @ r)

    def low(self, j, *names):
        """Нижняя точка частей."""
        return min(float((self.hull[n] @ j[n][1].T)[:, 1].min() + j[n][0][1]) for n in names)

    def inside(self, j, name, body):
        """Насколько глубоко свободный край ткани name сидит в оболочке части body, стады."""
        p, m = j[body]
        v = (self.free[name] @ j[name][1].T + j[name][0] - p) @ m
        return max(float((-(v @ self.planes[body][:, :3].T + self.planes[body][:, 3]).max(1)).max()), 0.0)

    def two(self, base, root, goal, pole, up):
        """Два звена к точке goal, сустав — в сторону pole: повороты звеньев в мире и доля вытянутости."""
        _, _, a, b = self.bones[up]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        way, pole = base.T @ (goal - root), base.T @ pole
        far = np.linalg.norm(way)
        d = min(max(soften(far, la + lb), abs(la - lb) + 1e-3), (la + lb) * 0.999)
        way = way / max(far, 1e-9)
        side = unit(pole - way * (pole @ way))
        q = (la * la - lb * lb + d * d) / (2 * d)
        knee = way * q + side * math.sqrt(max(la * la - q * q, 0))
        ru = align(a, knee)
        rl = align(ru @ b, way * d - knee) @ ru
        return base @ ru, base @ rl, far / (la + lb)

    def _roll(self, foot):
        """Перекат стопы: наклон (носком вверх — минус) → сдвиг щиколотки (вперёд, вверх), когда подошва катится без скольжения."""
        pts = self.hull[foot]
        base, h = pts[:, 1].min(), 0.25
        out = {0: (0.0, 0.0)}
        for way in (1, -1):
            z, y, a = 0.0, 0.0, 0.0
            for i in range(1, 241):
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

    def foot(self, t, spot, pitch=0.0, yaw=0.0):
        """Щиколотка стоящей стопы: spot — место щиколотки, когда подошва лежит ровно; pitch — перекат на носок или на пятку."""
        x, z, y = self.rolls[t]
        return np.asarray(spot, float) + RY(yaw) @ np.array([0.0, np.interp(pitch, x, y), np.interp(pitch, x, z)])

    def cane(self, spot, lean):
        """Посох стоит низом в точке spot (стады) с наклоном lean (как rot): запястье и поворот кисти в мире."""
        m = rot(*lean)
        return np.asarray(spot, float) + m @ self.pole, m

    # ── поза в числах листа → каналы
    def pose(self, torso=(0, 0, 0), move=(0, 0, 0), pel=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=0.0, lid=1.0, brow=0.0, nose=(0, 0, 0), ears=(0, 0), fing=0.12,
             L=((99, 1640, 1184), (0, 0, 0)), R=((-99, 1640, 1184), (0, 0, 0)), aL=None, aR=None, padL=(0, 0, 0), padR=(0, 0, 0), sh=(0.0, 0.0), pads=(0.45, 0.45),
             tail=(-4, 0, -8), high=122.0, robe=(0.0, 0.0)):
        """Как ratking2_poses.pose: aL, aR — (запястье, куда локоть, поворот кисти в мире); aR ещё ("cane", низ посоха, наклон).
        ears — (прижаты назад, развёрнуты наружу); robe — плащ отведён от спины: верх, низ, градусы."""
        chest = rot(*torso)
        c = {"hip": np.array([move[0] * self.k, -move[2] * self.k, -move[1] * self.k]), "chest": log(chest), "pel": log(chest @ rot(*pel)), "head": log(chest @ rot(*neck) @ rot(*head)),
             "jaw": [jaw], "lid": [lid], "brow": [brow], "nose": nose, "earL": ears, "earR": ears, "fing": [fing], "tail": tail, "high": [high], "robe": robe}
        waist = self.pivot["Torso"] + c["hip"]
        for t, foot, arm, pad, s, share in (("L", L, aL, padL, sh[0], pads[0]), ("R", R, aR, padR, sh[1], pads[1])):
            side = 1 if t == "L" else -1
            c["ft" + t], c["fr" + t] = self.at(foot[0]), np.array([foot[1][0], foot[1][2], foot[1][1]], float)  # наклон, вбок, набок
            c["kn" + t] = np.array(foot[2] if len(foot) > 2 else (0.3 * side, 0.0, 1.0), float)
            pole = np.array((side, 0, -0.5), float)
            goal, hand = self.pivot["Hand" + t], None
            if arm and isinstance(arm[0], str):
                goal, hand = self.cane(self.at(arm[1]), arm[2])
                pole = np.array(arm[3], float) if len(arm) > 3 else pole
            elif arm:
                goal, pole, hand = self.at(arm[0]), np.array(arm[1], float), rot(*arm[2])
            root = waist + chest @ (self.pivot["ArmUpper" + t] - self.pivot["Torso"])
            _, low, far = self.two(chest, root, goal, pole, "ArmUpper" + t)
            if far > REACH and arm and not isinstance(arm[0], str):  # рука не вытягивается в струну
                goal = root + (goal - root) * REACH / far
                _, low, _ = self.two(chest, root, goal, pole, "ArmUpper" + t)
            c["ha" + t], c["po" + t], c["hr" + t] = chest.T @ (goal - waist), chest.T @ pole, log(low.T @ hand) if hand is not None else np.zeros(3)
            c["pad" + t], c["sh" + t], c["ps" + t] = log(rot(*pad)), [s], [share]
        return {k: np.array(v, float) for k, v in c.items()}

    def held(self, c, t):
        """Где в позе c запястье руки t: точка листа и поворот кисти в мире — чтобы упереть лапу ровно там."""
        p, m = self.body(c)["Hand" + t]
        return (p[0] / self.k, CY - p[2] / self.k, GROUND - p[1] / self.k), m

    # ── кадр тела без висящих вещей
    def body(self, c, pins=None):
        """c — каналы кадра; pins — {сторона: (запястье, поворот кисти, вес)}: лапа держится места в мире."""
        waist, chest = self.pivot["Torso"] + c["hip"], exp(c["chest"])
        head = exp(c["head"])
        j = {"Torso": (waist, chest)}
        self.child(j, "Pelvis", chest.T @ exp(c["pel"]))
        self.child(j, "Neck", exp(cap(log(chest.T @ head) * 0.4, 20.0)))
        self.child(j, "Head", np.eye(3))
        j["Head"] = (j["Head"][0], head)
        self.child(j, "Jaw", RX(max(float(c["jaw"][0]), 0.0)))
        self.child(j, "Eyelids", RX(LID * (1 - min(max(float(c["lid"][0]), 0.0), 1.0))))
        self.child(j, "Brows", RX(float(c["brow"][0])))
        self.child(j, "Nose", exp(c["nose"]))
        for t, s in (("L", 1), ("R", -1)):
            self.child(j, "Ear" + t, rot(-c["ear" + t][0], 0, s * c["ear" + t][1]))
            up, low, end = "ArmUpper" + t, "ArmLower" + t, "Hand" + t
            root = waist + chest @ (self.pivot[up] - self.pivot["Torso"])
            goal, pole = waist + chest @ c["ha" + t], chest @ c["po" + t]
            pin = (pins or {}).get(t)
            if pin:
                goal = goal + (pin[0] - goal) * pin[2]
            ru, rl, self.stretch[up] = self.two(chest, root, goal, pole, up)
            self.stretch["Pole" + t] = float(np.linalg.norm(np.cross(unit(goal - root), unit(pole))))  # мало — локоть готов перескочить
            hand = rl @ exp(c["hr" + t])
            if pin:
                hand = exp(log(pin[1] @ hand.T) * pin[2]) @ hand
            j[up] = (root, ru)
            j[low] = (root + ru @ (self.pivot[low] - self.pivot[up]), rl)
            j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), hand)
            pad = exp(log(chest.T @ ru) * float(c["ps" + t][0])) @ exp(c["pad" + t])
            self.child(j, "Pad" + t, pad, UP * float(c["sh" + t][0]))
            up, low, end = "LegUpper" + t, "LegLower" + t, "Foot" + t
            p, m = j["Pelvis"]
            root = p + m @ (self.pivot[up] - self.pivot["Pelvis"])
            ru, rl, self.stretch[up] = self.two(m, root, c["ft" + t], c["kn" + t], up)
            j[up] = (root, ru)
            j[low] = (root + ru @ (self.pivot[low] - self.pivot[up]), rl)
            a, y, r = c["fr" + t]
            j[end] = (j[low][0] + rl @ (self.pivot[end] - self.pivot[low]), RY(y) @ RZ(-r) @ RX(a))
        self.child(j, "FingersL", RZ(-FIST * float(c["fing"][0])))
        self.child(j, "Scepter", np.eye(3))
        return j

    # ── висящее
    def hang(self, js, rows):
        """Плащ, ткань, цепь, кисти и хвост по всем кадрам js (60 к/с); rows — каналы tail, high, robe по кадрам."""
        n, step = len(js), np.full(len(js), 1.0 / FPS)

        def pull(pts, soft=1.6):
            """Ускорение точки по кадрам, стады/с²."""
            p = gaussian_filter1d(np.array(pts), soft, axis=0, mode="nearest")
            v = np.gradient(p, 1 / FPS, axis=0) if n > 2 else p * 0
            a = np.gradient(v, 1 / FPS, axis=0) if n > 2 else p * 0
            size = np.linalg.norm(a, axis=1, keepdims=True)
            return a / np.maximum(size, 1e-9) * (260 * np.tanh(size / 260))

        self.cape(js, rows["robe"], step, pull)
        self.skirt(js, step, pull)
        # цепь на груди: отходит только вперёд
        off = self.pivot["Chain"] - self.pivot["Torso"]
        goal = [j["Torso"][1] @ RX(-min(max(0.5 * pitch_of(j["Torso"][1]), 0.0), 14.0)) for j in js]
        turn = follow(goal, step, 2.0, 0.22, 11.0, pull([j["Torso"][0] + j["Torso"][1] @ off for j in js]), DOWN, 5.0, 0.7)
        for j, m in zip(js, turn):
            r = log(j["Torso"][1].T @ m)
            self.child(j, "Chain", exp((min(r[0], 1.0), r[1] * 0.3, r[2] * 0.7)))
        # кисти посоха: маятник
        off = self.pivot["Tassels"] - self.pivot["Scepter"]
        for j in js:
            self.child(j, "Tassels", np.eye(3))
        goal = [RY(yaw_of(j["Torso"][1])) for j in js]
        turn = follow(goal, step, 1.05, 0.15, 64.0, pull([j["Tassels"][0] for j in js]), DOWN, 15.0, 0.8)
        for j, m in zip(js, turn):
            j["Tassels"] = (j["Tassels"][0], m)
        self.tail(js, rows["tail"], rows["high"], step)
        return js

    def cape(self, js, robe, step, pull):
        """Плащ: верх висит от воротника и не входит в спину, низ догоняет его; полотнища низа держатся вместе, края чуть отстают."""
        n = len(js)
        chest = [j["Torso"][1] for j in js]
        off = self.pivot["Cape"] - self.pivot["Torso"]
        goal, base = [], []
        for i, m in enumerate(chest):
            plumb = log(m.T @ RY(yaw_of(m)))
            v = cap(np.array([plumb[0], 0, 0.45 * plumb[2]]), 50.0)
            a = max(min(float(v[0]), 34.0), 0.0) * 0.8 + float(robe[i][0])
            base.append(float(robe[i][0]))
            goal.append(m @ RZ(v[2]) @ RX(a))
        turn = follow(goal, step, 1.25, 0.34, 15.0, pull([j["Torso"][0] + j["Torso"][1] @ off for j in js]), DOWN, 7.0, 0.65)
        top = []
        for i, m in enumerate(turn):
            r = log(chest[i].T @ m)
            top.append(np.array([max(r[0], min(base[i], 0.0) - 1.0), r[1] * 0.35, r[2]]))  # от спины — свободно, в спину — нет
        # низ: общий сгиб на пружине от верха, края — от поворота тела
        world = [chest[i] @ exp(top[i]) for i in range(n)]
        aim = []
        for i, m in enumerate(world):
            p = pitch_of(m)
            aim.append(m @ RX(max(min(-0.55 * p + 2.0, 20.0), -7.0) + float(robe[i][1])))
        spot = self.pivot["Cape2"] - self.pivot["Cape"]
        acc = pull([js[i]["Torso"][0] + chest[i] @ off + world[i] @ spot for i in range(n)])
        hung = follow(aim, step, 0.95, 0.3, 24.0, acc, DOWN, 9.0, 0.6)
        bend = np.array([pitch_of(world[i].T @ hung[i]) for i in range(n)])
        rate = np.gradient(gaussian_filter1d(np.unwrap([math.radians(yaw_of(m)) for m in chest]), 6, mode="nearest")) * FPS if n > 2 else np.zeros(n)
        rate = np.degrees(rate)
        t = np.arange(n) / FPS

        def soft(a):
            """Сгиб — в пределах: плавно упирается, а не обрывается."""
            mid, half = (BEND - 9.0) / 2, (BEND + 9.0) / 2
            return mid + half * np.tanh((a - mid) / half)
        lag = 6.0 * np.tanh(rate / 60.0)
        rows = {"Cape2": soft(bend + 1.2 * np.sin(2 * math.pi * (t / 3.0))), "CapeL": soft(bend + lag + 1.5 * np.sin(2 * math.pi * (t / 3.0 + 0.2))),
                "CapeR": soft(bend - lag + 1.5 * np.sin(2 * math.pi * (t / 3.0 - 0.2)))}
        top = np.array(top)

        def lay(i, more=0.0, part=None, own=0.0):
            j = js[i]
            self.child(j, "Cape", exp(top[i] + (more, 0, 0)))
            for name in HEM:
                self.child(j, name, RX(min(rows[name][i] + 0.6 * more + (own if name == part else 0.0), BEND + 2)))
        # край не под землёй и не в ногах: отводится назад весь плащ
        push = np.zeros(n)
        for i in range(n):
            lay(i)

            def bad(a):
                lay(i, a)
                j = js[i]
                return self.low(j, *HEM) < 0.07 or any(self.inside(j, name, b) - self.rest[name, b] > 0.05 for name in HEM for b in LEGS)
            if bad(0.0):
                lo, hi = 0.0, 60.0
                for _ in range(8):
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if bad(mid) else (lo, mid)
                push[i] = hi
        self.pushed = float(push.max()) if n else 0.0
        push = even(push, 11, 4.0) if push.max() > 0 else push
        for i in range(n):
            lay(i, push[i])

    def skirt(self, js, step, pull):
        """Красная ткань: висит между ног отвесно, бёдра толкают её вперёд; вбок с тазом не уезжает."""
        off = self.pivot["Skirt"] - self.pivot["Pelvis"]
        goal, edge = [], []
        for j in js:
            m, most = j["Pelvis"][1], 0.0
            for t in SIDES:
                d = m.T @ (j["LegLower" + t][0] - j["LegUpper" + t][0])
                most = max(most, math.degrees(math.atan2(d[2], -d[1])) - 10.0)
            edge.append(-0.32 * most)
            plumb = log(m.T @ RY(yaw_of(m)))
            goal.append(m @ RZ(0.8 * plumb[2]) @ RX(max(min(float(plumb[0]), edge[-1]), -60.0)))
        turn = follow(goal, step, 1.35, 0.32, 13.0, pull([j["Pelvis"][0] + j["Pelvis"][1] @ off for j in js]), DOWN, 7.0, 0.7)
        held = []
        for j, m, e in zip(js, turn, edge):
            r = log(j["Pelvis"][1].T @ m)
            held.append(np.array([min(r[0], e + 1.0), 0.0, r[2]]))
        push = np.zeros(len(js))
        for i, j in enumerate(js):
            def bad(a):
                self.child(j, "Skirt", exp(held[i] - (a, 0, 0)))
                return self.low(j, "Skirt") < 0.04 or any(self.inside(j, "Skirt", b) - self.rest["Skirt", b] > 0.04 for b in LEGS)
            if bad(0.0):
                lo, hi = 0.0, 60.0
                for _ in range(8):
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if bad(mid) else (lo, mid)
                if hi > 59:  # нога прошла поперёк ткани: угол, где она задета меньше всего
                    deep = []
                    for a in range(0, 50, 5):
                        bad(a)
                        deep.append(max(self.inside(j, "Skirt", b) - self.rest["Skirt", b] for b in LEGS) + 0.002 * a)
                    hi = 5.0 * int(np.argmin(deep))
                push[i] = hi
        push = even(push, 9, 3.0) if push.max() > 0 else push
        for i, j in enumerate(js):
            self.child(j, "Skirt", exp(held[i] - (push[i], 0, 0)))

    def tail(self, js, tail, high, step):
        """Хвост лежит на земле: корень идёт за тазом, дальше каждое звено поворачивается позже."""
        face = np.degrees(np.unwrap([math.radians(yaw_of(j["Pelvis"][1])) for j in js]))
        face = gaussian_filter1d(face, 4, mode="nearest")
        prev, yaws = None, []
        for k, (freq, damp, share) in enumerate(((1.7, 0.5, 0.85), (1.25, 0.42, 0.6), (1.0, 0.36, 0.45))):
            aim = face * share + tail[:, k]
            if prev is not None:  # тянет за собой: треть поворота предыдущего звена от его спокойного места
                aim = aim + 0.35 * (prev - (face * 0.85 + tail[:, k - 1]))
            turn = follow([RY(a) for a in aim], step, freq, damp, 40.0, None, None, 0.0, 0.3)
            prev = np.degrees(np.unwrap([math.radians(yaw_of(m)) for m in turn]))
            yaws.append(prev)
        angles = np.arange(-60.0, 125.0, 0.5)
        c, s = np.cos(np.radians(angles)), np.sin(np.radians(angles))

        def pitch(off, drop, was):
            """Наклон, при котором конец звена опускается на drop (стады, минус — вниз)."""
            y = off[1] * c - off[2] * s - drop
            i = np.where(y[:-1] * y[1:] <= 0)[0]
            if not len(i):
                return angles[int(np.argmin(np.abs(y)))]
            i = i[int(np.argmin(np.abs(angles[i] - was)))]
            return angles[i] + 0.5 * y[i] / (y[i] - y[i + 1])
        a1 = a2 = 0.0
        for i, j in enumerate(js):
            p, m = j["Pelvis"]
            root = p + m @ (self.pivot["Tail1"] - self.pivot["Pelvis"])
            off = self.pivot["Tail2"] - self.pivot["Tail1"]
            a1 = pitch(off, high[i][0] * self.k - root[1], a1)
            r = RY(yaws[0][i]) @ RX(a1)
            j["Tail1"] = (root, r)
            root = root + r @ off
            off = self.pivot["Tail3"] - self.pivot["Tail2"]
            a2 = pitch(off, 37 * self.k - root[1], a2)
            r = RY(yaws[1][i]) @ RX(a2)
            j["Tail2"] = (root, r)
            j["Tail3"] = (root + r @ off, RY(yaws[2][i]) @ self.curl)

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
