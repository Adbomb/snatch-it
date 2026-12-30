"""Движения Сфинкса (босс 4, D142 п. 14): царственный лежебока — медленный, огромный, движется как большая кошка.

Клипы: сон, пробуждение, стойка, шаг, тяжёлая лапа (bite — прямой удар), удар хвостом (swipe — каждый третий), получил удар, победа, поражение,
рык, засыпание и четыре дела в стойке: зевнул, потянулся по-кошачьи, встряхнул крыльями, лениво махнул хвостом. Смысл ударов и время касания —
как у прежнего Сфинкса: лапа — AttackAt 0,45 с, касание 0,7 с; хвост — AttackAt 0,5 с, касание 0,75 с; между выпадами 1,4 с.
Стык клипов — по общим позам: стойка — первый кадр её цикла, сон — первый кадр сна. В игру пока ничего не пишет (этап 4).
Запуск: python scripts/bosses2/sphinx_moves.py [--show кадры.json] [клип…] — считает клипы, печатает замеры D142 п. 14.
Зависит от: sphinx_body.py, sphinx_clip.py, beast.py и fist_rig.py (только чтение).
"""

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sphinx_body import FPS, LEGS, SIDES, Sphinx, log, pack, rot, smooth, spread  # noqa: E402
from sphinx_clip import Clip, bump, meet, ring, settle  # noqa: E402

TAU = 2 * math.pi
LEAD = "начало выпада в игре (AttackAt)"
SPEED = 10.0  # стадов в секунду — Config/Battle.Bosses[4].Speed
PERIOD = 66 / FPS  # цикл шага, с: у пса 0,74, у прежнего Сфинкса 0,73
DUTY = 0.62  # доля цикла, когда лапа на земле
PHASE = {"BL": 0.0, "FL": 0.27, "BR": 0.5, "FR": 0.77}  # шаг большой кошки: задняя, за ней передняя той же стороны

# ── позы (числа листа, как в scripts/blender/bosses2/sphinx2_poses.py)
FORE = {"L": (3, -18, 0, (0, 0, 5)), "R": (2, 14, 0, (0, 0, -5))}
HIND = {"L": (2, 18, 0, 4, (0, 0, 5)), "R": (3, -14, 0, -6, (0, 0, -5))}
STAND = dict(torso=(-3, 0, 3), move=(2, 4, 15), pel=(2, 0, -3), neck=(3, 0, -3), head=(0, 0, -7), fore=FORE, hind=HIND, wing=(-3, 0, -4), ear=-6, tail=((6, 0, 0), (8, 0, 8), (12, 0, 6), (10, 0, 0)))
SLEEP = dict(torso=(5, 0, 0), move=(0, 0, 137), pel=(-4, 0, 0), neck=(44, 0, 3), head=(-16, 6, 6), lid=0.0, brow=(-8, 0), ear=-10,
             fore={"L": (2, -164, 0, (0, 0, 3), (0.6, 0.5, -0.6)), "R": (12, -160, 0, (0, 0, -10), (-0.6, 0.5, -0.6))},
             hind={"L": (18, -150, 0, -62, (0, 0, 8), (0.3, -1, 0.2)), "R": (18, -156, 0, -62, (0, 0, -8), (-0.3, -1, 0.2))},
             wing=(-72, -6, 34), tip=50, ways=((0.35, 1, -0.75), (0.8, 0.8, -0.3), (1, -0.1, 0), (0.75, -1, 0.05)))


LOW = dict(lift=0.16, roll=4.0, land=-2.0, fold=2.0)  # задняя лапа под низким тазом не шагает, а подбирается по земле


def of(pose, **more):
    return {**pose, **more}


def smile(t, rows):
    """Дорожка по ключам [(секунда, значение)…] — плавно."""
    x, y = [r[0] for r in rows], [r[1] for r in rows]
    if t <= x[0]:
        return y[0]
    for a, b, u, v in zip(x, x[1:], y, y[1:]):
        if t < b:
            return u + (v - u) * smooth((t - a) / (b - a))
    return y[-1]


def breath(c, every=3.2, deep=1.0, shift=0.0):
    """Дыхание: грудь поднимается, за ней шея и голова, крылья чуть расходятся."""
    w = lambda t, late=0.0: math.sin(TAU * ((t - late) / every + shift))  # noqa: E731
    c.add("hip", lambda t: (0, 0.1 * deep * w(t), 0)).add("chest", lambda t: (-1.5 * deep * w(t, 0.05), 0, 0)).add("neck", lambda t: (-0.9 * deep * w(t, 0.2), 0, 0)).add("head", lambda t: (-0.5 * deep * w(t, 0.35), 0, 0))
    c.both("wi", lambda t, s: (1.6 * deep * w(t, 0.15), 0, -1.4 * s * deep * w(t, 0.15))).both("wt", lambda t, s: (2.0 * deep * w(t, 0.35), 0, 0))
    return c


# ── стойка
def idle(rig):
    """Стойка, цикл 6,4 с: дышит, переносит вес с лапы на лапу, неторопливо обводит взглядом, хвост лениво ходит, ухо дёргается."""
    long, S = 6.4, rig.pose(**STAND)
    c = Clip(rig, "combat_idle", "Стойка", long, S, loop=True)
    a = lambda t, late=0.0, n=1: math.sin(TAU * n * (t - late) / long)  # noqa: E731
    c.add("hip", lambda t: (0.62 * a(t), -0.1 - 0.12 * a(t, 0.8, 2), 0.22 * a(t, 0.5, 2))).add("pel", lambda t: (1.2 * a(t, 0.3, 2), 1.5 * a(t, 0.1), 3.6 * a(t, 0.1)))
    c.add("chest", lambda t: (1.6 * a(t, 0.9, 2), 4.0 * a(t, 0.45), -3.0 * a(t, 0.35)))
    look = [(0, 0), (0.8, 3), (1.6, 17), (2.7, 19), (3.4, 2), (4.0, -14), (5.2, -16), (6.0, -3), (6.4, 0)]
    c.add("neck", lambda t: (1.6 * a(t, 0.7, 2), 0.45 * smile((t + 0.12) % long, look) + 2.0 * a(t, 0.6), -1.6 * a(t, 0.7)))
    c.add("head", lambda t: (2.4 * a(t, 0.9, 2), smile(t % long, look) + 1.5 * a(t, 0.4, 2), 2.6 * a(t, 1.3)))
    c.add("jaw", lambda t: 1.4 + 1.4 * a(t, 0.8, 2)).add("brow", lambda t: (2.4 * a(t, 1.2), 0))
    c.add("earL", lambda t: (0, 16 * bump(t % long, 1.0, 1.5, 0.12))).add("earR", lambda t: (0, 16 * bump(t % long, 3.7, 4.2, 0.12)))
    c.both("wi", lambda t, s: (1.8 * a(t, 0.9), 0, 1.6 * a(t, 0.7)))
    for ch, late, side, up in (("t1", 0.0, 9, 3), ("t2", 0.35, 12, 5), ("t3", 0.7, 14, 6), ("ts", 1.05, 14, 6)):
        c.add(ch, lambda t, late=late, side=side, up=up: (up * a(t, late + 0.4, 2), side * a(t, late), 0))
    c.after.append(lambda v, t: v["lid"].__setitem__((slice(None), 0), [1 - max(bump(x % long, 1.3, 1.56, 0.1, 0.13), bump(x % long, 3.7, 3.96, 0.1, 0.13), 0.4 * bump(x % long, 4.6, 5.6, 0.3)) for x in t]))
    return breath(c)


