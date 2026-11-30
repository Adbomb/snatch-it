"""Короткий список кандидатов для записи в Studio (задача владельца 2026-11-30: отсеять по длине и названию до записи).

Из scripts/audio/library_candidates.json: по каждому событию образца — TOP кандидатов по близости CLAP (текст к
тексту) названия к описанию звука образца + все звуки самого Roblox (игры часто берут его звуки интерфейса). Окно
длины LEN проверяется в Studio после загрузки (TimeLength): длина звука образца ±30 % плюс хвост файла TAIL.
Длины образца (огибающая 20 мс, scripts/audio/sample_events.py и ручной разбор): удар о землю — 2 щелчка по 0.04 с;
нарастание 2.1–2.5 с (обрывается раскрытием); раскрытие — два удара через 0.52 с и блёстки, всего 1.8 с.
Выход — scripts/audio/library_shortlist.json: событие → [{id, name, creator, sim}], LEN.
Запуск (окружение инструментов): python scripts/audio/library_shortlist.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai_eval  # noqa: E402
import numpy as np  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CANDS = json.load(open(os.path.join(ROOT, "scripts", "audio", "library_candidates.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "scripts", "audio", "library_shortlist.json")
TOP, ROBLOX_MAX, TAIL = 24, 10, 0.5

# событие: (описание звука образца для сравнения с названиями, длина звука образца мин–макс, с)
DESC = {
    "10_meter_step": ("short soft ui click blip tick pop", (0.04, 0.45)),
    "11_perfect": ("bright short success ding chime", (0.04, 0.3)),
    "12_power_plus": ("short power up reward bonus sound", (0.15, 0.25)),
    "13_throw": ("quick whoosh swoosh throw", (0.12, 0.2)),
    "14_flight_loop": ("wind rushing whoosh loop ticking", (3.0, 999.0)),
    "15_approach_tick": ("clock ticking loop", (3.0, 999.0)),
    "16_land": ("short sharp click thud impact landing", (0.04, 0.1)),
    "17_ding_letters": ("bright bell ding chime twinkle", (0.3, 0.45)),
    "18_riser": ("rising magic riser build up swell", (2.1, 2.5)),
    "19_reveal_hit": ("magic sparkle reveal hit shimmering burst", (1.6, 1.9)),
}


def window(lo, hi):
    if hi >= 999:
        return [lo, 600.0]
    return [round(lo * 0.7, 3), round(hi * 1.3 + TAIL, 3)]


def main():
    model = ai_eval.clap_model(False)
    out = {}
    for name, (text, (lo, hi)) in DESC.items():
        rows = CANDS.get(name, [])
        if not rows:
            continue
        # порциями по 32 (ai_eval.text_embed): 500 названий одним куском заняли 10 ГБ и повесили ПК (2026-11-30)
        t = ai_eval.text_embed(model, [text] + [r["name"] for r in rows])
        sims = t[1:] @ t[0]
        print(f"   память процесса {ai_eval.rss_gb():.1f} ГБ")
        ranked = sorted(zip(sims, rows), key=lambda p: -p[0])
        pick = [dict(r, sim=round(float(s), 3)) for s, r in ranked if r["creator"] != "Roblox"][:TOP]
        pick += [dict(r, sim=round(float(s), 3)) for s, r in ranked if r["creator"] == "Roblox"][:ROBLOX_MAX]
        out[name] = {"len": window(lo, hi), "candidates": pick}
        print(f"{name}: {len(pick)} (из {len(rows)}), окно {window(lo, hi)}")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    ids = {c["id"] for v in out.values() for c in v["candidates"]}
    print("всего разных Asset ID:", len(ids))


if __name__ == "__main__":
    main()
