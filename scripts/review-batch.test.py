#!/usr/bin/env python3
"""scripts/review-batch against a stub gh and skift. Each case sets up pull requests and gates, runs
the script, and reads what it printed and what it asked gh and skift to do."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "review-batch"
OWNER = "technicalpickles"
REPO = f"{OWNER}/widget"
LABEL = "ready-for-josh"

# gh answers from $CASE/state.json and logs every call. A comment it is given is kept, so a second
# run reads what the first one wrote.
GH = """
import json, os, sys
case = os.environ["CASE"]
args = sys.argv[1:]
state = json.load(open(case + "/state.json"))
open(case + "/calls", "a").write("gh " + " ".join(args[:3]) + "\\n")
def value(flag):
    return args[args.index(flag) + 1]
if args[:2] == ["search", "prs"]:
    assert value("--label") == "ready-for-josh" and value("--owner") == "technicalpickles"
    print(json.dumps([{"repository": {"nameWithOwner": p["repo"]}, "number": p["number"]}
                      for p in state["prs"] if p["labelled"] and p["state"] == "OPEN"]))
elif args[:2] == ["pr", "view"]:
    found = [p for p in state["prs"] if p["number"] == int(args[2]) and p["repo"] == value("-R")]
    if not found or found[0].get("unreadable"):
        sys.exit("HTTP 502")
    print(json.dumps(found[0]))
elif args[:2] == ["pr", "list"]:
    print(json.dumps([p for p in state["prs"] if p["repo"] == value("-R") and p["state"] == "OPEN"]))
elif args[:2] == ["repo", "view"]:
    print(json.dumps({"defaultBranchRef": {"name": "main"}}))
elif args[:2] == ["pr", "comment"]:
    pr = [p for p in state["prs"] if p["number"] == int(args[2])][0]
    pr["comments"].append({"author": {"login": "technicalpickles"}, "body": value("--body")})
    json.dump(state, open(case + "/state.json", "w"))
elif args[:2] == ["label", "create"]:
    pass
elif args[:3] == ["api", "-X", "POST"]:
    number = int(args[3].split("/")[-2])
    [p for p in state["prs"] if p["number"] == number][0]["labelled"] = True
    json.dump(state, open(case + "/state.json", "w"))
else:
    sys.exit("unexpected: " + " ".join(args))
"""

SKIFT = """
import json, os, sys
case = os.environ["CASE"]
open(case + "/calls", "a").write("skift " + " ".join(sys.argv[1:3]) + "\\n")
state = json.load(open(case + "/state.json"))
if sys.argv[1:3] != ["node", "list"] or state["skift_down"]:
    sys.exit("skift: unavailable")
