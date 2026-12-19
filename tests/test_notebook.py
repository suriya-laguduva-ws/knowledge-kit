import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library


class NotebookTest(unittest.TestCase):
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

    def call(self, method="GET", query=None, form=None):
        request = Request(method=method, path="/notebook", query=query or {}, form=form or {}, config=self.config)
        return self.app.dispatch(request)

    def save(self, question="vector retrieval"):
        response = self.call("POST", form={"action": "add", "q": question})
        self.assertEqual(response.status, 303)

    def saved(self):
        return json.loads((self.config.data_dir / "notebook.json").read_text(encoding="utf-8"))

    def test_saves_question_answer_citations_and_date(self):
        self.save()
        (entry,) = self.saved()
        self.assertEqual(entry["question"], "vector retrieval")
        self.assertIn("fake answer", entry["answer"])
        self.assertEqual(entry["citations"][0]["title"], "RAG")
        self.assertTrue(entry["date"])
        body = self.call().body
        self.assertIn("fake answer", body)
        self.assertRegex(body, r"\[1\] RAG[^<]*, line \d+")

    def test_lists_newest_first(self):
        self.save("vector first")
        self.save("vector second")
        entries = self.saved()
        entries[0]["date"] = "2020-01-01T00:00:00"
        (self.config.data_dir / "notebook.json").write_text(json.dumps(entries), encoding="utf-8")
        body = self.call().body
        self.assertLess(body.index("vector second"), body.index("vector first"))

    def test_delete_removes_an_entry(self):
        self.save()
        entry_id = self.saved()[0]["id"]
        self.call("POST", form={"action": "delete", "id": entry_id})
        self.assertEqual(self.saved(), [])
        self.assertIn("The notebook is empty", self.call().body)

    def test_export_is_markdown_with_citations_under_each_answer(self):
        self.save()
        response = self.call(query={"export": "1"})
        self.assertIn("markdown", response.content_type)
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertIn("## vector retrieval", response.body)
        self.assertLess(response.body.index("fake answer"), response.body.index("Citations:"))
        self.assertRegex(response.body, r"1\. RAG.*, line \d+")

    def test_removed_document_citations_are_hidden_and_return(self):
        self.save()
        library.remove(self.config.data_dir, self.document["id"])
        self.assertNotIn(", line ", self.call().body)
        self.assertNotIn("Citations:", self.call(query={"export": "1"}).body)
        library.add(self.config.data_dir, self.config.library_dir / "rag.md")
        self.assertIn(", line ", self.call().body)

    def test_errors_show_a_message_and_save_nothing(self):
        with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"}):
            body = self.call("POST", form={"action": "add", "q": "vector retrieval"}).body
        self.assertIn('class="error"', body)
        self.assertIn("Nothing in your library", self.call("POST", form={"action": "add", "q": "volcano"}).body)
        self.assertIn("Type a question", self.call("POST", form={"action": "add", "q": " "}).body)
        self.assertFalse((self.config.data_dir / "notebook.json").exists())

    def test_text_is_escaped(self):
        self.save()
        entries = self.saved()
        entries[0]["answer"] = "<script>alert(1)</script>"
        (self.config.data_dir / "notebook.json").write_text(json.dumps(entries), encoding="utf-8")
        body = self.call().body
        self.assertNotIn("<script>alert", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
