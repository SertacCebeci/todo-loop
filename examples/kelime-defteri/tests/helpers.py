"""Shared test helpers.

Every test runs with KELIME_DOSYA and HOME pointing into a fresh temporary
folder, so the user's real ~/.kelime-defteri.json is never read or written.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class KelimeTestCase(unittest.TestCase):
    """Base class: an isolated notebook file and home folder per test."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.defter = self.tmp / "defter.json"
        self.env = dict(os.environ)
        self.env["KELIME_DOSYA"] = str(self.defter)
        self.env["HOME"] = str(self.home)
        self.env["PYTHONIOENCODING"] = "utf-8"

    def tearDown(self):
        self._tmp.cleanup()

    def run_kelime(self, *args, stdin=None, entry="module"):
        """Run the program as a user would. entry is "module" or "script"."""
        if entry == "script":
            cmd = [str(ROOT / "kelime"), *args]
        else:
            cmd = [sys.executable, "-m", "kelime", *args]
        return subprocess.run(
            cmd, cwd=str(ROOT), env=self.env, input=stdin,
            capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
