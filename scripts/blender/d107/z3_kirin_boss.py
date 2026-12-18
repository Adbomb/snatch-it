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
Переменные: KIRIN_MOOD = kind | stern (лицо); KIRIN_POSE = stand | ref (ref — левая передняя поднята, как на образе).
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
    a.paint("pink", "E8628C", rings=True)  # грива, гребень, кисть хвоста
    a.paint("gold", "F0B52C", rings=True)  # корона, воротник, браслеты
    for key, code in (("mint", "A9DDBF"), ("creamS", "CBB57F"), ("emerL", "24675A"), ("pinkL", "F590AE"),
                      ("pinkD", "B53D66"), ("peach", "FBC3A2"), ("goldL", "FFD866"), ("rim", "A06A10"),
                      ("teal", "1D6E6C"), ("magenta", "C9306F"), ("ruby", "D23A86"), ("rubyL", "F58ABD"),
                      ("glow", "6FF5E6"), ("glowL", "C6FFF7"), ("flame", "FF8DB0"), ("flameL", "FFD0DE"),
                      ("hoof", "2E2C33"), ("hoofL", "4A4752"), ("line", "163F37"), ("brow", "17463D"),
                      ("eye", "FFF8EC"), ("iris", "E09A2C"), ("irisD", "A9641A"), ("pupil", "2A1A12"),
                      ("glint", "FFFFFF"), ("lid", "2A7464"), ("tooth", "FFF8EA"), ("mouth", "123A31"),
                      ("earin", "F2A2B6"), ("petal", "FFE1EA"), ("petalC", "F0B52C")):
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
CHEST = [(-1.6, 1.42), (-1.7, 1.95), (-1.5, 2.48), (-1.2, 2.64), (-0.3, 2.66), (-0.3, 1.2), (-0.95, 1.0),
         (-1.38, 1.08)]
WAIST = [(-0.4, 1.2), (-0.4, 2.6), (0.5, 2.54), (0.5, 1.38)]
RUMP = [(0.4, 1.28), (0.4, 2.56), (0.78, 2.7), (1.28, 2.62), (1.5, 2.32), (1.5, 1.7), (1.2, 1.32)]
SHOULDER = [(-1.44, 1.1), (-1.46, 2.25), (-1.12, 2.52), (-0.58, 2.44), (-0.43, 1.6), (-0.64, 0.98), (-1.2, 0.92)]
HAUNCH = [(0.4, 1.3), (0.46, 2.44), (0.9, 2.62), (1.4, 2.46), (1.6, 1.95), (1.44, 1.06), (0.85, 0.96)]
X_WAIST, X_SHOULDER, X_HAUNCH = 0.86, 1.1, 1.08  # внешние плоскости ядра, плеча и бедра
PAD_SH = (-1.26, -0.62, 1.66, 2.34)  # щиток плеча (y0, y1, z0, z1)
PAD_HA = (0.66, 1.3, 1.62, 2.3)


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


def scale(a, s, x, y, z, r=0.12, key="jadeL"):
    """Чешуйка: плоская ромбовая пирамидка с ребром по центру на боковой плоскости x (4 треугольника) — грани
    по-разному ловят свет, ромбы встык рядами со сдвигом дают ритм чешуи."""
    x0, x1 = s * (x - 0.01), s * (x + 0.075)
    a.frustum(key, (z - r, z + r, y - r, y + r), (z, z, y, y), x0, x1, axis="x", bevel=0.0,
              matrix=tilt((0, y, z), "X", 45))


SCALE_ROWS = tuple(2.47 - 0.17 * i for i in range(8))  # ромбы встык: ряды через полдиагонали, столбцы через диагональ


def flank(a, s, prof, x, pad=None, y_rng=(-9, 9), m=0.08):
    """Чешуя рядами со сдвигом по боковой плоскости x внутри профиля prof (кроме щитка)."""
    for row, z in enumerate(SCALE_ROWS):
        for k in range(-6, 7):
            y = k * 0.34 + (0.17 if row % 2 else 0.0)
            if not (y_rng[0] <= y <= y_rng[1]) or not inside(prof, y, z, m):
                continue
            if pad and pad[0] - 0.12 < y < pad[1] + 0.12 and pad[2] - 0.12 < z < pad[3] + 0.12:
                continue
            scale(a, s, x, y, z, key="jade" if row % 3 == 2 else "jadeL")