# ── шаг
def walk(rig):
    """Шаг большой кошки: лапы по очереди, грудь проседает на каждой передней лапе, таз и плечи ходят врозь, голова плывёт ровно, хвост метёт."""
    W = rig.pose(**of(STAND, torso=(3, 0, 0), move=(0, -14, 26), pel=(-3, 0, 0), neck=(8, 0, 0), head=(-9, 0, 0), wing=(2, 0, -3), tip=(3, 0, 0), ear=4, tail=((14, 0, 0), (12, 0, 0), (12, 0, 0), (8, 0, 0))))
    c = Clip(rig, "walk", "Шаг", PERIOD, W, loop=True)
    f = lambda t, late=0.0, n=1: TAU * n * (t / PERIOD - late)  # noqa: E731
    fl, bl = PHASE["FL"], PHASE["BL"]
    # вес на левой передней — середина её опоры: фаза fl + DUTY / 2
    c.add("hip", lambda t: (0.5 * math.cos(f(t, fl + 0.26)), -0.1 - 0.26 * math.cos(f(t, fl + 0.12, 2)), 0.14 * math.sin(f(t, fl + 0.1, 2)) + SPEED * t))
    c.add("chest", lambda t: (2.6 * math.cos(f(t, fl + 0.13, 2)), -7.0 * math.cos(f(t, fl + 0.02)), -4.0 * math.cos(f(t, fl + 0.24))))
    c.add("pel", lambda t: (2.6 * math.cos(f(t, bl + 0.13, 2)), -8.0 * math.cos(f(t, bl + 0.02)), -5.0 * math.cos(f(t, bl + 0.26))))
    c.add("neck", lambda t: (3.4 * math.cos(f(t, fl + 0.22, 2)), -3.0 * math.cos(f(t, fl + 0.1)), -1.6 * math.cos(f(t, fl + 0.3))))
    c.add("head", lambda t: (-1.6 * math.cos(f(t, fl + 0.3, 2)), -1.8 * math.cos(f(t, fl + 0.16)), -1.0 * math.cos(f(t, fl + 0.34))))
    c.add("jaw", lambda t: 2 + 1.6 * math.cos(f(t, 0.2, 2)))
    c.both("wi", lambda t, s: (3.4 * math.cos(f(t, fl + 0.3, 2)), 0, -s * (3.0 + 2.4 * math.cos(f(t, fl + 0.34, 2))))).both("wt", lambda t, s: (4.0 * math.cos(f(t, fl + 0.4, 2)), 0, 0))
    c.both("sh", lambda t, s: (0, 0.16 * math.cos(f(t, fl + 0.31 + (0 if s > 0 else 0.5))), 0))  # лопатка над опорной лапой поднимается
    for ch, late, side, up in (("t1", 0.1, 9, 3), ("t2", 0.22, 13, 5), ("t3", 0.34, 15, 6), ("ts", 0.46, 15, 6)):
        c.add(ch, lambda t, late=late, side=side, up=up: (up * math.cos(f(t, late, 2)), side * math.cos(f(t, late)), 0))
    c.shift = np.array([0, 0, SPEED])
    middle = {"F": 1472, "B": 1728}  # столбец листа посередине опоры
    PUSH, LAND = {"F": 34, "B": 30}, {"F": -5, "B": -6}

    def legs(v, t):
        for q in LEGS:
            k0, x, yaw = q[0], (7 if q[0] == "F" else -4), (4 if q[1] == "L" else -4)
            push, land = PUSH[k0], LAND[k0]
            ahead = rig.at((0, middle[k0], 0))[2] + SPEED * DUTY * PERIOD / 2
            pos, turn = [], []
            for s in t:
                n = math.floor(s / PERIOD - PHASE[q] + 1e-9)
                u = s / PERIOD - PHASE[q] - n
                spot = rig.spot(q, x) * (1, 1, 0) + (0, 0, ahead + SPEED * PERIOD * (n + PHASE[q]))
                if u < DUTY:
                    p = land * (1 - smooth(u / 0.08)) if u < 0.08 else push * smooth((u - 0.36) / (DUTY - 0.36)) ** 1.3 if u > 0.36 else 0.0
                    pos.append(rig.foot(q, spot, p, yaw))
                    turn.append((p, yaw, 0))
                else:
                    k = (u - DUTY) / (1 - DUTY)
                    a, b = rig.foot(q, spot, push, yaw), rig.foot(q, spot + (0, 0, SPEED * PERIOD), land, yaw)
                    lift = 1.35 if k0 == "F" else 0.95
                    pos.append(a + (b - a) * settle(k) + (0.2 * math.sin(math.pi * k) * (1 if q[1] == "L" else -1), lift * math.sin(math.pi * k) ** 0.95, 0))
                    turn.append((push + (land - push) * smooth(k * 1.1) + (30 if k0 == "F" else 15) * math.sin(math.pi * min(k * 1.25, 1)) * smooth(k / 0.25), yaw, 0))
            v["ft" + q], v["fr" + q] = np.array(pos), np.array(turn)
    c.feet = legs
    return breath(c, PERIOD, 0.3)


