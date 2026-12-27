"""Гибкий пёс (D142 п. 10) вне боя: ПРОБА — стойка со случайными действиями, шаг, рёв, отряхивание, сон. 60 к/с внутри,
в ролик и в игру — 30. В игру ничего не пишет. Для сравнения рядом кладутся прежние клипы нового пса (fist_clips.py).
Запуск: python scripts/bosses2/dog_flex_life.py <кадры.json>
Зависит от: beast.py, dog_flex_fight.py (сборка кадра из слоёв), fist_clips.py (позы и прежние клипы).
"""

import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fist_clips as C  # noqa: E402
from beast import FPS, Beast, about, mixr, quat, smooth, speeds, still  # noqa: E402
from dog_flex_fight import SCALE, Base, jerks, play, slides  # noqa: E402
from fist_rig import Rig  # noqa: E402

TAU = 2 * math.pi


class Loop(Base):
    """Основа кадра — клип прежнего скелета (поза или шаг), место кулаков и ступней — из него же."""

    def __init__(self, rig, js, lids, walk=0.0):
        n = len(js)
        go = np.array([0.0, 0.0, walk / FPS * SCALE])  # шаг: тело едет вперёд, опоры стоят
        js = [{k: (p * SCALE + go * i, m) for k, (p, m) in j.items()} for i, j in enumerate(js)]
        d = {"frames": np.arange(n), "js": js, "lids": 1 - np.asarray(lids, float), "hold": {}, "stands": {}, "sides": {}, "tips": {}}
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


def lift(rows, at, key, a, b):
    """Опора key на время a…b секунд отпущена: рука занята."""
    out = []
    for k, u, v, one in rows.d["stands"][key]:
        for p, q in ((u, min(v, int(a * FPS))), (max(u, int(b * FPS)), v)):
            if q - p > 2:
                out.append((k, p, q, one))
    rows.d["stands"][key] = out


def bump(t, a, b, rise=0.3):
    return smooth((t - a) / rise) * (1 - smooth((t - b + rise) / rise))


