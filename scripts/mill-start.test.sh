#!/usr/bin/env bash
set -euo pipefail

# scripts/mill-start against a stub orb. What it sends to root in the VM runs here, with the VM's paths
# moved to temporary ones and a stub systemctl, and scripts/budget-check then judges the file it left.
# With several repositories the VM also runs a dry run of each: the real scripts/mill-tick, on a fixture
# backlog. Also the unit's own check that the time was sent just now.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/bin" "$TMP/vm"
# Where the turn is kept. Each case has its own.
unset BRINED_ALMANAC_STATE

# The Mac's copy of mill-start, beside a stub mill-finish and mill-land, so no case reaches the real skift or GitHub.
host=$TMP/host/scripts
mkdir -p "$host"
cp "$here/mill-start" "$host/"
cat >"$host/mill-finish" <<'STUB'
#!/usr/bin/env python3
import os, sys
with open(os.environ["CASE"] + "/calls", "a") as f:
    f.write(" ".join(["mill-finish", *sys.argv[1:]]) + "\n")
print("stub mill-finish ran", flush=True)
sys.exit(1 if os.path.exists(os.environ["CASE"] + "/finish-fails") else 0)
STUB
# It keeps its calls apart from the rest, so the other cases can say what comes first.
cat >"$host/mill-land" <<'STUB'
#!/usr/bin/env python3
import os, sys
case = os.environ["CASE"]
with open(case + "/landed", "a") as f:
    f.write(f"mill-land {' '.join(sys.argv[1:])}, calls before it: {open(case + '/calls').read().splitlines()}\n")
sys.exit(1 if os.path.exists(case + "/land-fails") else 0)
STUB
# And a stub mill-validate, which nothing waits for. So it writes only in a case that made watch-validate, or
# it could still be writing while the clean-up deletes. Whoever sees validate-calls sees all it had to say. It
# goes on while hold-validate is there, and says so when nobody lets it go.
cat >"$host/mill-validate" <<'STUB'
#!/usr/bin/env python3
import os, sys, time
case = os.environ["CASE"]
print("stub mill-validate ran", flush=True)
if not os.path.exists(case + "/watch-validate"):
    sys.exit()
with open(case + "/validate-calls.new", "w") as f:
    f.write(" ".join([*sys.argv[1:], "leader" if os.getsid(0) == os.getpid() else "",
                      "after" if os.path.getsize(case + "/started") else ""]).rstrip() + "\n")
os.rename(case + "/validate-calls.new", case + "/validate-calls")
give_up = time.monotonic() + 60
while os.path.exists(case + "/hold-validate"):
    if time.monotonic() > give_up:
        open(case + "/never-let-go", "w").close()
        break
    time.sleep(0.05)
STUB

# The VM's checkout: the real tick, with a budget rule that says what the case says.
root=$TMP/root
mkdir -p "$root/scripts" "$root/mill"
cp "$here/mill-tick" "$root/scripts/"
cp "$here/../mill/skift.json" "$root/mill/"
cat >"$root/scripts/budget-check" <<'STUB'
#!/usr/bin/env bash
if [ -e "$CASE/budget-says-wait" ]; then
  echo '{"decision":"skip","idle_minutes":2,"reason":"a transcript was written 2m ago"}'
else echo '{"decision":"run","idle_minutes":90,"idle_minutes_required":30,"reason":"idle 90m"}'; fi
STUB
chmod +x "$root/scripts/budget-check"
for name in alpha beta; do
  printf '[[repo]]\nname = "technicalpickles/%s"\ntiers = ["active"]\nfair_game = ["mill"]\n\n' "$name"
done >"$root/tiers.toml"

unit=$here/../mill/vm/mill-tick@.service
budget_dir=$(sed -n 's/^Environment=ALMANAC_BUDGET_TRANSCRIPTS=//p' "$unit")

# Both stubs take what they answer from $CASE, the directory of the case being tested.
cat >"$TMP/bin/orb" <<STUB
#!/usr/bin/env bash
echo "\$*" >>"\$CASE/calls"
case "\$1" in
  status) exit "\$(cat "\$CASE/status")" ;;
  list) cat "\$CASE/list" ;;
  -m)
    [ ! -e "\$CASE/vm-broken" ] || { echo "connection refused" >&2; exit 1; }
    sed -e "s|$budget_dir|\$CASE/budget|g" -e "s|/etc/mill-tick/skift.env|$TMP/skift.env|g" \\
      -e "s|/opt/brined-almanac|$root|g" -e "s|PATH=/usr/local/bin|PATH=$TMP/vm:/usr/local/bin|g" \\
      | PATH="$TMP/vm:\$PATH" bash "\${@:6}" ;;
  *) exit 64 ;;
