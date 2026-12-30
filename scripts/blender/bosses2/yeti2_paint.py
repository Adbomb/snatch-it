"""Йети (босс 5, D142): краски. Всё рисуется в одну картинку точками: у каждой грани своё место в ней (атрибут углов yeti_uv), цвет считается
по месту точки на детали. Делает это after() — после удаления невидимых граней; нужен и кадрам, и запеканию.

Мех: у каждого клока (META из yeti2_forms.py) своя ось — пряди острыми мазками сходятся к кончику, у корня тень верхнего яруса, по краю светлая
кромка, свес снизу синий; выемки по краю рвут клок на пряди. Лёд: глубокий у корня, светлый к концу, прожилки и светлые рёбра. Камень: светлый верх
плиты, тёмный низ, сколы на рёбрах; свет трещин лежит только на скосах у щели. Ядро: горящие трещины по ломаным crack_lines().
Тени в стыках добавляет a.finish (art_style.py).
Окружение: YETI_PX — точек картинки на стад (110); YETI_GREY=1 — серая глина без росписи.
Зависит от: yeti2_forms.py, yeti2_body.py (трещины), art_style.py, numpy.
"""

import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yeti2_forms as F  # noqa: E402
from yeti2_forms import CY, GROUND, KP, META, S, V  # noqa: E402

PX = float(os.environ.get("YETI_PX", 110))
GREY = bool(os.environ.get("YETI_GREY"))
#        ступени от глубокой тени к самому светлому
RAMP = {"fur": ("274A68", "5F8DAE", "9FC1D6", "CADDE8", "E3EDF4", "F6FAFC"), "skin": ("182231", "3F4E63", "6B7D91", "94A4B3", "B9C6D0", "DFE7EB"),
        "stone": ("121C29", "2C3D50", "4B6074", "6E8395", "98A9B7", "CAD6DE"), "ice": ("0E4468", "1F719E", "4BA3C8", "82C5DC", "B4E0EC", "E6F8FB"),
        "tongue": ("0C2748", "174372", "225986", "3F9CC2", "7DD8E8", "D2F6FB"), "tooth": ("3C6480", "7FA6B8", "B3C8D0", "D5DFE1", "ECEFEC", "FBFBF6"), "glow": ("071320", "0B3658", "1287BE", "37CDF0", "96F2FC", "F0FFFF")}
KIND = {"fur": "fur", "furD": "fur", "brow": "fur", "skin": "skin", "ear": "skin", "gum": "skin", "socket": "glow", "eye": "glow", "maw": "glow", "heart": "glow", "core": "glow", "tooth": "tooth", "tongue": "tongue",
        "ice": "ice", "stone": "stone", "grey": "stone"}
GLOW = ["eye", "maw", "heart", "core", "ice", "tongue"]  # карта свечения
EMIT = {"eye": 1.35, "maw": 1.3, "tongue": 0.55, "heart": 1.35, "core": 1.25, "ice": 0.28}  # кадр снят с экспозицией −1,2
SHADE = {"fur": (0.6, 0.73, 0.85), "skin": (0.3, 0.32, 0.45), "stone": (0.24, 0.32, 0.42), "ice": (0.3, 0.55, 0.72), "tooth": (0.35, 0.5, 0.62), "tongue": (0.3, 0.34, 0.55), "glow": (1, 1, 1)}
REACH = {"fur": 0.42, "skin": 0.25, "stone": 0.3, "ice": 0.3, "tooth": 0.12, "tongue": 0.12, "glow": 0.05}


def colors(a):
    for k, r in KIND.items():
        a.paint(k, "9AA0A6" if GREY else RAMP[r][3], rings={"no_ring": True, **S.RING})
    a.finish = {"own": {k: {"shadow": (0.35,) * 3 if GREY else SHADE[r], "reach": REACH[r], "power": 1.35, "edge": 0.03, "rim": 0.0, "light": 1.2} for k, r in KIND.items()}}


# ── числа ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
_T = np.random.default_rng(11).random((32, 32, 32)).astype(np.float32) * 2 - 1


def noise(p, f, seed=0.0):
    """Плавный шум −1 … 1; f — частота на стад (число или тройка)."""
    p = np.atleast_2d(p) * f + np.array((seed * 3.17 + 50, seed * 1.71 + 50, seed * 5.3 + 50))
    i = np.floor(p).astype(int)
    t = p - i
    t = t * t * (3 - 2 * t)
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                out = out + w * _T[(i[:, 0] + a) % 32, (i[:, 1] + b) % 32, (i[:, 2] + c) % 32]
    return out


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_R = {k: np.array([S.rgb(c) for c in v], np.float32) for k, v in RAMP.items()}


def ramp(name, v):
    """Яркость 0 … 1 → цвет (sRGB) по ступеням краски."""
    q = np.clip(v, 0, 1) * (len(_R[name]) - 1)
    return np.stack([np.interp(q, np.arange(len(_R[name])), _R[name][:, i]) for i in range(3)], -1)


def mix(a, b, k):
    return a + (np.asarray(b, np.float32) - a) * np.asarray(k)[..., None]


def st(p):
    """Точка листа → студы (массив)."""
    return np.array(V(*p))


def way(d):
    d = np.array((d[0], d[1], -d[2]), float)
    return d / max(np.linalg.norm(d), 1e-9)


def seg(p, a, b):
    """Расстояние от точек до отрезка и место на нём 0 … 1."""
    v = b - a
    t = np.clip((p - a) @ v / max(v @ v, 1e-12), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * v, axis=1), t


