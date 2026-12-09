"""Кадры листа-витрины набора босса D99 (boss_kit.py): каждая деталь — отдельный кадр в студии концептов.

Запуск (из корня репозитория, Blender в фоне; тяжёлое — по одному):
  "C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe" --background --factory-startup ^
      --python scripts/blender/pilot/boss_kit_render.py -- <репо> [id ...]
Без id — все детали. Кадры — assets/concepts/monsters/pilot/raw/boss_kit/<id>.png (папка не в git) и kit.json
(подписи, разделы, темы, треугольники, палитры зон) для листа boss_kit_sheet.py.
Свет и студия — как у концептов монстров (art_style.Preview), деталь стоит на полу, камера 3/4 спереди слева.
Зависит от Blender, scripts/blender/pilot/boss_kit.py, d99_kit.py, d39_limbs.py.
"""

import json
import math
import os
import sys
import time

import bpy
from mathutils import Matrix, Vector

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import boss_kit as K  # noqa: E402
import d39_limbs as L  # noqa: E402
import d99_kit as D  # noqa: E402

REPO = os.path.abspath(argv[0]) if argv else os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ONLY = set(argv[1:])
OUT = os.path.join(REPO, "assets", "concepts", "monsters", "pilot", "raw", "boss_kit")
RES = (560, 560)
S = K.S
at = K.at


def plate(a, key, w, h, depth=0.3):
    """Подложка детали: передняя грань — y = 0."""
    a.box(key, -w / 2, w / 2, 0.0, depth, -h / 2, h / 2)


def stub(a, key, r_top, r_bot, length=1.0):
    """Голень над стопой (d39_limbs.limb): звено уходит в стопу без диска."""
    L.limb(a, key, length, r_top, r_bot, tiers=2, cap=0.7, tail=0.35, sx=0.9, matrix=Matrix.Translation((0, 0, length)))


# ── Детали ──────────────────────────────────────────────────────────────────────────────────────────────────────


def t_eye(look=(0.0, 0.0), h=0.7, cut=0.0, round_iris=False, cover=None):
    def build(P):
        a = P("Eye")
        plate(a, "main", 1.5, 1.2)
        K.eye(a, look, h, cut, round_iris, m=at(0, -0.06, 0))
        if cover is not None:
            K.lid(a, 1, h, cover, m=at(0, -0.06, 0))
        return [a]
    return build


def t_lids(P):
    a = P("Lids")
    plate(a, "main", 3.9, 1.3)
    for i, cover in enumerate((0.0, 0.5, 1.0)):
        K.eye(a, m=at(-1.25 + 1.25 * i, -0.06, 0))
        K.lid(a, 1, cover=cover, m=at(-1.25 + 1.25 * i, -0.06, 0))
    return [a]


def t_brows(mood):
    def build(P):
        a = P("Brows")
        plate(a, "main", 2.7, 1.9)
        for s in (1, -1):
            K.eye(a, m=at(s * 0.62, -0.06, -0.15))
            K.lid(a, s, cover=0.15, m=at(s * 0.62, -0.06, -0.15))
            K.brow(a, s, mood, m=at(s * 0.66, -0.16, 0.55))
        return [a]
    return build


def t_nose(kind):
    def build(P):
        a = P("Nose")
        plate(a, "light", 1.5, 1.1)
        K.nose(a, kind, key="mainL" if kind == "pig" else "nose", m=at(0, 0.05, 0))
        return [a]
    return build


def t_mouth(kind):
    def build(P):
        a = P("Mouth")
        plate(a, "light", 1.6, 1.0)
        K.mouth(a, kind)
        return [a]
    return build


def t_cheek(kind):
    def build(P):
        a = P("Cheek")
        plate(a, "main", 1.4, 1.0)
        if kind == "blush":
            K.cheek(a, 1, "blush", m=at(0, 0, 0))
        else:
            for s in (1, -1):
                K.cheek(a, s, "tuft", key="main", m=at(s * 0.62, 0.12, 0))
        return [a]
    return build


# ── Морды в сборе: голова-болванка + детали набора по FaceLayout ───────────────────────────────────────────────

FACE_LAYOUT = K.FaceLayout(front=-0.07, eye=(0.4, 0.95), eye_w=0.5, brow=(0.04, 0.38), nose=(0.56, 0.42),
                           nose_y=-0.3, mouth=(0.32, 0.8), mouth_y=-0.4, cheek=(0.7, 0.42, 0.3), cheek_y=-0.1)


