"""Движения Барахольщика (босс 2, D142 п. 14): тяжёлый, ворчливый, хитрый; рюкзак тянет его назад и в стороны.

Клипы: сон, пробуждение, стойка, шаг, удар крюком (bite — прямой удар), удар железной рукой о землю (swipe), получил удар, победа, поражение,
рык, засыпание и четыре дела в стойке: подкинул рюкзак, хитро огляделся, стукнул крюком по железной руке, тяжело вздохнул. Смысл ударов и время
касания — как у прежнего Барахольщика: касание через 0,2 с после AttackAt, между выпадами 1,4 с (Config/Battle, Shared/BossAnim).
Стык клипов — по общим позам: стойка — первый кадр её цикла, сон — первый кадр сна. В игру пока ничего не пишет (этап 4).
Запуск: python scripts/bosses2/brute_moves.py [--show кадры.json] [клип…] — считает клипы, печатает замеры D142 п. 14.
Зависит от: brute_body.py, brute_clip.py, beast.py и fist_rig.py (только чтение).
"""

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brute_body import FPS, HUNG, SIDES, Brute, exp, log, pack, rot, smooth  # noqa: E402
from brute_clip import Clip, bump, meet, ring, settle  # noqa: E402

TAU = 2 * math.pi
LEAD = "начало выпада в игре (AttackAt)"
SPEED = 10.0  # стадов в секунду — Config/Battle.Bosses[2].Speed
PERIOD = 64 / FPS  # цикл шага, с: у пса 0,74 — Барахольщик тяжелее
DUTY = 0.6  # доля цикла, когда стопа на земле
OL, OR = (1.0, 0.0, -0.5), (-1.0, 0.0, -0.5)  # локти — наружу и назад
FL, FR = (112, 1590, 1142), (-108, 1636, 1142)  # где стоят стопы в стойке (щиколотка)

# ── позы (числа листа, как в scripts/blender/bosses2/brute2_poses.py)
STAND = dict(torso=(5, 0, 5), move=(4, 0, 12), pel=(-4, 0, -4), neck=(2, 0, 0), head=(-3, 0, -6), fing=0.14, brow=(5, 0), L=(FL, (0, 0, 10)), R=(FR, (0, 0, -12)),
             aL=((250, 1540, 906), OL, (-14, 0, -46)), aR=((-256, 1540, 918), OR, (-8, 0, -6)))
SLEEP = dict(torso=(-38, 3, 5), move=(0, 66, 177), pel=(22, 0, 0), neck=(15, 0, 0), head=(19, 12, 9), jaw=1, lid=0, brow=(-5, 5), fing=0.1,
             L=((128, 1360, 1102), (-44, 0, 24), (0.5, 1.0, 0.4)), R=((-136, 1388, 1126), (-16, 0, -22), (-0.4, 1.0, 0.5)),
             aL=((212, 1494, 998), OL, (-36, 0, -58)), aR=((-272, 1560, 1112), OR, (-66, 0, -14)))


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


def breath(c, every=3.0, deep=1.0, shift=0.0):
    """Дыхание: плечи и грудь поднимаются, рюкзак вместе с ними, голова чуть отстаёт."""
    w = lambda t, late=0.0: math.sin(TAU * ((t - late) / every + shift))
    c.add("chest", lambda t: (-1.7 * deep * w(t), 0, 0)).add("head", lambda t: (-1.2 * deep * w(t, 0.2), 0, 0)).add("hip", lambda t: (0, 0.05 * deep * w(t), 0))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.09 * deep * w(t, 0.06)).add("ha" + s, lambda t: (0, 0.05 * deep * w(t, 0.14), 0))
    return c


# ── стойка
def idle(rig):
    """Стойка, цикл 6 с: дышит, переваливается с ноги на ногу, косится по сторонам, ворчит, железные пальцы шевелятся."""
    long, S = 6.0, rig.pose(**STAND)
    c = Clip(rig, "combat_idle", "Стойка", long, S, loop=True)
    a = lambda t, late=0.0, n=1: math.sin(TAU * n * (t - late) / long)
    c.add("hip", lambda t: (0.85 * a(t), -0.14 - 0.13 * a(t, 0.75, 2), 0.16 * a(t, 0.4, 2))).add("pel", lambda t: (1.5 * a(t, 0.3, 2), 2.0 * a(t, 0.2), 3.2 * a(t)))
    c.add("chest", lambda t: (1.6 * a(t, 0.9, 2), 7.0 * a(t, 0.35), -5.4 * a(t, 0.25)))
    look = [(0, 0), (0.7, 3), (1.35, 23), (2.35, 25), (3.0, -4), (3.55, -22), (4.75, -24), (5.45, -3), (6.0, 0)]
    c.add("head", lambda t: (2.2 * a(t, 0.5, 2) - 1.5, smile(t % long, look) + 2.0 * a(t, 0.4, 2), 3.6 * a(t, 1.1)))
    c.add("jaw", lambda t: 2.2 + 2.2 * a(t, 0.6, 2) + 3.0 * bump(t % long, 2.6, 3.4, 0.25)).add("brow", lambda t: (3 * a(t, 1.2), -3 * a(t, 1.2)))
    c.add("fing", lambda t: 0.09 + 0.1 * a(t, 0.4, 2) + 0.1 * bump(t % long, 4.0, 4.8, 0.3))
    c.add("haL", lambda t: (0.16 * a(t, 0.8), 0.14 * a(t, 0.5, 2), 0.42 * a(t, 0.7))).add("haR", lambda t: (0.18 * a(t, 0.7), 0.14 * a(t, 0.6, 2), -0.5 * a(t, 0.65)))
    c.add("hrL", lambda t: (3 * a(t, 1.0, 2), 0, 3 * a(t, 0.9))).add("hrR", lambda t: (4 * a(t, 0.9, 2), 0, -3 * a(t, 0.8)))
    c.after.append(lambda v, t: v["lid"].__setitem__((slice(None), 0), [1 - max(bump(x % long, 1.2, 1.4, 0.08, 0.1), bump(x % long, 3.3, 3.5, 0.08, 0.1), 0.35 * bump(x % long, 4.0, 4.9, 0.2)) for x in t]))
    return breath(c)


