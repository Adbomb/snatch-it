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


# ── тело: короткая бочка — широкая грудь, подтянутое брюхо, круп ─────────────────────────────────────────────
def body(a):
    a.group = "Body"
    # ядро: грудь, талия, круп профилями сбоку; плечо и бедро — отдельные выпуклые массы (ноги), как у Сфинкса
    side(a, "jade", [(-1.5, 1.45), (-1.55, 2.15), (-1.28, 2.6), (-0.3, 2.66), (-0.3, 1.2), (-0.95, 1.05),
                     (-1.32, 1.15)], -0.8, 0.8)
    side(a, "jade", [(-0.4, 1.22), (-0.4, 2.6), (0.5, 2.54), (0.5, 1.3)], -0.74, 0.74)
    side(a, "jade", [(0.4, 1.28), (0.4, 2.56), (0.78, 2.7), (1.28, 2.62), (1.5, 2.32), (1.5, 1.7), (1.2, 1.32)],
         -0.78, 0.78)
    # кремовые пластины груди (ступенями сверху вниз) и брюха
    for i, (z0, z1, w, y) in enumerate(((2.15, 2.45, 0.4, -1.58), (1.85, 2.15, 0.44, -1.6), (1.55, 1.85, 0.42, -1.56),
                                        (1.25, 1.55, 0.36, -1.4))):
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, y - 0.04, y + 0.2, z0 + 0.02, z1 - 0.02)
    for i, y in enumerate((-0.95, -0.45, 0.05, 0.55)):
        w = 0.44 - 0.03 * i
        a.box("cream" if i % 2 == 0 else "creamS", -w, w, y - 0.23, y + 0.23, 1.0 + 0.08 * i, 1.24 + 0.08 * i)
    # хребет: тёмные плиты, розовый гребень пилой (выше к середине, наклон назад)
    for y0, y1, z in ((-1.2, -0.62, 2.62), (-0.62, -0.04, 2.6), (-0.04, 0.54, 2.56), (0.54, 1.1, 2.66),
                      (1.1, 1.5, 2.56)):
        a.box("emer", -0.46, 0.46, y0 + 0.02, y1 - 0.02, z - 0.04, z + 0.12)
    for i, (y, h) in enumerate(((-0.95, 0.3), (-0.5, 0.4), (-0.05, 0.44), (0.4, 0.4), (0.85, 0.34), (1.25, 0.26))):
        z, t = 2.7, (0.07 if i % 2 == 0 else 0.06)  # соседние зубцы разной толщины: нет совпадающих граней
        side(a, "pink", [(y - 0.22, z), (y + 0.2, z), (y + 0.24, z + h)], -t, t, bevel=0.0)
        side(a, "pinkL", [(y + 0.04, z + h * 0.5), (y + 0.21, z + h * 0.5), (y + 0.24, z + h)], -0.085, 0.085,
             bevel=0.0)
    for s in (1, -1):
        # чешуя на талии и выше плеча/бедра: шестигранные пластины рядами со сдвигом
        for z, ys in ((2.36, (-0.24, 0.12, 0.48)), (2.06, (-0.42, -0.06, 0.3)), (1.76, (-0.24, 0.12)),
                      (1.46, (-0.06,))):
            for y in ys:
                xo = 0.74 if -0.4 < y < 0.5 else 0.78
                a.prism("jadeL", hexa(z, y, 0.165), *sx(s, xo - 0.02, xo + 0.05), axis="x", bevel=0.0)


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
def neck(a):
    a.group = "Neck"
    side(a, "jade", [(-1.5, 2.25), (-1.78, 3.15), (-1.55, 3.45), (-0.95, 3.15), (-0.85, 2.45)], -0.5, 0.5)
    for i, (y, z, rx) in enumerate(((-1.62, 2.45, -18), (-1.73, 2.75, -16), (-1.82, 3.05, -12))):
        m = tilt((0, y, z), "X", rx)
        a.box("cream" if i % 2 == 0 else "creamS", -0.3, 0.3, y - 0.06, y + 0.12, z - 0.14, z + 0.14, matrix=m)
    # воротник: золото с квадратными заклёпками, под ним бирюзовая лента с малиновым зигзагом
    m = tilt((0, -1.2, 2.5), "X", -30)
    a.frame("gold", S.octagon(-0.7, 0.7, -1.88, -0.62, 0.24), 0.2, 2.5, 2.68, axis="z", matrix=m)
    a.frame("teal", S.octagon(-0.74, 0.74, -1.92, -0.58, 0.26), 0.16, 2.34, 2.5, axis="z", bevel=0.0, matrix=m)
    for x in (-0.42, -0.14, 0.14, 0.42):
        a.box("goldL", x - 0.06, x + 0.06, -1.9, -1.86, 2.55, 2.63, bevel=0.0, matrix=m)
    for k in range(10):  # зигзаг ступеньками по ленте
        x0 = -0.6 + 0.12 * k
        z = 2.39 if k % 2 == 0 else 2.44
        a.box("magenta", x0, x0 + 0.12, -1.95, -1.91, z, z + 0.05, bevel=0.0, matrix=m)
    a.group = "Body"  # медальон на груди
    a.prism("rim", hexa(0.0, 2.15, 0.3), -1.72, -1.64, axis="y", bevel=0.0)
    a.prism("gold", hexa(0.0, 2.15, 0.27), -1.8, -1.62, axis="y")
    a.prism("glow", hexa(0.0, 2.15, 0.17), -1.84, -1.79, axis="y", bevel=0.0)
    a.prism("glowL", hexa(-0.05, 2.2, 0.055), -1.855, -1.83, axis="y", bevel=0.0)