esac
STUB
# $CASE/up holds the lines of the units that are up. $CASE/up-later takes its place after one look.
cat >"$TMP/vm/systemctl" <<'STUB'
#!/usr/bin/env bash
if [ "$1" = list-units ]; then
  [ "$*" = "list-units --plain --no-legend --state=activating,active,deactivating,reloading mill-tick@* mill-token@*" ] || exit 64
  cat "$CASE/up" 2>/dev/null || true
  [ ! -e "$CASE/up-later" ] || mv "$CASE/up-later" "$CASE/up"
  exit
fi
echo "$*" >>"$CASE/started"
[ ! -e "$CASE/no-unit" ] || { echo "Unit not found." >&2; exit 5; }
STUB
# root's way to run the dry run as mill. It keeps the environment it was given, and adds where this
# case's fixtures and log are, so the tick writes nowhere else.
cat >"$TMP/vm/runuser" <<'STUB'
#!/usr/bin/env bash
[ "$1 $2 $3 $4 $5" = "-u mill -- env -i" ] || exit 64
shift 5
echo "${!#}" >>"$CASE/probed"
[ ! -e "$CASE/probe-fails-${!#}" ] || { echo "mill-tick: skift failed (rc=1): unavailable" >&2; exit 1; }
exec env -i CASE="$CASE" ALMANAC_MILL_LOG_DIR="$CASE/milllog" XDG_STATE_HOME="$CASE/milllog" "$@"
STUB
printf '#!/bin/sh\nshift\nexec "$@"\n' >"$TMP/vm/timeout"
# skift, as the dry run reads it: a project per repository, the marked nodes and the other open ones.
cat >"$TMP/vm/skift" <<'STUB'
#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
case, args = Path(os.environ["CASE"]), " ".join(sys.argv[1:])
def nodes(name):
    return json.loads((case / name).read_text()) if (case / name).exists() else []
if args.startswith("project list"):
    out = {"projects": [{"slug": s, "vcs_url": f"https://github.com/technicalpickles/{s}"} for s in ("alpha", "beta")]}
elif args.startswith("node list -l almanac"):
    out = {}
elif args.startswith("node list -l mill-ready"):
    out = {"nodes": nodes("marked.json")}
elif args.startswith("node list -p "):
    out = {"nodes": [n for n in nodes("marked.json") + nodes("gates.json") if n["reference"].startswith(sys.argv[4] + "#")]}
else:
    sys.exit(f"skift stub: not a read the tick makes: {args}")
print(json.dumps(out if out.get("nodes", True) else {}))
STUB
ln -s "$(python3 -c 'import sys; print(sys.executable)')" "$TMP/vm/python3"
echo "SKIFT_ADDRESS=http://skift.test:7777" >"$TMP/skift.env"
chmod +x "$TMP/vm"/{runuser,timeout,skift}
# The VM has GNU touch. macOS's has no "-d @<time>".
if ! touch -d @1 "$TMP/probe" 2>/dev/null; then
  cat >"$TMP/vm/touch" <<'STUB'
#!/usr/bin/env python3
import os, sys
_, flag, when, path = sys.argv
assert flag == "-d" and when[0] == "@"
open(path, "a").close()
os.utime(path, (int(when[1:]),) * 2)
STUB
  chmod +x "$TMP/vm/touch"
fi
chmod +x "$TMP/bin/orb" "$TMP/vm/systemctl"
export PATH="$TMP/bin:$PATH"

