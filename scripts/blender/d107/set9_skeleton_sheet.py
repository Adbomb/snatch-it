"""Наложение скелетов set9 на виды листа референса — проверка, что суставы стоят там, где у зверя на картинке.

Что делает: для каждого вида (спереди, сбоку, сзади) вырезает кусок листа `set9.png`, увеличивает в 3 раза и рисует
поверх кости и суставы из `set9_skeletons.py` (ближняя к зрителю сторона — ярко, дальняя — тускло). Справа — вид 3/4
референса и, если есть, 3D-рендер скелета `skel_q34.png`. Лист — `assets/concepts/monsters/set9/<slug>/skeleton.png`.
Проекция: сбоку камера с +x (морда −y слева), спереди левый бок зверя (+x) справа, сзади — слева; 1 пиксель листа = K.
Запуск: python scripts/blender/d107/set9_skeleton_sheet.py [slug …]
От чего зависит: Pillow, set9_skeletons.py, assets/concepts/refs_d107/set9.png.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
import set9_skeletons as S  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
REF = os.path.join(ROOT, "assets", "concepts", "refs_d107", "set9.png")
OUT = os.path.join(ROOT, "assets", "concepts", "monsters", "set9")
UP = 3  # увеличение кропа
COL = {
    "spine": (255, 70, 70), "limb": (255, 210, 40), "tail": (255, 120, 220), "wing": (60, 220, 255),
    "feather": (60, 220, 255), "guide": (200, 200, 200), "trunk": (255, 150, 40), "tusk": (120, 255, 200),
    "ear": (180, 140, 255), "petal": (255, 110, 190),
}
FONT = "C:/Windows/Fonts/arial.ttf"


def proj(view, cfg, p):
    """Точка (x, y, z) в студах → пиксели листа для вида."""
    x, y, z = p
    if view == "side":
        u = cfg["cx"] + y / S.K
    elif view == "front":
        u = cfg["cx"] + x / S.K
    else:
        u = cfg["cx"] - x / S.K
    return u, cfg["ground"] - z / S.K


def near(view, p):
    """Ближе ли точка к зрителю (для яркости): сбоку — левая сторона, спереди — передняя, сзади — задняя."""
    x, y, _ = p
    return {"side": x >= -0.01, "front": y <= 0, "back": y >= 0}[view]


def overlay(cr, view, im):
    cfg = cr["views"][view]
    x0, y0, x1, y1 = cfg["box"]
    base = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * UP, (y1 - y0) * UP), Image.LANCZOS)
    base = Image.blend(base, Image.new("RGB", base.size, (0, 0, 0)), 0.35)
    d = ImageDraw.Draw(base, "RGBA")
    j = S.resolved(cr)

    def px(p):
        u, v = proj(view, cfg, p)
        return (u - x0) * UP, (v - y0) * UP

    gy = (cfg["ground"] - y0) * UP
    d.line([(0, gy), (base.width, gy)], fill=(80, 255, 80, 160), width=1)
    # дальние кости сначала, ближние поверх
    order = sorted(S.bones(cr), key=lambda b: near(view, j[b[0]]) and near(view, j[b[1]]))
    for a, b, kind in order:
        n = near(view, j[a]) and near(view, j[b])
        c = COL[kind] + ((255,) if n else (110,))
        d.line([px(j[a]), px(j[b])], fill=c, width=5 if n else 3)
    for name, p in j.items():
        u, v = px(p)
        n = near(view, p)
        r = 6 if n else 4
        d.ellipse([u - r, v - r, u + r, v + r], fill=(255, 255, 255, 255 if n else 120), outline=(0, 0, 0, 255))
    f = ImageFont.truetype(FONT, 22)
    d.text((10, 8), {"front": "спереди", "side": "сбоку", "back": "сзади"}[view], fill=(255, 255, 255), font=f)
    return base


def sheet(cr):
    im = Image.open(REF).convert("RGB")
    panels = [overlay(cr, v, im) for v in ("front", "side", "back")]
    x0, y0, x1, y1 = cr["views"]["q34"]["box"]
    q = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 2, (y1 - y0) * 2), Image.LANCZOS)
    rend = os.path.join(OUT, cr["slug"], "skel_q34.png")
    extra = [q] + ([Image.open(rend).convert("RGB")] if os.path.exists(rend) else [])
    h = max(p.height for p in panels)
    top_w = sum(p.width for p in panels) + 20 * (len(panels) - 1)
    ex_h = max(e.height for e in extra)
    W = max(top_w, sum(e.width for e in extra) + 20 * (len(extra) - 1)) + 40
    H = 70 + h + 30 + ex_h + 20
    out = Image.new("RGB", (W, H), (18, 22, 30))
    d = ImageDraw.Draw(out)
    d.text((20, 18), cr["title"] + " — скелет по референсу", fill=(255, 255, 255), font=ImageFont.truetype(FONT, 32))
    x = 20
    for p in panels:
        out.paste(p, (x, 70))
        x += p.width + 20
    x = 20
    for e in extra:
        out.paste(e, (x, 70 + h + 30))
        x += e.width + 20
    os.makedirs(os.path.join(OUT, cr["slug"]), exist_ok=True)
    path = os.path.join(OUT, cr["slug"], "skeleton.png")
    out.save(path)
    print("SKEL_SHEET", path, out.size)


if __name__ == "__main__":
    want = set(sys.argv[1:])
    for cr in S.CREATURES:
        if not want or cr["slug"] in want:
            sheet(cr)
