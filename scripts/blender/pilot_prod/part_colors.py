"""Цвет каждой части монстра D78 для Part-версии (один блок на часть цветом части — решение владельца 2026-12-01).

Читает готовый FBX (assets/models/monsters/<набор>/<ID>.fbx) и его карту цвета (assets/textures/monsters/<набор>/
<ID>_color.png — та же, что загружена; у обычных загружено её 512² уменьшение), берёт цвет карты в 7 точках UV
каждого треугольника и выбирает цвет, занимающий наибольшую видимую игроку площадь части: бока — полностью, верх —
вполовину, днище — нет. Группы цветов — оттенок по 12 секторам, серые — по яркости (запечённая тень не дробит один
цвет); итог — среднее настоящих цветов группы по площади. Пишет assets/models/monsters/<набор>/<ID>.colors.json
{часть: "RRGGBB"}; больше ничего не меняет.
Запуск: blender --background --factory-startup --python scripts/blender/pilot_prod/part_colors.py --
  <repo> [set=junk] [ID ...]
Набор: set=pilot (по умолчанию; пилот П0) или set=junk (Свалка, Э3); без ID — все модели набора (<ID>.rig.json).
"""

import colorsys
import json
import math
import os
import sys

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO = os.path.abspath(ARGS[0] if ARGS else os.getcwd())  # Blender читает картинки по абсолютному пути
OPTS = dict(a.split("=", 1) for a in ARGS[1:] if "=" in a)
SET = OPTS.get("set", "pilot")  # набор: пилот П0, Свалка (Э3)…
MODELS = os.path.join(REPO, "assets", "models", "monsters", SET)
TEX = os.path.join(REPO, "assets", "textures", "monsters", SET)
IDS = [a for a in ARGS[1:] if "=" not in a] or sorted(
    f[: -len(".rig.json")] for f in os.listdir(MODELS) if f.endswith(".rig.json"))
# точки на треугольнике (барицентрические): середина, у вершин и на серединах сторон
SAMPLES = [(1 / 3, 1 / 3, 1 / 3), (2 / 3, 1 / 6, 1 / 6), (1 / 6, 2 / 3, 1 / 6), (1 / 6, 1 / 6, 2 / 3),
           (0.45, 0.45, 0.1), (0.1, 0.45, 0.45), (0.45, 0.1, 0.45)]


def part_colors(cid):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, f"{cid}.fbx"))
    img = bpy.data.images.load(os.path.join(TEX, f"{cid}_color.png"))
    img.colorspace_settings.name = "sRGB"
    w, h = img.size
    px = list(img.pixels)  # RGBA 0…1 как в файле (8-битная PNG: байт / 255, без перевода в линейный цвет)
    out = {}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        part = o.name.split("_", 2)[2]
        uv = o.data.uv_layers.active.data
        bins = {}
        o.data.calc_loop_triangles()
        for tri in o.data.loop_triangles:
            uvs = [uv[i].uv for i in tri.loops]
            n = tri.normal  # после импорта FBX вверх — +Z Blender
            # видно игроку: бока — полностью, верх — вполовину, низ — нет (днище не решает цвет части)
            seen = math.hypot(n.x, n.y) + 0.5 * max(n.z, 0.0)
            a = tri.area * seen / len(SAMPLES)
            for wa, wb, wc in SAMPLES:  # несколько точек на треугольник: на крупной грани запечены и полосы, и фон
                u = wa * uvs[0][0] + wb * uvs[1][0] + wc * uvs[2][0]
                v = wa * uvs[0][1] + wb * uvs[1][1] + wc * uvs[2][1]
                x = min(w - 1, max(0, int(u * w)))
                y = min(h - 1, max(0, int(v * h)))
                k = (y * w + x) * 4
                rgb = px[k:k + 3]
                hue, sat, val = colorsys.rgb_to_hsv(*rgb)
                # группа — оттенок (12 секторов), серые — по яркости: запечённая тень не дробит один цвет на много групп
                key = ("серый", round(val * 4)) if sat < 0.2 or val < 0.12 else ("цвет", round(hue * 12) % 12)
                b = bins.setdefault(key, [0.0, 0.0, 0.0, 0.0])
                b[0] += a
                for n in range(3):
                    b[n + 1] += rgb[n] * a
        area, r, g, bl = max(bins.values(), key=lambda b: b[0])
        out[part] = "".join(f"{round(max(0.0, min(1.0, c / area)) * 255):02X}" for c in (r, g, bl))
    path = os.path.join(MODELS, f"{cid}.colors.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"[colors] {cid}: {len(out)} частей → {path}")
    print("[colors] " + ", ".join(f"{k} {v}" for k, v in sorted(out.items())))


for cid in IDS:
    part_colors(cid)
print("COLORS_OK")
