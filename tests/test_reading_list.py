import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store
from kit.features import reading_list as page


class ReadingListTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.paths = {}
        for name, text in [("a.md", "# Alpha\n\nbody"), ("b.md", "# <Beta>\n\nbody")]:
            path = self.config.library_dir / name
            path.write_text(text, encoding="utf-8")
            self.paths[name] = path
            library.add(self.config.data_dir, path)
        self.app = App(features=[page])

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, method="GET", form=None):
        request = Request(method=method, path="/reading-list", query={}, form=form or {}, config=self.config)
        return self.app.dispatch(request)

    def doc_id(self, title):
        return next(d["id"] for d in library.list_all(self.config.data_dir) if d["title"] == title)

    def section(self, body, status):
        start = body.index(f"<h2>{status} (")
        return body[start : body.index("</section>", start)]

    def test_default_status_is_to_read_and_title_is_escaped(self):
        body = self.call().body
        section = self.section(body, "To read")
        self.assertIn("Alpha", section)
        self.assertIn("&lt;Beta&gt;", section)
        self.assertNotIn("<Beta>", body)
        self.assertNotIn("Alpha", self.section(body, "Done"))

    def test_change_status_groups_and_saves(self):
        doc_id = self.doc_id("Alpha")
        response = self.call("POST", {"id": doc_id, "status": "reading"})
        self.assertEqual(response.status, 303)
        body = self.call().body
        self.assertIn("Alpha", self.section(body, "Reading"))
        self.assertNotIn("Alpha", self.section(body, "To read"))
        self.assertEqual(store.load(self.config.data_dir, "reading-list", {}), {doc_id: "reading"})

    def test_invalid_status_or_document_shows_message(self):
        doc_id = self.doc_id("Alpha")
        self.assertIn("Unknown status", self.call("POST", {"id": doc_id, "status": "x"}).body)
        self.assertIn("not in the library", self.call("POST", {"id": "nope", "status": "done"}).body)
        self.assertEqual(store.load(self.config.data_dir, "reading-list", {}), {})

    def test_removed_document_keeps_status_and_it_returns(self):
        doc_id = self.doc_id("Alpha")
        self.call("POST", {"id": doc_id, "status": "done"})
        library.remove(self.config.data_dir, doc_id)
        self.assertNotIn("Alpha", self.call().body)
        self.assertEqual(store.load(self.config.data_dir, "reading-list", {}), {doc_id: "done"})
        library.add(self.config.data_dir, self.paths["a.md"])
        self.assertIn("Alpha", self.section(self.call().body, "Done"))


if __name__ == "__main__":
    unittest.main()
