"""D105 П1: выгрузка русских строк игрока из src/ в черновик таблицы перевода.

Ищет строковые литералы с кириллицей в .luau (без комментариев). Пропускает то, что игрок не видит: тесты, DevTools и
режим владельца, метки клипов анимаций, журнал (print / warn / error / assert / Log.*). Одинаковый текст — одна строка
таблицы со списком мест. Группа — по месту в коде: item (Config/Items и др. данные), sign (мир), ui (клиент),
message (сервисы и правила), loading (экран загрузки). params = yes, если в строке есть вставки (%s, %d, {…}) или
её склеивают с чем-то через «..» — такую в П3 переводим по ключу с параметрами. check = yes, если строку сравнивают
(«==», «~=») или она стоит ключом таблицы: возможно, это не текст, а внутренний идентификатор.

Запуск: python scripts/localization/extract_strings.py → docs/localization/strings_P1.csv (UTF-8 с BOM — для Excel).
Колонки: n, kind (player — видит игрок; check — сравнение или ключ, решить в П3; internal — журнал и служебное),
group, params, count, ru, en (пусто — заполняет П2), note, places (файл:строка, до 6 мест).
Зависит только от стандартной библиотеки.
"""

import csv
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "docs", "localization", "strings_P1.csv")

SKIP_PATH = ("/Tests/", "Clips", "DevTools", "OwnerTest", "DevCanyon", "DevStage", "DevMonster", "DevRoof", "DevWalk", "HonestRun",
             "/Vendor/")
LOG_CALL = re.compile(r"\b(print|warn|error|assert)\s*\(|\bLog\.(Warn|Debug|Info|Error)\b")
CYR = re.compile("[А-Яа-яЁё]")
# строки в двойных кавычках, `интерполяции` и в одинарных кавычках (П3: в П1 одинарные не искались — 17 строк
# с <font> пропущены; найдены и переведены в П3)
LIT = re.compile(r'"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\\n]|\\.)*)`|\'((?:[^\'\\\n]|\\.)*)\'')
PARAM = re.compile(r"%[sdif0-9.]|\{[^}]*\}")
# Файлы, чьи строки игрок не видит: варианты для владельца, заметки замеров, имена событий клипов, проверки мира.
INTERNAL_FILES = ("Config/BossAura.luau", "World/CanyonThemes.luau", "World/CapturePov.luau", "World/FaceCheck.luau",
                  "Util/Log.luau", "server/Main.server.luau", "World/Preview.luau", "Services/MoveGuard.luau")
# Причины для журнала: строка — аргумент этих вызовов (игроку не показывается).
LOG_REASON = re.compile(r"\b(Discard|LoseCarried|stolenLost|violation|refuse|Restore)\s*\([^()]*$")
# Причины отказа реестра уходят вызывающему коду: игроку они или в журнал — решить в П3.
CHECK_FILES = ("Services/ItemRegistry.luau",)


def group_of(path):
    if "/shared/Config/" in path:
        return "item"
    if "/server/World/" in path or "/client/World/" in path:
        return "sign"
    if "/client/" in path:
        return "ui"
    if "/first/" in path:
        return "loading"
    return "message"


def strip_block_comments(text):
    return re.sub(r"--\[(=*)\[.*?\]\1\]", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)


