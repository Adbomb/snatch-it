"""Кадры «концепт → модель» пилота П0 (D78): концепт и производственная модель одним светом и одной камерой.

Запуск (из корня репозитория, Blender в фоне; после build.py того же модуля):
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
      --python scripts/blender/pilot_prod/compare.py -- <репо> <модуль> [set=pilot] [keepfx]
  <модуль> — файл scripts/blender/pilot/<модуль>.py без .py; set — набор (папка в assets/…/monsters/, как у build.py:
  у модулей junk_* по умолчанию junk); keepfx — не прятать у концепта гэг-эффекты (Splash, Candy, Water), если модель
  строилась с keepfx.

Что делает: строит концепт build("idle") (как pilot/run.py: студия ck, EEVEE 32 сэмпла, экспозиция модуля), снимает
3/4 спереди, сбоку и сзади поворотом модели (камера и свет стоят), прячет концепт, загружает
assets/models/monsters/<набор>/<ID>.fbx с картами assets/textures/monsters/<набор>/<ID>_color.png / _normal.png
(шероховатость 0.5, как SurfaceAppearance в игре, задние грани не рисуются) и снимает те же три вида той же камерой.
Масштаб FBX сверяется по росту: расхождение > 3 % — предупреждение, и модель подгоняется к концепту для кадра.
Кадры — assets/concepts/monsters/<набор>/compare/<ID>_concept_<вид>.png и <ID>_model_<вид>.png (вид: 34, side, back),
данные для листа — <ID>_compare.json (треугольники модели и концепта, частей, карты, предупреждения).
Лист собирает scripts/blender/pilot_prod/compare_sheet.py (venv Python, Pillow). Печатает «[compare] …» и «DONE <ID>».
Зависит от Blender 5.2 (bpy), scripts/blender/concepts510/ck.py и модуля концепта scripts/blender/pilot/<модуль>.py.
"""

import importlib
import json
import math
import os
import sys
import time
import traceback

import bpy
from mathutils import Vector

for _stream in (sys.stdout, sys.stderr):  # русские строки в консоли Windows (cp1252) не должны ронять запуск
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
BL = os.path.dirname(HERE)
for _p in (os.path.join(BL, "pilot"), os.path.join(BL, "concepts510"), BL):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import ck  # noqa: E402

SAMPLES = 32  # как кадры концепт-листа (pilot/run.py)
RES = (800, 1000)
LENS = 60
SKY = (0.75, 0.78, 0.85)
VIEWS = (("34", -35), ("side", -90), ("back", 180))  # поворот модели, камера спереди (как idle_34 / side / back)
FX_PARTS = {"Splash", "Candy", "Water"}  # как build.py: у модели их нет
SCALE_TOL = 0.03


def log(*args):
    print("[compare]", *args, flush=True)


argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    log("использование: blender --background --factory-startup --python scripts/blender/pilot_prod/compare.py -- "
        "<репо> <модуль> [set=pilot] [keepfx]")
    sys.exit(2)
REPO = os.path.abspath(argv[0])
MODNAME = os.path.splitext(os.path.basename(argv[1]))[0]
OPTS = {k: v for k, _, v in (a.partition("=") for a in argv[2:])}
KEEP_FX = "keepfx" in OPTS
SET = OPTS.get("set") or {"junk_": "junk", "flea_": "flea"}.get(MODNAME[:5], "pilot")  # как build.py
MOD = importlib.import_module(MODNAME)
ID = str(getattr(MOD, "ID", MODNAME))
FBX = os.path.join(REPO, "assets", "models", "monsters", SET, f"{ID}.fbx")
RIG = os.path.join(REPO, "assets", "models", "monsters", SET, f"{ID}.rig.json")
TEXDIR = os.path.join(REPO, "assets", "textures", "monsters", SET)
OUT = os.path.join(REPO, "assets", "concepts", "monsters", SET, "compare")
WARN = []


def warn(msg):
    WARN.append(msg)
    log("предупреждение:", msg)


def part_name(obj_name):
    for sep in ("_", "-"):
        if obj_name.startswith(ID + sep):
            return obj_name[len(ID) + 1:]
    return obj_name


def bounds(objs):
    bpy.context.view_layer.update()
    co = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)])


