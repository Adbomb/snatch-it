"""Движения Йети (босс 5, D142 п. 16): тяжёлая горилла — вес в плечах и кулаках, медленно раскачивается, бьёт всем телом.

Клипы — на все действия прежнего йети; смысл двух ударов, время касания и длительности — его же (Config/Boss5YetiClips): удар кулаками сверху
1,3 с (касание 0,7), ледяной хлопок ладонями 1,4 (0,75), стойка 3,6, удар по нему 0,467, победа 2,2, поражение 2,4, засыпание 1,6, сон 6,4,
пробуждение 2,4. Шаг — 1,2 с, как у гориллы: кулаки по очереди упираются в землю; скорость прежняя, 10 стадов в секунду. Новое — рык и четыре дела
в стойке. Стык клипов — по общим позам: стойка — первый кадр её цикла, сон — первый кадр сна. В игру пока ничего не пишет (этап 4).
Запуск: python scripts/bosses2/yeti_moves.py [--show кадры.json] [--cuts] [клип…] — считает клипы, печатает замеры D142 п. 14; --cuts — и входы
частей друг в друга (Solid).
Зависит от: yeti_body.py, yeti_clip.py, beast.py и fist_rig.py (только чтение).
"""

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from yeti_body import FPS, SIDES, SIGN, Solid, Yeti, log, pack, smooth  # noqa: E402
from yeti_clip import Clip, bump, meet, ring, settle  # noqa: E402

TAU = 2 * math.pi
LEAD = "начало выпада в игре (AttackAt)"
SPEED, PERIOD, DUTY = 10.0, 1.2, 0.6  # шаг: стадов в секунду (Config/Battle), цикл, доля цикла, когда стопа или кулак на земле
START = 0.27  # с какой доли цикла начинается шаг: левая стоит, правая только оторвалась
LAG = 0.1  # на какую долю цикла кулак ставится позже противоположной стопы
FEET_CH = {"ftL", "frL", "knL", "ftR", "frR", "knR"}

# ── позы (числа листа, как в scripts/blender/bosses2/yeti2_poses.py)
FEET = {"L": ((122, 1616), (0, 14)), "R": ((-118, 1690), (0, -16))}
STAND = dict(pel=(-1, 0, 1), move=(2, -6, 14), torso=(5, 0, 4), neck=(4, 0, -4), head=(4, 0, -8), jaw=-12, feet=FEET, curl=0.35,
             arms={"L": ((246, 1448, 846), None, (14, 0, -8)), "R": ((-240, 1490, 862), None, (6, 0, 10))}, skirt=(-3, 0, 0), tail=((4, 0, 6), (4, 0, 8)))
UPOUT = {"L": (1, 0.5, -0.35), "R": (-1, 0.5, -0.35)}
ROAR = dict(STAND, pel=(-3, 0, 0), move=(0, 6, 12), torso=(-11, 0, 0), neck=(-3, 0, 0), head=(-9, 0, -4), jaw=20, brow=(0, 7), curl=-0.5, glow=(1.7, 1.9, 1.6),
            arms={"L": ((322, 1404, 590), UPOUT["L"], (150, 16, 0)), "R": ((-322, 1396, 606), UPOUT["R"], (150, -16, 0))}, skirt=(-6, 0, 0), tail=((16, 0, 6), (8, 0, 6)))
SWING = dict(STAND, pel=(-11, 0, 0), move=(0, 26, 24), torso=(-14, 0, 0), neck=(8, 0, 0), head=(16, 0, 0), jaw=4, brow=(0, 5), curl=1.7, glow=(1.3, 1.2, 1.5), skirt=(-8, 0, 0), tail=((14, 0, 0), (8, 0, 0)),
             arms={"L": ((44, 1650, 430), (1, -0.5, -0.1), (200, 14, 0)), "R": ((-44, 1650, 430), (-1, -0.5, -0.1), (200, -14, 0))})
SLAM = dict(STAND, pel=(22, 0, 0), move=(0, -34, 53), torso=(21, 0, 0), neck=(-18, 0, 0), head=(-14, 0, 0), jaw=2, brow=(0, 6), curl=1.9, glow=(1.6, 1.4, 1.8), skirt=(-24, 0, 0), tail=((-6, 0, 0), (-3, 0, 0)), plant=1.0,
            arms={"L": ((52, 1318, 990), (1, 0.2, 0.1), (28, 8, 0)), "R": ((-52, 1318, 990), (-1, 0.2, 0.1), (28, -8, 0))})

FALL = dict(SLAM, pel=(2, 0, 0), move=(0, -6, 33), torso=(1, 0, 0), neck=(-7, 0, 0), head=(-8, 0, 0), plant=0.0, jaw=8,
            arms={"L": ((196, 1330, 560), (1, 0.1, 0.0), (112, 12, 4)), "R": ((-196, 1330, 560), (-1, 0.1, 0.0), (112, -12, -4))})  # кулаки летят вниз мимо морды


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
    """Дыхание: грудь поднимается, плечи за ней, шея и голова позже, трещины и пасть светлеют на выдохе."""
    w = lambda t, late=0.0: math.sin(TAU * ((t - late) / every + shift))  # noqa: E731
    c.add("hip", lambda t: (0, 0.14 * deep * w(t), 0)).add("chest", lambda t: (-1.9 * deep * w(t, 0.05), 0, 0)).add("neck", lambda t: (-1.2 * deep * w(t, 0.25), 0, 0)).add("head", lambda t: (-0.5 * deep * w(t, 0.45), 0, 0))
    c.add("jaw", lambda t: 2.0 * deep * w(t, 0.8)).add("gl", lambda t: [0.16 * deep * w(t, q) for q in (0.1, 0.7, 0.3)])
    return c.both("sh", lambda t, s: 0.34 * deep * w(t, 0.1))


# ── стойка
def idle(rig):
    """Стойка, цикл 3,6 с: тяжело переминается с ноги на ногу, плечи и кулаки качаются следом, глубоко дышит, ведёт взглядом, моргает."""
    long = 3.6
    c = Clip(rig, "combat_idle", "Стойка", long, rig.pose(**STAND), loop=True)
    a = lambda t, late=0.0, n=1: math.sin(TAU * n * (t - late) / long)  # noqa: E731
    c.add("hip", lambda t: (1.1 * a(t), -0.3 - 0.2 * a(t, 0.45, 2), 0.3 * a(t, 0.3))).add("pel", lambda t: (0.8 * a(t, 0.2, 2), 2.0 * a(t, 0.1), 2.4 * a(t, 0.05)))
    c.add("chest", lambda t: (0.8 * a(t, 0.5, 2), -3.2 * a(t, 0.28), -2.8 * a(t, 0.2)))
    look = [(0, 0), (0.5, 2), (1.2, 8), (1.9, 7), (2.7, -7), (3.2, -6), (3.6, 0)]
    c.add("neck", lambda t: (0.8 * a(t, 0.5), 0.5 * smile((t + 0.15) % long, look), -1.0 * a(t, 0.5)))
    c.add("head", lambda t: (1.2 * a(t, 0.75), smile(t % long, look), 1.8 * a(t, 0.7))).add("brow", lambda t: (1.2 * a(t, 1.0), 2.0 * a(t, 1.0)))
    c.add("haL", lambda t: (0.5 * a(t, 0.45), 0.35 * a(t, 0.5), 0.9 * a(t, 0.4))).add("haR", lambda t: (0.5 * a(t, 0.45), 0.35 * a(t, 0.7), -0.9 * a(t, 0.4)))
    c.both("hr", lambda t, s: (5 * a(t, 0.8 + 0.2 * s), 0, 3.5 * a(t, 0.7))).both("fc", lambda t, s: (7 * a(t, 1.0 + 0.4 * s), 4 * a(t, 1.1 + 0.4 * s)))
    c.add("sk", lambda t: (0, 0, 2.5 * a(t, 0.4))).add("t1", lambda t: (0, 4 * a(t, 0.4), 0)).add("t2", lambda t: (1.5 * a(t, 0.4, 2), 7 * a(t, 0.8), 0))
    c.both("er", lambda t, s: (0, 0, 6 * s * bump(t % long, 1.5 + 0.15 * s, 1.8 + 0.15 * s, 0.12, 0.25)))
    c.after.append(lambda v, t: v["lid"].__setitem__((slice(None), 0), [1 - bump(x % long, 2.02, 2.34, 0.12, 0.16) for x in t]))
    return breath(c, long)


