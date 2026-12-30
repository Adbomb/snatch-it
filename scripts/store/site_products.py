"""20 товаров магазина за Robux (D143) на сайте Roblox через Open Cloud: 7 пропусков и 13 обычных товаров из
docs/DONATE_PRODUCTS.md (имя, описание, цена, значок). Запуск из корня репозитория:

  python scripts/store/site_products.py                 пробный запуск: печатает запросы; в сеть не ходит, ключ не нужен
  python scripts/store/site_products.py check           с ключом, только чтение: что уже есть на сайте
  python scripts/store/site_products.py create --send   создать недостающие СНЯТЫМИ с продажи, номера — в RESULT
  python scripts/store/site_products.py sale --send     выставить на продажу (в день включения магазина)
  python scripts/store/site_products.py write           вписать номера из RESULT в Config/Store (Live не меняет)

Без «--send» create и sale — тоже пробный запуск. Отправка — только по слову владельца.
Ключ — одна строка в файле KEY_FILE вне репозитория; скрипт его не печатает и шлёт только на apis.roblox.com.
Права ключа: game-pass (read, write) и developer-product (read, write) для игры UNIVERSE.
Повторный запуск безопасен: товар с тем же именем второй раз не создаётся. Проверка на поддельном сервере —
scripts/store/check_site_products.py. Документация: create.roblox.com/docs/cloud/reference/features/game-passes и
…/developer-products.
"""

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

UNIVERSE = 10776417796
KEY_FILE = os.path.join(os.path.expanduser("~"), "roblox-key.txt")
RESULT = "assets/store/products.json"
STORE = "src/shared/Config/Store.luau"
ROBLOX = "https://apis.roblox.com"
LOCAL = os.environ.get("SITE_PRODUCTS_LOCAL")  # порт поддельного сервера: тогда ключ — «test», файл ключа не читается
if LOCAL:
    KEY_FILE, RESULT, STORE = None, os.environ["SITE_PRODUCTS_RESULT"], os.environ["SITE_PRODUCTS_STORE"]
PAUSE = 0.05 if LOCAL else 0.6  # секунд между запросами: предел записи — 3 в секунду
TRIES = 4

# вид → адрес, список в ответе, поле номера
KINDS = {
    "Pass": (f"/game-passes/v1/universes/{UNIVERSE}/game-passes", "gamePasses", "gamePassId"),
    "Product": (f"/developer-products/v2/universes/{UNIVERSE}/developer-products", "developerProducts", "productId"),
}


def table() -> list[dict]:
    """Строки docs/DONATE_PRODUCTS.md. Совпадение с Config/Store и значки сверяет check_products.py."""
    check = subprocess.run([sys.executable, "scripts/store/check_products.py"], capture_output=True)
    if check.returncode:
        sys.exit("check_products.py: " + (check.stdout + check.stderr).decode("utf-8", "replace"))
    rows, kind = [], None
    for line in open("docs/DONATE_PRODUCTS.md", encoding="utf-8"):
        if line.startswith("## "):
            kind = "Pass" if "Passes" in line else "Product"
        row = re.match(r"\| `(\w+)` \| ([^|]+) \| ([^|]+) \| (\d+) \| `(\w+\.png)` \|", line)
        if row:
            rows.append(
                {
                    "key": row[1],
                    "kind": kind,
                    "name": row[2].strip(),
                    "description": row[3].strip(),
                    "price": int(row[4]),
                    "icon": f"assets/store/site/{row[5]}",
                }
            )
    names = {row["name"] for row in rows}
    if len(rows) != 20 or len(names) != 20:
        sys.exit(f"ОШИБКА: товаров {len(rows)}, разных имён {len(names)}, нужно 20")
    return rows


def key() -> str:
    if LOCAL:
        return "test"
    if not os.path.isfile(KEY_FILE):
        sys.exit(f"Нет файла с ключом: {KEY_FILE}")
    text = open(KEY_FILE, encoding="utf-8-sig").read().strip()
    if not text or re.search(r"\s", text):
        sys.exit("В файле ключа должна быть одна строка — сам ключ")
    return text


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None  # ключ не уходит на другой адрес


