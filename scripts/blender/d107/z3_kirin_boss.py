"""Цветущий кирин — первый образец восстановленного метода боссов (владелец 2026-12-17, аудит
review 2026-12-17_1800_audit_bossy_vs_d107): своя модель на art_style, как Сфинкс и Крысиный король.

По картинке образа владельца (assets/concepts/refs_d107/z3_kirin_boss_ref.png, не в git): самодовольный страж храма
сакуры — конь-дракон. Драконья голова: длинная морда ступенями (спинка носа, бугры ноздрей), нависающая верхняя
челюсть над кремовой нижней, ухмылка с задранным уголком, два клыка, кремово-нефритовая бородка прядями; полуприкрытые
янтарные глаза под толстыми тёмными бровями; большие острые уши с розовой чашей; светлые плавники-бакенбарды на щеках;
золотая корона с зубцами, узором-меандром и малиновым камнем; толстый светящийся бирюзовый рог-кристалл. Грива —
крупные языки пламени сакуры (розовый, светлые персиковые кончики, тёмная изнанка) рядами от короны до холки, с
цветками сакуры. Шея изогнута вперёд-вверх, по горлу — кремовые пластины. Воротник: золото с квадратными заклёпками,
под ним бирюзовая лента с малиновым зигзагом, на груди — золотой шестигранный медальон со светящимся камнем. Тело:
широкая грудь, поджатое брюхо, круп; кремовые пластины брюха; тёмные плиты по хребту с розовым гребнем; чешуя на
боках; тёмные щитки на плечах и бёдрах с квадратными заклёпками (не круглыми — D36). Ноги: плечо, предплечье, золотой
браслет с бирюзовым ромбом, светлая бахрома-зубцы, раздвоенное тёмное копыто, розовое пламя за бабкой; задние — бедро,
голень назад, скакательный сустав, плюсна. Хвост дракона дугой вверх с кремовым низом, розовым гребнем и кистью-пламенем.

Метод — как boss4_sphinx.py: формы профилями (prism по своей оси), восьмигранниками и сужениями (frustum), почти
острые рёбра (art_style.BEVEL), мелкие накладки без фаски; квадраты D39 на крупных цветах; палитра с оттенками
(основной, светлый, тень, тёмный, кант). Собрано в масштабе предметов (рост с рогом ≈ 5.6), как боссы. Бюджет — 6 500
треугольников (d107_export.BUDGET), не больше.
Части (группы, как у видов D107): Body, Neck, Head, Tail, UpperFL/R, LowerFL/R, ThighBL/R, ShinBL/R. Оси: морда в −y,
z вверх, левый бок +x, земля z = 0.

Запуск: blender --background --factory-startup --python z3_kirin_boss.py -- <папка кадров>
Переменные: KIRIN_CHECK = 1 — только проверки; KIRIN_MOOD = kind | stern (лицо); KIRIN_POSE = stand | ref (ref — левая передняя поднята, как на образе).
Зависит от: art_style.py (Blender 5.x: bpy, bmesh, numpy).
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import art_style as S  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.join(os.getcwd(), "kirin_boss")
MOOD = os.environ.get("KIRIN_MOOD", "kind")
POSE = os.environ.get("KIRIN_POSE", "stand")
STERN = MOOD == "stern"
BUDGET = 6500




def colors(a):
    """По образу, но сочнее (владелец 2026-12-19): при сомнении насыщеннее образа, а не бледнее."""
    a.paint("jade", "1F9C74", rings=True)  # нефрит — тело, шея, голова, ноги
    a.paint("jadeL", "43C092", rings=True)  # светлее: верх морды, чешуя
    a.paint("jadeS", "14694F", rings=True)  # тень: горло, внутренние стороны
    a.paint("emer", "12586B", rings=True)  # тёмный сине-зелёный: плиты хребта, щитки
    a.paint("cream", "D9B676", rings=True)  # пластины горла и брюха, нижняя челюсть
    a.paint("pink", "DE3F72", rings=True)  # грива, гребень, кисть хвоста
    a.paint("gold", "E6A522", rings=True)  # корона, воротник, браслеты
    for key, code in (("mint", "7CC79A"), ("mintL", "9BDBAE"), ("creamS", "AD8B54"), ("emerL", "1A7A8C"),
                      ("pinkL", "F46C94"), ("pinkD", "9C1F4A"), ("peach", "FFBC94"), ("goldL", "FFCE4C"),
                      ("rim", "93581A"), ("teal", "0F7A86"), ("magenta", "CC3A96"), ("ruby", "DB3580"),
                      ("rubyL", "F98CBC"), ("glow", "4FF3E4"), ("scale", "1E9470"), ("scaleD", "15785F"), ("scaleE", "0C4B41"), ("glowD", "22C2B4"), ("glowL", "7EFBEE"), ("flame", "F25684"),
                      ("flameL", "FF8CAA"), ("hoof", "342A38"), ("hoofL", "4C3F52"), ("line", "0E443A"),
                      ("brow", "125854"), ("eye", "F7F3EE"), ("iris", "FFAC18"), ("irisD", "C4660F"),
                      ("pupil", "2E1C14"), ("glint", "FFFFFF"), ("lid", "14707C"), ("tooth", "F3EFEB"),
                      ("mouth", "18423B"), ("earin", "E07A92"), ("petal", "FFC0CC"), ("petalC", "E5628A")):
        a.paint(key, code)


# ── инструменты (как в boss4_sphinx.py) ───────────────────────────────────────────────────────────────────────
def tilt(c, axis, deg):
    c = Vector(c)
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-c)


def aim(p0, p1):
    """Матрица: ось z детали — от p0 к p1, начало в p0."""
    d = Vector(p1) - Vector(p0)
    up = "Y" if abs(d.normalized().y) < 0.95 else "X"
    return Matrix.Translation(Vector(p0)) @ d.to_track_quat("Z", up).to_matrix().to_4x4(), d.length


def bar(a, key, p0, p1, w, h=None, bevel=S.BEVEL):
    """Брусок от p0 до p1 сечением w × h."""
    m, ln = aim(p0, p1)
    h = h or w
    a.box(key, -w / 2, w / 2, -h / 2, h / 2, 0, ln, bevel=bevel, matrix=m)


def taper(a, key, p0, p1, w0, w1, h0=None, h1=None, bevel=S.BEVEL):
    """Сужение (frustum) от p0 к p1: сечение w0 × h0 → w1 × h1 (0 — острый конец)."""
    m, ln = aim(p0, p1)
    h0, h1 = h0 or w0, (h1 if h1 is not None else w1)
    a.frustum(key, (-w0 / 2, w0 / 2, -h0 / 2, h0 / 2), (-w1 / 2, w1 / 2, -h1 / 2, h1 / 2), 0, ln, bevel=bevel,
              matrix=m)


def hull(a, key, pts, bevel=0.0, matrix=None):
    """Гранёный выпуклый блок по точкам — скулы, морда, челюсть: скосы вместо коробок."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    out = bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.delete(bm, geom=list({v for v in out["geom_interior"] + out["geom_unused"]
                                    if isinstance(v, bmesh.types.BMVert)}), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=0.0004, verts=bm.verts, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    planes = S._convex_planes(bm)
    S._bevel(bm, bevel)
    a._add(bm, key, planes, matrix)


def tongue(a, keys, x, pts, ws, ts):
    """Загнутый язычок пламени в плоскости сбоку: звенья по точкам (y, z) шириной ws и толщиной ts, цвет на звено."""
    n = len(pts)
    for i, key in enumerate(keys):
        ring = []
        for j, k in ((i, 0.94 if i else 1.0), (i + 1, 1.0)):
            p0, p1 = Vector(pts[max(j - 1, 0)]), Vector(pts[min(j + 1, n - 1)])
            d = (p1 - p0).normalized()
            for u in (0.5, -0.5):
                for v in (0.5, -0.5):
                    ring.append((x + v * ts[j] * k, pts[j][0] - d.y * u * ws[j] * k, pts[j][1] + d.x * u * ws[j] * k))
        hull(a, key, ring)


def mir(*pts):
    """Точки на обеих сторонах головы."""
    return [(k * x, y, z) for x, y, z in pts for k in (1, -1)]