def t_face(brows, mouth, nose, cover, cheek=None, look=(0.0, 0.0), round_iris=False):
    def build(P):
        head, lids = P("Head"), P("Lids")
        F = FACE_LAYOUT
        head.box("main", -0.85, 0.85, 0.0, 1.3, -0.05, 1.5)  # череп
        K.oct_y(head, "main", -0.98, 0.98, -0.05, 0.78, 0.2, -0.1, 0.9)  # щёки
        head.box("main", -0.8, 0.8, -0.06, 0.3, 1.2, 1.38)  # надбровье
        K.oct_y(head, "light", -0.6, 0.6, 0.06, 0.6, 0.16, -0.32, -0.05)  # морда двумя ступенями
        K.oct_y(head, "light", -0.46, 0.46, 0.1, 0.58, 0.12, -0.4, -0.3)
        for s in (1, -1):
            mm = at(s * 0.66, 0.5, 1.5, roll=s * 18)
            head.prism("main", K.regular_oct(0, 0.12, 0.26), -0.1, 0.1, axis="y", matrix=mm)  # ухо
            head.prism("pad", K.regular_oct(0, 0.1, 0.14), -0.125, -0.1, axis="y", bevel=0, matrix=mm)
            K.eye(head, look, round_iris=round_iris, cut=0.2 if round_iris else 0.0, m=F.eye(s))
            K.lid(lids, s, cover=cover, m=F.eye(s))
            K.brow(lids, s, brows[0] if s == 1 else brows[1], m=F.brow(s))
            if cheek:
                K.cheek(head, s, cheek, key="blush" if cheek == "blush" else "main", m=F.cheek(s))
        K.nose(head, nose, key="mainL" if nose == "pig" else "nose", m=F.nose())
        K.mouth(head, mouth, m=F.mouth())
        return [head, lids]
    return build


# ── Лапы ───────────────────────────────────────────────────────────────────────────────────────────────────────


def t_paw(kind):
    def build(P):
        a = P("Paw")
        if kind in ("cat", "dog"):
            stub(a, "main", 0.46, 0.42)
            K.paw_cat(a, claws=kind == "dog")
        elif kind == "hoof":
            stub(a, "main", 0.32, 0.28)
            K.hoof(a, band="metal")
        elif kind == "bird":
            stub(a, "beak", 0.23, 0.2)
            K.bird_foot(a)
        elif kind == "lizard":
            stub(a, "main", 0.32, 0.28)
            K.lizard_foot(a)
        else:
            stub(a, "main", 0.46, 0.44)
            K.column_foot(a)
        return [a]
    return build


# ── Украшения ───────────────────────────────────────────────────────────────────────────────────────────────────


def head_block(a):
    a.box("main", -0.53, 0.53, -0.4, 0.4, -0.9, 0.04)


def t_crown(kind):
    def build(P):
        a = P("Crown")
        head_block(a)
        K.crown(a, kind)
        return [a]
    return build


def t_circlet(P):
    a = P("Circlet")
    head_block(a)
    K.circlet(a, m=at(0, 0, -0.3))
    return [a]


def t_bib(pendant):
    def build(P):
        a = P("Bib")
        plate(a, "light" if pendant == "horseshoe" else "main", 1.6, 1.9)
        K.bib(a, pendant, m=at(0, -0.15, 0.3))
        return [a]
    return build


def t_cuff(P):
    a = P("Cuff")
    stub(a, "main", 0.46, 0.42)
    K.paw_cat(a)
    K.cuff(a, r=0.45, h=0.25, m=at(0, -0.05, 0.105))
    return [a]


def t_belt(P):
    a = P("Belt")
    K.oct_y(a, "main", -0.9, 0.9, -0.68, 0.68, 0.2, -0.8, 0.8)
    K.belt(a)
    return [a]


def t_tail_ring(P):
    a = P("TailRing")
    K.bar(a, "main", (0, 0, -0.6), (0, 0, 0.7), 0.3)
    K.tail_ring(a)
    return [a]


def t_gems(P):
    a = P("Gems")
    plate(a, "main", 2.1, 0.9)
    for x, cut in ((-0.65, "oct"), (0.0, "drop"), (0.65, "diamond")):
        K.gem(a, 0.2, cut, m=at(x, -0.03, 0.0))
    return [a]


def t_fan(P):
    a = P("Fan")
    K.oct_y(a, "main", -0.75, 0.75, -0.7, 0.7, 0.26, -0.3, 0.3)
    K.ray_fan(a, m=at(0, 0.05, 0))
    return [a]


# ── Узоры ───────────────────────────────────────────────────────────────────────────────────────────────────────


