"""Поиск в библиотеке Roblox тех же звуков, что в видео-образце (задача владельца 2026-11-30).

Открытый поиск Creator Store (toolbox-service v2, без входа и без личных данных): по каждому событию образца — его
слова, до PAGES страниц по 100. Остаются только партнёры Roblox (ProSoundEffects, APMOfficial) и сам Roblox — звуки
других авторов брать нельзя. Отсев до записи: длина из поиска (в целых секундах) — в пределах события; точная длина
проверяется в Studio после загрузки (±30 %, у непрерывных — от 3 с).
Выход — scripts/audio/library_candidates.json: событие → кандидаты (Asset ID, название, автор, длина, тип).
Запуск (окружение инструментов): python scripts/audio/library_search.py [событие ...]
"""

import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request

import truststore

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "scripts", "audio", "library_candidates.json")
URL = "https://apis.roblox.com/toolbox-service/v2/assets:search"
PARTNERS = {"ProSoundEffects", "APMOfficial", "Roblox"}
PAGES = 3
CTX = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)

# событие образца: слова поиска, длина (мин, макс, с — для отсева по длине из поиска), вид (SoundEffect / Music)
TARGETS = {
    "10_meter_step": {"words": ["tick", "click", "blip", "pop", "plink", "boop", "select", "bubble pop", "ui click",
                                "notch", "button", "tap"], "len": (0.03, 1.5), "type": "SoundEffect"},
    "11_perfect": {"words": ["ding", "chime", "success", "perfect", "correct", "bell", "reward", "achievement",
                             "positive", "win"], "len": (0.05, 2.0), "type": "SoundEffect"},
    "12_power_plus": {"words": ["power up", "level up", "boost", "upgrade", "charge", "reward", "bonus", "gain",
                                "collect"], "len": (0.1, 2.5), "type": "SoundEffect"},
    "13_throw": {"words": ["throw", "swoosh", "whoosh", "launch", "swing", "woosh", "toss", "whip"],
                 "len": (0.1, 2.0), "type": "SoundEffect"},
    "14_flight_loop": {"words": ["wind loop", "flying", "air rush", "wind", "whoosh loop", "ratchet", "ticking loop",
                                 "spinning", "flight"], "len": (3.0, 60.0), "type": "SoundEffect"},
    "15_approach_tick": {"words": ["clock ticking", "tick tock", "ticking", "timer", "countdown", "clock"],
                         "len": (3.0, 60.0), "type": "SoundEffect"},
    "16_land": {"words": ["thud", "impact", "land", "hit", "slam", "bonk", "drop", "punch", "body fall"],
                "len": (0.05, 2.0), "type": "SoundEffect"},
    "17_ding_letters": {"words": ["ding", "chime", "bell", "glint", "twinkle", "notification", "sparkle", "shine"],
                        "len": (0.2, 2.5), "type": "SoundEffect"},
    "18_riser": {"words": ["riser", "rise", "build up", "swell", "sweep up", "uplifter", "magic rise", "crescendo",
                           "tension", "suspense"], "len": (0.7, 4.0), "type": "SoundEffect"},
    "19_reveal_hit": {"words": ["sparkle", "magic hit", "reveal", "shimmer", "twinkle", "burst", "glitter",
                                "magic", "stinger", "impact"], "len": (0.4, 4.0), "type": "SoundEffect"},
    "M_music": {"words": ["happy", "kids", "cheerful", "playful", "bouncy", "cartoon", "ukulele", "marimba", "fun",
                          "sunny", "upbeat", "game"], "len": (30.0, 400.0), "type": "Music"},
    # музыка лобби «как в видео» (2026-12-01, scripts/audio/music_analysis.json): ~144 BPM, мажор, ведут пиццикато
    # струнных, бубен/шейкер, банджо, хлопки, лёгкий бит
    "M2_music": {"words": ["pizzicato", "pizzicato comedy", "quirky", "playful", "cartoon", "comedy", "banjo",
                           "bouncy", "mischief", "sneaky", "whimsical", "happy kids", "fun", "silly", "cheeky"],
                 "len": (30.0, 400.0), "type": "Music"},
    # проба 2026-12-01 (владелец): шаг шкалы и «Идеально!» — по 3 разных вида; треск земли при броске — 3 вида
    "P_step_pop": {"words": ["cartoon pop", "bubble pop", "pop", "bubble", "plop", "mouth pop"], "len": (0.03, 1.0),
                   "type": "SoundEffect"},
    "P_step_wood": {"words": ["marimba", "xylophone", "wood block", "woodblock", "wood tap", "wood knock"],
                    "len": (0.03, 1.5), "type": "SoundEffect"},
    "P_step_click": {"words": ["click", "ui click", "button click", "switch click", "tick"], "len": (0.02, 0.6),
                     "type": "SoundEffect"},
    "P_perfect_ding": {"words": ["ding", "bell ding", "coin", "coin collect", "bell", "glass ding"],
                       "len": (0.2, 2.5), "type": "SoundEffect"},
    "P_perfect_sparkle": {"words": ["pop sparkle", "magic pop", "sparkle", "twinkle", "glitter"], "len": (0.2, 2.5),
                          "type": "SoundEffect"},
    "P_perfect_jingle": {"words": ["success jingle", "jingle", "achievement", "positive", "level up", "win jingle",
                                   "arpeggio"], "len": (0.3, 3.0), "type": "SoundEffect"},
    "P_crack_stone": {"words": ["stone crunch", "rock crunch", "rock break", "stone break", "concrete break",
                                "crunch"], "len": (0.2, 3.0), "type": "SoundEffect"},
    "P_crack_debris": {"words": ["ground crack", "crack debris", "rock debris", "rubble", "debris", "earth crack",
                                 "crumble"], "len": (0.3, 4.0), "type": "SoundEffect"},
    "P_crack_thud": {"words": ["ground impact", "thud", "heavy impact", "slam ground", "boom impact", "body slam"],
                     "len": (0.2, 3.0), "type": "SoundEffect"},
    # звук выстрела пушки (D101, правка владельца 2026-12-12): цирковой «хлопок» / конфетти-пушка, не военный взрыв
    "C_cannon_pop": {"words": ["cork pop", "champagne cork", "party popper", "confetti", "confetti cannon",
                               "pop gun", "toy gun", "cartoon pop", "cartoon cannon", "air cannon", "popgun",
                               "circus", "cannon", "air burst", "pneumatic"], "len": (0.1, 3.0),
                     "type": "SoundEffect"},
}