def stance():
    """Стойка: дышит, переносит вес с кулака на кулак, осматривается; между этим — случайное действие (в игре раз в 6–10 с,
    в ролике чаще)."""
    sniff, yawn, itch, bark = (2.7, 4.7), (5.3, 7.3), (7.8, 9.9), (10.5, 11.7)

    def free(t):  # пока занят делом, осматривается меньше
        return 1 - 0.8 * max(bump(t, *q, 0.45) for q in (sniff, yawn, itch, bark))

    def look(t):
        w = free(t)
        p, y, r = 3 * math.sin(TAU * t / 3.1), 27 * math.sin(TAU * t / 5.2) * w, 6 * math.sin(TAU * t / 5.2 + 0.7) * w
        k = bump(t, *sniff, 0.5)  # принюхался: морду вниз, короткие вдохи, повёл в сторону
        p, y = p + k * (20 + 3.2 * max(0, math.sin(TAU * 3.4 * t))), y + k * 13 * math.sin(TAU * (t - 2.7) / 1.9)
        k = bump(t, *yawn, 0.55)  # зевнул
        p, r = p - 21 * k, r + 7 * k
        k = bump(t, *itch, 0.4)  # почесался: подставил щёку
        p, y, r = p + 7 * k, y + 9 * k, r - (17 + 4 * math.sin(TAU * 3.0 * t)) * k
        k = bump(t, 10.5, 10.85, 0.17)  # рыкнул: сжался и подался вперёд
        p += 11 * k
        k = bump(t, 10.82, 11.6, 0.14)
        return p - 13 * k, y + 5 * k * math.sin(TAU * 2.2 * t), r

    def body(t):
        w = free(t)
        k, z, i, b, c = bump(t, *sniff, 0.5), bump(t, *yawn, 0.55), bump(t, *itch, 0.4), bump(t, 10.5, 10.85, 0.17), bump(t, 10.82, 11.6, 0.14)
        return (6 * k - 7 * z + 4 * i + 7 * b - 8 * c, 5.5 * math.sin(TAU * (t / 5.2 - 0.06)) * (0.4 + 0.6 * w) + 6 * i, 5.0 * math.sin(TAU * t / 2.6) * (1 - 0.6 * i) - 8 * i)

    def jaw(t):
        return 3 * max(0, math.sin(TAU * t / 2.2)) + 27 * bump(t, *yawn, 0.6) - 8 * bump(t, *sniff, 0.4) - 10 * bump(t, 10.5, 10.85, 0.17) + 22 * bump(t, 10.82, 11.6, 0.13)

    def blink(t):
        shut = max(bump(t, a, a + 0.26, 0.1) for a in (1.4, 4.9, 8.6, 12.3))
        return 1 - max(shut, 0.9 * bump(t, 5.8, 6.9, 0.3), 0.45 * bump(t, *itch, 0.4))

    def fist(t):  # правый кулак чешет щёку
        k = bump(t, *itch, 0.42)
        return np.array([1.15 + 0.12 * math.sin(TAU * 3.0 * t), 3.5 + 0.55 * math.sin(TAU * 3.0 * t), 0.75]) * k

    return dict(drive=body, head=look, jaw=jaw, lids=blink, FR=fist,
                spine=lambda t: 5 * math.sin(TAU * t / 2.6 + 0.9) + 9 * bump(t, *yawn, 0.55) - 7 * bump(t, *sniff, 0.5),
                x=lambda t: 0.85 * math.sin(TAU * t / 2.6) + 0.9 * bump(t, *itch, 0.4),
                y=lambda t: -0.9 * bump(t, *sniff, 0.5) + 0.4 * bump(t, *yawn, 0.5) - 0.6 * bump(t, 10.5, 10.85, 0.17),
                ears=lambda t: 6 * math.sin(TAU * t / 1.9) + 16 * bump(t, *yawn, 0.4) - 14 * bump(t, *sniff, 0.3) + 24 * bump(t, 10.7, 11.7, 0.15),
                flickL=lambda t: 30 * bump(t, 2.0, 2.24, 0.1) + 26 * bump(t, 9.95, 10.2, 0.1), flickR=lambda t: 28 * bump(t, 4.95, 5.2, 0.1),
                tail=lambda t: (4 * math.sin(TAU * t / 2.6), 17 * math.sin(TAU * t / 1.7), 0),
                breath=(0.62, [(0.0, 0.62), (14.0, 0.62)]))


def walking(period):
    """Шаг: таз и плечи качаются навстречу, спина гнётся вбок, голова держит цель."""
    a = lambda t, late=0.0: TAU * (t / period - late)
    return dict(land=17, wait=0.0, drive=lambda t: (2.6 * math.cos(2 * a(t, 0.05)), 5.5 * math.sin(a(t)), -5.0 * math.cos(a(t))),
                spine=lambda t: 5.0 * math.cos(2 * a(t, 0.12)), y=lambda t: 0.34 * math.cos(2 * a(t, 0.02)), x=lambda t: 0.5 * math.sin(a(t, 0.12)),
                head=lambda t: (-3.0 * math.cos(2 * a(t, 0.16)) + 2, -3.0 * math.sin(a(t)) + 7 * math.sin(TAU * t / 3.7), 4 * math.cos(a(t))),
                jaw=lambda t: 4 + 4 * math.cos(2 * a(t, 0.2)), ears=lambda t: 8 * math.cos(2 * a(t, 0.25)),
                tail=lambda t: (6 * math.cos(2 * a(t, 0.2)), 20 * math.sin(a(t, 0.2)), 0))