def clip(poly, window):
    """Выпуклый многоугольник poly внутри выпуклого window (оба против часовой): радужка под веком."""
    for i, p in enumerate(window):
        q = window[(i + 1) % len(window)]
        f = lambda r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])  # noqa: E731
        res = []
        for k, c in enumerate(poly):
            n = poly[(k + 1) % len(poly)]
            fc, fn = f(c), f(n)
            if fc >= 0:
                res.append(c)
            if fc * fn < 0:
                t = fc / (fc - fn)
                res.append((c[0] + t * (n[0] - c[0]), c[1] + t * (n[1] - c[1])))
        poly = res
    return poly


def oct_x(a, key, z0, z1, y0, y1, cut, x0, x1, bevel=S.BEVEL, matrix=None):
    """Восьмигранник в плоскости z–y (сбоку), вытянутый вдоль x."""
    a.prism(key, S.octagon(z0, z1, y0, y1, cut), min(x0, x1), max(x0, x1), axis="x", bevel=bevel, matrix=matrix)


def oct_y(a, key, x0, x1, z0, z1, cut, y0, y1, bevel=S.BEVEL, matrix=None):
    a.prism(key, S.octagon(x0, x1, z0, z1, cut), min(y0, y1), max(y0, y1), axis="y", bevel=bevel, matrix=matrix)


def side(a, key, pts_yz, x0, x1, bevel=S.BEVEL, matrix=None):
    """Профиль сбоку: выпуклый многоугольник (y, z), вытянутый вдоль x."""
    a.prism(key, [(z, y) for y, z in pts_yz], min(x0, x1), max(x0, x1), axis="x", bevel=bevel, matrix=matrix)


def hexa(cx, cz, r, sy=1.0):
    return [(cx + r * math.cos(math.radians(30 + 60 * k)), cz + r * sy * math.sin(math.radians(30 + 60 * k)))
            for k in range(6)]


def sx(s, u, v):
    return sorted((s * u, s * v))


SIDES = (("L", 1), ("R", -1))


# ── тело: широкая бочка — грудь колесом, подтянутое брюхо, круп ─────────────────────────────────────────────
CHEST = [(-1.55, 1.75), (-1.7, 2.1), (-1.5, 2.5), (-1.2, 2.64), (-0.3, 2.64), (-0.3, 1.5), (-0.9, 1.34), (-1.35, 1.44)]
WAIST = [(-0.4, 1.5), (-0.4, 2.6), (0.95, 2.52), (0.95, 1.66)]  # талия длиннее и уже плеч, живот подтянут
RUMP = [(0.85, 1.62), (0.85, 2.5), (1.15, 2.66), (1.6, 2.6), (1.85, 2.3), (1.85, 1.85), (1.6, 1.58)]
SHOULDER = [(-1.42, 1.62), (-1.46, 2.2), (-1.15, 2.52), (-0.62, 2.46), (-0.42, 1.9), (-0.6, 1.3), (-1.2, 1.22)]
HAUNCH = [(0.75, 1.75), (0.8, 2.4), (1.2, 2.64), (1.7, 2.5), (1.92, 2.05), (1.72, 1.4), (1.15, 1.24)]
X_WAIST, X_SHOULDER, X_HAUNCH = 0.8, 1.06, 1.02
PAD_SH = (-1.24, -0.6, 1.56, 2.24)  # щиток плеча (y0, y1, z0, z1)
PAD_HA = (1.02, 1.66, 1.62, 2.28)


