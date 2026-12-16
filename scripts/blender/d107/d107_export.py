"""D107 → игра, шаг 5 D107_PLAN «карты и меш» (дизайнер 2026-12-15: золотые карты принятых видов зоны 1 — сейчас).

Что делает для вида `scripts/blender/d107/<slug>.py`:
1. Blender (фон, через замок очереди d107_render — один Blender на ПК): тот же код, что у D99
   (`pilot/turnaround_export.py`: проходы, проценты светотени Сфинкса, развёртка, запекание), набор d107:
   один меш в бюджете → карты color / normal / rough / metal / emis → FBX частями `Art_<ID>_<Часть>` (начало — точка
   вращения, рост HEIGHT) + rig.json, colors.json, meta.json. Два лица D108 — два меша со своими картами (бровь —
   геометрия): `<ID>` — доброе (Обычный, Редкий), `<ID>Stern` — суровое (Эпический, Легендарный).
2. Python: золотая карта Легендарного (D100) из карты цвета и маски свечения сурового меша — рецепт
   `scripts/make_gold_maps.py` (растяжка 2–98 %, лестница золота, свечение своего цвета) →
   `assets/textures/gold/<ID>Stern_gold.png` (папка не в git — пересобирается).
3. Blender: проверочные кадры запечённых мешей (FBX + карты, как в игре) — доброе и золотое, 3/4 и сбоку →
   `assets/concepts/monsters/d107/<slug>/export/`.
Ничего не загружает и не подключает к игре (шаги 6–7 — по слову владельца).

Запуск: python scripts/blender/d107/d107_export.py <slug> [kind|stern|gold|preview|all] — по умолчанию all (оба лица +
золото + кадры; дольше 15 мин — тогда по шагам: kind, stern, gold, preview; на шаг Blender — таймаут 15 мин). Выход: assets/models/monsters/d107/<ID>[Stern].{fbx,rig.json,colors.json,meta.json},
assets/textures/monsters/d107/<ID>[Stern]_{color,normal,rough,metal,emis}.png.
Зависит от: Blender 5.x (Cycles), d107_kit.py, d107_render.py (замок, путь Blender), pilot/turnaround_export.py,
scripts/make_gold_maps.py (Pillow, numpy).
"""