ROAR = dict(
    spine=[(0, 0), (0.42, -20), (0.85, 24), (1.3, 14), (1.75, 24), (2.2, 14), (2.6, -12), (3.2, 0)],
    drive=[(0, (0, 0, 0)), (0.42, (12, 0, 0)), (0.80, (-14, 0, 0)), (1.12, (4, 7, 6)), (1.50, (-2, -8, -7)), (1.88, (4, 8, 7)), (2.22, (-2, -5, -4)), (2.6, (10, 0, 0)), (3.2, (0, 0, 0))],
    y=[(0, 0), (0.42, -1.5), (0.8, 0.5), (2.2, 0.3), (2.55, -0.9), (3.2, 0)],
    head=[(0, (0, 0, 0)), (0.42, (16, 0, 0)), (0.82, (-16, 0, 0)), (1.08, (6, 16, 9)), (1.46, (0, -18, -10)), (1.84, (6, 17, 9)), (2.18, (0, -9, -5)), (2.6, (8, 0, 0)), (3.2, (0, 0, 0))],
    jaw=[(0, 0), (0.42, -20), (0.8, 6), (1.0, 10), (1.3, 3), (1.6, 11), (1.9, 3), (2.15, 8), (2.5, -10), (3.2, 0)],
    FL=[(0, (0, 0, 0)), (0.55, (0.4, 0.5, 0.6)), (0.95, (0.6, 0.6, 0.0)), (1.35, (0.1, -0.4, 0.4)), (1.75, (0.7, 0.6, 0)), (2.15, (0.1, -0.2, 0.3)), (2.5, (0, 0, 0)), (3.2, (0, 0, 0))],
    FR=[(0, (0, 0, 0)), (0.60, (-0.4, 0.5, 0.6)), (1.05, (-0.1, -0.4, 0.4)), (1.45, (-0.7, 0.6, 0.0)), (1.85, (-0.1, -0.4, 0.4)), (2.2, (-0.5, 0.3, 0)), (2.5, (0, 0, 0)), (3.2, (0, 0, 0))],
    ears=[(0, 0), (0.42, -4), (0.9, 18), (2.2, 16), (2.7, 0), (3.2, 0)],
    tail=[(0, (0, 0, 0)), (0.42, (-16, 0, 0)), (0.85, (20, 0, 0)), (1.25, (6, 18, 0)), (1.65, (10, -18, 0)), (2.05, (6, 16, 0)), (2.5, (-8, 0, 0)), (3.2, (0, 0, 0))],
    knock=[(2.52, 6, 0.8, -8)])

