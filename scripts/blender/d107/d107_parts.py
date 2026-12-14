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
import os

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


# Стиль глаз пачки: v1 — первый (остановка 2; владелец: «упоротые» — белок кольцом, тяжёлые веки); A, B, C —
# варианты на выбор владельцу (2026-12-13). Переменная окружения D107_EYE переключает стиль (лист вариантов).
EYE_STYLE = os.environ.get("D107_EYE", "F")  # F — фэнтези-глаз (владелец 2026-12-14, вместо C «как у боссов»)
# веко: линия века — доля полувысоты глаза от центра; чуть ниже верха радужки (прикрывает верх, не наполовину)
EYE_LID = {"A": 0.72, "B": 0.84, "C": 0.93}
FOCUS_LEN = 20.0  # длина тела пачки (19–21 блок): взгляды сходятся на точке в 1 длину тела перед мордой
# Выражение лица по редкости особи (владелец 2026-12-14): kind — Обычный и Редкий (глаз C, доброе-азартное);
# stern — Эпический и Легендарный (глаз охотника H, суровое лицо). Вид читает MOOD для бровей и рта.
MOOD = os.environ.get("D107_MOOD", "kind")


def ngon_pts(c, u, v, r, k=16, sx=1.0, sy=1.0, off=(0.0, 0.0), cut=None):
    """Точки скруглённой формы: k граней (16 — почти круг, не «стоп-знак»), растяжение sx, sy, сдвиг off (u, v);
    cut — прямоугольник со срезанными углами (доля радиуса) — глаз Сфинкса."""
    return [Vector(c) + u * x + v * y for x, y in _shape2(r, k, sx, sy, off, cut)]


def _shape2(r, k=16, sx=1.0, sy=1.0, off=(0.0, 0.0), cut=None):
    ox, oy = off
    if cut is not None:
        w, h, d = r * sx, r * sy, r * cut
        return [(ox + x, oy + y) for x, y in ((-w + d, -h), (w - d, -h), (w, -h + d), (w, h - d), (w - d, h),
                                               (-w + d, h), (-w, h - d), (-w, -h + d))]
    return [(ox + math.cos(math.radians(180.0 / k + 360.0 * j / k)) * r * sx,
             oy + math.sin(math.radians(180.0 / k + 360.0 * j / k)) * r * sy) for j in range(k)]


def _above(poly, cut):
    """Часть многоугольника (2D) выше линии y = cut — веко по контуру глаза."""
    out = []
    for j in range(len(poly)):
        p, q = poly[j], poly[(j + 1) % len(poly)]
        if p[1] >= cut:
            out.append(p)
        if (p[1] - cut) * (q[1] - cut) < 0:
            t = (cut - p[1]) / (q[1] - p[1])
            out.append((p[0] + (q[0] - p[0]) * t, cut))
    return out


def _focus_dir(b, c):
    """Куда смотрят оба глаза: точка посередине (x = 0) на 1 длину тела перед мордой, на высоте глаза — взгляды
    сходятся, а не параллельны и не в разные стороны. Перед мордой и длину тела даёт предварительная сборка
    (d107_kit: b.front_y, b.body_len); без неё — по уже построенным вершинам и FOCUS_LEN."""
    front = getattr(b, "front_y", None)
    if front is None:
        front = min([vv.co.y for vv in b.bm.verts] + [c.y])
    f = Vector((0.0, front - getattr(b, "body_len", FOCUS_LEN), c.z))
    return (f - c).normalized()