def body(a):
    a.group = "Body"
    # ядро: грудь, талия, круп профилями сбоку; плечо и бедро — отдельные выпуклые массы (ноги), как у Сфинкса
    side(a, "jade", CHEST, -0.92, 0.92)
    side(a, "jade", WAIST, -X_WAIST, X_WAIST)
    side(a, "jade", RUMP, -0.9, 0.9)
    # кремовые пластины груди (ступенями сверху вниз) и брюха — накладки без фаски
    for i, (z0, z1, w, y) in enumerate(((2.15, 2.45, 0.475, -1.6), (1.85, 2.15, 0.54, -1.74), (1.55, 1.85, 0.52, -1.72),
                                        (1.25, 1.55, 0.44, -1.64))):  # грудь колесом: середина выпирает вперёд
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, y - 0.04, y + 0.2, z0 + 0.02, z1 - 0.02, bevel=0.0)
    # брюхо: пластины шире корпуса — кремовая полоса видна и сбоку; к паху поднимается (живот подтянут)
    for i, (y, z0, w) in enumerate(((-0.95, 0.96, 0.5), (-0.45, 1.04, 0.9), (0.05, 1.14, 0.9), (0.55, 1.26, 0.6))):
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, y - 0.23, y + 0.23, z0, z0 + 0.26, bevel=0.0)
    # хребет: тёмные плиты, розовый гребень пилой (выше к середине, наклон назад)
    for y0, y1, z in ((-1.2, -0.62, 2.62), (-0.62, -0.04, 2.6), (-0.04, 0.54, 2.56), (0.54, 1.1, 2.66),
                      (1.1, 1.5, 2.56)):
        a.box("emer", -0.5, 0.5, y0 + 0.02, y1 - 0.02, z - 0.04, z + 0.12, bevel=0.0)
    for i, (y, h) in enumerate(((-0.95, 0.3), (-0.5, 0.4), (-0.05, 0.44), (0.4, 0.4), (0.85, 0.34), (1.25, 0.26))):
        z, t = 2.7, (0.07 if i % 2 == 0 else 0.06)  # соседние зубцы разной толщины: нет совпадающих граней
        side(a, "pink", [(y - 0.22, z), (y + 0.2, z), (y + 0.24, z + h)], -t, t, bevel=0.0)
        side(a, "pinkL", [(y + 0.04, z + h * 0.5), (y + 0.21, z + h * 0.5), (y + 0.24, z + h)], -0.085, 0.085,
             bevel=0.0)
    for s in (1, -1):  # чешуя на талии между плечом и бедром
        flank(a, s, WAIST, X_WAIST, y_rng=(-0.36, 0.42))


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
    oct_x(a, "emer", z0, z1, y0, y1, 0.12, s * (x - 0.04), s * (x + 0.08))
    q = 0.062 if n == 3 else 0.08
    for r in range(n):
        for c in range(n):
            yc = y0 + (y1 - y0) * ((c + 0.5) / n * 0.8 + 0.1)
            zc = z1 - (z1 - z0) * ((r + 0.5) / n * 0.8 + 0.1)
            a.box("emer", *sx(s, x + 0.07, x + 0.13), yc - q, yc + q, zc - q, zc + q, bevel=0.0)


# ── шея и воротник ────────────────────────────────────────────────────────────────────────────────────────────
NECK_LO = [(-1.42, 2.1), (-1.8, 2.45), (-2.0, 2.8), (-1.55, 3.25), (-1.0, 2.95), (-0.82, 2.35)]
NECK_HI = [(-1.85, 2.6), (-2.32, 3.0), (-2.48, 3.36), (-2.12, 3.82), (-1.55, 3.64), (-1.35, 3.0)]
THROAT = ((-1.4, 2.08), (-1.64, 2.28), (-1.87, 2.5), (-2.09, 2.76), (-2.31, 3.02), (-2.46, 3.34))
HEAD_OFF = Matrix.Translation((0.0, -0.58, 0.0))  # голова вынесена вперёд на изогнутой шее, как на образе


