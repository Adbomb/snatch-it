"""Гибкий пёс (D142 п. 11) вне боя: клипы для игры — сон, пробуждение, стойка, шаг, два удара, получил удар, победа,
поражение, засыпание — и пять случайных дел в стойке (принюхался, зевнул, почесался, рыкнул, отряхнулся).
Основа — прежние клипы (fist_clips.py): их позы, время ударов и места опор; поверх — слои живого тела (dog_flex_fight.play).
Стык клипов — по общим позам: стойка — первый кадр её цикла, сон — первый кадр сна. Пишет Config/Boss1Dog2Rig.luau и
Config/Boss1Dog2Clips/ (руками не править).
Запуск: python scripts/bosses2/dog_flex_life.py [--check] [--show кадры.json] [клип…]
Зависит от: beast.py, dog_flex_fight.py (сборка кадра из слоёв), fist_clips.py (позы, прежние клипы, запись).
"""

import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fist_clips as C  # noqa: E402
from beast import FPS, Beast, exp, log, mixr, quat, smooth, speeds, still  # noqa: E402
from dog_flex_fight import SCALE, Base, clicks, play  # noqa: E402
from fist_rig import Rig  # noqa: E402

TAU = 2 * math.pi


class Loop(Base):
    """Основа кадра — клип прежнего скелета (поза или шаг), место кулаков и ступней — из него же."""

    def __init__(self, rig, js, lids, walk=0.0):
        n = len(js)
        go = np.array([0.0, 0.0, walk / FPS * SCALE])  # шаг: тело едет вперёд, опоры стоят
        js = [{k: (p * SCALE + go * i, m) for k, (p, m) in j.items()} for i, j in enumerate(js)]
        d = {"frames": np.arange(n), "js": js, "lids": 1 - np.asarray(lids, float), "hold": {}, "stands": {}, "sides": {}, "tips": {}, "size": np.ones(n)}
        for up, low in rig.limbs:
            key = up[0] + up[-1]
            deep = np.array([rig.low(j, low, SCALE) for j in js])
            tip = np.array([rig.tip_at(j, low, SCALE) for j in js])
            slide = np.linalg.norm(np.gradient(tip[:, [0, 2]], axis=0), axis=1) if n > 1 else np.zeros(n)
            down = (deep < 0.12) & (slide < 0.06)
            runs, i = [], 0
            while i < n:
                if down[i]:
                    a = i
                    while i + 1 < n and down[i + 1]:
                        i += 1
                    runs.append((key, a, i, True))
                i += 1
            d["stands"][key], d["hold"][key] = runs, down.astype(float)
            side = []
            for j in js:
                a, b = j[up][0], j[low][0]
                e = rig.tip_at(j, low, SCALE)
                way = (e - a) / np.linalg.norm(e - a)
                side.append((b - a) - way * ((b - a) @ way))
            d["sides"][key] = np.array(side)
            d["tips"][key] = (None, None, rig.read({k: (p / SCALE, m) for k, (p, m) in js[0].items()}, up, low)[2])
        self.d, self.frames, self.old = d, d["frames"], Beast("Boss1Dog2Flex", "Boss1Dog2")


def lift(base, key, a, b):
    """Опора key на время a…b секунд отпущена: рука занята."""
    out = []
    for k, u, v, one in base.d["stands"][key]:
        for p, q in ((u, min(v, int(a * FPS))), (max(u, int(b * FPS)), v)):
            if q - p > 2:
                out.append((k, p, q, one))
    base.d["stands"][key] = out


def bump(t, a, b, rise=0.3):
    return smooth((t - a) / rise) * (1 - smooth((t - b + rise) / rise))


def stance():
    """Стойка, цикл 5,2 с: дышит, переносит вес с кулака на кулак, осматривается, виляет обрубком, дёргает ухом."""
    return dict(drive=lambda t: (0, 5.5 * math.sin(TAU * t / 5.2), 5.0 * math.sin(TAU * t / 2.6)),
                head=lambda t: (3 * math.sin(TAU * t / 2.6), 27 * math.sin(TAU * t / 5.2), 5 * math.sin(TAU * t / 5.2)),
                jaw=lambda t: 3 * max(0, math.sin(TAU * t / 2.6)), lids=lambda t: 1 - bump(t % 5.2, 1.4, 1.66, 0.1),
                spine=lambda t: 5 * math.sin(TAU * t / 2.6), x=lambda t: 0.85 * math.sin(TAU * t / 2.6), ears=lambda t: 6 * math.sin(TAU * t / 1.7333),
                flickL=lambda t: 30 * bump(t % 5.2, 2.0, 2.24, 0.1), flickR=lambda t: 28 * bump(t % 5.2, 4.1, 4.35, 0.1),
                tail=lambda t: (4 * math.sin(TAU * t / 2.6), 17 * math.sin(TAU * t / 1.7333), 0), breath=(1 / 2.6, [(0.0, 0.6), (99.0, 0.6)]))