# ── шаг
def walk(rig):
    """Шаг вразвалку: тело переваливается на опорную ногу, просаживается при каждой постановке, рюкзак тянет назад и вбок."""
    A = rig.pose(**of(STAND, torso=(11, 0, 0), move=(0, -26, 34), pel=(-5, 0, 0), neck=(-3, 0, 0), head=(-5, 0, 0), aL=((262, 1610, 880), OL, (-22, 0, -36)), aR=((-262, 1440, 858), OR, (-30, 0, 6)), fing=0.2))
    B = rig.pose(**of(STAND, torso=(11, 0, 0), move=(0, -26, 34), pel=(-5, 0, 0), neck=(-3, 0, 0), head=(-5, 0, 0), aL=((258, 1450, 872), OL, (-24, 0, -40)), aR=((-262, 1630, 884), OR, (-2, 0, -10)), fing=0.12))
    c = Clip(rig, "walk", "Шаг вразвалку", PERIOD, A, loop=True)
    f = lambda t, late=0.0, n=1: TAU * n * (t / PERIOD - late)
    for ch in ("haL", "haR", "hrL", "hrR", "poL", "poR"):
        c.rows[ch] = [(0.0, (A[ch] + B[ch]) / 2)]
        c.add(ch, lambda t, d=(A[ch] - B[ch]) / 2: d * math.cos(f(t, 0.05)))
    c.add("hip", lambda t: (0.72 * math.sin(f(t, 0.05)), -0.28 - 0.3 * math.cos(f(t, 0.09, 2)) - 0.07 * math.cos(f(t, 0.05, 4)), 0.16 * math.sin(f(t, 0.02, 2)) + SPEED * t))
    c.add("pel", lambda t: (1.5 * math.cos(f(t, 0.05, 2)), -8.0 * math.cos(f(t)), 4.2 * math.sin(f(t, 0.06))))
    c.add("chest", lambda t: (3.2 * math.cos(f(t, 0.12, 2)), 8.5 * math.cos(f(t, 0.05)), -6.6 * math.sin(f(t, 0.11))))
    c.add("head", lambda t: (2.6 * math.cos(f(t, 0.19, 2)), 3.0 * math.cos(f(t, 0.12)), -2.6 * math.sin(f(t, 0.17))))
    c.add("jaw", lambda t: 4 + 3.5 * math.cos(f(t, 0.2, 2))).add("fing", lambda t: 0.06 * math.cos(f(t, 0.15)))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.13 * math.cos(f(t, 0.16, 2)) * -1)
    c.shift = np.array([0, 0, SPEED])
    ahead, back = rig.at((0, 1452, 1142))[2], None
    back = ahead - SPEED * DUTY * PERIOD

    def legs(v, t):
        for s, off, x, yaw in (("L", 0.0, 104, 7), ("R", 0.5, -104, -8)):
            pos, turn = [], []
            for q in t:
                n = math.floor(q / PERIOD - off + 1e-9)
                u = q / PERIOD - off - n
                spot = rig.at((x, 1560, 1142)) * (1, 1, 0) + (0, 0, ahead + SPEED * PERIOD * (n + off))
                if u < DUTY:
                    p = -15 * (1 - smooth(u / 0.09)) if u < 0.09 else 27 * smooth((u - 0.36) / (DUTY - 0.36)) ** 1.3 if u > 0.36 else 0.0
                    pos.append(rig.foot(s, spot, p, yaw))
                    turn.append((p, yaw, 0))
                else:
                    k = (u - DUTY) / (1 - DUTY)
                    a, b = rig.foot(s, spot, 27, yaw), rig.foot(s, spot + (0, 0, SPEED * PERIOD), -15, yaw)
                    e = settle(k)
                    out = 0.28 * math.sin(math.pi * k) * (1 if s == "L" else -1)
                    pos.append(a + (b - a) * e + (out, 0.62 * math.sin(math.pi * k) ** 0.95, 0))
                    turn.append((27 + (-15 - 27) * smooth(k * 1.15) + 9 * math.sin(math.pi * min(k * 1.6, 1)) * smooth(k / 0.25), yaw, 0))
            v["ft" + s], v["fr" + s] = np.array(pos), np.array(turn)
    feet = c.feet

    def go(v, t):
        feet(v, t)
        legs(v, t)
    c.feet = go
    return breath(c, PERIOD, 0.4)


