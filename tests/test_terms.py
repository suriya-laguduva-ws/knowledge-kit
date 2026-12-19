import re
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import terms


class TermsPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App(features=[terms])

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, text):
        path = self.config.library_dir / name
        path.write_text(text, encoding="utf-8")
        library.add(self.config.data_dir, path)

    def call(self):
        return self.app.dispatch(Request(method="GET", path="/terms", query={}, form={}, config=self.config))

    def test_empty_library_shows_message(self):
        self.assertIn("no words", self.call().body)

    def test_skips_common_and_numeric_words_and_links_to_search(self):
        self.add("a.md", "# T\n\nthe the the 2024 2024 2024 garden garden <script>")
        body = self.call().body
        self.assertIn('href="/search?q=garden"', body)
        self.assertNotIn(">the<", body)
        self.assertNotIn("2024", body)
        self.assertNotIn("<script>", body)

    def test_limits_to_50_words(self):
        words = " ".join(f"word{chr(97 + i // 26)}{chr(97 + i % 26)}" for i in range(60))
        self.add("a.md", "# T\n\n" + words)
        self.assertEqual(len(re.findall(r'href="/search\?q=', self.call().body)), 50)

    def test_five_sizes_by_frequency(self):
        text = " ".join(
            word for n, word in enumerate(["aaa", "bbb", "ccc", "ddd", "eee"], 1) for _ in range(n * 3)
        )
        self.add("a.md", "# T\n\n" + text)
        body = self.call().body
        sizes = re.findall(r"font-size: ([\d.]+em)", body)
        self.assertEqual(len(set(sizes)), 5)
        self.assertEqual(terms.size_level(1, 1, 1), 4)


if __name__ == "__main__":
    unittest.main()
