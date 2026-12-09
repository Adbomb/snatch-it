"""Кадры концепт-листа пилота П0 (D78): одно существо за запуск, черновой блок-аут, без запекания и экспорта.

Запуск (из корня репозитория, Blender в фоне):
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
      --python scripts/blender/pilot/run.py -- <репо> <модуль>
  <модуль> — имя файла в scripts/blender/pilot без .py (devourer_vending, canteen_camel, can_scorpion).

Договор модуля: ID, NAME_RU, RARITY, ZONE, NOTES, PALETTE; build(pose) строит существо в текущей сцене (стоит в
начале координат на z = 0, смотрит в −y) и возвращает {"objects": [...], "joints": [(имя, (x, y, z)), ...],
"eye": (x, y, z)}; pose — idle, run_a (контакт), run_b (перенос), pov (как run_a).

Кадры — assets/concepts/monsters/pilot/raw/<ID>/ (папка не в git):
  idle_front / idle_34 / idle_side / idle_back / idle_34back — разворот в покое (модель поворачивается, свет стоит);
  face — морда спереди чуть сверху; sil_front / sil_side / sil_back — силуэт чёрной заливкой (шаблон D78);
  scale — рядом с серой фигурой игрока ростом 5; run_a / run_b — бег сбоку, ортографическая камера;
  skeleton_a / skeleton_b — тот же вид, тело полупрозрачное серое, суставы шарами, кости брусками;
  разворот, силуэты и бег сбоку — рамка по настоящему габариту позы с полем FRAME_PAD (fit_frame; что сдвинуто —
  в meta.json → framing);
  pov — глазами монстра (камера в точке eye, вперёд −y и 15° вниз, 24 мм, поза pov, пол в клетку);
  gag_front / gag_34 / gag_side — поза gag (такт тишины), если она есть в POSES модуля (рост — meta.json → size_gag);
  meta.json — данные модуля, суставы, счётчики треугольников, время кадров, предупреждения по договору.
Каждый вид — в своём try: сломанный вид пишет ошибку в meta.json, остальные снимаются.
Зависит от Blender (bpy, bmesh) и scripts/blender/concepts510/ck.py (студия, кадры, детали D39).
"""

import importlib
import inspect
import json
import math
import os
import re
import sys
import time
import traceback

import bmesh
import bpy
from mathutils import Matrix, Vector

for _stream in (sys.stdout, sys.stderr):  # русские строки в консоли Windows (cp1252) не должны ронять запуск
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(HERE, "..", "concepts510"))
for p in (KIT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)
import ck  # noqa: E402

SAMPLES = 32  # EEVEE: один кадр 800×1000 — секунды, всё существо укладывается в 3–4 минуты
RES_TURN = (800, 1000)
RES_SIDE = (1000, 800)
RES_FACE = (900, 900)
RES_POV = (1280, 720)
RES_SCALE = (1200, 900)
RES_SIL = (400, 500)
PLAYER_H = 5.0  # рост аватара Roblox в стадах
TILT = math.radians(6)  # ортокамеры сбоку чуть сверху: виден пол и касание лап (высоты × cos 6° ≈ 0.995)
CAM_D = 60.0  # расстояние ортокамеры
FRAME_PAD = 0.08  # поле кадра с каждой стороны (доля ширины и высоты) для разворота, силуэтов и бега сбоку
SKY = (0.75, 0.78, 0.85)

# Цвета разметки скелета (не палитра существа): левые кости ближе к камере сбоку
BONE_LEFT = (1.0, 0.78, 0.1)
BONE_RIGHT = (0.15, 0.75, 1.0)
BONE_MID = (0.75, 0.45, 1.0)
JOINT_KNEE = (1.0, 0.18, 0.35)
JOINT_OTHER = (1.0, 1.0, 1.0)

# Уровни суставов в цепочке ноги и руки (имена в нижнем регистре, подстрокой; русские — корнями)
CHAINS = {
    "leg": (("hip", "thigh", "femur", "upper", "бедр", "таз"), ("knee", "stifle", "shin", "tibia", "lower", "колен"),
            ("ankle", "hock", "heel", "лодыж", "пятк", "скакат"),
            ("foot", "toe", "paw", "hoof", "tip", "стоп", "лап", "копыт", "носок")),
    "arm": (("shoulder", "upper", "плеч"), ("elbow", "lower", "локот", "локт"), ("wrist", "запяст"),
            ("hand", "claw", "pincer", "finger", "кист", "клешн")),
}
KNEE_LEVEL = 1  # колено и локоть — второй уровень цепочки

