"""D114 · Веки монстров D107: две маленькие детали на голове (LidL, LidR) — моргание. Тела и карт вида не меняет.

Веко — плоская гранёная скорлупка перед глазом: в закрытом положении накрывает белок, радужку и блик целиком и уходит
верхним краем внутрь брови; сдвинутое на половину slide — прищур (закрыта половина глаза); открытое — сдвинуто на весь
slide и не рисуется (прозрачность 1 — клиент, CreatureLife). Цвет — с той же карты вида, поэтому новых карт нет и золото
Легендарного работает само. Правило века (дизайнер 2026-12-21, D114 п. 9): цвет — с кожи брови прямо над глазом (луч
спереди в точку brow), чуть светлее в пределах допуска (LIFT); полоса под бровью (выше складки fold) — ровно цвет брови;
нижний край — тёмная обводка глаза, линия ресниц дугой «◡» до внешнего угла. Веко — на всю ширину брови: отдельное пятно,
светлое или тёмное, со светлыми полосами по бокам читается как очки (проверено в Studio на пяти формах).
Предел D114: ≤ 50 треугольников на лицо (все веки вместе).

Что пишет: assets/models/monsters/d107/<ID>_Lids.fbx — веки обоих лиц одним файлом (Art_<ID>_LidL/R, Art_<ID>Stern_LidL/R)
и <ID>_Lids.json — точка, габарит и сдвиг каждого века (оси Roblox, как rig.json). Кадры — <папка>/<лицо>_<вид>_<open|mid|shut>.png.
Проверки: предел треугольников; закрытый глаз не виден ни с одного из 6 ракурсов;
цвет века на карте отличается от брови не больше чем на LUMA. Глазами по кадрам mid — веко на полпути
не торчит выше брови. В игре после загрузки — замер на кадре: веко ±10 к брови над ним, край века не светлее его середины
больше чем на 15.

Запуск: blender --background --factory-startup --python scripts/blender/d107/lids.py -- <ID…> [--out папка кадров]
[--batch имя] [--dry]; --batch — один общий файл век на пачку (D114_Lids_<имя>.fbx), --dry — ничего не пишет в модели.
Зависит от <ID>.fbx, <ID>Stern.fbx, meta.json, карт цвета и золота вида.
"""

import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
MODELS = os.path.join(ROOT, "assets", "models", "monsters", "d107")
TEX = os.path.join(ROOT, "assets", "textures", "monsters", "d107")
GOLD = os.path.join(ROOT, "assets", "textures", "gold")
LIMIT = 50
LIFT = 1.11  # веко светлее брови во столько раз
LUMA = 10  # но не больше чем на столько яркости (0…255)


def wolf(x, z, d):
    """Точка у глаза волка (пиксели листа, d — наружу) в осях модели: eye_pt и V из z4_wolf_boss, голова ниже на 6."""
    x, y = x + 0.53 * d, 689 + 0.62 * (x - 16) - 0.85 * d
    return Vector((x, (y - 850) * 1.1, 556 - 6 - z)) * 0.0145


