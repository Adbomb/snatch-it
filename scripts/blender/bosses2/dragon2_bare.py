"""Дракон (босс 10, D142): грани, спрятанные в покое, но открытые в движении. В игре нет.

Вырезание спрятанных граней (KIT.cull) верно только для жёстких частей. Кожа мягкая: на сгибе плиты сходят с тела, и там, где грань
вырезана, видна дыра. Поэтому сборка запоминает детали целиком (snapshot), вырезает спрятанное как раньше и возвращает (regrow) те грани,
которые в готовых движениях хоть где-то видны; место им уступают те, что не видны ни в одной позе
вместе со своими соседками. Списки — dragon2_bare.json. Вершина помнит свою деталь (метка piece), доли твёрдой детали считаются по целой
детали, а не по тому, что от неё осталось.

Список собирает обзор движений со всех сторон:
    DRAGON_WHOLE=<whole.npz> … сборка модели (шаг model) — деталь за деталью, с долями вершин;
    bash tools/blend.sh dragon2_bare.py <whole.npz> <клипы.json> <выход.npz> <первая поза> <через сколько> — сколько лучей встретило грань;
    python dragon2_bare.py <whole.npz> <предел треугольников> <выход.npz>… — выбрать самые заметные и записать dragon2_bare.json.
Зависит от: numpy, bpy; клипы — dragon_moves.py --show."""

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LIST = os.path.join(HERE, "dragon2_bare.json")


def snapshot(a):
    """Детали до вырезания, по треугольникам: [(часть, краска, вершины, грани)…]; в a.pieces — [часть, краска, середина, шар ли, кого касается]."""
    import bmesh
    from dragon2_poses import AX, SIZE, SKIN

    out, a.pieces = [], []
    for bm, key, _, group in a.parts:
        b = bm.copy()
        bmesh.ops.triangulate(b, faces=b.faces)
        b.verts.index_update()
        out.append((group, key, [v.co.copy() for v in b.verts], [tuple(v.index for v in f.verts) for f in b.faces]))
        b.free()
        x = np.array([AX.transposed() @ p for p in out[-1][2]]) * SIZE
        a.pieces.append([group, key, SKIN.heart(x).tolist(), SKIN.round_(key, x), []])
    for k, (g, key, co, _) in enumerate(out):
        for m in near(k, a, co):
            a.pieces[k][4].append(m)
            a.pieces[m][4].append(k)
    return out


def near(k, a, co):
    """Твёрдые детали той же части, внутрь которых деталь k входит хотя бы одной вершиной."""
    from dragon2_poses import SKIN

    _, key, _, g = a.parts[k]
    found = []
    for m, (_, other, solid, h) in enumerate(a.parts):
        if m != k and h == g and solid is not None and {key, other} <= SKIN.HARD:
            inv = np.array(solid.inv)
            p = np.array(co) @ inv[:3, :3].T + inv[:3, 3]
            if (np.max([p @ np.array(n[:]) - d for n, d in solid.planes], axis=0) < 1e-3).any():
                found.append(m)
    return found


