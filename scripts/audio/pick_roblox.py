"""Выбор звуков в стиле симулятора Roblox (правка дизайнера 2026-11-29).

Для каждого звука из scripts/audio/roblox_style.json (имя → класс: pop, ding, whoosh, boom, jingle, sparkle):
- варианты ElevenLabs assets/audio/sfx_variants/<имя>_v<N>.mp3 оцениваются Audiobox Aesthetics (PQ, CE) и CLAP
  «звук к звуку»: близость к эталонам своего класса (snatch-it-tools\\refs, scripts/audio/cut_refs.py) — среднее трёх
  лучших совпадений;
- варианты ниже порогов (PQ, CE класса) отбрасываются;
- звуки библиотеки Roblox того же класса (эталоны из библиотеки, Asset ID в refs.json) оцениваются так же, но без
  сравнения с самим собой; если звук библиотеки ближе к эталонам, чем лучший наш, выбирается он (брать можно прямо в
  игру — лицензированная библиотека Roblox).
Выход — scripts/audio/roblox_pick.json: имя → {pick: файл или Asset ID, source, sim, PQ, CE, все варианты}.
Запуск (окружение инструментов): python scripts/audio/pick_roblox.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
from cut_refs import GROUPS  # noqa: E402
import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VAR = os.path.join(ROOT, "assets", "audio", "sfx_variants")
REFS = r"C:\Users\uzhgb\snatch-it-tools\refs"
STYLE = json.load(open(os.path.join(ROOT, "scripts", "audio", "roblox_style.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "scripts", "audio", "roblox_pick.json")
WEAK_PATH = os.path.join(ROOT, "scripts", "audio", "library_weak.json")
WEAK = json.load(open(WEAK_PATH, encoding="utf-8")) if os.path.exists(WEAK_PATH) else {}
# Звук библиотеки — только для подходящей по смыслу роли (Asset ID эталонов из refs.json)
ROLE_LIB = {
    "PopR": [9119668978], "DingR": [9126073001, 9126073318], "ClickR": [9126073001],
    "TaDaGoldR": [9040476898, 1840076509], "TaDaMythicR": [9045119921, 9045294353],
    "TaDaDiamondR": [1844278029, 1839881844], "BossTaDaR": [9047102381], "RevealBoomR": [1841488866],
}


def main():
    refs = json.load(open(os.path.join(REFS, "refs.json"), encoding="utf-8"))
    ref_files = [os.path.join(REFS, r["file"]) for r in refs]
    cands = {}
    for name in STYLE["classes"]:
        cands[name] = sorted(
            os.path.join(VAR, f) for f in os.listdir(VAR) if f.startswith(name + "_v") and f.endswith(".mp3")
        )
    all_files = [f for fs in cands.values() for f in fs]
    aes = dict(zip(all_files + ref_files, ai_eval.aesthetics(all_files + ref_files)))
    model = ai_eval.clap_model(False)
    emb = dict(zip(all_files + ref_files, ai_eval.audio_embed(model, all_files + ref_files)))
    th = STYLE["thresholds"]
    result = {}
    for name, cls in STYLE["classes"].items():
        class_refs = [os.path.join(REFS, r["file"]) for r in refs if r["class"] == cls]
        if not class_refs:
            class_refs = ref_files

        def group_of(f):
            base = os.path.basename(f)
            for g, items in GROUPS.items():
                if any(base.endswith("_" + it[0] + ".wav") for it in items):
                    return g
            return None

        def sim(f, skip_group=None):
            # эталоны той же записи Studio не учитываются (общий тракт записи завышает сходство)
            s = sorted((float(emb[f] @ emb[r]) for r in class_refs
                        if r != f and (skip_group is None or group_of(r) != skip_group)), reverse=True)
            return float(np.mean(s[:3])) if s else 0.0

        rows = []
        for f in cands[name]:
            a = aes[f]
            ok = a["PQ"] >= th["PQ"] and a["CE"] >= th["CE"][cls]
            rows.append({"file": os.path.basename(f), "sim": round(sim(f), 3), "PQ": a["PQ"], "CE": a["CE"], "ok": ok})
        lib = []
        for r in refs:
            if r.get("asset") in ROLE_LIB.get(name, []):
                f = os.path.join(REFS, r["file"])
                lib.append({"asset": r["asset"], "file": r["file"], "sim": round(sim(f, group_of(f)), 3),
                            "PQ": aes[f]["PQ"], "CE": aes[f]["CE"]})
        good = [x for x in rows if x["ok"]] or sorted(rows, key=lambda x: -(x["PQ"] + x["CE"]))[:1]
        best = max(good, key=lambda x: x["sim"] + 0.02 * x["CE"])
        best_lib = max(lib, key=lambda x: x["sim"] + 0.02 * x["CE"]) if lib else None
        use_lib = best_lib is not None and best_lib["sim"] > best["sim"] + 0.02
        result[name] = {
            "class": cls,
            "pick": best_lib["asset"] if use_lib else best["file"],
            "source": "Roblox library" if use_lib else "ElevenLabs",
            "best_ours": best,
            "best_library": best_lib,
            "variants": rows,
        }
        # слабые роли (дизайнер 2026-11-30): поиск в библиотеке — scripts/audio/pick_library_weak.py; звук берётся,
        # если он ближе лучшего нашего (с новыми вариантами) на 0.02 и больше и проходит порог PQ
        weak = WEAK.get(name, {}).get("best_library") if not use_lib else None
        if weak and weak["sim"] > best["sim"] + 0.02 and weak["PQ"] >= th["PQ"]:
            result[name].update({"pick": weak["asset"], "source": "Roblox library (поиск слабых ролей)",
                                 "best_library": weak, "volume_ref": f"libweak/{weak['asset']}.wav"})
            print(f"{'':14s} → БИБЛИОТЕКА (слабая роль): {weak['name']} sim {weak['sim']:.3f}")
        print(f"{name:14s} {cls:7s} ours {best['file']:22s} sim {best['sim']:.3f} PQ {best['PQ']:.2f} CE {best['CE']:.2f}"
              + (f" | lib {best_lib['file']} sim {best_lib['sim']:.3f}" if best_lib else "")
              + ("  → БИБЛИОТЕКА" if use_lib else ""))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