import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PILOT = os.path.join(os.path.dirname(HERE), "pilot")
for _p in (HERE, PILOT, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

HEIGHT = 5.0  # рост меша в стадах (как кристальная черепаха D99); рост по редкости (D100, D108) ставит игра
BUDGET = 6500  # треугольники вида D107 (CREATURE_QUALITY)
SET = "d107"


def ident(mod, mood):
    return mod.META["id"] + ("Stern" if mood == "stern" else "")


# ── часть 1: внутри Blender ───────────────────────────────────────────────────────────────────────────────────────
def blender_bake(repo, slug, mood):
    import d107_kit as K
    import numpy as np
    import turnaround_export as TE

    TB = TE.TB
    mod = K.load(slug)
    uid = ident(mod, mood)
    models = os.path.join(repo, "assets", "models", "monsters", SET)
    texdir = os.path.join(repo, "assets", "textures", "monsters", SET)
    os.makedirs(models, exist_ok=True)
    os.makedirs(texdir, exist_ok=True)
    import bpy

    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    pre = K.T107()  # как d107_kit.render: перед морды и длина тела — точка схода взглядов (reye)
    mod.build(pre)
    ys = [v.co.y for v in pre.bm.verts]
    pre.bm.free()
    b = K.T107()
    b.front_y, b.body_len = min(ys), max(ys) - min(ys)
    mod.build(b)
    pal = dict(mod.PALETTE)
    TB.PALETTES[slug] = pal
    TB.BLOCK_CONTRAST = TE.BLOCK_CONTRAST  # блоки оттенков в карте — как у D99 в игре
    ob = K.mesh_object(slug, b, "color", pal, getattr(mod, "DARK", None))
    ob.name = ob.data.name = uid
    warn = []
    for spec in b.rig.values():  # пределы суставов, которых нет у D78, — ±30° (запись в предупреждения)
        lim = spec.get("limit")
        if lim and lim not in TE.LIMITS:
            TE.LIMITS[lim] = (-30, 30)
            warn.append(f"предел «{lim}» не из D78 — ±30°")
    TE.IDS[slug], TE.BUDGETS[slug], TE.HEIGHT[slug] = uid, BUDGET, HEIGHT
    TE.NAME_RU[slug] = mod.META["ru"] + (" (суровый)" if mood == "stern" else "")
    TE.RARITY[slug] = "Epic/Legendary" if mood == "stern" else "Common/Rare"
    tris0 = TE.triangulate(ob)
    tris, how = TE.fit_budget(ob, BUDGET)
    lo = np.array([min(v.co[i] for v in ob.data.vertices) for i in range(3)], np.float32)
    hi = np.array([max(v.co[i] for v in ob.data.vertices) for i in range(3)], np.float32)
    TE.unwrap(ob)
    maps = TE.bake_all(ob, TE.Passes(ob, slug, lo, hi))
    files = {"color": TE.compose(maps, slug, lo, hi), "normal": maps["normal"], "rough": maps["rough"],
             "metal": maps["metal"], "emis": maps["emis"]}
    paths = {}
    for kk, arr in files.items():
        paths[kk] = os.path.join(texdir, f"{uid}_{kk}.png")
        TE.S._save_png(paths[kk], np.clip(arr, 0, 1))
    k, order, w2 = TE.write_parts(ob, b, slug, uid, models, paths, tris)
    rig_path = os.path.join(models, f"{uid}.rig.json")
    with open(rig_path, encoding="utf-8") as f:
        rig = json.load(f)
    rig.update({"set": SET, "module": f"scripts/blender/d107/{slug}.py", "made_by": "scripts/blender/d107/d107_export.py",
                "face": mood, "rarity_note": "D100/D108: рост — по редкости особи; это лицо — "
                + ("Эпический и Легендарный (золото — <ID>Stern_gold)" if mood == "stern" else "Обычный и Редкий")})
    with open(rig_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rig, f, ensure_ascii=False, indent=1)
    meta = {"id": uid, "slug": slug, "face": mood, "made_by": "scripts/blender/d107/d107_export.py",
            "tris": tris, "tris_before": tris0, "reduce": how, "budget": BUDGET, "scale": round(k, 5), "height": HEIGHT,
            "size_blender": [round(float(h_ - l_), 3) for l_, h_ in zip(lo, hi)],
            "glow": bool(np.max(maps["emis"]) > 0), "maps": sorted(paths), "parts": order, "warnings": warn + w2,
            "axes": "Blender: морда −y, z вверх; FBX: axis_forward −Z, up Y (как существа боссов)"}
    with open(os.path.join(models, f"{uid}.meta.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("D107_EXPORT_OK", uid, tris0, "->", tris, how, "parts", len(order), "warnings", warn + w2)


def blender_preview(repo, slug, out):
    """Запечённые меши как в игре: FBX частями + карты (цвет или золото, нормали, шероховатость, свечение)."""
    import bpy
    import d107_kit as K
    import turnaround_blockout as TB
    from mathutils import Vector

    mod = K.load(slug)
    sc, key, fill = TB.setup_color()
    sc.render.resolution_x, sc.render.resolution_y = K.RES
    os.makedirs(out, exist_ok=True)
    tex = os.path.join(repo, "assets", "textures", "monsters", SET)
    shots = (("kind", ident(mod, "kind"), None), ("gold", ident(mod, "stern"),
                                                   os.path.join(repo, "assets", "textures", "gold")))
    for label, uid, gold_dir in shots:
        for o in list(bpy.data.objects):
            if o.type == "MESH":
                bpy.data.objects.remove(o)
        bpy.ops.import_scene.fbx(filepath=os.path.join(repo, "assets", "models", "monsters", SET, f"{uid}.fbx"),
                                 axis_forward="-Z", axis_up="Y")
        obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        mat = bpy.data.materials.new(f"{uid}_{label}")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

        def img(path, data):
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = bpy.data.images.load(path)
            if data:
                n.image.colorspace_settings.name = "Non-Color"
            return n

        col = img(os.path.join(gold_dir, f"{uid}_gold.png") if gold_dir else os.path.join(tex, f"{uid}_color.png"), False)
        nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(img(os.path.join(tex, f"{uid}_normal.png"), True).outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(img(os.path.join(tex, f"{uid}_rough.png"), True).outputs["Color"], bsdf.inputs["Roughness"])
        em = img(os.path.join(tex, f"{uid}_emis.png"), True)  # свечение: цвет карты × маска (как EmissiveMaskContent)
        mul = nt.nodes.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs[0].default_value = 1.0
        nt.links.new(col.outputs["Color"], mul.inputs[6])
        nt.links.new(em.outputs["Color"], mul.inputs[7])
        nt.links.new(mul.outputs[2], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 1.5
        for o in obs:
            o.data.materials.clear()
            o.data.materials.append(mat)
        lo, hi = K.bounds(*obs)
        c = (lo + hi) / 2
        ext = hi - lo
        scale = max(ext.x, ext.y, ext.z * 4 / 3) * 1.08
        r90 = math.radians(90)
        d34 = Vector((0.62, -0.7, 0.42)).normalized()
        cams = {"side": K.AB.camera(sc, (c.x + 80, c.y, c.z), rot=(r90, 0, r90), ortho=scale),
                "q34": K.AB.camera(sc, c + d34 * 100, target=c, ortho=scale * 1.06)}
        K.fit(cams["q34"], obs)
        for v, cam in cams.items():
            K.shoot(sc, cam, os.path.join(out, f"{label}_{v}.png"), key, fill)
    print("D107_PREVIEW_OK", slug, out)


# ── часть 2: очередь и золото (обычный Python) ────────────────────────────────────────────────────────────────────
def run_blender(args, timeout=900):
    import d107_render as R

    R.acquire()
    try:
        t0 = time.time()
        r = subprocess.run([R.BLENDER, "--background", "--factory-startup", "--python", os.path.abspath(__file__), "--",
                            *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    finally:
        try:
            os.remove(R.LOCK)
        except OSError:
            pass
    lines = (r.stdout + r.stderr).splitlines()
    ok = [ln for ln in lines if ln.startswith(("D107_EXPORT_OK", "D107_PREVIEW_OK"))]
    if not ok:
        print("\n".join(lines[-40:]))
        raise SystemExit(f"FAIL {' '.join(args)}")
    print(ok[-1], f"| {time.time() - t0:.0f} с")


def make_gold(uid):
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import make_gold_maps as G

    src = os.path.join(ROOT, "assets", "textures", "monsters", SET, f"{uid}_color.png")
    emis = src.replace("_color.png", "_emis.png")
    os.makedirs(G.OUT, exist_ok=True)
    path, mean = G.make(uid, {"src": src, "emis": emis if os.path.exists(emis) else None, "size": None})
    print("GOLD", uid, os.path.relpath(path, ROOT), "яркость %.2f" % mean)


def main():
    if "--" in sys.argv:  # внутри Blender
        argv = sys.argv[sys.argv.index("--") + 1:]
        if argv[0] == "bake":
            blender_bake(ROOT, argv[1], argv[2])
        else:
            blender_preview(ROOT, argv[1], argv[2])
        return
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    slug = sys.argv[1]
    what = sys.argv[2] if len(sys.argv) > 2 else "all"
    moods = ["kind", "stern"] if what == "all" else [what] if what in ("kind", "stern") else []
    for mood in moods:
        os.environ["D107_MOOD"] = mood  # лицо D108 читает d107_parts при загрузке (переменная доходит до Blender)
        run_blender(["bake", slug, mood])
    os.environ.pop("D107_MOOD", None)
    if what in ("all", "gold"):
        meta_id = None
        with open(os.path.join(HERE, f"{slug}.py"), encoding="utf-8") as f:  # ID без загрузки модуля (ему нужен bpy)
            for ln in f:
                if '"id":' in ln:
                    meta_id = ln.split('"id":')[1].split('"')[1]
                    break
        make_gold(meta_id + "Stern")
    if what in ("all", "preview"):
        run_blender(["preview", slug, os.path.join(ROOT, "assets", "concepts", "monsters", SET, slug, "export")])


if __name__ == "__main__":
    main()