# ── удары
def paw(rig):
    """Тяжёлая лапа: присел, взлетел передом, лапа над головой; рухнула — перед тела просел под весом, отдача, лапа вернулась. Касание — 0,7 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "heavy_paw", "Тяжёлая лапа", 1.3, S, events={LEAD: 0.45, "лапа в землю": 0.7})
    L, HL, HR = FORE["L"], (6, 24, 0, 10, (0, 0, 8)), (8, -20, 0, -8, (0, 0, -8))
    c.key(0.14, rig.pose(**of(STAND, torso=(5, 2, 6), move=(12, 12, 34), pel=(-4, 0, -4), neck=(6, 0, -4), head=(-4, 0, -8), wing=(-8, 2, 4), tip=(-5, 0, 0), ear=8, brow=(3, 0))))
    U = of(STAND, torso=(-23, 8, 12), move=(16, 4, -2), pel=(17, -5, -8), neck=(3, 0, -6), head=(3, -5, -12), jaw=20, brow=(8, 3), ear=14, fore={"L": L, "R": (52, -84, -424, (-14, 14, 10), (-0.7, 0.2, -1))}, hind={"L": HL, "R": HR},
           wing=(10, -9, -20), tip=(4, -6, 0), tail=((24, 0, -8), (24, 0, -12), (22, 0, -12), (14, 0, 0)))
    c.key(0.42, rig.pose(**U)).key(0.54, rig.pose(**of(U, torso=(-26, 9, 14), move=(17, 5, -6), jaw=24)))
    D = of(STAND, torso=(17, -7, -9), move=(-10, -44, 62), pel=(-9, 4, 8), neck=(9, 0, 4), head=(-10, 2, 6), jaw=16, brow=(9, 5), ear=16, fore={"L": (*L, (0.9, 0.7, 0.4)), "R": (0, -118, 0, (0, 0, 2), (-1.0, 0.45, 0.35))}, hind={"L": HL, "R": HR},
           wing=(-10, 4, -6), tip=(-10, 4, 0), tail=((2, 0, 6), (4, 0, 10), (6, 0, 10), (8, 0, 0)))
    c.key(0.7, rig.pose(**D), wave=0.6).key(0.81, rig.pose(**of(D, torso=(23, -9, -11), move=(-12, -50, 84), neck=(12, 0, 4), jaw=10)))
    c.key(0.95, rig.pose(**of(D, torso=(17, -6, -7), move=(-8, -38, 66), jaw=6, wing=(2, 0, -6), tip=(4, 0, 0))))
    c.key(1.13, rig.pose(**of(STAND, torso=(4, 0, 0), move=(2, -10, 30), neck=(4, 0, -2), head=(-2, 0, -6), jaw=2, wing=(-5, 0, -2))))
    c.fly("FR", 0.05, [(0.3, (32, -52, -196), (26, 10, 0)), (0.44, (52, -78, -390), (-4, 14, 8)), (0.53, (51, -98, -424), (-18, 11, 7)), (0.62, (32, -134, -292), (-6, 6, 4)), (0.7, (0, -118, 0), (0, 0, 2))], 24)
    c.step("FR", 0.94, 1.28, FORE["R"][:2], -5, 0.6, 14, fold=14)
    c.hit(0.71, 0.32, 3.6, wings=9).blink(0.74)
    return breath(c, 1.3, 0.3)


def tail(rig):
    """Удар хвостом: развернулся боком и пригнулся, хвост отведён за другой бок; хлестнул вокруг тела, кристалл — вперёд, к игроку. Касание — 0,75 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "tail_strike", "Удар хвостом", 1.4, S, events={LEAD: 0.5, "хвост попал": 0.75})
    c.stiff = 5.0
    HANG = ("t1", "t2", "t3", "ts")
    W = of(STAND, torso=(6, 6, 4), move=(14, 2, 34), pel=(-4, 4, -14), neck=(2, 0, -2), head=(-2, 0, -12), jaw=6, brow=(7, 3), ear=10, wing=(-8, 3, 6), tip=(-4, 0, 0), ways=((-0.6, 1, 0.45), (-0.95, 0.6, 0.35), (-1, 0.1, 0.25), (-0.9, -0.1, 0.5)))
    c.key(0.24, rig.pose(**of(W, torso=(4, 4, 6), move=(8, 4, 28), pel=(-2, 2, -6))), skip=HANG).key(0.5, rig.pose(**W), skip=HANG)
    H = of(STAND, torso=(8, -8, -34), move=(-6, 4, 40), pel=(-7, 3, -26), neck=(0, 0, 14), head=(-8, 3, 13), jaw=20, brow=(9, 4), ear=14, wing=(8, -4, -26), tip=(4, -6, -4), pend=-7, ways=((0.95, 0.35, 0.45), (0.8, -0.6, 0.2), (0.35, -1, -0.1), (0.1, -1, -0.3)))
    c.key(0.75, rig.pose(**H), skip=HANG, wave=0.8).key(0.88, rig.pose(**of(H, torso=(9, -9, -38), move=(-8, 6, 46), pel=(-7, 2, -28), jaw=12)), skip=HANG)
    c.key(1.14, rig.pose(**of(STAND, torso=(4, -2, -10), move=(0, 2, 32), pel=(-1, 0, -12), neck=(3, 0, 4), head=(-2, 0, 0), jaw=3, wing=(-6, 0, -2))), skip=HANG)
    # хвост: звено за звеном, как кнут
    w, h, back = rig.pose(**W), rig.pose(**H), rig.pose(**of(STAND, tail=((14, 0, 10), (12, 0, 22), (12, 0, 18), (10, 0, 8))))
    for n, ch in enumerate(HANG):
        c.key(0.3 + 0.04 * n, {ch: w[ch]}, wave=0).key(0.46 + 0.03 * n, {ch: w[ch] * 1.08}, wave=0).key(0.7 + 0.025 * n, {ch: h[ch]}, wave=0).key(0.86 + 0.03 * n, {ch: h[ch] * 1.05}, wave=0).key(1.16 + 0.04 * n, {ch: back[ch]}, wave=0)
    c.step("BR", 0.06, 0.3, (-88, 14), -30, 0.35, 12, fold=6).step("BL", 0.24, 0.54, (86, -38), -26, 0.25, 9, fold=3).step("FL", 0.46, 0.73, (4, -44), -16, 0.5, 14, fold=12)
    c.step("FL", 0.88, 1.16, FORE["L"][:2], 5, 0.5, 14, fold=12).step("BL", 0.96, 1.2, HIND["L"][:2], 5, 0.35, 12, fold=6).step("BR", 1.14, 1.38, HIND["R"][:2], -5, 0.35, 12, fold=6)
    c.hit(0.76, 0.18, 2.0, wings=6).blink(0.12, 0.98)
    return breath(c, 1.4, 0.3)


# ── удар по боссу, победа, поражение, рык
def hurt(rig):
    """Получил удар: голова отлетела, грудь за ней, крылья хлопнули; лапы на месте."""
    S = rig.pose(**STAND)
    c = Clip(rig, "hit", "Получил удар", 0.4667, S, wave=0.35, soft=0.6)
    c.key(0.1, rig.pose(**of(STAND, torso=(-8, 7, -7), move=(6, 18, 18), pel=(5, -4, 4), neck=(-7, 0, -8), head=(-12, 8, -14), jaw=16, lid=0.3, brow=(-7, 0), ear=20, wing=(6, -4, -16), tip=(6, -6, 0))))
    c.key(0.26, rig.pose(**of(STAND, torso=(3, -2, 7), move=(2, -4, 27), neck=(5, 0, 0), head=(2, -2, -4), jaw=5, lid=0.8)))
    return c


