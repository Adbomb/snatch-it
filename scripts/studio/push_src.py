"""Перенос src/ в открытую Studio без плагина Rojo (плагин висит на «Connect», владельца нет; BUGS «Перенос без Rojo»).

  python scripts/studio/push_src.py            собрать src/ в content/textures/snatch_push.rbxm запущенной Studio
  → в Studio (Edit, execute_luau) — одна строка, она переносит только отличия и сверяет всё (scripts/studio/push_src.luau):
    local box = game:GetObjects("rbxasset://textures/snatch_push.rbxm")[1] return require(box.Push)(box)
  python scripts/studio/push_src.py --clean    убрать файл

Собирает rojo build (сервер не нужен), пути берёт из default.project.json. Папка другая (рабочее дерево другого чата) —
--root <папка>. Когда плагин подключён, не нужно: Rojo переносит сам."""
import argparse, json, os, subprocess, sys, tempfile

ap = argparse.ArgumentParser()
ap.add_argument("--clean", action="store_true")
ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
a = ap.parse_args()

ask = "(Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue | Select-Object -First 1).Path"
exe = subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, text=True).stdout.strip()
if not exe:
    sys.exit("Studio не запущена")
out = os.path.join(os.path.dirname(exe), "content", "textures", "snatch_push.rbxm")
if a.clean:
    if os.path.exists(out):
        os.remove(out)
    sys.exit("убрано")

root = os.path.abspath(a.root)
tree = json.load(open(os.path.join(root, "default.project.json"), encoding="utf-8"))["tree"]
box = {"$className": "Folder"}


def walk(node, path):
    if "$path" in node:  # имя узла — место в Studio: «ServerScriptService.Server»
        box[".".join(path)] = {"$path": os.path.join(root, node["$path"]).replace("\\", "/")}
        return
    for key, child in node.items():
        if not key.startswith("$") and isinstance(child, dict):
            walk(child, path + [key])


walk(tree, [])
here = os.path.dirname(os.path.abspath(__file__))
box["Push"] = {"$path": os.path.join(here, "push_src.luau").replace("\\", "/")}
with tempfile.TemporaryDirectory() as tmp:
    project = os.path.join(tmp, "push.project.json")
    json.dump({"name": "SnatchPush", "tree": box}, open(project, "w", encoding="utf-8"))
    rojo = os.path.join(os.path.expanduser("~"), ".aftman", "bin", "rojo.exe")
    done = subprocess.run([rojo, "build", project, "-o", out], capture_output=True, text=True, cwd=root)
    if done.returncode:
        sys.exit(done.stderr or done.stdout)
print(f"собрано: {out}, {os.path.getsize(out) // 1024} КБ, узлы: {', '.join(k for k in box if k[0] != '$')}")
print('дальше — execute_luau (Edit): local box = game:GetObjects("rbxasset://textures/snatch_push.rbxm")[1] return require(box.Push)(box)')
print("потом --clean")
