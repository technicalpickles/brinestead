#!/usr/bin/env bash
set -euo pipefail

# scripts/mill-may-claim as mill runs it: mill's JSON on stdin, its answer on stdout. The real
# budget-check judges transcript files made here.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
failed=0
input='{"event":"claim","projects":["sb"],"labels":["mill-ready"],"running":0}'

printf 'timezone = "UTC"\n[[window]]\nhours = "00-24"\nidle_minutes = 30\n' >"$TMP/budget.toml"
mkdir "$TMP/empty" "$TMP/idle" "$TMP/busy"
touch -t 202601010000 "$TMP/idle/mac.jsonl"
touch "$TMP/busy/mac.jsonl"

# Limits no machine reaches, so only the case that tests one is stopped by it.
may() {
  "$here/mill-may-claim" --config "$TMP/budget.toml" --max-load 100000 --min-free-gb 0 "$@" <<<"$input"
}

expect() { # <name> <text the output holds> <args>...
  local name=$1 want=$2 out
  shift 2
  if out=$(may "$@" 2>&1) && [[ $out == *"$want"* ]]; then
    echo "ok: $name"
  else
    echo "FAIL: $name: $out"
    failed=1
  fi
}

expect "claims when idle" '"decision": "claim"' --transcripts "$TMP/idle"
expect "waits while Claude is in use" '"decision": "wait", "reason": "a transcript was written' --transcripts "$TMP/busy"
expect "waits with no time sent" 'none was ever sent' --transcripts "$TMP/empty"
sleep 2
expect "waits when the time sent is old" 'the last was' --transcripts "$TMP/idle" --sent-within 0.01
expect "waits on load" 'load is' --transcripts "$TMP/idle" --max-load -1
if [ -e /proc/meminfo ]; then
  expect "waits on memory" 'of memory is free' --transcripts "$TMP/idle" --min-free-gb 100000
fi

if out=$(may --transcripts "$TMP/idle" --config "$TMP/missing.toml" 2>"$TMP/err"); then
  echo "FAIL: a broken budget config answered: $out"
  failed=1
elif grep -q 'budget-check failed' "$TMP/err"; then
  echo "ok: fails when the budget can't be read"
else
  echo "FAIL: the wrong error: $(cat "$TMP/err")"
  failed=1
fi

exit "$failed"
