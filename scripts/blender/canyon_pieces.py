"""Меши кусков каньонов зон 5–12 (D88 п.2): бруски Part-версии → меш на цвет, без упрощения.

Вход — выгрузка Lune `scripts/lune/export_canyon_pieces.luau` (zone<N>.json: 3 куска по 48, у каждого бруски стен,
верхнего слоя, накладок, травы и растений в координатах куска). В меш идут только бруски Block (коробки); шары и
цилиндры остаются деталями (их строит Canyon.Build): у Part-шара LegoSquares ложится крупной «шашкой», на меше —
проекцией, вид был бы другой. Бруски одного цвета и варианта материала куска сливаются в один меш (обе стороны
трассы и растения вместе). Форма, цвет и пупырышки (MaterialVariant у меша — как у брусков) не
меняются. Скрытые грани убираются: грань коробки, за которой вплотную или внутри — другая коробка (вся грань закрыта),
не видна ни в Part-версии, ни в меше. Совпадающих граней в меше столько же, сколько в Part-версии (FaceCheck 0).
Меш длиннее TRI_MAX треугольников делится на несколько (по порядку брусков).

Столкновения: у растений — невидимая коробка на место (габарит твёрдых брусков, если он не ниже COLLIDE_HEIGHT —
как у мешей растений зон 1–4); у стен — бруски столкновений куска (строит Canyon.Build, в меш не идут).

Выход: assets/models/canyon/pieces/Canyon<N>_<k>.fbx (все меши куска; объекты Canyon<N>_<k>_<роль>) и
assets/models/canyon/canyon_pieces.json — манифест для scripts/canyon_bind.py (роль, цвет, вариант, центр и размер
габарита в координатах куска, треугольники; коробки столкновений растений).
Координаты куска: x поперёк, y от верха пола, z вдоль (−z — вглубь), начало — ось трассы в середине куска.
Запуск: blender --background --factory-startup --python scripts/blender/canyon_pieces.py -- <репо> <папка выгрузки>
[зоны …]. Зависит от canyon_mesh (та же папка: P, export_fbx, write_json), bpy, bmesh, numpy.
"""

import json
import math
import os
import sys
from collections import defaultdict

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canyon_mesh as C  # noqa: E402

TRI_MAX = 19000  # предел треугольников меша Roblox — 20 000, с запасом
COLLIDE_HEIGHT = 3.0  # CanyonMeshes.COLLIDE_HEIGHT
EPS = 1e-3
SHORT = {"LegoSquaresDeep": "D", "LegoSquares": "S", "LegoSquaresSoft": "F", None: "P"}

# коробка: грани (ось, знак, 4 угла по знакам осей)
CORNERS = {
    (0, 1): [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],
    (0, -1): [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)],
    (1, 1): [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)],
    (1, -1): [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)],
    (2, 1): [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
    (2, -1): [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)],
}


def frame(b):
    c = b["c"]
    pos = np.array(c[0:3])
    rot = np.array([c[3:6], c[6:9], c[9:12]])
    return pos, rot


def axis_aligned(rot):
    return np.all(np.isclose(np.abs(rot), np.round(np.abs(rot)), atol=1e-4))


def aabb(b):
    pos, rot = frame(b)
    half = np.abs(rot) @ (np.array(b["s"]) / 2)
    return pos - half, pos + half


def segs(d):
    """Сегментов окружности диаметра d: гладкий силуэт, как у шара Part вблизи."""
    return int(min(32, max(12, round(math.pi * d / 1.2))))


# ---- скрытые грани ---------------------------------------------------------------------------------------------


