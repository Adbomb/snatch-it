"""Перенос движения CMU (BVH) на босса из частей (Крысиный король) в Blender и кадры для проверки.

Запуск:
  blender -b --factory-startup --python scripts/blender/mocap_retarget.py -- <модель.fbx> <движение.bvh> <папка> [доли]
  доли — моменты кадров через запятую (0…1 длины движения), по умолчанию 0.2,0.5,0.8.

Способ — по направлениям костей (позы покоя разные: у крысы руки вниз, у актёра CMU T-поза):
  - корпус (Torso) — поворот рамки «таз → шея, правое бедро → левое» от позы покоя актёра;
  - плечо, предплечье, бедро, голень — кратчайший поворот направления части в покое на направление кости актёра;
  - голова — поворот кости Head от покоя (у актёра и крысы голова в покое смотрит вперёд);
  - уши, челюсть, веки, корона — за головой; плащ, сумка, хвост — за корпусом; скипетр — за правым предплечьем;
  - перемещение таза — в масштабе «длина ноги крысы / длина ноги актёра»; поворот актёра на первом кадре снимается
    (смотрит туда же, куда крыса: −Y Blender).
Части FBX: объекты <модель>…_<Часть>, начало координат — точка вращения части (как в Config/Boss3RatKingRig).
Зависит только от Blender (bpy, mathutils). Данные CMU — вне репозитория (docs/MOCAP.md).
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1 :]
FBX, BVH, OUT = argv[0], argv[1], argv[2]
SHARES = [float(x) for x in argv[3].split(",")] if len(argv) > 3 else [0.2, 0.5, 0.8]

# часть крысы → (опора, как поворачивается)
FOLLOW = {
    "Jaw": "Head", "EyelidL": "Head", "EyelidR": "Head", "EarL": "Head", "EarR": "Head", "Crown": "Head",
    "Cape": "Torso", "Pouch": "Torso", "Tail1": "Torso", "Tail2": "Tail1", "Scepter": "ArmLowerR",
}
PARENT = {
    "Head": "Torso", "ArmUpperL": "Torso", "ArmUpperR": "Torso", "LegUpperL": "Torso", "LegUpperR": "Torso",
    "ArmLowerL": "ArmUpperL", "ArmLowerR": "ArmUpperR", "LegLowerL": "LegUpperL", "LegLowerR": "LegUpperR",
    **FOLLOW,
}
# часть-конечность → (кость начала, кость конца) у актёра
LIMBS = {
    "ArmUpperL": ("LeftArm", "LeftForeArm"), "ArmLowerL": ("LeftForeArm", "LeftHand"),
    "ArmUpperR": ("RightArm", "RightForeArm"), "ArmLowerR": ("RightForeArm", "RightHand"),
    "LegUpperL": ("LeftUpLeg", "LeftLeg"), "LegLowerL": ("LeftLeg", "LeftFoot"),
    "LegUpperR": ("RightUpLeg", "RightLeg"), "LegLowerR": ("RightLeg", "RightFoot"),
}
# направление части в покое (оси Blender): плечо и бедро — к следующему суставу, предплечье и голень — вниз
REST_DIR = {
    "ArmUpperL": ("ArmLowerL",), "ArmUpperR": ("ArmLowerR",), "LegUpperL": ("LegLowerL",), "LegUpperR": ("LegLowerR",),
    "ArmLowerL": Vector((0, 0, -1)), "ArmLowerR": Vector((0, 0, -1)),
    "LegLowerL": Vector((0, 0, -1)), "LegLowerR": Vector((0, 0, -1)),
}
ORDER = [
    "Torso", "Head", "ArmUpperL", "ArmLowerL", "ArmUpperR", "ArmLowerR", "LegUpperL", "LegLowerL",
    "LegUpperR", "LegLowerR", "Jaw", "EyelidL", "EyelidR", "EarL", "EarR", "Crown", "Cape", "Pouch",
    "Tail1", "Tail2", "Scepter",
]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.fbx(filepath=FBX)
parts = {}
for o in scene.objects:
    if o.type == "MESH":
        parts[o.name.rsplit("_", 1)[-1]] = o
rest = {name: o.matrix_world.copy() for name, o in parts.items()}
# карты цвета: assets/textures/art/<группа>_color.png (группа — имя объекта без части)
TEXDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(FBX))), "textures", "art")
for o in parts.values():
    path = os.path.join(TEXDIR, o.name.rsplit("_", 1)[0] + "_color.png")
    if not os.path.exists(path):
        continue
    mat = bpy.data.materials.new(o.name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    o.data.materials.clear()
    o.data.materials.append(mat)
pivot = {name: m.translation.copy() for name, m in rest.items()}

bpy.ops.import_anim.bvh(filepath=BVH, update_scene_fps=True, update_scene_duration=True)
arm = next(o for o in scene.objects if o.type == "ARMATURE")
arm.hide_render = True
f0, f1 = scene.frame_start, scene.frame_end


def joints(frame):
    scene.frame_set(frame)
    mw = arm.matrix_world
    pos = {pb.name: mw @ pb.head for pb in arm.pose.bones}
    rot = {pb.name: (mw @ pb.matrix).to_quaternion() for pb in arm.pose.bones}
    return pos, rot


def body_frame(pos):
    up = (pos["Neck"] - pos["Hips"]).normalized()
    right = pos["RightUpLeg"] - pos["LeftUpLeg"]
    right = (right - up * right.dot(up)).normalized()
    fwd = up.cross(right)
    return Matrix((right, fwd, up)).transposed()


# покой актёра — поза покоя BVH (T-поза)
arm.data.pose_position = "REST"
rest_pos, _ = joints(f0)
arm.data.pose_position = "POSE"
rest_body = body_frame(rest_pos)
first_pos, _ = joints(f0)
# снять поворот актёра на первом кадре: его «вперёд» — в −Y
yaw0 = body_frame(first_pos) @ rest_body.inverted()
fwd0 = yaw0 @ Vector((0, -1, 0))
C = Vector((fwd0.x, fwd0.y, 0)).normalized().rotation_difference(Vector((0, -1, 0)))
leg_rat = (pivot["LegUpperL"] - Vector((pivot["LegUpperL"].x, pivot["LegUpperL"].y, 0))).length
leg_act = (rest_pos["LeftUpLeg"] - rest_pos["LeftFoot"]).length
scale = leg_rat / leg_act


def rest_dir(name):
    spec = REST_DIR[name]
    if isinstance(spec, tuple):
        return (pivot[spec[0]] - pivot[name]).normalized()
    return spec


def pose(frame):
    pos, rot = joints(frame)
    delta = {}
    delta["Torso"] = (C.to_matrix() @ body_frame(pos) @ rest_body.inverted()).to_quaternion()
    # голова — по направлению «шея → голова» (у конвертации CMU 2010 голова в покое наклонена: поворот кости не берём)
    delta["Head"] = Vector((0, 0, 1)).rotation_difference(C @ (pos["Head"] - pos["Neck1"]).normalized())
    for name, (a, b) in LIMBS.items():
        cur = C @ (pos[b] - pos[a]).normalized()
        delta[name] = rest_dir(name).rotation_difference(cur)
    for name, base in FOLLOW.items():
        delta[name] = delta[base]
    world = {}
    hips = C @ ((pos["Hips"] - first_pos["Hips"]) * scale)
    for name in ORDER:
        if name not in parts:
            continue
        par = PARENT.get(name)
        if par is None:
            p = pivot[name] + hips
        else:
            p = world[par][0] + delta[par] @ (pivot[name] - pivot[par])
        world[name] = (p, delta[name])
        parts[name].matrix_world = Matrix.Translation(p) @ delta[name].to_matrix().to_4x4() @ Matrix.Translation(
            -pivot[name]
        ) @ rest[name]
    return world


# камера спереди, чуть сбоку и ниже глаз; свет — солнце и мягкое окружение
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 40
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0, 0, 7.5))
cam.location = Vector((9, -30, 7))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
scene.collection.objects.link(sun)
sky = bpy.data.worlds.new("W")
sky.use_nodes = True
bg = next(n for n in sky.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.42, 0.55, 0.75, 1)
bg.inputs["Strength"].default_value = 0.8
scene.world = sky
try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 960, 960
scene.render.image_settings.file_format = "PNG"
os.makedirs(OUT, exist_ok=True)
length = f1 - f0
print("BVH кадров", length + 1, "к/с", scene.render.fps, "масштаб", round(scale, 4))
for i, share in enumerate(SHARES):
    frame = int(f0 + share * length)
    pose(frame)
    scene.frame_set(frame)
    pose(frame)  # после frame_set части выставлены заново
    scene.render.filepath = os.path.join(OUT, "kadr_%d_%04d.png" % (i + 1, frame))
    bpy.ops.render.render(write_still=True)
    print("КАДР", frame, scene.render.filepath)
print("DONE")