# ── случайные дела в стойке: начинаются и кончаются стойкой, кулаки и ступни на тех же местах
def sniffing():
    """Принюхался: морду вниз, короткие вдохи, повёл в сторону и вернулся."""
    k = lambda t: bump(t, 0.1, 2.3, 0.5)
    return dict(drive=lambda t: (6 * k(t), 9 * math.sin(TAU * t / 2.4) * k(t), 5 * math.sin(TAU * t / 2.4) * k(t)), spine=lambda t: -7 * k(t), y=lambda t: -0.9 * k(t),
                x=lambda t: 0.7 * math.sin(TAU * t / 2.4) * k(t),
                head=lambda t: ((20 + 3.4 * max(0, math.sin(TAU * 3.4 * t))) * k(t), 26 * math.sin(TAU * t / 2.4) * k(t), 5 * math.sin(TAU * t / 1.2) * k(t)),
                jaw=lambda t: -8 * k(t), ears=lambda t: -14 * k(t), flickL=lambda t: 26 * bump(t, 1.2, 1.42, 0.1), tail=lambda t: (8 * k(t), 16 * math.sin(TAU * t / 1.2) * k(t), 0))


def yawning():
    """Зевнул: прогнулся, морду вверх и набок, пасть настежь, глаза закрыл; потом чмокнул."""
    k = lambda t: bump(t, 0.05, 2.0, 0.55)
    after = lambda t: bump(t, 1.75, 2.3, 0.2)
    return dict(drive=lambda t: (-8 * k(t) + 4 * after(t), 6 * math.sin(TAU * t / 2.4) * k(t), 5 * k(t)), spine=lambda t: 13 * k(t) - 6 * after(t), y=lambda t: 0.45 * k(t) - 0.5 * after(t),
                head=lambda t: (-22 * k(t) + 9 * after(t), 10 * math.sin(TAU * t / 2.4) * k(t), 9 * k(t)), jaw=lambda t: 29 * bump(t, 0.35, 1.8, 0.5) + 7 * bump(t, 2.0, 2.2, 0.1),
                lids=lambda t: 1 - 0.95 * bump(t, 0.5, 1.75, 0.3), ears=lambda t: 18 * k(t), tail=lambda t: (14 * k(t), 0, 0))


def itching():
    """Почесал кулаком щёку: подставил морду, прищурился, встал на кулак обратно."""
    k = lambda t: bump(t, 0.05, 2.2, 0.42)
    rub = lambda t: math.sin(TAU * 3.0 * t)
    return dict(drive=lambda t: (4 * k(t), 6 * k(t), -9 * k(t)), spine=lambda t: (4 + 2.5 * rub(t)) * k(t), x=lambda t: 1.0 * k(t),
                head=lambda t: (7 * k(t), 9 * k(t), -(17 + 5 * rub(t)) * k(t)), jaw=lambda t: 5 * k(t), lids=lambda t: 1 - 0.5 * k(t), ears=lambda t: 6 * k(t),
                flickR=lambda t: 22 * bump(t, 1.95, 2.2, 0.1), tail=lambda t: (0, 20 * math.sin(TAU * 1.5 * t) * k(t), 0),
                FR=lambda t: np.array([1.15 + 0.12 * rub(t), 3.5 + 0.55 * rub(t), 0.75]) * bump(t, 0.05, 2.1, 0.42))


