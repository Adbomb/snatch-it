"""Скелет босса с длинными руками (D142): стоит и ходит на кулаках, на две ноги встаёт для рёва и ударов.

Общий для боссов этого сложения (пёс, потом Йети и Дракон): части Torso, Head, Jaw, Tail, Eyelid*, Ear*, FUpper*, FLower*,
BUpper*, BLower*, Chain* (хвоста, ушей, цепей может не быть). Числа — из assets/models/<Имя>.rig.json (точки вращения,
выпуклые оболочки частей) и <Имя>.poses.json (принятые позы, концы рук и ног, ход века). Оси Roblox, стады, лицо — +Z.
  Rig.limb   — рука или нога к точке: локоть — петля, плоскость сгиба задаёт pole; части не крутятся вокруг своей оси,
               у предела длины рука смягчается (REACH), а не щёлкает;
  Rig.solve  — кадр: корпус, голова, пасть, уши, хвост, веки, руки и ноги; стоящий кулак или ступня — на земле нижней точкой;
  Rig.hang   — цепи: маятник с запаздыванием, не входит в тело и не уходит под пол;
  Rig.turns  — Transform суставов для игры.
Клипы — fist_clips.py, бой — dog2_fight.py. Зависит только от numpy.
"""

import json
import math
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SIDES = (("L", 1.0), ("R", -1.0))
REACH = 0.95  # доля длины, с которой рука начинает смягчаться
CHAIN_TOP = 0.5  # косинус наибольшего отклонения цепи от отвеса
DOWN = np.array([0.0, -1.0, 0.0])


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def about(axis, deg):
    """Поворот вокруг оси."""
    x, y, z = unit(np.asarray(axis, float))
    a = math.radians(deg)
    c, s, d = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[c + x * x * d, x * y * d - z * s, x * z * d + y * s], [y * x * d + z * s, c + y * y * d, y * z * d - x * s], [z * x * d - y * s, z * y * d + x * s, c + z * z * d]])


def rot(p=0.0, r=0.0, y=0.0):
    """Градусы: p — носом вниз, r — набок, y — вокруг вертикали. Как rot в dog2_poses.py, но в осях Roblox."""
    return about((0, 1, 0), y) @ about((0, 0, 1), -r) @ about((1, 0, 0), p)


