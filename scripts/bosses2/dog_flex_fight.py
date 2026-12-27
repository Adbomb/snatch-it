"""Гибкий пёс (D142 п. 10) в бою: ПРОБА на двух кусках — T 3,03–6,8 и 16,62–22,9 с. В игру ничего не пишет.

Основа — прежний бой нового пса (dog2_fight.py): дорожка груди, морда, места и время опор, удары. Поверх — волна от таза,
сгиб спины, замахи, отдача, дыхание, хватание воздуха, отряхивание; руки и ноги решаются заново с запястьем и щиколоткой.
Числа исполнения — в SHOTS: на план дорожки (T, значение). Повороты — (наклон носом вниз, поворот влево, крен), градусы.
Запуск: python scripts/bosses2/dog_flex_fight.py <основа.pkl> <кадры.json>; основы нет — решит прежний бой и сохранит её (полминуты).
Дальше кадры берёт scripts/blender/bosses2/boss_motion_show.py. Зависит от: beast.py, fist_rig.py, dog2_fight.py, numpy, scipy.
"""

import json
import math
import os
import pickle
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fist_rig import Rig  # noqa: E402
from beast import DOWN, FPS, LEAD, ROOT, SIDES, Beast, Clock, about, angle, cap, even, exp, follow, keys, knock, log, mat, mixr, quat, smooth, speeds, spring, still, sway, unit  # noqa: E402

SCALE = 2.0325
HOLDS = ((3.0, 0.0), (6.28, 0.13), (10.583, 0.12), (12.398, 0.14), (13.565, 0.12), (18.405, 0.05), (19.484, 0.16), (27.854, 0.14))
HITS = ((6.234, 0.176), (18.385, 0.07), (19.43, 0.214), (22.856, 0.0))  # миги ударов и остановки за ними
JUMP, HEAL = 1251, 14  # кадр, где старый клип перескакивает (T 20,85), и за сколько кадров это сгладить
UP = np.array([0.0, 1.0, 0.0])

