"""Скайбоксы-градиенты каньонов зон 1–12 (DESIGN D82 п.1, D84 п.9, docs/LEVELS_VIDEO_SPEC.md §7-5, §1.6–§4.6).

Шесть граней Sky (SkyboxBk, Dn, Ft, Lf, Rt, Up) на зону, 1024 × 1024 PNG, в assets/textures/sky/zone<N>/z<N>_<грань>.png.
Цвет каждого пикселя считается по направлению взгляда (угол над горизонтом, для зоны 4 — и по сторонам света), поэтому
грани сходятся без швов при любом наборе цветов.

Цвета неба — замер кадров видео (f0124, f0296, f0450, f0185; медиана неба по полосам 2° над горизонтом, камера каждого
кадра — §x.8): это цели готового кадра. Выше верха кадра (≈ 31–45°) градиент продолжен плавно темнее к зениту.
Ниже горизонта (грань Dn и низ боковых) — цвет горизонта, переходящий в цвет дымки зоны.
Зоны 5–12 — цвета из замеров snatch-it-review/work/levels_video/zone<N>/SPEC.md (§5.1); углы ступеней над горизонтом
в SPEC почти не замерены — оценки по кадру, уточняются калибровкой в Studio (±12).

Раскладка граней Roblox (проверена по родному небу движка PlatformContent/pc/textures/sky/sky512_*.tex — края соседних
граней совпадают с ошибкой < 1 из 255, ключ --verify-default):
  * Ft смотрит в −Z (вдоль трассы каньонов), Lf — в +X, Bk — в +Z, Rt — в −X; при повороте вправо идут
    Ft → Lf → Bk → Rt; боковые грани стоят прямо (верх картинки — к небу);
  * Up: левый край — к Bk, верх — к Lf, правый — к Ft, низ — к Rt;
  * Dn: левый край — к Bk, верх — к Rt, правый — к Ft, низ — к Lf.
Что Ft — это −Z, а не +Z, проверяется только в Studio (у зон 1–3 небо одинаково во все стороны, у зоны 4 от этого
зависит лишь сторона светлой дымки у горизонта — она должна быть в конце каньона).

Облака: у зон 1 и 3 — облака Terrain (Clouds, профиль ZoneAtmosphere): объёмные, освещены солнцем, двигаются — в кадре
видео они белые и редкие, Terrain даёт то же. У зоны 2 облаков в видео нет. У зоны 4 облака нарисованы на гранях:
сиренево-розовые 7F5CA6–9573BF занимают большую часть неба над кромкой каньона (замер: медиана 28–38° — цвет облаков,
16–26° — синие просветы 404DC3), а облака Terrain в фиолетовую ночь освещаются тускло и сереют — нужного цвета не
дадут. Там же редкие бледные звёзды в просветах у зенита (в кадре видео зенита нет — звёзды не спорят с ним) и мягкая
светлая дымка у горизонта в конце каньона (f0185: ярче всего низ неба над дальним концом каньона, 8458C7).

Запуск (интерпретатор проекта):
  C:/Users/uzhgb/snatch-it-tools/venv/Scripts/python.exe scripts/sky/zone_skyboxes.py            — все зоны
  … zone_skyboxes.py 4                                                                            — одна зона
  … zone_skyboxes.py --check <папка>   — ещё развёртка-крест, панорама и проверка швов каждой зоны
  … zone_skyboxes.py --verify-default <папка> — проверка раскладки на родном небе Roblox (панорама без разрывов)

Зависит от numpy и Pillow. Ни от чего в проекте не зависит; id после загрузки вписываются в
src/shared/Config/ZoneAtmosphere.luau (ZoneAtmosphere.SkyIds).
"""

from __future__ import annotations

import argparse
import glob
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "textures", "sky")
SIZE = 1024

# Базис грани: направление = F + a·R + b·U, a — вправо по картинке (−1…1), b — вверх (−1…1). Мир Roblox: Y вверх.
FACES = {
    "SkyboxFt": ((0, 0, -1), (1, 0, 0), (0, 1, 0)),
    "SkyboxLf": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),
    "SkyboxBk": ((0, 0, 1), (-1, 0, 0), (0, 1, 0)),
    "SkyboxRt": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)),
    "SkyboxUp": ((0, 1, 0), (0, 0, -1), (1, 0, 0)),
    "SkyboxDn": ((0, -1, 0), (0, 0, -1), (-1, 0, 0)),
}
ORDER = ["SkyboxBk", "SkyboxDn", "SkyboxFt", "SkyboxLf", "SkyboxRt", "SkyboxUp"]


