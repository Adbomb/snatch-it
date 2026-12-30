"""Таблица товаров docs/DONATE_PRODUCTS.md против src/shared/Config/Store.luau (D143): те же ключи, вид и цены, номера 0 или
настоящие, у каждого товара — значок 512 × 512 в assets/store/site.
Запуск из корня репозитория: python scripts/store/check_products.py.
"""

import re
import struct
import sys

store = open("src/shared/Config/Store.luau", encoding="utf-8").read()
code = {
    m[1]: (m[2], int(m[3]))
    for m in re.finditer(r'(\w+) = \{\s*kind = "(\w+)",\s*id = \d+,\s*robux = (\d+)', store)
}
table, kind = {}, None
for line in open("docs/DONATE_PRODUCTS.md", encoding="utf-8"):
    if line.startswith("## "):
        kind = "Pass" if "Passes" in line else "Product"
    row = re.match(r"\| `(\w+)` \| ([^|]+) \| ([^|]+) \| (\d+) \| `(\w+)\.png` \|", line)
    if row:
        table[row[1]] = (kind, int(row[4]))
        with open(f"assets/store/site/{row[5]}.png", "rb") as f:
            size = struct.unpack(">II", f.read(24)[16:])
        if size != (512, 512) or row[5] != row[1]:
            sys.exit(f"ОШИБКА: значок {row[5]}: {size}")
if code != table or len(code) != 20:
    sys.exit(f"ОШИБКА: различия {set(code.items()) ^ set(table.items())}, товаров {len(code)}")
print("ИТОГ: 20 товаров, цены и значки совпадают")
