#!/bin/bash
# shoot-page.sh <name> <WxH>: render <name>.html to <name>.png
D=$(cd "$(dirname "$0")" && pwd)
B=$(ls -d ~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell | tail -1)
"$B" --headless --no-sandbox --hide-scrollbars --force-device-scale-factor=1.5 --window-size=${2/x/,} --screenshot="$D/$1.png" "file://$D/$1.html" 2>/dev/null
