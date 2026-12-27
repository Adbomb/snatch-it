"""Проба движений босса (D142 п. 10): кадры ролика «было — стало» на запечённой модели, герой и луч — простыми фигурами.

Кадры — из scripts/bosses2/dog_flex_fight.py и dog_flex_life.py (место и поворот каждой части, оси Roblox); герой, камера и лучи —
из клипа боя (assets/models/Boss1_DogFight/clip.json). В игру ничего не пишет.
Запуск: blender --background --factory-startup --python boss_motion_show.py -- <кадры.json> <old|new> <папка> <что> [ширина] [проб]
  что — «182:408:2» (кадры 1/60 с: от, до, шаг) или «=182,190,200»; у клипов вне боя номера кадров свои, камера — в кадрах.
Переменная SHOW_VIEW — side | front | near | top: своя камера вместо камеры клипа (для разбора). SHOW_DARK=1 — силуэт: пёс
чёрный, небо светлое, глаза видны (проверка галопа 3,03–4,82). SHOW_END — кадры конца боя (scripts/lune/dog_end_dump.luau):
из них камера и герой с T 35,27; без неё — assets/models/Boss1_DogFight/end.json. SHOW_INK=1_zamah | 2_kasanie | 3_otdacha —
карты комикса (scripts/bosses2/comic_maps.py) вместо обычных, без света сцены.
Зависит от: <босс>.blend из boss2_export.py join (папка BOSS2_TMP), карты assets/textures/art/<имя>.
"""