def reye(b, c, n, r, side=1, sy=1.0, look=(0.25, 0.0), lid=0.0, lid_mat="body", tilt=0.0, iris=0.62, pupil=0.32,
         keys=None, style=None, brow_mat="socket"):
    """Глаз пачки D107. style (по умолчанию EYE_STYLE):
    - A — скруглённый (16 граней), радужка 82 % высоты (белок только по краям), крупный тёмный зрачок, 2 блика
      (большой и малый) в одном верхнем углу, веко чуть прикрывает верх радужки, взгляд сведён на точку;
    - B — то же, но радужка и зрачок одним тёмным цветом (белка почти нет), блики крупнее — «блестящий» взгляд;
    - C — устройство глаз боссов (Сфинкс; выбор владельца 2026-12-13): широкий глаз со срезанными углами, радужка
      90 % высоты с тёмным низом, прямоугольный зрачок, квадратные блики, лёгкое веко с коротким хвостиком наружу;
      нижней черты нет (её даёт обводка); выражение доброе-азартное;
    - F — фэнтези-глаз (владелец 2026-12-14, по умолчанию): маленький светящийся миндаль без белка в тёмной глазнице
      под надбровной дугой; в MOOD stern — уже и с дугой клином к носу (см. _reye_fantasy);
    - H — прежний «глаз охотника» к глазу C (MOOD stern при D107_EYE=C);
    - v1 — первый вариант (восьмиугольник, белок кольцом) — только для сравнения «было»).
    c — центр, n — наружу, r — радиус, side — сторона (+1 — левый бок, +x), sy — овал (в A/B/C 0.95…1.15),
    lid_mat — цвет века (морда), keys — замена ключей цвета. В A/B/C look, iris, pupil, lid, tilt вида не действуют:
    доли, веко и взгляд задаёт стиль."""
    style = style or EYE_STYLE
    if style == "F":
        return _reye_fantasy(b, c, n, r, side, sy, keys, brow_mat if brow_mat != "socket" else lid_mat)
    if MOOD == "stern":
        style = "H"
    if style == "v1":
        return _reye_v1(b, c, n, r, side, sy, look, lid, lid_mat, tilt, iris, pupil, keys)
    k = {"socket": "socket", "white": "white", "iris": "iris", "irisD": "irisD", "pupil": "pupil", "shine": "shine",
         "lash": "socket"}
    k.update(keys or {})
    if style == "H":
        return _reye_hunter(b, c, n, r, side, sy, lid_mat, k, brow_mat)
    c = Vector(c)
    u, v, n = basis(n)
    scr = -u  # «влево» на кадре: блики у всех глаз в одном верхнем углу
    b.eyes.append((c.copy(), b.part))
    d = _focus_dir(b, c)
    sy = min(max(sy, 0.95), 1.15)
    cut_c = 0.3 if style == "C" else None
    sx, ir = {"A": (1.0, 0.82), "B": (1.0, 0.9), "C": (1.12, 0.9)}[style]
    if style == "C":
        sy *= 0.9
    h = r * sy  # полувысота глаза
    hi = h * ir  # полувысота радужки
    # ход радужки в стороны: в C — меньше (в 3/4 сильный сдвиг к носу читался «взглядом искоса»)
    span = max(r * sx - hi * (0.95 if style == "C" else 1.0), 0.0) * (0.55 if style == "C" else 0.85)
    # радужка чуть вверх, под край века: белок виден только полоской снизу и по краям, не кольцом (азартный взгляд)
    off = (d.dot(u) * span, d.dot(v) * max(h - hi, 0.0) * 0.3 + max(h - hi, 0.0) * 0.6)

    def P(dz, pts2):  # точки 2D (u, v) в плоскости глаза на высоте dz над центром
        return [c + n * dz + u * x + v * y for x, y in pts2]

    b.plate(P(0.0, _shape2(r * 1.1, sx=sx, sy=sy * 1.0, cut=cut_c)), t=0.12, mat=k["socket"])  # обводка
    b.plate(P(0.06, _shape2(r, sx=sx, sy=sy, cut=cut_c)), t=0.1, mat=k["white"])  # белок
    if style == "A":
        b.plate(P(0.11, _shape2(hi, off=off)), t=0.08, mat=k["irisD"])  # радужка: тёмный край
        b.plate(P(0.14, _shape2(hi * 0.8, off=(off[0], off[1] - hi * 0.12))), t=0.07, mat=k["iris"])
        b.plate(P(0.17, _shape2(hi * 0.56, off=off)), t=0.06, mat=k["pupil"])  # крупный тёмный зрачок
    elif style == "B":
        b.plate(P(0.11, _shape2(hi, off=off)), t=0.08, mat=k["pupil"])  # радужка и зрачок — один тёмный
        b.plate(P(0.14, _shape2(hi * 0.6, sy=0.42, off=(off[0], off[1] - hi * 0.5))), t=0.07, mat=k["iris"])  # отсвет снизу
    else:  # C — радужка со срезанными углами, тёмный низ, прямоугольный зрачок (как Сфинкс)
        b.plate(P(0.11, _shape2(hi, sx=0.95, cut=0.32, off=off)), t=0.08, mat=k["iris"])
        ox, oy = off
        b.plate(P(0.14, [(ox - hi * 0.88, oy - hi * 0.9), (ox + hi * 0.88, oy - hi * 0.9),
                         (ox + hi * 0.88, oy - hi * 0.32), (ox - hi * 0.88, oy - hi * 0.32)]), t=0.07, mat=k["irisD"])
        b.plate(P(0.17, [(ox - hi * 0.44, oy - hi * 0.74), (ox + hi * 0.44, oy - hi * 0.74),
                         (ox + hi * 0.44, oy + hi * 0.66), (ox - hi * 0.44, oy + hi * 0.66)]), t=0.06, mat=k["pupil"])
    # блики: большой и малый — оба в верхнем левом углу радужки на кадре (у всех глаз одинаково)
    sx_ = -1.0 if scr.dot(u) < 0 else 1.0  # знак «влево на кадре» по оси u
    bx, by = off[0] + sx_ * hi * 0.36, off[1] + hi * 0.34
    tx, ty = off[0] + sx_ * hi * 0.04, off[1] + hi * 0.62
    big, small = (0.36, 0.15) if style == "B" else (0.3, 0.13)
    if style == "C":
        for x, y, w in ((bx, by, hi * 0.26), (tx, ty, hi * 0.12)):
            b.plate(P(0.21, [(x - w, y - w), (x + w, y - w), (x + w, y + w), (x - w, y + w)]), t=0.05, mat=k["shine"])
    else:
        b.plate(P(0.21, _shape2(hi * big, k=12, off=(bx, by))), t=0.05, mat=k["shine"])
        b.plate(P(0.21, _shape2(hi * small, k=10, off=(tx, ty))), t=0.05, mat=k["shine"])
    # верхнее веко: в A и B — серп по контуру глаза (толще всего сверху, сходит на нет к бокам; прямая линия века
    # дала бы сонный взгляд), край — тонкая тёмная дуга; в C — прямое веко Сфинкса со стрелкой наружу
    if style == "C":
        cut = h * EYE_LID[style]
        lidp = _above(_shape2(r * 1.12, sx=sx, sy=sy * 1.03, cut=cut_c), cut)
        if len(lidp) >= 3:
            b.plate(P(0.2, lidp), t=0.12, mat=lid_mat)
        W = r * sx * 1.02
        b.plate(P(0.285, [(-W, cut - 0.03), (W, cut - 0.03), (W, cut + 0.03), (-W, cut + 0.03)]), t=0.04,
                mat=k["lash"])  # тонкая линия края века: толстая читалась тяжёлым веком
    else:
        rx, ry = r * 1.12, r * sy * 1.12
        dl = ry - h * EYE_LID[style]  # сдвиг нижней дуги: середина края века — на EYE_LID от центра
        t0 = math.asin(max(-0.9, -dl / (2 * ry)))
        f0 = math.asin(min(0.9, dl / (2 * ry)))
        m = 14
        top = [(rx * math.cos(t0 + (math.pi - 2 * t0) * j / m), ry * math.sin(t0 + (math.pi - 2 * t0) * j / m))
               for j in range(m + 1)]
        low = [(rx * math.cos(math.pi - f0 - (math.pi - 2 * f0) * j / m),
                ry * math.sin(math.pi - f0 - (math.pi - 2 * f0) * j / m) - dl) for j in range(1, m)]
        b.plate(P(0.2, top + low), t=0.12, mat=lid_mat)
        fa, fb = math.radians(32), math.radians(148)  # тёмная дуга края века
        e = 0.06
        arc_in = [(rx * math.cos(fa + (fb - fa) * j / 10), ry * math.sin(fa + (fb - fa) * j / 10) - dl)
                  for j in range(11)]
        arc_out = [((rx - e) * math.cos(fb - (fb - fa) * j / 10), (ry - e) * math.sin(fb - (fb - fa) * j / 10) - dl)
                   for j in range(11)]
        b.plate(P(0.285, arc_in + arc_out), t=0.04, mat=k["lash"])
    if style == "C":
        W = r * sx * 1.02
        out = 1.0 if (u.x * side) > 0 else -1.0  # наружу от носа по оси u
        bx0 = out * W * 0.92
        # хвостик века наружу — короткий и почти горизонтальный: стрелка вверх (как у Сфинкса) дала хитрый взгляд
        b.plate(P(0.285, [(bx0, cut - 0.03), (bx0 + out * r * 0.2, cut - r * 0.01), (bx0, cut + 0.03)]), t=0.04,
                mat=k["lash"])
        # нижней черты Сфинкса нет: её даёт тёмная обводка глаза, а отдельная планка в 3/4 торчала за морду