def neck(a):
    a.group = "Neck"
    side(a, "jade", NECK_LO, -0.58, 0.58)
    side(a, "jade", NECK_HI, -0.48, 0.48)
    # кремовые пластины горла: сегменты по изгибу от подбородка до груди, к низу шире
    for i in range(len(THROAT) - 1):
        (y0, z0), (y1, z1) = THROAT[i], THROAT[i + 1]
        c = ((y0 + y1) / 2, (z0 + z1) / 2)
        phi = math.degrees(math.atan2(-(y1 - y0), z1 - z0))
        ln = math.hypot(y1 - y0, z1 - z0) / 2 + 0.015
        w = 0.46 - 0.035 * i
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, c[0] - 0.15, c[0] + 0.05, c[1] - ln, c[1] + ln,
              matrix=tilt((0, c[0], c[1]), "X", phi))
    for s in (1, -1):  # чешуя по бокам шеи
        for y, z in ((-1.1, 2.5), (-1.44, 2.5), (-1.27, 2.67), (-1.61, 2.67), (-1.1, 2.84), (-1.44, 2.84),
                     (-1.27, 3.01)):
            if inside(NECK_LO, y, z, 0.1):
                scale(a, s, 0.58, y, z)
        for y, z in ((-2.0, 3.12), (-1.83, 3.29), (-1.66, 3.46), (-2.0, 3.46), (-1.83, 3.63)):
            if inside(NECK_HI, y, z, 0.1):
                scale(a, s, 0.48, y, z)
    # воротник: золото с квадратными заклёпками, под ним бирюзовая лента с малиновым зигзагом
    # воротник лежит на основании шеи: перед опущен на грудь, зад на холке
    m = tilt((0, -1.25, 2.5), "X", 28)
    a.frame("gold", S.octagon(-0.8, 0.8, -2.05, -0.45, 0.26), 0.22, 2.5, 2.68, axis="z", bevel=0.0, matrix=m)
    a.frame("teal", S.octagon(-0.84, 0.84, -2.09, -0.41, 0.28), 0.17, 2.34, 2.5, axis="z", bevel=0.0, matrix=m)
    for x in (-0.44, -0.15, 0.15, 0.44):  # квадратные заклёпки на золоте
        a.box("goldL", x - 0.065, x + 0.065, -2.08, -2.03, 2.55, 2.63, bevel=0.0, matrix=m)
    for k in range(12):  # малиновый зигзаг ступеньками по бирюзовой ленте
        x0 = -0.72 + 0.12 * k
        z = 2.37 if k % 2 == 0 else 2.43
        a.box("magenta", x0, x0 + 0.12, -2.125, -2.085, z, z + 0.05, bevel=0.0, matrix=m)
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
    side(a, "jade", [(-2.3, 3.28), (-2.8, 3.28), (-2.8, 3.92), (-2.3, 3.98)], -0.5, 0.5)
    side(a, "jade", [(-2.72, 3.3), (-3.2, 3.3), (-3.2, 3.82), (-2.72, 3.9)], -0.38, 0.38)  # перехват морды
    # раструб носа: шире перехвата, тупой срез, губа нависает над нижней челюстью — драконий нос
    side(a, "jade", [(-3.12, 3.27), (-3.52, 3.27), (-3.6, 3.4), (-3.56, 3.78), (-3.36, 3.9), (-3.12, 3.86)],
         -0.46, 0.46)
    side(a, "jadeL", [(-2.35, 3.97), (-3.05, 3.86), (-3.1, 3.96), (-2.38, 4.3)], -0.17, 0.17)  # спинка носа
    for s in (1, -1):
        a.box("jadeL", *sx(s, 0.1, 0.42), -3.58, -3.18, 3.76, 3.98)  # бугры ноздрей на раструбе
        a.box("line", *sx(s, 0.16, 0.34), -3.595, -3.57, 3.84, 3.92, bevel=0.0,
              matrix=tilt((s * 0.25, -3.58, 3.88), "Y", -s * 16))  # ноздря — косая щель
        a.box("jadeL", *sx(s, 0.17, 0.36), -3.0, -2.4, 3.9, 3.96, bevel=0.0)  # светлый верх морды
        a.box("jadeS", *sx(s, 0.38, 0.47), -3.15, -2.8, 3.42, 3.7, bevel=0.0)  # щёчная ступень в перехвате
    # нижняя челюсть — уже и короче, верхняя нависает; кремовая
    side(a, "cream", [(-2.0, 3.0), (-2.78, 3.01), (-2.78, 3.3), (-2.0, 3.3)], -0.44, 0.44)
    side(a, "cream", [(-2.7, 3.02), (-3.3, 3.04), (-3.42, 3.16), (-3.38, 3.285), (-2.7, 3.295)], -0.34, 0.34)
    # рот: тёмная линия по краю, уголок к щеке (у доброго левый задран — ухмылка); клыки вниз
    for s in (1, -1):
        up = 0.0 if STERN else (0.26 if s > 0 else 0.16)  # ухмылка: уголок к щеке вверх, слева выше
        bar(a, "mouth", (s * 0.465, -3.5, 3.29), (s * 0.465, -3.1, 3.29), 0.03, 0.04, bevel=0.0)
        bar(a, "mouth", (s * 0.39, -3.16, 3.3), (s * 0.39, -2.76, 3.3), 0.03, 0.04, bevel=0.0)
        # ухмылка: от перехвата морды линия круто вверх к скуле перед плавниками (видна в 3/4, как на образе)
        bar(a, "mouth", (s * 0.51, -2.84, 3.3), (s * 0.51, -2.3, 3.34 + up * 1.4), 0.035, 0.05, bevel=0.0)
        bar(a, "mouth", (s * 0.445, -2.79, 3.3), (s * 0.45, -2.02, 3.3), 0.03, 0.04, bevel=0.0)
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
        for i, (z, ln, key, dz) in enumerate(((4.02, 0.72, "mint", 26), (3.8, 0.9, "cream", 10),
                                             (3.58, 0.86, "mint", -8), (3.38, 0.66, "cream", -26))):
            m = tilt((s * 0.7, -2.15, z), "Z", -s * 32) @ tilt((s * 0.7, -2.15, z), "X", dz)
            side(a, key, [(-2.15, z - 0.15), (-2.15 + ln, z + 0.02), (-2.15 + ln * 0.62, z + 0.19), (-2.15, z + 0.16)],
                 *sx(s, 0.64 + 0.012 * i, 0.73 + 0.012 * i), bevel=0.0, matrix=m)
    eyes(a)
    # уши: большие острые, наружу-вверх-назад, розовая чаша
    for s in (1, -1):
        m = tilt((s * 0.7, -1.75, 4.45), "Y", s * 64) @ tilt((s * 0.7, -1.75, 4.45), "X", 6)
        side(a, "jade", [(-2.14, 4.26), (-1.32, 4.26), (-1.68, 5.3)], *sx(s, 0.64, 0.78), matrix=m)
        side(a, "earin", [(-2.02, 4.36), (-1.44, 4.36), (-1.69, 5.08)], *sx(s, 0.61, 0.64), bevel=0.0, matrix=m)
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
    lid = 0.4 if STERN else 0.3
    for s in (1, -1):
        c = (s * 0.42, HY, 4.15)
        m = tilt(c, "Y", s * 10)
        x0, x1 = sx(s, 0.18, 0.68)
        z0, z1 = 3.94, 4.4
        a.prism("line", eye_shape(s, x0, x1, z0, z1, 0.035), HY - 0.02, HY + 0.02, axis="y", bevel=0.0, matrix=m)
        a.prism("eye", eye_shape(s, x0, x1, z0, z1), HY - 0.035, HY - 0.01, axis="y", bevel=0.0, matrix=m)
        ic, zc = s * 0.41, (z0 + z1) / 2 - 0.01
        a.prism("iris", S.octagon(ic - 0.15, ic + 0.15, zc - 0.19, zc + 0.19, 0.06), HY - 0.05, HY - 0.03, axis="y",
                bevel=0.0, matrix=m)
        a.prism("irisD", S.octagon(ic - 0.12, ic + 0.12, zc - 0.17, zc - 0.05, 0.04), HY - 0.056, HY - 0.045,
                axis="y", bevel=0.0, matrix=m)
        a.prism("pupil", S.octagon(ic - 0.07, ic + 0.07, zc - 0.11, zc + 0.11, 0.03), HY - 0.066, HY - 0.05,
                axis="y", bevel=0.0, matrix=m)
        a.box("glint", ic + s * 0.02, ic + s * 0.11, HY - 0.076, HY - 0.06, zc + 0.03, zc + 0.12, bevel=0.0, matrix=m)
        a.box("glint", ic - s * 0.1, ic - s * 0.06, HY - 0.076, HY - 0.06, zc - 0.12, zc - 0.08, bevel=0.0, matrix=m)
        zl = z1 - (z1 - z0) * lid
        ml = m @ tilt((s * 0.42, HY, zl), "Y", -s * 12)  # веко вниз к переносице — самодовольный прищур
        a.box("lid", x0 - 0.06, x1 + 0.06, HY - 0.09, HY - 0.01, zl, z1 + 0.12, bevel=0.0, matrix=ml)
        a.box("line", x0 - 0.06, x1 + 0.06, HY - 0.1, HY - 0.085, zl - 0.035, zl + 0.01, bevel=0.0, matrix=ml)
        a.box("jadeL", *sx(s, 0.42, 0.74), HY - 0.07, HY + 0.3, 3.76, 3.92, bevel=0.0)  # скула под глазом
        tb = 20 if STERN else 13
        lift = 0.0 if STERN else (0.05 if s > 0 else 0.0)
        mb = tilt((s * 0.42, HY, 4.5 + lift), "Y", -s * tb)
        a.box("brow", *sx(s, 0.1, 0.76), HY - 0.17, HY + 0.05, 4.43 + lift, 4.6 + lift, matrix=mb)
    a.box("jade", -0.72, 0.72, HY - 0.07, HY + 0.2, 4.38, 4.56)  # надбровье: брови лежат на выступе черепа


