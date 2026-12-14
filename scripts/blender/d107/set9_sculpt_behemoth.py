"""set9 · 02 Glacier Tusk-Behemoth — ледяной мамонт: лепка в живом Blender на принятый скелет (владелец 2026-12-14).

Что делает: в открытом Blender владельца строит мамонта по суставам `set9_skeletons.BEHEMOTH` (суставы и поза не
меняются) с подложками листа по видам: тело-лофт с горбом холки и покатым крупом, купол головы, щёки и губа, шея,
лапы-колонны с плоской стопой и ногтями, хобот с кольцами, уши-лопухи с ободком, хвост; мех — пряди с острым концом
ярусами (подол живота, бока, холка, юбки над лапами, круп, щёки, вокруг венца); всё тело сплавлено в одну глину
(ремеш + сглаживание). Отдельно: бивни дугой с сосульками, друза кристаллов на спине, ледяной венец, кисточка хвоста,
глаза и брови. Рендеры видов — в `assets/concepts/monsters/set9/glacier_behemoth/sculpt/`.
Размеры — замер листа (1 пиксель = 0.1 стада): спина 14.3–14.9 под кристаллами, подол живота до z 4, круп 13.5 → 10.6,
ширина тела ±5.5, бивни до ±8.1, кончик хобота у земли.
От чего зависит: set9_sculpt, set9_skeletons. Запуск в живом Blender: exec(open(этот файл).read()).
"""

import importlib
import math
import sys

D107 = r"C:\Users\uzhgb\snatch-it\scripts\blender\d107"
if D107 not in sys.path:
    sys.path.insert(0, D107)
import set9_sculpt as SC  # noqa: E402

importlib.reload(SC)
from mathutils import Matrix, Vector  # noqa: E402

V, Geo = SC.V, SC.Geo
SLUG = "glacier_behemoth"
j = SC.joints(SLUG)

# тело по оси y: (y, низ, верх, полуширина) — горб холки, ровная спина, покатый круп
TORSO = ((-8.6, 8.4, 12.4, 2.8), (-7.6, 7.0, 13.9, 4.4), (-5.8, 6.1, 14.5, 5.1), (-3.0, 5.7, 14.4, 5.3),
         (0.0, 5.5, 14.1, 5.4), (3.0, 5.7, 13.7, 5.3), (5.6, 6.2, 13.0, 5.0), (7.5, 6.8, 12.2, 4.4),
         (8.8, 7.6, 11.2, 3.4), (9.6, 8.4, 10.5, 2.2), (10.0, 9.0, 10.0, 0.9))
P_T = 2.05
# голова по оси z: (z, центр y, полуширина, полуглубина) — купол лба до 15.3, под венцом
HEAD = ((7.8, -10.6, 1.7, 1.35), (9.0, -10.45, 2.55, 1.95), (10.5, -10.15, 3.2, 2.4), (12.0, -9.85, 3.45, 2.6),
        (13.5, -9.6, 3.35, 2.55), (14.6, -9.45, 2.85, 2.2), (15.3, -9.45, 2.0, 1.6), (15.7, -9.5, 0.8, 0.8))


def row(y):
    """Ряд тела в точке y (линейно между рядами TORSO)."""
    if y <= TORSO[0][0]:
        return TORSO[0][1:]
    for a, b in zip(TORSO, TORSO[1:]):
        if y <= b[0]:
            t = (y - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in (1, 2, 3))
    return TORSO[-1][1:]


def surf_x(y, z):
    zb, zt, hw = row(y)
    cz, rz = (zb + zt) / 2, (zt - zb) / 2
    q = min(abs((z - cz) / rz), 0.999)
    return hw * (1 - q ** P_T) ** (1 / P_T)


def top_at(y, x=0.0):
    zb, zt, hw = row(y)
    cz, rz = (zb + zt) / 2, (zt - zb) / 2
    q = min(abs(x / hw), 0.999)
    return cz + rz * (1 - q ** P_T) ** (1 / P_T)


