"""D107 → проверка цвета в Studio без загрузки в Roblox: запечённый вид → временные модули Rojo.

Что делает: берёт <ID>.fbx и карты (color, emis) из assets и пишет src/server/Tests/MeshFixture/D107_<ID>/ (папка в
.gitignore): Mesh.luau — вершины и треугольники всей модели в осях Roblox (студы, ноги на 0), ColorN.luau и EmisN.luau —
карта TEX × TEX кусками (у модуля предел длины исходника). Собирает модель в Studio
scripts/studio/d107_preview.luau (EditableMesh + EditableImage, только в Edit через MCP). После проверки модули удалить:
python scripts/blender/d107/d107_studio_fixture.py --clean. Удаляются только файлы: пустые папки остаются, потому что
Rojo 7.7.1 падает на удалении папки в src, и плагин Studio отключается (2026-12-18, дважды; BUGS.md).
Запуск: python scripts/blender/d107/d107_studio_fixture.py [--size 1024] <ID> [<ID> …]
  <ID>:gold — золотая карта; draft:<slug>:<kind|stern> — модель до запекания (цвета без колец и теней);
  paint:<slug>:<kind|stern>[:<вариант>] — то же с пробной краской: рисунок, рельеф и тени запекаются во временную папку, assets
  не трогает; вариант уходит скрипту вида в D107_VARIANT (у волка light — шерсть светлее).
Зависит от: Blender (d107_render.BLENDER), Pillow.
"""

import base64
import glob
import json
import os
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "src", "server", "Tests", "MeshFixture")
MODELS = os.path.join(ROOT, "assets", "models", "monsters", "d107")
TEX = os.path.join(ROOT, "assets", "textures", "monsters", "d107")
GOLD = os.path.join(ROOT, "assets", "textures", "gold")
SIZE, CHUNK = 512, 180000


def blender_dump(uid, path):
    import bpy

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, f"{uid}.fbx"), axis_forward="-Z", axis_up="Y")
    bpy.context.view_layer.update()
    index, verts, tris = {}, [], []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        me, mw = o.data, o.matrix_world
        me.calc_loop_triangles()
        uv = me.uv_layers.active.data
        rot = mw.to_3x3()
        for t in me.loop_triangles:
            n = (rot @ t.normal).normalized()
            row = []
            for li, vi in zip(t.loops, t.vertices):
                c = mw @ me.vertices[vi].co
                u = uv[li].uv
                k = (round(c.x, 4), round(c.z, 4), round(-c.y, 4), round(n.x, 2), round(n.z, 2), round(-n.y, 2),
                     round(u[0], 5), round(1 - u[1], 5))
                if k not in index:
                    index[k] = len(verts)
                    verts.append(k)
                row.append(index[k])
            tris.append(row)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"v": verts, "t": tris}, f)


def draft_dump(slug, path, paint=False):
    """Модель из скрипта вида без запекания: цвет каждой краски — клетка палитры 8 × 8; paint — развёртка и пробная карта
    цвета рядом с path."""
    import importlib

    import bpy

    sys.path[:0] = [HERE, os.path.dirname(HERE)]
    mod = importlib.import_module(slug)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Draft")
    bpy.context.scene.collection.children.link(col)
    a = mod.build()
    if paint:  # место на карте — как при запекании: деталям с контуром D39 вдвое больше, иначе контур на примерке теряется
        from d107_boss_export import FLAT_UV
        a.uv_boost = {k: FLAT_UV for k, (_, rings) in a.colors.items() if not rings and k not in mod.SHARP}
        if hasattr(mod, "uv_plan"):
            a.uv_boost.update(mod.uv_plan(a))
    obj = a.build(col)
    mod.cull(obj, a)
    me, keys = obj.data, list(a.colors)
    index = [p.material_index for p in me.polygons]
    if paint:
        import art_style as S

        S.bake(obj, a, os.path.dirname(path), "paint", ss=2, pack_margin=0.002, align=True, project_angle=66)
        uvs = me.uv_layers.active.data
    me.calc_loop_triangles()
    low = min(v.co.z for v in me.vertices)
    verts, tris = [], []
    for t in me.loop_triangles:
        n, m = t.normal, index[t.polygon_index]
        row = []
        for vi, li in zip(t.vertices, t.loops):
            c = me.vertices[vi].co
            u, v = (uvs[li].uv.x, 1 - uvs[li].uv.y) if paint else ((m % 8 + 0.5) / 8, (m // 8 + 0.5) / 8)
            row.append(len(verts))
            verts.append((c.x, c.z - low, -c.y, n.x, n.z, -n.y, u, v))
        tris.append(row)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"v": verts, "t": tris, "colors": [a.colors[k][0] for k in keys]}, f)


