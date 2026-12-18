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
    a.paint("jade", "2B8466", rings=True)  # нефрит — тело, шея, голова, ноги
    a.paint("jadeL", "47A683", rings=True)  # светлее: верх морды, чешуя
    a.paint("jadeS", "237058", rings=True)  # тень: горло, внутренние стороны
    a.paint("emer", "1A5148", rings=True)  # тёмный изумруд: плиты хребта, щитки
    a.paint("cream", "EAD7A4", rings=True)  # пластины горла и брюха, нижняя челюсть
    a.paint("pink", "DD5C80", rings=True)  # грива, гребень, кисть хвоста
    a.paint("gold", "F0B52C", rings=True)  # корона, воротник, браслеты
    for key, code in (("mint", "8CC5A2"), ("creamS", "CBB57F"), ("emerL", "24675A"), ("pinkL", "F0808F"),
                      ("pinkD", "B23A62"), ("peach", "F6B08E"), ("goldL", "FFD866"), ("rim", "A06A10"),
                      ("teal", "1D6E6C"), ("magenta", "C9306F"), ("ruby", "D23A86"), ("rubyL", "F58ABD"),
                      ("glow", "6FF5E6"), ("glowL", "C6FFF7"), ("flame", "F27D98"), ("flameL", "FFB4BE"),
                      ("hoof", "2E2C33"), ("hoofL", "4A4752"), ("line", "163F37"), ("brow", "17463D"),
                      ("eye", "FFF8EC"), ("iris", "E09A2C"), ("irisD", "A9641A"), ("pupil", "2A1A12"),
                      ("glint", "FFFFFF"), ("lid", "2A7464"), ("tooth", "FFF8EA"), ("mouth", "123A31"),
                      ("earin", "F2A2B6"), ("petal", "FBC4CE"), ("petalC", "F0B52C")):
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


SCALE_R = 0.17  # полудиагональ чешуйки: крупная, как на образе


def scale(a, s, x, y, z, r=SCALE_R, key="jadeL"):
    """Чешуйка: плоская ромбовая пирамидка с ребром по центру на боковой плоскости x (4 треугольника) — грани
    по-разному ловят свет, ромбы встык рядами со сдвигом дают ритм чешуи."""
    x0, x1 = s * (x - (0.01 if key == "jadeL" else 0.016)), s * (x + 0.085)
    q = r / math.sqrt(2)  # полусторона ромба
    a.frustum(key, (z - q, z + q, y - q, y + q), (z, z, y, y), x0, x1, axis="x", bevel=0.0,
              matrix=tilt((0, y, z), "X", 45))


def flank(a, s, prof, x, pad=None, y_rng=(-9, 9), m=0.08):
    """Чешуя встык рядами со сдвигом по боковой плоскости x внутри профиля prof (кроме щитка)."""
    for row in range(-1, 9):
        z = 2.5 - SCALE_R * row
        for k in range(-6, 8):
            y = k * 2 * SCALE_R + (SCALE_R if row % 2 else 0.0)
            if not (y_rng[0] <= y <= y_rng[1]) or not inside(prof, y, z, m):
                continue
            if pad and pad[0] - 0.08 < y < pad[1] + 0.08 and pad[2] - 0.08 < z < pad[3] + 0.08:
                continue
            scale(a, s, x, y, z, key="jade" if row % 3 == 2 else "jadeL")


