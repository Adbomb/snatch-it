"""Проверка D107 «тело целое»: нет оторванных кусков и щелей между частями (жалоба владельца 2026-12-16 — «части тела
отделены от другой части тела»).

Как устроено: монстр собирается из отдельных замкнутых деталей (блоки, кольца, клинья) в один меш без булевых
операций; деталь не касается соседей — в игре видна щель или висящий в воздухе кусок. Проверка собирает вид так же,
как рендер, делит меш на детали (связные куски), ищет касания (пересечение треугольников, вершина ближе EPS к чужой
поверхности или внутри неё) и строит граф касаний:
  1. ОТОРВАНО — куски, не связанные с основным телом ни через какую цепочку касаний;
  2. ЧАСТЬ — часть рига (Head, Jaw, LegFL…), ни одна деталь которой не касается деталей родителя (кусок держится
     «через третьих лиц» или висит рядом с родителем);
  3. ВИСИТ — то же самое, но деталь объявлена парящей в модуле вида: FLOAT = {"Isle1", "Fry1", …} (имена частей
     рига или ключей цвета) — намеренно отдельные вещи (острова, мальки, солнце в полумесяце).
Строка D107_GAPS_OK, если пунктов 1 и 2 нет. Отчёт — assets/concepts/monsters/d107/<slug>/check/gaps.json.

Запуск (через очередь, один Blender на ПК): python scripts/blender/d107/d107_gaps.py <slug> [<slug> …]
Зависит от: d107_kit.py, d107_render.py (замок очереди), Blender 5.x.
"""

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
EPS = 0.05  # касание: щель меньше этого не видна в игре (рост меша 5 стадов на ~20 единиц — 0.0125 стада)
NEAR = 2.0  # щель до соседей считается в этом радиусе (для отчёта: насколько и к чему прижать кусок)


# ── часть 1: внутри Blender ───────────────────────────────────────────────────────────────────────────────────────
def _find(par, i):
    while par[i] != i:
        par[i] = par[par[i]]
        i = par[i]
    return i


def shells_of(bm, player, parts, keys):
    """Связные куски меша: вершины, треугольники, часть рига и ключи цвета каждого."""
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    par = list(range(len(bm.verts)))
    for e in bm.edges:
        a, b = _find(par, e.verts[0].index), _find(par, e.verts[1].index)
        if a != b:
            par[a] = b
    groups = {}
    for f in bm.faces:
        r = _find(par, f.verts[0].index)
        groups.setdefault(r, []).append(f)
    out = []
    for faces in groups.values():
        vidx, verts, polys = {}, [], []
        for f in faces:
            poly = []
            for v in f.verts:
                if v.index not in vidx:
                    vidx[v.index] = len(verts)
                    verts.append(v.co.copy())
                poly.append(vidx[v.index])
            polys.append(poly)
        part_names = sorted({parts[f[player]] for f in faces})
        key_names = sorted({keys[f.material_index].split("~")[0] for f in faces if f.material_index < len(keys)})
        out.append({"verts": verts, "polys": polys, "parts": part_names, "keys": key_names})
    return out


