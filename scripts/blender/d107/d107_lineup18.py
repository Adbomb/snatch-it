"""Общий ряд монстров D107 для решения дизайнера (2026-12-19): 18 видов, обычные лица, один свет, одна камера, один рост.

Рендер (каждый вид — фигура в три четверти и лицо крупно) из запечённых FBX и карт; листы собирает Pillow:
    blender --background --factory-startup --python d107_lineup18.py -- <папка вывода> [ID …]
    python d107_lineup18.py <папка вывода>
Заяц и павлин не запечены в проект: их FBX и карты берутся из D107_EXTRA (временная папка-двойник репозитория).
Зависимости: art_style (студия), модули видов (HEAD, META), assets/models|textures/monsters/d107.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
EXTRA = os.environ.get("D107_EXTRA", "")
HEIGHT = 5.0
TURN = -38  # поворот модели к камере, градусы
EYE_UP, DIST, LENS = 18.0, 60.0, 138  # далёкая камера: перспектива почти не меняет масштаб
RES, FACE_RES = (1500, 1000), (800, 800)
FACE_TURN, FACE_DIST = -24, 14.0
GLOW = 0.6  # одна сила свечения на всех
# (ID, модуль, подпись, (точка лица, охват) для видов без HEAD — координаты модуля)
GROUPS = [
    ("Зона 1", [("Z1CanopyJackalope", "z1_jackalope", "Дискорог (заяц)*", None),
                ("Z1BloomtailPeafowl", "z1_peafowl", "Цветохвост (павлин)*", None),
                ("Z1DaisywingDragonfly", "z1_dragonfly", "Ромашковая стрекоза", None),
                ("Z1GlowringAmphisbaena", "z1_amphisbaena", "Кольчатый двуглав", None),
                ("Z1IslebackSaur", "z1_saur", "Островоспин", None),
                ("Z1Glowpuff", "z1_glowpuff", "Светошар", None)]),
    ("Пачка 1", [("Z2SolarScarab", "z2_scarab", "Солнечный скарабей", None),
                 ("Z7CloudStag", "z7_stag", "Облачный олень", None),
                 ("Z8CloudWhale", "z8_whale", "Небесный кит", None),
                 ("Z9CandleWaxBeast", "z9_waxbeast", "Восковой зверь", None),
                 ("Z10OwlGargoyle", "z10_gargoyle", "Горгулья сова-пантера", None),
                 ("Z12GeodeBasilisk", "z12_basilisk", "Геодовый василиск", None)]),
    ("Пачка 2", [("Z3BlossomKirin", "z3_kirin_boss", "Цветущий кирин", ((0, -2.5, 4.1), 2.9)),
                 ("Z3PagodaCeratops", "z3_ceratops_boss", "Пагодный цератопс", ((0, 540, 660), 4.2)),
                 ("Z4MushroomToad", "z4_toad_boss", "Грибная жаба", ((0, 590, 630), 4.2)),
                 ("Z2CactusHippo", "z2_hippo_boss", "Кактусовый бегемот", ((0, 540, 590), 4.2)),
                 ("Z3BonsaiCrab", "z3_crab_boss", "Бонсай-краб", ((0, 635, 690), 3.6)),
                 ("Z2CactusCockatrice", "z2_cockatrice_boss", "Кактусовый кокатрикс", ((0, 590, 450), 3.0))]),
]


def render(out, only):
    import importlib

    import bpy
    from mathutils import Matrix, Vector

    sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), "pilot")]
    import art_style as S

    os.makedirs(out, exist_ok=True)
    info = {}
    for _, items in GROUPS:
        for uid, slug, _, head in items:
            if only and uid not in only:
                continue
            base = ROOT if os.path.exists(os.path.join(ROOT, "assets", "models", "monsters", "d107", uid + ".fbx")) else EXTRA
            models = os.path.join(base, "assets", "models", "monsters", "d107")
            tex = os.path.join(base, "assets", "textures", "monsters", "d107")
            mod = importlib.import_module(slug)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.fbx(filepath=os.path.join(models, uid + ".fbx"), axis_forward="-Z", axis_up="Y")
            obs = [o for o in bpy.data.objects if o.type == "MESH"]
            mat = bpy.data.materials.new(uid)
            mat.use_nodes = True
            mat.use_backface_culling = True
            nt = mat.node_tree
            bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

            def img(k, data=True):
                n = nt.nodes.new("ShaderNodeTexImage")
                n.image = bpy.data.images.load(os.path.join(tex, f"{uid}_{k}.png"))
                n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
                return n.outputs["Color"]

            color = img("color", False)
            nt.links.new(color, bsdf.inputs["Base Color"])
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(img("normal"), nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
            nt.links.new(img("rough"), bsdf.inputs["Roughness"])
            if os.path.exists(os.path.join(tex, f"{uid}_emis.png")):
                mul = nt.nodes.new("ShaderNodeMath")
                mul.operation = "MULTIPLY"
                mul.inputs[1].default_value = GLOW
                nt.links.new(img("emis"), mul.inputs[0])
                nt.links.new(color, bsdf.inputs["Emission Color"])
                nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
            col = bpy.data.collections.new("Lineup")
            bpy.context.scene.collection.children.link(col)
            bpy.context.view_layer.update()
            pts = []
            for o in obs:
                o.data.transform(o.matrix_world)
                o.matrix_world = Matrix()
                o.parent = None
                o.data.materials.clear()
                o.data.materials.append(mat)
                pts += [v.co.copy() for v in o.data.vertices]
            lo = Vector([min(p[i] for p in pts) for i in range(3)])
            hi = Vector([max(p[i] for p in pts) for i in range(3)])
            k = HEIGHT / (hi.z - lo.z)  # рост у всех один, ноги на полу
            mid = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
            with open(os.path.join(models, uid + ".meta.json"), encoding="utf-8") as f:
                scale = json.load(f)["scale"]
            if head is None:
                hc, hs = Vector(mod.HEAD[0]) * scale, mod.HEAD[1] * scale
            else:
                hc = (Vector(head[0]) if slug == "z3_kirin_boss" else mod.V(*head[0])) * scale
                hs = head[1] * scale

            def pose(deg):
                m = Matrix.Rotation(math.radians(deg), 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation(-mid)
                for o in obs:
                    o.matrix_world = m
                return m

            prev = S.Preview(col)
            prev.scene.view_settings.exposure = -0.58
            m = pose(TURN)
            xs = [(m @ p).x for p in pts]
            cx = (min(xs) + max(xs)) / 2
            for o in obs:
                o.matrix_world = Matrix.Translation((-cx, 0, 0)) @ m
            prev.shot(os.path.join(out, f"{uid}_body.png"), (0, -DIST, 2.5 + EYE_UP), (0, 0, 2.4), LENS, RES)
            m = pose(FACE_TURN)
            c, size = m @ hc, hs * k
            lens = 36 * FACE_DIST / (size * 1.05)
            prev.shot(os.path.join(out, f"{uid}_face.png"), c + Vector((0, -FACE_DIST, 1.6)), c, lens, FACE_RES)
            info[uid] = {"size": [round(v * k, 2) for v in (hi - lo)], "width34": round(max(xs) - min(xs), 2)}
            with open(os.path.join(out, uid + ".json"), "w", encoding="utf-8") as f:
                json.dump(info[uid], f)
            print("D107_LINEUP", uid, info[uid], flush=True)


def sheets(out):
    from PIL import Image, ImageDraw, ImageFont

    def font(sz, bold=True):
        return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", sz)

    bg, ink, dim = (20, 22, 30), (240, 240, 245), (165, 170, 185)
    info = {}
    for _, items in GROUPS:
        for uid, *_ in items:
            with open(os.path.join(out, uid + ".json"), encoding="utf-8") as f:
                info[uid] = json.load(f)
    width, gap, head, cap = 2560, 6, 100, 46
    px = RES[0] / (36 / LENS * DIST)  # точек рендера на студ; у всех видов один масштаб
    need = [sum(info[it[0]]["width34"] for it in items) for _, items in GROUPS]
    pad = 0.5  # студов по бокам самого тесного ряда
    zoom = (width - 7 * gap) / ((max(need) + 12 * pad) * px)
    top, bottom = int(RES[1] * 0.14), int(RES[1] * 0.92)
    ch = round((bottom - top) * zoom)
    sheet = Image.new("RGB", (width, head + 3 * (ch + cap + gap) + 44), bg)
    d = ImageDraw.Draw(sheet)
    d.text((16, 12), "Монстры D107: 18 видов, обычные лица", font=font(38), fill=ink)
    d.text((16, 60), "Один свет, одна камера, один рост (5 студов)", font=font(24, False), fill=dim)
    for r, (group, items) in enumerate(GROUPS):
        side = ((width - 7 * gap) / (px * zoom) - need[r]) / 12
        x, y = gap, head + r * (ch + cap + gap)
        for c, (uid, _, name, _) in enumerate(items):
            w = round((info[uid]["width34"] + 2 * side) * px)
            im = Image.open(os.path.join(out, f"{uid}_body.png")).convert("RGB")
            x0 = (im.width - w) // 2
            im = im.crop((x0, top, x0 + w, bottom)).resize((round(w * zoom), ch), Image.LANCZOS)
            sheet.paste(im, (round(x), y))
            d.text((x + im.width / 2, y + ch + cap / 2), name, font=font(24), fill=ink, anchor="mm")
            if c == 0:
                d.text((x + 10, y + 8), group, font=font(26), fill=(255, 205, 90))
            x += im.width + gap
    d.text((16, sheet.height - 36), "* заяц и павлин не запечены в проект: показаны в последнем показанном виде", font=font(22, False), fill=dim)
    sheet.save(os.path.join(out, "list18.png"))
    cols, cw, ch = 6, 420, 420
    # лица: один ряд из 18; вторая картинка — тот же ряд крупнее, тремя частями
    allm = [(g, *it) for g, its in GROUPS for it in its]
    fw = 140
    row = Image.new("RGB", (18 * fw + 40, fw + 96), bg)
    d = ImageDraw.Draw(row)
    for i, (g, uid, _, name, _) in enumerate(allm):
        x = i * fw + (i // 6) * 20
        row.paste(Image.open(os.path.join(out, f"{uid}_face.png")).convert("RGB").resize((fw - 4, fw - 4), Image.LANCZOS), (x + 2, 36))
        if i % 6 == 0:
            d.text((x + 4, 5), g, font=font(20), fill=(255, 205, 90))
        words = name.split(" ", 1)
        for j, w in enumerate(words):
            d.text((x + fw / 2, fw + 46 + j * 18), w, font=font(15), fill=ink, anchor="mm")
    row.save(os.path.join(out, "faces_row.png"))
    big = Image.new("RGB", (cols * (cw + gap) + gap, 3 * (ch + cap + gap) + gap), bg)
    d = ImageDraw.Draw(big)
    for i, (g, uid, _, name, _) in enumerate(allm):
        x, y = gap + i % 6 * (cw + gap), gap + i // 6 * (ch + cap + gap)
        big.paste(Image.open(os.path.join(out, f"{uid}_face.png")).convert("RGB").resize((cw, ch), Image.LANCZOS), (x, y))
        d.text((x + cw / 2, y + ch + cap / 2), name, font=font(24), fill=ink, anchor="mm")
    big.save(os.path.join(out, "faces_big.png"))


if __name__ == "__main__":
    if "--" in sys.argv:
        a = sys.argv[sys.argv.index("--") + 1:]
        render(a[0], set(a[1:]))
    else:
        sheets(sys.argv[1])