def _reye_fantasy(b, c, n, r, side, sy, keys, brow_mat):
    """Фэнтези-глаз (владелец 2026-12-14 «фэнтези-глаза»: у фэнтези-существ глаза маленькие и светятся, без белка,
    рта и языка — большие мультяшные глаза делали из видов игрушки). Тёмная глазница (socket) — миндаль; в ней светится
    радужка цвета вида (ключ iris — виду дать свечение 0.5–0.8), светлое ядро (ключ eyeC — тот же цвет светлее
    на 0.4–0.5, свечение 1.0; не белый — белое ядро читалось белком) ближе к центру, зрачок —
    вертикальная щель (pupil); над глазом — надбровная дуга (brow_mat, по умолчанию цвет морды) срезает верх глаза.
    Добрый (MOOD kind — Обычный и Редкий): миндаль спокойный, дуга почти ровная — уверенный взгляд существа.
    Суровый (MOOD stern — Эпический и Легендарный): миндаль уже, дуга клином вниз к носу — прищур охотника.
    r — полуширина глаза (виду брать 0.45–0.7 от прежнего r глаза C: глаз маленький); выражение дают глаз и дуга,
    рта у вида нет (пасть/клюв/жвала — часть зверя, без губ, языка и улыбки)."""
    k = {"socket": "socket", "iris": "iris", "eyeC": "eyeC", "pupil": "pupil"}
    k.update(keys or {})
    stern = MOOD == "stern"
    c = Vector(c)
    u, v, n = basis(n)
    b.eyes.append((c.copy(), b.part))
    d = _focus_dir(b, c)
    o = 1.0 if (u.x * side) > 0 else -1.0  # наружу от носа по оси u
    sy = min(max(sy, 0.8), 1.2)
    W, H = r * 1.25, r * 0.62 * sy * (0.9 if stern else 1.0)

    def alm(s, dy=0.0):  # миндаль: внутренний угол ниже и острее, наружный выше
        pts = ((-1.0, -0.12), (-0.62, 0.5), (0.05, 0.9), (0.7, 0.82), (1.0, 0.3), (0.72, -0.52), (0.0, -0.9),
               (-0.62, -0.7))
        return [(o * x * W * s, y * H * s + dy) for x, y in pts]

    def P(dz, pts2):
        return [c + n * dz + u * x + v * y for x, y in pts2]

    b.plate(P(0.0, alm(1.22)), t=0.1, mat=k["socket"])  # глазница — тёмная, шире глаза
    b.plate(P(0.05, alm(1.0)), t=0.08, mat=k["iris"])  # светящийся глаз без белка
    ox = d.dot(u) * W * 0.18  # ядро и зрачок чуть к точке взгляда
    core = [(x * 0.46 + ox, y * 0.58 - H * 0.04) for x, y in alm(1.0)]
    b.plate(P(0.09, core), t=0.06, mat=k["eyeC"])  # светлое ядро
    w = W * 0.1
    b.plate(P(0.12, [(ox, -H * 0.78), (ox + w, -H * 0.25), (ox + w, H * 0.3), (ox, H * 0.84), (ox - w, H * 0.3),
                     (ox - w, -H * 0.25)]), t=0.05, mat=k["pupil"])  # зрачок — щель
    # надбровная дуга: срезает верх глаза по прямой; добрый — высоко и почти ровно (миндаль открыт: дуга на 0.58 H
    # в 3/4 закрывала треть глаза — сонный взгляд, проверка пачки 2026-12-14), суровый — клином вниз к носу
    # суровый: у носа дуга низко, снаружи выше; при 0.2 H у носа в 3/4 оставалась щёлка (сова, кит, свечелап)
    a, s = (H * 0.42, H * 0.4 / W) if stern else (H * 0.8, H * 0.06 / W)
    lid = _above_line(alm(1.24), a, s, o)
    if len(lid) >= 3:
        b.plate(P(0.15, lid), t=0.24, mat=brow_mat)
    xi, xo_ = -W * 1.3, W * 1.12  # гребень дуги над глазом: толще у носа
    yi, yo = a + s * xi - 0.04, a + s * xo_ - 0.04
    hr = H * (0.6 if stern else 0.4)
    b.plate(P(0.16, [(o * xi, yi), (o * xo_, yo), (o * xo_, yo + hr * 0.55), (o * (xi + W * 0.12), yi + hr)]),
            t=0.3, mat=brow_mat)


