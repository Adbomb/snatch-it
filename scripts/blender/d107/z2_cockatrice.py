"""z2 · Кактусовый кокатрикс (Cactus Cockatrice) по кубическому листу владельца (2026-12-16) — модуль вида D107.

Кто это: сказочный кокатрикс пустыни (зона 2): петушиная голова на теле ящера-дракончика, стоит прямо на двух птичьих
лапах, кожистые крылья подняты, длинный чешуйчатый хвост ложится на песок. Подпись — живой кактус: гребень из четырёх
подушек опунции веером и бородка — две подушки под клювом, на концах гребня и хвоста светятся розовые цветы.
Слова владельца: «фэнтези. Петушиная голова на теле ящера-дракончика, две лапы, кожистые крылья, длинный чешуйчатый
хвост. Гребень и бородка — цветущие пластины кактуса, светятся.»
Что делает: модуль вида для d107_kit.py по рецепту кубического листа (мамонт set9, зона 1): крупные массы с фаской —
корпус и шея гранёными клиньями по сечениям (loft8m, как у Островоспина: одна связная масса, голова приросла к шее),
пластины чешуи — ступени-накладки на поверхности (кремовый щиток груди рядами-шевронами на красно-коричневой кайме,
тёмные пластины по бокам шеи и корпуса, светлые плитки хребта с колючками), голова — маска, череп, клюв-крюк (loft),
крылья летучей мыши — зелёные кости и бурые перепонки веером с рваным краем (как у горгульи z10), бедро-окорок,
пятка назад, плюсна вниз-вперёд, три пальца вперёд и один назад; хвост — сплошная сужающаяся дуга (sweep, урок 5) в
двух частях рига, светлое брюхо — вторая дуга ниже; на конце — три подушки опунции с цветами.
Лицо — D108: светящийся жёлтый глаз без зрачка (как на листе) в тёмной глазнице под красно-коричневой бровью-брусом
(reye, brow="block"), клюв сомкнут, рта и языка нет; суровое лицо (Эпический, Легендарный) даёт общий код глаза
(D107_MOOD=stern).
Скелет — `z2_cockatrice_skel.py` (замер листа; поза листа — поза модели).
Зависит от: d107_kit.py (построитель T, рендер), d107_parts.py (mass, octo, pal, reye, sweep), z2_cockatrice_skel.py,
pilot/turnaround_blockout.py (basis), Blender (bmesh, mathutils).
"""

import math
import os

import bmesh
import z2_cockatrice_skel as SK
from d107_parts import mass, octo, pal, reye, sweep
from mathutils import Euler, Matrix, Vector
from turnaround_blockout import basis

META = {
    "num": "z2-02", "id": "Z2CactusCockatrice", "en": "Cactus Cockatrice", "ru": "Кактусовый кокатрикс",
    "biome": "Зона 2 «пустыня»", "stage": "z2", "body": "2.5 двуногий (птичьи лапы) + крылья летучей мыши (2.2)",
    "ref": "z2_cockatrice_voxel.png (2026-12-16)",
    "changes": [
        "Лист в нашем кубическом языке: крупные массы с фаской вместо мелких кубиков листа (рецепт мамонта); "
        "чешуя — ряды пластин-ступеней (щиток груди 7 рядов вместо 9 шевронов листа, по 3–4 пластины на боках шеи и "
        "корпуса, плитки хребта), а не каждая плитка листа",
        "Хвост — сплошная сужающаяся дуга (урок 5), а не звенья листа; светлое брюхо хвоста — полосой снизу; конец "
        "хвоста уходит влево и лежит на земле, как на листе спереди и сзади",
        "Лицо — фэнтези-глаз D108 (жёлтый светящийся миндаль без зрачка, как на листе) в тёмной глазнице под "
        "бровью-брусом; у доброго лица брови почти ровные (на листе — V к клюву, это суровое лицо)",
        "Гребень — 4 подушки опунции веером, как сбоку на листе (на листе спереди — одна колонна: подушки плоские), "
        "цветы на концах; колючки — мелкие, только на подушках, бородке, хребте и пальцах крыла",
    ],
}

# ── цвета — пипеткой с листа (scratch: медианы 5×5 у узнаваемых точек видов сбоку, спереди и сзади), без
# затемнения под студийный свет (урок 9): зелень чешуи 7E9451 / 839C56 / 99AF63, гребень 7CA05E / 8DA960, бровь
# C67C58, маска D07B61, щека E7BD80, клюв EBB25A / C5884F, глаз FFEC9D, щиток груди D4BA7A, кайма B76A57, хвост снизу
# 977B57, лапы A57455 / 8D6750, щитки плюсны D5A171, когти BDB298, перепонка A9745D / A7815E, цветок FB99B3
PALETTE = {
    "body": pal("7FA057", "ring"),  # плитки чешуи тела, шеи, окороков, хвоста (лист 839C56 / 99AF63 / 7E9451)
    "bodyD": pal("668647", "ring"),  # основа под плитками — швы между ними (лист: тёмные зазоры 486146 → 6A8A4B)
    "ridge": pal("97B064", "block"),  # плитки хребта — светлее (лист сзади 91AB5E / 95AD61)
    "cactus": pal("86AD5C", "ring"),  # подушки опунции: гребень, бородка, конец хвоста
    "mask": pal("D07B61", "ring"),  # красная маска вокруг глаза
    "brow": pal("A85A42", "block"),  # бровь-брус — темнее маски (лист C67C58 в тени)
    "cheek": pal("E7BD80", "block"),  # светлая щека за глазом
    "beak": pal("EDB55D", "flat"),
    "beakD": pal("C5884F", "flat"),
    "cream": pal("DCC283", "ring"),  # щиток груди
    "border": pal("B76A57", "block"),  # красно-коричневая кайма щитка
    "belly": pal("AA8B62", "ring"),  # испод хвоста
    "leg": pal("A57455", "ring"),  # плюсна, стопа, пальцы
    "scute": pal("D5A171", "block"),  # щитки спереди плюсны
    "claw": pal("E8DEC0", "block"),  # когти лап и крыльев
    "spike": pal("E6DAB0", "flat"),  # колючки
    "bone": pal("8FAB5F", "block"),  # кости крыла — светло-зелёные
    "memb": pal("B47F5F", "block"),  # перепонка — бурая
    "petal": pal("F795B5", "flat", 0.5),  # цветы светятся (слово владельца)
    "petalD": pal("E0608F", "flat", 0.35),  # внутренний ряд лепестков
    "fcenter": pal("F8DA6A", "flat", 0.9),
    # фэнтези-глаз (reye F, без зрачка, как на листе): жёлтый, светится, ядро светлее (FFEC9D)
    "iris": pal("F4C84A", "flat", 0.8),
    "eyeC": pal("FFEC9D", "flat", 1.0),
    "pupil": pal("3A2414", "flat"),
    "socket": pal("4A2620", "flat"),
}
DARK = {"socket", "pupil"}
HEAD = ((0.0, -6.0, 16.6), 7.6)  # лицо крупно (с гребнем)
# бровь-брус reye: глаз маленький (r 0.42) — подгонка урока 9; добрый — низ над верхом миндаля, суровый — клином
BROW_FIT = {"kind": 1.05, "stern": 0.6, "depth": 0.75, "len": 1.95, "tall": 1.45}  # круг 2: не выходит из силуэта
EYE_R = 0.42

J = {k: Vector(v) for k, v in SK.resolved().items()}
SIDES = ((1, "L"), (-1, "R"))


def V(x, y, z):
    return Vector((x, y, z))


def cube(b, x0, x1, y0, y1, z0, z1, mat):
    """Блок без фаски по границам (пластины-ступени, дёшево по треугольникам)."""
    b.box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), mat=mat, bev=0.0)


def obox(b, c, n, su, sv, t, mat, ch=0.0, up=None):
    """Блок по нормали n (оси basis(n, up): u, v, n) с центром c — пластины чешуи на наклонной поверхности."""
    u, v, n = basis(Vector(n), up)
    tmp = b._cube((su, sv, t), ch)
    M = Matrix((u, v, n)).transposed()
    for vt in tmp.verts:
        vt.co = M @ vt.co + Vector(c)
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