def victory(rig):
    """Победа: вырос, крылья во всю ширь, голова к небу; тяжело припечатал лапой, как печатью, и довольно оглядел поле."""
    S = rig.pose(**STAND)
    c = Clip(rig, "victory", "Победа: крылья настежь", 2.2, S, events={"лапа в землю": 1.12})
    c.key(0.18, rig.pose(**of(STAND, torso=(6, 0, 4), move=(2, 0, 38), neck=(8, 0, -3), head=(4, 0, -4), wing=(-14, 2, 6), tip=(-6, 0, 0), lid=0.6)))
    U = of(STAND, torso=(-12, 0, 2), move=(4, 4, 0), pel=(9, 0, -2), neck=(-3, 0, -2), head=(-14, 0, -4), jaw=26, lid=0.45, brow=(-4, 0), ear=8, wing=(-2, -6, -40), tip=(8, -24, -6), tail=((26, 0, 6), (28, 0, 10), (28, 0, 8), (16, 0, 0)))
    c.key(0.56, rig.pose(**U)).key(0.9, rig.pose(**of(U, torso=(-16, 6, 5), move=(14, 5, 0), head=(-11, -3, -10), jaw=30, wing=(4, -6, -42))))
    c.key(1.12, rig.pose(**of(U, torso=(7, -4, -4), move=(-6, -20, 40), pel=(-3, 2, 4), neck=(-1, 0, 0), head=(-8, 0, -2), jaw=14, lid=0.7, wing=(-10, -2, -34), tip=(-4, -16, 0))))
    c.key(1.5, rig.pose(**of(STAND, torso=(-5, 0, -2), move=(-2, 0, 16), neck=(0, 0, 4), head=(-9, 0, 12), jaw=6, lid=0.5, brow=(-3, 0), wing=(-4, -3, -20), tip=(2, -8, 0), tail=((15, 0, 4), (17, 0, 10), (19, 0, 8), (12, 0, 4)))))
    c.key(1.84, rig.pose(**of(STAND, torso=(-1, 0, 2), move=(2, 2, 22), head=(-5, 0, -10), lid=0.7, wing=(-6, 0, -4))))
    c.fly("FR", 0.56, [(0.83, (22, -36, -110), (24, 6, 0)), (0.96, (26, -52, -168), (4, 8, 4)), (1.04, (14, -44, -112), (-2, 4, 2)), (1.12, (8, -34, 0), (0, 0, -2))], 18)
    c.step("FR", 1.62, 1.94, FORE["R"][:2], -5, 0.6, 18).hit(1.13, 0.28, 3.0, wings=8).blink(1.34, 1.88)
    return breath(c, 2.2, 0.5)


def defeat(rig):
    """Поражение: отшатнулся, передние лапы разъехались, рухнул на брюхо, голова на лапах кружится; тяжело поднялся."""
    S = rig.pose(**STAND)
    c = Clip(rig, "defeat", "Поражение", 2.4, S, events={"упал": 0.86})
    c.key(0.14, rig.pose(**of(STAND, torso=(-13, -6, -8), move=(4, 26, 12), pel=(8, 3, 6), neck=(-6, 0, -6), head=(-12, 6, -14), jaw=22, lid=0.3, brow=(-8, 0), ear=20, wing=(8, -6, -22), tip=(6, -8, 0))))
    c.key(0.44, rig.pose(**of(STAND, torso=(4, 9, 9), move=(18, -4, 48), pel=(-3, -5, -6), neck=(6, 0, 2), head=(6, -8, 6), jaw=12, lid=0.5, brow=(-8, 0), ear=16, wing=(-6, -4, -26), tip=(-4, -8, 0))))
    D = of(SLEEP, torso=(8, 6, 4), move=(8, -6, 124), pel=(-7, -5, -4), neck=(40, 0, 2), head=(-14, 6, 4), jaw=12, lid=0.35, brow=(-8, 0), ear=14, wing=(-32, 4, -20), tip=(8, 2, 0),
           fore={"L": (14, -142, 0, (0, 0, 8), (0.6, 0.4, -0.6)), "R": (18, -122, 0, (0, 0, -10), (-0.6, 0.4, -0.6))}, hind={"L": (24, -96, 0, -58, (0, 0, 10), (0.4, -1, 0.3)), "R": (24, -116, 0, -58, (0, 0, -10), (-0.4, -1, 0.3))},
           tail=((-6, 0, 8), (-4, 0, 16), (6, 0, 12), (8, 0, 6)), ways=None)
    c.key(0.88, rig.pose(**D)).key(1.36, rig.pose(**of(D, torso=(7, -3, -3), move=(-4, -4, 121), neck=(36, 0, -2))))
    c.key(1.76, rig.pose(**of(STAND, torso=(7, -3, -2), move=(-2, -2, 62), pel=(-2, 0, 0), neck=(16, 0, 0), head=(-4, 0, -4), jaw=5, lid=0.7, brow=(-3, 0), wing=(-16, 0, -4), tip=(8, 0, 0))))
    c.key(2.1, rig.pose(**of(STAND, torso=(-5, 2, 4), move=(4, 8, 12), head=(3, 0, -5), jaw=3)))
    k = lambda t: bump(t, 0.9, 1.68, 0.28)  # noqa: E731
    c.add("head", lambda t: (4 * math.sin(TAU * 1.25 * t) * k(t), 13 * math.cos(TAU * 1.25 * t) * k(t), 8 * math.sin(TAU * 1.25 * t + 0.6) * k(t))).add("neck", lambda t: (2 * math.sin(TAU * 1.25 * t + 0.4) * k(t), 6 * math.cos(TAU * 1.25 * t + 0.3) * k(t), 0))
    c.add("chest", lambda t: (1.2 * math.sin(TAU * 1.25 * t + 0.6) * k(t), 2 * math.cos(TAU * 1.25 * t + 0.5) * k(t), 2 * math.sin(TAU * 1.25 * t + 1.0) * k(t)))
    c.step("FL", 0.28, 0.58, (14, -142), 8, 0.6, 16).step("FR", 0.44, 0.75, (18, -122), -10, 0.6, 16).step("BL", 0.36, 0.64, (24, -96), 10, **LOW).step("BR", 0.5, 0.78, (24, -116), -10, **LOW)
    c.step("FL", 1.42, 1.74, FORE["L"][:2], 5, 0.75, 14).step("FR", 1.62, 1.94, FORE["R"][:2], -5, 0.75, 14).step("BL", 1.8, 2.08, HIND["L"][:2], 5, 0.3, 12, fold=6).step("BR", 1.98, 2.26, HIND["R"][:2], -5, 0.3, 12, fold=6)
    c.hit(0.86, 0.12, 3.5, wings=9).blink(1.16, 1.9)
    return breath(c, 1.2, 0.8)


