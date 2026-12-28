"""Клипы босса с длинными руками (D142): стойка на кулаках, шаг, лай, рёв и удар на двух ногах, сон, пробуждение, моргание.

Берёт скелет и принятые позы (fist_rig.Rig: fists, roar, slam, sleep), пишет для игры (руками не править):
  src/shared/Config/<Имя>Rig.luau — части, точки вращения, позы stand, combat, sleep;
  src/shared/Config/<Имя>Clips/   — init.luau и по модулю на клип, формат Shared/BossClips.
Клип — дорожки чисел (корпус, голова, руки, ноги) с ключами в разное время; между ключами — плавно и без перелёта
(PCHIP). Стоящие кулаки и ступни стоят на месте: их точка постоянна, меняется только тело. Числа ниже — доли поз и
стады этого сложения, поэтому клипы годятся и другим боссам с такими же позами.
Запуск: python scripts/bosses2/fist_clips.py Boss1Dog2 [--check] [--dump файл.json]
Зависит от: fist_rig.py, numpy, scipy; длительности — Config/Battle.Timeline.
"""

import json
import math
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from boss4_to_luau import LIMIT, lua_str, num, vec, write as save  # noqa: E402
from fist_rig import ROOT, SIDES, Rig, angle, euler, quat, smooth  # noqa: E402

LEAD = "начало выпада в игре (AttackAt)"
LIMBS = ("FL", "FR", "BL", "BR")
WIDE = {"pos": 3, "turn": 3, "head": 3, "jaw": 1, "tail": 3, "ears": 2, "lid": 1}
for _l in LIMBS:
    WIDE |= {_l + ".goal": 3, _l + ".pole": 3, _l + ".twist": 2, _l + ".h": 1, _l + ".plant": 1}
WALK = {"speed": 10.0, "period": 0.74}  # скорость босса по карте — Config/Battle.Bosses[N].Speed


def stance(rig, name, feet=None):
    """Принятая поза числами. feet — ступни другой позы: стоять на том же месте, корпус сдвигается следом."""
    j = rig.poses[name]
    m = {n: j[n][1] for n in j}
    s = {"pos": j["Torso"][0].copy(), "turn": euler(m["Torso"]), "head": euler(m["Torso"].T @ m["Head"]), "jaw": euler(m["Head"].T @ m["Jaw"])[:1],
         "tail": euler(m["Torso"].T @ m["Tail"]), "ears": euler(m["Head"].T @ m["EarL"])[:2], "lid": np.array([0.0 if name == "sleep" else 1.0])}
    for up, low in rig.limbs:
        key = up[0] + up[-1]
        tip, pole, twist = rig.read(j, up, low)
        ground = rig.low(j, low)
        s |= {key + ".goal": tip, key + ".pole": pole, key + ".twist": np.array(twist), key + ".h": np.array([0.0]), key + ".plant": np.array([1.0 if ground < 0.5 else 0.0])}
    if feet is not None:
        shift = sum(feet[k + ".goal"] - s[k + ".goal"] for k in ("BL", "BR")) / 2
        shift[1] = 0
        for k in s:
            if k == "pos" or k in ("FL.goal", "FR.goal"):
                s[k] = s[k] + shift
        for k in ("BL", "BR"):
            s[k + ".goal"] = np.array([feet[k + ".goal"][0], s[k + ".goal"][1], feet[k + ".goal"][2]])
    return s


def mix(s, **more):
    """Поза с правками: add_<дорожка> — прибавить, иначе — заменить. F_ и B_ — сразу обе руки или ноги (зеркально)."""
    s = {k: v.copy() for k, v in s.items()}
    for k, v in more.items():
        add = k.startswith("add_")
        k = k[4:] if add else k
        v = np.atleast_1d(np.array(v, float))
        names = [k.replace("_", ".")]
        if k[:2] in ("F_", "B_"):
            names = [k[0] + t + "." + k[2:] for t, _ in SIDES]
        for n in names:
            own = v.copy()
            if len(names) == 2 and n[1] == "R" and n[3:] in ("goal", "pole"):
                own[0] = -own[0]
            s[n] = s[n] + own if add else own
    return s


