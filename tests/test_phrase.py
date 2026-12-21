import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import phrase


class PhrasePageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App(features=[phrase])

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, text):
        path = self.config.library_dir / name
        path.write_text(text, encoding="utf-8")
        library.add(self.config.data_dir, path)

    def call(self, **query):
        return self.app.dispatch(Request(method="GET", path="/phrase", query=query, form={}, config=self.config))

    def test_matches_ignoring_case_and_spaces_with_bold_and_count(self):
        self.add("a.md", "# Garden Notes\n\nThe Slow   Cooker is great.\n")
        body = self.call(q="slow cooker").body
        self.assertIn("Garden Notes", body)
        self.assertIn("<strong>Slow Cooker</strong>", body)
        self.assertIn("1 matches", body)

    def test_does_not_match_part_of_a_word(self):
        self.add("a.md", "# T\n\nWe start early.\n")
        self.assertIn("No passages contain this phrase", self.call(q="art").body)

    def test_empty_phrase_shows_error(self):
        self.assertIn('class="error"', self.call(q="  ").body)

    def test_escapes_text(self):
        self.add("a.md", "# T\n\nuse <script>alert(1)</script> here\n")
        body = self.call(q="here").body
        self.assertNotIn("<script>alert", body)
        self.assertIn("&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
