#!/bin/bash
# commit.sh "сообщение" файлы… — commit только этих файлов, затем поверх свежего main и push в main; рядом работают другие чаты.
# Запускать из корня своей копии репозитория (основной папки или worktree). Никаких force push.
export GIT_AUTHOR_NAME=Claude GIT_AUTHOR_EMAIL=noreply@anthropic.com GIT_COMMITTER_NAME=Claude GIT_COMMITTER_EMAIL=noreply@anthropic.com
m="$1"; shift; ok=
for i in 1 2 3 4 5; do
  git add -- "$@" && git commit -q -m "$m" -m "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>" --only -- "$@" && ok=1 && break
  sleep 3
done
[ -n "$ok" ] || { echo "commit не прошёл"; exit 1; }
for i in 1 2 3 4 5; do
  git fetch -q origin main
  git rebase -q --autostash origin/main || { git rebase --abort; echo "rebase не прошёл: чужая правка в тех же строках — слить руками"; exit 1; }
  git push -q origin HEAD:main && { git log --oneline -1; exit 0; }
  sleep 3
done
echo "push не прошёл"; exit 1
