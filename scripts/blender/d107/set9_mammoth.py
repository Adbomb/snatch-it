"""set9 · 02 Ледяной мамонт в нашем стиле — D39, как пачка D107, кристальная черепаха D99 и босс Йети.

Владелец 2026-12-14: «в нашем стиле ты должен был делать» — после лепки мягкой глиной в живом Blender
(set9_sculpt_behemoth: глина и шум, чужой стиль). Здесь модуль вида по договору d107_kit (META, PALETTE, DARK,
HEAD, CHECKS, build) на принятом скелете set9: суставы и поза не тронуты, размеры тела — замер листа set9, как в лепке.
- Тело — граненая бочка белой шерсти с кольцами D39.
- Шерсть — три яруса-оболочки с крупными острыми зубцами (как мех Йети). Верх белый, средний серо-голубой светлый,
  подол голубоватый (тень листа): тона идут полосами, не шумом. Подол висит до замера листа. На груди, крупе, у шеи
  и над локтями и коленями — острые пряди-шипы.
- Лапы — тёмный сланец (лист: 434A54), круглые ступни со светлыми ногтями.
- Голова — граненый купол кожи, сверху шапка шерсти с чёлкой зубцами. Хобот — звенья-восьмигранники ступенями со
  складками, кончик загнут назад. Уши — пластины кожи с тёмной серединой.
- Бивни — лёд (лист: 9EE7F8 / 48A9C5), звенья дугой, снизу сосульки.
- По хребту — друза высоких шестигранных призм (выше всего посередине). Ледяной венец, льдинки на хвосте.
- Глаз — фэнтези-глаз пачки (reye F) ледяного цвета под белой бровью.
Оси: морда −y, z вверх, левый бок +x, земля z = 0; 1 стад = 1 блок; суставы — set9_skeletons (1 px листа = 0.1).
Зависит от: d107_kit (T107, рендер), d107_parts (pal, reye, lighten, darken), candlepaw (blob, limb), set9_skeletons.
Живой Blender: set9_live.py; фон: python scripts/blender/d107/d107_render.py set9_mammoth color.
"""

import math

import bmesh
import set9_skeletons as SK
from candlepaw import blob, limb, sec
from d107_parts import darken, lighten, pal, reye
from mathutils import Vector
from turnaround_blockout import V, basis

META = {
    "num": "set9-02", "id": "Set9GlacierMammoth", "en": "Glacier Tusk-Behemoth", "ru": "Ледяной мамонт",
    "biome": "Ледник", "stage": "set9", "body": "четвероногий слон", "ref": "set9.png, строка 02",
    "changes": [
        "Стиль — наш (владелец 2026-12-14): граненые массы, кольца D39, ровные тона полосами; мех — ярусы с острыми "
        "зубцами, как у Йети; лёд — шестигранные призмы, как у кристальной черепахи",
        "Глаз — фэнтези-глаз пачки D107 (reye F), ледяной; рта нет",
    ],
}

# ── палитра листа set9: белый мех, голубой лёд 9EE7F8 / 48A9C5, тёмные лапы 434A54 ─────────────────────────────
SKIN = "A9B9CB"
EYE = "5CD2F4"
PALETTE = {
    "body": pal("F2F6FA", "ring"),  # тело под шерстью — белое, кольца D39
    "fur": pal("FFFFFF", "block"),  # верхний ярус и шапка
    "fur2": pal("C8D5E3", "block"),  # средний ярус, шерсть лап — светлый серо-голубой
    "fur3": pal("9EB0C6", "block"),  # подол — серо-голубой, как нижняя шерсть листа
    "skin": pal(SKIN, "ring"),  # морда, хобот, уши, хвост — серо-голубая кожа
    "skinD": pal("8E9FB4", "flat"),  # складки хобота
    "earIn": pal("7F90A8", "flat"),  # середина уха
    "earRim": pal("D3DDE8", "flat"),  # светлый ободок уха (лист)
    "leg": pal("6A7788", "ring"),  # лапы ниже шерсти — серо-синий сланец (на 3/4 листа светлее свотча 434A54)
    "nail": pal("E6EDF3", "block"),
    "tusk": pal("C4F1FB", "flat", 0.12),  # бивни — светлый лёд
    "ice": pal("9EE7F8", "flat", 0.3),  # кристаллы — лёд листа
    "iceD": pal("48A9C5", "flat", 0.25),
    "iris": pal(EYE, "flat", 0.7),
    "eyeC": pal(lighten(EYE, 0.45), "flat", 1.0),
    "pupil": pal("0B2433", "flat"),
    "socket": pal(darken(SKIN, 0.62), "flat"),
}
DARK = {"pupil", "socket", "skinD", "earIn"}
HEAD = ((0.0, -10.6, 12.2), 10.0)