def put(folder, name, text):
    with open(os.path.join(folder, f"{name}.luau"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def chunks(folder, name, data):
    s = base64.b64encode(data).decode()
    n = 0
    for i in range(0, len(s), CHUNK):
        n += 1
        put(folder, f"{name}{n}", f'return "{s[i:i + CHUNK]}"\n')
    return n


def main():
    global SIZE
    if "--" in sys.argv:
        mode, uid, path = sys.argv[sys.argv.index("--") + 1:][:3]
        blender_dump(uid, path) if mode == "baked" else draft_dump(uid, path, mode == "paint")
        return
    args = sys.argv[1:]
    if args == ["--clean"]:
        for f in glob.glob(os.path.join(OUT, "D107_*", "*.luau")):
            os.remove(f)
            time.sleep(0.02)
        return
    if args[:1] == ["--size"]:
        SIZE, args = int(args[1]), args[2:]
    import d107_render as R
    from PIL import Image

    for name in args:
        paint = name.startswith("paint:")
        draft = paint or name.startswith("draft:")
        parts = name.split(":")[1:] if draft else ["", ""]
        slug, mood, variant = parts[0], (parts + ["kind"])[1], "".join(parts[2:])
        uid, _, gold = name.partition(":")
        folder = os.path.join(OUT, "D107_" + (f"{slug}_{mood}" + (f"_{variant}" if variant else "") if draft else name.replace(":", "_")))
        os.makedirs(folder, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmpdir:  # не в src: Rojo следит за каждым файлом
            tmp = os.path.join(tmpdir, "mesh.json")
            subprocess.run([R.BLENDER, "--background", "--factory-startup", "--python", os.path.abspath(__file__), "--",
                            "paint" if paint else "draft" if draft else "baked", slug or uid, tmp],
                           check=True, stdout=subprocess.DEVNULL, timeout=600, env=dict(os.environ, D107_MOOD=mood or "kind", D107_VARIANT=variant))
            with open(tmp, encoding="utf-8") as f:
                m = json.load(f)
            if paint:
                size = SIZE
                with Image.open(os.path.join(tmpdir, "paint_color.png")) as im:
                    color = im.convert("RGB")
                with Image.open(os.path.join(tmpdir, "paint_normal.png")) as im:
                    normal = im.convert("RGB")
        vb = b"".join(struct.pack("<ffffffff", *v) for v in m["v"])
        tb = b"".join(struct.pack("<HHH", *t) for t in m["t"])
        if paint:
            emis = Image.new("L", (size, size))
        elif draft:
            size, color = 128, Image.new("RGB", (128, 128))
            for i, code in enumerate(m["colors"]):
                color.paste("#" + code, (i % 8 * 16, i // 8 * 16, i % 8 * 16 + 16, i // 8 * 16 + 16))
            emis, normal = Image.new("L", (128, 128)), None
        else:
            size = SIZE
            color = Image.open(os.path.join(GOLD, f"{uid}_gold.png") if gold else os.path.join(TEX, f"{uid}_color.png")).convert("RGB")
            emis = Image.open(os.path.join(TEX, f"{uid}_emis.png")).convert("L")
            normal = Image.open(os.path.join(TEX, f"{uid}_normal.png")).convert("RGB")
        info = {"nv": len(m["v"]), "nt": len(m["t"]), "size": size}
        info["Verts"], info["Tris"] = chunks(folder, "Verts", vb), chunks(folder, "Tris", tb)
        info["Color"] = chunks(folder, "Color", color.resize((size, size), Image.BOX).tobytes())
        info["Emis"] = chunks(folder, "Emis", emis.resize((size, size), Image.BOX).tobytes())
        info["Normal"] = chunks(folder, "Normal", normal.resize((size, size), Image.BOX).tobytes()) if normal else 0
        put(folder, "Info", "return { " + ", ".join(f"{k} = {v}" for k, v in info.items()) + " }\n")
        print("D107_FIXTURE", name, info, flush=True)


if __name__ == "__main__":
    main()
