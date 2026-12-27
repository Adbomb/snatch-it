"""Новый пёс (D142) в бою D139 и в конце боя D140: руки, ноги и цепи заново, ход боя прежний.

Корпус, голова, пасть, уши и хвост идут за старым псом (assets/models/Boss1_DogFight/clip.json и конец боя — его снимает
scripts/lune/dog_end_dump.luau), руки и ноги строятся под новое тело:
  опора   — старая лапа на земле — новый кулак или ступня стоит на одном месте, пока она стоит; отрыв и касание — плавно,
            по высоте старой лапы;
  длина   — у предела рука смягчается (fist_rig.REACH), до земли ноги достают за счёт корпуса: он плавно приседает;
  локоть  — сторона ведётся через весь план сразу: где направление неясно, держится соседних кадров, на склейке — заново;
  скрутка — от плоскости сгиба, вокруг своей оси звенья не крутятся;
  цепи    — маятник (Rig.swing), на склейке — заново.
Пишет src/shared/Config/BossFightDog2/ (init.luau, Part1…N.luau) — строка к строке с ключами Config/BossFight, читает
Shared/BossFightClip. Старые данные не трогает.
Запуск: python scripts/bosses2/dog2_fight.py <конец.json> [--check] [--dump файл.json]
Зависит от: fist_rig.py, numpy, scipy.
"""

import json
import math
import os
import sys

import numpy as np
from scipy.linalg import solveh_banded
from scipy.ndimage import gaussian_filter1d, maximum_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fist_rig import ROOT, SIDES, Rig, about, angle, mat, quat, smooth, soften, unit  # noqa: E402

FPS = 60
SCALE = 2.0325  # доля пса в бою (Config/BossFight.DogScale): скелет нового уже под неё подогнан
STAND = 0.45  # старая лапа ниже этого — стоит
LIFT, SPIN, SNAP = 36.277, 37.943, 39.610  # конец боя: оторвался от земли, закрутило, захлопнулось (Shared/BossFightEnd)
MEET = (728, 740, 771)  # замах, удар кулаком перед героем, склейка (кадры)
BEAM = (1000, 1040, 1094)  # рука начала уходить назад, ушла, склейка
LEG_FULL = 0.955  # до какой доли длины нога тянется к земле, дальше приседает корпус
POLES = {"FL": (1.0, 0.15, -0.9), "FR": (-1.0, 0.15, -0.9), "BL": (0.25, 0.1, 1.0), "BR": (-0.25, 0.1, 1.0)}
OLD = {"Torso": (0, 3.9, -0.45), "Head": (0, 6.39, 3.15), "Jaw": (0, 6.12, 3.9), "Tail": (0, 4.74, -3.45)}  # Config/Boss1DogRig
for _t, _s in SIDES:
    OLD |= {"Ear" + _t: (_s * 1.5, 8.52, 3.75), "FUpper" + _t: (_s * 1.71, 4.14, 2.1), "FLower" + _t: (_s * 1.71, 2.34, 2.1),
            "BUpper" + _t: (_s * 1.8, 4.26, -2.64), "BLower" + _t: (_s * 1.8, 2.28, -2.7)}
OLD = {k: np.array(v, float) for k, v in OLD.items()}
PAW = {k + t: np.array((s * x, 0.0, z)) for t, s in SIDES for k, x, z in (("F", 1.71, 2.3), ("B", 1.8, -2.4))}  # подошвы старых лап
JOINTS = ["Head", "Jaw", "EarL", "EarR", "Tail", "FUpperL", "FLowerL", "FUpperR", "FLowerR", "BUpperL", "BLowerL", "BUpperR", "BLowerR"]


class Take:
    """Ряд кадров старого пса: клип или конец боя. frames — кадры 1/60 с, cuts — номера строк, где новый план."""

    def __init__(self, frames, torso, size, lids, joints, cuts, hero, free=None):
        self.frames, self.torso, self.size, self.lids, self.joints, self.hero = np.array(frames), np.array(torso, float), np.array(size, float), np.array(lids, float), joints, hero
        self.cuts = sorted({0, *cuts})
        self.n = len(self.frames)
        self.free = free  # с этой секунды пёс в воздухе

    def shots(self):
        return list(zip(self.cuts, [*self.cuts[1:], self.n]))


def clip_take(d):
    t = d["t"]
    rows = {k: i for i, k in enumerate(t)}
    return Take(t, d["dog"]["torso"], d["dog"]["size"], d["dog"]["lids"], {k: np.array(v, float) for k, v in d["dog"]["joints"].items()},
                [rows[k] for k in (*d["cuts"], *d["jumps"])], {"hips": np.array(d["player"]["hips"]), "ball": np.array(d["lovibum"])[:, :7], **{k: np.array(v) for k, v in d["player"]["joints"].items()}})


