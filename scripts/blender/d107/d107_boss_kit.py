"""D107 · общие инструменты существ «методом боссов» (вынесены из z3_ceratops_boss.py; первый вид на них — жаба).

Что делает: сборка по листу владельца в пикселях листа. setup() задаёт масштаб и начало координат, V(x, y, z) переводит
(отступ от середины на виде спереди, столбец вида сбоку, строка листа) в студы: морда в −y, земля — строка GROUND.
H / M / B / tube — гранёные блоки; decal — накладка по контуру прямо с листа (вид спереди, сбоку или сзади): точки
проецируются на грань детали под ней; turntable — поворот камеры вместо модели (контуры D39 — в мировых осях);
run() — проверки (разрывы, вывернутые и совпадающие грани, бюджет) и кадры.
Окружение: D107_MOOD=stern — суровое лицо; D107_CHECK=1 — только проверки; D107_SIL=1 — силуэты; D107_TRIS=1 — разбивка
треугольников; D107_NOCULL=1 — без удаления невидимых граней.
Зависит от: art_style.py, z3_kirin_boss.py (hull, loose_parts, cull), Blender (bmesh, mathutils).
"""

import json
import math
import os
import re
import sys
from collections import Counter

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.dirname(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import art_style as S  # noqa: E402
import z3_kirin_boss as _K  # noqa: E402
from z3_kirin_boss import SIDES, hull, loose_parts  # noqa: E402,F401

STERN = os.environ.get("D107_MOOD", "kind") == "stern"
BUDGET = 6500
CFG = {"K": 0.012, "CY": 0.0, "GROUND": 0.0, "YK": 1.0}  # YK — растяжка вдоль тела


def drop_inner(obj, a, step=0.08, kmax=24):
    """Треугольники, закрытые деталями той же подвижной части вплотную: каждая точка пробной сетки (та же, что у лучей
    cull) лежит внутри какой-нибудь выпуклой детали, значит луч из неё не выйдет. Быстрый отбор перед лучами: без него
    у змеи с кольцами поиск невидимых граней идёт минутами."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    tag = bm.faces.layers.int.new("group")
    names = sorted(set(a.face_groups))
    for f, g in zip(bm.faces, a.face_groups):
        f[tag] = names.index(g)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    faces, pts, own = list(bm.faces), [], []
    for i, f in enumerate(faces):
        q = np.array([v.co[:] for v in f.verts])
        k = min(kmax, max(6, math.ceil(max(np.linalg.norm(q - np.roll(q, 1, axis=0), axis=1)) / step)))
        w = np.array([(u / k, v / k, (k - u - v) / k) for u in range(k + 1) for v in range(k + 1 - u)])
        pts.append((w @ q) * 0.98 + q.mean(axis=0) * 0.02 + np.array(f.normal[:]) * 0.0015)
        own.append(np.full(len(w), i))
    pts, own = np.concatenate(pts), np.concatenate(own)
    grp = np.array([f[tag] for f in faces])[own]
    hidden = np.zeros(len(pts), bool)
    for _, _, solid, g in a.parts:
        if solid is None or g not in names:
            continue
        m = np.array(solid.inv)
        idx = np.nonzero(~hidden & (grp == names.index(g)))[0]
        loc = pts[idx] @ m[:3, :3].T + m[:3, 3]
        for n, d in solid.planes:
            keep = loc @ np.array(n[:]) < d - 1e-5
            idx, loc = idx[keep], loc[keep]
            if not len(idx):
                break
        hidden[idx] = True
    seen = np.zeros(len(faces), bool)
    seen[own[~hidden]] = True
    bmesh.ops.delete(bm, geom=[f for f, k in zip(faces, seen) if not k], context="FACES")
    a.face_groups = [names[f[tag]] for f in bm.faces]
    bm.faces.layers.int.remove(tag)
    bm.to_mesh(me)
    bm.free()


def cull(obj, a):
    """Удаление невидимых граней, сетка проб реже, чем у кирина: у шляпки и брюха грани большие (иначе минуты счёта)."""
    drop_inner(obj, a)
    _K.cull(obj, a, step=0.08, kmax=24)


def setup(k, cy, ground):
    CFG.update(K=k, CY=cy, GROUND=ground)


def px(v):
    """Пиксели листа → студы."""
    return v * CFG["K"]


def V(x, y, z):
    return Vector((x, (y - CFG["CY"]) * CFG["YK"], CFG["GROUND"] - z)) * CFG["K"]


def H(a, key, pts, s=1, bevel=0.0):
    """Гранёный блок по точкам; s = −1 — правая сторона."""
    hull(a, key, [V(s * x, y, z) for x, y, z in pts], bevel)


def M(a, key, pts, bevel=0.0):
    """Блок на середине: точки заданы для левой стороны, правые — зеркало."""
    hull(a, key, [V(k * x, y, z) for x, y, z in pts for k in (1, -1)], bevel)


def B(a, key, x0, x1, y0, y1, z0, z1, s=1, bevel=0.0):
    p, q = V(s * x0, y0, z1), V(s * x1, y1, z0)
    a.box(key, p.x, q.x, p.y, q.y, p.z, q.z, bevel=bevel)


def ring(p, d, w, h, up=(0, 0, 1), six=False):
    """Углы сечения w × h поперёк направления d: четыре или шесть (ребро сверху и снизу)."""
    d = Vector(d).normalized()
    u = d.cross(Vector(up)).normalized()
    v = u.cross(d)
    return [p + u * i * w / 2 + v * j * h / 2 for i, j in
            (((1, 0.5), (0, 1.12), (-1, 0.5), (-1, -0.5), (0, -1.12), (1, -0.5)) if six else ((1, 1), (-1, 1), (-1, -1), (1, -1)))]


def tube(a, keys, pts, ws, hs=None, s=1, up=(0, 0, 1), step=1.0, six=False):
    """Изогнутый брус по точкам: общие сечения на изломах, без щелей. step < 1 — следующее звено чуть тоньше."""
    hs = hs or ws
    p = [V(s * x, y, z) for x, y, z in pts]
    n = len(p)
    keys = [keys] * (n - 1) if isinstance(keys, str) else keys
    rings = [(p[i], p[min(i + 1, n - 1)] - p[max(i - 1, 0)], px(ws[i]), px(hs[i])) for i in range(n)]
    for i in range(n - 1):
        q0, d0, w0, h0 = rings[i]
        k = step if i else 1.0
        hull(a, keys[i], ring(q0, d0, w0 * k, h0 * k, up, six) + ring(*rings[i + 1], up, six))


def sec(y, *pts):
    """Сечение: пары (полуширина, строка) сверху вниз."""
    return [(x, y, z) for x, z in pts]


def lap(a, p, q, key="plate", dark="dark"):
    """Плита от сечения p к сечению q и тёмная прослойка под её задним краем."""
    M(a, key, p + q)
    M(a, dark, [(x * 0.9, y - 6, z + 3) for x, y, z in q] + [(x * 0.9, y + 4, z + 4) for x, y, z in q])


# ── накладки по контуру листа ─────────────────────────────────────────────────────────────────────────────────
VIEWS = {"front": Vector((0, 1, 0)), "back": Vector((0, -1, 0)), "side": Vector((-1, 0, 0)), "top": Vector((0, 0, -1))}


def _ray(view, s, u, v):
    """Луч вида: front/back — (отступ от середины, строка), side — (столбец, строка), top — (отступ, столбец)."""
    if view == "side":
        return V(0, u, v) + Vector((s * 50, 0, 0)), Vector((-s, 0, 0))
    if view == "top":
        return V(s * u, v, CFG["GROUND"]) + Vector((0, 0, 50)), VIEWS[view]
    return V(s * u, CFG["CY"], v) - VIEWS[view] * 50, VIEWS[view]


def decal(a, key, view, pts, d=1.5, s=1, top=1.0, sink=3.0, flat=True, on=None):
    """Плоская накладка толщиной d: контур pts — с листа, ложится на ближнюю к зрителю деталь той же группы.
    top < 1 — верх уже низа (скошенный бугорок); flat=False — каждая точка на своей грани; on — только эти ключи."""
    c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
    best = None
    for bm, k, _, grp in a.parts:
        if grp != a.group or (on and k not in on):
            continue
        tree = BVHTree.FromBMesh(bm)
        o, r = _ray(view, s, *c)
        hit = tree.ray_cast(o, r)
        if hit[0] is not None and (best is None or hit[3] < best[3]):
            best = (hit[0], hit[1], tree, hit[3])
    if best is None:
        print("D107_DECAL_MISS", key, view, s, [round(v) for v in c])
        return
    c0, n, tree, _ = best
    n = -n if n.dot(_ray(view, s, *c)[1]) > 0 else n
    if n.dot(_ray(view, s, *c)[1]) > -0.35:  # грань почти вдоль взгляда: контур растянулся бы в полосу
        print("D107_DECAL_OBLIQUE", key, view, s, [round(v) for v in c])
        return
    base = []
    for p in pts:
        o, r = _ray(view, s, *p)
        hit = tree.ray_cast(o, r) if not flat else (None,)
        base.append(hit[0] if hit[0] is not None else o + r * ((c0 - o).dot(n) / r.dot(n)))
    m = sum(base, Vector()) / len(base)
    hull(a, key, [p - n * px(sink) for p in base] + [m + (p - m) * top + n * px(d) for p in base])


def box2(u0, u1, v0, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


# ── кадры и проверки ──────────────────────────────────────────────────────────────────────────────────────────
def turntable(prev):
    """Пустышка, к которой привязаны камера, свет и фон: поворот на −угол — то же, что поворот модели на угол."""
    e = bpy.data.objects.new("Turn", None)
    bpy.context.scene.collection.objects.link(e)
    for o in [prev.cam, bpy.data.objects["Floor"]] + [light for light, _ in prev.lights]:
        o.parent = e
    return e


def views(prev, out, center, size, head, head_d=6.2, obraz=(-47, 0.75)):
    """center — точка прицела, size — охват кадра в студах, head — середина лица."""
    t = turntable(prev)
    c, d = center, size * 2.2
    for name, ang, elev in (("obraz", *obraz), ("q34", -38, 0.32), ("side", -90, 0.05), ("front", 0, 0.05), ("back", 180, 0.1),
                            ("back34", 145, 0.4)):
        t.rotation_euler = (0, 0, -math.radians(ang))
        prev.shot(os.path.join(out, f"{name}.png"), (0, -d, c.z + elev * size), (0, 0, c.z), 60, (1000, 1000))
    t.rotation_euler = (0, 0, math.radians(90))
    prev.shot(os.path.join(out, "top.png"), (0, -0.01, c.z + d), (0, 0, c.z), 60, (1000, 1000))
    t.rotation_euler = (0, 0, math.radians(40))
    prev.shot(os.path.join(out, "game.png"), (0, -26, c.z + 11), (0, 0, c.z), 35, (960, 540))
    for name, ang in (("face_front", 0), ("face_q34", -40), ("face_side", -90)):
        hc = Matrix.Rotation(math.radians(ang), 4, "Z") @ head
        t.rotation_euler = (0, 0, -math.radians(ang))
        prev.shot(os.path.join(out, f"{name}.png"), hc + Vector((0, -head_d, 0.5)), hc, 60, (1000, 900))
    t.rotation_euler = (0, 0, 0)


def check(a, obj):
    """Печатает разрывы, вывернутые и совпадающие грани, бюджет; возвращает сводку."""
    st = a.stats
    cop = st["coplanar"] if isinstance(st["coplanar"], int) else len(st["coplanar"])
    print(f"D107_BOSS tris {st['tris']} parts {st['parts']} flipped {st['flipped']} coplanar {cop} "
          f"budget {'OK' if st['tris'] <= BUDGET else 'OVER'}")
    if cop and not isinstance(st["coplanar"], int):
        for line in st["coplanar"][:30]:
            m = re.search(r"детали (\d+)/(\d+)", line)
            p, q = a.parts[int(m.group(1))], a.parts[int(m.group(2))]
            print("D107_COPLANAR", p[1], p[3], "/", q[1], q[3], line[:90])
    if os.environ.get("D107_TRIS"):
        keys, by_key, by_grp = list(a.colors), Counter(), Counter()
        for t in obj.data.loop_triangles:
            by_key[keys[obj.data.polygons[t.polygon_index].material_index]] += 1
            by_grp[a.face_groups[t.polygon_index]] += 1
        print("D107_TRIS_KEYS", by_key.most_common())
        print("D107_TRIS_GROUPS", by_grp.most_common())
    lo, hi = S.bounds(obj)
    print(f"D107_BOSS size {tuple(round(v, 2) for v in (hi - lo))}")
    return lo, hi


def run(mod, name):
    """Точка входа скрипта вида: mod — его модуль (build, views, GLOW)."""
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out = os.path.abspath(argv[0]) if argv else os.path.join(os.getcwd(), name)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    a = mod.build()
    for i, (bm, key, solid, grp) in enumerate(a.parts):
        for f in bm.faces if solid is not None else ():
            c = f.calc_center_median()
            if max(f.normal.dot(v.co - c) for v in bm.verts) > 1e-4:
                print("D107_FLIPPED", i, key, grp, tuple(round(v, 2) for v in c))
                break
    floats = getattr(mod, "FLOAT", ())  # части, парящие намеренно (островки, светлячки): отдельно от тела — не разрыв
    loose = [row for row in loose_parts(a) if not any(g in row for g in floats)]
    print("D107_GAPS_OK" if not loose else f"D107_GAPS_BAD {len(loose)}")
    for row in loose[:20]:
        print("D107_LOOSE", *row)
    obj = a.build(col)
    if not os.environ.get("D107_NOCULL"):
        cull(obj, a)
    lo, hi = check(a, obj)
    if os.environ.get("D107_CHECK"):
        return
    emit = getattr(mod, "EMIT", {})
    for i, key in enumerate(a.colors):  # светящиеся места (в игре — карта свечения); сила в кадре — EMIT вида
        if key in mod.GLOW:
            nt = a.materials[i].node_tree
            next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = emit.get(key, 0.6)
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58  # карта — в цветах листа; темнее только кадр (÷1,5), не палитра
    if os.environ.get("D107_SIL"):
        black = bpy.data.materials.new("Sil")
        black.use_nodes = True
        nt = black.node_tree
        nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (0, 0, 0, 1)
        nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs["Surface"])
        for i in range(len(obj.data.materials)):
            obj.data.materials[i] = black
        bpy.data.objects["Floor"].hide_render = True
        bg = next(nd for nd in bpy.context.scene.world.node_tree.nodes if nd.type == "BACKGROUND")
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (1, 1, 1, 1), 1.0
        c, size = (lo + hi) / 2, max(hi - lo)
        for view, ang in (("sil_front", 0), ("sil_side", -90), ("sil_back", 180)):
            obj.rotation_euler = (0, 0, math.radians(ang))
            prev.shot(os.path.join(out, f"{view}.png"), (0, -2.2 * size, c.z), (0, 0, c.z), 60, (700, 700))
        return
    mod.views(prev, obj, out)
    with open(os.path.join(out, "stats.json"), "w", encoding="utf-8") as f:
        json.dump({"tris": a.stats["tris"], "parts": a.stats["parts"], "stern": STERN}, f)