def growling():
    """Рыкнул дважды: сжался, подался вперёд, оскалился."""
    a, b, c, d = (lambda t: bump(t, 0.0, 0.42, 0.2)), (lambda t: bump(t, 0.36, 0.8, 0.14)), (lambda t: bump(t, 0.74, 1.04, 0.14)), (lambda t: bump(t, 0.98, 1.5, 0.16))
    return dict(drive=lambda t: (8 * a(t) - 8 * b(t) + 7 * c(t) - 9 * d(t), 4 * b(t) - 5 * d(t), 0), spine=lambda t: -10 * a(t) + 9 * b(t) - 8 * c(t) + 10 * d(t),
                y=lambda t: -0.7 * a(t) - 0.5 * c(t), z=lambda t: 0.8 * b(t) + 0.9 * d(t), jaw=lambda t: -10 * a(t) + 22 * b(t) - 8 * c(t) + 24 * d(t),
                head=lambda t: (11 * a(t) - 13 * b(t) + 9 * c(t) - 14 * d(t), 7 * b(t) - 10 * d(t), 3 * d(t) * math.sin(TAU * 5 * t)),
                ears=lambda t: 24 * bump(t, 0.25, 1.6, 0.18), tail=lambda t: (12 * b(t) + 12 * d(t), 0, 0))


def walking(period):
    """Шаг: таз и плечи качаются навстречу, спина гнётся вбок, голова держит цель."""
    a = lambda t, late=0.0: TAU * (t / period - late)
    return dict(land=17, wait=0.0, drive=lambda t: (2.6 * math.cos(2 * a(t, 0.05)), 5.5 * math.sin(a(t)), -5.0 * math.cos(a(t))),
                spine=lambda t: 5.0 * math.cos(2 * a(t, 0.12)), y=lambda t: 0.34 * math.cos(2 * a(t, 0.02)), x=lambda t: 0.5 * math.sin(a(t, 0.12)),
                head=lambda t: (-3.0 * math.cos(2 * a(t, 0.16)) + 2, -3.0 * math.sin(a(t)) + 7 * math.sin(TAU * t / 3.7), 4 * math.cos(a(t))),
                jaw=lambda t: 4 + 4 * math.cos(2 * a(t, 0.2)), ears=lambda t: 8 * math.cos(2 * a(t, 0.25)),
                tail=lambda t: (6 * math.cos(2 * a(t, 0.2)), 20 * math.sin(a(t, 0.2)), 0))


WAKE = dict(
    fold=0.0,
    drive=[(0, (0, 0, 0)), (0.5, (-6, 0, 3)), (0.95, (4, 5, -4)), (1.35, (-8, -7, 5)), (1.75, (7, 5, -3)), (2.1, (-3, 0, 0)), (2.4, (0, 0, 0))],
    spine=[(0, 0), (0.5, 7), (0.95, -5), (1.38, 13), (1.72, -9), (2.08, 4), (2.4, 0)], y=[(0, 0), (0.5, 0.8), (0.95, 0.1), (1.35, 0.4), (1.7, -0.7), (2.4, 0)],
    head=[(0, (0, 0, 0)), (0.45, (-6, 6, 5)), (0.85, (3, -9, -6)), (1.3, (-9, 6, 4)), (1.7, (8, 0, 0)), (2.15, (-4, 0, 0)), (2.4, (0, 0, 0))],
    shake=dict(freq=4.0, on=[(0, 0), (1.5, 0), (1.72, 1), (1.95, 1), (2.25, 0), (2.4, 0)], head=20, chest=4, pelvis=4, tail=14, wave=0.05),
    jaw=[(0, 0), (0.4, 4), (0.72, 24), (0.98, 6), (1.4, 0), (2.4, 0)], ears=[(0, 0), (0.7, 12), (1.2, -6), (1.7, 10), (2.4, 0)],
    flickL=[(0, 0), (0.14, 0), (0.24, 32), (0.38, 0), (2.4, 0)], flickR=[(0, 0), (0.44, 0), (0.54, 30), (0.68, 0), (2.4, 0)],
    tail=[(0, (0, 0, 0)), (0.9, (6, 12, 0)), (1.35, (10, -14, 0)), (1.8, (-4, 12, 0)), (2.15, (0, -6, 0)), (2.4, (0, 0, 0))], knock=[(1.52, 3, 0.35, -4)])

SLAM = dict(  # тело сжалось, выпрямилось от таза, рухнуло; удар — 0,8 с
    drive=[(0, (0, 0, 0)), (0.17, (8, 0, 0)), (0.5, (-13, 0, 0)), (0.64, (-9, 0, 0)), (0.8, (15, 0, 0)), (0.98, (9, 0, 0)), (1.2, (-5, 0, 0)), (1.45, (0, 0, 0))],
    spine=[(0, 0), (0.17, -11), (0.56, 20), (0.8, -15), (0.98, -6), (1.22, 6), (1.45, 0)], head=[(0, (0, 0, 0)), (0.2, (8, 0, 0)), (0.55, (-11, 0, 0)), (0.8, (9, 0, 0)), (1.05, (-5, 5, 4)), (1.45, (0, 0, 0))],
    jaw=[(0, 0), (0.55, 8), (1.2, 4), (1.45, 0)], ears=[(0, 0), (0.5, 16), (0.8, -8), (1.1, 10), (1.45, 0)],
    tail=[(0, (0, 0, 0)), (0.5, (-12, 0, 0)), (0.85, (18, 0, 0)), (1.15, (-6, 8, 0)), (1.45, (0, 0, 0))], knock=[(0.8, 7, 0.8, -8)], hits=((0.8, 0.0),))