# ── шаг
GAIT = dict(pel=20, torso=15, down=29, back=17, knee=1.6, fx=99, yaw=9, foot=1692, fist=1365, hx=197, neck=2, head=-10)  # числа шага: подобраны перебором, чтобы бёдра не входили в живот


def walk(rig):
    """Шаг гориллы: наклонился, кулаки по очереди упираются в землю, вес перекатывается через плечи; голова держит взгляд, хвост — в противовес."""
    g = GAIT
    P = of(STAND, pel=(g["pel"], 0, 0), move=(0, g["back"], g["down"]), torso=(g["torso"], 0, 0), neck=(g["neck"], 0, 0), head=(g["head"], 0, 0), jaw=-10, curl=2.1, skirt=(-16, 0, 0), tail=((10, 0, 0), (-12, 0, 0)), plant=1.0, knee=g["knee"],
           arms={"L": ((g["hx"], g["fist"], 990), (0.8, 0.9, 0.2), (4, 2, 0)), "R": ((-g["hx"], g["fist"], 990), (-0.8, 0.9, 0.2), (4, -2, 0))})
    S = rig.pose(**P)
    c = Clip(rig, "walk", "Шаг", PERIOD, S, loop=True)
    f = lambda t, late=0.0, n=1: TAU * n * (t / PERIOD - late)  # noqa: E731
    c.add("hip", lambda t: (0.75 * math.sin(f(t, 0.05)), -0.25 - 0.42 * math.cos(f(t, 0.1, 2)), 0.3 * math.sin(f(t, 0.02, 2)) + SPEED * t))
    c.add("pel", lambda t: (1.6 * math.cos(f(t, 0.05, 2)), 3.6 * math.sin(f(t, 0.06)), -6.5 * math.cos(f(t)))).add("chest", lambda t: (2.2 * math.cos(f(t, 0.14, 2)), -5.0 * math.sin(f(t, 0.16)), 7.5 * math.cos(f(t, 0.1))))
    c.add("neck", lambda t: (-1.6 * math.cos(f(t, 0.17, 2)), -1.6 * math.sin(f(t, 0.18)), 2.5 * math.cos(f(t, 0.14)))).add("head", lambda t: (1.8 * math.cos(f(t, 0.22, 2)), -1.0 * math.sin(f(t, 0.22)), 1.0 * math.cos(f(t, 0.16))))
    c.both("sh", lambda t, s: 0.45 * s * math.sin(f(t, 0.16))).add("jaw", lambda t: 2.0 * math.cos(f(t, 0.22, 2)))
    c.add("sk", lambda t: (0, 0, 4 * math.sin(f(t, 0.16)))).add("t1", lambda t: (2 * math.cos(f(t, 0.15, 2)), 0, -9 * math.sin(f(t, -0.25)))).add("t2", lambda t: (3 * math.cos(f(t, 0.22, 2)), 0, -8 * math.sin(f(t, -0.12))))
    c.shift = np.array([0, 0, SPEED])
    half = 0.5 * SPEED * DUTY * PERIOD / rig.k  # точек листа: на сколько стопа и кулак уходят вперёд и назад от середины

    def legs(v, t):
        for s, off, x, yaw in (("L", 0.0, g["fx"], g["yaw"]), ("R", 0.5, -g["fx"], -g["yaw"])):
            ahead, pos, turn = rig.at((0, g["foot"] - half, 0))[2], [], []
            for q in t:
                n = math.floor(q / PERIOD - off + 1e-9)
                u = q / PERIOD - off - n
                spot = rig.at((x, 1500, 1008)) * (1, 1, 0) + (0, 0, ahead + SPEED * PERIOD * (n + off))
                if u < DUTY:
                    p = -7 * (1 - smooth(u / 0.08)) if u < 0.08 else 26 * smooth((u - 0.36) / (DUTY - 0.36)) ** 1.4 if u > 0.36 else 0.0
                    pos.append(rig.foot(s, spot, p, yaw))
                    turn.append((p, yaw, 0))
                else:
                    k = (u - DUTY) / (1 - DUTY)
                    a, b = rig.foot(s, spot, 26, yaw), rig.foot(s, spot + (0, 0, SPEED * PERIOD), -7, yaw)
                    pos.append(a + (b - a) * settle(k) + (0.5 * math.sin(math.pi * k) * SIGN[s], 1.7 * math.sin(math.pi * k) ** 0.95, 0))
                    turn.append((26 + (-7 - 26) * smooth(k * 1.12) + 12 * math.sin(math.pi * min(k * 1.5, 1)) * smooth(k / 0.25), yaw, 0))
            v["ft" + s], v["fr" + s] = np.array(pos), np.array(turn)
        for s, off in (("R", LAG), ("L", 0.5 + LAG)):  # кулак — вместе с противоположной стопой, чуть позже
            home, q0, pos, turn = np.array(S["hg" + s]), np.array(S["hq" + s]), [], []
            ahead = rig.at((0, g["fist"] - half, 0))[2]
            for q in t:
                n = math.floor(q / PERIOD - off + 1e-9)
                u = q / PERIOD - off - n
                spot = home * (1, 1, 0) + (0, 0, ahead + SPEED * PERIOD * (n + off))
                k = max((u - DUTY) / (1 - DUTY), 0.0)
                lift = math.sin(math.pi * k)
                pos.append(spot + (0, 0, SPEED * PERIOD * settle(k)) + (0.9 * SIGN[s] * lift, 2.4 * lift ** 0.75, 0))
                turn.append(q0 + np.array([30 * math.sin(math.pi * min(k * 1.6, 1)) * smooth(k / 0.3) - 22 * bump(k, 0.45, 1.0, 0.3, 0.25), 0, 0]))
            v["hg" + s], v["hq" + s], v["hw" + s] = np.array(pos), np.array(turn), np.ones((len(t), 1))

    c.feet = lambda v, t: legs(v, t)
    return breath(c, PERIOD, 0.35)


# ── удары
def smash(rig):
    """Удар кулаками сверху: присел, сцепил кулаки над рогами, шагнул и обрушил их в землю перед собой. Касание — 0,7 с."""
    c = Clip(rig, "smash", "Удар кулаками сверху", 1.3, rig.pose(**STAND), events={LEAD: 0.45, "касание": 0.7})
    c.key(0.12, rig.pose(**of(STAND, pel=(7, 0, 1), move=(0, -4, 34), torso=(9, 0, 1), neck=(2, 0, -1), head=(4, 0, -2), jaw=-24, curl=1.2, arms={"L": ((214, 1410, 850), None, (28, -6, -8)), "R": ((-214, 1424, 856), None, (24, 6, 8))})))
    c.key(0.4, rig.pose(**SWING), wave=0.5).key(0.48, rig.pose(**of(SWING, pel=(-12, 0, 0), move=(0, 34, 26), torso=(-17, 0, 0))), wave=0.3)
    c.key(0.6, rig.pose(**FALL), wave=0.15)
    c.key(0.7, rig.pose(**SLAM), wave=0.0).key(0.84, rig.pose(**of(SLAM, move=(0, -34, 58), pel=(23, 0, 0), jaw=-8)), wave=0.1)
    c.key(1.06, rig.pose(**of(STAND, pel=(10, 0, 1), move=(0, -10, 32), torso=(10, 0, 2), neck=(-2, 0, -2), head=(-2, 0, -4), curl=0.9, arms={"L": ((214, 1400, 850), None, (30, 0, -8)), "R": ((-210, 1420, 860), None, (26, 0, 9))})), wave=0.3)
    c.step("R", 0.4, 0.68, (-126, 1596), -16, 1.1, fold=6).step("R", 0.94, 1.26, (-118, 1690), -16, 2.0, roll=16)
    c.key(0.65, {"head": [0, 0, 0], "neck": [-16, 0, 0]}, wave=0.0)  # морда чуть отстаёт от падающей груди
    c.stiff, c.free = 1.2, 0.6
    return c.hit(0.7, 1.0, 1.5)


CLAP = dict(STAND, pel=(8, 0, 0), move=(0, -22, 37), torso=(9, 0, 0), neck=(-5, 0, 0), head=(-10, 0, 0), jaw=2, brow=(0, 5), curl=-0.6, glow=(1.6, 1.5, 1.9), skirt=(-14, 0, 0), tail=((-12, 0, 0), (-6, 0, 0)), knee=0.65,
            arms={"L": ((24, 1291, 849), (0.9, 0.5, -0.04), (82, 25, -2)), "R": ((-24, 1291, 849), (-0.9, 0.5, -0.04), (82, -25, 2))})
