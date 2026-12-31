"""Движения Крысиного короля (босс 3, D142 п. 14): надменный король — тело ходит важно и медленно, уши и кончик хвоста — быстро, нос — мягкими
вдохами (владелец 2026-12-31, D142 п. 19).

Клипы: сон, пробуждение, стойка, шаг, укус в броске (bite), удар посохом о землю (swipe), получил удар, победа, поражение, рык, засыпание и
четыре дела в стойке: принюхался, поправил корону, стукнул посохом (на крыше — ниже), отбросил плащ и огляделся свысока. Смысл ударов и время касания — как у
прежнего короля: bite — выпад «чавк», swipe — скипетром по земле, касание через 0,2 с после AttackAt, между выпадами 1,4 с (Config/Battle,
Shared/BossAnim). Стык клипов — по общим позам: стойка — первый кадр её цикла, сон — первый кадр сна. В игру — ratking_game.py.
Запуск: python scripts/bosses2/ratking_moves.py [--show кадры.json] [клип…] — считает клипы, печатает замеры D142 п. 14.
Зависит от: ratking_body.py, ratking_clip.py, beast.py и fist_rig.py (только чтение).
"""

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ratking_body import BEND, FPS, HEM, HUNG, SIDES, King, exp, log, pack, pitch_of, rot, smooth  # noqa: E402,F401
from ratking_clip import Clip, bump, meet, replant, ring, settle  # noqa: E402

TAU = 2 * math.pi
LEAD = "начало выпада в игре (AttackAt)"
SPEED = 10.0  # стадов в секунду — Config/Battle.Bosses[3].Speed
PERIOD = 62 / FPS  # цикл шага, с: у пса 0,74 — король важнее и тяжелее
DUTY = 0.58  # доля цикла, когда стопа на земле
INHALE, RISE = 0.44, 0.17  # один вдох носом, с, и сколько из них нос поднимается
NOSE = 3.6  # на сколько градусов нос поднимается за полный вдох
OL, OR = (1.0, 0.0, -0.5), (-1.0, 0.0, -0.5)  # локти — наружу и назад
FL, FR = (118, 1586, 1184), (-110, 1646, 1184)  # где стоят стопы в стойке (щиколотка)
CANE = (-236, 1426, 1240)  # где стоит посох в стойке (его низ)
CANE_Z = (-224, 1176, 1240)  # и во сне: король висит на нём

# ── позы (числа листа, как в scripts/blender/bosses2/ratking2_poses.py)
STAND = dict(torso=(2, 0, 6), move=(4, 0, 11), pel=(-1, 0, -4), neck=(2, 0, 0), head=(-3, 0, -13), fing=0.12, brow=1.0, L=(FL, (0, 0, 10)), R=(FR, (0, 0, -8)),
             aL=((250, 1580, 868), OL, (-14, -10, -16)), aR=("cane", CANE, (0, 0, 0)), tail=(-4, 0, -8))
SLEEP = dict(torso=(17, -4, 3), move=(-6, 10, 130), pel=(-14, 0, 0), neck=(9, 0, 0), head=(17, -10, -10), jaw=2, lid=0, brow=-3, ears=(6, 18), fing=0.15,
             L=((122, 1490, 1184), (0, 0, 12), (0.25, 0.5, 1.0)), R=((-104, 1692, 1099), (44, 0, -6), (-0.2, -1.0, 0.6)),
             aL=((186, 1452, 992), OL, (-52, 0, -26)), aR=("cane", CANE_Z, (-24, -4, 0)), tail=(16, 44, 80), high=70)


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


def lean(*rows):
    """Наклон посоха по ключам [(секунда, (вперёд, вбок))…]."""
    return lambda t: (smile(t, [(a, v[0]) for a, v in rows]), smile(t, [(a, v[1]) for a, v in rows]), 0)


def carry(c, a, b, p, q, tilt, lift=0.25):
    """Посох весь клип держится низом: до a секунд стоит в p, к b перенесён над самой землёй в q (точки листа): верх не выше, чем в стойке, —
    на крыше музея посох ровно под пределом роста (решение владельца 2026-12-30, D142 п. 18)."""
    p, q = c.rig.at(p), c.rig.at(q)

    def spot(t):
        k = min(max((t - a) / (b - a), 0.0), 1.0)
        return p + (q - p) * settle(k) + (0, lift * math.sin(math.pi * k), 0)
    c.canes.append((-1, 1e6, 0.1, 0.1, spot, tilt))
    return c


def breath(c, every=3.2, deep=1.0, shift=0.0):
    """Дыхание: грудь и плечи поднимаются, голова чуть отстаёт."""
    w = lambda t, late=0.0: math.sin(TAU * ((t - late) / every + shift))
    c.add("chest", lambda t: (-1.5 * deep * w(t), 0, 0)).add("head", lambda t: (-0.9 * deep * w(t, 0.2), 0, 0)).add("hip", lambda t: (0, 0.045 * deep * w(t), 0))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.08 * deep * w(t, 0.06))
    c.add("haL", lambda t: (0, 0.05 * deep * w(t, 0.14), 0))
    return c


def sniff(c, at, times=1, power=1.0, loop=None):
    """Вдохи носом подряд с секунды at (владелец 2026-12-31: мягкие вдохи, а не дрожь): чаще 2,5 в секунду не бывает, между подходами — пауза.
    Вдох ведут грудь и голова: плечи и грудь поднимаются, голова тянется вперёд, нос с усами вторит — поднялся на NOSE градусов и плавнее лёг в покой.
    Ниже покоя и вбок нос не ходит, челюсть стоит. Слой — поверх пружин: иначе голова раскачалась бы в такт."""
    # второй вдох самый глубокий, последний слабее: подряд они не одинаковы
    deep = [power * (0.85, 1.0, 0.8)[min(i, 2)] if times > 1 else power for i in range(times)]
    c.sniffs += [(at + i * INHALE, d) for i, d in enumerate(deep)]

    def wave(t, early):
        out = np.zeros(len(t))
        for i, x in enumerate(t):
            x = (x % loop if loop else x) + early
            out[i] = sum(d * inhale(x - at - n * INHALE) for n, d in enumerate(deep))
        return out

    def go(v, t):
        body, head = wave(t, 0.05), wave(t, 0.03)
        v["chest"][:, 0] += 1.3 * body  # чуть вперёд — за грудью тянется голова
        v["hip"][:, 1] += 0.05 * body
        for s in SIDES:
            v["sh" + s][:, 0] += 0.14 * body
        v["head"][:, 0] -= 1.5 * head
        v["nose"][:, 0] -= NOSE * wave(t, 0.0)
    c.after.append(go)
    return c


def inhale(x):
    """Один вдох по секундам от его начала: 0 → 1 быстрее, 1 → 0 плавнее."""
    return smooth(x / RISE) if x < RISE else 1 - smooth((x - RISE) / (INHALE - RISE))


def flick(c, side, at, deg=30, loop=None):
    """Ухо резко дёрнулось назад и вернулось."""
    c.add("ear" + side, lambda t: (deg * bump((t % loop) if loop else t, at, at + 0.13, 0.05, 0.08), -0.5 * deg * bump((t % loop) if loop else t, at, at + 0.13, 0.05, 0.08)))
    return c


def whip(c, at, deg=26, loop=None):
    """Кончик хвоста щёлкнул в сторону и обратно."""
    c.add("tail", lambda t: (0, 0.3 * deg * bump((t % loop) if loop else t, at, at + 0.4, 0.15, 0.25), deg * bump((t % loop) if loop else t, at + 0.05, at + 0.35, 0.12, 0.2)))
    return c


