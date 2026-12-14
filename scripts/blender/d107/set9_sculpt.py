"""set9 — лепка зверей в живом Blender (владелец 2026-12-14: «делай в блендере!!!»): общие инструменты.

Что делает: строит зверя в открытом Blender владельца (через MCP), а не в фоне: подложки листа set9 по видам
(картинки-пустышки спереди, сбоку, сзади в масштабе 1 пиксель = 0.1 стада), гладкие массы по принятому скелету
(лофт тела, трубки лап и хобота), пряди меха с острым концом, кристаллы-призмы, сплавление масс в одну «глину»
(воксельный ремеш + сглаживание — без швов и граней), материалы глины, вид в окне и рендеры видов ровно по рамкам
листа (для наложения `set9_volume_sheet.py --sub sculpt`).
От чего зависит: set9_skeletons (суставы, рамки видов); рисунки подложек `assets/concepts/monsters/set9/<вид>/ref_*.png`.
Запуск в живом Blender: exec(open(<путь к set9_sculpt_<вид>.py>).read()).
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = r"C:\Users\uzhgb\snatch-it"
D107 = os.path.join(ROOT, "scripts", "blender", "d107")
if D107 not in sys.path:
    sys.path.insert(0, D107)
import set9_skeletons as S  # noqa: E402

OUT = os.path.join(ROOT, "assets", "concepts", "monsters", "set9")
UP = 3  # рендер вида — ×3 к пикселям листа, как в set9_volume_blend

# цвета глины для Workbench и окна (серый этап — оттенки только разделяют части)
MATS = {
    "clay": (0.74, 0.74, 0.76, 1), "tusk": (0.90, 0.90, 0.88, 1), "ice": (0.80, 0.85, 0.89, 1),
    "eye": (0.06, 0.06, 0.07, 1), "nail": (0.88, 0.87, 0.84, 1), "ground": (0.42, 0.45, 0.50, 1),
}


def V(x, y, z):
    return Vector((x, y, z))


def creature(slug):
    return next(c for c in S.CREATURES if c["slug"] == slug)


def joints(slug):
    return {k: Vector(v) for k, v in S.resolved(creature(slug)).items()}


# --- сцена ---------------------------------------------------------------------------------------------------------


def collection(slug):
    """Коллекция зверя: старые объекты в ней удаляются (скрипт строит всё заново)."""
    name = "set9_" + slug
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    for ob in list(col.objects):
        data = ob.data
        bpy.data.objects.remove(ob, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
    return col


def material(key):
    name = "set9_" + key
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = MATS[key]
    m.use_nodes = True
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = MATS[key]
        bsdf.inputs["Roughness"].default_value = 0.55
    m.roughness = 0.55
    return m


def ref_images(slug, col):
    """Подложки листа по видам: пустышки-картинки в плоскостях за зверем, 1 пиксель = 0.1 стада, ось зверя и земля
    совпадают с рамками видов листа. Видны только в ортогональных видах (как у моделлера)."""
    cr = creature(slug)
    r90 = math.radians(90)
    for view in ("side", "front", "back"):
        cfg = cr["views"][view]
        x0, y0, x1, y1 = cfg["box"]
        w, h = (x1 - x0) * S.K, (y1 - y0) * S.K
        hc = ((x0 + x1) / 2 - cfg["cx"]) * S.K
        zc = (cfg["ground"] - (y0 + y1) / 2) * S.K
        path = os.path.join(OUT, slug, "ref_" + view + ".png")
        img = bpy.data.images.load(path, check_existing=True)
        ob = bpy.data.objects.new("ref_" + view, None)
        ob.empty_display_type = "IMAGE"
        ob.data = img
        ob.empty_display_size = max(w, h)
        ob.empty_image_offset = (-0.5, -0.5)
        ob.color[3] = 0.55
        ob.use_empty_image_alpha = True
        ob.show_empty_image_perspective = False
        ob.show_empty_image_orthographic = True
        ob.empty_image_depth = "BACK"
        if view == "side":  # камера с +x смотрит на −x: право кадра = +y
            ob.location, ob.rotation_euler = (-25, hc, zc), (r90, 0, r90)
        elif view == "front":  # камера с −y: право кадра = +x
            ob.location, ob.rotation_euler = (hc, 30, zc), (r90, 0, 0)
        else:  # сзади: камера с +y, право кадра = −x
            ob.location, ob.rotation_euler = (-hc, -30, zc), (r90, 0, math.radians(180))
        ob.hide_render = True
        col.objects.link(ob)


# --- геометрия -----------------------------------------------------------------------------------------------------


class Geo:
    """Набор вершин и граней одного объекта."""

    def __init__(self):
        self.v, self.f = [], []

    def ring_loft(self, rings, cap0=True, cap1=True):
        """Соединить кольца одинаковой длины лентами; концы — веером к центру."""
        n = len(rings[0])
        base = len(self.v)
        for r in rings:
            self.v += [Vector(p) for p in r]
        for i in range(len(rings) - 1):
            a, b = base + i * n, base + (i + 1) * n
            for k in range(n):
                self.f.append((a + k, a + (k + 1) % n, b + (k + 1) % n, b + k))
        for cap, idx, rev in ((cap0, 0, True), (cap1, len(rings) - 1, False)):
            if not cap:
                continue
            c = sum(rings[idx], Vector()) / n
            ci = len(self.v)
            self.v.append(c)
            o = base + idx * n
            for k in range(n):
                f = (o + k, o + (k + 1) % n, ci)
                self.f.append(tuple(reversed(f)) if rev else f)

    def obj(self, name, col, mat, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        me.validate()
        me.update()
        for p in me.polygons:
            p.use_smooth = smooth
        me.materials.append(material(mat))
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        return ob


def superellipse(c, u, w, ru, rw, n, p=2.0, phase=0.0):
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + phase
        ca, sa = math.cos(a), math.sin(a)
        pts.append(c + u * (ru * math.copysign(abs(ca) ** (2 / p), ca)) + w * (rw * math.copysign(abs(sa) ** (2 / p), sa)))
    return pts


def loft(g, rows, axis="y", n=40, p=2.2, cap0=True, cap1=True, dense=3):
    """Лофт по рядам (центр, полуось u, полуось w): ось y → u = x, w = z; ось z → u = x, w = y.
    Между рядами — dense промежуточных колец (Catmull-Rom), чтобы силуэт был плавным."""
    u, w = (V(1, 0, 0), V(0, 0, 1)) if axis == "y" else (V(1, 0, 0), V(0, 1, 0))
    cs = smooth([r[0] for r in rows], dense)
    rus = smooth([V(r[1], 0, 0) for r in rows], dense)
    rws = smooth([V(r[2], 0, 0) for r in rows], dense)
    rings = [superellipse(c, u, w, max(a.x, 0.05), max(b.x, 0.05), n, p) for c, a, b in zip(cs, rus, rws)]
    g.ring_loft(rings, cap0, cap1)


def smooth(pts, k=3):
    """Плавная кривая через точки (Catmull-Rom), k−1 промежуточных между соседними."""
    pts = [Vector(p) for p in pts]
    if len(pts) < 2 or k <= 1:
        return pts
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for m in range(k):
            t = m / k
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(pts[-1])
    return out


def resample(pts, step):
    """Точки по кривой через равный шаг длины."""
    d = [0.0]
    for a, b in zip(pts, pts[1:]):
        d.append(d[-1] + (b - a).length)
    L = d[-1]
    n = max(2, int(L / step) + 1)
    out, j = [], 0
    for i in range(n):
        s = L * i / (n - 1)
        while j < len(d) - 2 and d[j + 1] < s:
            j += 1
        t = (s - d[j]) / max(d[j + 1] - d[j], 1e-9)
        out.append(pts[j].lerp(pts[j + 1], t))
    return out, L


def tube(g, pts, radii, n=24, step=0.25, flat=1.0, ref=(0, 0, 1), cap0=True, cap1=True, rfun=None):
    """Трубка по плавной кривой через pts: радиус — по radii (в точках pts, между ними линейно по длине);
    flat — сплющивание по второй оси; rfun(s, L) — множитель радиуса (кольца на хоботе)."""
    pts = [Vector(p) for p in pts]
    seg = [0.0]
    for a, b in zip(pts, pts[1:]):
        seg.append(seg[-1] + (b - a).length)
    curve = smooth(pts, 6)
    path, L = resample(curve, step)
    # радиус в точке пути — по доле длины между суставами
    def rad(s):
        x = s / L * seg[-1]
        for i in range(len(seg) - 1):
            if x <= seg[i + 1] or i == len(seg) - 2:
                t = (x - seg[i]) / max(seg[i + 1] - seg[i], 1e-9)
                return radii[i] + (radii[i + 1] - radii[i]) * min(max(t, 0), 1)
        return radii[-1]
    rings = []
    u = None
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if u is None:
            u = Vector(ref).cross(t)
            if u.length < 1e-4:
                u = V(1, 0, 0).cross(t)
            u.normalize()
        else:
            u = (u - t * u.dot(t)).normalized()
        w = t.cross(u)
        s = L * i / (len(path) - 1)
        r = rad(s) * (rfun(s, L) if rfun else 1.0)
        rings.append(superellipse(p, u, w, r, r * flat, n))
    g.ring_loft(rings, cap0, cap1)
    return path


def ellipsoid(g, c, a, b, h, n=24, rot=None):
    """Эллипсоид: полуоси a (x), b (y), h (z), rot — Matrix 3×3 поворота."""
    rows = []
    m = rot or Matrix.Identity(3)
    for i in range(1, n // 2):
        th = math.pi * i / (n // 2)
        z, r = -math.cos(th), math.sin(th)
        rows.append([Vector(c) + m @ V(a * r * math.cos(2 * math.pi * k / n), b * r * math.sin(2 * math.pi * k / n),
                                      h * z) for k in range(n)])
    g.ring_loft(rows)


def clump(g, base, tip, w, nrm, flat=0.55, n=10, steps=10, bulge=0.22):
    """Прядь меха: круглая у корня, к острому кончику; сплющена по нормали поверхности nrm (лежит на теле)."""
    base, tip, nrm = Vector(base), Vector(tip), Vector(nrm).normalized()
    ax = tip - base
    L = ax.length
    t = ax / L
    u = (nrm - t * nrm.dot(t)).normalized()
    v = t.cross(u)
    rings = []
    for i in range(steps + 1):
        s = i / steps
        if s < bulge:
            r = w * math.sin(math.pi / 2 * max(s / bulge, 0.15)) ** 0.6
        else:
            r = w * (1 - (s - bulge) / (1 - bulge)) ** 1.15
        r = max(r, 0.02)
        c = base + ax * s + u * (0.25 * w * math.sin(math.pi * s))  # середина чуть выгнута наружу
        rings.append(superellipse(c, v, u, r, r * flat, n))
    g.ring_loft(rings)


def zig_shell(g, surf, sd, y0, y1, th_top, th_edge, amp, period, out=0.4, inn=0.5, dy=0.1, rows=16, phase=0.0,
              lift_edge=0.3):
    """Ярус меха — накидка по телу с зубчатым нижним краем (как слои шерсти на листе): сплошной слой поверх
    поверхности surf(y, угол°, сторона) → (точка, нормаль) от угла th_top вниз до края th_edge; край опускается
    зубцами на amp° с шагом period по длине тела; к краю слой тоньше (кончики прядей острые)."""
    cols = []
    # границы зубцов — с неровным шагом (0.65…1.35 периода), у каждого зубца своя длина: не узор, а шерсть
    bounds, yb, t = [], y0 - period * phase, 0
    while yb <= y1 + period:
        bounds.append(yb)
        t += 1
        yb += period * (0.65 + 0.7 * (((t * 7919 + int(th_top) * 31 + (sd > 0) * 17) % 997) / 997))
    y = y0
    while y <= y1 + 1e-6:
        k = max(i for i, b in enumerate(bounds) if b <= y) if y >= bounds[0] else 0
        b0, b1 = bounds[k], bounds[min(k + 1, len(bounds) - 1)]
        f = (y - b0) / max(b1 - b0, 1e-6)
        rnd = ((k * 104729 + int(th_top) * 7 + (sd > 0) * 13) % 997) / 997
        tri = 1 - abs(2 * f - 1)
        wave = 7.0 * math.sin(y * 0.55 + th_top * 0.1)  # линия яруса волнистая, не по линейке
        th_b = th_edge + wave - amp * (0.5 + 0.7 * rnd) * tri ** 1.3
        pn = [surf(y, th_top + (th_b - th_top) * r / (rows - 1), sd) for r in range(rows)]
        acc = [0.0]
        for (p0, _), (p1, _) in zip(pn, pn[1:]):
            acc.append(acc[-1] + (p1 - p0).length)
        col = []
        endk = max(min(1.0, (y - y0) / 1.0, (y1 - y) / 1.0), 0.0) ** 0.7  # концы куска сходят на нет
        for (P, N), s_ in zip(pn, acc):
            dist = acc[-1] - s_  # до края по поверхности, в стадах
            k = min(1.0, dist / 1.1) ** 0.6 * endk  # толщина ровная, у кончика сходит на нет
            lift = lift_edge * (1 - min(1.0, dist / 1.6))  # край отходит от тела — тень-ступенька под ярусом
            col.append((P + N * (out * k + 0.04 + lift), P - N * inn))
        cols.append(col)
        y += dy
    nc, nr = len(cols), rows
    i0 = len(g.v)
    for col in cols:
        for o, _ in col:
            g.v.append(o)
    i1 = len(g.v)
    for col in cols:
        for _, q in col:
            g.v.append(q)
    def ix(base, c, r):
        return base + c * nr + r
    flip = sd < 0
    def quad(a, b, c, d):
        g.f.append((a, d, c, b) if flip else (a, b, c, d))
    for c in range(nc - 1):
        for r in range(nr - 1):
            quad(ix(i0, c, r), ix(i0, c + 1, r), ix(i0, c + 1, r + 1), ix(i0, c, r + 1))
            quad(ix(i1, c, r + 1), ix(i1, c + 1, r + 1), ix(i1, c + 1, r), ix(i1, c, r))
    for c in range(nc - 1):  # верх и нижний край
        quad(ix(i1, c, 0), ix(i1, c + 1, 0), ix(i0, c + 1, 0), ix(i0, c, 0))
        quad(ix(i0, c, nr - 1), ix(i0, c + 1, nr - 1), ix(i1, c + 1, nr - 1), ix(i1, c, nr - 1))
    for r in range(nr - 1):  # торцы
        quad(ix(i0, 0, r), ix(i0, 0, r + 1), ix(i1, 0, r + 1), ix(i1, 0, r))
        quad(ix(i1, nc - 1, r), ix(i1, nc - 1, r + 1), ix(i0, nc - 1, r + 1), ix(i0, nc - 1, r))


def crystal(g, base, axis, r, h, tip=None, sides=6, turn=0.0, skew=0.0):
    """Кристалл: призма радиуса r высотой h от base по оси axis и острый кончик длины tip (по умолчанию 1.2r);
    skew — вершина смещена вбок на долю радиуса (кварц с косой гранью, не карандаш)."""
    ax = Vector(axis).normalized()
    u = V(0, 0, 1).cross(ax) if abs(ax.z) < 0.95 else V(1, 0, 0)
    u.normalize()
    w = ax.cross(u)
    tip = r * 1.2 if tip is None else tip
    base = Vector(base)
    ring = lambda c, rr: [c + (u * math.cos(a) + w * math.sin(a)) * rr  # noqa: E731
                          for a in (2 * math.pi * k / sides + math.radians(turn) for k in range(sides))]
    r0, r1 = ring(base, r * 0.92), ring(base + ax * h, r)
    i0 = len(g.v)
    g.v += r0 + r1 + [base + ax * (h + tip) + u * (skew * r), base]
    top, bot = i0 + 2 * sides, i0 + 2 * sides + 1
    for k in range(sides):
        a, b = i0 + k, i0 + (k + 1) % sides
        g.f.append((a, b, b + sides, a + sides))
        g.f.append((a + sides, b + sides, top))
        g.f.append((b, a, bot))


def cone(g, base, tip, r, n=8):
    base, tip = Vector(base), Vector(tip)
    t = (tip - base).normalized()
    u = V(0, 0, 1).cross(t) if abs(t.z) < 0.95 else V(1, 0, 0)
    u.normalize()
    w = t.cross(u)
    i0 = len(g.v)
    g.v += [base + (u * math.cos(2 * math.pi * k / n) + w * math.sin(2 * math.pi * k / n)) * r for k in range(n)]
    g.v += [tip, base]
    for k in range(n):
        a, b = i0 + k, i0 + (k + 1) % n
        g.f.append((a, b, i0 + n))
        g.f.append((b, a, i0 + n + 1))


# --- глина: сплавить массы -----------------------------------------------------------------------------------------


def clay(ob, voxel=0.13, iters=4, lam=0.7):
    """Сплавить пересекающиеся массы в одну поверхность: воксельный ремеш (без внутренних стенок и швов),
    сглаживание Лапласа с сохранением объёма (мягкие переходы в местах слияния). Модификаторы применяются."""
    rm = ob.modifiers.new("remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    rm.use_smooth_shade = True
    sm = ob.modifiers.new("smooth", "LAPLACIANSMOOTH")
    sm.iterations = iters
    sm.lambda_factor = lam
    sm.use_volume_preserve = True
    apply_mods(ob)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)


def bevel(ob, width=0.05):
    m = ob.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = 1
    m.limit_method = "ANGLE"


def tris(obs):
    return sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in obs if ob.type == "MESH")


# --- вид и рендеры ---------------------------------------------------------------------------------------------------


def viewport(center, dist=55.0, d=(0.75, -0.62, 0.45)):
    """Окно 3D владельца: глина со студийным светом, впадины и тени, взгляд 3/4 спереди-слева на зверя."""
    dvec = Vector(d).normalized()
    rot = (-dvec).to_track_quat("-Z", "Z")
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type != "VIEW_3D":
                continue
            sp = area.spaces.active
            sp.shading.type = "SOLID"
            sp.shading.light = "STUDIO"
            sp.shading.color_type = "MATERIAL"
            sp.shading.show_cavity = True
            sp.shading.cavity_type = "BOTH"
            sp.shading.show_shadows = True
            sp.clip_end = 2000
            r3 = sp.region_3d
            r3.view_perspective = "PERSP"
            r3.view_location = center
            r3.view_rotation = rot
            r3.view_distance = dist


def _engine(sc, want):
    """Список движков в Blender 5 динамический (enum_items отдаёт не все) — пробуем имя напрямую."""
    for name in ("BLENDER_" + want, want):
        try:
            sc.render.engine = name
            return
        except TypeError:
            continue


def _camera(name, loc, rot, ortho):
    cam = bpy.data.objects.get(name)
    if cam is None:
        cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
        bpy.context.scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = ortho
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_end = 1000
    cam.location = loc
    cam.rotation_euler = rot
    return cam


def render_views(slug, objs, ground=None):
    """Виды спереди, сбоку, сзади — ортокамерами ровно по рамкам листа (прозрачный фон, для наложения) и 3/4."""
    sc = bpy.context.scene
    cr = creature(slug)
    out = os.path.join(OUT, slug, "sculpt")
    os.makedirs(out, exist_ok=True)
    keep = (sc.camera, sc.render.engine, sc.render.film_transparent, sc.render.resolution_x, sc.render.resolution_y,
            sc.render.filepath)
    vt = sc.view_settings.view_transform
    _engine(sc, "WORKBENCH")
    sc.view_settings.view_transform = "Standard"
    sh = sc.display.shading
    sh.light, sh.color_type = "STUDIO", "MATERIAL"
    sh.show_cavity, sh.cavity_type = True, "BOTH"
    sh.show_shadows = True
    sc.display.shadow_focus = 0.6
    sh.shadow_intensity = 0.45
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    r90 = math.radians(90)
    if ground:
        ground.hide_render = True
    for view in ("front", "side", "back"):
        cfg = cr["views"][view]
        x0, y0, x1, y1 = cfg["box"]
        uc, vc = (x0 + x1) / 2, (y0 + y1) / 2
        zc = (cfg["ground"] - vc) * S.K
        hc = (uc - cfg["cx"]) * S.K
        o = (x1 - x0) * S.K
        if view == "side":
            cam = _camera("set9_cam", (60, hc, zc), (r90, 0, r90), o)
        elif view == "front":
            cam = _camera("set9_cam", (hc, -60, zc), (r90, 0, 0), o)
        else:
            cam = _camera("set9_cam", (-hc, 60, zc), (r90, 0, math.radians(180)), o)
        sc.camera = cam
        sc.render.film_transparent = True
        sc.render.resolution_x, sc.render.resolution_y = (x1 - x0) * UP, (y1 - y0) * UP
        sc.render.filepath = os.path.join(out, view + ".png")
        bpy.ops.render.render(write_still=True)
    # 3/4 спереди-слева, как 3/4 листа
    if ground:
        ground.hide_render = False
    lo = Vector((min(v[i] for ob in objs for v in (ob.matrix_world @ Vector(c) for c in ob.bound_box))
                 for i in range(3)))
    hi = Vector((max(v[i] for ob in objs for v in (ob.matrix_world @ Vector(c) for c in ob.bound_box))
                 for i in range(3)))
    c = (lo + hi) / 2
    d34 = Vector((0.75, -0.62, 0.5)).normalized()
    cam = _camera("set9_cam", c + d34 * 120, (0, 0, 0), (hi - lo).length * 0.98)
    cam.rotation_euler = (-d34).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.film_transparent = False
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    sc.render.filepath = os.path.join(out, "q34.png")
    bpy.ops.render.render(write_still=True)
    sc.camera, eng, sc.render.film_transparent, sc.render.resolution_x, sc.render.resolution_y, sc.render.filepath = (
        keep[0], keep[1], keep[2], keep[3], keep[4], keep[5])
    try:
        sc.render.engine = eng
    except TypeError:
        pass
    sc.view_settings.view_transform = vt
    return out
