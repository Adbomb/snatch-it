"""Дракон (босс 10, D142): мягкая кожа и цельное крыло — одни числа для Blender и для счёта движений.

Владелец 2026-12-30: «крылья увеличить», «крылья при движении расходятся, они не цельные», «в корпусе текстура заходит в текстуру». Отсюда два правила:
  кожа — вершина у сустава держится сразу за несколько частей (не больше четырёх, предел Roblox): доля зависит только от места в покое, поэтому
    соседние плиты гнутся вместе и не входят друг в друга. Золото, рога и шары суставов не гнутся: у связки кусков, которые касаются друг друга, одна доля на все вершины;
  крыло — одна плоскость: Fan ставит её от плеча, локоть и пальцы раскрываются только в этой плоскости, как веер. Поза крыла — четыре числа:
    (раскрытие −1…2: ниже 0 — туго сложено, 1 — рука, предплечье и верхний палец почти в линию, 2 — хлопок: пальцы загнуты к земле; азимут: 0 — вбок, 90 — назад, подъём, наклон перепонки назад), градусы от разворота груди, а не от её наклона.
Точки листа — (отступ, столбец вида сбоку, строка); сами счёты — в осях Roblox: X — левый бок, Y — вверх, Z — вперёд, стады.
Зависит от: numpy. Берут: dragon_body.py (движения), dragon2_forms.py, dragon2_wing.py, dragon2_poses.py и dragon2_export.py (Blender).
"""

import math

import numpy as np

STUD = 0.066  # стадов на точку листа при SIZE 4
# крыло: плечо, во сколько раз больше листа; локоть, сгиб и середины пальцев — точки листа до увеличения
ROOT, BIG = (48.0, 1640.0, 640.0), 1.45
ELBOW, WRIST, TIPS = (160.0, 1662.0, 600.0), (186.0, 1608.0, 472.0), ((341.0, 1862.0, 748.0), (236.0, 1797.0, 716.0))
# раскрытие → углы плеча, предплечья и двух пальцев к линии «плечо → вбок», градусы (вверх — плюс); −1 — сложено туго, во сне; 2 — удар крыльями
OPEN = ((-1.0, (14, 163, -6, -13)), (0.0, (45, 126, -14, -24)), (0.5, (24, 88, -30, -56)), (1.0, (12, 18, 8, -38)), (2.0, (44, 36, -28, -66)))


def place(p):
    """Точка листа → оси Roblox, стады."""
    return np.array([p[0], 1060.0 - p[2], 1500.0 - p[1]]) * STUD


def way(d):
    """Направление на листе → оси Roblox, длина 1."""
    v = np.array([d[0], -d[2], -d[1]], float)
    return v / np.linalg.norm(v)


def grown(p):
    """Точка крыла на листе → в большом крыле."""
    return tuple(r + (q - r) * BIG for q, r in zip(p, ROOT))


def unit(v):
    return v / max(float(np.linalg.norm(v)), 1e-9)


def about(axis, deg):
    """Поворот вокруг оси."""
    x, y, z = axis
    k, a = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]), math.radians(deg)
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * k @ k


