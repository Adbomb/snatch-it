"""Детали серых объёмов set9 (лев, мамонт, василиск) — массы, которые садятся на принятые скелеты листа set9.

Что делает: J(slug) — суставы вида из `set9_skeletons.py` (Vector); tube — трубка по цепочке суставов с сечением,
перпендикулярным кости в каждой точке (хвост, хобот, бивни, лапы); feather_wing — птичье крыло слоями по суставам
крыла (кость переднего края, кроющие, маховые отдельными перьями до заднего края); petal — лепесток-пластина с
изгибом; hem — бахрома шипов (подол меха, колючки); paw — округлая лапа с подушкой. Массы тела и головы — blob из
candlepaw (сечения-суперэллипсы вдоль оси).
От чего зависит: turnaround_blockout (построитель T, basis), candlepaw (blob, limb), set9_skeletons.
"""

import math

import bmesh
from mathutils import Vector

import set9_skeletons as S
from candlepaw import blob, limb  # noqa: F401 — реэкспорт для модулей видов
from turnaround_blockout import V, basis  # noqa: F401


def J(slug):
    """Суставы вида: имя → Vector (правые зеркальные уже добавлены)."""
    cr = next(c for c in S.CREATURES if c["slug"] == slug)
    return {k: Vector(v) for k, v in S.resolved(cr).items()}


def tube(b, pts, radii, mat="body", n=8, flat=None, ref=(0, 0, 1), cap0=True, cap1=True, ext=0.0):
    """Трубка по точкам: radii[i] — радиус в точке i; flat[i] — второй радиус (по оси v) для сплюснутых звеньев.
    Сечение в каждой точке перпендикулярно касательной (средней из двух соседних звеньев) — изгибы без перекрута
    (ось u переносится от точки к точке). ext — продлить концы вдоль кости (чтобы закрыть шов с соседней массой)."""
    pts = [Vector(p) for p in pts]
    k = len(pts)
    if ext:
        pts[0] = pts[0] - (pts[1] - pts[0]).normalized() * ext
        pts[-1] = pts[-1] + (pts[-1] - pts[-2]).normalized() * ext
    tmp = bmesh.new()
    rings, prev = [], None
    for i, p in enumerate(pts):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == k - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i + 1] - p).normalized() + (p - pts[i - 1]).normalized()
        t.normalize()
        r = Vector(ref) if prev is None else prev
        if abs(r.normalized().dot(t)) > 0.97:
            r = V(1, 0, 0) if abs(t.x) < 0.9 else V(0, 1, 0)
        u = (r - t * r.dot(t)).normalized()
        v = t.cross(u)
        prev = u
        ra = radii[i]
        rb = flat[i] if flat else ra
        rings.append([tmp.verts.new(p + u * math.cos(a) * ra + v * math.sin(a) * rb)
                      for a in (2 * math.pi * (j + 0.5) / n for j in range(n))])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            tmp.faces.new([r0[i], r0[j], r1[j], r1[i]])
    if cap0:
        tmp.faces.new(rings[0][::-1])
    if cap1:
        tmp.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
    for f in tmp.faces:
        f.tag = False
    b._merge(tmp, mat)


def smooth(pts, k=3):
    """Плавная кривая через точки (Catmull-Rom): между соседними точками ещё k−1 промежуточных — бивни, хобот и
    хвосты дугой, а не ломаной по суставам (суставы остаются на кривой)."""
    pts = [Vector(p) for p in pts]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for m in range(k):
            t = m / k
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(pts[-1])
    return out


def radii_on(n_pts, radii, k=3):
    """Радиусы для smooth(): радиусы суставов, между ними — линейно."""
    out = []
    for a, c in zip(radii, radii[1:]):
        out += [a + (c - a) * m / k for m in range(k)]
    return out + [radii[-1]]


def tongue(b, base, tip, r, mat="fur", flat=0.75, bend=(0, 0, 0)):
    """Язык меха или пряди: округлый, от base (у тела) к острому tip, середина чуть отогнута (bend)."""
    base, tip = Vector(base), Vector(tip)
    mid = base.lerp(tip, 0.5) + Vector(bend)
    tube(b, [base, mid, tip], [r, r * 0.72, r * 0.1], flat=[r * flat, r * flat * 0.72, r * 0.08], n=6, mat=mat)


def _along(pts, s):
    """Точка на ломаной pts при доле длины s ∈ [0, 1]."""
    pts = [Vector(p) for p in pts]
    seg = [(a - b).length for a, b in zip(pts[1:], pts)]
    L = sum(seg) * min(max(s, 0.0), 1.0)
    for (a, b), d in zip(zip(pts, pts[1:]), seg):
        if L <= d or d == seg[-1] and b == pts[-1]:
            return a.lerp(b, L / d if d else 0.0)
        L -= d
    return pts[-1]


