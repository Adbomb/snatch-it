"""Новые боссы (листы владельца 2026-12-27) · общие детали: заклёпки, шипы, зубы, обручи, ремни по телу, звенья цепи.

Все точки — в пикселях листа: (отступ от середины вида спереди, столбец вида сбоку, строка), как в d107_boss_kit;
s = −1 — правая сторона. Направления — в тех же осях: (наружу, назад, вниз).
Зависит от: d107_boss_kit.py (H, M, V), z8_bison_boss.py (recolour), art_style.py.
"""

import math
import os
import sys

from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "d107"))
import d107_boss_kit as KIT  # noqa: E402,F401
from d107_boss_kit import H, M, S, V  # noqa: E402,F401
from z3_kirin_boss import SIDES  # noqa: E402,F401
from z8_bison_boss import lerp, recolour  # noqa: E402,F401


def basis(n, up=(0, 0, 1)):
    """Две стороны поперёк направления n."""
    n = Vector(n).normalized()
    u = Vector(up) if abs(n.dot(Vector(up).normalized())) < 0.95 else Vector((0, 1, 0))
    u = (u - n * u.dot(n)).normalized()
    return n, u, n.cross(u)


def rivet(a, p, n, r=5.0, s=1, key="rivet", h=0.62, sides=6):
    """Заклёпка: низкий гранёный купол; p — точка на поверхности, n — наружу."""
    p = Vector(p)
    n, u, v = basis(n)
    pts = []
    for q, d in ((1.12, -2.4), (0.62, r * h)):
        pts += [tuple(p + (u * math.cos(t) + v * math.sin(t)) * r * q + n * d) for t in (math.tau * (i + 0.5) / sides for i in range(sides))]
    H(a, key, pts, s)