class Fan:
    """Левое крыло как веер: turns(поза) → повороты от разворота груди: плечо крыла в мире груди, предплечье и пальцы — от родителя."""

    def __init__(self):
        s, e, w = (place(p) for p in (ROOT, grown(ELBOW), grown(WRIST)))
        tips = [place(grown(p)) for p in TIPS]
        pts = np.array([s, e, w, *tips])
        n = np.linalg.svd(pts - pts.mean(0))[2][2]
        n = n if n[2] > 0 else -n
        side = unit(np.array([1.0, 0, 0]) - n * n[0])
        side = unit(side - np.array([0, 1.0, 0]) * side[1])
        self.side = unit(side - n * (n @ side))  # в плоскости крыла, вбок
        self.down = np.cross(n, self.side)
        self.down = self.down if self.down[1] < 0 else -self.down
        self.n = np.cross(self.side, -self.down)  # вокруг неё раскрытие растёт
        ang = lambda v: math.degrees(math.atan2(-(v @ self.down), v @ self.side))  # noqa: E731
        self.rest = [ang(e - s), ang(w - e), *(ang(t - w) for t in tips)]

    def spread(self, f):
        """Раскрытие → повороты в плоскости крыла от покоя: плечо, предплечье, пальцы (каждый — от родителя)."""
        f = min(max(f, -1.0), 2.0)
        (a, x), (b, y) = next(((p, q) for p, q in zip(OPEN, OPEN[1:]) if f <= q[0]), OPEN[-2:])
        t = [u + (v - u) * (f - a) / (b - a) for u, v in zip(x, y)]
        h, e, p, q = (u - v for u, v in zip(t, self.rest))
        return h, e - h, p - e, q - e

    def turns(self, pose):
        f, az, el, tilt = pose
        az, el, tilt = math.radians(az), math.radians(el), math.radians(tilt)
        d = np.array([math.cos(el) * math.cos(az), math.sin(el), -math.cos(el) * math.sin(az)])  # куда смотрит крыло
        level = np.array([-math.sin(az), 0.0, -math.cos(az)])  # назад поперёк крыла, по земле
        drop = np.cross(level, d)
        drop = drop if drop[1] < 0 else -drop
        m = drop * math.cos(tilt) + level * math.sin(tilt)  # куда висит перепонка
        r = np.stack((d, m, np.cross(d, m)), 1) @ np.stack((self.side, self.down, np.cross(self.side, self.down)), 1).T
        h, e, p, q = self.spread(f)
        return r @ about(self.n, h), about(self.n, e), about(self.n, p), about(self.n, q)


FLIP = np.diag([-1.0, 1.0, 1.0])  # правое крыло — зеркало левого

# ── кожа ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
# сустав: часть → (родитель, точка, куда от него часть, полуширина перехода, от какого до какого расстояния от точки он сходит на нет)
JOINTS = {
    "Torso": ("Pelvis", (0, 1632, 838), (0, -117, -176), 90, None),
    "Neck": ("Torso", (0, 1498, 659), (0, -158, -115), 76, None),
    "Head": ("Neck", (0, 1402, 609), (0, -124, -23), 43, None),
    "Tail1": ("Pelvis", (0, 1700, 838), (0, 87, 50), 58, None),
    "Tail2": ("Tail1", (0, 1753, 896), (0, 54, 50), 40, None),
    "Tail3": ("Tail2", (0, 1807, 939), (0, 54, 37), 39, None),
    "Tail4": ("Tail3", (0, 1861, 971), (0, 56, 25), 32, None),
    "Club": ("Tail4", (0, 1918, 989.5), (0, 57, 9), 26, None),
}
for _t, _s in (("L", 1), ("R", -1)):
    JOINTS |= {
        "ArmUpper" + _t: ("Torso", (_s * 140, 1545, 690), (_s * 62, 0, 100), 37, (58, 84)),
        "ArmLower" + _t: ("ArmUpper" + _t, (_s * 190, 1545, 800), (_s * 40, -28, 112), 60, None),
        "Hand" + _t: ("ArmLower" + _t, (_s * 214, 1496, 892), (_s * 14, -52, 90), 40, None),
        "LegUpper" + _t: ("Pelvis", (_s * 70, 1668, 836), (_s * 36, -30, 104), 62, (43, 60)),
        "LegLower" + _t: ("LegUpper" + _t, (_s * 100, 1624, 940), (_s * 6, 8, 100), 45, None),
        "Foot" + _t: ("LegLower" + _t, (_s * 100, 1701, 1018), (0, -10, 60), 15, None),
    }
