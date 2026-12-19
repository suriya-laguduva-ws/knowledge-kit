import datetime
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import today


class TodayTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()

    def add_document(self, name, content):
        path = self.config.library_dir / name
        path.write_text(content, encoding="utf-8")
        library.add(self.config.data_dir, path)

    def get(self, day):
        with mock.patch.object(today, "today", return_value=day):
            return App().dispatch(Request(path="/today", query={}, config=self.config))

    def fill(self):
        for number in range(10):
            self.add_document(f"note-{number}.md", f"# Note {number}\nUnique passage {number} text.")

    def test_empty_library_shows_message(self):
        response = self.get(datetime.date(2026, 1, 1))

        self.assertEqual(response.status, 200)
        self.assertIn("The library is empty", response.body)

    def test_shows_passage_and_title_same_all_day_different_next_day(self):
        self.fill()
        first = self.get(datetime.date(2026, 1, 1))
        again = self.get(datetime.date(2026, 1, 1))
        days = {self.get(datetime.date(2026, 1, 1) + datetime.timedelta(days=n)).body for n in range(7)}

        self.assertEqual(first.body, again.body)
        self.assertRegex(first.body, r"<h2>Note \d</h2>")
        self.assertIn("Unique passage", first.body)
        self.assertGreater(len(days), 1)

    def test_escapes_document_text(self):
        self.add_document("unsafe.md", "# <b>Bad</b>\n<script>alert(1)</script>")

        body = self.get(datetime.date(2026, 1, 1)).body

        self.assertIn("&lt;script&gt;", body)
        self.assertNotIn("<script>alert", body)


if __name__ == "__main__":
    unittest.main()
