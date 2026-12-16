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
Второй цвет (полный перенос, владелец 2026-12-10): не обручами, а нарисованными широкими полосами и зонами, как у
Сфинкса, — поперёк спины, полоса по темени, брюхо, конец хвоста (PAINT; блоки оттенков D39 сохраняются). Пояс
черепахи — тёмные швы между сегментами (BELT).
Режим «preview» — один меш для показа в Studio Play; режим «parts» — полный перенос (D78): меш режется по частям
скелета (атрибут граней «part» из turnaround_blockout) на объекты Art_<ID>_<Часть> с началом в точке вращения, рост —
HEIGHT стадов; rig.json и colors.json в формате pilot_prod/build.py (их читают clips_rig.py и
creature_rigs_to_luau.py), набор d99.

Выход: assets/models/monsters/d99/<ID>.fbx, <ID>.meta.json (+ <ID>.rig.json, <ID>.colors.json в режиме parts);
assets/textures/monsters/d99/<ID>_{color,normal,rough,metal,emis}.png.
Зависит от: Blender 5.x (Cycles), numpy, turnaround_blockout.py, ../art_style.py, ../creature_kit.py (оси Roblox).
Запуск (одно существо за раз — запекание тяжёлое):
  blender --background --factory-startup --python turnaround_export.py -- <репо> <имя> [preview|parts]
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
from mathutils import Vector  # noqa: E402

TO_RBX = ((1, 0, 0), (0, 0, 1), (0, -1, 0))  # оси Blender → оси Roblox (как creature_kit.TO_RBX)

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
# Нарисованный второй цвет (ключ «band» палитры) на ключах keys, единицы разворота (морда −y, z вверх):
# back — поперечные полосы по спине: (z от, |x| до, y от, y до, шаг, ширина); head — полоса по темени: (y до, |x| до,
# z от); belly — брюхо: (y от, y до); tip — конец хвоста: y от. Цвет полосы × светлота исходного пикселя (блоки D39).
PAINT = {
    "dragon_fire": {"keys": ("body",), "back": (4.8, 3.0, -2.0, 4.2, 1.6, 0.6), "head": (-4.5, 0.45, 8.6),
                    "belly": (-3.5, 4.2), "tip": 11.6},
    "dragon_shadow": {"keys": ("body",), "back": (4.8, 3.0, -2.0, 4.2, 1.6, 0.6), "head": (-4.5, 0.45, 8.3),
                      "belly": (-3.5, 4.2), "tip": 11.6},
    "griffin": {"keys": ("body", "cream"), "back": (4.6, 2.3, 0.2, 4.2, 1.4, 0.55), "head": (-2.6, 0.4, 9.2),
                "belly": (0.0, 4.2), "tip": 7.4},
    "wolf": {"keys": ("fur",), "back": (5.0, 2.2, -1.6, 4.2, 1.5, 0.55), "head": (-3.3, 0.4, 6.75),
             "belly": (-3.0, 4.2), "tip": 7.9},
}
PAINT_MIN, PAINT_MAX = 0.55, 1.5  # пределы светлоты исходного пикселя под полосой
BELT = {"turtle": {"key": "rim", "cy": 0.2, "a": 4.85, "b": 5.55, "n": 16, "w": 0.06, "dark": 0.45}}
# рост в стадах (полный перенос): драконы 7, грифон и голем 6, черепаха и волк 5
HEIGHT = {"dragon_fire": 7.0, "dragon_shadow": 7.0, "griffin": 6.0, "golem": 6.0, "turtle": 5.0, "wolf": 5.0}
NAME_RU = {"dragon_fire": "Огненный дракон", "dragon_shadow": "Теневой дракон", "griffin": "Грифон",
           "turtle": "Кристальная черепаха", "golem": "Лесной голем", "wolf": "Ледяной волк"}
RARITY = {"dragon_fire": "Legendary", "dragon_shadow": "Legendary", "griffin": "Epic", "turtle": "Epic",
          "golem": "Epic", "wolf": "Rare"}
LIMITS = {"hip": (-50, 60), "knee": (0, 130), "ankle": (-40, 40), "spine": (-15, 15), "neck": (-30, 30),
          "tail": (-35, 35)}  # пределы суставов D78, как pilot_prod/build.py