# ── голова: крупная (≈ треть роста с гривой), драконья морда ───────────────────────────────────────────────────
HY = -2.42  # лицевая плоскость черепа


def head(a):
    a.group = "Head"
    oct_y(a, "jade", -0.72, 0.72, 3.3, 4.6, 0.2, HY, -1.3)  # череп
    oct_y(a, "jadeS", -0.56, 0.56, 3.12, 3.5, 0.12, -2.1, -1.4)  # низ черепа к шее
    # верхняя челюсть — длинная морда профилем сбоку: тупой конец, бугор ноздрей
    # морда сужается к носу ступенью: у глаз широкая, к ноздрям уже (как на образе)
    side(a, "jade", [(-2.3, 3.28), (-2.8, 3.28), (-2.8, 3.9), (-2.3, 3.96)], -0.5, 0.5)
    side(a, "jade", [(-2.72, 3.29), (-3.25, 3.29), (-3.33, 3.42), (-3.28, 3.76), (-3.0, 3.86), (-2.72, 3.9)],
         -0.4, 0.4)
    side(a, "jadeL", [(-2.35, 3.95), (-2.95, 3.89), (-2.98, 3.98), (-2.38, 4.3)], -0.17, 0.17)  # спинка
    for s in (1, -1):
        a.box("jade", *sx(s, 0.12, 0.34), -3.3, -3.0, 3.76, 3.9)  # бугры ноздрей
        a.box("line", *sx(s, 0.16, 0.32), -3.315, -3.29, 3.83, 3.89, bevel=0.0)  # ноздря
    # нижняя челюсть — уже и короче, верхняя нависает; кремовая
    side(a, "cream", [(-2.0, 3.02), (-2.78, 3.03), (-2.78, 3.3), (-2.0, 3.3)], -0.44, 0.44)
    side(a, "cream", [(-2.7, 3.04), (-3.0, 3.04), (-3.06, 3.16), (-3.02, 3.295), (-2.7, 3.295)], -0.35, 0.35)
    # рот: тёмная линия по краю, уголок к щеке (у доброго левый задран — ухмылка); клыки вниз
    for s in (1, -1):
        up = 0.0 if STERN else (0.18 if s > 0 else 0.06)
        bar(a, "mouth", (s * 0.405, -3.24, 3.3), (s * 0.405, -2.79, 3.3), 0.03, 0.04, bevel=0.0)
        bar(a, "mouth", (s * 0.505, -2.81, 3.3), (s * 0.505, -2.42, 3.3), 0.03, 0.04, bevel=0.0)
        bar(a, "mouth", (s * 0.505, -2.44, 3.3), (s * 0.51, -2.12, 3.36 + up), 0.03, 0.04, bevel=0.0)
        bar(a, "mouth", (s * 0.355, -3.04, 3.3), (s * 0.355, -2.77, 3.3), 0.03, 0.04, bevel=0.0)
        bar(a, "mouth", (s * 0.445, -2.79, 3.3), (s * 0.445, -2.05, 3.3), 0.03, 0.04, bevel=0.0)
        a.frustum("tooth", (s * 0.27 - 0.07, s * 0.27 + 0.07, -3.1, -2.96), (s * 0.27, s * 0.27, -3.03, -3.03),
                  3.32, 3.06, bevel=0.0)
    # бородка: три пряди ступенями, средняя длиннее
    for x, z1, key in ((-0.2, 2.72, "mint"), (0.0, 2.56, "creamS"), (0.2, 2.72, "mint")):
        a.box(key, x - 0.09, x + 0.09, -2.72, -2.48, z1 + 0.16, 3.06)
        a.box(key, x - 0.065, x + 0.065, -2.7, -2.52, z1, z1 + 0.18)
    # плавники-бакенбарды: плоские зубчатые лезвия назад-наружу, сверху вниз короче
    for s in (1, -1):
        for i, (z, ln, key) in enumerate(((4.1, 0.9, "mint"), (3.82, 1.02, "cream"), (3.54, 0.78, "mint"))):
            m = tilt((s * 0.72, -2.1, z), "Z", s * 52)
            side(a, key, [(-2.1, z - 0.12), (-2.1 + ln, z + 0.02 + 0.06 * (1 - i)), (-2.1 + ln * 0.72, z + 0.16),
                          (-2.1, z + 0.14)], *sx(s, 0.66, 0.78), matrix=m)
    eyes(a)
    # уши: большие острые, наружу-вверх-назад, розовая чаша
    for s in (1, -1):
        m = tilt((s * 0.7, -1.7, 4.45), "Y", s * 48) @ tilt((s * 0.7, -1.7, 4.45), "X", 14)
        side(a, "jade", [(-2.0, 4.3), (-1.35, 4.3), (-1.62, 5.15)], *sx(s, 0.64, 0.78), matrix=m)
        side(a, "earin", [(-1.9, 4.38), (-1.45, 4.38), (-1.64, 4.95)], *sx(s, 0.61, 0.64), bevel=0.0, matrix=m)
    crown(a)
    horn(a)


