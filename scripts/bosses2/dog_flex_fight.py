"""Гибкий пёс (D142 п. 10–11) в бою D139 и в конце боя D140: живые движения на всех планах, T 3,03–39,61 с.

Основа — прежний бой нового пса (dog2_fight.py): дорожка груди, морда, места и время опор, удары. Поверх — волна от таза,
сгиб спины, замахи, отдача, дыхание, хватание воздуха, отряхивание; руки и ноги решаются заново с запястьем и щиколоткой.
Числа исполнения — в dog_flex_shots.py: на план дорожки (T, значение). Повороты — (наклон носом вниз, поворот влево, крен), °.
Запуск: python scripts/bosses2/dog_flex_fight.py <основа.pkl> <кадры.json> [--write] [план…]; основы нет — решит прежний бой и
сохранит её (минута). Названы планы — считает только их. --write — записать дорожки для игры (Config/BossFightDog2).
Кадры для просмотра берёт scripts/blender/bosses2/boss_motion_show.py.
Зависит от: beast.py, fist_rig.py, dog2_fight.py, dog_flex_shots.py, assets/models/Boss1_DogFight/end.json, numpy, scipy.
"""

import json
import math
import os
import pickle
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dog_flex_shots import SHOTS  # noqa: E402
from fist_rig import Rig  # noqa: E402
from beast import DOWN, FPS, LEAD, ROOT, SIDES, Beast, Clock, about, angle, cap, even, exp, follow, keys, knock, log, mat, mixr, quat, smooth, speeds, spring, still, sway, unit  # noqa: E402

SCALE = 2.0325
HOLDS = ((3.0, 0.0), (6.28, 0.13), (10.583, 0.12), (12.398, 0.14), (13.565, 0.12), (18.405, 0.05), (19.484, 0.16), (27.854, 0.14), (32.943, 0.18))
# миги ударов и остановки за ними
HITS = ((6.234, 0.176), (10.54, 0.163), (12.349, 0.189), (13.52, 0.165), (18.385, 0.07), (19.43, 0.214), (22.856, 0.0), (27.804, 0.19), (32.943, 0.18), (36.277, 0.0), (37.943, 0.0))
JUMP, HEAL = 1251, 14  # кадр, где старый клип перескакивает (T 20,85), и за сколько кадров это сгладить
UP = np.array([0.0, 1.0, 0.0])



def solve(path):
    """Прежний бой и конец боя нового пса (dog2_fight.py) → файл-основа: место и поворот частей, опоры, цели."""
    import dog2_fight as F

    def read(name):
        with open(os.path.join(ROOT, "assets", "models", "Boss1_DogFight", name), encoding="utf-8") as f:
            return json.load(f)

    rig, out = Rig("Boss1Dog2"), {}
    for name, take, edit in (("fight", F.clip_take(read("clip.json")), [F.meet, F.open_side, F.nose]), ("end", F.end_take(read("end.json")), [F.tuck])):
        fit = F.Fit(rig, take, edit)
        fit.solve()
        if name == "fight" and F.aside(fit):
            fit.solve()
        k = fit.k
        out[name] = {"frames": k.frames, "cuts": k.cuts, "js": fit.js, "hold": fit.hold, "stands": fit.stands, "sides": fit.sides,
                     "goal": fit.goal, "lids": k.lids, "size": k.size, "upright": fit.upright, "tips": fit.tips}
    with open(path, "wb") as f:
        pickle.dump(out, f)