fails=0
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else
    echo "FAIL $1: want [$2] got [$3]"
    fails=$((fails + 1))
  fi
}
now=$(date +%s)
# transcript <path under projects> <time>
transcript() {
  mkdir -p "$(dirname "$CASE/projects/$1")"
  python3 -c 'import os, sys; open(sys.argv[1], "w").write("secret words"); os.utime(sys.argv[1], (int(sys.argv[2]),) * 2)' \
    "$CASE/projects/$1" "$2"
}
# A new case: a VM that runs and has had no time sent, and a Mac with no transcripts directory.
bare() {
  CASE=$(mktemp -d "$TMP/case.XXXXXX")
  export CASE BRINED_ALMANAC_STATE="$CASE/state"
  echo 0 >"$CASE/status"
  printf 'other-vm running\nmill-runner running ubuntu noble arm64\n' >"$CASE/list"
}
# The same, with two transcripts, the newest 40 minutes old.
new() {
  bare
  transcript a/old.jsonl $((now - 9000))
  transcript b/sub/new.jsonl $((now - 2400))
  transcript b/newer-but-no-transcript.txt "$now"
}
run() {
  : >"$CASE/calls"
  : >"$CASE/started"
  : >"$CASE/probed"
  rc=0
  "$host/mill-start" --transcripts "$CASE/projects" "$@" >"$CASE/out" 2>"$CASE/err" || rc=$?
}
lines() { wc -l <"$CASE/$1" | tr -d ' '; }
says() { if grep -qF -- "$1" "$CASE/$2"; then echo yes; else echo no; fi; }
idle() {
  "$here/budget-check" --transcripts "$CASE/budget" \
    --now "$(python3 -c 'import datetime, sys; print(datetime.datetime.fromtimestamp(int(sys.argv[1]), datetime.timezone.utc).isoformat())' "$now")" \
    | sed 's/.*"idle_minutes": \([0-9.]*\).*/\1/'
}

new
run sb
check "sends the newest time and starts the repository's tick" "0 start --no-block mill-tick@sb.service" \
  "$rc $(cat "$CASE/started")"
check "as root in mill-runner, with the time and the name as arguments" \
  "-m mill-runner -u root bash -s -- $((now - 2400)) sb" "$(grep '^-m' "$CASE/calls" | tail -1)"
check "the file is empty" "mac.jsonl 0" "$(ls "$CASE/budget") $(wc -c <"$CASE/budget/mac.jsonl" | tr -d ' ')"
check "the budget rule reads it, in the directory the unit names, as the Mac's idle time" 40.0 "$(idle)"
check "says what it did" yes "$(says "asked systemd to start mill-tick@sb.service" out)"
transcript c/now.jsonl $((now - 60))
run sb
check "a later send replaces the time" 1.0 "$(idle)"

new
run --dry-run sb
check "--dry-run says the time and calls no orb" "0 yes 0" \
  "$rc $(says "would send transcript time $((now - 2400))" out) $(lines calls)"

# refused <name> <what stderr says>: exit 1, the reason on stderr, and nothing run in the VM.
refused() { check "$1: no tick, and it says so" "1 yes no" "$rc $(says "$2" err) $(says "-m mill-runner" calls)"; }

bare
run sb
refused "no transcripts directory" "FAILED to start mill-tick@sb.service: no transcripts"
bare
mkdir "$CASE/projects"
run sb
refused "no transcripts in it" "no transcripts"
bare
transcript a/b.jsonl 0
run sb
refused "a transcript with no real time" "is in the future or not a time"
new
transcript c/d.jsonl $((now + 7200))
run sb
refused "a transcript from the future" "is in the future or not a time"
if [ "$(id -u)" != 0 ]; then
  new
  chmod 000 "$CASE/projects/b"
  run sb
  chmod 755 "$CASE/projects/b"
  refused "a directory it can't read, which might hold the newest" "could not read the transcripts"
fi

new
echo 1 >"$CASE/status"
run sb
refused "OrbStack not running" "OrbStack isn't running"
new
echo "mill-runner stopped ubuntu" >"$CASE/list"
run sb
refused "a stopped VM" "the VM mill-runner is stopped"
new
echo "mill-runner-2 running" >"$CASE/list"
run sb
refused "no such VM" "the VM mill-runner is missing"

new
touch "$CASE/vm-broken"
run sb
check "an unreachable VM: no tick, and it says so" "1 yes 0" "$rc $(says "connection refused" err) $(lines started)"
new
touch "$CASE/no-unit"
run sb
check "systemd refuses the start: it says so" "1 yes" "$rc $(says "Unit not found." err)"

new
# shellcheck disable=SC2016 # a name with a command in it, not a command
for name in "x;id" "a/b" ".." "x y" 'x$(id)' "" $'sb\nid' $'sb\n' "--nope"; do
  run "$name"
  check "refuses the repository name [${name//$'\n'/\\n}]" "2 0" "$rc $(lines calls)"
done

