"""Треугольники частей босса из запечённого .blend (boss2_export.py) для scripts/bosses2/comic_maps.py: места, развёртка и
нормали каждой части в осях сустава Roblox. Имена частей — из assets/models/<босс>.rig.json.
Запуск: blender --background --factory-startup --python scripts/blender/bosses2/boss2_meshdump.py -- <босс> <босс.blend> <выход.npz>"""

import json
import os
import sys

import bpy
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
boss, blend, out = sys.argv[sys.argv.index("--") + 1 :][:3]

bpy.ops.wm.open_mainfile(filepath=blend)
with open(os.path.join(ROOT, "assets", "models", boss + ".rig.json"), encoding="utf-8") as f:
    order = json.load(f)["order"]


def axes(v):
    return (v[0], v[2], -v[1])  # Blender → Roblox


data = {}
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    name = obj.name.split(".")[0]
    part = next((p for p in sorted(order, key=len, reverse=True) if name.endswith("_" + p)), None)
    if not part:
        continue
    mesh = obj.data
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active.data
    tris = mesh.loop_triangles
    data[part + "_P"] = np.array([[axes(mesh.vertices[i].co) for i in t.vertices] for t in tris])
    data[part + "_U"] = np.array([[tuple(uv[k].uv) for k in t.loops] for t in tris])
    data[part + "_N"] = np.array([axes(t.normal) for t in tris])
    print("DUMP", part, len(tris))
missing = [p for p in order if p + "_P" not in data]
np.savez(out, **data)
print("DUMP_OK" if not missing else "DUMP_MISSING %s" % missing, out)