def end_take(rows):
    return Take([r["frame"] for r in rows], [r["torso"] for r in rows], [r["size"] for r in rows], [r["lid"] for r in rows],
                {k: np.array([r["dog"][k] for r in rows])[:, 3:] for k in rows[0]["dog"]}, [], {"hips": np.array([r["hips"] for r in rows]), "ball": np.array([r["ball"] for r in rows])}, LIFT)


def tuck(fit):
    """Вихрь: руки и ноги поджаты и держатся за телом — в полёте вокруг Ловибума они не загребают землю."""
    keep = {"FL": (0.9, -2.6, -4.6), "FR": (-0.9, -2.6, -4.6), "BL": (0.3, -2.9, -1.2), "BR": (-0.3, -2.9, -1.2)}  # от плеча, стады скелета
    for i in range(fit.k.n):
        w = smooth((fit.k.frames[i] / FPS - SPIN + 0.4) / 0.75)
        body = fit.turn[i] @ fit.rest["Torso"].T
        for key in PAW:
            tight = fit.root(key, i) + body @ np.array(keep[key]) * SCALE * fit.k.size[i]
            fit.goal[key][i] += (tight - fit.goal[key][i]) * w


def meet(fit):
    """Удар с 12,3 с: левый кулак падает прямо перед героем — герой встречает кулак, а не грудь."""
    k = fit.k
    rows = [i for i in range(k.n) if k.frames[i] >= MEET[1]]
    at = rows[0]
    ahead = fit.R0[at] @ np.array([0.0, 0.0, 1.0])
    ahead[1] = 0
    spot = k.hero["hips"][at][:3] - unit(ahead) * 3.5 + fit.R0[at] @ np.array([0.2, 0, 0])
    for a, b in k.shots():
        if k.frames[b - 1] < MEET[0] or k.frames[a] >= MEET[2]:
            continue
        shift = spot - fit.goal["FL"][b - 1 if k.frames[a] < MEET[1] else a]
        shift[1] = 0
        for i in range(a, b):
            fit.goal["FL"][i] += shift * smooth((k.frames[i] - MEET[0]) / (MEET[1] - 3 - MEET[0]))


def open_side(fit):
    """Луч на 17,9 с: ближняя к камере рука внизу и сзади — видны морда и луч."""
    k = fit.k
    for i in range(k.n):
        if not BEAM[0] <= k.frames[i] < BEAM[2]:
            continue
        w = smooth((k.frames[i] - BEAM[0]) / (BEAM[1] - BEAM[0]))
        goal = k.torso[i][:3] + fit.R0[i] @ np.array([8.6, -1.5, -7.0])
        fit.goal["FL"][i] += (goal - fit.goal["FL"][i]) * w
        fit.hold["FL"][i] *= 1 - w


def nose(fit):
    """В воздухе морда — там же, где была у старого пса: новая длиннее, а Ловибум бьёт по ней и глядит в неё."""
    k = fit.k
    shift = np.zeros((k.n, 3))
    for i in range(k.n):
        z = SCALE * k.size[i]
        p, m = fit.was["Head"][i]
        was = p + m @ np.array([0, 0.45, 3.48]) * z
        now = k.torso[i][:3] + fit.turn[i] @ ((fit.rig.pivot["Head"] - fit.rig.pivot["Torso"]) * z) + m @ fit.rest["Head"] @ np.array([0, 0.15, 3.27]) * z
        shift[i] = was - now
    free = 1 - np.max([fit.hold[key] for key in PAW], axis=0)
    free = 1 - np.clip(fit.even(1 - free, 5, 6), 0, 1)
    for a, b in k.shots():
        for c in range(3):
            shift[a:b, c] = bell(shift[a:b, c], k.frames[a:b], 6)
    shift *= free[:, None]
    fit.pos += shift
    for key in PAW:
        fit.goal[key] += shift


def runs(mask):
    out, i = [], 0
    while i < len(mask):
        if mask[i]:
            a = i
            while i + 1 < len(mask) and mask[i + 1]:
                i += 1
            out.append((a, i))
        i += 1
    return out


def bell(values, frames, sigma):
    """Сглаживание по времени при неравном шаге кадров."""
    grid = np.arange(frames[0], frames[-1] + 1)
    row = gaussian_filter1d(np.interp(grid, frames, values), sigma, mode="nearest")
    return np.interp(frames, grid, row)


def crest(values, frames, wide):
    grid = np.arange(frames[0], frames[-1] + 1)
    return np.interp(frames, grid, maximum_filter1d(np.interp(grid, frames, values), wide, mode="nearest"))


