"""Кадры «монстр рядом с боссом» (D99, правило 4): один свет, одна камера, один масштаб.

Что делает: в одной сцене строит монстра модуля scripts/blender/pilot/<модуль>.py в позе idle и подгружает готовую
модель Сфинкса (assets/models/Boss4_Sphinx.blend, поза stand, запечённые карты). Снимает пары:
  pair_34 / pair_front / pair_side — Сфинкс уменьшен до роста монстра (сравнить проработку деталей);
  pair_game — оба в настоящих стадах (как в игре);
  face_monster / face_boss — морды крупно тем же светом.
Пишет кадры и compare.json (рост, треугольники, части) в папку кадров; лист собирает boss_compare_sheet.py.
Запуск: blender --background --factory-startup --python scripts/blender/pilot/boss_compare.py -- <репо> <модуль> <папка>
Зависит от Blender, art_style.py (студия Preview), d99_kit.py и модуля монстра.
"""

import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
REPO, MODULE, OUT = argv[0], argv[1], argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "..", "concepts510"), os.path.join(HERE, "..")):
    if p not in sys.path:
        sys.path.insert(0, p)
os.makedirs(OUT, exist_ok=True)

import art_style as S  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
MOD = importlib.import_module(MODULE)
res = MOD.build("idle")
monster = [o for o in res["objects"]]
col = bpy.data.collections["Concept"]

with bpy.data.libraries.load(os.path.join(REPO, "assets", "models", "Boss4_Sphinx.blend")) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("Boss4_Sphinx")]
boss = [o for o in dst.objects if o is not None and o.type == "MESH"]
for o in boss:
    col.objects.link(o)


def bounds(objs):
    co = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return (Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)]))


def tris(objs):
    total = 0
    for o in objs:
        o.data.calc_loop_triangles()
        total += len(o.data.loop_triangles)
    return total


def rig(objs, name):
    """Пустышка в центре основания группы: поворот и масштаб группы целиком."""
    lo, hi = bounds(objs)
    e = bpy.data.objects.new(name, None)
    col.objects.link(e)
    e.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy()
        o.parent = e
        o.matrix_world = mw
    return e, hi - lo


m_rig, m_size = rig(monster, "MonsterRig")
b_rig, b_size = rig(boss, "BossRig")
H = m_size.z
info = {"monster": {"id": MOD.ID, "name": MOD.NAME_RU, "height": round(H, 2), "tris": tris(monster),
                    "parts": len(monster)},
        "boss": {"name": "Сфинкс-лежебока (босс 4)", "height": round(b_size.z, 2), "tris": tris(boss),
                 "parts": len(boss)}}

prev = S.Preview(col)
F = 1.45  # студия рассчитана на предмет ~5 стадов; пара ростом ~6,5 — свет дальше и сильнее, как у Сфинкса
for i, (light, loc) in enumerate(prev.lights):
    light.data.energy *= F * F
    light.data.size *= F
    prev.lights[i] = (light, loc * F)
prev.aim_lights(Vector((0, 0, 0)))
floor = bpy.data.objects["Floor"]
floor.scale = (1.0, 1.6, 1.6)
floor.location.y = 6


def place(e, x, yaw, scale=1.0):
    e.location = (x, 0.0, 0.0)
    e.rotation_euler = (0.0, 0.0, math.radians(yaw))
    e.scale = (scale, scale, scale)
    bpy.context.view_layer.update()


def shot(name, eye, look, lens=50, res=(1800, 1000)):
    return prev.shot(os.path.join(OUT, name + ".png"), eye, look, lens, res)


k_eq = H / b_size.z  # Сфинкс уменьшен до роста монстра
for name, yaw, dx in (("pair_34", -36, 4.4), ("pair_front", 0, 3.8), ("pair_side", -90, 5.2)):
    place(b_rig, -dx, yaw, k_eq)
    place(m_rig, dx, yaw)
    shot(name, (0.0, -32.0, 9.0), (0.0, 0.0, H * 0.5), lens=50 if name != "pair_side" else 44)

# морды крупно: каждая группа по очереди в центре, камера чуть сверху спереди
for name, e, other in (("face_monster", m_rig, b_rig), ("face_boss", b_rig, m_rig)):
    place(other, 60.0, 0)
    place(e, 0.0, -20, k_eq if e is b_rig else 1.0)
    objs = monster if e is m_rig else boss
    lo, hi = bounds(objs)
    target = Vector((0.0, lo.y, lo.z + (hi.z - lo.z) * 0.66))
    shot(name, (target.x - 2.4, target.y - 11.5, target.z + 1.8), target, lens=60, res=(1000, 1000))

# настоящий масштаб (стады), как в игре
place(b_rig, -9.5, -30, 1.0)
place(m_rig, 6.5, -30, 1.0)
for i, (light, loc) in enumerate(prev.lights):
    light.data.energy *= 4.0
    prev.lights[i] = (light, loc * 2.2)
prev.aim_lights(Vector((0, 0, 0)))
shot("pair_game", (0.0, -62.0, 16.0), (0.0, 0.0, 7.0), lens=50)

with open(os.path.join(OUT, "compare.json"), "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
print("COMPARE_OK", json.dumps(info, ensure_ascii=False))
