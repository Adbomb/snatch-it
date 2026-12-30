"""Дракон (босс 10, D142): шесть поз владельца, пробы сгибов и крупные планы. В игре нет.

Поза — повороты частей относительно родителя (градусы) и сдвиг таза; руки и ноги ведутся к точке (reach — два звена). Точки и длины — в
точках листа, как у всех частей: (отступ, столбец сбоку, строка), земля — строка 1060.
Счёт поз (lay, reach, world, freeze) — короткая копия из brute2_poses.py: файлы боссов друг от друга не зависят.

Запуск: tools/blend.sh dragon2_poses.py <папка> "<кадры через ;>"
Кадр: <поза>[:<вид>]; вид — front, 34, side, back, right, low или <часть>@<угол>@<ширина окна>[@<подъём>] — сгиб крупно; touch — вместо
кадра счёт: какие части входят друг в друга в этой позе, чего нет в покое. FAST=1 — черновые кадры без красок; CACHE=<папка> — взять готовую
сборку оттуда (tools/dragon2_cache.py).
Зависит от: dragon2_flex.py, dragon2_bare.py (спрятанные грани), d107_boss_kit.py.
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dragon2_bare  # noqa: E402
import dragon2_flex as F  # noqa: E402
from boss_parts2 import KIT, S, V  # noqa: E402
from dragon2_flex import EMIT, GLOW, cycles  # noqa: E402
from dragon2_forms import KP, RIG, SIZE, SKIN  # noqa: E402

PIVOT = {n: V(*p) for n, (_, p) in RIG.items()}
SIDES = (("L", 1), ("R", -1))
AX = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # оси Roblox → оси модели
FAN = SKIN.Fan()


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот в осях модели, градусы: x — носом вниз, y — набок (верхом к левому боку), z — вокруг вертикали (лицом к левому боку)."""
    return Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")


def lay(turns, move=(0, 0, 0)):
    """Места всех частей: turns — {часть: поворот от родителя}, move — сдвиг таза (стады)."""
    j = {}
    for n, (parent, _) in RIG.items():
        r = turns.get(n, Matrix.Identity(4))
        j[n] = j[parent] @ Matrix.Translation(PIVOT[n] - PIVOT[parent]) @ r if parent else Matrix.Translation(PIVOT[n] + Vector(move)) @ r
    return j


def reach(turns, move, up, low, end, goal, pole):
    """Два звена up, low к точке goal: end — конец второго звена в покое, pole — куда смотрит сустав. Пишет повороты в turns."""
    j = lay(turns, move)
    base = j[RIG[up][0]].to_3x3()
    root = j[RIG[up][0]] @ (PIVOT[up] - PIVOT[RIG[up][0]])
    a, b = PIVOT[low] - PIVOT[up], end - PIVOT[low]
    way = base.inverted() @ (goal - root)
    pole = base.inverted() @ Vector(pole)
    d = min(max(way.length, abs(a.length - b.length) + 1e-3), (a.length + b.length) * 0.999)
    if abs(d - way.length) > 0.05:
        print("DRAGON_REACH", up, "не достаёт:", round((way.length - d) / KP))
    way.normalize()
    side = (pole - way * pole.dot(way)).normalized()
    k = (a.length_squared - b.length_squared + d * d) / (2 * d)
    knee = way * k + side * math.sqrt(max(a.length_squared - k * k, 0))
    ru = frame(knee, side - knee.normalized() * side.dot(knee.normalized())) @ frame(a, bend_of(a, b)).inverted()
    rl = frame(way * d - knee, side) @ frame(b, bend_of(b, -a)).inverted()
    turns[up], turns[low] = ru.to_4x4(), (ru.inverted() @ rl).to_4x4()


def bend_of(a, b):
    """Куда в покое смотрит сустав, если глядеть вдоль звена a: в сторону, обратную второму звену."""
    a = a.normalized()
    return -(b - a * b.dot(a))


def frame(d, side):
    """Оси звена: вдоль, в сторону сустава, поперёк — так звено не прокручивается вокруг себя."""
    d = d.normalized()
    side = (side - d * side.dot(d)).normalized()
    return Matrix((d, side, d.cross(side))).transposed()


