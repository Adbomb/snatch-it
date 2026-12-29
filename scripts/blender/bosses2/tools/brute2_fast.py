"""Кадры Барахольщика из готовой сборки: модель строится один раз и лежит в файле .blend, дальше кадр — секунды, а не минуты.

    bash tools/blend.sh tools/brute2_fast.py <папка кадров> <вид: draft | poses | sheet> "<кадры через ;>"

draft — черновики поз без красок (сборка ~5 с); poses — позы с красками (сборка ~2,5 мин, потом сразу); sheet — кадры в окнах листа.
Кадры поз — «поза:вид» или «поза:часть@угол@ширина» (`brute2_poses.py`), кадры листа — `brute2_flex.window`. Кэш — рядом с папкой кадров
(`brute2_draft.blend`, `brute2_full.blend`), обновляется сам, когда новее модули brute2 (кроме поз). Размер — PIX, проходы — SAMPLES.
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
out, mode, names = sys.argv[sys.argv.index("--") + 1 :][:3]
os.environ.setdefault("BRUTE_ONLY", "main,pack,junk,arml,armr,legs")
if mode == "sheet":
    os.environ["D107_VIEWS"] = names

import boss_parts2  # noqa: E402, F401 — чужой модуль ставит свой масштаб: до общих
import z4_stump_boss  # noqa: E402, F401

import brute2_cache as cache  # noqa: E402
import brute2_poses as Q  # noqa: E402

DRAFT = mode == "draft"
cache.use(Q, os.path.join(os.path.dirname(os.path.abspath(out)), "brute2_draft.blend" if DRAFT else "brute2_full.blend"), DRAFT)
os.makedirs(out, exist_ok=True)
if DRAFT:
    os.environ["FAST"] = "1"
if mode != "sheet":
    sys.argv = [*sys.argv[: sys.argv.index("--") + 1], out, names]
    Q.main()
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    where = bpy.data.collections.new("brute2")
    bpy.context.scene.collection.children.link(where)
    brute = Q.Brute(where)
    prev = Q.S.Preview(where)
    prev.scene.view_settings.exposure = -0.58
    Q.F.after = lambda *a: None  # краски уже в сборке
    Q.F.MODEL[:] = [None]
    Q.F.views(prev, brute.obj, out)