def hexc(h: str) -> np.ndarray:
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], float)


# ── Зоны ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
# stops — (угол над горизонтом, °; цвет кадра). below — цвет низа (дымка зоны), к нему небо уходит за 10° под горизонтом.
ZONES: dict[int, dict] = {
    # §1.6: голубое небо; замер f0124 (камера: наклон −3.1°, FOV 70) — 11…31°; у горизонта 69C3E1–7CC7E8.
    1: dict(
        stops=[
            (0, "7AC8E6"),
            (6, "6CC8E9"),
            (11, "63CBEB"),
            (13, "58C5EB"),
            (15, "4ABEEA"),
            (17, "3CB6EB"),
            (19, "30ADE8"),
            (21, "25A2E5"),
            (23, "1C96E1"),
            (25, "128CDB"),
            (27, "0980D6"),
            (29, "0576CF"),
            (31, "006BC9"),
            (40, "0061C1"),
            (60, "0058B8"),
            (90, "0052B0"),
        ],
        below="69C3E1",
    ),
    # §2.6: тёплая дымка без облаков; замер f0296 (наклон +0.5°, FOV 61) — 11…31°; у горизонта F9BC64. Засветку
    # центра видео (F7E880) не повторяем (§0.3).
    2: dict(
        stops=[
            (0, "F9BC64"),
            (11, "F6BB64"),
            (13, "F4BE64"),
            (15, "F1BF65"),
            (17, "EDC164"),
            (19, "E8BF65"),
            (21, "E3BE66"),
            (23, "DEBA67"),
            (25, "D8B368"),
            (27, "D2AC64"),
            (29, "CBA462"),
            (31, "C69D60"),
            (40, "BE955B"),
            (60, "B48B57"),
            (90, "AF8655"),
        ],
        below="F9BC64",
        # D87 п.5 (Studio 2026-12-05): насыщенность зоны 0.3 гасит синий неба — в кадре DFA94F против D6B166
        gain=(0.96, 1.03, 1.22),
    ),
    # §3.6: синее небо, у горизонта сиренево-серое; замер f0450 (поворот 45° вправо, наклон +10°, FOV 70) — 2…44°,
    # без виньетки левого верхнего угла.
    3: dict(
        stops=[
            (0, "72648E"),
            (5, "6C6E96"),
            (9, "5A7597"),
            (11, "5079A0"),
            (13, "4586B0"),
            (15, "3D89B5"),
            (17, "3483B9"),
            (19, "297DB1"),
            (21, "2379B8"),
            (23, "1C79BF"),
            (25, "1777C2"),
            (27, "0F72C1"),
            (29, "0869C0"),
            (31, "0260BD"),
            (33, "0059B9"),
            (36, "0053B8"),
            (43, "0050C4"),
            (60, "004AB8"),
            (90, "0044AC"),
        ],
        below="74516B",
        # калибровка в Studio (2026-12-05): небо в кадре голубее f0450 — медиана 0057B6 против 0051A8
        gain=(1.0, 0.93, 0.92),
    ),
    # §4.6: фиолетовая ночь. Просветы между облаками (замер f0185, поворот 43° влево, наклон +10°, FOV 67): у горизонта
    # фиолетовее (3A2CB0 / 572B90), середина синяя 404DC3, к зениту — тёмное индиго ночи.
    4: dict(
        stops=[
            (0, "572B90"),
            (5, "4A2CA6"),
            (10, "3A2CB0"),
            (16, "3945C2"),
            (22, "404DC3"),
            (30, "3A47BC"),
            (45, "3039A8"),
            (65, "272C90"),
            (90, "201F78"),
        ],
        below="5A2CA0",
        # светлая дымка у горизонта в конце каньона (−Z): f0185 — 8458C7 при просвете ≈ 5D3BB9
        glow=dict(yaw=-9, el=8, sigma=16, color="8E66CC", strength=0.4, top=30),
        clouds=dict(
            seed=76,  # из 80 зёрен — лучшее совпадение пятен облаков с кадром f0185 (80 % пикселей неба)
            scale=2.4,
            warp=0.45,  # искажение шума — рваные мягкие края, как в кадре
            # доля неба под облаками по углу над горизонтом: замер f0185 (низ 10–14° — полоса облаков, 16–26° —
            # просветы, 28–38° — сплошь облака); выше кадра — реже, к зениту просветы со звёздами
            cover=[(0, 0.1), (5, 0.18), (10, 0.24), (14, 0.26), (17, 0.24), (25, 0.28), (29, 0.6), (35, 0.62), (40, 0.5), (50, 0.44), (70, 0.38), (90, 0.34)],
            soft=0.3,
            alpha=0.9,
            # дизайнер (лист 2026-12-05): небо менее розовое — цвета облаков по замеру f0185 (облака 735CD8 / 7756A9,
            # светлые A385D4); было 6450AA / 8C6CC0 / B08CD6 — в кадре R +36…+48
            shadow="5A4AB0",
            mid="7660C8",
            light="A385D4",
        ),
        stars=dict(seed=41, count=1400, minEl=28, fullEl=50, color="DCD6FF", strength=(0.18, 0.6)),
        # D82 п.2 (калибровка в Studio, 2026-12-04): после цветокоррекции зоны 4 (TintColor, Retro) небо в кадре темнее
        # f0185 — медиана неба 5244AE против 6955C1; множитель по каналам возвращает замеренный цвет
        gain=(1.29, 1.25, 1.11),
    ),
    # C06 «конфетный каньон» (zone5/SPEC §5.1): розово-сиреневый градиент; у горизонта — цвет дымки EBB2EC. Облака —
    # облака Terrain (профиль ZoneAtmosphere), как у зон 1 и 3. Углы — оценка.
    5: dict(
        stops=[(0, "EBB2EC"), (8, "C9A3E1"), (16, "D49BCF"), (24, "CC8BC1"), (34, "C88DBC"), (50, "C187B4"), (90, "C187B4")],
        below="EBB2EC",
        gain=(1.0, 1.14, 1.0),  # D87 п.5 (Studio): небо в кадре CC7CBE против CB8EC0
    ),
    # C04 «пляж» (zone6/SPEC §5.1): голубое небо без облаков, у горизонта 478CB5 (подсвечено полом — проверить рендером).
    6: dict(
        stops=[
            (0, "478CB5"), (11, "3B95C0"), (15, "2895BC"), (19, "1A92C2"), (23, "0C87C5"),
            (27, "007AC4"), (31, "006BBE"), (40, "005FB9"), (60, "0054B1"), (90, "0049A8"),
        ],
        below="478CB5",
        gain=(1.0, 0.74, 0.68),  # D87 п.5 (Studio): небо в кадре 0076D0 против 00549B (r0205, 30–38° над горизонтом)
    ),
    # C02 «подсолнухи» (zone7/SPEC §5.1): 12 тонов от горизонта к зениту, углы распределены равномерно (не замерены);
    # крупные светлые облака — облака Terrain (профиль).
    7: dict(
        stops=[
            (0, "6187B1"), (4, "598CB7"), (8, "488BBB"), (12, "398ABF"), (17, "2981BC"), (22, "1D77BA"),
            (28, "126DB6"), (35, "0C63B0"), (45, "045AAC"), (60, "0554A6"), (75, "00499F"), (90, "004799"),
        ],
        below="6187B1",
        gain=(0.5, 0.82, 1.02),  # D87 п.5: просвет 2F69D5 против 0151A1; 2026-12-05 (солнечнее): верх 004C85 против 004BAA
    ),
    # C14 «кристальная ночь» (zone8/SPEC §5.1): чистое небо 2F5BBE, у горизонта 2F3CBC, дымка 262DB4, сиреневые облака
    # 5E5DB5 / BA9FDE в верхней трети — нарисованы на гранях (как у зоны 4); стоп 90° и дымка в конце каньона — оценка.
    8: dict(
        stops=[(0, "262DB4"), (8, "2F3CBC"), (20, "2F5BBE"), (40, "5E5DB5"), (65, "5E5DB5"), (90, "4A4AA8")],
        below="262DB4",
        glow=dict(yaw=-9, el=6, sigma=16, color="262DB4", strength=0.35, top=25),
        clouds=dict(
            seed=88,
            scale=2.4,
            warp=0.45,
            cover=[(0, 0.1), (15, 0.3), (30, 0.55), (45, 0.6), (90, 0.45)],
            soft=0.3,
            alpha=0.9,
            shadow="5E5DB5",
            mid="9A82D2",
            light="BA9FDE",
        ),
        gain=(0.65, 0.85, 0.95),  # D87 п.5 (Studio): ночь темнее — небо в кадре 8971D4 против 545FCA (f0487)
    ),
    # C08 «осень» (zone9/SPEC §5.1): три тона (у горизонта зеленее 407081, выше 125E91, верх 003D80); углы — оценка по
    # p0363; ниже горизонта — рыжая дымка конца каньона.
    9: dict(
        stops=[(0, "407081"), (13, "407081"), (22, "125E91"), (40, "003D80"), (90, "003D80")],
        below="8A5149",
        gain=(0.9, 1.15, 1.28),  # 2026-12-05 (Studio, p0363): небо в кадре 003E7A против 0048A0
    ),
    # C16 «тёмный мох» (zone10/SPEC §5.1): ряд кадра 436845 / 486E4A / 4E7754 / 588463 / 568365, ниже — к дали 2B6B60;
    # облаков, солнца и звёзд нет (≈ 8.1 px на градус кадра f0520).
    10: dict(
        stops=[
            (0, "2B6B60"), (12, "568365"), (16, "568365"), (20, "588463"), (25, "4E7754"),
            (30, "486E4A"), (35, "436845"), (60, "436845"), (90, "436845"),
        ],
        below="2B6B60",
    ),
    # C13 «коралловый риф» (zone11/SPEC §5.1): голубое небо без облаков и планеты; выше 35° не видно — чуть темнее.
    11: dict(
        stops=[
            (0, "58C8F9"), (13, "3BCAF5"), (18, "2ABDF1"), (21, "1EB5ED"), (23, "13A9E8"),
            (25, "0B9AE1"), (27, "008EDC"), (30, "0082D6"), (32, "0076CF"), (33, "006CC7"),
            (35, "0063C0"), (60, "0060BC"), (90, "005CB6"),
        ],
        below="58C8F9",
    ),
    # C15 «кристальная глубина» (zone12/SPEC §5.1): пещера, от дымки 007495 к 005C96 вверху; шаг ≈ 3° — допущение
    # (цвета даны через 30 px кадра r0503).
    12: dict(
        stops=[
            (0, "007495"), (3, "45BDBE"), (6, "39BABB"), (9, "28B2B6"), (12, "17A5B1"),
            (15, "0796AC"), (18, "0084A5"), (21, "00719D"), (24, "005C96"), (90, "005C96"),
        ],
        below="007495",
        gain=(1.0, 1.35, 1.1),  # 2026-12-05 (Studio, r0503): небо в кадре 005396 против 0087A6
    ),
}


