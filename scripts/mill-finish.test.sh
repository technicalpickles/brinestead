#!/usr/bin/env bash
set -euo pipefail

# scripts/mill-finish against a stub skift and a stub gh, which answer from one case's JSON and record
# every write. It runs from a root of its own, whose tiers.toml each case writes, so what the real one
# opts in can't change a result and nothing here reaches GitHub.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/bin" "$TMP/root/scripts"
cp "$here/mill-finish" "$here/mill-tick" "$TMP/root/scripts/"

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
args, case = sys.argv[1:], Path(os.environ["CASE"])
world = json.loads((case / "world.json").read_text())
if args[:2] == ["repo", "view"]:
    print("main")
elif args[:2] == ["pr", "list"]:
    repo, head = args[args.index("-R") + 1], args[args.index("--head") + 1]
    if repo in world.get("gh_down", []):
        sys.exit("gh stub: HTTP 502")
    print(json.dumps([p for p in world["prs"] if p["repo"] == repo and p["headRefName"] == head]))
elif args[:2] == ["api", "graphql"]:
    live = world["live"]
    print(json.dumps({"data": {"repository": {"viewerDefaultMergeMethod": "SQUASH", "pullRequest": live}}}))
elif args[:2] == ["api", "--paginate"] and "/rules/branches/" in args[2]:
    print(json.dumps([{"type": t} for t in world["rules"]]))
elif args[0] == "api" and args[1].endswith("/protection"):
    if world["protection"] is None:
        print(json.dumps({"message": "Branch not protected", "status": "404"}))
        sys.exit("gh: Branch not protected (HTTP 404)")
    if world["protection"] == "broken":
        sys.exit("gh: HTTP 502")
    print(json.dumps(world["protection"]))
elif args[0] == "api" and "/compare/" in args[1]:
    print(world["behind"])
elif args[:2] == ["pr", "merge"]:
    with open(case / "writes", "a") as f:
        f.write(" ".join(["gh", *args]) + "\n")
    # GitHub refuses a --match-head-commit that isn't the head any more.
    if world.get("merge_refused") or args[args.index("--match-head-commit") + 1] != world.get("pushed", "h1"):
        sys.exit("gh stub: GraphQL: Head branch was modified")
    for p in world["prs"]:
        if p["repo"] == args[args.index("-R") + 1] and p["number"] == int(args[2]):
            p.update(state="MERGED", mergedBy={"login": "technicalpickles"}, mergeCommit={"oid": "abc123"})
    (case / "world.json").write_text(json.dumps(world))
else:
    sys.exit(f"gh stub: not a call mill-finish makes: {args}")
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
  python3 - "$CASE/world.json" "${1:-pass}" "$TMP/root/tiers.toml" <<'PY'
import json, sys
url = "https://github.com/technicalpickles/app/pull/5"
gate = {"reference": "app#2", "parent_id": "W1", "status": "open",
        "labels": ["mill-gate", "mill-run-01M9", "mill-step-merge-decision"],
        "body": f"Pull request: {url}\nNode: app#1 (do a thing)\n"}
pr = {"repo": "technicalpickles/app", "number": 5, "url": url, "state": "MERGED", "headRefName": "mill/app-1",
      "isCrossRepository": False, "baseRefName": "main", "mergedBy": {"login": "technicalpickles"}, "mergeCommit": {"oid": "abc123"}}
review = {"state": "APPROVED", "submittedAt": "2026-12-28T12:00:00Z", "commit": {"oid": "h1"}}
check = {"__typename": "CheckRun", "name": "test", "status": "COMPLETED", "conclusion": "SUCCESS"}
status = {"__typename": "StatusContext", "context": "owner-approved", "state": "SUCCESS"}
checks = [check, status]
live = {"state": "OPEN", "isDraft": False, "headRefOid": "h1", "baseRefName": "main",
        "timelineItems": {"nodes": []}, "mergeable": "MERGEABLE",
        "mergeStateStatus": "CLEAN", "reviewDecision": None, "reviews": {"nodes": [review]},
        "commits": {"nodes": [{"commit": {"oid": "h1", "statusCheckRollup": {"contexts": {
            "pageInfo": {"hasNextPage": False}, "nodes": checks}}}}]}}