class Base:
    """Прежний бой нового пса (part — fight или end) на ровной сетке 1/60 с."""

    def __init__(self, path, part="fight"):
        if not os.path.exists(path):
            solve(path)
        with open(path, "rb") as f:
            self.d = pickle.load(f)[part]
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
    P, R = gaussian_filter1d(P, shot.get("body", 1.0), axis=0, mode="nearest"), soft(R, shot.get("body", 1.0))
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
    ahead = [unit(r[:, 2] * (1, 0, 1)) if np.linalg.norm(r[[0, 2], 2]) > 0.3 else r[:, 2] for r in R]
    pos = P + np.outer(y - down, UP) + np.array([r[:, 0] * k for r, k in zip(R, spring(tr("x"), step, 2.0))])
    pos = pos + np.array([w * k for w, k in zip(ahead, spring(tr("z"), step, 2.6))])
    look = [H[i] @ exp(headadd[i] + drive["head"][i] * 0.35 + (nod[i], 0, 0)) @ exp((0, 0, roll["head"][i])) for i in range(n)]
    pelvis = drive["pelvis"] * 1.25 - drive["chest"] + np.column_stack([spine + bend - 0.8 * pitch, np.zeros(n), roll["pelvis"] - roll["chest"] + lag]) - air * 0.7

    floor = np.ones(n)  # 0 — летит и уже уменьшается: земля не мешает
    if "reel" in shot:
        pos, chest, look, floor = reeled(rig, shot["reel"], T, pos, chest, look, base.value(rows, base.d["size"]), a, tr)
    base.d["floor"] = floor

    js = []
    for i in range(n):
        j = rig.body((pos[i], chest[i]), pelvis[i], look[i], size=Z)
        rig.child(j, "Jaw", exp((max(min(jaw0[i] + jaw[i], 24.0), -28.0), 0, 0)), size=Z)
        for t, _ in SIDES:
            move, r = rig.lid(t, 1 - lids[i])
            rig.child(j, "Eyelid" + t, r, move, Z)
        js.append(j)

    bare = [dict(j) for j in js]
    rise, toward = sunk(rig, bare, Z, floor), np.zeros((n, 3))
    js = [{k: (p + UP * h, m) for k, (p, m) in j.items()} for j, h in zip(bare, rise)]
    for again in range(4):
        over = limbs(base, rig, shot, rows, js, P, R, B, step, clock, {q: tr(q) for q in ("shrugL", "shrugR")}, lift, zero)
        short, long = np.zeros(n), np.zeros((n, 3))
        for key in rig.keys:  # тело не садится ниже, чем складываются ноги: колено не щёлкает
            up, _, end = rig.names(key)
            full = (rig.bones[key][0] + rig.bones[key][1]) * Z
            short = np.maximum(short, [max(0.0, shot.get("fold", 0.46) * full - np.linalg.norm(j[end][0] - j[up][0])) for j in js])
            for u, v in base.d["spans"][shot["name"], key]:  # и не уходит дальше, чем дотягивается стоящая рука или нога
                for i in range(u, v + 1):
                    if over[key][i] > 0.02:
                        long[i] += unit(js[i][end][0] - js[i][up][0]) * over[key][i]
        if max(short.max(), np.abs(long).max()) < 0.04 or again == 3:
            break
        rise = rise + even(short * 1.1, 9, 3.0)
        if short.max() < 0.05 or again > 0:
            toward = toward + 1.3 * np.column_stack([even(np.clip(c, 0, None), 9, 3.0) - even(np.clip(-c, 0, None), 9, 3.0) for c in long.T])
        js = [{k: (p + UP * h + w, m) for k, (p, m) in j.items()} for j, h, w in zip(bare, rise, toward)]
    ground(rig, js, Z, floor)

    # уши, хвост: на пружинах; slow — замедленная съёмка: доходят в несколько раз дольше
    slow = shot.get("slow", {})
    for t, s in SIDES:
        at = np.array([j["Head"][0] + j["Head"][1] @ (rig.pivot["Ear" + t] - rig.pivot["Head"]) * Z for j in js])
        flick = tr("flick" + t)  # дёрнул ухом
        goal = [js[i]["Head"][1] @ exp(ear0[t][i]) @ exp((-ears[i], 0, s * flick[i])) for i in range(n)]
        got = follow(goal, dt, slow.get("ears", 2.4), 0.32, 58, force(at), np.array([s * 0.75, -0.6, 0.1]), 0.9 * slow.get("push", 1.0), ease=0.35)
        for i, j in enumerate(js):
            rig.child(j, "Ear" + t, j["Head"][1].T @ got[i], size=Z)
    at = np.array([j["Pelvis"][0] + j["Pelvis"][1] @ (rig.pivot["Tail"] - rig.pivot["Pelvis"]) * Z for j in js])
    goal = [js[i]["Pelvis"][1] @ exp(np.array(tail0[i]) * 0.7 + tail[i] + (0, 0, roll["tail"][i] - roll["pelvis"][i])) for i in range(n)]
    got = follow(goal, dt, 2.2, 0.42, 45, force(at), np.array([0, -0.45, -0.9]), 0.5 * slow.get("push", 1.0), ease=0.5)
    for i, j in enumerate(js):
        rig.child(j, "Tail", j["Pelvis"][1].T @ got[i], size=Z)
    tip = follow([j["Tail"][1] @ exp((0.35 * tail[i][0], 0.5 * tail[i][1], 0)) for i, j in enumerate(js)], dt, 1.9, 0.35, 40, ease=0.3)
    for i, j in enumerate(js):
        rig.child(j, "TailTip", j["Tail"][1].T @ tip[i], size=Z)
    declick(rig, js, frames, base.d["hold"], Z, shot.get("hits", HITS))
    lay(rig, js, Z, floor)
    rig.swing(js, dt, cuts={0}, size=np.full(n, Z), gravity=slow.get("chain", 150.0), damp=0.3 if not slow else 0.12, start=shot.get("chains"))
    leash(rig, js)
    grown = base.value(rows, base.d["size"])
    for j, z in zip(js, grown):  # втягивается в Ловибум: всё тело меньше, поза та же
        if z < 0.999:
            at = j["Torso"][0]
            for k, (p, m) in j.items():
                j[k] = (at + (p - at) * z, m)
    return frames, js


def between(a, b):
    """Кратчайший поворот от направления a к направлению b."""
    axis = np.cross(a, b)
    s, c = float(np.linalg.norm(axis)), float(a @ b)
    return np.eye(3) if s < 1e-6 else about(axis / s, math.degrees(math.atan2(s, c)))


