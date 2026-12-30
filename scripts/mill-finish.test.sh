#!/usr/bin/env bash
set -euo pipefail

# scripts/mill-finish against a stub skift and a stub gh, which answer from one case's JSON and record
# every write.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/bin"

cat >"$TMP/bin/skift" <<'STUB'
#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
case, args = Path(os.environ["CASE"]), sys.argv[1:]
world = json.loads((case / "world.json").read_text())
if args[:2] == ["node", "list"]:
    if world.get("skift_down"):
        sys.exit("skift stub: unavailable")
    if "--label" in args:
        nodes = [g for g in world["gates"] if g["status"] == "open"]
    else:
        nodes = world["nodes"]
    out = {"nodes": nodes} if nodes else {}
elif args[:2] == ["project", "show"]:
    out = {"project": {"slug": args[2], "vcs_url": world["projects"][args[2]]}}
elif args[0] == "complete":
    with open(case / "writes", "a") as f:
        f.write(json.dumps(args) + "\n")
    if args[1] in world.get("refuses", []):
        sys.exit("skift stub: refused")
    for gate in world["gates"]:
        if gate["reference"] == args[1]:
            gate["status"] = "done"
    (case / "world.json").write_text(json.dumps(world))
    out = {}
else:
    sys.exit(f"skift stub: unexpected {args}")
print(json.dumps(out))
STUB
cat >"$TMP/bin/gh" <<'STUB'
#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
if args[:2] == ["repo", "view"]:
    print("main")
    sys.exit()
if args[:2] != ["pr", "list"]:
    sys.exit(f"gh stub: not a read mill-finish makes: {args}")
world = json.loads((Path(os.environ["CASE"]) / "world.json").read_text())
repo, head = args[args.index("-R") + 1], args[args.index("--head") + 1]
if repo in world.get("gh_down", []):
    sys.exit("gh stub: HTTP 502")
print(json.dumps([p for p in world["prs"] if p["repo"] == repo and p["headRefName"] == head]))
STUB
chmod +x "$TMP/bin/skift" "$TMP/bin/gh"
export PATH="$TMP/bin:$PATH"

fails=0
check() {
  if [ "$2" = "$3" ]; then echo "ok   $1"; else
    echo "FAIL $1: want [$2] got [$3]"
    fails=$((fails + 1))
  fi
}

# A new case: one merge gate app#2 on app#1, whose pull request #5 Josh merged. The argument is Python
# that changes it.
new() {
  CASE=$(mktemp -d "$TMP/case.XXXXXX")
  export CASE
  : >"$CASE/writes"
  python3 - "$CASE/world.json" "${1:-pass}" <<'PY'
import json, sys
url = "https://github.com/technicalpickles/app/pull/5"
gate = {"reference": "app#2", "parent_id": "W1", "status": "open",
        "labels": ["mill-gate", "mill-run-01M9", "mill-step-merge-decision"],
        "body": f"Pull request: {url}\nNode: app#1 (do a thing)\n"}
pr = {"repo": "technicalpickles/app", "number": 5, "url": url, "state": "MERGED", "headRefName": "mill/app-1",
      "isCrossRepository": False, "baseRefName": "main", "mergedBy": {"login": "technicalpickles"}, "mergeCommit": {"oid": "abc123"}}
world = {"gates": [gate], "prs": [pr], "nodes": [{"id": "W1", "reference": "app#1"}],
         "projects": {"app": "https://github.com/technicalpickles/app.git"}}
exec(sys.argv[2])
json.dump(world, open(sys.argv[1], "w"))
PY
}
run() {
  rc=0
  "$here/mill-finish" "$@" >"$CASE/out" 2>"$CASE/err" || rc=$?
}
writes() { wc -l <"$CASE/writes" | tr -d ' '; }
says() { if grep -qF -- "$1" "$CASE/$2"; then echo yes; else echo no; fi; }

new
run
check "merged by Josh: completes the gate, not the work node" '0 ["complete", "app#2"' \
  "$rc $(cut -d, -f1,2 "$CASE/writes")"
check "  saying the pull request and merge commit" yes "$(says "pull/5, merge commit abc123" writes)"
run
check "  and running it again does nothing" "0 1 " "$rc $(writes) $(cat "$CASE/out")"

new
run --dry-run
check "--dry-run says what it would complete and writes nothing" "0 0 yes" \
  "$rc $(writes) $(says "would complete app#2" out)"

# left <name> <what the line says> <change>: exit 0, nothing written, and the reason logged.
left() {
  new "$3"
  run
  check "left: $1" "0 0 yes" "$rc $(writes) $(says "$2" out)"
}
left "an open pull request" "pull/5 is open" 'pr["state"] = "OPEN"; pr["mergedBy"] = None'
left "a closed one" "pull/5 is closed" 'pr["state"] = "CLOSED"; pr["mergedBy"] = None'
left "merged by someone else" "was merged by app/some-bot" 'pr["mergedBy"] = {"login": "app/some-bot"}'
left "merged by nobody GitHub names" "was merged by someone" 'pr["mergedBy"] = None'
left "another repository than the project's" "skift project app delivers to technicalpickles/other" \
  'world["projects"]["app"] = "git@github.com:technicalpickles/other.git"'
left "a project with no repository" "does not deliver" 'world["projects"]["app"] = ""'
left "a project of another owner's" "does not deliver" \
  'world["projects"]["app"] = "https://github.com/someone/app.git"'
left "a branch that is not the run's" "no pull request from mill/app-1" 'pr["headRefName"] = "mill/app-10"'
left "a fork's branch of the same name" "no pull request from mill/app-1" 'pr["isCrossRepository"] = True'
left "a newer pull request from the branch" "the newest pull request from mill/app-1 is #6" \
  'world["prs"].append(dict(pr, number=6, state="OPEN"))'
left "merged into another branch" "pull/5 goes to side, not main" 'pr["baseRefName"] = "side"'
left "a gate under no work node" "under no work node" 'del gate["parent_id"]'
left "a gate that names no pull request" "does not name one" 'gate["body"] = "see the run"'
left "a parked run's gate" "not a merge gate" 'gate["labels"][2] = "mill-step-test-park"'
left "a mill-blocked gate" "not a merge gate" 'gate["labels"] = ["mill-gate", "mill-blocked"]'
left "a held gate" "it is held" 'gate["held"] = True'

new 'world["skift_down"] = True'
run
check "skift down: an error, nothing written" "1 0 yes" "$rc $(writes) $(says "could not read mill's gates" err)"

two='world["projects"]["web"] = "https://github.com/technicalpickles/web.git"
world["nodes"].append({"id": "W2", "reference": "web#1"})
world["gates"].append(dict(gate, reference="web#2", parent_id="W2", body="Pull request: https://github.com/technicalpickles/web/pull/9\n"))
world["prs"].append(dict(pr, repo="technicalpickles/web", number=9, headRefName="mill/web-1"))'
new "$two
world['gh_down'] = ['technicalpickles/app']"
run
check "GitHub fails for one: the other still completes, and it is an error" '1 ["complete", "web#2" yes' \
  "$rc $(cut -d, -f1,2 "$CASE/writes") $(says "left app#2: could not finish it" err)"

new "$two
world['refuses'] = ['app#2']"
run
check "a refused completion: logged, and the other still completes" "1 2 yes yes" \
  "$rc $(writes) $(says "left app#2: could not finish it" err) $(says "completed web#2" out)"

new
run --nope
check "a usage error" "2 0" "$rc $(writes)"

[ "$fails" -eq 0 ] || { echo "$fails failed"; exit 1; }
echo "all passed"