world = {"gates": [gate], "prs": [pr], "nodes": [{"id": "W1", "reference": "app#1"}],
         "projects": {"app": "https://github.com/technicalpickles/app.git"}, "merge": None, "live": live,
         "rules": ["update"], "behind": 0,
         "protection": {"required_status_checks": {"strict": True, "contexts": ["test"]},
                        "required_signatures": {"enabled": False}, "lock_branch": {"enabled": False}}}
exec(sys.argv[2])
json.dump(world, open(sys.argv[1], "w"))
merge = f'merge_on_approval = "{world["merge"]}"\n' if world["merge"] else ""
open(sys.argv[3], "w").write(f'[[repo]]\nname = "technicalpickles/app"\ntiers = ["active"]\n{merge}')
PY
}
run() {
  rc=0
  "$TMP/root/scripts/mill-finish" "$@" >"$CASE/out" 2>"$CASE/err" || rc=$?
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

# --- merging what Josh approved ----------------------------------------------------------------------

open='pr["state"] = "OPEN"; pr["mergedBy"] = None; pr["mergeCommit"] = None
'
opted="${open}world['merge'] = 'within-rules'
"
locked="${open}world['merge'] = 'past-admins-only'; live['mergeStateStatus'] = 'BLOCKED'
"
merges() { grep -c '^gh pr merge' "$CASE/writes" || true; }

new "$open"
run
check "no opt-in: an approved, green pull request is left" "0 0 yes" "$rc $(writes) $(says "pull/5 is open" out)"

new "$opted"
run
check "opted in and approved: merged, pinned to the head, no bypass" \
  "0 gh pr merge 5 -R technicalpickles/app --squash --match-head-commit h1" "$rc $(head -1 "$CASE/writes")"
check "  and the gate completes in the same run" '["complete", "app#2"' "$(sed -n 2p "$CASE/writes" | cut -d, -f1,2)"
run
check "  and running it again does nothing" "0 2" "$rc $(writes)"

new "$opted"
run --dry-run
check "--dry-run says what it would merge and writes nothing" "0 0 yes" \
  "$rc $(writes) $(says "would run gh pr merge 5 -R technicalpickles/app --squash --match-head-commit h1" out)"

new "$locked"
run
check "past the admins-only lock: merged with --admin" \
  "0 gh pr merge 5 -R technicalpickles/app --squash --admin --match-head-commit h1" "$rc $(head -1 "$CASE/writes")"
new "${locked}world['protection'] = None"
run
check "  also with no branch protection beside the lock" "0 1" "$rc $(merges)"
new "${locked}live['mergeStateStatus'] = 'CLEAN'; world['rules'] = ['pull_request']"
run
check "  and without --admin where GitHub calls it clean" "0 1 no" "$rc $(merges) $(says "--admin" writes)"

# unapproved <name> <what the line says> <change>: opted in, and nothing is merged or completed.
unapproved() {
  new "$opted$3"
  run
  check "not merged: $1" "0 0 yes" "$rc $(writes) $(says "$2" out)"
}
unapproved "nobody's review" "hasn't approved it" 'live["reviews"]["nodes"] = []'
unapproved "only a comment" "hasn't approved it" 'review["state"] = "COMMENTED"'
unapproved "a push after the approval" "changed after technicalpickles approved it" 'review["commit"]["oid"] = "h0"'
unapproved "a new base or a reopen after the approval" "got a new base or was reopened after" \
  'live["timelineItems"]["nodes"] = [{"createdAt": "2026-12-28T12:00:01Z"}]'
unapproved "a base that moved since it was listed" "moved to side while" 'live["baseRefName"] = "side"'
unapproved "a review of a commit that is gone" "changed after" 'review["commit"] = None'
later='live["reviews"]["nodes"].append(dict(review, submittedAt="2026-12-28T13:00:00Z", state=STATE))'
unapproved "changes requested afterwards" "last review is CHANGES_REQUESTED" "STATE = 'CHANGES_REQUESTED'; $later"
unapproved "a dismissal afterwards" "last review is DISMISSED" "STATE = 'DISMISSED'; $later"
unapproved "the approval itself dismissed" "last review is DISMISSED" 'review["state"] = "DISMISSED"'
unapproved "someone else's request for changes" "has a request for changes" 'live["reviewDecision"] = "CHANGES_REQUESTED"'
unapproved "a draft" "is a draft" 'live["isDraft"] = True'
unapproved "a conflict" "GitHub says CONFLICTING" 'live["mergeable"] = "CONFLICTING"'
unapproved "mergeability not worked out yet" "GitHub says UNKNOWN" 'live["mergeable"] = "UNKNOWN"'
unapproved "a failed check" "the check test is failure" 'check["conclusion"] = "FAILURE"'
unapproved "a cancelled check" "the check test is cancelled" 'check["conclusion"] = "CANCELLED"'
unapproved "a running check" "the check test is in_progress" 'check["status"] = "IN_PROGRESS"; check["conclusion"] = None'
unapproved "a pending status" "the check owner-approved is pending" 'status["state"] = "PENDING"'
unapproved "no checks" "has no checks" 'live["commits"]["nodes"][0]["commit"]["statusCheckRollup"] = None'
unapproved "only skipped checks" "no check that succeeded" 'del checks[1]; check["conclusion"] = "SKIPPED"'
unapproved "more checks than a page" "can't all be read" \
  'live["commits"]["nodes"][0]["commit"]["statusCheckRollup"]["contexts"]["pageInfo"]["hasNextPage"] = True'
unapproved "checks of another commit" "moved while it was being read" 'live["commits"]["nodes"][0]["commit"]["oid"] = "h2"'
unapproved "closed since it was listed" "pull/5 is closed" 'live["state"] = "CLOSED"'
unapproved "behind, where the rules want it current" "is approved, but behind main: update its branch" \
  'live["mergeStateStatus"] = "BEHIND"'
for state in BLOCKED UNSTABLE UNKNOWN; do
  unapproved "within the rules, and GitHub says $state" "GitHub calls it $state" "live['mergeStateStatus'] = '$state'"
done
unapproved "a newer pull request from the branch" "the newest pull request" 'world["prs"].append(dict(pr, number=6))'
unapproved "a parked run's gate" "not a merge gate" 'gate["labels"][2] = "mill-step-test-park"'

# kept <name> <what the line says> <change>: past the lock, and nothing is merged.
kept() {
  new "$locked$3"
  run
  check "not merged with --admin: $1" "0 0 yes" "$rc $(writes) $(says "$2" out)"
}
kept "another ruleset rule" "also has the rules required_status_checks" 'world["rules"].append("required_status_checks")'
kept "a review rule in branch protection" "also has required_pull_request_reviews" \
  'world["protection"]["required_pull_request_reviews"] = {"required_approving_review_count": 1}'
kept "a locked branch" "also has lock_branch" 'world["protection"]["lock_branch"]["enabled"] = True'
kept "a required check that never ran" "required check build hasn't run" \
  'world["protection"]["required_status_checks"]["contexts"].append("build")'
kept "behind a branch that must be current" "is approved, but behind main" 'world["behind"] = 2'
kept "a push after the approval" "changed after" 'review["commit"]["oid"] = "h0"'
kept "a new base or a reopen after the approval" "got a new base or was reopened after" \
  'live["timelineItems"]["nodes"] = [{"createdAt": "2026-12-28T12:00:01Z"}]'
kept "GitHub says BEHIND" "is approved, but behind main" 'live["mergeStateStatus"] = "BEHIND"'

new "${locked}world['protection'] = 'broken'"
run
check "protection unreadable: an error, nothing merged" "1 0" "$rc $(writes)"

new "${opted}world['pushed'] = 'h2'"
run
check "a push as it merges: GitHub refuses the pinned head, and the gate stays open" "1 1 yes" \
  "$rc $(writes) $(says "left app#2: could not finish it" err)"

new "${opted}world['merge'] = 'always'"
run
check "a value that isn't one: an error, nothing merged" "1 0 yes" \
  "$rc $(writes) $(says "merge_on_approval must be one of" err)"

new
run --nope
check "a usage error" "2 0" "$rc $(writes)"

[ "$fails" -eq 0 ] || { echo "$fails failed"; exit 1; }
echo "all passed"