WIDE = dict(STAND, pel=(-6, 0, 0), move=(0, 16, 22), torso=(-12, 0, 0), neck=(4, 0, 0), head=(8, 0, 0), jaw=8, brow=(0, 5), curl=-0.8, glow=(1.4, 1.4, 1.5), skirt=(-6, 0, 0), tail=((12, 0, 0), (8, 0, 0)),
            arms={"L": ((372, 1452, 640), (0.6, 1, 0.1), (96, 0, 66)), "R": ((-372, 1452, 640), (-0.6, 1, 0.1), (96, 0, -66))})


def clap(rig):
    """Ледяной хлопок: распахнул руки во всю ширь, грудь вперёд, и сомкнул ладони перед собой. Касание — 0,75 с."""
    c = Clip(rig, "ice_clap", "Ледяной хлопок", 1.4, rig.pose(**STAND), events={LEAD: 0.5, "касание": 0.75})
    c.key(0.13, rig.pose(**of(STAND, pel=(6, 0, 1), move=(0, -4, 32), torso=(8, 0, 1), neck=(2, 0, -1), head=(4, 0, -2), jaw=-22, curl=0.0, arms={"L": ((226, 1420, 840), None, (34, 0, -4)), "R": ((-226, 1434, 846), None, (30, 0, 6))})))
    c.key(0.45, rig.pose(**WIDE), wave=0.5).key(0.55, rig.pose(**of(WIDE, pel=(-7, 0, 0), move=(0, 20, 20), torso=(-14, 0, 0))), wave=0.3)
    c.key(0.67, rig.pose(**of(CLAP, pel=(2, 0, 0), move=(0, -8, 28), torso=(0, 0, 0), neck=(-2, 0, 0), head=(-4, 0, 0), jaw=8, arms={"L": ((250, 1306, 760), (1, 0.4, 0.1), (95, 0, 24)), "R": ((-250, 1306, 760), (-1, 0.4, 0.1), (95, 0, -24))})), wave=0.1)
    c.key(0.75, rig.pose(**CLAP), wave=0.0).key(0.92, rig.pose(**of(CLAP, pel=(9, 0, 0), move=(0, -24, 38), jaw=-4)), wave=0.1)
    c.key(1.13, rig.pose(**of(STAND, pel=(7, 0, 1), move=(0, -10, 28), torso=(7, 0, 2), neck=(0, 0, -2), head=(0, 0, -4), curl=0.2, arms={"L": ((222, 1392, 830), None, (46, 0, -8)), "R": ((-218, 1410, 844), None, (42, 0, 9))})), wave=0.3)
    c.stiff = 1.2
    near = {s: rig.pose(**CLAP)["ha" + s][0] for s in SIDES}
    c.after.append(lambda v, t: [np.maximum(SIGN[s] * v["ha" + s][:, 0], SIGN[s] * near[s] - 0.05, out=v["ha" + s][:, 0]) for s in SIDES] and v["haR"].__setitem__((slice(None), 0), -v["haR"][:, 0]))  # ладони упираются друг в друга
    return c.hit(0.75, 0.5, 2.0)


# ── рык, получил удар, победа, поражение
def roar(rig):
    """Рык: набрал воздух, распрямился, лапы раскинуты когтями к игроку; голова ведёт рыком, тело ходит толчками."""
    c = Clip(rig, "roar", "Рык", 3.0, rig.pose(**STAND), events={"рык": 0.85})
    c.key(0.42, rig.pose(**of(STAND, pel=(8, 0, 1), move=(0, 2, 32), torso=(12, 0, 1), neck=(10, 0, 0), head=(8, 0, 0), jaw=-34, lid=0.6, brow=(0, 5), curl=0.9, glow=(1.6, 1.0, 0.8), arms={"L": ((206, 1430, 836), None, (30, -6, -10)), "R": ((-204, 1446, 846), None, (24, 6, 10))})))
    c.key(0.92, rig.pose(**ROAR)).key(1.5, rig.pose(**of(ROAR, pel=(-4, 0, 0), torso=(-12, 0, 0), jaw=22))).key(2.15, rig.pose(**of(ROAR, jaw=18)))
    c.key(2.6, rig.pose(**of(STAND, pel=(3, 0, 2), move=(0, -4, 24), torso=(7, 0, 3), jaw=-8, glow=(1.3, 1.3, 1.2))))
    sweep = [(0.7, 0), (1.05, 8), (1.6, 6), (2.15, -9), (2.6, 0)]
    c.add("neck", lambda t: (0, 0.5 * smile(t, sweep), 0)).add("head", lambda t: (0, smile(t - 0.06, sweep), 0.3 * smile(t, sweep)))
    push = lambda t, late=0.0: bump(t, 0.95, 2.35, 0.35) * math.sin(TAU * 1.35 * (t - 0.95 - late))  # noqa: E731 — рык идёт толчками
    c.add("hip", lambda t: (0, 0.35 * push(t), 0)).add("chest", lambda t: (-2.8 * push(t, 0.06), 0.3 * smile(t - 0.05, sweep), 0)).add("neck", lambda t: (2.0 * push(t, 0.16), 0, 0)).add("head", lambda t: (-2.4 * push(t, 0.24), 0, 0))
    c.both("sh", lambda t, s: 0.7 * push(t, 0.1)).both("ha", lambda t, s: (0.8 * s * push(t, 0.2), 0.6 * push(t, 0.2), -0.5 * push(t, 0.2))).both("hr", lambda t, s: (-7 * push(t, 0.28), 0, 0)).both("fc", lambda t, s: (8 * push(t, 0.3), 4 * push(t, 0.3)))
    c.add("jaw", lambda t: 2.2 * bump(t, 0.95, 2.2, 0.3) * math.sin(TAU * 1.6 * (t - 0.9)))
    return c.hit(0.9, -0.5, -2.0)


def hurt(rig):
    """Получил удар: громаду только качнуло — голова отдёрнулась, плечо ушло назад. Пик — 0,08 с."""
    c = Clip(rig, "hit", "Получил удар", 0.4667, rig.pose(**STAND), events={"пик": 0.08})
    c.key(0.04, rig.pose(**of(STAND, pel=(-4, 2, -2), move=(4, 6, 20), torso=(-4, 3, -5), neck=(-2, 0, -9), head=(-2, 7, -13), jaw=-4, lid=0.25, brow=(5, 2), glow=(1.5, 1.2, 1.2))), wave=0.1)
    c.key(0.24, rig.pose(**of(STAND, pel=(2, 0, 2), move=(1, -8, 18), torso=(7, 0, 4), jaw=-10)), wave=0.4)
    c.soft = 0.45
    return c


FISTS = dict(STAND, pel=(2, 0, 0), move=(0, -8, 15), torso=(-3, 0, 0), neck=(-6, 0, 0), head=(-6, 0, 0), curl=1.9, skirt=(-4, 0, 0), tail=((10, 0, 4), (6, 0, 6)),
             arms={"L": ((101, 1406, 780), (1, 0.35, 0.35), (56, 20, -81)), "R": ((-101, 1406, 780), (-1, 0.35, 0.35), (56, -20, 81))})  # оба кулака на груди
HOLD = {"L": ((178, 1306, 780), (1, 0.35, 0.3), (74, 20, -50)), "R": ((-178, 1306, 780), (-1, 0.35, 0.3), (74, -20, 50))}  # кулак отведён для удара


def victory(rig):
    """Победа: вскинул кулаки к небу и взревел, потом с размаху ударил себя обоими кулаками в грудь. Верх — 0,55 с, удар в грудь — 1,42 с."""
    c = Clip(rig, "victory", "Победа", 2.2, rig.pose(**STAND), events={"кулаки в грудь": 1.42})
    c.key(0.16, rig.pose(**of(STAND, pel=(8, 0, 1), move=(0, -4, 36), torso=(9, 0, 1), jaw=-26, curl=1.2, arms={"L": ((214, 1410, 850), None, (28, -6, -8)), "R": ((-214, 1424, 856), None, (24, 6, 8))})))
    c.key(0.55, rig.pose(**TALL)).key(1.02, rig.pose(**of(TALL, pel=(-6, 0, 0), move=(0, 12, 2), torso=(-15, 0, 0), jaw=17)))
    c.key(1.24, rig.pose(**of(FISTS, pel=(-3, 0, 0), move=(0, 8, 10), torso=(-10, 0, 0), jaw=0, glow=(1.5, 1.5, 1.6), arms={"L": ((262, 1330, 640), (1, 0.4, 0.1), (90, 20, -24)), "R": ((-262, 1330, 640), (-1, 0.4, 0.1), (90, -20, 24))})), wave=0.2)
    c.key(1.42, rig.pose(**of(FISTS, jaw=6, brow=(0, 6), glow=(2.1, 1.9, 1.8))), wave=0.0).key(1.66, rig.pose(**of(FISTS, pel=(0, 0, 0), move=(0, 0, 18), torso=(-3, 0, 0), jaw=2, glow=(1.7, 1.6, 1.4))), wave=0.2)
    c.stiff = 1.15
    return c.hit(1.42, 0.5, 2.6)


