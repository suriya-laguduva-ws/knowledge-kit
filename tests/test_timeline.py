import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import timeline as page


class TimelineTest(unittest.TestCase):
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
        return library.add(self.config.data_dir, path)

    def call(self):
        request = Request(method="GET", path="/timeline", query={}, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_sorted_oldest_first_with_title_and_line(self):
        self.add("a.md", "# <Alpha>\n\nLaunch on 2026-05-01 <b>.\nBad 2026-13-40 here.\n")
        self.add("b.md", "# Beta\n\nStarted 2024-01-15.\nFeb 30: 2025-02-30\n")
        body = self.call().body
        self.assertLess(body.index("2024-01-15"), body.index("2026-05-01"))
        self.assertIn("&lt;Alpha&gt;", body)
        self.assertIn("Launch on 2026-05-01 &lt;b&gt;.", body)
        self.assertNotIn("2026-13-40", body.split("<main>")[1].replace("Bad 2026-13-40 here.", ""))
        self.assertNotIn("<b>", body)
        self.assertNotIn("2025-02-30</td><td>", body)

    def test_no_dates(self):
        self.assertIn("No dates", self.call().body)
        self.add("c.md", "# Plain\n\nnothing here, 2026-13-40")
        self.assertIn("No dates", self.call().body)

    def test_removed_document_is_hidden_and_returns(self):
        document = self.add("a.md", "# A\n\nOn 2026-05-01.")
        library.remove(self.config.data_dir, document["id"])
        self.assertIn("No dates", self.call().body)
        library.add(self.config.data_dir, document["path"])
        self.assertIn("2026-05-01", self.call().body)


if __name__ == "__main__":
    unittest.main()
