import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import code_blocks as page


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

    def test_grouped_by_language_and_escaped(self):
        self.add("a.md", "# Alpha\n\n```python\nprint('<b>')\n```\n\n```\nplain\n```\n")
        self.add("b.md", "# Beta\n\n```python\nx = 1\n```\n")
        body = self.call().body
        self.assertEqual(body.count("<h2>python</h2>"), 1)
        self.assertIn("<h2>text</h2>", body)
        self.assertIn("&lt;b&gt;", body)
        self.assertNotIn("<b>", body)
        self.assertIn("Alpha", body)
        self.assertIn("Beta", body)
        self.assertNotIn("No code blocks", body)

    def test_no_code_blocks(self):
        self.assertIn("No code blocks", self.call().body)
        self.add("c.md", "# Plain\n\njust text\n")
        self.assertIn("No code blocks", self.call().body)


if __name__ == "__main__":
    unittest.main()
