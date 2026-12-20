"""D107 · Кольчатый двуглав: готовое (запечённое) тело → 4 части по длине для змеиной волны (слово владельца 2026-12-20).

Что делает: берёт <ID>.fbx обычного или сурового лица, режет Art_<ID>_Body по длине цепи тела (z1_amphisbaena_boss.CH)
на Body, Coil1, Coil2, Coil3 — целыми звеньями (камень, щитки, хребет, метки, мох), поэтому развёртка и карты те же,
перепекать не нужно. На срезах — плоские тёмные заглушки: цвет берут с готовой карты (пятнышко развёртки камня).
Треугольники заглушек окупаются: убираются грани тела, утопленные в соседних звеньях. Точки вращения Body, шей и голов
не меняются; вторая шея висит на Coil3. Выход: <ID>.fbx (все части), <ID>_body.fbx (только новые части — для
загрузки), rig / colors / meta.json. Повторный запуск на уже разрезанном — отказ.
Зависит от: Blender, z1_amphisbaena_boss.py, pilot/turnaround_export.py (export_fbx). Зовёт d107_boss_export.py (bake).
Запуск: blender --background --factory-startup --python scripts/blender/d107/d107_amphis_split.py -- <kind|stern>
"""

import json
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(os.path.dirname(HERE), "pilot"), os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
mood = sys.argv[sys.argv.index("--") + 1]
sys.argv = ["blender"]
import turnaround_export as TE  # noqa: E402
import z1_amphisbaena_boss as MOD  # noqa: E402

MODELS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "assets", "models", "monsters", "d107")
UID = MOD.META["id"] + ("Stern" if mood == "stern" else "")
NAMES = ("Body", "Coil1", "Coil2", "Coil3")
CUTS = (13.6, 16.0, 19.0)  # узлы цепи PATH; срез встаёт на ближайшую границу звеньев
BUDGET = 6500
CAP = ((0.60, 0.02), (0.97, 0.22), (0.97, 0.78), (0.58, 0.97))  # заглушка: (доля полуширины, от брюха к хребту)
SINK = 0.6  # заглушка утоплена от среза, пиксели листа


def rbx(v):
    return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]


def path(end):
    return os.path.join(MODELS, UID + end)


def load(end):
    with open(path(end), encoding="utf-8") as f:
        return json.load(f)


