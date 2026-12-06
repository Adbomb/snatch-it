"""Концепт Э3, зона 1 «Свалка», пачка 4 (D78, D90): «Кран-жираф» (JunkCraneGiraffe, Epic) — четвероногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, а также gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку
EyeCam. Идея (docs/MONSTER_PLAN.md §4, Epic зоны 1): «Кран-жираф, стрела — шея». Жираф, собранный из старого жёлтого
крана: корпус — поворотная платформа крана с лебёдкой на спине, пятна жирафа — приваренные ржавые заплатки-многоугольники
(на корпусе, бёдрах и косынками на решётке шеи); шея — решётчатая стрела крана из двух секций со «коленом»-шарниром
(нижняя круче, верхняя наклонена вперёд); грива — трос вдоль спины стрелы с тёмными зажимами-щетинками; голова —
оголовок стрелы: сзади блок-шкив с тросом, впереди морда жирафа с резиновым бампером, рожки-оссиконы — болты с
гайками; под головой на тросах висит хромированная крюковая обойма с крюком — признак Epic (D91). Ноги — выносные опоры крана: жёлтые балки, ниже —
гидроцилиндр со штоком, копыта — круглые опорные пятаки. Хвост — тяга с бетонным противовесом и кисточкой из троса.
Гэг «майна» (такт тишины, поза gag): жираф ставит передние ноги-опоры широко врозь (как пьющий жираф), опускает
стрелу-шею вперёд-вниз, раскрывает рот (синий язык), хвост-противовес поднимается для равновесия, а крюк под головой
поддевает старую покрышку — «лакомство». Покрышка — гэг-эффект (часть Cargo), в модель не входит.

Ноги — шаблон D78 четвероногого (как у Утюга-носорога): передние Upper + Lower + Paw (сгиб вперёд), задние Thigh +
Shin + Foot (сгиб назад); опорные — двухзвенная IK от бедра к лодыжке в наклонённой плоскости ноги, маховые — углами.

Части — отдельные объекты (будущие Motor6D): Body, Neck (нижняя секция стрелы), Head (верхняя секция с головой, шарнир —
колено стрелы), Jaw, EarL, EarR, Hook, Tail + 12 частей ног = 20; Cargo — гэг-эффект (только в gag), не часть модели.
Масштаб K = 1.0: рост в покое ≈ 4.3, длина ≈ 3.6, ширина ≈ 1.1.
Модель для игры строит scripts/blender/pilot_prod/build.py по этому модулю (таблица PROD_SPEC); договор — pilot/run.py.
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

# Фаски в концепте — только на крупных деталях (размер ≥ BEVEL_MIN), как у Утюга-носорога
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkCraneGiraffe"
NAME_RU = "Кран-жираф"
RARITY = "Epic"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — жираф, собранный из старого жёлтого крана. Шея — решётчатая стрела из двух секций с "
    "шарниром-«коленом», голова — оголовок стрелы (сзади шкив с тросом, впереди морда с резиновым бампером), под "
    "головой на тросах висит крюк. Пятна жирафа — ржавые заплатки-многоугольники, приваренные к корпусу, бёдрам и "
    "косынками к решётке шеи. Читается с одного взгляда: жёлтый кран с крюком, который ходит как жираф.",
    "Силуэт: сбоку — короткий высокий корпус-платформа со скатом спины назад (холка выше крупа), длинные ноги-опоры, "
    "шея-стрела из холки: нижняя секция почти отвесно, после шарнира — вперёд под 50°, голова горизонтально, крюк "
    "висит отвесно под затылком перед грудью. Сзади — хвост-тяга с бетонным противовесом. Спереди — узкая колонна "
    "ног и стрелы, по бокам головы — уши-лопатки и рожки-болты.",
    "Морда и эмоция: важный и чуть самодовольный — глаза по бокам головы (повёрнуты наружу на 42°, спереди видны оба), "
    "с белком, бликом, ресницами жирафа и чуть опущенным веком; смотрит сверху вниз. Рот — нижняя челюсть-пластина "
    "под мордой, внутри синий язык (как у настоящего жирафа). На морде — рыже-коричневый резиновый бампер с прорезями-ноздрями.",
    "Ноги: четвероногое по шаблону D78 — передние UpperF* + LowerF* + PawF* (сгиб вперёд), задние ThighB* + ShinB* + "
    "FootB* (сгиб назад). Выносные опоры крана: верх — жёлтая балка с заплаткой-пятном и мышцей ярусом у бедра, "
    "колено — стальной палец; низ — гидроцилиндр со стальным штоком; копыто — круглый опорный пятак. Ноги ≈ 0.38 роста.",
    "Бег: рысь по диагоналям (FR+BL, затем FL+BR). run_a — контакт: корпус ниже, стрела качается вперёд, крюк "
    "отстаёт назад, хвост-противовес вверх; run_b — перенос: корпус выше, маховые поджаты, стрела назад, крюк вперёд.",
    "Гэг «майна» (такт тишины перед раскрытием, поза gag): передние ноги-опоры широко врозь (поза пьющего жирафа и "
    "выставленных опор крана), стрела-шея опускается вперёд-вниз, рот открыт — синий язык, глаза широко и вниз, уши "
    "торчком, хвост-противовес поднимается для равновесия; крюк поддевает старую покрышку. Покрышка — гэг-эффект "
    "(часть Cargo), в модель не входит; в игре — скрип лебёдки и качание покрышки.",
    "Редкость Epic — эффектнее Rare формой и деталями: длинная решётка стрелы с косынками, шарнир-колено со шкивами, "
    "лебёдка с тросом на спине, гидроцилиндры ног, противовес. Признак Epic Свалки (D91) — одна крупная хромовая "
    "деталь: крюковая обойма с крюком (видна спереди на груди и сбоку под головой); цветом в карте, без свечения.",
    "Вид глазами (pov = run_a): камера EyeCam перед резиновым бампером морды; голова, крюк и шея — за камерой (D79). "
    "Кадр под камеру игры: POV_PITCH 7°, POV_LENS 14 мм.",
    "Круг 2: спереди тёмный бампер во всю морду читался коробкой и «клювом утки» в 3/4, красная обойма крюка на "
    "груди — языком или галстуком: бампер рыже-коричневый и ниже, подбородок без бампера, обойма в тон стрелы "
    "(красный — только крюк); глаза крупнее и повёрнуты на 42° (было 58°), веко легче; уши дальше назад (ресницы "
    "спереди не ложатся на уши). run_b был 4.59 — шея наклонена сильнее; гэг короче (стрела 50°/100°).",
    "Круг 3 (D91, принят дизайнером): обойма и крюк — хром (признак Epic), обойма крупнее (0.3 × 0.18 × 0.28), "
    "защёлка красная; уши ниже, на уровне глаз — спереди ресницы не на ушах. Для клипов (clips_rig: кивок и поворот "
    "только у частей Neck и Head) верхняя секция стрелы и голова — одна часть Head с шарниром в колене стрелы: "
    "голова к верхней секции жёстко (HEAD_REL −42°); суставов шеи два — палец на холке и колено. Тросы ≥ 0.06 "
    "(тоньше — фильтр накладок низкой модели унёс бы их в карту).",
    "Модерация и оригинальность: людей, черепов, оружия, надписей, цифр, логотипов и марок техники нет; крюк — "
    "толстый, тупой, с защёлкой (грузовой, не оружие); рожки — болты с гайками; полос «зебры» и флажков нет. "
    "Не похож на известных персонажей: жираф из решётчатой стрелы и платформы крана ярусами D39.",
    "Частей (суставов) в будущей модели: Body, Neck, Head, Jaw, EarL, EarR, Hook, Tail + ноги 4 × 3 = 20 (в пределе "
    "10–25). Родители: Neck ← Body (нижняя секция стрелы, палец кронштейна на холке), Head ← Neck (верхняя секция с "
    "головой, шарнир-колено), Jaw ← Head (челюсть), EarL/EarR ← Head (уши), Hook ← Head (хромовая обойма с крюком на "
    "тросах, качается — sway), Tail ← Body (тяга с противовесом); ноги ← Body. Cargo — эффект, не часть.",
]
PALETTE = {
    "paint": "F2B21B",  # жёлтая краска крана: корпус, ноги, голова (кольца D39)
    "paintD": "C98A12",  # тень краски: подбрюшье, тыльная сторона ушей, щёки оголовка
    "boom": "F2B21B",  # пояса решётки стрелы (без колец — тонкие бруски)
    "boomD": "D6961A",  # раскосы и распорки решётки
    "patch": "9A4E22",  # ржавые заплатки — пятна жирафа
    "metal": "9EA5B0",  # пальцы шарниров, шкивы, шток, вертлюг крюка
    "metalD": "5E6470",  # опорные пятаки-копыта, манжеты цилиндров
    "cable": "26262C",  # трос (грива, лебёдка, подвес крюка)
    "mane": "5A3A22",  # зажимы-щетинки гривы, кисточка хвоста
    "rubber": "8C5A3A",  # v2: бампер морды — рыже-коричневый (тёмный читался клювом утки и «коробкой» спереди)
    "ossi": "3A3A40",  # гайки на рожках
    # признак Epic Свалки (D91): одна крупная хромовая деталь — крюковая обойма с крюком (цветом в карте, без свечения)
    "metalChrome": "AEB9C9",  # хром обоймы и крюка (v3b: E4EAF2 читался белым пластиком — «нагрудник»)
    "metalChromeD": "667286",  # шкив и щёки обоймы, вертлюг — тёмная полоса хрома
    "metalChromeL": "F7FAFD",  # блик хрома: полоса на обойме
    "latch": "E0482E",  # защёлка крюка
    "concrete": "A9A49A",  # противовес
    "earIn": "F4A6B8",  # ухо внутри
    "mouth": "3B1F2B",  # рот
    "tongue": "4B5BA8",  # синий язык жирафа
    "white": "FFFDF4",  # белки глаз
    "dark": "231816",  # зрачки, ресницы, ноздри
    "glint": "FFFFFF",  # блики
    "tire": "2E2C30",  # покрышка (гэг-эффект)
    "rim": "B8BEC8",  # диск покрышки (гэг-эффект)
}
RINGS = {"paint"}  # кольца D39 — на краске корпуса, ног и головы

# ── Размеры (единицы модели = стады; K = 1) ───────────────────────────────────────────────────────────────────
K = 1.0
ZB = 1.45  # низ корпуса в покое
HALF_W = 0.42  # полуширина корпуса
# Профиль корпуса сбоку (y, z от ZB): грудь отвесно, спина скатом от холки к крупу, круп отвесно
PROF = [(-0.8, 0.11), (-0.7, 0.0), (0.68, 0.05), (0.84, 0.17), (0.84, 0.55), (0.72, 0.65), (-0.56, 0.95),
        (-0.8, 0.81)]
TOP_SLOPE = (0.95 - 0.65) / (-0.56 - 0.72)  # наклон спины (z на y)
BODY_C = Vector((0.0, 0.0, ZB + 0.5))  # точка наклона корпуса
NECK_BASE = Vector((0.0, -0.62, ZB + 0.97))  # палец кронштейна на холке
NECK_LOW = (1.0, 0.2, 0.17, 0.2, 0.17)  # длина, полуширина низа/верха, полутолщина низа/верха
NECK_UP = (0.92, 0.17, 0.13, 0.17, 0.13)
CHORD = 0.09  # сечение поясов решётки
LACE = 0.065  # сечение раскосов
TAIL_PIVOT = Vector((0.0, 0.84, ZB + 0.45))
WINCH = Vector((0.0, 0.48, 0.0))  # лебёдка на спине (z считается по скату)
HOOK_AT = Vector((0.0, 0.03, -0.17))  # точка подвеса крюка в осях головы (низ шкива)
JAW_HINGE = Vector((0.0, -0.42, -0.085))  # в осях головы
EAR_PIVOT = Vector((0.15, -0.04, 0.04))  # в осях головы (v3: уши ниже — спереди ресницы не на ушах)
EYE_C = Vector((0.165, -0.27, 0.06))  # в осях головы
EYE_R = 0.085
EYE_TURN = 42.0  # глаза по бокам головы, повёрнуты наружу (v2: 58° → 42° — спереди глаза видны)
EYE_CAM_H = Vector((0.0, -0.92, 0.03))  # EyeCam в осях головы: перед бампером
HEAD_REL = -42.0  # голова к верхней секции стрелы (° нос вниз): голова и верхняя секция — одна часть Head
POV_PITCH = 7.0
POV_LENS = 14.0

# Ноги. Существо смотрит в −y: левый бок — +x.
LEGS = {  # имя: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)
    "FL": (0.28, -0.5, 0.76, 0.72, True),
    "FR": (-0.28, -0.5, 0.76, 0.72, True),
    "BL": (0.28, 0.6, 0.76, 0.72, False),
    "BR": (-0.28, 0.6, 0.76, 0.72, False),
}
HIP_Z = ZB + 0.13
SPLAY = 4.0  # ноги жирафа почти отвесно
FOOT_YAW = 4.0
FOOT_SOLE = [(0.14, -0.2), (-0.2, -0.2)]  # (y, z) нижних точек пятака от лодыжки
TOE = (-0.2, -0.16)

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift, pitch (+ нос вниз), neck — (нижняя секция Neck, верхняя секция с головой Head: ° вперёд от вертикали в осях
# корпуса; голова к верхней секции — HEAD_REL), jaw (° вниз), look, lid (веко), ears — (вниз°, назад°), tail (° вверх), hook (° качания, + назад),
# cargo (покрышка на крюке — эффект); legs — ("ik", y лодыжки, φ [, z | None, отведение]) / ("fk", θ1, θ2, φ).
POSES = {
    "idle": {
        "lift": 0.0, "pitch": 0.0, "neck": (20.0, 50.0), "jaw": 4.0, "look": (0.0, -0.35), "lid": 0.12,
        "ears": (22.0, 12.0), "tail": 0.0, "hook": 0.0, "cargo": False,
        "legs": {"FL": ("ik", -0.5, 0.0), "FR": ("ik", -0.5, 0.0), "BL": ("ik", 0.62, 0.0),
                 "BR": ("ik", 0.62, 0.0)},
    },
    "run_a": {
        "lift": -0.05, "pitch": 4.0, "neck": (28.0, 60.0), "jaw": 10.0, "look": (0.0, -0.1),
        "lid": 0.1, "ears": (30.0, 40.0), "tail": 30.0, "hook": 24.0, "cargo": False,
        "legs": {"FR": ("ik", -0.98, 14.0), "BL": ("ik", 0.25, 6.0), "FL": ("ik", -0.08, -28.0),
                 "BR": ("ik", 1.02, -30.0)},
    },
    "run_b": {
        "lift": 0.04, "pitch": -3.0, "neck": (20.0, 52.0), "jaw": 3.0, "look": (0.0, -0.1),
        "lid": 0.1, "ears": (14.0, 6.0), "tail": -10.0, "hook": -12.0, "cargo": False,
        "legs": {"FR": ("ik", -0.5, 0.0), "BL": ("ik", 0.62, 0.0), "FL": ("fk", 50.0, -75.0, -25.0),
                 "BR": ("fk", -40.0, 70.0, 15.0)},
    },
    # гэг «майна»: передние опоры врозь, стрела вперёд-вниз, рот открыт, хвост-противовес вверх, крюк с покрышкой
    "gag": {
        "lift": -0.06, "pitch": 10.0, "neck": (50.0, 92.0), "jaw": 28.0, "look": (0.0, -0.7),
        "lid": 0.0, "ears": (-12.0, -5.0), "tail": 34.0, "hook": 0.0, "cargo": True,
        "legs": {"FL": ("ik", -0.62, 0.0, None, 28.0), "FR": ("ik", -0.62, 0.0, None, 28.0),
                 "BL": ("ik", 0.66, 0.0, None, 8.0), "BR": ("ik", 0.66, 0.0, None, 8.0)},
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


def _side(a, key, pts_yz, x0, x1, bevel=0.0, matrix=None):
    """Выпуклый многоугольник профиля (y, z), вытянутый по x от x0 до x1."""
    a.prism(key, [(z, y) for y, z in pts_yz], x0, x1, axis="x", bevel=bevel, matrix=matrix)


def _spot_pts(cy, cz, r, rot=0.0, k=(1.0, 0.86, 1.1, 0.9, 1.04, 0.92)):
    """Неровный шестиугольник (y, z) — заплатка-пятно жирафа."""
    out = []
    for i, f in enumerate(k):
        t = math.radians(rot + 60.0 * i)
        out.append((cy + r * f * math.cos(t), cz + r * f * math.sin(t)))
    return out


def _top_z(y):
    return ZB + 0.65 + TOP_SLOPE * (y - 0.72)


# ── Кинематика ноги (как у Утюга-носорога) ────────────────────────────────────────────────────────────────────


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
    yaw = math.copysign(FOOT_YAW * min(splay, SPLAY) / SPLAY, x)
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


def _neck_rig(p):
    """Матрицы в осях корпуса: нижняя секция (Neck), верхняя секция (Head, от шарнира-колена), голова (оси морды)."""
    a1, a2 = p["neck"]
    m1 = Matrix.Translation(NECK_BASE) @ _rx(a1)
    knuckle = m1 @ Vector((0.0, 0.0, NECK_LOW[0]))
    m2 = Matrix.Translation(knuckle) @ _rx(a2)
    head_j = m2 @ Vector((0.0, 0.0, NECK_UP[0]))
    mh = Matrix.Translation(head_j) @ _rx(p["neck"][1] + HEAD_REL)
    return m1, m2, mh


def _rig(p):
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(BODY_C, "X", p["pitch"])
    chains = {name: _leg_chain(name, p["legs"][name], mb) for name in LEGS}
    ground = min((ankle + _foot_m(LEGS[name][0], phi, splay) @ Vector((0.0, y, z))).z
                 for name, (_, _, ankle, (_, _, phi), _, splay) in chains.items() for y, z in FOOT_SOLE)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    return mb, chains, g


def _face_at():
    """Центр кадра «Морда» (run.py, FACE_AT) в позе idle: середина головы между глазами."""
    p = POSES["idle"]
    mb, _, g = _rig(p)
    _, _, mh = _neck_rig(p)
    return tuple(g @ mb @ mh @ Vector((0.0, -0.4, 0.02)))


# ── Ноги-опоры ────────────────────────────────────────────────────────────────────────────────────────────────


def _upper(a, length, hind, s):
    """Верх ноги: жёлтая балка выносной опоры, мышца ярусом у бедра, заплатка-пятно снаружи, колено — палец."""
    m = 0.15 if hind else 0.13
    a.prism("paint", S.octagon(-m, m, -m - 0.01, m + 0.01, 0.05), -0.3, 0.08)
    a.prism("paint", S.octagon(-0.1, 0.1, -0.1, 0.1, 0.03), -length + 0.04, -0.28)
    x0, x1 = sorted((s * 0.09, s * 0.118))
    pts = _spot_pts(0.0, -0.44, 0.075, rot=15.0 if hind else 40.0)
    _side(a, "patch", pts, x0, x1)
    C.disc(a, "metal", -length, 0.0, 0.085, -0.13, 0.13, n=8, axis="x")  # колено — стальной палец


def _lower(a, length):
    """Низ ноги: гидроцилиндр опоры — жёлтая гильза, манжета, стальной шток."""
    a.prism("paint", S.octagon(-0.085, 0.085, -0.085, 0.085, 0.03), -0.4, 0.04)
    a.prism("metalD", S.octagon(-0.097, 0.097, -0.097, 0.097, 0.035), -0.44, -0.38)
    a.prism("metal", S.octagon(-0.05, 0.05, -0.05, 0.05, 0.018), -length + 0.03, -0.42)


def _foot(a):
    """Копыто — круглый опорный пятак на шаровой пяте."""
    C.disc(a, "metal", 0.0, 0.0, 0.065, -0.075, 0.075, n=8, axis="x")  # лодыжка — палец пяты
    a.prism("metal", S.octagon(-0.05, 0.05, -0.05, 0.05, 0.018), -0.13, 0.0)
    a.prism("metalD", C.ngon(0.0, -0.03, 0.17, n=8), -0.2, -0.125)
    a.prism("metalD", C.ngon(0.0, -0.03, 0.11, n=8), -0.135, -0.095)


# ── Корпус-платформа ──────────────────────────────────────────────────────────────────────────────────────────

SPOTS = {  # заплатки-пятна по бокам корпуса: (y, z от ZB, r, поворот°); правый бок — свой узор
    1: ((-0.52, 0.5, 0.16, 10.0), (-0.02, 0.42, 0.18, 35.0), (0.45, 0.36, 0.15, 0.0), (0.15, 0.66, 0.09, 20.0),
        (-0.6, 0.2, 0.1, 15.0), (0.56, 0.18, 0.08, 30.0)),
    -1: ((-0.45, 0.55, 0.15, 25.0), (0.05, 0.38, 0.17, 5.0), (0.5, 0.42, 0.14, 40.0), (-0.22, 0.16, 0.1, 0.0),
         (0.25, 0.7, 0.08, 10.0), (-0.66, 0.24, 0.08, 20.0)),
}


def _body(a):
    prof = [(y, ZB + z) for y, z in PROF]
    _side(a, "paint", prof, -HALF_W, HALF_W, bevel=S.BEVEL)
    # подбрюшье ярусом и крыша платформы ярусом вдоль ската спины (D39)
    _side(a, "paintD", [(-0.62, ZB - 0.06), (0.62, ZB - 0.04), (0.62, ZB + 0.08), (-0.62, ZB + 0.06)], -0.34, 0.34)
    y0, y1 = 0.6, -0.5
    _side(a, "paint", [(y0, _top_z(y0) - 0.1), (y0, _top_z(y0) + 0.07), (y1, _top_z(y1) + 0.07),
                       (y1, _top_z(y1) - 0.1)], -0.32, 0.32)
    # заплатки-пятна по бокам
    for s, spots in SPOTS.items():
        x0, x1 = sorted((s * (HALF_W - 0.005), s * (HALF_W + 0.025)))
        for y, z, r, rot in spots:
            _side(a, "patch", _spot_pts(y, ZB + z, r, rot), x0, x1)
    # кронштейн стрелы на холке: две щеки и палец
    for s in (1, -1):
        x0, x1 = sorted((s * 0.27, s * 0.33))
        _side(a, "paint", [(-0.82, ZB + 0.72), (-0.44, ZB + 0.82), (-0.5, ZB + 1.08), (-0.76, ZB + 1.1)], x0, x1)
    C.disc(a, "metal", NECK_BASE.z, NECK_BASE.y, 0.06, -0.37, 0.37, n=8, axis="x")
    # лебёдка на спине: барабан с тросом и щёки; трос — к пальцу стрелы
    wz = _top_z(WINCH.y) + 0.07 + 0.1
    C.disc(a, "cable", wz, WINCH.y, 0.12, -0.2, 0.2, n=8, axis="x")
    for s in (1, -1):
        x0, x1 = sorted((s * 0.2, s * 0.25))
        C.disc(a, "paint", wz, WINCH.y, 0.16, x0, x1, n=8, axis="x")
        a.box("paintD", x0, x1, WINCH.y - 0.12, WINCH.y + 0.12, _top_z(WINCH.y) + 0.0, wz - 0.06, bevel=0)
    C.bar(a, "cable", (0.0, WINCH.y, wz + 0.1), (0.0, NECK_BASE.y + 0.06, NECK_BASE.z + 0.08), 0.05, 0.05, bevel=0)


# ── Стрела-шея ────────────────────────────────────────────────────────────────────────────────────────────────


def _boom(a, dims, bays, gussets, knuckle):
    """Секция решётчатой стрелы по оси +z от 0 до L: 4 пояса, раскосы зигзагом по бокам, распорки спереди и сзади,
    заплатки-косынки (пятна) по бокам, сзади — трос-грива с зажимами-щетинками; knuckle — шарнир-колено на конце."""
    L, w0, w1, d0, d1 = dims

    def w(t):
        return w0 + (w1 - w0) * t

    def d(t):
        return d0 + (d1 - d0) * t

    for sx in (1, -1):
        for sy in (1, -1):
            C.bar(a, "boom", (sx * w0, sy * d0, 0.0), (sx * w1, sy * d1, L), CHORD, CHORD, bevel=0)
    for sx in (1, -1):  # раскосы по бокам
        for i in range(bays):
            t0, t1 = i / bays, (i + 1) / bays
            y0 = -d(t0) if i % 2 == 0 else d(t0)
            y1 = d(t1) if i % 2 == 0 else -d(t1)
            C.bar(a, "boomD", (sx * w(t0), y0, t0 * L), (sx * w(t1), y1, t1 * L), LACE, LACE, bevel=0)
    for i in range(1, bays):  # распорки спереди и сзади
        t = i / bays
        for sy in (1, -1):
            C.bar(a, "boomD", (-w(t), sy * d(t), t * L), (w(t), sy * d(t), t * L), LACE, LACE, bevel=0)
    # торцевые плиты
    a.box("paint", -w0 - 0.05, w0 + 0.05, -d0 - 0.05, d0 + 0.05, -0.04, 0.09, bevel=0.012)
    a.box("paint", -w1 - 0.05, w1 + 0.05, -d1 - 0.05, d1 + 0.05, L - 0.1, L + 0.01, bevel=0.012)
    # заплатки-косынки (пятна жирафа) по бокам
    for sx in (1, -1):
        for t, cy, r, rot in gussets:
            x0, x1 = sorted((sx * (w(t) + 0.03), sx * (w(t) + 0.06)))
            _side(a, "patch", _spot_pts(cy * sx, t * L, r, rot), x0, x1)
    # грива: трос по спине стрелы и зажимы-щетинки
    C.bar(a, "cable", (0.0, d0 + 0.09, 0.06), (0.0, d1 + 0.09, L - 0.06), 0.06, 0.06, bevel=0)
    n = 4
    for i in range(n):
        t = (i + 0.5) / n
        a.box("mane", -0.035, 0.035, d(t) - 0.01, d(t) + 0.17, t * L - 0.05, t * L + 0.05, bevel=0)
    if knuckle:  # шарнир-колено: палец и шкивы по бокам
        C.disc(a, "metal", L, 0.0, 0.07, -w1 - 0.14, w1 + 0.14, n=8, axis="x")
        for sx in (1, -1):
            x0, x1 = sorted((sx * (w1 + 0.06), sx * (w1 + 0.11)))
            C.disc(a, "metal", L, 0.0, 0.15, x0, x1, n=8, axis="x")


def _neck_low(a):
    _boom(a, NECK_LOW, 3, ((0.33, 0.05, 0.13, 10.0), (0.75, -0.04, 0.11, 30.0)), True)


def _neck_up(a):
    _boom(a, NECK_UP, 3, ((0.4, -0.03, 0.11, 25.0), (0.78, 0.04, 0.09, 0.0)), False)


# ── Голова-оголовок ───────────────────────────────────────────────────────────────────────────────────────────


def _turned(a, c, deg, fn):
    """Детали fn() в повороте deg вокруг вертикали через точку c (глаза по бокам головы)."""
    base = a.transform
    a.transform = base @ C.tilt(c, "Z", deg)
    try:
        fn()
    finally:
        a.transform = base


def _head(a, p):
    # оголовок стрелы: щёки, шкив с тросом и палец
    for s in (1, -1):
        x0, x1 = sorted((s * 0.08, s * 0.15))
        a.box("paintD", x0, x1, -0.12, 0.08, -0.13, 0.1, bevel=0.012)
    C.disc(a, "metal", 0.0, 0.03, 0.16, -0.07, 0.07, n=10, axis="x")
    C.disc(a, "cable", 0.0, 0.03, 0.172, -0.03, 0.03, n=10, axis="x")
    C.disc(a, "metal", 0.0, 0.03, 0.05, -0.18, 0.18, n=8, axis="x")
    # череп ярусами, морда уже и ниже, резиновый бампер
    a.prism("paint", S.octagon(-0.17, 0.17, -0.44, -0.04, 0.05), -0.1, 0.15)
    a.prism("paint", S.octagon(-0.13, 0.13, -0.4, -0.08, 0.04), 0.14, 0.22)
    a.prism("paint", S.octagon(-0.125, 0.125, -0.74, -0.4, 0.04), -0.08, 0.07)
    a.prism("paint", S.octagon(-0.09, 0.09, -0.7, -0.42, 0.03), 0.06, 0.1)
    a.box("rubber", -0.135, 0.135, -0.8, -0.7, -0.05, 0.075, bevel=0.015)
    for s in (1, -1):
        x0, x1 = sorted((s * 0.03, s * 0.085))
        a.box("dark", x0, x1, -0.795, -0.74, 0.07, 0.082, bevel=0)  # ноздри-прорези
    # рожки-оссиконы: стойки и гайки
    for s in (1, -1):
        a.prism("paint", C.ngon(s * 0.08, -0.2, 0.035, n=8), 0.2, 0.34)
        a.prism("ossi", C.ngon(s * 0.08, -0.2, 0.06, n=6, phase=0.0), 0.32, 0.4)
    # глаза по бокам: гнездо, глаз, веко, ресницы
    for s in (1, -1):
        c = Vector((s * EYE_C.x, EYE_C.y, EYE_C.z))

        def eye(c=c):
            C.disc(a, "paint", c.x, c.z, EYE_R + 0.03, c.y - 0.015, c.y + 0.16, axis="y")
            C.round_eye(a, (c.x, c.y - 0.015, c.z), EYE_R, look=p["look"], pupil=0.55, depth=0.05, lid=p["lid"],
                        lid_key="paint")
            for k in (-1, 0, 1):  # ресницы жирафа: три коротких бруска над веком
                x = c.x + k * 0.04
                C.bar(a, "dark", (x, c.y - 0.06, c.z + EYE_R + 0.01), (x + k * 0.025, c.y - 0.09, c.z + EYE_R + 0.07),
                      0.018, 0.018, bevel=0)

        _turned(a, c, s * EYE_TURN, eye)


def _head_up(a, p, rel):
    """Часть Head: верхняя секция стрелы (оси секции: шарнир-колено в начале координат) и голова в осях rel."""
    _neck_up(a)
    base = a.transform
    a.transform = base @ rel
    try:
        _head(a, p)
    finally:
        a.transform = base


def _jaw(a):
    """Нижняя челюсть — пластина под мордой; рот, синий язык, бампер подбородка."""
    a.prism("paint", S.octagon(-0.11, 0.11, -0.72, -0.4, 0.03), -0.16, -0.085)
    a.box("mouth", -0.095, 0.095, -0.72, -0.42, -0.092, -0.082, bevel=0)
    a.box("tongue", -0.07, 0.07, -0.7, -0.46, -0.09, -0.06, bevel=0)


def _ear(a, s):
    """Ухо-лопатка: жёлтое снаружи, розовое спереди."""
    x = s * EAR_PIVOT.x
    x0, x1 = sorted((x, s * 0.36))
    a.box("paint", x0, x1, -0.08, -0.02, -0.01, 0.09)
    x0, x1 = sorted((s * 0.18, s * 0.34))
    a.box("earIn", x0, x1, -0.092, -0.078, 0.01, 0.075, bevel=0)


def _hook(a):
    """Признак Epic (D91): хромированная крюковая обойма на двух тросах и хромированный крюк с красной защёлкой
    (отвесно вниз от точки подвеса). Обойма крупная — видна спереди на груди и сбоку под головой."""
    for s in (1, -1):
        C.bar(a, "cable", (s * 0.06, 0.0, 0.0), (s * 0.06, 0.0, -0.42), 0.06, 0.06, bevel=0)
    a.box("metalChrome", -0.15, 0.15, -0.09, 0.09, -0.68, -0.4, bevel=0.02)
    for s in (1, -1):  # щёки обоймы ярусом и шкив
        x0, x1 = sorted((s * 0.15, s * 0.175))
        a.box("metalChromeD", x0, x1, -0.07, 0.07, -0.62, -0.44, bevel=0)
        C.disc(a, "metalChrome", -0.53, 0.0, 0.065, s * 0.17, s * 0.2, n=8, axis="x")
    for sy in (1, -1):  # блик хрома — косая полоса на передней и задней грани обоймы
        y0, y1 = sorted((sy * 0.088, sy * 0.1))
        C.bar(a, "metalChromeL", (-0.1, sy * 0.094, -0.46), (-0.03, sy * 0.094, -0.64), 0.04, 0.012, bevel=0)
        a.box("metalChromeD", -0.15, 0.15, y0, y1, -0.5, -0.47, bevel=0)  # тёмный поясок
    a.prism("metalChromeD", C.ngon(0.0, 0.0, 0.055, n=8), -0.77, -0.67)  # вертлюг
    C.tube(a, "metalChrome", [(0.0, 0.04, -0.76), (0.0, 0.07, -0.88), (0.0, 0.045, -1.0), (0.0, -0.05, -1.05),
                              (0.0, -0.14, -0.99), (0.0, -0.155, -0.89)], 0.055, n=8)
    C.ball(a, "metalChrome", (0.0, -0.155, -0.88), 0.062, n=2)  # тупой кончик
    C.bar(a, "latch", (0.0, -0.15, -0.86), (0.0, 0.05, -0.78), 0.06, 0.035, bevel=0)  # защёлка


def _cargo(a):
    """Гэг-эффект: старая покрышка на крюке (в модель не входит)."""
    cz, cy = -1.22, -0.05
    C.disc(a, "tire", cz, cy, 0.28, -0.09, 0.09, n=12, axis="x")
    C.disc(a, "rim", cz, cy, 0.15, -0.1, 0.1, n=10, axis="x")
    C.disc(a, "tire", cz, cy, 0.07, -0.105, 0.105, n=8, axis="x")


def _tail(a):
    """Хвост: тяга от крупа вниз-назад, бетонный противовес ярусами и кисточка из троса."""
    c = TAIL_PIVOT
    a.box("paintD", -0.08, 0.08, c.y - 0.04, c.y + 0.08, c.z - 0.07, c.z + 0.07, bevel=0.01)
    C.bar(a, "paint", (0.0, c.y + 0.04, c.z), (0.0, c.y + 0.16, c.z - 0.6), 0.08, 0.08, bevel=0)
    zb = c.z - 0.87
    a.box("concrete", -0.13, 0.13, c.y + 0.06, c.y + 0.28, zb, zb + 0.3, bevel=0.015)
    a.box("concrete", -0.1, 0.1, c.y + 0.09, c.y + 0.25, zb + 0.29, zb + 0.36, bevel=0.01)
    for k in (-1, 0, 1):
        C.bar(a, "mane", (k * 0.04, c.y + 0.17, zb + 0.02), (k * 0.08, c.y + 0.2, zb - 0.18), 0.04, 0.04, bevel=0)


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ───────────────────────
# Шарниры — точки в осях Art.transform детали («local»): у Neck и Head начало координат — палец на холке и колено
# стрелы, у Hook — точка подвеса под шкивом (обойма в покое висит отвесно); уши — «in» (ось утоплена в голову).
# Cargo — гэг-эффект, в позе idle его нет, в модель не идёт.
PROD_SPEC = {
    "eye_part": "Head",  # EyeCam перед бампером морды — едет с головой
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.BODY_C), "spine"),
        "Neck": ("Body", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), "neck"),  # нижняя секция стрелы
        "Head": ("Neck", "head", ("local", lambda m: (0.0, 0.0, 0.0)), "neck"),  # верхняя секция с головой
        "Jaw": ("Head", "jaw", ("local", lambda m: tuple(m.JAW_HINGE)), None),
        "EarL": ("Head", "ear", ("in", 0.06, ("local", lambda m: tuple(m.EAR_PIVOT))), None),
        "EarR": ("Head", "ear", ("in", 0.06, ("local", lambda m: (-m.EAR_PIVOT.x, m.EAR_PIVOT.y, m.EAR_PIVOT.z))),
                 None),
        "Hook": ("Head", "sway", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # хромовая обойма с крюком качается
        "Tail": ("Body", "tail", ("local", lambda m: tuple(m.TAIL_PIVOT)), "tail"),  # тяга с противовесом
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
    m1, m2, mh = _neck_rig(p)
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    add("Neck", g @ mb @ m1, _neck_low)
    add("Head", g @ mb @ m2, _head_up, p, m2.inverted() @ mh)
    add("Jaw", g @ mb @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    down, back = p["ears"]
    for side, s in (("L", 1), ("R", -1)):
        piv = Vector((s * EAR_PIVOT.x, EAR_PIVOT.y, EAR_PIVOT.z))
        add("Ear" + side, g @ mb @ mh @ C.tilt(piv, "Y", s * down) @ C.tilt(piv, "Z", s * back), _ear, s)
    hook_m = g @ Matrix.Translation(mb @ mh @ HOOK_AT) @ _rx(p["hook"])  # крюк висит отвесно
    add("Hook", hook_m, _hook)
    add("Tail", g @ mb @ C.tilt(TAIL_PIVOT, "X", p["tail"]), _tail)
    model_parts = len(arts) + 12
    if p["cargo"]:
        add("Cargo", hook_m, _cargo)  # гэг-эффект, не часть модели

    joints = []
    for name, (hip, knee, ankle, (t1, t2, phi), sp, splay) in chains.items():
        x, _, l1, l2, front = LEGS[name]
        top, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
        fm = _foot_m(x, phi, splay)
        s = 1 if x > 0 else -1
        add(top + name, g @ _seg(hip, t1, sp), _upper, l1, not front, s)
        add(low + name, g @ _seg(knee, t2, sp), _lower, l2)
        add(foot + name, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                   (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mb @ mh @ EYE_CAM_H)
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Cargo"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}


FACE_AT = _face_at()
