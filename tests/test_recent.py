import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import recent as page


class RecentPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App(features=[page])

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, text, mtime):
        path = self.config.library_dir / name
        path.write_text(text, encoding="utf-8")
        library.add(self.config.data_dir, path)
        os.utime(path, (mtime, mtime))
        return path

    def call(self):
        return self.app.dispatch(Request(method="GET", path="/recent", query={}, form={}, config=self.config))

    def test_empty_library(self):
        self.assertIn("The library is empty", self.call().body)

    def test_ten_newest_first(self):
        base = 1_700_000_000
        for i in range(12):
            self.add(f"d{i:02}.md", f"# Doc{i:02}\n\ntext", base + i * 3600)
        rows = page.compute(library.list_all(self.config.data_dir))
        self.assertEqual([doc["title"] for doc, _ in rows], [f"Doc{i:02}" for i in range(11, 1, -1)])
        body = self.call().body
        self.assertIn("Doc11", body)
        self.assertNotIn("Doc01", body)
        self.assertLess(body.index("Doc11"), body.index("Doc10"))
        self.assertIn(datetime.fromtimestamp(base + 11 * 3600).strftime("%Y-%m-%d %H:%M:%S"), body)

    def test_missing_file_shows_notice(self):
        path = self.add("gone.md", "# Gone\n\ntext", 1_700_000_000)
        self.add("here.md", "# Here\n\ntext", 1_600_000_000)
        path.unlink()
        response = self.call()
        self.assertIn("File not found", response.body)
        self.assertIn("Here", response.body)
        self.assertEqual(response.status, 200)

    def test_titles_escaped(self):
        self.add("a.md", "# <script>x</script>\n\ntext", 1_700_000_000)
        body = self.call().body
        self.assertNotIn("<script>x", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