def _joints():
    cr = next(c for c in SK.CREATURES if c["slug"] == "glacier_behemoth")
    return {k: Vector(v) for k, v in SK.resolved(cr).items()}


J = _joints()
SIDES = ((1, "L"), (-1, "R"))

# тело по оси y: (y, низ, верх, полуширина) — замер листа сбоку и спереди. Верх ряда — контур шерсти листа + 0.55
# (ярусы утоплены): горб за головой 14.7–15.1 (y −8…−4.5), к крупу 12.2 (y 4…7.5); круп круглый — задний контур
# листа: z 12 → y 7.6, z 11 → 8.9, z 10 → 9.7, z 9 → 10.1, z 7.5–8.5 → 10.5 (владелец: «горб и круп»)
TORSO = ((-8.6, 8.4, 13.0, 2.8), (-7.6, 7.0, 15.0, 4.4), (-5.8, 6.1, 15.5, 5.1), (-3.0, 5.7, 15.2, 5.3),
         (0.0, 5.5, 14.6, 5.4), (3.0, 5.7, 13.9, 5.3), (5.6, 6.2, 13.1, 5.0), (7.5, 6.6, 12.7, 4.6),
         (8.8, 6.9, 11.5, 4.0), (9.6, 7.0, 10.6, 3.3), (10.2, 7.2, 9.8, 2.4), (10.6, 7.6, 9.2, 1.4),
         (10.85, 8.1, 8.7, 0.5))
P_T = 2.2
# голова по оси z: (z, центр y, полуширина, полуглубина)
HEADR = ((7.8, -10.6, 1.7, 1.35), (9.0, -10.45, 2.55, 1.95), (10.5, -10.15, 3.2, 2.4), (12.0, -9.85, 3.45, 2.6),
         (13.5, -9.6, 3.35, 2.55), (14.6, -9.45, 2.85, 2.2), (15.3, -9.45, 2.0, 1.6), (15.7, -9.5, 0.8, 0.8))
P_H = 2.2


# ── форма тела ────────────────────────────────────────────────────────────────────────────────────────────────

def row(y):
    """Ряд тела в точке y: (низ, верх, полуширина) — линейно между рядами TORSO."""
    if y <= TORSO[0][0]:
        return TORSO[0][1:]
    for a, b in zip(TORSO, TORSO[1:]):
        if y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    return TORSO[-1][1:]


def sec_pt(y, th, sd, g=0.0):
    """Точка сечения тела: th — градусы от хребта (0) через бок (90) к животу (180), sd — сторона, g — отступ."""
    zb, zt, hw = row(y)
    zc, hh = (zb + zt) / 2, (zt - zb) / 2
    a = math.radians(th)
    s, c = math.sin(a), math.cos(a)
    e = 2.0 / P_T
    return V(sd * (hw + g) * abs(s) ** e, y, zc + (hh + g) * math.copysign(abs(c) ** e, c))


