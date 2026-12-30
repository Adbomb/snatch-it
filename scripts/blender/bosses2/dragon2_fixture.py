"""Дракон (босс 10, D142 п. 18): примерка в Studio без загрузки — запечённые части с костями мягкой кожи, как их соберёт игра.

Берёт <BOSS2_TMP>/Boss10Dragon2.blend, rig.json, solid.json и карты; пишет src/server/Tests/MeshFixture/ (папка в .gitignore): BOSS10_<Часть> — меш вокруг
своей середины в осях Roblox и за какие суставы держатся вершины, BOSS10MAP_<Карта> — цвет, рельеф, свечение, BOSS10_Poses — места суставов в
выбранных мигах клипов. Собирает в Studio scripts/studio/boss10_preview.luau — он же
модулем BOSS10_Preview: require(MeshFixture.BOSS10_Preview.Info:Clone())(ORIGIN, GAP, SCALE, STRENGTH). Убрать: --clean (только файлы, папки остаются).
Запуск: python scripts/blender/bosses2/dragon2_fixture.py <клипы.json из dragon_moves.py --show> "combat_idle@0,claw_swipe@0.45,…" [размер карты] [только карты: maps]
Зависит от: dragon2_hold.py, d107_studio_fixture.py (chunks, put), Pillow; Blender — через tools/blend.sh.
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
TMP = os.environ.setdefault("BOSS2_TMP", "C:/Users/uzhgb/snatch-it-tools/bosses2")
NAME = "Boss10Dragon2"
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "d107")]


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return json.load(f)


def dump(path):
    """Blender: части → вершины (место от середины части, нормаль, карта, номер вершины меша), треугольники, доли."""
    import bpy
    import numpy as np
    from dragon2_hold import shares

    rig, solid = read("assets", "models", f"{NAME}.rig.json"), read("assets", "models", f"{NAME}.solid.json")["parts"]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, f"{NAME}.blend"))
    out, order = {}, rig["order"]
    for n in order:
        p = rig["parts"][n]
        me = bpy.data.objects[f"{NAME}{p['map']}_{n}"].data
        co = np.array([(v.co.x, v.co.z, -v.co.y) for v in me.vertices])
        hold = shares(me, co, solid[n])
        me.calc_loop_triangles()
        uv, verts, tris, index = me.uv_layers.active.data, [], [], {}
        for t in me.loop_triangles:
            row = []
            for li, vi in zip(t.loops, t.vertices):
                u, q = uv[li].uv, t.normal
                k = (*(round(float(c), 4) for c in co[vi] - p["center"]), round(q.x, 3), round(q.z, 3), round(-q.y, 3), round(u[0], 5), round(1 - u[1], 5), vi)
                if k not in index:
                    index[k] = len(verts)
                    verts.append(k)
                row.append(index[k])
            tris.append(row)
        out[n] = {"v": [k[:8] for k in verts], "t": tris, "h": [[[order.index(b), a] for b, a in hold[k[8]]] for k in verts]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print("DRAGON_DUMP_OK", len(out))


def main():
    if "--" in sys.argv:
        dump(sys.argv[sys.argv.index("--") + 1])
        return
    if sys.argv[1:] == ["--clean"]:
        for f in glob.glob(os.path.join(OUT, "BOSS10*", "*.luau")):
            os.remove(f)
            time.sleep(0.1)  # Rojo падает от сотен удалений подряд (docs/memory/BUGS.md)
        return
    from d107_studio_fixture import chunks, put
    from PIL import Image

    with open(os.path.join(ROOT, "scripts", "studio", "boss10_preview.luau"), encoding="utf-8") as f:
        text = f.read()
    folder = os.path.join(OUT, "BOSS10_Preview")
    os.makedirs(folder, exist_ok=True)
    names = ("ORIGIN", "GAP", "SCALE", "STRENGTH")  # строки настроек — параметрами: в Studio остаётся один короткий вызов
    body = "\n".join(q for q in text.splitlines() if not q.startswith(tuple(f"local {n} = " for n in names)))
    put(folder, "Info", f"return function({', '.join(names)})\n{body}\nend\n")
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
    rig = read("assets", "models", f"{NAME}.rig.json")
    order, parts = rig["order"], rig["parts"]
    for kind in dict.fromkeys(p["map"] for p in parts.values()):
        folder = os.path.join(OUT, f"BOSS10MAP_{kind}")
        os.makedirs(folder, exist_ok=True)
        info = {}
        for tag, what, k in (("Color", "color", 1), ("Normal", "normal", 2), ("Emis", "glow", 2)):
            img = Image.open(os.path.join(ROOT, "assets", "textures", "art", NAME, f"{NAME}_{kind}_{what}.png")).convert("RGBA")
            info[tag] = chunks(folder, tag, img.resize((size // k, size // k), Image.BOX).tobytes())
        put(folder, "Info", "return { " + ", ".join(f"{k} = {v}" for k, v in info.items()) + " }\n")
    if "maps" in sys.argv:
        return
    path = os.path.join(TMP, "dragon_fixture.json")
    subprocess.run(["C:/Program Files/Git/bin/bash.exe", os.path.join(HERE, "tools", "blend.sh").replace("\\", "/"), __file__.replace("\\", "/"), path],
                   check=True, stdout=subprocess.DEVNULL, timeout=600)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for n, m in data.items():
        folder = os.path.join(OUT, f"BOSS10_{n}")
        os.makedirs(folder, exist_ok=True)
        soft = any(len(q) > 1 or order[q[0][0]] != n for q in m["h"])
        info = {"nv": len(m["v"]), "nt": len(m["t"]), "Soft": "true" if soft else "false", "Map": f'"{parts[n]["map"]}"', "Index": order.index(n) + 1}
        info["Verts"] = chunks(folder, "Verts", b"".join(struct.pack("<ffffffff", *v) for v in m["v"]))
        info["Tris"] = chunks(folder, "Tris", b"".join(struct.pack("<HHH", *t) for t in m["t"]))
        info["Hold"] = chunks(folder, "Hold", b"".join(struct.pack("<BBBBffff", *([b + 1 for b, _ in q] + [0] * 4)[:4], *([a for _, a in q] + [0.0] * 4)[:4]) for q in m["h"]))
        for key in ("pivot", "center"):
            info[key.capitalize()] = "Vector3.new({}, {}, {})".format(*parts[n][key])
        put(folder, "Info", "return { " + ", ".join(f"{k} = {v}" for k, v in info.items()) + " }\n")
    with open(sys.argv[1], encoding="utf-8") as f:
        clips = json.load(f)
    folder, rows = os.path.join(OUT, "BOSS10_Poses"), []
    os.makedirs(folder, exist_ok=True)
    for q in sys.argv[2].split(","):
        clip, t = q.split("@")
        i = min(round(float(t) * clips["fps"]), len(clips["clips"][clip]) - 1)
        j, glow = clips["clips"][clip][i], clips["glow"][clip][min(i, len(clips["glow"][clip]) - 1)]
        rows.append(f'\t{{ name = "{clip}_{t}", glow = {{ {", ".join(map(str, glow))} }}, joints = {{ ' + ", ".join("CFrame.new(" + ", ".join(str(round(float(c), 5)) for c in j[n]) + ")" for n in order) + " } },")
    put(folder, "Info", "return {\n" + "\n".join(rows) + "\n}\n")
    print("BOSS10_FIXTURE частей", len(data), "мягких", sum(any(len(q) > 1 or order[q[0][0]] != n for q in m["h"]) for n, m in data.items()), "поз", len(rows))


if __name__ == "__main__":
    main()