def world(turns, move, name, r):
    """Поворот части name в мире, а не от родителя: ступня на земле, кисть по направлению."""
    j = lay({k: q for k, q in turns.items() if k != name}, move)
    turns[name] = j[RIG[name][0]].to_3x3().inverted().to_4x4() @ r


class Dragon:
    def __init__(self, col):
        self.art = F.build()
        pieces = dragon2_bare.snapshot(self.art)
        self.obj = self.art.build(col)
        KIT.cull(self.obj, self.art)
        dragon2_bare.regrow(self.obj, self.art, pieces)  # кожа мягкая: спрятанное в покое открывается на сгибах
        F.after(self.obj, self.art)
        for i, key in enumerate(self.art.colors):
            if key in GLOW:
                nt = self.art.materials[i].node_tree
                next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = EMIT.get(key, 0.6)
        me = self.obj.data
        self.rest = [v.co.copy() for v in me.vertices]
        self.of = {}
        for f, part in zip(me.polygons, self.art.face_groups):
            for i in f.vertices:
                self.of.setdefault(part, set()).add(i)
        freeze(me, self.art.materials)

    def skin(self):
        """За какие части держится каждая вершина (dragon_skin.hold): [(часть, доля)…] по номеру вершины."""
        if not getattr(self, "held", None):
            import dragon2_wing

            grip = dragon2_wing.grip()
            me = self.obj.data
            own, info, mates = [q.value for q in me.attributes["piece"].data], self.art.pieces, dragon2_bare.hearts(self.art.pieces)
            lumps = {}
            for i, n in enumerate(own):
                lumps.setdefault(info[n][0], {}).setdefault(n, []).append(i)
            self.held = [None] * len(self.rest)
            self.lumps = {part: [(info[n][1], ids) for n, ids in rows.items()] for part, rows in lumps.items()}
            for part in self.lumps:
                ids = sorted(self.of[part])
                at = {i: n for n, i in enumerate(ids)}
                x = np.array([AX.transposed() @ self.rest[i] for i in ids]) * SIZE
                for i, w in zip(ids, SKIN.hold(part, x, [(info[n][1], [at[i] for i in q], mates[n], info[n][3]) for n, q in lumps[part].items()], grip)):
                    self.held[i] = w
        return self.held

    def put(self, j):
        me, m = self.obj.data, {n: np.array(j[n] @ Matrix.Translation(-PIVOT[n]))[:3] for n in RIG}
        order = {n: i for i, n in enumerate(RIG)}
        if not hasattr(self, "table"):
            held = self.skin()
            self.table = np.zeros((len(held), 4), int), np.zeros((len(held), 4))
            for i, row in enumerate(held):
                for k, (b, a) in enumerate(row):
                    self.table[0][i, k], self.table[1][i, k] = order[b], a
        all_, x = np.array([m[n] for n in RIG]), np.c_[np.array(self.rest), np.ones(len(self.rest))]
        co = sum(np.einsum("nij,nj->ni", all_[self.table[0][:, k]], x) * self.table[1][:, k : k + 1] for k in range(4))
        me.vertices.foreach_set("co", co.ravel())
        me.update()

    def touch(self, j):
        """Пары частей, которые пересекаются в позе: {(а, б): сколько пар треугольников}."""
        me = self.obj.data
        faces, trees, hits = {}, {}, {}
        for f, part in zip(me.polygons, self.art.face_groups):
            faces.setdefault(part, []).append(tuple(f.vertices))
        for part, fs in faces.items():
            m = j[part] @ Matrix.Translation(-PIVOT[part])
            trees[part] = BVHTree.FromPolygons([m @ c for c in self.rest], fs)
        names = sorted(trees)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                n = len(trees[a].overlap(trees[b]))
                if n:
                    hits[a, b] = n
        return hits

    def low(self, part):
        """Самая низкая точка части в точках листа под землёй (+ — ниже земли)."""
        me = self.obj.data
        return round(-min(me.vertices[i].co.z for i in self.of[part]) / KP)