def defeat(rig):
    """Поражение: отшатнулся, ноги подломились, рухнул на кулаки (0,95 с), голова повисла, трещины гаснут; тяжело дышит, с 1,62 с поднимается."""
    c = Clip(rig, "defeat", "Поражение", 2.4, rig.pose(**STAND), events={"упал": 0.95, "встаёт": 1.62})
    c.key(0.24, rig.pose(**of(STAND, pel=(-5, 4, -5), move=(8, 14, 18), torso=(-10, 5, -6), neck=(-6, 0, -8), head=(-6, 10, -8), jaw=4, lid=0.3, brow=(5, 0), curl=0.0, arms={"L": ((300, 1430, 790), (1, 0.6, 0), (50, 20, 0)), "R": ((-280, 1470, 820), (-1, 0.6, 0), (40, -16, 0))})), wave=0.5)
    c.key(0.62, rig.pose(**of(STAND, pel=(10, -3, 2), move=(0, -4, 60), torso=(14, -4, 0), neck=(6, 0, 4), head=(4, -6, 6), jaw=-10, lid=0.4, curl=1.95, knee=0.8, arms={"L": ((226, 1360, 900), None, (40, 4, 0)), "R": ((-230, 1370, 890), None, (40, -4, 0))})), wave=0.5)
    c.key(0.95, rig.pose(**DOWN), wave=0.1).key(1.3, rig.pose(**of(DOWN, move=(0, DOWN["move"][1], DOWN["move"][2] - 3), head=(4, 7, 7), lid=0.5)), wave=0.5).key(1.62, rig.pose(**of(DOWN, neck=(4, 0, 2), head=(-6, 4, 2), lid=0.8, jaw=-20)), wave=0.5)
    c.key(2.02, rig.pose(**of(STAND, pel=(8, 0, 2), move=(0, -8, 44), torso=(12, 0, 2), neck=(2, 0, -1), head=(0, 0, -1), jaw=-18, curl=1.0, knee=0.7, arms={"L": ((222, 1392, 880), None, (30, 0, -4)), "R": ((-218, 1412, 886), None, (28, 0, 6))})), wave=0.5)
    c.stiff = 1.1
    return c.hit(0.95, 0.6, 2.4)


TALL = dict(STAND, pel=(-2, 0, 0), move=(0, 9, 0), torso=(-10, 0, 0), neck=(-4, 0, 0), head=(-10, 0, 0), jaw=20, brow=(0, 7), curl=1.9, glow=(1.8, 2.0, 1.8), skirt=(-6, 0, 0), tail=((16, 0, 4), (8, 0, 4)),
            arms={"L": ((253, 1511, 366), (1, 0.2, -0.61), (176, 14, 0)), "R": ((-253, 1511, 366), (-1, 0.2, -0.61), (176, -14, 0))})  # кулаки к небу
DOWN = dict(STAND, pel=(16, 0, 0), move=(0, -11, 80), torso=(24, 0, 0), neck=(2, 0, 3), head=(8, 8, 6), jaw=-16, lid=0.3, brow=(6, -2), curl=1.9, glow=(0.6, 0.55, 0.55), plant=1.0, knee=1.2, skirt=(-26, 0, 0), tail=((-14, 0, 8), (-6, 0, 6)),
            arms={"L": ((196, 1340, 990), (1, 0.5, 0.2), (6, 4, 0)), "R": ((-196, 1340, 990), (-1, 0.5, 0.2), (6, -4, 0))})

# ── сон
SLEEP = dict(pel=(-10, 17, -4), move=(0, 12, 143), torso=(48, 13, 1), neck=(3, 3, 5), head=(-4, 15, 11), jaw=-41, lid=0.0, brow=(4, 0), feet={"L": ((175, 1525), (0, 34)), "R": ((-176, 1511), (0, -39))}, glow=(0.5, 0.35, 0.45), plant=1.0, curl=1.0, knee=(1.7, 0.1),
             beard=(-14, 0, 0), skirt=(-42, 0, 0), tail=((30, 0, 14), (16, 0, 16)), arms={"L": ((162, 1288, 1017), (1.2, 0.5, 0.2), (83, -89, -3)), "R": ((-164, 1317, 1025), (-1.1, 0.2, 0.5), (90, 91, 3))})


def asleep(rig):
    """Засыпает: переступил, осел на зад, лёг грудью на руки (0,9 с), голова легла набок, глаза закрылись к 1,4 с, трещины потускнели."""
    c = Clip(rig, "fall_asleep", "Засыпает", 1.6, rig.pose(**STAND), rig.pose(**SLEEP), events={"лёг": 0.9, "глаза закрыты": 1.4})
    late = {"lid", "neck", "head", "t1", "t2"}
    c.key(0.45, rig.pose(**of(STAND, pel=(3, 0, 1), move=(0, -4, 52), torso=(16, 0, 1), neck=(0, 0, 0), head=(0, 0, 0), jaw=-24, lid=0.7, curl=1.0, knee=(1.0, 0.4), arms={"L": ((222, 1340, 850), None, (66, -30, -10)), "R": ((-222, 1350, 850), None, (66, 30, 10))})))
    c.key(0.9, rig.pose(**SLEEP), skip=late, wave=0.3).key(0.9, rig.pose(**of(SLEEP, neck=(-14, 0, 3), head=(-18, 5, 6), lid=0.5)), only=("neck", "head", "lid"), wave=0.3)
    c.key(1.2, rig.pose(**of(SLEEP, lid=0.4)), only=("neck", "head", "lid"), wave=0.3).key(1.38, {"lid": [0.0]}, wave=0.0)
    for x in (1, 2):
        c.key(1.0 + 0.1 * x, {f"t{x}": rig.pose(**SLEEP)[f"t{x}"]}, wave=0.0)
    c.key(0.14, {"t1": [8, 2, -12], "t2": [4, 20, 12]}, wave=0.0)  # хвост в сторону от бедра, пока ноги переступают
    c.key(0.5, {"t1": [14, 0, 6], "t2": [-2, 0, 11]}, wave=0.0)  # и вверх, пока таз садится: не бьёт по земле
    c.step("L", 0.05, 0.34, SLEEP["feet"]["L"][0], 34, 1.3, roll=12).step("R", 0.32, 0.64, SLEEP["feet"]["R"][0], -39, 1.2, roll=12)
    c.free = 0.7
    return c.hit(0.9, 0.15, 1.0)


def doze(rig):
    """Сон, цикл 6,4 с: спина ходит от дыхания, голова чуть приподнимается за ней, трещины тлеют, раз за цикл шевельнётся хвост."""
    long = 6.4
    c = Clip(rig, "sleep_idle", "Сон", long, rig.pose(**SLEEP), loop=True)
    a = lambda t, late=0.0, n=2: math.sin(TAU * n * (t - late) / long)  # noqa: E731
    c.add("hip", lambda t: (0.12 * a(t, 0.4, 1), 0.16 + 0.16 * a(t), 0)).add("pel", lambda t: (0.8 * a(t, 0.05), 0, 0)).add("chest", lambda t: (-2.0 * a(t, 0.12), 0.7 * a(t, 0.5, 1), 0)).add("neck", lambda t: (-0.6 + 0.8 * a(t, 0.5), 0, 0.5 * a(t, 0.8, 1))).add("head", lambda t: (0.7 * a(t, 0.7), 0, 0.5 * a(t, 1.0, 1)))
    c.both("sh", lambda t, s: 0.4 * a(t, 0.2)).add("jaw", lambda t: 1.0 + 1.0 * a(t, 0.8)).add("gl", lambda t: [0.16 * a(t, 0.1), 0.1 * a(t, 0.5), 0.14 * a(t, 0.4)])
    for i, k in enumerate((1.6, 3.4)):
        c.add(f"t{i + 1}", lambda t, i=i, k=k: (0, k * a(t, 0.5 + 0.2 * i, 1) + 2.0 * k * bump(t % long, 3.6 + 0.1 * i, 4.6 + 0.1 * i, 0.35, 0.6), 0))
    c.free = 0.6
    return c


