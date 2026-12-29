"""Сфинкс (босс 4, D142): крыло — золотая кость из гранёных блоков, ряды золотых и синих перьев, концы маховых горят янтарём. В игре нет.

Крыло — изогнутая плоскость: столбец и строка точки — с вида сбоку, отступ наружу считает out_at (снято с двух видов листа, ошибка до 10 точек).
Перо — плоский гранёный клин с ребром по середине; соседние лежат черепицей (чуть повёрнуты), верхний ряд толще нижнего и накрывает его с обеих
сторон: спереди и сзади видны одни и те же ряды. Сзади малые кроющие золотые, как на листе.
Части: Wing — кость и кроющие, WingTip — от запястья: передний край и маховые.
Зависит от: boss_parts2.py, sphinx2_forms.py, sphinx2_paint.py.
"""

import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sphinx2_forms import SIDES, lerp, scaled, skin, slabs, stack  # noqa: E402

BOTH = os.environ.get("SPHINX_WINGS", "LR")  # какие крылья собрать


def out_at(c, r, h=0.0):
    """Точка крыла на столбце c и строке r вида сбоку, поднятая на h над плоскостью наружу."""
    k = c - 1600
    return 127 + 0.798 * k - 0.368 * (r - 600) + 0.000836 * k * k + 1.33 * h, c, r


def feather(a, key, p, q, w, h, s, tilt=1.4, skew=0.25, back=None, blunt=1.5, root=0.8, z=0.0, ridge=1.5):
    """Перо от p к q (столбец, строка), полуширина w, полутолщина h; tilt — наклон черепицы, skew — сдвиг острия к переднему краю,
    blunt — длина острия в ширинах, z — подъём над плоскостью, back — краска изнанки."""
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    e = Vector((-d.y, d.x))
    e = e if e.x > 0 or (abs(e.x) < 1e-6 and e.y < 0) else -e  # к переднему краю крыла
    n = (q - p).length
    cut = min(blunt * w, n * 0.6)
    pts = [(p + e * w * root, 1), (q - d * cut * (1 - skew) + e * w, 1), (q + e * w * skew, skew), (q - d * cut * (1 + skew * 0.6) - e * w, -1), (p - e * w * root, -1)]
    mid = [p, q - d * cut * 0.9]
    verts = [out_at(u.x, u.y, z + tilt * k + k2 * (h - ridge)) for k2 in (1, -1) for u, k in pts]
    verts += [out_at(u.x, u.y, z + k2 * h) for k2 in (1, -1) for u in mid]
    f, faces = (0, 5), []
    for m, b in enumerate(f):
        ink = key if m == 0 else (back or REAR.get(key, key))
        c0, c1 = 10 + 2 * m, 11 + 2 * m
        faces += [((b, b + 1, c1, c0), ink), ((b + 1, b + 2, c1), ink), ((b + 2, b + 3, c1), ink), ((b + 3, b + 4, c0, c1), ink)]
    faces += [((i, i + 1, i + 6, i + 5), key) for i in range(4)] + [((4, 10, 0, 5, 12, 9), key)]
    skin(a, verts, faces, s)


REAR = {"feather": "featherB"}  # сзади золотые перья светлее, как на листе
SMALL = (((1631, 511), (1703, 561)), ((1627, 519), (1693, 570)), ((1629, 531), (1687, 582)), ((1634, 546), (1679, 598)))
# золотые кроющие: длинные вдоль переднего края и короткие от локтя к корню
COVER = (((1722, 548), (1777, 665), 13.4), ((1692, 540), (1750, 658), 11), ((1672, 550), (1727, 653), 10), ((1656, 566), (1706, 643), 9.6), ((1652, 592), (1687, 650), 9.4))
ELBOW = (((1653, 629), (1684, 668), 10), ((1636, 646), (1676, 688), 10.4), ((1620, 664), (1658, 705), 10.4), ((1604, 682), (1641, 720), 10), ((1590, 698), (1619, 733), 9))
MIDDLE = (((1716, 640), (1738, 715), 10.5), ((1692, 634), (1712, 700), 10.5), ((1674, 652), (1711, 719), 10.8), ((1656, 672), (1689, 734), 10.6), ((1638, 690), (1667, 748), 10.2), ((1618, 706), (1646, 761), 9.8))
LOWER = (((1706, 696), (1737, 765), 11), ((1684, 706), (1716, 779), 11.4), ((1662, 720), (1692, 785), 11.2), ((1640, 734), (1667, 790), 10.6))
# маховые и их горящие концы — контурами с листа (столбец, строка): задний край сверху вниз, остриё, передний край снизу вверх
PRIME = (((1727, 636), (1748, 726), (1776, 755), (1782, 751), (1764, 690), (1752, 636)), ((1753, 640), (1786, 746), (1817, 786), (1824, 781), (1806, 720), (1782, 645)),
         ((1783, 650), (1835, 794), (1870, 823), (1884, 816), (1853, 738), (1821, 668)))
