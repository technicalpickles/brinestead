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
elif args[:2] == ["node", "show"]:
    gate = next((g for g in world["gates"] if g["reference"] == args[2]), None)
    out = {"node": gate} if gate else world["shown"].get(args[2], {})
    if not gate and "meanwhile" in world:  # what a person does to the gates once the work node is read
        for g in world["gates"]:
            g.update(world["meanwhile"])
        (case / "world.json").write_text(json.dumps(world))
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
            gate["human_touched"] = True  # for good, as in skift
    (case / "world.json").write_text(json.dumps(world))
    out = {}
else:
    sys.exit(f"skift stub: unexpected {args}")
print(json.dumps(out))
STUB
cat >"$TMP/bin/gh" <<'STUB'
#!/usr/bin/env python3
import json, os, sys, time
from pathlib import Path
args = sys.argv[1:]
world = json.loads((Path(os.environ["CASE"]) / "world.json").read_text())
if args[:2] == ["repo", "view"]:
    print("main")
    sys.exit()
if args[:3] == ["api", "--paginate", "--slurp"]:
    if "/pulls/" in args[3]:
        print(json.dumps([[{"sha": c, "parents": [{"sha": p} for p in world["history"][c]]} for c in page]
                          for page in world["pr_commits"]]))
    elif args[3].endswith("/commits?sha=main&since=2026-01-02T00:00:00Z"):
        print(json.dumps([[{"commit": {"message": m}} for m in page] for page in world["main_since"]]))
    else:
        sys.exit(f"gh stub: unexpected {args}")
    sys.exit()
if args[0] == "api" and len(args) == 2:  # one read of the repository's history or files
    what = args[1].removeprefix("repos/technicalpickles/app/")
    for part, says in world["github_says"].items():
        if part in what:
            time.sleep(says.get("after", 0))
            sys.exit(says["fails"]) if "fails" in says else print(says["text"])
            sys.exit()
    history = world["history"]
    def reach(commit):
        return {commit}.union(*map(reach, history[commit]))
    if what.startswith("git/commits/"):
        print(json.dumps({"parents": [{"sha": p} for p in history[what.removeprefix("git/commits/")]]}))
    elif what.startswith("compare/"):
        a, b = what.removeprefix("compare/").split("...")
        both = reach(a) & reach(b)
        base = next(c for c in both if both == reach(c))
        status = "identical" if a == b else "behind" if base == b else "ahead" if base == a else "diverged"
        print(json.dumps({"status": status, "merge_base_commit": {"sha": base}}))
        if "comment_during" in world:  # what a person writes on the work node while GitHub is read
            world["shown"]["app#1"]["comments"] = [world["comment_during"]]
            (Path(os.environ["CASE"]) / "world.json").write_text(json.dumps(world))
    elif what.startswith("git/trees/") and what.endswith("?recursive=1"):
        files = world["files"][what.removeprefix("git/trees/").removesuffix("?recursive=1")]
        # A folder's sha changes with any file in it, so it must not count as a file.
        tree = [{"path": "src", "mode": "040000", "type": "tree", "sha": repr(files)}]
        tree += [{"path": path, "mode": mode, "type": "blob", "sha": sha} for path, (mode, sha) in files.items()]
        print(json.dumps({"tree": tree, "truncated": False}))
    else:
        sys.exit(f"gh stub: unexpected {args}")
    sys.exit()
if args[:2] != ["pr", "list"]:
    sys.exit(f"gh stub: not a read mill-finish makes: {args}")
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

