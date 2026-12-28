"""Общий стиль произведений искусства D39 (эталон — ваза v13, scripts/blender/art_v13_rings.py).

Инструменты, а не генератор: геометрию каждого произведения проектирует свой скрипт (art_boss<N>.py), отсюда берёт
блоки, призмы, пиксельные накладки, кольца D39, развёртку, запекание, экспорт и проверочные рендеры.

Стиль D39: блоки с острыми рёбрами (фаска BEVEL в один сегмент), яркие чистые цвета; на крупных деталях — отдельные
скруглённые квадраты-контуры (тонкое вдавленное кольцо, шаг RING["step"]) одного масштаба на всей модели: проекция по
осям объекта, квадраты обрезаются краями деталей. Мелкие детали-накладки — гладкие. Картина — изображение на холсте
(paint_image), его остров в развёртке крупнее остальных (uv_boost), чтобы картина была чёткой.
Модель — один меш; цвет, окклюзия и нормали запекаются в карты TEX × TEX для SurfaceAppearance; шероховатость общая
(константа 0.5, уже загружена: ROUGHNESS_ID). Подвижный персонаж (босс) — тот же меш с группами деталей (Art.group):
после запекания split_groups режет его на части с точками вращения для Motor6D (D18).

Координаты Blender: z вверх, лицевая сторона смотрит в -y, 1 единица = 1 стад, низ модели на z = 0.
Studio: (x, y, z) Blender → (x, z, -y) Roblox; экспорт FBX (-Z вперёд, Y вверх).
Зависит только от Blender (bpy, bmesh, numpy).
"""

import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

TEX = 1024
BEVEL = 0.012  # рёбра почти острые: тонкий блик на ребре
RING = {"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.03, "dark": 0.22}  # D39
AO_MIX = 0.72  # итоговый цвет = цвет × (AO_MIX + (1 − AO_MIX) × окклюзия)
ROUGHNESS_ID = "rbxassetid://120633114716941"  # константа 0.5 (загружена с вазой v12/v13)
EPS = 1e-4


# ── Цвет ─────────────────────────────────────────────────────────────────────────────────────────────────────


def rgb(code):
    return [int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)]


def lin(code):
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb(code)]


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


# ── Материалы для запекания ──────────────────────────────────────────────────────────────────────────────────