def sec_n(y, th, sd):
    """Нормаль тела наружу в точке сечения (разностями)."""
    d_th = sec_pt(y, th + 1.0, sd) - sec_pt(y, th - 1.0, sd)
    d_y = sec_pt(y + 0.05, th, sd) - sec_pt(y - 0.05, th, sd)
    n = d_y.cross(d_th)
    a = math.radians(th)
    if n.dot(V(sd * math.sin(a), 0, math.cos(a))) < 0:
        n = -n
    return n.normalized()


def top_at(y, x):
    """Верх тела над точкой (y, x)."""
    zb, zt, hw = row(y)
    t = min(abs(x) / hw, 0.999)
    return (zb + zt) / 2 + (zt - zb) / 2 * (1 - t ** P_T) ** (1 / P_T)


def hem_z(y):
    """Низ подола по замеру листа сбоку: над передними лапами ≈ 5.3, середина живота ≈ 3.9; к груди и к крупу
    подол поднимается (лист: силуэт круглый, без углов коробки)."""
    if y < -5.0:
        return 5.3 + (-5.0 - y) * 0.6
    if y < -1.0:
        return 5.3 - (y + 5.0) / 4.0 * 1.4
    if y < 4.0:
        return 3.9
    if y < 6.5:
        return 3.9 + (y - 4.0) / 2.5 * 0.5
    return 4.4 + (y - 6.5) ** 1.6 * 0.5


def jit(i, k=0):
    """Повторяемая «случайность» 0…1 (зубцы разной длины)."""
    return ((i * 7919 + k * 104729 + 13) % 997) / 997.0


def head_pt(z, x, front=True):
    """Точка морды на высоте z при ширине x (спереди)."""
    for a, b in zip(HEADR, HEADR[1:]):
        if z <= b[0]:
            t = max(0.0, (z - a[0]) / (b[0] - a[0]))
            zc, yc, hx, hy = (a[i] + (b[i] - a[i]) * t for i in range(4))
            break
    k = min(abs(x) / hx, 0.999)
    return V(x, yc - (1 if front else -1) * hy * (1 - k ** P_H) ** (1 / P_H), z)


def catmull(pts, k=4):
    """Сглаженный путь через точки (по k отрезков между соседними)."""
    pts = [Vector(p) for p in pts]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for s in range(k):
            t = s / k
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


def lerp_r(radii, f):
    """Радиус по доле пути f (радиусы — в суставах, равномерно)."""
    x = f * (len(radii) - 1)
    i = min(int(x), len(radii) - 2)
    return radii[i] + (radii[i + 1] - radii[i]) * (x - i)


# ── детали ────────────────────────────────────────────────────────────────────────────────────────────────────

def _close(tmp, key, b):
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    for f in tmp.faces:
        f.tag = False  # одна масса — без светлых кромок «~E»
    b._merge(tmp, key)


def _face(tmp, vs):
    try:
        return tmp.faces.new(vs)
    except ValueError:
        return None