# Дорожки плана: drive — волна тела; spine — сгиб спины (− свернулся, + прогнулся); y, x, z — сдвиг груди (стады кадра, оси
# груди без наклона); head — добавка к повороту морды; jaw — к пасти; shrug — плечи вверх; tail — хвост; ears — уши назад;
# FL … BR — добавка к месту кулака или ступни в воздухе (оси груди или таза); fist — кисть согнута.
# knock — (миг, наклон, сдвиг вниз, сгиб): отдача; breath — (вдохов в секунду, сила по времени); shake — отряхивание.
SHOTS = [
    dict(name="галоп", a=182, b=287, quit=0.35, trim=6, 
         spine=[(3.03, 10), (3.28, -27), (3.55, 17), (3.95, -30), (4.21, 15), (4.55, -25), (4.68, 4), (4.80, -24)],
         # задние встали — грудь вверх, кулаки летят вперёд; кулаки встали — грудь вниз, таз догоняет
         drive=[(3.03, (4, 0, 0)), (3.26, (-9, -7, -9)), (3.50, (9, 6, 8)), (3.72, (2, 0, 0)), (3.93, (-10, 7, 9)), (4.18, (10, -6, -8)), (4.34, (2, 0, 0)), (4.52, (-9, -6, -7)), (4.68, (6, 0, 0)), (4.80, (14, 0, 0))],
         y=[(3.03, 0.9), (3.27, -0.6), (3.52, -1.7), (3.64, -1.2), (3.80, 1.4), (3.96, -0.2), (4.21, -1.6), (4.32, -1.0), (4.44, 0.5), (4.55, -0.5), (4.70, -1.5), (4.80, -2.0)],
         head=[(3.03, (-6, 0, 0)), (3.34, (13, 5, 6)), (3.60, (-12, -4, -6)), (4.00, (14, -5, -6)), (4.28, (-12, 5, 6)), (4.56, (12, 0, 0)), (4.80, (-8, 0, 0))],
         jaw=[(3.03, 6), (3.36, 16), (3.64, -8), (4.03, 16), (4.30, -8), (4.60, 14), (4.80, 4)],
         FL=[(3.03, (0, 0, 0)), (3.10, (0, 0, 0)), (3.27, (0.3, 0.7, 0.2)), (3.44, (0, 0, 0)), (3.78, (0, 0, 0)), (3.97, (0.3, 0.7, 0.2)), (4.13, (0, 0, 0)), (4.68, (0, 0, 0))],
         FR=[(3.03, (0, 0, 0)), (3.14, (0, 0, 0)), (3.32, (-0.3, 0.7, 0.2)), (3.50, (0, 0, 0)), (3.82, (0, 0, 0)), (4.02, (-0.3, 0.7, 0.2)), (4.19, (0, 0, 0)), (4.68, (0, 0, 0))],
         tail=[(3.03, (-10, 8, 0)), (3.4, (22, -10, 0)), (3.72, (-18, 8, 0)), (4.05, (22, -8, 0)), (4.34, (-18, 10, 0)), (4.62, (20, 0, 0)), (4.80, (-10, 0, 0))],
         ears=[(3.03, 18), (4.80, 24)], look=0.0),
    dict(name="прыжок", a=287, b=373,
         spine=[(4.78, -26), (4.90, -20), (5.12, 24), (5.42, 26), (5.80, -24), (6.02, -30), (6.22, -6)],
         drive=[(4.78, (14, 0, 0)), (4.88, (10, 0, 0)), (5.14, (-18, 4, 5)), (5.45, (-14, -3, -4)), (5.84, (4, -5, -5)), (6.02, (-10, 0, 0)), (6.22, (16, 0, 0))],
         y=[(4.78, -2.0), (4.88, -1.6), (5.15, 0.4), (5.5, 0.3), (6.0, 0.4), (6.22, 0)],
         head=[(4.78, (-8, 0, 0)), (5.1, (-14, 0, 0)), (5.5, (-4, 6, 4)), (5.95, (-12, 0, 0)), (6.22, (12, 0, 0))],
         jaw=[(4.78, 2), (5.2, 14), (5.9, 4), (6.22, 16)],
         FL=[(4.78, (0, -0.6, 0)), (5.10, (1.2, 2.4, 2.0)), (5.45, (1.8, 2.8, 0.8)), (5.92, (0.2, 3.0, -1.8)), (6.10, (0, 0.6, 0.4)), (6.22, (0, 0, 0))],
         FR=[(4.78, (0, -0.6, 0)), (5.14, (-1.2, 2.2, 2.0)), (5.50, (-1.8, 2.8, 0.8)), (5.95, (-0.2, 3.0, -1.8)), (6.12, (0, 0.6, 0.4)), (6.22, (0, 0, 0))],
         BL=[(4.78, (0, 0, 0)), (5.15, (0.4, -1.0, -2.6)), (5.5, (0.5, -0.6, -2.2)), (5.95, (0.3, 1.6, 1.4)), (6.22, (0, 0, 0))],
         BR=[(4.78, (0, 0, 0)), (5.22, (-0.4, -1.0, -2.8)), (5.56, (-0.5, -0.4, -1.8)), (5.98, (-0.3, 1.6, 1.4)), (6.22, (0, 0, 0))],
         tail=[(4.78, (-20, 0, 0)), (5.15, (26, 8, 0)), (5.6, (10, -10, 0)), (6.0, (-22, 0, 0)), (6.22, (12, 0, 0))],
         ears=[(4.78, 26), (5.3, 34), (6.22, 4)], look=0.0),
    dict(name="удар оземь", a=373, b=455,
         spine=[(6.22, -8), (6.62, 6), (6.9, -5), (7.2, -8), (7.5, 14)],
         drive=[(6.22, (10, 0, 0)), (6.62, (2, 5, 4)), (6.86, (-4, -6, -5)), (7.15, (4, 5, 4)), (7.32, (10, 0, 0)), (7.58, (-14, 0, 0))],
         y=[(6.22, 0), (6.7, 0), (7.3, -0.7), (7.58, 0.5)],
         head=[(6.22, (4, 0, 0)), (6.66, (-2, -9, -5)), (6.95, (4, 10, 6)), (7.2, (10, 0, 0)), (7.58, (-12, 0, 0))],
         jaw=[(6.22, 10), (6.7, 0), (7.58, 10)],
         tail=[(6.22, (10, 0, 0)), (6.8, (0, 14, 0)), (7.1, (0, -14, 0)), (7.58, (14, 0, 0))],
         ears=[(6.22, 4), (6.8, 14), (7.58, 26)],
         knock=[(6.234, 11, 1.6, -15)], breath=(1.1, [(6.6, 0.0), (6.9, 0.7), (7.3, 0.2)]), look=0.0),
    dict(name="луч под брюхо", a=997, b=1094,
         spine=[(16.62, -10), (16.79, -14), (16.98, 27), (17.24, -28), (17.50, 25), (17.76, -27), (18.00, 20), (18.22, -14)],
         drive=[(16.62, (4, 0, 0)), (16.79, (8, 0, 0)), (16.98, (-13, 9, 14)), (17.24, (11, -10, -12)), (17.50, (-12, -8, 15)), (17.76, (12, 10, -13)), (18.00, (-8, 6, 9)), (18.22, (8, 0, 0))],
         y=[(16.62, 0), (16.95, 0.7), (17.24, -0.4), (17.5, 0.6), (17.76, -0.4), (18.22, 0)],
         head=[(16.62, (0, 0, 0)), (16.84, (10, 0, 0)), (17.05, (-16, 14, 10)), (17.32, (14, -14, -12)), (17.58, (-14, -12, 12)), (17.84, (13, 12, -10)), (18.08, (-8, 0, 0)), (18.22, (2, 0, 0))],
         jaw=[(16.62, 0), (16.84, -6), (17.05, 12), (17.32, -8), (17.58, 12), (17.84, -8), (18.08, 8), (18.22, 0)],
         paddle=dict(freq=1.9, on=[(16.62, 0.25), (16.95, 1.0), (17.9, 1.0), (18.2, 0.0)], FL=(0.0, 1.0), FR=(0.5, 2.7), BL=(0.5, 1.9), BR=(0.0, 1.9)),
         tail=[(16.62, (0, 0, 0)), (17.05, (28, 16, 0)), (17.32, (-26, -16, 0)), (17.58, (26, -16, 0)), (17.84, (-24, 16, 0)), (18.22, (8, 0, 0))],
         ears=[(16.62, 10), (17.0, 26), (18.22, 16)], look=0.0),
    dict(name="споткнулся", a=1094, b=1145,
         spine=[(18.23, -16), (18.36, -8), (18.62, 20), (18.82, -14), (19.08, 12)],
         drive=[(18.23, (6, 0, 0)), (18.37, (12, 0, 0)), (18.60, (-7, 10, 8)), (18.82, (13, -8, -9)), (19.08, (6, 6, 12))],
         y=[(18.23, 0.3), (18.4, 0), (18.62, 0.5), (18.84, -1.0), (19.08, 0.3)],
         head=[(18.23, (-6, 0, 0)), (18.45, (8, 0, 0)), (18.66, (-12, 12, 6)), (18.90, (14, -8, -8)), (19.08, (-6, 6, 8))],
         jaw=[(18.23, 6), (18.45, 0), (18.7, 14), (18.95, 2), (19.08, 10)],
         paddle=dict(freq=2.1, on=[(18.23, 0.0), (18.55, 0.2), (18.75, 0.8), (19.08, 1.0)], FL=(0.0, 2.0), FR=(0.5, 2.0), BL=(0.3, 1.4), BR=(0.8, 1.4)),
         tail=[(18.23, (10, 0, 0)), (18.5, (-14, 12, 0)), (18.75, (22, -14, 0)), (19.08, (-12, 14, 0))],
         ears=[(18.23, 10), (19.08, 26)], knock=[(18.385, 8, 1.1, -10)], look=0.0),
    dict(name="падение", a=1145, b=1226,
         # бок падает волной: плечо в миг удара, таз и морда позже
         spine=[(19.08, 14), (19.30, 20), (19.47, 6), (19.74, -14), (19.98, -20), (20.22, -24), (20.42, 8)],
         drive=[(19.08, (4, 6, 10)), (19.26, (-4, 8, 14)), (19.42, (4, 0, -4)), (19.76, (4, -4, 5)), (20.0, (7, 4, -3)), (20.24, (12, 0, 0)), (20.42, (-6, 0, -10))],
         lag=[(19.08, 14), (19.36, 24), (19.52, -4), (19.78, 5), (20.0, 0), (20.42, 0)],
         y=[(19.08, 0.4), (19.24, 0.7), (19.36, -0.9), (19.5, -0.2), (19.76, 0.75), (19.94, 0.0), (20.2, -0.1), (20.42, 0.5)],
         head=[(19.08, (-10, 8, 0)), (19.38, (-20, 0, 12)), (19.68, (12, 0, -10)), (19.84, (-9, 0, 6)), (20.02, (6, 6, 0)), (20.24, (10, -6, 0)), (20.42, (-14, 0, 14))],
         jaw=[(19.08, 8), (19.36, 14), (19.70, -10), (20.0, 4), (20.24, -8), (20.42, 6)],
         paddle=dict(freq=2.3, on=[(19.08, 1.0), (19.36, 0.8), (19.46, 0.4), (19.72, 0.75), (20.0, 0.55), (20.2, 0.7), (20.42, 0.0)], FL=(0.0, 2.2), FR=(0.5, 2.6), BL=(0.3, 1.8), BR=(0.8, 1.8)),
         tail=[(19.08, (-14, 14, 0)), (19.4, (18, -16, 0)), (19.62, (-14, 10, 0)), (19.9, (12, 6, 0)), (20.42, (-8, 0, 0))],
         ears=[(19.08, 28), (19.6, 0), (20.42, 14)], breath=(1.5, [(19.75, 0.0), (19.95, 0.9), (20.3, 0.6)]),
         knock=[(19.43, 3, 0.7, 0)], look=0.0),
    dict(name="отряхивается", a=1226, b=1306, land=20, wait=0.2,
         shake=dict(freq=3.3, on=[(20.43, 0.55), (20.6, 1.0), (21.2, 1.0), (21.62, 0.0)], head=34, chest=13, pelvis=17, tail=34, wave=0.075),
         spine=[(20.43, 0), (20.75, 8), (21.2, -6), (21.55, 4), (21.77, -4)],
         drive=[(20.43, (4, 0, 0)), (20.7, (9, 0, 0)), (21.2, (7, 0, 0)), (21.5, (-5, 0, 0)), (21.77, (4, 0, 0))],
         y=[(20.43, 0), (20.8, -0.6), (21.25, -0.5), (21.55, 0.4), (21.77, 0)],
         head=[(20.43, (8, 0, 0)), (20.9, (14, 0, 0)), (21.3, (8, 0, 0)), (21.6, (-6, 0, 0)), (21.77, (4, 0, 0))],
         jaw=[(20.43, 0), (21.2, -6), (21.77, 0)],
         ears=[(20.43, 0), (21.5, 0), (21.77, 26)], tail=[(20.43, (0, 0, 0)), (21.77, (0, 0, 0))],
         breath=(1.25, [(21.3, 0.0), (21.7, 1.0)]), look=0.0),
    dict(name="крупный план", a=1306, b=1365,
         spine=[(21.77, -3), (22.75, -9)], drive=[(21.77, (0, 0, 0)), (22.2, (1, 4, 4)), (22.75, (1, -4, -4))],
         head=[(21.77, (-6, 0, 0)), (22.3, (-4, 0, 0)), (22.75, (-7, 0, 0))], jaw=[(21.77, 0), (22.75, 0)],
         ears=[(21.77, 34), (22.75, 40)], tail=[(21.77, (0, 0, 0)), (22.75, (10, 0, 0))],
         breath=(1.35, [(21.77, 1.25), (22.75, 1.25)]), look=0.0),
    dict(name="молния", a=1365, b=1421,
         spine=[(22.75, -9), (22.86, -9), (22.98, 28), (23.3, 22), (23.68, 14)],
         drive=[(22.75, (3, 0, 0)), (22.86, (6, 0, 0)), (23.0, (-20, 0, 0)), (23.68, (-12, 0, 0))],
         head=[(22.75, (-4, 0, 0)), (22.88, (6, 0, 0)), (23.02, (-16, 0, 0)), (23.68, (-8, 0, 0))],
         ears=[(22.75, 38), (22.9, 38), (23.05, -10), (23.68, 10)], tail=[(22.75, (8, 0, 0)), (23.02, (30, 0, 0)), (23.68, (10, 0, 0))],
         breath=(1.35, [(22.75, 1.25), (22.84, 1.0), (22.95, 0.0)]), look=0.0),
]


