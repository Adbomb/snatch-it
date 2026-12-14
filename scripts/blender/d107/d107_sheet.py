"""Лист пачки D107 (дизайнер 2026-12-13): наш монстр рядом со своим референсом и рядом с кристальной черепахой —
один свет и масштаб; поправки к развороту; чек-лист CREATURE_QUALITY с галочками.

Что делает: для вида собирает лист из
- 4 видов референса владельца (вырезка строки `assets/concepts/refs_d107/rows/<META.ref>.png`: спереди, сбоку, сзади,
  3/4 — общие полосы шаблона листов, у вида можно задать свои в META["ref_cols"]);
- наших рендеров `assets/concepts/monsters/d107/<slug>/<режим>/` (d107_kit.py): 4 вида, сбоку — подписи суставов;
- пары «наш + черепаха» сбоку и в 3/4, вида сверху, лица крупно;
- META["changes"] (что изменено против референса) и CHECKS (самопроверка болванки B1–B6 и чек-лист D99 1–20).
Модуль вида не импортируется (он для Blender): META и CHECKS читаются разбором файла (ast), они — чистые литералы.
Второй режим — обзор пачки (`--batch`): 3/4 всех видов в ряд с именами и треугольниками.

Запуск: python d107_sheet.py <slug> [grey|color]
        python d107_sheet.py --batch slug1,slug2,... [grey|color] <выход.png>
        python d107_sheet.py --gold slug1,... <выход.png>   (золотой Легендарный: сначала рендер
            D107_GOLD=1 D107_OUTSUB=gold python d107_render.py <slug> color)
Зависит от Pillow. Выход вида: assets/concepts/monsters/d107/<slug>/<режим>_sheet.png
"""

import ast
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ROWS = os.path.join(ROOT, "assets", "concepts", "refs_d107", "rows")
OUT = os.path.join(ROOT, "assets", "concepts", "monsters", "d107")
BG, PANEL, INK, DIM = (16, 22, 34), (26, 34, 50), (230, 236, 245), (150, 162, 182)
OK, BAD, LATER = (110, 210, 120), (240, 110, 100), (150, 160, 175)
REF_COLS = [(430, 920), (920, 1545), (1545, 2065), (2075, 2560)]  # полосы видов в строке ×2 (шаблон листов 3–8)
W = 2400

BLOCKOUT = [
    ("B1", "Лапы с суставами (локоть, запястье, колено, пятка), изгибы верные"),
    ("B2", "Шея видна; голова не стоит на ящике тела"),
    ("B3", "Тело: грудь глубже, талия уже, круп отдельной массой; голова ≈ 1/3 высоты"),
    ("B4", "Морда по виду (не общая «злая морда»): форма черепа, место глаза"),
    ("B5", "Крылья и плавники по типу (ANATOMY 2.2, 2.3, 2.8)"),
    ("B6", "Особые части вида — из референса, с поправками D107_REFS"),
]
D99 = [
    "Силуэт читается спереди, сбоку и сзади", "Силуэт свой (не повторяет пачку и зону)",
    "Морда из набора и выразительная", "Морда видна из камеры показа", "Лапы по виду животного",
    "Суставы без дисков, в покое лапы согнуты", "Тело не ящик", "Палитра зоны, 5–7 цветов",
    "Один основной цвет тела", "Узор", "Украшения по редкости", "Задняя сторона проработана", "Гэг читается",
    "Рост и площадка", "Треугольники в бюджете", "Бег без рывков", "Кольца D39",
    "Нет сходства с известными персонажами", "Модерация", "Совпадающих граней нет",
]


def font(sz, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", sz)


def symbols(sz):
    """Галочка и крестик: в Arial их нет (пустой квадрат) — Segoe UI Symbol."""
    return ImageFont.truetype("C:/Windows/Fonts/seguisym.ttf", sz)


def literals(slug):
    """META и CHECKS модуля вида — разбором файла, без импорта."""
    src = open(os.path.join(HERE, slug + ".py"), encoding="utf-8").read()
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("META", "CHECKS"):
                out[name] = ast.literal_eval(node.value)
    return out.get("META", {}), out.get("CHECKS", {})


def fit(im, w, h):
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS), k


