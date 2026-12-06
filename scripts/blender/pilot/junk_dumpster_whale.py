"""Концепт Э3, зона 1 «Свалка», пачка 5 (D78, D92): «Мусорный кит-контейнер» (JunkDumpsterWhale, Legendary).

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Legendary зоны 1): огромный добрый кит, у которого тело — синий мусорный
контейнер. Крышка контейнера — верх головы и верхняя челюсть: на ней два глаза-бугра, под ней — широкая улыбка; скат
передней стенки снизу — китовое горло со светлыми продольными складками. По бокам — плавники и хромированные ручки
контейнера, на спине за крышкой — дыхало: хромированная труба с хромовым колпаком-грибком. Признак Legendary (D93, «два
металла»): золотая кромка крышки — главная деталь, хром — отделка (ручки, петли, труба и колпак дыхала). Сзади из контейнера растёт
китовый хвост, поднятый вверх, лопасти видны спереди над головой. Стоит на четырёх ногах-бочках с коленями, на пятке
каждой бочки — колёсико контейнера.
Гэг «Фонтан» (такт тишины, поза gag): кит задирает нос, распахивает крышку-пасть в счастливой улыбке (внутри розовое
нёбо, язык и чистый мультяшный хлам: банка и бумажный комок), жмурится, разводит плавники, хвост взлетает вверх, а
колпак дыхала подпрыгивает на пружине — из дыхала бьёт фонтан мусора (D93: бумажки, банки, конфетти; эффект игры —
поле Bits жеста, в модели его нет; на листе гэга — часть-эффект Junk).

Ноги — шаблон D78 четвероногого: передние Upper + Lower + Paw (сгиб вперёд), задние Thigh + Shin + Foot (сгиб назад);
колени опорных ног — двухзвенная IK от бедра к лодыжке, маховых — углами (как у Кресла-бегемота).
Части — отдельные объекты (будущие Motor6D): Body, Lid, Lids, FinL, FinR, Tail1, Tail2, Cap + 12 частей ног = 20.
Масштаб K = 1.0. Не финальная модель: без запекания и экспорта, в игру не идёт. Договор модуля — scripts/blender/pilot/
run.py. Зависит от Blender (bpy, mathutils) и scripts/blender/concepts510/ck.py (детали D39 поверх art_style.py).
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

# Фаски в концепте — только на крупных деталях (как у Кресла-бегемота): счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkDumpsterWhale"
NAME_RU = "Мусорный кит-контейнер"
RARITY = "Legendary"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — огромный добрый кит, у которого тело — синий мусорный контейнер: крышка — верх головы и "
    "верхняя челюсть (на ней глаза-бугры), передняя стенка — улыбка, скат стенки снизу — китовое горло со светлыми "
    "складками, сзади — поднятый китовый хвост, на спине — дыхало. Стоит на четырёх ногах-бочках. Читается с одного "
    "взгляда: контейнер на бочках, из которого вырос кит.",
    "Силуэт: сбоку — длинный короб со скошенным низом спереди и крышкой под уклоном, сзади вверх — хвост с лопастями, "
    "посередине спины — хромовый грибок дыхала, по краю крышки — золотая кромка; спереди — широкий короб с двумя глазами на крышке, над ним лопасти "
    "хвоста (силуэт кита спереди), по бокам — плавники; сзади — короб, хвост по центру, лопасти «V».",
    "Морда и эмоция: добрый великан — крупные глаза с белком на синих буграх крышки, веки чуть опущены (часть Lids), "
    "широкая улыбка дугой на передней стенке под крышкой продолжается по бортам назад — длинная китовая улыбка; "
    "зубов нет. Круг 2: брюхо — светлый пояс по бортам с продольными складками (двухцветный кит; v1 светлая панель "
    "горла с полосками под улыбкой читалась маской), корпус ниже и длиннее, бугры глаз в цвет тела (v1 тёмные веки "
    "читались хмурыми бровями), плавники крупнее, хвост толще.",
    "Хлам: контейнер — рёбра жёсткости по бокам, хромированные ручки-штанги над плавниками, петли крышки, "
    "колёсико контейнера на пятке каждой ноги-бочки; в пасти (видно в гэге) — язык, банка и бумажный комок, всё "
    "чистое и мультяшное. Надписей, значков переработки и марок нет.",
    "Legendary — заметно богаче Epic: самый крупный монстр Свалки (≈ 3.6 стада, площадка 3.5 × 3.5), признак Legendary D93 «два металла» — "
    "главная деталь золотая: кромка крышки (козырёк над улыбкой, борта, задний край — видна спереди, сбоку и "
    "сзади), отделка хромом: ручки, петли, труба и колпак дыхала. Подвижные крышка-пасть, плавники, хвост из двух "
    "частей и колпак на пружине. Свечения, неона и ауры нет.",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF*, задние ThighB* + ShinB* + FootB*; "
    "бедро — оранжевая бочка с обручами, колено — тёмная ступица, голень — бочка поменьше, лапа — днище бочки с "
    "ободом и колёсиком на пятке. Ноги ≈ 0.27 роста без хвоста.",
    "Бег: тяжёлая рысь по диагоналям (FR+BL, затем FL+BR). run_a — контакт: корпус ниже, клюёт носом, крышка чуть "
    "приоткрыта, хвост отстаёт вниз; run_b — перенос: корпус выше, плавники вверх, хвост взмахивает, колпак "
    "подпрыгивает.",
    "Гэг (такт тишины перед раскрытием, поза gag): «Фонтан» — кит задирает нос, распахивает крышку-пасть в "
    "улыбке (≈ 30°: розовое нёбо, язык, банка, бумажный комок), жмурится, плавники вверх, хвост взлетает, колпак "
    "дыхала подпрыгивает на пружине — из дыхала фонтан мусора (D93): белые и кремовые бумажки, красные банки, "
    "конфетти, комок бумаги. Фонтан (часть-эффект Junk на листе, в игре — поле Bits) и звук «пфф» — эффекты игры. Рост в гэге ≈ 4.3 вместе с облаком мусора; плавники в гэге выходят за площадку (ширина 4.06) — жест только в сцене поимки, как стрела Крана (D91).",
    "Вид глазами (pov = run_a): камера EyeCam перед мордой на высоте глаз; тело в кадр не попадает (D79). "
    "Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Частей (суставов) в будущей модели: Body, Lid, Lids, FinL, FinR, Tail1, Tail2, Cap + ноги 4 × 3 = 20 "
    "(в пределе 10–25). Lid ← Body (петля LID_HINGE, ось x), Lids ← Lid (веки на глазах крышки), FinL/FinR ← Body "
    "(FIN_PIV, взмах), Tail1 ← Body (TAIL_PIV), Tail2 ← Tail1 (TAIL_MID, лопасти), Cap ← Body (колпак дыхала, "
    "подъём по z на пружине). Ноги: Upper/Thigh ← Body, Lower/Shin ← Upper/Thigh, Paw/Foot ← Lower/Shin.",
    "Модерация и оригинальность: людей, черепов и костей, оружия, надписей, логотипов и значков переработки нет; "
    "зубов нет. Глаза — бугры на крышке снаружи, никто не выглядывает из-под крышки (не «житель мусорного бака»). "
    "Кит не похож на известных мультяшных китов: тело — контейнер на бочках, без зубов и одежды.",
]
PALETTE = {
    "paint": "3C7CC8",  # синий контейнер-кит: корпус, хвост, плавники (кольца D39)
    "paintD": "2B5C9C",  # рёбра жёсткости, верхний пояс бортов, низ корпуса
    "belly": "C6DCEE",  # китовое горло на скате передней стенки
    "pleat": "86AACB",  # складки горла
    "lid": "26344F",  # пластиковая крышка — верх головы (кольца D39)
    "lidL": "3A4C6E",  # купол крышки
    "mouth": "3A1E2E",  # улыбка
    "mouthIn": "C8506A",  # нёбо, дно пасти
    "tongue": "FF9AAE",  # язык
    "barrel": "E07B2E",  # бочки ног (кольца D39)
    "barrelD": "9E4A1A",  # обручи, ступицы колен
    "barrelL": "F4A860",  # обод днища
    "chrome": "AEB9C9",  # ручки, петли, труба дыхала, пружина колпака, вилки колёсиков
    "chromeD": "667286",  # кронштейны
    "gold": "F2C230",  # признак Legendary (D93): золотая кромка крышки — главная деталь
    "wheel": "2A2A30",  # колёсики
    "can": "D8352A",  # банка в пасти (без надписей)
    "canT": "C3CBD6",  # крышка банки
    "paper": "FFF6E4",  # бумажный комок, бумажки фонтана
    "paperC": "F1E3C2",  # кремовые бумажки фонтана
    "confP": "FF5FA2",  # конфетти фонтана (эффект, не модель)
    "confC": "4FD1E8",
    "confG": "8BE04E",
    "confV": "A66BFF",
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки, ресницы
    "glint": "FFFFFF",  # блики
}
RINGS = {"paint", "lid", "barrel"}  # кольца D39 — на краске, крышке и бочках

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
ZB = 0.95  # низ контейнера в покое
HW = 1.0  # полуширина корпуса
Y_FB, Y_FT, Y_BACK = -1.3, -1.72, 1.08  # низ скоса горла, передняя стенка, задняя стенка
Z_CHIN = ZB + 0.6  # верх скоса горла (дальше передняя стенка вертикальна)
TOP_F, TOP_B = ZB + 1.1, ZB + 1.36  # верх бортов спереди и сзади (крышка под уклоном к морде)
CAV = 0.3  # глубина пасти под крышкой
Y_CAV1 = 0.4  # задний край пасти (дальше — сплошной задний блок с дыхалом)
WALL = 0.14  # толщина передней стенки и бортов
LID_HINGE = Vector((0.0, 0.52, 0.0))  # z — по уклону (см. ниже)
BODY_C = Vector((0.0, 0.0, ZB + 0.7))  # точка наклона корпуса
FIN_PIV = (0.95, -0.7, ZB + 0.36)  # корень плавника (левый, +x)
FIN_DROOP = 44.0  # плавник в покое опущен
TAIL_PIV = Vector((0.0, 0.95, ZB + 0.8))
TAIL_MID = Vector((0.0, 1.38, ZB + 1.62))
TAIL_TOP = Vector((0.0, 1.42, ZB + 2.24))
FLUKE_TILT = 24.0  # лопасти откинуты назад от вертикали: спереди и сзади — полный «V», сбоку — косая лопасть
CAP_Y = 0.78  # дыхало на спине за крышкой
EYE_X, EYE_Y, EYE_R = 0.66, -1.42, 0.23


def top(y):
    """Верх бортов (и низ крышки) на глубине y: уклон от морды (TOP_F) к хвосту (TOP_B)."""
    return TOP_F + (y - Y_FT) * (TOP_B - TOP_F) / (Y_BACK - Y_FT)


LID_HINGE.z = top(LID_HINGE.y) + 0.08
EYE_Z = top(EYE_Y) + 0.38
EYE_CAM = (0.0, -2.05, EYE_Z)  # перед мордой на высоте глаз
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.68, -0.85, 0.5, 0.46, True),
    "FR": (-0.68, -0.85, 0.5, 0.46, True),
    "BL": (0.68, 0.62, 0.52, 0.46, False),
    "BR": (-0.68, 0.62, 0.52, 0.46, False),
}
HIP_Z = ZB + 0.12
SPLAY = 6.0
FOOT_YAW = 6.0
FOOT_SOLE = [(0.3, -0.17), (-0.3, -0.17), (0.0, -0.17)]  # (y, z) нижних точек лапы от лодыжки
TOE = (-0.32, -0.12)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), lid (° крышки, − открыта), lidf (доля века), look, fins (° взмаха вверх), tail1, tail2
# (° вверх), cap (подъём колпака), legs — ("ik", y лодыжки, φ [, z]) / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "lid": 0.0, "lidf": 0.14, "look": (0.0, 0.05), "fins": 0.0, "tail1": 0.0,
        "tail2": 0.0, "cap": 0.0,
        "legs": {"FL": ("ik", -0.88, 0.0), "FR": ("ik", -0.88, 0.0), "BL": ("ik", 0.66, 0.0),
                 "BR": ("ik", 0.66, 0.0)},
    },
    "run_a": {
        "lift": -0.06, "pitch": 3.0, "lid": -6.0, "lidf": 0.12, "look": (0.0, -0.1), "fins": -12.0, "tail1": -6.0,
        "tail2": -10.0, "cap": 0.03,
        "legs": {"FR": ("ik", -1.22, 12.0), "BL": ("ik", 0.34, 6.0), "FL": ("ik", -0.56, -24.0, 0.4),
                 "BR": ("ik", 0.95, -26.0, 0.32)},
    },
    "run_b": {
        "lift": 0.06, "pitch": -2.0, "lid": -10.0, "lidf": 0.12, "look": (0.0, -0.1), "fins": 22.0, "tail1": 6.0,
        "tail2": 12.0, "cap": 0.1,
        "legs": {"FR": ("ik", -0.88, 0.0), "BL": ("ik", 0.66, 0.0), "FL": ("fk", 42.0, -62.0, -20.0),
                 "BR": ("fk", -34.0, 58.0, 15.0)},
    },
    # гэг «Фонтан»: нос вверх, крышка-пасть распахнута, глаза зажмурены, плавники вверх, хвост вверх, колпак прыгает
    "gag": {
        "lift": -0.02, "pitch": -7.0, "lid": -30.0, "lidf": 1.0, "look": (0.0, 0.0), "fins": 40.0, "tail1": 12.0,
        "tail2": 20.0, "cap": 0.5, "junk": True,
        "legs": {"FL": ("ik", -0.88, 0.0), "FR": ("ik", -0.88, 0.0), "BL": ("ik", 0.7, 0.0),
                 "BR": ("ik", 0.7, 0.0)},
    },
}
POSES["pov"] = POSES["run_a"]

# Таблица производства для scripts/blender/pilot_prod/build.py (формат SPECS): (родитель, роль, точка вращения, предел).
# Шарниры — точки модуля («local», через Art.transform детали в покое). Крышка с глазами — верхняя челюсть на петле
# (как у Кастрюли-жабы): роль lid, только открывается, предел шеи D78 ±30° (в гэге −30°). Колпак дыхала Cap —
# роль lid из clips_rig.POP: подпрыгивает. Junk (фонтан мусора) есть только в позе gag — в модель не попадает.
PROD_SPEC = {
    "eye_part": "Body",  # крышка-голова распахивается на 30° — камера глаз на ней дёргалась бы (как у Кастрюли-жабы)
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.BODY_C)), "spine"),
        "Lid": ("Body", "lid", ("local", lambda m: tuple(m.LID_HINGE)), "neck"),  # крышка-голова на петлях
        "Lids": ("Lid", "lid", ("bbox", 0.5, 1.0, 0.2), None),  # веки на глазах крышки
        "FinL": ("Body", "wing", ("local", lambda m: m.FIN_PIV), None),  # плавник: взмах вокруг оси y
        "FinR": ("Body", "wing", ("local", lambda m: (-m.FIN_PIV[0], *m.FIN_PIV[1:])), None),
        "Tail1": ("Body", "tail", ("local", lambda m: tuple(m.TAIL_PIV)), "tail"),
        "Tail2": ("Tail1", "tail", ("local", lambda m: tuple(m.TAIL_MID)), "tail"),  # с лопастями
        "Cap": ("Body", "lid", ("local", lambda m: (0.0, m.CAP_Y, m.top(m.CAP_Y) + 0.2)), None),  # колпак дыхала
    },
}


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


def _side(a, key, pts_yz, x0, x1, matrix=None):
    """Выпуклый профиль сбоку (точки (y, z)), вытянутый по x от x0 до x1."""
    a.prism(key, [(z, y) for y, z in pts_yz], x0, x1, axis="x", matrix=matrix)


def _axis_m(p0, p1):
    """Оси отрезка: начало в p0, локальная z — к p1."""
    d = Vector(p1) - Vector(p0)
    return Matrix.Translation(p0) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()


def _rod(a, key, p0, p1, r, a0=0.0, extra=0.0, n=8):
    """Восьмигранный стержень от p0 к p1 (a0 — сдвиг начала вдоль оси, extra — удлинение конца)."""
    m = _axis_m(p0, p1)
    a.prism(key, C.ngon(0.0, 0.0, r, n), a0, (Vector(p1) - Vector(p0)).length + extra, matrix=m)


# ── Кинематика ноги (как у Кресла-бегемота) ───────────────────────────────────────────────────────────────────


def _dir(theta):
    t = math.radians(theta)
    return Vector((0.0, -math.sin(t), -math.cos(t)))


def _theta(v):
    return math.degrees(math.atan2(-v.y, -v.z))


def _rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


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
        az = spec[3] if len(spec) > 3 else _sole_drop(phi)
        splay = SPLAY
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


def body_point(local, pose="idle"):
    mb, _, g = _rig(POSES[pose])
    return tuple(g @ mb @ Vector(local))


# ── Ноги: бочка-бедро, ступица-колено, бочка-голень, днище с колёсиком ────────────────────────────────────────


def _upper(a, length, hind):
    r = 0.28 if hind else 0.27
    a.prism("barrel", S.octagon(-r, r, -r, r, r * 0.38), -length + 0.06, 0.14)  # бочка (верх утоплен в корпус)
    for z in (-length * 0.3, -length * 0.72):  # обручи
        a.prism("barrelD", S.octagon(-r - 0.035, r + 0.035, -r - 0.035, r + 0.035, r * 0.4), z - 0.035, z + 0.035)
    C.disc(a, "barrelD", -length, 0.0, 0.2, -0.24, 0.24, n=8, axis="x")  # колено — ступица


def _lower(a, length):
    r = 0.235
    a.prism("barrel", S.octagon(-r, r, -r, r, r * 0.38), -length + 0.04, 0.06)
    z = -length * 0.5
    a.prism("barrelD", S.octagon(-r - 0.035, r + 0.035, -r - 0.035, r + 0.035, r * 0.4), z - 0.035, z + 0.035)


def _foot(a):
    """Днище бочки: сустав, обод, низ ярусом; сзади на пятке — колёсико контейнера в хромовой вилке."""
    C.disc(a, "barrelD", 0.0, 0.0, 0.13, -0.15, 0.15, n=8, axis="x")  # лодыжка
    a.prism("barrel", S.octagon(-0.25, 0.25, -0.27, 0.23, 0.1), -0.08, 0.04)
    a.prism("barrelL", S.octagon(-0.3, 0.3, -0.33, 0.29, 0.12), -0.17, -0.07)  # обод днища
    a.box("chrome", -0.05, 0.05, 0.22, 0.34, -0.1, 0.0, bevel=0)  # вилка колёсика
    C.disc(a, "wheel", -0.08, 0.36, 0.075, -0.045, 0.045, n=8, axis="x")  # колёсико (чуть над землёй)


# ── Корпус-контейнер ──────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    yf = Y_FT
    # нижний короб до дна пасти: скос горла спереди, задняя стенка вертикальна
    _side(a, "paint", [(Y_FB, ZB), (Y_BACK, ZB), (Y_BACK, top(Y_BACK) - CAV), (yf, top(yf) - CAV), (yf, Z_CHIN)],
          -HW, HW)
    # задний сплошной блок (дыхало) и передняя стенка до верха бортов
    _side(a, "paint", [(Y_CAV1, top(Y_CAV1) - CAV - 0.04), (Y_BACK - 0.02, top(Y_BACK) - CAV - 0.04),
                       (Y_BACK - 0.02, top(Y_BACK)), (Y_CAV1, top(Y_CAV1))], -HW + 0.02, HW - 0.02)
    _side(a, "paint", [(yf - 0.04, top(yf) - CAV - 0.04), (yf + WALL, top(yf + WALL) - CAV - 0.04),
                       (yf + WALL, top(yf + WALL)), (yf - 0.04, top(yf - 0.04))], -HW + 0.02, HW - 0.02)
    for s in (1, -1):
        # борт пасти — верхний пояс контейнера, выступает наружу на 0.05
        x0, x1 = sorted((s * (HW - WALL), s * (HW + 0.05)))
        _side(a, "paintD", [(yf - 0.03, top(yf) - CAV - 0.12), (Y_BACK + 0.03, top(Y_BACK) - CAV - 0.12),
                            (Y_BACK + 0.03, top(Y_BACK)), (yf - 0.03, top(yf))], x0, x1)
        # рёбра жёсткости
        for y in (-1.0, -0.05, 0.75):
            r0, r1 = sorted((s * (HW - 0.02), s * (HW + 0.11)))
            a.box("paintD", r0, r1, y - 0.07, y + 0.07, ZB + 0.4, top(y) - CAV - 0.12, bevel=0.01)
        # хромированная ручка-штанга на кронштейнах
        a.box("chrome", s * (HW + 0.2) - 0.05, s * (HW + 0.2) + 0.05, -0.55, 0.38, ZB + 0.54, ZB + 0.63, bevel=0.01)
        for y in (-0.45, 0.28):
            b0, b1 = sorted((s * (HW + 0.08), s * (HW + 0.17)))
            a.box("chromeD", b0, b1, y - 0.05, y + 0.05, ZB + 0.54, ZB + 0.62, bevel=0)
        # светлое китовое брюхо поясом по борту и продольные складки
        e0, e1 = sorted((s * (HW - 0.02), s * (HW + 0.04)))
        a.box("belly", e0, e1, Y_FB + 0.02, Y_BACK - 0.04, ZB + 0.06, ZB + 0.42, bevel=0)
        for z in (ZB + 0.18, ZB + 0.3):
            C.bar(a, "pleat", (s * (HW + 0.05), Y_FB + 0.12, z), (s * (HW + 0.05), Y_BACK - 0.3, z), 0.04, 0.04,
                  bevel=0)
        # улыбка продолжается по борту назад — длинная китовая улыбка
        side = [(Y_FT - 0.03, top(Y_FT) - 0.06), (-1.42, top(-1.42) - 0.2), (-1.12, top(-1.12) - 0.23),
                (-0.86, top(-0.86) - 0.1)]
        for (y0, z0), (y1, z1) in zip(side, side[1:]):
            C.bar(a, "mouth", (s * (HW + 0.065), y0, z0), (s * (HW + 0.065), y1, z1), 0.04, 0.075, bevel=0)
    # низ корпуса — тёмный пояс-полоз
    a.prism("paintD", S.octagon(-HW - 0.03, HW + 0.03, Y_FB + 0.04, Y_BACK + 0.03, 0.08), ZB - 0.07, ZB + 0.1)
    _throat(a)
    _mouth(a)
    _spout(a)


def _throat(a):
    """Скос передней стенки снизу — китовое горло: светлая панель и продольные складки."""
    p0, p1 = Vector((0.0, Y_FB, ZB)), Vector((0.0, Y_FT, Z_CHIN))
    d = p1 - p0
    n = Vector((0.0, -d.z, d.y)).normalized()  # наружу: вперёд и вниз
    if n.y > 0:
        n = -n

    def pt(t, off):
        q = p0 + d * t + n * off
        return (q.y, q.z)

    _side(a, "belly", [pt(0.0, -0.02), pt(0.94, -0.02), pt(0.94, 0.05), pt(0.0, 0.05)], -HW - 0.02, HW + 0.02)
    for t in (0.35, 0.7):
        q = p0 + d * t + n * 0.065
        C.bar(a, "pleat", (-HW + 0.16, q.y, q.z), (HW - 0.16, q.y, q.z), 0.05, 0.04, bevel=0)
    # улыбка дугой на передней стенке под крышкой
    yf = Y_FT - 0.09  # перед передней стенки (Y_FT − 0.04) − 0.05
    zt = top(Y_FT)
    pts = [(-1.0, zt - 0.06), (-0.66, zt - 0.2), (-0.25, zt - 0.27), (0.25, zt - 0.27), (0.66, zt - 0.2),
           (1.0, zt - 0.06)]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        C.bar(a, "mouth", (x0, yf, z0), (x1, yf, z1), 0.04, 0.075, bevel=0)


def _mouth(a):
    """Пасть под крышкой (видна в гэге): розовое дно, язык, банка и бумажный комок — чистый мультяшный хлам."""
    y0, y1 = Y_FT + WALL, Y_CAV1
    _side(a, "mouthIn", [(y0, top(y0) - CAV - 0.01), (y1, top(y1) - CAV - 0.01), (y1, top(y1) - CAV + 0.025),
                         (y0, top(y0) - CAV + 0.025)], -HW + WALL, HW - WALL)
    fl = top(-0.2) - CAV + 0.02
    C.blob(a, "tongue", (0.05, -0.25, fl), 0.46, 0.5, 0.13, n=3, z0=fl - 0.02)
    fl = top(-1.05) - CAV + 0.02
    C.disc(a, "can", fl + 0.11, -1.08, 0.11, 0.18, 0.5, n=8, axis="x")  # банка лёжа, поперёк
    C.disc(a, "canT", fl + 0.11, -1.08, 0.09, 0.49, 0.53, n=8, axis="x", bevel=0)
    C.blob(a, "paper", (-0.45, -0.95, fl + 0.13), 0.16, 0.15, 0.14, n=3)


def _spout(a):
    """Дыхало на спине: хромированная труба и петли крышки (колпак — отдельная часть Cap)."""
    zt = top(CAP_Y)
    C.disc(a, "chrome", 0.0, CAP_Y, 0.17, zt - 0.05, zt + 0.2, n=8)
    C.disc(a, "chromeD", 0.0, CAP_Y, 0.21, zt - 0.03, zt + 0.04, n=8)  # фланец
    for x in (-0.6, 0.6):  # петли крышки
        C.disc(a, "chrome", LID_HINGE.z, LID_HINGE.y, 0.07, x - 0.16, x + 0.16, n=8, axis="x")


# ── Крышка-голова ─────────────────────────────────────────────────────────────────────────────────────────────


def _lid(a, p):
    yb = LID_HINGE.y
    yf = Y_FT - 0.12
    # плита крышки по уклону бортов, купол выше, козырёк спереди вниз
    _side(a, "lid", [(yf, top(yf) + 0.01), (yb, top(yb) + 0.01), (yb, top(yb) + 0.15), (yf, top(yf) + 0.15)],
          -HW - 0.08, HW + 0.08)
    _side(a, "lidL", [(yf + 0.16, top(yf + 0.16) + 0.12), (yb - 0.14, top(yb) + 0.12), (yb - 0.14, top(yb) + 0.25),
                      (yf + 0.16, top(yf + 0.16) + 0.25)], -HW + 0.2, HW - 0.2)
    # признак Legendary (D93, «два металла»): золотая кромка крышки — козырёк спереди, борта и задний край
    r = HW + 0.13
    _side(a, "gold", [(yf - 0.02, top(yf) - 0.1), (yf + 0.08, top(yf) - 0.1), (yf + 0.08, top(yf) + 0.18),
                      (yf - 0.02, top(yf) + 0.18)], -r, r)
    for s in (1, -1):
        x0, x1 = sorted((s * (HW + 0.02), s * r))
        _side(a, "gold", [(yf + 0.06, top(yf + 0.06) - 0.02), (yb - 0.08, top(yb - 0.08) - 0.02),
                          (yb - 0.08, top(yb - 0.08) + 0.18), (yf + 0.06, top(yf + 0.06) + 0.18)], x0, x1)
    _side(a, "gold", [(yb - 0.18, top(yb - 0.18) + 0.0), (yb - 0.08, top(yb - 0.08) + 0.0),
                      (yb - 0.08, top(yb - 0.08) + 0.29), (yb - 0.18, top(yb - 0.18) + 0.29)], -r + 0.04, r - 0.04)
    for x in (-0.6, 0.6):  # проушины петель по бокам от петель корпуса
        for x0, x1 in ((x - 0.3, x - 0.17), (x + 0.17, x + 0.3)):
            C.disc(a, "lid", LID_HINGE.z, LID_HINGE.y, 0.1, x0, x1, n=8, axis="x")
    for s in (1, -1):
        # глаза-бугры на крышке спереди и глаза
        C.blob(a, "paint", (s * EYE_X, EYE_Y + 0.04, EYE_Z - 0.06), 0.3, 0.26, 0.31, n=4, z0=top(EYE_Y) + 0.05)
        C.round_eye(a, (s * EYE_X, EYE_Y - 0.2, EYE_Z), EYE_R, look=p["look"], pupil=0.56, depth=0.05)


def _lids(a, lid):
    """Веки (часть Lids): опущены на долю lid; закрытые (lid = 1) — довольные дуги ресниц вниз."""
    for s in (1, -1):
        x, y, z, r = s * EYE_X, EYE_Y - 0.2, EYE_Z, EYE_R
        z0 = z + r - 2 * r * lid
        a.box("paint", x - r - 0.02, x + r + 0.02, y - 0.11, y + 0.03, z0, z + r + 0.06, bevel=0.012)
        if lid >= 0.95:
            C.bar(a, "dark", (x - r + 0.02, y - 0.125, z0 + 0.12), (x, y - 0.125, z0 + 0.05), 0.04, 0.05, bevel=0)
            C.bar(a, "dark", (x, y - 0.125, z0 + 0.05), (x + r - 0.02, y - 0.125, z0 + 0.12), 0.04, 0.05, bevel=0)


# ── Плавники, хвост, колпак дыхала ────────────────────────────────────────────────────────────────────────────


def _fin(a, s):
    x0, y0, z0 = FIN_PIV
    shape = [(0.0, -0.24), (0.48, -0.29), (0.92, -0.14), (1.08, 0.07), (0.84, 0.26), (0.36, 0.31), (0.0, 0.26)]
    pts = [(s * (x0 + u), y0 + w) for u, w in shape]
    a.extrude("paint", pts, z0 - 0.05, z0 + 0.05, axis="z")
    inner = [(s * (x0 + 0.1 + u * 0.75), y0 + w * 0.7) for u, w in shape]
    a.extrude("belly", inner, z0 - 0.08, z0 - 0.04, axis="z")  # светлая изнанка плавника


def _tail1(a):
    p0, p1 = TAIL_PIV, TAIL_MID
    L = (p1 - p0).length
    m = _axis_m(p0, p1)
    a.prism("paint", S.octagon(-0.44, 0.44, -0.38, 0.38, 0.15), -0.1, L * 0.55, matrix=m)
    a.prism("paint", S.octagon(-0.38, 0.38, -0.33, 0.33, 0.13), L * 0.5, L + 0.06, matrix=m)


def _tail2(a):
    p0, p1 = TAIL_MID, TAIL_TOP
    L = (p1 - p0).length
    m = _axis_m(p0, p1)
    a.prism("paint", S.octagon(-0.33, 0.33, -0.29, 0.29, 0.11), -0.04, L * 0.6, matrix=m)
    a.prism("paint", S.octagon(-0.26, 0.26, -0.23, 0.23, 0.09), L * 0.55, L + 0.04, matrix=m)
    # лопасти: «V» с выемкой посередине, в плоскости x–z, откинуты назад на FLUKE_TILT
    shape = [(-0.16, -0.06), (0.16, -0.06), (0.55, 0.04), (0.98, 0.26), (0.9, 0.46), (0.5, 0.38), (0.14, 0.44),
             (0.0, 0.32), (-0.14, 0.44), (-0.5, 0.38), (-0.9, 0.46), (-0.98, 0.26), (-0.55, 0.04)]
    mf = Matrix.Translation(p1) @ _rx(-FLUKE_TILT)
    a.extrude("paint", shape, -0.07, 0.07, axis="y", matrix=mf)


def _cap(a):
    """Колпак-грибок дыхала (хром, отделка D93) на хромовой пружине-штоке: в покое сидит на трубе, в гэге подпрыгивает."""
    zt = top(CAP_Y) + 0.22
    C.disc(a, "chrome", 0.0, CAP_Y, 0.07, zt - 0.55, zt + 0.02, n=8)  # шток (в покое спрятан в трубе)
    for k in range(3):  # витки пружины — видны, когда колпак поднят
        z = zt - 0.12 - k * 0.13
        C.disc(a, "chrome", 0.0, CAP_Y, 0.12, z - 0.025, z + 0.025, n=8, bevel=0)
    C.disc(a, "chromeD", 0.0, CAP_Y, 0.28, zt, zt + 0.07, n=10)
    C.disc(a, "chrome", 0.0, CAP_Y, 0.33, zt + 0.07, zt + 0.15, n=10)
    C.disc(a, "chrome", 0.0, CAP_Y, 0.22, zt + 0.15, zt + 0.24, n=10)


# ── Фонтан мусора (гэг-эффект, только в позе gag; в модель не идёт) ──────────────────────────────────────────────

# (доля высоты, угол°, доля радиуса, вид): бумажки, банки, конфетти, комок — столбом из дыхала, вверху раскрывается
JUNK = [(0.1, 0, 0.1, "paper"), (0.22, 140, 0.2, "can"), (0.3, 250, 0.3, "confP"), (0.4, 40, 0.35, "paperC"),
        (0.48, 190, 0.45, "confC"), (0.55, 300, 0.5, "can"), (0.62, 90, 0.55, "paper"), (0.68, 220, 0.62, "confG"),
        (0.74, 10, 0.7, "ball"), (0.8, 130, 0.78, "paperC"), (0.85, 270, 0.82, "confV"), (0.9, 330, 0.9, "can"),
        (0.93, 60, 0.95, "confP"), (0.96, 170, 1.0, "paper"), (1.0, 240, 0.95, "confG"), (0.98, 100, 1.0, "confC"),
        (0.7, 350, 1.15, "paper"), (0.6, 200, 1.2, "confV")]


def _junk(a):
    """Облако мусора над дыхалом (эффект): бумажки белые и кремовые (плоские), банки красные с серебром, конфетти,
    комок бумаги. В игре — поле Bits жеста (CaptureVfx.Gag), звук «пфф»."""
    z0 = top(CAP_Y) + 1.08  # над поднятым колпаком
    for k, (h, ang, rr, kind) in enumerate(JUNK):
        t = math.radians(ang)
        c = Vector((math.cos(t) * 0.95 * rr, CAP_Y + math.sin(t) * 0.6 * rr, z0 + 1.1 * h))
        m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(37 * k), 4, "Z") @ Matrix.Rotation(
            math.radians(25 + 23 * k), 4, "X")
        if kind == "can":
            C.disc(a, "can", 0.0, 0.0, 0.1, -0.13, 0.13, n=8, matrix=m, bevel=0)
            C.disc(a, "canT", 0.0, 0.0, 0.085, 0.13, 0.16, n=8, matrix=m, bevel=0)
        elif kind == "ball":
            C.blob(a, "paper", tuple(c), 0.14, 0.14, 0.12, n=3)
        else:
            w = 0.26 if kind.startswith("paper") else 0.14
            a.box(kind, -w / 2, w / 2, -w * 0.6, w * 0.6, -0.012, 0.012, bevel=0, matrix=m)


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
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    gb = g @ mb
    ml = gb @ C.tilt(LID_HINGE, "X", p["lid"])
    add("Body", gb, _body)
    add("Lid", ml, _lid, p)
    add("Lids", ml, _lids, p["lidf"])
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * FIN_PIV[0], FIN_PIV[1], FIN_PIV[2]))
        add("Fin" + side, gb @ C.tilt(piv, "Y", s * (FIN_DROOP - p["fins"])), _fin, s)
    mt1 = gb @ C.tilt(TAIL_PIV, "X", p["tail1"])
    add("Tail1", mt1, _tail1)
    add("Tail2", mt1 @ C.tilt(TAIL_MID, "X", p["tail2"]), _tail2)
    add("Cap", gb @ Matrix.Translation((0.0, 0.0, p["cap"])), _cap)
    if p.get("junk"):
        add("Junk", gb, _junk)  # гэг-эффект, не часть модели

    joints = []
    for name, (hip, knee, ankle, (t1, t2, phi), sp, splay) in chains.items():
        x, _, l1, l2, front = LEGS[name]
        top_n, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        fm = _foot_m(x, phi, splay)
        add(top_n + name, g @ _seg(hip, t1, sp), _upper, l1, not front)
        add(low + name, g @ _seg(knee, t2, sp), _lower, l2)
        add(foot + name, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(gb @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Junk"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}
