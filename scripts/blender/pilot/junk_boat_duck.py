"""Концепт Э3, зона 1 «Свалка», пачка 5 (D78, D91, D92): «Лодка-утка» (JunkBoatDuck, Epic) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку EyeCam.
Идея (docs/MONSTER_PLAN.md §4, Epic зоны 1): утка-кряква, у которой тело — старая деревянная гребная лодка
«внакрой»: доски-пояса ступенями D39 (каждый верхний пояс шире нижнего), внутри видны пайолы и две банки-сиденья,
нос лодки — грудь утки, из носовой палубы растёт шея. Крылья — два весла в уключинах: лопасти назад, как сложенные
крылья; на лопастях синее «зеркальце» с белыми каёмками, как у кряквы. Голова — зелёная, клюв жёлтый, вместо белого
ошейника кряквы — спасательный круг на шее. Хвост — хромированный подвесной лодочный мотор на транце (признак Epic
Свалки D91: одна крупная хромовая деталь цветом, без свечения). Лапы — оранжевые, перепончатые.
Со свалки: ржавая заплатка на борту, жестянка-черпак и бухта верёвки на дне, на правом весле — жестяная латка.
Гэг «мотор чихнул» (такт тишины, поза gag): мотор-хвост сам откидывается вверх (как настоящий подвесной мотор) и
чихает дымом (эффект Puff, в модель не входит); утка подскакивает, вёсла-крылья взлетают вверх «V», голова
откинута назад, клюв раскрыт «кря!», глаза круглые.

Части — отдельные объекты (шаблон D78, имена MONSTER_PIPELINE §4): Body, Neck, Head, Jaw, Lids, WingL, WingR, Tail,
Prop + ноги 2 × (Thigh + Shin + Foot) = 15. Колено — двухзвенная IK от бедра к лодыжке в плоскости y–z, сгиб
назад (как у птиц). Весло жёсткое: поза — поворот вокруг уключины (OARLOCK): разворот наружу, подъём, поворот лопасти.
Модель для игры строит scripts/blender/pilot_prod/build.py по этому модулю (таблица PROD_SPEC внизу); концепт
принят дизайнером (D93). Договор модуля — scripts/blender/pilot/run.py.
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

# Фаски в концепте — только на крупных деталях (как у пачек 2–4): в модели фасок нет, счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkBoatDuck"
NAME_RU = "Лодка-утка"
RARITY = "Epic"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — утка-кряква, у которой тело — старая деревянная гребная лодка «внакрой»: доски-пояса "
    "ступенями D39 (верхний пояс шире нижнего), низ — выцветшая красно-бурая краска и смоляной киль, внутри пайолы и "
    "две банки-сиденья, нос лодки — грудь утки, из носовой палубы растёт шея. Крылья — вёсла в уключинах, лопастями "
    "назад, как сложенные крылья; на лопастях синее «зеркальце» с белыми каёмками, как на крыле кряквы.",
    "Голова — зелёная (кряква), клюв жёлтый с тёмным ноготком; белый ошейник кряквы — спасательный круг на шее "
    "(белый с красными полосами, без надписей). Со свалки: ржавая заплатка на правом борту с гвоздями, жестянка-черпак "
    "и бухта верёвки на дне, жестяная латка на лопасти правого весла.",
    "Признак Epic Свалки (D91): одна крупная хромовая деталь — подвесной лодочный мотор-хвост на транце (светлый "
    "хром кожуха цветом в карте, без свечения и неона; нога и винт — хром темнее). Виден сбоку и сзади целиком, "
    "спереди — кожух над кормой. Прочий металл мелкий и тёмный: уключины, гвозди.",
    "Силуэт: сбоку — лодка на двух оранжевых лапах, впереди задранный нос-грудь и шея с головой, сзади — мотор "
    "«хвостиком» вверх и нога с винтом вниз, вёсла-крылья вдоль бортов лопастями назад. Спереди — голова с широким "
    "клювом над кругом-ошейником, острый нос лодки, вёсла по бокам, перепончатые лапы. Сзади — плоский транец, хромовый "
    "мотор, лопасти вёсел.",
    "Морда и эмоция: в покое — важный «капитан»: глаза с белком в светлых гнёздах, веки (Lids) полуприкрыты, клюв "
    "чуть приоткрыт. Нижняя половина клюва — Jaw (раскрывается на «кря», виден розовый язык). Зубов нет.",
    "Ноги: двуногое по шаблону D78 — Thigh (серые «штаны» перьев под днищем) + Shin (оранжевая голень) + Foot "
    "(широкая перепончатая лапа, три пальца, сустав-кругляш); колено назад, как у птиц.",
    "Бег: вперевалку с фазой полёта (2 шага/с), лодка кивает носом, вёсла «гребут воздух»: run_a — гребок (вёсла "
    "вынесены вперёд-вбок, лопасти вертикально и низко), run_b — занос (вёсла назад и вверх, лопасти плашмя). Мотор "
    "покачивается, винт крутится (Prop — процедурно).",
    "Гэг (такт тишины, поза gag; движутся Tail, Prop, WingL/R, Neck, Head, Jaw, Lids): «мотор чихнул» — 1) мотор-хвост "
    "сам откидывается вверх винтом назад и чихает облачком дыма с каплями; 2) утка подскакивает, вёсла-крылья "
    "взлетают «V» над спиной; 3) голова откинута назад, клюв раскрыт «кря!», глаза круглые. Дым и капли — эффект "
    "Puff, в модель не входит; в игре — облачко и звук «чих-кря».",
    "Вид глазами (pov = run_a): EyeCam перед кончиком клюва на высоте глаз — своего тела в кадре нет (D79). "
    "POV_PITCH 9°, POV_LENS 14 мм.",
    "Частей (суставов): Body ← Root; Neck ← Body; Head ← Neck; Jaw ← Head (нижняя половина клюва); Lids ← Head; "
    "WingL/R ← Body (вёсла, шарнир — уключина); Tail ← Body (мотор, шарнир — кронштейн на транце); Prop ← Tail (винт); "
    "ThighL/R ← Body, ShinL/R ← Thigh, FootL/R ← Shin = 15 (в пределе 10–25). Puff — эффект, не часть.",
    "Модерация и оригинальность: людей в лодке нет, черепов, оружия, надписей, номеров, названия на борту, флагов и "
    "логотипов нет; спасательный круг — только белый с красными полосами. Не резиновая уточка: тело — бурая "
    "деревянная лодка, голова кряквы, не жёлтая игрушка; не похож на известных мультяшных уток.",
]
PALETTE = {
    "wood": "9C5B30",  # доски бортов (кольца D39)
    "woodD": "7A4423",  # пояса через один, привальный брус, форштевень
    "woodL": "C08A55",  # пайолы, банки-сиденья
    "bottom": "8A3A2C",  # выцветшая красно-бурая краска днища
    "tar": "33292A",  # смоляной киль
    "rust": "A4532A",  # ржавая заплатка
    "iron": "3A3F48",  # уключины, гвозди
    "tin": "AEB4BC",  # жестянка-черпак, латка на весле
    "rope": "C9AE7A",  # бухта верёвки
    "head": "2F7D4A",  # зелёная голова кряквы (кольца D39)
    "headD": "1F5A35",  # веки
    "headL": "4E9A62",  # гнёзда глаз (v2: темнее, без «очков»)
    "breast": "7B3F2A",  # каштановый низ шеи
    "buoyW": "F4F1EA",  # спасательный круг — белое
    "buoyR": "E0473B",  # спасательный круг — красные полосы
    "beak": "F2C230",  # клюв
    "beakD": "3A2E22",  # ноготок клюва, ноздри
    "oar": "D9C7A4",  # весло (светлое выгоревшее дерево)
    "oarD": "8C6A44",  # рукоять весла
    "leather": "5E4030",  # кожаная обмотка у уключины
    "spec": "3D6FD1",  # синее «зеркальце» на лопасти
    "metalC": "DDE3EA",  # хромированный кожух мотора — признак Epic (D91)
    "metalCD": "7E8896",  # нога мотора, кронштейн, шов (v2: темнее — не «позвоночник»)
    "rubber": "2A282E",  # ручка румпеля, ручка стартера
    "belly": "B9B4AA",  # серые перья бёдер
    "foot": "F08A24",  # лапы
    "footD": "D06A12",  # пальцы, суставы
    "white": "FFFDF4",
    "dark": "231816",
    "glint": "FFFFFF",
    "mouth": "5A1E2A",
    "tongue": "FF8FA3",
    "smoke": "C9CDD3",  # гэг-эффект: дым
    "drop": "6EC3F0",  # гэг-эффект: капли
}
RINGS = {"wood", "head"}

# ── Размеры (стады; K = 1) ────────────────────────────────────────────────────────────────────────────────────
K = 1.0
BODY_C = Vector((0.0, 0.0, 1.5))  # середина корпуса (начало колец D39)
PIVOT = Vector((0.0, 0.1, 1.5))  # точка наклона корпуса
# Лодка в плане (x, y) по привальному брусу: острый нос в −y, плоский транец в +y (против часовой)
HULL = [(0.0, -1.3), (0.42, -0.95), (0.68, -0.45), (0.75, 0.05), (0.7, 0.6), (0.56, 1.12), (-0.56, 1.12),
        (-0.7, 0.6), (-0.75, 0.05), (-0.68, -0.45), (-0.42, -0.95)]
SHEER = [2.26, 2.13, 2.03, 2.0, 2.02, 2.1, 2.1, 2.02, 2.0, 2.03, 2.13]  # высота борта у каждой точки HULL
# Пояса обшивки «внакрой» снизу вверх: (низ, верх, масштаб x, масштаб y, цвет)
STRAKES = [(1.05, 1.27, 0.6, 0.78, "bottom"), (1.25, 1.47, 0.76, 0.86, "woodD"), (1.45, 1.66, 0.88, 0.93, "wood"),
           (1.64, 1.84, 0.96, 0.97, "woodD")]
FLOOR = 1.84  # дно внутри (верх верхнего пояса)
WALL_T = 0.07  # толщина борта над дном
DECK_Y = -0.5  # носовая палуба — от носа до этого y
DECK_Z = 2.1
OARLOCK = (0.8, -0.05, 2.17)  # шарнир весла (x — наружу × сторона)
TRANSOM_Y = 1.12
TILT = Vector((0.0, 1.22, 2.02))  # ось откидывания мотора (кронштейн на транце)
PROP_C = Vector((0.0, 1.63, 1.15))  # центр винта
NECK_BASE = Vector((0.0, -0.78, 2.0))
HEAD_P = Vector((0.0, -0.98, 2.9))  # шея → голова
HEAD_C = Vector((0.0, -1.02, 3.2))
HEAD_R = (0.42, 0.5, 0.4)
EYE_X, EYE_Z, EYE_R, EYE_D = 0.24, 3.3, 0.15, 0.05
LID_MAX = 1 / 3
JAW_HINGE = Vector((0.0, -1.3, 2.98))
BEAK = [(-0.2, -1.28), (0.2, -1.28), (0.25, -1.55), (0.22, -1.8), (0.12, -1.9), (-0.12, -1.9), (-0.22, -1.8),
        (-0.25, -1.55)]  # клюв в плане (x, y)
BUOY_C = Vector((0.0, -0.88, 2.55))  # спасательный круг на шее
BUOY_R = 0.37
EYE_CAM = (0.0, -2.0, 3.28)
POV_PITCH = 9.0
POV_LENS = 14.0

# Ноги: бедро в днище; колено назад
HIP_X, HIP_Y, HIP_Z = 0.32, 0.12, 1.18
THIGH, SHIN = 0.5, 0.62
ANK = 0.12
SOLE_PTS = [(-0.36, -0.12), (0.06, -0.12)]  # (y, z) низа перепонки и пятки от лодыжки
TOE = (-0.36, -0.1)
TOE_YAW = 12.0

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift — подъём корпуса, pitch — наклон (+ нос вниз), neck — наклон шеи (+ вперёд)°, head — (наклон + вниз, поворот,
# крен)°, jaw — раскрытие клюва°, lid — веко, look — взгляд, pupil — зрачок, oars — (разворот наружу, подъём
# лопасти, поворот лопасти вокруг вальька)°, tail — откидывание мотора°, prop — поворот винта°,
# legs — {сторона: (сдвиг лодыжки по y от бедра, высота лодыжки, угол стопы°)}, puff — гэг-эффект «чих»
_STAND = {"L": (0.02, ANK, 0.0), "R": (0.02, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "neck": 0.0, "head": (0.0, 0.0, 4.0), "jaw": 5.0, "lid": 0.24,
             "look": (0.1, -0.1), "pupil": 0.56, "oars": (10.0, 8.0, 0.0), "tail": 0.0, "prop": 0.0,
             "legs": _STAND, "puff": False},
    "run_a": {"lift": -0.04, "pitch": 8.0, "neck": 6.0, "head": (-6.0, 0.0, 0.0), "jaw": 14.0, "lid": 0.0,
              "look": (0.0, 0.1), "pupil": 0.52, "oars": (45.0, -10.0, 0.0), "tail": 8.0, "prop": 40.0,
              "legs": {"R": (-0.42, ANK + 0.02, 18.0), "L": (0.4, 0.22, -38.0)}, "puff": False},
    "run_b": {"lift": 0.1, "pitch": 4.0, "neck": 2.0, "head": (-4.0, 0.0, 0.0), "jaw": 6.0, "lid": 0.0,
              "look": (0.0, 0.1), "pupil": 0.52, "oars": (16.0, 24.0, 70.0), "tail": -4.0, "prop": 100.0,
              "legs": {"R": (0.08, ANK, 0.0), "L": (-0.26, 0.5, 15.0)}, "puff": False},
    # гэг «мотор чихнул»: мотор откинут винтом вверх-назад, вёсла «V», голова назад, клюв «кря», глаза круглые
    "gag": {"lift": 0.06, "pitch": -6.0, "neck": -12.0, "head": (-14.0, 0.0, 0.0), "jaw": 30.0, "lid": 0.0,
            "look": (0.0, 0.45), "pupil": 0.4, "oars": (32.0, 50.0, 70.0), "tail": 55.0, "prop": 20.0,
            "legs": _STAND, "puff": True},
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


def _ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def _rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def _tiers(r, n=6):
    """Ярусы эллипсоида как у C.blob: [(a0, a1, полуширина x, полуглубина y)] от центра."""
    rx, ry, rz = r
    out = []
    for k in range(n):
        a0, a1 = -rz + 2 * rz * k / n, -rz + 2 * rz * (k + 1) / n
        f = max(math.sqrt(max(1 - ((a0 + a1) / 2 / rz) ** 2, 0.0)), 0.42)
        out.append((a0, a1, rx * f, ry * f))
    return out


HEAD_T = _tiers(HEAD_R)


def _front(tiers, c, z):
    """Передняя грань яруса (y) на высоте z."""
    for a0, a1, wx, wy in tiers:
        if a0 <= z - c.z <= a1:
            return c.y - wy
    return c.y - tiers[-1][3]


def _clip(poly, y0, y1):
    """Выпуклый многоугольник (x, y), обрезанный полосой y0 ≤ y ≤ y1."""
    def cut(pts, keep, yv):
        out = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            if keep(p):
                out.append(p)
            if keep(p) != keep(q):
                t = (yv - p[1]) / (q[1] - p[1])
                out.append((p[0] + t * (q[0] - p[0]), yv))
        return out
    return cut(cut(poly, lambda p: p[1] >= y0, y0), lambda p: p[1] <= y1, y1)


def _half_width(y, poly=HULL):
    """Полуширина многоугольника poly на высоте y (наибольший x)."""
    best = 0.0
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        if min(p[1], q[1]) <= y <= max(p[1], q[1]) and p[1] != q[1]:
            t = (y - p[1]) / (q[1] - p[1])
            best = max(best, p[0] + t * (q[0] - p[0]))
    return best


# ── Корпус-лодка ──────────────────────────────────────────────────────────────────────────────────────────────


def _walls(a):
    """Борта над дном: трапеции по каждой стороне HULL до линии борта SHEER, толщина WALL_T внутрь; сверху —
    привальный брус (тёмный), чуть шире борта; у носа — форштевень."""
    n = len(HULL)
    for i in range(n):
        j = (i + 1) % n
        (x0, y0), (x1, y1) = HULL[i], HULL[j]
        z0, z1 = SHEER[i], SHEER[j]
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        m = Matrix.Translation((x0, y0, 0.0)) @ _rz(math.degrees(math.atan2(dy, dx)))
        # левая нормаль стороны смотрит внутрь (обход против часовой); иначе выдавливаем в другую сторону
        nx, ny = -dy / length, dx / length
        inward = nx * -(x0 + x1) / 2 + ny * -(y0 + y1) / 2 > 0
        a0, a1 = (0.0, WALL_T) if inward else (-WALL_T, 0.0)
        pts = [(0.0, FLOOR - 0.04), (length, FLOOR - 0.04), (length, z1), (0.0, z0)]
        a.prism("wood", pts, a0, a1, axis="y", matrix=m, bevel=0)
        C.bar(a, "woodD", (x0, y0, z0 + 0.025 + 0.004 * (i % 2)), (x1, y1, z1 + 0.025 + 0.004 * (i % 2)), 0.12,
              0.06, bevel=0)
    # форштевень: брусок по носу от киля вверх, чуть выше борта
    C.bar(a, "woodD", (0.0, -1.24, 1.08), (0.0, -1.33, 1.75), 0.1, 0.1, bevel=0)
    C.bar(a, "woodD", (0.0, -1.33, 1.72), (0.0, -1.36, 2.36), 0.1, 0.1, bevel=0)


def _body(a):
    for z0, z1, fx, fy, key in STRAKES:
        a.prism(key, [(x * fx, y * fy) for x, y in HULL], z0, z1)
    C.bar(a, "tar", (0.0, -0.95, 1.02), (0.0, 0.85, 1.02), 0.12, 0.1, bevel=0)  # киль
    _walls(a)
    # носовая палуба, из неё растёт шея
    deck = _clip(S._inset(HULL, WALL_T - 0.01), -2.0, DECK_Y)
    a.prism("woodL", deck, FLOOR - 0.02, DECK_Z, bevel=0)
    # пайолы вдоль дна и две банки-сиденья поперёк
    for x in (-0.25, 0.0, 0.25):
        a.box("woodL", x - 0.08, x + 0.08, DECK_Y - 0.02, 0.95, FLOOR - 0.01, FLOOR + 0.025, bevel=0)
    for y in (-0.15, 0.55):
        hw = _half_width(y) - WALL_T * 0.5
        a.box("woodL", -hw, hw, y - 0.12, y + 0.12, 1.9, 1.96, bevel=0)
        a.box("woodD", -0.06, 0.06, y - 0.06, y + 0.06, FLOOR + 0.02, 1.91, bevel=0)  # стойка банки
    # хлам на дне: жестянка-черпак и бухта верёвки
    C.disc(a, "tin", 0.32, 0.18, 0.1, FLOOR + 0.02, 2.04, n=8)
    C.disc(a, "rust", 0.32, 0.18, 0.105, 1.97, 2.0, n=8, bevel=0)
    C.disc(a, "rope", -0.28, 0.88, 0.17, FLOOR + 0.02, 1.93, n=8)
    C.disc(a, "rope", -0.28, 0.88, 0.12, 1.92, 1.99, n=8)
    # ржавая заплатка на правом борту с четырьмя гвоздями
    xs = -_half_width(0.25 / 0.93) * 0.88
    a.box("rust", xs - 0.04, xs + 0.012, 0.02, 0.44, 1.49, 1.65, bevel=0)
    for y in (0.07, 0.39):
        for z in (1.52, 1.61):
            a.box("iron", xs - 0.055, xs - 0.03, y - 0.02, y + 0.02, z - 0.02, z + 0.02, bevel=0)
    # уключины: стойка на брусе и вилка
    for s in (1, -1):
        x, y, z = s * OARLOCK[0], OARLOCK[1], OARLOCK[2]
        x0, x1 = sorted((s * 0.72, s * 0.86))
        a.box("iron", x0, x1, y - 0.07, y + 0.07, 2.02, z - 0.06, bevel=0)
        for dy in (-0.075, 0.075):
            x2, x3 = sorted((x - s * 0.04, x + s * 0.04))
            a.box("iron", x2, x3, y + dy - 0.018, y + dy + 0.018, z - 0.07, z + 0.07, bevel=0)


# ── Шея и голова ──────────────────────────────────────────────────────────────────────────────────────────────


def _neck(a):
    pts = [NECK_BASE + Vector((0.0, 0.0, -0.06)), Vector((0.0, -0.84, 2.38)), Vector((0.0, -0.92, 2.7)),
           Vector((0.0, -0.98, 3.0))]
    C.tube(a, ["breast", "head", "head"], [tuple(p) for p in pts], [0.27, 0.24, 0.22], n=8)
    # спасательный круг — белый ошейник кряквы: восемь отрезков, четыре красные полосы; чуть наклонён вперёд
    m = C.tilt(BUOY_C, "X", 10.0)
    ring = [BUOY_C + Vector((BUOY_R * math.cos(math.radians(22.5 + 45 * k)),
                             BUOY_R * math.sin(math.radians(22.5 + 45 * k)), 0.0)) for k in range(8)]
    for k in range(8):
        p0, p1 = m @ ring[k], m @ ring[(k + 1) % 8]
        d = (p1 - p0).normalized() * 0.03
        C.bar(a, "buoyR" if k % 2 else "buoyW", tuple(p0 - d), tuple(p1 + d), 0.14, 0.13, bevel=0)


def _head(a, p):
    C.blob(a, "head", tuple(HEAD_C), *HEAD_R, n=6)
    y_eye = _front(HEAD_T, HEAD_C, EYE_Z) - 0.02
    for s in (1, -1):
        x = s * EYE_X
        C.disc(a, "headL", x, EYE_Z, EYE_R + 0.04, y_eye - 0.01, y_eye + 0.35, axis="y")  # светлое гнездо глаза
        C.round_eye(a, (x, y_eye - 0.01, EYE_Z), EYE_R, look=p["look"], pupil=p["pupil"], depth=EYE_D)
    # верхняя половина клюва: широкая лопатка, гребень, ноготок, ноздри
    a.prism("beak", BEAK, 3.02, 3.12)
    a.prism("beak", S.octagon(-0.14, 0.14, -1.74, -1.26, 0.05), 3.1, 3.17)
    a.box("beakD", -0.1, 0.1, -1.93, -1.84, 3.05, 3.13, bevel=0)
    for s in (1, -1):
        x0, x1 = sorted((s * 0.05, s * 0.11))
        a.box("beakD", x0, x1, -1.6, -1.53, 3.165, 3.18, bevel=0)
    a.box("mouth", -0.18, 0.18, -1.74, -1.3, 2.99, 3.025, bevel=0)  # пасть — видна, когда клюв раскрыт


def _jaw(a):
    """Нижняя половина клюва (часть Jaw) и язык."""
    lower = [(x * 0.9, -1.3 + (y + 1.3) * 0.94) for x, y in BEAK]
    a.prism("beak", lower, 2.9, 2.98)
    a.box("tongue", -0.1, 0.1, -1.62, -1.36, 2.975, 2.992, bevel=0)


def _clip_above(pts, z0):
    out = []
    for i, pt in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        if pt[1] >= z0:
            out.append(pt)
        if (pt[1] >= z0) != (q[1] >= z0):
            t = (z0 - pt[1]) / (q[1] - pt[1])
            out.append((pt[0] + t * (q[0] - pt[0]), z0))
    return out


def _lids(a, lid):
    """Веки (часть Lids): верхний сегмент по контуру глаза; lid — доля высоты глаза."""
    y = _front(HEAD_T, HEAD_C, EYE_Z) - 0.03
    rl = EYE_R + 0.03
    top = rl * math.cos(math.pi / 8)
    z_low = EYE_Z + min(EYE_R - 2 * EYE_R * lid, top - 0.045)
    for s in (1, -1):
        pts = _clip_above(C.ngon(s * EYE_X, EYE_Z, rl), z_low)
        a.prism("headD", pts, y - EYE_D - 0.05, y + 0.02, axis="y", bevel=0.006)


# ── Вёсла-крылья ──────────────────────────────────────────────────────────────────────────────────────────────

# Лопасть в осях весла: точки (z, y), выдавливание по x (толщина)
BLADE = [(-0.09, 0.8), (0.09, 0.8), (0.17, 0.98), (0.17, 1.44), (0.1, 1.56), (-0.1, 1.56), (-0.17, 1.44),
         (-0.17, 0.98)]


def _oar_m(s, o):
    """Весло в теле: шарнир — уключина; в покое валёк смотрит назад (+y), лопасть вертикальна.
    o = (разворот наружу, подъём, поворот лопасти)."""
    yaw, el, roll = o
    hub = Vector((s * OARLOCK[0], OARLOCK[1], OARLOCK[2]))
    return Matrix.Translation(hub) @ _rz(-s * yaw) @ _rx(el) @ _ry(s * roll)


def _oar(a, s):
    """Весло (часть WingL/R): рукоять, валёк, кожаная обмотка у уключины, лопасть с синим «зеркальцем»."""
    C.disc(a, "oarD", 0.0, 0.0, 0.052, -0.34, -0.16, axis="y")  # рукоять
    C.disc(a, "oar", 0.0, 0.0, 0.042, -0.17, 0.86, axis="y")  # валёк
    C.disc(a, "leather", 0.0, 0.0, 0.056, -0.1, 0.1, axis="y", bevel=0)
    a.prism("oar", BLADE, -0.028, 0.028, axis="x")
    for f in (1, -1):  # «зеркальце» кряквы на обеих сторонах лопасти: синяя полоса между белыми каёмками
        x0, x1 = sorted((f * 0.026, f * 0.042))
        a.box("spec", x0, x1, 1.12, 1.32, -0.155, 0.155, bevel=0)
        for y0 in (1.07, 1.32):
            a.box("white", x0, x1, y0, y0 + 0.05, -0.155, 0.155, bevel=0)
    if s < 0:  # правое весло со свалки: жестяная латка у кончика лопасти
        for f in (1, -1):
            x0, x1 = sorted((f * 0.026, f * 0.045))
            a.box("tin", x0, x1, 1.4, 1.52, -0.02, 0.13, bevel=0)


# ── Мотор-хвост и винт ────────────────────────────────────────────────────────────────────────────────────────


def _motor(a):
    """Подвесной мотор (часть Tail, хром — признак Epic): кронштейн на транце, кожух ярусами, румпель внутрь лодки,
    нога вниз за транцем, антикавитационная плита, редуктор, плавник."""
    a.box("metalCD", -0.1, 0.1, TRANSOM_Y + 0.02, 1.3, 1.86, 2.08, bevel=0)  # кронштейн
    # v2: кожух крупнее — хром читается издали
    a.prism("metalC", S.octagon(-0.29, 0.29, 1.12, 1.7, 0.12), 2.02, 2.24)  # кожух — нижний ярус
    a.prism("metalCD", S.octagon(-0.302, 0.302, 1.108, 1.712, 0.12), 2.22, 2.27, bevel=0)  # шов кожуха
    a.prism("metalC", S.octagon(-0.28, 0.28, 1.13, 1.69, 0.12), 2.26, 2.42)
    a.prism("metalC", S.octagon(-0.22, 0.22, 1.19, 1.63, 0.09), 2.4, 2.53)  # крышка
    a.box("rubber", -0.08, 0.08, 1.5, 1.56, 2.52, 2.57, bevel=0)  # ручка стартера
    for s in (1, -1):  # воздухозаборник — три щели на боку
        x0, x1 = sorted((s * 0.275, s * 0.295))
        for k in range(3):
            y = 1.3 + k * 0.09
            a.box("rubber", x0, x1, y, y + 0.05, 2.32, 2.36, bevel=0)
    # румпель — короткий, вверх-вперёд: при откинутом моторе не уходит в дно
    C.bar(a, "metalCD", (0.0, 1.16, 2.14), (0.0, 0.98, 2.24), 0.06, 0.06, bevel=0)
    C.bar(a, "rubber", (0.0, 1.02, 2.22), (0.0, 0.86, 2.31), 0.085, 0.085, bevel=0)
    a.box("metalCD", -0.07, 0.07, 1.31, 1.49, 1.2, 2.06, bevel=0)  # нога
    a.box("metalC", -0.17, 0.17, 1.26, 1.6, 1.3, 1.34, bevel=0)  # антикавитационная плита
    C.disc(a, "metalCD", 0.0, PROP_C.z, 0.085, 1.24, PROP_C.y - 0.03, n=8, axis="y")  # редуктор
    a.box("metalCD", -0.025, 0.025, 1.34, 1.5, 0.96, 1.08, bevel=0)  # плавник


PROP_M = _rz(90.0)  # оси винта: его x — ось вращения (вдоль y сцены, назад), clips_rig крутит wheel вокруг x детали


def _prop(a, spin):
    """Трёхлопастный винт (часть Prop) вокруг своей оси x (= +y сцены, назад)."""
    C.disc(a, "metalCD", 0.0, 0.0, 0.06, -0.03, 0.09, n=8, axis="x")
    for k in range(3):
        m = _rx(spin + 120 * k) @ _ry(22.0)
        a.box("metalC", -0.025, 0.025, 0.04, 0.22, -0.075, 0.075, bevel=0, matrix=m)


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _ik(hip, ankle, l1, l2, pole_y):
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    aa = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - aa * aa, 0.0))
    pole = Vector((0.0, pole_y, 0.0))
    pole = (pole - dn * pole.dot(dn)).normalized()
    return hip + dn * aa + pole * h, ankle


def _seg(p0, p1):
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def _thigh(a, length):
    a.prism("belly", S.octagon(-0.2, 0.2, -0.2, 0.2, 0.07), -length * 0.7, 0.05)
    a.prism("belly", S.octagon(-0.14, 0.14, -0.14, 0.14, 0.05), -length + 0.04, -length * 0.66)


def _shin(a, length):
    C.ball(a, "footD", (0.0, 0.0, 0.0), 0.09, n=3)
    a.prism("foot", S.octagon(-0.065, 0.065, -0.065, 0.065, 0.022), -length + 0.03, -0.02)


def _foot(a):
    """Перепончатая лапа: сустав-кругляш, широкая перепонка, три пальца поверх неё; низ — на z = −0.12."""
    C.ball(a, "footD", (0.0, 0.0, 0.0), 0.08, n=3)
    web = [(-0.07, 0.05), (0.07, 0.05), (0.25, -0.28), (0.16, -0.37), (-0.16, -0.37), (-0.25, -0.28)]
    a.prism("foot", web, -0.12, -0.08, bevel=0)
    for k in (-1, 0, 1):
        C.bar(a, "footD", (k * 0.02, -0.02, -0.06), (k * 0.19, -0.33 + abs(k) * 0.02, -0.06), 0.06, 0.05,
              bevel=0)
    C.bar(a, "footD", (0.0, -0.02, -0.08), (0.0, 0.1, -0.08), 0.07, 0.06, bevel=0)  # пятка


# ── Гэг-эффект ────────────────────────────────────────────────────────────────────────────────────────────────


def _puff(a, prop, top):
    """«Чих» мотора (в игре — облачко Puffs и капли): три клуба дыма над винтом и капли с винта вниз."""
    prop, top = Vector(prop), Vector(top)
    for (dx, dy, dz), r in (((0.0, 0.12, 0.2), 0.16), ((0.12, 0.25, 0.42), 0.13), ((-0.08, 0.32, 0.62), 0.1)):
        C.blob(a, "smoke", tuple(prop + Vector((dx, dy, dz))), r, r, r * 0.85, n=3)
    for dx, dy, dz in ((0.12, 0.08, -0.25), (-0.1, 0.15, -0.45), (0.04, 0.02, -0.65)):
        c = prop + Vector((dx, dy, dz))
        C.disc(a, "drop", c.x, c.y, 0.04, c.z - 0.06, c.z + 0.06, n=6, bevel=0)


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
    if p["lid"] > LID_MAX + 1e-6:
        raise ValueError(f"{ID}: веко {p['lid']} в позе {pose!r} больше {LID_MAX:.2f}")
    col = _collection()
    mb = Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(PIVOT, "X", p["pitch"])
    mn = mb @ C.tilt(NECK_BASE, "X", p["neck"])
    hp, hy, hr = p["head"]
    mh = mn @ C.tilt(HEAD_P, "X", hp) @ C.tilt(HEAD_P, "Z", hy) @ C.tilt(HEAD_P, "Y", hr)
    mt = mb @ C.tilt(TILT, "X", p["tail"])
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((s * HIP_X, HIP_Y + dy, az)), THIGH, SHIN, 1.0)  # колено назад
        chains[side] = (s, hip, knee, ankle, phi)

    def foot_m(s, phi):
        return Matrix.Rotation(math.radians(s * TOE_YAW), 4, "Z") @ _rx(-phi)

    ground = min((ankle + foot_m(s, phi) @ Vector((0.0, y, z))).z
                 for s, _, _, ankle, phi in chains.values() for y, z in SOLE_PTS)
    g = Matrix.Scale(K, 4) @ Matrix.Translation((0.0, 0.0, -ground))
    arts = []

    def add(name, transform, fn, *args):
        a = _part(name, transform)
        fn(a, *args)
        arts.append(a)

    add("Body", g @ mb, _body)
    add("Neck", g @ mn, _neck)
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    add("Lids", g @ mh, _lids, p["lid"])
    for side, s in (("L", 1), ("R", -1)):
        add("Wing" + side, g @ mb @ _oar_m(s, p["oars"]), _oar, s)
    add("Tail", g @ mt, _motor)
    add("Prop", g @ mt @ Matrix.Translation(PROP_C) @ PROP_M, _prop, p["prop"])

    joints = []
    for side, (s, hip, knee, ankle, phi) in chains.items():
        fm = foot_m(s, phi)
        add("Thigh" + side, g @ _seg(hip, knee), _thigh, THIGH)
        add("Shin" + side, g @ _seg(knee, ankle), _shin, SHIN)
        add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                   (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]
    model_parts = len(arts)
    if p["puff"]:
        add("Puff", g, _puff, tuple(mt @ PROP_C), tuple(mt @ Vector((0.0, 1.4, 2.46))))  # гэг-эффект, не часть

    objects = [C.finish(a, col) for a in arts]
    eye = tuple(g @ mh @ Vector(EYE_CAM))
    tris = sum(a.stats["tris"] for a in arts if not a.name.endswith("_Puff"))
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": model_parts}}


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ──────────────────────
# Шарниры — точки, вокруг которых модуль сам поворачивает деталь («local», в осях Art.transform детали): корпус —
# PIVOT, шея — NECK_BASE, голова — HEAD_P, нижняя половина клюва — JAW_HINGE, мотор — TILT (кронштейн на транце),
# вёсла — уключина (начало осей детали), винт — его центр (начало осей; ось вращения — x детали, PROP_M). Веки — «in».
# Ноги — по именам и суставам hip_* / knee_* / ankle_* (build.py сам). Puff — гэг-эффект, в idle не строится.
PROD_SPEC = {
    "eye_part": "Head",  # EyeCam перед кончиком клюва — едет с головой
    # весло-крыло: отвод наружу вокруг вертикали с подъёмом лопасти (ось наклонена внутрь от z); у правого весла ось
    # зеркальна, чтобы при wing > 0 оба весла уходили наружу-вверх (clips_rig: поворот −сторона × wing вокруг hinge)
    "hinge": {"WingL": (-0.45, 0.0, 0.89), "WingR": (0.45, 0.0, 0.89)},
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: tuple(m.PIVOT)), "spine"),
        "Neck": ("Body", "sway", ("local", lambda m: tuple(m.NECK_BASE)), "neck"),
        "Head": ("Neck", "head", ("local", lambda m: tuple(m.HEAD_P)), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: tuple(m.JAW_HINGE)), None),  # нижняя половина клюва
        "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),
        "WingL": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # весло, шарнир — уключина
        "WingR": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: tuple(m.TILT)), "tail"),  # хромовый мотор на кронштейне
        "Prop": ("Tail", "wheel", ("local", lambda m: (0.0, 0.0, 0.0)), None),  # винт крутится вокруг своей оси x
    },
}
