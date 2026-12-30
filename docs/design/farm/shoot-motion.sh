#!/bin/bash
# shoot-motion.sh <WxH> <out dir> <beat:seconds>...: freeze frames of 06-motion.html
D=$(cd "$(dirname "$0")" && pwd); S=$1; O=$2; shift 2
B=$(ls -d ~/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell | tail -1)
[ "${S%x*}" -lt 600 ] && G=phone || G=wide
for f in "$@"; do "$B" --headless --no-sandbox --hide-scrollbars --window-size=${S/x/,} --screenshot="$O/$G-${f/:/-}.png" "file://$D/06-motion.html?b=${f%:*}&s=${f#*:}&g=$G" 2>/dev/null; done