def coat(b, sd, y0, y1, th0, th1, key, tooth, g=(-0.4, 0.1, 0.45), thk=0.36, step=1.7, seed=0, hang=None):
    """Ярус шерсти на боку sd — оболочка над телом (как пряди Йети): верх утоплен в тело (th0, отступ g[0]), середина
    и край (th1) расходятся наружу; по краю — острые зубцы разной длины (tooth); hang(y) — подол висит отвесно до
    этой высоты. Концы яруса подняты и зубцы там короче — ярус кончается чисто."""
    m = max(2, round((y1 - y0) / step))
    ys = [y0 + (y1 - y0) * j / m for j in range(m + 1)]
    thm = (th0 + th1) / 2
    tmp = bmesh.new()
    O, I = [], []
    for j, y in enumerate(ys):
        inner = 0 < j < m
        th_e = th1 if inner else th1 - (th1 - th0) * 0.3
        pts = (sec_pt(y, th0, sd, g[0]), sec_pt(y, thm, sd, g[1]), sec_pt(y, th_e, sd, g[2] if inner else g[1]))
        ns = (sec_n(y, th0, sd), sec_n(y, thm, sd), sec_n(y, th_e, sd))
        O.append([tmp.verts.new(p) for p in pts])
        I.append([tmp.verts.new(p - n * thk) for p, n in zip(pts, ns)])
    To, Ti = [], []
    for j in range(m):
        ym = (ys[j] + ys[j + 1]) / 2
        # прядь: длинные через одну с короткими, разной длины — мех, а не ровная «пила»
        L = tooth * (0.55 + 0.9 * jit(j, seed)) * (0.62 if j % 2 else 1.0) * (0.6 if j in (0, m - 1) else 1.0)
        vm = (O[j][2].co + O[j + 1][2].co) / 2
        nt = sec_n(ym, th1, sd)
        if hang is not None and 0 < j < m - 1:
            z = min(hang(ym) + 0.6 * (jit(j, seed + 7) - 0.5) + (0.6 if j % 2 else 0.0), vm.z - 0.6)
            tip = V(vm.x + sd * 0.22, ym, z)
        else:
            dv = (sec_pt(ym, th1 + 3, sd) - sec_pt(ym, th1 - 3, sd)).normalized()
            tip = vm + dv * L + nt * 0.2
        To.append(tmp.verts.new(tip))
        Ti.append(tmp.verts.new(tip - nt * thk * 0.45))
    for j in range(m):
        a, c, ai, ci = O[j], O[j + 1], I[j], I[j + 1]
        _face(tmp, [a[0], c[0], c[1], a[1]])
        _face(tmp, [a[1], c[1], c[2], a[2]])
        _face(tmp, [ai[1], ci[1], ci[0], ai[0]])
        _face(tmp, [ai[2], ci[2], ci[1], ai[1]])
        _face(tmp, [a[2], c[2], To[j]])
        _face(tmp, [ci[2], ai[2], Ti[j]])
        _face(tmp, [a[2], To[j], Ti[j], ai[2]])
        _face(tmp, [To[j], c[2], ci[2], Ti[j]])
        _face(tmp, [c[0], a[0], ai[0], ci[0]])
    for j in (0, m):
        o, i_ = O[j], I[j]
        _face(tmp, [o[0], o[1], i_[1], i_[0]])
        _face(tmp, [o[1], o[2], i_[2], i_[1]])
    _close(tmp, key, b)


def prism(b, base, axis, r, h, tip, key, turn=0.0, skew=0.0):
    """Кристалл льда: высокая шестигранная призма с коротким косым острием; грани через одну светлее (~E)."""
    base, ax = Vector(base), Vector(axis).normalized()
    u, v, _ = basis(ax)
    tmp = bmesh.new()
    dirs = [u * math.cos(math.radians(turn + 60 * i)) + v * math.sin(math.radians(turn + 60 * i)) for i in range(6)]
    lo = [tmp.verts.new(base + d * r) for d in dirs]
    hi = [tmp.verts.new(base + ax * h + d * r) for d in dirs]
    apex = tmp.verts.new(base + ax * (h + tip) + u * (skew * r))
    for i in range(6):
        k = (i + 1) % 6
        for f in (_face(tmp, [lo[i], lo[k], hi[k], hi[i]]), _face(tmp, [hi[i], hi[k], apex])):
            if f is not None:
                f.tag = i % 2 == 0
    _face(tmp, lo[::-1])
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    b._merge(tmp, key)


def tufts(b, pts, key, w=0.9, d=0.5):
    """Пряди-шипы (как у Йети): pts — (основание, острие); key — ключ цвета или список ключей на прядь."""
    for i, (base, tip) in enumerate(pts):
        ax = (Vector(tip) - Vector(base)).normalized()
        ref = V(0, 0, 1) if abs(ax.z) < 0.8 else V(0, 1, 0)
        b.spike(base, tip, w, d, mat=key if isinstance(key, str) else key[i], uref=ref.cross(ax))