def eyes(a):
    """Глаз боссов: тёмная обводка, белок, янтарная радужка с тёмным низом, зрачок, блик, полуприкрытое веко,
    толстая бровь клином к переносице."""
    lid = 0.42 if STERN else 0.3
    for s in (1, -1):
        c = (s * 0.42, HY, 4.15)
        m = tilt(c, "Y", s * 10)
        x0, x1 = sx(s, 0.19, 0.66)
        z0, z1 = 3.96, 4.38
        a.box("line", x0 - 0.03, x1 + 0.03, HY - 0.02, HY + 0.02, z0 - 0.03, z1 + 0.02, bevel=0.0, matrix=m)
        a.box("eye", x0, x1, HY - 0.035, HY - 0.01, z0, z1, bevel=0.0, matrix=m)
        ic = s * 0.4
        a.box("iris", ic - 0.13, ic + 0.13, HY - 0.05, HY - 0.03, z0 + 0.01, z1 - 0.01, bevel=0.0, matrix=m)
        a.box("irisD", ic - 0.13, ic + 0.13, HY - 0.056, HY - 0.045, z0 + 0.01, z0 + 0.11, bevel=0.0, matrix=m)
        a.box("pupil", ic - 0.06, ic + 0.06, HY - 0.066, HY - 0.05, z0 + 0.06, z1 - 0.06, bevel=0.0, matrix=m)
        a.box("glint", ic + s * 0.015, ic + s * 0.085, HY - 0.076, HY - 0.06, z1 - 0.16, z1 - 0.08, bevel=0.0, matrix=m)
        zl = z1 - (z1 - z0) * lid
        ml = m @ tilt((s * 0.42, HY, zl), "Y", -s * 12)  # веко вниз к переносице — самодовольный прищур
        a.box("lid", x0 - 0.05, x1 + 0.05, HY - 0.09, HY - 0.01, zl, z1 + 0.12, bevel=0.0, matrix=ml)
        a.box("line", x0 - 0.05, x1 + 0.05, HY - 0.1, HY - 0.085, zl - 0.03, zl + 0.01, bevel=0.0, matrix=ml)
        a.box("jadeL", *sx(s, 0.42, 0.74), HY - 0.07, HY + 0.3, 3.78, 3.98)  # скула под глазом
        tb = 20 if STERN else 13
        lift = 0.0 if STERN else (0.05 if s > 0 else 0.0)
        mb = tilt((s * 0.42, HY, 4.5 + lift), "Y", -s * tb)
        a.box("brow", *sx(s, 0.12, 0.74), HY - 0.16, HY + 0.05, 4.42 + lift, 4.58 + lift, matrix=mb)
    a.box("jade", -0.7, 0.7, HY - 0.07, HY + 0.2, 4.38, 4.56)  # надбровье: брови лежат на выступе черепа


