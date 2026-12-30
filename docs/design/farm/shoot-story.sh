#!/bin/bash
# shoot-story.sh <WxH> <out dir> <beat:seconds>...: freeze frames of 09-farm.html, and any script errors
D=$(cd "$(dirname "$0")" && pwd); S=$1; O=$2; shift 2
B=$(ls -d ~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell | tail -1)
for f in "$@"; do "$B" --headless --no-sandbox --hide-scrollbars --enable-logging=stderr --virtual-time-budget=1500 --window-size="${S/x/,}" --screenshot="$O/story-${S%x*}-${f/:/-}.png" "file://$D/09-farm.html?b=${f%:*}&s=${f#*:}" 2>&1 | grep -i "uncaught"; done
