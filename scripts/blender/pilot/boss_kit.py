"""Набор босса D99: морды, лапы, украшения, узоры и палитры зон для монстров уровня наших боссов.

Что делает: даёт готовые детали, выведенные из Царя-магнита v3 (d99_tsar_magnit.py) и Сфинкса (boss4_sphinx.py), с
параметрами (размер, цвет, поворот). Новый монстр — своё тело и силуэт + детали набора: морды, лапы и украшения заново
не рисуются (решение владельца 2026-12-09, DESIGN.md D99; чек-лист — docs/CREATURE_QUALITY.md).
Договор деталей: каждая строится в своих осях (смотрит в −y, z вверх, L = +x) и ставится матрицей m = at(…) поверх
transform части (Art); размеры — в «единицах детали» (глаз шириной 1, лапа шириной 1…), масштаб — at(k=…).
Цвета — ключи палитры palette(<тема>): main, mainL, mainD, mainS, pattern, patternD, light, lightS, dark, darkL,
metal, metalS, metalL, rim, gem, gemL + цвета лица (white, iris, irisD, pupil, glint, lash, brow, nose, …).
Ключ «…S» — тот же цвет без колец D39 (кольца — только на RINGS).
Разделы: размещение и формы; палитры зон; морда (+ FaceLayout); лапы; украшения; узоры.
Лист-витрина набора — boss_kit_render.py (кадры) и boss_kit_sheet.py (лист).
Зависит от Blender (mathutils), scripts/blender/concepts510/ck.py (art_style.py: Art, octagon).
"""

import math
import os
import sys
from contextlib import contextmanager

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import ck as C  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S

# ── Размещение и формы ──────────────────────────────────────────────────────────────────────────────────────────


def at(x=0.0, y=0.0, z=0.0, k=1.0, yaw=0.0, pitch=0.0, roll=0.0):
    """Матрица детали: сдвиг, поворот (yaw — вокруг z, pitch — вокруг x, roll — вокруг y; градусы), масштаб k."""
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
            @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
            @ Matrix.Scale(k, 4))


@contextmanager
def placed(a, m):
    """Следующие детали Art — в осях m (поверх transform части)."""
    old = a.transform
    if m is not None:
        a.transform = m if old is None else old @ m
    try:
        yield a
    finally:
        a.transform = old


def sx(s, u, v):
    """Отрезок [u, v] на стороне s (+1 — левая, +x; −1 — правая)."""
    return sorted((s * u, s * v))


def slab(a, key, prof, x0, x1):
    """Пластина: боковой профиль prof [(y, z)…], вытянутый по x от x0 до x1 (невыпуклый — можно)."""
    a.extrude(key, [(z, y) for y, z in prof], min(x0, x1), max(x0, x1), axis="x")


def layered(a, key, prof, layers, anchor):
    """Слоёная масса (как у Йети, дракона, Царя-магнита): layers = [(полуширина, масштаб y, масштаб z)…] от средней
    пластины к внешней; внешние — тот же профиль, уменьшенный к опорной точке anchor (y, z)."""
    ay, az = anchor
    for w, ky, kz in layers:
        slab(a, key, [(ay + (y - ay) * ky, az + (z - az) * kz) for y, z in prof], -w, w)


def oct_y(a, key, x0, x1, z0, z1, cut, y0, y1, matrix=None, bevel=S.BEVEL):
    """Восьмигранник в плоскости x–z, вытянутый вдоль y."""
    a.prism(key, S.octagon(x0, x1, z0, z1, cut), y0, y1, axis="y", matrix=matrix, bevel=bevel)


def oct_z(a, key, x0, x1, y0, y1, cut, z0, z1, matrix=None, bevel=S.BEVEL):
    """Восьмигранник в плоскости x–y, вытянутый вдоль z."""
    a.prism(key, S.octagon(x0, x1, y0, y1, cut), z0, z1, axis="z", matrix=matrix, bevel=bevel)


def regular_oct(cx, cz, r):
    return S.octagon(cx - r, cx + r, cz - r, cz + r, r * (2 - math.sqrt(2)))


def scaled(pts, k, cx=0.0, cz=0.0):
    return [(cx + (u - cx) * k, cz + (v - cz) * k) for u, v in pts]


def bar(a, key, p0, p1, w, h=None, bevel=0.0):
    """Брусок от p0 до p1 сечением w × h (в осях детали)."""
    C.bar(a, key, p0, p1, w, h, bevel=bevel)


# ── Палитры зон ─────────────────────────────────────────────────────────────────────────────────────────────────


def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def mix(h, to, t):
    return "".join(f"{max(0, min(255, round(x + (y - x) * t))):02X}" for x, y in zip(_rgb(h), _rgb(to)))


def lighten(h, t):
    return mix(h, "FFFFFF", t)


def darken(h, t):
    return mix(h, "000000", t)


FACE = {  # цвета лица и лап — общие (тема может заменить iris)
    "white": "F7F5FF", "iris": "FFB52E", "pupil": "2A1610", "glint": "FFFFFF", "lash": "2A1414", "brow": "2B2F3C",
    "nose": "4A1E2A", "noseL": "8A4656", "line": "6A1A2A", "mouth": "5A1626", "tongue": "F07A8C", "tooth": "FFF8EC",
    "blush": "FF8FA3", "pad": "F08C9A", "claw": "FFF4E0", "beak": "F5A623",
}
ZONES = {1: "Свалка", 2: "Барахолка", 3: "Подземка"}
# тема → (зона, название, основной, узор, светлый, тёмный, металл, самоцвет, радужка)
PALETTES = {
    "junk_rust": (1, "Ржавчина", "C8642A", "2E9C9C", "F6DDB0", "4A3A36", "E0B040", "5CE1E6", "FFB52E"),
    "junk_mazut": (1, "Мазут", "3E3560", "3ED6B0", "CFC0F5", "1E1A2B", "C8D0DE", "B4FF4A", "B4FF4A"),
    "junk_scrap": (1, "Металлолом", "7E8CA3", "F2C230", "E8ECF2", "3A4152", "D9783A", "E8463C", "FFB52E"),
    "junk_magnet": (1, "Магнит", "D9413F", "2F6FD8", "FFE0B0", "3B4258", "F8B21C", "35D6E8", "FFB52E"),
    "flea_brass": (2, "Латунь", "D9A441", "8A2E44", "FFF1D0", "5A3B22", "E4EAF2", "2FBF71", "2FBF71"),
    "flea_velvet": (2, "Бархат", "8E2448", "F8B21C", "FFD6E0", "3E1028", "D9A441", "5C7CFA", "5C7CFA"),
    "flea_crystal": (2, "Кристаллы", "9B7BEA", "6FE6F2", "F1ECFF", "3A2A6B", "DDE3EE", "FF6FB5", "FF6FB5"),
    "flea_malachite": (2, "Малахит", "1F9E7A", "D9A441", "D8F5E8", "0F4A3C", "F8B21C", "E0457B", "FFB52E"),
    "metro_stone": (3, "Камень", "8A93A8", "7CC46A", "E2E6EE", "3B4150", "C98A4A", "FFB338", "FFB338"),
    "metro_lantern": (3, "Фонари", "2F4672", "FFC94A", "FFE9B8", "18223A", "D9A441", "FF7A3D", "FFC94A"),
    "metro_mould": (3, "Плесень", "86C25A", "B06AE0", "EFF7D0", "2E4A2A", "C98A4A", "F25CA8", "B06AE0"),
    "metro_tile": (3, "Кафель", "2FA39A", "E0533D", "F5F1E6", "1E4F4B", "C8D0DE", "FFD23F", "FFB52E"),
}
BASE_KEYS = ("main", "pattern", "light", "dark", "metal", "gem")
RINGS = {"main", "pattern", "light", "metal"}  # кольца D39: основные цвета тела и металл; мелочь и лицо — ровные