def inside(pts, y, z, m=0.0):
    """Точка (y, z) внутри выпуклого профиля с запасом m от краёв."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    for i in range(n):
        (y0, z0), (y1, z1) = pts[i], pts[(i + 1) % n]
        cross = (y1 - y0) * (z - z0) - (z1 - z0) * (y - y0)
        if cross * (1 if area > 0 else -1) < m * math.hypot(y1 - y0, z1 - z0):
            return False
    return True


SCALE_W, SCALE_H = 0.165, 0.122  # полуширина (остриё к острию) и полувысота шестигранной пластины
SCALE_RIM = 0.02  # ширина тёмной кромки
SCALE_OVER = 1.12  # пластина больше своей ячейки сот: края заходят на соседей


def scale(a, s, x, y, z, rot=0.0, key="scale", top=False):
    """Чешуйка образа: плоская шестигранная пластина (острия вперёд и назад) со слабым изломом по середине. Передний
    верхний край утоплен в тело, задний и нижний приподняты и лежат на следующих пластинах — внахлёст, как черепица.
    Закрытые соседями и телом стенки не строятся (top — верхний ряд: верхняя стенка видна)."""
    w, h = SCALE_W * SCALE_OVER, SCALE_H * SCALE_OVER
    # (вдоль, вверх, высота над телом): остриё назад и нижний край — самые высокие
    rim = ((-w, 0.0, 0.016), (-w * 0.5, h, -0.004), (w * 0.5, h, 0.045), (w, 0.0, 0.112), (w * 0.5, -h, 0.082),
           (-w * 0.5, -h, 0.034))
    c, d = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pos = lambda u, v, e: (s * (x + e), y + u * c - v * d, z + u * d + v * c)  # noqa: E731
    t = (a.transform if a.transform is not None else Matrix()).to_3x3()
    up, fwd = (t @ Vector((0, -d, c))).normalized(), (t @ Vector((0, -c, -d))).normalized()
    # тёмная пластина чуть шире — чёткая кромка по краю, на ней светлая лицевая грань
    for name, k, lift in (("scaleE", 1.0 + SCALE_RIM / h, 0.0), (key, 1.0, 0.012)):
        hull(a, name, [pos(u * k, v * k, e + lift) for u, v, e in rim] + [pos(u * k, v * k, -0.03) for u, v, _ in rim])
        bm, dead = a.parts[-1][0], []
        for f in bm.faces:
            n = f.normal
            wall = abs(n.x) < 0.5
            if n.x * s < -0.5 or wall and (name == key or n.dot(fwd) > 0.3 or (n.dot(up) > 0.8 and not top)):
                dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context="FACES")


def scales(a, s, x, cells):
    """Ряды чешуи: cells — (y, z, поворот, верхний ряд, тёмная)."""
    for y, z, rot, top, dark in cells:
        scale(a, s, x, y, z, rot, "scaleD" if dark else "scale", top)


# бок: пять столбцов сот от плеча к бедру, чётные ниже на полряда
FLANK = [(-0.36 + 0.2475 * k, 2.42 - 0.244 * r - (0.122 if k % 2 else 0.0), 0.0, r == 0, r >= 2 or (k + r) % 4 == 3)
         for k in range(5) for r in range(4 if k in (0, 2) else 3)]  # книзу темнее, как на образе


def body(a):
    a.group = "Body"
    # ядро: грудь, талия, круп профилями сбоку; плечо и бедро — отдельные выпуклые массы (ноги), как у Сфинкса
    side(a, "jade", CHEST, -0.92, 0.92, bevel=0.0)  # рёбра закрыты плечами, воротником и пластинами
    side(a, "jade", WAIST, -X_WAIST, X_WAIST, bevel=0.0)  # закрыта чешуёй и плитами
    side(a, "jade", RUMP, -0.9, 0.9)
    # кремовые пластины груди (ступенями сверху вниз) и брюха — накладки без фаски
    for i, (z0, z1, w, y) in enumerate(((2.15, 2.45, 0.475, -1.6), (1.85, 2.15, 0.54, -1.74),
                                        (1.52, 1.85, 0.5, -1.69))):  # грудь колесом: середина выпирает вперёд
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, y - 0.04, y + 0.2, z0 + 0.02, z1 - 0.02, bevel=0.0)
    # брюхо: на талии пластины шире корпуса — кремовая полоса видна и сбоку; к паху поднимается
    for i, (y, z0, w) in enumerate(((-1.1, 1.26, 0.5), (-0.5, 1.3, 0.52), (0.08, 1.38, 0.84), (0.6, 1.46, 0.83))):
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, y - 0.27, y + 0.27, z0, z0 + 0.26, bevel=0.0)
    # хребет: тёмные плиты, розовый гребень языками (выше к середине, наклон назад)
    for y0, y1, z in ((-1.2, -0.6, 2.62), (-0.6, 0.0, 2.58), (0.0, 0.6, 2.54), (0.6, 1.2, 2.6), (1.2, 1.76, 2.57)):
        a.box("emer", -0.5, 0.5, y0 + 0.02, y1 - 0.02, z - 0.06, z + 0.12, bevel=0.0)
    for i, (y, h) in enumerate(((-0.95, 0.36), (-0.43, 0.46), (0.1, 0.52), (0.63, 0.5), (1.14, 0.42), (1.6, 0.34))):
        z, t = (2.56, 0.09) if i % 2 == 0 else (2.55, 0.08)  # соседние зубцы разной толщины: нет совпадающих граней
        side(a, "pink", [(y - 0.25, z), (y + 0.24, z), (y + 0.3, z + h + 0.12)], -t, t, bevel=0.0)
        side(a, "pinkL", [(y + 0.06, z + 0.06 + h * 0.5), (y + 0.26, z + 0.06 + h * 0.5), (y + 0.3, z + h + 0.12)],
             -t - 0.015, t + 0.015, bevel=0.0)
    for s in (1, -1):  # чешуя на талии между плечом и бедром
        scales(a, s, X_WAIST, FLANK)


MASS_CAP = 0.09  # выпуклая середина массы плеча/бедра над ступенью-фаской


def mass(a, s, prof, x0, x1):
    """Масса плеча/бедра: профиль до x1 и ступенью выпуклая середина (профиль сжат к центру) — объём, не плита."""
    side(a, "jade", prof, *sx(s, x0, x1))
    cy = sum(p[0] for p in prof) / len(prof)
    cz = sum(p[1] for p in prof) / len(prof)
    cap = [(cy + (y - cy) * 0.84, cz + (z - cz) * 0.84) for y, z in prof]
    side(a, "jade", cap, *sx(s, x1 - 0.02, x1 + MASS_CAP))


def pad(a, s, x, y0, y1, z0, z1, n=3):
    """Щиток: тёмная плита с фаской и выпуклые квадраты n × n того же цвета (квадраты, не круглые — D36)."""
    oct_x(a, "emer", z0, z1, y0, y1, 0.07, s * (x - 0.04), s * (x + 0.08))
    q = 0.062 if n == 3 else 0.08
    for r in range(n):
        for c in range(n):
            yc = y0 + (y1 - y0) * ((c + 0.5) / n * 0.8 + 0.1)
            zc = z1 - (z1 - z0) * ((r + 0.5) / n * 0.8 + 0.1)
            a.box("emer", *sx(s, x + 0.07, x + 0.13), yc - q, yc + q, zc - q, zc + q, bevel=0.0)


# ── шея и воротник ────────────────────────────────────────────────────────────────────────────────────────────
NECK_LO = [(-1.5, 2.1), (-1.85, 2.5), (-1.88, 2.9), (-1.4, 3.2), (-0.9, 2.95), (-0.8, 2.35)]
NECK_HI = [(-1.82, 2.7), (-2.0, 3.1), (-2.1, 3.6), (-1.7, 3.95), (-1.2, 3.7), (-1.1, 3.0)]
THROAT = ((-1.5, 2.05), (-1.78, 2.32), (-1.93, 2.62), (-2.0, 2.93), (-2.06, 3.22), (-2.14, 3.5))
HEAD_OFF = Matrix.Translation((0.0, -0.28, 0.15))  # шея поднимается почти вертикально, голова над грудью — по образу

NECK_ROT = -58
NECK_CELLS = []
for _k in range(-3, 6):  # те же соты, повёрнутые вдоль шеи
    for _r in range(-4, 5):
        _u, _v = 0.2475 * _k, 0.244 * _r - (0.122 if _k % 2 else 0.0)
        _c, _d = math.cos(math.radians(NECK_ROT)), math.sin(math.radians(NECK_ROT))
        _y, _z = -1.62 + _u * _c - _v * _d, 3.3 + _u * _d + _v * _c
        if inside(NECK_HI if _z > 3.12 else NECK_LO, _y, _z, 0.07) and _z < 3.62 and _z > 2.7 + 0.53 * (_y + 1.25):
            NECK_CELLS.append((_y, _z, NECK_ROT, True, (_k + 2 * _r) % 3 == 0))


def neck(a):
    a.group = "Neck"
    side(a, "jade", NECK_LO, -0.67, 0.67)
    side(a, "jade", NECK_HI, -0.57, 0.57)
    # кремовые пластины горла: сегменты по изгибу от подбородка до груди, к низу шире
    for i in range(len(THROAT) - 1):
        (y0, z0), (y1, z1) = THROAT[i], THROAT[i + 1]
        c = ((y0 + y1) / 2, (z0 + z1) / 2)
        phi = math.degrees(math.atan2(-(y1 - y0), z1 - z0))
        ln = math.hypot(y1 - y0, z1 - z0) / 2 + 0.015
        w = 0.49 - 0.03 * i
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, c[0] - 0.15, c[0] + 0.05, c[1] - ln, c[1] + ln,
              matrix=tilt((0, c[0], c[1]), "X", phi))
    for s in (1, -1):  # чешуя по бокам шеи: остриями вниз-назад, ряды спускаются к воротнику
        scales(a, s, 0.57, [c for c in NECK_CELLS if c[1] > 3.12])
        scales(a, s, 0.67, [c for c in NECK_CELLS if c[1] <= 3.12])
    # воротник: золото с квадратными заклёпками, под ним бирюзовая лента с малиновым зигзагом
    # воротник лежит на основании шеи: перед опущен на грудь, зад на холке
    m = tilt((0, -1.25, 2.5), "X", 28)
    a.frame("gold", S.octagon(-0.8, 0.8, -2.05, -0.45, 0.26), 0.22, 2.5, 2.68, axis="z", bevel=0.0, matrix=m)
    a.frame("teal", S.octagon(-0.84, 0.84, -2.09, -0.41, 0.28), 0.17, 2.18, 2.5, axis="z", bevel=0.0, matrix=m)
    a.frame("gold", S.octagon(-0.87, 0.87, -2.12, -0.38, 0.29), 0.19, 2.1, 2.19, axis="z", bevel=0.0, matrix=m)
    for x in (-0.44, -0.15, 0.15, 0.44):  # квадратные заклёпки на золоте
        a.box("goldL", x - 0.065, x + 0.065, -2.08, -2.03, 2.55, 2.63, bevel=0.0, matrix=m)
    for s in (1, -1):  # крупный малиновый зигзаг по ленте, по три звена с каждой стороны медальона
        pts = ((0.24, 2.27), (0.36, 2.43), (0.46, 2.27), (0.58, 2.43))
        for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
            bar(a, "magenta", m @ Vector((s * u0, -2.095, v0)), m @ Vector((s * u1, -2.095, v1)), 0.06, 0.05, bevel=0.0)
    a.group = "Body"  # медальон висит под воротником на груди
    a.box("gold", -0.07, 0.07, -1.96, -1.84, 1.98, 2.14, bevel=0.0)
    a.prism("rim", hexa(0.0, 1.8, 0.31), -1.9, -1.64, axis="y", bevel=0.0)
    a.prism("gold", hexa(0.0, 1.8, 0.28), -1.98, -1.88, axis="y")
    a.prism("glow", hexa(0.0, 1.8, 0.18), -2.02, -1.97, axis="y", bevel=0.0)
    a.prism("glowL", hexa(-0.06, 1.86, 0.06), -2.035, -2.01, axis="y", bevel=0.0)


# ── голова: крупная (≈ треть роста с гривой), драконья морда ───────────────────────────────────────────────────
HY = -2.42  # лицевая плоскость черепа


def head(a):
    a.group = "Head"
    a.transform = G @ HEAD_OFF
    # череп: лицо клином (середина вперёд), виски и затылок скошены — не коробка
    hull(a, "jade", mir((0.0, -2.5, 3.6), (0.0, -2.5, 4.6), (0.72, -2.286, 3.56), (0.7, -2.292, 4.6), (0.8, -1.95, 3.5),
                        (0.76, -1.95, 4.6), (0.64, -1.3, 3.36), (0.6, -1.3, 4.56)))
    oct_y(a, "jadeS", -0.56, 0.56, 3.12, 3.5, 0.12, -2.1, -1.4)  # низ черепа к шее
    # морда: широкое основание сужается к перехвату, дальше раструб носа; верхние рёбра скошены
    hull(a, "jade", mir((0.6, -2.3, 3.32), (0.6, -2.3, 3.72), (0.34, -2.3, 3.98), (0.43, -2.95, 3.3), (0.43, -2.95, 3.6),
                        (0.27, -2.95, 3.75)))
    hull(a, "jade", mir((0.41, -2.85, 3.3), (0.41, -2.85, 3.6), (0.27, -2.85, 3.74), (0.38, -3.2, 3.29),
                        (0.38, -3.2, 3.6), (0.28, -3.2, 3.68)))
    hull(a, "jade", mir((0.38, -3.1, 3.28), (0.38, -3.1, 3.64), (0.48, -3.34, 3.25), (0.48, -3.34, 3.62), (0.44, -3.58, 3.3),
                        (0.42, -3.56, 3.62), (0.36, -3.34, 3.7)))
    # спинка носа от переносицы: у глаз узкая, к ноздрям шире, с изломом
    hull(a, "jadeL", mir((0.13, -2.44, 4.32), (0.13, -2.56, 4.26), (0.2, -2.84, 3.94), (0.2, -2.3, 3.8), (0.2, -2.84, 3.7)))
    hull(a, "jadeL", mir((0.19, -2.8, 3.96), (0.23, -3.28, 3.74), (0.23, -3.28, 3.6), (0.19, -2.8, 3.6)))
    for s in (1, -1):
        # бугры ноздрей по углам носа, между ними ложбина
        hull(a, "jadeL", [(s * x, y, z) for x, y, z in ((0.15, -3.6, 3.56), (0.45, -3.585, 3.56), (0.19, -3.56, 3.8),
                          (0.41, -3.54, 3.82), (0.17, -3.2, 3.62), (0.43, -3.2, 3.6), (0.2, -3.26, 3.76), (0.4, -3.26, 3.76))])
        nose = [(0.2, 3.58), (0.32, 3.58), (0.41, 3.71), (0.28, 3.71)]
        a.prism("line", [(s * x, z) for x, z in (nose if s > 0 else nose[::-1])], -3.615, -3.55, axis="y", bevel=0.0)
        # скула: гранёный клин под глазом, выступает вперёд и в сторону, спускается к углу рта
        hull(a, "jadeL", [(s * x, y, z) for x, y, z in ((0.3, -2.6, 3.8), (0.66, -2.42, 3.86), (0.84, -2.12, 3.9),
                          (0.88, -2.0, 3.72), (0.82, -2.06, 3.5), (0.62, -2.6, 3.5), (0.42, -2.76, 3.62), (0.5, -2.2, 3.5))])
    # нижняя челюсть: спереди узкая, к углу челюсти шире и выше; угол гранёный
    hull(a, "cream", mir((0.3, -3.44, 3.12), (0.3, -3.4, 3.28), (0.34, -3.3, 3.03), (0.36, -3.3, 3.28), (0.46, -2.5, 3.02),
                         (0.5, -2.5, 3.32)))
    hull(a, "cream", mir((0.46, -2.74, 3.01), (0.54, -2.7, 3.32), (0.7, -2.5, 3.42), (0.85, -2.06, 3.56), (0.8, -2.2, 3.16),
                         (0.78, -1.66, 3.52), (0.7, -1.72, 3.22), (0.5, -1.8, 3.0), (0.56, -2.4, 2.98)))
    for s in (1, -1):
        up = 0.0 if STERN else (0.07 if s > 0 else 0.03)  # ухмылка: уголок к скуле вверх, слева выше
        for p0, p1, w in (((0.44, -3.46, 3.275), (0.465, -3.28, 3.255), 0.03), ((0.47, -3.32, 3.27), (0.42, -2.95, 3.3), 0.035),
                          ((0.42, -2.98, 3.3), (0.6, -2.62, 3.37), 0.045), ((0.6, -2.64, 3.37), (0.76, -2.36, 3.52 + up), 0.055),
                          ((0.7, -2.45, 3.58 + up), (0.81, -2.28, 3.56 + up), 0.05)):
            if STERN and p0[0] == 0.7:
                continue
            bar(a, "mouth", (s * p0[0], *p0[1:]), (s * p1[0], *p1[1:]), w, w, bevel=0.0)
        # клык с края верхней губы вниз поверх нижней челюсти, как на образе
        a.frustum("tooth", (s * 0.38 - 0.075, s * 0.38 + 0.075, -3.36, -3.2), (s * 0.37, s * 0.37, -3.3, -3.3),
                  3.29, 3.0, bevel=0.0)
    # бородка: три пряди ступенями, средняя длиннее
    a.box("mint", -0.3, 0.3, -2.76, -2.44, 2.92, 3.06, bevel=0.0)  # основание бородки под подбородком
    for x, z1 in ((-0.23, 2.68), (0.23, 2.68)):
        hull(a, "mint", [(x + k * u, y, z) for u, z in ((0.08, 2.95), (0.07, z1 + 0.1), (0.03, z1)) for k in (1, -1)
                         for y in (-2.7, -2.52)])
    hull(a, "mint", [(k * u, y, z) for u, y, z in ((0.13, -2.78, 2.965), (0.13, -2.5, 2.965), (0.12, -2.8, 2.66), (0.1, -2.54, 2.66))
                     for k in (1, -1)])
    hull(a, "mint", [(k * u, y, z) for u, y, z in ((0.1, -2.79, 2.7), (0.1, -2.56, 2.7), (0.07, -2.96, 2.42), (0.05, -2.86, 2.36))
                     for k in (1, -1)])  # кончик загнут вперёд
    a.box("mintL", -0.05, 0.05, -2.82, -2.7, 2.68, 2.94, bevel=0.0)
    # плавники-бакенбарды: плоские зубчатые лезвия назад-наружу, сверху вниз короче
    for s in (1, -1):
        for i, (z, ln, key, dz) in enumerate(((4.0, 0.6, "mint", 26), (3.8, 0.78, "mintL", 10),
                                             (3.6, 0.72, "mint", -8), (3.42, 0.54, "mintL", -26))):
            m = tilt((s * 0.7, -2.15, z), "Z", -s * 32) @ tilt((s * 0.7, -2.15, z), "X", dz)
            side(a, key, [(-2.15, z - 0.15), (-2.15 + ln, z + 0.02), (-2.15 + ln * 0.62, z + 0.19), (-2.15, z + 0.16)],
                 *sx(s, 0.71 + 0.012 * i, 0.8 + 0.012 * i), bevel=0.0, matrix=m)
    eyes(a)
    # уши: чаша смотрит вперёд-наружу, остриё в сторону-вверх; розовая внутренность видна спереди (как на образе)
    for s in (1, -1):
        m = tilt((s * 0.66, -1.95, 4.3), "Z", s * 24)
        ear = [(0.6, 4.1), (1.0, 4.18), (1.52, 4.86), (1.0, 4.74), (0.6, 4.5)]
        cup = [(0.74, 4.2), (0.97, 4.26), (1.34, 4.73), (1.0, 4.63), (0.74, 4.45)]
        for key, pts, y0, y1, b in (("jade", ear, -2.03, -1.87, S.BEVEL), ("earin", cup, -2.05, -2.0, 0.0)):
            a.prism(key, [(s * x, z) for x, z in (pts if s > 0 else pts[::-1])], y0, y1, axis="y", bevel=b, matrix=m)
    crown(a)
    horn(a)


EYE = [(-0.29, 0.05), (-0.265, -0.07), (-0.15, -0.155), (0.03, -0.18), (0.2, -0.13), (0.315, 0.03), (0.335, 0.135)]
EYE_TURN = 16.5  # грань лица скошена клином: глаз виден и в анфас, и в 3/4


def eyes(a):
    """Самодовольный взгляд образа: вытянутая к виску миндаль под ровным тяжёлым веком, нижнее веко поджато, крупная
    янтарная радужка срезана веком, взгляд вбок; бирюзовые тени; бровь с изломом — от переносицы круто вверх, дальше
    плоско к виску, ближняя чуть приподнята."""
    lo, hi = EYE[0], EYE[-1]
    for s in (1, -1):
        m = Matrix.Translation((s * 0.41, -2.5 + 0.41 * 0.2965, 4.06)) @ Matrix.Rotation(math.radians(s * EYE_TURN), 4, "Z")

        def plate(key, pts, y0, y1, bevel=0.0):
            pts = [(s * u, v) for u, v in pts]
            a.prism(key, pts if s > 0 else pts[::-1], y0, y1, axis="y", bevel=bevel, matrix=m)

        plate("line", [(-0.335, 0.06), (-0.305, -0.09), (-0.17, -0.19), (0.03, -0.215), (0.225, -0.16), (0.36, 0.02),
                       (0.44, 0.2)], -0.02, 0.03)
        plate("eye", EYE, -0.035, 0.0)
        g = -0.03 if s < 0 else -0.06  # взгляд чуть вбок, к камере
        circle = lambda r, rz, dv=0.0: [(g + r * math.cos(math.pi * (k + 0.5) / 4),  # noqa: E731
                                         0.0 + dv + rz * math.sin(math.pi * (k + 0.5) / 4)) for k in range(8)]
        inner = [(u * 0.97, v * 0.95) for u, v in EYE]
        plate("irisD", clip(circle(0.19, 0.2), inner), -0.045, -0.02)
        plate("iris", clip(circle(0.15, 0.115, -0.06), inner), -0.053, -0.035)
        plate("pupil", clip(circle(0.09, 0.115, 0.02), inner), -0.062, -0.045)
        a.box("glint", *sx(1, s * g + 0.02, s * g + 0.1), -0.072, -0.055, 0.01, 0.075, bevel=0.0, matrix=m)
        k = 0.1 if STERN else 0.0
        # веко: ровная тяжёлая складка с тёмной кромкой, к виску выше
        plate("lid", [(lo[0] - 0.04, lo[1] + 0.005 - k), (hi[0] + 0.04, hi[1] - 0.005 - k), (hi[0] + 0.06, 0.33), (-0.02, 0.35),
                      (lo[0] - 0.05, 0.22)], -0.085, 0.02)
        plate("line", [(lo[0] - 0.05, lo[1] - 0.02 - k), (hi[0] + 0.09, hi[1] - 0.01 - k), (hi[0] + 0.1, hi[1] + 0.045 - k),
                       (lo[0] - 0.05, lo[1] + 0.025 - k)], -0.1, 0.026)
        up = -0.04 if STERN else -0.01 if s < 0 else 0.035
        plate("brow", [(-0.355, 0.15 + up / 2), (-0.26, 0.145 + up / 2), (-0.01, 0.295 + up), (-0.05, 0.44 + up), (-0.39, 0.29 + up / 2)], -0.17, 0.02)
        plate("brow", [(-0.05, 0.28 + up), (0.17, 0.31 + up), (0.2, 0.465 + up), (-0.08, 0.425 + up)], -0.155, 0.02)
        plate("brow", [(0.14, 0.31 + up), (0.4, 0.235 + up), (0.45, 0.33 + up), (0.17, 0.46 + up)], -0.145, 0.015)


def crown(a):
    """Золотая корона: обруч с меандром, пять зубцов, малиновый шестигранный камень спереди."""
    a.frame("gold", S.octagon(-0.78, 0.78, HY - 0.06, -1.2, 0.24), 0.14, 4.56, 4.78, axis="z")
    for s in (1, -1):
        # спираль на обруче: четыре планки закручиваются внутрь
        for u0, u1, z0, z1 in ((0.3, 0.6, 4.72, 4.75), (0.57, 0.6, 4.6, 4.72), (0.39, 0.57, 4.605, 4.63), (0.39, 0.42, 4.63, 4.68)):
            a.box("rim", *sx(s, u0, u1), HY - 0.075, HY - 0.055, z0, z1, bevel=0.0)
        a.box("goldL", *sx(s, 0.75, 0.8), -2.0, -1.84, 4.6, 4.74, bevel=0.0)  # квадратная заклёпка сбоку
        # зубцы с изломом: наружу, затем вверх; передний выше, боковой шире отведён
        for (xa, ya, za), (xb, yb, zb), (xc, yc, zc), w in (
                ((0.31, HY + 0.02, 4.7), (0.45, HY - 0.02, 4.98), (0.43, HY + 0.02, 5.3), 0.2),
                ((0.66, HY + 0.2, 4.7), (0.86, HY + 0.16, 4.92), (0.87, HY + 0.2, 5.2), 0.2)):
            lo = [(s * (xa + u * w), ya + v, za) for u in (0.5, -0.5) for v in (0.07, -0.07)]
            mid = [(s * (xb + u * w * 0.8), yb + v, zb - u * 0.09) for u in (0.5, -0.5) for v in (0.065, -0.065)]
            hi = [(s * (xc + u * w * 0.42), yc + v, zc - u * 0.05) for u in (0.5, -0.5) for v in (0.045, -0.045)]
            hull(a, "gold", lo + mid)
            hull(a, "gold", mid + hi)
    a.prism("gold", [(-0.22, 4.84), (-0.2, 4.6), (0.0, 4.4), (0.2, 4.6), (0.22, 4.84)], HY - 0.12, HY + 0.035,
            axis="y")  # мыс короны к переносице, в нём рубин
    a.prism("ruby", hexa(0.0, 4.65, 0.11), HY - 0.15, HY - 0.11, axis="y", bevel=0.0)
    a.prism("rubyL", hexa(-0.03, 4.68, 0.035), HY - 0.16, HY - 0.145, axis="y", bevel=0.0)


def horn(a):
    """Рог-кристалл: тёмное шестигранное основание наклонено вперёд, выше излом и ствол почти вверх, конец тупой."""
    def ring(y, z, rx, ry, lean):
        return [(rx * math.cos(math.pi * k / 3 + math.pi / 6) , y + ry * math.sin(math.pi * k / 3 + math.pi / 6),
                 z + lean * math.sin(math.pi * k / 3 + math.pi / 6)) for k in range(6)]

    hull(a, "glowD", ring(-2.1, 4.62, 0.27, 0.27, 0.0) + ring(-2.42, 5.14, 0.245, 0.23, 0.12))
    hull(a, "glow", ring(-2.4, 5.1, 0.215, 0.2, 0.12) + ring(-2.6, 5.5, 0.165, 0.155, 0.05))
    hull(a, "glow", ring(-2.6, 5.5, 0.165, 0.155, 0.05) + ring(-2.62, 5.95, 0.085, 0.085, 0.03))


# ── грива: крупная масса языков пламени сакуры веером за головой и по шее ──────────────────────────────────────
def flat(a, key, p0, p1, t0, t1, h0, h1):
    """Плоское сужение от p0 к p1: толщина t поперёк (по x), ширина h в плоскости изгиба. Возвращает матрицу."""
    p0, p1 = Vector(p0), Vector(p1)
    zax = (p1 - p0).normalized()
    xax = Vector((1, 0, 0)) - zax * zax.x
    xax = xax.normalized() if xax.length > 1e-4 else Vector((0, 1, 0))
    yax = zax.cross(xax)
    m = Matrix((xax, yax, zax)).transposed().to_4x4()
    m.translation = p0
    a.frustum(key, (-t0 / 2, t0 / 2, -h0 / 2, h0 / 2), (-t1 / 2, t1 / 2, -h1 / 2, h1 / 2), 0, (p1 - p0).length,
              bevel=0.0, matrix=m)
    return m


def turn(d, to, deg):
    """Направление d, повёрнутое к to на deg градусов (но не дальше него)."""
    d, to = d.normalized(), Vector(to).normalized()
    full = math.degrees(d.angle(to))
    n = to - d * d.dot(to)
    if full < 1 or n.length < 1e-4:
        return d
    r = math.radians(min(deg, full - 4) if full > 4 else 0)
    return d * math.cos(r) + n.normalized() * math.sin(r)


def lock(a, p0, d, ln, w, base="pink", flower=False, to=(0, 0, 1), bend=(-9, 50), spur=False, horn=(0.41, 0.2)):
    """Язык пламени: единая изогнутая лента из трёх сужающихся звеньев — тело, шея, загнутый к to острый рожок.
    Низ звеньев идёт плавной дугой, верх ломается у рожка: есть направление, а не симметричный лепесток."""
    p0, d = Vector(p0), Vector(d).normalized()
    d2, d3 = turn(d, to, bend[0]), turn(d, to, bend[1])
    c = [p0, p0 + d * ln * 0.95]
    c.append(c[1] + d2 * ln * 0.55)
    c.append(c[2] + d3 * ln * 0.66)
    flow = turn(d, to, 90) if d.angle(Vector(to)) > 0.1 else Vector((0, 1, 0))
    side_x = d.cross(flow)
    side_x = side_x.normalized() if side_x.length > 1e-3 else Vector((1, 0, 0))
    dirs = [d, (d + d2).normalized(), (d2 + d3).normalized(), d3]
    e, q = horn  # полуширина у излома и на конце: рожок гривы толстый и тупой, как на образе
    hs, ts = (w * 0.5, w * 0.57, w * e, w * q), (w * 0.44, w * 0.46, w * (e - 0.03), w * (q - 0.01))

    def ring(i, k=1.0, back=0.0):
        up = side_x.cross(dirs[i]).normalized()
        q = c[i] - dirs[i] * back
        return [q + up * (u * hs[i] * k) + side_x * (v * ts[i] * k) for u in (1, -1) for v in (1, -1)]

    hull(a, base, ring(0) + ring(1))
    hull(a, "pinkL", ring(1, 0.93, 0.03) + ring(2))
    hull(a, "peach", ring(2, 0.92, 0.02) + ring(3))
    up = side_x.cross(d).normalized()
    if up.dot(Vector(to)) < 0:
        up = -up
    if spur:  # зубчик на спине языка, загнут туда же
        q = p0 + d * ln * 0.72 + up * hs[1] * 0.8
        tip = q + (d * 0.55 + up).normalized() * w * 0.62
        hull(a, "pinkL", [q + d * (u * w * 0.2) + side_x * (v * w * 0.16) for u in (1, -1) for v in (1, -1)]
             + [tip + side_x * 0.03, tip - side_x * 0.03])
    if flower:  # цветок сакуры на наружной грани
        sgn = 1 if p0.x >= 0 else -1
        sd = side_x if side_x.x * sgn > 0 else -side_x
        m = Matrix((sd, d, sd.cross(d))).transposed().to_4x4()
        m.translation = p0 + d * ln * 0.66 + sd * w * 0.45
        for k in range(3):  # лепестки разной толщины — без совпадающих граней
            a.box("petal", -0.04, 0.035 + 0.007 * k, -0.17, 0.17, -0.055, 0.055, bevel=0.0, matrix=m @ tilt((0, 0, 0), "X", 60 * k))
        a.box("petalC", 0.0, 0.065, -0.045, 0.045, -0.045, 0.045, bevel=0.0, matrix=m)


def mane(a):
    """Грива веером: лучи из центра за черепом от макушки до загривка — сбоку полукруг, языки раздельные."""
    a.group = "Head"
    a.transform = G @ HEAD_OFF
    cy, cz = -1.45, 4.12
    side(a, "pinkD", [(-1.7, 3.5), (-1.7, 4.82), (-1.3, 4.86), (-0.95, 4.6), (-0.78, 4.15), (-0.95, 3.6)], -0.6, 0.6)
    # все языки сносит назад, рожки загнуты вверх; длины и углы разные — пламя на ветру, не розетка
    # x, угол от вертикали, длина, толщина, разлёт вбок, цвет, цветок, зубчик
    rows = [(0.0, 40, 0.86, 0.44, 0.0, "pink", False, True), (0.04, 68, 1.08, 0.46, 0.04, "pinkD", False, True),
            (-0.04, 96, 0.98, 0.44, -0.04, "pink", False, False)]
    for s in (1, -1):
        k = 1.0 if s > 0 else 0.93
        rows += [(s * 0.4, 30, 0.72 * k, 0.4, s * 0.36, "pinkD", False, False),
                 (s * 0.5, 55, 1.0 * k, 0.44, s * 0.46, "pink", False, True),
                 (s * 0.54, 82, 1.12 * k, 0.46, s * 0.54, "pinkD", True, False),
                 (s * 0.52, 107, 1.0 * k, 0.43, s * 0.54, "pink", True, False),
                 (s * 0.48, 133, 0.8 * k, 0.38, s * 0.48, "pinkD", False, True)]
    for x, deg, ln, w, xd, key, fl, sp in rows:
        r = math.radians(deg)
        dy, dz = math.sin(r), math.cos(r)
        lock(a, (x, cy + 0.34 * dy, cz + 0.42 * dz), (xd, dy, dz), ln, w, base=key, flower=fl, spur=sp)
    a.group = "Neck"  # по задней линии шеи до холки: короче, продолжают веер вниз
    a.transform = G
    side(a, "pinkD", [(-1.75, 3.95), (-1.25, 3.8), (-0.72, 2.8), (-0.95, 2.62), (-1.4, 3.3)], -0.36, 0.36)
    for x, y, z, deg, ln, w, key in ((0.26, -1.28, 3.46, 98, 0.66, 0.4, "pink"), (-0.26, -1.28, 3.46, 98, 0.66, 0.4, "pink"),
                                     (0.0, -1.1, 3.18, 98, 0.62, 0.42, "pinkD"), (0.0, -0.9, 2.88, 96, 0.5, 0.36, "pink")):
        r = math.radians(deg)
        lock(a, (x, y, z), (x * 0.6, math.sin(r), math.cos(r)), ln, w, base=key)


# ── ноги: толстые столбы, браслет, бахрома, раздвоенное копыто, пламя сзади ───────────────────────────────────
def foot(a, s, x, y, z_cuff):
    a.box("gold", *sx(s, x - 0.3, x + 0.3), y - 0.3, y + 0.3, z_cuff, z_cuff + 0.2)
    a.box("rim", *sx(s, x - 0.305, x + 0.305), y - 0.305, y + 0.305, z_cuff + 0.005, z_cuff + 0.03, bevel=0.0)
    for dx in (-0.13, 0.13):  # бирюзовые ромбы спереди
        m = tilt((s * (x + dx), y - 0.31, z_cuff + 0.1), "Y", 45)
        a.box("teal", s * (x + dx) - 0.05, s * (x + dx) + 0.05, y - 0.32, y - 0.3, z_cuff + 0.05, z_cuff + 0.15,
              bevel=0.0, matrix=m)
    a.box("jade", *sx(s, x - 0.2, x + 0.2), y - 0.2, y + 0.2, 0.2, z_cuff + 0.02, bevel=0.0)  # бабка
    for dx, dy in ((-0.18, -0.23), (0.0, -0.24), (0.18, -0.23), (-0.23, 0.0), (0.23, 0.0)):  # бахрома
        cx, cy = s * (x + dx), y + dy
        a.frustum("jadeL", (cx - 0.07, cx + 0.07, cy - 0.05, cy + 0.05), (cx, cx, cy, cy), z_cuff + 0.01,
                  z_cuff - 0.18, bevel=0.0)
    for k in (-1, 1):  # раздвоенное копыто: книзу шире, как на образе
        b, t = sx(s, x + k * 0.015, x + k * 0.31), sx(s, x + k * 0.015, x + k * 0.22)
        a.frustum("hoof", (*b, y - 0.38, y + 0.25), (*t, y - 0.23, y + 0.22), 0.0, 0.27, bevel=0.0)
    # пламя у копыта: большой язычок загнут вверх, второй ниже и назад — с внешней стороны, как на образе
    z, xf = z_cuff, s * (x + 0.27)
    tongue(a, ("flame", "flame", "flameL"), xf, [(y + 0.08, z - 0.02), (y + 0.4, z + 0.0), (y + 0.62, z + 0.26), (y + 0.56, z + 0.62)],
           (0.3, 0.38, 0.25, 0.06), (0.24, 0.26, 0.18, 0.06))
    tongue(a, ("flame", "flameL"), xf + s * 0.015, [(y + 0.36, z - 0.1), (y + 0.68, z - 0.04), (y + 0.92, z + 0.24)],
           (0.22, 0.2, 0.05), (0.19, 0.16, 0.05))


def legs(a):
    for t, s in SIDES:
        x = 0.7
        raised = POSE == "ref" and t == "R"  # ближняя к камере 3/4, как на образе
        a.group = "UpperF" + t
        upper = tilt((s * x, -0.85, 2.0), "Y", 12) @ tilt((s * x, -0.85, 2.0), "X", -38) if raised else Matrix()
        a.transform = G @ upper
        mass(a, s, SHOULDER, 0.45, X_SHOULDER)
        pad(a, s, X_SHOULDER + MASS_CAP, *PAD_SH)
        a.group = "LowerF" + t
        # жест образа: предплечье вперёд-вверх (колено выносится вперёд), бабка с копытом свисает назад
        elbow, knee = Vector((s * x, -0.95, 1.36)), Vector((s * x, -0.95, 0.74))
        fore = upper @ tilt(elbow, "X", -58)
        a.transform = G @ fore if raised else G
        a.frustum("jade", (*sx(s, x - 0.35, x + 0.33), -1.29, -0.6), (*sx(s, x - 0.23, x + 0.23), -1.18, -0.72), 1.5, 0.66)
        side(a, "jadeL", [(-1.27, 1.0), (-1.3, 0.84), (-1.22, 0.74), (-1.1, 0.8), (-1.1, 1.0)],
             *sx(s, x - 0.17, x + 0.17), bevel=0.0)  # колено
        side(a, "flame", [(-0.75, 1.1), (-0.44, 1.2), (-0.24, 1.54), (-0.6, 1.4)], *sx(s, x - 0.08, x + 0.08),
             bevel=0.0)  # пламя за локтем
        side(a, "flameL", [(-0.42, 1.34), (-0.29, 1.42), (-0.16, 1.66), (-0.34, 1.56)], *sx(s, x - 0.06, x + 0.06),
             bevel=0.0)
        if raised:
            a.transform = G @ Matrix.Translation(fore @ knee - knee) @ tilt(knee, "X", 10)
            a.box("jade", *sx(s, x - 0.215, x + 0.215), -1.16, -0.74, 0.6, 0.95, bevel=0.0)  # согнутое запястье
        foot(a, s, x, -0.95, 0.5)
        a.transform = G
        a.group = "ThighB" + t
        mass(a, s, HAUNCH, 0.42, X_HAUNCH)
        pad(a, s, X_HAUNCH + MASS_CAP, *PAD_HA)
        a.group = "ShinB" + t  # голень назад к скакательному суставу, плюсна вниз
        taper(a, "jade", (s * x, 1.32, 1.6), (s * x, 1.68, 0.98), 0.64, 0.46, 0.68, 0.46)
        a.box("jadeS", *sx(s, x - 0.22, x + 0.22), 1.5, 1.88, 0.82, 1.14, bevel=0.0, matrix=tilt((0, 1.69, 0.98), "X", 12))  # сустав
        side(a, "flame", [(1.8, 0.86), (2.06, 0.94), (2.24, 1.26), (1.9, 1.14)], *sx(s, x - 0.08, x + 0.08),
             bevel=0.0)  # пламя за скакательным суставом
        taper(a, "jade", (s * x, 1.69, 1.02), (s * x, 1.48, 0.5), 0.45, 0.42, 0.44, 0.42)
        foot(a, s, x, 1.48, 0.48)


# ── хвост: толстая дуга вверх, кремовый низ, розовый гребень, кисть-пламя ──────────────────────────────────────
TAIL = ((0.0, 1.65, 2.25), (0.0, 2.4, 1.95), (0.0, 3.07, 2.2), (0.0, 3.33, 2.85), (0.0, 3.07, 3.5))


def tail(a):
    a.group = "Tail"
    ws = (0.66, 0.56, 0.47, 0.38)
    for i in range(4):
        p0, p1 = Vector(TAIL[i]), Vector(TAIL[i + 1])
        n = (p1 - p0).normalized()
        taper(a, "jade", p0 - n * 0.1, p1 + n * 0.08, ws[i], ws[i] * 0.88)
        down = Vector((0, n.z, -n.y))
        taper(a, "cream", p0 + down * ws[i] * 0.5, p1 + down * ws[i] * 0.44, ws[i] * 0.62, ws[i] * 0.55, 0.06,
              0.06, bevel=0.0)
        up = -down
        mid = (p0 + p1) / 2 + up * (ws[i] * 0.44)
        t = 0.06 if i % 2 == 0 else 0.05
        side(a, "pink", [(mid.y - 0.16 * n.y, mid.z - 0.16 * n.z), (mid.y + 0.16 * n.y, mid.z + 0.16 * n.z),
                         (mid.y + 0.22 * n.y + up.y * 0.26, mid.z + 0.22 * n.z + up.z * 0.26)], -t, t, bevel=0.0)
    # кисть-пламя: крупные лепестки веером вверх, тёмные внутри, светлые кончики
    base = Vector(TAIL[-1])
    # один большой язык, остальные меньше; все сносит назад, рожки вверх-назад
    back = (0, 0.35, 1)
    for p, d, ln, w, key, to, bend in (((0, 0.0, 0.05), (0, 0.72, 0.7), 1.08, 0.56, "pink", (0, -0.1, 1), (-6, 44)),
                                       ((0, -0.1, 0.0), (0, -0.42, 0.9), 0.6, 0.44, "pinkD", (0, 0.6, 1), (10, 50)),
                                       ((0, 0.08, -0.1), (0, 1.0, -0.12), 0.8, 0.45, "pinkD", (0, 0.2, 1), (-4, 50)),
                                       ((-0.18, 0.0, -0.02), (-0.4, 0.5, 0.75), 0.58, 0.38, "pinkD", back, (-6, 36)),
                                       ((0.18, 0.05, -0.04), (0.42, 0.85, 0.35), 0.66, 0.38, "pink", back, (-6, 46))):
        lock(a, base + Vector(p), d, ln, w, base=key, to=to, bend=bend, horn=(0.37, 0.1))


# ── сборка, проверка, кадры ───────────────────────────────────────────────────────────────────────────────────
G = Matrix.Diagonal((1.0, 0.86, 1.0, 1.0))  # всё короче по длине: коренастый мультяшный корпус, как на образе


# ── для запекания (d107_boss_export.py): точки вращения частей в координатах модели до G, родитель, роль, предел ───
META = {"id": "Z3BlossomKirin", "en": "Blossom Kirin", "ru": "Цветущий кирин"}
RIG = {"Body": ((0.0, 0.2, 2.1), "Root", "body", "spine"), "Neck": ((0.0, -1.3, 2.55), "Body", "head", "neck"),
       "Head": ((0.0, -1.7, 3.6), "Neck", "head", "neck"), "Tail": ((0.0, 1.65, 2.25), "Body", "tail", "tail")}
BEND = {}  # куда смотрит сустав ноги: локоть — назад, колено — вперёд
for _t, _s in SIDES:
    RIG["UpperF" + _t] = ((_s * 0.7, -0.85, 2.0), "Body", "leg", "hip")
    RIG["LowerF" + _t] = ((_s * 0.7, -0.95, 1.36), "UpperF" + _t, "leg", "knee")
    RIG["ThighB" + _t] = ((_s * 0.7, 1.25, 2.1), "Body", "leg", "hip")
    RIG["ShinB" + _t] = ((_s * 0.7, 1.32, 1.6), "ThighB" + _t, "leg", "knee")
    BEND["LowerF" + _t], BEND["ShinB" + _t] = "back", "forward"
EYES = [(_s * 0.41, -2.45, 4.06) for _, _s in SIDES]  # до HEAD_OFF и G
GLOW = ("glow", "glowD", "glowL")  # рог и камень воротника
SHARP = ("scale", "scaleD", "scaleE")  # без контуров, но в развёртке — в полном масштабе
FACE = ("eye", "iris", "irisD", "pupil", "glint", "tooth")  # у золотого Легендарного — своего цвета (D100)


def build():
    a = S.Art("Z3BlossomKirin", ring_z0=1.5)
    colors(a)
    global HEAD_OFF
    if POSE == "ref":  # голова чуть повёрнута к зрителю, как на образе
        HEAD_OFF = tilt((0.0, -1.7, 3.6), "Z", 14) @ HEAD_OFF
    a.transform = G
    body(a)
    neck(a)
    head(a)
    mane(a)
    a.transform = G
    legs(a)
    tail(a)
    return a


def views(prev, obj, out):
    """Модель поворачивается, камера спереди: свет и фон одинаковы во всех ракурсах (как render_item)."""
    lo, hi = S.bounds(obj)
    c = (lo + hi) / 2
    size = max(hi - lo)
    d = 2.2 * size
    for name, ang, elev in (("obraz", -54, 0.2), ("q34", -38, 0.32), ("side", -90, 0.12), ("front", 0, 0.2), ("back", 180, 0.25),
                            ("back34", 145, 0.3)):
        obj.rotation_euler = (0, 0, math.radians(ang))
        prev.shot(os.path.join(out, f"{name}.png"), (0, -d, c.z + elev * size), (0, 0, c.z), 60, (1000, 1000))
    obj.rotation_euler = (0, 0, math.radians(-90))
    prev.shot(os.path.join(out, "top.png"), (0, -0.01, c.z + d), (0, 0, c.z), 60, (1000, 1000))
    obj.rotation_euler = (0, 0, 0)
    hc = Vector((0.0, -2.5, 4.1))
    prev.shot(os.path.join(out, "face_front.png"), hc + Vector((0, -4.9, 0.3)), hc, 60, (1000, 900))
    obj.rotation_euler = (0, 0, math.radians(-30))
    hc = Vector((-1.25, -2.165, 4.1))
    prev.shot(os.path.join(out, "face_q34.png"), hc + Vector((0, -4.9, 0.4)), hc, 60, (1000, 900))
    obj.rotation_euler = (0, 0, 0)


GAP = 0.012  # касание деталей: щель больше этого уже видна на силуэте


def loose_parts(a):
    """Правило «тело целое» (как d107_gaps.py, но по деталям Art): детали, не связанные касаниями с телом."""
    from mathutils.bvhtree import BVHTree
    info = []
    for bm, key, solid, grp in a.parts:
        bm.normal_update()
        vs = [v.co.copy() for v in bm.verts]
        planes = [(f.normal.copy(), f.calc_center_median()) for f in bm.faces] if solid is not None else None
        info.append((BVHTree.FromBMesh(bm), vs, [min(v[i] for v in vs) - GAP for i in range(3)],
                     [max(v[i] for v in vs) + GAP for i in range(3)], planes, key, grp))

    def near(p, q):
        for v in p[1]:
            if q[4] and all(n.dot(v - c) <= GAP for n, c in q[4]):
                return True
            hit = q[0].find_nearest(v, GAP)
            if hit[0] is not None:
                return True
        return False

    par = list(range(len(info)))

    def root(i):
        while par[i] != i:
            i = par[i]
        return i

    for i, p in enumerate(info):
        for j in range(i):
            q = info[j]
            if root(i) == root(j) or any(p[2][k] > q[3][k] or q[2][k] > p[3][k] for k in range(3)):
                continue
            if p[0].overlap(q[0]) or near(p, q) or near(q, p):
                par[root(i)] = root(j)
    body = root(0)
    return [(i, p[5], p[6], tuple(round(sum(v[k] for v in p[1]) / len(p[1]), 2) for k in range(3)))
            for i, p in enumerate(info) if root(i) != body]


def cull(obj, a, step=0.035, kmax=60):
    """Убирает грани, которых не видно ни с одной стороны: закрыты деталями своей же подвижной части (в любой позе
    скелета они закрыты тоже). Вид модели не меняется, треугольники идут на чешую."""
    from mathutils.bvhtree import BVHTree
    me = obj.data
    bm = bmesh.new()  # по треугольникам: у большой грани часто закрыта только часть
    bm.from_mesh(me)
    tag = bm.faces.layers.int.new("group")
    names = sorted(set(a.face_groups))
    bm.faces.ensure_lookup_table()
    for i, f in enumerate(bm.faces):
        f[tag] = names.index(a.face_groups[i])
    bmesh.ops.triangulate(bm, faces=bm.faces)
    a.face_groups = [names[f[tag]] for f in bm.faces]
    bm.faces.layers.int.remove(tag)
    bm.to_mesh(me)
    bm.free()
    me.calc_loop_triangles()
    vs = [v.co.copy() for v in me.vertices]
    tree = {}
    for g in set(a.face_groups):
        tree[g] = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in me.polygons if a.face_groups[p.index] == g])
    def sphere(n):
        res = [Vector((math.cos(k * math.pi / 8), math.sin(k * math.pi / 8), e)).normalized() for k in range(16)
               for e in (0.0, 0.12, 0.35)]
        for i in range(n):
            z = 1 - 2 * (i + 0.5) / n
            r = math.sqrt(1 - z * z)
            res.append(Vector((r * math.cos(i * 2.399963), r * math.sin(i * 2.399963), z)))
        return res

    few, many = sphere(60), sphere(700)  # сначала грубо, спорные — густо: узкие щели тоже считаются видимыми
    tris = {}
    for t in me.loop_triangles:
        tris.setdefault(t.polygon_index, []).append([vs[i] for i in t.vertices])
    grid = {k: [(i / k, j / k, (k - i - j) / k) for i in range(k + 1) for j in range(k + 1 - i)] for k in range(6, kmax + 1)}
    dead = set()
    for p in me.polygons:
        g, nrm = tree[a.face_groups[p.index]], p.normal
        q = tris[p.index][0]
        c = (q[0] + q[1] + q[2]) / 3
        # точки не реже step: у больших граней бывает виден только уголок
        k = min(kmax, max(6, math.ceil(max((q[0] - q[1]).length, (q[1] - q[2]).length, (q[2] - q[0]).length) / step)))
        pts = [(q[0] * u + q[1] * v + q[2] * w).lerp(c, 0.02) + nrm * 0.0015 for u, v, w in grid[k]]
        if not any(g.ray_cast(o, d, 40)[0] is None for dirs in (few, many) for d in dirs if nrm.dot(d) > 0.01
                   for o in pts):
            dead.add(p.index)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context="FACES")
    bm.to_mesh(me)
    bm.free()
    a.face_groups = [g for i, g in enumerate(a.face_groups) if i not in dead]
    me.calc_loop_triangles()
    a.stats["tris"] = len(me.loop_triangles)
    print(f"KIRIN_CULL граней {len(dead)}, осталось {a.stats['tris']} тр.")


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Kirin")
    bpy.context.scene.collection.children.link(col)
    a = build()
    for i, (bm, key, solid, grp) in enumerate(a.parts):  # проверка нормалей выпуклых деталей (до сборки)
        if solid is None:
            continue
        for f in bm.faces:
            c = f.calc_center_median()
            if max(f.normal.dot(v.co - c) for v in bm.verts) > 1e-4:
                print("KIRIN_FLIPPED", i, key, grp, tuple(round(v, 2) for v in c))
                break
    loose = loose_parts(a)
    print("KIRIN_GAPS_OK" if not loose else f"KIRIN_GAPS_BAD {len(loose)}")
    for row in loose[:20]:
        print("KIRIN_LOOSE", *row)
    obj = a.build(col)
    if not os.environ.get("KIRIN_NOCULL"):
        cull(obj, a)
    st = a.stats
    cop = st["coplanar"] if isinstance(st["coplanar"], int) else len(st["coplanar"])
    print(f"KIRIN_BOSS tris {st['tris']} parts {st['parts']} hidden {st['hidden_faces']} flipped {st['flipped']} "
          f"coplanar {cop} budget {'OK' if st['tris'] <= BUDGET else 'OVER'}")
    if not isinstance(st["coplanar"], int):
        import re
        for line in st["coplanar"][:40]:
            m = re.search(r"детали (\d+)/(\d+)", line)
            ka, kb = a.parts[int(m.group(1))][1], a.parts[int(m.group(2))][1]
            print("KIRIN_COPLANAR", ka, kb, line[:40])
    if os.environ.get("KIRIN_TRIS"):  # разбивка треугольников по цветам и частям — где экономить
        from collections import Counter
        keys = list(a.colors)
        by_key, by_grp = Counter(), Counter()
        for t in obj.data.loop_triangles:
            by_key[keys[obj.data.polygons[t.polygon_index].material_index]] += 1
            by_grp[a.face_groups[t.polygon_index]] += 1
        print("KIRIN_TRIS_KEYS", sorted(by_key.items(), key=lambda kv: -kv[1]))
        print("KIRIN_TRIS_GROUPS", sorted(by_grp.items(), key=lambda kv: -kv[1]))
    lo, hi = S.bounds(obj)
    print(f"KIRIN_BOSS size {tuple(round(v, 2) for v in (hi - lo))}")
    if os.environ.get("KIRIN_CHECK"):  # только проверки, без кадров (секунды)
        return
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58  # карта — в цветах листа; темнее только кадр (÷1,5), не палитра
    if os.environ.get("KIRIN_SIL"):  # чек-лист D99: силуэты чёрной заливкой на белом
        black = bpy.data.materials.new("Sil")
        black.use_nodes = True
        nt = black.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0, 0, 0, 1)
        nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = black
        bpy.data.objects["Floor"].hide_render = True
        bg = next(nd for nd in bpy.context.scene.world.node_tree.nodes if nd.type == "BACKGROUND")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (1, 1, 1, 1), 1.0
        lo, hi = S.bounds(obj)
        c, size = (lo + hi) / 2, max(hi - lo)
        for name, ang in (("sil_front", 0), ("sil_side", -90), ("sil_back", 180)):
            obj.rotation_euler = (0, 0, math.radians(ang))
            prev.shot(os.path.join(OUT, f"{name}.png"), (0, -2.2 * size, c.z), (0, 0, c.z), 60, (700, 700))
        return
    views(prev, obj, OUT)
    with open(os.path.join(OUT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump({"tris": st["tris"], "parts": st["parts"], "mood": MOOD, "pose": POSE}, f)


if __name__ == "__main__":  # d107_boss_export.py берёт build() и cull() без кадров
    main()
