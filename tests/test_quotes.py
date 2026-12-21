import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import quotes as page


class QuotesTest(unittest.TestCase):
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
        request = Request(method="GET", path="/quotes", query={}, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_quotes_join_lines_and_show_sources(self):
        self.add("a.md", "# Intro\n\n> first line\n> second <b>\n\ntext\n\n> other\n\n```\n> in code\n```\n")
        body = self.call().body
        self.assertIn("first line\nsecond &lt;b&gt;", body)
        self.assertIn("other", body)
        self.assertNotIn("> first", body)
        self.assertNotIn("in code", body)
        self.assertIn("Intro", body)
        self.assertEqual(body.count("<blockquote"), 2)
        self.assertNotIn("No quotes", body)

    def test_quote_without_heading(self):
        self.add("b.md", "> alone\n")
        body = self.call().body
        self.assertIn("alone", body)
        self.assertNotIn("&rsaquo;", body)

    def test_no_quotes(self):
        self.assertIn("No quotes", self.call().body)
        self.add("c.md", "# Title\n\nplain\n")
        self.assertIn("No quotes", self.call().body)


if __name__ == "__main__":
    unittest.main()
