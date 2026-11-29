"""Звуки поимки и показа (D75) через ElevenLabs Sound Effects API (решение владельца 2026-11-29; тариф Creator,
коммерческая лицензия). Ключ — переменная среды ELEVENLABS_API_KEY (пользователя или системы), читается из реестра
Windows; ключ нигде не печатается и не сохраняется.

Запросы — scripts/audio/sfx_prompts.json ({имя: {text, seconds, loop?}}): только инструментал и шумы, без имён
исполнителей. На каждое имя — variants вариантов в assets/audio/sfx_variants/<имя>_v<N>.mp3; журнал запросов (дата,
запрос, файл, стоимость из заголовков ответа, если есть) — scripts/audio/sfx_log.json.

Запуск: python scripts/audio/eleven_sfx.py [имя ...] [--variants 4] [--dry]
"""

import argparse
import datetime
import json
import os
import sys
import urllib.error
import urllib.request
import winreg

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROMPTS = os.path.join(ROOT, "scripts", "audio", "sfx_prompts.json")
OUT = os.path.join(ROOT, "assets", "audio", "sfx_variants")
LOG = os.path.join(ROOT, "scripts", "audio", "sfx_log.json")
URL = "https://api.elevenlabs.io/v1/sound-generation?output_format=mp3_44100_128"


def api_key():
    for root, path in ((winreg.HKEY_CURRENT_USER, r"Environment"),
                       (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        try:
            with winreg.OpenKey(root, path) as k:
                return winreg.QueryValueEx(k, "ELEVENLABS_API_KEY")[0]
        except OSError:
            continue
    sys.exit("ELEVENLABS_API_KEY не найден")


def generate(key, spec):
    body = {"text": spec["text"], "duration_seconds": spec["seconds"], "prompt_influence": spec.get("influence", 0.5)}
    if spec.get("loop"):
        body["loop"] = True
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=120) as r:
        cost = {h: r.headers[h] for h in r.headers.keys() if "cost" in h.lower() or "character" in h.lower()}
        return r.read(), cost, body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--variants", type=int, default=4)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    prompts = json.load(open(PROMPTS, encoding="utf-8"))
    names = a.names or list(prompts)
    os.makedirs(OUT, exist_ok=True)
    log = json.load(open(LOG, encoding="utf-8")) if os.path.exists(LOG) else []
    key = None if a.dry else api_key()
    for name in names:
        spec = prompts[name]
        for v in range(1, a.variants + 1):
            path = os.path.join(OUT, f"{name}_v{v}.mp3")
            if os.path.exists(path):
                continue
            if a.dry:
                print("DRY", name, v, spec["text"][:60])
                continue
            try:
                data, cost, body = generate(key, spec)
            except urllib.error.HTTPError as e:
                print("ERR", name, v, e.code, e.read()[:300].decode("utf-8", "replace"))
                return
            open(path, "wb").write(data)
            log.append({"file": os.path.relpath(path, ROOT).replace("\\", "/"), "name": name, "variant": v,
                        "request": body, "date": datetime.date.today().isoformat(), "plan": "Creator",
                        "cost_headers": cost, "bytes": len(data)})
            json.dump(log, open(LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print("OK", name, v, len(data), cost)


if __name__ == "__main__":
    main()