def alive(c):
    """Дело в стойке: тело не замирает — вес медленно переходит с ноги на ногу; на краях клипа — ноль."""
    k = lambda t: smooth(t / 0.5) * smooth((c.long - t) / 0.5)
    w = lambda t, late=0.0: math.sin(TAU * (t - late) / 2.6)
    c.add("hip", lambda t: (0.2 * w(t) * k(t), 0, 0.07 * w(t, 0.4) * k(t))).add("pel", lambda t: (0, -1.0 * w(t, 0.1) * k(t), 1.2 * w(t) * k(t)))
    c.add("chest", lambda t: (0.8 * w(t, 0.5) * k(t), 2.0 * w(t, 0.2) * k(t), -1.4 * w(t, 0.15) * k(t))).add("head", lambda t: (0.6 * w(t, 0.8) * k(t), -1.0 * w(t, 0.4) * k(t), 1.2 * w(t, 0.5) * k(t)))
    return c


def lids(c, *rows, loop=None):
    """Веки поверх позы: (от, до, насколько прикрыты) — для циклов, где blink не годится."""
    def go(v, t):
        for i, x in enumerate(t):
            x = x % loop if loop else x
            v["lid"][i, 0] = min(v["lid"][i, 0], 1 - max(k * bump(x, a, b, 0.08, 0.1) for a, b, k in rows))
    c.after.append(go)
    return c


def down(rig, pose, spot, pole, yaw, high=0.03):
    """Лапа, при которой навершие посоха в позе pose ровно на земле: наклон подбирается."""
    best = None
    for a in np.arange(80, 150, 0.5):
        hand = (spot, pole, (a, 0, yaw))
        low = rig.low(rig.body(rig.pose(**of(pose, aR=hand))), "Scepter")
        if best is None or abs(low - high) < best[0]:
            best = (abs(low - high), hand)
    return best[1]


# ── стойка
def idle(rig):
    """Стойка, цикл 6,4 с: стоит, опираясь на посох, медленно переносит вес, смотрит свысока по сторонам, принюхивается; уши дёргаются."""
    long, S = 6.4, rig.pose(**STAND)
    c = Clip(rig, "combat_idle", "Стойка", long, S, loop=True)
    a = lambda t, late=0.0, n=1: math.sin(TAU * n * (t - late) / long)
    c.add("hip", lambda t: (0.55 * a(t), -0.1 - 0.09 * a(t, 0.8, 2), 0.14 * a(t, 0.4, 2))).add("pel", lambda t: (1.0 * a(t, 0.3, 2), -2.4 * a(t, 0.2), 2.6 * a(t)))
    c.add("chest", lambda t: (1.2 * a(t, 0.9, 2), 5.0 * a(t, 0.35), -3.2 * a(t, 0.25)))
    look = [(0, 0), (0.6, 2), (1.5, 22), (2.7, 25), (3.7, -3), (4.5, -21), (5.6, -23), (6.4, 0)]
    c.add("head", lambda t: (1.6 * a(t, 0.5, 2) - 2.5 * bump(t % long, 1.5, 2.6, 0.5) - 2.5 * bump(t % long, 4.5, 5.5, 0.5), smile(t % long, look), 2.6 * a(t, 1.1)))
    c.add("brow", lambda t: 1.5 * a(t, 1.2)).add("fing", lambda t: 0.07 * a(t, 0.4, 2) + 0.22 * bump(t % long, 3.2, 3.9, 0.25) - 0.1 * bump(t % long, 0.7, 1.2, 0.2))
    c.add("haL", lambda t: (0.18 * a(t, 0.8), 0.12 * a(t, 0.5, 2), 0.4 * a(t, 0.7))).add("hrL", lambda t: (4 * a(t, 0.9, 2), 0, 4 * a(t, 0.8)))
    c.add("tail", lambda t: (5 * a(t, 0.6), 9 * a(t, 1.1), 14 * a(t, 1.5)))
    c.add("earL", lambda t: (0, 6 * bump(t % long, 1.3, 2.8, 0.2))).add("earR", lambda t: (0, 6 * bump(t % long, 4.3, 5.7, 0.2)))
    sniff(sniff(c, 1.55, 3, 1.0, long), 4.6, 2, 0.9, long)
    flick(flick(flick(c, "R", 0.9, 26, long), "L", 3.35, 30, long), "R", 5.75, 22, long)
    whip(whip(c, 2.9, 24, long), 5.3, -20, long)
    lids(c, (1.35, 1.5, 1.0), (3.0, 3.12, 1.0), (4.6, 5.5, 0.3), (5.7, 5.85, 1.0), loop=long)
    c.plant(-99, 1e6, CANE, lambda t: (0.8 * (a(t, 0.5, 2) - a(0, 0.5, 2)), -1.5 * (a(t, 0.2) - a(0, 0.2)), 0))  # на краях цикла — ровно отвесно
    return breath(c, 3.2)


# ── шаг
def walk(rig):
    """Королевский шаг: грудь колесом, подбородок вверх, посох переставляется вместе с левой ногой, тело оседает на каждую постановку."""
    base = of(STAND, torso=(6, 0, 0), move=(0, -20, 34), pel=(-4, 0, 0), neck=(-2, 0, 0), head=(-7, 0, 0), fing=0.16, tail=(0, 0, 0), high=130, robe=(3, 4))
    A = rig.pose(**of(base, aL=((250, 1676, 850), OL, (6, 0, -10))))
    B = rig.pose(**of(base, aL=((244, 1500, 838), OL, (-34, 0, -24)), fing=0.24))
    c = Clip(rig, "walk", "Шаг", PERIOD, A, loop=True)
    f = lambda t, late=0.0, n=1: TAU * n * (t / PERIOD - late)
    for ch in ("haL", "hrL", "poL"):
        c.rows[ch] = [(0.0, (A[ch] + B[ch]) / 2)]
        c.add(ch, lambda t, d=(A[ch] - B[ch]) / 2: d * math.cos(f(t, 0.06)))
    c.add("hip", lambda t: (0.5 * math.sin(f(t, 0.05)), -0.12 - 0.3 * math.cos(f(t, 0.09, 2)) - 0.05 * math.cos(f(t, 0.05, 4)), 0.14 * math.sin(f(t, 0.02, 2)) + SPEED * t))
    c.add("pel", lambda t: (1.2 * math.cos(f(t, 0.05, 2)), -9.0 * math.cos(f(t)), 3.6 * math.sin(f(t, 0.06))))
    c.add("chest", lambda t: (2.2 * math.cos(f(t, 0.12, 2)), 6.5 * math.cos(f(t, 0.05)), -4.2 * math.sin(f(t, 0.11))))
    c.add("head", lambda t: (1.8 * math.cos(f(t, 0.19, 2)), 1.5 * math.cos(f(t, 0.12)), -1.6 * math.sin(f(t, 0.17))))
    c.add("jaw", lambda t: 1.0).add("fing", lambda t: 0.06 * math.cos(f(t, 0.15)))
    c.add("tail", lambda t: (9 * math.sin(f(t, 0.12)), 13 * math.sin(f(t, 0.24)), 17 * math.sin(f(t, 0.36))))
    c.add("nose", lambda t: (-0.8 * (1 - math.cos(f(t, 0.1))), 0, 0))  # один слабый вдох за два шага
    for s in SIDES:
        c.add("sh" + s, lambda t: -0.12 * math.cos(f(t, 0.16, 2)))
        c.add("ear" + s, lambda t: (5 + 5 * math.cos(f(t, 0.16, 2)), 3 * math.cos(f(t, 0.22, 2))))
    c.shift = np.array([0, 0, SPEED])
    ahead = rig.at((0, 1462, 1184))[2]
    roll, land = 32, -15

    def legs(v, t):
        for s, off, x, yaw in (("L", 0.0, 98, 9), ("R", 0.5, -98, -9)):
            pos, turn = [], []
            for q in t:
                n = math.floor(q / PERIOD - off + 1e-9)
                u = q / PERIOD - off - n
                spot = rig.at((x, 1630, 1184)) * (1, 1, 0) + (0, 0, ahead + SPEED * PERIOD * (n + off))
                if u < DUTY:
                    p = land * (1 - smooth(u / 0.1)) if u < 0.1 else roll * smooth((u - 0.33) / (DUTY - 0.33)) ** 1.3 if u > 0.33 else 0.0
                    pos.append(rig.foot(s, spot, p, yaw))
                    turn.append((p, yaw, 0))
                else:
                    k = (u - DUTY) / (1 - DUTY)
                    a, b = rig.foot(s, spot, roll, yaw), rig.foot(s, spot + (0, 0, SPEED * PERIOD), land, yaw)
                    out = 0.3 * math.sin(math.pi * k) * (1 if s == "L" else -1)
                    pos.append(a + (b - a) * settle(k) + (out, 0.62 * math.sin(math.pi * k) ** 0.95, 0))
                    turn.append((roll + (land - roll) * smooth(k * 1.15) + 9 * math.sin(math.pi * min(k * 1.6, 1)) * smooth(k / 0.25), yaw, 0))
            v["ft" + s], v["fr" + s] = np.array(pos), np.array(turn)
    feet = c.feet

    def go(v, t):
        feet(v, t)
        legs(v, t)
    c.feet = go
    # посох: коснулся земли вместе с левой ногой, тело прошло мимо, вынесен вперёд
    hold, first = 0.56, rig.at((-262, 1330, 1240))
    phase = lambda t: divmod(t / PERIOD - 0.02, 1.0)

    def spot(t):
        n, u = phase(t)
        z = first + np.array([0, 0, SPEED * PERIOD * (n + 0.02)])
        if u <= hold:
            return z
        k = (u - hold) / (1 - hold)
        return z + np.array([-0.35 * math.sin(math.pi * k), 0.6 * math.sin(math.pi * k) ** 1.1, SPEED * PERIOD * settle(k)])

    def tilt(t):
        _, u = phase(t)
        w = u / hold if u <= hold else 1 - smooth((u - hold) / (1 - hold))
        return (-13 + 25 * w, -2.0, 0)
    c.canes.append((-99, 1e6, 0.1, 0.1, spot, tilt))
    return breath(c, PERIOD, 0.3)