def themes(zone):
    """Темы палитр зоны (1 — Свалка, 2 — Барахолка, 3 — Подземка)."""
    return [t for t, v in PALETTES.items() if v[0] == zone]


def palette(theme, **over):
    """Полная палитра темы: 6 основных цветов, оттенки, цвета лица; over — заменить любой ключ (hex)."""
    _, _, main, pattern, light, dark, metal, gem, iris = PALETTES[theme]
    base = dict(zip(BASE_KEYS, (main, pattern, light, dark, metal, gem)))
    base.update({k: v for k, v in over.items() if k in BASE_KEYS})
    p = dict(FACE, iris=iris)
    p.update(base)
    p.update({
        "mainL": lighten(base["main"], 0.2), "mainD": darken(base["main"], 0.28), "mainS": base["main"],
        "patternD": darken(base["pattern"], 0.25), "lightS": base["light"], "lightD": darken(base["light"], 0.12),
        "darkL": lighten(base["dark"], 0.2), "metalS": base["metal"], "metalL": lighten(base["metal"], 0.35),
        "rim": darken(base["metal"], 0.38), "gemL": lighten(base["gem"], 0.6), "beakD": darken(FACE["beak"], 0.22),
    })
    p["brow"] = base["dark"]  # брови — тёмный тон своей палитры (правка дизайнера)
    p.update(over)
    if "irisD" not in over:
        p["irisD"] = darken(p["iris"], 0.25)
    return p


# ── Морда ───────────────────────────────────────────────────────────────────────────────────────────────────────
# Единица — ширина глаза. Глаз: передняя плоскость белка — y = 0, центр — начало координат.


def eye(a, look=(0.0, 0.0), h=0.7, cut=0.0, round_iris=False, iris="iris", white="white", m=None):
    """Глаз (как у Сфинкса и Царя): белок (cut > 0 — восьмигранный), радужка с тёмным низом, зрачок, блик (всегда
    сверху слева — по ключевому свету), нижняя черта; look = (x, z) — куда смотрит радужка."""
    lx, lz = look
    ir = 0.31
    ih = min(ir, h / 2 - 0.03)
    with placed(a, m):
        a.prism(white, S.octagon(-0.5, 0.5, -h / 2, h / 2, cut), 0.0, 0.19, axis="y", bevel=0.04)
        shape = (S.octagon(lx - ir, lx + ir, lz - ih, lz + ih, ir * 0.3) if round_iris
                 else [(lx - ir, lz - ih), (lx + ir, lz - ih), (lx + ir, lz + ih), (lx - ir, lz + ih)])
        a.prism(iris, shape, -0.03, 0.01, axis="y", bevel=0)
        a.box(iris + "D", lx - ir * 0.98, lx + ir * 0.98, -0.036, -0.026, lz - ih * 0.98, lz - ih * 0.45, bevel=0)
        a.box("pupil", lx - ir * 0.5, lx + ir * 0.5, -0.075, -0.034, lz - ih * 0.75, lz + ih * 0.62, bevel=0)
        a.box("glint", lx - ir * 0.86, lx - ir * 0.4, -0.1, -0.07, lz + ih * 0.3, lz + ih * 0.78, bevel=0)
        lw = 0.5 - cut * 0.7  # у восьмигранного белка черта уже: не торчит за срезанные углы
        a.box("lash", -lw, lw, -0.095, -0.02, -h / 2 - 0.065, -h / 2 + 0.02, bevel=0)


def lid(a, s, h=0.7, cover=0.2, key="mainS", m=None):
    """Верхнее веко (отдельная часть, как у Сфинкса): закрывает глаз сверху на долю cover (0 — открыт, 1 — закрыт),
    по нижнему краю — тёмная стрелка с хвостиком наружу (сторона s). Верх уходит под бровь."""
    z0 = h / 2 - cover * (h + 0.04)
    with placed(a, m):
        a.box(key, -0.54, 0.54, -0.165, -0.02, z0, h / 2 + 0.22, bevel=0)
        a.box("lash", -0.58, 0.58, -0.2, -0.155, z0 - 0.02, z0 + 0.09, bevel=0)
        c = (s * 0.54, -0.18, z0 + 0.035)
        a.box("lash", *sx(s, 0.48, 0.82), -0.205, -0.16, z0, z0 + 0.08, bevel=0, matrix=C.tilt(c, "Y", -s * 26))


BROWS = {  # настроение → (наклон внутренней половины °: + — у носа выше; наружной °: + — снаружи ниже; сдвиг z)
    "calm": (-8.0, 18.0, 0.0),  # обычные: дугой, середина выше (как у Сфинкса)
    "kind": (6.0, 22.0, 0.0),  # домиком: у носа выше, снаружи ниже (добрый, как у Царя)
    "angry": (-26.0, -12.0, -0.08),  # сердитые: у носа ниже, снаружи выше
    "surprised": (-14.0, 26.0, 0.16),  # удивлённые: высоко и крутой дугой
}


