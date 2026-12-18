"""Every example under examples/ must be self-contained: its own .todo-loop
copy, and no reference to the skill folder. Run with the engine tests."""

import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FORBIDDEN = (".claude/skills", "${skill}", "$SKILL", str(REPO))


def examples():
    root = REPO / "examples"
    return sorted(p for p in root.iterdir() if (p / ".todo-loop").is_dir()) if root.is_dir() else []


class ExampleIndependenceTests(unittest.TestCase):
    def test_examples_refer_to_nothing_outside_themselves(self):
        for example in examples():
            for path in example.rglob("*"):
                if not path.is_file() or "__pycache__" in path.parts:
                    continue
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                for needle in FORBIDDEN:
                    with self.subTest(file=str(path.relative_to(REPO)), needle=needle):
                        self.assertNotIn(needle, text)

    def test_examples_run_their_own_engine(self):
        for example in examples():
            with self.subTest(example=example.name):
                engine = example / ".todo-loop" / "todo.py"
                self.assertTrue(engine.exists())
                result = subprocess.run([sys.executable, str(engine), "validate"],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
