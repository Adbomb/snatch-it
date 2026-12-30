"""Движения Дракона (босс 10, D142 п. 14): древний и гордый, знает, что сильнее всех; медленный и очень тяжёлый, резкий только в миг удара.

Клипы — на все действия прежнего дракона, время касания и длительности — его же (BossPoses): лапа 1,4 с (касание 0,8), укус 1,4 (0,75), крылья 1,4
(0,8), хвост по левому боку 1,4 (0,75), залп 3,0 (прицел до 1,45, выстрел 1,95), стойка 3,6, поворот 90° за 1,8 с, удар по нему 0,6, победа 2,2,
поражение 2,4, засыпание 1,6, сон 6,4, пробуждение 2,4. Шаг — 1,9 с: ровно два прежних цикла при той же скорости 10 стадов в секунду. Новое — рык и
четыре дела в стойке. Стык клипов — по общим позам: стойка — первый кадр её цикла, сон — первый кадр сна. В игру пока ничего не пишет (этап 4).
Запуск: python scripts/bosses2/dragon_moves.py [--show кадры.json] [--cuts] [клип…] — считает клипы, печатает замеры D142 п. 14; --cuts — и входы
крыльев, хвоста, рук и челюсти в тело (Solid).
Зависит от: dragon_body.py, dragon_clip.py, beast.py и fist_rig.py (только чтение).
"""

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dragon_body import claw as claw_of  # noqa: E402
from dragon_body import FPS, RY, SIDES, SIGN, Dragon, Solid, about, exp, log, pack, smooth, unit  # noqa: E402
from dragon_clip import Clip, bump, meet, ring, settle  # noqa: E402

TAU = 2 * math.pi
LEAD = "начало выпада в игре (AttackAt)"
SPEED, PERIOD, DUTY = 10.0, 1.9, 0.62  # шаг: стадов в секунду (Config/Battle), цикл, доля цикла, когда стопа на земле
START = 0.254  # с какой доли цикла начинается шаг: левая стоит там же, где в стойке, правая только оторвалась
RATE, SPIN, HOLD = 50.0, 1.8, 0.6  # поворот на месте: градусов в секунду (TurnRate), цикл, доля цикла на опоре
# крылья: позы найдены перебором — перепонка видна спереди и в три четверти, вход в тело ≤ 0,25 стада
WIDE = ((5, -20, -15), (7, -1, -25), (0, 0, 0), (18, -19, -17))  # вскинуты и раскрыты во всю ширь
OPEN = ((2, 0, -13), (1, 4, -16), (0, 0, 0), (8, -8, -12))  # раскрыты в стороны, как на листе
HALF = ((2, 2, -2), (1, 3, -7), (0, 0, 0), (4, -8, -7))  # приоткрыты
RAISED = ((-22, -6, -1), (-12, -8, -14), (0, 0, 0), (5, -7, -14))  # тело упало вперёд — крылья над спиной
FLARE = ((-12, -7, -9), (-12, -6, -15), (0, 0, 0), (5, -7, -12))  # раскрыты, тело чуть наклонено
AXIS = 1706.0  # столбец листа между стоп: вокруг него дракон поворачивается (в игре — точка корня)
FEET_CH = {"ftL", "frL", "knL", "ftR", "frR", "knR"}


def both(*turn):
    return tuple(turn)


# ── позы (числа листа, как в scripts/blender/bosses2/dragon2_poses.py)
FEET = {"L": ((112, 1682), (0, 12)), "R": ((-108, 1730), (0, -12))}
STAND = dict(pel=(3, 0, 3), move=(0, 0, 12), torso=(-2, 0, 3), neck=(7, 0, -3), head=(10, 0, -3), jaw=-18, feet=FEET,
             arms={"L": ((236, 1440, 868), None, (12, 0, -8)), "R": ((-230, 1470, 880), None, (6, 0, 10))}, wing=both((4, 5, 8), (0, 4, 0), (0, 0, 0), (0, -8, 0)),
             tail=((2, 0, 14), (-1, 0, 20), (-4, 0, 20), (-7, 0, 16), (-3, 0, 6)))
FUP = {"L": (0.5, 0.8, -0.9), "R": (-0.5, 0.8, -0.9)}  # локти вниз и назад
ROAR = dict(STAND, pel=(-9, 0, 0), move=(0, 6, 14), torso=(-8, 0, 0), neck=(6, 0, -2), head=(3, 0, -2), jaw=12, brow=(0, 6), wing=WIDE,
            arms={"L": ((326, 1450, 742), FUP["L"], (50, 22, 0)), "R": ((-322, 1430, 762), FUP["R"], (50, -22, 0))}, tail=((16, 0, 10), (2, 0, 14), (-3, 0, 14), (-6, 0, 12), (0, 0, 6)), glow=(1.7, 1.9, 1.6))
SWING = dict(STAND, pel=(-6, 4, -12), move=(-8, 14, 16), torso=(-8, 6, -26), neck=(6, 0, 14), head=(8, 0, 16), jaw=-10, wing=both((-1, -4, 0), (2, -2, -4), (0, 0, 0), (10, -10, -5)),
             arms={"L": ((246, 1390, 800), None, (56, 0, -10)), "R": ((-286, 1540, 520), (-1, 0.3, 0.2), (48, -12, -10))}, tail=((9, 0, 14), (0, 0, 16), (-4, 0, 14), (-7, 0, 10), (0, 0, 4)))
SLAM = dict(STAND, pel=(26, -5, 6), move=(0, -30, 52), torso=(12, -11, 18), neck=(-14, 0, -8), head=(-16, 5, -10), jaw=4, wing=both((-19, -11, -17), (-17, -8, -25), (0, 0, 0), (-2, -6, -10)), wingR=both((-10, -24, -8), (-10, -12, -10), (0, 0, 0), (12, -16, -15)),
            arms={"L": ((336, 1500, 806), (0.7, 0.7, -0.6), (70, 25, 0)), "R": ((-186, 1330, 1020), (-1, 0.2, -0.3), (86, -8, 6))}, tail=((-24, 0, 6), (-5, 0, 8), (2, 0, 8), (6, 0, 8), (4, 0, 4)), plant={"R": 1.0})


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


def breath(c, every=3.6, deep=1.0, shift=0.0):
    """Дыхание: грудь поднимается, плечи за ней, шея и голова позже, крылья чуть расходятся, трещины и горло светлеют."""
    w = lambda t, late=0.0: math.sin(TAU * ((t - late) / every + shift))  # noqa: E731
    c.add("hip", lambda t: (0, 0.16 * deep * w(t), 0)).add("chest", lambda t: (-1.7 * deep * w(t, 0.05), 0, 0)).add("neck", lambda t: (-1.1 * deep * w(t, 0.25), 0, 0)).add("head", lambda t: (-0.5 * deep * w(t, 0.45), 0, 0))
    c.add("jaw", lambda t: 1.6 * deep * w(t, 0.7)).add("gl", lambda t: [0.16 * deep * w(t, q) for q in (0.1, 0.35, 0.6)])
    c.both("sh", lambda t, s: 0.32 * deep * w(t, 0.1)).both("w1", lambda t, s: (0.6 * deep * w(t, 0.2), 0, -1.5 * s * deep * w(t, 0.2)))
    c.both("w4", lambda t, s: (0, -2.2 * s * deep * w(t, 0.55), 0))
    return c


# ── стойка
def idle(rig):
    """Стойка, цикл 3,6 с: глубоко дышит, переносит вес, медленно ведёт взглядом, хвост ходит волной, булава последней."""
    long, S = 3.6, rig.pose(**STAND)
    c = Clip(rig, "combat_idle", "Стойка", long, S, loop=True)
    a = lambda t, late=0.0, n=1: math.sin(TAU * n * (t - late) / long)  # noqa: E731
    c.add("hip", lambda t: (1.25 * a(t), -0.3 - 0.22 * a(t, 0.45, 2), 0.35 * a(t, 0.3))).add("pel", lambda t: (0.8 * a(t, 0.2, 2), 1.6 * a(t, 0.1), 2.2 * a(t, 0.05)))
    c.add("chest", lambda t: (0.7 * a(t, 0.5, 2), -2.6 * a(t, 0.25), -2.4 * a(t, 0.2)))
    look = [(0, 0), (0.5, 2), (1.2, 8), (1.9, 7), (2.7, -7), (3.2, -6), (3.6, 0)]
    c.add("neck", lambda t: (0.8 * a(t, 0.5), 0.5 * smile((t + 0.15) % long, look), -1.0 * a(t, 0.5)))
    c.add("head", lambda t: (1.2 * a(t, 0.75), smile(t % long, look), 1.6 * a(t, 0.7)))
    c.add("brow", lambda t: (1.2 * a(t, 1.0), 2.0 * a(t, 1.0)))
    c.add("haL", lambda t: (0.3 * a(t, 0.4), 0.3 * a(t, 0.5), 0.7 * a(t, 0.35))).add("haR", lambda t: (0.3 * a(t, 0.4), 0.3 * a(t, 0.7), -0.7 * a(t, 0.35)))
    c.both("hr", lambda t, s: (4 * a(t, 0.8 + 0.2 * s), 0, 2.5 * a(t, 0.6)))
    for i, k in enumerate((2.4, 3.6, 4.8, 6.0, 7.0)):  # волна по звеньям
        c.add(f"t{i + 1}", lambda t, i=i, k=k: (0.5 * k * a(t, 0.4 + 0.28 * i, 2) * 0.5, k * a(t, 0.1 + 0.3 * i), 0))
    c.after.append(lambda v, t: v["lid"].__setitem__((slice(None), 0), [1 - max(bump(x % long, 2.02, 2.34, 0.12, 0.16), 0.0) for x in t]))
    return breath(c, long)


