#!/bin/bash
# shoot-cast.sh <WxH> <out dir> <seconds>...: freeze frames of 10-cast.html, and any script errors
D=$(cd "$(dirname "$0")" && pwd); S=$1; O=$2; shift 2
B=$(ls -d ~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell | tail -1)
for t in "$@"; do "$B" --headless --no-sandbox --hide-scrollbars --enable-logging=stderr --virtual-time-budget=3000 --window-size="${S/x/,}" --screenshot="$O/cast-${S%x*}-$t.png" "file://$D/10-cast.html?t=$t" 2>&1 | grep -i "uncaught"; done