def body(a):
    a.group = "Body"
    # ядро: грудь, талия, круп профилями сбоку; плечо и бедро — отдельные выпуклые массы (ноги), как у Сфинкса
    side(a, "jade", CHEST, -0.92, 0.92)
    side(a, "jade", WAIST, -X_WAIST, X_WAIST)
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
        flank(a, s, WAIST, X_WAIST, y_rng=(-0.5, 0.95), m=0.1)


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
    for s in (1, -1):  # чешуя по бокам шеи
        for y, z in ((-1.3, 2.75), (-1.47, 2.92), (-1.13, 2.92), (-1.64, 2.75), (-1.3, 3.09)):
            if inside(NECK_LO, y, z, 0.06):
                scale(a, s, 0.67, y, z)
        for y, z in ((-1.8, 3.2), (-1.63, 3.37), (-1.46, 3.2), (-1.8, 3.54), (-1.46, 3.54)):
            if inside(NECK_HI, y, z, 0.06):
                scale(a, s, 0.57, y, z)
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
    oct_y(a, "jade", -0.72, 0.72, 3.3, 4.6, 0.2, HY, -1.3)  # череп
    oct_y(a, "jadeS", -0.56, 0.56, 3.12, 3.5, 0.12, -2.1, -1.4)  # низ черепа к шее
    # верхняя челюсть — длинная морда профилем сбоку: тупой конец, бугор ноздрей
    # морда сужается к носу ступенью: у глаз широкая, к ноздрям уже (как на образе)
    side(a, "jade", [(-2.3, 3.28), (-2.8, 3.28), (-2.8, 3.8), (-2.3, 3.9)], -0.5, 0.5)
    side(a, "jade", [(-2.72, 3.3), (-3.2, 3.3), (-3.2, 3.66), (-2.72, 3.78)], -0.38, 0.38)  # перехват морды
    # раструб носа: шире перехвата, тупой срез; вся морда ниже глаз, как на образе
    side(a, "jade", [(-3.12, 3.27), (-3.52, 3.27), (-3.6, 3.38), (-3.56, 3.62), (-3.36, 3.74), (-3.12, 3.7)],
         -0.46, 0.46)
    side(a, "jadeL", [(-2.35, 3.86), (-3.1, 3.64), (-3.12, 3.74), (-2.38, 4.2)], -0.18, 0.18)  # спинка носа
    for s in (1, -1):
        a.box("jadeL", *sx(s, 0.1, 0.42), -3.58, -3.2, 3.58, 3.8)  # бугры ноздрей на раструбе
        a.box("line", *sx(s, 0.16, 0.34), -3.595, -3.57, 3.66, 3.74, bevel=0.0,
              matrix=tilt((s * 0.25, -3.58, 3.7), "Y", -s * 16))  # ноздря — косая щель
    # нижняя челюсть — уже и короче, верхняя нависает; кремовая
    side(a, "cream", [(-2.0, 3.0), (-2.78, 3.01), (-2.78, 3.3), (-2.0, 3.3)], -0.44, 0.44)
    side(a, "cream", [(-2.7, 3.02), (-3.3, 3.04), (-3.42, 3.16), (-3.38, 3.285), (-2.7, 3.295)], -0.34, 0.34)
    # кремовая щека: челюсть поднимается к скуле и охватывает низ черепа (граница — линия ухмылки)
    side(a, "cream", [(-2.47, 3.05), (-2.47, 3.44), (-1.72, 3.6), (-1.55, 3.34), (-1.8, 3.05)], -0.735, 0.735)
    # рот: тёмная линия по краю, уголок к щеке (у доброго левый задран — ухмылка); клыки вниз
    for s in (1, -1):
        up = 0.0 if STERN else (0.26 if s > 0 else 0.16)  # ухмылка: уголок к щеке вверх, слева выше
        bar(a, "mouth", (s * 0.465, -3.5, 3.29), (s * 0.465, -3.1, 3.29), 0.03, 0.04, bevel=0.0)
        bar(a, "mouth", (s * 0.39, -3.16, 3.3), (s * 0.39, -2.76, 3.3), 0.03, 0.04, bevel=0.0)
        bar(a, "mouth", (s * 0.51, -2.84, 3.3), (s * 0.51, -2.46, 3.36), 0.035, 0.05, bevel=0.0)
        # уголок ухмылки по передней плоскости щеки: наружу и вверх — виден и в анфас, и в 3/4
        bar(a, "mouth", (s * 0.48, HY - 0.06, 3.36), (s * 0.7, HY - 0.06, 3.44 + up * 0.8), 0.05, 0.04, bevel=0.0)
        # клык с края верхней губы вниз поверх нижней челюсти, как на образе
        a.frustum("tooth", (s * 0.38 - 0.08, s * 0.38 + 0.08, -3.3, -3.14), (s * 0.38, s * 0.38, -3.22, -3.22),
                  3.31, 3.0, bevel=0.0)
    # бородка: три пряди ступенями, средняя длиннее
    a.box("mint", -0.3, 0.3, -2.76, -2.44, 2.92, 3.06, bevel=0.0)  # основание бородки под подбородком
    for x, z1, key in ((-0.22, 2.6, "mint"), (0.0, 2.42, "creamS"), (0.22, 2.6, "mint")):
        a.box(key, x - 0.075, x + 0.075, -2.72, -2.48, z1 + 0.16, 2.94, bevel=0.0)
        a.box(key, x - 0.05, x + 0.05, -2.7, -2.52, z1, z1 + 0.18, bevel=0.0)
    # плавники-бакенбарды: плоские зубчатые лезвия назад-наружу, сверху вниз короче
    for s in (1, -1):
        for i, (z, ln, key, dz) in enumerate(((4.0, 0.58, "mint", 26), (3.8, 0.74, "cream", 10),
                                             (3.6, 0.7, "mint", -8), (3.42, 0.52, "cream", -26))):
            m = tilt((s * 0.7, -2.15, z), "Z", -s * 32) @ tilt((s * 0.7, -2.15, z), "X", dz)
            side(a, key, [(-2.15, z - 0.15), (-2.15 + ln, z + 0.02), (-2.15 + ln * 0.62, z + 0.19), (-2.15, z + 0.16)],
                 *sx(s, 0.64 + 0.012 * i, 0.73 + 0.012 * i), bevel=0.0, matrix=m)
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