def roar(rig):
    """Рык: сел на задние, набрал воздуха, крылья прижал; рухнул вперёд — пасть настежь, крылья во всю ширь, голова ведёт рык из стороны в сторону."""
    S = rig.pose(**STAND)
    c = Clip(rig, "roar", "Рык", 2.8, S, events={"рык": 0.9})
    c.key(0.2, rig.pose(**of(STAND, torso=(5, 0, 4), move=(2, 0, 34), neck=(8, 0, -2), head=(2, 0, -5))))
    IN = of(STAND, torso=(-15, 0, 2), move=(0, 12, -4), pel=(12, 0, -1), neck=(-8, 0, 0), head=(6, 0, -4), jaw=5, lid=0.5, brow=(8, 4), ear=4, wing=(4, 0, 6), tip=(2, 2, 4), tail=((10, 0, 0), (14, 0, 0), (18, 0, 0), (14, 0, 0)))
    c.key(0.62, rig.pose(**IN)).key(0.76, rig.pose(**of(IN, torso=(-17, 0, 2), move=(0, 13, -6), neck=(-10, 0, 0))))
    fore, hind = {"L": (14, -34, 0, (0, 0, 9)), "R": (14, -20, 0, (0, 0, -9))}, {"L": (14, 26, 0, 8, (0, 0, 10)), "R": (14, 14, 0, 4, (0, 0, -10))}
    R = of(STAND, torso=(2, 0, 0), move=(0, -26, 24), pel=(5, 0, 0), neck=(31, 0, 0), head=(-36, 0, 0), jaw=54, brow=(14, 8), ear=20, fore=fore, hind=hind, wing=(-4, -6, -42), tip=(8, -26, -6), tail=((24, 0, 0), (26, 0, 6), (26, 0, 0), (14, 0, 0)))
    c.key(0.98, rig.pose(**R), wave=0.8).key(1.5, rig.pose(**of(R, torso=(2, 0, 2), move=(0, -20, 22), jaw=50))).key(2.0, rig.pose(**of(R, torso=(5, 0, -2), move=(0, -28, 28), jaw=53)))
    c.key(2.4, rig.pose(**of(STAND, torso=(3, 0, 3), move=(2, -4, 32), neck=(8, 0, -2), head=(-4, 0, -5), jaw=8, brow=(5, 2), wing=(-8, 0, -8))))
    k = lambda t: bump(t, 0.92, 2.25, 0.25)  # noqa: E731
    w = lambda t, late=0.0: math.sin(TAU * (t - 0.92 - late) / 0.9)  # noqa: E731
    c.add("neck", lambda t: (1.6 * w(t, 0.1) * k(t), 5 * w(t, 0.04) * k(t), 0)).add("head", lambda t: (2.6 * math.sin(TAU * (t - 0.92) / 0.45) * k(t), 14 * w(t) * k(t), 8 * w(t, 0.1) * k(t)))
    c.add("chest", lambda t: (1.8 * math.sin(TAU * (t - 0.97) / 0.45) * k(t), 7 * w(t, 0.07) * k(t), -5 * w(t, 0.12) * k(t))).add("pel", lambda t: (0, 4 * w(t) * k(t), 0)).add("hip", lambda t: (0.45 * w(t, 0.02) * k(t), -0.12 * math.sin(TAU * (t - 0.92) / 0.45) * k(t), 0))
    c.both("wi", lambda t, s: (3.5 * w(t, 0.15) * k(t), 0, -s * 4 * math.sin(TAU * (t - 1.0) / 0.45) * k(t)))
    c.step("FR", 0.2, 0.5, fore["R"][:2], -9, 0.8, 18).step("FL", 0.62, 0.92, fore["L"][:2], 9, 1.0, 18, -7).step("BR", 0.24, 0.48, hind["R"][:2], -10, 0.25, 10, fold=4)
    c.step("FL", 2.16, 2.46, FORE["L"][:2], 5, 0.7, 18).step("FR", 2.36, 2.66, FORE["R"][:2], -5, 0.7, 18).step("BR", 2.2, 2.44, HIND["R"][:2], -5, 0.25, 10, fold=4)
    c.hit(0.93, 0.26, 2.6, wings=7).blink(2.34)
    return breath(c, 2.8, 0.3)


# ── сон
def asleep(rig):
    """Сон, цикл 6,4 с: лежит, как большая кошка; бока ходят от глубокого дыхания, крылья на спине поднимаются за ними, во сне дёргается ухо и конец хвоста."""
    long, Z = 6.4, rig.pose(**SLEEP)
    c = Clip(rig, "sleep_idle", "Сон", long, Z, loop=True)

    def air(t, late=0.0):
        u = ((t - late) / 3.2) % 1.0
        return smooth(u / 0.42) if u < 0.42 else 1 - smooth((u - 0.42) / 0.52)
    c.add("hip", lambda t: (0.05 * math.sin(TAU * t / long), 0.2 * air(t), 0)).add("chest", lambda t: (-2.6 * air(t, 0.05), 0, 1.4 * math.sin(TAU * t / long))).add("pel", lambda t: (1.6 * air(t, 0.2), 0, 1.0 * math.sin(TAU * t / long)))
    c.add("neck", lambda t: (-1.6 * air(t, 0.15), 0, 0)).add("head", lambda t: (1.6 * air(t, 0.9) - 1.0 * air(t, 0.3), 2.0 * math.sin(TAU * t / long), 2.0 * math.sin(TAU * (t - 0.8) / long))).add("jaw", lambda t: 5 * (1 - air(t, 0.15)))
    c.both("wi", lambda t, s: (3.0 * air(t, 0.15), 0, -s * 2.2 * air(t, 0.15))).both("wt", lambda t, s: (-2.0 * air(t, 0.35), 0, 0))
    c.add("earL", lambda t: (0, 20 * (bump(t % long, 2.1, 2.36, 0.1) + bump(t % long, 2.5, 2.8, 0.1)))).add("brow", lambda t: (-3 * bump(t % long, 4.2, 5.4, 0.3), 0))
    c.add("t3", lambda t: (5 * bump(t % long, 3.9, 5.2, 0.4), 10 * bump(t % long, 3.9, 5.2, 0.4), 0)).add("ts", lambda t: (16 * bump(t % long, 4.1, 4.7, 0.25), 18 * bump(t % long, 4.3, 5.3, 0.3), 0))
    return c


def wings(c, rows):
    """Крылья отдельной дорожкой: rows — [(секунда, плечо крыла, конец крыла)…]; складывается сначала конец, раскрывается — сначала плечо."""
    for t, w, q in rows:
        for side, s in zip(SIDES, (1.0, -1.0)):
            for ch, v in (("wi", w), ("wt", q)):
                if v is not None:
                    c.key(t, {ch + side: log(spread(v, s))}, wave=0)
    return c


