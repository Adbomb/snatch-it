"""Три перекраски босса для комикса боя (D139, D142): тот же рисованный шейдер, что у старого пса
(docs/boss_fight_draft/fx_komiks.js, toonMat), только считается без three.js: свет удара, штриховка и линии тушью
запекаются по развёртке в позе середины рисунка.
Вход: <меши.npz> — треугольники частей в осях сустава (Roblox), развёртка и нормали
(scripts/blender/bosses2/boss2_meshdump.py); <бой.json> — позы частей по кадрам (scripts/bosses2/dog_flex_fight.py); карты цвета и свечения — assets/textures/art/<босс>/.
Выход: assets/textures/art/boss1dog2_comic/<босс>_<карта>_<рисунок>.png, 1024, 256 цветов.
Запуск: python scripts/bosses2/comic_maps.py <меши.npz> <бой.json> [--size 2048]"""

import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BOSS = "Boss1Dog2Flex"
OUT = os.path.join(ROOT, "assets", "textures", "art", "boss1dog2_comic")
SCALE = 2.0325  # рост пса в бою
SHOTS = (  # рисунок, миг T, свет: Ловибум или точка удара, даль света, порог
    ("1_zamah", 31.47, "ball", 26, 0.42),
    ("2_kasanie", 33.18, "hit", 24, 0.40),
    ("3_otdacha", 34.46, "hit", 34, 0.36),
)
PAL = (  # мех свет, мех тень, белое свет, белое тень
    ("2b4cc4", "060a20", "e6f7ff", "4259a8"),
    ("2f4bb8", "0a1030", "ffffff", "9fb2ea"),
    ("2a55d8", "081040", "ffffff", "86b4ff"),
)


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def hexc(s):
    return lin([int(s[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def step(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def rnd(i):
    x = np.sin(i * 127.1) * 43758.5453
    return x - np.floor(x)


def fur(s):
    i = np.floor(s)
    return rnd(i) * (1 - np.abs((s - i) * 2 - 1))


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def paint_uv(tris_uv, size):
    """Номер треугольника и барицентрики на каждую точку карты (0 — пусто), с запасом в точку по краям."""
    who = np.full((size, size), -1, np.int32)
    bar = np.zeros((size, size, 3), np.float32)
    for n, t in enumerate(tris_uv):
        p = np.stack([t[:, 0] * size - 0.5, (1 - t[:, 1]) * size - 0.5], -1)
        lo, hi = np.floor(p.min(0)).astype(int) - 1, np.ceil(p.max(0)).astype(int) + 1
        lo, hi = np.maximum(lo, 0), np.minimum(hi, size - 1)
        area = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        if abs(area) < 1e-9 or (hi < lo).any():
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        w1 = ((x - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (y - p[0, 1])) / area
        w2 = ((p[1, 0] - p[0, 0]) * (y - p[0, 1]) - (x - p[0, 0]) * (p[1, 1] - p[0, 1])) / area
        w0 = 1 - w1 - w2
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        yy, xx = y[inside], x[inside]
        who[yy, xx] = n
        bar[yy, xx] = np.stack([w0, w1, w2], -1)[inside]
    return who, bar


def fwidth(q, who):
    """Насколько величина меняется на соседнюю точку той же грани."""
    out = np.zeros_like(q)
    for ax in (0, 1):
        d = np.abs(np.diff(q, axis=ax, append=np.take(q, [-1], ax)))
        same = np.diff(who, axis=ax, append=np.take(who, [-1], ax)) == 0
        d = np.where(same, d, 0)
        out += np.maximum(d, np.roll(d, 1, ax))
    return out


def main():
    mesh, rows = np.load(sys.argv[1]), json.load(open(sys.argv[2]))
    times = sorted(rows["new"], key=int)
    fight = {"frames": [int(f) for f in times], "js": [rows["new"][f] for f in times], "size": [rows["sizes"][f] for f in times]}
    size = int(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 2048
    rig = json.load(open(os.path.join(ROOT, "assets/models", BOSS + ".rig.json"), encoding="utf-8"))
    clip = json.load(open(os.path.join(ROOT, "assets/models/Boss1_DogFight/clip.json"), encoding="utf-8"))
    hit = np.array([1.192, 20.157, 31.867])  # Config/BossFight HitPoint
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None

    def turn(q):
        x, y, z, w = q
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

    for group in ("Head", "Body", "Limbs"):
        if only and only != group:
            continue
        parts = [n for n in rig["order"] if rig["parts"][n]["map"] == group]
        P = np.concatenate([mesh[n + "_P"] for n in parts])
        U = np.concatenate([mesh[n + "_U"] for n in parts])
        N = np.concatenate([mesh[n + "_N"] for n in parts])
        part = np.concatenate([np.full(len(mesh[n + "_P"]), i) for i, n in enumerate(parts)])
        who, bar = paint_uv(U, size)
        on = who >= 0
        p = np.einsum("...k,...kj->...j", bar, P[who])  # место в осях сустава
        pn = N[who]
        folder = os.path.join(ROOT, "assets/textures/art", BOSS)
        tex = Image.open(os.path.join(folder, f"{BOSS}_{group}_color.png")).convert("RGB").resize((size, size), Image.LANCZOS)
        tex = tex.filter(ImageFilter.MedianFilter(9))  # крап и ржавчина — не рисунок
        glow = Image.open(os.path.join(folder, f"{BOSS}_{group}_glow.png")).convert("L").resize((size, size), Image.LANCZOS)
        rgb8 = np.asarray(tex, float) / 255
        col, hot = lin(rgb8), np.asarray(glow, float) / 255 > 0.25
        y = col @ [0.3, 0.59, 0.11]
        top, low = rgb8.max(-1), rgb8.min(-1)
        sat = (top - low) / np.maximum(top, 1e-3)
        warm = rgb8[..., 0] - rgb8[..., 2]
        white = (y > 0.36) & (sat < 0.45)  # клыки, когти, шипы
        steel = ~white & (sat < 0.24) & (y > 0.05)  # броня и цепи
        red = (rgb8[..., 0] > 0.3) & (rgb8[..., 1] < 0.42 * rgb8[..., 0]) & ~hot
        gold = hot & (warm > 0.2)
        near = max(1, round(0.0017 * size))
        edge = np.zeros_like(y)
        for ax in (0, 1):
            edge += np.abs(np.roll(y, near, ax) - np.roll(y, -near, ax))
        for (name, t, light, far, th), pal in zip(SHOTS, PAL):
            i = min(range(len(fight["frames"])), key=lambda k: abs(fight["frames"][k] - t * 60))
            R = np.stack([turn([*fight["js"][i][n][3:7]]) for n in parts])
            C = np.stack([fight["js"][i][n][:3] for n in parts])
            z = SCALE * fight["size"][i]
            which = part[who]
            w = np.einsum("...ij,...j->...i", R[which], p) * z + C[which]
            n_ = unit(np.einsum("...ij,...j->...i", R[which], pn))
            if light == "ball":
                b = clip["lovibum"][max(k for k, f in enumerate(clip["t"]) if f <= t * 60 + 1e-6)]
                L = np.array(b[:3]) + turn(b[3:7]) @ [0, 1.5, 0]
            else:
                L = hit + [1.6, 0.6, -1.2]
                if name.startswith("3"):
                    head = np.array(fight["js"][i]["Head"][:3])
                    chest = np.array(fight["js"][i]["Torso"][:3])
                    L = L + (chest + (head - chest) * 0.6 + [7, 3, -3] - L) * 0.55
            l_ = L - w
            d = np.linalg.norm(l_, axis=-1)
            a = np.where(np.abs(n_[..., 1:2]) > 0.9, [1.0, 0, 0], [0, 1.0, 0])
            A = unit(np.cross(n_, a))
            B = np.cross(n_, A)
            dot = (n_ * l_).sum(-1)
            r = -(l_ - n_ * dot[..., None])
            fan = np.arctan2((r * A).sum(-1), (r * B).sum(-1))
            f = fur(fan * 17) * 0.6 + fur(fan * 43 + 7) * 0.4
            q = np.maximum(dot / d * 1.25, 0) * (1 - step(far * 0.25, far, d)) + 0.30 * np.maximum(n_ @ unit(np.array([0.55, 0.75, -0.35])), 0)
            q = q + (f - 0.34) * 0.42
            e = np.minimum(fwidth(q, who), 0.2) + 0.004
            lit = step(th - e, th + e, q)
            g = np.abs(pn)
            c = np.where(g[..., 1:2] > 0.7, p[..., [0, 2]], np.where(g[..., :1] > 0.7, p[..., [2, 1]], p[..., [0, 1]]))
            s = (c[..., 0] + c[..., 1] * 0.8) * 3.2 + 0.25 * np.sin(c[..., 1] * 3)
            saw = np.abs(s - np.floor(s) - 0.5) * 2
            k = np.clip((th - q) / th * 1.15, 0, 0.62) * (0.8 + 0.4 * rnd(np.floor(s)))
            ez = np.minimum(fwidth(s, who) * 2, 0.5) + 1e-4
            ink = (1 - lit) * (1 - step(k - ez, k + ez, saw))
            fa, fb, wa, wb = map(hexc, pal)
            black = np.array([0.001, 0.002, 0.008])
            la, sh = np.broadcast_to(fa, col.shape).copy(), np.broadcast_to(fb, col.shape).copy()
            la[steel], sh[steel] = fa * 0.45 + wa * 0.42, fb * 1.2 + wb * 0.10
            la[white], sh[white] = wa, wb
            la[red], sh[red] = hexc("d01f3c"), hexc("3a0616")
            la[gold], sh[gold] = (1.0, 0.55, 0.05), (0.75, 0.30, 0.02)
            dark = (y < 0.02) & ~red & ~gold
            la[dark], sh[dark] = fb * 1.6, black * 0.8
            o = sh + (la - sh) * lit[..., None]
            line = np.where((white | steel)[..., None], fa * 0.45, black)
            ink = np.where(gold, 0, ink)
            o = o + (line - o) * ink[..., None]
            o = o + (np.array([0.004, 0.008, 0.04]) - o) * (step(0.05, 0.13, edge) * 0.8)[..., None]
            save(o, on, os.path.join(OUT, f"{BOSS}_{group}_{name}.png"))
    print("COMIC_MAPS готово")


def save(o, on, path):
    """2048 → 1024 по непустым точкам, края развёртки растянуты в пустоту, 256 цветов."""
    size = o.shape[0]
    f = size // 1024
    k = on[..., None].astype(float)

    def pool(x):
        return x.reshape(1024, f, 1024, f, -1).sum((1, 3))
    w = pool(k)
    rgb, full = pool(srgb(o) * k) / np.maximum(w, 1e-6), w[..., 0] > 0
    for _ in range(12):
        n, c = np.zeros_like(rgb), np.zeros(full.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q = np.roll(full, (dy, dx), (0, 1))
            n += np.roll(rgb, (dy, dx), (0, 1)) * q[..., None]
            c += q
        new = ~full & (c > 0)
        rgb[new] = n[new] / c[new][:, None]
        full |= new
    rgb[~full] = rgb[full].mean(0)
    im = Image.fromarray((rgb * 255).round().astype("uint8"), "RGB").quantize(256, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE)
    im.save(path, optimize=True)
    print(os.path.basename(path), os.path.getsize(path), "байт")


if __name__ == "__main__":
    main()