def solve(path):
    """Прежний бой нового пса (dog2_fight.py) → файл-основа: место и поворот частей, опоры, цели."""
    import dog2_fight as F

    with open(os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "clip.json"), encoding="utf-8") as f:
        clip = json.load(f)
    fit = F.Fit(Rig("Boss1Dog2"), F.clip_take(clip), [F.meet, F.open_side, F.nose])
    fit.solve()
    if F.aside(fit):
        fit.solve()
    k = fit.k
    with open(path, "wb") as f:
        pickle.dump({"frames": k.frames, "cuts": k.cuts, "js": fit.js, "hold": fit.hold, "stands": fit.stands, "sides": fit.sides,
                     "goal": fit.goal, "lids": k.lids, "size": k.size, "upright": fit.upright, "tips": fit.tips}, f)


class Base:
    """Прежний бой нового пса на ровной сетке 1/60 с."""

    def __init__(self, path):
        if not os.path.exists(path):
            solve(path)
        with open(path, "rb") as f:
            self.d = pickle.load(f)
        self.frames = self.d["frames"]
        self.old = Beast("Boss1Dog2Flex", "Boss1Dog2")

    def rows(self, a, b):
        """Для каждого кадра a…b−1 — (строка, следующая, доля)."""
        fr = self.frames
        ids = [i for i in range(len(fr)) if a <= fr[i] < b]
        out = []
        for f in range(a, b):
            i = max(k for k in ids if fr[k] <= f) if fr[ids[0]] <= f else ids[0]
            n = i + 1 if i + 1 in ids else i
            out.append((i, n, 0.0 if n == i else (f - fr[i]) / (fr[n] - fr[i])))
        return out

    def value(self, rows, row):
        row = np.asarray(row, float)
        return np.array([row[i] + (row[n] - row[i]) * k for i, n, k in rows])

    def part(self, rows, name, heal=False):
        js = self.d["js"]
        p = np.array([js[i][name][0] + (js[n][name][0] - js[i][name][0]) * k for i, n, k in rows])
        m = [mixr(js[i][name][1], js[n][name][1], k) for i, n, k in rows]
        at = next((k for k in range(2, len(rows)) if self.frames[rows[k][0]] == JUMP and heal), None)
        if at:  # старый клип здесь перескакивает: тело доезжает до нового места заранее и плавно
            gap, turn = p[at] - 2 * p[at - 1] + p[at - 2], m[at] @ m[at - 1].T
            for i in range(max(at - HEAL, 0), at):
                k = ease((i + 1 - at + HEAL) / HEAL)
                p[i], m[i] = p[i] + gap * k, mixr(np.eye(3), turn, k) @ m[i]
        return p, m