def reeled(rig, reel, T, pos, chest, look, size, a, tr):
    """Луч тащит: грудь идёт по way [(с, место, наклон к Ловибуму, крен)], потом вихрь — мордой к Ловибуму, кругом вокруг луча.

    Наклон — от прямой стойки лицом к Ловибуму: LAY — морда точно на луче. Вихрь ведёт кончик морды, тело тянется следом."""
    with open(os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "end.json"), encoding="utf-8") as f:
        rows = {r["frame"]: r["ball"] for r in json.load(f)}
    aim = np.array([np.array(rows[a + i][:3]) + mat(rows[a + i][3:]) @ (0, 1.5, 0) for i in range(len(T))])
    aim = gaussian_filter1d(aim, 5, axis=0, mode="nearest")
    nose = rig.pivot["Jaw"] + (0, 0.6, 2.2) - rig.pivot["Torso"]
    lay = math.degrees(math.atan2(nose[1], nose[2]))
    way = reel["way"]
    place, tilt, bank = (spring(keys([(q[0], q[k]) for q in way], T), np.full(len(T), 1 / FPS), 4.0) for k in (1, 2, 3))
    t0, t1, radius, turns, rolls = reel["whirl"]
    stop = min(range(len(T)), key=lambda i: abs(T[i] - t0))
    out_p, out_c, out_l, floor = [], [], [], np.ones(len(T))

    def face(d):
        x = unit(np.cross(UP, d))
        return np.column_stack([x, np.cross(d, x), d])

    for i, t in enumerate(T):
        k = ease((t - reel["at"]) / 0.18)
        if t < t0:
            p = place[i]
            m = face(unit(aim[i] - p)) @ about((0, 0, 1), bank[i]) @ about((1, 0, 0), tilt[i])
            tip = p + m @ nose * SCALE
        else:
            u = min((t - t0) / (t1 - t0), 1.0)
            start = place[stop] + face(unit(aim[stop] - place[stop])) @ about((0, 0, 1), bank[stop]) @ about((1, 0, 0), tilt[stop]) @ nose * SCALE
            line = start - aim[i]
            axis = unit(line)
            f = face(-axis)
            r = radius * math.sin(math.pi * u) * (1 - u) ** 0.4
            turn = 2 * math.pi * turns * u ** 1.4
            tip = aim[i] + axis * np.linalg.norm(line) * (1 - u ** 1.7) + (f[:, 0] * math.cos(turn) + f[:, 1] * (0.55 * math.sin(turn) + 0.75)) * r
            tip = tip + UP * 5.2 * math.exp(-(((u - 0.32) / 0.2) ** 2)) * ease(u / 0.12)  # пока велик, круг идёт выше: руки не бьют о землю
            d = unit(-axis - (f[:, 0] * math.cos(turn) + f[:, 1] * math.sin(turn)) * 0.09 * r)
            m = face(d) @ about((0, 0, 1), bank[stop] * (1 - ease(u / 0.2)) + 360 * rolls * u ** 1.5) @ about((1, 0, 0), tilt[stop] + (lay - tilt[stop]) * ease(u / 0.25))
            p = tip - m @ nose * SCALE * size[i]
            floor[i] = 1 - ease(u / 0.15)
        out_p.append(pos[i] + (p - pos[i]) * k)
        out_c.append(mixr(chest[i], m, k) if k < 1 else m)
        at = out_p[-1] + out_c[-1] @ (rig.pivot["Head"] - rig.pivot["Torso"]) * SCALE
        to = face(unit(aim[i] - at)) if t < t0 else m @ about((1, 0, 0), -lay)
        # морда — к Ловибуму, но шея не выворачивается: не дальше 62° от груди
        v = log(out_c[-1].T @ to)
        to = out_c[-1] @ exp(v * min(1.0, 62 / max(np.linalg.norm(v), 1e-6)))
        out_l.append(mixr(look[i], to, k * 0.85) if t < t0 else mixr(look[i], to, 0.85 + 0.15 * ease((t - t0) / 0.2)))
    return np.array(out_p), out_c, soft(out_l, 2.0), floor


def leash(rig, js, most=30.0):
    """Цепь от шеи не поворачивается быстрее most градусов за кадр: в вихре она не перебрасывается через голову."""
    for name in ("ChainL", "ChainR"):
        up, was = rig.parent[name], None
        for j in js:
            now = j[up][1].T @ j[name][1]
            if was is not None:
                turn = log(now @ was.T)
                far = float(np.linalg.norm(turn))
                if far > most:
                    now = exp(turn * most / far) @ was
                    j[name] = (j[name][0], j[up][1] @ now)
            was = now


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