def flat(path):
    im = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", im.size, PANEL + (255,))
    return Image.alpha_composite(bg, im).convert("RGB")


def cell(sheet, d, im, x, y, w, h, label=None):
    d.rectangle((x, y, x + w, y + h), fill=PANEL)
    if im is not None:
        t, k = fit(im, w - 8, h - 8)
        ox, oy = x + (w - t.width) // 2, y + (h - t.height) // 2
        sheet.paste(t, (ox, oy))
    else:
        k, ox, oy = 1, x, y
        d.text((x + w // 2, y + h // 2), "нет кадра", fill=DIM, font=font(24), anchor="mm")
    if label:
        d.text((x + 10, y + 8), label, fill=DIM, font=font(20))
    return k, ox, oy


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) > width and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def sheet_one(slug, mode):
    meta, checks = literals(slug)
    rdir = os.path.join(OUT, slug, mode)
    info = json.load(open(os.path.join(rdir, "info.json"), encoding="utf-8"))
    img = Image.new("RGB", (W, 2800), BG)
    d = ImageDraw.Draw(img)
    stage = "болванка (серая)" if mode == "grey" else "цвет и D39"
    d.text((30, 22), f"#{meta.get('num', 0):02d}  {meta.get('en', slug)} / {meta.get('ru', '')}", fill=INK,
           font=font(40, True))
    d.text((30, 72), f"{meta.get('biome', '')}, ступень {meta.get('stage', '')} · тип тела {meta.get('body', '')} · "
           f"{stage} · {info['tris']} треугольников · рост {info['height']}, длина {info['length']}, ширина "
           f"{info['width']} блоков", fill=DIM, font=font(24))
    y = 120
    d.text((30, y), "Референс владельца", fill=INK, font=font(26, True))
    y += 38
    ref = Image.open(os.path.join(ROWS, meta["ref"] + ".png")).convert("RGB")
    cols = meta.get("ref_cols", REF_COLS)
    cw = (W - 60 - 30) // 4
    for i, (x0, x1) in enumerate(cols):
        crop = ref.crop((x0, 0, min(x1, ref.width), ref.height))
        cell(img, d, crop, 30 + i * (cw + 10), y, cw, 300, ("спереди", "сбоку", "сзади", "3/4")[i])
    y += 316
    d.text((30, y), f"Наш — {stage}; суставы подписаны на виде сбоку", fill=INK, font=font(26, True))
    y += 38
    for i, v in enumerate(("front", "side", "back", "q34")):
        p = os.path.join(rdir, v + ".png")
        im = flat(p) if os.path.exists(p) else None
        k, ox, oy = cell(img, d, im, 30 + i * (cw + 10), y, cw, 430, ("спереди", "сбоку", "сзади", "3/4")[i])
        if v == "side" and im is not None:
            placed = []
            for lab, (px, py) in sorted(info.get("joints_side", {}).items(), key=lambda kv: kv[1][1]):
                jx, jy = ox + px * k, oy + py * k
                d.ellipse((jx - 6, jy - 6, jx + 6, jy + 6), outline=(255, 210, 63), width=3)
                ty = jy - 11
                while any(abs(ty - qy) < 20 and abs(jx - qx) < 95 for qx, qy in placed):
                    ty += 20  # подписи не налезают друг на друга
                placed.append((jx, ty))
                if abs(ty - (jy - 11)) > 1:
                    d.line((jx + 6, jy, jx + 10, ty + 10), fill=(255, 210, 63), width=1)
                d.text((jx + 9, ty), lab, fill=(255, 210, 63), font=font(17, True))
    y += 446
    d.text((30, y), "Рядом с кристальной черепахой D99 — одна высота (как в игре при одной редкости, D100), один свет",
           fill=INK, font=font(26, True))
    y += 38
    pw = 720
    for i, (v, lab) in enumerate((("pair_side", "сбоку"), ("pair_q34", "3/4"))):
        p = os.path.join(rdir, v + ".png")
        cell(img, d, flat(p) if os.path.exists(p) else None, 30 + i * (pw + 10), y, pw, 540, lab)
    sx = 30 + 2 * (pw + 10)
    sw = (W - 30 - sx - 10) // 2
    sdir = os.path.join(OUT, slug, "stern")  # суровое лицо Эпического и Легендарного (D108), если отрендерено
    stern = mode == "color" and os.path.exists(os.path.join(sdir, "face_front.png"))
    faces = ((rdir, "face_front", "лицо спереди"), (rdir, "face_q34", "лицо 3/4"), (rdir, "top", "сверху"))
    if stern:
        faces = ((rdir, "face_front", "Обычный и Редкий"), (sdir, "face_front", "Эпический и Легендарный"),
                 (rdir, "face_q34", "доброе, 3/4"), (sdir, "face_q34", "суровое, 3/4"))
    for i, (fd, v, lab) in enumerate(faces):
        p = os.path.join(fd, v + ".png")
        xx = sx + (i % 2) * (sw + 10)
        yy = y + (i // 2) * 275
        cell(img, d, flat(p) if os.path.exists(p) else None, xx, yy, sw, 265, lab)
    if not stern:
        d.text((sx + sw + 20, y + 290), f"Части скелета: {len(info.get('parts', []))}", fill=DIM, font=font(20))
        pl = wrap(d, ", ".join(info.get("parts", [])), font(18), sw - 20)
        for j, ln in enumerate(pl[:9]):
            d.text((sx + sw + 20, y + 320 + j * 24), ln, fill=DIM, font=font(18))
    y += 556
    if stern:
        gdir = os.path.join(OUT, slug, "gold")
        d.text((30, y), "Эпический и Легендарный — суровое лицо, глаз охотника (D108); Легендарный — золото (D100)",
               fill=INK, font=font(26, True))
        y += 38
        row = ((sdir, "q34", "Эпический, 3/4"), (gdir, "q34", "Легендарный (золото), 3/4"), (rdir, "top", "сверху"))
        for i, (fd, v, lab) in enumerate(row):
            p = os.path.join(fd, v + ".png")
            cell(img, d, flat(p) if os.path.exists(p) else None, 30 + i * (cw + 10), y, cw, 430, lab)
        px = 30 + 3 * (cw + 10)
        d.text((px + 10, y + 10), f"Части скелета: {len(info.get('parts', []))}", fill=DIM, font=font(20))
        for j, ln in enumerate(wrap(d, ", ".join(info.get("parts", [])), font(18), cw - 20)[:14]):
            d.text((px + 10, y + 40 + j * 24), ln, fill=DIM, font=font(18))
        y += 446
    # поправки к развороту и чек-лист
    col_w = (W - 90) // 3
    d.text((30, y), "Поправки к референсу (D107_REFS §3, §9, §11–§13)", fill=INK, font=font(24, True))
    yy = y + 36
    f = font(19)
    for ch in meta.get("changes", []):
        for j, ln in enumerate(wrap(d, ch, f, col_w - 30)):
            d.text((30 + (0 if j == 0 else 18), yy), ("• " if j == 0 else "") + ln, fill=INK, font=f)
            yy += 25
        yy += 4
    items = [(k, t) for k, t in BLOCKOUT] + [(i + 1, t) for i, t in enumerate(D99)]
    half = (len(items) + 1) // 2
    title = "Чек-лист: болванка B1–B6 и CREATURE_QUALITY 1–20" if mode == "grey" else \
        "Чек-лист: анатомия B1–B6 и CREATURE_QUALITY 1–20 (цвет)"
    d.text((30 + col_w + 30, y), title, fill=INK, font=font(24, True))
    row = 54  # строка пункта: название + «где видно» до двух строк
    for n, (k, t) in enumerate(items):
        status, note = checks.get(k, checks.get(str(k), ("позже", "")))
        cx = 30 + col_w + 30 + (n // half) * col_w
        cy = y + 36 + (n % half) * row
        mark, colr = {"есть": ("✓", OK), "нет": ("✗", BAD)}.get(status, ("—", LATER))
        d.text((cx, cy - 2), mark, fill=colr, font=symbols(24))
        d.text((cx + 28, cy + 2), f"{k}. {t}", fill=INK if status != "позже" else DIM, font=font(17))
        if note:
            for j, ln in enumerate(wrap(d, note, font(14), col_w - 50)[:2]):
                d.text((cx + 28, cy + 21 + j * 15), ln, fill=DIM, font=font(14))
    y = max(yy, y + 36 + half * row) + 20
    img = img.crop((0, 0, W, min(img.height, y)))
    out = os.path.join(OUT, slug, f"{mode}_sheet.png")
    img.save(out)
    print("SHEET", out, img.size)
    return out


def sheet_batch(slugs, mode, out):
    n = len(slugs)
    cw, ch = 760, 570
    cols = 3
    rows = (n + cols - 1) // cols
    img = Image.new("RGB", (cols * cw + (cols + 1) * 20, rows * (ch + 70) + 110), BG)
    d = ImageDraw.Draw(img)
    d.text((20, 20), f"D107 — пачка: {n} видов, 3/4 ({'болванки' if mode == 'grey' else 'цвет'}); каждый рядом с "
           "кристальной черепахой D99 — одна высота, один свет", fill=INK, font=font(34, True))
    for i, s in enumerate(slugs):
        meta, _ = literals(s)
        info = json.load(open(os.path.join(OUT, s, mode, "info.json"), encoding="utf-8"))
        x, y = 20 + (i % cols) * (cw + 20), 90 + (i // cols) * (ch + 70)
        p = os.path.join(OUT, s, mode, "pair_q34.png")
        cell(img, d, flat(p) if os.path.exists(p) else None, x, y, cw, ch)
        d.text((x + cw // 2, y + ch + 22), f"#{meta.get('num', 0):02d} {meta.get('en', s)} · {meta.get('biome', '')} "
               f"{meta.get('stage', '')} · {info['tris']} тр.", fill=INK, font=font(24), anchor="mm")
    img.save(out)
    print("BATCH", out, img.size)


def sheet_gold(slugs, out):
    """Проверка золотого Легендарного (D100, правило «Цвет вида — не золото»): по строке на вид — обычный и золотой
    (рендер D107_GOLD=1 в папку gold) в 3/4 и в паре с черепахой."""
    cw, ch = 560, 420
    img = Image.new("RGB", (4 * cw + 5 * 20, len(slugs) * (ch + 70) + 150), BG)
    d = ImageDraw.Draw(img)
    d.text((20, 20), "D107 — золотой Легендарный выделяется? Обычный окрас и золотой (D100), один свет", fill=INK,
           font=font(34, True))
    d.text((20, 66), "Правило CREATURE_QUALITY «Цвет вида»: основной цвет — не золото; золото обычного вида — только канты"
           " и мелочь. Лицо и светящиеся детали у золотого — своего цвета.", fill=DIM, font=font(22))
    for r, s in enumerate(slugs):
        meta, _ = literals(s)
        y = 120 + r * (ch + 70)
        for c, (folder, view, lab) in enumerate((("color", "q34.png", "обычный, 3/4"), ("gold", "q34.png", "Легендарный, 3/4"),
                                                ("color", "pair_q34.png", "обычный рядом с черепахой"),
                                                ("gold", "pair_q34.png", "Легендарный рядом с черепахой"))):
            p = os.path.join(OUT, s, folder, view)
            cell(img, d, flat(p) if os.path.exists(p) else None, 20 + c * (cw + 20), y, cw, ch, lab)
        d.text((20, y + ch + 16), f"#{meta.get('num', 0):02d} {meta.get('en', s)} / {meta.get('ru', '')}", fill=INK,
               font=font(26, True))
    img.save(out)
    print("GOLD", out, img.size)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = sys.argv[1:]
    if a and a[0] == "--gold":
        sheet_gold(a[1].split(","), a[2] if len(a) > 2 else os.path.join(OUT, "gold_check.png"))
    elif a and a[0] == "--batch":
        sheet_batch(a[1].split(","), a[2] if len(a) > 2 else "grey", a[3] if len(a) > 3 else
                    os.path.join(OUT, "batch.png"))
    else:
        sheet_one(a[0], a[1] if len(a) > 1 else "grey")
