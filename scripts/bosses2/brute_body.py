"""Живое тело Барахольщика (босс 2, D142 п. 14): скелет из 36 частей, позы в точках листа, руки и ноги к точке, висящие вещи.

Кадр тела — числа каналов (CHANNELS): таз и грудь ходят порознь вокруг пояса, голова держит свой поворот в мире, кисть задана местом
относительно груди, стопа — местом на земле. Всё, что висит, считается по времени: рюкзак — тяжёлый груз на пружине (отстаёт,
перелетает, подпрыгивает), фонари, сковорода, ковш и цепь — маятники, хвост шарфа и полы юбки висят отвесно и не входят в тело и бёдра.
Позы пишутся теми же числами, что в scripts/blender/bosses2/brute2_poses.py: точка листа — (отступ, столбец вида сбоку, строка), поворот —
(носом вниз, верхом к левому боку, лицом к левому боку), градусы. Сами кадры — в осях Roblox: X — левый бок, Y — вверх, Z — вперёд, стады.
Зависит от: beast.py и fist_rig.py (повороты, пружины — только чтение), assets/models/Boss2Brute2.rig.json (точки и оболочки частей).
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

RIG = os.environ.get("BRUTE_RIG") or os.path.join(ROOT, "assets", "models", "Boss2Brute2.rig.json")
CY, GROUND, KP = 1560.0, 1200.0, 0.0115  # ось листа, земля, стадов на точку (d107_boss_kit)
LID_OPEN, FIST_TURN = 106.0, 104.0  # brute2.LID_OPEN, brute2_armr.FIST_TURN
SIDES = ("L", "R")
UP = np.array([0.0, 1.0, 0.0])
CHANNELS = {"hip": 3, "pel": 3, "chest": 3, "head": 3, "jaw": 1, "lid": 1, "brow": 2, "fing": 1, "gear": 1, "hook": 3, "sack": 3, "sacky": 1}
for _t in SIDES:
    CHANNELS |= {"ha" + _t: 3, "po" + _t: 3, "hr" + _t: 3, "pad" + _t: 3, "sh" + _t: 1, "ps" + _t: 1, "ft" + _t: 3, "fr" + _t: 3, "kn" + _t: 3}
HUNG = ("Sack", "GearSack", "LampL", "LampR", "Pans", "Ladle", "Chain", "Loop", "ScarfTail", "SkirtF", "SkirtB")


def RX(a):
    return about((1, 0, 0), a)


def RY(a):
    return about((0, 1, 0), a)


def RZ(a):
    return about((0, 0, 1), a)


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот позы: x — носом вниз, y — верхом к левому боку, z — лицом к левому боку."""
    return RY(z) @ RZ(-y) @ RX(x)


def sheet(v):
    """Направление на листе (отступ, столбец, строка) → оси Roblox."""
    return np.array([v[0], -v[2], -v[1]], float)


def yaw_of(m):
    """Куда смотрит часть, без наклона: поворот вокруг вертикали, градусы."""
    f = m @ np.array([0.0, 0.0, 1.0])
    return math.degrees(math.atan2(f[0], f[2]))


def pitch_of(rel):
    """Наклон вперёд (носом вниз) поворота rel, градусы."""
    d = rel @ DOWN
    return math.degrees(math.atan2(-d[2], -d[1]))