def eye_shape(s, x0, x1, z0, z1, d=0.0):
    """Миндаль глаза (x, z): верх ровный под веко, нижние углы срезаны, к переносице глубже; d — обводка шире."""
    xi, xo = (x0, x1) if s > 0 else (x1, x0)  # к переносице / наружу
    k = 1 if s > 0 else -1
    pts = [(xi - k * d, z1 + d), (xi - k * d, z0 + 0.14), (xi + k * 0.12, z0 - d), (xo - k * 0.1, z0 - d),
           (xo + k * d, z0 + 0.1), (xo + k * d, z1 + d)]
    return pts if s > 0 else pts[::-1]


def eyes(a):
    """Глаз боссов: тёмная обводка-миндаль, белок, круглая янтарная радужка с тёмным низом, зрачок, крупный блик,
    тяжёлое веко с прищуром, толстая бровь клином к переносице на выступе надбровья."""
    lid = 0.36 if STERN else 0.29
    for s in (1, -1):
        c = (s * 0.42, HY, 4.15)
        m = tilt(c, "Y", s * 10)
        x0, x1 = sx(s, 0.17, 0.7)
        z0, z1 = 3.88, 4.42
        a.prism("line", eye_shape(s, x0, x1, z0, z1, 0.035), HY - 0.02, HY + 0.02, axis="y", bevel=0.0, matrix=m)
        a.prism("eye", eye_shape(s, x0, x1, z0, z1), HY - 0.035, HY - 0.01, axis="y", bevel=0.0, matrix=m)
        ic, zc = s * 0.41, (z0 + z1) / 2 - 0.03
        a.prism("iris", S.octagon(ic - 0.17, ic + 0.17, zc - 0.2, zc + 0.2, 0.075), HY - 0.05, HY - 0.03, axis="y",
                bevel=0.0, matrix=m)
        a.prism("irisD", S.octagon(ic - 0.12, ic + 0.12, zc - 0.17, zc - 0.05, 0.04), HY - 0.056, HY - 0.045,
                axis="y", bevel=0.0, matrix=m)
        a.prism("pupil", S.octagon(ic - 0.085, ic + 0.085, zc - 0.11, zc + 0.11, 0.04), HY - 0.066, HY - 0.05,
                axis="y", bevel=0.0, matrix=m)
        a.box("glint", ic + s * 0.02, ic + s * 0.11, HY - 0.076, HY - 0.06, zc + 0.03, zc + 0.12, bevel=0.0, matrix=m)
        a.box("glint", ic - s * 0.1, ic - s * 0.06, HY - 0.076, HY - 0.06, zc - 0.12, zc - 0.08, bevel=0.0, matrix=m)
        zl = z1 - (z1 - z0) * lid
        ml = m @ tilt((s * 0.42, HY, zl), "Y", -s * 12)  # веко вниз к переносице — самодовольный прищур
        a.box("lid", x0 - 0.06, x1 + 0.06, HY - 0.09, HY - 0.01, zl, z1 + 0.12, bevel=0.0, matrix=ml)
        a.box("line", x0 - 0.06, x1 + 0.06, HY - 0.1, HY - 0.085, zl - 0.035, zl + 0.01, bevel=0.0, matrix=ml)
        a.box("jadeL", *sx(s, 0.42, 0.74), HY - 0.07, HY + 0.3, 3.68, 3.84, bevel=0.0)  # скула под глазом
        tb = 20 if STERN else 13
        lift = 0.0 if STERN else (0.05 if s > 0 else 0.0)
        mb = tilt((s * 0.42, HY, 4.5 + lift), "Y", -s * tb)
        a.box("brow", *sx(s, 0.1, 0.76), HY - 0.17, HY + 0.05, 4.46 + lift, 4.61 + lift, matrix=mb)
    a.box("jade", -0.72, 0.72, HY - 0.07, HY + 0.2, 4.38, 4.56)  # надбровье: брови лежат на выступе черепа