# The unit's ExecStartPre= that checks the time, run as systemd would, on this case's directory. "$$"
# is systemd's "$".
# pre <minutes>: ok when the tick may start, with that many minutes as the limit
pre() {
  local line
  line=$(sed -n '/ -cmin /s/^ExecStartPre=//p' "$unit" | sed "s|[\$][\$]|\$|g; s|$budget_dir|$CASE/budget|; s|-cmin -5|-cmin -$1|")
  [ -n "$line" ] || { echo "no ExecStartPre"; return; }
  if eval "$line" >/dev/null 2>&1; then echo ok; else echo refused; fi
}
new
check "the unit takes a time for 5 minutes" 1 "$(grep -c '^ExecStartPre=.* -cmin -5)' "$unit")"
check "the unit refuses to start with no time sent" refused "$(pre 5)"
run sb
check "the unit takes a time just sent, however old the time" ok "$(pre 5)"
# No test can set a change time, so this moves the limit instead. macOS's find counts an age of no
# seconds as less than no minutes.
sleep 1
check "the unit refuses a time sent longer ago than its limit" refused "$(pre 0)"

# --- finishing merged pull requests ------------------------------------------------------------------
new
run sb
check "runs mill-finish before it looks at the VM" "mill-finish" "$(head -1 "$CASE/calls")"
new
echo 1 >"$CASE/status"
run sb
check "  even when no tick can start" "1 mill-finish" "$rc $(head -1 "$CASE/calls")"
new
touch "$CASE/finish-fails"
run sb
check "mill-finish fails: said, and the tick still starts" "0 yes start --no-block mill-tick@sb.service"   "$rc $(says "mill-finish failed (1)" err) $(cat "$CASE/started")"
new
mv "$host/mill-finish" "$host/mill-finish.away"
run sb
mv "$host/mill-finish.away" "$host/mill-finish"
check "mill-finish missing: the tick still starts" "0 start --no-block mill-tick@sb.service" "$rc $(cat "$CASE/started")"

# --- landing approved pull requests ------------------------------------------------------------------
new
run sb
check "runs mill-land first" "mill-land , calls before it: []" "$(cat "$CASE/landed")"
new
touch "$CASE/land-fails"
run sb
check "mill-land fails: said, and the rest still runs" "0 yes mill-finish start --no-block mill-tick@sb.service" \
  "$rc $(says "mill-land failed (1)" err) $(head -1 "$CASE/calls") $(cat "$CASE/started")"
new
run --dry-run sb
check "a dry run doesn't run it" no "$([ -e "$CASE/landed" ] && echo yes || echo no)"

# --- checking merged work ----------------------------------------------------------------------------
# validating: waits for the stub to start, and prints how it was called. The limit is only for one that never does.
validating() {
  for _ in $(seq 600); do
    cat "$CASE/validate-calls" 2>/dev/null && return
    sleep 0.1
  done
}
new
touch "$CASE/watch-validate" "$CASE/hold-validate"
run sb
check "starts mill-validate, and doesn't wait for it" "0 still going" \
  "$rc $([ -e "$CASE/never-let-go" ] || echo still going)"
check "  after the tick, when idle, in a session launchd leaves alone" "--when-idle leader after" "$(validating)"
check "  with a log of its own" "no yes" \
  "$(says "stub mill-validate" out) $(grep -q 'stub mill-validate ran' "$CASE"/state*/mill-validate.log && echo yes)"
rm "$CASE/hold-validate"
new
touch "$CASE/watch-validate"
echo 1 >"$CASE/status"
run sb
check "  even when no tick can start" "1 --when-idle leader" "$rc $(validating)"
new
run --dry-run sb
# mill-start opens this log before it starts mill-validate, so there is nothing to wait for.
check "  not on a dry run" "0 no" "$rc $([ -e "$CASE/state/mill-validate.log" ] && echo yes || echo no)"