def poly_in(x, y, pts, soft):
    """Насколько точка внутри выпуклого или вогнутого контура: мягкая маска 0 … 1 (soft — ширина края)."""
    inside, d = np.zeros(len(x), bool), np.full(len(x), 1e9)
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i - 1], pts[i]
        inside ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / ((by - ay) or 1e-9) + ax)
        t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)))
    return np.clip(0.5 + np.where(inside, d, -d) / soft, 0, 1)


class Spot:
    """Точки одной детали: место p (студы), нормаль n, место на листе x, c, r, грань f, край e (0 — у острого ребра … 1), случай rng."""

    def __init__(self, p, n, f, edge, meta, shape, seed):
        self.p, self.n, self.f, self.edge, self.m, self.faces = p, n, f, edge, meta, shape[1]
        self.x, self.c, self.r = p[:, 0] / KP, p[:, 1] / KP + CY, GROUND - p[:, 2] / KP
        self.rng = np.random.default_rng(seed)

    def rim(self, w, rag=0.5, f=5.0):
        """Светлая кромка: полоса шириной w (студы) у острых рёбер, неровная."""
        w = w * (1 + rag * noise(self.p, f, 3))
        return np.clip(1 - self.edge / np.maximum(w, 1e-3), 0, 1)


# ── мех ───────────────────────────────────────────────────────────────────────────────────────────────────────────────
def strands(q, t, s, half, v, many, power=1.0):
    """Пряди вдоль клока: t — от корня к острию, s — поперёк (−1 … 1 по ширине на этом месте), half — полуширина в студах."""
    rng, aa = q.rng, 1.3 / (np.maximum(half, 0.02) * PX)
    bend = 0.05 * np.sin(t * 5 + rng.random() * 6)
    order = [(rng.uniform(0.0, 0.45), rng.uniform(0.62, 1.05), rng.uniform(-0.95, 0.95), rng.uniform(0.07, 0.2), d * rng.uniform(0.7, 1.3)) for d in
             rng.choice((0.085, 0.13, -0.075, -0.12, 0.05), many)]
    for t0, t1, c, w, d in order:
        lw = w * np.minimum(1, np.maximum(t - t0, 0) / 0.3) * np.clip((t1 - t) / 0.38, 0, 1) ** 0.8
        k = np.clip((lw - np.abs(s + bend * (1 - abs(c)) - c)) / aa + 0.5, 0, 1) * (lw > 0)
        v = v + power * d * k
    for _ in range(max(2, many // 3)):  # щели между прядями: узкие, к концу глубже
        c, t0 = rng.uniform(-0.8, 0.8), rng.uniform(0.3, 0.6)
        lw = 0.03 * np.clip((t - t0) / 0.3, 0, 1)
        k = np.clip((lw - np.abs(s + bend - c)) / aa + 0.5, 0, 1) * (lw > 0)
        v = v - power * 0.2 * k * step(t, t0, 0.95)
    return v


_H = np.random.default_rng(23).random((256, 256, 8)).astype(np.float32)
STEP_Y, STEP_X = 0.36, 0.13  # шаг корней вдоль и поперёк, студы
TONES = np.array((-0.21, -0.06, 0.02, 0.11), np.float32)  # четыре близких тона пряди


def locks(x, y, base, power):
    """Шерсть мазками, как у нового пса: каждая прядь — свой мазок от корня к острому концу, свой тон; верхние лежат на корнях нижних, под прядью
    короткая тень. x — поперёк, y — вдоль роста (студы); base — тон места; power — сила рисунка."""
    aa, v = 1.3 / PX, base - 0.05 * power
    i0, j0 = np.floor(x / STEP_X).astype(int), np.floor(y / STEP_Y).astype(int)
    for k in range(8):  # от корней рядом (они внизу) к прядям, что начались выше
        for d in range(-3, 4):
            r = _H[(j0 - k) % 256, (i0 + d) % 256]
            ln = 0.8 + 1.0 * r[:, 0] ** 1.4
            t = (y - (j0 - k + r[:, 3]) * STEP_Y) / ln
            m = np.nonzero((t > 0) & (t < 1.08))[0]
            if not len(m):
                continue
            r, t, ln = r[m], t[m], ln[m]
            off = x[m] - (i0[m] + d + r[:, 2]) * STEP_X - ln * ((r[:, 5] - 0.5) * 0.13 * t + (r[:, 4] - 0.5) * 0.15 * t * t)
            w = (0.045 + 0.075 * (0.6 * r[:, 0] + 0.4 * r[:, 1])) * np.minimum(1, 0.5 + 1.8 * t) * np.clip((1 - t) / 0.6, 0, 1) ** 0.85
            far = np.abs(off) - w
            loud = np.where(r[:, 6] < 0.24, 1.3, 0.55) * power[m]
            v[m] -= 0.1 * loud * np.clip(1 - far / 0.02, 0, 1) * step(t, 0.12, 0.5)
            tone = TONES[(r[:, 7] * 4).astype(int)]
            own = base[m] + loud * (tone - 0.03 * (1 - t) + 0.05 * t + 0.02 * np.sign(off)) + 0.012 * (r[:, 1] - 0.5)
            v[m] += (own - v[m]) * np.clip(0.5 - far / aa, 0, 1) * step(t, 0.0, 0.18)
    return v


def combed(q):
    """Мех ступеней и отдельных клоков: место в причёске — из углов граней, пряди идут через сгибы."""
    x, y, k = (np.zeros(len(q.p)) for _ in range(3))
    for f in np.unique(q.f):
        con = q.m["comb"][f]
        co = np.array([st(c[:3]) for c in con])
        val = np.array([c[3:] for c in con]) * (KP, KP, 1)
        m = q.f == f
        g = np.linalg.lstsq(co - co[0], val - val[0], rcond=1e-4)[0]
        x[m], y[m], k[m] = ((q.p[m] - co[0]) @ g + val[0]).T
    top = q.f < q.m["top"]
    base = 0.73 + 0.05 * (q.m["tone"] - 0.5) + 0.1 * q.n[:, 2] - 0.17 * (1 - step(k, 0.0, 0.55)) + 0.09 * step(k, 0.55, 1.0) + 0.05 * noise(q.p, 1.0, 7)
    base = base - 0.6 * q.m.get("dim", 0) - 0.03 * step(q.r, 610, 750)  # мех почти белый сверху донизу (владелец 2026-12-30)
    base = np.where(top, base, 0.49 + 0.08 * q.n[:, 2] + 0.05 * noise(q.p, 2.2, 9) + 0.1 * step(k, 1.3, 1.0))
    v = locks(x + 0.03 * noise(q.p, 1.6, 4), y, base, np.where(top, 0.5 + 0.45 * step(k, 0.3, 0.9) + q.m.get("bold", 0) * step(k, 0.9, 0.3), 0.35))  # масса спокойная, пряди чёткие к кончикам
    return ramp("fur", v + 0.09 * step(q.rim(0.04), 0.0, 0.7) * step(k, 0.7, 0.9) * top)


def fur(q):
    m = q.m
    if m.get("comb"):
        return combed(q)
    if "pelt" in m:
        return pelt(q)
    if not m.get("clump"):
        return undercoat(q)
    root, tip = st(m["root"]), st(m["tip"])
    ln = np.linalg.norm(tip - root)
    d, e = (tip - root) / ln, way(m["side"])
    t = np.clip((q.p - root) @ d / ln, 0, 1.02)
    prof = np.array(m["prof"])
    half = np.maximum(np.interp(t, prof[:, 0], prof[:, 1]) * KP, 0.012)
    s = np.clip(((q.p - root) @ e) / half, -1.15, 1.15)
    out = np.cross(d, e)
    spots, far = np.array([st(p) for p in m["points"]]), t.copy()  # место вдоль клока по вершинам граней: у скошенных клоков обе половины темнеют у корня одинаково
    for f in np.unique(q.f):
        co = np.array([v[:] for v in q.faces[f][0]])
        val = np.array(m["along"])[np.argmin(((co[:, None] - spots[None]) ** 2).sum(-1), axis=1)]
        k = q.f == f
        c = co.mean(0)
        far[k] = np.clip((q.p[k] - c) @ np.linalg.lstsq(co - c, val - val.mean(), rcond=1e-3)[0] + val.mean(), 0, 1)
    top, deep = q.f < m["top"], m.get("layer", 0)  # верх клока; остальное — свес и бока
    v = 0.585 + 0.08 * (m["tone"] - 0.5) + 0.14 * step(far, 0.2, 0.95) + 0.1 * q.n[:, 2] - 0.26 * deep
    v = v - (0 if m.get("bare") else 0.24) * (1 - step(far, 0.06, 0.5))  # корень в тени верхнего яруса
    if not m.get("bare") and not deep:  # выше излома — тень верхнего яруса: излом не виден, между ярусами тёмная щель
        k = prof[np.argmax(prof[:, 1]), 0]
        v = v - 0.17 * step(far, k + 0.1, k - 0.06)
    v = v + 0.022 * np.where(q.f % 2 == 0, 1, -1) * (1 if out[2] >= 0 else -1) + 0.04 * noise(q.p, 1.1, 7)
    v = strands(q, t, s, half, v, 6 + int(prof[:, 1].max() * KP * 5), 0.72)
    v = v + 0.15 * step(q.rim(0.045), 0.0, 0.7) * step(t, 0.25, 0.6)
    low = 0.25 + 0.14 * t + 0.07 * noise(q.p, 3.0, 9) + 0.16 * q.rim(0.025) - 0.1 * deep + 0.4 * step(q.n[:, 1], -0.15, 0.4)  # сзади чёлка белая, не синяя
    return ramp("fur", np.where(top, v, low))


def pelt(q):
    """Пласт меха на бедре: крупная спокойная грань, пряди вниз, светлая кромка, синий скос к щели."""
    n = way(q.m["out"])
    d = np.array((0.0, 0.0, -1.0)) - n * -n[2]
    d /= np.linalg.norm(d)
    x, y = q.p @ np.cross(d, n), q.p @ d
    face = q.n @ n
    k = np.clip((st(q.m["mid"])[2] - q.p[:, 2]) / 0.5, -1, 1)
    base = 0.79 + 0.6 * q.m["pelt"] + 0.04 * (q.m["tone"] - 0.5) + 0.12 * q.n[:, 2] - 0.05 * k + 0.05 * noise(q.p, 1.0, 7)
    v = locks(x + 0.03 * noise(q.p, 1.6, 4), y, base, np.full(len(x), 0.55))
    v = np.where(face > 0.72, v + 0.1 * step(q.rim(0.045), 0.0, 0.7), 0.42 + 0.1 * q.n[:, 2] + 0.05 * noise(q.p, 2.2, 9))
    return ramp("fur", v)


def undercoat(q, more=0.0):
    """Мех под клоками: глубокий, синий, штрихи вниз; more — светлее на столько."""
    v = 0.47 + more + 0.05 * noise(q.p, 1.0, 5) + 0.07 * q.n[:, 2] - q.m.get("dim", 0) + 0.6 * q.m.get("cap", 0) * step(-q.n[:, 2], 0.3, 0.8)  # срез руки снизу виден в замахе: он светлый
    flat = np.stack([q.n[:, 1], -q.n[:, 0]], -1)
    x = (q.p[:, :2] * flat).sum(1) / np.maximum(np.hypot(*flat.T), 0.2)
    y = np.where(np.abs(q.n[:, 2]) > 0.7, q.p[:, 1], -q.p[:, 2])
    return ramp("fur", locks(x + 0.03 * noise(q.p, 1.6, 4), y, v, np.full(len(x), 0.9)))


def brow(q):
    v = 0.66 + 0.24 * q.n[:, 2] - 0.1 * step(q.r, 585, 604) + 0.05 * noise(q.p, (7, 7, 3), 3) + 0.04 * noise(q.p, 2.0, 5)
    v = np.where(q.n[:, 2] < -0.35, 0.28, v)
    ax = np.abs(q.x)
    v = v - 0.17 * step(q.r - np.interp(ax, (6.5, 27, 54), (588, 569.5, 561)), 1.0, 3.0) * step(ax, 8, 24)
    # штрихи меха вдоль плиты, от переносицы вверх
    t, s = np.clip((ax - 5) / 50, 0, 1), (q.r - (598 - 0.62 * ax)) / 16
    v = strands(q, t, s, np.full(len(t), 0.27), v, 10, 0.5)
    return ramp("fur", v + 0.16 * q.rim(0.045))


# ── кожа ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
NOSTRIL = ((3.4, 622), (5.0, 614), (9.0, 608.2), (14.2, 605.4), (18.6, 607.0), (17.8, 611.8), (12.6, 613.8), (8.0, 618.8))
FOLDS = (((21.5, 607), (24, 614), (31, 618.5), 1.0), ((0, 623), (0, 628), (0, 634), 0.8), ((47, 607), (50, 612), (51, 618), 0.8))


def skin(q):
    ax, part = np.abs(q.x), q.m.get("part")
    v = 0.56 + 0.22 * q.n[:, 2] + 0.06 * noise(q.p, 2.6, 2) + 0.03 * noise(q.p, 6, 4)
    front = q.n[:, 1] < 0.35
    if part in ("lip", "nose", "bridge", "cheek"):
        v = v + 0.08 * step(-q.n[:, 1], 0.2, 0.9)
        for p0, p1, p2, w in FOLDS:
            d = np.minimum(seg(np.column_stack((ax, q.r, ax * 0)), np.array((*p0, 0.0)), np.array((*p1, 0.0)))[0], seg(np.column_stack((ax, q.r, ax * 0)), np.array((*p1, 0.0)), np.array((*p2, 0.0)))[0])
            v = v - 0.17 * np.clip(1.4 - d / w, 0, 1) * front + 0.07 * np.clip(1 - np.abs(d - 2.4 * w) / w, 0, 1) * front
    if part == "lip":  # губа к пасти темнее
        v = v - 0.14 * step(q.r, 627, 635) * (ax < 30)
    if part in ("fold", "lower"):
        v = v - 0.05
    if part == "nose":
        v = v + 0.06
    if part == "cheek":
        v = v - 0.14 * step(q.r, 606, 617)
    v = np.where(q.n[:, 2] < -0.45, v - 0.16, v) + 0.18 * q.rim(0.035)
    col = ramp("skin", v)
    if part in ("nose", "lip"):
        k = poly_in(ax, q.r, NOSTRIL, 1.8) * front
        col = mix(col, mix(np.tile(S.rgb("0D1220"), (len(ax), 1)), S.rgb("3A4A60"), 0.8 * step(ax + (612 - q.r) * 0.6, 16, 24)), k)
        ring = np.clip(1 - np.abs(poly_in(ax, q.r - 1.2, NOSTRIL, 3.0) - 0.5) * 3, 0, 1) * (1 - k) * front * (part == "nose")
        col = mix(col, S.rgb("C9CEDA"), 0.4 * ring)
    if part in ("bridge", "cheek", "lip"):  # тень вокруг глаза: он сидит глубоко
        d = np.hypot((ax - 25) / 15, (q.r - 598) / 9)
        col = mix(col, S.rgb("1B3550"), 0.62 * step(d, 1.5, 0.8))
    if part == "fold":  # к бакам складка светлеет
        col = mix(col, S.rgb("B3C0CC"), 0.45 * step(ax, 37, 43))
    # отсвет пасти на губах и складках изнутри
    glow = np.exp(-np.maximum(np.hypot(q.x / 34, (q.r - 656) / 26) - 0.85, 0) * 6) * (q.n[:, 1] > -0.3) * (part in ("fold", "lower", "lip"))
    return mix(col, S.rgb("4FB9DC"), 0.45 * glow)


def ear(q):
    d = np.linalg.norm(q.p - st(q.m["inner"]), axis=1)
    v = np.where(q.f < 8, 0.62, np.where(q.f < 16, 0.1 + 0.36 * step(d, 0.12, 0.42), 0.46)) + 0.12 * q.n[:, 2] + 0.06 * noise(q.p, (4, 4, 4), 3)
    return ramp("skin", v + 0.24 * q.rim(0.04))


def gum(q):
    return mix(ramp("skin", 0.26 + 0.08 * noise(q.p, 3, 3)), S.rgb("2E86B0"), 0.55 * step(q.n[:, 2], 0.2, 0.8))


# ── свет ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def socket(q):
    d = np.hypot((np.abs(q.x) - 27) / 15, (q.r - 597) / 9)
    col = ramp("glow", 0.13 + 0.36 * np.exp(-np.maximum(d - 0.62, 0) * 3.4) + 0.03 * noise(q.p, 4, 2))
    return mix(col, ramp("skin", 0.3 + 0.06 * noise(q.p, 3, 4)), 0.95 * step(np.abs(q.x), 37, 46))


def eye(q):
    d = np.hypot((np.abs(q.x) - 24.5) / 10, (q.r - 598) / 6)
    return ramp("glow", 0.88 - 0.3 * step(d, 0.15, 1.1) + 0.03 * q.rim(0.03))


def maw(q):
    """Глотка — ледяной свет изнутри: у языка светло-голубая 7DD8E8, вверх и к бокам — в синий 225986."""
    d = np.hypot(q.x / 34, (q.r - 662) / 21)
    k = np.clip(1.2 - 0.95 * d ** 1.4 + 0.08 * noise(q.p, 1.8, 3) + 0.05 * np.sin(q.x * 0.5) * step(q.r, 655, 640), 0, 1)
    return mix(ramp("tongue", 0.4 + 0.5 * k), S.rgb("B8F6FC"), 0.7 * step(k, 0.6, 1.0))


def heart(q):
    v = 0.54 + 0.1 * q.n[:, 2] - 0.12 * step(np.abs(q.n[:, 0]), 0.4, 0.9) + 0.42 * step(np.hypot(q.x / 15, (q.r - 722) / 26), 1.05, 0.1) + 0.05 * noise(q.p, 3, 2) + 0.16 * q.rim(0.04)
    return ramp("glow", v)


_CR = []


def cracks():
    if not _CR:
        import yeti2_arms as A
        import yeti2_body as B
        import yeti2_fur as M
        for line in B.crack_lines() + A.crack_lines() + M.crack_lines():
            _CR.extend((st(p), st(r), w * KP, u * KP) for (p, w), (r, u) in zip(line, line[1:]))
    return _CR


def fire(p):
    """До ближайшей трещины: (расстояние до её края, до середины в долях полуширины)."""
    best, rel = np.full(len(p), 9.0), np.full(len(p), 99.0)
    for a, b, w0, w1 in cracks():
        lo, hi = np.minimum(a, b) - 0.7, np.maximum(a, b) + 0.7
        k = np.nonzero(((p > lo) & (p < hi)).all(1))[0]
        if not len(k):
            continue
        d, t = seg(p[k], a, b)
        w = w0 + (w1 - w0) * t
        best[k], rel[k] = np.minimum(best[k], d - w), np.minimum(rel[k], d / w)
    return best, rel


LAP = (799, 804)  # строки листа, где ядро туловища под поясом становится мехом


def core(q):
    """Дно щелей: у трещины — белое пламя, дальше синий отсвет, в остальных щелях темно."""
    d, rel = fire(q.p)
    v = np.where(rel < 1, 0.86 - 0.2 * np.clip(rel, 0, 1) ** 1.5, 0.62 * np.exp(-np.maximum(d, 0) / 0.05))
    col = ramp("glow", np.maximum(v, 0.07 + 0.04 * noise(q.p, 2, 3)))
    if q.m.get("part") == "arm":  # наруч: щели между плитами не чёрные, а тёмно-серые
        col = mix(col, S.rgb("34475A"), step(v, 0.3, 0.06))
    else:  # спина и поясница: вдали от трещин под мехом камень, а не синяя дыра
        col = mix(col, S.rgb("2C3B4B"), step(q.c, 1530, 1580) * step(v, 0.3, 0.1))
        col = mix(col, undercoat(q, 0.13), step(q.r, *LAP))  # под поясом — мех: во сне и в поклоне спина уходит вперёд и открывает низ ядра
    return col


def rubble(q):
    """Перехват руки: тёмный битый камень — швы рисунком, край камня светлый, по одному шву горит трещина."""
    crack, cell = shards(q.p, (1.9, 1.9, 1.5), 17, 0.05)
    v = 0.42 + 0.22 * (cell - 0.5) + 0.12 * q.n[:, 2] + 0.06 * noise(q.p, 2.2, 2) + 0.03 * noise(q.p, (6, 6, 2.5), 4) + 0.1 * step(crack, 0.02, 0.2)
    col = mix(ramp("stone", v), S.rgb("15202C"), step(crack, 0.35, 0.6))
    d, rel = fire(q.p)
    glow = np.where(rel < 1, 0.86 - 0.2 * np.clip(rel, 0, 1) ** 1.5, 0.62 * np.exp(-np.maximum(d, 0) / 0.05))
    return mix(col, ramp("glow", glow), step(glow, 0.08, 0.45))


# ── лёд, камень, зуб ──────────────────────────────────────────────────────────────────────────────────────────────────
def shards(p, f, seed, w):
    """Прямые изломы: границы клеток Вороного (0 … 1) и случайное число клетки."""
    g = p * np.asarray(f) + seed * 7.3
    f = np.mean(f)
    base = np.floor(g).astype(int)
    f1, f2, own = np.full(len(p), 9.0), np.full(len(p), 9.0), np.zeros(len(p))
    for i in range(27):
        c = base + np.array((i % 3 - 1, i // 3 % 3 - 1, i // 9 - 1))
        r = [_T[(c[:, 0] + 3 * k) % 32, (c[:, 1] + 5 * k) % 32, (c[:, 2] + 7 * k + seed) % 32] * 0.5 + 0.5 for k in (0, 1, 2)]
        d = np.linalg.norm(c + np.stack(r, 1) - g, axis=1)
        near = d < f1
        f2 = np.where(near, f1, np.minimum(f2, d))
        own = np.where(near, r[0], own)
        f1 = np.minimum(f1, d)
    return np.clip(1 - (f2 - f1) / (w * f), 0, 1), own


def ice(q):
    line = [st(p) for p in q.m["line"]]
    total = [0.0]
    for a, b in zip(line, line[1:]):
        total.append(total[-1] + np.linalg.norm(b - a))
    best, t = np.full(len(q.p), 9.0), np.zeros(len(q.p))
    for i, (a, b) in enumerate(zip(line, line[1:])):
        d, k = seg(q.p, a, b)
        m = d < best
        best[m], t[m] = d[m], (total[i] + k[m] * (total[i + 1] - total[i])) / total[-1]
    crack, cell = shards(q.p, 1.25, 4, 0.03)
    v = 0.27 + 0.34 * step(t, 0.05, 1.0) + 0.2 * q.n[:, 2] - 0.1 * q.n[:, 0] * np.sign(q.x) + 0.08 * noise(q.p, 1.3, 2) + 0.14 * (cell - 0.5) + 0.09 * np.sin(q.f * 7.7)
    v = v - 0.24 * (1 - step(t, 0.0, 0.2))
    wob = t + 0.022 * noise(q.p, 2.3, 21) + 0.012 * noise(q.p, 6, 22)
    for i, t0 in enumerate(() if q.m.get("calm") else () if q.m.get("claw") else (0.13, 0.25, 0.38, 0.52, 0.65, 0.79)):  # поперечные трещины по всей длине
        d = np.abs(wob - t0)
        v = v + (0.3 - 0.05 * (i % 2)) * np.clip(1.3 - d / 0.0045, 0, 1) * step(noise(q.p, 1.6, 30 + i), -0.45, -0.1) + 0.06 * np.exp(-d / 0.02)
    smooth = q.m.get("calm") or q.m.get("claw")  # коготь и кристалл локтя — цельные: без сетки трещин, свет держат рёбра
    v = v + (0.03 if smooth else 0.12) * crack * step(noise(q.p, 1.1, 6), -0.4, 0.3) + 0.09 * step(noise(q.p, 1.7, 9), 0.05, 0.5)
    v = v + (0.36 if q.m.get("calm") else 0.27) * step(q.rim(0.045, 0.35), 0.1, 0.8) * (1 - (0 if smooth else 0.75) * step(t, 0.55, 0.8))
    return ramp("ice", v)


def stone(q):
    if q.m.get("part") == "pit":
        return rubble(q)
    mid = q.m.get("mid")
    v = 0.55 - q.m.get("dark", 0) + 0.13 * (q.m["tone"] - 0.5) + 0.2 * q.n[:, 2] + 0.09 * noise(q.p, 1.2, 2) + 0.05 * noise(q.p, (6, 6, 2.5), 4)
    if mid is not None:
        v = v + 0.16 * np.clip((q.p[:, 2] - st(mid)[2]) / 0.5, -1, 1)  # верх плиты светлее, низ темнее
    v = v - 0.13 * step(q.r, 742, 800) * step(q.n[:, 1], 0.6, -0.4) * (np.abs(q.x) < 125) * (q.r < 840)  # живот темнее груди
    crack, cell = shards(q.p, 0.9, 12, 0.018)
    v = v + 0.1 * (cell - 0.5) - 0.1 * crack * step(noise(q.p, 0.8, 5), 0.0, 0.3)
    chip = step(noise(q.p, 3.2, 8), 0.3, 0.42) * np.clip(1 - q.edge / 0.16, 0, 1)
    v = v + 0.12 * chip + 0.17 * step(q.rim(0.045, 0.8), 0.15, 0.7) * step(noise(q.p, 2.1, 19), -0.7, 0.2)
    col = ramp("stone", v)
    if q.m.get("crest"):  # гребень наруча: внизу камень, к острию — светлый лёд
        a, b = (st(p) for p in q.m["line"])
        t = np.clip((q.p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1) + 0.12 * noise(q.p, 1.6, 31)
        col = mix(col, ramp("ice", 0.52 + 0.34 * t + 0.16 * q.n[:, 2] + 0.06 * noise(q.p, (5, 5, 1.5), 8) + 0.14 * q.rim(0.045)), step(t, 0.28, 0.72))
    if q.m.get("pale"):  # наколенник: светлый, почти как мех
        if q.m.get("knee"):  # передняя и верхняя грани светлые, нижние — в тени, как на листе; без сетки сколов
            v = np.choose(np.minimum(q.f, 6).astype(int), (0.86, 0.92, 0.74, 0.62, 0.5, 0.6, 0.5)) + 0.04 * noise(q.p, 1.5, 3) + 0.03 * noise(q.p, (7, 7, 2.5), 4) + 0.12 * step(q.rim(0.05, 0.4), 0.1, 0.7)
        col = mix(col, ramp("fur", v + 0.04), q.m["pale"])
    if mid is None or not (q.m.get("sides") or q.m.get("out")):
        return col
    d, _ = fire(q.p)
    side = q.f < q.m["sides"] if q.m.get("sides") else step(q.n @ way(q.m["out"]), 0.8, 0.6)
    return mix(col, S.rgb("49C6E8"), 0.7 * np.exp(-np.maximum(d, 0) / 0.05) * side)  # отсвет — только на скосах у щели


def tooth(q):
    """Зуб: у десны серо-синий, к концу светлый и тёплый; снизу и изнутри — отсвет пасти."""
    up = q.p[:, 2].mean() > V(0, 0, 655)[2]
    t = np.clip((q.r - 628) / 28 if up else (690 - q.r) / 28, 0, 1)
    v = 0.36 + 0.4 * step(t, 0.0, 0.75) + 0.07 * noise(q.p, (9, 9, 2), 3) - 0.14 * step(q.n[:, 1], 0.1, 0.8) + 0.05 * q.n[:, 2] + 0.14 * q.rim(0.03)
    glow = np.exp(-(((q.r - 660) / 12) ** 2)) * step(np.abs(q.x), 24, 14)
    return mix(ramp("tooth", v), S.rgb("6FD0EA"), 0.3 * glow)


def tongue(q):
    """Язык, нёбо и внутренняя щека — ледяные: в глубине светло-голубые от света глотки, к краям пасти тёмно-синие; по языку ложбинка и бугорки."""
    deep = step(q.c, 1342, 1372)
    if q.m["part"] == "roof":
        v = 0.3 + 0.38 * deep + 0.08 * step(q.n[:, 1], 0.35, -0.5) + 0.04 * noise(q.p, 3, 2) + 0.14 * q.rim(0.03) - 0.1 * step(np.abs(q.x), 14, 28)
    elif q.m["part"] == "cheek":
        v = 0.36 + 0.36 * np.exp(-(((q.r - 659) / 17) ** 2) - (((q.c - 1364) / 20) ** 2)) + 0.035 * np.where(q.f % 2 == 0, 1, -1) + 0.05 * noise(q.p, 3, 2) + 0.08 * q.rim(0.03)
    else:
        v = 0.68 + 0.22 * deep + 0.12 * q.n[:, 2] - 0.09 * np.exp(-((q.x / 2.2) ** 2)) - 0.12 * step(np.abs(q.x), 9, 22) + 0.05 * noise(q.p, 9, 5) + 0.14 * q.rim(0.03)
    return ramp("tongue", v)


def grey(q):
    return ramp("stone", 0.6 + 0.1 * q.n[:, 2])


def cool(q, col, kind):
    """Ниже пояса камень и лёд синее: тень от туловища и снег снизу. Мех остаётся белым (владелец 2026-12-30)."""
    k = 0.6 * step(q.r, 800, 900) * (np.abs(q.x) < 150) * (KIND[kind] != "fur") * (0 if q.m.get("pale") else 1)
    if KIND[kind] == "fur":  # ноги освещены слабее груди: мех здесь белее, чтобы на кадре ноги были не темнее
        up = (0.16 * step(q.r, 800, 880) * (np.abs(q.x) < 150))[:, None]
        return 1 - (1 - col) * (1 - 2.2 * up) + up * np.array((-0.05, 0.0, 0.05), np.float32)
    return col * (1 + k[:, None] * np.array((-0.1, 0.03, 0.12), np.float32))


HOW = {"fur": fur, "furD": undercoat, "brow": brow, "skin": skin, "ear": ear, "gum": gum, "socket": socket, "eye": eye, "maw": maw, "heart": heart, "core": core, "tooth": tooth, "ice": ice, "stone": stone, "grey": grey, "tongue": tongue}


# ── картинка ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def key3(p):
    return (round(p[0], 3), round(p[1], 3), round(p[2], 3))


def owners(me, a):
    """Для каждой грани меша — деталь и её исходная грань: по местам вершин (номера после удаления невидимых граней уже другие)."""
    where = {}
    for i, (_, faces, _, _) in enumerate(a.shapes):
        for j, (vs, _) in enumerate(faces):
            for p in vs:
                where.setdefault(key3(p), set()).add((i, j))
    out, keys = [], list(a.colors)
    for f in me.polygons:
        got = [where.get(key3(me.vertices[i].co), set()) for i in f.vertices]
        both = set.intersection(*got)
        kind, group = keys[f.material_index], a.face_groups[f.index]
        both = [q for q in both if a.shapes[q[0]][2] == kind and a.shapes[q[0]][3] == group]
        best = max(both, key=lambda q: a.shapes[q[0]][1][q[1]][1].dot(f.normal), default=None)
        out.append(best)
    return out


def sharp(shape):
    """Острые выпуклые рёбра исходных граней детали: {грань: [(точка, точка)]}."""
    pair = {}
    for j, (vs, n) in enumerate(shape[1]):
        for i in range(len(vs)):
            pair.setdefault(frozenset((key3(vs[i - 1]), key3(vs[i]))), []).append((j, n, vs[i - 1], vs[i], sum(vs, Vector()) / len(vs)))
    out = {}
    for row in pair.values():
        if len(row) != 2 or row[0][1].dot(row[1][1]) > 0.94:
            continue
        (j, n, p, q, _), (k, _, _, _, c) = row
        if n.dot(c - p) < 0:  # соседняя грань уходит вниз — ребро выпуклое
            for f in (j, k):
                out.setdefault(f, []).append((np.array(p), np.array(q)))
    return out


def pack(rects, side):
    spot, x, y, h = {}, 0, 0, 0
    for i in sorted(rects, key=lambda i: -rects[i][1]):
        w, q = rects[i]
        if x + w > side:
            x, y, h = 0, y + h, 0
        if y + q > side:
            return None
        spot[i], x, h = (x, y), x + w, max(h, q)
    return spot


def after(obj, a):
    if GREY:
        return
    t0 = time.time()
    me, pad = obj.data, 3
    axes, rects = {}, {}
    for f in me.polygons:
        pts = [me.vertices[i].co for i in f.vertices]
        n = f.normal.copy()
        e = max((pts[i] - pts[i - 1] for i in range(len(pts))), key=lambda q: q.length).normalized()
        b = n.cross(e)
        u, v = [p.dot(e) for p in pts], [p.dot(b) for p in pts]
        axes[f.index] = (np.array(n), np.array(e), np.array(b), min(u), min(v), pts[0].dot(n), list(zip(u, v)))
        rects[f.index] = (int((max(u) - min(u)) * PX) + 2 * pad + 2, int((max(v) - min(v)) * PX) + 2 * pad + 2)
    side = next(s for s in (1024, 2048, 3072, 4096, 6144, 8192, 12288) if pack(rects, s))
    spot = pack(rects, side)
    attr = me.attributes.new("yeti_uv", "FLOAT_VECTOR", "CORNER")
    for f in me.polygons:
        _, e, b, u0, v0, _, _ = axes[f.index]
        for li in f.loop_indices:
            p = np.array(me.vertices[me.loops[li].vertex_index].co)
            attr.data[li].vector = ((spot[f.index][0] + pad + (p @ e - u0) * PX) / side, (spot[f.index][1] + pad + (p @ b - v0) * PX) / side, 0)
    parts = {}
    for f, o in zip(me.polygons, owners(me, a)):
        parts.setdefault(o[0] if o else -1 - f.material_index, []).append((f.index, o[1] if o else 0))
    keys = list(a.colors)
    image = np.zeros((side * side, 4), np.float32)
    image[:, 3] = 1
    for i, rows in parts.items():
        shape = a.shapes[i] if i >= 0 else ([], [], keys[-1 - i], None)
        hard = sharp(shape) if i >= 0 else {}
        P, N, FC, E, IDX = [], [], [], [], []
        for fi, orig in rows:
            n, e, b, u0, v0, d, poly = axes[fi]
            w, h = rects[fi]
            X, Y = np.meshgrid(np.arange(w), np.arange(h))
            u, v = (X.ravel() + 0.5 - pad) / PX + u0, (Y.ravel() + 0.5 - pad) / PX + v0
            keep, near = np.zeros(len(u), bool), np.zeros(len(u), bool)  # внутри контура (он бывает и вогнутым) или у самого края
            for m in range(len(poly)):
                (ax, ay), (bx, by) = poly[m - 1], poly[m]
                with np.errstate(divide="ignore", invalid="ignore"):
                    keep ^= ((ay > v) != (by > v)) & (u < (bx - ax) * (v - ay) / (by - ay) + ax)
                k = np.clip(((u - ax) * (bx - ax) + (v - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 or 1), 0, 1)
                near |= np.hypot(u - ax - k * (bx - ax), v - ay - k * (by - ay)) < (pad - 0.4) / PX
            keep |= near
            u, v = u[keep], v[keep]
            p = u[:, None] * e + v[:, None] * b + d * n
            edge = np.full(len(p), 9.0)
            for q0, q1 in hard.get(orig, ()):
                edge = np.minimum(edge, seg(p, q0, q1)[0])
            P.append(p)
            N.append(np.tile(n, (len(p), 1)))
            FC.append(np.full(len(p), orig))
            E.append(edge)
            IDX.append((spot[fi][1] + Y.ravel()[keep]) * side + spot[fi][0] + X.ravel()[keep])
        q = Spot(np.concatenate(P), np.concatenate(N), np.concatenate(FC), np.concatenate(E), META.get(i, {"tone": 0.5}), shape, 100 + i)
        image[np.concatenate(IDX), :3] = np.clip(cool(q, HOW[shape[2]](q), shape[2]), 0, 1)
    img = bpy.data.images.new("yeti_color", side, side, alpha=False)
    img.pixels.foreach_set(image.ravel())
    img.update()
    img.pack()  # иначе в сохранённой сцене картинка пустая
    lap = GROUND - LAP[0]
    for f in me.polygons:  # мех под поясом не светится, как остальное ядро
        if keys[f.material_index] == "core" and a.face_groups[f.index] == "Torso" and max(me.vertices[i].co.z for i in f.vertices) < (lap + 8) * KP:
            f.material_index = keys.index("furD")
    for k, mat in zip(keys, a.materials):
        nt = mat.node_tree
        at = nt.nodes.new("ShaderNodeAttribute")
        at.attribute_name = "yeti_uv"
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image, tex.extension = img, "EXTEND"
        nt.links.new(at.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], nt.nodes["RingShade"].inputs["Color1"])
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        if k in ("ice", "eye", "heart", "tooth"):
            bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.42, 0.25
    print(f"YETI_PAINT граней {len(me.polygons)}, без детали {sum(len(r) for i, r in parts.items() if i < 0)}, картинка {side}, {time.time() - t0:.0f} с")
