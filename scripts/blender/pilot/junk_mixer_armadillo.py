"""Концепт Э3, зона 1 «Свалка», пачка 5 (D78, D91, D92): «Бетономешалка-броненосец» (JunkMixerArmadillo, Epic) —
четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md, Epic Свалки): «Бетономешалка-броненосец, барабан-панцирь крутится». Панцирь —
барабан автобетономешалки: оранжевая «груша» ярусами D39 лежит вдоль спины, зад приподнят (12°), по ней — две
кремовые спиральные полосы, поперёк — пояса-ребра броненосца; посередине — широкий хромированный бандаж (признак Epic
Свалки, D91: одна заметная хромовая деталь, без свечения). Сзади — круглая горловина барабана, из-под неё вниз-назад
свисает разгрузочный жёлоб из трёх сегментов — хвост броненосца (в кольцах). Под барабаном — светлое брюхо зверя на
стальных ложементах; спереди из-под барабана — голова броненосца: оранжевый щиток-«каска», длинная узкая морда с
маленьким тёмным носом, короткие уши назад-вбок, большие глаза с бликом; лапы короткие, с длинными кремовыми когтями.
Гэг «Замес» (такт тишины, поза gag): 1) барабан проворачивается (полосы уезжают по спирали, вокруг — дуги вращения),
2) броненосец задирает морду и поворачивает её к камере, жмурится от удовольствия, уши в стороны, 3) жёлоб-хвост
отводит вбок, и с него шлёпается комок бетона. Дуги и бетон — гэг-эффект (часть Mix): в модель не входят, в игре —
частицы и звук «шшух-шлёп».

Ноги — шаблон D78 четвероногого (как у Утюга-носорога): передние Upper + Lower + Paw (сгиб вперёд), задние Thigh +
Shin + Foot (сгиб назад); колени опорных ног — двухзвенная IK от бедра к лодыжке, маховых — углами.

Части — отдельные объекты (будущие Motor6D): Body, Drum, Head, EarL, EarR, Tail + 12 частей ног = 18;
Mix — гэг-эффект (только в gag), не часть модели. Масштаб K = 1.125: рост ≈ 2.5, длина ≈ 3.6.
Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender (bpy, mathutils) и scripts/blender/concepts510/ck.py (детали D39 поверх art_style.py).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import bpy  # noqa: E402
import ck as C  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S  # art_style: Art, octagon

# Фаски в концепте — только на крупных деталях (как у образцов пачек 3–4): счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkMixerArmadillo"
NAME_RU = "Бетономешалка-броненосец"
RARITY = "Epic"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — броненосец, у которого панцирь — барабан автобетономешалки. Оранжевая «груша» барабана "
    "лежит вдоль спины (зад приподнят), по ней — две кремовые спиральные полосы, поперёк — пояса-ребра, как у "
    "броненосца; сзади — горловина, из-под неё свисает разгрузочный жёлоб — хвост в кольцах. Спереди из-под барабана "
    "— голова броненосца: щиток-каска, длинная узкая морда, короткие уши, когтистые лапы.",
    "Признак Epic Свалки (D91): широкий хромированный бандаж посередине барабана (светлый хром с тёмными кантами и "
    "бликами), виден сбоку, сверху и спереди; без свечения и неона. Эпик против Rare: сложнее силуэт (груша барабана, "
    "жёлоб-хвост, уши), больше отделки (спираль полос, пояса, горловина с губой, ложементы), гэг меняет вид целиком.",
    "Силуэт: сбоку — оранжевый купол-груша на коротких лапах, спереди внизу — голова с длинной мордой, "
    "сзади — жёлоб вниз-назад. Спереди — круглый торец барабана с хромовым ободом по бокам, под ним морда. Сзади — "
    "тёмная горловина и жёлоб.",
    "Морда и эмоция: довольный работяга — крупные круглые глаза с бликом смотрят чуть вниз на игрока, румянец, "
    "маленькая улыбка под маленьким тёмным носом; зубов нет.",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF* (сгиб вперёд), задние ThighB* + ShinB* + "
    "FootB* (сгиб назад); короткие лапы броненосца цвета кожи, колени и лодыжки темнее, на каждой лапе три длинных "
    "кремовых когтя (передние длиннее — копатель).",
    "Бег: семенящая рысь по диагоналям (FR+BL, затем FL+BR), барабан на бегу проворачивается (run_a 0°, run_b 30°), "
    "жёлоб-хвост качается; run_a — контакт: корпус ниже, морда вниз, уши назад; run_b — перенос: корпус выше.",
    "Гэг (такт тишины перед раскрытием, поза gag): «Замес» — 1) барабан проворачивается на 75° (полосы уехали по "
    "спирали, вокруг — дуги вращения), 2) броненосец задирает морду, поворачивает её к камере и жмурится от "
    "удовольствия, уши в стороны, 3) жёлоб-хвост отводит вбок, с него шлёпается комок бетона. Дуги и бетон — "
    "гэг-эффект (часть Mix), в модель не входят; в игре — частицы и звук.",
    "Вид глазами (pov = run_a): камера EyeCam перед кончиком носа на высоте глаз; тело в кадр не попадает (D79). "
    "Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Drum, Head, EarL, EarR, Tail + ноги 4 × 3 = 18 (в пределе 10–25). "
    "Drum ← Body (drum_pivot, вращение вокруг оси барабана — роль wheel), Head ← Body (head_pivot), EarL/EarR ← Head "
    "(ear_pivot), Tail ← Body (tail_pivot — жёлоб под горловиной); ноги ← Body. Mix — эффект, не часть.",
    "Модерация и оригинальность: людей, черепов, оружия, надписей, логотипов и марок техники нет (полосы — без "
    "знаков, на барабане ничего не написано). Не похож на известных персонажей и игрушечные машинки: броненосец с "
    "барабаном-панцирем ярусами D39, жёлоб-хвост, хромовый бандаж.",
]
PALETTE = {
    "drum": "E8742A",  # барабан-панцирь (кольца D39)
    "drumD": "B9531B",  # щиток-каска головы, пояса барабана
    "stripe": "F4EAD2",  # спиральные полосы барабана
    "metalC": "B4BFCE",  # хром бандажа — признак Epic (D91)
    "metalCD": "667286",  # канты бандажа — тёмная полоса хрома
    "metalCL": "F7FAFD",  # блики хрома
    "steel": "8E96A3",  # ложементы, губа горловины, кронштейн жёлоба, ступица
    "steelD": "555C69",  # торец горловины, кольца жёлоба
    "hole": "2A2630",  # горловина изнутри
    "chute": "E8742A",  # жёлоб-хвост (цвет барабана)
    "skin": "C99A78",  # кожа броненосца: брюхо, голова, лапы (кольца D39)
    "skinL": "E3C3A4",  # низ брюха, морда снизу
    "skinD": "9C7356",  # колени, лодыжки
    "claw": "F3E9D2",  # когти
    "nose": "3A2A2E",  # нос — тёмный кончик морды (v2: розовый «пятачок» читался свиньёй)
    "earIn": "D9A08F",  # ухо внутри (v2: приглушённое — розовые высокие уши читались кроличьими)
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки, ноздри, улыбка
    "glint": "FFFFFF",  # блики
    "cheek": "FF9CB0",  # румянец
    "concrete": "A9A49B",  # комок бетона (гэг-эффект)
    "swirl": "EEF1F6",  # дуги вращения (гэг-эффект)
}
RINGS = {"drum", "skin"}  # кольца D39 — на барабане и коже

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.125  # v2: рост ≥ 2.5 при ≤ 3.7 в длину
ZB = 0.45  # низ брюха в покое
BELLY_TOP = ZB + 0.32
BODY_C = Vector((0.0, 0.05, ZB + 0.3))  # точка наклона корпуса
# Барабан: ось вдоль y через DRUM_C, зад приподнят на DRUM_TILT; в осях барабана y — ось (−1 перед, +1 горловина)
DRUM_C = Vector((0.0, 0.1, BELLY_TOP + 0.62))
DRUM_TILT = 12.0
DRUM_M = Matrix.Translation(DRUM_C) @ Matrix.Rotation(math.radians(DRUM_TILT), 4, "X")
DRUM_FRAME = DRUM_M @ Matrix.Rotation(math.radians(90.0), 4, "Z")  # оси части Drum: локальная x — ось барабана
DRUM_N = 12  # граней у ярусов барабана
# ярусы барабана (y0, y1, радиус): перекрываются на 0.02 — торцы соседей не совпадают
# v2: «груша» лёжа — короткий тупой перед, широкая середина, длинный конус к горловине (v1 — шар, читался улиткой)
SECT = ((-0.97, -0.86, 0.42), (-0.88, -0.7, 0.64), (-0.72, 0.22, 0.8), (0.2, 0.46, 0.7), (0.44, 0.68, 0.58),
        (0.66, 0.86, 0.46), (0.84, 0.95, 0.37))
# участки спиральных полос (y0, y1, радиус яруса): каждый следующий — на грань дальше по кругу
STRIPE_SEGS = ((-0.96, -0.87, 0.42), (-0.87, -0.71, 0.64), (-0.7, -0.41, 0.8), (-0.09, 0.21, 0.8),
               (0.21, 0.45, 0.7), (0.45, 0.67, 0.58), (0.67, 0.85, 0.46), (0.85, 0.94, 0.37))
STRIPE_FACES = 2  # v2: полоса шириной в две грани (v1 — в одну, читалась пятнами)
BANDS = ((-0.62, -0.56), (0.05, 0.11))  # пояса-рёбра броненосца на широком ярусе
RING_C, RING_Y = -0.25, 0.12  # хромовый бандаж: центр по оси и полуширина (на самом широком месте)
R_MAX = 0.8
HEAD_PIV = Vector((0.0, -0.86, ZB + 0.42))  # голова кивает и поворачивается вокруг этой точки
EAR_PIV = Vector((0.15, -0.98, ZB + 0.76))
TAIL_PIV = Vector((0.0, 1.1, DRUM_C.z - 0.1))  # шарнир жёлоба под горловиной
CHUTE_DOWN = 52.0  # жёлоб в покое — вниз-назад под этим углом к горизонту
CHUTE = ((0.27, 0.3, 0.17), (0.24, 0.26, 0.15), (0.2, 0.22, 0.13))  # сегменты: (длина, ширина, высота бортов)
EYE_CAM = (0.0, -1.7, ZB + 0.6)  # перед кончиком носа, на высоте глаз
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.44, -0.46, 0.3, 0.28, True),
    "FR": (-0.44, -0.46, 0.3, 0.28, True),
    "BL": (0.44, 0.56, 0.32, 0.29, False),
    "BR": (-0.44, 0.56, 0.32, 0.29, False),
}
HIP_Z = ZB + 0.12
SPLAY = 10.0
FOOT_YAW = 8.0
FOOT_SOLE = [(0.1, -0.13), (-0.2, -0.13), (-0.3, -0.115)]  # (y, z) нижних точек лапы от лодыжки
TOE = (-0.32, -0.1)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), head (кивок ° + вниз, поворот ° + к левому боку), look, lid, happy (зажмурился),
# ears (наружу°, вперёд°), spin (° барабана), tail (° вверх), tail_yaw (° к левому боку), mix (эффект гэга);
# legs — как у Утюга-носорога: ("ik", y лодыжки, φ [, z, отведение]) / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "head": (4.0, 0.0), "look": (0.0, -0.25), "lid": 0.0, "happy": False,
        "ears": (24.0, -18.0), "spin": 0.0, "tail": 0.0, "tail_yaw": 0.0, "mix": False,
        "legs": {"FL": ("ik", -0.48, 0.0), "FR": ("ik", -0.48, 0.0), "BL": ("ik", 0.58, 0.0),
                 "BR": ("ik", 0.58, 0.0)},
    },
    "run_a": {
        "lift": -0.04, "pitch": 4.0, "head": (10.0, 0.0), "look": (0.0, -0.1), "lid": 0.0, "happy": False,
        "ears": (30.0, -38.0), "spin": 0.0, "tail": 14.0, "tail_yaw": 0.0, "mix": False,
        "legs": {"FR": ("ik", -0.74, 14.0), "BL": ("ik", 0.38, 6.0), "FL": ("ik", -0.27, -28.0),
                 "BR": ("ik", 0.8, -30.0)},
    },
    "run_b": {
        "lift": 0.05, "pitch": -2.0, "head": (2.0, 0.0), "look": (0.0, -0.1), "lid": 0.0, "happy": False,
        "ears": (20.0, -6.0), "spin": 30.0, "tail": -10.0, "tail_yaw": 0.0, "mix": False,
        "legs": {"FR": ("ik", -0.48, 0.0), "BL": ("ik", 0.58, 0.0), "FL": ("fk", 50.0, -70.0, -25.0),
                 "BR": ("fk", -40.0, 65.0, 15.0)},
    },
    # гэг «Замес»: барабан провернулся, морда вверх и к камере, зажмурился, уши в стороны, жёлоб вбок, бетон шлёпается
    "gag": {
        "lift": 0.03, "pitch": -4.0, "head": (-16.0, 22.0), "look": (0.0, 0.0), "lid": 0.0, "happy": True,
        "ears": (45.0, -20.0), "spin": 75.0, "tail": 12.0, "tail_yaw": 38.0, "mix": True,
        "legs": {"FL": ("ik", -0.56, 0.0, None, 14.0), "FR": ("ik", -0.56, 0.0, None, 14.0),
                 "BL": ("ik", 0.6, 0.0), "BR": ("ik", 0.6, 0.0)},
    },
}
POSES["pov"] = POSES["run_a"]


# ── Деталь-объект ─────────────────────────────────────────────────────────────────────────────────────────────


class _Part(S.Art):
    """Одна будущая часть Motor6D — свой меш; цвет ключа красится при первой детали этого цвета."""

    def _add(self, bm, key, planes, matrix):
        if key not in self.colors:
            self.paint(key, PALETTE[key], rings=key in RINGS)
        super()._add(bm, key, planes, matrix)


def _part(name, transform):
    a = _Part(f"{ID}_{name}", ring_z0=1.0)
    a.ring = C.RING_V2
    a.transform = transform
    return a


def _collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def _local(a, m, fn):
    """Детали fn() в дополнительной матрице m (поверх Art.transform детали)."""
    base = a.transform
    a.transform = base @ m
    try:
        fn()
    finally:
        a.transform = base


# ── Кинематика ноги (как у Утюга-носорога) ────────────────────────────────────────────────────────────────────


def _dir(theta):
    t = math.radians(theta)
    return Vector((0.0, -math.sin(t), -math.cos(t)))


def _theta(v):
    return math.degrees(math.atan2(-v.y, -v.z))


def _rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def _ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def _seg(joint, theta, sp):
    return Matrix.Translation(joint) @ sp @ _rx(-theta)


def _foot_m(x, phi, splay):
    yaw = math.copysign(FOOT_YAW * splay / SPLAY, x)
    return Matrix.Rotation(math.radians(yaw), 4, "Z") @ _rx(-phi)


def _sole_drop(phi):
    m = _rx(-phi)
    return -min((m @ Vector((0.0, y, z))).z for y, z in FOOT_SOLE)


def _ik(v, l1, l2, knee_forward):
    d = min(max(v.length, 1e-4), (l1 + l2) * 0.9999)
    cos_g = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    g = math.degrees(math.acos(max(-1.0, min(1.0, cos_g))))
    t1 = _theta(v) + (g if knee_forward else -g)
    knee = l1 * _dir(t1)
    return t1, _theta(v.normalized() * d - knee)


def _leg_chain(name, spec, mb):
    x, y, l1, l2, front = LEGS[name]
    hip = mb @ Vector((x, y, HIP_Z))
    if spec[0] == "ik":
        ay, phi = spec[1], spec[2]
        az = spec[3] if len(spec) > 3 and spec[3] is not None else _sole_drop(phi)
        splay = spec[4] if len(spec) > 4 else SPLAY
        dzw = az - hip.z
        local = Vector((0.0, ay - hip.y, dzw / math.cos(math.radians(splay))))
        t1, t2 = _ik(local, l1, l2, front)
        vz = dzw
    else:
        _, t1, t2, phi = spec
        splay = SPLAY
        vz = (l1 * _dir(t1) + l2 * _dir(t2)).z
    sp = Matrix.Rotation(math.radians(math.copysign(splay, x * vz)), 4, "Y")
    knee = hip + sp @ (l1 * _dir(t1))
    ankle = knee + sp @ (l2 * _dir(t2))
    return hip, knee, ankle, (t1, t2, phi), sp, splay


def _rig(p):
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = {name: _leg_chain(name, p["legs"][name], mb) for name in LEGS}
    ground = min((ankle + _foot_m(LEGS[name][0], phi, splay) @ Vector((0.0, y, z))).z
                 for name, (_, _, ankle, (_, _, phi), _, splay) in chains.items() for y, z in FOOT_SOLE)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    return mb, chains, g


def _head_m(p):
    nod, yaw = p["head"]
    return C.tilt(HEAD_PIV, "Z", yaw) @ C.tilt(HEAD_PIV, "X", nod)


def _tail_m(p):
    return C.tilt(TAIL_PIV, "Z", p["tail_yaw"]) @ C.tilt(TAIL_PIV, "X", p["tail"])


def body_point(local, pose="idle"):
    mb, _, g = _rig(POSES[pose])
    return tuple(g @ mb @ Vector(local))


def drum_pivot(pose="idle"):
    return body_point(DRUM_C, pose)


def head_pivot(pose="idle"):
    return body_point(HEAD_PIV, pose)


def tail_pivot(pose="idle"):
    return body_point(TAIL_PIV, pose)


def ear_pivot(s, pose="idle"):
    p = POSES[pose]
    mb, _, g = _rig(p)
    return tuple(g @ mb @ _head_m(p) @ Vector((s * EAR_PIV.x, EAR_PIV.y, EAR_PIV.z)))


# ── Ноги броненосца ───────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, hind):
    m = 0.17 if hind else 0.15
    a.prism("skin", S.octagon(-m, m, -m - 0.01, m + 0.01, 0.05), -0.2, 0.06)  # мышца ярусом у бедра
    a.prism("skin", S.octagon(-0.115, 0.115, -0.115, 0.115, 0.035), -length + 0.03, -0.18)
    C.disc(a, "skinD", -length, 0.0, 0.11, -0.125, 0.125, n=8, axis="x")  # колено


def _lower(a, length):
    a.prism("skin", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.03), -length + 0.04, 0.03)


def _foot(a, front):
    """Лапа броненосца: сустав-шар, подушка ярусом, три длинных кремовых когтя (передние длиннее)."""
    C.disc(a, "skinD", 0.0, 0.0, 0.09, -0.1, 0.1, n=8, axis="x")  # лодыжка
    a.prism("skin", S.octagon(-0.14, 0.14, -0.2, 0.1, 0.06), -0.13, -0.04)
    a.prism("skin", S.octagon(-0.11, 0.11, -0.14, 0.07, 0.045), -0.05, 0.02)
    tip = -0.36 if front else -0.31
    for k in (-1, 0, 1):
        x = k * 0.085
        C.bar(a, "claw", (x, -0.15, -0.075), (x * 1.15, tip, -0.115), 0.055, 0.045, bevel=0)


# ── Корпус: брюхо на ложементах, кронштейн жёлоба ─────────────────────────────────────────────────────────────


def _body(a):
    a.prism("skin", S.octagon(-0.5, 0.5, -0.74, 0.84, 0.16), ZB, BELLY_TOP)  # брюхо
    a.prism("skinL", S.octagon(-0.4, 0.4, -0.64, 0.74, 0.12), ZB - 0.06, ZB + 0.02)  # низ брюха ярусом
    a.prism("skin", S.octagon(-0.26, 0.26, -0.98, -0.6, 0.08), ZB + 0.08, ZB + 0.6)  # шея под торцом барабана
    # стальные ложементы под барабаном: поперечные полосы, концы обнимают барабан снизу
    for y in (-0.5, 0.55):
        a.box("steel", -0.58, 0.58, y - 0.07, y + 0.07, BELLY_TOP - 0.12, BELLY_TOP + 0.06, bevel=0)
        for s in (1, -1):
            x0, x1 = sorted((s * 0.5, s * 0.62))
            a.box("steel", x0, x1, y - 0.07, y + 0.07, BELLY_TOP - 0.05, BELLY_TOP + 0.3, bevel=0)
    # кронштейн жёлоба: стойка от зада брюха к шарниру под горловиной
    C.bar(a, "steel", (0.0, 0.76, BELLY_TOP - 0.05), (0.0, TAIL_PIV.y - 0.02, TAIL_PIV.z - 0.02), 0.14, 0.1, bevel=0)
    C.disc(a, "steelD", TAIL_PIV.z, TAIL_PIV.y, 0.07, -0.12, 0.12, n=8, axis="x")  # ось шарнира


# ── Барабан-панцирь ───────────────────────────────────────────────────────────────────────────────────────────


def _around(a, key, ang, x_half, r0, r1, y0, y1):
    """Пластина на грани барабана под углом ang (° в плоскости x–z от +x к +z): x_half — полуширина по касательной,
    r0…r1 — от оси наружу, y0…y1 — вдоль оси."""
    a.box(key, -x_half, x_half, y0, y1, r0, r1, bevel=0, matrix=_ry(90.0 - ang))


def _drum(a):
    """Барабан в осях части, где локальная x — ось барабана (DRUM_FRAME): роль wheel в clips_rig вращает часть вокруг
    её оси x. Детали ниже записаны с осью вдоль y — поворот Rz(−90) переводит их в оси части (форма та же)."""
    _local(a, Matrix.Rotation(math.radians(-90.0), 4, "Z"), lambda: _drum_y(a))


def _drum_y(a):
    for y0, y1, r in SECT:
        C.disc(a, "drum", 0.0, 0.0, r, y0, y1, n=DRUM_N, axis="y")
    # пояса-рёбра броненосца
    for y0, y1 in BANDS:
        C.disc(a, "drumD", 0.0, 0.0, R_MAX + 0.055, y0, y1, n=DRUM_N, axis="y", bevel=0)
    # две спиральные полосы: на каждом участке — на грань (30°) дальше
    step = 360.0 / DRUM_N
    half_face = math.sin(math.pi / DRUM_N)
    apo = math.cos(math.pi / DRUM_N)
    for k, (y0, y1, r) in enumerate(STRIPE_SEGS):
        for base in (0, DRUM_N // 2):
            for f in range(STRIPE_FACES):
                ang = (base + k + f) * step
                _around(a, "stripe", ang, r * half_face * 0.98, r * apo - 0.03, r * apo + 0.022, y0 + 0.01,
                        y1 - 0.01)
    # хромовый бандаж (признак Epic): широкое кольцо, тёмные канты, блики на верхних гранях
    rr = R_MAX + 0.075
    C.disc(a, "metalC", 0.0, 0.0, rr, RING_C - RING_Y, RING_C + RING_Y, n=DRUM_N, axis="y", bevel=0)
    for s in (1, -1):
        y0, y1 = sorted((RING_C + s * RING_Y, RING_C + s * (RING_Y + 0.04)))
        C.disc(a, "metalCD", 0.0, 0.0, rr - 0.03, y0, y1, n=DRUM_N, axis="y", bevel=0)
    apo_r = rr * apo
    for ang in (60.0, 90.0, 120.0, 240.0, 300.0):
        _around(a, "metalCL", ang, 0.05, apo_r - 0.02, apo_r + 0.012, RING_C - RING_Y + 0.025,
                RING_C + RING_Y - 0.025)
    # перед: ступица на торце
    C.disc(a, "steel", 0.0, 0.0, 0.2, -1.0, -0.95, n=10, axis="y", bevel=0)
    # зад: торец горловины, тёмный проём, губа из пластин по кругу
    C.disc(a, "steelD", 0.0, 0.0, 0.39, 0.93, 1.0, n=DRUM_N, axis="y", bevel=0)
    C.disc(a, "hole", 0.0, 0.0, 0.28, 0.97, 1.03, n=DRUM_N, axis="y", bevel=0)
    for j in range(10):
        _around(a, "steel", j * 36.0, 0.1, 0.27, 0.37, 0.98, 1.1)


# ── Голова броненосца ─────────────────────────────────────────────────────────────────────────────────────────


def _head(a, p):
    hz = ZB + 0.55  # центр черепа
    C.blob(a, "skin", (0.0, -1.08, hz), 0.29, 0.26, 0.25, n=4)
    # щиток-каска (цвет барабана темнее) ярусами
    a.prism("drumD", S.octagon(-0.23, 0.23, -1.27, -0.88, 0.08), hz + 0.16, hz + 0.27)
    a.prism("drumD", S.octagon(-0.15, 0.15, -1.22, -0.94, 0.05), hz + 0.26, hz + 0.32)
    # морда (v2): три яруса — длинная узкая трубочка броненосца чуть вниз, на кончике маленький тёмный нос; рот —
    # тонкая линия по бокам морды, загнутая вверх к щекам (v1: широкий пятачок спереди читался свиньёй)
    ms = C.tilt((0.0, -1.2, hz - 0.08), "X", 10.0)

    def snout():
        a.prism("skin", S.octagon(-0.16, 0.16, hz - 0.21, hz + 0.04, 0.06), -1.38, -1.14, axis="y")
        a.prism("skin", S.octagon(-0.11, 0.11, hz - 0.2, hz - 0.02, 0.04), -1.55, -1.36, axis="y")
        a.prism("skin", S.octagon(-0.075, 0.075, hz - 0.19, hz - 0.06, 0.025), -1.64, -1.53, axis="y")
        a.prism("skinL", S.octagon(-0.12, 0.12, hz - 0.23, hz - 0.17, 0.02), -1.5, -1.14, axis="y")  # подбородок
        a.prism("nose", S.octagon(-0.06, 0.06, hz - 0.18, hz - 0.07, 0.02), -1.67, -1.62, axis="y")
        for s in (1, -1):
            C.bar(a, "dark", (s * 0.112, -1.49, hz - 0.175), (s * 0.163, -1.3, hz - 0.16), 0.02, 0.022, bevel=0)
            C.bar(a, "dark", (s * 0.163, -1.3, hz - 0.16), (s * 0.168, -1.22, hz - 0.11), 0.02, 0.022, bevel=0)

    _local(a, ms, snout)
    # глаза по бокам лба, развёрнуты наружу; румянец под ними
    for s in (1, -1):
        c = (s * 0.165, -1.345, hz + 0.08)  # v2: перед лбом (крупный череп прятал глаза)

        def eye(c=c):
            C.disc(a, "skin", c[0], c[2], 0.125, c[1] + 0.01, c[1] + 0.14, n=8, axis="y")  # гнездо
            if p["happy"]:
                C.closed_eye(a, (c[0], c[1] - 0.005, c[2]), 0.17, key="dark", happy=True)
            else:
                C.round_eye(a, (c[0], c[1] - 0.005, c[2]), 0.1, look=p["look"], pupil=0.58, depth=0.04,
                            lid=p["lid"], lid_key="skin")

        _local(a, C.tilt(c, "Z", s * 26.0), eye)
        x0, x1 = sorted((s * 0.2, s * 0.29))
        a.box("cheek", x0, x1, -1.24, -1.15, hz - 0.12, hz - 0.05, bevel=0)


def _ear(a, s):
    """Ухо броненосца: короткое, сужается кверху, внутри приглушённо-розовое."""
    x, y, z = s * EAR_PIV.x, EAR_PIV.y, EAR_PIV.z
    # v2: короче и шире, отведено назад-вбок (v1 — высокие розовые уши торчком читались кроличьими)
    a.box("skin", x - 0.075, x + 0.075, y - 0.03, y + 0.04, z - 0.04, z + 0.16)
    a.box("skin", x - 0.055, x + 0.055, y - 0.02, y + 0.03, z + 0.14, z + 0.25)
    a.box("earIn", x - 0.05, x + 0.05, y - 0.05, y - 0.02, z + 0.0, z + 0.2, bevel=0)


# ── Жёлоб-хвост ───────────────────────────────────────────────────────────────────────────────────────────────


def _chute_frames():
    """Сегменты жёлоба в покое: (начало, конец, ширина, борт); идут от шарнира вниз-назад, каждый круче."""
    out, p0 = [], Vector(TAIL_PIV) + Vector((0.0, 0.02, -0.04))
    for k, (length, w, h) in enumerate(CHUTE):
        a = math.radians(CHUTE_DOWN + 8.0 * k)
        p1 = p0 + Vector((0.0, length * math.cos(a), -length * math.sin(a)))
        out.append((p0, p1, w, h, a))
        p0 = p1
    return out


def _tail(a):
    """Разгрузочный жёлоб — хвост броненосца: три сегмента-корыта (дно и борта), стыки — тёмные кольца."""
    for k, (p0, p1, w, h, ang) in enumerate(_chute_frames()):
        n = Vector((0.0, math.sin(ang), math.cos(ang)))  # «вверх» сегмента
        q0, q1 = p0 - n * 0.02, p1 - n * 0.02
        C.bar(a, "chute", q0, q1, w, 0.05, bevel=0)  # дно
        for s in (1, -1):
            off = Vector((s * (w / 2 - 0.025), 0.0, 0.0)) + n * (h / 2 - 0.03)
            C.bar(a, "chute", q0 + off, q1 + off, 0.05, h, bevel=0)  # борта
        # кольцо-стык в начале сегмента (обнимает корыто снаружи)
        d = (p1 - p0).normalized()
        c0 = p0 + d * 0.03 + n * (h / 2 - 0.06)
        C.bar(a, "steelD", c0 - d * 0.03, c0 + d * 0.03, w + 0.05, h + 0.04, bevel=0)


def _mix(a):
    """Гэг-эффект (в модель не входит): комок бетона шлёпается с кончика жёлоба (в осях жёлоба)."""
    p0, p1, w, h, ang = _chute_frames()[-1]
    tip = p1
    C.blob(a, "concrete", (tip.x, tip.y - 0.05, tip.z + 0.02), 0.11, 0.1, 0.07, n=3)  # на краю жёлоба
    C.blob(a, "concrete", (tip.x, tip.y + 0.04, tip.z - 0.2), 0.08, 0.08, 0.1, n=3)  # летит вниз


def _swirl(a):
    """Гэг-эффект: дуги вращения вокруг барабана (в осях барабана, без поворота spin)."""
    for y, a0, a1 in ((-0.6, 100.0, 170.0), (0.45, -10.0, 70.0), (-0.25, 200.0, 250.0)):
        n = 5
        pts = []
        for i in range(n + 1):
            t = math.radians(a0 + (a1 - a0) * i / n)
            r = 1.02 if -0.4 < y < 0.0 else 0.94
            pts.append(Vector((r * math.cos(t), y, r * math.sin(t))))
        for i in range(n):
            C.bar(a, "swirl", pts[i], pts[i + 1], 0.05, 0.035, bevel=0)


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры — точки, вокруг которых модуль сам поворачивает деталь («local», в осях Art.transform детали); уши — «in»
# (ось утоплена в голову). Барабан — роль wheel: clips_rig вращает его вокруг оси x детали, а она у Drum — ось
# барабана (DRUM_FRAME), точка вращения — центр барабана на оси. Жёлоб-хвост — роль tail, шарнир под горловиной.
# Mix, MixSwirl — гэг-эффекты (только в gag), в позе idle их нет, в модель не идут.
PROD_SPEC = {
    "eye_part": "Head",  # EyeCam перед носом — едет с головой
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Drum": ("Body", "wheel", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # барабан-панцирь крутится
        "Head": ("Body", "head", ("local", lambda m: tuple(m.HEAD_PIV)), "neck"),
        "EarL": ("Head", "ear", ("in", 0.08, ("local", lambda m: tuple(m.EAR_PIV))), None),
        "EarR": ("Head", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_PIV.x, m.EAR_PIV.y, m.EAR_PIV.z))), None),
        "Tail": ("Body", "tail", ("local", lambda m: tuple(m.TAIL_PIV)), "tail"),  # жёлоб под горловиной
    },
}


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def build(pose="idle"):
    """Строит существо в позе pose (idle / run_a / run_b / pov / gag) в коллекции Concept текущей сцены."""
    if _PROD:
        return _build(pose)
    orig = S._bevel
    S._bevel = _lean_bevel(orig)
    try:
        return _build(pose)
    finally:
        S._bevel = orig


def _build(pose):
    if pose not in POSES:
        raise ValueError(f"{ID}: неизвестная поза {pose!r}")
    p = POSES[pose]
    col = _collection()
    mb, chains, g = _rig(p)
    mh = _head_m(p)
    mt = _tail_m(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    add("Drum", g @ mb @ DRUM_FRAME @ _rx(p["spin"]), _drum)
    add("Head", g @ mb @ mh, _head, p)
    out, fwd = p["ears"]
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * EAR_PIV.x, EAR_PIV.y, EAR_PIV.z))
        add("Ear" + side, g @ mb @ mh @ C.tilt(piv, "Y", s * out) @ C.tilt(piv, "X", fwd), _ear, s)
    add("Tail", g @ mb @ mt, _tail)
    model_parts = len(arts) + 12

    joints = []
    for name, (hip, knee, ankle, (t1, t2, phi), sp, splay) in chains.items():
        x, _, l1, l2, front = LEGS[name]
        top, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        fm = _foot_m(x, phi, splay)
        add(top + name, g @ _seg(hip, t1, sp), _upper, l1, not front)
        add(low + name, g @ _seg(knee, t2, sp), _lower, l2)
        add(foot + name, g @ Matrix.Translation(ankle) @ fm, _foot, front)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]

    if p["mix"]:  # гэг-эффекты, не части модели
        add("Mix", g @ mb @ mt, _mix)
        add("MixSwirl", g @ mb @ DRUM_M, _swirl)

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mb @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if "_Mix" not in a.name)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}