TIPS = (((1737, 694), (1738, 742), (1758, 775), (1765, 771), (1757, 724), (1748, 694)), ((1764, 728), (1767, 772), (1774, 799), (1795, 828), (1803, 821), (1794, 776), (1780, 736)),
        ((1794, 750), (1803, 806), (1812, 840), (1838, 874), (1848, 866), (1836, 815), (1822, 762)), ((1836, 780), (1849, 842), (1858, 880), (1890, 915), (1900, 907), (1888, 850), (1872, 800)))
EMBER = (((1751, 650), (1781, 748), (1785, 792), (1793, 794), (1788, 750), (1754, 650)), ((1780, 660), (1823, 780), (1829, 810), (1838, 812), (1834, 786), (1783, 660)))  # раскалённые полосы между маховыми


def blade(a, key, pts, h, z, s, edge=3.0, strip=3):
    """Широкое перо по контуру: линза с плоской серединой; края стоят черепицей — задний край каждого уходит под соседа.
    strip — ширина светлой грани вдоль переднего края, если она шире остальных фасок."""
    n, front = len(pts), max(range(len(pts)), key=lambda i: pts[i][1])
    lean = [(-1.2 if i <= front else 1.2) for i in range(n)]
    wide = {i for i in range(front + 1, n - 1)} if strip > 3 else set()
    low = hem(pts, [strip if i in wide else edge for i in range(n)])
    verts = [out_at(u, v, z + k + g * h) for ring, g in ((low, -1), (pts, 0), (low, 1)) for (u, v), k in zip(ring, lean)]
    faces = [((m * n + i, m * n + (i + 1) % n, m * n + n + (i + 1) % n, m * n + n + i), "blueS" if i in wide else key) for m in (0, 1) for i in range(n)]
    skin(a, verts, faces + [(tuple(range(n)), key), (tuple(range(2 * n, 3 * n)), key)], s)


def hem(pts, ds):
    """Контур, сдвинутый внутрь: сторона i (от точки i к следующей) — на свою ширину ds[i]."""
    n, p, lines = len(pts), [Vector(q) for q in pts], []
    c = sum(p, Vector((0, 0))) / n
    for i in range(n):
        d = (p[(i + 1) % n] - p[i]).normalized()
        m = Vector((-d.y, d.x))
        lines.append((p[i] + (m if m.dot(c - p[i]) > 0 else -m) * ds[i], d))
    res = []
    for i in range(n):
        (a0, d0), (a1, d1) = lines[i - 1], lines[i]
        den = d0.x * d1.y - d0.y * d1.x
        w = a1 - a0
        res.append(tuple(a0 + d0 * ((w.x * d1.y - w.y * d1.x) / den)) if abs(den) > 0.05 else tuple((a0 + d0 * (p[i] - a0).dot(d0) + a1) / 2))
    return res


def plumage(a, s, t):
    a.group = "WingTip" + t
    for k, (p, q) in enumerate(SMALL):
        feather(a, "blueF", p, q, 8.6, 7.6, s, back="featherB", tilt=1.2, z=0.5 * k)
    for p, q, w in COVER:
        feather(a, "feather", p, q, w * 1.14, 5.8, s)
    for pts in PRIME:
        blade(a, "blueP", pts, 4.6, 0, s, strip=11 if pts is PRIME[-1] else 3)
    for pts in EMBER:  # сверху тонкие, книзу шире и вливаются в янтарь
        blade(a, "ember", pts, 1.0, 2.4, s, 0.8)  # лежит у лицевой стороны: сзади её закрывают маховые
    for pts in TIPS:
        blade(a, "amber", pts, 2.6, 0, s, 2.6)
    a.group = "Wing" + t
    for p, q, w in ELBOW:
        feather(a, "feather", p, q, w * 1.14, 5.6, s)
    for p, q, w in MIDDLE:
        feather(a, "blueF", p, q, w * 1.22, 3.8, s)
    for p, q, w in LOWER:
        feather(a, "feather", p, q, w * 1.26, 2.2, s, ridge=1.1)


