"""Кадр «виды зоны вместе на фоне зоны» (D107, зона 1 «зелёный лес»): видны ли звери издали на полу и у стен каньона.

Что делает (Blender, фоном): строит модули видов D107 (как d107_kit) и ставит их в простую сцену зоны 1 по цветам и
размерам `src/server/World/CanyonThemes.luau` (зона 1): пол — лайм B0CD1F / 83C607 клетками 17.1, стены — шоколад
471C01 / 2A0B00 рядами блоков 1.43 с моховой шапкой 1F8A05 / 34A709 (стена 1 — на 40 от оси, высота 40; стена 2 —
55.7, высота 75.7), деревья-диски у подножия (ствол 240300, кроны 2A9006 / 248205), цветущие кусты (лист 178100,
цветок B73A69), небо голубое. Звери одной высоты (одна редкость, D100; по умолчанию 5 стадов — рост игрока), стоят
на полу вразбежку; парящие сохраняют свой зазор над землёй в той же пропорции. Камера — как у игрока (перспектива,
высота 9): ближний план (около 30 стадов) и дальний (около 70).
Это не копия зоны из игры (там стены с выемками и потёками, трава, частицы) — проверка контраста по цветам и размерам.

Запуск: blender --background --factory-startup --python d107_zone_shot.py -- <папка> <slug,slug,...> [рост]
Результат: zone_near.png, zone_far.png в папке.
Зависит от: d107_kit.py (load, T107, mesh_object), pilot/turnaround_blockout.py (setup_color), Blender 5.x.
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import d107_kit as KIT  # noqa: E402
import turnaround_blockout as TB  # noqa: E402

RES = (1600, 900)
FLOOR = ("B0CD1F", "83C607")
WALL = ("471C01", "2A0B00")
MOSS = ("1F8A05", "34A709")
TRUNK, CROWN = "240300", ("2A9006", "248205")
BUSH, FLOWER = "178100", "B73A69"
SKY = "8CC4EE"
WALL_X, WALL_H, WALL2_X, WALL2_H = 40.0, 40.0, 55.7, 75.7
CELL = 17.1


def rgb(h):
    h = h.lstrip("#")
    return tuple((int(h[i:i + 2], 16) / 255.0) ** 2.2 for i in (0, 2, 4))


def mat(name, hexc, rough=0.8, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = rgb(hexc) + (1,)
    p.inputs["Roughness"].default_value = rough
    if emit:
        for nm in ("Emission Color", "Emission"):
            if nm in p.inputs:
                p.inputs[nm].default_value = rgb(hexc) + (1,)
                break
        p.inputs["Emission Strength"].default_value = emit
    return m


MATS = {}
GEO = {}  # цвет → (вершины, грани): окружение одним мешем на цвет (тысячи блоков стен — не тысячи объектов)


def M(hexc, emit=0.0):
    key = (hexc, emit)
    if key not in MATS:
        MATS[key] = mat("env_" + hexc + ("_e" if emit else ""), hexc, emit=emit)
    return MATS[key]


def _add(hexc, v, f):
    vs, fs = GEO.setdefault(hexc, ([], []))
    o = len(vs)
    vs.extend(v)
    fs.extend(tuple(i + o for i in face) for face in f)


def box(c, s, hexc, name="env"):
    x, y, z = c
    a, b, h = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(x - a, y - b, z - h), (x + a, y - b, z - h), (x + a, y + b, z - h), (x - a, y + b, z - h),
         (x - a, y - b, z + h), (x + a, y - b, z + h), (x + a, y + b, z + h), (x - a, y + b, z + h)]
    _add(hexc, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def octo(c, r, h, hexc, n=8):
    """Восьмиугольный диск (крона дерева-диска, куст)."""
    x, y, z = c
    ring = [(x + r * math.cos(2 * math.pi * (k + 0.5) / n), y + r * math.sin(2 * math.pi * (k + 0.5) / n))
            for k in range(n)]
    v = [(px, py, z) for px, py in ring] + [(px, py, z + h) for px, py in ring]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    _add(hexc, v, f)


def flush_env():
    for hexc, (vs, fs) in GEO.items():
        me = bpy.data.meshes.new("env_" + hexc)
        me.from_pydata(vs, [], fs)
        me.materials.append(M(hexc))
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("env_" + hexc, me))
    GEO.clear()


def floor(y0, y1):
    """Пол клетками 17.1 двух тонов (как полоса зоны)."""
    nx = int(2 * WALL_X / CELL) + 1
    ny = int((y1 - y0) / CELL) + 1
    for i in range(nx):
        for j in range(ny):
            cx = -WALL_X + CELL * (i + 0.5)
            cy = y0 + CELL * (j + 0.5)
            box((cx, cy, -0.25), (CELL, CELL, 0.5), FLOOR[(i + j) % 2], "floor")


def wall(side, y0, y1, x, h, row=1.43):
    """Стена рядами блоков двух тонов и моховая шапка с каплями-свесами."""
    s = 1 if side > 0 else -1
    depth = 6.0
    k = 0
    z = 0.0
    while z < h - 3.4:
        y = y0
        while y < y1:
            ln = row * (1 + (k * 7 + int(z * 3)) % 4)
            tone = WALL[0] if (k * 37 + int(z / row) * 11) % 100 < 45 else WALL[1]  # доли 0.45 / 0.55
            box((s * (x + depth / 2), y + ln / 2, z + row / 2), (depth, ln - 0.02, row - 0.02), tone, "wall")
            y += ln
            k += 1
        z += row
    box((s * (x + depth / 2 - 0.3), (y0 + y1) / 2, h - 1.7), (depth + 0.6, y1 - y0, 3.4), MOSS[0], "moss")
    for i in range(int((y1 - y0) / 4.3)):  # капли мха по кромке
        ln = (1.43, 2.15, 3.58)[i % 3]
        box((s * (x - 0.35), y0 + 4.3 * i + 1.5, h - 3.4 - ln / 2), (0.9, 2.4, ln), MOSS[i % 2], "moss")


def disc_tree(x, y, sc=1.0):
    box((x, y, 4.8 * sc), (3.6 * sc, 3.6 * sc, 9.6 * sc), TRUNK, "trunk")
    for i, (r, z) in enumerate(((4.6, 9.0), (3.8, 12.6), (2.9, 16.0))):
        octo((x, y, z * sc), r * sc, 3.0 * sc, CROWN[i % 2])


def bush(x, y):
    octo((x, y, 0), 2.6, 2.2, BUSH)
    octo((x, y, 2.2), 1.8, 1.2, BUSH)
    for a in range(5):
        px, py = x + 2.0 * math.cos(a * 1.3), y + 2.0 * math.sin(a * 1.3)
        box((px, py, 2.0 + (a % 2) * 0.8), (0.9, 0.9, 0.9), FLOWER, "flower")


def build_creature(slug, height):
    mod = KIT.load(slug)
    pre = KIT.T107()
    mod.build(pre)
    ys = [v.co.y for v in pre.bm.verts]
    pre.bm.free()
    b = KIT.T107()
    b.front_y, b.body_len = min(ys), max(ys) - min(ys)
    mod.build(b)
    ob = KIT.mesh_object(slug, b, "color", getattr(mod, "PALETTE", None), getattr(mod, "DARK", None))
    lo, hi = KIT.bounds(ob)
    k = height / (hi.z - min(lo.z, 0.0)) if lo.z > 0 else height / (hi.z - lo.z)
    ob.scale = (k, k, k)
    bpy.context.view_layer.update()
    return ob


def cam(sc, loc, target, lens=24):
    c = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    c.data.lens = lens
    c.location = Vector(loc)
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(c)
    return c


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, slugs = argv[0], argv[1].split(",")
    height = float(argv[2]) if len(argv) > 2 else 5.0
    sc, key, fill = TB.setup_color()
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.film_transparent = False
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = rgb(SKY) + (1,)
    bg.inputs["Strength"].default_value = 1.0
    # солнце дня: сверху-сбоку, как в зоне 1; заполняющий — небо
    key.data.energy = 3.2
    key.rotation_euler = (math.radians(50), 0, math.radians(35))
    fill.data.energy = 0.6
    fill.rotation_euler = (math.radians(60), 0, math.radians(-140))
    floor(-60, 160)
    for s in (1, -1):
        wall(s, -60, 160, WALL_X, WALL_H)
        wall(s, -60, 160, WALL2_X, WALL2_H)
        for y in (6, 18, 30, 42, 66, 90, 118):
            disc_tree(s * (34.3 + (y % 5)), y)
        for y in (12, 36, 58, 80):
            bush(s * 30.0, y + (s * 3))
    flush_env()
    # звери вразбежку по полу: ближе — в середине, дальше — по оси (проверка на траве)
    spots = [(-12, 18), (6, 24), (18, 34), (-20, 42), (2, 50), (14, 62)]
    obs = []
    for slug, (x, y) in zip(slugs, spots):
        ob = build_creature(slug, height)
        lo, hi = KIT.bounds(ob)
        ob["hover"] = max(lo.z, 0.0)
        ob["cx"], ob["cy"], ob["lz"] = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z
        obs.append(ob)

    def place(ob, x, y, rz):
        # поворот вокруг начала модели: сдвиг центра габаритов поворачивается вместе с ней
        c = Vector((ob["cx"], ob["cy"], 0.0))
        c.rotate(Euler((0, 0, rz)))
        ob.rotation_euler = (0, 0, rz)
        ob.location = (x - c.x, y - c.y, -ob["lz"] + ob["hover"])

    for ob, (x, y) in zip(obs, spots):
        place(ob, x, y, math.radians(-25 if x < 0 else 25))  # морда — к игроку вполоборота
    bpy.context.view_layer.update()
    os.makedirs(out, exist_ok=True)

    def shoot(name, loc, tgt, lens=24):
        sc.camera = cam(sc, loc, tgt, lens)
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)

    shoot("zone_near", (0, -10, 9), (0, 40, 2))
    shoot("zone_far", (0, -45, 12), (0, 40, 2))
    # у стены: шестеро в ряд перед стеной (шоколад и мох — фон), вполоборота к игроку у края каньона; солнце — со
    # стороны +x: левая стена (−x) освещена, правая — в своей тени (худший случай)
    for name, x, cx, rz in (("zone_wall_sun", -26.0, 14.0, 30), ("zone_wall_shade", 26.0, -14.0, -30)):
        for i, ob in enumerate(obs):
            place(ob, x, 2 + i * 9.0, math.radians(rz))
        bpy.context.view_layer.update()
        shoot(name, (cx, 24, 7), (x * 40 / 26, 24, 6), lens=22)
    print("ZONE_OK", out)


main()
