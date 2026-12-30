#!/usr/bin/env bash
set -euo pipefail

# mill runs a workflow's check scripts as itself, beside its credentials. So each one has to go through
# mill-box, and do nothing without it. A new script in mill/workflows is held to this too.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/box"
# Says what it was asked to run, and which of mill's own variables came with it. Runs nothing.
cat >"$TMP/box/mill-box" <<STUB
#!/bin/sh
echo "\$* socket=\${WORKSPACE_SOCKET:-none} token=\${STEP_TOKEN:-none}" >"$TMP/boxed"
exit 1
STUB
chmod +x "$TMP/box/mill-box"
export WORKSPACE_SOCKET=/nope.sock STEP_TOKEN=step
fails=0
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else
    echo "FAIL $1: want [$2] got [$3]"
    fails=$((fails + 1))
  fi
}
git init -q "$TMP/repo"
cd "$TMP/repo"
for script in "$here"/../../workflows/*/scripts/*; do
  case $script in *.sh | *.cjs | *.py) continue ;; esac
  name=${script#*/workflows/}
  rm -f "$TMP/boxed"
  rc=0
  PATH=/usr/bin:/bin "$script" >"$TMP/out" 2>&1 || rc=$?
  check "$name does nothing without the box" "127 yes" "$rc $(grep -q 'mill-box' "$TMP/out" && echo yes || echo no)"
  rc=0
  PATH=$TMP/box:/usr/bin:/bin "$script" >"$TMP/out" 2>&1 || rc=$?
  # open-pr goes on with mill's token once the box has passed the text, so the box doesn't get it.
  case $name in */open-pr) mine="socket=none token=none" ;; *) mine="socket=/nope.sock token=step" ;; esac
  check "$name runs in the box, and fails when that does" "1 $script --boxed $mine" "$rc $(cat "$TMP/boxed" 2>/dev/null)"
done
[ "$fails" -eq 0 ] || exit 1
