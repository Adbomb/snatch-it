"""D107 → игра для видов «методом боссов» (свой скрипт на art_style, первый — z3_kirin_boss.py): запекание и выгрузка.

Что делает для модуля <slug> (ему нужны build(), cull(), META, RIG, BEND, EYES, GLOW, FACE, SHARP, G, HEAD_OFF):
1. bake <kind|stern> (Blender, фон): стойка → карта цвета с окклюзией и нормали — art_style.bake, как у Сфинкса и Йети;
   свечение — маска ключей GLOW; шероховатость 0.5 (у вида может быть своя — ROUGH) и металл 0 — как на утверждённых кадрах. Меш → части Art_<ID>_<Часть>
   с точками вращения, FBX + rig/colors/meta.json — тот же формат, что у d107_export.py (turnaround_export.write_parts).
2. gold (Python): золотая карта Легендарного — рецепт scripts/make_gold_maps.py; лицо и свечение своего цвета (D100).
3. preview <вид> (Blender): FBX + карты → кадры в том же свете и ракурсах, что у модели до запекания (views модуля);
   вид: kind (без свечения), glow, stern, gold, pose (ноги, шея, голова и хвост повёрнуты вокруг своих точек — нет ли дыр).
В игру ничего не загружает.

Запуск: python scripts/blender/d107/d107_boss_export.py <slug> [bake|gold|preview|all]. Лица и виды кадров идут
параллельно. Выход — как у d107_export.py; кадры — assets/concepts/monsters/d107/<slug>/export/<вид>/.
Зависит от: Blender 5.x (Cycles), art_style.py, pilot/turnaround_export.py, d107_render.py (путь Blender),
scripts/make_gold_maps.py.
"""

import importlib
import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (HERE, os.path.join(os.path.dirname(HERE), "pilot"), os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

HEIGHT, BUDGET, SET = 5.0, 6500, "d107"
MODELS = os.path.join(ROOT, "assets", "models", "monsters", SET)
TEXDIR = os.path.join(ROOT, "assets", "textures", "monsters", SET)
GOLD = os.path.join(ROOT, "assets", "textures", "gold")
FILL = 36  # подсветка тела в карте свечения, 0…255 (подобрано в игре 2026-12-19, зона 4, EmissiveStrength 1.6)
BAKE = {"ss": 4, "pack_margin": 0.002, "align": True, "project_angle": 66}  # как у Йети, зазор 2 пикселя
FLAT_UV = 0.5  # одноцветным деталям без контуров D39 — половинный масштаб развёртки: контурам и чешуе больше карты


def uid_of(mod, mood):
    return mod.META["id"] + ("Stern" if mood == "stern" else "")


# ── внутри Blender ────────────────────────────────────────────────────────────────────────────────────────────
def load(slug):
    argv, sys.argv = sys.argv, ["blender"]  # модуль читает свои аргументы после "--"
    try:
        return importlib.import_module(slug)
    finally:
        sys.argv = argv


def mask(obj, polys, size, margin=4):
    """Маска граней polys (набор номеров или словарь «номер → сила») в развёртке (size × size, 0..1). Пустой зазор вокруг островов заполняется значением
    ближайшего острова (margin пикселей): иначе по рёбрам свечения и золота идёт кайма чужого цвета."""
    import numpy as np

    ss = 2
    n = size * ss
    val, full = np.zeros((n, n), np.float32), np.zeros((n, n), bool)
    uv = obj.data.uv_layers.active.data
    for lt in obj.data.loop_triangles:
        p = np.array([uv[i].uv[:] for i in lt.loops]) * n
        x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, n)
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        cr = [(p[(i + 1) % 3][0] - p[i][0]) * (gy - p[i][1]) - (p[(i + 1) % 3][1] - p[i][1]) * (gx - p[i][0]) for i in range(3)]
        hit = (np.minimum.reduce(cr) >= 0) | (np.maximum.reduce(cr) <= 0)
        full[y0:y1, x0:x1] |= hit
        if lt.polygon_index in polys:
            val[y0:y1, x0:x1][hit] = polys[lt.polygon_index] if isinstance(polys, dict) else 1.0
    for _ in range(margin * ss):
        add, cnt = np.zeros_like(val), np.zeros_like(val)
        for ax in (0, 1):
            for d in (1, -1):
                f = np.roll(full, d, ax)
                add += np.roll(val, d, ax) * f
                cnt += f
        new = ~full & (cnt > 0)
        val[new] = add[new] / cnt[new]
        full |= new
    return val.reshape(size, ss, size, ss).mean((1, 3))[::-1]