# ── удары
def bite(rig):
    """Укус в броске: отпрянул, пасть распахнулась, бросок всем телом от посоха, зубы щёлкнули. Касание — 0,7 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "bite", "Укус в броске", 1.4, S, events={LEAD: 0.5, "зубы щёлкнули": 0.7})
    W = of(STAND, torso=(-17, 3, 16), move=(6, 40, 34), pel=(10, 0, -8), neck=(6, 0, -4), head=(8, 3, -12), jaw=10, brow=8, ears=(26, -8), fing=-0.3, pads=(0.6, 0.45),
           aL=((286, 1520, 760), (1.0, 0.1, -0.5), (-60, 10, -10)), tail=(16, 28, 40))
    c.key(0.16, rig.pose(**of(STAND, torso=(8, 0, 8), move=(4, 4, 32), head=(-6, 0, -13), brow=6)))
    c.key(0.4, rig.pose(**W)).key(0.5, rig.pose(**of(W, torso=(-20, 3, 17), move=(6, 48, 32), jaw=28)))
    c.key(0.61, rig.pose(**of(W, torso=(20, 0, 4), move=(2, -40, 48), pel=(-10, 0, 0), neck=(-6, 0, 0), head=(-22, 0, -2), jaw=42, aL=((292, 1590, 800), OL, (-20, 10, -10)))), wave=0.4)
    C = of(STAND, torso=(42, 0, -5), move=(0, -96, 74), pel=(-22, 0, 4), neck=(-8, 0, 0), head=(-20, 0, 2), jaw=1, brow=10, ears=(34, -10), fing=-0.3, pads=(0.4, 0.45),
           aL=((304, 1640, 800), (1.0, 0.2, -0.4), (20, -10, 0)), tail=(-10, -16, -24), high=150)
    c.key(0.67, rig.pose(**of(C, jaw=40)), only=("jaw",), wave=0.0)
    c.key(0.7, rig.pose(**C), wave=0.6)
    c.key(0.82, rig.pose(**of(C, torso=(44, 2, -8), move=(0, -98, 82), head=(-12, 6, 8), jaw=3)))
    c.key(0.94, rig.pose(**of(C, torso=(35, -2, -2), move=(0, -72, 70), head=(-18, -6, -6), jaw=7)), skip=("ha", "hr"))
    c.key(1.17, rig.pose(**of(STAND, torso=(12, 0, 5), move=(4, -22, 34), head=(-10, 0, -9), jaw=3, aL=((262, 1560, 850), OL, (-14, -10, -16)))))
    c.step("L", 0.4, 0.71, (118, 1462, 1184), 8, 0.7, 16, -10).step("L", 1.0, 1.34, FL, 10, 0.55, 12).tip("R", 0.5, 1.02, 26, 0.2, 0.3)
    c.plant(-1, 99, CANE, lean((0, (0, 0)), (0.42, (-8, 1)), (0.52, (-9, 1)), (0.74, (11, -3)), (0.95, (10, -3)), (1.3, (0, 0))))
    c.hit(0.71, 0.2, 2.0, 2.6).blink(0.74)
    return breath(sniff(flick(c, "L", 1.12, 24), 0.93, 1, 0.8), 1.4, 0.3)


def slam(rig):
    """Удар посохом о землю: замах из-за спины, шаг вперёд, навершие падает перед ним. Касание — 0,8 с."""
    S = rig.pose(**STAND)
    c = Clip(rig, "slam", "Удар посохом о землю", 1.4, S, events={LEAD: 0.6, "посох в землю": 0.8})
    c.key(0.15, rig.pose(**of(STAND, torso=(8, 2, 10), move=(4, -2, 34), head=(-6, 0, -14), brow=5)))
    W = of(STAND, torso=(-9, 6, -34), move=(-8, 22, 24), pel=(5, -4, 16), neck=(4, 0, 8), head=(-3, -4, 20), jaw=12, brow=8, ears=(10, -8), fing=-0.25, pads=(0.6, 0.7),
           aL=((214, 1396, 716), (1.0, 0.4, -0.2), (-78, 0, -10)), aR=((-286, 1700, 560), (-1.0, 0.2, 0.3), (-62, -14, -30)), tail=(24, 40, 58))
    c.key(0.27, rig.pose(**of(STAND, torso=(0, 3, -10), aR=((-272, 1560, 640), (-1.0, 0.0, 0.1), (-14, -4, -8)))), only=("ha", "hr", "po"), wave=0.0)
    c.key(0.47, rig.pose(**W)).key(0.56, rig.pose(**of(W, torso=(-12, 7, -38), move=(-8, 28, 22))))
    c.key(0.7, rig.pose(**of(W, torso=(12, 2, -4), move=(0, -16, 44), aL=((290, 1560, 760), (1.0, 0.1, -0.6), (-10, -20, 0)), aR=((-236, 1420, 560), (-1.0, 0.2, 0.0), (24, 0, -4)))), only=("ha", "hr", "po", "ps"), wave=0.0)
    C = of(STAND, torso=(35, 8, 20), move=(6, -50, 72), pel=(-20, -6, -12), neck=(-10, 0, 0), head=(-18, -4, -8), jaw=22, brow=10, ears=(16, 4), fing=-0.2, pads=(0.45, 0.45),
           aL=((306, 1640, 800), (0.9, 0.1, -0.6), (20, -40, 10)), tail=(10, 30, 56), high=150)
    C["aR"] = down(rig, C, (-138, 1334, 900), (-1.0, 0.1, -0.2), 17)
    c.key(0.8, rig.pose(**C), wave=0.6).key(0.9, rig.pose(**of(C, torso=(39, 9, 22), move=(6, -56, 82), jaw=12)), skip=("haR", "hrR", "poR"))
    c.key(0.97, rig.pose(**of(C, torso=(36, 8, 20), move=(6, -48, 76), jaw=8, head=(-20, -4, -8))))
    c.key(1.18, rig.pose(**of(STAND, torso=(14, 1, 8), move=(4, -16, 36), head=(-8, 0, -10), aR=((-250, 1440, 740), OR, (22, 0, 4)), aL=((270, 1610, 850), (1.0, 0.0, -0.6), (0, -20, -8)))))
    c.pin("R", 0.8, 0.98, 0.07, 0.2, *rig.held(rig.pose(**C), "R"))  # навершие лежит на земле, тело ещё оседает
    c.step("L", 0.34, 0.76, (122, 1470, 1184), 12, 0.95, 16, -10).step("L", 1.06, 1.38, FL, 10, 0.5, 12).tip("R", 0.62, 1.05, 18, 0.2, 0.28)
    c.plant(-1, 0.12, CANE, (0, 0, 0), 0.1, 0.16).plant(1.36, 99, CANE, (0, 0, 0), 0.16)
    c.hit(0.8, 0.26, 2.5).blink(0.82)
    return breath(c, 1.4, 0.3)


def hurt(rig):
    """Получил удар: голова отлетела, уши прижались, повис на посохе; ноги на месте."""
    S = rig.pose(**STAND)
    c = Clip(rig, "hit", "Получил удар", 0.42, S, wave=0.35, soft=0.6)
    c.key(0.1, rig.pose(**of(STAND, torso=(-10, 5, -5), move=(10, 22, 20), pel=(6, -3, 4), neck=(-6, 0, -8), head=(-12, 8, -16), jaw=16, lid=0.25, brow=-6, ears=(38, -10), fing=-0.3, sh=(0.25, 0.25),
                                      aL=((280, 1520, 800), OL, (-40, 0, -20)))))
    c.key(0.24, rig.pose(**of(STAND, torso=(9, -2, 8), move=(2, -6, 24), head=(2, -2, -8), jaw=4, brow=8, ears=(20, 0))))
    return c.plant(-1, 99, CANE, lean((0, (0, 0)), (0.12, (-6, 2)), (0.26, (3, -1)), (0.42, (0, 0))))


def victory(rig):
    """Победа: вскинул посох и надменно расхохотался, плечи ходят; посох с силой опущен на землю."""
    S = rig.pose(**STAND)
    c = Clip(rig, "victory", "Победа: посох вверх и хохот", 2.2, S)
    c.key(0.18, rig.pose(**of(STAND, torso=(11, 0, 8), move=(4, 0, 36), head=(4, 0, -10), lid=0.7)))
    U = of(STAND, torso=(-11, -6, 8), move=(10, 8, 10), pel=(7, 3, -6), neck=(-4, 0, -2), head=(-13, -3, -6), jaw=20, lid=0.7, brow=-2, ears=(-4, 12), fing=-0.3, pads=(0.64, 0.64), sh=(0.1, 0.1),
           aL=((352, 1560, 690), (0.5, -1.0, -0.6), (-150, 24, -20)), aR=((-304, 1500, 540), (-0.8, -0.6, -0.5), (-6, -9, 0)), tail=(-10, -26, -46), robe=(3, 4))
    c.key(0.5, rig.pose(**U)).key(1.45, rig.pose(**of(U, torso=(-9, -4, 3), head=(-10, 2, 4), move=(4, 6, 12), tail=(10, 24, 40))))
    c.key(1.78, rig.pose(**of(STAND, torso=(8, 1, 6), move=(4, 0, 30), jaw=5, aR=((-250, 1450, 720), OR, (4, -2, 0)), aL=((276, 1540, 830), OL, (-30, -10, -16)))))
    k = lambda t: bump(t, 0.52, 1.55, 0.18)
    ha = lambda t, late=0.0: math.sin(TAU * 2.9 * (t - 0.52 - late))
    c.add("chest", lambda t: (6.5 * ha(t) * k(t), 3 * math.sin(TAU * 0.9 * t) * k(t), 0)).add("hip", lambda t: (0.2 * math.sin(TAU * 0.9 * t) * k(t), -0.24 * ha(t, -0.03) * k(t) - 0.16 * k(t), 0))
    c.add("head", lambda t: (-7 * ha(t, 0.07) * k(t), 6 * math.sin(TAU * 0.9 * t) * k(t), 0)).add("jaw", lambda t: 8 * ha(t, 0.05) * k(t)).add("haL", lambda t: (0, 0.5 * ha(t, 0.06) * k(t), 0)).add("haR", lambda t: (0, 0.45 * ha(t, 0.05) * k(t), 0))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.18 * ha(t, 0.03) * k(t))
    c.plant(-1, 0.14, CANE, (0, 0, 0), 0.1, 0.2).plant(1.88, 99, CANE, (0, 0, 0), 0.16)
    c.step("L", 0.22, 0.5, (134, 1560, 1184), 14, 0.6, 12).step("L", 1.6, 1.88, FL, 10, 0.45, 10).hit(1.89, 0.16, 1.6).blink(1.9)
    return breath(flick(c, "R", 1.95, 26), 2.2, 0.4)


def defeat(rig):
    """Поражение: отшатнулся, упал на колено, повис на посохе, голова кружится; поднялся и снова задрал нос."""
    S = rig.pose(**STAND)
    c = Clip(rig, "defeat", "Поражение", 2.4, S)
    c.key(0.14, rig.pose(**of(STAND, torso=(-14, -5, -6), move=(8, 28, 22), pel=(8, 3, 6), neck=(-6, 0, -6), head=(-14, 6, -12), jaw=18, lid=0.25, brow=-6, ears=(38, -8), fing=-0.35,
                                       aL=((330, 1480, 720), (1.0, 0.1, -0.4), (-70, 10, 0)), sh=(0.3, 0.3))))
    c.key(0.46, rig.pose(**of(STAND, torso=(4, 6, 8), move=(10, 38, 48), pel=(0, -4, -4), neck=(4, 0, 0), head=(8, -6, 0), jaw=12, lid=0.5, brow=-5, ears=(30, 4), aL=((300, 1560, 800), OL, (-20, 0, -20)))))
    D = of(STAND, torso=(27, -8, 0), move=(-10, 26, 146), pel=(-18, 4, 0), neck=(8, 0, 0), head=(12, -6, -6), jaw=9, lid=0.35, brow=-5, ears=(24, 14), fing=0.2, high=76,
           aL=((196, 1470, 1000), OL, (-46, 0, -26)), tail=(12, 34, 60))
    c.key(0.86, rig.pose(**D)).key(1.5, rig.pose(**of(D, torso=(24, -5, 2), move=(-8, 24, 142))))
    c.key(1.9, rig.pose(**of(STAND, torso=(14, 2, 4), move=(2, 6, 58), head=(-4, 0, -8), lid=0.8, brow=4, aL=((254, 1520, 890), OL, (-20, -6, -16)))))
    c.key(2.14, rig.pose(**of(STAND, torso=(-3, 0, 6), move=(4, 2, 8), head=(-7, 0, -13), brow=4)))
    k = lambda t: bump(t, 0.92, 1.8, 0.3)
    c.add("head", lambda t: (5 * math.sin(TAU * 1.25 * t) * k(t), 10 * math.cos(TAU * 1.25 * t) * k(t), 8 * math.sin(TAU * 1.25 * t + 0.6) * k(t)))
    c.add("chest", lambda t: (1.5 * math.sin(TAU * 1.25 * t + 0.6) * k(t), 3 * math.cos(TAU * 1.25 * t + 0.5) * k(t), 3 * math.sin(TAU * 1.25 * t + 1.0) * k(t)))
    c.step("L", 0.42, 0.78, (124, 1500, 1184), 12, 0.5, 10).step("L", 1.84, 2.16, FL, 10, 0.5, 12).tip("R", 0.5, 1.6, 46, 0.32, 0.4)
    c.plant(-1, 99, CANE, lean((0, (0, 0)), (0.16, (-8, 3)), (0.5, (-5, 2)), (0.86, (-7, -2)), (1.5, (-6, -1)), (2.0, (0, 0))))
    c.hit(0.86, 0.16, 2.5).blink(1.2, 2.05)
    return breath(sniff(flick(c, "L", 2.12, 26), 1.93, 1, 0.85), 1.2, 0.7)


def roar(rig):
    """Рык: вдох с прогибом назад, грудь вперёд, посох и лапа вскинуты, пасть настежь, голова ведёт рык из стороны в сторону."""
    S = rig.pose(**STAND)
    c = Clip(rig, "roar", "Рык", 2.7, S, events={"рык": 0.85})
    c.key(0.2, rig.pose(**of(STAND, torso=(11, 0, 6), move=(4, 0, 34), head=(4, 0, -10), brow=6)))
    IN = of(STAND, torso=(-15, 0, 0), move=(0, 26, 22), pel=(11, 0, 0), neck=(4, 0, 0), head=(8, 0, -4), jaw=5, lid=0.4, brow=8, ears=(20, 0), fing=0.5, sh=(0.35, 0.35), pads=(0.5, 0.5),
            aL=((262, 1500, 800), (1.0, -0.2, -0.5), (-60, 10, -20)), aR=((-262, 1500, 700), (-1.0, -0.2, -0.4), (-6, -4, 0)))
    c.key(0.62, rig.pose(**IN)).key(0.74, rig.pose(**of(IN, torso=(-18, 0, 1), move=(0, 32, 18))))
    R = of(STAND, torso=(-6, 0, -4), move=(0, -24, 34), pel=(4, 0, 0), neck=(-6, 0, 0), head=(-14, 0, -4), jaw=36, brow=10, ears=(12, 16), fing=-0.35, pads=(0.72, 0.72), sh=(0.05, 0.05), robe=(4, 6),
           aL=((366, 1560, 640), (0.5, -1.0, -0.6), (-160, 24, -20)), aR=((-318, 1490, 620), (-0.6, -1.0, -0.6), (-8, -16, 0)), tail=(0, 24, 46))
    c.key(0.9, rig.pose(**of(R, torso=(17, 0, -6), move=(0, -50, 58), pel=(-12, 0, 2), head=(-30, 0, -4), jaw=38,
                             aL=((352, 1640, 740), (0.7, -0.5, -0.8), (-70, 10, -20)), aR=((-306, 1560, 690), (-0.8, -0.4, -0.7), (6, -14, 0)))), wave=0.6)
    c.key(1.38, rig.pose(**of(R, torso=(-13, 0, 4), move=(0, -12, 18), pel=(6, 0, 0), head=(-12, 0, -2), jaw=33)))
    c.key(1.88, rig.pose(**of(R, torso=(10, 0, -4), move=(0, -42, 50), pel=(-8, 0, 0), head=(-24, 0, -4), jaw=37)))
    c.key(2.3, rig.pose(**of(STAND, torso=(9, 0, 5), move=(4, -4, 34), head=(-6, 0, -10), jaw=6, aR=((-252, 1450, 735), OR, (2, -4, 0)), aL=((280, 1530, 820), OL, (-34, -6, -16)))))
    k = lambda t: bump(t, 0.85, 2.15, 0.25)
    w = lambda t, late=0.0: math.sin(TAU * (t - 0.85 - late) / 0.86)
    c.add("head", lambda t: (3 * math.sin(TAU * (t - 0.85) / 0.43) * k(t), 15 * w(t) * k(t), 6 * w(t, 0.1) * k(t))).add("chest", lambda t: (3.5 * math.sin(TAU * (t - 0.9) / 0.43) * k(t), 10 * w(t, 0.07) * k(t), -5 * w(t, 0.12) * k(t)))
    c.add("pel", lambda t: (0, 5 * w(t, 0.0) * k(t), 0)).add("hip", lambda t: (0.45 * w(t, 0.02) * k(t), -0.14 * math.sin(TAU * (t - 0.85) / 0.43) * k(t), 0))
    c.add("haL", lambda t: (0.25 * w(t, 0.2) * k(t), 0.4 * w(t, 0.2) * k(t), 0.4 * w(t, 0.16) * k(t))).add("haR", lambda t: (0.2 * w(t, 0.2) * k(t), -0.35 * w(t, 0.2) * k(t), 0.3 * w(t, 0.14) * k(t)))
    c.add("fing", lambda t: 0.12 * w(t, 0.1) * k(t)).add("nose", lambda t: (-3 * k(t), 0, 0)).add("tail", lambda t: (8 * w(t, 0.1) * k(t), 14 * w(t, 0.2) * k(t), 20 * w(t, 0.3) * k(t)))
    c.plant(-1, 0.16, CANE, (0, 0, 0), 0.1, 0.24).plant(2.42, 99, CANE, (0, 0, 0), 0.2)
    c.step("R", 0.2, 0.5, (-140, 1622, 1184), -20, 0.6, 12).step("L", 0.6, 0.9, (142, 1520, 1184), 20, 0.85, 16, -10).step("L", 2.1, 2.38, FL, 10, 0.5, 10).step("R", 2.3, 2.58, FR, -8, 0.45, 10)
    c.hit(0.9, 0.24, 2.5)
    return breath(c, 2.7, 0.3)


# ── сон
def asleep(rig):
    """Сон, цикл 7,2 с: на колене, повис на посохе; дышит глубоко, голова кивает, нос чуть поднимается на вдохе, во сне дёргаются ухо и кончик хвоста."""
    long, Z = 7.2, rig.pose(**SLEEP)
    c = Clip(rig, "sleep_idle", "Сон", long, Z, loop=True)

    def air(t, late=0.0):
        u = ((t - late) / 3.6) % 1.0
        return smooth(u / 0.42) if u < 0.42 else 1 - smooth((u - 0.42) / 0.52)
    c.add("chest", lambda t: (-4.2 * air(t), 0, 1.0 * math.sin(TAU * t / long))).add("head", lambda t: (-1.2 * air(t, 0.25) + 2.6 * air(t, 1.4), 2.4 * math.sin(TAU * t / long), 2.0 * math.sin(TAU * (t - 0.8) / long)))
    c.add("hip", lambda t: (0, 0.05 * air(t, 0.05), 0)).add("jaw", lambda t: 4 * (1 - air(t, 0.15))).add("fing", lambda t: 0.05 * air(t) + 0.12 * bump(t % long, 4.6, 5.0, 0.15))
    c.add("tail", lambda t: (0, 3 * math.sin(TAU * t / long), 5 * math.sin(TAU * (t - 0.8) / long)))
    for s in SIDES:
        c.add("sh" + s, lambda t: 0.3 * air(t, 0.05))
    c.add("nose", lambda t: (-1.8 * air(t, 0.1), 0, 0))  # один слабый вдох вместе с дыханием
    whip(whip(flick(flick(c, "L", 2.7, 24, long), "R", 5.2, 28, long), 3.2, 20, long), 5.6, -16, long)
    c.plant(-99, 1e6, CANE_Z, lambda t: (-24 + 0.8 * (air(t, 0.1) - air(0, 0.1)), -4 + 0.4 * math.sin(TAU * t / long), 0))
    c.pin("L", -1.0, 1e6, 0.1, 0.1, *rig.held(Z, "L"))
    return c


def wake(rig):
    """Пробуждение: нос и ухо дрогнули, глаз открылся, вскинул голову, подтянулся на посохе, встал и задрал нос."""
    Z, S = rig.pose(**SLEEP), rig.pose(**STAND)
    c = Clip(rig, "wake", "Просыпается и встаёт", 2.4, Z, S)
    c.key(0.2, rig.pose(**of(SLEEP, lid=0.0)), only=("lid", "chest", "head"))
    c.key(0.4, rig.pose(**of(SLEEP, torso=(12, -3, 3), neck=(4, 0, 6), head=(0, -2, 10), jaw=5, lid=0.7, brow=4, ears=(-6, 4), sh=(0.2, 0.2))), skip=("ha", "hr", "hip", "pel"))
    c.key(0.72, rig.pose(**of(SLEEP, torso=(8, -2, -3), neck=(2, 0, -6), head=(-6, 2, -16), jaw=2, lid=0.85, brow=6, ears=(-4, 2))), skip=("ha", "hr", "hip", "pel"))
    c.key(0.72, Z, only=("hip", "pel", "haL", "hrL", "poL"))
    G = of(STAND, torso=(30, -2, 2), move=(-4, -26, 104), pel=(-14, 0, 0), neck=(-6, 0, 0), head=(-18, 0, -4), jaw=4, brow=6, aL=((220, 1420, 940), OL, (-40, 0, -24)), aR=("cane", CANE_Z, (-14, -4, 0)), high=90, tail=(6, 20, 40))
    c.key(1.12, rig.pose(**G)).key(1.5, rig.pose(**of(G, torso=(16, 0, 4), move=(2, -14, 44), pel=(-8, 0, -2), head=(-12, 0, -8), aL=((250, 1500, 890), OL, (-20, -6, -18)), aR=((-250, 1410, 715), OR, (-7, -2, 0)))))
    c.key(1.88, rig.pose(**of(STAND, torso=(-6, 0, 5), move=(4, 6, 4), pel=(3, 0, -4), head=(-8, 0, -12), sh=(0.2, 0.2), brow=3)))
    c.key(2.12, rig.pose(**of(STAND, torso=(5, 0, 6), move=(4, -1, 18), head=(-4, 0, -13))))
    c.step("R", 0.92, 1.36, FR, -8, 0.45, 10).step("L", 1.36, 1.76, FL, 10, 0.5, 12)
    carry(c, 1.4, 1.93, CANE_Z, CANE, lean((0, (-24, -4)), (0.8, (-24, -4)), (1.2, (-13, -4)), (1.45, (-8, -3)), (1.93, (1, 0)), (2.3, (0, 0))))
    c.pin("L", -1.0, 0.8, 0.1, 0.3, *rig.held(Z, "L")).blink(0.58, 1.95).hit(1.95, 0.1, 1.2)
    c.knees = (0.9, 1.35)
    return breath(sniff(flick(flick(sniff(c, 0.06, 1, 0.6), "L", 0.12, 30), "R", 0.52, 26), 1.93, 1, 0.85), 2.4, 0.4)


def doze(rig):
    """Засыпание: зевнул, выставил посох, опустился на колено, повис на посохе, голова упала, глаза закрылись."""
    S, Z = rig.pose(**STAND), rig.pose(**SLEEP)
    c = Clip(rig, "fall_asleep", "Засыпает", 1.6, S, Z)
    c.key(0.22, rig.pose(**of(STAND, torso=(-6, 0, 6), move=(4, 4, 12), neck=(-4, 0, 0), head=(-14, 0, -8), jaw=26, lid=0.35, brow=-4, ears=(16, 8), aR=((-250, 1420, 740), OR, (-10, -2, 0)))))
    c.key(0.4, rig.pose(**of(STAND, torso=(6, 0, 4), move=(2, -4, 46), pel=(-4, 0, -2), head=(-4, 0, -6), jaw=10, lid=0.5, aR=((-240, 1400, 738), OR, (-18, -3, 0)))))
    G = of(SLEEP, torso=(20, -3, 3), move=(-4, -4, 104), neck=(4, 0, 0), head=(2, -2, -6), jaw=4, lid=0.5, ears=(10, 12))
    c.key(0.74, rig.pose(**G)).key(0.94, rig.pose(**of(SLEEP, torso=(21, -4, 3), neck=(6, 0, 0), head=(6, -5, -8), lid=0.4, move=(-6, 10, 130)))).key(1.22, rig.pose(**of(SLEEP, torso=(15, -4, 3), head=(8, -7, -9), lid=0.2)))
    c.step("L", 0.2, 0.52, Z["ftL"], 12, 0.5, 10).step("R", 0.4, 0.92, Z["ftR"], -6, 1.0, 30)
    carry(c, 0.04, 0.5, CANE, CANE_Z, lean((0, (0, 0)), (0.25, (3, 0)), (0.52, (-13, -3)), (0.95, (-25, -4)), (1.6, (-24, -4))))
    c.pin("L", 0.95, 99.0, 0.3, 0.1, *rig.held(Z, "L")).hit(0.86, 0.12, 2.0)
    c.knees = (0.4, 0.9)
    return breath(sniff(c, 1.08, 1, 0.5), 1.6, 0.4)


# ── дела в стойке
def smell(rig):
    """Принюхался: подался вперёд, два вдоха справа, пауза, два вдоха слева; фыркнул и отвернулся."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_sniff", "Принюхался", 3.4, S)
    A = of(STAND, torso=(13, 0, 2), move=(4, -22, 30), pel=(-8, 0, -2), neck=(-4, 0, 0), head=(-12, 0, -4), brow=-3, ears=(-6, 2), aL=((256, 1540, 850), OL, (-24, -10, -16)), fing=0.3)
    c.key(0.48, rig.pose(**of(A, head=(-13, 2, 6)))).key(0.86, rig.pose(**of(A, head=(-15, 4, 14), torso=(14, 1, 6)))).key(1.34, rig.pose(**of(A, head=(-14, 3, 17), torso=(15, 2, 8), move=(8, -24, 32))))
    c.key(1.72, rig.pose(**of(A, head=(-15, -4, -19), torso=(13, -2, -4), move=(-4, -24, 32)))).key(2.42, rig.pose(**of(A, head=(-13, -3, -23), torso=(15, -3, -6), move=(-6, -26, 34))))
    c.key(2.68, rig.pose(**of(STAND, torso=(9, 0, 4), move=(4, -10, 26), head=(4, 0, -14), jaw=8, lid=0.3, brow=5, ears=(20, 0))))  # фыркнул
    c.key(3.0, rig.pose(**of(STAND, torso=(-2, 0, 8), move=(4, 3, 9), head=(-8, 1, -7), lid=0.6, brow=3)))
    c.plant(-1, 99, CANE, lean((0, (0, 0)), (0.6, (4, 0)), (2.4, (4, 1)), (2.95, (-1, 0)), (3.35, (0, 0))))
    sniff(sniff(c, 0.5, 2, 1.1), 1.7, 2, 1.1)
    whip(flick(flick(c, "R", 0.7, 24), "L", 1.5, 28), 1.1, 24)
    return breath(alive(c.blink(1.48, 3.05)), 3.4, 0.6)