# rim — край у морды (d = 0.5), face — плоскость перед бликом (номера идут по кругу так же; третье число — свой d), fold —
# складка: вершины от первой до второй — отдельная полоса под бровью, наклонённая внутрь; lash — какие стороны нижние
# (тёмный край), slide — сдвиг открытого века (x, строка), brow — точка брови над глазом, откуда цвет, и верх брови
# (строка) над глазом, eye — глаз для проверки (контур белка и наибольшее d), dark — цвет линии ресниц.
SPECS = {
    "Z4SporeWolf": {"at": wolf, "yaw": -32, "dark": "141A2C", "faces": {
        "": {"rim": [(11.6, 363), (9.6, 352), (9.6, 340), (48, 340), (47.4, 353), (43.6, 361.4), (35.6, 369), (20, 369.2)],
             "face": [(14.6, 357.6), (11.5, 350.5), (11, 340, 4.2), (46.6, 340, 4.2), (45.4, 350.5), (40.2, 357), (33, 361.6),
                      (22, 361.8)], "fold": (1, 4),
             "slide": (0, -14), "lash": (4, 5, 6, 7), "brow": (30, 336.5),
             "eye": ([(15.8, 361.6), (18.6, 350), (26, 344), (36, 344), (41.4, 352), (39.6, 359.6), (33.4, 364.6), (22, 365)], 4.1)},
        "Stern": {"rim": [(8.8, 361), (11.6, 349), (34, 338), (43.6, 341), (44.4, 355), (39, 364.4), (30.6, 368.8), (18, 369.2)],
                  "face": [(12.8, 358), (14, 351), (34.6, 340.6), (41, 343.4), (40.8, 351), (35.4, 357.6), (28.6, 361), (20.4, 361.4)],
                  "slide": (-4.8, -9), "lash": (5, 6, 7), "brow": (30, 342),
                  "eye": ([(16.4, 361.4), (19, 351), (36, 343), (40, 346), (40.6, 353.6), (37, 361), (30, 365.6), (21.6, 365.4)], 4.1)}},
        "out": (0.5, 5.4)},
}


def rbx(v):
    return [round(c, 4) for c in (v.x, v.z, -v.y)]


def load(uid):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, f"{uid}.fbx"), axis_forward="-Z", axis_up="Y")
    obs = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    for o in [o for o in obs if o.type != "MESH"]:
        bpy.data.objects.remove(o)
    return [o for o in bpy.data.objects if o not in before]


def pixels(path):
    im = bpy.data.images.load(path)
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], -1)[..., :3]  # sRGB, как в файле; строка 0 — низ


