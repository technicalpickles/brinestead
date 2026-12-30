#!/bin/bash
# shoot-day.sh <WxH> <out dir> <moment 0-4>...: stills of 07c-farm.html, and any script errors
D=$(cd "$(dirname "$0")" && pwd); S=$1; O=$2; shift 2
B=$(ls -d ~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell | tail -1)
for m in "$@"; do "$B" --headless --no-sandbox --hide-scrollbars --enable-logging=stderr --virtual-time-budget=3000 --window-size="${S/x/,}" --screenshot="$O/day-${S%x*}-$m.png" "file://$D/07c-farm.html?m=$m" 2>&1 | grep -i "uncaught"; done
