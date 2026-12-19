import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import library as page


class LibraryPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.files = {}
        for name, text in [("b.md", "# Beta\n\nbody <b>two</b>"), ("a.md", "# Alpha\n\nbody one")]:
            path = self.config.library_dir / name
            path.write_text(text, encoding="utf-8")
            self.files[name] = path
            library.add(self.config.data_dir, path)
        self.app = App(features=[page])

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, method="GET", query=None, form=None):
        request = Request(method=method, path="/library", query=query or {}, form=form or {}, config=self.config)
        return self.app.dispatch(request)

    def doc_id(self, title):
        return next(d["id"] for d in library.list_all(self.config.data_dir) if d["title"] == title)

    def test_lists_documents_sorted_by_title_with_path_and_count(self):
        body = self.call().body
        self.assertLess(body.index("Alpha"), body.index("Beta"))
        self.assertIn("a.md", body)
        self.assertIn("1 passages", body)

    def test_title_links_to_document_with_escaped_full_text(self):
        doc_id = self.doc_id("Beta")
        self.assertIn(f'href="/library?id={doc_id}"', self.call().body)
        body = self.call(query={"id": doc_id}).body
        self.assertIn("body &lt;b&gt;two&lt;/b&gt;", body)
        self.assertNotIn("<b>two</b>", body)

    def test_unknown_document_shows_message(self):
        response = self.call(query={"id": "nope"})
        self.assertEqual(response.status, 404)
        self.assertIn("not in the library", response.body)

    def test_remove_needs_confirmation_and_keeps_file(self):
        doc_id = self.doc_id("Alpha")
        response = self.call("POST", form={"id": doc_id, "action": "remove"})
        self.assertIn("Confirm remove", response.body)
        self.assertIsNotNone(library.get(self.config.data_dir, doc_id))
        response = self.call("POST", form={"id": doc_id, "action": "confirm-remove"})
        self.assertEqual(response.status, 303)
        self.assertIsNone(library.get(self.config.data_dir, doc_id))
        self.assertTrue(self.files["a.md"].exists())

    def test_empty_library_shows_message(self):
        for doc in library.list_all(self.config.data_dir):
            library.remove(self.config.data_dir, doc["id"])
        self.assertIn("no documents", self.call().body)


if __name__ == "__main__":
    unittest.main()