def normal(y, z, sd):
    zb, zt, hw = row(y)
    cz, rz = (zb + zt) / 2, (zt - zb) / 2
    x = surf_x(y, z)
    gx = (x / hw) ** (P_T - 1) / hw
    gz = math.copysign(abs((z - cz) / rz) ** (P_T - 1) / rz, z - cz)
    return Vector((sd * gx, 0, gz)).normalized()


def fur_side(g, y, zb, length, w, sd, back=0.4, out=0.4):
    """Прядь на боку тела: корень на поверхности (чуть внутри), кончик вниз, наружу и назад."""
    x = surf_x(y, zb) - 0.3
    base = V(sd * x, y, zb)
    tip = base + V(sd * out, back, -length)
    SC.clump(g, base, tip, w, normal(y, zb, sd))


def hem_z(y):
    """Низ подола по замеру листа сбоку: под грудью и над передними лапами ≈ 5.5, середина живота ≈ 3.9,
    к крупу ≈ 4.8."""
    if y < -5.0:
        return 5.5
    if y < -2.0:
        return 5.5 + (3.9 - 5.5) * (y + 5.0) / 3.0
    if y < 6.0:
        return 3.9
    return 3.9 + 0.9 * min(1.0, (y - 6.0) / 3.0)


def frange(a, b, step):
    out, x = [], a
    while x <= b + 1e-6:
        out.append(x)
        x += step
    return out