def brow(a, s, mood="calm", key="brow", length=1.5, thick=0.33, m=None):
    """Тяжёлая бровь из двух брусков (как у Сфинкса и Царя): настроение — BROWS; начало координат — середина брови."""
    inner, outer, dz = BROWS[mood]
    h = length / 2
    with placed(a, m):
        a.box(key, *sx(s, -h, 0.08), -0.17, 0.0, dz - thick / 2, dz + thick / 2, bevel=0,
              matrix=C.tilt((0.0, 0.0, dz), "Y", s * inner))
        a.box(key, *sx(s, -0.08, h), -0.178, -0.008, dz - thick / 2, dz + thick / 2, bevel=0,
              matrix=C.tilt((0.0, 0.0, dz), "Y", s * outer))


def nose(a, kind="cat", key="nose", glint="noseL", m=None):
    """Нос шириной 1, передняя грань — y = −0.32…−0.36: cat — трапеция с бликом (Царь, Сфинкс); dog — крупный
    круглый с ноздрями; pig — пятачок (ключ key — обычно mainL) с двумя ноздрями."""
    with placed(a, m):
        if kind == "cat":
            a.prism(key, [(-0.5, 0.24), (0.5, 0.24), (0.28, -0.24), (-0.28, -0.24)], -0.32, 0.0, axis="y")
            a.box(glint, -0.28, 0.28, -0.35, -0.31, 0.08, 0.16, bevel=0)
        elif kind == "dog":
            a.prism(key, S.octagon(-0.5, 0.5, -0.3, 0.3, 0.18), -0.36, 0.0, axis="y")
            for s in (1, -1):
                a.box("line", *sx(s, 0.1, 0.3), -0.38, -0.34, -0.14, 0.0, bevel=0)
            a.box(glint, -0.3, 0.02, -0.385, -0.35, 0.12, 0.22, bevel=0)
        elif kind == "pig":
            a.prism(key, S.octagon(-0.5, 0.5, -0.36, 0.36, 0.2), -0.3, 0.0, axis="y")
            for s in (1, -1):
                a.prism("nose", regular_oct(s * 0.2, 0.0, 0.11), -0.33, -0.28, axis="y", bevel=0)
        else:
            raise ValueError(f"нос {kind!r}")


MOUTHS = ("smile", "open", "surprised", "sly", "grin")


def mouth(a, kind="smile", line="line", inside="mouth", tongue="tongue", tooth="tooth", m=None):
    """Рот шириной 1 на плоскости y = 0 (выступает вперёд на 0,02–0,04): smile — улыбка «W» с желобком (Царь,
    Сфинкс); open — открытый с языком; surprised — «О»; sly — хитрая ухмылка набок с кончиком языка; grin — широкая
    улыбка с зубами. Пасть-челюсть для гэга — у монстра своя (часть Jaw)."""
    w, hh = 0.033, 0.057
    with placed(a, m):
        if kind == "smile":
            a.box(line, -0.03, 0.03, -0.02, 0.005, 0.02, 0.17, bevel=0)
            for s in (1, -1):
                d = 0.003 * s
                bar(a, line, (0.0, -0.012 + d, 0.04), (s * 0.19, -0.012 + d, -0.035), w, hh)
                bar(a, line, (s * 0.17, -0.008 + d, -0.035), (s * 0.38, -0.008 + d, 0.03), w, hh)
                bar(a, line, (s * 0.4, -0.012 + d, 0.02), (s * 0.5, -0.012 + d, 0.13), w, hh)
        elif kind == "open":
            a.prism(inside, [(-0.42, 0.08), (0.42, 0.08), (0.42, -0.05), (0.26, -0.27), (-0.26, -0.27),
                             (-0.42, -0.05)], -0.02, 0.06, axis="y", bevel=0)
            a.prism(tongue, [(-0.26, -0.09), (0.26, -0.09), (0.2, -0.24), (-0.2, -0.24)], -0.035, -0.01, axis="y",
                    bevel=0)
            a.box(line, -0.46, 0.46, -0.04, -0.005, 0.07, 0.11, bevel=0)
            for s in (1, -1):
                a.box(tooth, *sx(s, 0.05, 0.16), -0.036, -0.015, -0.03, 0.075, bevel=0)
        elif kind == "surprised":
            a.prism(inside, S.octagon(-0.2, 0.2, -0.28, 0.1, 0.08), -0.02, 0.05, axis="y", bevel=0)
            a.frame(line, S.octagon(-0.25, 0.25, -0.33, 0.15, 0.1), 0.05, -0.035, -0.005, axis="y", bevel=0)
            a.prism(tongue, [(-0.13, -0.16), (0.13, -0.16), (0.1, -0.24), (-0.1, -0.24)], -0.03, -0.01, axis="y",
                    bevel=0)
        elif kind == "sly":
            bar(a, line, (-0.38, -0.012, 0.0), (0.02, -0.012, -0.055), w, hh)
            bar(a, line, (0.0, -0.009, -0.055), (0.36, -0.009, 0.035), w, hh)
            bar(a, line, (0.38, -0.012, 0.025), (0.48, -0.012, 0.16), w, hh)
            bar(a, line, (-0.42, -0.012, -0.03), (-0.37, -0.012, 0.05), w, hh)
            a.prism(tongue, S.octagon(0.1, 0.27, -0.16, -0.04, 0.04), -0.03, -0.004, axis="y", bevel=0)
        elif kind == "grin":
            a.prism(inside, [(-0.5, 0.06), (0.5, 0.06), (0.44, -0.08), (0.24, -0.21), (-0.24, -0.21),
                             (-0.44, -0.08)], -0.02, 0.06, axis="y", bevel=0)
            a.box(tooth, -0.4, 0.4, -0.034, -0.012, -0.03, 0.055, bevel=0)
            a.prism(tongue, [(-0.2, -0.1), (0.2, -0.1), (0.14, -0.19), (-0.14, -0.19)], -0.032, -0.012, axis="y",
                    bevel=0)
            a.box(line, -0.52, 0.52, -0.04, -0.008, 0.05, 0.09, bevel=0)
            for s in (1, -1):
                bar(a, line, (s * 0.48, -0.024, 0.06), (s * 0.58, -0.024, 0.16), w, hh)
        else:
            raise ValueError(f"рот {kind!r}")


