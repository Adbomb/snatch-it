"""Растения и детали каньона зон 1–4 (LEVELS_VIDEO_SPEC §1.5, §2.5, §3.5, §4.5): свои модели из кубиков.

Каждая модель — кубики шага v (ступенчатые диски, купола, шары, как кладка стен), размеры и цвета — из таблиц
растений спецификации; формы свои, не копии видео. Деталь = цвет: модель экспортируется одним FBX, внутри — меш
на каждый цвет (после Import 3D — MeshPart на цвет, 1–3 на экземпляр, у столбика с фонарём 4).
Начало координат модели — центр основания на земле (y = 0), лицом к оси трассы — −X (модель для правой стены;
у левой — поворот на 180°).

Вывод: assets/models/canyon/plants/Plant<N>_<Модель>.fbx и assets/models/canyon/canyon_plants.json (модели, части с
цветом-целью кадра, центр и размер части в координатах модели, треугольники; place — расстановка для листа
сравнения и как предложение коду: x, y, z в локальных координатах зоны, turn). Модели «только для листа»
(мезы зоны 2 — по спецификации строит ModelBuilder) пишутся в <папка листов>/preview_models и не загружаются.
Запуск: blender --background --factory-startup --python scripts/blender/canyon_plants.py -- <репо> <папка листов> [зоны]
[only=Модель,Модель] (only — пересобрать только эти модели, остальные FBX и записи манифеста остаются)
Модель с частью-кроной (Crown) — не больше CROWN_TRIS треугольников (D83 п.4), иначе ошибка с именем модели.
У деревьев зоны 3 (SHADED) светотень кроны запечена в цвета вершин (D84 п.7: верхушки клубов светлые и бледные, низ и
щели тёмные насыщенные; Color кроны — самый светлый тон CROWN3_COLOR; в манифесте у части — vertexColors: яркость
цвета вершин min, p5, медиана, p95, max).
Зависит от canyon_mesh (та же папка), bpy, numpy.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canyon_mesh as C  # noqa: E402

WHITE_NIGHT = "8762C6"  # белое в ночном свете зоны 4 (ножки G1/G2, §4.5) — для белых частей без своего замера


# ---- формы на центрах решётки -----------------------------------------------------------------------------------


def cyl(cx, cz, r, y0, y1):
    return lambda X, Y, Z: ((X - cx) ** 2 + (Z - cz) ** 2 <= r * r) & (Y >= y0) & (Y < y1)


def sq(cx, cz, h, y0, y1):
    return lambda X, Y, Z: (np.abs(X - cx) <= h) & (np.abs(Z - cz) <= h) & (Y >= y0) & (Y < y1)


def ell(cx, cy, cz, rx, ry, rz):
    return lambda X, Y, Z: ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 + ((Z - cz) / rz) ** 2 <= 1.0


def cushion(cx, cy, cz, rx, ry, rz, p=2.0):
    """Эллипсоид с показателем p по высоте: p > 2 — «подушка» (бок круче, верх и низ площе)."""
    return lambda X, Y, Z: ((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2 + np.abs((Y - cy) / ry) ** p <= 1.0


def dome(cx, cz, r, y0, h, p=2.0):
    """Купол: радиус слоя r·(1 − t^p)^(1/2), t — доля высоты."""

    def f(X, Y, Z):
        t = np.clip((Y - y0) / h, 0, 1)
        rr = r * np.sqrt(np.clip(1 - t**p, 0, 1))
        return ((X - cx) ** 2 + (Z - cz) ** 2 <= rr * rr) & (Y >= y0) & (Y < y0 + h)

    return f


def AND(*fs):
    return lambda X, Y, Z: np.logical_and.reduce([f(X, Y, Z) for f in fs])


def hashxz(X, Z, v, seed, cell=2):
    a = np.floor(X / (v * cell)).astype(np.int64)
    b = np.floor(Z / (v * cell)).astype(np.int64)
    h = (a * 73856093) ^ (b * 19349663) ^ (seed * 83492791)
    return (h % 1000) / 1000.0


class Model:
    def __init__(self, zone, name, v, half, height, parts, preview=False):
        """parts — {id: (часть, цвет)}; half — полуширина габарита (x и z), height — высота."""
        self.zone, self.name, self.parts, self.preview = zone, name, parts, preview
        lo = -math.ceil(half / v + 1) * v
        self.vox = C.Vox(v, (lo, 0.0, lo), (-lo, height + v, -lo))
        self.v = v
        self.bands = None  # кроны (ярусы) по высоте для светотени в цветах вершин (tone_classes)
        self.prims = None  # клубы кроны [(x, y, z, rx, ry, rz)] для светотени (tone_classes)
        self.classes = None  # тонов кубиков кроны (None — SHADE["classes"])
        self.stretch = None  # растяжка ранга тона (None — SHADE["stretch"])

    def s(self, fn, m, mode="set"):
        self.vox.shape(fn, m, mode)

    def b(self, x0, x1, y0, y1, z0, z1, m, mode="set"):
        self.vox.box(x0, x1, y0, y1, z0, z1, m, mode)


# ---- зона 1 ------------------------------------------------------------------------------------------------------


# ярусы кроны дерева зоны 1 (D84 п.7, замер f0124 2026-12-05): (полуширина, полувысота, низ яруса). Ширина — по
# краям яруса в кадре с поправкой на глубину (подбор окружности: край кадра = касательная из камеры, X ствола
# 24–27 в): нижний ярус 6.3 в (5.9–6.6), средний 5.5 (5.1–5.8), верхний у дальних деревьев 4.1–4.5 → у нас (k 1.43)
# 9.0 : 7.9 : 5.8. Прежние 9.7–11.9 (§1.5) — видимая ширина без поправки, крона шире настоящей на ≈ 25 %. Ярусы —
# отдельные круглые «шайбы» со скруглённым краем, высота яруса ≈ 0.45 ширины, наплыв на нижний 0.3 — между ярусами
# виден уступ и тень, как в кадре; без клубов по ободу (клубы давали сплошной «ковёр»). Низ кроны 9.4, верх 19.0.
DISC_TIERS = ((4.5, 2.03, 9.4), (3.95, 1.78, 13.16), (2.9, 1.3, 16.42))


def tree_disc():
    """Дерево зоны 1 (D82 п.3, D84 п.7; кадр видео f0124): ствол 3.6 с кольцами (валик 1.43 / бороздка 0.72, шаг
    2.15) и крона из 3 круглых ярусов-«шайб» DISC_TIERS. Имя модели прежнее — привязка не меняется."""
    v = 0.715
    M = Model(1, "TreeDisc", v, 5.0, 19.6, {1: ("Crown", "2A9006"), 2: ("Ridge", "4A0E00"), 3: ("Groove", "220100")})
    trunk_top = 10.8  # ствол уходит в нижний ярус
    y = 0.0
    while y < trunk_top:
        M.b(-1.79, 1.79, y, min(y + 2 * v, trunk_top), -1.79, 1.79, 2)
        y += 2 * v
        if y < trunk_top:
            M.b(-1.43, 1.43, y, y + v, -1.43, 1.43, 3)
            y += v
    for R, ry, y0 in DISC_TIERS:
        M.s(cushion(0.0, y0 + ry, 0.0, R, ry, R, p=2.6), 1)
    return M


def bush_pink(name, w, h, seed):
    """Куст с розовыми цветами: купол из ступеней, цветы-кубики 1.43."""
    v = 0.715
    M = Model(1, name, v, w / 2 + 1, h + 1, {1: ("Leaves", "3A9A05"), 2: ("Flowers", "B73A69")})
    M.s(dome(0, 0, w / 2, 0, h, p=2.4), 1)
    rng = np.random.default_rng(seed)
    for _ in range(int(w * 0.9)):
        a = rng.uniform(0, 2 * math.pi)
        t = rng.uniform(0.1, 0.8)
        rr = w / 2 * math.sqrt(1 - t**2.4)
        x, z, y = rr * math.cos(a), rr * math.sin(a), t * h
        x, y, z = (round(c / v) * v for c in (x, y, z))
        M.b(x - v, x + v, y - v, y + v, z - v, z + v, 2)
    return M


def daisies():
    """Ромашки: 3 стебля, головки-кубики 1.43, жёлтая серединка — брусок 1.43 × 0.72 под головкой со сдвигом."""
    v = 0.3575
    M = Model(1, "Daisies", v, 3.6, 4.3, {1: ("Heads", "B7BDB5"), 2: ("Yellow", "9D8A0A"), 3: ("Stems", "064200")})
    for (x, z, top, side) in ((-2.1, 0.4, 3.9, 1), (2.0, 1.1, 3.2, -1), (0.3, -1.6, 2.5, 1)):
        x, z = round(x / v) * v, round(z / v) * v
        hb = top - 4 * v
        M.b(x - v / 2, x + v / 2, 0, hb, z - v / 2, z + v / 2, 3)
        M.b(x - 2 * v, x + 2 * v, hb, top, z - 2 * v, z + 2 * v, 1)
        M.b(x - 2 * v + side * 2 * v, x + 2 * v + side * 2 * v, hb - 2 * v, hb, z - v, z + v, 2)
        M.b(x - v / 2 - v, x + v / 2 + v, 0, v, z - v / 2, z + v / 2, 3)  # листья у земли
    return M


def post_lantern():
    """Столбик: подставка Ø3.3 × 0.7, шест 1.43 в полоску 0.71, фонарь 2.3 × 2.6, щель-окошко 0.5 × 1.2 на гранях,
    шишка 0.7 × 0.55."""
    v = 0.3575
    M = Model(1, "PostLantern", v, 1.8, 8.4, {1: ("Red", "801306"), 2: ("White", "E4E4E4"), 3: ("Lantern", "1D293F"),
                                               4: ("Window", "839823")})
    M.s(cyl(0, 0, 1.65, 0, 0.7), 3)
    y, k = 0.7, 0
    while y < 5.1 - 1e-6:
        M.b(-0.715, 0.715, y, min(y + 0.71, 5.1), -0.715, 0.715, 1 if k % 2 == 0 else 2)
        y += 0.71
        k += 1
    M.b(-1.15, 1.15, 5.1, 7.7, -1.15, 1.15, 3)
    for ax in range(2):
        for sgn in (-1, 1):
            if ax == 0:
                M.b(sgn * 1.15 - 0.12, sgn * 1.15 + 0.12, 5.8, 7.0, -0.25, 0.25, 4, "carve")
            else:
                M.b(-0.25, 0.25, 5.8, 7.0, sgn * 1.15 - 0.12, sgn * 1.15 + 0.12, 4, "carve")
    M.b(-0.35, 0.35, 7.7, 8.25, -0.35, 0.35, 4)
    return M


# ---- зона 2 ------------------------------------------------------------------------------------------------------


def saguaro(name, H, W, trunk, arm_lo, arm_hi, seed):
    """Сагуаро: ствол, 2 руки (левая ниже), белые точки-колючки, розовый цветок на макушке."""
    v = 0.346
    M = Model(2, name, v, W / 2 + 1, H + 1.5, {1: ("Green", "265D01"), 2: ("Spines", "E8E2C8"), 3: ("Flower", "AE2947")})
    r = trunk / 2
    M.s(cyl(0, 0, r, 0, H - r), 1)
    M.s(dome(0, 0, r, H - r, r + 0.01, p=2), 1)
    a = trunk * 0.62 / 2
    reach = W / 2 - a
    for side, j, top in ((-1, arm_lo, arm_lo + (arm_hi - arm_lo) * 0.6), (1, arm_lo + (arm_hi - arm_lo) * 0.35, arm_hi)):
        ax = side * reach
        x0, x1 = sorted((0, ax))
        M.b(x0, x1, j - a, j + a, -a, a, 1)
        M.s(cyl(ax, 0, a, j - a, top - a), 1)
        M.s(dome(ax, 0, a, top - a, a + 0.01), 1)
    rng = np.random.default_rng(seed)
    for _ in range(int(H * 2.2)):
        ang = rng.uniform(0, 2 * math.pi)
        y = rng.uniform(0.6, H - r)
        x, z = (r + v / 2) * math.cos(ang), (r + v / 2) * math.sin(ang)
        M.b(x - v / 2, x + v / 2, y, y + v, z - v / 2, z + v / 2, 2, "add")
    M.b(-2 * v, 2 * v, H - 0.1, H + v, -v, v, 3)
    M.b(-v, v, H - 0.1, H + v, -2 * v, 2 * v, 3)
    M.b(-v, v, H + v - 0.1, H + 2 * v, -v, v, 3)
    return M


def barrel(name, H, W, n, seed):
    """Бочковой кактус: n вертикальных цилиндров, кольцо розового цветка, жёлтая макушка."""
    v = 0.346
    M = Model(2, name, v, W / 2 + 1, H + 2, {1: ("Green", "265D01"), 2: ("Flower", "AE2947"), 3: ("Top", "AF6F11")})
    rng = np.random.default_rng(seed)
    rb = W / 4.4
    spots = [(0.0, 0.0, H)] + [(math.cos(a) * W * 0.27, math.sin(a) * W * 0.27, H * rng.uniform(0.62, 0.85))
                               for a in np.linspace(0.4, 0.4 + 2 * math.pi, n - 1, endpoint=False)]
    for x, z, h in spots:
        r = rb if (x, z) == (0.0, 0.0) else rb * 0.8
        M.s(cyl(x, z, r, 0, h - r * 0.5), 1)
        M.s(dome(x, z, r, h - r * 0.5, r * 0.5 + 0.01), 1)
    M.s(AND(cyl(0, 0, rb * 0.95, H - 0.1, H + 0.7), lambda X, Y, Z: (X**2 + Z**2) >= (rb * 0.5) ** 2,
            lambda X, Y, Z: np.cos(np.arctan2(Z, X) * 4) > -0.3), 2, "add")
    M.s(cyl(0, 0, rb * 0.5, H - 0.1, H + 1.4), 3, "add")
    return M


def post_cactus():
    v = 0.346
    M = Model(2, "CactusPost", v, 1.6, 5.0, {1: ("Green", "265D01")})
    M.s(cyl(0, 0, 1.0, 0, 3.6), 1)
    M.s(dome(0, 0, 1.0, 3.6, 0.9), 1)
    M.b(0.7, 1.6, 1.6, 2.3, -0.35, 0.35, 1)
    M.s(cyl(1.4, 0, 0.36, 2.3, 3.0), 1)
    return M


def rocks():
    """Слоистые камни: 5 тонких скруглённых плит 0.62, кверху уже; тона плит чередуются (цвет — вариант)."""
    v = 0.31
    M = Model(2, "Rocks", v, 3.6, 3.4, {1: ("Light", "B18744"), 2: ("Dark", "8C5313")})
    y = 0.0
    for i, (a, c) in enumerate(((3.45, 2.3), (3.0, 2.0), (2.5, 1.7), (1.9, 1.35), (1.3, 1.0))):
        ox = 0.25 * i
        M.s(lambda X, Y, Z, a=a, c=c, y=y, ox=ox: (((X - ox) / a) ** 2 + (Z / c) ** 2 <= 1) & (Y >= y) & (Y < y + 0.62),
            1 if i % 2 == 0 else 2)
        y += 0.62
    return M


def mesa(name, tiers, depth, length, preview=True):
    """Меза (только для листа: в игре — ModelBuilder, §2.7): ярусы кирпичей с тёмными швами, верх — плита."""
    v = 0.346
    H = sum(t[0] for t in tiers) + 0.5
    M = Model(2, name, v, max(depth, length) / 2 + 2, H + 0.5,
              {1: ("Face", "822401"), 2: ("Seam", "631700"), 3: ("Top", "A67D30"), 4: ("FaceLight", "9E3E07")},
              preview=preview)
    y = 0.0
    x0 = -depth / 2
    for i, (h, back) in enumerate(tiers):
        x0 += back if i else 0
        M.b(x0, depth / 2, y, y + h, -length / 2, length / 2, 2)
        rows = 2
        for r in range(rows):
            yb = y + r * h / rows
            zz = -length / 2 + (0 if r % 2 == 0 else 1.4)
            while zz < length / 2:
                z1 = min(zz + 2.6, length / 2)
                M.b(x0 - 0.2, depth / 2 + 0.2, yb + 0.2, yb + h / rows - 0.2, zz + 0.2, z1 - 0.2,
                    1 if (r + int(zz)) % 3 else 4)
                zz += 2.8
        y += h
    M.b(x0 + 0.3, depth / 2, y, y + 0.5, -length / 2 + 0.3, length / 2 - 0.3, 3)
    return M


# ---- зона 3 ------------------------------------------------------------------------------------------------------


def balls(M, items, m, clip=()):
    """Кластер почти целых шаров (D83 п.10): items — [(x, y, z, r, k)], шар — эллипсоид r × r·k × r (k — сжатие по
    высоте). Шары наплывают друг на друга — контур комковатый; всё ступенями кубиков решётки, гладких шаров нет."""
    for x, y, z, r, k in items:
        M.s(AND(ell(x, y, z, r, r * k, r), *clip), m)


# шаг кубиков крон зоны 3: в видео ступени крон мельче блоков стены (f0450: ≈ 30 ступеней на крону пагоды Ø16)
CROWN3_V = 1.0
# предел треугольников модели дерева (D83 п.4): проверяет run() у моделей с частью-кроной
CROWN_TRIS = 1500
# предел треугольников гриба (D84 п.6: грибы — не кроны, ~3 000; допуск 5 %: GiantTwins 3 014)
MUSHROOM_TRIS = 3150
MUSHROOMS = ("GiantTwins", "HugeMushroom", "MushroomStriped")


# D84 п.7, «объёмные облака, не блины» (2026-12-05, круг 2). Крона — «цветная капуста», как в видео (f0450 x 455 и
# x 618: светлая шапка на каждом клубе и тёмные щели по всей кроне): ядро-эллипсоид и ≈ 14 крупных клубов-шаров по
# видимой оболочке (верх, перед, бока, низ); клуб выпирает за оболочку на CLOUD_PUFF[1] своего радиуса — между
# клубами щели до ядра. Светотень — в цветах вершин (tone_classes, shade_join): свой верх у каждого клуба.
# Вынос к трассе — замер видео (камера кадра сравнения canyon_sheet CAMS[3], 2026-12-05):
# - крона f0450 x 618 (ствол виден: x 619, основание y 428 — ствол у стены, X 38.4–40.5): силуэт 570.5–667 ×
#   295–359, подбор эллипсоида, круглого в плане (полуось к трассе a = k·b, k 0.6–1.0), срезанного стеной X 40:
#   просвет 11.5, полудлина b 8.7–8.8, полувысота 5.5, центр за стволом (s −0.4…−2.1: ком «утоплен» в стену),
#   передний край от ствола 4.9 / 6.0 / 6.6 при k 0.6 / 0.8 / 1.0. Чувствительность — 2.5 px края силуэта на 1 стад
#   выноса, невязка подбора < 0.1 px;
# - ближняя низкая крона f0431 x 727–940 × 312–427 (камера f0431 — CAMS[3], сдвинутая по той же кроне x 618 на
#   dx −0.6…−1.4, dz 13.3–13.8; невязка 2.2 px): при тех же b и полувысоте — центр в 10–11 от ствола, передний край
#   15–19 от ствола (ось 19–23) — над свободным полом темы (free 28), так нельзя: крона выше 3 — коробка столкновений.
# Поэтому TreeCloudHigh (просвет 12.3, как x 618) — передний край 6.6 от ствола (k 1: круглая в плане; по кубикам
# −6.6, ось 31.8), центр оболочки за стволом; TreeCloudLow (просвет 5, как ближняя f0431) — к пределу свободного
# пола: 9.6 от ствола (ось 28.8 при free 28). Было (круг 1): обе 10.0 — у High вынос в 1.5 раза больше видео.
# (центр оболочки X от ствола, передний край кроны с клубами от ствола, полудлина вдоль стены с клубами, жёсткий
# предел к трассе, сужение кверху): оболочка меньше на выступ клуба r·CLOUD_PUFF[1]. Сужение — по силуэту f0450
# (ширина по высоте сверху вниз, доли наибольшей): у x 618 0.40 / 0.55 / 0.74 / 0.93 / 0.97 / 0.80 — купол сверху,
# шире всего внизу; у x 455 0.67 / 0.85 / 1.0 / 0.93 / 0.92 / 0.26 — круглый ком.
CLOUD = {
    "TreeCloudHigh": (0.4, -7.0, 9.8, -7.4, 0.8),  # полудлина с запасом: самое широкое место — под просветом
    "TreeCloudLow": (-3.4, -10.0, 9.0, -10.2, 0.15),  # полудлина с запасом: крайний клуб не всегда на оси Z
}
# радиус клуба (доля высоты кроны), выступ за оболочку (доля радиуса), видимых клубов: клубы крупные и выпирают на
# половину радиуса — контур комками (f0450: внизу два клуба по краям), щели между ними до ядра
CLOUD_PUFF = (0.32, 0.5, 14)
CLOUD_LOW = 0.42  # центр оболочки по высоте кроны (доля от низа)
CLOUD_CORE = 0.75  # ядро — доля оболочки: щели между клубами доходят до него
CLOUD_WALL = 1.4  # крона не заходит в стену (грань стены — 1.6 от ствола)


def puff_cloud(cx, yc, cz, ax, hy, az, r, bulge, n_vis, seed, keep, y_lim=None, taper=0.0):
    """Клубы на оболочке-эллипсоиде (центр cx, yc, cz; полуоси ax, hy, az): точки Фибоначчи на сфере, только видимые
    (keep(x, y, z) точки оболочки), число точек растёт, пока видимых не станет n_vis. Шар радиуса r (± 10 %) касается
    оболочки изнутри и выпирает на bulge радиуса (± 30 %: контур комками); y_lim = (низ или None, верх) — шар не выходит
    за них по высоте; taper — оболочка внизу шире, вверху уже на эту долю (облако: широкий низ, купол сверху).
    Возвращает [(x, y, z, r)]."""
    rng = np.random.default_rng(seed)
    n = n_vis
    while True:
        pts = []
        for i in range(n):
            uy = 1 - 2 * (i + 0.5) / n
            rr = math.sqrt(max(1 - uy * uy, 0.0))
            a = i * math.pi * (3 - math.sqrt(5)) + seed
            ux, uz = rr * math.cos(a), rr * math.sin(a)
            wz = 1 - taper * uy
            sx, sy, sz = cx + ax * ux, yc + hy * uy, cz + az * wz * uz
            if keep(sx, sy, sz):
                pts.append((ux, uy, uz, sx, sy, sz))
        if len(pts) >= n_vis or n > 8 * n_vis:
            break
        n += 1
    out = []
    for ux, uy, uz, sx, sy, sz in pts:
        nx, ny, nz = ux / ax, uy / hy, uz / az
        nn = math.sqrt(nx * nx + ny * ny + nz * nz)
        nx, ny, nz = nx / nn, ny / nn, nz / nn
        rb = r * rng.uniform(0.85, 1.12)
        d = rb * (1 - bulge * rng.uniform(0.7, 1.3))
        x, y, z = sx - nx * d, sy - ny * d, sz - nz * d
        if y_lim:
            y = min(y if y_lim[0] is None else max(y, y_lim[0] + rb), y_lim[1] - rb)
        out.append((x, y, z, rb))
    return out


def cloud_tree(name, clear, top):
    """Дерево-«облако» (D83 п.10, D84 п.7): объёмная круглая крона-«капуста» — ядро и ≈ 14 клубов по видимой оболочке
    (CLOUD, CLOUD_PUFF); ствол ≈ 1 блок у самой стены. Начало — у ствола; ствол стоит на 1.6 от стены (+X), крона в
    стену не заходит (X ≤ CLOUD_WALL), к трассе — не дальше предела оболочки."""
    v = CROWN3_V
    h = top - clear
    M = Model(3, name, v, 11.5, top + 1, {1: ("Crown", CROWN3_PART), 2: ("Trunk", "2F0913")})
    # решётка по X сдвинута на 0.4: задняя грань кубиков кроны — ровно на CLOUD_WALL (1.4, в 0.2 от грани стены), а не
    # на 1.0 (круг 1: крона кончалась в 0.6–0.7 от стены)
    M.vox.lo[0] += 0.4
    M.vox.hi[0] += 0.4
    M.b(-1.33, 1.33, 0, clear + 2.0, -1.33, 1.33, 2)
    cx, reach, half, front, taper = CLOUD[name]
    r = h * CLOUD_PUFF[0]
    p = r * CLOUD_PUFF[1]
    # полуоси оболочки: с клубами — до reach и half (по Z — в самом широком месте суженной оболочки)
    u = np.linspace(-1, 1, 401)
    ax, az = cx - reach - p, (half - p) / float(np.max(np.sqrt(1 - u * u) * (1 - taper * u)))
    # центр оболочки ниже середины: нижние клубы уходят под просвет и срезаются по нему — низ кроны широкий и ровный
    # (f0450 x 618: ширина у низа 0.8 от наибольшей), верх — купол из верхних клубов
    yc = clear + h * CLOUD_LOW
    hy = top - p - yc
    clip = lambda X, Y, Z: (X <= CLOUD_WALL) & (X >= front) & (Y >= clear)  # noqa: E731 — не в стену и не в пол трассы
    core = (cx, yc, 0.0, ax * CLOUD_CORE, hy * CLOUD_CORE, az * CLOUD_CORE)
    M.s(AND(ell(*core), clip), 1)
    puffs = puff_cloud(cx, yc, 0.0, ax, hy, az, r, CLOUD_PUFF[1], CLOUD_PUFF[2], int(clear * 10) + 2,
                       keep=lambda x, y, z: x <= CLOUD_WALL - 0.5, y_lim=(None, top), taper=taper)
    balls(M, [(x, y, z, rb, 1.0) for x, y, z, rb in puffs], 1, (clip,))
    M.bands = [(clear, top)]  # светотень: крона по высоте — один ком
    M.prims = [core] + [(x, y, z, rb, rb, rb) for x, y, z, rb in puffs]
    return M


# ярусы «пагоды» (D84 п.7: «круглые шары, не конусы-пагоды»; замер f0450 2026-12-05 — маска розового по рядам и
# кроп кадра): дерево уступа x 710–785 — 3 шара 70 : 50 : 30 px (1 : 0.71 : 0.43), высота шара 0.64–0.7 ширины, между
# шарами тёмные перехваты; дерево x 524–623 — 97 : 70 : 32 px (1 : 0.72 : 0.33), средний и верхний шар 0.76–0.84.
# Ширины 1 : 0.71 : 0.4, шар 0.72 ширины, наплыв мал (0.8 и 0.5) — перехваты между шарами видны с трассы.
# Круг 2: ярус — круглый шар (эллипсоид ширина × высота, без сплющенных клубов по ободу: они давали горизонтальные
# «плиты» и отвесный бок), по верхней половине и экватору — небольшие клубы, выпирают на PAGODA_PUFF[1] радиуса.
# (ширина, высота шара, видимых клубов, наплыв на нижний шар)
PAGODA_TIERS = ((15.0, 10.8, 7, 0.0), (10.6, 7.6, 5, 0.8), (6.0, 4.4, 3, 0.5))
PAGODA_STEM = 3.0  # просвет ствола под нижним ярусом
PAGODA_PUFF = (0.28, 0.3, 1.5)  # радиус клуба (доля высоты яруса), выпирает (доля радиуса), наименьший радиус
# шаг кубиков пагоды: крупнее, чем у облака, — 3 яруса шаров при шаге 1.0 давали до ≈ 1 800 треугольников (D83 п.4)
PAGODA_V = 1.1


def pagoda_tree():
    """Дерево-«пагода» из шаров (D83 п.10, D84 п.7, f0450): 3 круглых шара друг на друге, ширины 15 : 10.6 : 6
    (1 : 0.71 : 0.4) с перехватами, на шарах — клубы; контур — стопка шаров, не конус. Короткий ствол."""
    v = PAGODA_V
    top = PAGODA_STEM + sum(t[1] - t[3] for t in PAGODA_TIERS)
    M = Model(3, "TreePagoda", v, 8.6, top + 1, {1: ("Crown", CROWN3_PART), 2: ("Trunk", "2F0913")})
    M.b(-1.33, 1.33, 0, PAGODA_STEM + 2.0, -1.33, 1.33, 2)
    y = PAGODA_STEM
    M.bands, M.prims = [], []  # светотень: у каждого яруса свой светлый верх и тёмный низ
    M.classes = 3  # 3 шара с клубами: при 6 тонах ≈ 1 800 треугольников, при 4 — 1 560 (D83 п.4)
    # пагоду видно снизу — много нижних граней: без растяжки в кадре f0450 низ / верх яркости ≈ видео (0.77)
    M.stretch = 1.0
    for i, (D, H, n, lap) in enumerate(PAGODA_TIERS):
        y -= lap
        R, yc = D / 2, y + H / 2
        r = max(H * PAGODA_PUFF[0], PAGODA_PUFF[2])
        p = r * PAGODA_PUFF[1]
        core = (0.0, yc, 0.0, R - p, H / 2 - p * 0.5, R - p)
        M.s(ell(*core), 1)
        puffs = puff_cloud(0.0, yc, 0.0, R - p, H / 2 - p, R - p, r, PAGODA_PUFF[1], n, 31 + i,
                           keep=lambda x, yy, z, yc=yc, H=H: yy >= yc - H * 0.12, y_lim=(y, y + H))
        balls(M, [(x, yy, z, rb, 1.0) for x, yy, z, rb in puffs], 1)
        M.bands.append((y, y + H))
        M.prims += [core] + [(x, yy, z, rb, rb, rb) for x, yy, z, rb in puffs]
        y += H
    return M


# ---- светотень в цветах вершин (D84 п.7) ---------------------------------------------------------------------------

# Свет зоны 3 почти весь рассеянный (OutdoorAmbient белый, Brightness 0.3): грани разной ориентации в Studio одного
# цвета, крона читается плоским диском. Светотень запекается в цвета вершин (как у этажей башни, BUGS.md: цвет вершин
# × Color MeshPart, BYTE_COLOR, FBX colors_type SRGB; у этажей в вершинах и оттенки палитры): у каждого клуба светлая
# бледная верхушка, низ клуба и щели между клубами — тёмные насыщенные.
# Замер видео f0450 (маска розового, кроны у пола x 455 и x 618, 2026-12-05): разница светлого и тёмного — прежде
# всего в бледности (G), R почти постоянен. Тона по долям яркости (среднее двух крон, sRGB):
CROWN3_VIDEO = (  # (середина доли, R, G, B)
    (0.05, 0.652, 0.107, 0.458),  # 0–10 %: щели
    (0.20, 0.749, 0.182, 0.561),  # 10–30 %: низ клубов
    (0.40, 0.805, 0.279, 0.643),
    (0.60, 0.834, 0.326, 0.682),
    (0.80, 0.835, 0.390, 0.713),
    (0.95, 0.850, 0.462, 0.756),  # 90–100 %: верхушки клубов, бледные
)
# Studio (кадр z3_base, крона EA51B6 под LegoSquares): на экране в среднем 0.84 × Color (светлые клетки текстуры
# ≈ 1.0, тёмные 0.68). Значит Color × цвет вершины = видео / 0.84. Серый множитель ≤ 1 только темнит — бледной
# верхушки им не сделать (круг 1: верх G 0.29 при 0.42 в видео), поэтому Color меша — самый светлый тон (верхушка,
# видео / 0.84 = FF8CE7), а темнее и насыщеннее вниз — цветом вершин (G падает быстрее R). Part-версия и кусты
# остаются EA51B6 (без цветов вершин).
CROWN3_STUDIO = 0.84
CROWN3_COLOR = "FF8CE7"
# Color части меша в игре (сверка в Studio Play 2026-12-05: с FF8CE7 крона в кадре D257B3 при видео C7409D — G +23,
# B +22); цвета вершин считаются от CROWN3_COLOR, на экране — CROWN3_PART × цвет вершины.
CROWN3_PART = "F267CB"
SHADED = {"TreeCloudHigh": 1.6, "TreeCloudLow": 1.6, "TreePagoda": None}  # модель → X стены за кроной (окклюзия)
# Тон кубика кроны (круг 2): высота в своём клубе (верхушка светлая), высота в кроне или ярусе, окклюзия (щели между
# клубами, перехваты, у стены темнее); у грани — ещё её ориентация. Кубики делятся на SHADE["classes"] тонов по
# долям, грани склеиваются только внутри своего тона — у грани один цвет (как блоки в видео: светлая шапка клуба,
# тёмная щель), без размытых переходов по длинным граням.
SHADE = {
    "puff": 0.7,  # вес высоты кубика в своём клубе: светлая шапка и тёмный низ у каждого клуба
    "crown": 0.25,  # вес высоты в кроне (ярусе): нижняя треть кроны в видео насыщеннее
    "ao": 0.6,  # вес окклюзии
    "up": 0.25,  # грань вверх светлее
    "down": 0.3,  # грань вниз темнее
    "sigma": 1.0,  # размытие занятости кубиков, стад: щели масштаба клуба
    "classes": 5,  # тонов кубиков: больше — мельче грани и больше треугольников (6 — до 1 550 у TreeCloudLow)
    # растяжка ранга от середины: в кадре видны в основном боковые грани среднего тона, а у Studio своя рябь
    # LegoSquares (p5 / p95 яркости 0.71 у ровной кроны) — светотени нужен свой размах p5 / p95 ≈ 0.5–0.55 (видео 0.47
    # вместе с рябью: ln 0.47² − ln 0.71² → 0.51)
    "stretch": 1.4,
}
CLASS0 = 100  # материал кубиков кроны тона k в сетке — CLASS0 + k


def crown3_palette():
    """Цвета вершин по доле: [(доля, (r, g, b))] — видео / CROWN3_STUDIO / Color меша, не больше 1; концы 0 и 1 —
    продолжение крайних отрезков таблицы."""
    base = C.rgb(CROWN3_COLOR)
    pal = [(q, [min(1.0, c / CROWN3_STUDIO / b) for c, b in zip(rgb, base)]) for q, *rgb in CROWN3_VIDEO]
    (q0, a), (q1, b) = pal[0], pal[1]
    lo = [min(1.0, max(0.0, x - (y - x) * q0 / (q1 - q0))) for x, y in zip(a, b)]
    (q0, a), (q1, b) = pal[-2], pal[-1]
    hi = [min(1.0, max(0.0, y + (y - x) * (1 - q1) / (q1 - q0))) for x, y in zip(a, b)]
    return [(0.0, tuple(lo))] + [(q, tuple(c)) for q, c in pal] + [(1.0, tuple(hi))]


def _blur(a, sigma, step):
    """Гауссово размытие 3D-массива по осям (свёртка сдвигами, края — нули)."""
    rad = int(math.ceil(3 * sigma / step))
    ks = np.exp(-0.5 * (np.arange(-rad, rad + 1) * step / sigma) ** 2)
    ks /= ks.sum()
    for ax in range(3):
        p = np.pad(a, [(rad, rad) if i == ax else (0, 0) for i in range(3)])
        out = np.zeros_like(a)
        n = a.shape[ax]
        for j, k in enumerate(ks):
            sl = [slice(None)] * 3
            sl[ax] = slice(j, j + n)
            out += k * p[tuple(sl)]
        a = out
    return a


def density_at(g, wall_x, pts, step=0.5):
    """Плотность занятости модели (доля твёрдого вокруг точки) в точках pts [N × 3] (оси игры): кубики сетки g на
    решётке шага step, размытые гауссом SHADE["sigma"]; стена (X ≥ wall_x) — твёрдая."""
    pad = 4 * SHADE["sigma"]
    axes, idx = [], []
    for a in range(3):
        e = g.e[a]
        c = np.arange(e[0] - pad + step / 2, e[-1] + pad, step)
        axes.append(c)
        idx.append(np.searchsorted(e, c) - 1)
    inside = [(i >= 0) & (i < g.shape[a]) for a, i in enumerate(idx)]
    sub = g.mat[np.ix_(*[np.clip(i, 0, g.shape[a] - 1) for a, i in enumerate(idx)])] > 0
    occ = (sub & inside[0][:, None, None] & inside[1][None, :, None] & inside[2][None, None, :]).astype(float)
    if wall_x is not None:
        occ[axes[0] >= wall_x, :, :] = 1.0
    den = _blur(occ, SHADE["sigma"], step)
    f = np.stack([(pts[:, a] - axes[a][0]) / step for a in range(3)], 1)
    i = np.clip(np.floor(f).astype(int), 0, np.array(den.shape) - 2)
    u = np.clip(f - i, 0, 1)
    out = np.zeros(len(pts))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
                out += w * den[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz]
    return out


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def tone_classes(M, g, crown_mat, wall_x):
    """Тон кубиков кроны и деление на SHADE["classes"] тонов: поверхностные кубики кроны в сетке g перекрашиваются в
    CLASS0 + k (k — тон по долям, 0 — самый тёмный). Тон: высота кубика в клубе M.prims, где он глубже всего
    (верхушка светлая, низ тёмный), высота в кроне или ярусе M.bands, окклюзия (плотность кубиков вокруг: выше в щелях
    и перехватах, у стены). Возвращает {материал: средний тон}."""
    crown = g.mat == crown_mat
    solid = g.mat > 0
    surf = np.zeros_like(crown)
    for a in range(3):
        for d in (-1, 1):
            nb = np.roll(solid, -d, axis=a)
            edge = [slice(None)] * 3
            edge[a] = -1 if d == 1 else 0
            nb[tuple(edge)] = False
            surf |= crown & ~nb
    ii = np.argwhere(surf)
    pts = np.stack([g.c[a][ii[:, a]] for a in range(3)], 1)
    P = np.array(M.prims, float)
    e = np.sqrt(sum(((pts[:, None, a] - P[None, :, a]) / P[None, :, 3 + a]) ** 2 for a in range(3)))
    k = np.argmin(e, 1)
    t_puff = (pts[:, 1] - (P[k, 1] - P[k, 4])) / (2 * P[k, 4])
    bands = np.array(M.bands, float)
    bi = np.argmin(np.where((pts[:, 1:2] >= bands[None, :, 0]) & (pts[:, 1:2] <= bands[None, :, 1]), 0.0,
                            np.minimum(np.abs(pts[:, 1:2] - bands[None, :, 0]), np.abs(pts[:, 1:2] - bands[None, :, 1]))), 1)
    t_crown = np.clip((pts[:, 1] - bands[bi, 0]) / (bands[bi, 1] - bands[bi, 0]), 0, 1)
    den = density_at(g, wall_x, pts)
    lo, hi = np.percentile(den, [20, 95])
    shut = np.clip((den - lo) / max(hi - lo, 1e-6), 0, 1)
    tone = SHADE["puff"] * _smooth(0.2, 0.95, t_puff) + SHADE["crown"] * t_crown - SHADE["ao"] * shut
    K = M.classes or SHADE["classes"]
    edges = np.percentile(tone, np.linspace(0, 100, K + 1)[1:-1])
    cls = np.searchsorted(edges, tone)
    g.mat[ii[:, 0], ii[:, 1], ii[:, 2]] = CLASS0 + cls
    return {CLASS0 + c: float(tone[cls == c].mean()) for c in range(K) if (cls == c).any()}


def shade_join(objs, tones, name, wall_x, stretch=None):
    """Цвет граней кроны по тону: тон кубика (tones — {материал: тон}) + ориентация грани; ранг тона по площади
    видимых граней → цвет по таблице видео crown3_palette (у грани один цвет: атрибут «Col», BYTE_COLOR на углах,
    sRGB). Рёбра между гранями разной нормали разрезаются: в Roblox цвет — на вершине (BUGS.md). Части тонов
    сливаются в один объект name. Возвращает (объект, (min, p5, медиана, p95, max) яркости Rec. 709 по площади
    видимых граней)."""
    import bmesh
    import bpy

    faces = []  # (объект, индекс грани, тон, площадь, видима)
    for m, ob in objs.items():
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.normal_update()
        cut = [ed for ed in bm.edges
               if len(ed.link_faces) != 2 or ed.link_faces[0].normal.dot(ed.link_faces[1].normal) < 0.999]
        bmesh.ops.split_edges(bm, edges=cut)
        bm.to_mesh(ob.data)
        bm.free()
        for poly in ob.data.polygons:
            ny = poly.normal.z  # Blender Z — вверх в игре
            t = tones[m] + SHADE["up"] * max(ny, 0.0) - SHADE["down"] * max(-ny, 0.0)
            vis = not (wall_x is not None and -poly.normal.x > 0.9 and -poly.center.x > wall_x - 0.4)
            faces.append((ob, poly.index, t, poly.area, vis))
    vis = [f for f in faces if f[4]]
    order = sorted(vis, key=lambda f: f[2])
    tot = sum(f[3] for f in order)
    ts, rs, acc = [], [], 0.0
    for f in order:
        ts.append(f[2])
        rs.append((acc + f[3] / 2) / tot)
        acc += f[3]
    pal = crown3_palette()
    qs = [q for q, _ in pal]
    lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]  # noqa: E731
    vals, ws = [], []
    for ob in objs.values():
        col = ob.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    for ob, pi, t, area, v in faces:
        r = min(max(0.5 + (float(np.interp(t, ts, rs)) - 0.5) * (stretch or SHADE["stretch"]), 0.0), 1.0)
        c = tuple(float(np.interp(r, qs, [p[1][j] for p in pal])) for j in range(3))
        poly = ob.data.polygons[pi]
        col = ob.data.color_attributes["Col"]
        for li in poly.loop_indices:
            col.data[li].color_srgb = (c[0], c[1], c[2], 1.0)
        if v:
            vals.append(lum(c))
            ws.append(area)
    # слить тона в один объект
    obs = list(objs.values())
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    out = obs[0]
    out.name = name
    out.data.name = name
    out.data.color_attributes.active_color = out.data.color_attributes["Col"]
    out.data.color_attributes.render_color_index = 0
    vals, ws = np.array(vals), np.array(ws)
    o = np.argsort(vals)
    cw = np.cumsum(ws[o]) / ws.sum()
    pct = [float(vals[o][min(np.searchsorted(cw, q), len(vals) - 1)]) for q in (0.05, 0.5, 0.95)]
    return out, (round(float(vals.min()), 3), round(pct[0], 3), round(pct[1], 3), round(pct[2], 3),
                 round(float(vals.max()), 3))


def bush3(name, w, h, color):
    v = 2 / 3
    M = Model(3, name, v, w / 2 + 0.7, h + 0.7, {1: ("Leaves", color)})
    M.s(dome(0, 0, w / 2, 0, h, p=2.2), 1)
    return M


# ---- зона 4 ------------------------------------------------------------------------------------------------------


def mushroom(name, H, W, cb, cap, under, stem, stem_w, v, spots=0.0, rim_white=False, leaves=None, seed=1, zone=4):
    """Гриб: ножка, шляпка-купол ступенями от cb до H, светлый низ шляпки, белые пятна (доля spots)."""
    parts = {1: ("Cap", cap), 2: ("White", under)}
    if stem != under:
        parts[3] = ("Stem", stem)
    if leaves:
        parts[4] = ("Leaves", leaves)
    M = Model(zone, name, v, W / 2 + 1, H + 1, parts)
    sid = 3 if stem != under else 2
    M.s(cyl(0, 0, stem_w / 2, 0, cb + v), sid)
    R = W / 2
    M.s(dome(0, 0, R, cb, H - cb, p=2.6), 1)
    M.s(AND(cyl(0, 0, R - (0 if rim_white else v), cb, cb + v)), 2, "paint")
    if spots:
        M.s(lambda X, Y, Z: (hashxz(X, Z, v, seed) < spots) & (Y >= cb + v), 2, "paint")
    if leaves:
        for a in (0.3, 2.2, 4.1):
            x, z = math.cos(a) * stem_w * 0.9, math.sin(a) * stem_w * 0.9
            M.b(x - v, x + v, 0, v, z - v, z + v, 4)
    return M


def bush_cone():
    """B1: ступенчатый куст-конус 9.9 × 10.4 с красно-оранжевыми цветами."""
    v = 4 / 3
    M = Model(4, "BushCone", v, 5.9, 10.5, {1: ("Leaves", "264225"), 2: ("Flowers", "894C21")})
    M.s(lambda X, Y, Z: (np.maximum(np.abs(X), np.abs(Z)) <= 5.2 * (1 - Y / 10.4) + 0.3) & (Y < 9.9), 1)
    M.s(lambda X, Y, Z: (hashxz(X, Z + Y * 1.7, v, 7, 1) < 0.18) & (Y < 8.5), 2, "paint")
    return M


def flowers_blue():
    v = 2 / 3
    M = Model(4, "FlowersBlue", v, 2.6, 3.0, {1: ("Blue", "4952BE"), 2: ("Stems", "264225")})
    for x, z, h in ((-1.3, -0.6, 2.0), (0.6, 0.9, 2.7), (1.1, -1.2, 1.4), (-0.4, 1.3, 1.6)):
        x, z = round(x / v) * v, round(z / v) * v
        M.b(x - v / 2, x + v / 2, 0, h - 1.33, z - v / 2, z + v / 2, 2)
        M.b(x - v, x + v, h - 1.33, h, z - v, z + v, 1)
    M.b(-1.6, 1.6, 0, 0.67, -0.33, 0.33, 2)
    return M


def giant_twins():
    """G1 + G2: две толстые белые ножки (Ø5.4) рядом вдоль стены, шляпки Ø15 (вместе ≈ 27), белые квадраты и кайма."""
    v = 2 / 3
    M = Model(4, "GiantTwins", v, 14.2, 24.5, {1: ("Cap", "BB0135"), 2: ("Squares", "9D6FC4"), 3: ("Stems", "8762C6")})
    for cz, cap_y, top in ((-6.0, 14.7, 24.0), (6.0, 14.0, 22.8)):
        M.s(cyl(0, cz, 2.7, 0, cap_y + 0.7), 3)
        M.s(dome(0, cz, 7.5, cap_y, top - cap_y, p=2.4), 1)
        M.s(cyl(0, cz, 7.5, cap_y, cap_y + v), 2, "paint")
    M.s(lambda X, Y, Z: ((np.floor(X / 1.333) + np.floor(Z / 1.333)) % 3 == 0) & (hashxz(X, Z, v, 11, 2) < 0.55)
        & (Y > 16.5), 2, "paint")
    return M


def huge_mushroom():
    """Огромный гриб правой стороны: рельефная белая ножка, 4 яруса красных шляпок с белыми поясами (без рамок)."""
    v = 4 / 3
    M = Model(4, "HugeMushroom", v, 11.5, 61, {1: ("Caps", "620000"), 2: ("Belts", "523659"), 3: ("Stem", "8762C6")})
    M.s(cyl(0, 0, 4.4, 0, 52), 3)
    M.s(lambda X, Y, Z: ((np.abs(X) <= 5.3) & (np.abs(Z) <= 1.4) | (np.abs(Z) <= 5.3) & (np.abs(X) <= 1.4)) & (Y < 50),
        3)
    for y0, r in ((12.0, 11.0), (25.3, 9.6), (38.7, 8.0)):
        M.s(cyl(0, 0, r - 1.3, y0 - 2.7, y0), 2)
        M.s(cyl(0, 0, r, y0, y0 + 4.0), 1)
        M.s(cyl(0, 0, r - 1.3, y0 + 4.0, y0 + 5.3), 1)
    M.s(cyl(0, 0, 6.0, 48.0, 50.7), 2)
    M.s(dome(0, 0, 7.4, 50.7, 9.3, p=2.2), 1)
    return M


def round_bush(name, w, h, color, zone=4):
    v = 2 / 3
    M = Model(zone, name, v, w / 2 + 0.7, h + 0.7, {1: ("Leaves", color)})
    M.s(ell(0, h * 0.5, 0, w / 2, h / 2, w / 2), 1)
    return M


def tree_two_crowns():
    v = 4 / 3
    M = Model(4, "TreeTwoCrowns", v, 10.0, 21.5, {1: ("Crown", "1F7356"), 2: ("Trunk", "2B1530")})
    M.b(-1.33, 1.33, 0, 11.0, -1.33, 1.33, 2)
    M.s(ell(0, 15.0, -4.3, 5.4, 5.6, 5.3), 1)
    M.s(ell(0.5, 15.5, 4.6, 5.0, 5.2, 5.0), 1)
    return M


def palm():
    """Пальма (вне окна зоны 4): полосатый тёмный ствол, бирюзовые листья-ступени."""
    v = 2 / 3
    M = Model(4, "Palm", v, 7.0, 23.5, {1: ("Leaves", "175EA7"), 2: ("TrunkDark", "201830"), 3: ("TrunkLight", "3A2C4E")})
    y, k = 0.0, 0
    while y < 20.0:
        lean = y * 0.08
        M.b(lean - 1.0, lean + 1.0, y, y + 1.33, -1.0, 1.0, 2 if k % 2 == 0 else 3)
        y += 1.33
        k += 1
    top = 20.0
    cx = 20.0 * 0.08
    for a in np.linspace(0, 2 * math.pi, 6, endpoint=False):
        for s in range(5):
            r = 1.2 + s * 1.15
            x, z = cx + math.cos(a) * r, math.sin(a) * r
            yy = top + 1.6 - 0.45 * s * s * 0.5
            M.b(x - 0.9, x + 0.9, yy, yy + 0.67, z - 0.9, z + 0.9, 1)
    M.b(cx - 1.4, cx + 1.4, top, top + 2.0, -1.4, 1.4, 1)
    return M


def striped_mushroom():
    """M6 (вне окна): полосатый многоярусный гриб 10.9 × 10.3, 3 шляпки, полосы красный/белый."""
    v = 2 / 3
    M = Model(4, "MushroomStriped", v, 5.8, 11.5, {1: ("Red", "B0002B"), 2: ("White", WHITE_NIGHT)})
    M.s(cyl(0, 0, 1.4, 0, 9.0), 2)
    for y0, r in ((2.6, 5.15), (5.6, 4.0), (8.3, 2.8)):
        M.s(dome(0, 0, r, y0, 2.6, p=1.6), 1)
    M.s(lambda X, Y, Z: (np.floor(Y / v) % 2 == 0) & (Y > 2.6), 2, "paint")
    return M


# ---- сборка -------------------------------------------------------------------------------------------------------


def models_for(zone):
    if zone == 1:
        return [tree_disc(), bush_pink("BushPinkA", 11.1, 7.1, 3), bush_pink("BushPinkB", 12.9, 8.1, 4), daisies(),
                post_lantern()]
    if zone == 2:
        return [saguaro("SaguaroWall", 13.4, 7.6, 3.0, 13.4 - 10.2, 13.4 - 4.0, 5),
                saguaro("SaguaroLedge", 15.0, 9.3, 3.7, 15.0 - 13.4, 15.0 - 5.7, 6),
                saguaro("SaguaroSmall", 9.3, 6.2, 2.4, 2.4, 6.8, 7), barrel("BarrelBig", 4.0, 6.6, 4, 8),
                barrel("BarrelLedge", 4.3, 4.6, 3, 9), post_cactus(), rocks(),
                mesa("MesaBig", [(3.6, 0), (3.6, 1.2), (2.6, 1.2)], 11.0, 15.2),
                mesa("MesaSmall", [(2.0, 0), (2.0, 0.8), (1.7, 0.8)], 7.0, 9.0)]
    if zone == 3:
        return [cloud_tree("TreeCloudHigh", 12.3, 24.0), cloud_tree("TreeCloudLow", 5.0, 18.0), pagoda_tree(),
                bush3("BushPink", 4.4, 3.5, "EA51B6"), bush3("BushGreen", 2.7, 1.6, "3C941A")]
    if zone == 4:
        return [mushroom("M1", 6.5, 7.1, 3.7, "84272B", WHITE_NIGHT, WHITE_NIGHT, 2.0, 2 / 3),
                mushroom("M2", 3.5, 3.9, 1.8, "B0002B", WHITE_NIGHT, WHITE_NIGHT, 1.2, 1 / 3, spots=0.3,
                         leaves="1A3016", seed=2),
                mushroom("M3", 6.5, 5.3, 3.8, "862650", "75214E", "5B4F91", 1.6, 2 / 3),
                bush_cone(), flowers_blue(), giant_twins(), round_bush("BushRound", 7.9, 5.5, "27393A"),
                huge_mushroom(),
                mushroom("LedgeRedSpots", 5.9, 8.0, 2.9, "A3074E", "8149A0", "8149A0", 1.6, 2 / 3, spots=0.3, seed=3),
                mushroom("LedgeOrange", 4.9, 7.9, 2.6, "872E51", "864DA7", "864DA7", 1.4, 2 / 3),
                mushroom("LedgeRedWhite", 4.7, 6.7, 2.4, "B60D6B", "8D56BA", "8D56BA", 1.4, 2 / 3, spots=0.25, seed=4),
                mushroom("LedgeWhitePink", 8.4, 10.1, 4.2, "692C5D", "6D4393", "6D4393", 2.0, 2 / 3),
                round_bush("BushBlueFlat", 11.3, 4.7, "363DA9"), tree_two_crowns(), palm(),
                mushroom("M4", 3.9, 4.8, 2.0, "B0002B", WHITE_NIGHT, WHITE_NIGHT, 1.2, 1 / 3, spots=0.3, seed=5),
                striped_mushroom(), round_bush("GrassTuft", 1.9, 1.3, "1A3016")]
    return []


# расстановка для листа сравнения (и предложение коду), локальные координаты зоны, правая сторона; mirror — левая
# сторона повтором (x, z) → (−x, −48 − z), turn + 180
PLACE = {
    # D84 п.7 (замер 2026-12-05). Подножие: стволы f0124 слева на Z 27.2 / 36.2 / 44 в (X 25.5) — шаг 7.8–9.0 в,
    # подбором окружностей ярусов центры крон на Z 28 / 35 / 45 в — шаг 7–10 (среднее 8.6 в = 12.3 н), просвет между
    # нижними ярусами ≈ 2.3 в → у нас шаг 12 при кроне 9.0 (просвет 3.0; было шаг 10 при кроне 11.4 — наплыв 1.4).
    # Уступ 1: f0124 слева деревья на Z ≈ 81 и 117 в, на Z 35–80 ни одного; справа ближнее на Z ≈ 70 — шаг 36–46 в
    # (51–66 н) длиннее зоны → 1 на сторону, стороны вразбежку. Терраса и холм: шаг по кадрам не замерить (вид сверху
    # f0055/f0688 — деревья по одному с промежутками в 1–3 кроны) → 2 на сторону, шаг 24 (просвет 15 = 1.7 кроны).
    1: {"mirror": True, "items": (
        [("TreeDisc", 36.5, 0.0, z) for z in (-6, -18, -30, -42)]
        + [("TreeDisc", 47.5, 40.0, -14.0)]
        + [("TreeDisc", 61.0, 75.7, z) for z in (-8, -32)]
        + [("TreeDisc", 134.0, 179.4, z) for z in (-12, -36)]
        + [("BushPinkA", 35.0, 0.0, -20.0), ("BushPinkB", 34.5, 0.0, -41.0), ("Daisies", 33.5, 0.0, -11.0),
           ("Daisies", 33.0, 0.0, -29.5), ("PostLantern", 31.4, 0.0, -7.0), ("PostLantern", 31.4, 0.0, -40.6)])},
    2: {"mirror": False, "items": [
        ("MesaBig", 31.6, 0.0, -15.5), ("BarrelBig", 31.0, 10.3, -15.0), ("SaguaroWall", 38.0, 0.0, -31.0),
        ("SaguaroLedge", 44.2, 40.0, -12.0), ("BarrelLedge", 44.0, 40.0, -37.0), ("SaguaroSmall", 30.5, 0.0, -44.0),
        ("Rocks", 29.0, 0.0, -26.0), ("Rocks", 30.5, 0.0, -3.0), ("CactusPost", 33.0, 0.0, -38.0),
        ("SaguaroSmall", 75.0, 108.0, -22.0),
        ("MesaSmall", -30.0, 0.0, -30.0, 180), ("BarrelLedge", -30.0, 5.7, -30.0, 180),
        ("SaguaroWall", -38.0, 0.0, -10.0, 180), ("SaguaroLedge", -44.2, 40.0, -38.0, 180),
        ("Rocks", -29.0, 0.0, -20.0, 180), ("Rocks", -30.0, 0.0, -44.0, 180), ("CactusPost", -34.0, 0.0, -6.0, 180)]},
    3: {"mirror": False, "items": [
        ("TreeCloudHigh", 38.4, 0.0, -24.0), ("TreeCloudLow", -38.4, 0.0, -20.0, 180),
        ("TreePagoda", 45.0, 39.3, -10.0), ("TreePagoda", 63.5, 78.7, -36.0), ("TreePagoda", 82.0, 117.3, -18.0),
        ("TreePagoda", -45.0, 39.3, -38.0, 180), ("TreePagoda", -82.0, 117.3, -30.0, 180),
        ("BushPink", 33.3, 0.0, -40.0), ("BushGreen", 37.0, 0.0, -8.0),
        ("BushPink", -33.3, 0.0, -6.0, 180), ("BushGreen", -37.0, 0.0, -42.0, 180)]},
    4: {"mirror": False, "items": [
        ("M1", -36.5, 0.0, -2.0, 180), ("M2", -37.0, 0.0, -12.0, 180), ("BushCone", -34.5, 0.0, -17.6, 180),
        ("FlowersBlue", -37.0, 0.0, -27.7, 180), ("GiantTwins", -33.0, 0.0, -34.6, 180),
        ("BushRound", -36.0, 0.0, -41.2, 180), ("M3", -37.0, 0.0, -45.1, 180),
        ("LedgeRedSpots", -43.5, 37.33, -9.0, 180), ("LedgeOrange", -43.0, 37.33, -17.5, 180),
        ("LedgeRedWhite", -43.0, 37.33, -44.0, 180), ("LedgeWhitePink", -58.5, 70.67, -13.0, 180),
        ("HugeMushroom", 35.5, 0.0, -36.0), ("M2", 30.0, 0.0, -27.0), ("FlowersBlue", 33.0, 0.0, -46.0),
        ("BushRound", 29.5, 0.0, -44.0)]},
}


def place_list(zone):
    cfg = PLACE[zone]
    out = []
    for it in cfg["items"]:
        name, x, y, z = it[:4]
        turn = it[4] if len(it) > 4 else 0.0
        out.append({"model": name, "x": x, "y": y, "z": z, "turn": turn})
        if cfg["mirror"]:
            out.append({"model": name, "x": -x, "y": y, "z": -48.0 - z, "turn": turn + 180.0})
    return out


def run(repo, sheets, zones, only=None):
    """only — имена моделей: пересобрать только их (остальные FBX и записи манифеста не трогать)."""
    import json

    out_dir = os.path.join(repo, "assets", "models", "canyon", "plants")
    prev_dir = os.path.join(sheets, "preview_models")
    man_path = os.path.join(repo, "assets", "models", "canyon", "canyon_plants.json")
    man = {"about": "Растения каньона зон 1–4 (LEVELS_VIDEO_SPEC §x.5). Модель — FBX с мешем на цвет; начало — центр "
                    "основания, лицом к оси −X (правая стена), у левой — поворот 180°. color — цель кадра (калибровка "
                    "§0.3). place — расстановка листа сравнения (локальные координаты зоны: x поперёк, y от пола "
                    "зоны, z от входа 0 … −48). preview — только для листа, не загружать.",
           "models": [], "place": {}}
    if os.path.exists(man_path):
        old = json.load(open(man_path, encoding="utf-8"))
        man["models"] = [m for m in old.get("models", [])
                         if m["zone"] not in zones or (only and m["model"] not in only)]
        man["place"] = {k: v for k, v in old.get("place", {}).items() if int(k) not in zones}
    for zone in zones:
        for M in models_for(zone):
            if only and M.name not in only:
                continue
            C.reset()
            g = M.vox.grid()
            names = {k: f"Plant{zone}_{M.name}_{p[0]}" for k, p in M.parts.items()}
            tones = None
            if M.name in SHADED:
                # D84 п.7: светотень кроны — в цветах вершин (свет зоны рассеянный, грани иначе одного цвета); кубики
                # кроны делятся на тона, грани склеиваются внутри тона
                kc = next(k for k, p in M.parts.items() if p[0] == "Crown")
                tones = tone_classes(M, g, kc, SHADED[M.name])
                names.update({m: f"{names[kc]}_t{m - CLASS0}" for m in tones})
            quads = C.faces(g, skip={(1, -1)})
            objs = C.build_objects(C.polygons(quads), names)
            shade = None
            if tones:
                objs[kc], shade = shade_join({m: objs.pop(m) for m in tones}, tones, names[kc], SHADED[M.name],
                                           M.stretch)
                print(f"SHADE {M.name} min/p5/p50/p95/max={shade}")
            fname = f"Plant{zone}_{M.name}.fbx"
            path = os.path.join(prev_dir if M.preview else out_dir, fname)
            obs = [objs[k] for k in sorted(objs)]
            n_tris = sum(C.tris(o) for o in obs)
            if any(p[0] == "Crown" for p in M.parts.values()) and n_tris > CROWN_TRIS:
                # D83 п.4: дерево — до ~1 500 треугольников; крупнее шаг кубика или меньше мелких клубов
                raise RuntimeError(f"{M.name}: {n_tris} треугольников > {CROWN_TRIS} (D83 п.4)")
            if M.name in MUSHROOMS and n_tris > MUSHROOM_TRIS:
                raise RuntimeError(f"{M.name}: {n_tris} треугольников > {MUSHROOM_TRIS} (D84 п.6)")
            C.export_fbx(obs, path)
            allv = np.array([(-v.co.x, v.co.z, v.co.y) for o in obs for v in o.data.vertices])
            lo, hi = allv.min(0), allv.max(0)
            entry = {"model": M.name, "zone": zone, "file": os.path.relpath(path, repo).replace("\\", "/")
                     if not M.preview else path.replace("\\", "/"), "preview": M.preview,
                     "size": [round(float(x), 2) for x in hi - lo], "center": [round(float(x), 2) for x in (hi + lo) / 2],
                     "tris": n_tris, "parts": []}
            for k in sorted(objs):
                o = objs[k]
                c, s = C.game_bounds(o)
                entry["parts"].append({"name": o.name, "role": M.parts[k][0], "color": M.parts[k][1],
                                       "material": "Plastic", "variant": "LegoSquares",
                                       "center": [round(float(x), 3) for x in c], "size": [round(float(x), 3) for x in s],
                                       "tris": C.tris(o)})
                if shade and M.parts[k][0] == "Crown":
                    # яркость цвета вершин по площади: min, p5, медиана, p95, max
                    entry["parts"][-1]["vertexColors"] = list(shade)
            if M.name == "Rocks":
                entry["colorVariants"] = {"Beige": ["B18744", "8C5313"], "Sand": ["BD8529", "995A06"],
                                          "Olive": ["694811", "522901"]}
            man["models"].append(entry)
            print(f"MODEL {M.name} tris={entry['tris']} size={entry['size']} parts={len(objs)}")
        man["place"][str(zone)] = place_list(zone)
    man["models"].sort(key=lambda m: (m["zone"], m["model"]))
    C.write_json(man_path, man)
    print("PLANTS_OK", man_path)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :]
    rest = argv[2:]
    only = {n for a in rest if a.startswith("only=") for n in a[5:].split(",")} or None
    zones = [int(a) for a in rest if not a.startswith("only=")] or [1, 2, 3, 4]
    run(os.path.abspath(argv[0]), os.path.abspath(argv[1]), zones, only)