class Fit:
    def __init__(self, rig, take, edit=None):
        self.rig, self.k, self.edit = rig, take, edit or []
        self.rest = {n: m for n, (_, m) in rig.poses["fists"].items()}
        self.base = rig.poses["fists"]["Torso"][0]
        self.tips = {up[0] + up[-1]: rig.read(rig.poses["fists"], up, low) for up, low in rig.limbs}
        self.old_world()
        self.body()

    # ── старый пёс
    def old_world(self):
        k = self.k
        self.was = {n: [] for n in ("Torso", *JOINTS)}
        self.R0 = [mat(q[3:]) for q in k.torso]
        parent = {n: self.rig.parent[n] for n in JOINTS}
        for i in range(k.n):
            z = SCALE * k.size[i]
            j = {"Torso": (k.torso[i][:3], self.R0[i])}
            for n in JOINTS:
                p, m = j[parent[n]]
                j[n] = (p + m @ ((OLD[n] - OLD[parent[n]]) * z), m @ mat(k.joints[n][i]))
            for n, v in j.items():
                self.was[n].append(v)
        self.paw, self.height = {}, {}
        for key, rest in PAW.items():
            low = ("FLower" if key[0] == "F" else "BLower") + key[1]
            at, high = [], []
            for i in range(k.n):
                p, m = self.was[low][i]
                z = SCALE * k.size[i]
                at.append(p + m @ ((rest - OLD[low]) * z))
                high.append(min((p + m @ ((rest + np.array((x, 0, y)) - OLD[low]) * z))[1] for x in (-0.5, 0.5) for y in (-0.6, 0.6)))
            self.paw[key], self.height[key] = np.array(at), np.array(high)

        # лежит на боку или летит — лапы у земли не опора
        lie = np.array([1 - smooth((m[1, 1] - 0.25) / 0.3) for m in self.R0])
        for a, b in k.shots():  # падает — отпускает землю чуть раньше
            lie[a:b] = np.clip(bell(crest(lie[a:b], k.frames[a:b], 21), k.frames[a:b], 4), 0, 1)
        self.upright = 1 - lie
        if k.free is not None:
            self.upright *= np.array([1 - smooth((f / FPS - k.free) / 0.25) for f in k.frames])

    # ── корпус и цели
    def body(self):
        k, rig = self.k, self.rig
        self.pos = k.torso[:, :3].copy()
        self.turn = [self.R0[i] @ self.rest["Torso"] for i in range(k.n)]
        self.goal, self.hold, self.stands = {}, {}, {}
        for key in PAW:
            tip = self.tips[key][0]
            raw = np.array([k.torso[i][:3] + self.R0[i] @ ((tip - self.base) * SCALE * k.size[i] + self.R0[i].T @ (self.paw[key][i] - k.torso[i][:3]) - (PAW[key] - OLD["Torso"]) * SCALE * k.size[i])
                            for i in range(k.n)])
            self.goal[key] = raw
        self.plan()
        for fn in self.edit:
            fn(self)
        self.crouch()
        self.want = {key: v.copy() for key, v in self.goal.items()}

    def root(self, key, i, pos=None):
        up = ("FUpper" if key[0] == "F" else "BUpper") + key[1]
        return (self.pos if pos is None else pos)[i] + self.turn[i] @ ((self.rig.pivot[up] - self.rig.pivot["Torso"]) * SCALE * self.k.size[i])

    def plan(self):
        """Где стоять: на каждую опору — одно место; между опорами кулак летит за старой лапой."""
        k = self.k
        for key in PAW:
            goal, old, high = self.goal[key], self.paw[key], self.height[key]
            hold = np.zeros(k.n)
            full = sum(self.rig.bones[("FUpper" if key[0] == "F" else "BUpper") + key[1]][:2]) * SCALE
            spots = []
            for a, b in k.shots():
                off = goal[a:b] - old[a:b]
                phases = []
                for u, v in runs((high[a:b] < STAND) & (self.upright[a:b] > 0.5)):
                    span = old[a + u:a + v + 1][:, [0, 2]]
                    still = np.ptp(span, axis=0).max() < 1.5
                    mid = np.median(off[u:v + 1], axis=0)
                    if still:  # стоит: место одно
                        spot = np.array([*np.median(span, axis=0)]) + mid[[0, 2]]
                        if key[0] == "B":  # ступня — под тазом, а не дальше, чем нога достаёт
                            hips = np.array([self.root(key, a + i)[[0, 2]] for i in range(u, v + 1)])
                            way = spot - hips.mean(0)
                            far = np.linalg.norm(way)
                            if far > 0.5 * full:
                                spot = hips.mean(0) + way * 0.5 * full / far
                        offs = np.column_stack([spot[0] - span[:, 0], mid[1] * np.ones(len(span)), spot[1] - span[:, 1]])
                    else:  # едет по земле вместе со старой лапой
                        offs = np.tile(mid, (len(span), 1))
                    phases.append((u, v, offs))
                    spots.append((key, a + u, a + v, still))
                out = off.copy()
                for q, (u, v, offs) in enumerate(phases):
                    out[u:v + 1] = offs
                edges = [(None, None, -10**6)] + phases + [(b - a + 10**6, None, None)]
                for q in range(len(edges) - 1):  # промежутки: плавно от одного места к другому
                    left = edges[q] if edges[q][0] is not None else None
                    right = edges[q + 1] if edges[q + 1][2] is not None else None
                    s = left[1] + 1 if left else 0
                    e = right[0] if right else b - a
                    if s >= e:
                        continue
                    f = k.frames[a + s:a + e]
                    ka = np.array([1 - smooth((x - k.frames[a + s - 1]) / 12) for x in f]) if left else np.zeros(e - s)
                    kb = np.array([1 - smooth((k.frames[a + e] - x) / 12) for x in f]) if right else np.zeros(e - s)
                    if left and right and k.frames[a + e] - k.frames[a + s - 1] < 24:  # коротко — прямо с места на место
                        kb = np.array([smooth((x - k.frames[a + s - 1]) / (k.frames[a + e] - k.frames[a + s - 1])) for x in f])
                        ka = 1 - kb
                    for i in range(e - s):
                        mix = off[s + i] * (1 - ka[i] - kb[i])
                        if left:
                            mix = mix + left[2][-1] * ka[i]
                        if right:
                            mix = mix + right[2][0] * kb[i]
                        out[s + i] = mix
                goal[a:b] = old[a:b] + out
                hold[a:b] = [(1 - smooth((h - 0.3) / 1.5)) * u for h, u in zip(high[a:b], self.upright[a:b])]
            self.hold[key] = hold
            self.stands[key] = spots

    def crouch(self):
        """Корпус приседает, чтобы стоящие ноги доставали до земли."""
        k = self.k
        self.drop = np.zeros(k.n)
        for a, b in k.shots():
            need = np.zeros(b - a)
            for key in ("BL", "BR"):
                full = sum(self.rig.bones["BUpper" + key[1]][:2]) * SCALE
                for i in range(a, b):
                    if self.hold[key][i] > 0.02:
                        h, g = self.root(key, i), self.goal[key][i]
                        flat = math.hypot(h[0] - g[0], h[2] - g[2])
                        rise = math.sqrt(max((full * k.size[i] * LEG_FULL) ** 2 - flat * flat, 0))
                        need[i - a] = max(need[i - a], (h[1] - rise) * self.hold[key][i])
            f = k.frames[a:b]
            self.drop[a:b] = bell(crest(need, f, 13), f, 4.5)
        self.pos[:, 1] -= self.drop
        lift = np.zeros(k.n)  # тело толще старого: лежит на земле, а не в ней
        for i in range(k.n):
            z = SCALE * k.size[i]
            j = {"Torso": (self.pos[i], self.turn[i])}
            self.rig.child(j, "Head", self.rest["Torso"].T @ mat(k.joints["Head"][i]) @ self.rest["Head"], size=z)
            lift[i] = max(0.0, -0.35 * k.size[i] - min(self.rig.low(j, "Torso", z), self.rig.low(j, "Head", z)))
        self.lift = self.even(lift, 13, 4.5)
        self.pos[:, 1] += self.lift

    def even(self, values, wide, sigma):
        """Поправка заранее и плавно: не меньше нужной, внутри плана."""
        out = np.zeros(self.k.n)
        for a, b in self.k.shots():
            out[a:b] = bell(crest(values[a:b], self.k.frames[a:b], wide), self.k.frames[a:b], sigma)
        return out

    # ── кадры
    def solve(self):
        k, rig = self.k, self.rig
        self.goal = {key: v.copy() for key, v in self.want.items()}
        js = []
        for i in range(k.n):
            z = SCALE * k.size[i]
            j = {"Torso": (self.pos[i], self.turn[i])}
            for n in ("Head", "Jaw", "Tail", "EarL", "EarR"):
                up = rig.parent[n]
                rig.child(j, n, self.rest[up].T @ mat(k.joints[n][i]) @ self.rest[n], size=z)
            for t, _ in SIDES:
                move, r = rig.lid(t, 1 - k.lids[i])
                rig.child(j, "Eyelid" + t, r, move, z)
            js.append(j)
        need = np.zeros(k.n)  # хвост не втыкается в землю
        for i, j in enumerate(js):
            if rig.low(j, "Tail", SCALE * k.size[i]) < 0:
                p, m = j["Torso"]
                turn = m.T @ j["Tail"][1]
                lo, hi = 0.0, 90.0
                for _ in range(8):
                    mid = (lo + hi) / 2
                    j["Tail"] = (j["Tail"][0], m @ about((1, 0, 0), mid) @ turn)
                    lo, hi = (mid, hi) if rig.low(j, "Tail", SCALE * k.size[i]) < 0 else (lo, mid)
                j["Tail"] = (j["Tail"][0], m @ turn)
                need[i] = hi
        need = self.even(need, 11, 4)
        for i, j in enumerate(js):
            if need[i] > 0.01:
                m = j["Torso"][1]
                j["Tail"] = (j["Tail"][0], m @ about((1, 0, 0), need[i]) @ m.T @ j["Tail"][1])
        for fn in self.edit:
            if hasattr(fn, "after"):
                fn.after(self, js)
        self.sides = {}
        for key in PAW:
            up, low = ("FUpper" if key[0] == "F" else "BUpper") + key[1], ("FLower" if key[0] == "F" else "BLower") + key[1]
            twist = self.tips[key][2]
            self.up = np.zeros(k.n)  # насколько локоть просится вверх, чтобы не уйти под землю
            for _ in range(5):
                sides = self.elbows(key, up)
                deep = np.zeros(k.n)
                for i in range(k.n):
                    rig.limb(js[i], up, low, self.goal[key][i], sides[i], twist, SCALE * k.size[i])
                    deep[i] = max(0.0, -0.3 - rig.low(js[i], up, SCALE * k.size[i]))
                if deep.max() < 0.05:
                    break
                self.up += self.even(deep, 13, 4.5) * 0.5
            for _ in range(2):  # пол на пути: кулак поднимается заранее, а не отскакивает
                sides = self.elbows(key, up)
                deep = np.zeros(k.n)
                for i in range(k.n):
                    rig.limb(js[i], up, low, self.goal[key][i], sides[i], twist, SCALE * k.size[i])
                    deep[i] = max(0.0, 0.1 - rig.low(js[i], low, SCALE * k.size[i])) * (1 - self.hold[key][i])
                for a, b in k.shots():
                    self.goal[key][a:b, 1] += bell(crest(deep[a:b], k.frames[a:b], 15), k.frames[a:b], 4) * (1 - self.hold[key][a:b])
            sides = self.elbows(key, up)
            self.sides[key] = sides
            for i in range(k.n):
                z = SCALE * k.size[i]
                goal = self.goal[key][i].copy()
                rig.limb(js[i], up, low, goal, sides[i], twist, z)
                over = rig.low(js[i], low, z)
                hold = self.hold[key][i]
                soft = 0.5 * (over + math.sqrt(over * over + 0.09))  # к полу — мягко, под пол — никогда
                want = soft * (1 - hold)
                for _ in range(8):
                    miss = rig.low(js[i], low, z) - want
                    if abs(miss) < 0.004:
                        break
                    goal[1] -= miss
                    rig.limb(js[i], up, low, goal, sides[i], twist, z)
                self.goal[key][i] = goal
        step = np.diff(k.frames, prepend=k.frames[0] - 1) / FPS
        rig.swing(js, np.maximum(step, 1 / FPS), cuts=set(k.cuts), size=SCALE * k.size)
        self.js = js
        return js

    def elbows(self, key, up):
        """Сторона локтя: угол вокруг линии «плечо — кулак». Желание (POLES) тем слабее, чем ближе рука к этому
        направлению; угол гладкий по всему плану — решается сразу, вперёд и назад."""
        k = self.k
        pole = np.array(POLES[key])
        out = [None] * k.n
        for a, b in k.shots():
            ways, wants, sure, ref = [], [], [], []
            for i in range(a, b):
                way = unit(self.goal[key][i] - self.root(key, i))
                want = unit(self.turn[i] @ self.rest["Torso"].T @ unit(pole) + np.array([0, self.up[i], 0]))
                want = want - way * (want @ way)
                size = np.linalg.norm(want)
                if ref:  # рамка едет за рукой без вращения вокруг неё, вместе с корпусом
                    r = self.turn[i] @ self.turn[i - 1].T @ ref[-1]
                    r = unit(r - way * (r @ way))
                else:
                    r = unit(want) if size > 1e-3 else unit(np.cross(way, (0.3, 0.9, 0.1)))
                ways.append(way)
                ref.append(r)
                wants.append(math.atan2(float(np.cross(r, want) @ way), float(r @ want)))
                sure.append(min(size, 1.0))
            wants, sure = np.array(wants), np.array(sure)
            for i in range(1, len(wants)):  # без перескоков через полный круг
                wants[i] += 2 * math.pi * round((wants[i - 1] - wants[i]) / (2 * math.pi))
            n = len(wants)
            weight = np.clip((sure - 0.12) / 0.5, 0, 1) ** 2 + 1e-4
            stiff = 40.0 / np.maximum(np.diff(k.frames[a:b]), 1) if n > 1 else np.zeros(0)
            bands = np.zeros((2, n))
            bands[1] = weight
            if n > 1:
                bands[1][:-1] += stiff
                bands[1][1:] += stiff
                bands[0][1:] = -stiff
            turn = solveh_banded(bands, weight * wants)
            for i in range(n):
                c, s = math.cos(turn[i]), math.sin(turn[i])
                out[a + i] = ref[i] * c + np.cross(ways[i], ref[i]) * s
        return out