def wake(rig):
    """Пробуждение: приоткрыл глаза, поднял голову, лениво огляделся; подтянул передние лапы, поднял перед, за ним зад, расправил крылья. Лёжа — до 1,0 с, стоит — 1,9 с."""
    Z, S = rig.pose(**SLEEP), rig.pose(**STAND)
    c = Clip(rig, "wake", "Просыпается и встаёт", 2.4, Z, S)
    WI = ("wi", "wt")
    A = of(SLEEP, torso=(1, 0, 2), neck=(16, 0, 6), head=(-10, 0, 16), jaw=3, lid=0.55, brow=(-6, 0), ear=4)
    c.key(0.16, rig.pose(**of(SLEEP, lid=0.2, ear=0)), skip=WI).key(0.48, rig.pose(**A), skip=WI).key(0.86, rig.pose(**of(A, torso=(0, 2, -2), neck=(10, 0, -4), head=(-8, 0, -20), lid=0.8, brow=(2, 0))), skip=WI)
    G = of(STAND, torso=(-3, -4, 2), move=(-6, -16, 84), pel=(0, 2, 0), neck=(10, 0, 0), head=(4, 0, -6), jaw=4, brow=(5, 0), hind={"L": SLEEP["hind"]["L"], "R": SLEEP["hind"]["R"]}, ways=SLEEP["ways"])
    c.key(1.26, rig.pose(**G), skip=WI).key(1.6, rig.pose(**of(STAND, torso=(6, 4, 2), move=(8, -6, 38), pel=(-6, -2, 0), neck=(4, 0, 0), head=(-4, 0, -6), jaw=3)), skip=WI)
    c.key(1.92, rig.pose(**of(STAND, torso=(-6, 0, 3), move=(2, 6, 4), head=(2, 0, -7), jaw=6)), skip=WI).key(2.12, rig.pose(**of(STAND, torso=(1, 0, 3), move=(2, 2, 24))), skip=WI)
    wings(c, [(0.62, (-71, -6, 33), 50), (1.0, (-52, -10, 8), 48), (1.3, (-28, -8, -10), 40), (1.62, (-8, -5, -20), 24), (1.9, (2, -6, -30), 8), (2.14, (-7, 0, 2), -4)])
    c.step("FL", 0.8, 1.18, FORE["L"][:2], 5, 0.42, 9, fold=14).step("FR", 1.08, 1.42, FORE["R"][:2], -5, 0.55, 10).step("BL", 1.34, 1.64, HIND["L"][:2], 5, 0.22, 8, fold=3).step("BR", 1.0, 1.3, (16, -84), -8, **LOW).step("BR", 1.58, 1.86, HIND["R"][:2], -5, 0.3, 10, fold=5)
    c.blink(0.62, 1.7).hit(1.93, 0.1, 1.2)
    return breath(c, 2.4, 0.4)


DOWN_AT = 1.6  # засыпание по часам игры (Battle.Timeline.FallAsleep): к этому мигу лежит и глаза закрыты


def doze(rig):
    """Засыпание: вздохнул с приоткрытой пастью, вытянул передние лапы, опустил перед, за ним зад, голова склонилась к лапам. К 1,6 с лежит, глаза
    закрыты; дальше — хвостик клипа 0,8 с поверх начала сна: крылья доскладываются на спину, хвост ложится по звеньям."""
    S, Z = rig.pose(**STAND), rig.pose(**SLEEP)
    c = Clip(rig, "fall_asleep", "Засыпает", DOWN_AT + 0.8, S, Z)
    late = ("wi", "wt", "t1", "t2", "t3", "ts")
    c.key(0.24, rig.pose(**of(STAND, torso=(-6, 0, 3), move=(2, 6, 16), neck=(-3, 0, -2), head=(-9, 0, -6), jaw=20, lid=0.35, brow=(-6, 0))), skip=late)
    c.key(0.62, rig.pose(**of(STAND, torso=(12, 3, 2), move=(4, -12, 78), pel=(-8, 0, 0), neck=(12, 0, 0), head=(-6, 0, 0), jaw=7, lid=0.45, brow=(-6, 0), fore=SLEEP["fore"])), skip=late)
    c.key(1.0, rig.pose(**of(SLEEP, torso=(6, -2, 1), move=(-4, -2, 128), neck=(20, 0, 2), head=(-6, 0, 4), jaw=3, lid=0.3)), skip=late)
    c.key(1.18, rig.pose(**of(SLEEP, torso=(4, 0, 0), move=(0, 0, 137), neck=(28, 0, 3), head=(-9, 2, 6), jaw=3, lid=0.2)), skip=late)
    c.key(1.46, rig.pose(**of(SLEEP, neck=(45, 0, 3), head=(-16, 6, 6))), skip=late).key(1.6, Z, skip=late, wave=0)
    wings(c, [(0.22, (0, -4, -14), 3), (0.62, (-14, -3, -10), 24), (1.05, (-38, -4, 6), 46), (1.6, (-67, -6, 29), 50), (2.0, (-73, -6, 34), 50)])
    # хвост: пока садится — чуть приподнят, потом звено за звеном укладывается вокруг бока
    drag = rig.pose(**of(STAND, tail=((14, 0, 2), (14, 0, 8), (14, 0, 8), (12, 0, 4))))
    for n, ch in enumerate(late[2:]):
        c.key(0.6 + 0.05 * n, {ch: drag[ch]}, wave=0).key(1.4 + 0.14 * n, {ch: Z[ch]}, wave=0)
    f, h = SLEEP["fore"], SLEEP["hind"]
    c.step("FL", 0.2, 0.54, f["L"][:2], 3, 0.6, 16).step("FR", 0.38, 0.74, f["R"][:2], -10, 0.6, 16).step("BL", 0.28, 0.62, h["L"][:2], 8, **LOW).step("BR", 0.56, 0.92, h["R"][:2], -8, **LOW)
    c.hit(1.02, 0.08, 1.4)
    return breath(c, 2.4, 0.4)


