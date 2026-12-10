"""Шесть существ D99 по разворотам владельца (2026-12-10): формы с листа, детали, цвет разворота, поверхность D39.

Что делает: строит каждое существо из прямоугольных блоков со скосом (как на листах-разворотах владельца
`assets/concepts/monsters/pilot/ref_d99/turn_*.jpg`): крупная голова, компактное тело грудь–талия–круп,
короткие толстые лапы с суставами, крылья по типу. Формы, лапы и головы приняты владельцем (шаг 2) — не менять.
Шаг 3 (2026-12-10): детали с листа (рога, камни-вставки, кристаллы, пластины, мох, пламя, манжеты…) — каждая
деталь в таблице `turnaround_details.py`; цвет — с разворота; поверхность D39: кольца + блоки оттенков на крупных
цветах, только блоки — на рогах, перепонках, мхе; светятся глаза, пасть, кристаллы, пламя.
Каждая деталь меша подписана ключом цвета (body, crystal, moss…); палитра существа — PALETTES.
Части для игры (полный перенос, владелец 2026-12-10): каждая деталь подписана ещё и частью скелета (атрибут граней
«part»: Body, Neck, Head, Jaw, ноги UpperF/LowerF/PawF и ThighB/ShinB/FootB, у голема ThighL/ShinL/FootL и руки
ArmUpper/ArmLower/Fist, Tail/Tail2, крылья Wing) — T.seg(имя, родитель, точка вращения, роль, предел) в построении;
имена и роли — по docs/MONSTER_PIPELINE.md §4 (их читают clips_rig.py и creature_rigs_to_luau.py). Второй цвет —
не обручами (владелец: читаются как хомуты «робота»), а нарисованными полосами и зонами при запекании (PAINT).
Рендерит 4 вида, как на развороте: спереди, сбоку, сзади, 3/4. Режим grey — серая болванка (Workbench).
Единица — 1 блок (0,5 м на листе владельца). Морда смотрит в −y, z вверх, левый бок существа — +x.

Зависит от: Blender 5.x (bpy, bmesh), anatomy_blockout.py (сцена Workbench, камера), ../art_style.py (материалы D39).
Запуск: blender --background --factory-startup --python turnaround_blockout.py -- <out> [имя|all] [color|grey]
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import anatomy_blockout as AB  # noqa: E402
import art_style as S  # noqa: E402

# Кольца D39 в масштабе разворота (существо ~13 блоков ростом, у боссов шаг 0.6 на ~7 стадов): крупнее и бледнее
RING_T = {"step": 1.0, "size": 0.72, "rad": 0.17, "width": 0.06, "dark": 0.2, "core": 0.55, "bump": 0.5}
BLOCK_CELL, BLOCK_CONTRAST = 1.0, 0.16

# Палитры: ключ → (цвет, поверхность, свечение). Поверхность: ring — кольца D39 + блоки, block — только блоки,
# flat — ровный цвет. Цвета — пипеткой с разворота владельца.
PALETTES = {
    "dragon_shadow": {
        "body": ("3A3150", "ring", 0), "bodyD": ("2A2340", "block", 0), "bodyL": ("6A5A86", "block", 0),
        "belly": ("5E4F78", "block", 0), "bone": ("2E2642", "block", 0), "memb": ("8040BC", "flat", 0.15),
        "membL": ("B27AEA", "flat", 0.5), "socket": ("16101F", "flat", 0), "eyeC": ("FFC6FA", "flat", 1.8),
        "crystal": ("B872EA", "block", 0.9), "crystalL": ("D4A8FF", "block", 0.6), "eye": ("F43CE4", "flat", 2.0),
        "mouth": ("D24EF2", "flat", 4), "tooth": ("F4D2FF", "flat", 1.0), "dark": ("140F1C", "flat", 0),
        "claw": ("C8A2F2", "block", 0.3), "frame": ("6E5C8C", "block", 0), "gem": ("B872EA", "flat", 1.4),
        "band": ("9A5CE6", "block", 0),
    },
    "dragon_fire": {
        "body": ("C8381E", "ring", 0), "bodyD": ("9C2614", "block", 0), "bodyL": ("E0582E", "block", 0),
        "belly": ("ECB24A", "block", 0), "bone": ("B42E1A", "block", 0), "memb": ("EE8E2C", "flat", 0.1),
        "membL": ("F8C64E", "flat", 0.15), "socket": ("5A140C", "flat", 0), "white": ("FFFFFF", "flat", 0.15),
        "iris": ("F2A01C", "flat", 0.2), "shine": ("FFFFFF", "flat", 1.0), "pupil": ("1A0A06", "flat", 0),
        "horn": ("F2C458", "block", 0), "spine": ("F2C458", "block", 0), "eye": ("FFF4C8", "flat", 0.6),
        "pupil": ("1E1010", "flat", 0), "tooth": ("FFF2D6", "flat", 0), "dark": ("3A100A", "flat", 0),
        "claw": ("F6D686", "block", 0), "frame": ("ECB24A", "block", 0), "gem": ("F29028", "block", 0.2),
        "flame": ("FF7A14", "flat", 2.4), "flameC": ("FFE066", "flat", 2.4), "band": ("F2BE3E", "block", 0),
    },
    "griffin": {
        "body": ("E8B238", "ring", 0), "bodyD": ("C08A22", "block", 0), "cream": ("F2E2C0", "ring", 0),
        "feather": ("EDBA42", "block", 0), "blue": ("3A9AE2", "block", 0), "blueL": ("7CCDF6", "block", 0.4),
        "beak": ("F2C23E", "block", 0), "beakD": ("D09A28", "block", 0), "eye": ("3E9AC8", "flat", 0.2),
        "pupil": ("16202A", "flat", 0), "gem": ("36D2C8", "flat", 1.5), "frame": ("F6D070", "block", 0),
        "white": ("FFFFFF", "flat", 0.1), "shine": ("FFFFFF", "flat", 1.0), "socket": ("B07E1A", "flat", 0),
        "claw": ("4A3A22", "flat", 0), "band": ("2E8AD8", "block", 0),
    },
    "turtle": {
        "skin": ("3EC4B0", "ring", 0), "skinL": ("DCD4A6", "block", 0), "skinD": ("2A9C8C", "block", 0),
        "shell": ("9A5CC8", "ring", 0), "shellB": ("3EB8B0", "block", 0), "rim": ("E2B450", "ring", 0),
        "plast": ("8C5E3A", "block", 0), "frame": ("E09A3C", "block", 0), "gem": ("58D2F2", "flat", 1.0),
        "crystal": ("B68AF2", "block", 0.7), "toe": ("E8B848", "block", 0), "dark": ("16202C", "flat", 0),
        "white": ("FFFFFF", "flat", 1.0), "band": ("9A5CC8", "block", 0),
    },
    "golem": {
        "stone": ("C8C0A0", "ring", 0), "stoneD": ("9A9278", "block", 0), "stoneL": ("DCD6BC", "block", 0),
        "moss": ("6CBE3C", "block", 0), "mossL": ("98DA58", "block", 0), "wood": ("8A5A30", "ring", 0),
        "woodD": ("5E3A1C", "block", 0), "leaf": ("5CB830", "block", 0), "leafL": ("8ED450", "block", 0),
        "eye": ("2CCB62", "flat", 1.2), "dark": ("20241A", "flat", 0), "eyeC": ("8CF5AE", "flat", 1.0),
        "socket": ("2C3124", "flat", 0), "flower": ("F49AC8", "flat", 0.3),
        "flowerC": ("FFE060", "flat", 0.5), "band": ("5EB436", "block", 0),
    },
    "wolf": {
        "fur": ("EAF2FA", "ring", 0), "furD": ("B8D4EC", "block", 0), "ice": ("62C2F0", "block", 0.4),
        "iceL": ("A2E0FA", "block", 0.3), "iceD": ("3A94D6", "block", 0.4), "earIn": ("6CC0EC", "block", 0),
        "eye": ("38A8EE", "flat", 0.6), "dark": ("2A3040", "flat", 0), "tooth": ("FFFFFF", "flat", 0),
        "white": ("FFFFFF", "flat", 0.1), "pupil": ("14223A", "flat", 0), "shine": ("FFFFFF", "flat", 1.0),
        "socket": ("2E5A8E", "flat", 0), "mouth": ("243250", "flat", 0),
        "claw": ("9ADCF8", "block", 0.3), "frame": ("B8D4EC", "block", 0), "gem": ("86D4F4", "flat", 1.2),
        "band": ("3A94D6", "block", 0),
    },
}
DARK_KEYS = {"dark", "eye", "pupil", "claw", "mouth"}  # серый режим: тёмно-серым
MEMB_KEYS = {"memb"}


def V(x, y, z):
    return Vector((x, y, z))


def sweep(p, R, s, deg, kx=1.15, rec=0.0):
    """Отвести точку крыла назад поворотом вокруг вертикали через корень R (размах сохраняем kx) и откинуть крыло
    назад на rec градусов вокруг его горизонтальной оси: верх уходит к хвосту — дальнее крыло в 3/4 не ребром."""
    d = p - R
    d = Vector((d.x * kx, d.y, d.z))
    a = math.radians(deg) * s
    d = Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), d.z))
    if rec:
        k = Vector((s * math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0.0))
        d = Matrix.Rotation(-s * math.radians(rec), 3, k) @ d
    return R + d


def basis(n, up=None):
    """Оси (u, v, n) плоскости с нормалью n; v — ближе к up (по умолчанию z)."""
    n = Vector(n).normalized()
    up = Vector(up) if up is not None else V(0, 0, 1)
    if abs(up.normalized().dot(n)) > 0.95:
        up = V(0, 1, 0) if abs(n.y) < 0.9 else V(1, 0, 0)
    u = up.cross(n).normalized()
    v = n.cross(u)
    return u, v, n


class T:
    """Набор блоков в один меш; у каждой детали — ключ цвета."""

    def __init__(self):
        self.bm = bmesh.new()
        self.keys = []
        self.player = self.bm.faces.layers.int.new("part")  # часть скелета каждой грани
        self.part = "Body"
        self.parts = ["Body"]  # индекс в списке — значение атрибута «part»
        self.rig = {"Body": {"parent": "Root", "pivot": None, "role": "body", "limit": "spine"}}
        self.eyes = []  # (центр глаза, часть) — точка EyeCam

    def seg(self, name, parent=None, pivot=None, role="sway", limit=None):
        """Следующие детали — часть name (Motor6D): при первом вызове — родитель, точка вращения (оси Blender), роль
        CreatureAnim и предел D78; повторный вызов только переключает часть."""
        if name not in self.rig:
            assert parent is not None and pivot is not None, name
            self.parts.append(name)
            self.rig[name] = {"parent": parent, "pivot": tuple(Vector(pivot)), "role": role, "limit": limit}
        self.part = name

    def body_at(self, pivot):
        self.rig["Body"]["pivot"] = tuple(Vector(pivot))

    def _idx(self, key):
        if key not in self.keys:
            self.keys.append(key)
        return self.keys.index(key)

    def _merge(self, tmp, key):
        """Перенести детали в общий меш; помеченные грани (f.tag: фаски, светлые грани кристаллов) — ключ «key~E»."""
        m = {}
        for v in tmp.verts:
            m[v] = self.bm.verts.new(v.co)
        for f in tmp.faces:
            try:
                nf = self.bm.faces.new([m[v] for v in f.verts])
                nf.material_index = self._idx(key + "~E" if f.tag else key)
                nf[self.player] = self.parts.index(self.part)
            except ValueError:
                pass
        tmp.free()

    def _cube(self, size, bev):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        for v in tmp.verts:
            v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        if bev > 0:
            res = bmesh.ops.bevel(tmp, geom=list(tmp.edges), offset=bev, offset_type="OFFSET", segments=1,
                                  profile=0.5, affect="EDGES")
            for f in res["faces"]:
                f.tag = True  # фаска — светлая кромка (как «Bevel» на листе)
        return tmp

    def box(self, c, s, rx=0.0, ry=0.0, rz=0.0, mat="body", bev=None):
        """Блок со скосом: центр, размеры (x, y, z), повороты в градусах вокруг центра."""
        bev = min(s) * 0.14 if bev is None else bev
        tmp = self._cube(s, min(bev, 0.3))
        rot = Euler((math.radians(rx), math.radians(ry), math.radians(rz))).to_matrix()
        for v in tmp.verts:
            v.co = rot @ v.co + Vector(c)
        self._merge(tmp, mat)

    def obox(self, c, n, w, h, t, mat="body", up=None, bev=None):
        """Блок по нормали n: толщина t вдоль n, ширина w и высота h в плоскости (h — вдоль up)."""
        u, v, n = basis(n, up)
        bev = min(w, h, t) * 0.14 if bev is None else bev
        tmp = self._cube((w, h, t), min(bev, 0.3))
        M = Matrix((u, v, n)).transposed()
        for vt in tmp.verts:
            vt.co = M @ vt.co + Vector(c)
        self._merge(tmp, mat)

    def bar(self, p0, p1, w, d=None, mat="body", ext=0.25, bev=None, uref=None):
        """Блок вдоль отрезка p0→p1 (кость): сечение w (поперёк, ближе к x или к uref) × d."""
        p0, p1 = Vector(p0), Vector(p1)
        d = w if d is None else d
        ax = (p1 - p0).normalized()
        ref = Vector(uref).normalized() if uref is not None else (V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0))
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        L = (p1 - p0).length + min(w, d) * ext * 2
        bev = min(w, d) * 0.14 if bev is None else bev
        tmp = self._cube((w, d, L), min(bev, 0.3))
        M = Matrix((u, v, ax)).transposed()
        c = (p0 + p1) / 2
        for vt in tmp.verts:
            vt.co = M @ vt.co + c
        self._merge(tmp, mat)

    def spike(self, base, tip, w, d=None, mat="body", uref=None):
        """Четырёхгранный шип / рог / коготь."""
        base, tip = Vector(base), Vector(tip)
        d = w if d is None else d
        ax = (tip - base).normalized()
        ref = Vector(uref) if uref is not None else (V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0))
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        tmp = bmesh.new()
        q = [tmp.verts.new(base + u * (w / 2) * a + v * (d / 2) * b) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        t = tmp.verts.new(tip)
        tmp.faces.new(q[::-1])
        for i in range(4):
            tmp.faces.new([q[i], q[(i + 1) % 4], t])
        self._merge(tmp, mat)

    def loft(self, path, mat="body", ridge=0.5, mid=0.2):
        """Клин по сечениям (клюв, челюсть): path — [(центр, касательная, ширина по x, высота)], сечение —
        пятиугольник с коньком сверху (ridge — подъём конька над плечами в долях высоты); концы закрыты."""
        tmp = bmesh.new()
        rings = []
        for c, t, w, h in path:
            c, t = Vector(c), Vector(t).normalized()
            u = V(1, 0, 0)
            v = t.cross(u).normalized()
            pts = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h * mid), (0, h / 2 + h * (ridge - 0.5)),
                   (-w / 2, h * mid)]
            rings.append([tmp.verts.new(c + u * a + v * b) for a, b in pts])
        for r0, r1 in zip(rings, rings[1:]):
            for i in range(5):
                j = (i + 1) % 5
                tmp.faces.new([r0[i], r0[j], r1[j], r1[i]])
        tmp.faces.new(rings[0][::-1])
        tmp.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(tmp, faces=list(tmp.faces))
        self._merge(tmp, mat)

    def gem(self, c, axis, h, w, mat="crystal", turn=0.0):
        """Кристалл как на листе: шестигранная призма, острая верхушка, короткое дно; грани через одну светлее."""
        c, ax = Vector(c), Vector(axis).normalized()
        ref = V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0)
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        tmp = bmesh.new()
        top, bot = tmp.verts.new(c + ax * h * 0.62), tmp.verts.new(c - ax * h * 0.38)
        ang = [math.radians(turn + 30) + i * math.pi / 3 for i in range(6)]
        lo = [tmp.verts.new(c - ax * h * 0.2 + (u * math.cos(a) + v * math.sin(a)) * w / 2) for a in ang]
        hi = [tmp.verts.new(c + ax * h * 0.3 + (u * math.cos(a) + v * math.sin(a)) * w / 2) for a in ang]
        for i in range(6):
            j = (i + 1) % 6
            for f in (tmp.faces.new([lo[i], lo[j], hi[j], hi[i]]), tmp.faces.new([hi[i], hi[j], top]),
                      tmp.faces.new([lo[j], lo[i], bot])):
                f.tag = i % 2 == 0
        self._merge(tmp, mat)

    def plate(self, pts, t=0.14, mat="memb"):
        """Плоская пластина по контуру (перепонка крыла)."""
        pts = [Vector(p) for p in pts]
        n = Vector((0, 0, 0))
        for i, a in enumerate(pts):
            b = pts[(i + 1) % len(pts)]
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        n = n.normalized() * (t / 2)
        tmp = bmesh.new()
        top = [tmp.verts.new(p + n) for p in pts]
        bot = [tmp.verts.new(p - n) for p in pts]
        tmp.faces.new(top)
        tmp.faces.new(bot[::-1])
        k = len(pts)
        for i in range(k):
            j = (i + 1) % k
            tmp.faces.new([top[j], top[i], bot[i], bot[j]])
        self._merge(tmp, mat)

    def hexp(self, c, nrm, r, h, mat="body"):
        """Шестиугольный щиток: призма вдоль нормали."""
        c, ax = Vector(c), Vector(nrm).normalized()
        ref = V(1, 0, 0) if abs(ax.x) < 0.9 else V(0, 1, 0)
        u = (ref - ax * ref.dot(ax)).normalized()
        v = ax.cross(u)
        tmp = bmesh.new()
        lo = [tmp.verts.new(c + (u * math.cos(a) + v * math.sin(a)) * r) for a in [i * math.pi / 3 for i in range(6)]]
        hi = [tmp.verts.new(p.co + ax * h) for p in lo]
        tmp.faces.new(hi)
        tmp.faces.new(lo[::-1])
        for i in range(6):
            j = (i + 1) % 6
            tmp.faces.new([lo[i], lo[j], hi[j], hi[i]])
        self._merge(tmp, mat)

    # --- детали шага 3 ---
    def inset(self, c, n, s, frame="frame", gem="gem", up=None, diamond=False):
        """Квадратный камень-вставка: рамка-плитка и самоцвет-пирамида поверх (diamond — ромбом)."""
        c = Vector(c)
        u, v, n = basis(n, up)
        if diamond:
            u, v = (u + v).normalized(), (v - u).normalized()
        self.obox(c + n * 0.09, n, s, s, 0.18, mat=frame, up=v)
        self.obox(c + n * 0.2, n, s * 0.72, s * 0.72, 0.1, mat=gem, up=v)
        self.spike(c + n * 0.25, c + n * (0.25 + 0.36 * s), s * 0.62, s * 0.62, mat=gem, uref=u)

    def front_plate(self, c, size, rx, mat="belly"):
        """Светлая пластина на передней грани блока (центр c, размеры size, наклон rx): горло, грудь."""
        a = math.radians(rx)
        n = V(0, -math.cos(a), -math.sin(a))
        self.box(Vector(c) + n * (size[1] / 2 + 0.06), (size[0] * 0.72, 0.3, size[2] * 0.78), rx=rx, mat=mat)

    def bush(self, c, s, mat="leaf", top="leafL"):
        """Пышный куст кроны: нижний блок + верхний поменьше со сдвигом (ступенькой)."""
        c = Vector(c)
        self.box(c, s, mat=mat)
        self.box(c + V(s[0] * 0.08, -s[1] * 0.06, s[2] * 0.55), (s[0] * 0.7, s[1] * 0.68, s[2] * 0.6), mat=top)

    def flower(self, c, n, k=1.0):
        """Цветок: розовые лепестки крестом и жёлтая серединка по нормали n."""
        c = Vector(c)
        n = Vector(n).normalized()
        self.obox(c + n * 0.08, n, 0.6 * k, 0.6 * k, 0.16, mat="flower")
        self.obox(c + n * 0.08, n, 0.85 * k, 0.32 * k, 0.12, mat="flower")
        self.obox(c + n * 0.08, n, 0.32 * k, 0.85 * k, 0.12, mat="flower")
        self.obox(c + n * 0.2, n, 0.26 * k, 0.26 * k, 0.1, mat="flowerC")

    def eye(self, c, n, w, h, white="white", iris="iris", pupil="pupil", shine="shine", socket="socket", look=0.0):
        """Глаз как на листе: тёмная впадина, белок (или свечение), радужка, зрачок, блик; n — куда смотрит."""
        c = Vector(c)
        u, v, n = basis(n)
        if socket:
            self.obox(c, n, w + 0.12, h + 0.12, 0.14, mat=socket)
        self.obox(c + n * 0.06, n, w, h, 0.1, mat=white)
        if iris:
            self.obox(c + n * 0.1 + u * look, n, w * 0.58, h * 0.86, 0.08, mat=iris)
        if pupil:
            self.obox(c + n * 0.14 + u * look, n, w * 0.3, h * 0.62, 0.06, mat=pupil)
        if shine:
            self.obox(c + n * 0.17 + u * (look + w * 0.1) + v * h * 0.2, n, w * 0.16, h * 0.2, 0.04, mat=shine)

    def meye(self, c, n, side, w, h, slant=0.35, kind="slit", sclera="white", iris="iris", pupil="pupil",
             core=None, socket="socket", brow="bodyD", brow_t=0.55, shine="shine"):
        """Глаз монстра как на разворотах: миндаль/трапеция, внутренний угол верха ниже (злой), тёмная обводка,
        крупная радужка сдвинута к носу (оба глаза смотрят вперёд), зрачок — щель (slit) или точка (dot);
        светящийся (kind="glow"): цветной глаз с раскалённой серединой core; бровь-козырёк срезает верх глаза.
        side: +1 / −1 — сторона тела (наружу = +x·side)."""
        c = Vector(c)
        self.eyes.append((c.copy(), self.part))
        u, v, n = basis(n)
        if u.x * side < 0:
            u = -u  # u — наружу от носа
        def top(x):  # x ∈ [−w/2 (у носа), +w/2 (наружу)]
            return h / 2 - slant * h * (w / 2 - x) / w
        def bot(x):
            return -h / 2 + 0.14 * h * (x + w / 2) / w
        def poly(x0, x1, shrink=0.0, lift=0.0):
            pts = []
            for x in (x0, x0 + (x1 - x0) / 3, x0 + 2 * (x1 - x0) / 3, x1):
                pts.append((x, top(x) - shrink))
            for x in (x1, x0):
                pts.append((x, bot(x) + shrink + lift))
            return pts
        def put(pts2, off, t, mat, m=0.0):
            cen = sum((Vector((a, b_)) for a, b_ in pts2), Vector((0, 0))) / len(pts2)
            ps = []
            for a, b_ in pts2:
                d = Vector((a, b_)) - cen
                if d.length > 1e-6:
                    d = d + d.normalized() * m
                q = cen + d
                ps.append(c + u * q.x + v * q.y + n * off)
            self.plate(ps, t=t, mat=mat)
        put(poly(-w / 2, w / 2), 0.02, 0.12, socket, m=0.09)  # тёмная обводка
        put(poly(-w / 2, w / 2), 0.08, 0.1, sclera)
        if kind == "glow":
            if core:
                put(poly(-w * 0.28, w * 0.22, shrink=h * 0.22), 0.13, 0.08, core)
        else:
            ix0, ix1 = -w * 0.42, w * 0.12  # радужка у носа — взгляд вперёд
            put(poly(ix0, ix1, shrink=0.0), 0.12, 0.08, iris)
            px = (ix0 + ix1) / 2
            if kind == "slit":
                pw, ph = w * 0.1, h * 0.62
            else:
                pw, ph = w * 0.2, h * 0.42
            py = (top(px) + bot(px)) / 2 - h * 0.04
            self.obox(c + u * px + v * py + n * 0.17, n, pw, ph, 0.06, mat=pupil, up=v)
            if shine:
                sx = px + w * 0.1
                self.obox(c + u * sx + v * (top(sx) - h * 0.3) + n * 0.2, n, w * 0.08, w * 0.08, 0.04, mat=shine, up=v)
        if brow:
            a = c + u * (-w / 2 - 0.25) + v * (top(-w / 2) + brow_t * 0.25) + n * 0.28
            b_ = c + u * (w / 2 + 0.2) + v * (top(w / 2) + brow_t * 0.35) + n * 0.22
            self.bar(a, b_, brow_t, 0.6, ext=0.0, mat=brow, uref=v)

    def brow(self, c, n, w, h, t, tilt, mat="bodyD"):
        """Бровь-блок над глазом, наклон tilt градусов в плоскости лица (злая «галочка» — внутренний конец ниже)."""
        u, v, n = basis(n)
        a = math.radians(tilt)
        up = v * math.cos(a) + u * math.sin(a)
        self.obox(c, n, w, h, t, mat=mat, up=up)

    def horn(self, base, tip, w, keys, bend=(0, 0, 0), segs=3, d=None):
        """Рог из блоков-сегментов (как на листе): сужается к концу по дуге, кончик — шип; keys — ключ на сегмент."""
        base, tip, bend = Vector(base), Vector(tip), Vector(bend)
        d = w if d is None else d
        pts = []
        for i in range(segs + 1):
            t = i / segs
            pts.append(base.lerp(tip, t) + bend * (4 * t * (1 - t)))
        for i in range(segs):
            k = 1.0 - 0.5 * i / segs
            key = keys[min(i, len(keys) - 1)]
            if i < segs - 1:
                self.bar(pts[i], pts[i + 1], w * k, d * k, ext=0.12, mat=key, uref=(1, 0, 0))
            else:
                self.spike(pts[i] - (pts[i + 1] - pts[i]) * 0.15, pts[i + 1], w * k, d * k, mat=key)

    def drips(self, pts, size, mat="moss"):
        for p in pts:
            self.box(p, size, mat=mat)

    # --- составные части ---
    def claws(self, foot_front, s, n=3, spread=0.6, length=0.7, w=0.4, back=None, mat="claw"):
        f = Vector(foot_front)
        for i in range(n):
            o = (i - (n - 1) / 2) * spread
            b = f + V(s * o, 0, 0)
            self.spike(b, b + V(s * o * 0.15, -length, -0.15), w, w * 0.8, mat=mat)
        if back is not None:
            self.spike(Vector(back), Vector(back) + V(0, length * 0.8, -0.1), w, w * 0.8, mat=mat)

    def chain(self, pts, sizes, mat="body"):
        for i in range(len(pts) - 1):
            self.bar(pts[i], pts[i + 1], sizes[i], sizes[i], mat=mat, ext=0.18)

    def band_loop(self, a, bb, cy, z, w, h, n=32, mat="rim", ch=0.12):
        """Сплошной пояс по эллипсу (a, bb) вокруг (0, cy): сечение w × h со скосом ch; скосы — светлая кромка."""
        prof = [(-w / 2 + ch, -h / 2), (w / 2 - ch, -h / 2), (w / 2, -h / 2 + ch), (w / 2, h / 2 - ch),
                (w / 2 - ch, h / 2), (-w / 2 + ch, h / 2), (-w / 2, h / 2 - ch), (-w / 2, -h / 2 + ch)]
        tmp = bmesh.new()
        rings = []
        for k in range(n):
            t = 2 * math.pi * k / n
            o = V(a * math.cos(t), cy + bb * math.sin(t), z)
            nr = Vector((math.cos(t) / a, math.sin(t) / bb, 0)).normalized()
            rings.append([tmp.verts.new(o + nr * r + V(0, 0, dz)) for r, dz in prof])
        m = len(prof)
        for k in range(n):
            r0, r1 = rings[k], rings[(k + 1) % n]
            for i in range(m):
                f = tmp.faces.new([r0[i], r0[(i + 1) % m], r1[(i + 1) % m], r1[i]])
                f.tag = i % 2 == 1
        self._merge(tmp, mat)

    def bat_wing(self, s, R, E, W, tips, trail, sw=12, rec=36, claw="crystal", spots=False):
        """Крыло летучей мыши: плечо→локоть→запястье, пальцы веером, перепонка с фестонами, коготь."""
        R0 = V(s * R[0], R[1], R[2])
        R, E, W = (sweep(V(s * p[0], p[1], p[2]), R0, s, sw, rec=rec) for p in (R, E, W))
        F = [sweep(V(s * p[0], p[1], p[2]), R0, s, sw, rec=rec) for p in tips]
        Tr = sweep(V(s * trail[0], trail[1], trail[2]), R0, s, sw, rec=rec)
        self.bar(R, E, 0.75, mat="bone")
        self.bar(E, W, 0.6, mat="bone")
        for f in F:
            self.bar(W, f, 0.38, ext=0.1, mat="bone")
        panels = []
        for a, b in zip(F, F[1:]):
            mid = (a + b) / 2
            sc = W.lerp(mid, 0.72)
            panels.append([W, a, sc, b])
        last = F[-1]
        sc = E.lerp((last + Tr) / 2, 0.75)
        panels.append([R, E, W, last, sc, Tr])
        for pts in panels:
            self.plate(pts)
            cen = sum(pts, Vector()) / len(pts)
            nrm = (pts[1] - pts[0]).cross(pts[-1] - pts[0]).normalized()
            if spots:  # светлые пятнышки перепонки, как на листе
                self.plate([cen.lerp(p, 0.42) for p in pts], t=0.2, mat="membL")
                for k, p in enumerate(pts):
                    if k % 2 == 0:
                        self.obox(cen.lerp(p, 0.68), nrm, 0.75, 0.75, 0.2, mat="membL")
            else:  # светлая середина: переход от краёв к центру
                self.plate([cen.lerp(p, 0.6) for p in pts], t=0.22, mat="membL")
        up = sweep(V(s * 0.25, -0.5, 1.0), V(0, 0, 0), s, sw, kx=1.0, rec=rec)
        self.spike(W, W + up, 0.45, mat=claw)  # коготь на сгибе

    def bird_wing(self, s, R, E, W, Tip, down, sw=5, rec=30):
        """Птичье крыло слоями: кость-передний край, синие кроющие, маховые отдельными перьями."""
        R0 = V(s * R[0], R[1], R[2])
        R, E, W, Tip = (sweep(V(s * p[0], p[1], p[2]), R0, s, sw, kx=1.0, rec=rec) for p in (R, E, W, Tip))
        dn = sweep(V(s * down[0], down[1], down[2]), V(0, 0, 0), s, sw, kx=1.0, rec=rec).normalized()
        out = sweep(V(s * 0.85, 0.2, -0.5), V(0, 0, 0), s, sw, kx=1.0, rec=rec).normalized()
        self.bar(R, E, 0.9, 1.0)
        self.bar(E, W, 0.8, 0.9)
        self.bar(W, Tip, 0.6, 0.7)
        nrm = (W - R).cross(dn).normalized()
        if nrm.y < 0:
            nrm = -nrm
        # кроющие: сплошная панель вдоль всего переднего края — синяя полоса, как на развороте
        self.plate([R, E, W, Tip, Tip + out * 1.4, W + dn * 1.9, E + dn * 1.9, R + dn * 1.5], t=0.42, mat="blue")
        # маховые (кисть): длинные широкие перья внахлёст, к кончику длиннее и наружу
        for i in range(6):
            t = (i + 0.5) / 6
            base = W.lerp(Tip, t)
            d = dn.lerp(out, 0.3 + 0.6 * t).normalized()
            L = 3.2 + 1.8 * t
            self.bar(base + nrm * (0.12 + 0.04 * i), base + d * L + nrm * (0.12 + 0.04 * i), 1.0, 0.24, ext=0.05,
                     bev=0.07, uref=Tip - W, mat="feather")
        # второстепенные (предплечье и плечо)
        for i in range(7):
            t = (i + 0.5) / 7
            base = R.lerp(E, 0.5 + t) if t < 0.5 else E.lerp(W, (t - 0.5) * 2)
            self.bar(base + nrm * 0.08, base + dn * (2.5 + 0.6 * t), 1.0, 0.24, ext=0.05, bev=0.07, uref=W - R,
                     mat="feather")


# ---------------------------------------------------------------- существа


def dragon(b, kind):
    fire = kind == "fire"
    horn = "horn" if fire else "crystal"
    b.body_at((0, 0.4, 4.4))
    # тело: грудь глубже и шире → талия уже → круп отдельной массой
    b.box((0, -2.0, 4.3), (5.0, 3.6, 3.9), rx=6)  # грудь
    b.box((0, 0.6, 4.3), (4.0, 2.4, 3.1))  # талия
    b.box((0, 2.9, 4.4), (4.8, 3.2, 3.6))  # круп
    # брюшные пластины поперёк — от горла до хвоста
    for y in (-3.0, -1.7, -0.4, 0.9, 2.2, 3.5):
        b.box((0, y, 2.3 if y < 1.5 else 2.5), (2.9, 1.1, 0.45), mat="belly")
    b.box((0, -3.95, 4.1), (2.6, 0.5, 2.8), mat="belly")  # пластина груди
    # грудь слоями (шевроны), как на развороте
    for z, w in ((5.05, 2.5), (4.25, 2.15), (3.45, 1.75)):
        b.box((0, -4.28, z), (w, 0.3, 0.62), mat="bodyL" if not fire else "belly")
    # шея: из верха-переда груди, S-образно; горло — светлыми пластинами
    if fire:
        necks = [((0, -3.4, 6.0), (2.5, 2.4, 2.4), 45), ((0, -4.3, 7.2), (2.3, 2.2, 2.2), 20),
                 ((0, -4.9, 8.2), (2.2, 2.0, 2.0), 40)]
        hz, hy = 0.3, -0.9
    else:
        necks = [((0, -3.4, 6.2), (2.6, 2.4, 2.4), 25), ((0, -4.0, 7.6), (2.4, 2.2, 2.2), 10)]
        hz, hy = 0.0, 0.0
    b.seg("Neck", "Body", (0, -3.0, 5.5), "head", "neck")
    for c, sz, rx in necks:
        b.box(c, sz, rx=rx)
        b.front_plate(c, sz, rx)
    b.seg("Head", "Neck", (0, -5.1, 8.7) if fire else (0, -4.3, 8.4), "head", "neck")
    # голова: череп, надбровная дуга, длинная морда, нижняя челюсть, скулы; глаз сбоку
    H = lambda x, y, z: (x, y + hy, z + hz)  # noqa: E731
    b.box(H(0, -4.9, 9.4), (4.4, 3.2, 3.0))  # череп
    b.box(H(0, -7.7, 8.7), (3.5, 3.4, 1.7))  # верхняя челюсть — длинная широкая морда
    b.box(H(0, -8.6, 9.6), (2.0, 1.2, 0.5), mat="bodyD")  # спинка носа
    b.seg("Jaw", "Head", H(0, -5.7, 7.6), "jaw")
    if fire:
        b.box(H(0, -7.3, 7.25), (3.3, 3.0, 0.9), rx=-8)  # нижняя челюсть, рот сомкнут
    else:
        b.box(H(0, -7.3, 6.85), (3.3, 3.0, 0.9), rx=14)  # пасть открыта: передний край челюсти вниз
        b.box(H(0, -7.55, 7.45), (3.0, 2.9, 0.9), mat="mouth")  # свечение в пасти
    b.seg("Head")
    b.box(H(0, -5.2, 7.9), (3.8, 2.2, 1.6))  # скулы / шарнир челюсти
    # зубы: верхний ряд из-под морды, нижний — с челюсти (у теневого светятся)
    if fire:
        for s in (-1, 1):
            for y in (-9.0, -8.2, -7.4, -6.6):
                b.spike(H(s * 1.67, y, 7.95), H(s * 1.67, y, 7.4), 0.36, 0.22, mat="tooth")
        for x in (-1.0, -0.33, 0.33, 1.0):
            b.spike(H(x, -9.42, 7.95), H(x, -9.42, 7.5), 0.36, 0.2, mat="tooth")
    else:
        for x in (-1.05, -0.35, 0.35, 1.05):
            b.spike(H(x, -9.15, 7.9), H(x, -9.15, 7.3), 0.42, 0.3, mat="tooth")
        for s in (-1, 1):
            for y in (-8.5, -7.7, -6.9):
                b.spike(H(s * 1.52, y, 7.9), H(s * 1.52, y, 7.38), 0.36, 0.3, mat="tooth")
        b.seg("Jaw")  # нижние зубы — на челюсти
        for s in (-1, 1):
            for y in (-8.1, -7.3):
                z = 6.85 + (y + 7.3) * 0.242 + 0.42
                b.spike(H(s * 1.45, y, z), H(s * 1.45, y, z + 0.5), 0.34, 0.28, mat="tooth")
        for x in (-0.75, 0.0, 0.75):
            b.spike(H(x, -8.6, 6.95), H(x, -8.6, 7.45), 0.36, 0.28, mat="tooth")
        b.seg("Head")
    for s in (-1, 1):
        # глаз в углу черепа над мордой, под бровью-козырьком: злой, смотрит вперёд
        if fire:
            b.meye(H(s * 1.68, -6.52, 9.9), (s * 0.45, -1, 0.1), s, 1.3, 0.82, slant=0.45, kind="slit",
                   iris="iris", brow="bodyD", brow_t=0.6)
        else:
            b.meye(H(s * 1.66, -6.52, 9.9), (s * 0.45, -1, 0.1), s, 1.45, 0.88, slant=0.42, kind="glow",
                   sclera="eye", core="eyeC", brow="bodyD", brow_t=0.6)
        b.spike(H(s * 1.5, -9.0, 7.95), H(s * 1.52, -9.05, 6.95 if not fire else 7.15), 0.55, 0.42,
                mat="tooth")  # клык на углу пасти
        b.box(H(s * 0.7, -8.95, 9.86), (0.55, 0.5, 0.12), mat="dark")  # ноздри сверху
        # рога назад-вверх
        if fire:
            b.horn(H(s * 1.3, -4.2, 10.6), H(s * 2.2, -2.3, 13.5), 1.05, [horn], bend=(s * 0.2, -0.4, 0.5))
            b.horn(H(s * 1.8, -4.0, 10.0), H(s * 2.6, -2.8, 11.6), 0.7, [horn], segs=2)
        else:
            b.horn(H(s * 1.3, -4.4, 10.6), H(s * 1.75, -3.3, 13.8), 1.1, ["bodyD", "crystal", "crystal"],
                   bend=(s * 0.1, -0.35, 0))  # тёмное основание, дальше кристалл
        # гребень-воротник за щеками: веер (у огненного — золотые лопасти, у теневого — кристаллы)
        for k in range(5):
            a = math.radians(62 - k * 26)
            d = Vector((s * math.cos(a) * 0.85, 0.75, math.sin(a))).normalized()
            p = Vector(H(s * 1.95, -4.25, 8.9 + 1.0 * math.sin(a)))
            L = 1.9 - 0.15 * k
            if fire:
                b.spike(p, p + d * L, 0.75, 0.24, mat=horn, uref=(0, 1, 0))
            else:
                b.gem(p + d * L * 0.45, d, L, 0.6, mat="crystal" if k % 2 == 0 else "crystalL")
    if not fire:
        b.horn(H(0, -6.0, 10.5), H(0, -5.5, 12.2), 0.7, ["bodyD", "crystal"], segs=2)  # средний рог
        b.spike(H(0, -8.75, 9.75), H(0, -8.55, 10.75), 0.7, 0.6, mat="crystal")  # рожок на носу
    else:
        b.spike(H(0, -6.2, 10.7), H(0, -5.9, 11.6), 0.55, mat=horn)  # малый рог на лбу
    # хребет: у теневого — кристаллы на светлых пластинах, у огненного — золотые пластинки
    spine = [(-3.0, 7.9), (-2.2, 6.9), (-1.0, 6.5), (0.5, 6.1), (2.0, 6.5), (3.5, 6.5)]
    for y, z in spine:
        b.seg("Neck" if y < -2.5 else "Body")
        if fire:
            b.box((0, y, z - 0.2), (1.0, 0.9, 0.5), mat="spine")
            b.spike((0, y, z - 0.05), (0, y + 0.35, z + 0.55), 0.6, 0.55, mat="spine")
        else:
            b.box((0, y, z - 0.45), (1.2, 1.0, 0.45), mat="bodyL")
            b.gem((0, y + 0.2, z + 0.25), (0, 0.4, 1), 1.6, 0.8, mat="crystal")
    if fire:
        b.seg("Neck")
        for y, z in ((-4.3, 9.1), (-3.8, 8.5)):  # и вдоль шеи до затылка
            b.box((0, y, z), (0.9, 0.8, 0.45), mat="spine")
    # лапы (обручей нет — владелец 2026-12-10: читались как хомуты)
    for s in (-1, 1):
        x, t = s * 2.55, "L" if s > 0 else "R"
        S_, E, W = V(x, -2.6, 4.6), V(x, -1.9, 2.3), V(x, -3.0, 0.9)  # плечо → локоть назад → запястье вперёд
        b.seg("UpperF" + t, "Body", S_, "leg", "hip")
        b.bar(S_, E, 1.9, 2.2)
        # квадратный камень-вставка на плече
        b.inset((s * 3.5, -2.3, 3.75), (s, 0, 0), 1.3, frame="frame" if fire else "bodyL", gem="gem")
        b.seg("LowerF" + t, "UpperF" + t, E, "leg", "knee")
        b.bar(E, W, 1.6, 1.7)
        b.seg("PawF" + t, "LowerF" + t, W, "paw", "ankle")
        b.box((x, -3.4, 0.4), (2.0, 2.4, 0.8), mat="bodyD")
        b.claws((x, -4.55, 0.4), s)
        K, A, Tt = V(x, 1.9, 2.1), V(x, 3.5, 1.2), V(x, 3.0, 0.55)  # колено вперёд → пятка назад
        b.seg("ThighB" + t, "Body", (x, 2.6, 4.6), "leg", "hip")
        b.box((x, 2.6, 3.6), (2.1, 3.0, 3.2), rx=-14)  # бедро
        b.inset((s * 3.62, 2.65, 3.7), (s, 0, 0), 1.5, frame="frame" if fire else "bodyL", gem="gem")
        b.seg("ShinB" + t, "ThighB" + t, K, "leg", "knee")
        b.bar(K, A, 1.5, 1.5)
        b.seg("FootB" + t, "ShinB" + t, A, "paw", "ankle")
        b.bar(A, Tt, 1.3, 1.3)
        b.box((x, 2.6, 0.4), (2.0, 2.6, 0.8), mat="bodyD")
        b.claws((x, 1.25, 0.4), s)
    # хвост: из верха крупа, сегменты сужаются; снизу светлые пластины
    if fire:
        tail = [V(0, 4.3, 4.8), V(0, 6.0, 3.8), V(0, 8.0, 2.6), V(0, 10.2, 1.9), V(0, 12.2, 2.0), V(0, 13.7, 2.8),
                V(0, 14.6, 4.0)]
    else:
        tail = [V(0, 4.3, 4.8), V(0, 5.8, 4.0), V(0, 7.4, 3.2), V(0, 8.9, 2.7), V(0, 10.2, 2.8), V(0, 11.2, 3.5),
                V(0, 11.8, 4.6)]
    sizes = [2.4, 2.0, 1.7, 1.4, 1.2, 1.0]
    b.seg("Tail", "Body", tail[0], "tail", "tail")
    b.chain(tail[:4], sizes[:3])
    b.seg("Tail2", "Tail", tail[3], "tail", "tail")
    b.chain(tail[3:], sizes[3:])
    for i in range(len(tail) - 1):
        b.seg("Tail" if i < 3 else "Tail2")
        off = V(0, 0, sizes[i] / 2 - 0.02)
        b.bar(tail[i] - off, tail[i + 1] - off, sizes[i] * 0.72, 0.22, ext=0.0, mat="belly")
    b.seg("Tail2")
    if fire:
        # пламя на кончике: жёлтая сердцевина и оранжевые языки вверх
        # владелец 2026-12-10: пламя крупнее и ярче (×1.6, светится сильнее)
        f0, k = V(0, 14.85, 4.6), 1.6
        b.box(f0, (1.3, 1.3, 0.9), mat="bodyD")
        b.gem(f0 + V(0, 0.15, 1.1 * k), (0, 0.15, 1), 2.6 * k, 2.0 * k, mat="flame")
        b.gem(f0 + V(0, 0.2, 2.0 * k), (0, 0.15, 1), 2.6 * k, 1.2 * k, mat="flameC")
        for ax, h, w in (((0.75, 0.1, 1), 2.4, 1.0), ((-0.75, 0.1, 1), 2.4, 1.0), ((0, 0.8, 1), 2.6, 1.1),
                         ((0, -0.6, 1), 2.0, 0.9), ((0.5, 0.6, 0.6), 1.6, 0.8), ((-0.5, 0.6, 0.6), 1.6, 0.8)):
            d = Vector(ax).normalized()
            b.gem(f0 + d * 1.0 * k + V(0, 0, 0.3), d, h * k, w * k, mat="flame")
    else:
        b.box((0, 11.85, 4.85), (1.3, 1.3, 0.6), mat="bodyD")  # гнездо кристалла
        b.gem((0, 12.15, 6.3), (0, 0.35, 1), 3.5, 1.8, mat="crystal")  # крупный кристалл на кончике
        for s in (-1, 1):
            b.gem((s * 0.75, 11.95, 5.6), (s * 0.7, 0.3, 1), 1.6, 0.7, mat="crystalL")
    for i in range(len(tail) - 2):
        b.seg("Tail" if i < 3 else "Tail2")
        p = tail[i].lerp(tail[i + 1], 0.5)
        h = 0.9 - 0.1 * i
        if fire:
            b.box(p + V(0, 0, sizes[i] / 2 - 0.05), (0.8, 0.8, 0.4), mat="spine")
            b.spike(p + V(0, 0, sizes[i] / 2 + 0.1), p + V(0, 0.3, sizes[i] / 2 + 0.6), 0.5, 0.5, mat="spine")
        else:
            L = 0.8 + h
            b.gem(p + V(0, 0.15, 0.9 - 0.12 * i + L * 0.36), (0, 0.4, 1), L, 0.62, mat="crystal")
    # крылья летучей мыши из лопаток
    for s in (-1, 1):
        b.seg("Wing" + ("L" if s > 0 else "R"), "Body", (s * 2.0, -1.2, 6.4), "wing")
        b.bat_wing(s, (2.0, -1.2, 6.4), (4.6, 0.2, 9.0), (7.6, 0.6, 11.2),
                   [(12.8, 1.4, 8.6), (11.0, 2.0, 5.4), (7.8, 2.2, 4.2)], (2.6, 1.8, 5.8), claw=horn,
                   spots=not fire)
    b.seg("Body")
    if not fire:
        b.inset((0, -4.43, 4.4), (0, -1, 0), 1.15, frame="bodyL", gem="gem", diamond=True)  # самоцвет на груди


def griffin(b):
    b.body_at((0, 0.4, 4.5))
    # тело: грудь-киль орла → талия → львиный круп
    b.box((0, -1.6, 4.5), (4.0, 3.2, 3.6), rx=10)
    b.box((0, 0.6, 4.5), (3.3, 2.2, 2.9))
    b.box((0, 2.6, 4.5), (4.0, 3.0, 3.4))
    # шея вперёд-вверх, светлый воротник перьев
    b.seg("Neck", "Body", (0, -2.4, 5.8), "head", "neck")
    b.box((0, -2.8, 6.7), (2.8, 2.4, 2.6), rx=25, mat="cream")
    b.seg("Body")
    b.box((0, -3.3, 5.4), (3.4, 1.2, 2.8), rx=15, mat="cream")
    # грудная пластина-щит с самоцветом (вместо треугольников)
    b.plate([(-1.35, -4.0, 5.9), (1.35, -4.0, 5.9), (1.35, -4.0, 4.55), (0, -4.0, 3.4), (-1.35, -4.0, 4.55)],
            t=0.36, mat="body")
    b.plate([(-1.0, -4.2, 5.6), (1.0, -4.2, 5.6), (1.0, -4.2, 4.6), (0, -4.2, 3.75), (-1.0, -4.2, 4.6)],
            t=0.12, mat="frame")
    b.inset((0, -4.27, 4.75), (0, -1, 0), 0.95, frame="bodyD", gem="gem", diamond=True)
    # орлиная голова: клюв крючком растёт из головы, круглый глаз сбоку
    b.seg("Head", "Neck", (0, -3.3, 7.5), "head", "neck")
    b.box((0, -3.6, 8.7), (3.4, 3.2, 3.0), mat="cream")
    b.box((0, -4.7, 9.95), (3.6, 1.2, 0.55))  # надбровье — золотой обруч
    b.box((0, -3.45, 10.35), (3.6, 3.0, 0.5))  # золотой шлем сверху
    # клюв по листу: узкий клин с коньком, спереди — «V» острием вниз, сбоку — крюк вниз за подклювье
    b.box((0, -5.05, 9.55), (1.3, 0.5, 0.95), mat="body")  # золотая переносица от обруча к клюву
    b.loft([((0, -4.9, 9.0), (0, -1, 0), 1.75, 1.6), ((0, -5.75, 8.95), (0, -1, -0.1), 1.5, 1.5),
            ((0, -6.5, 8.6), (0, -1, -0.6), 1.2, 1.3), ((0, -6.95, 7.85), (0, -0.25, -1), 0.85, 1.0),
            ((0, -6.85, 7.15), (0, 0.35, -1), 0.45, 0.55), ((0, -6.62, 6.75), (0, 0.6, -1), 0.06, 0.08)],
           mat="beak", ridge=0.75)
    b.seg("Jaw", "Head", (0, -4.8, 8.05), "jaw")
    b.loft([((0, -4.9, 7.95), (0, -1, 0), 1.3, 0.62), ((0, -5.9, 7.8), (0, -1, 0.05), 0.95, 0.5),
            ((0, -6.55, 7.85), (0, -1, 0.2), 0.3, 0.3)], mat="beakD", ridge=0.4)  # подклювье под крюком
    b.seg("Head")
    for s in (-1, 1):
        b.bar((s * 0.62, -5.0, 8.22), (s * 0.42, -6.3, 8.12), 0.08, 0.12, ext=0.0, mat="pupil")  # разрез клюва
    b.inset((0, -5.31, 10.0), (0, -1, 0), 0.72, frame="frame", gem="gem", diamond=True)  # камень на лбу
    for s in (-1, 1):
        b.meye((s * 1.28, -5.24, 9.12), (s * 0.4, -1, 0), s, 1.08, 0.68, slant=0.45, kind="dot", iris="eye",
               brow="bodyD", brow_t=0.45)  # злой глаз под золотой бровью, смотрит вперёд
        # перья-уши: плоские золотые перья назад-вверх
        b.spike((s * 1.35, -3.4, 10.3), (s * 2.6, -1.6, 12.6), 1.0, 0.32, mat="body", uref=(0, 1, 0))
        b.spike((s * 1.5, -2.8, 10.0), (s * 2.9, -1.0, 11.4), 0.8, 0.28, mat="blue", uref=(0, 1, 0))
        b.spike((s * 1.2, -2.3, 10.2), (s * 2.0, -0.8, 11.8), 0.7, 0.26, mat="bodyD", uref=(0, 1, 0))
    # гребень: синие перья назад от темени
    for x1, (y0, z0), (y1, z1), key in ((0.0, (-4.0, 10.55), (-3.3, 12.9), "blue"),
                                        (-0.7, (-3.6, 10.55), (-2.6, 12.3), "blueL"),
                                        (0.7, (-3.6, 10.55), (-2.6, 12.3), "blueL"),
                                        (0.0, (-2.8, 10.5), (-1.4, 11.8), "blue")):
        b.spike((x1 * 0.3, y0, z0), (x1, y1, z1), 0.9, 0.3, mat=key, uref=(0, 1, 0))
    # лапы: передние орлиные, задние львиные
    for s in (-1, 1):
        x, t = s * 1.6, "L" if s > 0 else "R"
        b.seg("UpperF" + t, "Body", (x, -1.8, 3.7), "leg", "hip")
        b.box((x, -1.8, 2.7), (1.7, 1.9, 2.2), rx=8)  # оперённые «штаны» (колено внутри)
        b.box((x, -1.85, 1.7), (2.0, 2.1, 0.8), mat="blue")  # синяя бахрома штанов (с листа)
        for o in (-0.55, 0.0, 0.55):
            b.spike((x + s * o, -2.75, 1.55), (x + s * o, -2.95, 0.95), 0.5, 0.22, mat="blueL")
        Hl, Tt = V(x, -1.6, 1.7), V(x, -2.3, 0.55)  # пятка назад → цевка вперёд-вниз
        b.seg("LowerF" + t, "UpperF" + t, Hl, "leg", "knee")
        b.bar(Hl, Tt, 0.85, 0.85)
        b.seg("PawF" + t, "LowerF" + t, Tt, "paw", "ankle")
        for o in (-0.5, 0.0, 0.5):  # 3 пальца вперёд
            b.bar((x, -2.4, 0.35), (x + s * o, -3.5, 0.3), 0.42, 0.4, ext=0.1)
        b.claws((x, -3.6, 0.3), s, spread=0.5, length=0.5, w=0.32)
        b.bar((x, -2.2, 0.35), (x, -1.5, 0.3), 0.42, 0.4, ext=0.1)  # 1 палец назад
        b.spike((x, -1.4, 0.3), (x, -0.9, 0.15), 0.32, mat="claw")
        # наплечник с самоцветом
        b.seg("Body")
        b.box((s * 2.12, -1.95, 4.65), (0.5, 2.1, 2.0), mat="bodyD")
        b.inset((s * 2.37, -1.95, 4.65), (s, 0, 0), 1.0, frame="frame", gem="gem", diamond=True)
        x = s * 1.75
        K, A, Tt = V(x, 1.9, 2.1), V(x, 3.3, 1.2), V(x, 2.9, 0.5)
        b.seg("ThighB" + t, "Body", (x, 2.6, 4.5), "leg", "hip")
        b.box((x, 2.6, 3.5), (1.8, 2.6, 2.8), rx=-12)  # львиное бедро
        b.inset((s * 2.66, 2.6, 3.6), (s, 0, 0), 1.4, frame="bodyD", gem="gem")  # вставка на бедре
        b.seg("ShinB" + t, "ThighB" + t, K, "leg", "knee")
        b.bar(K, A, 1.3, 1.3)
        b.seg("FootB" + t, "ShinB" + t, A, "paw", "ankle")
        b.bar(A, Tt, 1.2, 1.2)
        b.box((x, 2.55, 0.35), (1.6, 1.9, 0.7))
        b.claws((x, 1.55, 0.35), s, n=4, spread=0.38, length=0.35, w=0.3)
        b.seg("Wing" + t, "Body", (s * 1.5, -0.8, 6.2), "wing")
        b.bird_wing(s, (1.5, -0.8, 6.2), (3.4, 0.2, 9.0), (5.0, 0.5, 11.6), (8.2, 0.9, 14.0), (0.25, 0.0, -1.0))
    # львиный хвост с крупной синей кистью
    tail = [V(0, 4.0, 5.0), V(0, 5.4, 4.3), V(0, 6.9, 4.1), V(0, 7.9, 4.9), V(0, 8.3, 6.3)]
    b.seg("Tail", "Body", tail[0], "tail", "tail")
    b.chain(tail[:3], [0.75, 0.65])
    b.seg("Tail2", "Tail", tail[2], "tail", "tail")
    b.chain(tail[2:], [0.6, 0.55])
    c = V(0, 8.35, 6.9)
    b.box(c, (1.1, 1.1, 1.1), mat="blue")
    for ax, h, w, key in (((0, 0.1, 1), 2.4, 0.95, "blueL"), ((0.6, 0.15, 1), 1.9, 0.8, "blue"),
                          ((-0.6, 0.15, 1), 1.9, 0.8, "blue"), ((0, 0.75, 1), 2.0, 0.8, "blueL"),
                          ((0, -0.55, 1), 1.6, 0.7, "blue"), ((0, 1.0, 0.35), 1.5, 0.7, "blue")):
        d = Vector(ax).normalized()
        b.gem(c + d * 0.9, d, h, w, mat=key)


def wolf(b):
    b.body_at((0, 0.4, 4.6))
    b.box((0, -1.8, 4.5), (3.4, 3.2, 3.4), rx=6, mat="fur")  # грудь
    b.box((0, 0.6, 4.7), (2.7, 2.4, 2.6), mat="fur")  # талия
    b.box((0, 2.8, 4.7), (3.2, 2.8, 3.0), mat="fur")  # круп
    b.box((0, -3.3, 5.7), (2.6, 2.3, 2.4), rx=50, mat="fur")  # шея вперёд-вверх
    # голова: вытянутая морда, тёмный нос, миндалевидные глаза, уши
    b.seg("Head", "Body", (0, -3.7, 6.2), "head", "neck")
    b.box((0, -4.6, 6.7), (3.7, 3.2, 3.0), mat="fur")
    # морда по листу: пасть приоткрыта — верхняя челюсть, тёмная пасть, опущенная нижняя, зубы и клыки
    b.box((0, -6.9, 6.2), (2.1, 2.7, 1.3), mat="fur")  # верхняя челюсть (низ z 5.55)
    b.seg("Jaw", "Head", (0, -5.5, 5.4), "jaw")
    b.box((0, -6.55, 5.25), (1.8, 2.1, 0.75), mat="mouth")  # пасть внутри, утоплена
    b.box((0, -6.6, 4.8), (1.9, 2.4, 0.55), rx=10, mat="fur")  # нижняя челюсть, кончик опущен
    for s in (-1, 1):
        b.spike((s * 0.6, -7.6, 4.88), (s * 0.6, -7.65, 5.36), 0.3, 0.26, mat="tooth")  # клыки снизу
    b.seg("Head")
    for x in (-0.38, 0.0, 0.38):  # резцы сверху
        b.spike((x, -8.0, 5.6), (x, -8.05, 5.28), 0.26, 0.2, mat="tooth")
    for s in (-1, 1):
        b.spike((s * 0.78, -7.85, 5.62), (s * 0.74, -7.95, 4.98), 0.36, 0.3, mat="tooth")  # клыки сверху
        for y in (-7.25, -6.75, -6.25):  # боковые зубы сверху
            b.spike((s * 0.93, y, 5.6), (s * 0.93, y - 0.05, 5.3), 0.2, 0.22, mat="tooth")
    b.box((0, -8.2, 6.72), (0.95, 0.5, 0.5), mat="dark")  # нос на конце морды, сверху
    for s in (-1, 1):
        b.meye((s * 1.15, -6.24, 7.15), (s * 0.35, -1, 0), s, 1.0, 0.55, slant=0.5, kind="dot", iris="eye",
               brow="fur", brow_t=0.5)  # узкий злой глаз под тяжёлой бровью
        b.spike((s * 1.3, -4.0, 8.05), (s * 1.7, -3.8, 10.1), 1.5, 0.7, mat="fur")  # ухо
        b.spike((s * 1.3, -4.4, 8.15), (s * 1.62, -4.2, 9.6), 0.95, 0.12, mat="earIn")  # ухо внутри
        for k, z in enumerate((7.4, 6.4, 5.5)):  # щёчные кристаллы
            b.spike((s * 1.8, -4.2 + 0.3 * k, z - 0.7), (s * (3.0 - 0.2 * k), -3.2 + 0.3 * k, z - 1.3), 0.9, 0.7,
                    mat="iceL")
    # воротник: кольцо кристаллов вокруг шеи + «манишка» на груди углом вниз
    b.seg("Body")
    for k in range(14):
        a = 2 * math.pi * k / 14
        p = V(math.cos(a) * 1.75, -2.7, 5.5 + math.sin(a) * 1.55)
        d = Vector((math.cos(a), 0.55, math.sin(a) * 0.9 - 0.15)).normalized()
        h = 2.3 if math.sin(a) < -0.3 else 1.9
        b.gem(p + d * 0.6, d, h, 0.78, mat=("ice", "iceL", "iceD")[k % 3])
    for (x, z), h in (((-0.8, 4.7), 1.4), ((0.0, 4.4), 1.5), ((0.8, 4.7), 1.4), ((-0.45, 3.75), 1.3),
                      ((0.45, 3.75), 1.3), ((0.0, 3.1), 1.4)):
        b.gem((x, -3.55, z), (0, -0.3, -1), h, 0.75, mat="iceL" if x else "ice")
    # кристаллы за головой: на затылке и холке, назад-вверх (по спине дальше — нет)
    for (x, y, z), h in (((0.7, -3.3, 8.0), 2.0), ((-0.7, -3.3, 8.0), 2.0), ((0, -2.7, 7.6), 2.3),
                         ((1.15, -2.4, 7.2), 1.8), ((-1.15, -2.4, 7.2), 1.8), ((0.5, -1.8, 6.9), 2.0),
                         ((-0.5, -1.8, 6.9), 2.0), ((0, -1.1, 6.5), 1.7), ((1.0, -1.0, 6.3), 1.4),
                         ((-1.0, -1.0, 6.3), 1.4)):
        d = Vector((x * 0.5, 1.0, 0.8)).normalized()
        b.gem(V(x, y, z) + d * 0.5, d, h, 0.8, mat="ice" if abs(x) > 0.6 else "iceL")
    for s in (-1, 1):
        x, t = s * 1.45, "L" if s > 0 else "R"
        S_, E, W = V(x, -2.2, 4.0), V(x, -1.5, 2.2), V(x, -2.2, 0.85)
        b.seg("UpperF" + t, "Body", S_, "leg", "hip")
        b.bar(S_, E, 1.4, 1.6, mat="fur")
        b.gem((x, -0.75, 2.45), (0, 1, -0.2), 1.2, 0.55, mat="iceL")  # кристаллы на локте
        b.gem((x, -0.8, 3.0), (0, 1, 0.3), 1.0, 0.5, mat="ice")
        b.inset((s * 2.17, -1.95, 3.4), (s, 0, 0), 1.0)  # квадратная ледяная вставка на плече
        b.seg("LowerF" + t, "UpperF" + t, E, "leg", "knee")
        b.bar(E, W, 1.15, 1.2, mat="fur")
        b.seg("PawF" + t, "LowerF" + t, W, "paw", "ankle")
        b.box((x, -2.45, 0.35), (1.35, 1.7, 0.7), mat="fur")
        b.claws((x, -3.3, 0.35), s, n=4, spread=0.3, length=0.35, w=0.28)
        K, A, Tt = V(x, 2.1, 2.4), V(x, 3.6, 1.4), V(x, 3.2, 0.5)
        b.seg("ThighB" + t, "Body", (x, 2.8, 4.6), "leg", "hip")
        b.box((x, 2.8, 3.7), (1.55, 2.4, 2.6), rx=-15, mat="fur")
        b.inset((s * 2.27, 2.8, 3.8), (s, 0, 0), 1.2)  # и на бедре
        b.seg("ShinB" + t, "ThighB" + t, K, "leg", "knee")
        b.bar(K, A, 1.15, 1.2, mat="fur")
        b.seg("FootB" + t, "ShinB" + t, A, "paw", "ankle")
        b.bar(A, Tt, 1.05, 1.05, mat="fur")
        b.box((x, 3.0, 0.35), (1.35, 1.7, 0.7), mat="fur")
        b.claws((x, 2.15, 0.35), s, n=4, spread=0.3, length=0.35, w=0.28)
        # голубые пятна-блоки по бокам
        b.seg("Body")
        for y, z, xx in ((-1.0, 5.5, 1.72), (-2.6, 3.9, 1.72), (0.6, 4.4, 1.37), (3.8, 5.6, 1.62), (1.9, 5.7, 1.62)):
            b.obox((s * xx, y, z), (s, 0, 0), 0.85, 0.85, 0.1, mat="furD")
    # пушистый хвост назад, кончик — кристальный султан
    tail = [V(0, 4.0, 5.3), V(0, 5.8, 4.9), V(0, 7.6, 4.7), V(0, 9.0, 5.3)]
    b.seg("Tail", "Body", tail[0], "tail", "tail")
    b.chain(tail[:3], [1.3, 1.6], mat="fur")
    b.seg("Tail2", "Tail", tail[2], "tail", "tail")
    b.chain(tail[2:], [1.3], mat="fur")
    for c, ax, h, w, key in (((0, 10.0, 6.3), (0, 0.7, 1), 3.2, 1.35, "ice"),
                             ((0.7, 9.6, 5.9), (0.55, 0.7, 0.9), 2.3, 0.95, "iceL"),
                             ((-0.7, 9.6, 5.9), (-0.55, 0.7, 0.9), 2.3, 0.95, "iceL"),
                             ((0, 9.9, 5.3), (0, 1, 0.15), 2.3, 0.95, "iceD"),
                             ((0, 9.2, 6.4), (0, 0.3, 1), 2.0, 0.9, "iceL"),
                             ((0, 8.0, 5.7), (0, 0.6, 1), 1.6, 0.75, "ice"),
                             ((0.6, 8.2, 5.3), (0.6, 0.5, 0.6), 1.4, 0.7, "iceD"),
                             ((-0.6, 8.2, 5.3), (-0.6, 0.5, 0.6), 1.4, 0.7, "iceD")):
        b.gem(c, ax, h, w, mat=key)


def dome(b, c, rx, ry, rz, n=8, rings=(0, 26, 52, 76), mat="shellB"):
    """Граненый купол-панцирь: кольца плоских граней + крышка. Возвращает грани, вершины колец и верх."""
    c = Vector(c)
    pts = []
    for ph in rings:
        a = math.radians(ph)
        pts.append([c + V(math.cos(t) * math.cos(a) * rx, math.sin(t) * math.cos(a) * ry, math.sin(a) * rz)
                    for t in [2 * math.pi * (k + 0.5) / n for k in range(n)]])
    tmp = bmesh.new()
    vv = [[tmp.verts.new(p) for p in ring] for ring in pts]
    facets = []
    for r in range(len(vv) - 1):
        for k in range(n):
            q = [vv[r][k], vv[r][(k + 1) % n], vv[r + 1][(k + 1) % n], vv[r + 1][k]]
            tmp.faces.new(q)
            cc = sum((v.co for v in q), Vector()) / 4
            nn = (q[1].co - q[0].co).cross(q[3].co - q[0].co).normalized()
            facets.append((r, cc, nn))
    tmp.faces.new(vv[-1])
    tmp.faces.new(vv[0][::-1])
    b._merge(tmp, mat)
    return facets, pts, c + V(0, 0, math.sin(math.radians(rings[-1])) * rz)


def turtle(b):
    # панцирь: пластрон снизу, граненый купол, толстый сегментный пояс-обод
    b.body_at((0, 0.2, 2.6))
    b.box((0, 0.2, 1.85), (8.6, 10.0, 0.8), mat="plast")  # пластрон
    facets, rings, top = dome(b, (0, 0.2, 3.05), 4.25, 4.95, 3.5)
    # владелец 2026-12-10: обод — сплошной пояс без щелей между кирпичами
    b.band_loop(4.85, 5.55, 0.2, 2.6, 1.15, 1.4, mat="rim")
    b.band_loop(4.85, 5.55, 0.2, 1.98, 1.3, 0.3, mat="plast", ch=0.06)  # нижняя кромка
    # щитки: фиолетовые шестиугольники с бирюзовой каймой (купол), в каждом — самоцвет в оправе
    b.hexp(top, (0, 0, 1), 1.6, 0.28, mat="shell")
    for r, cc, nn in facets:
        rr = (1.48, 1.26, 0.95)[r]
        b.hexp(cc, nn, rr, 0.26, mat="shell")
        b.hexp(cc + nn * 0.26, nn, rr * 0.5, 0.1, mat="frame")
        b.gem(cc + nn * 0.5, nn, 0.75, rr * 0.62, mat="gem")
    # кристаллы: большой сверху, кристаллы-шипы по краю купола (на стыках щитков)
    b.gem(top + V(0, 0, 1.2), (0, 0, 1), 3.0, 1.4, mat="crystal")
    for p in rings[2]:
        d = Vector(((p.x) / 4.25, (p.y - 0.2) / 4.95, 0.9)).normalized()
        b.gem(p + d * 0.55, d, 1.8, 0.8, mat="crystal")
    # шея из-под панциря, крупная голова; глаза только спереди — два (владелец: боковых нет)
    b.seg("Head", "Body", (0, -3.9, 2.4), "head", "neck")
    b.bar((0, -3.8, 2.1), (0, -5.0, 2.8), 2.0, 2.0, mat="skin")
    b.box((0, -6.3, 3.4), (3.2, 3.0, 2.8), mat="skin")
    b.box((0, -7.05, 4.85), (3.1, 1.4, 0.5), mat="skin")  # надбровье
    # морда по листу: без клюва — плоский перед головы; светлая нижняя челюсть, рот-улыбка ступенькой назад-вверх
    b.seg("Jaw", "Head", (0, -5.0, 2.75), "jaw")
    b.box((0, -6.9, 2.33), (3.3, 1.96, 0.66), mat="skinL")  # челюсть спереди
    b.box((0, -5.5, 2.48), (3.3, 1.0, 0.96), mat="skinL")  # челюсть сзади — выше (ступенька улыбки)
    b.box((0, -7.92, 2.66), (1.5, 0.08, 0.08), mat="dark")  # рот спереди: середина
    for s in (-1, 1):
        b.bar((s * 0.75, -7.92, 2.66), (s * 1.6, -7.92, 2.9), 0.08, 0.08, ext=0.04, mat="dark")  # уголки вверх
        b.box((s * 1.68, -6.92, 2.68), (0.06, 1.96, 0.08), mat="dark")  # рот сбоку
        b.box((s * 1.68, -5.95, 2.83), (0.06, 0.08, 0.38), mat="dark")  # ступенька
        b.box((s * 1.68, -5.48, 2.98), (0.06, 1.0, 0.08), mat="dark")
    b.seg("Head")
    for s in (-1, 1):
        b.meye((s * 1.0, -7.82, 4.0), (0, -1, 0), s, 0.62, 0.6, slant=0.05, kind="dot", sclera="dark",
               iris="dark", pupil="dark", socket="skinD", brow="skin", brow_t=0.3, shine="white")  # маленький тёмный глаз с бликом, как на листе
        b.box((s * 0.32, -7.86, 3.3), (0.2, 0.1, 0.14), mat="dark")  # ноздри
    # лапы-тумбы с локтем, задние стопоходящие; на каждой лапе — фиолетовый квадратный кристалл
    for s in (-1, 1):
        x, t = s * 3.5, "L" if s > 0 else "R"
        b.seg("UpperF" + t, "Body", (s * 2.8, -2.6, 2.3), "leg", "hip")
        b.bar((s * 2.8, -2.6, 2.3), (x, -3.0, 1.35), 2.2, 2.2, mat="skin")  # плечо → локоть
        b.seg("LowerF" + t, "UpperF" + t, (s * 3.9, -3.0, 1.35), "leg", "knee")  # локоть у наружного края: нога согнута
        b.bar((x, -3.0, 1.35), (x, -3.2, 0.45), 2.3, 2.3, mat="skin", ext=0.05)  # предплечье (не ниже подошвы)
        b.inset((s * 4.68, -3.05, 1.25), (s, 0, 0), 1.0, frame="skinD", gem="crystal")
        b.inset((x, -4.3, 1.2), (0, -1, 0), 0.95, frame="skinD", gem="crystal")
        b.seg("PawF" + t, "LowerF" + t, (x, -3.2, 0.45), "paw", "ankle")
        b.box((x, -3.45, 0.3), (2.6, 2.8, 0.6), mat="skin")
        b.claws((x, -4.85, 0.3), s, spread=0.7, length=0.45, w=0.45, mat="toe")
        b.seg("ThighB" + t, "Body", (s * 2.8, 3.0, 2.3), "leg", "hip")
        b.bar((s * 2.8, 3.0, 2.3), (x, 3.3, 1.3), 2.3, 2.3, mat="skin")  # бедро → колено
        b.seg("ShinB" + t, "ThighB" + t, (s * 3.9, 3.3, 1.3), "leg", "knee")
        b.bar((x, 3.3, 1.3), (x, 3.4, 0.45), 2.3, 2.3, mat="skin", ext=0.05)
        b.inset((s * 4.68, 3.35, 1.2), (s, 0, 0), 1.0, frame="skinD", gem="crystal")
        b.seg("FootB" + t, "ShinB" + t, (x, 3.4, 0.45), "paw", "ankle")
        b.box((x, 3.2, 0.3), (2.6, 3.2, 0.6), mat="skin")  # стопа целиком на земле
        b.claws((x, 1.55, 0.3), s, spread=0.7, length=0.4, w=0.45, mat="toe")
    # хвостик-лопатка: плоский ромб назад-вниз
    b.seg("Tail", "Body", (0, 5.0, 2.0), "tail", "tail")
    b.bar((0, 5.2, 2.0), (0, 6.5, 1.6), 1.1, 1.0, mat="skin")
    b.plate([(0, 6.35, 1.85), (0.95, 6.95, 1.2), (0, 7.75, 0.4), (-0.95, 6.95, 1.2)], t=0.3, mat="skin")


def golem(b):
    b.body_at((0, 0.2, 4.6))
    for s in (-1, 1):
        x, t = s * 1.8, "L" if s > 0 else "R"
        b.seg("Thigh" + t, "Body", (x, 0.2, 4.1), "leg", "hip")
        b.box((x, 0.2, 3.2), (2.1, 2.3, 1.8), mat="wood")  # бедро — деревянная сердцевина
        b.inset((s * 2.86, 0.2, 3.2), (s, 0, 0), 1.1, frame="stoneL", gem="mossL")  # камень-вставка на бедре
        b.seg("Shin" + t, "Thigh" + t, (x, -0.1, 2.5), "leg", "knee")
        b.box((x, -0.3, 2.3), (2.2, 2.3, 0.8), mat="stone")  # колено вперёд
        b.box((x, 0.0, 1.35), (2.0, 2.2, 1.8), mat="stone")  # голень
        b.box((x, -0.3, 2.82), (2.3, 2.4, 0.26), mat="moss")  # мох на колене
        b.seg("Foot" + t, "Shin" + t, (x, 0.0, 0.75), "paw", "ankle")
        b.box((x, -0.4, 0.4), (2.4, 3.0, 0.8), mat="stone")  # стопа целиком
        for o in (-0.75, 0.0, 0.75):  # пальцы стопы
            b.box((x + o, -1.95, 0.32), (0.62, 0.5, 0.62), mat="stoneD")
    b.seg("Body")
    b.box((0, 0.2, 4.4), (4.8, 3.2, 1.6), mat="stone")  # таз
    b.box((0, -1.42, 4.3), (2.2, 0.3, 1.0), mat="stoneL")  # пластина пояса
    b.box((0, 0.2, 5.5), (3.8, 3.0, 1.2), mat="wood")  # талия — деревянная сердцевина
    b.box((0, 0.0, 7.4), (6.6, 4.4, 3.2), rx=-5, mat="stone")  # грудь бочкой, глубокая
    for s in (-1, 1):
        b.box((s * 1.55, -2.32, 7.6), (2.6, 0.3, 1.9), rx=-5, mat="stoneL")  # плиты груди
    # мох шапками: край груди спереди, вся спина
    b.box((0, -2.0, 8.85), (5.2, 0.5, 0.55), rx=-5, mat="moss")
    b.drips([(-1.9, -2.22, 8.35), (0.6, -2.22, 8.3), (2.3, -2.22, 8.45)], (0.7, 0.3, 0.8))
    for c, sz, key in (((-1.6, 2.35, 8.2), (2.9, 0.4, 1.9), "moss"), ((1.3, 2.35, 8.0), (3.4, 0.4, 2.3), "moss"),
                       ((-0.2, 2.42, 7.0), (3.0, 0.4, 1.6), "moss"), ((0.6, 2.55, 8.5), (2.2, 0.4, 1.0), "mossL"),
                       ((-1.9, 2.55, 8.75), (1.4, 0.4, 0.7), "mossL")):
        b.box(c, sz, rx=-5, mat=key)
    b.drips([(-2.4, 2.4, 6.1), (-0.6, 2.4, 6.0), (1.3, 2.4, 6.15), (2.7, 2.4, 6.2)], (0.7, 0.3, 0.9))
    b.flower((2.3, -2.5, 7.0), (0, -1, 0))
    # голова вперёд, низко между плеч; надбровный камень, глаза, челюсть
    b.seg("Head", "Body", (0, -1.2, 8.0), "head", "neck")
    b.box((0, -1.6, 9.3), (3.8, 3.2, 3.2), mat="stone")
    b.box((0, -3.3, 10.15), (4.0, 0.9, 0.8), mat="stoneD")
    b.seg("Jaw", "Head", (0, -2.3, 8.45), "jaw")
    b.box((0, -2.9, 8.05), (3.2, 1.4, 0.9), mat="stone")
    b.box((0, -3.62, 8.15), (1.6, 0.1, 0.24), mat="dark")  # рот-щель
    for s in (-1, 1):
        b.box((s * 0.38, -3.66, 8.08), (0.26, 0.12, 0.22), mat="stoneL")  # зубы-камушки в щели рта
    b.seg("Head")
    for s in (-1, 1):
        b.meye((s * 0.85, -3.22, 9.42), (0, -1, 0), s, 0.95, 0.62, slant=0.25, kind="glow", sclera="eye",
               core="eyeC", brow=None)  # светится в глубокой глазнице под каменным карнизом
    for s in (-1, 1):  # владелец 2026-12-10: бровь — каменная плита (без чёрных черт), внутренний край ниже
        b.box((s * 0.88, -3.42, 9.8), (1.4, 0.6, 0.34), ry=-s * 14, mat="stoneD")
    # мох шапкой на голове, с подтёками; на макушке деревце и цветы
    b.box((0, -1.6, 11.05), (3.95, 3.35, 0.42), mat="moss")
    b.drips([(-1.2, -3.3, 10.65), (0.5, -3.3, 10.6), (1.97, -1.0, 10.55), (-1.97, -0.4, 10.6)], (0.6, 0.3, 0.7))
    b.bar((0.7, -1.0, 11.2), (0.8, -0.9, 12.2), 0.32, 0.32, mat="wood")
    b.bush((0.8, -0.9, 12.4), (1.1, 1.1, 0.7))
    b.flower((-0.8, -2.3, 11.27), (0, 0, 1), k=0.9)
    b.flower((-0.2, -0.3, 11.27), (0, 0, 1), k=0.8)
    for s in (-1, 1):
        x, t = s * 3.6, "L" if s > 0 else "R"
        b.seg("Body")
        b.box((x, 0.0, 8.6), (2.8, 3.4, 2.4), mat="stone")  # плечо-наплечник
        b.box((x, 0.0, 9.95), (2.9, 3.5, 0.36), mat="moss")  # мох шапкой на плече
        b.drips([(s * 5.02, -0.9, 9.4), (s * 5.02, 0.8, 9.35), (s * 3.2, -1.72, 9.45)], (0.3, 0.7, 0.9))
        b.inset((s * 5.02, 0.0, 8.35), (s, 0, 0), 1.2, frame="stoneL", gem="mossL")  # камень-вставка на плече
        # владелец 2026-12-10: сбоку руки висят прямо (локоть и кулак под плечом)
        S_, E, W = V(s * 4.1, 0.0, 7.8), V(s * 4.5, 0.0, 5.1), V(s * 4.5, -0.2, 3.2)
        b.seg("ArmUpper" + t, "Body", S_, "arm")
        b.bar(S_, E, 2.0, 2.1, mat="wood")  # плечо → локоть назад — дерево
        b.seg("ArmLower" + t, "ArmUpper" + t, E, "arm")
        b.bar(E, W, 2.4, 2.5, mat="stone")  # массивное предплечье — каменный наруч
        b.obox((s * 5.72, 0.1, 4.4), (s, 0, 0), 1.6, 1.4, 0.3, mat="moss")  # мох на наруче
        if s > 0:
            b.flower((s * 5.88, 0.4, 4.9), (s, 0, 0), k=0.8)
        # кулак-валун из сегментов: ладонь, костяшки, четыре пальца, большой палец
        b.seg("Fist" + t, "ArmLower" + t, W, "paw")
        b.box((s * 4.5, -0.4, 2.2), (2.6, 2.6, 2.0), mat="stone")
        b.box((s * 4.5, -1.75, 2.4), (2.2, 0.3, 1.3), mat="stoneD")
        for o in (-0.9, -0.3, 0.3, 0.9):
            b.box((s * 4.5 + o, -1.55, 1.35), (0.54, 0.95, 0.8), mat="stone")
        b.box((s * 3.15, -0.95, 2.35), (0.45, 1.0, 0.9), mat="stone")
        # дерево растёт из плеча: корни по камню, короткий толстый ствол, пышная крона из кустов
        b.seg("Body")
        root = V(s * 3.5, 0.3, 9.75)
        for a in (0, 120, 240):
            r = math.radians(a)
            b.bar(root, root + V(math.cos(r) * 1.1, math.sin(r) * 1.0, -0.35), 0.5, 0.45, mat="woodD")
        top = V(s * 3.7, 0.4, 10.6)
        b.bar(root, top, 1.1, 1.1, mat="wood")
        b.bar(top - V(0, 0, 0.5), top + V(s * 1.1, -0.2, 0.2), 0.5, 0.5, mat="wood")
        b.bush(top + V(0, -0.1, 0.65), (3.4, 3.2, 1.3))
        b.bush(top + V(-s * 0.1, 0.1, 1.75), (2.4, 2.3, 0.9))
        b.bush(top + V(s * 1.7, -0.3, 0.05), (1.6, 1.5, 1.1))  # малый куст на ветке снаружи
        b.bush(top + V(-s * 1.0, 0.9, 1.0), (1.7, 1.6, 1.0))  # куст сзади-внутри


CREATURES = {
    "dragon_fire": lambda b: dragon(b, "fire"),
    "dragon_shadow": lambda b: dragon(b, "shadow"),
    "griffin": griffin,
    "turtle": turtle,
    "golem": golem,
    "wolf": wolf,
}


def lighter(hexc, t):
    r, g, b = (int(hexc[i:i + 2], 16) for i in (0, 2, 4))
    return "".join(f"{int(c + (255 - c) * t):02X}" for c in (r, g, b))


def color_material(name, key, spec):
    hexc, surf, glow = spec
    if key.endswith("~E"):  # светлая кромка-фаска / светлая грань кристалла
        hexc, surf = lighter(hexc, 0.22), "flat"
    if surf == "flat":
        mat = S._flat_material(f"{name}_{key}", hexc)
    else:
        ring = dict(RING_T, blocks=(BLOCK_CELL, BLOCK_CONTRAST))
        if surf == "block":
            ring["no_ring"] = True
        mat = S._ring_material(f"{name}_{key}", hexc, 0.0, ring)
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Emission Strength"].default_value = glow
    return mat


def build(name, mode="color", with_builder=False):
    """Существо одним мешем (ключи цвета — материалы, атрибут граней «part» — часть скелета); with_builder — ещё и
    построитель T (части, точки вращения, глаза) для выгрузки частями."""
    b = T()
    CREATURES[name](b)
    bmesh.ops.recalc_face_normals(b.bm, faces=b.bm.faces)
    me = bpy.data.meshes.new(name)
    b.bm.to_mesh(me)
    b.bm.free()
    if mode == "grey":
        grey, dark, memb = (AB.material("grey", (0.6, 0.6, 0.62)), AB.material("dark", (0.12, 0.12, 0.14)),
                            AB.material("membrane", (0.42, 0.42, 0.45)))
        for k in b.keys:
            k = k.split("~")[0]
            me.materials.append(dark if k in DARK_KEYS else memb if k in MEMB_KEYS else grey)
    else:
        pal = PALETTES[name]
        for k in b.keys:
            me.materials.append(color_material(name, k, pal[k.split("~")[0]]))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if mode == "grey":
        pm = bpy.data.meshes.new("ground")
        pm.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
        pm.materials.append(AB.material("ground", (0.12, 0.125, 0.14)))
        g = bpy.data.objects.new("ground", pm)
        bpy.context.scene.collection.objects.link(g)
    if with_builder:
        return ob, len(me.polygons), sorted(b.keys), b
    return ob, len(me.polygons), sorted(b.keys)


def setup_color():
    """EEVEE: прозрачный фон (лист подложит тёмно-синий), мягкий свет окружения + ключевой свет от камеры."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = True
    for attr, val in (("taa_render_samples", 48), ("use_shadows", True), ("use_raytracing", True)):
        try:
            setattr(sc.eevee, attr, val)
        except AttributeError:
            pass
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.42, 0.45, 0.52, 1)
    bg.inputs["Strength"].default_value = 0.85
    sc.world = w
    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "SUN"))
    key.data.energy, key.data.angle = 2.6, math.radians(8)
    fill = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "SUN"))
    fill.data.energy, fill.data.angle = 0.7, math.radians(20)
    for o in (key, fill):
        sc.collection.objects.link(o)
    return sc, key, fill