def patch(head, tex, code, eye, light=1.0):
    """Треугольник развёртки головы с цветом, ближайшим к code (после запекания): у глаза и ровный."""
    want = np.array([int(code[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    uv = head.data.uv_layers.active.data
    n = tex.shape[0]
    best = None
    for p in head.data.polygons:
        q = np.array([uv[i].uv[:] for i in p.loop_indices])
        area = 0.5 * abs(sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(len(q)))) * n * n
        if area < 60:
            continue
        c = q.mean(0)
        r = np.array([tex[min(n - 1, int(v * n)), min(n - 1, int(u * n))] for u, v in
                      [c + (k - c) * t for k in q for t in (0, 0.3, 0.45)]])
        far = min((head.matrix_world @ p.center - e).length for e in eye)
        score = np.linalg.norm(np.median(r, 0) - want) + 2 * r.std(0).mean() + 0.02 * far
        if best is None or score < best[0]:
            best = (score, c, q, np.median(r, 0))
    _, c, q, col = best
    print("LID_COLOR", code, "→", "".join(f"{round(v * 255):02X}" for v in col))
    return c, c + (q - c) * 0.35


def luma(c):
    return 255 * (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])


def opt(spec, f, key, default=None):
    """Число лица f, иначе вида spec, иначе default."""
    return f.get(key, spec.get(key, default))


def groups(spec, f):
    """Веки лица по частям: [(часть, [(имя века, at)])]; at(x, z, d) — точка листа → модель (до масштаба k).
    По умолчанию — пара LidL / LidR на части spec["part"] (Head), правое — зеркало левого по X модели. У вида с
    groups — свои функции на каждое веко (две головы двуглава: голова сдвинута и повёрнута, зеркало по X не годится)."""
    if opt(spec, f, "groups"):
        return opt(spec, f, "groups")
    base = opt(spec, f, "at")
    pair = [(f"Lid{t}", (lambda s: lambda x, z, d: Vector((s, 1, 1)) * base(x, z, d))(s)) for t, s in (("L", 1), ("R", -1))]
    return [(opt(spec, f, "part", "Head"), pair)]


def brow(head, tex, at, f, k):
    """Кожа брови прямо над глазом: луч спереди в точку f["brow"] → место на развёртке и цвет."""
    bm = tree([head])
    a, b = at(*f["brow"], 20) * k, at(*f["brow"], 0) * k
    i = bm.ray_cast(a, (b - a).normalized(), 5)[2]
    if i is None:
        raise SystemExit(f"{head.name}: над глазом нет брови — проверь точку brow")
    uv, n = head.data.uv_layers.active.data, tex.shape[0]
    q = np.array([uv[j].uv[:] for j in head.data.polygons[i].loop_indices])
    c = q.mean(0)
    col = np.median([tex[int(v * n), int(u * n)] for u, v in [c + (p - c) * t for p in q for t in (0, 0.2, 0.35)]], 0)
    print("LID_BROW", "".join(f"{round(v * 255):02X}" for v in col), "яркость", round(luma(col)))
    return (c, c + (q - c) * 0.35), col


def lid(name, spec, f, fn, k, skin, under, dark):
    """Меш века: лицо веером, скошенные стороны; грани наружу. Точка детали — середина габарита."""
    at = lambda x, z, d: fn(x, z, d) * k  # noqa: E731
    d0, d1 = opt(spec, f, "out")
    cx, cz = opt(spec, f, "center", (27, 355))
    rim, top = [at(*p, d0) for p in f["rim"]], [at(*(*p, d1)[:3]) for p in f["face"]]
    n = len(rim)
    verts, faces, keys = rim + top, [tuple(range(n, 2 * n))], [skin]
    if "fold" in f:
        a, b = f["fold"]
        faces, keys = [tuple(range(n + a, n + b + 1)), (*range(n + b, 2 * n), *range(n, n + a + 1))], [under, skin]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        keys.append(dark if i in f["lash"] else skin)
    mid = sum(verts, Vector()) / len(verts)
    out = at(cx, cz, 20) - at(cx, cz, 0)
    v = [verts[i] for i in faces[-n - 1]]
    if (v[1] - v[0]).cross(v[2] - v[1]).dot(out) < 0:
        faces = [q[::-1] for q in faces]
    lo = Vector([min(p[i] for p in verts) for i in range(3)])
    hi = Vector([max(p[i] for p in verts) for i in range(3)])
    mid = (lo + hi) / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([p - mid for p in verts], [], faces)
    uv = me.uv_layers.new(name="UVMap").data
    for p, key in zip(me.polygons, keys):
        c, q = key
        for t, i in enumerate(p.loop_indices):
            uv[i].uv = c + (q[t % len(q)] - c) * 0.15
    o = bpy.data.objects.new(name, me)
    o.location = mid
    bpy.context.scene.collection.objects.link(o)
    x, z = f["slide"]
    return o, {"center": rbx(mid), "size": [round(c, 4) for c in ((hi - lo).x, (hi - lo).z, (hi - lo).y)],
               "slide": rbx(at(cx + x, cz + z, 2) - at(cx, cz, 2)), "tris": sum(len(p.vertices) - 2 for p in me.polygons)}


VIEWS = {"front": (0, 4), "q34": (-38, 8), "q34r": (38, 8), "side": (-88, 4), "top": (0, 78), "low": (-20, -30)}


def tree(obs):
    vs, ps = [], []
    for o in obs:
        b = len(vs)
        vs += [o.matrix_world @ v.co for v in o.data.vertices]
        ps += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, ps)


def direction(yaw, pitch):
    a, b = math.radians(yaw), math.radians(pitch)
    return Vector((math.sin(-a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))


def check(uid, spec, f, k, body, lids, ats):
    """Лучи из точек на поверхности глаза к 6 камерам: закрытый глаз не виден ни одной. ats — функции точки всех век
    лица; луч к глазу идёт с высоты ray (выше блика, по умолчанию 8)."""
    bpy.context.view_layer.update()
    bare, skin = tree(body), tree(lids)
    pts, top = f["eye"]
    ray = opt(spec, f, "ray", 8)
    c = [sum(p[i] for p in pts) / len(pts) for i in (0, 1)]
    seen = {}
    for name, (yaw, pitch) in VIEWS.items():
        far = direction(yaw, pitch) * 30
        was = now = 0
        for fn in ats:
            for p in pts:
                for t in (0, 0.3, 0.6, 0.85, 1):
                    q = fn(c[0] + (p[0] - c[0]) * t, c[1] + (p[1] - c[1]) * t, ray) * k
                    q0 = fn(c[0] + (p[0] - c[0]) * t, c[1] + (p[1] - c[1]) * t, 0) * k
                    hit = bare.ray_cast(q, (q0 - q).normalized(), 1)[0]  # точка на поверхности глаза
                    if hit is None or (hit - q0).length > (q - q0).length * (top + 0.1) / ray:
                        continue  # над этой точкой глаза бровь
                    d = (hit + far - hit).normalized()
                    start = hit + d * 0.002
                    if bare.ray_cast(start, d, 60)[0] is None:
                        was += 1
                        now += skin.ray_cast(start, d, 60)[0] is None
        seen[name] = (was, now)
    print("LID_EYE", uid, "точек глаза видно без века → с закрытым:", seen)
    return sum(n for _, n in seen.values())


def material(path):
    m = bpy.data.materials.new(os.path.basename(path))
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def shots(out, face, spec, body, lids, rows, mat, eye, turn=0):
    """Кадры open / mid / shut с 6 ракурсов VIEWS вокруг точки eye; turn — поворот ракурсов, градусы (голова смотрит не
    вперёд)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 12, False
    sc.render.resolution_x, sc.render.resolution_y = 460, 460
    sc.view_settings.view_transform = "Standard"
    if not sc.camera:
        sc.world = bpy.data.worlds.new("W")
        sc.world.use_nodes = True
        bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (0.75, 0.82, 0.95, 1), 0.75
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        sun.data.energy, sun.rotation_euler = 2.4, (math.radians(48), 0, math.radians(-28))
        sc.collection.objects.link(sun)
        sc.camera = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        sc.camera.data.lens = 85
        sc.collection.objects.link(sc.camera)
    for o in body + lids:
        o.data.materials.clear()
        o.data.materials.append(mat)
    home = [o.location.copy() for o in lids]
    for state, u in (("open", None), ("mid", 0.5), ("shut", 0.0)):
        for o, h, r in zip(lids, home, rows):
            x, y, z = r["slide"]
            o.location = h + Vector((x, -z, y)) * (u or 0)
            o.hide_render = u is None
        for name, (yaw, pitch) in VIEWS.items():
            if state == "mid" and name not in ("front", "q34"):
                continue
            d = direction(yaw + turn, pitch)
            sc.camera.location = eye + d * 7
            sc.camera.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            sc.render.filepath = os.path.join(out, f"{face}_{name}_{state}.png")
            bpy.ops.render.render(write_still=True)
    for o, h in zip(lids, home):
        o.location = h


def species(uid, out, dest):
    """Веки обоих лиц вида uid: проверки, кадры (out), <uid>_Lids.json в dest. Возвращает объекты век."""
    spec = SPECS[uid]
    made, data = [], {"id": uid, "made_by": "scripts/blender/d107/lids.py", "limit_tris_per_face": LIMIT, "faces": {}}
    for mood, f in spec["faces"].items():
        full = uid + mood
        k = json.load(open(os.path.join(MODELS, f"{full}.meta.json"), encoding="utf-8"))["scale"]
        parts = json.load(open(os.path.join(MODELS, f"{full}.rig.json"), encoding="utf-8"))["parts"]
        body = load(full)
        tex = pixels(os.path.join(TEX, f"{full}_color.png"))
        n = tex.shape[0]
        aim = opt(spec, f, "aim", (27, 340))
        lids, rows, ats, shoot = [], [], [], []
        for clock, (part, pair) in enumerate(groups(spec, f)):
            head = next(o for o in body if o.name.split(".")[0] == f"Art_{full}_{part}")
            pivot = parts[part]["pivot"]
            eyes = [fn(*aim, 0) * k for _, fn in pair]
            under, col = brow(head, tex, pair[0][1], f, k)
            skin = patch(head, tex, "".join(f"{round(min(1, v * LIFT) * 255):02X}" for v in col), eyes)
            at_lid = luma(tex[int(skin[0][1] * n), int(skin[0][0] * n)])
            print("LID_LUMA", full, part, "веко", round(at_lid), "бровь", round(luma(col)))
            if abs(at_lid - luma(col)) > LUMA:
                raise SystemExit(f"{full}/{part}: яркость века {at_lid:.0f}, брови {luma(col):.0f}")
            dark = patch(head, tex, opt(spec, f, "dark"), eyes)
            group = []
            for name, fn in pair:
                o, r = lid(f"Art_{full}_{name}", spec, f, fn, k, skin, under, dark)
                r["part"] = part
                if clock:
                    r["clock"] = clock  # своё расписание моргания (вторая голова двуглава)
                r["pivot"] = [round(a, 4) for a in pivot]
                r["center"] = [round(a - b, 4) for a, b in zip(r["center"], pivot)]  # от точки части, как в rig.json
                lids.append(o)
                rows.append(r)
                ats.append(fn)
                group.append((o, r))
                data["faces"].setdefault(full, {})[name] = r
            eye = sum(eyes, Vector()) / len(eyes) + Vector((0, 0.1, 0))
            shoot.append((part, group, eye))
        tris = sum(r["tris"] for r in rows)
        if tris > LIMIT:
            raise SystemExit(f"{full}: веки — {tris} тр., предел {LIMIT}")
        left = check(full, spec, f, k, body, lids, ats)
        print("LID_OK" if not left else "LID_GAP", full, "тр.", tris, "точек глаза видно", left)
        if out:
            turn = opt(spec, f, "turn", {})
            for part, group, eye in shoot:
                tag = (mood or "Kind") + (f"_{part}" if len(shoot) > 1 else "")
                gl, gr = [o for o, _ in group], [r for _, r in group]
                shots(out, f"{uid}_{tag}", spec, body, gl, gr, material(os.path.join(TEX, f"{full}_color.png")), eye,
                      turn.get(part, 0))
                if mood:
                    gold = tag.replace(mood, "Gold", 1)
                    shots(out, f"{uid}_{gold}", spec, body, gl, gr, material(os.path.join(GOLD, f"{full}_gold.png")),
                          eye, turn.get(part, 0))
        for o in body:
            bpy.data.objects.remove(o)
        for o in lids:
            o.data.materials.clear()
            o.hide_render = True  # следующему лицу не мешает
        made += lids
    with open(os.path.join(dest, f"{uid}_Lids.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    return made


def main():
    """-- <ID…> [--out папка кадров] [--batch имя] [--dry]: веки видов; --batch — один общий файл век на пачку
    (D114_Lids_<имя>.fbx), иначе <ID>_Lids.fbx на вид; --dry — FBX и JSON в папку кадров, а не в модели (пробный прогон)."""
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    batch = argv[argv.index("--batch") + 1] if "--batch" in argv else None
    skip = {out, batch}
    uids = [a for a in argv if not a.startswith("--") and a not in skip]
    dest = out if "--dry" in argv else MODELS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if out:
        os.makedirs(out, exist_ok=True)
    files = {}
    for uid in uids:
        made = species(uid, out, dest)
        files.setdefault(f"D114_Lids_{batch}" if batch else f"{uid}_Lids", []).extend(made)
    for name, made in files.items():
        mat = bpy.data.materials.new(name)
        bpy.ops.object.select_all(action="DESELECT")
        for o in made:
            o.data.materials.append(mat)
            o.hide_render = False
            o.select_set(True)
        bpy.context.view_layer.objects.active = made[0]
        bpy.ops.export_scene.fbx(filepath=os.path.join(dest, f"{name}.fbx"), use_selection=True, object_types={"MESH"},
                                 apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                                 mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
        print("LIDS", name, [o.name for o in made])


if __name__ == "__main__":
    main()
