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


# шары кроны-«облака» зоны 3 (D83 п.10, кадр f0450): (угол по контуру кроны от верха, град, + — к +Z; радиус в долях
# высоты кроны; утоплен от передней грани (к трассе) в долях радиуса; выпирает за контур, доля радиуса). Шары лежат
# по контуру эллипса кроны (вид с трассы): контур круглый и комковатый (клубы через один выпирают); снизу — один
# крупный шар посередине и клуб сбоку, без нижнего ряда: ряд шаров даёт плоский низ.
CLOUD_BALLS = (
    (0, 0.46, 0.15, 0.0),
    (-50, 0.4, 0.05, 0.34),
    (55, 0.38, 0.3, 0.2),
    (-110, 0.37, 0.2, 0.3),
    (105, 0.4, 0.05, 0.32),
    (180, 0.44, 0.0, 0.0),
    (-160, 0.35, 0.3, 0.18),
)
CLOUD_CORE = 0.6  # ядро — доля габарита кроны: меньше — клубы читаются сильнее
# D84 п.7 (замер f0450 2026-12-05, маска розового): кроны у пола в кадре — высота / ширина 0.66–0.73 (x 571–666:
# 96 × ≥ 63 px; x 419–509: 90 × 66 px), низ круглый (ширина спадает 96 → 74 px к стволу). У нас было 0.45: крона
# 20 вдоль стены при высоте 11.7 (шары выпирали за полуширину 8.8). Теперь шары круглые (сжатие 1.0 вместо 0.92) и
# полуширина 7.4 — крона ≈ 17.5 вдоль стены (нижняя граница §3.5), высота / ширина ≈ 0.67.
CLOUD_K = 1.0
CLOUD_RZ = 7.4


def cloud_balls(front, y0, h, rz, rng, plan=CLOUD_BALLS):
    """Шары кроны-«облака»: front — X передней грани (к трассе), y0 — низ кроны, h — высота, rz — полуширина вдоль
    стены. Шар касается изнутри эллипса кроны (полуоси rz × h/2; выпирающие — немного за него) и целиком лежит в её
    высоте; радиус 0.35–0.46 высоты (D83 п.10)."""
    out = []
    k = CLOUD_K
    yc, bv = y0 + h / 2, h / 2
    for deg, fr, sink, bulge in plan:
        t = math.radians(deg + rng.uniform(-6, 6))
        r = h * fr * rng.uniform(0.96, 1.04)
        pz, py = rz * math.sin(t), bv * math.cos(t)
        nz, ny = math.sin(t) / rz, math.cos(t) / bv
        nn = math.hypot(nz, ny)
        nz, ny = nz / nn, ny / nn
        e = r * math.hypot(nz, k * ny) * (1 - bulge)  # вынос шара по нормали контура
        y = min(max(yc + py - ny * e, y0 + r * k), y0 + h - r * k)
        out.append((front + r * (1 + sink), y, pz - nz * e, r, k))
    return out


# шаг кубиков крон зоны 3: в видео ступени крон мельче блоков стены (f0450: ≈ 30 ступеней на крону пагоды Ø16)
CROWN3_V = 1.0
# предел треугольников модели дерева (D83 п.4): проверяет run() у моделей с частью-кроной
CROWN_TRIS = 1500
# предел треугольников гриба (D84 п.6: грибы — не кроны, ~3 000; допуск 5 %: GiantTwins 3 014)
MUSHROOM_TRIS = 3150
MUSHROOMS = ("GiantTwins", "HugeMushroom", "MushroomStriped")


def cloud_tree(name, clear, top):
    """Дерево-«облако» (D83 п.10, D84 п.7): круглая пышная крона из 7 шаров по контуру и ядра, низ круглый (клубами);
    ширина ≈ 17.5 вдоль стены, вынос к оси 8.5 от ствола, высота top − clear; ствол ≈ 1 блок у самой стены. Начало — у
    ствола; ствол стоит на 1.6 от стены (+X), крона в стену не заходит (обрезка X ≤ 1.4)."""
    v = CROWN3_V
    h = top - clear
    M = Model(3, name, v, 11.5, top + 1, {1: ("Crown", "EA51B6"), 2: ("Trunk", "2F0913")})
    M.b(-1.33, 1.33, 0, clear + 2.0, -1.33, 1.33, 2)
    back = lambda X, Y, Z: X <= 1.4  # noqa: E731 — крона не заходит в стену
    rng = np.random.default_rng(int(clear * 10))
    front, rz = -8.5, CLOUD_RZ
    # ядро-эллипсоид заполняет щели между шарами, контур дают шары
    M.s(AND(ell(-2.6, clear + h * 0.5, 0.0, 5.4, h / 2 * CLOUD_CORE, rz * CLOUD_CORE), back), 1)
    balls(M, cloud_balls(front, clear, h, rz, rng), 1, (back,))
    return M


