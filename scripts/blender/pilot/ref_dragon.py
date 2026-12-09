"""Общий каркас дракона по референсу владельца (2026-12-09): огненный и теневой драконы — одна анатомия.

Что делает: строит части дракона в стиле наших боссов (D39: слоёные профили, ступени, кольца) — тело, шею с
брюшными щитками, голову с мордой-коробкой, пасть (отдельная часть Jaw), рога, гребни-уши, крылья с перепонкой
ступенями (WingL/R), хвост с гребнем и наконечником; ноги — толстые звенья и лапа набора с когтями. Чем драконы
различаются (цвета, наконечник хвоста, самоцвет на лбу или светящиеся глаза, кристаллы) — словарь V модуля.
Модули: d99r_fire_dragon.py, d99r_shadow_dragon.py; сборка позы — kit_beast.py.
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

K = 0.92
DROP = 0.0
BODY_C = Vector((0.0, 0.15, 1.45))
NECK = Vector((0.0, -1.2, 2.55))
HEAD_P = Vector((0.0, -1.6, 2.85))  # голова крупнее от основания (как на референсе)
HEAD_S = 1.32
JAW_HINGE = Vector((0.0, -1.95, 2.74))
TAIL_ROOT = Vector((0.0, 1.25, 1.42))
WING_ROOT = (0.5, -0.3, 1.95)  # |x|, y, z плеча крыла
WING_S = 1.45  # крылья крупнее (референс)
EYE_CAM = (0.0, -2.3, 3.3)
POV_PITCH = 10.0
POV_LENS = 16.0

FACE = BK.FaceLayout(front=-2.06, eye=(0.3, 3.3), eye_w=0.42, eye_h=0.72, brow=(0.02, 0.36), nose=(3.0, 0.3),
                     nose_y=-2.66, mouth=(2.73, 0.7), mouth_y=-2.65, cheek=(0.5, 2.95, 0.2), cheek_y=-2.0)

LEGS = {
    "FL": (0.64, -0.6, 1.05, 0.44, 0.42, True),
    "FR": (-0.64, -0.6, 1.05, 0.44, 0.42, True),
    "BL": (0.7, 0.82, 1.08, 0.46, 0.44, False),
    "BR": (-0.7, 0.82, 1.08, 0.46, 0.44, False),
}
YAW = 10.0
PAW_K = 0.82
ANK = 0.29 * PAW_K
SOLE = [(-0.84 * PAW_K, -0.29 * PAW_K), (0.3 * PAW_K, -0.29 * PAW_K)]
SOLES = {n: SOLE for n in LEGS}
TOE = (0.0, -0.75 * PAW_K, -0.2 * PAW_K)

_STAND = {"FL": (-0.08, ANK, 0.0), "FR": (-0.02, ANK, 0.0), "BL": (0.1, ANK, 0.0), "BR": (0.04, ANK, 0.0)}
# wing — (разворот наружу °, подъём °); jaw — открытие пасти °; tail — взмах хвоста °
POSES = {
    "idle": {"lift": 0.0, "pitch": 0.0, "head": (-8.0, 0.0, 4.0), "look": (0.06, 0.0), "cover": 0.12,
             "brow": "angry", "mouth": "smile", "jaw": 0.0, "wing": (40.0, 6.0), "tail": 0.0, "legs": _STAND},
    "run_a": {"lift": -0.05, "pitch": 4.0, "head": (0.0, 8.0, 0.0), "look": (0.0, -0.04), "cover": 0.14,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (44.0, -4.0), "tail": -12.0,
              "legs": {"FR": (-0.5, ANK, 14.0), "BL": (-0.4, ANK, 8.0), "FL": (0.4, ANK + 0.1, -30.0),
                       "BR": (0.5, ANK + 0.1, -32.0)}},
    "run_b": {"lift": 0.1, "pitch": -2.0, "head": (0.0, 2.0, 0.0), "look": (0.0, -0.04), "cover": 0.14,
              "brow": "angry", "mouth": "smile", "jaw": 6.0, "wing": (44.0, 16.0), "tail": 10.0,
              "legs": {"FR": (0.0, ANK, 0.0), "BL": (0.05, ANK, 0.0), "FL": (-0.24, 0.7, 26.0),
                       "BR": (0.24, 0.66, -26.0)}},
    "gag": {"lift": 0.0, "pitch": -6.0, "head": (0.0, -18.0, 0.0), "look": (0.0, 0.1), "cover": 0.0,
            "brow": "surprised", "mouth": "smile", "jaw": 26.0, "wing": (66.0, 22.0), "tail": 24.0,
            "legs": {"FL": (-0.16, ANK, 0.0), "FR": (-0.1, ANK, 0.0), "BL": (0.16, ANK, 0.0),
                     "BR": (0.1, ANK, 0.0)}},
}
POSES["pov"] = POSES["run_a"]

# ── Тело: слои, плечи и бёдра-блоки, чешуя рядами, гребень по хребту ────────────────────────────────────────────

BODY = [(-0.95, 0.95), (-1.15, 1.38), (-1.05, 1.85), (-0.6, 2.05), (0.3, 1.97), (1.0, 1.82), (1.32, 1.5), (1.28, 1.05),
        (0.9, 0.84), (-0.4, 0.82)]
SHOULDER = [(-1.02, 1.0), (-1.1, 1.62), (-0.8, 1.9), (-0.25, 1.85), (-0.2, 1.1), (-0.55, 0.9)]
HAUNCH = [(0.4, 1.0), (0.42, 1.68), (0.8, 1.88), (1.25, 1.66), (1.3, 1.1), (0.9, 0.9)]
SH_W, HA_W = 1.02, 1.08
# шея: передний край (y, z) снизу вверх — по нему брюшные щитки
NECK_FRONT = [(-1.12, 1.15), (-1.2, 1.6), (-1.36, 2.05), (-1.55, 2.5), (-1.68, 2.9)]
NECK_PROF = [(-1.0, 1.4), (-1.3, 1.9), (-1.6, 2.45), (-1.75, 2.95), (-1.2, 3.15), (-0.95, 2.6), (-0.55, 1.95)]


def _spine_spikes(a, V, pts):
    for y, z, h in pts:  # гребень: ступенчатые шипы-пластины по хребту
        a.frustum(V["spike"], (-0.08, 0.08, y - 0.14, y + 0.14), (-0.02, 0.02, y + 0.02, y + 0.08), z, z + h,
                  bevel=0)


def body(a, p, V):
    BK.layered(a, "main", BODY, [(0.72, 1.0, 1.0), (0.9, 0.93, 0.88), (0.98, 0.84, 0.74)], (0.15, 1.45))
    BK.layered(a, "main", SHOULDER, [(0.94, 1.0, 1.0), (SH_W, 0.92, 0.9)], (-0.65, 1.4))
    BK.layered(a, "main", HAUNCH, [(0.98, 1.0, 1.0), (HA_W, 0.92, 0.9)], (0.85, 1.4))
    BK.layered(a, "main", NECK_PROF, [(0.5, 1.0, 1.0), (0.62, 0.94, 0.94)], (-1.2, 2.3))
    # брюшные щитки: светлые пластины по переднему краю шеи и груди, между ними — ложбинки
    for (y0, z0), (y1, z1) in zip(NECK_FRONT, NECK_FRONT[1:]):
        d = Vector((0.0, y1 - y0, z1 - z0))
        n = Vector((0.0, -d.z, d.y)).normalized() * 0.1  # наружу (вперёд)
        w = 0.98 - (z0 - 1.15) * 0.18
        q0, q1 = Vector((0.0, y0, z0)) + d * 0.06 + n, Vector((0.0, y1, z1)) - d * 0.06 + n
        BK.bar(a, "light", q0, q1, w, 0.24)
    BK.oct_z(a, "light", -0.62, 0.62, -0.95, 0.9, 0.2, 0.76, 0.86)  # брюхо снизу
    for s in (1, -1):  # чешуя рядами на боках, плечах и бёдрах
        BK.rows(a, "pattern", w=0.8, h=0.5, nx=3, ny=2, r=0.07, alt="mainL",
                m=BK.at(s * 0.86, 0.15, 1.45, yaw=s * 90.0))
        BK.rows(a, "pattern", w=0.5, h=0.44, nx=2, ny=2, r=0.07, m=BK.at(s * SH_W, -0.62, 1.4, yaw=s * 90.0))
        BK.rows(a, "pattern", w=0.56, h=0.44, nx=2, ny=2, r=0.07, m=BK.at(s * HA_W, 0.86, 1.42, yaw=s * 90.0))
    _spine_spikes(a, V, [(-1.15, 3.02, 0.16), (-0.85, 2.62, 0.16), (-0.45, 2.02, 0.2), (0.15, 1.96, 0.2),
                         (0.75, 1.86, 0.18)])
    if V.get("body_gems"):  # кристаллы на плечах и бёдрах (теневой)
        for s in (1, -1):
            for y, z in ((-0.62, 1.45), (0.86, 1.45)):
                w = SH_W if y < 0 else HA_W
                a.prism("gem", BK.regular_oct(0.0, 0.0, 0.12), 0.0, 0.06, axis="y", bevel=0,
                        matrix=BK.at(s * (w + 0.0), y, z, yaw=s * 90.0) @ BK.at(y=-0.04))


# ── Голова: череп, морда-коробка, ноздри, клыки, рога, гребни-уши, самоцвет на лбу ──────────────────────────────


def head(a, p, V):
    a.box("main", -0.56, 0.56, -2.05, -1.15, 2.72, 3.78)  # череп
    BK.oct_y(a, "main", -0.64, 0.64, 2.78, 3.4, 0.16, -1.92, -1.3)  # скулы
    a.box("main", -0.43, 0.43, -2.6, -1.95, 2.74, 3.1)  # морда
    a.box("main", -0.36, 0.36, -2.66, -2.4, 2.76, 3.04)  # кончик морды ступенью
    a.box(V.get("mouth_line", "mainD"), -0.44, 0.44, -2.62, -1.95, 2.72, 2.76, bevel=0)  # линия пасти
    for s in (1, -1):
        a.box("dark", *BK.sx(s, 0.1, 0.22), -2.675, -2.6, 2.88, 2.97, bevel=0)  # ноздри
        x = s * 0.27  # клык: вниз от края морды
        a.frustum(V.get("tooth", "tooth"), (x, x, -2.57, -2.57), (x - 0.05, x + 0.05, -2.62, -2.52), 2.58, 2.74,
                  bevel=0)
    # рога: два больших назад-вверх ступенями и два малых спереди
    for s in (1, -1):
        pts = [Vector((s * 0.36, -1.55, 3.66)), Vector((s * 0.46, -1.25, 4.02)), Vector((s * 0.5, -0.86, 4.2))]
        for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
            BK.bar(a, V["horn"], p0, p1, 0.34 - i * 0.09)
        tip, d = pts[-1], (pts[-1] - pts[-2]).normalized()
        BK.bar(a, V["horn"], tip, tip + d * 0.26, 0.13)
        BK.bar(a, V["horn"], Vector((s * 0.4, -1.85, 3.7)), Vector((s * 0.46, -1.78, 4.0)), 0.15)
        # гребень-ухо: три спицы веером назад от скулы с перепонкой
        for k, (dz, ln) in enumerate(((0.3, 0.5), (0.05, 0.6), (-0.2, 0.42))):
            q0 = Vector((s * 0.6, -1.55, 3.2 + dz * 0.3))
            q1 = q0 + Vector((s * 0.34, 0.28, dz)).normalized() * ln
            BK.bar(a, V["frill"], q0, q1, 0.1)
        BK.slab(a, V["frill"] + "D", [(-1.55, 3.32), (-1.25, 3.55), (-1.2, 3.1), (-1.38, 2.98)], s * 0.62, s * 0.7)
    if V.get("brow_gem"):  # самоцвет-ромб на лбу в золотой оправе
        BK.gem(a, 0.12, "diamond", "metalS", "rim", "gem", "gemL", m=BK.at(0.0, -2.07, 3.62))


def jaw(a, p, V):
    """Нижняя челюсть: светлая, язык и тёмная пасть (видны, когда пасть открыта)."""
    a.box("light", -0.38, 0.38, -2.56, -1.95, 2.55, 2.74)
    a.box(V.get("mouth", "mouth"), -0.34, 0.34, -2.5, -1.98, 2.73, 2.76, bevel=0)
    a.box("tongue", -0.18, 0.18, -2.4, -2.05, 2.75, 2.79, bevel=0)
    for s in (1, -1):  # нижние клычки
        x = s * 0.2
        a.frustum(V.get("tooth", "tooth"), (x - 0.04, x + 0.04, -2.52, -2.44), (x, x, -2.48, -2.48), 2.74, 2.86,
                  bevel=0)


# ── Крыло: кости и перепонка ступенями (D39), коготь на сгибе ───────────────────────────────────────────────────

ARM = [(0.0, 0.0), (0.18, 0.95), (0.42, 1.75)]  # (y назад, z вверх) — плечо и предплечье до сгиба
TOP_TIP = (1.95, 1.62)  # конец верхней кости
FINGERS = [(1.7, 0.75), (1.05, 0.28)]  # концы нижних костей (от сгиба)


def _stair(p0, p1, steps):
    """Ступенчатый край перепонки от p0 к p1 (D39: резкие ступени, как пиксельный край референса)."""
    (y0, z0), (y1, z1) = p0, p1
    out = [p0]
    for i in range(steps):
        yb = y0 + (y1 - y0) * (i + 1) / steps
        za, zb = z0 + (z1 - z0) * i / steps, z0 + (z1 - z0) * (i + 1) / steps
        out += [(yb, za), (yb, zb)]
    return out


def wing(a, p, V, s):
    knee = ARM[-1]
    edge = [ARM[0], ARM[1], knee, TOP_TIP]
    # задний край — ступенями от конца верхней кости вниз через концы нижних костей к корню
    edge += _stair(TOP_TIP, FINGERS[0], 4)[1:] + _stair(FINGERS[0], FINGERS[1], 3)[1:] + \
        _stair(FINGERS[1], (0.2, 0.05), 3)[1:]
    BK.slab(a, V["membrane"], edge, -0.035, 0.035)
    for y, z in ((1.2, 1.2), (0.9, 0.7), (1.5, 1.1)):  # пятна на перепонке
        BK.slab(a, V["membraneD"], [(y - 0.1, z - 0.1), (y + 0.1, z - 0.1), (y + 0.1, z + 0.1), (y - 0.1, z + 0.1)],
                -0.045, 0.045)
    bones = [(ARM[0], ARM[1], 0.2), (ARM[1], knee, 0.17), (knee, TOP_TIP, 0.14), (knee, FINGERS[0], 0.11),
             (knee, FINGERS[1], 0.1)]
    for (y0, z0), (y1, z1), w in bones:
        BK.bar(a, "main", Vector((0.0, y0, z0)), Vector((0.0, y1, z1)), w)
    a.frustum(V["spike"], (-0.06, 0.06, knee[0] - 0.08, knee[0] + 0.08), (0.0, 0.0, knee[0] - 0.12, knee[0] - 0.12),
              knee[1] + 0.05, knee[1] + 0.36, bevel=0)  # коготь на сгибе


def wing_matrix(g, mb, p, s):
    out, up = p["wing"]
    x, y, z = WING_ROOT
    return (g @ mb @ Matrix.Translation((s * x, y, z)) @ Matrix.Rotation(math.radians(-s * out), 4, "Z")
            @ Matrix.Rotation(math.radians(s * (8.0 + up * 0.3)), 4, "Y") @ Matrix.Rotation(math.radians(-up), 4, "X")
            @ Matrix.Scale(WING_S, 4))


# ── Хвост: звенья дугой вверх, шипы гребня, наконечник (функция модуля) ─────────────────────────────────────────

TAIL = [Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.55, -0.2)), Vector((0.0, 1.08, -0.08)), Vector((0.0, 1.4, 0.34)),
        Vector((0.0, 1.48, 0.82))]


def tail(a, p, V):
    for i, (p0, p1) in enumerate(zip(TAIL, TAIL[1:])):
        BK.bar(a, "main", p0, p1, 0.66 - i * 0.09, 0.6 - i * 0.08)
        mid = p0.lerp(p1, 0.5)
        h = 0.18 - i * 0.025
        a.frustum(V["spike"], (-0.06, 0.06, mid.y - 0.1, mid.y + 0.1), (-0.015, 0.015, mid.y + 0.04, mid.y + 0.07),
                  mid.z + (0.2 - i * 0.03), mid.z + (0.2 - i * 0.03) + h, bevel=0)
    V["tail_tip"](a, TAIL[-1])


# ── Ноги: толстые, блоками; лапа набора с когтями ───────────────────────────────────────────────────────────────


def upper(a, length, front):
    L.limb(a, "main", length, 0.54, 0.44, tiers=3, front=0.08 if front else 0.0, back=0.0 if front else 0.14,
           sx=0.9)


def lower(a, length, front):
    L.limb(a, "main", length, 0.42, 0.4, tiers=2, cap=0.7, tail=0.0, sx=0.95)


def foot(a, front, name, V):
    BK.paw_cat(a, toes=4, claws=True, toe="mainL", groove="mainD", pad="mainD", claw=V["claw"], m=BK.at(k=PAW_K))


def install(M, V):
    """Подключить каркас к модулю M: позы, ноги, части и build с вариантом V."""
    for name in ("K", "DROP", "BODY_C", "NECK", "HEAD_P", "HEAD_S", "EYE_CAM", "POV_PITCH", "POV_LENS", "FACE", "LEGS", "YAW",
                 "SOLES", "TOE", "POSES", "TAIL_ROOT", "JAW_HINGE"):
        if not hasattr(M, name):
            setattr(M, name, globals()[name])
    M.body = lambda a, p: body(a, p, V)
    M.head = lambda a, p: head(a, p, V)
    M.upper, M.lower = upper, lower
    M.foot = lambda a, front, name: foot(a, front, name, V)

    def extra(add, g, mb, mh, p):
        add("Jaw", g @ mh @ C.tilt(JAW_HINGE, "X", p["jaw"]), lambda a: jaw(a, p, V))
        add("Tail", g @ mb @ Matrix.Translation(TAIL_ROOT) @ BK.at(pitch=p["tail"]), lambda a: tail(a, p, V))
        for side, s in (("L", 1), ("R", -1)):
            add("Wing" + side, wing_matrix(g, mb, p, s), lambda a, s=s: wing(a, p, V, s))

    M.extra = extra
    M.FACE_AT = KB.face_at(M, (0.0, -2.7, 3.1))
    M.build = lambda pose="idle": KB.build(M, pose)
    M.PROD_SPEC = KB.prod_spec({
        "Jaw": ("Head", "jaw", ("local", lambda m: m.JAW_HINGE), None),
        "Tail": ("Body", "tail", ("local", lambda m: m.TAIL_ROOT), None),
        "WingL": ("Body", "wing", ("bbox", 0.5, 0.5, 0.0), None),
        "WingR": ("Body", "wing", ("bbox", 0.5, 0.5, 0.0), None),
    })