# ── дела в стойке
def yawn(rig):
    """Зевнул: голова плавно ушла назад, пасть раскрылась до упора, веки сжались, крылья сами разошлись; причмокнул и встряхнул головой."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_yawn", "Зевнул", 3.4, S)
    c.key(0.45, rig.pose(**of(STAND, torso=(1, 0, 2), move=(0, 0, 22), neck=(9, 0, -2), head=(4, 0, -4), jaw=6, lid=0.55, brow=(-5, 0))))
    Y = of(STAND, torso=(-9, 2, 3), move=(2, 18, 14), pel=(7, 0, -2), neck=(3, 0, -2), head=(-26, 3, -3), jaw=47, lid=0.0, brow=(-9, -2), ear=22, wing=(-6, -4, -24), tip=(6, -10, 0), tail=((18, 0, 6), (24, 0, 10), (26, 0, 8), (16, 0, 0)))
    c.key(1.25, rig.pose(**Y)).key(1.85, rig.pose(**of(Y, torso=(-10, -2, 1), neck=(-4, 0, 2), head=(-20, -4, 3), jaw=53)))
    c.key(2.3, rig.pose(**of(STAND, torso=(3, 0, 2), move=(0, -4, 24), neck=(7, 0, 0), head=(2, 0, -4), jaw=5, lid=0.3, brow=(-5, 0))))
    c.key(2.85, rig.pose(**of(STAND, lid=0.75, jaw=2)))
    k = lambda t: bump(t, 2.3, 3.05, 0.2)  # noqa: E731
    c.add("head", lambda t: (0, 5 * math.sin(TAU * 2.6 * (t - 2.3)) * k(t), 7 * math.sin(TAU * 2.6 * (t - 2.26)) * k(t))).add("jaw", lambda t: 5 * (0.5 - 0.5 * math.cos(TAU * 3.0 * (t - 2.35))) * k(t))
    return breath(c, 3.4, 0.6)


def stretch(rig):
    """Потянулся по-кошачьи: передние лапы далеко вперёд, грудь к земле, зад вверх, крылья назад, хвост трубой; подобрал лапы и встал."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_stretch", "Потянулся", 4.4, S)
    c.key(0.4, rig.pose(**of(STAND, torso=(0, 0, 2), move=(0, 14, 24), neck=(6, 0, -2), lid=0.7)))
    fore = {"L": (10, -128, 0, (0, 0, 6), (0.6, 0.8, 0.2)), "R": (12, -114, 0, (0, 0, -6), (-0.6, 0.8, 0.2))}
    P = of(STAND, torso=(25, 0, 0), move=(0, 14, 78), pel=(-3, 0, 0), neck=(-6, 0, 0), head=(-11, 0, 0), jaw=16, lid=0.2, brow=(-7, 0), ear=16, fore=fore, wing=(-20, -4, -20), tip=(-10, -12, -6), tail=((34, 0, 0), (30, 0, 4), (26, 0, 6), (14, 0, 0)))
    c.key(1.45, rig.pose(**P)).key(1.95, rig.pose(**of(P, torso=(28, 3, 2), move=(2, 24, 86), pel=(-2, -2, 0), head=(-16, 3, 4), jaw=22))).key(2.5, rig.pose(**of(P, torso=(27, -3, -2), move=(-2, 20, 84), head=(-14, -3, -4), jaw=10)))
    c.key(3.1, rig.pose(**of(STAND, torso=(4, 0, 0), move=(0, -16, 40), neck=(6, 0, 0), head=(-4, 0, -2), jaw=3, lid=0.6, wing=(-6, 0, -10)))).key(3.6, rig.pose(**of(STAND, torso=(-6, 0, 3), move=(2, 6, 8), jaw=4)))
    c.step("FL", 0.4, 0.8, fore["L"][:2], 6, 0.7, 20).step("FR", 0.72, 1.12, fore["R"][:2], -6, 0.7, 20).step("FL", 2.7, 3.08, FORE["L"][:2], 5, 0.7, 14).step("FR", 2.98, 3.36, FORE["R"][:2], -5, 0.7, 14)
    c.blink(3.3)
    return breath(c, 2.2, 0.6)


def ruffle(rig):
    """Встряхнул крыльями: раскрыл во всю ширь, тело прокрутилось волной от плеч к тазу, крылья трижды хлопнули и улеглись."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_wings", "Встряхнул крыльями", 3.0, S)
    c.key(0.35, rig.pose(**of(STAND, torso=(4, 0, 3), move=(2, 0, 30), neck=(8, 0, -2), wing=(-14, 3, 10), tip=(-6, 2, 4), lid=0.7)))
    O = of(STAND, torso=(-4, 0, 2), move=(2, 2, 14), neck=(4, 0, -2), head=(3, 0, -5), jaw=3, lid=0.35, ear=10, wing=(0, -6, -40), tip=(6, -20, -6))
    c.key(0.85, rig.pose(**O)).key(1.75, rig.pose(**of(O, wing=(-4, -5, -34)))).key(2.35, rig.pose(**of(STAND, move=(2, 2, 24), wing=(-8, 0, -2), tip=(-3, 0, 0))))
    k = lambda t: bump(t, 0.75, 2.0, 0.3)  # noqa: E731
    w = lambda t, late=0.0: math.sin(TAU * 2.0 * (t - 0.8 - late))  # noqa: E731
    c.both("wi", lambda t, s: (4 * w(t, 0.02) * k(t), 0, -s * 13 * w(t) * k(t))).both("wt", lambda t, s: (7 * w(t, 0.12) * k(t), -s * 9 * w(t, 0.1) * k(t), 0))
    c.add("head", lambda t: (0, 4 * w(t) * k(t), 9 * w(t) * k(t))).add("neck", lambda t: (0, 2 * w(t, 0.02) * k(t), 5 * w(t, 0.03) * k(t))).add("chest", lambda t: (0, -2 * w(t, 0.08) * k(t), 5 * w(t, 0.08) * k(t))).add("pel", lambda t: (0, 3 * w(t, 0.16) * k(t), 5 * w(t, 0.16) * k(t)))
    c.blink(2.3)
    return breath(c, 3.0, 0.5)


def lazy(rig):
    """Лениво махнул хвостом: широкая дуга в одну сторону и в другую, голова поворачивается следом, смотрит из-под век."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_tail", "Махнул хвостом", 3.8, S)
    A = of(STAND, torso=(-3, -4, -3), move=(-8, 6, 18), pel=(2, 4, 8), neck=(4, 0, 6), head=(3, 4, 20), lid=0.6, brow=(-4, 0), tail=((22, 0, 20), (22, 0, 24), (22, 0, 20), (16, 0, 10)))
    B = of(STAND, torso=(-2, 5, 6), move=(12, 4, 20), pel=(1, -4, -10), neck=(5, 0, -8), head=(4, -5, -24), lid=0.6, brow=(-4, 0), tail=((22, 0, -26), (22, 0, -28), (24, 0, -24), (18, 0, -12)))
    c.key(1.0, rig.pose(**A)).key(1.3, rig.pose(**of(A, torso=(-4, -3, -3), head=(1, 4, 22)))).key(2.25, rig.pose(**B)).key(2.6, rig.pose(**of(B, torso=(-4, 4, 5), head=(2, -5, -26))))
    c.key(3.2, rig.pose(**of(STAND, torso=(-1, 0, 2), move=(4, 2, 22), lid=0.85, tail=((10, 0, 4), (12, 0, 10), (14, 0, 8), (10, 0, 2)))))
    c.blink(1.55, 3.0)
    return breath(c, 1.9, 0.9)


