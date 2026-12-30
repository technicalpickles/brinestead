#!/usr/bin/env python3
"""scripts/mill-validate against a stub skift that keeps a small graph, a stub claude-headless that answers with the
case's verdict, a stub orb, and real git on a local origin. No case reaches the real ones."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "mill-validate"
JOSH, MILL = "01M9CCM4VC31MC1JM5WPFT3BZJ", "01MMMMMMMMMMMMMMMMMMMMMMMM"
CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def ulid(when, n):
    ms, out = int(when * 1000), ""
    for _ in range(10):
        ms, out = ms // 32, CROCKFORD[ms % 32] + out
    return out + f"{n:016d}"


STUB = '''#!%s
import fcntl, json, os, sys, time
from pathlib import Path
sys.path.insert(0, os.environ["CASE"])
case, name, args = Path(os.environ["CASE"]), Path(sys.argv[0]).name, sys.argv[1:]
lock = open(case / "stub.lock", "w")
def world():
    return json.loads((case / "world.json").read_text())
def log(what):
    with open(case / "log", "a") as f:
        f.write(json.dumps([name, *what]) + "\\n")
def flag(f):
    return args[args.index(f) + 1] if f in args else None
''' % sys.executable

SKIFT = STUB + '''
fcntl.flock(lock, fcntl.LOCK_EX)
w = world()
def die(why):
    sys.exit("skift stub: " + why)
def node(ref):
    return next((n for n in w["nodes"] if n["reference"] == ref), None) or die("no " + ref)
def view(n):
    waits = [x for e in w["edges"] if e["to"] == n["id"] for x in w["nodes"] if x["id"] == e["from"] and x["status"] == "open"]
    out = {k: v for k, v in n.items() if k not in ("comments", "result", "artifacts")}
    if n["status"] == "open":
        out["blocked" if waits else "ready"] = True
    return out
def show(n):
    out = {"node": view(n), "edges": [e for e in w["edges"] if n["id"] in (e["from"], e["to"])],
           "artifacts": n.get("artifacts"), "comments": n.get("comments")}
    return out | ({"result": {"body": n["result"]}} if n.get("result") else {})
def write(request, content, change):
    log(args)
    seen = w["requests"].get(request)
    if seen is not None and seen != content:
        die("already_exists: this request id had different content")
    if "\\\\u0000" in json.dumps(content):
        die("internal: invalid byte sequence")
    how = w.get("breaks", {}).pop(args[0], None)
    if how == "rival":  # another run records its own verdict between this one's last look and its write
        change()
        w["requests"]["mill-validate-" + node("app#2")["id"] + "-0"] = ["another verdict"]
        seen, how = w["requests"].get(request), None
        if seen is not None:
            (case / "world.json").write_text(json.dumps(w))
            die("already_exists: this request id had different content")
    if seen is None and how not in ("fail", "outage"):
        change()
        w["requests"][request] = content
    (case / "world.json").write_text(json.dumps(w))
    if how:
        if how == "outage":
            (case / "world.json").write_text(json.dumps({**w, "down": True}))
        die("unavailable")
def new_id():
    w["n"] += 1
    return %s
def comment(ref, body):
    node(ref).setdefault("comments", []).append({"id": new_id(), "author": "%s", "body": body})
def complete(ref, body):
    n = node(ref)
    if n["status"] != "open":
        die(ref + " is " + n["status"])
    n.update(status="done", result=body)
def patch(p):
    names = {}
    for op in p["ops"]:
        (kind, o), = op.items()
        if kind == "create_node":
            ref = p["project"] + "#" + str(100 + w["n"])
            names[o["alias"]] = ref
            w["nodes"].append({"id": new_id(), "reference": ref, "status": "open", "title": o["title"], "body": o["body"],
                               "labels": o["labels"], "assignee_kind": {"ASSIGNEE_KIND_USER": "user"}[o["assignee_kind"]]})
        elif kind == "add_edge":
            ends = [node(names.get(o[k], o[k]))["id"] for k in ("from", "to")]
            w["edges"].append({"from": ends[0], "to": ends[1], "kind": "blocks"})
        elif kind == "add_comment":
            comment(o["node"], o["body"])
        elif kind == "complete_node":
            complete(o["node"], o["result"]["body"])
        else:
            die("unexpected " + kind)
if w.get("down"):
    die("unavailable")
out = {}
if args[:2] == ["node", "show"]:
    out = show(node(args[2]))
elif args[:2] == ["node", "list"]:
    got = [view(n) for n in w["nodes"] if n["reference"].startswith((flag("-p") or "") + ("#" if flag("-p") else ""))
           and (not flag("--status") or n["status"] == flag("--status"))
           and (not flag("--label") or flag("--label") in n.get("labels", []))]
    out = {"nodes": got} if got else {}
elif args[:2] == ["project", "show"]:
    out = {"project": {"vcs_url": w["vcs_url"]}}
elif args[0] == "inputs":
    target = node(args[1])["id"]
    out = {"inputs": [{"node": n, "result": {"body": n["result"]}} for e in w["edges"] if e["to"] == target
                      for n in w["nodes"] if n["id"] == e["from"] and n["status"] == "done"]}
elif args[0] == "comment":
    write(flag("--request-id"), args[1:3], lambda: comment(args[1], args[2]))
elif args[:2] == ["patch", "apply"]:
    p = json.loads(Path(args[2]).read_text())
    write(p["request_id"], p["ops"], lambda: patch(p))
else:
    die("unexpected " + " ".join(args))
print(json.dumps(out))
''' % ('"%s%016d" % (w["now_id"], w["n"])', JOSH)

HEADLESS = STUB + '''
import shutil, subprocess
mode = (case / "session").read_text()
repo = Path("repo")
def git(*a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True).stdout
log([{"args": args, "cwd": os.getcwd(), "messages": git("log", "--format=%B"), "head": git("rev-parse", "HEAD").strip(),
      "env": {k: v for k, v in os.environ.items() if k.startswith("CLAUDE")},
      "settings": json.loads(Path(args[args.index("--settings") + 1]).read_text())}])
if (case / "meanwhile").exists():
    fcntl.flock(lock, fcntl.LOCK_EX)
    w = world()
    exec((case / "meanwhile").read_text())
    (case / "world.json").write_text(json.dumps(w))
    fcntl.flock(lock, fcntl.LOCK_UN)
if mode == "crash":
    os.kill(os.getppid(), 9)
    sys.exit(1)
if mode == "slow":
    time.sleep(4)
if mode == "timeout":
    sys.exit(142)
print("Warning: this sign-in ends soon.")
if mode == "limit":
    print(json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": "usage limit reached",
                      "structured_output": json.loads((case / "verdict.json").read_text())}))
else:
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "num_turns": 3, "total_cost_usd": 0.5,
                      "structured_output": json.loads((case / "verdict.json").read_text())}))
'''

ORB = STUB + '''
log(args)
vm = json.loads((case / "vm.json").read_text())
if args[0] == "status":
    sys.exit(0 if vm["orbstack"] else 1)
if args[0] == "list":
    print("mill-runner  " + vm["state"] + "  ubuntu")
elif args[:7] == ["-m", "mill-runner", "-u", "mill", "bash", "-s", "--"]:
    script, verb, work = sys.stdin.read(), args[7], args[8]
    log([verb, work, args[9], 'mill "$1" "$2" --project "$3"' in script])
    if verb == "restart":
        if vm["restart_works"]:
            vm["run"] = "abandoned"
            (case / "vm.json").write_text(json.dumps(vm))
        sys.exit("mill: closing the forge state: 404")
    print(f"{work} run 01RUN is {vm['run']}\\n  step merge-decision")
else:
    sys.exit("orb stub: unexpected")
'''


def verdict(outcome, **detail):
    return {"requests": [{"request": "do a thing", "ran": "app do", "saw": "a thing", "result": outcome}],
            "this_mac": "not pulled yet, at 1234567", "outcome": outcome, **detail}


WORKS = verdict("works")
BROKEN = verdict("broken", broken={"whats_wrong": "It crashes.", "how_to_see_it": "Run app do.",
                                   "done_looks_like": "It prints a thing."})
NEEDS = verdict("needs_josh", josh={"title": "Pull app here", "why": "The task asks for it.", "steps": "git pull",
                                    "how_to_check": "git status"})


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared = tempfile.TemporaryDirectory()
        root = cls.root = Path(cls.shared.name).resolve()
        for name, text in {"bin/skift": SKIFT, "bin/orb": ORB, "home/.pickles/bin/claude-headless": HEADLESS,
                           "bin/claude": "#!/bin/sh\nexit 9\n"}.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            path.chmod(0o755)
        (root / "gitconfig").write_text(f'[user]\nname=t\nemail=t@localhost\n[init]\ndefaultBranch=main\n'
                                        f'[url "{root}/origin/"]\ninsteadOf=https://github.com/\n')
        cls.origin = root / "origin/technicalpickles/app.git"
        cls.git("init", "-q", str(cls.origin))
        for message in ("first", "SECRET pull request text", "later"):
            (cls.origin / "file").write_text(message)
            cls.git("add", "file", cwd=cls.origin)
            cls.git("commit", "-q", "-m", message, cwd=cls.origin)
        cls.commit = cls.git("rev-parse", "HEAD~1", cwd=cls.origin)
        cls.head = cls.git("rev-parse", "HEAD", cwd=cls.origin)

    @classmethod
    def tearDownClass(cls):
        cls.shared.cleanup()

    @classmethod
    def git(cls, *args, cwd=None):
        env = {**os.environ, "GIT_CONFIG_GLOBAL": str(cls.root / "gitconfig"), "GIT_CONFIG_SYSTEM": os.devnull}
        return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout.strip()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.case = Path(folder.name)
        now = time.time()
        self.world = {
            "n": 1, "now_id": ulid(now, 0)[:10], "requests": {}, "vcs_url": "https://github.com/technicalpickles/app.git",
            "nodes": [
                {"id": ulid(1, 1), "reference": "app#1", "status": "open", "title": "do a thing", "body": "Make app do it.",
                 "labels": ["mill-ready"], "artifacts": [{"name": "MILLNOTE"}],
                 "comments": [{"id": ulid(1, 2), "author": JOSH, "body": "and quietly"},
                              {"id": ulid(1, 3), "author": MILL, "body": "MILLNOTE it is fine"}]},
                {"id": ulid(1, 4), "reference": "app#2", "status": "open", "title": "Validate: do a thing (app#1)",
                 "labels": ["validate"], "assignee_kind": "agent",
                 "body": f"app#1 is merged into `main` of technicalpickles/app as {self.commit}."}],
            "edges": [{"from": ulid(1, 4), "to": ulid(1, 1), "kind": "blocks"}]}
        self.put()
        self.answer(WORKS)
        self.vm = {"orbstack": True, "state": "running", "run": "waiting", "restart_works": True}
        (self.case / "vm.json").write_text(json.dumps(self.vm))
        (self.case / "projects").mkdir()
        self.transcript(minutes=60)

    def put(self):
        (self.case / "world.json").write_text(json.dumps(self.world))

    def get(self):
        self.world = json.loads((self.case / "world.json").read_text())
        return self.world

    def answer(self, what, session="ok"):
        (self.case / "verdict.json").write_text(json.dumps(what))
        (self.case / "session").write_text(session)

    def transcript(self, minutes):
        path = self.case / "projects/a.jsonl"
        path.write_text("")
        os.utime(path, (time.time() - minutes * 60,) * 2)

    def node(self, ref):
        return next(n for n in self.get()["nodes"] if n["reference"] == ref)

    def tasks(self):
        """What was filed for Josh."""
        return [n for n in self.get()["nodes"] if n["reference"] not in ("app#1", "app#2")]

    def command(self, *args):
        env = {"HOME": str(self.root / "home"), "PATH": f"{self.root}/bin:{os.environ['PATH']}", "CASE": str(self.case),
               "BRINED_ALMANAC_STATE": str(self.case / "state"), "ALMANAC_BUDGET_TRANSCRIPTS": str(self.case / "projects"),
               "GIT_CONFIG_GLOBAL": str(self.root / "gitconfig"), "GIT_CONFIG_SYSTEM": os.devnull}
        return subprocess.Popen([sys.executable, str(SCRIPT), *args], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)

    def run_it(self, *args, rc=0):
        p = self.command(*args)
        self.out = p.communicate(timeout=60)[0]
        self.assertEqual(p.returncode, rc, self.out)
        return self.out

    def calls(self, name):
        path = self.case / "log"
        lines = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
        return [x[1:] for x in lines if x[0] == name]

    def sessions(self):
        return [x[0] for x in self.calls("claude-headless")]

    def later(self, hours):
        """Move every try that many hours into the past."""
        self.get()
        for n in self.world["nodes"]:
            for c in n.get("comments", []):
                if c["body"].startswith("mill-validate: "):
                    self.world["n"] += 1
                    c["id"] = ulid(time.time() - hours * 3600, self.world["n"])
        self.put()

    def josh_completes(self, ref, said="done"):
        self.node(ref).update(status="done", result=said)
        self.put()

    def main_moves(self):
        self.git("commit", "-q", "--allow-empty", "-m", "a fix by hand", cwd=self.origin)
        self.addCleanup(self.git, "reset", "-q", "--hard", self.head, cwd=self.origin)

    # --- outcomes ---

    def test_works(self):
        self.run_it()
        check = self.node("app#2")
        self.assertEqual(check["status"], "done")
        self.assertIn("a thing", check["result"])
        self.assertIn("This Mac: not pulled yet", check["result"])
        self.assertEqual(self.tasks(), [])
        self.run_it()
        self.assertIn("nothing to check", self.out)
        self.assertEqual(len(self.sessions()), 1)

    def order(self):
        return [" ".join(x[:2]) for x in map(json.loads, (self.case / "log").read_text().splitlines())
                if isinstance(x[1], str) and x[1] in ("comment", "patch", "restart", "explain")]

    def test_broken_starts_over_by_itself(self):
        self.answer(BROKEN)
        self.run_it()
        comment = self.node("app#1")["comments"][-1]["body"]
        for part in ("Validation failed", "It crashes.", "Run app do.", "It prints a thing."):
            self.assertIn(part, comment)
        self.assertEqual(self.order(), ["skift comment", "skift patch", "skift comment", "orb explain", "orb restart",
                                        "orb explain", "skift patch"], "completes only what mill has confirmed")
        self.assertIn(["restart", "app#1", "app", True], self.calls("orb"))
        self.assertEqual((self.node("app#1")["status"], self.node("app#2")["status"]), ("open", "done"))
        self.assertTrue(self.node("app#2")["result"].startswith("Broken:"))
        self.assertEqual(self.tasks(), [])
        self.run_it()
        self.assertEqual((len(self.sessions()), self.verbs().count("restart")), (1, 1))

    def test_a_restart_that_is_not_proven(self):
        for what, vm in {"is stopped": {"state": "stopped"}, "OrbStack isn't running": {"orbstack": False},
                         "nothing was completed": {"restart_works": False}}.items():
            with self.subTest(what):
                self.setUp()
                self.answer(BROKEN)
                self.set_vm(**vm)
                for number in (1, 2, 3):
                    self.run_it(rc=1)
                    self.assertIn(what, self.out)
                    self.assertEqual((self.node("app#2")["status"], self.tasks()), ("open", []))
                    if number < 3:
                        self.run_it()
                        self.assertIn("the next try is 3 hours after", self.out)
                    self.later(hours=3.1)
                self.run_it()
                self.run_it()
                task, = self.tasks()
                self.assertEqual(task["assignee_kind"], "user")
                self.assertIn("scripts/mill-validate --restart app#1", task["body"])
                self.assertEqual((len(self.sessions()), self.failures()), (1, 1), "neither checks nor comments again")
                self.set_vm()
                self.run_it("--restart", "app#1")
                self.assertEqual((self.tasks()[0]["status"], self.node("app#2")["status"]), ("done", "done"))

    def test_a_restart_that_works_later(self):
        self.answer(BROKEN)
        self.set_vm(state="stopped")
        self.run_it(rc=1)
        self.set_vm()
        self.later(hours=3.1)
        self.run_it()
        self.assertEqual((self.node("app#2")["status"], self.tasks(), len(self.sessions())), ("done", [], 1))

    def test_stopped_before_its_first_restart(self):
        self.answer(BROKEN)
        self.set_vm(state="stopped")
        self.run_it(rc=1)
        node = self.node("app#2")
        node["comments"] = [c for c in node["comments"] if "restart try" not in c["body"]]
        self.world["requests"] = {k: v for k, v in self.world["requests"].items() if "restart-try" not in k}
        self.put()
        self.set_vm()
        self.run_it()
        self.assertEqual((self.node("app#2")["status"], len(self.sessions())), ("done", 1))

    def second_check(self):
        """mill's second pull request is merged too, and mill-finish files its `validate` node."""
        self.get()
        self.world["n"] += 1
        node = {**self.node("app#2"), "id": ulid(time.time(), self.world["n"]), "reference": "app#3", "status": "open",
                "comments": []}
        del node["result"]
        self.world["nodes"].append(node)
        self.world["edges"].append({"from": node["id"], "to": ulid(1, 1), "kind": "blocks"})
        self.put()
        self.set_vm()

    def test_second_failure_asks_josh(self):
        self.answer(BROKEN)
        self.run_it()
        self.second_check()
        self.run_it()
        task, = [n for n in self.tasks() if n["reference"] != "app#3"]
        self.assertIn("second time", task["title"])
        self.assertEqual(task["assignee_kind"], "user")
        self.assertGreater(task["body"].index("--restart"), task["body"].index("Fix it by hand"))
        self.run_it()
        self.assertEqual((self.verbs().count("restart"), self.node("app#3")["status"]), (1, "open"))

    def test_fixed_by_hand_and_still_broken(self):
        self.answer(BROKEN)
        self.set_vm(state="stopped")
        for _ in range(3):
            self.run_it(rc=1)
            self.later(hours=3.1)
        self.run_it()
        self.josh_completes(self.tasks()[0]["reference"])
        self.set_vm()
        self.run_it()
        self.assertEqual((self.verbs().count("restart"), len(self.tasks())), (1, 1), "mill hadn't had it back yet")
        self.assertEqual(self.node("app#2")["status"], "done")

    # --- the default branch moved on ---

    def broken_with_the_vm_stopped(self):
        self.answer(BROKEN)
        self.set_vm(state="stopped")
        self.run_it(rc=1)
        self.later(hours=3.1)

    def test_fixed_on_main_before_mill_could_start_over(self):
        self.broken_with_the_vm_stopped()
        self.main_moves()
        self.set_vm()
        self.answer(WORKS)
        self.run_it()
        self.assertTrue(self.node("app#2")["result"].startswith("Works:"))
        self.assertEqual((self.verbs().count("restart"), self.tasks(), self.failures()), (0, [], 1))

    def test_fixed_on_main_during_the_check(self):
        self.answer(BROKEN)
        self.addCleanup(self.git, "reset", "-q", "--hard", self.head, cwd=self.origin)
        (self.case / "meanwhile").write_text(
            f'subprocess.run(["git", "-C", {str(self.origin)!r}, "commit", "-q", "--allow-empty", "-m", "by hand"], check=True)')
        self.run_it()
        (self.case / "meanwhile").unlink()
        self.assertEqual((self.verbs().count("restart"), self.node("app#2")["status"]), (0, "open"))
        self.answer(WORKS)
        self.run_it()
        self.assertTrue(self.node("app#2")["result"].startswith("Works:"))
        self.assertEqual((self.verbs().count("restart"), self.tasks()), (0, []))

    def test_main_moved_and_it_is_still_broken(self):
        self.broken_with_the_vm_stopped()
        self.main_moves()
        self.set_vm()
        self.run_it()
        self.assertEqual((len(self.sessions()), self.failures()), (2, 2))
        self.assertEqual((self.verbs().count("restart"), self.tasks()), (1, []), "it still had its one restart")
        self.assertTrue(self.node("app#2")["result"].startswith("Broken:"))
        self.second_check()
        self.run_it()
        self.assertEqual(self.verbs().count("restart"), 1)
        self.assertEqual(self.node("app#3")["status"], "open")

    def test_a_main_that_keeps_moving_still_ends_with_josh(self):
        self.broken_with_the_vm_stopped()
        for _ in range(2):
            self.main_moves()
            self.run_it(rc=1)
            self.later(hours=3.1)
        self.main_moves()
        self.run_it()
        task, = self.tasks()
        self.assertIn("--restart app#1", task["body"])
        self.assertEqual((len(self.sessions()), self.verbs()), (4, []), "never asks about an old commit")

    def test_main_moved_after_mill_started_over_unrecorded(self):
        """Checked again, a "works" would close the node, and mill would still do the work over."""
        self.answer(BROKEN)
        self.set_vm(restart_works=False)
        self.run_it(rc=1)
        self.later(hours=3.1)
        self.main_moves()
        self.set_vm(run="abandoned")
        self.run_it()
        self.assertEqual((len(self.sessions()), self.verbs().count("restart")), (1, 1))
        self.assertTrue(self.node("app#2")["result"].startswith("Broken:"))

    def test_a_kept_verdict_is_dropped_when_main_moves(self):
        for kept, fresh, starts in ((BROKEN, WORKS, "Works:"), (WORKS, BROKEN, "Broken:")):
            with self.subTest(kept["outcome"]):
                self.setUp()
                self.answer(kept)
                (self.case / "meanwhile").write_text('w["nodes"][1]["held"] = True')
                self.run_it(rc=1)
                (self.case / "meanwhile").unlink()
                self.main_moves()
                self.later(hours=3.1)
                self.node("app#2").pop("held")
                self.put()
                self.answer(fresh)
                self.run_it()
                self.assertTrue(self.node("app#2")["result"].startswith(starts))
                self.assertEqual(len(self.sessions()), 2)

    def test_nothing_is_done_when_main_cannot_be_read(self):
        self.broken_with_the_vm_stopped()
        self.set_vm()
        away = self.origin.with_name("away")
        self.origin.rename(away)
        self.addCleanup(lambda: away.exists() and away.rename(self.origin))
        self.run_it(rc=1)
        self.assertIn("can't tell whether `main` moved", self.out)
        self.assertEqual((self.verbs(), self.node("app#2")["status"]), ([], "open"))
        away.rename(self.origin)
        self.run_it()
        self.assertEqual((len(self.sessions()), self.node("app#2")["status"]), (1, "done"))

    def test_work_held_after_it_broke(self):
        self.broken_with_the_vm_stopped()
        self.node("app#1")["held"] = True
        self.put()
        self.set_vm()
        before = self.get()
        self.main_moves()
        for _ in range(2):
            self.run_it()
            self.assertIn("its work is held", self.out)
        self.assertEqual((self.verbs(), self.get()), ([], before))
        self.node("app#1").pop("held")
        self.put()
        self.answer(WORKS)
        self.run_it()
        self.assertTrue(self.node("app#2")["result"].startswith("Works:"))

    def test_held_right_after_it_broke(self):
        self.answer(BROKEN)
        self.set_vm(state="stopped")
        self.run_it(rc=1)
        self.later(hours=3.1)
        self.node("app#2")["held"] = True
        self.put()
        self.set_vm()
        self.run_it()
        self.assertEqual((self.verbs(), self.node("app#2")["status"]), ([], "open"))

    def test_needs_josh_then_checked_again(self):
        self.answer(NEEDS)
        self.run_it()
        task, = self.tasks()
        self.assertEqual((task["title"], task["assignee_kind"], task["labels"]), ("Pull app here", "user", []))
        self.assertEqual(len(self.node("app#1")["comments"]), 2, "nothing is said on the work node")
        self.run_it()
        self.assertEqual(len(self.sessions()), 1)
        self.josh_completes(task["reference"], "REPORTED pulled")
        self.answer(WORKS)
        self.run_it()
        self.assertEqual(self.node("app#2")["status"], "done")
        self.assertIn("REPORTED pulled", json.dumps(self.sessions()[1]["args"]))

    # --- no verdict ---

    def no_verdict(self, session, what=WORKS):
        self.answer(what, session)
        self.run_it(rc=1)
        self.assertIn("no verdict", self.out)
        self.assertEqual((self.node("app#2")["status"], self.tasks()), ("open", []))
        self.assertEqual(len(self.node("app#1")["comments"]), 2)

    def test_no_verdict(self):
        contradicts = {**WORKS, "outcome": "needs_josh"}
        vague = {**BROKEN, "broken": None}
        not_run, not_seen = ({**WORKS, "requests": [{**WORKS["requests"][0], part: " "}]} for part in ("ran", "saw"))
        for session, what in (("timeout", WORKS), ("limit", WORKS), ("ok", contradicts), ("ok", vague),
                              ("ok", not_run), ("ok", not_seen)):
            with self.subTest(session=session, what=what["outcome"]):
                self.setUp()
                self.no_verdict(session, what)

    def test_tries_are_spaced_and_bounded(self):
        self.no_verdict("timeout")
        self.run_it()
        self.assertEqual(len(self.sessions()), 1, "not again at once")
        for n in (2, 3):
            self.later(4)
            self.run_it(rc=1)
            self.assertEqual(len(self.sessions()), n)
        self.later(4)
        self.run_it()
        self.assertEqual(len(self.sessions()), 3)
        task, = self.tasks()
        self.assertIn("no usable verdict", task["body"])
        self.run_it()
        self.assertEqual(len(self.tasks()), 1)
        self.josh_completes(task["reference"])
        self.answer(WORKS)
        self.run_it()
        self.assertEqual(self.node("app#2")["status"], "done", "a new round has its own tries")

    def test_a_crash_counts_as_a_try(self):
        self.answer(WORKS, "crash")
        self.run_it(rc=-9)
        self.addCleanup(shutil.rmtree, Path(self.sessions()[0]["cwd"]).parent)  # a killed run can't remove its folder
        self.run_it()
        self.assertIn("last try gave no verdict", self.out)
        self.assertEqual(len(self.sessions()), 1)

    # --- twice, late, and in between ---

    def test_two_at_once(self):
        self.answer(BROKEN, "slow")
        both = [self.command(), self.command()]
        outs = [p.communicate(timeout=60)[0] for p in both]
        self.assertEqual([p.returncode for p in both], [0, 0], outs)
        self.assertEqual(sum("another check is running" in o for o in outs), 1)
        self.assertEqual((len(self.sessions()), self.failures()), (1, 1))

    def test_a_verdict_that_could_not_be_written_is_kept(self):
        self.answer(BROKEN)
        self.world["breaks"] = {"patch": "outage"}
        self.put()
        self.run_it(rc=1)
        self.assertEqual(self.tasks(), [])
        self.get()["down"] = False
        self.put()
        self.run_it()
        self.assertEqual((len(self.sessions()), self.failures()), (1, 1))

    def test_a_result_that_skift_refuses_is_a_failed_try(self):
        first, second = self.world["nodes"]
        self.world["nodes"] += [{**first, "id": ulid(2, 1), "reference": "app#21"},
                                {**second, "id": ulid(2, 4), "reference": "app#22", "body": second["body"].replace("app#1", "app#21")}]
        self.world["edges"].append({"from": ulid(2, 4), "to": ulid(2, 1), "kind": "blocks"})
        self.put()
        refused = {**WORKS, "this_mac": "a\0b"}
        self.answer(refused)
        self.run_it(rc=1)
        self.answer(WORKS)
        self.run_it()
        self.assertEqual((self.node("app#2")["status"], self.node("app#22")["status"]), ("open", "done"))
        self.answer(refused)
        for _ in range(2):
            self.later(hours=3.1)
            self.run_it(rc=1)
        self.later(hours=3.1)
        self.run_it()
        self.assertEqual(len(self.sessions()), 4)
        self.assertEqual([n["assignee_kind"] for n in self.get()["nodes"][4:]], ["user"])

    def test_a_kept_verdict_is_dropped_when_the_task_changes(self):
        self.answer(BROKEN)
        self.world["breaks"] = {"patch": "outage"}
        self.put()
        self.run_it(rc=1)
        self.get()["down"] = False
        self.world["nodes"][0]["body"] = "Something else."
        self.put()
        self.later(4)
        self.run_it()
        self.assertEqual(len(self.sessions()), 2)

    def test_a_write_whose_answer_was_lost(self):
        self.answer(BROKEN)
        self.world["breaks"] = {"patch": "lost"}
        self.put()
        self.run_it(rc=1)
        self.run_it()
        self.assertEqual((len(self.sessions()), self.failures()), (1, 1))
        self.assertEqual(self.failures(), 1)

    def test_another_run_records_first(self):
        self.answer(BROKEN)
        self.world["breaks"] = {"patch": "rival"}
        self.put()
        self.run_it(rc=1)
        self.assertEqual(self.failures(), 1)

    def test_changed_while_it_was_checked(self):
        for what, change in {
            "the task": 'w["nodes"][0]["body"] = "Something else."',
            "held": 'w["nodes"][1]["held"] = True',
            "its work held": 'w["nodes"][0]["held"] = True',
            "claimed": 'w["nodes"][1]["claimed"] = True',
            "answered": 'w["nodes"][1].update(status="done", result="Josh did")',
        }.items():
            with self.subTest(what):
                self.setUp()
                (self.case / "meanwhile").write_text(change)
                self.run_it(rc=1)
                self.assertIn("changed while it was checked", self.out)
                self.assertEqual(self.calls("skift")[1:], [], "only the try was written")

    # --- what it leaves ---

    def test_left_alone(self):
        for what, change in {
            "held": lambda w: w["nodes"][1].update(held=True),
            "its work is held": lambda w: w["nodes"][0].update(held=True),
            "claimed": lambda w: w["nodes"][1].update(claimed=True),
            "a person's": lambda w: w["nodes"][1].update(assignee_kind="user"),
            "already closed": lambda w: w["nodes"][0].update(status="done"),
            "blocks 0 nodes": lambda w: w.update(edges=[]),
            "doesn't say what was merged": lambda w: w["nodes"][1].update(body="hm"),
            "isn't where skift project": lambda w: w.update(vcs_url="https://github.com/technicalpickles/other"),
            "isn't technicalpickles's": lambda w: (w.update(vcs_url="https://github.com/else/app"),
                                                   w["nodes"][1].update(body=w["nodes"][1]["body"].replace("technicalpickles", "else"))),
        }.items():
            with self.subTest(what):
                self.setUp()
                change(self.world)
                self.put()
                self.run_it()
                self.assertIn(what, self.out)
                self.assertEqual((self.sessions(), self.calls("skift")), ([], []))

    def test_one_it_cannot_read_does_not_stop_the_next(self):
        self.world["nodes"].insert(0, {"id": ulid(0, 1), "reference": "app#0", "status": "open", "title": "Validate",
                                       "body": "hm", "labels": ["validate"]})
        self.put()
        self.run_it()
        self.assertEqual(self.node("app#2")["status"], "done")

    def test_budget(self):
        self.transcript(minutes=1)
        self.run_it("--when-idle")
        self.assertIn("the budget rule says wait", self.out)
        self.assertEqual((self.sessions(), self.calls("skift")), ([], []))
        self.transcript(minutes=60)
        self.run_it("--when-idle")
        self.assertEqual(len(self.sessions()), 1)

    def test_a_check_ends_before_the_next_tick_needs_quiet(self):
        """mill-start starts the check after its tick. Its transcript must be old enough by the next one."""
        text = SCRIPT.read_text()
        seconds = eval(next(x for x in text.splitlines() if x.startswith("SESSION_SECONDS =")).split("=")[1])
        idle = max(w["idle_minutes"] for w in tomllib.loads((HERE.parent / "budget.toml").read_text())["window"])
        plist = subprocess.run([str(HERE / "install-mill-start"), "--print", "app"], capture_output=True, text=True).stdout
        interval = int(plist.split("<key>StartInterval</key>")[1].split("<integer>")[1].split("<")[0])
        clone = 2 * 60
        self.assertLess(clone + seconds + idle * 60, interval)
        self.run_it()
        args = self.sessions()[0]["args"]
        self.assertEqual(args[:3], ["-e", "alarm shift; exec @ARGV", str(seconds)])

    # --- what the session gets ---

    def test_what_the_session_is_told(self):
        self.run_it()
        seen, = self.sessions()
        told = json.dumps(seen["args"])
        for part in ("do a thing", "Make app do it.", "and quietly", self.commit, "what the change broke"):
            self.assertIn(part, told)
        self.assertNotIn("MILLNOTE", told)
        self.assertNotIn("SECRET", seen["messages"])
        self.assertIn("later", seen["messages"], "only the merged commit's message is withheld")
        self.assertEqual(seen["head"], self.head)

    def test_what_confines_the_session(self):
        """That each of these blocks something was shown by a real run. Here: that the session gets them."""
        self.run_it()
        seen, = self.sessions()
        args, box = seen["args"], seen["settings"]["sandbox"]
        for flag in ("--restricted", "--safe-mode", "--strict-mcp-config"):
            self.assertIn(flag, args)
        self.assertEqual(args[args.index("--tools") + 1:][:5],
                         ["Bash", "--allowedTools", "Bash", "--permission-mode", "dontAsk"])
        self.assertTrue(box["enabled"] and box["failIfUnavailable"] and box["network"]["strictAllowlist"])
        self.assertIs(box["allowUnsandboxedCommands"], False)
        self.assertNotIn("excludedCommands", box)
        self.assertNotIn("allowWrite", box["filesystem"])
        self.assertFalse([h for h in box["network"]["allowedDomains"] if "github" in h or "ts.net" in h or "*" in h])
        self.assertIn("~/Library/Keychains", box["filesystem"]["denyRead"])
        self.assertIn("~/.claude/projects", box["filesystem"]["denyRead"])
        self.assertEqual(seen["env"]["CLAUDE_HEADLESS_BIN"], "/usr/bin/perl")
        self.assertIn(f"/private/tmp/claude-{os.getuid()}", box["filesystem"]["denyWrite"])
        self.assertRegex(seen["cwd"], r"^(/private)?/tmp/mv-.{8}/work$", "a longer path gives it no temporary folder")
        self.assertFalse(Path(seen["cwd"]).exists(), "its folder is removed")

    # --- dry run ---

    def test_dry_run_writes_nothing(self):
        for what in (WORKS, BROKEN, NEEDS):
            for args in ((), ("app#1",)):
                with self.subTest(what["outcome"], args=args):
                    self.setUp()
                    self.answer(what)
                    before = self.get()
                    self.run_it("--dry-run", *args)
                    self.assertIn(f"came out as {what['outcome']}", self.out)
                    self.assertEqual((self.calls("skift"), self.get()), ([], before))

    def test_dry_run_of_work_that_is_done(self):
        self.josh_completes("app#2")
        self.run_it("--dry-run", "app#1")
        self.assertIn("came out as works", self.out)

    def test_usage(self):
        for args in (("app#1",), ("--dry-run", "app"), ("--restart", "x; y"), ("--restart", "app#1", "app#1")):
            with self.subTest(args):
                self.run_it(*args, rc=2)

    # --- starting over ---

    def after_broken(self, **vm):
        """Broken for the second time, so Josh has a task."""
        self.get()["nodes"][0]["comments"].append({"id": ulid(1, 5), "author": JOSH, "body": "Validation failed (app#0)"})
        self.put()
        self.answer(BROKEN)
        self.run_it()
        self.assertEqual(self.calls("orb"), [])
        (self.case / "log").unlink()
        self.set_vm(**vm)

    def verbs(self):
        return [x[0] for x in self.calls("orb") if x[0] in ("restart", "explain")]

    def set_vm(self, **vm):
        (self.case / "vm.json").write_text(json.dumps({**self.vm, **vm}))

    def failures(self):
        return sum("Validation failed" in c["body"] for c in self.node("app#1")["comments"])

    def test_restart(self):
        self.after_broken()
        self.run_it("--restart", "app#1")
        self.assertEqual(self.verbs(), ["explain", "restart", "explain"])
        self.assertIn(["restart", "app#1", "app", True], self.calls("orb"))
        order = [x[0] + " " + x[1] for x in map(json.loads, (self.case / "log").read_text().splitlines())]
        self.assertLess(order.index("orb restart"), order.index("skift patch"), "the restart comes first")
        self.assertEqual((self.tasks()[0]["status"], self.node("app#2")["status"]), ("done", "done"))
        self.assertTrue(self.node("app#2")["result"].startswith("Broken:"))
        self.assertEqual(self.node("app#1")["status"], "open")
        self.run_it("--restart", "app#1", rc=1)  # nothing open is left to answer
        self.assertEqual(self.verbs().count("restart"), 1)

    def nothing_completed(self):
        self.assertEqual((self.tasks()[0]["status"], self.node("app#2")["status"]), ("open", "open"))
        self.assertEqual(self.calls("skift"), [])

    def test_restart_stops(self):
        for what, vm in {"is stopped": {"state": "stopped"}, "OrbStack isn't running": {"orbstack": False},
                         "nothing was completed": {"restart_works": False}}.items():
            with self.subTest(what):
                self.setUp()
                self.after_broken(**vm)
                self.run_it("--restart", "app#1", rc=1)
                self.assertIn(what, self.out)
                self.nothing_completed()
                if "restart_works" not in vm:
                    self.assertEqual(self.verbs(), [])

    def test_restart_after_one_that_stopped_part_way(self):
        self.after_broken()
        self.get()["breaks"] = {"patch": "fail"}
        self.put()
        self.run_it("--restart", "app#1", rc=1)
        self.run_it("--restart", "app#1")
        self.assertEqual(self.verbs().count("restart"), 1)
        self.assertEqual(self.node("app#2")["status"], "done")

    def test_restart_needs_the_branch_gone(self):
        self.after_broken()
        self.git("branch", "mill/app-1", cwd=self.origin)
        self.addCleanup(self.git, "branch", "-D", "mill/app-1", cwd=self.origin)
        self.run_it("--restart", "app#1", rc=1)
        self.assertIn("still has the branch mill/app-1", self.out)
        self.nothing_completed()
        self.assertEqual(self.verbs(), [])

    def test_restart_only_after_a_broken_result(self):
        self.run_it("--restart", "app#1", rc=1)
        self.answer(NEEDS)
        self.run_it()
        self.run_it("--restart", "app#1", rc=1)
        self.assertEqual(self.verbs(), [])
        self.assertEqual(self.node("app#2")["status"], "open")

    def test_restart_dry_run(self):
        self.after_broken()
        self.run_it("--restart", "app#1", "--dry-run")
        self.assertIn("would restart app#1", self.out)
        self.nothing_completed()
        self.assertEqual(self.calls("orb"), [])


if __name__ == "__main__":
    unittest.main()