SWIPE = dict(  # замах от таза вправо, кулак приходит последним, тело уходит за ударом; удар — 0,65 с
    drive=[(0, (0, 0, 0)), (0.12, (3, 5, -2)), (0.38, (-3, -13, 6)), (0.62, (6, 17, -8)), (0.8, (4, 13, -6)), (1.0, (-2, -3, 2)), (1.2, (0, 0, 0))],
    spine=[(0, 0), (0.38, 11), (0.64, -11), (0.85, -4), (1.05, 4), (1.2, 0)], z=[(0, 0), (0.38, -0.5), (0.66, 0.8), (0.9, 0.3), (1.2, 0)],
    head=[(0, (0, 0, 0)), (0.38, (5, 10, 4)), (0.65, (-6, -10, -5)), (0.9, (3, 4, 2)), (1.2, (0, 0, 0))], jaw=[(0, 0), (0.38, -6), (0.65, 8), (1.2, 0)],
    ears=[(0, 0), (0.4, 12), (0.7, -8), (1.0, 6), (1.2, 0)], tail=[(0, (0, 0, 0)), (0.4, (0, 20, 0)), (0.7, (4, -24, 0)), (1.0, (0, 8, 0)), (1.2, (0, 0, 0))],
    knock=[(0.65, 3, 0.2, -4)], hits=((0.65, 0.0),))

HIT = dict(
    drive=[(0, (0, 0, 0)), (0.09, (-10, 7, 5)), (0.23, (6, -4, -3)), (0.42, (0, 0, 0))], spine=[(0, 0), (0.09, 10), (0.24, -7), (0.42, 0)],
    head=[(0, (0, 0, 0)), (0.1, (-10, -12, 8)), (0.25, (7, 6, -4)), (0.42, (0, 0, 0))], ears=[(0, 0), (0.12, 14), (0.42, 0)], tail=[(0, (0, 0, 0)), (0.12, (10, 14, 0)), (0.42, (0, 0, 0))],
    hits=((0.0, 0.06),))

VICTORY = dict(  # два лая всем телом, вдох с прогибом назад, рёв: голова ведёт его из стороны в сторону, плечи ходят
    drive=[(0, (0, 0, 0)), (0.07, (6, 0, 0)), (0.18, (-9, 3, 0)), (0.33, (6, 0, 0)), (0.45, (-9, -3, 0)), (0.66, (10, 0, 0)), (0.98, (-12, 0, 0)), (1.2, (3, 7, 6)), (1.44, (-2, -8, -7)), (1.68, (3, 7, 6)), (1.95, (5, 0, 0)), (2.2, (0, 0, 0))],
    spine=[(0, 0), (0.07, -8), (0.18, 10), (0.33, -8), (0.45, 10), (0.66, -17), (0.98, 21), (1.2, 12), (1.44, 21), (1.68, 12), (1.98, -9), (2.2, 0)],
    head=[(0, (0, 0, 0)), (0.66, (10, 0, 0)), (0.96, (-12, 0, 0)), (1.18, (4, 15, 8)), (1.42, (0, -17, -9)), (1.66, (4, 14, 8)), (1.95, (5, 0, 0)), (2.2, (0, 0, 0))],
    FL=[(0, (0, 0, 0)), (0.8, (0, 0, 0)), (1.05, (0.5, 0.6, 0.1)), (1.3, (0.1, -0.4, 0.4)), (1.55, (0.6, 0.6, 0)), (1.8, (0, 0, 0)), (2.2, (0, 0, 0))],
    FR=[(0, (0, 0, 0)), (0.8, (0, 0, 0)), (1.1, (-0.1, -0.4, 0.4)), (1.36, (-0.6, 0.6, 0)), (1.6, (-0.1, -0.4, 0.3)), (1.8, (0, 0, 0)), (2.2, (0, 0, 0))],
    ears=[(0, 0), (0.1, -6), (0.2, 14), (0.34, -4), (0.47, 14), (0.66, -6), (1.0, 18), (1.7, 14), (2.0, 0), (2.2, 0)],
    tail=[(0, (0, 0, 0)), (0.2, (8, 18, 0)), (0.45, (8, -18, 0)), (0.7, (-12, 0, 0)), (1.0, (16, 12, 0)), (1.3, (6, -18, 0)), (1.6, (8, 18, 0)), (1.95, (-6, 0, 0)), (2.2, (0, 0, 0))],
    knock=[(2.02, 5, 0.6, -6)], hits=((0.18, 0.0), (0.45, 0.0)))