def code_part(line):
    """Строка без хвостового комментария «--» (вне литералов)."""
    out, i, quote = [], 0, None
    while i < len(line):
        ch = line[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < len(line):
                out.append(line[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
        else:
            if ch in "\"'`":
                quote = ch
            elif line.startswith("--", i):
                break
            out.append(ch)
        i += 1
    return "".join(out)


def blank_comments(text):
    """Комментарии «--» → пробелы (смещения и строки сохраняются)."""
    lines = []
    for line in text.split("\n"):
        code = code_part(line)
        lines.append(code + " " * (len(line) - len(code)))
    return "\n".join(lines)


def log_spans(code):
    """Участки вызовов журнала print / warn / error / assert / Log.* — с переносами строк, по скобкам."""
    spans = []
    for m in LOG_CALL.finditer(code):
        i = code.find("(", m.start())
        if i < 0 or i - m.end() > 40:
            continue
        depth, j, quote = 0, i, None
        while j < len(code):
            ch = code[j]
            if quote:
                if ch == "\\":
                    j += 2
                    continue
                if ch == quote or ch == "\n" and quote != "]]":
                    quote = None
            elif ch in "\"'`":
                quote = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        spans.append((m.start(), j))
    return spans


def kind_of(rel, t, code, a, b, in_log):
    """player — видит игрок; internal — журнал, служебные метки, режим разработки; check — решить в П3."""
    if in_log:
        return "internal", "журнал"
    if any(k in rel for k in INTERNAL_FILES):
        return "internal", "служебный файл"
    if t.startswith("[") or re.match(r"^[a-zA-Z0-9_]+[:=]", t):
        return "internal", "служебная метка"
    head = code[max(0, a - 40):a]
    if any(k in rel for k in CHECK_FILES):
        return "check", "причина отказа реестра — игроку или в журнал"
    if LOG_REASON.search(code[max(0, a - 80):a]):
        return "internal", "причина для журнала"
    if re.search(r"string\.(find|match|gsub|gmatch)\([^)]*$", head) or re.search(r"(==|~=)\s*$", head) \
            or re.match(r"\s*(==|~=)", code[b:b + 4]) or head.endswith("[") and code[b:b + 1] == "]":
        return "check", "сравнение или ключ — возможно, идентификатор"
    return "player", ""


def main():
    rows = {}
    for dp, _, files in os.walk(SRC):
        for f in sorted(files):
            if not f.endswith(".luau"):
                continue
            path = os.path.join(dp, f).replace("\\", "/")
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            if any(k in "/" + rel for k in SKIP_PATH):
                continue
            with open(path, encoding="utf-8") as fh:
                code = blank_comments(strip_block_comments(fh.read()))
            spans = log_spans(code)
            for m in LIT.finditer(code):
                t = next((g for g in m.groups() if g is not None), None)
                if not t or not CYR.search(t):
                    continue
                a, b = m.start(), m.end()
                no = code.count("\n", 0, a) + 1
                in_log = any(x <= a < y for x, y in spans)
                kind, why = kind_of(rel, t, code, a, b, in_log)
                params = bool(PARAM.search(t)) or m.group(2) is not None or ".." in code[b:b + 4] \
                    or ".." in code[max(0, a - 4):a] or ":format(" in code[b:b + 10]
                r = rows.setdefault(t, {"group": group_of(path), "params": False, "kinds": {}, "why": "",
                                        "places": []})
                r["params"] |= params
                r["kinds"][kind] = r["kinds"].get(kind, 0) + 1
                if why and not r["why"]:
                    r["why"] = why
                r["places"].append("%s:%d" % (rel, no))
    for r in rows.values():
        # строка хоть раз у игрока — переводим; иначе служебная, если везде служебная
        k = r["kinds"]
        r["kind"] = "player" if "player" in k else ("check" if "check" in k else "internal")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    order = {"item": 0, "sign": 1, "ui": 2, "loading": 3, "message": 4}
    korder = {"player": 0, "check": 1, "internal": 2}
    items = sorted(rows.items(), key=lambda kv: (korder[kv[1]["kind"]], order[kv[1]["group"]], kv[1]["places"][0]))
    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["n", "kind", "group", "params", "count", "ru", "en", "note", "places"])
        for n, (t, r) in enumerate(items, 1):
            places = r["places"]
            shown = "; ".join(places[:6]) + (" …+%d" % (len(places) - 6) if len(places) > 6 else "")
            note = r["why"] if r["kind"] != "player" else ""
            w.writerow([n, r["kind"], r["group"], "yes" if r["params"] else "", len(places), t, "", note, shown])
    stats = {}
    for _, r in items:
        key = (r["kind"], r["group"])
        stats[key] = stats.get(key, 0) + 1
    for kind in ("player", "check", "internal"):
        sel = [r for _, r in items if r["kind"] == kind]
        print(kind, len(sel), {g: c for (k, g), c in stats.items() if k == kind},
              "со вставками:", sum(1 for r in sel if r["params"]), "мест:", sum(len(r["places"]) for r in sel))
    pl = [t for t, r in items if r["kind"] == "player"]
    print("игроку: символов", sum(len(t) for t in pl), "слов", sum(len(t.split()) for t in pl),
          "файлов", len({p.rsplit(":", 1)[0] for _, r in items if r["kind"] == "player" for p in r["places"]}))
    print("->", OUT)


if __name__ == "__main__":
    main()
