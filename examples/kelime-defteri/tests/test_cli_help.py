import unittest

from tests.helpers import KelimeTestCase

from kelimedefteri.cli import COMMANDS


class TopLevelHelpTests(KelimeTestCase):
    def test_help_lists_every_command_with_its_turkish_summary(self):
        result = self.run_kelime("--help", entry="script")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        lines = result.stdout.splitlines()
        for name, summary in COMMANDS:
            with self.subTest(komut=name):
                self.assertTrue(
                    any(line.split() and line.split()[0] == name and summary in line
                        for line in lines),
                    f"{name} is not listed with its summary:\n{result.stdout}")

    def test_help_is_turkish(self):
        out = self.run_kelime("--help", entry="script").stdout
        self.assertTrue(out.startswith("Kullanım: kelime"), out)
        for word in ("komutlar:", "seçenekler:", "yardım"):
            self.assertIn(word, out)
        for english in ("usage:", "positional arguments", "optional arguments",
                        "show this help message"):
            self.assertNotIn(english, out)

    def test_help_names_the_notebook_file_and_kelime_dosya(self):
        out = self.run_kelime("--help", entry="script").stdout
        self.assertIn("Defter dosyası: varsayılan olarak ~/.kelime-defteri.json.", out)
        self.assertIn("KELIME_DOSYA ortam değişkenine", out)

    def test_no_command_prints_help_to_stderr_and_exits_2(self):
        result = self.run_kelime(entry="script")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("komutlar:", result.stderr)


if __name__ == "__main__":
    unittest.main()