DEFEAT = dict(  # отшатнулся, осел, голова кружится — плывёт всё тело, встряхнулся и поднялся
    drive=[(0, (0, 0, 0)), (0.13, (-11, 9, 7)), (0.45, (6, -5, -4)), (0.75, (6, 0, 0)), (1.1, (3, 9, 7)), (1.45, (7, -9, -7)), (1.78, (3, 5, 3)), (2.08, (-5, 0, 0)), (2.4, (0, 0, 0))],
    spine=[(0, 0), (0.13, 13), (0.7, -16), (1.1, -4), (1.45, -13), (1.9, 9), (2.15, -3), (2.4, 0)], y=[(0, 0), (0.7, 0.1), (1.1, 0.3), (1.45, 0), (1.9, 0.2), (2.4, 0)],
    x=[(0, 0), (0.7, 0), (1.1, 0.7), (1.45, -0.7), (1.8, 0.2), (2.4, 0)], ears=[(0, 0), (0.15, 16), (0.7, -10), (1.6, -8), (2.05, 8), (2.4, 0)],
    head=[(0, (0, 0, 0)), (0.7, (4, 0, 0)), (1.1, (0, 8, 7)), (1.45, (2, -8, -7)), (1.8, (0, 3, 3)), (2.1, (-6, 0, 0)), (2.4, (0, 0, 0))],
    jaw=[(0, 0), (0.7, 6), (1.7, 8), (2.1, -4), (2.4, 0)], tail=[(0, (0, 0, 0)), (0.7, (-14, 0, 0)), (1.6, (-10, 6, 0)), (2.1, (6, 0, 0)), (2.4, (0, 0, 0))], knock=[(0.62, 5, 0.7, -6)], hits=((0.0, 0.08),))

ASLEEP = dict(  # потянулся с зевком, осел сначала тазом, потом грудью, выдохнул, морда легла последней
    fold=0.0,
    drive=[(0, (0, 0, 0)), (0.28, (-6, 4, 3)), (0.62, (8, -5, -4)), (1.0, (5, 0, 2)), (1.28, (-4, 0, -1)), (1.6, (0, 0, 0))],
    spine=[(0, 0), (0.28, 11), (0.75, -9), (1.15, 6), (1.6, 0)], head=[(0, (0, 0, 0)), (0.32, (-12, 5, 5)), (0.75, (7, 0, 0)), (1.1, (-3, 0, 0)), (1.6, (0, 0, 0))],
    jaw=[(0, 0), (0.12, 4), (0.38, 26), (0.66, 0), (1.3, 6), (1.6, 0)], ears=[(0, 0), (0.35, 14), (0.9, -8), (1.6, 0)],
    tail=[(0, (0, 0, 0)), (0.4, (10, 10, 0)), (0.9, (0, -10, 0)), (1.6, (0, 0, 0))], knock=[(1.12, 3, 0.4, -4)])

SHAKE = dict(
    shake=dict(freq=3.1, on=[(0.0, 0.0), (0.42, 0.0), (0.72, 1.0), (1.75, 1.0), (2.25, 0.0), (2.9, 0.0)], head=36, chest=13, pelvis=17, tail=20, wave=0.08),
    drive=[(0, (0, 0, 0)), (0.42, (-6, 0, 0)), (0.75, (9, 0, 0)), (1.7, (8, 0, 0)), (2.25, (-6, 0, 0)), (2.9, (0, 0, 0))],
    spine=[(0, 0), (0.42, 10), (0.8, -10), (1.7, -4), (2.25, 11), (2.9, 0)], y=[(0, 0), (0.42, 0.5), (0.8, -1.0), (1.7, -0.9), (2.25, 0.5), (2.9, 0)],
    head=[(0, (0, 0, 0)), (0.42, (-8, 0, 0)), (0.8, (17, 0, 0)), (1.7, (15, 0, 0)), (2.25, (-10, 0, 0)), (2.9, (0, 0, 0))],
    jaw=[(0, 0), (0.7, -8), (1.8, -4), (2.25, 6), (2.9, 0)], ears=[(0, 0), (2.9, 0)], lids=[(0, 1), (0.6, 1), (0.8, 0.25), (1.8, 0.25), (2.1, 1), (2.9, 1)],
    tail=[(0, (0, 0, 0)), (2.9, (0, 0, 0))], breath=(0.7, [(0, 0.5), (0.5, 0.0), (2.2, 0.0), (2.9, 0.7)]))