import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ARGV = sys.argv[sys.argv.index("--") + 1:]
AX = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # Roblox → Blender
AX4 = AX.to_4x4()
LOOKS = {"old": "Boss1Dog2", "new": "Boss1Dog2Flex"}
VIEW = os.environ.get("SHOW_VIEW")
DARK = os.environ.get("SHOW_DARK")


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def flat(name, color, rough=0.8, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = bsdf(m)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = glow
    return m


def cf(v):
    x = [float(q) for q in v]
    if len(x) == 4:
        return Quaternion((x[3], *x[:3])).to_matrix().to_4x4()
    return Matrix.Translation(x[:3]) @ Quaternion((x[6], *x[3:6])).to_matrix().to_4x4()


class Boss:
    def __init__(self, sc, name):
        with open(os.path.join(ROOT, "assets", "models", f"{name}.rig.json"), encoding="utf-8") as f:
            rig = json.load(f)
        mats = {}
        for kind in rig["uv"]:
            m = bpy.data.materials.new(kind)
            m.use_nodes = True
            nt, b = m.node_tree, bsdf(m)
            maps = {}
            for k in ("color", "glow", "normal"):
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = bpy.data.images.load(os.path.join(ROOT, "assets", "textures", "art", name, f"{name}_{kind}_{k}.png"))
                if k != "color":
                    t.image.colorspace_settings.name = "Non-Color"
                maps[k] = t
            nt.links.new(maps["color"].outputs[0], b.inputs["Base Color"])
            nt.links.new(maps["color"].outputs[0], b.inputs["Emission Color"])
            gain = nt.nodes.new("ShaderNodeMath")
            gain.operation = "MULTIPLY_ADD"
            gain.inputs[1].default_value, gain.inputs[2].default_value = 2.2, 0.06
            nt.links.new(maps["glow"].outputs[0], gain.inputs[0])
            nt.links.new(gain.outputs[0], b.inputs["Emission Strength"])
            bump = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(maps["normal"].outputs[0], bump.inputs["Color"])
            nt.links.new(bump.outputs[0], b.inputs["Normal"])
            b.inputs["Roughness"].default_value = 0.78
            if os.environ.get("SHOW_INK"):
                art = os.path.join(ROOT, "assets", "textures", "art", "boss1dog2_comic", f"{name}_{kind}_{os.environ['SHOW_INK']}.png")
                maps["color"].image = bpy.data.images.load(art)
                nt.links.remove(b.inputs["Base Color"].links[0])
                b.inputs["Base Color"].default_value = (0, 0, 0, 1)
                gain.inputs[1].default_value, gain.inputs[2].default_value = 0.0, 1.0
            if DARK:
                nt.links.remove(b.inputs["Base Color"].links[0])
                b.inputs["Base Color"].default_value = (0, 0, 0, 1)
                b.inputs["Roughness"].default_value = 1
                gain.inputs[1].default_value, gain.inputs[2].default_value = 0.0, 0.0
            mats[kind] = m
        self.parts, self.pivot = {}, {n: Vector(p["pivot"]) for n, p in rig["parts"].items()}
        for o in list(sc.objects):
            part = next((p for p in sorted(rig["order"], key=len, reverse=True) if o.name.split(".")[0].endswith("_" + p)), None)
            o.data.materials.clear()
            o.data.materials.append(mats[rig["parts"][part]["map"]])
            o.parent = None
            self.parts[part] = o
        assert set(self.parts) == set(rig["order"]), set(self.parts) ^ set(rig["order"])
        self.eye = {n: rig["parts"][n]["center"] for n in rig["order"]}

    def put(self, frame, size):
        for n, o in self.parts.items():
            v = frame[n]
            q = Quaternion((v[6], v[3], v[4], v[5])).to_matrix()
            o.matrix_world = Matrix.Translation(AX @ Vector(v[:3])) @ (AX @ q @ AX.transposed()).to_4x4() @ Matrix.Scale(size, 4)

    def point(self, frame, name, off, size):
        v = frame[name]
        return Vector(v[:3]) + Quaternion((v[6], v[3], v[4], v[5])).to_matrix() @ (Vector(off) * size)


class Hero:
    def __init__(self, sc):
        self.sc = sc
        yellow, blue, green = flat("skin", (0.93, 0.72, 0.05)), flat("shirt", (0.03, 0.25, 0.72)), flat("pants", (0.16, 0.42, 0.10))
        rows = dict(Torso=((2, 1.8, 1), blue), Head=((1.1, 1.1, 1.1), yellow))
        for t in "LR":
            rows |= {"UArm" + t: ((0.8, 1.0, 0.8), yellow), "FArm" + t: ((0.8, 1.1, 0.8), yellow), "ULeg" + t: ((0.9, 1.1, 0.9), green), "LLeg" + t: ((0.9, 1.1, 0.9), green)}
        self.parts = {k: self.cube(s, m) for k, (s, m) in rows.items()}
        self.ball = self.cube((1.5, 1.7, 1.5), flat("ball", (1.0, 0.36, 0.05), glow=0.6))
        self.beams = [self.tube(flat("beam", (0.45, 0.9, 1.0), glow=9.0), 0.16) for _ in range(3)]

    def cube(self, size, m):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        o.data.transform(Matrix.Diagonal((size[0], size[2], size[1], 1)))
        o.data.materials.append(m)
        return o

    def tube(self, m, r):
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=1, vertices=8)
        o = bpy.context.object
        o.data.materials.append(m)
        o.visible_shadow = False
        return o

    def put(self, hips, joints, ball):
        T = Matrix.Translation

        def place(o, m):
            o.matrix_world = AX4 @ m @ AX4.transposed()

        h, g = cf(hips), lambda n: cf(joints[n]) if len(joints[n]) == 4 else cf([0, 0, 0, *joints[n][3:]])
        t = h @ g("Torso")
        place(self.parts["Torso"], t @ T((0, 1.1, 0)))
        place(self.parts["Head"], t @ T((0, 2.1, 0)) @ g("Head") @ T((0, 0.6, 0)))
        for k, s in (("R", 1), ("L", -1)):
            u = t @ T((1.4 * s, 1.7, 0)) @ g("UArm" + k)
            f = u @ T((0, -0.95, 0)) @ g("FArm" + k)
            place(self.parts["UArm" + k], u @ T((0, -0.45, 0)))
            place(self.parts["FArm" + k], f @ T((0, -0.55, 0)))
            u = h @ T((0.5 * s, 0, 0)) @ g("ULeg" + k)
            f = u @ T((0, -1, 0)) @ g("LLeg" + k)
            place(self.parts["ULeg" + k], u @ T((0, -0.5, 0)))
            place(self.parts["LLeg" + k], f @ T((0, -0.5, 0)))
        place(self.ball, cf(ball[:7]) @ T((0, 0.85, 0)))

    def beam(self, i, a, b):
        o = self.beams[i]
        o.hide_render = a is None
        if a is not None:
            a, b = AX @ Vector(a), AX @ Vector(b)
            way = b - a
            o.matrix_world = Matrix.Translation((a + b) / 2) @ way.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, way.length, 1))

    def hide(self):
        for o in (*self.parts.values(), self.ball, *self.beams):
            o.hide_render = True


