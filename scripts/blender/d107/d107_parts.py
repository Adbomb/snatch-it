"""D107: общие детали монстров первого выпуска — одно семейство глаз и крупные массы со скосами.

Что делает: помощники для модулей видов `scripts/blender/d107/<вид>.py` поверх построителя T (D99):
- `mass` — крупная масса (грудь, круп, голова): блок с крупной фаской, сечение почти восьмиугольник — «скосы как у
  кристальной черепахи», без коробок (правка дизайнера 2026-12-13, остановка 1 п. 8);
- `octo` — восьмиугольная пластина (основа глаза, зрачка, блика, кабошона);
- `reye` — круглый ступенчатый глаз с бликом (семейство глаз D107, образец — Owl Panther; правка п. 7): тёмная
  обводка → белок → радужка двумя ступенями (тёмный край, светлая середина) → зрачок → большой блик сверху и малый
  снизу. У вида своя форма в семействе: овал (sy), веко сверху (lid), наклон (tilt), взгляд (look).
- `FLEA` — темы палитр Барахолки (как `pilot/boss_kit.PALETTES`) и `pal()` — ключ цвета в формате d107_kit.

Импорт в модуле вида: `from d107_parts import mass, octo, reye, pal, FLEA` (d107_kit кладёт свою папку в sys.path).
Зависит от: pilot/turnaround_blockout.py (T, basis), Blender (mathutils).
"""

import math

from mathutils import Euler, Vector
from turnaround_blockout import basis

# ── Палитры Барахолки (тема старых вещей) ──────────────────────────────────────────────────────────────────────
# тема → основной, узор, светлый, тёмный, металл, самоцвет, радужка (как boss_kit.PALETTES зоны 2)
FLEA = {
    "flea_brass": dict(main="D9A441", pattern="8A2E44", light="FFF1D0", dark="5A3B22", metal="E4EAF2", gem="2FBF71",
                       iris="2FBF71"),
    "flea_velvet": dict(main="8E2448", pattern="F8B21C", light="FFD6E0", dark="3E1028", metal="D9A441", gem="5C7CFA",
                        iris="5C7CFA"),
    "flea_crystal": dict(main="9B7BEA", pattern="6FE6F2", light="F1ECFF", dark="3A2A6B", metal="DDE3EE",
                         gem="FF6FB5", iris="FF6FB5"),
    "flea_malachite": dict(main="1F9E7A", pattern="D9A441", light="D8F5E8", dark="0F4A3C", metal="F8B21C",
                           gem="E0457B", iris="FFB52E"),
}
# лицо — общее для всех (boss_kit.FACE): белок, радужка по умолчанию — янтарь, зрачок, блик, рот, язык, нос
FACE = {"white": "F7F5FF", "iris": "FFB52E", "pupil": "2A1610", "shine": "FFFFFF", "mouth": "5A1626",
        "tongue": "F07A8C", "nose": "4A1E2A", "claw": "FFF4E0", "socket": "2A1414"}


def pal(hexc, surf="block", glow=0.0):
    """Ключ палитры для d107_kit: (цвет, поверхность, свечение). Поверхность: ring — кольца D39 + блоки оттенков
    (основные цвета тела и металл), block — только блоки, flat — ровный (лицо, мелочь)."""
    return (hexc.lstrip("#").upper(), surf, glow)


def _lerp(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "".join(f"{round(int(a[i:i + 2], 16) + (int(b[i:i + 2], 16) - int(a[i:i + 2], 16)) * t):02X}"
                   for i in (0, 2, 4))


def lighten(hexc, t):
    return _lerp(hexc, "FFFFFF", t)


def darken(hexc, t):
    return _lerp(hexc, "000000", t)


# ── Формы ──────────────────────────────────────────────────────────────────────────────────────────────────────

def mass(b, c, s, ch=None, rx=0.0, ry=0.0, rz=0.0, mat="body"):
    """Крупная масса: блок размером s с крупной фаской ch (по умолчанию 0.24 меньшей стороны) — сечение почти
    восьмиугольник; поворот rx, ry, rz в градусах вокруг центра c."""
    ch = min(s) * 0.24 if ch is None else ch
    tmp = b._cube(s, ch)
    rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix()
    for v in tmp.verts:
        v.co = rot @ v.co + Vector(c)
    for f in tmp.faces:
        f.tag = False  # фаски — тем же цветом (без «~E»): масса читается целиком
    b._merge(tmp, mat)


def octo_pts(c, n, r, up=None, sx=1.0, sy=1.0, off=(0.0, 0.0), tilt=0.0):
    """Восемь точек восьмиугольника радиуса r в плоскости с нормалью n; sx, sy — растяжение, off — сдвиг (u, v),
    tilt — поворот в плоскости, градусы."""
    c = Vector(c)
    u, v, n = basis(n, up)
    c = c + u * off[0] + v * off[1]
    t = math.radians(tilt)
    pts = []
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        x, y = math.cos(a) * r * sx, math.sin(a) * r * sy
        x, y = x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)
        pts.append(c + u * x + v * y)
    return pts


