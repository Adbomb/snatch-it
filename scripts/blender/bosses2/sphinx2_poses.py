"""Сфинкс (босс 4, D142): шесть поз владельца и крупные планы сгибов. В игре нет.

Поза — повороты частей относительно родителя (градусы) и сдвиг груди; лапы ведутся к точкам: передняя — плечо, локоть, запястье; задняя —
бедро, колено, скакательный сустав, а плюсна и лапа ставятся сами. Точки и длины — в точках листа: (отступ, столбец сбоку, строка).
Позы: стойка, шаг, удар тяжёлой лапой, удар хвостом, рык с раскрытыми крыльями, сон лёжа (решение владельца 2026-12-29).

Запуск: tools/blend.sh sphinx2_poses.py <папка> <кадры через «;»>
Кадр: <поза>[:<вид>]; поза — имя из POSES; вид — front, 34, side, back, right, low или <часть>@<угол>@<ширина окна>[@<подъём>] — сгиб крупно;
touch — вместо кадра счёт: какие части входят друг в друга в этой позе, чего нет в покое. FAST=1 — черновые кадры без красок, за секунды;
CACHE=<файл .blend> — брать готовую сборку, если модель не менялась.
Устройство — по образцу brute2_poses.py (копия, а не import: чужой файл правит другой чат, и он ставит свой масштаб).
Зависит от: sphinx2_flex.py, d107_boss_kit.py.
"""

import math
import os
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sphinx2_flex as F  # noqa: E402
from sphinx2 import LID_OPEN  # noqa: E402
from sphinx2_flex import EMIT, GLOW, KIT, RIG, S, V, cycles  # noqa: E402
from sphinx2_forms import SIDES  # noqa: E402
from sphinx2_paint import KP  # noqa: E402

PIVOT = {n: V(*p) for n, (_, p) in RIG.items()}
SIGN = dict(SIDES)


def rot(x=0.0, y=0.0, z=0.0):
    """Поворот в осях модели, градусы: x — носом вниз, y — набок (верхом к левому боку), z — вокруг вертикали (лицом к левому боку)."""
    return Matrix.Rotation(math.radians(z), 4, "Z") @ Matrix.Rotation(math.radians(y), 4, "Y") @ Matrix.Rotation(math.radians(x), 4, "X")


def both(name, x=0.0, y=0.0, z=0.0):
    """Одинаковый поворот пары частей: y и z — наружу от тела."""
    return {name + t: rot(x, y * s, z * s) for t, s in SIDES}


def lid(s, k):
    """Веко: k — на сколько открыто (1 — как построено, 0 — закрыто)."""
    return Matrix.Rotation(math.radians(LID_OPEN * (1 - k)), 4, Vector((0.78, 0.62 * s, 0)).normalized())


def lay(turns, move=(0, 0, 0)):
    """Места всех частей: turns — {часть: поворот от родителя}, move — сдвиг груди (стады)."""
    j = {}
    for n, (parent, _) in RIG.items():
        r = turns.get(n, Matrix.Identity(4))
        if parent:
            j[n] = j[parent] @ Matrix.Translation(PIVOT[n] - PIVOT[parent]) @ r
        else:
            j[n] = Matrix.Translation(PIVOT[n] + Vector(move)) @ r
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
    if way.length > d + 0.02:
        print("SPHINX_REACH", up, "не достаёт на", round((way.length - d) / KP, 1), "точек")
    way.normalize()
    side = (pole - way * pole.dot(way)).normalized()
    k = (a.length_squared - b.length_squared + d * d) / (2 * d)
    knee = way * k + side * math.sqrt(max(a.length_squared - k * k, 0))
    ru = a.rotation_difference(knee).to_matrix()
    rl = (ru @ b).rotation_difference(way * d - knee).to_matrix() @ ru
    turns[up], turns[low] = ru.to_4x4(), (ru.inverted() @ rl).to_4x4()


def world(turns, move, name, r):
    """Поворот части name в мире, а не от родителя: лапа на земле."""
    j = lay({k: q for k, q in turns.items() if k != name}, move)
    turns[name] = j[RIG[name][0]].to_3x3().inverted().to_4x4() @ r


TAIL = ("Tail1", "Tail2", "Tail3", "Tassel")
TIP = V(233, 2014, 955)


def swing(turns, move, ways):
    """Хвост: у каждого звена направление в мире (к левому боку, назад, вверх)."""
    for n, to, way in zip(TAIL, [PIVOT[k] for k in TAIL[1:]] + [TIP], ways):
        base = lay({k: q for k, q in turns.items() if k != n}, move)[RIG[n][0]].to_3x3()
        turns[n] = (base.inverted() @ (base @ (to - PIVOT[n])).rotation_difference(Vector(way)).to_matrix() @ base).to_4x4()


