import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import questions as page


class QuestionsTest(unittest.TestCase):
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
        request = Request(method="GET", path="/questions", query={}, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_sentences_split_dedupe_and_skip_code(self):
        self.add("a.md", "Done. Why <b>now</b>? Yes!\nWhat next?\nWhy <b>now</b>?\n```\nIn code?\n```\nNo mark.\n")
        body = self.call().body
        self.assertIn("Why &lt;b&gt;now&lt;/b&gt;?", body)
        self.assertEqual(body.count("Why &lt;b&gt;now"), 1)
        self.assertIn("What next?", body)
        self.assertNotIn("In code", body)
        self.assertNotIn("Done", body)
        self.assertNotIn("No questions", body)

    def test_grouped_by_title(self):
        self.add("a.md", "# Alpha\n\nIs it?\n")
        self.add("b.md", "# Beta\n\nIs that?\n")
        body = self.call().body
        self.assertLess(body.index("Alpha"), body.index("Is it?"))
        self.assertLess(body.index("Is it?"), body.index("Beta"))

    def test_no_questions(self):
        self.add("c.txt", "Just a statement.")
        self.assertIn("No questions", self.call().body)
        self.assertEqual(self.call().status, 200)
