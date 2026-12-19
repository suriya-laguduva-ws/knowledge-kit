import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store
from kit.features import tags as page


class TagsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        for name, text in [("a.md", "# Alpha\n\none"), ("b.md", "# Beta\n\ntwo")]:
            path = self.config.library_dir / name
            path.write_text(text, encoding="utf-8")
            library.add(self.config.data_dir, path)
        self.app = App(features=[page])

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, method="GET", query=None, form=None):
        request = Request(method=method, path="/tags", query=query or {}, form=form or {}, config=self.config)
        return self.app.dispatch(request)

    def doc_id(self, title):
        return next(d["id"] for d in library.list_all(self.config.data_dir) if d["title"] == title)

    def tag(self, title, tag, action="add"):
        return self.call("POST", form={"id": self.doc_id(title), "tag": tag, "action": action})

    def test_tag_is_normalized_and_saved_in_data_file(self):
        self.assertEqual(self.tag("Alpha", "  Deep   Learning ").status, 303)
        saved = store.load(self.config.data_dir, "tags", {})
        self.assertEqual(saved["tags"][self.doc_id("Alpha")], ["deep-learning"])

    def test_lists_tags_with_counts_and_documents_of_a_tag(self):
        self.tag("Alpha", "Python")
        self.tag("Beta", "python")
        self.tag("Beta", "other")
        body = self.call().body
        self.assertIn("python</a> (2)", body)
        self.assertIn("other</a> (1)", body)
        body = self.call(query={"tag": "Python"}).body
        self.assertIn("Alpha", body)
        self.assertIn("Beta", body)
        self.assertNotIn("<h2>Tags</h2>", body)
        self.assertNotIn("Alpha", self.call(query={"tag": "other"}).body)

    def test_remove_tag(self):
        self.tag("Alpha", "x")
        self.tag("Alpha", "x", "remove")
        self.assertIn("No tags yet", self.call().body)

    def test_removed_document_is_hidden_and_data_comes_back(self):
        self.tag("Alpha", "x")
        path = self.config.library_dir / "a.md"
        library.remove(self.config.data_dir, self.doc_id("Alpha"))
        self.assertIn("No tags yet", self.call().body)
        self.assertIn("No documents have this tag", self.call(query={"tag": "x"}).body)
        library.add(self.config.data_dir, path)
        self.assertIn("x</a> (1)", self.call().body)

    def test_errors_show_message_and_escape_text(self):
        self.assertIn("Enter a tag", self.tag("Alpha", "   ").body)
        self.assertIn("not in the library", self.call("POST", form={"id": "nope", "tag": "x", "action": "add"}).body)
        self.tag("Alpha", "<b>")
        body = self.call().body
        self.assertIn("&lt;b&gt;", body)
        self.assertNotIn("<b>", body)


if __name__ == "__main__":
    unittest.main()