def cheek(a, s, kind="blush", key="blush", m=None):
    """Щека шириной 1: blush — румянец-восьмигранник (накладка); tuft — мягкий пучок шерсти наружу (сторона s):
    четыре скруглённых комка-восьмигранника, как облачко, без острых концов (правка дизайнера: не шипы)."""
    with placed(a, m):
        if kind == "blush":
            a.prism(key, S.octagon(-0.5, 0.5, -0.3, 0.3, 0.15), -0.025, 0.01, axis="y", bevel=0)
        elif kind == "tuft":
            for x, z, r, d in ((0.16, 0.06, 0.24, 0.13), (0.4, 0.14, 0.17, 0.11), (0.44, -0.1, 0.16, 0.1),
                               (0.62, 0.02, 0.12, 0.085)):
                a.prism(key, regular_oct(s * x, z, r), -d, d, axis="y", bevel=0.02)
        else:
            raise ValueError(f"щека {kind!r}")


class FaceLayout:
    """Раскладка морды на передней плоскости головы (числа Царя-магнита по умолчанию, в единицах головы).
    front — y передней плоскости белков; eye = (|x|, z) центра глаза; eye_w — ширина глаза; остальное — сдвиги."""

    def __init__(self, front=-2.19, eye=(0.38, 3.19), eye_w=0.48, eye_h=0.7, brow=(0.04, 0.36), nose=(2.92, 0.5),
                 nose_y=-2.44, mouth=(2.62, 1.06), mouth_y=-2.52, cheek=(0.62, 2.74, 0.34), cheek_y=-2.24):
        self.front, self.eye_xz, self.w, self.h = front, eye, eye_w, eye_h
        self.brow_d, self.nose_zw, self.nose_y = brow, nose, nose_y
        self.mouth_zw, self.mouth_y, self.cheek_xzw, self.cheek_y = mouth, mouth_y, cheek, cheek_y

    def eye(self, s):
        x, z = self.eye_xz
        return at(s * x, self.front, z, k=self.w)

    def brow(self, s):
        x, z = self.eye_xz
        dx, dz = self.brow_d
        return at(s * (x + dx), self.front - 0.1 * self.w, z + dz, k=self.w)

    def nose(self):
        z, w = self.nose_zw
        return at(0.0, self.nose_y, z, k=w)

    def mouth(self):
        z, w = self.mouth_zw
        return at(0.0, self.mouth_y, z, k=w)

    def cheek(self, s):
        x, z, w = self.cheek_xzw
        return at(s * x, self.cheek_y, z, k=w)


# ── Лапы ───────────────────────────────────────────────────────────────────────────────────────────────────────
# Оси стопы: щиколотка — начало координат, подошва внизу, носок к −y; ширина лапы — 1. Суставы — в d39_limbs.limb
# (звенья заходят друг в друга, без дисков); здесь — только стопа.

PAW_SOLE = {"cat": -0.29, "dog": -0.29, "hoof": -0.44, "bird": -0.3, "lizard": -0.3, "column": -0.52}


def paw_cat(a, toes=4, claws=False, key="main", toe="mainL", groove="mainD", pad="pad", claw="claw", m=None):
    """Мягкая лапа (Царь-магнит, Сфинкс): крупное основание, светлые пальцы со скруглённым носком и ложбинками,
    розовые подушечки под пальцами (видны спереди и на бегу) и под пяткой; claws — собачьи когти на носках."""
    W = 0.96  # лапа Царя-магнита; набор — в ширине 1
    with placed(a, (m if m is not None else Matrix.Identity(4)) @ Matrix.Scale(1.0 / W, 4)):
        z0, hw = -0.28, W / 2
        a.box(key, -hw, hw, -0.5, 0.3, z0 + 0.03, 0.06)  # основание
        a.box(key, -hw * 0.84, hw * 0.84, -0.4, 0.22, 0.0, 0.16)  # подъём
        step, top = W / toes, 0.3
        yb, yf = -0.36, -0.84
        for i in range(toes):
            x0, x1 = -hw + i * step + 0.018, -hw + (i + 1) * step - 0.018
            k = abs(i - (toes - 1) / 2)  # крайние пальцы чуть короче
            f = yf + k * 0.05
            a.prism(toe, [(z0 + 0.06, yb), (z0 + 0.06, f + 0.08), (z0 + 0.13, f), (z0 + top * 0.78, f + 0.02),
                          (z0 + top, f + 0.16), (z0 + top, yb)], x0, x1, axis="x")
            xm = (x0 + x1) / 2
            a.box(pad, xm - step * 0.32, xm + step * 0.32, f + 0.04, f + 0.26, z0 - 0.005, z0 + 0.075, bevel=0.012)
            if claws:
                a.prism(claw, [(z0 + 0.07, f + 0.06), (z0 + 0.2, f + 0.03), (z0 + 0.09, f - 0.11)],
                        xm - step * 0.17, xm + step * 0.17, axis="x", bevel=0)
        a.box(groove, -hw + 0.04, hw - 0.04, yb + 0.02, yf + 0.14, z0 + 0.065, z0 + top * 0.86, bevel=0)
        a.box(pad, -hw * 0.62, hw * 0.62, -0.36, 0.2, z0 - 0.005, z0 + 0.04, bevel=0.012)


def hoof(a, cloven=True, key="dark", fur="mainL", sole="darkL", band=None, m=None):
    """Копыто (правка дизайнера: раздвоенное, не «барабан»): две половинки со щелью между ними; стенка копыта скошена
    вперёд, носок скруглён ступенью, подошва светлее; над копытом — венчик шерсти двумя ступенями и прядь сзади;
    cloven=False — цельное копыто (лошадь). band — металлическое кольцо на венчике (ключ) или None."""
    wall = [(-0.42, -0.58), (-0.42, 0.3), (0.0, 0.22), (0.0, -0.3)]  # бок (z, y): стенка скошена вперёд
    inner = [(-0.42, -0.5), (-0.42, 0.26), (-0.04, 0.18), (-0.04, -0.26)]  # скруглённый край половинки
    sides = ((1, 0.05), (-1, 0.05)) if cloven else ((1, -0.47),)
    with placed(a, m):
        for s, x_in in sides:  # половинка: середина — полный бок, края — скруглённый профиль
            a.prism(key, wall, *sx(s, x_in + 0.035, 0.4), axis="x")
            a.prism(key, inner, *sx(s, 0.4, 0.47), axis="x")
            a.prism(key, inner, *sx(s, x_in, x_in + 0.035), axis="x")
            a.prism(sole, [(-0.445, -0.52), (-0.445, 0.26), (-0.4, 0.26), (-0.4, -0.52)], *sx(s, x_in + 0.03, 0.44),
                    axis="x", bevel=0)
        oct_z(a, key + "L", -0.44, 0.44, -0.34, 0.26, 0.14, -0.06, 0.02, bevel=0)  # венчик копыта
        oct_z(a, fur, -0.38, 0.38, -0.3, 0.26, 0.13, 0.0, 0.16)
        oct_z(a, fur, -0.32, 0.32, -0.25, 0.24, 0.11, 0.14, 0.3)
        a.prism(fur, [(-0.16, 0.12), (0.16, 0.12), (0.0, -0.16)], 0.26, 0.34, axis="y")  # прядь щётки сзади
        if band:
            oct_z(a, band, -0.35, 0.35, -0.28, 0.27, 0.12, 0.18, 0.26, bevel=0)