def ease(x):
    """Плавный ход 0 → 1 без толчка на краях."""
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def soft(mats, sigma):
    """Чуть сгладить поворот: ключи основы стоят через кадр."""
    q = np.array([quat(m) for m in mats])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    q = gaussian_filter1d(q, sigma, axis=0, mode="nearest")
    return [mat(v) for v in q]


def play(base, rig, shot):
    a, b = shot["a"], shot["b"]
    n = b - a
    frames = np.arange(a, b)
    T = frames / FPS
    clock = Clock(shot.get("holds", HOLDS))
    B = clock.body(T)
    step = np.diff(B, prepend=B[0] - 1 / FPS)
    step = np.maximum(step, 1e-5)  # остановка на ударе
    dt = np.full(n, 1 / FPS)
    rows = base.rows(a, b)
    Z = SCALE

    def tr(name, at=0.0, none=0.0):
        got = shot.get(name)
        if callable(got):  # повторяющееся движение — формулой от секунды
            return np.array([got(t) for t in B + at], float)
        if not got:
            return np.tile(np.asarray(none, float), (n, 1)) if np.ndim(none) else np.full(n, none)
        return keys([(clock.body(t), v) for t, v in got], B + at)

    P, R = base.part(rows, "Torso", True)
    P, R = gaussian_filter1d(P, 1.0, axis=0, mode="nearest"), soft(R, 1.0)
    _, H = base.part(rows, "Head", True)
    H0, R0, J = base.part(rows, "Head")[1], base.part(rows, "Torso")[1], base.part(rows, "Jaw")[1]
    jaw0 = np.array([log(h.T @ m)[0] for h, m in zip(H0, J)])
    H = soft(H, 1.2)
    tail0 = [log(r.T @ m) for r, m in zip(R0, base.part(rows, "Tail")[1])]
    ear0 = {t: gaussian_filter1d(np.array([log(h.T @ m) for h, m in zip(H0, base.part(rows, "Ear" + t)[1])]), 3.0, axis=0, mode="nearest") for t, _ in SIDES}
    lids = 1 - (1 - base.value(rows, base.d["lids"])) * tr("lids", 0, 1.0)  # 0 — открыты, 1 — закрыты

    vec = lambda name, at=0.0: spring(tr(name, at, (0, 0, 0)), step)
    num = lambda name, at=0.0, f=3.8: spring(tr(name, at), step, f)
    drive = {k: vec("drive", at) for k, at in LEAD.items()}
    spine, y, headadd, jaw, tail, ears = num("spine", LEAD["pelvis"]), num("y"), vec("head"), num("jaw", 0, 5.0), vec("tail"), num("ears")
    lag = tr("lag")
    zero = np.zeros((n, 3))
    pitch, down, bend, nod = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for at, p, d, s in shot.get("knock", ()):  # отдача: сначала таз, потом грудь, морда последней
        at = float(clock.body(at))
        pitch += knock(B, at + 0.02) * p
        down += knock(B, at, 2.0, 0.2) * d
        bend += knock(B, at - 0.02, 2.4, 0.18) * s
        nod += knock(B, at + 0.07, 2.3, 0.2) * p * 1.3
    air = np.zeros((n, 3))
    lift = np.zeros(n)
    if "breath" in shot:  # дышит грудью: вдох — грудь вверх и назад, плечи поднимаются, таз и морда отвечают позже
        f, on = shot["breath"]
        k = keys([(clock.body(t), v) for t, v in on], B)
        wave = lambda late: sway(B - late, f)
        air = np.column_stack([-6.5 * wave(0), 2.2 * sway(B, f / 2, 0.1), 3.4 * sway(B, f / 2, 0.35)]) * k[:, None]
        lift = 0.36 * wave(0.06) * k
        y = y + 0.32 * wave(0.0) * k
        nod = nod + 4.5 * wave(0.16) * k
        spine = spine + 5.0 * wave(-0.05) * k
        jaw = jaw + 5.0 * wave(0.05) * k
    roll = {q: np.zeros(n) for q in ("head", "chest", "pelvis", "tail")}
    if "shake" in shot:  # отряхивается: волна от головы к хвосту
        q = shot["shake"]
        k = keys([(clock.body(t), v) for t, v in q["on"]], B)
        for i, name in enumerate(("head", "chest", "pelvis", "tail")):
            late = q["wave"] * i
            roll[name] = q[name] * sway(B - late, q["freq"], 0.15) * np.interp(B - late, B, k)
    force = lambda p: np.clip(gaussian_filter1d(np.gradient(np.gradient(p, 1 / FPS, axis=0), 1 / FPS, axis=0), 2, axis=0), -160, 160)

    # грудь, таз, голова
    chest = [R[i] @ exp(drive["chest"][i] + air[i] + (pitch[i], 0, 0)) @ exp((0, 0, roll["chest"][i])) for i in range(n)]
    pos = P + np.outer(y - down, UP) + np.array([r[:, 0] * k for r, k in zip(R, spring(tr("x"), step, 2.0))])
    look = [H[i] @ exp(headadd[i] + drive["head"][i] * 0.35 + (nod[i], 0, 0)) @ exp((0, 0, roll["head"][i])) for i in range(n)]
    pelvis = drive["pelvis"] * 1.25 - drive["chest"] + np.column_stack([spine + bend - 0.8 * pitch, np.zeros(n), roll["pelvis"] - roll["chest"] + lag]) - air * 0.7

    js = []
    for i in range(n):
        j = rig.body((pos[i], chest[i]), pelvis[i], look[i], size=Z)
        rig.child(j, "Jaw", exp((max(min(jaw0[i] + jaw[i], 24.0), -28.0), 0, 0)), size=Z)
        for t, _ in SIDES:
            move, r = rig.lid(t, 1 - lids[i])
            rig.child(j, "Eyelid" + t, r, move, Z)
        js.append(j)

    bare = [dict(j) for j in js]
    rise = np.zeros(n)
    for again in range(4):
        over = limbs(base, rig, shot, rows, js, P, R, B, step, clock, drive, lift, zero)
        short, long = np.zeros(n), np.zeros(n)
        for key in rig.keys:  # тело не садится ниже, чем складываются ноги: колено не щёлкает
            up, _, end = rig.names(key)
            full = (rig.bones[key][0] + rig.bones[key][1]) * Z
            short = np.maximum(short, [max(0.0, shot.get("fold", 0.46) * full - np.linalg.norm(j[end][0] - j[up][0])) for j in js])
            for u, v in base.d["spans"][shot["name"], key]:  # и не поднимается выше, чем дотягивается стоящая рука
                for i in range(u, v + 1):
                    long[i] = max(long[i], over[key][i])
        if max(short.max(), long.max()) < 0.04 or again == 3:
            break
        rise = rise + even(short * 1.1, 9, 3.0) - even(long * 1.6, 9, 3.0) * (short.max() < 0.05 or again > 0)
        js = [{k: (p + UP * h, m) for k, (p, m) in j.items()} for j, h in zip(bare, rise)]
    ground(rig, js, Z)

    # уши, хвост: на пружинах
    for t, s in SIDES:
        at = np.array([j["Head"][0] + j["Head"][1] @ (rig.pivot["Ear" + t] - rig.pivot["Head"]) * Z for j in js])
        flick = tr("flick" + t)  # дёрнул ухом
        goal = [js[i]["Head"][1] @ exp(ear0[t][i]) @ exp((-ears[i], 0, s * flick[i])) for i in range(n)]
        got = follow(goal, dt, 2.4, 0.32, 58, force(at), np.array([s * 0.75, -0.6, 0.1]), 0.9, ease=0.35)
        for i, j in enumerate(js):
            rig.child(j, "Ear" + t, j["Head"][1].T @ got[i], size=Z)
    at = np.array([j["Pelvis"][0] + j["Pelvis"][1] @ (rig.pivot["Tail"] - rig.pivot["Pelvis"]) * Z for j in js])
    goal = [js[i]["Pelvis"][1] @ exp(np.array(tail0[i]) * 0.7 + tail[i] + (0, 0, roll["tail"][i] - roll["pelvis"][i])) for i in range(n)]
    got = follow(goal, dt, 2.2, 0.42, 45, force(at), np.array([0, -0.45, -0.9]), 0.5, ease=0.5)
    for i, j in enumerate(js):
        rig.child(j, "Tail", j["Pelvis"][1].T @ got[i], size=Z)
    tip = follow([j["Tail"][1] @ exp((0.35 * tail[i][0], 0.5 * tail[i][1], 0)) for i, j in enumerate(js)], dt, 1.9, 0.35, 40, ease=0.3)
    for i, j in enumerate(js):
        rig.child(j, "TailTip", j["Tail"][1].T @ tip[i], size=Z)
    lay(rig, js, Z)
    rig.swing(js, dt, cuts={0}, size=np.full(n, Z), gravity=150.0, damp=0.3)
    return frames, js


