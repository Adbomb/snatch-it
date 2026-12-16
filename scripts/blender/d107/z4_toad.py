"""z4 · Грибная жаба (Mushroom Toad) по кубическому листу владельца (2026-12-16) — модуль вида D107, v1.

Кто это: жаба-зверь зоны 4 «ночной грибной» (D107_REFS §17; D108): широкая приземистая жаба сидит на согнутых лапах,
кожа тёмно-серо-синяя из блоков-бородавок, брюхо и горло светлые кремовые; из спины растёт большой гриб — светлая
ножка и огромная бирюзовая светящаяся ступенчатая шляпка с пластинками-ламелями снизу и светлыми пятнышками; на плечах
— два малых светящихся грибка (подпись вида). Шляпка не красная в горошек (D107_GEN_PROMPTS).
Что делает: модуль вида для d107_kit.py по рецепту кубического листа (мамонт set9):
- тело — одна оболочка по 9 сечениям (как корпус кита z8_whale и воскового зверя z9_waxbeast): плоское брюхо со
  скосом, выпуклый бок, купол спины тремя ступенями (вид сзади листа); холка за головой выше всего, спина к крупу
  опускается; низ — кремовый;
- голова без шеи — ярусы по высоте со скруглённым ступенчатым планом, задом в груди (одна масса с телом): нижняя
  челюсть двумя ярусами кремовая (часть Jaw), тёмный шов сомкнутой пасти (утоплен на 0.08), верхняя челюсть, свод и
  темя; глаза — на буграх по верху морды (смотрят вперёд-вбок), над ними тяжёлые тёмные брусы бровей (лист);
- грудь — три кремовые ступени от подбородка к брюху (лист сбоку: горло наискось назад-вниз);
- гриб — ножка тремя гранёными барабанами (низ в спине), шляпка — шесть ярусов-двенадцатигранников, снизу светящийся
  диск и 20 радиальных ламелей (видны спереди и сбоку веером под шляпкой), светлые пятнышки на уступах и боках ярусов;
  шляпка чуть наклонена назад (лист сбоку и 3/4);
- передние лапы — наплечник-блок, толстая колонна плеча, предплечье к запястью вперёд, кисть с 4 пальцами-ластами
  веером и светлыми кубиками на концах; задние — сложены «Z»: бедро вперёд-наружу к колену, голень назад к пятке,
  длинная стопа вперёд, 4 пальца;
- бородавки — квадратные блоки по спине и бокам, поставлены лучом на поверхность (BVH) и утоплены в неё на 0.12;
- хвостик — короткая сужающаяся дуга назад-вниз (`sweep`).
Скелет — `z4_toad_skel.py` (замер листа). Суровое лицо (Эпический, Легендарный) — общий код глаза (D107_MOOD=stern).
Части рига: Body, Head, Jaw, Cap (гриб — покачивание), UpperF/LowerF/PawF, ThighB/ShinB/FootB, Tail.
Зависит от: d107_kit.py (построитель T, рендер), d107_parts.py (mass, pal, reye, sweep), z4_toad_skel.py,
Blender (bmesh, mathutils).
"""

import math

import bmesh
import z4_toad_skel as SK
from d107_parts import mass, pal, reye, sweep
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from turnaround_blockout import basis

META = {
    "num": "z4", "id": "Z4MushroomToad", "en": "Mushroom Toad", "ru": "Грибная жаба",
    "biome": "Зона 4 «ночной грибной»", "stage": "z4", "body": "2.x четвероногий — жаба (сидит на согнутых лапах)",
    "ref": "z4_toad_voxel.png (2026-12-16)",
    "changes": [
        "Лист в нашем кубическом языке: тело — одна оболочка с куполом спины тремя ступенями, голова — ярусы со "
        "скруглённым планом; пиксельный мох и мелкие кубики листа не копируются — бородавки крупными блоками",
        "Ламели шляпки — радиальные светящиеся пластины, свисающие веером под шляпкой (видны спереди и сбоку при "
        "горизонтальном взгляде); на листе низ шляпки нарисован в перспективе снизу",
        "Шляпка наклонена назад на 8° (на листе сбоку — ≈ 13°): гриб не нависает над крупом",
        "Ноздрей нет (на листе — две точки): D108 — без носа-пуговки; рот — прямой тёмный шов, углы не опущены",
        "Пятнышки шляпки — светлые кубики на уступах (видны сверху, как в игре) и на боках ярусов",
        "в игре: свечение шляпки, ламелей, малых грибков и глаз — Neon; PointLight бирюзовый под шляпкой",
    ],
}