print(json.dumps({"nodes": state["gates"]} if state["gates"] else {}))
"""


def head(number):
    return f"{number:040x}"


def check(name="test", result="SUCCESS"):
    return {"name": name, "status": "COMPLETED" if result else "IN_PROGRESS", "conclusion": result or ""}


def marker(sha, by="an agent", look="the retry loop", author=OWNER):
    body = (f"<!-- review-batch head={sha} -->\nReady for review at `{sha[:7]}`.\n\n"
            f"Verified by: {by}\nLook at: {look}")
    return {"author": {"login": author}, "body": body}


def pr(number, lines=10, **over):
    """A labelled pull request, verified at its head, green and mergeable."""
    return {"repo": REPO, "number": number, "url": f"https://github.com/{REPO}/pull/{number}",
            "title": f"change {number}", "body": "## Why\n\nBroke.\n\n## What changed\n\n- Fixes it. Then more.",
            "state": "OPEN", "isDraft": False, "labelled": True, "headRefOid": head(number),
            "headRefName": f"branch-{number}", "baseRefName": "main", "isCrossRepository": False,
            "mergeable": "MERGEABLE", "additions": lines, "deletions": 0, "changedFiles": 1,
            "files": [{"path": "src/a.py", "additions": lines, "deletions": 0}], "reviews": [],
            "commits": [{"oid": head(number), "committedDate": "2026-01-01T00:00:00Z"}],
            "comments": [marker(head(number))], "statusCheckRollup": [check()], **over}


def review(state, sha, login=OWNER):
    return {"author": {"login": login}, "state": state, "commit": {"oid": sha}}


def gate(number, pull, step="mill-step-merge-decision", body=None):
    return {"reference": f"widget#{number}", "title": f"Merge {pull}", "labels": ["mill-gate", step],
            "created_at": "2026-01-01T00:01:00.5Z",
            "body": body or f"Pull request: https://github.com/{REPO}/pull/{pull}\n\nA model wrote this "
                            "change and nobody has reviewed it."}


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name)
        (self.case / "bin").mkdir()
        for name, source in (("gh", GH), ("skift", SKIFT)):
            stub = self.case / "bin" / name
            stub.write_text(f"#!{sys.executable}\n{source}")
            stub.chmod(0o755)

    def have(self, *prs, gates=(), skift_down=False):
        (self.case / "state.json").write_text(
            json.dumps({"prs": list(prs), "gates": list(gates), "skift_down": skift_down}))

    def run_script(self, *args, rc=0):
        (self.case / "calls").write_text("")
        env = {**os.environ, "CASE": str(self.case), "PATH": f"{self.case / 'bin'}:{os.environ['PATH']}"}
        p = subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True)
        self.assertEqual(p.returncode, rc, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def listed(self, out):
        """The pull request numbers in the batch, in order."""
        batch = out.split("\nNot ready:")[0]
        return [int(line.rsplit("/", 1)[1]) for line in batch.splitlines() if line.startswith("   https://")]

    def writes(self):
        calls = (self.case / "calls").read_text().splitlines()
        return [c for c in calls if c.startswith(("gh label", "gh pr comment", "gh api"))]


class List(Case):
    def test_small_first_capped_and_read_only(self):
        self.have(pr(1, 50), pr(2, 5), pr(3, 20))
        out = self.run_script("--limit", "2")
        self.assertEqual(self.listed(out), [2, 3])
        self.assertIn("Review next (2 of 3 ready):", out)
        self.assertIn("1 more after these.", out)
        self.assertIn("+5/-0, 1 file\n", out)
        self.assertIn("Changes: Fixes it.\n", out)
        self.assertIn("Look at: the retry loop\n   Verified by: an agent", out)
        self.assertEqual(self.writes(), [])

    def test_a_mill_gate_says_what_the_merge_leaves(self):
        asked = f"Pull request: https://github.com/{REPO}/pull/1\n\nThen merge.\n\n"
        record = ("Judged commit: " + "a1" * 20 + "\nLast comment: none\n\n## Not done\nNothing.\n\n## After merging\n{}\n\n"
                  "## Side notes\n- A bug next door.\n\n## Done\n- The fix: `a.py:3`\n")
        for after, want in (("- Run `scripts/install` on the Mac.", "after merging: Run `scripts/install` on the Mac.\n"),
                            ("Nothing.", "nothing\n")):
            self.have(pr(1, labelled=False, comments=[]), gates=[gate(9, 1, body=asked + record.format(after))])
            self.assertIn("   Left once merged: " + want, self.run_script())
        self.have(pr(1, labelled=False, comments=[]), gates=[gate(9, 1)])
        self.assertNotIn("Left once merged", self.run_script())

    def test_mill_gates_need_no_label(self):
        self.have(pr(1, labelled=False, comments=[]), pr(2, labelled=False), gates=[gate(9, 1)])
        out = self.run_script()
        self.assertEqual(self.listed(out), [1])
        self.assertIn("nobody reviewed it; mill's own checks passed (gate widget#9)", out)
        self.assertIn("Look at: src/a.py", out)

    def test_mills_own_review_is_credited(self):
        body = (f"Pull request: https://github.com/{REPO}/pull/1\n\nA model wrote this change and a second "
                "model session\napproved it. No person has reviewed it.")
        self.have(pr(1, labelled=False, comments=[]), gates=[gate(9, 1, body=body)])
        self.assertIn("Verified by: a second model session approved it; mill's own checks", self.run_script())

    def test_a_push_after_mills_gate_needs_a_new_verification(self):
        late = {"labelled": False, "commits": [{"oid": head(1), "committedDate": "2026-01-01T00:02:00Z"}]}
        self.have(pr(1, comments=[], **late), gates=[gate(9, 1)])
        out = self.run_script()
        self.assertEqual(self.listed(out), [])
        self.assertIn("pull/1: pushed since mill opened its gate widget#9", out)
        self.have(pr(1, **late), gates=[gate(9, 1)])
        self.assertEqual(self.listed(self.run_script()), [1])

    def test_no_ci_is_said(self):
        self.have(pr(1, statusCheckRollup=[]))
        self.assertIn("Verified by: an agent; no CI ran on it", self.run_script())

    def test_a_parent_comes_before_its_smaller_child(self):
        self.have(pr(1, 1, baseRefName="branch-2"), pr(2, 90), pr(3, 30))
        out = self.run_script()
        self.assertEqual(self.listed(out), [3, 2, 1])
        self.assertIn("stacked on #2", out)

    def test_a_child_waits_for_a_parent_that_is_not_ready(self):
        self.have(pr(1, baseRefName="branch-2"), pr(2, labelled=False), pr(3, baseRefName="branch-1"))
        out = self.run_script()
        self.assertEqual(self.listed(out), [])
        self.assertIn("pull/1: it is stacked on #2, which isn't ready", out)
        self.assertIn("pull/3: it is stacked on #1, which isn't ready", out)

    def test_a_base_left_behind_is_not_ready(self):
        self.have(pr(1, baseRefName="gone"))
        self.assertIn("its base is gone, which is neither main nor an open pull request", self.run_script())

    def test_what_josh_approved_is_left_out(self):
        self.have(pr(1, reviews=[review("APPROVED", head(1))]),
                  pr(2, statusCheckRollup=[{"context": "owner-approved", "state": "SUCCESS"}]),
                  pr(3, reviews=[review("APPROVED", head(99))]),
                  pr(4, reviews=[review("APPROVED", head(4), "stranger")],
                     statusCheckRollup=[check(), {"context": "owner-approved", "state": "PENDING"}]),
                  pr(5, baseRefName="branch-1"))
        out = self.run_script()
        self.assertEqual(self.listed(out), [3, 4, 5])
        self.assertIn("Left out: 2 you already approved.", out)

    def test_stale_labels_are_listed_apart_with_the_reason(self):
        cases = [
            ({"comments": [marker(head(99))]}, "pushed since it was verified"),
            ({"comments": []}, "labelled, with no record of which head was verified"),
            ({"comments": [marker(head(1), author="stranger")]}, "labelled, with no record of which head was verified"),
            ({"statusCheckRollup": [check("lint", "FAILURE"), check()]}, "CI is red: lint"),
            ({"statusCheckRollup": [{"context": "ci/push", "state": "ERROR"}]}, "CI is red: ci/push"),
            ({"statusCheckRollup": [check("slow", None)]}, "CI is still running: slow"),
            ({"mergeable": "CONFLICTING"}, "it has a merge conflict"),
            ({"mergeable": "UNKNOWN"}, "GitHub hasn't said whether it merges"),
            ({"isDraft": True}, "it is a draft"),
            ({"reviews": [review("CHANGES_REQUESTED", head(1))]}, "you asked for changes"),
        ]
        for over, reason in cases:
            with self.subTest(reason=reason):
                self.have(pr(1, **over))
                out = self.run_script()
                self.assertEqual(self.listed(out), [])
                self.assertIn(f"pull/1: {reason}", out)

    def test_a_rerun_replaces_the_failed_run(self):
        runs = [{**check("test", "CANCELLED"), "startedAt": "2026-01-01T00:00:00Z"},
                {**check("test"), "startedAt": "2026-01-01T00:05:00Z"}]
        self.have(pr(1, statusCheckRollup=runs[::-1]))
        self.assertEqual(self.listed(self.run_script()), [1])

    def test_other_gates_are_listed_apart(self):
        self.have(pr(1, state="MERGED", labelled=False),
                  gates=[gate(8, 1), gate(9, 2, step="mill-step-test", body="The provider was down.")])
        out = self.run_script()
        self.assertEqual(self.listed(out), [])
        self.assertIn("widget#8: technicalpickles/widget#1 is merged, and its gate is still open", out)
        self.assertIn("widget#9: Merge 2", out)

    def test_skift_down_lists_the_labelled_ones_and_says_so(self):
        self.have(pr(1), skift_down=True)
        out = self.run_script(rc=3)
        self.assertEqual(self.listed(out), [1])
        self.assertIn("mill's gates in skift, so mill's pull requests are missing here", out)

    def test_a_pull_request_that_cannot_be_read_is_named(self):
        self.have(pr(1), pr(2, unreadable=True))
        out = self.run_script(rc=3)
        self.assertEqual(self.listed(out), [1])
        self.assertIn(f"{REPO}#2: HTTP 502", out)


class Ready(Case):
    def mark(self, *extra, sha=None, rc=0):
        return self.run_script("ready", "widget#1", "--head", sha or head(1)[:12], "--by", "a reviewer",
                               "--look", "the\nparser", *extra, rc=rc)

    def test_what_it_writes_is_what_list_reads(self):
        self.have(pr(1, labelled=False, comments=[]))
        self.mark()
        self.assertEqual(self.writes(), ["gh label create ready-for-josh", "gh pr comment 1", "gh api -X POST"])
        out = self.run_script()
        self.assertEqual(self.listed(out), [1])
        self.assertIn("Look at: the parser\n   Verified by: a reviewer", out)

    def test_marking_twice_comments_once(self):
        self.have(pr(1, labelled=False, comments=[]))
        self.mark()
        self.mark()
        self.assertNotIn("gh pr comment 1", self.writes())

    def test_dry_run_writes_nothing(self):
        self.have(pr(1, labelled=False, comments=[]))
        self.assertIn("would create the ready-for-josh label", self.mark("--dry-run"))
        self.assertEqual(self.writes(), [])

    def test_refuses_a_head_that_is_not_ready(self):
        cases = [
            ({}, head(2), "verify that one"),
            ({}, "0", "verify that one"),
            ({"state": "MERGED"}, None, "it is merged"),
            ({"isDraft": True}, None, "it is a draft"),
            ({"mergeable": "CONFLICTING"}, None, "it has a merge conflict"),
            ({"statusCheckRollup": [check("lint", "FAILURE")]}, None, "CI is red: lint"),
            ({"statusCheckRollup": [check("slow", None)]}, None, "CI is still running: slow"),
        ]
        for over, sha, reason in cases:
            with self.subTest(reason=reason, sha=sha):
                self.have(pr(1, **over))
                self.assertIn(reason, self.mark(sha=sha, rc=1))
                self.assertEqual(self.writes(), [])

    def test_only_joshs_repositories(self):
        self.have(pr(1))
        self.run_script("ready", "someone/widget#1", "--head", head(1), "--by", "x", "--look", "y", rc=2)
        self.assertEqual((self.case / "calls").read_text(), "")


if __name__ == "__main__":
    unittest.main()
