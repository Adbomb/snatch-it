"""Новый босс (D142) → примерка в Studio без загрузки: запечённые части в выбранных позах → временные модули Rojo.

После boss2_export.py join берёт <NAME>.blend из BOSS2_TMP и карты из assets/textures/art/<NAME>, пишет
src/server/Tests/MeshFixture/BOSS2_<поза>_<Карта>/ (папка в .gitignore) в том же виде, что d107_studio_fixture.py: меш в осях
Roblox, цвет, рельеф, свечение. Собирает в Studio scripts/studio/boss2_preview.luau. Убрать: --clean (только файлы).
Запуск: python scripts/blender/bosses2/boss2_fixture.py dog2 fists,roar [размер карты] | --clean
Гибкое тело поз в <модуль>_poses.py не имеет: вместо поз — <кадры.json>:номер,номер (scripts/bosses2/dog_flex_*.py).
Зависит от: d107_studio_fixture.py, <модуль>_poses.py, Pillow.
"""

import glob
import json
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "src", "server", "Tests", "MeshFixture")
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "d107")]


def dump(name, poses, path):
    import importlib

    import bpy
    from mathutils import Matrix, Vector

    argv, sys.argv = sys.argv, ["blender"]
    mod = importlib.import_module(name)
    frames = None
    if ".json:" in poses[0]:
        from mathutils import Quaternion

        with open(poses[0].rsplit(":", 1)[0], encoding="utf-8") as f:
            data = json.load(f)
        poses = [poses[0].rsplit(":", 1)[1], *poses[1:]]
        frames = {q: data["new"][q] for q in poses}
        AX = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
    else:
        P = importlib.import_module(name + "_poses")
    sys.argv = argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("x")
    bpy.context.scene.collection.children.link(col)
    if not frames:
        dog = P.Dog(col)
        mats = {q: P.places(P.POSES[q](dog)) for q in poses}
    with open(os.path.join(ROOT, "assets", "models", f"{mod.NAME}.rig.json"), encoding="utf-8") as f:
        rig = json.load(f)["parts"]
    with bpy.data.libraries.load(os.path.join(os.environ["BOSS2_TMP"], f"{mod.NAME}.blend")) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(mod.NAME)]
    out = {}
    for q in poses:
        for kind in mod.MAPS:
            verts, tris, index = [], [], {}
            for o in dst.objects:
                part = o.name.split("_")[-1]
                if part not in rig or rig[part]["map"] != kind:
                    continue
                me = o.data
                if frames:  # кадр: место точки вращения и поворот части в осях Roblox, рост data["size"]
                    v = frames[q][part]
                    m = Matrix.Translation(AX @ Vector(v[:3]) / data["size"]) @ (AX @ Quaternion((v[6], *v[3:6])).to_matrix() @ AX.transposed()).to_4x4()
                else:
                    m = mats[q][part]
                me.calc_loop_triangles()
                uv, turn = me.uv_layers.active.data, m.to_3x3()
                for t in me.loop_triangles:
                    n, row = (turn @ t.normal).normalized(), []
                    for li, vi in zip(t.loops, t.vertices):
                        co = me.vertices[vi].co
                        c = m @ co if frames else m @ ((o.location + co) / mod.SIZE) * mod.SIZE
                        u = uv[li].uv
                        k = (round(c.x, 4), round(c.z, 4), round(-c.y, 4), round(n.x, 3), round(n.z, 3), round(-n.y, 3), round(u[0], 5), round(1 - u[1], 5))
                        if k not in index:
                            index[k] = len(verts)
                            verts.append(k)
                        row.append(index[k])
                    tris.append(row)
            out[f"{q}_{kind}"] = {"v": verts, "t": tris}
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"name": mod.NAME, "meshes": out}, f)
    print("BOSS2_DUMP_OK", {k: len(v["v"]) for k, v in out.items()})


def main():
    if "--" in sys.argv:
        name, poses, path = sys.argv[sys.argv.index("--") + 1:][:3]
        dump(name, poses.split(","), path)
        return
    if sys.argv[1:] == ["--clean"]:
        for f in glob.glob(os.path.join(OUT, "BOSS2_*", "*.luau")):
            os.remove(f)
            time.sleep(0.02)
        return
    import d107_render as R
    from d107_studio_fixture import chunks, put
    from PIL import Image

    size = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
    path = os.path.join(os.environ["BOSS2_TMP"], "fixture.json")
    subprocess.run([R.BLENDER, "--background", "--factory-startup", "--python", os.path.abspath(__file__), "--", sys.argv[1], sys.argv[2], path],
                   check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=200)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    tex = os.path.join(ROOT, "assets", "textures", "art", data["name"])
    first = sys.argv[2].rsplit(":", 1)[-1].split(",")[0]
    for key, m in data["meshes"].items():
        pose, kind = key.split("_")
        folder = os.path.join(OUT, f"BOSS2_{key}")
        os.makedirs(folder, exist_ok=True)
        info = {"nv": len(m["v"]), "nt": len(m["t"]), "size": size, "Color": 0}
        info["Verts"] = chunks(folder, "Verts", b"".join(struct.pack("<ffffffff", *v) for v in m["v"]))
        info["Tris"] = chunks(folder, "Tris", b"".join(struct.pack("<HHH", *t) for t in m["t"]))
        if pose == first:  # карты одни на все позы
            for tag, what, k in (("Color", "color", 1), ("Normal", "normal", 2), ("Emis", "fill", 2)):  # RGBA: в Studio без перебора пикселей
                file = os.path.join(tex, f"{data['name']}_{kind}_{what}.png")
                if what == "fill" and not os.path.exists(file):  # без заливки свечения (Барахольщик) — сама маска
                    file = file.replace("_fill.", "_glow.")
                img = Image.open(file).convert("RGBA") if os.path.exists(file) else Image.new("RGBA", (size, size), (0, 0, 0, 255))
                info[tag] = chunks(folder, tag, img.resize((size // k, size // k), Image.BOX).tobytes())
        put(folder, "Info", "return { " + ", ".join(f"{k} = {v}" for k, v in info.items()) + " }\n")
        print("BOSS2_FIXTURE", key, info)


if __name__ == "__main__":
    main()
