#!/usr/bin/env python3
"""scripts/mill-land against a stub gh and skift, a fake VM, and a real git repository in GitHub's place. A pull request
is a real branch, so what an update from main does to it is git's answer. The stubs keep what they're told,
so a second run reads what the first one did."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The only clock here: the script and the commits get it too, so how long a run takes changes nothing. It's in the
# past, so anything that still asks the real clock finds every approval late.
NOW = int(datetime(2026, 6, 1, 12, tzinfo=timezone.utc).timestamp())
MINUTE, HOUR = 60, 3600
REPO = "technicalpickles/app"

STUB = """#!/usr/bin/env python3
import json, os, subprocess, sys, time
from pathlib import Path
case, args = Path(os.environ["CASE"]), sys.argv[1:]
world = json.loads((case / "world.json").read_text())
def save():
    (case / "world.json").write_text(json.dumps(world))
def flag(name):
    return args[args.index(name) + 1]
def write(apply):
    # A write breaks once: "fail" refuses it, "lost" does it and then errors.
    how = world["breaks"].pop(key, None)
    with open(case / "writes", "a") as f:
        f.write(json.dumps([tool, *args]) + "\\n")
    if how != "fail":
        apply()
    save()
    if how:
        sys.exit(f"{tool} stub: refused")
def git(*a):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
    return subprocess.run(["git", "-C", str(case / "origin"), *a], check=True, capture_output=True, text=True, env=env).stdout.strip()
def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
def pull(n):
    return next((p for p in world["prs"] if p["number"] == int(n)), None) or sys.exit("gh stub: HTTP 404")
"""

GH = STUB + """
tool = "gh"
with open(case / "gh-calls", "a") as f:
    f.write(json.dumps(args) + "\\n")
sys.exit(f"gh stub: unexpected {args}")
"""

SKIFT = STUB + """
tool = "skift"
if args[:2] == ["node", "list"]:
    if world["skift_down"]:
        sys.exit("skift stub: unavailable")
    nodes = world["notes"] if "mill-land" in args else world["gates"] if "mill-gate" in args else world["nodes"]
    if "--status" in args:
        nodes = [n for n in nodes if n["status"] == flag("--status")]
    print(json.dumps({"nodes": nodes} if nodes else {}))
elif args[:2] == ["node", "show"]:
    node = next(n for n in world["gates"] + world["nodes"] if n["reference"] == args[2])
    print(json.dumps({"node": node, "result": node.get("result")}))
elif args[:2] == ["project", "show"]:
    print(json.dumps({"project": {"slug": args[2], "vcs_url": "https://github.com/technicalpickles/" + args[2]}}))
elif args[0] == "create":
    key = "create"
    def create():
        if flag("--request-id") not in [n["request"] for n in world["notes"]]:
            world["notes"].append({"reference": f"app#{200 + len(world['notes'])}", "status": "open", "title": args[1],
                                   "body": flag("--body"), "request": flag("--request-id"),
                                   "for": flag("--assignee-kind"), "labels": [flag("--label")]})
    write(create)
elif args[0] == "update":
    key = "retell"
    write(lambda: next(n for n in world["notes"] if n["reference"] == args[1]).update(
        title=flag("--title"), body=flag("--body")))
elif args[0] == "complete":
    key = "complete"
    write(lambda: next(n for n in world["notes"] if n["reference"] == args[1]).update(status="done"))
else:
    sys.exit(f"skift stub: unexpected {args}")
"""


# What the fake VM's curl gets: the status, then the body. All that mill-land reads.
API = STUB + """
import base64, re
from urllib.parse import parse_qs
tool, (path, _, asked) = "app", args[0].partition("?")
asked = {k: v[0] for k, v in parse_qs(asked).items()}
def say(status, out):
    print(status)
    print(json.dumps(out, separators=(",", ":")))
    sys.exit()
def pull(n):
    return next((p for p in world["prs"] if p["number"] == int(n)), None) or say(404, {"message": "Not Found"})
def rest(p):
    return {"number": p["number"], "html_url": p["live"]["url"], "state": "open" if p["live"]["state"] == "OPEN" else "closed",
            "head": {"ref": p["branch"], "sha": p["live"]["state"] == "OPEN" and git("rev-parse", p["branch"]) or p.get("head"),
                     "repo": {"full_name": "technicalpickles/app"}},
            "base": {"ref": p["live"]["baseRefName"], "repo": {"default_branch": "main"}}}
if world.get("app_down"):
    say(500, {})
repo = "repos/technicalpickles/app"
if os.environ["METHOD"] == "POST":
    run = int(re.fullmatch(repo + "/actions/runs/([0-9]+)/rerun-failed-jobs", path)[1])
    p, key, args = pull(run - 900), "rerun", ["rerun", str(run)]
    def rerun():
        for c in p["checks"]:
            if c["__typename"] == "CheckRun":
                c.update(status="QUEUED", conclusion=None)
                c["checkSuite"] = {"workflowRun": {"databaseId": run, "runAttempt": 2, "workflow": {"name": "CI"}}}
    try:
        write(rerun)
    except SystemExit:
        say(502, {"message": "broken"})
    say(201, {})
