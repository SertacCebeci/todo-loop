import os
import subprocess
import sys
import unittest
from pathlib import Path

from tests.helpers import KelimeTestCase

import kelimedefteri


class HarnessTests(KelimeTestCase):
    def test_notebook_file_is_temporary(self):
        self.assertTrue(str(self.defter).startswith(str(self.tmp)))
        self.assertEqual(self.env["KELIME_DOSYA"], str(self.defter))

    def test_home_is_temporary(self):
        self.assertEqual(self.env["HOME"], str(self.home))
        self.assertNotEqual(self.env["HOME"], os.environ.get("HOME"))

    def test_package_imports_from_project_root(self):
        root = Path(__file__).resolve().parent.parent
        self.assertEqual(Path(kelimedefteri.__file__).resolve().parent, root / "kelimedefteri")

    def test_subprocess_sees_isolated_environment(self):
        code = "import os; print(os.environ['KELIME_DOSYA']); print(os.path.expanduser('~'))"
        result = subprocess.run([sys.executable, "-c", code], env=self.env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [str(self.defter), str(self.home)])


if __name__ == "__main__":
    unittest.main()