def crown(a):
    """Золотая корона: обруч с меандром, пять зубцов, малиновый шестигранный камень спереди."""
    a.frame("gold", S.octagon(-0.78, 0.78, HY - 0.06, -1.2, 0.24), 0.14, 4.56, 4.78, axis="z")
    for x in (-0.5, -0.2, 0.2, 0.5):  # меандр — ступенчатые крючки спереди
        a.box("rim", x - 0.08, x + 0.08, HY - 0.075, HY - 0.055, 4.61, 4.65, bevel=0.0)
        a.box("rim", x + 0.04, x + 0.08, HY - 0.075, HY - 0.055, 4.65, 4.73, bevel=0.0)
    a.prism("gold", [(-0.26, 4.7), (0.26, 4.7), (0.2, 4.98), (0.0, 5.1), (-0.2, 4.98)], HY - 0.04, HY + 0.12,
            axis="y", bevel=0.0)  # центральная пластина — гнездо рога
    for s in (1, -1):  # завиток: стойка вверх-наружу и крюк внутрь
        m = tilt((s * 0.6, HY + 0.05, 4.74), "Y", s * 22)
        a.box("gold", *sx(s, 0.52, 0.68), HY - 0.02, HY + 0.12, 4.72, 5.08, bevel=0.0, matrix=m)
        a.box("gold", *sx(s, 0.4, 0.66), HY - 0.025, HY + 0.115, 5.0, 5.12, bevel=0.0, matrix=m)
        a.box("rim", *sx(s, 0.4, 0.46), HY - 0.03, HY + 0.11, 4.9, 5.02, bevel=0.0, matrix=m)
    a.prism("gold", hexa(0.0, 4.66, 0.15), HY - 0.1, HY + 0.02, axis="y")
    a.prism("ruby", hexa(0.0, 4.66, 0.1), HY - 0.13, HY - 0.09, axis="y", bevel=0.0)
    a.prism("rubyL", hexa(-0.03, 4.69, 0.035), HY - 0.14, HY - 0.125, axis="y", bevel=0.0)