def wake(rig):
    """Просыпается: глаза приоткрылись (0,4 с), поднял голову и осмотрелся, до 1,0 с лежит, упёрся кулаками, встал к 1,9 с и встряхнул головой."""
    c = Clip(rig, "wake", "Просыпается и встаёт", 2.4, rig.pose(**SLEEP), rig.pose(**STAND), events={"глаза открыты": 0.6, "встаёт": 1.0, "стоит": 1.9})
    c.key(0.24, {"lid": [0.0]}, wave=0.0).key(0.38, {"lid": [0.7]}, wave=0.0).key(0.5, {"lid": [0.35]}, wave=0.0).key(0.66, {"lid": [1.0]}, wave=0.0)
    up = of(SLEEP, neck=(-12, 0, 8), head=(-14, 2, 10), jaw=-30, lid=1.0, brow=(0, 3), glow=(0.9, 0.9, 0.8))
    c.key(0.6, rig.pose(**up), only=("neck", "head", "jaw", "brow", "gl"), wave=0.3).key(0.98, rig.pose(**of(up, pel=(-8, 14, -3), move=(0, 10, 142), neck=(-13, 0, -6), head=(-13, 0, -8))), wave=0.3)
    c.key(1.32, rig.pose(**of(DOWN, feet=SLEEP["feet"], arms=SLEEP["arms"], curl=SLEEP["curl"], knee=(1.2, 0.5), pel=(8, 0, 0), move=(0, 0, 84), torso=(26, 0, 0), neck=(-8, 0, -2), head=(-8, 0, -2), lid=1.0, brow=(0, 0), glow=(1.0, 1.0, 1.0))), wave=0.4)
    c.key(1.66, rig.pose(**of(STAND, pel=(6, 0, 2), move=(0, -4, 40), torso=(10, 0, 2), neck=(2, 0, -2), head=(2, 0, -2), curl=1.0, knee=0.6, arms={"L": ((226, 1410, 880), None, (24, 0, -8)), "R": ((-222, 1430, 884), None, (20, 0, 10))})), wave=0.4)
    c.key(1.94, rig.pose(**of(STAND, pel=(-2, 0, 2), move=(0, 0, 10), torso=(0, 0, 2), neck=(4, 0, -2), head=(6, 0, -2), jaw=-20, glow=(1.3, 1.4, 1.3))), wave=0.4)
    shake = lambda t, late=0.0: bump(t, 1.74, 2.2, 0.14, 0.18) * math.sin(TAU * 2.6 * (t - 1.74 - late))  # noqa: E731 — стряхнул сон
    c.add("neck", lambda t: (0, 2.5 * shake(t), 3 * shake(t))).add("head", lambda t: (0, 5 * shake(t, 0.05), 7 * shake(t, 0.05)))
    c.step("R", 1.24, 1.55, STAND["feet"]["R"][0], -16, 1.2, roll=10, fold=8).step("L", 1.54, 1.86, STAND["feet"]["L"][0], 14, 1.4, roll=14)
    c.free = 0.8
    return c


# ── дела в стойке
def frost(rig):
    """Дело 1: глубоко вдохнул — грудь поднялась, трещины налились светом, — и выдохнул из пасти морозный пар."""
    c = Clip(rig, "idle_frost", "Выдохнул морозный пар", 3.2, rig.pose(**STAND), events={"выдох": 1.42})
    IN = of(STAND, pel=(-6, 0, 0), move=(0, 8, 4), torso=(-13, 0, 1), neck=(4, 0, -1), head=(12, 0, -2), jaw=-36, brow=(3, 0), lid=0.5, lift=1.5, glow=(1.9, 1.1, 1.5))
    OUT = of(STAND, pel=(6, 0, 1), move=(0, -12, 28), torso=(9, 0, 2), neck=(-2, 0, -2), head=(-7, 0, -2), jaw=10, brow=(-1, 6), lid=1.0, lift=-0.4, glow=(1.7, 2.6, 1.6))
    c.key(1.15, rig.pose(**IN)).key(1.5, rig.pose(**OUT)).key(2.25, rig.pose(**of(OUT, move=(0, -14, 32), torso=(11, 0, 2), neck=(-3, 0, 1), head=(-7, 0, 4), jaw=6, glow=(1.3, 2.0, 1.3)))).key(2.75, rig.pose(**of(STAND, jaw=-20, glow=(0.95, 1.0, 1.0))))
    c.add("jaw", lambda t: 1.6 * bump(t, 1.5, 2.2, 0.2) * math.sin(TAU * 2.2 * t))
    return c.blink(2.6)


BEAT = (0.78, 1.02, 1.26, 1.5, 1.74)  # удары кулаками в грудь: левый, правый, …


def beat(rig):
    """Дело 2: выпрямился и пять раз тяжело ударил себя кулаками в грудь, по очереди; грудь вздрагивает, трещины вспыхивают."""
    c = Clip(rig, "idle_chest", "Ударил себя кулаками в грудь", 3.0, rig.pose(**STAND), events={f"удар {i + 1}": t for i, t in enumerate(BEAT)})
    body = dict(neck=(-2, 0, 0), head=(-4, 0, 0), jaw=2, brow=(0, 6), glow=(1.3, 1.4, 1.3))
    UP = of(FISTS, **body)
    ARM = {q + s for q in ("ha", "hr", "hg", "hq", "hw", "po", "fc") for s in SIDES}
    c.key(0.2, rig.pose(**of(STAND, pel=(4, 0, 1), move=(0, -2, 26), torso=(7, 0, 1), curl=1.2, jaw=-20)))
    c.key(0.62, rig.pose(**of(UP, arms=HOLD))).key(1.2, rig.pose(**of(UP, pel=(-3, 0, 0), torso=(-7, 0, 0))), skip=ARM).key(1.8, rig.pose(**UP), skip=ARM)
    on, off = rig.pose(**UP), rig.pose(**of(UP, arms=HOLD))
    for q, times in (("L", BEAT[0::2]), ("R", BEAT[1::2])):
        ch = [k + q for k in ("ha", "hr", "hg", "hq", "hw", "po", "fc")]
        c.key(times[0] - 0.13, {k: off[k] for k in ch}, wave=0.0)
        for i, t in enumerate(times):
            c.key(t, {k: on[k] for k in ch}, wave=0.0).key(t + 0.05, {k: on[k] for k in ch}, wave=0.0)
            if i + 1 < len(times):
                c.key(t + 0.27, {k: off[k] for k in ch}, wave=0.0)
    c.key(2.3, rig.pose(**of(STAND, pel=(3, 0, 1), move=(0, -4, 22), torso=(6, 0, 3), curl=1.0, jaw=-14)))
    for i, t in enumerate(BEAT):
        s = 1 if i % 2 == 0 else -1
        c.add("chest", lambda x, t=t, s=s: (0, 1.5 * s * bump(x, t - 0.05, t + 0.05, 0.1, 0.12), 3.5 * s * bump(x, t - 0.05, t + 0.05, 0.1, 0.12)))
        c.add("gl", lambda x, t=t: [0.9 * bump(x, t, t + 0.03, 0.04, 0.2), 0.5 * bump(x, t, t + 0.03, 0.04, 0.2), 0.3 * bump(x, t, t + 0.03, 0.04, 0.2)])
        c.hit(t, 0.12, 0.9, 2.4, 0.12)
    return c