class Index:
    """Коробки куска (только с осевыми поворотами) в сетке ячеек CELL — для поиска соседей грани."""

    CELL = 8.0

    def __init__(self, boxes):
        self.boxes = boxes  # [(lo, hi)]
        self.cells = defaultdict(list)
        for i, (lo, hi) in enumerate(boxes):
            for key in self._keys(lo - EPS, hi + EPS):
                self.cells[key].append(i)

    def _keys(self, lo, hi):
        a = np.floor(lo / self.CELL).astype(int)
        b = np.floor(hi / self.CELL).astype(int)
        for x in range(a[0], b[0] + 1):
            for y in range(a[1], b[1] + 1):
                for z in range(a[2], b[2] + 1):
                    yield (x, y, z)

    def near(self, lo, hi):
        out = set()
        for key in self._keys(lo, hi):
            out.update(self.cells.get(key, ()))
        return out


def covered(rect, rects):
    """Прямоугольник rect = (u0, u1, v0, v1) целиком закрыт объединением rects."""
    u0, u1, v0, v1 = rect
    clip = []
    for a0, a1, b0, b1 in rects:
        a0, a1, b0, b1 = max(a0, u0), min(a1, u1), max(b0, v0), min(b1, v1)
        if a1 - a0 > EPS and b1 - b0 > EPS:
            clip.append((a0, a1, b0, b1))
    if not clip:
        return False
    us = sorted({u0, u1, *[r[0] for r in clip], *[r[1] for r in clip]})
    vs = sorted({v0, v1, *[r[2] for r in clip], *[r[3] for r in clip]})
    for i in range(len(us) - 1):
        if us[i + 1] - us[i] < EPS:
            continue
        cu = (us[i] + us[i + 1]) / 2
        for j in range(len(vs) - 1):
            if vs[j + 1] - vs[j] < EPS:
                continue
            cv = (vs[j] + vs[j + 1]) / 2
            if not any(r[0] <= cu <= r[1] and r[2] <= cv <= r[3] for r in clip):
                return False
    return True


def hidden_faces(bricks):
    """{номер бруска: множество (ось, знак) скрытых граней} — только у коробок с осевым поворотом."""
    boxes, owner = [], []
    for i, b in enumerate(bricks):
        if b["sh"] == "Block" and axis_aligned(frame(b)[1]):
            boxes.append(aabb(b))
            owner.append(i)
    idx = Index(boxes)
    out = defaultdict(set)
    for j, (lo, hi) in enumerate(boxes):
        for a in range(3):
            u, v = [x for x in range(3) if x != a]
            for sign in (1, -1):
                p = hi[a] if sign > 0 else lo[a]
                rect = (lo[u], hi[u], lo[v], hi[v])
                qlo, qhi = lo.copy(), hi.copy()
                qlo[a] = qhi[a] = p
                cover = []
                for m in idx.near(qlo - EPS, qhi + EPS):
                    if m == j:
                        continue
                    blo, bhi = boxes[m]
                    # снаружи грани вплотную — твёрдое: коробка m занимает (p, p + δ) по нормали
                    inside = (blo[a] <= p + EPS and bhi[a] > p + EPS) if sign > 0 else (bhi[a] >= p - EPS and blo[a] < p - EPS)
                    if inside:
                        cover.append((blo[u], bhi[u], blo[v], bhi[v]))
                if cover and covered(rect, cover):
                    out[owner[j]].add((a, sign))
    return out


# ---- фигуры ----------------------------------------------------------------------------------------------------


def to_game(pos, rot, local):
    return pos + rot @ np.asarray(local, float)


def add_block(bm, uvl, b, skip):
    pos, rot = frame(b)
    h = np.array(b["s"]) / 2
    flip = np.linalg.det(rot) < 0
    n = 0
    for (a, sign), corners in CORNERS.items():
        if (a, sign) in skip:
            continue
        pts = [to_game(pos, rot, np.array(cn) * h) for cn in corners]
        if flip:
            pts.reverse()
        vs = [bm.verts.new(C.P(*p)) for p in pts]
        f = bm.faces.new(vs)
        f.smooth = False
        ua, va = C.AXES[a]
        for loop, cn in zip(f.loops, corners if not flip else list(reversed(corners))):
            loop[uvl].uv = (cn[ua] * h[ua], cn[va] * h[va])
        n += 2
    return n


