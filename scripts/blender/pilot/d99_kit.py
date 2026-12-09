"""Общая обвязка концептов монстров D99: части-объекты, кинематика ног, фаски концепта.

Что делает: даёт модулям монстров (scripts/blender/pilot/d99_*.py) одинаковую «механику» сборки — класс части с
ленивой покраской палитры, коллекцию Concept, двухзвенную IK ноги в плоскости y–z, рамку звена, приземление позы
на нижние точки стоп и урезание мелких фасок в концепте. Форма монстра (тело, голова, ноги, лапы) — в самом модуле:
один шаблон тела или ног на всех запрещён (D98), здесь только расчёт.
Оси модели: смотрит в −y, z вверх, L = +x. Договор модуля — scripts/blender/pilot/run.py.
Зависит от Blender (bpy, mathutils), scripts/blender/concepts510/ck.py (D39 поверх art_style.py).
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

# Фаски в концепте — только на крупных деталях: в модели фасок нет (форма — в запечённых нормалях), счёт
# треугольников на листе ближе к модели.
BEVEL_MIN = 0.9
PROD = any("pilot_prod" in str(arg).replace("\\", "/") for arg in sys.argv)


def lean(build_fn, pose):
    """Вызвать build_fn(pose) с урезанными фасками (в концепте) или как есть (в производстве)."""
    if PROD:
        return build_fn(pose)
    orig = S._bevel

    def bevel(bm, size):
        co = [v.co for v in bm.verts]
        if co and max(max(c[i] for c in co) - min(c[i] for c in co) for i in range(3)) >= BEVEL_MIN:
            orig(bm, size)

    S._bevel = bevel
    try:
        return build_fn(pose)
    finally:
        S._bevel = orig


def part_factory(ident, palette, rings, blocks=None):
    """Фабрика частей: part(name, transform) → Art, который красит ключ палитры при первой детали этого цвета.
    blocks — блоки оттенков (референс 2026-12-09): {"cell": клетка, "contrast": контраст, "keys": ключи без колец};
    ключи rings получают кольца D39 + блоки, ключи blocks["keys"] — только блоки; blocks["ring"] — свои числа колец
    (шаг, размер, радиус, ширина, тень, рельеф bump) поверх RING_V2."""

    def ring_of(key):
        if blocks is None:
            return key in rings
        spec = (blocks["cell"], blocks.get("contrasts", {}).get(key, blocks["contrast"]))
        base = dict(C.RING_V2, **blocks.get("ring", {}))  # свои числа колец: крупнее и бледнее (дизайнер, v3)
        if key in rings:
            return dict(base, blocks=spec)
        if key in blocks["keys"]:
            return dict(base, blocks=spec, no_ring=True)
        return False

    class _Part(S.Art):
        def _add(self, bm, key, planes, matrix):
            if key not in self.colors:
                self.paint(key, palette[key], rings=ring_of(key))
            super()._add(bm, key, planes, matrix)

    def part(name, transform):
        a = _Part(f"{ident}_{name}", ring_z0=1.0)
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


def ry(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Y")


def rz(deg):
    return Matrix.Rotation(math.radians(deg), 4, "Z")


def ik(hip, ankle, l1, l2, pole_y):
    """Двухзвенная IK: колено между бедром и лодыжкой, изгиб к pole_y (−1 — колено вперёд, +1 — назад)."""
    d = ankle - hip
    dist = min(max(d.length, abs(l1 - l2) + 0.02), (l1 + l2) * 0.999)
    dn = d.normalized()
    ankle = hip + dn * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = Vector((0.0, pole_y, 0.0))
    p = (p - dn * p.dot(dn)).normalized()
    return hip + dn * a + p * h, ankle


def seg(p0, p1):
    """Рамка звена: локальная −z смотрит от p0 к p1 (в плоскости y–z)."""
    d = p1 - p0
    return Matrix.Translation(p0) @ Matrix.Rotation(math.atan2(d.y, -d.z), 4, "X")


def legs(spec, pose_legs, mb, yaw):
    """Ноги позы. spec: имя → (x, y, z бедра, длина верхнего, длина нижнего, передняя?); pose_legs: имя →
    (сдвиг лодыжки по y, z лодыжки, наклон стопы φ° + носок вверх). Передний локоть назад, заднее колено вперёд.
    yaw — разворот стопы наружу, °. Возвращает имя → (бедро, колено, лодыжка, матрица стопы)."""
    out = {}
    for name, (x, y, z, l1, l2, front) in spec.items():
        dy, az, phi = pose_legs[name]
        hip = mb @ Vector((x, y, z))
        knee, ankle = ik(hip, Vector((x, y + dy, az)), l1, l2, 1.0 if front else -1.0)
        s = 1 if x > 0 else -1
        foot = Matrix.Translation(ankle) @ rz(s * yaw) @ rx(-phi)
        out[name] = (hip, knee, ankle, foot)
    return out


def ground(chains, soles):
    """Низ позы: самая низкая из точек soles[передняя?] = [(y, z), ...] стоп в осях стопы."""
    return min((foot @ Vector((0.0, y, z))).z for name, (_, _, _, foot) in chains.items()
               for y, z in soles[name])


def blob_front(c, r, n, z, side=-1):
    """y передней (side −1) или задней (+1) грани яруса C.blob(c, *r, n) на высоте z — куда сажать глаза и рот."""
    rx_, ry_, rz_ = r
    k = min(max(int((z - (c[2] - rz_)) / (2 * rz_ / n)), 0), n - 1)
    zm = -rz_ + 2 * rz_ * (k + 0.5) / n
    f = max(math.sqrt(max(1 - (zm / rz_) ** 2, 0.0)), 0.42)
    return c[1] + side * ry_ * f