def shake(rig):
    """Дело 3: пригнулся и отряхнул мех — волна прошла от загривка по спине, тазу и до кончика хвоста."""
    c = Clip(rig, "idle_shake", "Отряхнул мех", 3.0, rig.pose(**STAND))
    P = of(STAND, pel=(10, 0, 0), move=(0, 0, 34), torso=(12, 0, 0), neck=(2, 0, 0), head=(2, 0, 0), jaw=-28, lid=0.2, brow=(4, 0), curl=0.1, knee=0.7, lift=0.4, skirt=(-10, 0, 0), arms={"L": ((222, 1400, 868), None, (28, 4, -8)), "R": ((-222, 1408, 872), None, (24, -4, 8))})
    c.key(0.5, rig.pose(**P)).key(1.85, rig.pose(**of(P, pel=(8, 0, 0), move=(0, 2, 30)))).key(2.4, rig.pose(**of(STAND, pel=(-2, 0, 1), move=(0, 0, 10), torso=(2, 0, 3), lift=0.4)))
    w = lambda t, late, a=0.5, b=1.65: bump(t, a + late, b + late, 0.3, 0.45) * math.sin(TAU * 2.3 * (t - a - late))  # noqa: E731
    c.add("head", lambda t: (0, 15 * w(t, 0.0), 17 * w(t, 0.0))).add("neck", lambda t: (0, 5 * w(t, 0.05), 8 * w(t, 0.05))).add("chest", lambda t: (0, 10 * w(t, 0.13), 13 * w(t, 0.13))).add("pel", lambda t: (0, 6 * w(t, 0.27), 9 * w(t, 0.27)))
    c.add("t1", lambda t: (0, 18 * w(t, 0.38), 0)).add("t2", lambda t: (0, 26 * w(t, 0.48), 0)).add("sk", lambda t: (0, 0, 8 * w(t, 0.32)))
    c.both("sh", lambda t, s: 0.8 * s * w(t, 0.12)).both("hr", lambda t, s: (0, 15 * w(t, 0.3), 14 * w(t, 0.3))).both("fc", lambda t, s: (10 * w(t, 0.34), 6 * w(t, 0.34))).both("er", lambda t, s: (0, 0, 12 * s * w(t, 0.06)))
    return c


RIBS = dict(STAND, pel=(5, -7, -3), move=(12, -11, 24), torso=(4, -9, -11), neck=(4, -2, -8), head=(4, 6, -12), jaw=-24, brow=(3, 0), lid=0.55, curl={"L": 0.35, "R": 0.5}, skirt=(-3, 0, 0), tail=((4, 0, 10), (4, 0, 12)),
            arms={"L": ((260, 1437, 851), None, (14, 0, -8)), "R": ((-189, 1510, 807), (-1, 0.28, -0.37), (33, 38, 63))})


def scratch(rig):
    """Дело 4: перекосился набок, поднял локоть и четыре раза с удовольствием проскрёб когтями бок."""
    c = Clip(rig, "idle_scratch", "Почесал бок", 3.4, rig.pose(**STAND))
    c.key(0.6, rig.pose(**RIBS)).key(1.5, rig.pose(**of(RIBS, torso=(4, -9, -9), head=(2, 9, -12), lid=0.35))).key(2.35, rig.pose(**RIBS)).key(2.85, rig.pose(**of(STAND, pel=(2, 0, 1), move=(2, -4, 18))))
    w = lambda t, late=0.0: bump(t, 0.7, 2.3, 0.25, 0.25) * math.sin(TAU * 2.2 * (t - 0.7 - late))  # noqa: E731
    c.add("haR", lambda t: (0.12 * w(t), 0.95 * w(t), 0.5 * w(t))).add("hrR", lambda t: (9 * w(t, 0.05), 0, 0)).add("fcR", lambda t: (8 * w(t, 0.08), 3 * w(t, 0.08)))
    c.add("chest", lambda t: (0, 0.9 * w(t, 0.06), 0.8 * w(t, 0.06))).add("pel", lambda t: (0, 0.5 * w(t, 0.1), 0)).add("shR", lambda t: 0.25 * w(t, 0.02)).add("jaw", lambda t: 2.0 * w(t, 0.1))
    return c


MAKE = {"combat_idle": idle, "sleep_idle": doze, "idle_frost": frost, "idle_chest": beat, "idle_shake": shake, "idle_scratch": scratch, "walk": walk, "smash": smash, "ice_clap": clap, "hit": hurt,
        "victory": victory, "defeat": defeat, "roar": roar, "fall_asleep": asleep, "wake": wake}
