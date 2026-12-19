import os
import tempfile
import unittest
from pathlib import Path

from kit.app import Request
from kit.config import Config
from kit.core import store
from kit.features import recent


def _doc(index, path, title=None):
    return {"id": f"id{index}", "title": title or f"Doc {index}", "path": str(path), "passages": []}


class RecentTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.data = self.root / "data"
        self.data.mkdir()

    def _page(self, documents):
        store.save(self.data, "library", {"documents": documents})
        request = Request(path="/recent", config=Config(data_dir=self.data, library_dir=self.root / "lib"))
        return recent.handle(request)

    def test_ten_newest_first_with_times(self):
        docs = []
        for i in range(12):
            path = self.root / f"n{i}.md"
            path.write_text("x", encoding="utf-8")
            os.utime(path, (1_700_000_000 + i * 1000, 1_700_000_000 + i * 1000))
            docs.append(_doc(i, path))
        body = self._page(docs).body
        self.assertEqual(body.count("<li>"), 10)
        self.assertLess(body.index("Doc 11"), body.index("Doc 10"))
        self.assertNotIn("Doc 0<", body)
        self.assertNotIn("Doc 1<", body)
        self.assertIn(str(self.root / "n11.md"), body)
        self.assertRegex(body, r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")

    def test_missing_file_does_not_stop_page(self):
        real = self.root / "real.md"
        real.write_text("x", encoding="utf-8")
        response = self._page([_doc(1, self.root / "gone.md", "Gone"), _doc(2, real, "Real")])
        self.assertEqual(response.status, 200)
        self.assertIn("File not found", response.body)
        self.assertLess(response.body.index("Real"), response.body.index("Gone"))

    def test_empty_library(self):
        self.assertIn("The library is empty", self._page([]).body)

    def test_text_is_escaped(self):
        path = self.root / "a.md"
        path.write_text("x", encoding="utf-8")
        body = self._page([_doc(1, path, "<script>alert(1)</script>")]).body
        self.assertNotIn("<script>alert", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