def analyse(slug):
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import d107_kit as K
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    mod = K.load(slug)
    pre = K.T107()
    mod.build(pre)
    ys = [v.co.y for v in pre.bm.verts]
    pre.bm.free()
    b = K.T107()
    b.front_y, b.body_len = min(ys), max(ys) - min(ys)
    mod.build(b)
    float_names = set(getattr(mod, "FLOAT", ()))
    sh = shells_of(b.bm, b.player, b.parts, b.keys)
    for s in sh:
        s["bvh"] = BVHTree.FromPolygons(s["verts"], s["polys"])
        xs = [v.x for v in s["verts"]]
        ys_ = [v.y for v in s["verts"]]
        zs = [v.z for v in s["verts"]]
        s["lo"] = Vector((min(xs), min(ys_), min(zs)))
        s["hi"] = Vector((max(xs), max(ys_), max(zs)))
        d = s["hi"] - s["lo"]
        s["vol"] = d.x * d.y * d.z

    def near(a, b_):
        """Расстояние от вершин a до поверхности b (0 — вершина внутри b или на ней)."""
        best = 1e9
        for co in a["verts"]:
            if not all(b_["lo"][i] - 1.0 <= co[i] <= b_["hi"][i] + 1.0 for i in range(3)):
                continue
            hit = b_["bvh"].find_nearest(co)
            if hit[0] is None:
                continue
            loc, nrm, _i, dist = hit
            if (co - loc).dot(nrm) < 0 and all(b_["lo"][i] <= co[i] <= b_["hi"][i] for i in range(3)):
                return 0.0  # вершина внутри детали b
            best = min(best, dist)
        return best

    def gap(a, b_):
        if any(a["lo"][i] > b_["hi"][i] + NEAR or b_["lo"][i] > a["hi"][i] + NEAR for i in range(3)):
            return None  # далеко — не соседи
        if a["bvh"].overlap(b_["bvh"]):
            return 0.0
        return min(near(a, b_), near(b_, a))

    n = len(sh)
    order = sorted(range(n), key=lambda i: sh[i]["lo"].x)
    par = list(range(n))
    touch = set()
    dists = {}
    for oi, i in enumerate(order):
        for j in order[oi + 1:]:
            if sh[j]["lo"].x > sh[i]["hi"].x + NEAR:
                break
            g = gap(sh[i], sh[j])
            if g is None:
                continue
            dists[(min(i, j), max(i, j))] = g
            if g <= EPS:
                touch.add((min(i, j), max(i, j)))
                a, c = _find(par, i), _find(par, j)
                if a != c:
                    par[a] = c
    comps = {}
    for i in range(n):
        comps.setdefault(_find(par, i), []).append(i)
    main = max(comps.values(), key=lambda c: sum(sh[i]["vol"] for i in c))

    def is_float(idx):
        return all(p in float_names or any(k in float_names for k in sh[i]["keys"]) for i in idx for p in sh[i]["parts"])

    def comp_gap(idx, other):
        """Щель до тела и ближайшая к куску деталь тела (её части и ключи — где искать, к чему прижать)."""
        best, who = 1e9, None
        for (i, j), g in dists.items():
            if (i in idx and j in other) or (j in idx and i in other):
                if g < best:
                    best, who = g, (j if i in idx else i)
        if who is None:
            return None, None
        w = sh[who]
        return round(best, 3), {"parts": w["parts"], "keys": w["keys"],
                                "center": [round(x, 2) for x in (w["lo"] + w["hi"]) / 2]}

    mainset = set(main)
    detached, floating = [], []
    for c in comps.values():
        if c is main:
            continue
        lo = Vector([min(sh[i]["lo"][k] for i in c) for k in range(3)])
        hi = Vector([max(sh[i]["hi"][k] for i in c) for k in range(3)])
        rec = {"parts": sorted({p for i in c for p in sh[i]["parts"]}),
               "keys": sorted({k for i in c for k in sh[i]["keys"]}),
               "center": [round(x, 2) for x in (lo + hi) / 2], "size": [round(x, 2) for x in hi - lo],
               "details": len(c)}
        rec["gap_to_body"], rec["nearest"] = comp_gap(set(c), mainset)
        (floating if is_float(c) else detached).append(rec)
    # части рига: хоть одна деталь касается детали родителя
    by_part = {}
    for i, s in enumerate(sh):
        for p in s["parts"]:
            by_part.setdefault(p, set()).add(i)
    loose_parts = []
    for p, spec in b.rig.items():
        q = spec.get("parent")
        if q in (None, "Root") or p not in by_part or q not in by_part or p in float_names:
            continue
        mine, theirs = by_part[p], by_part[q]
        if any((min(i, j), max(i, j)) in touch for i in mine for j in theirs):
            continue
        best = min((dists.get((min(i, j), max(i, j)), 1e9) for i in mine for j in theirs), default=1e9)
        loose_parts.append({"part": p, "parent": q, "gap": round(best, 3) if best < 1e9 else "далеко"})
    rep = {"slug": slug, "details": n, "eps": EPS, "detached": detached, "loose_parts": loose_parts,
           "floating": floating, "float_declared": sorted(float_names)}
    out = os.path.join(ROOT, "assets", "concepts", "monsters", "d107", slug, "check")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "gaps.json"), "w", encoding="utf-8") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1)
    b.bm.free()
    ok = not detached and not loose_parts
    print(f"{'D107_GAPS_OK' if ok else 'D107_GAPS_FAIL'} {slug} деталей {n} оторвано {len(detached)} "
          f"частей без касания {len(loose_parts)} парящих {len(floating)}")
    for r in detached:
        print(f"  ОТОРВАНО {r['parts']} {r['keys']} центр {r['center']} размер {r['size']} деталей {r['details']} "
              f"щель {r['gap_to_body']}" + (f" — ближе всего {r['nearest']['keys']} {r['nearest']['parts']} "
                                              f"центр {r['nearest']['center']}" if r["nearest"] else ""))
    for r in loose_parts:
        print(f"  ЧАСТЬ {r['part']} не касается {r['parent']}: щель {r['gap']}")
    for r in floating:
        print(f"  ВИСИТ (FLOAT) {r['parts']} {r['keys']} центр {r['center']} щель {r['gap_to_body']}")


# ── часть 2: очередь (обычный Python) ─────────────────────────────────────────────────────────────────────────────
def main():
    if "--" in sys.argv:  # внутри Blender
        for slug in sys.argv[sys.argv.index("--") + 1:]:
            try:
                analyse(slug)
            except Exception as e:  # один сломанный вид не должен останавливать остальные
                print("D107_GAPS_ERR", slug, type(e).__name__, e)
        return
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    slugs = sys.argv[1:]
    if not slugs:
        print(__doc__)
        sys.exit(2)
    sys.path.insert(0, HERE)
    import d107_render as R

    waited = R.acquire()
    try:
        t0 = time.time()
        r = subprocess.run([R.BLENDER, "--background", "--factory-startup", "--python", os.path.abspath(__file__), "--",
                            *slugs], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=840)
    finally:
        try:
            os.remove(R.LOCK)
        except OSError:
            pass
    lines = (r.stdout + r.stderr).splitlines()
    mine = [ln for ln in lines if ln.startswith(("D107_GAPS", "  ОТОРВАНО", "  ЧАСТЬ", "  ВИСИТ"))]
    print("\n".join(mine) if mine else "\n".join(lines[-40:]))
    print(f"| {time.time() - t0:.0f} с, ждал очередь {waited} с")


if __name__ == "__main__":
    main()