TUNE = {  # поправки перебора: клип → номер позы в его функции → сдвиги чисел (чтобы части не входили друг в друга)
    "smash": {
        1: {"pel": (4.8, -4.3, 0), "torso": (7.8, 0.42, -1.8), "neck": (2.1, 2.3, -2.4), "head": (5.3, 0.48, -3.1), "move": (0, 13.5, 9.0), "knee": (0.15, 0), "arms": {"L": ((28.3, -12.1, -5.2), None, (-0.34, -6.5, -0.92)), "R": ((-7.2, -1.7, -44.3), None, (-3.3, 0, 5.6))}, "tail": ((0, 0, 0), (-1.7, 0, 7.7))},
        2: {"pel": (3.6, 0, 0), "torso": (0.8, 0, 0), "neck": (-12.9, 0, 0), "move": (0, -9.9, -6.0), "knee": (-0.67, 0), "arms": {"L": ((0, -1.3, -0.01), (-0.05, 0.16, 0.77), (-2.9, -5.0, 0)), "R": ((0, -1.3, -0.01), (0.05, 0.16, 0.77), (-2.9, 5.0, 0))}, "tail": ((2.0, 0, 1.1), (0, 0, -9.9)), "skirt": (-4.8, 0, 0)},
        3: {"pel": (1.8, 0, 0), "torso": (5.8, 0, 0), "neck": (6.9, 0, 0), "head": (-0.25, 0, 0), "move": (0, -20.3, -29.9), "knee": (-0.67, 0), "arms": {"L": ((20.6, -1.3, 3.3), (-0.62, 0, 0.56), (0, -11.1, 18.2)), "R": ((-20.6, -1.3, 3.3), (0.62, 0, 0.56), (0, 11.1, -18.2))}, "tail": ((0, 0, 0), (0, 0, -3.6)), "skirt": (0.45, 0, 0)},
        4: {"pel": (-1.8, 0, 0), "torso": (9.5, 0, 0), "neck": (-4.0, 0, 0), "head": (15.3, 0, 0), "move": (0, -24.3, -6.8), "knee": (-0.1, 0), "arms": {"L": ((18.1, -5.2, 2.8), (-0.35, 0.19, -1.1), (13.0, 47.4, 2.4)), "R": ((-18.1, -5.2, 2.8), (0.35, 0.19, -1.1), (13.0, -47.4, -2.4))}, "tail": ((0, 0, -3.4), (3.4, 0, 2.8)), "skirt": (5.8, 0, 0)},
        5: {"pel": (-8.0, 0, 0), "torso": (5.9, 0, 0), "neck": (-31.9, 0, 0), "head": (8.4, 0, 0), "move": (0, -10.8, 2.1), "knee": (0.65, 0), "arms": {"L": ((-3.2, -2.8, -8.9), (-0.4, 0.64, -0.61), (-3.7, -0.53, 4.8)), "R": ((3.2, -2.8, -8.9), (0.4, 0.64, -0.61), (-3.7, 0.53, -4.8))}, "tail": ((0, 0, -0.27), (8.4, 0, -4.2)), "skirt": (-5.2, 0, 0)},
        6: {"pel": (-14.9, 0, 0), "torso": (-15.2, 0, 0), "neck": (-12.6, 0, 0), "head": (21.5, 0, 0), "move": (0, -13.9, -6.1), "knee": (-0.06, 0), "arms": {"L": ((5.0, -34.8, -16.2), (-0.13, 0.94, 0.34), (-17.2, -4.5, 17.8)), "R": ((-5.0, -34.8, -16.2), (0.13, 0.94, 0.34), (-17.2, 4.5, -17.8))}, "tail": ((8.6, 0, -2.7), (0, 0, -12.3)), "skirt": (2.7, 0, 0)},
        7: {"pel": (0.64, 7.2, 0), "torso": (-12.4, 9.2, 1.4), "neck": (-2.8, 7.1, 5.4), "head": (17.8, -3.8, 0), "move": (0, -8.7, -3.1), "knee": (-0.81, 0), "arms": {"L": ((-34.7, 5.2, 2.1), None, (6.1, 45.6, -4.4)), "R": ((-24.1, 15.0, -1.4), None, (-2.0, -5.6, 9.7))}, "tail": ((4.0, 0, 2.7), (6.3, 0, 0)), "skirt": (-6.3, 0, 0)},
    },
    "ice_clap": {
        1: {"pel": (-9.5, 0, -0.2), "torso": (3.0, 1.3, 3.2), "neck": (-6.5, 3.5, -4.6), "head": (3.5, -0.27, 1.3), "move": (0, -23.8, 7.4), "arms": {"L": ((0, -14.2, -1.8), None, (0, -3.3, 25.7)), "R": ((-5.8, -7.8, 25.5), None, (-2.3, -8.6, -1.9))}},
        2: {"pel": (13.0, 0, 0), "torso": (1.7, 0, 0), "neck": (-11.8, 0, 0), "head": (-6.9, 0, 0), "move": (0, 7.0, 0.68), "arms": {"L": ((12.5, -12.5, -1.1), (1.1, -0.2, -0.21), (11.7, 15.0, 9.6)), "R": ((-12.5, -12.5, -1.1), (-1.1, -0.2, -0.21), (11.7, -15.0, -9.6))}},
        3: {"pel": (0.78, 0, 0), "torso": (-3.8, 0, 0), "neck": (-0.87, 0, 0), "head": (-1.1, 0, 0), "arms": {"L": ((-14.0, 9.8, 17.3), (-0.42, 0.35, 0.32), (-17.0, -16.9, -4.2)), "R": ((14.0, 9.8, 17.3), (0.42, 0.35, 0.32), (-17.0, 16.9, 4.2))}, "knee": (0.14, 0)},
        4: {"pel": (6.2, 0, 0), "torso": (15.5, 0, 0), "neck": (-1.2, 0, 0), "head": (1.7, 0, 0), "move": (0, 0.62, -1.3), "knee": (0.24, 0), "arms": {"L": ((-7.0, -10.3, 17.0), (0, 0.24, -0.25), (15.8, 0.74, -30.3)), "R": ((7.0, -10.3, 17.0), (0, 0.24, -0.25), (15.8, -0.74, 30.3))}},
        5: {"pel": (-2.1, 0, 0), "torso": (-2.4, 0, 0), "neck": (0.58, 0, 0), "head": (8.8, 0, 0), "move": (0, 6.7, 5.3), "knee": (-0.24, 0), "arms": {"L": ((-8.9, 0.21, 6.0), (-0.6, 0.1, -0.16), (-7.8, -6.1, -23.9)), "R": ((8.9, 0.21, 6.0), (0.6, 0.1, -0.16), (-7.8, 6.1, 23.9))}},
        6: {"pel": (-9.7, 0, 0), "torso": (-1.1, 0, 0), "neck": (3.5, 0, 0), "head": (7.4, 0, 0), "move": (0, 0.06, -7.3), "arms": {"L": ((-19.3, -2.2, 10.1), (-0.1, -0.03, -0.31), (5.9, -15.4, 0)), "R": ((19.3, -2.2, 10.1), (0.1, -0.03, -0.31), (5.9, 15.4, 0))}},
        7: {"pel": (0, -2.5, 1.8), "torso": (-14.2, 6.6, 9.7), "neck": (-7.8, 0, 5.7), "head": (0, 0, 0.51), "move": (0, -1.1, 16.4), "knee": (-0.6, 0), "arms": {"L": ((-0.04, 11.1, -3.3), None, (-0.45, 9.0, -9.5)), "R": ((35.8, 0.23, 4.5), None, (0, 9.4, -16.1))}},
        8: {"pel": (-11.6, 0, 0), "torso": (-1.2, 0, 0), "neck": (-2.8, 0, 0), "head": (-11.0, 0, 0), "move": (0, -4.9, -0.37), "knee": (-0.34, 0), "arms": {"L": ((0.34, -20.2, 19.1), (-0.2, 0.18, 0.53), (6.7, 0, -15.2)), "R": ((-0.34, -20.2, 19.1), (0.2, 0.18, 0.53), (6.7, 0, 15.2))}},
        9: {"pel": (-1.3, 0, 0), "torso": (3.9, 0, 0), "neck": (-4.4, 0, 0), "move": (0, 0, 2.8), "arms": {"L": ((0, 4.4, -1.6), (0.03, -0.07, 0), (4.3, 0, -4.5)), "R": ((0, 4.4, -1.6), (-0.03, -0.07, 0), (4.3, 0, 4.5))}},
    },
    "fall_asleep": {
        2: {"pel": (-6.1, 12.9, -4.2), "torso": (5.7, -1.5, -10.3), "neck": (-13.1, -4.6, -1.1), "head": (9.9, 7.7, 0.43), "move": (0, -17.1, -14.9), "knee": (2.0, 0), "arms": {"L": ((-12.9, -7.6, 4.4), None, (-0.95, -23.0, -4.8)), "R": ((1.7, 0.47, -33.4), None, (-4.0, -14.3, -13.0))}, "tail": ((0, -7.7, 1.0), (0, 0, 0)), "skirt": (-0.25, 0, 0)},
        4: {"pel": (4.9, 1.3, -5.1), "torso": (8.1, 0.44, 4.9), "neck": (-8.9, 0, -4.1), "head": (26.8, -1.0, -6.4), "move": (0, 1.1, 16.6), "arms": {"L": ((1.4, 31.1, 2.0), (0.08, -0.21, -0.53), (4.0, 10.7, 0.71)), "R": ((2.8, 11.5, 20.3), (-0.33, -0.11, -0.44), (-4.0, 1.0, -10.5))}, "knee": (-0.91, 0), "tail": ((0, 0, 0), (-2.2, 0, -1.1))},
        5: {"tail": ((0.6, 0, -0.53), (0, 5.2, 0)), "neck": (0, 0, -0.41)},
    },
    "wake": {
        2: {"torso": (0, -1.2, 0), "neck": (7.5, -8.6, 8.9), "head": (8.6, 0.9, -3.4), "move": (0, -7.5, 3.8), "knee": (0.16, 0), "arms": {"L": ((0, 12.4, 2.7), (-0.18, 0.2, 0), (-8.8, -21.2, 0)), "R": ((-27.9, 32.3, -33.3), (-1.0, -0.22, 0.11), (8.3, 10.6, -39.8))}, "tail": ((0, 0, 2.3), (-7.8, -1.9, 0)), "skirt": (-6.4, 0, 0)},
        3: {"torso": (-2.0, 3.7, 9.1), "neck": (4.5, -0.34, -3.1), "head": (7.5, 0, 3.5), "move": (0, 4.9, -8.0), "knee": (0.67, 0), "arms": {"L": ((0.42, -1.2, -15.9), (-0.07, 0, 0), (-12.9, -12.1, 15.8)), "R": ((0, 0, 0.93), (0, -0.75, 0), (-6.6, 0, 51.0))}, "tail": ((0, 2.6, 0), (1.7, -2.3, 0)), "skirt": (-4.5, 0, 0)},
        4: {"pel": (0, 0, 0.54), "torso": (-3.2, -6.0, 0), "neck": (-0.48, 0, -6.5), "head": (0, 0, 0.56), "move": (0, -35.3, -30.8), "knee": (0.55, 0), "arms": {"L": ((26.6, 0, 0), (-0.15, -0.6, -0.45), (18.3, 11.1, 9.4)), "R": ((-2.1, 14.5, 0), (-0.59, -0.36, -0.34), (-2.9, 2.7, 21.8))}},
        5: {"pel": (-6.7, 0, -16.9), "torso": (-0.88, -9.0, 9.0), "neck": (-1.4, -5.9, -1.8), "head": (8.0, -2.2, -0.69), "move": (0, 15.6, 0), "knee": (-0.49, 0), "arms": {"L": ((-9.0, -20.2, 8.2), None, (29.0, 0, -9.7)), "R": ((0.92, 6.2, -8.2), None, (0, 0.08, -2.5))}, "tail": ((-0.32, 0, -12.0), (0, 0, 0)), "skirt": (-15.3, 0, 0)},
        6: {"pel": (-4.7, -0.52, -0.28), "torso": (0, -0.84, 0.13), "neck": (2.2, 0, 3.3), "head": (0, 4.2, -2.3), "move": (0, 0, 4.3), "knee": (-1.2, 0), "arms": {"L": ((20.0, 12.2, 12.3), None, (0, -7.8, -4.4)), "R": ((0, -17.0, 0), None, (-0.65, 13.0, 7.2))}, "tail": ((0, 0, -8.6), (0, -2.4, 2.1))},
    },
    "defeat": {
        1: {"torso": (9.5, -5.2, 0)},
        2: {"pel": (0, -2.0, 0), "torso": (0, 0, 0.54), "arms": {"L": ((0, -9.5, 0), None, None), "R": ((0, 0, -15.8), None, None)}},
        3: {"pel": (0, -2.1, 0), "torso": (0.03, -3.2, 0), "move": (0, -17.9, 0)},
        4: {"pel": (0, -2.0, 0), "torso": (3.2, 0, 0)},
        5: {"head": (-0.6, 0, 0), "move": (0, 0, -2.4), "arms": {"L": ((0, 0, 3.9), (0, -0.52, 0), None), "R": (None, None, (0, 0, 5.2))}},
        6: {"pel": (0, -2.3, 0), "head": (1.2, 0, 0), "arms": {"L": ((-2.2, 0, -8.1), None, (0, -4.2, 0)), "R": (None, None, (-0.23, 8.0, 0))}},
    },
    "roar": {
        1: {"move": (0, -7.4, 0), "arms": {"L": ((0, 0, -3.0), None, None), "R": (None, None, None)}},
        2: {"neck": (8.1, 0, 0), "move": (0, 0, 3.1), "arms": {"L": (None, None, None), "R": ((0, 0, 11.1), None, None)}},
        3: {"torso": (0, 0, -3.0), "head": (8.4, 0, 0), "arms": {"L": ((0, 0, 3.3), None, None), "R": ((0.55, 0, 0), None, None)}},
        4: {"neck": (0, 5.0, 0), "head": (6.8, 0, 5.1), "arms": {"L": (None, None, (0, 0, 4.1)), "R": (None, None, None)}},
        5: {"arms": {"L": (None, None, (0, -2.6, 0)), "R": ((0, -14.9, 0), None, None)}},
    },
    "idle_shake": {
        1: {"pel": (1.1, 0, 0), "torso": (4.6, 0, 0), "move": (0, 0, -14.0), "arms": {"L": (None, None, None), "R": ((0, 6.5, 0), None, (-5.0, -6.6, 0))}},
        2: {"pel": (0, 0, 2.9), "torso": (6.5, 0, 0), "neck": (1.1, 0, 0), "arms": {"L": (None, None, None), "R": ((0, -7.3, 0), None, None)}},
        3: {"move": (0, 3.7, 0), "arms": {"L": (None, None, (0, 0, -0.86)), "R": (None, None, (0, -15.4, -18.3))}},
    },
    "idle_scratch": {
        1: {"neck": (0, -5.0, 0), "head": (0, 0, 9.0), "arms": {"L": ((-5.5, 0, 0), None, (0, 7.1, 0)), "R": (None, (0, 0, -0.61), None)}},
        2: {"pel": (0, 0, -5.1), "move": (0, 1.8, 0), "arms": {"L": (None, None, (0, 0, 9.9)), "R": ((-19.2, 0, 0), None, None)}},
        3: {"head": (0, 0, 0.71), "arms": {"L": (None, None, (0, 0, 14.2)), "R": (None, None, None)}},
        4: {"neck": (0, 3.0, -0.3), "head": (0, 5.3, 0), "arms": {"L": ((0, 0, 9.3), None, None), "R": (None, None, None)}},
    },
    "walk": {
        0: {"neck": (1.1, 0, 0.82), "head": (1.5, 0, 0), "torso": (3.4, 0, 0), "tail": ((0, -2.9, 0), (-3.7, 0, 0)), "skirt": (-0.45, 0, 0)},
    },
}
LOOPS = {"combat_idle": 3, "sleep_idle": 3, "walk": 7}  # цикл → сколько кругов прогнать
ENDS = {"fall_asleep": ("stand", "sleep"), "wake": ("sleep", "stand")}