# ── поворот на месте
def spin(rig, side):
    """Поворот на 90° за 1,8 с: переступает по одному разу каждой ногой, голова и грудь ведут, хвост отстаёт волной."""
    s, S = SIGN[side], of(STAND, move=(0, -4, 24), pel=(5, 0, 0), torso=(1, 0, 6 * SIGN[side]), neck=(6, 0, 7 * SIGN[side]), head=(9, 0, 7 * SIGN[side]))
    S = of(S, tail=tuple((x, 0, (8 - 7 * s) if i < 4 else 2 - 3 * s) for i, (x, _, _) in enumerate(STAND["tail"])))
    c = Clip(rig, "turn_step_" + ("left" if s > 0 else "right"), "Поворот " + ("влево" if s > 0 else "вправо"), SPIN, rig.pose(**S), loop=True)
    f = lambda t, late=0.0, n=1: TAU * n * (t / SPIN - late)  # noqa: E731
    lead, other = side, "R" if side == "L" else "L"
    # ведущая стопа в воздухе в начале цикла: вес — на другой
    w = lambda t, late=0.0: -s * math.sin(f(t, late + 0.05))  # noqa: E731 — плюс — вес на левой
    c.add("hip", lambda t: (1.7 * w(t), -0.35 + 0.5 * math.cos(f(t, 0.2, 2)), 0.0)).add("pel", lambda t: (1.0 * math.sin(f(t, 0.1, 2)), 3.4 * math.sin(f(t, 0.02, 2)), 2.6 * w(t, 0.02)))
    c.add("chest", lambda t: (1.4 * math.sin(f(t, 0.2, 2)), 2.6 * math.sin(f(t, 0.1, 2)), -3.2 * w(t, 0.08))).add("neck", lambda t: (1.2 * math.sin(f(t, 0.3, 2)), 2.0 * math.sin(f(t, 0.16, 2)), 0))
    c.add("head", lambda t: (1.4 * math.sin(f(t, 0.4, 2)), 1.5 * math.sin(f(t, 0.2, 2)), 1.2 * w(t, 0.2)))
    c.both("ha", lambda t, q: (0.4 * w(t, 0.1), 0.35 * math.sin(f(t, 0.2, 2)), q * 1.5 * math.sin(f(t, 0.12)))).both("w1", lambda t, q: (1.5 * math.sin(f(t, 0.25, 2)), 0, 2.0 * q * math.sin(f(t, 0.2, 2))))
    for i, k in enumerate((1.5, 2.5, 4.0, 5.5, 7.0)):
        c.add(f"t{i + 1}", lambda t, i=i, k=k: (0.4 * k * math.sin(f(t, 0.2 + 0.09 * i, 2)), k * math.sin(f(t, 0.1 + 0.09 * i, 2)), 0))
    mid = rig.at((0, AXIS, 0))[2]
    half = RATE * SPIN * HOLD / 2  # на сколько градусов стопа уходит вперёд за опору

    def legs(v, t):
        for q in SIDES:
            off, home, yaw = 0.0 if q == lead else 0.5, rig.at((*FEET[q][0], 1018)), FEET[q][1][1]
            pos, turn = [], []
            for x in t:
                u = (x / SPIN - off) % 1.0
                air = 1 - HOLD
                if u < air:  # в воздухе: от −half к +half
                    k = u / air
                    a, e = -half + 2 * half * settle(k), 0.0
                    p = 16 * math.sin(math.pi * min(k * 1.5, 1)) * (1 - smooth((k - 0.4) / 0.4)) - 5 * bump(k, 0.6, 1.0, 0.25, 0.15)
                    up = 1.9 * math.sin(math.pi * k) ** 0.95
                else:
                    a, p, up = half - RATE * SPIN * (u - air), 0.0, 0.0
                r = RY(s * a)
                spot = r @ np.array([home[0], 0, home[2] - mid]) + np.array([0, home[1], mid])
                pos.append(rig.foot(q, spot, p, yaw + s * a) + np.array([0, up, 0]))
                turn.append((p, yaw + s * a, 0))
            v["ft" + q], v["fr" + q] = np.array(pos), np.array(turn)

    c.feet = lambda v, t: legs(v, t)
    return breath(c, SPIN, 0.35)


