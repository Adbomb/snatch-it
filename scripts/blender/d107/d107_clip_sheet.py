"""Лист кадров клипов монстра D107 на его запечённой модели (FBX + карта цвета) — проверка глазами до Studio.

  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
      --python scripts/blender/d107/d107_clip_sheet.py -- Z1CanopyJackalope run:side:12 walk:side:8 struggle:34:8

Берёт assets/models/monsters/d107/<ID>.fbx и .anim.json (clips_rig.py), ставит частям матрицы кадров (как
clip_frames.py: D = D родителя · T(p) · X · T(−p)) и пишет assets/concepts/monsters/d107/clips/<ID>_<клип>.png —
одна картинка на клип: кадры в ряд, красная черта — земля. Зависит от Blender 5.2 и numpy.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
AX = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])
ID, *SHOTS = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.join(REPO, "assets", "concepts", "monsters", "d107", "clips")
CELL = 300


def tr(v):
    m = np.eye(4)
    m[:3, 3] = v
    return m


def matrix(row):
    x, y, z, a, b, c, w = row
    q = np.array([[1 - 2 * (b * b + c * c), 2 * (a * b - c * w), 2 * (a * c + b * w)],
                  [2 * (a * b + c * w), 1 - 2 * (a * a + c * c), 2 * (b * c - a * w)],
                  [2 * (a * c - b * w), 2 * (b * c + a * w), 1 - 2 * (a * a + b * b)]])
    m = np.eye(4)
    m[:3, :3] = AX.T @ q @ AX
    m[:3, 3] = AX.T @ np.array([x, y, z])
    return m


base = os.path.join(REPO, "assets", "models", "monsters", "d107", ID)
anim = json.load(open(base + ".anim.json", encoding="utf-8"))
rig = json.load(open(base + ".rig.json", encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=base + ".fbx")
meshes = {o.name.split("_")[-1].split(".")[0]: o for o in bpy.data.objects if o.type == "MESH"}
print("части", sorted(meshes), "нет", [n for n in anim["order"] if n not in meshes])
color = bpy.data.images.load(os.path.join(REPO, "assets", "textures", "monsters", "d107", ID + "_color.png"))
mat = bpy.data.materials.new("m")
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = color
mat.node_tree.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.9
mat.use_backface_culling = True  # как в игре: дыра видна насквозь
for o in meshes.values():
    o.data.materials.clear()
    o.data.materials.append(mat)
bpy.context.view_layer.update()
pts = np.array([o.matrix_world @ v.co for o in meshes.values() for v in o.data.vertices])
size = pts.max(0) - pts.min(0)
k = rig["size"][1] / size[2] if "size" in rig else 1.0  # единицы FBX → стады скелета
shift = Vector((0, 0, -pts[:, 2].min()))
for o in meshes.values():  # вершины — в мир покоя в стадах
    o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(shift) @ o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
print("габарит", size * k)
piv = {n: AX.T @ np.array(p) for n, p in anim["rest"]["pivots"].items()}
H = float(size[2] * k)

scene = bpy.context.scene
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (0.55, 0.6, 0.7, 1)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 2.2
sun.rotation_euler = (math.radians(45), math.radians(20), math.radians(30))
scene.collection.objects.link(sun)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(H * 1.45, 1.15 * float(max(size[:2]) * k))  # длинный зверь (бизон) — с хвостом
scene.render.resolution_x = scene.render.resolution_y = CELL
scene.view_settings.view_transform = "Standard"
os.makedirs(OUT, exist_ok=True)
for shot in SHOTS:
    clip, view, count = shot.split(":")
    frames = anim["clips"][clip]["frames"]
    target = Vector((0, 0, H * 0.55))
    eye = {"side": Vector((20, 0, H * 0.55 + 1.2)), "left": Vector((-20, 0, H * 0.55 + 1.2)), "top": Vector((0.01, 0.02, 30)),
           "low": Vector((-14, 12, 0.6)), "front": Vector((0, -20, H * 0.55 + 1.2))}.get(view, Vector((11, -16, H * 0.55 + 5)))
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    row_px = []
    for j in range(int(count)):
        fi = round(j * len(frames) / int(count))
        D = {}
        for i, n in enumerate(anim["order"]):
            p = anim["parents"].get(n)
            D[n] = (D[p] if p in D else np.eye(4)) @ tr(piv[n]) @ matrix(frames[fi][i]) @ tr(-piv[n])
            if n in meshes:
                meshes[n].matrix_world = Matrix(D[n].tolist())
        path = os.path.join(OUT, f"_one_{ID}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        px = np.empty(CELL * CELL * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        row_px.append(px.reshape(CELL, CELL, 4))
    half = (len(row_px) + 1) // 2 if len(row_px) > 6 else len(row_px)
    rows = [np.concatenate(row_px[i:i + half], 1) for i in range(0, len(row_px), half)]
    for i, r in enumerate(rows):
        if r.shape[1] < half * CELL:
            rows[i] = np.concatenate([r, np.ones((CELL, half * CELL - r.shape[1], 4), np.float32)], 1)
    sheet = np.concatenate(rows[::-1], 0)
    out = bpy.data.images.new("out", sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.astype(np.float32).ravel())
    out.filepath_raw = os.path.join(OUT, f"{ID}_{clip}{'' if view in ('side', '34') else '_' + view}.png")
    out.file_format = "PNG"
    out.save()
    print("лист", out.filepath_raw)
os.remove(os.path.join(OUT, f"_one_{ID}.png"))
print("DONE")