def crown(a):
    """Золотая корона: обруч с меандром, пять зубцов, малиновый шестигранный камень спереди."""
    a.frame("gold", S.octagon(-0.78, 0.78, HY - 0.06, -1.2, 0.24), 0.14, 4.56, 4.78, axis="z")
    for x in (-0.5, -0.2, 0.2, 0.5):  # меандр — ступенчатые крючки спереди
        a.box("rim", x - 0.08, x + 0.08, HY - 0.075, HY - 0.055, 4.61, 4.65, bevel=0.0)
        a.box("rim", x + 0.04, x + 0.08, HY - 0.075, HY - 0.055, 4.65, 4.73, bevel=0.0)
    for s in (1, -1):  # завиток: стойка вверх-наружу и крюк внутрь
        m = tilt((s * 0.6, HY + 0.05, 4.74), "Y", s * 22)
        a.box("gold", *sx(s, 0.52, 0.68), HY - 0.02, HY + 0.12, 4.72, 5.08, bevel=0.0, matrix=m)
        a.box("gold", *sx(s, 0.4, 0.66), HY - 0.025, HY + 0.115, 5.0, 5.12, bevel=0.0, matrix=m)
        a.box("rim", *sx(s, 0.4, 0.46), HY - 0.03, HY + 0.11, 4.9, 5.02, bevel=0.0, matrix=m)
    a.prism("gold", [(-0.22, 4.84), (-0.2, 4.6), (0.0, 4.4), (0.2, 4.6), (0.22, 4.84)], HY - 0.12, HY + 0.035,
            axis="y")  # мыс короны к переносице, в нём рубин
    a.prism("ruby", hexa(0.0, 4.65, 0.11), HY - 0.15, HY - 0.11, axis="y", bevel=0.0)
    a.prism("rubyL", hexa(-0.03, 4.68, 0.035), HY - 0.16, HY - 0.145, axis="y", bevel=0.0)


def horn(a):
    """Рог-кристалл с изломом: толстое основание вперёд-вверх, затем ствол вверх, тупой скошенный конец."""
    p0, p1, p2 = (0, -2.08, 4.66), (0, -2.34, 5.22), (0, -2.36, 5.95)
    taper(a, "glow", p0, p1, 0.5, 0.36, bevel=0.0)
    taper(a, "glow", (0, -2.33, 5.14), p2, 0.35, 0.17, bevel=0.0)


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


