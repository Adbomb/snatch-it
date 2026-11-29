"""Журнал звуков docs/AUDIO.md (подтверждение лицензии): для каждого звука игры — файл, запрос, дата, тариф, выбранный
вариант, Asset ID; ниже — все запросы к ElevenLabs и расход кредитов. Источники: scripts/audio/sfx_log.json (журнал
генерации), sfx_pick.json (выбор и громкость), sfx_ids.json ({имя: Asset ID} после загрузки; может не быть).
Запуск: python scripts/audio/audio_doc.py
"""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = os.path.join(ROOT, "scripts", "audio")


def load(name, default):
    p = os.path.join(A, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


log, pick, ids = load("sfx_log.json", []), load("sfx_pick.json", {}), load("sfx_ids.json", {})
UNUSED = {"Reveal", "FanfareCommon"}  # схема по образцу (2026-11-29): раскрытие — Riser + RevealHit, у обычных — тишина
prompts = load("sfx_prompts.json", {})
by_file = {e["file"].split("/")[-1]: e for e in log}
cost = sum(int(e.get("cost_headers", {}).get("character-cost", 0) or 0) for e in log)

out = ["# Звуки игры — журнал и лицензия", "",
       "Звуки показа броска (D75) — свои, сгенерированы ElevenLabs Sound Effects API (решение владельца 2026-11-29).",
       "Тариф владельца — **Creator** (коммерческая лицензия на сгенерированное). Только инструментал и шумы, без имён",
       "исполнителей в запросах. Файлы — `assets/audio/sfx/*.ogg` (выровнены: −18 dBFS RMS, пик ≤ −1 dBFS), все",
       "варианты — `assets/audio/sfx_variants/`. Выбор варианта — по замерам (`scripts/audio/process_sfx.py`): длина,",
       "начало без тишины, шов у петель; на слух — владелец. ID — в `Config/GameConfig.Sounds.Capture`.",
       "Генерация: `scripts/audio/eleven_sfx.py` (ключ — переменная среды ELEVENLABS_API_KEY, нигде не хранится).", "",
       "| Звук (ключ) | файл | вариант | запрос | дата | тариф | Asset ID |", "|---|---|---|---|---|---|---|"]
for name in prompts:
    p = pick.get(name)
    best = p["best"] if p else "—"
    e = by_file.get(best, {})
    out.append(f"| {name}{' (петля)' if prompts[name].get('loop') else ''} | `assets/audio/sfx/{name}.ogg` | {best} | "
               f"{prompts[name]['text']} ({prompts[name]['seconds']} с) | {e.get('date', '—')} | {e.get('plan', 'Creator')} "
               f"| {ids.get(name, '— (не используется — не загружен)' if name in UNUSED else '— (ждёт загрузки)')} |")
levels = load("sfx_levels.json", {})
if levels:
    out += ["", "## Громкость и пики до/после (обработка v2, `scripts/audio/process_sfx.py`)", "",
            "LUFS по BS.1770 (K-взвешивание): разовые и фанфары — максимум кратковременной (окно 3 с, короче — весь "
            "звук), петли — интегральная. Пик — true peak (×4), потолок −1 dBTP. Шов петли — скачок сигнала на стыке "
            "конца и начала (0 — без щелчка).", "",
            "| Звук | вариант | замер | цель, LUFS | до: LUFS / dBTP / шов / каналы | после: LUFS / dBTP / шов / каналы |",
            "|---|---|---|---|---|---|"]
    for name, v in levels.items():
        def cell(d):
            if not d:
                return "—"
            s = "" if d.get("seam") is None else f" / {d['seam']}"
            return f"{d['lufs']} / {d['tp']}{s} / {'моно' if d['ch'] == 1 else 'стерео'}"
        out.append(f"| {name} | {v['variant']} | {'интегральная' if v['measure'] == 'integrated' else 'макс. кратковр.'} "
                   f"| {v['target']:g} | {cell(v['before'])} | {cell(v['after'])} |")
match = load("sfx_match.json", {})
if match:
    out += ["", "## Звуки по образцу владельца (видео 2026-11-29)", "",
            "Владелец прислал запись игры-образца и попросил такие же звуки. Сами звуки образца не берутся — по замерам "
            "(`scripts/audio/match_ref.py`: форма спектра, огибающая, длина звучащей части) составлен запрос, из 4 "
            "вариантов выбран ближайший. Расстояние — меньше лучше.", "",
            "| Звук | отрезок образца, с | длина в образце, с | выбран | спектр, дБ | огибающая, дБ |", "|---|---|---|---|---|---|"]
    for name, v in match.items():
        b = v["variants"][v["best"]]
        out.append(f"| {name} | {v['ref']} | {v['ref_len']} | {v['best']} | {b['spectrum_db']} | {b['envelope_db']} |")
music = load("music_levels.json", {})
mprompts = load("music_prompts.json", {})
if music:
    out += ["", "## Музыка (ElevenLabs Music, тариф Creator)", "",
            "Музыка по образцу владельца: Lobby — постоянная, Throw — шкала, замах и полёт (обрывается на ударе). Темп и "
            "тональность — замер образца, тон — эквалайзером по его спектру, стерео по полосам (бас и мелодия по центру: "
            "корреляция 200–2000 Гц ≥ 0.5, потеря в моно ≤ 1.5 дБ), петля — целые такты из ровной середины трека "
            "(концы 0.8…1.25 средней громкости), стык — 100 мс (`scripts/audio/process_music.py`). Мелодия своя. "
            "Файлы — `assets/audio/music/*.ogg`.", "",
            "| Музыка | вариант | темп | тактов / петля, с | корреляция 200–2000 Гц до → после | потеря в моно, дБ до → после | громкость 1-й / последней с к средней | отличие спектра от образца, дБ | LUFS / dBTP | Asset ID |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for name, v in music.items():
        c, m, r, sd = v["corr_200_2000"], v["mono_loss_db"], v["rms"], v["spectrum_rms_diff_db"]
        out.append(f"| {name} | {v['variant']}{' (−2 полутона)' if v.get('pitch') else ''} | {v['bpm']:g} | "
                   f"{v['bars']} / {v['loop_s']} | {c['до']} → {c['после']} | {m['до']} → {m['после']} | "
                   f"{r['первая / средняя']} / {r['последняя / средняя']} | {sd['до']} → {sd['после']} | "
                   f"{v['lufs']} / {v['tp']} | {ids.get('Music.' + name, '— (ждёт загрузки)')} |")
    out.append("")
    for name, p in mprompts.items():
        out.append(f"- запрос `{name}`: {p['text']} ({p['seconds']} с)")
out += ["", f"## Запросы к ElevenLabs и расход", "",
        f"Всего запросов: {len(log)}; расход по заголовкам ответа (`character-cost`): **{cost} кредитов** "
        "(бюджет шага — 20 000). У музыки стоимость в заголовках ответа не приходит — смотреть в кабинете ElevenLabs.", "",
        "| Дата | файл | длина, с | петля | кредитов |", "|---|---|---|---|---|"]
for e in log:
    r = e["request"]
    out.append(f"| {e['date']} | `{e['file']}` | {r.get('duration_seconds')} | {'да' if r.get('loop') else ''} | "
               f"{e.get('cost_headers', {}).get('character-cost', '?')} |")
out.append("")
open(os.path.join(ROOT, "docs", "AUDIO.md"), "w", encoding="utf-8", newline="\n").write("\n".join(out))
print("ok", len(log), cost)