def crown(a):
    """Золотая корона: обруч с меандром, пять зубцов, малиновый шестигранный камень спереди."""
    a.frame("gold", S.octagon(-0.78, 0.78, HY - 0.06, -1.2, 0.24), 0.14, 4.56, 4.78, axis="z")
    for x in (-0.5, -0.2, 0.2, 0.5):  # меандр — ступенчатые крючки спереди
        a.box("rim", x - 0.08, x + 0.08, HY - 0.075, HY - 0.055, 4.61, 4.65, bevel=0.0)
        a.box("rim", x + 0.04, x + 0.08, HY - 0.075, HY - 0.055, 4.65, 4.73, bevel=0.0)
    for x, y, h, k in ((-0.38, HY - 0.0, 0.26, 0.11), (0.38, HY - 0.0, 0.26, 0.11), (-0.7, -1.9, 0.3, 0.1),
                       (0.7, -1.9, 0.3, 0.1)):
        a.frustum("gold", (x - k, x + k, y - 0.0, y + 0.1), (x - k * 0.2, x + k * 0.2, y + 0.03, y + 0.07), 4.74,
                  4.74 + h, bevel=0.0)
    a.prism("gold", hexa(0.0, 4.66, 0.15), HY - 0.1, HY + 0.02, axis="y")
    a.prism("ruby", hexa(0.0, 4.66, 0.1), HY - 0.13, HY - 0.09, axis="y", bevel=0.0)
    a.prism("rubyL", hexa(-0.03, 4.69, 0.035), HY - 0.14, HY - 0.125, axis="y", bevel=0.0)


def horn(a):
    """Толстый рог-кристалл: три сужающихся яруса ромбом, наклон вперёд; бирюзовое свечение."""
    m = tilt((0, -2.05, 4.7), "X", -12) @ tilt((0, -2.05, 0), "Z", 45)
    for z0, z1, r0, r1 in ((4.6, 5.1, 0.24, 0.2), (5.1, 5.55, 0.2, 0.13), (5.55, 5.9, 0.13, 0.0)):
        a.frustum("glow", (-r0, r0, -2.05 - r0, -2.05 + r0), (-r1, r1, -2.05 - r1, -2.05 + r1), z0, z1, matrix=m)


# ── грива: крупная масса языков пламени сакуры веером за головой и по шее ──────────────────────────────────────
def lock(a, p0, d, ln, w, curl=35):
    """Язык пламени: толстое основание (сужение), изгиб вверх-назад, светлый кончик."""
    d = Vector(d).normalized()
    p1 = Vector(p0) + d * ln
    taper(a, "pink", Vector(p0) - d * 0.15, p1, w, w * 0.9, w * 1.15, w * 1.0, bevel=0.0)
    up = Vector((0, 0, 1))
    d2 = (d * math.cos(math.radians(curl)) + up * math.sin(math.radians(curl))).normalized()
    p2 = p1 + d2 * ln * 0.5
    taper(a, "pinkL", p1 - d * 0.1, p2, w * 0.9, w * 0.72, w * 1.0, w * 0.8, bevel=0.0)
    d3 = (d2 + up * 0.6).normalized()
    taper(a, "peach", p2 - d2 * 0.1, p2 + d3 * ln * 0.36, w * 0.72, w * 0.36, w * 0.8, w * 0.4, bevel=0.0)