# ── проверки ────────────────────────────────────────────────────────────────────────────────────────────────────────
def check(fit, title, first=0, last=10**9):
    k, rig, js = fit.k, fit.rig, fit.js
    cuts = set(k.cuts)
    bad, worst = {}, {}
    for i in range(1, k.n):
        if i in cuts or not first <= k.frames[i] < last:
            continue
        f = k.frames[i] - k.frames[i - 1]
        for up, low in rig.limbs:
            for n in (up, low):
                now = angle(js[i - 1][n][1], js[i][n][1]) / f
                old = angle(fit.was[n][i - 1][1], fit.was[n][i][1]) / f
                if now > 25 and old < 12:
                    bad.setdefault(round(k.frames[i] / 60, 2), []).append((n, round(now), round(old)))
                worst[n] = max(worst.get(n, (0, 0)), (round(now, 1), round(k.frames[i] / 60, 2)))
    print(f"DOG2_JERK {title}: кадров, где новый дёргается, а старый нет: {len(bad)}", dict(list(bad.items())[:12]))
    print("  быстрее всего, °/кадр:", worst)
    sink, over, slide = (0.0, ""), {}, {}
    for up, low in rig.limbs:
        key = up[0] + up[-1]
        for i in range(k.n):
            if not first <= k.frames[i] < last or k.size[i] < 0.9:
                continue
            h = rig.low(js[i], low, SCALE * k.size[i])
            sink = min(sink, (round(h, 2), f"{low} {k.frames[i] / 60:.2f}"))
            if fit.height[key][i] < 0.4 and fit.upright[i] > 0.9:
                over.setdefault(key, []).append((round(h, 2), round(k.frames[i] / 60, 2)))
        for name, u, v, still in fit.stands[key]:
            if still and v > u:
                p = np.array([rig.tip_at(js[i], low, SCALE)[[0, 2]] for i in range(u, v + 1)])
                slide.setdefault(key, []).append((round(float(np.ptp(p, axis=0).max()), 2), round(k.frames[u] / 60, 2)))
    print("DOG2_RIDE", title, "под землёй", sink, "· стоят, выше 0.3:", {q: (sum(h > 0.3 for h, _ in r), len(r), max(r)) for q, r in over.items()}, "· съезжает:", {q: max(r) for q, r in slide.items()})
    print("DOG2_DROP", title, "корпус приседает до", round(float(fit.drop.max()), 2), "на", round(float(k.frames[int(fit.drop.argmax())] / 60), 2))