def build_body(col):
    g = Geo()
    SC.loft(g, [(V(0, y, (zb + zt) / 2), hw, (zt - zb) / 2) for y, zb, zt, hw in TORSO], "y", n=48, p=P_T)
    SC.loft(g, [(V(0, yc, z), hx, hy) for z, yc, hx, hy in HEAD], "z", n=40, p=2.2)
    SC.ellipsoid(g, V(0, -7.9, 11.4), 3.1, 2.0, 2.7)  # шея
    SC.ellipsoid(g, V(0, -11.0, 8.3), 1.25, 0.9, 0.6)  # нижняя губа под хоботом
    for sd in (1, -1):
        SC.ellipsoid(g, V(sd * 1.9, -10.9, 9.8), 1.0, 0.8, 1.1)  # щёки у основания бивней
        SC.ellipsoid(g, V(sd * 3.4, -4.4, 8.0), 1.9, 2.1, 2.4)  # плечо
        SC.ellipsoid(g, V(sd * 3.3, 7.2, 7.4), 2.0, 2.3, 2.6)  # бедро
        SC.ellipsoid(g, V(sd * 1.5, 8.6, 9.6), 2.4, 1.5, 2.3)  # половина крупа (видна сзади)
    # лапы-колонны: от лопатки и таза по суставам скелета к плоской стопе на земле
    for t in ("L", "R"):
        sh, el, wr, ft = j["sh_" + t], j["el_" + t], j["wr_" + t], j["ft_" + t]
        SC.tube(g, [sh + V(0, 0, 1.5), sh, el, wr, V(ft.x, ft.y, 0.4), V(ft.x, ft.y, 0.0)],
                [2.2, 2.15, 1.65, 1.45, 1.62, 1.6], n=28, step=0.2)
        hp, kn, an, hf = j["hip_" + t], j["kn_" + t], j["an_" + t], j["hf_" + t]
        SC.tube(g, [hp + V(0, 0, 1.2), hp, kn, an, V(hf.x, hf.y, 0.4), V(hf.x, hf.y, 0.0)],
                [2.5, 2.4, 1.75, 1.48, 1.62, 1.6], n=28, step=0.2)
    # хобот: от лица вниз, кончик загнут назад; поперечные кольца-складки
    def rings(s, L):
        return 1.0 - 0.045 * (0.5 + 0.5 * math.cos(2 * math.pi * s / 0.62)) if 0.8 < s < L - 0.5 else 1.0
    SC.tube(g, [V(0, -10.6, 11.4), j["tr0"], j["tr1"], j["tr2"], j["tr3"], j["tr4"]],
            [1.9, 1.65, 1.3, 1.05, 0.82, 0.62], n=24, step=0.08, flat=0.92, ref=(1, 0, 0), rfun=rings)
    # хвост висит
    SC.tube(g, [V(0, 8.6, 10.6), j["tail0"], j["tail1"], j["tail2"], j["tail3"]], [0.75, 0.55, 0.45, 0.38, 0.3],
            n=16, step=0.2)
    # уши-лопухи: плоская пластина под 45° (видна и сбоку, и спереди), край загнут, по краю ободок
    for sd in (1, -1):
        root = V(sd * 2.6, -8.1, 11.8)
        u = V(sd * 0.66, 0.75, 0).normalized()
        nz = V(0, 0, 1)
        n = u.cross(nz) * sd
        outline = []
        for k in range(28):
            a = math.radians(-90 + 180 * k / 27)
            uu = 0.2 + 4.8 * math.cos(a) ** 0.7
            vv = (1.9 if a > 0 else 3.9) * math.sin(a)
            outline.append((uu, vv))
        outline += [(-0.4, 1.9), (-0.4, 0.0), (-0.4, -2.2)]  # корень уха — назад по голове сверху вниз
        def pt(uu, vv, off):
            cup = 0.6 * (max(uu, 0) / 5.0) ** 2  # край отогнут наружу
            return root + u * uu + nz * vv + n * (off + cup)
        g.ring_loft([[pt(uu, vv, 0.24) for uu, vv in outline], [pt(uu, vv, -0.24) for uu, vv in outline]])
        rim = [pt(uu, vv, 0.0) for uu, vv in outline[1:27]]
        SC.tube(g, rim, [0.34] * len(rim), n=10, step=0.15)
        # глаз: тяжёлая бровь прямо над глазом и косое верхнее веко (суровый взгляд, как на листе)
        SC.clump(g, V(sd * 0.9, -12.15, 13.05), V(sd * 3.2, -11.25, 12.55), 0.62, V(sd * 0.3, -1, 0.5), flat=0.75)
        lid = Matrix.Rotation(math.radians(-14 * sd), 3, "Y") @ Matrix.Rotation(math.radians(-sd * 35), 3, "Z")
        SC.ellipsoid(g, V(sd * 2.2, -11.62, 12.18), 0.72, 0.42, 0.34, n=20, rot=lid)
    fur(g)
    ob = g.obj("Behemoth_body", col, "clay")
    SC.clay(ob, voxel=0.12, iters=3, lam=0.6)
    return ob


def grooves(ob):
    """Шерсть бороздами по телу (после сплавления): пряди-гребни сверху вниз с лёгкой волной и ярусы внахлёст
    (верх яруса выпуклый, низ уходит под следующий) — как лепят мультяшную шерсть; не на голове, хоботе и лапах."""
    me = ob.data
    for v in me.vertices:
        x, y, z = v.co
        if y < -8.2 or z < 4.2 or y > 10.6:
            continue
        zb, zt, hw = row(y)
        if abs(x) > hw + 1.3 or z < zb - 0.6:  # лапы и подол — без борозд
            continue
        n = v.normal
        u = y * abs(n.x) + x * abs(n.y) + 0.35 * math.sin(z * 0.8 + y * 0.45)
        s = u / 0.8
        tri = 1 - abs(2 * (s - math.floor(s)) - 1)  # 0…1, гребень пряди посередине
        t = (zt - z) / 2.7 + 0.15 * math.sin(y * 1.3)
        tier = 1 - (t - math.floor(t))  # 1 у верха яруса → 0 у его низа
        fade = min(1.0, (z - 4.2) / 1.2) * min(1.0, (zt + 0.6 - z) / 1.0)
        d = (0.13 * (tri ** 1.4 - 0.45) + 0.22 * (tier ** 1.6 - 0.35)) * max(fade, 0.0)
        v.co = v.co + n * d
    me.update()