def grip(n, spans, wide=11):
    """Вес опоры по кадрам: 1 — стоит, до и после — плавно за wide кадров."""
    out = np.zeros(n)
    x = np.arange(n)
    for u, v in spans:
        far = np.maximum(np.maximum(u - x, x - v), 0) / wide
        out = 1 - (1 - out) * (1 - np.array([ease(1 - f) for f in far]))
    return out


def steps(tip, u, v, near=0.9):
    """Старая опора едет по земле → куски, где она правда стоит, и настоящие шаги между ними (не короче 0,23 с)."""
    flat = tip[:, [0, 2]]
    if v - u < 8 or np.ptp(flat[u : v + 1], axis=0).max() < 2.2:  # чуть ползёт — просто стоит
        return [(u, v)]
    out, i = [], u
    while i <= v:
        e = i
        while e < v and np.linalg.norm(flat[e + 1] - flat[i]) < near:
            e += 1
        if e - i >= 7 or (i == u and e - i >= 3):
            if out and np.linalg.norm(flat[out[-1][0] : out[-1][1] + 1].mean(axis=0) - flat[i : e + 1].mean(axis=0)) < 1.4:
                out[-1] = (out[-1][0], e)
            else:
                out.append((i, e))
            i = e + 1
        else:
            i += 1
    for k in range(1, len(out)):  # на перенос ноги нужно время
        need = max(0, 14 - (out[k][0] - out[k - 1][1]))
        out[k - 1], out[k] = (out[k - 1][0], out[k - 1][1] - need // 2), (out[k][0] + need - need // 2, out[k][1])
    return [(a, b) for a, b in out if b - a >= 3]


def limbs(base, rig, shot, rows, js, P, R, B, step, clock, drive, lift, zero):
    """Руки и ноги: в воздухе идут за телом с запаздыванием, на земле стоят."""
    n, Z = len(js), SCALE
    old, fr = base.old, base.d["frames"]
    dt, far_off = np.full(n, 1 / FPS), {}
    pad = shot.get("paddle")
    power = keys([(clock.body(t), v) for t, v in pad["on"]], B) if pad else None
    for key in rig.keys:
        up, low, end = rig.names(key)
        side = 1 if key[1] == "L" else -1
        holder = "Torso" if key[0] == "F" else "Pelvis"
        own = shot.get(key)
        add = spring(np.array([own(t) for t in B]) if callable(own) else keys([(clock.body(t), v) for t, v in own], B - (0.03 if key[0] == "F" else -0.03)), step) if own else zero
        pr, rl = base.part(rows, low, True)
        tip0 = np.array([p + m @ (rig.pivot[end] - rig.pivot[low] + rig.tip[end]) * Z for p, m in zip(pr, rl)])
        pole0 = base.value(rows, np.array(base.d["sides"][key]))
        twist = base.d["tips"][key][2]
        # опоры: на каждую — одно место и один поворот кисти
        plant, flat, spans = tip0.copy(), soft(rl, 1.5), []
        for _, u, v, still_ in base.d["stands"][key]:
            u, v = fr[u] - shot["a"], fr[v] - shot["a"]
            if v < 0 or u >= n or v - u < 2:
                continue
            u, v = max(u, 0), min(v, n - 1)
            if v == JUMP - 1 - shot["a"]:  # перед перескоком нога уже в воздухе
                v -= HEAL
                if v - u < 2:
                    continue
            if u == JUMP - shot["a"] and v - u < 8:  # и сразу после — шаг, а не опора
                continue
            for u, v in [(u, v)] if still_ else steps(tip0, u, v, shot.get("quit", 0.9)):
                if key[0] == "B" and v < n - 1 and "trim" in shot:
                    v = min(v, max(u + 3, v - shot["trim"]))  # толкнулся и сразу отрывает: нога не вытягивается в струну
                spans.append((u, v))
                w = grip(n, [(u, v)])
                m = rl[u + (v - u) // 3]
                if key[0] == "B":  # ступня — плашмя, носком туда же
                    ahead = m @ np.array([0.0, 0.0, 1.0])
                    m = about((0, 1, 0), math.degrees(math.atan2(ahead[0], ahead[2])))
                flat = [mixr(f, m, k) for f, k in zip(flat, w)]
                plant += (tip0[u : v + 1].mean(axis=0) - plant) * w[:, None]
        wait = np.zeros(n)  # до своего мига ступня держится над землёй: касание — в тот же кадр, что и было
        for u, _ in spans:
            for i in range(max(u - 7, 0), u):
                wait[i] = max(wait[i], shot.get("wait", 0.28) * (u - i))
        row = sorted(spans)
        for (_, p), (q, _) in zip(row, row[1:]):  # короткий переступ: ступня поднимается, а не едет
            top = min(1.6, 0.3 + 0.3 * float(np.linalg.norm((plant[q] - plant[p])[[0, 2]])))
            for i in range(p + 1, q if 9 < q - p < 40 else p):
                wait[i] = max(wait[i], top * math.sin(math.pi * (i - p) / (q - p)))
        base.d.setdefault("spans", {})[shot["name"], key] = row
        hold = grip(n, spans, shot.get("land", 11))
        # куда идёт кончик, если он в воздухе: от плеча (бедра), вместе с новым телом
        free, turn, pole = [], [], []
        shrug = np.array([side * 0.1, 1.0, 0.0]) if key[0] == "F" else np.zeros(3)
        move = [shrug * lift[i] for i in range(n)]
        full = (rig.bones[key][0] + rig.bones[key][1]) * Z
        for i in range(n):
            root = rig.root(js[i], key, Z, move[i])
            w = js[i][holder][1] @ R[i].T
            hip = P[i] + R[i] @ (old.pivot[up] - old.pivot["Torso"]) * Z
            way = w @ (tip0[i] - hip) + js[i][holder][1] @ add[i] * Z
            if pad:
                phase, size = pad[key]
                c, s = math.cos(2 * math.pi * (pad["freq"] * B[i] + phase)), math.sin(2 * math.pi * (pad["freq"] * B[i] + phase))
                kick = np.array([side * 0.35 * s, 0.75 * s + 0.2, c]) if key[0] == "F" else np.array([side * 0.15 * s, 0.6 * s, c])
                way = way + js[i][holder][1] @ kick * size * power[i] * Z / 2
            far = np.linalg.norm(way)
            near = shot.get("near", {}).get(key[0], 0.62 if key[0] == "F" else 0.74) * full  # ближе рука не складывается: локоть не щёлкает
            way = way / far * (near + math.log1p(math.exp((far - near) / (0.06 * full))) * 0.06 * full)
            free.append(js[i][holder][1].T @ way)
            turn.append(w @ rl[i])
            pole.append(R[i].T @ pole0[i])
        free = gaussian_filter1d(np.array(free), 1.8, axis=0, mode="nearest")
        free = np.array([rig.root(js[i], key, Z, move[i]) + js[i][holder][1] @ free[i] for i in range(n)])
        pole = gaussian_filter1d(np.array(pole), 4.0 if key[0] == "F" else 7.0, axis=0, mode="nearest")
        pole = [js[i][holder][1] @ unit(v) for i, v in enumerate(pole)]
        tip = free + (plant - free) * hold[:, None]
        for i in range(n):  # до касания рука не вытягивается в струну
            root = rig.root(js[i], key, Z, move[i])
            way = tip[i] - root
            far, free_ = np.linalg.norm(way), 0.86 * full
            if far > free_ and hold[i] < 1:
                tip[i] += (root + way / far * (free_ + 0.2 * full * (1 - math.exp(-(far - free_) / (0.2 * full)))) - tip[i]) * (1 - hold[i] ** 6)
        tip += (gaussian_filter1d(tip, 2.6 if key[0] == "F" else 3.6, axis=0, mode="nearest") - tip) * (1 - hold[:, None] ** 3)
        # кисть отстаёт в воздухе; на земле — как стоит
        lagged = follow(soft(turn, 1.5), dt, 3.0, 0.5, 34, ease=0.25)
        hand = [mixr(lagged[i], flat[i], hold[i]) for i in range(n)]
        for turn_ in range(4):
            # под землю — никогда, а стоящая опора — ровно на ней
            over = np.array([tip[i][1] + float(((rig.hull[end] - rig.tip[end]) @ hand[i][1]).min()) * Z for i in range(n)])
            tip[:, 1] -= over * hold
            tip[:, 1] += even(np.maximum(0.05 - over * (1 - hold), 0) * (hold < 0.999), 9, 2.5) * (1 - hold)
            over = np.array([tip[i][1] + float(((rig.hull[end] - rig.tip[end]) @ hand[i][1]).min()) * Z for i in range(n)])
            tip[:, 1] += np.maximum(wait - over, 0)
            for i in range(n):
                rig.reach(js[i], key, tip[i], hand[i], pole[i], twist, Z, move[i])
            if turn_ == 3:
                break
            # запястье и щиколотка гнутся не больше предела: кисть заранее поворачивается вслед
            most = 40.0 if key[0] == "F" else 36.0
            bend = [log(js[i][low][1].T @ js[i][end][1]) for i in range(n)]
            much = even([max(0.0, 1 - most / max(np.linalg.norm(b), 1e-6)) for b in bend], 7, 2.0)
            hand = [js[i][low][1] @ exp(bend[i] * (1 - much[i])) if much[i] > 1e-3 else hand[i] for i in range(n)]
        # в воздухе плечо и локоть идут без щелчков: место кончика там не так важно, как плавность
        ru, rl_, rh = ([js[i][q][1] for i in range(n)] for q in (up, low, end))
        wide = 2.4 if key[0] == "F" else shot.get("calm", 3.0)
        su, sl, sh = soft(ru, wide), soft(rl_, wide), soft(rh, 1.6)
        for i in range(n):
            k = 1 - hold[i] ** 4
            if k > 1e-3:
                a, b, c = mixr(ru[i], su[i], k), mixr(rl_[i], sl[i], k), mixr(rh[i], sh[i], k)
                elbow = js[i][up][0] + a @ (rig.pivot[low] - rig.pivot[up]) * Z
                js[i][up], js[i][low] = (js[i][up][0], a), (elbow, b)
                js[i][end] = (elbow + b @ (rig.pivot[end] - rig.pivot[low]) * Z, c)
        sink = even([max(0.0, -rig.low(j, end, Z)) for j in js], 5, 1.5)
        for i in range(n):
            if sink[i] > 0.01:  # сглаженная ступня не уходит в пол
                (a, _), (b, _), (c, m) = js[i][up], js[i][low], js[i][end]
                rig.reach(js[i], key, c + m @ rig.tip[end] * Z + UP * sink[i], m, unit(b - (a + c) / 2), twist, Z, move[i])
        # сколько стоящий кулак не достаёт до своего места
        far_off[key] = [np.linalg.norm(js[i][end][0] + js[i][end][1] @ rig.tip[end] * Z - tip[i]) for i in range(n)]
    return far_off


def ground(rig, js, size):
    """Тело не уходит под землю: грудь, таз и морда поднимаются заранее и вместе со всем."""
    deep = np.array([max(0.0, -0.25 - min(rig.low(j, k, size) for k in ("Torso", "Pelvis", "Head", "Neck"))) for j in js])
    if deep.max() <= 0:
        return
    up = even(deep, 9, 3)
    for j, h in zip(js, up):
        for n in list(j):
            if not n.startswith(("FHand", "BFoot")):
                j[n] = (j[n][0] + UP * h, j[n][1])


def lay(rig, js, size):
    """Хвост не втыкается в землю."""
    for name, up in (("Tail", "Pelvis"), ("TailTip", "Tail")):
        need = np.zeros(len(js))
        for i, j in enumerate(js):
            if rig.low(j, name, size) < 0:
                lo, hi = 0.0, 80.0
                p, m = j[name]
                side = j["Pelvis"][1][:, 0]
                for _ in range(8):
                    mid = (lo + hi) / 2
                    j[name] = (p, about(side, mid) @ m)
                    lo, hi = (mid, hi) if rig.low(j, name, size) < 0 else (lo, mid)
                j[name] = (p, m)
                need[i] = hi
        need = even(need, 9, 3)
        for i, j in enumerate(js):
            j[name] = (j[name][0], about(j["Pelvis"][1][:, 0], need[i]) @ j[name][1])
            if name == "Tail":
                p, m = j["Tail"]
                j["TailTip"] = (p + m @ (rig.pivot["TailTip"] - rig.pivot["Tail"]) * size, about(j["Pelvis"][1][:, 0], need[i]) @ j["TailTip"][1])


def measure(rig, takes, base):
    """Было — стало: доли почти неподвижного времени, крупный план, рывки, опоры."""
    out = {}
    stop = lambda f: any(a - 1e-6 <= f / FPS <= a + d + 1e-6 for a, d in HOLDS)
    for who in ("было", "стало"):
        rows = {k: [] for k in ("корпус", "голова", "уши", "рука", "таз", "кисть")}
        mask, close, worst = [], [], (0.0, "")
        for shot, frames, js in takes:
            if who == "было":
                got = base.rows(shot["a"], shot["b"])
                js = [dict(zip(("Torso", "Head", "EarL", "FUpperL", "FLowerL"), x)) for x in zip(*[[(None, m) for m in base.part(got, k)[1]] for k in ("Torso", "Head", "EarL", "FUpperL", "FLowerL")])]
                for j in js:
                    j["Pelvis"], j["FHandL"] = j["Torso"], j["FLowerL"]
            step = np.full(len(js), 1 / FPS)
            for name, part, up in (("корпус", "Torso", None), ("голова", "Head", None), ("уши", "EarL", "Head"), ("рука", "FUpperL", None), ("таз", "Pelvis", None), ("кисть", "FHandL", "FLowerL")):
                rows[name].append(speeds(js, part, step, up))
            mask += [not stop(f) and f / FPS >= 4.996 for f in frames]
            if shot["name"] == "крупный план":
                close = rows["корпус"][-1]
        mask = np.array(mask)
        rows = {k: np.concatenate(v) for k, v in rows.items()}
        out[who] = {k: (round(still(v, mask)), round(float(np.nanmean(v[mask])))) for k, v in rows.items()}
        out[who]["крупный план, грудь °/с"] = round(float(np.nanmean(close)))
    return out


def jerks(rig, takes, base, old=False, hits=HITS):
    """Рывок — скорость поворота за кадр (1/60 с) меняется больше чем на 9° вне мига удара: глаз видит щелчок."""
    bad = {}
    for shot, frames, js in takes:
        if old:
            got = base.rows(shot["a"], shot["b"])
            parts = {k: base.part(got, k)[1] for k in base.d["js"][0]}
            js = [{k: (None, m[i]) for k, m in parts.items()} for i in range(len(frames))]
        for name in js[0]:
            if name.startswith(("Eyelid", "Chain")):
                continue
            v = [np.zeros(3)] + [log(js[i][name][1] @ js[i - 1][name][1].T) for i in range(1, len(js))]
            for i in range(2, len(js)):
                t = frames[i] / FPS
                jump = float(np.linalg.norm(v[i] - v[i - 1]))
                if jump > 9 and not any(-0.02 < t - h < d + 0.06 for h, d in hits):
                    bad.setdefault(name, []).append((round(t, 2), round(jump, 1)))
    return bad


def slides(rig, takes, base):
    """Насколько стоящий кулак или ступня съезжает вбок и отрывается, стады: худшее по каждой опоре."""
    out = {}
    for shot, _, js in takes:
        for key in rig.keys:
            end = rig.names(key)[2]
            for u, v in base.d["spans"][shot["name"], key]:
                p = np.array([js[i][end][0] + js[i][end][1] @ rig.tip[end] * SCALE for i in range(u, v + 1)])
                low = [rig.low(js[i], end, SCALE) for i in range(u, v + 1)]
                out.setdefault(key, []).append((round((shot["a"] + u) / 60, 2), round(float(np.ptp(p[:, [0, 2]], axis=0).max()), 2), round(float(np.max(np.abs(low))), 2)))
    return out


def touches(rig, takes, base):
    """Касания: в каком кадре кулак или ступня впервые у земли (ниже 0,35) — было и стало; удар боком — ниже всего грудь."""
    was_rig, out = Rig("Boss1Dog2"), []
    for shot, frames, js in takes:
        rows = base.rows(shot["a"], shot["b"])
        old = {k: base.part(rows, k) for k in base.d["js"][0]}
        olds = [{k: (p[i], m[i]) for k, (p, m) in old.items()} for i in range(len(frames))]
        for key in rig.keys:
            _, low, end = rig.names(key)
            a = np.array([was_rig.low(j, low, SCALE) for j in olds]) < 0.35
            b = np.array([rig.low(j, end, SCALE) for j in js]) < 0.35
            first = lambda x: [i for i in range(3, len(x)) if x[i] and not x[i - 3 : i].any()]
            for i in first(a):
                near = [q - i for q in first(b) if abs(q - i) < 12]
                out.append((shot["name"], key, round(frames[i] / FPS, 2), min(near, key=abs) if near else None))
        if shot["name"] == "падение":
            a = np.array([was_rig.low(j, "Torso", SCALE) for j in olds])
            b = np.array([rig.low(j, "Torso", SCALE) for j in js])
            hit = lambda x: next(i for i in range(len(x)) if x[i] < 0.35)
            out.append(("падение", "бок", round(frames[hit(a)] / FPS, 2), hit(b) - hit(a)))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    base = Base(sys.argv[1])
    rig = Beast("Boss1Dog2Flex", "Boss1Dog2")
    takes = []
    for shot in SHOTS:
        frames, js = play(base, rig, shot)
        takes.append((shot, frames, js))
    res = measure(rig, takes, base)
    for k, v in res.items():
        print("FLEX", k, "(медленнее 12°/с, %; в среднем °/с):", v)
    for who in (True, False):
        bad = jerks(rig, takes, base, who)
        print("FLEX рывки", "было" if who else "стало", sum(len(v) for v in bad.values()), {k: (len(v), max(v, key=lambda x: x[1]), v[:4]) for k, v in bad.items()})
    print("FLEX опоры (с какой секунды, съехала, над землёй):", slides(rig, takes, base))
    print("FLEX касания (план, что, когда было, сдвиг в кадрах 1/60):", touches(rig, takes, base))
    pack = lambda j: {n: [round(float(c), 4) for c in p] + [round(float(c), 5) for c in quat(m)] for n, (p, m) in j.items()}
    out = {"size": SCALE, "new": {int(f): pack(j) for _, fr, js in takes for f, j in zip(fr, js)}, "old": {}}
    for shot in SHOTS:
        got = base.rows(shot["a"], shot["b"])
        parts = {k: base.part(got, k) for k in base.d["js"][0]}
        for i, f in enumerate(range(shot["a"], shot["b"])):
            out["old"][f] = pack({k: (p[i], m[i]) for k, (p, m) in parts.items()})
    with open(sys.argv[2], "w") as f:
        json.dump(out, f)
    print("FLEX кадров", len(out["new"]))


if __name__ == "__main__":
    main()