def freeze(me, mats):
    """Рисунок красок — по позе покоя: место и нормаль покоя хранятся в вершинах и гранях, иначе пятна поплывут."""
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [c for v in me.vertices for c in v.co])
    me.attributes.new("rest_n", "FLOAT_VECTOR", "FACE").data.foreach_set("vector", [c for f in me.polygons for c in f.normal])
    for mat in mats:
        nt = mat.node_tree
        for link in list(nt.links):
            a, sock = link.from_node, link.from_socket.name
            name = {("TEX_COORD", "Object"): "rest", ("NEW_GEOMETRY", "Position"): "rest", ("NEW_GEOMETRY", "True Normal"): "rest_n"}.get((a.type, sock))
            if not name or link.to_node.type == "BEVEL" or (name == "rest_n" and any(q.type == "BEVEL" for q in (i.links[0].from_node for i in link.to_node.inputs if i.links))):
                continue  # кромка считается по нынешней форме: и фаска, и нормаль рядом с ней
            q = nt.nodes.new("ShaderNodeAttribute")
            q.attribute_name = name
            nt.links.new(q.outputs["Vector"], link.to_socket)


# ── позы: функция → (повороты, сдвиг) ─────────────────────────────────────────────────────────────────────────────────
SHUT = -24  # пасть закрыта, градусы
PAD = 0.5  # какую долю поворота плеча повторяет наплечник
OUT = {"L": Vector((1, 0.6, 0.1)), "R": Vector((-1, 0.6, 0.1))}  # локти — наружу и назад
KNEE = {"L": Vector((0.3, -1, 0.1)), "R": Vector((-0.3, -1, 0.1))}


def pose(pelvis=None, move=(0, 0, 0), feet=None, arms=None, wings=None, tail=(), lids=0.0, **parts):
    """Собрать позу. pelvis, move — поворот и сдвиг таза (точки листа: вбок, назад, вниз); feet — {сторона: (щиколотка, поворот стопы в мире)};
    arms — {сторона: (запястье, куда локоть, поворот кисти в мире)}, наплечник идёт за плечом, кисть None — как продолжение руки; wings — {сторона: (раскрытие, азимут,
    подъём, наклон)}, числа dragon_skin.Fan, правое — зеркало; tail — повороты четырёх частей хвоста и булавы; lids — насколько закрыты глаза."""
    turns = {"Pelvis": pelvis or rot(), "LidL": rot(30 * lids), "LidR": rot(30 * lids), **parts}
    move = Vector((move[0], move[1], -move[2])) * KP
    for t, (ankle, foot) in (feet or {}).items():
        reach(turns, move, "LegUpper" + t, "LegLower" + t, PIVOT["Foot" + t], V(*ankle), KNEE[t])
        world(turns, move, "Foot" + t, foot)
    for t, (wrist, elbow, hand) in (arms or {}).items():
        reach(turns, move, "ArmUpper" + t, "ArmLower" + t, PIVOT["Hand" + t], V(*wrist), elbow or OUT[t])
        if hand:
            world(turns, move, "Hand" + t, hand)
        lift = Matrix.Identity(3).to_quaternion().slerp(turns["ArmUpper" + t].to_3x3().to_quaternion(), PAD)
        turns["Pad" + t] = lift.to_matrix().to_4x4()
    if wings:
        chest = lay(turns, move)["Torso"].to_3x3()
        face = chest @ Vector((0, -1, 0))
        yaw = Matrix.Rotation(math.atan2(face.x, -face.y), 3, "Z")
    for t, turn in (wings or {}).items():
        for n, r in zip(("WingArm", "WingFore", "Finger1", "Finger2"), FAN.turns(turn)):
            r = AX @ Matrix((r if t == "L" else SKIN.FLIP @ r @ SKIN.FLIP).tolist()) @ AX.transposed()
            turns[n + t] = (chest.inverted() @ yaw @ r if n == "WingArm" else r).to_4x4()
    for n, r in zip(("Tail1", "Tail2", "Tail3", "Tail4", "Club"), tail):
        turns[n] = rot(*r)
    return turns, move