# ── цвета — пипеткой с листа (PIL), без затемнения (урок 9): кожа 5B7785 / 56797E (тень 476370), тёмные блоки 3F484D,
# брюхо и горло CCD9B7 (тень 92A99A), шляпка 4BB0A6 / 42A5AD (свет 3DE0C7, тень 5395A5), ламели 52D9C2, ножка E5F6D5 /
# BBDBC2, глаз 81F4E2 / ядро 9BE8E3, пальцы 7C9387 … светлые кубики ──
PALETTE = {
    "skin": pal("5E7B88", "ring"),  # тёмно-серо-синяя кожа — основной цвет (не золото)
    "skinL": pal("6F8D99", "block"),  # верх ярусов головы и темя — светлее (лист 7499A3)
    "skinD": pal("4A6371", "block"),  # наплечники и бородавки — темнее (лист 476370)
    "wart": pal("435A66", "block"),  # бородавки-блоки
    "brow": pal("3B464E", "block"),  # тяжёлый брус брови — почти чёрный (лист 3F484D)
    "belly": pal("CCD9B7", "ring"),  # кремовое брюхо, горло и нижняя челюсть
    "bellyD": pal("AEC2A6", "block"),  # нижняя ступень груди — тень (лист 92A99A … A9BDA4)
    "mouth": pal("26323A", "flat"),  # шов сомкнутой пасти
    "toe": pal("B5C6BA", "block"),  # светлые кубики на концах пальцев
    "stem": pal("DCEFD3", "ring"),  # ножка гриба — светлая (лист E5F6D5)
    "stemD": pal("B4D6C4", "block"),  # низ ножки и ножки малых грибков (лист BBDBC2)
    "cap": pal("3AA3A8", "block", 0.3),  # бока ярусов шляпки — бирюза (лист 4BB0A6 / 42A5AD)
    "capD": pal("2E8592", "block", 0.2),  # край шляпки (нижний ярус) — темнее (лист 5395A5)
    "capT": pal("52D8C6", "block", 0.45),  # уступы ярусов — светлая бирюза (лист 3DE0C7)
    "capL": pal("A6F7E8", "flat", 0.8),  # светлые пятнышки
    "gill": pal("3FCFBD", "flat", 0.6),  # светящийся низ шляпки (лист 52D9C2)
    "gillL": pal("94F6E4", "flat", 0.9),  # ламели — ярче
    "iris": pal("5AE6D6", "flat", 0.7),  # глаз — бирюза (лист 81F4E2)
    "eyeC": pal("8EF2E2", "flat", 1.0),  # ядро — светлая бирюза, не белое (лист 9BE8E3)
    "pupil": pal("123A40", "flat"),  # зрачок-щель (лист)
    "socket": pal("1E2A33", "flat"),  # глазница — тёмная
}
DARK = {"mouth", "socket", "pupil", "brow"}
HEAD = ((0.0, -7.4, 9.1), 8.6)  # лицо крупно: морда, оба глаза, брови и шов пасти

J = {k: Vector(v) for k, v in SK.resolved().items()}
SIDES = ((1, "L"), (-1, "R"))


def V(x, y, z):
    return Vector((x, y, z))


# ── общие формы ──────────────────────────────────────────────────────────────────────────────────────────────────
def put(b, tmp, keys):
    """Перенести детали в общий меш, ключ цвета — у каждой грани свой; нормали наружу, без меток граней."""
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    m = {v: b.bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        nf = b.bm.faces.new([m[v] for v in f.verts])
        nf.material_index = b._idx(keys[f])
        nf[b.player] = b.parts.index(b.part)
    tmp.free()


def loft(b, rings, keyf, cap0, cap1):
    """Замкнутая оболочка по кольцам одной длины: keyf(r, i) — ключ грани между кольцами r и r + 1 по ребру i."""
    tmp = bmesh.new()
    vs = [[tmp.verts.new(p) for p in ring] for ring in rings]
    keys = {}
    n = len(rings[0])
    for r in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            keys[tmp.faces.new([vs[r][i], vs[r][j], vs[r + 1][j], vs[r + 1][i]])] = keyf(r, i)
    keys[tmp.faces.new(vs[0][::-1])] = cap0
    keys[tmp.faces.new(vs[-1])] = cap1
    put(b, tmp, keys)


def blk(b, x0, x1, y0, y1, z0, z1, mat, ch=None, rz=0.0):
    """Крупный блок по границам: фаска — тем же цветом; границы в любом порядке (зеркало)."""
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    mass(b, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), ch=ch, rz=rz, mat=mat)


