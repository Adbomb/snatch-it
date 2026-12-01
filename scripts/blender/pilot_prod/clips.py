"""Клипы существ пилота П0 (D78): idle, run, walk, struggle → assets/models/monsters/pilot/<ID>.anim.json.

Что делает: для трёх существ пилота (Автомат-пожиратель, Верблюжонок-фляга, Скорпион-лейка) считает по кадрам
Transform каждого сустава Motor6D в том же формате, что клипы боссов (BossClips: frames[кадр][часть по order] =
[x, y, z, qx, qy, qz, qw], оси Roblox, стады; системы суставов в покое без поворота, Transform — поворот вокруг точки
сустава и сдвиг). Покой (bind pose) — поза idle концепт-модуля: производственная модель строится в ней, а точки
суставов кладутся в rest.pivots файла (договор — docs/MONSTER_CLIPS.md).
  idle 3.2 с (цикл) — дыхание, голова, жевание, моргание, хвост; лапы стоят;
  run (цикл) — run_a → run_b → зеркальная run_a → зеркальная run_b (ключи тела, головы, хвоста — из POSES
    концепт-модуля, Катмулл — Ром по кругу); ноги и кулаки — по фазам походки: опорная стопа едет назад с одной
    скоростью ground_speed (корень в игре движется с ней — стопа не скользит), перекат пятка → носок без скольжения
    точки опоры, перенос — по дуге, колени и локти — двухзвенная IK к цели;
  walk (цикл) — тот же бег медленнее, меньший размах и шаг, без фазы полёта;
  struggle (цикл) — «позы сопротивления» при втягивании в Ловибум: упирается лапами, рывки корпусом в обе стороны,
    голова мотается, хвост хлещет (лапы стоят на земле).
Пределы суставов D78 (бедро −50…+60°, колено 0…130°, стопа ±40°, шея ±30°, хвост ±35°) соблюдаются ключами и
ограничением каналов; отчёт проверки (пределы, провал под пол, недотяг IK) — в stdout и в поле check файла.

Почему чистый Python (venv, numpy), а не Blender: кадры — только математика скелета (матрицы, IK), меши не нужны;
расчёт идёт за секунды без Blender и не занимает ПК (тяжёлое — по одному). Числа скелета (точки суставов, длины
сегментов, позы POSES) читаются из концепт-модулей scripts/blender/pilot/*.py разбором их верхних присваиваний (ast),
без импорта bpy, — правки концепта сами попадают в клипы; литералы, которых в модулях нет константами (основание шеи,
гнездо провода-хвоста и т. п.), повторены здесь с пометкой «литерал build()».

Имена сторон — договор: L — левый бок самого существа (+x в Blender, +X в Roblox; лицо −y Blender = +Z Roblox).
У Скорпиона-лейки в концепте L/R наоборот (L — −x): здесь имена исправлены (концептные L1 и левая рука с горшком →
R1 и рука R).

Запуск (из корня репозитория):
  C:\\Users\\uzhgb\\snatch-it-tools\\venv\\Scripts\\python.exe scripts/blender/pilot_prod/clips.py [ID ...] [--check]
  --check — только расчёт и отчёт, без записи файлов. Без ID — все три.
Зависит от numpy и scripts/blender/pilot/{devourer_vending,canteen_camel,can_scorpion}.py (только константы).
"""

import ast
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PILOT = os.path.join(REPO, "scripts", "blender", "pilot")
OUT = os.path.join(REPO, "assets", "models", "monsters", "pilot")
FPS = 30
AX = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])  # оси Roblox: (x, y, z) Blender → (x, z, −y)
EARS = False  # уши Верблюжонка отдельными частями EarL/R: у концепта и build.py они в Head — включить, если отделят
KNEE_MAX = 130.0  # D78: колено и локоть 0…130°
LIMITS = {"hip": (-50.0, 60.0), "knee": (0.0, 130.0), "foot": 40.0, "neck": 30.0, "tail": 35.0, "spine": 15.0}
FORMAT = ("frames[кадр][часть по order] = [x, y, z, qx, qy, qz, qw] — Transform Motor6D (оси Roblox, стады; система "
          "сустава в покое без поворота, в точке rest.pivots); клипы idle / run / walk / struggle — циклы")


# ── Константы концепт-модуля (без bpy) ──────────────────────────────────────────────────────────────────────


def load_consts(module):
    """Верхние присваивания модуля scripts/blender/pilot/<module>.py: то, что считается без bpy, ck и mathutils
    (Vector — массив numpy); присваивания с Blender пропускаются."""
    path = os.path.join(PILOT, module + ".py")
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), path)
    ns = {"math": math, "Vector": lambda v: np.array(v, float)}
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            try:
                exec(compile(ast.Module([node], []), path, "exec"), ns)  # noqa: S102 — свой файл репозитория
            except Exception:  # noqa: BLE001 — строка зависит от Blender: не нужна
                pass
    return ns


def first(ns, *names):
    for n in names:
        if n in ns:
            return ns[n]
    raise KeyError(f"в концепт-модуле нет ни одной из констант {names}")


# ── Матрицы ─────────────────────────────────────────────────────────────────────────────────────────────────


def V(*a):
    return np.array(a[0] if len(a) == 1 else a, float)


def T(v):
    m = np.eye(4)
    m[:3, 3] = v
    return m