def built():
    return {}, (0, 0, 0)


def bend(k=1):
    """Проба сгибов: все суставы разом далеко в одну сторону (k = 1) или в другую (−1)."""
    out = {"Torso": rot(12 * k, 5 * k, 10 * k), "Neck": rot(10 * k, 0, 14 * k), "Head": rot(10 * k, 0, 14 * k), "Jaw": rot(12 if k > 0 else -26)}
    for i, n in enumerate(("Tail1", "Tail2", "Tail3", "Tail4", "Club")):
        out[n] = rot((-14 if k > 0 else 10), 0, (16 if k > 0 else -20))
    for t, s in SIDES:
        out["ArmUpper" + t] = rot(-45 if k > 0 else 30, -25 * s if k > 0 else 12 * s)
        out["Pad" + t] = rot(-18 if k > 0 else 10, -10 * s if k > 0 else 4 * s)
        out["ArmLower" + t] = rot(-60 if k > 0 else 15)
        out["Hand" + t] = rot(30 * k)
        out["LegUpper" + t] = rot((-50 if s > 0 else 25) if k > 0 else -25, -8 * s)
        out["LegLower" + t] = rot((50 if s > 0 else -20) if k > 0 else 40)
        out["Foot" + t] = rot(-25 * k)
    return pose(out.pop("Pelvis", None), wings=both(*((1.0, 0, 30, 20) if k > 0 else (0.0, 80, 0, 10))), **out)


def both(*pose):
    return {"L": pose, "R": pose}


def claw(up, out=0.0, turn=0.0):
    """Кисть в мире: up — насколько поднята (0 — пальцы вниз, 65 — ладонь на земле, 90 — пальцы вперёд, 150 — вверх, когтями к зрителю), out —
    наклон пальцев к левому боку, turn — вокруг вертикали."""
    return rot(-up, out, turn)


def tail():
    """Стойка листа, хвост отведён вбок, как на листе сзади."""
    return pose(tail=((0, 0, 6), (0, 0, 20), (-2, 0, 24), (-6, 0, 22), (-4, 0, 10)))


def stand():
    """Стойка: тяжело осел, когти наготове, крылья приоткрыты, голова опущена и повёрнута к зрителю: глаза видны снизу."""
    return pose(rot(3, 0, 3), (0, 0, 12), {"L": ((112, 1682, 1018), rot(0, 0, 12)), "R": ((-108, 1730, 1018), rot(0, 0, -12))},
                {"L": ((236, 1440, 868), None, claw(12, 0, -8)), "R": ((-230, 1470, 880), None, claw(6, 0, 10))}, both(0.5, 42, 3, 8),
                ((2, 0, 14), (-1, 0, 20), (-4, 0, 20), (-7, 0, 16), (-3, 0, 6)), Torso=rot(-2, 0, 3), Neck=rot(7, 0, -8), Head=rot(10, 0, -10), Jaw=rot(-4))


def step():
    """Шаг: левая нога далеко впереди, правая толкается носком, корпус навалился вперёд, руки вразмах, хвост в противовес."""
    return pose(rot(8, -4, -10), (6, -30, 30), {"L": ((104, 1560, 1018), rot(0, 0, 4)), "R": ((-100, 1796, 968), rot(30, 0, -6))},
                {"L": ((246, 1540, 872), None, claw(-6, 6, 0)), "R": ((-222, 1350, 836), None, claw(60, 0, 6))}, both(0.45, 46, 4, 10),
                ((-4, 0, -3), (-3, 0, -6), (-1, 0, -8), (2, 0, -8)), Torso=rot(4, 4, 16), Neck=rot(-4, 0, -4), Head=rot(0, 0, -4), Jaw=rot(-10))