def regrow(obj, a, pieces):
    """Собрать меш заново из целых деталей: грани, пережившие вырезание, и грани из списка. Метки: piece у вершин."""
    from mathutils import Vector
    from mathutils.kdtree import KDTree

    keys, me = list(a.colors), obj.data
    rows = [(n, f) for n, (_, _, _, faces) in enumerate(pieces) for f in faces]
    tree = KDTree(len(rows))
    mid = []
    for k, (n, f) in enumerate(rows):
        mid.append(sum((pieces[n][2][i] for i in f), Vector()) / 3)
        tree.insert(mid[-1], k)
    tree.balance()
    face = lambda k: (pieces[rows[k][0]][2][i] for i in rows[k][1])  # noqa: E731
    left, lost = set(), 0
    for f, g in zip(me.polygons, a.face_groups):
        key, best = keys[f.material_index], None
        for _, k, d in tree.find_range(f.center, 2e-4):
            p, q, r = face(k)
            if pieces[rows[k][0]][:2] == (g, key) and k not in left and (q - p).cross(r - p).normalized().dot(f.normal) > 0.9:
                best = min(best or (d, k), (d, k))
        if best:
            left.add(best[1])
        else:
            lost += 1
    lists = {"show": set(), "hide": set()}
    if os.path.exists(LIST):
        with open(LIST, encoding="utf-8") as q:
            for name, some in json.load(q).items():
                for g, key, *c in some:
                    lists[name] |= {k for _, k, _ in tree.find_range(Vector(c), 6e-4) if pieces[rows[k][0]][:2] == (g, key)}
    keep = sorted((left | lists["show"]) - (lists["hide"] - lists["show"]))
    print("DRAGON_BARE граней было", len(me.polygons), "не узнано", lost, "возвращено", len(set(keep) - left), "убрано", len(left - set(keep)), "всего", len(keep))
    assert lost < 5, lost
    if os.environ.get("DRAGON_WHOLE"):
        save(os.environ["DRAGON_WHOLE"], a, pieces, rows, left, mid)
    at, co, faces, mats, groups, own = {}, [], [], [], [], []
    for k in keep:
        n, f = rows[k]
        for i in f:
            if (n, i) not in at:
                at[n, i] = len(co)
                co.append(pieces[n][2][i])
                own.append(n)
        faces.append([at[n, i] for i in f])
        mats.append(keys.index(pieces[n][1]))
        groups.append(pieces[n][0])
    me.clear_geometry()
    me.from_pydata(co, [], faces)
    me.polygons.foreach_set("material_index", mats)
    me.attributes.new("piece", "INT", "POINT").data.foreach_set("value", own)
    me.update()
    a.face_groups = groups
    me.calc_loop_triangles()
    a.stats["tris"] = len(me.loop_triangles)


def hearts(pieces):
    """Середины всех кусков связки — для каждой детали."""
    from dragon2_poses import SKIN

    parts = {}
    for k, q in enumerate(pieces):
        parts.setdefault(q[0], {})[k] = q[1:]
    team = {k: q for g, some in parts.items() for k, q in SKIN.teams(g, some).items()}
    return [[pieces[m][2] for m in team[k]] for k in range(len(pieces))]


def save(path, a, pieces, rows, left, mid):
    """Целая модель с долями вершин — для обзора движений."""
    import dragon2_wing
    from dragon2_poses import AX, RIG, SIZE, SKIN

    order, grip = list(RIG), dragon2_wing.grip()
    co, idx, w, first = [], [], [], []
    rows_of = hearts(a.pieces)
    for n, (g, key, v, _) in enumerate(pieces):
        first.append(sum(len(q) for q in co))
        x = np.array([AX.transposed() @ p for p in v]) * SIZE
        co.append(x)
        for row in SKIN.hold(g, x, [(key, range(len(x)), rows_of[n], a.pieces[n][3])], grip):
            row = [*row, *[(order[0], 0.0)] * (4 - len(row))]
            idx.append([order.index(b) for b, _ in row])
            w.append([q for _, q in row])
    np.savez(path, co=np.concatenate(co), idx=np.array(idx), w=np.array(w), tris=np.array([[first[n] + i for i in f] for n, f in rows]), left=np.array([k in left for k in range(len(rows))]),
             of=np.array([n for n, _ in rows]), group=np.array([p[0] for p in pieces]), key=np.array([p[1] for p in pieces]), mid=np.array([list(m) for m in mid]), order=np.array(order))