OPENER = urllib.request.build_opener(NoRedirect)


def call(method: str, path: str, fields: dict | None = None, icon: str | None = None) -> tuple[int, dict]:
    """Один запрос → (код, ответ). Код 0 — ответа нет: дошёл ли запрос, неизвестно."""
    headers, body = {"x-api-key": key()}, None
    if fields is not None:
        edge = uuid.uuid4().hex
        parts = [
            f'--{edge}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
            for name, value in fields.items()
        ]
        if icon:
            head = f'--{edge}\r\nContent-Disposition: form-data; name="imageFile"; filename="{os.path.basename(icon)}"'
            parts.append(f"{head}\r\nContent-Type: image/png\r\n\r\n".encode() + open(icon, "rb").read() + b"\r\n")
        body = b"".join(parts) + f"--{edge}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={edge}"
    base = f"http://127.0.0.1:{int(LOCAL)}" if LOCAL else ROBLOX
    request = urllib.request.Request(base + path, data=body, headers=headers, method=method)
    time.sleep(PAUSE)
    try:
        with OPENER.open(request, timeout=30) as answer:
            text = answer.read()
            return answer.status, json.loads(text) if text else {}
    except urllib.error.HTTPError as err:
        return err.code, {"error": err.read()[:300].decode("utf-8", "replace")}
    except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as err:
        return 0, {"error": str(err)}


def stop(what: str, code: int, answer: dict):
    hint = {401: " — ключ неверный или просрочен", 403: " — у ключа нет нужного права или игры"}.get(code, "")
    sys.exit(f"СТОП: {what}: код {code}{hint}. {answer.get('error', '')}")


def site(kind: str) -> dict[str, dict]:
    """Что уже есть на сайте: имя → запись."""
    path, field, _ = KINDS[kind]
    found, token = {}, ""
    while True:
        for attempt in range(TRIES):
            code, answer = call("GET", f"{path}/creator?pageSize=50" + (f"&pageToken={token}" if token else ""))
            if code != 429 and 0 < code < 500:
                break
            time.sleep(PAUSE * 4 * (attempt + 1))
        if code != 200:
            stop(f"список ({kind})", code, answer)
        for item in answer.get(field) or []:
            if item["name"] in found:
                sys.exit(f"СТОП: на сайте два товара с именем «{item['name']}» — лишний убрать руками")
            found[item["name"]] = item
        token = answer.get("nextPageToken")
        if not token:
            return found


def price(item: dict) -> int | None:
    info = item.get("priceInformation")
    return info.get("defaultPriceInRobux") if isinstance(info, dict) else None


def saved() -> dict[str, int]:
    return json.load(open(RESULT, encoding="utf-8")) if os.path.isfile(RESULT) else {}


