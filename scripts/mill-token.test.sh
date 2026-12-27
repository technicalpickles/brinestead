#!/usr/bin/env bash
# shellcheck disable=SC2016 # wait_for evals its argument
set -euo pipefail

# Runs scripts/mill-token with the real github-app-token and openssl, a throwaway key, stubs for op,
# curl, systemctl and systemd-notify, and a clock that each stubbed sleep moves.
# scripts/mill-vm-bootstrap --drill runs the same script in its real unit, in the VM.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
pid=''
cleanup() {
  [ -z "$pid" ] || kill "$pid" 2>/dev/null || true
  jobs -p | xargs kill 2>/dev/null || true
  pkill -f "$TMP/bin/sleep" 2>/dev/null || true
  rm -rf "$TMP"
}
trap cleanup EXIT

mkdir -p "$TMP/bin"
openssl genrsa -out "$TMP/key.pem" 2048 2>/dev/null
echo stub-service-account-token >"$TMP/op-token"
echo stub-claude-token >"$TMP/claude-token"
real_sleep=$(command -v sleep)

cat >"$TMP/bin/op" <<STUB
#!/usr/bin/env bash
printf 'op %s\n' "\$*" >>"$TMP/argv"
[ ! -e "$TMP/op-broken" ] && [ "\${OP_SERVICE_ACCOUNT_TOKEN:-}" = stub-service-account-token ] || exit 1
case "\$*" in
  "read op://mill-runner/github-app/client-id") echo Iv1.stub ;;
  "read op://mill-runner/github-app/private-key.pem") cat "$TMP/key.pem" ;;
  *) exit 1 ;;
esac
STUB
cat >"$TMP/bin/curl" <<STUB
#!/usr/bin/env bash
printf 'curl %s\n' "\$*" >>"$TMP/argv"
header=\$(cat)
case "\$*" in
  *"https://api.github.com/app") printf '{"slug":"stub-app","permissions":{"metadata":"read","contents":"write"}}\n%s' "\$(cat "$TMP/app-code")" ;;
  *"https://api.github.com/app/installations") printf '%s\n200' "\$(cat "$TMP/installations")" ;;
  *"/users/technicalpickles/installation") printf '{"id":7}\n200' ;;
  *"/app/installations/7/access_tokens")
    while [ "\$1" != -d ]; do shift; done
    printf '%s\n' "\$2" >>"$TMP/bodies"
    printf '{"token":"ghs_stub%s"}\n201' "\$(wc -l <"$TMP/bodies" | tr -d ' ')" ;;
  *"-X DELETE"*"/installation/token") echo "\${header##* }" >>"$TMP/revoked"; [ ! -e "$TMP/github-down" ] ;;
  *) exit 1 ;;
esac
STUB
cat >"$TMP/bin/systemd-notify" <<STUB
#!/usr/bin/env bash
echo "\$* \$(cat "\$RUNTIME_DIRECTORY/forge-token")" >>"$TMP/ready"
STUB
# The ticks systemd says are up: the lines of $TMP/units.
cat >"$TMP/bin/systemctl" <<STUB
#!/usr/bin/env bash
case "\$*" in "list-units "*"--state=activating,active,deactivating,reloading mill-tick@*") ;; *) exit 64 ;; esac
[ ! -e "$TMP/systemd-broken" ] || exit 1
cat "$TMP/units" 2>/dev/null || true
STUB
# The VM has util-linux's flock. macOS has none, so this takes the same kernel lock on the same file.
if ! command -v flock >/dev/null; then
  cat >"$TMP/bin/flock" <<'STUB'
