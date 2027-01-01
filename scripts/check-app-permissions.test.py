#!/usr/bin/env python3
"""Runs scripts/check-app-permissions on changed copies of what it reads, and on this repository."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READS = ("mill/app-permissions.toml", "scripts/mill-token", "scripts/mill-vm-bootstrap")


class Check(unittest.TestCase):
    def finds(self, path, old, new):
        """What it says once that text in one of the files is different."""
        with tempfile.TemporaryDirectory() as folder:
            for name in READS:
                (Path(folder) / name).parent.mkdir(exist_ok=True)
                shutil.copy(ROOT / name, Path(folder) / name)
            file = Path(folder) / path
            self.assertIn(old, file.read_text())
            file.write_text(file.read_text().replace(old, new, 1))
            p = subprocess.run([sys.executable, ROOT / "scripts/check-app-permissions", folder], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1, p.stderr)
            return p.stderr

    def test_this_repository(self):
        p = subprocess.run([sys.executable, ROOT / "scripts/check-app-permissions"], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stderr), (0, ""))

    def test_a_permission_given_without_a_decision(self):
        self.assertIn("Change that file first", self.finds("scripts/mill-token", "statuses=read", "statuses=read,issues=write"))
        self.assertIn("Change that file first", self.finds("scripts/mill-vm-bootstrap", "statuses=read\n", "statuses=write\n"))

    def test_a_decision_without_its_reasons(self):
        self.assertIn("actions: say `why`", self.finds(READS[0], 'why = "mill-land reruns', 'because = "mill-land reruns'))
        self.assertIn("actions: say `else`", self.finds(READS[0], 'else = "It can cancel', 'also = "It can cancel'))
        self.assertIn("workflows: say `without`", self.finds(READS[0], "without = ", "instead = "))

    def test_one_that_could_switch_off_the_lock_stays_out_of_mill_s_token(self):
        self.assertIn("mill holds that token", self.finds(READS[0], 'tokens = { rerun = "write" }', 'tokens = { mill = "write" }'))

    def test_a_token_nobody_mints(self):
        self.assertIn("actions: tokens gives", self.finds(READS[0], "{ rerun = ", "{ reruns = "))


if __name__ == "__main__":
    unittest.main()