def horn(a):
    """Толстый рог-кристалл: три сужающихся яруса ромбом, наклон вперёд; бирюзовое свечение."""
    m = tilt((0, -2.05, 4.7), "X", -12) @ tilt((0, -2.05, 0), "Z", 45)
    for z0, z1, r0, r1 in ((4.6, 5.1, 0.24, 0.2), (5.1, 5.55, 0.2, 0.13), (5.55, 5.9, 0.13, 0.0)):
        a.frustum("glow", (-r0, r0, -2.05 - r0, -2.05 + r0), (-r1, r1, -2.05 - r1, -2.05 + r1), z0, z1, matrix=m)


# ── грива: крупная масса языков пламени сакуры веером за головой и по шее ──────────────────────────────────────
def flat(a, key, p0, p1, t0, t1, h0, h1):
    """Плоское сужение от p0 к p1: толщина t поперёк (по x), ширина h в плоскости изгиба."""
    p0, p1 = Vector(p0), Vector(p1)
    zax = (p1 - p0).normalized()
    xax = Vector((1, 0, 0)) - zax * zax.x
    xax = xax.normalized() if xax.length > 1e-4 else Vector((0, 1, 0))
    yax = zax.cross(xax)
    m = Matrix((xax, yax, zax)).transposed().to_4x4()
    m.translation = p0
    a.frustum(key, (-t0 / 2, t0 / 2, -h0 / 2, h0 / 2), (-t1 / 2, t1 / 2, -h1 / 2, h1 / 2), 0, (p1 - p0).length,
              bevel=0.0, matrix=m)


