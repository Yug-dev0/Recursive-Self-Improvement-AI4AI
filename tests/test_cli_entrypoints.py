"""Subprocess smoke tests verifying all CLI entrypoints execute cleanly with --help."""
from __future__ import annotations

import subprocess
import sys
import unittest

from scripts import common

CLI_SCRIPTS = (
    "build_readme.py",
    "export_bib.py",
    "verify.py",
    "normalize.py",
    "agreement.py",
    "stats.py",
    "query.py",
    "export_data.py",
    "audit.py",
)


class TestCliEntrypoints(unittest.TestCase):
    def test_all_scripts_support_help(self) -> None:
        for script in CLI_SCRIPTS:
            with self.subTest(script=script):
                proc = subprocess.run(
                    [sys.executable, str(common.ROOT / "scripts" / script), "--help"],
                    cwd=common.ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, f"{script} --help failed:\n{proc.stderr}")
                self.assertIn("usage:", proc.stdout.lower())

    def test_check_flags_succeed_on_repo_state(self) -> None:
        for args in (
            ["scripts/build_readme.py", "--check"],
            ["scripts/export_bib.py", "--check"],
            ["scripts/audit.py"],
        ):
            with self.subTest(args=args):
                proc = subprocess.run(
                    [sys.executable, *args],
                    cwd=common.ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, f"{args} failed:\n{proc.stderr}\n{proc.stdout}")
