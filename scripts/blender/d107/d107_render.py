"""Очередь рендеров D107: запускает Blender для одного вида, по одному процессу на ПК (правило владельца: тяжёлое —
по одному), даже если команду дают несколько агентов пачки одновременно.

Что делает: берёт замок (файл в %TEMP%), ждёт, пока предыдущий рендер закончится, запускает
`blender --background --factory-startup --python d107_kit.py -- <папка> <slug> <режим>` с таймаутом 10 мин,
печатает строку D107_OK (треугольники, габариты) или ошибку с хвостом вывода Blender.
Результат: assets/concepts/monsters/d107/<slug>/<режим>/ (папка не в git).

Запуск: python scripts/blender/d107/d107_render.py <slug> [grey|color]
Зависит от: Blender 5.x (путь — переменная D107_BLENDER или Steam), d107_kit.py.
"""

import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BLENDER = os.environ.get("D107_BLENDER", r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe")
LOCK = os.path.join(tempfile.gettempdir(), "d107_blender.lock")
STALE = 900  # замок старше 15 мин — от упавшего процесса


def acquire():
    waited = 0
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return waited
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(LOCK) > STALE:
                    os.remove(LOCK)
                    continue
            except OSError:
                pass
            time.sleep(1.0)
            waited += 1


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # консоль Windows — cp1252
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    slug = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "grey"
    out = os.path.join(ROOT, "assets", "concepts", "monsters", "d107", slug, os.environ.get("D107_OUTSUB", mode))
    waited = acquire()
    try:
        t0 = time.time()
        r = subprocess.run([BLENDER, "--background", "--factory-startup", "--python",
                            os.path.join(HERE, "d107_kit.py"), "--", out, slug, mode],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        lines = (r.stdout + r.stderr).splitlines()
        ok = [ln for ln in lines if ln.startswith("D107_OK")]
        if ok and r.returncode == 0:
            print(ok[-1], f"| {time.time() - t0:.0f} с, ждал очередь {waited} с | {out}")
            gaps = [ln for ln in lines if ln.startswith(("D107_GAPS", "  ОТОРВАНО", "  ЧАСТЬ", "  ВИСИТ"))]
            if gaps:  # «тело целое» (d107_gaps.py): D107_GAPS_FAIL — есть оторванные куски, чинить до отчёта
                print("\n".join(gaps))
        else:
            print("D107_FAIL", slug, mode, "код", r.returncode)
            print("\n".join(lines[-40:]))
            sys.exit(1)
    finally:
        try:
            os.remove(LOCK)
        except OSError:
            pass


if __name__ == "__main__":
    main()
