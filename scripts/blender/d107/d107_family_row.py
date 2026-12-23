"""D107 · новый вид в одном ряду с принятыми: один свет, один ракурс (3/4 и спереди), один рост в кадре.

Зачем: проверка до показа (навык new-monster, шаг 2) — лист и замеры могут сойтись, а стиля семьи нет (пантера, 2026-12-23).
Что смотреть: уступы и острые рёбра; на теле 3–4 цвета; цвета такие же сочные; на теле есть скруглённые контуры D39. Печатает по каждому виду насыщенность
(HSV, медиана по модели) и цвета, которые занимают больше 4 % кадра 3/4.

Запуск (PY — venv инструментов): PY scripts/blender/d107/d107_family_row.py <slug> [--mood kind|stern] [--out <файл.png>]
  [--with z4_wolf_boss,z5_boar_kirin,z3_kirin_boss] [--fresh] [--close <файл.png>]
--close — ещё лист «плечо и бедро крупно» тех же видов: виден ли контур D39 и чистые ли грани.
Кадры принятых видов хранятся в assets/concepts/monsters/d107/_ryad/ (не в git), --fresh снимает их заново.
Зависит от: Blender (путь — d107_render.py), модули видов D107, art_style.py, z4_stump_boss.py (cycles), Pillow.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FAMILY = "z4_wolf_boss,z5_boar_kirin,z3_kirin_boss"
SHOTS = (("q34", -40, 0.3), ("front", 0, 0.12))  # имя, поворот, высота камеры в долях охвата
CLOSE = (("shoulder", "UpperFL", "WingL"), ("hip", "ThighBL", "ThighL"))  # имя, сустав (у двуногого — второй): крупные кадры сбоку-спереди
RISE = 4.6  # рост, под который поставлен свет студии; у других свет и камера отодвигаются во столько же раз


def shoot(slug, out):
    """Внутри Blender: модель вида, свет и камера по её росту, кадры и маски."""
    import importlib
    import math

    import bpy
    from mathutils import Vector

    sys.path[:0] = [HERE, os.path.dirname(HERE)]
    import art_style as S
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mod = importlib.import_module(slug)
    from z4_stump_boss import cycles
    col = bpy.data.collections.new("row")
    bpy.context.scene.collection.children.link(col)
    a = mod.build()
    obj = a.build(col)
    emit = getattr(mod, "EMIT", {})
    for i, key in enumerate(a.colors):
        if key in mod.GLOW:
            nodes = a.materials[i].node_tree.nodes
            next(n for n in nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = emit.get(key, 0.6)
    lo, hi = S.bounds(obj)
    k = (hi.z - lo.z) / RISE
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58
    cycles(prev.scene)
    for light, loc in prev.lights:
        light.location, light.data.size, light.data.energy = loc * k, light.data.size * k, light.data.energy * k * k
        light.rotation_euler = (light.location - Vector((0, 0, 1.5 * k))).to_track_quat("Z", "Y").to_euler()
    turn = bpy.data.objects.new("Turn", None)  # поворачиваются камера и свет, а не модель: контуры — в мировых осях
    bpy.context.scene.collection.objects.link(turn)
    floor = bpy.data.objects["Floor"]
    for o in [prev.cam, floor] + [light for light, _ in prev.lights]:
        o.parent = turn
    for name, ang, up in SHOTS:
        t = math.radians(ang)
        co = [(v.co.x * math.cos(t) - v.co.y * math.sin(t), v.co.z) for v in obj.data.vertices]
        x = (min(c[0] for c in co) + max(c[0] for c in co)) / 2
        turn.rotation_euler = (0, 0, -t)
        size = 6.4 * k
        for mask in (False, True):
            floor.hide_render = prev.scene.render.film_transparent = mask
            prev.scene.cycles.samples = 8 if mask else 48
            prev.shot(os.path.join(out, f"{name}{'_mask' if mask else ''}.png"), (x, -3.2 * size, lo.z + 0.45 * size + up * size), (x, 0, lo.z + 0.38 * size), 90, (900, 780))


    if hasattr(mod, "RIG"):
        t = math.radians(-66)
        turn.rotation_euler = (0, 0, -t)
        prev.scene.cycles.samples = 64
        floor.hide_render = prev.scene.render.film_transparent = False
        for name, joint, other in CLOSE:
            p = Vector((mod.RIG.get(joint) or mod.RIG[other])[0])
            x, y, z, size = p.x * math.cos(t) - p.y * math.sin(t), p.x * math.sin(t) + p.y * math.cos(t), p.z - 0.25 * k, 2.6 * k
            prev.shot(os.path.join(out, name + ".png"), (x, y - 3.4 * size, z + 0.45 * size), (x, y, z), 90, (900, 780))


def measure(folder):
    """Насыщенность и крупные цвета по кадру 3/4."""
    import numpy as np
    from PIL import Image
    rgb = np.asarray(Image.open(os.path.join(folder, "q34.png")).convert("RGB")).reshape(-1, 3).astype(float)
    on = np.asarray(Image.open(os.path.join(folder, "q34_mask.png")).convert("RGBA"))[..., 3].reshape(-1) > 200
    px = rgb[on]
    top, low = px.max(1), px.min(1)
    sat = (top - low) / np.maximum(top, 1)
    pal = Image.fromarray(px.astype("uint8").reshape(1, -1, 3)).quantize(10, kmeans=4)
    code, n = np.unique(np.asarray(pal), return_counts=True)
    table = np.asarray(pal.getpalette()).reshape(-1, 3)
    big = [(c / len(px), table[i]) for i, c in sorted(zip(code, n), key=lambda t: -t[1]) if c / len(px) > 0.04]
    return float(np.median(sat)), float((sat > 0.45).mean()), " ".join(f"{r:02X}{g:02X}{b:02X}:{s:.0%}" for s, (r, g, b) in big)


def main():
    import argparse
    import importlib
    import re
    import subprocess

    from PIL import Image, ImageDraw, ImageFont
    p = argparse.ArgumentParser()
    p.add_argument("slug")
    p.add_argument("--mood", default="kind")
    p.add_argument("--out")
    p.add_argument("--with", dest="family", default=FAMILY)
    p.add_argument("--fresh", action="store_true")
    p.add_argument("--close")
    o = p.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    store = os.path.join(root, "assets", "concepts", "monsters", "d107", "_ryad")
    blender = os.environ.get("D107_BLENDER") or re.search(r'^BLENDER = .*r"(.+)"', open(os.path.join(HERE, "d107_render.py"), encoding="utf-8").read(), re.M).group(1)
    row, jobs = [(s, "kind") for s in o.family.split(",")] + [(o.slug, o.mood)], []
    for slug, mood in row:
        out = os.path.join(store, slug, mood)
        if slug != o.slug and not o.fresh and os.path.exists(os.path.join(out, CLOSE[-1][0] + ".png")):
            continue
        os.makedirs(out, exist_ok=True)
        jobs.append((slug, subprocess.Popen([blender, "--background", "--factory-startup", "--python", os.path.abspath(__file__), "--", slug, out],
                                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, D107_MOOD=mood))))
    for slug, job in jobs:
        log = job.communicate(timeout=600)[0].decode("utf-8", "replace")
        if job.returncode or "Traceback" in log:
            sys.exit(f"{slug}: {log[-1500:]}")
    w, h, top = 900, 780, 60
    font = ImageFont.truetype("arialbd.ttf", 38)

    def sheet(shots, path):
        page = Image.new("RGB", (w * len(row), h * len(shots) + top), (24, 24, 30))
        draw = ImageDraw.Draw(page)
        for i, (slug, mood) in enumerate(row):
            name = re.search(r'"ru": "([^"]+)"', open(os.path.join(HERE, slug + ".py"), encoding="utf-8").read())
            draw.text((w * i + 20, 8), (name.group(1) if name else slug) + ("" if slug == o.slug else " (принят)"), (240, 240, 244), font)
            for j, view in enumerate(shots):
                page.paste(Image.open(os.path.join(store, slug, mood, view + ".png")).convert("RGB"), (w * i, top + h * j))
        page.save(path)
        print("ROW_SHEET", path)
    for slug, mood in row:
        s, rich, big = measure(os.path.join(store, slug, mood))
        print(f"ROW {slug} {mood}: насыщенность {s:.2f}, сочных точек {rich:.0%}, цвета {big}")
    sheet([name for name, _, _ in SHOTS], o.out or os.path.join(store, f"{o.slug}_{o.mood}.png"))
    if o.close:
        sheet([shot[0] for shot in CLOSE], o.close)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        shoot(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main()