def limbs(base, rig, shot, rows, js, P, R, B, step, clock, shrugs, lift, zero):
    """Руки и ноги: в воздухе идут за телом с запаздыванием, на земле стоят."""
    n, Z = len(js), SCALE
    old, fr = base.old, base.d["frames"]
    dt, far_off, floor = np.full(n, 1 / FPS), {}, base.d["floor"]
    reel = shot.get("reel")
    pad = shot.get("paddle")
    edge = shot.get("edge")  # клип вне боя: опора у края клипа стоит, как в общей позе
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
        # переступы: (от, до, вправо-влево и вперёд от корпуса, высота) — старая опора делится, дальше стоит на новом месте
        moves = [(int(round(u * FPS)) - shot["a"], int(round(v * FPS)) - shot["a"], np.asarray(way, float), high) for u, v, way, high in shot.get("moves", {}).get(key, ())]
        for u, v, way, _ in moves:
            at = min(max(u, 0), n - 1)
            z = unit(R[at][:, 2] * (1, 0, 1))
            tip0 = tip0 + np.outer([ease((i - u) / (v - u)) for i in range(n)], np.array([z[2], 0, -z[0]]) * way[0] + z * way[1])
        # опоры: на каждую — одно место и один поворот кисти
        plant, flat, spans = tip0.copy(), soft(rl, 1.5), []
        own_stands = shot.get("stand", {}).get(key)  # опоры заданы явно: (от, до, где — секунда старого клипа, сдвиг места)
        for own, u, v, still_ in [(q, *q[:2], True) for q in own_stands] if own_stands else base.d["stands"][key]:
            spot = min(max(int(round((own[2] if len(own) > 2 else u) * FPS)) - shot["a"], 0), n - 1) if own_stands else None
            u, v = (int(round(u * FPS)) - shot["a"], int(round(v * FPS)) - shot["a"]) if own_stands else (fr[u] - shot["a"], fr[v] - shot["a"])
            if v < 0 or u >= n or v - u < 2:
                continue
            u, v = max(u, 0), min(v, n - 1)
            if v == JUMP - 1 - shot["a"]:  # перед перескоком нога уже в воздухе
                v -= HEAL
                if v - u < 2:
                    continue
            if u == JUMP - shot["a"] and v - u < 8:  # и сразу после — шаг, а не опора
                continue
            cut = [(u, v)]
            for p, q, _, _ in moves:
                cut = [w for a, b in cut for w in ((a, min(b, p)), (max(a, q), b)) if w[1] - w[0] > 2]
            for u, v in cut if still_ else [w for a, b in cut for w in steps(tip0, a, b, shot.get("quit", 0.9))]:
                if key[0] == "B" and v < n - 1 and "trim" in shot:
                    v = min(v, max(u + 3, v - shot["trim"]))  # толкнулся и сразу отрывает: нога не вытягивается в струну
                spans.append((u, v))
                w = grip(n, [(u, v)])
                m = rl[spot if own_stands else u if edge and u == 0 else v if edge and v == n - 1 else u + (v - u) // 3]
                if key[0] == "B":  # ступня — плашмя, носком туда же
                    ahead = m @ np.array([0.0, 0.0, 1.0])
                    m = about((0, 1, 0), math.degrees(math.atan2(ahead[0], ahead[2])))
                flat = [mixr(f, m, k) for f, k in zip(flat, w)]
                plant += ((tip0[spot] + (np.array([own[3][0], 0, own[3][1]]) if len(own) > 3 else 0) if own_stands else tip0[u : v + 1].mean(axis=0)) - plant) * w[:, None]
        wait = np.zeros(n)  # до своего мига ступня держится над землёй: касание — в тот же кадр, что и было
        for u, _ in spans:
            for i in range(max(u - 7, 0), u):
                wait[i] = max(wait[i], shot.get("wait", 0.28) * (u - i))
        row = sorted(spans)
        for (_, p), (q, _) in zip(row, row[1:]):  # короткий переступ: ступня поднимается, а не едет
            top = min(1.6, 0.3 + 0.3 * float(np.linalg.norm((plant[q] - plant[p])[[0, 2]])))
            for i in range(p + 1, q if 9 < q - p < 40 else p):
                wait[i] = max(wait[i], top * math.sin(math.pi * (i - p) / (q - p)))
        for u, v, _, high in moves:
            for i in range(max(u + 1, 0), min(v, n)):
                wait[i] = max(wait[i], high * math.sin(math.pi * (i - u) / (v - u)))
        base.d.setdefault("spans", {})[shot["name"], key] = row
        hold = grip(n, spans, shot.get("land", 11))
        base.d.setdefault("hold", {})[key] = hold
        # куда идёт кончик, если он в воздухе: от плеча (бедра), вместе с новым телом
        free, turn, pole = [], [], []
        wrist = spring(keys([(clock.body(t), v) for t, v in shot["hand" + key]], B), step) if "hand" + key in shot else zero
        shrug = np.array([side * 0.1, 1.0, 0.0]) if key[0] == "F" else np.zeros(3)
        rise = lift + (spring(np.asarray(shrugs["shrug" + key[1]]), step) if key[0] == "F" else 0.0)
        move = [shrug * rise[i] for i in range(n)]
        full = (rig.bones[key][0] + rig.bones[key][1]) * Z
        if reel:  # руки и ноги тащит луч: куда тянутся — долями длины от плеча (бедра), оси груди (таза), x — наружу
            t = (np.arange(n) + shot["a"]) / FPS
            to = spring(keys(reel["limbs"][key], t), step, 5.0) * (side, 1, 1)
            loose = [ease((v - reel["at"]) / 0.2) for v in t]
            rest = unit(rig.pivot[end] + rig.tip[end] * 0.5 - rig.pivot[low])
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
            if reel:
                way = way + (js[i][holder][1] @ to[i] * full - way) * loose[i]
            far = np.linalg.norm(way)
            near = shot.get("near", {}).get(key[0], 0.62 if key[0] == "F" else 0.74) * full  # ближе рука не складывается: локоть не щёлкает
            way = way / far * (near + math.log1p(math.exp((far - near) / (0.06 * full))) * 0.06 * full)
            free.append(js[i][holder][1].T @ way)
            m, elbow = w @ rl[i], R[i].T @ pole0[i]
            if reel:  # кисть продолжает руку, локти в стороны, колени вперёд
                m = mixr(m, js[i][holder][1] @ between(rest, unit(to[i])), loose[i])
                elbow = elbow + (unit(np.array([0.8 * side, -0.5, -0.4]) if key[0] == "F" else np.array([0.3 * side, 0.2, 1.0])) - elbow) * loose[i]
            turn.append(m @ exp(wrist[i]))
            pole.append(elbow)
        free = gaussian_filter1d(np.array(free), 1.8, axis=0, mode="nearest")
        free = np.array([rig.root(js[i], key, Z, move[i]) + js[i][holder][1] @ free[i] for i in range(n)])
        pole = gaussian_filter1d(np.array(pole), 4.0 if key[0] == "F" else 7.0, axis=0, mode="nearest")
        pole = [js[i][holder][1] @ unit(v) for i, v in enumerate(pole)]
        tip = free + (plant - free) * hold[:, None]
        for i in range(n):  # до касания рука не вытягивается в струну
            root = rig.root(js[i], key, Z, move[i])
            way = tip[i] - root
            far, free_ = np.linalg.norm(way), (0.86 + (0.11 * (1 - ease((t[i] - reel["whirl"][0]) / 0.25)) if reel else 0)) * full  # луч тянет — рука почти прямая, в вихре снова мягкая
            if far > free_ and hold[i] < 1:
                tip[i] += (root + way / far * (free_ + 0.2 * full * (1 - math.exp(-(far - free_) / (0.2 * full)))) - tip[i]) * (1 - hold[i] ** 6)
        tip += (gaussian_filter1d(tip, 2.6 if key[0] == "F" else 3.6, axis=0, mode="nearest") - tip) * (1 - hold[:, None] ** 3)
        # кисть отстаёт в воздухе; на земле — как стоит
        lagged = follow(soft(turn, 1.5), dt, shot.get("slow", {}).get("hand", 3.0), 0.5, 34, ease=0.25)
        hand = [mixr(lagged[i], flat[i], hold[i]) for i in range(n)]
        for turn_ in range(4):
            # под землю — никогда, а стоящая опора — ровно на ней
            over = np.array([tip[i][1] + float(((rig.hull[end] - rig.tip[end]) @ hand[i][1]).min()) * Z for i in range(n)])
            tip[:, 1] -= over * hold
            tip[:, 1] += even(floor * np.maximum(0.05 - over * (1 - hold), 0) * (hold < 0.999), 9, 2.5) * (1 - hold)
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
        wide = shot.get("calmF", 2.4) if key[0] == "F" else shot.get("calm", 3.0)
        su, sl, sh = soft(ru, wide), soft(rl_, wide), soft(rh, 1.6)
        for i in range(n):
            k = 1 - hold[i] ** 4
            if k > 1e-3:
                a, b, c = mixr(ru[i], su[i], k), mixr(rl_[i], sl[i], k), mixr(rh[i], sh[i], k)
                elbow = js[i][up][0] + a @ (rig.pivot[low] - rig.pivot[up]) * Z
                js[i][up], js[i][low] = (js[i][up][0], a), (elbow, b)
                js[i][end] = (elbow + b @ (rig.pivot[end] - rig.pivot[low]) * Z, c)
        sink = even([max(0.0, -rig.low(j, end, Z)) * f for j, f in zip(js, floor)], 5, 1.5)
        for i in range(n):
            if sink[i] > 0.01:  # сглаженная ступня не уходит в пол
                (a, _), (b, _), (c, m) = js[i][up], js[i][low], js[i][end]
                rig.reach(js[i], key, c + m @ rig.tip[end] * Z + UP * sink[i], m, unit(b - (a + c) / 2), twist, Z, move[i])
        # сколько стоящий кулак не достаёт до своего места
        far_off[key] = [np.linalg.norm(js[i][end][0] + js[i][end][1] @ rig.tip[end] * Z - tip[i]) for i in range(n)]
    return far_off


def clicks(mats, frames, most=9.0, hits=HITS):
    """Кадры, где скорость поворота меняется рывком: [(номер, на сколько градусов за кадр)…]; миг удара не считается."""
    v = [np.zeros(3)] + [log(b @ a.T) for a, b in zip(mats, mats[1:])]
    jump = [0.0, 0.0] + [float(np.linalg.norm(v[i] - v[i - 1])) for i in range(2, len(v))]
    return [(i, x) for i, x in enumerate(jump) if x > most and not any(-0.02 < frames[i] / FPS - h < d + 0.06 for h, d in hits)]


def declick(rig, js, frames, hold, size, hits=HITS):
    """Остаток щелчка в воздухе сглаживается на месте, в нескольких кадрах вокруг; стоящая рука и нога не двигаются."""
    x = np.arange(len(js))
    for group in [rig.names(k) + (k,) for k in rig.keys] + [("EarL", None, None, None), ("EarR", None, None, None)]:
        up, low, end, key = group
        parts = [q for q in group[:3] if q]

        def worst(rows):
            return sum(v - 8.4 for q in parts for _, v in clicks(rows[q], frames, 8.4, hits))

        now = {q: [j[q][1] for j in js] for q in parts}
        for _ in range(4):
            bad = [i for q in parts for i, _ in clicks(now[q], frames, 8.4, hits)]
            if not bad:
                break
            best, was = None, worst(now)
            for wide in (3.0, 5.0):  # что сглаживает лучше: шире или уже, ближе к опоре или дальше от неё
                for far in (2, 4, 8, 16) if key else (1,):
                    w = np.max([np.exp(-(((x - i) / wide) ** 2)) for i in bad], axis=0) * (1 - (hold[key] ** far if key else 0))
                    for power in (1.4, 2.4):
                        new = {q: [mixr(m, f, k) if k > 1e-3 else m for m, f, k in zip(now[q], soft(now[q], power), w)] for q in parts}
                        left = worst(new)
                        if left < was - 1e-6:
                            best, was = new, left
            if not best:
                break
            now = best
        for i, j in enumerate(js):
            j[up] = (j[up][0], now[up][i])
            if key:
                elbow = j[up][0] + now[up][i] @ (rig.pivot[low] - rig.pivot[up]) * size
                j[low], j[end] = (elbow, now[low][i]), (elbow + now[low][i] @ (rig.pivot[end] - rig.pivot[low]) * size, now[end][i])


def sunk(rig, js, size, floor):
    """На сколько поднять тело, чтобы грудь, таз и морда не ушли под землю: заранее и плавно."""
    return even([max(0.0, -0.25 - min(rig.low(j, k, size) for k in ("Torso", "Pelvis", "Head", "Neck"))) * f for j, f in zip(js, floor)], 9, 3)


def ground(rig, js, size, floor):
    """Остаток после рук и ног: тело поднимается, кулаки и ступни — на месте."""
    up = sunk(rig, js, size, floor)
    if up.max() <= 1e-3:
        return
    for j, h in zip(js, up):
        for n in list(j):
            if not n.startswith(("FHand", "BFoot")):
                j[n] = (j[n][0] + UP * h, j[n][1])


def lay(rig, js, size, floor):
    """Хвост не втыкается в землю."""
    for name, up in (("Tail", "Pelvis"), ("TailTip", "Tail")):
        need = np.zeros(len(js))
        for i, j in enumerate(js):
            if rig.low(j, name, size) < 0 and floor[i] > 0.5:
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


def measure(takes):
    """Было — стало: доли почти неподвижного времени и средняя скорость. Силуэт и остановки на ударах не считаются."""
    out = {}
    stop = lambda f: any(a - 1e-6 <= f / FPS <= a + d + 1e-6 for a, d in HOLDS)
    names = (("корпус", "Torso", None), ("голова", "Head", None), ("уши", "EarL", "Head"), ("таз", "Pelvis", None), ("рука", "FUpperL", None), ("кисть", "FHandL", "FLowerL"))
    for who in ("было", "стало"):
        rows, mask, own = {k: [] for k, _, _ in names}, [], {}
        for shot, frames, js, base in takes:
            if who == "было":
                got = base.rows(shot["a"], shot["b"])
                turns = {k: base.part(got, k)[1] for k in ("Torso", "Head", "EarL", "FUpperL", "FLowerL")}
                js = [{k: (None, m[i]) for k, m in turns.items()} for i in range(len(frames))]
                for j in js:
                    j["Pelvis"], j["FHandL"] = j["Torso"], j["FLowerL"]
            step = np.full(len(js), 1 / FPS)
            sure = np.array([not stop(f) and f / FPS >= 4.996 for f in frames])
            for name, part, up in names:
                rows[name].append(speeds(js, part, step, up))
            mask.append(sure)
            own[shot["name"]] = tuple(round(still(rows[k][-1], sure)) for k in ("корпус", "голова", "уши"))
        mask = np.concatenate(mask)
        out[who] = {k: (round(still(np.concatenate(v), mask)), round(float(np.nanmean(np.concatenate(v)[mask])))) for k, v in rows.items()}
        out[who]["планы"] = own
    return out


def jerks(takes, old=False, hits=HITS):
    """Рывок — скорость поворота за кадр (1/60 с) меняется больше чем на 9° вне мига удара: глаз видит щелчок."""
    bad = {}
    for shot, frames, js, base in takes:
        if old:
            got = base.rows(shot["a"], shot["b"])
            parts = {k: base.part(got, k)[1] for k in base.d["js"][0]}
            js = [{k: (None, m[i]) for k, m in parts.items()} for i in range(len(frames))]
        for name in js[0]:
            if not name.startswith(("Eyelid", "Chain")):
                for i, jump in clicks([j[name][1] for j in js], frames, hits=hits):
                    bad.setdefault(name, []).append((round(frames[i] / FPS, 2), round(jump, 1)))
    return bad


def slides(rig, takes):
    """Насколько стоящий кулак или ступня съезжает вбок и отрывается, стады: (с какой секунды, съехала, над землёй)."""
    out = {}
    for shot, _, js, base in takes:
        for key in rig.keys:
            end = rig.names(key)[2]
            for u, v in base.d["spans"].get((shot["name"], key), ()):
                p = np.array([js[i][end][0] + js[i][end][1] @ rig.tip[end] * SCALE for i in range(u, v + 1)])
                low = [rig.low(js[i], end, SCALE) for i in range(u, v + 1)]
                out.setdefault(key, []).append((round((shot["a"] + u) / 60, 2), round(float(np.ptp(p[:, [0, 2]], axis=0).max()), 2), round(float(np.max(np.abs(low))), 2)))
    return out


def touches(rig, takes):
    """Касания: в каком кадре кулак или ступня впервые у земли (ниже 0,35) — было и стало; удар боком — ниже всего грудь."""
    was_rig, out = Rig("Boss1Dog2"), []
    for shot, frames, js, base in takes:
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


def through(rig, takes):
    """Герой внутри пса глубже 0,5 стада: было и стало, по планам — часть, сколько кадров, глубже всего."""
    from scipy.spatial import ConvexHull

    with open(os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "clip.json"), encoding="utf-8") as f:
        clip = json.load(f)
    row, out = clip["t"], {}
    was = Rig("Boss1Dog2")
    planes = {who: {n: ConvexHull(p).equations for n, p in r.hull.items() if not n.startswith(("Eyelid", "Chain", "Ear"))} for who, r in (("было", was), ("стало", rig))}
    for shot, frames, js, base in takes:
        if shot.get("part") == "end":
            continue
        got = base.rows(shot["a"], shot["b"])
        parts = {k: base.part(got, k) for k in base.d["js"][0]}
        olds = [{k: (p[i], m[i]) for k, (p, m) in parts.items()} for i in range(len(frames))]
        deep = {}
        for i, f in enumerate(frames):
            if f % 2:
                continue
            k = max(q for q in range(len(row)) if row[q] <= f)
            hips, body = np.array(clip["player"]["hips"][k][:3]), mat(clip["player"]["hips"][k][3:]) @ mat(clip["player"]["joints"]["Torso"][k][-4:])
            ball = np.array(clip["lovibum"][k][:3]) + mat(clip["lovibum"][k][3:7]) @ (0, 0.9, 0)
            pts = np.array([hips, *(hips + body @ (0, y, 0) for y in (1.0, 1.8, 2.7)), ball])
            for who, j in (("было", olds[i]), ("стало", js[i])):
                for n, eq in planes[who].items():
                    d = (-(((pts - j[n][0]) @ j[n][1] / SCALE) @ eq[:, :3].T + eq[:, 3]).max(1)) * SCALE
                    for what, x in (("герой", d[:4].max()), ("Ловибум", d[4])):
                        if x > 0.5:
                            c = deep.setdefault((who, what), {}).setdefault(n, [0, 0.0, 0.0])
                            c[0] += 1
                            if x > c[1]:
                                c[1:] = [round(float(x), 1), round(f / 60, 2)]
        if deep:
            out[shot["name"]] = deep
    return out