def chain(b, pts, radii, key, n=8, k=3, fold=None, ext=0.06):
    """Звенья-восьмигранники по сглаженному пути (хобот, бивень, хвост): каждое звено чуть шире следующего —
    ступени D39; fold — ключ тонких колец-складок на стыках (хобот). Возвращает путь."""
    path = catmull(pts, k)
    N = len(path) - 1
    for i in range(N):
        r0, r1 = lerp_r(radii, i / N), lerp_r(radii, (i + 1) / N)
        limb(b, path[i], path[i + 1], r0, r1 * 1.02, n=n, ext=ext, mat=key)
        if fold and 0 < i < N - 1 and i % 2 == 0:
            ax = (path[i + 1] - path[i]).normalized()
            limb(b, path[i] - ax * 0.08, path[i] + ax * 0.08, r0 * 1.07, r0 * 1.07, n=n, ext=0.0, mat=fold)
    return path


# ── части ─────────────────────────────────────────────────────────────────────────────────────────────────────

def build_body(b):
    # бочка тела (под шерстью): чуть меньше замера — ярусы шерсти дают внешний контур листа
    rows = [(V(0, y, (zb + zt) / 2 + 0.3), hw - 0.55, (zt - zb) / 2 - 0.85) for y, zb, zt, hw in TORSO]
    blob(b, rows, "body", n=16, p=P_T, axis=(0, 1, 0))
    # шея под шерстью
    blob(b, [(V(0, -10.0, 11.3), 2.3, 2.2), (V(0, -8.2, 11.6), 3.0, 2.9), (V(0, -6.6, 11.9), 3.0, 2.7)], "body",
         n=12, p=2.2, axis=(0, 1, 0))
    for sd, _ in SIDES:
        # верхний ярус — накидка с хребта на бок; средний; подол висит до замера листа
        # ярусы ступенями: верхний дальше вперёд и назад, нижний короче — углы силуэта круглые, не коробка
        coat(b, sd, -5.6, 10.4, 16, 72, "fur", 2.7, g=(-0.5, 0.1, 0.55), step=1.75, seed=1)
        coat(b, sd, -5.3, 10.0, 62, 108, "fur2", 2.9, g=(-0.45, 0.2, 0.7), step=1.6, seed=2)
        coat(b, sd, -4.9, 9.3, 98, 146, "fur3", 2.6, g=(-0.4, 0.3, 0.8), step=1.45, seed=3, hang=hem_z)
        # шерсть плеч перед ярусами, за ухом: пряди вниз-назад (иначе перед ярусов — голая стенка)
        sh_keys = ("fur", "fur", "fur2", "fur3")
        tufts(b, [(sec_pt(y, th, sd, -0.35),
                   sec_pt(y, th, sd, 0.3) + V(0, 0.9, -2.1 - 0.5 * jit(k, 13)))
                  for k, (y, th) in enumerate((y, th) for y in (-7.3, -6.3) for th in (28, 55, 82, 108))],
              [sh_keys[k % 4] for k in range(8)], w=1.4, d=0.6)
        # шерсть груди сбоку — перед передней лапой, под ухом: пряди вниз
        tufts(b, [(sec_pt(y, 118, sd, -0.2), sec_pt(y, 118, sd, 0.35) + V(0, -0.15, -2.3 - 0.6 * jit(k, 12)))
                  for k, y in enumerate((-7.5, -6.8, -6.1))], "fur3", w=1.2, d=0.6)
    # грудь: два ряда прядей под шеей, круп — пряди вниз-назад
    tufts(b, [(V(x, -8.0, 9.4), V(x * 1.2, -8.9, 6.7 - 0.5 * jit(i, 4))) for i, x in
              enumerate((-2.6, -1.3, 0.0, 1.3, 2.6))], "fur3", w=1.25, d=0.7)
    tufts(b, [(V(x, -8.5, 10.6), V(x * 1.15, -9.3, 8.2 - 0.4 * jit(i, 5))) for i, x in
              enumerate((-1.95, -0.65, 0.65, 1.95))], "fur2", w=1.2, d=0.65)
    tufts(b, [(V(x, 10.0, 9.7 - 0.3 * abs(x)), V(x * 1.3, 11.1, 6.8 - 0.5 * jit(i, 6))) for i, x in
              enumerate((-2.0, -1.0, 0.0, 1.0, 2.0))], "fur3", w=1.2, d=0.7)