def align(a, b):
    """Кратчайший поворот a → b."""
    a, b = unit(a), unit(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.9999:
        return about(np.cross(a, (1, 0, 0) if abs(a[0]) < 0.9 else (0, 0, 1)), 180)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def quat(m):
    """Матрица → x, y, z, w (w ≥ 0)."""
    w = [1 + m[0, 0] - m[1, 1] - m[2, 2], 1 - m[0, 0] + m[1, 1] - m[2, 2], 1 - m[0, 0] - m[1, 1] + m[2, 2], 1 + m[0, 0] + m[1, 1] + m[2, 2]]
    i = int(np.argmax(w))
    s = 2 * math.sqrt(max(w[i], 1e-12))
    if i == 3:
        q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, s / 4]
    elif i == 0:
        q = [s / 4, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
    elif i == 1:
        q = [(m[0, 1] + m[1, 0]) / s, s / 4, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
    else:
        q = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, s / 4, (m[1, 0] - m[0, 1]) / s]
    q = np.array(q) / np.linalg.norm(q)
    return -q if q[3] < 0 else q


def mat(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def euler(m):
    """Обратно к rot: p, r, y."""
    return np.degrees([math.atan2(-m[1, 2], m[1, 1]), -math.asin(min(max(m[1, 0], -1), 1)), math.atan2(-m[2, 0], m[0, 0])])


def angle(a, b):
    """Угол между поворотами, градусы."""
    return math.degrees(math.acos(min(max((np.trace(a.T @ b) - 1) / 2, -1), 1)))


def frame(d, n):
    """Рамка звена: вдоль d, петля n."""
    d = unit(d)
    n = unit(n - d * (d @ n))
    return np.column_stack([d, n, np.cross(d, n)])


def soften(length, full):
    """Длина руки: до REACH — как есть, дальше — всё медленнее, до полной не доходит."""
    k, free = length / full, 0.995 - REACH
    return length if k <= REACH else full * (REACH + free * (1 - math.exp(-(k - REACH) / free)))


class Rig:
    def __init__(self, name):
        with open(os.path.join(ROOT, "assets", "models", f"{name}.rig.json"), encoding="utf-8") as f:
            self.data = json.load(f)
        with open(os.path.join(ROOT, "assets", "models", f"{name}.poses.json"), encoding="utf-8") as f:
            more = json.load(f)
        parts = self.data["parts"]
        self.name, self.order = name, self.data["order"]
        self.parent = {n: parts[n]["parent"] for n in self.order}
        self.pivot = {n: np.array(parts[n]["pivot"]) for n in self.order}
        self.hull = {n: np.array(parts[n]["hull"]) for n in self.order}
        self.tip = {n: np.array(v) for n, v in more["tips"].items()}
        self.lids = {t: np.array(v) for t, v in more["lids"].items()}
        self.limbs = [(k + "Upper" + t, k + "Lower" + t) for k in "FB" for t, _ in SIDES]
        self.bones = {}
        for up, low in self.limbs:
            a, b = self.pivot[low] - self.pivot[up], self.tip[low]
            n = unit(np.cross(a, b))
            self.bones[up] = (np.linalg.norm(a), np.linalg.norm(b), frame(a, n), frame(b, n))
        self.poses = {k: {n: (np.array(v[:3]), np.array(v[3:]).reshape(3, 3)) for n, v in p.items()} for k, p in more["poses"].items()}

    # ── кинематика: j[часть] = (место точки вращения, поворот) в осях модели
    def child(self, j, n, r=None, move=None, size=1.0):
        p, m = j[self.parent[n]]
        off = (self.pivot[n] - self.pivot[self.parent[n]]) * size
        j[n] = (p + m @ (off if move is None else off + move * size), m if r is None else m @ r)

    def limb(self, j, up, low, goal, pole, twist=(0.0, 0.0), size=1.0):
        """Рука или нога: конец — в goal (не достаёт — тянется к нему), локоть — в сторону pole. twist — поворот плеча и
        предплечья вокруг своей оси, градусы."""
        body, m = j[self.parent[up]]
        root = body + m @ ((self.pivot[up] - self.pivot[self.parent[up]]) * size)
        a, b, fa, fb = self.bones[up]
        a, b = a * size, b * size
        way = goal - root
        far = np.linalg.norm(way)
        d = min(max(soften(far, a + b), abs(a - b) * 1.05), (a + b) * 0.995)
        way = way / max(far, 1e-6)
        side = unit(pole - way * (pole @ way))
        q = (a * a - b * b + d * d) / (2 * d)
        elbow = root + way * q + side * math.sqrt(max(a * a - q * q, 0))
        n = np.cross(side, way)
        u, l = elbow - root, root + way * d - elbow
        ru, rl = frame(u, n) @ fa.T, frame(l, n) @ fb.T
        if twist[0]:
            ru = about(u, twist[0]) @ ru
        if twist[1]:
            rl = about(l, twist[1]) @ rl
        j[up], j[low] = (root, ru), (elbow, rl)
        return far / (a + b)

    def read(self, j, up, low, size=1.0):
        """Обратно: конец, pole и twist готовой руки или ноги."""
        (root, ru), (elbow, rl) = j[up], j[low]
        tip = elbow + rl @ self.tip[low] * size
        way = unit(tip - root)
        side = elbow - root
        side = unit(side - way * (side @ way))
        n = np.cross(side, way)
        _, _, fa, fb = self.bones[up]
        out = []
        for d, r, f in ((elbow - root, ru, fa), (tip - elbow, rl, fb)):
            rest = frame(d, n) @ f.T
            v = r @ rest.T
            axis = np.array([v[2, 1] - v[1, 2], v[0, 2] - v[2, 0], v[1, 0] - v[0, 1]])
            turn = math.atan2(float(axis @ unit(d)) / 2, (np.trace(v) - 1) / 2)
            out.append(math.degrees(turn))
        return tip, side, tuple(out)

    def low(self, j, part, size=1.0):
        """Нижняя точка части."""
        p, m = j[part]
        return p[1] + float((self.hull[part] @ m[1]).min()) * size

    def tip_at(self, j, low, size=1.0):
        p, m = j[low]
        return p + m @ self.tip[low] * size

    def lid(self, side, k):
        """Веко: k = 0 — закрыто, 1 — открыто. Сдвиг и поворот относительно головы."""
        row = self.lids[side]
        x = min(max(k, 0.0), 1.0) * (len(row) - 1)
        i = min(int(x), len(row) - 2)
        a, b = row[i], row[i + 1]
        v = a + (b - a) * (x - i)
        return v[:3], mat(v[3:])

    def solve(self, s, floor=0.0):
        """Кадр по числам s: pos, turn — корпус; head, tail (градусы p, r, y), jaw, ears (вперёд, вбок), lid;
        на руку и ногу (FL, FR, BL, BR): goal — конец (в осях модели), pole, twist, h — высота нижней точки над
        полом и plant 0…1 — насколько её держать (0 — конец просто в goal, но не ниже пола)."""
        j = {"Torso": (np.asarray(s["pos"], float), rot(*s["turn"]))}
        self.child(j, "Head", rot(*s["head"]))
        self.child(j, "Jaw", rot(s["jaw"]))
        if "Tail" in self.parent:
            self.child(j, "Tail", rot(*s["tail"]))
            if self.low(j, "Tail") < floor:  # хвост лежит на полу, а не под ним
                lo, hi = 0.0, 80.0
                for _ in range(9):
                    mid = (lo + hi) / 2
                    self.child(j, "Tail", rot(s["tail"][0] + mid, *s["tail"][1:]))
                    lo, hi = (mid, hi) if self.low(j, "Tail") < floor else (lo, mid)
                self.child(j, "Tail", rot(s["tail"][0] + hi, *s["tail"][1:]))
        for t, side in SIDES:
            if "Ear" + t in self.parent:
                self.child(j, "Ear" + t, rot(s["ears"][0], s["ears"][1] * side))
            if "Eyelid" + t in self.parent:
                move, r = self.lid(t, s["lid"])
                self.child(j, "Eyelid" + t, r, move)
        for up, low in self.limbs:
            own = s[up[0] + up[-1]]
            goal = np.array(own["goal"], float)
            for _ in range(6):
                self.limb(j, up, low, goal, np.asarray(own["pole"], float), own.get("twist", (0, 0)))
                over = self.low(j, low) - floor
                miss = (over - own.get("h", 0.0)) * own["plant"]
                miss = min(miss, over)  # под пол — никогда
                if abs(miss) < 0.004:
                    break
                goal[1] -= miss
        return j

    # ── цепи
    def hang(self, j, t, d, floor=None, size=1.0):
        """Цепь t вдоль d (мир): не назад в живот и не ниже пола — ложится на него вперёд и наружу. Возвращает, как легла."""
        name, s = "Chain" + t, dict(SIDES)[t]
        body = j["Torso"][1]
        inner = body.T @ d
        inner[2] = max(inner[2], 0.0)
        inner[0] = max(inner[0] * s, -0.05) * s
        d = body @ unit(inner)
        out = about((0, 1, 0), s * 35) @ np.array([0.0, 0.0, 1.0])  # куда ложиться: вперёд и наружу
        out = unit(out - d * (out @ d))

        def put(deg):
            a = math.radians(deg)
            v = body.T @ (d * math.cos(a) + out * math.sin(a))
            v[2] = max(v[2], 0.0)
            self.child(j, name, align(DOWN, v), size=size)
            return self.low(j, name, size)
        if floor is not None and put(0.0) < floor:
            lo, hi = 0.0, 100.0
            for _ in range(12):
                mid = (lo + hi) / 2
                if put(mid) < floor:
                    lo = mid
                else:
                    hi = mid
            put(hi)
        else:
            put(0.0)
        return j[name][1] @ DOWN

    def swing(self, js, dt, floor=0.0, loop=False, cuts=(), size=None, gravity=30.0, damp=0.45, start=None):
        """Маятник цепей по кадрам js: отстают от корпуса и докачиваются. loop — цикл: гоняем до повторения. start — куда
        цепи отнесены в начале плана (мир): дальше доходят сами."""
        if "ChainL" not in self.parent:
            return
        length = 0.66 * float(np.ptp(self.hull["ChainL"][:, 1]))
        for t, _ in SIDES:
            v = np.zeros(3)
            d = None
            count = len(js) * (4 if loop else 1)
            was = [None, None]
            for i in range(count):
                k = i % len(js)
                j = js[k]
                z = 1.0 if size is None else size[k]
                self.child(j, "Chain" + t, size=z)
                p = j["Chain" + t][0]
                if d is None or k in cuts:
                    d, v, was = DOWN.copy() if start is None else unit(np.asarray(start, float)), np.zeros(3), [p, p]
                    d = self.hang(j, t, d, floor, z)
                    continue
                step = dt if np.isscalar(dt) else dt[k]
                for _ in range(4):  # мелкими шагами — не раскачивается
                    h = step / 4
                    acc = (p - 2 * was[1] + was[0]) / (step * step)
                    acc = acc * min(1.0, 60.0 / max(np.linalg.norm(acc), 1e-6))  # толчок не закручивает цепь
                    pull = DOWN * gravity - acc
                    force = (pull - d * (pull @ d)) / (length * z)
                    v = (v + force * h) * math.exp(-2 * damp * math.sqrt(gravity / (length * z)) * h)
                    d = unit(d + v * h)
                    if d[1] > -CHAIN_TOP:  # выше не взлетает: палкой поперёк морды цепь не висит
                        flat = unit(d * (1, 0, 1))
                        d = flat * math.sqrt(1 - CHAIN_TOP**2) + DOWN * CHAIN_TOP
                        v = v - d * (v @ d)
                        v[1] = min(v[1], 0.0)
                was = [was[1], p]
                got = self.hang(j, t, d, floor, z)
                if np.linalg.norm(got - d) > 0.01:  # упёрлась в тело или пол — дальше не идёт
                    push = unit(got - d)
                    v = v - push * min(v @ push, 0.0)
                    d = got

    # ── для игры
    def turns(self, j, size=1.0):
        """Transform суставов: часть → (сдвиг, поворот) от родителя, корпус — от покоя."""
        out = {}
        for n in self.order:
            p, m = j[n]
            up = self.parent[n]
            if up is None:
                out[n] = (p - self.pivot[n], m)
            else:
                q, w = j[up]
                out[n] = (w.T @ (p - q) - (self.pivot[n] - self.pivot[up]) * size, w.T @ m)
        return out