def mane(a):
    a.group = "Head"
    oct_y(a, "pinkD", -0.6, 0.6, 3.6, 4.75, 0.2, -1.6, -0.85)  # основа гривы за черепом
    # верхний веер от короны: средний ряд и два боковых, наклон назад всё сильнее
    for x, deg, ln, w, z0 in ((0.0, 36, 0.72, 0.44, 4.62), (0.4, 44, 0.66, 0.4, 4.58), (-0.4, 44, 0.66, 0.4, 4.58),
                              (0.0, 70, 0.88, 0.46, 4.35), (0.62, 62, 0.74, 0.4, 4.3), (-0.62, 62, 0.74, 0.4, 4.3),
                              (0.68, 95, 0.72, 0.38, 3.9), (-0.68, 95, 0.72, 0.38, 3.9),
                              (0.28, 100, 0.82, 0.42, 3.95), (-0.28, 100, 0.82, 0.42, 3.95)):
        r = math.radians(deg)
        lock(a, (x, -1.35, z0), (x * 1.1, math.sin(r), math.cos(r)), ln, w)
    a.group = "Neck"  # по шее до холки
    side(a, "pinkD", [(-1.25, 2.7), (-1.4, 3.55), (-1.0, 3.5), (-0.62, 2.75)], -0.34, 0.34)
    for x, y, z, deg, ln, w in ((0.0, -1.05, 3.35, 70, 0.7, 0.4), (0.32, -1.0, 3.05, 80, 0.62, 0.36),
                                (-0.32, -1.0, 3.05, 80, 0.62, 0.36), (0.0, -0.72, 2.85, 85, 0.55, 0.34)):
        r = math.radians(deg)
        lock(a, (x, y, z), (x * 0.3, math.sin(r), math.cos(r)), ln, w, curl=45)
    a.group = "Head"  # цветки сакуры на гриве
    for x, y, z in ((0.42, -1.05, 4.62), (-0.42, -1.05, 4.62)):
        a.box("petal", x - 0.12, x + 0.12, y - 0.04, y + 0.04, z - 0.04, z + 0.04, bevel=0.0,
              matrix=tilt((x, y, z), "Y", 45))
        a.box("petal", x - 0.12, x + 0.12, y - 0.04, y + 0.04, z - 0.04, z + 0.04, bevel=0.0,
              matrix=tilt((x, y, z), "Y", -45))
        a.box("petalC", x - 0.04, x + 0.04, y - 0.05, y + 0.05, z - 0.04, z + 0.04, bevel=0.0)


# ── ноги: толстые столбы, браслет, бахрома, раздвоенное копыто, пламя сзади ───────────────────────────────────
def foot(a, s, x, y, z_cuff):
    a.box("gold", *sx(s, x - 0.27, x + 0.27), y - 0.27, y + 0.27, z_cuff, z_cuff + 0.2)
    a.box("rim", *sx(s, x - 0.275, x + 0.275), y - 0.275, y + 0.275, z_cuff + 0.005, z_cuff + 0.03, bevel=0.0)
    for dx in (-0.13, 0.13):  # бирюзовые ромбы спереди
        m = tilt((s * (x + dx), y - 0.28, z_cuff + 0.1), "Y", 45)
        a.box("teal", s * (x + dx) - 0.05, s * (x + dx) + 0.05, y - 0.29, y - 0.27, z_cuff + 0.05, z_cuff + 0.15,
              bevel=0.0, matrix=m)
    a.box("jade", *sx(s, x - 0.2, x + 0.2), y - 0.2, y + 0.2, 0.2, z_cuff + 0.02)  # бабка
    for dx, dy in ((-0.16, -0.22), (0.0, -0.23), (0.16, -0.22), (-0.22, 0.0), (0.22, 0.0)):  # бахрома
        cx, cy = s * (x + dx), y + dy
        a.frustum("jadeL", (cx - 0.07, cx + 0.07, cy - 0.05, cy + 0.05), (cx, cx, cy, cy), z_cuff + 0.01,
                  z_cuff - 0.16, bevel=0.0)
    for k in (-1, 1):  # раздвоенное копыто
        a.box("hoof", *sx(s, x + k * 0.015, x + k * 0.25), y - 0.3, y + 0.22, 0.0, 0.24)
    a.box("hoofL", *sx(s, x - 0.24, x + 0.24), y - 0.305, y - 0.28, 0.17, 0.23, bevel=0.0)
    side(a, "flame", [(y + 0.18, 0.24), (y + 0.4, 0.34), (y + 0.52, 0.6), (y + 0.22, 0.58)],
         *sx(s, x - 0.07, x + 0.07), bevel=0.0)
    side(a, "flameL", [(y + 0.38, 0.5), (y + 0.52, 0.6), (y + 0.56, 0.76), (y + 0.42, 0.68)],
         *sx(s, x - 0.05, x + 0.05), bevel=0.0)


