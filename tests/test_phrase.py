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
        path = self.config.library_dir / "a.md"
        path.write_text("# Garden Notes\n\nWe start the Red   Door plan <script>x</script>", encoding="utf-8")
        library.add(self.config.data_dir, path)

    def tearDown(self):
        self.tmp.cleanup()

    def call(self, query):
        return self.app.dispatch(Request(method="GET", path="/phrase", query=query, form={}, config=self.config))

    def test_match_ignores_case_and_spaces_and_bolds(self):
        body = self.call({"q": "  red door "}).body
        self.assertIn("1 matches", body)
        self.assertIn("Garden Notes", body)
        self.assertIn("<strong>Red Door</strong>", body)
        self.assertNotIn("<script>", body)

    def test_no_partial_word_match(self):
        self.assertIn("No passages contain this phrase", self.call({"q": "art"}).body)

    def test_empty_phrase_shows_error(self):
        self.assertIn('class="error"', self.call({"q": "   "}).body)


if __name__ == "__main__":
    unittest.main()
