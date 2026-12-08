"""Жест такта из концепта: движения частей между позами idle и gag модуля → черновик Moves для Config/CaptureVfx.Gag.

Что делает: строит существо модуля в позе idle и в позе gag, для каждой части (кроме тела, ног и частей, у которых
меняется сама геометрия — веки по доле закрытия) находит жёсткое движение по её вершинам (Кабш), снимает с него
движение родителя (rig.json) и печатает поворот вокруг точки вращения части: Axis (оси скелета Roblox — x, y вверх,
лицо к +Z), Angle (°) и Shift (стад). Время (At, Len, In, Out) и форма (Hold) — по умолчанию, правятся руками.
Запуск (Blender в фоне, после build.py — нужен rig.json):
  blender --background --factory-startup --python scripts/blender/pilot_prod/gag_moves.py -- <репо> <модуль>
Зависит от Blender (bpy), numpy, scripts/blender/pilot/<модуль>.py (договор run.py: POSES["gag"]) и
assets/models/monsters/<набор>/<ID>.rig.json (родители, точки вращения).
"""

import importlib
import json
import math
import os
import sys

import bpy
import numpy as np

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, MODNAME = ARGS[0], ARGS[1]
SET = {"junk_": "junk", "flea_": "flea"}.get(MODNAME[:5], "pilot")
for p in (os.path.join(REPO, "scripts", "blender", "pilot"), os.path.join(REPO, "scripts", "blender", "concepts510")):
    if p not in sys.path:
        sys.path.insert(0, p)
MOD = importlib.import_module(MODNAME)
import ck  # noqa: E402

MIN_ANGLE, MIN_SHIFT = 3.0, 0.03  # меньше — часть в жесте не движется
LIMB = ("Thigh", "Shin", "Foot", "Upper", "Lower", "Paw", "Femur", "Tibia", "Hoof")


def rbx(v):
    """Ось Blender (лицо к −y) → оси скелета Roblox (лицо к +Z, верх +Y)."""
    return np.array([v[0], v[2], -v[1]])


def verts(pose):
    """{часть: массив вершин в сцене} для позы pose."""
    ck.reset_scene()
    MOD.build(pose)
    out = {}
    pre = f"{MOD.ID}_"
    for obj in bpy.data.objects:
        if obj.type == "MESH" and obj.name.startswith(pre):
            mw = obj.matrix_world
            out[obj.name[len(pre):]] = np.array([tuple(mw @ v.co) for v in obj.data.vertices])
    return out


def kabsch(a, b):
    """Жёсткое движение (R, t): b ≈ R a + t."""
    ca, cb = a.mean(0), b.mean(0)
    u, _, vt = np.linalg.svd((a - ca).T @ (b - cb))
    d = np.sign(np.linalg.det(vt.T @ u.T))
    r = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
    return r, cb - r @ ca


def axis_angle(r):
    ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(r) - 1) / 2))))
    if ang < 1e-6:
        return np.array([1.0, 0.0, 0.0]), 0.0
    v = np.array([r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]])
    n = np.linalg.norm(v)
    if n < 1e-6:  # 180°
        w, vecs = np.linalg.eigh((r + np.eye(3)) / 2)
        v = vecs[:, int(np.argmax(w))]
    else:
        v = v / n
    return v, ang


def main():
    rig = json.load(open(os.path.join(REPO, "assets", "models", "monsters", SET, f"{MOD.ID}.rig.json"), encoding="utf-8"))
    idle, gag = verts("idle"), verts("gag")
    motion = {}
    for n in idle:
        if n in gag and idle[n].shape == gag[n].shape and len(idle[n]) >= 3:
            motion[n] = kabsch(idle[n], gag[n])
    lines = []
    for n, spec in rig["parts"].items():
        if n in ("Root", "Body") or n.startswith(LIMB) or n not in motion:
            if n not in motion and n not in ("Root",) and not n.startswith(LIMB):
                print(f"[gag] {n}: геометрия в позах разная — пропущена (веки и т. п.)")
            continue
        r, t = motion[n]
        par = spec["parent"]
        if par in motion:  # снять движение родителя: Δ = T_parent⁻¹ ∘ T_part
            rq, tq = motion[par]
            r, t = rq.T @ r, rq.T @ (t - tq)
        piv = np.array(spec["pivot"])  # Roblox → Blender: (x, −z, y)
        p = np.array([piv[0], -piv[2], piv[1]])
        shift = r @ p + t - p
        axis, ang = axis_angle(r)
        sh = rbx(shift)
        if ang < MIN_ANGLE and np.linalg.norm(sh) < MIN_SHIFT:
            continue
        ax = rbx(axis)
        fields = [f'Motor = "{n}"', 'Shape = "Hold"', f"Axis = Vector3.new({ax[0]:.3f}, {ax[1]:.3f}, {ax[2]:.3f})",
                  f"Angle = {ang:.0f}"]
        if np.linalg.norm(sh) >= MIN_SHIFT:
            fields.append(f"Shift = Vector3.new({sh[0]:.3f}, {sh[1]:.3f}, {sh[2]:.3f})")
        fields += ["At = 0", "Len = 0.7", "In = 0.08", "Out = 0.2"]
        lines.append("\t\t\t{ " + ", ".join(fields) + " },")
    print(f"[gag] {MOD.ID}: движений {len(lines)}")
    print("\n".join(lines))


main()