def through(fit, title):
    """Герой внутри пса: точки его тела в выпуклых оболочках частей, глубже 0.3 стада."""
    from scipy.spatial import ConvexHull
    k, hero = fit.k, fit.k.hero
    if "Torso" not in hero:
        return
    planes = {n: ConvexHull(p).equations for n, p in fit.rig.hull.items() if not n.startswith(("Eyelid", "Chain"))}
    found = {}
    for i in range(k.n):
        if k.size[i] < 0.9:
            continue
        hips, m = hero["hips"][i][:3], mat(hero["hips"][i][3:])
        chest = m @ mat(hero["Torso"][i])
        head = chest @ mat(hero["Head"][i])
        pts = np.array([hips, hips + chest @ (0, 1, 0), hips + chest @ (0, 1.8, 0), hips + chest @ np.array((0, 2.1, 0)) + head @ (0, 0.6, 0)])
        z = SCALE * k.size[i]
        for n, eq in planes.items():
            p, r = fit.js[i][n]
            q = (pts - p) @ r / z
            deep = (-(q @ eq[:, :3].T + eq[:, 3]).max(1)).max() * z
            if deep > 0.3:
                found.setdefault(n, []).append((round(k.frames[i] / 60, 2), round(float(deep), 1)))
    out = {}
    for n, row in found.items():
        spans, start, last, top = [], row[0][0], row[0][0], row[0][1]
        for t, d in row[1:]:
            if t - last > 0.06:
                spans.append((start, last, top))
                start, top = t, d
            last, top = t, max(top, d)
        out[n] = [*spans, (start, last, top)]
    print("DOG2_THROUGH", title, "герой внутри пса (от, до, глубже всего):", out or "нет")


