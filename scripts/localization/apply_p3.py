"""D105 П3: замена русских строк игрока в коде на английские из docs/localization/strings_P2.csv.

Меняет только строки без вставок (params пусто) и только на тех местах файл:строка, что записаны в CSV: литерал "ru"
→ "en" (в одинарных кавычках — тоже, если в en нет апострофа). Строки со вставками переводятся руками (Loc.Msg).
Ничего не нашлось на месте — строка в отчёт, файл не трогается в этом месте.

Запуск: python scripts/localization/apply_p3.py <путь или часть пути> [...]  (без аргументов — все файлы)
Зависит только от стандартной библиотеки.
"""

import csv
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CSV = os.path.join(ROOT, "docs", "localization", "strings_P2.csv")


def lua_quote(text, quote):
    if quote == "'" and "'" in text:
        quote = '"'
    return quote + text.replace("\\", "\\\\").replace(quote, "\\" + quote) + quote


def main(filters):
    rows = [r for r in csv.DictReader(open(CSV, encoding="utf-8-sig")) if r["kind"] == "player" and not r["params"]]
    by_file = defaultdict(list)
    for r in rows:
        for place in r["places"].split(";"):
            place = place.strip()
            if not place:
                continue
            path, line = place.rsplit(":", 1)
            if filters and not any(f in path for f in filters):
                continue
            by_file[path].append((int(line), r))
    done, missed = 0, []
    for path, items in sorted(by_file.items()):
        full = os.path.join(ROOT, path)
        with open(full, encoding="utf-8", newline="") as f:
            lines = f.read().split("\n")
        changed = False
        for line, r in items:
            text = lines[line - 1]
            hit = False
            for quote in ('"', "'"):
                old = quote + r["ru"] + quote
                if old in text:
                    text = text.replace(old, lua_quote(r["en"], quote))
                    hit = True
            if hit:
                lines[line - 1] = text
                changed = True
                done += 1
            else:
                missed.append(f"{path}:{line}  n={r['n']}  «{r['ru']}»")
        if changed:
            with open(full, "w", encoding="utf-8", newline="") as f:
                f.write("\n".join(lines))
    print(f"заменено мест: {done}")
    for m in missed:
        print("не найдено:", m)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
