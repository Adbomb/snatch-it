"""Быстрый показ D99 в игре (владелец 2026-12-10, вариант А): существо разворота → один меш + карты → FBX.

Что делает: строит существо из turnaround_blockout.py (цвет, D39, глаза, морды — как на листах), развёртывает,
запекает цвет (эмиссия материалов: цвет листа + кольца и блоки D39), окклюзию и нормали в карты 1024 (art_style.bake,
ss=2), меняет все материалы на один итоговый и пишет FBX (оси Roblox, как у существ боссов) и meta.json (размеры,
треугольники). Без частей, скелета и клипов — только посмотреть модель в Studio Play; полный перенос (части,
анимация, зоны) — отдельным шагом после «ок».
Свечение (глаза, пасть, кристаллы) запекается ровным цветом — в игре не светится.

Выход: assets/models/monsters/d99/<ID>.fbx, <ID>.meta.json; assets/textures/monsters/d99/<ID>_color.png, _normal.png.
Зависит от: Blender 5.x, turnaround_blockout.py, ../art_style.py.
Запуск (одно существо за раз — запекание тяжёлое):
  blender --background --factory-startup --python turnaround_export.py -- <репо> <имя>
"""

import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import art_style as S  # noqa: E402
import turnaround_blockout as TB  # noqa: E402

IDS = {"dragon_fire": "D99tFireDragon", "dragon_shadow": "D99tShadowDragon", "griffin": "D99tGriffin",
       "turtle": "D99tCrystalTurtle", "golem": "D99tForestGolem", "wolf": "D99tIceWolf"}


class _Art:
    """То, что art_style.bake берёт у модели Art: материалы с узлом BakeTarget, без увеличения островов."""

    def __init__(self, materials):
        self.materials = materials
        self.uv_boost = {}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    repo, name = argv[0], argv[1]
    uid = IDS[name]
    models = os.path.join(repo, "assets", "models", "monsters", "d99")
    texdir = os.path.join(repo, "assets", "textures", "monsters", "d99")
    os.makedirs(models, exist_ok=True)
    os.makedirs(texdir, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    ob, faces, keys = TB.build(name, "color")
    ob.name = ob.data.name = uid
    mats = [m for m in ob.data.materials if m is not None]
    for m in mats:
        m.node_tree.nodes.new("ShaderNodeTexImage").name = "BakeTarget"
    stats = S.bake(ob, _Art(mats), texdir, uid, ss=2, align=True, project_angle=66)  # сам ставит итоговый материал
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.quads_convert_to_tris()
    bpy.ops.object.mode_set(mode="OBJECT")
    lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
    path = os.path.join(models, f"{uid}.fbx")
    S.export_fbx([ob], path)
    meta = {"id": uid, "creature": name, "made_by": "scripts/blender/pilot/turnaround_export.py",
            "tris": len(ob.data.polygons), "size_blender": [round(h - l, 3) for l, h in zip(lo, hi)],
            "min_blender": [round(c, 3) for c in lo], "uv": {k: round(v, 3) for k, v in stats.items()},
            "axes": "Blender: морда −y, z вверх; FBX: axis_forward −Z, up Y (как существа боссов)"}
    with open(os.path.join(models, f"{uid}.meta.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("EXPORT_OK", uid, meta["tris"], meta["size_blender"])


if __name__ == "__main__":
    main()