def lock(a, p0, d, ln, w, curl=35, base="pink", flower=False):
    """Язык пламени сакуры (как на образе): толстый брус уходит назад, светлый кончик-рожок загибается вверх."""
    d = Vector(d).normalized()
    p1 = Vector(p0) + d * ln
    flat(a, base, Vector(p0) - d * 0.15, p1, w, w * 0.9, w * 1.2, w * 1.05)
    up = Vector((0, 0, 1))
    d2 = (d * math.cos(math.radians(curl)) + up * math.sin(math.radians(curl))).normalized()
    p2 = p1 + d2 * ln * 0.42
    flat(a, "pinkL", p1 - d * 0.14, p2, w * 0.86, w * 0.7, w * 1.0, w * 0.8)
    d3 = (d2 + up * 0.8).normalized()
    flat(a, "peach", p2 - d2 * 0.12, p2 + d3 * ln * 0.46, w * 0.68, w * 0.26, w * 0.76, w * 0.3)
    if flower:  # цветок сакуры на боку бруса
        c = (Vector(p0) + p1) / 2
        sgn = 1 if c.x >= 0 else -1
        fx = c.x + sgn * (w * 0.47 + 0.02)
        for t, deg in ((0.02, 30), (0.026, -30)):  # лепестки разной толщины — без совпадающих граней
            a.box("petal", fx - t, fx + t, c.y - 0.13, c.y + 0.13, c.z - 0.045, c.z + 0.045, bevel=0.0,
                  matrix=tilt((fx, c.y, c.z), "X", deg))
        a.box("petal", fx - 0.032, fx + 0.032, c.y - 0.045, c.y + 0.045, c.z - 0.13, c.z + 0.13, bevel=0.0)
        a.box("petalC", fx - 0.04, fx + 0.04, c.y - 0.055, c.y + 0.055, c.z - 0.055, c.z + 0.055, bevel=0.0)


def mane(a):
    a.group = "Head"
    a.transform = G @ HEAD_OFF
    oct_y(a, "pinkD", -0.62, 0.62, 3.55, 4.75, 0.2, -1.62, -0.85)  # основа гривы за черепом
    # ряды толстых языков назад, кончики вверх: верхний у короны, средний, нижний у челюсти (как на образе)
    for x, y, z0, deg, ln, w, xd, key, fl in ((0.0, -1.7, 4.72, 60, 0.72, 0.46, 0.0, "pink", False),
                                              (0.36, -1.64, 4.66, 56, 0.72, 0.44, 0.55, "pink", False),
                                              (-0.36, -1.64, 4.66, 56, 0.72, 0.44, -0.55, "pink", False),
                                              (0.66, -1.55, 4.5, 64, 0.7, 0.42, 1.1, "pinkD", False),
                                              (-0.66, -1.55, 4.5, 64, 0.7, 0.42, -1.1, "pinkD", False),
                                              (0.0, -1.35, 4.32, 78, 0.86, 0.45, 0.0, "pinkD", False),
                                              (0.62, -1.4, 4.2, 84, 0.8, 0.44, 0.9, "pink", True),
                                              (-0.62, -1.4, 4.2, 84, 0.8, 0.44, -0.9, "pink", True),
                                              (0.52, -1.3, 3.82, 98, 0.78, 0.42, 0.8, "pinkD", False),
                                              (-0.52, -1.3, 3.82, 98, 0.78, 0.42, -0.8, "pinkD", False)):
        r = math.radians(deg)
        lock(a, (x, y, z0), (xd * 1.25, math.sin(r), math.cos(r)), ln, w * 1.06, curl=58, base=key, flower=fl)
    a.group = "Neck"  # по задней линии шеи до холки: языки текут назад, кончики загибаются вверх
    a.transform = G
    side(a, "pinkD", [(-2.0, 3.8), (-1.55, 3.68), (-0.78, 2.78), (-0.98, 2.62), (-1.7, 3.36)], -0.36, 0.36)
    for x, y, z, deg, ln, w, key, fl in ((0.0, -1.8, 3.78, 92, 0.76, 0.43, "pink", False),
                                         (0.36, -1.58, 3.52, 96, 0.68, 0.4, "pinkD", True),
                                         (-0.36, -1.58, 3.52, 96, 0.68, 0.4, "pinkD", True),
                                         (0.0, -1.3, 3.36, 100, 0.72, 0.42, "pink", False),
                                         (0.3, -1.08, 3.0, 104, 0.6, 0.36, "pinkD", False),
                                         (-0.3, -1.08, 3.0, 104, 0.6, 0.36, "pinkD", False),
                                         (0.0, -0.86, 2.86, 108, 0.56, 0.36, "pink", False)):
        r = math.radians(deg)
        lock(a, (x, y, z), (x * 0.5, math.sin(r), math.cos(r)), ln, w, curl=68, base=key, flower=fl)