# ── удары
def strike(rig):
    """Удар крюком: назад через плечо, крюк летит сверху вперёд, тело уходит за ним, рюкзак догоняет. Касание — 0,75 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "hook", "Удар крюком", 1.4, S, events={LEAD: 0.55, "крюк впереди": 0.75}, wave=1.0)
    c.key(0.15, rig.pose(**of(STAND, torso=(11, 2, 12), move=(6, 4, 30), head=(-6, 0, -10), aL=((258, 1590, 880), OL, (-24, 0, -30)))))
    c.key(0.3, rig.pose(**of(STAND, torso=(0, -4, 30), move=(12, 16, 30), head=(0, 2, -20), aL=((276, 1786, 812), (1.0, 0.15, 0.1), ("grip", (0.4, -0.2, 0.8), 6)))), only=("ha", "hr", "po"), wave=0.0)
    W = of(STAND, torso=(-9, -8, 40), move=(16, 26, 26), pel=(6, 5, -22), neck=(5, 0, -12), head=(5, 4, -27), jaw=12, brow=(7, -7), fing=-0.05, pads=(0.72, 0.45),
           aL=((264, 1776, 566), (1.0, 0.1, 0.6), ("grip", (0.3, 0.75, -0.6), 18)), aR=((-240, 1340, 800), (-1.0, -0.3, -0.2), (-56, 0, 14)))
    c.key(0.42, rig.pose(**W)).key(0.53, rig.pose(**of(W, torso=(-11, -9, 43), move=(16, 32, 24))))
    c.key(0.66, rig.pose(**of(W, torso=(10, -4, 6), move=(4, -26, 40), pel=(-6, 2, -6), neck=(-2, 0, -4), head=(-6, 0, -8), jaw=20, pads=(0.7, 0.45),
                              aL=((226, 1452, 512), (1.0, 0.2, 0.2), ("grip", (0.0, 0.75, 0.66), 10)), aR=((-262, 1470, 860), OR, (-30, 0, 0)))), only=("ha", "hr", "po", "ps", "jaw"))
    C = of(STAND, torso=(25, 5, -28), move=(-8, -74, 58), pel=(-14, -2, 14), neck=(-9, 0, 8), head=(-14, 0, 16), jaw=24, brow=(9, -9), fing=0.5, pads=(0.55, 0.45),
           aL=((92, 1214, 772), (1.0, 0.1, -0.3), ("grip", (-0.12, -0.3, 1.0), 14)), aR=((-270, 1640, 850), OR, (10, 0, -10)))
    c.key(0.75, rig.pose(**C), wave=0.7)
    c.key(0.86, rig.pose(**of(C, torso=(32, 7, -38), move=(-10, -82, 70), aL=((36, 1234, 872), (1.0, 0.1, -0.3), ("grip", (-0.35, -0.9, 0.6), 14)), jaw=16)))
    c.key(1.0, rig.pose(**of(C, torso=(28, 5, -32), move=(-8, -66, 64), jaw=10)), only=("chest", "hip", "pel", "head", "jaw"))
    c.key(1.19, rig.pose(**of(STAND, torso=(15, 2, -6), move=(0, -30, 36), head=(-8, 0, 0), aL=((222, 1430, 884), OL, (-14, 0, -40)), jaw=6)))
    c.step("L", 0.05, 0.34, (128, 1660, 1142), 26, 0.5, 10).step("L", 0.45, 0.76, (118, 1436, 1142), 4, 0.8, 16, -8).step("L", 1.04, 1.36, FL, 10, 0.6, 12)
    c.hit(0.76, 0.3, 3.0).blink(0.8)
    return breath(c, 1.4, 0.3)


def slam(rig):
    """Удар железной рукой о землю: рука и тело взлетают, тяжёлый шаг вперёд, кулак бьёт в землю, рюкзак подпрыгивает. Касание — 0,8 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "slam", "Удар железной рукой о землю", 1.4, S, events={LEAD: 0.6, "кулак в землю": 0.8})
    c.key(0.16, rig.pose(**of(STAND, torso=(14, -3, 14), move=(2, 0, 40), head=(-6, 0, -12), aR=((-250, 1500, 930), OR, (-10, 0, 0)), fing=0.5)))
    W = of(STAND, torso=(-13, 9, -26), move=(-8, 14, 2), pel=(6, -4, 12), neck=(-3, 0, 6), head=(-6, -4, 18), jaw=14, brow=(8, -8), fing=0.8, pads=(0.45, 0.72),
           aR=((-318, 1560, 536), (-1.0, 0.0, 0.3), (-150, 0, 10)), aL=((262, 1400, 838), (1.0, 0.1, -0.4), ("grip", (0.3, -0.2, 1.0), 5)))
    c.key(0.46, rig.pose(**W)).key(0.58, rig.pose(**of(W, torso=(-16, 10, -30), move=(-8, 18, -4), fing=1.0)))
    c.key(0.7, rig.pose(**of(W, torso=(12, 0, 4), move=(-10, -30, 40), aR=((-268, 1330, 640), (-1.0, 0.1, 0.0), (-80, 0, 6)), fing=1.0)), only=("ha", "hr", "po", "ps"), wave=0.0)
    C = of(STAND, torso=(41, -13, 30), move=(-16, -74, 94), pel=(-22, 7, -20), neck=(-10, 0, 0), head=(-17, 7, -18), jaw=22, brow=(8, -8), fing=1.0, pads=(0.45, 0.45),
           aR=((-196, 1240, 1108), (-1.0, 0.0, 0.3), (6, 0, 0)), aL=((330, 1700, 780), (1.0, 0.2, -0.2), ("grip", (0.4, 1.0, -0.3), 8)))
    c.key(0.7, rig.pose(**of(W, torso=(4, 2, -4), aL=((330, 1560, 800), (1.0, 0.1, -0.3), ("grip", (0.5, 0.5, 0.6), 5)))), only=("haL", "hrL", "poL"), wave=0.0)
    c.key(0.8, rig.pose(**C), wave=0.7).key(0.9, rig.pose(**of(C, torso=(45, -14, 32), move=(-16, -80, 104), jaw=14)))
    c.key(1.06, rig.pose(**of(C, torso=(36, -10, 25), move=(-12, -58, 84), jaw=8, head=(-14, 4, -14))), skip=("ha", "hr"))
    c.key(1.19, rig.pose(**of(STAND, torso=(20, -3, 10), move=(-4, -26, 46), aR=((-258, 1440, 900), OR, (-16, 0, 0)), fing=0.5, head=(-10, 0, -8))))
    c.step("R", 0.36, 0.72, (-126, 1474, 1142), -10, 1.25, 16, -8).step("R", 1.02, 1.34, FR, -12, 0.6, 12).step("L", 0.08, 0.32, (116, 1636, 1142), 16, 0.35, 8).step("L", 1.12, 1.38, FL, 10, 0.35, 8)
    c.pin("R", 0.8, 0.96, 0.07, 0.3).hit(0.8, 0.34, 3.0).blink(0.81)
    return breath(c, 1.4, 0.3)