if os.environ["METHOD"] == "PUT":
    number, key = re.fullmatch(repo + "/pulls/([0-9]+)/(merge|update-branch)", path).groups()
    p, key, body = pull(number), key.removesuffix("-branch"), json.load(sys.stdin)
    head = git("rev-parse", p["branch"])
    if body.pop("sha" if key == "merge" else "expected_head_sha") != head:
        say(409 if key == "merge" else 422, {"message": "Head branch was modified"})
    def merge():
        p["head"] = head
        git("checkout", "-q", "main")
        git("-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "--no-edit", p["branch"])
        p["live"]["state"] = "MERGED"
    def update():
        git("checkout", "-q", p["branch"])
        git("-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-edit", "main")
        p["checks"] = []
    args = [key, number, head, *body.values()]
    try:
        write(merge if key == "merge" else update)
    except SystemExit:
        say(502, {"message": "broken"})
    say(*(200, {"merged": True}) if key == "merge" else (202, {"message": "Updating pull request branch."}))
if path == "graphql":
    p = pull(json.load(sys.stdin)["variables"]["number"])
    if p.get("down"):
        say(502, {})
    live = p["live"]
    head = git("rev-parse", p["branch"]) if live["state"] == "OPEN" else p["head"]
    nodes = [{"checkSuite": {"workflowRun": {"databaseId": 900 + p["number"], "runAttempt": 1, "workflow": {"name": "CI"}}},
              **c} if c["__typename"] == "CheckRun" else c for c in p["checks"]]
    live = {**live, "number": p["number"], "headRefName": p["branch"], "headRefOid": head, "commits": {"nodes": [{"commit": {
        "oid": head, "committedDate": iso(int(git("show", "-s", "--format=%ct", head))),
        "statusCheckRollup": {"contexts": {"pageInfo": {"hasNextPage": p.get("many", False)}, "nodes": nodes}} if nodes else None}}]}}
    for review in live["reviews"]["nodes"]:
        review.setdefault("commit", {"oid": head})
    if "meanwhile" in p:  # what happens to it right after this read
        p["live"].update(p.pop("meanwhile"))
    save()
    errors = {"errors": [{"message": "Resource not accessible by integration"}]} if p.get("hidden") else {}
    say(200, {"data": {"repository": {"pullRequest": live}}, **errors})
path = path.lower()
if m := re.fullmatch(repo + "/pulls/([0-9]+)/reviews", path):
    say(200, [{"state": r["state"], "submitted_at": r["submittedAt"], "user": {"login": "technicalpickles"}}
              for r in pull(m[1])["live"]["reviews"]["nodes"]])
elif m := re.fullmatch(repo + "/pulls/([0-9]+)", path):
    say(200, rest(pull(m[1])))
elif path == repo + "/pulls":
    say(200, [rest(p) for p in world["prs"] if asked["state"] in ("all", p["live"]["state"].lower())
              and asked.get("head") in (None, "technicalpickles:" + p["branch"])])
elif m := re.fullmatch(repo + "/compare/main[.]{3}([0-9a-f]{40})", path):
    say(200, {"behind_by": int(git("rev-list", "--count", m[1] + "..main"))})
elif path == repo + "/rules/branches/main":
    say(200, [t if isinstance(t, dict) else {"type": t} for t in world["rules"]])
elif path == repo + "/branches/main/protection":
    if not os.environ["AS_ADMIN"] or world.get("protection_hidden"):
        say(403, {"message": "Resource not accessible by integration"})
    if world["protection"] is None:
        say(404, {"message": "Branch not protected"})
    say(200, world["protection"])
sys.exit(f"github-api stub: unexpected {args}")
"""


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check_run(name="test", conclusion="SUCCESS", attempt=1, workflow="CI", run=905, started="2026-01-01T00:00:00Z"):
    return {"__typename": "CheckRun", "name": name, "status": "COMPLETED" if conclusion else "IN_PROGRESS",
            "conclusion": conclusion, "startedAt": started,
            "checkSuite": {"workflowRun": {"databaseId": run, "runAttempt": attempt, "workflow": {"name": workflow}}}}


def owner_status(state):
    return {"__typename": "StatusContext", "context": "owner-approved", "state": state}


class Case(unittest.TestCase):
    """app#1 is the work, app#2 its gate, and #5 its pull request: approved an hour ago, current and green."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        root = self.dir / "root"
        (root / "scripts").mkdir(parents=True)
        for name in ("mill-finish", "mill-tick", "mill_github.py", "mill-start"):
            shutil.copy(HERE / name, root / "scripts")
        (root / "mill").mkdir()
        shutil.copy(HERE.parent / "mill/app-permissions.toml", root / "mill")
        script = (HERE / "mill-land").read_text()
        self.assertIn("time.time()", script)
        self.script = root / "scripts" / "mill-land"
        self.script.write_text(script.replace("time.time()", str(NOW)))
        (self.dir / "gitconfig").write_text(f'[url "{self.dir}/origin"]\n\tinsteadOf = https://github.com/{REPO}.git\n')
        self.tiers = root / "tiers.toml"
        (self.dir / "bin").mkdir()
        subprocess.run([sys.executable, str(HERE / "mill_github_fake.py"), str(self.dir / "bin")], check=True)
        for name, text in (("gh", GH), ("skift", SKIFT), ("github-api", API)):
            path = self.dir / "bin" / name
            path.write_text(text)
            path.chmod(0o755)
        self.opt_in("within-rules")
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.dir / "origin")], check=True)
        self.commit("main", 9 * HOUR, a="a\n" * 9, b="b\n")
        self.world = {"prs": [], "gates": [], "nodes": [], "notes": [], "rules": ["update", "deletion"], "breaks": {},
                      "skift_down": False,
                      "protection": {"required_status_checks": {"strict": True, "contexts": ["test"]},
                                     "enforce_admins": {"enabled": False}, "required_signatures": {"enabled": False}}}
        self.pr = self.add(5)
        self.review = self.pr["live"]["reviews"]["nodes"][0]

    def opt_in(self, mode):
        merge = f'merge_on_approval = "{mode}"\n' if mode else ""
        self.tiers.write_text(f'[[repo]]\nname = "{REPO}"\ntiers = ["active"]\n{merge}')

    def git(self, *args, ago=0):
        when = f"{NOW - ago} +0000"
        env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when}
        p = subprocess.run(["git", "-C", str(self.dir / "origin"), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                           capture_output=True, text=True, env=env, check=True)
        return p.stdout.strip()

    def commit(self, branch, ago, **files):
        self.git("checkout", "-q", branch) if branch != "main" or (self.dir / "origin/a").exists() else None
        for name, text in files.items():
            (self.dir / "origin" / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x", ago=ago)
        return self.git("rev-parse", "HEAD")

    def update(self, ago, branch="mill/app-1", of="main"):
        self.git("checkout", "-q", branch)
        self.git("merge", "-q", "--no-ff", "--no-edit", of, ago=ago)
        return self.git("rev-parse", "HEAD")

    def add(self, number, approved=HOUR, work=None):
        """A pull request with its gate and work node, approved that long ago."""
        work = work or 1 + 10 * len(self.world["prs"])
        branch = f"mill/app-{work}"
        self.git("checkout", "-q", "-b", branch, "main")
        head = self.commit(branch, 8 * HOUR, **{f"pr{number}": "new\n"})
        url = f"https://github.com/{REPO}/pull/{number}"
        pr = {"number": number, "branch": branch, "checks": [check_run(run=900 + number)],
              "live": {"url": url, "state": "OPEN", "isDraft": False, "baseRefName": "main", "mergeable": "MERGEABLE",
                       "mergeStateStatus": "CLEAN", "reviewDecision": None, "timelineItems": {"nodes": []},
                       "dismissals": {"nodes": []},
                       "comments": {"nodes": []},
                       "reviews": {"nodes": [{"databaseId": 1000 + number, "state": "APPROVED",
                                              "submittedAt": iso(NOW - approved), "commit": {"oid": head}}]}}}
        self.world["prs"].append(pr)
        self.world["nodes"].append({"id": f"W{work}", "reference": f"app#{work}", "status": "open", "title": "x"})
        self.world["gates"].append({"id": f"G{work}", "reference": f"app#{work + 1}", "parent_id": f"W{work}",
                                    "status": "open", "labels": ["mill-gate", "mill-step-merge-decision"],
                                    "body": f"Pull request: {url}\n"})
        return pr

    def run_it(self, *args):
        """Run it, and return the writes it made. self.world is what they left."""
        (self.dir / "world.json").write_text(json.dumps(self.world))
        (self.dir / "writes").write_text("")
        (self.dir / "gh-calls").write_text("")
        (self.dir / "vm-log").write_text("")
        env = {"PATH": f"{self.dir}/bin:{os.environ['PATH']}", "HOME": str(self.dir), "CASE": str(self.dir),
               "BRINED_ALMANAC_STATE": str(self.dir / "state"), "FAKE_GITCONFIG": str(self.dir / "gitconfig"),
               "GIT_COMMITTER_DATE": f"{NOW} +0000", "GIT_AUTHOR_DATE": f"{NOW} +0000"}
        p = subprocess.run([sys.executable, str(self.script), *args], capture_output=True, text=True, env=env)
        self.out, self.rc = p.stdout + p.stderr, p.returncode
        self.assertNotIn("Traceback", self.out)
        self.world = json.loads((self.dir / "world.json").read_text())
        self.pr = self.world["prs"][0]
        return [json.loads(line) for line in (self.dir / "writes").read_text().splitlines()]

    def verbs(self, *args):
        """The writes by name, each with its pull request or task. "tell 1005-checks" files a task about that
        approval and kind of reason, "retell app#200" rewrites one."""
        out = []
        for w in self.run_it(*args):
            out.append(f"{w[1]} {w[2]}" if w[0] == "app" else
                       "tell " + re.match(r"mill-land-app#\d+-(\d+-[a-z]+)", w[w.index("--request-id") + 1])[1]
                       if w[1] == "create" else f"retell {w[2]}" if w[1] == "update" else f"{w[1]} {w[2]}")
        return out

    def approve(self, ago, pr=None):
        """Make the approval that old."""
        (pr or self.pr)["live"]["reviews"]["nodes"][0]["submittedAt"] = iso(NOW - ago)

    def comment(self):
        self.pr["live"]["comments"]["nodes"] = [{"author": {"login": "technicalpickles"}, "createdAt": iso(NOW - 60)}]

    def open_tasks(self):
        return [n["title"] for n in self.world["notes"] if n["status"] == "open"]

    def unread_since(self, ago, clock="since"):
        """Make what's kept say that the pull request couldn't be read since then."""
        path = self.dir / "state/mill-land.reads.json"
        reads = json.loads(path.read_text())
        reads[f"{REPO}#5"][clock] = NOW - ago
        path.write_text(json.dumps(reads))

    def green(self, pr=None):
        (pr or self.pr)["checks"] = [check_run(run=900 + (pr or self.pr)["number"])]


class Landing(Case):
    def test_approved_current_and_green_is_merged_at_that_head(self):
        head = self.git("rev-parse", "mill/app-1")
        self.assertEqual(self.run_it(), [["app", "merge", "5", head, "merge"]])
        self.assertEqual(self.rc, 0)
        self.assertEqual(self.verbs(), [])

    def test_the_whole_way(self):
        self.commit("main", HOUR // 2, b="more\n")
        self.assertEqual(self.verbs(), ["update 5"])
        self.assertEqual(self.verbs(), [], "waits for checks")
        self.pr["checks"] = [check_run(conclusion="FAILURE")]
        self.assertEqual(self.verbs(), ["rerun 905"])
        self.assertEqual(self.verbs(), [], "waits for the rerun")
        self.green()
        self.assertEqual(self.verbs(), ["merge 5"])
        self.assertEqual(self.world["notes"], [])

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.verbs("--dry-run"), [])
        self.assertIn(f"would merge https://github.com/{REPO}/pull/5", self.out)
        self.pr["checks"] = [check_run(conclusion="FAILURE", attempt=2)]
        self.assertEqual(self.verbs("--dry-run"), [])
        self.assertIn("would file a task for Josh in app: Fix the checks of app#5", self.out)
        self.assertEqual(self.verbs(), ["tell 1005-checks"])
        self.green()
        self.pr["live"]["isDraft"] = True
        self.assertEqual(self.verbs("--dry-run"), [])
        self.assertIn("would rewrite app#200", self.out)

    def test_only_where_opted_in(self):
        self.opt_in(None)
        self.assertEqual(self.verbs(), [])
        self.assertIn("no repository has merge_on_approval", self.out)
        self.opt_in("within-rules")
        self.world["gates"][0]["body"] = self.world["gates"][0]["body"].replace(REPO, "technicalpickles/other")
        self.assertEqual((self.verbs(), self.rc, self.out), ([], 0, ""))
        self.opt_in("always")
        self.assertEqual(self.verbs(), [])
        self.assertEqual(self.rc, 1)

    def test_only_the_run_s_own_newest_pull_request(self):
        self.world["prs"].append({**self.pr, "number": 6})
        self.assertEqual(self.verbs(), [])
        self.assertIn("the newest pull request", self.out)

    def test_only_merge_gates_of_open_work(self):
        self.world["nodes"][0]["status"] = "done"
        self.assertEqual(self.verbs(), [])
        self.world["nodes"][0]["status"] = "open"
        self.world["gates"][0]["labels"] = ["mill-gate", "mill-step-test-park"]
        self.assertEqual(self.verbs(), [])

    def test_two_runs_at_once(self):
        import fcntl
        (self.dir / "state").mkdir()
        with open(self.dir / "state/mill-land.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertEqual(self.verbs(), [])
        self.assertIn("another run", self.out)


class Approval(Case):
    def not_landed(self, why):
        self.assertEqual([v for v in self.verbs() if not v.startswith("tell")], [])
        self.assertIn(why, self.out)

    def test_needed(self):
        self.pr["live"]["reviews"]["nodes"] = []
        self.not_landed("waits for technicalpickles's approval")
        self.assertEqual(self.world["notes"], [])

    def test_changes_requested_or_dismissed_later(self):
        for state in ("CHANGES_REQUESTED", "DISMISSED"):
            self.pr["live"]["reviews"]["nodes"][1:] = [{"databaseId": 7, "state": state, "submittedAt": iso(NOW - 60)}]
            self.not_landed("waits for technicalpickles's approval")
            self.assertEqual(self.world["notes"], [])

    def test_a_comment_after_it(self):
        self.pr["live"]["comments"]["nodes"] = [{"author": {"login": "technicalpickles"}, "createdAt": iso(NOW - 60)}]
        self.not_landed("you commented on it after")
        self.assertEqual(self.world["notes"], [], "they know, so nothing is said until it's late")
        self.pr["live"]["comments"]["nodes"] = []
        self.pr["live"]["reviews"]["nodes"].append({"databaseId": 7, "state": "COMMENTED", "submittedAt": iso(NOW - 60)})
        self.not_landed("you commented on it after")

    def test_an_earlier_comment_or_a_bot_s_is_no_matter(self):
        self.pr["live"]["comments"]["nodes"] = [
            {"author": {"login": "technicalpickles"}, "createdAt": iso(NOW - 2 * HOUR)},
            {"author": {"login": "renovate"}, "createdAt": iso(NOW - 60)}, {"author": None, "createdAt": iso(NOW - 60)}]
        self.assertEqual(self.verbs(), ["merge 5"])

    def test_a_push_cancels_it(self):
        self.commit("mill/app-1", 60, b="slipped in\n")
        self.assertEqual(self.verbs(), ["tell 1005-changed"])
        self.assertIn("isn't an update from main", self.world["notes"][0]["body"])

    def test_a_push_of_an_older_commit_cancels_it(self):
        self.commit("mill/app-1", 3 * HOUR, b="made before the approval\n")
        self.assertEqual(self.verbs(), ["tell 1005-changed"])

    def test_an_update_from_main_keeps_it(self):
        self.commit("main", 50 * MINUTE, b="more\n")
        self.update(40 * MINUTE)
        self.commit("main", 30 * MINUTE, b="more still\n")
        self.update(20 * MINUTE)
        self.assertEqual(self.verbs(), ["merge 5"])

    def test_an_update_that_merges_a_file_both_changed_keeps_it(self):
        self.review["commit"]["oid"] = self.commit("mill/app-1", 2 * HOUR, a="a\n" * 8 + "ours\n")
        self.commit("main", 50 * MINUTE, a="theirs\n" + "a\n" * 8)
        self.update(40 * MINUTE)
        self.assertEqual(self.verbs(), ["merge 5"])

    def test_an_update_with_something_added_cancels_it(self):
        self.commit("main", 50 * MINUTE, b="more\n")
        self.update(40 * MINUTE)
        (self.dir / "origin/a").write_text("slipped in\n")
        self.git("commit", "-q", "-a", "--amend", "--no-edit", ago=30 * MINUTE)
        self.assertEqual(self.verbs(), ["tell 1005-changed"])
        self.assertIn("changes something else too", self.out)

    def test_a_merge_of_another_branch_cancels_it(self):
        self.git("checkout", "-q", "-b", "other", "main")
        self.commit("other", HOUR, b="not on main\n")
        self.update(40 * MINUTE, of="other")
        self.assertEqual(self.verbs(), ["tell 1005-changed"])

    def test_github_moving_it_to_a_new_head_proves_nothing(self):
        self.review["commit"]["oid"] = self.commit("mill/app-1", 60, b="slipped in\n")
        self.assertEqual(self.verbs(), ["tell 1005-changed"])
        self.world["notes"] = []
        self.git("reset", "-q", "--hard", "HEAD^")
        self.commit("main", 50 * MINUTE, b="more\n")
        self.pr["live"]["reviews"]["nodes"][0]["commit"]["oid"] = self.update(40 * MINUTE)
        self.assertEqual(self.verbs(), ["merge 5"])

    def test_a_new_base_or_a_reopen_cancels_it(self):
        self.pr["live"]["timelineItems"]["nodes"] = [{"createdAt": iso(NOW - 60)}]
        self.assertEqual(self.verbs(), ["tell 1005-changed"])

    def test_someone_s_request_for_changes_a_draft_and_a_touched_gate(self):
        self.pr["live"]["reviewDecision"] = "CHANGES_REQUESTED"
        self.not_landed("request for changes stands")
        self.pr["live"].update(reviewDecision=None, isDraft=True)
        self.not_landed("a draft")
        self.pr["live"]["isDraft"] = False
        self.world["gates"][0]["held"] = True
        self.not_landed("is held")

    def test_a_comment_or_a_push_as_it_merges(self):
        self.pr["meanwhile"] = {"comments": {"nodes": [{"author": {"login": "technicalpickles"}, "createdAt": iso(NOW)}]}}
        self.assertEqual(self.verbs(), [])
        self.assertEqual(self.rc, 1)
        self.assertIn("changed as it was about to be merged", self.out)

    def test_a_push_as_it_merges(self):
        self.commit("main", 50 * MINUTE, b="more\n")
        self.update(40 * MINUTE)
        land = self.script.read_text()
        # Right after the decision, and before the look that comes ahead of the merge.
        marker = '        pull = step.seen.pull\n'
        self.assertIn(marker, land)
        push = f"""        import subprocess
        subprocess.run("git checkout -q mill/app-1 && echo x >b && git -c user.name=t -c user.email=t@t commit -qam x",
                       shell=True, check=True, cwd={str(self.dir / 'origin')!r})
"""
        self.script.write_text(land.replace(marker, push + marker))
        self.assertEqual(self.verbs(), [], self.out)
        self.assertEqual(self.rc, 1)
        self.assertIn("moved while it was being read", self.out)

    def test_closed(self):
        self.pr["head"] = self.git("rev-parse", "mill/app-1")
        self.pr["live"]["state"] = "CLOSED"
        self.assertEqual(self.verbs(), [])
        self.assertEqual(self.world["notes"], [])


class JoshsLogin(Case):
    """gh is Josh's login, and from launchd each use of it waits for them to answer a prompt. Their approval on GitHub is
    meant to be their last touch, so nothing on the way to a merge may use it."""

    def gh_calls(self):
        return (self.dir / "gh-calls").read_text().splitlines()

    def unapproved(self):
        self.pr["live"]["reviews"]["nodes"] = []

    def test_not_used_before_an_approval(self):
        self.unapproved()
        self.assertEqual((self.verbs(), self.rc, self.gh_calls()), ([], 0, []), self.out)
        self.assertIn("waits for technicalpickles's approval", self.out)

    def test_an_approved_pull_request_lands_without_it(self):
        self.commit("main", HOUR // 2, b="more\n")
        self.assertEqual((self.verbs(), self.gh_calls()), (["update 5"], []), self.out)
        self.assertEqual((self.verbs(), self.gh_calls()), ([], []), self.out)
        self.pr["checks"] = [check_run(conclusion="FAILURE")]
        self.assertEqual((self.verbs(), self.gh_calls()), (["rerun 905"], []), self.out)
        self.green()
        self.assertEqual((self.verbs(), self.gh_calls()), (["merge 5"], []), self.out)

    def test_not_used_when_something_is_in_the_way(self):
        self.pr["live"]["mergeable"] = "CONFLICTING"
        self.assertEqual((self.verbs(), self.gh_calls()), (["tell 1005-conflict"], []), self.out)
        self.assertEqual((self.verbs(), self.gh_calls()), ([], []), self.out)

    def test_not_used_when_a_check_before_the_merge_says_no(self):
        self.pr["meanwhile"] = {"isDraft": True}
        self.assertEqual((self.verbs(), self.gh_calls()), ([], []), self.out)

    def test_not_used_after_a_request_for_changes(self):
        self.review["state"] = "CHANGES_REQUESTED"
        self.assertEqual((self.verbs(), self.gh_calls()), ([], []), self.out)

    def test_not_used_to_close_an_unreadable_task(self):
        self.unapproved()
        self.world["notes"] = [{"reference": "app#200", "status": "open", "title": "can't land", "for": "user",
                                "labels": ["mill-land"],
                                "body": f"mill-land: https://github.com/{REPO}/pull/5 approval 0 unreadable\n"}]
        self.assertEqual((self.verbs(), self.gh_calls()), (["complete app#200"], []), self.out)

    def test_not_used_when_the_pull_request_was_closed(self):
        self.pr["live"]["state"] = "CLOSED"
        self.assertEqual((self.verbs(), self.rc, self.gh_calls()), ([], 0, []), self.out)

    def test_an_approved_successor_of_a_closed_one_is_still_told(self):
        self.approve(3 * HOUR)
        self.world["prs"].append({**self.pr, "number": 6, "live": {**self.pr["live"],
                                  "url": f"https://github.com/{REPO}/pull/6"}})
        self.pr["live"] = {**self.pr["live"], "state": "CLOSED", "reviews": {"nodes": []}}
        self.pr["head"] = self.git("rev-parse", "mill/app-1")
        self.assertEqual(self.verbs(), ["tell 1005-stray"], self.out)

    def test_a_busy_vm_waits_without_using_it(self):
        (self.dir / "up").write_text("mill-tick@other.service\n")
        self.assertEqual((self.verbs(), self.rc, self.gh_calls()), ([], 0, []), self.out)
        self.assertIn("GitHub can't be read now", self.out)

    def test_a_failed_app_read_is_told_when_late_without_using_it(self):
        self.world["app_down"] = True
        self.assertEqual((self.verbs(), self.rc, self.gh_calls()), ([], 1, []), self.out)
        self.unread_since(3 * HOUR)
        self.assertEqual(self.verbs(), ["tell 0-unreadable"], self.out)
        self.assertEqual(self.gh_calls(), [])


    def test_a_vm_busy_for_a_day_is_told(self):
        (self.dir / "up").write_text("mill-tick@other.service\n")
        self.verbs()
        self.unread_since(3 * HOUR, "unasked")
        self.assertEqual(self.verbs(), [], self.out)
        self.unread_since(25 * HOUR, "unasked")
        self.assertEqual((self.verbs(), self.gh_calls()), (["tell 0-unreadable"], []), self.out)

    def test_a_repository_spelled_two_ways(self):
        self.add(6)
        self.world["gates"][1]["body"] = self.world["gates"][1]["body"].replace("/app/", "/App/")
        self.assertEqual(self.verbs(), ["merge 5", "update 6"], self.out)


    def test_one_failed_read_after_a_busy_spell_is_not_late(self):
        self.unapproved()
        (self.dir / "up").write_text("mill-tick@other.service\n")
        self.verbs()
        self.unread_since(3 * HOUR, "unasked")
        (self.dir / "up").unlink()
        self.world["app_down"] = True
        self.assertEqual(self.verbs(), [], self.out)

    def test_a_busy_vm_at_the_second_question_keeps_the_stray_task(self):
        self.approve(3 * HOUR)
        self.world["prs"].append({**self.pr, "number": 6, "live": {**self.pr["live"],
                                  "url": f"https://github.com/{REPO}/pull/6"}})
        self.pr["live"] = {**self.pr["live"], "state": "CLOSED", "reviews": {"nodes": []}}
        self.pr["head"] = self.git("rev-parse", "mill/app-1")
        self.assertEqual(self.verbs(), ["tell 1005-stray"], self.out)
        (self.dir / "up-next").write_text("mill-tick@other.service\n")
        self.assertEqual(self.verbs(), [], self.out)
        self.assertEqual(len(self.open_tasks()), 1)


class AdminRead(Case):
    """What protects the branch is read with a token of the read's own. mill never holds that one."""

    def vm_log(self):
        return (self.dir / "vm-log").read_text().splitlines()

    def test_the_token_only_reads_and_is_revoked(self):
        self.verbs()
        minted = [line.split()[2] for line in self.vm_log() if line.startswith("admin mint")]
        self.assertEqual(len(minted), 2, "one to decide, one right before the merge")
        for permissions in minted:
            self.assertIn("administration=read", permissions)
            self.assertNotIn("write", permissions)
        self.assertEqual(self.vm_log().count("admin gone"), 2)

    def test_a_rerun_has_a_token_that_can_do_nothing_else(self):
        self.pr["checks"] = [check_run(conclusion="FAILURE")]
        self.assertEqual(self.verbs(), ["rerun 905"])
        self.assertEqual([line.split()[2] for line in self.vm_log() if line.startswith("admin mint")][1:],
                         ["actions=write,metadata=read"])
        self.assertEqual(self.vm_log().count("admin gone"), 2)

    def test_without_the_permission_to_rerun_josh_is_told_once_what_to_click(self):
        (self.dir / "no-actions").touch()
        self.pr["checks"] = [check_run(conclusion="FAILURE")]
        self.assertEqual(self.verbs(), ["tell 1005-ungranted"], self.out)
        self.assertIn("Actions: Read and write", self.world["notes"][0]["body"])
        self.assertEqual(self.verbs(), [])
        (self.dir / "no-actions").unlink()
        self.assertEqual(self.verbs()[0], "rerun 905")

    def test_a_token_that_could_not_be_revoked_is_said(self):
        (self.dir / "revoke-fails").touch()
        self.assertEqual(self.verbs(), ["merge 5"], self.out)
        self.assertIn("could not revoke a token", self.out)

    def test_not_minted_before_an_approval(self):
        self.pr["live"]["reviews"]["nodes"] = []
        self.verbs()
        self.assertEqual([line for line in self.vm_log() if "admin" in line], [])

    def test_without_the_permission_josh_is_told_once_and_nothing_else_happens(self):
        (self.dir / "ungranted").touch()
        for expected in (["tell 0-ungranted"], [], []):
            self.assertEqual((self.verbs(), self.rc), (expected, 1), self.out)
            self.assertEqual((self.dir / "gh-calls").read_text(), "")
        self.assertIn("Administration: Read-only", self.world["notes"][0]["body"])
        (self.dir / "ungranted").unlink()
        self.assertEqual(self.verbs(), ["merge 5", "complete app#200"], self.out)

    def test_without_the_permission_a_task_josh_closed_stays_closed(self):
        (self.dir / "ungranted").touch()
        self.verbs()
        self.world["notes"][0]["status"] = "done"
        self.assertEqual(self.verbs(), [])

    def not_landed_until_late(self, why):
        self.assertEqual((self.verbs(), self.rc), ([], 1), self.out)
        self.assertIn(why, self.out)
        self.assertEqual((self.dir / "gh-calls").read_text(), "")

    def test_a_token_that_can_t_be_minted(self):
        (self.dir / "admin-mint-fails").touch()
        self.not_landed_until_late("op could not read it")
        self.unread_since(3 * HOUR)
        self.assertEqual(self.verbs(), ["tell 0-unreadable"])
        self.assertEqual(self.verbs(), [], "it still can't be looked at, so the task stays")

    def test_protection_github_won_t_show(self):
        self.world["protection_hidden"] = True
        self.world["rules"].append({"type": "required_status_checks",
                                    "parameters": {"required_status_checks": [{"context": "test"}]}})
        self.not_landed_until_late("HTTP 403")

    def test_a_pull_request_github_only_shows_in_part(self):
        self.pr["hidden"] = True
        self.not_landed_until_late("Resource not accessible by integration")

    def test_a_check_whose_workflow_github_doesn_t_show(self):
        def of_no_workflow(conclusion, started):
            return {**check_run(conclusion=conclusion, started=started),
                    "checkSuite": {"app": {"slug": "github-actions"}, "workflowRun": None}}
        self.pr["checks"] = [of_no_workflow("FAILURE", "2026-01-01T00:00:00Z"),
                             of_no_workflow("SUCCESS", "2026-01-01T00:01:00Z")]
        self.not_landed_until_late("which workflow")

    def test_more_rules_than_a_page(self):
        self.world["rules"] = ["update"] * 100
        self.not_landed_until_late("more rules than one page")


class Checks(Case):
    def test_a_failure_is_rerun_once_and_then_told_once(self):
        self.pr["checks"] = [check_run(conclusion="FAILURE"), check_run("lint", "FAILURE")]
        self.assertEqual(self.verbs(), ["rerun 905"], "both are one workflow run")
        self.pr["checks"] = [check_run(conclusion="FAILURE", attempt=2)]
        self.assertEqual(self.verbs(), ["tell 1005-checks"])
        self.assertEqual(self.world["notes"][0]["for"], "user")
        self.assertEqual(self.verbs(), [])
        self.world["notes"][0]["status"] = "done"
        self.assertEqual(self.verbs(), [], "Josh closed the task")
        self.commit("main", 60, b="more\n")
        self.assertEqual(self.verbs(), [], "main moving on doesn't start it over")

    def test_nothing_is_rerun_or_merged_while_another_check_runs(self):
        self.pr["checks"] = [check_run(conclusion="FAILURE"), check_run("lint", None)]
        self.assertEqual(self.verbs(), [])
        self.pr["checks"] = [check_run(), check_run("lint", None)]
        self.assertEqual(self.verbs(), [])

    def test_a_failure_nobody_can_rerun_is_told(self):
        self.pr["checks"].append({"__typename": "StatusContext", "context": "ci/other", "state": "FAILURE"})
        self.assertEqual(self.verbs(), ["tell 1005-checks"])

    def test_only_the_newest_run_of_a_check_counts(self):
        self.pr["checks"] += [check_run("lint", "FAILURE", run=1), check_run("lint", run=2, started="2026-01-01T00:01:00Z")]
        self.assertEqual(self.verbs(), ["merge 5"])

    def test_a_newer_run_that_has_not_started_counts(self):
        self.pr["checks"].append({**check_run(None, run=7, started=None), "name": "test", "status": "QUEUED"})
        self.assertEqual(self.verbs(), [])
        self.assertIn("checks aren't done: test", self.out)

    def test_none_yet_or_none_that_passed(self):
        self.pr["checks"] = []
        self.assertEqual(self.verbs(), [])
        self.pr["checks"] = [owner_status("SUCCESS")]
        self.assertEqual(self.verbs(), [])

    def test_a_conflict_is_told_once(self):
        self.pr["live"]["mergeable"] = "CONFLICTING"
        self.commit("main", 60, b="more\n")
        self.assertEqual(self.verbs(), ["tell 1005-conflict"])
        self.assertEqual(self.verbs(), [])

    def test_mergeable_unknown_waits(self):
        self.pr["live"]["mergeable"] = "UNKNOWN"
        self.assertEqual(self.verbs(), [])


class Rules(Case):
    def methods(self, *allowed):
        self.world["rules"] = [{"type": "pull_request", "parameters": {"allowed_merge_methods": list(allowed)}}]

    def test_the_method_is_one_the_rules_allow(self):
        self.methods("squash")
        self.assertEqual(self.run_it()[0][-1], "squash")

    def test_a_merge_commit_where_the_rules_leave_a_choice(self):
        self.methods("rebase", "squash", "merge")
        self.assertEqual(self.run_it()[0][-1], "merge")

    def test_two_rules_that_allow_nothing_together(self):
        self.methods("squash")
        self.world["rules"].append({"type": "pull_request", "parameters": {"allowed_merge_methods": ["merge"]}})
        self.assertEqual(self.verbs(), ["tell 1005-rule"])

    def test_no_required_checks_is_no_merge(self):
        for protection in (None, {"required_status_checks": None}, {"required_status_checks": {"contexts": []}},
                           {"required_status_checks": {"contexts": ["owner-approved"]}}):
            with self.subTest(protection):
                self.pr["checks"] = [check_run("title lint"), owner_status("SUCCESS")]
                self.world.update(protection=protection, notes=[])
                self.assertEqual(self.verbs(), ["tell 1005-unchecked"])
                self.assertIn("main requires no checks", self.world["notes"][0]["body"])

    def test_checks_that_a_ruleset_requires_count(self):
        self.world["protection"] = None
        self.world["rules"].append({"type": "required_status_checks",
                                    "parameters": {"required_status_checks": [{"context": "test"}]}})
        self.assertEqual(self.verbs(), ["merge 5"])

    def test_a_required_owner_approved_that_is_green_is_met(self):
        self.world["protection"]["required_status_checks"]["contexts"].append("owner-approved")
        self.pr["checks"].append(owner_status("SUCCESS"))
        self.assertEqual(self.verbs(), ["merge 5"])

    def test_a_required_status_nobody_has_posted_yet_waits(self):
        self.world["protection"]["required_status_checks"]["contexts"].append("owner-approved")
        self.pr["live"]["mergeStateStatus"] = "BLOCKED"
        self.assertEqual(self.verbs(), [])
        self.assertIn("nothing has reported the required check owner-approved yet", self.out)
        self.approve(3 * HOUR)
        self.assertEqual(self.verbs(), ["tell 1005-missing"])

    def test_a_required_check_that_has_not_run_waits(self):
        self.pr["live"]["mergeStateStatus"] = "BLOCKED"
        self.world["protection"]["required_status_checks"]["contexts"].append("build")
        self.assertEqual(self.verbs(), [])
        self.assertIn("nothing has reported the required check build yet", self.out)

    def test_a_block_that_nothing_explains_asks(self):
        self.pr["live"]["mergeStateStatus"] = "BLOCKED"
        self.assertEqual(self.verbs(), ["tell 1005-rule"])

    def test_owner_approved_wants_the_new_head_after_an_update(self):
        self.commit("main", 50 * MINUTE, b="more\n")
        self.update(40 * MINUTE)
        self.pr["live"]["mergeStateStatus"] = "BLOCKED"
        self.pr["checks"].append(owner_status("PENDING"))
        self.assertEqual(self.verbs(), ["tell 1005-again"])
        self.assertEqual(self.verbs(), [])
        self.pr["live"]["mergeStateStatus"] = "CLEAN"
        self.pr["checks"][1] = owner_status("SUCCESS")
        self.assertEqual(self.verbs(), ["merge 5", "complete app#200"])

    def test_owner_approved_gets_time_to_turn_green(self):
        self.pr["live"]["mergeStateStatus"] = "BLOCKED"
        self.pr["checks"].append(owner_status("PENDING"))
        self.assertEqual(self.verbs(), [], "the approval names this head")
        self.commit("main", 9 * MINUTE, b="more\n")
        self.update(5 * MINUTE)
        self.assertEqual(self.verbs(), [], "the head is minutes old")


class Lane(Case):
    def setUp(self):
        super().setUp()
        self.add(6, approved=HOUR // 2)

    def test_one_at_a_time(self):
        self.commit("main", 60, b="more\n")
        self.assertEqual(self.verbs(), ["update 5"])
        self.assertEqual(self.verbs(), [], "#6 waits while #5's checks run")
        self.assertIn("pull/5 goes first", self.out)
        self.green()
        self.assertEqual(self.verbs(), ["merge 5", "update 6"])
        self.green(self.world["prs"][1])
        self.assertEqual(self.verbs(), ["merge 6"])

    def test_a_current_one_goes_before_an_update(self):
        self.commit("main", 40 * MINUTE, b="more\n")
        self.update(20 * MINUTE, "mill/app-11")
        self.assertEqual(self.verbs(), ["merge 6", "update 5"])

    def test_one_that_needs_josh_holds_nobody_up(self):
        self.pr["checks"] = [check_run(conclusion="FAILURE", attempt=2)]
        self.assertEqual(self.verbs(), ["merge 6", "tell 1005-checks"])

    def test_one_that_waits_for_hours_holds_nobody_up(self):
        self.pr["checks"] = [check_run(conclusion=None)]
        self.assertEqual(self.verbs(), [])
        self.review["submittedAt"] = iso(NOW - 3 * HOUR)
        self.world["prs"][0]["live"]["reviews"]["nodes"] = [self.review]
        # That merge puts #5 behind, and an update gives it fresh checks.
        self.assertEqual(self.verbs(), ["merge 6", "update 5", "tell 1005-behind"])

    def test_a_step_that_fails_holds_nobody_up(self):
        self.world["breaks"] = {"merge": "fail"}
        self.assertEqual(self.verbs(), ["merge 5", "merge 6", "update 5"])
        self.assertEqual(self.rc, 1)

    def test_an_unreadable_one_doesn_t_stop_the_rest(self):
        self.pr["down"] = True
        self.assertEqual(self.verbs(), ["merge 6"])
        self.assertEqual(self.rc, 1)


class Telling(Case):
    def test_late_once_with_the_reason(self):
        self.approve(3 * HOUR)
        self.pr["checks"] = [check_run("slow", None)]
        self.assertEqual(self.verbs(), ["tell 1005-running"])
        self.assertIn("checks aren't done: slow", self.world["notes"][0]["body"])
        self.assertEqual(self.verbs(), [])

    def test_the_open_task_says_what_is_true_now(self):
        self.pr["checks"] = [check_run(conclusion="FAILURE", attempt=2)]
        self.assertEqual(self.verbs(), ["tell 1005-checks"])
        self.green()
        self.comment()
        self.assertEqual(self.verbs(), ["retell app#200"], "however old the approval is")
        self.assertIn("you commented on it", self.world["notes"][0]["body"])
        self.assertNotIn("these checks failed", self.world["notes"][0]["body"])
        self.assertEqual(self.open_tasks(), ["app#5 is approved and hasn't landed yet"])
        self.assertEqual(self.verbs(), [])

    def test_a_conflict_that_went_away_and_a_check_that_never_ends(self):
        self.pr["live"]["mergeable"] = "CONFLICTING"
        self.assertEqual(self.verbs(), ["tell 1005-conflict"])
        self.pr["live"]["mergeable"] = "MERGEABLE"
        self.pr["checks"] = [check_run("slow", None)]
        self.assertEqual(self.verbs(), ["retell app#200"])
        self.assertIn("checks aren't done: slow", self.world["notes"][0]["body"])

    def test_other_checks_failing_is_another_reason(self):
        self.pr["checks"] = [check_run("lint", "FAILURE", attempt=2)]
        self.assertEqual(self.verbs(), ["tell 1005-checks"])
        self.world["notes"][0]["status"] = "done"
        self.pr["checks"] = [check_run("test", "FAILURE", attempt=2)]
        self.assertEqual(self.verbs(), ["tell 1005-checks"])
        self.assertIn("didn't help: test", self.world["notes"][1]["body"])

    def test_a_new_reason_after_josh_closed_the_task(self):
        self.approve(3 * HOUR)
        self.pr["checks"] = [check_run(conclusion="FAILURE", attempt=2)]
        self.assertEqual(self.verbs(), ["tell 1005-checks"])
        self.world["notes"][0]["status"] = "done"
        self.assertEqual(self.verbs(), [], "the same reason isn't news")
        self.green()
        self.pr["live"]["isDraft"] = True
        self.assertEqual(self.verbs(), ["tell 1005-draft"])
        self.assertEqual(self.verbs(), [])

    def test_a_reason_that_flips_back_and_forth_is_one_task(self):
        self.approve(3 * HOUR)
        for draft in (True, False) * 3:
            self.pr["live"].update(isDraft=draft, mergeable="CONFLICTING")
            self.verbs()
            self.assertEqual(len(self.world["notes"]), 1)
            self.assertIn("it's a draft" if draft else "it conflicts with main", self.world["notes"][0]["body"])
        self.world["notes"][0]["status"] = "done"
        for draft in (True, False) * 2:
            self.pr["live"]["isDraft"] = draft
            self.assertEqual(self.verbs(), [], "Josh closed the task that gave both")

    def test_checks_or_rules_that_can_t_be_read_are_told_when_late(self):
        self.pr["many"] = True
        self.assertEqual(self.verbs(), [])
        self.approve(3 * HOUR)
        self.assertEqual(self.verbs(), ["tell 1005-unreadable"])
        self.assertIn("more checks than one page", self.world["notes"][0]["body"])
        self.assertEqual(self.rc, 1)
        self.assertEqual(self.verbs(), [])

    def test_a_pull_request_that_can_t_be_read(self):
        self.pr["checks"] = [check_run("slow", None)]
        self.assertEqual(self.verbs(), [])
        self.pr["down"] = True
        self.assertEqual(self.verbs(), [], "it may be a blip")
        self.unread_since(HOUR)
        self.assertEqual(self.verbs(), [])
        self.unread_since(3 * HOUR)
        self.assertEqual(self.verbs(), ["tell 1005-unreadable"])
        self.assertIn("HTTP 502", self.world["notes"][0]["body"])
        self.assertEqual(self.verbs(), [])
        self.pr["down"] = False
        self.assertEqual(self.verbs(), ["retell app#200"])
        self.pr["down"] = True
        self.assertEqual(self.verbs(), [], "it was read in between, so the clock starts again")

    def test_one_that_was_never_readable(self):
        self.pr["down"] = True
        self.assertEqual(self.verbs(), [])
        self.unread_since(3 * HOUR)
        self.assertEqual(self.verbs(), ["tell 0-unreadable"])
        self.assertIn("If you approved", self.world["notes"][0]["body"])
        self.pr["down"] = False
        self.assertEqual(self.verbs(), ["merge 5", "complete app#200"])

    def test_nothing_about_an_unreadable_one_that_had_merged(self):
        self.verbs()
        self.assertEqual(self.pr["live"]["state"], "MERGED")
        self.verbs()
        self.pr["down"] = True
        self.verbs()
        self.unread_since(3 * HOUR)
        self.assertEqual(self.verbs(), [])
        self.assertEqual(self.world["notes"], [])

    def test_a_pull_request_the_gate_doesn_t_lead_to(self):
        self.pr["live"]["baseRefName"] = "release"
        self.assertEqual(self.verbs(), [])
        self.approve(3 * HOUR)
        self.assertEqual(self.verbs(), ["tell 1005-stray"])
        self.assertIn("goes to release, not main", self.world["notes"][0]["body"])
        self.assertEqual(self.verbs(), [])
        self.pr["live"]["baseRefName"] = "main"
        self.assertEqual(self.verbs(), ["merge 5", "complete app#200"])

    def test_a_newer_pull_request_from_the_same_branch(self):
        self.approve(3 * HOUR)
        newer = json.loads(json.dumps(self.pr))
        newer["number"] = 6
        newer["live"].update(url=f"https://github.com/{REPO}/pull/6")
        newer["live"]["reviews"]["nodes"][0]["databaseId"] = 1006
        self.world["prs"].append(newer)
        self.pr["live"]["state"], self.pr["head"] = "CLOSED", self.git("rev-parse", "mill/app-1")
        self.assertEqual(self.verbs(), ["tell 1006-stray"])
        self.assertIn("the newest pull request from mill/app-1 is #6", self.world["notes"][0]["body"])
        self.assertEqual(self.verbs(), [])

    def test_nothing_about_a_stray_one_nobody_approved_or_that_josh_closed(self):
        self.approve(3 * HOUR)
        self.pr["live"]["baseRefName"] = "release"
        reviews, self.pr["live"]["reviews"]["nodes"] = self.pr["live"]["reviews"]["nodes"], []
        self.assertEqual(self.verbs(), [])
        self.pr["live"]["reviews"]["nodes"] = reviews
        self.pr["live"]["state"], self.pr["head"] = "CLOSED", self.git("rev-parse", "mill/app-1")
        self.assertEqual(self.verbs(), [])

    def test_work_that_was_closed(self):
        self.approve(3 * HOUR)
        by_mill = {"body": "Did it.", "artifacts": [{"name": "usage", "metadata": {"run_id": "R1"}}]}
        by_hand = {"body": "Not needed.", "artifacts": [{"name": "taskwarrior", "metadata": {"uuid": "x"}}]}
        for status, result, said in (("done", by_mill, ["tell 1005-stray"]), ("done", by_hand, []),
                                     ("done", None, []), ("dropped", by_mill, [])):
            with self.subTest((status, result)):
                self.world["notes"] = []
                self.world["nodes"][0].update(status=status, result=result)
                self.assertEqual(self.verbs(), said)

    def test_a_task_goes_once_josh_finishes_the_work_or_the_gate(self):
        for change in (lambda: self.world["nodes"][0].update(status="done"),
                       lambda: self.world["gates"][0].update(status="done")):
            self.world["nodes"][0]["status"] = self.world["gates"][0]["status"] = "open"
            self.world["notes"] = []
            self.pr["live"]["mergeable"] = "CONFLICTING"
            self.assertEqual(self.verbs(), ["tell 1005-conflict"])
            change()
            self.assertEqual(self.verbs(), ["complete app#200"])
            self.assertIn("yours to merge or close now", self.out)

    def test_a_task_stays_when_its_gate_could_not_be_read(self):
        self.add(6)
        self.pr["live"]["mergeable"] = "CONFLICTING"
        self.assertEqual(self.verbs(), ["merge 6", "tell 1005-conflict"])
        self.world["gates"].pop(0)
        self.add(7, work=31)["down"] = True
        self.assertEqual(self.verbs(), [])

    def test_a_step_that_keeps_failing_is_told_when_late(self):
        self.approve(3 * HOUR)
        self.world["breaks"] = {"merge": "fail"}
        self.assertEqual(self.verbs(), ["merge 5", "tell 1005-failed"])
        self.assertIn("The next step, merge, failed", self.world["notes"][0]["body"])
        self.assertEqual(self.rc, 1)

    def test_a_merge_whose_answer_was_lost_is_no_trouble(self):
        self.approve(3 * HOUR)
        self.world["breaks"] = {"merge": "lost"}
        self.assertEqual(self.verbs(), ["merge 5"])
        self.assertEqual(self.verbs(), [])

    def test_a_task_closes_itself_once_it_is_moot(self):
        self.pr["live"]["mergeable"] = "CONFLICTING"
        self.verbs()
        self.pr["live"]["reviews"]["nodes"].append({"databaseId": 8, "state": "APPROVED", "submittedAt": iso(NOW),
                                                    "commit": self.review["commit"]})
        self.assertEqual(self.verbs(), ["tell 8-conflict", "complete app#200"])
        self.assertIn("you reviewed https://github.com/technicalpickles/app/pull/5 again", self.out)

    def test_an_unreadable_task_doesn_t_stop_the_clean_up(self):
        self.pr["live"]["mergeable"] = "CONFLICTING"
        self.verbs()
        note = self.world["notes"][0]
        self.world["notes"].insert(0, {**note, "reference": "app#199", "request": "x",
                                       "body": note["body"].replace("/pull/5", "/pull/404")})
        self.pr["live"]["state"], self.pr["head"] = "CLOSED", self.git("rev-parse", "mill/app-1")
        self.assertEqual(self.verbs(), ["complete app#200"])
        self.assertEqual(self.rc, 1)

    def test_an_approval_that_github_dismissed_over_the_update(self):
        self.pr["live"]["mergeable"] = "CONFLICTING"
        self.verbs()
        self.pr["live"]["mergeable"] = "MERGEABLE"
        self.commit("main", 50 * MINUTE, b="more\n")
        self.update(40 * MINUTE)
        self.pr["live"]["reviews"]["nodes"][0]["state"] = "DISMISSED"
        dismissal = {"review": {"databaseId": 1005}, "pullRequestCommit": {"commit": {"oid": "x"}}}
        self.pr["live"]["dismissals"]["nodes"] = [dismissal]
        self.assertEqual(self.verbs(), ["retell app#200"])
        self.assertIn("GitHub dismissed your approval", self.world["notes"][0]["body"])
        self.assertEqual(self.verbs(), [])
        dismissal["pullRequestCommit"] = None
        self.pr["live"]["dismissals"]["nodes"] = [dismissal]
        self.assertEqual(self.verbs(), ["complete app#200"], "Josh dismissed it")
        self.assertIn("was dismissed", self.out)
        self.assertNotIn("again", self.out)

    def test_skift_away_is_an_error_and_nothing_is_merged(self):
        self.world["skift_down"] = True
        self.assertEqual(self.verbs(), [])
        self.assertEqual(self.rc, 1)


class StoppedPartWay(Case):
    """Each write lands and the script never hears of it, as when it's killed right after."""

    def test_each_write(self):
        self.commit("main", HOUR // 2, b="more\n")
        self.world["breaks"] = {"update": "lost", "rerun": "lost", "merge": "lost", "create": "lost",
                                "retell": "lost"}
        self.assertEqual(self.verbs(), ["update 5"])
        self.assertEqual(self.verbs(), [])
        self.pr["checks"] = [check_run(conclusion="FAILURE")]
        self.assertEqual(self.verbs(), ["rerun 905"])
        self.assertEqual(self.verbs(), [])
        self.pr["checks"][0].update(status="COMPLETED", conclusion="FAILURE")
        self.assertEqual(self.verbs(), ["tell 1005-checks"])
        self.assertEqual(self.verbs(), [])
        self.pr["live"]["isDraft"] = True
        self.assertEqual(self.verbs(), ["retell app#200"])
        self.assertEqual(self.verbs(), [])
        self.pr["live"]["isDraft"] = False
        self.green()
        self.assertEqual(self.verbs(), ["merge 5", "complete app#200"])
        self.assertEqual(self.verbs(), [])
        self.assertEqual(len(self.world["notes"]), 1)


if __name__ == "__main__":
    unittest.main()