# ── ноги: толстые столбы, браслет, бахрома, раздвоенное копыто, пламя сзади ───────────────────────────────────
def foot(a, s, x, y, z_cuff):
    a.box("gold", *sx(s, x - 0.3, x + 0.3), y - 0.3, y + 0.3, z_cuff, z_cuff + 0.2)
    a.box("rim", *sx(s, x - 0.305, x + 0.305), y - 0.305, y + 0.305, z_cuff + 0.005, z_cuff + 0.03, bevel=0.0)
    for dx in (-0.13, 0.13):  # бирюзовые ромбы спереди
        m = tilt((s * (x + dx), y - 0.31, z_cuff + 0.1), "Y", 45)
        a.box("teal", s * (x + dx) - 0.05, s * (x + dx) + 0.05, y - 0.32, y - 0.3, z_cuff + 0.05, z_cuff + 0.15,
              bevel=0.0, matrix=m)
    a.box("jade", *sx(s, x - 0.23, x + 0.23), y - 0.23, y + 0.23, 0.2, z_cuff + 0.02)  # бабка
    for dx, dy in ((-0.18, -0.25), (0.0, -0.26), (0.18, -0.25), (-0.25, 0.0), (0.25, 0.0)):  # бахрома
        cx, cy = s * (x + dx), y + dy
        a.frustum("jadeL", (cx - 0.07, cx + 0.07, cy - 0.05, cy + 0.05), (cx, cx, cy, cy), z_cuff + 0.01,
                  z_cuff - 0.16, bevel=0.0)
    for k in (-1, 1):  # раздвоенное копыто
        a.box("hoof", *sx(s, x + k * 0.015, x + k * 0.26), y - 0.31, y + 0.22, 0.0, 0.24, bevel=0.0)
    a.box("hoofL", *sx(s, x - 0.25, x + 0.25), y - 0.315, y - 0.29, 0.17, 0.23, bevel=0.0)
    side(a, "flame", [(y + 0.18, 0.24), (y + 0.4, 0.34), (y + 0.52, 0.6), (y + 0.22, 0.58)],
         *sx(s, x - 0.07, x + 0.07), bevel=0.0)
    side(a, "flameL", [(y + 0.38, 0.5), (y + 0.52, 0.6), (y + 0.56, 0.76), (y + 0.42, 0.68)],
         *sx(s, x - 0.05, x + 0.05), bevel=0.0)


def legs(a):
    for t, s in SIDES:
        x = 0.7
        raised = POSE == "ref" and t == "R"  # ближняя к камере 3/4, как на образе
        a.group = "UpperF" + t
        a.transform = G
        mass(a, s, SHOULDER, 0.45, X_SHOULDER)
        pad(a, s, X_SHOULDER + MASS_CAP, *PAD_SH)
        flank(a, s, SHOULDER, X_SHOULDER + MASS_CAP, PAD_SH, m=0.24)
        a.group = "LowerF" + t
        # жест образа: предплечье вперёд-вверх (колено выносится вперёд), бабка с копытом свисает назад
        elbow, knee = Vector((s * x, -0.95, 1.05)), Vector((s * x, -0.95, 0.55))
        fore = tilt(elbow, "X", -65)
        a.transform = G @ fore if raised else G
        a.frustum("jade", (*sx(s, x - 0.32, x + 0.32), -1.27, -0.65), (*sx(s, x - 0.27, x + 0.27), -1.22, -0.68), 1.08,
                  0.58)
        side(a, "flame", [(-0.7, 0.98), (-0.42, 1.08), (-0.26, 1.36), (-0.56, 1.26)], *sx(s, x - 0.08, x + 0.08),
             bevel=0.0)  # пламя за локтем
        side(a, "flameL", [(-0.42, 1.2), (-0.3, 1.28), (-0.2, 1.46), (-0.34, 1.4)], *sx(s, x - 0.06, x + 0.06),
             bevel=0.0)
        if raised:
            a.transform = G @ Matrix.Translation(fore @ knee - knee) @ tilt(knee, "X", 22)
        foot(a, s, x, -0.95, 0.5)
        a.transform = G
        a.group = "ThighB" + t
        mass(a, s, HAUNCH, 0.42, X_HAUNCH)
        pad(a, s, X_HAUNCH + MASS_CAP, *PAD_HA, n=2)
        flank(a, s, HAUNCH, X_HAUNCH + MASS_CAP, PAD_HA, m=0.24)
        a.group = "ShinB" + t  # голень назад к скакательному суставу, плюсна вниз
        taper(a, "jade", (s * x, 1.0, 1.25), (s * x, 1.25, 0.78), 0.6, 0.54, 0.62, 0.54)
        a.box("jadeS", *sx(s, x - 0.25, x + 0.25), 1.12, 1.47, 0.58, 0.96)  # скакательный сустав
        side(a, "flame", [(1.45, 0.66), (1.7, 0.74), (1.86, 1.02), (1.55, 0.94)], *sx(s, x - 0.08, x + 0.08),
             bevel=0.0)  # пламя за скакательным суставом
        taper(a, "jade", (s * x, 1.25, 0.82), (s * x, 1.05, 0.5), 0.54, 0.5, 0.56, 0.52)
        foot(a, s, x, 1.05, 0.48)


