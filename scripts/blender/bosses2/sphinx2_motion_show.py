"""Сфинкс в движении (босс 4, D142 п. 14): кадры ролика и листов на запечённой модели, рядом фигура героя; проверка «ничего не проходит насквозь».

Кадры считает scripts/bosses2/sphinx_film.py (место и поворот каждой части, камера, герой). В игру ничего не пишет.
Запуск: bash tools/blend.sh sphinx2_motion_show.py <кадры.json> <папка> <от:до:шаг | =1,2,3> [ширина] [проб]   — рисует кадры NNNNN.jpg, готовые пропускает
        bash tools/blend.sh sphinx2_motion_show.py <кадры.json> check [шаг]                                    — глубина входа частей друг в друга
        bash tools/blend.sh sphinx2_motion_show.py <кадры.json> solid                                         — объём частей для sphinx_solid.py (после каждой правки модели)
SPHINX_DRAFT=1 — черновая модель без карт (шаг draft в sphinx2_export.py). Устройство — по образцу brute2_motion_show.py.
Зависит от: <BOSS2_TMP>/Boss4Sphinx2.blend и rig.json из sphinx2_export.py, карты assets/textures/art/Boss4Sphinx2.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TMP = os.environ.get("BOSS2_TMP", "C:/Users/uzhgb/snatch-it-tools/bosses2")
NAME, DRAFT = "Boss4Sphinx2", os.environ.get("SPHINX_DRAFT")
ARGV = sys.argv[sys.argv.index("--") + 1 :]
AX = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # Roblox → Blender
# что не должно резать тело: крылья, хвост, платок, подвеска, челюсть с бородой, лапы — и во что
LOOSE = ("WingL", "WingTipL", "WingR", "WingTipR", "Tail2", "Tail3", "Tassel", "NemesL", "NemesR", "Pendant", "Jaw", "Head", "FLowerL", "FLowerR", "FPawL", "FPawR", "BPawL", "BPawR", "BHockL", "BHockR")
BODY = ("Torso", "Pelvis", "Head", "FUpperL", "FLowerL", "FPawL", "FUpperR", "FLowerR", "FPawR", "BUpperL", "BLowerL", "BHockL", "BPawL", "BUpperR", "BLowerR", "BHockR", "BPawR", "Tail1", "WingL", "WingTipL", "WingR", "WingTipR")
NEAR = [{"BHock" + t, "BLower" + t} for t in "LR"] + [{"FLower" + t, "FUpper" + t} for t in "LR"] + [{"FPaw" + t, "FLower" + t} for t in "LR"] + [{"BPaw" + t, "BHock" + t} for t in "LR"] + [{"Wing" + t, "WingTip" + t} for t in "LR"] + [{"Jaw", "Head"}, {"Tail1", "Tail2"}, {"Tail1", "Pelvis"}]  # соседи по суставу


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

    def put(self, frame, size=1.0):
        """size — во сколько раз мельче или крупнее: для сравнения роста."""
        for n, o in self.parts.items():
            v = frame[n]
            o.matrix_world = Matrix.Scale(size, 4) @ Matrix.Translation(AX @ Vector(v[:3])) @ (AX @ turn(v) @ AX.transposed()).to_4x4()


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
    n, step = 80, 6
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
    sc.camera, cam.sensor_fit, cam.clip_end = co, "VERTICAL", 900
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
        boss.put(r["parts"], r.get("scale", 1.0))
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


def check(boss, data):
    """Насколько вершины одной части уходят внутрь другой сверх того, что есть в спокойной стойке, стады."""
    step = int(ARGV[2]) if len(ARGV) > 2 else 3
    back = AX.transposed()
    verts, trees = {}, {}
    for n, o in boss.parts.items():
        rows = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", rows)
        verts[n] = rows.reshape(-1, 3) @ np.array(AX)  # Blender → Roblox
        trees[n] = BVHTree.FromPolygons([tuple(v) for v in verts[n]], [tuple(p.vertices) for p in o.data.polygons])

    for n in ("NemesL", "NemesR", "Pendant"):  # верх пришит — считается свободный край
        verts[n + "/free"] = verts[n][verts[n][:, 1] < 0.35 * verts[n][:, 1].min()]

    def deep(frame, a, b):
        ma, mb = np.array(turn(frame[a])), np.array(turn(frame[b]))
        p = (verts.get(a + "/free", verts[a]) @ ma.T + np.array(frame[a][:3]) - np.array(frame[b][:3])) @ mb
        lo, hi = verts[b].min(0), verts[b].max(0)
        p = p[((p > lo) & (p < hi)).all(1)]
        best = 0.0
        for v in p:
            co, no, _, far = trees[b].find_nearest(Vector(v), 1.6)
            if co is not None and (Vector(v) - co).dot(no) < -1e-4 and far > best and all(  # внутри по трём лучам: у открытых частей одной нормали мало
                    (hit := trees[b].ray_cast(Vector(v), Vector(d)))[0] is not None and hit[1].dot(Vector(d)) > 0 for d in ((1, 0.13, 0.07), (-0.11, 1, 0.05), (0.03, -0.09, -1))):
                best = far
        return best

    pairs = [(a, b) for a in LOOSE for b in BODY if a != b and {a, b} not in NEAR]
    calm = data["clips"]["combat_idle"][0]
    rest = {q: deep(calm, *q) for q in pairs}
    for clip, frames in data["clips"].items():
        worst = {}
        for i in range(0, len(frames), step):
            for q in pairs:
                d = deep(frames[i], *q)
                if d - rest[q] > 0.12 and d > worst.get(q, (0, 0))[0]:
                    worst[q] = (round(d, 2), round(i / 60, 2))
        print("THROUGH", clip, ", ".join(f"{a} в {b}: {v[0]} на {v[1]} с (в покое {rest[(a, b)]:.2f})" for (a, b), v in sorted(worst.items(), key=lambda q: -q[1][0])) or "чисто", flush=True)


def front(boss):
    """Рельеф груди спереди: до какого места по Z выступает тело в осях груди — на нём лежат концы платка (sphinx_body.hang)."""
    o = boss.parts["Torso"]
    tree = BVHTree.FromPolygons([tuple(np.array(AX) @ np.array(v.co)) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    xs, ys = np.arange(-6.0, 6.01, 0.25), np.arange(-4.5, 4.51, 0.25)
    rows = []
    for y in ys:
        got = [tree.ray_cast(Vector((float(x), float(y), 30.0)), Vector((0, 0, -1)))[0] for x in xs]
        rows.append([round(g.z, 2) if g is not None else -9.0 for g in got])
    path = os.path.join(ROOT, "assets", "models", NAME + ".front.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"x": [float(xs[0]), 0.25], "y": [float(ys[0]), 0.25], "z": rows}, f)
    print("FRONT_OK", path, len(rows), len(rows[0]))


def solid(boss):
    """Объём частей: на сетке — насколько точка внутри части (плюс) или снаружи (минус), стады; вершины — чем часть упирается в другие."""
    out = {}
    for n, o in boss.parts.items():
        v = np.array([tuple(q.co) for q in o.data.vertices]) @ np.array(AX)
        out[n + ":v"] = v.astype(np.float32)
        if n not in BODY:
            continue
        step = 0.15 if n[0] in "BF" else 0.2
        tree = BVHTree.FromPolygons([tuple(q) for q in v], [tuple(p.vertices) for p in o.data.polygons])
        lo = v.min(0) - 0.6
        size = np.ceil((v.max(0) + 0.6 - lo) / step).astype(int) + 1
        grid = np.empty(size, np.float32)
        for i in np.ndindex(*size):
            q = Vector(lo + np.array(i) * step)
            far = tree.find_nearest(q)[3]
            inside = all((hit := tree.ray_cast(q, Vector(d)))[0] is not None and hit[1].dot(Vector(d)) > 0 for d in ((1, 0.13, 0.07), (-0.11, 1, 0.05), (0.03, -0.09, -1)))
            grid[i] = far if inside else -far
        out[n + ":g"], out[n + ":o"] = np.clip(np.round(grid * 50), -127, 127).astype(np.int8), np.array([*lo, step], np.float32)
    path = os.path.join(ROOT, "assets", "models", NAME + ".solid.npz")
    np.savez_compressed(path, **out)
    print("SOLID_OK", path, os.path.getsize(path), {k: v.shape for k, v in out.items() if k.endswith(":g")})


with open(ARGV[0], encoding="utf-8") as _f:
    DATA = json.load(_f)
bpy.ops.wm.open_mainfile(filepath=os.path.join(TMP, NAME + ("_draft" if DRAFT else "") + ".blend"))
BOSS = Boss(bpy.context.scene)
if ARGV[1] == "check":
    check(BOSS, DATA)
elif ARGV[1] == "front":
    front(BOSS)
elif ARGV[1] == "solid":
    solid(BOSS)
else:
    draw(bpy.context.scene, BOSS, DATA)
