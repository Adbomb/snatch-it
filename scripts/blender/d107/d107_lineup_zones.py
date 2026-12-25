"""Общий лист монстров D107 зон 1–4: 15 видов, обычные лица, один свет, одна камера, один рост (2026-12-20).

Рендер из запечённых FBX и карт; вид без FBX строится из своего модуля (черновик: цвета без колец и теней).
    blender --background --factory-startup --python d107_lineup_zones.py -- <папка вывода> [ID …]
    python d107_lineup_zones.py <папка вывода>   — листы zones15.png и zones15_sil.png (силуэты)
Любой запечённый вид — в одном ряду с другими (сначала кадры первой командой с этими ID, их порядок не важен):
    python d107_lineup_zones.py <папка вывода> --row <файл.png> "<заголовок>" "<строка под ним>" <ID>=<подпись> …
Зависимости: art_style (студия), модули видов z4_*_boss, assets/models|textures/monsters/d107.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
HEIGHT, TURN = 5.0, -38  # рост (студы) и поворот к камере (градусы) — одни у всех
EYE_UP, DIST, LENS, RES = 18.0, 60.0, 138, (1500, 1000)
GLOW = 0.6
ROWS = [
    [("Z1CanopyJackalope", "Дискорог"), ("Z1BloomtailPeafowl", "Цветохвост"),
     ("Z1DaisywingDragonfly", "Ромашковая стрекоза"), ("Z1GlowringAmphisbaena", "Кольчатый двуглав"),
     ("Z1IslebackSaur", "Островоспин")],
    [("Z1Glowpuff", "Светошар"), ("Z2SolarScarab", "Солнечный скарабей"), ("Z2CactusHippo", "Кактусовый бегемот"),
     ("Z2CactusCockatrice", "Кактусовый кокатрикс"), ("Z3BlossomKirin", "Цветущий кирин")],
    [("Z3PagodaCeratops", "Пагодный цератопс"), ("Z3BonsaiCrab", "Бонсай-краб"), ("Z4MushroomToad", "Грибная жаба"),
     ("Z4StumpChomper", "Пень-пожиратель"), ("Z4SporeWolf", "Волк-споровик")],
]
DRAFT = {"Z4StumpChomper": "z4_stump_boss", "Z4SporeWolf": "z4_wolf_boss", "Z12CrystalLion": "z12_lion_boss", "Z8IcespineBear": "z8_bear_boss"}
MODELS = os.path.join(ROOT, "assets", "models", "monsters", "d107")
TEX = os.path.join(ROOT, "assets", "textures", "monsters", "d107")


def baked(uid):
    import bpy

    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, uid + ".fbx"), axis_forward="-Z", axis_up="Y")
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    mat = bpy.data.materials.new(uid)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def img(k, data=True):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(TEX, f"{uid}_{k}.png"))
        n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        return n.outputs["Color"]

    color = img("color", False)
    nt.links.new(color, bsdf.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(img("normal"), nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(img("rough"), bsdf.inputs["Roughness"])
    if os.path.exists(os.path.join(TEX, f"{uid}_emis.png")):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = GLOW
        nt.links.new(img("emis"), mul.inputs[0])
        nt.links.new(color, bsdf.inputs["Emission Color"])
        nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    for o in obs:
        o.data.materials.clear()
        o.data.materials.append(mat)
    return obs


def draft(slug):
    import importlib

    import bpy

    os.environ["D107_MOOD"] = "kind"
    mod = importlib.import_module(slug)
    a = mod.build()
    obj = a.build(bpy.context.scene.collection)
    mod.cull(obj, a)
    for i, key in enumerate(a.colors):
        if key in mod.GLOW:
            bsdf = next(n for n in a.materials[i].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Emission Strength"].default_value = getattr(mod, "EMIT", {}).get(key, GLOW)
    return [obj]


def render(out, only):
    import bpy
    from mathutils import Matrix, Vector

    sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "pilot")]
    import art_style as S

    os.makedirs(out, exist_ok=True)
    for uid in only or [uid for row in ROWS for uid, _ in row]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obs = baked(uid) if os.path.exists(os.path.join(MODELS, uid + ".fbx")) else draft(DRAFT[uid])
        bpy.context.view_layer.update()
        pts = []
        for o in obs:
            o.data.transform(o.matrix_world)
            o.parent = None
            o.matrix_world = Matrix()
            pts += [v.co.copy() for v in o.data.vertices]
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
        mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        m = (Matrix.Rotation(math.radians(TURN), 4, "Z") @ Matrix.Scale(HEIGHT / (hi.z - lo.z), 4)
             @ Matrix.Translation(-mid))
        xs = [(m @ p).x for p in pts]
        prev = S.Preview(bpy.context.scene.collection)
        prev.scene.view_settings.exposure = -0.58
        for o in obs:
            o.matrix_world = Matrix.Translation((-(min(xs) + max(xs)) / 2, 0, 0)) @ m
        prev.shot(os.path.join(out, f"{uid}_body.png"), (0, -DIST, 2.5 + EYE_UP), (0, 0, 2.4), LENS, RES)
        black = bpy.data.materials.new("Sil")  # силуэт: чёрный на белом
        black.use_nodes = True
        nt = black.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0, 0, 0, 1)
        nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        for o in obs:
            for i in range(len(o.data.materials)):
                o.data.materials[i] = black
        bpy.data.objects["Floor"].hide_render = True
        bg = next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (1, 1, 1, 1), 1.0
        prev.shot(os.path.join(out, f"{uid}_sil.png"), (0, -DIST, 2.5 + EYE_UP), (0, 0, 2.4), LENS, RES)
        with open(os.path.join(out, uid + ".json"), "w", encoding="utf-8") as f:
            json.dump({"width34": round(max(xs) - min(xs), 2)}, f)
        print("D107_LINEUP", uid, round(max(xs) - min(xs), 2), flush=True)


def sheets(out):
    from PIL import Image, ImageDraw, ImageFont

    def font(sz, bold=True):
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", sz)

    width, gap, head, cap = 2560, 6, 100, 46
    px = RES[0] / (36 / LENS * DIST)  # точек рендера на студ
    w34 = {}
    for uid, _ in (it for row in ROWS for it in row):
        with open(os.path.join(out, uid + ".json"), encoding="utf-8") as f:
            w34[uid] = json.load(f)["width34"]
    need = [sum(w34[u] for u, _ in row) for row in ROWS]
    free = (width - 6 * gap)
    zoom = free / ((max(need) + 10 * 0.5) * px)
    top, bottom = int(RES[1] * 0.1), int(RES[1] * 0.92)
    ch = round((bottom - top) * zoom)
    for kind, name in (("body", "zones15"), ("sil", "zones15_sil")):
        bg = (20, 22, 30)
        sheet = Image.new("RGB", (width, head + 3 * (ch + cap + gap)), bg)
        d = ImageDraw.Draw(sheet)
        d.text((16, 12), "Зоны 1–4: 15 видов, обычные лица", font=font(38), fill=(240, 240, 245))
        d.text((16, 60), "Один свет, одна камера, один рост. Пень и волк ещё не запечены — без колец и теней",
               font=font(24, False), fill=(165, 170, 185))
        for r, row in enumerate(ROWS):
            side = (free / (px * zoom) - need[r]) / 10
            x, y = gap, head + r * (ch + cap + gap)
            for uid, title in row:
                w = round((w34[uid] + 2 * side) * px)
                im = Image.open(os.path.join(out, f"{uid}_{kind}.png")).convert("RGB")
                x0 = (im.width - w) // 2
                im = im.crop((x0, top, x0 + w, bottom)).resize((round(w * zoom), ch), Image.LANCZOS)
                sheet.paste(im, (round(x), y))
                new = uid in DRAFT
                d.text((x + im.width / 2, y + ch + cap / 2), f"зона {uid[1]} · {title}" + (" — новый" if new else ""),
                       font=font(24), fill=(255, 205, 90) if new else (240, 240, 245), anchor="mm")
                x += im.width + gap
        sheet.save(os.path.join(out, name + ".png"))


def one_row(out, file, title, note, items):
    """Один ряд видов в полном размере рендера: общий масштаб, ширина места — по ширине зверя, пол у всех на одной строке."""
    from PIL import Image, ImageDraw, ImageFont

    def font(sz, bold=True):
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", sz)

    px, side, gap, head, cap = RES[0] / (36 / LENS * DIST), 0.45, 6, 100, 56
    boxes = [Image.open(os.path.join(out, f"{uid}_sil.png")).convert("L").point(lambda v: 255 * (v < 128)).getbbox() for uid, _ in items]
    top, bottom = max(0, min(b[1] for b in boxes) - 60), min(RES[1], max(b[3] for b in boxes) + 60)
    cells = []
    for uid, name in items:
        with open(os.path.join(out, uid + ".json"), encoding="utf-8") as f:
            w = round((json.load(f)["width34"] + 2 * side) * px)
        im = Image.open(os.path.join(out, f"{uid}_body.png")).convert("RGB")
        x0 = (im.width - w) // 2
        cells.append((im.crop((x0, top, x0 + w, bottom)), name))
    full = sum(c.width for c, _ in cells) + gap * (len(cells) + 1)
    zoom = min(1.0, 2560 / full)
    cells = [(c.resize((round(c.width * zoom), round(c.height * zoom)), Image.LANCZOS), n) for c, n in cells]
    h = cells[0][0].height
    sheet = Image.new("RGB", (sum(c.width for c, _ in cells) + gap * (len(cells) + 1), head + h + cap), (20, 22, 30))
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), title, font=font(38), fill=(240, 240, 245))
    d.text((16, 60), note, font=font(24, False), fill=(165, 170, 185))
    x = gap
    for c, name in cells:
        sheet.paste(c, (x, head))
        d.text((x + c.width / 2, head + h + cap / 2), name, font=font(26), fill=(240, 240, 245), anchor="mm")
        x += c.width + gap
    sheet.save(file)
    print("D107_ROW", file, sheet.size)


if __name__ == "__main__":
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        render(args[0], list(dict.fromkeys(args[1:])))
    elif "--row" in sys.argv:
        i = sys.argv.index("--row")
        one_row(sys.argv[1], *sys.argv[i + 1:i + 4], [a.split("=", 1) for a in sys.argv[i + 4:]])
    else:
        sheets(sys.argv[1])