def sleeping():
    """Сон: глубокий вдох 1,5 с и длинный выдох, бока и морда поднимаются; дёрнул ухом, лапой — снится погоня."""
    def air(t, late=0.0):
        u = ((t - late) / 3.6) % 1.0
        return smooth(u / 0.42) if u < 0.42 else 1 - smooth((u - 0.42) / 0.5)

    run = lambda t: bump(t, 3.9, 5.2, 0.25)
    paw = lambda t, k: np.array([0, max(0, math.sin(TAU * (2.6 * t + k))) * 0.42, 0.25 * math.sin(TAU * (2.6 * t + k) - 0.8)]) * run(t)
    return dict(fold=0.0, drive=lambda t: (-6.5 * air(t), 0, 1.6 * math.sin(TAU * t / 7.2)), spine=lambda t: -6.0 * air(t, 0.12), y=lambda t: 1.0 * air(t),
                head=lambda t: (3.4 * air(t, 0.25) + 2.2 * run(t) * math.sin(TAU * 1.3 * t), 0, 4 * run(t) * math.sin(TAU * 1.3 * t)),
                jaw=lambda t: 5.0 * (1 - air(t, 0.2)) + 5 * run(t) * max(0, math.sin(TAU * 2.6 * t)), ears=lambda t: 4 * air(t),
                flickL=lambda t: 34 * bump(t, 2.0, 2.22, 0.09) + 30 * bump(t, 2.36, 2.56, 0.09), flickR=lambda t: 32 * bump(t, 5.7, 5.95, 0.1),
                FL=lambda t: paw(t, 0), FR=lambda t: paw(t, 0.5), tail=lambda t: (0, 6 * math.sin(TAU * t / 5) + 13 * run(t) * math.sin(TAU * 1.6 * t), 0))


LIFE = {  # прежний клип → слои живого тела
    "wake": WAKE, "slam": SLAM, "swipe": SWIPE, "hit": HIT, "victory": VICTORY, "defeat": DEFEAT, "fall_asleep": ASLEEP,
}
DEEDS = {  # случайные дела в стойке: клип → (название, секунд, слои)
    "idle_sniff": ("Принюхался", 2.4, sniffing()), "idle_yawn": ("Зевнул", 2.4, yawning()), "idle_itch": ("Почесался", 2.35, itching()),
    "idle_growl": ("Рыкнул", 1.6, growling()), "idle_shake": ("Отряхнулся", 2.9, SHAKE),
}
WALK_ROWS = 45  # кадров в цикле шага: период — не целое число кадров 60 к/с
ROOF = ("idle_shake", "idle_yawn", "idle_itch", "idle_sniff")  # дела на крыше музея (D142 п. 12)
IDLE = {"Every": 8, "Spread": 2}  # дело — раз в Every ± Spread секунд, от часов сервера (Shared/BossClips)


def perform(rig, base, name, shot, walk=0.0):
    """Кадры 60 к/с в мерке скелета (стады модели), шаг — на месте."""
    n = len(base.frames)
    _, js = play(base, rig, dict(shot, name=name, a=0, b=n, holds=(), edge=True))
    return [{k: ((p - (0, 0, walk / FPS * SCALE * i)) / SCALE, m) for k, (p, m) in j.items()} for i, j in enumerate(js)]


def joints(rig, j):
    """Кадр → суставы: (сдвиг, поворот от родителя)."""
    return rig.turns(j)


def back(rig, t):
    """Суставы → кадр."""
    j = {}
    for n in rig.order:
        up = rig.parent[n]
        p, m = t[n]
        if up is None:
            j[n] = (rig.pivot[n] + p, m)
        else:
            q, w = j[up]
            j[n] = (q + w @ (rig.pivot[n] - rig.pivot[up] + p), w @ m)
    return j