def aside(fit):
    """Рука задевает героя — кулак проходит рядом: сдвиг от героя заранее и плавно. True — что-то сдвинул."""
    from scipy.spatial import ConvexHull
    k, hero, moved = fit.k, fit.k.hero, False
    for t, _ in SIDES:
        low, key = "FLower" + t, "F" + t
        eq = ConvexHull(fit.rig.hull[low]).equations
        push = np.zeros((k.n, 3))
        for i in range(k.n):
            z = SCALE * k.size[i]
            if k.size[i] < 0.9:
                continue
            m = mat(hero["hips"][i][3:]) @ mat(hero["Torso"][i])
            pts = hero["hips"][i][:3] + np.array([m @ (0, y, 0) for y in (0, 1, 2, 2.7)])
            p, r = fit.js[i][low]
            deep = (-((pts - p) @ r / z @ eq[:, :3].T + eq[:, 3]).max(1)).max() * z
            if deep > 0:
                way = p + r @ fit.rig.hull[low].mean(0) * z - pts[1]
                way[1] = 0
                push[i] = unit(way) * (deep + 0.8)
        if np.abs(push).max() > 0:
            moved = True
            size = np.linalg.norm(push, axis=1)
            for a, b in runs(size > 0):
                way = unit(push[a:b + 1].sum(0))
                one = np.zeros(k.n)
                one[a:b + 1] = size[a:b + 1].max()
                fit.want[key] += np.outer(fit.even(one, 13, 5), way)
    return moved