def spike(a, p, n, length, w, s=1, key="steel", light="steelL", dark="steelD", up=(0, 0, 1), sink=4.0, tip=None, both=False):
    """Гранёный шип: четыре грани, верхние светлее, нижние темнее. tip — остриё точкой (иначе p + n · length)."""
    p = Vector(p)
    t = Vector(tip) if tip else p + Vector(n).normalized() * length
    n, u, v = basis(t - p, up)
    base = [p + (u * i + v * j) * w - n * sink for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    pts = [tuple(q) for q in base + [t]]
    M(a, key, pts) if both else H(a, key, pts, s)
    i = len(a.parts) - 1
    if light:
        recolour(a, i, light, lambda m: m.z > 0.3)
    if dark:
        recolour(a, i, dark, lambda m: m.z < -0.25)


def tooth(a, pts, w, s=1, key="tooth", d=0.8, both=False):
    """Зуб: основание, (излом), остриё; w — полуширина основания."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    for i in range(n - 1):
        k, _, v = basis(pts[-1] - pts[0], (1, 0, 0))
        u = Vector((1, 0, 0))
        q = []
        for j in (i, i + 1):
            r = w * (1 - j / (n - 1)) ** 0.45 + 0.9 * (j == n - 1)
            q += [tuple(pts[j] + u * x * r + v * y * r * d) for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        H(a, key, q, s)


def plate(a, key, trunk, u0, u1, v0, v1, h0, h1, s=1, ridge=0.0, both=False, deep=-2):
    """Плита по телу: от сечения u0 к u1, от точки профиля v0 к v1 (числа или пары для u0 и u1); h0, h1 — толщина у концов;
    ridge — ребро по середине спины. Берёт и промежуточные сечения, иначе тело проступает сквозь плиту."""
    (a0, a1), (b0, b1) = (q if isinstance(q, tuple) else (q, q) for q in (v0, v1))
    us = [u0] + [k for k in range(math.ceil(u0 + 0.05), math.floor(u1 - 0.05) + 1)] + [u1]
    pts = []
    for u in us:
        k = (u - u0) / (u1 - u0)
        lo, hi, h = lerp(a0, a1, k), lerp(b0, b1, k), lerp(h0, h1, k)
        vs = [lo] + [j for j in range(math.ceil(lo + 0.05), math.floor(hi - 0.05) + 1)] + [hi]
        for v in vs:
            e = ridge * max(0.0, 1 - v) if ridge else 0.0
            pts += [trunk.up(u, v, h + e), trunk.up(u, v, deep)]
    M(a, key, pts) if both else H(a, key, pts, s)


def chain_hull(a, key, rings, s=1):
    """Звенья бруса: rings — сечения (списки точек), соседние — одним гранёным блоком."""
    for i in range(len(rings) - 1):
        H(a, key if isinstance(key, str) else key[i], rings[i] + rings[i + 1], s)


def limb(a, keys, pts, ws, hs, s=1, side=(1, 0, 0), eight=0.32):
    """Палец, хвост, лапа: восьмиугольные сечения ws × hs (полуразмеры) на изломах; side — ось ширины.
    eight = None — сечение ромбом: коготь с ребром по спинке, граней втрое меньше."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = Vector(side)
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        e = 1 - (eight or 0)
        cut = ((1, e), (e, 1), (-e, 1), (-1, e), (-1, -e), (-e, -1), (e, -1), (1, -e)) if eight else ((1, 0), (0, 1), (-1, 0), (0, -1))
        rings.append([tuple(p + u * x * ws[i] + v * y * hs[i]) for x, y in cut])
    chain_hull(a, keys, rings, s)
    return rings


def band(a, key, path, outs, h, t, s=1, sink=3.0, up=None, both=False):
    """Обруч или лента по точкам: outs — наружу в каждой точке, h — ширина ленты, t — толщина над телом."""
    path, outs = [Vector(p) for p in path], [Vector(o).normalized() for o in outs]
    n, rings = len(path), []
    for i, (p, o) in enumerate(zip(path, outs)):
        d = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        e = Vector(up[i] if isinstance(up, list) else up).normalized() if up else o.cross(d.normalized()).normalized()
        w = h[i] if isinstance(h, (list, tuple)) else h
        rings.append([tuple(p + e * k * w / 2 + o * q) for k, q in ((1, -sink), (1, t * 0.7), (0.72, t), (-0.72, t), (-1, t * 0.7), (-1, -sink))])
    for i in range(n - 1):
        (M(a, key, rings[i] + rings[i + 1]) if both else H(a, key, rings[i] + rings[i + 1], s))


class Trunk:
    """Туловище из сечений: каждое — верх (столбец, строка), низ и полуширина. at(u, v) — точка на поверхности:
    u — номер сечения (дробный), v — номер точки профиля сверху вниз; normal — наружу."""

    PROFILE = ((0.0, 0.0), (0.0, 0.42), (0.10, 0.74), (0.27, 0.95), (0.48, 1.0), (0.72, 0.9), (0.90, 0.62), (1.0, 0.34), (1.0, 0.0))

    def __init__(self, rings, profile=None):
        self.rings, self.profile = rings, profile or self.PROFILE

    def at(self, u, v):
        n = len(self.rings) - 1
        i = min(max(int(math.floor(u)), 0), n - 1)
        j = min(max(int(math.floor(v)), 0), len(self.profile) - 2)
        q = []
        for k in (i, i + 1):
            (tc, tr), (bc, br), w = self.rings[k]
            t, f = (lerp(self.profile[j][m], self.profile[j + 1][m], v - j) for m in (0, 1))
            q.append(Vector((w * f, lerp(tc, bc, t), lerp(tr, br, t))))
        return q[0].lerp(q[1], u - i)

    def normal(self, u, v):
        e = 0.12
        d1 = self.at(min(u + e, len(self.rings) - 1), v) - self.at(max(u - e, 0), v)
        d2 = self.at(u, min(v + e, len(self.profile) - 1)) - self.at(u, max(v - e, 0))
        n = d1.cross(d2).normalized()
        mid = self.at(u, 0).lerp(self.at(u, len(self.profile) - 1), 0.5)
        return n if n.dot(self.at(u, v) - mid) > 0 else -n

    def up(self, u, v, h):
        return tuple(self.at(u, v) + self.normal(u, v) * h)

    def build(self, a, key, keys=None):
        for i in range(len(self.rings) - 1):
            M(a, keys[i] if keys else key, [tuple(self.at(k, v)) for k in (i, i + 1) for v in range(1, len(self.profile) - 1)])

    def strap(self, a, key, path, w, t=5.0, s=1):
        """Ремень по телу: path — точки (u, v)."""
        band(a, key, [self.at(*p) for p in path], [self.normal(*p) for p in path], w, t, s)


def link(a, key, c, w, h, b, s=1, side=False):
    """Звено цепи: плоское кольцо из четырёх брусков; side — ребром к зрителю спереди (одним бруском)."""
    x, q, r = c
    if side:
        H(a, key, [(x + i * b * k, q + j * w * m, r + e * h * z) for i in (-0.5, 0.5) for j in (-1, 1) for e in (-1, 1) for k, m, z in ((1, 1, 0.55), (1, 0.55, 1))], s)
        return
    for e in (-1, 1):
        H(a, key, [(x + e * d, q + j * b * 0.5, r + k * h * 0.6) for d in (w, w - b) for j in (-1, 1) for k in (-1, 1)], s)
        H(a, key, [(x + k * d, q + j * b * 0.46, r + e * z) for k in (-1, 1) for j in (-1, 1) for d, z in ((w * 0.98, h * 0.56), (w * 0.5, h), (w - b, h * 0.5), (w * 0.35, h - b))], s)
