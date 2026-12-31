"""Проверка site_products.py без Roblox: поддельный сервер на 127.0.0.1 отвечает, как описано в документации Open Cloud,
и ломается так, как ломается сеть. В интернет не ходит, настоящий ключ не читает.
Запуск из корня репозитория: python scripts/store/check_site_products.py.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

passed = failed = 0


def check(ok: bool, what: str):
    global passed, failed
    passed, failed = passed + bool(ok), failed + (not ok)
    if not ok:
        print("ОШИБКА:", what)


class Site(ThreadingHTTPServer):
    def __init__(self, fault=None):
        super().__init__(("127.0.0.1", 0), Handler)
        self.fault, self.items, self.next, self.writes, self.seen = fault, {"Pass": [], "Product": []}, 5000, 0, set()
        self.lock = threading.Lock()
        threading.Thread(target=self.serve_forever, daemon=True).start()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def answer(self, code, data=None):
        body = b"" if data is None else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def kind(self):
        return "Pass" if "/game-passes/v1/universes/10776417796/game-passes" in self.path else "Product"

    def fields(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        edge = self.headers["Content-Type"].split("boundary=")[1].encode()
        out = {}
        for part in body.split(b"--" + edge)[1:-1]:
            head, value = part[2:-2].split(b"\r\n\r\n", 1)
            out[re.search(rb'name="(\w+)"', head)[1].decode()] = value
        return out

    def do_GET(self):
        site, kind = self.server, self.kind()
        if self.headers["x-api-key"] != "test" or site.fault == "403":
            return self.answer(403, {"message": "scope"})
        at = int(parse_qs(urlparse(self.path).query).get("pageToken", ["0"])[0])
        page = site.items[kind][at : at + 50]
        data = {"gamePasses" if kind == "Pass" else "developerProducts": page}
        data["nextPageToken"] = str(at + 50) if at + 50 < len(site.items[kind]) else ""
        self.answer(200, data)

    def do_POST(self):
        site, kind, f = self.server, self.kind(), self.fields()
        name = f["name"].decode()
        first = name not in site.seen
        site.seen.add(name)
        if site.fault == "429" and first:
            return self.answer(429, {"message": "slow down"})
        with site.lock:
            site.next += 1
            item = {
                "gamePassId" if kind == "Pass" else "productId": site.next,
                "name": name,
                "description": f["description"].decode(),
                "isForSale": f["isForSale"] == b"true",
                "iconAssetId" if kind == "Pass" else "iconImageAssetId": 7 if f["imageFile"][:4] == b"\x89PNG" else 0,
                "priceInformation": {"defaultPriceInRobux": int(f["price"])},
            }
            if site.fault != "lost" or not first:
                site.items[kind].append(item)
        site.writes += 1
        if site.fault in ("500", "lost") and first:  # 500 — создал, но ответил сбоем; lost — не создал
            return self.answer(500, {"message": "oops"})
        if site.fault == "cut" and first:  # создал, а связь оборвалась
            return self.connection.close()
        self.answer(200, item)

    def do_PATCH(self):
        site, f = self.server, self.fields()
        number = int(self.path.rsplit("/", 1)[1])
        item = next(i for i in site.items[self.kind()] if number in (i.get("gamePassId"), i.get("productId")))
        if site.fault != "silent":  # silent — без права на запись сайт отвечает «успешно» и ничего не меняет
            item["isForSale"] = f["isForSale"] == b"true"
        self.answer(204)


folder = tempfile.mkdtemp()
store = os.path.join(folder, "Store.luau")


def run(site, result, *words):
    env = {**os.environ, "SITE_PRODUCTS_LOCAL": str(site.server_port), "SITE_PRODUCTS_RESULT": result}
    env.update(SITE_PRODUCTS_STORE=store, PYTHONIOENCODING="utf-8")
    done = subprocess.run(
        [sys.executable, "scripts/store/site_products.py", *words], capture_output=True, env=env, timeout=60
    )
    return done.returncode, (done.stdout + done.stderr).decode("utf-8", "replace")


def total(site):
    return len(site.items["Pass"]), len(site.items["Product"])


def scenario(fault):
    site, result = Site(fault), os.path.join(folder, f"{fault}.json")
    code, text = run(site, result, "create", "--send")
    numbers = json.load(open(result, encoding="utf-8")) if os.path.isfile(result) else {}
    if fault == "403":
        check(code == 1 and "нет нужного права" in text and total(site) == (0, 0), "403: остановка: " + text[-200:])
        return
    names = [i["name"] for found in site.items.values() for i in found]
    check(code == 0 and total(site) == (7, 13), f"{fault}: создано {total(site)}, код {code}: {text[-300:]}")
    check(len(set(names)) == 20, f"{fault}: двойников нет")
    check(len(set(numbers.values())) == 20, f"{fault}: 20 разных номеров")
    check(not any(i["isForSale"] for found in site.items.values() for i in found), f"{fault}: всё снято с продажи")
    before = site.writes
    check(run(site, result, "create", "--send")[0] == 0 and site.writes == before, f"{fault}: повтор ничего не создаёт")
    code, text = run(site, result, "sale", "--send")
    if fault == "silent":
        check(code == 1 and "на продаже 0 из 20" in text, "silent: «успех» без изменений замечен: " + text[-200:])
    else:
        check(code == 0 and "на продаже 20 из 20" in text, f"{fault}: выставлены: " + text[-200:])


try:
    sys.stdout.reconfigure(encoding="utf-8")
    shutil.copy("src/shared/Config/Store.luau", store)
    runs = [threading.Thread(target=scenario, args=(f,)) for f in (None, "429", "500", "lost", "cut", "403", "silent")]
    for one in runs:
        one.start()
    for one in runs:
        one.join()

    site, result = Site(), os.path.join(folder, "pages.json")
    for i in range(120):  # чужие товары на трёх страницах и один наш, созданный руками
        site.items["Product"].append({"productId": i + 1, "name": f"Old {i}"})
    for words in ((), ("create",), ("sale",)):
        code, text = run(site, result, *words)
        check(code == 0 and "Ничего не отправлено" in text and site.writes == 0, f"пробный запуск {words}")
    check(run(site, result, "write")[0] == 1, "write без номеров — отказ")
    check(run(site, result, "sale", "--send")[0] == 1, "sale до create — отказ")
    check(run(site, result, "check", "--send")[0] == 1, "лишний --send — отказ")
    site.items["Product"].append({"productId": 999, "name": "Omega ×3", "description": "", "isForSale": False})
    code, text = run(site, result, "create", "--send")
    check(code == 1 and total(site) == (7, 133), f"созданный руками не повторён: {total(site)}")
    check(json.load(open(result, encoding="utf-8"))["Omega"] == 999, "его номер взят с сайта")
    check("Omega" in text and "описание" in text, "отличия показаны")
    blank = lambda text: re.sub(r"\bid = \d+", "id = 0", text)  # настоящие номера уже вписаны
    old = open(store, encoding="utf-8").read()
    code, text = run(site, result, "write")
    new = open(store, encoding="utf-8").read()
    ids = [int(n) for n in re.findall(r"kind = \"\w+\",\s*id = (\d+)", new)]
    check(code == 0 and len(set(ids)) == 20 and 0 not in ids, "номера вписаны: " + text[-200:])
    check(blank(new) == blank(old), "кроме номеров в Config/Store ничего не изменилось")
    check(re.findall(r"\bLive = \w+", new) == re.findall(r"\bLive = \w+", old), "Live не тронут")
finally:
    shutil.rmtree(folder, ignore_errors=True)

print(f"ИТОГ: пройдено {passed}, ошибок {failed}")
sys.exit(1 if failed else 0)