def _math(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _flat_material(name, code):
    """Сплошной цвет; для запекания тот же цвет идёт в эмиссию."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*lin(code), 1)
    bsdf.inputs["Emission Color"].default_value = (*lin(code), 1)
    bsdf.inputs["Roughness"].default_value = 0.5
    nt.nodes.new("ShaderNodeTexImage").name = "BakeTarget"
    return mat


def _face_coords(nt, mid=None):
    """(u, v, top) рисунка: на боковых гранях u — вдоль грани (по касательной), v — высота; сверху u, v = x, y.
    mid — отступ, вокруг которого стоит сетка по x у парных деталей (середина ноги), левая и правая зеркальны; тройка
    (x, y, z) мира — центр квадрата по всем осям (z ставит _ring_material)."""
    p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], p.inputs["Vector"])
    n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"], n.inputs["Vector"])
    px, py, pz = p.outputs["X"], p.outputs["Y"], p.outputs["Z"]
    if isinstance(mid, tuple):
        py = _math(nt, "SUBTRACT", py, mid[1])
        mid = mid[0]
    if mid is not None:
        px = _math(nt, "SUBTRACT", _math(nt, "ABSOLUTE", px), mid)
    nx, ny, nz = n.outputs["X"], n.outputs["Y"], n.outputs["Z"]
    top = _math(nt, "GREATER_THAN", _math(nt, "ABSOLUTE", nz), 0.7)
    flat = _math(nt, "MAXIMUM", _math(nt, "SQRT", _math(nt, "ADD", _math(nt, "MULTIPLY", nx, nx),
                                                          _math(nt, "MULTIPLY", ny, ny))), 0.01)
    along = _math(nt, "DIVIDE", _math(nt, "SUBTRACT", _math(nt, "MULTIPLY", py, nx), _math(nt, "MULTIPLY", px, ny)), flat)
    u = _math(nt, "ADD", along, _math(nt, "MULTIPLY", top, _math(nt, "SUBTRACT", px, along)))
    v = _math(nt, "ADD", pz, _math(nt, "MULTIPLY", top, _math(nt, "SUBTRACT", py, pz)))
    return u, v, top


def _flame_color(nt, code, patch):
    """Подпалины языками: пояса поперёк тела с острыми зубцами вверх и вниз разной длины; на каждой грани — свой сдвиг."""
    u, v, _ = _face_coords(nt)
    width, step = patch["flame"]
    seed = patch.get("seed", 0.0)
    col = nt.nodes.new("ShaderNodeRGB").outputs[0]
    col.default_value = (*lin(code), 1)

    def noise(*xyz):
        cv, wn = nt.nodes.new("ShaderNodeCombineXYZ"), nt.nodes.new("ShaderNodeTexWhiteNoise")
        wn.noise_dimensions = "3D"
        for slot, q in zip("XYZ", xyz):
            if isinstance(q, (int, float)):
                cv.inputs[slot].default_value = q
            else:
                nt.links.new(q, cv.inputs[slot])
        nt.links.new(cv.outputs["Vector"], wn.inputs["Vector"])
        return wn.outputs["Value"]

    def mul(p, q):
        return _math(nt, "MULTIPLY", p, q)

    def add(p, q):
        return _math(nt, "ADD", p, q)
    for i, (tone, half, grow, shift) in enumerate(patch["tones"]):
        uu = _math(nt, "DIVIDE", add(u, seed + 0.31 * i), width * (1 + 0.23 * i))
        n = _math(nt, "FLOOR", uu)
        tri = _math(nt, "SUBTRACT", 1.0, _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", mul(_math(nt, "FRACT", uu), 2.0), 1.0)))
        vv = add(_math(nt, "DIVIDE", v, step), shift + seed)
        row = _math(nt, "FLOOR", vv)
        off = _math(nt, "SUBTRACT", _math(nt, "FRACT", vv), 0.5)
        up = _math(nt, "GREATER_THAN", off, 0.0)
        reach = add(half, mul(mul(tri, noise(n, row, add(up, seed + i))), grow))
        inside = _math(nt, "LESS_THAN", _math(nt, "ABSOLUTE", off), reach)
        m = nt.nodes.new("ShaderNodeMixRGB")
        m.inputs["Color2"].default_value = (*lin(tone), 1)
        nt.links.new(inside, m.inputs["Fac"])
        nt.links.new(col, m.inputs["Color1"])
        col = m.outputs["Color"]
    return col


def _stripe_color(nt, code, patch):
    """Тигровые полосы (новый пёс, D142): длинные рваные полосы поперёк тела, край — прямые острые зубцы разной длины,
    вниз длиннее, чем вверх. Всё считается по месту в пространстве, а не по граням: полоса идёт через рёбра и не дробится
    в «камуфляж». patch["stripe"]: step — шаг полос в стадах; dir — направление поперёк полос; along — вдоль полосы;
    tones — список (hex, полуширина в долях шага, зубцы вниз, зубцы вверх); tooth — полуширина зубца в стадах;
    wave — изгиб полосы в долях шага, tear — насколько полоса сужается и рвётся (доля полуширины)."""
    st, seed = patch["stripe"], patch.get("seed", 0.0)
    pos = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]

    def add(p, q):
        return _math(nt, "ADD", p, q)

    def mul(p, q):
        return _math(nt, "MULTIPLY", p, q)

    def dot(way):
        d = nt.nodes.new("ShaderNodeVectorMath")
        d.operation = "DOT_PRODUCT"
        nt.links.new(pos, d.inputs[0])
        d.inputs[1].default_value = way
        return d.outputs["Value"]

    def soft(scale, shift):  # плавный шум −0.5…0.5
        n, m = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMapping")
        nt.links.new(pos, m.inputs["Vector"])
        m.inputs["Scale"].default_value = (scale,) * 3
        m.inputs["Location"].default_value = (seed * 7.1 + shift, seed * 3.7 + shift * 2.3, seed * 5.3)
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 0.0
        nt.links.new(m.outputs["Vector"], n.inputs["Vector"])
        return _math(nt, "SUBTRACT", n.outputs["Fac"], 0.5)

    def rnd(n, row, k):
        cv, wn = nt.nodes.new("ShaderNodeCombineXYZ"), nt.nodes.new("ShaderNodeTexWhiteNoise")
        wn.noise_dimensions = "3D"
        nt.links.new(n, cv.inputs["X"])
        nt.links.new(row, cv.inputs["Y"])
        cv.inputs["Z"].default_value = k + seed
        nt.links.new(cv.outputs["Vector"], wn.inputs["Vector"])
        return wn.outputs["Value"]

    def zig(q, row, k):  # ломаная: чётные точки — впадины, нечётные — острия разной длины, 0…1
        q = add(q, 0.37 * k)
        n = _math(nt, "FLOOR", q)
        f = _math(nt, "SUBTRACT", q, n)

        def peak(m):
            tip = _math(nt, "ABSOLUTE", _math(nt, "MODULO", m, 2.0))
            return add(mul(rnd(m, row, k), add(0.12, mul(tip, 0.6))), mul(tip, 0.28))
        a, b = peak(n), peak(add(n, 1.0))
        return add(a, mul(_math(nt, "SUBTRACT", b, a), f))
    w = add(_math(nt, "DIVIDE", dot(st.get("dir", (0, 0, 1))), st["step"]), seed + st.get("shift", 0.0))
    w = add(w, mul(soft(0.28, 3.0), st.get("wave", 0.5)))
    row = _math(nt, "FLOOR", w)
    off = _math(nt, "SUBTRACT", _math(nt, "FRACT", w), 0.5)
    q = add(_math(nt, "DIVIDE", dot(st.get("along", (0.8, 0.6, 0.0))), st["tooth"]), mul(soft(0.6, 11.0), 2.2))
    thin = add(1.0, mul(soft(0.45, 7.0), 2 * st.get("tear", 0.5)))
    col = nt.nodes.new("ShaderNodeRGB").outputs[0]
    col.default_value = (*lin(code), 1)
    for i, (tone, half, down, up) in enumerate(st["tones"]):
        low = _math(nt, "GREATER_THAN", off, mul(mul(add(half, mul(zig(q, row, 1.0 + i), down)), thin), -1.0))
        high = _math(nt, "LESS_THAN", off, mul(add(half, mul(zig(mul(q, 1.3), row, 5.0 + i), up)), thin))
        m = nt.nodes.new("ShaderNodeMixRGB")
        m.inputs["Color2"].default_value = (*lin(tone), 1)
        nt.links.new(mul(low, high), m.inputs["Fac"])
        nt.links.new(col, m.inputs["Color1"])
        col = m.outputs["Color"]
    return col


def _steel_color(nt, code, patch):
    """Старая сталь (новые боссы): крупные мазки трёх тонов, темнее снизу, царапины, вмятины, ржавчина у заклёпок и стыков —
    всё в текстуре, треугольников не тратит. patch["steel"]: dark, light — тона мазков; rust, rust_dark — ржавчина; amount —
    сколько ржавчины (0–1); under — яркость граней, глядящих вниз. Возвращает цвет и высоту для рельефа."""
    f = patch["steel"]
    seed = patch.get("seed", 0.0)

    def node(kind, **values):
        n = nt.nodes.new("ShaderNode" + kind)
        for name, q in values.items():
            setattr(n, name, q)
        return n

    def smooth(x, lo, hi):
        m = node("MapRange", interpolation_type="SMOOTHSTEP")
        nt.links.new(x, m.inputs["Value"])
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = lo, hi
        return m.outputs["Result"]

    def mix(fac, a, b, kind="MIX"):
        m = node("MixRGB", blend_type=kind)
        for slot, q in (("Fac", fac), ("Color1", a), ("Color2", b)):
            if isinstance(q, (int, float, tuple)):
                m.inputs[slot].default_value = q
            else:
                nt.links.new(q, m.inputs[slot])
        return m.outputs["Color"]
    at = node("TexCoord").outputs["Object"]

    def noise(scale, turn=(0, 0, 0), move=0.0, detail=2.0, src=None):
        mp = node("Mapping")
        nt.links.new(src or at, mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = scale
        mp.inputs["Rotation"].default_value = turn
        mp.inputs["Location"].default_value = (seed + move,) * 3
        tex = node("TexNoise")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 1.0, detail
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        return tex.outputs["Fac"]
    # мазки: угловатые клетки, края размыты шумом
    mp = node("Mapping")
    nt.links.new(at, mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = patch.get("scale", (0.85, 0.85, 0.75))
    mp.inputs["Rotation"].default_value = (0.4, 0.3, 0.5)
    mp.inputs["Location"].default_value = (seed,) * 3
    vor = node("TexVoronoi", distance="MANHATTAN")
    vor.inputs["Scale"].default_value = 1.0
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    cell = node("SeparateColor")
    nt.links.new(vor.outputs["Color"], cell.inputs["Color"])
    tone = _math(nt, "ADD", _math(nt, "MULTIPLY", cell.outputs["Red"], 0.45), _math(nt, "MULTIPLY", noise((1.7, 1.7, 1.2), detail=4.0), 0.75))
    base, dark, light = ((*lin(q), 1) for q in (code, f["dark"], f["light"]))
    col = mix(_math(nt, "MULTIPLY", smooth(tone, 0.6, 0.42), 0.8), base, dark)
    col = mix(_math(nt, "MULTIPLY", smooth(tone, 0.62, 0.82), 0.85), col, light)
    # старая ржавчина большими бурыми разводами
    old = _math(nt, "MULTIPLY", smooth(noise((1.0, 1.0, 0.7), move=17, detail=6.0), 0.5, 0.62), 0.75 * f.get("amount", 0.75))
    col = mix(old, col, (*lin(f.get("stain", "5B4334")), 1))
    # вмятины: редкие круглые пятна темнее, по краю светлее
    vor = node("TexVoronoi")
    vor.inputs["Scale"].default_value = 1.9
    nt.links.new(at, vor.inputs["Vector"])
    pick = node("SeparateColor")
    nt.links.new(vor.outputs["Color"], pick.inputs["Color"])
    dent = _math(nt, "MULTIPLY", smooth(vor.outputs["Distance"], 0.24, 0.1), _math(nt, "GREATER_THAN", pick.outputs["Green"], 0.62))
    col = mix(_math(nt, "MULTIPLY", dent, 0.5), col, dark)
    # царапины: два направления тонких штрихов по плоскости грани, только местами
    u, v, _ = _face_coords(nt)
    plane = node("CombineXYZ")
    nt.links.new(u, plane.inputs["X"])
    nt.links.new(v, plane.inputs["Y"])
    height = _math(nt, "MULTIPLY", dent, -1.0)
    for i, turn in enumerate((0.95, -0.5, 1.9)):
        turned = node("VectorRotate", rotation_type="Z_AXIS")  # сначала повернуть, потом растянуть — иначе штрих перекосит
        nt.links.new(plane.outputs["Vector"], turned.inputs["Vector"])
        turned.inputs["Angle"].default_value = turn
        line = smooth(noise((26, 1.5, 1), move=3.1 * i, detail=0.0, src=turned.outputs["Vector"]), 0.725, 0.77)
        some = smooth(noise((1.0, 1.0, 1.0), move=7 + 2.3 * i, detail=0.0), 0.54, 0.62)
        line = _math(nt, "MULTIPLY", line, some)
        col = mix(_math(nt, "MULTIPLY", line, 0.5), col, dark if i == 1 else (*lin(f["scratch"]), 1))
        height = _math(nt, "SUBTRACT", height, _math(nt, "MULTIPLY", line, 0.5))
    # низ темнее
    n = node("SeparateXYZ")
    nt.links.new(node("NewGeometry").outputs["True Normal"], n.inputs["Vector"])
    k = _math(nt, "ADD", f.get("under", 0.45), _math(nt, "MULTIPLY", smooth(n.outputs["Z"], -0.75, 0.5), 1.0 - f.get("under", 0.45)))
    shade = node("CombineXYZ")
    for slot in "XYZ":
        nt.links.new(k, shade.inputs[slot])
    col = mix(1.0, col, shade.outputs["Vector"], "MULTIPLY")
    # ржавчина — в стыках и вокруг заклёпок
    ao = node("AmbientOcclusion", only_local=True, samples=16)
    ao.inputs["Distance"].default_value = f.get("near", 0.22)
    rust = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, ao.outputs["AO"]), 1.5), _math(nt, "MULTIPLY", noise((2.6, 2.6, 1.6), move=11, detail=5.0), 1.0))
    rust = _math(nt, "MULTIPLY", smooth(rust, 0.66, 0.92), min(1.0, 1.3 * f.get("amount", 0.75)))
    col = mix(rust, col, mix(smooth(noise((7, 7, 7), move=5), 0.42, 0.6), (*lin(f["rust_dark"]), 1), (*lin(f["rust"]), 1)))
    return col, height


def _cloth_color(nt, code, patch):
    """Ткань и кожа (босс 2): мягкие разводы трёх тонов, потёки сверху вниз, переплетение нитей, низ темнее. patch["cloth"]:
    dark, light — тона; weave — (нитей на стад, сила) или None у кожи; streak — сила потёков; under — яркость граней, глядящих
    вниз; dirt, spots — краска и доля грязных пятен. Возвращает цвет и высоту для рельефа."""
    f, seed = patch["cloth"], patch.get("seed", 0.0)

    def node(kind, **values):
        n = nt.nodes.new("ShaderNode" + kind)
        for name, q in values.items():
            setattr(n, name, q)
        return n

    def smooth(x, lo, hi):
        m = node("MapRange", interpolation_type="SMOOTHSTEP")
        nt.links.new(x, m.inputs["Value"])
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = lo, hi
        return m.outputs["Result"]

    def mix(fac, a, b, kind="MIX"):
        m = node("MixRGB", blend_type=kind)
        for slot, q in (("Fac", fac), ("Color1", a), ("Color2", b)):
            if isinstance(q, (int, float, tuple)):
                m.inputs[slot].default_value = q
            else:
                nt.links.new(q, m.inputs[slot])
        return m.outputs["Color"]
    at = node("TexCoord").outputs["Object"]

    def noise(scale, move=0.0, detail=3.0):
        mp = node("Mapping")
        nt.links.new(at, mp.inputs["Vector"])
        mp.inputs["Scale"].default_value = scale
        mp.inputs["Location"].default_value = (seed + move,) * 3
        tex = node("TexNoise")
        tex.inputs["Scale"].default_value, tex.inputs["Detail"].default_value = 1.0, detail
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        return tex.outputs["Fac"]
    base, dark, light = ((*lin(q), 1) for q in (code, f["dark"], f["light"]))
    k = f.get("scale", 1.0)
    soft, run = noise((1.5 * k, 1.5 * k, 1.1 * k)), noise((5.5 * k, 5.5 * k, 0.9 * k), move=9)
    col = mix(_math(nt, "MULTIPLY", smooth(soft, 0.52, 0.34), 0.85), base, dark)
    col = mix(_math(nt, "MULTIPLY", smooth(soft, 0.52, 0.68), 0.8), col, light)
    s = f.get("streak", 0.35)
    col = mix(_math(nt, "MULTIPLY", smooth(run, 0.5, 0.36), s), col, dark)
    col = mix(_math(nt, "MULTIPLY", smooth(run, 0.54, 0.68), s), col, light)
    if f.get("spots"):
        col = mix(_math(nt, "MULTIPLY", smooth(noise((2.3 * k,) * 3, move=21, detail=6.0), 0.68 - 0.2 * f["spots"], 0.78 - 0.2 * f["spots"]), 0.7), col, (*lin(f["dirt"]), 1))
    height = _math(nt, "MULTIPLY", run, 0.6)
    if f.get("weave"):
        rate, power = f["weave"]
        u, v, _ = _face_coords(nt)
        a, b = (_math(nt, "ABSOLUTE", _math(nt, "SINE", _math(nt, "MULTIPLY", q, math.pi * rate))) for q in (u, v))
        thread = _math(nt, "MULTIPLY", a, b)
        g = node("CombineXYZ")
        q = _math(nt, "ADD", 1.0 - power * 0.6, _math(nt, "MULTIPLY", thread, power))
        for slot in "XYZ":
            nt.links.new(q, g.inputs[slot])
        col = mix(1.0, col, g.outputs["Vector"], "MULTIPLY")
        height = _math(nt, "ADD", height, _math(nt, "MULTIPLY", thread, 0.35))
    n = node("SeparateXYZ")
    nt.links.new(node("NewGeometry").outputs["True Normal"], n.inputs["Vector"])
    w = f.get("under", 0.55)
    q = _math(nt, "ADD", w, _math(nt, "MULTIPLY", smooth(n.outputs["Z"], -0.7, 0.7), 1.12 - w))
    shade = node("CombineXYZ")
    for slot in "XYZ":
        nt.links.new(q, shade.inputs[slot])
    return mix(1.0, col, shade.outputs["Vector"], "MULTIPLY"), height


def _patch_color(nt, code, patch):
    """Краска с угловатыми пятнами (новые боссы): клетки Вороного с прямыми краями, без треугольников и рисунков.
    patch: tones — список (hex, доля клеток) поверх основного цвета; scale — клеток на стад (x, y, z), меньше по z —
    пятна вытянуты вниз, как подпалины; vary — разброс яркости клеток; seed — сдвиг узора.
    patch["flame"] = (ширина зубца, шаг рядов в стадах) — вместо клеток острые языки рядами, как на листе пса: tones —
    список (hex, полуширина пояса в долях шага, рост зубца, сдвиг ряда).
    patch["stripe"] — тигровые полосы через всё тело (см. _stripe_color)."""
    if patch.get("stripe"):
        return _stripe_color(nt, code, patch)
    if patch.get("flame"):
        return _flame_color(nt, code, patch)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    mp.inputs["Scale"].default_value = patch.get("scale", (1.6, 1.6, 0.9))
    mp.inputs["Location"].default_value = (patch.get("seed", 0.0),) * 3
    mp.inputs["Rotation"].default_value = patch.get("turn", (0.5, 0.35, 0.6))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.distance = patch.get("metric", "MANHATTAN")
    vor.inputs["Scale"].default_value = 1.0
    nt.links.new(mp.outputs["Vector"], vor.inputs["Vector"])
    rnd = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], rnd.inputs["Color"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    nt.links.new(rnd.outputs["Red"], ramp.inputs["Fac"])
    el, at = ramp.color_ramp.elements, 0.0
    el[0].position, el[0].color = 0.0, (*lin(patch["tones"][0][0]), 1)
    el[1].position, el[1].color = 1.0, (*lin(code), 1)
    for (_, share), nxt in zip(patch["tones"], [t[0] for t in patch["tones"][1:]] + [code]):
        at += share
        el.new(at).color = (*lin(nxt), 1)
    k = _math(nt, "ADD", 1.0, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", rnd.outputs["Green"], 0.5), 2 * patch.get("vary", 0.06)))
    out = nt.nodes.new("ShaderNodeVectorMath")
    out.operation = "SCALE"
    nt.links.new(ramp.outputs["Color"], out.inputs[0])
    nt.links.new(k, out.inputs["Scale"])
    return out.outputs["Vector"]


def _ring_material(name, code, z0, ring=None):
    """Сплошной цвет + отдельные скруглённые квадраты-контуры D39 одной сеткой на весь объект (ряд по центру z0).
    ring — свои числа контура вместо RING (те же ключи); ring["core"] — доля ширины контура с полной глубиной
    (профиль «полка с коротким скатом»: край чётче при той же ширине). Без core — прежний плавный профиль.
    ring["blocks"] = (клетка, контраст) — поверх цвета крупные блоки 3 близких оттенков (×1 ± контраст), сетка
    выровнена по сетке контуров (клетка = шаг / 2 — блоки ровно по четвертям квадрата); ring["no_ring"] — только
    блоки, без контуров (рога, шипы, щитки); ring["bump"] — сила рельефа контура (по умолчанию 0.8);
    ring["mid"] — середина сетки по x у парных деталей или центр квадрата тройкой (x, y, z) (см. _face_coords);
    ring["patch"] — угловатые пятна вместо ровного цвета (см. _patch_color); patch["steel"] — старая сталь (_steel_color),
    patch["cloth"] — ткань и кожа (_cloth_color); обе — только вместе с no_ring."""
    ring = ring or RING
    mat = _flat_material(name, code)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    u, v, top = _face_coords(nt, ring.get("mid"))
    if isinstance(ring.get("mid"), tuple):
        z0 = ring["mid"][2]
    step, inner = ring["step"], ring["size"] / 2 - ring["rad"]
    off_v = _math(nt, "SUBTRACT", step / 2, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, top), z0))
    factor = 1.0
    if ring.get("blocks"):
        cell, contrast = ring["blocks"]
        n = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"], n.inputs["Vector"])
        side = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "ROUND", n.outputs["X"]), 3.0),
                     _math(nt, "MULTIPLY", _math(nt, "ROUND", n.outputs["Y"]), 5.0))
        cv = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(_math(nt, "FLOOR", _math(nt, "DIVIDE", _math(nt, "ADD", u, step / 2), cell)), cv.inputs["X"])
        nt.links.new(_math(nt, "FLOOR", _math(nt, "DIVIDE", _math(nt, "ADD", v, off_v), cell)), cv.inputs["Y"])
        nt.links.new(_math(nt, "ADD", side, _math(nt, "MULTIPLY", top, 7.0)), cv.inputs["Z"])
        wn = nt.nodes.new("ShaderNodeTexWhiteNoise")
        wn.noise_dimensions = "3D"
        nt.links.new(cv.outputs["Vector"], wn.inputs["Vector"])
        level = _math(nt, "MINIMUM", _math(nt, "FLOOR", _math(nt, "MULTIPLY", wn.outputs["Value"], 3.0)), 2.0)
        factor = _math(nt, "ADD", 1.0, _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", level, 1.0), contrast))
    if ring.get("no_ring"):
        shade = nt.nodes.new("ShaderNodeMixRGB")
        shade.name = "RingShade"
        shade.blend_type = "MULTIPLY"
        shade.inputs["Fac"].default_value = 1.0
        shade.inputs["Color1"].default_value = (*lin(code), 1)
        if ring.get("patch", {}).get("steel") or ring.get("patch", {}).get("cloth"):
            col, height = (_steel_color if ring["patch"].get("steel") else _cloth_color)(nt, code, ring["patch"])
            nt.links.new(col, shade.inputs["Color1"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = ring.get("bump", 0.8), 0.03
            nt.links.new(height, bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        elif ring.get("patch"):
            nt.links.new(_patch_color(nt, code, ring["patch"]), shade.inputs["Color1"])
        if isinstance(factor, float):
            shade.inputs["Color2"].default_value = (factor, factor, factor, 1)
        else:
            nt.links.new(factor, shade.inputs["Color2"])
        nt.links.new(shade.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(shade.outputs["Color"], bsdf.inputs["Emission Color"])
        return mat
    d2 = None
    for coord, off in ((u, step / 2), (v, off_v)):
        frac = _math(nt, "FRACT", _math(nt, "DIVIDE", _math(nt, "ADD", coord, off), step))
        q = _math(nt, "ABSOLUTE", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", frac, 0.5), step))
        a = _math(nt, "MAXIMUM", _math(nt, "SUBTRACT", q, inner), 0.0)
        sq = _math(nt, "MULTIPLY", a, a)
        d2 = sq if d2 is None else _math(nt, "ADD", d2, sq)
    dist = _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", _math(nt, "SQRT", d2), ring["rad"]))
    groove = nt.nodes.new("ShaderNodeMapRange")
    groove.interpolation_type = "SMOOTHSTEP"
    nt.links.new(dist, groove.inputs["Value"])
    groove.inputs["From Min"].default_value = ring["width"] / 2
    groove.inputs["From Max"].default_value = ring["width"] / 2 * ring.get("core", 0.0)
    g = groove.outputs["Result"]
    shade = nt.nodes.new("ShaderNodeMixRGB")
    shade.name = "RingShade"
    shade.blend_type = "MULTIPLY"
    shade.inputs["Fac"].default_value = 1.0
    shade.inputs["Color1"].default_value = (*lin(code), 1)
    if ring.get("patch"):
        nt.links.new(_patch_color(nt, code, ring["patch"]), shade.inputs["Color1"])
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", g, ring["dark"])), factor),
                 shade.inputs["Color2"])
    nt.links.new(shade.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(shade.outputs["Color"], bsdf.inputs["Emission Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = ring.get("bump", 0.8), 0.012
    nt.links.new(_math(nt, "SUBTRACT", 1.0, g), bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _wood_material(name, code, w):
    """Кора (D107, листы с деревом): трещины — границы вытянутых вдоль оси w["axis"] ячеек Вороного на каждой
    грани, поэтому длинные и ломаные; у трещины светлая губа, тон каждой плахи свой (± w["tone"]), вдоль оси —
    тонкое волокно. w["step"] — ширина плахи в стадах, 0 — гладкое дерево без трещин. Поверх — мох пиксельными пятнами
    w["moss"] = [(центр, полуоси)] в координатах модели цветом w["moss_color"]. Треугольников не тратит.
    w["seams"] = [(нормаль, сдвиг, полуширина, [(нормаль, предел), …])] — щели, проведённые рукой (пальцы): плоскость
    нормаль·p = сдвиг в координатах модели, тёмная линия, мягкая тень вокруг и светлая кромка со стороны нормали; рисуется
    только там, где для всех пар нормаль·p < предел.
    w["holes"] = [(центр, ось, радиус, [(нормаль, предел), …])] — круглая тёмная дырка (просвет кулака): внутри темно, вокруг
    мягкая тень и светлая кромка. w["brick"] = (ширина, высота, разброс тона) — шерсть гранёными плитами: ряды поперёк
    оси, у каждой плиты свой тон, между ними тонкая щель. w["fade"] = (низ, верх, доля) — к низу темнее ступенями.
    w["spots"] = [(центр, нормаль, вдоль, полуширина, полувысота)] — нарисованные пятна цветом w["spot"]; w["mirror"] —
    пятна заданы для +x и повторяются на −x. w["end"] — с какого наклона грань считается торцом."""
    mat = _flat_material(name, code)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def vec(op, a, b=None, scale=None):
        n = nt.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, tuple):
                n.inputs[i].default_value = x
            else:
                nt.links.new(x, n.inputs[i])
        if scale is not None:
            nt.links.new(scale, n.inputs["Scale"])
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else "Vector"]

    def comb(*xs):
        c = nt.nodes.new("ShaderNodeCombineXYZ")
        for i, v in enumerate(xs):
            if isinstance(v, (int, float)):
                c.inputs[i].default_value = v
            else:
                nt.links.new(v, c.inputs[i])
        return c.outputs["Vector"]

    def white(x, y, z):
        n = nt.nodes.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = "3D"
        nt.links.new(comb(x, y, z), n.inputs["Vector"])
        return n.outputs["Value"]

    def sub(a, b):
        return _math(nt, "SUBTRACT", a, b)

    def mul(a, b):
        return _math(nt, "MULTIPLY", a, b)

    def add(a, b):
        return _math(nt, "ADD", a, b)

    d = Vector(w.get("axis", (0, 0, 1))).normalized()
    e1 = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
    e2 = d.cross(e1)
    pos = nt.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    nrm = nt.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"]
    end = _math(nt, "GREATER_THAN", _math(nt, "ABSOLUTE", vec("DOT_PRODUCT", nrm, tuple(d))), w.get("end", 0.82))
    a1, a2, av = (vec("DOT_PRODUCT", pos, tuple(q)) for q in (e1, e2, d))
    tu = vec("NORMALIZE", vec("CROSS_PRODUCT", tuple(d), nrm))  # поперёк волокна по грани
    turn = mul(_math(nt, "ROUND", mul(vec("DOT_PRODUCT", nrm, (0.83, 0.41, 0.3)), 4.0)), 7.3)  # у граней разный узор
    seed = add(w.get("seed", 0.0), turn)
    tone = 1.0
    step = w.get("step", 0.26)
    if step:
        across, along = _math(nt, "DIVIDE", vec("DOT_PRODUCT", pos, tu), step), add(_math(nt, "DIVIDE", av, step * w.get("long", 9.0)), seed)

        def plank(off):
            """Случайное число плахи в точке, сдвинутой поперёк волокна на off стадов."""
            v = nt.nodes.new("ShaderNodeTexVoronoi")
            v.voronoi_dimensions, v.feature = "2D", "F1"
            v.inputs["Scale"].default_value, v.inputs["Randomness"].default_value = 1.0, 0.85
            nt.links.new(comb(add(add(across, off / step), seed), along, 0.0), v.inputs["Vector"])
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(v.outputs["Color"], sep.inputs[0])
            return sep.outputs[0]

        def differ(a, b):
            return _math(nt, "GREATER_THAN", _math(nt, "ABSOLUTE", sub(a, b)), 0.001)
        half = w.get("width", 0.022) / 2
        here, right = plank(0.0), plank(half)
        crack = differ(plank(-half), right)  # слева и справа разные плахи — трещина постоянной ширины
        lip = mul(differ(right, plank(half * 3.4)), sub(1.0, crack))
        tone = add(1.0, mul(sub(here, 0.5), 2 * w.get("tone", 0.1)))
        tone = mul(tone, add(1.0, mul(lip, 0.22)))
        tone = mul(tone, sub(1.0, mul(crack, 1 - w.get("dark", 0.3))))
    if w.get("brick"):
        bw, bh, amp = w["brick"]
        up = add(_math(nt, "DIVIDE", av, bh), w.get("seed", 0.0))
        row = _math(nt, "FLOOR", up)
        side = add(_math(nt, "DIVIDE", vec("DOT_PRODUCT", pos, tu), bw), add(mul(row, 0.5), turn))
        one = _math(nt, "FLOOR", side)
        fu, fs = sub(up, row), sub(side, one)
        tone = mul(tone, add(1.0, mul(sub(white(one, row, turn), 0.5), 2 * amp)))
        gap = w.get("gap", 0.012)
        near = _math(nt, "MINIMUM", mul(_math(nt, "MINIMUM", fs, sub(1.0, fs)), bw), mul(_math(nt, "MINIMUM", fu, sub(1.0, fu)), bh))
        tone = mul(tone, sub(1.0, mul(_math(nt, "LESS_THAN", near, gap), w.get("seam", 0.3))))
    if w.get("fade"):
        lo, hi, low = w["fade"]
        t = _math(nt, "DIVIDE", sub(vec("DOT_PRODUCT", pos, (0, 0, 1)), lo), hi - lo)
        t = _math(nt, "MINIMUM", _math(nt, "MAXIMUM", _math(nt, "DIVIDE", _math(nt, "ROUND", mul(t, 5.0)), 5.0), 0.0), 1.0)
        tone = mul(tone, add(low, mul(t, 1 - low)))
    for n, c, half, where in w.get("seams", ()):
        off = sub(vec("DOT_PRODUCT", pos, tuple(n)), c)
        far = _math(nt, "ABSOLUTE", off)
        flat = _math(nt, "LESS_THAN", _math(nt, "ABSOLUTE", vec("DOT_PRODUCT", nrm, tuple(n))), 0.8)  # не на грани вдоль щели
        for m, top in where:
            flat = mul(flat, _math(nt, "LESS_THAN", vec("DOT_PRODUCT", pos, tuple(m)), top))
        line = mul(flat, _math(nt, "LESS_THAN", far, half))
        soft = mul(flat, _math(nt, "MAXIMUM", sub(1.0, _math(nt, "DIVIDE", far, half * 5)), 0.0))
        edge = mul(flat, mul(_math(nt, "GREATER_THAN", off, half), _math(nt, "LESS_THAN", off, half * 2.4)))
        tone = mul(mul(tone, sub(1.0, mul(soft, 0.5))), mul(sub(1.0, mul(line, 0.72)), add(1.0, mul(edge, 0.75))))
    for c, ax, r, where in w.get("holes", ()):
        dist = vec("LENGTH", vec("CROSS_PRODUCT", vec("SUBTRACT", pos, tuple(c)), tuple(ax)))
        flat = 1.0
        for m, top in where:
            flat = mul(flat, _math(nt, "LESS_THAN", vec("DOT_PRODUCT", pos, tuple(m)), top))
        into = mul(flat, _math(nt, "LESS_THAN", dist, r))
        soft = mul(flat, _math(nt, "MAXIMUM", sub(1.0, _math(nt, "DIVIDE", _math(nt, "MAXIMUM", sub(dist, r * 1.16), 0.0), r * 0.7)), 0.0))
        edge = mul(flat, mul(_math(nt, "GREATER_THAN", dist, r), _math(nt, "LESS_THAN", dist, r * 1.16)))
        tone = mul(mul(tone, sub(1.0, mul(sub(soft, edge), 0.3))), mul(sub(1.0, mul(into, 0.88)), add(1.0, mul(edge, 0.12))))
    grain = nt.nodes.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 1.0
    grain.inputs["Detail"].default_value = 2.0
    nt.links.new(comb(mul(a1, 16.0), mul(a2, 16.0), mul(av, 1.3)), grain.inputs["Vector"])
    tone = mul(tone, add(1.0, mul(sub(grain.outputs[0], 0.5), 2 * w.get("grain", 0.16))))
    tone = add(mul(tone, sub(1.0, end)), mul(end, 1.18))

    def mix(fac, a, b, kind="MIX"):
        m = nt.nodes.new("ShaderNodeMixRGB")
        m.blend_type = kind
        for slot, v in (("Fac", fac), ("Color1", a), ("Color2", b)):
            if isinstance(v, (int, float, tuple)):
                m.inputs[slot].default_value = v
            else:
                nt.links.new(v, m.inputs[slot])
        return m.outputs["Color"]
    out = mix(1.0, (*lin(code), 1), tone, "MULTIPLY")
    if w.get("spots"):
        at = pos
        if w.get("mirror"):
            sep = nt.nodes.new("ShaderNodeSeparateXYZ")
            nt.links.new(pos, sep.inputs[0])
            at = comb(_math(nt, "ABSOLUTE", sep.outputs[0]), sep.outputs[1], sep.outputs[2])
        mask = 0.0
        for c, n, u, hu, hv in w["spots"]:
            n, u, rel = Vector(n), Vector(u), vec("SUBTRACT", at, tuple(c))
            far = [_math(nt, "DIVIDE", _math(nt, "ABSOLUTE", vec("DOT_PRODUCT", rel, tuple(q))), h) for q, h in ((u, hu), (n.cross(u), hv), (n, 0.06))]
            hit = _math(nt, "LESS_THAN", _math(nt, "MAXIMUM", _math(nt, "MAXIMUM", far[0], far[1]), far[2]), 1.0)
            mask = hit if isinstance(mask, float) else _math(nt, "MAXIMUM", mask, hit)
        out = mix(mask, out, (*lin(w["spot"]), 1))
    if w.get("moss"):
        tv = vec("CROSS_PRODUCT", nrm, tu)
        u, v = vec("DOT_PRODUCT", pos, tu), vec("DOT_PRODUCT", pos, tv)
        side = _math(nt, "ROUND", mul(vec("DOT_PRODUCT", nrm, (0.83, 0.41, 0.0)), 3.0))
        cell = w.get("cell", 0.085)
        us, vs = (add(_math(nt, "FLOOR", _math(nt, "DIVIDE", c, cell)), 0.5) for c in (u, v))
        back = vec("ADD", vec("SCALE", tu, scale=sub(mul(us, cell), u)), vec("SCALE", tv, scale=sub(mul(vs, cell), v)))
        snap = vec("ADD", pos, back)
        reach = add(0.72, mul(white(us, vs, side), 0.5))
        mask = 0.0
        for c, r in w["moss"]:
            dist = vec("LENGTH", vec("DIVIDE", vec("SUBTRACT", snap, tuple(c)), tuple(r)))
            hit = _math(nt, "LESS_THAN", dist, reach)
            mask = hit if isinstance(mask, float) else _math(nt, "MAXIMUM", mask, hit)
        shade = add(0.84, mul(_math(nt, "FLOOR", mul(white(vs, us, side), 3.0)), 0.13))
        out = mix(mask, out, mix(1.0, (*lin(w["moss_color"]), 1), shade, "MULTIPLY"))
    nt.links.new(out, bsdf.inputs["Base Color"])
    nt.links.new(out, bsdf.inputs["Emission Color"])
    return mat


def _paint_light(mat, f):
    """Ручная подкраска поверх любого материала (Art.finish, по умолчанию выключена): густая тёплая тень в стыках и
    углах (узел AO, f["reach"] — радиус в стадах) и светлая кромка на выпуклых рёбрах (узел Bevel, f["edge"] — ширина).
    Работает в Cycles — и в кадре, и при запекании цвета; треугольников не тратит."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    base = bsdf.inputs["Base Color"]
    src = base.links[0].from_socket if base.links else None
    if src is None:
        src = nt.nodes.new("ShaderNodeRGB").outputs[0]
        src.default_value = base.default_value
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.only_local, ao.samples = True, 16
    ao.inputs["Distance"].default_value = f.get("reach", 0.3)
    open_ = _math(nt, "POWER", ao.outputs["AO"], f.get("power", 1.3))
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 8
    bev.inputs["Radius"].default_value = f.get("edge", 0.028)
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(bev.outputs["Normal"], dot.inputs[0])
    nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["True Normal"], dot.inputs[1])
    rim = _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", 1.0, dot.outputs["Value"]), f.get("gain", 9.0))
    rim = _math(nt, "MULTIPLY", _math(nt, "MINIMUM", _math(nt, "MAXIMUM", rim, 0.0), 1.0), _math(nt, "POWER", ao.outputs["AO"], 3.0))

    def mix(fac, a, b, kind):
        m = nt.nodes.new("ShaderNodeMixRGB")
        m.blend_type = kind
        for slot, v in (("Fac", fac), ("Color1", a), ("Color2", b)):
            if isinstance(v, (int, float, tuple)):
                m.inputs[slot].default_value = v
            else:
                nt.links.new(v, m.inputs[slot])
        return m.outputs["Color"]
    shade = mix(1.0, src, (*f.get("shadow", (0.2, 0.12, 0.1)), 1), "MULTIPLY")
    out = mix(open_, shade, src, "MIX")
    k = f.get("light", 1.5)
    out = mix(_math(nt, "MULTIPLY", rim, f.get("rim", 0.75)), out, mix(1.0, src, (k, k, k, 1), "MULTIPLY"), "MIX")
    bsdf.inputs["Roughness"].default_value, bsdf.inputs["Specular IOR Level"].default_value = 0.8, 0.12  # матовое, без белёсого блика
    nt.links.new(out, base)
    nt.links.new(out, bsdf.inputs["Emission Color"])