def omass(b, c, n, w, h, t, mat, ch=None, up=None):
    """Блок с фаской по нормали n: толщина t вдоль n, ширина w, высота h (вдоль up)."""
    u, v, n = basis(n, up)
    tmp = b._cube((w, h, t), min(w, h, t) * 0.22 if ch is None else ch)
    M = Matrix((u, v, n)).transposed()
    for vt in tmp.verts:
        vt.co = M @ vt.co + Vector(c)
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


def obar(b, p0, p1, w, d, ch, mat, ext=0.0):
    """Блок вдоль отрезка p0 → p1 (кость): сечение w (по x) × d, фаска ch тем же цветом."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized()
    u = (V(1, 0, 0) - ax * ax.x).normalized()
    v = ax.cross(u)
    tmp = b._cube((w, d, (p1 - p0).length + 2 * ext), ch)
    M = Matrix((u, v, ax)).transposed()
    c = (p0 + p1) / 2
    for vt in tmp.verts:
        vt.co = M @ vt.co + c
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


def prism(b, cx, cy, r, z0, z1, key, n=12, ch=0.15, top_key=None):
    """Гранёный барабан (ярус шляпки, ножка): n-угольник радиуса r (плоская грань — к морде), фаска сверху."""
    rot = math.pi / n

    def ring(rr, z):
        return [V(cx + rr * math.cos(rot + 2 * math.pi * k / n), cy + rr * math.sin(rot + 2 * math.pi * k / n), z)
                for k in range(n)]

    rings = [ring(r, z0), ring(r, z1 - ch), ring(r - ch, z1)] if ch > 0 else [ring(r, z0), ring(r, z1)]
    tk = top_key or key
    loft(b, rings, lambda rr, i: key if rr == 0 else tk, key, tk)


def nv(b):
    return len(b.bm.verts)


def xform(b, n0, M, pivot):
    """Повернуть всё построенное после вершины n0 матрицей M вокруг pivot (наклон шляпки)."""
    b.bm.verts.ensure_lookup_table()
    P = Vector(pivot)
    for i in range(n0, len(b.bm.verts)):
        v = b.bm.verts[i]
        v.co = M @ (v.co - P) + P


# ── тело: одна оболочка по сечениям ─────────────────────────────────────────────────────────────────────────────
# Половина сечения (доли полуширины и высоты) от середины брюха вверх по левому боку к середине спины: плоское брюхо
# со скосом, выпуклый бок, купол спины тремя ступенями (лист сзади: три яруса брони).
PROF = ((0.0, 0.0), (0.72, 0.0), (0.92, 0.13), (1.0, 0.3), (1.0, 0.55), (0.95, 0.65), (0.85, 0.65), (0.85, 0.79),
        (0.63, 0.79), (0.63, 0.91), (0.33, 0.91), (0.33, 1.0), (0.0, 1.0))
# (y, низ, верх, полуширина) — по листу сбоку: холка за головой 10.8 (лист 580 px), у ножки гриба 10.5, спина к крупу
# 9.8 → 8.9 → 7.9 → 6.8 → зад (905, 720) 5.9; брюхо 1.8 (лист 800 px); ширина — спереди и сзади ±4.1 … 4.8, круп ±3.0
TRUNK = ((-4.6, 3.0, 10.4, 4.1), (-3.4, 2.4, 10.8, 4.5), (-2.0, 2.0, 10.8, 4.7), (-0.4, 1.8, 10.5, 4.8),
         (1.2, 1.8, 9.8, 4.75), (2.6, 1.9, 8.9, 4.55), (3.8, 2.2, 7.9, 4.2), (4.9, 2.7, 6.8, 3.7), (5.7, 3.3, 5.9, 3.0))
Y_FRONT, Y_END = TRUNK[0][0] - 0.3, TRUNK[-1][0] + 0.3  # скосы торцов


def sec_at(y):
    T = TRUNK
    if y < T[0][0]:
        u = min(1.0, (T[0][0] - y) / 0.3)
        return T[0][1] + 0.3 * u, T[0][2] - 0.3 * u, T[0][3] - 0.35 * u
    if y > T[-1][0]:
        u = min(1.0, (y - T[-1][0]) / 0.3)
        return T[-1][1] + 0.25 * u, T[-1][2] - 0.25 * u, T[-1][3] - 0.35 * u
    for a, c in zip(T, T[1:]):
        if y <= c[0]:
            u = (y - a[0]) / (c[0] - a[0])
            return tuple(a[i] + (c[i] - a[i]) * u for i in (1, 2, 3))
    return T[-1][1:]


def body_half(y):
    zb, zt, hw = sec_at(y)
    return [(fx * hw, zb + fz * (zt - zb)) for fx, fz in PROF]


def full_ring(half, y):
    return [V(x, y, z) for x, z in half] + [V(-x, y, z) for x, z in reversed(half[1:-1])]


def build_trunk(b):
    ys = [Y_FRONT] + [r[0] for r in TRUNK] + [Y_END]
    rings = [full_ring(body_half(y), y) for y in ys]
    n = len(rings[0])
    h = len(PROF) - 1
    fz = [PROF[j if j <= h else 2 * h - j][1] for j in range(n)]
    ek = ["belly" if fz[i] <= 0.13 and fz[(i + 1) % n] <= 0.13 else "skin" for i in range(n)]
    loft(b, rings, lambda r, i: ek[i], "skin", "skin")
    # грудь — три кремовые ступени от подбородка к брюху (лист сбоку: горло (600, 720) → грудь (650, 760) → брюхо
    # (700, 795)); спереди кремовое уже тела (±3.2 против ±4.1)
    blk(b, -3.1, 3.1, -6.4, -3.9, 4.0, 5.3, "belly", ch=0.45)
    blk(b, -3.4, 3.4, -5.5, -3.2, 2.8, 4.4, "belly", ch=0.45)
    blk(b, -3.2, 3.2, -4.1, -0.8, 1.6, 3.1, "bellyD", ch=0.45)


# ── бородавки: квадратные блоки по спине и бокам — луч на поверхность, утоплены на 0.12 ──────────────────────────
# сверху (x, y, размер); сбоку (y, z, размер) — зеркально
WARTS_TOP = ((0.0, 3.1, 1.05), (0.0, 4.2, 0.95), (0.0, 5.15, 0.8), (2.3, 2.5, 0.95), (3.1, 3.7, 0.8),
             (2.5, -2.9, 0.95), (1.2, -3.7, 0.8))
WARTS_SIDE = ((0.3, 8.3, 0.95), (1.7, 7.4, 1.05), (3.2, 6.6, 0.9), (4.5, 5.5, 0.8))


def build_warts(b, bvh):
    def wart(o, d, s, key):
        loc, nrm, _, _ = bvh.ray_cast(Vector(o), Vector(d))
        if loc is None:
            return
        nrm = nrm.normalized()
        t = 0.55
        up = V(0, -1, 0) if abs(nrm.z) > 0.7 else None
        omass(b, loc + nrm * (t / 2 - 0.12), nrm, s, s, t, key, ch=0.12, up=up)

    for x, y, s in WARTS_TOP:
        for sx in ((1,) if x == 0 else (1, -1)):
            wart((sx * x, y, 25.0), (0, 0, -1), s, "wart")
    for y, z, s in WARTS_SIDE:
        for sx in (1, -1):
            wart((sx * 12.0, y, z), (-sx, 0, 0), s, "wart")


# ── голова: ярусы по высоте со скруглённым ступенчатым планом (как голова кита z8_whale) ─────────────────────────
def round_plan(yf, yb, hw, depth, n=4):
    """План яруса (x, y): перед скруглён четвертью эллипса ступенями (n ступеней от середины к боку), назад — до yb."""
    r = [(0.0, yf)]
    for k in range(1, n + 1):
        x0 = hw * math.sin(math.pi / 2 * (k - 1) / n)
        x1 = hw * math.sin(math.pi / 2 * k / n)
        d = depth * (1.0 - math.cos(math.pi / 2 * (k - 1) / n))
        if k > 1:
            r.append((x0, yf + d))
        r.append((x1, yf + d))
    r += [(hw, yb), (0.0, yb)]
    return r + [(-x, y) for x, y in reversed(r[1:-1])]


def inset(poly, e):
    if e <= 0:
        return list(poly)
    out = []
    n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = poly[i - 1], poly[i], poly[(i + 1) % n]
        d1 = Vector((x1 - x0, y1 - y0)).normalized()
        d2 = Vector((x2 - x1, y2 - y1)).normalized()
        n1, n2 = Vector((-d1.y, d1.x)), Vector((-d2.y, d2.x))
        m = (n1 + n2) * (e / (1.0 + n1.dot(n2)))
        out.append((x1 + m.x, y1 + m.y))
    return out


def zslab(b, pl, z0, z1, key, top_key=None, ch=0.14):
    """Ярус по плану pl от z0 до z1: фаска сверху, низ — без фаски."""
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pl, pl[1:] + pl[:1])) < 0:
        pl = pl[::-1]
    rings = [[V(x, y, z0) for x, y in pl]]
    if ch > 0:
        rings.append([V(x, y, z1 - ch) for x, y in pl])
    rings.append([V(x, y, z1) for x, y in inset(pl, ch)])
    tk = top_key or key
    loft(b, rings, lambda r, i: key if r == 0 else tk, key, tk)


HEAD_BACK = -3.2  # задний край ярусов головы — внутри груди (перед тела −4.9)
# (низ, верх, перед, полуширина, глубина скругления, ключ, ключ верха): шов пасти, верхняя челюсть, свод, темя
# (лист сбоку: кончик морды 540 px, шов 650 px, темя 580 px; спереди голова ±4.0, шов ±3.5)
HEAD_SLABS = (
    (7.62, 8.12, -8.5, 3.9, 2.5, "mouth", "mouth", 0.0),
    (8.0, 8.85, -8.8, 4.02, 2.6, "skin", "skin", 0.16),
    (8.75, 9.5, -8.45, 3.8, 2.5, "skin", "skinL", 0.18),
    (9.4, 10.2, -7.55, 3.4, 2.1, "skin", "skinL", 0.18),
    (10.1, 10.8, -6.3, 2.6, 1.5, "skin", "skinL", 0.16),
)
# нижняя челюсть — кремовая, два яруса (часть Jaw): верх под швом пасти; низ — подбородок ступенью
JAW_SLABS = (
    (5.05, 6.2, -7.25, 3.2, 2.0, "belly", "belly", 0.14),
    (6.1, 7.1, -8.15, 3.75, 2.4, "belly", "belly", 0.14),
    (7.0, 7.75, -8.6, 3.95, 2.55, "belly", "belly", 0.12),
)
# глаз на бугре по верху морды: смотрит вперёд, вбок и чуть вверх (лист: спереди виден целиком, сбоку — тоже)
EYE_C = (2.35, -7.25, 9.9)
EYE_N = (0.45, -0.85, 0.27)
EYE_R = 0.72
BROW_FIT = {"kind": 0.9, "stern": 0.55, "depth": 0.85, "len": 3.0, "tall": 1.25}


def build_head(b):
    b.seg("Head", "Body", tuple(J["neck"]), "head", "neck")
    for z0, z1, yf, hw, dep, key, tkey, ch in HEAD_SLABS:
        zslab(b, round_plan(yf, HEAD_BACK, hw, dep), z0, z1, key, tkey, ch=ch)
    for s, _ in SIDES:
        n = V(s * EYE_N[0], EYE_N[1], EYE_N[2]).normalized()
        e = V(s * EYE_C[0], EYE_C[1], EYE_C[2])
        omass(b, e - n * 0.95, n, 2.2, 1.9, 1.9, "skin", ch=0.45)  # бугор глаза
        reye(b, e + n * 0.03, n, EYE_R, side=s, sy=1.0, lid_mat="skin", brow_mat="brow", brow="block", slit=True,
             brow_fit=BROW_FIT)
    b.seg("Jaw", "Head", (0.0, -4.0, 7.7), "jaw")
    for z0, z1, yf, hw, dep, key, tkey, ch in JAW_SLABS:
        zslab(b, round_plan(yf, HEAD_BACK, hw, dep), z0, z1, key, tkey, ch=ch)
    b.seg("Body")


# ── гриб: ножка барабанами, шляпка ярусами, ламели снизу, пятнышки ──────────────────────────────────────────────
STEM = ((2.7, 8.6, 10.9, "stemD"), (2.2, 10.7, 12.4, "stem"), (1.85, 12.2, 13.9, "stem"))  # низ шире: ножка
# расходится в спину (лист сбоку 720–810 px у спины)  # (r, низ, верх, ключ)
STEM_Y = 0.2
CAP_C = (0.0, 0.5)  # центр шляпки (x, y) — чуть за ножкой (лист сбоку 780 px)
# ярусы (r, низ, верх) — лист спереди: ±6.0 (13.6–14.7), ±5.2, ±4.4, ±3.6, ±2.6, ±1.45 (верх 18.3)
CAP = ((6.0, 13.5, 14.75), (5.2, 14.65, 15.75), (4.4, 15.65, 16.6), (3.6, 16.5, 17.2), (2.6, 17.1, 17.8),
       (1.45, 17.7, 18.3))
GILL = (5.6, 13.15, 13.65)  # светящийся диск низа шляпки
LAMELLA = (1.7, 5.4, 13.35, 12.35, 12.9, 16)  # ламели: r от, r до, верх, низ у ножки, низ у края, сколько
CAP_TILT = -8.0  # шляпка назад: перед выше (лист сбоку и 3/4)
CAP_PIVOT = (0.0, STEM_Y, 11.0)
# пятнышки: (ярус, угол°) на уступе яруса и (ярус, угол°, высота доли) на боку яруса
SPOTS_TOP = ((0, 20), (0, 85), (0, 150), (0, 215), (0, 285), (1, 50), (1, 120), (1, 190), (1, 250), (1, 320),
             (2, 10), (2, 100), (2, 200), (2, 280), (3, 60), (3, 170), (3, 300), (4, 120))
SPOTS_SIDE = ((0, 240, 0.55), (0, 300, 0.45), (0, 30, 0.5), (0, 150, 0.5), (1, 270, 0.5), (1, 200, 0.5),
              (1, 340, 0.55), (2, 255, 0.5), (2, 90, 0.5))


def build_mushroom(b):
    b.seg("Cap", "Body", CAP_PIVOT, "sway")
    r0, z0, z1, key = STEM[0]
    prism(b, 0.0, STEM_Y, r0, z0, z1, key, n=8, ch=0.2)
    n0 = nv(b)
    for r, z0, z1, key in STEM[1:]:
        prism(b, 0.0, STEM_Y, r, z0, z1, key, n=8, ch=0.2)
    cx, cy = CAP_C
    r, z0, z1 = GILL
    prism(b, cx, cy, r, z0, z1, "gill", n=12, ch=0.0)
    ri, ro, zt, zbi, zbo, cnt = LAMELLA
    for k in range(cnt):
        a = 2 * math.pi * (k + 0.5) / cnt
        d = V(math.cos(a), math.sin(a), 0)
        c = V(cx, cy, 0)
        pts = [c + d * ri + V(0, 0, zt), c + d * ro + V(0, 0, zt), c + d * ro + V(0, 0, zbo), c + d * ri + V(0, 0, zbi)]
        b.plate(pts, t=0.14, mat="gillL")
    for i, (r, z0, z1) in enumerate(CAP):
        prism(b, cx, cy, r, z0, z1, "capD" if i == 0 else "cap", n=12, ch=0.18, top_key="capT")
    for i, deg in SPOTS_TOP:  # на уступе: между краем яруса и следующим ярусом
        r_out, _, z1 = CAP[i]
        r_in = CAP[i + 1][0]
        rr = (r_out - 0.18 + r_in) / 2
        a = math.radians(deg)
        w = min(0.62, (r_out - 0.18 - r_in) * 0.8)
        b.box((cx + rr * math.cos(a), cy + rr * math.sin(a), z1 + 0.03), (w, w, 0.3), rz=deg, mat="capL", bev=0.0)
    for i, deg, f in SPOTS_SIDE:  # на боку яруса: к центру грани двенадцатигранника
        r, z0, z1 = CAP[i]
        a = math.radians(round(deg / 30) * 30)
        rf = r * math.cos(math.pi / 12) + 0.06
        z = z0 + (z1 - z0 - 0.18) * f
        b.box((cx + rf * math.cos(a), cy + rf * math.sin(a), z), (0.36, 0.7, 0.42), rz=math.degrees(a), mat="capL",
              bev=0.0)
    xform(b, n0, Matrix.Rotation(math.radians(CAP_TILT), 3, "X"), CAP_PIVOT)
    b.seg("Body")
    # малые грибки на плечах: ножка дугой из спины вверх-наружу, шляпка двумя ярусами, светящийся низ
    for s, _ in SIDES:
        top = V(s * 5.05, 1.0, 9.95)
        sweep(b, [V(s * 2.6, 0.9, 7.8), V(s * 4.1, 1.0, 8.75), top], [0.95, 0.8, 0.68], "stemD", sides=8)
        prism(b, top.x, top.y, 1.25, 9.6, 9.95, "gill", n=10, ch=0.0)
        prism(b, top.x, top.y, 1.6, 9.85, 10.4, "cap", n=10, ch=0.14, top_key="capT")
        prism(b, top.x, top.y, 1.0, 10.3, 10.8, "cap", n=10, ch=0.12, top_key="capT")
        b.box((top.x, top.y, 10.82), (0.5, 0.5, 0.22), mat="capL", bev=0.0)
        for deg in (30, 150, 270):
            a = math.radians(deg)
            b.box((top.x + 1.3 * math.cos(a), top.y + 1.3 * math.sin(a), 10.42), (0.42, 0.42, 0.2), rz=deg,
                  mat="capL", bev=0.0)


# ── лапы ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def fingers(b, s, root_y, x0, z, specs, w, h, back, ch=0.13):
    """Пальцы-ласты веером вперёд: specs — [(сдвиг по x от x0, длина, угол°)]; на концах светлые кубики; ch = 0 —
    пальцы без фаски (задние: бюджет треугольников)."""
    for dx, L, a in specs:
        ang = math.radians(a)
        d = V(s * math.sin(ang), -math.cos(ang), 0.0)
        root = V(x0 + s * dx, root_y, z)
        c = root + d * (L / 2 - back / 2)
        if ch > 0:
            mass(b, (c.x, c.y, h / 2 - 0.02), (w, L + back, h), ch=ch, rz=s * a, mat="skinD")
        else:
            b.box((c.x, c.y, h / 2 - 0.02), (w, L + back, h), rz=s * a, mat="skinD", bev=0.0)
        t = root + d * (L - 0.05)
        b.box((t.x, t.y, 0.27), (w + 0.12, 0.62, 0.58), rz=s * a, mat="toe", bev=0.0)


def build_front(b):
    for s, t in SIDES:
        sh, el, wr, fi = (J[n + "_" + t] for n in ("sh", "el", "wr", "fi"))
        b.seg("UpperF" + t, "Body", tuple(sh), "leg", "hip")
        # наплечник — блок на плече (лист сбоку 665–750 × 610–650 px, спереди 135–180 px), над ним бородавка холки
        blk(b, s * 3.6, s * 6.15, -3.75, -0.75, 6.5, 9.4, "skinD", ch=0.55)
        blk(b, s * 2.4, s * 4.4, -3.3, -1.5, 9.0, 10.95, "skinD", ch=0.4)
        for zz, yy in ((8.35, -2.9), (7.35, -1.6)):  # квадраты на наплечнике (лист)
            blk(b, s * 6.0, s * 6.32, yy - 0.42, yy + 0.42, zz - 0.42, zz + 0.42, "wart", ch=0.08)
        # плечо — толстая колонна вниз к локтю
        obar(b, V(s * 4.5, sh.y, 7.4), el, 2.5, 2.9, 0.55, "skin", ext=0.4)
        b.seg("LowerF" + t, "UpperF" + t, tuple(el), "leg", "knee")
        obar(b, el, wr, 2.45, 2.6, 0.5, "skinD", ext=0.45)  # предплечье вперёд-вниз к запястью
        ex = abs(el.x)  # локоть — крупный блок (лист сбоку 630–735 × 750–820 px)
        blk(b, s * (ex - 1.3), s * (ex + 1.3), el.y - 1.5, el.y + 1.1, el.z - 1.2, el.z + 1.1, "skinD", ch=0.45)
        b.seg("PawF" + t, "LowerF" + t, tuple(wr), "paw", "ankle")
        ax = abs(wr.x)
        blk(b, s * (ax - 1.35), s * (ax + 1.25), wr.y - 1.0, wr.y + 0.9, -0.02, 1.15, "skinD", ch=0.35)
        fingers(b, s, wr.y - 0.7, wr.x, 0.0, ((-0.95, 1.75, -26.0), (-0.3, 2.1, -8.0), (0.35, 2.1, 9.0),
                                                (1.0, 1.75, 27.0)), 0.62, 0.5, 0.6)
    b.seg("Body")


def build_hind(b):
    for s, t in SIDES:
        hip, kn, an, to = (J[n + "_" + t] for n in ("hip", "kn", "an", "to"))
        b.seg("ThighB" + t, "Body", tuple(hip), "leg", "hip")
        # бедро — большой блок вперёд-вниз-наружу к колену (лист сбоку 785–915 × 690–805 px)
        obar(b, hip + V(-s * 0.4, 0.3, 0.4), kn, 2.9, 3.2, 0.65, "skin", ext=0.35)
        kx = abs(kn.x)
        blk(b, s * (kx + 1.0), s * (kx + 1.34), kn.y + 0.4, kn.y + 1.3, kn.z + 0.3, kn.z + 1.2, "wart", ch=0.08)
        b.seg("ShinB" + t, "ThighB" + t, tuple(kn), "leg", "knee")
        obar(b, kn, an, 2.05, 2.2, 0.45, "skinD", ext=0.4)  # голень назад-вниз к пятке
        b.seg("FootB" + t, "ShinB" + t, tuple(an), "paw", "ankle")
        blk(b, s * (abs(an.x) - 1.15), s * (abs(an.x) + 1.15), an.y - 1.1, an.y + 0.95, -0.02, 1.2, "skinD", ch=0.35)
        # длинная стопа вперёд к пальцам
        obar(b, V(an.x, an.y - 0.6, 0.42), V(to.x, to.y + 1.6, 0.4), 1.9, 0.82, 0.22, "skinD", ext=0.3)
        fingers(b, s, to.y + 1.75, to.x, 0.0, ((-0.85, 1.55, -22.0), (-0.28, 1.85, -7.0), (0.3, 1.85, 8.0),
                                                 (0.88, 1.55, 24.0)), 0.55, 0.45, 0.5, ch=0.0)
    b.seg("Body")


def build_tail(b):
    b.seg("Tail", "Body", tuple(J["tail0"]), "tail", "tail")
    # короткий хвостик назад-вниз (лист сбоку: корень (890, 730) → кончик (982, 752)); корень в крупе
    sweep(b, [V(0, 4.9, 4.7), V(0, 6.5, 4.1), V(0, 7.9, 3.7), V(0, 8.7, 3.55)], [2.1, 1.55, 0.95, 0.5], "skin",
          sides=8)
    b.seg("Body")


def build(b):
    b.body_at(tuple(J["mid"]))
    build_trunk(b)
    build_head(b)
    bvh = BVHTree.FromBMesh(b.bm)  # тело и голова — бородавки ставятся на их поверхность
    build_warts(b, bvh)
    build_tail(b)
    build_mushroom(b)
    build_front(b)
    build_hind(b)
    b.seg("Body")


CHECKS = {
    "B1": ("есть", "side, front: сидит на согнутых лапах — передние колонны с наплечником, кисть вперёд, пальцы "
                   "веером; задние сложены «Z» (колено вперёд-наружу, пятка назад, длинная стопа вперёд)"),
    "B2": ("есть", "side: шеи нет — голова ярусами задом в груди, одна масса с телом; холка за головой выше всего"),
    "B3": ("есть", "side, back: широкое приземистое тело — одна оболочка, купол спины тремя ступенями, круп опущен; "
                   "грудь кремовыми ступенями, короткий хвостик"),
    "B4": ("есть", "face_front, face_q34: светящиеся бирюзовые глаза со щелью на буграх морды под тёмными брусами "
                   "бровей; пасть — сомкнутый тёмный шов вдоль морды, без губ, зубов и языка"),
    "B5": ("есть", "крыльев нет — по листу; пальцы-ласты со светлыми кубиками"),
    "B6": ("есть", "огромный светящийся гриб из спины: светлая ножка, шляпка шестью ярусами с пятнышками, веер "
                   "светящихся ламелей снизу; два малых грибка на плечах; бородавки-блоки по спине и бокам"),
}
