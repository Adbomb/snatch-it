"""Воксельные существа по стандарту D98 (docs/CREATURE_QUALITY.md): живые формы из мелких вокселей, как в образце
владельца (воксельные мамонт, лев, пингвин, коза, дронт…).

Что даёт:
  Part(name, palette, step) — часть будущего Motor6D. Форма лепится в осях части из примитивов SDF:
      ell(центр, радиусы, цвет)            — эллипсоид;
      cap(p0, p1, r0, r1, цвет)            — сужающаяся капсула (кость, палец, коготь, шерсть-пучок);
      rbox(центр, полуразмеры, скругление, цвет) — скруглённый ящик (вещь: кастрюля, холодильник, подошва);
      cyl(центр, радиус, полувысота, скругление, цвет, ось) — скруглённый цилиндр;
      sub(…) — вырез любым из них (рот, щель дверцы); paint(…) — только цвет (пятна, брюхо, ногти).
      К имени цвета можно добавить «!» — тон не меняется (глаза, блики, металл).
  Part.build(transform, col) — вокселизация на сетке step (оси части), тона: верх светлее, низ темнее, пятна-шум;
      склейка граней одного тона в прямоугольники; объект Blender с материалами палитры.
  LegFK — нога из трёх звеньев в плоскости y–z (углы суставов в градусах, 0 — вниз), повёрнутая наружу на splay.
  finish(parts, col, eye, joints) — договор run.py: объекты, суставы, точка глаз, треугольники и части.
Существо стоит на z = 0 (finish опускает всё на землю) и смотрит в −y; левый бок — +x.
Зависит от Blender (bpy, bmesh, mathutils) и numpy.
"""

import math
import zlib

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