def _image_material(name, path, window):
    """Изображение спереди (проекция по оси y) в окно (x0, x1, z0, z1): окно заполняется целиком, пропорции
    изображения сохраняются, лишнее обрезается поровну с двух сторон."""
    mat = _flat_material(name, "FFFFFF")
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    x0, x1, z0, z1 = window
    aspect = img.size[0] / img.size[1]
    img_w = max(x1 - x0, (z1 - z0) * aspect)
    img_h = img_w / aspect
    p = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], p.inputs["Vector"])
    u = _math(nt, "ADD", _math(nt, "DIVIDE", _math(nt, "SUBTRACT", p.outputs["X"], (x0 + x1) / 2), img_w), 0.5)
    v = _math(nt, "ADD", _math(nt, "DIVIDE", _math(nt, "SUBTRACT", p.outputs["Z"], (z0 + z1) / 2), img_h), 0.5)
    uv = nt.nodes.new("ShaderNodeCombineXYZ")
    nt.links.new(u, uv.inputs["X"])
    nt.links.new(v, uv.inputs["Y"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"
    nt.links.new(uv.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    return mat


# ── Геометрия ────────────────────────────────────────────────────────────────────────────────────────────────


class _Solid:
    """Выпуклое тело детали (до фаски) для проверки «грань спрятана внутри другой детали»."""

    def __init__(self, planes, matrix):
        self.planes = planes  # [(нормаль, d)] в локальных координатах: внутри, если n·p ≤ d
        self.inv = matrix.inverted()

    def contains(self, p):
        q = self.inv @ p
        return all(n.dot(q) <= d + EPS for n, d in self.planes)


def _convex_planes(bm):
    planes = []
    for f in bm.faces:
        n = f.normal.copy()
        planes.append((n, n.dot(f.verts[0].co)))
    return planes


def _bevel(bm, bevel):
    """Фаска на настоящих рёбрах (рёбра внутри плоской грани не трогает)."""
    if bevel > 0:
        edges = [e for e in bm.edges if not e.is_manifold or e.calc_face_angle(0.0) > 0.02]
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=1, affect="EDGES", profile=0.5, clamp_overlap=True)


AXES = {"z": Matrix.Identity(4), "y": Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))),
        "x": Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))}