def hurt(rig):
    """Получил удар: голова отлетела, грудь за ней, рюкзак качнулся; ноги на месте."""
    S = rig.pose(**STAND)
    c = Clip(rig, "hit", "Получил удар", 0.42, S, wave=0.35, soft=0.6)
    c.key(0.1, rig.pose(**of(STAND, torso=(-8, 6, -7), move=(8, 22, 18), pel=(5, -3, 4), neck=(-6, 0, -8), head=(-12, 7, -16), jaw=14, lid=0.35, brow=(-6, 6), fing=-0.1, sh=(0.25, 0.25),
                                      aL=((268, 1500, 880), OL, (-20, 0, -40)), aR=((-276, 1490, 880), OR, (-20, 0, 0)))))
    c.key(0.24, rig.pose(**of(STAND, torso=(10, -2, 8), move=(2, -6, 24), head=(2, -2, -2), jaw=4)))
    return c


def victory(rig):
    """Победа: вскинул крюк и захохотал всем телом — плечи и рюкзак подпрыгивают, топка вспыхивает."""
    S = rig.pose(**STAND)
    c = Clip(rig, "victory", "Победа: крюк вверх и хохот", 2.2, S)
    c.key(0.2, rig.pose(**of(STAND, torso=(14, 0, 10), move=(6, 0, 38), head=(4, 0, -8), aL=((246, 1500, 880), OL, (-30, 0, -40)), lid=0.7)))
    U = of(STAND, torso=(-7, -7, 10), move=(10, 8, 4), pel=(4, 3, -6), neck=(-6, 0, -4), head=(-12, -3, -8), jaw=22, lid=0.75, brow=(3, -3), fing=0.7, pads=(0.62, 0.45), sh=(0.1, 0.1),
           aL=((318, 1560, 560), (1.0, -0.2, 0.0), ("grip", (0.25, 1.0, 0.1), 0)), aR=((-268, 1470, 866), (-1.0, 0.1, -0.5), (-40, 0, 20)))
    c.key(0.52, rig.pose(**U)).key(1.5, rig.pose(**of(U, torso=(-5, -5, 4), head=(-9, 2, 2), move=(4, 6, 8))))
    c.key(1.85, rig.pose(**of(STAND, torso=(10, 1, 6), move=(4, 0, 26), aL=((262, 1500, 860), OL, (-20, 0, -40)), jaw=6)))
    k = lambda t: bump(t, 0.55, 1.6, 0.18)
    ha = lambda t, late=0.0: math.sin(TAU * 3.0 * (t - 0.55 - late))
    c.add("chest", lambda t: (8.5 * ha(t) * k(t), 3 * math.sin(TAU * 0.9 * t) * k(t), 0)).add("hip", lambda t: (0.25 * math.sin(TAU * 0.9 * t) * k(t), -0.34 * ha(t, -0.03) * k(t) - 0.22 * k(t), 0)).add("head", lambda t: (-9 * ha(t, 0.07) * k(t), 7 * math.sin(TAU * 0.9 * t) * k(t), 0))
    c.add("jaw", lambda t: 9 * ha(t, 0.05) * k(t)).add("haL", lambda t: (0, 0.75 * ha(t, 0.06) * k(t), 0)).add("haR", lambda t: (0, 0.4 * ha(t, 0.08) * k(t), 0))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.2 * ha(t, 0.03) * k(t))
    c.step("R", 0.24, 0.52, (-124, 1600, 1142), -16, 0.7, 12).step("R", 1.7, 2.0, FR, -12, 0.45, 10).hit(0.52, 0.2, 2.0)
    return breath(c, 2.2, 0.4)


def defeat(rig):
    """Поражение: отшатнулся, рюкзак потащил назад, упал на железный кулак, голова кружится, тяжело поднялся."""
    S = rig.pose(**STAND)
    c = Clip(rig, "defeat", "Поражение", 2.4, S)
    c.key(0.14, rig.pose(**of(STAND, torso=(-13, -5, -8), move=(8, 26, 20), pel=(6, 3, 6), neck=(-6, 0, -6), head=(-14, 5, -14), jaw=18, lid=0.3, brow=(-7, 7), fing=-0.1,
                                       aL=((286, 1470, 820), OL, (-30, 0, -30)), aR=((-300, 1450, 830), OR, (-40, 0, 10)), sh=(0.3, 0.3))))
    c.key(0.48, rig.pose(**of(STAND, torso=(-6, 6, 10), move=(16, 70, 30), pel=(2, -4, -4), neck=(4, 0, 0), head=(8, -6, 6), jaw=12, lid=0.5, brow=(-6, 6), aL=((290, 1560, 850), OL, (-20, 0, -40)), aR=((-290, 1500, 850), OR, (-30, 0, 10)))))
    D = of(STAND, torso=(38, -9, 12), move=(-6, 52, 124), pel=(-20, 4, -8), neck=(8, 0, 0), head=(14, -6, -4), jaw=12, lid=0.4, brow=(-7, 7), fing=1.0,
           aR=((-214, 1376, 1108), (-1.0, 0.0, 0.2), (4, 0, 0)), aL=((236, 1470, 1010), OL, (-6, 0, -50)))
    c.key(0.92, rig.pose(**D)).key(1.55, rig.pose(**of(D, torso=(36, -6, 8), move=(-2, 50, 120))))
    c.key(1.95, rig.pose(**of(STAND, torso=(20, 2, 4), move=(2, 24, 54), head=(-4, 0, -4), lid=0.8, aR=((-262, 1470, 930), OR, (-14, 0, 0)))))
    k = lambda t: bump(t, 0.95, 1.9, 0.3)
    c.add("head", lambda t: (5 * math.sin(TAU * 1.25 * t) * k(t), 11 * math.cos(TAU * 1.25 * t) * k(t), 8 * math.sin(TAU * 1.25 * t + 0.6) * k(t)))
    c.add("chest", lambda t: (1.5 * math.sin(TAU * 1.25 * t + 0.6) * k(t), 3 * math.cos(TAU * 1.25 * t + 0.5) * k(t), 3 * math.sin(TAU * 1.25 * t + 1.0) * k(t)))
    c.step("L", 0.16, 0.44, (124, 1716, 1142), 18, 0.6, 10).step("R", 0.42, 0.7, (-126, 1756, 1142), -20, 0.55, 10).step("L", 1.72, 2.0, FL, 10, 0.55, 12).step("R", 1.98, 2.26, FR, -12, 0.5, 12)
    c.pin("R", 0.9, 1.7, 0.1, 0.22).hit(0.9, 0.3, 3.0).blink(1.25, 2.1)
    return breath(c, 1.2, 0.8)