def lock(a, p0, d, ln, w, base="pink", flower=False):
    """Язык пламени сакуры (как на образе): толстый брус по лучу, светлее к концу, персиковый рожок загнут вверх."""
    d, up = Vector(d).normalized(), Vector((0, 0, 1))
    p0 = Vector(p0)
    p1 = p0 + d * ln
    m = flat(a, base, p0, p1, w, w * 0.9, w * 1.12, w)
    d2 = (d + up * 0.3).normalized()
    p2 = p1 + d2 * ln * 0.42
    flat(a, "pinkL", p1 - d * 0.1, p2, w * 0.84, w * 0.7, w * 0.94, w * 0.72)
    d3 = (d + up * 1.15).normalized()
    flat(a, "peach", p2 - d2 * 0.13, p2 + d3 * ln * 0.48, w * 0.66, w * 0.3, w * 0.7, w * 0.3)
    if flower:  # цветок сакуры лежит на наружной грани бруса (поворот вместе с ним)
        sgn = 1 if p0.x >= 0 else -1
        for k, deg in enumerate((0, 60, -60)):  # лепестки разной толщины — без совпадающих граней
            c = Vector((sgn * w * 0.475, 0, ln * 0.55))
            a.box("petal", c.x - 0.04 - 0.006 * k, c.x + 0.04 + 0.006 * k, -0.17, 0.17, c.z - 0.055, c.z + 0.055,
                  bevel=0.0, matrix=m @ tilt(c, "X", deg))
        a.box("petalC", c.x - 0.07, c.x + 0.07, -0.045, 0.045, c.z - 0.045, c.z + 0.045, bevel=0.0, matrix=m)


def mane(a):
    """Грива веером: лучи из центра за черепом от макушки до загривка — сбоку полукруг, языки раздельные."""
    a.group = "Head"
    a.transform = G @ HEAD_OFF
    cy, cz = -1.45, 4.12
    side(a, "pinkD", [(-1.7, 3.5), (-1.7, 4.82), (-1.3, 4.86), (-0.95, 4.6), (-0.78, 4.15), (-0.95, 3.6)], -0.6, 0.6)
    rows = [(0.0, 38, 0.8, 0.46, 0.0, "pink", False), (0.0, 72, 0.86, 0.45, 0.0, "pinkD", False),
            (0.0, 104, 0.8, 0.44, 0.0, "pink", False)]
    for s in (1, -1):
        rows += [(s * 0.4, 26, 0.74, 0.44, s * 0.42, "pink", False), (s * 0.5, 54, 0.84, 0.47, s * 0.72, "pinkD", False),
                 (s * 0.52, 82, 0.88, 0.5, s * 0.85, "pink", True), (s * 0.48, 110, 0.82, 0.46, s * 0.8, "pinkD", True),
                 (s * 0.46, 138, 0.62, 0.4, s * 0.7, "pink", False)]
    for x, deg, ln, w, xd, key, fl in rows:
        r = math.radians(deg)
        dy, dz = math.sin(r), math.cos(r)
        lock(a, (x, cy + 0.36 * dy, cz + 0.42 * dz), (xd, dy, dz), ln, w, base=key, flower=fl)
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
    a.box("jade", *sx(s, x - 0.2, x + 0.2), y - 0.2, y + 0.2, 0.2, z_cuff + 0.02)  # бабка
    for dx, dy in ((-0.18, -0.23), (0.0, -0.24), (0.18, -0.23), (-0.23, 0.0), (0.23, 0.0)):  # бахрома
        cx, cy = s * (x + dx), y + dy
        a.frustum("jadeL", (cx - 0.07, cx + 0.07, cy - 0.05, cy + 0.05), (cx, cx, cy, cy), z_cuff + 0.01,
                  z_cuff - 0.18, bevel=0.0)
    for k in (-1, 1):  # раздвоенное копыто: книзу шире, как на образе
        b, t = sx(s, x + k * 0.015, x + k * 0.31), sx(s, x + k * 0.015, x + k * 0.22)
        a.frustum("hoof", (*b, y - 0.38, y + 0.25), (*t, y - 0.23, y + 0.22), 0.0, 0.27, bevel=0.0)
    # пламя у копыта: два языка с внешней стороны назад — видны в 3/4, как на образе
    z = z_cuff
    side(a, "flame", [(y + 0.08, z - 0.2), (y + 0.4, z - 0.24), (y + 0.64, z + 0.08), (y + 0.4, z + 0.34), (y + 0.1, z + 0.18)],
         *sx(s, x + 0.15, x + 0.39), bevel=0.0)
    side(a, "flameL", [(y + 0.3, z), (y + 0.6, z + 0.02), (y + 0.86, z + 0.56), (y + 0.36, z + 0.3)],
         *sx(s, x + 0.19, x + 0.35), bevel=0.0)
    side(a, "flameL", [(y + 0.4, z - 0.16), (y + 0.62, z - 0.14), (y + 0.92, z + 0.2), (y + 0.56, z + 0.1)],
         *sx(s, x + 0.2, x + 0.33), bevel=0.0)  # нижний язычок


