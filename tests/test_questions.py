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

    def test_sentence_boundaries(self):
        self.assertEqual(
            page.find_questions("It works. Why <b>so</b>? Fine! Who knows?\nWhat next?"),
            ["Why <b>so</b>?", "Who knows?", "What next?"],
        )

    def test_grouped_and_escaped(self):
        self.add("a.md", "# Alpha\n\nWhy <b>so</b>?\n")
        body = self.call().body
        self.assertIn("Alpha", body)
        self.assertIn("Why &lt;b&gt;so&lt;/b&gt;?", body)
        self.assertNotIn("No questions", body)

    def test_code_block_ignored(self):
        self.add("a.md", "# Doc\n\n```\nis this code?\n```\nReal one?\n")
        body = self.call().body
        self.assertIn("Real one?", body)
        self.assertNotIn("is this code?", body)

    def test_duplicate_shows_once(self):
        self.add("a.md", "# Doc\n\nWhy?\nWhy?\nOther. Why?\n")
        self.assertEqual(self.call().body.count("<li>Why?</li>"), 1)

    def test_no_questions(self):
        self.assertIn("No questions", self.call().body)
        self.add("a.md", "Just a statement.\n")
        self.assertIn("No questions", self.call().body)


if __name__ == "__main__":
    unittest.main()