def tris(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


def turntable(name, objs):
    """Пустышка в начале координат; объекты привязаны к ней без сдвига (поворот — вокруг вертикали через 0)."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    bpy.context.view_layer.update()
    for o in objs:
        if o.parent is None:
            world = o.matrix_world.copy()
            o.parent = root
            o.matrix_world = world
    return root


def model_material():
    """Карты модели как SurfaceAppearance: цвет (sRGB), нормали (OpenGL), шероховатость 0.5, без задних граней."""
    mat = bpy.data.materials.new(f"Model_{ID}")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.5
    for kind in ("color", "normal"):
        path = os.path.join(TEXDIR, f"{ID}_{kind}.png")
        if not os.path.exists(path):
            warn(f"нет карты {os.path.relpath(path, REPO)} — модель без неё")
            continue
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path)
        t.image.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
        if kind == "normal":
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(t.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def main():
    t0 = time.perf_counter()
    if not os.path.exists(FBX):
        raise FileNotFoundError(f"нет {os.path.relpath(FBX, REPO)} — сначала pilot_prod/build.py {MODNAME}")
    os.makedirs(OUT, exist_ok=True)
    col = ck.reset_scene()
    scene = bpy.context.scene

    # концепт
    before = set(bpy.data.objects)
    MOD.build("idle")
    concept = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if not KEEP_FX:
        for o in concept:
            if part_name(o.name) in FX_PARTS:
                o.hide_render = True
    concept = [o for o in concept if not o.hide_render]
    if not concept:
        raise RuntimeError("build('idle') не создал мешей")
    clo, chi = bounds(concept)
    size = max(chi - clo)
    cam = ck.studio(col, size=max(0.6, size / 3.0), bg=SKY)  # та же студия, что у кадров концепт-листа
    ck.engine(scene, samples=SAMPLES)
    scene.view_settings.exposure = getattr(MOD, "EXPOSURE", 0.0)

    # модель (FBX) — сразу, чтобы рамка кадра была общей
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=FBX)
    imported = [o for o in bpy.data.objects if o not in before]
    model = [o for o in imported if o.type == "MESH"]
    if not model:
        raise RuntimeError(f"в {FBX} нет мешей")
    mat = model_material()
    for o in model:
        o.data.materials.clear()
        o.data.materials.append(mat)
    turn_c = turntable("TurnConcept", concept)
    turn_m = turntable("TurnModel", [o for o in imported if o.parent is None])
    mlo, mhi = bounds(model)
    hc, hm = chi.z - clo.z, mhi.z - mlo.z
    ratio = hm / hc if hc > 1e-6 else 1.0
    if abs(ratio - 1.0) > SCALE_TOL:
        warn(f"рост модели {hm:.3f} против концепта {hc:.3f} (×{ratio:.3f}) — для кадра подогнана к концепту; "
             "проверить масштаб экспорта FBX")
        turn_m.scale = (1 / ratio,) * 3
        bpy.context.view_layer.update()
        mlo, mhi = bounds(model)
    if abs(mlo.z) > 0.05:
        warn(f"низ модели на z = {mlo.z:.3f}, концепт — на {clo.z:.3f}")
    shift = Vector(((clo.x + chi.x) / 2 - (mlo.x + mhi.x) / 2, (clo.y + chi.y) / 2 - (mlo.y + mhi.y) / 2, 0.0))
    if shift.length > 0.05:
        warn(f"центр модели сдвинут от концепта на {shift.length:.3f} стада (x {shift.x:+.3f}, y {shift.y:+.3f})")

    # рамка как у разворота концепт-листа (pilot/run.py idle_views): по концепту, общая для обоих
    cz = (clo.z + chi.z) / 2
    dist = 1.95 * size + 1.0
    eye, target = (0, -dist, cz + 0.22 * size), (0, 0, cz)
    files = {"concept": {}, "model": {}}
    for label, objs, root, other in (("concept", concept, turn_c, model), ("model", model, turn_m, concept)):
        for o in objs:
            o.hide_render = False
        for o in other:
            o.hide_render = True
        for view, deg in VIEWS:
            root.rotation_euler = (0.0, 0.0, math.radians(deg))
            bpy.context.view_layer.update()
            path = os.path.join(OUT, f"{ID}_{label}_{view}.png")
            t = time.perf_counter()
            ck.shot(cam, path, eye, target, LENS, RES)
            files[label][view] = os.path.basename(path)
            log(f"{label} {view}: {time.perf_counter() - t:.1f} с")
        root.rotation_euler = (0.0, 0.0, 0.0)

    rig = {}
    if os.path.exists(RIG):
        with open(RIG, encoding="utf-8") as f:
            rig = json.load(f)
    data = {"id": ID, "name_ru": getattr(MOD, "NAME_RU", ID), "rarity": getattr(MOD, "RARITY", "Common"),
            "views": [v for v, _ in VIEWS], "files": files, "tris_model": tris(model), "tris_concept": tris(concept),
            "tris_budget": rig.get("tris", {}).get("budget", 3500), "parts": len(model),
            "tex": (rig.get("maps") or {}).get("size"), "scale_ratio": round(ratio, 4),
            "light": "студия ck.studio, EEVEE 32 сэмпла, тот же объектив 60 мм и та же камера; поворачивается модель",
            "warnings": WARN, "total_s": round(time.perf_counter() - t0, 1)}
    if rig.get("tris", {}).get("total") not in (None, data["tris_model"]):
        warn(f"треугольников в FBX {data['tris_model']}, в rig.json {rig['tris']['total']}")
    with open(os.path.join(OUT, f"{ID}_compare.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    log(f"модель {data['tris_model']} тр., концепт {data['tris_concept']} тр.; кадров 6; {data['total_s']} с")
    print("DONE", ID, flush=True)


try:
    main()
except Exception:
    traceback.print_exc()
    print("FAIL", ID, flush=True)
    sys.exit(1)