def one(job):
    """Один план — отдельным процессом: планы друг от друга не зависят."""
    path, shot = job
    base = Base(path, shot.get("part", "fight"))
    frames, js = play(base, Beast("Boss1Dog2Flex", "Boss1Dog2"), shot)
    return frames, js, base.d["spans"]


def make(path, only=(), workers=6):
    """Все планы: [(план, кадры, позы, основа)…]."""
    from concurrent.futures import ProcessPoolExecutor

    bases = {k: Base(path, k) for k in ("fight", "end")}
    shots = [s for s in SHOTS if not only or s["name"] in only]
    with ProcessPoolExecutor(min(workers, len(shots))) as pool:
        got = list(pool.map(one, [(path, s) for s in shots]))
    takes = []
    for shot, (frames, js, spans) in zip(shots, got):
        base = bases[shot.get("part", "fight")]
        base.d.setdefault("spans", {}).update(spans)
        takes.append((shot, frames, js, base))
    return takes


def write(rig, takes):
    """Дорожки боя для игры — Config/BossFightDog2: все кадры 1/60 с подряд, от появления пса до захлопывания."""
    import base64
    import struct

    from dog2_fight import LIMIT, OLD_STEPS, SPACE, lua

    names = [n for n in rig.order if n != "Torso" and not n.startswith("Eyelid")]
    pose, lid, cuts, end = {}, {}, [], None
    for shot, frames, js, base in takes:
        cuts.append(shot["a"])
        end = shot["a"] if shot.get("part") == "end" else end
        for f, j in zip(frames, js):
            pose[int(f)], lid[int(f)] = j, shut(rig, j)
    first, last = min(pose), max(pose)
    assert len(pose) == last - first + 1, "в дорожках дыра"
    raw = bytearray()
    for f in range(first, last + 1):
        p, m = pose[f]["Torso"]
        row = [*(p / SPACE), *(quat(m) * 32767), lid[f] * 32767]
        for n in names:
            row += list(quat(pose[f][rig.parent[n]][1].T @ pose[f][n][1])[:3] * 32767)
        assert all(abs(v) <= 32767.5 for v in row), (f, row[:3])
        raw += struct.pack(f"<{len(row)}h", *[max(-32767, min(32767, round(v))) for v in row])
    text = base64.b64encode(bytes(raw)).decode()
    parts = [text[i : i + LIMIT] for i in range(0, len(text), LIMIT)]
    folder = os.path.join(ROOT, "src", "shared", "Config", "BossFightDog2")
    head = "Сгенерировано scripts/bosses2/dog_flex_fight.py — руками не править."
    for i, part in enumerate(parts):
        with open(os.path.join(folder, f"Part{i + 1}.luau"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f'-- Новый пёс в бою (D142), дорожки, часть {i + 1} из {len(parts)}. {head}\n\nreturn "{part}"\n')

    def tip(key, t):
        p, m = pose[int(round(t * FPS))][rig.names(key)[2]]
        return p + m @ rig.tip[rig.names(key)[2]] * SCALE

    marks = {}
    for t, x, ahead in OLD_STEPS:  # след — под ближайшим к прежнему месту кулаком или ступнёй
        spots = [tip(k, t + 0.03) for k in rig.keys]
        best = min(spots, key=lambda q: math.hypot(q[0] - x, q[2] + ahead))
        far = math.hypot(best[0] - x, best[2] + ahead)
        if far > 8:
            print(f"FLEX_STEP {t}: от прежнего следа {far:.1f}")
        marks[t, round(float(best[0]), 1), round(-float(best[2]), 1)] = True
    both = lambda t: (tip("FL", t) + tip("FR", t)) / 2
    spot = lambda q: {"x": round(float(q[0]), 1), "ahead": round(-float(q[2]), 1)}
    hits = {"Slam": spot(both(12.4)), "Hook": spot(tip("FL", 10.55)), "Land": spot(both(18.4))}
    lines = [
        "--!strict", "-- Новый пёс (D142) в бою D139 и в конце боя D140: корпус, веки и повороты всех частей по кадрам 1/60 с, подряд с кадра",
        "-- From; с кадра EndFrom — конец боя (Shared/BossFightEnd). Cuts — кадры склеек: через них позы не смешиваются. Строка — int16:",
        "-- корпус (место × Space, кватернион), веко (0 — открыто, 32767 — закрыто), потом по три числа кватерниона на часть из Joints.",
        "-- Steps — касания кулаков и ступней {секунда, вправо, вперёд}; Slam, Hook, Land — середина ударов на 12,35, 10,54 и 18,38 с.",
        f"-- {head}", "-- Читает Shared/BossFightClip. Ни от чего не зависит.", "", "return {",
        f"\tJoints = {lua(names)},", f"\tWidth = {8 + 3 * len(names)},", f"\tFrom = {first},", f"\tCount = {len(pose)},", f"\tEndFrom = {end},",
        f"\tCuts = {{ {', '.join(map(str, sorted(cuts)))} }},", f"\tSpace = {SPACE},", f"\tBytes = {len(raw)},",
        *[f"\t{k} = {lua(v)}," for k, v in hits.items()], "\tSteps = {", *[f"\t\t{{ {t:g}, {x:g}, {z:g} }}," for t, x, z in marks], "\t},",
        "\tParts = {", *[f"\t\trequire(script.Part{i + 1})," for i in range(len(parts))], "\t},", "}", ""]
    with open(os.path.join(folder, "init.luau"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print(f"FLEX_WRITE частей модуля {len(parts)}, знаков {len(text)}, кадров {len(pose)}, чисел в строке {8 + 3 * len(names)}; {hits}")


def shut(rig, j):
    """Насколько закрыто веко, 0…1: по повороту века от головы."""
    rel = j["Head"][1].T @ j["EyelidL"][1]
    best = min(range(41), key=lambda i: float(np.linalg.norm(rig.lid("L", i / 40)[1] - rel)))
    return 1 - best / 40


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rig = Beast("Boss1Dog2Flex", "Boss1Dog2")
    game = "--write" in sys.argv
    sys.argv = [a for a in sys.argv if a != "--write"]
    takes = make(sys.argv[1], sys.argv[3:])
    if game:
        write(rig, takes)
    for k, v in measure(takes).items():
        print("FLEX", k, "(медленнее 12°/с, %; в среднем °/с):", {q: x for q, x in v.items() if q != "планы"})
        print("   по планам корпус, голова, уши:", v["планы"])
    for who in (True, False):
        bad = jerks(takes, who)
        print("FLEX рывки", "было" if who else "стало", sum(len(v) for v in bad.values()), {} if who else {k: (len(v), max(v, key=lambda x: x[1]), v[:4]) for k, v in bad.items()})
    print("FLEX опоры, хуже 0,1 (с какой секунды, съехала, над землёй):", {k: [x for x in v if x[1] > 0.1 or x[2] > 0.15] for k, v in slides(rig, takes).items()})
    print("FLEX касания дальше кадра (план, что, когда было, сдвиг в кадрах 1/60):", [x for x in touches(rig, takes) if x[3] is None or abs(x[3]) > 1])
    print("FLEX герой внутри пса (часть: кадров, глубже всего, когда):")
    for name, v in through(rig, takes).items():
        print("  ", name, v)
    pack = lambda j: {n: [round(float(c), 4) for c in p] + [round(float(c), 5) for c in quat(m)] for n, (p, m) in j.items()}
    out = {"size": SCALE, "new": {int(f): pack(j) for _, fr, js, _ in takes for f, j in zip(fr, js)}, "old": {}, "sizes": {}}
    for shot, frames, _, base in takes:
        got = base.rows(shot["a"], shot["b"])
        parts = {k: base.part(got, k) for k in base.d["js"][0]}
        z = base.value(got, base.d["size"])
        for i, f in enumerate(frames):
            out["old"][int(f)] = pack({k: (p[i], m[i]) for k, (p, m) in parts.items()})
            out["sizes"][int(f)] = round(float(z[i]), 4)
    with open(sys.argv[2], "w") as f:
        json.dump(out, f)
    print("FLEX кадров", len(out["new"]))


if __name__ == "__main__":
    main()
