import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import todos as page


class TodosTest(unittest.TestCase):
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

    def call(self):
        request = Request(method="GET", path="/todos", query={}, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_open_tasks_grouped_with_count(self):
        self.add("a.md", "# Plan\n\n- [ ] write <b>code</b>\n- [x] finished one\nTODO: call Sam\n")
        body = self.call().body
        self.assertIn("write &lt;b&gt;code&lt;/b&gt;", body)
        self.assertIn("TODO: call Sam", body)
        self.assertNotIn("finished one", body)
        self.assertIn("(2)", body)
        self.assertNotIn("No open tasks", body)

    def test_document_without_open_tasks_is_hidden(self):
        self.add("a.md", "# Done Doc\n\n- [x] all done\n")
        self.add("b.md", "# Busy Doc\n\n- [ ] one\n")
        body = self.call().body
        self.assertIn("Busy Doc", body)
        self.assertNotIn("Done Doc", body)

    def test_empty_library(self):
        self.assertIn("No open tasks", self.call().body)

    def test_no_open_tasks(self):
        self.add("a.md", "- [x] done\n")
        self.assertIn("No open tasks", self.call().body)


if __name__ == "__main__":
    unittest.main()