def bird_foot(a, key="beak", stripe="beakD", claw="claw", m=None):
    """Птичья лапа: узел, три пальца вперёд веером и один назад; пальцы двумя звеньями ступенькой (без дисков),
    поперечные щитки, когти-клинья."""
    with placed(a, m):
        oct_z(a, key, -0.27, 0.27, -0.26, 0.24, 0.09, -0.28, -0.02)  # узел под толстой голенью (×1,5)
        for yaw in (-28.0, 0.0, 28.0):
            r = Matrix.Rotation(math.radians(yaw), 4, "Z")
            a.box(key, -0.09, 0.09, -0.52, -0.05, -0.3, -0.15, matrix=r)
            a.box(key, -0.072, 0.072, -0.74, -0.48, -0.3, -0.18, matrix=r)
            for y0 in (-0.36, -0.64):
                a.box(stripe, -0.095, 0.095, y0, y0 + 0.05, -0.295, -0.135 if y0 > -0.5 else -0.165, bevel=0,
                      matrix=r)
            a.prism(claw, [(-0.3, -0.72), (-0.195, -0.72), (-0.27, -0.88)], -0.05, 0.05, axis="x", bevel=0,
                    matrix=r)
        a.box(key, -0.08, 0.08, 0.05, 0.38, -0.3, -0.17)
        a.prism(claw, [(-0.3, 0.36), (-0.205, 0.36), (-0.28, 0.5)], -0.045, 0.045, axis="x", bevel=0)


def lizard_foot(a, key="main", toe="mainL", claw="claw", scale="pattern", m=None):
    """Лапа ящера: широкая ладонь, четыре длинных пальца веером с круглыми подушечками на концах, светлые когти,
    ряд чешуек сверху."""
    with placed(a, m):
        oct_z(a, key, -0.4, 0.4, -0.42, 0.22, 0.14, -0.3, -0.06)
        oct_z(a, key, -0.3, 0.3, -0.3, 0.18, 0.1, -0.08, 0.1)
        for yaw in (-42.0, -14.0, 14.0, 42.0):
            r = C.tilt((0.0, -0.2, 0.0), "Z", yaw)
            a.box(toe, -0.07, 0.07, -0.78, -0.3, -0.3, -0.18, matrix=r)
            oct_z(a, toe, -0.1, 0.1, -0.9, -0.7, 0.06, -0.3, -0.15, matrix=r)
            a.prism(claw, [(-0.28, -0.88), (-0.19, -0.88), (-0.26, -1.0)], -0.04, 0.04, axis="x", bevel=0,
                    matrix=r)
        for x in (-0.22, 0.0, 0.22):
            a.box(scale, x - 0.07, x + 0.07, -0.4, -0.32, -0.075, -0.045, bevel=0)


def column_foot(a, key="main", nail="claw", sole="mainL", nails=3, m=None):
    """Нога-колонна (мамонт, голем): круглый широкий низ двумя ярусами (16 граней), светлая подошва и nails (3–4)
    отдельных крупных ногтей по переднему краю (правка дизайнера: ногти вместо бахромы)."""
    with placed(a, m):
        C.disc(a, key, 0.0, 0.0, 0.52, -0.5, -0.2, n=16)
        C.disc(a, key, 0.0, 0.0, 0.46, -0.21, 0.08, n=16)
        C.disc(a, sole, 0.0, 0.0, 0.49, -0.525, -0.49, n=16, bevel=0)
        spread = 30.0 if nails == 4 else 38.0
        for i in range(nails):
            yaw = (i - (nails - 1) / 2) * spread
            r = Matrix.Rotation(math.radians(yaw), 4, "Z")
            a.prism(nail, [(-0.15, -0.5), (0.15, -0.5), (0.15, -0.41), (0.09, -0.35), (-0.09, -0.35),
                           (-0.15, -0.41)], -0.56, -0.47, axis="y", matrix=r)  # широкий низкий ноготь-полумесяц


PAWS = {"cat": paw_cat, "dog": lambda a, **kw: paw_cat(a, claws=True, **kw), "hoof": hoof, "bird": bird_foot,
        "lizard": lizard_foot, "column": column_foot}


# ── Украшения ───────────────────────────────────────────────────────────────────────────────────────────────────


def stone(a, x, y, z, r, key="gem", glint="gemL"):
    """Камень на грани (лицом к −y, грань — y): восьмигранник с бликом (Царь-магнит)."""
    a.prism(key, regular_oct(x, z, r), y - 0.035, y, axis="y", bevel=0)
    a.prism(glint, regular_oct(x - r * 0.3, z + r * 0.3, r * 0.32), y - 0.047, y - 0.035, axis="y", bevel=0)


GEM_CUTS = ("oct", "drop", "diamond")


def gem(a, r=0.1, cut="oct", setting="metalS", rim="rim", key="gem", glint="gemL", m=None):
    """Самоцвет лицом к −y (передняя грань оправы — y = 0): огранка oct / drop (капля) / diamond (ромб), блик,
    оправа металла с тёмным кантом (setting=None — без оправы)."""
    if cut == "oct":
        shape = regular_oct(0.0, 0.0, r)
    elif cut == "drop":
        shape = [(0.0, -1.3 * r), (0.7 * r, -0.5 * r), (0.8 * r, 0.2 * r), (0.45 * r, 0.75 * r), (-0.45 * r, 0.75 * r),
                 (-0.8 * r, 0.2 * r), (-0.7 * r, -0.5 * r)]
    elif cut == "diamond":
        shape = [(0.0, 1.25 * r), (0.85 * r, 0.0), (0.0, -1.25 * r), (-0.85 * r, 0.0)]
    else:
        raise ValueError(f"огранка {cut!r}")
    with placed(a, m):
        if setting:
            a.prism(setting, scaled(shape, 1.4), 0.0, r * 0.6, axis="y")
            a.frame(rim, scaled(shape, 1.5), r * 0.16, -r * 0.1, r * 0.2, axis="y", bevel=0)
        a.prism(key, shape, -r * 0.4, 0.02, axis="y", bevel=0)
        a.prism(glint, regular_oct(-r * 0.3, r * 0.3, r * 0.3), -r * 0.52, -r * 0.38, axis="y", bevel=0)


