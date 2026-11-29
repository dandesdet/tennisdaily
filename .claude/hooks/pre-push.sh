#!/bin/sh
# PreToolUse(Bash): перед git push запускает scripts/precheck.py и блокирует пуш при ошибках.
cmd=$(python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("command",""))')
case "$cmd" in *"git push"*) ;; *) exit 0 ;; esac
cd "$CLAUDE_PROJECT_DIR" || exit 0
out=$(python3 scripts/precheck.py 2>&1) && exit 0
printf 'Пуш остановлен, scripts/precheck.py нашёл ошибки:\n%s\n' "$out" >&2
exit 2