def roar(rig):
    """Рык: вдох с прогибом назад, рюкзак тянет за спину; рухнул вперёд, челюсть настежь, голова ведёт рык из стороны в сторону."""
    S = rig.pose(**STAND)
    c = Clip(rig, "roar", "Рык", 2.7, S, events={"рык": 0.85})
    c.key(0.2, rig.pose(**of(STAND, torso=(12, 0, 6), move=(4, 0, 30), head=(4, 0, -6))))
    IN = of(STAND, torso=(-13, 0, 2), move=(0, 24, 4), pel=(8, 0, 0), neck=(-4, 0, 0), head=(2, 0, -2), jaw=4, lid=0.45, brow=(9, -9), fing=0.6, sh=(0.4, 0.4),
            aL=((286, 1590, 820), (1.0, 0.0, -0.4), ("grip", (0.4, 0.3, 1.0), 0)), aR=((-300, 1540, 800), (-1.0, 0.0, -0.4), (-50, 0, 20)))
    c.key(0.62, rig.pose(**IN)).key(0.74, rig.pose(**of(IN, torso=(-15, 0, 3), move=(0, 28, 2))))
    R = of(STAND, torso=(15, 0, -5), move=(0, -30, 56), pel=(-6, 0, 0), neck=(-14, 0, 0), head=(-26, 0, -2), jaw=34, brow=(10, -10), fing=-0.25, pads=(0.6, 0.45), sh=(0.1, 0.1),
           aL=((326, 1560, 610), (1.0, -0.4, 0.3), ("grip", (0.25, 1.0, 0.1), 0)), aR=((-366, 1400, 820), (-0.6, -0.6, -0.6), (-128, 0, 30)))
    c.key(0.92, rig.pose(**R), wave=0.8).key(1.45, rig.pose(**of(R, torso=(12, 0, 3), move=(0, -26, 50), jaw=31))).key(1.92, rig.pose(**of(R, torso=(17, 0, -3), move=(0, -34, 60), jaw=33)))
    c.key(2.28, rig.pose(**of(STAND, torso=(13, 0, 4), move=(2, -6, 34), head=(-4, 0, -4), jaw=8, aL=((268, 1500, 840), OL, (-24, 0, -40)), aR=((-280, 1470, 850), OR, (-30, 0, 4)))))
    c.key(2.12, rig.pose(**of(R, torso=(15, 0, 2), aL=((306, 1470, 770), (0.6, -0.6, -0.5), ("grip", (0.4, 0.5, 0.8), 0)))), only=("haL", "hrL", "poL"), wave=0.0)
    k = lambda t: bump(t, 0.85, 2.15, 0.25)
    w = lambda t, late=0.0: math.sin(TAU * (t - 0.85 - late) / 0.86)
    c.add("head", lambda t: (3.5 * math.sin(TAU * (t - 0.85) / 0.43) * k(t), 20 * w(t) * k(t), 8 * w(t, 0.1) * k(t))).add("chest", lambda t: (4 * math.sin(TAU * (t - 0.9) / 0.43) * k(t), 13 * w(t, 0.07) * k(t), -7 * w(t, 0.12) * k(t))).add("pel", lambda t: (0, 6 * w(t, 0.0) * k(t), 0))
    c.add("hip", lambda t: (0.6 * w(t, 0.02) * k(t), -0.18 * math.sin(TAU * (t - 0.85) / 0.43) * k(t), 0)).add("haL", lambda t: (0.3 * w(t, 0.2) * k(t), 0.6 * w(t, 0.2) * k(t), 0.6 * w(t, 0.16) * k(t))).add("haR", lambda t: (0.3 * w(t, 0.2) * k(t), -0.6 * w(t, 0.2) * k(t), 0.6 * w(t, 0.14) * k(t)))
    c.add("fing", lambda t: 0.12 * w(t, 0.1) * k(t))
    c.step("R", 0.2, 0.5, (-150, 1590, 1142), -24, 0.7, 12).step("L", 0.6, 0.9, (150, 1540, 1142), 22, 1.0, 16, -8).step("L", 2.1, 2.38, FL, 10, 0.5, 10).step("R", 2.3, 2.58, FR, -12, 0.5, 10)
    c.hit(0.9, 0.3, 3.5)
    return breath(c, 2.7, 0.3)


# ── сон
def asleep(rig):
    """Сон, цикл 7,2 с: сидит, привалившись к рюкзаку; глубоко дышит, голова тяжело кивает, железные пальцы скребут землю."""
    long, Z = 7.2, rig.pose(**SLEEP)
    c = Clip(rig, "sleep_idle", "Сон", long, Z, loop=True)

    def air(t, late=0.0):
        u = ((t - late) / 3.6) % 1.0
        return smooth(u / 0.42) if u < 0.42 else 1 - smooth((u - 0.42) / 0.52)
    dream = lambda t: bump(t % long, 4.3, 5.5, 0.25)
    c.add("chest", lambda t: (-4.6 * air(t), 0, 1.2 * math.sin(TAU * t / long))).add("head", lambda t: (-1.5 * air(t, 0.25) + 2.4 * air(t, 1.4), 2.4 * math.sin(TAU * t / long), 2.2 * math.sin(TAU * (t - 0.8) / long)))
    c.add("jaw", lambda t: 4 * (1 - air(t, 0.15))).add("fing", lambda t: 0.16 * dream(t) * (0.5 - 0.5 * math.cos(TAU * 2.5 * t)) + 0.03 * air(t)).add("haL", lambda t: (0.05 * air(t, 0.1), 0.16 * air(t, 0.12), 0.05 * air(t)))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.36 * air(t, 0.05))
    c.add("brow", lambda t: (-2 * dream(t), 2 * dream(t)))
    c.pin("R", -1.0, 99.0, 0.1, 0.1, SLEEP["aR"][0], None)
    return c


