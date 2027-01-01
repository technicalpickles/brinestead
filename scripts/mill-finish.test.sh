#!/usr/bin/env bash
set -euo pipefail

# scripts/mill-finish against a stub skift and a stub GitHub, which answer from one case's JSON. skift records
# every write. GitHub is read through a fake VM (scripts/mill_github_fake.py).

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
def save():
    (case / "world.json").write_text(json.dumps(world))
def write(apply):
    """A write, unless the case breaks it: "fail" refuses, "lost" applies it and then errors, "ignored"
    says yes and does nothing. Each breaks once."""
    how = world.get("breaks", {}).pop(args[0], None)
    with open(case / "writes", "a") as f:
        f.write(json.dumps(args) + "\n")
    if how not in ("fail", "ignored"):
        apply()
    save()
    if how in ("fail", "lost"):
        sys.exit("skift stub: refused")
def flag(name):
    return args[args.index(name) + 1]
if args[:2] == ["node", "list"]:
    if world.get("skift_down"):
        sys.exit("skift stub: unavailable")
    if "mill-gate" in args:
        nodes = [g for g in world["gates"] if g["status"] == "open"]
    elif "validate" in args:
        nodes = [n for n in world["validations"] if n["reference"].startswith(flag("-p") + "#")]
        if world.pop("unlisted", False):  # another run files it after this one looked
            nodes = []
            save()
    else:
        nodes = world["nodes"]
    out = {"nodes": nodes} if nodes else {}
elif args[:2] == ["node", "show"]:
    node = next((n for n in world["gates"] + world["validations"] if n["reference"] == args[2]), None)
    edges = [e for e in world["edges"] if node and node.get("id") in (e["from"], e["to"])]
    out = {"node": node, "edges": edges}
elif args[:2] == ["project", "show"]:
    out = {"project": {"slug": args[2], "vcs_url": world["projects"][args[2]]}}
elif args[0] == "create":
    def create():
        if flag("--request-id") not in world["requests"]:  # a request seen before changes nothing
            n = len(world["validations"]) + 1
            ref = f"{flag('-p')}#{100 + n}"
            world["validations"].append({"id": f"V{n}", "reference": ref, "status": "open",
                                         "body": flag("--body"), "labels": [flag("--label")]})
            world["requests"][flag("--request-id")] = ref
    write(create)
    out = {}
elif args[0] == "link":
    def link():
        ids = {n["reference"]: n["id"] for n in world["validations"] + world["nodes"]}
        world["edges"].append({"from": ids[args[1]], "to": ids[args[2]], "kind": "blocks"})
        for g in world["gates"]:  # what a person does to the gate between the link and the completion
            g.update(world.get("meanwhile", {}))
        for v in world["validations"]:  # and to the validate node
            v.update(world.get("validation_meanwhile", {}))
    write(link)
    out = {}
elif args[0] == "complete":
    def complete():
        for gate in world["gates"]:
            if gate["reference"] == args[1]:
                gate["status"] = "done"
                gate["human_touched"] = True  # for good, as in skift
    write(complete)
    out = {}
else:
    sys.exit(f"skift stub: unexpected {args}")
print(json.dumps(out))
STUB
# GitHub's API, as the fake VM's curl reads it: the status, then the body.
cat >"$TMP/bin/github-api" <<'STUB'
#!/usr/bin/env python3
import json, os, re, sys
from pathlib import Path
case, path = Path(os.environ["CASE"]), sys.argv[1]
world = json.loads((case / "world.json").read_text())
with open(case / "vm-log", "a") as f:
    f.write(f"get {path}\n")
def answer(status, body):
    print(status)
    print(json.dumps(body))
    sys.exit()
one = re.fullmatch(r"repos/([^/]+/[^/]+)/pulls/([0-9]+)", path)
many = re.fullmatch(r"repos/([^/]+/[^/]+)/pulls\?state=all&per_page=100&head=technicalpickles:(\S+)", path)
repo = (one or many).group(1)
if repo in world.get("github_down", []) or path in world.get("github_down", []):
    answer(502, {"message": "Bad Gateway"})
prs = [p for p in world["prs"] if p["base"]["repo"]["full_name"] == repo]
if many:  # who merged one is only in the answer about that one
    answer(200, [{k: v for k, v in p.items() if k not in ("merged", "merged_by")} for p in prs
                 if p["head"]["ref"] == many.group(2) or world.get("filter_broken")])