NUTS = [(0.0, -0.44, 0.24), (0.36, -0.34, 0.18), (-0.36, -0.34, 0.18), (0.56, 0.02, 0.16), (-0.56, 0.02, 0.16)]


def crown(a, kind="nuts", rx=0.6, ry=0.48, spread=0.0, key="metalS", rim="rim", gem_key="gem", m=None):
    """Корона-обруч (низ обруча — z = 0, центр головы — начало координат): nuts — пять гаек ребром с камнями (Царь;
    spread — гэг: гайки взлетают); points — семь ступенчатых зубцов с камнями (старше спереди)."""
    cut = 0.22 * rx / 0.6
    with placed(a, m):
        a.frame(key, S.octagon(-rx, rx, -ry, ry, cut), 0.13, 0.0, 0.18, axis="z")
        a.frame(rim, S.octagon(-rx - 0.02, rx + 0.02, -ry - 0.02, ry + 0.02, cut + 0.005), 0.04, 0.02, 0.06,
                axis="z", bevel=0)
        if kind == "nuts":
            for x, y, r in NUTS:
                x, y = x * rx / 0.6, y * ry / 0.48
                rad = Vector((x, y, 0.0))
                face = math.degrees(math.atan2(rad.x, -rad.y))
                lift = 0.24 * spread * (1.0 + abs(x))
                c = Vector((x, y, 0.18 + r * 0.92 + lift)) + rad.normalized() * 0.18 * spread
                mm = Matrix.Translation(c) @ Matrix.Rotation(math.radians(face), 4, "Z") @ Matrix.Rotation(
                    math.radians(90.0), 4, "X")
                C.disc(a, key, 0.0, 0.0, r, -0.06, 0.06, n=6, bevel=0.012, matrix=mm)
                C.disc(a, rim, 0.0, 0.0, r * 0.55, -0.075, 0.075, n=6, bevel=0, matrix=mm)
                C.disc(a, gem_key, 0.0, 0.0, r * 0.42, -0.09, 0.09, n=8, bevel=0, matrix=mm)
                C.disc(a, gem_key + "L", -r * 0.12, r * 0.12, r * 0.14, 0.09, 0.1, n=6, bevel=0, matrix=mm)
        elif kind == "points":
            for deg, hgt in ((0.0, 0.46), (30.0, 0.36), (-30.0, 0.36), (60.0, 0.28), (-60.0, 0.28), (90.0, 0.22),
                             (-90.0, 0.22)):
                t = math.radians(deg)
                p = Vector((rx * math.sin(t), -ry * math.cos(t), 0.0)) * 0.9
                lift = 0.2 * spread * (1.0 + hgt)
                mm = Matrix.Translation(p + Vector((0.0, 0.0, lift))) @ Matrix.Rotation(t, 4, "Z")
                w = 0.12
                a.prism(key, [(-w, 0.1), (w, 0.1), (w, 0.1 + hgt * 0.5), (0.0, 0.1 + hgt), (-w, 0.1 + hgt * 0.5)],
                        -0.035, 0.035, axis="y", matrix=mm)
                a.prism(gem_key, regular_oct(0.0, 0.1 + hgt * 0.42, 0.05), -0.055, -0.03, axis="y", bevel=0,
                        matrix=mm)
        else:
            raise ValueError(f"корона {kind!r}")


def circlet(a, rx=0.62, ry=0.5, key="metalS", rim="rim", gem_key="gem", m=None):
    """Обруч с камнями (низ — z = 0): тонкое кольцо, спереди крупный самоцвет в оправе, по бокам два малых."""
    with placed(a, m):
        a.frame(key, S.octagon(-rx, rx, -ry, ry, 0.2 * rx / 0.62), 0.07, 0.0, 0.1, axis="z")
        gem(a, 0.11, "drop", key, rim, gem_key, gem_key + "L", m=at(0.0, -ry - 0.01, 0.1, roll=180.0))
        for s in (1, -1):
            t = math.radians(s * 38.0)
            gem(a, 0.06, "oct", key, rim, gem_key, gem_key + "L",
                m=at(rx * math.sin(t) * 0.97, -ry * math.cos(t) * 0.97, 0.05, yaw=s * 38.0))


def bib(a, pendant="gem", key="metalS", rim="rim", gem_key="gem", charm=("main", "metalL"), m=None):
    """Нагрудник-щит (Царь-магнит): кант, три камня; подвеска pendant: gem — капля в оправе, horseshoe — подкова
    магнита (charm — цвет дуги и полюсов), None — без подвески. Начало координат — середина щита, лицо — к −y."""
    with placed(a, m):
        a.prism(key, [(-0.5, 0.32), (0.5, 0.32), (0.5, -0.02), (0.0, -0.32), (-0.5, -0.02)], -0.19, 0.19, axis="y")
        a.frame(rim, [(-0.54, 0.36), (0.54, 0.36), (0.54, -0.01), (0.0, -0.37), (-0.54, -0.01)], 0.06, -0.21, -0.16,
                axis="y", bevel=0)
        stone(a, 0.0, -0.21, 0.08, 0.11, gem_key, gem_key + "L")
        for s in (1, -1):
            stone(a, s * 0.3, -0.2, 0.16, 0.07, gem_key, gem_key + "L")
        if pendant == "horseshoe":
            arc, pole = charm
            a.box(rim, -0.04, 0.04, -0.16, -0.1, -0.42, -0.28, bevel=0)
            for s in (1, -1):
                a.box(arc, *sx(s, 0.08, 0.21), -0.25, -0.11, -0.62, -0.42, bevel=0.015)
                a.box(pole, *sx(s, 0.07, 0.22), -0.26, -0.1, -0.42, -0.34, bevel=0.012)
            a.prism(arc, [(-0.21, -0.57), (-0.21, -0.64), (-0.13, -0.71), (0.13, -0.71), (0.21, -0.64), (0.21, -0.57)],
                    -0.25, -0.11, axis="y", bevel=0.012)
        elif pendant == "gem":
            a.box(rim, -0.035, 0.035, -0.16, -0.1, -0.44, -0.28, bevel=0)
            gem(a, 0.1, "drop", key, rim, gem_key, gem_key + "L", m=at(0.0, -0.2, -0.54))