class Sphinx:
    def __init__(self, col):
        self.art = F.build()
        self.obj = self.art.build(col)
        KIT.cull(self.obj, self.art)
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

    def put(self, j):
        me = self.obj.data
        for part, ids in self.of.items():
            m = j[part] @ Matrix.Translation(-PIVOT[part])
            for i in ids:
                me.vertices[i].co = m @ self.rest[i]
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

    def low(self, *parts):
        me = self.obj.data
        return min((me.vertices[i].co.z for p in parts for i in self.of.get(p, ())), default=0.0)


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


# ── позы: функция → (повороты, сдвиг) ────────────────────────────────────────────────────────
def pose(torso=None, move=(0, 0, 0), fore=None, hind=None, lids=(1, 1), tail=None, **parts):
    """Собрать позу. torso — поворот груди, move — её сдвиг (точки листа: вбок, назад, вниз).
    fore — {сторона: (вбок наружу, назад, вниз, поворот лапы)} — куда уходит запястье от места покоя; hind — {сторона: (вбок наружу, назад, вниз,
    наклон плюсны, поворот лапы)} — то же для задней лапы. tail — направления звеньев хвоста. Стороны, которых нет, стоят на месте покоя. parts — повороты частей от родителя."""
    turns = {"Torso": torso or rot(), "EyelidL": lid(1, lids[0]), "EyelidR": lid(-1, lids[1])}
    turns.update(parts)
    move = Vector((move[0], move[1], -move[2])) * KP
    shift = lambda s, q: Vector((q[0] * s, q[1], -q[2])) * KP  # noqa: E731
    for t, s in SIDES:
        q = (fore or {}).get(t, (0, 0, 0, rot()))
        reach(turns, move, "FUpper" + t, "FLower" + t, PIVOT["FPaw" + t], PIVOT["FPaw" + t] + shift(s, q), q[4] if len(q) > 4 else (0.35 * s, 1, 0.1))
        world(turns, move, "FPaw" + t, q[3])
        q = (hind or {}).get(t, (0, 0, 0, rot(), rot()))
        paw = PIVOT["BPaw" + t] + shift(s, q)
        reach(turns, move, "BUpper" + t, "BLower" + t, PIVOT["BHock" + t], paw + q[3].to_3x3() @ (PIVOT["BHock" + t] - PIVOT["BPaw" + t]), q[5] if len(q) > 5 else (0.25 * s, -1, 0.2))
        world(turns, move, "BHock" + t, q[3])
        world(turns, move, "BPaw" + t, q[4])
    if tail:
        swing(turns, move, tail)
    return turns, move


def built():
    return {}, (0, 0, 0)


def stand():
    """Стойка: стоит гордо, грудь вперёд, голова чуть к зрителю, крылья полураскрыты, хвост дугой."""
    return pose(rot(-3, 0, 3), (2, 6, 5), {"L": (2, -16, 0, rot(0, 0, 4)), "R": (0, 14, 0, rot(0, 0, -4))}, {"L": (0, 18, 0, rot(4), rot(0, 0, 4)), "R": (2, -14, 0, rot(-6), rot(0, 0, -4))},
                Neck=rot(2, 0, -3), Head=rot(1, 0, -9), Pelvis=rot(2, 0, -3), Tail1=rot(6), Tail2=rot(8, 0, 8), Tail3=rot(12, 0, 6), Tassel=rot(10), **both("Wing", -3, 0, -4), **both("Ear", 0, 0, -6))


def step():
    """Шаг: левая передняя вынесена вперёд, правая толкается; задние — наперекрёст; корпус тяжело переваливается."""
    return pose(rot(3, -4, -5), (6, -14, 18), {"L": (-2, -86, -46, rot(-20)), "R": (0, 58, -7, rot(22))}, {"L": (-6, 62, -8, rot(34), rot(26)), "R": (-6, -52, 0, rot(-22), rot(0))},
                Pelvis=rot(-3, 6, 9), Neck=rot(4, 0, 3), Head=rot(-4, 3, 3), Tail1=rot(14, 0, -8), Tail2=rot(12, 0, -14), Tail3=rot(16, 0, -10), Tassel=rot(10),
                **both("Wing", 3, 0, -6), **both("Ear", 0, 0, 10))