def build_crystals(b):
    """Друза по хребту (выше всего посередине), ряды по бокам ниже и с наклоном наружу."""
    # (y, x, наклон наружу°, вдоль°, радиус, видимая высота над шерстью): верхушки по листу — спереди ≈ 16.4,
    # посередине 17.6, к крупу ниже; призмы тонкие и высокие, основание глубоко в шерсти (низкие — «самоцветы»)
    D = [(-4.4, 0, 0, -16, 0.75, 1.6), (-1.5, 0.2, 0, -5, 1.15, 2.4), (1.2, -0.2, 0, 3, 1.45, 3.4),
         (3.9, 0.1, 0, 13, 1.1, 2.4), (6.3, 0, 0, 24, 0.7, 1.3)]
    for sd, _ in SIDES:
        D += [(-3.0, sd * 2.0, 30, -9, 0.8, 1.9), (-0.1, sd * 2.3, 27, 0, 1.0, 2.5), (2.7, sd * 2.1, 31, 9, 0.85, 2.0)]
    sink = 1.4
    for i, (y, x, ox, oy, r, hv) in enumerate(D):
        a, c = math.radians(ox), math.radians(oy)
        ax = V(math.copysign(math.sin(a), x) if x else 0.0, math.sin(c), math.cos(a) * math.cos(c))
        base = V(x, y, top_at(y, x)) - ax * sink
        key = "iceD" if i % 3 == 1 else "ice"
        tip = r * 0.9
        prism(b, base, ax, r, hv + sink - tip, tip, key, turn=17 * i, skew=0.9 * (jit(i) - 0.5))