def cuff(a, r=0.43, h=0.24, key="metal", rim="rim", gem_key="gem", m=None):
    """Манжета на запястье (Царь-магнит; кольцо вокруг z, низ — z = 0): два тёмных канта, три камня спереди,
    камни по бокам."""
    d = r * 0.82
    with placed(a, m):
        oct_z(a, key, -r, r, -d, d, r * 0.28, 0.0, h)
        for z0, z1 in ((0.083, 0.23), (0.79, 0.937)):
            oct_z(a, rim, -r - 0.015, r + 0.015, -d - 0.015, d + 0.015, r * 0.29, h * z0, h * z1, bevel=0)
        for x in (-0.51 * r, 0.0, 0.51 * r):
            stone(a, x, -d, h * 0.5, 0.14 * r, gem_key, gem_key + "L")
        for s in (1, -1):
            a.box(gem_key, *sx(s, r, r + 0.035), -0.21 * r, 0.21 * r, h * 0.29, h * 0.71, bevel=0)


def belt(a, hw=0.96, hd=0.72, h=0.28, key="metal", rim="rim", gem_key="gem", buckle=True, m=None):
    """Пояс вокруг тела (тело вдоль y, кольцо вокруг оси y; для стоячего тела — at(pitch=90)): кант по краям,
    камни по бокам, пряжка с камнем сверху (Царь-магнит)."""
    cut = 0.2 * hw / 0.96
    with placed(a, m):
        oct_y(a, key, -hw, hw, -hd, hd, cut, -h / 2, h / 2)
        for y0 in (-h / 2 - 0.02, h / 2 - 0.03):
            oct_y(a, rim, -hw - 0.015, hw + 0.015, -hd - 0.015, hd + 0.015, cut + 0.005, y0, y0 + 0.05, bevel=0)
        for s in (1, -1):
            for z in (-0.3 * hd / 0.72, 0.2 * hd / 0.72):
                a.box(gem_key, *sx(s, hw - 0.005, hw + 0.03), -0.07, 0.07, z - 0.08, z + 0.08, bevel=0)
                a.box(gem_key + "L", *sx(s, hw + 0.025, hw + 0.038), -0.06, -0.01, z + 0.02, z + 0.07, bevel=0)
        if buckle:
            oct_z(a, key + "S" if not key.endswith("S") else key, -0.3, 0.3, -0.24, 0.24, 0.12, hd - 0.06, hd + 0.06)
            oct_z(a, rim, -0.32, 0.32, -0.26, 0.26, 0.13, hd - 0.08, hd - 0.04, bevel=0)
            oct_z(a, gem_key, -0.17, 0.17, -0.15, 0.15, 0.07, hd + 0.06, hd + 0.11, bevel=0)
            oct_z(a, gem_key + "L", -0.09, 0.02, -0.11, -0.02, 0.03, hd + 0.11, hd + 0.125, bevel=0)


def tail_ring(a, r=0.21, h=0.24, key="metalS", gem_key="gem", m=None):
    """Кольцо на хвост (вокруг z, середина — z = 0) с четырьмя камнями (Царь-магнит)."""
    with placed(a, m):
        oct_z(a, key, -r, r, -r, r, r * 0.43, -h / 2, h / 2)
        for k in range(4):
            t = math.pi / 2 * k
            p = Vector((math.cos(t) * (r + 0.005), math.sin(t) * (r + 0.005), 0.0))
            a.box(gem_key, p.x - 0.06, p.x + 0.06, p.y - 0.06, p.y + 0.06, -0.06, 0.06, bevel=0)


def ray(a, key, tip, w, ln, th, matrix, rib=None):
    """Луч гривы или веера (как слой платка Сфинкса): ровный «лепесток» в плоскости x–z от основания (0) к кончику
    (+z, длина ln), ширина w, толщина th по y; кончик tip — свой цвет; rib — гребень спереди."""
    h = th / 2
    shape = [(-w / 2, 0.0), (w / 2, 0.0), (w * 0.55, ln * 0.5), (w * 0.3, ln * 0.85), (0.0, ln),
             (-w * 0.3, ln * 0.85), (-w * 0.55, ln * 0.5)]
    a.prism(key, shape, -h, h, axis="y", matrix=matrix)
    k = 1.05  # кончик чуть шире и толще: без совпадающих граней
    a.prism(tip, [(-w * 0.37 * k, ln * 0.76), (w * 0.37 * k, ln * 0.76), (w * 0.3 * k, ln * 0.86), (0.0, ln + 0.02),
                  (-w * 0.3 * k, ln * 0.86)], -h - 0.015, h + 0.015, axis="y", matrix=matrix)
    if rib:
        a.prism(rib, [(-w * 0.2, 0.0), (w * 0.2, 0.0), (w * 0.26, ln * 0.36), (0.0, ln * 0.6), (-w * 0.26, ln * 0.36)],
                -h - 0.035, -h + 0.02, axis="y", bevel=0, matrix=matrix)


# слой веера: (y, толщина, r0, длина, ширина, лучей, сдвиг в шагах, без низа °, отклонение назад °, кончик, сужение)
FAN_TSAR = [  # два слоя: короткие лучи с камнем и длинные с золотом через один — спереди ровное «солнце»
    (0.0, 0.22, 0.74, 0.56, 0.38, 12, 0.0, 44.0, 0.0, "gem", 0.0),
    (0.3, 0.3, 0.76, 0.98, 0.44, 12, 0.5, 30.0, 0.0, "metalS", 0.0),
]