found = [p for p in prs if p["number"] == int(one.group(2))]
answer(200, found[0]) if found else answer(404, {"message": "Not Found"})
STUB
# No case may use Josh's login.
printf '#!/bin/sh\necho "$*" >>"$CASE/gh-calls"; exit 1\n' >"$TMP/bin/gh"
chmod +x "$TMP/bin/skift" "$TMP/bin/github-api" "$TMP/bin/gh"
python3 "$here/mill_github_fake.py" "$TMP/bin"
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
head, merge = "a1" * 20, "c3" * 20
def pull(repo="technicalpickles/app", number=5, branch="mill/app-1", **changes):
    return {"number": number, "html_url": f"https://github.com/{repo}/pull/{number}", "state": "closed", "merged": True,
            "head": {"ref": branch, "sha": head, "repo": {"full_name": repo}},
            "base": {"ref": "main", "repo": {"full_name": repo, "default_branch": "main"}},
            "merged_by": {"login": "technicalpickles"}, "merge_commit_sha": merge, **changes}
pr = pull()
work = {"id": "W1", "reference": "app#1", "status": "open", "title": "do a thing", "labels": ["mill-ready"]}
def check(n=1, status="open", commit=merge):
    return {"id": f"V{n}", "reference": f"app#{100 + n}", "status": status, "labels": ["validate"],
            "body": f"app#1 is merged as {commit}."}
def linked(n=1):
    return {"from": f"V{n}", "to": "W1", "kind": "blocks"}