# A new case: one merge gate app#2 on app#1, whose pull request #5 Josh merged, and whose run's review
# session said nothing is left. The argument is Python that changes it. say() replaces that record's
# sections.
new() {
  CASE=$(mktemp -d "$TMP/case.XXXXXX")
  export CASE
  : >"$CASE/writes"
  python3 - "$CASE/world.json" "${1:-pass}" <<'PY'
import json, sys
RUN = "01KDWPVNG0" + "0" * 16  # began 2026-01-01T12:00:00Z
url = "https://github.com/technicalpickles/app/pull/5"
gate = {"reference": "app#2", "parent_id": "W1", "status": "open",
        "labels": ["mill-gate", "mill-run-" + RUN, "mill-step-merge-decision"],
        "body": f"Pull request: {url}\nNode: app#1 (do a thing)\n"}
head, merge = "a1" * 20, "c3" * 20
pr = {"repo": "technicalpickles/app", "number": 5, "url": url, "title": "fix: a thing", "state": "MERGED",
      "headRefName": "mill/app-1", "headRefOid": head, "isCrossRepository": False, "baseRefName": "main",
      "mergedBy": {"login": "technicalpickles"}, "mergedAt": "2026-01-02T00:00:00Z", "mergeCommit": {"oid": merge}}
def record(text, run=RUN, step="whats-left", attempt=1):
    return {"name": f"{run}-{step}-{attempt}", "metadata": {"run_id": run, "step": step}, "parts": [{"text": {"text": text}}]}
def said(undone="Nothing.", after="Nothing.", notes="Nothing.", done="- A thing: `a.py:3`", commit=head, seen="none"):
    return (f"Judged commit: {commit}\nLast comment: {seen}\n\n## Not done\n{undone}\n\n## After merging\n{after}\n\n"
            f"## Side notes\n{notes}\n\n## Done\n{done}\n")
def say(*args, **kw):
    work["artifacts"][:] = [record(said(*args, **kw))]
def comment(n, **kw):
    return {"id": f"01MB00000000000000000000{n:02}", "author": "01M9CCM4V78K6F87DZKMEEWHYY", "body": "Also C.", **kw}
work = {"artifacts": [record("I did it all.", step="implement"), record(said())]}
# main is 00, 01, 02, then the merge. The pull request branched at 00 and changed one line of a.py: the judged commit.
main = ["00" * 20, "01" * 20, "02" * 20]
def file(sha, mode="100644"):
    return [mode, sha]
history = {main[0]: [], main[1]: [main[0]], main[2]: [main[1]], head: [main[0]], merge: [main[2]]}
files = {main[0]: {"src/a.py": file("a-0"), "src/b.py": file("b-0")}}
files[main[1]] = {**files[main[0]], "src/b.py": file("b-1")}
files[main[2]] = {**files[main[1]], "src/c.py": file("c-2")}
files[head] = {**files[main[0]], "src/a.py": file("a-judged")}
def push(name, parents, content):
    """A new head for the pull request."""
    pr["headRefOid"] = name * 20
    history[name * 20], files[name * 20] = parents, content
    world["pr_commits"][-1].append(name * 20)
def update(name="e5", onto=head, of=main[1], **changed):
    """Update branch: a clean merge of a commit into the branch. changed is what it also did to a, b or c."""
    push(name, [onto, of], {**files[of], "src/a.py": files[head]["src/a.py"],
                            **{f"src/{k}.py": v for k, v in changed.items()}})
world = {"gates": [gate], "prs": [pr], "nodes": [{"id": "W1", "reference": "app#1"}],
         "shown": {"app#1": work}, "pr_commits": [[head]], "history": history, "files": files, "github_says": {},
         "main_since": [["fix: a thing (#5)"], ["docs: more"]],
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
check "  saying the pull request and merge commit" yes "$(says "pull/5, merge commit c3c3" writes)"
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
left "a held gate" "a person has reopened, held" 'gate["held"] = True'

# What the review session said is left.
left "work not done, saying what" "is merged, and this is left. not done: B crashes; C too" \
  'say("- B crashes\n- C\n  too")'
left "a step after the merge, saying what" "after merging: Run \`scripts/install\` on the Mac" \
  'say(after="- Run `scripts/install` on the Mac")'
left "both" "not done: B | after merging: run C" 'say("- B", "- run C")'
left "no record" "no record of what's left" 'work["artifacts"].pop()'
left "a work node with no artifact at all" "no record of what's left" 'del work["artifacts"]'
left "only another run's record" "no record of what's left" 'work["artifacts"][1]["metadata"]["run_id"] = "01M8"'
left "a gate that names no run" "no record of what's left" 'gate["labels"].remove("mill-run-" + RUN)'
left "a record of another commit" "merged a1a1a1a, but what's left was judged at b2b2b2b" 'say(commit="b2" * 20)'

# "Update branch" makes a new head. It counts as judged when it only merged main.
accepts() {
  new "$2"
  run
  check "completes: $1" "0 1 " "$rc $(writes) $(cat "$CASE/err")"
}
accepts "Update branch" 'update()'
accepts "Update branch, up to the main it merged into" 'update(of=main[2])'
accepts "Update branch twice" 'update(); update("e6", onto="e5" * 20, of=main[2])'
accepts "Update branch, merged by a merge commit, so all of it is on main now" \
  'update(); history[merge] = [main[2], pr["headRefOid"]]'
accepts "Update branch, with the pull request's commits on two pages" 'update(); world["pr_commits"] = [[head], ["e5" * 20]]'
unjudged() { left "$1" "merged e5e5e5e, but what's left was judged at a1a1a1a, and $2" "$3"; }
unjudged "a conflict settled by hand" "merging main changed what it does to src/a.py" \
  'files[main[1]]["src/a.py"] = file("a-1"); update(a=file("a-both"))'
unjudged "a conflict settled by dropping main's side" "merging main changed what it does to src/a.py" \
  'files[main[1]]["src/a.py"] = file("a-1"); update()'
unjudged "a conflict settled by dropping the pull request's side" "merging main changed what it does to src/a.py" \
  'files[main[1]]["src/a.py"] = file("a-1"); update(a=file("a-1"))'
unjudged "a clean merge of a file both changed" "merging main changed what it does to src/a.py" \
  'files[main[1]]["src/a.py"] = file("a-1"); update(a=file("a-merged"))'
unjudged "a merge that also changed another file" "merging main changed what it does to src/b.py" \
  'update(b=file("b-slipped-in"))'
unjudged "a merge that also made the judged file executable" "merging main changed what it does to src/a.py" \
  'update(a=file("a-judged", "100755"))'
unjudged "a merge of another branch" "e5e5e5e merged d4d4d4d, which wasn't on main" \
  'history["d4" * 20] = [main[0]]; files["d4" * 20] = files[main[0]]; update(of="d4" * 20)'
unjudged "a merge of another branch, on main only through this merge" "e5e5e5e merged d4d4d4d, which wasn't on main" \
  'history["d4" * 20] = [main[0]]; files["d4" * 20] = files[main[0]]; update(of="d4" * 20); history[merge] = [main[2], pr["headRefOid"]]'
unjudged "another branch merged before main" "e6e6e6e merged d4d4d4d, which wasn't on main" \
  'history["d4" * 20] = [main[0]]; files["d4" * 20] = files[main[0]]; update("e6", of="d4" * 20); update(onto="e6" * 20)'
unjudged "a commit after the update" "e5e5e5e is a commit nobody judged" \
  'update("e6"); push("e5", ["e6" * 20], files["e6" * 20])'
unjudged "a commit before the update" "d4d4d4d is a commit nobody judged" \
  'push("d4", [head], files[head]); update(onto="d4" * 20)'
unjudged "a rebase onto main, the same change and all" "e5e5e5e is a commit nobody judged" \
  'world["pr_commits"] = [[]]; push("e5", [main[1]], {**files[main[1]], "src/a.py": file("a-judged")})'
unjudged "a force-push, then Update branch" "d4d4d4d is a commit nobody judged" \
  'world["pr_commits"] = [[]]; push("d4", [main[0]], files[head]); update(onto="d4" * 20)'
unjudged "a list of commits GitHub cut off" "GitHub's list of its commits doesn't lead back to that one" \
  'update(); world["pr_commits"] = [[head]]'
unjudged "a list of files GitHub cut off" "GitHub cut off the list of files at" \
  'update(); world["github_says"]["git/trees/" + "e5" * 20] = {"text": json.dumps({"tree": [], "truncated": True})}'
unjudged "a list of files with nothing in it" "GitHub shows no change in it" \
  'update(); world["github_says"]["git/trees/"] = {"text": json.dumps({"tree": [], "truncated": False})}'
left "a comment on the task while GitHub is read" "app#1 has a comment that what's left was judged without" \
  'update(); world["comment_during"] = comment(1)'

# An answer that isn't there is an error, so mill-start's log says so. The next pass asks again.
broken() {
  new "update(); world['github_says']['$2'] = $3"
  run
  check "an error, and left: $1" "1 0 yes" "$rc $(writes) $(says "left app#2: could not finish it: $4" err)"
}
for what in git/commits/ compare/ git/trees/; do
  broken "GitHub fails at $what" "$what" "{'fails': 'HTTP 502'}" "gh failed (rc=1): HTTP 502"
  broken "an empty answer from $what" "$what" "{'text': '{}'}" "GitHub's answer on what e5e5e5e adds to the judged a1a1a1a can't be read"
  broken "no JSON from $what" "$what" "{'text': ''}" "GitHub's answer on what e5e5e5e adds to the judged a1a1a1a can't be read"
done
broken "a merge commit with no parents" "git/commits/" "{'text': '{\"parents\": []}'}" "GitHub's answer on what"
new 'update(); world["github_says"]["compare/"] = {"after": 20, "text": "{}"}'
rc=0
python3 - "$here/mill-finish" >"$CASE/out" 2>"$CASE/err" <<'PY' || rc=$?
import importlib.machinery, importlib.util, sys
sys.dont_write_bytecode = True
loader = importlib.machinery.SourceFileLoader("mill_finish", sys.argv[1])
finish = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(finish)
finish.TOOL_SECONDS = 2
sys.exit(finish.main([]))
PY
check "an error, and left: GitHub too slow" "1 0 yes" "$rc $(writes) $(says "left app#2: could not finish it: gh did not finish in 2s" err)"

left "a newer attempt that found something" "not done: B" \
  'work["artifacts"].insert(0, record(said("- B"), attempt=10)); work["artifacts"].append(record(said(), attempt=9))'
# A comment on the task is a request like any other, so one the review session never saw holds the gate.
left "a comment on the task after the judgement" "app#1 has a comment that what's left was judged without" \
  'work["comments"] = [comment(1)]'
left "one after another that was judged" "app#1 has a comment that what's left was judged without" \
  'say(seen=comment(1)["id"]); work["comments"] = [comment(1), comment(2)]'
left "a judgement that names a comment the task doesn't have" "app#1 has a comment that what's left was judged without" \
  'say(seen=comment(9)["id"]); work["comments"] = [comment(1)]'
new 'say(seen=comment(2)["id"]); work["comments"] = [comment(1), comment(2), comment(3, resolved_at="2026-01-01T00:00:00Z")]'
run
check "comments the judgement saw, and a resolved one, don't hold it" "0 1" "$rc $(writes)"
new 'say(seen=comment(2)["id"]); work["comments"] = [comment(1), comment(2, resolved_at="2026-01-01T00:00:00Z")]'
run
check "nor when the last one it saw was resolved since" "0 1" "$rc $(writes)"
# skift keeps what an edit replaced, with the time of the edit. The run began at noon.
edited='"revisions": [{"body": "Also B.", "created_at": "2026-01-01T09:00:00Z"}, {"body": "Also C?", "created_at": "AT"}]'
left "a comment the judgement saw, edited after the run began" "a comment on app#1 was edited after the run began" \
  "say(seen=comment(1)['id']); work['comments'] = [comment(1, **{${edited/AT/2026-01-01T12:00:01.123456Z}})]"
new "say(seen=comment(2)['id']); work['comments'] = [comment(1, resolved_at='2026-01-02T00:00:00Z', **{${edited/AT/2026-01-01T13:00:00Z}}), comment(2, **{${edited/AT/2026-01-01T11:59:59Z}})]"
run
check "one edited before the run, and a resolved one, don't hold it" "0 1" "$rc $(writes)"
unreadable() { left "a record that $1" "can't be read" "$2"; }
unreadable "is prose" 'work["artifacts"][1] = record("All done, nothing left.")'
unreadable "is empty" 'work["artifacts"][1] = record("")'
unreadable "has words before it" 'work["artifacts"][1] = record("B is missing.\n\n" + said())'
unreadable "has words after Nothing" 'say("Nothing. But B still crashes.")'
unreadable "lists nothing done" 'say(done="Nothing.")'
unreadable "leaves out a heading" 'work["artifacts"][1] = record(said().replace("## After merging\nNothing.\n\n", ""))'
unreadable "has a heading twice" 'say("Nothing.\n\n## Not done\n- B")'
unreadable "has a heading of its own" 'say(done="- A\n\n## Not checked\n- B")'
unreadable "has a short commit" 'say(commit="a1a1a1a")'
unreadable "doesn't say which comment it saw last" 'say(seen="the one about C")'

new 'say("- Nothing.", "- Nothing", "- Nothing.")'
run
check "a list that says only Nothing is nothing" "0 1 no" "$rc $(writes) $(says "Side notes" writes)"
left "a list with Nothing and something else" "not done: Nothing.; B" 'say("- Nothing.\n- B")'

new 'say(notes="- The parser next door has the same bug.")'
run
check "side notes: completes, and the result keeps them" "0 1 yes" \
  "$rc $(writes) $(says "The parser next door has the same bug." writes)"

# Reopened, after this script or a person completed it.
new
run
python3 - "$CASE/world.json" <<'PY'
import json, sys
world = json.load(open(sys.argv[1]))
world["gates"][0]["status"] = "open"
json.dump(world, open(sys.argv[1], "w"))
PY
run
check "a reopened gate is left" "0 1 yes" "$rc $(writes) $(says "a person has reopened" out)"
left "a gate a person completed and reopened, or commented on" "a person has reopened" 'gate["human_touched"] = True'

# Josh acts on the gate while the pass runs, after skift listed it.
left "a gate commented on during the pass" "a person has reopened, held" 'world["meanwhile"] = {"human_touched": True}'
left "a gate held during the pass" "a person has reopened, held" 'world["meanwhile"] = {"held": True}'
left "a gate completed during the pass" "it was answered" 'world["meanwhile"] = {"status": "done", "human_touched": True}'

# Reverted before the pass. Each message is one GitHub or git writes, on the second page.
reverted() { left "reverted, $1" "merged and then reverted" "world['main_since'][1].append($2)"; }
reverted "GitHub's button, merged by squash" "'Revert \"fix: a thing\" (#6)\n\nReverts technicalpickles/app#5'"
reverted "GitHub's button, with another title" "'Undo it (#6)\n\nReverts technicalpickles/app#5'"
reverted "its title alone" "'Revert \"fix: a thing\" (#6)'"
reverted "git revert of the merge" "'Revert \"fix: a thing (#5)\"\n\nThis reverts commit ' + merge + '.'"
reverted "one commit of the pull request" "'undo part\n\nThis reverts commit ' + head[:10] + '.'"
new 'world["main_since"][1] += ["Revert \"fix: another\" (#8)\n\nReverts technicalpickles/app#55", "Revert \"x\"\n\nThis reverts commit " + "d4" * 20]'
run
check "another pull request's revert does not hold it" "0 1" "$rc $(writes)"

new 'world["skift_down"] = True'
run
check "skift down: an error, nothing written" "1 0 yes" "$rc $(writes) $(says "could not read mill's gates" err)"

two='world["projects"]["web"] = "https://github.com/technicalpickles/web.git"
world["nodes"].append({"id": "W2", "reference": "web#1"})
world["shown"]["web#1"] = work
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

# The workflow this reads after: the form its skill shows parses, the reviewer's session runs the step
# after its verdict and before the pull request, the gate quotes the answer and says what merging does,
# and only the scripts that run in mill's VM ask for a bootstrap.
cat >"$TMP/workflow.py" <<'PY'
import importlib.machinery, importlib.util, re, sys, textwrap
from fnmatch import fnmatch
from pathlib import Path
sys.dont_write_bytecode = True
root = Path(sys.argv[1]).parent
loader = importlib.machinery.SourceFileLoader("mill_finish", str(root / "scripts/mill-finish"))
finish = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(finish)
flow = root / "mill/workflows/gated-quick-fix"
skill = (flow / "skills/whats-left/SKILL.md").read_text()
form = textwrap.dedent(re.search(r"^    Judged commit:.*?(?=^\S)", skill, re.M | re.S).group())
record = finish.whats_left(form)
said = record[-1]
print({name: len(items) for name, items in said.items()})
steps = re.split(r"^  - name: ", (flow / "workflow.yaml").read_text(), flags=re.M)[1:]
names = [step.split("\n")[0] for step in steps]
at = names.index(finish.WHATS_LEFT_STEP)
print(names[at - 1:at + 2], "session: review\n" in steps[at], "evidence: artifact\n" in steps[at])
gate = " ".join(steps[-1].split())
print("mill-step-" + names[-1] == finish.MERGE_GATE_STEP, '{{artifact "whats-left" | head' in gate,
      "scripts/mill-finish completes this node" in gate, "to keep it open whatever the list says, comment" in gate)
print(re.search(r"title: '(.*?)'", gate).group(1), "Editing {{.NodeRef}} itself doesn't count" in gate, "Update branch is fine" in gate)
quoted = finish.whats_left("The gate's own text.\n- \"Nothing.\" under both\n\n" + form)
print(quoted == record)
bootstraps = re.findall(r"`([^`]+)`", re.search(r"^- `brinestead`.*?(?=The\s+(?:other|prod))", skill, re.M | re.S).group())
print("bootstrap for", [name for name in ("mill-finish", "mill-mcp", "mill-repo", "mill-start", "mill-tick", "mill-token")
                       if any(fnmatch(name, path.removeprefix("scripts/")) for path in bootstraps)])
PY
check "the workflow's step, form and gate text are the ones this reads" \
  "{'Not done': 1, 'After merging': 1, 'Side notes': 0, 'Done': 1}
['review', 'whats-left', 'pr'] True True
True True True True
Merge the pull request for {{.NodeRef}} True True
True
bootstrap for ['mill-tick', 'mill-token']" "$(python3 "$TMP/workflow.py" "$here" 2>&1)"

[ "$fails" -eq 0 ] || { echo "$fails failed"; exit 1; }
echo "all passed"