class Brute:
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
        # оси: кулак, шестерни, рукоять крюка (направления листа, brute2_armr.Frame и brute2_junk.GEAR_AXIS)
        d = unit(np.array([-24.0, -10.0, 136.0]))
        e, f = np.array([-math.cos(math.radians(30)), -math.sin(math.radians(30)), 0]), None
        self.gear_arm = unit(sheet(e - d * (e @ d)))
        d = unit(np.array([-10.0, -15.0, 66.0]))
        c, s = math.cos(math.radians(34)), math.sin(math.radians(34))
        e = unit(np.array([-c, -s, 0]) - d * (np.array([-c, -s, 0]) @ d))
        f = np.array([s, -c, 0])
        self.fist = unit(sheet(f - d * (f @ d) - e * (f @ e)))
        self.gear_sack = unit(np.array([0.2, 0.0, 0.98]))
        self.rod = unit(np.array([0.13, -0.47, 1.0]))
        self.bones = {}
        for up, low, end in [("Arm" + k + t, m + t, n + t) for t in SIDES for k, m, n in (("Upper", "ArmLower", "Hand"),)] + [("LegUpper" + t, "LegLower" + t, "Foot" + t) for t in SIDES]:
            self.bones[up] = (low, end, self.pivot[low] - self.pivot[up], self.pivot[end] - self.pivot[low])
        self.rolls = {t: self._roll("Foot" + t) for t in SIDES}
        self.stretch = {}
        # свободный край ткани: пришитый верх (треть длины) сидит в теле всегда
        self.free = {n: self.hull[n][self.hull[n][:, 1] < 0.35 * self.hull[n][:, 1].min()] for n in ("ScarfTail", "SkirtF")}
        self.planes = {n: ConvexHull(self.hull[n]).equations for n in ("Torso", "Pelvis")}
        built = {n: (self.pivot[n], np.eye(3)) for n in self.order}
        self.rest = {(n, k): self.inside(built, n, k) for n, k in (("ScarfTail", "Torso"), ("SkirtF", "Torso"), ("SkirtF", "Pelvis"))}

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
        """Насколько глубоко свободный край ткани name сидит в оболочке тела body, стады."""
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

    # ── поза в числах листа → каналы
    def pose(self, torso=(0, 0, 0), move=(0, 0, 0), pel=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), jaw=0.0, lid=1.0, brow=(0.0, 0.0), fing=0.0,
             L=((102, 1618, 1142), (0, 0, 0)), R=((-102, 1618, 1142), (0, 0, 0)), aL=None, aR=None, padL=(0, 0, 0), padR=(0, 0, 0), sh=(0.0, 0.0), pads=(0.45, 0.45), hook=(0, 0, 0)):
        """Как brute2_poses.pose: aL, aR — (запястье, куда локоть, поворот кисти в мире или ("grip", куда крюк, доводка))."""
        chest = rot(*torso)
        c = {"hip": np.array([move[0] * self.k, -move[2] * self.k, -move[1] * self.k]), "chest": log(chest), "pel": log(chest @ rot(*pel)), "head": log(chest @ rot(*neck) @ rot(*head)),
             "jaw": [jaw], "lid": [lid], "brow": brow, "fing": [fing], "gear": [0.0], "hook": log(rot(*hook)), "sack": np.zeros(3), "sacky": [0.0]}
        waist = self.pivot["Torso"] + c["hip"]
        for t, foot, arm, pad, s, share in (("L", L, aL, padL, sh[0], pads[0]), ("R", R, aR, padR, sh[1], pads[1])):
            side = 1 if t == "L" else -1
            c["ft" + t], c["fr" + t] = self.at(foot[0]), np.array([foot[1][0], foot[1][2], foot[1][1]], float)  # наклон, вбок, набок
            c["kn" + t] = np.array(foot[2] if len(foot) > 2 else (0.25 * side, 0.0, 1.0), float)
            wrist, pole, hand = arm or (None, None, None)
            goal = self.at(wrist) if arm else self.pivot["Hand" + t]
            pole = np.array(pole if arm else (side, 0, -0.5), float)
            root = waist + chest @ (self.pivot["ArmUpper" + t] - self.pivot["Torso"])
            _, low, _ = self.two(chest, root, goal, pole, "ArmUpper" + t)
            if hand is None:
                turn = np.eye(3)
            elif hand[0] == "grip":
                turn = low.T @ self.grip(low, np.array(hand[1], float), hand[2])
            else:
                turn = low.T @ rot(*hand)
            c["ha" + t], c["po" + t], c["hr" + t] = chest.T @ (goal - waist), chest.T @ pole, log(turn)
            c["pad" + t], c["sh" + t], c["ps" + t] = log(rot(*pad)), [s], [share]
        c = {k: np.array(v, float) for k, v in c.items()}
        j = self.body(c)
        for t in SIDES:  # вытянутая нога сидящего: стопа там, куда она достаёт
            if np.linalg.norm(j["Foot" + t][0] - c["ft" + t]) > 0.02:
                p, m = j["Pelvis"]
                root = p + m @ (self.pivot["LegUpper" + t] - self.pivot["Pelvis"])
                c["ft" + t] = root + (j["Foot" + t][0] - root) * 0.972  # запас: таз шевельнётся — стопа не потащится
                c["ft" + t][1] -= min(self.low({"Foot" + t: (c["ft" + t], j["Foot" + t][1])}, "Foot" + t), 0.0)
        return c

    def grip(self, low, aim, lean):
        """Кисть с крюком на продолжении предплечья: крюк смотрит на aim (мир), запястье доводит его ещё на lean градусов."""
        f = unit(low @ self.bones["ArmUpperL"][3])
        h = low @ self.rod
        h, to = unit(h - f * (h @ f)), unit(aim - f * (aim @ f))
        spin = about(f, math.degrees(math.atan2(f @ np.cross(h, to), h @ to)))
        return about(np.cross(to, f), lean if aim @ f > 0 else -lean) @ spin @ low

    # ── кадр тела без висящих вещей
    def body(self, c, pins=None):
        """c — каналы кадра; pins — {сторона: (запястье, поворот кисти, вес)}: рука упёрта в место в мире."""
        waist, chest = self.pivot["Torso"] + c["hip"], exp(c["chest"])
        head = exp(c["head"])
        j = {"Torso": (waist, chest), "Pelvis": (waist, exp(c["pel"]))}
        self.child(j, "Neck", exp(cap(log(chest.T @ head) * 0.36, 20.0)))
        self.child(j, "Head", np.eye(3))
        j["Head"] = (j["Head"][0], head)
        self.child(j, "Jaw", RX(max(float(c["jaw"][0]), 0.0)))
        self.child(j, "Lids", RX(LID_OPEN * (1 - min(max(float(c["lid"][0]), 0.0), 1.0))))
        self.child(j, "BrowL", RZ(-c["brow"][0]))
        self.child(j, "BrowR", RZ(-c["brow"][1]))
        for t in SIDES:
            up, low, end = "ArmUpper" + t, "ArmLower" + t, "Hand" + t
            root = waist + chest @ (self.pivot[up] - self.pivot["Torso"])
            goal, pole = waist + chest @ c["ha" + t], chest @ c["po" + t]
            pin = (pins or {}).get(t)
            if pin:
                goal = goal + (pin[0] - goal) * pin[2]
            ru, rl, self.stretch[up] = self.two(chest, root, goal, pole, up)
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
        self.child(j, "Hook", exp(c["hook"]))
        self.child(j, "Fingers", about(self.fist, FIST_TURN * float(c["fing"][0])))
        self.child(j, "GearArm", about(self.gear_arm, float(c["gear"][0])))
        return j

    # ── висящее
    def hang(self, js, rows, spin=None):
        """Груз и подвески по всем кадрам js (60 к/с); rows — каналы: добавка к рюкзаку (sack, sacky). spin — угол большой шестерни по кадрам."""
        n, step = len(js), np.full(len(js), 1.0 / FPS)

        def pull(pts, soft=1.6):
            """Ускорение точки по кадрам, стады/с²."""
            p = gaussian_filter1d(np.array(pts), soft, axis=0, mode="nearest")
            v = np.gradient(p, 1 / FPS, axis=0) if n > 2 else p * 0
            a = np.gradient(v, 1 / FPS, axis=0) if n > 2 else p * 0
            size = np.linalg.norm(a, axis=1, keepdims=True)
            return a / np.maximum(size, 1e-9) * (260 * np.tanh(size / 260))

        def place(name, parent, turns, moves=None):
            off = self.pivot[name] - self.pivot[parent]
            for i, j in enumerate(js):
                p, m = j[parent]
                j[name] = (p + m @ (off if moves is None else off + moves[i]), turns[i])

        # рюкзак: груз выше спины — отстаёт от груди, качается и подпрыгивает
        chest = [j["Torso"][1] for j in js]
        com = self.pivot["Sack"] - self.pivot["Torso"] + self.middle["Sack"]
        acc = pull([j["Torso"][0] + j["Torso"][1] @ com for j in js])
        turn = follow(chest, step, 1.45, 0.3, 7.5, acc, unit(np.array([0, 1.0, -0.25])), 7.0, 0.62)
        lift, y, v = [], 0.0, 0.0
        for i in range(n):
            a = float(acc[i] @ (chest[i] @ UP))
            for _ in range(4):
                h = 1 / FPS / 4
                v += (-190.0 * y - 2 * 0.3 * 13.8 * v - 0.55 * a) * h
                y += v * h
            if y < -0.1:
                y, v = -0.1, max(v, 0.0)
            lift.append(UP * (min(y, 0.3) + 0.35 * max(y - 0.3, 0)))
        extra = rows["sack"], rows["sacky"]
        self_turn = [turn[i] @ exp(extra[0][i]) for i in range(n)]
        place("Sack", "Torso", self_turn, [lift[i] + UP * float(extra[1][i][0]) for i in range(n)])
        for i, j in enumerate(js):
            p, m = j["Sack"]
            j["Sack"] = (p + UP * max(-self.low(j, "Sack"), 0.0), m)  # сел — рюкзак стоит на земле и подпирает спину
            self.child(j, "GearSack", about(self.gear_sack, 0.0 if spin is None else spin[i]))

        # маятники
        for name, up, freq, damp, limit, gain, most in (("LampL", "Sack", 1.0, 0.17, 34, 15, 80), ("LampR", "Sack", 1.08, 0.17, 34, 15, 80), ("Pans", "Sack", 0.92, 0.2, 24, 12, 24), ("Ladle", "Sack", 1.18, 0.2, 26, 12, 20),
                                                        ("Chain", "Hook", 1.15, 0.16, 62, 16, 180)):  # most — дальше от рюкзака не отходит: лежит на нём
            off = self.pivot[name] - self.pivot[up]
            goal = [RY(yaw_of(c)) for c in chest]
            acc = pull([j[up][0] + j[up][1] @ off for j in js])
            hung = follow(goal, step, freq, damp, limit, acc, DOWN, gain, 0.8)
            if most < 90:
                hung = [j[up][1] @ exp(cap(log(j[up][1].T @ m), most)) for j, m in zip(js, hung)]
            place(name, up, hung)
            for j in js:
                self.clear(j, name)
        # петля на рукояти: низ смотрит вниз, пока рукоять не встала отвесно
        spun = []
        for j in js:
            m = j["Hook"][1]
            down, sag = m.T @ DOWN, DOWN - self.rod * (DOWN @ self.rod)
            down = down - self.rod * (down @ self.rod)
            k = min(max((np.linalg.norm(down) - 0.2) / 0.3, 0), 1)
            was = spun[-1] if spun else 0.0
            to = math.degrees(math.atan2(self.rod @ np.cross(sag, down), sag @ down))
            spun.append(was + ((to - was + 180) % 360 - 180) * k)  # кратчайшим путём; у отвесной рукояти петля остаётся, где была
        spun = gaussian_filter1d(np.array(spun), 4.5, mode="nearest")
        for a, j in zip(spun, js):
            self.child(j, "Loop", about(self.rod, a))
        # хвост шарфа: отвесно, но не в грудь; полы юбки: отвесно, но не в бёдра
        self.flap(js, "ScarfTail", "Neck", step, pull, lambda j, i: -3.0, 1.0, -40.0, 1.35, 0.3, 14.0, 9.0)
        self.flap(js, "SkirtF", "Pelvis", step, pull, lambda j, i: -max(self.thigh(j, 1), 0.75 * pitch_of(j["Pelvis"][1].T @ j["Torso"][1]) - 8.0), 1.0, -62.0, 1.25, 0.32, 13.0, 8.0)
        self.flap(js, "SkirtB", "Pelvis", step, pull, lambda j, i: self.thigh(j, -1), -1.0, 50.0, 1.15, 0.32, 13.0, 8.0)
        return js

    def thigh(self, j, way):
        """На сколько отвести полу юбки, чтобы бедро (way = 1 — вперёд, −1 — назад) не вошло в неё."""
        m, most = j["Pelvis"][1], 0.0
        for t in SIDES:
            d = m.T @ (j["LegLower" + t][0] - j["LegUpper" + t][0])
            most = max(most, way * math.degrees(math.atan2(d[2], -d[1])))
        return 5.0 + 0.42 * max(most - 6.0, 0.0)

    def flap(self, js, name, up, step, pull, wall, way, far, freq, damp, limit, gain):
        """Полоса ткани: цель — отвес, но не ближе к телу, чем wall (градусы от родителя), и не дальше far; отстаёт на пружине."""
        off = self.pivot[name] - self.pivot[up]
        lie = "Torso" if name == "ScarfTail" else up  # на чём лежит: хвост шарфа — на груди

        def held(rel, edge):
            p = pitch_of(rel)
            good = min(max(p, far), edge) if way > 0 else max(min(p, far), edge)
            return RX(good - p) @ rel

        goal, edges = [], []
        for i, j in enumerate(js):
            m = j[lie][1]
            edges.append(wall(j, i))
            plumb = m.T @ RY(yaw_of(m))
            v = cap(np.array([log(plumb)[0], 0, log(plumb)[2] * (0.3 if name == "ScarfTail" else 0.6)]), 60.0)
            goal.append(m @ held(exp(v), edges[-1]))
        acc = pull([j[up][0] + j[up][1] @ off for j in js])
        turn = follow(goal, step, freq, damp, limit, acc, DOWN, gain, 0.7)
        for i, j in enumerate(js):
            p, m = j[up]
            w = j[lie][1]
            j[name] = (p + m @ off, w @ held(w.T @ turn[i], edges[i] + 1.0 * way))
        # ткань не входит в тело глубже, чем пришита: отводится наружу
        walls = [k for n, k in self.rest if n == name]
        if walls:
            push = np.zeros(len(js))
            for i, j in enumerate(js):
                p, m = j[name]
                x = j[lie][1] @ np.array([1.0, 0, 0])
                deep = lambda a: max(self.inside({**j, name: (p, about(x, -a) @ m)}, name, k) - self.rest[(name, k)] for k in walls)
                if deep(0.0) > 0.02:
                    lo, hi = 0.0, 45.0
                    for _ in range(9):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if deep(mid) > 0.02 else (lo, mid)
                    push[i] = hi if hi < 44.9 else 0.0
            if push.max() > 0:
                push = even(push, 9, 3.0)
            for a, j in zip(push, js):
                j[name] = (j[name][0], about(j[lie][1] @ np.array([1.0, 0, 0]), -a) @ j[name][1])
        for j in js:
            self.clear(j, name)

    def clear(self, j, name, gap=0.03):
        """Висящее не уходит под землю: ложится на неё от тела."""
        deep = self.low(j, name)
        if deep >= gap:
            return
        p, m = j[name]
        out = p - j["Torso"][0]
        out = unit(np.array([out[0], 0, out[2]])) if name != "ScarfTail" else j["Torso"][1] @ np.array([0, 0, 1.0])
        axis = np.cross(DOWN, out)
        lo, hi = 0.0, 100.0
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
