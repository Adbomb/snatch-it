"""D105: русский текст игрока в коде — только служебный.

Ищет строки с кириллицей в src/ так же, как выгрузка П1 (scripts/localization/extract_strings.py: без комментариев,
тестов, DevTools, клипов и журнала). Строка, которую выгрузка считает строкой игрока, допустима, только если в
docs/localization/strings_P2.csv она служебная (kind internal или check) — её игрок не видит. Остальное — ошибка: текст
игры должен быть английским (D105).

Запуск: python scripts/localization/check_ru.py [часть пути …] — печатает места и число; код выхода 1, если нашлось.
Используется и в scripts/check_project.py (функция find). Зависит только от стандартной библиотеки.
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract_strings as ex  # noqa: E402

P2 = os.path.join(ex.ROOT, "docs", "localization", "strings_P2.csv")


def allowed():
    rows = csv.DictReader(open(P2, encoding="utf-8-sig"))
    return {r["ru"] for r in rows if r["kind"] in ("internal", "check")}


def find(filters=()):
    ok = allowed()
    found = []
    for dp, _, files in os.walk(ex.SRC):
        for f in sorted(files):
            if not f.endswith(".luau"):
                continue
            path = os.path.join(dp, f).replace("\\", "/")
            rel = os.path.relpath(path, ex.ROOT).replace("\\", "/")
            if any(k in "/" + rel for k in ex.SKIP_PATH):
                continue
            if filters and not any(x in rel for x in filters):
                continue
            with open(path, encoding="utf-8") as fh:
                code = ex.blank_comments(ex.strip_block_comments(fh.read()))
            spans = ex.log_spans(code)
            for m in ex.LIT.finditer(code):
                t = m.group(1) if m.group(1) is not None else m.group(2)
                if not t or not ex.CYR.search(t) or t in ok:
                    continue
                a, b = m.start(), m.end()
                in_log = any(x <= a < y for x, y in spans)
                kind, _ = ex.kind_of(rel, t, code, a, b, in_log)
                if kind == "player":
                    found.append((rel, code.count("\n", 0, a) + 1, t))
    return found


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    hits = find(sys.argv[1:])
    for rel, line, t in hits:
        print(f"{rel}:{line}: «{t}»")
    print(f"русских строк игрока: {len(hits)}")
    sys.exit(1 if hits else 0)
