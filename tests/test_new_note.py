import tempfile
import unittest
from pathlib import Path

from kit.app import Request
from kit.config import Config
from kit.core import library
from kit.features import new_note


class NewNoteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.notes = self.config.library_dir / "notes"

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, title, text):
        request = Request(method="POST", path="/new-note", form={"title": title, "text": text}, config=self.config)
        return new_note.handle(request)

    def test_page_has_title_and_text_fields(self):
        body = new_note.handle(Request(config=self.config)).body
        self.assertIn('name="title"', body)
        self.assertIn('name="text"', body)

    def test_note_is_saved_and_ingested(self):
        response = self.post("My First Note!", "Passages help retrieval.")
        self.assertIn("Saved", response.body)
        self.assertTrue((self.notes / "my-first-note.md").is_file())
        documents = library.list_all(self.config.data_dir)
        self.assertEqual(len(documents), 1)
        self.assertEqual(documents[0]["title"], "My First Note!")
        self.assertTrue(documents[0]["passages"])

    def test_existing_file_is_not_overwritten(self):
        self.post("Idea", "first")
        self.post("Idea", "second")
        self.assertIn("first", (self.notes / "idea.md").read_text(encoding="utf-8"))
        self.assertIn("second", (self.notes / "idea-2.md").read_text(encoding="utf-8"))
        self.assertEqual(len(library.list_all(self.config.data_dir)), 2)

    def test_empty_title_or_text_shows_error(self):
        for title, text in (("", "text"), ("   ", "text"), ("Title", ""), ("Title", "  \n")):
            response = self.post(title, text)
            self.assertIn('class="error"', response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [])
        self.assertFalse(self.notes.exists() and list(self.notes.iterdir()))

    def test_text_is_escaped(self):
        response = self.post("<script>x</script>", "body")
        self.assertNotIn("<script>", response.body)

    def test_title_cannot_escape_notes_folder(self):
        self.post("../../evil", "body")
        self.assertTrue((self.notes / "evil.md").is_file())


if __name__ == "__main__":
    unittest.main()