world = {"gates": [gate], "prs": [pr], "nodes": [work], "validations": [], "edges": [], "requests": {},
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
verbs() { jq -r '.[0]' "$CASE/writes" | tr '\n' ' ' | sed 's/ $//'; }
# What skift holds: validate nodes, edges blocking app#1, and the gate's status.
state() {
  jq -r '"\(.validations | length) \([.edges[] | select(.to == "W1")] | length) \(.gates[0].status)"' "$CASE/world.json"
}
body_has() { if jq -r '.validations[0].body' "$CASE/world.json" | grep -qF -- "$1"; then echo yes; else echo no; fi; }

merge=$(printf 'c3%.0s' {1..20})
new
run
check "merged by Josh: files the validation, links it, then completes the gate" "0 create link complete" "$rc $(verbs)"
check "  one validate node, blocking the work node, and the gate closed" "1 1 done" "$(state)"
check "  the gate's result says merged, not done, and names the check" "yes yes" \
  "$(says "That alone doesn't make it done" writes) $(says "app#1 stays open until app#101" writes)"
check "  labelled validate only, for nobody" "validate no" \
  "$(jq -r '.validations[0].labels | join(",")' "$CASE/world.json") $(says "assignee" writes)"
check "  its body stands alone: the commit, the work node, and no pull request" "yes yes no" \
  "$(body_has "$merge") $(body_has "comment on app#1") $(body_has "pull/5")"
run
check "  and running it again does nothing" "0 create link complete " "$rc $(verbs) $(cat "$CASE/out")"

new
run --dry-run
check "--dry-run says what it would do and writes nothing" "0 0 yes yes" \
  "$rc $(writes) $(says "would complete app#2" out) $(says "Would file a validate node first, blocking app#1" out)"

# converges <name> <breaks> <what the first run leaves> <what the next one writes>: a run that stops part
# way fails, and the next one finishes with one validate node, linked, and the gate closed.
converges() {
  new "world['breaks'] = $2"
  run
  check "stopped: $1" "1 $3" "$rc $(state)"
  : >"$CASE/writes"
  run
  check "  the next run finishes it" "0 $4 1 1 done" "$rc $(verbs) $(state)"
}
converges "filing fails" '{"create": "fail"}' "0 0 open" "create link complete"
converges "filed, and the answer is lost" '{"create": "lost"}' "1 0 open" "link complete"
converges "linking fails" '{"link": "fail"}' "1 0 open" "link complete"
converges "skift says it linked and didn't" '{"link": "ignored"}' "1 0 open" "link complete"
converges "linked, and the answer is lost" '{"link": "lost"}' "1 1 open" "complete"
converges "completing fails" '{"complete": "fail"}' "1 1 open" "complete"

new 'world["breaks"] = {"create": "ignored"}'
run
check "no validate node after filing one: the gate stays open" "1 create 0 0 open" "$rc $(verbs) $(state)"

new 'world["unlisted"] = True; world["validations"] = [check()]; world["requests"]["mill-finish-validate-" + merge] = "app#101"'
run
check "a node filed by another run after this one looked: still one node" "create link complete 1 1 done" \
  "$(verbs) $(state)"

new 'world["validations"] = [check()]'
run
check "a validate node from before is used, and linked" "0 link complete 1 1 done" "$rc $(verbs) $(state)"
new 'world["validations"] = [check(status="done")]; world["edges"] = [linked()]'
run
check "one that already passed: just completes" "0 complete 1 1 done" "$rc $(verbs) $(state)"
new 'world["validations"] = [check(commit="d4" * 20)]'
run
check "another commit's validate node is not this one" "0 create link complete 2" \
  "$rc $(verbs) $(jq '.validations | length' "$CASE/world.json")"
new 'world["validations"] = [check(1, status="dropped"), check(2)]'
run
check "a dropped node beside a live one: the live one" "0 link complete app#102" \
  "$rc $(verbs) $(jq -r 'select(.[0] == "link") | .[1]' "$CASE/writes")"

# left <name> <what the line says> <change>: exit 0, nothing written, and the reason logged.
left() {
  new "$3"
  run
  check "left: $1" "0 0 yes" "$rc $(writes) $(says "$2" out)"
}
left "an open pull request" "pull/5 is open" 'pr.update(state="open", merged=False, merged_by=None)'
left "a closed one" "pull/5 is closed" 'pr.update(merged=False, merged_by=None)'
left "merged by someone else" "was merged by some-bot[bot]" 'pr["merged_by"] = {"login": "some-bot[bot]"}'
left "merged by nobody GitHub names" "was merged by someone" 'pr["merged_by"] = None'
left "another repository than the project's" "skift project app delivers to technicalpickles/other" \
  'world["projects"]["app"] = "git@github.com:technicalpickles/other.git"'
left "a project with no repository" "does not deliver" 'world["projects"]["app"] = ""'
left "a project of another owner's" "does not deliver" \
  'world["projects"]["app"] = "https://github.com/someone/app.git"'
left "a branch that is not the run's" "no pull request from mill/app-1" 'pr["head"]["ref"] = "mill/app-10"'
left "another branch, should GitHub's filter let it through" "no pull request from mill/app-1" \
  'pr["head"]["ref"] = "mill/app-10"; world["filter_broken"] = True'
left "a fork's branch of the same name" "no pull request from mill/app-1" 'pr["head"]["repo"] = {"full_name": "someone/app"}'
left "a deleted fork's" "no pull request from mill/app-1" 'pr["head"]["repo"] = None'
left "a newer pull request from the branch" "the newest pull request from mill/app-1 is #6" \
  'world["prs"].insert(0, pull(number=6, state="open", merged=False))'
left "merged into another branch" "pull/5 goes to side, not main" 'pr["base"]["ref"] = "side"'
left "a gate under no work node" "under no work node" 'del gate["parent_id"]'
left "a gate that names no pull request" "does not name one" 'gate["body"] = "see the run"'
left "a parked run's gate" "not a merge gate" 'gate["labels"][2] = "mill-step-test-park"'
left "a mill-blocked gate" "not a merge gate" 'gate["labels"] = ["mill-gate", "mill-blocked"]'
left "a finding's gate, by its label" "app#1 is a security finding" 'work["labels"] = ["almanac"]'
left "a finding's gate, by its title" "app#1 is a security finding" \
  'work["title"] = "security-alerts: 2 overdue on technicalpickles/app (high)"'
left "a work node closed already" "app#1 is already closed" 'work["status"] = "done"'
left "a held gate" "or its project is held" 'gate["held"] = True'
left "a gate a person completed and reopened, or commented on" "a person has reopened" 'gate["human_touched"] = True'
left "a dropped validation" "was dropped" 'world["validations"] = [check(status="dropped")]'

# Reopened, after this script or a person completed it.
new
run
jq '.gates[0].status = "open"' "$CASE/world.json" >"$CASE/reopened" && mv "$CASE/reopened" "$CASE/world.json"
: >"$CASE/writes"
run
check "a reopened gate is left" "0 0 yes" "$rc $(writes) $(says "a person has reopened" out)"

# Josh acts on the gate while the pass runs, after the validation is linked.
during() {
  new "world['meanwhile'] = $2"
  run
  check "left: a gate $1 during the pass" "0 create link yes" "$rc $(verbs) $(says "$3" out)"
}
during "commented on" '{"human_touched": True}' "a person has reopened, held"
during "held" '{"held": True}' "or its project is held"
during "completed" '{"status": "done", "human_touched": True}' "it was answered"

# The validate node changes in the same moment. A dropped one holds nothing, so the gate has to stay.
new 'world["validation_meanwhile"] = {"status": "dropped"}'
run
check "left: a validation dropped during the pass" "0 create link yes open" \
  "$rc $(verbs) $(says "was dropped" out) $(jq -r '.gates[0].status' "$CASE/world.json")"
new 'world["validations"] = [check(status="done")]; world["edges"] = [linked()]'
run
check "a validation already done: the gate closes, and nothing is said to wait" "0 complete yes no" \
  "$rc $(verbs) $(says "app#101 has already checked it" writes) $(says "stays open until" writes)"

new 'world["skift_down"] = True'
run
check "skift down: an error, nothing written" "1 0 yes" "$rc $(writes) $(says "could not read mill's gates" err)"

two='world["projects"]["web"] = "https://github.com/technicalpickles/web.git"
world["nodes"].append(dict(work, id="W2", reference="web#1"))
world["gates"].append(dict(gate, reference="web#2", parent_id="W2", body="Pull request: https://github.com/technicalpickles/web/pull/9\n"))
world["prs"].append(pull("technicalpickles/web", 9, "mill/web-1", merge_commit_sha="b2" * 20))'
new "$two
world['github_down'] = ['technicalpickles/app']"
run
check "GitHub fails for one: the other still completes, and it is an error" '1 web#2 yes' \
  "$rc $(jq -r 'select(.[0] == "complete") | .[1]' "$CASE/writes") $(says "left app#2: could not finish it" err)"

# --- reading GitHub through the VM ---

vm_log() { grep "^$1" "$CASE/vm-log" 2>/dev/null | tr '\n' ' ' | sed 's/ $//' || true; }

new
run
check "one token for the repository, and it's gone at the end" "mint app gone app no" \
  "$(vm_log mint) $(vm_log gone) $([ -s "$CASE/up" ] && echo up || echo no)"
check "  read by a user of its own, not mill or root" "as DynamicUser=yes User=unset SupplementaryGroups=mill" "$(vm_log as)"
check "  and Josh's login is never used" "no" "$([ -e "$CASE/gh-calls" ] && echo yes || echo no)"
check "  nor the token shown" "no no" "$(says FAKE-TOKEN out) $(says FAKE-TOKEN err)"

new "$two"
run
check "two repositories: a token each, one after the other" "0 2 2 app#2 web#2" "$rc $(grep -c ^mint "$CASE/vm-log") \
$(grep -c ^gone "$CASE/vm-log") $(jq -r 'select(.[0] == "complete") | .[1]' "$CASE/writes" | sort | tr '\n' ' ' | sed 's/ $//')"
check "  the first is gone before the second is minted" "mint gone mint gone" \
  "$(grep -oE '^(mint|gone)' "$CASE/vm-log" | tr '\n' ' ' | sed 's/ $//')"

new 'world["nodes"].append(dict(work, id="W3", reference="app#3"))
world["gates"].append(dict(gate, reference="app#4", parent_id="W3", body="Pull request: https://github.com/technicalpickles/app/pull/7\n"))
world["prs"].append(pull(number=7, branch="mill/app-3", merge_commit_sha="e5" * 20))'
run
check "two gates of one repository share a token" "0 mint app app#2 app#4" \
  "$rc $(vm_log mint) $(jq -r 'select(.[0] == "complete") | .[1]' "$CASE/writes" | tr '\n' ' ' | sed 's/ $//')"

new 'world["nodes"].append(dict(work, id="W3", reference="app#3"))
world["gates"].insert(0, dict(gate, reference="app#4", parent_id="W3", body="Pull request: https://github.com/technicalpickles/app/pull/7\n"))
world["prs"].append(pull(number=7, branch="mill/app-3"))
world["github_down"] = ["repos/technicalpickles/app/pulls/7"]'
run
check "one pull request that can't be read: the other gate still closes" "1 yes app#2" \
  "$rc $(says "left app#4: could not finish it: GitHub answered repos/technicalpickles/app/pulls/7 with HTTP 502" err) \
$(jq -r 'select(.[0] == "complete") | .[1]' "$CASE/writes")"

# waits <name> <what the line says> <shell that sets the VM up>: exit 0, nothing written and no token minted.
waits() {
  new "$two"
  eval "$3"
  run
  check "for the next run: $1" "0 0 yes yes " "$rc $(writes) $(says "left app#2: $2" out) $(says "left web#2: $2" out) $(vm_log mint)"
}
waits "the VM is stopped" "GitHub can't be read now: the VM mill-runner is stopped" 'echo stopped >"$CASE/vm"'
waits "OrbStack isn't running" "GitHub can't be read now: OrbStack isn't running" 'echo "no orbstack" >"$CASE/vm"'
waits "another repository's tick is up" "GitHub can't be read now: mill-tick@sb.service, mill-token@sb.service is up" \
  'printf "mill-tick@sb.service\nmill-token@sb.service\n" >"$CASE/up"'
waits "another's token comes up just before ours" "GitHub can't be read now: mill-token@sb.service is up" \
  'echo mill-token@sb.service >"$CASE/up-later"'

new "$two"
printf 'mill-tick@app.service\nmill-token@app.service\n' >"$CASE/up"
run
check "a tick of the same repository: its token is shared and stays, and the other's gate waits" "0 app#2 yes  mill-tick@app.service mill-token@app.service" \
  "$rc $(jq -r 'select(.[0] == "complete") | .[1]' "$CASE/writes") $(says "left web#2: GitHub can't be read now" out) $(vm_log mint)$(vm_log gone)$(vm_log stop) $(tr '\n' ' ' <"$CASE/up" | sed 's/ $//')"

for change in 'world["gates"] = []' 'gate["human_touched"] = True' 'work["labels"] = ["almanac"]' 'work["status"] = "done"'; do
  new "$change"
  run
  check "no token when nothing needs GitHub: $change" "0 no" "$rc $([ -e "$CASE/vm-log" ] && echo yes || echo no)"
done

new
touch "$CASE/mint-fails"
run
check "no token to be had: an error that says where to look, though systemd-run says 0" "1 0 yes" \
  "$rc $(writes) $(says "journalctl -t mill-token" err)"
new
touch "$CASE/slow"
run
check "a read that takes too long is stopped" "1 0 yes stop mill-read-" "$rc $(writes) $(says "it took more than 90 seconds" err) $(vm_log stop)"

new
sed 's/^LAST_READ_SECONDS = 120$/LAST_READ_SECONDS = -1/' "$here/mill-finish" >"$TMP/late"
mkdir -p "$TMP/scripts" "$TMP/mill" && cp "$here/../mill/app-permissions.toml" "$TMP/mill/" && cp "$here/mill_github.py" "$here/mill-start" "$here/mill-tick" "$TMP/scripts/" && mv "$TMP/late" "$TMP/scripts/mill-finish"
rc=0
python3 "$TMP/scripts/mill-finish" >"$CASE/out" 2>"$CASE/err" || rc=$?
check "no time left: for the next run" "0 0 yes " "$rc $(writes) $(says "left app#2: no time left in this run" out) $(vm_log mint)"

new
run --nope
check "a usage error" "2 0" "$rc $(writes)"

# The workflow's gate is the step this looks for, and its text says what happens after a merge.
gate=$(sed -n '/^  - name: merge-decision$/,$p' "$here/../mill/workflows/gated-quick-fix/workflow.yaml" | tr -s ' \n' '  ')
told() { if grep -qF -- "$1" <<<"$gate"; then echo yes; else echo no; fi; }
check "the gate's text: merging is enough, and closed means merged" "yes yes yes" \
  "$(told "scripts/mill-finish files a validate node") $(told "A closed gate means merged, not done") $(told "{{.NodeRef}} stays open until the validate node closes")"

[ "$fails" -eq 0 ] || { echo "$fails failed"; exit 1; }
echo "all passed"