def legs(a):
    for t, s in SIDES:
        x = 0.7
        raised = POSE == "ref" and t == "R"  # ближняя к камере 3/4, как на образе
        a.group = "UpperF" + t
        a.transform = G
        mass(a, s, SHOULDER, 0.45, X_SHOULDER)
        pad(a, s, X_SHOULDER + MASS_CAP, *PAD_SH)
        flank(a, s, SHOULDER, X_SHOULDER + MASS_CAP, PAD_SH, m=0.13)
        a.group = "LowerF" + t
        # жест образа: предплечье вперёд-вверх (колено выносится вперёд), бабка с копытом свисает назад
        elbow, knee = Vector((s * x, -0.95, 1.36)), Vector((s * x, -0.95, 0.74))
        fore = tilt(elbow, "X", -62)
        a.transform = G @ fore if raised else G
        a.frustum("jade", (*sx(s, x - 0.35, x + 0.33), -1.29, -0.6), (*sx(s, x - 0.23, x + 0.23), -1.18, -0.72), 1.5, 0.66)
        side(a, "jadeL", [(-1.27, 1.0), (-1.3, 0.84), (-1.22, 0.74), (-1.1, 0.8), (-1.1, 1.0)],
             *sx(s, x - 0.17, x + 0.17), bevel=0.0)  # колено
        side(a, "flame", [(-0.75, 1.1), (-0.44, 1.2), (-0.24, 1.54), (-0.6, 1.4)], *sx(s, x - 0.08, x + 0.08),
             bevel=0.0)  # пламя за локтем
        side(a, "flameL", [(-0.42, 1.34), (-0.29, 1.42), (-0.16, 1.66), (-0.34, 1.56)], *sx(s, x - 0.06, x + 0.06),
             bevel=0.0)
        if raised:
            a.transform = G @ Matrix.Translation(fore @ knee - knee) @ tilt(knee, "X", 20)
        foot(a, s, x, -0.95, 0.5)
        a.transform = G
        a.group = "ThighB" + t
        mass(a, s, HAUNCH, 0.42, X_HAUNCH)
        pad(a, s, X_HAUNCH + MASS_CAP, *PAD_HA, n=2)
        flank(a, s, HAUNCH, X_HAUNCH + MASS_CAP, PAD_HA, m=0.13)
        a.group = "ShinB" + t  # голень назад к скакательному суставу, плюсна вниз
        taper(a, "jade", (s * x, 1.32, 1.6), (s * x, 1.68, 0.98), 0.64, 0.46, 0.68, 0.46)
        a.box("jadeS", *sx(s, x - 0.22, x + 0.22), 1.5, 1.88, 0.82, 1.14, matrix=tilt((0, 1.69, 0.98), "X", 12))  # сустав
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
    for d, ln, w in (((0, 0.25, 1), 0.78, 0.54), ((0, -0.75, 0.6), 0.56, 0.46), ((0, 1.0, 0.45), 0.66, 0.48),
                     ((0.8, 0.25, 0.6), 0.52, 0.42), ((-0.8, 0.25, 0.6), 0.52, 0.42)):
        lock(a, base, d, ln, w)


# ── сборка, проверка, кадры ───────────────────────────────────────────────────────────────────────────────────
G = Matrix.Diagonal((1.0, 0.86, 1.0, 1.0))  # всё короче по длине: коренастый мультяшный корпус, как на образе


def build():
    a = S.Art("Z3BlossomKirin", ring_z0=1.5)
    colors(a)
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


main()
