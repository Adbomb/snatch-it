"""Дракон в движении (босс 10, D142 п. 14): кадры ролика и листов на запечённой модели, рядом фигура героя.

Кадры считает scripts/bosses2/dragon_film.py (место и поворот каждой части, камера, герой, свет огня). В игру ничего не пишет.
Запуск: bash tools/blend.sh dragon2_motion_show.py <кадры.json> <папка> <от:до:шаг | =1,2,3> [ширина] [проб]   — рисует кадры NNNNN.jpg, готовые пропускает
DRAGON_DRAFT=1 — черновая модель без карт (шаг draft в dragon2_export.py). Свет огня: у каждой части свой множитель свечения (Object Info → Color),
в игре это сила свечения части. Входы частей друг в друга считает scripts/bosses2/dragon_moves.py --cuts. Устройство — по образцу sphinx2_motion_show.py.
Кожа мягкая: вершины у суставов держатся за несколько частей — доли из assets/models/Boss10Dragon2.solid.json (dragon_skin.py), как в игре у меша с костями.
Зависит от: <BOSS2_TMP>/Boss10Dragon2.blend, rig.json и solid.json из dragon2_export.py, карты assets/textures/art/Boss10Dragon2.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TMP = os.environ.get("BOSS2_TMP", "C:/Users/uzhgb/snatch-it-tools/bosses2")
NAME, DRAFT = "Boss10Dragon2", os.environ.get("DRAGON_DRAFT")
ARGV = sys.argv[sys.argv.index("--") + 1 :]
AX = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # Roblox → Blender
GLOW = {0: ("Torso", "Pelvis"), 1: ("Neck",), 2: ("Head", "Jaw")}  # свет: грудь, горло, пасть


def bsdf(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def flat(name, color, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = bsdf(m)
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*color, 1), rough
    return m


def turn(v):
    return Quaternion((v[6], v[3], v[4], v[5])).to_matrix()


class Boss:
    def __init__(self, sc):
        with open(os.path.join(TMP, f"{NAME}_draft.rig.json") if DRAFT else os.path.join(ROOT, "assets", "models", f"{NAME}.rig.json"), encoding="utf-8") as f:
            self.rig = json.load(f)
        self.parts = {}
        for o in [o for o in sc.objects if o.type == "MESH"]:
            part = next((p for p in sorted(self.rig["order"], key=len, reverse=True) if o.name.split(".")[0].endswith("_" + p)), None)
            if part:
                o.parent = None
                self.parts[part] = o
        assert set(self.parts) == set(self.rig["order"]), set(self.parts) ^ set(self.rig["order"])
        self.skin()
        for m in {q for o in self.parts.values() for q in o.data.materials}:  # сила свечения — своя у каждой части
            nt, b = m.node_tree, bsdf(m)
            sock = b.inputs["Emission Strength"]
            info, mul = nt.nodes.new("ShaderNodeObjectInfo"), nt.nodes.new("ShaderNodeMath")
            split = nt.nodes.new("ShaderNodeSeparateColor")
            mul.operation = "MULTIPLY"
            nt.links.new(info.outputs["Color"], split.inputs[0])
            nt.links.new(split.outputs[0], mul.inputs[1])
            if sock.links:
                nt.links.new(sock.links[0].from_socket, mul.inputs[0])
            else:
                mul.inputs[0].default_value = sock.default_value
            nt.links.new(mul.outputs[0], sock)

    def put(self, frame, glow):
        for i, names in GLOW.items():
            for n in names:
                self.parts[n].color = (glow[i], glow[i], glow[i], 1)
        order = self.rig["order"]
        m = np.array([np.array(turn(frame[n])) for n in order])
        p = np.array([frame[n][:3] for n in order]) - np.einsum("nij,nj->ni", m, self.pivot)
        for n, o in self.parts.items():
            co, idx, w = self.held[n]
            out = sum((np.einsum("nij,nj->ni", m[idx[:, k]], co) + p[idx[:, k]]) * w[:, k : k + 1] for k in range(4))
            o.data.vertices.foreach_set("co", np.c_[out[:, 0], -out[:, 2], out[:, 1]].ravel())
            o.data.update()

    def skin(self):
        """Вершинам частей — их доли из solid.json: по месту в покое."""
        with open(os.path.join(ROOT, "assets", "models", f"{NAME}.solid.json"), encoding="utf-8") as f:
            solid = json.load(f)["parts"]
        order = self.rig["order"]
        self.pivot, self.held = np.array([self.rig["parts"][n]["pivot"] for n in order]), {}
        for n, o in self.parts.items():
            co = np.array([AX.transposed() @ v.co for v in o.data.vertices])
            there = np.array(solid[n]["v"])
            idx, w = np.zeros((len(co), 4), int), np.zeros((len(co), 4))
            far = np.linalg.norm(there[None] - co[:, None], axis=2)  # вершина меша × вершина solid.json
            for lump in lumps(o.data):  # у соседних кусков вершины бывают в одном месте, а доли разные: сперва ищется кусок целиком
                ids = min((q for _, q in solid[n]["pieces"]), key=lambda q: float(far[np.ix_(lump, q)].min(1).max()))
                ids = ids if far[np.ix_(lump, ids)].min(1).max() < 0.01 else range(len(there))
                for i in lump:
                    k = min(ids, key=lambda q: far[i, q])
                    assert far[i, k] < 0.01, (n, i, far[i, k], "solid.json от другой модели: шаг draft")
                    for q, (b, a) in enumerate(solid[n]["hold"][k]):
                        idx[i, q], w[i, q] = order.index(b), a
            self.held[n] = co + self.pivot[order.index(n)], idx, w
            o.matrix_world = Matrix.Identity(4)


def lumps(me):
    """Связные куски меша: номера вершин."""
    up = list(range(len(me.vertices)))

    def top(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i

    for e in me.edges:
        up[top(e.vertices[0])] = top(e.vertices[1])
    out = {}
    for i in up:
        out.setdefault(top(i), [])
    for i in range(len(up)):
        out[top(i)].append(i)
    return list(out.values())


class Hero:
    """Фигура игрока, 5,2 стада: стоит и смотрит на босса."""

    def __init__(self, sc):
        yellow, blue, green, dark = flat("skin", (0.93, 0.68, 0.06)), flat("shirt", (0.03, 0.22, 0.68)), flat("pants", (0.13, 0.36, 0.09)), flat("face", (0.03, 0.03, 0.03))
        self.root = bpy.data.objects.new("hero", None)
        sc.collection.objects.link(self.root)
        rows = [((2, 1, 2), (0, 0, 3), blue), ((1.15, 1.15, 1.15), (0, 0, 4.62), yellow), ((0.95, 0.95, 1.98), (0.51, 0, 1), green), ((0.95, 0.95, 1.98), (-0.51, 0, 1), green),
                ((0.95, 0.95, 1.95), (1.5, 0, 3), yellow), ((0.95, 0.95, 1.95), (-1.5, 0, 3), yellow), ((0.16, 0.06, 0.26), (0.24, -0.58, 4.72), dark), ((0.16, 0.06, 0.26), (-0.24, -0.58, 4.72), dark)]
        for size, spot, m in rows:
            bpy.ops.mesh.primitive_cube_add(size=1)
            o = bpy.context.object
            o.data.transform(Matrix.Translation(spot) @ Matrix.Diagonal((*size, 1)))
            o.data.materials.append(m)
            o.parent = self.root

    def put(self, spot, yaw):
        self.root.location = AX @ Vector(spot)
        self.root.rotation_euler = (0, 0, math.radians(yaw))


def world(sc):
    """Ясный день: земля плиткой, солнце и небесная подсветка."""
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.36, 0.52, 0.70, 1), 0.95
    n, step = 110, 8
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(x * step, y * step, 0) for x in range(-n // 2, n // 2 + 1) for y in range(-n // 2, n // 2 + 1)], [],
                   [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)])
    floor = bpy.data.objects.new("floor", me)
    sc.collection.objects.link(floor)
    for c in ((0.20, 0.23, 0.17), (0.155, 0.18, 0.135)):
        me.materials.append(flat("tile", c))
    for p in me.polygons:
        p.material_index = (p.index // n + p.index % n) % 2
    for energy, color, deg in ((3.6, (1.0, 0.95, 0.86), (42, 14, 32)), (1.5, (0.62, 0.76, 1.0), (58, 0, 205))):
        light = bpy.data.lights.new("sun", "SUN")
        light.energy, light.color, light.angle = energy, color, 0.08
        o = bpy.data.objects.new("sun", light)
        o.rotation_euler, o["deg"] = [math.radians(q) for q in deg], deg
        sc.collection.objects.link(o)


def draw(sc, boss, data):
    out, what = ARGV[1:3]
    width, samples = int(ARGV[3]) if len(ARGV) > 3 else 1280, int(ARGV[4]) if len(ARGV) > 4 else 24
    for o in [o for o in sc.objects if o not in boss.parts.values()]:
        bpy.data.objects.remove(o)
    hero = Hero(sc)
    world(sc)
    cam = bpy.data.cameras.new("cam")
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    sc.camera, cam.sensor_fit, cam.clip_end = co, "VERTICAL", 1500
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = e
            break
        except TypeError:
            continue
    sc.eevee.taa_render_samples = samples
    sc.view_settings.view_transform = "Standard"
    high = int(os.environ.get("HIGH", width * 9 // 16))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = width, high, 100
    sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 94
    os.makedirs(out, exist_ok=True)
    rows = data["frames"]
    if what.startswith("="):
        todo = [int(q) for q in what[1:].split(",")]
    else:
        a, b, s = (int(q) for q in what.split(":"))
        todo = range(a, min(b, len(rows)), s)
    for i in todo:
        path = os.path.join(out, f"{i:05d}.jpg")
        if os.path.exists(path) and not os.environ.get("AGAIN"):
            continue
        r = rows[i]
        boss.put(r["parts"], r.get("glow", (1, 1, 1)))
        hero.put(*r["hero"])
        eye, look = AX @ Vector(r["cam"][:3]), AX @ Vector(r["cam"][3:6])
        cam.angle = math.radians(r["cam"][6])
        co.location = eye
        for o in [o for o in sc.objects if "deg" in o]:  # солнце со стороны камеры: бок в тени не разглядеть
            x, y, z = o["deg"]
            o.rotation_euler = [math.radians(q) for q in ((x, y, z) if eye.x > 0 else (x, -y, -z))]
        co.rotation_euler = (eye - look).to_track_quat("Z", "Y").to_euler()
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
    print("SHOW_OK", what, len(todo))


with open(ARGV[0], encoding="utf-8") as _f:
    DATA = json.load(_f)
bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, NAME + ("_draft" if DRAFT else "") + ".blend"))
BOSS = Boss(bpy.context.scene)
draw(bpy.context.scene, BOSS, DATA)
