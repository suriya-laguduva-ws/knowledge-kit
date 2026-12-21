import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import urls as page

NOTE = (
    "# <Links>\n\n"
    "See [Docs <b>](https://example.com/docs) and https://example.com/docs again.\n"
    "Bare: http://plain.test/a, and https://example.com/docs.\n"
    "Not a link: ftp://nope.test and example.org\n"
)


class UrlsTest(unittest.TestCase):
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
        request = Request(method="GET", path="/urls", query={}, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_links_grouped_counted_and_escaped(self):
        self.add("a.md", NOTE)
        body = self.call().body
        self.assertIn("&lt;Links&gt;", body)
        self.assertIn("Docs &lt;b&gt;: https://example.com/docs (×3)", body)
        self.assertIn("<li>http://plain.test/a</li>", body)
        self.assertNotIn("<b>", body)
        self.assertNotIn("ftp://", body)
        self.assertNotIn("<a ", body.split("<main>")[1])

    def test_no_links(self):
        self.assertIn("No links", self.call().body)
        self.add("b.md", "# Plain\n\nnothing here")
        self.assertIn("No links", self.call().body)

    def test_removed_document_is_hidden_and_returns(self):
        document = self.add("a.md", NOTE)
        library.remove(self.config.data_dir, document["id"])
        self.assertIn("No links", self.call().body)
        library.add(self.config.data_dir, document["path"])
        self.assertIn("plain.test", self.call().body)


if __name__ == "__main__":
    unittest.main()