# ярусы «пагоды» (D84 п.7: «круглые шары, не конусы-пагоды»; замер f0450 2026-12-05 — маска розового по рядам и
# кроп кадра): дерево уступа x 710–785 — 3 шара 70 : 50 : 30 px (1 : 0.71 : 0.43), высота шара 0.64–0.7 ширины, между
# шарами тёмные перехваты; дерево x 524–623 — 97 : 70 : 32 px (1 : 0.72 : 0.33), средний и верхний шар 0.76–0.84.
# Было 16 : 13.4 : 9.8 (1 : 0.84 : 0.61) — ширины почти равны, стопка читалась конусом. Теперь 1 : 0.71 : 0.4,
# шар 0.72 ширины, наплыв мал (0.8 и 0.5) — перехваты между шарами видны с трассы.
# (ширина, высота шара, клубов по кругу, наплыв на нижний шар)
PAGODA_TIERS = ((15.0, 10.8, 4, 0.0), (10.6, 7.6, 4, 0.8), (6.0, 4.4, 3, 0.5))
PAGODA_STEM = 3.0  # просвет ствола под нижним ярусом
# шаг кубиков пагоды: крупнее, чем у облака, — 3 яруса шаров при шаге 1.0 давали до ≈ 1 800 треугольников (D83 п.4)
PAGODA_V = 1.1


def cloud_tier(y0, D, H, n, rng):
    """Ярус пагоды — приплюснутый круглый ком из шаров (D83 п.10): ядро-эллипсоид, n шаров по кругу на середине
    высоты (комковатый обод), шар-купол сверху и шар снизу (верх и низ круглые — между ярусами перехват).
    y0 — низ яруса, D — ширина, H — высота. Возвращает [(x, y, z, r, k)]."""
    R = D / 2
    rc = R * 0.82
    out = [(0.0, y0 + H / 2, 0.0, rc, 0.46 * H / rc)]  # ядро
    a0 = rng.uniform(0, 2 * math.pi)
    for i in range(n):
        a = a0 + 2 * math.pi * i / n + rng.uniform(-0.15, 0.15)
        rb = R * 0.46 * rng.uniform(0.94, 1.06)
        d = R - rb
        y = y0 + H * rng.uniform(0.46, 0.54)
        out.append((math.cos(a) * d, y, math.sin(a) * d, rb, min(1.0, 0.36 * H / rb)))
    rt = R * 0.56
    out.append((rng.uniform(-0.4, 0.4), y0 + H * 0.58, rng.uniform(-0.4, 0.4), rt, 0.42 * H / rt))  # купол
    rl = R * 0.5
    out.append((0.0, y0 + H * 0.38, 0.0, rl, 0.38 * H / rl))  # круглый низ
    return out


def pagoda_tree():
    """Дерево-«пагода» из шаров (D83 п.10, D84 п.7, f0450): 3 круглых кома из шаров друг на друге, ширины
    15 : 10.6 : 6 (1 : 0.71 : 0.4) с перехватами; контур — стопка шаров, не конус. Короткий ствол."""
    v = PAGODA_V
    top = PAGODA_STEM + sum(t[1] - t[3] for t in PAGODA_TIERS)
    M = Model(3, "TreePagoda", v, 8.6, top + 1, {1: ("Crown", "EA51B6"), 2: ("Trunk", "2F0913")})
    M.b(-1.33, 1.33, 0, PAGODA_STEM + 2.0, -1.33, 1.33, 2)
    rng = np.random.default_rng(31)
    y = PAGODA_STEM
    for D, H, n, lap in PAGODA_TIERS:
        y -= lap
        balls(M, cloud_tier(y, D, H, n, rng), 1)
        y += H
    return M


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
            quads = C.faces(g, skip={(1, -1)})
            objs = C.build_objects(C.polygons(quads), names)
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