def jit(i, k=0):
    """Детерминированный разброс 0…1 (одинаковый при каждом запуске)."""
    return ((i * 7919 + k * 104729 + 13) % 997) / 997


def surf(y, th, sd):
    """Точка и нормаль на сечении тела: угол th° от бока (0) вверх (+) и вниз (−)."""
    zb, zt, hw = row(y)
    cz, rz = (zb + zt) / 2, (zt - zb) / 2
    a = math.radians(th)
    P = V(sd * hw * math.cos(a), y, cz + rz * math.sin(a))
    N = V(sd * math.cos(a) / hw, 0, math.sin(a) / rz).normalized()
    return P, N


def lock(g, P, N, L, w, i, flat=0.3, lift=0.8, press=0.25):
    """Большая прядь: корень утоплен выше точки, кончик вниз и чуть назад по поверхности."""
    down = V(0, 0.25, -1)
    down = (down - N * down.dot(N)).normalized()
    SC.clump(g, P - N * 0.7 - down * lift, P + down * L + N * press, w, N, flat=flat, bulge=0.35)


def fur(g):
    """Мех как на листе: гладкое массивное тело, по бокам — несколько больших неровных прядей (лохматые слои),
    по низу — отвесная зубчатая бахрома внахлёст до z ≈ 4 (живот, над лапами, круп, грудь), щёки, вокруг венца."""
    i = 0
    for sd in (1, -1):
        # два яруса-накидки с зубчатым краем: от хребта до верхней трети бока и от середины бока вниз
        # ярусы — клоками внахлёст на разной высоте (не сплошной лентой)
        for k, (ya, yb, d) in enumerate(((-7.9, -2.4, 4), (-3.4, 2.6, -7), (1.6, 6.6, 3), (5.6, 9.6, -5))):
            SC.zig_shell(g, surf, sd, ya, yb, 88, 30 + d * sd, 24, 1.9, out=0.55, phase=0.3 * k)
        for k, (ya, yb, d) in enumerate(((-7.7, -3.2, -5), (-4.2, 1.0, 5), (0.0, 5.0, -3), (4.0, 9.4, 6))):
            SC.zig_shell(g, surf, sd, ya, yb, 44, -10 + d * sd, 26, 1.8, out=0.55, phase=0.5 + 0.3 * k)
        for y in frange(-7.4, 8.8, 0.85):  # бахрома подола: широкие пряди висят отвесно, кончики зубцами
            i += 1
            yy = y + 0.25 * (jit(i) - 0.5)
            P, N = surf(yy, -38 - 10 * jit(i, 1), sd)
            tip = V(P.x + sd * (0.35 + 0.25 * jit(i, 3)), yy + 0.5, hem_z(yy) + 0.6 * jit(i, 2))
            SC.clump(g, P - N * 0.5 + V(0, 0, 0.7), tip, 1.5 + 0.4 * jit(i, 4), N, flat=0.4, bulge=0.35)
        for y in frange(-6.6, 7.6, 1.1):  # внутренний ряд под брюхом (виден спереди и сзади)
            i += 1
            zb, zt, hw = row(y)
            SC.clump(g, V(sd * hw * 0.45, y, zb + 0.6), V(sd * hw * 0.5, y + 0.4, hem_z(y) + 0.3 + 0.6 * jit(i)), 1.4,
                     V(sd * 0.4, 0, -1), flat=0.45, bulge=0.35)
        for x in (1.2, 3.0):  # круп — длинные пряди с верха крупа вниз
            SC.clump(g, V(sd * x, 8.9, 11.6 - 0.1 * x * x), V(sd * x * 1.1, 10.3, 6.8), 2.2, V(sd * 0.3, 1, 0.2),
                     flat=0.35, bulge=0.3)
        SC.clump(g, V(sd * 1.6, -8.3, 10.6), V(sd * 1.8, -9.0, 7.2), 1.8, V(sd * 0.3, -1, 0), flat=0.4)  # грудь
        SC.clump(g, V(sd * 1.5, -6.9, 14.2), V(sd * 1.7, -8.5, 10.8), 1.6, V(sd * 0.4, -1, 0.5), flat=0.35,
                 bulge=0.3)  # холка: прядь свисает вперёд за ухом
        for zb, yb in ((13.2, -9.2), (11.8, -8.7)):  # щёки за глазом, под корнем уха
            SC.clump(g, V(sd * 2.8, yb, zb), V(sd * 3.4, yb + 0.5, zb - 2.6), 1.0, V(sd * 1, -0.3, 0), flat=0.45)
    SC.clump(g, V(0, -8.5, 10.8), V(0, -9.1, 7.3), 1.8, V(0, -1, 0), flat=0.4)
    # юбки над лапами: кольцо прядей внахлёст, кончики зубцами до z ≈ 3.8
    for name, r, dz in (("el_L", 1.65, 1.3), ("el_R", 1.65, 1.3), ("kn_L", 1.75, -0.3), ("kn_R", 1.75, -0.3)):
        c = j[name] + V(0, 0, dz)  # над передними лапами мех кончается выше (z ≈ 5.3, замер листа)
        for k in range(8):
            i += 1
            a = 2 * math.pi * k / 8 + 0.3
            d = V(math.cos(a), math.sin(a), 0)
            SC.clump(g, c + d * (r - 0.5) + V(0, 0, 1.6), c + d * (r + 0.35) + V(0, 0, -1.1 - 0.6 * jit(i)), 1.45, d,
                     flat=0.42, bulge=0.35)
    # вокруг венца на макушке — короткие пряди наружу-вниз
    c = V(0, -9.4, 15.0)
    for k in range(7):  # хохолок за венцом: пряди вверх-назад-наружу
        a = math.radians(-20 + 220 * k / 6) if k else math.radians(-20)
        d = V(math.cos(a), abs(math.sin(a)) + 0.4, 0).normalized()
        SC.clump(g, c + d * 0.6 + V(0, 0.4, 0), c + d * 2.0 + V(0, 0.8, 0.9), 0.85, d + V(0, 0, 0.8), flat=0.5)


