"""Готовая сборка Крысиного короля в файле .blend: use(Q, файл) подменяет сборку Q.King — первый раз строит с красками и сохраняет, дальше
читает за секунды. Q — модуль ratking2_poses. Файл обновляется, когда новее модули ratking2 (кроме поз, показа и запекания)."""

import json
import os
import time
import types

import bpy

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = ("poses", "flex", "export", "show")


def use(Q, cache):
    new = max(os.path.getmtime(os.path.join(HERE, f)) for f in os.listdir(HERE) if f.startswith("ratking2") and f.endswith(".py") and not any(s in f for s in SKIP))
    built = Q.King.__init__

    def init(self, col):
        t = time.time()
        if os.path.exists(cache) and os.path.getmtime(cache) > new:
            with bpy.data.libraries.load(cache) as (_, there):
                there.objects = ["KingFast"]
            self.obj = there.objects[0]
            col.objects.link(self.obj)
            me, d = self.obj.data, json.loads(self.obj["d"])
            self.art = types.SimpleNamespace(face_groups=d["groups"], colors=d["colors"], materials=list(me.materials))
            self.rest, self.of = [v.co.copy() for v in me.vertices], {}
            for f, part in zip(me.polygons, self.art.face_groups):
                for k in f.vertices:
                    self.of.setdefault(part, set()).add(k)
        else:
            built(self, col)
            for img in bpy.data.images:  # картинка прядей лежит в файле целиком
                if img.has_data and not img.packed_file and img.source == "GENERATED":
                    img.pack()
            self.obj.name = "KingFast"
            self.obj["d"] = json.dumps({"groups": list(self.art.face_groups), "colors": {k: [v[0]] for k, v in self.art.colors.items()}})
            bpy.data.libraries.write(cache, {self.obj}, fake_user=True)
        print("KING_READY", round(time.time() - t, 1))

    Q.King.__init__ = init
