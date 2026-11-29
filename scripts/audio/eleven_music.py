"""Музыка игры через ElevenLabs Music API (просьба владельца 2026-11-29: постоянная музыка «как в образце»; тариф
Creator, коммерческая лицензия). Только инструментал, без имён исполнителей в запросе. Ключ — как в eleven_sfx.py
(переменная среды ELEVENLABS_API_KEY из реестра; нигде не печатается и не сохраняется).

Запросы — scripts/audio/music_prompts.json ({имя: {text, seconds, bpm, key}}): bpm и key — замеры образца, они же
вписаны в текст запроса. Варианты — assets/audio/music_variants/<имя>_v<N>.mp3; журнал — scripts/audio/sfx_log.json
(общий с звуками, поле kind = "music").

Запуск: python scripts/audio/eleven_music.py [имя ...] [--variants 2] [--dry]
"""

import argparse
import datetime
import json
import time
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eleven_sfx import api_key  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROMPTS = os.path.join(ROOT, "scripts", "audio", "music_prompts.json")
OUT = os.path.join(ROOT, "assets", "audio", "music_variants")
LOG = os.path.join(ROOT, "scripts", "audio", "sfx_log.json")
URL = "https://api.elevenlabs.io/v1/music?output_format=mp3_44100_128"


def generate(key, spec):
    body = {"prompt": spec["text"], "music_length_ms": int(spec["seconds"] * 1000), "model_id": "music_v1",
            "force_instrumental": True}
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=300) as r:
        cost = {h: r.headers[h] for h in r.headers.keys() if "cost" in h.lower() or "character" in h.lower()}
        return r.read(), cost, body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--variants", type=int, default=2)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    prompts = json.load(open(PROMPTS, encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    log = json.load(open(LOG, encoding="utf-8")) if os.path.exists(LOG) else []
    key = None if a.dry else api_key()
    for name in a.names or list(prompts):
        spec = prompts[name]
        for v in range(1, a.variants + 1):
            path = os.path.join(OUT, f"{name}_v{v}.mp3")
            if os.path.exists(path):
                continue
            if a.dry:
                print("DRY", name, v, spec["text"][:70])
                continue
            data = None
            for attempt in range(6):  # 429 «system_busy» — подождать и повторить
                try:
                    data, cost, body = generate(key, spec)
                    break
                except urllib.error.HTTPError as e:
                    msg = e.read()[:300].decode("utf-8", "replace")
                    if e.code == 429 and attempt < 5:
                        print("BUSY", name, v, "повтор через", 20 * (attempt + 1), "с", flush=True)
                        time.sleep(20 * (attempt + 1))
                        continue
                    print("ERR", name, v, e.code, msg)
                    return
            if data is None:
                return
            open(path, "wb").write(data)
            log.append({"file": os.path.relpath(path, ROOT).replace("\\", "/"), "name": name, "variant": v,
                        "kind": "music", "request": body, "date": datetime.date.today().isoformat(),
                        "plan": "Creator", "cost_headers": cost, "bytes": len(data)})
            json.dump(log, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("OK", name, v, len(data), cost)


if __name__ == "__main__":
    main()