def add_ball(bm, uvl, b):
    pos, rot = frame(b)
    r = min(b["s"]) / 2
    ns = segs(2 * r)
    nr = max(6, ns // 2)
    rings = []
    top = bm.verts.new(C.P(*to_game(pos, rot, (0, r, 0))))
    bot = bm.verts.new(C.P(*to_game(pos, rot, (0, -r, 0))))
    for i in range(1, nr):
        th = math.pi * i / nr
        ring = []
        for j in range(ns):
            ph = 2 * math.pi * j / ns
            p = (r * math.sin(th) * math.cos(ph), r * math.cos(th), r * math.sin(th) * math.sin(ph))
            ring.append(bm.verts.new(C.P(*to_game(pos, rot, p))))
        rings.append(ring)
    faces = []
    for j in range(ns):
        k = (j + 1) % ns
        faces.append(bm.faces.new((top, rings[0][k], rings[0][j])))
        for i in range(len(rings) - 1):
            faces.append(bm.faces.new((rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j])))
        faces.append(bm.faces.new((bot, rings[-1][j], rings[-1][k])))
    for f in faces:
        f.smooth = True
    return 2 * ns * (nr - 1)


def add_cylinder(bm, uvl, b):
    pos, rot = frame(b)
    length, r = b["s"][0], min(b["s"][1], b["s"][2]) / 2
    ns = segs(2 * r)
    sides = []
    for x in (-length / 2, length / 2):
        ring = []
        for j in range(ns):
            ph = 2 * math.pi * j / ns
            ring.append(to_game(pos, rot, (x, r * math.cos(ph), r * math.sin(ph))))
        sides.append(ring)
    ring0 = [bm.verts.new(C.P(*p)) for p in sides[0]]
    ring1 = [bm.verts.new(C.P(*p)) for p in sides[1]]
    for j in range(ns):
        k = (j + 1) % ns
        f = bm.faces.new((ring0[j], ring0[k], ring1[k], ring1[j]))
        f.smooth = True
    # торцы — свои вершины (плоские, без сглаживания с боком)
    cap0 = bm.faces.new([bm.verts.new(C.P(*p)) for p in reversed(sides[0])])
    cap1 = bm.faces.new([bm.verts.new(C.P(*p)) for p in sides[1]])
    cap0.smooth = cap1.smooth = False
    return 2 * ns + 2 * (ns - 2)


# ---- кусок -----------------------------------------------------------------------------------------------------


def role_of(b):
    return f"{SHORT.get(b.get('v'), b.get('v') or 'P')}_{b['col']}" + ("" if b["m"] == "Plastic" else "_" + b["m"])


