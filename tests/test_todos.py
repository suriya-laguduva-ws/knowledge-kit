import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import todos as page


class TodosPageTest(unittest.TestCase):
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
        library.add(self.config.data_dir, path)

    def call(self):
        return self.app.dispatch(Request(method="GET", path="/todos", query={}, form={}, config=self.config))

    def test_empty_library(self):
        self.assertIn("No open tasks", self.call().body)

    def test_open_tasks_grouped_with_count_and_done_hidden(self):
        self.add("a.md", "# Alpha\n\n- [ ] write\n- [x] finished\nfix this TODO: call Bob\n")
        self.add("b.md", "# Beta\n\n- [x] all done\n")
        body = self.call().body
        self.assertIn("Alpha (2 open)", body)
        self.assertIn("write", body)
        self.assertIn("call Bob", body)
        self.assertNotIn("finished", body)
        self.assertNotIn("Beta", body)

    def test_no_open_tasks(self):
        self.add("b.md", "# Beta\n\n- [x] done\n")
        self.assertIn("No open tasks", self.call().body)

    def test_text_is_escaped(self):
        self.add("a.md", "# <b>T</b>\n\n- [ ] <script>x</script>\n")
        body = self.call().body
        self.assertNotIn("<script>x", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