def legs(a):
    for t, s in SIDES:
        x = 0.64
        raised = POSE == "ref" and t == "L"
        shoulder = Vector((s * x, -0.95, 2.0))
        a.group = "UpperF" + t
        a.transform = G @ tilt(shoulder, "X", -28) if raised else G
        side(a, "jade", [(-1.42, 1.1), (-1.44, 2.25), (-1.12, 2.5), (-0.6, 2.42), (-0.45, 1.6), (-0.66, 1.0),
                         (-1.2, 0.95)], *sx(s, 0.42, 0.98))
        pad(a, s, 0.98, -1.26, -0.62, 1.66, 2.34)
        a.group = "LowerF" + t
        a.transform = G @ tilt(shoulder, "X", -28) @ tilt((s * x, -0.95, 1.05), "X", 85) if raised else G
        a.frustum("jade", (*sx(s, x - 0.29, x + 0.29), -1.24, -0.68), (*sx(s, x - 0.24, x + 0.24), -1.19, -0.71), 1.08,
                  0.58)
        foot(a, s, x, -0.95, 0.5)
        a.transform = G
        a.group = "ThighB" + t
        side(a, "jade", [(0.42, 1.3), (0.48, 2.42), (0.9, 2.6), (1.38, 2.45), (1.58, 1.95), (1.42, 1.08),
                         (0.85, 0.98)], *sx(s, 0.4, 0.96))
        pad(a, s, 0.96, 0.66, 1.3, 1.62, 2.3, n=2)
        a.group = "ShinB" + t  # голень назад к скакательному суставу, плюсна вниз
        taper(a, "jade", (s * x, 1.0, 1.25), (s * x, 1.25, 0.78), 0.54, 0.48, 0.58, 0.5)
        a.box("jadeS", *sx(s, x - 0.22, x + 0.22), 1.12, 1.45, 0.6, 0.94)  # скакательный сустав
        taper(a, "jade", (s * x, 1.25, 0.82), (s * x, 1.05, 0.5), 0.48, 0.44, 0.5, 0.46)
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
    for d, ln, w, key in (((0, 0.1, 1), 0.6, 0.42, "pink"), ((0, -0.75, 0.6), 0.5, 0.36, "pink"),
                          ((0, 0.8, 0.55), 0.5, 0.38, "pink"), ((0.7, 0.1, 0.6), 0.4, 0.34, "pinkD"),
                          ((-0.7, 0.1, 0.6), 0.4, 0.34, "pinkD")):
        lock(a, base, d, ln, w, curl=25)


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
    hc = Vector((0.0, -2.4, 4.0))
    prev.shot(os.path.join(out, "face_front.png"), hc + Vector((0, -4.4, 0.3)), hc, 60, (1000, 900))
    obj.rotation_euler = (0, 0, math.radians(-30))
    hc = Vector((-1.2, -2.0, 4.0))
    prev.shot(os.path.join(out, "face_q34.png"), hc + Vector((0, -4.4, 0.4)), hc, 60, (1000, 900))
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
