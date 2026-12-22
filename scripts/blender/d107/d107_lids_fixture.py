"""Веки D114 → примерка в Studio без загрузки в Roblox: пробные веки из lids.py → временные модули Rojo.

Берёт из папки все *Lids*.fbx и <ID>_Lids.json (их пишет lids.py: с --dry — в свою папку кадров, готовые — в
assets/models/monsters/d107) и пишет src/server/Tests/MeshFixture/D107_Lids_<ID>.luau (папка в .gitignore): треугольники
век в осях Roblox, часть, место и сдвиг. Рядом кладёт копию scripts/studio/d107_lids_preview.luau — она собирает вид в
Studio (только Edit) и меряет веки; строка запуска — в её шапке и в конце вывода. После примерки — --clean: удаляются
только файлы, не папка (Rojo падает на удалении папки, BUGS.md).
Запуск: python scripts/blender/d107/d107_lids_fixture.py <папка> <ID> [<ID> …] | --clean
Зависит от Blender (d107_render.BLENDER).
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "src", "server", "Tests", "MeshFixture")
RUN = "return require(game.ServerScriptService.Server.Tests.MeshFixture.D107_LidsPreview:Clone())"


def dump(folder, path):
    """В Blender: каждое веко — 15 чисел на треугольник (x, y, z от середины века, u, v — у трёх углов)."""
    import bpy

    faces = {}
    for fbx in sorted(glob.glob(os.path.join(folder, "*Lids*.fbx"))):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=fbx, axis_forward="-Z", axis_up="Y")
        bpy.context.view_layer.update()
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            me = o.data
            me.calc_loop_triangles()
            uv = me.uv_layers.active.data
            points = [o.matrix_world @ v.co for v in me.vertices]
            mid = [(min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3)]
            tris = []
            for t in me.loop_triangles:
                for loop in t.loops:
                    p, u = points[me.loops[loop].vertex_index], uv[loop].uv
                    tris += [round(p[0] - mid[0], 4), round(p[2] - mid[2], 4), round(mid[1] - p[1], 4),
                             round(u[0], 5), round(1 - u[1], 5)]
            face, name = o.name.split(".")[0].removeprefix("Art_").rsplit("_", 1)
            faces.setdefault(face, {})[name] = tris
    with open(path, "w", encoding="utf-8") as f:
        json.dump(faces, f)


def main():
    if "--" in sys.argv:
        dump(*sys.argv[sys.argv.index("--") + 1:][:2])
        return
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] == ["--clean"]:
        for f in glob.glob(os.path.join(OUT, "D107_Lids*.luau")):
            os.remove(f)
        return
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    folder, uids = os.path.abspath(sys.argv[1]), sys.argv[2:]
    from d107_render import BLENDER

    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "lids.json")
        subprocess.run([BLENDER, "--background", "--factory-startup", "--python", os.path.abspath(__file__), "--",
                        folder, path], check=True, stdout=subprocess.DEVNULL, timeout=300)
        with open(path, encoding="utf-8") as f:
            tris = json.load(f)
    os.makedirs(OUT, exist_ok=True)
    for uid in uids:
        with open(os.path.join(folder, f"{uid}_Lids.json"), encoding="utf-8") as f:
            faces = json.load(f)["faces"]
        data = {}
        for face, lids in faces.items():
            if set(lids) != set(tris.get(face, {})):
                raise SystemExit(f"{face}: веки в FBX и в {uid}_Lids.json разные")
            data[face] = {n: {"t": tris[face][n], "part": r["part"], "center": r["center"], "slide": r["slide"]}
                          for n, r in lids.items()}
        with open(os.path.join(OUT, f"D107_Lids_{uid}.luau"), "w", encoding="utf-8", newline="\n") as f:
            f.write("return [==[" + json.dumps(data, separators=(",", ":")) + "]==]\n")
        print("LIDS_FIXTURE", uid, {face: sum(len(t["t"]) // 15 for t in lids.values()) for face, lids in data.items()})
    preview = os.path.join(ROOT, "scripts", "studio", "d107_lids_preview.luau")
    shutil.copyfile(preview, os.path.join(OUT, "D107_LidsPreview.luau"))
    print("Studio, Edit:", RUN)


if __name__ == "__main__":
    main()