SHAKE = dict(
    shake=dict(freq=3.1, on=[(0.0, 0.0), (0.42, 0.0), (0.72, 1.0), (1.75, 1.0), (2.25, 0.0), (2.9, 0.0)], head=36, chest=13, pelvis=17, tail=38, wave=0.08),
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


def old_rows(clips, name, n, walk=0.0):
    """Прежний клип по кругу на n кадров 60 к/с."""
    c = next(q for q in clips if q.name == name)
    _, js = c.frames()
    out = []
    for f in range(n):
        x = f / FPS * c.fps
        i, k = int(x), x - int(x)
        a, b = (js[q % len(js)] if c.loop else js[min(q, len(js) - 1)] for q in (i, i + 1))
        go = np.array([0, 0, walk * f / FPS * SCALE])
        out.append({p: ((a[p][0] + (b[p][0] - a[p][0]) * k) * SCALE + go, mixr(a[p][1], b[p][1], k)) for p in a})
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    old = Rig("Boss1Dog2")
    clips, poses = C.make(old)
    rig = Beast("Boss1Dog2Flex", "Boss1Dog2")
    hold = lambda name, sec: ([old.solve(C.shape(poses[name]))] * int(sec * FPS), [poses[name]["lid"][0]] * int(sec * FPS))
    plan = []
    # стойка
    js, lids = hold("combat", 13.0)
    at = Loop(old, js, lids)
    lift(at, js, "FR", 7.85, 9.85)
    plan.append(("стойка", at, stance(), "combat_idle", 0.0, (34, 0.10, 47, 34, 9.0)))
    # шаг
    c = next(q for q in clips if q.name == "walk")
    c.fps, c.duration = FPS, C.WALK["period"] * 6
    _, js = c.frames()
    c.fps, c.duration = 30, C.WALK["period"]
    plan.append(("шаг", Loop(old, js, [1.0] * len(js), C.WALK["speed"]), walking(C.WALK["period"]), "walk", C.WALK["speed"], (52, 0.10, 50, 34, 8.5)))
    # рёв: присел, поднялся на задние, ревёт, встал на кулаки
    R, F, K = poses["roar"], poses["stand"], poses["combat"]
    c = C.Clip(old, "roar", "Рёв", 3.2, fps=FPS).key(0, K).key(0.36, K, only=("F", "B", "tail")).key(0.42, C.mix(K, add_pos=(0, -0.2, -0.1)), only=("turn", "pos", "head", "jaw", "ears", "lid"))
    c.key(0.85, R, skip=("lid",)).key(2.12, R, skip=("lid",)).key(2.55, K, skip=("lid",)).key(3.2, K)
    _, js = c.frames()
    plan.append(("рёв", Loop(old, js, [1.0] * len(js)), ROAR, "victory", 0.0, (30, 0.06, 52, 36, 11.0)))
    js, lids = hold("combat", 2.9)
    plan.append(("отряхивание", Loop(old, js, lids), SHAKE, "combat_idle", 0.0, (34, 0.10, 47, 34, 9.0)))
    js, lids = hold("sleep", 7.2)
    plan.append(("сон", Loop(old, js, lids), sleeping(), "sleep_idle", 0.0, (42, 0.22, 40, 32, 5.0)))

    pack = lambda j, go: {n: [round(float(c), 4) for c in p + go] + [round(float(c), 5) for c in quat(m)] for n, (p, m) in j.items()}
    out, first = {"size": SCALE, "new": {}, "old": {}, "views": {}, "marks": []}, 0
    for name, base, shot, was, walk, (yaw, up, far, fov, high) in plan:
        n = len(base.frames)
        shot = dict(shot, name=name, a=0, b=n, holds=())
        frames, js = play(base, rig, shot)
        step = np.full(n, 1 / FPS)
        past = old_rows(clips, was, n, walk)
        mask = np.ones(n, bool)
        row = {}
        for who, rows in (("было", past), ("стало", js)):
            size = lambda part: max(np.degrees(np.arccos(np.clip((np.einsum("ij,ij", rows[0][part][1], r[part][1]) - 1) / 2, -1, 1))) for r in rows)
            row[who] = {k: (round(still(speeds(rows, p, step, q), mask)), round(float(np.nanmean(speeds(rows, p, step, q)))), f"размах {size(p):.0f}°") for k, p, q in (("корпус", "Torso", None), ("голова", "Head", None), ("уши", "EarL", "Head"))}
        print("LIFE", name, n / FPS, "с (медленнее 12°/с, %; среднее °/с):", row)
        take = [(shot, frames, js)]
        was_bad = jerks(rig, [(shot, frames, past)], base, hits=())
        bad = jerks(rig, take, base, hits=((2.52, 0.0),) if name == "рёв" else ())
        print("   рывки было", sum(len(v) for v in was_bad.values()), "стало", {k: (len(v), max(v, key=lambda x: x[1])) for k, v in bad.items()}, "опоры", {k: max(v, key=lambda x: x[1]) for k, v in slides(rig, take, base).items()}, "под полом", min((round(rig.low(j, k, SCALE), 2), k, round(q / 20, 2)) for q, j in enumerate(js[::3]) for k in ("Torso", "Pelvis", "Head", "Jaw", "FHandL", "FHandR", "BFootL", "BFootR", "FLowerL", "FLowerR", "BLowerL", "TailTip")))
        for i in range(n):
            f = first + i
            go = np.zeros(3)
            out["new"][f], out["old"][f] = pack(js[i], go), pack(past[i], go)
            ahead = np.array([0, 0, walk * i / FPS * SCALE])
            look = np.array([0, high, 1.0]) + ahead
            a = math.radians(yaw)
            eye = look + far * np.array([math.sin(a) * math.cos(up), math.sin(up), math.cos(a) * math.cos(up)])
            out["views"][f] = [round(float(q), 3) for q in (*eye, *look, fov)]
        out["marks"].append([first, name, "такого движения не было" if name == "отряхивание" else ""])
        first += n
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print("LIFE кадров", first, "секунд", round(first / FPS, 1))


if __name__ == "__main__":
    main()
