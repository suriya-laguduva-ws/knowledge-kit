import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import reading_time as page


class ReadingTimeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App(features=[page])

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, text):
        path = self.config.library_dir / name
        path.write_text(text, encoding="utf-8")
        library.add(self.config.data_dir, path)

    def call(self):
        return self.app.dispatch(Request(method="GET", path="/reading-time", query={}, form={}, config=self.config))

    def test_empty_library(self):
        self.assertIn("The library is empty", self.call().body)

    def test_minutes_round_up_with_minimum_one(self):
        self.assertEqual(page.minutes_for(0), 1)
        self.assertEqual(page.minutes_for(200), 1)
        self.assertEqual(page.minutes_for(201), 2)

    def test_longest_first_with_counts(self):
        self.add("short.md", "# Short\n\nfew words here")
        self.add("long.md", "# Long\n\n" + "word " * 449)
        body = self.call().body
        self.assertLess(body.index("Long"), body.index("Short"))
        self.assertIn("450 words, 3 min", body)
        self.assertIn("1 min", body)

    def test_total_in_hours_and_minutes(self):
        self.add("big.md", "word " * 13000)
        self.assertIn("1 h 5 min", self.call().body)

    def test_titles_are_escaped(self):
        self.add("a.md", "# <script>x</script>\n\ntext")
        body = self.call().body
        self.assertNotIn("<script>x", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
