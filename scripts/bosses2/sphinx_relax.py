"""Поправка поз Сфинкса, чтобы часть не заходила в часть (D142 п. 16: не глубже 0,35 стада, под землю — не больше 0,1).

Работает по готовым каналам клипа; крыло — когда оно уже качается. Место лапы, касание и таз не трогает: задней ноге сама находит, насколько отвести колено
вбок и повернуть плюсну, голове — насколько наклонить шею и голову, чтобы затылок не уходил в спину, а борода — в грудь, крылу — насколько отойти от лапы. По кадрам ищется самый плавный путь
(динамическое программирование), потом он сглаживается — рывков не добавляет. Тело под землёй приподнимается.
Зависит от: sphinx_body.py, sphinx_solid.py, beast.even, numpy, scipy.
"""

import numpy as np
from beast import even
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from sphinx_body import FPS, RX, RY, RZ, SIDES, SIGN, exp, log, smooth

EVERY = 3  # считается каждый третий кадр
CALM = 0.22  # до такой глубины не трогать, стады (предел 0,35: запас на сглаживание)
ROUGH = 0.09  # настолько сетка туловища занижает глубину у воротника против точной проверки в Blender; у задних ног и крыла с головой — вдвое меньше
FLOOR = -0.04  # ниже земли — не дальше
KNEE, HOCK = np.arange(-40, 101, 10), np.arange(-30, 31, 10)  # градусы: колено наружу, плюсна
LIFT, ASIDE = np.arange(-15, 16, 5), np.arange(-10, 26, 5)  # градусы: крыло носом вниз, низом наружу
LAY = np.arange(0, 25, 4)  # градусы: конец платка от груди
NECK, NOD = np.arange(-10, 26, 5), np.arange(-10, 31, 5)  # градусы носом вниз: шея, голова
SOLID_PARTS = ("Torso", "Pelvis", "Neck", "Head", "Jaw", "FUpperL", "FUpperR", "FLowerL", "FLowerR", "BUpperL", "BUpperR", "BLowerL", "BLowerR", "BHockL", "BHockR")


def best_path(cost, a, b, wide_a, wide_b, start, end):
    """Самый дешёвый плавный путь по сетке a × b: cost[кадр, i, j]; start, end — края прибиты к нулю. Возвращает поправки по кадрам."""
    n = len(cost)
    grid = np.array([(x, y) for x in a for y in b], float)
    flat = cost.reshape(n, -1) + (grid[:, 0] / wide_a) ** 2 * 0.25 + (grid[:, 1] / wide_b) ** 2 * 0.25
    away = np.where((grid == 0).all(1), 0.0, 1e6)
    if start:
        flat[0] += away
    if end:
        flat[-1] += away
    move = ((grid[:, None, 0] - grid[None, :, 0]) / wide_a) ** 2 + ((grid[:, None, 1] - grid[None, :, 1]) / wide_b) ** 2
    total, came = flat[0], []
    for k in range(1, n):
        way = total[:, None] + 3.0 * move
        came.append(way.argmin(0))
        total = way.min(0) + flat[k]
    i = int(total.argmin())
    path = [i]
    for c in reversed(came):
        i = int(c[i])
        path.append(i)
    return grid[path[::-1]]


def spread(at, rows, n, loop):
    """Поправки с каждого третьего кадра — на все, плавно; края клипа не сдвигаются."""
    full = PchipInterpolator(at, rows)(np.arange(n))
    full = gaussian_filter1d(full, 3.5, axis=0, mode="nearest")
    if not loop:
        i = np.arange(n) / FPS
        full = full * (np.array([smooth(x / 0.15) for x in i]) * np.array([smooth((i[-1] - x) / 0.15) for x in i]))[:, None]
    return full


def busy(bad, near=6):
    """Кадры рядом с нарушением: только там стоит искать."""
    return np.convolve(np.asarray(bad, float), np.ones(2 * near + 1), "same") > 0


def solve(n, loop, worst, a, b, wide):
    """worst(кадр, x, y) → штраф. Ищет путь поправок (x, y) по кадрам или None, если править нечего."""
    at = np.unique(np.r_[np.arange(0, n, EVERY), n - 1])
    plain = np.array([worst(i, 0, 0) for i in at])
    if plain.max() <= 0:
        return None
    todo, cost = busy(plain > 0), np.zeros((len(at), len(a), len(b)))
    zero = (np.array(a)[:, None] != 0) | (np.array(b)[None] != 0)
    for k, i in enumerate(at):
        cost[k] = np.array([[worst(i, x, y) for y in b] for x in a]) if todo[k] else zero * 50.0
    return spread(at, best_path(cost, a, b, *wide, not loop, not loop), n, loop)


def over(depth):
    return 2.0 * (max(depth - CALM, 0.0) / 0.06) ** 2