def obar(b, p0, p1, w, d, ch, mat, ext=0.0, uref=(1, 0, 0)):
    """Блок вдоль отрезка p0 → p1 (кость крыла, палец): сечение w (ближе к uref) × d, фаска ch тем же цветом."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0).normalized()
    ref = Vector(uref)
    u = (ref - ax * ref.dot(ax)).normalized()
    v = ax.cross(u)
    tmp = b._cube((w, d, (p1 - p0).length + 2 * ext), ch)
    M = Matrix((u, v, ax)).transposed()
    c = (p0 + p1) / 2
    for vt in tmp.verts:
        vt.co = M @ vt.co + c
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


# ── гранёная масса по кольцам (как z1_saur.loft8m): сечение — прямоугольник со срезанными углами ─────────────────
def _oct(hu, hv, ch):
    return ((hu, -hv + ch), (hu, hv - ch), (hu - ch, hv), (-hu + ch, hv), (-hu, hv - ch), (-hu, -hv + ch),
            (-hu + ch, -hv), (hu - ch, -hv))


def sec_at(R, t):
    """Кольцо (t, сдвиг, hu, hv, фаска) на t — по прямой между соседними кольцами R (за краями — продолжение)."""
    k = max(0, min(len(R) - 2, next((i for i in range(len(R) - 1) if t <= R[i + 1][0]), len(R) - 2)))
    a = (t - R[k][0]) / (R[k + 1][0] - R[k][0])
    return tuple(R[k][j] + (R[k + 1][j] - R[k][j]) * a for j in range(5))


def capped(rings, cap):
    """Кольца с фасками торцов (как в loft8m): крайнее кольцо уже на cap и стоит на конце, полное — на cap внутрь."""
    R = sorted(rings)
    c0, c1 = cap
    if c0 > 0:
        t, cv, hu, hv, ch = R[0]
        R[0] = (t + c0, cv, hu, hv, ch)
        R.insert(0, (t, cv, hu - c0, hv - c0, max(ch - c0 * 0.5, 0.04)))
    if c1 > 0:
        t, cv, hu, hv, ch = R[-1]
        R[-1] = (t - c1, cv, hu, hv, ch)
        R.append((t, cv, hu - c1, hv - c1, max(ch - c1 * 0.5, 0.04)))
    return R


def loft8m(b, org, ax, u, v, rings, mat, cap=(0.0, 0.0)):
    """Гранёная масса по кольцам (t, сдвиг по v, полуразмер по u, по v, фаска) вдоль оси ax от org."""
    R = capped(rings, cap)
    P = []
    for t, cv, hu, hv, ch in R:
        c = org + ax * t + v * cv
        P.append((c, [c + u * a + v * w for a, w in _oct(hu, hv, min(ch, hu - 0.01, hv - 0.01))]))
    tmp = bmesh.new()
    vm = {}

    def add(pts, out):
        if (pts[1] - pts[0]).cross(pts[2] - pts[0]).dot(out) < 0:
            pts = pts[::-1]
        vs = []
        for p in pts:
            kk = (round(p.x, 5), round(p.y, 5), round(p.z, 5))
            if kk not in vm:
                vm[kk] = tmp.verts.new(p)
            vs.append(vm[kk])
        tmp.faces.new(vs)

    for k in range(len(P) - 1):
        (ca, ra), (cb, rb) = P[k], P[k + 1]
        for i in range(8):
            j = (i + 1) % 8
            q = [ra[i], ra[j], rb[j], rb[i]]
            add(q, (q[0] + q[1] + q[2] + q[3]) / 4 - (ca + cb) / 2)
    add(list(P[0][1]), -ax)
    add(list(P[-1][1]), ax)
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


# ── корпус и шея ─────────────────────────────────────────────────────────────────────────────────────────────────
# Корпус — клин вдоль y (y, полуширина, низ, верх, фаска): грудь выпячена вперёд (лист сбоку 582 на 590–660 px),
# брюхо уходит назад к пахам, спина от шеи (715, 560) к корню хвоста (850, 665); спереди ± 2.35 (лист 222–340 px).
# Круг 2: зад корпуса уже (± 2.0 → 1.5) — бёдра-окорока выходят из силуэта, как на листе; верх груди ниже (11.4) —
# над ним видна шея; перед груди на 0.4 назад (с каймой — 582 px листа, как сбоку).
TORSO = ((-6.55, 1.8, 7.8, 10.3, 0.55), (-5.9, 2.2, 6.4, 11.0, 0.7), (-4.8, 2.35, 5.1, 11.3, 0.75),
         (-3.0, 2.3, 4.3, 11.3, 0.75), (-1.0, 2.0, 4.0, 10.9, 0.7), (1.0, 1.85, 4.2, 9.6, 0.6),
         (2.8, 1.5, 4.9, 8.4, 0.5))
TORSO_CAP = (0.3, 0.3)
TORSO_R = [(y, (z0 + z1) / 2, hw, (z1 - z0) / 2, ch) for y, hw, z0, z1, ch in TORSO]  # кольца loft8m
# Шея — клин вдоль z (z, центр по y, полуширина, полуглубина, фаска): толстая и почти отвесная (лист: перед 600–620,
# зад 700 px; спереди ± 1.7); низ — внутри корпуса, верх — внутри черепа
NECK = ((10.2, -3.9, 1.95, 2.1, 0.7), (12.4, -4.05, 1.7, 1.85, 0.62), (14.4, -4.15, 1.6, 1.7, 0.58),
        (16.3, -4.2, 1.5, 1.55, 0.52))
TILE_IN, TILE_OUT = 0.2, 0.13  # плитка чешуи: вход в поверхность и выступ над ней


def torso_front(z):
    """Перед корпуса и шеи по оси x = 0 на высоте z (наименьший y) — к нему прижимается щиток груди."""
    R = capped(TORSO_R, TORSO_CAP)
    best = None
    y = R[0][0]
    while y <= R[-1][0]:
        _, cv, hu, hv, _ = sec_at(R, y)
        if cv - hv <= z <= cv + hv:
            best = y
            break
        y += 0.01
    N = sorted(NECK)
    if N[0][0] <= z <= N[-1][0]:
        _, cy, _, hd, _ = sec_at(N, z)
        best = min(best, cy - hd) if best is not None else cy - hd
    return best


def front_frame(z):
    """Точка переда груди на высоте z и нормаль наружу (вперёд, с наклоном по скату груди)."""
    y0 = torso_front(z)
    dydz = (torso_front(z + 0.35) - torso_front(z - 0.35)) / 0.7
    return V(0, y0, z), Vector((0.0, -1.0, dydz)).normalized()


def tiles_side(b, R, y_rng, z0, rows, h, w, gap, skip, mat="body"):
    """Чешуя боков (лист: крупные плитки рядами со швами): блоки на плоской части бока клина R (вдоль y) рядами
    кирпичной кладкой; между плитками — шов цвета основы. Плитка — только там, где под ней ровный бок (обрезается по
    фаскам сечения, слишком низкая — пропуск), skip(y0, y1, z0, z1) — закрытые места (бедро, щиток)."""
    for k in range(rows):
        za, zb = z0 + k * (h + gap), z0 + k * (h + gap) + h
        y = y_rng[0] + (0.0 if k % 2 == 0 else (w + gap) / 2)
        while y + w <= y_rng[1] + 1e-6:
            ya, yb = y, y + w
            y += w + gap
            lo, hi, hus = -1e9, 1e9, []
            for yy in (ya, (ya + yb) / 2, yb):
                _, cv, hu, hv, ch = sec_at(R, yy)
                lo, hi = max(lo, cv - hv + ch), min(hi, cv + hv - ch)
                hus.append(hu)
            z_a, z_b = max(za, lo + 0.05), min(zb, hi - 0.05)
            if z_b - z_a < h * 0.6 or skip(ya, yb, z_a, z_b):
                continue
            for s, _ in SIDES:
                x0, x1 = sorted((s * (min(hus) - TILE_IN), s * (max(hus) + TILE_OUT)))
                cube(b, x0, x1, ya, yb, z_a, z_b, mat)


def thigh_hidden(ya, yb, za, zb):
    """Плитка корпуса за бедром (бедро y −2.3…2.0, верх 8.35) или под щитком груди — не нужна."""
    return (zb < 8.6 and yb > -2.6 and ya < 2.3) or ya < torso_front((za + zb) / 2) + 0.9


def build_body(b):
    Y, X, Z = V(0, 1, 0), V(1, 0, 0), V(0, 0, 1)
    loft8m(b, V(0, 0, 0), Y, X, Z, TORSO_R, "bodyD", cap=TORSO_CAP)
    tiles_side(b, capped(TORSO_R, TORSO_CAP), (-5.6, 2.7), 4.5, 4, 1.45, 1.9, 0.18, thigh_hidden)
    build_chest(b)


# Щиток груди (лист спереди: кайма ± 2.2, крем ± 1.65, от горла под бородкой 11.4 до низа брюха 4.6): кайма —
# сплошная гранёная лента по переду груди (сбоку видна красно-коричневой полосой, как на листе), по ней — ряды
# кремовых пластин-шевронов внахлёст. BIB — (z, полуширина каймы); CREAM — (z, полуширина крема)
BIB = ((11.75, 1.55), (10.9, 1.85), (9.9, 2.05), (8.9, 2.12), (7.9, 2.08), (6.9, 1.98), (5.9, 1.82), (4.95, 1.58),
       (4.45, 1.3))
BIB_D = (0.42, 0.26)  # кайма: вход под поверхность, выступ над ней
CREAM = ((11.15, 1.2), (10.2, 1.4), (9.25, 1.53), (8.3, 1.56), (7.35, 1.5), (6.4, 1.41), (5.45, 1.27))


def band(b, rings, mat, cap=0.12):
    """Гранёная лента по кольцам (центр, нормаль-глубина n, полуширина по x, полуглубина по n, фаска) — кольца
    вдоль кривой (кайма груди); торцы закрыты."""
    tmp = bmesh.new()
    loops = []
    for c, n, hu, hd, ch in rings:
        loops.append([tmp.verts.new(c + V(1, 0, 0) * a + n * w) for a, w in _oct(hu, hd, min(ch, hu - 0.01, hd - 0.01))])
    for r0, r1 in zip(loops, loops[1:]):
        for i in range(8):
            j = (i + 1) % 8
            tmp.faces.new([r0[i], r0[j], r1[j], r1[i]])
    tmp.faces.new(loops[0][::-1])
    tmp.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


def build_chest(b):
    din, dout = BIB_D
    rings = []
    for z, hb in BIB:
        p, n = front_frame(z)
        rings.append((p + n * ((dout - din) / 2), n, hb, (din + dout) / 2, 0.14))
    band(b, rings, "border")
    for k, (zc, hc) in enumerate(CREAM):
        p, n = front_frame(zc)
        u, v, _ = basis(n)
        t = 0.3
        off = dout - 0.1 + t / 2 + (0.05 if k % 2 else 0.0)  # соседние ряды — на разной глубине (без общих граней)
        obox(b, p + n * off + v * 0.08, n, hc * 2, 1.04, t, "cream", ch=0.1)
        obox(b, p + n * off - v * 0.56, n, hc * 0.85, 0.34, t, "cream")  # «зуб» шеврона


def build_neck(b):
    b.seg("Neck", "Body", tuple(J["neck0"]), "head", "neck")
    loft8m(b, V(0, 0, 0), V(0, 0, 1), V(1, 0, 0), V(0, 1, 0), NECK, "bodyD", cap=(0.0, 0.0))
    # плитки по бокам шеи (лист сбоку: столбцы плиток по шее до затылка): два столбца кладкой, вход 0.2, выступ 0.13
    N = sorted(NECK)
    for z0, z1, ya, yb in ((11.35, 12.6, -5.3, -4.02), (11.35, 12.6, -3.86, -2.75), (12.75, 14.1, -4.7, -3.35),
                           (12.75, 14.1, -5.3, -4.86), (12.75, 14.1, -3.19, -2.85), (14.25, 15.3, -3.9, -2.95)):
        _, cy0, hw0, hd0, ch0 = sec_at(N, z0)
        _, cy1, hw1, hd1, ch1 = sec_at(N, z1)
        ya, yb = max(ya, cy0 - hd0 + ch0, cy1 - hd1 + ch1), min(yb, cy0 + hd0 - ch0, cy1 + hd1 - ch1)
        if yb - ya < 0.3:
            continue
        for s, _ in SIDES:
            x0, x1 = sorted((s * (min(hw0, hw1) - TILE_IN), s * (max(hw0, hw1) + TILE_OUT)))
            cube(b, x0, x1, ya, yb, z0, z1, "body")
    b.seg("Body")


# ── голова петуха: маска, череп, клюв-крюк, глаз под бровью, щека, бородка, гребень опунции ──────────────────────
# Лист сбоку: маска 575–650 × 420–495 px, темя 410, затылок переходит в пластины шеи; спереди ± 46 px. Клюв: корень
# 575 / 585, кончик-крюк (532, 490); спереди ± 0.9.
MASK = ((0.0, -5.75, 15.45), (3.7, 2.2, 2.8), 0.7)  # центр, размер, фаска
SKULL = ((0.0, -4.4, 16.0), (3.3, 3.6, 3.0), 0.7)


def flower(b, base, n, r=0.55):
    """Цветок опунции (лист: розовая чашка-лотос с жёлтой серединой, светится): 5 лепестков наружу и 3 внутренних
    темнее, середина — восьмигранник. base — на 0.12 внутри подушки: лепестки растут из него (цветок сидит на
    пластине, не висит)."""
    base, n = Vector(base), Vector(n).normalized()
    u, v, _ = basis(n)
    for k in range(8):
        inner = k >= 5
        a = math.radians(k * 72 + 18) if not inner else math.radians((k - 5) * 120 + 54)
        e = u * math.cos(a) + v * math.sin(a)
        lean = math.radians(22 if inner else 50)  # наружу от оси цветка
        ax = (n * math.cos(lean) + e * math.sin(lean)).normalized()
        ln = r * (0.95 if inner else 1.15)
        c = base + ax * (ln / 2 + 0.02)
        pn = ax.cross(n.cross(e)).normalized()  # лепесток лежит в плоскости (ось лепестка, касательная цветка)
        obox(b, c, pn, r * (0.62 if inner else 0.72), ln, 0.1, "petalD" if inner else "petal", up=ax)
    octo(b, base + n * (r * 0.38), n, r * 0.3, r * 0.5, "fcenter")


def pad(b, c, w, h, t, nrm=(1, 0, 0), tilt=0.0, spikes=(), rim=(), flower_at=None, fr=0.55):
    """Подушка опунции (лист: плоский овал с колючками): два восьмигранника ступенью — край тоньше (0.55 t), середина
    толще (t, 0.78 размера); w × h — ширина и высота овала в плоскости с нормалью nrm (вверх — z), tilt — наклон в
    плоскости (плюс — верх к −y при nrm = +x). Колючки — мелкие светлые шипы: spikes — на лицевых сторонах (u, v в
    долях полуразмера, сторона ±1), rim — по краю (угол, градусы от верха); основание в подушке, насквозь не
    проходят. Цветок — у края по углу flower_at."""
    c, nrm = Vector(c), Vector(nrm).normalized()
    sx, sy = w / 2 / 0.924, h / 2 / 0.924
    octo(b, c, nrm, 1.0, t * 0.55, "cactus", sx=sx, sy=sy, tilt=tilt)
    octo(b, c, nrm, 0.78, t, "cactus", sx=sx, sy=sy, tilt=tilt)
    u, v, n = basis(nrm)
    tr = math.radians(tilt)
    uu, vv = u * math.cos(tr) + v * math.sin(tr), -u * math.sin(tr) + v * math.cos(tr)

    def at(a):  # точка края овала под углом a (0 — верх) и направление наружу
        a = math.radians(a)
        d = (-uu * math.sin(a) * sx + vv * math.cos(a) * sy)
        return c + d * 0.9, (-uu * math.sin(a) / sx + vv * math.cos(a) / sy).normalized()

    for lu, lv, side in spikes:
        p = c + uu * lu * w / 2 * 0.6 + vv * lv * h / 2 * 0.6 + n * side * t / 2
        b.spike(p - n * side * 0.08, p + n * side * 0.32, 0.12, 0.12, mat="spike")
    for a in rim:
        p, d = at(a)
        b.spike(p - d * 0.05, p + d * 0.36, 0.13, 0.13, mat="spike")
    if flower_at is not None:
        p, d = at(flower_at)
        flower(b, p - d * 0.05, d, fr)


# Гребень — 4 подушки веером в плоскости симметрии (центр, ширина, высота, толщина, наклон: плюс — верх вперёд,
# радиус цветка), лист сбоку: 1 — 548–590 × 385–445, 2 — 580–622 × 350–420, 3 — 625–685 × 335–430 (главная),
# 4 — 668–730 × 375–440; цветы на концах — (556, 385), (592, 345), (665, 318), (728, 370). Круг 2: подушка 1 выше и
# дальше от лица (спереди закрывала перемычку бровей; на листе спереди гребень — колонна над головой)
COMB = (((0.0, -6.75, 17.6), 1.6, 2.4, 1.0, 30.0, 0.55), ((0.0, -5.75, 18.45), 1.7, 3.1, 1.1, 12.0, 0.62),
        ((0.0, -3.75, 18.7), 2.4, 4.1, 1.25, -4.0, 0.8), ((0.0, -2.2, 17.75), 1.95, 2.8, 1.05, -38.0, 0.62))
COMB_SPIKES = (((0.3, 0.4, 1), (-0.4, -0.1, -1)), ((0.2, 0.5, -1), (-0.3, 0.0, 1)),
               ((0.4, 0.3, 1), (-0.3, -0.2, 1), (0.3, 0.1, -1), (-0.35, 0.45, -1)), ((0.25, 0.4, 1), (-0.3, 0.0, -1)))
COMB_RIM = ((-70.0,), (75.0,), (-60.0, 65.0), (80.0,))


def build_head(b):
    b.seg("Head", "Neck", (0.0, -4.0, 15.0), "head", "neck")
    (c, s, ch) = SKULL
    mass(b, c, s, ch=ch, mat="bodyD")
    (c, s, ch) = MASK
    mass(b, c, s, ch=ch, mat="mask")
    # клюв жёлтый, сомкнут: верх — крюк из маски вперёд и вниз (loft с коньком), низ — короткий клин под ним темнее
    b.loft([(V(0, -6.55, 15.2), V(0, -1, -0.1), 1.75, 1.7), (V(0, -7.6, 15.05), V(0, -1, -0.35), 1.3, 1.3),
            (V(0, -8.3, 14.6), V(0, -0.6, -0.8), 0.72, 0.72), (V(0, -8.6, 14.0), V(0, -0.1, -1), 0.12, 0.12)],
           mat="beak", ridge=0.62)
    b.spike(V(0, -6.6, 14.55), V(0, -7.85, 14.42), 1.05, 0.42, mat="beakD")
    # бровь-перемычка над клювом: брусья reye от носа наружу, между ними — брус бровей (на листе спереди брови
    # сходятся над клювом к основанию гребня)
    mass(b, (0, -6.75, 16.62), (1.5, 0.7, 0.62), ch=0.18, mat="brow")
    for s, t in SIDES:
        # глаз — на фаске маски (перед и бок сходятся под 45°), смотрит вперёд-вбок, как на листе спереди
        n = Vector((s * 0.74, -0.67, 0.0)).normalized()
        c = Vector((s * 1.47, -6.47, 15.72))
        reye(b, c + n * 0.02, n, EYE_R, side=s, sy=1.0, lid_mat="mask", brow_mat="brow", brow="block", slit=False,
             brow_fit=BROW_FIT)
        # щека — светлое пятно за глазом на боку маски (лист 612–648 × 458–495 px): тонкая плита, выступ 0.1
        x0, x1 = sorted((s * 1.68, s * 1.92))
        mass(b, ((x0 + x1) / 2, -5.3, 14.85), (x1 - x0, 1.15, 1.05), ch=0.1, mat="cheek")
        # бородка — подушка опунции под клювом (лист: две подушки спереди 250–315 px, сбоку 565–612 × 495–560)
        pad(b, (s * 0.52, -6.5, 12.95), 1.75, 2.75, 0.9, nrm=(1, 0, 0), tilt=6.0,
            spikes=((0.2, -0.3, s), (-0.4, -0.6, s)), rim=(180.0, -120.0))
    # гребень: четыре подушки из темени; основания — в черепе и маске
    for k, ((cc, w, h, t, tilt, fr), sp, rim) in enumerate(zip(COMB, COMB_SPIKES, COMB_RIM)):
        pad(b, cc, w, h, t, nrm=(1, 0, 0), tilt=tilt, spikes=sp, rim=rim, flower_at=0.0, fr=fr)
    b.seg("Body")

# ── крылья летучей мыши: зелёные кости, бурые перепонки веером с рваным краем (как у горгульи z10) ────────────────
def ragged(A, B, apex, depth, n, jag):
    """Рваный ступенчатый нижний край перепонки от A к B: вогнутая дуга (глубина depth к середине, к вершине apex)
    ступенями — n полок, у каждой своя глубина (jag — сдвиги, чтобы край был рваным)."""
    A, B, apex = Vector(A), Vector(B), Vector(apex)
    up = (apex - (A + B) / 2).normalized()
    pts = []
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        dep = max(0.05, depth * math.sin(math.pi * (t0 + t1) / 2) + jag[i % len(jag)])
        pts += [A.lerp(B, t0) + up * dep, A.lerp(B, t1) + up * dep]
    return pts


def fan(b, apex, ring, t=0.16, mat="memb"):
    """Перепонка-веер: пластина толщиной t по контуру [apex] + ring, грани — треугольники от вершины apex."""
    pts = [Vector(apex)] + [Vector(p) for p in ring]
    nrm = Vector((0.0, 0.0, 0.0))
    for i, a in enumerate(pts):
        c = pts[(i + 1) % len(pts)]
        nrm += V((a.y - c.y) * (a.z + c.z), (a.z - c.z) * (a.x + c.x), (a.x - c.x) * (a.y + c.y))
    nrm = nrm.normalized() * (t / 2)
    tmp = bmesh.new()
    top = [tmp.verts.new(p + nrm) for p in pts]
    bot = [tmp.verts.new(p - nrm) for p in pts]
    for i in range(1, len(pts) - 1):
        if (pts[i] - pts[0]).cross(pts[i + 1] - pts[0]).length < 1e-5:
            continue
        tmp.faces.new([top[0], top[i], top[i + 1]])
        tmp.faces.new([bot[0], bot[i + 1], bot[i]])
    k = len(pts)
    for i in range(k):
        j = (i + 1) % k
        tmp.faces.new([top[j], top[i], bot[i], bot[j]])
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


def build_wings(b):
    for s, t in SIDES:
        R, E, W, Sp = (J[n + "_" + t] for n in ("wr0", "wel", "wwr", "wsp"))
        F1a, F1, F2a, F2, F3, Tr = (J[n + "_" + t] for n in ("f1a", "f1", "f2a", "f2", "f3", "wtr"))
        b.seg("Wing" + t, "Body", tuple(R), "wing")
        # перепонки (лист: бурые, край между кончиками пальцев рваный ступенями): внутренняя — запястье, палец 3,
        # край к спине, корень; между пальцами 3 и 2; между 2 и 1
        fan(b, W, [F3] + ragged(F3, Tr, W, 0.55, 3, (0.1, -0.12, 0.15)) + [Tr, R])
        fan(b, W, [F2a, F2] + ragged(F2, F3, W, 0.7, 3, (-0.1, 0.2, -0.05)) + [F3])
        fan(b, F2a, [W, F1a, F1] + ragged(F1, F2, F2a, 0.85, 4, (0.12, -0.18, 0.22, -0.08)) + [F2])
        # кости: плечо и предплечье толще, пальцы тоньше к концу; узлы на сгибах
        nrm = (F1a - W).cross(F3 - W).normalized()
        for p0, p1, w in ((R, E, 1.0), (E, W, 0.9), (W, F1a, 0.72), (F1a, F1, 0.6), (W, F2a, 0.6), (F2a, F2, 0.5),
                          (W, F3, 0.55)):
            obar(b, p0, p1, w, w, 0.0, "bone", ext=w * 0.3, uref=nrm)
        b.box(tuple(W), (1.0, 1.0, 1.0), mat="bone", bev=0.0)
        b.box(tuple(E), (0.95, 0.95, 0.95), mat="bone", bev=0.0)
        b.box(tuple(F1a), (0.66, 0.66, 0.66), mat="bone", bev=0.0)
        # шип сгиба — светлый рог вверх (лист: крупный кремовый коготь на запястье)
        d = (Sp - W).normalized()
        b.spike(W + d * 0.3, Sp + d * 0.15, 0.55, 0.5, mat="claw")
        # когти на кончиках пальцев — вниз и назад, как на листе
        for tip, w in ((F1, 0.4), (F2, 0.34), (F3, 0.34)):
            b.spike(tip + V(0, 0, 0.15), tip + V(0, 0.15, -0.75), w, w, mat="claw")
        # колючки по переднему краю (лист: две на пальце 1, одна на плече)
        for p0, p1, a in ((F1a, F1, 0.35), (W, F1a, 0.55), (R, E, 0.6)):
            p = p0.lerp(p1, a)
            up = (V(0, 0, 1) - (p1 - p0).normalized() * (p1 - p0).normalized().z).normalized()
            b.spike(p + up * 0.12, p + up * 0.55, 0.16, 0.16, mat="spike")
    b.seg("Body")


# ── ноги: бедро-окорок, пятка назад, плюсна вниз-вперёд, три пальца вперёд и один назад (птица, ANATOMY 2.3) ──────
# Лист сбоку: бедро 692–800 × 637–755 px (4.3 × 4.7), спереди ширина 52 px (2.1); плюсна (720–780, 750–810) бурая со
# светлыми щитками спереди; пальцы до 640 вперёд и 785 назад, когти светлые.
TOES = (("toeM", 0.6, 0.55), ("toeI", 0.55, 0.5), ("toeO", 0.55, 0.5), ("toeB", 0.5, 0.45))
THIGH = ((2.95, -0.15, 5.95), (2.3, 4.4, 4.8))  # центр (левое), размер: ширина по x, по y, по z


def build_legs(b):
    for s, t in SIDES:
        hip, heel, ball = (J[n + "_" + t] for n in ("hip", "heel", "ball"))
        b.seg("Thigh" + t, "Body", tuple(hip), "leg", "hip")
        (cx, cy, cz), (sx, sy, sz) = THIGH
        # окорок — восьмигранная «голень курицы» сбоку (лист: обведён тёмным швом), три ступени вдоль x: тёмная
        # основа во всю ширину, светлая плита 0.84 размера и купол 0.55 — край каждой ступени читается швом
        c = V(s * cx, cy, cz)
        for k, (r, th, m) in enumerate(((1.0, sx, "bodyD"), (0.84, sx + 0.3, "body"), (0.55, sx + 0.62, "body"))):
            octo(b, c + V(s * 0.04 * k, 0, 0), (1, 0, 0), r, th, m, sx=sy / 2 / 0.924, sy=sz / 2 / 0.924, tilt=-10.0)
        b.seg("Shin" + t, "Thigh" + t, tuple(heel), "leg", "knee")
        mass(b, tuple(heel + V(0, 0.1, 0.1)), (1.4, 1.5, 1.45), ch=0.32, mat="leg")
        ax = (ball - heel).normalized()
        obar(b, heel, ball, 1.18, 1.18, 0.22, "leg", ext=0.35)
        # щитки спереди плюсны — три светлые ступени (лист спереди: светлая «лестница» по передней стороне)
        fwd = V(0, -1, 0)
        fwd = (fwd - ax * fwd.dot(ax)).normalized()
        for k, a in enumerate((0.2, 0.5, 0.8)):
            p = heel.lerp(ball, a) + fwd * (0.55 + 0.03 * k)
            obox(b, p, fwd, 0.86, 0.64, 0.24, "scute", up=-ax)
        b.seg("Foot" + t, "Shin" + t, tuple(ball), "paw", "ankle")
        mass(b, (ball.x, ball.y - 0.1, 0.48), (1.6, 1.75, 0.96), ch=0.28, mat="leg")
        for name, w, h in TOES:
            tip = J[name + "_" + t]
            root = V(ball.x, ball.y + (0.3 if name == "toeB" else -0.3), 0.42)
            tipc = V(tip.x, tip.y, h / 2)
            obar(b, root, tipc, w, h, 0.12, "leg", ext=0.0)
            d = (tipc - root)
            d.z = 0.0
            d = d.normalized()
            b.spike(tipc - d * 0.1 + V(0, 0, 0.02), tipc + d * 0.55 + V(0, 0, -0.22), w * 0.85, h * 0.85, mat="claw")
    b.seg("Body")


# ── хвост: сплошная сужающаяся дуга (урок 5) в двух частях рига, светлое брюхо — вторая дуга ниже; плитки чешуи по
# бокам и хребту — по той же сглаженной кривой и рамке, что у дуги (грани боков ровные, плитка ложится на грань)
TAIL_A = ((0.0, 0.6, 7.2), J["t0"], J["t1"], J["t2"])
TAIL_A_W = (3.2, 3.0, 2.5, 1.9)
TAIL_B = (J["t1"].lerp(J["t2"], 0.75), J["t2"], J["t3"], J["t4"], V(3.15, 10.55, 0.72))
TAIL_B_W = (2.02, 1.9, 1.4, 1.08, 0.9)
APO = math.cos(math.radians(22.5)) / 2  # апофема восьмигранной дуги в долях ширины (грань бока — на 0.462 w)


class _Flat:
    """Построитель для sweep без светлых граней: sweep метит грани через одну (светлее, как кристалл) — у хвоста
    чешуя одним цветом (круг 1: хвост выходил бледным)."""

    def __init__(self, b):
        self.b = b

    def _merge(self, tmp, key):
        for f in tmp.faces:
            f.tag = False
        self.b._merge(tmp, key)


def sweep_flat(b, pts, ws, mat, tip=0.0):
    sweep(_Flat(b), pts, ws, mat, sides=8, turn=22.5, smooth=3, tip=tip)


def cr_frames(pts, ws, smooth=3):
    """Сглаженная кривая и рамка, как в d107_parts.sweep: [(точка, ширина, касательная, uu — к грани бока, vv)]."""
    P = [Vector(p) for p in pts]
    path, wid = [], []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(smooth):
            t = k / smooth
            t2, t3 = t * t, t * t * t
            path.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                               + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
            wid.append(ws[i] + (ws[i + 1] - ws[i]) * t)
    path.append(P[-1])
    wid.append(ws[-1])
    t0 = (path[1] - path[0]).normalized()
    ref = Vector((1, 0, 0)) if abs(t0.x) < 0.9 else Vector((0, 1, 0))
    uu = (ref - t0 * ref.dot(t0)).normalized()
    out = []
    for i, p in enumerate(path):
        if i == 0:
            t = path[1] - path[0]
        elif i == len(path) - 1:
            t = path[-1] - path[-2]
        else:
            t = (path[i + 1] - path[i]).normalized() + (path[i] - path[i - 1]).normalized()
        t = t.normalized()
        uu = (uu - t * uu.dot(t)).normalized()
        out.append((p, wid[i], t, uu, t.cross(uu)))
    return out


def stations(fr, s0, step, s1=None):
    """Точки кривой fr через каждые step по длине (от s0 до s1): (точка, ширина, касательная, uu, vv) — по прямой
    между соседними точками кривой."""
    out, acc, nxt = [], 0.0, s0
    for (pa, wa, ta, ua, va), (pb, wb, tb, ub, vb) in zip(fr, fr[1:]):
        seg = (pb - pa).length
        while nxt <= acc + seg and (s1 is None or nxt <= s1):
            a = (nxt - acc) / seg
            out.append((pa.lerp(pb, a), wa + (wb - wa) * a, ta.lerp(tb, a).normalized(), ua.lerp(ub, a).normalized(),
                        va.lerp(vb, a).normalized()))
            nxt += step
        acc += seg
    return out


def tail_tiles(b, fr, s0, step, s1=None, ridge=True):
    """Плитки хвоста: по бокам — на ровных гранях дуги, сверху — светлые плитки хребта с колючкой через одну."""
    for k, (p, w, t, uu, vv) in enumerate(stations(fr, s0, step, s1)):
        d = w * APO + (TILE_OUT - TILE_IN) / 2
        for s in (1, -1):
            obox(b, p + uu * s * d, uu * s, w * 0.5, step * 0.86, TILE_IN + TILE_OUT, "body", up=t)
        if ridge:
            top = vv if vv.z > 0 else -vv
            q = p + top * d + t * (step / 2)
            obox(b, q, top, w * 0.42, step * 0.7, TILE_IN + TILE_OUT + 0.04, "ridge", up=t)
            if k % 2 == 0:
                b.spike(q + top * 0.1, q + top * (0.35 + w * 0.08), 0.16, 0.16, mat="spike")


def under(pts, ws, k=0.27):
    """Точки дуги брюха: ниже основной на k ширины."""
    return [Vector(p) - V(0, 0, w * k) for p, w in zip(pts, ws)]


def build_tail(b):
    b.seg("Tail", "Body", tuple(J["t0"]), "tail", "tail")
    sweep_flat(b, TAIL_A, TAIL_A_W, "bodyD")
    sweep_flat(b, under(TAIL_A[1:], TAIL_A_W[1:]), [w * 0.72 for w in TAIL_A_W[1:]], "belly")
    fa = cr_frames(TAIL_A, TAIL_A_W)
    la = sum((q[0] - p[0]).length for p, q in zip(fa, fa[1:]))
    tail_tiles(b, fa, 2.6, 1.3, la - 1.0)
    b.seg("Tail2", "Tail", tuple(J["t2"]), "tail", "tail")
    sweep_flat(b, TAIL_B, TAIL_B_W, "bodyD")
    sweep_flat(b, under(TAIL_B[:-1], TAIL_B_W[:-1]), [w * 0.72 for w in TAIL_B_W[:-1]], "belly")
    fb = cr_frames(TAIL_B, TAIL_B_W)
    lb = sum((q[0] - p[0]).length for p, q in zip(fb, fb[1:]))
    tail_tiles(b, fb, 1.0, 1.1, lb - 1.6)
    # подушки опунции на конце хвоста (лист сбоку 955–1045 px): лёжа у земли, стоя на ней, малая на хвосте
    pad(b, (3.45, 10.8, 0.98), 1.9, 2.4, 0.9, nrm=(0.35, -0.2, 0.92), spikes=((0.3, 0.3, 1), (-0.4, -0.2, 1)),
        rim=(100.0, -100.0), flower_at=170.0, fr=0.5)
    pad(b, (3.2, 11.0, 2.62), 1.9, 2.7, 1.0, nrm=(0.88, 0.47, 0.0), tilt=-8.0,
        spikes=((0.3, 0.3, 1), (-0.3, -0.1, 1), (0.2, 0.2, -1)), rim=(70.0, -80.0), flower_at=0.0, fr=0.72)
    pad(b, (1.55, 8.75, 2.35), 1.05, 1.5, 0.75, nrm=(0.94, 0.34, 0.0), rim=(0.0, 60.0))
    b.seg("Body")


def back_line():
    """Линия хребта: (точка на поверхности, нормаль наружу) — шея сзади, спина корпуса."""
    out = []
    N = sorted(NECK)
    for z in (15.0, 13.7, 12.4):
        _, cy, _, hd, _ = sec_at(N, z)
        out.append((V(0, cy + hd, z), V(0, 1, 0.05)))
    R = capped(TORSO_R, TORSO_CAP)
    for y in (-1.5, -0.2, 1.1, 2.4):
        _, cv, _, hv, _ = sec_at(R, y)
        _, cva, _, hva, _ = sec_at(R, y + 0.4)
        dz = (cva + hva) - (cv + hv)
        n = Vector((0.0, -dz, 0.4)).normalized()
        out.append((V(0, y, cv + hv), n))
    return out


def build_ridge(b):
    """Плитки хребта шеи и спины (лист сзади: столбец светлых плиток с кремовыми ромбами-колючками)."""
    for i, (p, n) in enumerate(back_line()):
        b.seg("Neck" if i < 3 else "Body")
        obox(b, p + n * ((TILE_OUT - TILE_IN) / 2 + 0.02), n, 1.1, 1.0, TILE_IN + TILE_OUT + 0.04, "ridge")
        b.spike(p + n * 0.1, p + n * 0.55, 0.18, 0.18, mat="spike")
    b.seg("Body")


# ══ ЭТАП 1 (правила дизайнера 2026-12-16): только база — корпус, S-шея, голова с клювом и глазом под бровью,
# суставчатые ноги, хвост; без гребня, бородки, крыльев, колючек и плиток чешуи. D107_STAGE=1.
# v2 (отказ дизайнера): не яйцо — грудь дугой вперёд и сразу рельефные кремовые щитки по груди, горлу и брюху;
# бедро — мускулистый окорок ступенями; лапы объёмные (пальцы и когти ≥ 0.5), задний коготь; хвост дракона —
# длинный, из сегментов, стелется по земле, кончик загнут вверх; бровь — ступень черепа над утопленным глазом.
STAGE = int(os.environ.get("D107_STAGE", "2"))

# S-шея (лист сбоку: грудь выпячена до 582 px, горло уходит назад к 605–620, под головой шея снова вперёд, голова над
# грудью): гранёная лента по изогнутой оси (y, z центра, полуширина, полуглубина, фаска) — у корпуса отклонена назад,
# к голове — вперёд; низ в корпусе, верх в черепе
NECK1 = ((-3.8, 9.8, 2.05, 2.2, 0.65), (-3.3, 11.4, 1.85, 1.75, 0.6), (-3.55, 13.0, 1.75, 1.6, 0.6),
         (-4.25, 14.4, 1.75, 1.6, 0.6), (-4.6, 16.0, 1.6, 1.5, 0.5))  # v2: шире (лист спереди ± 1.7–1.85)

# Ядро корпуса (y, полуширина, низ, верх, фаска) — на 0.65 внутри контура листа: снаружи его одевают кайма и
# щитки. Контур листа сбоку (замер по пикселям): перед груди −6.08 на z 11.5, −6.76 на 9.0 (самая выпуклая точка),
# −5.8 на 7.0, −5.16 на 6.0, −4.24 на 5.5, низ брюха 4.35–4.65 у бёдер; спина от шеи (−1.6, 10.5) к хвосту (2.8, 7.8).
TORSO1 = ((-6.1, 1.45, 8.4, 10.3, 0.4), (-5.7, 1.95, 7.4, 11.1, 0.6), (-5.1, 2.25, 6.5, 11.6, 0.7),
          (-4.2, 2.4, 5.85, 11.8, 0.75), (-3.0, 2.4, 5.45, 11.6, 0.75), (-1.8, 2.25, 5.2, 10.9, 0.75),
          (-0.4, 2.05, 5.05, 9.9, 0.7), (1.2, 1.85, 5.1, 8.9, 0.6), (2.8, 1.5, 5.4, 7.9, 0.5))
TORSO1_CAP = (0.25, 0.3)
TORSO1_R = capped([(y, (z0 + z1) / 2, hw, (z1 - z0) / 2, ch) for y, hw, z0, z1, ch in TORSO1], TORSO1_CAP)
ARCH_C = (-2.6, 8.3)  # центр луча: дуга груди и брюха — точки ядра по лучам из него
ARCH_DEG = (44.0, -112.0)  # от горла (вверх-вперёд) до брюха между бёдрами (вниз-назад)
# кайма (полуширина по доле дуги 0 — горло, 1 — брюхо): спереди листа ± 2.2 на груди, к брюху уже
BIB1_W = ((0.0, 1.55), (0.25, 2.05), (0.5, 2.1), (0.72, 1.8), (1.0, 1.25))
BIB1_D = (-1.3, 0.35)  # кайма: от ядра внутрь и наружу (по нормали)
BIB1_CH = 0.75  # скос каймы 45° — на нём боковые щитки
SCUTE = (1.0, 0.78, 0.3, 13.0)  # щиток: высота вдоль дуги, шаг рядов, толщина, наклон черепицей (низ наружу), °


def path_band(b, pts, mat, xs=0.0):
    """Гранёная лента по оси в плоскости yz (x = xs): pts — (y, z, полуширина по x, полуглубина, фаска); сечение
    поперёк оси (глубина — перпендикуляр к оси в плоскости yz)."""
    P = [V(xs, y, z) for y, z, *_ in pts]
    rings = []
    for i, (y, z, hu, hd, ch) in enumerate(pts):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        rings.append((P[i], Vector((0.0, t.z, -t.y)).normalized(), hu, hd, ch))
    band(b, rings, mat)


def loft_rings(b, rings, mat):
    """Гранёная масса по кольцам (центр, u, v, полуразмер по u, по v, фаска) с произвольной рамкой — сегменты хвоста."""
    tmp = bmesh.new()
    loops = [[tmp.verts.new(c + u * a + v * w) for a, w in _oct(hu, hv, min(ch, hu - 0.01, hv - 0.01))]
             for c, u, v, hu, hv, ch in rings]
    for r0, r1 in zip(loops, loops[1:]):
        for i in range(8):
            j = (i + 1) % 8
            tmp.faces.new([r0[i], r0[j], r1[j], r1[i]])
    tmp.faces.new(loops[0][::-1])
    tmp.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


def _inside1(y, z):
    R = TORSO1_R
    if y < R[0][0] or y > R[-1][0]:
        return False
    _, cv, _, hv, _ = sec_at(R, y)
    return abs(z - cv) <= hv


def arch1(step=0.25):
    """Дуга переда ядра в плоскости x = 0 от горла до брюха: [(точка, нормаль наружу, вниз по дуге, доля 0…1)] через
    step по длине (луч из ARCH_C до выхода из ядра)."""
    cy, cz = ARCH_C
    raw = []
    a = ARCH_DEG[0]
    while a >= ARCH_DEG[1]:
        d = (-math.cos(math.radians(a)), math.sin(math.radians(a)))
        r = 0.0
        while _inside1(cy + d[0] * (r + 0.01), cz + d[1] * (r + 0.01)):
            r += 0.01
        raw.append(V(0, cy + d[0] * r, cz + d[1] * r))
        a -= 1.0
    L = [0.0]
    for p, q in zip(raw, raw[1:]):
        L.append(L[-1] + (q - p).length)
    out, s = [], 0.0
    while s <= L[-1] + 1e-6:
        k = max(0, min(len(raw) - 2, next((i for i in range(len(L) - 1) if s <= L[i + 1]), len(L) - 2)))
        f = (s - L[k]) / max(L[k + 1] - L[k], 1e-6)
        p = raw[k].lerp(raw[k + 1], f)
        dn = (raw[min(k + 2, len(raw) - 1)] - raw[max(k - 1, 0)]).normalized()  # вниз по дуге
        n = Vector((0.0, -dn.z, dn.y))  # перпендикуляр в плоскости yz
        if n.dot(p - V(0, cy, cz)) < 0:
            n = -n
        out.append((p, n.normalized(), dn, s / L[-1]))
        s += step
    return out


def lerp_tab(tab, f):
    for (f0, v0), (f1, v1) in zip(tab, tab[1:]):
        if f <= f1:
            return v0 + (v1 - v0) * (f - f0) / (f1 - f0)
    return tab[-1][1]


def scute_row(b, p, n, dn, hb, cb, k):
    """Ряд кремовых щитков (лист: средний ниже боковых — шеврон, черепицей внахлёст): p — точка на лицевой грани
    опоры (кайма или шея), n — наружу, dn — вниз по опоре; у опоры полуширина hb и скос 45° шириной cb — средний
    щиток на лицевой грани, боковые — на скосах (сбоку видны широкими плитами, как на листе). Низ щитка выступает
    (наклон SCUTE), соседние ряды — на разной глубине (без общих граней)."""
    h, _, th, tl = SCUTE
    a = math.radians(tl)
    alt = th / 2 - 0.1 + (0.04 if k % 2 else 0.0)
    nn = (n * math.cos(a) + dn * math.sin(a)).normalized()
    obox(b, p + n * alt + dn * 0.12, nn, 2 * (hb - cb) - 0.05, h, th, "cream", up=-dn)
    X = V(1, 0, 0)
    r45 = math.sqrt(0.5)
    for s in (1, -1):
        ns = (n * r45 + X * s * r45).normalized()
        q = p + X * s * (hb - cb * 0.62) - n * (cb * 0.62)  # по скосу ближе к лицу: снаружи видна кайма
        nt = (ns * math.cos(a) + dn * math.sin(a)).normalized()
        obox(b, q + ns * alt - dn * 0.08, nt, cb * 1.0, h * 0.92, th, "cream", up=-dn)


def build_chest1(b):
    """Кайма груди дугой от горла до брюха (сечение со скосами 45°) и по ней ряды кремовых щитков."""
    A = arch1()
    d0, d1 = BIB1_D

    def ring(p, n, f):
        return (p + n * ((d0 + d1) / 2), n, lerp_tab(BIB1_W, f), (d1 - d0) / 2, BIB1_CH)

    R = [ring(p, n, f) for p, n, dn, f in A[::2]]
    if (len(A) - 1) % 2:
        R.append(ring(A[-1][0], A[-1][1], A[-1][3]))
    band(b, R, "border")
    h, step, th, tl = SCUTE
    nrow = int(len(A) * 0.25 / step) + 1
    for k in range(nrow):
        i = min(int(round(k * step / 0.25)), len(A) - 1)
        p, n, dn, f = A[i]
        scute_row(b, p + n * d1, n, dn, lerp_tab(BIB1_W, f), BIB1_CH, k)


def neck_front1():
    """Перёд S-шеи: [(точка, наружу, вниз по шее)] на кольцах NECK1 и между ними (лента — по прямой между кольцами)."""
    P = [V(0, y, z) for y, z, *_ in NECK1]
    out = []
    for i, (y, z, hu, hd, ch) in enumerate(NECK1):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        d = Vector((0.0, t.z, -t.y)).normalized()  # назад
        out.append((P[i] - d * hd, -d))
    return out


def build_neck1(b):
    b.seg("Neck", "Body", tuple(J["neck0"]), "head", "neck")
    path_band(b, NECK1, "body")
    # щитки горла: продолжение щитка груди вверх до клюва (лист спереди — от бородки до брюха)
    F = neck_front1()
    k = 0
    for (pa, na), (pb, nb) in zip(F, F[1:]):
        for a in (0.0, 0.5):
            p, n = pa.lerp(pb, a), na.lerp(nb, a).normalized()
            if not 11.5 <= p.z <= 13.9:
                continue
            dn = (pa - pb).normalized()
            _, _, hu, _, ch = min(NECK1, key=lambda r: abs(r[1] - p.z))
            scute_row(b, p, n, dn, hu - 0.12, ch, k)
            k += 1
    b.seg("Body")


# Голова: бровь — ступень черепа (дизайнер v2: не кирпич над черепом) — надбровный козырёк цвета брови во всю
# ширину морды выступает над глазом на 0.4; глаз утоплен между козырьком и скуловым валиком под ним. Брус reye
# спрятан внутри козырька (BROW1).
BROW1 = {"kind": 1.3, "stern": 0.95, "depth": 0.5, "len": 0.8, "tall": 0.8}
# козырёк: половина (y, z центра), размер, фаска, наклон к клюву (°); верх 16.7 — ниже темени маски (16.85), снаружи
# не шире маски (± 1.83 — урок 9: бровь не выходит из силуэта головы)
BROW_SHELF = ((-6.02, 16.3), (1.95, 2.2, 0.8), 0.36, 9.0)  # (y, z), размер половины, фаска, наклон к клюву (°)


def build_head1(b):
    b.seg("Head", "Neck", (0.0, -4.0, 15.0), "head", "neck")
    mass(b, (0.0, -4.5, 15.85), (3.3, 3.4, 2.75), ch=0.95, mat="body")
    (c, s, ch) = MASK
    mass(b, c, s, ch=ch, mat="mask")
    b.loft([(V(0, -6.55, 15.2), V(0, -1, -0.1), 1.75, 1.7), (V(0, -7.6, 15.05), V(0, -1, -0.35), 1.3, 1.3),
            (V(0, -8.3, 14.6), V(0, -0.6, -0.8), 0.72, 0.72), (V(0, -8.6, 14.0), V(0, -0.1, -1), 0.12, 0.12)],
           mat="beak", ridge=0.62)
    b.spike(V(0, -6.6, 14.55), V(0, -7.85, 14.42), 1.05, 0.42, mat="beakD")
    (by, bz), bs, bch, btl = BROW_SHELF
    for s_, t in SIDES:
        # козырёк: половина от середины лба наружу, у клюва ниже (хмурый петух листа); половины заходят друг в друга
        mass(b, (s_ * (bs[0] / 2 - 0.12), by, bz), bs, ch=bch, ry=-s_ * btl, mat="brow")
        n = Vector((s_ * 0.74, -0.67, 0.0)).normalized()
        c = Vector((s_ * 1.47, -6.47, 15.72))
        reye(b, c + n * 0.02, n, EYE_R, side=s_, sy=1.0, lid_mat="mask", brow_mat="brow", brow="block", slit=False,
             brow_fit=BROW1)
        # скуловой валик под глазом (цвет маски) — нижний край глазницы: глаз сидит в углублении
        u, v, _ = basis(n)
        octo(b, c - v * 0.47 + n * 0.08, n, 0.42, 0.42, "mask", sx=1.55, sy=0.55)
    b.seg("Body")


# Нога птицы — 4 сегмента по углам листа сбоку: окорок — ступенчатая восьмигранная «голяшка» (лист: y −2.0…2.4,
# z 3.2…8.1, снаружи x до 4.3), пятка у низа окорока, плюсна вниз-вперёд ~27° к подушке стопы, пальцы из двух
# фаланг и коготь-крюк (высота пальца 0.6–0.7, основание когтя ≥ 0.5), задний палец-шпора с когтем.
THIGH1 = ((2.6, 0.2, 5.65), (4.4, 4.9))  # центр (левое), размер по y, по z
# ступени (доля размера, толщина, сдвиг наружу, сдвиг по y, подъём, наклон, цвет): не мишенью — мышца смещена
# вверх-вперёд, у каждой ступени свой наклон
THIGH1_STEPS = ((1.0, 2.2, 0.0, 0.0, 0.0, -10.0, "bodyD"), (0.8, 2.2, 0.3, -0.15, 0.4, -2.0, "body"),
                (0.52, 2.2, 0.58, -0.5, 1.05, -24.0, "ridge"))
TOES1 = (("toeM", 0.74, 0.68), ("toeI", 0.68, 0.62), ("toeO", 0.68, 0.62), ("toeB", 0.64, 0.6))


def build_legs1(b):
    for s_, t in SIDES:
        hip, heel, ball = (J[n + "_" + t] for n in ("hip", "heel", "ball"))
        b.seg("Thigh" + t, "Body", tuple(hip), "leg", "hip")
        (cx, cy, cz), (sy, sz) = THIGH1
        for r, th, dx, dy, dz, tl, m in THIGH1_STEPS:
            octo(b, V(s_ * (cx + dx), cy + dy, cz + dz), (1, 0, 0), r, th, m, sx=sy / 2 / 0.924, sy=sz / 2 / 0.924,
                 tilt=tl)
        b.seg("Shin" + t, "Thigh" + t, tuple(heel), "leg", "knee")
        mass(b, (heel.x, heel.y + 0.1, heel.z), (1.45, 1.55, 1.4), ch=0.32, mat="leg")
        ax = (ball - heel).normalized()
        d = Vector((0.0, ax.z, -ax.y)).normalized()
        band(b, [(heel - ax * 0.2, d, 0.66, 0.66, 0.18), (ball + ax * 0.3, d, 0.56, 0.56, 0.16)], "leg")
        fwd = (V(0, -1, 0) - ax * V(0, -1, 0).dot(ax)).normalized()
        for k, a in enumerate((0.22, 0.5, 0.78)):
            p = heel.lerp(ball, a) + fwd * (0.55 + 0.02 * k)
            obox(b, p, fwd, 0.84, 0.6, 0.28, "scute", up=-ax)
        b.seg("Foot" + t, "Shin" + t, tuple(ball), "paw", "ankle")
        mass(b, (ball.x, ball.y - 0.05, 0.52), (1.75, 1.7, 1.04), ch=0.28, mat="leg")
        for name, w, h in TOES1:
            tip = J[name + "_" + t]
            dh = V(tip.x - ball.x, tip.y - ball.y, 0.0)
            L = dh.length - 0.65
            dh.normalize()
            root = V(ball.x, ball.y, 0.0) + dh * 0.55 + V(0, 0, h / 2 + 0.02)
            mid = root + dh * (L * 0.5) + V(0, 0, -0.03)
            end = root + dh * L + V(0, 0, -0.06)
            obar(b, root, mid, w, h, 0.0, "leg", ext=0.12)  # фаланга 1 (без фаски — бюджет)
            b.box(tuple(mid + V(0, 0, 0.06)), (w + 0.12, w + 0.12, h + 0.1), mat="leg", bev=0.0)  # сустав (низ на земле)
            obar(b, mid, end, w * 0.88, h * 0.88, 0.0, "leg", ext=0.1)  # фаланга 2
            # коготь-крюк: светлое основание в конце пальца (высота ≥ 0.5) и острие вниз к земле
            hb = max(h * 0.85, 0.5)
            obar(b, end - dh * 0.05, end + dh * 0.28 + V(0, 0, -0.05), w * 0.78, hb, 0.0, "claw")
            b.spike(end + dh * 0.22 + V(0, 0, -0.04), end + dh * 0.72 + V(0, 0, -(end.z - 0.03)), w * 0.7, hb * 0.9,
                    mat="claw")
    b.seg("Body")


# Хвост дракона (дизайнер v2): длинный, из сегментов — от корня под спиной вниз к земле (лист: низ хвоста 4.4 на
# y 2, 1.44 на 5, 0.36 на 7, 0.16 на 8), стелется по земле до y 12 и кончиком загибается вверх (на этапе 2 на загибе
# — подушки опунции). (x, y, z оси, ширина); в конце — влево (+x), как на листе сзади.
TAIL1 = ((0.0, 0.3, 7.5, 3.0), (0.0, 2.0, 6.15, 2.9), (0.1, 4.0, 3.9, 2.55), (0.45, 6.0, 2.0, 2.2),
         (1.05, 7.9, 0.95, 1.8), (1.95, 9.6, 0.8, 1.5), (2.85, 11.2, 0.7, 1.28), (3.45, 12.4, 0.82, 1.06),
         (3.72, 13.2, 1.55, 0.84), (3.62, 13.35, 2.45, 0.62), (3.4, 13.0, 3.1, 0.4))
TAIL1_SEG = 1.15  # длина сегмента; стык — поясок 0.84 ширины (сегменты читаются кольцами)
TAIL1_RIG = 7.0  # y, с которого сегменты — во второй части рига (Tail2)


def build_tail1(b):
    pts = [V(x, y, z) for x, y, z, _ in TAIL1]
    ws = [w for *_, w in TAIL1]
    fr = cr_frames(pts, ws, smooth=4)
    Ltot = sum((q[0] - p[0]).length for p, q in zip(fr, fr[1:]))
    n = max(2, int(round(Ltot / TAIL1_SEG)))
    sl = Ltot / n

    def at(s):
        return stations(fr, min(max(s, 0.0), Ltot - 1e-4), 100.0, Ltot)[0]

    b.seg("Tail", "Body", tuple(J["t0"]), "tail", "tail")
    second = False
    for k in range(n):
        s0, s1 = k * sl, (k + 1) * sl
        rings = []
        for s, kk in ((s0, 0.84), (s0 + 0.28, 1.0), (s1 - 0.28, 1.0), (s1 + (0.1 if k < n - 1 else 0.0), 0.84)):
            p, w, tt, uu, vv = at(s)
            if k == n - 1 and s > s0 + 0.5:  # кончик — острее
                kk *= 0.7 if s >= s1 else 1.0
            rings.append((p, uu, vv, w / 2 * kk, w / 2 * kk * 0.9, w * 0.16))
        if not second and at(s0)[0].y >= TAIL1_RIG:
            b.seg("Tail2", "Tail", tuple(at(s0)[0]), "tail", "tail")
            second = True
        loft_rings(b, rings, "body" if k % 2 == 0 else "bodyD")
        # испод: щиток брюха на сегментах над землёй (продолжение щитков брюха)
        p, w, tt, uu, vv = at((s0 + s1) / 2)
        down = vv if vv.z < 0 else -vv
        if p.z - w / 2 > 0.45 and down.z < -0.5:
            obox(b, p + down * (w / 2 * 0.9 - 0.08), down, w * 0.62, sl * 0.78, 0.26, "belly", ch=0.06, up=tt)
        # полная модель: светлая плитка хребта и колючка на каждом втором сегменте (лист сбоку — ряд колючек по
        # хвосту); на загибе кончика — без них (там подушки опунции)
        if STAGE != 1 and k % 2 == 1 and abs(tt.z) < 0.6 and k < n - 2:
            top = -down
            q = p + top * (w / 2 * 0.9 - 0.06)
            obox(b, q, top, w * 0.4, sl * 0.62, 0.3, "ridge", up=tt)
            b.spike(q + top * 0.1, q + top * (0.4 + w * 0.12), 0.2, 0.2, mat="spike")
    b.seg("Body")


def build_stage1(b):
    b.body_at(tuple(J["pelvis"]))
    loft8m(b, V(0, 0, 0), V(0, 1, 0), V(1, 0, 0), V(0, 0, 1), [r for r in TORSO1_R], "body")
    build_chest1(b)
    build_neck1(b)
    build_tail1(b)
    build_legs1(b)
    b.seg("Neck")
    build_head1(b)
    b.seg("Body")


# ══ ПОЛНАЯ МОДЕЛЬ (дизайнер 2026-12-17: два этапа отменены) — корпус, грудь и хвост этапа 1 v2 без изменений и
# обвес по листу: кожистые крылья с костями, подушки опунции с цветами на гребне, бородке и кончике хвоста, плитки
# и колючки хребта на шее и спине, плитки боков. Старые build_body / build_neck / build_tail / build_head — прежний
# корпус (до v2), в сборку не входят.
# череп ниже на 0.25; цветы крупнее (×1.3 — на листе цветок гребня почти с подушку)
COMB1 = tuple(((c[0], c[1] + 0.1, c[2] - 0.25), w, h, t, tl, fr * 1.3) for c, w, h, t, tl, fr in COMB)
# подушки на кончике хвоста (лист сбоку 955–1045 px: стоячая с цветом, лежачая у земли, малая на хвосте) — на загибе
# нового хвоста: (центр, ширина, высота, толщина, нормаль, наклон, колючки, край, цветок, радиус цветка)
TAIL_PADS1 = (((3.62, 13.25, 3.55), 1.9, 2.7, 1.0, (0.88, 0.47, 0.0), -8.0, ((0.3, 0.3, 1), (-0.3, -0.1, 1)),
               (70.0, -80.0), 0.0, 0.95),
              ((4.35, 12.15, 0.62), 1.9, 2.4, 0.9, (0.35, -0.2, 0.92), 0.0, ((0.3, 0.3, 1), (-0.4, -0.2, 1)),
               (100.0,), 170.0, 0.5),
              ((2.5, 10.6, 1.65), 1.05, 1.5, 0.75, (0.94, 0.34, 0.0), 0.0, (), (0.0, 60.0), None, 0.5))


def back_line1():
    """Линия хребта нового корпуса: (точка на поверхности, нормаль наружу) — зад S-шеи, спина ядра."""
    out = []
    P = [V(0, y, z) for y, z, *_ in NECK1]
    for i in (3, 2, 1):
        y, z, hu, hd, ch = NECK1[i]
        t = (P[i + 1] - P[i - 1]).normalized()
        d = Vector((0.0, t.z, -t.y)).normalized()
        out.append((P[i] + d * hd, d))
    R = TORSO1_R
    for y in (-1.3, 0.0, 1.3, 2.5):
        _, cv, _, hv, _ = sec_at(R, y)
        _, cva, _, hva, _ = sec_at(R, y + 0.4)
        n = Vector((0.0, -((cva + hva) - (cv + hv)), 0.4)).normalized()
        out.append((V(0, y, cv + hv), n))
    return out


def build_ridge1(b):
    """Плитки хребта шеи и спины (лист сзади: столбец светлых плиток с колючками)."""
    for i, (p, n) in enumerate(back_line1()):
        b.seg("Neck" if i < 3 else "Body")
        obox(b, p + n * ((TILE_OUT - TILE_IN) / 2 + 0.02), n, 1.1, 1.0, TILE_IN + TILE_OUT + 0.04, "ridge")
        b.spike(p + n * 0.1, p + n * 0.6, 0.2, 0.2, mat="spike")
    b.seg("Body")


def flank_skip1(ya, yb, za, zb):
    """Плитка бока не нужна: за окороком (y −2.5…2.6, ниже 8.4) или у щитка груди (перед y −4.3)."""
    return (zb < 8.4 and yb > -2.5 and ya < 2.6) or ya < -4.3


def build_full(b):
    build_stage1(b)
    # плитки боков кладкой (лист: крупные зелёные плитки со швами) — гладкая масса бока была слабым местом
    tiles_side(b, TORSO1_R, (-4.3, 2.7), 5.6, 3, 1.45, 1.9, 0.18, flank_skip1)
    build_ridge1(b)
    build_wings(b)
    b.seg("Tail2")
    for c, w, h, t, nrm, tl, sp, rim, fa, fr in TAIL_PADS1:
        pad(b, c, w, h, t, nrm=nrm, tilt=tl, spikes=sp, rim=rim, flower_at=fa, fr=fr)
    b.seg("Head")
    for s_, t in SIDES:  # бородка — подушки опунции под клювом (верх в маске)
        pad(b, (s_ * 0.52, -6.5, 12.95), 1.75, 2.75, 0.9, nrm=(1, 0, 0), tilt=6.0,
            spikes=((0.2, -0.3, s_), (-0.4, -0.6, s_)), rim=(180.0, -120.0))
    for (cc, w, h, t, tilt, fr), sp, rim in zip(COMB1, COMB_SPIKES, COMB_RIM):  # гребень веером из темени
        pad(b, cc, w, h, t, nrm=(1, 0, 0), tilt=tilt, spikes=sp, rim=rim, flower_at=0.0, fr=fr)
    b.seg("Body")


def build(b):
    if STAGE == 1:
        build_stage1(b)
        return
    build_full(b)


CHECKS = {
    "B1": ("есть", "side, q34: стоит прямо на двух птичьих лапах — бедро-окорок выходит из силуэта, пятка назад, "
                   "плюсна вниз-вперёд со светлыми щитками, три пальца вперёд и один назад, когти светлые"),
    "B2": ("есть", "side, face_q34: петушиная голова — маска, жёлтый клюв-крюк сомкнут, бородка из двух подушек, "
                   "гребень из четырёх подушек веером с цветами"),
    "B3": ("есть", "front, side: тело ящера — кайма и кремовый щиток груди рядами-шевронами, плитки чешуи кладкой на "
                   "боках, шее, окороках и хвосте, плитки хребта с колючками; хвост — сплошная дуга к земле, кончик влево"),
    "B4": ("есть", "front, back, q34: кожистые крылья подняты — кости, коготь сгиба, перепонки с рваным краем, когти "
                   "на кончиках пальцев"),
    "B5": ("есть", "face_front, face_q34: глаз D108 — жёлтый светящийся миндаль под бровью-брусом, рта нет"),
}
if STAGE == 1:  # этап 1 — только база: проверки декора (гребень, крылья, колючки, плитки) — на этапе 2
    CHECKS = {
        "B1": ("есть", "side, q34: птичьи ноги — окорок ступенями, пятка, плюсна вниз-вперёд со щитками, стопа, три "
                       "пальца из двух фаланг вперёд и шпора назад, когти-крюки светлые"),
        "B2": ("есть", "side: S-шея, грудь дугой вперёд, голова над грудью; кайма и кремовые щитки черепицей от горла "
                       "до брюха"),
        "B3": ("есть", "side, back: хвост дракона из сегментов стелется по земле, кончик загнут вверх"),
        "B5": ("есть", "face_front, face_q34: глаз D108 утоплен под козырьком брови, клюв сомкнут, рта нет"),
    }