HARD = {"horn", "tooth", "rim", "plate", "plateD", "bolt", "flare", "eye"}  # не гнутся: на весь кусок одна доля
LIMB = ("Arm", "Hand", "Leg", "Foot", "Head")  # здесь твёрдые куски, что касаются друг друга, держатся вместе: браслет, щиток, рог из ступеней
ALONE = {"Jaw", "BrowL", "BrowR", "LidL", "LidR"}  # эти части двигаются сами
# подъём стопы (INSTEP из dragon2_legs.py): середина сечения, вдоль, наружу, полуширина, толщина
RISE = (((98, 1697, 976), (0, -0.62, 0.78), (0, -0.78, -0.62), 29, 20), ((100, 1672, 1010), (0, -0.66, 0.75), (0, -0.75, -0.66), 33, 18), ((101, 1650, 1036), (0, -0.7, 0.7), (0, -0.7, -0.7), 38, 14))
LAMES = ((697.0, 0.0), (725.0, 0.72), (999.0, 0.87))  # наплечник: середина куска выше такой строки листа → доля руки; купол — 0, пластины под ним — целиком, с кантом, скользят одна под другой


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def pull(name, x):
    """На сколько точки x (стады, модель в покое) держатся за часть name, а не за её родителя: 0…1."""
    _, p, d, half, fade = JOINTS[name]
    q = x - place(p)
    h = smooth(0.5 + 0.5 * (q @ way(d)) / (half * STUD))
    return h, 1.0 if fade is None else 1 - smooth((np.linalg.norm(q, axis=1) / STUD - fade[0]) / (fade[1] - fade[0]))


def shares(name, x):
    """Доли точек x части name: {часть: доля}."""
    n = len(x)
    if name in ALONE or name.startswith(("Wing", "Finger", "Pad")):
        return {name: np.ones(n)}
    near = {}
    for child, row in JOINTS.items():
        if child == name:
            near[row[0]] = 1 - pull(child, x)[0]
        elif row[0] == name:
            h, on = pull(child, x)
            near[child] = h * on
    own = np.ones(n)
    for a in near.values():
        own = own * (1 - a)
    out = {name: own}
    for b, a in near.items():
        rest = a.copy()
        for c, q in near.items():
            if c != b:
                rest = rest * (1 - q)
        out[b] = rest
    if name.startswith("ArmUpper"):  # верх плеча под куполом поднимается вместе с ним, а не торчит сквозь него; низ, у подмышки, — с грудью
        up = smooth((715 - (1060 - x[:, 1] / STUD)) / 30)
        out["Pad" + name[-1]], out["Torso"] = out["Torso"] * up, out["Torso"] * (1 - up)
    total = sum(out.values())
    lost = total < 1e-6
    out[name] = np.where(lost, 1.0, out[name])
    return {k: v / np.where(lost, 1.0, total) for k, v in out.items()}


def round_(key, p):
    """Шар сустава: двенадцать вершин на одном расстоянии от середины."""
    r = np.linalg.norm(p - p.mean(0), axis=1)
    return bool(len(p) == 12 and np.ptp(r) < 0.45 * r.mean() and key in ("scaleD", "body", "bone"))


def heart(p):
    """Место, по которому берётся доля твёрдого куска: середина, у шипа и рога — ближе к корню."""
    c = p.mean(0)
    far = np.linalg.norm(p - c, axis=1)
    i = int(np.argmax(far))
    if far[i] > 1.35 * np.sort(far)[-2]:  # одно остриё
        q = np.delete(p, i, 0)
        return q[(q - c) @ (p[i] - c) <= np.median((q - c) @ (p[i] - c)) + 1e-6].mean(0)
    return c


def teams(name, pieces):
    """Какие куски части держатся вместе: pieces — {номер: (краска, …, кого касается)}. Болт — со своей плитой, у рук и ног — вся связка."""
    up = {k: k for k in pieces}

    def top(k):
        while up[k] != k:
            k = up[k]
        return k

    hard = {k for k, q in pieces.items() if stiff(name, q[0])}
    for k in sorted(hard):
        for m in pieces[k][-1]:
            if m in hard and (name.startswith(LIMB) or pieces[k][0] == "bolt"):
                up[top(k)] = top(m)
    out = {}
    for k in pieces:
        out.setdefault(top(k), []).append(k)
    return {k: q for q in out.values() for k in q}