def meet(rig, js, first=None, last=None, span=0.22):
    """Края клипа — ровно в общих позах: остаток (доли градуса от пружин) сходит на нет за span секунд."""
    ts = [joints(rig, j) for j in js]
    n, far = len(ts), (0.0, "")
    for goal, at in ((first, 0), (last, n - 1)):
        if goal is None:
            continue
        g = joints(rig, goal)
        gap = {k: (g[k][0] - ts[at][k][0], log(g[k][1] @ ts[at][k][1].T)) for k in rig.order}
        far = max(far, max((round(float(np.linalg.norm(v[1])), 1), k + (" в начале" if at == 0 else " в конце")) for k, v in gap.items() if not k.startswith(("Eyelid", "Chain"))))
        for i in range(n):
            w = 1 - smooth(abs(i - at) / FPS / span)
            if w > 0:
                ts[i] = {k: (p + gap[k][0] * w, exp(gap[k][1] * w) @ m) for k, (p, m) in ts[i].items()}
    return [back(rig, t) for t in ts], far


def ring(rig, js, start, count):
    """Цикл из середины длинного прогона: count кадров с места start; шов сводится за последние 0,3 с."""
    row = [joints(rig, j) for j in js[start : start + count + 1]]
    a, b = row[0], row[count]
    gap = {k: (a[k][0] - b[k][0], log(a[k][1] @ b[k][1].T)) for k in rig.order}
    far = max((round(float(np.linalg.norm(v[1])), 1), k) for k, v in gap.items())
    out = []
    for i, t in enumerate(row):
        w = smooth((i - count + 18) / 18)
        out.append(back(rig, {k: (p + gap[k][0] * w, exp(gap[k][1] * w) @ m) for k, (p, m) in t.items()}))
    return out, far


def turn(name):
    """Один клип 60 к/с (без сведения краёв): считается отдельным процессом."""
    old, rig = Rig("Boss1Dog2"), Beast("Boss1Dog2Flex", "Boss1Dog2")
    clips, poses = C.make(old)
    by = {c.name: c for c in clips}
    hold = lambda pose, sec: Loop(old, [old.solve(C.shape(poses[pose]))] * int(round(sec * FPS)), [poses[pose]["lid"][0]] * int(round(sec * FPS)))
    if name.startswith("поза "):
        return perform(rig, hold(name[5:], 1.0), name, {})[-1], None
    # циклы: длинный прогон, берётся середина — пружины уже вошли в круг
    if name == "combat_idle":
        return ring(rig, perform(rig, hold("combat", 10.6), name, stance()), 312, 312)
    if name == "sleep_idle":
        return ring(rig, perform(rig, hold("sleep", 14.6), name, sleeping()), 432, 432)
    if name == "walk":
        c, period = by["walk"], C.WALK["period"]
        c.fps, c.duration = FPS, period * 6
        _, js = c.frames()
        js = perform(rig, Loop(old, js, [1.0] * len(js), C.WALK["speed"]), name, walking(period), C.WALK["speed"])
        return ring(rig, [at(js, (3 + i / WALK_ROWS) * period * FPS) for i in range(WALK_ROWS + 1)], 0, WALK_ROWS)
    if name in LIFE:
        c = by[name]
        c.fps = FPS
        _, js = c.frames()
        return perform(rig, Loop(old, js, c.lids), name, LIFE[name]), None
    _, long, shot = DEEDS[name]
    base = hold("combat", long + 1 / FPS)
    if name == "idle_itch":
        lift(base, "FR", 0.05, 2.1)
    return perform(rig, base, name, shot), None


def at(js, x):
    """Кадр между соседними."""
    i, k = min(int(x), len(js) - 1), x % 1
    a, b = js[i], js[min(i + 1, len(js) - 1)]
    return {q: (a[q][0] + (b[q][0] - a[q][0]) * k, mixr(a[q][1], b[q][1], k)) for q in a}