VIEWS = ("idle_front", "idle_34", "idle_side", "idle_back", "idle_34back", "face", "sil_front", "sil_side",
         "sil_back", "scale", "run_a", "run_b", "skeleton_a", "skeleton_b", "pov")
# Кадры гэга (такт тишины) — только если у модуля есть поза gag (POSES["gag"]); на лист идут отдельным рядом
GAG_VIEWS = (("gag_front", 0), ("gag_34", -35), ("gag_side", -90))


def log(*args):
    print("[pilot]", *args, flush=True)


# ── Аргументы и модуль ────────────────────────────────────────────────────────────────────────────────────────

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) < 2:
    log("использование: blender --background --factory-startup --python scripts/blender/pilot/run.py -- <репо> <модуль>")
    sys.exit(2)
REPO = os.path.abspath(argv[0])
MODNAME = os.path.splitext(os.path.basename(argv[1]))[0]
T0 = time.perf_counter()

try:
    MOD = importlib.import_module(MODNAME)
except Exception:
    log("не удалось импортировать модуль", MODNAME)
    traceback.print_exc()
    sys.exit(1)

ID = str(getattr(MOD, "ID", MODNAME))
OUT = os.path.join(REPO, "assets", "concepts", "monsters", "pilot", "raw", ID)
os.makedirs(OUT, exist_ok=True)
for v in VIEWS + tuple(name for name, _ in GAG_VIEWS):  # старые кадры не должны попасть на лист вместо сломанного
    old = os.path.join(OUT, v + ".png")
    if os.path.exists(old):
        os.remove(old)

META = {
    "module": MODNAME,
    "ID": ID,
    "NAME_RU": getattr(MOD, "NAME_RU", ID),
    "RARITY": getattr(MOD, "RARITY", "Common"),
    "ZONE": getattr(MOD, "ZONE", 0),
    "NOTES": list(getattr(MOD, "NOTES", [])),
    "QUALITY": [list(q) for q in getattr(MOD, "QUALITY", [])],  # чек-лист качества D99
    "PALETTE": dict(getattr(MOD, "PALETTE", {})),
    "blender": bpy.app.version_string,
    "samples": SAMPLES,
    "files": {},
    "render_s": {},
    "poses": {},
    "counts": {},
    "size": {},
    "framing": {},
    "warnings": [],
    "errors": [],
}


def jsonable(x):
    if isinstance(x, (Vector, tuple, list)):
        return [jsonable(v) for v in x]
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, (int, str, bool)) or x is None:
        return x
    return str(x)


