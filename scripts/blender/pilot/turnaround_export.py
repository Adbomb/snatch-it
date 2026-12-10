"""D99 в игре (владелец 2026-12-10): существо разворота → один меш в бюджете редкости + карты PBR → FBX.

Что делает: строит существо из turnaround_blockout.py (цвет листа, D39, глаза, морды), при перерасходе упрощает до
бюджета, развёртывает и запекает (Cycles, сам на себя) карты для SurfaceAppearance:
- color — цвет листа, кольца и блоки D39 (блоки оттенков контрастнее: BLOCK_CONTRAST) + светотень методом Сфинкса
  (полировка, круг 3, владелец 2026-12-10): тёмные узкие швы между блоками и деталями (−55 %, ближняя окклюзия
  SEAM_DIST), углубления −35 % (окклюзия AO_DIST), грани вверх +25 %, вниз −35 %, градиент сверху вниз, светлая
  кромка на рёбрах (у золота — ярче, блик);
- normal — кольца D39 (рельеф материала) и скруглённые рёбра (Bevel), касательные, как у боссов;
- roughness / metalness — по ключам деталей: кристаллы, самоцветы, глаза — глянец 0.25; золото — нарисованное,
  без металла (владелец: металл тускнит), с бликом 0.3; тело — матовое 0.65;
- emissive — маска свечения (глаза, пасть, кристаллы, пламя: ключи со свечением в палитре) для EmissiveMaskContent.
Без частей, скелета и клипов — модель для показа в Studio Play.

Выход: assets/models/monsters/d99/<ID>.fbx, <ID>.meta.json; assets/textures/monsters/d99/<ID>_{color,normal,rough,
metal,emis}.png.
Зависит от: Blender 5.x (Cycles), numpy, turnaround_blockout.py, ../art_style.py.
Запуск (одно существо за раз — запекание тяжёлое):
  blender --background --factory-startup --python turnaround_export.py -- <репо> <имя>
"""

import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import art_style as S  # noqa: E402
import turnaround_blockout as TB  # noqa: E402

IDS = {"dragon_fire": "D99tFireDragon", "dragon_shadow": "D99tShadowDragon", "griffin": "D99tGriffin",
       "turtle": "D99tCrystalTurtle", "golem": "D99tForestGolem", "wolf": "D99tIceWolf"}
# треугольники по редкости (CREATURE_QUALITY, владелец 2026-12-10): Legendary 8 000, Epic 6 500, Rare 5 000
BUDGETS = {"dragon_fire": 8000, "dragon_shadow": 8000, "griffin": 6500, "turtle": 6500, "golem": 6500,
           "wolf": 5000}
TEX = S.TEX  # 1024
SS = 2  # запас запекания цвета, кромки и нормалей
BLOCK_CONTRAST = 0.34  # блоки оттенков на крупных поверхностях (на листах было 0.16; круг 1 — 0.26, мало)
AO_DIST, AO_DARK, AO_GAIN = 1.6, 0.35, 1.8  # дальность окклюзии (стад), затемнение углублений, усиление неглубоких
SEAM_DIST, SEAM_DARK, SEAM_GAIN = 0.3, 0.55, 3.0  # швы: ближняя окклюзия (стад), затемнение, резкость
GRAD_DARK = 0.15  # низ темнее верха
EDGE_LIGHT, EDGE_R, EDGE_GAIN = 0.18, 0.07, 10.0  # светлая кромка, её ширина (радиус Bevel), резкость
GOLD_EDGE, GOLD_LIFT = 0.25, 0.06  # золото: блик на кромке и чуть светлее
TOP_LIGHT, BOTTOM_DARK = 0.25, 0.35  # грани вверх светлее, вниз темнее (владелец: +25 % / −35 %)
NORMAL_R = 0.045  # скругление рёбер в карте нормалей
GLOSS = {"crystal", "crystalL", "gem", "ice", "iceL", "iceD", "eye", "eyeC", "iris", "pupil", "white", "shine",
         "tooth", "flame", "flameC", "mouth"}
ROUGH = {"gloss": 0.25, "gold": 0.3, "body": 0.65}
METALNESS = 0.0  # золото без металла (круг 3); карта остаётся для единого набора
GLOW_MIN = 0.6  # ключ светится в игре, если свечение в палитре не меньше


