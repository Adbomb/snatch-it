"""Готовая сборка Сфинкса в файле .blend: use(Q, файл) подменяет сборку Q.Sphinx — первый раз строит и сохраняет, дальше читает за секунды."""

import json
import os
import time
import types

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def use(Q, cache, draft=False):
    """Q — модуль sphinx2_poses; draft — без красок и чистки граней. Файл обновляется, когда новее модули sphinx2 (кроме поз, камеры, запекания и роликов)."""
    made_by = [f for f in os.listdir(HERE) if f.startswith("sphinx2") and f.endswith(".py") and not any(q in f for q in ("poses", "flex", "export", "motion"))]
    new = max(os.path.getmtime(os.path.join(HERE, f)) for f in made_by)
    built = Q.Sphinx.__init__

    def read(self, col):
        with bpy.data.libraries.load(cache) as (_, there):
            there.objects = ["SphinxFast"]
        self.obj = there.objects[0]
        col.objects.link(self.obj)
        me, d = self.obj.data, json.loads(self.obj["d"])
        self.art = types.SimpleNamespace(face_groups=d["groups"], colors=d["colors"], materials=list(me.materials))
        self.rest, self.of = [v.co.copy() for v in me.vertices], {}
        for f, part in zip(me.polygons, self.art.face_groups):
            for k in f.vertices:
                self.of.setdefault(part, set()).add(k)

    def init(self, col):
        t = time.time()
        if os.path.exists(cache) and os.path.getmtime(cache) > new:
            read(self, col)
        else:
            if draft:
                self.art = Q.F.build()
                self.obj = self.art.build(col)
                for m in self.art.materials:
                    m.use_nodes = False
            else:
                built(self, col)
            self.obj.name = "SphinxFast"
            self.obj["d"] = json.dumps({"groups": list(self.art.face_groups), "colors": {k: [v[0]] for k, v in self.art.colors.items()}})
            bpy.data.libraries.write(cache, {self.obj}, fake_user=True)
            if draft:
                bpy.data.objects.remove(self.obj)
                read(self, col)
        print("SPHINX_READY", round(time.time() - t, 1))

    Q.Sphinx.__init__ = init