# кость: у каждого блока сечения (точка переднего края, точка заднего); стыки — тонкая тёмная линия
BONES = (("Wing", (((1552, 688), (1586, 718)), ((1594, 652.4), (1621, 675))), 11), ("Wing", (((1595, 651.4), (1622, 674)), ((1618, 620), (1652, 637.6))), 11.4),
         ("Wing", (((1618, 618.8), (1652.4, 636.4)), ((1612, 572.6), (1644, 573.4))), 11), ("Wing", (((1611.6, 571.4), (1643.6, 572.2)), ((1588, 514), (1620, 520))), 10.8),
         ("WingTip", (((1636, 472), (1611, 507)), ((1706, 508), (1682.4, 538.6))), 10.4), ("WingTip", (((1707, 508.8), (1683.4, 539.4)), ((1753, 552), (1731, 570))), 10.8),
         ("WingTip", (((1753.8, 553), (1731.8, 571)), ((1775, 587), (1746, 602)), ((1797.4, 620.6), (1756, 621))), 9.2), ("WingTip", (((1798, 621.8), (1757, 622.2)), ((1813, 645), (1778, 667)), ((1830, 667), (1810, 682))), 9.6))
BAR = ((0, 0.34), (0.47, 1), (0.9, 1), (1, 0.45), (1, -0.45), (0.9, -1), (0.47, -1), (0, -0.34))  # сечение: доля от переднего края к заднему, доля толщины
TONE = ("boneL", "bone", "groove", "groove", "groove", "bone", "boneL", "boneL")  # верх светлый до середины толщины, бок темнее, низ в тени


def bones(a, s, t):
    a.group = "Wing" + t  # тёмная подкладка: корни перьев уходят под кость
    slabs(a, "goldD", out_at, [(1628, 516), (1648, 528), (1664, 590), (1658, 640), (1634, 676), (1618, 688), (1638, 600)], 3.4, 2, s)
    for g, rows, h in BONES:
        a.group = g + t
        verts = [out_at(lerp(p[0], q[0], u), lerp(p[1], q[1], u), h * k) for p, q in rows for u, k in BAR]
        n, m = 8, len(rows)
        faces = [((i * n + j, i * n + (j + 1) % n, i * n + n + (j + 1) % n, i * n + n + j), TONE[j]) for i in range(m - 1) for j in range(n)]
        skin(a, verts, faces + [(tuple(range(n)), "groove"), (tuple((m - 1) * n + j for j in range(n)), "groove")], s)
    wrist(a, s, t)


def wrist(a, s, t):
    """Запястье — тяжёлый блок: светлая крышка, на наружной грани квадрат в тёмной канавке; грань развёрнута вперёд."""
    a.group = "Wing" + t
    face, top = ((1586, 470), (1621, 485), (1615, 526), (1578, 514)), ((1606, 458), (1641, 471))
    lean = lambda u: 13 + (u - 1600) * 0.16  # noqa: E731
    verts = [out_at(u, v, k * lean(u)) for k in (1, -1) for u, v in face] + [out_at(u, v, 0) for u, v in top]
    faces = [((0, 1, 2, 3), "bone"), ((4, 5, 6, 7), "bone"), ((0, 1, 9, 8), "boneL"), ((4, 5, 9, 8), "boneL"), ((1, 2, 6, 5), "bone"), ((1, 9, 5), "bone"), ((0, 3, 7, 4), "boneL"), ((0, 8, 4), "boneL"), ((3, 2, 6, 7), "groove")]
    skin(a, verts, faces, s)
    sq = [(1590, 480), (1615, 489.6), (1611, 517.6), (1585.6, 509)]
    stack(a, lambda u, v, h: out_at(u, v, lean(u) + h), [(sq, -2, "groove"), (sq, 0.5, "groove"), (scaled(sq, 0.68), 0.5, "boneL"), (scaled(sq, 0.6), 2.6, "boneL"), (scaled(sq, 0.42), 2.6, "groove"), (scaled(sq, 0.38), 1.4, "bone")], ("bone", None, None), s)


def wing(a):
    for t, s in SIDES:
        if t in BOTH:
            bones(a, s, t)
            plumage(a, s, t)


PARTS = [wing]