def strike():
    """Удар тяжёлой лапой: корпус взлетел, правая лапа занесена над игроком когтями вперёд, крылья держат равновесие."""
    return pose(rot(-24, 7, 10), (14, 30, 4), {"L": (10, 4, 0, rot(0, 0, 8)), "R": (52, -84, -424, rot(-14, 14, 10), (-0.7, 0.2, -1))},
                {"L": (14, 40, 0, rot(10), rot(0, 0, 14)), "R": (12, -34, 0, rot(-14), rot(0, 0, -10))},
                Pelvis=rot(17, -4, -6), Neck=rot(4, 0, -4), Head=rot(6, -5, -12), Jaw=rot(20), BrowL=rot(0, -5), BrowR=rot(0, 5),
                Tail1=rot(24, 0, -8), Tail2=rot(26, 0, -14), Tail3=rot(26, 0, -14), Tassel=rot(14), **both("Wing", 16, -9, -16), **both("WingTip", 0, -2, 0), **both("Ear", 0, 0, 14), Pendant=rot(0),
                **both("Nemes", 10))


def tail_strike():
    """Удар хвостом: корпус развёрнут и пригнулся, хвост хлещет вокруг бока, кристалл летит вперёд, к игроку."""
    return pose(rot(7, -5, -24), (-8, 10, 30), {"L": (26, -34, 0, rot(0, 0, -20)), "R": (30, 6, 0, rot(0, 0, -30))}, {"L": (30, -20, 0, rot(-10), rot(0, 0, -8)), "R": (24, 34, 0, rot(8), rot(0, 0, -26))},
                Pelvis=rot(-6, 4, -14), Neck=rot(-4, 0, 8), Head=rot(-5, 3, 9), Jaw=rot(8), BrowL=rot(0, -4), BrowR=rot(0, 4),
                tail=((0.3, 1, 0.6), (0.9, 0.75, 0.75), (1, -0.35, 0.05), (0.5, -0.8, -0.75)), **both("Wing", 12, -4, -19), **both("Ear", 0, 0, 14), Pendant=rot(-7))


def roar():
    """Рык: лапы упёрлись, голова подана вперёд, пасть открыта до упора, брови сдвинуты вниз, крылья во всю ширь."""
    return pose(rot(3, 0, 0), (0, -24, 21), {"L": (14, -34, 0, rot(0, 0, 9)), "R": (14, -20, 0, rot(0, 0, -9))}, {"L": (14, 26, 0, rot(8), rot(0, 0, 10)), "R": (14, 14, 0, rot(4), rot(0, 0, -10))},
                Pelvis=rot(4), Neck=rot(24), Head=rot(-39), Jaw=rot(54), BrowL=rot(8, -14), BrowR=rot(8, 14), Pendant=rot(0), Tail1=rot(24), Tail2=rot(26, 0, 6), Tail3=rot(26), Tassel=rot(14),
                **both("Wing", -4, -6, -42), **both("WingTip", 8, -26, -6), **both("Ear", 0, 0, 20), **both("Nemes", 4))


def sleep():
    """Сон лёжа — поза сфинкса: брюхо на земле, передние лапы вытянуты, голова склонилась к лапам, веки закрыты, крылья сложены
    вдоль спины и бёдер (верх ниже платка, решение владельца 2026-12-29), хвост вокруг."""
    return pose(rot(5, 0, 0), (0, 0, 137), {"L": (2, -164, 0, rot(0, 0, 3), (0.25, 0.2, -1)), "R": (4, -146, 0, rot(0, 0, -3), (-0.25, 0.2, -1))},
                {"L": (16, -54, 0, rot(-50), rot(0, 0, 8), (0, -1, 0.35)), "R": (16, -44, 0, rot(-50), rot(0, 0, -8), (0, -1, 0.35))}, (0, 0),
                ((0.35, 1, -0.75), (0.8, 0.8, -0.3), (1, -0.1, 0), (0.75, -1, 0.05)),
                Pelvis=rot(-4), Neck=rot(44, 0, 3), Head=rot(-16, 6, 6), BrowL=rot(0, 8), BrowR=rot(0, -8), Pendant=rot(-6),
                **both("Wing", -61, 0, 4), **both("WingTip", 71, -18, 14), **both("Ear", 0, 0, -10), **both("Nemes", -34))