def swing():
    """Замах: правая лапа высоко над рогами, когти раскрыты вперёд, корпус развёрнут, левая выставлена вперёд, крылья вскинуты."""
    return pose(rot(-6, 4, -12), (-8, 14, 16), {"L": ((116, 1590, 1018), rot(0, 0, 8)), "R": ((-118, 1790, 1018), rot(0, 0, -30))},
                {"L": ((246, 1390, 800), None, claw(56, 0, -10)), "R": ((-286, 1540, 520), Vector((-1, 0.3, 0.2)), claw(140, -14, -10))}, both(0.7, 34, 10, 12),
                ((9, 0, 14), (0, 0, 16), (-4, 0, 14), (-7, 0, 10)), Torso=rot(-8, 6, -26), Neck=rot(6, 0, 12), Head=rot(6, 0, 12), Jaw=rot(-4))


def slam():
    """Удар в землю: корпус рухнул вперёд за правой лапой, ладонь плашмя в землю, левая лапа отведена в сторону, крылья вздыблены."""
    return pose(rot(26, -5, 6), (0, -30, 52), {"L": ((118, 1720, 1018), rot(0, 0, 14)), "R": ((-112, 1560, 1018), rot(0, 0, -10))},
                {"L": ((336, 1500, 806), Vector((0.7, 0.7, -0.6)), claw(70, 25, 0)), "R": ((-186, 1330, 996), Vector((-1, 0.2, -0.3)), claw(66, 0, 6))}, both(0.8, 38, 28, 25),
                ((-24, 0, 6), (-5, 0, 8), (2, 0, 8), (6, 0, 8)), Torso=rot(12, -11, 18), Neck=rot(-14, 0, -4), Head=rot(-18, 5, -4), Jaw=rot(8))


def roar():
    """Рык: грудь вперёд и вверх, ладони раскрыты к зрителю когтями вверх, крылья вскинуты и раскрыты во всю ширь, пасть до упора."""
    return pose(rot(-9), (0, 6, 14), {"L": ((128, 1660, 1018), rot(0, 0, 18)), "R": ((-128, 1730, 1018), rot(0, 0, -20))},
                {"L": ((326, 1450, 742), Vector((0.5, 0.8, -0.9)), claw(128, 26)), "R": ((-322, 1430, 762), Vector((-0.5, 0.8, -0.9)), claw(128, -26))},
                both(1.0, 16, 14, 16), ((16, 0, 10), (2, 0, 14), (-3, 0, 14), (-6, 0, 12)), Torso=rot(-8), Neck=rot(4, 0, -5), Head=rot(6, 0, -5), Jaw=rot(16),
                BrowL=rot(0, 6), BrowR=rot(0, -6))


def sleep():
    """Сон: лёг на брюхо, морда на земле между лапами, глаза закрыты, крылья сложены вдоль боков, хвост обвил бок."""
    return pose(rot(30), (0, 0, 124), {"L": ((176, 1610, 1018), rot(0, 0, 34)), "R": ((-176, 1610, 1018), rot(0, 0, -34))},
                {"L": ((168, 1318, 986), Vector((1, 0.4, 0.2)), claw(66, 0, 10)), "R": ((-160, 1340, 986), Vector((-1, 0.4, 0.2)), claw(66, 0, -10))},
                both(0.0, 68, -14, 14),
                ((-17, 0, 33), (11, 0, 31), (17, 0, 31), (17, 0, 31), (16, 0, 21)), 1.0, Torso=rot(6), Neck=rot(4, 0, 6), Head=rot(-28, 5, 8), Jaw=rot(SHUT), BrowL=rot(4), BrowR=rot(4))


POSES = {"built": built, "tail": tail, "stand": stand, "step": step, "swing": swing, "slam": slam, "roar": roar, "sleep": sleep, "bend": bend, "bend2": lambda: bend(-1), "shut": lambda: ({"Jaw": rot(SHUT)}, (0, 0, 0))}


# ── кадры ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
VIEWS = {"34": (-34, 0.1), "side": (-86, 0.04), "front": (0, 0.05), "back": (180, 0.06), "right": (40, 0.08), "low": (-24, -0.2), "back34": (145, 0.16)}
PLAYER = {"player": (0, 11.0, 2.1, 46), "player34": (-30, 11.0, 2.1, 46), "eyes": (0, 11.0, 2.1, 13), "eyes34": (-30, 11.0, 2.1, 13)}  # глазами игрока: угол, даль и высота камеры (в четвертях: 44 и 8,4 стада), поле зрения