def octagon(x0, x1, y0, y1, cut):
    """Прямоугольник со срезанными углами (точки по часовой стрелке не важны — нормали пересчитываются)."""
    return [(x0 + cut, y0), (x1 - cut, y0), (x1, y0 + cut), (x1, y1 - cut), (x1 - cut, y1), (x0 + cut, y1),
            (x0, y1 - cut), (x0, y0 + cut)]


def _inset(pts, d):
    """Выпуклый многоугольник, сдвинутый внутрь на d (пересечение сдвинутых сторон)."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sign = 1 if area > 0 else -1  # против часовой — внутренняя нормаль слева от стороны
    lines = []
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        length = math.hypot(ex, ey)
        nx, ny = -ey / length * sign, ex / length * sign
        lines.append(((x0 + nx * d, y0 + ny * d), (ex, ey)))
    out = []
    for i in range(n):
        (px, py), (ax, ay) = lines[i - 1]
        (qx, qy), (bx, by) = lines[i]
        den = ax * by - ay * bx
        t = ((qx - px) * by - (qy - py) * bx) / den
        out.append((px + ax * t, py + ay * t))
    return out


def greedy_rects(mask):
    """Прямоугольники, покрывающие маску [строка][столбец] (жадно: вправо, потом вниз) → (столбец, строка, ш, в)."""
    h, w = len(mask), len(mask[0])
    used = [[False] * w for _ in range(h)]
    rects = []
    for r in range(h):
        for c in range(w):
            if not mask[r][c] or used[r][c]:
                continue
            cw = 1
            while c + cw < w and mask[r][c + cw] and not used[r][c + cw]:
                cw += 1
            rh = 1
            while r + rh < h and all(mask[r + rh][c + k] and not used[r + rh][c + k] for k in range(cw)):
                rh += 1
            for rr in range(r, r + rh):
                for cc in range(c, c + cw):
                    used[rr][cc] = True
            rects.append((c, r, cw, rh))
    return rects


class Art:
    """Одно произведение: детали по цветам → один меш с материалами (для запекания)."""

    def __init__(self, name, ring_z0=0.0):
        self.name = name
        self.ring_z0 = ring_z0  # высота центра ряда квадратов D39
        self.colors = {}  # ключ → (hex, кольца?)
        self.images = {}  # ключ → (путь к изображению, окно (x0, x1, z0, z1) на лицевой плоскости)
        self.uv_boost = {}  # ключ → во сколько раз крупнее его острова в развёртке (холст картины — чётче)
        self.parts = []  # (bmesh, ключ, тело, группа)
        self.group = None  # подвижная часть, к которой идут следующие детали (у предметов — одна, None)
        self.transform = None  # Matrix: сдвиг всех следующих деталей (поднять голову, не переписывая координаты)
        self.ring = None  # свои числа контура D39 для этого произведения (None — общий RING)
        self.key_rings = {}  # свои числа контура/блоков отдельных ключей (paint(..., rings={...}))

    def paint(self, key, code, rings=False):
        """rings — True (общие числа self.ring) или свой словарь контура/блоков для этого ключа."""
        if isinstance(rings, dict):
            self.key_rings[key] = rings
        self.colors[key] = (code, bool(rings))

    def paint_image(self, key, path, window, boost=1.0):
        """Изображение (картина) на гранях детали key: проекция спереди, окно (x0, x1, z0, z1) заполняется целиком
        с сохранением пропорций (лишнее по краям обрезается)."""
        self.colors[key] = ("FFFFFF", False)
        self.images[key] = (path, window)
        if boost != 1.0:
            self.uv_boost[key] = boost

    def _add(self, bm, key, planes, matrix):
        """planes = None — деталь невыпуклая: она не прячет чужие грани и не проходит проверку нормалей."""
        if key not in self.colors:
            raise KeyError(f"{self.name}: нет цвета {key}")
        if self.transform is not None:
            matrix = self.transform @ (matrix if matrix is not None else Matrix.Identity(4))
        if matrix is not None:
            bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        solid = None if planes is None else _Solid(planes, matrix if matrix is not None else Matrix.Identity(4))
        self.parts.append((bm, key, solid, self.group))

    def extrude(self, key, pts, a0, a1, axis="y", bevel=0.0, matrix=None):
        """Любой простой (в том числе невыпуклый, ступенчатый) многоугольник, вытянутый по оси: цельная деталь
        без швов между ступенями (полозья, силуэты). Без фаски: во внутренних углах фаска выворачивает тонкие
        грани (полосы в карте нормалей)."""
        bm = bmesh.new()
        lo = [bm.verts.new((u, w, a0)) for u, w in pts]
        hi = [bm.verts.new((u, w, a1)) for u, w in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.transform(bm, matrix=AXES[axis], verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        # невыпуклые торцы — на выпуклые куски: иначе триангуляция даёт иглы и полосы в запечённых картах
        bmesh.ops.connect_verts_concave(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        _bevel(bm, bevel)
        self._add(bm, key, None, matrix)

    def frame(self, key, pts, inset, a0, a1, axis="y", bevel=BEVEL, matrix=None):
        """Рамка: выпуклый многоугольник pts без такого же, сдвинутого внутрь на inset; толщина по оси от a0 до a1."""
        inner = _inset(pts, inset)
        bm = bmesh.new()
        ol, oh = [bm.verts.new((u, w, a0)) for u, w in pts], [bm.verts.new((u, w, a1)) for u, w in pts]
        il, ih = [bm.verts.new((u, w, a0)) for u, w in inner], [bm.verts.new((u, w, a1)) for u, w in inner]
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((oh[i], oh[j], ih[j], ih[i]))
            bm.faces.new((ol[i], il[i], il[j], ol[j]))
            bm.faces.new((ol[i], ol[j], oh[j], oh[i]))
            bm.faces.new((il[i], ih[i], ih[j], il[j]))
        bmesh.ops.transform(bm, matrix=AXES[axis], verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        _bevel(bm, bevel)
        self._add(bm, key, None, matrix)

    def box(self, key, x0, x1, y0, y1, z0, z1, bevel=BEVEL, matrix=None):
        x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
        bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        planes = _convex_planes(bm)
        _bevel(bm, min(bevel, (x1 - x0) / 3, (y1 - y0) / 3, (z1 - z0) / 3))
        self._add(bm, key, planes, matrix)

    def frustum(self, key, bottom, top, z0, z1, axis="z", bevel=BEVEL, matrix=None):
        """Усечённая пирамида: прямоугольник bottom = (x0, x1, y0, y1) на z0 и top на z1 (клыки, шипы, пирамиды).
        Верх нулевого размера — острая вершина."""
        bm = bmesh.new()
        lo = [bm.verts.new((x, y, z0)) for x, y in ((bottom[0], bottom[2]), (bottom[1], bottom[2]),
                                                     (bottom[1], bottom[3]), (bottom[0], bottom[3]))]
        bm.faces.new(lo)
        if top[1] - top[0] < 1e-6 and top[3] - top[2] < 1e-6:
            apex = bm.verts.new((top[0], top[2], z1))
            for i in range(4):
                bm.faces.new((lo[i], lo[(i + 1) % 4], apex))
        else:
            hi = [bm.verts.new((x, y, z1)) for x, y in ((top[0], top[2]), (top[1], top[2]), (top[1], top[3]),
                                                         (top[0], top[3]))]
            bm.faces.new(hi)
            for i in range(4):
                j = (i + 1) % 4
                bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.transform(bm, matrix=AXES[axis], verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        planes = _convex_planes(bm)
        _bevel(bm, bevel)
        self._add(bm, key, planes, matrix)

    def prism(self, key, pts, a0, a1, axis="z", bevel=BEVEL, matrix=None):
        """Выпуклый многоугольник pts (в плоскости, поперечной оси axis), вытянутый по оси от a0 до a1."""
        bm = bmesh.new()
        lo = [bm.verts.new((u, w, a0)) for u, w in pts]
        hi = [bm.verts.new((u, w, a1)) for u, w in pts]
        bm.faces.new(lo)
        bm.faces.new(hi)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        bmesh.ops.transform(bm, matrix=AXES[axis], verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        planes = _convex_planes(bm)
        _bevel(bm, bevel)
        self._add(bm, key, planes, matrix)

    def pixels(self, rows, palette, cell, h0, z_top, plane, at, sides=(-1,), flip=False):
        """Пиксельная накладка: rows — строки символов сверху вниз, palette — символ → (ключ цвета, выступ).
        plane "xz": по горизонтали x (h0 — левый край), грань y = side·at; "yz": по горизонтали y, грань x = side·at.
        flip — столбцы идут в сторону уменьшения координаты. Накладки без фаски, утоплены в основу на 0.02."""
        for ch, (key, depth) in palette.items():
            mask = [[c == ch for c in row] for row in rows]
            for c, r, cw, rh in greedy_rects(mask):
                h_a = h0 + (-1 if flip else 1) * c * cell
                h_b = h_a + (-1 if flip else 1) * cw * cell
                z1, z0 = z_top - r * cell, z_top - (r + rh) * cell
                for s in sides:
                    d0, d1 = s * (at - 0.02), s * (at + depth)
                    if plane == "xz":
                        self.box(key, h_a, h_b, d0, d1, z0, z1, bevel=0)
                    else:
                        self.box(key, d0, d1, h_a, h_b, z0, z1, bevel=0)

    def build(self, collection):
        """Убирает грани, целиком спрятанные в других деталях, собирает один меш, проверяет совпадающие грани."""
        boxes = []
        for bm, _, _, _ in self.parts:
            co = [v.co for v in bm.verts]
            boxes.append((Vector([min(c[i] for c in co) for i in range(3)]),
                          Vector([max(c[i] for c in co) for i in range(3)])))
        # Нормали: детали выпуклые, поэтому вся деталь должна лежать позади каждой своей грани.
        flipped = degenerate = 0
        for bm, _, solid, _ in self.parts:
            for f in bm.faces:
                c = f.calc_center_median()
                if solid is not None and max(f.normal.dot(v.co - c) for v in bm.verts) > 1e-4:
                    flipped += 1
                if f.calc_area() < 1e-7:
                    degenerate += 1
        hidden = 0
        for i, (bm, _, _, group) in enumerate(self.parts):
            dead = []
            for f in bm.faces:
                pts = [v.co for v in f.verts]
                lo = Vector([min(p[k] for p in pts) for k in range(3)])
                hi = Vector([max(p[k] for p in pts) for k in range(3)])
                for j, (_, _, solid, other) in enumerate(self.parts):
                    # подвижные части прячут грани только внутри себя: в другой позе грань откроется
                    if j == i or solid is None or other != group or any(lo[k] > boxes[j][1][k] + EPS or hi[k] < boxes[j][0][k] - EPS for k in range(3)):
                        continue
                    if all(solid.contains(p) for p in pts):
                        dead.append(f)
                        break
            hidden += len(dead)
            bmesh.ops.delete(bm, geom=dead, context="FACES")
        keys = list(self.colors)
        mats = []
        for key in keys:
            code, rings = self.colors[key]
            if key in self.images:
                mats.append(_image_material(f"{self.name}_{key}", *self.images[key]))
            else:
                own = self.key_rings.get(key)
                mats.append(_wood_material(f"{self.name}_{key}", code, own["wood"]) if own and "wood" in own
                            else _ring_material(f"{self.name}_{key}", code, self.ring_z0, self.key_rings.get(key, self.ring))
                            if rings
                            else _flat_material(f"{self.name}_{key}", code))
        finish = getattr(self, "finish", None)
        for (key, _), mat in zip(self.colors.items(), mats) if finish else ():
            if key not in finish.get("skip", ()):
                _paint_light(mat, {**finish, **finish.get("own", {}).get(key, {})})  # own — свои числа отдельных красок
        whole = bmesh.new()
        owner = []  # номер детали у каждой грани итогового меша
        self.face_groups = []  # подвижная часть у каждой грани
        for i, (bm, key, _, group) in enumerate(self.parts):
            for f in bm.faces:
                f.material_index = keys.index(key)
            me = bpy.data.meshes.new("_part")
            bm.to_mesh(me)
            owner += [i] * len(me.polygons)
            self.face_groups += [group] * len(me.polygons)
            whole.from_mesh(me)
            bpy.data.meshes.remove(me)
            bm.free()
        mesh = bpy.data.meshes.new(self.name)
        whole.to_mesh(mesh)
        whole.free()
        for m in mats:
            mesh.materials.append(m)
        obj = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(obj)
        mesh.calc_loop_triangles()
        self.stats = {"tris": len(mesh.loop_triangles), "parts": len(self.parts), "hidden_faces": hidden,
                      "flipped": flipped, "degenerate": degenerate, "coplanar": _coplanar_pairs(mesh, owner)}
        self.materials = mats
        return obj


def _coplanar_pairs(mesh, owner):
    """Пары видимых осевых граней разных деталей в одной плоскости, смотрящих в одну сторону и перекрывающихся
    (мерцание в игре). Должно быть 0."""
    groups = {}
    for poly in mesh.polygons:
        n = poly.normal
        axis = max(range(3), key=lambda k: abs(n[k]))
        if abs(n[axis]) < 0.999:
            continue
        co = [mesh.vertices[v].co for v in poly.vertices]
        key = (axis, n[axis] > 0, round(co[0][axis], 3))
        others = [k for k in range(3) if k != axis]
        rect = tuple((min(c[k] for c in co), max(c[k] for c in co)) for k in others)
        groups.setdefault(key, []).append((owner[poly.index], rect))
    pairs = []
    for (axis, positive, coord), items in groups.items():
        for a in range(len(items)):
            for b in range(a + 1, len(items)):
                (oa, ra), (ob, rb) = items[a], items[b]
                if oa != ob and all(min(ra[k][1], rb[k][1]) - max(ra[k][0], rb[k][0]) > 0.002 for k in range(2)):
                    pairs.append(f"{'+' if positive else '-'}{'xyz'[axis]}={coord} детали {oa}/{ob} {ra}")
    return pairs


# ── Развёртка, запекание, экспорт ────────────────────────────────────────────────────────────────────────────


def _select_only(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def _boost_islands(obj, art):
    """Острова развёртки граней с ключами art.uv_boost увеличиваются вокруг своих центров (до упаковки): им
    достаётся больше текстуры. Остров — грани, связанные общими вершинами с одинаковыми UV."""
    keys = list(art.colors)
    factor = {keys.index(k): f for k, f in art.uv_boost.items()}
    bm = bmesh.from_edit_mesh(obj.data)
    uvl = bm.loops.layers.uv.active
    faces = [f for f in bm.faces if f.material_index in factor]
    parent = {f.index: f.index for f in faces}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}  # (вершина, UV) → грань
    for f in faces:
        for loop in f.loops:
            key = (loop.vert.index, round(loop[uvl].uv.x, 5), round(loop[uvl].uv.y, 5))
            if key in seen:
                parent[root(f.index)] = root(seen[key])
            else:
                seen[key] = f.index
    islands = {}
    for f in faces:
        islands.setdefault(root(f.index), []).append(f)
    for group in islands.values():
        loops = [loop for f in group for loop in f.loops]
        center = sum((loop[uvl].uv for loop in loops), Vector((0.0, 0.0))) / len(loops)
        k = factor[group[0].material_index]
        for loop in loops:
            loop[uvl].uv = center + (loop[uvl].uv - center) * k
    bmesh.update_edit_mesh(obj.data)


def _align_islands(obj):
    """Каждый остров развёртки поворачивается так, чтобы осевые рёбра модели легли вдоль строк и столбцов текселей:
    прямые стороны квадратов D39 в карте — ровные линии, а не «лесенка» под углом. Угол острова — среднее (по длине)
    отклонение его осевых рёбер от осей карты по модулю 90°. Остров без осевых рёбер (диски, бруски) не трогается."""
    bm = bmesh.from_edit_mesh(obj.data)
    uvl = bm.loops.layers.uv.active
    faces = list(bm.faces)
    parent = {f.index: f.index for f in faces}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for f in faces:
        for loop in f.loops:
            key = (loop.vert.index, round(loop[uvl].uv.x, 5), round(loop[uvl].uv.y, 5))
            if key in seen:
                parent[root(f.index)] = root(seen[key])
            else:
                seen[key] = f.index
    islands = {}
    for f in faces:
        islands.setdefault(root(f.index), []).append(f)
    turned = 0
    for group in islands.values():
        c4 = s4 = 0.0
        for f in group:
            for loop in f.loops:
                d = loop.link_loop_next.vert.co - loop.vert.co
                du = loop.link_loop_next[uvl].uv - loop[uvl].uv
                if d.length < 0.02 or du.length < 1e-7 or max(abs(x) for x in d.normalized()) < 0.999:
                    continue
                a = math.atan2(du.y, du.x)
                c4 += d.length * math.cos(4 * a)
                s4 += d.length * math.sin(4 * a)
        if c4 == 0 and s4 == 0:
            continue
        ang = math.atan2(s4, c4) / 4
        if abs(ang) < 1e-5:
            continue
        loops = [loop for f in group for loop in f.loops]
        center = sum((loop[uvl].uv for loop in loops), Vector((0.0, 0.0))) / len(loops)
        ca, sa = math.cos(-ang), math.sin(-ang)
        for loop in loops:
            p = loop[uvl].uv - center
            loop[uvl].uv = center + Vector((p.x * ca - p.y * sa, p.x * sa + p.y * ca))
        turned += 1
    bmesh.update_edit_mesh(obj.data)
    return turned


def _downsample(arr, ss, unit=False):
    """Среднее по блокам ss × ss (сглаживание запекания с запасом); unit — карта нормалей: среднее направление."""
    if ss == 1:
        return arr
    h, w = arr.shape[0] // ss, arr.shape[1] // ss
    if unit:
        n = arr * 2 - 1
        n = n.reshape(h, ss, w, ss, 3).mean(axis=(1, 3))
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
        return (n + 1) / 2
    return arr.reshape(h, ss, w, ss, 3).mean(axis=(1, 3))


def bake(obj, art, texdir, prefix, ss=1, pack_margin=0.004, margin_type=None, align=False, project_angle=50, device="CPU"):
    """Развёртка, запекание цвета (эмиссия), окклюзии и нормалей, итоговые карты и материал для превью и FBX.
    Пишет <prefix>_color.png и <prefix>_normal.png; возвращает статистику развёртки.
    ss > 1 — цвет и нормали запекаются в карту в ss раз крупнее и сжимаются до TEX усреднением (Cycles берёт одну точку
    на тексель, без сглаживания: тонкий контур выходит «лесенкой»); окклюзия плавная — сразу TEX.
    pack_margin — зазор между островами (доля карты); margin_type — как заполнять зазор ("ADJACENT_FACES": цветом
    соседней по модели грани, а не соседнего острова карты); align — острова по сетке текселей (_align_islands), при
    упаковке поворот только на 90°; project_angle — предел угла Smart UV Project (при 50° часть крупных граней
    проецируется вдоль нормали фасок, под 45°, и сжимается по одной оси на ~30 %); device — "GPU", если карта уже выбрана в
    настройках Cycles. По умолчанию — как раньше."""
    scene = bpy.context.scene
    others = [o for o in scene.objects if o is not obj and o.type == "MESH"]
    for o in others:
        o.hide_render = True
    _select_only(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(project_angle), island_margin=0.0, area_weight=0.0,
                             scale_to_bounds=False)
    if art.uv_boost:
        _boost_islands(obj, art)
    if align:
        _align_islands(obj)
        bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", margin_method="FRACTION", margin=pack_margin,
                                shape_method="CONCAVE")
    else:
        bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=pack_margin, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    scene.render.engine = "CYCLES"
    scene.cycles.device = device
    if margin_type:
        scene.render.bake.margin_type = margin_type
    scene.world = scene.world or bpy.data.worlds.new("Bake")
    scene.world.light_settings.distance = 0.5

    def run(kind):
        k = 1 if kind == "ao" else ss
        size = TEX * k
        scene.render.bake.margin = 8 * k
        img = bpy.data.images.new(f"{prefix}_{kind}", size, size, alpha=False, float_buffer=True)
        for m in art.materials:
            target = m.node_tree.nodes["BakeTarget"]
            target.image = img
            m.node_tree.nodes.active = target
            bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            bsdf.inputs["Emission Strength"].default_value = 1.0 if kind == "color" else 0.0
        scene.cycles.samples = {"color": 4, "ao": 64, "normal": 8}[kind]
        if kind == "normal":
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
        else:
            bpy.ops.object.bake(type="EMIT" if kind == "color" else "AO")
        arr = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(arr)
        bpy.data.images.remove(img)
        return _downsample(arr.reshape(size, size, 4)[::-1, :, :3], k, unit=kind == "normal")

    color, normal = run("color"), run("normal")
    if not getattr(art, "finish", None):  # у красок с finish тени стыков уже в цвете — второй раз не темним
        color = color * (AO_MIX + (1 - AO_MIX) * run("ao")[..., :1])
    maps = {"color": to_srgb(color), "normal": normal}
    paths = {}
    for kind, arr in maps.items():
        paths[kind] = os.path.join(texdir, f"{prefix}_{kind}.png")
        _save_png(paths[kind], arr)
    rough = os.path.join(texdir, "art_roughness.png")
    if not os.path.exists(rough):
        _save_png(rough, np.full((64, 64, 3), 0.5, np.float32))
    paths["roughness"] = rough

    final = bpy.data.materials.new(obj.name)
    final.use_nodes = True
    final.use_backface_culling = True  # как в Roblox: вывернутая грань сразу видна дырой
    nt = final.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    for kind, path in paths.items():
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(path)
        t.image.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
        if kind == "normal":
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(t.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        else:
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color" if kind == "color" else "Roughness"])
    obj.data.materials.clear()
    obj.data.materials.append(final)
    for poly in obj.data.polygons:
        poly.material_index = 0
    for o in others:
        o.hide_render = False

    # Доля текстуры под развёрткой и плотность текселей (на стад).
    me = obj.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    uv_area = surf = 0.0
    for lt in me.loop_triangles:
        a, b, c = (Vector(uv[i].uv) for i in lt.loops)
        uv_area += abs((b - a).cross(c - a)) / 2
        surf += lt.area
    return {"uv_fill": uv_area, "texels_per_stud": TEX * math.sqrt(uv_area / surf) if surf else 0}


def _save_png(path, arr):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr
    img.pixels.foreach_set(rgba[::-1].ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()


def split_groups(obj, art, pivots, collection):
    """Запечённый меш → отдельные объекты по группам art.face_groups; начало координат каждого — его точка вращения
    pivots[группа] (Vector в координатах модели). Материал общий. Исходный объект удаляется."""
    out = {}
    me = obj.data
    for group, pivot in pivots.items():
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        dead = [f for f in bm.faces if art.face_groups[f.index] != group]
        bmesh.ops.delete(bm, geom=dead, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bmesh.ops.translate(bm, vec=-Vector(pivot), verts=bm.verts)
        part = bpy.data.meshes.new(f"{obj.name}_{group}")
        bm.to_mesh(part)
        bm.free()
        part.materials.append(me.materials[0])
        o = bpy.data.objects.new(f"{obj.name}_{group}", part)
        o.location = pivot
        collection.objects.link(o)
        out[group] = o
    missing = set(art.face_groups) - set(pivots)
    if missing:
        raise KeyError(f"{obj.name}: нет точек вращения для {missing}")
    bpy.data.objects.remove(obj)
    return out


def export_fbx(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="STRIP")


def studio_json(obj, path):
    """Меш в осях Roblox для предпросмотра в Studio (EditableMesh): вершины, нормали углов, UV."""
    me = obj.data
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    verts, index, tri = [], {}, []
    for lt in me.loop_triangles:
        ids = []
        for li in lt.loops:
            co = me.vertices[me.loops[li].vertex_index].co
            nr = me.corner_normals[li].vector
            u = uvl[li].uv
            k = (round(co.x, 4), round(co.y, 4), round(co.z, 4), round(nr.x, 3), round(nr.y, 3), round(nr.z, 3),
                 round(u[0], 5), round(u[1], 5))
            if k not in index:
                index[k] = len(verts)
                verts.append(k)
            ids.append(index[k])
        tri.append(ids)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"v": [[k[0], k[2], -k[1]] for k in verts], "n": [[k[3], k[5], -k[4]] for k in verts],
                   "uv": [[k[6], 1 - k[7]] for k in verts], "t": tri}, f)


# ── Проверочные рендеры ──────────────────────────────────────────────────────────────────────────────────────


class Preview:
    """Тёмная студия (как у эталона): пол-циклорама, три источника, камера; кадры PNG."""

    def __init__(self, collection):
        scene = bpy.context.scene
        self.scene = scene
        engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
        scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scene.view_settings.view_transform = "Standard"
        try:
            scene.eevee.use_raytracing = True
        except AttributeError:
            pass
        world = bpy.data.worlds.new("Studio")
        world.use_nodes = True
        bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs["Color"].default_value = (0.75, 0.78, 0.85, 1)
        bg.inputs["Strength"].default_value = 0.55
        scene.world = world
        floor = bpy.data.meshes.new("Floor")
        sweep = [(-80.0, 0.0), (6.0, 0.0)] + [(6.0 + 9 * math.sin(math.pi / 2 * k / 12),
                                                9 - 9 * math.cos(math.pi / 2 * k / 12)) for k in range(1, 13)]
        sweep.append((15.0, 50.0))
        floor.from_pydata([(x, y, z) for (y, z) in sweep for x in (-80.0, 80.0)], [],
                          [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(sweep) - 1)])
        for poly in floor.polygons:
            poly.use_smooth = True
        fm = bpy.data.materials.new("Floor")
        fm.use_nodes = True
        fb = next(n for n in fm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        fb.inputs["Base Color"].default_value = (0.018, 0.022, 0.04, 1)
        fb.inputs["Roughness"].default_value = 0.6
        floor.materials.append(fm)
        collection.objects.link(bpy.data.objects.new("Floor", floor))
        self.lights = []
        for name, loc, energy, size in (("Key", (-5, -9, 9), 1900, 7), ("Fill", (7, -6, 4), 900, 8),
                                        ("Rim", (2, 8, 7), 1600, 6)):
            data = bpy.data.lights.new(name, "AREA")
            data.energy, data.size = energy, size
            light = bpy.data.objects.new(name, data)
            light.location = loc
            light.rotation_euler = (Vector(loc) - Vector((0, 0, 1.5))).to_track_quat("Z", "Y").to_euler()
            scene.collection.objects.link(light)
            self.lights.append((light, Vector(loc)))
        self.cam_data = bpy.data.cameras.new("Cam")
        self.cam = bpy.data.objects.new("Cam", self.cam_data)
        scene.collection.objects.link(self.cam)
        scene.camera = self.cam

    def aim_lights(self, center):
        """Свет следует за группой (для общего кадра со смещённым центром)."""
        for light, loc in self.lights:
            light.location = loc + Vector((center.x, 0, 0))
            light.rotation_euler = (light.location - Vector((center.x, 0, 1.5))).to_track_quat("Z", "Y").to_euler()

    def shot(self, path, eye, target, lens, res):
        self.scene.render.resolution_x, self.scene.render.resolution_y = res
        self.cam_data.lens = lens
        self.cam.location = eye
        self.cam.rotation_euler = (Vector(eye) - Vector(target)).to_track_quat("Z", "Y").to_euler()
        self.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return path


def bounds(obj):
    co = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    return lo, hi


def render_item(prev, obj, out_dir):
    """Повороты (спереди, 3/4, сбоку, сзади) одной полосой и крупный кадр 3/4; остальные модели скрыты."""
    hidden = [o for o in bpy.context.scene.objects if o.type == "MESH" and o is not obj and o.name != "Floor"]
    for o in hidden:
        o.hide_render = True
    lo, hi = bounds(obj)
    size = max(hi - lo)
    cz = (lo.z + hi.z) / 2
    dist = 2.7 * size + 1.0
    tiles = []
    for label, angle in (("front", 0), ("34", -40), ("side", -90), ("back", 180)):
        obj.rotation_euler = (0, 0, math.radians(angle))
        path = os.path.join(out_dir, f"{obj.name}_turn_{label}.png")
        tiles.append(prev.shot(path, (0, -dist, cz + 0.28 * size), (0, 0, cz), 75, (700, 900)))
    obj.rotation_euler = (0, 0, 0)
    hero = prev.shot(os.path.join(out_dir, f"{obj.name}_hero.png"),
                     (-0.62 * dist, -0.85 * dist, cz + 0.55 * size), (0, 0, cz - 0.05 * size), 75, (1100, 1100))
    strip(tiles, os.path.join(out_dir, f"{obj.name}_turns.png"))
    for o in hidden:
        o.hide_render = False
    return hero


def strip(paths, out_path, gap=0):
    tiles = []
    for p in paths:
        im = bpy.data.images.load(p)
        w, h = im.size
        px = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(px)
        tiles.append(px.reshape(h, w, 4))
        if gap:
            tiles.append(np.ones((h, gap, 4), np.float32))
    if gap:
        tiles = tiles[:-1]
    row = np.concatenate(tiles, axis=1)
    out = bpy.data.images.new("strip", row.shape[1], row.shape[0], alpha=False)
    out.colorspace_settings.name = "Non-Color"
    out.pixels.foreach_set(row.ravel())
    out.filepath_raw = out_path
    out.file_format = "PNG"
    out.save()
    return out_path


def mannequin(collection, x, y=0.2):
    """Блочный манекен Roblox (рост ≈ 5.2 стада) для сравнения масштаба."""
    grey = bpy.data.materials.new("Mannequin")
    grey.use_nodes = True
    next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (
        *lin("9FA9BC"), 1)
    for center, size in (((0, 0, 4.65), (1.15, 1.15, 1.15)), ((0, 0, 3.2), (2.0, 1.0, 1.75)),
                         ((-1.5, 0, 3.2), (0.95, 0.95, 1.75)), ((1.5, 0, 3.2), (0.95, 0.95, 1.75)),
                         ((-0.5, 0, 1.15), (0.95, 0.95, 2.3)), ((0.5, 0, 1.15), (0.95, 0.95, 2.3))):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.05, segments=2, affect="EDGES")
        bmesh.ops.translate(bm, vec=Vector(center) + Vector((x, y, 0)), verts=bm.verts)
        me = bpy.data.meshes.new("Mannequin")
        bm.to_mesh(me)
        bm.free()
        me.materials.append(grey)
        collection.objects.link(bpy.data.objects.new("Mannequin", me))
