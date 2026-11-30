"""Звуковые наборы Kenney (CC0) для сравнения со звуками образца (решение владельца 2026-11-30).

Kenney выкладывает наборы под Creative Commons CC0 (можно в любой игре без условий). Для каждого набора: страница
kenney.nl/assets/<набор> → строка лицензии со страницы → подписанная ссылка /download-link/<id> → zip в отдельную
пустую папку snatch-it-tools\\kenney\\<набор>\\ (вне репозитория; файлы — только данные, ничего из них не запускается).
Выход — snatch-it-tools\\kenney\\packs.json: набор, лицензия со страницы, размер, число звуков.
Запуск (окружение инструментов): python scripts/audio/kenney_fetch.py
"""

import http.cookiejar
import io
import json
import os
import re
import ssl
import urllib.request
import zipfile

import truststore

ROOT = r"C:\Users\uzhgb\snatch-it-tools\kenney"
PACKS = ["interface-sounds", "ui-audio", "digital-audio", "impact-sounds", "casino-audio", "rpg-audio",
         "sci-fi-sounds", "music-jingles", "foley-sounds", "retro-sounds"]
AUDIO = (".ogg", ".wav", ".mp3")
MAX_MB = 120  # один набор больше этого — не брать (общий объём ~100–200 МБ)


def main():
    ctx = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx),
                                         urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", "Mozilla/5.0 (snatch-it-tools)")]
    os.makedirs(ROOT, exist_ok=True)
    info = []
    for slug in PACKS:
        page_url = f"https://kenney.nl/assets/{slug}"
        try:
            html = opener.open(page_url, timeout=30).read().decode("utf-8", "replace")
        except Exception as e:
            print(slug, "страницы нет:", e)
            continue
        lic = "CC0" if re.search(r"Creative Commons CC0|CC0", html) else "не найдено"
        m = re.search(r"data-download-id=['\"]([^'\"]+)['\"]", html)
        if not m:
            print(slug, "ссылки на скачивание нет")
            continue
        req = urllib.request.Request(f"https://kenney.nl/download-link/{m.group(1)}", headers={"Referer": page_url})
        url = json.loads(opener.open(req, timeout=30).read()).get("url")
        if not url:
            print(slug, "подписанной ссылки нет")
            continue
        data = opener.open(url, timeout=120).read()
        mb = len(data) / 1e6
        if mb > MAX_MB:
            print(slug, f"{mb:.0f} МБ — больше предела, пропущен")
            continue
        dest = os.path.join(ROOT, slug)
        os.makedirs(dest, exist_ok=True)
        n = 0
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for member in z.namelist():
                name = os.path.basename(member)
                if name.lower().endswith(AUDIO) or name.lower().startswith("license"):
                    target = os.path.join(dest, member.replace("/", "_").replace("\\", "_"))
                    with open(target, "wb") as f:
                        f.write(z.read(member))
                    n += name.lower().endswith(AUDIO)
        lic_file = [f for f in os.listdir(dest) if f.lower().startswith("license") or "license" in f.lower()]
        lic_text = ""
        if lic_file:
            lic_text = open(os.path.join(dest, lic_file[0]), encoding="utf-8", errors="replace").read()[:400]
        info.append({"pack": slug, "page": page_url, "licence_page": lic, "licence_file": lic_text.strip(),
                     "mb": round(mb, 1), "sounds": n})
        print(f"{slug:18s} {mb:6.1f} МБ  звуков {n:4d}  лицензия: {lic}"
              f"{' / файл: ' + lic_text.splitlines()[0][:60] if lic_text else ''}")
    with open(os.path.join(ROOT, "packs.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