def shoot(prev, turn, model, j, view, path):
    side = int(os.environ.get("PIX", 1100))
    if view in PLAYER:
        ang, far, z, fov = PLAYER[view]
        turn.rotation_euler = (0, 0, -math.radians(ang))
        look = Matrix.Rotation(math.radians(ang), 4, "Z") @ (j["Head"] @ (V(0, 1330, 612) - PIVOT["Head"]) if fov < 20 else Vector((0, 0, 5.6)))
        prev.shot(path, Vector((0, -far, z)), look, 18 / math.tan(math.radians(fov / 2)), (side, round(side * 0.75)))
        return
    if view.startswith("sheet_"):  # окно листа, как в dragon2_flex
        _, ang, _, mid, wide, tall, far = F.window(view[6:])
        turn.rotation_euler = (0, 0, -math.radians(ang))
        c, big = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid, max(wide, tall)
        prev.shot(path, c + Vector((0, -far, 0)), c, 36 * far / (big * KP), (round(side * wide / big), round(side * tall / big)))
        return
    if "@" in view:
        part, ang, wide, *more = view.split("@")
        ang, up, mid = float(ang), float(more[0]) if more else 0.05, j[part].translation.copy()
        wide = tall = float(wide) * KP
    else:
        ang, up = VIEWS[view]
        co = [v.co for v in model.obj.data.vertices]
        flat = Matrix.Rotation(math.radians(ang), 3, "Z")
        xs, zs = [(flat @ c).x for c in co], [c.z for c in co]
        mid = flat.inverted() @ Vector(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2))
        wide, tall = (max(xs) - min(xs)) * 1.14, (max(zs) - min(zs)) * 1.14
    turn.rotation_euler = (0, 0, -math.radians(ang))
    c, far, big = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid, 60.0, max(wide, tall)
    for o in prev.scene.objects:  # взгляд снизу — без пола
        if o.name.startswith("Floor"):
            o.hide_render = up < -0.05
    prev.shot(path, c + Vector((0, -far, far * up)), c, 36 * far / big, (round(side * wide / big), round(side * tall / big)))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, names = os.path.abspath(argv[0]), argv[1].split(";")
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if os.environ.get("CACHE"):  # готовая сборка из файла: черновики за секунды
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
        import dragon2_cache
        dragon2_cache.use(sys.modules["dragon2_poses"] if "dragon2_poses" in sys.modules else sys.modules[__name__], os.path.join(os.environ["CACHE"], "dragon_full.blend"))
    col = bpy.data.collections.new("poses")
    bpy.context.scene.collection.children.link(col)
    model = Dragon(col)
    prev = S.Preview(col)
    F.studio(prev)
    if os.environ.get("FAST"):
        prev.scene.render.engine = "BLENDER_WORKBENCH"
        look = prev.scene.display.shading
        look.light, look.color_type, look.show_cavity, look.show_shadows = "STUDIO", "MATERIAL", True, True
        for mat, code in zip(model.art.materials, model.art.colors.values()):
            mat.diffuse_color = [int(code[0][i : i + 2], 16) / 255 for i in (0, 2, 4)] + [1.0]
    turn = KIT.turntable(prev)
    calm = {}
    for name in names:
        what, _, view = name.partition(":")
        j = lay(*POSES[what]())
        model.put(j)
        print("DRAGON_POSE", what, "ниже земли (точки листа):", {p: model.low(p) for p in ("FootL", "FootR", "HandL", "HandR", "Tail2", "Tail4", "Club", "Pelvis", "Torso", "Jaw", "Finger1L")})
        if view == "touch":
            calm = calm or model.touch(lay({}))
            print("DRAGON_TOUCH", what, sorted(((n - calm.get(k, 0), *k) for k, n in model.touch(j).items() if n > calm.get(k, 0) + 6), reverse=True))
            continue
        for one in [view] if view else ("34", "front", "side"):
            shoot(prev, turn, model, j, one, os.path.join(out, f"{what}_{one.replace('@', '_')}.png"))


if __name__ == "__main__":
    main()
