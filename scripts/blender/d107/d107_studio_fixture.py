"""D107 → проверка цвета в Studio без загрузки в Roblox: запечённый вид → временные модули Rojo.

Что делает: берёт <ID>.fbx и карты (color, emis) из assets и пишет src/server/Tests/MeshFixture/D107_<ID>/ (папка в
.gitignore): Mesh.luau — вершины и треугольники всей модели в осях Roblox (студы, ноги на 0), ColorN.luau и EmisN.luau —
карта TEX × TEX кусками (у модуля предел длины исходника). Собирает модель в Studio
scripts/studio/d107_preview.luau (EditableMesh + EditableImage, только в Edit через MCP). После проверки модули удалить:
python scripts/blender/d107/d107_studio_fixture.py --clean (сначала файлы, потом папки — BUGS.md про Rojo).
Запуск: python scripts/blender/d107/d107_studio_fixture.py <ID> [<ID> …]
Зависит от: Blender (d107_render.BLENDER), Pillow.
"""

import base64
import glob
import json
import os
import struct
import subprocess
import sys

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
    if "--" in sys.argv:
        blender_dump(*sys.argv[sys.argv.index("--") + 1:][:2])
        return
    if sys.argv[1:] == ["--clean"]:
        for d in glob.glob(os.path.join(OUT, "D107_*")):
            for f in glob.glob(os.path.join(d, "*.luau")):
                os.remove(f)
            os.rmdir(d)
        return
    import d107_render as R
    from PIL import Image

    for name in sys.argv[1:]:  # <ID> или <ID>:gold — золотая карта
        uid, _, gold = name.partition(":")
        folder = os.path.join(OUT, "D107_" + name.replace(":", "_"))
        os.makedirs(folder, exist_ok=True)
        tmp = os.path.join(folder, "mesh.tmp")
        subprocess.run([R.BLENDER, "--background", "--factory-startup", "--python", os.path.abspath(__file__), "--", uid, tmp],
                       check=True, stdout=subprocess.DEVNULL, timeout=120)
        with open(tmp, encoding="utf-8") as f:
            m = json.load(f)
        os.remove(tmp)
        vb = b"".join(struct.pack("<ffffffff", *v) for v in m["v"])
        tb = b"".join(struct.pack("<HHH", *t) for t in m["t"])
        color = os.path.join(GOLD, f"{uid}_gold.png") if gold else os.path.join(TEX, f"{uid}_color.png")
        info = {"nv": len(m["v"]), "nt": len(m["t"]), "size": SIZE}
        info["Verts"], info["Tris"] = chunks(folder, "Verts", vb), chunks(folder, "Tris", tb)
        info["Color"] = chunks(folder, "Color", Image.open(color).convert("RGB").resize((SIZE, SIZE), Image.BOX).tobytes())
        info["Emis"] = chunks(folder, "Emis", Image.open(os.path.join(TEX, f"{uid}_emis.png")).convert("L").resize(
            (SIZE, SIZE), Image.BOX).tobytes())
        put(folder, "Info", "return { " + ", ".join(f"{k} = {v}" for k, v in info.items()) + " }\n")
        print("D107_FIXTURE", name, info)


if __name__ == "__main__":
    main()