CLIPS = {"required": ["idle", "run", "walk", "struggle"], "optional": ["pounce"], "run_cycle_s": 0.5}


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

    def __init__(self, ob, name, lo, hi):
        self.items = []
        zmin, zmax = lo[2], hi[2]
        pal = TB.PALETTES[name]
        paint = PAINT.get(name, {}).get("keys", ())
        belt = BELT.get(name, {}).get("key")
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
            # положение в рамке существа 0…1 по x, y, z — маски полос и швов считаются по нему после запекания
            comb = nt.nodes.new("ShaderNodeCombineXYZ")
            for i, ax in enumerate("XYZ"):
                m3 = nt.nodes.new("ShaderNodeMapRange")
                m3.inputs["From Min"].default_value, m3.inputs["From Max"].default_value = lo[i], hi[i]
                nt.links.new(sep.outputs[ax], m3.inputs["Value"])
                nt.links.new(m3.outputs[0], comb.inputs[ax])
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
                               "gold": 1.0 if gold else 0.0, "emis": min(glow / 2.0, 1.0) if glow >= GLOW_MIN else 0.0,
                               "pos": comb.outputs[0], "rim": 1.0 if key == belt else 0.0,
                               "keycol": lin_rgba(pal[key][0]) if key in paint else (0.0, 0.0, 0.0, 1.0)})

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
            elif what in ("height", "edge", "up", "pos"):
                nt.links.new(it[what], sock)
            elif isinstance(it[what], tuple):
                sock.default_value = it[what]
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
           "gold": run("gold", "gold"), "pos": run("pos", "pos"), "keycol": run("keycol", "keycol"),
           "rim": run("rim", "rim")}
    passes.use("color")
    out["ao"] = run("ao")
    out["seam"] = run("seam")
    out["normal"] = run("normal")
    return out


def hex_rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def lin_rgba(h):
    """Цвет палитры (sRGB) → линейный RGBA для эмиссии."""
    c = hex_rgb(h)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return (float(c[0]), float(c[1]), float(c[2]), 1.0)


def paint(m, name, base, lo, hi):
    """Второй цвет нарисованными полосами и зонами (PAINT) и швы пояса (BELT) — по положению пикселя на теле."""
    pos = lo + np.clip(m["pos"], 0, 1) * (hi - lo)
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    nz = np.clip(m["up"][..., 0], 0, 1) * 2 - 1
    cfg = PAINT.get(name)
    if cfg:
        key = S.to_srgb(np.clip(m["keycol"], 0, 1))
        target = key.sum(-1) > 0.02
        zb, xm, y0, y1, per, w = cfg["back"]
        back = (z > zb) & (np.abs(x) < xm) & (nz > -0.1) & (y > y0) & (y < y1) & (np.mod(y - y0, per) < w)
        yh, hw, zh = cfg["head"]
        head = (y < yh) & (np.abs(x) < hw) & (z > zh) & (nz > 0.35)
        by0, by1 = cfg["belly"]
        belly = (nz < -0.5) & (y > by0) & (y < by1)
        tip = y > cfg["tip"]
        mask = target & (back | head | belly | tip)
        band = hex_rgb(TB.PALETTES[name]["band"][0])[None, None, :]
        lum = base.mean(-1) / np.maximum(key.mean(-1), 1e-3)
        col = band * np.clip(lum, PAINT_MIN, PAINT_MAX)[..., None]
        base = np.where(mask[..., None], col, base)
    bc = BELT.get(name)
    if bc:
        t = np.arctan2((y - bc["cy"]) / bc["b"], x / bc["a"]) / (2 * math.pi) * bc["n"]
        seam = (np.abs(t - np.round(t)) < bc["w"]) & (m["rim"][..., 0] > 0.5)
        base = np.where(seam[..., None], base * bc["dark"], base)
    return base


def compose(m, name, lo, hi):
    """Цвет листа (sRGB) с нарисованным вторым цветом × швы × углубления × градиент × кромка × свет сверху —
    проценты владельца (метод Сфинкса)."""
    base = paint(m, name, S.to_srgb(m["color"]), lo, hi)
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


def rbx(v):
    return [round(sum(TO_RBX[r][c] * v[c] for c in range(3)), 4) for r in range(3)]