def t_pattern(kind):
    def build(P):
        a = P("Pattern")
        plate(a, "main", 1.7, 1.3)
        if kind == "bolt":
            K.bolt(a, size=1.0)
        elif kind == "stripes":
            K.stripes(a, w=1.4, h=1.0, n=4)
        elif kind == "rows":
            K.rows(a, w=1.4, h=1.0, nx=5, ny=4, alt="metal")
        elif kind == "spots":
            K.spots(a, w=1.4, h=1.05, n=7, ring="dark")
        else:
            K.edge(a, length=1.5, m=at(0, 0, 0))
        return [a]
    return build


# (id, раздел, подпись, тема, построитель)
ITEMS = [
    ("eye_square", "face", "Глаз: квадратная радужка (Царь)", "junk_magnet", t_eye()),
    ("eye_round", "face", "Глаз круглый, h 0,9", "flea_crystal", t_eye(h=0.9, cut=0.22, round_iris=True)),
    ("eye_look", "face", "Взгляд вбок + веко 0,35", "metro_lantern", t_eye(look=(0.13, -0.04), cover=0.35)),
    ("lids", "face", "Веко: открыт / 0,5 / закрыт", "junk_rust", t_lids),
    ("brow_calm", "face", "Брови обычные", "junk_scrap", t_brows("calm")),
    ("brow_kind", "face", "Брови домиком", "junk_magnet", t_brows("kind")),
    ("brow_angry", "face", "Брови сердитые", "junk_mazut", t_brows("angry")),
    ("brow_surprised", "face", "Брови удивлённые", "flea_crystal", t_brows("surprised")),
    ("nose_cat", "face", "Нос кошачий (Царь)", "junk_magnet", t_nose("cat")),
    ("nose_dog", "face", "Нос собачий", "junk_rust", t_nose("dog")),
    ("nose_pig", "face", "Пятачок", "metro_mould", t_nose("pig")),
    ("mouth_smile", "face", "Рот: улыбка «W»", "junk_magnet", t_mouth("smile")),
    ("mouth_open", "face", "Рот открытый", "flea_brass", t_mouth("open")),
    ("mouth_surprised", "face", "Рот удивлённый «О»", "flea_crystal", t_mouth("surprised")),
    ("mouth_sly", "face", "Рот хитрый", "flea_velvet", t_mouth("sly")),
    ("mouth_grin", "face", "Рот: широкая улыбка", "metro_tile", t_mouth("grin")),
    ("cheek_blush", "face", "Щека: румянец", "flea_velvet", t_cheek("blush")),
    ("cheek_tuft", "face", "Щёки: мягкие пучки", "metro_stone", t_cheek("tuft")),
    ("face_kind", "faces", "Добрый: домиком, «W», кошачий нос", "junk_magnet",
     t_face(("kind", "kind"), "smile", "cat", 0.2)),
    ("face_angry", "faces", "Сердитый: брови вниз, широкая улыбка", "junk_mazut",
     t_face(("angry", "angry"), "grin", "dog", 0.32, cheek="tuft")),
    ("face_surprised", "faces", "Удивлённый: «О», круглые глаза", "flea_crystal",
     t_face(("surprised", "surprised"), "surprised", "cat", 0.0, cheek="blush", round_iris=True)),
    ("face_sly", "faces", "Хитрый: бровь вверх, ухмылка", "flea_velvet",
     t_face(("calm", "angry"), "sly", "cat", 0.4, look=(-0.12, 0.0))),
    ("face_happy", "faces", "Радостный: открытый рот, пятачок", "metro_mould",
     t_face(("kind", "kind"), "open", "pig", 0.12, cheek="blush")),
    ("face_sleepy", "faces", "Сонный: веки 0,55, нос собачий", "metro_lantern",
     t_face(("calm", "calm"), "smile", "dog", 0.55)),
    ("paw_cat", "paws", "Лапа кошачья (Царь)", "junk_magnet", t_paw("cat")),
    ("paw_dog", "paws", "Лапа собачья, когти", "junk_rust", t_paw("dog")),
    ("paw_hoof", "paws", "Копыто раздвоенное", "flea_brass", t_paw("hoof")),
    ("paw_bird", "paws", "Лапа птичья", "flea_velvet", t_paw("bird")),
    ("paw_lizard", "paws", "Лапа ящера", "metro_mould", t_paw("lizard")),
    ("paw_column", "paws", "Нога-колонна, 3 ногтя", "metro_stone", t_paw("column")),
    ("crown_nuts", "gear", "Корона из гаек (Царь)", "junk_magnet", t_crown("nuts")),
    ("crown_points", "gear", "Корона с зубцами", "flea_velvet", t_crown("points")),
    ("circlet", "gear", "Обруч с камнями", "flea_crystal", t_circlet),
    ("bib_gem", "gear", "Нагрудник с подвеской", "flea_malachite", t_bib("gem")),
    ("bib_horseshoe", "gear", "Нагрудник с подковой (Царь)", "junk_magnet", t_bib("horseshoe")),
    ("cuff", "gear", "Манжета на лапе", "junk_rust", t_cuff),
    ("belt", "gear", "Пояс с пряжкой", "metro_lantern", t_belt),
    ("tail_ring", "gear", "Кольцо на хвост", "junk_mazut", t_tail_ring),
    ("gems", "gear", "Самоцветы: 8 граней, капля, ромб", "metro_stone", t_gems),
    ("ray_fan", "gear", "Веер лучей (грива, воротник)", "junk_magnet", t_fan, (0.0, 0.12)),
    ("pat_bolt", "patterns", "Молния", "junk_magnet", t_pattern("bolt")),
    ("pat_stripes", "patterns", "Полосы ровные", "junk_rust", t_pattern("stripes")),
    ("pat_rows", "patterns", "Ряды (заклёпки, чешуя)", "junk_scrap", t_pattern("rows")),
    ("pat_spots", "patterns", "Пятна с каймой", "metro_mould", t_pattern("spots")),
    ("pat_edge", "patterns", "Кромка D39 сплошная", "flea_velvet", t_pattern("edge")),
]