# --- several repositories ---------------------------------------------------------------------------
# marked <repo>...: each repository named has one node a person marked for mill.
marked() {
  python3 -c 'import json, sys
print(json.dumps([{"id": "01M9%022d" % i, "reference": name + "#1", "title": "do a thing", "status": "open",
                   "priority": "p2", "labels": ["mill-ready"], "ready": True} for i, name in enumerate(sys.argv[1:])]))' \
    "$@" >"$CASE/marked.json"
}
# waits <repo>: its node's run is at a gate, so the node is blocked and the gate is open.
waits() {
  python3 -c 'import json, sys
nodes = json.load(open(sys.argv[1]))
for n in nodes:
    if n["reference"].startswith(sys.argv[2] + "#"):
        n.update(ready=False, blocked=True)
print(json.dumps(nodes))' "$CASE/marked.json" "$1" >"$CASE/marked.new"
  mv "$CASE/marked.new" "$CASE/marked.json"
  printf '[{"reference": "%s#2", "status": "open", "labels": ["mill-gate"]}]' "$1" >"$CASE/gates.json"
}
# started: the repositories whose tick was asked for, in order, over the runs since new.
several() {
  run alpha beta
  sed -n 's/^start --no-block mill-tick@\(.*\)\.service$/\1/p' "$CASE/started" >>"$CASE/turns"
}
turns() { tr '\n' ' ' <"$CASE/turns" 2>/dev/null | sed 's/ $//'; }

new
marked alpha beta
several
check "both have a node: the first starts" "0 alpha" "$rc $(turns)"
check "  after a dry run of it alone" alpha "$(tr '\n' ' ' <"$CASE/probed" | sed 's/ $//')"
several
several
check "  and they take turns" "alpha beta alpha" "$(turns)"
check "  and the Mac's time was sent" 40.0 "$(idle)"

new
marked alpha beta
waits alpha
several
several
several
check "one waits at a gate: it never uses up the turn" "beta beta beta" "$(turns)"
marked alpha beta
rm "$CASE/gates.json"
several
check "  and has the next one once its gate is answered" "beta beta beta alpha" "$(turns)"

new
marked beta
several
several
check "one is idle: the other starts every time" "beta beta" "$(turns)"

new
several
check "neither has a node: no tick, and that's no error" "0 " "$rc $(turns)"
check "  saying why for each" "yes yes yes" "$(says "alpha: nothing to take" out) $(says "beta: nothing to take" out) $(says "skip: no repository has a node to take" out)"

# One always has work, and is running when the other's turn comes.
new
marked alpha beta
several
echo "mill-tick@alpha.service loaded activating start mill tick on alpha" >"$CASE/up"
several
check "a run in the first: the second's tick is skipped, cleanly" "0 alpha" "$rc $(turns)"
check "  and the log says why" yes "$(says "skip: mill-tick@alpha.service is up, and only one repository's tick runs at a time" out)"
check "  without a dry run" "" "$(cat "$CASE/probed")"
several
rm -f "$CASE/up"
several
check "  and once it ends, the second has the turn" "alpha beta" "$(turns)"

new
marked alpha beta
echo "mill-token@alpha.service loaded deactivating stop-sigterm GitHub App token for mill on alpha" >"$CASE/up"
several
check "a token that's still going away counts as up" "0 " "$rc $(turns)"
run beta
check "  for one repository too" "0 0 yes" "$rc $(lines started) $(says "skip: mill-token@alpha.service is up" out)"
run alpha
check "  but not against itself: systemd is asked as before" "0 start --no-block mill-tick@alpha.service" \
  "$rc $(cat "$CASE/started")"

# One comes up between the look and the start.
new
marked alpha beta
echo "mill-tick@beta.service loaded activating start mill tick on beta" >"$CASE/up-later"
several
check "a tick that appears after the look: not started" "0 " "$rc $(turns)"
check "  and it says why" yes "$(says "skip: mill-tick@beta.service is up" out)"
rm -f "$CASE/up"
several
check "  and the turn wasn't used" alpha "$(turns)"

new
marked alpha beta
touch "$CASE/budget-says-wait"
several
check "the budget rule says wait: no tick" "0 " "$rc $(turns)"
check "  after asking once, as it's the same for all" "alpha yes" \
  "$(tr '\n' ' ' <"$CASE/probed" | sed 's/ $//') $(says "skip: the budget rule says wait: a transcript was written 2m ago" out)"

new
marked alpha beta
touch "$CASE/probe-fails-alpha"
several
check "one dry run fails: the other still starts" "0 beta" "$rc $(turns)"
check "  and the failure is logged" yes "$(says "alpha: the dry run failed (rc=1): mill-tick: skift failed" err)"
touch "$CASE/probe-fails-beta"
several
check "every dry run fails: an error" "1 yes" "$rc $(says "FAILED to start a tick: no dry run said to start one" err)"

new
marked alpha beta
touch "$CASE/no-unit"
run alpha beta
check "systemd refuses the start: it says so" "1 yes" "$rc $(says "Unit not found." err)"