MAKE = {"sleep_idle": asleep, "wake": wake, "combat_idle": idle, "walk": walk, "heavy_paw": paw, "tail_strike": tail, "hit": hurt, "victory": victory, "defeat": defeat, "roar": roar, "fall_asleep": doze,
        "idle_yawn": yawn, "idle_stretch": stretch, "idle_wings": ruffle, "idle_tail": lazy}
ENDS = {"wake": ("sleep", "stand"), "fall_asleep": ("stand", "sleep")}
LOOPS = {"combat_idle": 6.4, "sleep_idle": 6.4, "walk": PERIOD}
FEET_CH = {k + q for k in ("ft", "fr") for q in LEGS}
ATTACK = {"bite": "heavy_paw", "swipe": "tail_strike"}  # вид выпада в игре → клип


def turn(job):
    """Один клип 60 к/с без сведения краёв: считается отдельным процессом. job — (имя, каналы общих поз): у циклов каналы их первого кадра в ответе."""
    name, common = job
    rig = Sphinx()
    if common:
        plain = rig.pose
        rig.pose = lambda **q: {**plain(**q), **{k: v for k, v in common["stand" if q == STAND else "sleep"].items() if k not in FEET_CH}} if q in (STAND, SLEEP) else plain(**q)
    c = MAKE[name](rig)
    if name in LOOPS:  # длинный прогон, берётся середина: пружины вошли в круг
        n = int(round(c.long * FPS))
        turns = {"walk": 7, "combat_idle": 3, "sleep_idle": 3}[name]
        js = c.frames(long=c.long * turns)
        if name == "walk":  # шаг — на месте
            js = [{k: (p - c.shift * i / FPS, m) for k, (p, m) in j.items()} for i, j in enumerate(js)]
        return (*ring(rig, js, n * (turns - 2), n), {k: v[n * (turns - 2)] for k, v in c.v.items()})
    return c.frames(), None, None


def make(only=(), workers=8):
    """Клипы (все или only): {имя: кадры 60 к/с}, описания, остатки на стыках."""
    names = [n for n in MAKE if not only or n in only]
    jobs = list(dict.fromkeys([*(n for n in ("combat_idle", "sleep_idle") if n in MAKE), *names]))
    first = [n for n in jobs if n in ("combat_idle", "sleep_idle")]
    with ProcessPoolExecutor(min(workers, len(jobs))) as pool:
        got = dict(zip(first, pool.map(turn, [(n, None) for n in first])))
        common = {"stand": got["combat_idle"][2], "sleep": got[first[-1]][2]}
        rest = [n for n in jobs if n not in first]
        got |= dict(zip(rest, pool.map(turn, [(n, common) for n in rest])))
    rig = Sphinx()
    keys = {"stand": got["combat_idle"][0][0], "sleep": got[first[-1]][0][0]}
    full, notes = {}, {}
    for n in names:
        js, note, _ = got[n]
        if n not in LOOPS:
            a, b = ENDS.get(n, ("stand", "stand"))
            js, note = meet(rig, js, keys[a], keys[b], 0.12 if n == "hit" else 0.3)
        full[n], notes[n] = js, note
    return rig, full, notes, {n: MAKE[n](rig) for n in names}


# ── замеры D142 п. 14
def jerks(mats, most=9.0):
    """Кадры, где скорость поворота меняется рывком, градусы за кадр."""
    v = [np.zeros(3)] + [log(b @ a.T) for a, b in zip(mats, mats[1:])]
    return [(i, round(float(np.linalg.norm(v[i] - v[i - 1])), 1)) for i in range(2, len(v)) if np.linalg.norm(v[i] - v[i - 1]) > most]


def slides(rig, js, walk=0.0):
    """Самый длинный путь стоящей лапы по земле за одну опору, стады: по нижней точке подошвы."""
    out = {}
    for q in LEGS:
        foot, far, run = rig.paw[q], 0.0, 0.0
        flat = rig.hull[foot]
        for i in range(1, len(js)):
            a, b = js[i - 1][foot], js[i][foot]
            pa, pb = flat @ a[1].T + a[0], flat @ b[1].T + b[0]
            pb = pb + np.array([0, 0, walk / FPS])
            touch = np.maximum(pa[:, 1], pb[:, 1]) < 0.045
            if touch.any():
                run += float(np.linalg.norm((pb - pa)[touch][:, [0, 2]], axis=1).min())
                far = max(far, run)
            else:
                run = 0.0
        out[q] = round(far, 3)
    return out


def still(js, loop):
    """Самое долгое время, когда корпус почти замер (медленнее 1,2°/с и 0,06 стада/с), секунд."""
    best = run = 0
    row = js[:-1] * 2 if loop else js
    for a, b in zip(row, row[1:]):
        w = np.linalg.norm(log(a["Torso"][1].T @ b["Torso"][1])) * FPS
        v = np.linalg.norm(b["Torso"][0] - a["Torso"][0]) * FPS
        run = run + 1 if w < 1.2 and v < 0.06 else 0
        best = max(best, run)
    return round(best / FPS, 2)


def check(rig, name, js, note, clip):
    loop = name in LOOPS
    hits = [t for k, t in clip.events.items() if k != LEAD]
    bad = {}
    for k in rig.order:
        rows = [j[k][1] for j in js] + ([js[1][k][1], js[2][k][1]] if loop else [])
        far = [(i, v) for i, v in jerks(rows) if not k.startswith("Eyelid") and not any(-0.07 < i / FPS - h < 0.09 for h in hits)]
        if far:
            bad[k] = max(far, key=lambda q: q[1])
    deep = min((round(rig.low(j, k), 2), k, round(i / FPS, 2)) for i, j in enumerate(js) for k in rig.order)
    row = dict(name=name, title=clip.title, long=round((len(js) - 1) / FPS, 2), jerks=bad, slide=slides(rig, js, SPEED if name == "walk" else 0.0), still=still(js, loop), deep=deep, seam=note)
    print(f"SPHINX {name:12s} {row['long']:.2f} с · рывки {bad or 'нет'} · лапы {row['slide']} · замер {row['still']} с · ниже всего {deep} · стык {note}")
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    path = args.pop(args.index("--show") + 1) if "--show" in args else None
    names = [a for a in args if not a.startswith("--")]
    rig, full, notes, clips = make(names)
    rows = [check(rig, n, full[n], notes[n], clips[n]) for n in full]
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"fps": FPS, "walk": SPEED, "period": PERIOD, "clips": {n: [pack(j) for j in js] for n, js in full.items()}, "titles": {n: clips[n].title for n in full},
                       "events": {n: clips[n].events for n in full}, "check": rows}, f, ensure_ascii=False)
        print("SPHINX кадры", path, {n: len(js) for n, js in full.items()})


if __name__ == "__main__":
    main()
