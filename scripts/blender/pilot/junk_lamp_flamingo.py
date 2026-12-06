"""Концепт Э3, зона 1 «Свалка», пачка 4 (D78, D90, D91): «Торшер-фламинго» (JunkLampFlamingo, Rare) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку EyeCam.
Идея (docs/MONSTER_PLAN.md §4, Rare зоны 1: «Торшер-фламинго, стоит на одной ноге»): фламинго, у которого тело —
розовый плиссированный абажур старого торшера, стоящий как у настоящего торшера (D91): трапеция — узкий верх, широкий
низ с кремовой тесьмой и бахромой. Сверху из латунного патрона вместо лампочки растёт розовая шея S-изгибом с головой
фламинго и изогнутым клювом с чёрным кончиком; из-под широкого края выходят ноги — латунные стойки торшера с
гайками-коленями, ступни — круглые подставки торшера с розовыми перепонками. По бокам абажура — сложенные крылья с
чёрными маховыми, сзади из-под края свисает шнур с вилкой, спереди сбоку — цепочка выключателя. В покое стоит на одной
ноге — силуэт торшера: подставка, стойка, абажур.
Гэг «щёлк»: поджатой лапой фламинго дёргает цепочку выключателя — абажур загорается снизу (Light — эффект, в модель
не идёт), голова поворачивается к камере, глаза широко открыты, клюв приоткрыт, крылья приподняты.

Части — отдельные объекты (шаблон D78, имена MONSTER_PIPELINE §4): Body (абажур), Neck, Head, Jaw (подклювье),
Lids (веки), Chain (цепочка), Tail (шнур с вилкой), WingL, WingR + ноги 2 × (Thigh + Shin + Foot) = 15; Light —
только в позе gag, эффект. Колено — двухзвенная IK от бедра к лодыжке в плоскости y–z, сгиб назад (птичья «пятка»).
1 единица = 1 стад × K. Рамок-колец (Art.frame) нет: тесьма и изнанка — сплошные диски (MONSTER_PIPELINE §11 п.8).
Производство: таблица PROD_SPEC (формат SPECS pilot_prod/build.py) — в конце модуля.
Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender (bpy, bmesh, mathutils) и scripts/blender/concepts510/ck.py (детали D39 поверх art_style.py).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
import ck as C  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S  # art_style: Art, octagon

# Фаски в концепте — только на крупных деталях (как у пачек 2–3): счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkLampFlamingo"
NAME_RU = "Торшер-фламинго"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — фламинго, у которого тело — розовый плиссированный абажур старого торшера, стоящий как у "
    "настоящего торшера (D91): трапеция, узкий верх, широкий низ с кремовой тесьмой и бахромой. Сверху из латунного "
    "патрона вместо лампочки растёт розовая шея S-изгибом, голова — фламинго с изогнутым клювом и чёрным кончиком; "
    "из-под абажура — ноги-стойки торшера с гайками-коленями, ступни — круглые подставки с розовыми перепонками. "
    "Читается с одного взгляда: торшер на одной ноге, у которого вместо лампочки — фламинго.",
    "Силуэт: в покое стоит на одной ноге (вторая поджата коленом назад, подставка-ступня под абажуром) — подставка, "
    "стойка, абажур-трапеция, как у торшера, сверху шея S-изгибом и голова, повёрнутая вбок (клюв крючком виден и "
    "спереди); по бокам абажура — розовые крылья, чёрные маховые торчат назад за абажур; сзади из-под края свисает "
    "шнур с вилкой (сбоку, не по центру).",
    "Морда и эмоция: «важный фламинго» — маленькая голова, глаза по бокам (жёлтая радужка), веки прикрыты наполовину, "
    "клюв чуть задран.",
    "Ноги: двуногое по шаблону D78 — Thigh (розовый пух у абажура и латунная стойка) + Shin (гайка-колено и стойка) + "
    "Foot (круглая подставка торшера и розовая перепонка из трёх пальцев); колено сгибается назад, как у птицы; "
    "ноги ≈ 0.4 роста. В модели (покой rig.json и клипов) — на двух ногах (PROD_IDLE_LEGS): с поджатой ногой в "
    "покое генератор клипов бежал на одной ноге; на одной ноге — в гэге (лапа к цепочке).",
    "Бег: широкий шаг длинными стойками. run_a — контакт: правая нога вперёд, левая толкается сзади; абажур наклонён "
    "вперёд, шея вперёд, крылья отведены, шнур и цепочка отлетают назад; run_b — перенос: опорная под абажуром, "
    "маховая поджата вперёд-вверх, корпус выше.",
    "Гэг (такт тишины, поза gag; движутся FootR/ShinR/ThighR, Chain, Head, Jaw, Lids, крылья): «щёлк» — поджатой лапой "
    "фламинго дёргает цепочку выключателя вниз, абажур загорается снизу (светлый круг под краем и лучи вниз — объект "
    "Light, эффект игры, в модель не идёт), голова поворачивается к камере, глаза широко открыты, клюв приоткрыт — "
    "«о!», крылья приподняты.",
    "Круг 2 (горизонтальный абажур): изнанка тёмно-розовая, белый ярус крыла — тёмно-розовый, чёрные маховые за "
    "абажуром, цепочка крупнее, голова на 10 % крупнее. Круг 3 (D91): абажур вертикально, как у торшера — спереди "
    "трапеция, а не круг проёма с шеей из центра («леденец»); шея выходит сверху из узкого края, ноги — из-под "
    "широкого, свет гэга — вниз из-под края; рамок-колец нет (сплошные диски).",
    "Вид глазами (pov = run_a): EyeCam между глаз впереди кончика клюва — своего тела в кадре нет (D79). POV_PITCH 9°, "
    "POV_LENS 14 мм (камера игры).",
    "Частей (суставов) в будущей модели: Body, Neck ← Body, Head ← Neck, Jaw ← Head, Lids ← Head, Chain ← Body, "
    "Tail ← Body, WingL/R ← Body + ноги 2 × 3 (Thigh ← Body, Shin ← Thigh, Foot ← Shin) = 15 (в пределе 10–25). "
    "Бахрома, тесьма, складки, изнанка и патрон — часть Body; Light — эффект гэга.",
    "Модерация и оригинальность: людей, черепов, оружия, надписей и логотипов нет; абажур без рисунка; цепочка висит "
    "сбоку (не по центру — не «галстук»), шнур с вилкой — сзади сбоку, не между ног.",
]
PALETTE = {
    "shade": "F6A3B8",  # розовая ткань абажура (кольца D39)
    "pleat": "E27896",  # складки абажура
    "trim": "FFF0D6",  # кремовая тесьма по краям
    "fringe": "D94F78",  # бахрома
    "lining": "B8607A",  # изнанка абажура (в тени: свет гэга отличается от покоя)
    "metal": "CDA34C",  # латунь: стойки-ноги, патрон (металлический отлив, ck.finish)
    "metalD": "8E6A30",  # тёмная латунь: гайки-колени, подставки, жёлудь цепочки
    "metalL": "E8D9A6",  # цепочка, штыри вилки
    "feather": "FF7A9E",  # перья: шея, голова, крылья, пух бёдер, перепонки (кольца D39)
    "featherL": "FFC4D3",  # светлые перья: лицо у клюва
    "featherD": "E0507A",  # веки, пальцы, верхний ярус крыла
    "tipD": "2A2329",  # чёрные концы крыльев и клюва
    "beak": "FFE7E2",  # светлый клюв
    "mouth": "6B2A3A",  # внутри клюва
    "white": "FFFDF4",  # белки
    "iris": "FFD23F",  # жёлтая радужка фламинго
    "dark": "1E1A22",  # зрачки
    "glint": "FFFFFF",  # блики
    "cord": "7A5638",  # тканевый шнур
    "plug": "F1ECE0",  # старая белая вилка
    "neonLight": "FFE38A",  # свет гэга (эффект, не модель)
}
RINGS = {"shade", "feather"}  # кольца D39 — на абажуре и перьях

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
BODY_C = Vector((0.0, 0.0, 2.2))  # точка наклона корпуса (середина абажура)
ZB, RB = 1.62, 0.8  # низ абажура (широкий край) и его радиус
ZT, RT = 2.82, 0.42  # верх (узкий край)
SY = 1.1  # абажур чуть длиннее вперёд-назад, чем в ширину (овальный)
NSEG = 16  # граней абажура


def _r(z):
    """Радиус абажура (по x) на высоте z."""
    return RB + (z - ZB) / (ZT - ZB) * (RT - RB)


NECK_BASE = Vector((0.0, -0.04, ZT + 0.06))  # патрон наверху: шея качается вокруг него
# шея S-изгибом от патрона: вверх, назад-вверх, вперёд к голове
NECK_PTS = (Vector((0.0, 0.0, 0.0)), Vector((0.0, -0.08, 0.3)), Vector((0.0, 0.06, 0.62)), Vector((0.0, 0.02, 0.9)),
            Vector((0.0, -0.18, 1.1)))
NECK_R = (0.12, 0.11, 0.1, 0.095)
HEAD_J = NECK_BASE + NECK_PTS[-1]  # сустав головы (верх шеи)
HC = HEAD_J + Vector((0.0, -0.08, 0.07))  # центр головы
BR = HC.y - 0.16  # корень клюва
BEAK_BEND = 60.0  # излом клюва вниз°
JAW_HINGE = Vector((0.0, BR + 0.02, HC.z - 0.035))
ER = 0.065  # радиус глаза
EYE_YAW = 50.0  # глаза по бокам, повёрнуты вперёд на 40°
LID_MAX = 0.5

# Крыло на боку абажура: плечо спереди-вверху (x — наружу ×сторона), прилегает к скату (LEAN) и заворачивает назад
WING_PIVOT = (0.5, 0.02, 2.6)  # круг 3: крыло сдвинуто назад — спереди торчало «рукавами»
WING_LEAN = 17.0  # скат абажура
WING_WRAP = 16.0  # заворот назад по округлости
CHAIN_P = Vector((-0.36, -0.52, ZB + 0.06))  # верх цепочки под краем (справа у существа = слева для зрителя)
TAIL_P = Vector((0.26, 0.72, ZB + 0.08))  # шнур выходит из-под заднего края, сбоку
POV_PITCH = 9.0
POV_LENS = 14.0

# Ноги: бедро под абажуром; колено назад (птичья пятка)
HIP_X, HIP_Y, HIP_Z = 0.18, 0.04, 1.75
THIGH, SHIN = 0.88, 0.88
ANK = 0.13  # лодыжка над землёй, когда нога стоит
SOLE_PTS = [(-0.5, -0.13), (0.23, -0.13), (-0.31, -0.13)]  # (y, z) низа подставки и перепонки от лодыжки
TOE = (-0.48, -0.1)
TOE_YAW = 8.0  # носки врозь

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift — подъём корпуса, pitch — наклон (+ вперёд), yaw — поворот к камере°, neck — наклон шеи (+ вперёд),
# neck_yaw — поворот шеи°, head — (поворот°, кивок° + вниз), jaw — раскрытие клюва°, lid — веки (доля), look — взгляд,
# wings — отмах крыльев°, tail — мах шнура° (+ назад), chain — (мах цепочки° + назад, натяжение вниз), light — свет;
# legs — {сторона: (сдвиг лодыжки по y от бедра, высота лодыжки, угол стопы φ° + носок вверх)}
_TUCK = (0.12, 0.95, 150.0)  # поджатая нога: колено назад, подставка под абажуром
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "yaw": 0.0, "neck": 4.0, "neck_yaw": -10.0, "head": (-28.0, -10.0),
             "jaw": 0.0, "lid": 0.42, "look": (0.2, 0.0), "wings": 0.0, "tail": 0.0, "chain": (0.0, 0.0),
             "light": False, "legs": {"L": (0.0, ANK, 0.0), "R": _TUCK}},
    # контакт: правая нога вперёд, левая толкается сзади; абажур вперёд, шея вперёд, крылья отведены
    "run_a": {"lift": -0.04, "pitch": 12.0, "yaw": 0.0, "neck": 24.0, "neck_yaw": 0.0, "head": (0.0, -14.0),
              "jaw": 10.0, "lid": 0.2, "look": (0.0, 0.0), "wings": 25.0, "tail": 25.0, "chain": (15.0, 0.0),
              "light": False, "legs": {"R": (-0.55, ANK + 0.02, 15.0), "L": (0.5, 0.25, -35.0)}},
    # перенос: правая под телом, левая поджата вперёд-вверх; корпус выше
    "run_b": {"lift": 0.12, "pitch": 7.0, "yaw": 0.0, "neck": 14.0, "neck_yaw": 0.0, "head": (0.0, -8.0),
              "jaw": 4.0, "lid": 0.2, "look": (0.0, 0.0), "wings": 12.0, "tail": 12.0, "chain": (8.0, 0.0),
              "light": False, "legs": {"R": (0.04, ANK, 0.0), "L": (-0.2, 0.8, 25.0)}},
    # гэг «щёлк»: поджатая лапа дёргает цепочку, свет, голова к камере, глаза открыты, клюв «о!», крылья вверх
    "gag": {"lift": 0.0, "pitch": -3.0, "yaw": 18.0, "neck": -6.0, "neck_yaw": 0.0, "head": (-18.0, -4.0),
            "jaw": 22.0, "lid": 0.0, "look": (0.0, 0.0), "wings": 28.0, "tail": -10.0, "chain": (-8.0, 0.1),
            "light": True, "legs": {"L": (0.0, ANK, 0.0), "R": (-0.32, 1.0, 35.0)}},
}
POSES["pov"] = POSES["run_a"]
# Производство: покой модели (rest для rig.json и клипов clips_rig) — на двух ногах. С поджатой ногой в покое
# генератор клипов держал правое колено на 125–130° и бежал на одной ноге (недотяг IK); на одной ноге — концепт-покой
# и гэг (лапа поднимается к цепочке)
PROD_IDLE_LEGS = {"L": (-0.04, ANK, 0.0), "R": (0.05, ANK, 0.0)}
if _PROD:
    POSES["idle"] = dict(POSES["idle"], legs=PROD_IDLE_LEGS)


# ── Деталь-объект: краски берутся из PALETTE по мере надобности ───────────────────────────────────────────────


class _Part(S.Art):
    """Одна будущая часть Motor6D — свой меш; цвет ключа красится при первой детали этого цвета."""

    def _add(self, bm, key, planes, matrix):
        if key not in self.colors:
            self.paint(key, PALETTE[key], rings=key in RINGS)
        super()._add(bm, key, planes, matrix)


def _part(name, transform):
    a = _Part(f"{ID}_{name}", ring_z0=BODY_C.z)
    a.ring = C.RING_V2
    a.transform = transform
    return a


def _collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def _rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def _clip_above(pts, z0):
    """Выпуклый многоугольник (x, z), обрезанный снизу прямой z = z0 (остаётся часть выше)."""
    out = []
    for i, pt in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        if pt[1] >= z0:
            out.append(pt)
        if (pt[1] >= z0) != (q[1] >= z0):
            t = (z0 - pt[1]) / (q[1] - pt[1])
            out.append((pt[0] + t * (q[0] - pt[0]), z0))
    return out


def _rim_pt(r, ang, z):
    """Точка овального края абажура радиуса r (по x; по y — × SY) на высоте z."""
    return Vector((r * math.cos(ang), SY * r * math.sin(ang), z))


def _cone(a, key, z0, r0, z1, r1, n=NSEG):
    """Усечённый овальный конус по вертикали: грань спереди плоская, как у ck.ngon."""
    bm = bmesh.new()
    angs = [math.pi / n + 2 * math.pi * i / n for i in range(n)]
    lo = [bm.verts.new(_rim_pt(r0, t, z0)) for t in angs]
    hi = [bm.verts.new(_rim_pt(r1, t, z1)) for t in angs]
    bm.faces.new(lo)
    bm.faces.new(hi)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    planes = S._convex_planes(bm)
    a._add(bm, key, planes, None)


# ── Абажур-тело ───────────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    # абажур-трапеция; снизу — изнанка в тени (сплошной диск, не рамка: §11 п.8)
    _cone(a, "shade", ZB, RB, ZT, RT)
    C.disc(a, "lining", 0.0, 0.0, RB - 0.06, ZB - 0.035, ZB - 0.005, n=NSEG, bevel=0, sy=SY)
    # складки — рёбра по образующим
    for i in range(NSEG):
        t = math.pi / NSEG + 2 * math.pi * i / NSEG
        C.bar(a, "pleat", _rim_pt(_r(ZB + 0.1) + 0.012, t, ZB + 0.1), _rim_pt(RT + 0.012, t, ZT - 0.06), 0.05, 0.05,
              bevel=0)
    # тесьма по краям — сплошные овальные ленты чуть шире абажура
    C.disc(a, "trim", 0.0, 0.0, RB + 0.035, ZB - 0.02, ZB + 0.08, n=NSEG, bevel=0, sy=SY)
    C.disc(a, "trim", 0.0, 0.0, RT + 0.035, ZT - 0.07, ZT + 0.01, n=NSEG, bevel=0, sy=SY)
    # бахрома по всему нижнему краю
    for k in range(18):
        t = 2 * math.pi * (k + 0.5) / 18
        p = _rim_pt(RB + 0.025, t, ZB)
        a.box("fringe", p.x - 0.035, p.x + 0.035, p.y - 0.035, p.y + 0.035, p.z - 0.24, p.z + 0.02, bevel=0)
    # патрон наверху — из него растёт шея
    C.disc(a, "metalD", 0.0, NECK_BASE.y, 0.2, ZT - 0.02, ZT + 0.05, n=10, bevel=0)
    C.disc(a, "metal", 0.0, NECK_BASE.y, 0.155, ZT + 0.04, ZT + 0.2, n=10)


def _neck(a):
    """Шея S-изгибом от патрона: розовая труба из восьмигранных отрезков."""
    pts = [NECK_BASE + p for p in NECK_PTS]
    C.tube(a, "feather", pts, list(NECK_R), n=8)


def _eye_m(s):
    c = Vector((s * 0.142, HC.y - 0.07, HC.z + 0.035))
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(s * EYE_YAW), 4, "Z")


def _head(a, look):
    """Голова фламинго: маленькая, вытянутая вперёд; светлое лицо у клюва; клюв — прямой корень и излом вниз с чёрным
    кончиком (верхняя половина корня — Head, нижняя — Jaw); глаза по бокам с жёлтой радужкой."""
    C.blob(a, "feather", HC, 0.155, 0.2, 0.155, n=4)
    C.disc(a, "featherL", 0.0, HC.z - 0.01, 0.1, HC.y - 0.21, HC.y - 0.12, n=8, axis="y", bevel=0)
    a.frustum("beak", (-0.075, 0.075, HC.z - 0.03, HC.z + 0.07), (-0.062, 0.062, HC.z - 0.03, HC.z + 0.05),
              BR, BR - 0.2, axis="y", bevel=0)
    m2 = Matrix.Translation((0.0, BR - 0.19, HC.z)) @ _rx(BEAK_BEND)
    a.frustum("beak", (-0.066, 0.066, -0.07, 0.06), (-0.055, 0.055, -0.055, 0.045), 0.0, -0.17, axis="y", bevel=0,
              matrix=m2)
    a.frustum("tipD", (-0.055, 0.055, -0.055, 0.045), (-0.018, 0.018, -0.03, 0.0), -0.17, -0.32, axis="y", bevel=0,
              matrix=m2)
    for s in (1, -1):
        m = _eye_m(s)
        lx, lz = look[0] * 0.018 * s, look[1] * 0.018
        C.disc(a, "white", 0.0, 0.0, ER, -0.02, 0.02, n=10, axis="y", bevel=0, matrix=m)
        C.disc(a, "iris", lx, lz, ER * 0.68, -0.034, -0.015, n=10, axis="y", bevel=0, matrix=m)
        C.disc(a, "dark", lx, lz, ER * 0.36, -0.044, -0.03, n=8, axis="y", bevel=0, matrix=m)
        a.box("glint", lx - 0.03, lx - 0.012, -0.05, -0.04, lz + 0.008, lz + 0.026, bevel=0, matrix=m)


def _jaw(a):
    """Подклювье (часть Jaw): нижняя половина корня клюва; рот на верхней грани — виден, когда клюв раскрыт."""
    a.frustum("beak", (-0.072, 0.072, HC.z - 0.1, HC.z - 0.035), (-0.055, 0.055, HC.z - 0.08, HC.z - 0.035),
              BR, BR - 0.19, axis="y", bevel=0)
    a.box("mouth", -0.05, 0.05, BR - 0.16, BR - 0.01, HC.z - 0.04, HC.z - 0.031, bevel=0)


def _lids(a, lid):
    """Веки (часть Lids): верхний сегмент по контуру глаза; lid = 0 — тонкая дуга по краю."""
    for s in (1, -1):
        r = ER + 0.012
        z0 = min(r - 2 * r * lid, r * math.cos(math.pi / 10) - 0.02)
        a.prism("featherD", _clip_above(C.ngon(0.0, 0.0, r, 10), z0), -0.06, 0.004, axis="y", bevel=0,
                matrix=_eye_m(s))


def _wing_m(s):
    """Оси крыла: прилегает к скату абажура (наклон вокруг y) и заворачивает назад по округлости (вокруг z)."""
    piv = Vector((s * WING_PIVOT[0], WING_PIVOT[1], WING_PIVOT[2]))
    return (Matrix.Translation(piv) @ Matrix.Rotation(math.radians(s * WING_WRAP), 4, "Z")
            @ Matrix.Rotation(math.radians(-s * WING_LEAN), 4, "Y") @ Matrix.Translation(-piv))


def _wing(a, s):
    """Сложенное крыло на боку абажура: розовый ярус, тёмно-розовый верхний ярус и чёрные маховые назад за абажур."""
    m = _wing_m(s)
    x0p, y0, z0 = WING_PIVOT
    base = [(0.06, 0.0), (0.06, 0.3), (-0.04, 0.62), (-0.24, 0.82), (-0.5, 0.72), (-0.6, 0.35), (-0.5, 0.0),
            (-0.2, -0.12)]
    for key, sc, xa, xb in (("feather", 1.0, -0.02, 0.08), ("featherD", 0.6, 0.06, 0.13)):
        pts = [(z0 - 0.2 + (z + 0.2) * sc, y0 + 0.3 + (y - 0.3) * sc) for z, y in base]
        x0, x1 = sorted((s * (x0p + xa), s * (x0p + xb)))
        a.prism(key, pts, x0, x1, axis="x", matrix=m)
    # чёрные маховые — двумя ступенями назад за абажур
    for tip, xa, xb in (([(-0.16, 0.55), (-0.22, 1.05), (-0.34, 1.1), (-0.46, 0.62)], 0.02, 0.09),
                        ([(-0.24, 0.95), (-0.28, 1.28), (-0.36, 1.3), (-0.42, 0.98)], 0.0, 0.06)):
        x0, x1 = sorted((s * (x0p + xa), s * (x0p + xb)))
        a.prism("tipD", [(z0 + z, y0 + y) for z, y in tip], x0, x1, axis="x", matrix=m, bevel=0)


def _chain(a):
    """Цепочка выключателя (часть Chain): шарики и латунный жёлудь на конце."""
    x, y, z = CHAIN_P
    for k in range(5):
        zc = z - 0.04 - 0.075 * k
        a.prism("metalL", S.octagon(x - 0.034, x + 0.034, y - 0.034, y + 0.034, 0.011), zc - 0.03, zc + 0.03,
                bevel=0)
    zb = z - 0.04 - 0.075 * 5
    a.prism("metalD", S.octagon(x - 0.08, x + 0.08, y - 0.08, y + 0.08, 0.026), zb - 0.08, zb + 0.03, bevel=0)
    a.frustum("metalD", (x - 0.08, x + 0.08, y - 0.08, y + 0.08), (x - 0.015, x + 0.015, y - 0.015, y + 0.015),
              zb - 0.08, zb - 0.2, bevel=0)


def _tail(a):
    """Шнур с вилкой (часть Tail): из-под заднего края назад-вниз, вилка висит штырями вниз."""
    p = TAIL_P
    pts = [p + Vector(d) for d in ((0.0, 0.0, 0.06), (0.05, 0.22, -0.18), (0.1, 0.32, -0.5), (0.12, 0.28, -0.78))]
    C.tube(a, "cord", pts, 0.035, n=6)
    e = pts[-1]
    a.box("plug", e.x - 0.08, e.x + 0.08, e.y - 0.055, e.y + 0.055, e.z - 0.2, e.z + 0.02, bevel=0.01)
    for dx in (-0.035, 0.035):
        a.box("metalL", e.x + dx - 0.012, e.x + dx + 0.012, e.y - 0.025, e.y + 0.025, e.z - 0.3, e.z - 0.19, bevel=0)


def _light(a):
    """Свет гэга (объект Light, эффект игры — в модель не идёт): светящийся круг под абажуром и лучи вниз."""
    C.disc(a, "neonLight", 0.0, 0.0, RB - 0.07, ZB - 0.05, ZB - 0.038, n=NSEG, bevel=0, sy=SY)
    for k in range(7):
        t = math.radians(200.0 + 23.0 * k)
        p0 = _rim_pt(RB + 0.1, t, ZB - 0.3)
        p1 = p0 + Vector((0.22 * math.cos(t), 0.22 * SY * math.sin(t), -0.4))
        C.bar(a, "neonLight", p0, p1, 0.05, 0.05, bevel=0)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, l1, l2, pole_y):
    """Двухзвенная IK в плоскости y–z: колено к pole_y (+1 — назад). Недостижимую лодыжку подтягивает."""
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    pole = Vector((0.0, pole_y, 0.0))
    pole = (pole - dn * pole.dot(dn)).normalized()
    return hip + dn * a + pole * h, ankle


def _seg(p0, p1):
    """Оси сегмента: начало в p0, сегмент по −z локальных осей к p1 (ноги — в плоскости y–z)."""
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def _thigh(a, length):
    """Бедро: розовый пух у абажура, ниже — латунная стойка торшера."""
    a.prism("feather", S.octagon(-0.13, 0.13, -0.13, 0.13, 0.045), -0.24, 0.06)
    a.prism("metal", S.octagon(-0.05, 0.05, -0.05, 0.05, 0.018), -length + 0.05, -0.2)


def _shin(a, length):
    """Голень: гайка-колено (шишковатое колено фламинго) и стойка до лодыжки."""
    a.prism("metalD", S.octagon(-0.095, 0.095, -0.095, 0.095, 0.035), -0.11, 0.11, bevel=0)
    a.prism("metal", S.octagon(-0.045, 0.045, -0.045, 0.045, 0.016), -length + 0.03, -0.09)


def _foot(a):
    """Ступня: сустав, круглая подставка торшера в два яруса и розовая перепонка из трёх пальцев; низ — z = −0.13."""
    a.prism("metalD", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.026), -0.07, 0.06, bevel=0)
    C.disc(a, "metalD", 0.0, -0.04, 0.27, -0.13, -0.075, n=10, bevel=0)
    C.disc(a, "metal", 0.0, -0.04, 0.17, -0.08, -0.035, n=10, bevel=0)
    a.prism("feather", [(-0.07, -0.16), (0.07, -0.16), (0.23, -0.44), (0.0, -0.51), (-0.23, -0.44)], -0.125, -0.09,
            bevel=0)
    for dx in (-0.21, 0.0, 0.21):
        C.bar(a, "featherD", (dx * 0.25, -0.2, -0.085), (dx, -0.47, -0.088), 0.05, 0.035, bevel=0)


# ── Сборка ────────────────────────────────────────────────────────────────────────────────────────────────────


def _foot_m(s, phi):
    return Matrix.Rotation(math.radians(s * TOE_YAW), 4, "Z") @ _rx(-phi)


def _rig(p):
    """Матрицы позы: корпус mb, ноги, приземление g, шея mn, голова mh."""
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "Z", p["yaw"]) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((s * HIP_X, hip.y + dy, az)), THIGH, SHIN, 1.0)
        chains[side] = (s, hip, knee, ankle, phi)
    ground = min((ankle + _foot_m(s, phi) @ Vector((0.0, y, z))).z
                 for s, _, _, ankle, phi in chains.values() for y, z in SOLE_PTS)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    mn = mb @ C.tilt(NECK_BASE, "Z", p["neck_yaw"]) @ C.tilt(NECK_BASE, "X", p["neck"])
    yaw, nod = p["head"]
    mh = mn @ C.tilt(HEAD_J, "Z", yaw) @ C.tilt(HEAD_J, "X", nod)
    return mb, chains, g, mn, mh


def _face_at():
    """Центр кадра «Морда» (run.py, FACE_AT) в позе idle: между глазами и корнем клюва."""
    _, _, g, _, mh = _rig(POSES["idle"])
    return tuple(g @ mh @ Vector((0.0, HC.y - 0.12, HC.z - 0.05)))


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
    if p["lid"] > LID_MAX + 1e-6:
        raise ValueError(f"{ID}: веко {p['lid']} в позе {pose!r} больше {LID_MAX:.2f}")
    col = _collection()
    mb, chains, g, mn, mh = _rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    add("Neck", g @ mn, _neck)
    add("Head", g @ mh, _head, p["look"])
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    add("Lids", g @ mh, _lids, p["lid"])
    swing, drop = p["chain"]
    add("Chain", g @ mb @ Matrix.Translation((0.0, 0.0, -drop)) @ C.tilt(CHAIN_P, "X", swing), _chain)
    add("Tail", g @ mb @ C.tilt(TAIL_P, "X", p["tail"]), _tail)
    for side, s in (("L", 1), ("R", -1)):
        pivot = (s * WING_PIVOT[0], WING_PIVOT[1], WING_PIVOT[2])
        add("Wing" + side, g @ mb @ C.tilt(pivot, "Y", -s * p["wings"]), _wing, s)

    joints = []
    for side, (s, hip, knee, ankle, phi) in chains.items():
        fm = _foot_m(s, phi)
        add("Thigh" + side, g @ _seg(hip, knee), _thigh, THIGH)
        add("Shin" + side, g @ _seg(knee, ankle), _shin, SHIN)
        add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                   (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]
    parts = len(arts)
    if p["light"]:
        add("Light", g @ mb, _light)  # эффект гэга — не часть модели, в счёт не идёт

    objects = [C.finish(a, col) for a in arts]
    tris = sum(a.stats["tris"] for a in arts[:parts])
    eye = tuple(g @ mh @ Vector((0.0, BR - 0.5, HC.z + 0.035)))  # EyeCam между глаз, впереди кончика клюва
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": parts}}


FACE_AT = _face_at()


# ── Производство (pilot_prod/build.py берёт таблицу из модуля; формат — SPECS там же) ─────────────────────────
PROD_SPEC = {
    "eye_part": "Head",
    # голова в покое повёрнута вбок: клюв раскрывается и голова кивает вокруг своей оси x (как у Вилки-цапли);
    # крылья поднимаются вбок вокруг оси вперёд-назад (как у Стиралки-совы)
    "hinge": {"Head": "x", "Jaw": "x", "WingL": (0.0, 1.0, 0.0), "WingR": (0.0, 1.0, 0.0)},
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Neck": ("Body", "sway", ("local", lambda m: m.NECK_BASE), "neck"),  # шея из патрона наверху абажура
        "Head": ("Neck", "head", ("local", lambda m: m.HEAD_J), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # подклювье
        "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 0.5, 0.7)), None),  # веки обоих глаз
        "Chain": ("Body", "sway", ("local", lambda m: m.CHAIN_P), None),  # цепочка выключателя (гэг: дёрнуть)
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_P), "tail"),  # шнур с вилкой
        "WingL": ("Body", "wing", ("local", lambda m: m.WING_PIVOT), None),
        "WingR": ("Body", "wing", ("local", lambda m: (-m.WING_PIVOT[0], *m.WING_PIVOT[1:])), None),
    },
}
