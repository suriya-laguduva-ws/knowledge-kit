import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import timeline


class TimelinePageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App(features=[timeline])

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, text):
        path = self.config.library_dir / name
        path.write_text(text, encoding="utf-8")
        library.add(self.config.data_dir, path)

    def call(self):
        return self.app.dispatch(Request(method="GET", path="/timeline", query={}, form={}, config=self.config))

    def test_no_dates(self):
        self.add("a.md", "# T\n\nnothing here")
        self.assertIn("No dates", self.call().body)

    def test_oldest_first_with_title_and_line(self):
        self.add("a.md", "# Alpha\n\nLate 2026-05-01 event\n")
        self.add("b.md", "# Beta\n\nEarly 2020-01-02 event\n")
        body = self.call().body
        self.assertLess(body.index("2020-01-02"), body.index("2026-05-01"))
        self.assertIn("Beta", body)
        self.assertIn("Early 2020-01-02 event", body)

    def test_invalid_dates_and_escaping(self):
        self.add("a.md", "# T\n\nbad 2026-13-40 and 2026-02-30 ok 2026-02-28 <script>\n")
        body = self.call().body
        self.assertNotIn("2026-13-40</td>", body)
        self.assertIn("<td>2026-02-28</td>", body)
        self.assertNotIn("<td>2026-02-30</td>", body)
        self.assertNotIn("<script>", body)


if __name__ == "__main__":
    unittest.main()