#!/usr/bin/env python3
import fcntl, sys
_, flag, fd = sys.argv
assert flag == "-n"
try:
    fcntl.flock(int(fd), fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(1)
STUB
fi
# One stubbed sleep is worth the seconds asked for, and waits for the test to allow it. Each start has
# a clock of its own, because a stopped script leaves its sleep behind, and that can still move a clock.
cat >"$TMP/bin/sleep" <<STUB
#!/usr/bin/env bash
touch "\$CLOCK/asleep"
until [ "\$(cat "\$CLOCK/now")" -lt "\$(cat "\$CLOCK/until")" ]; do $real_sleep 0.02; done
echo \$((\$(cat "\$CLOCK/now") + \$1)) >"\$CLOCK/now.new" && mv "\$CLOCK/now.new" "\$CLOCK/now"
STUB
printf '#!/usr/bin/env bash\ncat "$CLOCK/now"\n' >"$TMP/bin/date"
# Says how long it was given, and with mint-hangs there, gives up as a real one would at the limit.
cat >"$TMP/bin/timeout" <<STUB
#!/usr/bin/env bash
echo "timeout \$1" >>"$TMP/limits"
[ ! -e "$TMP/mint-hangs" ] || exit 124
shift
exec "\$@"
STUB
chmod +x "$TMP/bin"/*
export PATH="$TMP/bin:$PATH"

fails=0
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else
    echo "FAIL $1: want [$2] got [$3]"
    fails=$((fails + 1))
  fi
}
lines() { if [ -e "$1" ]; then wc -l <"$1" | tr -d ' '; else echo 0; fi; }
wait_for() { for _ in $(seq 1 500); do if eval "$1"; then return 0; fi; "$real_sleep" 0.02; done; return 1; }

# start [op-broken]: run the script for one repository, with the clock stopped at 0 minutes.
start() {
  rm -rf "$TMP"/{run,argv,bodies,revoked,ready,op-broken,github-down,limits,mint-hangs,units,systemd-broken}
  mkdir "$TMP/run"
  mkdir -p "$TMP/state"
  [ $# -eq 0 ] || touch "$TMP/$1"
  export CLOCK
  CLOCK=$(mktemp -d "$TMP/clock.XXXXXX")
  echo 1000000 | tee "$CLOCK/now" >"$CLOCK/until"
  unit sb "$TMP/run" >"$TMP/out" 2>&1 &
  pid=$!
}
# unit <repo> <runtime directory>: the script as its unit starts it. Every one shares the state directory.
unit() {
  umask 027
  OP_TOKEN_FILE="$TMP/op-token" CLAUDE_TOKEN_FILE="$TMP/claude-token" RUNTIME_DIRECTORY="$2" \
    STATE_DIRECTORY="$TMP/state" exec "$here/mill-token" "$1"
}
# minutes <n>: let the clock run to n minutes, and the script get through what happens by then.
minutes() {
  echo $((1000000 + $1 * 60)) >"$CLOCK/until.new" && mv "$CLOCK/until.new" "$CLOCK/until"
  wait_for '[ "$(cat "$CLOCK/now")" -ge "$(cat "$CLOCK/until")" ] || ! kill -0 "$pid" 2>/dev/null'
  "$real_sleep" 0.5
}
ended() { rc=0; wait "$pid" || rc=$?; pid=''; }
token() { cat "$TMP/run/forge-token" 2>/dev/null || echo none; }

start
wait_for '[ -e "$TMP/ready" ]'
check "start: says ready once the token is there" "--ready ghs_stub1" "$(cat "$TMP/ready")"
check "start: the token is for one repository, with mill's permissions" \
  '{"repositories":["sb"],"permissions":{"contents":"write","pull_requests":"write","checks":"read","statuses":"read","metadata":"read"}}' \
  "$(cat "$TMP/bodies")"
check "start: other accounts can't read the file" "-rw-r-----" "$(find "$TMP/run/forge-token" -exec ls -l {} + | cut -c1-10)"
minutes 39
check "39 minutes: the same token" ghs_stub1 "$(token)"
minutes 41
check "41 minutes: a fresh one" ghs_stub2 "$(token)"
check "nothing but the two tokens in its directory" "claude-oauth forge-token" "$(cd "$TMP/run" && echo *)"
check "mill's Claude token is root's" "stub-claude-token -rw-r-----" \
  "$(cat "$TMP/run/claude-oauth") $(find "$TMP/run/claude-oauth" -exec ls -l {} + | cut -c1-10)"
kill -TERM "$pid"
echo 9999999999 >"$CLOCK/until"
ended
check "stop: exits 0, both files gone" "0 none " "$rc $(token) $(ls -A "$TMP/run")"
check "stop: both tokens revoked" "ghs_stub2 ghs_stub1" "$(tr '\n' ' ' <"$TMP/revoked" | sed 's/ $//')"
check "no secret in any argv or in the output" 0 \
  "$(cat "$TMP/argv" "$TMP/out" | grep -cE 'ghs_|stub-service-account-token|stub-claude-token|PRIVATE KEY|Bearer' || true)"

# --try-app needs only GitHub's token, so this still starts. The tick is what refuses.
mv "$TMP/claude-token" "$TMP/claude-token.away"
start
wait_for '[ -e "$TMP/ready" ]'
check "no Claude token: still starts, and says no run can" "ghs_stub1 no 1" \
  "$(token) $([ -e "$TMP/run/claude-oauth" ] && echo yes || echo no) $(grep -c 'no Claude token at .*, so no run can start' "$TMP/out")"
kill -TERM "$pid"
echo 9999999999 >"$CLOCK/until"
ended
mv "$TMP/claude-token.away" "$TMP/claude-token"

start
wait_for '[ -e "$TMP/ready" ]'
touch "$TMP/op-broken"
minutes 45
check "renewal fails: keeps the old token and tries again" "ghs_stub1 yes" \
  "$(token) $(kill -0 "$pid" 2>/dev/null && echo yes || echo no)"
rm "$TMP/op-broken"
minutes 47
check "renewal works again: a fresh one" ghs_stub2 "$(token)"
touch "$TMP/op-broken" "$TMP/github-down"
minutes 110
ended
check "renewal keeps failing: exits 1 before the hour, file gone" "1 none 1" \
  "$rc $(token) $(grep -c "minutes old and can't be renewed" "$TMP/out")"
check "GitHub can't be reached to revoke: says so" yes "$(grep -q 'could not revoke' "$TMP/out" && echo yes || echo no)"

start op-broken
ended
check "first token fails: exits 1, never says ready, no file" "1 0 none" "$rc $(lines "$TMP/ready") $(token)"

start
wait_for '[ -e "$TMP/ready" ]'
check "each mint has a time limit" "timeout 120" "$(sort -u "$TMP/limits")"
touch "$TMP/mint-hangs"
minutes 45
check "a mint that runs out of time: keeps the old token and tries again" "ghs_stub1 yes" \
  "$(token) $(kill -0 "$pid" 2>/dev/null && echo yes || echo no)"
minutes 60
ended
check "and stops before the hour" "1 none" "$rc $(token)"

# back <minutes>: the clock jumps back that far, then one stubbed sleep happens.
back() {
  local now
  now=$(($(cat "$CLOCK/now") - $1 * 60))
  echo $((now + 30)) >"$CLOCK/until.new" && echo "$now" >"$CLOCK/now.new"
  mv "$CLOCK/until.new" "$CLOCK/until" && mv "$CLOCK/now.new" "$CLOCK/now"
  wait_for '[ "$(cat "$CLOCK/now")" -ge "$(cat "$CLOCK/until")" ] || ! kill -0 "$pid" 2>/dev/null'
  "$real_sleep" 0.5
}
start
wait_for '[ -e "$TMP/ready" ]'
back 60
check "the clock goes back an hour: renews at once" ghs_stub2 "$(token)"
touch "$TMP/op-broken"
back 60
ended
check "and when that renewal fails: exits 1, file gone" "1 none" "$rc $(token)"

start
wait_for '[ -e "$TMP/ready" ]'
mkdir "$TMP/run/forge-token.new"
minutes 41
ended
check "the file can't be written: exits 1 after one mint, file gone" "1 2 none" "$rc $(lines "$TMP/bodies") $(token)"
check "  and every token it minted is revoked" "ghs_stub1 ghs_stub2" "$(sort "$TMP/revoked" | tr '\n' ' ' | sed 's/ $//')"

# One repository at a time. Every token is readable by mill, so a second one would be in reach of the
# first one's model.
other_pid=''
# other <repo>: another repository's unit, started beside whatever runs.
other() {
  rm -rf "$TMP/run.$1"
  mkdir "$TMP/run.$1"
  unit "$1" "$TMP/run.$1" >"$TMP/out.$1" 2>&1 &
  other_pid=$!
}
# held <repo>: sets state to running when that unit got a token and stays up, or to how it ended.
held() {
  wait_for '[ -s "$TMP/run.'"$1"'/forge-token" ] || ! kill -0 "$other_pid" 2>/dev/null' || true
  if [ -s "$TMP/run.$1/forge-token" ]; then state=running; else rc=0; wait "$other_pid" || rc=$?; state="exit $rc"; fi
}
drop() { kill -TERM "$other_pid" 2>/dev/null || true; echo 9999999999 >"$CLOCK/until"; wait "$other_pid" || true; other_pid=''; }

start
wait_for '[ -e "$TMP/ready" ]'
other dotfiles
held dotfiles
check "a second repository while one is held: refused" "exit 1" "$state"
check "  with no token, nothing minted and nothing said ready" "no 1 1" \
  "$([ -e "$TMP/run.dotfiles/forge-token" ] && echo yes || echo no) $(lines "$TMP/bodies") $(lines "$TMP/ready")"
check "  and it says why" 1 "$(grep -c "no token for dotfiles: another repository's token is held" "$TMP/out.dotfiles" || true)"
check "  and the first keeps its token" ghs_stub1 "$(token)"
drop

# killed: the script, outright, once it's asleep. A command it's still running would hold the lock a moment
# longer. In the VM, systemd kills those with it.
killed() {
  wait_for '[ -e "$CLOCK/asleep" ]'
  kill -KILL "$pid"
  ended 2>/dev/null
}

# A crash leaves nothing to clear: the kernel drops the lock with the process.
killed
other dotfiles
held dotfiles
check "after the first is killed outright, the second gets one" running "$state"
drop

start
wait_for '[ -e "$TMP/ready" ]'
kill -TERM "$pid"
echo 9999999999 >"$CLOCK/until"
ended
other dotfiles
held dotfiles
check "after the first stops, the second gets one" running "$state"
drop

# A tick can outlive its token unit: one that dies leaves systemd to stop the tick, and the model
# runs until that's done.
for unit_line in "mill-tick@sb.service loaded deactivating stop-sigterm mill tick on sb" \
  "mill-tick@sb.service loaded activating start mill tick on sb"; do
  start
  wait_for '[ -e "$TMP/ready" ]'
  killed
  echo "$unit_line" >"$TMP/units"
  other dotfiles
  what=${unit_line#*loaded }
  held dotfiles
  check "no token while another's tick is up (${what%% *})" "exit 1" "$state"
  check "  and it names the tick" 1 "$(grep -c 'no token for dotfiles: mill-tick@sb.service is still up' "$TMP/out.dotfiles" || true)"
  drop
done
other sb
held sb
check "its own tick being up is no reason to refuse" running "$state"
drop
rm "$TMP/units"
touch "$TMP/systemd-broken"
other dotfiles
held dotfiles
check "no token when systemd can't say which ticks are up" "exit 1" "$state"
drop
rm "$TMP/systemd-broken"

# Started at the same instant, as a tick by hand beside the Mac's: one gets the token.
for round in 1 2 3 4 5; do
  rm -rf "$TMP"/{bodies,ready,race}
  CLOCK=$(mktemp -d "$TMP/clock.XXXXXX")
  export CLOCK
  echo 1000000 | tee "$CLOCK/now" >"$CLOCK/until"
  racers=()
  for repo in a b c d; do
    mkdir -p "$TMP/race/$repo"
    unit "$repo" "$TMP/race/$repo" >"$TMP/race/$repo.out" 2>&1 &
    racers+=($!)
  done
  wait_for '[ "$(cat "$TMP"/race/*.out | grep -c "another repository")" = 3 ] && [ -s "$TMP/ready" ]' || true
  check "round $round, four at once: one token" "1 3 1" \
    "$(find "$TMP/race" -name forge-token | wc -l | tr -d ' ') $(cat "$TMP"/race/*.out | grep -c 'another repository' || true) $(lines "$TMP/bodies")"
  kill -TERM "${racers[@]}" 2>/dev/null || true
  echo 9999999999 >"$CLOCK/until"
  wait "${racers[@]}" || true
done

# github-app-token --check: says what the App is and where it's installed, and never asks for a token.
for case in '200|[]|0 app: stub-app permissions: contents=write,metadata=read installed on: nothing ' \
  '200|[{"account":{"login":"someone"},"repository_selection":"selected"}]|0 app: stub-app permissions: contents=write,metadata=read installed on: someone (selected repositories) ' \
  '401|[]|1 '; do
  IFS='|' read -r code installations want <<<"$case"
  echo "$code" >"$TMP/app-code"
  echo "$installations" >"$TMP/installations"
  rm -f "$TMP"/{argv,bodies,op-broken}
  rc=0
  out=$(OP_SERVICE_ACCOUNT_TOKEN=stub-service-account-token "$here/github-app-token" --vault mill-runner --check 2>/dev/null) || rc=$?
  check "check, GitHub says $code $installations" "$want" "$rc $(tr '\n' ' ' <<<"$out" | sed 's/^ $//')"
  check "  and mints nothing, with no secret in an argv" "0 0" \
    "$(lines "$TMP/bodies") $(grep -cE 'access_tokens|PRIVATE KEY|Bearer' "$TMP/argv" || true)"
done

# What github-app-token refuses, before it reads anything.
for args in '--permissions contents=write,workflows=write sb' '--permissions workflows=read sb' \
  '--permissions contents=admin sb' '--permissions {} sb' '--vault ../x sb' '--vault a/b sb' '--vault sb' \
  '--owner x sb' '--vault mill-runner' '--vault mill-runner sb cq' '--check sb'; do
  rm -f "$TMP/argv"
  rc=0
  # shellcheck disable=SC2086 # the words are the arguments
  "$here/github-app-token" $args >/dev/null 2>&1 || rc=$?
  check "minter refuses [$args]" "1 0" "$rc $(lines "$TMP/argv")"
done

[ "$fails" -eq 0 ] || exit 1