def bend(k=1):
    """Проба сгибов: все суставы разом далеко в одну сторону (k = 1) или в другую (−1)."""
    out = {"Torso": rot(8 * k, 4 * k), "Pelvis": rot(-14 * k, -8 * k, -12 * k), "Neck": rot(16 * k), "Head": rot(14 * k, 0, 22 * k), "Jaw": rot(26 if k > 0 else 0), "Pendant": rot(-20 * k)}
    for t, s in SIDES:
        out.update({"FUpper" + t: rot(-34 * k, -8 * s), "FLower" + t: rot(-60 if k > 0 else 14), "FPaw" + t: rot(36 * k), "BUpper" + t: rot(-34 * k, -6 * s), "BLower" + t: rot(36 * k), "BHock" + t: rot(-36 * k),
                    "BPaw" + t: rot(34 * k), "Wing" + t: rot(-20 * k, 16 * s * k), "WingTip" + t: rot(-20 * k), "Ear" + t: rot(0, 0, 16 * s), "Nemes" + t: rot(-20 * k), "Brow" + t: rot(0, 6 * s * k)})
    out.update({"EyelidL": lid(1, 0.5), "EyelidR": lid(-1, 0), "Tail1": rot(-24 * k), "Tail2": rot(-24 * k, 0, 16), "Tail3": rot(-24 * k, 0, 16), "Tassel": rot(-20 * k)})
    return out, (0, 0, 0)


POSES = {"built": built, "stand": stand, "step": step, "strike": strike, "tail": tail_strike, "roar": roar, "sleep": sleep, "bend": bend, "bend2": lambda: bend(-1)}


# ── кадры ────────────────────────────────────────────────────────────────────────────────────
VIEWS = {"34": (-34, 0.1), "side": (-86, 0.04), "front": (0, 0.05), "back": (180, 0.06), "right": (40, 0.08), "low": (-24, -0.18), "back34": (145, 0.14)}


def shoot(prev, turn, boss, j, view, path):
    side = int(os.environ.get("PIX", 1100))
    if "@" in view:
        part, ang, wide, *more = view.split("@")
        ang, up, mid = float(ang), float(more[0]) if more else 0.05, j[part].translation.copy()
        wide = tall = float(wide) * KP
    else:
        ang, up = VIEWS[view]
        co = [v.co for v in boss.obj.data.vertices]
        flat = Matrix.Rotation(math.radians(ang), 3, "Z")
        xs, zs = [(flat @ c).x for c in co], [c.z for c in co]
        mid = flat.inverted() @ Vector(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2))
        wide, tall = (max(xs) - min(xs)) * 1.12, (max(zs) - min(zs)) * 1.16
    turn.rotation_euler = (0, 0, -math.radians(ang))
    c, far, big = Matrix.Rotation(math.radians(ang), 4, "Z") @ mid, 60.0, max(wide, tall)
    prev.shot(path, c + Vector((0, -far, far * up)), c, 36 * far / big, (round(side * wide / big), round(side * tall / big)))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out, names = os.path.abspath(argv[0]), argv[1].split(";")
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("poses")
    bpy.context.scene.collection.children.link(col)
    if os.environ.get("CACHE"):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
        import sphinx2_cache

        sphinx2_cache.use(sys.modules[__name__], os.path.abspath(os.environ["CACHE"]))
    boss = Sphinx(col)
    prev = S.Preview(col)
    prev.scene.view_settings.exposure = -0.58
    cycles(prev.scene)
    prev.scene.cycles.samples = int(os.environ.get("SAMPLES", 48))
    F.studio(prev)
    if os.environ.get("FAST"):
        prev.scene.render.engine = "BLENDER_WORKBENCH"
        look = prev.scene.display.shading
        look.light, look.color_type, look.show_cavity, look.show_shadows = "STUDIO", "MATERIAL", True, True
        for mat, code in zip(boss.art.materials, boss.art.colors.values()):
            mat.diffuse_color = [(int(code[0][i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)] + [1.0]
    turn = KIT.turntable(prev)
    calm = {}
    for name in names:
        what, _, view = name.partition(":")
        j = lay(*POSES[what]())
        boss.put(j)
        print("SPHINX_POSE", what, "низ", {p: round(boss.low(p) / KP, 1) for p in ("FPawL", "FPawR", "BPawL", "BPawR", "FLowerL", "Torso", "Pelvis", "BLowerL", "BHockL", "WingTipL", "Tassel", "Tail3", "Jaw")})
        if view == "touch":
            calm = calm or boss.touch(lay({}))
            print("SPHINX_TOUCH", what, sorted(((n - calm.get(k, 0), *k) for k, n in boss.touch(j).items() if n > calm.get(k, 0) + 6), reverse=True))
            continue
        for one in [view] if view else ("34", "front", "side"):
            shoot(prev, turn, boss, j, one, os.path.join(out, f"{what}_{one.replace('@', '_')}.png"))


if __name__ == "__main__":
    main()