# ── удары
def claw(rig):
    """Удар лапой: тяжело заносит лапу над рогами, обрушивает её в землю перед собой, делая шаг правой. Касание — 0,8 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "claw_swipe", "Удар лапой", 1.4, S, events={LEAD: 0.55, "касание": 0.8})
    W = {"w1", "w2", "w3", "w4"}
    c.key(0.14, rig.pose(**of(STAND, pel=(7, 0, 6), move=(-4, -2, 28), torso=(4, 0, 6), neck=(4, 0, -5), head=(8, 0, -5), jaw=-21)))
    c.key(0.44, rig.pose(**SWING)).key(0.56, rig.pose(**of(SWING, pel=(-8, 5, -14), move=(-10, 18, 14), torso=(-10, 7, -29), neck=(5, 0, 15), head=(8, 0, 18), jaw=-4)))
    c.key(0.7, rig.pose(**of(SLAM, pel=(12, -2, 0), move=(-4, -12, 34), torso=(4, -4, 2), arms={"L": ((300, 1480, 790), (0.7, 0.7, -0.6), (64, 14, 0)), "R": ((-246, 1330, 690), (-1, 0.2, -0.3), (64, -2, -4))}, jaw=0,
                             plant=0.0)), skip=W, wave=0.3)
    c.key(0.8, rig.pose(**SLAM), skip=W, wave=0.0).key(0.94, rig.pose(**of(SLAM, move=(0, -29, 55), jaw=-6)), wave=0.2)  # крылья запаздывают
    c.key(1.16, rig.pose(**of(STAND, pel=(9, 0, 4), move=(-2, -8, 26), torso=(2, 0, 5), neck=(3, 0, -4), head=(6, 0, -4), jaw=-16, arms={"L": ((252, 1452, 856), None, (22, 4, -7)), "R": ((-234, 1430, 860), None, (24, 0, 9))})), wave=0.4)
    c.step("R", 0.46, 0.78, (-112, 1572), -10, 2.4).step("R", 1.02, 1.36, (-108, 1730), -12, 1.6, roll=16)
    c.stiff, c.tight = 1.15, 1.15
    return c.hit(0.8, 1.1, 3.0, wings=2.5)


def roar(rig):
    """Рык: набрал воздух, поднялся во весь рост, крылья во всю ширь; голова ведёт рыком слева направо."""
    S = rig.pose(**STAND)
    c = Clip(rig, "roar", "Рык", 3.0, S, events={"рык": 0.85})
    c.key(0.42, rig.pose(**of(STAND, pel=(9, 0, 1), move=(0, 4, 34), torso=(8, 0, 1), neck=(16, 0, 0), head=(10, 0, 0), jaw=-23, lid=0.55, brow=(0, 4), glow=(1.7, 1.2, 0.8), wing=both((6, 10, 10), (0, 9, 0), (0, 0, 0), (0, 4, 0)),
                             arms={"L": ((214, 1430, 850), None, (30, -6, -10)), "R": ((-210, 1450, 860), None, (24, 6, 10))})))
    c.key(0.92, rig.pose(**ROAR)).key(1.5, rig.pose(**of(ROAR, pel=(-10, 0, 0), torso=(-9, 0, 0), jaw=13))).key(2.1, rig.pose(**of(ROAR, jaw=11)))
    c.key(2.55, rig.pose(**of(STAND, pel=(5, 0, 2), move=(0, 0, 20), jaw=-10, glow=(1.3, 1.3, 1.2))))
    sweep = [(0.7, 0), (1.05, 9), (1.6, 6), (2.15, -10), (2.6, 0)]
    c.add("neck", lambda t: (0, 0.55 * smile(t, sweep), 0)).add("head", lambda t: (-3 * bump(t, 0.8, 2.3, 0.3), smile(t - 0.06, sweep), 0.3 * smile(t, sweep)))
    push = lambda t, late=0.0: bump(t, 0.95, 2.35, 0.35) * math.sin(TAU * 1.35 * (t - 0.95 - late))  # noqa: E731 — рык идёт толчками
    c.add("hip", lambda t: (0, 0.35 * push(t), 0)).add("chest", lambda t: (-3.2 * push(t, 0.06), 0.25 * smile(t - 0.05, sweep), 0)).add("neck", lambda t: (2.4 * push(t, 0.16), 0, 0)).add("head", lambda t: (-2.6 * push(t, 0.24), 0, 0))
    c.both("sh", lambda t, s: 0.8 * push(t, 0.1)).both("ha", lambda t, s: (0.7 * s * push(t, 0.2), -0.5 * push(t, 0.2), 0.5 * push(t, 0.2))).both("hr", lambda t, s: (-7 * push(t, 0.28), 0, 0)).add("jaw", lambda t: 2.2 * bump(t, 0.95, 2.2, 0.3) * math.sin(TAU * 1.6 * (t - 0.9)))
    c.both("w4", lambda t, s: (0, 4 * s * bump(t, 1.0, 2.4, 0.4) * math.sin(TAU * 0.95 * (t - 1.0)), 0)).both("w1", lambda t, s: (0, 0, 2.5 * s * bump(t, 1.0, 2.4, 0.4) * math.sin(TAU * 0.95 * (t - 0.9))))
    return c.hit(0.9, -0.5, -2.0)


def bite(rig):
    """Укус: шея отходит назад, как у змеи, пасть раскрывается, голова падает вперёд и вниз до роста бойца, челюсти смыкаются. Касание — 0,75 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "bite", "Укус", 1.4, S, events={LEAD: 0.5, "касание": 0.75})
    low = {"L": ((262, 1540, 868), None, (14, 6, 0)), "R": ((-258, 1560, 868), None, (14, -6, 0))}
    c.key(0.14, rig.pose(**of(STAND, pel=(7, 0, 2), move=(0, -2, 26), torso=(3, 0, 2))), skip=("jaw",))
    coil = of(STAND, pel=(-6, 2, 5), move=(2, 18, 18), torso=(-9, 0, 7), neck=(-16, 0, 6), head=(28, 0, 4), brow=(3, 4), wing=HALF, arms=low, tail=((12, 0, 12), (0, 0, 16), (-4, 0, 16), (-6, 0, 12), (0, 0, 4)))
    c.key(0.42, rig.pose(**coil), skip=("jaw",)).key(0.55, rig.pose(**of(coil, pel=(-8, 3, 6), move=(2, 22, 18), torso=(-11, 0, 8), neck=(-18, 0, 7), head=(30, 0, 5))), skip=("jaw",))
    snap = of(STAND, pel=(23, -2, -3), move=(0, -48, 58), torso=(18, -3, -4), neck=(8, 0, -3), head=(-24, 9, -4), brow=(0, 5), wing=RAISED, tail=((-14, 0, 8), (-6, 0, 10), (0, 0, 10), (4, 0, 8), (4, 0, 4)),
              arms={"L": ((288, 1590, 812), (1, 0.6, 0.3), (24, 16, 0)), "R": ((-282, 1610, 812), (-1, 0.6, 0.3), (24, -16, 0))})
    c.key(0.7, rig.pose(**snap), skip=("jaw", "w1", "w2", "w3", "w4"), wave=0.2).key(0.84, rig.pose(**of(snap, pel=(25, -2, -3), move=(0, -49, 57), neck=(11, 0, -3), head=(-26, 12, -6))), skip=("jaw",), wave=0.2)
    c.key(1.02, rig.pose(**of(snap, pel=(14, 0, 2), move=(0, -26, 36), torso=(8, 2, 2), neck=(4, 0, 5), head=(-2, -8, 6), arms=low, wing=both((-8, 2, 2), (-4, 0, -4), (0, 0, 0), (2, -8, -6)))), skip=("jaw",), wave=0.4)
    for t, a in ((0.3, -20), (0.52, 8), (0.66, 17), (0.71, 15), (0.76, -24), (1.0, -24), (1.2, -19)):  # щелчок — без волны и пружины
        c.key(t, {"jaw": [a]}, wave=0.0)
    c.add("gl", lambda t: [0.3 * bump(t, 0.3, 0.8, 0.2), 0.8 * bump(t, 0.35, 0.8, 0.2), 0.9 * bump(t, 0.4, 0.78, 0.2, 0.06)])
    c.stiff, c.tight = 1.1, 1.1
    return c.hit(0.77, 0.6, 2.2, wings=3.0)


def wings(rig):
    """Удар крыльями: приподнялся, крылья вскинуты во всю ширь, обрушились вперёд до земли — от плеча к кончикам. Касание — 0,8 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "wing_buffet", "Удар крыльями", 1.4, S, events={LEAD: 0.55, "касание": 0.8})
    fly = {f"w{i}" for i in range(1, 5)}
    c.key(0.13, rig.pose(**of(STAND, pel=(8, 0, 1), move=(0, 0, 30), torso=(5, 0, 1), neck=(8, 0, -1), head=(8, 0, -1), jaw=-22, wing=both((4, 10, 10), (0, 8, 0), (0, 0, 0), (0, 2, 0)))))
    W = of(STAND, pel=(-9, 0, 0), move=(0, 16, 8), torso=(-10, 0, 0), neck=(6, 0, 0), head=(14, 0, 0), jaw=-12, brow=(2, 5), wing=WIDE, tail=((14, 0, 10), (6, 0, 14), (2, 0, 14), (0, 0, 10), (0, 0, 4)),
           arms={"L": ((286, 1560, 812), (1, 0.5, 0.2), (30, 20, 0)), "R": ((-282, 1570, 818), (-1, 0.5, 0.2), (30, -20, 0))})
    c.key(0.36, rig.pose(**W), wave=0.6).key(0.5, rig.pose(**of(W, pel=(-11, 0, 0), torso=(-12, 0, 0), wing=both((1, -24, -9), (3, -6, -20), (0, 0, 0), (14, -24, -20)))), wave=0.2)
    B = of(STAND, pel=(17, 0, 0), move=(0, -26, 40), torso=(12, 0, 0), neck=(-8, 0, 0), head=(-8, 0, 0), jaw=8, brow=(0, 6), wing=both((-12, 42, -8), (-13, 38, -18), (0, 0, 0), (50, 10, -130)), tail=((-14, 0, 8), (-5, 0, 10), (0, 0, 10), (4, 0, 8), (4, 0, 4)),
           arms={"L": ((277, 1657, 909), (1, 0.6, 0.3), (-29, 16, 0)), "R": ((-277, 1657, 909), (-1, 0.6, 0.3), (-29, -16, 0))}, glow=(1.5, 1.3, 1.4))
    c.key(0.73, rig.pose(**B), skip=fly, wave=0.3).key(0.92, rig.pose(**of(B, pel=(18, 0, 0), move=(0, -27, 43))), skip=fly, wave=0.3)
    v = rig.pose(**B)
    for i, at in enumerate((0.785, 0.8, 0.815, 0.825)):  # плечо раньше, кончики последними
        for s in SIDES:
            c.key(at, {f"w{i + 1}{s}": v[f"w{i + 1}{s}"]}, wave=0.0).key(at + 0.17, {f"w{i + 1}{s}": v[f"w{i + 1}{s}"]}, wave=0.0)
    c.key(1.16, rig.pose(**of(STAND, pel=(6, 0, 2), move=(0, -4, 20), jaw=-14, wing=both((0, 10, 2), (0, 12, -4), (0, 0, 0), (6, -4, -10)))), wave=0.5)
    c.tight, c.free = 2.2, 0.7
    return c.hit(0.82, 0.7, 2.4, wings=1.5)


def tail(rig):
    """Удар хвостом по левому боку: хвост уходит вправо, левая нога шагает вперёд, тело разворачивается вслед, хвост хлещет слева во всю длину —
    звено за звеном, булава последней. Касание — 0,75 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "tail_strike", "Удар хвостом", 1.4, S, events={LEAD: 0.5, "касание": 0.75})
    T = {f"t{i}" for i in range(1, 6)}
    W = of(STAND, pel=(6, -4, 24), move=(-10, 0, 30), torso=(3, 0, 12), neck=(5, 0, 4), head=(8, 0, -8), jaw=-20, brow=(2, 4), wing=both((-2, 2, 6), (0, 5, 0), (0, 0, 0), (0, -10, 0)),
           arms={"L": ((262, 1500, 846), None, (24, 8, -4)), "R": ((-236, 1440, 846), None, (24, 0, 12))}, tail=((22, 0, 20), (8, 0, 19), (2, 0, 18), (-4, 0, 15), (0, 0, 8)))
    c.key(0.34, rig.pose(**W), skip=T).key(0.41, rig.pose(**of(W, pel=(6, -4, 25))), skip=T, wave=0.4)
    B = of(STAND, pel=(10, 8, -60), move=(10, -6, 42), torso=(3, -2, 20), neck=(6, 0, 22), head=(4, 0, 22), jaw=-2, brow=(0, 6), wing=both((-8, -6, 4), (-6, -2, -8), (0, 0, 0), (5, -10, -12)), wingR=both((-6, -12, -4), (-6, -2, -8), (0, 0, 0), (5, -12, -12)),
           arms={"L": ((270, 1424, 826), (1, 0.6, 0.1), (40, 16, -40)), "R": ((-268, 1500, 820), (-1, 0.6, 0.2), (30, -8, -30))}, tail=((12, 0, -22), (5, 0, -16), (1, 0, -12), (0, 0, -8), (0, 0, -6)))
    c.key(0.73, rig.pose(**B), skip=T, wave=0.3).key(0.9, rig.pose(**of(B, pel=(11, 8, -66), jaw=-8)), skip=T, wave=0.2)
    v, e = rig.pose(**B), rig.pose(**of(B, tail=((14, 0, -26), (6, 0, -25), (0, 0, -24), (-2, 0, -20), (0, 0, -14))))
    w = rig.pose(**of(W, tail=((23, 0, 21), (8, 0, 20), (2, 0, 19), (-2, 0, 16), (0, 0, 9))))
    for i in range(1, 6):  # волна по звеньям
        ch, d = f"t{i}", 0.02 * (i - 1)
        c.key(0.34 + d, {ch: rig.pose(**W)[ch]}, wave=0.0).key(0.43 + d, {ch: w[ch]}, wave=0.0).key(0.7 + d, {ch: v[ch]}, wave=0.0).key(0.88 + d, {ch: e[ch]}, wave=0.0)
    c.key(1.16, rig.pose(**of(STAND, pel=(6, 0, -8), move=(0, 0, 24), torso=(0, 0, 6), neck=(6, 0, 4), head=(9, 0, 4), jaw=-16, tail=((6, 0, -2), (2, 0, 2), (-2, 0, 2), (-4, 0, 0), (-2, 0, 0)))), wave=0.4)
    c.step("L", 0.16, 0.48, (138, 1520), -30, 2.4).step("R", 0.49, 0.67, (-100, 1742), -48, 0.7, roll=8, land=-3, fold=4)
    c.step("L", 0.83, 1.17, (112, 1682), 12, 1.9, roll=16).step("R", 1.17, 1.37, (-108, 1730), -12, 0.8, roll=8, land=-3, fold=4)
    c.stiff, c.free = 2.3, 0.6
    return c