# ── запись ──────────────────────────────────────────────────────────────────────────────────────────────────────────
LIMIT = 190_000  # знаков на модуль, как у Config/BossFight
SPACE = 0.005  # стадов в единице, как у Config/BossFight
# Следы старых лап из World/BossFightHits.STEPS (секунда, вправо, вперёд): новому псу — места его кулаков и ступней.
OLD_STEPS = [(3.15, 7.6, 107.7), (3.23, -0.5, 104.8), (3.45, 6.5, 85.7), (3.53, -0.8, 82.1), (3.82, 6, 79.7), (3.9, -2.2, 75.9), (4.13, 4.9, 55), (4.22, -2.4, 51.4),
             (4.35, 5, 53.7), (4.4, -2.9, 51.9), (4.68, 4.6, 38.1), (6.18, 3.6, 0.5), (6.18, -3.6, 0.5), (6.28, 4, 11.6), (6.28, -4, 11.6), (6.78, -4.5, 2), (6.9, -2, -1),
             (6.93, 0.3, 12), (7.08, -7.2, 3.8), (7.13, 5.7, 6.2), (7.85, -4.4, -4.7), (7.85, -10.1, 1.6), (7.85, 4, 3.3), (7.85, -1.4, 9.2), (10.45, -12, 0.5), (10.52, -12, -9.6),
             (10.7, 0.3, -2.6), (10.88, -2.9, 5), (11.12, -8.2, -6.5), (11.62, 2, 3.2), (11.73, -4.9, 6.6), (12.32, -2.5, -8.2), (12.32, -9.1, -5.8), (13.15, 1.2, 8.6), (13.23, -7.4, -2.1),
             (13.4, 1.8, -1.8), (13.42, -5.3, 9.3), (14.03, 2.3, -0.4), (14.23, -4.2, 0.7), (14.38, 3.9, 12), (14.52, -4, 12.8), (14.63, 3.5, 2.5), (14.63, -3.6, 2.5), (14.65, 4, 13.2),
             (15.17, 4.1, -0.5), (15.23, -3, -1.6), (15.58, 4.6, 3.9), (15.67, -3.4, 2.4), (15.88, 4.2, -12.6), (15.97, -3, -14.6), (16.23, 4.6, -12.3), (16.3, -3.4, -14.8), (18.35, 3.8, -54),
             (18.35, -3.8, -54), (19.28, 0.2, -60), (19.38, -1.1, -51.9), (20.6, 3.5, -60.4), (20.65, -6.6, -68.1), (20.67, -7.4, -60.1), (21.07, 3.3, -58.1), (21.12, -5, -58), (21.15, 2.7, -68.9), (21.22, -5, -68.7)]


def steps(fit):
    """Те же касания, но под новым кулаком или ступнёй: ближайшая к следу старая лапа — её новое место в тот же миг."""
    k, out = fit.k, []
    for t, x, ahead in OLD_STEPS:
        i = int(np.argmin(np.abs(k.frames - (t + 0.03) * 60)))
        key = min(PAW, key=lambda q: math.hypot(fit.paw[q][i][0] - x, fit.paw[q][i][2] + ahead))
        miss = math.hypot(fit.paw[key][i][0] - x, fit.paw[key][i][2] + ahead)
        if miss > 4:
            print(f"DOG2_STEP {t}: старая лапа далеко от следа — {miss:.1f}")
        tip = fit.rig.tip_at(fit.js[i], ("FLower" if key[0] == "F" else "BLower") + key[1], SCALE)
        out.append((t, round(float(tip[0]), 1), round(-float(tip[2]), 1)))
    return out


def lua(v):
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k} = {x:g}" for k, x in v.items()) + " }"
    return "{ " + ", ".join(json.dumps(x) for x in v) + " }"