def hind(rig, solid, v, js, loop):
    """Задние ноги: колено наружу и плюсна, чтобы лапа и плюсна не уходили в бедро и голень."""
    n = len(js)
    for t in SIDES:
        s, paw, up, low, hock = SIGN[t], "BPaw" + t, "BUpper" + t, "BLower" + t, "BHock" + t
        pole, tilt = v["knB" + t].copy(), v["hk" + t].copy()

        def turned(i, x, y):
            c = {k: v[k][i] for k in ("ftB" + t, "frB" + t)}
            c["knB" + t], c["hk" + t] = RY(s * x) @ pole[i], tilt[i] + y
            j = {k: js[i][k] for k in ("Pelvis", "Torso", "FLower" + t)}
            rig.hind(j, c, t)
            return j

        def worst(i, x, y):
            j = turned(i, x, y)
            deep = over(solid.reach(j, paw, up) + ROUGH / 2) + over(solid.reach(j, paw, low) + ROUGH / 2) + over(solid.reach(j, hock, up) + ROUGH / 2) + 0.5 * over(solid.reach(j, up, "Torso") - 0.15)
            deep += over(solid.reach(j, hock, "Pelvis")) + over(solid.reach(j, "FLower" + t, up) + ROUGH / 2) + over(solid.reach(j, "FLower" + t, low))
            return deep + 2.0 * (max(FLOOR - rig.low(j, up, low, hock), 0.0) / 0.05) ** 2

        fix = solve(n, loop, worst, KNEE, HOCK, (20.0, 14.0))
        if fix is not None:
            v["knB" + t] = np.array([RY(s * fix[i, 0]) @ pole[i] for i in range(n)])
            v["hk" + t] = tilt + fix[:, 1:2]


def nape(rig, solid, v, js, loop):
    """Голова и шея: затылок и платок не уходят в спину и воротник."""
    n = len(js)
    neck, head = [exp(a) for a in v["neck"]], [exp(a) for a in v["head"]]
    off = rig.pivot["Head"] - rig.pivot["Neck"]

    def worst(i, x, y):
        p = js[i]["Neck"][0]
        j = {"Torso": js[i]["Torso"], "Head": (p + neck[i] @ RX(x) @ off, head[i] @ RX(y))}
        rig.child(j, "Jaw", js[i]["Head"][1].T @ js[i]["Jaw"][1])
        return over(solid.reach(j, "Head", "Torso") + ROUGH) + over(solid.reach(j, "Jaw", "Torso") + ROUGH / 4)

    fix = solve(n, loop, worst, NECK, NOD, (8.0, 8.0))
    if fix is not None:
        v["neck"] = np.array([log(neck[i] @ RX(fix[i, 0])) for i in range(n)])
        v["head"] = np.array([log(head[i] @ RX(fix[i, 1])) for i in range(n)])


def wing(rig, solid, js, t, loop):
    """Крыло t уже качается; где плечо крыла режет лапу, тело или голову — отводится наружу и чуть вверх. Меняет кадры js."""
    s, name, n = SIGN[t], "Wing" + t, len(js)
    near = ("FUpper" + t, "FLower" + t, "Torso", "Head", "BUpper" + t)

    def turned(i, x, y):
        w = js[i]["Torso"][1]
        return js[i][name][0], w @ RZ(s * y) @ RX(x) @ w.T @ js[i][name][1]

    def worst(i, x, y):
        j = {k: js[i][k] for k in near}
        j[name] = turned(i, x, y)
        return sum(over(solid.reach(j, name, k) + (ROUGH / 2 if k == "Head" else 0)) for k in near)

    fix = solve(n, loop, worst, LIFT, ASIDE, (9.0, 9.0))
    if fix is not None:
        for i in range(n):
            js[i][name] = turned(i, *fix[i])


def cloth(rig, solid, js, t, loop):
    """Конец платка t, где уходит в грудь, ложится выше. Меняет кадры js."""
    name = "Nemes" + t

    def turned(i, x):
        w = js[i]["Torso"][1]
        return js[i][name][0], w @ RX(-x) @ w.T @ js[i][name][1]

    def worst(i, x, _):
        return over(solid.reach({"Torso": js[i]["Torso"], name: turned(i, x)}, name, "Torso") + ROUGH)

    fix = solve(len(js), loop, worst, LAY, (0,), (6.0, 1.0))
    if fix is not None:
        for i in range(len(js)):
            js[i][name] = turned(i, fix[i, 0])


def floor(rig, v, js, edge):
    """Тело, что ушло под землю, приподнимается целиком. Возвращает, на сколько не хватало."""
    need = np.array([max(FLOOR - rig.low(j, *SOLID_PARTS), 0.0) for j in js])
    if need.max() > 0.005:
        v["hip"][:, 1] += even(need, 13, 4.0) * edge
    return need.max()
