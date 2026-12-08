"""Общий набор концептов Барахолки (D94–D96): детали-части с палитрой модуля, ноги D78 (двуногие и четвероногие)
и обёртка сборки. Модули flea_* пачек 2–5 держат здесь всё повторяющееся, у себя — только само существо.

Что даёт:
  parts(ID, PALETTE, RINGS, ring_z0) → part(name, transform): деталь-объект «<ID>_<имя>» (будущая часть Motor6D),
      цвет ключа красится из PALETTE при первой детали этого цвета, кольца D39 — у ключей из RINGS;
  collection() — коллекция Concept текущей сцены;
  run(build_fn, pose) — сборка с фасками только на крупных деталях (≥ BEVEL_MIN) в концепте; в производственной
      сборке (pilot_prod) — как есть;
  Biped — двуногие ноги (Thigh + Shin + Foot, колено вперёд, IK в плоскости y–z, как у Проклятого телевизора);
  Quad — четвероногие ноги (передние Upper + Lower + Paw, сгиб вперёд; задние Thigh + Shin + Foot, сгиб назад;
      расставлены наружу на splay°, как у Монстр-радио);
  frame(origin, d, hint), rx(deg), seg(p0, p1) — оси звеньев.
Существо стоит в начале координат на z = 0 и смотрит в −y; левый бок — +x.
Зависит от Blender (bpy, mathutils) и scripts/blender/concepts510/ck.py.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "concepts510"))

import bpy  # noqa: E402
import ck as C  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

S = C.S
BEVEL_MIN = 0.9  # фаски в концепте — только у деталей крупнее (в модели фасок нет, счёт треугольников близок)


def prod_mode():
    return any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def _lean_bevel(orig):
    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)
    return bevel


def run(build_fn, pose):
    """Сборка build_fn(pose): в концепте фаски только на крупных деталях, в производственной сборке — как есть."""
    if prod_mode():
        return build_fn(pose)
    orig = S._bevel
    S._bevel = _lean_bevel(orig)
    try:
        return build_fn(pose)
    finally:
        S._bevel = orig


def parts(mod_id, palette, rings, ring_z0=1.0):
    """Фабрика деталей модуля: part(name, transform) → Art «<mod_id>_<name>»."""

    class _Part(S.Art):
        def _add(self, bm, key, planes, matrix):
            if key not in self.colors:
                self.paint(key, palette[key], rings=key in rings)
            super()._add(bm, key, planes, matrix)

    def part(name, transform):
        a = _Part(f"{mod_id}_{name}", ring_z0=ring_z0)
        a.ring = C.RING_V2
        a.transform = transform
        return a

    return part


def collection():
    col = bpy.data.collections.get("Concept")
    if col is None:
        col = bpy.data.collections.new("Concept")
        bpy.context.scene.collection.children.link(col)
    return col


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 4, "X")


def frame(origin, d, hint):
    """Оси звена: начало в origin, локальная +z по d, локальная +x — hint, выровненный поперёк d."""
    z = Vector(d).normalized()
    x = Vector(hint)
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = Vector(origin)
    return m


def seg(p0, p1):
    """Оси сегмента ноги: начало в p0, сегмент по −z локальных осей к p1 (в плоскости y–z)."""
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def finish(arts, col, eye_local, mb, g, joints, model_parts=None, fx_names=("Fx",)):
    """Собрать меши; вернуть договор run.py. Эффекты (части fx_names) в счёт частей и треугольников не идут."""
    objects = [C.finish(a, col) for a in arts]
    model = [a for a in arts if a.name.rsplit("_", 1)[-1] not in fx_names]
    tris = sum(a.stats["tris"] for a in model)
    return {"objects": objects, "joints": joints, "eye": tuple(g @ mb @ Vector(eye_local)),
            "stats": {"tris": tris, "parts": model_parts if model_parts is not None else len(model)}}


# ── Двуногое (шаблон D78): Thigh + Shin + Foot, колено вперёд ──────────────────────────────────────────────────


class Biped:
    """hip — (x, y, z) бедра левой ноги (правая зеркально), thigh/shin — длины, sole — [(y, z)] низа стопы от
    лодыжки, toe — (y, z) носка от лодыжки, toe_yaw — носки врозь°. Поза ноги: (сдвиг лодыжки по y от бедра,
    высота лодыжки над землёй, угол стопы φ° — носок вверх)."""

    def __init__(self, hip, thigh, shin, sole, toe, toe_yaw=8.0, ank=0.14):
        self.hip, self.thigh, self.shin = Vector(hip), thigh, shin
        self.sole, self.toe, self.toe_yaw, self.ank = sole, toe, toe_yaw, ank

    def stand(self):
        return {"L": (0.0, self.ank, 0.0), "R": (0.0, self.ank, 0.0)}

    @staticmethod
    def _ik(hip, ankle, l1, l2, pole_y):
        d = ankle - hip
        dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
        dn = d.normalized()
        ankle = hip + dn * dist
        a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
        h = math.sqrt(max(l1 * l1 - a * a, 0.0))
        pole = Vector((0.0, pole_y, 0.0))
        pole = (pole - dn * pole.dot(dn)).normalized()
        return hip + dn * a + pole * h, ankle

    def foot_m(self, s, phi):
        return Matrix.Rotation(math.radians(s * self.toe_yaw), 4, "Z") @ rx(-phi)

    def chains(self, mb, legs):
        out = {}
        for side, s in (("L", 1), ("R", -1)):
            dy, az, phi = legs[side]
            hip = mb @ Vector((s * self.hip.x, self.hip.y, self.hip.z))
            knee, ankle = self._ik(hip, Vector((s * self.hip.x, self.hip.y + dy, az)), self.thigh, self.shin, -1.0)
            out[side] = (s, hip, knee, ankle, phi)
        return out

    def ground(self, chains):
        return min((ankle + self.foot_m(s, phi) @ Vector((0.0, y, z))).z
                   for s, _, _, ankle, phi in chains.values() for y, z in self.sole)

    def add(self, add, g, chains, thigh_fn, shin_fn, foot_fn):
        joints = []
        for side, (s, hip, knee, ankle, phi) in chains.items():
            fm = self.foot_m(s, phi)
            add("Thigh" + side, g @ seg(hip, knee), thigh_fn, self.thigh, s)
            add("Shin" + side, g @ seg(knee, ankle), shin_fn, self.shin, s)
            add("Foot" + side, g @ Matrix.Translation(ankle) @ fm, foot_fn, s)
            toe = ankle + fm @ Vector((0.0, *self.toe))
            joints += [(f"hip_{side}", tuple(g @ hip)), (f"knee_{side}", tuple(g @ knee)),
                       (f"ankle_{side}", tuple(g @ ankle)), (f"toe_{side}", tuple(g @ toe))]
        return joints


# ── Четвероногое (шаблон D78): передние Upper + Lower + Paw, задние Thigh + Shin + Foot ───────────────────────


def _dir(theta):
    t = math.radians(theta)
    return Vector((0.0, -math.sin(t), -math.cos(t)))


def _theta(v):
    return math.degrees(math.atan2(-v.y, -v.z))


class Quad:
    """legs — {FL, FR, BL, BR: (x бедра, y бедра, длина верхнего, длина нижнего, передняя?)}, hip_z — высота бёдер
    в осях корпуса, splay — ноги наружу°, sole — [(y, z)] низа стопы от лодыжки, toe — (y, z) носка. Поза ноги:
    ("ik", y лодыжки, φ [, z лодыжки, отведение]) или ("fk", θ1, θ2, φ)."""

    def __init__(self, legs, hip_z, sole, toe, splay=12.0, foot_yaw=8.0):
        self.legs, self.hip_z, self.sole, self.toe = legs, hip_z, sole, toe
        self.splay, self.foot_yaw = splay, foot_yaw

    def stand(self, front_y=None, back_y=None):
        out = {}
        for n, (x, y, *_rest) in self.legs.items():
            front = self.legs[n][4]
            ay = front_y if front and front_y is not None else back_y if not front and back_y is not None else y
            out[n] = ("ik", ay, 0.0)
        return out

    def foot_m(self, x, phi, splay):
        yaw = math.copysign(self.foot_yaw * (splay / self.splay if self.splay else 1.0), x)
        return Matrix.Rotation(math.radians(yaw), 4, "Z") @ rx(-phi)

    def _sole_drop(self, phi):
        m = rx(-phi)
        return -min((m @ Vector((0.0, y, z))).z for y, z in self.sole)

    @staticmethod
    def _ik(v, l1, l2, knee_forward):
        d = min(max(v.length, 1e-4), (l1 + l2) * 0.9999)
        cos_g = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        gam = math.degrees(math.acos(max(-1.0, min(1.0, cos_g))))
        t1 = _theta(v) + (gam if knee_forward else -gam)
        knee = l1 * _dir(t1)
        return t1, _theta(v.normalized() * d - knee)

    def chain(self, name, spec, mb):
        x, y, l1, l2, front = self.legs[name]
        hip = mb @ Vector((x, y, self.hip_z))
        if spec[0] == "ik":
            ay, phi = spec[1], spec[2]
            az = spec[3] if len(spec) > 3 else self._sole_drop(phi)
            splay = spec[4] if len(spec) > 4 else self.splay
            dzw = az - hip.z
            local = Vector((0.0, ay - hip.y, dzw / math.cos(math.radians(splay))))
            t1, t2 = self._ik(local, l1, l2, front)
            vz = dzw
        else:
            _, t1, t2, phi = spec
            splay = self.splay
            vz = (l1 * _dir(t1) + l2 * _dir(t2)).z
        sp = Matrix.Rotation(math.radians(math.copysign(splay, x * vz)), 4, "Y")
        knee = hip + sp @ (l1 * _dir(t1))
        ankle = knee + sp @ (l2 * _dir(t2))
        return hip, knee, ankle, (t1, t2, phi), sp, splay

    def chains(self, mb, legs):
        return {n: self.chain(n, legs[n], mb) for n in self.legs}

    def ground(self, chains):
        return min((ankle + self.foot_m(self.legs[n][0], phi, splay) @ Vector((0.0, y, z))).z
                   for n, (_, _, ankle, (_, _, phi), _, splay) in chains.items() for y, z in self.sole)

    def add(self, add, g, chains, upper_fn, lower_fn, foot_fn):
        joints = []
        for name, (hip, knee, ankle, (t1, t2, phi), sp, splay) in chains.items():
            x, _, l1, l2, front = self.legs[name]
            top, low, foot = ("Upper", "Lower", "Paw") if front else ("Thigh", "Shin", "Foot")
            fm = self.foot_m(x, phi, splay)
            add(top + name, g @ Matrix.Translation(hip) @ sp @ rx(-t1), upper_fn, l1, front)
            add(low + name, g @ Matrix.Translation(knee) @ sp @ rx(-t2), lower_fn, l2, front)
            add(foot + name, g @ Matrix.Translation(ankle) @ fm, foot_fn, front)
            toe = ankle + fm @ Vector((0.0, *self.toe))
            joints += [(f"hip_{name}", tuple(g @ hip)), (f"knee_{name}", tuple(g @ knee)),
                       (f"ankle_{name}", tuple(g @ ankle)), (f"toe_{name}", tuple(g @ toe))]
        return joints
