"""Концепт-листы пилота П0 (D78) из кадров run.py: обычный Python + Pillow, без Blender.

  python scripts/blender/pilot/sheet.py [<ID> ...]

Без аргументов — все существа, у которых есть assets/concepts/monsters/pilot/raw/<ID>/ (или модуль в этой папке).
Пишет в assets/concepts/monsters/pilot/ (папка не в git):
  <ID>_concept.png    — разворот, морда, бег (шаг и перенос), скелет ног, глазами монстра, рост рядом с игроком,
                        силуэт, гэг (если run.py снял gag_*), заметки, палитра, счётчики и графа проверки;
  pilot_overview.png  — все существа рядом: 3/4 и бег (шаг).
Данные — raw/<ID>/meta.json (пишет run.py); если его нет — константы модуля читаются из исходника (ast, без запуска).
Графа проверки заполняется из raw/<ID>/checks.json, если он есть: {"likeness": "…", "moderation": "…"}.
Нет кадра — серая заглушка с подписью. Цвета редкостей — scripts/blender/stand_colors.py (D71, UITokens).
"""

import ast
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

for _stream in (sys.stdout, sys.stderr):  # русские строки в консоли Windows (cp1252) не должны ронять запуск
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # scripts/blender
try:
    import stand_colors as SC  # noqa: E402  (D71: цвета редкостей из UITokens)

    RARITY = {k: v[1] for k, v in SC.RARITY.items()}
except Exception as exc:  # лист всё равно собираем, бейдж серый
    print("stand_colors недоступен:", exc)
    RARITY = {}
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "assets", "concepts", "monsters", "pilot")
RAW = os.path.join(OUT, "raw")
FONT = "C:/Windows/Fonts/segoeui.ttf"
FONTB = "C:/Windows/Fonts/segoeuib.ttf"
BG, PANEL, INK, DIM = (24, 26, 36), (36, 39, 52), (240, 242, 248), (160, 166, 184)
HOLE, LINE = (62, 66, 82), (88, 94, 114)
RARITY_RU = {"Common": "Обычное", "Rare": "Редкое", "Epic": "Эпическое", "Legendary": "Легендарное",
             "Secret": "Секретное"}
NOTE = ("Черновой концепт П0: блок-аут в Blender, кольца D39 процедурные; не финальная модель, в Roblox не "
        "загружалось. Цвет и нормали запекаются позже.")
SKIP = {"run", "sheet", "__init__"}
GAG_VIEWS = (("gag_front", "Гэг: спереди"), ("gag_34", "Гэг: 3/4"), ("gag_side", "Гэг: сбоку"))  # как в run.py
W = 2400
M = 24  # поля
GAP = 12
# цвета разметки скелета — как в run.py (BONE_LEFT, BONE_RIGHT, JOINT_KNEE)
LEGEND = (((255, 199, 26), "жёлтые кости — левые ноги и руки (ближе к камере)"),
          ((38, 191, 255), "голубые кости — правые"),
          ((255, 46, 89), "красные шары — колени и локти; белые — другие суставы"))

_fonts = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        try:
            _fonts[key] = ImageFont.truetype(FONTB if bold else FONT, size)
        except OSError:
            _fonts[key] = ImageFont.load_default()
    return _fonts[key]


def hexrgb(h, default=(128, 128, 128)):
    h = str(h).strip().lstrip("#")
    try:
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return default


def wrap(draw, text, fnt, width):
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for word in para.split():
            test = (cur + " " + word).strip()
            if draw.textlength(test, font=fnt) <= width or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def text_block(draw, xy, text, fnt, width, fill=INK, gap=6):
    x, y = xy
    for line in wrap(draw, text, fnt, width):
        draw.text((x, y), line, font=fnt, fill=fill)
        y += fnt.size + gap
    return y


def text_height(draw, text, fnt, width, gap=6):
    return len(wrap(draw, text, fnt, width)) * (fnt.size + gap)


# ── Данные ────────────────────────────────────────────────────────────────────────────────────────────────────


def module_constants():
    """{ID: константы} из исходников модулей пилота (без импорта: там bpy)."""
    out = {}
    for fname in sorted(os.listdir(HERE)):
        name, ext = os.path.splitext(fname)
        if ext != ".py" or name in SKIP:
            continue
        try:
            tree = ast.parse(open(os.path.join(HERE, fname), encoding="utf-8").read())
        except (OSError, SyntaxError) as exc:
            print("не разобран", fname, exc)
            continue
        consts = {"module": name}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                key = node.targets[0].id
                if key in ("ID", "NAME_RU", "RARITY", "ZONE", "NOTES", "PALETTE", "POV_PITCH", "POV_LENS"):
                    try:
                        consts[key] = ast.literal_eval(node.value)
                    except ValueError:
                        pass
        out[str(consts.get("ID", name))] = consts
    return out