def blender_bake(slug, mood):
    import bpy
    import numpy as np
    from mathutils import Vector

    import art_style as S
    import turnaround_export as TE

    t0 = time.time()
    mod = load(slug)
    uid = uid_of(mod, mood)
    for d in (MODELS, TEXDIR):
        os.makedirs(d, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new(uid)
    bpy.context.scene.collection.children.link(col)
    a = mod.build()
    a.uv_boost = {k: FLAT_UV for k, (_, rings) in a.colors.items() if not rings and k not in mod.SHARP}
    if hasattr(mod, "uv_plan"):  # вид сам делит карту: каким деталям больше места (цвет и сетка не меняются)
        a.uv_boost.update(mod.uv_plan(a))
    floats = getattr(mod, "FLOAT", ())  # парят намеренно (островки, мальки) — не разрыв, как в KIT.run
    loose = [row for row in mod.loose_parts(a) if not any(g in row for g in floats)]
    obj = a.build(col)
    mod.cull(obj, a)
    st = a.stats
    cop = st["coplanar"] if isinstance(st["coplanar"], int) else len(st["coplanar"])
    if loose or st["flipped"] or cop or st["tris"] > BUDGET:
        raise RuntimeError(f"{uid}: разрывов {len(loose)}, вывернутых {st['flipped']}, совпадающих {cop}, тр. {st['tris']}")
    me = obj.data
    keys = list(a.colors)
    index = [p.material_index for p in me.polygons]
    mats = list(a.materials)
    uv = S.bake(obj, a, TEXDIR, uid, **BAKE)
    flat = os.path.join(TEXDIR, "art_roughness.png")  # общая карта боссов: у D107 шероховатость своя у вида
    if os.path.exists(flat):
        os.remove(flat)
    me.calc_loop_triangles()
    paths = {k: os.path.join(TEXDIR, f"{uid}_{k}.png") for k in ("color", "normal", "rough", "metal", "emis")}
    glow = {i for i, m in enumerate(index) if keys[m] in mod.GLOW}
    face = {i for i, m in enumerate(index) if keys[m] in mod.FACE}
    grey = lambda m: np.repeat(m[..., None], 3, 2).astype(np.float32)  # noqa: E731
    level = getattr(mod, "GLOW_LEVEL", {})  # вид с большими светящимися массами: у каждого ключа своя сила, 0…1
    S._save_png(paths["emis"], grey(mask(obj, {i: level.get(keys[index[i]], 1.0) for i in glow}, S.TEX)))
    if hasattr(mod, "FILL_LEVEL"):  # тёмный вид тёмной зоны: подсветка своя у каждого ключа, снег — без неё (make_fill)
        os.makedirs(GOLD, exist_ok=True)
        body = {i: mod.FILL_LEVEL[keys[m]] for i, m in enumerate(index) if keys[m] in mod.FILL_LEVEL}
        S._save_png(os.path.join(GOLD, f"{uid}_body.png"), grey(mask(obj, body, S.TEX)))
    S._save_png(paths["rough"], np.full((S.TEX, S.TEX, 3), getattr(mod, "ROUGH", 0.5), np.float32))
    S._save_png(paths["metal"], np.zeros((S.TEX, S.TEX, 3), np.float32))
    if mood == "stern":  # что в золоте остаётся своего цвета
        os.makedirs(GOLD, exist_ok=True)
        S._save_png(os.path.join(GOLD, f"{uid}_keep.png"), grey(mask(obj, glow | face, S.TEX)))

    # части и скелет — тем же кодом, что у остальных видов
    me.materials.clear()
    for m, k in zip(mats, keys):
        m.name = f"{slug}_{k}"
        me.materials.append(m)
    parts = list(dict.fromkeys(a.face_groups))
    layer = me.attributes.new("part", "INT", "FACE")
    for i, p in enumerate(me.polygons):
        p.material_index = index[i]
        layer.data[i].value = parts.index(a.face_groups[i])

    class B:
        pass

    b = B()
    b.parts = parts
    b.rig = {n: {"pivot": mod.G @ Vector(q), "parent": up, "role": role, "limit": lim} for n, (q, up, role, lim) in mod.RIG.items()}
    face_part = "Head" if "Head" in mod.RIG else "Body"  # у шара (светошар) лицо прямо на теле
    b.eyes = [(mod.G @ mod.HEAD_OFF @ Vector(e), face_part) for e in mod.EYES]
    TE.TB.PALETTES[slug] = {k: (c, 0) for k, (c, _) in a.colors.items()}
    TE.HEIGHT[slug], TE.NAME_RU[slug] = HEIGHT, mod.META["ru"] + (" (суровый)" if mood == "stern" else "")
    TE.RARITY[slug] = "Epic/Legendary" if mood == "stern" else "Common/Rare"
    lo, hi = S.bounds(obj)
    if mood == "stern":  # масштаб — как у обычного лица: поднятый хохолок пингвина сжимал всё тело на 1.5 % (2026-12-23)
        with open(os.path.join(MODELS, f"{uid_of(mod, 'kind')}.meta.json"), encoding="utf-8") as f:
            own = json.load(f)["scale"] * (hi - lo)[2]
        if abs(own - HEIGHT) > 0.001:
            TE.HEIGHT[slug] = own
    k, order, warn = TE.write_parts(obj, b, slug, uid, MODELS, paths, st["tris"])
    made = "scripts/blender/d107/d107_boss_export.py"
    path = os.path.join(MODELS, f"{uid}.rig.json")
    with open(path, encoding="utf-8") as f:
        rig = json.load(f)
    for n, r in rig["parts"].items():
        if n != "Root":
            r["pivot_from"] = slug
            if n in mod.BEND:
                r["bend"] = mod.BEND[n]
    rig.update({"set": SET, "module": f"scripts/blender/d107/{slug}.py", "made_by": made, "face": mood,
                "rarity_note": "D100/D108: рост — по редкости особи; это лицо — " + (
                    "Эпический и Легендарный (золото — <ID>Stern_gold)" if mood == "stern" else "Обычный и Редкий")})
    meta = {"id": uid, "slug": slug, "face": mood, "made_by": made, "tris": st["tris"], "budget": BUDGET,
            "scale": round(k, 5), "height": HEIGHT, "size_blender": [round(v, 3) for v in (hi - lo)],
            "uv": {q: round(v, 3) for q, v in uv.items()}, "glow": True, "maps": sorted(paths), "parts": order,
            "warnings": warn, "axes": "Blender: морда −y, z вверх; FBX: axis_forward −Z, up Y (как существа боссов)"}
    for p, data in ((path, rig), (os.path.join(MODELS, f"{uid}.meta.json"), meta)):
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    print("D107_EXPORT_OK", uid, st["tris"], "тр. частей", len(order), "развёртка", meta["uv"], "замечания", warn,
          f"| {time.time() - t0:.0f} с")


POSE = {"UpperFL": ("X", -35), "LowerFL": ("X", -55), "ThighBR": ("X", -30), "ShinBR": ("X", 35), "Neck": ("X", 12),
        "Head": ("Z", 25), "Tail": ("Z", 25), "UpperFR": ("X", 25), "ThighBL": ("X", 25),
        "ThighL": ("X", -25), "ShinL": ("X", 35), "ThighR": ("X", 20), "WingL": ("Y", 20), "WingR": ("Y", -20), "Tail1": ("Z", 12), "Tail2": ("Z", 12), "Tail3": ("Z", 15),
        "FemurFL": ("Z", 14), "TibiaFL": ("X", 14), "FemurMR": ("Z", 14), "FemurBL": ("Z", -14), "FinL": ("Y", 18), "FinR": ("Y", -18),
        "Fluke": ("X", 14), "Jaw": ("X", 10)}


def blender_preview(slug, what):
    import bpy
    from mathutils import Matrix, Vector

    import art_style as S

    mod = load(slug)
    mood = "stern" if what in ("stern", "gold") else "kind"
    uid = uid_of(mod, mood)
    out = os.path.join(ROOT, "assets", "concepts", "monsters", SET, slug, "export", what)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(MODELS, f"{uid}.fbx"), axis_forward="-Z", axis_up="Y")
    with open(os.path.join(MODELS, f"{uid}.rig.json"), encoding="utf-8") as f:
        rig = json.load(f)["parts"]
    with open(os.path.join(MODELS, f"{uid}.meta.json"), encoding="utf-8") as f:
        scale = json.load(f)["scale"]
    obs = {o.name[len(f"Art_{uid}_"):]: o for o in bpy.data.objects if o.type == "MESH"}
    if set(obs) != set(rig) - {"Root"}:
        raise RuntimeError(f"части FBX и rig.json разошлись: {set(obs) ^ set(rig)}")

    def world(n):  # поворот части и всех её родителей вокруг точек вращения rig.json
        if n not in rig or n == "Root":
            return Matrix()
        x, y, z = rig[n]["pivot"]  # оси Roblox → Blender
        p = Vector((x, -z, y))
        ax, deg = POSE.get(n, ("X", 0)) if what == "pose" else ("X", 0)
        m = Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, ax) @ Matrix.Translation(-p)
        return world(rig[n]["parent"]) @ m

    mat = bpy.data.materials.new(uid)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def img(path, data=True):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(path)
        n.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        return n.outputs["Color"]

    tex = lambda k: os.path.join(TEXDIR, f"{uid}_{k}.png")  # noqa: E731
    color = img(os.path.join(GOLD, f"{uid}_gold.png") if what == "gold" else tex("color"), False)
    nt.links.new(color, bsdf.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(img(tex("normal")), nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(img(tex("rough")), bsdf.inputs["Roughness"])
    if what == "glow":  # свечение рога; без него кадры сравнимы с моделью до запекания
        nt.links.new(color, bsdf.inputs["Emission Color"])
        nt.links.new(img(tex("emis")), bsdf.inputs["Emission Strength"])
    col = bpy.data.collections.new("Preview")
    bpy.context.scene.collection.children.link(col)
    big = Matrix.Scale(1 / scale, 4)
    bpy.context.view_layer.update()
    for n, o in obs.items():
        o.data.transform(big @ world(n) @ o.matrix_world)
        o.matrix_world = Matrix()
        o.data.materials.clear()
        o.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs.values():
        o.select_set(True)
    obj = obs["Body"]
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58  # карта — в цветах листа; темнее только кадр (÷1,5), не палитра
    mod.views(prev, obj, out)
    print("D107_PREVIEW_OK", slug, what, "тр.", sum(len(p.vertices) - 2 for p in obj.data.polygons))


# ── обычный Python ────────────────────────────────────────────────────────────────────────────────────────────
def run(jobs, timeout=600, script="d107_boss_export.py"):
    """jobs — [(аргументы, переменные)]: Blender на каждый, все сразу."""
    import d107_render as R

    ps = []
    for args, env in jobs:
        ps.append((args, subprocess.Popen(
            [R.BLENDER, "--background", "--factory-startup", "--python", os.path.join(HERE, script), "--", *args],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
            env={**os.environ, **env},
            creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))))  # не мешать владельцу за компьютером
    bad = 0
    for args, p in ps:
        try:
            text = p.communicate(timeout=timeout)[0]
        except subprocess.TimeoutExpired:
            p.kill()
            text = "таймаут"
        ok = [ln for ln in text.splitlines() if ln.startswith(("D107_EXPORT_OK", "D107_PREVIEW_OK", "D107_MOSS_OK", "D107_SPLIT_OK"))]
        print(ok[-1] if ok else "\n".join(text.splitlines()[-25:]) + f"\nFAIL {' '.join(args)}")
        bad += not ok
    if bad:
        raise SystemExit(1)


def make_fill(uid):
    """Свечение с ровной слабой подсветкой всего тела — <ID>_fill.png рядом с золотом, для видов тёмных зон: без неё
    цветной свет зоны красит тени (жаба в зоне 4 — тёмно-красный живот). В светлых зонах не нужна: цвет выцветает."""
    import numpy as np
    from PIL import Image

    emis = np.asarray(Image.open(os.path.join(TEXDIR, f"{uid}_emis.png")).convert("L"))
    body = os.path.join(GOLD, f"{uid}_body.png")
    if os.path.exists(body):  # у вида своя подсветка по ключам (FILL_LEVEL)
        fill = np.maximum(emis, np.asarray(Image.open(body).convert("L")))
        Image.fromarray(fill).convert("RGB").save(os.path.join(GOLD, f"{uid}_fill.png"))
        print("FILL", uid, "по ключам вида")
        return
    own = emis > 8
    keep = os.path.join(GOLD, f"{uid}_keep.png")
    if os.path.exists(keep):
        own |= np.asarray(Image.open(keep).convert("L").resize(emis.shape[::-1], 0)) > 128
    fill = np.where(own, emis, np.maximum(emis, FILL)).astype(np.uint8)
    Image.fromarray(fill).convert("RGB").save(os.path.join(GOLD, f"{uid}_fill.png"))
    print("FILL", uid)


SHINE = {"Z2CactusHippo", "Z2SolarScarab", "Z9CandleWaxBeast", "Z1CanopyJackalope"}  # песочный, жёлтый или оранжевый вид: золото светлее и с бликами (CREATURE_QUALITY)
# Золото темнее остальных больше чем на 10 %: сколько ступеней лестницы прибавить (замер — средняя яркость карты, 2026-12-20)
LIFT = {"Z4StumpChomper": 0.04, "Z4SporeWolf": 0.04, "Z5PeppermintBoar": 0.05, "Z8FrosthornRhino": 0.02, "Z8FrostplumePenguin": 0.1}


def make_gold(uid):
    if uid.removesuffix("Stern") in SHINE:
        import d107_gold_shine
        print("GOLD_SHINE", uid, os.path.relpath(d107_gold_shine.make(uid)[0], ROOT))
        return
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import make_gold_maps as M
    M.BALANCE = True  # рецепт v5: у светлых тел масса — в середине золотой лестницы, а не в сливках

    path, mean = M.make(uid, {"src": os.path.join(TEXDIR, f"{uid}_color.png"),
                              "emis": os.path.join(GOLD, f"{uid}_keep.png"), "size": None, "lift": LIFT.get(uid.removesuffix("Stern"), 0)})
    print("GOLD", uid, os.path.relpath(path, ROOT), "яркость %.2f" % mean)


def main():
    if "--" in sys.argv:
        job, slug, arg = sys.argv[sys.argv.index("--") + 1:][:3]
        (blender_bake if job == "bake" else blender_preview)(slug, arg)
        return
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    slug, what = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "all"
    env = {"KIRIN_POSE": "stand", "KIRIN_MOOD": "kind", "D107_POSE": "stand", "D107_MOOD": "kind"}  # у кирина свои имена
    if what in ("all", "bake"):
        for m in ("kind", "stern"):  # по очереди: суровое берёт масштаб обычного из его meta.json
            run([(["bake", slug, m], {**env, "KIRIN_MOOD": m, "D107_MOOD": m})])
        if slug == "z3_crab_boss":  # мох неровными пятнами дописывается в готовую карту цвета
            run([([m], {**env, "D107_MOOD": m}) for m in ("kind", "stern")], script="d107_crab_moss.py")
        if slug == "z1_amphisbaena_boss":  # тело — на 4 части для змеиной волны, карты те же
            run([([m], {**env, "D107_MOOD": m}) for m in ("kind", "stern")], script="d107_amphis_split.py")
        if slug == "z1_dragonfly_boss":  # квадраты на крыльях: без них белая пластина выгорает в зоне 1
            subprocess.run([sys.executable, os.path.join(HERE, "d107_wing_map.py"), "color"], check=True, timeout=200)
    if what in ("all", "gold"):
        with open(os.path.join(HERE, f"{slug}.py"), encoding="utf-8") as f:  # ID без загрузки модуля (ему нужен bpy)
            uid = f.read().split('META = {"id": "')[1].split('"')[0]
        if slug != "z1_dragonfly_boss":
            make_gold(uid + "Stern")
        else:  # золото тела — с чистой карты, квадраты крыльев — своими цветами
            subprocess.run([sys.executable, os.path.join(HERE, "d107_wing_map.py"), "gold"], check=True, timeout=200)
        make_fill(uid)
        make_fill(uid + "Stern")
    if what in ("all", "preview"):
        run([(["preview", slug, v], env) for v in ("kind", "glow", "stern", "gold", "pose")])


if __name__ == "__main__":
    main()