def build_tusks(col, ice):
    g = Geo()
    for sd, t in ((1, "L"), (-1, "R")):
        tu = [j["tu%d_%s" % (k, t)] for k in range(4)]
        path = SC.tube(g, [tu[0] + V(-sd * 0.8, 0.9, 0.5)] + tu, [0.85, 0.82, 0.74, 0.6, 0.1], n=20, step=0.15)
        # сосульки свисают с нижней дуги бивня
        for f, L in ((0.32, 1.0), (0.45, 1.5), (0.57, 1.2), (0.68, 0.8)):
            p = path[int(f * (len(path) - 1))]
            r = 0.7 * (1 - f) + 0.15
            SC.cone(ice, p - V(0, 0, r * 0.6), p - V(0, 0, r * 0.6 + L), 0.22, n=6)
    return g.obj("Behemoth_tusks", col, "tusk")


def build_ice(col, ice):
    # друза на спине: (y, x, наклон наружу°, наклон вдоль°, радиус, высота над спиной)
    D = [(-5.8, 0, 0, -18, 1.0, 2.6), (-3.7, 0.3, 0, -9, 1.25, 3.3), (-1.5, -0.3, 0, -4, 1.15, 3.0),
         (0.6, 0, 0, 0, 1.45, 2.9), (2.8, 0.3, 0, 8, 1.3, 3.3), (4.8, 0, 0, 15, 1.0, 2.4), (6.4, 0, 0, 22, 0.75, 1.6)]
    for sd in (1, -1):
        D += [(-4.7, sd * 1.6, 30, -12, 0.85, 2.0), (-2.5, sd * 1.9, 26, -5, 1.0, 2.5), (-0.3, sd * 1.8, 22, 0, 1.05, 2.8),
              (1.9, sd * 1.9, 24, 5, 1.0, 2.6), (3.9, sd * 1.6, 28, 11, 0.8, 2.0), (5.6, sd * 1.3, 34, 16, 0.6, 1.4),
              (-1.4, sd * 3.0, 48, -2, 0.6, 1.3), (2.6, sd * 2.9, 48, 6, 0.6, 1.2), (-3.6, sd * 2.8, 50, -6, 0.5, 1.0)]
    for i, (y, x, ox, oy, r, h) in enumerate(D):
        base = V(x, y, top_at(y, x) - 0.8)
        a, b = math.radians(ox), math.radians(oy)
        ax = V(math.copysign(math.sin(a), x) if x else 0.0, math.sin(b), math.cos(a) * math.cos(b))
        h *= 1.25  # высокие призмы с коротким косым острием, как на листе
        SC.crystal(ice, base, ax, r * 0.9, max(h + 0.8 - r * 0.9, 0.3), tip=r * 0.9, turn=17 * i, skew=0.9 * (jit(i) - 0.5))
    # ледяной венец на макушке (по скелету: центр 16.1, боковые 15.4)
    cr = [(V(0, -9.8, 14.9), j["crown"] + V(0, -0.4, 0.8), 0.62), ]
    for sd, t in ((1, "L"), (-1, "R")):
        cr.append((V(sd * 1.0, -9.6, 14.8), j["crownS_" + t] + V(sd * 0.35, -0.3, 0.6), 0.48))
        cr.append((V(sd * 1.8, -9.4, 14.4), V(sd * 2.9, -9.6, 15.4), 0.36))
    for base, tip, r in cr:
        d = tip - base
        SC.crystal(ice, base, d, r, d.length - r * 1.3, tip=r * 1.3)
    # кисточка хвоста — льдинки вниз-назад
    t3 = j["tail3"]
    for k in range(5):
        a = 2 * math.pi * k / 5
        d = V(math.cos(a) * 0.45, 0.35 + math.sin(a) * 0.45, -1)
        SC.crystal(ice, t3 + V(0, 0, 0.2), d, 0.22, 0.6, tip=0.5)
    return ice.obj("Behemoth_ice", col, "ice", smooth=False)


