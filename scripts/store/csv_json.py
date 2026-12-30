"""Таблица перевода src/localization/Game.csv — в JSON на stdout: список { Key, Source, ru }.

Для проверок Lune, которым нужны тексты игры (scripts/lune/check_store_view.luau): своего чтения CSV с кавычками у Lune нет.
Запуск из корня репозитория: python scripts/store/csv_json.py.
"""

import csv
import json
import sys

with open("src/localization/Game.csv", encoding="utf-8-sig", newline="") as f:
    rows = [{"Key": r["Key"], "Source": r["Source"], "ru": r["ru"]} for r in csv.DictReader(f)]
sys.stdout.buffer.write(json.dumps(rows).encode("ascii"))