def bounds(objs):
    co = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    return Vector([min(c[i] for c in co) for i in range(3)]), Vector([max(c[i] for c in co) for i in range(3)])


def render(item):
    ident, cat, label, theme, fn = item[:5]
    az_deg, el = item[5] if len(item) > 5 else (28.0, 0.32)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = D.collection()
    factory = D.part_factory("Kit_" + ident, K.palette(theme), K.RINGS)

    def part(name):
        return factory(name, None)

    arts = D.lean(fn, part)
    objs = [D.C.finish(a, col) for a in arts]
    lo, hi = bounds(objs)
    rig = bpy.data.objects.new("Rig", None)
    col.objects.link(rig)
    for o in objs:
        o.parent = rig
    rig.location = (-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)
    bpy.context.view_layer.update()
    lo, hi = bounds(objs)
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    prev = S.Preview(col)
    k = max(radius / 3.0, 0.35)  # свет студии рассчитан на монстра ростом ~6: ближе к мелкой детали
    for i, (light, loc) in enumerate(prev.lights):
        light.data.energy *= k * k
        prev.lights[i] = (light, loc * k)
    prev.aim_lights(Vector((0, 0, 0)))
    for light, loc in prev.lights:
        light.rotation_euler = (light.location - centre).to_track_quat("Z", "Y").to_euler()
    az = math.radians(az_deg)
    d = Vector((math.sin(az), -math.cos(az), el)).normalized()
    eye = centre + d * radius * 3.05
    path = os.path.join(OUT, ident + ".png")
    prev.shot(path, tuple(eye), tuple(centre), 50, RES)
    tris = sum(a.stats["tris"] for a in arts)
    return {"id": ident, "cat": cat, "label": label, "theme": theme, "theme_ru": K.PALETTES[theme][1], "tris": tris,
            "file": ident + ".png"}


def main():
    os.makedirs(OUT, exist_ok=True)
    meta_path = os.path.join(OUT, "kit.json")
    old = {}
    if ONLY and os.path.exists(meta_path):
        old = {it["id"]: it for it in json.load(open(meta_path, encoding="utf-8"))["items"]}
    items = []
    t0 = time.time()
    for item in ITEMS:
        if ONLY and item[0] not in ONLY:
            if item[0] in old:
                items.append(old[item[0]])
            continue
        t = time.time()
        try:
            info = render(item)
        except Exception as exc:  # одна сломанная деталь не роняет витрину
            import traceback
            traceback.print_exc()
            info = {"id": item[0], "cat": item[1], "label": item[2], "theme": item[3], "error": repr(exc)}
        items.append(info)
        print("KIT", item[0], info.get("tris"), info.get("error", ""), f"{time.time() - t:.1f} c", flush=True)
    pals = {t: {"zone": v[0], "zone_ru": K.ZONES[v[0]], "name": v[1], "base": dict(zip(K.BASE_KEYS, v[2:8])),
                "iris": v[8]} for t, v in K.PALETTES.items()}
    json.dump({"items": items, "palettes": pals, "face": K.FACE}, open(meta_path, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("KIT_OK", len(items), f"{time.time() - t0:.0f} c")


main()