def wake(rig):
    """Пробуждение: заслонки дрогнули, вскинул голову, огляделся, упёрся кулаком, подобрал ноги и встал, рюкзак подпрыгнул."""
    Z, S = rig.pose(**SLEEP), rig.pose(**STAND)
    c = Clip(rig, "wake", "Просыпается и встаёт", 2.4, Z, S)
    c.key(0.18, rig.pose(**of(SLEEP, lid=0.0)), only=("lid", "chest", "head"))
    c.key(0.36, rig.pose(**of(SLEEP, torso=(-33, 3, 4), neck=(4, 0, 6), head=(2, 4, 14), jaw=10, lid=0.75, brow=(6, -6), sh=(0.25, 0.25))), skip=("ha", "hr", "hip", "pel"))
    c.key(0.66, rig.pose(**of(SLEEP, torso=(-26, 2, -2), neck=(4, 0, -6), head=(0, -4, -20), jaw=4, lid=0.9, brow=(8, -8))), skip=("ha", "hr", "hip", "pel"))
    c.key(0.7, Z, only=("hip", "pel")).key(1.02, rig.pose(**of(SLEEP, torso=(-8, 0, 0), move=(0, 56, 172), pel=(8, 0, 0))), only=("hip", "pel", "chest"))
    G = of(STAND, torso=(34, -5, 2), move=(-4, 34, 160), pel=(-10, 0, 0), neck=(-6, 0, 0), head=(-14, 0, 0), jaw=10, brow=(8, -8), fing=0.6, aL=((224, 1430, 1000), OL, (-8, 0, -50)), aR=((-272, 1520, 1112), OR, (-40, 0, -10)))
    c.key(1.3, rig.pose(**G)).key(1.6, rig.pose(**of(G, torso=(33, -3, 3), move=(0, 6, 96), pel=(-14, 0, -2), aR=((-268, 1500, 1010), OR, (-24, 0, -8)))))
    c.key(1.95, rig.pose(**of(STAND, torso=(-3, 0, 3), move=(4, 8, 4), head=(2, 0, -6), jaw=5, sh=(0.2, 0.2))))
    c.key(2.14, rig.pose(**of(STAND, torso=(9, 0, 6), move=(4, -2, 24))))
    c.step("L", 0.46, 0.88, FL, 10, 0.5, 10).step("R", 0.62, 1.04, FR, -12, 0.3, 10)
    c.pin("R", -1.0, 1.42, 0.1, 0.25, SLEEP["aR"][0], None).blink(0.62, 1.75).hit(1.98, 0.12, 1.5)
    c.knees = (0.5, 1.1)
    return breath(c, 2.4, 0.4)


def doze(rig):
    """Засыпание: осел на землю, рюкзак грохнулся первым, ноги вытянул, выдохнул, голова упала, заслонки закрылись."""
    S, Z = rig.pose(**STAND), rig.pose(**SLEEP)
    c = Clip(rig, "fall_asleep", "Засыпает", 1.6, S, Z)
    c.key(0.18, rig.pose(**of(STAND, torso=(16, 2, 4), move=(4, 12, 46), head=(6, 0, -4), lid=0.5, brow=(-3, 3), jaw=8)))
    G = of(STAND, torso=(22, -3, 0), move=(0, 60, 156), pel=(0, 0, 0), neck=(4, 0, 0), head=(2, 0, 0), jaw=6, lid=0.45, brow=(-5, 5), fing=0.4, aL=((230, 1450, 1000), OL, (-16, 0, -50)), aR=((-272, 1540, 1112), OR, (-50, 0, -12)))
    c.key(0.6, rig.pose(**G)).key(0.82, Z, only=("hip", "pel")).key(0.86, rig.pose(**of(SLEEP, torso=(-10, 0, 2), neck=(2, 0, 0), head=(-4, 2, 2), jaw=14, lid=0.4, sh=(0.2, 0.2), aL=((234, 1476, 960), OL, (-30, 0, -54)))))
    c.key(1.16, rig.pose(**of(SLEEP, torso=(-41, 3, 5), neck=(4, 0, 0), head=(6, 6, 6), jaw=9, lid=0.3, aL=((222, 1488, 978), OL, (-36, 0, -58)))))
    c.step("L", 0.66, 1.12, Z["ftL"], 24, 0.4, 6).step("R", 0.74, 1.3, Z["ftR"], -22, 0.3, 6)
    c.pin("R", 0.62, 99.0, 0.14, 0.1, SLEEP["aR"][0], rot(*SLEEP["aR"][2])).hit(0.62, 0.0, 4.0).blink(0.3)
    c.knees = (0.62, 1.3)
    return breath(c, 1.6, 0.4)