def volley(rig):
    """Залп: вдох грудью — огонь поднимается от трещин по горлу в пасть, прицел до 1,45 с, выдох в 1,95 с. Самих снарядов нет."""
    S = rig.pose(**STAND)
    c = Clip(rig, "magic_volley", "Залп", 3.0, S, events={"прицел закреплён": 1.45, "выстрел": 1.95})
    back = {"L": ((272, 1540, 838), (1, 0.6, 0.2), (20, 10, 0)), "R": ((-268, 1556, 842), (-1, 0.6, 0.2), (20, -10, 0))}
    c.key(0.3, rig.pose(**of(STAND, pel=(8, 0, 1), move=(0, -4, 30), torso=(6, 0, 1), neck=(10, 0, 0), head=(6, 0, 0), jaw=-10)))
    A = of(STAND, pel=(-3, 0, 0), move=(0, 8, 14), torso=(-6, 0, 0), neck=(-6, 0, 0), head=(16, 0, 0), jaw=-23, brow=(3, 4), arms=back, wing=both((2, 2, -5), (1, 4, -8), (0, 0, 0), (5, -8, -8)), tail=((12, 0, 12), (2, 0, 16), (-3, 0, 16), (-6, 0, 12), (0, 0, 4)), lift=0.5)
    c.key(0.95, rig.pose(**A), wave=1.4).key(1.5, rig.pose(**of(A, pel=(-7, 0, 0), move=(0, 16, 6), torso=(-12, 0, 0), neck=(-12, 0, 0), head=(29, 0, 0), wing=OPEN, lift=1.2)), wave=1.0)
    c.key(1.78, rig.pose(**of(A, pel=(-9, 0, 0), move=(0, 22, 16), torso=(-14, 0, 0), neck=(-14, 0, 0), head=(34, 0, 0), lift=1.6, wing=both((3, -10, -14), (4, 1, -20), (0, 0, 0), (13, -13, -15)))), skip=("jaw",))
    F = of(STAND, pel=(13, 0, 0), move=(0, -28, 34), torso=(11, 0, 0), neck=(0, 0, 0), head=(-14, 0, 0), jaw=16, brow=(0, 6), wing=FLARE, tail=((-14, 0, 8), (-6, 0, 10), (0, 0, 12), (4, 0, 10), (4, 0, 4)),
           arms={"L": ((288, 1600, 832), (1, 0.6, 0.3), (8, 18, 0)), "R": ((-284, 1612, 836), (-1, 0.6, 0.3), (8, -18, 0))})
    c.key(1.95, rig.pose(**F), skip=("jaw",), wave=0.3).key(2.2, rig.pose(**of(F, pel=(10, 0, 0), move=(0, -20, 34), torso=(9, 0, 0))), skip=("jaw",), wave=0.3).key(2.42, rig.pose(**of(F, pel=(11, 0, 0), move=(0, -20, 32), head=(-12, 0, 0))), skip=("jaw",), wave=0.3)
    c.key(2.72, rig.pose(**of(STAND, pel=(6, 0, 2), move=(0, -4, 20), torso=(1, 0, 2))), skip=("jaw",))
    for t, a in ((1.25, -23), (1.5, -16), (1.78, -11), (1.94, 15), (2.4, 13), (2.62, -12)):
        c.key(t, {"jaw": [a]}, wave=0.0)
    c.add("neck", lambda t: (0, 4 * bump(t, 0.5, 1.45, 0.3) * math.sin(TAU * 0.75 * (t - 0.5)), 0)).add("head", lambda t: (0, 5 * bump(t, 0.5, 1.45, 0.3) * math.sin(TAU * 0.75 * (t - 0.58)), 0))
    c.rows["gl"] = []  # огонь: грудь → горло → пасть
    for t, g in ((0, (1, 1, 1)), (0.35, (1.1, 0.9, 0.8)), (0.95, (2.6, 1.2, 0.7)), (1.4, (2.2, 3.4, 1.5)), (1.75, (1.8, 3.6, 2.8)), (1.95, (1.6, 2.6, 3.2)), (2.35, (1.3, 1.8, 2.8)), (2.65, (1.0, 1.1, 1.3)), (3.0, (1, 1, 1))):
        c.rows["gl"].append((t, np.array(g, float)))
    c.stiff = 1.1
    return c.hit(1.97, -0.4, -2.6, wings=4.0)