def build_small(col):
    nails = Geo()
    for name in ("ft_L", "ft_R", "hf_L", "hf_R"):
        f = j[name]
        for a in (-45, 0, 45):
            r = math.radians(a)
            radial = V(math.sin(r), -math.cos(r), 0)
            tang = V(math.cos(r), math.sin(r), 0)
            m = Matrix((tang, radial, V(0, 0, 1))).transposed()
            SC.ellipsoid(nails, V(f.x, f.y, 0) + radial * 1.5 + V(0, 0, 0.38), 0.5, 0.3, 0.36, n=16, rot=m)
    eyes = Geo()
    for sd in (1, -1):
        SC.ellipsoid(eyes, V(sd * 2.15, -11.55, 11.95), 0.5, 0.5, 0.5, n=20)
    ground = Geo()
    SC.loft(ground, [(V(0, 0, -0.5), 22, 22), (V(0, 0, 0.0), 22, 22)], "z", n=48, p=2.0, dense=1)
    return (nails.obj("Behemoth_nails", col, "nail"), eyes.obj("Behemoth_eyes", col, "eye"),
            ground.obj("set9_ground", col, "ground"))


def build():
    col = SC.collection(SLUG)
    SC.ref_images(SLUG, col)
    body = build_body(col)
    ice = Geo()
    tusks = build_tusks(col, ice)
    icy = build_ice(col, ice)
    SC.bevel(icy, 0.04)
    nails, eyes, ground = build_small(col)
    obs = [body, tusks, icy, nails, eyes]
    SC.viewport(V(0, -2, 8), dist=62)
    print("SCULPT_OK", SLUG, {o.name: SC.tris([o]) for o in obs})
    return obs, ground


if __name__ == "__main__":
    build()
