import json
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, search


class AnnotationsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = Config(data_dir=self.root / "data", library_dir=self.root / "library")
        self.config.library_dir.mkdir()
        self.app = App()
        path = self.config.library_dir / "rag.md"
        path.write_text("# RAG\n\n## Retrieval\nVector retrieval finds passages.", encoding="utf-8")
        self.document = library.add(self.config.data_dir, path)
        self.doc_id = self.document["id"]

    def call(self, method="GET", query=None, form=None):
        request = Request(method=method, path="/annotations", query=query or {}, form=form or {}, config=self.config)
        return self.app.dispatch(request)

    def add(self, text):
        response = self.call("POST", form={"action": "add", "document_id": self.doc_id, "text": text})
        self.assertEqual(response.status, 303)

    def saved(self):
        return json.loads((self.config.data_dir / "annotations.json").read_text(encoding="utf-8"))

    def page(self):
        return self.call(query={"id": self.doc_id}).body

    def test_add_edit_and_delete(self):
        self.add("my note")
        (note,) = self.saved()
        self.assertEqual(note["document_id"], self.doc_id)
        self.assertIn("my note", self.page())
        self.call("POST", form={"action": "edit", "document_id": self.doc_id, "id": note["id"], "text": "changed"})
        self.assertEqual(self.saved()[0]["text"], "changed")
        self.assertIn('value="edit"', self.call(query={"id": self.doc_id, "edit": note["id"]}).body)
        self.call("POST", form={"action": "delete", "document_id": self.doc_id, "id": note["id"]})
        self.assertEqual(self.saved(), [])
        self.assertIn("no annotations", self.page())

    def test_lists_newest_first_with_dates(self):
        self.add("note first")
        self.add("note second")
        notes = self.saved()
        notes[0]["date"] = "2020-01-01T00:00:00"
        notes[1]["date"] = "2021-01-01T00:00:00"
        (self.config.data_dir / "annotations.json").write_text(json.dumps(notes), encoding="utf-8")
        body = self.page()
        self.assertLess(body.index("note second"), body.index("note first"))
        self.assertIn("2021-01-01T00:00:00", body)

    def test_empty_text_shows_an_error_and_saves_nothing(self):
        body = self.call("POST", form={"action": "add", "document_id": self.doc_id, "text": " "}).body
        self.assertIn('class="error"', body)
        self.assertFalse((self.config.data_dir / "annotations.json").exists())
        self.assertEqual(self.call(query={"id": "nope"}).status, 404)

    def test_search_does_not_include_annotations(self):
        self.add("zebrafish")
        self.assertEqual(search.search(self.config.data_dir, "zebrafish"), [])

    def test_removed_document_hides_notes_and_they_return(self):
        self.add("my note")
        library.remove(self.config.data_dir, self.doc_id)
        self.assertEqual(self.call(query={"id": self.doc_id}).status, 404)
        self.assertEqual(len(self.saved()), 1)
        library.add(self.config.data_dir, self.config.library_dir / "rag.md")
        self.assertIn("my note", self.page())

    def test_text_is_escaped(self):
        self.add("<script>alert(1)</script>")
        body = self.page()
        self.assertNotIn("<script>alert", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