def ray_fan(a, layers=FAN_TSAR, grow=1.0, sq=0.9, keys=("dark", "darkL"), ribs=None, m=None):
    """Веер лучей вокруг центра (грива, воротник, кисть): слои спереди назад, лучи ровные и одной длины (сужение —
    насколько короче лучи у низа), соседние слои сдвинуты на полшага — спереди читается солнце из ровных лучей;
    grow > 1 — гэг: лучи длиннее и встают дыбом (меньше отогнуты назад); ribs — гребни по слоям (True/False; по
    умолчанию у всех). Центр — начало координат, лицо — к −y."""
    rise = min(max((grow - 1.0) / 0.2, 0.0), 1.0)
    key, keyL = keys
    with placed(a, m):
        for i, (yc, th, r0, ln, w, n, shift, gap, back, tip, taper) in enumerate(layers):
            for k in range(n):
                ang = 2 * math.pi * (k + shift) / n + math.pi / 2  # луч k = 0 — ровно вверх
                off = abs(math.degrees(math.atan2(math.sin(ang), math.cos(ang))) + 90.0)  # от низа, °
                off = min(off, 360.0 - off)
                if off < gap:
                    continue  # под подбородком лучей нет: видны морда и грудь
                g = grow * (1.0 - taper + taper * min((off - gap) / 60.0, 1.0))
                base = Vector((math.cos(ang) * r0, yc, math.sin(ang) * r0 * sq))
                tangent = Vector((-math.sin(ang), 0.0, math.cos(ang)))  # поворот вокруг неё уводит кончик назад
                mm = (Matrix.Translation(base) @ Matrix.Rotation(math.radians(back * (1.0 - 0.7 * rise)), 4, tangent)
                      @ Matrix.Rotation(math.radians(90.0 - math.degrees(ang)), 4, "Y"))
                body, rib = (key, keyL) if i % 2 == 0 else (keyL, key)
                ray(a, body, tip, w, ln * g, th, mm, rib=rib if ribs is None or ribs[i] else None)


# ── Узоры ───────────────────────────────────────────────────────────────────────────────────────────────────────
# Накладки в плоскости x–z, лицом к −y: основа — y = 0, накладка выступает на t и утоплена на 0,015 (как молнии
# Царя). На бок тела — at(x=±полуширина, yaw=∓90).

BOLT = [(0.22, 0.5), (-0.1, 0.5), (0.06, 0.12), (-0.26, 0.12), (0.14, -0.5), (0.02, -0.06), (0.22, -0.06)]


def bolt(a, key="pattern", size=1.0, flip=1, t=0.025, m=None):
    """Магнитная молния-зигзаг (Царь-магнит) высотой size."""
    with placed(a, m):
        a.extrude(key, [(flip * u * size, v * size) for u, v in BOLT], -t, 0.015, axis="y")


def stripes(a, key="pattern", w=1.0, h=1.0, n=3, slant=0.0, t=0.025, m=None):
    """Ровные полосы одной ширины (правка дизайнера: не клинья): n полос через равный промежуток на ширине w,
    slant — наклон (сдвиг верха относительно низа в долях h)."""
    sw = w / (2 * n)
    sk = slant * h
    with placed(a, m):
        for i in range(n):
            xc = -w / 2 + w * (i + 0.5) / n
            a.prism(key, [(xc - sw / 2 - sk / 2, -h / 2), (xc + sw / 2 - sk / 2, -h / 2), (xc + sw / 2 + sk / 2, h / 2),
                          (xc - sw / 2 + sk / 2, h / 2)], -t, 0.015, axis="y", bevel=0)


def rows(a, key="pattern", w=1.0, h=1.0, nx=4, ny=3, r=0.08, alt=None, t=0.025, m=None):
    """Ряды точек-восьмигранников в шахматном порядке (заклёпки, чешуя); alt — цвет каждого второго ряда."""
    with placed(a, m):
        for j in range(ny):
            z = h / 2 - h * (j + 0.5) / ny
            off = 0.5 if j % 2 else 0.0
            for i in range(nx - (1 if j % 2 else 0)):
                x = -w / 2 + w * (i + 0.5 + off) / nx
                a.prism(alt if alt and j % 2 else key, regular_oct(x, z, r), -t, 0.015, axis="y", bevel=0)


def spots(a, key="pattern", w=1.0, h=1.0, n=6, seed=3, ring=None, t=0.025, m=None):
    """Пятна разного размера (детерминированно по seed); ring — цвет каймы вокруг пятна (как у леопарда)."""
    state = [seed * 7919 + 17]

    def rnd():
        state[0] = (state[0] * 1103515245 + 12345) % 2147483648
        return state[0] / 2147483648

    placed_spots = []
    for _ in range(n * 30):
        if len(placed_spots) >= n:
            break
        r = (0.06 + rnd() * 0.08) * max(w, h)
        x, z = (rnd() - 0.5) * (w - 2 * r), (rnd() - 0.5) * (h - 2 * r)
        if all(math.hypot(x - px, z - pz) > r + pr + 0.03 for px, pz, pr in placed_spots):
            placed_spots.append((x, z, r))
    with placed(a, m):
        for x, z, r in placed_spots:
            ky = 0.7 + 0.3 * ((x * 13.7 + z * 7.1) % 1.0)
            if ring:
                a.prism(ring, S.octagon(x - r * 1.25, x + r * 1.25, z - r * ky * 1.25, z + r * ky * 1.25, r * 0.45),
                        -t * 0.6, 0.015, axis="y", bevel=0)
            a.prism(key, S.octagon(x - r, x + r, z - r * ky, z + r * ky, r * 0.4), -t, 0.012, axis="y", bevel=0)


def edge(a, keys=("metal", "pattern"), length=2.0, h=0.16, t=0.04, rim="rim", m=None):
    """Кромка D39 (правка дизайнера: сплошная, не ряд кубиков): тёмная основа, на ней сплошная полоса металла с
    фасками сверху и снизу и тонкая светлая жилка посередине — край платка, попоны, воротника."""
    with placed(a, m):
        a.prism(rim, [(-h / 2 - 0.035, 0.015), (h / 2 + 0.035, 0.015), (h / 2 + 0.035, -t * 0.45),
                      (-h / 2 - 0.035, -t * 0.45)], -length / 2 - 0.02, length / 2 + 0.02, axis="x", bevel=0)
        a.prism(keys[0], [(-h / 2, -t * 0.4), (h / 2, -t * 0.4), (h / 2 - 0.035, -t - 0.02),
                          (-h / 2 + 0.035, -t - 0.02)], -length / 2, length / 2, axis="x", bevel=0)
        a.prism(keys[1], [(-0.022, -t - 0.012), (0.022, -t - 0.012), (0.016, -t - 0.04), (-0.016, -t - 0.04)],
                -length / 2 + 0.03, length / 2 - 0.03, axis="x", bevel=0)


PATTERNS = {"bolt": bolt, "stripes": stripes, "rows": rows, "spots": spots, "edge": edge}