TONE_LIGHT, TONE_DARK = 1.12, 0.8  # верхние грани светлее, нижние и складки темнее
NOISE = 0.18  # доля вокселей-пятен с соседним тоном (шерсть, эмаль)
SMOOTH = set()  # цвета без пятен-шума (эмаль, металл): модуль существа дополняет набор


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _lin(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


class Part:
    def __init__(self, name, palette, step=0.085):
        self.name, self.palette, self.step = name, palette, step
        self.shapes = []  # (op, sdf-функция, цвет, рамка)

    # ── примитивы ────────────────────────────────────────────────────────────────────────────────────────────
    def _add(self, op, fn, key, lo, hi):
        self.shapes.append((op, fn, key, (np.array(lo, float), np.array(hi, float))))

    def ell(self, c, r, key, op="add"):
        c, r = np.array(c, float), np.array(r, float)

        def f(p):
            q = (p - c) / r
            k0 = np.linalg.norm(q, axis=-1)
            return (k0 - 1.0) * r.min()
        self._add(op, f, key, c - r, c + r)

    def cap(self, p0, p1, r0, r1, key, op="add"):
        a, b = np.array(p0, float), np.array(p1, float)
        ba = b - a
        L2 = max(ba.dot(ba), 1e-9)

        def f(p):
            t = np.clip(((p - a) @ ba) / L2, 0.0, 1.0)
            return np.linalg.norm(p - (a + t[..., None] * ba), axis=-1) - (r0 + (r1 - r0) * t)
        r = max(r0, r1)
        self._add(op, f, key, np.minimum(a, b) - r, np.maximum(a, b) + r)

    def rbox(self, c, half, rad, key, op="add"):
        c, half = np.array(c, float), np.array(half, float)

        def f(p):
            q = np.abs(p - c) - (half - rad)
            return np.linalg.norm(np.maximum(q, 0.0), axis=-1) + np.minimum(q.max(axis=-1), 0.0) - rad
        self._add(op, f, key, c - half, c + half)

    def cyl(self, c, r, h, rad, key, axis="z", op="add"):
        c = np.array(c, float)
        ax = "xyz".index(axis)
        others = [i for i in range(3) if i != ax]

        def f(p):
            d = p - c
            dr = np.linalg.norm(d[..., others], axis=-1) - (r - rad)
            dh = np.abs(d[..., ax]) - (h - rad)
            q = np.stack([dr, dh], axis=-1)
            return np.linalg.norm(np.maximum(q, 0.0), axis=-1) + np.minimum(q.max(axis=-1), 0.0) - rad
        ext = np.array([r, r, r], float)
        ext[ax] = h
        self._add(op, f, key, c - ext, c + ext)

    def sub(self, kind, *args):
        getattr(self, kind)(*args, key=None, op="sub")

    def paint(self, kind, *args, key, **kw):
        getattr(self, kind)(*args, key=key, op="paint", **kw)

    # ── вокселизация ─────────────────────────────────────────────────────────────────────────────────────────
    def voxels(self):
        s = self.step
        adds = [sh for sh in self.shapes if sh[0] == "add"]
        lo = np.min([sh[3][0] for sh in adds], axis=0) - s
        hi = np.max([sh[3][1] for sh in adds], axis=0) + s
        lo = np.floor(lo / s) * s
        n = np.ceil((hi - lo) / s).astype(int) + 1
        g = np.stack(np.meshgrid(*[lo[i] + (np.arange(n[i]) + 0.5) * s for i in range(3)], indexing="ij"), axis=-1)
        dist = np.full(n, 1e9)
        key = np.full(n, -1, int)
        keys = []
        for op, fn, k, _ in self.shapes:
            if op != "add":
                continue
            d = fn(g)
            if k not in keys:
                keys.append(k)
            better = d < dist
            key[better] = keys.index(k)
            dist = np.minimum(dist, d)
        occ = dist <= 0.0
        for op, fn, k, _ in self.shapes:
            if op == "sub":
                occ &= fn(g) > 0.0
            elif op == "paint":
                if k not in keys:
                    keys.append(k)
                key[(fn(g) <= 0.0) & occ] = keys.index(k)
        return occ, key, keys, lo, n

    def build(self, transform, col, seed=1):
        occ, key, keys, lo, n = self.voxels()
        s = self.step
        rng = np.random.default_rng(zlib.crc32(f"{self.name}:{seed}".encode()))
        # тон вокселя: 0 тёмный, 1 обычный, 2 светлый — по открытым граням сверху/снизу и пятнам-шуму
        pad = np.pad(occ, 1)
        up_open = ~pad[1:-1, 1:-1, 2:]
        down_open = ~pad[1:-1, 1:-1, :-2]
        tone = np.ones(n, int)
        noise = rng.random(n)
        # пятна крупнее вокселя: шум на вдвое более грубой сетке
        coarse = rng.random(tuple((n + 1) // 2))
        cn = coarse[np.arange(n[0])[:, None, None] // 2, np.arange(n[1])[None, :, None] // 2,
                    np.arange(n[2])[None, None, :] // 2]
        tone[cn < NOISE * 0.6] = 0
        tone[cn > 1 - NOISE * 0.6] = 2
        tone[noise < 0.04] = 0
        smooth = np.array([k.rstrip("!") in SMOOTH for k in keys])
        tone[smooth[np.clip(key, 0, None)] & occ] = 1
        tone[up_open] = np.maximum(tone[up_open], 2)
        tone[down_open] = 0
        fixed = np.array([k.endswith("!") for k in keys])
        tone[fixed[np.clip(key, 0, None)] & occ] = 1
        cid = np.where(occ, key * 3 + tone, -1)
        quads = _greedy(occ, cid)
        # бюджет: в игре тона уходят в текстуру (как у этажей D74), грани склеиваются только по форме
        self.geo_tris = 2 * len(_greedy(occ, np.where(occ, 0, -1)))
        return self._mesh(quads, keys, lo, s, transform, col)

    def _mesh(self, quads, keys, lo, s, transform, col):
        me = bpy.data.meshes.new(self.name)
        bm = bmesh.new()
        mats = {}
        for (cidx, corners) in quads:
            if cidx not in mats:
                mats[cidx] = len(mats)
            vs = [bm.verts.new(tuple(lo + np.array(c) * s)) for c in corners]
            f = bm.faces.new(vs)
            f.material_index = mats[cidx]
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(self.name, me)
        for cidx, _ in sorted(mats.items(), key=lambda kv: kv[1]):
            k, t = keys[cidx // 3], cidx % 3
            obj.data.materials.append(_material(k, t, self.palette))
        obj.matrix_world = transform
        col.objects.link(obj)
        self.tris = 2 * len(quads)
        return obj


def _material(key, tone, palette):
    name = f"vox_{key}_{tone}"
    m = bpy.data.materials.get(name)  # сцена между позами чистится — кэш только через bpy.data
    if m is not None:
        return m
    base = key.rstrip("!")
    rgb = _hex(palette[base])
    k = (TONE_DARK, 1.0, TONE_LIGHT)[tone]
    rgb = tuple(min(1.0, v * k) for v in rgb)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(nd for nd in m.node_tree.nodes if nd.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*_lin(rgb), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    if base.startswith("neon"):
        bsdf.inputs["Emission Color"].default_value = (*_lin(rgb), 1.0)
        bsdf.inputs["Emission Strength"].default_value = 3.0
    if base.startswith("metal"):
        bsdf.inputs["Metallic"].default_value = 0.5
        bsdf.inputs["Roughness"].default_value = 0.3
    return m


def _greedy(occ, cid):
    """Склейка открытых граней одного цвета в прямоугольники. Возвращает [(цвет, 4 угла в клетках)]."""
    quads = []
    n = occ.shape
    pad = np.pad(occ, 1)
    for ax in range(3):
        u, v = [i for i in range(3) if i != ax]
        for sgn in (1, -1):
            sl = [slice(1, -1)] * 3
            sl[ax] = slice(1 + sgn, n[ax] + 1 + sgn) if sgn > 0 else slice(0, n[ax])
            open_ = occ & ~pad[tuple(sl)]
            face = np.where(open_, cid, -1)
            for layer in range(n[ax]):
                m = np.take(face, layer, axis=ax).copy()  # оси (u, v)
                if (m < 0).all():
                    continue
                pos = layer + (1 if sgn > 0 else 0)
                for i in range(m.shape[0]):
                    j = 0
                    while j < m.shape[1]:
                        c = m[i, j]
                        if c < 0:
                            j += 1
                            continue
                        w = 1
                        while j + w < m.shape[1] and m[i, j + w] == c:
                            w += 1
                        h = 1
                        while i + h < m.shape[0] and (m[i + h, j:j + w] == c).all():
                            h += 1
                        m[i:i + h, j:j + w] = -1
                        corners = []
                        for du, dv in ((0, 0), (h, 0), (h, w), (0, w)):
                            p = [0, 0, 0]
                            p[ax], p[u], p[v] = pos, i + du, j + dv
                            corners.append(p)
                        if (sgn < 0) != (ax == 1):  # обход против часовой со стороны нормали
                            corners.reverse()
                        quads.append((int(c), corners))
                        j += w
    return quads


# ── Ноги ──────────────────────────────────────────────────────────────────────────────────────────────────────


def rot_x(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


class LegFK:
    """Нога из звеньев: hip — точка на теле (оси тела), lengths — длины звеньев, splay — разворот наружу (°, вокруг
    y), angles — углы звеньев от вертикали вниз (+ — конец назад, к +y). Звено строится в своих осях: начало в суставе,
    звено вдоль −z. Возвращает матрицы звеньев и точки суставов."""

    def __init__(self, hip, lengths, splay=0.0, side=1):
        self.hip, self.lengths, self.splay, self.side = Vector(hip), lengths, splay, side

    def chain(self, mb, angles):
        m = mb @ Matrix.Translation(self.hip) @ Matrix.Rotation(math.radians(-self.side * self.splay), 4, "Y")  # наружу
        mats, pts = [], [m.translation.copy()]
        for length, a in zip(self.lengths, angles):
            seg = m @ rot_x(a)  # + — конец звена назад (+y)
            mats.append(seg)
            m = seg @ Matrix.Translation((0.0, 0.0, -length)) @ rot_x(-a)
            pts.append(m.translation.copy())
        return mats, pts


def finish(built, col, eye, joints, fx_names=("Fx",)):
    """built — [(Part, obj)]; опускает всё на землю (низ = z 0), считает треугольники модели без эффектов."""
    objs = [o for _, o in built]
    bpy.context.view_layer.update()
    zmin = min((o.matrix_world @ Vector(c)).z for o in objs for c in o.bound_box)
    for o in objs:
        o.matrix_world = Matrix.Translation((0.0, 0.0, -zmin)) @ o.matrix_world
    model = [p for p, _ in built if p.name.rsplit("_", 1)[-1] not in fx_names]
    tris = sum(p.geo_tris for p in model)  # треугольники формы (тона — текстурой); в кадре — с тонами
    print(f"[vox] треугольников формы {tris}, в кадре с тонами {sum(p.tris for p in model)}")
    return {"objects": objs, "joints": [(n, (p[0], p[1], p[2] - zmin)) for n, p in joints],
            "eye": (eye[0], eye[1], eye[2] - zmin), "stats": {"tris": tris, "parts": len(model)}}


def collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def flat(at, yaw, deg, drop=0.0):
    """Стопа или кисть в осях земли: носок врозь на yaw°, звено от вертикали на deg° (−90 — плашмя вперёд); drop —
    опустить на толщину конца звена, чтобы ступня стояла под суставом, а не в нём."""
    return (Matrix.Translation(Vector(at) - Vector((0.0, 0.0, drop))) @ Matrix.Rotation(math.radians(yaw), 4, "Z")
            @ rot_x(deg))


def tilt(c, axis, deg):
    """Поворот на deg° вокруг оси axis через точку c."""
    c = Vector(c)
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-c)


def assemble(ID, palette, step, q, parts, legs, eye_local, head_key="Head"):
    """Общая сборка: parts — [(имя, функция-матрица(mb, mh) → матрица, fn, args)]; legs — [(имя тройки, LegFK, ключ
    позы, fns звеньев (fn1, fn2, fn_end), yaw стопы, drop)]. Тело наклоняется pitch, голова — mh."""
    col = collection()
    mb = Matrix.Translation((0.0, q.get("dy", 0.0), q.get("lift", 0.0))) @ tilt(q["pc"], "X", q.get("pitch", 0.0))
    built, joints = [], []

    def add(name, transform, fn, *args):
        prt = Part(f"{ID}_{name}", palette, getattr(fn, "step", step))  # лапам — своя, мелкая сетка (пальцы)
        fn(prt, *args)
        built.append((prt, prt.build(transform, col)))

    mh = q["head"](mb)
    for name, mfn, fn, args in parts:
        add(name, mfn(mb, mh), fn, *args)
    for tag, leg, key, fns, yaw, drop in legs:
        a1, a2, a3 = q[key]
        mats, pts = leg.chain(mb, (a1, a2))
        n0, n1, n2, sfx, j0, j1, j2 = tag  # имена звеньев, суффикс (FL…), имена суставов (hip, knee, ankle)
        add(n0 + sfx, mats[0], fns[0], leg.lengths[0])
        add(n1 + sfx, mats[1], fns[1], leg.lengths[1])
        add(n2 + sfx, flat(pts[2], leg.side * yaw, a3, drop), fns[2])
        joints += [(f"{j}_{sfx}", tuple(p)) for j, p in zip((j0, j1, j2), pts)]
    return finish(built, col, tuple(mh @ Vector(eye_local)), joints)