class Clip:
    def __init__(self, rig, name, title, duration, loop=False, fps=30, events=None, ends=(None, None)):
        self.ends = ends  # какими позами скелета клип начинается и кончается
        self.rig, self.name, self.title, self.duration, self.loop, self.fps = rig, name, title, duration, loop, fps
        self.events, self.keys, self.after = events or {}, {k: [] for k in WIDE}, []

    def key(self, t, s, only=None, skip=()):
        for k, v in s.items():
            if (only is None or any(k.startswith(o) for o in only)) and not any(k.startswith(o) for o in skip):
                self.keys[k].append((t, np.array(v, float)))
        return self

    def set(self, t, **more):
        """Ключ отдельных дорожек."""
        for k, v in more.items():
            v = np.atleast_1d(np.array(v, float))
            names = [k[0] + side + "." + k[2:] for side, _ in SIDES] if k[:2] in ("F_", "B_") else [k.replace("_", ".")]
            for n in names:
                own = v.copy()
                if len(names) == 2 and n[1] == "R" and n[3:] in ("goal", "pole"):
                    own[0] = -own[0]
                self.keys[n].append((t, own))
        return self

    def step(self, limb, a, b, s, lift):
        """Переставить кулак или ступню с мига a к b: до a стоит, поднимается на lift, встаёт в место позы s."""
        track = self.keys[limb + ".goal"]
        was = track[-1][1]
        track.append((a, was.copy()))
        self.keys[limb + ".h"] += [(a, np.array([0.0])), ((a + b) / 2, np.array([lift])), (b, np.array([0.0]))]
        for k in ("goal", "pole", "twist"):
            if k != "goal":
                self.keys[f"{limb}.{k}"].append((a, self.keys[f"{limb}.{k}"][-1][1].copy()))
            self.keys[f"{limb}.{k}"].append((b, s[f"{limb}.{k}"].copy()))
        return self

    def also(self, fn):
        """Поправка кадра: fn(числа, секунда)."""
        self.after.append(fn)
        return self

    def stick(self, rows, js, up, low, near=0.7):
        """Кулак или ступня отрывается и встаёт на одном месте: пока близко к полу, вбок почти не едет."""
        key, high = up[0] + up[-1], [self.rig.low(j, low) for j in js]
        n, runs, i = len(js), [], 0
        while i < n:
            if high[i] < 0.02:
                a = i
                while i + 1 < n and high[i + 1] < 0.02:
                    i += 1
                runs.append((a, i))
            i += 1
        change = False
        for a, b in runs:
            if a == 0 and b == n - 1:
                continue
            spot = rows[0 if a == 0 else n - 1 if b == n - 1 else (a + b) // 2][key]["goal"].copy()
            for i in range(a, b + 1):
                rows[i][key]["goal"][[0, 2]] = spot[[0, 2]]
            for row in (range(a - 1, -1, -1), range(b + 1, n)):
                air = []  # до верхней точки шага: дальше кулак идёт уже к другому месту
                for i in row:
                    if high[i] < 0.02 or (air and high[i] < high[air[-1]] - 1e-4):
                        break
                    air.append(i)
                top = min(near, high[air[-1]]) if air else near
                for i in air:
                    if high[i] < top:
                        g = rows[i][key]["goal"]
                        g[[0, 2]] = spot[[0, 2]] + (g[[0, 2]] - spot[[0, 2]]) * smooth(high[i] / top)
            change = True
        return change

    def frames(self):
        n = int(round(self.duration * self.fps))
        times = [i / self.fps for i in range(n if self.loop else n + 1)]
        curves = {}
        for k, row in self.keys.items():
            row = sorted(row, key=lambda q: q[0])
            seen = {}
            for t, v in row:
                seen[round(t, 5)] = v
            ts, vs = list(seen), list(seen.values())
            if self.loop:
                span = self.duration
                ts, vs = [t - span for t in ts] + ts + [t + span for t in ts], vs * 3
                keep = [i for i in range(len(ts)) if i == 0 or ts[i] - ts[i - 1] > 1e-6]
                ts, vs = [ts[i] for i in keep], [vs[i] for i in keep]
            else:
                ts, vs = [ts[0] - 0.2, *ts, ts[-1] + 0.2], [vs[0], *vs, vs[-1]]  # в концах клипа — покой
            curves[k] = PchipInterpolator(ts, np.array(vs), axis=0)
        rows = []
        for t in times:
            flat = {k: c(t) for k, c in curves.items()}
            for fn in self.after:
                fn(flat, t)
            rows.append(shape(flat))
        self.lids = [s["lid"] for s in rows]
        js = [self.rig.solve(s) for s in rows]
        if not self.loop:
            for up, low in self.rig.limbs:
                if self.stick(rows, js, up, low):
                    js = [self.rig.solve(s) for s in rows]
        self.rig.swing(js, 1 / self.fps, loop=self.loop)
        return times, js


def shape(flat):
    s = {k: v for k, v in flat.items() if "." not in k}
    s["jaw"], s["lid"] = float(flat["jaw"][0]), float(flat["lid"][0])
    for k in LIMBS:
        s[k] = {"goal": flat[k + ".goal"], "pole": flat[k + ".pole"], "twist": tuple(flat[k + ".twist"]), "h": max(0.0, float(flat[k + ".h"][0])), "plant": min(1.0, max(0.0, float(flat[k + ".plant"][0])))}
    return s


def wave(t, period, phase=0.0):
    return math.sin(2 * math.pi * (t / period + phase))


def blink(at, long=0.26):
    """Моргание: веко вниз и вверх."""
    def fn(s, t):
        u = (t - at) / long
        if 0 < u < 1:
            s["lid"] = s["lid"] * (1 - smooth(min(u / 0.35, (1 - u) / 0.5)))
    return fn


def make(rig):
    """Все клипы. Повороты — градусы (p — носом вниз), места — стады от середины между ступнями."""
    F = stance(rig, "fists")
    R, S, Z = (stance(rig, k, F) for k in ("roar", "slam", "sleep"))
    Z = mix(Z, add_pos=(0, 0.08, 0))
    combat = mix(F, add_turn=(5, 0, 0), add_pos=(0, -0.25, 0.15), add_head=(-7, 0, 0), jaw=2, ears=(-20, 0), add_F_goal=(0.35, 0, 0.35))
    out = []

    def clip(*a, **k):
        out.append(Clip(rig, *a, **k))
        return out[-1]

    # ── сон: дышит спиной, ухо дёргается
    c = clip("sleep_idle", "Сон", 6.4, loop=True, fps=15, ends=("sleep", "sleep")).key(0, Z)

    def breath(s, t):
        k = wave(t, 3.2)
        s["pos"] = s["pos"] + np.array([0, 0.09 * (k + 0.8), 0.02 * k])
        s["turn"] = s["turn"] + np.array([-0.9 * k, 0, 0])
        s["head"] = s["head"] + np.array([0.9 * k + 0.8 * wave(t, 3.2, -0.1), 0, 0])
        s["tail"] = s["tail"] + np.array([0, 0, 5 * wave(t, 6.4)])
        u = (t - 4.9) / 0.36
        if 0 < u < 1:
            s["ears"] = s["ears"] + np.array([0, 16 * math.sin(3 * math.pi * u) * (1 - u)])
    c.also(breath)

    # ── проснулся (1,0), встал на кулаки (0,9), в стойку (0,5)
    c = clip("wake", "Проснулся", 2.4, ends=("sleep", "combat"))
    up = mix(Z, add_turn=(-7, 0, 0), add_pos=(0, 0.15, 0), add_head=(-20, 0, 0), jaw=-18, ears=(-6, 0), lid=1)
    c.key(0, Z).set(0.18, lid=0).set(0.34, lid=0.5).set(0.46, lid=0.15).set(0.66, lid=1)
    c.key(0.12, Z, only=("head", "jaw", "ears")).key(0.8, up, only=("turn", "pos", "head", "jaw", "ears")).key(1.0, up, only=("turn", "pos", "head", "jaw", "ears"))
    c.step("FL", 1.0, 1.32, F, 0.5).step("FR", 1.2, 1.52, F, 0.5)
    c.key(1.0, Z, only=("B", "tail", "F"), skip=("FL.goal", "FR.goal", "FL.h", "FR.h", "FL.pole", "FR.pole", "FL.twist", "FR.twist"))
    c.key(1.4, mix(F, add_turn=(8, 4, 0), add_pos=(0.1, -0.7, 0.1), add_head=(4, 0, 0)), only=("turn", "pos", "head"))
    c.key(1.78, F, only=("turn", "pos", "head", "jaw", "ears", "tail", "B", "FL.plant", "FR.plant")).key(1.9, F, only=("turn", "pos", "head", "jaw", "ears"))
    c.step("FL", 2.0, 2.2, combat, 0.35).step("FR", 2.12, 2.32, combat, 0.35)
    c.key(2.4, combat, only=("turn", "pos", "head", "jaw", "ears", "lid"))

    # ── стойка в бою: переминается, дышит, рычит, моргает
    c = clip("combat_idle", "Стойка на кулаках", 3.6, loop=True, fps=15, ends=("combat", "combat")).key(0, combat)

    def sway(s, t):
        k = wave(t, 1.8)
        s["pos"] = s["pos"] + np.array([0.16 * wave(t, 3.6), -0.08 * (1 - math.cos(2 * math.pi * t / 1.8)), 0.05 * k])
        s["turn"] = s["turn"] + np.array([1.2 * k, 1.6 * wave(t, 3.6), 2.2 * wave(t, 3.6)])
        s["head"] = s["head"] + np.array([-1.6 * k, -1.2 * wave(t, 3.6), -3.2 * wave(t, 3.6)])
        s["jaw"] = s["jaw"] + 5 * max(0.0, wave(t, 3.6, -0.5)) ** 2
        s["tail"] = s["tail"] + np.array([0, 0, 9 * wave(t, 1.8)])
    c.also(sway).also(blink(2.35))

    # ── шаг: правый кулак с левой ступнёй и наоборот
    long, period = WALK["speed"] * WALK["period"], WALK["period"]
    c = clip("walk", "Шаг на кулаках", period, loop=True).key(0, mix(F, add_turn=(4, 0, 0), add_head=(-5, 0, 0), jaw=0, ears=(-14, 0), add_pos=(0, -0.05, 0)))
    gait = {"FL": (0.0, 0.52, 0.55, 0.75), "FR": (0.5, 0.52, 0.55, 0.75), "BR": (0.06, 0.44, 0.35, 0.55), "BL": (0.56, 0.44, 0.35, 0.55)}

    def walk(s, t):
        k = t / period
        turn = math.sin(2 * math.pi * k)
        s["pos"] = s["pos"] + np.array([0.16 * math.sin(2 * math.pi * (k - 0.12)), 0.13 * math.cos(4 * math.pi * (k - 0.02)), 0.12 * math.sin(4 * math.pi * k)])
        s["turn"] = s["turn"] + np.array([2.0 * math.cos(4 * math.pi * (k - 0.1)), 3.0 * turn, -8.0 * math.cos(2 * math.pi * k)])
        s["head"] = s["head"] + np.array([-2.0 * math.cos(4 * math.pi * (k - 0.16)), -2.0 * turn, 6.5 * math.cos(2 * math.pi * k)])
        s["tail"] = s["tail"] + np.array([0, 0, 12 * math.sin(2 * math.pi * (k - 0.1))])
        for limb, (at, duty, ahead, lift) in gait.items():
            u, half = (k - at) % 1.0, long * duty / 2
            if u < duty:
                z, h = half - long * u, 0.0
            else:
                q = (u - duty) / (1 - duty)
                slope = -long * (1 - duty)  # скорость опоры: ступня уходит и приходит без рывка
                z = -half * (2 * q**3 - 3 * q * q + 1) + slope * (q**3 - 2 * q * q + q) + half * (3 * q * q - 2 * q**3) + slope * (q**3 - q * q)
                h = lift * math.sin(math.pi * q) ** 1.5
            s[limb + ".goal"] = s[limb + ".goal"] + np.array([0, 0, z + ahead])
            s[limb + ".h"] = np.array([h])
    c.also(walk)

    # ── удар двумя кулаками: встал на две ноги, кулаки над головой, обрушил на землю
    c = clip("slam", "Удар двумя кулаками", 1.45, ends=("combat", "combat"), events={LEAD: 0.62, "кулаки в землю": 0.8})
    low = mix(combat, add_turn=(6, 0, 0), add_pos=(0, -0.45, -0.25), add_head=(-6, 0, 0), jaw=-6)
    down = mix(F, add_turn=(21, 0, 0), add_pos=(0, -0.75, 0.55), add_head=(-24, 0, 0), jaw=20, ears=(-30, 0), add_F_goal=(-1.0, 0, 1.9))
    c.key(0, combat).key(0.14, low, only=("turn", "pos", "head", "jaw")).key(0.14, combat, only=("F",))
    c.key(0.52, S, skip=("B", "lid", "tail")).key(0.62, S, only=("F", "head", "jaw"))
    c.key(0.62, mix(S, add_turn=(-3, 0, 0)), only=("turn", "pos"))
    c.set(0.33, F_goal=(3.4, 7.4, 5.4), F_pole=(1.0, -0.3, 0.0), F_plant=0)  # вверх — перед собой, локти наружу
    c.set(0.71, F_goal=(2.6, 9.2, 6.6), F_pole=(1.0, 0.0, -0.1), F_plant=0)
    c.key(0.8, down).key(0.95, down, only=("turn", "pos", "head", "jaw", "F", "B"))
    c.step("FL", 1.05, 1.27, combat, 0.35).step("FR", 1.15, 1.37, combat, 0.35).key(1.42, combat, only=("turn", "pos", "head", "jaw", "ears", "tail", "B"))

    # ── удар одним кулаком
    c = clip("swipe", "Удар кулаком", 1.2, ends=("combat", "combat"), events={LEAD: 0.45, "кулак впереди": 0.65})
    wind = mix(combat, add_turn=(-10, 4, -24), add_pos=(0.1, 0.2, -0.45), add_head=(8, 0, 20), jaw=6)
    wind |= {"FR.goal": np.array([-4.7, 5.6, -0.6]), "FR.pole": np.array([-0.5, 0.2, -1.0]), "FR.plant": np.array([0.0])}
    hit = mix(combat, add_turn=(4, -4, 26), add_pos=(-0.1, -0.2, 0.6), add_head=(-4, 0, -20), jaw=20)
    hit |= {"FR.goal": np.array([-0.7, 4.0, 8.3]), "FR.pole": np.array([-1.0, 0.1, 0.0]), "FR.plant": np.array([0.0])}
    c.key(0, combat).key(0.06, combat, only=("FR",)).key(0.4, wind, skip=("FL", "B")).key(0.47, wind, only=("turn", "pos", "head", "jaw", "FR"))
    c.key(0.65, hit, skip=("FL", "B")).key(0.74, hit, only=("turn", "pos", "head", "jaw", "FR")).key(1.12, combat)

    # ── вздрогнул от удара
    c = clip("hit", "Вздрогнул", 0.42, ends=("combat", "combat")).key(0, combat).key(0.09, mix(combat, add_turn=(-9, 5, 0), add_pos=(0, 0.1, -0.5), add_head=(-10, -8, 6), jaw=12, ears=(-32, 0)), skip=("F", "B", "lid", "tail"))
    c.key(0.42, combat).set(0.06, lid=0.2).set(0.2, lid=0.2).set(0.34, lid=1)

    # ── победа: два раза гавкнул на кулаках, встал и заревел
    c = clip("victory", "Лай и рёв", 2.2, ends=("combat", "stand"), events={"лай": 0.14, "рёв": 1.05})
    bark = mix(F, add_turn=(-5, 0, 0), add_pos=(0, 0.1, 0.25), add_head=(-13, 0, 0), jaw=22, ears=(-28, 0))
    shut = mix(F, add_turn=(2, 0, 0), add_pos=(0, -0.12, 0), add_head=(2, 0, 0), jaw=-10, ears=(-8, 0))
    body = ("turn", "pos", "head", "jaw", "ears")
    c.key(0, combat).key(0.06, shut, only=body).key(0.16, bark, only=body).key(0.34, shut, only=body).key(0.44, bark, only=body)
    c.key(0.64, mix(F, add_turn=(7, 0, 0), add_pos=(0, -0.45, -0.1), add_head=(4, 0, 0), jaw=-22), only=body)
    c.key(0.64, combat, only=("F", "tail", "B"))
    c.key(0.98, R, skip=("lid", "B")).key(1.72, R, skip=("lid", "B")).key(0.98, R, only=("B",))

    def shiver(s, t):
        k = smooth((t - 0.95) / 0.15) * (1 - smooth((t - 1.55) / 0.2))
        s["head"] = s["head"] + np.array([2.2 * k * math.sin(t * 58), 1.8 * k * math.sin(t * 41), 3.0 * k * math.sin(t * 9)])
        s["jaw"] = s["jaw"] + 3.5 * k * math.sin(t * 63)
        s["turn"] = s["turn"] + np.array([1.0 * k * math.sin(t * 37), 1.4 * k * math.sin(t * 9 + 1), 0])
        s["tail"] = s["tail"] + np.array([0, 0, 10 * math.sin(t * 9)]) * smooth(t / 0.2) * (1 - smooth((t - 1.8) / 0.35))
    c.also(shiver).key(2.04, mix(F, add_turn=(5, 0, 0), add_pos=(0, -0.3, 0), jaw=-8)).key(2.2, F)

    # ── поражение: осел на грудь, голова кружится, встал
    c = clip("defeat", "Голова кружится", 2.4, ends=("combat", "stand"))
    out_ = mix(F, add_turn=(8, 0, 0), add_pos=(0, -1.15, 0), add_head=(20, 0, 0), jaw=8, ears=(14, 0), lid=0.55, add_F_goal=(0.5, 0, 0.9))
    c.key(0, combat).key(0.12, mix(combat, add_turn=(-12, 6, 0), add_pos=(0, 0.15, -0.6), add_head=(-14, -8, 8), jaw=16), only=body)
    c.step("FL", 0.2, 0.45, out_, 0.4).step("FR", 0.3, 0.55, out_, 0.4).key(0.7, out_, only=(*body, "lid", "B", "tail")).key(1.75, out_, only=(*body, "lid", "B", "tail"))

    def dizzy(s, t):
        k = smooth((t - 0.6) / 0.3) * (1 - smooth((t - 1.6) / 0.35))
        s["head"] = s["head"] + np.array([3 * math.cos(t * 7), 9 * math.sin(t * 7), 8 * math.cos(t * 7)]) * k
        s["turn"] = s["turn"] + np.array([0, 2.5 * math.sin(t * 7 - 0.6), 0]) * k
    c.also(dizzy).step("FL", 1.8, 2.02, F, 0.35).step("FR", 1.95, 2.17, F, 0.35).key(2.35, F, only=(*body, "lid", "B", "tail"))

    # ── лёг и уснул
    c = clip("fall_asleep", "Засыпает", 1.6, ends=("stand", "sleep"))
    c.key(0, F).key(0.12, F).step("FL", 0.12, 0.5, Z, 0.35).step("FR", 0.3, 0.68, Z, 0.35)
    c.key(0.5, mix(F, add_turn=(7, 0, 0), add_pos=(0, -0.7, 0.05), add_head=(6, 0, 0), jaw=-12, ears=(0, 0)), only=("turn", "pos", "head", "jaw", "ears"))
    c.key(1.2, mix(Z, add_head=(-8, 0, 0), jaw=-14), only=("turn", "pos", "head", "jaw", "ears", "tail", "B")).key(1.55, Z, only=("turn", "pos", "head", "jaw", "ears", "tail", "B"))
    c.set(0.8, lid=1).set(1.0, lid=0.35).set(1.14, lid=0.6).set(1.45, lid=0)
    return out, {"stand": F, "combat": combat, "sleep": Z, "roar": R}


# ── запись и проверки ────────────────────────────────────────────────────────────────────────────────────────────────────────
TITLES = {
    "Boss1Dog2": ("Boss1Dog2", "босса 1 «Сторожевой пёс» (новая модель, D142)", "4A3B30"),
    "Boss1Dog2Flex": ("Boss1Dog2", "босса 1 «Сторожевой пёс» (новая модель с гибким телом, D142)", "4A3B30"),
}
ATTACK = {"bite": "slam", "swipe": "swipe"}  # вид выпада в игре → клип
HEAD = ("Neck", "Head", "Jaw", "EyelidL", "EyelidR", "EarL", "EarR")
ROOF = ("sleep_idle", "victory", "fall_asleep")  # что босс делает на крыше музея
LIVE = ("wake", "combat_idle")  # и что ещё — у живого на крыше (roof в write), вместе с его делами


def pose12(rig, j):
    """Поза как в Config/*Rig: сдвиг и матрица поворота по строкам на каждую часть."""
    return {n: [*p, *m.reshape(9)] for n, (p, m) in rig.turns(j).items()}


def box(rig, js):
    pts = [p + rig.hull[n] @ m.T for j in js for n, (p, m) in j.items()]
    return np.min([q.min(0) for q in pts], 0), np.max([q.max(0) for q in pts], 0)


def write(rig, made, still, here="scripts/bosses2/fist_clips.py", idle=None, roof=()):
    """roof — дела босса, который живёт на крыше (D142 п. 12): место на крыше — по всем этим позам, низ — подошвы."""
    name, title, color = TITLES[rig.name]
    config = os.path.join(ROOT, "src", "shared", "Config")
    folder = os.path.join(config, name + "Clips")
    parts, order = rig.data["parts"], rig.order
    live = (*ROOF, *(LIVE if roof else ()), *roof)
    lo, hi = box(rig, [j for c, _, js in made if c.name in live for j in js])
    if roof:
        lo[1] = 0.0
    out = [
        f"-- Скелет {title} для Motor6D: части, точки вращения, габариты, позы и клипы. Стоит и ходит",
        f"-- на кулаках. Сгенерировано {here} — руками не править. Оси Roblox, стады; лицо смотрит в +Z",
        "-- модели. pivot — точка вращения в покое (подошвы на y = 0), center и size — габарит меша от неё. AttackClips — вид",
        "-- выпада → клип; HeadParts — вздрагивают при ударе поверх выпада; Room — сколько места занимает на крыше музея",
        "-- (сон, рёв, засыпание вместе — Config/RoofBossRules). Зависит только от Config/" + name + "Clips.",
        "",
        "return {",
        f"\tScale = {num(rig.data.get('scale', 1), 4)},",
        "\tOrder = { " + ", ".join(lua_str(n) for n in order) + " },",
        "\tParts = {",
    ]
    for n in order:
        p = parts[n]
        up = lua_str(p["parent"]) if p["parent"] else "nil"
        out.append(f"\t\t{n} = {{ parent = {up}, pivot = {vec(p['pivot'])}, center = {vec(p['center'])}, size = {vec(p['size'])}, map = {lua_str(p['map'])}, color = {lua_str(color)} }},")
    out += ["\t},", "\tPoses = {"]
    for k, j in still.items():
        rows = pose12(rig, j)
        out.append(f"\t\t{k} = {{")
        out += [f"\t\t\t{n} = {{ " + ", ".join(num(c, 4) for c in rows[n]) + " }," for n in order]
        out.append("\t\t},")
    out += ["\t},", f"\tClips = require(script.Parent.{name}Clips),",
            "\tAttackClips = { " + ", ".join(f"{k} = {lua_str(v)}" for k, v in ATTACK.items()) + " },",
            f"\tAttackDefault = {lua_str(ATTACK['bite'])},",
            "\tHeadParts = { " + ", ".join(lua_str(n) for n in HEAD if n in rig.parent) + " },",
            f"\tRoom = {{ Min = {vec(lo)}, Max = {vec(hi)} }},"]
    if idle:
        out += ["\t-- случайные дела в стойке: раз в Every ± Spread секунд, у всех игроков одни и те же (Shared/BossClips)",
                f"\tIdle = {{ Every = {num(idle['Every'], 2)}, Spread = {num(idle['Spread'], 2)}, Clips = {{ " + ", ".join(lua_str(k) for k in idle["Clips"]) + " } },"]
    if roof:
        long = {c.name: c.duration for c, _, _ in made}
        out += ["\t-- дела босса, живущего на крыше музея (Shared/RoofBossLife): клип и сколько секунд; Room — и по ним, низ — подошвы",
                "\tRoof = { " + ", ".join(f"{{ {lua_str(k)}, {num(long[k], 3)} }}" for k in roof) + " },"]
    out.append("}")
    save(os.path.join(config, name + "Rig.luau"), "\n".join(out) + "\n")

    os.makedirs(folder, exist_ok=True)
    names = {}
    for c, _, js in made:
        rows = [rig.turns(j) for j in js]
        moved = [n for n in order if any(np.abs(r[n][0]).max() > 5e-4 for r in rows)]
        data = []
        for r in rows:
            line = []
            for n in order:
                line += [num(v, 4) for v in quat(r[n][1])]
                if n in moved:
                    line += [num(v, 3) for v in r[n][0]]
            data.append("\t\t" + ", ".join(line) + ",")
        names[c.name] = "".join(w.capitalize() for w in c.name.split("_"))
        text = "\n".join([
            f"-- Клип «{c.title}» {title}. Сгенерировано {here} — руками не править. data: по кадрам, в",
            "-- каждом — части по Order: кватернион qx, qy, qz, qw, а у частей из moved ещё сдвиг x, y, z — Transform сустава.",
            "-- Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "", "return {",
            f"\tname = {lua_str(c.name)},", f"\ttitle = {lua_str(c.title)},", f"\tduration = {num(c.duration, 4)},",
            f"\tloop = {'true' if c.loop else 'false'},", f"\tfps = {num(c.fps, 3)},", f"\tframes = {len(js)},",
            f"\tstartPose = {lua_str(c.ends[0]) if c.ends[0] else 'nil'},", f"\tendPose = {lua_str(c.ends[1]) if c.ends[1] else 'nil'},",
            "\tevents = { " + ", ".join(f"[{lua_str(k)}] = {num(v, 4)}" for k, v in c.events.items()) + " },",
            "\tmoved = { " + ", ".join(lua_str(n) for n in moved) + " },", "\tdata = {", *data, "\t},", "}", ""])
        assert len(text) < LIMIT, (c.name, len(text))
        save(os.path.join(folder, names[c.name] + ".luau"), text)
    save(os.path.join(folder, "init.luau"), "\n".join([
        f"-- Клипы {title}: имя → данные клипа (модуль загружается при первом обращении).",
        f"-- Сгенерировано {here} — руками не править. Проигрыватель — Shared/BossClips. Ни от чего не зависит.", "",
        "local loaders = {", *[f"\t{k} = function()\n\t\treturn require(script.{m})\n\tend," for k, m in names.items()], "}", "",
        "local Clips = {}", "", "Clips.Names = { " + ", ".join(lua_str(k) for k in names) + " }", "",
        "-- Данные клипа name (nil — такого клипа нет).", "function Clips.Load(name: string): any",
        "\tlocal load = loaders[name]", "\treturn if load then load() else nil", "end", "", "return Clips", ""]))
    print(f"FIST_RIG {name}: частей {len(order)}, клипов {len(made)}, поз {len(still)}; место на крыше {np.round(lo, 1)} … {np.round(hi, 1)}")


def check(clip, times, js, rig):
    """Скольжение стоящих кулаков и ступней, самый быстрый поворот за кадр, глубина под полом."""
    slide, deep, fast = 0.0, (0.0, ""), (0.0, "", 0.0)
    walk = WALK["speed"] / clip.fps if clip.name == "walk" else 0.0
    for a, b, t in zip(js, js[1:], times):
        for up, low in rig.limbs:
            if max(rig.low(a, low), rig.low(b, low)) < 0.02:
                d = rig.tip_at(b, low) - rig.tip_at(a, low) + np.array([0, 0, walk])
                slide = max(slide, math.hypot(d[0], d[2]))
        for n in rig.order:
            if not n.startswith(("Eyelid", "Chain")):
                fast = max(fast, (angle(a[n][1], b[n][1]) * clip.fps / 60, n, round(t, 2)))
    for j in js:
        deep = min(deep, min((round(rig.low(j, n), 2), n) for n in rig.order))
    lo, hi = box(rig, js)
    print(f"FIST_CLIP {clip.name:12s} {clip.duration:.2f} с, кадров {len(js)} · скользит за кадр {slide:.3f} · под полом {deep[0]:.2f} {deep[1]} · быстрее всего {fast[0]:.0f}°/кадр {fast[1]} на {fast[2]} · место x {lo[0]:.1f}…{hi[0]:.1f} y до {hi[1]:.1f} z {lo[2]:.1f}…{hi[2]:.1f}")
    return lo, hi


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    name = sys.argv[1]
    rig = Rig(name)
    clips, poses = make(rig)
    dump, made = {}, []
    for c in clips:
        times, js = c.frames()
        check(c, times, js, rig)
        made.append((c, times, js))
        dump[c.name] = {"fps": c.fps, "frames": [{n: [*p, *quat(m)] for n, (p, m) in j.items()} for j in js]}
    still = {}
    for k, s in poses.items():
        j = rig.solve(shape(s))
        rig.swing([j], 1 / 30)
        still[k] = j
    if "--dump" in sys.argv:
        dump["poses"] = {"fps": 1, "frames": [{n: [*p, *quat(m)] for n, (p, m) in j.items()} for j in still.values()]}
        with open(sys.argv[sys.argv.index("--dump") + 1], "w") as f:
            json.dump(dump, f)
    if "--check" not in sys.argv:
        write(rig, made, still)


if __name__ == "__main__":
    main()