def turn(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def look(whole, clips, out, first, step):
    """Сколько лучей со всех сторон встретило каждую грань целой модели в позах движений."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    d = np.load(whole)
    with open(os.environ["DRAGON_RIG"], encoding="utf-8") as f:
        rig = json.load(f)["parts"]
    order = [str(n) for n in d["order"]]
    piv = np.array([rig[n]["pivot"] for n in order])
    with open(clips, encoding="utf-8") as f:
        clips = json.load(f)["clips"]
    poses = [(c, i) for c in clips for i in range(0, len(clips[c]), 12)][first::step]  # пять поз в секунду
    tris, luck = d["tris"].tolist(), np.random.default_rng(first)
    count, most, when = np.zeros(len(tris), int), np.zeros(len(tris), int), np.zeros(len(tris), int)
    for num, (c, i) in enumerate(poses):
        fr = clips[c][i]
        m = np.array([turn(fr[n][3:]) for n in order])
        p = np.array([fr[n][:3] for n in order]) - np.einsum("nij,nj->ni", m, piv)
        x = sum((np.einsum("nij,nj->ni", m[d["idx"][:, k]], d["co"]) + p[d["idx"][:, k]]) * d["w"][:, k : k + 1] for k in range(4))
        body = BVHTree.FromPolygons(x.tolist(), tris)
        mid, mine = np.array(fr["Torso"][:3]), np.zeros(len(tris), int)
        for a in np.arange(12) * 30 + luck.uniform(0, 30):
            for up in (-0.12, 0.2, 0.65):
                v = np.array([math.sin(math.radians(a)), up, math.cos(math.radians(a))])
                v /= np.linalg.norm(v)
                r = np.cross((0, 1, 0), v)
                r /= np.linalg.norm(r)
                t, eye, way, cast = np.cross(v, r), mid + v * 90, Vector(-v), body.ray_cast
                su, sw = luck.uniform(0, 0.5, 2)
                for u in np.arange(-26, 26, 0.5) + su:
                    row = eye + r * u
                    for w in np.arange(-30, 24, 0.5) + sw:
                        hit = cast(Vector(row + t * w), way, 180)
                        if hit[2] is not None and hit[1].dot(way) < 0:
                            mine[hit[2]] += 1
        count += mine
        when[mine > most] = num
        most = np.maximum(most, mine)
    np.savez(out, count=count, most=most, when=np.array([f"{c}@{i / 60:.2f}" for c, i in poses])[when], poses=len(poses))
    print("DRAGON_STEP_OK look", len(poses), "спрятанных, но видных:", int(((count > 0) & ~d["left"]).sum()))


def choose(whole, top, outs):
    """Вернуть всё, что видно в движениях, а место взять у граней, которых не видно ни в одной позе — вместе со всеми соседними."""
    d, outs = np.load(whole), [np.load(p) for p in outs]
    count, of, left = sum(q["count"] for q in outs), d["of"], d["left"]
    bare = np.nonzero(~left & (count > 0))[0]
    bare = bare[np.argsort(-count[bare])]
    tris = d["tris"]
    touch = np.bincount(tris.ravel(), np.repeat(count, 3), len(d["co"]))  # лучи по граням вокруг вершины
    piece = np.bincount(of, count, len(d["key"]))
    idle = np.nonzero(left & (touch[tris].sum(1) == 0))[0]
    idle = idle[np.argsort(piece[of[idle]], kind="stable")]  # сперва детали, которых не видно целиком
    need = int(left.sum()) + len(bare) - top
    print("поз", sum(int(q["poses"]) for q in outs), "· граней", int(left.sum()), "· спрятаны, но видны", len(bare), "· не видны никогда", int((left & (count == 0)).sum()), "из них вместе с соседними", len(idle), "· надо убрать", need)
    for n in (50, 100, 200, 300, 400):
        print(n, "граней закрывают", round(100 * count[bare[:n]].sum() / count[bare].sum(), 1), "% увиденного")
    by = {}
    for k in bare:
        g = str(d["group"][of[k]]) + "." + str(d["key"][of[k]])
        by[g] = by.get(g, 0) + int(count[k])
    print(sorted(by.items(), key=lambda q: -q[1])[:16])
    gone = idle[: max(need, 0)]
    bare = bare[: top - int(left.sum()) + len(gone)]  # не хватило места — без самых незаметных
    print("возвращённые закрывают", round(100 * count[bare].sum() / count[~left].sum(), 2), "% увиденного")
    row = lambda k: [str(d["group"][of[k]]), str(d["key"][of[k]]), *(round(float(c), 4) for c in d["mid"][k])]  # noqa: E731
    with open(LIST, "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(f'"{name}": [\n' + ",\n".join(json.dumps(row(k)) for k in ks) + "\n]" for name, ks in (("show", bare), ("hide", gone))) + "\n}\n")
    print("записано: вернуть", len(bare), "убрать", len(gone), "→ треугольников", int(left.sum()) + len(bare) - len(gone))


if __name__ == "__main__":
    if "--" in sys.argv:
        q = sys.argv[sys.argv.index("--") + 1 :]
        look(q[0], q[1], q[2], int(q[3]), int(q[4]))
    else:
        choose(sys.argv[1], int(sys.argv[2]), sys.argv[3:])
