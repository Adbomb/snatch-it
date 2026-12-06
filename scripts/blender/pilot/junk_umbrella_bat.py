"""Концепт Э3, зона 1 «Свалка», пачка 3 (D78): «Зонт-летучая мышь» (JunkUmbrellaBat, Rare) — двуногое.

Что делает: строит в текущей сцене Blender черновую модель существа в стиле D39 в одной из поз (idle, run_a, run_b,
pov, gag — фирменный жест в такте тишины перед раскрытием) и отдаёт суставы ног для разметки скелета и точку EyeCam.
Идея (docs/MONSTER_PLAN.md §4, Rare зоны 1): пушистая летучая мышь-крылан (круглое тельце, большая голова, круглые
уши, нос-пятачок, золотистый воротник), у которой крылья — половинки купола старого сломанного зонта: спицы из
шарнира на плече — «пальцы» крыла, между ними клинья красной ткани в белый горошек с фестонами по краю (v3, D89),
на концах спиц — наконечники; хвост — деревянная ручка-крючок зонта с латунным кольцом, свисает между лап «J». На правом крыле одна спица
погнута и торчит, угол ткани оторван, дырка заклеена серебристым скотчем — зонт со свалки. Не вампир: ни клыков,
ни плаща, ни тёмной палитры; морда добрая и любопытная.
Гэг «вывернуло ветром» (такт тишины, поза gag): крылья-зонт рывком выворачивает вверх чашей (изнанка светлая),
уши сдуло назад, хвост-ручку подбросило, глаза круглые, рот «о» — мышь замирает в изумлении.

Части — отдельные объекты (шаблон D78, имена MONSTER_PIPELINE §4): Body, Head, Jaw, Lids, EarL, EarR, WingL, WingR,
WingTipL, WingTipR (внешняя половина крыла складывается на внутреннюю, как веер), Tail + ноги 2 × (Thigh + Shin +
Foot) = 17. Колено — двухзвенная IK от бедра к лодыжке в плоскости y–z, сгиб назад (у летучих мышей колени назад).
Крыло жёсткое: поза — поворот вокруг шарнира плеча (WING_HUB) и складывание половинки вокруг оси, поперечной крылу.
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

# Фаски в концепте — только на крупных деталях (как у пачки 2): в модели фасок нет, счёт треугольников близок к модели
BEVEL_MIN = 0.9
_PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


ID = "JunkUmbrellaBat"
NAME_RU = "Зонт-летучая мышь"
RARITY = "Rare"
ZONE = 1
NOTES = [
    "Идея: «зверь + хлам» — пушистый крылан, у которого крылья — половинки купола старого зонта: спицы расходятся "
    "веером из шарнира на плече (как кости крыла), между ними клинья красной ткани в белый горошек с фестонами (v3, D89; "
    "было синий / горчичный), на концах спиц — наконечники; хвост — деревянная ручка-крючок с латунным кольцом: "
    "короткий стержень свисает между лап и загнут «J» вбок-вперёд, кончик круглый, до пола не достаёт. Правое крыло со свалки: одна "
    "спица погнута и торчит, угол ткани оторван, рядом полоска серебристого скотча.",
    "Силуэт: спереди — круглая голова с двумя большими круглыми ушами на круглом тельце, по бокам — сложенные веером "
    "крылья-зонт; сбоку — веер крыла с фестонами и крючок ручки за коленями; сзади — веера крыльев и крючок «J» между лап.",
    "Морда и эмоция: добрая и любопытная — большие глаза с белками в светлых гнёздах, веки (Lids), пятачок с двумя "
    "ноздрями на светлой мордочке, улыбка, подбородок-челюсть (Jaw) открывает рот с розовым языком; румянец. Клыков "
    "и зубов нет. Золотистый воротник на шее — как у настоящих крыланов.",
    "Ноги: двуногое по шаблону D78 — Thigh (пушистое бедро) + Shin (тонкая голень) + Foot (три круглых пальца вперёд, "
    "пятка назад, без когтей); колено назад, как у летучих мышей.",
    "Бег: вперевалку с фазой полёта (2 шага/с), крылья приоткрыты назад для равновесия, уши отдуты назад; run_a — "
    "контакт, run_b — перенос, хвост-ручка болтается.",
    "Гэг (такт тишины, поза gag; движутся WingL/R, WingTipL/R, EarL/R, Jaw, Tail): «вывернуло ветром» — крылья-зонт "
    "рывком выворачивает вверх чашей светлой изнанкой наружу, уши сдуло назад, ручку-хвост подбросило, глаза "
    "круглые, рот «о». Без свечения и вспышек (D79/D80); ветер и хлопок — эффекты игры.",
    "Вид глазами (pov = run_a): EyeCam на высоте глаз, впереди пятачка — своего тела в кадре нет (чистый экран D79). "
    "POV_PITCH 9°, POV_LENS 14 мм.",
    "Частей (суставов): Body, Head, Jaw, Lids, EarL/R, WingL/R, WingTipL/R, Tail + ноги 2 × 3 = 17 (в пределе 10–25).",
    "Модерация и оригинальность: людей, черепов, оружия, надписей и логотипов нет; не вампир (нет клыков, плаща, "
    "красно-чёрной гаммы); спицы с тканью, без «пальцев с когтями»; не похож на известных мультяшных летучих мышей.",
]
PALETTE = {
    "fur": "6E5248",  # шерсть тельца и головы (кольца D39)
    "furD": "543D35",  # бёдра, нижние ярусы, внешняя сторона ушей
    "belly": "B8957A",  # брюшко
    "mane": "D9A65A",  # золотистый воротник крылана
    "face": "C9A585",  # мордочка и гнёзда глаз
    "earIn": "F2A3AC",  # внутренняя сторона ушей
    "nose": "E57D8F",  # пятачок
    # v3 (D89): ткань — красная в белый горошек (было синий / горчичный через один); клинья через один чуть темнее
    "canA": "D8363B",  # ткань зонта — красный клин (кольца D39)
    "canB": "C32B33",  # ткань зонта — соседний клин темнее
    "canAL": "F3B3AE",  # изнанка (видна в гэге)
    "canBL": "EDA5A1",
    "dot": "FFF7EE",  # горошек — мелкие накладки на ткани (в модели уходят в карту цвета)
    "metal": "4A505B",  # спицы и шарнир
    "metalL": "C3CAD4",  # наконечники спиц, втулка шарнира
    "metalB": "C8A044",  # латунное кольцо на ручке (металлический отлив ck.finish)
    "tape": "BCC2CB",  # скотч на дырке
    "wood": "8A5A2C",  # ручка-крюк
    "skin": "8E6B62",  # голени и стопы
    "skinD": "6F504A",  # суставы ног
    "white": "FFFDF4",
    "dark": "231816",
    "glint": "FFFFFF",
    "mouth": "5A1E2A",
    "tongue": "FF8FA3",
    "cheek": "FF9C9C",
}
RINGS = {"fur", "belly", "canA", "canB"}

# ── Размеры (единицы модели; в сцену всё идёт с масштабом K) ──────────────────────────────────────────────────
K = 1.0
BODY_C = Vector((0.0, 0.05, 1.9))  # центр тельца (эллипсоид ярусами)
BODY_R = (0.85, 0.75, 0.82)
HEAD_C = Vector((0.0, -0.1, 3.0))
HEAD_R = (0.8, 0.66, 0.6)
NECK = Vector((0.0, -0.05, 2.55))  # точка поворота головы
PIVOT = Vector((0.0, 0.05, 1.6))  # точка наклона тельца
EYE_X, EYE_Z, EYE_R, EYE_D = 0.3, 3.08, 0.2, 0.05
LID_MAX = 1 / 3
MUZZLE_Z, MUZZLE_R, MUZZLE_SY = 2.8, 0.3, 0.7
NOSE_Z = 2.9
JAW_HINGE = Vector((0.0, -0.55, 2.6))
EAR_BASE = (0.42, -0.02, 3.42)  # x — наружу ×сторона
EAR_PTS = [(-0.28, 0.0), (0.28, 0.0), (0.33, 0.32), (0.26, 0.62), (0.1, 0.82), (-0.1, 0.82), (-0.26, 0.62),
           (-0.33, 0.32)]  # (x, z) — круглое ухо крылана, верх скруглён
WING_HUB = (0.78, 0.12, 2.5)  # шарнир крыла на плече (x — наружу ×сторона)
RIB_L = 1.6  # длина спицы
RIBS = (0.0, 24.0, 48.0, 72.0, 96.0)  # углы спиц веера от первой (вниз); 0–2 — WingL/R, 3–4 — WingTipL/R
SCALLOP = 0.8  # фестон: середина края клина на такой доле длины спицы
TIP_LIFT = 0.1  # внешняя половина крыла лежит над внутренней (без совпадающих граней и выше горошка)
TAIL_C = Vector((0.0, 0.55, 1.3))  # корень ручки-хвоста (низ спины)
TAIL_CURL = (0.85, -0.53)  # v3 (D89): куда загнут крючок (вбок влево и вперёд; позади колен, их не задевает)
POV_PITCH = 9.0
POV_LENS = 14.0

# Ноги: бедро внутри низа тельца; колено назад
HIP_X, HIP_Y, HIP_Z = 0.4, 0.12, 1.22
THIGH, SHIN = 0.6, 0.66
ANK = 0.11
SOLE_PTS = [(-0.34, -0.11), (0.16, -0.11)]  # (y, z) низа пальцев и пятки от лодыжки
TOE = (-0.32, -0.07)
TOE_YAW = 10.0

# ── Позы ──────────────────────────────────────────────────────────────────────────────────────────────────────
# lift — подъём тельца, pitch — наклон (+ вперёд), yaw — поворот к камере°, head — (наклон, поворот, крен)°,
# jaw — раскрытие рта°, lid — веко, look — взгляд, pupil — размер зрачка, ears — (назад°, наружу°),
# wings — (взмах назад°, разворот плоскости°, подъём наружу°, сложено°), tail — взмах ручки°,
# legs — {сторона: (сдвиг лодыжки по y от бедра, высота лодыжки, угол стопы°)}
_STAND = {"L": (0.02, ANK, 0.0), "R": (0.02, ANK, 0.0)}
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "yaw": 0.0, "head": (0.0, 0.0, 6.0), "jaw": 0.0, "lid": 0.12,
             "look": (0.1, -0.1), "pupil": 0.58, "ears": (0.0, 14.0), "wings": (-4.0, 34.0, 12.0, 48.0), "tail": 0.0,
             "legs": _STAND},
    "run_a": {"lift": -0.04, "pitch": 10.0, "yaw": 0.0, "head": (-8.0, 0.0, 0.0), "jaw": 16.0, "lid": 0.0,
              "look": (0.0, 0.1), "pupil": 0.55, "ears": (28.0, 20.0), "wings": (40.0, 10.0, 55.0, 24.0),
              "tail": 18.0, "legs": {"R": (-0.42, ANK + 0.02, 18.0), "L": (0.4, 0.2, -38.0)}},
    "run_b": {"lift": 0.1, "pitch": 6.0, "yaw": 0.0, "head": (-5.0, 0.0, 0.0), "jaw": 8.0, "lid": 0.0,
              "look": (0.0, 0.1), "pupil": 0.55, "ears": (18.0, 16.0), "wings": (25.0, 8.0, 32.0, 32.0),
              "tail": -12.0, "legs": {"R": (0.08, ANK, 0.0), "L": (-0.26, 0.5, 15.0)}},
    # гэг: крылья вывернуло вверх чашей (изнанкой наружу), уши сдуло назад, рот «о», глаза круглые и вверх
    "gag": {"lift": 0.02, "pitch": -5.0, "yaw": 16.0, "head": (-10.0, 0.0, 0.0), "jaw": 26.0, "lid": 0.0,
            "look": (0.0, 0.6), "pupil": 0.42, "ears": (42.0, 26.0), "wings": (0.0, 80.0, 118.0, 14.0),
            "tail": 28.0, "legs": _STAND},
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


BODY_T = _tiers(BODY_R)
HEAD_T = _tiers(HEAD_R)


def _front(tiers, c, z):
    """Передняя грань яруса (y) на высоте z."""
    for a0, a1, wx, wy in tiers:
        if a0 <= z - c.z <= a1:
            return c.y - wy
    return c.y - tiers[-1][3]


# ── Тельце и голова ───────────────────────────────────────────────────────────────────────────────────────────


def _body(a):
    C.blob(a, "fur", tuple(BODY_C), *BODY_R, n=6)
    # брюшко ступенями по передним граням ярусов (D39), без нижнего и верхнего ярусов
    for a0, a1, wx, wy in BODY_T[1:4]:
        cut = min(wx, wy) * 0.38
        hw = min(0.46, wx - cut - 0.04)
        y = BODY_C.y - wy
        a.box("belly", -hw, hw, y - 0.05, y + 0.2, BODY_C.z + a0 + 0.004, BODY_C.z + a1 + 0.004, bevel=0)
    # золотистый воротник крылана — два яруса меха на шее
    a.prism("mane", S.octagon(-0.78, 0.78, -0.66, 0.72, 0.26), 2.4, 2.62)
    a.prism("mane", S.octagon(-0.66, 0.66, -0.58, 0.64, 0.22), 2.6, 2.76)


def _head(a, p):
    C.blob(a, "fur", tuple(HEAD_C), *HEAD_R, n=6)
    y_eye = _front(HEAD_T, HEAD_C, EYE_Z) - 0.02
    for s in (1, -1):
        x = s * EYE_X
        C.disc(a, "face", x, EYE_Z, EYE_R + 0.07, y_eye - 0.01, y_eye + 0.4, axis="y")  # светлое гнездо глаза
        C.round_eye(a, (x, y_eye - 0.01, EYE_Z), EYE_R, look=p["look"], pupil=p["pupil"], depth=EYE_D)
        yc = _front(HEAD_T, HEAD_C, 2.78)
        a.box("cheek", s * 0.4, s * 0.56, yc - 0.02, yc + 0.03, 2.72, 2.82, bevel=0)
    # мордочка: светлый выступ, на нём пятачок с ноздрями и улыбка
    y_m = _front(HEAD_T, HEAD_C, MUZZLE_Z)
    mf = y_m - 0.15  # передняя грань мордочки
    C.disc(a, "face", 0.0, MUZZLE_Z, MUZZLE_R, mf, y_m + 0.2, axis="y", sy=MUZZLE_SY)
    C.disc(a, "nose", 0.0, NOSE_Z, 0.13, mf - 0.07, mf + 0.04, axis="y", sy=0.72, bevel=0.01)
    for s in (1, -1):
        a.box("dark", s * 0.03, s * 0.08, mf - 0.085, mf - 0.06, NOSE_Z - 0.02, NOSE_Z + 0.03, bevel=0)
    # улыбка: тёмный полумесяц под пятачком (верх ровный, низ дугой)
    smile = [(-0.15, 2.72), (0.15, 2.72), (0.11, 2.67), (0.04, 2.645), (-0.04, 2.645), (-0.11, 2.67)]
    a.prism("mouth", smile, mf - 0.02, mf + 0.04, axis="y", bevel=0)
    # глотка за подбородком — видна, когда челюсть опускается
    a.box("mouth", -0.16, 0.16, mf + 0.02, mf + 0.3, 2.47, 2.66, bevel=0)


def _jaw(a):
    """Подбородок (часть Jaw) под мордочкой; на его верхней грани язык — виден, когда рот открыт."""
    mf = _front(HEAD_T, HEAD_C, MUZZLE_Z) - 0.15
    a.prism("face", S.octagon(-0.2, 0.2, mf + 0.02, mf + 0.34, 0.07), 2.46, 2.6)
    a.box("tongue", -0.1, 0.1, mf + 0.05, mf + 0.22, 2.6, 2.62, bevel=0)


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
    """Веки (часть Lids): верхний сегмент по контуру глаза — тонкая дуга шерсти в покое."""
    y = _front(HEAD_T, HEAD_C, EYE_Z) - 0.03
    rl = EYE_R + 0.03
    top = rl * math.cos(math.pi / 8)
    z_low = EYE_Z + min(EYE_R - 2 * EYE_R * lid, top - 0.045)
    for s in (1, -1):
        pts = _clip_above(C.ngon(s * EYE_X, EYE_Z, rl), z_low)
        a.prism("furD", pts, y - EYE_D - 0.05, y + 0.02, axis="y", bevel=0.006)


def _ear(a, s):
    """Ухо крылана: круглый лист шерсти и розовая серединка спереди ступенью."""
    bx, by, bz = s * EAR_BASE[0], EAR_BASE[1], EAR_BASE[2]
    out = [(bx + x, bz + z) for x, z in EAR_PTS]
    a.prism("furD", out, by - 0.07, by + 0.07, axis="y")
    inner = [(bx + x * 0.62, bz + 0.1 + z * 0.7) for x, z in EAR_PTS]
    a.prism("earIn", inner, by - 0.11, by - 0.05, axis="y", bevel=0)


# ── Крыло-зонт ────────────────────────────────────────────────────────────────────────────────────────────────


def _wing_basis(s):
    """Локальные оси крыла: x — первая спица (вниз), y — назад (куда раскрывается веер), z — наружу (нормаль)."""
    return Matrix(((0, 0, s, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))


def _wing_m(s, w):
    """Крыло в теле: шарнир на плече, взмах назад, разворот плоскости, подъём наружу (w = позы wings)."""
    sweep, turn, lift, _ = w
    hub = Vector((s * WING_HUB[0], WING_HUB[1], WING_HUB[2]))
    rot = (Matrix.Rotation(math.radians(-s * lift), 4, "Y") @ Matrix.Rotation(math.radians(-s * turn), 4, "Z")
           @ _rx(sweep))
    return Matrix.Translation(hub) @ rot @ _wing_basis(s)


def _tip(ang, length=RIB_L):
    r = math.radians(ang)
    return (length * math.cos(r), length * math.sin(r))


# Горошек клина: (доля длины спицы, доля угла клина) — середина у шарнира и два ближе к краю
DOTS = ((0.42, 0.5), (0.7, 0.27), (0.7, 0.73))
DOT_R = 0.065


def _panel(a, keys, ang0, ang1, end1=None, dots=DOTS):
    """Клин ткани между спицами ang0 и ang1 (локальная плоскость крыла): два треугольника с фестоном посередине
    края; снаружи ткань, изнанка светлее — ступенью внутрь. end1 — свой конец второй стороны (оторванный угол).
    dots — белый горошек на лицевой стороне (тонкие накладки)."""
    for fr, fa in dots:
        x, y = _tip(ang0 + (ang1 - ang0) * fa, RIB_L * fr)
        C.disc(a, "dot", x, y, DOT_R, 0.024, 0.04, n=8, bevel=0)
    t0 = _tip(ang0)
    t1 = end1 or _tip(ang1)
    mid = _tip((ang0 + ang1) / 2, RIB_L * SCALLOP)
    outer, inner = keys
    for tri in (((0.0, 0.0), t0, mid), ((0.0, 0.0), mid, t1)):
        a.prism(outer, list(tri), -0.025, 0.025, bevel=0)
        sm = [(x * 0.95, y * 0.95) for x, y in tri]
        a.prism(inner, sm, -0.055, -0.02, bevel=0)


def _rib(a, ang, length=RIB_L, start=(0.0, 0.0), cap=True):
    """Спица — брусок по лучу ang от start; на конце наконечник."""
    m = Matrix.Translation((start[0], start[1], 0.0)) @ _rz(ang)
    a.box("metal", 0.0, length, -0.035, 0.035, -0.06, 0.06, bevel=0, matrix=m)
    if cap:
        a.box("metalL", length - 0.04, length + 0.08, -0.055, 0.055, -0.07, 0.07, bevel=0, matrix=m)


PANEL_KEYS = (("canA", "canAL"), ("canB", "canBL"))


def _wing_inner(a, s):
    """Внутренняя половина (WingL/R): шарнир, спицы 0–2, клинья 0–1."""
    C.disc(a, "metalL", 0.0, 0.0, 0.14, -0.09, 0.1, n=8)  # втулка шарнира
    C.disc(a, "metal", 0.0, 0.0, 0.07, 0.1, 0.16, n=6)
    for k in range(2):
        taped = s < 0 and k == 0  # под скотчем горошка нет
        _panel(a, PANEL_KEYS[k % 2], RIBS[k], RIBS[k + 1], dots=DOTS[:1] if taped else DOTS)
    for ang in RIBS[:3]:
        _rib(a, ang)
    if s < 0:  # правое крыло со свалки: полоска скотча на клине
        m = _rz((RIBS[0] + RIBS[1]) / 2) @ Matrix.Translation((0.95, 0.0, 0.0)) @ _rz(70.0)
        a.box("tape", -0.22, 0.22, -0.075, 0.075, 0.025, 0.045, bevel=0, matrix=m)


BROKEN_AT = 0.6  # спица 4 правого крыла погнута на этой доле длины
BROKEN_ANG = 34.0


def _wing_outer(a, s):
    """Внешняя половина (WingTipL/R): клинья 2–3, спицы 3–4; в покое сложена на внутреннюю (поворот вокруг шарнира).
    У правого крыла спица 4 погнута наружу, угол ткани оторван."""
    _panel(a, PANEL_KEYS[0], RIBS[2], RIBS[3])
    _rib(a, RIBS[3])
    if s > 0:
        _panel(a, PANEL_KEYS[1], RIBS[3], RIBS[4])
        _rib(a, RIBS[4])
    else:
        kink = _tip(RIBS[4], RIB_L * BROKEN_AT)
        _panel(a, PANEL_KEYS[1], RIBS[3], RIBS[4], end1=kink, dots=DOTS[:2])  # у оторванного угла горошка нет
        _rib(a, RIBS[4], RIB_L * BROKEN_AT, cap=False)
        _rib(a, RIBS[4] + BROKEN_ANG, RIB_L * 0.42, start=kink)


# ── Хвост-ручка ───────────────────────────────────────────────────────────────────────────────────────────────


def _tail(a):
    """Ручка-крючок зонта (v3, D89): латунное кольцо у корня, короткий деревянный стержень вниз между лап и явный
    изгиб «J» — крючок загнут вперёд-вбок (TAIL_CURL), кончик закруглён шаром; низ крючка выше колен, не до пола.
    (v2 — стержень назад-вверх, сзади брусок на пояснице; v1 — прямой стержень вниз.)"""
    d = Vector((TAIL_CURL[0], TAIL_CURL[1], 0.0)).normalized()
    top = Vector((0.0, 0.82, 0.86))  # начало изгиба
    r = 0.18
    c = top + d * r  # центр дуги: крючок идёт вниз, огибает и поднимается кончиком вперёд-вбок
    arc = [c + r * (-d * math.cos(math.radians(t)) - Vector((0.0, 0.0, 1.0)) * math.sin(math.radians(t)))
           for t in (0, 50, 95, 140, 185)]
    pts = [TAIL_C, Vector((0.0, 0.7, 1.1)), Vector((0.0, 0.78, 0.98))] + arc
    keys = ["metalB", "wood"] + ["wood"] * (len(pts) - 3)
    radii = [0.11] + [0.078] * (len(pts) - 2)
    C.tube(a, keys, pts, radii, n=8)
    C.ball(a, "wood", tuple(arc[-1]), 0.09, n=3)  # круглый кончик крючка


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
    a.prism("furD", S.octagon(-0.22, 0.22, -0.22, 0.22, 0.08), -length * 0.62, 0.05)
    a.prism("fur", S.octagon(-0.15, 0.15, -0.15, 0.15, 0.05), -length + 0.04, -length * 0.57)


def _shin(a, length):
    C.ball(a, "skinD", (0.0, 0.0, 0.0), 0.1, n=3)
    a.prism("skin", S.octagon(-0.07, 0.07, -0.07, 0.07, 0.024), -length + 0.03, -0.02)


def _foot(a):
    """Лапка: сустав-кругляш, три круглых пальца вперёд и пятка назад; низ — на z = −0.11."""
    C.ball(a, "skinD", (0.0, 0.0, 0.0), 0.09, n=3)
    for k in (-1, 0, 1):
        C.bar(a, "skin", (k * 0.04, -0.02, -0.065), (k * 0.13, -0.27 + abs(k) * 0.04, -0.065), 0.1, 0.09,
              bevel=0.008)
        C.disc(a, "skinD", k * 0.13, -0.065, 0.055, -0.33 + abs(k) * 0.04, -0.27 + abs(k) * 0.04, n=6, axis="y",
               bevel=0)
    C.bar(a, "skin", (0.0, 0.0, -0.065), (0.0, 0.16, -0.065), 0.1, 0.09, bevel=0.008)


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
    mb = (Matrix.Translation((0.0, 0.0, p["lift"])) @ C.tilt(PIVOT, "Z", p["yaw"])
          @ C.tilt(PIVOT, "X", p["pitch"]))
    hp, hy, hr = p["head"]
    mh = mb @ C.tilt(NECK, "X", hp) @ C.tilt(NECK, "Z", hy) @ C.tilt(NECK, "Y", hr)
    chains = {}
    for side, s in (("L", 1), ("R", -1)):
        dy, az, phi = p["legs"][side]
        hip = mb @ Vector((s * HIP_X, HIP_Y, HIP_Z))
        knee, ankle = _ik(hip, Vector((s * HIP_X, HIP_Y + dy, az)), THIGH, SHIN, 1.0)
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
    add("Head", g @ mh, _head, p)
    add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), _jaw)
    add("Lids", g @ mh, _lids, p["lid"])
    back, splay = p["ears"]
    for side, s in (("L", 1), ("R", -1)):
        base = (s * EAR_BASE[0], EAR_BASE[1], EAR_BASE[2])
        add("Ear" + side, g @ mh @ C.tilt(base, "X", -back) @ C.tilt(base, "Y", s * splay), _ear, s)
    for side, s in (("L", 1), ("R", -1)):
        wm = g @ mb @ _wing_m(s, p["wings"])
        add("Wing" + side, wm, _wing_inner, s)
        fold = p["wings"][3]
        add("WingTip" + side, wm @ Matrix.Translation((0.0, 0.0, TIP_LIFT)) @ _rz(-fold), _wing_outer, s)
    add("Tail", g @ mb @ C.tilt(TAIL_C, "X", p["tail"]), _tail)

    joints = []
    for side, (s, hip, knee, ankle, phi) in chains.items():
        fm = foot_m(s, phi)
        add("Thigh" + side, g @ _seg(hip, knee), _thigh, THIGH)
        add("Shin" + side, g @ _seg(knee, ankle), _shin, SHIN)
        add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, _foot)
        toe = ankle + fm @ Vector((0.0, *TOE))
        joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                   (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]

    objects = [C.finish(a, col) for a in arts]
    nose_y = _front(HEAD_T, HEAD_C, MUZZLE_Z) - 0.22
    eye = tuple(g @ mh @ Vector((0.0, nose_y - 0.1, EYE_Z - 0.03)))  # EyeCam на высоте глаз, впереди пятачка
    tris = sum(a.stats["tris"] for a in arts)
    return {"objects": objects, "joints": joints, "eye": eye, "stats": {"tris": tris, "parts": len(arts)}}


# ── Производство (scripts/blender/pilot_prod/build.py берёт таблицу отсюда, формат SPECS) ──────────────────────


def _tip_hinge(s):
    """Ось складывания внешней половины крыла (WingTip) в сцене Blender в покое: минус нормаль крыла. Клип даёт
    поворот −сторона × wing вокруг hinge, а раскрытие веера — +угол вокруг нормали в осях крыла (у правого крыла оси
    зеркальны); так у обоих крыльев wing > 0 раскрывает веер."""
    n = _wing_m(s, POSES["idle"]["wings"]).to_3x3() @ Vector((0.0, 0.0, 1.0))
    n.normalize()
    return (round(-n.x, 4), round(-n.y, 4), round(-n.z, 4))


PROD_SPEC = {
    "eye_part": "Head",
    # крыло поднимается вбок вокруг оси вперёд-назад (как у Лампочки-цыплёнка); половина-веер раскрывается вокруг
    # нормали крыла
    "hinge": {"WingL": (0.0, 1.0, 0.0), "WingR": (0.0, 1.0, 0.0), "WingTipL": _tip_hinge(1),
              "WingTipR": _tip_hinge(-1)},
    "parts": {
        "Body": ("Root", "body", ("local", lambda m: m.PIVOT), "spine"),
        "Head": ("Body", "head", ("local", lambda m: m.NECK), "neck"),
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),  # подбородок
        "Lids": ("Head", "lid", ("in", 0.12, ("bbox", 0.5, 1.0, 0.2)), None),
        "EarL": ("Head", "ear", ("in", 0.08, ("local", lambda m: m.EAR_BASE)), None),
        "EarR": ("Head", "ear", ("in", 0.08, ("local", lambda m: (-m.EAR_BASE[0], *m.EAR_BASE[1:]))), None),
        # шарнир крыла на плече — начало осей детали (Art.transform ставит его в WING_HUB)
        "WingL": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "WingR": ("Body", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "WingTipL": ("WingL", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "WingTipR": ("WingR", "wing", ("local", lambda m: (0.0, 0.0, 0.0)), None),
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_C), "tail"),  # ручка-крючок
    },
}
