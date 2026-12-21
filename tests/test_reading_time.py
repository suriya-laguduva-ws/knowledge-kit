import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import reading_time as page


class ReadingTimePageTest(unittest.TestCase):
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
        self.assertEqual(page.minutes_for(1), 1)
        self.assertEqual(page.minutes_for(200), 1)
        self.assertEqual(page.minutes_for(201), 2)

    def test_counts_document_text_and_orders_longest_first(self):
        self.add("a.md", "# Short\n\nfew words")
        self.add("b.md", "# Long\n\n" + " ".join(f"w{i}" for i in range(450)))
        rows, total = page.compute(library.list_all(self.config.data_dir))
        self.assertEqual([row[0]["title"] for row in rows], ["Long", "Short"])
        self.assertEqual([row[1] for row in rows], [451, 3])
        self.assertEqual([row[2] for row in rows], [3, 1])
        self.assertEqual(total, 4)
        body = self.call().body
        self.assertIn("451 words, 3 min", body)
        self.assertIn("0 h 4 min", body)

    def test_total_in_hours_and_minutes(self):
        self.assertEqual(page.format_total(135), "2 h 15 min")

    def test_titles_are_escaped(self):
        self.add("a.md", "# <script>x</script>\n\ntext")
        body = self.call().body
        self.assertNotIn("<script>x", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
