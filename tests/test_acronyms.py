import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import acronyms


def render(text):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        data = root / "data"
        if text is not None:
            note = root / "note.md"
            note.write_text(text, encoding="utf-8")
            library.add(data, note)
        config = Config(data_dir=data, library_dir=root / "library")
        return App([acronyms]).dispatch(Request(path="/acronyms", config=config)).body


class AcronymsTest(unittest.TestCase):
    def test_counts_sorted_with_long_form(self):
        body = render("We use retrieval-augmented generation (RAG). RAG and API and API and API.")
        self.assertLess(body.index("API"), body.index("RAG"))
        self.assertIn("<td>RAG</td><td>2</td><td>retrieval-augmented generation</td>", body)
        self.assertIn("<td>API</td><td>3</td><td>Not defined</td>", body)

    def test_ignores_non_acronyms(self):
        body = render("A B Hello WORLDWIDE x1 ok")
        self.assertIn("No acronyms", body)

    def test_empty_library(self):
        self.assertIn("No acronyms", render(None))

    def test_escapes_text(self):
        body = render("<b>Bold</b> thing (XY) and <script>")
        self.assertNotIn("<script>", body)

    def test_long_form_with_filler_word(self):
        self.assertEqual(acronyms.find_acronyms(["Department of Defense (DOD) x"])[0], ("DOD", 1, "Department of Defense"))


if __name__ == "__main__":
    unittest.main()