def build_head(b):
    b.seg("Head", "Body", tuple(J["neck"]), "head", "neck")
    blob(b, [(V(0, yc, z), hx, hy) for z, yc, hx, hy in HEADR], "skin", n=16, p=P_H)
    # шерсть макушки (как у Йети): купол за лбом, край зубцами — чёлка над бровями, сзади стекает на шею;
    # сверху — острые пряди вверх-назад веером вокруг ледяного венца
    n = 16
    s = sec(n, P_H)
    dz0 = []
    for i, (sx, sy) in enumerate(s):
        front = sy < -0.45
        back = sy > 0.45
        dz0.append((0.9 if front else -1.6 if back else -0.5) - (0.95 if i % 2 == 0 else 0.0))
    blob(b, [(V(0, -9.3, 13.1), 3.6, 2.95, {"dz": dz0}), (V(0, -9.35, 14.0), 3.5, 2.75),
             (V(0, -9.35, 14.9), 2.95, 2.35), (V(0, -9.4, 15.55), 2.0, 1.7), (V(0, -9.45, 15.95), 0.9, 0.85)],
         "fur", n=n, p=P_H)
    spikes = []
    for i, a in enumerate((-160, -125, -90, 90, 125, 160)):
        r = math.radians(a)
        d = V(math.sin(r), math.cos(r) * 0.8, 0)  # вокруг макушки, спереди (a = ±180) — венец
        base = V(0, -9.35, 15.1) + d * 1.7
        L = 1.5 + 0.6 * jit(i, 11)
        spikes.append((base, base + d * 0.9 * L + V(0, 0.35 * L, L)))
    tufts(b, spikes, "fur", w=1.05, d=0.7)
    # уши — пластины кожи с тёмной серединой, корень в голове
    for sd, t in SIDES:
        A, B, C = J["ear0_" + t], J["ear1_" + t], J["ear2_" + t]
        nrm = (B - A).cross(C - A).normalized()
        if nrm.y > 0:
            nrm = -nrm
        e1 = (B - A).normalized()
        e2 = nrm.cross(e1).normalized()
        if e2.z < 0:
            e2 = -e2
        bx, by = (B - A).dot(e1), (B - A).dot(e2)
        cx, cy = (C - A).dot(e1), (C - A).dot(e2)
        key2 = [(-0.4, 0.35), (bx * 0.42, 1.25), (bx * 0.95, by + 0.8), (bx + 0.75, (by + cy) * 0.42),
                (cx + 0.6, cy * 0.95), (cx * 0.5, cy - 0.55), (-0.25, cy * 0.62), (-0.55, cy * 0.25)]
        pts = catmull(key2 + [key2[0]], 3)[:-1]
        P = [A + e1 * x + e2 * y for x, y in (p[:2] for p in pts)]
        ctr = sum(P, Vector()) / len(P)
        b.plate([ctr + (p - ctr) * 1.08 - nrm * 0.12 for p in P], t=0.3, mat="earRim")  # светлый ободок
        b.plate(P, t=0.36, mat="skin")
        b.plate([ctr + (p - ctr) * 0.68 + nrm * 0.2 for p in P], t=0.12, mat="earIn")
    # глаза — фэнтези-глаз пачки под белой бровью
    for sd, _ in SIDES:
        n_ = V(sd * 0.58, -1, 0.06).normalized()
        c = head_pt(12.05, sd * 2.1)
        reye(b, c + n_ * 0.02, n_, 0.55, side=sd, sy=1.0, lid_mat="skin", brow_mat="fur")
    # ледяной венец — диадема над лбом (лист): в середине самый высокий, к бокам ниже и веером наружу
    for k, (r, h, tip) in ((0, (0.62, 1.35, 0.75)), (1, (0.48, 1.05, 0.55)), (2, (0.38, 0.8, 0.48)),
                           (3, (0.3, 0.5, 0.36))):
        for sd in ((1,) if k == 0 else (1, -1)):
            phi = math.radians(sd * k * 27)
            base = V(2.45 * math.sin(phi), -9.4 - 1.95 * math.cos(phi), 15.2 - 0.32 * k)
            ax = V(math.sin(math.radians(sd * k * 19)), -0.28, math.cos(math.radians(k * 19)))
            prism(b, base, ax, r, h, tip, "ice" if k % 2 == 0 else "iceD", turn=10 + 15 * k)


def build_trunk_tusks(b):
    b.seg("Trunk", "Head", (0, -11.4, 11.0), "sway", "tail")
    chain(b, [V(0, -11.0, 11.4), V(0, -12.3, 9.8), J["tr1"], J["tr2"], J["tr3"], J["tr4"]],
          [1.7, 1.55, 1.28, 1.04, 0.8, 0.56], "skin", n=8, k=2, fold="skinD")
    b.seg("Head")
    for sd, t in SIDES:
        tu = [J["tu%d_%s" % (k, t)] for k in range(4)]
        path = chain(b, [tu[0] + V(-sd * 0.7, 0.8, 0.45)] + tu, [1.0, 0.98, 0.88, 0.7, 0.18], "tusk", n=8, k=4)
        for f, L in ((0.33, 1.0), (0.46, 1.5), (0.58, 1.2), (0.7, 0.8)):  # сосульки с нижней дуги
            p = path[int(f * (len(path) - 1))]
            r = 0.75 * (1 - f) + 0.15
            top = p - V(0, 0, r * 0.55)
            b.spike(top, top - V(0, 0, L), 0.42, 0.42, mat="ice")