def tri_count(b, skip):
    if b["sh"] == "Block":
        return 12 - 2 * len(skip)
    if b["sh"] == "Ball":
        ns = segs(min(b["s"]))
        return 2 * ns * (max(6, ns // 2) - 1)
    if b["sh"] == "Cylinder":
        ns = segs(min(b["s"][1], b["s"][2]))
        return 4 * ns - 4
    raise SystemExit(f"нет фигуры {b['sh']}")


def build_piece(zone, piece, outdir):
    C.reset()
    bricks = piece["bricks"]
    for b in bricks:
        if b.get("light") or b["t"] > 0:
            raise SystemExit(f"зона {zone}: брусок {b['n']} со светом или прозрачный — в меш нельзя")
    hide = {} if os.environ.get("CANYON_NOCULL") else hidden_faces(bricks)
    groups = defaultdict(list)
    for i, b in enumerate(bricks):
        if b["sh"] == "Block":
            groups[role_of(b)].append(i)
    objs, meshes = [], []
    k = piece["k"]
    for role in sorted(groups):
        # деление по треугольникам (порядок брусков)
        chunks, cur, n = [], [], 0
        for i in groups[role]:
            t = tri_count(bricks[i], hide.get(i, ()))
            if cur and n + t > TRI_MAX:
                chunks.append(cur)
                cur, n = [], 0
            cur.append(i)
            n += t
        if cur:
            chunks.append(cur)
        for ci, chunk in enumerate(chunks):
            name = f"Canyon{zone}_{k}_{role}" + (f"_{ci + 1}" if len(chunks) > 1 else "")
            bm = bmesh.new()
            uvl = bm.loops.layers.uv.new("UVMap")
            for i in chunk:
                b = bricks[i]
                if b["sh"] == "Block":
                    add_block(bm, uvl, b, hide.get(i, ()))
                elif b["sh"] == "Ball":
                    add_ball(bm, uvl, b)
                elif b["sh"] == "Cylinder":
                    add_cylinder(bm, uvl, b)
            if len(bm.faces) == 0:
                bm.free()
                continue
            bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="FIXED", ngon_method="EAR_CLIP")
            me = bpy.data.meshes.new(name)
            bm.to_mesh(me)
            bm.free()
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            center, size = C.game_bounds(ob)
            b0 = bricks[chunk[0]]
            meshes.append({
                "name": name,
                "zone": zone,
                "piece": k,
                "role": role + (f"_{ci + 1}" if len(chunks) > 1 else ""),
                "color": b0["col"],
                "variant": b0.get("v"),
                "material": b0["m"],
                "center": [round(float(v), 4) for v in center],
                "size": [round(float(v), 4) for v in size],
                "tris": C.tris(ob),
                "bricks": len(chunk),
            })
            objs.append(ob)
    path = os.path.join(outdir, "pieces", f"Canyon{zone}_{k}.fbx")
    C.export_fbx(objs, path)

    # столкновения растений: на место — габарит твёрдых брусков
    places = defaultdict(list)
    for b in bricks:
        if b["g"] == "Plants" and b["sh"] == "Block" and b.get("cl") is not False:
            places[b["p"]].append(aabb(b))
    collide = []
    for p in sorted(places):
        lo = np.min([a for a, _ in places[p]], axis=0)
        hi = np.max([b for _, b in places[p]], axis=0)
        if hi[1] - lo[1] >= COLLIDE_HEIGHT:
            collide.append({"center": [round(float(v), 4) for v in (lo + hi) / 2],
                            "size": [round(float(v), 4) for v in hi - lo]})
    hidden = sum(len(s) for s in hide.values())
    tris = sum(m["tris"] for m in meshes)
    print(f"зона {zone}, кусок {k}: брусков {len(bricks)}, мешей {len(meshes)}, треугольников {tris}, "
          f"скрыто граней {hidden}, коробок растений {len(collide)}, "
          f"круглых деталей {sum(1 for b in bricks if b['sh'] != 'Block')}")
    return meshes, collide


def main():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    repo, src = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    zones = [int(a) for a in argv[2:]] or list(range(5, 13))
    outdir = os.path.join(repo, "assets", "models", "canyon")
    manifest_path = os.path.join(outdir, "canyon_pieces.json")
    manifest = {"meshes": [], "collide": {}}
    if os.path.exists(manifest_path):
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    manifest["meshes"] = [m for m in manifest["meshes"] if m["zone"] not in zones]
    for zone in zones:
        data = json.load(open(os.path.join(src, f"zone{zone}.json"), encoding="utf-8"))
        for piece in data["pieces"]:
            meshes, collide = build_piece(zone, piece, outdir)
            manifest["meshes"] += meshes
            manifest["collide"][f"{zone}_{piece['k']}"] = collide
    manifest["meshes"].sort(key=lambda m: (m["zone"], m["piece"], m["role"]))
    manifest["about"] = ("D88 п.2: меши кусков каньонов зон 5–12 из брусков Part-версии (scripts/blender/canyon_pieces.py);"
                         " центр и размер — в координатах куска (ось трассы, верх пола, середина куска по z)")
    C.write_json(manifest_path, manifest)
    print("манифест:", manifest_path, "мешей", len(manifest["meshes"]))


main()