def crown(rig):
    """Поправил корону когтистой лапой: поднял лапу, наклонил голову к ней, дважды довернул корону, опустил лапу, вскинул подбородок."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_crown", "Поправил корону", 3.8, S)
    H = of(STAND, torso=(-1, 5, 2), move=(8, 4, 14), neck=(4, 3, 0), head=(4, 9, -4), lid=0.7, brow=-2, ears=(-14, 10), fing=0.0, pads=(0.48, 0.45), sh=(0.05, 0.0),
           aL=((128, 1530, 528), (1.0, -0.5, 0.2), (-168, 14, -24)))
    c.key(0.45, rig.pose(**of(STAND, torso=(1, 2, 4), aL=((250, 1450, 730), (1.0, -0.6, -0.2), (-90, 6, -20)), fing=-0.1)), only=("ha", "hr", "po", "ps"), wave=0.0)
    c.key(0.95, rig.pose(**H)).key(1.3, rig.pose(**of(H, fing=0.35, head=(4, 9, -5)))).key(2.0, rig.pose(**of(H, fing=0.35, head=(3, 8, -3), torso=(-2, 4, 2))))
    c.key(2.3, rig.pose(**of(H, fing=-0.1, head=(0, 5, -8), aL=((150, 1490, 530), (1.0, -0.5, 0.2), (-160, 14, -24)))))
    c.key(2.75, rig.pose(**of(STAND, torso=(0, 0, 6), move=(4, 2, 10), head=(-8, 0, -12), aL=((258, 1450, 760), (1.0, -0.5, -0.3), (-80, 0, -20)))), only=("ha", "hr", "po", "ps", "fing"), wave=0.0)
    c.key(2.9, rig.pose(**of(STAND, torso=(-5, 0, 8), move=(4, 6, 4), head=(-10, 0, -8), lid=0.6, brow=3)), skip=("ha", "hr", "po"))
    k = lambda t: bump(t, 1.3, 2.05, 0.12)
    fix = lambda t, late=0.0: math.sin(TAU * 2.3 * (t - 1.3 - late))
    c.add("head", lambda t: (0, 3.4 * fix(t) * k(t), -2.2 * fix(t) * k(t))).add("haL", lambda t: (0.09 * fix(t, 0.02) * k(t), 0.07 * fix(t, 0.1) * k(t), 0.06 * fix(t) * k(t))).add("hrL", lambda t: (0, 6 * fix(t) * k(t), 0))
    c.plant(-1, 99, CANE, lean((0, (0, 0)), (1.0, (-2, 2)), (2.1, (-2, 2)), (2.9, (-3, 0)), (3.6, (0, 0))))
    sniff(flick(flick(whip(c, 1.5, -24), "R", 1.75, 30), "L", 2.55, 26), 2.72, 2)
    return breath(alive(c.blink(0.9, 2.45)), 3.8, 0.6)


def tap(rig, roof=False):
    """Стукнул посохом о землю: приподнял, ударил, кисти подскочили; грозно уставился, пригнув голову.
    На крыше (roof) — посох поднят ниже и отклонён наружу: верх не выше, чем в стойке (решение владельца 2026-12-30, D142 п. 18)."""
    S = rig.pose(**STAND)
    c = Clip(rig, "roof_tap" if roof else "idle_tap", "Стукнул посохом о землю" + " на крыше" * roof, 3.2, S)
    c.key(0.62, rig.pose(**of(STAND, torso=(-6, -4, 4), move=(-2, 6, 4), pel=(4, 0, -2), head=(-8, -2, -12), sh=(0.05, 0.3), brow=4, lid=0.85, aR=((-246, 1462, 690), OR, (-3, 2, 0)))))
    c.key(0.78, rig.pose(**of(STAND, torso=(-8, -5, 4), move=(-4, 8, 2), pel=(5, 0, -2), head=(-9, -2, -12), sh=(0.05, 0.35), brow=5, aR=((-247, 1464, 678), OR, (-4, 2, 0)))))
    c.key(0.94, rig.pose(**of(STAND, torso=(13, 4, 8), move=(6, -8, 34), pel=(-8, 0, -4), head=(-4, 0, -14), brow=9, jaw=6, ears=(14, 0))), wave=0.4)
    c.key(1.12, rig.pose(**of(STAND, torso=(16, 4, 8), move=(6, -10, 40), pel=(-8, 0, -4), neck=(2, 0, 0), head=(-6, 0, -16), brow=10, jaw=3, ears=(10, 2))))
    c.key(1.95, rig.pose(**of(STAND, torso=(13, 2, 2), move=(2, -12, 34), pel=(-6, 0, -2), neck=(2, 0, 0), head=(-4, 0, 8), brow=10, jaw=5, ears=(6, 4))))
    c.key(2.45, rig.pose(**of(STAND, torso=(-1, 0, 6), move=(4, 0, 10), head=(-8, 0, -8), brow=3)))
    if roof:
        up, foot = (lambda t: 0.5 * smooth((t - 0.2) / 0.5) * (1 - smooth((t - 0.8) / 0.13) ** 1.5)), rig.at(CANE)
        c.canes.append((-1, 1e6, 0.1, 0.1, lambda t: foot + (0, up(t), 0), lean((0.1, (0, 0)), (0.72, (7, -13)), (0.8, (7, -13)), (0.94, (0, 0)), (1.2, (5, -2)), (1.95, (5, -1)), (2.7, (0, 0)))))
    else:
        c.plant(-1, 0.2, CANE, (0, 0, 0), 0.1, 0.3).plant(0.93, 99, CANE, lean((0.93, (0, 0)), (1.2, (5, -2)), (1.95, (5, -1)), (2.7, (0, 0))), 0.1)
    c.hit(0.94, 0.2, 2.2)
    sniff(flick(flick(c, "L", 0.97, 34), "R", 1.0, 30), 1.36, 2)
    return breath(alive(whip(c, 0.98, 30).blink(0.97, 2.3)), 3.2, 0.6)


def toss(rig):
    """Отбросил плащ плечом и огляделся свысока: плечо назад и вперёд, плащ взлетел и лёг, медленный взгляд поверх голов."""
    S = rig.pose(**STAND)
    c = Clip(rig, "idle_cape", "Отбросил плащ и огляделся свысока", 4.2, S)
    c.key(0.4, rig.pose(**of(STAND, torso=(9, 3, -12), move=(8, -4, 28), pel=(-5, 0, 6), head=(-4, 2, 2), sh=(-0.1, 0), aL=((240, 1480, 860), OL, (-24, -6, -20)), fing=0.4)))
    c.key(0.72, rig.pose(**of(STAND, torso=(-4, -5, 27), move=(0, 6, 8), pel=(4, 0, -14), head=(-6, -4, -20), sh=(0.35, 0.05), pads=(0.7, 0.45), brow=3, fing=-0.2,
                              aL=((318, 1700, 780), (1.0, 0.3, -0.2), (26, -30, 20)))), wave=0.7)
    c.key(1.12, rig.pose(**of(STAND, torso=(-3, 0, 14), move=(4, 4, 8), pel=(3, 0, -8), head=(-9, 0, -8), aL=((262, 1610, 850), OL, (0, -14, -6)))))
    LOOK = of(STAND, torso=(-5, 2, 13), move=(9, 4, 8), pel=(4, -1, -8), neck=(-2, 0, 4), head=(-13, 3, 20), lid=0.5, brow=2, ears=(4, 6))
    c.key(1.6, rig.pose(**LOOK)).key(2.15, rig.pose(**of(LOOK, torso=(-4, 2, 15), head=(-12, 4, 25))))
    c.key(2.85, rig.pose(**of(LOOK, torso=(-6, -2, -2), move=(-3, 4, 8), pel=(4, 1, 0), neck=(-2, 0, -4), head=(-14, -3, -26)))).key(3.3, rig.pose(**of(LOOK, torso=(-5, -2, -4), move=(-4, 3, 9), pel=(4, 1, 0), head=(-12, -4, -29), lid=0.45)))
    c.add("robe", lambda t: (16 * bump(t, 0.56, 1.0, 0.16, 0.5), 10 * bump(t, 0.66, 1.15, 0.2, 0.5)))
    c.plant(-1, 99, CANE, lean((0, (0, 0)), (0.42, (2, -2)), (0.76, (-3, 2)), (1.6, (-1, 1)), (2.9, (-1, -1)), (3.9, (0, 0))))
    sniff(sniff(flick(flick(c, "R", 1.25, 26), "L", 2.5, 28), 1.6, 2), 2.9, 2, 0.9)
    return breath(alive(whip(whip(c, 0.7, 30), 2.6, -26).blink(1.3, 2.45, 3.7)), 4.2, 0.6)


MAKE = {"sleep_idle": asleep, "wake": wake, "combat_idle": idle, "walk": walk, "bite": bite, "slam": slam, "hit": hurt, "victory": victory, "defeat": defeat, "roar": roar, "fall_asleep": doze,
        "idle_sniff": smell, "idle_crown": crown, "idle_tap": tap, "idle_cape": toss, "roof_tap": partial(tap, roof=True)}
ENDS = {"wake": ("sleep", "stand"), "fall_asleep": ("stand", "sleep")}
LOOPS = {"combat_idle": 6.4, "sleep_idle": 7.2, "walk": PERIOD}
FEET_CH = {k + t for k in ("ft", "fr", "kn") for t in SIDES}
ATTACK = {"bite": "bite", "swipe": "slam"}  # вид выпада в игре → клип


def turn(job):
    """Один клип 60 к/с без сведения краёв: считается отдельным процессом. job — (имя, каналы общих поз): у циклов каналы их первого кадра в ответе."""
    name, common = job
    rig = King()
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
        js, note = ring(rig, js, n * (turns - 2), n)
        return js if name == "walk" else replant(rig, js, c.canes), note, {k: v[n * (turns - 2)] for k, v in c.v.items()}
    return c.frames(), None, None


def make(only=(), workers=8):
    """Клипы (все или only): {имя: кадры 60 к/с}, описания, остатки на стыках."""
    names = [n for n in MAKE if not only or n in only]
    jobs = list(dict.fromkeys(["combat_idle", "sleep_idle", *names]))
    with ProcessPoolExecutor(min(workers, len(jobs))) as pool:
        got = dict(zip(jobs[:2], pool.map(turn, [(n, None) for n in jobs[:2]])))
        common = {"stand": got["combat_idle"][2], "sleep": got["sleep_idle"][2]}
        got |= dict(zip(jobs[2:], pool.map(turn, [(n, common) for n in jobs[2:]])))
    rig = King()
    keys = {"stand": got["combat_idle"][0][0], "sleep": got["sleep_idle"][0][0]}
    full, notes = {}, {}
    for n in names:
        js, note, _ = got[n]
        if n not in LOOPS:
            a, b = ENDS.get(n, ("stand", "stand"))
            js, note = meet(rig, js, keys[a], keys[b], 0.12 if n == "hit" else 0.3)
            js = replant(rig, js, MAKE[n](rig).canes)
        full[n], notes[n] = js, note
    return rig, full, notes, {n: MAKE[n](rig) for n in names}


# ── замеры D142 п. 14
QUICK = ("Eyelids", "FingersL", "EarL", "EarR")  # крысиные мелочи: быстрые нарочно
# своя норма носа и челюсти (владелец 2026-12-31): без неё дрожь носа шесть раз в секунду проверка пропустила
NOSE_FAST = 2.0  # градусов за кадр при 30 к/с
NOSE_TURN, JAW_TURN = 0.13, 0.15  # секунд между разворотами, не меньше: чаще — уже дрожь


def turns(row, least=0.25):
    """Где дорожка разворачивается: кадры вершин и впадин глубже least градусов."""
    out, top, way = [], 0, 0
    for i, v in enumerate(row):
        if way >= 0 and v > row[top] or way <= 0 and v < row[top]:
            if way == 0 and abs(v - row[0]) > least:
                way = 1 if v > row[0] else -1
            if way:
                top = i
        elif way and abs(v - row[top]) > least:
            out.append(top)
            top, way = i, -way
    return out


def twitch(js, clip, loop, hits):
    """Нос и челюсть против своей нормы: список нарушений."""
    bad = []
    js = js[:-1] * 2 + js[:1] if loop else js
    nose = np.array([log(j["Head"][1].T @ j["Nose"][1]) for j in js])
    jaw = np.array([pitch_of(j["Head"][1].T @ j["Jaw"][1]) for j in js])
    fast = max(float(np.linalg.norm(b - a)) for a, b in zip(nose, nose[2:]))
    if fast > NOSE_FAST:
        bad.append(f"нос {fast:.1f}° за кадр")
    if nose[:, 0].max() > 0.1 or np.abs(nose[:, 1:]).max() > 0.1:
        bad.append(f"нос ниже покоя на {nose[:, 0].max():.1f}°, вбок {np.abs(nose[:, 1:]).max():.1f}°")
    for name, row, least, deep in (("нос", nose[:, 0], NOSE_TURN, 0.25), ("челюсть", jaw, JAW_TURN, 0.8)):
        at = [i / FPS for i in turns(row, deep)]
        at = [x for x in at if not any(-0.2 < x - h < 0.12 for h in hits)]
        near = min((b - a for a, b in zip(at, at[1:])), default=9.0)
        if near < least - 1e-6:
            bad.append(f"{name}: между разворотами {near:.2f} с")
    head = np.array([pitch_of(j["Head"][1]) for j in js])
    for a, _ in clip.sniffs:  # один вдох — одно движение носа и головы
        i, k = int(a * FPS), int((a + INHALE) * FPS) + 1
        for name, row in (("нос", nose[:, 0]), ("голова", head)):
            n = len(turns(row[i:k]))
            if n > 2:
                bad.append(f"{name}: {n} разворотов за вдох в {a:.2f} с")
    return bad


def jerks(mats, most=9.0):
    """Кадры, где скорость поворота меняется рывком, градусы за кадр."""
    v = [np.zeros(3)] + [log(b @ a.T) for a, b in zip(mats, mats[1:])]
    return [(i, round(float(np.linalg.norm(v[i] - v[i - 1])), 1)) for i in range(2, len(v)) if np.linalg.norm(v[i] - v[i - 1]) > most]


def slides(rig, js, walk=0.0):
    """Самый длинный путь по земле за одну опору, стады: стопы (по нижней точке подошвы) и низ посоха (C)."""
    out = {}
    for s, name in (("L", "FootL"), ("R", "FootR"), ("C", "Scepter")):
        far, run, flat = 0.0, 0.0, rig.hull[name]
        if s == "C":
            flat = flat[flat[:, 1] < flat[:, 1].min() + 0.03].mean(0)[None]
        for i in range(1, len(js)):
            a, b = js[i - 1][name], js[i][name]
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
    swing = clip.events.get(LEAD, 9.0)  # резко — только сам выпад: от его начала до касания
    bad = {}
    for k in rig.order:
        rows = [j[k][1] for j in js] + ([js[1][k][1], js[2][k][1]] if loop else [])
        far = [(i, v) for i, v in jerks(rows) if k not in QUICK and not any(min(-0.07, swing - h) < i / FPS - h < 0.09 for h in hits)]
        if far:
            bad[k] = max(far, key=lambda q: q[1])
    deep = min((round(rig.low(j, k), 2), k, round(i / FPS, 2)) for i, j in enumerate(js) for k in rig.order)
    bend = [pitch_of(j["Cape"][1].T @ j[k][1]) for j in js for k in HEM]
    nose = twitch(js, clip, loop, hits)
    row = dict(name=name, title=clip.title, nose=nose, long=round((len(js) - 1) / FPS, 2), jerks=bad, slide=slides(rig, js, SPEED if name == "walk" else 0.0), still=still(rig, js, loop), deep=deep, bend=[round(min(bend)), round(max(bend))], seam=note)
    print(f"KING {name:12s} {row['long']:.2f} с · рывки {bad or 'нет'} · скольжение {row['slide']} · замер {row['still']} с · ниже всего {deep} · сгиб плаща {row['bend']} · стык {note} · нос и челюсть {nose or 'в норме'}")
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
        print("KING кадры", path, {n: len(js) for n, js in full.items()})


if __name__ == "__main__":
    main()