def save(ids: dict[str, int]):
    with open(RESULT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(ids, f, indent="\t")
        f.write("\n")


def wrong(row: dict, item: dict, sale: bool) -> list[str]:
    """Чем запись на сайте отличается от таблицы. Цены снятого с продажи товара сайт может не отдать."""
    out = []
    if item.get("description") != row["description"]:
        out.append("описание")
    if bool(item.get("isForSale")) != sale:
        out.append("на продаже" if item.get("isForSale") else "снят с продажи")
    if price(item) != row["price"] and (sale or price(item) is not None):
        out.append(f"цена {price(item)} вместо {row['price']}")
    if not (item.get("iconAssetId") or item.get("iconImageAssetId")):
        out.append("нет значка")
    return out


def create(row: dict) -> int:
    path, _, number = KINDS[row["kind"]]
    fields = {
        "name": row["name"],
        "description": row["description"],
        "price": row["price"],
        "isForSale": "false",
        "isManagedPricingEnabled": "false",
    }
    for attempt in range(TRIES):
        code, answer = call("POST", path, fields, row["icon"])
        if code == 200 and answer.get(number):
            return answer[number]
        if code != 429 and 0 < code < 500:
            stop(row["key"], code, answer)
        time.sleep(PAUSE * 4 * (attempt + 1))
        if code != 429:  # сбой посреди запроса: мог и создаться — сначала посмотреть
            item = site(row["kind"]).get(row["name"])
            if item:
                return item[number]
    stop(row["key"], code, answer)


def report(rows: list[dict], sale: bool) -> int:
    bad = 0
    lists = {kind: site(kind) for kind in KINDS}
    for row in rows:
        item = lists[row["kind"]].get(row["name"])
        note = "нет на сайте" if not item else ", ".join(wrong(row, item, sale)) or "совпадает"
        bad += note != "совпадает"
        print(f"  {row['key']:<11} {item[KINDS[row['kind']][2]] if item else '—':<12} {note}")
    names = {row["name"] for row in rows}
    extra = [name for found in lists.values() for name in found if name not in names]
    if extra:
        print("  другие товары на сайте (не трогаю): " + ", ".join(extra))
    return bad


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    words = [word for word in sys.argv[1:] if word != "--send"]
    send = "--send" in sys.argv
    step = words[0] if words else "create"
    if len(words) > 1 or step not in ("create", "check", "sale", "write") or (send and step not in ("create", "sale")):
        sys.exit(__doc__)
    rows = table()

    if step == "check":
        print("На сайте сейчас (до включения товары сняты с продажи):")
        bad = report(rows, False)
        print(f"ИТОГ: совпадает {len(rows) - bad} из {len(rows)}")
    elif step == "write":
        ids = saved()
        if set(ids) != {row["key"] for row in rows} or len(set(ids.values())) != len(rows):
            sys.exit(f"СТОП: в {RESULT} номеров {len(ids)}, нужно {len(rows)} разных")
        text = open(STORE, encoding="utf-8", newline="").read()
        for name, number in ids.items():
            text, count = re.subn(rf"(\b{name} = \{{\s*kind = \"\w+\",\s*id = )\d+", rf"\g<1>{number}", text)
            if count != 1:
                sys.exit(f"СТОП: {name} в {STORE} найден {count} раз")
        open(STORE, "w", encoding="utf-8", newline="").write(text)
        print(f"ИТОГ: {len(ids)} номеров вписаны в {STORE}")
    elif not send:
        what = "создать, снят с продажи" if step == "create" else "выставить на продажу"
        for row in rows:
            size = os.path.getsize(row["icon"]) // 1024
            path = KINDS[row["kind"]][0] + ("" if step == "create" else "/<номер>")
            print(f"{'POST' if step == 'create' else 'PATCH'} {path}\n  {row['name']} — {row['price']} Robux, {what}")
            if step == "create":
                print(f"  {row['description']}\n  {row['icon']}, {size} КБ")
        passes = sum(row["kind"] == "Pass" for row in rows)
        print(f"ПРОБНЫЙ ЗАПУСК: пропусков {passes}, товаров {len(rows) - passes}. Ничего не отправлено.")
    elif step == "create":
        ids, lists = saved(), {kind: site(kind) for kind in KINDS}
        for row in rows:
            item = lists[row["kind"]].get(row["name"])
            ids[row["key"]] = item[KINDS[row["kind"]][2]] if item else create(row)
            save(ids)  # после каждого: сбой не теряет номеров
            print(f"  {row['key']:<11} {ids[row['key']]:<12} {'уже был' if item else 'создан'}")
        print("Сверка с сайтом:")
        bad = report(rows, False)
        print(f"ИТОГ: на сайте {len(rows)}, с отличиями {bad}. Номера — {RESULT}. Дальше: write")
        sys.exit(1 if bad else 0)
    else:
        ids = saved()
        if set(ids) != {row["key"] for row in rows}:
            sys.exit(f"СТОП: сначала create — в {RESULT} номеров {len(ids)}")
        for row in rows:
            for attempt in range(TRIES):  # повтор безвреден: ставит то же самое
                fields = {"isForSale": "true", "price": row["price"]}
                code, answer = call("PATCH", f"{KINDS[row['kind']][0]}/{ids[row['key']]}", fields)
                if code != 429 and 0 < code < 500:
                    break
                time.sleep(PAUSE * 4 * (attempt + 1))
            if code not in (200, 204):
                stop(row["key"], code, answer)
        print("Сверка с сайтом:")
        bad = report(rows, True)
        print(f"ИТОГ: на продаже {len(rows) - bad} из {len(rows)}")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