def write(rig, fight, last):
    import base64
    import struct
    names = [n for n in rig.order if n != "Torso" and not n.startswith("Eyelid")]
    raw = bytearray()
    for fit in (fight, last):
        k = fit.k
        for i, j in enumerate(fit.js):
            p, m = j["Torso"]
            row = [*(p / SPACE), *(quat(m) * 32767)]
            for n in names:
                row += list(quat(j[rig.parent[n]][1].T @ j[n][1])[:3] * 32767)
            assert all(abs(v) <= 32767.5 for v in row), (k.frames[i], row[:3])
            raw += struct.pack(f"<{len(row)}h", *[max(-32767, min(32767, round(v))) for v in row])
    width = 7 + 3 * len(names)
    text = base64.b64encode(bytes(raw)).decode()
    parts = [text[i:i + LIMIT] for i in range(0, len(text), LIMIT)]
    folder = os.path.join(ROOT, "src", "shared", "Config", "BossFightDog2")
    os.makedirs(folder, exist_ok=True)
    head = "Сгенерировано scripts/bosses2/dog2_fight.py — руками не править."
    for i, part in enumerate(parts):
        with open(os.path.join(folder, f"Part{i + 1}.luau"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f'-- Новый пёс в бою (D142), дорожки, часть {i + 1} из {len(parts)}. {head}\n\nreturn "{part}"\n')
    tip = lambda key, t: fight.rig.tip_at(fight.js[int(np.argmin(np.abs(fight.k.frames - t * 60)))], ("FLower" if key[0] == "F" else "BLower") + key[1], SCALE)
    slam = (tip("FL", 12.4) + tip("FR", 12.4)) / 2
    hook, land = tip("FL", 10.55), (tip("FL", 18.4) + tip("FR", 18.4)) / 2
    at = lambda p: {"x": round(float(p[0]), 1), "ahead": round(-float(p[2]), 1)}
    lines = [
        "--!strict", "-- Новый пёс (D142) в бою D139 и в конце боя D140: корпус и повороты всех частей, строка к строке с ключами",
        "-- Config/BossFight (Move), следом — конец боя, кадры 1/60 с. Строка — int16: корпус (место × Space, кватернион), потом по",
        "-- три числа кватерниона на часть из Joints. Steps — касания кулаков и ступней {секунда, вправо, вперёд}; Slam, Hook, Land —",
        f"-- середина ударов на 12,35, 10,54 и 18,38 с. {head}",
        "-- Читает Shared/BossFightClip. Ни от чего не зависит.", "", "return {",
        f"\tJoints = {lua(names)},", f"\tWidth = {width},", f"\tCount = {fight.k.n},", f"\tEndFrom = {int(last.k.frames[0])},", f"\tEndCount = {last.k.n},", f"\tSpace = {SPACE},",
        f"\tBytes = {len(raw)},", f"\tSlam = {lua(at(slam))},", f"\tHook = {lua(at(hook))},", f"\tLand = {lua(at(land))},",
        "\tSteps = {", *[f"\t\t{{ {t:g}, {x:g}, {z:g} }}," for t, x, z in steps(fight)], "\t},",
        "\tParts = {", *[f"\t\trequire(script.Part{i + 1})," for i in range(len(parts))], "\t},", "}", ""]
    with open(os.path.join(folder, "init.luau"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print(f"DOG2_FIGHT частей модуля {len(parts)}, знаков {len(text)}, строк {fight.k.n} + {last.k.n}, чисел в строке {width}; удар {at(slam)}, крюк {at(hook)}, приземлился {at(land)}")


def save_dump(path, takes):
    out = {}
    for name, fit in takes.items():
        k = fit.k
        out[name] = {"frames": [int(f) for f in k.frames], "size": list(k.size), "js": [{n: [*map(float, p), *map(float, quat(m))] for n, (p, m) in j.items()} for j in fit.js],
                     "old": [{n: [*map(float, fit.was[n][i][0]), *map(float, quat(fit.was[n][i][1]))] for n in fit.was} for i in range(k.n)]}
    with open(path, "w") as f:
        json.dump(out, f)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rig = Rig("Boss1Dog2")
    with open(os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "clip.json"), encoding="utf-8") as f:
        clip = json.load(f)
    with open(sys.argv[1], encoding="utf-8") as f:
        end = json.load(f)
    fight = Fit(rig, clip_take(clip), [meet, open_side, nose])
    fight.solve()
    if aside(fight):
        fight.solve()
    check(fight, "бой", 182, 2116)
    through(fight, "бой")
    last = Fit(rig, end_take(end), [tuck])
    last.solve()
    check(last, "конец")
    if "--check" not in sys.argv:
        write(rig, fight, last)
    if "--dump" in sys.argv:
        save_dump(sys.argv[sys.argv.index("--dump") + 1], {"fight": fight, "end": last})


if __name__ == "__main__":
    main()
