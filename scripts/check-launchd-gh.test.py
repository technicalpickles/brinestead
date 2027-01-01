#!/usr/bin/env python3
"""Runs scripts/check-launchd-gh on small trees, and on this repository."""

import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

CHECK = Path(__file__).resolve().with_name("check-launchd-gh")
SOON, PAST = date.today() + timedelta(30), date.today() - timedelta(1)


class Check(unittest.TestCase):
    def run_on(self, **files):
        """(exit status, stderr) for a tree whose LaunchAgent runs scripts/job."""
        with tempfile.TemporaryDirectory() as folder:
            scripts = Path(folder) / "scripts"
            scripts.mkdir()
            (Path(folder) / "mill").mkdir()
            (Path(folder) / "mill/app-permissions.toml").write_text(
                '[workflows]\ntokens = {}\n[actions]\ntokens = { rerun = "write" }\n')
            (scripts / "install-job").write_text("#!/usr/bin/env bash\n<string>$checkout/scripts/job</string>\n")
            for name, text in files.items():
                (scripts / name.replace("__", ".").replace("_", "-")).write_text(text)
            p = subprocess.run([sys.executable, CHECK, folder], capture_output=True, text=True)
            return p.returncode, p.stderr

    def assert_finds(self, where, **files):
        rc, err = self.run_on(**files)
        self.assertEqual(rc, 1, err)
        self.assertIn(where, err)
        self.assertIn("scripts/mill_github.py", err, "it names what to use instead")

    def test_python(self):
        self.assert_finds("scripts/job:2:", job='#!/usr/bin/env python3\nrun("gh", "pr", "merge")\n')
        self.assert_finds("scripts/job:2:", job='#!/usr/bin/env python3\nrun("gh pr merge 5", shell=True)\n')

    def test_bash(self):
        for line in ("gh pr merge 5", 'x=$(gh api user)', "true && gh api user", "if ! gh auth status; then", "exec gh api user"):
            with self.subTest(line):
                self.assert_finds("scripts/job:2:", job=f"#!/usr/bin/env bash\n{line}\n")

    def test_a_script_that_one_starts(self):
        self.assert_finds("scripts/land:2:", job='#!/usr/bin/env python3\nrun(here.with_name("land"))\n',
                          land='#!/usr/bin/env python3\nrun("gh", "api")\n')
        self.assert_finds("scripts/land:2:", job='#!/usr/bin/env bash\n"$repo/scripts/land"\n',
                          land="#!/usr/bin/env bash\ngh api user\n")

    def test_one_that_nothing_starts_may(self):
        self.assertEqual(self.run_on(job="#!/usr/bin/env python3\n", other="#!/usr/bin/env bash\ngh api user\n"), (0, ""))

    def test_talking_about_it_is_fine(self):
        self.assertEqual(self.run_on(job='#!/usr/bin/env python3\n"""Not with gh pr merge."""\n# run("gh")\n'), (0, ""))
        self.assertEqual(self.run_on(job="#!/usr/bin/env bash\n# gh pr merge 5\necho through\n"), (0, ""))

    def test_an_exception(self):
        def job(comment):
            return f'#!/usr/bin/env python3\n{comment}\nrun("gh", "run", "rerun")\n'
        def comment(needs="workflows", until=SOON):
            return f"# launchd-gh: needs {needs}, until {until}, approved by Josh 2026-12-31: why"
        self.assertEqual(self.run_on(job=job(comment())), (0, ""))
        self.assert_finds(f"ended on {PAST}", job=job(comment(until=PAST)))
        self.assert_finds("nobody has decided", job=job(comment(needs="issues")))
        self.assert_finds("gives the App actions", job=job(comment(needs="actions")))
        for comment in (f"# launchd-gh: needs workflows, until {SOON}: why", "# launchd-gh: needs workflows: why",
                        f"# launchd-gh: until {SOON}, approved by Josh 2026-12-31: why",
                        f"# launchd-gh: needs workflows, until {SOON}, approved by Josh 2026-12-31:"):
            with self.subTest(comment):
                self.assert_finds("scripts/job:3:", job=job(comment))

    def test_finding_nothing_to_check_fails(self):
        self.assertEqual(self.run_on()[0], 1)

    def test_this_repository(self):
        p = subprocess.run([sys.executable, CHECK], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (0, ""))


if __name__ == "__main__":
    unittest.main()