# ── Геометрия ────────────────────────────────────────────────────────────────────────────────────────────────────────


def face_dirs(face: str, n: int = SIZE) -> np.ndarray:
    """Единичные направления центров пикселей грани (n × n × 3), строка 0 — верх картинки."""
    F, R, U = (np.array(v, float) for v in FACES[face])
    t = (np.arange(n) + 0.5) / n * 2 - 1
    a, b = np.meshgrid(t, -t)
    d = F[None, None, :] + a[..., None] * R[None, None, :] + b[..., None] * U[None, None, :]
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def project(d: np.ndarray, face: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Направления → (a, b, видно ли на грани): обратная к face_dirs."""
    F, R, U = (np.array(v, float) for v in FACES[face])
    f = d @ F
    ok = f > 1e-6
    fs = np.where(ok, f, 1)
    a = (d @ R) / fs
    b = (d @ U) / fs
    return a, b, ok & (np.abs(a) <= 1) & (np.abs(b) <= 1)


def elevation(d: np.ndarray) -> np.ndarray:
    return np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1)))


def dir_of(yaw: float, el: float) -> np.ndarray:
    """Направление по углу вправо от −Z (yaw) и над горизонтом (el), как в кадрах сравнения."""
    y, e = math.radians(yaw), math.radians(el)
    return np.array([math.sin(y) * math.cos(e), math.sin(e), -math.cos(y) * math.cos(e)])


# ── Шум ──────────────────────────────────────────────────────────────────────────────────────────────────────────────


def _hash(ix: np.ndarray, iy: np.ndarray, seed: int) -> np.ndarray:
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return h.astype(np.float64) / 4294967295.0


def value_noise(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
    uy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    v00 = _hash(ix, iy, seed)
    v10 = _hash(ix + 1, iy, seed)
    v01 = _hash(ix, iy + 1, seed)
    v11 = _hash(ix + 1, iy + 1, seed)
    return (v00 * (1 - ux) + v10 * ux) * (1 - uy) + (v01 * (1 - ux) + v11 * ux) * uy


def fbm(x: np.ndarray, y: np.ndarray, seed: int, octaves: int = 5) -> np.ndarray:
    total, amp, norm = np.zeros_like(x), 1.0, 0.0
    for o in range(octaves):
        f = 2.0**o
        # поворот каждой октавы — без сетки по осям
        c, s = math.cos(o * 0.7), math.sin(o * 0.7)
        total += amp * value_noise((x * c - y * s) * f + o * 17.3, (x * s + y * c) * f - o * 9.1, seed + o * 101)
        norm += amp
        amp *= 0.5
    return total / norm


def smoothstep(e0, e1, x: np.ndarray) -> np.ndarray:
    span = np.asarray(e1 - e0, float)
    span = np.where(np.abs(span) < 1e-6, 1e-6, span)  # края совпали (нет облаков) — ступенька без деления на 0
    t = np.clip((x - e0) / span, 0, 1)
    return t * t * (3 - 2 * t)


def interp(points: list[tuple[float, float]], x: np.ndarray) -> np.ndarray:
    xs = np.array([p[0] for p in points], float)
    ys = np.array([p[1] for p in points], float)
    return np.interp(x, xs, ys)


# ── Небо ─────────────────────────────────────────────────────────────────────────────────────────────────────────────


def gradient(cfg: dict, el: np.ndarray) -> np.ndarray:
    stops = cfg["stops"]
    xs = np.array([s[0] for s in stops], float)
    cols = np.array([hexc(s[1]) for s in stops])
    out = np.stack([np.interp(np.maximum(el, 0), xs, cols[:, k]) for k in range(3)], -1)
    # под горизонтом — к цвету дымки за 10°
    below = hexc(cfg["below"])
    t = smoothstep(0, -10, el)[..., None]
    return out * (1 - t) + below * t


def cloud_plane(d: np.ndarray, scale: float) -> tuple[np.ndarray, np.ndarray]:
    """Точка на плоскости облаков над головой: перспектива слоя (к горизонту облака мельче и сплющены)."""
    k = scale / (np.maximum(d[..., 1], 0) + 0.12)
    return d[..., 0] * k, d[..., 2] * k


def cloud_noise(c: dict, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    w = c.get("warp", 0)
    if w:
        x, y = x + w * (fbm(x + 13.1, y - 7.7, c["seed"] + 3, 4) - 0.5), y + w * (fbm(x - 5.3, y + 21.4, c["seed"] + 5, 4) - 0.5)
    return fbm(x, y, c["seed"])


def cloud_layer(cfg: dict, d: np.ndarray, el: np.ndarray, cdf: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Цвет и непрозрачность нарисованных облаков. cdf — отсортированная выборка шума (перевод в долю неба)."""
    c = cfg["clouds"]
    x, y = cloud_plane(d, c["scale"])
    n = cloud_noise(c, x, y)
    p = np.searchsorted(cdf, n) / len(cdf)  # доля неба с шумом ниже — ровно «под облаками cover»
    cover = interp(c["cover"], el)
    alpha = smoothstep(1 - cover - c["soft"], 1 - cover + c["soft"], p) * c["alpha"] * smoothstep(-1, 3, el)
    # объём: светлее середина облака и сторона к дымке у горизонта, тень — по второму шуму
    body = smoothstep(1 - cover, 1.0, p)
    shade = fbm(x * 1.7 + 40, y * 1.7 - 25, c["seed"] + 7, octaves=4)
    t = np.clip(0.3 + 0.4 * body + 1.1 * (shade - 0.5), 0, 1)[..., None]
    shadow, mid, light = hexc(c["shadow"]), hexc(c["mid"]), hexc(c["light"])
    col = np.where(t < 0.5, shadow + (mid - shadow) * (t / 0.5), mid + (light - mid) * ((t - 0.5) / 0.5))
    # у горизонта облака тонут в дымке
    haze = smoothstep(16, 0, el)[..., None] * 0.7
    col = col * (1 - haze) + hexc(cfg["below"]) * haze
    return col, alpha


def glow_layer(cfg: dict, d: np.ndarray, el: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    g = cfg["glow"]
    ang = np.degrees(np.arccos(np.clip(d @ dir_of(g["yaw"], g["el"]), -1, 1)))
    s = g["strength"] * np.exp(-((ang / g["sigma"]) ** 2)) * smoothstep(g["top"], 0, el) * smoothstep(-8, 0, el)
    return hexc(g["color"]), s


def star_dirs(cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    s = cfg["stars"]
    rng = np.random.default_rng(s["seed"])
    v = rng.normal(size=(s["count"] * 3, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    el = np.degrees(np.arcsin(v[:, 1]))
    v = v[el > s["minEl"]][: s["count"]]
    el = np.degrees(np.arcsin(v[:, 1]))
    lo, hi = s["strength"]
    k = rng.uniform(lo, hi, len(v)) * smoothstep(s["minEl"], s["fullEl"], el)
    return v, k


def star_layer(cfg: dict, face: str, n: int) -> np.ndarray:
    """Яркость звёзд на грани (n × n): каждая звезда — мягкая точка σ 0.75 пикселя; у края — на обеих гранях."""
    out = np.zeros((n, n))
    v, k = star_dirs(cfg)
    a, b, ok = project(v, face)
    px = (a + 1) / 2 * n - 0.5
    py = (1 - b) / 2 * n - 0.5
    for x, y, s, good in zip(px, py, k, ok):
        if not good:
            continue
        x0, y0 = int(round(x)), int(round(y))
        for yy in range(y0 - 2, y0 + 3):
            for xx in range(x0 - 2, x0 + 3):
                if 0 <= xx < n and 0 <= yy < n:
                    out[yy, xx] += s * math.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * 0.75**2))
    return np.clip(out, 0, 1)


def noise_cdf(cfg: dict) -> np.ndarray | None:
    if "clouds" not in cfg:
        return None
    rng = np.random.default_rng(7)
    v = rng.normal(size=(200000, 3))
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    v = v[v[:, 1] > 0.05]
    x, y = cloud_plane(v, cfg["clouds"]["scale"])
    return np.sort(cloud_noise(cfg["clouds"], x, y))


def render_face(cfg: dict, face: str, n: int = SIZE, cdf: np.ndarray | None = None, dither: bool = True) -> np.ndarray:
    d = face_dirs(face, n)
    el = elevation(d)
    col = gradient(cfg, el)
    if "glow" in cfg:
        gc, s = glow_layer(cfg, d, el)
        col = col * (1 - s[..., None]) + gc * s[..., None]
    if "stars" in cfg:
        st = star_layer(cfg, face, n)[..., None]
        col = col * (1 - st) + hexc(cfg["stars"]["color"]) * st
    if "clouds" in cfg:
        cc, ca = cloud_layer(cfg, d, el, cdf if cdf is not None else noise_cdf(cfg))
        col = col * (1 - ca[..., None]) + cc * ca[..., None]
    if "gain" in cfg:
        col = col * np.array(cfg["gain"], float)
    if dither:  # против полос в плавном градиенте
        rng = np.random.default_rng(ORDER.index(face) + 1)
        col = col + rng.uniform(-0.5, 0.5, col.shape)
    return np.clip(np.round(col), 0, 255).astype(np.uint8)


def render_zone(zone: int, n: int = SIZE) -> dict[str, np.ndarray]:
    cfg = ZONES[zone]
    cdf = noise_cdf(cfg)
    return {face: render_face(cfg, face, n, cdf) for face in ORDER}


# ── Проверки ─────────────────────────────────────────────────────────────────────────────────────────────────────────


def sample_cube(faces: dict[str, np.ndarray], d: np.ndarray) -> np.ndarray:
    """Цвет куба граней по направлениям d (ближайший пиксель): для панорамы и проверки раскладки."""
    out = np.zeros(d.shape[:-1] + (3,))
    done = np.zeros(d.shape[:-1], bool)
    for face, img in faces.items():
        n = img.shape[0]
        a, b, ok = project(d, face)
        ok &= ~done
        x = np.clip(((a + 1) / 2 * n).astype(int), 0, n - 1)
        y = np.clip(((1 - b) / 2 * n).astype(int), 0, n - 1)
        out[ok] = img[y[ok], x[ok], :3]
        done |= ok
    return out.astype(np.uint8)


def panorama(faces: dict[str, np.ndarray], w: int = 2048, h: int = 1024) -> np.ndarray:
    """Панорама: по горизонтали — поворот вправо от −Z (центр — Ft), по вертикали — от зенита к надиру."""
    yaw = (np.arange(w) + 0.5) / w * 360 - 180
    el = 90 - (np.arange(h) + 0.5) / h * 180
    Y, E = np.meshgrid(np.radians(yaw), np.radians(el))
    d = np.stack([np.sin(Y) * np.cos(E), np.sin(E), -np.cos(Y) * np.cos(E)], -1)
    return sample_cube(faces, d)


def cross(faces: dict[str, np.ndarray], n: int = 256) -> Image.Image:
    """Развёртка-крест в порядке Roblox: ряд Rt Ft Lf Bk (поворот вправо), Up над Ft, Dn под Ft — так, как грани
    лежат вокруг Ft (Up и Dn повёрнуты к Ft своим правым краем, поэтому в кресте они повёрнуты на 90°)."""
    sheet = Image.new("RGB", (n * 4, n * 3), (40, 40, 40))
    small = {f: Image.fromarray(img).resize((n, n), Image.LANCZOS) for f, img in faces.items()}
    for i, f in enumerate(["SkyboxRt", "SkyboxFt", "SkyboxLf", "SkyboxBk"]):
        sheet.paste(small[f], (i * n, n))
    # Up: правый край прилегает к верху Ft → поворот на 90° против часовой ставит его вниз
    sheet.paste(small["SkyboxUp"].rotate(90), (n, 0))
    # Dn: правый край прилегает к низу Ft → поворот на 90° по часовой ставит его вверх
    sheet.paste(small["SkyboxDn"].rotate(-90), (n, n * 2))
    return sheet


def seams(faces: dict[str, np.ndarray]) -> float:
    """Наибольшая средняя разница соседних краёв (из 255) по 12 рёбрам куба, по раскладке выше."""
    f = {k: v.astype(float) for k, v in faces.items()}

    def col(a, side):
        return {"L": a[:, 0], "R": a[:, -1], "T": a[0, :], "B": a[-1, :]}[side]

    pairs = [
        ("SkyboxFt", "R", "SkyboxLf", "L", False),
        ("SkyboxLf", "R", "SkyboxBk", "L", False),
        ("SkyboxBk", "R", "SkyboxRt", "L", False),
        ("SkyboxRt", "R", "SkyboxFt", "L", False),
        ("SkyboxUp", "L", "SkyboxBk", "T", False),
        ("SkyboxUp", "R", "SkyboxFt", "T", True),
        ("SkyboxUp", "T", "SkyboxLf", "T", True),
        ("SkyboxUp", "B", "SkyboxRt", "T", False),
        ("SkyboxDn", "L", "SkyboxBk", "B", True),
        ("SkyboxDn", "R", "SkyboxFt", "B", False),
        ("SkyboxDn", "T", "SkyboxRt", "B", False),
        ("SkyboxDn", "B", "SkyboxLf", "B", True),
    ]
    worst = 0.0
    for a, sa, b, sb, rev in pairs:
        ea, eb = col(f[a], sa), col(f[b], sb)
        if rev:
            eb = eb[::-1]
        worst = max(worst, float(np.abs(ea - eb).mean()))
    return worst


def verify_default(folder: str) -> None:
    """Родное небо Roblox (из установленного Studio) → швы по раскладке и панорама: проверка самой раскладки."""
    base = os.path.expandvars(r"%LOCALAPPDATA%\Roblox\Versions")
    found = sorted(glob.glob(os.path.join(base, "*", "PlatformContent", "pc", "textures", "sky", "sky512_ft.tex")))
    if not found:
        sys.exit("родное небо Roblox не найдено")
    d = os.path.dirname(found[-1])
    names = {"SkyboxBk": "bk", "SkyboxDn": "dn", "SkyboxFt": "ft", "SkyboxLf": "lf", "SkyboxRt": "rt", "SkyboxUp": "up"}
    faces = {k: np.asarray(Image.open(os.path.join(d, f"sky512_{v}.tex")).convert("RGB")) for k, v in names.items()}
    print(f"родное небо: наибольший шов {seams(faces):.2f} из 255 (раскладка верна, если < 2)")
    os.makedirs(folder, exist_ok=True)
    Image.fromarray(panorama(faces)).save(os.path.join(folder, "default_panorama.png"))
    cross(faces).save(os.path.join(folder, "default_cross.png"))


# Камеры кадров сравнения (§1.8, §2.8, §3.8, §4.8): поворот вправо от −Z, наклон вверх, вертикальный FOV; кадр видео.
CAMERAS = {
    1: dict(yaw=0, pitch=-3.1, fov=70, frame="f0124_t04.133.jpg"),
    2: dict(yaw=0, pitch=0.5, fov=61, frame="f0296_t09.867.jpg"),
    3: dict(yaw=45, pitch=10, fov=70, frame="f0450_t15.000.jpg"),
    4: dict(yaw=-43, pitch=10, fov=67, frame="f0185_t06.167.jpg"),
    # зоны 5–8: камеры тем World/CanyonZones/Zone<N> (там yaw — влево, здесь — вправо)
    5: dict(yaw=0, pitch=0.2, fov=61, frame="f0328_t10.933.jpg"),
    6: dict(yaw=43, pitch=10, fov=67, frame="f0205_t06.833.jpg"),
    7: dict(yaw=44, pitch=10.4, fov=70, frame="f0149_t04.967.jpg"),
    8: dict(yaw=-41.6, pitch=9.6, fov=65, frame="f0487_t16.233.jpg"),
}
FRAMES = os.path.join(os.path.dirname(ROOT), "snatch-it-review", "work", "levels_video", "frames")


def camera_view(faces: dict[str, np.ndarray], yaw: float, pitch: float, fov: float, w: int = 1024, h: int = 576):
    """Небо одной зоны глазами камеры кадра сравнения (без стен — только куб граней)."""
    f = (h / 2) / math.tan(math.radians(fov) / 2)
    xs, ys = np.meshgrid(np.arange(w) + 0.5 - w / 2, np.arange(h) + 0.5 - h / 2)
    d = np.stack([xs, -ys, -np.full_like(xs, f)], -1)
    p, a = math.radians(pitch), math.radians(yaw)
    y2 = d[..., 1] * math.cos(p) - d[..., 2] * math.sin(p)
    z2 = d[..., 1] * math.sin(p) + d[..., 2] * math.cos(p)
    x3 = d[..., 0] * math.cos(a) - z2 * math.sin(a)
    z3 = d[..., 0] * math.sin(a) + z2 * math.cos(a)
    v = np.stack([x3, y2, z3], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    return sample_cube(faces, v)


def check_zone(zone: int, faces: dict[str, np.ndarray], folder: str) -> None:
    os.makedirs(folder, exist_ok=True)
    print(f"зона {zone}: наибольший шов {seams(faces):.2f} из 255")
    cross(faces).save(os.path.join(folder, f"zone{zone}_cross.png"))
    Image.fromarray(panorama(faces)).save(os.path.join(folder, f"zone{zone}_panorama.png"))
    cam = CAMERAS.get(zone)
    if cam is None:  # кадр сравнения задан только у зон 1–4
        return
    view = Image.fromarray(camera_view(faces, cam["yaw"], cam["pitch"], cam["fov"]))
    sheet = Image.new("RGB", (1024, 576 * 2))
    frame = os.path.join(FRAMES, cam["frame"])
    if os.path.isfile(frame):
        sheet.paste(Image.open(frame).convert("RGB").resize((1024, 576)), (0, 0))
    sheet.paste(view, (0, 576))
    sheet.save(os.path.join(folder, f"zone{zone}_camera.png"))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # русский вывод в консоли Windows
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("zones", nargs="*", type=int, help="зоны (по умолчанию все из ZONES)")
    ap.add_argument("--check", metavar="DIR", help="развёртки, панорамы и швы в папку DIR")
    ap.add_argument("--verify-default", metavar="DIR", help="проверить раскладку на родном небе Roblox")
    ap.add_argument("--size", type=int, default=SIZE)
    args = ap.parse_args()
    if args.verify_default:
        verify_default(args.verify_default)
        if not args.zones:
            return
    for zone in args.zones or sorted(ZONES):
        faces = render_zone(zone, args.size)
        folder = os.path.join(OUT, f"zone{zone}")
        os.makedirs(folder, exist_ok=True)
        for face, img in faces.items():
            Image.fromarray(img).save(os.path.join(folder, f"z{zone}_{face}.png"), optimize=True)
        print(f"зона {zone}: {folder}")
        if args.check:
            check_zone(zone, faces, args.check)


if __name__ == "__main__":
    main()