def world(sc, storm):
    """Земля плиткой, стены каньона; гроза или день."""
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.05, 0.17, 0.23, 1) if storm else (0.30, 0.50, 0.72, 1)
    bg.inputs[1].default_value = 1.35 if storm else 0.85
    n, step = 60, 6
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(x * step, y * step, 0) for x in range(-n // 2, n // 2 + 1) for y in range(-n // 2, n // 2 + 1)], [],
                   [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)])
    floor = bpy.data.objects.new("floor", me)
    sc.collection.objects.link(floor)
    tiles = ((0.07, 0.22, 0.27), (0.05, 0.165, 0.21)) if storm else ((0.17, 0.19, 0.15), (0.13, 0.15, 0.12))
    for c in tiles:
        me.materials.append(flat("tile", c))
    for p in me.polygons:
        p.material_index = (p.index // n + p.index % n) % 2
    if storm and not VIEW:
        for s in (-1, 1):
            for i in range(-6, 14):  # уступы стен: виден ход
                bpy.ops.mesh.primitive_cube_add(size=1, location=(s * (46 + 3 * (i % 3)), -i * 16, 11 + 4 * (i % 2)))
                o = bpy.context.object
                o.scale = (12, 15.6, 22 + 8 * (i % 2))
                o.data.materials.append(flat("wall", (0.055, 0.075, 0.08) if i % 2 else (0.075, 0.06, 0.085)))
    for kind, energy, color, turn in (("SUN", 4.4 if storm else 3.4, (0.78, 0.93, 1.0) if storm else (1.0, 0.95, 0.86), (38, 12, 28)), ("SUN", 1.6, (1.0, 0.72, 0.5) if storm else (0.6, 0.75, 1.0), (55, 0, 200))):
        light = bpy.data.lights.new("sun", kind)
        light.energy, light.color, light.angle = energy, color, 0.1
        o = bpy.data.objects.new("sun", light)
        o.rotation_euler = [math.radians(q) for q in turn]
        sc.collection.objects.link(o)


def main():
    src, who, out, what = ARGV[:4]
    width, samples = int(ARGV[4]) if len(ARGV) > 4 else 960, int(ARGV[5]) if len(ARGV) > 5 else 16
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    fight = "views" not in data
    bpy.ops.wm.open_mainfile(filepath=os.path.join(os.environ["BOSS2_TMP"], LOOKS[who] + ".blend"))
    sc = bpy.context.scene
    boss = Boss(sc, LOOKS[who])
    world(sc, fight)
    last = {}
    if fight:
        with open(os.environ.get("SHOW_END") or os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "end.json"), encoding="utf-8") as f:
            last = {r["frame"]: r for r in json.load(f)}
    if fight:
        with open(os.path.join(ROOT, "assets", "models", "Boss1_DogFight", "clip.json"), encoding="utf-8") as f:
            clip = json.load(f)
        hero = Hero(sc)
    cam = bpy.data.cameras.new("cam")
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    sc.camera, cam.sensor_fit, cam.clip_end = co, "VERTICAL", 900
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = e
            break
        except TypeError:
            continue
    sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = width, width * 9 // 16
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94
    os.makedirs(out, exist_ok=True)
    if what.startswith("="):
        frames = [int(q) for q in what[1:].split(",")]
    else:
        a, b, s = (int(q) for q in what.split(":"))
        frames = range(a, b, s)
    rows = data[who]
    for f in frames:
        path = os.path.join(out, f"{f:05d}.jpg")
        js = rows[str(f)]
        size = data["size"] * data.get("sizes", {}).get(str(f), 1)
        boss.put(js, size)
        if fight:
            t = clip["t"]
            i = max(k for k in range(len(t)) if t[k] <= f)
            cuts = {*clip["cuts"], *clip["jumps"]}
            n = i + 1 if i + 1 < len(t) and t[i + 1] not in cuts else i
            k = 0 if n == i else (f - t[i]) / (t[n] - t[i])
            c = [p + (q - p) * k for p, q in zip(clip["camera"][i], clip["camera"][n])]
            hero.put(clip["player"]["hips"][i], {q: v[i] for q, v in clip["player"]["joints"].items()}, clip["lovibum"][i])
            T, eye, look, fov, roll = f / 60, Vector(c[:3]), Vector(c[3:6]), c[6], c[7]
            if f >= min(last):
                r = last[f]
                hero.put(r["hips"], r["hero"], r["ball"])
                eye, look, fov, roll = Vector(r["eye"]), Vector(r["look"]), r["fov"], 0
            for q in range(3):
                hero.beam(q, None, None)
            for beam in clip["beams"]:
                if beam["a"] <= T <= beam["b"] and beam["to"] != "Torso":
                    old = "Pelvis" not in js
                    to = {"Jaw": ("Jaw", (0, 0.1, 0.6)), "Belly": ("Torso", (0, 0.6, 1.6)), "Paw": ("BLowerL" if old else "BFootL", (0, -1.6, 0) if old else (0, 0, 0)), "Head": ("Head", (0, 0.2, 2.6))}.get(beam["to"])
                    if to:
                        hero.beam(0, cf(clip["lovibum"][i][:7]) @ Vector((0, 1.8, 0)), boss.point(js, *to, size))
            if f >= min(last):
                hero.beam(0, cf(last[f]["ball"]) @ Vector((0, 1.5, 0)), boss.point(js, "Head", (0, 0.2, 2.6), size))
        else:
            eye, look, fov, roll = Vector(data["views"][str(f)][:3]), Vector(data["views"][str(f)][3:6]), data["views"][str(f)][6], 0
        if VIEW:
            v = js["Torso"]
            ahead = Quaternion((rows[str(f)]["Head"][6], *rows[str(f)]["Head"][3:6])).to_matrix() @ Vector((0, 0, 1))
            q = Quaternion((v[6], *v[3:6])).to_matrix() @ Vector((1, 0, 0))
            ahead = Vector((-q.z, 0, q.x)) if q.xz.length > 0.5 else Vector((ahead.x, 0, ahead.z))
            ahead.normalize()
            yaw, up = {"side": (90, 0.08), "front": (0, 0.08), "near": (40, 0.12), "back": (150, 0.2), "top": (90, 1.2), "right": (-90, 0.08)}[VIEW]
            look = Vector(v[:3]) + Vector((0, 4.5, 0))
            way = Matrix.Rotation(math.radians(yaw), 3, "Y") @ ahead
            eye, fov, roll = look + way * 52 * math.cos(up) + Vector((0, 52 * math.sin(up), 0)), 30, 0
        eye, look = AX @ eye, AX @ look
        cam.angle = math.radians(fov)
        co.location = eye
        co.rotation_euler = ((eye - look).to_track_quat("Z", "Y").to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
    print("SHOW_OK", who, len(list(frames)))


main()