def main():
    CH = MOD.CH
    n = round(CH.len / 50)
    st = CH.len / n
    cuts = [round(CH.node(u) / st) * st for u in CUTS]
    rig, meta, colors = load(".rig.json"), load(".meta.json"), load(".colors.json")
    if "Coil1" in rig["parts"]:
        raise SystemExit(f"{UID}: уже разрезан")
    k = meta["scale"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path(".fbx"), axis_forward="-Z", axis_up="Y")
    obs = {o.name[len(f"Art_{UID}_"):]: o for o in bpy.data.objects if o.type == "MESH"}
    bpy.context.view_layer.update()
    body = obs.pop("Body")
    mat = body.data.materials[0]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.transform(body.matrix_world)  # стады, оси Blender
    bm.faces.ensure_lookup_table()
    uv = bm.loops.layers.uv.active
    g0, g1 = CH.node(MOD.N_NECK), CH.node(MOD.N_BACK)
    rows = [(s, MOD.V(*c) * k) for s, c, *_ in CH.rows if g0 - 60 <= s <= g1 + 60]

    def s_of(p):
        return min(rows, key=lambda r: (r[1] - p).length_squared)[0]

    # звено целиком: связные куски граней (по положению вершин — FBX делит вершины на рёбрах)
    root = {}

    def find(a):
        while root.setdefault(a, a) != a:
            root[a] = root[root[a]]
            a = root[a]
        return a

    key = lambda v: tuple(round(c, 4) for c in v.co)  # noqa: E731
    for f in bm.faces:
        ks = [key(v) for v in f.verts]
        for b in ks[1:]:
            root[find(b)] = find(ks[0])
    groups = {}
    for f in bm.faces:
        groups.setdefault(find(key(f.verts[0])), []).append(f)
    part = {}
    for fs in groups.values():
        area = sum(f.calc_area() for f in fs)
        mid = sum((f.calc_center_median() * f.calc_area() for f in fs), Vector()) / max(area, 1e-9)
        s = s_of(mid)
        i = sum(s > c for c in cuts)
        for f in fs:
            part[f] = i

    # грани, целиком утопленные в теле (не видны ни при каком повороте): до глубины 0.02 под другими звеньями
    tree = BVHTree.FromBMesh(bm)
    far = lambda p, d: tree.ray_cast(p, d)  # noqa: E731

    def buried(f):
        c = f.calc_center_median()
        s = s_of(c)
        if min(abs(s - q) for q in cuts) < st * 1.2:
            return False  # у срезов — не трогать
        pts = [c] + [c.lerp(v.co, 0.85) for v in f.verts]
        for p in pts:
            q = p + f.normal * 0.004
            for d in (f.normal, (f.normal + Vector((0.4, 0.1, 0.3))).normalized(), (f.normal + Vector((-0.3, 0.4, -0.2))).normalized(),
                      (f.normal + Vector((0.1, -0.45, 0.25))).normalized(), (f.normal + Vector((0.2, 0.2, -0.45))).normalized()):
                hit = far(q, d)
                if hit[0] is None or hit[1].dot(d) < 0 or hit[3] > 0.12:  # снаружи: луч ушёл или встретил чужую лицевую грань
                    return False
        return True

    need = len(NAMES) - 1
    caps = need * 2 * (len(CAP) * 2 - 2)
    total = meta["tris"]
    want = max(0, total + caps - BUDGET)
    gone = sorted((f for f in bm.faces if buried(f)), key=lambda f: f.calc_area())
    if len(gone) < want:
        raise SystemExit(f"{UID}: нужно убрать {want} тр., утопленных нашлось {len(gone)}")
    drop = set(gone[:want])

    # пятно камня для заглушек: самая большая боковая грань тела (u — постоянный цвет карты)
    stone = max((f for f in bm.faces if f not in drop), key=lambda f: f.calc_area() * (abs(f.normal.z) < 0.5))
    uvs = [lp[uv].uv.copy() for lp in stone.loops]
    cen = sum(uvs, Vector((0, 0))) / len(uvs)
    spot = [cen.lerp(q, 0.12) for q in uvs]

    made, info = {}, {}
    for i, name in enumerate(NAMES):
        out = bmesh.new()
        luv = out.loops.layers.uv.new("UVMap")
        seen = {}

        def vert(co):
            q = tuple(round(c, 5) for c in co)
            if q not in seen:
                seen[q] = out.verts.new(co)
            return seen[q]

        for f in bm.faces:
            if part[f] != i or f in drop:
                continue
            try:
                g = out.faces.new([vert(v.co) for v in f.verts])
            except ValueError:
                continue
            g.smooth = f.smooth
            for a, b in zip(g.loops, f.loops):
                a[luv].uv = b[uv].uv
        for c, sign in ((cuts[i - 1] if i else None, -1), (cuts[i] if i < need else None, 1)):
            if c is None:
                continue
            s = c - sign * SINK
            ring = [MOD.CH.p(s, u, t) * k for u, t in CAP] + [MOD.CH.p(s, -u, t) * k for u, t in reversed(CAP)]
            ax = CH.at(c)[1]
            face = Vector((MOD.V(*(Vector(CH.at(c + 5)[0]))) - MOD.V(*(Vector(CH.at(c - 5)[0]))))).normalized() * sign
            vs = [out.verts.new(p) for p in ring]
            for j in range(1, len(vs) - 1):
                tri = [vs[0], vs[j], vs[j + 1]]
                nrm = (tri[1].co - tri[0].co).cross(tri[2].co - tri[0].co)
                if nrm.dot(face) < 0:
                    tri.reverse()
                g = out.faces.new(tri)
                for lp, q in zip(g.loops, spot):
                    lp[luv].uv = q
            del ax
        piv = Vector((rig["parts"]["Body"]["pivot"][0], -rig["parts"]["Body"]["pivot"][2], rig["parts"]["Body"]["pivot"][1])) if i == 0 else MOD.V(*CH.at(cuts[i - 1])[0]) * k
        lo = [min(v.co[j] for v in out.verts) for j in range(3)]
        hi = [max(v.co[j] for v in out.verts) for j in range(3)]
        for v in out.verts:
            v.co -= piv
        me = bpy.data.meshes.new(f"Art_{UID}_{name}" + ("_new" if i == 0 else ""))
        out.to_mesh(me)
        tris = len(out.faces)
        out.free()
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        o.location = piv
        me.materials.append(mat)
        made[name] = o
        mid = Vector([(a + b) / 2 for a, b in zip(lo, hi)]) - piv
        size = Vector([b - a for a, b in zip(lo, hi)])
        info[name] = {"pivot": rbx(piv), "center": rbx(mid), "size": [round(size.x, 4), round(size.z, 4), round(size.y, 4)], "tris": tris}
    bpy.data.objects.remove(body)
    made["Body"].name = made["Body"].data.name = f"Art_{UID}_Body"

    old = rig["parts"]
    new = {"Root": old["Root"]}
    for i, name in enumerate(NAMES):
        p = dict(old["Body"]) if i == 0 else {"parent": NAMES[i - 1], "role": "coil", "pivot_from": old["Body"]["pivot_from"], "limit": "tail",
                                              "limit_deg": old["Body"]["limit_deg"] and rig["limits_deg"]["tail"], "mesh": f"Art_{UID}_{name}"}
        p.update({q: info[name][q] for q in ("pivot", "center", "size")})
        new[name] = p
    for name in ("Neck", "Neck2", "Head", "Head2"):
        new[name] = dict(old[name])
    new["Neck2"]["parent"] = "Coil3"
    rig["parts"], rig["order"] = new, list(new)
    by = rig["tris"]["by_part"]
    by.update({name: info[name]["tris"] for name in NAMES})
    rig["tris"] = {"total": sum(by.values()), "by_part": {q: by[q] for q in new if q in by}}
    rig["split_by"] = meta["split_by"] = "scripts/blender/d107/d107_amphis_split.py"
    meta["tris"], meta["parts"] = rig["tris"]["total"], list(new)[1:]
    colors.update({name: colors["Body"] for name in NAMES[1:]})
    if meta["tris"] > BUDGET:
        raise SystemExit(f"{UID}: {meta['tris']} тр. больше бюджета")
    obs.update(made)
    TE.export_fbx([obs[q] for q in meta["parts"]], path(".fbx"))
    TE.export_fbx([obs[q] for q in NAMES], path("_body.fbx"))
    for end, data in ((".rig.json", rig), (".meta.json", meta), (".colors.json", dict(sorted(colors.items())))):
        with open(path(end), "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    print("D107_SPLIT_OK", UID, "тр.", total, "→", meta["tris"], "убрано утопленных", len(drop), "из", len(gone), {q: info[q]["tris"] for q in NAMES},
          "срезы", [round(c) for c in cuts], "шаг", round(st, 1))


main()