def octo(b, c, n, r, t, mat, up=None, sx=1.0, sy=1.0, off=(0.0, 0.0), tilt=0.0):
    """Восьмиугольная пластина толщиной t (глаз, зрачок, блик, кабошон)."""
    b.plate(octo_pts(c, n, r, up, sx, sy, off, tilt), t=t, mat=mat)


def reye(b, c, n, r, side=1, sy=1.0, look=(0.25, 0.0), lid=0.0, lid_mat="body", tilt=0.0, iris=0.62, pupil=0.32,
         keys=None):
    """Круглый ступенчатый глаз с бликом — семейство глаз D107.

    c — центр, n — куда смотрит глаз (наружу от головы), r — радиус, side — сторона морды (+1 — левый бок, +x;
    −1 — правый): look[0] > 0 сдвигает радужку к носу (оба глаза смотрят вперёд — азартно), look[1] > 0 — вверх.
    sy — овал (по высоте), tilt — наклон в плоскости глаза (наружный угол вверх при tilt > 0 на левом глазу),
    lid — веко сверху: доля высоты, закрытая пластиной цвета lid_mat по контуру обводки (0 — нет, 0.2 — прищур;
    веко ровное — не злое). Нижнего века нет: щёки и нижние веки — в модуле вида.
    iris, pupil — доли радиуса. keys — замена ключей цвета {"socket", "white", "iris", "irisD", "pupil", "shine"}."""
    k = {"socket": "socket", "white": "white", "iris": "iris", "irisD": "irisD", "pupil": "pupil", "shine": "shine"}
    k.update(keys or {})
    c = Vector(c)
    u, v, n = basis(n)
    scr = -u  # блик — всегда сверху слева на кадре (по ключевому свету), у обоих глаз одинаково
    if u.x * side > 0:
        u = -u  # u — к носу
    b.eyes.append((c.copy(), b.part))
    tl = tilt * side
    lx, lz = look[0] * r * (1 - iris), look[1] * r * (1 - iris) * sy
    octo(b, c, n, r * 1.14, 0.12, k["socket"], sx=1.0, sy=sy, tilt=tl)  # тёмная обводка
    octo(b, c + n * 0.06, n, r, 0.1, k["white"], sy=sy, tilt=tl)  # белок
    ci = c + n * 0.11 + u * lx + v * lz
    octo(b, ci, n, r * iris, 0.08, k["irisD"], sy=min(sy, 1.0) * 1.02)  # радужка: тёмный край
    octo(b, ci + n * 0.03 + v * (-r * iris * 0.12), n, r * iris * 0.74, 0.07, k["iris"])  # светлая середина ниже
    octo(b, ci + n * 0.07, n, r * pupil, 0.06, k["pupil"])  # зрачок
    sh = ci + n * 0.11
    octo(b, sh + scr * (r * iris * 0.38) + v * (r * iris * 0.42), n, r * 0.2, 0.05, k["shine"])  # большой блик
    octo(b, sh - scr * (r * iris * 0.34) + v * (-r * iris * 0.34), n, r * 0.09, 0.05, k["shine"])  # малый блик
    if lid > 0:  # веко: верх восьмиугольника обводки, срезанный ровной линией (прищур, не злая «галочка»)
        R = r * 1.16
        cut = R * sy * (1 - 2 * lid)  # линия века: lid — доля высоты глаза сверху
        ring = []
        for j in range(8):
            a = math.radians(22.5 + 45 * j)
            ring.append((math.cos(a) * R, math.sin(a) * R * sy))
        poly = []
        for j in range(8):
            p, q = ring[j], ring[(j + 1) % 8]
            if p[1] >= cut:
                poly.append(p)
            if (p[1] - cut) * (q[1] - cut) < 0:
                t = (cut - p[1]) / (q[1] - p[1])
                poly.append((p[0] + (q[0] - p[0]) * t, cut))
        if len(poly) >= 3:
            b.plate([c + n * 0.24 + scr * x + v * y for x, y in poly], t=0.18, mat=lid_mat)
