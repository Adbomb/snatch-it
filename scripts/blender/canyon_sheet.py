"""Лист проверки каньона зоны (LEVELS_VIDEO_SPEC §8-2, §x.8): рендеры из готовых FBX до загрузки в Roblox.

Импортирует меши стен (assets/models/canyon/canyon_walls.json) и растений (canyon_plants.json) этой зоны, ставит
правую сторону и левую (тот же меш, поворот 180° через центр зоны), повторяет зону вдоль трассы («длинная зона»,
§8-4), кладёт пол клетками зоны (§x.1), растения — по расстановке из манифеста растений, и рендерит:
  ref.png      — камера кадра сравнения §x.8 (1024 × 576, FOV по вертикали, наклон, поворот);
  overview.png — вид 3/4 на одну зону сверху;
  plants.png   — растения зоны в ряд.
Цвета материалов — цели кадра (manifest color); туман — смешение с цветом тумана по расстоянию (доля
1 − exp(−a·d)), небо — градиент по высоте кадра. Это проверочный рендер, не калибровка Studio (§0.3).
Запуск: blender --background --factory-startup --python scripts/blender/canyon_sheet.py -- <репо> <зона> <папка>
Зависит от canyon_mesh, bpy.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canyon_mesh as C  # noqa: E402

ZL = 48.0

# пол (§x.1): границы столбцов поперёк, ряды от входа, два тона (клетка у входа на оси — тон 1)
FLOOR = {
    1: ([-40, -25.7, -8.55, 8.55, 25.7, 40], [17.1, 17.1, 13.8], ("BEDE22", "8DD608")),
    2: ([-40, -24.9, -8.3, 8.3, 24.9, 40], [16.6, 16.6, 14.8], ("EBD162", "DAD074")),
    3: ([-40, -24, -8, 8, 24, 40], [16, 16, 16], ("C4D580", "9AB952")),
    4: ([-40, -24, -8, 8, 24, 40], [16, 16, 16], ("8AA019", "677C0D")),
}
# свет и воздух (§x.6): цвет тумана, плотность (на стад), небо снизу (горизонт) вверх, солнце (на солнце, игра)
AIR = {
    1: ("69C3E1", 0.0015, ["69C3E1", "63CAEB", "49BEEB", "31AEE8", "1F99E2", "0F88DA", "0578D0", "0068C7"],
        (-0.08, 0.97, 0.21)),
    2: ("F9BC64", 0.0035, ["F9BC64", "F6C066", "F2C268", "E9C066", "E1BC67", "DAB468", "D1A866", "C89D61"],
        (0.0, 0.85, -0.5)),
    3: ("74516B", 0.00165, ["667AA3", "4B8EBD", "2880B6", "0F68B0", "0050A3", "003F94"], (0.40, 0.92, 0.0)),
    4: ("5A2CA0", 0.0035, ["572B90", "3A2CB0", "404DC3", "404DC3", "7F5CA6", "9573BF"], (0.3, 0.8, 0.5)),
}
# камера кадра сравнения (§x.8): позиция (игра, локально к зоне 0), поворот от −Z (град, + вправо к +X),
# наклон (град, + вверх), FOV по вертикали, линия горизонта в кадре (доля высоты снизу)
CAMS = {
    1: ((0.0, 20.0, 44.4), 0.0, -3.1, 70.0),
    2: ((0.0, 14.3, 30.0), 0.0, 0.5, 61.0),
    3: ((-24.0, 11.3, 8.0), 45.0, 10.0, 70.0),
    4: ((21.3, 11.3, 21.6), -43.0, 10.0, 67.0),
}


# с какой копии зоны ставить растения на кадре сравнения: у зоны 4 копия перед окном (z_l < 0) в видео другая —
# там нет гигантских грибов у камеры (§4.5, окно z_l 0…48)
PLANTS_FROM = {1: -1, 2: -1, 3: -1, 4: 0}


def lin(h):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in C.rgb(h))


MATS = {}
CAM_LOC = [Vector((0, 0, 0))]


def material(hexcol, zone, emit=0.0):
    key = (hexcol, emit)
    if key in MATS:
        return MATS[key]
    fog, dens, _, _ = AIR[zone]
    m = bpy.data.materials.new(f"m_{hexcol}")
    m.use_nodes = True
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*lin(hexcol), 1)
    bsdf.inputs["Roughness"].default_value = 0.85
    for name in ("Specular IOR Level", "Specular"):
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = 0.0  # без белого блика: цвет детали = цель кадра
    # расстояние до камеры — явно, от точки поверхности до позиции камеры вида (CAM_LOC задаёт вид до постройки)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dist = nt.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = CAM_LOC[0]
    nt.links.new(geo.outputs["Position"], dist.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = -dens
    nt.links.new(dist.outputs["Value"], mul.inputs[0])
    ex = nt.nodes.new("ShaderNodeMath")
    ex.operation = "EXPONENT"
    nt.links.new(mul.outputs[0], ex.inputs[0])
    sub = nt.nodes.new("ShaderNodeMath")
    sub.operation = "SUBTRACT"
    sub.inputs[0].default_value = 1.0
    nt.links.new(ex.outputs[0], sub.inputs[1])
    # почти плоский свет: 0.8 цвета детали — свечение, остальное — рассеянный свет и солнце (форма читается),
    # чтобы цвет грани в кадре был близок к цели кадра при любом наклоне
    glow = nt.nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (*lin(hexcol), 1)
    glow.inputs["Strength"].default_value = 0.65
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(bsdf.outputs[0], add.inputs[0])
    nt.links.new(glow.outputs[0], add.inputs[1])
    # доли тумана §x.6 замерены в кадре (sRGB); смешение шейдера линейное — f^1.7 даёт ту же долю для тёмной
    # стены и светлого тумана (проверено на чёрной стене и белом тумане, 2026-12-03)
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.7
    nt.links.new(sub.outputs[0], pw.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*lin(fog), 1)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(pw.outputs[0], mix.inputs[0])
    nt.links.new(add.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    MATS[key] = m
    return m


def setup(zone, res=(1024, 576)):
    C.reset()
    MATS.clear()
    scene = bpy.context.scene
    engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    try:
        scene.eevee.taa_render_samples = 32
    except AttributeError:
        pass
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = 0.35
    scene.render.film_transparent = True  # небо — градиент §x.6 кладёт сборщик листа (canyon_compare.py)
    sun_dir = Vector(AIR[zone][3]).normalized()
    sd = C.P(*sun_dir)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 0.9
    sun.angle = math.radians(3)
    so = bpy.data.objects.new("sun", sun)
    scene.collection.objects.link(so)
    so.rotation_euler = sd.to_track_quat("Z", "Y").to_euler()
    return scene


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, axis_forward="-Z", axis_up="Y")
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def place(ob, x, y, z, turn=0.0, scale=1.0):
    """Экземпляр меша в координатах игры: ob — исходный объект (вершины в своих координатах), turn — поворот
    вокруг вертикали (градусы)."""
    inst = bpy.data.objects.new(ob.name + "_i", ob.data)
    bpy.context.scene.collection.objects.link(inst)
    inst.location = C.P(x, y, z)
    inst.rotation_euler = Euler((0, 0, math.radians(turn)))
    inst.scale = (scale, scale, scale)
    return inst


def walls(repo, zone, copies):
    man = json.load(open(os.path.join(repo, "assets", "models", "canyon", "canyon_walls.json"), encoding="utf-8"))
    report = []
    for m in man["meshes"]:
        if m["zone"] != zone:
            continue
        obs = import_fbx(os.path.join(repo, m["file"]))
        ob = obs[0]
        ob.data.materials.append(material(m["color"], zone))
        c, s = C.game_bounds(ob)
        report.append((m["name"], [round(v, 2) for v in c], m["center"]))
        ob.hide_render = True
        for k in copies:
            place(ob, 0, 0, -ZL * k)  # правая
            place(ob, 0, 0, -ZL * k - ZL, 180.0)  # левая: (x, z) → (−x, −48 − z)
    return report


def floor(zone, copies):
    xs, rows, tones = FLOOR[zone]
    me_cache = {}
    for k in copies:
        for ri, L in enumerate(rows):
            z0 = -ZL * k - sum(rows[:ri])
            for ci in range(len(xs) - 1):
                t = tones[(ri + ci + (len(xs) - 1) // 2) % 2]
                key = t
                if key not in me_cache:
                    me_cache[key] = material(t, zone)
                bpy.ops.mesh.primitive_cube_add(size=1)
                ob = bpy.context.active_object
                x0, x1 = xs[ci], xs[ci + 1]
                ob.location = C.P((x0 + x1) / 2, -0.5, z0 - L / 2)
                ob.scale = (x1 - x0, L, 1.0)
                ob.data.materials.append(me_cache[key])
    # земля под стенами за пределами пола, чтобы не просвечивало небо
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object
    ob.location = C.P(0, -1.6, -ZL * (min(copies) + max(copies) + 1) / 2)
    ob.scale = (600, ZL * (len(copies) + 2), 1)
    ob.data.materials.append(material("3A2A10", zone))


def plants(repo, zone, copies, sheet_only=False):
    path = os.path.join(repo, "assets", "models", "canyon", "canyon_plants.json")
    if not os.path.exists(path):
        return {}
    man = json.load(open(path, encoding="utf-8"))
    models = {}
    for m in man["models"]:
        if m["zone"] != zone:
            continue
        obs = import_fbx(os.path.join(repo, m["file"]))
        parts = []
        for ob in obs:
            part = next(p for p in m["parts"] if p["name"] == ob.name.split(".")[0])
            ob.data.materials.append(material(part["color"], zone))
            ob.hide_render = True
            parts.append(ob)
        models[m["model"]] = (parts, m)
    if sheet_only:
        return models
    for p in man.get("place", {}).get(str(zone), []):
        if p["model"] not in models:
            continue
        for k in copies:
            for ob in models[p["model"]][0]:
                place(ob, p["x"], p["y"], p["z"] - ZL * k, p.get("turn", 0.0), p.get("scale", 1.0))
    return models


def camera(pos, yaw, pitch, fov, name="cam"):
    cam = bpy.data.cameras.new(name)
    cam.sensor_fit = "VERTICAL"
    cam.angle = math.radians(fov)
    cam.clip_end = 4000
    ob = bpy.data.objects.new(name, cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = C.P(*pos)
    yr, pr = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(yr) * math.cos(pr), math.sin(pr), -math.cos(yr) * math.cos(pr)))
    ob.rotation_euler = C.P(*d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = ob
    return ob


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDER", path)


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :]
    repo, zone, out = os.path.abspath(argv[0]), int(argv[1]), os.path.abspath(argv[2])
    what = argv[3:] or ["ref", "overview", "plants"]
    os.makedirs(out, exist_ok=True)
    if "ref" in what:
        setup(zone)
        CAM_LOC[0] = C.P(*CAMS[zone][0])
        copies = range(-1, 6)
        rep = walls(repo, zone, copies)
        for name, got, want in rep:
            print("BOUNDS", name, got, want)
        floor(zone, copies)
        plants(repo, zone, [k for k in copies if k >= PLANTS_FROM[zone]])
        pos, yaw, pitch, fov = CAMS[zone]
        camera(pos, yaw, pitch, fov)
        render(os.path.join(out, f"z{zone}_ref.png"))
    if "overview" in what:
        setup(zone, (1600, 900))
        CAM_LOC[0] = C.P(-95.0, 95.0, 70.0)
        copies = range(0, 1)
        walls(repo, zone, copies)
        floor(zone, copies)
        plants(repo, zone, copies)
        camera((-95.0, 95.0, 70.0), 45.0 + 180.0 - 360.0 + 0.0, -28.0, 50.0, "ov")
        # камера сзади-слева-сверху, смотрит на правую стену зоны
        ob = bpy.context.scene.camera
        tgt = C.P(40.0, 30.0, -24.0)
        ob.rotation_euler = (tgt - ob.location).to_track_quat("-Z", "Y").to_euler()
        render(os.path.join(out, f"z{zone}_overview.png"))
    if "plants" in what:
        AIR[zone] = (AIR[zone][0], 0.0) + AIR[zone][2:]  # ряд растений — без тумана
        setup(zone, (1600, 700))
        models = plants(repo, zone, [0], sheet_only=True)
        x = 0.0
        biggest = 1.0
        for name, (parts, m) in models.items():
            w = m["size"][0]
            x += w / 2 + 2
            for ob in parts:
                place(ob, x - m["center"][0], 0, -m["center"][2])
            x += w / 2 + 2
            biggest = max(biggest, m["size"][1])
        floor_m = material("5A5A5A", zone)
        bpy.ops.mesh.primitive_cube_add(size=1)
        g = bpy.context.active_object
        g.location = C.P(x / 2, -0.5, 0)
        g.scale = (x + 20, 60, 1)
        g.data.materials.append(floor_m)
        d = max(0.95 * x, 2.2 * biggest)  # вписать ряд по ширине (FOV 30 по вертикали, 1600 × 700) и по высоте
        camera((x / 2, biggest * 0.5, d), 0.0, -2.0, 30.0, "pl")
        render(os.path.join(out, f"z{zone}_plants.png"))


if __name__ == "__main__":
    main()