def make(only=(), workers=6):
    """Клипы (все или only): [(клип, None, кадры для игры)…], общие позы, кадры 60 к/с (для проверок и показа), стыки."""
    old, rig = Rig("Boss1Dog2"), Beast("Boss1Dog2Flex", "Boss1Dog2")
    clips = {c.name: c for c in C.make(old)[0]}
    for name, (title, long, _) in DEEDS.items():
        clips[name] = C.Clip(old, name, title, long, ends=("combat", "combat"))
    clips["combat_idle"].duration, clips["sleep_idle"].duration = 5.2, 7.2
    names = [n for n in clips if not only or n in only]
    jobs = [*dict.fromkeys(["sleep_idle", "combat_idle", *names, "поза stand", "поза roar"])]
    with ProcessPoolExecutor(workers) as pool:
        got = dict(zip(jobs, pool.map(turn, jobs)))
    keys = {"combat": got["combat_idle"][0][0], "sleep": got["sleep_idle"][0][0], "stand": got["поза stand"][0], "roar": got["поза roar"][0]}
    full, notes, made = {}, {}, []
    for name in names:
        c, (js, note) = clips[name], got[name]
        if not c.loop:
            js, note = meet(rig, js, keys[c.ends[0]], keys[c.ends[1]])
        full[name], notes[name] = js, note
        span = WALK_ROWS if name == "walk" else c.duration * FPS
        n = int(round(c.duration * (20 if name == "sleep_idle" else 30)))
        c.fps = n / c.duration
        made.append((c, None, [at(js, i * span / n) for i in range(n if c.loop else n + 1)]))
    return rig, made, keys, full, notes


def check(rig, name, js, note, loop):
    """Рывки, доля неподвижного времени, скольжение опор, глубина под полом."""
    big = [{k: (p * SCALE, m) for k, (p, m) in j.items()} for j in js]
    rate = np.full(len(js), 1 / FPS)
    hits = (LIFE.get(name) or {}).get("hits", ())
    bad = {k: max(v, key=lambda q: q[1]) for k in rig.order if not k.startswith(("Eyelid", "Chain")) and (v := clicks([j[k][1] for j in js], np.arange(len(js)), 9.0, hits))}
    rest = {k: round(still(speeds(js, p, rate, q), np.ones(len(js), bool))) for k, p, q in (("корпус", "Torso", None), ("голова", "Head", None), ("уши", "EarL", "Head"))}
    slide = {}
    for key in rig.keys:
        end = rig.names(key)[2]
        tip = np.array([j[end][0] + j[end][1] @ rig.tip[end] for j in js])
        low = np.array([rig.low(j, end) for j in js])
        if name == "walk":
            tip[:, 2] += np.arange(len(js)) * C.WALK["speed"] * C.WALK["period"] / WALK_ROWS
        run = [np.linalg.norm(tip[i + 1][[0, 2]] - tip[i][[0, 2]]) for i in range(len(js) - 1) if max(low[i], low[i + 1]) < 0.06]
        slide[key] = round(float(sum(run)), 2)
    deep = min((round(float(rig.low(j, k)), 2), k, round(i / FPS, 2)) for i, j in enumerate(js) for k in rig.order if not k.startswith(("Eyelid", "Chain", "Ear")))
    print(f"LIFE {name:12s} {(len(js) - 1) / FPS:.2f} с · почти неподвижны, %: {rest} · рывки {bad} · опоры прошли по земле {slide} · под полом {deep} · стык {note}")


def show(path, rig, full, names):
    """Кадры для Blender (boss_motion_show.py): клипы подряд, камера сбоку-спереди."""
    pack = lambda j: {n: [round(float(c), 4) for c in p * SCALE] + [round(float(c), 5) for c in quat(m)] for n, (p, m) in j.items()}
    out, first = {"size": SCALE, "new": {}, "old": {}, "views": {}, "marks": []}, 0
    for name in names:
        out["marks"].append([first, name, ""])
        for i, j in enumerate(full[name]):
            out["new"][first + i] = pack(j)
            look = np.array([0, 5.0 if name in ("sleep_idle", "fall_asleep") else 9.0, 1.0])
            a, up, far = math.radians(38), 0.12, 48
            eye = look + far * np.array([math.sin(a) * math.cos(up), math.sin(up), math.cos(a) * math.cos(up)])
            out["views"][first + i] = [round(float(q), 3) for q in (*eye, *look, 34)]
        first += len(full[name])
    out["old"] = out["new"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print("LIFE кадров", first, {n: s for s, n, _ in out["marks"]})


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = sys.argv[sys.argv.index("--show") + 1] if "--show" in sys.argv else None
    names = [a for a in args if a != path]
    rig, made, keys, full, notes = make(names)
    for c, _, _ in made:
        check(rig, c.name, full[c.name], notes[c.name], c.loop)
    if path:
        show(path, rig, full, list(full))
    elif "--check" not in sys.argv:
        C.write(rig, made, keys, "scripts/bosses2/dog_flex_life.py", dict(IDLE, Clips=list(DEEDS)), ROOF)


if __name__ == "__main__":
    main()
