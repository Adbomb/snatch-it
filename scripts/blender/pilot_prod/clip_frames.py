"""Кадры клипов монстра D78 для проверки глазами: концепт в позе idle двигается по <ID>.anim.json (clips.py /
clips_rig.py) — бег сбоку и сопротивление 3/4 спереди.

Запуск (из корня репозитория, Blender в фоне; после clips_rig.py того же существа):
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
      --python scripts/blender/pilot_prod/clip_frames.py -- <репо> <модуль> [set=junk]
Что делает: строит концепт build("idle") (части — объекты <ID>_<Часть>, вершины в мире покоя), читает anim.json
(Transform Motor6D в осях Roblox у точек rest.pivots) и ставит каждой части matrix_world = D, где
D[часть] = D[родитель] · T(p) · X · T(−p) в осях Blender (обратно к Creature.bake). Снимает run (5 кадров сбоку),
walk (2 кадра сбоку), struggle (4 кадра 3/4) и idle (1 кадр) в
assets/concepts/monsters/<набор>/clips/<ID>_<клип>_<кадр>.png (400 × 400, студия ck, EEVEE 16 сэмплов); лист кадров
собирает clip_sheet.py. Печатает «DONE <ID>».
Зависит от Blender 5.2 (bpy, numpy), scripts/blender/concepts510/ck.py и модуля концепта
scripts/blender/pilot/<модуль>.py.
"""

import importlib
import json
import math
import os
import sys
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Vector

for _stream in (sys.stdout, sys.stderr):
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

AX = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])  # Blender → Roblox (как clips.AX)
RES = (400, 400)
SHOTS = (("idle", (0,), "34"), ("run", (0, 3, 6, 9, 12), "side"), ("walk", (0, 15), "side"),
         ("struggle", (0, 6, 12, 18), "34"))

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO = os.path.abspath(argv[0])
MODNAME = os.path.splitext(os.path.basename(argv[1]))[0]
OPTS = {k: v for k, _, v in (a.partition("=") for a in argv[2:])}
SET = OPTS.get("set") or {"junk_": "junk", "flea_": "flea"}.get(MODNAME[:5], "pilot")
MOD = importlib.import_module(MODNAME)
ID = str(getattr(MOD, "ID", MODNAME))
ANIM = os.path.join(REPO, "assets", "models", "monsters", SET, f"{ID}.anim.json")
OUT = os.path.join(REPO, "assets", "concepts", "monsters", SET, "clips")


def part_name(obj_name):
    for sep in ("_", "-"):
        if obj_name.startswith(ID + sep):
            return obj_name[len(ID) + 1:]
    return obj_name


def to_bl_matrix(row):
    """[x, y, z, qx, qy, qz, qw] (оси Roblox) → 4×4 в осях Blender."""
    x, y, z, qx, qy, qz, qw = row
    q = np.array([[1 - 2 * (qy * qy + qz * qz), 2 * (qx * qy - qz * qw), 2 * (qx * qz + qy * qw)],
                  [2 * (qx * qy + qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz - qx * qw)],
                  [2 * (qx * qz - qy * qw), 2 * (qy * qz + qx * qw), 1 - 2 * (qx * qx + qy * qy)]])
    r = AX.T @ q @ AX
    m = np.eye(4)
    m[:3, :3] = r
    m[:3, 3] = AX.T @ np.array([x, y, z])
    return m


def T(v):
    m = np.eye(4)
    m[:3, 3] = v
    return m


def main():
    with open(ANIM, encoding="utf-8") as f:
        anim = json.load(f)
    os.makedirs(OUT, exist_ok=True)
    col = ck.reset_scene()
    before = set(bpy.data.objects)
    MOD.build("idle")
    objs = {}
    for o in bpy.data.objects:
        if o not in before and o.type == "MESH":
            objs.setdefault(part_name(o.name), []).append(o)
    order, parents = anim["order"], anim["parents"]
    piv = {n: AX.T @ np.array(p) / anim.get("scale", 1.0) for n, p in anim["rest"]["pivots"].items()}
    k = anim.get("scale", 1.0)
    missing = [n for n in order if n not in objs]
    if missing:
        print("[clips] нет частей в концепте:", ", ".join(missing), flush=True)
    lo = Vector([min((o.matrix_world @ v.co)[i] for os_ in objs.values() for o in os_ for v in o.data.vertices)
                 for i in range(3)])
    hi = Vector([max((o.matrix_world @ v.co)[i] for os_ in objs.values() for o in os_ for v in o.data.vertices)
                 for i in range(3)])
    size = max(hi - lo)
    cam = ck.studio(col, size=max(0.6, size / 3.0))
    ck.engine(bpy.context.scene, samples=16)
    bpy.context.scene.view_settings.exposure = getattr(MOD, "EXPOSURE", 0.0)
    cz = (lo.z + hi.z) / 2
    dist = 2.2 * size + 1.0
    views = {"side": ((dist, 0.0, cz + 0.15 * size), (0.0, 0.0, cz)),
             "34": ((dist * 0.6, -dist * 0.8, cz + 0.25 * size), (0.0, 0.0, cz))}
    for clip, frames, view in SHOTS:
        data = anim["clips"].get(clip)
        if not data:
            continue
        for fi in frames:
            if fi >= len(data["frames"]):
                continue
            row = data["frames"][fi]
            D = {}
            for i, n in enumerate(order):
                x = to_bl_matrix([c / k if j < 3 else c for j, c in enumerate(row[i])])
                pm = D.get(parents.get(n), np.eye(4)) if parents.get(n) else np.eye(4)
                D[n] = pm @ T(piv[n]) @ x @ T(-piv[n])
                for o in objs.get(n, []):
                    o.matrix_world = Matrix(D[n].tolist())
            bpy.context.view_layer.update()
            eye, target = views[view]
            path = os.path.join(OUT, f"{ID}_{clip}_{fi:02d}.png")
            ck.shot(cam, path, eye, target, 50, RES)
    print("DONE", ID, flush=True)


try:
    main()
except Exception:
    traceback.print_exc()
    print("FAIL", ID, flush=True)
    sys.exit(1)