def build_legs(b):
    for sd, t in SIDES:
        sh, el, wr, ft = (J[k + "_" + t] for k in ("sh", "el", "wr", "ft"))
        b.seg("UpperF" + t, "Body", tuple(sh), "leg", "hip")
        limb(b, sh + V(0, 0, 1.0), el + V(0, 0, 0.5), 2.35, 2.15, n=10, mat="fur2")
        cuff(b, el + V(0, 0, 0.75), 2.05, 1.6)
        b.seg("LowerF" + t, "UpperF" + t, tuple(el), "leg", "knee")
        limb(b, el, wr, 1.72, 1.45, n=10, mat="leg")
        b.seg("PawF" + t, "LowerF" + t, tuple(wr), "paw", "ankle")
        foot(b, wr, ft)
        hp, kn, an, hf = (J[k + "_" + t] for k in ("hip", "kn", "an", "hf"))
        b.seg("ThighB" + t, "Body", tuple(hp), "leg", "hip")
        limb(b, hp + V(0, 0, 1.0), kn + V(0, 0, 0.4), 2.6, 2.2, n=10, mat="fur2")
        cuff(b, kn + V(0, 0, 0.65), 2.1, 1.6)
        b.seg("ShinB" + t, "ThighB" + t, tuple(kn), "leg", "knee")
        limb(b, kn, an, 1.78, 1.48, n=10, mat="leg")
        b.seg("FootB" + t, "ShinB" + t, tuple(an), "paw", "ankle")
        foot(b, an, hf)


def cuff(b, c, r, L, n=9):
    """Манжета шерсти над локтем и коленом — пряди по кругу вниз (как у Йети)."""
    pts = []
    for k in range(n):
        a = math.radians(360.0 * k / n + 10)
        d = V(math.cos(a), math.sin(a), 0)
        base = c + d * (r * 0.9)
        pts.append((base, base + d * 0.45 + V(0, 0, -L * (0.75 + 0.5 * jit(k, 9)))))
    tufts(b, pts, "fur2", w=1.35, d=0.55)


def foot(b, w, f):
    """Круглая ступня-колонна, книзу шире; спереди три светлых ногтя."""
    blob(b, [(V(w.x, w.y, w.z + 0.3), 1.47, 1.47), (V(f.x, f.y, 0.62), 1.64, 1.64), (V(f.x, f.y, 0.0), 1.66, 1.66)],
         "leg", n=10, p=2.0)
    for a in (-42, 0, 42):
        r = math.radians(a)
        d = V(math.sin(r), -math.cos(r), 0)
        b.box(V(f.x, f.y, 0.34) + d * 1.58, (0.64, 0.34, 0.58), rz=a, mat="nail")


def build_tail(b):
    b.seg("Tail", "Body", tuple(J["tail0"]), "tail", "tail")
    pts = [J["pel"] + V(0, 1.6, 0.2), J["tail0"], J["tail1"], J["tail2"], J["tail3"]]
    path = chain(b, pts, [1.0, 0.78, 0.58, 0.45, 0.36], "skin", n=8, k=2)
    t3 = path[-1]
    ax = (path[-1] - path[-3]).normalized()
    tufts(b, [(t3 - ax * 0.4, t3 + (ax + V(math.cos(a) * 0.6, math.sin(a) * 0.6, 0)).normalized() * 1.6)
              for a in (2 * math.pi * k / 6 for k in range(6))], "fur2", w=0.75, d=0.45)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        d = ax + V(math.cos(a) * 0.35, math.sin(a) * 0.35, 0)
        prism(b, t3 + ax * 0.2, d, 0.3, 0.85, 0.5, "ice" if k % 2 else "iceD", turn=12 * k)


def build(b):
    b.body_at((0, 0.0, 9.0))
    build_body(b)
    build_crystals(b)
    build_head(b)
    build_trunk_tusks(b)
    b.seg("Body")
    build_legs(b)
    build_tail(b)


CHECKS = {
    "B1": ("есть", "side: локоть назад, запястье вперёд; колено задней лапы, пятка; поза шага — скелет set9"),
    "B2": ("есть", "side: шея под шерстью, голова перед плечами"),
    "B3": ("есть", "side: горб над плечами, спина вниз к крупу"),
    "B4": ("есть", "face_front: купол со шапкой шерсти, хобот, бивни, уши"),
    "B5": ("есть", "крыльев нет — по листу"),
    "B6": ("есть", "друза льда по хребту, венец, сосульки на бивнях, льдинки на хвосте"),
}
