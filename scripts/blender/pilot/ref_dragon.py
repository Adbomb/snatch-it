"""Общий каркас дракона по референсу владельца (2026-12-09, v2 по замечаниям дизайнера): огненный и теневой драконы.

Что делает: строит части дракона в стиле наших боссов (D39: ступени, кольца, блоки 2–3 близких оттенков) —
округлые массы тела (грудь, брюхо, плечи, бёдра — ступенчатые купола), шею с золотыми сегментами по горлу и брюху,
СВОЮ драконью голову (череп ступенями, тяжёлая надбровная пластина, под ней маленькие глубоко посаженные глаза,
морда с ноздрями сверху, клыки, гребни-плавники на скулах, толстые изогнутые рога назад, самоцвет в золотой оправе
на лбу), пасть отдельной частью (Jaw), крылья (кость-рука, четыре пальца, зубчатый край перепонки, переход цвета от
руки к краю), шипы по всему хребту и хвосту, толстые лапы с тремя крупными когтями. Из набора — только глаза, веки
и брови (подогнаны под голову). Различия драконов — словарь V модуля (цвета, наконечник хвоста, самоцвет,
кристаллы). Модули: d99r_fire_dragon.py, d99r_shadow_dragon.py; сборка позы — kit_beast.py.
Зависит от Blender, kit_beast.py, boss_kit.py, d39_limbs.py.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import boss_kit as BK  # noqa: E402
import d39_limbs as L  # noqa: E402
import kit_beast as KB  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

C = KB.C

K = 0.795
DROP = 0.0
BODY_C = Vector((0.0, 0.3, 1.85))
NECK = Vector((0.0, -1.3, 2.75))  # шарнир шеи в осях головы
HEAD_P = NECK
HEAD_S = 1.05
HEAD_OFF = (0.0, 0.1, 0.75)  # v5: подобрано по наложению на референс (overlay_tune)  # голова вынесена вперёд и вверх на шее (дизайнер v3: тело длинное, не «столбик»)
JAW_HINGE = Vector((0.0, -1.85, 2.82))
TAIL_ROOT = Vector((0.0, 2.3, 1.95))
WING_ROOT = (0.5, -0.5, 2.55)  # |x|, y, z плеча крыла
WING_K = 1.0  # крылья крупнее (дизайнер v4: как у референса)
EYE_CAM = (0.0, -2.2, 3.45)
POV_PITCH = 10.0
POV_LENS = 16.0
# блоки оттенков (замечание дизайнера 1): клетка = половина шага колец, контраст низкий
# v3: кольца крупнее и бледнее, блоки крупнее — тело не «куча кирпичей»
BLOCKS = {"cell": 0.6, "contrast": 0.22, "keys": {"spike", "horn", "frill", "membrane", "membraneD", "lightD",
                                                   "mainL", "mainD", "claw"},
          "ring": {"step": 0.6, "size": 0.42, "rad": 0.1, "width": 0.035, "dark": 0.2, "bump": 0.5}}
BROW_Y = -2.14  # передняя грань надбровной пластины


class DragonFace(BK.FaceLayout):
    """Глаза маленькие и глубокие, под надбровной пластиной; брови — по нижнему краю пластины."""

    def brow(self, s):
        x, z = self.eye_xz
        dx, dz = self.brow_d
        return BK.at(s * (x + dx), BROW_Y - 0.02, z + dz, k=self.w)


FACE = DragonFace(front=-1.975, eye=(0.32, 3.42), eye_w=0.44, eye_h=0.74, brow=(0.0, 0.16), nose=(3.0, 0.3),
                  nose_y=-2.66, mouth=(2.73, 0.7), mouth_y=-2.65, cheek=(0.5, 2.95, 0.2), cheek_y=-2.0)

LEGS = {
    "FL": (0.8, -0.7, 1.72, 0.74, 0.7, True),  # длины = высота бедра − лодыжка: лапа прямая, не «ромб»  # v5: стоит на четырёх прямых лапах-столбах, лапы видны из-под тела
    "FR": (-0.65, -0.6, 1.72, 0.74, 0.7, True),
    "BL": (0.76, 1.8, 1.78, 0.76, 0.72, False),  # задние дальше назад — тело длинное, горизонтальное
    "BR": (-0.76, 1.8, 1.78, 0.76, 0.72, False),
}
YAW = 10.0
ANK = 0.3
SOLE = [(-0.86, -0.3), (0.3, -0.3)]
SOLES = {n: SOLE for n in LEGS}
TOE = (0.0, -0.8, -0.2)

_STAND = {"FL": (-0.05, ANK, 0.0), "FR": (-0.35, ANK, 0.0), "BL": (-0.15, ANK, 0.0), "BR": (-0.15, ANK, 0.0)}
# wing — (разворот наружу °, подъём °); jaw — открытие пасти °; tail — взмах хвоста °
POSES = {
    "idle": {"lift": 0.0, "pitch": -3.0, "head": (16.0, 6.0, 3.0), "look": (0.05, 0.0), "cover": 0.0,
             "brow": "angry", "mouth": "smile", "jaw": 0.0, "wing": (24.0, 4.0), "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": -0.05, "pitch": 4.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.04), "cover": 0.12,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (60.0, -4.0), "tail": -12.0,
              "legs": {"FR": (-0.5, ANK, 14.0), "BL": (-0.4, ANK, 8.0), "FL": (0.4, ANK + 0.1, -30.0),
                       "BR": (0.5, ANK + 0.1, -32.0)}},
    "run_b": {"lift": 0.1, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.12,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (60.0, 16.0), "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.05, ANK, 0.0), "FL": (-0.24, 0.7, 26.0),
                       "BR": (0.24, 0.66, -26.0)}},
    "gag": {"lift": 0.0, "pitch": -6.0, "head": (0.0, -18.0, 0.0), "look": (0.0, 0.1), "cover": 0.0,
            "brow": "surprised", "mouth": "smile", "jaw": 28.0, "wing": (76.0, 22.0), "tail": 22.0,
            "legs": {"FL": (-0.16, ANK, 0.0), "FR": (-0.1, ANK, 0.0), "BL": (0.16, ANK, 0.0),
                     "BR": (0.1, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]


def _aim(pos, d):
    """Оси детали: основание в pos, ось z — по направлению d."""
    q = Vector(d).normalized().to_track_quat("Z", "Y")
    return Matrix.Translation(pos) @ q.to_matrix().to_4x4()


def spike(a, key, y, z, h, ln=0.36, w=0.14, lean=0.14, m=None):
    """Шип-пластина гребня: треугольник основанием (длина ln) на хребте, остриём назад-вверх (D39: острые рёбра)."""
    a.prism(key, [(z - 0.04, y - ln / 2), (z - 0.04, y + ln / 2), (z + h, y + lean)], -w / 2, w / 2, axis="x",
            bevel=0, matrix=m)


# ── Тело: крупные чистые массы (v4), 5 широких сегментов брюха по груди, светлые пятна на плечах и бёдрах ──────────

# сегменты брюха (дизайнер v4): 5 широких пластин по груди от живота до горла — (y, z) точки переднего края снизу
# вверх и ширина каждой; ещё две под животом
CHEST = [(-1.42, 1.22), (-1.62, 1.66), (-1.68, 2.16), (-1.86, 2.66), (-2.08, 3.18), (-2.28, 3.7)]
CHEST_W = (1.34, 1.3, 1.18, 1.02, 0.86)
UNDER = [(1.9, 1.5), (1.0, 1.48), (0.2, 1.46), (-0.6, 1.46), (-1.3, 1.48)]
SPINE = [(-1.55, 3.9, 0.26), (-1.1, 3.4, 0.3), (-0.5, 2.62, 0.34), (-0.05, 2.52, 0.36), (0.45, 2.52, 0.36),
         (0.95, 2.52, 0.34), (1.42, 2.52, 0.32), (1.9, 2.5, 0.3)]  # шипы хребта: (y, z, высота)


def _plates(a, pts, widths, keys, depth=0.32):
    """Пластины брюха по ломаной pts, через одну — тон темнее, у каждой кромка сверху."""
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(pts, pts[1:])):
        d = Vector((0.0, y1 - y0, z1 - z0))
        n = Vector((0.0, -d.z, d.y)).normalized()
        q0, q1 = Vector((0.0, y0, z0)) + d * 0.03 + n * 0.06, Vector((0.0, y1, z1)) - d * 0.03 + n * 0.06
        w = widths[i] if isinstance(widths, tuple) else widths
        BK.bar(a, keys[i % 2], q0, q1, w, depth)
        BK.bar(a, keys[1], q1 + n * (depth / 2 - 0.02) - d * 0.1, q1 + n * (depth / 2 - 0.02), w * 0.92, 0.06)


def body(a, p, V):
    # крупные чистые массы: длинное тело, бочка груди, шея; ступени — только по краю (step)
    KB.chunk(a, "main", (0.0, 0.5, 2.05), 0.76, 1.6, 0.52, step=0.16)  # длинное горизонтальное тело
    KB.chunk(a, "main", (0.0, -0.86, 2.06), 0.86, 0.68, 0.86, step=0.14)  # бочка груди
    KB.chunk(a, "main", (0.0, -1.5, 3.0), 0.54, 0.52, 0.52, step=0.16)  # шея вперёд-вверх
    KB.chunk(a, "main", (0.0, -1.78, 3.5), 0.46, 0.46, 0.46, step=0.16)
    for s in (1, -1):
        KB.chunk(a, "main", (s * 0.62, -0.7, 2.24), 0.24, 0.42, 0.36, step=0.16)  # плечо — над лапой, лапа видна
        KB.chunk(a, "main", (s * 0.64, 1.77, 2.22), 0.42, 0.56, 0.46, step=0.16)  # бедро — над лапой
        # светлые пятна-блоки на плече и бедре (как на референсе) — крупные
        for y, z, r, x in ((-1.0, 2.3, 0.2, 1.02), (-0.7, 1.98, 0.13, 1.02), (1.64, 2.3, 0.22, 1.14),
                           (1.96, 1.92, 0.14, 1.14)):
            a.box(V["patch"], s * x - 0.03, s * x + 0.03, y - r, y + r, z - r, z + r, bevel=0)
    _plates(a, CHEST, CHEST_W, ("light", "lightD"))  # грудь: 5 широких сегментов
    _plates(a, UNDER, 1.1, ("light", "lightD"), depth=0.24)  # под животом
    for y, z, h in SPINE:  # шипы по всему хребту: шея, спина, круп
        spike(a, V["spike"], y, z, h)


# ── Голова: череп ступенями, надбровная пластина, глубокие глаза, морда, клыки, гребни, рога, самоцвет ──────────


def head(a, p, V):
    BK.oct_y(a, "main", -0.66, 0.66, 2.86, 3.86, 0.2, -1.96, -1.05)  # череп
    BK.oct_y(a, "main", -0.54, 0.54, 3.08, 3.72, 0.16, -1.1, -0.82)  # затылок ступенью
    a.box("main", -0.7, 0.7, BROW_Y, -1.6, 3.62, 3.86)  # надбровная пластина нависает над глазами
    a.box("mainD", -0.66, 0.66, BROW_Y - 0.01, BROW_Y + 0.08, 3.61, 3.65, bevel=0)  # тень под пластиной
    for s in (1, -1):  # скулы: выступают под глазами и сбоку — глаза в глубине
        a.box("main", *BK.sx(s, 0.5, 0.72), -2.04, -1.55, 3.02, 3.22)
        a.box("main", *BK.sx(s, 0.62, 0.72), -2.02, -1.5, 3.2, 3.64)
    a.box("main", -0.5, 0.5, -3.0, -1.9, 2.8, 3.12)  # морда — длиннее (v5, по наложению)
    a.box("main", -0.4, 0.4, -3.04, -2.0, 3.1, 3.22)  # верх морды ступенью вперёд
    a.box("mainL", -0.42, 0.42, -3.06, -2.85, 3.0, 3.21, bevel=0.02)  # кончик носа светлее
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.1, 0.22), -3.0, -2.88, 3.21, 3.23, bevel=0)  # ноздри сверху
        x = s * 0.3  # клыки (v4): спереди два маленьких, по бокам по два совсем мелких — не «оскал»
        a.frustum(V["tooth"], (x - 0.05, x + 0.05, -2.98, -2.88), (x, x, -2.93, -2.93), 2.82, 2.6, bevel=0)
        for y in (-2.3, -2.06):
            a.frustum(V["tooth"], (*sorted((s * 0.44, s * 0.5)), y - 0.04, y + 0.04), (s * 0.47, s * 0.47, y, y),
                      2.82, 2.7, bevel=0)
        # гребни-плавники на скулах: три пластины веером назад, ступенями
        for k, (dz, ln, h) in enumerate(((0.5, 1.2, 0.3), (0.16, 1.5, 0.34), (-0.18, 1.2, 0.3))):  # крупнее (v5)
            z, y0 = 3.3 + dz, -1.65
            a.prism(V["frill"], [(z - h / 2, y0), (z + h / 2, y0), (z + h / 2 + 0.12, y0 + ln),
                                 (z + h / 2 - 0.04, y0 + ln + 0.1)], s * 0.66, s * (0.78 - 0.02 * k), axis="x",
                    bevel=0, matrix=C.tilt((s * 0.7, y0, z), "Z", s * 18.0))
        if V.get("horn_crystal"):  # теневой: рога — кристаллы (два больших, малые спереди и сзади)
            for pos, d, w, h in (((s * 0.38, -1.55, 3.78), (s * 0.15, 0.3, 1.0), 0.36, 1.0),
                                 ((s * 0.64, -1.2, 3.62), (s * 0.45, 0.5, 1.0), 0.24, 0.6),
                                 ((s * 0.2, -1.9, 3.84), (s * 0.15, -0.15, 1.0), 0.16, 0.36)):
                KB.crystal(a, V["horn"], V["horn"] + "L", w, h, m=_aim(pos, d))
            continue
        # рога: толстые, изогнутые назад, сужаются ступенями
        path = [Vector((s * 0.36, -1.3, 3.7)), Vector((s * 0.4, -1.22, 4.1)), Vector((s * 0.43, -1.06, 4.42)),
                Vector((s * 0.44, -0.84, 4.62))]  # v5: рога дальше назад и выше (по наложению)
        widths = (0.44, 0.34, 0.24)
        for i, (q0, q1) in enumerate(zip(path, path[1:])):
            d = (q1 - q0).normalized()
            BK.bar(a, V["horn"], q0 - d * 0.06, q1 + d * 0.04, widths[i], widths[i] * 0.95)
            BK.bar(a, V["hornD"], q0 + d * 0.02, q0 + d * 0.08, widths[i] * 1.06)  # кольцо-ступень рога
        tip, d = path[-1], (path[-1] - path[-2]).normalized()
        BK.bar(a, V["horn"], tip - d * 0.04, tip + d * 0.16, 0.1)  # острие
        # малые рога за большими
        BK.bar(a, V["horn"], Vector((s * 0.58, -1.25, 3.66)), Vector((s * 0.72, -0.95, 3.92)), 0.18)
        BK.bar(a, V["horn"], Vector((s * 0.72, -0.95, 3.92)), Vector((s * 0.78, -0.72, 3.98)), 0.11)
    if V.get("mouth_glow"):  # теневой: светится только нёбо и глотка внутри пасти, клыки обычные
        a.box(V["mouth"], -0.38, 0.38, -2.6, -1.95, 2.77, 2.795, bevel=0)  # нёбо
        a.box(V["mouth"], -0.38, 0.38, -1.96, -1.92, 2.52, 2.8, bevel=0)  # глотка
    if V.get("brow_gem"):  # самоцвет-ромб на лбу в золотой оправе
        a.box("main", -0.36, 0.36, BROW_Y + 0.04, -1.5, 3.84, 4.1)  # лоб-пластина под оправой
        dia = [(0.0, 3.6), (0.3, 3.9), (0.0, 4.2), (-0.3, 3.9)]
        a.prism("metal", dia, BROW_Y - 0.1, BROW_Y + 0.1, axis="y")  # золотая оправа-ромб
        a.frame("rim", dia, 0.04, BROW_Y - 0.11, BROW_Y - 0.09, axis="y", bevel=0)
        a.prism("gem", BK.scaled(dia, 0.62, 0.0, 3.9), BROW_Y - 0.17, BROW_Y - 0.08, axis="y", bevel=0)
        a.prism("gemL", [(-0.1, 3.92), (0.0, 4.02), (-0.04, 4.06), (-0.12, 3.98)], BROW_Y - 0.18, BROW_Y - 0.16,
                axis="y", bevel=0)  # блик


def jaw(a, p, V):
    """Нижняя челюсть: светлая (как сегменты горла), пасть, язык, нижние клыки."""
    a.box("light", -0.47, 0.47, -2.88, -1.85, 2.5, 2.82)  # длиннее под длинной мордой (v5)
    a.box("lightD", -0.42, 0.42, -2.78, -1.85, 2.4, 2.52, bevel=0.02)  # подбородок ступенью
    a.box(V.get("mouth", "mouth"), -0.38, 0.38, -2.76, -1.9, 2.81, 2.84, bevel=0)
    a.box("tongue", -0.18, 0.18, -2.6, -2.0, 2.83, 2.87, bevel=0)


# ── Крыло: кость-рука, четыре пальца, перепонка с зубчатым краем, переход цвета от руки к краю ─────────────────

ROOT, ELBOW, WRIST = (0.0, 0.0), (0.59, 1.18), (1.08, 2.25)  # (y назад, z вверх): рука вверх, запястье спереди
TIPS = [(3.35, 2.42), (3.08, 1.18), (2.27, 0.23), (1.19, -0.33)]  # v5: длинные пальцы веером из запястья назад-вниз
NOTCH = 0.3  # глубина выемки между пальцами (доля к запястью)


def _toward(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def _membrane(scale):
    """Контур перепонки: запястье → концы пальцев с выемками-ступенями между ними → корень → локоть.
    scale < 1 — внутренний контур (ближе к руке) для перехода цвета."""
    tips = [_toward(WRIST, t, scale) for t in TIPS]
    pts = [WRIST]
    for i, t in enumerate(tips):
        if i:
            prev = tips[i - 1]
            mid = _toward(_toward(prev, t, 0.5), WRIST, NOTCH)  # выемка
            a, b = _toward(prev, mid, 0.5), _toward(mid, t, 0.5)
            pts += [a, (mid[0], a[1]), mid, (b[0], mid[1]), b]  # зубцы ступенями
        pts.append(t)
    pts += [_toward(ROOT, tips[-1], 0.25), ROOT, ELBOW]
    return pts


def wing(a, p, V, s):
    BK.slab(a, V["membrane"], _membrane(1.0), -0.035, 0.035)
    BK.slab(a, V["membraneD"], _membrane(0.58), -0.05, 0.05)  # переход: у руки — темнее, к краю — светлее
    for (y0, z0), (y1, z1), w in ((ROOT, ELBOW, 0.26), (ELBOW, WRIST, 0.22)):
        BK.bar(a, "main", Vector((0.0, y0, z0)), Vector((0.0, y1, z1)), w)
    for t in TIPS:  # пальцы: толще у запястья, тоньше к концу
        mid = _toward(WRIST, t, 0.5)
        BK.bar(a, "main", Vector((0.0, *WRIST)), Vector((0.0, *mid)), 0.14)
        BK.bar(a, "main", Vector((0.0, *mid)), Vector((0.0, *t)), 0.1)
    a.box("main", -0.15, 0.15, ELBOW[0] - 0.13, ELBOW[0] + 0.13, ELBOW[1] - 0.13, ELBOW[1] + 0.13)  # локоть
    a.box("main", -0.13, 0.13, WRIST[0] - 0.13, WRIST[0] + 0.13, WRIST[1] - 0.13, WRIST[1] + 0.13)  # запястье
    a.frustum(V["claw"], (-0.07, 0.07, WRIST[0] - 0.1, WRIST[0] + 0.06), (0.0, 0.0, WRIST[0] - 0.14,
              WRIST[0] - 0.14), WRIST[1] + 0.1, WRIST[1] + 0.28, bevel=0)  # коготь на запястье


def wing_matrix(g, mb, p, s):
    out, up = p["wing"]
    x, y, z = WING_ROOT
    return (g @ mb @ Matrix.Translation((s * x, y, z)) @ Matrix.Rotation(math.radians(-s * out), 4, "Z")
            @ Matrix.Rotation(math.radians(s * (6.0 + up * 0.3)), 4, "Y") @ Matrix.Rotation(math.radians(-up), 4, "X")
            @ Matrix.Scale(WING_K * p.get("wing_k", 1.0), 4))  # wing_k — своё крыло у варианта (теневой)


# ── Хвост: толстые звенья, загиб вверх, шипы по всей длине, наконечник модуля ─────────────────────────────────

TAIL = [Vector((0.0, 0.00, 0.00)), Vector((0.0, 0.65, -0.17)), Vector((0.0, 1.48, -0.19)), Vector((0.0, 1.68, -0.05)),
        Vector((0.0, 2.15, 0.29)), Vector((0.0, 2.18, 0.43))]  # v5: назад, вниз и дугой вверх
TAIL_W = (0.84, 0.74, 0.64, 0.55, 0.47)  # толстый, почти как лапа (v5)


def tail(a, p, V):
    ky, kz = p.get("tail_k", (1.0, 1.0))  # своя длина и изгиб хвоста у варианта (теневой)
    pts = [Vector((0.0, q.y * ky, q.z * kz)) for q in TAIL]
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        d = (p1 - p0).normalized()
        BK.bar(a, "main", p0 - d * 0.1, p1 + d * 0.06, TAIL_W[i], TAIL_W[i] * 0.94)
        n = Vector((0.0, -d.z, d.y))
        if n.z < 0:
            n = -n
        BK.bar(a, "light", p0 - n * TAIL_W[i] * 0.42, p1 - n * TAIL_W[i] * 0.42, TAIL_W[i] * 0.62, 0.08)  # брюшко
        ang = math.degrees(math.atan2(d.z, d.y))
        for t in (0.25, 0.75):  # два шипа на звено
            top = p0.lerp(p1, t) + n * TAIL_W[i] * 0.44
            spike(a, V["spike"], 0.0, 0.0, 0.3 - i * 0.05, ln=0.3 - i * 0.03,
                  m=Matrix.Translation(top) @ Matrix.Rotation(math.radians(ang), 4, "X"))
    V["tail_tip"](a, pts[-1], (pts[-1] - pts[-2]).normalized())


# ── Ноги: толстые блоками; лапа — основание, три пальца, три крупных когтя ──────────────────────────────────────


def upper(a, length, front, V):
    L.limb(a, "main", length, 0.58, 0.54, tiers=1, front=0.1 if front else 0.0, back=0.0 if front else 0.16,
           sx=0.92, cut=0.12)  # одна крупная масса, рёбра почти прямые (v5: блок)
    if V.get("body_gems"):  # теневой: светящийся квадрат-кристалл на наружной грани плеча и бедра
        x, z = 0.58 * 0.92, -length * 0.3
        for s in (1, -1):
            a.box("gem", s * x - 0.05, s * x + 0.05, -0.25, 0.25, z - 0.25, z + 0.25, bevel=0)
            a.box("gemL", s * x - 0.06, s * x + 0.06, -0.18, -0.04, z + 0.04, z + 0.18, bevel=0)


def lower(a, length, front, V):
    L.limb(a, "main", length, 0.6, 0.56, tiers=1, cap=0.7, tail=0.0, sx=0.95, cut=0.12)
    a.box("main", -0.34, 0.34, -0.62, -0.46, -0.22, 0.18, bevel=0.03)  # колено выступает вперёд
    if V.get("leg_glow"):  # теневой: светящиеся пятна на лапах
        for x, z, r in ((-0.14, -length * 0.45, 0.12), (0.16, -length * 0.7, 0.09)):
            a.box("gem", x - r, x + r, -0.56, -0.5, z - r, z + r, bevel=0)


def foot(a, front, name, V):
    a.box("main", -0.42, 0.42, -0.4, 0.3, -0.3, 0.08)  # основание
    a.box("mainD", -0.4, 0.4, -0.38, 0.28, -0.31, -0.26, bevel=0)  # подошва
    for x in (-0.27, 0.0, 0.27):  # три пальца и крупные когти
        a.box("mainL", x - 0.12, x + 0.12, -0.66, -0.36, -0.3, -0.06, bevel=0.02)
        a.prism(V["claw"], [(-0.3, -0.64), (-0.1, -0.66), (-0.22, -0.8), (-0.3, -0.82)], x - 0.09, x + 0.09,
                axis="x", bevel=0)


def install(M, V):
    """Подключить каркас к модулю M: позы, ноги, части и build с вариантом V."""
    for name in ("K", "DROP", "BODY_C", "NECK", "HEAD_P", "HEAD_S", "HEAD_OFF", "EYE_CAM", "POV_PITCH", "POV_LENS",
                 "FACE", "LEGS",
                 "YAW", "SOLES", "TOE", "POSES", "TAIL_ROOT", "JAW_HINGE", "BLOCKS"):
        if not hasattr(M, name):
            setattr(M, name, globals()[name])
    M.body = lambda a, p: body(a, p, V)
    M.head = lambda a, p: head(a, p, V)
    M.upper = lambda a, length, front: upper(a, length, front, V)
    M.lower = lambda a, length, front: lower(a, length, front, V)
    M.foot = lambda a, front, name: foot(a, front, name, V)

    def extra(add, g, mb, mh, p):
        add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p, V))
        add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), lambda a: tail(a, p, V))
        for side, s in (("L", 1), ("R", -1)):
            add("Wing" + side, wing_matrix(g, mb, p, s), lambda a, s=s: wing(a, p, V, s))

    M.extra = extra
    M.FACE_AT = KB.face_at(M, (0.0, -2.6, 3.3))
    M.build = lambda pose="idle": KB.build(M, pose)
    M.PROD_SPEC = KB.prod_spec({
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
        "WingL": ("Body", "wing", ("bbox", 0.5, 0.5, 0.0), None),
        "WingR": ("Body", "wing", ("bbox", 0.5, 0.5, 0.0), None),
    })