# ── дела в стойке
def heave(rig):
    """Подкинул рюкзак спиной: присел, толкнул, рюкзак взлетел и сел удобнее, колени приняли вес, повёл плечами."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_heave", "Подкинул рюкзак", 2.8, S)
    c.key(0.42, rig.pose(**of(STAND, torso=(23, 0, 3), move=(4, 6, 66), pel=(-8, 0, -4), head=(-6, 0, -4), jaw=6, lid=0.6, sh=(-0.15, -0.15), aL=((258, 1500, 930), OL, (-14, 0, -46)), aR=((-268, 1500, 940), OR, (-8, 0, -6)), fing=0.4)))
    c.key(0.66, rig.pose(**of(STAND, torso=(-8, 0, 4), move=(4, -10, -16), pel=(4, 0, -4), head=(4, 0, -4), sh=(0.4, 0.4), jaw=2, aL=((272, 1530, 880), OL, (-20, 0, -40)), aR=((-280, 1530, 890), OR, (-20, 0, 0)))))
    c.key(0.96, rig.pose(**of(STAND, torso=(19, 0, 5), move=(4, 0, 62), pel=(-6, 0, -4), head=(-2, 0, -4), jaw=12, lid=0.5, sh=(-0.1, -0.1))))
    c.key(1.4, rig.pose(**of(STAND, torso=(3, -5, 12), move=(12, 2, 14), head=(0, -4, 4), sh=(0.3, -0.05), jaw=4)))
    c.key(1.85, rig.pose(**of(STAND, torso=(3, 5, -4), move=(-8, 2, 14), head=(-2, 3, -10), sh=(-0.05, 0.3), jaw=3)))
    c.key(2.3, rig.pose(**of(STAND, torso=(8, 0, 6), move=(4, 0, 20), head=(4, 0, -6), jaw=7)))
    hop = [(0, 0), (0.44, -0.06), (0.62, 0.06), (0.82, 0.85), (1.0, -0.1), (1.14, 0.12), (1.26, 0.0), (2.8, 0)]
    c.add("sacky", lambda t: smile(t, hop)).add("sack", lambda t: (-2.5 * bump(t, 0.62, 1.0, 0.16), 0, 3.5 * bump(t, 0.66, 1.1, 0.2) - 2 * bump(t, 1.0, 1.4, 0.2)))
    return breath(c.hit(0.99, 0.28, 3.0).blink(0.98, 2.2), 2.8, 0.5)


def sly(rig):
    """Хитро огляделся: крадётся взглядом влево, прищурился, резко глянул вправо, пригнулся и хихикнул."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_sly", "Хитро огляделся", 3.4, S)
    A = of(STAND, torso=(12, 4, 16), move=(16, -4, 26), pel=(-6, -2, -8), neck=(2, 0, 10), head=(-2, 6, 22), lid=0.55, brow=(9, -9), sh=(0.25, 0.25), aR=((-240, 1470, 880), OR, (-24, 0, 6)), fing=0.45)
    c.key(0.55, rig.pose(**A)).key(1.2, rig.pose(**of(A, torso=(15, 5, 19), move=(20, -10, 32), head=(0, 8, 27))))
    B = of(STAND, torso=(13, -5, -12), move=(-16, -6, 30), pel=(-6, 2, 8), neck=(2, 0, -10), head=(-2, -6, -26), lid=0.55, brow=(9, -9), sh=(0.3, 0.3), aR=((-240, 1450, 870), OR, (-28, 0, 8)), aL=((246, 1480, 880), OL, (-22, 0, -40)), fing=0.6)
    c.key(1.58, rig.pose(**B)).key(2.1, rig.pose(**of(B, torso=(16, -6, -15), move=(-20, -10, 36), head=(0, -8, -28))))
    c.key(2.6, rig.pose(**of(STAND, torso=(9, 0, 0), move=(-2, -2, 24), head=(-4, 3, -2), lid=0.65, brow=(6, -6), sh=(0.3, 0.3), jaw=8)))
    k = lambda t: bump(t, 2.3, 3.05, 0.2)
    ha = lambda t, late=0.0: math.sin(TAU * 3.4 * (t - 2.3 - late))
    c.add("chest", lambda t: (2.4 * ha(t) * k(t), 0, 0)).add("head", lambda t: (-2.6 * ha(t, 0.06) * k(t), 0, 0)).add("jaw", lambda t: 5 * ha(t, 0.04) * k(t)).add("fing", lambda t: 0.14 * math.sin(TAU * 1.5 * t) * bump(t, 0.4, 2.4, 0.3))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.12 * ha(t, 0.02) * k(t))
    return breath(c.blink(1.38, 2.9), 3.4, 0.5)


