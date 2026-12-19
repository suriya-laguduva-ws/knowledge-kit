import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import outline as page


class OutlineTest(unittest.TestCase):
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
        return library.add(self.config.data_dir, path)["id"]

    def call(self, query):
        request = Request(method="GET", path="/outline", query=query, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_headings_indent_by_level(self):
        doc_id = self.add("a.md", "# One\n\n## Two\n\n### Three <b>\n\n```\n# not a heading\n```\n")
        body = self.call({"id": doc_id}).body
        self.assertIn("margin-left: 0.0em", body)
        self.assertIn("margin-left: 1.5em", body)
        self.assertIn("margin-left: 3.0em", body)
        self.assertIn("Three &lt;b&gt;", body)
        self.assertNotIn("not a heading", body)
        self.assertNotIn("No headings", body)

    def test_no_headings(self):
        doc_id = self.add("b.txt", "just plain text")
        self.assertIn("No headings", self.call({"id": doc_id}).body)

    def test_unknown_document(self):
        self.assertEqual(self.call({"id": "nope"}).status, 404)

    def test_picker_lists_documents(self):
        self.add("a.md", "# Alpha\n")
        self.assertIn("Alpha", self.call({}).body)


if __name__ == "__main__":
    unittest.main()
