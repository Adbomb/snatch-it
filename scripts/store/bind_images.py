"""Номера загруженных картинок магазина (D143) → src/shared/Config/StoreImages.luau.

Вход — assets/store/ids.json: { "arm": 123, … }, номера только из ответов загрузки upload_image (дописываются после каждой
пачки). Чужое имя, повтор номера или не число — ошибка, файл не меняется; печатает, каких картинок ещё нет.
Запуск из корня репозитория: python scripts/store/bind_images.py.
"""

import json
import re
import sys

PATH = "src/shared/Config/StoreImages.luau"
ids = json.load(open("assets/store/ids.json", encoding="utf-8"))
text = open(PATH, encoding="utf-8", newline="").read()
names = re.findall(r"^\t(\w+) = \d+,", text, re.M)
unknown = [n for n in ids if n not in names]
wrong = [n for n, i in ids.items() if not isinstance(i, int) or i < 10**6]
if unknown or wrong or len(set(ids.values())) != len(ids):
    sys.exit(f"ОШИБКА: нет в StoreImages {unknown}, не номер {wrong}, повторов {len(ids) - len(set(ids.values()))}")
for name, number in ids.items():
    text = re.sub(rf"^(\t{name} = )\d+,", rf"\g<1>{number},", text, flags=re.M)
open(PATH, "w", encoding="utf-8", newline="").write(text)
print(f"ИТОГ: вписано {len(ids)} из {len(names)}, нет: {[n for n in names if n not in ids]}")
