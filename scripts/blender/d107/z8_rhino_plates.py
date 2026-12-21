"""Ледяной носорог: светлые щитки доспеха чуть темнее в карте цвета (дизайнер, 2026-12-21).

В сцене поимки зоны 8 светлые щитки уходили в сплошной белый (ярче 240 — около половины площади). Карта правится после
запекания: у частей с доспехом (PARTS) светлые серо-голубые точки развёртки темнеют тем сильнее, чем они ярче, — тёмные
плиты, тело, лёд рога, трещины, копыта и брови не меняются. Золотая карта Легендарного — отдельная, её скрипт не трогает.
После нового запекания (d107_boss_export.py bake) запустить снова; карта с правкой помечена, дважды не темнеет.

Запуск: "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
    --python scripts/blender/d107/z8_rhino_plates.py -- [папка для проверки вместо карт]
Зависит от Blender 5.2 (развёртка из FBX) и numpy; карты — assets/textures/monsters/d107.
"""

import os
import sys

import bpy
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TEX = os.path.join(REPO, "assets", "textures", "monsters", "d107")
FBX = os.path.join(REPO, "assets", "models", "monsters", "d107")
FACES = ("Z8FrosthornRhino", "Z8FrosthornRhinoStern")
PARTS = ("Body", "UpperFL", "UpperFR", "ThighBL", "ThighBR")  # спина и щиты; наручи, копыта и голова — как были
LOW, HIGH = 120.0, 215.0  # яркость точки (0…255): до LOW — как есть, от HIGH — во всю силу
PAD = 5  # точек поля вокруг островка развёртки
DARK = 0.72  # множитель самых светлых точек
SAT = 0.42  # насыщеннее — уже не доспех (тело, лёд, трещины)
MARK = os.path.join(TEX, "Z8FrosthornRhino_plates.txt")  # какие карты уже с правкой (размер файла)


def pixels(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = "Non-Color"
    a = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], img.channels)
    return img, a


def uv_mask(face, n):
    """Точки развёртки частей PARTS (строка 0 — низ, как в Image.pixels)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(FBX, face + ".fbx"))
    mask, other = np.zeros((n, n), bool), np.zeros((n, n), bool)
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        layer = mask if o.name.rsplit("_", 1)[-1] in PARTS else other
        o.data.calc_loop_triangles()
        uv = np.array([d.uv[:] for d in o.data.uv_layers.active.data]) * n
        for t in o.data.loop_triangles:
            p = uv[list(t.loops)]
            x0, y0 = np.floor(p.min(0) - 1.5).astype(int).clip(0, n - 1)
            x1, y1 = np.ceil(p.max(0) + 1.5).astype(int).clip(1, n)
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            u, v = p[1] - p[0], p[2] - p[0]
            inside, sign = np.ones(gx.shape, bool), 1.0 if u[0] * v[1] - u[1] * v[0] >= 0 else -1.0
            for i in range(3):  # с полем в точку: край островка темнеет вместе с ним
                a, b = p[i], p[(i + 1) % 3]
                d = sign * ((b[0] - a[0]) * (gy - a[1]) - (b[1] - a[1]) * (gx - a[0]))
                inside &= d >= -1.0 * np.hypot(*(b - a))
            layer[y0:y1, x0:x1] |= inside
    near = mask
    for _ in range(PAD):  # поля вокруг островков (издали они подмешиваются к краю) — вместе с ними
        near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
    return mask | (near & ~other)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = args[0] if args else TEX
    done = open(MARK, encoding="utf-8").read().split() if os.path.exists(MARK) else []
    for face in FACES:
        src = os.path.join(TEX, face + "_color.png")
        if f"{face}:{os.path.getsize(src)}" in done:
            print(face, "— уже с правкой, пропущено")
            continue
        mask = uv_mask(face, pixels(src)[0].size[0])
        img, a = pixels(src)
        rgb = a[..., :3] * 255.0
        y = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        hi, lo = rgb.max(-1), rgb.min(-1)
        cool = rgb[..., 2] >= rgb[..., 0]  # холодный цвет: клыки и дужка остаются
        plate = mask & cool & ((hi - lo) / np.maximum(hi, 1.0) < SAT) & (y > LOW)
        k = np.clip((y - LOW) / (HIGH - LOW), 0.0, 1.0)
        k = np.where(plate, 1.0 - (1.0 - DARK) * k * k * (3.0 - 2.0 * k), 1.0)
        a[..., :3] *= k[..., None]
        img.pixels.foreach_set(a.ravel())
        img.filepath_raw, img.file_format = os.path.join(out, face + "_color.png"), "PNG"
        img.save()
        size = os.path.getsize(img.filepath_raw)
        done.append(f"{face}:{size}")
        print(f"{face}: щитки {plate.mean() * 100:.1f} % карты, яркость {np.median(y[plate]):.0f} → "
              f"{np.median((y * k)[plate]):.0f}")
    if out == TEX:
        with open(MARK, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(done) + "\n")


main()