new
marked alpha beta
mkdir -p "$CASE/state"
echo "gone-repository" >"$CASE/state/mill-start.turn"
several
check "a turn for a repository that's no longer served: the first starts" alpha "$(turns)"

new
marked alpha beta
several
run --dry-run alpha beta
check "--dry-run with several says the order, and calls no orb" "0 yes 0" "$rc $(says "of beta, alpha with a node to take" out) $(lines calls)"
run alpha alpha
check "a repository named twice is one repository" "start --no-block mill-tick@alpha.service 0" "$(cat "$CASE/started") $(lines probed)"

new
run alpha
check "one repository: no dry run first, and it starts with nothing to do" "0 start --no-block mill-tick@alpha.service 0" \
  "$rc $(cat "$CASE/started") $(lines probed)"

new
run sb "x;id"
check "every name is checked" "2 0" "$rc $(lines calls)"

# The dry run gets the environment the tick's unit would, so both decide the same way.
for want in HOME PATH ALMANAC_BUDGET_TRANSCRIPTS; do
  value=$(sed -n "s|^Environment=$want=||p" "$unit")
  check "the dry run has the unit's $want" 1 "$(grep -cF -- " $want=$value " "$here/mill-start")"
done

# --- a VM checkout that's behind ---------------------------------------------------------------------
# A Mac checkout with its own copy of mill-start, and three commits in a line: origin/main is the
# second. The VM's checkout is then put at one of them.
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
mac=$TMP/mac
git init -q "$mac"
mkdir "$mac/scripts"
cp "$host/mill-start" "$host/mill-finish" "$host/mill-land" "$host/mill-validate" "$mac/scripts/"
tree=$(git -C "$mac" mktree </dev/null)
old=$(git -C "$mac" commit-tree -m old "$tree")
main=$(git -C "$mac" commit-tree -m main -p "$old" "$tree")
ahead=$(git -C "$mac" commit-tree -m ahead -p "$main" "$tree")
git -C "$mac" update-ref refs/heads/all "$ahead"
git -C "$mac" update-ref refs/remotes/origin/main "$main"
git init -q "$root"
git -C "$root" fetch -q "$mac" all
other=$(git -C "$root" commit-tree -m "only in the VM" "$tree")
# at <commit> <repo>...: the VM's checkout is there, and mill-start runs with stderr in the same log.
at() {
  git -C "$root" update-ref --no-deref HEAD "$1"
  shift
  : >"$CASE/calls"
  : >"$CASE/started"
  : >"$CASE/probed"
  rc=0
  "$mac/scripts/mill-start" --transcripts "$CASE/projects" "$@" >"$CASE/out" 2>&1 || rc=$?
}
warns() { grep -c WARNING "$CASE/out" || true; }
last() { tail -1 "$CASE/out" | sed 's/^[^ ]* mill-start: //'; }
# ends <pattern>: yes when the last line matches, and the line otherwise.
ends() { if last | grep -q "$1"; then echo yes; else last; fi; }

new
at "$old" sb
check "behind origin/main: a warning, and the tick still starts" "0 1 start --no-block mill-tick@sb.service"   "$rc $(warns) $(cat "$CASE/started")"
check "  saying how far, and what to run" yes \
  "$(says "WARNING: the VM's checkout, at ${old:0:7}, is 1 behind origin/main" out)"
check "  the last line still says what happened" yes \
  "$(ends '^sent .*mill-tick@sb.service$')"
for case in "equal $main" "ahead $ahead" "unknown $other"; do
  new
  at "${case#* }" sb
  check "${case% *}: no warning" "0 0 1" "$rc $(warns) $(lines started)"
done
new
git -C "$mac" update-ref -d refs/remotes/origin/main
at "$old" sb
git -C "$mac" update-ref refs/remotes/origin/main "$main"
check "no origin/main here: no warning" "0 0 1" "$rc $(warns) $(lines started)"
new
touch "$CASE/no-unit"
at "$old" sb
check "behind, and the start fails: the failure is the last line" "1 1 yes" \
  "$rc $(warns) $(ends '^FAILED to start')"
new
marked alpha beta
touch "$CASE/budget-says-wait"
at "$old" alpha beta
check "behind, and the budget rule says wait: warned, and the skip is last" "0 1 yes" \
  "$rc $(warns) $(ends '^skip: the budget rule')"

[ "$fails" -eq 0 ] || { echo "$fails failed"; exit 1; }
echo "all passed"