# ── остальное
def walk(rig):
    """Шаг: нога выносится вперёд, тело тяжело ложится на неё, просаживается; плечи идут против таза, голова держит взгляд, хвост — в противовес."""
    P = of(STAND, pel=(8, 0, 0), move=(0, -6, 26), torso=(3, 0, 0), neck=(2, 0, 0), head=(5, 0, 0), wing=both((-4, 6, 10), (0, 6, 0), (0, 0, 0), (0, -8, 0)), tail=((-4, 0, 0), (-1, 0, 0), (-1, 0, 0), (-3, 0, 0), (-2, 0, 0)))
    A = rig.pose(**of(P, arms={"L": ((236, 1512, 872), None, (4, 0, -8)), "R": ((-234, 1396, 858), None, (30, 0, 8))}))
    B = rig.pose(**of(P, arms={"L": ((236, 1396, 858), None, (30, 0, -8)), "R": ((-234, 1512, 872), None, (4, 0, 8))}))
    c = Clip(rig, "walk", "Шаг", PERIOD, A, loop=True)
    f = lambda t, late=0.0, n=1: TAU * n * (t / PERIOD - late)  # noqa: E731
    for ch in ("haL", "haR", "hrL", "hrR", "poL", "poR"):
        c.rows[ch] = [(0.0, (A[ch] + B[ch]) / 2)]
        c.add(ch, lambda t, d=(A[ch] - B[ch]) / 2: d * math.cos(f(t, 0.09)))
    c.add("hip", lambda t: (1.9 * math.sin(f(t, 0.05)), -0.5 - 0.75 * math.cos(f(t, 0.08, 2)) - 0.16 * math.cos(f(t, 0.045, 4)), 0.4 * math.sin(f(t, 0.02, 2)) + SPEED * t))
    c.add("pel", lambda t: (1.3 * math.cos(f(t, 0.05, 2)), 3.4 * math.sin(f(t, 0.06)), -6.0 * math.cos(f(t)))).add("chest", lambda t: (1.8 * math.cos(f(t, 0.11, 2)), -3.6 * math.sin(f(t, 0.11)), 6.0 * math.cos(f(t, 0.05))))
    c.add("neck", lambda t: (-1.6 * math.cos(f(t, 0.14, 2)), -1.4 * math.sin(f(t, 0.13)), 2.0 * math.cos(f(t, 0.1)))).add("head", lambda t: (1.6 * math.cos(f(t, 0.2, 2)), -1.2 * math.sin(f(t, 0.18)), 0.8 * math.cos(f(t, 0.12))))
    c.both("sh", lambda t, s: -0.3 * math.cos(f(t, 0.14, 2))).add("jaw", lambda t: 1.6 * math.cos(f(t, 0.2, 2)))
    c.both("w1", lambda t, s: (1.8 * math.cos(f(t, 0.16, 2)), 0, 1.8 * s * math.cos(f(t, 0.16, 2)))).both("w4", lambda t, s: (0, 3.0 * s * math.cos(f(t, 0.25, 2)), 0))
    for i, k in enumerate((4, 5.5, 6.5, 7.5, 8)):
        c.add(f"t{i + 1}", lambda t, i=i, k=k: (0.3 * k * math.cos(f(t, 0.12 + 0.07 * i, 2)), -k * math.cos(f(t, 0.08 + 0.09 * i)), 0))
    c.shift = np.array([0, 0, SPEED])
    ahead = rig.at((0, 1698 - 0.5 * SPEED * DUTY * PERIOD / rig.k, 0))[2]

    def legs(v, t):
        for s, off, x, yaw in (("L", 0.0, 100, 9), ("R", 0.5, -100, -9)):
            pos, turn = [], []
            for q in t:
                n = math.floor(q / PERIOD - off + 1e-9)
                u = q / PERIOD - off - n
                spot = rig.at((x, 1500, 1018)) * (1, 1, 0) + (0, 0, ahead + SPEED * PERIOD * (n + off))
                if u < DUTY:
                    p = -9 * (1 - smooth(u / 0.08)) if u < 0.08 else 24 * smooth((u - 0.38) / (DUTY - 0.38)) ** 1.4 if u > 0.38 else 0.0
                    pos.append(rig.foot(s, spot, p, yaw))
                    turn.append((p, yaw, 0))
                else:
                    k = (u - DUTY) / (1 - DUTY)
                    a, b = rig.foot(s, spot, 24, yaw), rig.foot(s, spot + (0, 0, SPEED * PERIOD), -9, yaw)
                    pos.append(a + (b - a) * settle(k) + (0.9 * math.sin(math.pi * k) * SIGN[s], 2.7 * math.sin(math.pi * k) ** 0.95, 0))
                    turn.append((24 + (-9 - 24) * smooth(k * 1.12) + 12 * math.sin(math.pi * min(k * 1.5, 1)) * smooth(k / 0.25), yaw, 0))
            v["ft" + s], v["fr" + s] = np.array(pos), np.array(turn)

    c.feet = lambda v, t: legs(v, t)
    return breath(c, PERIOD, 0.35)


def hurt(rig):
    """Получил удар: громаду только качнуло — голова отдёрнулась, грудь отошла, взгляд сразу вернулся. Пик — 0,1 с."""
    c = Clip(rig, "hit", "Получил удар", 0.6, rig.pose(**STAND), events={"пик": 0.1})
    c.key(0.05, rig.pose(**of(STAND, pel=(-1, 3, -2), move=(4, 8, 18), torso=(-8, 4, -6), neck=(0, 0, -10), head=(-2, 9, -14), jaw=-6, lid=0.25, brow=(5, 2), glow=(1.5, 1.2, 1.2), wing=HALF)), wave=0.1)
    c.key(0.3, rig.pose(**of(STAND, pel=(5, 0, 4), move=(-1, -2, 18), torso=(0, 0, 4), jaw=-15)), wave=0.4)
    c.soft = 0.45
    return c


