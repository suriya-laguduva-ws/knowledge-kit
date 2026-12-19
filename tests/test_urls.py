import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import urls as page


class UrlsPageTest(unittest.TestCase):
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
        return self.app.dispatch(Request(method="GET", path="/urls", query={}, form={}, config=self.config))

    def test_no_links(self):
        self.add("a.md", "# A\n\nNothing here")
        self.assertIn("No links", self.call().body)

    def test_markdown_and_bare_links(self):
        links = page.extract("See [Docs](https://example.com/d) and http://bare.example/x. Also ftp://no.example")
        self.assertEqual(
            [(link["address"], link["text"]) for link in links],
            [("https://example.com/d", "Docs"), ("http://bare.example/x", "")],
        )

    def test_duplicates_counted_once(self):
        links = page.extract("https://a.example [A](https://a.example) https://a.example")
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]["count"], 3)
        self.assertEqual(links[0]["text"], "A")

    def test_grouped_by_title_with_count(self):
        self.add("a.md", "# Alpha\n\nhttps://a.example https://a.example")
        self.add("b.md", "# Beta\n\n[B](https://b.example)")
        body = self.call().body
        self.assertIn("Alpha", body)
        self.assertIn("Beta", body)
        self.assertIn("(x2)", body)
        self.assertIn("B - <code>https://b.example</code>", body)

    def test_escaped(self):
        self.add("a.md", "# <script>x</script>\n\n[<b>t</b>](https://e.example/?a=1&b=2)")
        body = self.call().body
        self.assertNotIn("<script>x", body)
        self.assertNotIn("<b>t", body)
        self.assertIn("&amp;", body)


if __name__ == "__main__":
    unittest.main()