def export_fbx(objs, path):
    """Как pilot_prod/build.py: оси и масштаб существ боссов, только меши."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")


def split_parts(ob, rig, names, uid, k, name):
    """Меш → объекты Art_<ID>_<Часть> (начало — точка вращения), всё в k раз (рост HEIGHT); rig.json-части."""
    pal = TB.PALETTES[name]
    layer = ob.data.attributes["part"].data
    by_part = {}
    for poly in ob.data.polygons:
        by_part.setdefault(names[layer[poly.index].value], []).append(poly.index)
    objs, colors, out, warn = {}, {}, {}, []
    for n in names:
        if n not in by_part:
            warn.append(f"{n}: нет граней — часть пропущена")
            continue
        piv = Vector(rig[n]["pivot"]) * k
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        keep = set(by_part[n])
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        for v in bm.verts:
            v.co = v.co * k - piv
        me = bpy.data.meshes.new(f"Art_{uid}_{n}")
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(me.name, me)
        bpy.context.scene.collection.objects.link(o)
        o.location = piv
        objs[n] = o
        area = {}  # главный цвет части — ключ палитры с наибольшей видимой площадью (низ — пластрон, подошвы — нет)
        for poly in me.polygons:
            if poly.normal.z < -0.3:
                continue
            key = key_of(ob.data.materials[poly.material_index], name)
            area[key] = area.get(key, 0.0) + poly.area
        if not area:
            area = {key_of(ob.data.materials[me.polygons[0].material_index], name): 1.0}
        colors[n] = pal[max(area, key=area.get)][0]
        co = [rbx(o.location + v.co) for v in me.vertices]
        lo = [min(c[i] for c in co) for i in range(3)]
        hi = [max(c[i] for c in co) for i in range(3)]
        p = rbx(piv)
        r = rig[n]
        out[n] = {"parent": r["parent"], "pivot": p, "center": [round((lo[i] + hi[i]) / 2 - p[i], 4) for i in range(3)],
                  "size": [round(hi[i] - lo[i], 4) for i in range(3)], "role": r["role"],
                  "pivot_from": "turnaround_blockout", "limit": r["limit"],
                  "limit_deg": list(LIMITS[r["limit"]]) if r["limit"] else None, "mesh": o.name,
                  "tris": len(me.polygons)}
    for n, r in out.items():  # колено сгибается в одну сторону: вперёд (к морде, −y Blender = +z Roblox) или назад
        if r["limit"] == "knee":
            top = r["parent"]
            foot = next((c for c, q in out.items() if q["parent"] == n), None)
            if top in out and foot:
                hip, knee, ank = (Vector(out[q]["pivot"]) for q in (top, n, foot))
                d = ank - hip
                t = max(0.0, min(1.0, (knee - hip).dot(d) / max(d.length_squared, 1e-9)))
                r["bend"] = "forward" if knee.z > (hip + d * t).z else "back"
    return objs, colors, out, warn


def write_parts(ob, b, name, uid, models, maps_paths, tris):
    zs = [v.co.z for v in ob.data.vertices]
    k = HEIGHT[name] / (max(zs) - min(zs))
    names = b.parts
    rig = dict(b.rig)
    if rig["Body"]["pivot"] is None:
        raise RuntimeError(f"{name}: нет точки вращения Body (T.body_at)")
    objs, colors, parts, warn = split_parts(ob, rig, names, uid, k, name)
    # от Body и от частей, висящих прямо на Root (подставка горгульи Perch — не качается с телом)
    order, queue = [], ["Body"] + [c for c in names if c in parts and c != "Body" and parts[c]["parent"] == "Root"]
    while queue:
        n = queue.pop(0)
        if n in parts:
            order.append(n)
            queue += [c for c in names if c in parts and parts[c]["parent"] == n and c not in order]
    lost = [n for n in parts if n not in order]
    if lost:
        raise RuntimeError(f"{name}: части вне дерева скелета: {lost}")
    parts["Body"]["parent"] = "Root"
    out = {"id": uid, "name_ru": NAME_RU[name], "rarity": RARITY[name], "set": "d99",
           "module": "scripts/blender/pilot/turnaround_blockout.py", "made_by": "scripts/blender/pilot/turnaround_export.py",
           "axes": "Roblox: x, y вверх, z; лицо к +Z (игра поворачивает на 180°, как CreatureRigs); 1 = 1 стад",
           "root": "Root", "order": ["Root"] + order,
           "parts": {"Root": {"parent": None, "pivot": [0.0, 0.0, 0.0], "role": "root", "hidden": True, "mesh": None}},
           "limits_deg": {q: list(v) for q, v in LIMITS.items()}, "clips": CLIPS, "height": HEIGHT[name],
           "tris": {"total": tris, "by_part": {n: parts[n].pop("tris") for n in order}},
           "maps": {q: os.path.relpath(v, os.path.dirname(os.path.dirname(os.path.dirname(models)))).replace("\\", "/")
                    for q, v in maps_paths.items()}}
    for n in order:
        out["parts"][n] = parts[n]
    if b.eyes:  # точка глаз: середина глаз той части, где их больше
        cnt = {}
        for _, part in b.eyes:
            cnt[part] = cnt.get(part, 0) + 1
        ep = max(cnt, key=cnt.get)
        eye = sum((c for c, part in b.eyes if part == ep), Vector()) / cnt[ep] * k
        piv = Vector(rig[ep]["pivot"]) * k
        out["eye_cam"] = {"part": ep, "position": rbx(eye), "offset": rbx(eye - piv), "pitch_deg": -15.0,
                          "note": "Attachment EyeCam: смещение от точки вращения части в осях модели"}
    else:
        warn.append("нет глаз — EyeCam не записан")
    out["warnings"] = warn
    with open(os.path.join(models, f"{uid}.rig.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open(os.path.join(models, f"{uid}.colors.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({n: colors[n] for n in sorted(colors)}, f, ensure_ascii=False, indent=1)
    final = bpy.data.materials.new(uid)
    for o in objs.values():
        o.data.materials.clear()
        o.data.materials.append(final)
    export_fbx([objs[n] for n in order], os.path.join(models, f"{uid}.fbx"))
    return k, order, warn


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    repo, name = argv[0], argv[1]
    mode = argv[2] if len(argv) > 2 else "preview"
    uid = IDS[name]
    models = os.path.join(repo, "assets", "models", "monsters", "d99")
    texdir = os.path.join(repo, "assets", "textures", "monsters", "d99")
    os.makedirs(models, exist_ok=True)
    os.makedirs(texdir, exist_ok=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    TB.BLOCK_CONTRAST = BLOCK_CONTRAST
    ob, faces, keys, b = TB.build(name, "color", with_builder=True)
    ob.name = ob.data.name = uid
    tris0 = triangulate(ob)
    budget = BUDGETS[name]
    tris, how = fit_budget(ob, budget)
    lo = np.array([min(v.co[i] for v in ob.data.vertices) for i in range(3)], np.float32)
    hi = np.array([max(v.co[i] for v in ob.data.vertices) for i in range(3)], np.float32)
    unwrap(ob)
    maps = bake_all(ob, Passes(ob, name, lo, hi))
    files = {"color": compose(maps, name, lo, hi), "normal": maps["normal"], "rough": maps["rough"],
             "metal": maps["metal"], "emis": maps["emis"]}
    paths = {}
    for kk, arr in files.items():
        paths[kk] = os.path.join(texdir, f"{uid}_{kk}.png")
        S._save_png(paths[kk], np.clip(arr, 0, 1))
    meta = {"id": uid, "creature": name, "mode": mode, "made_by": "scripts/blender/pilot/turnaround_export.py",
            "tris": tris, "tris_before": tris0, "reduce": how, "budget": budget,
            "size_blender": [round(float(h_ - l_), 3) for l_, h_ in zip(lo, hi)],
            "min_blender": [round(float(c), 3) for c in lo],
            "glow": bool(np.max(maps["emis"]) > 0), "maps": sorted(paths),
            "axes": "Blender: морда −y, z вверх; FBX: axis_forward −Z, up Y (как существа боссов)"}
    if mode == "parts":
        k, order, warn = write_parts(ob, b, name, uid, models, paths, tris)
        meta.update({"scale": round(k, 5), "height": HEIGHT[name], "parts": order, "warnings": warn})
    else:
        final = bpy.data.materials.new(uid)
        ob.data.materials.clear()
        ob.data.materials.append(final)
        S.export_fbx([ob], os.path.join(models, f"{uid}.fbx"))
    with open(os.path.join(models, f"{uid}.meta.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("EXPORT_OK", uid, mode, tris0, "->", tris, how, meta.get("warnings"))


if __name__ == "__main__":
    main()
