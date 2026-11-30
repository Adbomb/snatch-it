"""Слабые звуки (дизайнер 2026-11-30): сначала — ближайшие к эталонам звуки библиотеки Roblox (ProSoundEffects и др.),
если ближе нет — новые варианты ElevenLabs (scripts/audio/sfx_prompts.json, по 8).

Кандидаты библиотеки записаны в Studio одной записью по расписанию (PLAN: Asset ID, начало в записи, длина);
запись — первый аргумент (MP4 video_capture). Отрезки → snatch-it-tools\\refs\\libweak\\<id>.wav, затем, как в
pick_roblox.py: Audiobox (PQ, CE) и CLAP «звук к звуку» — среднее трёх лучших совпадений с эталонами класса роли
(scripts/audio/roblox_style.json). Звук библиотеки берётся, если он ближе лучшего нашего на 0.02 и больше.
Оговорка: кандидаты и эталоны библиотеки прошли один тракт записи Studio, наши варианты — чистые файлы; это может чуть
завышать близость библиотеки.
Выход — scripts/audio/library_weak.json и сводка в консоль.
Запуск (окружение инструментов): python scripts/audio/pick_library_weak.py <запись.mp4>
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import autocheck  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REFS = r"C:\Users\uzhgb\snatch-it-tools\refs"
OUT_DIR = os.path.join(REFS, "libweak")
PICK = json.load(open(os.path.join(ROOT, "scripts", "audio", "roblox_pick.json"), encoding="utf-8"))
STYLE = json.load(open(os.path.join(ROOT, "scripts", "audio", "roblox_style.json"), encoding="utf-8"))

# запись 2026-11-30: (Asset ID, начало по расписанию, с; длина, с; название ProSoundEffects)
PLAN = [
    (9116384485, 1.015, 3.18, "Magic Burst 1"), (9113455345, 4.797, 2.02, "Blast Deflector 2"),
    (9116887596, 7.414, 2.05, "Metal Tank Impact 1"), (9113980319, 10.064, 3.12, "Giant Crab Monster Roar Growl 1"),
    (9113980644, 13.798, 0.11, "Giant Crab Monster Roar Growl 4"), (9120931679, 15.415, 0.32, "Wood Paddle Impacts 6"),
    (9113431706, 17.030, 2.80, "Bicycle Tire Impact Metal Dumpster 4"),
    (9125647550, 20.431, 1.82, "Magic Zoom In And Stop Comic Squeal 8"), (9120079072, 22.847, 1.14, "Tire Swerve 1"),
    (9113597285, 24.598, 1.49, "Brush Scrub Wood Floor 5"), (9113594806, 26.697, 1.28, "Brush Scrub Wood 2"),
]
# слабая роль → кандидаты библиотеки (у гула луча кандидатов-партнёров не нашлось)
ROLES = {
    "BossLandR": [9116384485, 9113455345, 9116887596], "GrowlR": [9113980319, 9113980644],
    "LandR": [9120931679, 9113431706], "SkidR": [9125647550, 9120079072], "ScratchR": [9113597285, 9113594806],
    "BeamR": [],
}


def cut(video):
    os.makedirs(OUT_DIR, exist_ok=True)
    _, _, x, _ = autocheck.decode(video)
    sr = autocheck.SR
    first = int(np.argmax(np.abs(x) > 0.02)) / sr
    off = first - PLAN[0][1]
    files = {}
    for aid, at, length, _ in PLAN:
        a = int((off + at) * sr)
        b = a + int((max(length, 0.3) + 0.15) * sr)
        path = os.path.join(OUT_DIR, f"{aid}.wav")
        sf.write(path, x[a:b], sr)
        files[aid] = path
    return files


def main():
    files = cut(sys.argv[1])
    refs = json.load(open(os.path.join(REFS, "refs.json"), encoding="utf-8"))
    names = {aid: n for aid, _, _, n in PLAN}
    cand = list(files.values())
    class_refs = {}
    for role in ROLES:
        cls = STYLE["classes"][role]
        class_refs[role] = [os.path.join(REFS, r["file"]) for r in refs if r["class"] == cls]
    all_refs = sorted({f for fs in class_refs.values() for f in fs})
    aes = dict(zip(cand, ai_eval.aesthetics(cand)))
    model = ai_eval.clap_model(False)
    emb = dict(zip(cand + all_refs, ai_eval.audio_embed(model, cand + all_refs)))
    result = {}
    for role, ids in ROLES.items():
        ours = PICK[role]["best_ours"]

        def sim(f):
            s = sorted((float(emb[f] @ emb[r]) for r in class_refs[role]), reverse=True)
            return float(np.mean(s[:3])) if s else 0.0

        rows = [{"asset": aid, "name": names[aid], "sim": round(sim(files[aid]), 3), "PQ": aes[files[aid]]["PQ"],
                 "CE": aes[files[aid]]["CE"]} for aid in ids]
        best = max(rows, key=lambda r: r["sim"] + 0.02 * r["CE"]) if rows else None
        closer = best is not None and best["sim"] > ours["sim"] + 0.02
        result[role] = {"class": STYLE["classes"][role], "ours": ours, "library": rows, "best_library": best,
                        "use_library": closer}
        print(f"{role:10s} ours {ours['file']:18s} sim {ours['sim']:.3f}"
              + (f" | lib {best['name'][:34]:34s} sim {best['sim']:.3f} PQ {best['PQ']} CE {best['CE']}" if best else
                 " | библиотека: кандидатов нет")
              + ("  → БИБЛИОТЕКА" if closer else "  → новые варианты ElevenLabs"))
    with open(os.path.join(ROOT, "scripts", "audio", "library_weak.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