def is_gold(hexc):
    """Золото по цвету палитры: жёлто-оранжевый тон, насыщенный и светлый."""
    import colorsys

    r, g, b = (int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, sat, v = colorsys.rgb_to_hsv(r, g, b)
    return 0.09 <= h <= 0.16 and sat >= 0.45 and v >= 0.7


def key_of(mat, name):
    return mat.name[len(name) + 1:].split("~")[0]


def triangulate(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return len(ob.data.polygons)


def fit_budget(ob, budget):
    """Упрощение до бюджета: сначала слияние плоских стыков (1°), затем COLLAPSE ровно на нехватку."""
    tris = triangulate(ob)
    if tris <= budget:
        return tris, "без упрощения"
    mod = ob.modifiers.new("Plane", "DECIMATE")
    mod.decimate_type, mod.angle_limit = "DISSOLVE", math.radians(1.0)
    S._select_only(ob)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    tris = triangulate(ob)
    how = "слияние плоскостей 1°"
    if tris > budget:
        ratio = (budget * 0.985) / tris
        mod = ob.modifiers.new("Fit", "DECIMATE")
        mod.ratio, mod.use_collapse_triangulate = ratio, True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        tris = triangulate(ob)
        how += f" + COLLAPSE {ratio:.3f}"
    return tris, how


def unwrap(ob):
    S._select_only(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    S._align_islands(ob)
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="FRACTION", margin=0.004,
                            shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


class Passes:
    """Узлы проходов в каждом материале: эмиссия берётся то из цвета, то из высоты, кромки, чисел карт."""

    def __init__(self, ob, name, zmin, zmax):
        self.items = []
        pal = TB.PALETTES[name]
        for m in ob.data.materials:
            nt = m.node_tree
            bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            key = key_of(m, name)
            glow = pal[key][2]
            link = next((lk for lk in nt.links if lk.to_socket == bsdf.inputs["Emission Color"]), None)
            src = link.from_socket if link else None
            col = tuple(bsdf.inputs["Emission Color"].default_value)
            # высота: 0 внизу, 1 вверху (мировая z)
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = zmin, zmax
            nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
            # кромка: насколько скруглённая нормаль (Bevel) отходит от настоящей
            bev = nt.nodes.new("ShaderNodeBevel")
            bev.samples = 8
            bev.inputs["Radius"].default_value = EDGE_R
            dot = nt.nodes.new("ShaderNodeVectorMath")
            dot.operation = "DOT_PRODUCT"
            nt.links.new(bev.outputs["Normal"], dot.inputs[0])
            nt.links.new(geo.outputs["True Normal"], dot.inputs[1])
            edge = S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", 1.0, dot.outputs["Value"]), EDGE_GAIN)
            # «свет сверху»: z настоящей нормали → 0 (вниз) … 1 (вверх)
            nsep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(geo.outputs["True Normal"], nsep.inputs["Vector"])
            upn = S._math(nt, "ADD", S._math(nt, "MULTIPLY", nsep.outputs["Z"], 0.5), 0.5)
            # нормали: скруглённые рёбра под рельефом колец
            bev_n = nt.nodes.new("ShaderNodeBevel")
            bev_n.samples = 8
            bev_n.inputs["Radius"].default_value = NORMAL_R
            bump = next((n for n in nt.nodes if n.type == "BUMP"), None)
            if bump is not None:
                nt.links.new(bev_n.outputs["Normal"], bump.inputs["Normal"])
            else:
                nt.links.new(bev_n.outputs["Normal"], bsdf.inputs["Normal"])
            gold = is_gold(pal[key][0]) and key not in GLOSS
            kind = "gloss" if key in GLOSS else "gold" if gold else "body"
            self.items.append({"mat": m, "nt": nt, "bsdf": bsdf, "src": src, "col": col, "height": mr.outputs[0],
                               "edge": edge, "up": upn, "rough": ROUGH[kind], "metal": METALNESS if gold else 0.0,
                               "gold": 1.0 if gold else 0.0, "emis": min(glow / 2.0, 1.0) if glow >= GLOW_MIN else 0.0})

    def use(self, what):
        for it in self.items:
            nt, sock = it["nt"], it["bsdf"].inputs["Emission Color"]
            for lk in [lk for lk in nt.links if lk.to_socket == sock]:
                nt.links.remove(lk)
            it["bsdf"].inputs["Emission Strength"].default_value = 1.0
            if what == "color":
                if it["src"] is not None:
                    nt.links.new(it["src"], sock)
                sock.default_value = it["col"]
            elif what in ("height", "edge", "up"):
                nt.links.new(it[what], sock)
            else:
                v = it[what]
                sock.default_value = (v, v, v, 1.0)


def bake_all(ob, passes):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.world = scene.world or bpy.data.worlds.new("Bake")
    scene.world.light_settings.distance = AO_DIST
    targets = []
    for it in passes.items:
        t = it["nt"].nodes.get("BakeTarget") or it["nt"].nodes.new("ShaderNodeTexImage")
        t.name = "BakeTarget"
        targets.append((it["nt"], t))

    def run(kind, emit=None):
        k = SS if kind in ("color", "edge", "normal", "seam") else 1
        size = TEX * k
        scene.render.bake.margin = 8 * k
        img = bpy.data.images.new(f"{ob.name}_{kind}", size, size, alpha=False, float_buffer=True)
        for nt, t in targets:
            t.image = img
            nt.nodes.active = t
        if emit:
            passes.use(emit)
        scene.cycles.samples = {"ao": 96, "seam": 48, "edge": 16, "normal": 8}.get(kind, 4)
        S._select_only(ob)
        if kind == "normal":
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
        elif kind in ("ao", "seam"):
            scene.world.light_settings.distance = SEAM_DIST if kind == "seam" else AO_DIST
            bpy.ops.object.bake(type="AO")
        else:
            bpy.ops.object.bake(type="EMIT")
        arr = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(arr)
        bpy.data.images.remove(img)
        return S._downsample(arr.reshape(size, size, 4)[::-1, :, :3].copy(), k, unit=kind == "normal")

    out = {"color": run("color", "color"), "height": run("height", "height"), "edge": run("edge", "edge"),
           "up": run("up", "up"), "rough": run("rough", "rough"), "metal": run("metal", "metal"), "emis": run("emis", "emis"),
           "gold": run("gold", "gold")}
    passes.use("color")
    out["ao"] = run("ao")
    out["seam"] = run("seam")
    out["normal"] = run("normal")
    return out


def compose(m):
    """Цвет листа (sRGB) × швы × углубления × градиент × кромка × свет сверху — проценты владельца (метод Сфинкса)."""
    base = S.to_srgb(m["color"])
    ao = 1 - np.clip((1 - np.clip(m["ao"][..., :1], 0, 1)) * AO_GAIN, 0, 1)
    seam = np.clip((1 - np.clip(m["seam"][..., :1], 0, 1)) * SEAM_GAIN, 0, 1)
    h = np.clip(m["height"][..., :1], 0, 1)
    edge = np.clip(m["edge"][..., :1], 0, 1)
    gold = np.clip(m["gold"][..., :1], 0, 1)
    up = np.clip(m["up"][..., :1], 0, 1) * 2 - 1  # −1 вниз … 1 вверх
    light = 1 + np.where(up > 0, TOP_LIGHT * up, BOTTOM_DARK * up)
    shade = ((1 - AO_DARK * (1 - ao)) * (1 - SEAM_DARK * seam) * (1 - GRAD_DARK * (1 - h))
             * (1 + (EDGE_LIGHT + GOLD_EDGE * gold) * edge) * (1 + GOLD_LIFT * gold) * light)
    return np.clip(base * np.maximum(shade, 0.18), 0, 1)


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
    TB.BLOCK_CONTRAST = BLOCK_CONTRAST
    ob, faces, keys = TB.build(name, "color")
    ob.name = ob.data.name = uid
    tris0 = triangulate(ob)
    budget = BUDGETS[name]
    tris, how = fit_budget(ob, budget)
    zs = [v.co.z for v in ob.data.vertices]
    unwrap(ob)
    maps = bake_all(ob, Passes(ob, name, min(zs), max(zs)))
    files = {"color": compose(maps), "normal": maps["normal"], "rough": maps["rough"], "metal": maps["metal"],
             "emis": maps["emis"]}
    paths = {}
    for k, arr in files.items():
        paths[k] = os.path.join(texdir, f"{uid}_{k}.png")
        S._save_png(paths[k], np.clip(arr, 0, 1))
    final = bpy.data.materials.new(uid)
    ob.data.materials.clear()
    ob.data.materials.append(final)
    lo = [min(v.co[i] for v in ob.data.vertices) for i in range(3)]
    hi = [max(v.co[i] for v in ob.data.vertices) for i in range(3)]
    S.export_fbx([ob], os.path.join(models, f"{uid}.fbx"))
    meta = {"id": uid, "creature": name, "made_by": "scripts/blender/pilot/turnaround_export.py",
            "tris": tris, "tris_before": tris0, "reduce": how, "budget": budget,
            "size_blender": [round(h_ - l_, 3) for l_, h_ in zip(lo, hi)], "min_blender": [round(c, 3) for c in lo],
            "glow": bool(np.max(maps["emis"]) > 0), "maps": sorted(paths),
            "axes": "Blender: морда −y, z вверх; FBX: axis_forward −Z, up Y (как существа боссов)"}
    with open(os.path.join(models, f"{uid}.meta.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("EXPORT_OK", uid, tris0, "->", tris, how)


if __name__ == "__main__":
    main()