# ── хвост: толстая дуга вверх, кремовый низ, розовый гребень, кисть-пламя ──────────────────────────────────────
TAIL = ((0.0, 1.35, 2.3), (0.0, 1.95, 2.15), (0.0, 2.4, 2.4), (0.0, 2.62, 2.9), (0.0, 2.58, 3.45))


def tail(a):
    a.group = "Tail"
    ws = (0.5, 0.42, 0.36, 0.3)
    for i in range(4):
        p0, p1 = Vector(TAIL[i]), Vector(TAIL[i + 1])
        n = (p1 - p0).normalized()
        taper(a, "jade", p0 - n * 0.1, p1 + n * 0.08, ws[i], ws[i] * 0.88)
        down = Vector((0, n.z, -n.y))
        taper(a, "cream", p0 + down * ws[i] * 0.42, p1 + down * ws[i] * 0.38, ws[i] * 0.62, ws[i] * 0.55, 0.06,
              0.06, bevel=0.0)
        up = -down
        mid = (p0 + p1) / 2 + up * (ws[i] * 0.44)
        t = 0.06 if i % 2 == 0 else 0.05
        side(a, "pink", [(mid.y - 0.16 * n.y, mid.z - 0.16 * n.z), (mid.y + 0.16 * n.y, mid.z + 0.16 * n.z),
                         (mid.y + 0.22 * n.y + up.y * 0.26, mid.z + 0.22 * n.z + up.z * 0.26)], -t, t, bevel=0.0)
    # кисть-пламя: крупные лепестки веером вверх, тёмные внутри, светлые кончики
    base = Vector(TAIL[-1])
    for d, ln, w in (((0, 0.1, 1), 0.66, 0.48), ((0, -0.8, 0.6), 0.56, 0.42), ((0, 0.85, 0.55), 0.56, 0.44),
                     ((0.75, 0.1, 0.6), 0.46, 0.38), ((-0.75, 0.1, 0.6), 0.46, 0.38)):
        lock(a, base, d, ln, w, curl=30)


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
    for name, ang, elev in (("q34", -38, 0.32), ("side", -90, 0.12), ("front", 0, 0.2), ("back", 180, 0.25),
                            ("back34", 145, 0.3)):
        obj.rotation_euler = (0, 0, math.radians(ang))
        prev.shot(os.path.join(out, f"{name}.png"), (0, -d, c.z + elev * size), (0, 0, c.z), 60, (1000, 1000))
    obj.rotation_euler = (0, 0, math.radians(-90))
    prev.shot(os.path.join(out, "top.png"), (0, -0.01, c.z + d), (0, 0, c.z), 60, (1000, 1000))
    obj.rotation_euler = (0, 0, 0)
    hc = Vector((0.0, -2.75, 3.95))
    prev.shot(os.path.join(out, "face_front.png"), hc + Vector((0, -4.9, 0.3)), hc, 60, (1000, 900))
    obj.rotation_euler = (0, 0, math.radians(-30))
    hc = Vector((-1.375, -2.38, 3.95))
    prev.shot(os.path.join(out, "face_q34.png"), hc + Vector((0, -4.9, 0.4)), hc, 60, (1000, 900))
    obj.rotation_euler = (0, 0, 0)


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