def search(query, token=None):
    params = {"searchCategoryType": "Audio", "query": query, "maxPageSize": 100}
    if token:
        params["pageToken"] = token
    req = urllib.request.Request(URL + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "snatch-it-tools"})
    with urllib.request.urlopen(req, context=CTX, timeout=30) as r:
        return json.loads(r.read())


def main():
    names = sys.argv[1:] or list(TARGETS)
    found = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for name in names:
        spec = TARGETS[name]
        lo, hi = spec["len"]
        seen = {}
        for word in spec["words"]:
            token = None
            for _ in range(PAGES):
                try:
                    d = search(word, token)
                except Exception as e:  # сеть: пропустить страницу, не останавливать весь поиск
                    print("ошибка", name, word, e)
                    break
                for it in d.get("creatorStoreAssets", []):
                    a, c = it["asset"], it["creator"]
                    if c.get("name") not in PARTNERS or a.get("audioType") != spec["type"]:
                        continue
                    dur = a.get("durationSeconds") or 0
                    # длина из поиска — целые секунды: короткие звуки — 0 или 1
                    if dur < int(lo) or dur > max(1, round(hi + 0.49)):
                        continue
                    seen.setdefault(a["id"], {"id": a["id"], "name": a.get("name", ""), "creator": c["name"],
                                              "desc": (a.get("description") or "")[:400],
                                              "dur": dur, "words": []})["words"].append(word)
                token = d.get("nextPageToken")
                if not token:
                    break
                time.sleep(0.2)
        found[name] = sorted(seen.values(), key=lambda r: (-len(r["words"]), r["dur"]))
        print(f"{name}: {len(found[name])} кандидатов")
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(found, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
