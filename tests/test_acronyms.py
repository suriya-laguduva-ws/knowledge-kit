import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import acronyms as page

NOTE = (
    "# Notes <X>\n\n"
    "We use retrieval-augmented generation (RAG) here. RAG is useful. The API and RAG meet.\n"
    "Also AI, <b>XX</b> and TOOLONGX and a.\n"
)


class AcronymsTest(unittest.TestCase):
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
        request = Request(method="GET", path="/acronyms", query={}, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_sorted_counted_defined_and_escaped(self):
        self.add("a.md", NOTE)
        body = self.call().body
        self.assertLess(body.index("<td>AI</td>"), body.index("<td>API</td>"))
        self.assertLess(body.index("<td>API</td>"), body.index("<td>RAG</td>"))
        self.assertIn("<td>RAG</td><td>retrieval-augmented generation</td><td>3</td>", body)
        self.assertIn("<td>API</td><td>Not defined</td><td>1</td>", body)
        self.assertNotIn("TOOLONGX", body)
        self.assertNotIn("<b>", body)

    def test_no_acronyms(self):
        self.assertIn("No acronyms", self.call().body)
        self.add("b.md", "# Plain\n\nnothing here")
        self.assertIn("No acronyms", self.call().body)

    def test_removed_document_is_hidden_and_returns(self):
        document = self.add("a.md", NOTE)
        library.remove(self.config.data_dir, document["id"])
        self.assertIn("No acronyms", self.call().body)
        library.add(self.config.data_dir, document["path"])
        self.assertIn("RAG", self.call().body)


if __name__ == "__main__":
    unittest.main()
