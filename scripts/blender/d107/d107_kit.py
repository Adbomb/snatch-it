"""Набор D107 (владелец 2026-12-13): сборка и рендер монстров первого выпуска по модулям видов.

Что делает: загружает модуль вида `scripts/blender/d107/<slug>.py`, строит существо построителем D99 (класс T из
`pilot/turnaround_blockout.py`: блоки со скосом, звенья, шипы, кристаллы, глаза, брови, рога, крылья — один набор
инструментов, форма — в модуле вида, D98), и рендерит:
- 4 вида, как на развороте (спереди, сбоку, сзади, 3/4) + сверху, лицо спереди и в 3/4 — один масштаб на все виды;
- пару «наш + кристальная черепаха D99» в одном свете и одном масштабе: одна высота, как в игре при одной редкости
  (D100), сбоку и в 3/4;
- info.json: треугольники, габариты, ключи цвета, части скелета, точки суставов на виде сбоку (для подписей листа).
Режимы: grey — серая болванка (Workbench, шаг 2 CREATURE_QUALITY), color — цвет и поверхность D39 (EEVEE).

Договор модуля вида (оси: морда смотрит в −y, z вверх, левый бок — +x, земля z = 0; единица — блок, как у D99):
    META = {"num": 28, "id": "D107GeodeGecko", "en": "Geode Gecko", "ru": "Геккон-друза", "biome": "Барахолка",
            "stage": "I", "body": "2.1", "ref": "28_prismatic_geode_basilisk",
            "changes": ["что изменено против референса (D107_REFS §3, §9)", ...]}
    PALETTE = {ключ: ("RRGGBB", "ring"|"block"|"flat", свечение)}  # цвет, шаг 3; в сером режиме не нужен
    DARK = {"eye", "pupil", "claw", "mouth", ...}  # ключи, тёмные в сером режиме (по умолчанию — как у D99)
    HEAD = ((x, y, z), размер_кадра)  # лицо крупно
    CHECKS = {"B1": ("есть"|"нет"|"позже", "где видно"), ..., 1: (...), ..., 20: (...)}  # самопроверка листа
    def build(b): ...  # b — построитель T; части скелета — b.seg(имя, родитель, точка вращения, роль, предел)
Части скелета и роли — как у D99 (docs/MONSTER_PIPELINE.md §4): Body, Neck, Head, Jaw, UpperF/LowerF/PawF(L|R),
ThighB/ShinB/FootB(L|R), Tail/Tail2, Wing(L|R), у двуногих Thigh/Shin/Foot и ArmUpper/ArmLower/Fist.

Запуск (через очередь — `d107_render.py`): blender --background --factory-startup --python d107_kit.py --
<папка> <slug> [grey|color]. Зависит от Blender 5.x, pilot/turnaround_blockout.py, pilot/anatomy_blockout.py,
art_style.py.
"""