def feather_wing(b, lead, trail, n=9, t=0.3, cover=0.42, arm=(0.75, 0.45), mat="feather", cov_mat="body",
                 s0=0.04, s1=0.96, fan=1.5):
    """Птичье крыло слоями: lead — передний край от корня к кончику (кости крыла), trail — задний край от корня к
    кончику (концы маховых). Кость — трубка по lead; кроющие — пластина вдоль переднего края до доли cover ширины;
    маховые — n перьев-брусков от переднего края к заднему (ширина — шаг × fan, внахлёст), каждое следующее перо
    чуть выше по нормали крыла (черепица)."""
    lead = [Vector(p) for p in lead]
    trail = [Vector(p) for p in trail]
    nrm = (lead[-1] - lead[0]).cross(_along(trail, 0.5) - _along(lead, 0.5)).normalized()
    if nrm.z < 0:
        nrm = -nrm
    tube(b, lead, [arm[0] + (arm[1] - arm[0]) * i / (len(lead) - 1) for i in range(len(lead))], mat=cov_mat, n=8,
         ext=0.2)
    m = 6
    top = [_along(lead, i / m) for i in range(m + 1)]
    low = [_along(lead, i / m).lerp(_along(trail, i / m), cover) for i in range(m + 1)]
    b.plate(top + low[::-1][:-1] + [low[0]], t=t * 1.6, mat=cov_mat)
    span = sum((a - c).length for a, c in zip(lead[1:], lead))
    for i in range(n):
        s = s0 + (s1 - s0) * i / (n - 1)
        a, c = _along(lead, s), _along(trail, s)
        if (c - a).length < 0.3:
            continue
        w = span / n * fan
        tan = _along(lead, min(s + 0.02, 1.0)) - _along(lead, max(s - 0.02, 0.0))
        lift = nrm * (t * 0.35 * (i % 2))
        b.bar(a + lift, c + lift, w, t, mat=mat, ext=0.1, bev=0.06, uref=tan)


def petal(b, base, tip, w, nrm=None, cup=0.25, t=0.22, mat="petal"):
    """Лепесток: пластина-лодочка от base к tip шириной w (самое широкое — на 55 % длины), края приподняты на cup по
    нормали nrm (лепесток чуть чашечкой)."""
    base, tip = Vector(base), Vector(tip)
    ax = (tip - base).normalized()
    nrm = Vector(nrm).normalized() if nrm is not None else V(0, -1, 0)
    side = ax.cross(nrm).normalized()
    nrm = side.cross(ax).normalized() * (1 if side.cross(ax).dot(nrm) >= 0 else -1)
    L = (tip - base).length
    prof = ((0.0, 0.18), (0.25, 0.42), (0.55, 0.5), (0.8, 0.36), (1.0, 0.0))
    left = [base + ax * L * s + side * w * k + nrm * cup * (k / 0.5) for s, k in prof[:-1]]
    right = [base + ax * L * s - side * w * k + nrm * cup * (k / 0.5) for s, k in prof[:-1]]
    b.plate(left + [tip] + right[::-1], t=t, mat=mat)


def hem(b, pts, out, L, w, mat="body", down=(0, 0, -1), k_out=0.4):
    """Бахрома: у каждой точки pts шип длиной L (или L[i]) вниз и чуть наружу (out — центр, от которого «наружу»)."""
    out = Vector(out)
    for i, p in enumerate(pts):
        p = Vector(p)
        o = p - out
        o.z = 0
        d = (Vector(down) + o.normalized() * k_out).normalized()
        LL = L[i] if isinstance(L, (list, tuple)) else L
        b.spike(p, p + d * LL, w, w * 0.7, mat=mat, uref=o)


def paw(b, toe, heel_dir, length, width, height, mat="body", toes=3, toe_mat=None):
    """Лапа: округлая подушка от пятки к носку toe (на земле), пальцы — бугры спереди."""
    toe = Vector(toe)
    hd = Vector(heel_dir)
    hd.z = 0
    hd.normalize()
    c0 = toe + hd * length
    rows = []
    for s, kw, kh in ((0.0, 0.7, 0.75), (0.3, 1.0, 1.0), (0.7, 0.95, 0.85), (1.0, 0.6, 0.5)):
        c = c0.lerp(toe, s)
        rows.append((Vector((c.x, c.y, height * kh * 0.5)), width * kw * 0.5, height * kh * 0.5))
    axis = (toe - c0).normalized()
    blob(b, [(r[0], r[1], r[2]) for r in rows], mat, n=10, p=2.2, axis=(axis.x, axis.y, 0.0))
    if toes:
        side = Vector((-axis.y, axis.x, 0.0))
        for i in range(toes):
            o = (i - (toes - 1) / 2) * width / toes
            c = toe + side * o - axis * 0.15
            blob(b, [(c + Vector((0, 0, height * 0.32)) - axis * 0.2, width / toes * 0.48, height * 0.32),
                     (c + Vector((0, 0, height * 0.3)) + axis * 0.15, width / toes * 0.42, height * 0.28)],
                 toe_mat or mat, n=8, p=2.0, axis=(axis.x, axis.y, 0.0))