def stiff(name, key):
    """Не гнётся: на весь кусок одна доля. Кант наплечника гнётся вместе со своей пластиной, иначе отходит от неё."""
    return key in HARD and not (key == "rim" and name.startswith("Pad"))


def instep(name, x):
    """Доля стопы на подъёме: между сечениями RISE — ровно, как у кожи под этой точкой."""
    q = np.stack((x[:, 0] / STUD, 1500 - x[:, 2] / STUD, 1060 - x[:, 1] / STUD), 1)
    at = []
    for c, _, o, w, h in RISE:  # точка кожи на этом сечении, на том же отступе от середины стопы
        side = np.abs(q[:, 0]) - c[0]
        p = np.array(c) + np.outer(h * (1 - 0.293 * np.clip(np.abs(side) / (0.707 * w), 0, 1)), o)
        at.append(pull(name, np.array([place(v) for v in p]))[0])
    out = at[0]
    for (c0, n0, *_), (c1, n1, *_), a, b in zip(RISE, RISE[1:], at, at[1:]):
        u, w = (q - np.array(c0))[:, 1:] @ np.array(n0)[1:], (np.array(c1) - q)[:, 1:] @ np.array(n1)[1:]
        out = np.where(u >= 0, a + (b - a) * np.clip(u / np.maximum(u + np.maximum(w, 0), 1e-6), 0, 1), out)
    return out


def hold(name, x, pieces, web=None):
    """Доли вершин части: x — места в покое (стады, оси Roblox), pieces — [(краска, номера вершин, места долей, шар ли)…]: места долей — у
    твёрдого куска середины (heart) всех кусков его связки; web(место) → {часть: доля} для перепонки.
    Возвращает для каждой вершины до четырёх пар [(часть, доля)…]."""
    rows = [None] * len(x)
    for key, ids, hearts, ball in pieces:
        ids = list(ids)
        if key == "web":
            for i in ids:
                rows[i] = web(x[i])
            continue
        q = x[ids]
        if ball:  # шар в суставе
            got = {name: np.ones(1)}
        elif name.startswith("Pad"):
            c = np.mean(hearts, axis=0) / STUD
            a = next(w for row, w in LAMES if 1060 - c[1] < row) if key in ("scale", "rim") and c[2] < 0 else 0.0  # купол, канты и шипы — одно целое
            got = {name: np.full(1, 1 - a), "ArmUpper" + name[-1]: np.full(1, a)}
        elif key == "plate" and name.startswith("Foot"):  # ступени подъёма лежат на коже: те же доли, что у неё под ними, — не тонут и не отстают
            a = instep(name, q)
            got = {name: a, JOINTS[name][0]: 1 - a}
        elif stiff(name, key):
            got = shares(name, np.array(hearts))
            root = int(np.argmax(got[name]))  # рог держится за то же, за что его корень; у прочих связок доля средняя
            got = {b: a[root : root + 1] if key == "horn" else a.mean(keepdims=True) for b, a in got.items()}
        else:
            got = shares(name, q)
        for n, i in enumerate(ids):
            rows[i] = {b: float(a[n if len(a) > 1 else 0]) for b, a in got.items()}
    out = []
    for r in rows:
        top = sorted((r or {name: 1.0}).items(), key=lambda q: -q[1])[:4]
        top = [(b, a) for b, a in top if a > 0.004]
        total = sum(a for _, a in top)
        out.append([(b, round(a / total, 4)) for b, a in top])
    return out


def body_hold(p):
    """Доли точки туловища (край перепонки прикреплён к боку): p — место в покое."""
    a = {k: float(v[0]) for k, v in shares("Torso", p[None]).items()}
    return {k: v for k, v in a.items() if k in ("Torso", "Pelvis") and v > 0.01}