import importlib
import json
import math
import os
import re
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(os.path.dirname(HERE), "pilot")
for p in (HERE, PILOT, os.path.dirname(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import anatomy_blockout as AB  # noqa: E402
import turnaround_blockout as TB  # noqa: E402
from turnaround_blockout import T, V, basis, sweep  # noqa: E402,F401 — для модулей видов

RES = (1200, 900)
GAP = 2.0  # зазор между нашим монстром и черепахой на паре, блоков
# подписи суставов на виде сбоку: часть (левая сторона) → что за сустав её точка вращения
JOINT_NAMES = {
    "Neck": "шея", "Head": "голова", "Jaw": "челюсть", "UpperFL": "плечо", "LowerFL": "локоть",
    "PawFL": "запястье", "ThighBL": "бедро", "ShinBL": "колено", "FootBL": "пятка", "ThighL": "бедро",
    "ShinL": "колено", "FootL": "стопа", "ArmUpperL": "плечо", "ArmLowerL": "локоть", "FistL": "кисть",
    "Tail": "хвост", "Tail2": "хвост 2", "WingL": "крыло", "FinL": "ласт",
}
LEG_N = {"Leg": "бедро", "Shin": "колено", "Foot": "лапка"}  # ноги насекомых и пауков: Leg1L, Shin1L, Foot1L…


def joint_name(part):
    m = re.match(r"^(Leg|Shin|Foot)(\d)L$", part)
    return f"{LEG_N[m.group(1)]} {m.group(2)}" if m else JOINT_NAMES.get(part)


class T107(T):
    """Построитель D99 с поправкой: T.loft пересчитывает нормали, и bmesh оставляет метки граней — все грани клина
    уходили в ключ «~E» (светлая кромка). Здесь метки снимаются (у D99 ошибка осталась, BUGS.md)."""

    def loft(self, path, mat="body", ridge=0.5, mid=0.2):
        merge = T._merge

        def clean(tmp, key):
            for f in tmp.faces:
                f.tag = False
            merge(self, tmp, key)

        self._merge = clean
        try:
            T.loft(self, path, mat, ridge, mid)
        finally:
            del self._merge


def load(slug):
    """Модуль вида (свежая загрузка: правки файла видны без перезапуска Blender)."""
    mod = importlib.import_module(slug)
    return importlib.reload(mod)


def tris_of(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


# Золотой Легендарный (D100): как scripts/d100_gold_map.py — яркость цвета ключа ложится на лестницу золота; лицо и
# светящиеся ключи (кристаллы, огонь) остаются своего цвета. Яркость растягивается по ключам вида (в игре — по
# пикселям карты, 2–98 %): без растяжки тёмные виды (сланец, сова) выходили коричневой бронзой, а не золотом.
# GOLD_KEEP вида — ключи, которые остаются своего цвета (облака кита и т. п.; в игре — в маске, как свечение).
# GOLD_SWAP вида — {ключ: цвет} для золотой версии (звёзды оленя тёплым светом, а не белыми пятнами «лани»).
GOLD_RAMP = [(0.0, (58, 34, 8)), (0.3, (138, 88, 18)), (0.55, (214, 156, 36)), (0.78, (250, 208, 88)),
             (1.0, (255, 246, 206))]
FACE_KEYS = {"white", "iris", "irisD", "eyeC", "pupil", "shine", "socket", "lash", "mouth", "tongue", "nose", "nostril",
             "blush"}


def goldify(palette, keep=()):
    def lum_of(hexc):
        r, g, b_ = (int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_

    keep = set(keep)
    gold_keys = [k for k, (h, s, gl) in palette.items() if k not in FACE_KEYS and k not in keep and gl <= 0]
    lums = [lum_of(palette[k][0]) for k in gold_keys] or [0.0, 1.0]
    lo, hi = min(lums), max(lums)
    out = {}
    for key, (hexc, surf, glow) in palette.items():
        if key not in gold_keys:
            out[key] = (hexc, surf, glow)
            continue
        s = (lum_of(hexc) - lo) / max(1e-3, hi - lo)
        lum = 0.3 + 0.66 * s ** 0.9  # тёмная бронза — только у самых тёмных деталей, тело — золото
        for (x0, c0), (x1, c1) in zip(GOLD_RAMP, GOLD_RAMP[1:]):
            if lum <= x1:
                t = (lum - x0) / (x1 - x0)
                out[key] = ("".join(f"{round(c0[i] + (c1[i] - c0[i]) * t):02X}" for i in range(3)), surf, glow)
                break
    return out


def mesh_object(name, b, mode, palette=None, dark=None):
    """Меш из построителя: материалы по ключам цвета (серый режим — серый, тёмный, перепонка)."""
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    me = bpy.data.meshes.new(name)
    b.bm.to_mesh(me)
    b.bm.free()
    dark = TB.DARK_KEYS if dark is None else set(dark)
    if mode == "grey":
        grey = AB.material(name + "_grey", (0.6, 0.6, 0.62))
        blk = AB.material(name + "_dark", (0.12, 0.12, 0.14))
        memb = AB.material(name + "_memb", (0.42, 0.42, 0.45))
        for k in b.keys:
            k = k.split("~")[0]
            me.materials.append(blk if k in dark else memb if k in TB.MEMB_KEYS else grey)
    else:
        for k in b.keys:
            base = k.split("~")[0]
            if base not in palette:
                raise KeyError(f"{name}: ключа цвета «{base}» нет в PALETTE")
            me.materials.append(TB.color_material(name, k, palette[base]))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def ground():
    pm = bpy.data.meshes.new("ground")
    pm.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
    pm.materials.append(AB.material("ground", (0.12, 0.125, 0.14)))
    g = bpy.data.objects.new("ground", pm)
    bpy.context.scene.collection.objects.link(g)


def bounds(*obs):
    co = [ob.matrix_world @ v.co for ob in obs for v in ob.data.vertices]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    return lo, hi


def fit(cam, obs, k=1.06):
    """Кадр по проекции: центр и масштаб орто-камеры — по вершинам на экране камеры (вид 3/4 без обрезанных лап и
    пустого верха); направление камеры не меняется."""
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    xs, ys = [], []
    for ob in obs:
        mw = ob.matrix_world
        for v in ob.data.vertices:
            p = inv @ (mw @ v.co)
            xs.append(p.x)
            ys.append(p.y)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    cam.location = cam.location + cam.matrix_world.to_3x3() @ Vector((cx, cy, 0))
    cam.data.ortho_scale = max(max(xs) - min(xs), (max(ys) - min(ys)) * RES[0] / RES[1]) * k
    bpy.context.view_layer.update()
    return cam


def shoot(sc, cam, path, key, fill):
    sc.camera = cam
    if key is not None:
        bpy.context.view_layer.update()
        TB.aim_lights(cam, key, fill)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render(slug, out, mode="grey"):
    mod = load(slug)
    if mode == "grey":
        sc = AB.setup()
        key = fill = None
    else:
        sc, key, fill = TB.setup_color()
    sc.render.resolution_x, sc.render.resolution_y = RES
    pre = T107()  # предварительная сборка: перед морды и длина тела — точка, на которой сходятся взгляды (reye)
    mod.build(pre)
    ys = [v.co.y for v in pre.bm.verts]
    pre.bm.free()
    b = T107()
    b.front_y, b.body_len = min(ys), max(ys) - min(ys)
    mod.build(b)
    rig = {k: dict(v) for k, v in b.rig.items()}
    keys = sorted(b.keys)
    palette = getattr(mod, "PALETTE", None)
    if os.environ.get("D107_GOLD") and palette:  # золотой Легендарный (D100) — проверка, что выделяется
        palette = goldify(palette, getattr(mod, "GOLD_KEEP", ()))
        for gk, hexc in getattr(mod, "GOLD_SWAP", {}).items():  # не key: это имя ключевого света сцены
            if gk in palette:
                palette[gk] = (hexc.lstrip("#").upper(), palette[gk][1], palette[gk][2])
    ob = mesh_object(slug, b, mode, palette, getattr(mod, "DARK", None))
    tris = tris_of(ob.data)
    if mode == "grey":
        ground()
    lo, hi = bounds(ob)
    c = (lo + hi) / 2
    ext = hi - lo
    os.makedirs(out, exist_ok=True)
    scale = max(ext.x, ext.y, ext.z * 4 / 3) * 1.08  # один масштаб на все виды, как на развороте
    r90 = math.radians(90)
    d34 = Vector((0.62, -0.7, 0.42)).normalized()
    cams = {
        "front": AB.camera(sc, (c.x, c.y - 80, c.z), rot=(r90, 0, 0), ortho=scale),
        "side": AB.camera(sc, (c.x + 80, c.y, c.z), rot=(r90, 0, r90), ortho=scale),
        "back": AB.camera(sc, (c.x, c.y + 80, c.z), rot=(r90, 0, math.radians(180)), ortho=scale),
        # сверху: длина существа — по горизонтали кадра (морда слева, как на виде сбоку)
        "top": AB.camera(sc, (c.x, c.y, c.z + 80), rot=(0, 0, r90), ortho=max(ext.y, ext.x * 4 / 3) * 1.08),
        "q34": AB.camera(sc, c + d34 * 100, target=c, ortho=scale * 1.06),
    }
    fit(cams["q34"], [ob])
    hc, hs = getattr(mod, "HEAD", (tuple(c), scale / 2))
    hc = Vector(hc)
    cams["face_front"] = AB.camera(sc, hc + V(0, -80, 0), rot=(r90, 0, 0), ortho=hs)
    cams["face_q34"] = AB.camera(sc, hc + d34 * 80, target=hc, ortho=hs)
    joints = {}
    only = [x for x in os.environ.get("D107_VIEWS", "").split(",") if x]  # лист вариантов: только эти виды
    if only:
        cams = {k_: v_ for k_, v_ in cams.items() if k_ in only}
    for vname, cam in cams.items():
        shoot(sc, cam, os.path.join(out, vname + ".png"), key, fill)
        if vname == "side":
            for part, spec in rig.items():
                lab = joint_name(part)
                if lab and spec.get("pivot") is not None:
                    q = world_to_camera_view(sc, cam, Vector(spec["pivot"]))
                    joints[lab] = [round(q.x * RES[0]), round((1 - q.y) * RES[1])]
    if only:
        print("D107_OK", slug, mode, "tris", tris, "views", ",".join(cams))
        return
    # пара: наш + кристальная черепаха D99, одна высота (как в игре при одной редкости), один свет и масштаб
    tb = T()
    TB.CREATURES["turtle"](tb)
    tur = mesh_object("turtle", tb, mode, TB.PALETTES["turtle"])
    tlo, thi = bounds(tur)
    k = ext.z / (thi.z - tlo.z)
    tur.scale = (k, k, k)
    bpy.context.view_layer.update()
    tlo, thi = bounds(tur)
    tur.location = (c.x - (tlo.x + thi.x) / 2, hi.y + GAP - tlo.y, -tlo.z)
    bpy.context.view_layer.update()
    plo, phi = bounds(ob, tur)
    pc, pe = (plo + phi) / 2, phi - plo
    pscale = max(pe.y, pe.z * 4 / 3) * 1.08
    shoot(sc, AB.camera(sc, (pc.x + 120, pc.y, pc.z), rot=(r90, 0, r90), ortho=pscale),
          os.path.join(out, "pair_side.png"), key, fill)
    shoot(sc, fit(AB.camera(sc, pc + Vector((0.78, -0.45, 0.42)).normalized() * 140, target=pc,
                            ortho=max(pe.x, pe.y, pe.z * 4 / 3) * 1.12), [ob, tur], k=1.08),
          os.path.join(out, "pair_q34.png"), key, fill)
    info = {"slug": slug, "mode": mode, "tris": tris, "faces": len(ob.data.polygons),
            "height": round(ext.z, 2), "length": round(ext.y, 2), "width": round(ext.x, 2), "keys": keys,
            "parts": sorted(rig), "joints_side": joints, "turtle_scale": round(k, 3),
            # габариты и орто-масштаб видов спереди, сбоку, сзади — для наложения на лист (d107_kubik_sheet.py)
            "lo": [round(x, 4) for x in lo], "hi": [round(x, 4) for x in hi], "ortho": round(scale, 4),
            "res": list(RES)}
    with open(os.path.join(out, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print("D107_OK", slug, mode, "tris", tris, "h", info["height"], "l", info["length"], "w", info["width"])


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    render(argv[1], argv[0], argv[2] if len(argv) > 2 else "grey")
    try:  # «тело целое» (владелец 2026-12-16): каждый рендер сообщает об оторванных кусках — d107_gaps.py
        import d107_gaps

        d107_gaps.analyse(argv[1])
    except Exception as e:  # проверка не должна ломать рендер
        print("D107_GAPS_ERR", argv[1], type(e).__name__, e)
