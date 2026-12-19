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

    def test_block_quote_is_one_quote_with_source_and_heading(self):
        self.add("a.md", "# Top\n\n## Wisdom\n\n> first <b>\n> second\n\ntext\n\n> other\n\n```\n> fenced\n```\n")
        body = self.call().body
        self.assertIn("first &lt;b&gt;\nsecond", body)
        self.assertEqual(body.count("<blockquote"), 2)
        self.assertIn("Under: Wisdom", body)
        self.assertIn("Source: Top", body)
        self.assertNotIn("&gt; first", body)
        self.assertNotIn("fenced", body)

    def test_no_quotes(self):
        self.add("b.md", "# Title\n\nplain\n")
        self.assertIn("No quotes", self.call().body)


if __name__ == "__main__":
    unittest.main()