def R(axis, deg):
    """Поворот как Matrix.Rotation(рад, 4, axis) в Blender (правый)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    m = np.eye(4)
    if axis == "X":
        m[1:3, 1:3] = [[c, -s], [s, c]]
    elif axis == "Y":
        m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    else:
        m[0:2, 0:2] = [[c, -s], [s, c]]
    return m


def tilt(c, axis, deg):
    c = V(c)
    return T(c) @ R(axis, deg) @ T(-c)


def app(m, p):
    return (m @ np.append(V(p), 1.0))[:3]


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v * 0.0


def inv(m):
    r = m[:3, :3].T
    out = np.eye(4)
    out[:3, :3] = r
    out[:3, 3] = -r @ m[:3, 3]
    return out


def seg_frame(origin, end, hinge):
    """Система сегмента: z — вдоль кости, x — ось шарнира (сустав сгибается вокруг неё), начало — в суставе."""
    z = unit(V(end) - V(origin))
    x = unit(hinge - np.dot(hinge, z) * z)
    y = np.cross(z, x)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, y, z, origin
    return m


def quat(r):
    """Матрица поворота → (x, y, z, w), w ≥ 0."""
    tr = r[0, 0] + r[1, 1] + r[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = ((r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s, 0.25 * s)
    elif r[0, 0] > r[1, 1] and r[0, 0] > r[2, 2]:
        s = math.sqrt(1.0 + r[0, 0] - r[1, 1] - r[2, 2]) * 2
        q = (0.25 * s, (r[0, 1] + r[1, 0]) / s, (r[0, 2] + r[2, 0]) / s, (r[2, 1] - r[1, 2]) / s)
    elif r[1, 1] > r[2, 2]:
        s = math.sqrt(1.0 + r[1, 1] - r[0, 0] - r[2, 2]) * 2
        q = ((r[0, 1] + r[1, 0]) / s, 0.25 * s, (r[1, 2] + r[2, 1]) / s, (r[0, 2] - r[2, 0]) / s)
    else:
        s = math.sqrt(1.0 + r[2, 2] - r[0, 0] - r[1, 1]) * 2
        q = ((r[0, 2] + r[2, 0]) / s, (r[1, 2] + r[2, 1]) / s, 0.25 * s, (r[1, 0] - r[0, 1]) / s)
    n = math.sqrt(sum(c * c for c in q))
    sg = 1.0 if q[3] >= 0 else -1.0
    return tuple(sg * c / n for c in q)


def angle_yz(v):
    """Угол вектора в плоскости y–z (градусы); Rx(+θ) увеличивает его на θ."""
    return math.degrees(math.atan2(v[2], v[1]))


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def bump(t, t0, t1):
    """0 → 1 → 0 на отрезке [t0, t1] (плавно), вне — 0."""
    if t <= t0 or t >= t1:
        return 0.0
    return math.sin(math.pi * (t - t0) / (t1 - t0)) ** 2


def wave(t, dur, k, phase=0.0):
    """sin с k целыми периодами за клип — цикл замыкается."""
    return math.sin(2 * math.pi * k * t / dur + phase)


def ik(root, target, l1, l2, pole, kmax=KNEE_MAX):
    """Двухзвенная IK (как rig_pose Автомата): сустав к pole, сгиб ≤ kmax, цель не дальше длины.
    → (сустав, конец, недотяг)."""
    d = target - root
    dist0 = float(np.linalg.norm(d))
    u = unit(d)
    dmin = math.sqrt(l1 * l1 + l2 * l2 - 2 * l1 * l2 * math.cos(math.radians(180.0 - kmax)))
    dist = min(max(dist0, dmin), (l1 + l2) * 0.9995)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    side = unit(pole - np.dot(pole, u) * u)
    return root + u * a + side * h, root + u * dist, abs(dist - dist0)


# ── Ключи и походка ─────────────────────────────────────────────────────────────────────────────────────────


def interp(keys, t, dur):
    """Каналы в момент t: ключи через равные доли цикла, Катмулл — Ром по кругу (без остановок в ключах)."""
    n = len(keys)
    if n == 1:
        return dict(keys[0])
    f = (t % dur) / dur * n
    j = int(f) % n
    u = f - int(f)
    p0, p1, p2, p3 = keys[(j - 1) % n], keys[j], keys[(j + 1) % n], keys[(j + 2) % n]
    out = {}
    for c in p1:
        a, b, cc, d = p0[c], p1[c], p2[c], p3[c]
        out[c] = 0.5 * ((2 * b) + (-a + cc) * u + (2 * a - 5 * b + 4 * cc - d) * u * u
                        + (-a + 3 * b - 3 * cc + d) * u ** 3)
    return out


def mirror(ch, swap, neg):
    out = dict(ch)
    for a, b in swap:
        out[a], out[b] = ch[b], ch[a]
    for c in neg:
        out[c] = -out[c]
    return out


def blend(a, b, u):
    return {c: lerp(a[c], b[c], u) for c in a}


class Limb:
    """Нога или кулак, стоящие на земле: имя, x, опорные точки стопы (пятка и носок: y, z от лодыжки при ровной
    стопе) и фаза касания в цикле. Точечная опора (шар, кулак) — пятка = носок."""

    def __init__(self, name, x, heel, toe, phase, group):
        self.name, self.x, self.heel, self.toe, self.phase, self.group = name, x, heel, toe, phase, group

    def ankle(self, x, yg, phi):
        """Лодыжка при точке опоры на земле: yg — где стояла бы лодыжка при ровной стопе; перекат на пятку (φ > 0,
        носок вверх) или на носок (φ < 0) — точка опоры не сдвигается."""
        yp, zp = self.heel if phi >= 0 else self.toe
        r = R("X", -phi)[:3, :3]
        piv = r @ V(0.0, yp, zp)
        return V(x - piv[0], yg + yp - piv[1], -piv[2])


def hermite(p0, m0, p1, m1, s):
    s2, s3 = s * s, s * s * s
    return (2 * s3 - 3 * s2 + 1) * p0 + (s3 - 2 * s2 + s) * m0 + (-2 * s3 + 3 * s2) * p1 + (s3 - s2) * m1


def gait_target(lb, t, g):
    """Цель лодыжки (запястья) и угол стопы φ ноги lb в момент t по походке g; третье — стоит ли на земле.
    g: T — цикл, duty[группа] — доля опоры, center[имя] — середина опоры по y, a[группа] — полу-шаг опоры,
    h[группа] — подъём в переносе, phi[группа] = (касание, толчок, перенос), xin[группа] — сдвиг x в переносе."""
    grp = lb.group
    duty, a, c = g["duty"][grp], g["a"][grp], g["center"][lb.name]
    pc, po, ps = g["phi"][grp]
    w = (t / g["T"] - lb.phase) % 1.0
    if w < duty:
        u = w / duty
        yg = c - a + 2 * a * u
        if u < 0.2:
            phi = lerp(pc, 0.0, smooth(u / 0.2))
        elif u > 0.55:
            phi = lerp(0.0, po, smooth((u - 0.55) / 0.45))
        else:
            phi = 0.0
        return lb.ankle(lb.x, yg, phi), phi, True
    s = (w - duty) / (1 - duty)
    a0, a1 = lb.ankle(lb.x, c + a, po), lb.ankle(lb.x, c - a, pc)
    # опора ехала назад с этой скоростью: перенос начинается и кончается с её половиной — без рывка и без лишнего
    # заноса стопы назад (бедро на толчке не дальше предела D78)
    m = 0.5 * (2 * a / duty) * (1 - duty)
    y = hermite(a0[1], m, a1[1], m, s)
    z = lerp(a0[2], a1[2], smooth(s)) + g["h"][grp] * math.sin(math.pi * s)
    x = lb.x + g["xin"].get(grp, 0.0) * math.sin(math.pi * s)
    phi = lerp(po, ps, smooth(2 * s)) if s < 0.5 else lerp(ps, pc, smooth(2 * s - 1))
    return V(x, y, z), phi, False


def gait_speed(g):
    """Скорость опоры (единиц модели в секунду) — одна у всех групп: a = v · duty · T / 2."""
    speeds = {grp: 2 * g["a"][grp] / (g["duty"][grp] * g["T"]) for grp in g["a"]}
    v = list(speeds.values())
    assert max(v) - min(v) < 1e-6, f"у групп разная скорость опоры: {speeds}"
    return v[0]


def gait_a(g, v):
    """Полу-шаги групп по скорости v (одна скорость — стопы не скользят)."""
    g["a"] = {grp: v * d * g["T"] / 2 for grp, d in g["duty"].items()}
    return g


# ── Существо: общий расчёт клипа ────────────────────────────────────────────────────────────────────────────


class Clip:
    def __init__(self, name, title, dur, keys, targets, extra=None, gait=None, events=None):
        self.name, self.title, self.dur, self.keys = name, title, dur, keys
        self.targets, self.extra, self.gait, self.events = targets, extra, gait, events or {}

    def sample(self, t):
        ch = interp(self.keys, t, self.dur)
        if self.extra:
            self.extra(t, ch)
        return ch, self.targets(t)


class Creature:
    ID = ""
    K = 1.0
    ORDER = []  # [(часть, родитель)]
    EYE = ("Body", (0.0, 0.0, 0.0))  # часть и точка EyeCam (координаты этой части в позе покоя)
    ROLE = {}  # часть → роль предела: hip, knee, foot, neck, tail, spine (остальные — только в отчёт)

    def rest_targets(self):
        return self.planted({})

    def limit(self, ch):
        """Ограничить каналы пределами D78 (переопределяют существа)."""
        return ch

    def bake(self, clip):
        n = round(clip.dur * FPS)
        assert abs(n - clip.dur * FPS) < 1e-6, f"{clip.name}: длительность не кратна кадру"
        f0, j0, _ = self.solve(self.rest, self.rest_targets())
        inv0 = {k: inv(m) for k, m in f0.items()}
        rows = []
        chk = {"ik_miss": 0.0, "lowest": 9.0, "angles": {}}
        for i in range(n):
            t = i / FPS
            ch, tg = clip.sample(t)
            fr, _, info = self.solve(self.limit(ch), tg)
            d = {k: fr[k] @ inv0[k] for k in fr}
            row = []
            for name, parent in self.ORDER:
                p = j0[name]
                dp = d[parent] if parent else np.eye(4)
                x = T(-p) @ inv(dp) @ d[name] @ T(p)
                r = AX @ x[:3, :3] @ AX.T
                tr = AX @ x[:3, 3] * self.K
                q = quat(r)
                row.append([round(float(v), 4) for v in (*tr, *q)])
                ang = math.degrees(2 * math.acos(min(1.0, abs(q[3]))))
                chk["angles"][name] = max(chk["angles"].get(name, 0.0), ang)
            rows.append(row)
            chk["ik_miss"] = max(chk["ik_miss"], info["miss"])
            chk["lowest"] = min(chk["lowest"], info["lowest"])
            for k, v in info.get("signed", {}).items():
                lo, hi = chk.setdefault("signed", {}).get(k, (v, v))
                chk["signed"][k] = (min(lo, v), max(hi, v))
        return rows, chk

    def pivots(self):
        _, j0, _ = self.solve(self.rest, self.rest_targets())
        return {name: [round(float(c), 4) for c in AX @ j0[name] * self.K] for name, _ in self.ORDER}

    def eye_cam(self):
        f0, _, _ = self.solve(self.rest, self.rest_targets())
        part, p = self.EYE
        return {"part": part, "pos": [round(float(c), 4) for c in AX @ app(f0[part], p) * self.K]}

    def violations(self, chk):
        """Нарушения пределов D78 по отчёту клипа (пустой список — всё в пределах)."""
        out = []
        for name, ang in chk["angles"].items():
            role = self.ROLE.get(name)
            if role in ("foot", "neck", "tail", "spine") and ang > LIMITS[role] + 0.5:
                out.append(f"{name} {ang:.1f}° > {LIMITS[role]}°")
        for key, (lo, hi) in chk.get("signed", {}).items():
            role = key.split(":")[0]
            a, b = LIMITS[role]
            if lo < a - 0.5 or hi > b + 0.5:
                out.append(f"{key} {lo:.1f}…{hi:.1f}° вне {a}…{b}°")
        if chk["lowest"] < -0.02:
            out.append(f"провал под пол {chk['lowest']:.3f}")
        if chk["ik_miss"] > 0.02:
            out.append(f"недотяг IK {chk['ik_miss']:.3f}")
        return out

    def export(self, write=True):
        clips = self.clips()
        data = {"id": self.ID, "fps": FPS, "order": [n for n, _ in self.ORDER],
                "parents": {n: p for n, p in self.ORDER}, "scale": self.K, "format": FORMAT,
                "rest": {"pose": "idle", "pivots": self.pivots(), "eye_cam": self.eye_cam(),
                         "note": "точки суставов в покое (оси Roblox, стады, земля y = 0, лицо +Z); C0/C1 моторов — "
                                 "в этих точках без поворота"},
                "check": {}, "clips": {}}
        ok = True
        for clip in clips:
            rows, chk = self.bake(clip)
            bad = self.violations(chk)
            ok = ok and not bad
            speed = None
            if clip.gait:
                speed = round(gait_speed(clip.gait) * self.K, 3)
            data["clips"][clip.name] = {
                "title": clip.title, "duration": round(clip.dur, 4), "loop": True, "start_pose": None,
                "end_pose": None, "events": {k: round(v, 4) for k, v in clip.events.items()}, "frames": rows,
                "ground_speed": speed,  # стад/с: с этой скоростью корня стопы не скользят (масштаб клипа — v / она)
            }
            top = sorted(chk["angles"].items(), key=lambda kv: -kv[1])[:4]
            signed = {k: [round(lo, 1), round(hi, 1)] for k, (lo, hi) in chk.get("signed", {}).items()}
            data["check"][clip.name] = {"lowest": round(chk["lowest"] * self.K, 3),
                                        "ik_miss": round(chk["ik_miss"] * self.K, 3), "signed": signed,
                                        "violations": bad}
            print(f"  {clip.name:9s} {clip.dur:.2f} с, {len(rows)} кадр., скорость {speed} стад/с, низ "
                  f"{chk['lowest'] * self.K:+.3f}, недотяг IK {chk['ik_miss'] * self.K:.3f}; больше всего: "
                  + ", ".join(f"{n} {a:.0f}°" for n, a in top), flush=True)
            for k, (lo, hi) in sorted(chk.get("signed", {}).items()):
                print(f"      {k:22s} {lo:+6.1f} … {hi:+6.1f}°")
            for b in bad:
                print("      ! " + b)
        if write:
            os.makedirs(OUT, exist_ok=True)
            path = os.path.join(OUT, self.ID + ".anim.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
            print(f"  → {os.path.relpath(path, REPO)} ({os.path.getsize(path) / 1024:.0f} КБ)", flush=True)
        return ok


def leg_signed(prefix, hip, knee, ankle, body, rest_dirs, name, out, pole):
    """Углы ноги для пределов D78: бедро — поворот бедра в плоскости y–z относительно корпуса и покоя (+ вперёд),
    колено — сгиб 0…130 в сторону pole (минус — сгиб не в ту сторону)."""
    rb = body[:3, :3].T
    du = rb @ (knee - hip)
    hip_a = -(angle_yz(du) - rest_dirs[name])
    hip_a = (hip_a + 180.0) % 360.0 - 180.0
    a, b = unit(knee - hip), unit(ankle - knee)
    bend = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b))))))
    mid = (hip + ankle) / 2
    if np.dot(knee - mid, pole) < -1e-4:
        bend = -bend
    out[f"hip:{prefix}{name}"] = hip_a
    out[f"knee:{prefix}{name}"] = bend


def clamp_rel(ch, rest, name, lim):
    ch[name] = min(max(ch[name], rest[name] - lim), rest[name] + lim)


# ── Верблюжонок-фляга (четвероногое, рысь) ──────────────────────────────────────────────────────────────────


class Camel(Creature):
    ID = "CanteenCamel"
    NB = (0.0, -0.45, 1.25)  # основание шеи в осях корпуса (литерал build(): ZB + 0.25)
    HEAD_A = (0.0, 0.08, -0.16)  # где шея входит в голову, оси головы (литерал build())
    EAR = (0.24, 0.1, 0.25)  # основание уха, оси головы (литерал _head())
    JAW_C = (0.0, -0.47, -0.33)  # середина челюсти, оси головы (по _jaw())
    SWAP = [("droopL", "droopR")]
    NEG = ["roll", "hyaw", "hroll", "jx", "tside", "cside", "cap_spin"]

    def __init__(self):
        c = load_consts("canteen_camel")
        self.c = c
        self.K = float(c["K"])
        zb = c["ZB"]
        self.NB = V(0.0, -0.45, zb + 0.25)
        self.BODY_C = V(c["BODY_C"])
        self.CANTEEN_PIVOT = V(c["CANTEEN_PIVOT"])
        self.CAP_PIVOT = V(first(c, "CAP_PIVOT", "CORK_PIVOT"))
        self.CAP = "Cap" if "CAP_PIVOT" in c else "Cork"  # крышка (правка 2026-12-01; прежде пробка Cork)
        self.CAP_AXIS = V(0.0, c["CANTEEN_Y"], c["CANTEEN_Z"] + 0.57)  # ось винтовой крышки (над горлышком)
        self.TAIL_PIVOT = V(c["TAIL_PIVOT"])
        self.LEGS = c["LEGS"]
        self.HIP_Z = c["HIP_Z"]
        sole = c["FOOT_SOLE"]  # (y, z) нижних углов подушки и копытец от лодыжки
        heel = max(sole, key=lambda p: p[0])
        toe = min(sole, key=lambda p: p[0])
        z0 = min(p[1] for p in sole)
        self.heel, self.toe = (heel[0], z0), (toe[0], z0)  # ровная подошва — одна высота у пятки и носка
        self.EYE = ("Head", tuple(c["EYE_CAM"]))
        p = c["POSES"]["idle"]
        hc, yaw, nod = p["head"]
        self.attach_rest = app(T(hc) @ R("Z", yaw) @ R("X", nod), self.HEAD_A)
        self.ORDER = [("Body", None), ("Neck", "Body"), ("Head", "Neck"), ("Jaw", "Head"), ("Lids", "Head"),
                      ("Canteen", "Body"), (self.CAP, "Canteen"), ("Tail", "Body")]
        if EARS:
            self.ORDER[5:5] = [("EarL", "Head"), ("EarR", "Head")]
        self.ROLE = {"Body": "spine", "Neck": "neck", "Head": "neck", "Tail": "tail"}
        for name, (_, _, _, _, front) in self.LEGS.items():
            top, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
            self.ORDER += [(top + name, "Body"), (low + name, top + name), (foot + name, low + name)]
            self.ROLE[foot + name] = "foot"
        self.rest = self.key("idle")
        self.limbs = {}
        for name, (x, y, *_r) in self.LEGS.items():
            self.limbs[name] = Limb(name, x, self.heel, self.toe, 0.0 if name in ("FR", "BL") else 0.5,
                                    "front" if name[0] == "F" else "hind")
        self.idle_y = {n: p["legs"][n][1] for n in self.LEGS}
        self.rest_dirs = {}
        self.solve(self.rest, self.planted({}), dirs=True)  # направления бёдер в покое (rest_dirs)

    def key(self, name):
        """Ключ каналов из позы концепт-модуля."""
        p = self.c["POSES"][name]
        hc, yaw, nod = p["head"]
        attach = app(T(hc) @ R("Z", yaw) @ R("X", nod), self.HEAD_A)
        na = angle_yz(attach - self.NB) - angle_yz(self.attach_rest - self.NB)
        cap = p.get("cap", p.get("cork", (0.0, 0.0)))
        return {"lift": p["lift"], "pitch": p["pitch"], "roll": 0.0, "na": na, "hyaw": yaw, "hnod": nod, "hroll": 0.0,
                "droop": p["ears"][0], "back": p["ears"][1], "droopL": 0.0, "droopR": 0.0, "jx": p["jaw"][0],
                "jz": p["jaw"][1], "lid": p["lid"], "tail": p["tail"], "tside": 0.0, "canteen": p["canteen"],
                "cside": 0.0, "cap_pop": cap[0], "cap_flip": cap[1], "cap_spin": 0.0}

    def limit(self, ch):
        ch = dict(ch)
        clamp_rel(ch, self.rest, "tail", LIMITS["tail"] - 1)
        clamp_rel(ch, self.rest, "na", LIMITS["neck"] - 1)
        ch["tside"] = min(max(ch["tside"], -30.0), 30.0)
        return ch

    def sole_z(self):
        return -self.heel[1]

    def planted(self, where):
        """Стопы стоят ровно: where[нога] = y (по умолчанию — как в idle); x — под бедром."""
        out = {}
        for n, lb in self.limbs.items():
            y = where.get(n, self.idle_y[n])
            out[n] = (lb.ankle(lb.x, y, 0.0), 0.0, True)
        return out

    def body(self, ch):
        c = self.BODY_C
        return T((0.0, 0.0, ch["lift"])) @ tilt(c, "X", ch["pitch"]) @ tilt(c, "Y", ch["roll"])

    def solve(self, ch, tg, dirs=False):
        F, J = {}, {}
        mb = self.body(ch)
        F["Body"], J["Body"] = mb, app(mb, self.BODY_C)
        neck = tilt(self.NB, "X", ch["na"])
        F["Neck"], J["Neck"] = mb @ neck, app(mb, self.NB)
        attach = app(neck, self.attach_rest)
        rh = R("Z", ch["hyaw"]) @ R("X", ch["hnod"]) @ R("Y", ch["hroll"])
        mh = mb @ T(attach) @ rh @ T(-V(self.HEAD_A))
        F["Head"], J["Head"] = mh, app(mb, attach)
        F["Jaw"], J["Jaw"] = mh @ T((ch["jx"], 0.0, -ch["jz"])), app(mh, self.JAW_C)
        c = self.c
        lid_dz = (self.rest["lid"] - ch["lid"]) * c["EYE_H"]
        F["Lids"], J["Lids"] = mh @ T((0.0, 0.0, lid_dz)), app(mh, (0.0, c["EYE_Y"], c["EYE_Z"] + c["EYE_H"] / 2))
        for side, s in (("L", 1.0), ("R", -1.0)):
            base = V(s * self.EAR[0], self.EAR[1], self.EAR[2])
            droop = ch["droop"] + ch["droop" + side]
            F["Ear" + side] = mh @ tilt(base, "X", ch["back"]) @ tilt(base, "Y", s * droop)
            J["Ear" + side] = app(mh, base)
        mc = mb @ tilt(self.CANTEEN_PIVOT, "X", ch["canteen"]) @ tilt(self.CANTEEN_PIVOT, "Y", ch["cside"])
        F["Canteen"], J["Canteen"] = mc, app(mb, self.CANTEEN_PIVOT)
        F[self.CAP] = (mc @ T((0.0, 0.0, ch["cap_pop"])) @ tilt(self.CAP_PIVOT, "X", ch["cap_flip"])
                    @ tilt(self.CAP_AXIS, "Z", ch["cap_spin"]))
        J[self.CAP] = app(mc, self.CAP_PIVOT)
        F["Tail"] = mb @ tilt(self.TAIL_PIVOT, "X", ch["tail"]) @ tilt(self.TAIL_PIVOT, "Y", ch["tside"])
        J["Tail"] = app(mb, self.TAIL_PIVOT)
        miss, lowest, signed = 0.0, 9.0, {}
        for name, (x, y, l1, l2, front) in self.LEGS.items():
            top, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
            target, phi, _ = tg[name]
            hip = app(mb, (x, y, self.HIP_Z))
            pole = V(0.0, -1.0, 0.0) if front else V(0.0, 1.0, 0.0)  # запястье вперёд, скакательный сустав назад
            knee, ankle, m = ik(hip, target, l1, l2, pole)
            miss = max(miss, m)
            hinge = unit(np.cross(target - hip, pole))
            F[top + name], J[top + name] = seg_frame(hip, knee, hinge), hip
            F[low + name], J[low + name] = seg_frame(knee, ankle, hinge), knee
            F[foot + name], J[foot + name] = T(ankle) @ R("X", -phi), ankle
            for yy in (self.heel[0], self.toe[0]):
                lowest = min(lowest, app(T(ankle) @ R("X", -phi), (0.0, yy, self.heel[1]))[2])
            if dirs:
                self.rest_dirs[name] = angle_yz(mb[:3, :3].T @ (knee - hip))
            elif self.rest_dirs:
                leg_signed("", hip, knee, ankle, mb, self.rest_dirs, name, signed, pole)
        return F, J, {"miss": miss, "lowest": lowest, "signed": signed}

    # ── клипы ──
    def run_gait(self, T_, duty, a, h, phi, center):
        g = {"T": T_, "duty": {"front": duty, "hind": duty}, "a": {"front": a, "hind": a},
             "h": h, "phi": phi, "xin": {}, "center": center}
        return g

    def contacts(self, g):
        return {f"{n} касается земли": round((lb.phase * g["T"]) % g["T"], 4) for n, lb in self.limbs.items()}

    def clips(self):
        P = self.c["POSES"]
        rest = self.rest
        dur = 3.2

        def idle_extra(t, ch):
            # ноги в покое почти прямые (концепт): дыхание только опускает корпус, иначе колени «щёлкают»
            ch["lift"] -= 0.006 * (1 - math.cos(2 * math.pi * 2 * t / dur)) / 2
            ch["pitch"] += 0.4 * wave(t, dur, 1)
            ch["hyaw"] += 4.0 * wave(t, dur, 1)
            ch["hnod"] += 2.0 * wave(t, dur, 2, 1.0) - 2.0 * math.sin(1.0)
            ch["jx"] = rest["jx"] * math.cos(2 * math.pi * 4 * t / dur)  # жуёт вбок
            ch["jz"] += 0.012 * (1 - math.cos(2 * math.pi * 8 * t / dur)) / 2
            ch["droopL"] += 14.0 * bump(t, 0.9, 1.25)  # ухо дёрнулось
            ch["droopR"] += 14.0 * bump(t, 2.1, 2.45)
            ch["lid"] += (0.66 - rest["lid"]) * bump(t, 2.45, 2.95)  # медленно моргнул (сонный)
            ch["tail"] += 6.0 * wave(t, dur, 2)
            ch["tside"] += 10.0 * wave(t, dur, 1)
            ch["canteen"] += 1.5 * wave(t, dur, 2)

        out = [Clip("idle", "Покой", dur, [rest], lambda t: self.planted({}), idle_extra)]

        # бег: ключи концепта; стопы — фазы рыси (FR+BL касаются в 0, FL+BR — в половине цикла)
        ra, rb = self.key("run_a"), self.key("run_b")
        keys = [ra, rb, mirror(ra, self.SWAP, self.NEG), mirror(rb, self.SWAP, self.NEG)]
        la = P["run_a"]["legs"]
        cf = (la["FR"][1] + la["FL"][1]) / 2  # середина опоры: касание (run_a FR) и толчок (run_a FL)
        # задние: середина опоры на 0.07 вперёд от концепта — бедро на толчке не дальше −50° (D78)
        ch_ = (la["BL"][1] + la["BR"][1]) / 2 - 0.07
        center = {n: (cf if n[0] == "F" else ch_) for n in self.limbs}
        g = self.run_gait(0.5, 0.4, 0.3, {"front": 0.36, "hind": 0.28},
                          {"front": (12.0, -30.0, -50.0), "hind": (8.0, -32.0, 20.0)}, center)
        out.append(Clip("run", "Бег (рысь с подскоком)", 0.5, keys,
                        lambda t, g=g: {n: gait_target(lb, t, g) for n, lb in self.limbs.items()}, gait=g,
                        events=self.contacts(g)))

        # шаг: тот же цикл медленнее и меньше (ключи — 40 % пути от покоя к бегу), опора дольше половины цикла
        neutral = dict(rest, hyaw=0.0, lid=0.42)
        wkeys = [blend(neutral, k, 0.4) for k in keys]
        wc = {n: lerp(self.idle_y[n], center[n], 0.5) for n in self.limbs}
        gw = self.run_gait(1.0, 0.62, 0.25, {"front": 0.16, "hind": 0.12},
                           {"front": (6.0, -15.0, -25.0), "hind": (4.0, -18.0, 10.0)}, wc)
        out.append(Clip("walk", "Шаг", 1.0, wkeys,
                        lambda t, g=gw: {n: gait_target(lb, t, g) for n, lb in self.limbs.items()}, gait=gw,
                        events=self.contacts(gw)))

        # сопротивление: передние упёрты вперёд, корпус откинут назад, рывки в обе стороны
        brace = dict(rest, lift=-0.1, pitch=-7.0, roll=5.0, na=-8.0, hyaw=12.0, hnod=-4.0, hroll=-6.0, back=-35.0,
                     droop=0.0, jx=0.0, jz=0.07, lid=0.26, tail=rest["tail"] + 24.0, tside=20.0, canteen=10.0,
                     cside=8.0, cap_pop=0.05, cap_flip=-30.0, cap_spin=20.0)
        yank = dict(rest, lift=-0.04, pitch=-2.0, roll=0.0, na=-2.0, hyaw=0.0, hnod=6.0, hroll=0.0, back=-15.0,
                    jx=0.0, jz=0.03, lid=0.3, tail=rest["tail"] + 10.0, tside=0.0, canteen=-6.0, cap_pop=0.02,
                    cap_flip=-10.0)
        skeys = [brace, yank, mirror(brace, self.SWAP, self.NEG), mirror(yank, self.SWAP, self.NEG)]
        where = {"FL": -0.62, "FR": -0.62, "BL": 0.52, "BR": 0.52}
        out.append(Clip("struggle", "Сопротивление (втягивание в Ловибум)", 0.8, skeys,
                        lambda t, w=where: self.planted(w)))
        return out


# ── Автомат-пожиратель (двуногий громила, бег гориллой с опорой на кулаки) ──────────────────────────────────


class Devourer(Creature):
    ID = "DevourerVending"
    HAND = "Fist"  # кулак-монетница: имя части как у концепта и build.py (роль «кисть»)
    SWAP = [("browL", "browR")]
    NEG = ["yaw", "roll", "tail_sway"]

    def __init__(self):
        c = load_consts("devourer_vending")
        self.c = c
        self.K = 1.0  # модуль строит в стадах
        self.HIP_C = V(c["HIP_C"])
        self.HINGE = V(c["MOUTH_X"], -0.97, 1.15)  # ось лотка-челюсти (литерал build())
        self.SOCKET = V(0.3, 0.72, 0.18)  # гнездо провода-хвоста в осях корпуса (литерал _tail())
        self.COIL = V(-0.16, -0.87, 0.78)  # середина спиралей за стеклом (по _coil())
        ex = c["EYE_SEP"] / 2
        self.BROW = {"L": V(c["MOUTH_X"] + ex, -1.03, 2.12), "R": V(c["MOUTH_X"] - ex, -1.03, 2.12)}  # по _brow()
        self.EYE = ("Body", tuple(c["EYE_CAM"]))  # в осях корпуса; ниже переводится в мир покоя
        foot = c["FOOT_YZ"]
        zb = min(z for _, z in foot)
        self.heel, self.toe = (max(y for y, _ in foot), zb), (min(y for y, _ in foot), zb)
        self.ORDER = [("Body", None), ("BrowL", "Body"), ("BrowR", "Body"), ("Jaw", "Body"), ("Coil", "Body"),
                      ("Tail", "Body")]
        for s in "LR":
            self.ORDER += [("Thigh" + s, "Body"), ("Shin" + s, "Thigh" + s), ("Foot" + s, "Shin" + s)]
        for s in "LR":
            self.ORDER += [("ArmUpper" + s, "Body"), ("ArmLower" + s, "ArmUpper" + s), (self.HAND + s, "ArmLower" + s)]
        self.ROLE = {"Body": "spine", "FootL": "foot", "FootR": "foot", "Tail": "tail"}
        P = c["POSES"]
        self.rest = self.key("idle")
        self.limbs = {
            "L": Limb("L", c["HIP_X"], self.heel, self.toe, 0.0, "leg"),
            "R": Limb("R", -c["HIP_X"], self.heel, self.toe, 0.5, "leg"),
            "HandR": Limb("HandR", P["run_a"]["arms"]["R"][0], (0.0, 0.0), (0.0, 0.0), 0.12, "arm"),
            "HandL": Limb("HandL", P["run_a"]["arms"]["L"][0], (0.0, 0.0), (0.0, 0.0), 0.62, "arm"),
        }
        self.rest_dirs = {}
        self.fist_local = {}
        self.solve(self.rest, self.planted({}), dirs=True)

    def key(self, name):
        p = self.c["POSES"][name]
        return {"lean": p["lean"], "hip": p["hip"], "yaw": 0.0, "roll": 0.0, "jaw": p["jaw"],
                "tail_sway": p["tail"][0], "tail_lift": p["tail"][1], "browL": 0.0, "browR": 0.0}

    def limit(self, ch):
        ch = dict(ch)
        clamp_rel(ch, self.rest, "lean", LIMITS["spine"] - 1)  # спина ±15° от покоя (run_b концепта — 26°, покой 10°)
        ch["tail_sway"] = min(max(ch["tail_sway"], -0.8), 0.8)  # ±32° — в пределе хвоста
        ch["tail_lift"] = min(max(ch["tail_lift"], -0.5), 1.0)
        return ch

    def planted(self, where):
        """Ступни ровно и кулаки на земле: where[имя] = (x, y); по умолчанию — как в idle."""
        P = self.c["POSES"]["idle"]
        out = {}
        for s in "LR":
            (x, y, _), _ = P["legs"][s]
            x, y = where.get(s, (x, y))
            out[s] = (self.limbs[s].ankle(x, y, 0.0), 0.0, True)
            x, y, z = P["arms"][s]
            x, y = where.get("Hand" + s, (x, y))
            out["Hand" + s] = (V(x, y, z), 0.0, True)
        return out

    def body(self, ch):
        return (T((0.0, self.c["HIP_Y"], ch["hip"])) @ R("Z", ch["yaw"]) @ R("X", ch["lean"]) @ R("Y", ch["roll"])
                @ T(-self.HIP_C))

    def fist_low(self, f_hand, side):
        """Низ кулака-монетницы (z) в системе кисти f_hand; до расчёта покоя — 0."""
        pts = self.fist_local.get(side)
        return min(app(f_hand, p)[2] for p in pts) if pts else 0.0

    def solve(self, ch, tg, dirs=False):
        c = self.c
        F, J = {}, {}
        mb = self.body(ch)
        F["Body"], J["Body"] = mb, app(mb, self.HIP_C)
        for s in "LR":
            F["Brow" + s], J["Brow" + s] = mb @ T((0.0, 0.0, ch["brow" + s])), app(mb, self.BROW[s])
        F["Jaw"], J["Jaw"] = mb @ tilt(self.HINGE, "X", ch["jaw"]), app(mb, self.HINGE)
        F["Coil"], J["Coil"] = mb, app(mb, self.COIL)  # спирали крутит процедурный слой (сдвиг вдоль оси)
        sw = app(mb, self.SOCKET)
        sw0 = app(self.body(self.rest), self.SOCKET)
        F["Tail"] = T(sw) @ R("Z", ch["yaw"] + 40.0 * ch["tail_sway"]) @ R("X", 30.0 * ch["tail_lift"]) @ T(-sw0)
        J["Tail"] = sw
        miss, lowest, signed = 0.0, 9.0, {}
        for side, s in (("L", 1.0), ("R", -1.0)):
            target, phi, _ = tg[side]
            hip = app(mb, self.HIP_C + V(s * c["HIP_X"], 0.0, 0.0))
            pole = V(0.0, -1.0, 0.1)  # колено вперёд
            knee, ankle, m = ik(hip, target, c["THIGH"], c["SHIN"], pole)
            miss = max(miss, m)
            hinge = unit(np.cross(target - hip, pole))
            F["Thigh" + side], J["Thigh" + side] = seg_frame(hip, knee, hinge), hip
            F["Shin" + side], J["Shin" + side] = seg_frame(knee, ankle, hinge), knee
            mf = T(ankle) @ R("X", -phi)
            F["Foot" + side], J["Foot" + side] = mf, ankle
            for yy in (self.heel[0], self.toe[0]):
                lowest = min(lowest, app(mf, (0.0, yy, self.heel[1]))[2])
            if dirs:
                self.rest_dirs[side] = angle_yz(mb[:3, :3].T @ (knee - hip))
            elif self.rest_dirs:
                leg_signed("", hip, knee, ankle, mb, self.rest_dirs, side, signed, pole)
        for side, s in (("L", 1.0), ("R", -1.0)):
            target, _, stance = tg["Hand" + side]
            sh = app(mb, V(s * c["SHOULDER"][0], c["SHOULDER"][1], c["SHOULDER"][2]))
            pole = V(s * 0.6, 0.8, 0.0)  # локоть назад-наружу
            goal = target.copy()
            for _ in range(12):  # кулак ставится костяшками ровно на землю (опора) или не ниже неё (перенос)
                elbow, wrist, m = ik(sh, goal, c["UPPER"], c["LOWER"], pole)
                hinge = unit(np.cross(goal - sh, pole))
                fl = seg_frame(elbow, wrist, hinge)
                fh = fl.copy()
                fh[:3, 3] = wrist
                if dirs or side not in self.fist_local:
                    break
                low = self.fist_low(fh, side)
                if stance or low < 0:
                    goal = goal - V(0.0, 0.0, low)
                    if abs(low) < 1e-4:
                        break
                else:
                    break
            if dirs:
                # углы кулака-монетницы в покое (как fist_low концепта: оси frame(−d) от запястья) → оси кисти
                d = unit(wrist - elbow)
                z = -d
                y = unit(V(0.0, 0.0, 1.0) - z * z[2])
                x = np.cross(y, z)
                pts = [wrist + yy * y + zz * z + xx * x for yy, zz in c["FIST_YZ"] for xx in (-0.25, 0.25)]
                self.fist_local[side] = [app(inv(fh), p) for p in pts]
            miss = max(miss, m)
            F["ArmUpper" + side], J["ArmUpper" + side] = seg_frame(sh, elbow, hinge), sh
            F["ArmLower" + side], J["ArmLower" + side] = fl, elbow
            F[self.HAND + side], J[self.HAND + side] = fh, wrist
            lowest = min(lowest, self.fist_low(fh, side))
            bend = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(unit(elbow - sh), unit(wrist - elbow)))))))
            signed[f"knee:Локоть{side}"] = bend
        return F, J, {"miss": miss, "lowest": lowest, "signed": signed}

    def eye_cam(self):
        f0, _, _ = self.solve(self.rest, self.rest_targets())
        return {"part": "Body", "pos": [round(float(v), 4) for v in AX @ app(f0["Body"], self.EYE[1]) * self.K]}

    def contacts(self, g):
        names = {"L": "левая ступня", "R": "правая ступня", "HandL": "левый кулак", "HandR": "правый кулак"}
        return {f"{names[n]} касается земли": round((lb.phase * g["T"]) % g["T"], 4) for n, lb in self.limbs.items()}

    def gait(self, T_, duty_leg, duty_arm, a_leg, h_leg, h_arm, phi, center, scale_x=1.0):
        g = {"T": T_, "duty": {"leg": duty_leg, "arm": duty_arm}, "h": {"leg": h_leg, "arm": h_arm},
             "phi": {"leg": phi, "arm": (0.0, 0.0, 0.0)}, "xin": {}, "center": center}
        v = 2 * a_leg / (duty_leg * T_)
        return gait_a(g, v)

    def targets(self, g):
        def f(t):
            out = {}
            for n, lb in self.limbs.items():
                pos, phi, st = gait_target(lb, t, g)
                if lb.group == "arm":
                    pos = pos + V(0.0, 0.0, self.c["FIST_H"])  # запястье над землёй; точный низ — в solve
                out[n] = (pos, phi, st)
            return out
        return f

    def clips(self):
        P = self.c["POSES"]
        rest = self.rest
        dur = 3.2

        def idle_extra(t, ch):
            ch["hip"] += 0.015 * wave(t, dur, 2)
            ch["lean"] += 1.0 * wave(t, dur, 1)
            ch["yaw"] += 3.0 * wave(t, dur, 1)
            ch["jaw"] += 7.0 * (1 - math.cos(2 * math.pi * 4 * t / dur)) / 2  # жуёт свой батончик
            ch["tail_sway"] += 0.15 * wave(t, dur, 1)
            ch["tail_lift"] += 0.1 * wave(t, dur, 2)
            ch["browL"] += 0.05 * bump(t, 1.0, 1.5)  # хитро повёл бровью
            ch["browR"] += 0.05 * bump(t, 2.4, 2.9)

        out = [Clip("idle", "Покой", dur, [rest], lambda t: self.planted({}), idle_extra)]

        ra, rb = self.key("run_a"), self.key("run_b")
        # к ключам концепта: плечи поворачиваются за кулаками (правый кулак вперёд — правое плечо вперёд, +yaw),
        # корпус перекатывается на опорную ногу, брови подняты (азарт)
        ra.update(yaw=6.0, roll=3.0, browL=0.04, browR=0.04)
        rb.update(yaw=2.0, roll=3.0, browL=0.05, browR=0.05)
        keys = [ra, rb, mirror(ra, self.SWAP, self.NEG), mirror(rb, self.SWAP, self.NEG)]
        la = P["run_a"]["legs"]
        cl = (la["L"][0][1] + la["R"][0][1]) / 2  # середина опоры: касание (run_a L) и толчок (run_a R)
        center = {"L": cl, "R": cl, "HandL": -0.9, "HandR": -0.9}
        g = self.gait(0.6, 0.42, 0.42, 0.5, 0.25, 0.42, (15.0, -28.0, -20.0), center)
        out.append(Clip("run", "Бег гориллой (на кулаках)", 0.6, keys, self.targets(g), gait=g,
                        events=self.contacts(g)))

        wkeys = [blend(rest, k, 0.4) for k in keys]
        wc = {"L": lerp(P["idle"]["legs"]["L"][0][1], cl, 0.5), "R": lerp(P["idle"]["legs"]["R"][0][1], cl, 0.5),
              "HandL": -0.72, "HandR": -0.72}
        gw = self.gait(1.2, 0.62, 0.66, 0.3, 0.16, 0.2, (8.0, -15.0, -10.0), wc)
        out.append(Clip("walk", "Шаг вперевалку", 1.2, wkeys, self.targets(gw), gait=gw, events=self.contacts(gw)))

        brace = dict(rest, lean=1.0, hip=1.2, yaw=10.0, roll=6.0, jaw=34.0, tail_sway=0.55, tail_lift=0.6,
                     browL=-0.03, browR=0.02)
        yank = dict(rest, lean=7.0, hip=1.22, yaw=0.0, roll=0.0, jaw=20.0, tail_sway=0.0, tail_lift=0.3,
                    browL=-0.02, browR=-0.02)
        skeys = [brace, yank, mirror(brace, self.SWAP, self.NEG), mirror(yank, self.SWAP, self.NEG)]
        where = {"L": (0.6, 0.12), "R": (-0.6, 0.12), "HandL": (1.42, -0.3), "HandR": (-1.42, -0.3)}
        out.append(Clip("struggle", "Сопротивление (втягивание в Ловибум)", 1.0, skeys,
                        lambda t, w=where: self.planted(w)))
        return out


# ── Скорпион-лейка (шесть ног тройками, клешни) ─────────────────────────────────────────────────────────────


def swap_side(name):
    """Концептное имя стороны скорпиона → договор (у концепта L — −x, правый бок существа)."""
    return ("R" if name[0] == "L" else "L") + name[1:]


class Scorpion(Creature):
    ID = "CanScorpion"
    NEG = ["roll", "yaw", "t1s", "t2s"]
    ARM = ("ex", "ey", "ez", "wx", "wy", "wz")

    def __init__(self):
        c = load_consts("can_scorpion")
        self.c = c
        self.K = 1.0
        self.H0 = c["H0"]
        self.CENTER = V(c["CENTER"])
        self.TAIL = [V(p) for p in c["TAIL"]]
        self.CAN = V(c["CAN"])
        self.EYE = ("Body", (0.0, -0.72, self.H0 + 0.58))  # литерал build(): между глаз, чуть впереди морды
        self.ORDER = [("Body", None), ("Tail1", "Body"), ("Tail2", "Tail1"), ("Can", "Tail2")]
        for s in "LR":
            self.ORDER += [("ArmUpper" + s, "Body"), ("ArmLower" + s, "ArmUpper" + s), ("Claw" + s, "ArmLower" + s)]
        self.legs = {}
        for name, sx, hy, spread in c["LEGS"]:
            n = swap_side(name)
            self.legs[n] = (sx, hy, spread, name in c["TRIPOD_A"])
        for n in sorted(self.legs, key=lambda k: (k[0], k[1])):
            self.ORDER += [("Femur" + n, "Body"), ("Tibia" + n, "Femur" + n)]
        self.ROLE = {"Body": "spine", "Tail1": "tail", "Tail2": "tail"}
        pt = (0.0, -c["ANKLE_Z"])
        self.limbs = {n: Limb(n, sx * 1.46, pt, pt, 0.0 if a else 0.5, "leg")
                      for n, (sx, hy, sp, a) in self.legs.items()}
        self.rest = self.key("idle")
        sh_l, el_l, wr_l = self.arm_points("idle", "L")
        sh_r, el_r, wr_r = self.arm_points("idle", "R")
        self.arm_len = {"L": (np.linalg.norm(el_l - sh_l), np.linalg.norm(wr_l - el_l)),
                        "R": (np.linalg.norm(el_r - sh_r), np.linalg.norm(wr_r - el_r))}
        self.arm_hinge = {s: unit(np.cross(e - sh, w - e)) for s, (sh, e, w) in
                          (("L", (sh_l, el_l, wr_l)), ("R", (sh_r, el_r, wr_r)))}
        self.rest_dirs = {}

    def arm_points(self, pose, side):
        """Плечо, локоть, запястье руки side (договор: L — +x, поднятая раскрытая клешня; R — −x, с горшком)."""
        c = self.c
        if side == "L":
            sh, el, wr, _, _ = c["ARM_R"][pose]
            return V(sh), V(el), V(wr)
        sh, el, (px, py, pz) = c["ARM_L"][pose]
        return V(sh), V(el), V(px, py + 0.47, pz + 0.2)  # запястье над горшком (как _arm_left)

    def key(self, name):
        c = self.c
        p = c["POSES"][name]
        ch = {"dz": p["dz"], "pitch": p["pitch"], "roll": p["roll"], "yaw": 0.0, "t1": p["tail"][0],
              "t2": p["tail"][1], "t1s": 0.0, "t2s": 0.0, "can_tip": 0.0, "Lpitch": c["ARM_R"][name][3]}
        for s in "LR":
            _, el, wr = self.arm_points(name, s)
            for i, v in enumerate((*el, *wr)):
                ch[s + self.ARM[i]] = float(v)
        return ch

    def limit(self, ch):
        ch = dict(ch)
        for k in ("t1", "t2", "t1s", "t2s"):
            clamp_rel(ch, self.rest, k, LIMITS["tail"] - 1)
        return ch

    def planted(self, where):
        """Шарики ступней на земле: where[нога] = (x, y); по умолчанию — под боком, как в idle."""
        out = {}
        for n, (sx, hy, sp, _) in self.legs.items():
            x, y = where.get(n, (sx * 1.46, hy + sp))
            out[n] = (V(x, y, self.c["ANKLE_Z"]), 0.0, True)
        return out

    def body(self, ch):
        c = self.CENTER
        return (T((0.0, 0.0, ch["dz"])) @ tilt(c, "X", ch["pitch"]) @ tilt(c, "Y", ch["roll"])
                @ tilt(c, "Z", ch["yaw"]))

    def solve(self, ch, tg, dirs=False):
        c = self.c
        F, J = {}, {}
        mb = self.body(ch)
        F["Body"], J["Body"] = mb, app(mb, self.CENTER)
        t0, t2 = self.TAIL[0], self.TAIL[2]
        m1 = mb @ tilt(t0, "X", ch["t1"]) @ tilt(t0, "Y", ch["t1s"])
        m2 = m1 @ tilt(t2, "X", ch["t2"]) @ tilt(t2, "Y", ch["t2s"])
        F["Tail1"], J["Tail1"] = m1, app(mb, t0)
        F["Tail2"], J["Tail2"] = m2, app(m1, t2)
        F["Can"], J["Can"] = m2 @ tilt(self.CAN, "X", ch["can_tip"]), app(m2, self.CAN)
        signed = {}
        for s in "LR":
            sh = self.arm_points("idle", s)[0]
            el_k = V(*(ch[s + k] for k in self.ARM[:3]))
            wr_k = V(*(ch[s + k] for k in self.ARM[3:]))
            lu, ll = self.arm_len[s]
            el = sh + lu * unit(el_k - sh)
            wr = el + ll * unit(wr_k - el)
            hinge = unit(np.cross(el - sh, wr - el))
            if np.linalg.norm(np.cross(el - sh, wr - el)) < 1e-3:
                hinge = self.arm_hinge[s]
            F["ArmUpper" + s], J["ArmUpper" + s] = mb @ seg_frame(sh, el, hinge), app(mb, sh)
            F["ArmLower" + s], J["ArmLower" + s] = mb @ seg_frame(el, wr, hinge), app(mb, el)
            hand = mb @ T(wr) @ (R("X", ch["Lpitch"]) if s == "L" else np.eye(4))  # горшок держит ровно
            F["Claw" + s], J["Claw" + s] = hand, app(mb, wr)
            bend = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(unit(el - sh), unit(wr - el)))))))
            signed[f"knee:Локоть{s}"] = bend
        miss, lowest = 0.0, 9.0
        for n, (sx, hy, sp, _) in self.legs.items():
            target = tg[n][0]
            hip = app(mb, (sx * 0.8, hy, self.H0 + 0.28))
            pole = V(sx * 0.5, 0.0, 1.0)  # колено вверх-наружу
            knee, ankle, m = ik(hip, target, c["FEMUR"], c["TIBIA"], pole)
            miss = max(miss, m)
            hinge = unit(np.cross(target - hip, pole))
            F["Femur" + n], J["Femur" + n] = seg_frame(hip, knee, hinge), hip
            F["Tibia" + n], J["Tibia" + n] = seg_frame(knee, ankle, hinge), knee
            lowest = min(lowest, ankle[2] - 0.13 - 0.07)  # шар ступни r 0.13, центр на 0.07 ниже лодыжки
            if not dirs:
                a, b = unit(knee - hip), unit(ankle - knee)
                signed[f"knee:{n}"] = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b))))))
        return F, J, {"miss": miss, "lowest": lowest + 0.0, "signed": signed}

    def eye_cam(self):
        f0, _, _ = self.solve(self.rest, self.rest_targets())
        return {"part": "Body", "pos": [round(float(v), 4) for v in AX @ app(f0["Body"], self.EYE[1]) * self.K]}

    def leg_gait(self, T_, duty, a, h, xin, spread=1.0, center_shift=0.01):
        center = {n: hy + sp * spread + center_shift for n, (sx, hy, sp, _) in self.legs.items()}
        g = {"T": T_, "duty": {"leg": duty}, "h": {"leg": h}, "phi": {"leg": (0.0, 0.0, 0.0)}, "xin": {},
             "center": center}
        g = gait_a(g, 2 * a / (duty * T_))
        g["xin_side"] = xin
        return g

    def targets(self, g):
        def f(t):
            out = {}
            for n, lb in self.limbs.items():
                pos, phi, st = gait_target(lb, t, g)
                if not st:  # в переносе ступня поджимается к телу (как run_b концепта: x 1.46 → 1.28)
                    s = ((t / g["T"] - lb.phase) % 1.0 - g["duty"]["leg"]) / (1 - g["duty"]["leg"])
                    pos = pos - V(np.sign(lb.x) * g["xin_side"] * math.sin(math.pi * s), 0.0, 0.0)
                out[n] = (pos, phi, st)
            return out
        return f

    def contacts(self, g):
        a = [n for n, lb in self.limbs.items() if lb.phase == 0.0]
        b = [n for n, lb in self.limbs.items() if lb.phase != 0.0]
        return {"тройка " + "-".join(sorted(a)) + " касается земли": 0.0,
                "тройка " + "-".join(sorted(b)) + " касается земли": round(g["T"] / 2, 4)}

    def clips(self):
        rest = self.rest
        dur = 3.2
        H0 = self.H0

        def idle_extra(t, ch):
            ch["dz"] += 0.012 * wave(t, dur, 2)
            ch["t1"] += 3.0 * wave(t, dur, 1)
            ch["t2"] += 4.0 * wave(t, dur, 1, -0.8) - 4.0 * math.sin(-0.8)
            ch["t1s"] += 4.0 * wave(t, dur, 1, 0.5) - 4.0 * math.sin(0.5)
            ch["can_tip"] += 7.0 * (bump(t, 0.6, 1.1) + bump(t, 2.2, 2.7))  # капает на цветок
            ch["Lwz"] += 0.05 * wave(t, dur, 2)  # раскрытая клешня покачивается
            ch["Lpitch"] += 8.0 * wave(t, dur, 2, 0.6) - 8.0 * math.sin(0.6)
            ch["yaw"] += 2.0 * wave(t, dur, 1)

        out = [Clip("idle", "Покой", dur, [rest], lambda t: self.planted({}), idle_extra)]

        ra, rb = self.key("run_a"), self.key("run_b")
        ra.update(can_tip=10.0, yaw=-3.0)  # лейка клюёт на приземлении — брызги на цветок (гэг)
        rb.update(can_tip=-4.0, yaw=-1.0)
        # руки не зеркалятся: клешни разные (горшок и раскрытая) — качаются с каждым шагом
        keys = [ra, rb, mirror(ra, [], self.NEG), mirror(rb, [], self.NEG)]
        g = self.leg_gait(0.4, 0.52, 0.37, 0.34, 0.18)
        out.append(Clip("run", "Бег тройками (семенит)", 0.4, keys, self.targets(g), gait=g, events=self.contacts(g)))

        wkeys = [blend(rest, k, 0.4) for k in keys]
        gw = self.leg_gait(0.8, 0.62, 0.22, 0.2, 0.08)
        out.append(Clip("walk", "Шаг", 0.8, wkeys, self.targets(gw), gait=gw, events=self.contacts(gw)))

        brace = dict(rest, dz=-0.06, pitch=-8.0, roll=7.0, yaw=9.0, t1=rest["t1"] + 18.0, t2=rest["t2"] + 22.0,
                     t1s=22.0, t2s=26.0, can_tip=14.0, Lpitch=-50.0, Lwx=1.2, Lwy=-0.9, Lwz=H0 + 1.35,
                     Rex=-0.95, Rey=-0.5, Rez=H0 + 0.72)
        yank = dict(rest, dz=-0.02, pitch=-2.0, roll=0.0, yaw=0.0, t1=rest["t1"] + 4.0, t2=rest["t2"] - 6.0,
                    t1s=0.0, t2s=0.0, can_tip=-5.0, Lpitch=0.0, Lwx=1.12, Lwy=-1.2, Lwz=H0 + 0.8)
        skeys = [brace, yank, mirror(brace, [], self.NEG), mirror(yank, [], self.NEG)]
        where = {n: (sx * 1.58, hy + sp * 1.1) for n, (sx, hy, sp, _) in self.legs.items()}
        out.append(Clip("struggle", "Сопротивление (втягивание в Ловибум)", 0.8, skeys,
                        lambda t, w=where: self.planted(w)))
        return out


CREATURES = {"DevourerVending": Devourer, "CanteenCamel": Camel, "CanScorpion": Scorpion}


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    args = sys.argv[1:]
    write = "--check" not in args
    ids = [a for a in args if not a.startswith("--")] or list(CREATURES)
    ok = True
    for cid in ids:
        if cid not in CREATURES:
            print(f"неизвестное существо {cid}; есть: {', '.join(CREATURES)}")
            return 2
        cr = CREATURES[cid]()
        print(f"{cid}: частей {len(cr.ORDER)}, масштаб {cr.K}", flush=True)
        ok = cr.export(write) and ok
    print("CLIPS_OK" if ok else "CLIPS_WARN: есть нарушения пределов — см. «!» выше", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