def knocking(rig):
    """Стукнул крюком по железной руке: раз — не пошла, два — шестерня провернулась, пальцы разжались и сжались, кивнул."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_knock", "Стукнул по железной руке", 3.4, S)
    H = of(STAND, torso=(11, -2, 0), move=(-2, -4, 24), pel=(-6, 0, 0), neck=(6, 0, -6), head=(10, -4, -16), lid=0.75, brow=(8, -4), fing=0.55, aR=((-100, 1338, 872), (-1.0, -0.1, -0.1), (-60, 0, 40)),
           aL=((250, 1400, 826), (1.0, 0.1, -0.3), ("grip", (-0.15, 0.75, 0.75), 6)))
    T = of(H, torso=(14, -4, -5), aL=((190, 1384, 852), (1.0, 0.1, -0.3), ("grip", (-0.95, 0.12, 0.45), 6)), head=(12, -5, -18))
    c.key(0.62, rig.pose(**H)).key(0.86, rig.pose(**T), wave=0.4).key(1.12, rig.pose(**of(H, torso=(8, 0, 4))), wave=0.5)
    c.key(1.34, rig.pose(**of(T, torso=(17, -5, -8), head=(13, -5, -19), jaw=10)), wave=0.4)
    c.key(1.7, rig.pose(**of(H, torso=(8, 0, 2), head=(8, -6, -18), aL=((262, 1500, 880), OL, (-14, 0, -46)), aR=((-150, 1350, 850), (-1.0, -0.1, -0.1), (-64, 0, 30)), fing=0.1)))
    c.key(2.1, rig.pose(**of(H, torso=(7, 0, 2), head=(6, -4, -14), aL=((256, 1530, 900), OL, (-14, 0, -46)), aR=((-156, 1360, 856), (-1.0, -0.1, -0.1), (-62, 0, 30)), fing=0.85)))
    c.key(2.5, rig.pose(**of(STAND, torso=(8, 0, 4), head=(6, 0, -8), aR=((-210, 1450, 850), OR, (-40, 0, 6)), fing=0.2, jaw=6)))
    turn = [(0, 0), (0.86, 0), (0.96, 26), (1.12, 14), (1.33, 14)]
    c.add("gear", lambda t: smile(t, turn) if t < 1.33 else 14 + 706 * (1 - (1 - min((t - 1.33) / 1.5, 1)) ** 2.4))
    c.add("haR", lambda t: (-0.25 * bump(t, 0.86, 1.06, 0.05, 0.14) - 0.4 * bump(t, 1.34, 1.56, 0.05, 0.16), -0.25 * bump(t, 0.86, 1.06, 0.05, 0.14) - 0.45 * bump(t, 1.34, 1.56, 0.05, 0.16), 0))
    return breath(c.blink(0.88, 1.36, 2.4), 3.4, 0.5)


def sigh(rig):
    """Тяжело вздохнул: набрал воздух, плечи и рюкзак вверх, обмяк, челюсть приоткрылась — видна топка, покачал головой."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_sigh", "Тяжело вздохнул", 3.8, S)
    c.key(0.95, rig.pose(**of(STAND, torso=(-9, 0, 4), move=(4, 10, -4), pel=(6, 0, -4), neck=(-2, 0, 0), head=(-4, 0, -2), sh=(0.5, 0.5), jaw=2, lid=0.8, brow=(-2, 2), aL=((262, 1530, 884), OL, (-18, 0, -42)), aR=((-268, 1530, 896), OR, (-14, 0, -2)))))
    c.key(1.2, rig.pose(**of(STAND, torso=(-10, 0, 4), move=(4, 12, -5), pel=(6, 0, -4), neck=(-2, 0, 0), head=(-5, 0, -2), sh=(0.55, 0.55), jaw=4, lid=0.7, brow=(-3, 3))), skip=("ha", "hr"))
    D = of(STAND, torso=(22, 0, 3), move=(4, 2, 54), pel=(-8, 0, -4), neck=(4, 0, 0), head=(-2, 2, 2), sh=(-0.25, -0.25), jaw=27, lid=0.4, brow=(-6, 6), fing=0.05, aL=((244, 1520, 934), OL, (-8, 0, -50)), aR=((-250, 1520, 946), OR, (0, 0, -10)))
    c.key(1.78, rig.pose(**D)).key(2.35, rig.pose(**of(D, torso=(19, 1, 2), jaw=22))).key(2.9, rig.pose(**of(STAND, torso=(11, 0, 4), move=(4, 0, 26), head=(2, 0, -6), jaw=6, lid=0.6)))
    k = lambda t: bump(t, 1.75, 2.95, 0.3)
    c.add("head", lambda t: (0, 9 * math.sin(TAU * (t - 1.75) / 0.8) * k(t), 3 * math.sin(TAU * (t - 1.85) / 0.8) * k(t))).add("chest", lambda t: (0, 2.4 * math.sin(TAU * (t - 1.65) / 0.8) * k(t), 0))
    return c.blink(2.7)


MAKE = {"sleep_idle": asleep, "wake": wake, "combat_idle": idle, "walk": walk, "hook": strike, "slam": slam, "hit": hurt, "victory": victory, "defeat": defeat, "roar": roar, "fall_asleep": doze,
        "idle_heave": heave, "idle_sly": sly, "idle_knock": knocking, "idle_sigh": sigh}
ENDS = {"wake": ("sleep", "stand"), "fall_asleep": ("stand", "sleep")}
LOOPS = {"combat_idle": 6.0, "sleep_idle": 7.2, "walk": PERIOD}
FEET_CH = {k + t for k in ("ft", "fr", "kn") for t in SIDES}
ATTACK = {"bite": "hook", "swipe": "slam"}  # вид выпада в игре → клип


def turn(job):
    """Один клип 60 к/с без сведения краёв: считается отдельным процессом. job — (имя, каналы общих поз): у циклов каналы их первого кадра в ответе."""
    name, common = job
    rig = Brute()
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
    jobs = list(dict.fromkeys(["combat_idle", "sleep_idle", *names]))
    with ProcessPoolExecutor(min(workers, len(jobs))) as pool:
        got = dict(zip(jobs[:2], pool.map(turn, [(n, None) for n in jobs[:2]])))
        common = {"stand": got["combat_idle"][2], "sleep": got["sleep_idle"][2]}
        got |= dict(zip(jobs[2:], pool.map(turn, [(n, common) for n in jobs[2:]])))
    rig = Brute()
    keys = {"stand": got["combat_idle"][0][0], "sleep": got["sleep_idle"][0][0]}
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
    """Самый длинный путь стоящей стопы по земле за одну опору, стады: по нижней точке подошвы."""
    out = {}
    for s in SIDES:
        foot, far, run = "Foot" + s, 0.0, 0.0
        flat = rig.hull[foot]
        for i in range(1, len(js)):
            a, b = js[i - 1][foot], js[i][foot]
            pa, pb = flat @ a[1].T + a[0], flat @ b[1].T + b[0]
            pb = pb + np.array([0, 0, walk / FPS])
            touch = np.maximum(pa[:, 1], pb[:, 1]) < 0.035
            if touch.any():
                run += float(np.linalg.norm((pb - pa)[touch][:, [0, 2]], axis=1).min())
                far = max(far, run)
            else:
                run = 0.0
        out[s] = round(far, 3)
    return out


def still(rig, js, loop):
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
        far = [(i, v) for i, v in jerks(rows) if k not in ("Lids", "GearArm", "Fingers") and not any(-0.07 < i / FPS - h < 0.09 for h in hits)]
        if far:
            bad[k] = max(far, key=lambda q: q[1])
    deep = min((round(rig.low(j, k), 2), k, round(i / FPS, 2)) for i, j in enumerate(js) for k in rig.order)
    row = dict(name=name, title=clip.title, long=round((len(js) - 1) / FPS, 2), jerks=bad, slide=slides(rig, js, SPEED if name == "walk" else 0.0), still=still(rig, js, loop), deep=deep, seam=note)
    print(f"BRUTE {name:12s} {row['long']:.2f} с · рывки {bad or 'нет'} · стопы {row['slide']} · замер {row['still']} с · ниже всего {deep} · стык {note}")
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
        print("BRUTE кадры", path, {n: len(js) for n, js in full.items()})


if __name__ == "__main__":
    main()