def write_meta():
    META["total_s"] = round(time.perf_counter() - T0, 1)
    with open(os.path.join(OUT, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(jsonable(META), f, ensure_ascii=False, indent=1)


def fail(what):
    msg = f"{what}: {traceback.format_exc(limit=4).strip().splitlines()[-1]}"
    log("ОШИБКА", msg)
    traceback.print_exc()
    META["errors"].append(msg)


# ── Сборка позы ───────────────────────────────────────────────────────────────────────────────────────────────


def vec3(p):
    try:
        v = Vector([float(c) for c in p][:3])
        return v if len(v) == 3 and all(math.isfinite(c) for c in v) else None
    except (TypeError, ValueError):
        return None


def norm_result(res):
    """Ответ build → (joints [(имя, Vector)], eye Vector | None)."""
    joints, eye = [], None
    if isinstance(res, dict):
        raw = res.get("joints") or []
        items = raw.items() if isinstance(raw, dict) else raw
        for item in items:
            try:
                name, pos = item[0], item[1]
            except (TypeError, IndexError, KeyError):
                continue
            v = vec3(pos)
            if v is not None:
                joints.append((str(name), v))
        if res.get("eye") is not None:
            eye = vec3(res["eye"])
    return joints, eye


def concept_col():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def call_build(pose):
    try:
        params = list(inspect.signature(MOD.build).parameters.values())
    except (TypeError, ValueError):
        params = []
    if len(params) >= 2 and params[0].name in ("col", "collection", "coll"):
        return MOD.build(concept_col(), pose)  # старый стиль creaturesN: build(col, …)
    return MOD.build(pose)


def world_bounds(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def mesh_points(meshes):
    """Вершины мешей (после модификаторов) в мировых координатах при текущем повороте корня."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        mw = o.matrix_world.copy()
        pts.extend(mw @ v.co for v in me.vertices)
        e.to_mesh_clear()
    return pts


def frame_half(cam_data, res, lens, ortho):
    """Половины кадра по x и y: у орто — в стадах, у перспективы — на единицу глубины (как считает Blender)."""
    w, h = res
    fit = cam_data.sensor_fit
    horiz = (w >= h) if fit == "AUTO" else fit == "HORIZONTAL"
    sensor = cam_data.sensor_height if fit == "VERTICAL" else cam_data.sensor_width
    base = ortho / 2.0 if ortho else sensor / 2.0 / lens
    return (base, base * h / w) if horiz else (base * w / h, base)


def frame_extent(pts, eye, axes, half, ortho):
    """Габарит точек в кадре в долях половины кадра: (x0, x1, y0, y1), кадр — от −1 до 1."""
    r, u, b = axes
    hx, hy = half
    x0 = y0 = math.inf
    x1 = y1 = -math.inf
    for p in pts:
        d = p - eye
        x, y = d.dot(r), d.dot(u)
        if not ortho:
            z = max(-d.dot(b), 1e-4)
            x, y = x / z, y / z
        x0, x1, y0, y1 = min(x0, x), max(x1, x), min(y0, y), max(y1, y)
    return x0 / hx, x1 / hx, y0 / hy, y1 / hy


def fit_frame(st, view, eye, target, lens, res, ortho=None, pad=FRAME_PAD):
    """Рамка по настоящему габариту позы (все вершины при текущем повороте), обе оси, поле pad с каждой стороны.

    Кадр, в который существо уже влезает с полем, не меняется. Иначе камера сдвигается параллельно кадру к центру
    габарита и отъезжает назад (у орто — шире масштаб); направление взгляда и объектив прежние, ближе исходного
    камера не подъезжает. Возвращает (eye, target, ortho)."""
    pts = mesh_points(st.meshes)
    eye0, target0 = Vector(eye), Vector(target)
    m = (eye0 - target0).to_track_quat("Z", "Y").to_matrix()
    axes = (m.col[0].copy(), m.col[1].copy(), m.col[2].copy())  # вправо, вверх, назад (от цели к камере)
    r, u, b = axes
    lim = 1.0 - 2.0 * pad

    def fits(ext, tol=1e-3):
        return max(-ext[0], ext[1], -ext[2], ext[3]) <= lim + tol

    half = frame_half(st.cam.data, res, lens, ortho)
    ext = frame_extent(pts, eye0, axes, half, ortho)
    if fits(ext):
        return eye0, target0, ortho
    if ortho:
        hx, hy = half
        shift = r * ((ext[0] + ext[1]) / 2 * hx) + u * ((ext[2] + ext[3]) / 2 * hy)
        grow = max(1.0, (ext[1] - ext[0]) / (2 * lim), (ext[3] - ext[2]) / (2 * lim)) * 1.002
        new = (eye0 + shift, target0 + shift, ortho * grow)
    else:
        kx, ky = half
        dist = (eye0 - target0).length
        t = a = c = 0.0  # отъезд назад и сдвиг вправо и вверх
        for _ in range(30):
            e = eye0 + b * t + r * a + u * c
            ext = frame_extent(pts, e, axes, half, None)
            cx, cy = (ext[0] + ext[1]) / 2, (ext[2] + ext[3]) / 2
            s = max(ext[1] - ext[0], ext[3] - ext[2]) / (2 * lim)
            if abs(cx) < 0.005 and abs(cy) < 0.005 and s <= 1.0 and (s > 0.97 or t == 0.0):
                break
            dd = dist + t
            a += cx * kx * dd
            c += cy * ky * dd
            t = max(0.0, dd * s - dist)
        for _ in range(40):  # страховка: сходимость не дотянула — отъезжаем, пока не влезет
            if fits(frame_extent(pts, eye0 + b * t + r * a + u * c, axes, half, None)):
                break
            t = (dist + t) * 1.04 - dist
        pan = r * a + u * c
        new = (eye0 + b * t + pan, target0 + pan, None)
    ext = frame_extent(pts, new[0], axes, frame_half(st.cam.data, res, lens, new[2]), new[2])
    META["framing"][view] = {"moved": (new[1] - target0).length, "back": (new[0] - new[1]).length
                             - (eye0 - target0).length, "ortho": new[2], "extent": ext}
    log(f"рамка {view}: существо не влезало — сдвиг {(new[1] - target0).length:.2f}, "
        + (f"орто {ortho:.2f} → {new[2]:.2f}" if ortho else f"камера дальше на {META['framing'][view]['back']:.2f}"))
    return new


def mesh_stats(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    verts = faces = tris = 0
    for o in meshes:
        e = o.evaluated_get(dg)
        me = e.to_mesh()
        verts += len(me.vertices)
        faces += len(me.polygons)
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        e.to_mesh_clear()
    return {"mesh_objects": len(meshes), "verts": verts, "faces": faces, "tris": tris}


class Stage:
    """Сцена одной позы: существо на поворотном корне, студия ck, камера."""

    def __init__(self, pose):
        self.pose = pose
        ck.reset_scene()
        res = call_build(pose)
        self.joints, self.eye = norm_result(res)
        self.scene = bpy.context.scene
        self.objs = [o for o in self.scene.objects if o.type not in ("CAMERA", "LIGHT")]
        self.meshes = [o for o in self.objs if o.type == "MESH"]
        if not self.meshes:
            raise RuntimeError(f"build({pose!r}) не создал ни одного меша")
        self.lo, self.hi = world_bounds(self.meshes)
        self.size = max(self.hi - self.lo)
        self.col = concept_col()
        self.cam = ck.studio(self.col, size=max(0.6, self.size / 3.0), bg=SKY)
        ck.engine(self.scene, samples=SAMPLES)
        self.scene.view_settings.exposure = getattr(MOD, "EXPOSURE", 0.0)
        self.rig = bpy.data.objects.new("PilotRig", None)
        self.scene.collection.objects.link(self.rig)
        for o in self.objs:
            if o.parent is None:
                o.parent = self.rig  # корень в начале координат, обратная матрица — единичная
        META["poses"][pose] = {"joints": [(n, p) for n, p in self.joints], "eye": self.eye,
                               "bounds": [self.lo, self.hi]}
        log(f"поза {pose}: мешей {len(self.meshes)}, суставов {len(self.joints)}, "
            f"рост {self.hi.z - self.lo.z:.2f}, глаз {'есть' if self.eye else 'нет'}")

    def spin(self, deg):
        self.rig.rotation_euler = (0.0, 0.0, math.radians(deg))
        bpy.context.view_layer.update()

    def snap(self, view, eye, target, lens=60, res=RES_TURN, ortho=None):
        path = os.path.join(OUT, view + ".png")
        t = time.perf_counter()
        try:
            ck.shot(self.cam, path, Vector(eye), Vector(target), lens, res, ortho)
        except Exception:
            fail(f"кадр {view}")
            return
        META["files"][view] = view + ".png"
        META["render_s"][view] = round(time.perf_counter() - t, 1)
        log(f"кадр {view}: {META['render_s'][view]} с")


def stage_or_none(pose):
    try:
        return Stage(pose)
    except Exception:
        fail(f"build({pose!r})")
        return None


# ── Материалы и меши разметки ─────────────────────────────────────────────────────────────────────────────────


def emissive(name, rgb, strength=2.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    for key in ("Emission Color", "Emission"):
        if key in b.inputs:
            b.inputs[key].default_value = (*rgb, 1)
            break
    b.inputs["Emission Strength"].default_value = strength
    return mat


def flat_black(name="Silhouette"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0, 0, 0, 1)
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return mat


def ghost(name="Ghost", alpha=0.26):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.78, 0.8, 0.86, 1)
    b.inputs["Roughness"].default_value = 0.7
    b.inputs["Alpha"].default_value = alpha
    # Blender 4.2+: surface_render_method; старый blend_method ставим только без него (он перебивает режим)
    tries = [("surface_render_method", "DITHERED")] if hasattr(mat, "surface_render_method") else [
        ("blend_method", "BLEND")]
    for attr, value in tries + [("use_transparent_shadow", True)]:
        try:
            setattr(mat, attr, value)
        except (AttributeError, TypeError):
            pass
    return mat


def override(meshes, mat):
    for o in meshes:
        if not o.material_slots:
            o.data.materials.append(mat)
        for slot in o.material_slots:
            slot.material = mat


def mesh_object(name, bm, mat, col, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def add_sphere(bm, c, r):
    m = Matrix.Translation(c)
    try:
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, radius=r, matrix=m)
    except TypeError:
        bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=9, diameter=r, matrix=m)


def add_rod(bm, p0, p1, r):
    d = p1 - p0
    if d.length < 1e-4:
        return
    m = Matrix.Translation((p0 + p1) / 2) @ d.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    try:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r, radius2=r, depth=d.length, matrix=m)
    except TypeError:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, diameter1=r, diameter2=r, depth=d.length, matrix=m)


# ── Скелет: цепочки суставов по именам ────────────────────────────────────────────────────────────────────────


def parse_joint(name):
    """(семейство leg/arm, уровень 0…3, метка стороны/номера) или None."""
    low = name.lower()
    order = ("arm", "leg") if ("arm" in low or "рук" in low) else ("leg", "arm")  # ArmUpperL — рука, не нога
    for fam in order:
        levels = CHAINS[fam]
        for lvl, words in enumerate(levels):
            for w in words:
                if w in low:
                    tag = re.sub(r"[^0-9a-zа-яё]+", "", low.replace(w, "", 1))
                    return fam, lvl, tag
    return None


def bones(joints):
    """Пары (p0, p1) костей: внутри (семейство, метка) — подряд по уровням; цепочка без верхнего сустава
    цепляется к ближайшему суставу уровнем выше того же семейства (общий «таз» у нескольких ног)."""
    groups, parsed = {}, []
    for name, pos in joints:
        info = parse_joint(name)
        if info:
            fam, lvl, tag = info
            groups.setdefault((fam, tag), []).append((lvl, pos))
            parsed.append((fam, lvl, pos))
    pairs = []
    for (fam, _), items in groups.items():
        items.sort(key=lambda it: it[0])
        for (l0, p0), (l1, p1) in zip(items, items[1:]):
            if l1 > l0:
                pairs.append((p0, p1))
        first_lvl, first_pos = items[0]
        if first_lvl > 0:
            ups = [p for f, l, p in parsed if f == fam and l == first_lvl - 1]
            if ups:
                pairs.append((min(ups, key=lambda p: (p - first_pos).length), first_pos))
    return pairs


def side_color(p0, p1):
    x = (p0.x + p1.x) / 2
    return BONE_LEFT if x > 0.03 else BONE_RIGHT if x < -0.03 else BONE_MID


def skeleton_overlay(st):
    """Тело — полупрозрачное серое, суставы — шары (колени и локти красные), кости — бруски по сторонам."""
    override(st.meshes, ghost())
    r = max(0.045, 0.022 * st.size)
    groups = {"BonesL": (BONE_LEFT, bmesh.new()), "BonesR": (BONE_RIGHT, bmesh.new()),
              "BonesM": (BONE_MID, bmesh.new()), "Knees": (JOINT_KNEE, bmesh.new()),
              "Joints": (JOINT_OTHER, bmesh.new())}
    by_color = {BONE_LEFT: "BonesL", BONE_RIGHT: "BonesR", BONE_MID: "BonesM"}
    for p0, p1 in bones(st.joints):
        add_rod(groups[by_color[side_color(p0, p1)]][1], p0, p1, r * 0.45)
    knees = 0
    for name, pos in st.joints:
        info = parse_joint(name)
        is_knee = bool(info and info[1] == KNEE_LEVEL)
        knees += is_knee
        add_sphere(groups["Knees" if is_knee else "Joints"][1], pos, r * (1.35 if is_knee else 1.0))
    for key, (rgb, bm) in groups.items():
        if len(bm.verts):
            mesh_object("Skel" + key, bm, emissive("Skel" + key, rgb, 3.0), st.col, st.rig)
        else:
            bm.free()
    return knees


# ── Фигура игрока и пол в клетку ──────────────────────────────────────────────────────────────────────────────


def player_figure(col, x):
    """Серая блочная фигура ростом PLAYER_H (пропорции R15: ноги 2, торс 1.75, голова 1.15)."""
    a = ck.new_art("PlayerRef")
    a.paint("ref", "9AA0B4")
    a.paint("refdark", "6B7186")
    for s in (1, -1):
        a.box("refdark", x + s * 0.5 - 0.45, x + s * 0.5 + 0.45, -0.45, 0.45, 0.0, 2.0)
        a.box("ref", x + s * 1.25 - 0.24, x + s * 1.25 + 0.24, -0.45, 0.45, 2.0, 3.7)
    a.box("ref", x - 1.0, x + 1.0, -0.5, 0.5, 2.0, 3.75)
    a.box("ref", x - 0.58, x + 0.58, -0.58, 0.58, 3.85, PLAYER_H)
    return ck.finish(a, col)


def checker_floor(col, cell=2.0):
    me = bpy.data.meshes.new("PovFloor")
    me.from_pydata([(-120, -160, 0.01), (120, -160, 0.01), (120, 8, 0.01), (-120, 8, 0.01)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new("PovChecker")
    mat.use_nodes = True
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.8
    tc = nt.nodes.new("ShaderNodeTexCoord")
    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 1.0 / cell  # клетка cell × cell стадов (как плитки пола в игре)
    chk.inputs["Color1"].default_value = (0.32, 0.34, 0.4, 1)
    chk.inputs["Color2"].default_value = (0.2, 0.22, 0.27, 1)
    nt.links.new(tc.outputs["Object"], chk.inputs["Vector"])
    nt.links.new(chk.outputs["Color"], b.inputs["Base Color"])
    me.materials.append(mat)
    col.objects.link(bpy.data.objects.new("PovFloor", me))


# ── Виды ──────────────────────────────────────────────────────────────────────────────────────────────────────


def idle_views():
    st = stage_or_none("idle")
    if st is None:
        return None
    lo, hi = st.lo, st.hi
    h, size = hi.z - lo.z, st.size
    META["size"] = {"height": h, "width_x": hi.x - lo.x, "length_y": hi.y - lo.y, "min_z": lo.z}
    try:
        META["counts"] = mesh_stats(st.meshes)
        log("счётчики:", META["counts"])
    except Exception:
        fail("счётчики")
    check_contract(st)
    # 1) разворот
    cz = (lo.z + hi.z) / 2
    dist = 1.95 * size + 1.0
    for view, angle in (("idle_front", 0), ("idle_34", -35), ("idle_side", -90), ("idle_back", 180),
                        ("idle_34back", -145)):
        st.spin(angle)
        eye, target, _ = fit_frame(st, view, (0, -dist, cz + 0.22 * size), (0, 0, cz), 60, RES_TURN)
        st.snap(view, eye, target, 60, RES_TURN)
    st.spin(0)
    # 2) морда спереди чуть сверху
    try:
        # FACE_AT модуля — центр морды для кадра face, если eye (точка POV) от неё далеко (повёрнутая шея)
        face_at = getattr(MOD, "FACE_AT", None)
        e = (vec3(face_at) if face_at is not None else None) or st.eye or Vector(
            ((lo.x + hi.x) / 2, lo.y, hi.z - 0.2 * h))
        frame = min(max(0.42 * h, 1.1), 2.4)
        d = frame * 85 / 36
        up = math.radians(18)
        st.snap("face", (e.x, e.y - d * math.cos(up), e.z + d * math.sin(up)), (e.x, e.y, e.z - 0.1 * frame), 85,
                RES_FACE)
    except Exception:
        fail("кадр face")
    # 3) рост рядом с игроком (ортографически, чтобы высоты сравнивались честно)
    try:
        st.spin(-25)
        clo, chi = world_bounds(st.meshes)
        fx = chi.x + 1.0 + 1.5
        fig = player_figure(st.col, fx)
        left, right = clo.x - 0.6, fx + 2.1
        top = max(chi.z, PLAYER_H) + 0.6
        cx, czs = (left + right) / 2, top / 2 - 0.15
        ortho = max(right - left, (top + 0.3) * RES_SCALE[0] / RES_SCALE[1]) * 1.04
        st.snap("scale", (cx, -CAM_D, czs + CAM_D * math.tan(TILT)), (cx, 0, czs), 50, RES_SCALE, ortho=ortho)
        bpy.data.objects.remove(fig, do_unlink=True)
        st.spin(0)
    except Exception:
        fail("кадр scale")
    # силуэт чёрной заливкой: белый фон, без пола
    try:
        override(st.meshes, flat_black())
        floor = bpy.data.objects.get("Floor")
        if floor:
            floor.hide_render = True
        bg = next(n for n in st.scene.world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs["Color"].default_value = (1, 1, 1, 1)
        bg.inputs["Strength"].default_value = 1.0
        st.scene.view_settings.exposure = 0.0
        ck.engine(st.scene, samples=4)
        for view, angle in (("sil_front", 0), ("sil_side", -90), ("sil_back", 180)):
            st.spin(angle)
            eye, target, _ = fit_frame(st, view, (0, -dist, cz), (0, 0, cz), 60, RES_SIL)
            st.snap(view, eye, target, 60, RES_SIL)
    except Exception:
        fail("силуэты")
    return {"lo": lo.copy(), "hi": hi.copy(), "size": size}


def side_frame(st, idle):
    """Ортографический вид сбоку одного масштаба для обеих поз бега (по габариту покоя с запасом); если поза
    вылезает за кадр с полем FRAME_PAD — рамка по её настоящему габариту (fit_frame)."""
    st.spin(-90)  # левый бок (+x) к камере, морда влево
    lo, hi = world_bounds(st.meshes)
    if idle:
        ilo, ihi = idle["lo"], idle["hi"]
        span_x = max(ihi.y - ilo.y, hi.x - lo.x) * 1.45 + 0.6  # после поворота длина модели (y) идёт по x
        cx = (ilo.y + ihi.y) / 2
        top = max(ihi.z, hi.z)
    else:
        span_x = (hi.x - lo.x) * 1.45 + 0.6
        cx = (lo.x + hi.x) / 2
        top = hi.z
    span_z = top * 1.25 + 0.4
    ortho = max(span_x, span_z * RES_SIDE[0] / RES_SIDE[1])
    cz = span_z / 2 - 0.25
    return fit_frame(st, st.pose, (cx, -CAM_D, cz + CAM_D * math.tan(TILT)), (cx, 0, cz), 50, RES_SIDE, ortho)


def run_views(pose, idle):
    st = stage_or_none(pose)
    if st is None:
        return
    suffix = pose.split("_")[1]
    try:
        eye, target, ortho = side_frame(st, idle)
    except Exception:
        fail(f"рамка {pose}")
        return
    st.snap(pose, eye, target, 50, RES_SIDE, ortho=ortho)
    view = "skeleton_" + suffix
    if not st.joints:
        META["warnings"].append(f"{pose}: build не вернул joints — скелет не нарисован")
        return
    try:
        knees = skeleton_overlay(st)
        META["poses"][pose]["knees"] = knees
        st.snap(view, eye, target, 50, RES_SIDE, ortho=ortho)
    except Exception:
        fail(f"кадр {view}")


def pov_view():
    st = stage_or_none("pov")
    if st is None:
        return
    try:
        checker_floor(st.col)
        e = st.eye
        if e is None:
            e = Vector(((st.lo.x + st.hi.x) / 2, st.lo.y + 0.1, st.lo.z + 0.85 * (st.hi.z - st.lo.z)))
            META["warnings"].append("pov: build не вернул eye — камера поставлена на 85 % роста у морды")
        # модуль может задать свой наклон и объектив (POV_PITCH, POV_LENS); по умолчанию 15° вниз, 24 мм
        down = math.radians(float(getattr(MOD, "POV_PITCH", 15)))
        lens = float(getattr(MOD, "POV_LENS", 24))
        fwd = Vector((0, -math.cos(down), -math.sin(down)))
        st.cam.data.clip_start = 0.02
        st.snap("pov", e + fwd * 0.02, e + fwd * 10, lens, RES_POV)
    except Exception:
        fail("кадр pov")


def gag_views():
    """Поза gag (такт тишины перед раскрытием) спереди, в 3/4 и сбоку — как разворот покоя; рост позы — в meta."""
    if "gag" not in (getattr(MOD, "POSES", None) or {}):
        return
    st = stage_or_none("gag")
    if st is None:
        return
    lo, hi = st.lo, st.hi
    h = hi.z - lo.z
    META["size_gag"] = {"height": h, "width_x": hi.x - lo.x, "length_y": hi.y - lo.y, "min_z": lo.z}
    top = 7.0 if META.get("RARITY") == "Legendary" else 4.5  # D99: Legendary — до 7
    if h > top:
        META["warnings"].append(f"gag: рост {h:.2f} больше {top:g} (договор)")
    cz = (lo.z + hi.z) / 2
    dist = 1.95 * st.size + 1.0
    for view, angle in GAG_VIEWS:
        st.spin(angle)
        eye, target, _ = fit_frame(st, view, (0, -dist, cz + 0.22 * st.size), (0, 0, cz), 60, RES_TURN)
        st.snap(view, eye, target, 60, RES_TURN)
    st.spin(0)


# ── Проверки договора (предупреждения на лист, не ошибки) ─────────────────────────────────────────────────────


def check_contract(st):
    w = META["warnings"]
    h = st.hi.z - st.lo.z
    top = 7.0 if META.get("RARITY") == "Legendary" else 4.5  # D99: Legendary — до 7
    if not 2.5 <= h <= top:
        w.append(f"рост {h:.2f} вне 2.5…{top:g} (договор), в игре предел 5.5")
    if abs(st.lo.z) > 0.05:
        w.append(f"низ модели на z = {st.lo.z:.2f}, а не на 0")
    pad = 7.5 if top > 4.5 else 3.7  # Legendary: длина — до ширины показа (Throw.Show.MonsterWidth)
    if max(st.hi.x - st.lo.x, st.hi.y - st.lo.y) > pad:
        w.append(f"площадка {st.hi.x - st.lo.x:.2f} × {st.hi.y - st.lo.y:.2f} больше {pad:.1f} × {pad:.1f} (бюджет D78)")
    if len(st.meshes) < 3:
        w.append(f"мешей {len(st.meshes)} — ноги, похоже, не отдельными частями по сегментам")
    if not st.joints:
        w.append("idle: нет joints")
    else:
        kinds = [parse_joint(n) for n, _ in st.joints]
        if not any(k and k[1] == KNEE_LEVEL and k[0] == "leg" for k in kinds):
            w.append("среди joints нет колена (knee) — по D78 у каждой ноги колено")
        unknown = [n for (n, _), k in zip(st.joints, kinds) if k is None]
        if unknown:
            w.append("имена суставов не распознаны (без костей): " + ", ".join(unknown[:8]))
    if st.eye is None:
        w.append("idle: нет eye (EyeCam)")
    elif not all(st.lo[i] - 0.3 <= st.eye[i] <= st.hi[i] + 0.3 for i in range(3)):
        w.append("eye вне габарита модели")


# ── Запуск ────────────────────────────────────────────────────────────────────────────────────────────────────


def main():
    log(f"{ID} ({META['NAME_RU']}) → {OUT}")
    idle = None
    try:
        idle = idle_views()
    except Exception:
        fail("idle")
    write_meta()
    for pose in ("run_a", "run_b"):
        try:
            run_views(pose, idle)
        except Exception:
            fail(pose)
        write_meta()
    try:
        pov_view()
    except Exception:
        fail("pov")
    write_meta()
    try:
        gag_views()
    except Exception:
        fail("gag")
    write_meta()
    views = VIEWS + (tuple(v for v, _ in GAG_VIEWS) if "gag" in (getattr(MOD, "POSES", None) or {}) else ())
    missing = [v for v in views if v not in META["files"]]
    log(f"готово за {META['total_s']} с; кадров {len(META['files'])}/{len(views)}"
        + (f"; нет: {', '.join(missing)}" if missing else "") + f"; ошибок {len(META['errors'])}, "
        f"предупреждений {len(META['warnings'])}")
    for line in META["warnings"]:
        log("предупреждение:", line)


main()
print("DONE", ID, OUT, flush=True)