def load(cid, mods):
    meta = {"ID": cid, "files": {}, "counts": {}, "size": {}, "poses": {}, "warnings": [], "errors": []}
    meta.update(mods.get(cid, {}))
    path = os.path.join(RAW, cid, "meta.json")
    if os.path.exists(path):
        try:
            meta.update(json.load(open(path, encoding="utf-8")))
        except (OSError, ValueError) as exc:
            print(cid, "meta.json не прочитан:", exc)
    else:
        print(cid, "нет meta.json — run.py ещё не запускался; лист из констант модуля и заглушек")
    checks = os.path.join(RAW, cid, "checks.json")
    meta["checks"] = {}
    if os.path.exists(checks):
        try:
            meta["checks"] = json.load(open(checks, encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(cid, "checks.json не прочитан:", exc)
    return meta


def pov_caption(meta):
    """Подпись кадра pov: наклон и объектив модуля (POV_PITCH, POV_LENS), как в run.py; по умолчанию 15° и 24 мм."""
    def num(key, default):
        try:
            return float(meta.get(key, default))
        except (TypeError, ValueError):
            return float(default)

    lens, pitch = (f"{num(k, d):g}".replace(".", ",") for k, d in (("POV_LENS", 24), ("POV_PITCH", 15)))
    return f"Глазами монстра (поза бега, {lens} мм, {pitch}° вниз)"


def palette_items(pal):
    """[(ключ, hex, описание)] из {ключ: "RRGGBB" | "#RRGGBB" | (hex, описание)}."""
    items = []
    if not isinstance(pal, dict):
        return items
    for key, val in pal.items():
        desc = ""
        if isinstance(val, (list, tuple)):
            code = val[0] if val else "808080"
            desc = " ".join(str(v) for v in val[1:])
        else:
            code = val
        items.append((str(key), str(code).strip().lstrip("#").upper()[:6], desc))
    return items


def view_path(cid, view):
    p = os.path.join(RAW, cid, view + ".png")
    return p if os.path.exists(p) else None


# ── Рисование ─────────────────────────────────────────────────────────────────────────────────────────────────


def fit(path, w, h):
    im = Image.open(path).convert("RGB")
    k = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)


def image_box(sheet, dr, x, y, w, h, path, missing):
    """Кадр вписан в прямоугольник по центру; нет файла (или он битый) — серая заглушка с подписью."""
    if path:
        try:
            im = fit(path, w, h)
            sheet.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
            return
        except OSError as exc:
            print("битый кадр", path, exc)
    dr.rectangle((x, y, x + w - 1, y + h - 1), fill=HOLE)
    for i, line in enumerate(("нет кадра", missing)):
        f = font(26 if i == 0 else 20, i == 0)
        tw = dr.textlength(line, font=f)
        dr.text((x + (w - tw) / 2, y + h / 2 - 30 + i * 36), line, font=f, fill=DIM)


def panel(sheet, dr, x, y, w, h, cid, view, caption, cap=40):
    dr.rectangle((x, y, x + w - 1, y + h - 1), fill=PANEL)
    image_box(sheet, dr, x, y, w, h - cap, view_path(cid, view), view + ".png")
    dr.text((x + 12, y + h - cap + 4), caption, font=font(24, True), fill=INK)


def tick(dr, x, y, ok):
    """Квадрат 26 × 26 с зелёной галочкой (ok) или красным крестом."""
    dr.rectangle((x, y, x + 26, y + 26), outline=INK, width=2)
    if ok:
        dr.line((x + 5, y + 13, x + 11, y + 20, x + 22, y + 5), fill=(64, 200, 96), width=4)
    else:
        dr.line((x + 6, y + 6, x + 20, y + 20), fill=(230, 70, 70), width=4)
        dr.line((x + 20, y + 6, x + 6, y + 20), fill=(230, 70, 70), width=4)


def badge(dr, right, y, rarity):
    color = hexrgb(RARITY.get(rarity, "8A90A6"))
    label = RARITY_RU.get(rarity, str(rarity))
    f = font(30, True)
    tw = dr.textlength(label, font=f)
    x0 = right - tw - 48
    dr.rounded_rectangle((x0, y, right, y + 54), radius=14, fill=color)
    lum = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
    dr.text((x0 + 24, y + 7), label, font=f, fill=(20, 22, 30) if lum > 150 else (255, 255, 255))
    return x0


def header(dr, title, sub, rarity=None, width=W, height=110):
    dr.rectangle((0, 0, width, height), fill=PANEL)
    right = width - M
    if rarity:
        right = badge(dr, width - M, 26, rarity) - 20
    f = font(46, True)
    while dr.textlength(title, font=f) > right - 32 and f.size > 28:
        f = font(f.size - 2, True)
    dr.text((32, 12), title, font=f, fill=INK)
    dr.text((34, 72), sub, font=font(22), fill=DIM)


def fmt(v, nd=2):
    try:
        return f"{float(v):.{nd}f}".replace(".", ",")
    except (TypeError, ValueError):
        return "—"


def numbers_lines(meta):
    c, s = meta.get("counts") or {}, meta.get("size") or {}
    poses = meta.get("poses") or {}
    joints = len((poses.get("idle") or {}).get("joints") or [])
    knees = (poses.get("run_a") or {}).get("knees")
    tris = c.get("tris")
    lines = [
        f"Рост {fmt(s.get('height'))} ст. (игрок 5; в игре ≤ 5,5)",
        f"Площадка {fmt(s.get('width_x'))} × {fmt(s.get('length_y'))} ст. (≤ 3,7 × 3,7)",
        f"Треугольники {tris if tris is not None else '—'} (бюджет ≤ 3 500, Common ≈ 2 500; блок-аут)",
        f"Вершины {c.get('verts', '—')}, мешей {c.get('mesh_objects', '—')} (частей 10–25)",
        f"Суставов {joints}" + (f", колен и локтей в кадре {knees}" if knees is not None else ""),
    ]
    if meta.get("total_s") is not None:
        lines.append(f"Кадры: {len(meta.get('files') or {})} шт. за {fmt(meta['total_s'], 0)} с")
    return lines


def concept_sheet(cid, meta):
    name = meta.get("NAME_RU", cid)
    rarity = meta.get("RARITY", "Common")
    zone = meta.get("ZONE", "?")
    probe = Image.new("RGB", (8, 8))
    pdr = ImageDraw.Draw(probe)

    # высота нижнего ряда (заметки, палитра, проверка) — по тексту
    notes = [str(n) for n in (meta.get("NOTES") or [])] or ["(NOTES в модуле пусто)"]
    w_notes, w_pal = 1180, 560
    w_chk = W - 2 * M - w_notes - w_pal - 2 * GAP
    h_notes = 64 + sum(text_height(pdr, "• " + n, font(22), w_notes - 48, gap=5) + 6 for n in notes)
    pal = palette_items(meta.get("PALETTE"))
    h_pal = 64 + 44 * max(1, len(pal))
    quality = meta.get("QUALITY") or []
    h_chk = 64 + 44 * len(quality) + (16 if quality else 0) + 2 * 150
    h4 = max(h_notes, h_pal, h_chk) + 16

    y1 = 110 + 16
    h1 = 570
    y2 = y1 + h1 + GAP
    h2 = 420
    y3 = y2 + h2 + GAP
    h3 = 625
    gag = [v for v, _ in GAG_VIEWS if view_path(cid, v)]
    yg = y3 + h3 + GAP
    hg = 560 if gag else 0
    y4 = yg + (hg + GAP if gag else 0)
    H = y4 + h4 + 60
    sheet = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(sheet)
    header(dr, f"{name} — концепт П0 (D78)",
           f"{cid} · зона {zone} · {RARITY_RU.get(rarity, rarity)} · ходит на ногах с коленом, уровень босса",
           rarity)

    # 1) разворот в покое
    pw = (W - 2 * M - 4 * GAP) // 5
    for i, (view, cap) in enumerate((("idle_front", "Спереди"), ("idle_34", "3/4"), ("idle_side", "Сбоку"),
                                     ("idle_back", "Сзади"), ("idle_34back", "3/4 сзади"))):
        panel(sheet, dr, M + i * (pw + GAP), y1, pw, h1, cid, view, cap)

    # 2) морда, бег, скелет
    x = M
    for view, cap, w in (("face", "Морда", 420), ("run_a", "Бег: шаг", 470), ("run_b", "Бег: перенос", 470),
                         ("skeleton_a", "Скелет ног (колени): шаг", 470),
                         ("skeleton_b", "Скелет ног: перенос", W - M - (M + 420 + 3 * 470 + 4 * GAP))):
        panel(sheet, dr, x, y2, w, h2, cid, view, cap)
        x += w + GAP

    # 3) глазами монстра, рост, силуэт и цифры
    panel(sheet, dr, M, y3, 1040, h3, cid, "pov", pov_caption(meta))
    panel(sheet, dr, M + 1040 + GAP, y3, 780, h3, cid, "scale", "Рост рядом с игроком (серая фигура — 5 ст.)")
    nx = M + 1040 + 780 + 2 * GAP
    nw = W - M - nx
    dr.rectangle((nx, y3, nx + nw - 1, y3 + h3 - 1), fill=PANEL)
    dr.text((nx + 16, y3 + 10), "Силуэт: спереди · сбоку · сзади", font=font(22, True), fill=INK)
    sw = (nw - 32 - 2 * 8) // 3
    for i, view in enumerate(("sil_front", "sil_side", "sil_back")):
        image_box(sheet, dr, nx + 16 + i * (sw + 8), y3 + 44, sw, 200, view_path(cid, view), view)
    yy = y3 + 258
    for line in numbers_lines(meta):
        yy = text_block(dr, (nx + 16, yy), line, font(19), nw - 32, fill=INK, gap=3) + 2
    yy += 8
    for rgb, line in LEGEND:
        dr.rectangle((nx + 16, yy + 6, nx + 40, yy + 18), fill=rgb)
        yy = text_block(dr, (nx + 50, yy), line, font(18), nw - 66, fill=DIM, gap=3) + 2

    # 3б) гэг (такт тишины): три вида позы gag и её описание — если run.py снял их
    if gag:
        gw = 520
        for i, (view, cap) in enumerate(GAG_VIEWS):
            panel(sheet, dr, M + i * (gw + GAP), yg, gw, hg, cid, view, cap)
        tx = M + 3 * (gw + GAP)
        tw = W - M - tx
        dr.rectangle((tx, yg, tx + tw - 1, yg + hg - 1), fill=PANEL)
        dr.text((tx + 16, yg + 10), "Гэг — такт тишины перед раскрытием", font=font(24, True), fill=INK)
        yy = yg + 52
        sg = meta.get("size_gag") or {}
        if sg:
            yy = text_block(dr, (tx + 16, yy), f"Рост в позе гэга {fmt(sg.get('height'))} ст. (≤ 4,5)", font(20),
                            tw - 32, fill=INK, gap=4) + 8
        for n in notes:
            if n.lower().startswith("гэг"):
                yy = text_block(dr, (tx + 16, yy), n, font(19), tw - 32, fill=DIM, gap=4) + 6

    # 4) заметки, палитра, проверка
    dr.rectangle((M, y4, M + w_notes - 1, y4 + h4 - 1), fill=PANEL)
    dr.text((M + 20, y4 + 12), "Замысел", font=font(28, True), fill=INK)
    yy = y4 + 60
    for n in notes:
        yy = text_block(dr, (M + 24, yy), "• " + n, font(22), w_notes - 48, fill=INK, gap=5) + 6
    px = M + w_notes + GAP
    dr.rectangle((px, y4, px + w_pal - 1, y4 + h4 - 1), fill=PANEL)
    dr.text((px + 20, y4 + 12), "Палитра", font=font(28, True), fill=INK)
    yy = y4 + 60
    if not pal:
        dr.text((px + 20, yy), "(PALETTE в модуле пусто)", font=font(20), fill=DIM)
    for key, code, desc in pal:
        dr.rectangle((px + 20, yy, px + 76, yy + 34), fill=hexrgb(code), outline=(0, 0, 0))
        label = f"#{code}  {key}" + (f" — {desc}" if desc else "")
        if dr.textlength(label, font=font(20)) > w_pal - 110:
            while dr.textlength(label + "…", font=font(20)) > w_pal - 110 and len(label) > 12:
                label = label[:-1]
            label = label.rstrip() + "…"
        dr.text((px + 90, yy + 4), label, font=font(20), fill=INK)
        yy += 44
    cx = px + w_pal + GAP
    dr.rectangle((cx, y4, cx + w_chk - 1, y4 + h4 - 1), fill=PANEL)
    dr.text((cx + 20, y4 + 12), "Проверка", font=font(28, True), fill=INK)
    checks = meta.get("checks") or {}
    yy = y4 + 64
    for item in quality:  # чек-лист качества D99 (docs/CREATURE_QUALITY.md) с галочками
        label, ok = str(item[0]), bool(item[1])
        tick(dr, cx + 20, yy + 2, ok)
        dr.text((cx + 60, yy), label, font=font(22, True), fill=INK)
        yy += 44
    if quality:
        yy += 16
    for key, label in (("likeness", "сходство с известными персонажами — …"),
                       ("moderation", "модерация (люди, черепа, оружие, логотипы) — …")):
        dr.rectangle((cx + 20, yy + 4, cx + 46, yy + 30), outline=INK, width=2)
        yy2 = text_block(dr, (cx + 60, yy), label, font(22, True), w_chk - 84, fill=INK, gap=4)
        answer = str(checks.get(key, "")).strip()
        if answer:
            text_block(dr, (cx + 60, yy2 + 4), answer, font(20), w_chk - 84, fill=DIM, gap=4)
        else:
            for k in range(2):
                ly = yy2 + 30 + k * 34
                dr.line((cx + 60, ly, cx + w_chk - 24, ly), fill=LINE, width=2)
        yy += 150
    text_block(dr, (M, H - 44), NOTE, font(20), W - 2 * M, fill=DIM)
    return sheet


def overview(ids, metas):
    label_w, w34, h_row, wrun = 300, 440, 550, 688
    width = M + label_w + GAP + w34 + GAP + wrun + M
    H = 110 + 16 + len(ids) * (h_row + GAP) + 50
    sheet = Image.new("RGB", (width, H), BG)
    dr = ImageDraw.Draw(sheet)
    header(dr, "Пилот П0 (D78) — существа рядом", "3/4 в покое и бег сбоку (шаг); черновые блок-ауты, не финал",
           width=width)
    y = 126
    for cid in ids:
        meta = metas[cid]
        rarity = meta.get("RARITY", "Common")
        col = hexrgb(RARITY.get(rarity, "8A90A6"))
        dr.rectangle((M, y, M + label_w - 1, y + h_row - 1), fill=PANEL)
        dr.rectangle((M, y, M + 8, y + h_row - 1), fill=col)
        title = str(meta.get("NAME_RU", cid))
        fs = 30  # длинное слово («Автомат-пожиратель») целиком в колонку
        while fs > 18 and max(dr.textlength(wd, font=font(fs, True)) for wd in title.split() or [" "]) > label_w - 40:
            fs -= 1
        yy = text_block(dr, (M + 24, y + 18), title, font(fs, True), label_w - 40, gap=4)
        dr.text((M + 24, yy + 8), RARITY_RU.get(rarity, rarity), font=font(24, True), fill=col)
        size = meta.get("size") or {}
        info = [f"{cid}", f"зона {meta.get('ZONE', '?')}", f"рост {fmt(size.get('height'))} ст."]
        tris = (meta.get("counts") or {}).get("tris")
        if tris is not None:
            info.append(f"{tris} тр.")
        yy += 50
        for line in info:
            dr.text((M + 24, yy), line, font=font(21), fill=DIM)
            yy += 30
        x = M + label_w + GAP
        panel(sheet, dr, x, y, w34, h_row, cid, "idle_34", "3/4")
        panel(sheet, dr, x + w34 + GAP, y, wrun, h_row, cid, "run_a", "Бег: шаг")
        y += h_row + GAP
    return sheet


def main(argv):
    mods = module_constants()
    if argv:
        ids = list(argv)
    else:
        found = set(mods)
        if os.path.isdir(RAW):
            found |= {d for d in os.listdir(RAW) if os.path.isdir(os.path.join(RAW, d))}
        ids = sorted(found)
    if not ids:
        print("нет существ: ни модулей в", HERE, "ни папок в", RAW)
        return 1
    os.makedirs(OUT, exist_ok=True)
    metas = {}
    for cid in ids:
        meta = load(cid, mods)
        metas[cid] = meta
        path = os.path.join(OUT, f"{cid}_concept.png")
        concept_sheet(cid, meta).save(path)
        missing = [v for v in ("idle_front", "idle_34", "idle_side", "idle_back", "idle_34back", "face", "run_a",
                               "run_b", "skeleton_a", "skeleton_b", "pov", "scale") if not view_path(cid, v)]
        print(f"{cid}: {path}" + (f" (заглушки: {', '.join(missing)})" if missing else ""))
        for line in meta.get("warnings") or []:
            print("   предупреждение:", line)
        for line in meta.get("errors") or []:
            print("   ошибка прогона:", line)
    path = os.path.join(OUT, "pilot_overview.png")
    overview(ids, metas).save(path)
    print("обзор:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