def victory(rig):
    """Победа: поднялся во весь рост, лапы и крылья вскинуты, обрушился лапами в землю и прорычал. Верх — 0,6 с, удар — 1,3 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "victory", "Победа", 2.2, S, events={"лапы в землю": 1.3})
    c.key(0.16, rig.pose(**of(STAND, pel=(10, 0, 1), move=(0, -2, 36), torso=(6, 0, 1), jaw=-22)))
    U = of(STAND, pel=(-13, 0, 0), move=(0, 12, 6), torso=(-11, 0, 0), neck=(4, 0, 0), head=(10, 0, 0), jaw=14, brow=(0, 6), glow=(1.8, 1.8, 1.7), wing=WIDE, tail=((20, 0, 10), (8, 0, 14), (4, 0, 14), (0, 0, 12), (0, 0, 4)),
           arms={"L": ((268, 1470, 520), (1, 0.4, 0.2), (50, 16, 0)), "R": ((-268, 1476, 528), (-1, 0.4, 0.2), (50, -16, 0))})
    c.key(0.62, rig.pose(**U)).key(1.02, rig.pose(**of(U, pel=(-15, 0, 0), move=(0, 18, 4), torso=(-13, 0, 0), jaw=11)))
    D = of(STAND, pel=(27, 0, 0), move=(0, -26, 58), torso=(17, 0, 0), neck=(-18, 0, 0), head=(-22, 0, 0), jaw=8, brow=(0, 6), glow=(1.7, 1.7, 1.8), wing=RAISED, tail=((-22, 0, 8), (-5, 0, 10), (2, 0, 10), (6, 0, 8), (4, 0, 4)), plant=1.0,
           arms={"L": ((180, 1350, 1020), (1, 0.3, -0.2), (86, 8, 4)), "R": ((-180, 1340, 1020), (-1, 0.3, -0.2), (86, -8, -4))})
    c.key(1.18, rig.pose(**of(D, pel=(8, 0, 0), move=(0, -10, 32), torso=(4, 0, 0), plant=0.0, wing=WIDE, arms={"L": ((214, 1330, 720), (1, 0.3, 0.0), (66, 6, 0)), "R": ((-214, 1326, 720), (-1, 0.3, 0.0), (66, -6, 0))})), wave=0.2)
    c.key(1.3, rig.pose(**D), wave=0.0).key(1.62, rig.pose(**of(D, pel=(26, 0, 0), move=(0, -25, 60), head=(-24, 0, 0), jaw=12)), wave=0.2)
    c.key(1.92, rig.pose(**of(STAND, pel=(10, 0, 2), move=(0, -8, 28), torso=(4, 0, 3), neck=(3, 0, -2), head=(5, 0, -2), jaw=-14, arms={"L": ((236, 1420, 868), None, (24, 0, -8)), "R": ((-230, 1440, 876), None, (20, 0, 10))})), wave=0.4)
    c.stiff = 1.15
    return c.hit(1.3, 1.3, 3.2, wings=4.0)


FLAT = {"L": ((200, 1322, 1024), (1, 0.4, 0.1), (89, 6, 8)), "R": ((-206, 1336, 1024), (-1, 0.4, 0.1), (89, -6, -8))}
SLEEP = dict(pel=(30, 0, 0), move=(0, 0, 101.5), torso=(9, 0, 0), neck=(18, 0, 6), head=(-40, 5, 8), jaw=-24, lid=0.0, brow=(4, 0), feet={"L": ((176, 1610), (0, 34)), "R": ((-176, 1610), (0, -34))}, glow=(0.6, 0.55, 0.5), plant=1.0,
             arms={"L": ((186, 1326, 1030), (1, 0.4, 0.2), (90, 6, 10)), "R": ((-182, 1332, 1030), (-1, 0.4, 0.2), (90, -6, -10))}, wing=both((-62, 45, -28), (48, 41, 35), (6, -5, -4), (5, -5, -4)), wingR=both((-14, 64, -22), (-3, 35, -17), (9, -6, -3), (11, -7, -2)),
             tail=((-19, 0, 14), (-1, 0, 39), (12, 0, 40), (21, 0, 29), (11, 0, 30)))


def defeat(rig):
    """Поражение: отшатнулся, ноги подломились, рухнул на лапы и грудь (0,95 с), тяжело дышит, с 1,62 с поднимается."""
    S = rig.pose(**STAND)
    c = Clip(rig, "defeat", "Поражение", 2.4, S, events={"упал": 0.95, "встаёт": 1.62})
    c.key(0.24, rig.pose(**of(STAND, pel=(-8, 5, -5), move=(8, 14, 20), torso=(-8, 5, -6), neck=(-6, 0, -8), head=(-8, 10, -8), jaw=8, lid=0.3, brow=(5, 0), wing=both((0, -8, -8), (2, 0, -12), (0, 0, 0), (8, -12, -12)), arms={"L": ((300, 1470, 790), (1, 0.6, 0), (50, 20, 0)), "R": ((-270, 1500, 820), (-1, 0.6, 0), (40, -16, 0))})), wave=0.5)
    c.key(0.62, rig.pose(**of(STAND, pel=(16, -3, 2), move=(0, -4, 64), torso=(10, -4, 0), neck=(8, 0, 4), head=(0, -6, 6), jaw=-4, lid=0.4, wing=both((-10, 10, 8), (0, 10, 0), (0, 0, 0), (0, -16, 0)), arms={"L": ((236, 1350, 900), None, (50, 4, 0)), "R": ((-240, 1360, 890), None, (50, -4, 0))})), wave=0.5)
    D = of(STAND, pel=(27, 0, 0), move=(0, -14, 93), torso=(10, 0, 0), neck=(4, 0, 4), head=(-14, 8, 6), jaw=-14, lid=0.3, brow=(6, -2), glow=(0.7, 0.6, 0.6), arms=FLAT, plant=1.0, wing=both((-10, 38, 4), (4, 18, 6), (0, 0, 0), (0, -8, 0)), tail=((-16, 0, 12), (2, 0, 14), (8, 0, 14), (8, 0, 12), (4, 0, 6)))
    c.key(0.95, rig.pose(**D), wave=0.1).key(1.3, rig.pose(**of(D, pel=(26, 0, 0), move=(0, -14, 92), torso=(10, 0, 0), head=(-10, 9, 7), lid=0.5)), wave=0.5).key(1.62, rig.pose(**of(D, move=(0, -15, 96), neck=(6, 0, 2), head=(-17, 5, 2), lid=0.8)), wave=0.5)
    c.key(2.02, rig.pose(**of(STAND, pel=(15, 0, 2), move=(0, -10, 48), torso=(8, 0, 2), neck=(4, 0, -1), head=(0, 0, -1), jaw=-18, wing=both((-6, 10, 8), (0, 6, 0), (0, 0, 0), (0, -14, 0)), arms={"L": ((236, 1400, 890), None, (36, 0, -4)), "R": ((-232, 1420, 896), None, (34, 0, 6))})), wave=0.5)
    c.stiff = 1.1
    return c.hit(0.95, 0.7, 2.4, wings=7.0)


def asleep(rig):
    """Засыпает: переступил, лёг грудью на лапы (0,88 с), крылья легли на бока, хвост обвил бок, глаза закрылись к 1,4 с."""
    c = Clip(rig, "fall_asleep", "Засыпает", 1.6, rig.pose(**STAND), rig.pose(**SLEEP), events={"лёг": 0.88, "глаза закрыты": 1.4})
    late = {"lid", "neck", "head", "t1", "t2", "t3", "t4", "t5", "w1", "w2", "w3", "w4"}
    c.key(0.42, rig.pose(**of(STAND, pel=(14, 0, 1), move=(0, -2, 56), torso=(6, 0, 1), neck=(4, 0, 0), head=(2, 0, 0), jaw=-20, lid=0.7, arms={"L": ((214, 1370, 872), None, (46, 0, 0)), "R": ((-210, 1384, 872), None, (46, 0, 0))}, wing=both((-12, 20, 0), (6, 16, 6), (0, 0, 0), (0, -4, 0)))))
    c.key(0.9, rig.pose(**SLEEP), skip=late, wave=0.3).key(0.9, rig.pose(**of(SLEEP, neck=(8, 0, 4), head=(-28, 3, 6), lid=0.5)), only=("neck", "head", "lid"), wave=0.3)
    c.key(1.2, rig.pose(**of(SLEEP, lid=0.4, move=(0, 0, 100.5))), only=("neck", "head", "lid", "hip"), wave=0.3).key(1.38, {"lid": [0.0]}, wave=0.0)
    v = rig.pose(**SLEEP)
    fold = {f"w{x}{s}": v[f"w{x}{s}"] for x in range(1, 5) for s in SIDES}  # крылья складываются, отойдя от спины, и только потом ложатся на бока
    c.key(0.95, {**fold, **{"w1" + s: log(about(unit(np.array([0, 0.55, 0.85])) * SIGN[s], 18) @ exp(v["w1" + s])) for s in SIDES}}, wave=0.0)
    for x in range(1, 5):
        c.key(1.12 + 0.05 * x, {f"w{x}{s}": fold[f"w{x}{s}"] for s in SIDES}, wave=0.0)
    for x in range(1, 6):
        c.key(1.0 + 0.08 * x, {f"t{x}": rig.pose(**SLEEP)[f"t{x}"]}, wave=0.0)
    c.step("L", 0.08, 0.44, (176, 1610), 34, 1.3, roll=12).step("R", 0.44, 0.82, (-176, 1610), -34, 1.1, roll=12)
    c.free, c.tight = 0.7, 1.3
    return c.hit(0.88, 0.2, 1.0, wings=3.0)


def doze(rig):
    """Сон, цикл 6,4 с: бока ходят от дыхания, крылья поднимаются вместе с ними, жар в трещинах тлеет, раз за цикл шевельнётся булава."""
    long = 6.4
    c = Clip(rig, "sleep_idle", "Сон", long, rig.pose(**SLEEP), loop=True)
    a = lambda t, late=0.0, n=2: math.sin(TAU * n * (t - late) / long)  # noqa: E731
    c.add("hip", lambda t: (0.18 * a(t, 0.4, 1), 0.19 * a(t), 0)).add("chest", lambda t: (-1.9 * a(t, 0.12), 0.7 * a(t, 0.5, 1), 0)).add("neck", lambda t: (-1.2 * a(t, 0.4), 0, 0.5 * a(t, 0.8, 1))).add("head", lambda t: (0.6 * a(t, 0.6), 0, 0.5 * a(t, 1.0, 1)))
    c.both("sh", lambda t, s: 0.35 * a(t, 0.2)).both("w1", lambda t, s: (0, -1.8 * s * a(t, 0.35), 0)).both("w4", lambda t, s: (0, -1.4 * s * a(t, 0.7), 0))
    c.add("jaw", lambda t: 1.3 + 1.3 * a(t, 0.8)).add("gl", lambda t: [0.18 * a(t, 0.1), 0.18 * a(t, 0.5), 0.2 * a(t, 0.9)])
    for i, k in enumerate((0, 0.6, 1.4, 3.0, 5.0)):
        c.add(f"t{i + 1}", lambda t, i=i, k=k: (0, k * a(t, 0.5 + 0.2 * i, 1) + 1.4 * k * bump(t % long, 3.6 + 0.08 * i, 4.6 + 0.08 * i, 0.35, 0.6), 0))
    c.free = 0.6
    return c


def wake(rig):
    """Просыпается: глаза открылись (0,3 с), поднял голову и осмотрелся, до 1,0 с лежит, встал к 1,9 с, расправил крылья и коротко рыкнул (2,15 с)."""
    c = Clip(rig, "wake", "Просыпается и встаёт", 2.4, rig.pose(**SLEEP), rig.pose(**STAND), events={"глаза открыты": 0.3, "встаёт": 1.0, "стоит": 1.9, "рыкнул": 2.15})
    c.key(0.18, {"lid": [0.0]}, wave=0.0).key(0.3, {"lid": [0.85]}, wave=0.0).key(0.42, {"lid": [0.35]}, wave=0.0).key(0.6, {"lid": [1.0]}, wave=0.0)
    up = of(SLEEP, neck=(-22, 0, 8), head=(-14, 0, 10), jaw=-20, lid=1.0, brow=(0, 3), glow=(1.0, 0.9, 0.9))
    c.key(0.62, rig.pose(**up), only=("neck", "head", "jaw", "brow", "gl"), wave=0.3).key(0.98, rig.pose(**of(up, pel=(29, 0, 0), move=(0, -4, 101), neck=(-22, 0, -6), head=(-12, 0, -8))), wave=0.3)
    c.key(1.3, rig.pose(**of(STAND, feet=SLEEP["feet"], pel=(22, 0, 0), move=(0, -10, 78), torso=(9, 0, 0), neck=(0, 0, -2), head=(-6, 0, -2), arms=SLEEP["arms"], plant=1.0, wing=both((-24, 30, 2), (10, 20, 10), (0, 0, 0), (0, -10, 0)), tail=((-8, 0, 24), (4, 0, 26), (8, 0, 26), (6, 0, 24), (4, 0, 14)))), wave=0.4)
    c.key(1.62, rig.pose(**of(STAND, pel=(9, 0, 2), move=(0, -4, 34), torso=(4, 0, 2), neck=(4, 0, -2), head=(4, 0, -2), wing=HALF, arms={"L": ((236, 1410, 880), None, (28, 0, -8)), "R": ((-230, 1430, 884), None, (24, 0, 10))})), wave=0.4)
    c.key(1.92, rig.pose(**of(STAND, pel=(-1, 0, 2), move=(0, 4, 10), torso=(-6, 0, 2), neck=(3, 0, -2), head=(6, 0, -2), jaw=-20, wing=both((3, -8, -13), (3, 2, -18), (0, 0, 0), (11, -12, -14)))), wave=0.4)
    c.key(2.14, rig.pose(**of(STAND, pel=(3, 0, 2), move=(0, -2, 14), torso=(-1, 0, 2), neck=(5, 0, -2), head=(3, 0, -2), jaw=4, brow=(0, 5), glow=(1.4, 1.5, 1.6), wing=both((2, 0, -4), (1, 3, -6), (0, 0, 0), (4, -8, -6)))), wave=0.3)
    c.step("R", 1.12, 1.46, (-108, 1730), -12, 1.4, roll=14).step("L", 1.48, 1.84, (112, 1682), 12, 1.4, roll=14)
    c.free, c.tight = 0.8, 1.15
    return c


# ── дела в стойке
def growl(rig):
    """Дело 1: пригнул голову, приоткрыл пасть и тихо, угрожающе рыкнул — в пасти разгорается огонь."""
    c = Clip(rig, "idle_growl", "Тихо рыкнул", 3.0, rig.pose(**STAND))
    P = of(STAND, pel=(7, 0, 2), move=(0, -4, 22), torso=(4, 0, 2), neck=(13, 0, -3), head=(4, 0, -4), jaw=-7, brow=(-3, 7), glow=(1.5, 1.9, 2.1), wing=both((-2, 0, 10), (0, 4, 0), (0, 0, 0), (0, -16, 0)), lift=0.5, lid=0.8)
    c.key(0.75, rig.pose(**P)).key(1.95, rig.pose(**of(P, pel=(8, 0, 1), neck=(14, 0, 1), head=(4, 0, 4), jaw=-5))).key(2.5, rig.pose(**of(STAND, jaw=-20, glow=(1.1, 1.2, 1.2))))
    on = lambda t: bump(t, 0.6, 2.2, 0.3)  # noqa: E731
    c.add("jaw", lambda t: 2.6 * on(t) * math.sin(TAU * 1.5 * t)).add("chest", lambda t: (0.9 * on(t) * math.sin(TAU * 1.0 * t), 0, 0)).add("gl", lambda t: [0.3 * on(t) * math.sin(TAU * 1.5 * (t - q)) for q in (0.0, 0.1, 0.2)])
    return breath(c.blink(2.55), 3.0, 0.6)


def spread(rig):
    """Дело 2: сжался, расправил крылья во всю ширь — от плеча к кончикам, потянулся грудью и сложил обратно."""
    c = Clip(rig, "idle_wings", "Расправил и сложил крылья", 3.4, rig.pose(**STAND))
    c.key(0.45, rig.pose(**of(STAND, pel=(6, 0, 2), move=(0, 0, 22), torso=(3, 0, 2), wing=both((4, 12, 12), (0, 12, 0), (0, 0, 0), (0, 8, 0)), lid=0.6)))
    P = of(STAND, pel=(-3, 0, 1), move=(0, 6, 8), torso=(-7, 0, 1), neck=(8, 0, -1), head=(8, 0, -1), jaw=-22, wing=OPEN, lift=0.8, glow=(1.3, 1.2, 1.0),
           arms={"L": ((262, 1480, 852), None, (18, 8, -8)), "R": ((-256, 1500, 862), None, (14, -8, 10))})
    c.key(1.05, rig.pose(**P), wave=1.6).key(1.7, rig.pose(**of(P, pel=(-5, 0, 0), move=(0, 8, 4), torso=(-9, 0, -2), wing=WIDE, lift=1.2)), wave=1.5)
    c.key(2.75, rig.pose(**of(STAND, pel=(5, 0, 3), move=(0, 0, 18), wing=both((5, 7, 9), (0, 6, 0), (0, 0, 0), (0, -3, 0)))), wave=1.3)
    return c.blink(2.7)


def scrape(rig):
    """Дело 3: склонился, вонзил когти правой лапы в землю и дважды медленно проскрёб к себе."""
    c = Clip(rig, "idle_scrape", "Поскрёб когтями землю", 3.2, rig.pose(**STAND))
    P = of(STAND, pel=(19, -4, 4), move=(-4, -20, 46), torso=(12, -6, 9), neck=(-4, 0, -9), head=(-13, 4, -14), jaw=-20, brow=(-1, 6), lid=0.72, wing=both((-6, 0, 6), (0, 2, 0), (0, 0, 0), (0, -12, -4)), tail=((-12, 0, 12), (-2, 0, 16), (0, 0, 16), (-2, 0, 14), (0, 0, 6)))
    left = ((254, 1450, 846), None, (26, 8, -8))
    arm = lambda x, col, up=44, row=984: {"L": left, "R": ((x, col, row), (-1, 0.5, 0.1), (up, 0, 4))}  # noqa: E731
    H = {"haR", "hrR", "hgR", "hqR", "hwR", "poR"}
    c.key(0.6, rig.pose(**of(P, arms=arm(-196, 1322, 62, 940))), wave=0.5).key(1.25, rig.pose(**of(P, pel=(17, -5, 7), move=(-6, -12, 44), torso=(11, -6, 13), arms=arm(-206, 1322))), skip=H).key(1.6, rig.pose(**of(P, arms=arm(-196, 1322))), skip=H)
    c.key(2.15, rig.pose(**of(P, pel=(17, -5, 7), move=(-6, -12, 44), torso=(11, -6, 13), arms=arm(-206, 1322))), skip=H)
    ground = lambda up: 1060.0 + float((rig.hull["HandR"] @ claw_of(up, 0, 4).T)[:, 1].min()) / rig.k  # noqa: E731 — строка листа, где когти касаются земли
    for t, col, off, up in ((0.72, 1306, -1, 24), (1.25, 1440, -1, 2), (1.4, 1444, 36, 4), (1.6, 1306, 40, 34), (1.7, 1302, -1, 24), (2.2, 1440, -1, 2)):  # два прохода когтями по земле: четыре борозды
        v = rig.pose(**of(P, arms=arm(-200, col, up, ground(up) - off)))
        c.key(t, {k: v[k] for k in H}, wave=0.0)
    c.key(2.7, rig.pose(**of(STAND, pel=(8, 0, 3), move=(0, -6, 26), torso=(2, 0, 4))))
    return c.blink(2.6)


def tilt(rig):
    """Дело 4: подался к игроку, наклонил голову набок и прищурился — разглядывает мелочь под ногами."""
    c = Clip(rig, "idle_tilt", "Наклонил голову и прищурился", 3.2, rig.pose(**STAND))
    P = of(STAND, pel=(9, 0, 2), move=(0, -14, 26), torso=(6, -2, 1), neck=(16, -4, 4), head=(3, -18, 8), jaw=-22, brow=(0, 3), lid=0.86, wing=both((0, 4, 8), (0, 6, 0), (0, 0, 0), (0, -6, 0)))
    c.key(0.8, rig.pose(**P)).key(1.55, rig.pose(**of(P, neck=(17, -5, 5), head=(3, -22, 9), lid=0.74))).key(2.1, rig.pose(**of(P, neck=(14, -3, 2), head=(5, -12, 4), jaw=-16, lid=0.86)))
    c.key(2.6, rig.pose(**of(STAND, pel=(4, 0, 3), lid=0.95)))
    c.add("gl", lambda t: [0, 0.2 * bump(t, 1.6, 2.4, 0.3), 0.5 * bump(t, 1.7, 2.4, 0.3)])
    return breath(c.blink(2.35), 3.2, 0.7)


MAKE = {"combat_idle": idle, "sleep_idle": doze, "idle_growl": growl, "idle_wings": spread, "idle_scrape": scrape, "idle_tilt": tilt, "walk": walk, "turn_step_left": lambda rig: spin(rig, "L"), "turn_step_right": lambda rig: spin(rig, "R"),
        "claw_swipe": claw, "bite": bite, "wing_buffet": wings, "tail_strike": tail, "magic_volley": volley, "hit": hurt, "victory": victory, "defeat": defeat, "roar": roar, "fall_asleep": asleep, "wake": wake}
LOOPS = {"combat_idle": 3, "sleep_idle": 3, "walk": 6, "turn_step_left": 5, "turn_step_right": 5}  # цикл → сколько кругов прогнать
ENDS = {"fall_asleep": ("stand", "sleep"), "wake": ("sleep", "stand")}


def turn(job):
    """Один клип 60 к/с без сведения краёв: считается отдельным процессом. job — (имя, каналы общих поз)."""
    name, common = job
    rig = Dragon()
    if common:
        plain = rig.pose
        rig.pose = lambda **q: {**plain(**q), **{k: v for k, v in common["stand" if q == STAND else "sleep"].items() if k not in FEET_CH}} if q in (STAND, SLEEP) else plain(**q)
    c = MAKE[name](rig)
    if name in LOOPS:  # длинный прогон, берётся середина: пружины вошли в круг
        n, turns = int(round(c.long * FPS)), LOOPS[name]
        js = c.frames(long=c.long * turns)
        if name == "walk":  # шаг — на месте
            js = [{k: (p - c.shift * i / FPS, m) for k, (p, m) in j.items()} for i, j in enumerate(js)]
        a = n * (turns - 2) + (int(round(START * n)) if name == "walk" else 0)
        return (*ring(rig, js, a, n), {k: v[a] for k, v in c.v.items()}, None)
    return c.frames(), None, None, c.v["gl"]



def make(only=(), workers=6):
    """Клипы (все или only): {имя: кадры 60 к/с}, описания, остатки на стыках, свечение."""
    names = [n for n in MAKE if not only or n in only]
    base = [n for n in ("combat_idle", "sleep_idle") if n in MAKE]
    jobs = list(dict.fromkeys([*base, *names]))
    with ProcessPoolExecutor(min(workers, len(jobs))) as pool:
        got = dict(zip(base, pool.map(turn, [(n, None) for n in base])))
        common = {k: got[n][2] for k, n in (("stand", "combat_idle"), ("sleep", "sleep_idle")) if n in got}
        rest = [n for n in jobs if n not in base]
        got |= dict(zip(rest, pool.map(turn, [(n, common) for n in rest])))
    rig = Dragon()
    keys = {k: got[n][0][0] for k, n in (("stand", "combat_idle"), ("sleep", "sleep_idle")) if n in got}
    full, notes, glow = {}, {}, {}
    for n in names:
        js, note = got[n][:2]
        if n not in LOOPS:
            a, b = ENDS.get(n, ("stand", "stand"))
            js, note = meet(rig, js, keys[a], keys[b], 0.12 if n == "hit" else 0.35)
        full[n], notes[n] = js, note
        g = got[n][3]
        glow[n] = [[round(float(q), 3) for q in r] for r in g] if g is not None else [[round(float(q), 3) for q in got[n][2]["gl"]]] * len(js)
    return rig, full, notes, {n: MAKE[n](rig) for n in names}, glow


# ── замеры D142 п. 14
def jerks(mats, most=9.0):
    """Кадры, где скорость поворота меняется рывком, градусы за кадр."""
    v = [np.zeros(3)] + [log(b @ a.T) for a, b in zip(mats, mats[1:])]
    return [(i, round(float(np.linalg.norm(v[i] - v[i - 1])), 1)) for i in range(2, len(v)) if np.linalg.norm(v[i] - v[i - 1]) > most]


def slides(rig, name, js):
    """Самый длинный путь стоящей стопы или кисти по земле за одну опору, стады: по самой спокойной точке подошвы. Шаг и поворот — в мире."""
    out = {}
    yaw = {"turn_step_left": RATE, "turn_step_right": -RATE}.get(name, 0.0)
    go = SPEED if name == "walk" else 0.0
    mid = np.array([0, 0, rig.at((0, AXIS, 0))[2]])
    row = [{k: (RY(yaw * i / FPS) @ (p - mid) + mid + np.array([0, 0, go * i / FPS]), RY(yaw * i / FPS) @ m) for k, (p, m) in j.items() if k[:4] in ("Foot", "Hand")} for i, j in enumerate(js)]
    for part in ("FootL", "FootR", "HandL", "HandR"):
        far = run = 0.0
        flat = rig.hull[part]
        for a, b in zip(row, row[1:]):
            pa, pb = flat @ a[part][1].T + a[part][0], flat @ b[part][1].T + b[part][0]
            touch = np.maximum(pa[:, 1], pb[:, 1]) < 0.09
            if touch.any():
                run += float(np.linalg.norm((pb - pa)[touch][:, [0, 2]], axis=1).min())
                far = max(far, run)
            else:
                run = 0.0
        out[part] = round(far, 3)
    return out


def still(js, loop):
    """Самое долгое время, когда корпус почти замер (медленнее 1,2°/с и 0,2 стада/с), секунд."""
    best = run = 0
    row = js[:-1] * 2 if loop else js
    for a, b in zip(row, row[1:]):
        w = np.linalg.norm(log(a["Torso"][1].T @ b["Torso"][1])) * FPS
        v = np.linalg.norm(b["Torso"][0] - a["Torso"][0]) * FPS
        run = run + 1 if w < 1.2 and v < 0.2 else 0
        best = max(best, run)
    return round(best / FPS, 2)


BODY = ["Torso", "Pelvis", "Neck", "Head", "Tail1"] + [n + t for n in ("Pad", "ArmUpper", "ArmLower", "Hand", "LegUpper", "LegLower", "Foot") for t in SIDES]
PAIRS = [(w + t, b) for w in ("WingFore", "WingTip", "Finger") for t in SIDES for b in [*BODY, "Tail2", "Tail3", "Tail4", "Club"]]
PAIRS += [(a, b) for a in ("Tail2", "Tail3", "Tail4", "Club") for b in BODY if (a, b) != ("Tail2", "Tail1")]
PAIRS += [(a + t, b) for a in ("ArmLower", "Hand") for t in SIDES for b in ("Torso", "Pelvis", "Neck", "Head", "Jaw", "LegUpperL", "LegUpperR", "LegLowerL", "LegLowerR", "FootL", "FootR")]
PAIRS += [("Jaw", b) for b in ("Neck", "Torso")] + [("Head", b) for b in ("Torso", "PadL", "PadR")] + [("FootL", "FootR"), ("LegLowerL", "LegLowerR"), ("HandL", "HandR")]


def cuts(solid, js, every=1, most=0.25, rest=None):
    """Входы частей друг в друга глубже most стадов сверх того, что есть в покое: {(а, б): (стады, секунда)}. Норма — 0,35 (D142 п. 16)."""
    worst = {}
    for i in range(0, len(js), every):
        j = js[i]
        for a in dict.fromkeys(a for a, _ in PAIRS):
            pts = solid.world(j, a)
            for b in [b for q, b in PAIRS if q == a]:
                d = float(solid.deep(pts, j, b).max()) - (rest or {}).get((a, b), 0.0)
                if d > max(most if rest is not None else 0.0, worst.get((a, b), (0, 0))[0]):
                    worst[a, b] = (round(d, 2), round(i / FPS, 2))
    return worst


def check(rig, name, js, note, clip):
    loop = name in LOOPS
    hits = [t for k, t in clip.events.items() if k != LEAD]
    bad = {}
    for k in rig.order:
        rows = [j[k][1] for j in js] + ([js[1][k][1], js[2][k][1]] if loop else [])
        far = [(i, v) for i, v in jerks(rows) if not k.startswith("Lid") and not any(-0.07 < i / FPS - h < 0.09 for h in hits)]
        if far:
            bad[k] = max(far, key=lambda q: q[1])
    deep = min((round(rig.low(j, k), 2), k, round(i / FPS, 2)) for i, j in enumerate(js) for k in rig.order)
    ground = {k: y for k in rig.order if (y := round(min(rig.low(j, k) for j in js), 2)) < -0.02}
    row = dict(name=name, title=clip.title, long=round((len(js) - 1) / FPS, 2), jerks=bad, slide=slides(rig, name, js), still=still(js, loop), deep=deep, ground=ground, seam=note)
    print(f"DRAGON {name:15s} {row['long']:.2f} с · рывки {bad or 'нет'} · опора {row['slide']} · замер {row['still']} с · ниже всего {deep}, под землёй {ground or 'ничего'} · стык {note}", flush=True)
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    path = args.pop(args.index("--show") + 1) if "--show" in args else None
    names = [a for a in args if not a.startswith("--")]
    rig, full, notes, clips, glow = make(names)
    rows = [check(rig, n, full[n], notes[n], clips[n]) for n in full]
    if "--cuts" in args:
        solid = Solid()
        rest = {q: v[0] for q, v in cuts(solid, [rig.body_rest()], 1).items()}
        for n, js in full.items():
            got = cuts(solid, js, rest=rest)
            rows[list(full).index(n)]["cuts"] = [[*k, *v] for k, v in got.items()]
            print(f"DRAGON {n:15s} входы:", ", ".join(f"{a} в {b} {v[0]} на {v[1]} с" for (a, b), v in sorted(got.items(), key=lambda q: -q[1][0])) or "нет", flush=True)
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"fps": FPS, "walk": SPEED, "period": PERIOD, "clips": {n: [pack(j) for j in js] for n, js in full.items()}, "glow": glow, "titles": {n: clips[n].title for n in full},
                       "events": {n: clips[n].events for n in full}, "check": rows}, f, ensure_ascii=False)
        print("DRAGON кадры", path, {n: len(js) for n, js in full.items()})


if __name__ == "__main__":
    main()