def _above_line(poly, a, s, o):
    """Часть многоугольника (2D) выше косой линии y = a + s·(x·o): o — знак «наружу от носа» по оси x."""
    def f(p):
        return p[1] - (a + s * p[0] * o)

    out = []
    for j in range(len(poly)):
        p, q = poly[j], poly[(j + 1) % len(poly)]
        if f(p) >= 0:
            out.append(p)
        if f(p) * f(q) < 0:
            t = f(p) / (f(p) - f(q))
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _reye_hunter(b, c, n, r, side, sy, lid_mat, k, brow_mat="socket"):
    """Глаз охотника — Эпический и Легендарный (владелец 2026-12-14: «другое лицо, более суровое, hunter глаза»).
    Миндаль с приподнятым наружным углом; прямое веко срезом вниз к носу прикрывает верх радужки — сосредоточенный
    взгляд хищника (веко прямое и косое, не тяжёлое круглое — не сонный); крупная радужка с тёмным низом,
    зрачок — вертикальная щель, острый квадратный блик и малый под краем века; взгляд сведён на ту же точку, что у C.
    Нижнее веко чуть поднято (прищур сосредоточенности), бровь — клин «галочкой» к носу (brow_mat; None — без брови:
    вид рисует свою суровую бровь сам). Добрые брови вида в настроении stern не рисуются."""
    c = Vector(c)
    u, v, n = basis(n)
    b.eyes.append((c.copy(), b.part))
    d = _focus_dir(b, c)
    o = 1.0 if (u.x * side) > 0 else -1.0  # наружу от носа по оси u
    sy = min(max(sy, 0.95), 1.15)
    W, H = r * 1.22, r * sy * 0.8

    def alm(s):  # миндаль: внутренний угол ниже, наружный выше и острее
        pts = ((-1.0, -0.08), (-0.66, 0.56), (0.1, 0.88), (0.74, 0.8), (1.0, 0.36), (0.74, -0.46), (0.06, -0.84),
               (-0.6, -0.64))
        return [(o * x * W * s, y * H * s) for x, y in pts]

    def P(dz, pts2):
        return [c + n * dz + u * x + v * y for x, y in pts2]

    b.plate(P(0.0, alm(1.13)), t=0.12, mat=k["socket"])  # обводка
    b.plate(P(0.06, alm(1.0)), t=0.1, mat=k["white"])  # белок
    hi = H * 0.86
    span = max(W - hi, 0.0) * 0.3  # сведение слабее, чем у C: радужка у носа уходила под косое веко
    off = (d.dot(u) * span, H * 0.08)
    ox, oy = off
    b.plate(P(0.11, _shape2(hi, off=off)), t=0.08, mat=k["irisD"])  # радужка: тёмный низ толще
    b.plate(P(0.14, _shape2(hi * 0.8, off=(ox, oy + hi * 0.14))), t=0.07, mat=k["iris"])
    w = hi * 0.2  # зрачок — вертикальная щель
    b.plate(P(0.17, [(ox, oy - hi * 0.8), (ox + w, oy - hi * 0.3), (ox + w, oy + hi * 0.34), (ox, oy + hi * 0.86),
                     (ox - w, oy + hi * 0.34), (ox - w, oy - hi * 0.3)]), t=0.06, mat=k["pupil"])
    # веко: прямой косой срез, у носа ниже (0.32 H), снаружи выше (0.92 H) — веки и брови сходятся к носу
    # «галочкой»; почти горизонтальное веко (наклон 6°) читалось сонным, а веко ниже середины в 3/4 на весь рост —
    # скучающим (проверка пачки 2026-12-14): радужки видно больше
    a, s = H * 0.62, (H * 0.3) / W
    lidp = _above_line(alm(1.15), a, s, o)
    if len(lidp) >= 3:
        b.plate(P(0.2, lidp), t=0.12, mat=lid_mat)
    # нижнее веко — чуть поднято, поднимается к наружному углу (прищур охотника, а не испуг)
    low = [(px, py) for px, py in _above_line([(x, -y) for x, y in alm(1.15)], H * 0.6, H * 0.12 / W, o)]
    low = [(px, -py) for px, py in low]
    if len(low) >= 3:
        b.plate(P(0.2, low), t=0.1, mat=lid_mat)
    # блики — под краем века, в одном верхнем углу кадра у обоих глаз
    sx_ = -1.0  # «влево на кадре» по оси u (как в C)
    for x, y, ww in ((ox + sx_ * hi * 0.36, oy + hi * 0.02, hi * 0.17), (ox + sx_ * hi * 0.04, oy - hi * 0.28, hi * 0.08)):
        if y + ww < a + s * x * o - 0.02:
            b.plate(P(0.21, [(x - ww, y - ww), (x + ww, y - ww), (x + ww, y + ww), (x - ww, y + ww)]), t=0.05,
                    mat=k["shine"])
    # край века — чёткая тёмная линия с коротким хвостом наружу-вверх
    x0, x1 = -W * 1.02, W * 1.08
    y0, y1 = a + s * x0, a + s * x1
    e = 0.045
    b.plate(P(0.285, [(o * x0, y0 - e), (o * x1, y1 - e), (o * (x1 + r * 0.22), y1 + r * 0.1), (o * x1, y1 + e),
                      (o * x0, y0 + e)]), t=0.05, mat=k["lash"])
    if brow_mat:
        # суровая бровь: клин над веком, толстый и низкий у носа, тоньше и выше снаружи — «галочка» к носу
        # наружный конец короче края глаза: у дальнего глаза в 3/4 длинный клин торчал за силуэт головы
        xi, xo_ = -W * 1.14, W * 0.9
        yi, yo = a + s * xi + H * 0.04, a + s * xo_ + H * 0.26  # низ брови: у носа прижат к веку
        b.plate(P(0.27, [(o * xi, yi), (o * xo_, yo), (o * xo_, yo + H * 0.18),
                         (o * (xi + W * 0.1), yi + H * 0.44)]), t=0.2, mat=brow_mat)


def _reye_v1(b, c, n, r, side=1, sy=1.0, look=(0.25, 0.0), lid=0.0, lid_mat="body", tilt=0.0, iris=0.62, pupil=0.32,
             keys=None):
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