def aim_lights(cam, key, fill):
    """Ключевой свет — сверху-слева от камеры, заполняющий — справа (все виды освещены одинаково)."""
    R = cam.matrix_world.to_3x3()
    right, up, back = R.col[0], R.col[1], R.col[2]
    for light, src in ((key, -right * 0.55 + up * 0.85 + back), (fill, right * 0.8 - up * 0.1 + back)):
        light.rotation_euler = (-src.normalized()).to_track_quat("-Z", "Y").to_euler()


# лицо крупно: центр головы и размер кадра
HEADS = {"dragon_shadow": ((0, -6.6, 10.0), 9.0), "dragon_fire": ((0, -7.4, 10.2), 9.0),
         "griffin": ((0, -4.5, 9.6), 8.0), "turtle": ((0, -7.0, 3.5), 6.2), "golem": ((0, -2.0, 9.9), 8.0),
         "wolf": ((0, -5.6, 7.3), 7.6)}


def render(name, out, mode="color"):
    if mode == "grey":
        sc = AB.setup()
        key = fill = None
    else:
        sc, key, fill = setup_color()
    sc.render.resolution_x, sc.render.resolution_y = 1200, 900
    ob, faces, keys = build(name, mode)
    lo, hi = AB.bounds(ob)
    c = (lo + hi) / 2
    ext = hi - lo
    os.makedirs(out, exist_ok=True)
    scale = max(ext.x, ext.y, ext.z * 4 / 3) * 1.08  # один масштаб на все виды, как на развороте
    r90 = math.radians(90)
    views = {
        "front": ((c.x, c.y - 60, c.z), (r90, 0, 0)),
        "side": ((c.x + 60, c.y, c.z), (r90, 0, r90)),
        "back": ((c.x, c.y + 60, c.z), (r90, 0, math.radians(180))),
    }
    shots = [(v, AB.camera(sc, loc, rot=rot, ortho=scale)) for v, (loc, rot) in views.items()]
    d = Vector((0.62, -0.7, 0.42)).normalized()
    shots.append(("q34", AB.camera(sc, c + d * 80, target=c, ortho=scale * 1.06)))
    hc, hs = HEADS[name]
    hc = Vector(hc)
    shots.append(("face_front", AB.camera(sc, hc + V(0, -60, 0), rot=(r90, 0, 0), ortho=hs)))
    shots.append(("face_q34", AB.camera(sc, hc + d * 60, target=hc, ortho=hs)))
    for vname, cam in shots:
        sc.camera = cam
        if key is not None:
            bpy.context.view_layer.update()
            aim_lights(cam, key, fill)
        sc.render.filepath = os.path.join(out, vname + ".png")
        bpy.ops.render.render(write_still=True)
    info = {"faces": faces, "height": round(hi.z, 2), "length": round(ext.y, 2), "width": round(ext.x, 2),
            "keys": keys}
    with open(os.path.join(out, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print("TURN_OK", name, mode, faces, info["height"], info["length"], info["width"])


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = argv[0]
    names = list(CREATURES) if len(argv) < 2 or argv[1] == "all" else argv[1].split(",")
    mode = argv[2] if len(argv) > 2 else "color"
    for n in names:
        render(n, os.path.join(out_dir, n), mode)
