"""Один круг сверки существа с референсом (D99 v5): перебор камер → лучший кадр → итоговый кадр под референс →
лист наложения с процентами (целиком и по частям) и пипетка цветов по зонам.

Зависит от: Blender 5.2 (`scripts/blender/pilot/overlay_fit.py`), `silhouette_iou.py`.
Референсы и их части — `assets/concepts/monsters/pilot/ref_d99/<имя>.png|.json` (вне git, копия в резерве).

    python overlay_round.py <module> <ref_name> <out_dir> [yaw0] [--wide] [--fix=yaw,z,lens]
Камеру ищем рядом с углом референса yaw0: ±10° шагом 5°, высота 3.5…9.5, объектив 35/50/85
(--wide: ±20°). Печатает JSON: камера, проценты, цвета.
"""
import json
import os
import subprocess
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import silhouette_iou as S  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLENDER = "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
REF_DIR = os.path.join(REPO, "assets", "concepts", "monsters", "pilot", "ref_d99")
FIT = os.path.join(REPO, "scripts", "blender", "pilot", "overlay_fit.py")


def blender(*args):
    cmd = [BLENDER, "--background", "--factory-startup", "--python", FIT, "--", REPO, *args]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    lines = [ln for ln in out.stdout.splitlines() if ln.startswith(("SIZE", "GRID_OK", "FINAL_OK", "Error"))]
    if out.returncode or not any(ln.startswith(("GRID_OK", "FINAL_OK")) for ln in lines):
        print(out.stdout[-3000:], out.stderr[-2000:])
        raise SystemExit("blender failed")
    return lines


def main():
    module, ref_name, out = sys.argv[1], sys.argv[2], sys.argv[3]
    yaw0 = float(sys.argv[4]) if len(sys.argv) > 4 and not sys.argv[4].startswith("--") else -45.0
    span = 20 if "--wide" in sys.argv else 10
    ref = os.path.join(REF_DIR, ref_name + ".png")
    os.makedirs(out, exist_ok=True)
    gdir = os.path.join(out, "grid")
    if os.path.isdir(gdir):
        for f in os.listdir(gdir):
            os.remove(os.path.join(gdir, f))
    yaws = ",".join(str(yaw0 + d) for d in range(-span, span + 1, 5))
    zs, lenses = "1.5,2.5,3.5,5.5,7.5,9.5", "35,50,85"
    fix = [a for a in sys.argv if a.startswith("--fix=")]
    if fix:  # камера закреплена за существом (угол референса), подгоняются только масштаб и сдвиг
        yaws, zs, lenses = fix[0][6:].split(",")
    size = blender(module, gdir, "grid", yaws, zs, lenses)[0]
    ref_m = S.ref_mask(ref)
    best = None
    for fn in os.listdir(gdir):
        if not fn.startswith("m_"):
            continue
        r, kt, *_ = S.score(ref, Image.open(os.path.join(gdir, fn)).split()[-1], ref_m)
        if best is None or r["all"] > best[0]:
            best = (r["all"], fn, kt)
    _, fn, (k, t) = best
    yaw, z, lens = (float(v) for v in fn[2:-4].split("_"))
    W, H = Image.open(ref).size
    s = k / 2.0  # маски — в половину размера референса
    dx = t[0] + s * W / 2 - W / 2
    dy = t[1] + s * H / 2 - H / 2
    lens_f, sx, sy = lens * s, -dx / W, dy / W
    blender(module, out, "final", str(yaw), str(z), str(lens_f), str(sx), str(sy), str(W), str(H))
    ren_a = os.path.join(out, "ren_a.png")
    Image.open(ren_a).split()[-1].save(os.path.join(out, "alpha.png"))
    res = S.sheet(ref, ren_a, os.path.join(out, "alpha.png"), os.path.join(out, "overlay.jpg"), module)
    info = {"module": module, "size": size, "camera": {"yaw": yaw, "z": z, "lens": round(lens_f, 2),
            "shift": [round(sx, 4), round(sy, 4)]}, "iou": {k_: round(v, 3) for k_, v in res.items() if k_ != "_colors"},
            "colors": res["_colors"]}
    json.dump(info, open(os.path.join(out, "round.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
