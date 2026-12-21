import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import code_blocks as page

NOTE = (
    "# <Snippets>\n\n"
    "```python\nprint('<b>hi</b>')\n```\n\n"
    "text between\n\n"
    "```\nplain & simple\n```\n\n"
    "```js\nlet a = 1;\n```\n"
)


class CodeBlocksTest(unittest.TestCase):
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
        request = Request(method="GET", path="/code-blocks", query={}, form={}, config=self.config)
        return self.app.dispatch(request)

    def test_blocks_grouped_by_language_and_escaped(self):
        self.add("a.md", NOTE)
        body = self.call().body
        self.assertIn("<h2>python</h2>", body)
        self.assertIn("<h2>js</h2>", body)
        self.assertIn("<h2>text</h2>", body)
        self.assertIn("print(&#x27;&lt;b&gt;hi&lt;/b&gt;&#x27;)", body)
        self.assertIn("plain &amp; simple", body)
        self.assertIn("&lt;Snippets&gt;", body)
        self.assertNotIn("<b>hi", body)

    def test_find_blocks(self):
        self.assertEqual(page.find_blocks(NOTE)[1], ("text", "plain & simple"))
        self.assertEqual(page.find_blocks("```py\nx\n"), [])

    def test_no_code_blocks(self):
        self.assertIn("No code blocks", self.call().body)
        self.add("b.md", "# Plain\n\nnothing here")
        self.assertIn("No code blocks", self.call().body)

    def test_removed_document_is_hidden_and_returns(self):
        document = self.add("a.md", NOTE)
        library.remove(self.config.data_dir, document["id"])
        self.assertIn("No code blocks", self.call().body)
        library.add(self.config.data_dir, document["path"])
        self.assertIn("plain &amp; simple", self.call().body)


if __name__ == "__main__":
    unittest.main()
