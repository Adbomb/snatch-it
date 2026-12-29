#!/bin/bash
# blend.sh <сценарий.py> [аргументы сценария…] — Blender 5 без окна, в общей очереди: на всём компьютере не больше пяти сразу (правило владельца).
# Очередь общая для всех чатов — папка C:/Users/uzhgb/snatch-it-tools/blender_slots. BLEND_TIMEOUT — предел в секундах (420).
Q=/c/Users/uzhgb/snatch-it-tools/blender_slots; T=${BLEND_TIMEOUT:-420}; slot=
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
mkdir -p "$Q"
while [ -z "$slot" ]; do
  for i in 1 2 3 4 5; do
    s=$Q/$i
    # место брошено: срок записан и вышел или записи нет дольше 12 минут
    if [ -f "$s/until" ]; then [ "$(date +%s)" -gt "$(cat "$s/until" 2>/dev/null || echo 9999999999)" ] && rm -f "$s/until" && rmdir "$s" 2>/dev/null
    elif [ -n "$(find "$s" -maxdepth 0 -mmin +12 2>/dev/null)" ]; then rmdir "$s" 2>/dev/null; fi
    mkdir "$s" 2>/dev/null && slot=$s && break
  done
  [ -z "$slot" ] && sleep 2
done
echo $(( $(date +%s) + T + 30 )) > "$slot/until"
trap 'rm -f "$slot/until"; rmdir "$slot" 2>/dev/null' EXIT
f=$1; shift
timeout "$T" "/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe" --background --factory-startup --python "$(cygpath -m "$f")" -- "$@"