def add(a, b):
    """Сложить числа позы с поправкой того же вида (None — без поправки)."""
    if b is None or a is None:
        return a
    if isinstance(b, dict):
        return {k: add(v, b.get(k)) for k, v in a.items()}
    if isinstance(b, (tuple, list)):
        return tuple(add(p, q) for p, q in zip(a, b))
    return a + b


def build(rig, name):
    """Клип name с поправками перебора TUNE: номер вызова rig.pose в функции клипа → сдвиги чисел позы."""
    plain, count = rig.pose, [-1]

    def pose(**q):
        count[0] += 1
        more = TUNE.get(name, {}).get(count[0])
        return plain(**({**q, **{k: add(q[k] if k != "knee" else span(q.get("knee", 0.35)), v) for k, v in more.items()}} if more else q))

    rig.pose = pose
    try:
        return MAKE[name](rig)
    finally:
        rig.pose = plain


def span(knee):
    return knee if isinstance(knee, tuple) else (knee, 0.1)


def turn(job):
    """Один клип 60 к/с без сведения краёв: считается отдельным процессом. job — (имя, каналы общих поз)."""
    name, common = job
    rig = Yeti()
    if common:
        plain = rig.pose
        rig.pose = lambda **q: {**plain(**q), **{k: v for k, v in common["stand" if q == STAND else "sleep"].items() if k not in FEET_CH}} if q in (STAND, SLEEP) else plain(**q)
    c = build(rig, name)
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
    rig = Yeti()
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


GROUND_PARTS = ("FootL", "FootR", "HandL", "HandR", "FingersL", "FingersR", "ThumbL", "ThumbR")


def slides(rig, name, js):
    """Самый длинный путь стоящей стопы или кулака по земле за одну опору, стады: по самой спокойной точке подошвы. Шаг — в мире."""
    out = {}
    go = SPEED if name == "walk" else 0.0
    for part in GROUND_PARTS:
        far = run = 0.0
        flat = rig.hull[part]
        for i, (a, b) in enumerate(zip(js, js[1:])):
            pa, pb = flat @ a[part][1].T + a[part][0], flat @ b[part][1].T + b[part][0] + np.array([0, 0, go / FPS])
            touch = np.maximum(pa[:, 1], pb[:, 1]) < 0.09
            if touch.any():
                run += float(np.linalg.norm((pb - pa)[touch][:, [0, 2]], axis=1).min())
                far = max(far, run)
            else:
                run = 0.0
        if far:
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


PAIRS = [(a + t, b) for a in ("ArmLower", "Hand", "Fingers", "Thumb") for t in SIDES for b in ("Torso", "Pelvis", "Neck", "Head", "Jaw", "Beard", "LegUpperL", "LegUpperR", "LegLowerL", "LegLowerR", "FootL", "FootR")]
PAIRS += [(a + "L", b + "R") for a in ("ArmLower", "Hand", "Fingers", "Thumb") for b in ("ArmLower", "Hand", "Fingers", "Thumb")] + [(a + t, "ArmUpper" + q) for a in ("Hand", "Fingers") for t in SIDES for q in SIDES]
PAIRS += [("Torso", a + t) for a in ("LegUpper", "LegLower", "Foot") for t in SIDES] + [("LegUpperL", "LegUpperR"), ("LegLowerL", "LegLowerR"), ("FootL", "FootR"), ("LegLowerL", "LegUpperR"), ("LegLowerR", "LegUpperL")]
PAIRS += [("ArmUpper" + t, b) for t in SIDES for b in ("Head", "Jaw", "LegUpper" + t)] + [("Jaw", "Torso"), ("Head", "Torso"), ("Beard", "Torso")] + [("Head", a + t) for a in ("ArmLower", "Hand") for t in SIDES]
PAIRS += [("SkirtF", "LegUpper" + t) for t in SIDES] + [(a, b) for a in ("TailA", "TailB") for b in ("Torso", "LegUpperL", "LegUpperR", "LegLowerL", "LegLowerR", "FootL", "FootR")]


def cuts(solid, js, every=2, most=0.35, rest=None):
    """Входы частей друг в друга глубже most стадов сверх того, что есть в покое: {(а, б): (стады, секунда)}."""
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
    row = dict(name=name, title=clip.title, long=round((len(js) - 1) / FPS, 2), jerks=bad, slide=slides(rig, name, js), still=still(js, loop), deep=deep, seam=note)
    print(f"YETI {name:15s} {row['long']:.2f} с · рывки {bad or 'нет'} · опора {row['slide']} · замер {row['still']} с · ниже всего {deep} · стык {note}", flush=True)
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
            print(f"YETI {n:15s} входы:", ", ".join(f"{a} в {b} {v[0]} на {v[1]} с" for (a, b), v in sorted(got.items(), key=lambda q: -q[1][0])) or "нет", flush=True)
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"fps": FPS, "walk": SPEED, "period": PERIOD, "clips": {n: [pack(j) for j in js] for n, js in full.items()}, "glow": glow, "titles": {n: clips[n].title for n in full},
                       "events": {n: clips[n].events for n in full}, "check": rows}, f, ensure_ascii=False)
        print("YETI кадры", path, {n: len(js) for n, js in full.items()})


if __name__ == "__main__":
    main()
